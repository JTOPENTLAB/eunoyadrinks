/* EUNÓYA — pre-order reservations (no payment taken) */
import { PRODUCTS, PACKS, MAX_QTY_PER_LINE } from './catalog.js';

const form = document.querySelector('.preorder__form');
if (form) {
  const rowsEl = form.querySelector('.js-po-rows');
  const ageRow = form.querySelector('.js-po-age');
  const status = form.querySelector('.form__status');
  const btn = form.querySelector('button[type="submit"]');
  const MAX_ROWS = 8;
  let uid = 0;

  const opts = (entries, selected) => entries
    .map(([value, label]) => `<option value="${value}"${value === selected ? ' selected' : ''}>${label}</option>`).join('');

  function addRow(productId = 'calm') {
    if (rowsEl.children.length >= MAX_ROWS) return;
    const id = ++uid;
    const row = document.createElement('div');
    row.className = 'po-row';
    row.innerHTML = `
      <label class="field"><span>Drink</span>
        <select class="js-po-product" aria-label="Drink">${opts(Object.values(PRODUCTS).map((p) => [p.id, `${p.name} · ${p.flavour}`]), productId)}</select></label>
      <label class="field"><span>Colourway</span><select class="js-po-colour" aria-label="Colourway"></select></label>
      <label class="field"><span>Pack</span>
        <select class="js-po-pack" aria-label="Pack">${opts(Object.values(PACKS).map((pk) => [String(pk.size), pk.label]), '12')}</select></label>
      <label class="field po-row__qty"><span>Qty</span><input class="js-po-qty" type="number" min="1" max="${MAX_QTY_PER_LINE}" value="1" inputmode="numeric" aria-label="Quantity"></label>
      <button type="button" class="po-row__remove js-po-remove" aria-label="Remove this drink">&times;</button>`;
    row.dataset.id = id;
    rowsEl.appendChild(row);
    fillColours(row);
    update();
  }

  function fillColours(row) {
    const p = PRODUCTS[row.querySelector('.js-po-product').value];
    row.querySelector('.js-po-colour').innerHTML = opts(Object.entries(p.colourways).map(([k, c]) => [k, c.name]));
  }

  function hasChill() {
    return [...rowsEl.querySelectorAll('.js-po-product')].some((s) => PRODUCTS[s.value].alcoholic);
  }

  function update() {
    const rows = rowsEl.children.length;
    ageRow.hidden = !hasChill();
    rowsEl.querySelectorAll('.js-po-remove').forEach((b) => { b.hidden = rows === 1; });
    form.querySelector('.js-po-add').hidden = rows >= MAX_ROWS;
  }

  rowsEl.addEventListener('change', (e) => {
    if (e.target.matches('.js-po-product')) { fillColours(e.target.closest('.po-row')); update(); }
  });
  rowsEl.addEventListener('click', (e) => {
    const rm = e.target.closest('.js-po-remove');
    if (rm) { rm.closest('.po-row').remove(); update(); }
  });
  form.querySelector('.js-po-add').addEventListener('click', () => addRow());

  // Nigeria first: Nigerian orders are reserved in Naira; elsewhere the form registers interest
  const abroadNote = form.querySelector('.js-po-abroad');
  const currencyField = form.querySelector('.js-po-currency');
  const submitBtn = form.querySelector('.js-po-submit');
  const inNigeria = () => form.elements.country.value === 'Nigeria';
  function syncCountry() {
    const home = inNigeria();
    abroadNote.hidden = home; currencyField.hidden = home;
    if (home) form.elements.currency.value = 'NGN';
    submitBtn.textContent = home ? 'Reserve my pre-order' : 'Register my interest';
  }
  form.elements.country.addEventListener('change', syncCountry);
  syncCountry();

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    status.classList.remove('is-ok');

    const items = [];
    for (const row of rowsEl.children) {
      const qty = Number(row.querySelector('.js-po-qty').value);
      if (!Number.isInteger(qty) || qty < 1 || qty > MAX_QTY_PER_LINE) {
        status.textContent = `Please choose a quantity between 1 and ${MAX_QTY_PER_LINE}.`;
        row.querySelector('.js-po-qty').focus();
        return;
      }
      items.push({
        product: row.querySelector('.js-po-product').value,
        colourway: row.querySelector('.js-po-colour').value,
        pack: Number(row.querySelector('.js-po-pack').value),
        qty,
      });
    }
    if (!form.reportValidity()) return;
    if (hasChill() && !form.elements.age_confirmed.checked) {
      status.textContent = 'Please confirm you are of legal drinking age to pre-order CHILL.';
      return;
    }

    btn.disabled = true;
    status.textContent = 'Reserving…';
    try {
      const f = form.elements;
      const res = await fetch('/api/preorder', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          items, name: f.name.value, email: f.email.value, phone: f.phone.value, city: f.city.value,
          country: f.country.value, currency: f.currency.value,
          notes: inNigeria() ? f.notes.value : `Interest only (outside Nigeria). ${f.notes.value}`.trim(),
          ageConfirmed: f.age_confirmed.checked, 'bot-field': f['bot-field'].value,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || 'Sorry, that did not send. Please try again in a moment.');
      status.textContent = inNigeria()
        ? `Thank you. Your pre-order is reserved (reference ${data.reference}). No payment has been taken; we will email you to confirm price, delivery and payment before anything ships.`
        : `Thank you. Your interest is registered (reference ${data.reference}). We're launching in Nigeria first and will email you as soon as we can deliver to you.`;
      status.classList.add('is-ok');
      const wasHome = inNigeria(), country = form.elements.country.value, currency = form.elements.currency.value;
      form.reset();
      if (!wasHome) { form.elements.country.value = country; form.elements.currency.value = currency; }
      syncCountry();
      rowsEl.innerHTML = '';
      addRow();
    } catch (err) {
      status.textContent = err.message;
    } finally {
      btn.disabled = false;
    }
  });

  addRow('calm');
}
