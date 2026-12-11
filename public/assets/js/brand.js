/* Eunóya — set every visible Eunóya / CALM / CHILL in the lettering printed on the cans.
   Static pages are already done at build time (tools/site_build.py brandify); this covers
   text that scripts write later (shop cards, bag, form messages). */
(() => {
  'use strict';
  const SKIP = new Set(['SCRIPT', 'STYLE', 'TITLE', 'TEXTAREA', 'OPTION', 'SELECT', 'INPUT', 'NOSCRIPT', 'svg', 'SVG']);
  const NAME = /\bEun[oó]ya\b|\b(CALM|CHILL)\b/g;
  const skipped = (el) => {
    for (; el && el !== document.body; el = el.parentElement) {
      if (SKIP.has(el.tagName) || el.isContentEditable) return true;
      if (el.classList && (el.classList.contains('nm') || el.classList.contains('can-name') || el.classList.contains('sr-only'))) return true;
    }
    return false;
  };
  const piece = (word) => {
    if (word === 'CALM' || word === 'CHILL') {
      const wrap = document.createElement('span'); wrap.className = 'nm';
      const sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = word;
      const wm = document.createElement('span'); wm.className = `wm wm--${word.toLowerCase()}`; wm.setAttribute('aria-hidden', 'true');
      wrap.append(sr, wm); return wrap;
    }
    const s = document.createElement('span'); s.className = 'can-name'; s.textContent = 'eunóya'; return s;
  };
  const fix = (node) => {
    const text = node.nodeValue;
    NAME.lastIndex = 0;
    if (!NAME.test(text) || skipped(node.parentElement)) return;
    const frag = document.createDocumentFragment();
    let last = 0;
    text.replace(NAME, (m, _w, i) => {
      if (i > last) frag.append(text.slice(last, i));
      frag.append(piece(m)); last = i + m.length; return m;
    });
    if (last < text.length) frag.append(text.slice(last));
    node.replaceWith(frag);
  };
  const scan = (root) => {
    if (root.nodeType === 3) return fix(root);
    if (root.nodeType !== 1 || skipped(root)) return;
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const found = [];
    while (walk.nextNode()) found.push(walk.currentNode);
    found.forEach(fix);
  };
  const start = () => {
    scan(document.body);
    new MutationObserver((records) => {
      for (const r of records) {
        if (r.type === 'characterData') fix(r.target);
        else r.addedNodes.forEach(scan);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
