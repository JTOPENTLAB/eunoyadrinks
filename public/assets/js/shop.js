/* EUNÓYA — shop, bag and checkout */
import { CURRENCIES, DEFAULT_CURRENCY, PACKS, PRODUCTS, MAX_QTY_PER_LINE, unitPrice, deliveryFee, formatMoney } from './catalog.js';

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
};

/* ---------- state ---------- */
let currency = CURRENCIES[store.get('eunoya-currency')] ? store.get('eunoya-currency') : DEFAULT_CURRENCY;
let bag = Array.isArray(store.get('eunoya-bag')) ? store.get('eunoya-bag') : [];
bag = bag.filter((l) => PRODUCTS[l.product] && PRODUCTS[l.product].colourways[l.colourway] && PACKS[l.pack]);

const save = () => { store.set('eunoya-bag', bag); store.set('eunoya-currency', currency); };
const lineKey = (l) => `${l.product}|${l.colourway}|${l.pack}`;
const bagCount = () => bag.reduce((n, l) => n + l.qty, 0);
const hasAlcohol = () => bag.some((l) => PRODUCTS[l.product].alcoholic);

/* ---------- product cards ---------- */
const grid = $('.js-shop-grid');
const selection = {};

function renderShop() {
  grid.innerHTML = Object.values(PRODUCTS).map((p) => {
    const firstColour = Object.keys(p.colourways)[0];
    selection[p.id] = selection[p.id] || { colourway: firstColour, pack: 12, qty: 1 };
    const sel = selection[p.id];
    const c = p.colourways[sel.colourway];
    return `
    <article class="buy reveal is-in ${p.alcoholic ? 'buy--dark' : ''}" data-product="${p.id}">
      <figure class="buy__media"><img src="${c.image}" alt="${esc(p.name)} in ${esc(c.name)}" loading="lazy" width="760" height="1150"></figure>
      <div class="buy__body">
        <p class="product-card__num">${esc(p.note)}</p>
        <h3>${esc(p.name)}</h3>
        <p class="product-card__flavour">${esc(p.flavour)}</p>

        <p class="swatch-label">Colourway &mdash; <span class="buy__colour">${esc(c.name)}</span></p>
        <div class="swatches" role="radiogroup" aria-label="${esc(p.name)} colourways">
          ${Object.entries(p.colourways).map(([k, v]) => `<button type="button" class="swatch ${k === sel.colourway ? 'is-active' : ''}" role="radio" aria-checked="${k === sel.colourway}" style="--c:${v.swatch}" data-colourway="${k}" aria-label="${esc(v.name)}"></button>`).join('')}
        </div>

        <p class="swatch-label">Pack</p>
        <div class="packs" role="radiogroup" aria-label="Pack size">
          ${Object.values(PACKS).map((pk) => {
            const price = unitPrice(p.id, pk.size, currency);
            return `<button type="button" class="pack ${pk.size === sel.pack ? 'is-active' : ''}" role="radio" aria-checked="${pk.size === sel.pack}" data-pack="${pk.size}">
              <span>${pk.label}</span><small>${price === null ? 'Coming soon' : formatMoney(price, currency)}</small></button>`;
          }).join('')}
        </div>

        <div class="buy__row">
          <div class="qty" aria-label="Quantity">
            <button type="button" data-step="-1" aria-label="Fewer">−</button>
            <output>${sel.qty}</output>
            <button type="button" data-step="1" aria-label="More">+</button>
          </div>
          <button type="button" class="btn btn--gold buy__add"></button>
        </div>
      </div>
    </article>`;
  }).join('');
  $$('.buy', grid).forEach(updateCard);
}

function updateCard(card) {
  const p = PRODUCTS[card.dataset.product];
  const sel = selection[p.id];
  const price = unitPrice(p.id, sel.pack, currency);
  const add = $('.buy__add', card);
  add.disabled = price === null;
  add.textContent = price === null ? 'Coming soon' : `Add to bag · ${formatMoney(price * sel.qty, currency)}`;
  $('output', card).textContent = sel.qty;
}

