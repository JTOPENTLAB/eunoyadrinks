"""Eunóya — "Welcome Home (Feel the Vibe)": original high-energy Afrobeats x Amapiano welcome song.
Usage: python3 tools/compose_welcome.py out.wav calm|chill [guide]

Four-on-the-floor kick, deep log drum pumping against it, shekere, congas and talking-drum calls,
a marimba + brass hook riff, snare-roll build-ups into drops, a breakdown and filter sweeps.
The owner's own recording of "Feel the vibe, not the buzz" is used as it was
recorded (no pitch tuning, no synthetic choir: those sounded robotic): the spoken slogan lands
on each drop, in the breakdown and in the outro.
With "guide", renders a sing-along guide (beat, click, guide melody) for recording lyric lines.
Built as a seamless loop: the reverb tail of the last bar is wrapped onto the start."""
import numpy as np, pedalboard as pb, sys, json, os
from scipy.signal import butter, lfilter, sosfilt
sys.path.insert(0, os.path.dirname(__file__))
import voice_to_song as V

THEME = sys.argv[2] if len(sys.argv) > 2 else 'calm'
MODE = sys.argv[3] if len(sys.argv) > 3 else ''
RECORD = MODE == 'record'          # full-length backing laid out for the lyric sheet, to sing over
GUIDE = MODE == 'guide' or RECORD
SR = 44100; BPM = 116 if THEME == 'calm' else 113
BEAT = 60 / BPM; BAR = 4 * BEAT; S16 = BEAT / 4
rng = np.random.default_rng(21)
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- harmony + form
if THEME == 'calm':   # D major: Bm G D A anthem in the hook
    HOOKP = ['Bm7', 'Gmaj7', 'Dmaj7', 'A7sus']; VERSEP = ['Gmaj7', 'A7sus', 'F#m7', 'Bm7']
    K = 50; PENTA = [62, 64, 66, 69, 71, 74, 76, 78, 81]
    RIFF = [(0, .5, 74), (.75, .25, 76), (1, .5, 78), (1.5, .5, 76), (2, .75, 74), (3, .5, 71), (3.5, .5, 74),
            (4, .5, 76), (4.75, .25, 74), (5, .5, 71), (5.5, .5, 69), (6, 1.5, 71)]
else:                 # B minor: deeper, warmer
    HOOKP = ['Bm9', 'Gmaj7', 'Em7', 'F#m7']; VERSEP = ['Gmaj7', 'A7sus', 'Bm9', 'Bm9']
    K = 47; PENTA = [59, 62, 64, 66, 69, 71, 74, 76, 78]
    RIFF = [(0, .5, 71), (.75, .25, 74), (1, .5, 76), (1.5, .5, 74), (2, .75, 71), (3, .5, 69), (3.5, .5, 71),
            (4, .5, 74), (4.75, .25, 71), (5, .5, 69), (5.5, .5, 66), (6, 1.5, 69)]
CH = {'Gmaj7': (31, [54, 57, 59, 62]), 'F#m7': (30, [52, 54, 57, 61]), 'Em7': (28, [50, 54, 55, 59]),
      'A7sus': (33, [52, 55, 57, 62]), 'Bm7': (35, [50, 54, 57, 61]), 'Bm9': (35, [50, 54, 57, 61]),
      'Dmaj7': (38, [54, 57, 61, 62])}
SECTIONS = [('intro', HOOKP), ('build', HOOKP[:2]), ('drop', HOOKP * 2), ('verse', VERSEP * 2), ('build', VERSEP[2:]),
            ('drop', HOOKP * 2), ('break', HOOKP), ('build', HOOKP[2:]), ('drop2', HOOKP * 2), ('outro', HOOKP)]
if RECORD:  # Intro 4 | Verse 8 | Pre 4 | Chorus 10 | Verse 8 | Pre 4 | Chorus 10 | Instrumental 8 | Bridge 6 | Final chorus 10 | Outro 4
    CHORUS = HOOKP * 2 + HOOKP[:2]
    SECTIONS = [('intro', HOOKP), ('verse', VERSEP * 2), ('pre', VERSEP[:2]), ('build', VERSEP[2:]), ('drop', CHORUS),
                ('verse', VERSEP * 2), ('pre', VERSEP[:2]), ('build', VERSEP[2:]), ('drop', CHORUS),
                ('inst', HOOKP * 2), ('break', HOOKP), ('build', HOOKP[2:]), ('drop2', CHORUS), ('outro', HOOKP)]
