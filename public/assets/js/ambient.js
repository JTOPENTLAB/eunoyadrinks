/* EUNÓYA — ambient night music, generated live in the browser (original, no audio files).
   Slow warm chords, a soft bass and sparse chime "stars", through a long reverb.
   Starts on page open where the browser allows, otherwise on the first tap; the Sound button turns it off. */
(() => {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  const KEY = 'aevora-sound';
  const store = {
    get() { try { return localStorage.getItem(KEY); } catch { return null; } },
    set(v) { try { localStorage.setItem(KEY, v); } catch { /* ignore */ } },
  };

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'sound';
  btn.setAttribute('aria-pressed', 'false');
  btn.setAttribute('aria-label', 'Play ambient music');
  btn.innerHTML = '<span class="sound__bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span><span class="sound__label">Sound</span>';
  document.body.appendChild(btn);

  let ctx = null, bus = null, master = null, playing = false, started = false, chordTimer = 0, sparkleTimer = 0, step = 0;
  const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
  // D add9 · B minor add11 · G major 9 · A add9
  const CHORDS = [[50, 57, 62, 64, 66, 69], [47, 54, 59, 62, 64, 66], [43, 50, 57, 59, 62, 66], [45, 52, 57, 59, 61, 64]];
  const CHIMES = [74, 76, 78, 81, 83, 86, 88, 90]; // D major pentatonic, high
  const CHORD_LEN = 9;

  function impulse(seconds, decay) {
    const len = Math.round(ctx.sampleRate * seconds), buf = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, decay);
    }
    return buf;
  }

  function init() {
    ctx = new AC();
    master = ctx.createGain(); master.gain.value = 0;
    // The browser decides when sound may start; begin the music the moment it is running
    ctx.onstatechange = () => {
      if (ctx.state === 'running' && playing && !started) startMusic();
      setUi(playing && ctx.state === 'running');
      if (ctx.state === 'running') disarm();
    };
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 3;
    const out = ctx.createGain(); out.gain.value = 2; // about twice as loud; the compressor keeps peaks smooth
    master.connect(comp).connect(out).connect(ctx.destination);

    const tone = ctx.createBiquadFilter(); tone.type = 'lowpass'; tone.frequency.value = 1900; tone.Q.value = .2;
    const lfo = ctx.createOscillator(), lfoAmt = ctx.createGain();
    lfo.frequency.value = .035; lfoAmt.gain.value = 650; lfo.connect(lfoAmt).connect(tone.frequency); lfo.start();

    const verb = ctx.createConvolver(); verb.buffer = impulse(6, 2.8);
    const dry = ctx.createGain(), wet = ctx.createGain(); dry.gain.value = .55; wet.gain.value = .75;
    bus = ctx.createGain();
    bus.connect(tone); tone.connect(dry).connect(master); tone.connect(verb).connect(wet).connect(master);
  }

  function voice(freq, at, len, level, type = 'sine', detune = 0) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.value = freq; o.detune.value = detune;
    g.gain.setValueAtTime(0, at);
    g.gain.linearRampToValueAtTime(level, at + 3.5);
    g.gain.setValueAtTime(level, at + len - 1);
    g.gain.linearRampToValueAtTime(0, at + len + 4.5);
    o.connect(g).connect(bus); o.start(at); o.stop(at + len + 5);
  }

  function playChord() {
    chordTimer = setTimeout(playChord, (CHORD_LEN - .5) * 1000);
    if (ctx.state !== 'running') return; // never pile up notes while the page is hidden
    const at = ctx.currentTime + .05, notes = CHORDS[step % CHORDS.length];
    notes.forEach((m, i) => {
      const lvl = i === 0 ? .03 : .022;
      voice(mtof(m), at, CHORD_LEN, lvl, 'sine', -4);
      voice(mtof(m), at, CHORD_LEN, lvl * .55, 'triangle', 5);
    });
    voice(mtof(notes[0] - 12), at, CHORD_LEN, .05, 'sine');
    step++;
  }

  function chime(m, at, level = .028) {
    const o = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sine'; o.frequency.value = mtof(m);
    o2.type = 'sine'; o2.frequency.value = mtof(m) * 3.01;
    const g2 = ctx.createGain(); g2.gain.value = .18;
    g.gain.setValueAtTime(0, at);
    g.gain.linearRampToValueAtTime(level, at + .015);
    g.gain.exponentialRampToValueAtTime(.0001, at + 3.2);
    o.connect(g); o2.connect(g2).connect(g); g.connect(bus);
    o.start(at); o2.start(at); o.stop(at + 3.3); o2.stop(at + 3.3);
  }

  function sparkle() {
    if (ctx.state === 'running') chime(CHIMES[Math.floor(Math.random() * CHIMES.length)], ctx.currentTime + .02, .018 + Math.random() * .016);
    sparkleTimer = setTimeout(sparkle, 1400 + Math.random() * 3200);
  }

  function shootingStar() {
    if (!playing) return;
    const at = ctx.currentTime + .02, base = Math.floor(Math.random() * 3);
    [0, 1, 2].forEach((k) => chime(CHIMES[base + k + 2], at + k * .11, .02));
  }

  function setUi(on) {
    btn.classList.toggle('is-on', on);
    btn.setAttribute('aria-pressed', String(on));
    btn.setAttribute('aria-label', on ? 'Pause ambient music' : 'Play ambient music');
  }

  function startMusic() {
    started = true;
    const now = ctx.currentTime;
    master.gain.cancelScheduledValues(now);
    master.gain.setValueAtTime(master.gain.value, now);
    master.gain.linearRampToValueAtTime(.9, now + 3);
    clearTimeout(chordTimer); clearTimeout(sparkleTimer);
    playChord(); sparkleTimer = setTimeout(sparkle, 2500);
  }

  function play() {
    if (!ctx) init();
    playing = true;
    const p = ctx.resume();
    if (p && p.catch) p.catch(() => { /* blocked until the first tap */ });
    if (ctx.state === 'running' && !started) startMusic();
    setUi(ctx.state === 'running');
  }

  function pause() {
    if (!playing) return;
    playing = false; started = false; setUi(false);
    clearTimeout(chordTimer); clearTimeout(sparkleTimer);
    const now = ctx.currentTime;
    master.gain.cancelScheduledValues(now);
    master.gain.setValueAtTime(master.gain.value, now);
    master.gain.linearRampToValueAtTime(0, now + 1.2);
    setTimeout(() => { if (!playing) ctx.suspend(); }, 1400);
  }

  btn.addEventListener('click', () => {
    btn.classList.remove('is-hint');
    if (playing && ctx && ctx.state === 'running') { pause(); store.set('off'); disarm(); }
    else { play(); store.set('on'); }
  });

  // Plays as soon as the page opens. Most browsers hold sound back until the visitor
  // first taps, clicks or presses a key (for a new visitor, the age check), so the
  // music starts on that first touch. Anyone who switched it off stays off.
  const GESTURES = ['pointerdown', 'touchend', 'keydown', 'click'];
  function unlock(e) {
    if (e.target && e.target.closest && e.target.closest('.sound')) return; // the button handles itself
    if (playing && ctx && ctx.state !== 'running') play();
  }
  function disarm() { GESTURES.forEach((t) => window.removeEventListener(t, unlock, true)); }
  if (store.get() !== 'off') {
    GESTURES.forEach((t) => window.addEventListener(t, unlock, true));
    play();
    setTimeout(() => { if (!(ctx && ctx.state === 'running')) btn.classList.add('is-hint'); }, 3000);
    setTimeout(() => btn.classList.remove('is-hint'), 11000);
  }

  // Home page welcome: when the browser is holding sound back, invite one tap to enter.
  // First-time visitors tap the age check instead, so they never see this.
  function adultConfirmed() { try { return localStorage.getItem('aevora-age') === 'yes'; } catch { return false; } }
  function welcome() {
    if (!document.querySelector('.hero__sky') || store.get() === 'off' || !adultConfirmed()) return;
    if (ctx && ctx.state === 'running') return;
    const veil = document.createElement('div');
    veil.className = 'welcome';
    veil.setAttribute('role', 'dialog');
    veil.setAttribute('aria-modal', 'true');
    veil.setAttribute('aria-label', 'Welcome to Eunóya');
    veil.innerHTML = '<div class="welcome__inner"><p class="eyebrow">Welcome back</p>'
      + '<p class="welcome__word"><span class="logo" aria-hidden="true"></span></p>'
      + '<button type="button" class="welcome__enter"><span class="welcome__ring" aria-hidden="true"></span>Tap to enter</button>'
      + '<button type="button" class="welcome__quiet">Enter without sound</button></div>';
    document.body.appendChild(veil);
    document.body.classList.add('is-locked');
    requestAnimationFrame(() => veil.classList.add('is-open'));
    const close = () => {
      veil.classList.remove('is-open'); document.body.classList.remove('is-locked');
      setTimeout(() => veil.remove(), 900);
    };
    veil.addEventListener('click', (e) => {
      if (e.target.closest('.welcome__quiet')) { disarm(); playing = false; setUi(false); close(); return; }
      play(); close(); // this tap is the gesture the browser needs
    });
    veil.querySelector('.welcome__enter').focus({ preventScroll: true });
  }
  if (document.querySelector('.hero__sky') && store.get() !== 'off') {
    const whenLoaded = () => setTimeout(welcome, 700);
    if (document.body.classList.contains('is-loaded')) whenLoaded();
    else new MutationObserver((_, obs) => {
      if (document.body.classList.contains('is-loaded')) { obs.disconnect(); whenLoaded(); }
    }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }

  window.addEventListener('aevora:shootingstar', shootingStar);
  document.addEventListener('visibilitychange', () => {
    if (!ctx || !playing) return;
    if (document.hidden) ctx.suspend(); else ctx.resume();
  });
})();
