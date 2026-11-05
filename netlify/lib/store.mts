import { getStore } from "@netlify/blobs"

/** Open a site-wide Blobs store. Tests can inject an in-memory store via globalThis.__aevoraStore. */
export function store(name: string) {
  const inject = (globalThis as any).__aevoraStore
  return inject ? inject(name) : getStore({ name, consistency: "strong" })
}

export function json(body: unknown, status = 200, headers: Record<string, string> = {}) {
  return Response.json(body, { status, headers: { "cache-control": "no-store", ...headers } })
}

export const clean = (v: unknown, max = 200) =>
  typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max) : ""

/** Time-sortable id: newer ids sort after older ones as plain strings. */
export function newId(prefix: string) {
  const r = crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase().padStart(7, "0")
  return `${prefix}-${Date.now().toString(36).toUpperCase()}-${r}`
}

export const isEmail = (s: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s)

/** Also submit to Netlify Forms so the owner keeps email notifications. Never throws. */
export async function forwardToNetlifyForm(origin: string, formName: string, fields: Record<string, string>) {
  try {
    await fetch(`${origin}/`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ "form-name": formName, ...fields }).toString(),
    })
  } catch (e) {
    console.error(`Forwarding to Netlify form ${formName} failed`, e)
  }
}

/** List every JSON record in a store, newest first. */
export async function listRecords<T = any>(name: string): Promise<T[]> {
  const s = store(name)
  const { blobs } = await s.list()
  const keys = blobs.map((b: { key: string }) => b.key).sort().reverse()
  const out: T[] = []
  for (const key of keys) {
    const v = await s.get(key, { type: "json" })
    if (v) out.push(v as T)
  }
  return out
}
