/* Aevora economics calculator (admin). Pure model + renderer. All money in NGN. */
const NAIRA = new Intl.NumberFormat('en-NG', { maximumFractionDigits: 0 });
export const fmt = (n) => (n < 0 ? '−₦' : '₦') + NAIRA.format(Math.abs(Math.round(n)));
const fmtM = (n) => { const a = Math.abs(n); const s = n < 0 ? '−₦' : '₦'; return a >= 1e6 ? s + (a / 1e6).toFixed(1) + 'm' : s + NAIRA.format(Math.round(a)); };
const pct = (n) => (Number.isFinite(n) ? (Math.round(n * 1000) / 10).toFixed(1) : '–') + '%';

export const DEFAULTS = {
  products: {
    calm: {
      name: 'CALM', flavour: 'Yuzu & Elderflower · 0.0%',
      boxes: { 6: 16200, 12: 32400 },
      lines: [
        { label: 'Yuzu juice', note: '8% · 26.4 ml', qty: 26.4, unit: 'ml', price: 30000, per: 'L' },
        { label: 'Elderflower extract', note: '1% · 3.3 ml', qty: 3.3, unit: 'ml', price: 8000, per: 'L' },
        { label: 'Mint', note: 'flavour', qty: 1, unit: 'can', price: 10, per: 'can' },
        { label: 'Damiana leaf extract', note: '150 mg', qty: 150, unit: 'mg', price: 80000, per: 'kg' },
        { label: 'Ashwagandha root extract', note: '200 mg', qty: 200, unit: 'mg', price: 150000, per: 'kg' },
        { label: 'Rose petal extract', note: '50 mg', qty: 50, unit: 'mg', price: 100000, per: 'kg' },
        { label: 'Sugar', note: '5.5 g', qty: 5.5, unit: 'g', price: 1500, per: 'kg' },
        { label: 'Water, CO₂, processing', note: 'per can', qty: 1, unit: 'can', price: 25, per: 'can' },
      ],
    },
    chill: {
      name: 'CHILL', flavour: 'Hibiscus & Ginger Zest · 3.5%',
      boxes: { 6: 18000, 12: 36000 },
      lines: [
        { label: 'Hibiscus infusion', note: '12% · 39.6 ml', qty: 39.6, unit: 'ml', price: 1000, per: 'L' },
        { label: 'Ginger zest extract', note: '3% · 9.9 ml', qty: 9.9, unit: 'ml', price: 2000, per: 'L' },
        { label: 'Fermentation to 3.5% ABV', note: 'yeast, sugar, time', qty: 1, unit: 'can', price: 120, per: 'can' },
        { label: 'Maca root extract', note: '300 mg', qty: 300, unit: 'mg', price: 30000, per: 'kg' },
        { label: 'Damiana leaf extract', note: '150 mg', qty: 150, unit: 'mg', price: 80000, per: 'kg' },
        { label: 'Siberian ginseng extract', note: '100 mg', qty: 100, unit: 'mg', price: 150000, per: 'kg' },
        { label: 'Saffron', note: '5 mg', qty: 5, unit: 'mg', price: 5000000, per: 'kg' },
        { label: 'Sugar', note: '6.5 g', qty: 6.5, unit: 'g', price: 1500, per: 'kg' },
        { label: 'Water, CO₂, processing', note: 'per can', qty: 1, unit: 'can', price: 25, per: 'can' },
        { label: 'Excise duty (alcohol)', note: 'estimate per can', qty: 1, unit: 'can', price: 150, per: 'can' },
      ],
    },
  },
  pack: { can: 380, decoration: 250, copack: { calm: 200, chill: 250 }, qa: 20, box6: 1000, box12: 1500 },
  fees: { vat: 7.5, card: 1.5, retailer: 30, distributor: 10 },
  launch: { cans: 20000, sellThrough: 80, share6: 50, registration: 2000000, tooling: 3000000, marketing: 5000000, samples: 1000000 },
};

