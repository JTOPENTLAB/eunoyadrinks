import type { Config, Context } from "@netlify/functions"
import { adminConfigured, isAdmin } from "../lib/auth.mts"
import { clean, json, listRecords, store } from "../lib/store.mts"

const STATUSES = ["new", "contacted", "confirmed", "cancelled"]

// Everything the admin area reads and writes. Every request needs a valid admin session.
export default async (req: Request, context: Context) => {
  const { resource, id } = context.params
  const admin = await isAdmin(req)

  if (resource === "session") return json({ admin, configured: adminConfigured() })
  if (!admin) return json({ error: "Please sign in again." }, 401)

  // Writes must be JSON (blocks cross-site form posts).
  if (req.method !== "GET" && !(req.headers.get("content-type") || "").includes("application/json")) {
    return json({ error: "Unsupported request." }, 415)
  }

  switch (resource) {
    case "preorders": {
      if (req.method === "GET") return json({ preorders: await listRecords("preorders") })
      if (req.method === "PATCH" && id) {
        const s = store("preorders")
        const entry = await s.getWithMetadata(id, { type: "json" })
        if (entry === null) return json({ error: "Pre-order not found." }, 404)
        const body: any = await req.json().catch(() => ({}))
        const updated: any = { ...entry.data, updatedAt: new Date().toISOString() }
        if (body.status !== undefined) {
          if (!STATUSES.includes(body.status)) return json({ error: "Unknown status." }, 400)
          updated.status = body.status
        }
        if (body.note !== undefined) updated.note = clean(body.note, 1000)
        const { modified } = await s.setJSON(id, updated, { onlyIfMatch: entry.etag })
        if (!modified) return json({ error: "Someone else changed this pre-order. Refresh and try again." }, 409)
        return json({ preorder: updated })
      }
      break
    }
    case "signups": {
      if (req.method === "GET") return json({ signups: await listRecords("signups") })
      if (req.method === "DELETE" && id) {
        await store("signups").delete(decodeURIComponent(id))
        return json({ ok: true })
      }
      break
    }
    case "orders": {
      if (req.method === "GET") {
        const orders = (await listRecords("orders")).map((o: any) => ({
          reference: o.txRef, status: o.status, createdAt: o.createdAt, paidAt: o.paidAt,
          currency: o.currency, total: o.total, lines: o.lines, customer: o.customer,
        }))
        return json({ orders })
      }
      break
    }
    case "economics": {
      const s = store("admin")
      if (req.method === "GET") return json({ model: await s.get("economics", { type: "json" }) })
      if (req.method === "PUT") {
        const body: any = await req.json().catch(() => null)
        if (!body?.model?.products) return json({ error: "Invalid model." }, 400)
        if (JSON.stringify(body.model).length > 50_000) return json({ error: "Model too large." }, 413)
        await s.setJSON("economics", body.model)
        return json({ ok: true, savedAt: new Date().toISOString() })
      }
      break
    }
  }
  return json({ error: "Not found." }, 404)
}

export const config: Config = {
  path: ["/api/admin/:resource", "/api/admin/:resource/:id"],
  method: ["GET", "PATCH", "PUT", "DELETE"],
}
