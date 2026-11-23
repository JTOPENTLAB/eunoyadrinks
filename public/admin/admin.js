/* Yunóya admin */
import { PRODUCTS } from '/assets/js/catalog.js';
import { mountEconomics } from '/admin/economics.js';

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const NUM = new Intl.NumberFormat('en-GB');
const DATE = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const when = (iso) => (iso ? DATE.format(new Date(iso)) : '');
const STATUSES = { new: 'New', contacted: 'Contacted', confirmed: 'Confirmed', cancelled: 'Cancelled' };
const SYMBOL = { NGN: '₦', GBP: '£', USD: '$' };

const state = { preorders: [], signups: [], orders: [], filter: 'all', query: '', econMounted: false };

/* ---------- API ---------- */
async function api(path, opts = {}) {
  const res = await fetch(path, { credentials: 'same-origin', ...opts, headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) } });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && path !== '/api/admin-login') { showLogin('Your session ended. Please sign in again.'); throw new Error('signed-out'); }
  if (!res.ok) throw new Error(data.error || `Something went wrong (${res.status}).`);
  return data;
}

let toastTimer;
function toast(msg, error = false) {
  const t = $('#toast');
  t.textContent = msg; t.classList.toggle('is-error', error); t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 3200);
}

/* ---------- sign in ---------- */
function showLogin(note) {
  $('#app').hidden = true; $('#login').hidden = false;
  if (note) $('#login-note').textContent = note;
  $('#password').focus();
}
$('#login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = $('button', e.target), status = $('#login-status');
  btn.disabled = true; status.textContent = '';
  try {
    await api('/api/admin-login', { method: 'POST', body: JSON.stringify({ password: $('#password').value }) });
    $('#password').value = '';
    await start();
  } catch (err) { status.textContent = err.message; }
  finally { btn.disabled = false; }
});
$('#logout').addEventListener('click', async () => {
  await fetch('/api/admin-logout', { method: 'POST', headers: { 'Content-Type': 'application/json' } }).catch(() => {});
  showLogin('You have signed out.');
});

/* ---------- data ---------- */
async function load() {
  const [p, s, o] = await Promise.all([api('/api/admin/preorders'), api('/api/admin/signups'), api('/api/admin/orders')]);
  state.preorders = p.preorders; state.signups = s.signups; state.orders = o.orders;
  $('#count-preorders').textContent = state.preorders.filter((x) => x.status === 'new').length || '';
  $('#count-signups').textContent = state.signups.length || '';
  $('#count-orders').textContent = state.orders.filter((x) => x.status === 'paid').length || '';
  $('#updated').textContent = `Updated ${when(new Date().toISOString())}`;
  renderOverview(); renderPreorders(); renderSignups(); renderOrders();
}
$('#refresh').addEventListener('click', () => load().then(() => toast('Up to date')).catch((e) => e.message !== 'signed-out' && toast(e.message, true)));

/* ---------- overview ---------- */
const cansOf = (l) => l.qty * l.pack;
function renderOverview() {
  const active = state.preorders.filter((p) => p.status !== 'cancelled');
  const cans = { calm: 0, chill: 0 };
  const byColour = {};
  for (const p of active) for (const l of p.lines) {
    cans[l.product] = (cans[l.product] || 0) + cansOf(l);
    const k = `${l.product}|${l.colourName}`;
    byColour[k] = (byColour[k] || 0) + cansOf(l);
  }
  const paid = state.orders.filter((o) => o.status === 'paid');
  const revenue = paid.reduce((acc, o) => { acc[o.currency] = (acc[o.currency] || 0) + o.total; return acc; }, {});
  const revText = Object.entries(revenue).map(([c, v]) => SYMBOL[c] + NUM.format(v)).join(' · ') || 'No sales yet';
  $('#kpis').innerHTML = `
    <div><dt>Pre-orders</dt><dd>${NUM.format(active.length)}</dd><small>${state.preorders.filter((p) => p.status === 'new').length} new to contact</small></div>
    <div><dt>Cans reserved</dt><dd>${NUM.format(cans.calm + cans.chill)}</dd><small>CALM ${NUM.format(cans.calm)} · CHILL ${NUM.format(cans.chill)}</small></div>
    <div><dt>First Release list</dt><dd>${NUM.format(state.signups.length)}</dd><small>email sign-ups</small></div>
    <div><dt>Paid orders</dt><dd>${NUM.format(paid.length)}</dd><small>${revText}</small></div>`;

  // Every colourway actually reserved, including names retired from the catalogue
  const rows = Object.entries(byColour).map(([k, n]) => { const [pid, colour] = k.split('|'); return [PRODUCTS[pid]?.name || pid.toUpperCase(), colour, n]; })
    .sort((a, b) => a[0].localeCompare(b[0]) || b[2] - a[2]);
  const used = rows.filter((r) => r[2] > 0);
  $('#reserved').innerHTML = used.length
    ? `<tr><th>Drink</th><th>Colourway</th><th class="r">Cans</th></tr>${used.map((r) => `<tr><td>${r[0]}</td><td>${esc(r[1])}</td><td class="r">${NUM.format(r[2])}</td></tr>`).join('')}
       <tr class="total"><td>Total</td><td></td><td class="r">${NUM.format(cans.calm + cans.chill)}</td></tr>`
    : '<tr><td class="empty">No cans reserved yet. Pre-orders from the website appear here.</td></tr>';
  $('#latest').innerHTML = state.preorders.slice(0, 6).map((p) => `<li><a href="#preorders" data-focus="${esc(p.id)}"><strong>${esc(p.name)}</strong> · ${esc(p.city)}</a><span><span class="pill s-${p.status}">${STATUSES[p.status]}</span></span></li>`).join('')
    || '<li class="empty">No pre-orders yet.</li>';
}

