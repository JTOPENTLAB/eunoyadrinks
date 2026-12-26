"""Eunóya stationery: letterhead, business card and email signature.

Writes print-ready HTML into brand-docs/stationery/src/, which tools/stationery_render.cjs turns into
PDFs and PNG previews with Chromium. The Word letterhead and the email-signature images are made
from those renders. Run:  python3 tools/stationery.py && node tools/stationery_render.cjs && python3 tools/stationery.py --docx
(--docx also writes the crop-marked printer's PDFs of the company profile, business card and letterhead.)
"""
import pathlib, re, sys, io

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "brand-docs" / "stationery"
SRC = OUT / "src"
IMG = ROOT / "public" / "assets" / "img"
EMAIL_IMG = IMG / "email"

PERSON = {"name": "John Taiwo Ojoko", "title": "Founder / CEO"}
EMAIL = "info@eunoyadrinks.com"
SITE = "eunoyadrinks.com"
ADDRESS = "17 Callender Road, Erith, DA8 3DD, United Kingdom"
# Registered office in Nigeria, split in two for the letterhead footer.
REG_ADDRESS = ("Plot 1185, Cadastral Zone B06 N, Park Way, Mabushi District,",
               "Along Federal Ministry of Works, Mabushi, Abuja, F.C.T., Nigeria")
RC_NUMBER = "RC 10068412"  # Corporate Affairs Commission, Nigeria
PHONES = [("NG", "+234 707 080 0555"), ("UK", "+44 7522 215899")]
tel = lambda n: "tel:" + n.replace(" ", "")
TAGLINE = "Botanical drinks · Slowly made"

# Brand colours (public/assets/css/style.css); PRINT_GOLD is a little deeper so fine type holds up on paper.
ONYX, INK, WINE, GOLD, GOLD_LIGHT, IVORY, MUTED = "#120e0f", "#241a1c", "#6b0f1a", "#b8924a", "#e2c68c", "#f4ecdd", "#6d5f5a"
PRINT_GOLD = "#9a7a3c"

FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400'
         '&family=Jost:wght@300;400;500&display=block">')


def svg(name, cls, fill):
    s = (IMG / name).read_text()
    s = re.sub(r"<title>.*?</title>", "", s)
    return s.replace("<svg ", f'<svg class="{cls}" fill="{fill}" aria-hidden="true" ', 1)


def qr_svg(url, colour):
    import segno
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", dark=colour, light=None, border=0, xmldecl=False, svgns=True, nl=False)
    s = buf.getvalue().decode()
    # segno writes a fixed pixel size and no viewBox; swap them for a viewBox so the code scales to its box
    m = re.search(r'<svg ([^>]*?)width="(\d+)" height="(\d+)"( class="[^"]*")?', s)
    return s.replace(m.group(0), f'<svg {m.group(1)}class="qr" viewBox="0 0 {m.group(2)} {m.group(3)}" shape-rendering="crispEdges"', 1)


BASE_CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.caps{{font-family:Jost,Arial,sans-serif;text-transform:uppercase;letter-spacing:.32em;font-weight:400}}
.serif{{font-family:'Cormorant Garamond',Georgia,serif}}
"""


def letterhead():
    # A4. Header and footer only, so it prints on plain white paper and can be written on.
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Eunóya letterhead</title>{FONTS}<style>{BASE_CSS}
@page{{size:210mm 297mm;margin:0}}
body{{width:210mm;height:297mm;position:relative;background:#fff;color:{INK}}}
.head{{position:absolute;top:16mm;left:0;right:0;text-align:center}}
.head .wm{{width:52mm;height:auto;display:block;margin:0 auto}}
.head .tag{{font-size:6.6pt;color:{PRINT_GOLD};margin-top:3.2mm}}
.rule{{position:absolute;left:25mm;right:25mm;height:0;border-top:.25mm solid {GOLD}}}
.rule.r1{{top:42mm}} .rule.r2{{top:42.9mm;border-top-width:.1mm}}
.foot{{position:absolute;left:25mm;right:25mm;bottom:12mm;text-align:center}}
.foot .rule{{position:static;margin-bottom:4mm}}
.foot .lines{{font-size:6.4pt;color:{MUTED};letter-spacing:.28em}} .foot .lines+.lines{{margin-top:1.6mm}}
.foot .lines b{{color:{PRINT_GOLD};font-weight:400;margin:0 2.2mm}} .foot .lines.addr{{letter-spacing:.16em;font-size:6pt}} .foot .lines.tight{{margin-top:.8mm}}
.foot .brands{{margin-top:3mm;display:flex;justify-content:center;align-items:center;gap:4mm}}
.foot .brands svg{{height:3.2mm;width:auto}}
.foot .brands i{{width:1mm;height:1mm;border-radius:50%;background:{GOLD};display:block}}
</style></head><body>
<div class="head">{svg('eunoya-can-wordmark.svg','wm',ONYX)}<p class="caps tag">{TAGLINE}</p></div>
<div class="rule r1"></div><div class="rule r2"></div>
<div class="foot"><div class="rule"></div>
<p class="caps lines">{SITE}<b>·</b>{EMAIL}</p>
<p class="caps lines">{"<b>·</b>".join(f"{c} {n}" for c, n in PHONES)}</p>
<p class="caps lines addr">Registered office<b>·</b>{REG_ADDRESS[0]}</p>
<p class="caps lines addr tight">{REG_ADDRESS[1]}<b>·</b>{RC_NUMBER}</p>
<p class="caps lines addr">UK office<b>·</b>{ADDRESS}</p>
<div class="brands">{svg('calm-logotype.svg','b',MUTED)}<i></i>{svg('chill-logotype.svg','b',MUTED)}</div></div>
</body></html>"""


