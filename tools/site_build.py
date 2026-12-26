#!/usr/bin/env python3
"""Build Eunóya's SEO pages: /calm/, /chill/, /journal/ (index + articles) and sitemap.xml.

Usage:  python3 tools/site_build.py
Reads:  content/journal/*.md (front matter + light Markdown; STYLE.md is ignored)
Writes: public/calm/index.html, public/chill/index.html, public/journal/**, public/sitemap.xml
No third-party packages needed.
"""
import datetime as dt
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
CONTENT = ROOT / "content" / "journal"
SITE = "https://eunoyadrinks.com"
BRAND = "Eunóya"
OG_DEFAULT = "/assets/img/og-eunoya.jpg"
FONTS = ("https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=Bodoni+Moda:ital,opsz,wght@0,6..96,400..700;1,6..96,400..600"
         "&family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Jost:wght@300;400;500&display=swap")

esc = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- markdown (small, safe subset)
def inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
    return t


def markdown(md):
    out, para, items, ordered = [], [], [], False
    def flush():
        nonlocal para, items, ordered
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para = []
        if items:
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>"); items = []
    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush(); continue
        m = re.match(r"^(#{2,3})\s+(.*)$", s)
        if m:
            flush()
            lvl = len(m.group(1))
            text = m.group(2)
            hid = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append(f'<h{lvl} id="{hid}">{inline(text)}</h{lvl}>'); continue
        num = re.match(r"^\d+\.\s+(.*)$", s)
        if s.startswith("- ") or num:
            if para:
                out.append(f"<p>{inline(' '.join(para))}</p>"); para = []
            if items and ordered != bool(num):
                flush()
            ordered = bool(num)
            items.append(num.group(1) if num else s[2:]); continue
        if items:
            flush()
        para.append(s)
    flush()
    return "\n".join(out)