/* ---------- pre-orders ---------- */
function filtered() {
  const q = state.query.trim().toLowerCase();
  return state.preorders.filter((p) => (state.filter === 'all' || p.status === state.filter)
    && (!q || [p.id, p.name, p.email, p.phone, p.city, p.country].join(' ').toLowerCase().includes(q)));
}
function renderFilter() {
  const counts = state.preorders.reduce((a, p) => { a[p.status] = (a[p.status] || 0) + 1; return a; }, {});
  $('#status-filter').innerHTML = [['all', 'All', state.preorders.length], ...Object.entries(STATUSES).map(([k, v]) => [k, v, counts[k] || 0])]
    .map(([k, v, n]) => `<button type="button" class="chip ${state.filter === k ? 'is-active' : ''}" data-filter="${k}" aria-pressed="${state.filter === k}">${v} ${n}</button>`).join('');
}
function renderPreorders() {
  renderFilter();
  const list = filtered();
  $('#preorder-list').innerHTML = list.length ? list.map((p) => `
    <article class="po s-${p.status}" id="po-${esc(p.id)}">
      <div class="po__body">
        <div class="po__who">
          <strong>${esc(p.name)}</strong>
          <a href="mailto:${esc(p.email)}">${esc(p.email)}</a><br>
          <a href="tel:${esc(p.phone)}">${esc(p.phone)}</a>
          <p class="po__meta">${esc(p.city)}, ${esc(p.country)} · pays in ${esc(p.currency)}<br>${esc(p.id)} · ${when(p.createdAt)}</p>
        </div>
        <div>
          <ul class="po__items">${p.lines.map((l) => `<li>${l.qty} × ${esc(l.name)} ${esc(l.packLabel)} <em>${esc(l.colourName)}</em></li>`).join('')}</ul>
          <p class="po__meta">${NUM.format(p.lines.reduce((s, l) => s + cansOf(l), 0))} cans${p.ageConfirmed ? ' · age confirmed' : ''}</p>
          ${p.notes ? `<p class="po__notes">“${esc(p.notes)}”</p>` : ''}
        </div>
        <div class="po__actions">
          <label class="field"><span>Status</span><select data-status="${esc(p.id)}">${Object.entries(STATUSES).map(([k, v]) => `<option value="${k}" ${p.status === k ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
          <label class="field"><span>Your note</span><textarea data-note="${esc(p.id)}" placeholder="e.g. Called 6 Nov, wants delivery in December">${esc(p.note)}</textarea></label>
        </div>
      </div>
    </article>`).join('')
    : `<p class="empty">${state.preorders.length ? 'No pre-orders match this filter.' : 'No pre-orders yet. When customers reserve on the website they appear here.'}</p>`;
}
async function patchPreorder(id, change) {
  try {
    const { preorder } = await api(`/api/admin/preorders/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify(change) });
    const i = state.preorders.findIndex((p) => p.id === id);
    state.preorders[i] = preorder;
    toast('Saved');
    renderOverview(); renderFilter();
    $('#count-preorders').textContent = state.preorders.filter((x) => x.status === 'new').length || '';
    const card = $(`#po-${CSS.escape(id)}`); if (card) card.className = `po s-${preorder.status}`;
  } catch (e) { if (e.message !== 'signed-out') toast(e.message, true); }
}
$('#preorder-list').addEventListener('change', (e) => {
  const s = e.target.closest('[data-status]'); if (s) patchPreorder(s.dataset.status, { status: s.value });
  const n = e.target.closest('[data-note]'); if (n) patchPreorder(n.dataset.note, { note: n.value });
});
$('#status-filter').addEventListener('click', (e) => { const b = e.target.closest('[data-filter]'); if (b) { state.filter = b.dataset.filter; renderPreorders(); } });
$('#search').addEventListener('input', (e) => { state.query = e.target.value; renderPreorders(); });
$('#latest').addEventListener('click', (e) => {
  const a = e.target.closest('[data-focus]'); if (!a) return;
  state.filter = 'all'; state.query = ''; $('#search').value = '';
  setTimeout(() => { renderPreorders(); $(`#po-${CSS.escape(a.dataset.focus)}`)?.scrollIntoView({ block: 'center' }); }, 0);
});

