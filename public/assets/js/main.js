/* EUNÓYA — interactions & motion */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const body = document.body;

  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* ignore */ } },
  };

  /* ---------- Split text into characters ---------- */
  $$('[data-split]').forEach((el) => {
    const text = el.textContent;
    el.textContent = '';
    [...text].forEach((ch, i) => {
      const s = document.createElement('span');
      s.className = 'char';
      s.style.setProperty('--i', i);
      s.textContent = ch;
      s.setAttribute('aria-hidden', 'true');
      el.appendChild(s);
    });
  });

  /* ---------- Split manifesto into words ---------- */
  $$('.reveal-words').forEach((el) => {
    const walk = (node) => {
      [...node.childNodes].forEach((n) => {
        if (n.nodeType === 3) {
          const frag = document.createDocumentFragment();
          n.textContent.split(/(\s+)/).forEach((w) => {
            if (!w.trim()) { frag.appendChild(document.createTextNode(w)); return; }
            const s = document.createElement('span');
            s.className = 'word';
            s.textContent = w;
            frag.appendChild(s);
          });
          n.replaceWith(frag);
        } else if (n.nodeType === 1) walk(n);
      });
    };
    walk(el);
  });

  /* ---------- Preloader → age gate ---------- */
  const gate = $('.agegate');
  const finishLoading = () => {
    body.classList.add('is-loaded');
    body.classList.remove('is-loading');
    if (store.get('aevora-age') !== 'yes') {
      setTimeout(() => {
        gate.hidden = false;
        body.classList.add('is-locked');
        $('[data-age="yes"]', gate).focus();
      }, reduced ? 0 : 1300);
    }
  };
  const minTime = reduced ? 0 : 1900;
  const start = performance.now();
  const ready = () => setTimeout(finishLoading, Math.max(0, minTime - (performance.now() - start)));
  if (document.readyState === 'complete') ready(); else window.addEventListener('load', ready);
  setTimeout(() => { if (!body.classList.contains('is-loaded')) finishLoading(); }, 5000);

  gate.addEventListener('click', (e) => {
    const b = e.target.closest('[data-age]');
    if (!b) return;
    if (b.dataset.age === 'yes') {
      store.set('aevora-age', 'yes');
      gate.hidden = true;
      body.classList.remove('is-locked');
    } else {
      $('.agegate__under', gate).hidden = false;
      $('.agegate__actions', gate).hidden = true;
    }
  });

  /* ---------- Nav ---------- */
  const nav = $('.nav');
  let lastY = 0;
  const onScrollNav = () => {
    const y = window.scrollY;
    nav.classList.toggle('is-scrolled', y > 40);
    nav.classList.toggle('is-hidden', y > lastY && y > 500 && !menuOpen);
    lastY = y;
  };

  const burger = $('.nav__burger');
  const menu = $('#mobile-menu');
  let menuOpen = false;
  const setMenu = (open) => {
    menuOpen = open;
    menu.hidden = !open;
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    body.classList.toggle('is-locked', open);
    $$('a', menu).forEach((a, i) => a.style.setProperty('--i', i));
  };
  burger.addEventListener('click', () => setMenu(!menuOpen));
  menu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menuOpen) setMenu(false); });

  /* ---------- Reveal on scroll ---------- */
  if ('IntersectionObserver' in window && !reduced) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
      });
    }, { threshold: 0.15, rootMargin: '0px 0px -8% 0px' });
    $$('.reveal').forEach((el) => io.observe(el));
  } else {
    $$('.reveal').forEach((el) => el.classList.add('is-in'));
  }

  /* ---------- Scroll-driven effects ---------- */
  const words = $$('.reveal-words .word');
  const manifesto = $('.manifesto__text');
  const parallax = $$('[data-parallax]');
  const rail = $('.chill__rail');
  const bar = $('.chill__progress span');

  const onScroll = () => {
    onScrollNav();
    const vh = window.innerHeight;
    if (manifesto && !reduced) {
      const r = manifesto.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (r.height + vh * 0.35)));
      const lit = Math.round(p * words.length);
      words.forEach((w, i) => w.classList.toggle('is-lit', i < lit));
    }
    if (!reduced) {
      parallax.forEach((el) => {
        const r = el.getBoundingClientRect();
        const mid = r.top + r.height / 2 - vh / 2;
        el.style.transform = `translate3d(0, ${(-mid * parseFloat(el.dataset.parallax)).toFixed(1)}px, 0)`;
      });
    }
  };
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) { requestAnimationFrame(() => { onScroll(); ticking = false; }); ticking = true; }
  }, { passive: true });
  if (reduced) words.forEach((w) => w.classList.add('is-lit'));
  onScroll();

  /* ---------- CALM: lighting + colourways ---------- */
  const calm = $('#calm');
  const calmImg = $('.calm__img', calm);
  const calmName = $('.calm__name', calm);
  let calmKey = 'vintage-ruby';
  let calmMode = 'day';
  const calmSrc = () => `assets/img/cans-g/calm-${calmKey}-${calmMode}.webp`;

  // warm the cache so swaps are silky
  const preload = () => $$('.swatch', calm).forEach((s) => ['day', 'night'].forEach((m) => {
    const i = new Image(); i.src = `assets/img/cans-g/calm-${s.dataset.key}-${m}.webp`;
  }));
  if ('requestIdleCallback' in window) requestIdleCallback(preload); else setTimeout(preload, 2500);

  const swapCalm = () => {
    const next = calmSrc();
    const name = calmName.textContent;
    calmImg.classList.add('is-swapping');
    setTimeout(() => {
      const done = () => { calmImg.classList.remove('is-swapping'); };
      calmImg.onload = done;
      calmImg.src = next;
      calmImg.alt = `Eunóya CALM in ${name}, ${calmMode === 'day' ? 'daylight' : 'afterglow after dark'}`;
      if (calmImg.complete) done();
    }, reduced ? 0 : 380);
  };

  $$('.toggle__btn', calm).forEach((b) => b.addEventListener('click', () => {
    if (b.dataset.mode === calmMode) return;
    calmMode = b.dataset.mode;
    calm.dataset.mode = calmMode === 'day' ? 'day' : 'night';
    $$('.toggle__btn', calm).forEach((x) => {
      const on = x === b;
      x.classList.toggle('is-active', on);
      x.setAttribute('aria-pressed', String(on));
    });
    swapCalm();
  }));

  $$('.swatch', calm).forEach((s) => s.addEventListener('click', () => {
    if (s.dataset.key === calmKey) return;
    calmKey = s.dataset.key;
    calmName.textContent = s.dataset.name;
    $$('.swatch', calm).forEach((x) => {
      const on = x === s;
      x.classList.toggle('is-active', on);
      x.setAttribute('aria-checked', String(on));
    });
    swapCalm();
  }));

  /* ---------- CHILL: daylight / afterglow ---------- */
  const chill = $('#chill');
  if (chill) {
    const chillImgs = $$('.chill__item img[data-night]', chill);
    const warm = () => chillImgs.forEach((img) => { const i = new Image(); i.src = img.dataset.night; });
    if ('requestIdleCallback' in window) requestIdleCallback(warm); else setTimeout(warm, 3000);
    $$('[data-chill-mode]', chill).forEach((b) => b.addEventListener('click', () => {
      const mode = b.dataset.chillMode;
      if (chill.dataset.mode === mode) return;
      chill.dataset.mode = mode;
      $$('[data-chill-mode]', chill).forEach((x) => { const on = x === b; x.classList.toggle('is-active', on); x.setAttribute('aria-pressed', String(on)); });
      chillImgs.forEach((img, i) => {
        img.classList.add('is-swapping');
        setTimeout(() => {
          const done = () => img.classList.remove('is-swapping');
          img.onload = done;
          img.src = img.dataset[mode];
          img.alt = img.alt.replace(/, (daylight|afterglow after dark)$/, '') + (mode === 'night' ? ', afterglow after dark' : ', daylight');
          if (img.complete) done();
        }, reduced ? 0 : 200 + i * 60);
      });
    }));
  }

  /* ---------- CHILL rail: drag + progress ---------- */
  if (rail) {
    let down = false, sx = 0, sl = 0, moved = false;
    rail.addEventListener('pointerdown', (e) => {
      if (e.pointerType !== 'mouse') return;
      down = true; moved = false; sx = e.clientX; sl = rail.scrollLeft;
      rail.classList.add('is-dragging');
    });
    window.addEventListener('pointermove', (e) => {
      if (!down) return;
      const dx = e.clientX - sx;
      if (Math.abs(dx) > 3) moved = true;
      rail.scrollLeft = sl - dx;
    });
    window.addEventListener('pointerup', () => { down = false; rail.classList.remove('is-dragging'); });
    rail.addEventListener('click', (e) => { if (moved) e.preventDefault(); }, true);
    const prog = () => {
      const max = rail.scrollWidth - rail.clientWidth;
      bar.style.width = `${max > 0 ? Math.max(8, (rail.scrollLeft / max) * 100) : 100}%`;
    };
    rail.addEventListener('scroll', prog, { passive: true });
    window.addEventListener('resize', prog);
    prog();
  }

  /* ---------- Gentle 3D tilt ---------- */
  if (!reduced && window.matchMedia('(hover: hover)').matches) {
    $$('[data-tilt]').forEach((el) => {
      el.addEventListener('pointermove', (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(1100px) rotateY(${x * 6}deg) rotateX(${-y * 6}deg) translateY(-4px)`;
      });
      el.addEventListener('pointerleave', () => { el.style.transform = ''; });
    });
  }

  /* ---------- First Release sign-up (stored by /api/signup, also sent to Netlify Forms) ---------- */
  $$('form[name="first-release"]').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const status = $('.form__status', form);
      const btn = $('button[type="submit"]', form);
      status.classList.remove('is-ok');
      status.textContent = 'Sending…';
      btn.disabled = true;
      try {
        const res = await fetch('/api/signup', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: form.elements.email.value, 'bot-field': form.elements['bot-field'].value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Sorry, that did not send. Please try again in a moment.');
        status.textContent = data.alreadySignedUp ? 'You are already on the list. We will be in touch.' : 'Thank you. You are on the list for the first Eunóya release.';
        status.classList.add('is-ok');
        form.reset();
      } catch (err) {
        status.textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });
  });

  const yr = $('.js-year');
  if (yr) yr.textContent = new Date().getFullYear();
})();
