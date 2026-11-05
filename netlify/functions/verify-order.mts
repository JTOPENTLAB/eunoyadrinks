import type { Config, Context } from "@netlify/functions"
import { json, markPaid, ordersStore, publicOrder, verifyWithFlutterwave, type Order } from "../lib/shop.mts"

// Called by the order page after Flutterwave redirects the customer back.
export default async (req: Request, context: Context) => {
  const url = new URL(req.url)
  const txRef = url.searchParams.get("tx_ref") || ""
  const transactionId = url.searchParams.get("transaction_id") || ""
  if (!/^AEV-[A-Z0-9-]{4,60}$/.test(txRef)) return json({ error: "Unknown order." }, 404)

  const order = (await ordersStore().get(txRef, { type: "json" })) as Order | null
  if (!order) return json({ error: "Unknown order." }, 404)
  if (order.status === "paid") return json({ order: publicOrder(order) })

  if (!/^\d{1,20}$/.test(transactionId)) {
    return json({ order: publicOrder(order), message: "Payment was not completed." })
  }
  const result = await verifyWithFlutterwave(transactionId, order)
  if (!result.paid) return json({ order: publicOrder(order), message: result.reason })

  const paid = await markPaid(txRef, result.transactionId!, url.origin)
  return json({ order: publicOrder(paid ?? order) })
}

export const config: Config = { path: "/api/verify-order", method: "GET" }