def read_article(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        raise ValueError(f"{path.name}: missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    for k in ("title", "description", "date", "keyword"):
        if not meta.get(k):
            raise ValueError(f"{path.name}: front matter needs '{k}'")
    meta["slug"] = path.stem
    meta["body_md"] = m.group(2)
    meta["body"] = markdown(m.group(2))
    words = len(re.findall(r"\w+", m.group(2)))
    meta["minutes"] = max(2, round(words / 220))
    meta.setdefault("image", OG_DEFAULT)
    return meta


# ---------------------------------------------------------------- layout
def head(title, desc, path, image=OG_DEFAULT, og_type="website", jsonld=()):
    url = SITE + path
    img = image if image.startswith("http") else SITE + image
    ld = "".join(f'\n  <script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in jsonld)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#120e0f">
  <meta property="og:site_name" content="{BRAND}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:image" content="{img}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(desc)}">
  <meta name="twitter:image" content="{img}">
  <link rel="icon" href="/assets/img/eunoya-favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/assets/img/eunoya-favicon-32.png" sizes="32x32" type="image/png">
  <link rel="apple-touch-icon" href="/assets/img/eunoya-apple-touch-icon.png">
  <link rel="manifest" href="/site.webmanifest">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="{FONTS}" rel="stylesheet">
  <link rel="stylesheet" href="/assets/css/style.css">{ld}
</head>
<body class="subpage">
"""


AGEGATE = """  <div class="agegate" role="dialog" aria-modal="true" aria-labelledby="agegate-title" hidden>
    <div class="agegate__card">
      <p class="eyebrow">Welcome to Eunóya</p>
      <h2 id="agegate-title">Are you of legal drinking age<br>in your country?</h2>
      <p class="agegate__note">CHILL contains alcohol (3.5% ALC/VOL). CALM is alcohol-free.</p>
      <div class="agegate__actions">
        <button class="btn btn--gold" data-age="yes">Yes, enter</button>
        <button class="btn btn--ghost" data-age="no">Not yet</button>
      </div>
      <p class="agegate__under" hidden>Thank you for your honesty. Please come back when you are of legal drinking age.</p>
    </div>
  </div>
"""


def nav(active=""):
    links = [("/calm/", "CALM"), ("/chill/", "CHILL"), ("/journal/", "Journal"), ("/#preorder", "Pre-order")]
    a = "".join(f'<a href="{h}"{" aria-current=\"page\"" if active == h else ""}>{t}</a>' for h, t in links)
    m = "".join(f'<a href="{h}">{t}</a>' for h, t in [("/", "Home")] + links)
    return f"""  <div class="grain" aria-hidden="true"></div>
  <header class="nav is-scrolled">
    <a href="/" class="nav__brand" aria-label="Eunóya home"><span class="logo" aria-hidden="true"></span></a>
    <nav class="nav__links" aria-label="Primary">{a}</nav>
    <a href="/#preorder" class="btn btn--outline nav__cta">Reserve</a>
    <button class="nav__burger" aria-label="Open menu" aria-expanded="false" aria-controls="mobile-menu"><span></span><span></span></button>
  </header>
  <div class="mobile-menu" id="mobile-menu" hidden>{m}</div>
"""


FOOTER = """  <footer class="footer">
    <div class="footer__word" aria-hidden="true"><span class="logo" aria-hidden="true"></span></div>
    <div class="footer__cols">
      <div><p class="eyebrow">Drinks</p><a href="/calm/">CALM &middot; Yuzu &amp; Elderflower</a><a href="/chill/">CHILL &middot; Hibiscus &amp; Ginger Zest</a><a href="/#preorder">Pre-order</a></div>
      <div><p class="eyebrow">Journal</p>{journal_links}</div>
      <div><p class="eyebrow">House</p><a href="/">Home</a><a href="/journal/">All articles</a><a href="https://eunoyadrinks.com">eunoyadrinks.com</a></div>
    </div>
    <div class="footer__base">
      <p>&copy; <span class="js-year">2026</span> Eunóya Drinks Limited. All rights reserved.</p>
      <p>Please enjoy CHILL responsibly. For adults of legal drinking age only.</p>
      {legal_links}
    </div>
  </footer>
  <script src="/assets/js/page.js" defer></script>
  <script src="/assets/js/brand.js" defer></script>
  <script src="/assets/js/ambient.js" defer></script>
</body>
</html>
"""


def crumbs(items):
    """items: [(name, path)] — renders breadcrumb nav + returns BreadcrumbList JSON-LD."""
    links = " <span aria-hidden=\"true\">/</span> ".join(
        f'<a href="{p}">{esc(n)}</a>' if i < len(items) - 1 else f'<span aria-current="page">{esc(n)}</span>'
        for i, (n, p) in enumerate(items))
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="Breadcrumb">{links}</nav>', ld


ORG = {"@context": "https://schema.org", "@type": "Organization", "name": BRAND, "alternateName": "Eunoya", "legalName": "Eunóya Drinks Limited",
       "url": SITE + "/", "logo": SITE + "/assets/img/eunoya-logo-mark.png"}


# ---------------------------------------------------------------- product pages
PRODUCTS = {
    "calm": {
        "name": "CALM", "flavour": "Yuzu & Elderflower", "abv": "0.0% alcohol", "path": "/calm/",
        "title": "CALM: Alcohol-Free Yuzu & Elderflower Drink | Eunóya",
        "desc": "CALM is an alcohol-free sparkling botanical drink: bright yuzu, honeyed elderflower and a cool mint finish, in an engraved 330 ml can that glows after dark.",
        "eyebrow": "No. 01 · Alcohol-free · 330 ml",
        "lede": "An alcohol-free sparkling botanical drink for the slow end of the day. Bright yuzu first, honeyed elderflower in the middle, and a cool mint finish.",
        "taste": [("Top", "Bright, fragrant yuzu citrus"), ("Middle", "Soft, honeyed elderflower"), ("Base", "Gentle rose florals"), ("Finish", "A cool lift of mint, with an earthy damiana edge")],
        "moments": ["The 7pm wind-down", "After-work reset", "A quiet moment of meditation", "Dinners when you are driving", "Gatherings without alcohol"],
        "facts": [("Alcohol", "0.0% (alcohol-free)"), ("Sugar", "5.5 g per can"), ("Diet", "Vegan · no caffeine"), ("Can", "330 ml sleek aluminium"), ("Finish", "Tactile engraving, raised lettering"), ("After dark", "Botanicals glow pearl-seafoam"), ("Colourways", "Six")],
        "colours": [("vintage-ruby", "Ruby Red"), ("rose-lilac", "Dusty Rose"), ("porcelain-ivory", "Champagne Cream"),
                    ("vintage-onyx", "Onyx Black"), ("vintage-aubergine", "Burgundy Plum"), ("midnight-navy", "Midnight Navy")],
        "img": lambda k, m: f"/assets/img/cans-g/calm-{k}-{m}.webp", "h": 1153, "hero": "midnight-navy",
        "note": "",
        "ingredients": [
            ("Yuzu", "8%", "A fragrant citrus from East Asia, somewhere between lemon, mandarin and grapefruit.", "Bright, floral citrus", "Gives CALM its bright, fragrant opening and fresh citrus aroma."),
            ("Elderflower", "1%", "The creamy blossom of the elder tree, picked in early summer.", "Honeyed and softly floral", "Adds a honeyed, floral middle that softens the citrus."),
            ("Rose petal", "50 mg", "Petals cherished in Persian, Turkish and Indian kitchens, from rosewater to sherbet.", "A soft floral base", "Rounds off the citrus with a soft floral base and a delicate scent."),
            ("Damiana leaf", "150 mg", "The leaf of a small shrub native to Mexico and Central America, long brewed there as a tea.", "Herbal and gently earthy", "Adds a gentle herbal, earthy edge to the finish."),
            ("Ashwagandha root", "200 mg", "A root that grows across India, the Middle East and parts of Africa.", "Earthy, with a light bitterness", "Brings an earthy depth that balances the sweetness."),
            ("Mint", "", "Fresh mint leaves for the finish.", "A cool, clean lift", "Gives the finish its cool, clean lift."),
        ],
        "related": "what-is-yuzu-sparkling-yuzu-drink",
    },
    "chill": {
        "name": "CHILL", "flavour": "Hibiscus & Ginger Zest", "abv": "3.5% ABV", "path": "/chill/",
        "title": "CHILL: Hibiscus & Ginger Craft Drink, 3.5% ABV | Eunóya",
        "desc": "CHILL is a naturally fermented hibiscus and ginger drink at a light 3.5% ABV, inspired by zobo, in an engraved 330 ml can that glows seafoam after dark. 18+.",
        "eyebrow": "No. 02 · 3.5% ABV · 330 ml · 18+",
        "lede": "A naturally fermented celebration drink inspired by zobo. Tart hibiscus, warming ginger zest and a gentle sparkle, at a light 3.5% ABV.",
        "taste": [("Top", "Tart, ruby hibiscus"), ("Middle", "Warming ginger heat"), ("Base", "Dark molasses, nutty maca, honeyed saffron and earthy damiana"), ("Finish", "A gentle sparkle")],
        "moments": ["Pre-party, 6pm", "Weekend gatherings", "Barbecues and long lunches", "Celebrations with friends (18+)"],
        "facts": [("Alcohol", "3.5% ABV, naturally fermented"), ("Units", "About 1.2 UK alcohol units per can"), ("Sugar", "6.5 g per can"), ("Diet", "Vegan"), ("Can", "330 ml sleek aluminium"), ("Finish", "Raised type and engraved artwork"), ("After dark", "Engraving and top band glow seafoam"), ("Colourways", "Six")],
        "colours": [("champagne-peach", "Champagne Peach"), ("rose-lilac", "Rose Lilac"), ("raspberry-magenta", "Raspberry Magenta"),
                    ("antique-silver", "Antique Silver"), ("midnight-navy", "Midnight Navy"), ("onyx-black", "Onyx Black")],
        "img": lambda k, m: f"/assets/img/cans-g/chill-{k}-{m}.webp", "h": 1127, "hero": "raspberry-magenta",
        "note": "Please enjoy CHILL responsibly. For adults of legal drinking age only. Not suitable during pregnancy or before driving.",
        "ingredients": [
            ("Hibiscus", "12%", "The deep red calyces of the roselle plant, the heart of Nigerian zobo.", "Tart, ruby and juicy", "Gives CHILL its ruby colour and tart first sip."),
            ("Ginger zest", "3%", "Fresh ginger, grown and loved across Nigeria.", "Warming and peppery", "Brings warmth and a peppery kick to the middle."),
            ("Maca root", "300 mg", "A root grown high in the Andes of Peru.", "Nutty, malty, a hint of caramel", "Adds a nutty, malty depth to the base."),
            ("Damiana leaf", "150 mg", "The leaf of a small shrub native to Mexico and Central America, long brewed there as a tea.", "Herbal and gently earthy", "Adds a herbal, earthy edge beneath the fruit."),
            ("Siberian ginseng", "100 mg", "The root of Eleutherococcus, a shrub from north-east Asia.", "Woody and earthy", "Brings a woody note that deepens the base."),
            ("Saffron", "5 mg", "Threads from the crocus flower, picked by hand: the world's most precious spice.", "Honeyed, golden, faintly floral", "Adds a golden, honeyed aroma and a touch of luxury."),
        ],
        "related": "hibiscus-in-chill",
    },
}


def product_page(key, articles):
    p = PRODUCTS[key]
    crumb_html, crumb_ld = crumbs([("Home", "/"), (p["name"], p["path"])])
    imgs = [SITE + p["img"](k, m) for k, _ in p["colours"] for m in ("day", "night")]
    product_ld = {"@context": "https://schema.org", "@type": "Product", "name": f"{BRAND} {p['name']} — {p['flavour']}",
                  "brand": {"@type": "Brand", "name": BRAND}, "description": p["desc"], "image": imgs[:6],
                  "category": "Beverages", "url": SITE + p["path"],
                  "additionalProperty": [{"@type": "PropertyValue", "name": "Alcohol", "value": p["abv"]},
                                         {"@type": "PropertyValue", "name": "Volume", "value": "330 ml"}]}
    # Google treats Product markup without a price (offers), reviews or rating as an invalid
    # product snippet. Until a public price is set in PRODUCTS[key]["offers"], leave Product out.
    if p.get("offers"):
        product_ld["offers"] = p["offers"]
    hero_day, hero_night = p["img"](p["hero"], "day"), p["img"](p["hero"], "night")
    taste = "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in p["taste"])
    moments = "".join(f"<li>{esc(m)}</li>" for m in p["moments"])
    facts = "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in p["facts"])
    colours = "".join(
        f'<figure class="colour"><img src="{p["img"](k, "day")}" data-day="{p["img"](k, "day")}" data-night="{p["img"](k, "night")}" '
        f'alt="{BRAND} {p["name"]} {esc(n)} can" loading="lazy" width="760" height="{p["h"]}"><figcaption>{esc(n)}</figcaption></figure>'
        for k, n in p["colours"])
    rel = next((a for a in articles if a["slug"] == p["related"]), None)
    related = (f'<p class="page-related">From the Journal: <a href="/journal/{rel["slug"]}/">{esc(rel["title"])}</a></p>' if rel else "")
    note = f'<p class="page-note">{esc(p["note"])}</p>' if p["note"] else ""
    ingredients = ""
    if p.get("ingredients"):
        cards = "".join(
            f'<li class="ingredient"><h3>{esc(n)}{f" <span>{esc(q)}</span>" if q else ""}</h3><p>{esc(o)}</p>'
            f'<p class="ingredient__brings"><b class="ingredient__label">What it brings</b>{esc(b)}</p><p class="ingredient__taste">{esc(t)}</p></li>'
            for n, q, o, t, b in p["ingredients"])
        ingredients = f"""<section class="page-section" id="ingredients">
      <h2>What&rsquo;s in the can</h2>
      <p class="page-intro">Every {p['name']} starts with sparkling water and a little sugar. These are the botanicals that give it its character. Amounts are per 330 ml can.</p>
      <ul class="ingredients">{cards}</ul>
      <p class="page-small">We describe our ingredients by taste and origin only, and make no health claims. Botanicals are not right for everyone: if you are pregnant, breastfeeding, taking medication or have a medical condition, check the label and speak to your doctor first. The full ingredient list, nutrition information and allergy advice are printed on every can.</p>
    </section>"""
    body = f"""{nav(p['path'])}{AGEGATE}
  <main class="page" data-mode="day">
    <section class="page-hero">
      <div class="page-hero__copy">
        {crumb_html}
        <p class="eyebrow">{esc(p['eyebrow'])}</p>
        <h1><span class="display"><span class="sr-only">{p['name']}</span><span class="wm wm--{p['name'].lower()}" aria-hidden="true"></span></span> <em>{esc(p['flavour'])}</em></h1>
        <p class="page-lede">{esc(p['lede'])}</p>
        <div class="page-actions"><a href="/#preorder" class="btn btn--gold">Reserve {p['name']}</a><a href="#colourways" class="btn btn--ghost">See the six colourways</a></div>
        {note}
      </div>
      <figure class="page-hero__can arch arch--tall">
        <img class="js-mode-img" src="{hero_day}" data-day="{hero_day}" data-night="{hero_night}" alt="{BRAND} {p['name']} can" width="760" height="{p['h']}" fetchpriority="high">
      </figure>
    </section>

    <section class="page-section page-grid">
      <div><h2>How it tastes</h2><dl class="page-dl">{taste}</dl></div>
      <div><h2>When to pour it</h2><ul class="page-list">{moments}</ul></div>
      <div><h2>The details</h2><dl class="page-dl">{facts}</dl></div>
    </section>

    {ingredients}
    <section class="page-section" id="colourways">
      <div class="page-section__head">
        <h2>Six colourways</h2>
        <div class="toggle toggle--page" role="group" aria-label="Lighting">
          <button class="toggle__btn is-active" data-mode="day" aria-pressed="true">Daylight</button>
          <button class="toggle__btn" data-mode="night" aria-pressed="false">Afterglow</button>
          <span class="toggle__thumb" aria-hidden="true"></span>
        </div>
      </div>
      <div class="colours">{colours}</div>
      {related}
    </section>

    <section class="page-cta">
      <h2>Be among the first to taste {p['name']}</h2>
      <p>Pre-orders are open, launching first in Nigeria. Choose your colourways and packs; no payment is taken until your order is ready to ship.</p>
      <a href="/#preorder" class="btn btn--gold">Reserve now</a>
    </section>
  </main>
"""
    return head(p["title"], p["desc"], p["path"], p["img"](p["hero"], "day"), "product", [ORG, crumb_ld] + ([product_ld] if p.get("offers") else [])) + body


# ---------------------------------------------------------------- journal
def article_page(a, articles):
    path = f"/journal/{a['slug']}/"
    crumb_html, crumb_ld = crumbs([("Home", "/"), ("Journal", "/journal/"), (a["title"], path)])
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["description"],
          "datePublished": a["date"], "dateModified": a.get("updated", a["date"]), "image": [SITE + a["image"]],
          "author": {"@type": "Organization", "name": BRAND, "url": SITE + "/"},
          "publisher": {"@type": "Organization", "name": BRAND, "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/eunoya-logo-mark.png"}},
          "mainEntityOfPage": SITE + path, "keywords": a["keyword"]}
    more = [x for x in articles if x["slug"] != a["slug"]][:3]
    more_html = "".join(f'<li><a href="/journal/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in more)
    date_h = dt.date.fromisoformat(a["date"]).strftime("%-d %B %Y")
    body = f"""{nav('/journal/')}{AGEGATE}
  <main class="page page--article">
    <article class="article">
      <header class="article__head">
        {crumb_html}
        <p class="eyebrow">Journal · {a['minutes']} min read</p>
        <h1>{esc(a['title'])}</h1>
        <p class="article__meta"><time datetime="{a['date']}">{date_h}</time> · By Eunóya</p>
      </header>
      <figure class="article__img"><img src="{a['image']}" alt="" width="760" height="1127" fetchpriority="high"></figure>
      <div class="prose">
{a['body']}
      </div>
      <aside class="article__more"><h2>Keep reading</h2><ul>{more_html}</ul></aside>
    </article>
  </main>
"""
    return head(f"{a['title']} | Eunóya", a["description"], path, a["image"], "article", [ORG, ld, crumb_ld]) + body


def journal_index(articles):
    crumb_html, crumb_ld = crumbs([("Home", "/"), ("Journal", "/journal/")])
    cards = "".join(
        f'<article class="jcard"><a href="/journal/{a["slug"]}/"><img src="{a["image"]}" alt="" loading="lazy" width="760" height="1127">'
        f'<div><p class="eyebrow">{dt.date.fromisoformat(a["date"]).strftime("%-d %b %Y")} · {a["minutes"]} min</p><h2>{esc(a["title"])}</h2>'
        f'<p>{esc(a["description"])}</p></div></a></article>' for a in articles)
    desc = "Stories on botanical drinks, hibiscus and zobo, yuzu, alcohol-free evenings and the craft behind Eunóya's CALM and CHILL."
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Eunóya Journal", "url": SITE + "/journal/", "description": desc,
          "blogPost": [{"@type": "BlogPosting", "headline": a["title"], "url": f"{SITE}/journal/{a['slug']}/", "datePublished": a["date"]} for a in articles]}
    body = f"""{nav('/journal/')}{AGEGATE}
  <main class="page page--journal">
    <header class="journal-head">
      {crumb_html}
      <p class="eyebrow">The Journal</p>
      <h1>Botanicals, ritual &amp; <em>slow drinks</em></h1>
      <p class="page-lede">{desc}</p>
    </header>
    <div class="jgrid">{cards}</div>
  </main>
"""
    return head("Journal: Botanical Drinks, Zobo & Yuzu | Eunóya", desc, "/journal/", OG_DEFAULT, "website", [ORG, ld, crumb_ld]) + body


# ---------------------------------------------------------------- build
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


LEGAL = ROOT / "content" / "legal"
LEGAL_ORDER = [("privacy", "Privacy Policy"), ("terms", "Terms")]


def read_legal(slug):
    """Legal pages live in content/legal/<slug>.md. A page with any [[placeholder]] left is a
    draft: it is not published, linked or listed in the sitemap until every placeholder is filled."""
    path = LEGAL / f"{slug}.md"
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    meta = dict((k.strip(), v.strip()) for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l))
    missing = sorted(set(re.findall(r"\[\[([^\]]+)\]\]", raw)))
    meta.update(slug=slug, body=markdown(m.group(2)), missing=missing)
    return meta


def legal_page(doc):
    path = f"/{doc['slug']}/"
    crumb_html, crumb_ld = crumbs([("Home", "/"), (doc["title"], path)])
    upd = dt.date.fromisoformat(doc["updated"]).strftime("%-d %B %Y")
    body = f"""{nav()}{AGEGATE}
  <main class="page page--article">
    <article class="article">
      <header class="article__head">
        {crumb_html}
        <p class="eyebrow">Eunóya</p>
        <h1>{esc(doc['title'])}</h1>
        <p class="article__meta">Last updated <time datetime="{doc['updated']}">{upd}</time></p>
      </header>
      <div class="prose">
{doc['body']}
      </div>
    </article>
  </main>
"""
    return head(f"{doc['title']} | Eunóya", doc["description"], path, OG_DEFAULT, "website", [ORG, crumb_ld]) + body


def main():
    articles = sorted((read_article(p) for p in CONTENT.glob("*.md") if p.name != "STYLE.md"),
                      key=lambda a: (a["date"], a["slug"]), reverse=True)
    links = "".join(f'<a href="/journal/{a["slug"]}/">{esc(a["title"])}</a>' for a in articles[:3])
    legal = [d for d in (read_legal(k) for k, _ in LEGAL_ORDER) if d]
    live = [d for d in legal if not d["missing"]]
    for d in legal:
        if d["missing"]:
            print(f"Draft, not published: content/legal/{d['slug']}.md still needs " + ", ".join(d["missing"]))
            stale = PUB / d["slug"] / "index.html"
            if stale.exists():
                stale.unlink(); stale.parent.rmdir()
    names = dict(LEGAL_ORDER)
    legal_links = ('<p class="footer__legal">' + " &middot; ".join(f'<a href="/{d["slug"]}/">{names[d["slug"]]}</a>' for d in live) + "</p>") if live else ""
    foot = FOOTER.replace("{journal_links}", links).replace("{legal_links}", legal_links)
    for d in live:
        write(PUB / d["slug"] / "index.html", legal_page(d) + foot)
    # the hand-written home page carries the same links between markers
    home = PUB / "index.html"
    html_home = home.read_text(encoding="utf-8")
    html_new = re.sub(r"(<!-- legal-links -->).*?(<!-- /legal-links -->)", lambda m: m.group(1) + legal_links + m.group(2), html_home, flags=re.S)
    if html_new != html_home:
        home.write_text(html_new, encoding="utf-8")
    for key in PRODUCTS:
        write(PUB / key / "index.html", product_page(key, articles) + foot)
    write(PUB / "journal" / "index.html", journal_index(articles) + foot)
    keep = {a["slug"] for a in articles}
    for d in (PUB / "journal").iterdir():
        if d.is_dir() and d.name not in keep and (d / "index.html").exists():
            (d / "index.html").unlink(); d.rmdir()   # article removed from content: remove its page
    for a in articles:
        write(PUB / "journal" / a["slug"] / "index.html", article_page(a, articles) + foot)
    today = dt.date.today().isoformat()
    urls = [("/", today, "1.0"), ("/calm/", today, "0.9"), ("/chill/", today, "0.9"), ("/journal/", today, "0.8")]
    urls += [(f"/journal/{a['slug']}/", a.get("updated", a["date"]), "0.7") for a in articles]
    urls += [(f"/{d['slug']}/", d["updated"], "0.3") for d in live]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod><priority>{p}</priority></url>" for u, d, p in urls]
    xml.append("</urlset>")
    write(PUB / "sitemap.xml", "\n".join(xml) + "\n")
    print(f"Built 2 product pages, journal index, {len(articles)} articles, sitemap with {len(urls)} URLs")
    print(f"Can lettering for Eunóya / CALM / CHILL in {brandify_pages()} HTML files")
    print(f"Versioned CSS/JS links in {stamp_assets()} HTML files")


TOKEN = re.compile(r"(<!--.*?-->|<[^>]+>)", re.S)
SKIP_TAGS = {"head", "script", "style", "title", "textarea", "option", "select", "svg", "noscript"}
BRAND_SPAN = re.compile(r'<span\b[^>]*class="[^"]*\b(?:sr-only|can-name|nm|wm)\b')
NAME_RE = re.compile(r"\bEun[oó]ya\b|\b(CALM|CHILL)\b")


def brand_name(m):
    if m.group(1):
        w = m.group(1)
        return f'<span class="nm"><span class="sr-only">{w}</span><span class="wm wm--{w.lower()}" aria-hidden="true"></span></span>'
    return '<span class="can-name">eunóya</span>'


def brandify(html):
    """Set every visible Eunóya / CALM / CHILL in the lettering printed on the cans:
    eunóya in lowercase Playfair Display, CALM and CHILL as the swash logotypes.
    Leaves <head>, scripts, attributes, form controls and already-styled names alone,
    so running it again changes nothing."""
    out, skip, span_depth = [], [], 0
    for part in TOKEN.split(html):
        if not part:
            continue
        if part.startswith("<"):
            if part.startswith("<!--"):
                out.append(part); continue
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", part)
            if m:
                closing, tag = m.group(1) == "/", m.group(2).lower()
                if span_depth:
                    if tag == "span":
                        span_depth += -1 if closing else (0 if part.endswith("/>") else 1)
                elif tag in SKIP_TAGS and not part.endswith("/>"):
                    if closing:
                        if skip and skip[-1] == tag:
                            skip.pop()
                    else:
                        skip.append(tag)
                elif not closing and tag == "span" and not skip and BRAND_SPAN.match(part):
                    span_depth = 1
            out.append(part)
        else:
            out.append(part if (skip or span_depth) else NAME_RE.sub(brand_name, part))
    return "".join(out)


def brandify_pages():
    changed = 0
    for page in PUB.rglob("*.html"):
        if "admin" in page.parts:
            continue
        text = page.read_text(encoding="utf-8")
        new = brandify(text)
        if new != text:
            page.write_text(new, encoding="utf-8"); changed += 1
    return changed


ASSET_REF = re.compile(r'((?:src|href)="/?assets/(?:css|js)/[\w.-]+\.(?:css|js))(?:\?v=[0-9a-f]+)?"')


def stamp_assets():
    """Add ?v=<content hash> to every CSS/JS link so phones never keep a stale copy
    (/assets/* is served with a one-year immutable cache)."""
    import hashlib
    changed = 0
    for page in PUB.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        def sub(m):
            f = PUB / m.group(1).split('"', 1)[1].lstrip("/")
            if not f.exists():
                return m.group(0)
            return f'{m.group(1)}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:8]}"'
        new = ASSET_REF.sub(sub, text)
        if new != text:
            page.write_text(new, encoding="utf-8"); changed += 1
    return changed


if __name__ == "__main__":
    main()
