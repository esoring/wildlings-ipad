"""Bakes effects, calls and voices into assets/sounds.bin.   python tools/gen_sounds.py

Every Wildling sings its own name: the vowels give the colour of the voice, size and shape the pitch and the kind of throat.
"""
import json
import math
import os
import re
import struct
import sys
import zlib

import numpy as np
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import synth as Y  # noqa: E402

SR = Y.SR
RATE = 22050
FX = {}


def fx(name, level=-16.0):
    """level: loudness of the loudest moment in dB."""
    def deco(f):
        FX[name] = (f, level)
        return f
    return deco


# ---------------------------------------------------------------- building blocks
def T(d):
    return np.arange(int(d * SR)) / SR


def fade(d, a=0.003, curve=2.0):
    t = T(d)
    return np.minimum(1, t / a) * (1 - t / d) ** curve


def sweep(f0, f1, d, k=1.0, h=(1.0,), curve=2.0, a=0.003):
    """A sliding tone with the overtones h."""
    t = T(d)
    ph = np.cumsum(f0 + (f1 - f0) * (t / d) ** k) / SR
    return sum(v * np.sin(math.tau * ph * (i + 1)) for i, v in enumerate(h)) * fade(d, a, curve)


def hiss(d, lo, hi, key="x", curve=2.0, a=0.003):
    return Y.filt(Y.noise(int(d * SR), "fx", key), "bandpass", (lo, min(hi, SR * 0.48)), 1) * fade(d, a, curve)


def swish(d, f0, f1, key="w", q=0.6, peak=0.5):
    """Noise whose colour moves from f0 to f1: something rushing past."""
    n = int(d * SR)
    x = Y.noise(n, "sw", key)
    out = np.zeros(n)
    parts = 14
    w = n // parts
    for i in range(parts + 1):                              # overlapping slices, each with its own filter
        s = max(0, (i - 1) * w)
        e = min(n, (i + 1) * w)
        if e - s < 64:
            continue
        c = f0 * (f1 / f0) ** (i / parts)
        y = Y.filt(x[max(0, s - 400):e], "bandpass", (c * (1 - q * 0.6), min(SR * 0.48, c * (1 + q))), 1)[-(e - s):]
        out[s:e] += y / (y.std() + 1e-9) * np.interp(np.arange(s, e), [(i - 1) * w, i * w, (i + 1) * w], [0, 1, 0])
    t = np.linspace(0, 1, n)
    return out * np.where(t < peak, t / peak, (1 - t) / (1 - peak)) ** 1.3 * 0.5


def crackle(d, n, lo=1500, hi=8000, key="c"):
    k = Y.rng("crackle", key)
    out = np.zeros(int(d * SR) + 1000)
    for _ in range(n):
        i = int(k.uniform(0, d * 0.92) * SR)
        m = int(k.uniform(0.002, 0.009) * SR)
        g = Y.filt(k.standard_normal(m + 60), "bandpass", (lo, hi), 1)[60:] * np.exp(-np.arange(m) / m * 4)
        out[i:i + m] += g * k.uniform(0.3, 1)
    return out[:int(d * SR)]


def seq(*parts, d=None):
    """Mixes (seconds, sound, loudness)."""
    end = max(int(t * SR) + len(x) for t, x, _ in parts)
    out = np.zeros(max(end, int((d or 0) * SR)))
    for t, x, v in parts:
        i = int(t * SR)
        x = x.mean(1) * 1.4 if x.ndim > 1 else x
        out[i:i + len(x)] += x * v
    return out


def notes(inst, txt, step, d=0.4, v=1.0, start=0.0):
    """A row of notes, e.g. "g5 b5 d6"; + strikes two together."""
    import gen_music as G
    out = []
    for i, w in enumerate(txt.split()):
        for q in w.split("+"):
            if q != "r":
                out.append((start + i * step, Y.note(inst, G.pitch(q), d), v * Y.BAND[inst][1] * 2))
    return out


def echo(x, t60=0.9, wet=0.4):
    x = np.concatenate([x, np.zeros(int(t60 * 0.6 * SR))])
    y = Y.reverb(np.stack([x, x], 1), t60)[:len(x)].mean(1)
    return x + y * wet


def throat(f, vowel, scale=1.0, hs=26, rough=0.0, breath=0.0, key="t", tilt=0.35):
    """Overtones of a moving pitch, coloured by a vowel."""
    ph = np.cumsum(f) / SR
    out = np.zeros(len(f))
    for h in range(1, hs):
        g = h * f
        a = 0.05 + sum(s * np.exp(-((g / scale - c) / w) ** 2) for c, w, s in VOWEL[vowel])
        out += np.where(g < SR * 0.42, a / h ** tilt, 0) * np.sin(math.tau * ph * h + h * h * 0.5)
    if rough:
        out *= 1 - rough * 0.5 * (1 + np.sin(math.tau * ph / 2))
        out *= 1 + rough * 0.35 * Y.filt(Y.noise(len(f), key, "r"), "lowpass", 60, 1) * 3
    if breath:
        c = VOWEL[vowel][1][0] * scale
        n = Y.filt(Y.noise(len(f), key, "b"), "bandpass", (c * 0.6, min(SR * 0.45, c * 2.4)), 1)
        out += n / (n.std() + 1e-9) * breath * (out.std() + 1e-9)
    return out


VOWEL = {"a": ((760, 200, 1.0), (1250, 260, 0.7), (2700, 420, 0.3)), "e": ((530, 170, 1.0), (1840, 300, 0.7), (2600, 400, 0.35)), "i": ((310, 130, 1.0), (2250, 320, 0.75), (3050, 420, 0.45)),
         "o": ((490, 160, 1.0), (900, 220, 0.75), (2450, 400, 0.16)), "u": ((330, 130, 1.0), (760, 200, 0.5), (2300, 400, 0.1))}


