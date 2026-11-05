# Aevora — aevoradrinks.com

The marketing website for Aevora botanical drinks: **CALM** (Yuzu & Elderflower, zero alcohol) and **CHILL** (Hibiscus & Ginger Zest, 3.5% ALC/VOL).

It is a static site with no build step. Everything that is published lives in `public/`: `index.html`, `assets/css/style.css`, `assets/js/main.js` and the can images in `assets/img/`.

## Run locally

```bash
python3 -m http.server 8080 --directory public
```

Then open http://localhost:8080.

## Deploy

The site is set up for Netlify (`netlify.toml` publishes only the `public/` folder, so `brand-docs/` is never put online). Both forms, *Colour Studio* and *First Release*, use Netlify Forms, so submissions appear under **Forms** in the Netlify dashboard once the site is deployed there. Point the `aevoradrinks.com` domain at the Netlify site under **Domain management**.

## Brand documents

`brand-docs/` holds the Aevora CHILL colour & design guide and the CALM 330 ml manufacturer tech pack.
