"""Eunóya — "Welcome (Feel the Vibe)": original Afrobeats x Amapiano welcome song, vocal-led.
Usage: python3 tools/compose_welcome.py out.wav calm|chill [guide]

The owner's own recording of "Feel the vibe, not the buzz" is cut into syllables and re-sung
(WORLD vocoder, tools/voice_to_song.py) as chants, call-and-response, stutters and ad-libs, so
the voice carries almost every bar. Log-drum bass, amapiano shakers, piano stabs, talking drum.
With "guide", renders a sing-along guide instead: the beat, a click and a guide melody for the
lyric sheet, so new lines can be recorded in time and in key.
Built as a seamless loop: the reverb tail of the last bar is wrapped onto the start."""
import numpy as np, pedalboard as pb, sys, json, os
from scipy.signal import butter, lfilter
sys.path.insert(0, os.path.dirname(__file__))
import voice_to_song as V

THEME = sys.argv[2] if len(sys.argv) > 2 else 'calm'
GUIDE = len(sys.argv) > 3 and sys.argv[3] == 'guide'
SR = 44100; BPM = 112 if THEME == 'calm' else 108
BEAT = 60 / BPM; BAR = 4 * BEAT; S16 = BEAT / 4
rng = np.random.default_rng(11)
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------------------------------------------------------- harmony + form
if THEME == 'calm':   # "Welcome Home": D major, bright and open
    PROG = ['Gmaj7', 'F#m7', 'Em7', 'A7sus']
    HOOKP = ['Gmaj7', 'A7sus', 'F#m7', 'Bm7']
    ROOT_KEY = 50
else:                 # "Hibiscus Night": B minor, deeper and warmer
    PROG = ['Bm9', 'Gmaj7', 'Em7', 'F#m7']
    HOOKP = ['Gmaj7', 'A7sus', 'Bm9', 'Bm9']
    ROOT_KEY = 47
CH = {  # bass root, piano voicing
    'Gmaj7': (31, [54, 57, 59, 62]), 'F#m7': (30, [52, 54, 57, 61]), 'Em7': (28, [50, 54, 55, 59]),
    'A7sus': (33, [52, 55, 57, 62]), 'Bm7': (35, [50, 54, 57, 61]), 'Bm9': (35, [50, 54, 57, 61]),
    'Dmaj7': (38, [54, 57, 61, 62]),
}
SECTIONS = [('intro', PROG), ('hook', HOOKP * 2), ('verse', PROG * 2), ('hook', HOOKP * 2),
            ('break', PROG), ('hook2', HOOKP * 2), ('outro', PROG)]
bars = [(s, c) for s, cs in SECTIONS for c in cs]
NB = len(bars); DUR = NB * BAR; N = int(DUR * SR); TAIL = int(4 * SR)
STEMS = ('drums', 'log', 'keys', 'pad', 'lead', 'chant', 'adlib', 'fx', 'click', 'guide')
stems = {k: (np.zeros(N + TAIL), np.zeros(N + TAIL)) for k in STEMS}

def swing(step): return step * S16 + (0.045 * S16 if step % 2 else 0)
def add(stem, sig, t, pan=0.0, gain=1.0):
    i = int(t * SR); sig = sig * gain
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N + TAIL - i)
    if n <= 0: return
    l, r = stems[stem]; gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    l[i:i + n] += sig[:n] * gl * 1.414; r[i:i + n] += sig[:n] * gr * 1.414

# ---------------------------------------------------------------- drums
def kick():
    n = int(.38 * SR); t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t / .04); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / .16) * .9 + np.sin(ph * 2) * np.exp(-t / .015) * .12
def noise_hit(lo, hi, dur, tau, g):
    n = int(dur * SR); t = np.arange(n) / SR
    b, a = butter(2, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], 'band')
    return lfilter(b, a, rng.normal(0, 1, n)) * np.minimum(1, t / .002) * np.exp(-t / tau) * g
def clap():
    n = int(.3 * SR); t = np.arange(n) / SR
    b, a = butter(2, [900 / (SR / 2), 5200 / (SR / 2)], 'band'); nz = lfilter(b, a, rng.normal(0, 1, n))
    e = sum(np.exp(-np.maximum(t - d, 0) / .007) * (t >= d) for d in (0, .01, .021)) + np.exp(-t / .1) * .45
    return nz * e * .5
def shaker(acc): return noise_hit(6000, 15000, .08, .025, .3 if acc else .14)
def openhat(): return noise_hit(7000, 16000, .25, .09, .16)
def rim():
    n = int(.1 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1700 * t) * .5 + np.sin(2 * np.pi * 850 * t) * .4) * np.exp(-t / .025)
