import type { Config, Context } from "@netlify/functions"
import { priceCart } from "../../public/assets/js/catalog.js"
import { json, newTxRef, ordersStore, parseCustomer, secretKey, type Order } from "../lib/shop.mts"

// Creates an order and a Flutterwave hosted-payment link for it.
export default async (req: Request, context: Context) => {
  const key = secretKey()
  if (!key) return json({ error: "Online payments are not switched on yet. Please try again soon." }, 503)

  const body: any = await req.json().catch(() => null)
  if (!body) return json({ error: "Invalid request." }, 400)

  const currency = String(body.currency || "")
  const priced = priceCart(body.items, currency)
  if (!priced.ok) return json({ error: priced.error }, 400)

  const parsed = parseCustomer(body.customer)
  if (!parsed.ok) return json({ error: parsed.error }, 400)
  const customer = parsed.customer

  if (priced.alcoholic && body.ageConfirmed !== true) {
    return json({ error: "Please confirm you are of legal drinking age to buy CHILL." }, 400)
  }

  const origin = new URL(req.url).origin
  const txRef = newTxRef()
  const order: Order = {
    txRef,
    status: "pending",
    createdAt: new Date().toISOString(),
    currency,
    lines: priced.lines,
    subtotal: priced.subtotal,
    delivery: priced.delivery,
    total: priced.total,
    customer,
    ageConfirmed: body.ageConfirmed === true,
  }
  await ordersStore().setJSON(txRef, order, { onlyIfNew: true })

  const summary = priced.lines.map((l) => `${l.qty}x ${l.name} ${l.packLabel} (${l.colourName})`).join(", ")
  const res = await fetch("https://api.flutterwave.com/v3/payments", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      tx_ref: txRef,
      amount: priced.total,
      currency,
      redirect_url: `${origin}/order/`,
      customer: { email: customer.email, name: customer.name, phonenumber: customer.phone },
      customizations: {
        title: "Yunóya",
        description: summary.slice(0, 180),
        logo: `${origin}/assets/img/yunoya-logo-mark.png`,
      },
      meta: {
        items: summary.slice(0, 450),
        delivery_address: [customer.address, customer.city, customer.region, customer.postcode, customer.country]
          .filter(Boolean)
          .join(", ")
          .slice(0, 450),
      },
    }),
  })
  const fw: any = await res.json().catch(() => null)
  if (!res.ok || fw?.status !== "success" || !fw?.data?.link) {
    console.error("Flutterwave payment init failed", res.status, fw?.message)
    return json({ error: "We couldn't start the payment. Please try again in a moment." }, 502)
  }
  return json({ link: fw.data.link, reference: txRef })
}

export const config: Config = { path: "/api/checkout", method: "POST" }
