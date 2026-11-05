import { test } from 'node:test';
import assert from 'node:assert/strict';

const R = new URL('..', import.meta.url).pathname.replace(/\/$/, '');

/* in-memory Blobs with etags */
const stores = new Map();
function memStore(name) {
  if (!stores.has(name)) stores.set(name, new Map());
  const data = stores.get(name); let n = 0;
  return {
    async setJSON(k, v, o = {}) {
      const cur = data.get(k);
      if (o.onlyIfNew && cur) return { modified: false };
      if (o.onlyIfMatch && (!cur || cur.etag !== o.onlyIfMatch)) return { modified: false };
      const etag = `"${name}-${++n}-${Math.random()}"`; data.set(k, { v: structuredClone(v), etag }); return { modified: true, etag };
    },
    async get(k) { const c = data.get(k); return c ? structuredClone(c.v) : null; },
    async getWithMetadata(k) { const c = data.get(k); return c ? { data: structuredClone(c.v), etag: c.etag, metadata: {} } : null; },
    async list() { return { blobs: [...data.keys()].map((key) => ({ key, etag: '' })) }; },
    async delete(k) { data.delete(k); },
  };
}
globalThis.__aevoraStore = memStore;
const env = { ADMIN_PASSWORD: 'correct horse battery' };
globalThis.Netlify = { env: { get: (k) => env[k] } };
const forwarded = [];
globalThis.fetch = async (url, init = {}) => { forwarded.push({ url: String(url), body: init.body }); return new Response('ok'); };

const login = (await import(`${R}/netlify/functions/admin-login.mts`)).default;
const api = (await import(`${R}/netlify/functions/admin-api.mts`)).default;
const preorder = (await import(`${R}/netlify/functions/preorder.mts`)).default;
const signup = (await import(`${R}/netlify/functions/signup.mts`)).default;

const ORIGIN = 'https://aevoradrinks.com';
const post = (fn, path, body) => fn(new Request(ORIGIN + path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }), {});
const call = (method, path, params, { cookie, body } = {}) => api(new Request(ORIGIN + path, {
  method, headers: { 'content-type': 'application/json', ...(cookie ? { cookie } : {}) }, body: body ? JSON.stringify(body) : undefined,
}), { params });

let cookie;
const validPO = {
  items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 2 }, { product: 'chill', colourway: 'vintage-onyx', pack: 4, qty: 1 }],
  name: 'Ada Test', email: 'Ada@Example.com', phone: '+2348012345678', city: 'Lagos', country: 'Nigeria', currency: 'GBP', ageConfirmed: true,
};

test('login rejects wrong password and accepts the right one', async () => {
  const bad = await post(login, '/api/admin-login', { password: 'nope' });
  assert.equal(bad.status, 401);
  assert.equal(bad.headers.get('set-cookie'), null);
  const ok = await post(login, '/api/admin-login', { password: 'correct horse battery' });
  assert.equal(ok.status, 200);
  const sc = ok.headers.get('set-cookie');
  assert.match(sc, /aev_admin=\d+\.[\w-]+; Path=\/; HttpOnly; Secure; SameSite=Strict/);
  cookie = sc.split(';')[0];
});

test('admin API refuses requests without a valid session', async () => {
  assert.equal((await call('GET', '/api/admin/preorders', { resource: 'preorders' })).status, 401);
  const forged = cookie.replace(/\.[\w-]+$/, '.AAAA');
  assert.equal((await call('GET', '/api/admin/preorders', { resource: 'preorders' }, { cookie: forged })).status, 401);
  const expired = `aev_admin=${Date.now() - 1000}.x`;
  assert.equal((await call('GET', '/api/admin/preorders', { resource: 'preorders' }, { cookie: expired })).status, 401);
  const s = await (await call('GET', '/api/admin/session', { resource: 'session' })).json();
  assert.deepEqual(s, { admin: false, configured: true });
  const s2 = await (await call('GET', '/api/admin/session', { resource: 'session' }, { cookie })).json();
  assert.equal(s2.admin, true);
});

test('changing the password signs everyone out', async () => {
  env.ADMIN_PASSWORD = 'a different password';
  assert.equal((await call('GET', '/api/admin/preorders', { resource: 'preorders' }, { cookie })).status, 401);
  env.ADMIN_PASSWORD = 'correct horse battery';
  assert.equal((await call('GET', '/api/admin/preorders', { resource: 'preorders' }, { cookie })).status, 200);
});

