/* EUNÓYA — product & journal pages */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* ignore */ } },
  };

  // Age notice (shared with the home page)
  const gate = $('.agegate');
  if (gate && store.get('aevora-age') !== 'yes') {
    gate.hidden = false;
    document.body.classList.add('is-locked');
    gate.addEventListener('click', (e) => {
      const b = e.target.closest('[data-age]');
      if (!b) return;
      if (b.dataset.age === 'yes') { store.set('aevora-age', 'yes'); gate.hidden = true; document.body.classList.remove('is-locked'); }
      else { $('.agegate__under', gate).hidden = false; $('.agegate__actions', gate).hidden = true; }
    });
  }

  // Mobile menu
  const burger = $('.nav__burger'), menu = $('#mobile-menu');
  if (burger && menu) {
    const set = (open) => {
      menu.hidden = !open;
      burger.setAttribute('aria-expanded', String(open));
      burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      document.body.classList.toggle('is-locked', open);
    };
    burger.addEventListener('click', () => set(menu.hidden));
    menu.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menu.hidden) set(false); });
  }

  // Daylight / Afterglow on product pages
  const page = $('.page[data-mode]');
  if (page) {
    const imgs = $$('img[data-night]', page);
    const warm = () => imgs.forEach((i) => { const im = new Image(); im.src = i.dataset.night; });
    if ('requestIdleCallback' in window) requestIdleCallback(warm); else setTimeout(warm, 2500);
    $$('.toggle__btn[data-mode]', page).forEach((b) => b.addEventListener('click', () => {
      const mode = b.dataset.mode;
      if (page.dataset.mode === mode) return;
      page.dataset.mode = mode;
      $$('.toggle__btn[data-mode]', page).forEach((x) => { const on = x === b; x.classList.toggle('is-active', on); x.setAttribute('aria-pressed', String(on)); });
      imgs.forEach((img) => {
        img.classList.add('is-swapping');
        setTimeout(() => { img.onload = () => img.classList.remove('is-swapping'); img.src = img.dataset[mode]; if (img.complete) img.classList.remove('is-swapping'); }, 220);
      });
    }));
  }

  const yr = $('.js-year');
  if (yr) yr.textContent = new Date().getFullYear();
})();
