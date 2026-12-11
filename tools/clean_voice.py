"""Clean up the owner's slogan recording (a 17 kb/s WhatsApp voice note) so it sounds natural and clear.

The voice note is muffled (almost nothing in the 1-5 kHz clarity range) and the low-bitrate codec adds
a metallic edge. This keeps the recording itself, with no pitch or timing changes, and only:
  - removes rumble and boominess under the voice,
  - lifts the clarity range so the words are easy to hear,
  - rebuilds some of the brightness the codec threw away (gentle harmonic exciter),
  - filters off the codec's metallic fizz at the very top,
  - evens out the level.
Usage: python3 tools/clean_voice.py in.wav out.wav"""
import sys, wave, numpy as np, pedalboard as pb
from scipy.signal import butter, sosfiltfilt

SR = 44100

def load(path):
    w = wave.open(path); assert w.getframerate() == SR and w.getnchannels() == 1
    return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64) / 32768

def save(path, y):
    with wave.open(path, 'wb') as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())

def clean(x):
    x = x.astype(np.float32)
    tone = pb.Pedalboard([
        pb.HighpassFilter(95),                 # rumble / handling noise
        pb.PeakFilter(160, -2.5, .9),          # boom
        pb.PeakFilter(380, -3.5, 1.0),         # boxy, muffled
        pb.PeakFilter(1800, 4.0, .9),          # body of the consonants
        pb.PeakFilter(3200, 7.0, .8),          # clarity
        pb.HighShelfFilter(5000, 5.0, .7),     # air
    ])
    y = tone(x[None], SR)[0].astype(np.float64)
    # exciter: harmonics generated from the 1.2-3.5 kHz band, kept only above 3.5 kHz
    band = sosfiltfilt(butter(2, [1200 / (SR / 2), 3500 / (SR / 2)], 'band', output='sos'), y)
    harm = np.tanh(6 * band / (np.abs(band).max() + 1e-9))
    harm = sosfiltfilt(butter(2, 3500 / (SR / 2), 'high', output='sos'), harm)
    y = y + harm * .06 * np.abs(y).max()
    y = sosfiltfilt(butter(4, 10500 / (SR / 2), 'low', output='sos'), y)   # codec fizz
    dyn = pb.Pedalboard([pb.Compressor(-24, 3.0, 4, 90), pb.Gain(4), pb.Limiter(-1.5, 80)])
    y = dyn(y.astype(np.float32)[None], SR)[0].astype(np.float64)
    return y / np.abs(y).max() * .89

def bands(x):
    X = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); t = X.sum()
    return {k: 100 * X[(f >= a) & (f < b)].sum() / t for k, (a, b) in
            {'<100': (0, 100), '100-300': (100, 300), '300-1k': (300, 1000), '1k-5k': (1000, 5000), '5k+': (5000, 22050)}.items()}

if __name__ == '__main__':
    x = load(sys.argv[1]); y = clean(x); save(sys.argv[2], y)
    for name, z in (('before', x), ('after', y)):
        print(name.ljust(7), '  '.join(f'{k} {v:5.1f}%' for k, v in bands(z).items()))
