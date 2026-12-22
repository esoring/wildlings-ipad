"""The orchestra of Lirien: instruments, drums and rooms in numpy. Only needed to bake music and sounds."""
import functools
import math

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 32000
TAB = 4096


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def rng(*key):
    return np.random.default_rng(sum(ord(c) * (i + 7) for i, c in enumerate(repr(key))))


def filt(x, kind, f, order=2, axis=0):
    f = np.asarray(f, float) / (SR / 2)
    return sosfilt(butter(order, np.clip(f, 1e-4, 0.99), kind, output="sos"), x, axis=axis)


def noise(n, *key):
    return rng("n", n, *key).standard_normal(n)


# ---------------------------------------------------------------- blown and bowed: wave tables
def table(f, amp):
    """One period with the harmonics amp(number, frequency), nothing above the limit of hearing of the file."""
    s = np.zeros(TAB, complex)
    for h in range(1, min(60, int(SR * 0.46 / f)) + 1):
        s[h] = amp(h, h * f) * np.exp(1j * (h * h * 0.7))
    w = np.fft.irfft(s[:TAB // 2 + 1], TAB)
    return w / (np.sqrt(np.mean(w * w)) + 1e-9)


def play(tab, phase):
    p = phase * TAB
    i = p.astype(np.int64)
    f = p - i
    return tab[i & TAB - 1] * (1 - f) + tab[i + 1 & TAB - 1] * f


def swell(n, dur, a, r, sag=0.0):
    """Attack, a slight sag, release after dur seconds."""
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) ** 1.4 * (1 - sag * np.clip((t - a) / 0.6, 0, 1))
    end = np.clip(1 - (t - dur) / r, 0, 1)
    return e * end * end


def tone(m, dur, dark, bright, a=0.05, r=0.12, vib=(5.2, 0.006, 0.25), voices=1, cents=0.0, shine=0.0, air=0.0, sag=0.0, key="", scoop=0.0, stereo=False):
    """A sustained note. dark, bright: spectra; shine: how much of the bright one stays after the attack."""
    f = hz(m)
    n = int((dur + r) * SR) + 8
    t = np.arange(n) / SR
    d, b = table(f, dark), table(f, bright) if bright else None
    k = rng(key, m)
    out = np.zeros((n, 2) if stereo else n)
    mix = shine + (1 - shine) * np.exp(-t / 0.16) * 0.7 if bright else 0
    for v in range(voices):
        det = 2 ** (cents * ((v + 0.5) / voices * 2 - 1) / 1200) if voices > 1 else 1.0
        rate = vib[0] * k.uniform(0.92, 1.08)
        fade = np.clip((t - vib[2]) / 0.35, 0, 1) if vib[2] else 1.0
        wob = vib[1] * fade * (1 - np.cos(math.tau * rate * t)) / (math.tau * rate)
        ph = f * det * (t + wob) + k.uniform(0, 1)
        if scoop:
            ph -= f * scoop * 0.05 * (1 - np.exp(-t / 0.05))
        w = play(d, ph)
        if bright:
            w = w * (1 - mix) + play(b, ph) * mix
        if stereo:
            p = (v + 0.5) / voices
            out[:, 0] += w * math.cos(p * math.pi / 2)
            out[:, 1] += w * math.sin(p * math.pi / 2)
        else:
            out += w
    out *= (1.35 if stereo else 1.0) / math.sqrt(voices)
    if air:
        br = filt(noise(n, key, m), "bandpass", (f * 0.8, min(SR * 0.45, f * 3.2)), 1)
        out += (br / (br.std() + 1e-9) * air)[:, None] if stereo else br / (br.std() + 1e-9) * air
    e = swell(n, dur, min(a, dur * 0.6 + 0.01), r, sag)
    return out * (e[:, None] if stereo else e)


def low(fc, order=2):
    return lambda f: 1 / math.sqrt(1 + (f / fc) ** (2 * order))


def formants(*peaks):
    """Vowels and wooden bodies: (frequency, width, strength)."""
    return lambda f: 0.04 + sum(s * math.exp(-((f - c) / w) ** 2) for c, w, s in peaks)


AH = formants((760, 190, 1.0), (1180, 240, 0.62), (2700, 420, 0.24), (3500, 500, 0.14))
OO = formants((330, 130, 1.0), (840, 200, 0.34), (2400, 400, 0.06))
BODY = formants((290, 160, 0.8), (520, 240, 0.8), (1300, 700, 0.7), (2700, 900, 0.5))


def flute(m, d):
    return tone(m, d, lambda h, f: [0, 1, 0.34, 0.13, 0.05, 0.02][h] if h < 6 else 0, None, 0.045, 0.1, (5.0, 0.007, 0.22), air=0.06, key="fl")


def whistle(m, d):
    return tone(m, d, lambda h, f: [0, 1, 0.12, 0.05][h] if h < 4 else 0, None, 0.03, 0.08, (5.6, 0.009, 0.12), air=0.1, key="wh", scoop=0.5)


def clarinet(m, d):
    l = low(3200)
    return tone(m, d, lambda h, f: (1 / h ** 0.9 if h % 2 else 0.05) * l(f), None, 0.04, 0.09, (4.8, 0.003, 0.35), air=0.02, key="cl")


def oboe(m, d):
    q = formants((1050, 420, 1.0), (2900, 700, 0.4))
    return tone(m, d, lambda h, f: (0.3 + q(f)) / h ** 0.5, None, 0.035, 0.09, (5.4, 0.006, 0.2), key="ob")


def bassoon(m, d):
    q = formants((480, 180, 1.0), (1150, 300, 0.4))
    l = low(2600)
    return tone(m, d, lambda h, f: (0.15 + q(f)) * l(f), None, 0.03, 0.08, (4.6, 0.003, 0.3), key="bn")


def accordion(m, d):
    l = low(3600)
    return tone(m, d, lambda h, f: 1 / h ** 0.75 * l(f), None, 0.05, 0.09, (4.0, 0.0, 0.0), voices=3, cents=9, key="ac", stereo=True)


def strings(m, d, a=0.16, r=0.3, key="st"):
    l = low(2500, 1)
    return tone(m, d, lambda h, f: (0.4 + BODY(f)) / h * l(f), lambda h, f: 1 / h ** 0.8 * low(4200)(f), a, r, (5.4, 0.005, 0.1), voices=5, cents=11, shine=0.18, key=key, stereo=True)


def marcato(m, d):
    return strings(m, d, 0.03, 0.12, "ma")


def fiddle(m, d):
    return tone(m, d, lambda h, f: (0.3 + BODY(f)) / h ** 0.8, None, 0.04, 0.1, (5.8, 0.0075, 0.14), air=0.03, key="fi", scoop=0.35)


def horn(m, d):
    return tone(m, d, lambda h, f: 1 / h ** 1.1 * low(900)(f), lambda h, f: 1 / h ** 0.7 * low(2200)(f), 0.06, 0.14, (4.6, 0.003, 0.4), voices=2, cents=4, shine=0.25, key="ho")


def brass(m, d):
    return tone(m, d, lambda h, f: 1 / h ** 0.7 * low(1700)(f), lambda h, f: 1 / h ** 0.35 * low(4200)(f), 0.03, 0.1, (5.0, 0.004, 0.3), voices=3, cents=7, shine=0.45, key="br", stereo=True)


def muted(m, d):
    q = formants((1700, 500, 1.0), (3200, 700, 0.5))
    return tone(m, d, lambda h, f: 0.1 / h + q(f) * 0.6, None, 0.025, 0.08, (5.2, 0.005, 0.25), key="mu")


def choir(m, d):
    return tone(m, d, lambda h, f: AH(f) / h ** 0.55, lambda h, f: OO(f) / h ** 0.5, 0.26, 0.45, (5.0, 0.008, 0.0), voices=6, cents=15, shine=0.35, air=0.02, key="ch", stereo=True)


def hum(m, d):
    return tone(m, d, lambda h, f: OO(f) / h ** 0.6, None, 0.4, 0.6, (4.4, 0.006, 0.0), voices=5, cents=13, key="hu", stereo=True)


def organ(m, d):
    s = {1: 1.0, 2: 0.7, 3: 0.28, 4: 0.42, 6: 0.16, 8: 0.2}
    return tone(m, d, lambda h, f: s.get(h, 0.0), None, 0.03, 0.12, (5.0, 0.0, 0.0), voices=2, cents=3, air=0.03, key="or", stereo=True)


def warm(m, d):
    """A soft floor under everything."""
    return tone(m, d, lambda h, f: 1 / h ** 1.6 * low(1100)(f), None, 0.5, 0.8, (3.2, 0.004, 0.0), voices=4, cents=12, key="wa", stereo=True)


# ---------------------------------------------------------------- struck and plucked: fading partials
def ring(m, d, parts, damp=0.14, a=0.002, key="", click=0.0, wob=0.0, bend=0.0, most=6.0):
    """parts: [(ratio, loudness, seconds until -60 dB)]. The note is damped after d seconds."""
    f = hz(m)
    parts = [p for p in parts if f * p[0] < SR * 0.46]
    n = int(min(most, max(p[2] for p in parts), d + damp) * SR) + 8
    t = np.arange(n) / SR
    k = rng(key, m)
    out = np.zeros(n)
    sl = t + bend * 0.03 * (1 - np.exp(-t / 0.03)) if bend else t
    for q, v, t60 in parts:
        out += v * np.exp(-6.9 * t / t60) * np.sin(math.tau * f * q * sl + k.uniform(0, 6.28) * (0.0 if q == 1 else 1.0))
    if wob:
        out *= 1 - wob * 0.5 * (1 - np.cos(math.tau * 5.2 * t))
    if click:
        c = int(0.02 * SR)
        out[:c] += filt(noise(c, key), "bandpass", (700, 5000), 1) * np.exp(-np.arange(c) / SR / 0.004) * click
    return out * np.minimum(1, t / a) * np.clip(1 - (t - d) / damp, 0, 1) ** 2


def string_parts(m, pluck, t60, roll, fade, top=16, stiff=0.0):
    f = hz(m)
    T = t60 * (261 / f) ** 0.5
    return [(h * math.sqrt(1 + stiff * h * h), abs(math.sin(math.pi * h * pluck)) / h ** roll, T / (1 + fade * (h - 1))) for h in range(1, top + 1)]


def harp(m, d):
    return ring(m, d + 0.5, string_parts(m, 0.31, 2.6, 1.15, 0.34), 0.5, key="ha")


def guitar(m, d):
    return ring(m, d + 0.12, string_parts(m, 0.2, 1.9, 0.95, 0.3), 0.2, key="gu", click=0.05)


def pizz(m, d):
    return ring(m, 0.34, string_parts(m, 0.27, 0.55, 1.0, 0.45, 10), 0.12, key="pi", click=0.06)


def upright(m, d):
    return ring(m, d, string_parts(m, 0.3, 1.0, 0.6, 0.4, 12), 0.09, key="ba", click=0.06, bend=0.02)


def piano(m, d):
    p = string_parts(m, 0.13, 3.2, 1.05, 0.22, 18, 0.00025)
    return ring(m, d, p + [(q * 1.0012, v * 0.7, t * 0.55) for q, v, t in p[:8]], 0.16, 0.003, key="pn", click=0.03)


def santur(m, d):
    p = string_parts(m, 0.11, 1.5, 0.6, 0.12, 14, 0.0004)
    return ring(m, d + 0.6, p + [(q * 1.0024, v * 0.8, t) for q, v, t in p[:9]], 0.4, 0.001, key="sa", click=0.12)


def koto(m, d):
    return ring(m, d + 0.4, string_parts(m, 0.09, 1.5, 0.7, 0.24, 16), 0.3, 0.001, key="ko", click=0.1, bend=-0.03)


def cembalo(m, d):
    p = string_parts(m, 0.07, 1.5, 0.45, 0.07, 20)
    return ring(m, d, p, 0.07, 0.001, key="ce", click=0.08)


def celesta(m, d):
    return ring(m, d + 0.7, [(1, 1, 1.5), (2, 0.1, 0.7), (4, 0.26, 0.4), (9.9, 0.05, 0.12)], 0.4, key="cs", click=0.02)


def musicbox(m, d):
    return ring(m, 1.6, [(1, 1, 1.3), (2.0, 0.22, 0.9), (3.01, 0.16, 0.5), (6.27, 0.2, 0.18), (9.2, 0.08, 0.07)], 0.3, 0.001, key="mb", click=0.09)


def glock(m, d):
    return ring(m, 1.8, [(1, 1, 1.8), (2.76, 0.32, 0.6), (5.4, 0.16, 0.2), (8.9, 0.05, 0.08)], 0.4, 0.001, key="gl", click=0.04)


def vibes(m, d):
    return ring(m, d + 0.9, [(1, 1, 3.2), (4, 0.24, 0.8), (10, 0.05, 0.12)], 0.5, 0.003, key="vi", wob=0.45)


def marimba(m, d):
    return ring(m, 0.8, [(1, 1, 0.75), (3.93, 0.3, 0.2), (9.3, 0.1, 0.06)], 0.2, 0.002, key="mr", click=0.08)


def bells(m, d):
    """A Chime: the note one hears lies between the partials."""
    return ring(m, d + 2.5, [(0.5, 0.35, 5), (1, 1, 4.2), (1.19, 0.3, 2.6), (1.5, 0.36, 2.2), (2, 0.6, 2.4), (2.52, 0.2, 1.2), (3.01, 0.22, 0.9), (4.1, 0.14, 0.5), (5.4, 0.07, 0.25)], 1.6, 0.002, key="be", click=0.05)


def tuba(m, d):
    return tone(m, d, lambda h, f: 1 / h ** 1.1 * low(620)(f), None, 0.03, 0.07, (4, 0.0, 0.0), key="tu")


def sub(m, d):
    return tone(m, d, lambda h, f: [0, 1, 0.3, 0.12][h] if h < 4 else 0, None, 0.03, 0.12, (4, 0.0, 0.0), key="su")


# ---------------------------------------------------------------- drums; the note number only picks a variant
def _env(n, t60):
    return np.exp(-6.9 * np.arange(n) / SR / t60)


def kick(m, d):
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    return np.sin(math.tau * (48 * t + 0.032 * 92 * (1 - np.exp(-t / 0.032)))) * _env(n, 0.36) * 1.5 + filt(noise(n, "k"), "lowpass", 2500) * _env(n, 0.02) * 0.5


def snare(m, d):
    n = int(0.24 * SR)
    t = np.arange(n) / SR
    return (np.sin(math.tau * 190 * t) * _env(n, 0.12) * 0.7 + filt(noise(n, "s", m), "bandpass", (900, 9000), 1) * _env(n, 0.2)) * 0.9


def rim(m, d):
    n = int(0.07 * SR)
    t = np.arange(n) / SR
    return (np.sin(math.tau * 820 * t) + 0.6 * np.sin(math.tau * 1730 * t)) * _env(n, 0.045)


def brush(m, d):
    n = int(0.2 * SR)
    e = np.sin(np.linspace(0, math.pi, n)) ** 2
    return filt(noise(n, "b", m), "bandpass", (1800, 9000), 1) * e * 0.6


def hat(m, d):
    n = int(0.06 * SR)
    return filt(noise(n, "h", m), "highpass", 7000) * _env(n, 0.05) * 0.9


def openhat(m, d):
    n = int(0.3 * SR)
    return filt(noise(n, "o"), "highpass", 6500) * _env(n, 0.3) * 0.7


def shaker(m, d):
    n = int(0.09 * SR)
    e = np.sin(np.linspace(0, math.pi, n) ** 0.8 * math.pi ** 0.2) ** 2
    return filt(noise(n, "sh", m), "bandpass", (4500, 12000), 1) * e * 0.8


def tamb(m, d):
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    w = sum(np.sin(math.tau * f * t + f) for f in (6100, 7350, 8420, 9680)) * 0.3
    return (w + filt(noise(n, "t", m), "highpass", 6000) * 0.7) * _env(n, 0.13)


def clap(m, d):
    n = int(0.16 * SR)
    e = _env(n, 0.13)
    for k in (0.011, 0.022):
        i = int(k * SR)
        e[i:] += _env(n - i, 0.13) * 0.8
    return filt(noise(n, "c", m), "bandpass", (900, 5200), 1) * e * 0.8


def crash(m, d):
    n = int(1.7 * SR)
    t = np.arange(n) / SR
    return (filt(noise(n, "cr"), "highpass", 3200) + 0.25 * sum(np.sin(math.tau * f * t + f) for f in (3410, 4270, 5230, 6890, 8110))) * _env(n, 1.7) * np.minimum(1, t / 0.004) * 0.6


def timpani(m, d):
    f = hz(m)
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    s = t + 0.0016 * (1 - np.exp(-t / 0.02))
    return sum(v * np.sin(math.tau * f * q * s) * _env(n, T) for q, v, T in ((1, 1, 1.0), (1.5, 0.55, 0.7), (1.99, 0.35, 0.5), (2.44, 0.2, 0.3))) + filt(noise(n, "ti"), "lowpass", 900) * _env(n, 0.05) * 1.4


def tom(m, d):
    f = hz(m)
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    return np.sin(math.tau * f * (t + 0.012 * (1 - np.exp(-t / 0.03)))) * _env(n, 0.4) * 1.2 + filt(noise(n, "to"), "bandpass", (200, 2400), 1) * _env(n, 0.05) * 0.6


def frame(m, d):
    """A frame drum: low in the middle (m < 60) or bright at the rim."""
    n = int(0.36 * SR)
    t = np.arange(n) / SR
    if m < 60:
        return np.sin(math.tau * 88 * (t + 0.006 * (1 - np.exp(-t / 0.03)))) * _env(n, 0.34) * 1.3 + filt(noise(n, "fr"), "lowpass", 1400) * _env(n, 0.04) * 0.7
    return (np.sin(math.tau * 410 * t) * 0.5 + filt(noise(n, "fr2"), "bandpass", (1500, 6000), 1)) * _env(n, 0.09) * 0.9


def block(m, d):
    f = hz(m)
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return (np.sin(math.tau * f * t) + 0.4 * np.sin(math.tau * f * 2.6 * t)) * _env(n, 0.09)


def tick(m, d):
    """Clockwork: m < 60 is the tock."""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    f = 2100 if m >= 60 else 1500
    return (np.sin(math.tau * f * t) * 0.7 + filt(noise(n, "tk"), "bandpass", (2000, 7000), 1) * 0.8) * _env(n, 0.028)


def sleigh(m, d):
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    return sum(np.sin(math.tau * f * t + f) * _env(n, T) for f, T in ((4180, 0.2), (5320, 0.16), (6470, 0.13), (7900, 0.1))) * np.minimum(1, t / 0.006) * 0.4


def triangle(m, d):
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    return sum(v * np.sin(math.tau * f * t) * _env(n, T) for f, v, T in ((3520, 0.6, 1.2), (5630, 0.5, 0.9), (8210, 0.4, 0.6)))


def drip(m, d):
    f = hz(m)
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    return np.sin(math.tau * f * (t + t * t * 3.2)) * _env(n, 0.12)


def surf(m, d):
    """One wave that rolls in and out."""
    n = int(d * SR)
    x = np.linspace(0, 1, n)
    w = filt(noise(n, "wave", m), "lowpass", 900) * 1.2 + filt(noise(n, "foam", m), "bandpass", (1200, 6000), 1) * 0.5 * x
    return w * np.sin(x * math.pi) ** 2


DRUMS = {"kick": kick, "snare": snare, "rim": rim, "brush": brush, "hat": hat, "openhat": openhat, "shaker": shaker, "tamb": tamb, "clap": clap, "crash": crash, "timpani": timpani,
         "tom": tom, "frame": frame, "block": block, "tick": tick, "sleigh": sleigh, "triangle": triangle, "drip": drip, "surf": surf}
# name: (function, loudness, share that goes into the room, place left -1 .. right 1)
BAND = {
    "flute": (flute, 0.6, 0.42, 0.18), "whistle": (whistle, 0.5, 0.45, 0.2), "clarinet": (clarinet, 0.54, 0.36, -0.2), "oboe": (oboe, 0.44, 0.38, 0.12), "bassoon": (bassoon, 0.52, 0.3, -0.24),
    "accordion": (accordion, 0.36, 0.26, -0.1), "strings": (strings, 0.48, 0.45, 0.0), "marcato": (marcato, 0.5, 0.34, 0.0), "fiddle": (fiddle, 0.52, 0.36, 0.14), "horn": (horn, 0.7, 0.5, -0.16),
    "brass": (brass, 0.6, 0.34, 0.1), "muted": (muted, 0.36, 0.3, 0.2), "choir": (choir, 0.56, 0.6, 0.0), "hum": (hum, 0.55, 0.6, 0.0), "organ": (organ, 0.34, 0.55, 0.0), "warm": (warm, 0.42, 0.4, 0.0),
    "harp": (harp, 0.5, 0.42, 0.34), "guitar": (guitar, 0.44, 0.24, -0.34), "pizz": (pizz, 0.62, 0.34, 0.22), "upright": (upright, 0.56, 0.14, 0.0), "piano": (piano, 0.55, 0.32, -0.08), "santur": (santur, 0.36, 0.36, 0.3),
    "koto": (koto, 0.46, 0.34, -0.26), "cembalo": (cembalo, 0.32, 0.36, -0.18), "celesta": (celesta, 0.46, 0.45, 0.3), "musicbox": (musicbox, 0.44, 0.4, 0.08), "glock": (glock, 0.34, 0.45, 0.36), "vibes": (vibes, 0.5, 0.36, 0.24),
    "marimba": (marimba, 0.52, 0.28, -0.3), "bells": (bells, 0.4, 0.55, 0.2), "tuba": (tuba, 0.52, 0.2, -0.1), "sub": (sub, 0.42, 0.05, 0.0),
    "kick": (kick, 0.44, 0.08, 0.0), "snare": (snare, 0.46, 0.2, 0.06), "rim": (rim, 0.26, 0.25, 0.2), "brush": (brush, 0.4, 0.2, 0.1), "hat": (hat, 0.24, 0.1, 0.3), "openhat": (openhat, 0.18, 0.12, 0.3),
    "shaker": (shaker, 0.24, 0.16, -0.36), "tamb": (tamb, 0.22, 0.2, 0.4), "clap": (clap, 0.34, 0.26, -0.12), "crash": (crash, 0.26, 0.3, 0.2), "timpani": (timpani, 0.4, 0.36, -0.2), "tom": (tom, 0.4, 0.26, -0.24),
    "frame": (frame, 0.55, 0.24, 0.0), "block": (block, 0.26, 0.3, 0.3), "tick": (tick, 0.24, 0.24, 0.0), "sleigh": (sleigh, 0.16, 0.3, -0.3), "triangle": (triangle, 0.12, 0.4, 0.4), "drip": (drip, 0.24, 0.8, 0.0), "surf": (surf, 0.3, 0.1, 0.0),
}


@functools.lru_cache(4000)
def note(name, m, d):
    """A finished note; equal ones are only made once."""
    x = BAND[name][0](m, d)
    if name not in DRUMS:                                          # every instrument equally loud where it is loudest, whatever its register
        w = int(0.3 * SR)
        y = x if x.ndim == 1 else x.mean(1) * 1.3
        x = x * (0.2 / (math.sqrt(max(np.mean(y[i:i + w] ** 2) for i in range(0, max(1, len(y) - w // 2), w // 2))) + 1e-9))
    return x.astype(np.float32)


# ---------------------------------------------------------------- rooms
@functools.lru_cache(16)
def room(t60, damp=5000.0):
    """The echo of a room as two decorrelated tails of noise that get darker."""
    n = int(t60 * 1.15 * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for c in (0, 1):
        k = rng("room", c)
        w = k.standard_normal(n)
        dark = filt(w, "lowpass", 1400)
        mid = filt(w, "lowpass", damp)
        x = (mid * np.exp(-6.9 * t / (t60 * 0.6)) + dark * 1.3 * np.exp(-6.9 * t / t60)) * np.minimum(1, t / 0.02)
        for _ in range(9):                                       # the first walls
            i = int(k.uniform(0.008, 0.06) * SR)
            x[i] += k.choice((-1, 1)) * 4 * math.exp(-i / SR / 0.05)
        out[:, c] = x / math.sqrt(np.sum(x * x))
    return filt(out, "highpass", 160, 1)


def reverb(x, t60, damp=5000.0):
    """Stereo in, stereo tail out."""
    r = room(t60, damp)
    return np.stack([fftconvolve(x[:, c], r[:, c]) for c in (0, 1)], 1)


def loudness(x):
    """Mean level in dB as the ear weighs it, without the quiet parts."""
    y = filt(filt(x, "highpass", 90, 1), "highpass", 1500, 1) * 0.6 + filt(x, "highpass", 90, 1)
    n = int(0.4 * SR)
    p = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, max(1, len(y) - n), n // 2)]) + 1e-12
    p = p[p > p.max() * 0.03]
    return 10 * math.log10(p.mean())


def finish(x, level=-17.0, ceiling=0.93):
    """Even loudness; loud peaks are rounded off."""
    x = filt(x, "highpass", 38, 1)
    x = x + 0.55 * filt(x, "highpass", 2400, 1)                  # a little air
    x = x * 10 ** ((level - loudness(x)) / 20)
    return np.tanh(x / ceiling * 0.92) / math.tanh(0.92) * ceiling * 0.92