/* ---------- pure model ---------- */
const DIV = { mg: { kg: 1e6 }, g: { kg: 1e3 }, ml: { L: 1e3 }, can: { can: 1 } };
export const lineCost = (l) => l.qty * l.price / DIV[l.unit][l.per];
export function canCost(m, key) {
  const liquid = m.products[key].lines.reduce((s, l) => s + lineCost(l), 0);
  const pack = m.pack.can + m.pack.decoration + m.pack.copack[key] + m.pack.qa;
  return { liquid, pack, total: liquid + pack };
}
export function boxEcon(m, key, size) {
  const price = m.products[key].boxes[size];
  const net = price / (1 + m.fees.vat / 100);
  const fee = price * m.fees.card / 100;
  const cans = canCost(m, key).total * size;
  const box = size === 6 ? m.pack.box6 : m.pack.box12;
  const profit = net - fee - cans - box;
  return { price, vat: price - net, net, fee, cans, box, profit, margin: profit / net };
}
export function retailEcon(m, key, size) {
  const b = boxEcon(m, key, size);
  const brandNet = b.net * (1 - m.fees.retailer / 100) * (1 - m.fees.distributor / 100);
  const profit = brandNet - b.cans - b.box;
  return { brandNet, profit, margin: profit / brandNet };
}
export function launch(m) {
  const L = m.launch, st = L.sellThrough / 100, s6 = L.share6 / 100;
  const out = { products: {}, variable: 0, fullRevenue: 0 };
  for (const key of Object.keys(m.products)) {
    const boxes6 = Math.floor(L.cans * s6 / 6), boxes12 = Math.floor(L.cans * (1 - s6) / 12);
    const prod = L.cans * canCost(m, key).total + boxes6 * m.pack.box6 + boxes12 * m.pack.box12;
    const b6 = boxEcon(m, key, 6), b12 = boxEcon(m, key, 12);
    const full = boxes6 * (b6.net - b6.fee) + boxes12 * (b12.net - b12.fee);
    out.products[key] = { boxes6, boxes12, prod, full, sold: full * st };
    out.variable += prod; out.fullRevenue += full;
  }
  out.fixed = L.registration + L.tooling + L.marketing + L.samples;
  out.invest = out.variable + out.fixed;
  out.revenue = out.fullRevenue * st;
  out.profit = out.revenue - out.invest;
  out.roi = out.profit / out.invest;
  out.breakEven = out.invest / out.fullRevenue;
  return out;
}

/* ---------- renderer ---------- */
const tone = (m) => m >= 0.35 ? ['good', 'Healthy'] : m >= 0.15 ? ['warn', 'Thin'] : ['bad', 'Loss risk'];
const row = (id, label, note, value, out = '', step = 1) =>
  `<div class="row"><label for="${id}">${label}<small>${note}</small></label><input type="number" id="${id}" value="${value}" min="0" step="${step}" inputmode="decimal"><output for="${id}">${out}</output></div>`;