grid.addEventListener('click', (e) => {
  const card = e.target.closest('.buy');
  if (!card) return;
  const p = PRODUCTS[card.dataset.product];
  const sel = selection[p.id];

  const sw = e.target.closest('[data-colourway]');
  if (sw) {
    sel.colourway = sw.dataset.colourway;
    const c = p.colourways[sel.colourway];
    $$('[data-colourway]', card).forEach((b) => { const on = b === sw; b.classList.toggle('is-active', on); b.setAttribute('aria-checked', on); });
    $('.buy__colour', card).textContent = c.name;
    const img = $('.buy__media img', card);
    img.classList.add('is-swapping');
    setTimeout(() => { img.src = c.image; img.alt = `${p.name} in ${c.name}`; img.onload = () => img.classList.remove('is-swapping'); if (img.complete) img.classList.remove('is-swapping'); }, 250);
    return;
  }
  const pk = e.target.closest('[data-pack]');
  if (pk) {
    sel.pack = Number(pk.dataset.pack);
    $$('[data-pack]', card).forEach((b) => { const on = b === pk; b.classList.toggle('is-active', on); b.setAttribute('aria-checked', on); });
    updateCard(card);
    return;
  }
  const step = e.target.closest('[data-step]');
  if (step) {
    sel.qty = Math.min(MAX_QTY_PER_LINE, Math.max(1, sel.qty + Number(step.dataset.step)));
    updateCard(card);
    return;
  }
  if (e.target.closest('.buy__add')) {
    if (unitPrice(p.id, sel.pack, currency) === null) return;
    const line = { product: p.id, colourway: sel.colourway, pack: sel.pack, qty: sel.qty };
    const existing = bag.find((l) => lineKey(l) === lineKey(line));
    if (existing) existing.qty = Math.min(MAX_QTY_PER_LINE, existing.qty + line.qty);
    else bag.push(line);
    sel.qty = 1;
    updateCard(card);
    save();
    renderBag();
    bump();
    openBag();
  }
});

/* ---------- currency ---------- */
const currencySelect = $('.js-currency');
currencySelect.value = currency;
currencySelect.addEventListener('change', () => {
  currency = currencySelect.value;
  save();
  renderShop();
  renderBag();
});

/* ---------- bag ---------- */
const drawer = $('#bag');
const overlay = $('.bag-overlay');
let lastFocus = null;

function totals() {
  let subtotal = 0;
  let unavailable = false;
  for (const l of bag) {
    const price = unitPrice(l.product, l.pack, currency);
    if (price === null) unavailable = true; else subtotal += price * l.qty;
  }
  const delivery = deliveryFee(currency);
  return { subtotal, delivery, total: subtotal + (delivery || 0), unavailable: unavailable || delivery === null };
}

function renderBag() {
  $('.js-bag-count').textContent = bagCount();
  $('.js-bag-count').hidden = bagCount() === 0;
  const empty = bag.length === 0;
  $('.js-bag-empty').hidden = !empty;
  $('.js-bag-foot').hidden = empty;
  $('.js-bag-lines').innerHTML = bag.map((l, i) => {
    const p = PRODUCTS[l.product];
    const c = p.colourways[l.colourway];
    const price = unitPrice(l.product, l.pack, currency);
    return `<li class="bag-line">
      <img src="${c.image}" alt="" width="64" height="96">
      <div class="bag-line__info">
        <strong>${esc(p.name)} <span>${esc(PACKS[l.pack].label)}</span></strong>
        <em>${esc(c.name)}</em>
        <div class="qty qty--small" aria-label="Quantity">
          <button type="button" data-line="${i}" data-step="-1" aria-label="Fewer">−</button>
          <output>${l.qty}</output>
          <button type="button" data-line="${i}" data-step="1" aria-label="More">+</button>
        </div>
      </div>
      <div class="bag-line__price">
        <span>${price === null ? 'Unavailable' : formatMoney(price * l.qty, currency)}</span>
        <button type="button" class="bag-line__remove" data-remove="${i}">Remove</button>
      </div>
    </li>`;
  }).join('');
  const t = totals();
  $('.js-subtotal').textContent = formatMoney(t.subtotal, currency);
  $('.js-delivery').textContent = t.delivery === null ? 'Not available yet' : t.delivery === 0 ? 'Free' : formatMoney(t.delivery, currency);
  $('.js-total').textContent = formatMoney(t.total, currency);
  $('.js-total-2').textContent = formatMoney(t.total, currency);
  const btn = $('.js-to-checkout');
  btn.disabled = t.unavailable;
  btn.textContent = t.unavailable ? `Not available in ${currency} yet` : 'Checkout';
  $('.js-age-row').hidden = !hasAlcohol();
}