ALIAS = {'pre': 'verse', 'inst': 'drop'}
bars = [(s, c) for s, cs in SECTIONS for c in cs]
NB = len(bars); DUR = NB * BAR; N = int(DUR * SR); TAIL = int(4 * SR)
STEMS = ('kick', 'drums', 'perc', 'log', 'keys', 'riff', 'pad', 'choir', 'fx', 'lead', 'harm', 'adlib', 'click', 'guide')
stems = {k: (np.zeros(N + TAIL), np.zeros(N + TAIL)) for k in STEMS}
KICKS = []

def swing(step): return step * S16 + (0.035 * S16 if step % 2 else 0)
def add(stem, sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); sig = sig * gain
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N + TAIL - i)
    if n <= 0: return
    l, r = stems[stem]; gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    l[i:i + n] += sig[:n] * gl * 1.414; r[i:i + n] += sig[:n] * gr * 1.414
def bp_noise(n, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), min(hi, SR / 2 - 200) / (SR / 2)], 'band'); return lfilter(b, a, rng.normal(0, 1, n))

# ---------------------------------------------------------------- drums
def kick():
    n = int(.32 * SR); t = np.arange(n) / SR
    f = 47 + 125 * np.exp(-t / .035); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / .17); click = bp_noise(n, 1500, 6000) * np.exp(-t / .004) * .25
    return np.tanh(1.5 * (body + click)) * .9
def clap():
    n = int(.3 * SR); t = np.arange(n) / SR; nz = bp_noise(n, 1000, 5000)
    e = sum(np.exp(-np.maximum(t - d, 0) / .007) * (t >= d) for d in (0, .009, .019)) + np.exp(-t / .09) * .4
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / .05) * .5
    return (nz * e * .45 + tone) * .8
def snare_hit(g=1.0):
    n = int(.14 * SR); t = np.arange(n) / SR
    return (bp_noise(n, 1500, 7000) * .5 + np.sin(2 * np.pi * 210 * t) * .5) * np.exp(-t / .045) * g * .6
def hat(open_=False):
    n = int((.18 if open_ else .05) * SR); t = np.arange(n) / SR
    return bp_noise(n, 6500, 11000) * np.exp(-t / (.06 if open_ else .012)) * (.12 if open_ else .1)
def shaker(v):
    n = int(.07 * SR); t = np.arange(n) / SR
    return bp_noise(n, 3500, 8500) * np.minimum(1, t / .01) * np.exp(-t / .022) * .16 * v
def shekere(v):
    n = int(.09 * SR); t = np.arange(n) / SR
    return bp_noise(n, 2500, 6500) * np.minimum(1, t / .004) * np.exp(-t / .03) * .22 * v
def conga(m, slap=False):
    n = int(.35 * SR); t = np.arange(n) / SR; f = mtof(m) * (1 + .2 * np.exp(-t / .02))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (.08 if slap else .15)) + bp_noise(n, 800, 4000) * np.exp(-t / .004) * .3) * .45
def talking(m0, m1, length, g=.5):
    n = int(length * SR); t = np.arange(n) / SR
    f = mtof(m0) + (mtof(m1) - mtof(m0)) * np.clip(t / (length * .6), 0, 1)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR); s = np.tanh(1.8 * s)
    return s * np.minimum(1, t / .003) * np.exp(-t / .2) * g
def crash():
    n = int(2.2 * SR); t = np.arange(n) / SR
    return bp_noise(n, 4000, 15000) * np.exp(-t / .7) * .22
def riser(length):
    n = int(length * SR); t = np.arange(n) / SR; x = t / length
    nz = np.zeros(n); blk = 2048
    for i in range(0, n, blk):
        lo = 300 + 5000 * x[i] ** 2; nz[i:i + blk] = bp_noise(min(blk, n - i), lo, lo * 2.5)
    tone = np.sin(2 * np.pi * np.cumsum(200 * 2 ** (2 * x)) / SR) * .15
    return (nz * .35 + tone) * x ** 2
def boom():
    n = int(1.4 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t / .1)) / SR) * np.exp(-t / .5) * .7