def talking(m0, m1, length):
    n = int(length * SR); t = np.arange(n) / SR
    f = mtof(m0) + (mtof(m1) - mtof(m0)) * np.minimum(1, t / (length * .7))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .003) * np.exp(-t / .16) * .5
KICK, CLAP, OH, RIM = kick(), clap(), openhat(), rim()

# ---------------------------------------------------------------- log drum (amapiano bass)
def log_drum(m, length, vel=1.0, slide=0):
    n = int((length + .15) * SR); t = np.arange(n) / SR; f0 = mtof(m)
    f = f0 * (1 + .9 * np.exp(-t / .012)) * 2 ** (slide * np.minimum(1, t / max(length, .05)) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + .45 * np.sin(2 * ph + .3) + .15 * np.sin(3 * ph)
    s = np.tanh(2.2 * s) / 1.2
    e = np.minimum(1, t / .002) * np.exp(-t / (.18 + .25 * min(length, 1)))
    off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .03)
    return s * e * vel * .55
LOG_PAT = [(0, 0, 2, 0), (3, 0, 1, 0), (6, 12, 2, 0), (10, 7, 1, 0), (11, 10, 2, -2), (14, 0, 2, 0)]  # step, interval, 16ths, slide

# ---------------------------------------------------------------- piano stabs + pad
def piano(m, length, vel=1.0):
    n = int((length + .8) * SR); t = np.arange(n) / SR; f = mtof(m)
    s = sum(a * np.sin(2 * np.pi * f * k * t * (1 + .0004 * k * k)) * np.exp(-t * (1.2 + .9 * k)) for k, a in ((1, 1), (2, .45), (3, .22), (4, .1), (5, .05)))
    e = np.minimum(1, t / .003); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .08)
    return s * e * vel * .14
def pad(ms, length):
    n = int((length + 1.2) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for m in ms:
        for d in (-8, 0, 8):
            f = mtof(m) * 2 ** (d / 1200); s += 2 * ((f * t + rng.uniform()) % 1) - 1
    b, a = butter(2, 1300 / (SR / 2)); s = lfilter(b, a, s)
    e = np.minimum(1, t / .7); off = int(length * SR); e[off:] *= np.exp(-np.arange(n - off) / SR / .4)
    return s * e * .01
def bell(m):
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * mtof(m) * t) + .25 * np.sin(2 * np.pi * mtof(m) * 3.5 * t) * np.exp(-t / .1)) * np.exp(-t / .45) * np.minimum(1, t / .002) * .08

# ---------------------------------------------------------------- the owner's voice
# syllables of the recording: 0 Feel, 1 the, 2 vibe, 3 not, 4 the, 5 buzz
K = ROOT_KEY
def sung(notes, transpose=0):
    y = V.sing(notes, BPM, transpose)
    return y / max(np.abs(y).max(), 1e-9) * .8
def detune(y, cents):
    if cents == 0: return y
    r = 2 ** (cents / 1200); idx = np.arange(0, len(y) - 1, r)
    return np.interp(idx, np.arange(len(y)), y)
def group(stem, y, t, gain, spread=.6):
    """the same voice stacked like a crowd chant: detuned, slightly late, spread wide."""
    for k, (c, dt, p) in enumerate(((0, 0, 0), (-14, .012, -spread), (12, .021, spread), (-6, .03, -spread / 2), (8, .017, spread / 2))):
        add(stem, detune(y, c), t + dt, p, gain * (1 if k == 0 else .55))

# Hook, 2 bars (8 beats): call "Feel the vibe" (lead), answer "not the buzz!" (crowd), twice
if THEME == 'calm':
    CALL1 = [(0, 0, .5, K + 4), (1, .5, .5, K + 4), (2, 1, 1.5, K + 7)]
    RESP1 = [(3, 2.5, .5, K + 9), (4, 3, .5, K + 7), (5, 3.5, .75, K + 4)]
    CALL2 = [(0, 4, .5, K + 4), (1, 4.5, .5, K + 4), (2, 5, 1.5, K + 9)]
    RESP2 = [(3, 6.5, .5, K + 7), (4, 7, .5, K + 4), (5, 7.5, .5, K + 2)]
    MELO = [(0, 0, 1, K + 7), (1, 1, .5, K + 9), (2, 1.5, 2.5, K + 11), (3, 4, 1, K + 9), (4, 5, .5, K + 7), (5, 5.5, 2.5, K + 4)]