$('.js-bag-lines').addEventListener('click', (e) => {
  const step = e.target.closest('[data-step]');
  if (step) {
    const l = bag[Number(step.dataset.line)];
    l.qty = Math.min(MAX_QTY_PER_LINE, Math.max(1, l.qty + Number(step.dataset.step)));
  }
  const rm = e.target.closest('[data-remove]');
  if (rm) bag.splice(Number(rm.dataset.remove), 1);
  if (step || rm) { save(); renderBag(); if (!bag.length) showView('bag'); }
});

function showView(which) {
  $('.js-view-bag').hidden = which !== 'bag';
  $('.js-view-checkout').hidden = which !== 'checkout';
  $('.js-bag-title').textContent = which === 'bag' ? 'Your bag' : 'Delivery & payment';
  drawer.scrollTop = 0;
}

function openBag() {
  lastFocus = document.activeElement;
  overlay.hidden = false;
  drawer.removeAttribute('inert');
  drawer.setAttribute('aria-hidden', 'false');
  requestAnimationFrame(() => document.body.classList.add('bag-open'));
  $('.bag__close', drawer).focus();
}
function closeBag() {
  document.body.classList.remove('bag-open');
  drawer.setAttribute('aria-hidden', 'true');
  drawer.setAttribute('inert', '');
  setTimeout(() => { overlay.hidden = true; showView('bag'); }, 500);
  if (lastFocus) lastFocus.focus();
}
function bump() {
  const b = $('.js-bag-open');
  b.classList.remove('is-bump'); void b.offsetWidth; b.classList.add('is-bump');
}

$('.js-bag-open').addEventListener('click', openBag);
$$('.js-bag-close').forEach((el) => el.addEventListener('click', closeBag));
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && document.body.classList.contains('bag-open')) closeBag(); });
$('.js-to-checkout').addEventListener('click', () => showView('checkout'));
$('.js-to-bag').addEventListener('click', () => showView('bag'));

/* ---------- checkout ---------- */
const form = $('.js-view-checkout');
const savedCustomer = store.get('eunoya-customer');
if (savedCustomer) Object.entries(savedCustomer).forEach(([k, v]) => { if (form.elements[k] && k !== 'age') form.elements[k].value = v; });

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const status = $('.js-checkout-status');
  const btn = $('button[type="submit"]', form);
  status.classList.remove('is-ok');
  if (!form.reportValidity()) return;
  if (hasAlcohol() && !form.elements.age.checked) { status.textContent = 'Please confirm you are of legal drinking age to buy CHILL.'; return; }

  const customer = {};
  ['name', 'email', 'phone', 'address', 'city', 'region', 'postcode', 'country', 'notes'].forEach((k) => { customer[k] = form.elements[k].value.trim(); });
  store.set('eunoya-customer', customer);

  btn.disabled = true;
  status.textContent = 'Taking you to secure payment…';
  try {
    const res = await fetch('/api/checkout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ currency, items: bag, customer, ageConfirmed: hasAlcohol() ? form.elements.age.checked : false }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.link) throw new Error(data.error || 'Payment could not be started.');
    window.location.href = data.link;
  } catch (err) {
    status.textContent = err.message || 'Payment could not be started. Please try again.';
    btn.disabled = false;
  }
});

/* ---------- init ---------- */
renderShop();
renderBag();
if (location.hash === '#bag') openBag();