/* ---------- sign-ups & orders ---------- */
function renderSignups() {
  $('#signup-table').innerHTML = state.signups.length
    ? `<tr><th>Email</th><th>Signed up</th></tr>${state.signups.map((s) => `<tr><td><a href="mailto:${esc(s.email)}">${esc(s.email)}</a></td><td>${when(s.createdAt)}</td></tr>`).join('')}`
    : '<tr><td class="empty">No sign-ups yet. Emails from the First Release form appear here.</td></tr>';
}
function renderOrders() {
  $('#order-table').innerHTML = state.orders.length
    ? `<tr><th>Order</th><th>Customer</th><th>Items</th><th class="r">Total</th><th>Status</th></tr>${state.orders.map((o) => `<tr>
        <td>${esc(o.reference)}<br><span class="muted">${when(o.paidAt || o.createdAt)}</span></td>
        <td>${esc(o.customer?.name)}<br><span class="muted">${esc(o.customer?.email)}</span></td>
        <td>${(o.lines || []).map((l) => `${l.qty} × ${esc(l.name)} ${esc(l.packLabel)} (${esc(l.colourName)})`).join('<br>')}</td>
        <td class="r">${SYMBOL[o.currency] || ''}${NUM.format(o.total)}</td><td><span class="pill s-${o.status}">${esc(o.status)}</span></td></tr>`).join('')}`
    : '<tr><td class="empty">No paid orders yet. They appear here once the shop and Flutterwave payments are live.</td></tr>';
}

/* ---------- CSV ---------- */
function download(name, rows) {
  const csv = rows.map((r) => r.map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const stamp = () => new Date().toISOString().slice(0, 10);
$('#export-preorders').addEventListener('click', () => download(`yunoya-preorders-${stamp()}.csv`, [
  ['Reference', 'Date', 'Status', 'Name', 'Email', 'Phone', 'City', 'Country', 'Currency', 'Items', 'Total cans', 'Customer notes', 'Your note'],
  ...filtered().map((p) => [p.id, p.createdAt, STATUSES[p.status], p.name, p.email, p.phone, p.city, p.country, p.currency,
    p.lines.map((l) => `${l.qty} x ${l.name} ${l.packLabel} (${l.colourName})`).join('; '), p.lines.reduce((s, l) => s + cansOf(l), 0), p.notes, p.note]),
]));
$('#export-signups').addEventListener('click', () => download(`yunoya-signups-${stamp()}.csv`, [['Email', 'Signed up'], ...state.signups.map((s) => [s.email, s.createdAt])]));

/* ---------- economics ---------- */
let saveTimer;
async function mountEcon() {
  if (state.econMounted) return;
  state.econMounted = true;
  const { model } = await api('/api/admin/economics').catch(() => ({ model: null }));
  mountEconomics($('#economics'), model, (m) => {
    $('#econ-saved').textContent = 'Saving…';
    clearTimeout(saveTimer);
    saveTimer = setTimeout(async () => {
      try { await api('/api/admin/economics', { method: 'PUT', body: JSON.stringify({ model: m }) }); $('#econ-saved').textContent = `Saved ${when(new Date().toISOString())}`; }
      catch (e) { if (e.message !== 'signed-out') { $('#econ-saved').textContent = 'Not saved'; toast(e.message, true); } }
    }, 700);
  });
}

/* ---------- routing ---------- */
const VIEWS = ['overview', 'preorders', 'signups', 'orders', 'economics'];
function route() {
  const v = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
  $$('.view').forEach((s) => { s.hidden = s.dataset.view !== v; });
  $$('.tabs a').forEach((a) => { const on = a.dataset.view === v; a.classList.toggle('is-active', on); a.toggleAttribute('aria-current', on); });
  if (v === 'economics') mountEcon();
}
window.addEventListener('hashchange', route);

/* ---------- start ---------- */
async function start() {
  $('#login').hidden = true; $('#app').hidden = false;
  route();
  try { await load(); } catch (e) { if (e.message !== 'signed-out') toast(e.message, true); }
}
(async () => {
  try {
    const s = await api('/api/admin/session');
    if (s.admin) return start();
    showLogin(s.configured ? null : 'The admin password has not been set up yet. Add ADMIN_PASSWORD in Netlify, then redeploy.');
  } catch { showLogin(); }
})();
