/* EUNÓYA — night sky behind the home page hero.
   Layered twinkling stars, a soft milky-way band, slow drift, gentle parallax
   and the occasional golden shooting star. Pauses when off screen. */
(() => {
  const canvas = document.querySelector('.hero__sky');
  if (!canvas || !canvas.getContext) return;
  const hero = canvas.parentElement;
  const ctx = canvas.getContext('2d');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  // ivory, warm gold, cool blue-white, seafoam
  const TINTS = [[255, 250, 240], [255, 226, 176], [212, 228, 255], [182, 236, 222]];
  const pickTint = () => { const r = Math.random(); return r < .55 ? 0 : r < .75 ? 1 : r < .92 ? 2 : 3; };

  let w = 0, h = 0, dpr = 1, stars = [], bright = [], band = null, sprites = [];
  let shooters = [], nextShot = 0, raf = 0, running = false, lastT = 0, visible = true;
  let mx = 0, my = 0, px = 0, py = 0;

  // A soft glow sprite per tint, drawn once and reused for the brighter stars
  function makeSprites() {
    sprites = TINTS.map(([r, g, b]) => {
      const s = document.createElement('canvas'); const n = 64; s.width = s.height = n;
      const c = s.getContext('2d'); const m = n / 2;
      const grd = c.createRadialGradient(m, m, 0, m, m, m);
      grd.addColorStop(0, `rgba(${r},${g},${b},1)`);
      grd.addColorStop(.12, `rgba(${r},${g},${b},.75)`);
      grd.addColorStop(.35, `rgba(${r},${g},${b},.16)`);
      grd.addColorStop(1, `rgba(${r},${g},${b},0)`);
      c.fillStyle = grd; c.fillRect(0, 0, n, n);
      // fine diffraction cross
      c.globalCompositeOperation = 'lighter';
      const line = (x1, y1, x2, y2) => {
        const lg = c.createLinearGradient(x1, y1, x2, y2);
        lg.addColorStop(0, `rgba(${r},${g},${b},0)`); lg.addColorStop(.5, `rgba(${r},${g},${b},.55)`); lg.addColorStop(1, `rgba(${r},${g},${b},0)`);
        c.strokeStyle = lg; c.lineWidth = 1; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
      };
      line(0, m, n, m); line(m, 0, m, n);
      return s;
    });
  }

  // Milky-way band and faint nebula, painted once to an offscreen canvas
  function makeBand() {
    band = document.createElement('canvas');
    band.width = Math.round(w * dpr); band.height = Math.round(h * dpr);
    const c = band.getContext('2d'); c.scale(dpr, dpr);
    const x0 = -w * .1, y0 = h * .95, x1 = w * 1.1, y1 = h * .05;
    const dx = x1 - x0, dy = y1 - y0, len = Math.hypot(dx, dy), nx = -dy / len, ny = dx / len;
    const glows = [[184, 146, 74, .10], [128, 88, 160, .13], [80, 150, 140, .08], [214, 226, 255, .08]];
    for (let i = 0; i < 14; i++) {
      const t = Math.random(), off = (Math.random() - .5) * h * .18;
      const x = x0 + dx * t + nx * off, y = y0 + dy * t + ny * off;
      const rad = (.18 + Math.random() * .22) * Math.max(w, h);
      const [r, g, b, a] = glows[i % glows.length];
      const grd = c.createRadialGradient(x, y, 0, x, y, rad);
      grd.addColorStop(0, `rgba(${r},${g},${b},${a})`); grd.addColorStop(1, `rgba(${r},${g},${b},0)`);
      c.fillStyle = grd; c.fillRect(x - rad, y - rad, rad * 2, rad * 2);
    }
    const dust = Math.round(Math.min(4200, w * h / 300));
    for (let i = 0; i < dust; i++) {
      const t = Math.random();
      const g = (Math.random() + Math.random() + Math.random() - 1.5) / 1.5; // ~gaussian
      const off = g * h * .16;
      const x = x0 + dx * t + nx * off, y = y0 + dy * t + ny * off;
      const [r, gg, b] = TINTS[pickTint()];
      c.fillStyle = `rgba(${r},${gg},${b},${(.08 + Math.random() * .32) * (1 - Math.abs(g) * .6)})`;
      const s = .4 + Math.random() * .7; c.fillRect(x, y, s, s);
    }
  }

  function build() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = hero.clientWidth; h = hero.clientHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    const n = Math.max(160, Math.min(900, Math.round(w * h / 1800)));
    stars = []; bright = [];
    for (let i = 0; i < n; i++) {
      const z = Math.random();
      const s = { x: Math.random() * w, y: Math.random() * h, z,
        r: .35 + z * .9, a: .4 + Math.random() * .6, tw: .4 + Math.random() * 1.8, ph: Math.random() * 6.283, t: pickTint() };
      (Math.random() < .07 ? bright : stars).push(s);
    }
    bright.forEach((s) => { s.size = 10 + Math.random() * 16; s.a = .55 + Math.random() * .45; s.tw *= .6; });
    makeBand();
  }

  function spawnShooter(now) {
    const fromLeft = Math.random() < .5;
    const ang = (fromLeft ? 20 + Math.random() * 18 : 142 + Math.random() * 18) * Math.PI / 180;
    const speed = .55 + Math.random() * .5; // px per ms
    shooters.push({ x: fromLeft ? Math.random() * w * .55 : w * .45 + Math.random() * w * .55, y: Math.random() * h * .45,
      vx: Math.cos(ang) * speed, vy: Math.sin(ang) * speed, life: 0, max: 900 + Math.random() * 700, len: 110 + Math.random() * 170 });
    window.dispatchEvent(new CustomEvent('aevora:shootingstar'));
    nextShot = now + 3800 + Math.random() * 6500;
  }

  function draw(now, dt) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    px += (mx - px) * .04; py += (my - py) * .04;
    ctx.drawImage(band, px * 6, py * 4, w, h);

    const drift = dt * .0035; // the sky turns, very slowly
    for (const s of stars) {
      s.x += drift * (.3 + s.z); if (s.x > w + 2) s.x -= w + 4;
      const a = s.a * (.55 + .45 * Math.sin(now * .001 * s.tw + s.ph));
      const [r, g, b] = TINTS[s.t];
      ctx.fillStyle = `rgba(${r},${g},${b},${a})`;
      const x = s.x + px * s.z * 14, y = s.y + py * s.z * 10;
      ctx.fillRect(x, y, s.r, s.r);
    }
    for (const s of bright) {
      s.x += drift * 1.2; if (s.x > w + 20) s.x -= w + 40;
      const tw = .5 + .5 * Math.sin(now * .001 * s.tw + s.ph);
      ctx.globalAlpha = s.a * (.45 + .55 * tw);
      const size = s.size * (.85 + .25 * tw);
      ctx.drawImage(sprites[s.t], s.x + px * 18 - size / 2, s.y + py * 12 - size / 2, size, size);
    }
    ctx.globalAlpha = 1;

    for (let i = shooters.length - 1; i >= 0; i--) {
      const m = shooters[i]; m.life += dt; m.x += m.vx * dt; m.y += m.vy * dt;
      const p = m.life / m.max; if (p >= 1) { shooters.splice(i, 1); continue; }
      const fade = p < .15 ? p / .15 : 1 - (p - .15) / .85;
      const sp = Math.hypot(m.vx, m.vy), tx = m.x - m.vx / sp * m.len, ty = m.y - m.vy / sp * m.len;
      const lg = ctx.createLinearGradient(m.x, m.y, tx, ty);
      lg.addColorStop(0, `rgba(255,244,214,${.95 * fade})`); lg.addColorStop(.25, `rgba(226,198,140,${.45 * fade})`); lg.addColorStop(1, 'rgba(226,198,140,0)');
      ctx.strokeStyle = lg; ctx.lineWidth = 1.4; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(m.x, m.y); ctx.lineTo(tx, ty); ctx.stroke();
      ctx.globalAlpha = fade; ctx.drawImage(sprites[1], m.x - 9, m.y - 9, 18, 18); ctx.globalAlpha = 1;
    }
    if (!reduced && now > nextShot) spawnShooter(now);
  }

  function loop(now) {
    const dt = Math.min(64, now - (lastT || now)); lastT = now;
    draw(now, dt);
    raf = running ? requestAnimationFrame(loop) : 0;
  }
  function start() { if (running || reduced) return; running = true; lastT = 0; raf = requestAnimationFrame(loop); }
  function stop() { running = false; if (raf) cancelAnimationFrame(raf); raf = 0; }
  const sync = () => (visible && !document.hidden ? start() : stop());

  makeSprites(); build();
  nextShot = performance.now() + 2600;
  if (reduced) draw(performance.now(), 0); else sync();

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }).observe(hero);
  }
  document.addEventListener('visibilitychange', sync);

  let lastW = w, lastH = h, rt;
  window.addEventListener('resize', () => {
    clearTimeout(rt);
    rt = setTimeout(() => {
      // phones resize the viewport as the address bar slides; only rebuild on real changes
      if (hero.clientWidth === lastW && Math.abs(hero.clientHeight - lastH) < 140) return;
      lastW = hero.clientWidth; lastH = hero.clientHeight; build(); if (reduced) draw(performance.now(), 0);
    }, 200);
  });

  if (finePointer && !reduced) {
    hero.addEventListener('pointermove', (e) => {
      const r = hero.getBoundingClientRect();
      mx = (e.clientX - r.left) / r.width - .5; my = (e.clientY - r.top) / r.height - .5;
    });
    hero.addEventListener('pointerleave', () => { mx = 0; my = 0; });
  }
})();