# ---------------------------------------------------------------- menus
@fx("move", -25)
def _():
    return Y.note("marimba", 84, 0.05)[:int(0.09 * SR)] * fade(0.09)


@fx("ok", -20)
def _():
    return seq(*notes("celesta", "g5 d6", 0.05, 0.05), d=0.24)[:int(0.26 * SR)] * fade(0.26, curve=1.2)


@fx("back", -22)
def _():
    return seq(*notes("celesta", "d6 g5", 0.05, 0.05), d=0.24)[:int(0.24 * SR)] * fade(0.24, curve=1.4)


@fx("no", -20)
def _():
    return seq(*notes("bassoon", "e3 d#3", 0.09, 0.07))


@fx("blip", -27)
def _():
    return sweep(980, 900, 0.035, h=(1, 0.2), curve=1.5)


@fx("menu", -21)
def _():
    return seq(*notes("harp", "g4 b4 d5 g5", 0.028, 0.12), (0, swish(0.16, 1200, 4200, "m"), 0.05))[:int(0.5 * SR)] * fade(0.5, curve=1.5)


@fx("page", -24)
def _():
    return seq((0, swish(0.12, 2600, 6400, "p1", peak=0.7), 1), (0.09, hiss(0.07, 2500, 9000, "p2"), 0.5))


@fx("map", -20)
def _():
    return seq((0, swish(0.17, 1800, 5200, "q1", peak=0.6), 0.6), (0.13, swish(0.2, 2400, 7000, "q2", peak=0.4), 0.5), *notes("harp", "d5 g5", 0.08, 0.2, 0.6, 0.1))[:int(0.55 * SR)] * fade(0.55, curve=0.8)


@fx("swap", -22)
def _():
    return seq((0, swish(0.12, 900, 3200, "s1"), 0.7), (0.1, swish(0.12, 3200, 900, "s2"), 0.7), *notes("pizz", "g5 d5", 0.1, 0.1, 0.6))


@fx("achieve", -17)
def _():
    return echo(seq(*notes("glock", "g5 b5 d6 g6", 0.085, 0.3), *notes("brass", "r r r g4+b4+d5+g5", 0.085, 0.5, 0.45)), 1.0, 0.35)


@fx("quest", -18)
def _():
    return echo(seq(*notes("horn", "g4 d5", 0.16, 0.3, 0.8), *notes("celesta", "g5 r d6 g6", 0.08, 0.3, 0.8)), 0.9, 0.35)


@fx("quest_done", -17)
def _():
    return echo(seq(*notes("glock", "d6 b5 d6 g6", 0.13, 0.4, 0.8), *notes("brass", "d5+b4 b4+g4 d5+a4 g5+d5+b4", 0.13, 0.16, 0.5), *notes("harp", "r r r g4 b4 d5 g5", 0.1, 0.5, 0.5, 0.09)), 1.1, 0.35)


@fx("item", -20)
def _():
    return seq(*notes("celesta", "c6 g6", 0.06, 0.12))[:int(0.4 * SR)] * fade(0.4, curve=1.3)


@fx("item_big", -17)
def _():
    return echo(seq(*notes("harp", "c5 e5 g5 c6 e6", 0.07, 0.4, 0.8), *notes("celesta", "r r r r g6+c7", 0.07, 0.5, 0.7), *notes("strings", "r r c4+e4+g4", 0.1, 0.45, 0.35)), 1.0, 0.35)


@fx("coins", -21)
def _():
    return seq(*notes("glock", "b6 e7", 0.07, 0.2))[:int(0.42 * SR)] * fade(0.42, curve=1.4)


@fx("levelup", -17)
def _():
    return echo(seq(*notes("celesta", "g5 a5 b5 d6 g6", 0.075, 0.3), *notes("brass", "r r r r g4+b4+d5", 0.075, 0.4, 0.5), *notes("harp", "g4 b4 d5 g5 b5", 0.075, 0.4, 0.5)), 0.9, 0.3)


@fx("learn", -18)
def _():
    return echo(seq(*notes("celesta", "e6 b5 e6 g#6", 0.09, 0.25), *notes("harp", "e4+b4 r g#4+e5", 0.09, 0.4, 0.5)), 0.9, 0.35)


@fx("xp", -25)
def _():
    return sweep(620, 1240, 0.16, 0.8, (1, 0.25, 0.1), curve=1.2)


@fx("heal", -18)
def _():
    return echo(seq(*notes("harp", "g4 b4 d5 g5 b5 d6", 0.055, 0.5, 0.8), *notes("celesta", "r r r d6 g6 b6", 0.075, 0.3, 0.6), *notes("choir", "g4+b4+d5", 0.1, 0.5, 0.3)), 1.1, 0.35)


@fx("alert", -17)
def _():
    return seq(*notes("pizz", "e5+b5", 0.05, 0.1), *notes("brass", "e5 b5", 0.05, 0.12, 0.6))[:int(0.32 * SR)] * fade(0.32, curve=1.0)


@fx("discover", -17)
def _():
    return echo(seq(*notes("harp", "d4 g4 b4 d5 g5", 0.08, 0.5, 0.7), *notes("horn", "r d4 g4+b4", 0.2, 0.45, 0.7), *notes("glock", "r r r d6 g6", 0.13, 0.3, 0.4)), 1.4, 0.4)


@fx("victory", -16)
def _():
    return echo(seq(*notes("brass", "d5+b4 r d5+b4 d5+b4 g5+d5+b4", 0.115, 0.16, 0.8), *notes("brass", "r r r r g5+d5+b4+g4", 0.115, 0.7, 0.5), *notes("timpani", "g2 r g2 g2 g2", 0.115, 0.3, 0.7), *notes("glock", "r r r r g6", 0.115, 0.5, 0.4)), 1.2, 0.3)


