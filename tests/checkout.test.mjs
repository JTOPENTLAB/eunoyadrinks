import { test, mock } from 'node:test';
import assert from 'node:assert/strict';

const R = new URL('..', import.meta.url).pathname.replace(/\/$/, '');
// in-memory blob store with etags
const data = new Map(); let etagN = 0;
const store = {
  async setJSON(k, v, o = {}) {
    const cur = data.get(k);
    if (o.onlyIfNew && cur) return { modified: false };
    if (o.onlyIfMatch && (!cur || cur.etag !== o.onlyIfMatch)) return { modified: false };
    const etag = `"${++etagN}"`; data.set(k, { v: structuredClone(v), etag }); return { modified: true, etag };
  },
  async get(k) { const c = data.get(k); return c ? structuredClone(c.v) : null; },
  async getWithMetadata(k) { const c = data.get(k); return c ? { data: structuredClone(c.v), etag: c.etag, metadata: {} } : null; },
};
mock.module('@netlify/blobs', { namedExports: { getStore: () => store } });
const env = { FLW_SECRET_KEY: 'FLWSECK_TEST-x', FLW_WEBHOOK_HASH: 'hash123' };
globalThis.Netlify = { env: { get: (k) => env[k] } };

// give the catalogue prices for the test
const cat = await import(`${R}/public/assets/js/catalog.js`);
cat.PRODUCTS.calm.prices[12] = { NGN: 30000, GBP: 30, USD: 36 };
cat.PRODUCTS.chill.prices[4] = { NGN: 12000, GBP: 12.5, USD: 15 };
cat.DELIVERY.NGN = 5000; cat.DELIVERY.GBP = 4.99; cat.DELIVERY.USD = 0;

const calls = []; let verifyReply;
globalThis.fetch = async (url, init = {}) => {
  calls.push({ url: String(url), init });
  if (String(url).endsWith('/v3/payments')) return Response.json({ status: 'success', data: { link: 'https://checkout.flutterwave.com/pay/abc' } });
  if (String(url).includes('/verify')) return Response.json(verifyReply);
  if (String(url).endsWith('/order-record.html')) return new Response('ok');
  throw new Error('unexpected fetch ' + url);
};

const checkout = (await import(`${R}/netlify/functions/checkout.mts`)).default;
const verify = (await import(`${R}/netlify/functions/verify-order.mts`)).default;
const webhook = (await import(`${R}/netlify/functions/flutterwave-webhook.mts`)).default;

const customer = { name: 'Ada Test', email: 'ada@example.com', phone: '+2348012345678', address: '1 Marina', city: 'Lagos', region: 'Lagos', postcode: '', country: 'Nigeria' };
const post = (body) => checkout(new Request('https://aevoradrinks.com/api/checkout', { method: 'POST', body: JSON.stringify(body) }), {});

test('prices server-side and ignores client prices', async () => {
  const res = await post({ currency: 'GBP', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 2, price: 1 }], customer });
  const j = await res.json();
  assert.equal(res.status, 200, JSON.stringify(j));
  assert.equal(j.link, 'https://checkout.flutterwave.com/pay/abc');
  const sent = JSON.parse(calls.at(-1).init.body);
  assert.equal(sent.amount, 64.99); assert.equal(sent.currency, 'GBP');
  assert.equal(sent.redirect_url, 'https://aevoradrinks.com/order/');
  assert.equal(calls.at(-1).init.headers.Authorization, 'Bearer FLWSECK_TEST-x');
});

test('rejects unpriced pack, bad currency, bad qty', async () => {
  for (const body of [
    { currency: 'NGN', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 24, qty: 1 }], customer },
    { currency: 'EUR', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 1 }], customer },
    { currency: 'NGN', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 0 }], customer },
    { currency: 'NGN', items: [{ product: 'calm', colourway: 'nope', pack: 12, qty: 1 }], customer },
    { currency: 'NGN', items: [], customer },
  ]) assert.equal((await post(body)).status, 400);
});

