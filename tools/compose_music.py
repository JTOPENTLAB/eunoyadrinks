"""Eunóya — "Golden Hour": original Afro-soul theme, rendered offline (numpy + pedalboard).
104 BPM, D major. Afrobeats groove, highlife guitar, Rhodes, warm bass, wordless vocal hook.
Built as a seamless loop: the reverb tail of the last bar is wrapped onto the start."""
import numpy as np, pedalboard as pb, sys, json
THEME = sys.argv[2] if len(sys.argv) > 2 else 'calm'
SR = 44100; BPM = 104 if THEME == 'calm' else 98; BEAT = 60 / BPM; BAR = 4 * BEAT; S16 = BEAT / 4
rng = np.random.default_rng(7)
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- arrangement
INTRO = ['Dmaj9', 'Bm9', 'Gmaj9', 'A13sus']
VERSE = ['Dmaj9', 'Bm9', 'Gmaj9', 'A13sus'] * 2
CHORUS = ['Gmaj9', 'A13sus', 'F#m7', 'Bm9', 'Gmaj9', 'A13sus', 'Dmaj9', 'Dmaj9']
BRIDGE = ['Em9', 'F#m7', 'Gmaj9', 'A13sus']
SECTIONS = [('intro', INTRO), ('verse', VERSE), ('chorus', CHORUS), ('verse2', VERSE), ('chorus', CHORUS),
            ('bridge', BRIDGE), ('chorus3', CHORUS), ('outro', INTRO)]
CH = {  # voicings (MIDI) — root for bass, then keys voicing
    'Dmaj9': (38, [54, 57, 61, 64, 69]), 'Bm9': (35, [50, 54, 57, 61, 66]), 'Gmaj9': (31, [50, 54, 57, 59, 62]),
    'A13sus': (33, [50, 55, 59, 62, 66]), 'F#m7': (42, [49, 52, 57, 61, 64]), 'Em9': (40, [50, 54, 55, 59, 62]),
}
bars = []
for name, chords in SECTIONS:
    for c in chords: bars.append((name, c))
NB = len(bars); DUR = NB * BAR; N = int(DUR * SR); TAIL = int(4 * SR)
L = np.zeros(N + TAIL); R = np.zeros(N + TAIL)
stems = {k: (np.zeros(N + TAIL), np.zeros(N + TAIL)) for k in ('drums', 'bass', 'keys', 'gtr', 'pad', 'vox', 'fx', 'lead', 'leadc')}

def swing(step):  # 16th swing
    return step * S16 + (0.055 * S16 * 4 * 0.25 if step % 2 else 0)

def add(stem, sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); sig = sig * gain
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N + TAIL - i)
    if n <= 0: return
    l, r = stems[stem]; gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    l[i:i + n] += sig[:n] * gl * 1.414; r[i:i + n] += sig[:n] * gr * 1.414

def env(n, a, d_tau, rel=0.01):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d_tau)
    r = int(rel * SR)
    if r and n > r: e[-r:] *= np.linspace(1, 0, r)
    return e

# ---------------------------------------------------------------- drums
def kick():
    n = int(.42 * SR); t = np.arange(n) / SR
    f = 46 + 105 * np.exp(-t / .045); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / .2) * .9 + np.sin(ph * 2) * np.exp(-t / .02) * .15
def rim():
    n = int(.12 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1650 * t) * .5 + np.sin(2 * np.pi * 820 * t) * .4 + rng.normal(0, .3, n) * np.exp(-t / .004)
    return s * np.exp(-t / .028)
def clap():
    n = int(.35 * SR); t = np.arange(n) / SR; nz = rng.normal(0, 1, n)
    from scipy.signal import butter, lfilter
    b, a = butter(2, [900 / (SR / 2), 5000 / (SR / 2)], 'band'); nz = lfilter(b, a, nz)
    e = sum(np.exp(-np.maximum(t - d, 0) / .008) * (t >= d) for d in (0, .011, .022)) + np.exp(-t / .12) * .5
    return nz * e * .5
def shaker(acc):
    n = int(.09 * SR); t = np.arange(n) / SR
    from scipy.signal import butter, lfilter
    b, a = butter(2, 6500 / (SR / 2), 'high'); s = lfilter(b, a, rng.normal(0, 1, n))
    return s * np.minimum(1, t / .012) * np.exp(-t / .03) * (0.32 if acc else 0.16)
