"""Generates every sound in sfx/ from scratch (numpy only). No samples are used."""
import os, wave, sys
import numpy as np
SR = 48000
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
def env(n, a, r):
    e = np.ones(n); a = max(1, int(a * SR)); r = max(1, int(r * SR))
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-r:] *= np.linspace(1, 0, r) ** 2
    return e
def band(n, f0, f1, q=0.35):
    """White noise through a band-pass whose centre glides f0 -> f1 (overlap-add FFT)."""
    N, H = 2048, 512; x = rng.standard_normal(n + N); out = np.zeros(n + N); w = np.hanning(N); f = np.fft.rfftfreq(N, 1 / SR)
    for i in range(0, n, H):
        p = i / n; c = f0 * (f1 / f0) ** p
        g = np.exp(-0.5 * (np.log(np.maximum(f, 1) / c) / q) ** 2)
        out[i:i + N] += np.fft.irfft(np.fft.rfft(x[i:i + N] * w) * g, N) * w
    return out[:n]
def tone(d, f, dec, harm=((1, 1.0),)):
    t = T(d); return sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * dec * h ** .5) for h, a in harm)
def sweep(d, f0, f1):
    t = T(d); k = (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f0 * k) / SR)
def echo(x, delay, g, n=4):
    d = int(delay * SR); y = np.concatenate([x, np.zeros(d * n)])
    for i in range(1, n + 1): y[d * i:d * i + len(x)] += x * g ** i
    return y
S = {}
n = int(.5 * SR); S['whoosh'] = band(n, 350, 3200) * np.sin(np.linspace(0, np.pi, n)) ** 2.2
n = int(1.9 * SR); p = np.linspace(0, 1, n); e = np.where(p < .62, (p / .62) ** 2.6, np.exp(-(p - .62) * 9))
S['whoosh-cinematic'] = band(n, 140, 2600, .55) * e + .5 * sweep(1.9, 55, 110) * e
t = T(1.5); S['impact'] = np.sin(2 * np.pi * np.cumsum(42 + 85 * np.exp(-t * 22)) / SR) * np.exp(-t * 3.6) + .22 * band(len(t), 900, 200) * np.exp(-t * 26)
t = T(.07); S['click'] = (np.sin(2 * np.pi * 2300 * t) * .6 + .5 * band(len(t), 4200, 3000)) * np.exp(-t * 95)
S['pop'] = sweep(.13, 330, 900) * np.exp(-T(.13) * 26) * env(int(.13 * SR), .003, .03)
S['ping'] = echo(tone(.9, 1174.7, 6, ((1, 1), (2, .35), (3, .12))) * env(int(.9 * SR), .003, .2), .16, .28, 3)
ty = np.zeros(int(1.4 * SR)); pos = .02
while pos < 1.3:
    k = T(.035); c = (band(len(k), rng.uniform(1800, 3400), 1500) + .5 * np.sin(2 * np.pi * rng.uniform(160, 240) * k)) * np.exp(-k * 140) * rng.uniform(.6, 1)
    i = int(pos * SR); ty[i:i + len(c)] += c[:len(ty) - i]; pos += rng.uniform(.075, .15)
S['typing'] = ty
sp = np.zeros(int(1.6 * SR))
for j, f in enumerate((1318.5, 1568, 1975.5, 2349.3, 2637, 3136)):
    c = tone(.9, f, 7, ((1, 1), (2.76, .18))) * env(int(.9 * SR), .003, .2) * (.9 - .08 * j); i = int(j * .07 * SR); sp[i:i + len(c)] += c[:len(sp) - i]
S['sparkle'] = sp
er = np.zeros(int(.62 * SR))
for i0, f in ((0, 233.1), (.2, 174.6)):
    c = tone(.36, f, 7, ((1, 1), (2, .4), (3, .25))) * env(int(.36 * SR), .006, .1); i = int(i0 * SR); er[i:i + len(c)] += c[:len(er) - i]
S['error'] = er
# riser + drop: the lift out of the hook and the hit that opens the video
d = 2.4; n = int(d * SR); t = T(d); p = t / d
tr = 1 - .55 * p * (.5 + .5 * np.cos(2 * np.pi * np.cumsum(4 + 22 * p ** 2) / SR))  # pulses that speed up
tones = sum(a * sweep(d, f, f * 6.7) for f, a in ((98, 1), (98.9, .8), (196.6, .45), (294, .25)))
S['riser'] = (.36 * tones * tr + 1.5 * band(n, 260, 7800, .5) * tr + .35 * sweep(d, 700, 5200) * p) * (p ** 2.4) * np.minimum(1, (d - t) / .012)
d = 2.6; n = int(d * SR); t = T(d)
boom = np.sin(2 * np.pi * np.cumsum(36 + 120 * np.exp(-t * 16)) / SR) * np.exp(-t * 2.3)
crack = band(n, 2600, 500, .8) * np.exp(-t * 20); air = band(n, 5200, 900, .7) * np.exp(-t * 2.6)
S['drop'] = np.tanh(1.7 * boom) + .9 * crack + .30 * air + .12 * tone(d, 98, 2.2, ((1, 1), (2, .5), (3, .3)))
# more ways out of the hook: <name>-up climbs and stops on the cut, <name>-hit opens the video
def put(x, y, at):
    i = max(0, int(at * SR)); y = y[:max(0, len(x) - i)]; x[i:i + len(y)] += y