@fx("cheer", -18)
def _():
    d = 1.7
    k = Y.rng("cheer")
    parts = []
    for i in range(26):
        n = int(k.uniform(0.7, 1.2) * SR)
        f = k.uniform(150, 420) * (1 + 0.25 * np.sin(np.linspace(0, math.pi, n)))
        parts.append((k.uniform(0, 0.45), throat(f, "aeio"[i % 4], 1.05, 14, breath=0.7, key=str(i)) * np.sin(np.linspace(0, math.pi, n)) ** 0.7, 0.5))
    for i in range(46):
        parts.append((k.uniform(0, d - 0.2), Y.clap(i, 0), k.uniform(0.4, 1.1) * 1.4))
    return echo(seq(*parts), 1.4, 0.5)


# ---------------------------------------------------------------- the world
@fx("chest", -18)
def _():
    n = int(0.24 * SR)
    creak = throat(np.linspace(150, 260, n) * (1 + 0.03 * np.sin(np.arange(n) / SR * 260)), "o", 1.6, 14, 0.8, key="ch") * np.sin(np.linspace(0, math.pi, n))
    return echo(seq((0, Y.rim(60, 0), 0.8), (0.03, creak, 0.25), *notes("harp", "c5 e5 g5 b5 d6", 0.06, 0.4, 0.6, 0.2), *notes("celesta", "g6", 0.1, 0.4, 0.5, 0.5)), 0.9, 0.3)


@fx("dig", -18)
def _():
    return seq((0, hiss(0.16, 400, 2600, "d1"), 1), (0.02, Y.tom(38, 0), 0.3), (0.2, hiss(0.2, 700, 4200, "d2", 1.4), 0.5))


@fx("door", -18)
def _():
    n = int(0.13 * SR)
    creak = throat(np.linspace(240, 170, n), "e", 1.5, 14, 0.7, key="do") * np.sin(np.linspace(0, math.pi, n))
    return seq((0, Y.rim(60, 0), 0.7), (0.04, creak, 0.16), (0.16, Y.tom(43, 0), 0.8), (0.16, hiss(0.05, 300, 1800, "dr"), 0.5))


@fx("stairs", -19)
def _():
    return seq(*[(i * 0.1, seq((0, Y.tom(48 + i * 2, 0)[:int(0.12 * SR)], 0.6), (0, hiss(0.04, 800, 4000, i), 0.4)), 1 - i * 0.18) for i in range(4)])


@fx("splash", -17)
def _():
    return seq((0, swish(0.42, 700, 2600, "sp", 1.0, 0.12), 1.0), *[(0.1 + i * 0.055, sweep(420 + i * 130, 900 + i * 190, 0.07), 0.24) for i in range(5)])


@fx("row", -25)
def _():
    return seq((0, swish(0.34, 500, 1300, "ro", 0.9, 0.4), 1), (0.2, sweep(500, 900, 0.06), 0.14))


@fx("bump", -21)
def _():
    return seq((0, Y.tom(38, 0)[:int(0.13 * SR)] * fade(0.13), 1), (0, hiss(0.03, 300, 1500, "bu"), 0.5))


@fx("jump", -22)
def _():
    return sweep(300, 760, 0.15, 0.7, (1, 0.3, 0.12), curve=1.1)


@fx("poof", -19)
def _():
    return seq((0, hiss(0.28, 250, 2400, "po", 2.4, 0.01), 1), (0.03, sweep(700, 240, 0.16), 0.2))


@fx("shutter", -18)
def _():
    return seq((0, hiss(0.018, 2500, 9000, "s1"), 1), (0.03, hiss(0.05, 1200, 5000, "s2"), 0.45), (0.085, hiss(0.022, 1800, 8000, "s3"), 0.9), (0.1, Y.rim(60, 0), 0.24))


@fx("snap", -17)
def _():
    return seq((0, hiss(0.02, 2000, 9000, "sn"), 1), (0.004, sweep(1400, 260, 0.3, 0.4, (1, 0.6, 0.4, 0.3)), 0.5))


@fx("whistle", -18)
def _():
    t = T(0.46)
    f = 1500 + 900 * np.where(t < 0.2, t / 0.2, 1 - (t - 0.2) / 0.26 * 0.55) ** 1.4
    return echo(np.sin(math.tau * np.cumsum(f) / SR) * np.minimum(1, t / 0.02) * np.minimum(1, (0.46 - t) / 0.05) + hiss(0.46, 1500, 4000, "wh", 0.3) * 0.06, 0.8, 0.3)


@fx("sniff", -23)
def _():
    return seq((0, swish(0.11, 1500, 3600, "n1", 0.5, 0.7), 1), (0.17, swish(0.13, 1600, 4200, "n2", 0.5, 0.7), 1))


@fx("eat", -20)
def _():
    return seq(*[(i * 0.14, seq((0, crackle(0.08, 14, 900, 5200, i), 1), (0, hiss(0.06, 500, 2500, "e%d" % i), 0.4)), 1 - i * 0.12) for i in range(3)])


@fx("clock", -18)
def _():
    parts, t = [], 0.0
    for i in range(9):
        parts.append((t, Y.tick(60 if i % 2 == 0 else 50, 0), 1.0))
        t += 0.17 - i * 0.012
    return echo(seq(*parts, *notes("bells", "g4+d5", 0.1, 0.4, 0.8, t)), 1.6, 0.35)


@fx("harp", -17)
def _():
    return echo(seq(*notes("harp", "g3 b3 d4 e4 g4 a4 b4 d5 e5 g5 a5 b5 d6 g6", 0.048, 0.9, 0.9)), 1.8, 0.35)