def conga(m, slap=False):
    n = int(.4 * SR); t = np.arange(n) / SR; f = mtof(m) * (1 + .25 * np.exp(-t / .02))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (.09 if slap else .16))
    s += rng.normal(0, .25, n) * np.exp(-t / .006)
    return s * .55
def talking(m0, m1, length):  # talking-drum pitch bend
    n = int(length * SR); t = np.arange(n) / SR; f = mtof(m0) + (mtof(m1) - mtof(m0)) * np.minimum(1, t / (length * .7))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .003, .18) * .5

KICK, RIM, CLAP = kick(), rim(), clap()
K_PAT = [0, 7, 8, 11]; RIM_PAT = [3, 6, 10, 14]; CLAP_PAT = [4, 12]
CONGA_PAT = [(2, 62, False), (5, 57, True), (9, 62, False), (13, 64, True), (15, 57, False)]

# ---------------------------------------------------------------- bass
from scipy.signal import butter, lfilter
def bass_note(m, length, vel=1.0):
    n = int(length * SR); t = np.arange(n) / SR; f = mtof(m)
    s = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)
    s = np.tanh(1.6 * s) / 1.1
    return s * env(n, .006, .9, .04) * vel * .62
B_PAT = [(0, 0, 3), (3, 0, 1), (6, 0, 2), (10, 7, 2), (12, 12, 1), (14, 10, 2)]  # step, interval, len(16ths)

# ---------------------------------------------------------------- Rhodes (FM)
def rhodes(m, length, vel=1.0):
    n = int((length + 1.2) * SR); t = np.arange(n) / SR; f = mtof(m)
    idx = 1.6 * np.exp(-t / .5) * vel + .3
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    s += .22 * np.sin(2 * np.pi * f * 14.0 * t) * np.exp(-t / .03) * vel  # tine
    e = np.exp(-t / 1.6) * np.minimum(1, t / .004)
    off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .12)
    trem = 1 + .12 * np.sin(2 * np.pi * 4.6 * t)
    return s * e * trem * vel * .16

# ---------------------------------------------------------------- highlife guitar (Karplus-Strong)
def pluck(m, length, bright=.5, vel=1.0):
    f = mtof(m); per = int(SR / f); n = int(length * SR) + int(.25 * SR)
    buf = rng.uniform(-1, 1, per); buf = lfilter([bright, 1 - bright], [1], buf)
    out = np.zeros(n); dec = .996
    for i in range(n):
        j = i % per; out[i] = buf[j]
        buf[j] = dec * .5 * (buf[j] + buf[(j + 1) % per])
    e = np.ones(n); off = int(length * SR); e[off:] = np.exp(-np.arange(n - off) / SR / .03)
    b, a = butter(1, 280 / (SR / 2), 'high')
    return lfilter(b, a, out * e) * vel * .3
GTR_PAT = [(0, 4), (2, 3), (3, 2), (5, 4), (6, 3), (8, 4), (10, 2), (11, 3), (13, 4), (14, 2)]  # step, voice index

# ---------------------------------------------------------------- pad (warm strings)
def pad(ms, length):
    n = int((length + 1.5) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        for d in (-7, 0, 7):
            f = mtof(m) * 2 ** (d / 1200); ph = rng.uniform(0, 1)
            saw = 2 * ((f * t + ph) % 1) - 1; s += saw
    b, a = butter(2, 1500 / (SR / 2)); s = lfilter(b, a, s)
    e = np.minimum(1, t / .9); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .5)
    return s * e * .012

# ---------------------------------------------------------------- wordless vocal (additive + formants)
VOW = {'oo': [(320, 70, 1.0), (800, 90, .35), (2600, 160, .08), (3300, 200, .04)],
       'ah': [(800, 90, 1.0), (1250, 110, .55), (2800, 170, .12), (3500, 220, .05)],
       'oh': [(560, 80, 1.0), (920, 100, .45), (2750, 170, .09), (3400, 200, .04)],
       'mm': [(280, 60, 1.0), (1100, 300, .05), (2600, 300, .02), (3300, 300, .01)]}