KICK, CLAP = kick(), clap()
SHAKE_V = [1, .45, .7, .45] * 4
SHEK = [0, 3, 6, 8, 11, 14]
CONGA_PAT = [(2, 62, False), (5, 57, True), (7, 62, False), (10, 64, True), (13, 57, False), (15, 62, True)]

# ---------------------------------------------------------------- log drum
def log_drum(m, length, vel=1.0, slide=0):
    n = int((length + .12) * SR); t = np.arange(n) / SR; f0 = mtof(m)
    f = f0 * (1 + .75 * np.exp(-t / .01)) * 2 ** (slide * np.clip((t - .05) / max(length, .05), 0, 1) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + .55 * np.sin(2 * ph + .4) * np.exp(-t / .12) + .2 * np.sin(3 * ph) * np.exp(-t / .06)
    s = np.tanh(2.6 * s) / 1.2
    e = np.minimum(1, t / .0015) * np.exp(-t / (.16 + .22 * min(length, 1)))
    off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .025)
    return s * e * vel * .55
LOG_DROP = [(0, 0, 3, 0), (3, 0, 2, 0), (6, 7, 2, 0), (8, 0, 2, 0), (11, 10, 1, 0), (12, 12, 2, -5), (14, 7, 2, 0)]
LOG_VERSE = [(0, 0, 3, 0), (6, 7, 2, 0), (10, 0, 2, 0), (13, 12, 3, -3)]

# ---------------------------------------------------------------- melodic instruments
def piano(m, length, vel=1.0):
    n = int((length + .7) * SR); t = np.arange(n) / SR; f = mtof(m)
    s = sum(a * np.sin(2 * np.pi * f * k * t * (1 + .0004 * k * k)) * np.exp(-t * (1.4 + .9 * k)) for k, a in ((1, 1), (2, .45), (3, .2), (4, .08)))
    e = np.minimum(1, t / .003); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .07)
    return s * e * vel * .13
def marimba(m, vel=1.0):
    n = int(.9 * SR); t = np.arange(n) / SR; f = mtof(m)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / .32) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / .05) + .1 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .012)
    return s * np.minimum(1, t / .0015) * vel * .3
def brass(m, length, vel=1.0):
    n = int((length + .2) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for d in (-6, 0, 6):
        f = mtof(m) * 2 ** (d / 1200); s += 2 * ((f * t + rng.uniform()) % 1) - 1
    b, a = butter(2, 2200 / (SR / 2)); s = lfilter(b, a, s)
    e = np.minimum(1, t / .025) * (1 - .3 * np.minimum(1, t / .3)); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .06)
    return s * e * vel * .05
def pad(ms, length):
    n = int((length + 1.0) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        for d in (-7, 0, 7):
            f = mtof(m) * 2 ** (d / 1200); s += 2 * ((f * t + rng.uniform()) % 1) - 1
    b, a = butter(2, 1500 / (SR / 2)); s = lfilter(b, a, s)
    e = np.minimum(1, t / .5); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .35)
    return s * e * .009
VOW = {'ah': [(800, 90, 1.0), (1250, 110, .5), (2800, 170, .1), (3500, 220, .04)],
       'eh': [(550, 80, 1.0), (1800, 120, .45), (2600, 160, .12), (3400, 200, .04)],
       'oo': [(320, 70, 1.0), (800, 90, .35), (2600, 160, .06), (3300, 200, .03)]}
def choir_voice(m, length, vowel='ah', vel=1.0):
    n = int((length + .4) * SR); t = np.arange(n) / SR; f0 = mtof(m)
    f = f0 * (1 + .007 * np.sin(2 * np.pi * (4.8 + rng.uniform(0, .8)) * t + rng.uniform(0, 6)))
    ph = 2 * np.pi * np.cumsum(f) / SR; Kh = int(5000 / f0); s = np.zeros(n)
    for k in range(1, Kh + 1):
        fk = k * f0; a = sum(g / (1 + ((fk - fc) / (bw / 2)) ** 2) for fc, bw, g in VOW[vowel]) * (fk / 200) ** -.6
        s += a * np.sin(k * ph)
    s += bp_noise(n, 2000, 7000) * .015
    e = np.minimum(1, t / .12); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .15)
    return s / 3 * e * vel * .12