@fx("musicbox", -17)
def _():
    k = [(i * 0.045, Y.tick(70, 0) * 0.5, 0.22) for i in range(7)]
    return echo(seq(*k, *notes("musicbox", "d6 b5 a5 g5", 0.46, 0.5, 1.0, 0.36), *notes("musicbox", "g4 r d5", 0.46, 0.5, 0.35, 0.36)), 1.6, 0.3)


for _n, _p in (("up", "d5"), ("right", "b4"), ("left", "a4"), ("down", "g4")):
    fx("note_" + _n, -16)(lambda p=_p: echo(seq(*notes("piano", p, 0.1, 0.5), *notes("celesta", p[0] + "5" if p != "d5" else "d6", 0.1, 0.5, 0.35)), 1.0, 0.25))


@fx("firework", -17)
def _():
    return seq((0, sweep(500, 2300, 0.5, 0.8, (1, 0.2), 0.6, 0.05), 0.14), (0.52, hiss(0.7, 60, 700, "fw", 3), 1.6), (0.52, Y.kick(0, 0), 0.7), (0.62, crackle(0.9, 60, 2500, 9000, "fw") * fade(0.9), 0.6))


@fx("star", -21)
def _():
    return echo(seq(*notes("glock", "g7 e7 d7 b6 a6 g6 e6 d6", 0.05, 0.3, 0.8)), 1.5, 0.5)


@fx("rare", -17)
def _():
    return echo(seq(*notes("glock", "e6 g#6 b6 e7 g#6 b6 e7", 0.06, 0.4, 0.8), *notes("celesta", "e5 g#5 b5 e6", 0.09, 0.4, 0.6), *notes("choir", "e4+g#4+b4", 0.1, 0.5, 0.3)), 1.5, 0.45)


@fx("thunder", -15)
def _():
    d = 1.9
    t = T(d)
    r = Y.filt(Y.noise(len(t), "th"), "lowpass", 240, 2)
    r = r / r.std() * (1 + 0.6 * np.sin(t * 17 + np.sin(t * 7) * 2)) * np.exp(-t * 1.9) * np.minimum(1, t / 0.05)
    return seq((0, hiss(0.22, 500, 6000, "tc", 3), 0.9), (0.05, crackle(0.3, 22, 700, 5000, "tk"), 0.7), (0.03, r, 0.5))


@fx("rain", -22)
def _():
    return seq((0, hiss(1.2, 1200, 9000, "ra", 0.8, 0.35), 0.5), (0, crackle(1.2, 90, 1800, 7000, "rd") * fade(1.2, 0.3, 0.8), 0.8))


@fx("wind", -20)
def _():
    return seq((0, swish(1.1, 320, 900, "wi", 0.6, 0.4), 1), (0.25, swish(0.8, 900, 420, "wj", 0.5, 0.4), 0.6))


@fx("roar", -15)
def _():
    n = int(1.0 * SR)
    x = np.linspace(0, 1, n)
    f = 92 * (1 + 0.5 * np.sin(x * math.pi) ** 1.3)
    return echo(throat(f, "a", 0.8, 40, 0.9, 0.7, "roar", 0.15) * np.minimum(1, x / 0.08) * (1 - x) ** 0.8, 1.2, 0.35)


def step(d, lo, hi, key, *extra):
    return seq((0, hiss(d, lo, hi, key, 2.2, 0.006), 1), *extra)


fx("step_grass", -29)(lambda: step(0.09, 1400, 5600, "g"))
fx("step_tall", -26)(lambda: seq((0, swish(0.12, 1800, 4800, "tl"), 1), (0.05, hiss(0.07, 2500, 8000, "tm"), 0.5)))
fx("step_dirt", -28)(lambda: step(0.07, 350, 2200, "d", (0, Y.tom(40, 0)[:int(0.07 * SR)] * fade(0.07), 0.24)))
fx("step_stone", -27)(lambda: step(0.045, 1100, 5200, "s", (0, Y.rim(60, 0), 0.16)))
fx("step_sand", -28)(lambda: step(0.12, 900, 4200, "a"))
fx("step_snow", -26)(lambda: seq((0, crackle(0.13, 20, 1100, 5200, "sn"), 1), (0, hiss(0.11, 700, 2800, "so", 1.4, 0.02), 0.4)))
fx("step_ash", -28)(lambda: step(0.12, 500, 2400, "h"))
fx("step_wood", -26)(lambda: seq((0, Y.tom(52, 0)[:int(0.1 * SR)] * fade(0.1), 1), (0, hiss(0.03, 900, 4000, "w"), 0.4)))
fx("step_ice", -27)(lambda: step(0.05, 2600, 8800, "i", (0, Y.note("glock", 96, 0.1)[:int(0.07 * SR)] * fade(0.07), 0.3)))
fx("step_water", -24)(lambda: seq((0, swish(0.13, 700, 2200, "wa", 0.9, 0.2), 1), (0.04, sweep(420, 820, 0.06), 0.4)))


# ---------------------------------------------------------------- battles
@fx("encounter", -15)
def _():
    return echo(seq(*notes("marcato", "a3+e4 a3+e4 c4+g4 e4+b4", 0.1, 0.09, 0.9), *notes("brass", "r r r r a4+e5+a5", 0.1, 0.35, 0.8), (0.4, Y.crash(0, 0), 0.4), *notes("timpani", "a2 a2 a2 a2 a2", 0.1, 0.3, 0.7)), 0.8, 0.25)


@fx("throw", -20)
def _():
    return seq((0, swish(0.26, 700, 3600, "to", 0.6, 0.6), 1), (0.02, sweep(420, 980, 0.2), 0.14))


