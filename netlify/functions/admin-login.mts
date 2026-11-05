import type { Config, Context } from "@netlify/functions"
import { adminConfigured, checkPassword, clearCookie, sessionCookie } from "../lib/auth.mts"
import { json } from "../lib/store.mts"

// POST /api/admin-login {password} signs in; POST /api/admin-logout signs out.
export default async (req: Request, context: Context) => {
  if (new URL(req.url).pathname.endsWith("/admin-logout")) {
    return json({ ok: true }, 200, { "set-cookie": clearCookie() })
  }
  if (!adminConfigured()) {
    return json({ error: "The admin password hasn't been set up yet. Add ADMIN_PASSWORD in Netlify's environment variables, then redeploy." }, 503)
  }
  const body: any = await req.json().catch(() => null)
  if (!(await checkPassword(body?.password))) {
    await new Promise((r) => setTimeout(r, 600)) // slow down guessing
    return json({ error: "That password isn't right." }, 401)
  }
  return json({ ok: true }, 200, { "set-cookie": await sessionCookie() })
}

export const config: Config = {
  path: ["/api/admin-login", "/api/admin-logout"],
  method: "POST",
  rateLimit: { action: "rate_limit", aggregateBy: ["ip", "domain"], windowSize: 60, windowLimit: 10 },
}
