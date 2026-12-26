// Renders brand-docs/stationery/src/*.html (made by tools/stationery.py) to print PDFs and PNG previews.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'brand-docs', 'stationery');
const SRC = path.join(OUT, 'src');
const url = (f) => 'file://' + path.join(SRC, f);

async function open(browser, file, w, h, scale = 1) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale });
  await page.goto(url(file), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  return page;
}

(async () => {
  const browser = await chromium.launch();
  const only = process.argv[2];
  const mm = (v) => Math.round(v * 96 / 25.4);

  if (!only || only === 'stationery') {
    // Letterhead: print PDF, preview, and header/footer art for the Word template
    let p = await open(browser, 'letterhead.html', mm(210), mm(297), 300 / 96);
    await p.pdf({ path: path.join(OUT, 'Eunoya_Letterhead_A4.pdf'), width: '210mm', height: '297mm', printBackground: true, preferCSSPageSize: true });
    await p.screenshot({ path: path.join(OUT, 'preview-letterhead.png') });
    await p.screenshot({ path: path.join(SRC, 'letterhead-header.png'), clip: { x: mm(25), y: mm(12), width: mm(160), height: mm(33) } });
    await p.screenshot({ path: path.join(SRC, 'letterhead-footer.png'), clip: { x: mm(25), y: mm(297 - 38), width: mm(160), height: mm(27) } });
    await p.close();

    // Business card: 2-page print PDF with bleed, previews cropped to the trim
    p = await open(browser, 'card.html', mm(91), mm(61) * 2, 600 / 96);
    await p.pdf({ path: path.join(OUT, 'Eunoya_Business_Card_85x55_3mm_bleed.pdf'), width: '91mm', height: '61mm', printBackground: true, preferCSSPageSize: true });
    const fronts = await p.$$('.page');
    const box0 = await fronts[0].boundingBox(), box1 = await fronts[1].boundingBox();
    const trim = (b) => ({ x: b.x + mm(3), y: b.y + mm(3), width: mm(85), height: mm(55) });
    await p.screenshot({ path: path.join(OUT, 'preview-card-front.png'), clip: trim(box0) });
    await p.screenshot({ path: path.join(OUT, 'preview-card-back.png'), clip: trim(box1) });
    await p.close();

    // Signature image: 600 px wide gold wordmark on transparent, shown at 150 px (4x for sharp retina display)
    p = await open(browser, 'signature-mark.html', 600, 200, 1);
    const svg = await p.$('svg');
    await svg.screenshot({ path: path.join(ROOT, 'public', 'assets', 'img', 'email', 'eunoya-signature-wordmark-v1.png'), omitBackground: true });
    await p.close();

    // Signature preview, with the local image so it shows before the site deploys
    p = await browser.newPage({ viewport: { width: 640, height: 400 }, deviceScaleFactor: 2 });
    const snippet = fs.readFileSync(path.join(OUT, 'Eunoya_Email_Signature_snippet.html'), 'utf8')
      .replace(/https:\/\/eunoyadrinks\.com\/assets\/img\/email\//, 'file://' + path.join(ROOT, 'public', 'assets', 'img', 'email') + '/');
    const tmp = path.join(SRC, 'signature-preview.html');
    fs.writeFileSync(tmp, `<!doctype html><meta charset="utf-8"><body style="margin:0;padding:28px;background:#fff">${snippet}</body>`);
    await p.goto('file://' + tmp, { waitUntil: 'load' });
    const t = await p.$('table');
    const b = await t.boundingBox();
    await p.screenshot({ path: path.join(OUT, 'preview-email-signature.png'), clip: { x: 0, y: 0, width: b.width + 56, height: b.height + 56 } });
    await p.close();
  }

  if (!only || only === 'profile') {
    if (fs.existsSync(path.join(SRC, 'profile.html'))) {
      const p = await open(browser, 'profile.html', mm(210), mm(297), 1);
      await p.pdf({ path: path.join(OUT, 'Eunoya_Company_Profile_A4.pdf'), width: '210mm', height: '297mm', printBackground: true, preferCSSPageSize: true });
      const pages = await p.$$('.pg');
      for (let i = 0; i < pages.length; i++) {
        await pages[i].screenshot({ path: path.join(SRC, `profile-p${i + 1}.png`) });
      }
      await p.close();
    }
    if (fs.existsSync(path.join(SRC, 'profile-bleed.html'))) {
      const b = await open(browser, 'profile-bleed.html', mm(216), mm(303), 1);
      await b.pdf({ path: path.join(OUT, 'Eunoya_Company_Profile_A4_3mm_bleed.pdf'), width: '216mm', height: '303mm', printBackground: true, preferCSSPageSize: true });
      await b.close();
    }
  }
  await browser.close();
  console.log('rendered');
})();