@fx("orb_open", -17)
def _():
    return echo(seq((0, hiss(0.03, 2500, 9000, "oo"), 0.5), *notes("vibes", "g5+d6+b6", 0.05, 0.3, 0.9), (0.02, sweep(500, 1900, 0.28, 0.6, (1, 0.3)), 0.2)), 0.9, 0.4)


@fx("orb_close", -18)
def _():
    return echo(seq((0, sweep(1800, 420, 0.24, 0.6, (1, 0.3)), 0.24), *notes("vibes", "d6+g5", 0.05, 0.2, 0.7, 0.16), (0.24, Y.rim(60, 0), 0.7)), 0.7, 0.3)


@fx("orb_land", -20)
def _():
    return seq(*notes("glock", "b5", 0.1, 0.1, 0.8), (0, Y.tom(50, 0)[:int(0.1 * SR)] * fade(0.1), 0.4))[:int(0.34 * SR)] * fade(0.34, curve=1.4)


for _i, _p in enumerate(("e5", "g5", "b5")):
    fx("orb_shake%d" % (_i + 1), -18)(lambda p=_p: seq(*notes("vibes", p, 0.1, 0.12), (0, Y.rim(60, 0), 0.5), (0.13, Y.rim(60, 0), 0.4))[:int(0.45 * SR)] * fade(0.45, curve=1.2))


@fx("caught", -16)
def _():
    return echo(seq((0, Y.rim(60, 0), 0.8), *notes("celesta", "d6 b5 d6 g6", 0.1, 0.4, 0.9, 0.05), *notes("brass", "r r g4+b4 b4+d5+g5", 0.1, 0.35, 0.6, 0.05), *notes("bells", "g5", 0.1, 0.6, 0.6, 0.36)), 1.2, 0.35)


def thump(d, f, lo, hi, key, noise=1.0, low=1.0):
    return seq((0, sweep(f * 2.2, f, d, 0.4, (1, 0.25)), low), (0, hiss(d * 0.8, lo, hi, key, 2.6, 0.001), noise))


fx("hit_weak", -20)(lambda: thump(0.12, 150, 600, 3000, "hw", 0.6, 0.6))
fx("hit", -16)(lambda: thump(0.2, 110, 500, 5000, "hi", 0.9, 0.9))
fx("hit_big", -13)(lambda: seq((0, thump(0.36, 70, 300, 6000, "hb", 1.0, 1.4), 1), (0.03, crackle(0.24, 20, 600, 5000, "hb"), 0.6)))
fx("crit", -13)(lambda: seq((0, thump(0.32, 80, 700, 9000, "cr", 1.1, 1.2), 1), *notes("glock", "e6+b6", 0.05, 0.2, 0.4), (0.05, hiss(0.25, 3000, 11000, "cs"), 0.3)))
fx("hurt", -18)(lambda: seq((0, thump(0.18, 95, 300, 2600, "hu", 0.7, 0.8), 1), (0.02, sweep(420, 200, 0.18, 0.7, (1, 0.5, 0.3)), 0.24)))
fx("miss", -22)(lambda: swish(0.24, 1300, 3400, "mi", 0.5, 0.5))
fx("dash", -20)(lambda: swish(0.22, 700, 4200, "da", 0.7, 0.35))
fx("block", -17)(lambda: seq((0, Y.note("santur", 62, 0.1)[:int(0.24 * SR)] * fade(0.24), 1), (0, Y.note("santur", 69, 0.1)[:int(0.2 * SR)] * fade(0.2), 0.7), (0, hiss(0.04, 1500, 7000, "bl"), 0.3)))
fx("shield", -17)(lambda: echo(seq(*notes("vibes", "d5+a5+e6", 0.03, 0.4, 0.8), (0, swish(0.4, 900, 2600, "sh"), 0.12)), 1.0, 0.4))


@fx("break", -14)
def _():
    k = Y.rng("glass")
    p = [(k.uniform(0, 0.24), Y.note("glock", int(k.integers(88, 106)), 0.1)[:int(0.3 * SR)] * fade(0.3), k.uniform(0.2, 0.6)) for _ in range(16)]
    return echo(seq((0, thump(0.25, 90, 1500, 11000, "br", 1.2, 0.8), 1), *p), 0.7, 0.25)


@fx("buff", -19)
def _():
    return seq(*notes("celesta", "c5 e5 g5 c6", 0.055, 0.12, 0.8), (0, sweep(300, 900, 0.3, 1, (1, 0.3), 0.8), 0.12))[:int(0.5 * SR)] * fade(0.5, curve=1)


@fx("debuff", -19)
def _():
    return seq(*notes("clarinet", "g4 eb4 c4 a3", 0.065, 0.07, 0.8), (0, sweep(700, 220, 0.34, 1, (1, 0.3), 0.8), 0.12))


@fx("status", -19)
def _():
    t = T(0.42)
    return np.sin(math.tau * np.cumsum(520 - 420 * t + 60 * np.sin(t * 70)) / SR) * fade(0.42, curve=1.0) + 0.3 * hiss(0.42, 600, 2400, "st", 1)


@fx("ability", -19)
def _():
    return echo(seq(*notes("vibes", "a4+e5 b4+f#5", 0.11, 0.3, 0.8)), 0.8, 0.4)


@fx("harmony", -18)
def _():
    return echo(seq(*notes("choir", "g4+b4+d5+g5", 0.1, 0.45, 0.7), *notes("harp", "g5 b5 d6", 0.05, 0.3, 0.5)), 1.1, 0.4)


@fx("combo", -15)
def _():
    return echo(seq(*notes("brass", "g4+d5 a4+e5 b4+d5+g5", 0.12, 0.13, 0.9), *notes("glock", "d6 e6 g6", 0.12, 0.3, 0.5), (0.24, Y.crash(0, 0), 0.35), (0.24, Y.kick(0, 0), 0.7)), 0.9, 0.3)


