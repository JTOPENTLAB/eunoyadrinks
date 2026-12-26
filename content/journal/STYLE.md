# Eunóya Journal: writing and compliance rules

These rules apply to every article, whether a person or the weekly autopilot writes it.
An article that breaks a rule must not be published.

## Voice
- Warm, unhurried, confident. Short sentences. British English spelling (colour, flavour).
- Write for curious adults in Nigeria who want something better to drink. Nigeria is the launch market:
  use Nigerian settings and examples (Lagos and Abuja evenings, owambe, weddings, Christmas, Detty December,
  Ramadan iftar for CALM only). Keep British spelling, but don't write for a UK audience.
- Every article is about CALM or CHILL (or both) and nothing else. Good subjects: one drink's flavour and
  how to serve it; one of their ingredients (yuzu, elderflower, rose, mint, hibiscus, ginger, maca, saffron,
  damiana, Siberian ginseng, ashwagandha) by taste, aroma, origin and history; when and how to pour CALM or
  CHILL at an occasion; food pairings; the engraved, glowing cans and the craft behind them; CALM vs CHILL.
- Do not write about other drinks or brands: no recipes or guides for zobo, chapman, kunu, palm wine,
  cocktails, mocktails or other people's products. A passing mention of where a flavour comes from
  (e.g. CHILL is inspired by zobo) is fine; an article about that other drink is not.
- Mention CALM or CHILL by name throughout, and link to /calm/ or /chill/ at least once.
- 600 to 1,000 words. One H1 (the title, added by the template), then H2 sections.
- End with a short closing paragraph, not a hard sell.

## Facts you may use about the drinks
- CALM: Yuzu & Elderflower, 0.0% alcohol (alcohol-free), 330 ml can. Engraving glows pearl-seafoam after dark.
- CHILL: Hibiscus & Ginger Zest, 3.5% ABV, naturally fermented, 330 ml can, 18+ only. Engraving glows seafoam after dark.
- CALM ingredients: yuzu (8%), elderflower (1%), rose petal, damiana leaf, ashwagandha root, mint. 5.5 g sugar per can. Vegan, no caffeine.
- CHILL ingredients: hibiscus (12%), ginger zest (3%), maca root, damiana leaf, Siberian ginseng, saffron. 6.5 g sugar per can. Vegan. About 1.2 UK units per can.
- Both: tactile, vintage-engraved cans with raised lettering; six colourways each.
- Pre-orders are open on eunoyadrinks.com (no payment taken). The first release launches in Nigeria.
Do not invent prices, stockists, awards, launch dates, ingredient amounts, calories or sales figures.

## Never write (legal and brand safety)
- No health, medical or functional claims for any drink or ingredient: nothing about blood pressure,
  stress, sleep, anxiety, hormones, fertility, immunity, weight loss, detox, energy, mood or "benefits".
  If a topic is about benefits, write about taste, history and culture instead and say plainly that
  Eunóya makes no health claims.
- The botanicals (CALM: rose petal, damiana leaf, ashwagandha root; CHILL: maca root, damiana leaf,
  Siberian ginseng, saffron) may be named only as ingredients, described by taste, aroma and origin,
  as on the /calm/ and /chill/ pages. Never say or imply what they do to the body or mind
  (relaxing, calming, uplifting, energising, mood, stress, hormones, desire, stamina, confidence).
- No sexual, romantic-performance, aphrodisiac or "confidence" claims, especially for CHILL.
- CHILL is alcoholic: never suggest it for under-18s, pregnancy, driving, sport or work; never link it
  to social success, sexual success or "no hangover". Include "Please enjoy CHILL responsibly. 18+ only."
  in any article that mentions CHILL.
- Do not call CHILL "low alcohol" (in the UK that term is only allowed up to 1.2% ABV). Say "light" or "3.5% ABV".
- No disparaging competitors; no copied text; no made-up quotes or statistics. If you cite a fact
  (e.g. a definition), it must be widely established; prefer plain description over numbers.

## SEO
- Pick one main search phrase (e.g. "nigerian hibiscus drink") and use it in the title, description,
  first paragraph and one H2. Use natural variants elsewhere. Never keyword-stuff.
- title: under 60 characters. description: 140-160 characters.
- slug: lowercase-words-with-hyphens, matching the main phrase.
- Link to one or two other Journal articles where relevant: /journal/<slug>/.

## File format
Create `content/journal/<slug>.md`:

```
---
title: The article title
description: 140-160 character summary for Google.
date: YYYY-MM-DD
keyword: main search phrase
image: /assets/img/<existing image>.webp
---
Opening paragraph...

## A section heading
Text, **bold**, *italic*, [links](/calm/), lists with "- ", and numbered steps with "1. ".
```

Then run `python3 tools/site_build.py` to rebuild the Journal and sitemap.