# ---------------------------------------------------------------- the owner's voice
# syllables of the recording: 0 Feel, 1 the, 2 vibe, 3 not, 4 the, 5 buzz
def sung(notes, transpose=0):
    y = V.sing(notes, BPM, transpose); return y / max(np.abs(y).max(), 1e-9) * .8
def third_below(m):
    deg = (m - K) % 12; return m - (4 if deg in (4, 7, 11) else 3)
if THEME == 'calm':
    MELO = [(0, 0, 1, K + 7), (1, 1, .5, K + 9), (2, 1.5, 2.5, K + 11), (3, 4, 1, K + 9), (4, 5, .5, K + 7), (5, 5.5, 2.5, K + 4)]
    CALL = [(0, 0, .5, K + 4), (1, .5, .5, K + 7), (2, 1, 2, K + 9)]
    RESP = [(3, 0, .5, K + 9), (4, .5, .5, K + 7), (5, 1, 2, K + 4)]
else:
    MELO = [(0, 0, 1, K + 7), (1, 1, .5, K + 8), (2, 1.5, 2.5, K + 10), (3, 4, 1, K + 8), (4, 5, .5, K + 7), (5, 5.5, 2.5, K + 3)]
    CALL = [(0, 0, .5, K + 3), (1, .5, .5, K + 7), (2, 1, 2, K + 8)]
    RESP = [(3, 0, .5, K + 8), (4, .5, .5, K + 7), (5, 1, 2, K + 3)]
import clean_voice  # the voice note, cleaned up for clarity (no pitch or timing changes)
SPOKEN = clean_voice.clean(V.x[int(.42 * SR):int(2.64 * SR)].copy()); SPOKEN /= np.abs(SPOKEN).max() / .8
SPOKEN[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))

GUIDE_VERSE = [(0, .5, K + 4), (.5, .5, K + 4), (1, .5, K + 7), (1.5, 1, K + 7), (3, .5, K + 4), (3.5, .5, K + 2),
               (4, .5, K + 4), (4.5, .5, K + 4), (5, .5, K + 7), (5.5, 1.5, K + 9)]
def synth_voice(m, length):
    n = int((length + .1) * SR); t = np.arange(n) / SR; f = mtof(m + 12)
    s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)
    e = np.minimum(1, t / .02); off = int(length * SR); e[off:] *= np.linspace(1, 0, n - off)
    return s * e * .18