else:
    CALL1 = [(0, 0, .5, K + 3), (1, .5, .5, K + 3), (2, 1, 1.5, K + 7)]
    RESP1 = [(3, 2.5, .5, K + 8), (4, 3, .5, K + 7), (5, 3.5, .75, K + 3)]
    CALL2 = [(0, 4, .5, K + 3), (1, 4.5, .5, K + 3), (2, 5, 1.5, K + 10)]
    RESP2 = [(3, 6.5, .5, K + 7), (4, 7, .5, K + 5), (5, 7.5, .5, K + 3)]
    MELO = [(0, 0, 1, K + 7), (1, 1, .5, K + 8), (2, 1.5, 2.5, K + 10), (3, 4, 1, K + 8), (4, 5, .5, K + 7), (5, 5.5, 2.5, K + 3)]
STUTTER = [(0, 0, .25, K + 7), (0, .25, .25, K + 7), (0, .5, .5, K + 7), (1, 1, .5, K + 7), (2, 1.5, 1, K + 9 if THEME == 'calm' else K + 8)]
V_CALL = sung(CALL1 + CALL2[:0]); V_CALL2 = sung([(s, o - 4, l, m) for s, o, l, m in CALL2])
V_RESP = sung([(s, o - 2.5, l, m) for s, o, l, m in RESP1]); V_RESP2 = sung([(s, o - 6.5, l, m) for s, o, l, m in RESP2])
V_MELO = sung(MELO); V_MELO_H = sung([(s, o, l, m - (4 if (m - K) % 12 in (4, 7, 11) else 3)) for s, o, l, m in MELO])
V_STUT = sung(STUTTER)
V_VIBE = sung([(2, 0, 1, K + 7)]); V_VIBE_HI = sung([(2, 0, .75, K + 12)]); V_BUZZ = sung([(5, 0, .5, K)])
V_FEEL = sung([(0, 0, 1.5, K + 7)])
SPOKEN = V.x[int(.42 * SR):int(2.64 * SR)].copy(); SPOKEN /= np.abs(SPOKEN).max() / .8
SPOKEN[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))

# guide melody for the lyric sheet (sung on "la" by a soft synth): hook line + verse line
GUIDE_HOOK = MELO
GUIDE_VERSE = [(0, 0, .5, K + 4), (0, .5, .5, K + 4), (0, 1, .5, K + 7), (0, 1.5, 1, K + 7), (0, 3, .5, K + 4), (0, 3.5, .5, K + 2),
               (0, 4, .5, K + 4), (0, 4.5, .5, K + 4), (0, 5, .5, K + 7), (0, 5.5, 1.5, K + 9)]
def synth_voice(m, length):
    n = int((length + .1) * SR); t = np.arange(n) / SR; f = mtof(m + 12)
    s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) + .1 * np.sin(6 * np.pi * f * t)
    e = np.minimum(1, t / .02); off = int(length * SR); e[off:] *= np.linspace(1, 0, n - off)
    return s * e * .18

