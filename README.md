# Eunóya — eunoyadrinks.com

The marketing website for Aevora botanical drinks: **CALM** (Yuzu & Elderflower, zero alcohol) and **CHILL** (Hibiscus & Ginger Zest, 3.5% ALC/VOL).

It is a static site with no build step. Everything that is published lives in `public/`: `index.html`, `assets/css/style.css`, `assets/js/main.js` and the can images in `assets/img/`.

## Run locally

```bash
python3 -m http.server 8080 --directory public
```

Then open http://localhost:8080.

## Deploy

The site is set up for Netlify (`netlify.toml` publishes only the `public/` folder, so `brand-docs/` is never put online). The *First Release* sign-up form uses Netlify Forms, so submissions appear under **Forms** in the Netlify dashboard once the site is deployed there. The site's domain is `eunoyadrinks.com` (primary, under **Domain management**). The old `eunoyadrinks.com` stays attached only so it can redirect, page for page, to the new domain (see `netlify.toml`).

## Brand documents

`brand-docs/` holds the Aevora CHILL colour & design guide and the CALM 330 ml manufacturer tech pack.

## Shop & payments (Flutterwave)

Customers pay in **NGN, GBP or USD** through Flutterwave's hosted checkout.

- **Prices and delivery fees** live in `public/assets/js/catalog.js`. Any pack whose price is `null` shows "Coming soon" and can't be bought. The server prices every order from this same file, so customers can't change prices in their browser.
- **Server functions** in `netlify/functions/`:
  - `/api/checkout` creates the order and the Flutterwave payment link.
  - `/api/verify-order` confirms the payment when the customer comes back.
  - `/api/flutterwave-webhook` confirms payments even if the customer closes the tab.
- **Paid orders** appear in Netlify under **Forms → orders**, with the items and delivery address, and in your Flutterwave dashboard.

### Settings needed in Netlify

Set these under Project configuration → Environment variables, with the **Functions** scope, then redeploy:

| Name | Value |
|---|---|
| `FLW_SECRET_KEY` | Your Flutterwave secret key (Settings → API Keys) |
| `FLW_WEBHOOK_HASH` | Any long random phrase; enter the same phrase in Flutterwave → Settings → Webhooks |

In Flutterwave → Settings → Webhooks, set the URL to `https://eunoyadrinks.com/api/flutterwave-webhook`.

### Tests

```bash
npm install
npm test
```