# ---------------------------------------------------------------- render
CUTOFF = []   # (time, Hz) automation points for the band filter
DUCK = []
for bi, (sec, chord) in enumerate(bars):
    t0 = bi * BAR; root, voicing = CH[chord]
    i = 0
    while bi - i - 1 >= 0 and bars[bi - i - 1][0] == sec: i += 1
    sec = ALIAS.get(sec, sec)
    nsec = sum(1 for b in bars if b[0] == sec and True)  # not used for timing
    last = bi + 1 == NB or bars[bi + 1][0] != sec
    drop = sec.startswith('drop')
    # filter automation: intro opens slowly, builds sweep fully open, break sits low
    if sec == 'intro': CUTOFF.append((t0, 500 + 350 * i))
    elif sec == 'build': CUTOFF.append((t0, 2500 if i == 0 else 7000))
    elif sec == 'break': CUTOFF.append((t0, 1400))
    else: CUTOFF.append((t0, 20000))
    # ---- drums
    four = drop or sec in ('verse', 'intro', 'outro') or (sec == 'build')
    if four and not (sec == 'build' and i == 1):
        for s in (0, 4, 8, 12):
            add('kick', KICK, t0 + swing(s), 0, 1.0 if s in (0, 8) else .85); KICKS.append(t0 + swing(s))
    if drop or sec == 'verse' or sec == 'outro':
        for s in (4, 12): add('drums', CLAP, t0 + swing(s), .05, .6)
        for s in range(16):
            if s % 4 == 2: add('drums', hat(True), t0 + swing(s), .3, 1)
            elif s % 2: add('drums', hat(), t0 + swing(s), -.25, .8)
            add('perc', shaker(SHAKE_V[s]), t0 + swing(s) + rng.normal(0, .002), .5, 1)
        for s in SHEK: add('perc', shekere(1 if s in (0, 8) else .7), t0 + swing(s), -.55, 1)
        for s, m, sl in CONGA_PAT:
            if drop or s in (5, 13): add('perc', conga(m, sl), t0 + swing(s), -.4, 1)
        if i % 4 == 3:  # talking-drum call at the end of each 4-bar phrase
            for k, (s, a, b) in enumerate(((8, 55, 62), (10, 62, 57), (12, 57, 64), (14, 64, 55))): add('perc', talking(a, b, .3, .5), t0 + swing(s), .35, 1)
    elif sec == 'intro':
        for s in range(0, 16, 2): add('perc', shaker(SHAKE_V[s]), t0 + swing(s), .5, 1)
        if i >= 2:
            for s in (4, 12): add('drums', CLAP, t0 + swing(s), .05, .45)
    elif sec == 'break':
        for s in (2, 10): add('perc', conga(62, False), t0 + swing(s), -.4, .8)
        if i % 2 == 1: add('perc', talking(55, 62, .5, .5), t0 + swing(12), .35, 1)
    if sec == 'build':   # snare roll speeding up + riser into the drop
        if i == 0:
            for s in range(0, 16, 4): add('drums', snare_hit(.5 + s / 40), t0 + s * S16, 0, 1)
            for s in range(16): add('perc', shaker(.8), t0 + swing(s), .5, 1)
            add('fx', riser(2 * BAR), t0, 0, 1)
        else:
            for k in range(16): add('drums', snare_hit(.6 + k / 30), t0 + k * S16 / 2, 0, 1)
            for k in range(16): add('drums', snare_hit(.9 + k / 40), t0 + 2 * BEAT + k * S16 / 2, 0, 1)
    if (drop and i == 0) or (sec == 'verse' and i == 0) or (sec == 'outro' and i == 0):
        add('fx', crash(), t0, .2, 1); add('fx', boom(), t0, 0, .9 if drop else .5)
    if last and (drop or sec == 'verse') and bars[bi + 1 if bi + 1 < NB else 0][0] != 'build':
        for k, s in enumerate((12, 13, 14, 15)): add('perc', talking(64 - k * 2, 60 - k * 2, .2, .5), t0 + swing(s), -.2 + k * .15, 1)
    # ---- log drum
    if drop:
        for s, iv, ln, sl in LOG_DROP: add('log', log_drum(root + 12 + iv, ln * S16, 1.0 if s in (0, 8) else .85, sl), t0 + swing(s), 0)
    elif sec in ('verse', 'outro'):
        for s, iv, ln, sl in LOG_VERSE: add('log', log_drum(root + 12 + iv, ln * S16, .85, sl), t0 + swing(s), 0)
    elif sec in ('intro', 'break') or (sec == 'build' and i == 0):
        add('log', log_drum(root + 12, BEAT * 2, .55), t0, 0)
    # ---- keys, pad, choir
    if drop or sec == 'verse':
        for s in (0, 3, 6, 10, 12) if drop else (2, 6, 10, 14):
            for m in voicing: add('keys', piano(m + 12, S16 * 1.3, .8 if s == 0 else .65), t0 + swing(s), -.2)
    else:
        for m in voicing: add('keys', piano(m + 12, BAR * .9, .55), t0, -.15)
    add('pad', pad(voicing, BAR), t0, 0, 1.0 if sec in ('break', 'intro', 'build') else .55)
    # (no synthetic choir: it sounded robotic)
    # ---- hook riff (marimba, + brass in drops)
    if drop or sec == 'intro' or (sec == 'outro' and i < 2) or (sec == 'verse' and i % 4 == 2):
        if i % 2 == 0:
            for o, l, m in RIFF:
                add('riff', marimba(m, .9 if o % 1 == 0 else .7), t0 + o * BEAT, .25)
                if drop: add('riff', brass(m - 12, l * BEAT * .9, .8), t0 + o * BEAT, -.2)
                if sec == 'drop2': add('riff', marimba(m + 12, .35), t0 + o * BEAT + .01, -.45)
    # ---- guide render: click + guide melody, no voice
    if RECORD: continue           # no click or guide melody: sing your own melody over the beat
    if GUIDE:
        for b in range(4): add('click', bp_noise(int(.03 * SR), 2500, 9000) * np.exp(-np.arange(int(.03 * SR)) / SR / .008) * (.6 if b == 0 else .35), t0 + b * BEAT, 0)
        if drop and i % 2 == 0:
            for _, o, l, m in MELO: add('guide', synth_voice(m, l * BEAT * .95), t0 + o * BEAT, 0)
        if sec == 'verse' and i % 2 == 0:
            for o, l, m in GUIDE_VERSE: add('guide', synth_voice(m, l * BEAT * .95), t0 + o * BEAT, 0)
        continue
    # ---- the voice: the owner's own recording, natural and untreated (no pitch tuning; that sounded robotic)
    if (drop and i == 0) or (sec == 'break' and i == 1) or (sec == 'outro' and i == 0):
        add('lead', SPOKEN, t0 + (0 if drop else .5 * BEAT), 0, .95); DUCK.append((t0, t0 + BAR + .3))
    sys.stdout.write(f'\rbar {bi + 1}/{NB}'); sys.stdout.flush()
