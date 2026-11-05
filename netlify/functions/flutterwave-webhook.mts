import type { Config, Context } from "@netlify/functions"
import { markPaid, ordersStore, verifyWithFlutterwave, type Order } from "../lib/shop.mts"

// Flutterwave calls this when a payment completes, even if the customer closes
// their browser before returning to the site. Configure it in the Flutterwave
// dashboard (Settings → Webhooks) with the same secret hash as FLW_WEBHOOK_HASH.
export default async (req: Request, context: Context) => {
  const expected = Netlify.env.get("FLW_WEBHOOK_HASH")
  const got = req.headers.get("verif-hash")
  if (!expected || !got || !timingSafeEqual(got, expected)) return new Response("Unauthorized", { status: 401 })

  const body: any = await req.json().catch(() => null)
  const d = body?.data
  if (!d?.tx_ref || !d?.id) return new Response("Ignored", { status: 200 })

  const order = (await ordersStore().get(String(d.tx_ref), { type: "json" })) as Order | null
  if (!order || order.status === "paid") return new Response("OK", { status: 200 })

  // Never trust the webhook body alone: confirm with Flutterwave's API.
  const result = await verifyWithFlutterwave(d.id, order)
  if (result.paid) await markPaid(order.txRef, result.transactionId!, new URL(req.url).origin)
  return new Response("OK", { status: 200 })
}

function timingSafeEqual(a: string, b: string) {
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return diff === 0
}

export const config: Config = { path: "/api/flutterwave-webhook", method: "POST" }
