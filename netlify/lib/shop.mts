import { getStore } from "@netlify/blobs"
import { CURRENCIES } from "../../public/assets/js/catalog.js"

const FLW_API = "https://api.flutterwave.com/v3"

export type Customer = {
  name: string
  email: string
  phone: string
  address: string
  city: string
  region: string
  postcode: string
  country: string
  notes: string
}

export type Order = {
  txRef: string
  status: "pending" | "paid" | "failed"
  createdAt: string
  paidAt?: string
  transactionId?: number
  currency: string
  lines: Array<Record<string, unknown>>
  subtotal: number
  delivery: number
  total: number
  customer: Customer
  ageConfirmed: boolean
}

export const ordersStore = () => getStore({ name: "orders", consistency: "strong" })

export function json(body: unknown, status = 200) {
  return Response.json(body, { status, headers: { "cache-control": "no-store" } })
}

export function secretKey(): string | null {
  const k = Netlify.env.get("FLW_SECRET_KEY")
  return k && k.trim() ? k.trim() : null
}

export function newTxRef() {
  const rand = crypto.getRandomValues(new Uint32Array(2))
  return `AEV-${Date.now().toString(36).toUpperCase()}-${rand[0].toString(36).toUpperCase()}${rand[1].toString(36).toUpperCase()}`
}

const clean = (v: unknown, max = 200) =>
  typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max) : ""

export function parseCustomer(raw: any): { ok: true; customer: Customer } | { ok: false; error: string } {
  const c: Customer = {
    name: clean(raw?.name, 120),
    email: clean(raw?.email, 160).toLowerCase(),
    phone: clean(raw?.phone, 40),
    address: clean(raw?.address, 240),
    city: clean(raw?.city, 80),
    region: clean(raw?.region, 80),
    postcode: clean(raw?.postcode, 20),
    country: clean(raw?.country, 60),
    notes: clean(raw?.notes, 500),
  }
  if (c.name.length < 2) return { ok: false, error: "Please enter your full name." }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(c.email)) return { ok: false, error: "Please enter a valid email address." }
  if (c.phone.replace(/\D/g, "").length < 7) return { ok: false, error: "Please enter a phone number." }
  if (c.address.length < 4 || c.city.length < 2) return { ok: false, error: "Please enter your delivery address." }
  if (!c.country) return { ok: false, error: "Please choose a country." }
  return { ok: true, customer: c }
}

/** Ask Flutterwave whether a transaction really succeeded, and check it matches the order. */
export async function verifyWithFlutterwave(transactionId: string | number, order: Order) {
  const key = secretKey()
  if (!key) return { paid: false, reason: "Payments are not configured." }
  const res = await fetch(`${FLW_API}/transactions/${encodeURIComponent(String(transactionId))}/verify`, {
    headers: { Authorization: `Bearer ${key}` },
  })
  const body: any = await res.json().catch(() => null)
  const d = body?.data
  if (!res.ok || body?.status !== "success" || !d) return { paid: false, reason: "Could not verify payment." }
  const decimals = CURRENCIES[order.currency as keyof typeof CURRENCIES]?.decimals ?? 2
  const tolerance = decimals === 0 ? 0.5 : 0.005
  const matches =
    d.status === "successful" &&
    d.tx_ref === order.txRef &&
    d.currency === order.currency &&
    Number(d.amount) + tolerance >= order.total
  return matches
    ? { paid: true, transactionId: Number(d.id) }
    : { paid: false, reason: d.status === "successful" ? "Payment details did not match the order." : `Payment ${d.status}.` }
}

/**
 * Mark an order as paid exactly once, and record it as a Netlify Forms
 * submission so the owner sees it (with email notifications) under Forms.
 */
export async function markPaid(txRef: string, transactionId: number, origin: string) {
  const store = ordersStore()
  for (let attempt = 0; attempt < 3; attempt++) {
    const entry = await store.getWithMetadata(txRef, { type: "json" })
    if (entry === null) return null
    const order = entry.data as Order
    if (order.status === "paid") return order
    const updated: Order = { ...order, status: "paid", paidAt: new Date().toISOString(), transactionId }
    const { modified } = await store.setJSON(txRef, updated, { onlyIfMatch: entry.etag })
    if (!modified) continue // someone else updated it first; re-read
    await recordOrderSubmission(updated, origin).catch((e) => console.error("Order form submission failed", e))
    return updated
  }
  const final = await store.get(txRef, { type: "json" })
  return final as Order | null
}

async function recordOrderSubmission(order: Order, origin: string) {
  const c = order.customer
  const items = order.lines
    .map((l: any) => `${l.qty} × ${l.name} ${l.packLabel} (${l.colourName})`)
    .join("; ")
  const form = new URLSearchParams({
    "form-name": "orders",
    order: order.txRef,
    status: "PAID",
    total: `${order.currency} ${order.total}`,
    items,
    name: c.name,
    email: c.email,
    phone: c.phone,
    address: [c.address, c.city, c.region, c.postcode, c.country].filter(Boolean).join(", "),
    notes: c.notes,
    flutterwave_transaction: String(order.transactionId ?? ""),
  })
  await fetch(`${origin}/order-record.html`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form.toString(),
  })
}

export function publicOrder(order: Order) {
  return {
    reference: order.txRef,
    status: order.status,
    currency: order.currency,
    lines: order.lines,
    subtotal: order.subtotal,
    delivery: order.delivery,
    total: order.total,
    name: order.customer.name.split(" ")[0],
    email: order.customer.email,
  }
}