thump = lambda d, f, dec, k=70: np.sin(2 * np.pi * np.cumsum(f + k * np.exp(-T(d) * 30)) / SR) * np.exp(-T(d) * dec)
x = np.zeros(int(2.4 * SR)); at, gap = .1, .62  # a heart that beats faster
while at < 2.25:
    g = .45 + .55 * at / 2.4; put(x, g * thump(.3, 46, 13), at); put(x, .7 * g * thump(.25, 54, 16), at + gap * .3); at += gap; gap *= .82
S['heart-up'] = x + .5 * band(len(x), 120, 420, .5) * np.linspace(0, 1, len(x)) ** 3
S['heart-hit'] = np.tanh(2.2 * thump(1.8, 38, 3, 60)) + .18 * band(int(1.8 * SR), 700, 200, .8) * np.exp(-T(1.8) * 5)
bell = lambda d, f, dec: tone(d, f, dec, ((1, 1), (2.01, .5), (2.76, .42), (5.4, .2))) * env(int(d * SR), .002, .3)
x = np.zeros(int(2.4 * SR))  # a bell played backwards, then the bell itself
x += (sum(a * bell(2.4, f, 1.7) for f, a in ((392, 1), (587.3, .7), (784, .45))))[::-1]
S['bell-up'] = x + .5 * band(len(x), 5000, 9000, .5) * np.linspace(0, 1, len(x)) ** 5
S['bell-hit'] = sum(a * bell(2.6, f, 1.9) for f, a in ((196, .9), (392, 1), (587.3, .6))) + .7 * np.pad(thump(.6, 60, 9), (0, int(2.6 * SR) - int(.6 * SR)))
x = np.zeros(int(2.4 * SR)); at, gap, j = .05, .4, 0  # a clock that runs out of time
while at < 2.33:
    k = T(.05); f = 2100 if j % 2 else 1650
    put(x, (.5 + .5 * at / 2.4) * (np.sin(2 * np.pi * f * k) + .7 * band(len(k), 3800, 2600)) * np.exp(-k * 120), at); at += gap; gap = max(.045, gap * .87); j += 1
S['clock-up'] = x
S['clock-hit'] = sum(a * tone(2.4, f, 2.2, ((1, 1), (1.5, .4), (2.4, .3))) for f, a in ((110, 1), (164.8, .6))) + .8 * np.pad(thump(.7, 50, 7), (0, int(2.4 * SR) - int(.7 * SR)))
d = 1.5; q = np.linspace(0, 1, int(d * SR)); f = 330 * (1 - q) ** 1.6 + 18  # a machine that loses its power, then starts again
ph = 2 * np.pi * np.cumsum(f) / SR
S['power-up'] = (np.sin(ph) + .5 * np.sin(2 * ph) + .33 * np.sin(3 * ph) + .2 * np.sin(5 * ph)) * np.minimum(1, q * 12) * (1 - .3 * q)
d = 1.6; q = np.linspace(0, 1, int(d * SR)); ph = 2 * np.pi * np.cumsum(40 + 180 * np.minimum(1, q * 5) ** 2) / SR
S['power-hit'] = (np.sin(ph) + .5 * np.sin(2 * ph) + .3 * np.sin(3 * ph)) * np.exp(-q * 5) + .9 * band(len(q), 3000, 700, .8) * np.exp(-q * 22)
x = np.zeros(int(2.4 * SR)); at = 0  # a drum roll
while at < 2.32:
    v = .22 + .78 * (at / 2.4) ** 1.8; k = int(.12 * SR); put(x, v * (.6 * thump(.12, 170, 30, 40) + band(k, 2400, 1500, .8) * np.exp(-T(.12) * 38)), at); at += .064 - .018 * at / 2.4
S['drums-up'] = x
S['drums-hit'] = np.tanh(2 * thump(1.9, 62, 5, 110)) + .75 * band(int(1.9 * SR), 6800, 4200, .8) * np.exp(-T(1.9) * 3.2)
n = int(2.2 * SR); q = np.linspace(0, 1, n)  # a breath of air and a soft chord, for calm subjects
S['air-up'] = band(n, 300, 1500, .6) * np.sin(np.pi * q ** 1.7) ** 2
S['air-hit'] = sum(a * np.sin(2 * np.pi * f * T(2.6)) for f, a in ((220, 1), (277.2, .7), (329.6, .7), (440, .4))) * env(int(2.6 * SR), .12, 1.4) * np.exp(-T(2.6) * 1.1)
out = sys.argv[1] if len(sys.argv) > 1 else 'sfx'; os.makedirs(out, exist_ok=True)
for k, x in S.items():
    x = x - x.mean(); x[-240:] *= np.linspace(1, 0, 240); x = x / np.abs(x).max() * .7
    with wave.open(f'{out}/{k}.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    print(k, round(len(x) / SR, 2), 's', 'rms', round(20 * np.log10(np.sqrt((x ** 2).mean())), 1), 'dB')
