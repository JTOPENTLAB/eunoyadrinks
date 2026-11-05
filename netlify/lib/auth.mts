// Admin sessions: a signed, expiring cookie. The signing key is derived from
// ADMIN_PASSWORD, so changing the password signs everyone out.
const enc = new TextEncoder()
const COOKIE = "aev_admin"
export const SESSION_HOURS = 12

function password(): string | null {
  const p = Netlify.env.get("ADMIN_PASSWORD")
  return p && p.length >= 8 ? p : null
}
export const adminConfigured = () => password() !== null

async function hmacKey(pw: string) {
  const raw = await crypto.subtle.digest("SHA-256", enc.encode(`aevora-admin-session:${pw}`))
  return crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign"])
}

const b64url = (buf: ArrayBuffer) =>
  btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "")

async function sign(value: string, pw: string) {
  return b64url(await crypto.subtle.sign("HMAC", await hmacKey(pw), enc.encode(value)))
}

function safeEqual(a: string, b: string) {
  if (a.length !== b.length) return false
  let d = 0
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return d === 0
}

/** Constant-time password check (compares digests, so length doesn't leak). */
export async function checkPassword(given: unknown) {
  const pw = password()
  if (!pw || typeof given !== "string") return false
  const [a, b] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(given)),
    crypto.subtle.digest("SHA-256", enc.encode(pw)),
  ])
  return safeEqual(b64url(a), b64url(b))
}

export async function sessionCookie() {
  const pw = password()!
  const exp = String(Date.now() + SESSION_HOURS * 3600_000)
  const value = `${exp}.${await sign(exp, pw)}`
  return `${COOKIE}=${value}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=${SESSION_HOURS * 3600}`
}

export const clearCookie = () => `${COOKIE}=; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=0`

export async function isAdmin(req: Request) {
  const pw = password()
  if (!pw) return false
  const cookie = req.headers.get("cookie") || ""
  const m = cookie.match(new RegExp(`(?:^|;\\s*)${COOKIE}=([^;]+)`))
  if (!m) return false
  const [exp, sig] = m[1].split(".")
  if (!exp || !sig || !/^\d+$/.test(exp) || Number(exp) < Date.now()) return false
  return safeEqual(sig, await sign(exp, pw))
}