@fx("crescendo", -14)
def _():
    n = int(1.0 * SR)
    up = np.linspace(0, 1, n) ** 2
    ch = seq(*notes("choir", "g3+d4+g4+b4", 0.1, 1.0, 1.0))[:n] * up
    st = seq(*notes("strings", "g4+b4+d5+g5", 0.1, 1.0, 1.0))[:n] * up
    return echo(seq((0, ch, 1), (0, st, 0.8), (0.3, swish(0.7, 700, 7000, "cd", 0.8, 0.95), 0.35), (1.0, Y.crash(0, 0), 0.6), (1.0, Y.kick(0, 0), 1.0), *notes("brass", "g4+b4+d5+g5", 0.1, 0.3, 0.9, 1.0)), 1.1, 0.3)


@fx("ko", -17)
def _():
    return seq((0, sweep(620, 110, 0.5, 0.8, (1, 0.45, 0.25), 1.0), 0.5), (0.42, Y.tom(38, 0), 0.8), (0.42, hiss(0.16, 250, 1800, "ko"), 0.5))


@fx("evolve", -16)
def _():
    return echo(seq(*notes("harp", "c4 e4 g4 c5 d5 e5 g5 c6 d6 e6 g6 c7", 0.075, 0.6, 0.7), *notes("strings", "c4+g4 d4+a4 e4+b4+g5", 0.32, 0.4, 0.5), (0.2, swish(1.0, 600, 6500, "ev", 0.8, 0.9), 0.14), *notes("bells", "c6+g6", 0.1, 0.6, 0.5, 0.95)), 1.6, 0.4)


# ---------------------------------------------------------------- one sound for every type
@fx("fx_normal", -16)
def _():
    return seq((0, swish(0.16, 700, 2600, "nn", 0.6, 0.6), 0.6), (0.13, thump(0.2, 120, 500, 4000, "no", 0.8, 0.9), 1))


@fx("fx_fire", -16)
def _():
    d = 0.75
    t = T(d)
    r = Y.filt(Y.noise(len(t), "fi"), "bandpass", (120, 1500), 1)
    return seq((0, r / r.std() * (0.7 + 0.5 * np.sin(t * 60 + 2 * np.sin(t * 23))) * np.minimum(1, t / 0.08) * (1 - t / d) ** 1.4, 0.5), (0, crackle(d, 46, 1300, 7000, "fc"), 0.7), (0, swish(0.4, 500, 2600, "fs", 0.8, 0.3), 0.4))


@fx("fx_water", -16)
def _():
    return seq((0, swish(0.6, 500, 2400, "wa", 1.0, 0.25), 0.9), *[(0.04 + i * 0.05, sweep(300 + (i * 157 % 400), 800 + (i * 211 % 600), 0.08), 0.26) for i in range(9)])


@fx("fx_grass", -17)
def _():
    return seq(*[(i * 0.07, swish(0.13, 1700 + i * 350, 4600 + i * 300, "gr%d" % i, 0.5, 0.4), 0.8) for i in range(5)], *notes("pizz", "g5 d6 b5 g6", 0.09, 0.1, 0.4))


