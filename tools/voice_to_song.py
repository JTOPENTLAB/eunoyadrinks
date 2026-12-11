"""Turn the owner's spoken slogan "Feel the vibe, not the buzz" into (a) a clean spoken tag and
(b) sung phrases tuned to each song's melody, using the WORLD vocoder (pitch + timing changed,
the voice's own timbre kept)."""
import wave, numpy as np, pyworld as pw, json, sys
from scipy.signal import butter, sosfiltfilt
SR = 44100; FP = 5.0
D = '/tmp/claude-0/s/770161082854/scratchpad/myvoice'
mtof = lambda m: 440.0 * 2 ** ((m - 69) / 12)

w = wave.open(f'{D}/raw.wav'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64) / 32768
x = np.ascontiguousarray(sosfiltfilt(butter(2, 65 / (SR / 2), 'high', output='sos'), x))

def save(path, y):
    y = y / max(np.abs(y).max(), 1e-9) * .9
    with wave.open(path, 'wb') as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((y * 32767).astype('<i2').tobytes())

# 1) spoken tag: trimmed, with short fades
a, b = int(.42 * SR), int(2.64 * SR); sp_tag = x[a:b].copy()
f = int(.02 * SR); sp_tag[:f] *= np.linspace(0, 1, f); sp_tag[-int(.08 * SR):] *= np.linspace(1, 0, int(.08 * SR))
save(f'{D}/spoken.wav', sp_tag)

# 2) WORLD analysis
f0, t = pw.harvest(x, SR, f0_floor=50, f0_ceil=300, frame_period=FP)
sp = pw.cheaptrick(x, f0, t, SR); ap = pw.d4c(x, f0, t, SR)
NF = len(f0); fr = lambda s: int(round(s * 1000 / FP))
SYL = [('Feel', .44, .79), ('the', .82, 1.18), ('vibe', 1.18, 1.72), ('not', 1.74, 2.08), ('the', 2.10, 2.33), ('buzz', 2.33, 2.62)]

def interp(arr, idx):
    i0 = np.clip(np.floor(idx).astype(int), 0, NF - 1); i1 = np.clip(i0 + 1, 0, NF - 1); w1 = (idx - np.floor(idx))[:, None]
    return arr[i0] * (1 - w1) + arr[i1] * w1

def sing(notes, bpm, transpose=0, out=None):
    """notes: list of (beat_onset, beats, midi) — one per syllable in SYL order —
    or (syllable_index, beat_onset, beats, midi) to use any syllable, in any order, any number of times."""
    notes = [n if len(n) == 4 else (i, *n) for i, n in enumerate(notes)]
    beat = 60 / bpm; total = int((max(o + l for _, o, l, m in notes) * beat + 1.0) * 1000 / FP)
    F0 = np.zeros(total); SP = np.tile(sp[0] * 1e-6, (total, 1)); AP = np.ones((total, sp.shape[1]))
    prev = None
    for si, on, ln, m in notes:
        name, s0, s1 = SYL[si]
        a, b = fr(s0), fr(s1); v = np.where(f0[a:b] > 0)[0]
        if len(v) < 3: v = np.arange(int((b - a) * .3), int((b - a) * .8))
        va, vb = a + v[0], a + v[-1] + 1                       # vowel (voiced) frames
        pre, post = va - a, b - vb
        tgt = int(ln * beat * 1000 / FP * .96)
        post = min(post, int(tgt * .25)); vlen = max(tgt - post, 4)
        start = int(on * beat * 1000 / FP) - pre                # consonant lands just before the beat
        idx = np.concatenate([np.arange(a, va, dtype=float), np.linspace(va, vb - 1, vlen), np.arange(vb, vb + post, dtype=float)])
        n = len(idx); s = max(start, 0); idx = idx[s - start:]; n = len(idx)
        if s + n > total: n = total - s; idx = idx[:n]
        SP[s:s + n] = interp(sp, idx); AP[s:s + n] = interp(ap, idx)
        voiced = (interp(f0[:, None], idx)[:, 0] > 0) | ((idx >= va) & (idx < vb))
        target = mtof(m + transpose)
        k = np.arange(n); tt = k * FP / 1000
        g0 = mtof(prev + transpose) if prev is not None else target
        glide = g0 + (target - g0) * np.clip(tt / .06, 0, 1)
        vib = 1 + .012 * np.sin(2 * np.pi * 5.2 * tt) * np.clip((tt - .22) / .25, 0, 1)
        F0[s:s + n] = np.where(voiced, glide * vib, 0)
        AP[s:s + n][voiced] = np.minimum(AP[s:s + n][voiced], .35)   # a little cleaner when sung
        prev = m
    y = pw.synthesize(F0, np.ascontiguousarray(SP), np.ascontiguousarray(AP), SR, FP)
    if out: save(out, y)
    return y

if __name__ == '__main__':
    # CALM (D major, 104 BPM): over Gmaj9 | A13sus
    CALM = [(0, 1, 50), (1, .5, 52), (1.5, 2.5, 54), (4, 1, 52), (5, .5, 50), (5.5, 2.5, 45)]
    # CHILL (B minor, 98 BPM): over Gmaj9 | A13sus  and  Em9 | F#m7
    CHILL = [(0, 1, 50), (1, .5, 52), (1.5, 2.5, 54), (4, 1, 52), (5, .5, 50), (5.5, 2.5, 47)]
    HARM = lambda notes, key: [(o, l, {50: 47, 52: 49, 54: 50, 45: 42, 47: 43}[m] if key == 'calm' else {50: 47, 52: 49, 54: 50, 47: 43}[m]) for o, l, m in notes]
    sing(CALM, 104, out=f'{D}/sung_calm.wav'); sing(HARM(CALM, 'calm'), 104, out=f'{D}/harm_calm.wav')
    sing(CHILL, 98, out=f'{D}/sung_chill.wav'); sing(HARM(CHILL, 'chill'), 98, out=f'{D}/harm_chill.wav')
    print('rendered')