# ---------------------------------------------------------------- render
DUCK = []
def first_bar(bi): return bi == 0 or bars[bi - 1][0] != bars[bi][0]
for bi, (sec, chord) in enumerate(bars):
    t0 = bi * BAR; root, voicing = CH[chord]
    i = 0
    while bi - i - 1 >= 0 and bars[bi - i - 1][0] == sec: i += 1
    groove = sec not in ('intro', 'break', 'outro')
    hookish = sec.startswith('hook')
    # pad under everything, louder in the open sections
    add('pad', pad(voicing, BAR), t0, 0, .9 if not groove else .45)
    # drums: amapiano/afrobeats hybrid
    if groove or (sec in ('intro', 'outro') and i >= 2):
        for s in (0, 4, 8, 12): add('drums', KICK, t0 + swing(s), 0, .85 if s in (0, 8) else .55)
        for s in (4, 12): add('drums', CLAP, t0 + swing(s), .05, .5)
        for s in (2, 6, 10, 14): add('drums', OH, t0 + swing(s), .3, .9)
        for s in (3, 7, 10, 15): add('drums', RIM, t0 + swing(s), -.35, .3)
    for s in range(16):
        if not groove and s % 2: continue
        add('drums', shaker(s % 4 == 2), t0 + swing(s) + rng.normal(0, .002), .45, .9 if groove else .6)
    if groove and i % 2 == 1:
        add('drums', talking(55, 60, .35), t0 + swing(12), .35, .55); add('drums', talking(60, 55, .3), t0 + swing(14), .35, .45)
    if bi + 1 < NB and bars[bi + 1][0] != sec:
        for k, s in enumerate((12, 13, 14, 15)): add('drums', talking(62 - k * 2, 58 - k * 2, .2), t0 + swing(s), -.2 + k * .15, .5)
    # log drum
    if groove:
        for s, iv, ln, sl in LOG_PAT: add('log', log_drum(root + 12 + iv, ln * S16, .95 if s == 0 else .8, sl), t0 + swing(s), 0)
    elif sec in ('intro', 'outro', 'break'):
        add('log', log_drum(root + 12, BEAT * 1.5, .5), t0, 0)
    # piano stabs (offbeat) in grooves, held chords when open
    if groove:
        for s in (2, 5, 8, 10, 13):
            for m in voicing: add('keys', piano(m + 12, S16 * 1.2, .75), t0 + swing(s), -.2)
    else:
        for m in voicing: add('keys', piano(m + 12, BAR * .9, .6), t0, -.15)
    if hookish or sec == 'intro':
        add('fx', bell(rng.choice([74, 76, 78, 81, 83]) if THEME == 'calm' else rng.choice([71, 73, 74, 78, 81])), t0 + swing(7), rng.uniform(-.7, .7))
    # click + guide melody (guide render only)
    if GUIDE:
        for b in range(4): add('click', noise_hit(2500, 9000, .03, .008, .6 if b == 0 else .35), t0 + b * BEAT, 0)
        if hookish and i % 2 == 0:
            for _, o, l, m in GUIDE_HOOK: add('guide', synth_voice(m, l * BEAT * .95), t0 + o * BEAT, 0)
        if sec == 'verse' and i % 2 == 0:
            for _, o, l, m in GUIDE_VERSE: add('guide', synth_voice(m, l * BEAT * .95), t0 + o * BEAT, 0)
        continue
    # ---- the voice ----
    if sec == 'intro':
        if i == 0: add('adlib', V_VIBE_HI, t0 + 3 * BEAT, .4, .5)
        if i == 1: add('adlib', V_FEEL, t0 + 2 * BEAT, -.3, .55)
        if i == 2: add('lead', V_STUT, t0, 0, .9); add('adlib', V_VIBE, t0 + 3.5 * BEAT, .5, .4)
        if i == 3: add('lead', V_CALL, t0, 0, .9); group('chant', V_RESP, t0 + 2.5 * BEAT, .7)
    if hookish:
        if i % 4 in (0, 2):            # call and response, twice per 2 bars
            add('lead', V_CALL, t0, 0, 1.0); group('chant', V_RESP, t0 + 2.5 * BEAT, .8)
            add('lead', V_CALL2, t0 + 4 * BEAT, 0, 1.0); group('chant', V_RESP2, t0 + 6.5 * BEAT, .8)
            DUCK.append((t0, t0 + 2 * BAR))
        if sec == 'hook2' and i % 4 == 2:  # last hook: the melodic slogan on top, with harmony
            add('adlib', V_MELO, t0, .25, .55); add('adlib', V_MELO_H, t0 + .01, -.35, .4)
    if sec == 'verse':
        if i % 2 == 0: add('lead', V_MELO, t0, 0, 1.0); add('lead', V_MELO_H, t0 + .01, -.3, .45); DUCK.append((t0, t0 + 2 * BAR))
        else: add('adlib', V_STUT, t0 + 1 * BEAT, -.35, .55); add('adlib', V_VIBE_HI, t0 + 3.5 * BEAT, .45, .45)
    if sec == 'break':
        if i == 0: add('lead', SPOKEN, t0 + .5 * BEAT, 0, .9); DUCK.append((t0, t0 + BAR + .5))
        if i == 1: add('adlib', V_VIBE, t0, -.4, .5); add('adlib', V_VIBE, t0 + 2 * BEAT, .4, .45)
        if i == 2: add('lead', V_STUT, t0, 0, .9)
        if i == 3: add('lead', V_CALL, t0, 0, 1.0); group('chant', V_RESP, t0 + 2.5 * BEAT, .8)
    if sec == 'outro':
        if i == 0: add('lead', V_MELO, t0, 0, .85); add('lead', V_MELO_H, t0 + .01, -.3, .4)
        if i == 2: add('adlib', V_BUZZ, t0 + 3 * BEAT, .3, .35)
        if i == 3: add('adlib', V_VIBE_HI, t0 + 1 * BEAT, -.3, .35)
    if groove and sec != 'verse' and i % 2 == 1:   # ad-lib throws between lines
        add('adlib', V_VIBE_HI if i % 4 == 1 else V_BUZZ, t0 + 3.5 * BEAT, .5 if i % 4 == 1 else -.5, .35)
    sys.stdout.write(f'\rbar {bi + 1}/{NB}'); sys.stdout.flush()