def formant_amp(freqs, vowel):
    a = np.zeros_like(freqs)
    for fc, bw, g in VOW[vowel]: a += g / (1 + ((freqs - fc) / (bw / 2)) ** 2)
    return a * (freqs / 200.0) ** -0.6
def sing(m, length, vowel='ah', vel=1.0, glide_from=None, breath=.04):
    n = int((length + .35) * SR); t = np.arange(n) / SR; f0 = mtof(m)
    f = np.full(n, f0)
    if glide_from is not None:
        g = int(.07 * SR); f[:g] = mtof(glide_from) + (f0 - mtof(glide_from)) * (1 - np.cos(np.linspace(0, np.pi, g))) / 2
    vib = 1 + .006 * np.sin(2 * np.pi * 5.3 * t) * np.clip((t - .25) / .3, 0, 1)
    jit = 1 + np.cumsum(rng.normal(0, 1, n)) / SR * .02
    f = f * vib * jit; ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.zeros(n); K = int(5200 / f0)
    amps = formant_amp(np.arange(1, K + 1) * f0, vowel)
    for k in range(1, K + 1): s += amps[k - 1] * np.sin(k * ph)
    s /= max(amps.max(), 1e-6) * 2.2
    b, a = butter(2, [1800 / (SR / 2), 7000 / (SR / 2)], 'band'); br = lfilter(b, a, rng.normal(0, 1, n))
    s += br * breath
    e = np.minimum(1, t / .06) * (1 - .15 * np.minimum(1, t / max(length, .1)))
    off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .09)
    return s * e * vel * .22

# hook: (beat offset within 2-bar phrase, length beats, midi)
HOOK_A = [(0, 1.5, 66), (1.5, .5, 69), (2, 1, 71), (3, 1, 69), (4, 1.5, 66), (5.5, .5, 64), (6, 2, 62)]
HOOK_B = [(0, 1.5, 66), (1.5, .5, 69), (2, 1, 71), (3, .75, 74), (3.75, 1.25, 73), (5, 1, 71), (6, 2, 69)]
HOOK_C = [(0, 1, 71), (1, .5, 69), (1.5, 1.5, 66), (3, 1, 64), (4, 1.5, 66), (5.5, .5, 64), (6, 2, 62)]
VERSE_HUM = [(0, 3, 62), (3, 1, 64), (4, 3, 66), (7, 1, 64)]
SCALE = [62, 64, 66, 67, 69, 71, 73]
def third_below(m):
    cands = [s + 12 * o for s in SCALE for o in (-1, 0, 1)]
    return max(c for c in cands if c <= m - 3)

if THEME == 'chill':  # "Hibiscus Night": B minor, deeper and warmer, more talking drum
    INTRO = ['Bm9', 'Gmaj9', 'Em9', 'F#m7']
    VERSE = ['Bm9', 'Gmaj9', 'Em9', 'F#m7'] * 2
    CHORUS = ['Gmaj9', 'A13sus', 'Bm9', 'Bm9', 'Em9', 'F#m7', 'Bm9', 'Bm9']
    BRIDGE = ['Gmaj9', 'A13sus', 'Em9', 'F#m7']
    SECTIONS = [('intro', INTRO), ('verse', VERSE), ('chorus', CHORUS), ('verse2', VERSE), ('chorus', CHORUS),
                ('bridge', BRIDGE), ('chorus3', CHORUS), ('outro', INTRO)]
    K_PAT = [0, 6, 8, 11, 14]; RIM_PAT = [0, 3, 6, 10, 12]
    CONGA_PAT = [(2, 59, False), (4, 54, True), (7, 59, False), (9, 61, False), (13, 54, True), (15, 59, False)]
    B_PAT = [(0, 0, 4), (6, 0, 2), (8, 7, 2), (11, 10, 2), (14, 12, 2)]
    HOOK_A = [(0, 1, 71), (1, .5, 74), (1.5, 1.5, 73), (3, 1, 71), (4, 1.5, 69), (5.5, .5, 66), (6, 2, 71)]
    HOOK_B = [(0, 1, 71), (1, .5, 74), (1.5, 1, 76), (2.5, 1.5, 74), (4, 1, 73), (5, 1, 71), (6, 2, 69)]
    HOOK_C = [(0, 1.5, 69), (1.5, .5, 71), (2, 1, 73), (3, 1, 71), (4, 1.5, 66), (5.5, .5, 69), (6, 2, 71)]
    VERSE_HUM = [(0, 3, 66), (3, 1, 69), (4, 3, 71), (7, 1, 69)]
    bars = [(name, c) for name, chords in SECTIONS for c in chords]
    NB = len(bars); DUR = NB * BAR; N = int(DUR * SR)
    L = np.zeros(N + TAIL); R = np.zeros(N + TAIL)
    stems = {k: (np.zeros(N + TAIL), np.zeros(N + TAIL)) for k in stems}