export function mountEconomics(root, model, onChange) {
  let M = structuredClone(model || DEFAULTS);
  root.innerHTML = `<div class="econ">
    <dl class="kpis" id="e-kpis"></dl>
    <section><h2>Box economics · sold on the website</h2><p class="lede">Prices include VAT. Profit is after VAT, card fees, drink, can and box, before marketing and delivery.</p><div class="products" id="e-products"></div></section>
    <section><h2>Through shops</h2><p class="lede">What you keep per box when a retailer sells it at your website price.</p><div class="tbl-wrap"><table id="e-retail"></table></div></section>
    <section><h2>Prices & costs</h2><p class="lede">Replace the estimates with supplier quotes. Everything recalculates and saves.</p><div class="sheet" id="e-sheet"></div></section>
    <section><h2>First production run</h2><div class="launch" id="e-launch"></div><div class="tbl-wrap"><table id="e-run"></table></div>
      <button class="btn btn--ghost" type="button" id="e-reset" style="justify-self:start">Reset to estimates</button></section>
  </div>`;
  const $ = (s) => root.querySelector(s);

  function renderTop() {
    const r = launch(M), st = M.launch.sellThrough;
    $('#e-kpis').innerHTML = `
      <div><dt>First-run investment</dt><dd>${fmtM(r.invest)}</dd><small>${NAIRA.format(M.launch.cans * 2)} cans + launch costs</small></div>
      <div><dt>Profit at ${st}% sold</dt><dd class="${r.profit < 0 ? 'neg' : 'pos'}">${fmtM(r.profit)}</dd><small>${fmtM(r.fullRevenue - r.invest)} if every can sells</small></div>
      <div><dt>Return on investment</dt><dd class="${r.roi < 0 ? 'neg' : 'pos'}">${pct(r.roi)}</dd><small>profit ÷ investment</small></div>
      <div><dt>Break-even</dt><dd>${r.breakEven > 1 ? 'Not reached' : pct(r.breakEven)}</dd><small>share of the run you must sell</small></div>`;
    $('#e-products').innerHTML = Object.entries(M.products).map(([key, p]) => {
      const c = canCost(M, key), b6 = boxEcon(M, key, 6), b12 = boxEcon(M, key, 12);
      const [cls, word] = tone(b6.margin);
      const parts = [['Drink', c.liquid, 'var(--wine)'], ['Can & print', M.pack.can + M.pack.decoration, 'var(--gold)'], ['Filling & QA', M.pack.copack[key] + M.pack.qa, 'var(--muted)'], ['Profit', Math.max(0, b6.profit / 6), 'var(--good)']];
      const tot = parts.reduce((s, x) => s + x[1], 0) || 1;
      return `<article class="card">
        <header><div><h3>${p.name}</h3><div class="flav">${p.flavour}</div></div><span class="pill ${cls}">${word} · ${pct(b6.margin)}</span></header>
        <dl class="stats"><div><dt>Price per can</dt><dd>${fmt(p.boxes[6] / 6)}</dd></div><div><dt>Cost per can</dt><dd>${fmt(c.total)}</dd></div><div><dt>Profit per can</dt><dd class="${b6.profit < 0 ? 'neg' : ''}">${fmt(b6.profit / 6)}</dd></div></dl>
        <div><div class="bar">${parts.map((x) => `<span style="width:${(x[1] / tot * 100).toFixed(1)}%;background:${x[2]}"></span>`).join('')}</div>
        <div class="legend" style="margin-top:8px">${parts.map((x) => `<span><i style="background:${x[2]}"></i>${x[0]} ${fmt(x[1])}</span>`).join('')}</div></div>
        <div class="tbl-wrap"><table>
          <tr><th>Per box</th><th class="r">Box of 6</th><th class="r">Box of 12</th></tr>
          <tr><td>Price (incl. VAT)</td><td class="r">${fmt(b6.price)}</td><td class="r">${fmt(b12.price)}</td></tr>
          <tr><td>VAT</td><td class="r">${fmt(b6.vat)}</td><td class="r">${fmt(b12.vat)}</td></tr>
          <tr><td>Card fees</td><td class="r">${fmt(b6.fee)}</td><td class="r">${fmt(b12.fee)}</td></tr>
          <tr><td>Drinks & cans</td><td class="r">${fmt(b6.cans)}</td><td class="r">${fmt(b12.cans)}</td></tr>
          <tr><td>Gift box</td><td class="r">${fmt(b6.box)}</td><td class="r">${fmt(b12.box)}</td></tr>
          <tr class="total"><td>Profit</td><td class="r ${b6.profit < 0 ? 'neg' : 'pos'}">${fmt(b6.profit)}</td><td class="r ${b12.profit < 0 ? 'neg' : 'pos'}">${fmt(b12.profit)}</td></tr>
          <tr><td>Margin</td><td class="r">${pct(b6.margin)}</td><td class="r">${pct(b12.margin)}</td></tr>
        </table></div></article>`;
    }).join('');
    const rr = [];
    for (const [key, p] of Object.entries(M.products)) for (const size of [6, 12]) {
      const r2 = retailEcon(M, key, size), b = boxEcon(M, key, size), [cls, word] = tone(r2.margin);
      rr.push(`<tr><td>${p.name} box of ${size}</td><td class="r">${fmt(b.price)}</td><td class="r">${fmt(r2.brandNet)}</td><td class="r">${fmt(b.cans + b.box)}</td><td class="r ${r2.profit < 0 ? 'neg' : 'pos'}">${fmt(r2.profit)}</td><td class="r">${pct(r2.margin)}</td><td><span class="pill ${cls}">${word}</span></td></tr>`);
    }
    $('#e-retail').innerHTML = `<tr><th>Product</th><th class="r">Shelf price</th><th class="r">You receive</th><th class="r">Your cost</th><th class="r">Your profit</th><th class="r">Margin</th><th></th></tr>${rr.join('')}`;
    $('#e-run').innerHTML = `<tr><th>Drink</th><th class="r">Boxes (6 + 12)</th><th class="r">Production cost</th><th class="r">Sales at ${st}%</th><th class="r">Contribution</th></tr>
      ${Object.entries(r.products).map(([k, x]) => `<tr><td>${M.products[k].name}</td><td class="r">${NAIRA.format(x.boxes6)} + ${NAIRA.format(x.boxes12)}</td><td class="r">${fmtM(x.prod)}</td><td class="r">${fmtM(x.sold)}</td><td class="r ${x.sold - x.prod < 0 ? 'neg' : 'pos'}">${fmtM(x.sold - x.prod)}</td></tr>`).join('')}
      <tr><td>Launch costs</td><td></td><td class="r">${fmtM(r.fixed)}</td><td></td><td class="r neg">${fmtM(-r.fixed)}</td></tr>
      <tr class="total"><td>First run</td><td></td><td class="r">${fmtM(r.invest)}</td><td class="r">${fmtM(r.revenue)}</td><td class="r ${r.profit < 0 ? 'neg' : 'pos'}">${fmtM(r.profit)}</td></tr>`;
  }

  function renderInputs() {
    const open = [...root.querySelectorAll('#e-sheet details')].map((d) => d.open);
    const blocks = [`<details ${open[0] ? 'open' : ''}><summary><span>Box prices</span></summary><div class="rows">
      ${Object.entries(M.products).flatMap(([k, p]) => [6, 12].map((s) => row(`price-${k}-${s}`, `${p.name} box of ${s}`, 'incl. VAT', p.boxes[s], fmt(p.boxes[s] / s) + '/can', 100))).join('')}
    </div></details>`];
    Object.entries(M.products).forEach(([k, p], i) => {
      blocks.push(`<details ${open[i + 1] ? 'open' : ''}><summary><span>${p.name} drink · <span class="js-liquid-${k}">${fmt(canCost(M, k).liquid)}</span> per can</span></summary><div class="rows">
        ${p.lines.map((l, j) => row(`line-${k}-${j}`, l.label, `${l.note} · ₦ per ${l.per}`, l.price, fmt(lineCost(l)) + '/can')).join('')}</div></details>`);
    });
    const pk = M.pack;
    blocks.push(`<details ${open[3] ? 'open' : ''}><summary><span>Cans, boxes & fees</span></summary><div class="rows">
      ${row('pk-can', 'Can + end', '330 ml sleek, per can', pk.can)}${row('pk-decoration', 'Tactile print & glow', 'per can', pk.decoration)}
      ${row('co-calm', 'Filling · CALM', 'co-packer, per can', pk.copack.calm)}${row('co-chill', 'Filling · CHILL', 'alcohol line, per can', pk.copack.chill)}
      ${row('pk-qa', 'Quality tests', 'per can', pk.qa)}${row('pk-box6', 'Gift box of 6', 'per box', pk.box6)}${row('pk-box12', 'Gift box of 12', 'per box', pk.box12)}
      ${row('fee-card', 'Card fees %', 'Flutterwave', M.fees.card, '', 0.1)}${row('fee-retailer', 'Retailer margin %', 'shops', M.fees.retailer)}${row('fee-distributor', 'Distributor margin %', 'wholesale', M.fees.distributor)}
    </div></details>`);
    $('#e-sheet').innerHTML = blocks.join('');
    const L = M.launch;
    $('#e-launch').innerHTML = `
      <label class="field"><span>Cans per drink</span><input type="number" id="l-cans" value="${L.cans}" min="0" step="500"></label>
      <label class="field"><span>Sold during launch · <b class="js-v-st">${L.sellThrough}%</b></span><input type="range" id="l-sellThrough" min="10" max="100" step="5" value="${L.sellThrough}"></label>
      <label class="field"><span>Boxes of 6 · <b class="js-v-s6">${L.share6}%</b> of cans</span><input type="range" id="l-share6" min="0" max="100" step="10" value="${L.share6}"></label>
      <label class="field"><span>NAFDAC & lab tests</span><input type="number" id="l-registration" value="${L.registration}" min="0" step="100000"></label>
      <label class="field"><span>Artwork plates & tooling</span><input type="number" id="l-tooling" value="${L.tooling}" min="0" step="100000"></label>
      <label class="field"><span>Launch marketing</span><input type="number" id="l-marketing" value="${L.marketing}" min="0" step="100000"></label>
      <label class="field"><span>Samples & tastings</span><input type="number" id="l-samples" value="${L.samples}" min="0" step="100000"></label>`;
  }

  root.addEventListener('input', (e) => {
    const t = e.target, v = Number(t.value);
    if (!t.id || Number.isNaN(v)) return;
    const [kind, a, b] = t.id.split('-');
    if (kind === 'price') { M.products[a].boxes[b] = v; t.nextElementSibling.textContent = fmt(v / Number(b)) + '/can'; }
    else if (kind === 'line') { const l = M.products[a].lines[Number(b)]; l.price = v; t.nextElementSibling.textContent = fmt(lineCost(l)) + '/can'; root.querySelector(`.js-liquid-${a}`).textContent = fmt(canCost(M, a).liquid); }
    else if (kind === 'pk') M.pack[a] = v;
    else if (kind === 'co') M.pack.copack[a] = v;
    else if (kind === 'fee') M.fees[a] = v;
    else if (kind === 'l') { M.launch[a] = v; if (a === 'sellThrough') root.querySelector('.js-v-st').textContent = v + '%'; if (a === 'share6') root.querySelector('.js-v-s6').textContent = v + '%'; }
    else return;
    renderTop();
    onChange(structuredClone(M));
  });
  root.addEventListener('click', (e) => {
    if (e.target.id !== 'e-reset') return;
    M = structuredClone(DEFAULTS);
    renderInputs(); renderTop(); onChange(structuredClone(M));
  });
  renderInputs(); renderTop();
}
