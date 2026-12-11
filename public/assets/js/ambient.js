/* EUNÓYA — background music: "Welcome Home (Feel the Vibe)", an original Afrobeats x Amapiano welcome
   song with the slogan "Feel the vibe, not the buzz" in the Eunóya team's own voice, as recorded,
   cleaned up for clarity (no pitch tuning; tools/clean_voice.py, tools/compose_welcome.py).
   Plays ONLY on the home page and the CALM (alcohol-free) page: alcohol advertising rules say a drink
   ad must not link the drink to social success or a good time, so the song is kept away from CHILL
   and from the other pages. Elsewhere there is no music, no slogan and no Sound button.
   Starts on page open where the browser allows, otherwise on the first tap; the Sound button turns it off. */
(() => {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  if (!/^\/(index\.html)?$|^\/calm(\/|$)/.test(location.pathname)) return;
  const KEY = 'aevora-sound';
  const store = {
    get() { try { return localStorage.getItem(KEY); } catch { return null; } },
    set(v) { try { localStorage.setItem(KEY, v); } catch { /* ignore */ } },
  };

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'sound';
  btn.setAttribute('aria-pressed', 'false');
  btn.setAttribute('aria-label', 'Play music');
  btn.innerHTML = '<span class="sound__bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span><span class="sound__label">Sound</span>';
  document.body.appendChild(btn);

  // One song, rendered as a seamless loop. (ORDER can hold more songs; they would alternate with a crossfade.)
  const TRACKS = {
    calm: { url: '/assets/audio/eunoya-welcome-calm-v8.mp3', seconds: 103.448254, title: 'Welcome Home (Feel the Vibe)' },
  };
  const ORDER = ['calm'];
  const XFADE = 4, PLAYS_EACH = 1;
  const MUSIC_LEVEL = .5; // songs about 6 dB below the spoken slogan
  // "Feel the vibe, not the buzz", spoken, before the music begins (once per visit to a page)
  const TAG = { url: '/assets/audio/eunoya-slogan-v2.mp3', voice: 2.45 };
  let tagged = false;

  let ctx = null, master = null, chimeBus = null, playing = false, started = false;
  let current = null, turn = 0, switchAt = 0, ticker = 0;
  const cache = {};
  const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
  const CHIMES = [74, 76, 78, 81, 83, 86, 88, 90];

  function init() {
    ctx = new AC();
    master = ctx.createGain(); master.gain.value = 0;
    // The browser decides when sound may start; begin the music the moment it is running
    ctx.onstatechange = () => {
      if (ctx.state === 'running' && playing && !started) startMusic();
      setUi(playing && ctx.state === 'running');
      if (ctx.state === 'running') disarm();
    };
    master.connect(ctx.destination);
    chimeBus = ctx.createGain(); chimeBus.gain.value = .5; chimeBus.connect(master);
  }

  function decode(buf) {
    return new Promise((ok, fail) => {
      const p = ctx.decodeAudioData(buf, ok, fail);
      if (p && p.then) p.then(ok, fail);
    });
  }
  function load(key) {
    if (!cache[key]) {
      cache[key] = fetch(TRACKS[key].url).then((r) => r.arrayBuffer()).then(decode).then((audio) => {
        // MP3 encoders add a few ms of silence at the start; skip it so the loop stays seamless
        const d = audio.getChannelData(0); let i = 0;
        while (i < 8000 && Math.abs(d[i]) < 1e-3) i++;
        return { audio, start: i / audio.sampleRate, length: Math.min(TRACKS[key].seconds, audio.duration - i / audio.sampleRate) };
      });
      cache[key].catch(() => { delete cache[key]; });
    }
    return cache[key];
  }

  function playTrack(key, fadeIn, delay = 0) {
    return load(key).then((t) => {
      if (!playing) return;
      const src = ctx.createBufferSource(), g = ctx.createGain(), now = ctx.currentTime + .05 + delay;
      src.buffer = t.audio; src.loop = true; src.loopStart = t.start; src.loopEnd = t.start + t.length;
      g.gain.setValueAtTime(fadeIn ? 0 : MUSIC_LEVEL, now);
      if (fadeIn) g.gain.linearRampToValueAtTime(MUSIC_LEVEL, now + XFADE);
      src.connect(g).connect(master); src.start(now, t.start);
      if (current) {
        const old = current; old.gain.gain.cancelScheduledValues(now);
        old.gain.gain.setValueAtTime(old.gain.gain.value, now);
        old.gain.gain.linearRampToValueAtTime(0, now + XFADE);
        old.src.stop(now + XFADE + .1);
      }
      current = { src, gain: g, key };
      switchAt = ORDER.length > 1 ? now + t.length * PLAYS_EACH - XFADE : Infinity; // a single song just loops
      if (ORDER.length > 1) load(ORDER[(turn + 1) % ORDER.length]); // fetch the next song in the background
    });
  }

  function tick() {
    if (!playing || !current || ctx.state !== 'running') return;
    if (ctx.currentTime >= switchAt) { turn++; switchAt = Infinity; playTrack(ORDER[turn % ORDER.length], true); }
  }

  function chime(m, at, level = .028) {
    const o = ctx.createOscillator(), o2 = ctx.createOscillator(), g = ctx.createGain(), g2 = ctx.createGain();
    o.type = 'sine'; o.frequency.value = mtof(m);
    o2.type = 'sine'; o2.frequency.value = mtof(m) * 3.01; g2.gain.value = .18;
    g.gain.setValueAtTime(0, at);
    g.gain.linearRampToValueAtTime(level, at + .015);
    g.gain.exponentialRampToValueAtTime(.0001, at + 2.4);
    o.connect(g); o2.connect(g2).connect(g); g.connect(chimeBus);
    o.start(at); o2.start(at); o.stop(at + 2.5); o2.stop(at + 2.5);
  }

  function shootingStar() {
    if (!playing || !ctx || ctx.state !== 'running') return;
    const at = ctx.currentTime + .02, base = Math.floor(Math.random() * 3);
    [0, 1, 2].forEach((k) => chime(CHIMES[base + k + 2], at + k * .11, .02));
  }

  function setUi(on) {
    btn.classList.toggle('is-on', on);
    btn.setAttribute('aria-pressed', String(on));
    btn.setAttribute('aria-label', on ? 'Pause music' : 'Play music');
    btn.title = on && current ? 'Now playing: ' + TRACKS[current.key].title : '';
  }

  function startMusic() {
    started = true;
    const now = ctx.currentTime;
    master.gain.cancelScheduledValues(now);
    master.gain.setValueAtTime(master.gain.value, now);
    const withTag = !current && !tagged; // the slogan should be heard at full level from its first word
    master.gain.linearRampToValueAtTime(.85, now + (withTag ? .08 : 2.5));
    if (withTag) {
      tagged = true;
      // Say the slogan first, then let the music come in as the voice finishes
      const first = ORDER[turn % ORDER.length]; load(first).catch(() => {});
      fetch(TAG.url).then((r) => r.arrayBuffer()).then(decode).then((buf) => {
        if (!playing) return;
        const src = ctx.createBufferSource(); src.buffer = buf; src.connect(master); src.start(ctx.currentTime + .05);
        return playTrack(first, false, TAG.voice);
      }).catch(() => playTrack(first, true)).then(() => setUi(playing && ctx.state === 'running'));
    } else if (!current) playTrack(ORDER[turn % ORDER.length], true).then(() => setUi(playing && ctx.state === 'running'));
    clearInterval(ticker); ticker = setInterval(tick, 500);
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
    clearInterval(ticker);
    const now = ctx.currentTime;
    master.gain.cancelScheduledValues(now);
    master.gain.setValueAtTime(master.gain.value, now);
    master.gain.linearRampToValueAtTime(0, now + 1.2);
    setTimeout(() => { if (!playing) ctx.suspend(); }, 1400); // the song resumes where it stopped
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