def card():
    # 85 x 55 mm trim + 3 mm bleed on every side = 91 x 61 mm pages. Type stays 5 mm inside the trim.
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Eunóya business card</title>{FONTS}<style>{BASE_CSS}
@page{{size:91mm 61mm;margin:0}}
.page{{width:91mm;height:61mm;position:relative;overflow:hidden;page-break-after:always}}
.front{{background:radial-gradient(120% 140% at 50% 30%,#2a1418 0%,{ONYX} 62%)}}
.front .frame{{position:absolute;left:8mm;top:8mm;right:8mm;bottom:8mm;border:.15mm solid rgba(226,198,140,.55)}}
.front .wm{{position:absolute;left:50%;top:44%;width:44mm;height:auto;transform:translate(-50%,-50%)}}
.front .tag{{position:absolute;left:0;right:0;top:40mm;text-align:center;font-size:4.6pt;color:{GOLD_LIGHT};letter-spacing:.36em}}
.back{{background:{IVORY};color:{INK}}}
.back .in{{position:absolute;left:10mm;top:9mm;right:10mm;bottom:9mm}}
.back .name{{font-size:13.5pt;font-weight:500;line-height:1}}
.back .title{{font-size:5.4pt;color:{PRINT_GOLD};margin-top:2.2mm}}
.back .rule{{width:14mm;border-top:.2mm solid {GOLD};margin:2.6mm 0 2.4mm}}
.back .c{{font-family:Jost,Arial,sans-serif;font-size:6.2pt;letter-spacing:.06em;line-height:1.6;color:{INK}}}
.back .cc{{display:inline-block;width:4.6mm;font-size:4.6pt;letter-spacing:.2em;color:{PRINT_GOLD}}}
.back .mark{{position:absolute;right:0;top:.6mm;width:16mm;height:auto}}
.back .ad{{position:absolute;left:0;bottom:0;right:19mm;font-family:Jost,Arial,sans-serif;font-size:5pt;line-height:1.45;letter-spacing:.02em;color:{MUTED}}}
.back .ad span{{display:block;font-size:3.8pt;letter-spacing:.28em;text-transform:uppercase;color:{PRINT_GOLD};margin-bottom:.5mm}}
.back .qr{{position:absolute;right:0;bottom:0;width:15mm;height:15mm}}
.back .qrl{{position:absolute;right:0;bottom:16.6mm;width:15mm;text-align:center;font-size:3.6pt;letter-spacing:.3em;color:{MUTED}}}
</style></head><body>
<section class="page front"><div class="frame"></div>{svg('eunoya-can-wordmark.svg','wm',GOLD_LIGHT)}<p class="caps tag">{TAGLINE}</p></section>
<section class="page back"><div class="in">
<p class="serif name">{PERSON['name']}</p><p class="caps title">{PERSON['title']}</p>
<div class="rule"></div>
<p class="c">{"<br>".join(f'<span class="cc">{c}</span>{n}' for c, n in PHONES)}<br>{EMAIL}<br>{SITE}</p>
{svg('eunoya-can-wordmark.svg','mark',WINE)}
<p class="ad"><span>Registered office &nbsp;·&nbsp; {RC_NUMBER}</span>{' '.join(REG_ADDRESS)}</p>
<p class="caps qrl">Visit</p>{qr_svg('https://' + SITE + '/', INK)}
</div></section>
</body></html>"""


def signature_mark():
    # Gold wordmark on a transparent background: readable in light and dark email apps.
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>*{{margin:0}}body{{background:transparent}}
svg{{display:block;width:600px;height:auto}}</style></head><body>{svg('eunoya-can-wordmark.svg','wm',GOLD)}</body></html>"""


def signature_html(img_url):
    # Email apps ignore web fonts and most CSS: one table, inline styles, Georgia / Arial, one hosted image.
    p = PERSON
    return f"""<!-- Eunóya email signature: {p['name']} -->
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse;font-family:Georgia,'Times New Roman',serif;color:{INK};">
  <tr>
    <td style="padding:0 18px 0 0;vertical-align:middle;">
      <a href="https://{SITE}/" style="text-decoration:none;"><img src="{img_url}" width="150" height="47" alt="eunóya" style="display:block;border:0;width:150px;height:47px;"></a>
    </td>
    <td style="padding:2px 0 2px 18px;border-left:1px solid {GOLD};vertical-align:middle;">
      <div style="font-size:17px;line-height:22px;color:{INK};">{p['name']}</div>
      <div style="font-family:Arial,Helvetica,sans-serif;font-size:10px;line-height:16px;letter-spacing:2.5px;text-transform:uppercase;color:{PRINT_GOLD};">{p['title']}</div>
      <div style="font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:19px;padding-top:6px;">
        {"".join(f'<span style="color:{PRINT_GOLD};font-size:10px;letter-spacing:1.5px;">{c}</span>&nbsp;<a href="{tel(n)}" style="color:{INK};text-decoration:none;">{n}</a><br>' for c, n in PHONES)}
        <a href="mailto:{EMAIL}" style="color:{INK};text-decoration:none;">{EMAIL}</a><br>
        <a href="https://{SITE}/" style="color:{WINE};text-decoration:none;">{SITE}</a>
      </div>
    </td>
  </tr>
</table>
"""


def signature_page(sig):
    # A page to open in a browser: shows the signature and copies it ready for pasting into webmail.
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Eunóya email signature</title><style>
body{{margin:0;padding:40px 20px;background:#f3efe8;font-family:Arial,Helvetica,sans-serif;color:{INK}}}
main{{max-width:640px;margin:0 auto}} h1{{font:500 20px Georgia,serif;margin:0 0 6px}} p{{font-size:14px;line-height:1.55;color:{MUTED}}}
.box{{background:#fff;border:1px solid #e4dccd;border-radius:10px;padding:28px 24px;margin:20px 0}}
button{{font:500 14px Arial,sans-serif;background:{INK};color:#fff;border:0;border-radius:6px;padding:11px 18px;cursor:pointer}}
#ok{{margin-left:10px;color:#2f7a4b;font-size:14px}} ol{{font-size:14px;line-height:1.7;padding-left:20px}}
</style></head><body><main>
<h1>Eunóya email signature</h1><p>Click <b>Copy signature</b>, then paste it into your email signature settings.</p>
<div class="box" id="sig">{sig}</div>
<button id="copy" type="button">Copy signature</button><span id="ok" hidden>Copied</span>
<h1 style="margin-top:32px">IONOS Webmail</h1>
<ol><li>Open Webmail and sign in as {EMAIL}.</li><li>Click the gear icon (Settings), then <b>Email</b>, then <b>Signature</b>.</li>
<li>Click into the signature box and paste (Ctrl+V, or Cmd+V on a Mac). Save.</li></ol>
<p>In Apple Mail, Outlook or Gmail, paste it into the signature box in the same way.</p>
</main><script>
document.getElementById('copy').onclick=async()=>{{const el=document.getElementById('sig');
try{{await navigator.clipboard.write([new ClipboardItem({{'text/html':new Blob([el.innerHTML],{{type:'text/html'}}),'text/plain':new Blob([el.innerText],{{type:'text/plain'}})}})]);}}
catch(e){{const r=document.createRange();r.selectNodeContents(el);const s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');s.removeAllRanges();}}
document.getElementById('ok').hidden=false;}};
</script></body></html>"""


CANS = IMG / "cans-g"
CALM_COLOURS = [("Ruby Red", "#8C0718"), ("Dusty Rose", "#C89EAF"), ("Champagne Cream", "#F2ECE2"),
                ("Onyx Black", "#111112"), ("Burgundy Plum", "#3E123C"), ("Midnight Navy", "#101D32")]
CHILL_COLOURS = [("Champagne Peach", "#E8C3A2"), ("Rose Lilac", "#BC9DB5"), ("Raspberry Magenta", "#941B4C"),
                 ("Antique Silver", "#AAA79E"), ("Midnight Navy", "#10213B"), ("Onyx Black", "#151617")]
RESPONSIBLY = "Please enjoy CHILL responsibly. 18+ only."


def profile():
    """A4 company profile: front cover, six inside pages, back cover. Every fact comes from the website
    copy; details we do not have yet are shown as marked blanks, never invented."""
    img = lambda f: "file://" + str(CANS / f)
    nm = lambda n, fill: f'<span class="nm">{svg(n.lower() + "-logotype.svg", "lt", fill)}</span>'
    calm, chill = (lambda f=INK: nm("CALM", f)), (lambda f=INK: nm("CHILL", f))
    swatches = lambda cs: "".join(f'<li><i style="background:{c}"></i>{n}</li>' for n, c in cs)
    resp = RESPONSIBLY.replace("CHILL", chill(MUTED))
    sys.path.insert(0, str(ROOT / "tools")); import site_build
    ingr_list = lambda k: "".join(
        f'<li><div class="hd"><b>{n}</b>{f"<span>{q}</span>" if q else ""}<i>{t}</i></div><p>{o}</p><p class="br"><em>What it brings</em>{br}</p></li>'
        for n, q, o, t, br in site_build.PRODUCTS[k]["ingredients"])
    def feature(k, n, photo, dark):
        P = site_build.PRODUCTS[k]
        name = calm(IVORY if dark else INK) if k == "calm" else chill(IVORY if dark else INK)
        taste = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in P["taste"])
        moments = "".join(f"<li>{m}</li>" for m in P["moments"])
        note = f'<p class="fnote">{resp} Not suitable during pregnancy or before driving.</p>' if k == "chill" else ""
        side = "right" if n % 2 else "left"
        return f'''<section class="pg feat feat--{side}{' dark' if dark else ''}">
  <figure><img src="{img(photo)}"></figure>
  <div class="ftext">
    <p class="caps eyebrow">{P['eyebrow']}</p>
    <h2 class="fname">{name}</h2><p class="fflav">{P['flavour']}</p>
    <p class="body">{P['lede']}</p>
    <h4 class="caps">How it tastes</h4><dl>{taste}</dl>
    <h4 class="caps">When to pour it</h4><ul>{moments}</ul>
    {note}
  </div>{folio(n, P['name'])}</section>'''
    arts = sorted((site_build.read_article(f) for f in (ROOT / "content" / "journal").glob("*.md") if f.name != "STYLE.md"),
                  key=lambda a: a["date"], reverse=True)[:10]  # ten most recent fit one page
    journal = "".join(f'<li><b>{a["title"]}</b><p>{a["description"]}</p><span class="caps">{SITE}/journal/{a["slug"]}/</span></li>' for a in arts)
    folio = lambda n, title: f'<footer class="fo"><span class="caps">{title}</span><span class="caps">eunóya · {n:02d}</span></footer>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Eunóya company profile</title>{FONTS}<style>{BASE_CSS}
@page{{size:210mm 297mm;margin:0}}
body{{color:{INK};font-family:'Cormorant Garamond',Georgia,serif}}
.pg{{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;background:#fbf8f2}}
.dark{{background:{ONYX};color:{IVORY}}}
.nm{{display:inline-block;white-space:nowrap;line-height:1}} .nm .lt{{height:.74em;width:auto;vertical-align:-.04em}}
.eyebrow{{font-size:7.2pt;color:{PRINT_GOLD}}} .dark .eyebrow{{color:{GOLD_LIGHT}}}
h2{{font-weight:400;font-size:34pt;line-height:1.02;margin:5mm 0 7mm}} h2 em{{color:{WINE}}} .dark h2 em{{color:{GOLD_LIGHT}}}
p.lead{{font-size:15pt;line-height:1.42}} p.body{{font-size:11.5pt;line-height:1.55;color:#3a2e2f}}
.rule{{width:18mm;border-top:.3mm solid {GOLD};margin:7mm 0}}
.fo{{position:absolute;left:20mm;right:20mm;bottom:11mm;display:flex;justify-content:space-between;font-size:6.2pt;color:{MUTED};border-top:.15mm solid rgba(184,146,74,.5);padding-top:3mm}}
.dark .fo{{color:rgba(244,236,221,.6)}}
.in{{position:absolute;left:20mm;right:20mm;top:22mm;bottom:26mm}}
/* covers */
.cover .photo{{position:absolute;left:0;right:0;top:66mm;height:166mm;display:flex}}
.cover .photo img{{width:50%;height:100%;object-fit:cover;object-position:50% 40%}}
.cover .shade{{position:absolute;left:0;right:0;top:66mm;height:166mm;background:linear-gradient(180deg,{ONYX} 0%,rgba(18,14,15,0) 14%,rgba(18,14,15,0) 84%,{ONYX} 100%)}}
.cover .top{{position:absolute;top:22mm;left:0;right:0;text-align:center}}
.cover .top .wm{{width:78mm;height:auto}}
.cover .top .tag{{font-size:7.6pt;color:{GOLD_LIGHT};margin-top:5mm}}
.cover .bot{{position:absolute;bottom:24mm;left:0;right:0;text-align:center}}
.cover .bot h1{{font-weight:400;font-style:italic;font-size:26pt;color:{IVORY}}}
.cover .bot p{{font-size:7.2pt;color:{GOLD_LIGHT};margin-top:4mm}}
.cover .frame{{position:absolute;inset:9mm;border:.2mm solid rgba(226,198,140,.45)}}
/* house */
.house{{display:grid;grid-template-columns:1fr 62mm;gap:12mm;height:100%}}
.house figure img{{width:62mm;height:auto;display:block}} .house figure img:first-child{{border-radius:31mm 31mm 0 0}} .house figure img+img{{margin-top:4mm}}
blockquote{{font-style:italic;font-size:19pt;line-height:1.3;color:{WINE};border-left:.4mm solid {GOLD};padding-left:6mm;margin-top:10mm}}
blockquote cite{{display:block;font-style:normal;font-size:7pt;color:{MUTED};margin-top:3mm}}
.facts{{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:10mm}}
.facts div{{border-top:.2mm solid {GOLD};padding-top:3mm}} .facts b{{display:block;font-weight:500;font-size:17pt}} .facts span{{font-size:6.6pt;color:{MUTED}}}
/* products */
.duo{{display:grid;grid-template-columns:1fr 1fr;gap:10mm;margin-top:4mm}}
.prod{{background:#fff;border:.2mm solid #eadfca}} .prod.d{{background:#1b1517;color:{IVORY};border-color:#1b1517}}
.prod img{{width:100%;height:92mm;object-fit:cover;display:block}}
.prod .t{{padding:6mm 6mm 7mm}} .prod .no{{font-size:6.4pt;color:{PRINT_GOLD}}} .prod.d .no{{color:{GOLD_LIGHT}}}
.prod h3{{font-weight:400;font-size:22pt;margin:2mm 0 1mm}} .prod .fl{{font-style:italic;font-size:13pt;color:{WINE}}} .prod.d .fl{{color:{GOLD_LIGHT}}}
.prod p{{font-size:10.4pt;line-height:1.5;margin-top:3mm}}
.prod dl{{display:grid;grid-template-columns:24mm 1fr;gap:1.4mm 3mm;margin-top:4mm;font-size:9.4pt}} .prod dt{{font-family:Jost,Arial;font-size:6pt;letter-spacing:.24em;text-transform:uppercase;color:{PRINT_GOLD};padding-top:.8mm}}
.prod.d dt{{color:{GOLD_LIGHT}}}
.resp{{font-family:Jost,Arial;font-size:7pt;letter-spacing:.06em;color:{MUTED};margin-top:6mm;text-align:center}}
/* ingredients */
.ingr{{display:grid;grid-template-columns:1fr 1fr;gap:12mm;margin-top:5mm}}
.ingr h3{{font-weight:400;font-size:20pt}} .ingr .meta span{{white-space:nowrap}} .ingr .meta{{font-size:5.8pt;color:{PRINT_GOLD};margin:2mm 0 4mm;line-height:1.6}}
.ingr ul{{list-style:none}} .ingr li{{border-top:.2mm solid rgba(184,146,74,.45);padding:2.2mm 0 2.4mm}}
.ingr li b{{font-weight:500;font-size:12.5pt}} .ingr li span{{font-family:Jost,Arial;font-size:6pt;letter-spacing:.2em;color:{PRINT_GOLD};margin-left:2.5mm;text-transform:uppercase}}
.ingr li p{{font-size:9.2pt;line-height:1.4;color:#3a2e2f;margin-top:.8mm}} .ingr li p.br em{{font-style:normal;font-family:Jost,Arial;font-size:5.6pt;letter-spacing:.18em;text-transform:uppercase;color:{PRINT_GOLD};margin-right:2mm}} .ingr li .hd{{display:flex;align-items:baseline;flex-wrap:wrap}} .ingr li i{{margin-left:auto;padding-left:3mm;font-size:9.4pt;color:{WINE}}}
p.small{{font-family:Jost,Arial;font-size:7pt;line-height:1.6;color:{MUTED};margin-top:4mm}}
/* product features */
.feat figure{{position:absolute;top:0;bottom:0;width:92mm}} .feat--left figure{{left:0}} .feat--right figure{{right:0}}
.feat figure img{{width:100%;height:100%;object-fit:cover}}
.feat .ftext{{position:absolute;top:22mm;bottom:26mm;width:88mm;display:flex;flex-direction:column;justify-content:center}} .feat--left .ftext{{right:16mm}} .feat--right .ftext{{left:18mm}}
.fname{{font-size:40pt;margin:5mm 0 0}} .fflav{{font-style:italic;font-size:17pt;color:{WINE};margin:1mm 0 6mm}} .dark .fflav{{color:{GOLD_LIGHT}}}
.dark p.body{{color:rgba(244,236,221,.85)}}
.feat h4{{font-weight:400;font-size:6.6pt;color:{PRINT_GOLD};margin:8mm 0 2mm}} .dark.feat h4{{color:{GOLD_LIGHT}}}
.feat dl div{{display:grid;grid-template-columns:18mm 1fr;gap:3mm;padding:2.2mm 0;border-top:.2mm solid rgba(184,146,74,.4);font-size:10.5pt}}
.feat dt{{font-family:Jost,Arial;font-size:6pt;letter-spacing:.22em;text-transform:uppercase;color:{PRINT_GOLD};padding-top:1mm}} .dark.feat dt{{color:{GOLD_LIGHT}}}
.feat ul{{list-style:none;font-size:10.5pt}} .feat li{{padding:1.6mm 0;border-top:.2mm solid rgba(184,146,74,.4)}}
.fnote{{font-family:Jost,Arial;font-size:7pt;line-height:1.6;color:{MUTED};margin-top:7mm}}
.feat .fo{{left:auto;right:auto;width:88mm}} .feat--left .fo{{right:16mm}} .feat--right .fo{{left:18mm}}
/* journal */
.jlist{{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:0 10mm;margin-top:6mm}}
.jlist li{{border-top:.2mm solid rgba(184,146,74,.45);padding:3mm 0 3.4mm}}
.jlist b{{font-weight:500;font-size:12pt;line-height:1.25;display:block}} .jlist p{{font-size:9.4pt;line-height:1.45;color:#3a2e2f;margin-top:1.2mm}}
.jlist span{{display:block;font-size:5.4pt;color:{PRINT_GOLD};margin-top:1.6mm;letter-spacing:.12em}}
/* craft */
.pillars{{display:grid;grid-template-columns:1fr 1fr;gap:9mm 12mm;margin-top:6mm}}
.pillars div{{border-top:.2mm solid rgba(226,198,140,.5);padding-top:4mm}} .pillars b{{font-family:'Cormorant Garamond';font-weight:400;font-size:24pt;color:{GOLD_LIGHT};display:block}}
.pillars h4{{font-weight:500;font-size:14pt;margin:1mm 0 2mm}} .pillars p{{font-size:10.6pt;line-height:1.55;color:rgba(244,236,221,.82)}}
.strip{{position:absolute;left:0;right:0;bottom:24mm;height:86mm;display:flex;gap:0}} .strip img{{flex:1;width:25%;height:100%;object-fit:cover}}
/* colourways */
.cw{{display:grid;grid-template-columns:1fr 1fr;gap:12mm;margin-top:6mm}}
.cw h3{{font-weight:400;font-size:18pt;margin-bottom:4mm}}
.cw ul{{list-style:none;display:grid;gap:3.2mm}} .cw li{{display:flex;align-items:center;gap:4mm;font-size:12pt}}
.cw li i{{width:11mm;height:11mm;border-radius:50%;border:.2mm solid rgba(0,0,0,.15);flex:none}}
.glow{{margin-top:12mm;display:grid;grid-template-columns:1fr 1fr;gap:6mm}} .glow figure{{position:relative}} .glow img{{width:100%;height:76mm;object-fit:cover;object-position:50% 30%;display:block}}
.glow figcaption{{font-size:6.4pt;color:{MUTED};margin-top:2mm}}
/* launch + contact */
.steps{{counter-reset:s;display:grid;gap:6mm;margin-top:4mm}} .steps>div{{display:grid;grid-template-columns:14mm 1fr;align-items:start}}
.steps>div::before{{counter-increment:s;content:counter(s,upper-roman);font-size:22pt;color:{GOLD}}}
.steps h4{{font-weight:500;font-size:14pt}} .steps p{{font-size:11pt;line-height:1.5;color:#3a2e2f;margin-top:1mm}}
.card{{margin-top:12mm;background:{IVORY};padding:9mm 10mm}}
.card .name{{font-size:22pt}} .card .role{{font-size:7pt;color:{PRINT_GOLD};margin-top:2mm}}
.card table{{margin-top:6mm;border-collapse:collapse;width:100%;font-size:11pt}} .card td{{padding:2.2mm 0;border-top:.15mm solid rgba(184,146,74,.45)}}
.card td:first-child{{font-family:Jost,Arial;font-size:6.2pt;letter-spacing:.24em;text-transform:uppercase;color:{MUTED};width:42mm}}
.blank{{color:#b0a596;font-style:italic}}
/* back */
.back .c{{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center}}
.back .wm{{width:64mm;height:auto}} .back .tag{{font-size:7pt;color:{GOLD_LIGHT};margin-top:5mm}}
.back .lt2{{margin-top:14mm;display:flex;justify-content:center;gap:7mm;align-items:center}} .back .lt2 svg{{height:7mm;width:auto}} .back .lt2 i{{width:1.4mm;height:1.4mm;border-radius:50%;background:{GOLD}}}
.back .site{{margin-top:16mm;font-size:8pt;color:{IVORY}}} .back .site b{{color:{GOLD_LIGHT};font-weight:400;margin:0 3mm}}
.back .legal{{position:absolute;left:20mm;right:20mm;bottom:14mm;text-align:center;font-family:Jost,Arial;font-size:6.6pt;letter-spacing:.06em;color:rgba(244,236,221,.55)}}
</style></head><body>

<section class="pg dark cover">
  <div class="photo"><img src="{img('calm-midnight-navy-night.webp')}"><img src="{img('chill-raspberry-magenta-day.webp')}"></div>
  <div class="shade"></div><div class="frame"></div>
  <div class="top">{svg('eunoya-can-wordmark.svg','wm',GOLD_LIGHT)}<p class="caps tag">{TAGLINE}</p></div>
  <div class="bot"><h1>Company Profile</h1><p class="caps">Est. 2026 · Launching first in Nigeria</p></div>
</section>

<section class="pg"><div class="in house">
  <div>
    <p class="caps eyebrow">The house</p>
    <h2>Made for the <em>pause</em> between moments</h2>
    <p class="lead">Eunóya makes two botanical drinks in engraved cans with raised lettering you can feel. One is zero alcohol and one is lightly fermented.</p>
    <div class="rule"></div>
    <p class="body">Botanicals are steeped slowly and poured into cans engraved like heirlooms, with raised lettering for your fingertips to read. In daylight the engraving shines gold; after dark it gives off a soft seafoam glow.</p>
    <blockquote>“Some things should be savoured slowly.”<cite class="caps">The eunóya philosophy</cite></blockquote>
    <div class="facts"><div><b>2</b><span class="caps">Botanical drinks</span></div><div><b>12</b><span class="caps">Colourways</span></div><div><b>330 ml</b><span class="caps">Engraved cans</span></div></div>
  </div>
  <figure><img src="{img('calm-porcelain-ivory-day.webp')}"><img src="{img('chill-raspberry-magenta-night.webp')}"></figure>
</div>{folio(2,'The house')}</section>

<section class="pg"><div class="in">
  <p class="caps eyebrow">The collection</p>
  <h2>Two rituals, <em>one house</em></h2>
  <div class="duo">
    <article class="prod"><img src="{img('calm-vintage-ruby-day.webp')}"><div class="t">
      <p class="caps no">No. 01 · Zero alcohol · 330 ml</p><h3>{calm()}</h3><p class="fl">Yuzu &amp; Elderflower</p>
      <p>An alcohol-free sparkling botanical drink: bright yuzu, honeyed elderflower and a cool mint finish.</p>
      <dl><dt>Alcohol</dt><dd>0.0% (alcohol-free)</dd><dt>Tasting</dt><dd>Yuzu · elderflower · mint</dd><dt>After dark</dt><dd>Botanicals glow pearl-seafoam</dd><dt>Colourways</dt><dd>Six</dd></dl>
    </div></article>
    <article class="prod d"><img src="{img('chill-onyx-black-night.webp')}"><div class="t">
      <p class="caps no">No. 02 · 3.5% ABV · 330 ml · 18+</p><h3>{chill(IVORY)}</h3><p class="fl">Hibiscus &amp; Ginger Zest</p>
      <p>A craft botanical drink, naturally fermented and inspired by zobo. Tart hibiscus, warming ginger zest and a gentle sparkle.</p>
      <dl><dt>Alcohol</dt><dd>3.5% ABV, naturally fermented</dd><dt>Tasting</dt><dd>Hibiscus · ginger · gentle sparkle</dd><dt>After dark</dt><dd>Engraving and top band glow seafoam</dd><dt>Colourways</dt><dd>Six</dd></dl>
    </div></article>
  </div>
  <p class="resp">{resp} Not suitable during pregnancy or before driving.</p>
</div>{folio(3,'The collection')}</section>

{feature('calm', 4, 'calm-midnight-navy-night.webp', True)}

{feature('chill', 5, 'chill-raspberry-magenta-day.webp', False)}

<section class="pg"><div class="in">
  <p class="caps eyebrow">Inside the can</p>
  <h2>What goes <em>into</em> each can</h2>
  <p class="body">Each drink starts with sparkling water and a little sugar. These are the botanicals that give it its character. Amounts are per 330 ml can.</p>
  <div class="ingr">
    <div><h3>{calm()}</h3><p class="caps meta"><span>0.0% alcohol</span> · <span>5.5 g sugar</span> · <span>Vegan</span> · <span>No caffeine</span></p><ul>{ingr_list('calm')}</ul></div>
    <div><h3>{chill()}</h3><p class="caps meta"><span>3.5% ABV</span> · <span>About 1.2 UK units</span> · <span>6.5 g sugar</span> · <span>Vegan</span> · <span>18+</span></p><ul>{ingr_list('chill')}</ul></div>
  </div>
  <p class="small">We describe our ingredients by taste and origin only, and make no health claims. Botanicals are not right for everyone: if you are pregnant, breastfeeding, taking medication or have a medical condition, check the label and speak to your doctor first. The full ingredient list, nutrition information and allergy advice are printed on every can. {resp}</p>
</div>{folio(6,'Inside the can')}</section>

<section class="pg dark"><div class="in">
  <p class="caps eyebrow">The craft</p>
  <h2>Made to be <em>held</em>,<br>not just seen</h2>
  <div class="pillars">
    <div><b>I</b><h4>Botanicals, steeped slowly</h4><p>Yuzu, elderflower, hibiscus and ginger, each chosen for a clear, honest flavour you can taste in the glass.</p></div>
    <div><b>II</b><h4>Engraved like an heirloom</h4><p>Fine-line illustration in the style of vintage engraving, with gold shading and the lettering standing out from the can.</p></div>
    <div><b>III</b><h4>Lettering you can feel</h4><p>The name, flavour and botanicals are raised from the surface, so you can read the can with your fingertips.</p></div>
    <div><b>IV</b><h4>An afterglow for evening</h4><p>On both drinks the engraving glows a soft pearl-seafoam once the lights go down. The lettering and red stamp never glow, so the name stays clear.</p></div>
  </div>
</div>
<div class="strip"><img src="{img('calm-midnight-navy-night.webp')}"><img src="{img('chill-champagne-peach-night.webp')}"><img src="{img('calm-vintage-onyx-night.webp')}"><img src="{img('chill-midnight-navy-night.webp')}"></div>
{folio(7,'The craft')}</section>

<section class="pg"><div class="in">
  <p class="caps eyebrow">Colourways</p>
  <h2>Twelve cans, <em>one signature</em></h2>
  <p class="body">Each drink comes in six colourways, every one engraved in the same hand. By day the engraving reads as warm gold; after dark it glows seafoam.</p>
  <div class="cw">
    <div><h3>{calm()}</h3><ul>{swatches(CALM_COLOURS)}</ul></div>
    <div><h3>{chill()}</h3><ul>{swatches(CHILL_COLOURS)}</ul></div>
  </div>
  <div class="glow">
    <figure><img src="{img('calm-vintage-ruby-day.webp')}" ><figcaption class="caps">Daylight · Ruby Red</figcaption></figure>
    <figure><img src="{img('calm-vintage-ruby-night.webp')}" ><figcaption class="caps">Afterglow · Ruby Red</figcaption></figure>
  </div>
</div>{folio(8,'Colourways')}</section>

<section class="pg"><div class="in">
  <p class="caps eyebrow">The first release</p>
  <h2>Launching first <em>in Nigeria</em></h2>
  <p class="lead">Eunóya's first release launches in Nigeria, with prices in Naira.</p>
  <div class="rule"></div>
  <div class="steps">
    <div><div><h4>Pre-orders are open</h4><p>Customers choose their drinks, colourways and packs at eunoyadrinks.com. Nothing is charged at pre-order: when an order is ready to ship, we email to confirm the price, delivery and payment.</p></div></div>
    <div><div><h4>The first-release list</h4><p>Members hear first about the launch, tasting evenings and new colourways, wherever they are.</p></div></div>
    <div><div><h4>Beyond Nigeria</h4><p>Outside Nigeria, pre-orders register interest. We contact people as soon as we can deliver to them.</p></div></div>
  </div>
  <div class="card">
    <p class="caps eyebrow">Work with us</p>
    <p class="body" style="margin-top:3mm">We would like to hear from stockists, distributors, hospitality venues, event partners and press.</p>
  </div>
</div>
<div class="strip"><img src="{img('chill-champagne-peach-day.webp')}"><img src="{img('calm-midnight-navy-day.webp')}"><img src="{img('chill-antique-silver-day.webp')}"><img src="{img('calm-rose-lilac-day.webp')}"></div>
{folio(9,'The first release')}</section>

<section class="pg"><div class="in">
  <p class="caps eyebrow">The Journal</p>
  <h2>Stories from <em>the table</em></h2>
  <p class="body">Our Journal is all about CALM and CHILL: how to serve them, food pairings, the ingredients and the occasions they suit, with new articles every week at {SITE}/journal.</p>
  <ul class="jlist">{journal}</ul>
  <p class="small">{resp}</p>
</div>{folio(10,'The Journal')}</section>

<section class="pg"><div class="in">
  <p class="caps eyebrow">Contact</p>
  <h2>Let's <em>talk</em></h2>
  <div class="card">
    <p class="serif name">{PERSON['name']}</p><p class="caps role">{PERSON['title']}</p>
    <table>
      <tr><td>Email</td><td>{EMAIL}</td></tr>
      <tr><td>Website</td><td>{SITE}</td></tr>
      <tr><td>Telephone</td><td>{"<br>".join(f"{n} ({c})" for c, n in PHONES)}</td></tr>
      <tr><td>Registered office</td><td>{' '.join(REG_ADDRESS)}</td></tr>
      <tr><td>UK office</td><td>{ADDRESS}</td></tr>
      <tr><td>Company registration</td><td>{RC_NUMBER} (Corporate Affairs Commission, Nigeria)</td></tr>
      <tr><td>NAFDAC registration</td><td class="blank">[ add when issued ]</td></tr>
    </table>
  </div>
  <p class="resp" style="text-align:left;margin-top:10mm">{resp}</p>
</div>{folio(11,'Contact')}</section>

<section class="pg dark back"><div class="c">
  {svg('eunoya-can-wordmark.svg','wm',GOLD_LIGHT)}<p class="caps tag">{TAGLINE}</p>
  <div class="lt2">{svg('calm-logotype.svg','x',IVORY)}<i></i>{svg('chill-logotype.svg','x',IVORY)}</div>
  <p class="caps site">{SITE}<b>·</b>{EMAIL}</p><p class="caps site" style="margin-top:4mm">{"<b>·</b>".join(n for c, n in PHONES)}</p>
</div><p class="legal">{RESPONSIBLY.replace('CHILL', chill('rgba(244,236,221,.55)'))} © 2026 Eunóya Drinks Limited.</p></section>
</body></html>"""


BLEED_CSS = """<style>
@page{size:216mm 303mm;margin:0}
.pg{width:216mm;height:303mm}
.trim{position:absolute;left:3mm;top:3mm;width:210mm;height:297mm}
.cover .photo,.cover .shade,.strip{left:-3mm;right:-3mm}
.feat figure{top:-3mm;bottom:-3mm;width:95mm}
.feat--left figure{left:-3mm} .feat--right figure{right:-3mm}
</style></head>"""


def with_bleed(html):
    # Print version: every page grows 3 mm on each side. Page backgrounds fill the bleed; artwork that
    # touches a trimmed edge (cover photos, can strips, feature photos) is pushed 3 mm past it.
    # All other content keeps its exact A4 position inside .trim.
    html = re.sub(r'(<section class="pg[^"]*">)', r'\1<div class="trim">', html)
    html = html.replace("</section>", "</div></section>")
    return html.replace("</head>", BLEED_CSS, 1)


def crop_marks(src, dst, tw, th, label, names=None, bleed=True):
    # Printer's file: each 3 mm bleed page placed on a sheet with 10 mm of white around the trim,
    # crop marks at each corner (starting 3 mm outside the trim, 5 mm long) and a label in the slug.
    import pymupdf as fitz
    if not src.exists():
        return
    mm = 72 / 25.4
    TW, TH, BL, M = tw * mm, th * mm, 3 * mm, 10 * mm
    W, H = TW + 2 * M, TH + 2 * M
    doc, out = fitz.open(src), fitz.open()
    for i in range(len(doc)):
        pg = out.new_page(width=W, height=H)
        b = BL if bleed else 0  # a trim-size source (no bleed) sits exactly on the trim
        pg.show_pdf_page(fitz.Rect(M - b, M - b, M + TW + b, M + TH + b), doc, i)
        x0, y0, x1, y1 = M, M, M + TW, M + TH
        for x in (x0, x1):
            for y, d in ((y0, -1), (y1, 1)):
                pg.draw_line((x, y + d * BL), (x, y + d * (BL + 5 * mm)), color=(0, 0, 0), width=0.25)
        for y in (y0, y1):
            for x, d in ((x0, -1), (x1, 1)):
                pg.draw_line((x + d * BL, y), (x + d * (BL + 5 * mm), y), color=(0, 0, 0), width=0.25)
        part = names[i] if names else f"page {i + 1} of {len(doc)}"
        pg.insert_text((M + 3 * mm, H - 3.2 * mm), f"{label}  |  {part}  |  {tw} x {th} mm  |  {'3 mm bleed' if bleed else 'no bleed: nothing prints to the edge'}",
                       fontsize=5, fontname="helv", color=(0.35, 0.35, 0.35))
    out.save(dst, garbage=3, deflate=True)


def all_crop_marks():
    crop_marks(OUT / "Eunoya_Company_Profile_A4_3mm_bleed.pdf", OUT / "Eunoya_Company_Profile_A4_print_crop_marks.pdf",
               210, 297, "Eunoya Company Profile")
    crop_marks(OUT / "Eunoya_Business_Card_85x55_3mm_bleed.pdf", OUT / "Eunoya_Business_Card_85x55_print_crop_marks.pdf",
               85, 55, "Eunoya business card", ["front", "back"])
    crop_marks(OUT / "Eunoya_Letterhead_A4.pdf", OUT / "Eunoya_Letterhead_A4_print_crop_marks.pdf",
               210, 297, "Eunoya letterhead", ["page 1 of 1"], bleed=False)


def build_docx():
    # Word template: the rendered header and footer art in the page header/footer, Georgia body text.
    from docx import Document
    from docx.shared import Mm, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin = s.right_margin = Mm(25)
    s.top_margin, s.bottom_margin = Mm(52), Mm(48)
    s.header_distance, s.footer_distance = Mm(0), Mm(0)
    for part, img, top in ((s.header, "letterhead-header.png", True), (s.footer, "letterhead-footer.png", False)):
        para = part.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_before = Mm(14) if top else Mm(0)
        para.paragraph_format.space_after = Mm(0) if top else Mm(10)
        para.add_run().add_picture(str(SRC / img), width=Mm(160))
    st = d.styles["Normal"]
    st.font.name, st.font.size, st.font.color.rgb = "Georgia", Pt(11), RGBColor(0x24, 0x1A, 0x1C)
    st.paragraph_format.space_after, st.paragraph_format.line_spacing = Pt(8), 1.25
    for t in ("[Date]", "", "[Recipient name]", "[Company]", "[Address]", "", "Dear [Name],",
              "[Your letter begins here.]", "", "Kind regards,", "", "", PERSON["name"], PERSON["title"], "Eunóya"):
        d.add_paragraph(t)
    d.core_properties.title = "Eunóya letterhead"
    d.save(OUT / "Eunoya_Letterhead.docx")
    print("wrote", OUT / "Eunoya_Letterhead.docx")


if __name__ == "__main__":
    SRC.mkdir(parents=True, exist_ok=True)
    EMAIL_IMG.mkdir(parents=True, exist_ok=True)
    if "--docx" in sys.argv:
        build_docx()
        all_crop_marks()
        sys.exit()
    img_url = f"https://{SITE}/assets/img/email/eunoya-signature-wordmark-v1.png"
    sig = signature_html(img_url)
    files = {"letterhead.html": letterhead(), "card.html": card(), "signature-mark.html": signature_mark(), "profile.html": profile(), "profile-bleed.html": with_bleed(profile())}
    for n, t in files.items():
        (SRC / n).write_text(t)
    (OUT / "Eunoya_Email_Signature.html").write_text(signature_page(sig))
    (OUT / "Eunoya_Email_Signature_snippet.html").write_text(sig)
    print("wrote", ", ".join(files), "+ signature")