test('pre-order is validated, stored and forwarded to Netlify Forms', async () => {
  assert.equal((await post(preorder, '/api/preorder', { ...validPO, ageConfirmed: false })).status, 400, 'CHILL needs age');
  assert.equal((await post(preorder, '/api/preorder', { ...validPO, items: [{ product: 'calm', colourway: 'nope', pack: 12, qty: 1 }] })).status, 400);
  assert.equal((await post(preorder, '/api/preorder', { ...validPO, email: 'bad' })).status, 400);
  const before = forwarded.length;
  const res = await post(preorder, '/api/preorder', validPO);
  const j = await res.json();
  assert.equal(res.status, 200); assert.match(j.reference, /^PO-/);
  const fwd = forwarded.slice(before);
  assert.equal(fwd.length, 1);
  const f = new URLSearchParams(fwd[0].body);
  assert.equal(f.get('form-name'), 'pre-order');
  assert.match(f.get('items'), /2 × CALM 12-pack \(Rose Lilac\)/);
  // honeypot: accepted silently but not stored
  const n = stores.get('preorders').size;
  await post(preorder, '/api/preorder', { ...validPO, 'bot-field': 'spam' });
  assert.equal(stores.get('preorders').size, n);
});

test('admin lists pre-orders newest first and updates status and note', async () => {
  await new Promise((r) => setTimeout(r, 5));
  await post(preorder, '/api/preorder', { ...validPO, name: 'Second Person', items: [{ product: 'calm', colourway: 'vintage-onyx', pack: 24, qty: 1 }], ageConfirmed: false });
  const { preorders } = await (await call('GET', '/api/admin/preorders', { resource: 'preorders' }, { cookie })).json();
  assert.equal(preorders.length, 2);
  assert.equal(preorders[0].name, 'Second Person');
  assert.equal(preorders[1].email, 'ada@example.com');
  const id = preorders[1].id;
  let r = await call('PATCH', `/api/admin/preorders/${id}`, { resource: 'preorders', id }, { cookie, body: { status: 'confirmed', note: 'Called, wants December' } });
  assert.equal(r.status, 200);
  const { preorder: upd } = await r.json();
  assert.equal(upd.status, 'confirmed'); assert.equal(upd.note, 'Called, wants December');
  r = await call('PATCH', `/api/admin/preorders/${id}`, { resource: 'preorders', id }, { cookie, body: { status: 'shipped' } });
  assert.equal(r.status, 400);
  r = await api(new Request(`${ORIGIN}/api/admin/preorders/${id}`, { method: 'PATCH', headers: { cookie, 'content-type': 'application/x-www-form-urlencoded' }, body: 'status=cancelled' }), { params: { resource: 'preorders', id } });
  assert.equal(r.status, 415, 'non-JSON writes refused');
});

test('sign-ups are de-duplicated and listed', async () => {
  const a = await (await post(signup, '/api/signup', { email: 'Fan@Example.com' })).json();
  const b = await (await post(signup, '/api/signup', { email: 'fan@example.com' })).json();
  assert.equal(a.alreadySignedUp, false); assert.equal(b.alreadySignedUp, true);
  assert.equal((await post(signup, '/api/signup', { email: 'x' })).status, 400);
  const { signups } = await (await call('GET', '/api/admin/signups', { resource: 'signups' }, { cookie })).json();
  assert.deepEqual(signups.map((s) => s.email), ['fan@example.com']);
});

test('economics model saves and loads', async () => {
  let r = await (await call('GET', '/api/admin/economics', { resource: 'economics' }, { cookie })).json();
  assert.equal(r.model, null);
  const model = { products: { calm: { boxes: { 6: 16200 } } }, launch: { cans: 4000 } };
  assert.equal((await call('PUT', '/api/admin/economics', { resource: 'economics' }, { cookie, body: { model } })).status, 200);
  r = await (await call('GET', '/api/admin/economics', { resource: 'economics' }, { cookie })).json();
  assert.equal(r.model.launch.cans, 4000);
});

test('logout clears the cookie; login refuses when no password is configured', async () => {
  const out = await post(login, '/api/admin-logout', {});
  assert.match(out.headers.get('set-cookie'), /Max-Age=0/);
  delete env.ADMIN_PASSWORD;
  assert.equal((await post(login, '/api/admin-login', { password: 'anything' })).status, 503);
  env.ADMIN_PASSWORD = 'correct horse battery';
});