print()

# ---------------------------------------------------------------- mix
def fxchain(stem, board):
    l, r = stems[stem]; return board(np.stack([l, r]).astype(np.float32), SR)
VOXCHAIN = lambda delay, verb: pb.Pedalboard([pb.HighpassFilter(80), pb.LowShelfFilter(220, -2.5), pb.PeakFilter(3200, 4, .8),
                                             pb.HighShelfFilter(9000, 2), pb.Compressor(-22, 4, 3, 100), pb.Delay(BEAT * .75, .25, delay), pb.Reverb(verb, .5, .22, .85, .9)])
mix = {
    'drums': fxchain('drums', pb.Pedalboard([pb.Compressor(-16, 3, 4, 80), pb.Reverb(.2, .3, .06, .9, .5)])),
    'log': fxchain('log', pb.Pedalboard([pb.LowpassFilter(1400), pb.Compressor(-18, 4, 4, 100)])),
    'keys': fxchain('keys', pb.Pedalboard([pb.Reverb(.55, .5, .2, .85, .8)])),
    'pad': fxchain('pad', pb.Pedalboard([pb.Chorus(.3, .3, 8, .3, .5), pb.Reverb(.85, .6, .45, .7, 1.0)])),
    'lead': fxchain('lead', VOXCHAIN(.1, .5)),
    'chant': fxchain('chant', VOXCHAIN(.08, .65)),
    'adlib': fxchain('adlib', pb.Pedalboard([pb.HighpassFilter(150), pb.Compressor(-22, 4, 3, 100), pb.Delay(BEAT * .5, .4, .3), pb.Reverb(.8, .5, .35, .7, 1.0)])),
    'fx': fxchain('fx', pb.Pedalboard([pb.Reverb(.9, .4, .5, .6, 1.0)])),
    'click': fxchain('click', pb.Pedalboard([])),
    'guide': fxchain('guide', pb.Pedalboard([pb.Reverb(.4, .5, .15, .9, .8)])),
}
GAIN = {'drums': .7, 'log': 1.35, 'keys': 1.0, 'pad': 1.2, 'lead': 3.6, 'chant': 2.1, 'adlib': 2.2, 'fx': 1.0, 'click': 1.0, 'guide': 1.6}
VOICE = ('lead', 'chant', 'adlib')
duck = np.ones(N + TAIL)
for a, b in DUCK: duck[int(a * SR):int(b * SR)] = .74
ramp = int(.08 * SR); duck = np.convolve(duck, np.ones(ramp) / ramp, 'same')
for k in ('drums', 'keys', 'pad', 'fx'): mix[k] = mix[k] * duck
band = sum(mix[k] * GAIN[k] for k in mix if k not in VOICE)
voice = sum(mix[k] * GAIN[k] for k in VOICE)
if not GUIDE:
    rms = lambda z: np.sqrt(np.mean(z ** 2)) + 1e-12
    print('voice vs band, whole song: %+.1f dB' % (20 * np.log10(rms(voice) / rms(band))))
    act = np.convolve(np.abs(voice).mean(0), np.ones(int(.5 * SR)) / int(.5 * SR), 'same')
    print('voice present (>-30 dB re peak) in %.0f%% of the song' % (100 * np.mean(act[:N] > act.max() * .03)))
out = band + (0 if GUIDE else voice)
loop = out[:, :N].copy(); loop[:, :TAIL] += out[:, N:N + TAIL]
master = pb.Pedalboard([pb.HighpassFilter(30), pb.LowShelfFilter(110, 1.5), pb.HighShelfFilter(9500, 1.5), pb.Compressor(-14, 2.5, 10, 200), pb.Limiter(-1.0, 120)])
loop *= 0.12 / np.sqrt(np.mean(loop ** 2))
loop = master(loop.astype(np.float32), SR); loop *= 0.89 / max(np.abs(loop).max(), 1e-6)
print('duration %.2fs, peak %.2f' % (N / SR, np.abs(loop).max()))
import wave
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'welcome.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(loop.T, -1, 1) * 32767).astype('<i2').tobytes())
json.dump({'theme': THEME, 'samples': N, 'seconds': N / SR, 'bpm': BPM, 'bars': NB, 'guide': GUIDE}, open(f'/tmp/claude-0/s/770161082854/scratchpad/song/meta_welcome_{THEME}.json', 'w'))
