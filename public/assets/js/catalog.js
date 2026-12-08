/*
 * EUNÓYA CATALOGUE — the single source of truth for products, pack sizes and prices.
 *
 * The browser uses it to show prices, and the checkout function on the server
 * uses the SAME file to work out what to charge, so a customer cannot change
 * a price in their browser.
 *
 * HOW TO SET PRICES
 *   Replace each `null` below with a number (no commas or symbols):
 *     NGN = Naira, GBP = pounds, USD = dollars.
 *   While any price for a pack is null, that pack shows "Coming soon" and
 *   cannot be bought. Delivery works the same way.
 */

export const CURRENCIES = {
  NGN: { code: 'NGN', symbol: '₦', label: 'Naira', decimals: 0 },
  GBP: { code: 'GBP', symbol: '£', label: 'Pounds', decimals: 2 },
  USD: { code: 'USD', symbol: '$', label: 'Dollars', decimals: 2 },
};

export const DEFAULT_CURRENCY = 'NGN';

export const PACKS = {
  4: { size: 4, label: '4-pack' },
  12: { size: 12, label: '12-pack' },
  24: { size: 24, label: 'Case of 24' },
};

export const PRODUCTS = {
  calm: {
    id: 'calm',
    name: 'CALM',
    flavour: 'Yuzu & Elderflower',
    note: 'Zero alcohol · 330 ml cans',
    alcoholic: false,
    colourways: {
      'vintage-ruby': { name: 'Vintage Ruby', swatch: '#8C0718', image: 'assets/img/cans-e/calm-vintage-ruby-day.webp' },
      'rose-lilac': { name: 'Rose Lilac', swatch: '#C89EAF', image: 'assets/img/cans-e/calm-rose-lilac-day.webp' },
      'porcelain-ivory': { name: 'Porcelain Ivory', swatch: '#F2ECE2', image: 'assets/img/cans-e/calm-porcelain-ivory-day.webp' },
      'vintage-onyx': { name: 'Vintage Onyx', swatch: '#111112', image: 'assets/img/cans-e/calm-vintage-onyx-day.webp' },
      'vintage-aubergine': { name: 'Vintage Aubergine', swatch: '#3E123C', image: 'assets/img/cans-e/calm-vintage-aubergine-day.webp' },
      'midnight-navy': { name: 'Midnight Navy', swatch: '#101D32', image: 'assets/img/cans-e/calm-midnight-navy-day.webp' },
    },
    // price per pack, per currency
    prices: {
      4: { NGN: null, GBP: null, USD: null },
      12: { NGN: null, GBP: null, USD: null },
      24: { NGN: null, GBP: null, USD: null },
    },
  },
  chill: {
    id: 'chill',
    name: 'CHILL',
    flavour: 'Hibiscus & Ginger Zest',
    note: '3.5% ALC/VOL · 330 ml cans',
    alcoholic: true,
    colourways: {
      'champagne-peach': { name: 'Champagne Peach', swatch: '#E8C3A2', image: 'assets/img/cans-e/chill-champagne-peach-day.webp' },
      'rose-lilac': { name: 'Rose Lilac', swatch: '#BC9DB5', image: 'assets/img/cans-e/chill-rose-lilac-day.webp' },
      'raspberry-magenta': { name: 'Raspberry Magenta', swatch: '#941B4C', image: 'assets/img/cans-e/chill-raspberry-magenta-day.webp' },
      'antique-silver': { name: 'Antique Silver', swatch: '#AAA79E', image: 'assets/img/cans-e/chill-antique-silver-day.webp' },
      'midnight-navy': { name: 'Midnight Navy', swatch: '#10213B', image: 'assets/img/cans-e/chill-midnight-navy-day.webp' },
      'onyx-black': { name: 'Onyx Black', swatch: '#151617', image: 'assets/img/cans-e/chill-onyx-black-day.webp' },
    },
    prices: {
      4: { NGN: null, GBP: null, USD: null },
      12: { NGN: null, GBP: null, USD: null },
      24: { NGN: null, GBP: null, USD: null },
    },
  },
};

// Flat delivery fee per order, per currency. 0 = free delivery; null = not yet set.
export const DELIVERY = {
  NGN: null,
  GBP: null,
  USD: null,
};

export const MAX_QTY_PER_LINE = 50;

/* ---------- helpers shared by browser and server ---------- */

export function unitPrice(productId, pack, currency) {
  const p = PRODUCTS[productId];
  const v = p && p.prices[pack] ? p.prices[pack][currency] : null;
  return typeof v === 'number' && v > 0 ? v : null;
}

export function deliveryFee(currency) {
  const v = DELIVERY[currency];
  return typeof v === 'number' && v >= 0 ? v : null;
}

export function formatMoney(amount, currency) {
  const c = CURRENCIES[currency];
  return c.symbol + Number(amount).toLocaleString('en-GB', {
    minimumFractionDigits: c.decimals,
    maximumFractionDigits: c.decimals,
  });
}

/**
 * Validate a cart and price it. Returns { ok, error?, lines, subtotal, delivery, total, alcoholic }.
 * Used by the server to decide the amount to charge; the browser's numbers are never trusted.
 */
export function priceCart(items, currency) {
  if (!CURRENCIES[currency]) return { ok: false, error: 'Unsupported currency.' };
  if (!Array.isArray(items) || items.length === 0) return { ok: false, error: 'Your bag is empty.' };
  if (items.length > 30) return { ok: false, error: 'Too many lines in the bag.' };
  const lines = [];
  let subtotal = 0;
  let alcoholic = false;
  for (const it of items) {
    const product = PRODUCTS[it && it.product];
    if (!product) return { ok: false, error: 'Unknown product.' };
    const colour = product.colourways[it.colourway];
    if (!colour) return { ok: false, error: `Unknown colourway for ${product.name}.` };
    const pack = Number(it.pack);
    if (!PACKS[pack]) return { ok: false, error: 'Unknown pack size.' };
    const qty = Number(it.qty);
    if (!Number.isInteger(qty) || qty < 1 || qty > MAX_QTY_PER_LINE) return { ok: false, error: 'Invalid quantity.' };
    const price = unitPrice(product.id, pack, currency);
    if (price === null) return { ok: false, error: `${product.name} ${PACKS[pack].label} is not on sale in ${currency} yet.` };
    const lineTotal = round(price * qty, currency);
    subtotal = round(subtotal + lineTotal, currency);
    if (product.alcoholic) alcoholic = true;
    lines.push({
      product: product.id,
      name: product.name,
      flavour: product.flavour,
      colourway: it.colourway,
      colourName: colour.name,
      pack,
      packLabel: PACKS[pack].label,
      qty,
      unitPrice: price,
      lineTotal,
    });
  }
  const delivery = deliveryFee(currency);
  if (delivery === null) return { ok: false, error: `Delivery is not available in ${currency} yet.` };
  return { ok: true, lines, subtotal, delivery, total: round(subtotal + delivery, currency), alcoholic };
}

function round(n, currency) {
  const f = 10 ** CURRENCIES[currency].decimals;
  return Math.round(n * f) / f;
}