@fx("fx_volt", -16)
def _():
    d = 0.55
    t = T(d)
    k = Y.filt(Y.noise(len(t), "vo"), "lowpass", 90, 1)
    f = 900 + 700 * np.sign(np.sin(t * 190)) + k / k.std() * 260
    z = np.sign(np.sin(math.tau * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sign(np.sin(t * 330)))
    return seq((0, Y.filt(z, "bandpass", (700, 7000), 1) * (1 - t / d) ** 1.1, 0.5), (0, crackle(d, 34, 3000, 11000, "vc"), 0.9), (0, hiss(0.05, 1500, 9000, "vz"), 0.8))


@fx("fx_stone", -15)
def _():
    k = Y.rng("rocks")
    return seq(*[(k.uniform(0, 0.42), seq((0, Y.tom(int(k.integers(38, 56)), 0)[:int(0.16 * SR)] * fade(0.16), 0.9), (0, hiss(0.06, 400, 3200, "ro%d" % i), 0.7)), k.uniform(0.4, 1)) for i in range(8)])


@fx("fx_earth", -14)
def _():
    d = 0.8
    t = T(d)
    r = Y.filt(Y.noise(len(t), "ea"), "lowpass", 180, 2)
    return seq((0, r / r.std() * (0.6 + 0.4 * np.sin(t * 90)) * np.minimum(1, t / 0.06) * (1 - t / d), 0.7), (0.05, crackle(0.6, 30, 300, 2600, "ec"), 0.7), (0.0, thump(0.3, 60, 200, 1400, "eb", 0.6, 1.0), 0.9))


@fx("fx_gale", -17)
def _():
    return seq((0, swish(0.55, 500, 2800, "ga", 0.5, 0.45), 1), (0.12, swish(0.5, 1800, 700, "gb", 0.4, 0.4), 0.6), (0.05, sweep(700, 1300, 0.4, 1, (1,), 1, 0.1), 0.05))


@fx("fx_frost", -17)
def _():
    k = Y.rng("frost")
    return echo(seq((0, hiss(0.45, 4000, 11000, "fr", 1.6, 0.05), 0.4), *[(k.uniform(0, 0.36), Y.note("glock", int(k.integers(86, 103)), 0.1)[:int(0.4 * SR)] * fade(0.4), k.uniform(0.3, 0.8)) for _ in range(12)]), 0.9, 0.35)


@fx("fx_bug", -18)
def _():
    d = 0.5
    t = T(d)
    f = 210 + 60 * np.sin(t * 24)
    ph = np.cumsum(f) / SR
    return Y.filt(sum(np.sin(math.tau * ph * h) / h ** 0.4 for h in range(1, 22)), "bandpass", (900, 5000), 1) * (0.55 + 0.45 * np.sin(t * 260)) * np.sin(np.pi * t / d) ** 0.6


@fx("fx_toxic", -17)
def _():
    k = Y.rng("toxic")
    return seq((0, hiss(0.6, 300, 1500, "tx", 1.0, 0.1), 0.35), *[(k.uniform(0, 0.45), sweep(k.uniform(140, 330), k.uniform(380, 760), k.uniform(0.06, 0.13), 1.6, (1, 0.4)), k.uniform(0.5, 1)) for _ in range(13)])


@fx("fx_brawl", -14)
def _():
    return seq((0, swish(0.08, 900, 2600, "b0"), 0.4), (0.06, thump(0.14, 130, 600, 4200, "b1", 0.9, 0.9), 0.8), (0.2, thump(0.24, 85, 400, 5200, "b2", 1.0, 1.2), 1.1))


@fx("fx_metal", -16)
def _():
    return echo(seq((0, hiss(0.03, 2000, 9000, "mt"), 0.6), *[(0, Y.ring(m, 0.5, [(1, 1, 0.9), (1.51, 0.7, 0.7), (2.77, 0.6, 0.5), (4.18, 0.4, 0.35), (6.3, 0.3, 0.2)], 0.3, 0.001, "me", 0.2), v) for m, v in ((69, 0.5), (76, 0.35))]), 0.7, 0.25)


@fx("fx_shade", -16)
def _():
    n = int(0.6 * SR)
    x = np.linspace(0, 1, n)
    v = throat(150 - 60 * x, "u", 0.8, 20, 0.5, 0.5, "sh") * x ** 1.5 * (1 - x) ** 0.25
    return echo(seq((0, v, 0.6), (0, swish(0.6, 2200, 300, "sd", 0.7, 0.85), 0.6)), 0.8, 0.3)


@fx("fx_mystic", -17)
def _():
    t = T(0.65)
    w = sum(np.sin(math.tau * f * t + 3 * np.sin(math.tau * r * t)) for f, r in ((523, 6), (784, 7), (1175, 8.5)))
    return echo(w * np.sin(np.pi * t / 0.65) * 0.4 + seq(*notes("celesta", "c6 g6 d7", 0.1, 0.2, 0.4), d=0.65)[:len(t)], 1.0, 0.4)


@fx("fx_spirit", -17)
def _():
    n = int(0.75 * SR)
    x = np.linspace(0, 1, n)
    return echo(sum(throat(f * (1 + 0.05 * np.sin(x * 32 + i)) * (1 + 0.3 * x), "ou"[i % 2], 1.1, 12, 0, 0.8, "sp%d" % i) for i, f in enumerate((262, 330, 394))) * np.sin(np.pi * x) * 0.4, 1.3, 0.5)


@fx("fx_drake", -14)
def _():
    n = int(0.7 * SR)
    x = np.linspace(0, 1, n)
    return seq((0, throat(120 * (1 + 0.6 * np.sin(x * math.pi)), "a", 0.9, 34, 0.9, 0.7, "dr", 0.15) * np.minimum(1, x / 0.06) * (1 - x), 1.0), (0, swish(0.5, 300, 1800, "dw", 0.9, 0.3), 0.4))


# ---------------------------------------------------------------- voices
def talk(i):
    """Short syllables of people; the player hears them while a text appears."""
    vowel, hz = (("a", 196), ("e", 232), ("o", 150), ("i", 300), ("u", 262), ("a", 340), ("o", 118), ("e", 392))[i]
    n = int(0.085 * SR)
    x = np.linspace(0, 1, n)
    return throat(hz * (1.06 - 0.1 * x), vowel, 1.0 + (hz - 200) / 900, 20, breath=0.08, key="v%d" % i) * np.minimum(1, x / 0.12) * (1 - x) ** 0.9


THROAT = {"bird": "whistle", "moth": "whistle", "flyer": "whistle", "bug": "buzz", "crab": "buzz", "wisp": "glass", "star": "glass", "jelly": "glass", "doll": "glass", "mech": "metal", "golem": "metal",
          "blob": "bubble", "frog": "bubble", "snail": "bubble", "fish": "bubble", "worm": "bubble", "plant": "reed"}


def cry(name, s, stage, legend):
    k = Y.rng("cry", name)
    look = s["look"]
    size = look.get("size", 1.0)
    kind = THROAT.get(look.get("plan"), "voice")
    syl = re.findall(r"([^aeiouy]*)([aeiouy]+)", name.lower())[:4]
    f0 = {"voice": 420, "whistle": 1250, "buzz": 260, "glass": 640, "metal": 210, "bubble": 330, "reed": 470}[kind] * (0.62 / size) ** (1.7 if kind != "metal" else 1.2) * k.uniform(0.86, 1.18)
    d = (0.105 + 0.075 * size) * (1.25 if stage else 1.0) * k.uniform(0.9, 1.12)
    scale = (0.8 / size) ** 0.55
    rough = max(0.0, size - 0.78) * 1.5 + (0.25 if look.get("eyes") == "fierce" else 0.0)
    tune = k.permutation([0, 2, 4, 7, 9])[:len(syl)]                     # the pitches of its little song
    if len(syl) > 1:
        tune[-1] = max(tune[:-1].min() - 3, -5) if k.random() < 0.6 else tune.max() + 3
    parts, t = [], 0.0
    for i, (con, vow) in enumerate(syl):
        last = i == len(syl) - 1
        n = int(d * (1.75 if last else 1.0) * k.uniform(0.9, 1.1) * SR)
        x = np.linspace(0, 1, n)
        p = f0 * 2 ** (tune[i] / 12) * (1 + k.uniform(0.05, 0.24) * np.sin(x * math.pi) - k.uniform(0.02, 0.22) * x ** 2)
        v = {"y": "i"}.get(vow[0], vow[0])
        e = np.minimum(1, x / 0.09) * (1 - x) ** (0.7 if last else 0.5)
        if con[-1:] in "ptkbdgc" and con:
            parts.append((max(0, t - 0.004), hiss(0.022, 900 * scale, 5200 * scale, name + str(i)), 0.3))
        elif con[-1:] in "sfzhxv" and con:
            parts.append((max(0, t - 0.03), hiss(0.075, 2400, 9000, name + str(i), 1.2, 0.02), 0.2))
        if kind == "voice":
            y = throat(p, v, scale, 28, min(0.85, rough), 0.1 + rough * 0.25, name)
        elif kind == "whistle":
            r = k.uniform(22, 38)
            p = p * (1 + 0.075 * np.sin(math.tau * r * x * n / SR) * (x > 0.25 if last else 0.4))
            ph = np.cumsum(p) / SR
            y = np.sin(math.tau * ph) + 0.22 * np.sin(math.tau * ph * 2) + 0.1 * np.sin(math.tau * ph * 3) + rough * 0.6 * throat(p * 0.5, v, scale * 1.3, 16, 0.4, 0.2, name)
        elif kind == "buzz":
            y = throat(p, v, scale * 1.25, 30, 0.3, 0.2, name, 0.1) * (0.5 + 0.5 * np.sin(math.tau * k.uniform(34, 58) * x * n / SR))
        elif kind == "glass":
            ph = np.cumsum(p) / SR
            y = np.sin(math.tau * ph + 1.6 * (1 - x) * np.sin(math.tau * ph * 2.76)) + 0.5 * np.sin(math.tau * ph * 1.5 + np.sin(math.tau * 6 * x)) + 0.3 * throat(p, "u", 1.3, 10, 0, 0.5, name)
        elif kind == "metal":
            ph = np.cumsum(p) / SR
            y = (throat(p, v, scale * 0.9, 26, 0.5, 0.1, name, 0.2)) * (0.6 + 0.4 * np.sin(math.tau * ph * 1.41)) + 0.5 * np.sin(math.tau * ph * 2.77) * (1 - x) ** 3
        elif kind == "bubble":
            p = p * (0.72 + 0.62 * x ** 1.5)
            ph = np.cumsum(p) / SR
            y = np.sin(math.tau * ph) + 0.4 * np.sin(math.tau * ph * 2) + 0.5 * throat(p, "o", scale, 12, rough, 0.05, name)
        else:
            y = throat(p, v, scale * 1.1, 14, 0, 0.35, name, 0.9)
        parts.append((t, y / (np.abs(y).max() + 1e-9) * e, 1.0 if last or i == 0 else 0.8))
        t += n / SR * (0.93 if k.random() < 0.7 else 1.12)
    out = seq(*parts)
    if legend:
        out = echo(seq((0, out, 1), *notes("choir", ("g3+d4", "d4+g4", "b3+g4")[k.integers(3)], 0.1, 0.5, 0.5), *notes("bells", "g5+d6", 0.1, 0.5, 0.25)), 1.8, 0.6)
    return echo(out, 0.5, 0.14)


# ---------------------------------------------------------------- the pack
def level(x, db):
    w = int(0.03 * SR)
    p = math.sqrt(max(np.mean(x[i:i + w] ** 2) for i in range(0, max(1, len(x) - w), w // 2)) + 1e-12)
    x = x * 10 ** (db / 20) / p
    return np.tanh(x * 1.05) * 0.95


def pack(x):
    """22 kHz, 8 bit on a logarithmic scale (the sound library reads this by itself)."""
    x = resample_poly(np.asarray(x, float), 441, 640)
    x = x[:np.nonzero(np.abs(x) > 0.012)[0][-1] + 1][:int(2.6 * RATE)]       # the rest of the echo is below the music anyway
    m = min(len(x) // 3, int(0.12 * RATE))
    x[-m:] *= np.linspace(1, 0, m)
    v = np.clip(x * 32767, -32635, 32635)
    a = np.abs(v).astype(int) + 132
    e = np.clip(np.floor(np.log2(a)).astype(int) - 7, 0, 7)
    u = ~((v < 0) * 128 | e << 4 | (a >> (e + 3)) & 15) & 255
    return u.astype(np.uint8).tobytes()


def main():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    from wildlings.data.species import LEGENDARY, SPECIES
    old = {e[-1] for s in SPECIES.values() for e in s["evo"]}
    sounds = {n: level(f(), db) for n, (f, db) in FX.items()}
    sounds.update({"voice:%d" % i: level(talk(i), -21) for i in range(8)})
    sounds.update({"cry:" + n: level(cry(n, s, n in old, n in LEGENDARY), -15) for n, s in SPECIES.items()})
    head, blob = {}, b""
    for n, x in sounds.items():
        z = zlib.compress(pack(x), 9)
        head[n] = [len(blob), len(z)]
        blob += z
    j = json.dumps(head, separators=(",", ":")).encode()
    with open(os.path.join(ROOT, "wildlings", "assets", "sounds.bin"), "wb") as f:
        f.write(b"WLA1" + struct.pack("<I", len(j)) + j + blob)
    print("%d sounds, %.2f MB, of which the calls %.2f MB" % (len(sounds), (len(j) + len(blob)) / 1e6, sum(v[1] for k, v in head.items() if k[:4] == "cry:") / 1e6))
    return sounds


if __name__ == "__main__":
    main()