# ---------------------------------------------------------------- owner's voice: "Feel the vibe, not the buzz"
import wave as _w
def _load(name):
    f = _w.open(f'/tmp/claude-0/s/770161082854/scratchpad/myvoice/{name}.wav')
    return np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float64) / 32768
DUCK = []
SPOKEN = _load('spoken'); SUNG = _load(f'sung_{THEME}'); HARM = _load(f'harm_{THEME}')

# ---------------------------------------------------------------- render
def sec_level(sec):
    return {'intro': .0, 'verse': 1, 'chorus': 1, 'verse2': 1, 'bridge': .4, 'chorus3': 1, 'outro': .0}[sec]

for bi, (sec, chord) in enumerate(bars):
    t0 = bi * BAR; root, voicing = CH[chord]
    first = bi == 0 or bars[bi - 1][0] != sec
    in_sec = sum(1 for j in range(bi) if bars[j][0] == sec and all(bars[k][0] == sec for k in range(j, bi)))
    full = sec_level(sec)
    # pad everywhere (lighter in grooves)
    add('pad', pad(voicing[:4], BAR), t0, 0, 1.0 if sec in ('intro', 'outro', 'bridge') else .55)
    # drums
    if full:
        for s in K_PAT: add('drums', KICK, t0 + swing(s), 0, .95 if s in (0, 8) else .6)
        for s in CLAP_PAT: add('drums', CLAP, t0 + swing(s), .05, .55 if sec != 'bridge' else .0)
        for s in RIM_PAT: add('drums', RIM, t0 + swing(s), -.25, .35)
        for s, m, sl in CONGA_PAT:
            if sec != 'bridge' or s in (5, 13): add('drums', conga(m, sl), t0 + swing(s), -.45, .45)
        if (sec == 'verse2' and in_sec % 2 == 1) or (THEME == 'chill' and sec in ('verse', 'verse2', 'chorus3') and in_sec % 2 == 1):
            add('drums', talking(54, 59, .4), t0 + swing(12), .35, .5); add('drums', talking(59, 55, .35), t0 + swing(14), .35, .4)
        if bi + 1 < NB and bars[bi + 1][0] != sec:  # fill into next section
            for k, s in enumerate((12, 13, 14, 15)): add('drums', conga(64 - k * 2, k % 2 == 1), t0 + swing(s), -.3 + k * .2, .5)
    for s in range(16):
        if sec in ('intro', 'outro') and s % 2: continue
        add('drums', shaker(s % 4 == 2), t0 + swing(s) + rng.normal(0, .002), .45, .5 if full else .4)
    # bass
    if full:
        for s, iv, ln in B_PAT:
            if sec == 'bridge' and s not in (0, 6): continue
            add('bass', bass_note(root + iv, ln * S16 * .95, .9 if s else 1.0), t0 + swing(s), 0)
    elif sec in ('intro', 'outro'):
        add('bass', bass_note(root, BAR * .9, .45), t0, 0)
    # keys: offbeat comps in grooves, held chords in intro/outro/bridge
    if full and sec != 'bridge':
        for s, ln in ((2, 2), (6, 1), (10, 2), (14, 1)):
            for m in voicing: add('keys', rhodes(m, ln * S16 * .9, .75 + .1 * (s == 2)), t0 + swing(s), -.3)
    else:
        for m in voicing: add('keys', rhodes(m, BAR * .95, .7), t0 + .01, -.2)
    # highlife guitar in grooves
    if full and sec != 'bridge':
        gv = sorted(set([v + 12 for v in voicing[1:]] + [voicing[0] + 12]))
        for s, vi in GTR_PAT:
            m = gv[vi % len(gv)]
            add('gtr', pluck(m, S16 * 1.4, .55, .8 if s % 4 == 0 else .6), t0 + swing(s), .5)
    # vocals
    if bi == 0: add('lead', SPOKEN, BEAT * .5, 0, .9)                      # the slogan, spoken, opens the song
    if sec == 'intro' and in_sec == 2: add('lead', SUNG, t0, 0, .55); add('lead', HARM, t0 + .01, -.35, .25)
    if sec == 'outro' and in_sec == 0: add('lead', SUNG, t0, 0, .4); add('lead', HARM, t0 + .01, .35, .2)
    if sec in ('chorus', 'chorus3') and in_sec % 4 == 0:                   # chorus hook: the slogan, sung
        add('leadc', SUNG, t0, 0, 1.0); add('leadc', SUNG, t0 + .018, .25, .35); add('leadc', HARM, t0 + .009, -.4, .5)
        if sec == 'chorus3': add('leadc', HARM, t0 + .02, .45, .3)
        DUCK.append((t0, t0 + 2 * BAR + .4))
    if sec in ('chorus', 'chorus3') and in_sec % 4 == 2:
        phrase = [HOOK_A, HOOK_B, HOOK_A, HOOK_C][(in_sec // 2) % 4]
        prev = None
        for b, ln, m in phrase:
            vw = ('ah' if ln >= 1 else 'oh') if THEME == 'calm' else ('oh' if ln >= 1 else 'oo')
            add('vox', sing(m, ln * BEAT * .96, vw, .7, prev), t0 + b * BEAT, 0)
            add('vox', sing(m, ln * BEAT * .96, vw, .45, prev), t0 + b * BEAT + .012, .15)  # double
            h = third_below(m); add('vox', sing(h, ln * BEAT * .96, vw, .42), t0 + b * BEAT + .008, -.4)
            if sec == 'chorus3': add('vox', sing(m - 12, ln * BEAT * .96, 'oh', .35), t0 + b * BEAT, .4)
            prev = m
    if sec in ('verse', 'verse2') and in_sec % 4 == 2:
        prev = None
        for b, ln, m in VERSE_HUM:
            add('vox', sing(m, ln * BEAT * .95, 'mm', .55, prev, .02), t0 + b * BEAT, -.1)
            add('vox', sing(third_below(m), ln * BEAT * .95, 'mm', .3), t0 + b * BEAT, .3); prev = m
    if sec == 'bridge':
        for m in (voicing[2] + 12, voicing[3] + 12):
            add('vox', sing(m, BAR * .9, 'oo', .32, None, .02), t0 + .05, -.5 if m % 2 else .5)
    if sec in ('intro', 'outro') and in_sec in (1, 3):
        add('vox', sing(69 if THEME == 'calm' else 66, BAR * .9, 'oo', .28, None, .02), t0 + BEAT * .5, .2)
    # sparkles (yuzu brightness) in choruses and intro
    if sec in ('chorus', 'chorus3', 'intro', 'outro'):
        for s in ((3, 11) if sec.startswith('chorus') else (7,)):
            m = rng.choice([81, 83, 85, 86, 88, 90]); n = int(1.6 * SR); tt = np.arange(n) / SR
            c = (np.sin(2 * np.pi * mtof(m) * tt) + .2 * np.sin(2 * np.pi * mtof(m) * 3.01 * tt)) * np.exp(-tt / .5) * np.minimum(1, tt / .003)
            add('fx', c * .07, t0 + swing(s), rng.uniform(-.7, .7))
    sys.stdout.write(f'\rbar {bi + 1}/{NB}'); sys.stdout.flush()
print()

# ---------------------------------------------------------------- mix
def fxchain(stem, board):
    l, r = stems[stem]; x = np.stack([l, r]).astype(np.float32)
    return board(x, SR)
mix = {
    'drums': fxchain('drums', pb.Pedalboard([pb.Compressor(-16, 3, 4, 80), pb.Reverb(.25, .3, .08, .9, .6)])),
    'bass': fxchain('bass', pb.Pedalboard([pb.LowpassFilter(900), pb.Compressor(-18, 4, 6, 120)])),
    'keys': fxchain('keys', pb.Pedalboard([pb.Chorus(.6, .2, 7, .2, .3), pb.Reverb(.6, .5, .2, .85, .8)])),
    'gtr': fxchain('gtr', pb.Pedalboard([pb.HighpassFilter(250), pb.Delay(BEAT * .75, .25, .18), pb.Reverb(.4, .5, .15, .9, .6)])),
    'pad': fxchain('pad', pb.Pedalboard([pb.Chorus(.3, .3, 8, .3, .5), pb.Reverb(.85, .6, .45, .7, 1.0)])),
    'vox': fxchain('vox', pb.Pedalboard([pb.HighpassFilter(160), pb.Compressor(-20, 3, 5, 150), pb.Delay(BEAT * .5, .3, .15), pb.Reverb(.75, .5, .32, .8, .9)])),
    'lead': fxchain('lead', pb.Pedalboard([pb.HighpassFilter(75), pb.LowShelfFilter(200, -2), pb.PeakFilter(3000, 3, .8), pb.Compressor(-22, 3.5, 4, 120), pb.Delay(BEAT * .75, .22, .12), pb.Reverb(.6, .5, .22, .85, .9)])),
    'leadc': fxchain('leadc', pb.Pedalboard([pb.HighpassFilter(75), pb.LowShelfFilter(200, -2), pb.PeakFilter(3000, 3.5, .8), pb.Compressor(-22, 3.5, 4, 120), pb.Delay(BEAT * .75, .2, .1), pb.Reverb(.6, .5, .2, .85, .9)])),
    'fx': fxchain('fx', pb.Pedalboard([pb.Reverb(.9, .4, .5, .6, 1.0)])),
}
GAIN = {'drums': .62, 'bass': 1.25, 'keys': .95, 'gtr': 2.6, 'pad': 1.3, 'vox': 1.4, 'fx': 1.1, 'lead': 3.2, 'leadc': 6.4}
duck = np.ones(N + TAIL); ramp = int(.08 * SR)
for a, b in DUCK:
    i, j = int(a * SR), int(b * SR); duck[i:j] = np.minimum(duck[i:j], .71)
duck = np.convolve(duck, np.ones(ramp) / ramp, 'same')
for k in ('drums', 'keys', 'gtr', 'pad', 'vox', 'fx'): mix[k] = mix[k] * duck
band = sum(mix[k] * GAIN[k] for k in mix if k not in ('lead', 'leadc'))
for a, b in DUCK[:1]:
    i, j = int(a * SR), int(b * SR)
    print('chorus vocal vs band: %+.1f dB' % (20 * np.log10(np.sqrt(np.mean((mix['leadc'][:, i:j] * GAIN['leadc']) ** 2)) / np.sqrt(np.mean(band[:, i:j] ** 2)))))
out = sum(mix[k] * GAIN[k] for k in mix)
for k in mix: print(k, round(20 * np.log10(np.sqrt(np.mean((mix[k] * GAIN[k]) ** 2)) + 1e-9), 1), 'dB')
# wrap the tail onto the start for a seamless loop
loop = out[:, :N].copy(); loop[:, :TAIL] += out[:, N:N + TAIL]
master = pb.Pedalboard([pb.HighpassFilter(30), pb.LowShelfFilter(120, 1.5), pb.HighShelfFilter(9000, 1.5), pb.Compressor(-14, 2.5, 10, 200), pb.Limiter(-1.0, 120)])
rms = np.sqrt(np.mean(loop ** 2)); loop *= 0.12 / rms
loop = master(loop.astype(np.float32), SR)
loop *= 0.89 / max(np.abs(loop).max(), 1e-6)
print('duration', N / SR, 'peak', float(np.abs(loop).max()), 'rms', float(np.sqrt(np.mean(loop ** 2))))
import wave
pcm = (np.clip(loop.T, -1, 1) * 32767).astype('<i2')
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'golden_hour.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
json.dump({'theme': THEME, 'samples': N, 'seconds': N / SR, 'bpm': BPM, 'bars': NB}, open(f'meta_{THEME}.json', 'w'))
