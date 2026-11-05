import type { Config, Context } from "@netlify/functions"
import { clean, forwardToNetlifyForm, isEmail, json, store } from "../lib/store.mts"

// First Release email list. One record per email address.
export default async (req: Request, context: Context) => {
  const body: any = await req.json().catch(() => null)
  if (!body) return json({ error: "Invalid request." }, 400)
  if (clean(body["bot-field"])) return json({ ok: true })
  const email = clean(body.email, 160).toLowerCase()
  if (!isEmail(email)) return json({ error: "Please enter a valid email address." }, 400)

  const { modified } = await store("signups").setJSON(
    email,
    { email, createdAt: new Date().toISOString() },
    { onlyIfNew: true },
  )
  if (modified) await forwardToNetlifyForm(new URL(req.url).origin, "first-release", { email })
  return json({ ok: true, alreadySignedUp: !modified })
}

export const config: Config = {
  path: "/api/signup",
  method: "POST",
  rateLimit: { action: "rate_limit", aggregateBy: ["ip", "domain"], windowSize: 60, windowLimit: 15 },
}