print()

# ---------------------------------------------------------------- mix
def fxchain(stem, board):
    l, r = stems[stem]; return board(np.stack([l, r]).astype(np.float32), SR)
def vox(delay, verb):
    return pb.Pedalboard([pb.HighpassFilter(90), pb.LowShelfFilter(220, -2), pb.PeakFilter(2800, 1.5, .9), pb.PeakFilter(6500, -2, 1.5),
                          pb.Compressor(-22, 3.5, 3, 100), pb.Delay(BEAT * .75, .22, delay), pb.Reverb(verb, .55, .2, .85, .9)])
mix = {
    'kick': fxchain('kick', pb.Pedalboard([pb.Compressor(-12, 3, 1, 60)])),
    'drums': fxchain('drums', pb.Pedalboard([pb.Compressor(-16, 3, 3, 80), pb.Reverb(.2, .3, .06, .9, .5)])),
    'perc': fxchain('perc', pb.Pedalboard([pb.LowpassFilter(10000), pb.Reverb(.3, .4, .1, .9, .6)])),
    'log': fxchain('log', pb.Pedalboard([pb.LowpassFilter(1600), pb.Compressor(-18, 4, 2, 80)])),
    'keys': fxchain('keys', pb.Pedalboard([pb.Reverb(.5, .5, .18, .85, .8)])),
    'riff': fxchain('riff', pb.Pedalboard([pb.Delay(BEAT * .75, .3, .18), pb.Reverb(.5, .5, .2, .85, .8)])),
    'pad': fxchain('pad', pb.Pedalboard([pb.Chorus(.3, .3, 8, .3, .5), pb.Reverb(.85, .6, .45, .7, 1.0)])),
    'choir': fxchain('choir', pb.Pedalboard([pb.HighpassFilter(200), pb.Reverb(.9, .5, .45, .6, 1.0)])),
    'fx': fxchain('fx', pb.Pedalboard([pb.Reverb(.8, .4, .3, .8, 1.0)])),
    'lead': fxchain('lead', pb.Pedalboard([pb.HighpassFilter(90), pb.Reverb(.22, .6, .1, .95, .8)])),  # already EQ'd and compressed; just a short, light room
    'harm': fxchain('harm', vox(.08, .6)),
    'adlib': fxchain('adlib', pb.Pedalboard([pb.HighpassFilter(150), pb.Delay(BEAT * .5, .4, .3), pb.Reverb(.8, .5, .35, .7, 1.0)])),
    'click': fxchain('click', pb.Pedalboard([])),
    'guide': fxchain('guide', pb.Pedalboard([pb.Reverb(.4, .5, .15, .9, .8)])),
}
GAIN = {'kick': 1.15, 'drums': .8, 'perc': .9, 'log': 1.45, 'keys': .95, 'riff': 1.25, 'pad': 1.0, 'choir': 1.1, 'fx': .9,
        'lead': 3.0, 'harm': 4.4, 'adlib': 3.0, 'click': 1.0, 'guide': 1.6}
VOICE = ('lead', 'harm', 'adlib')
# sidechain pump: everything melodic breathes with the kick
pump = np.ones(N + TAIL); kern_t = np.arange(int(BEAT * SR)) / SR; kern = .42 * np.exp(-kern_t / .085)
for tk in KICKS:
    i = int(tk * SR); n = min(len(kern), N + TAIL - i); pump[i:i + n] = np.minimum(pump[i:i + n], 1 - kern[:n])
