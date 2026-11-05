import type { Config, Context } from "@netlify/functions"
import { PACKS, PRODUCTS, MAX_QTY_PER_LINE } from "../../public/assets/js/catalog.js"
import { clean, forwardToNetlifyForm, isEmail, json, newId, store } from "../lib/store.mts"

const CURRENCIES = ["NGN", "GBP", "USD"]

// Stores a pre-order reservation (no payment) and forwards it to Netlify Forms for email alerts.
export default async (req: Request, context: Context) => {
  const body: any = await req.json().catch(() => null)
  if (!body) return json({ error: "Invalid request." }, 400)
  if (clean(body["bot-field"])) return json({ ok: true, reference: "PO-RECEIVED" }) // honeypot

  const items = Array.isArray(body.items) ? body.items.slice(0, 8) : []
  if (!items.length) return json({ error: "Please choose at least one drink." }, 400)
  const lines = []
  let alcoholic = false
  for (const it of items) {
    const p = (PRODUCTS as any)[it?.product]
    const colour = p?.colourways[it?.colourway]
    const pack = (PACKS as any)[Number(it?.pack)]
    const qty = Number(it?.qty)
    if (!p || !colour || !pack) return json({ error: "One of the drinks isn't available. Please check your selection." }, 400)
    if (!Number.isInteger(qty) || qty < 1 || qty > MAX_QTY_PER_LINE) return json({ error: `Quantities must be between 1 and ${MAX_QTY_PER_LINE}.` }, 400)
    if (p.alcoholic) alcoholic = true
    lines.push({ product: p.id, name: p.name, colourway: it.colourway, colourName: colour.name, pack: pack.size, packLabel: pack.label, qty })
  }

  const customer = {
    name: clean(body.name, 120),
    email: clean(body.email, 160).toLowerCase(),
    phone: clean(body.phone, 40),
    city: clean(body.city, 80),
    country: clean(body.country, 60),
  }
  if (customer.name.length < 2) return json({ error: "Please enter your full name." }, 400)
  if (!isEmail(customer.email)) return json({ error: "Please enter a valid email address." }, 400)
  if (customer.phone.replace(/\D/g, "").length < 7) return json({ error: "Please enter a phone number." }, 400)
  if (customer.city.length < 2 || !customer.country) return json({ error: "Please enter your city and country." }, 400)
  if (alcoholic && body.ageConfirmed !== true) return json({ error: "Please confirm you are of legal drinking age to pre-order CHILL." }, 400)

  const currency = CURRENCIES.includes(body.currency) ? body.currency : "NGN"
  const id = newId("PO")
  const record = {
    id, createdAt: new Date().toISOString(), status: "new", note: "",
    lines, currency, notes: clean(body.notes, 500), ageConfirmed: alcoholic ? true : false, ...customer,
  }
  await store("preorders").setJSON(id, record, { onlyIfNew: true })

  await forwardToNetlifyForm(new URL(req.url).origin, "pre-order", {
    items: lines.map((l) => `${l.qty} × ${l.name} ${l.packLabel} (${l.colourName})`).join("\n"),
    name: customer.name, email: customer.email, phone: customer.phone, city: customer.city,
    country: customer.country, currency, notes: record.notes, age_confirmed: alcoholic ? "yes" : "",
  })
  return json({ ok: true, reference: id })
}

export const config: Config = {
  path: "/api/preorder",
  method: "POST",
  rateLimit: { action: "rate_limit", aggregateBy: ["ip", "domain"], windowSize: 60, windowLimit: 15 },
}