test('CHILL requires age confirmation', async () => {
  const items = [{ product: 'chill', colourway: 'vintage-onyx', pack: 4, qty: 1 }];
  assert.equal((await post({ currency: 'NGN', items, customer })).status, 400);
  assert.equal((await post({ currency: 'NGN', items, customer, ageConfirmed: true })).status, 200);
});

test('validates customer', async () => {
  const r = await post({ currency: 'NGN', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 1 }], customer: { ...customer, email: 'bad' } });
  assert.equal(r.status, 400);
});

test('verify marks paid only when Flutterwave confirms matching amount', async () => {
  const res = await post({ currency: 'NGN', items: [{ product: 'calm', colourway: 'vintage-onyx', pack: 12, qty: 1 }], customer });
  const { reference } = await res.json();
  const v = (id) => verify(new Request(`https://aevoradrinks.com/api/verify-order?tx_ref=${reference}&transaction_id=${id}`), {});
  verifyReply = { status: 'success', data: { id: 77, status: 'successful', tx_ref: reference, currency: 'NGN', amount: 100 } };
  let j = await (await v(77)).json();
  assert.equal(j.order.status, 'pending', 'underpaid must not be paid');
  verifyReply = { status: 'success', data: { id: 77, status: 'successful', tx_ref: 'AEV-OTHER', currency: 'NGN', amount: 35000 } };
  j = await (await v(77)).json(); assert.equal(j.order.status, 'pending', 'wrong tx_ref');
  verifyReply = { status: 'success', data: { id: 77, status: 'successful', tx_ref: reference, currency: 'NGN', amount: 35000 } };
  const before = calls.filter(c => c.url.endsWith('order-record.html')).length;
  j = await (await v(77)).json();
  assert.equal(j.order.status, 'paid'); assert.equal(j.order.total, 35000);
  // second verify + webhook must not record the order twice
  await v(77);
  const wh = await webhook(new Request('https://aevoradrinks.com/api/flutterwave-webhook', { method: 'POST', headers: { 'verif-hash': 'hash123' }, body: JSON.stringify({ data: { id: 77, tx_ref: reference } }) }), {});
  assert.equal(wh.status, 200);
  const after = calls.filter(c => c.url.endsWith('order-record.html'));
  assert.equal(after.length - before, 1, 'order recorded exactly once');
  const form = new URLSearchParams(after.at(-1).init.body);
  assert.equal(form.get('form-name'), 'orders'); assert.match(form.get('items'), /CALM 12-pack \(Vintage Onyx\)/);
});

test('webhook rejects bad hash and marks paid when verified', async () => {
  const res = await post({ currency: 'USD', items: [{ product: 'calm', colourway: 'vintage-onyx', pack: 12, qty: 1 }], customer });
  const { reference } = await res.json();
  const call = (hash) => webhook(new Request('https://aevoradrinks.com/api/flutterwave-webhook', { method: 'POST', headers: hash ? { 'verif-hash': hash } : {}, body: JSON.stringify({ data: { id: 88, tx_ref: reference } }) }), {});
  assert.equal((await call('wrong')).status, 401);
  assert.equal((await call()).status, 401);
  verifyReply = { status: 'success', data: { id: 88, status: 'successful', tx_ref: reference, currency: 'USD', amount: 36 } };
  assert.equal((await call('hash123')).status, 200);
  assert.equal((await store.get(reference)).status, 'paid');
});

test('checkout refuses when secret key missing', async () => {
  delete env.FLW_SECRET_KEY;
  const r = await post({ currency: 'NGN', items: [{ product: 'calm', colourway: 'rose-lilac', pack: 12, qty: 1 }], customer });
  assert.equal(r.status, 503);
  env.FLW_SECRET_KEY = 'FLWSECK_TEST-x';
});
