"""A slow bansuri melody in raga Mohanam, made from scratch: python tools/flute.py"""
import subprocess
import numpy as np
from pathlib import Path
HZ = 24000; rng = np.random.default_rng(11); SA = 233.08  # one octave above the drone behind Krishna's voice
N = {"p": 0.75, "d": 5 / 6, "S": 1, "R": 9 / 8, "G": 5 / 4, "P": 1.5, "D": 5 / 3, "s": 2, "r": 2.25}
# note and seconds; "-" is a breath
TUNE = """G3.2 R.7 S2.6 -1.4 S.8 R.8 G1.6 P3.4 -1.5 G.7 P.8 D2.8 P2.6 -1.6 P.6 D.7 s4.2 D1.0 P2.4 -1.6
D1.4 P.7 G2.8 R.8 G.6 R.6 S3.2 -1.8 d1.2 S.9 R2.6 G.7 R.7 S1.0 d1.0 p3.0 -1.8 p.8 d.8 S1.6 G.7 R1.0 S4.4 -2.6""".split()
f, loud = [], []; prev = N["G"]
for w in TUNE:
    n = int(float(w[1:]) * HZ)
    if w[0] == "-": f += [prev] * n; loud += [0.0] * n; continue
    prev = N[w[0]]; f += [prev] * n; loud += list(0.8 + 0.2 * np.sin(np.pi * np.arange(n) / n))
n = len(f); t = np.arange(n) / HZ
def smooth(x, sec):
    k = np.exp(-np.fft.fftfreq(n, 1 / n) ** 2 * (np.pi * sec * HZ / n) ** 2 * 0.5); return np.fft.irfft(np.fft.rfft(x) * k[:n // 2 + 1].clip(0), n)
f = SA * np.exp(smooth(np.log(np.array(f)), 0.16)); loud = smooth(np.array(loud), 0.22).clip(0)
held = smooth((np.abs(np.gradient(f)) < 2e-4).astype(float), 0.5)            # vibrato only on settled notes
f *= 1 + 0.007 * held * np.sin(2 * np.pi * 4.7 * t + 0.6 * np.sin(2 * np.pi * 0.3 * t))
f *= round(np.sum(f) / HZ) / (np.sum(f) / HZ)                                    # whole cycles, so the loop has no click
ph = 2 * np.pi * np.cumsum(f) / HZ; flute = sum(a * np.sin(k * ph + k) for k, a in ((1, 1), (2, .26), (3, .16), (4, .035), (5, .02)))
air = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * np.exp(-((np.fft.rfftfreq(n, 1 / HZ) - 1500) / 900) ** 2), n); air /= air.std()
x = flute * loud * (1 + 0.05 * smooth(rng.standard_normal(n), 0.05) * 30) + 0.028 * air * loud
m = 4 * HZ; hall = np.zeros(n); e = rng.standard_normal(m) * np.exp(-np.arange(m) / HZ * 1.5)
for _ in range(4): e = np.convolve(e, np.ones(6) / 6, "same")
hall[:m] = e / np.sqrt(np.sum(e ** 2))
x = 0.62 * x + 0.75 * np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(hall), n)        # circular echo: the end rings into the start
x *= 0.5 / np.abs(x).max(); print(f"{n / HZ:.1f}s")
out = Path(__file__).resolve().parent.parent / "audio/flute.mp3"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(HZ), "-ac", "1", "-i", "-", "-b:a", "64k", str(out)], input=(x * 32767).astype(np.int16).tobytes(), check=True)