pump = np.convolve(pump, np.ones(64) / 64, 'same')
for k in ('log', 'keys', 'pad', 'choir', 'riff'): mix[k] = mix[k] * (pump if k != 'log' else .4 + .6 * pump)
duck = np.ones(N + TAIL)
for a, b in DUCK: duck[int(a * SR):int(b * SR)] = .6   # beat about 4-5 dB down while the voice speaks
ramp = int(.08 * SR); duck = np.convolve(duck, np.ones(ramp) / ramp, 'same')
for k in ('keys', 'pad', 'riff', 'choir', 'perc', 'drums', 'log'): mix[k] = mix[k] * duck
mix['kick'] = mix['kick'] * (.35 + .65 * duck)
band = sum(mix[k] * GAIN[k] for k in mix if k not in VOICE)
# band filter automation (intro opening up, sweeps into drops, low-passed breakdown)
pts = CUTOFF + [(DUR, 20000)]; blk = 512; sweep = np.zeros_like(band); zi = None
times = np.array([p[0] for p in pts]); cuts = np.log(np.array([p[1] for p in pts], float))
for s in range(0, band.shape[1], blk):
    c = float(np.exp(np.interp(s / SR, times, cuts)))
    if c >= 19000: sweep[:, s:s + blk] = band[:, s:s + blk]; zi = None; continue
    sos = butter(2, c / (SR / 2), output='sos')
    if zi is None: zi = np.zeros((sos.shape[0], 2, 2))
    for ch in range(2):
        sweep[ch, s:s + blk], zi[:, ch] = sosfilt(sos, band[ch, s:s + blk], zi=zi[:, ch])
band = sweep
voice = sum(mix[k] * GAIN[k] for k in VOICE)
rms = lambda z: np.sqrt(np.mean(z ** 2)) + 1e-12
if not GUIDE:
    idx = np.concatenate([np.arange(int(a * SR), int(b * SR)) for a, b in DUCK])
    print('voice vs band while singing: %+.1f dB' % (20 * np.log10(rms(voice[:, idx]) / rms(band[:, idx]))))
out = band + (0 if GUIDE else voice)
if RECORD:  # a song with a start and an end: let the last reverb ring out, then a one-bar count-in in front
    loop = out[:, :N + int(2 * SR)].copy()
else:
    loop = out[:, :N].copy(); loop[:, :TAIL] += out[:, N:N + TAIL]
master = pb.Pedalboard([pb.HighpassFilter(28), pb.LowShelfFilter(100, 2), pb.PeakFilter(3500, -1, .8), pb.HighShelfFilter(10000, 1),
                        pb.Compressor(-14, 2.5, 8, 150), pb.Limiter(-1.0, 100)])
loop *= 0.15 / rms(loop)
loop = master(loop.astype(np.float32), SR); loop *= 0.89 / max(np.abs(loop).max(), 1e-6)
# section loudness (for checking the energy curve)
secs = []; t = 0
for name, cs in SECTIONS:
    a, b = int(t * SR), int((t + len(cs) * BAR) * SR); secs.append(f"{name} {20 * np.log10(rms(loop[:, a:b])):.1f}"); t += len(cs) * BAR
print('section dB:', ' | '.join(secs))
if RECORD:
    cnt = np.zeros((2, int(BAR * SR)), np.float32); ck = bp_noise(int(.03 * SR), 2500, 9000) * np.exp(-np.arange(int(.03 * SR)) / SR / .008)
    for b in range(4): j = int(b * BEAT * SR); cnt[:, j:j + len(ck)] += ck * (.5 if b == 0 else .3)
    loop = np.concatenate([cnt, loop], 1)
    t = BAR; marks = []
    for name, cs in SECTIONS: marks.append(f"{name} {int(t // 60)}:{t % 60:04.1f}"); t += len(cs) * BAR
    print('section starts:', ' | '.join(marks))
print('duration %.2fs, peak %.2f' % (loop.shape[1] / SR, np.abs(loop).max()))
import wave
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'welcome.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(loop.T, -1, 1) * 32767).astype('<i2').tobytes())
json.dump({'theme': THEME, 'samples': N, 'seconds': N / SR, 'bpm': BPM, 'bars': NB, 'guide': GUIDE},
          open(f'/tmp/claude-0/s/770161082854/scratchpad/song/meta_welcome_{THEME}{"_guide" if GUIDE else ""}.json', 'w'))
