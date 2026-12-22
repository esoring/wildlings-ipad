"""Composes and bakes the music of Lirien.   python tools/gen_music.py [piece ...]

Every piece is written down as chords, melodies and patterns; tools/synth.py plays them. A melody is a text:
"d5 b4- a4. g4' r | ..." has notes of one unit; - makes a note one unit longer, . half as long again, ' half as long; r is a rest.
The Song of Lirien (SONG_A, SONG_B) starts with the eight notes of the music box, and bits of it are hidden in many pieces.
"""
import math
import os
import re
import subprocess
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth as Y  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wildlings", "assets", "music")
STEP = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
KINDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "dim": (0, 3, 6), "m7b5": (0, 3, 6, 10), "sus4": (0, 5, 7), "sus2": (0, 2, 7),
         "7sus4": (0, 5, 7, 10), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "9": (0, 4, 7, 10, 2), "maj9": (0, 4, 7, 11, 2), "m9": (0, 3, 7, 10, 2), "add9": (0, 4, 7, 2), "madd9": (0, 3, 7, 2), "5": (0, 7)}


def pitch(s):
    m = re.fullmatch(r"([a-g])([#b]?)(\d)", s)
    return STEP[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


class Chord:
    def __init__(self, s):
        m = re.fullmatch(r"([A-G])([#b]?)([a-z0-9]*)(?:/([A-G])([#b]?))?", s)
        self.root = (STEP[m[1].lower()] + {"#": 1, "b": -1, "": 0}[m[2]]) % 12
        self.steps = KINDS[m[3]]
        self.pcs = [(self.root + i) % 12 for i in self.steps]
        self.low = (STEP[m[4].lower()] + {"#": 1, "b": -1, "": 0}[m[5]]) % 12 if m[4] else self.root

    def up(self, lo):
        """Chord notes from lo upwards."""
        return [n for n in range(lo, lo + 50) if n % 12 in self.pcs]

    def close(self, n, centre):
        """n different notes around a centre: chords change with small steps."""
        pcs = list(self.pcs)
        for drop in (7, 0):
            if len(pcs) > n:
                pcs.remove((self.root + drop) % 12) if (self.root + drop) % 12 in pcs else None
        notes = sorted(centre - 6 + (pc - centre + 6) % 12 for pc in pcs[:n])
        return notes if len(notes) >= n else sorted(notes + [notes[0] + 12])

    def degree(self, c, lo):
        """A bass note: 1 is the lowest note of the chord, 3 5 6 7 8 lie above it."""
        r = lo + (self.low - lo) % 12
        if c == "1":
            return r
        if c == "8":
            return r + 12
        root = lo + (self.root - lo) % 12
        third = self.steps[1] if len(self.steps) > 2 else 7
        return root + {"3": third, "5": 6 if 6 in self.steps else 7, "6": 9, "7": 10 if 11 not in self.steps else 11, "2": 2, "4": 5}[c]


class Piece:
    def __init__(self, name, bpm, bar=4, swing=0.5, room=(1.6, 5000), wet=0.9, level=-18.0, shift=0):
        self.name, self.bpm, self.bar, self.swing, self.room, self.wet, self.level, self.shift = name, bpm, bar, swing, room, wet, level, shift
        self.t, self.ev, self.warn = 0.0, [], []

    def add(self, inst, m, t, d, v, pan=None):
        if inst not in Y.DRUMS:
            m += self.shift
        self.ev.append((inst, int(m), t, d, v, pan))

    def play(self, chords, *parts, v=1.0):
        bars = []
        for b, txt in enumerate(chords.split("|")):
            cs = txt.split()
            for i, c in enumerate(cs):
                bars.append((self.t + (b + i / len(cs)) * self.bar, self.bar / len(cs), Chord(c)))
        n = chords.count("|") + 1
        first = len(self.ev)
        for part in parts:
            part(self, self.t, n, bars)
        if v != 1.0:
            self.ev[first:] = [e[:4] + (e[4] * v,) + e[5:] for e in self.ev[first:]]
        self.t += n * self.bar

    @staticmethod
    def chord_at(bars, t):
        return next(c for s, d, c in reversed(bars) if s <= t + 1e-6)

    def seconds(self, t):
        b = math.floor(t + 1e-9)
        f = t - b
        w = self.swing
        f = f * 2 * w if f < 0.5 else w + (f - 0.5) * 2 * (1 - w)
        return (b + f) * 60 / self.bpm

    def render(self):
        n = int(round(self.seconds(self.t) * Y.SR))
        extra = int((self.room[0] * 1.2 + 3) * Y.SR)
        dry, wet = np.zeros((n + extra, 2)), np.zeros((n + extra, 2))
        k = Y.rng(self.name)
        for inst, m, t, d, v, pan in self.ev:
            _, gain, send, place = Y.BAND[inst]
            x = Y.note(inst, m, round(self.seconds(t + d) - self.seconds(t), 2))
            i = max(0, int((self.seconds(t) + k.normal(0, 0.0016 if inst in Y.DRUMS else 0.0035)) * Y.SR))
            g = gain * v * k.uniform(0.95, 1.05)
            a = ((place if pan is None else pan) + 1) * math.pi / 4
            if x.ndim == 1:
                x = np.stack([x * math.cos(a), x * math.sin(a)], 1) * 1.25
            x = x[:n + extra - i] * g
            dry[i:i + len(x)] += x
            wet[i:i + len(x)] += x * send
        out = dry + Y.reverb(wet, *self.room)[:n + extra] * self.wet * 0.62
        out[:extra] += out[n:n + extra]                      # what is still ringing at the end goes into the beginning: an endless loop
        return Y.finish(out[:n], self.level)


# ---------------------------------------------------------------- what a player can do
def read(text, unit):
    """Bars of (pitch or None, start, length) in beats."""
    out = []
    for bar in text.split("|"):
        x, row = 0.0, []
        for tok in bar.split():
            m = re.fullmatch(r"([a-g][#b]?\d|r)(-*)(\.?)('*)", tok)
            assert m, (text[:30], tok)
            d = (1 + len(m[2])) * unit * (1.5 if m[3] else 1) * 0.5 ** len(m[4])
            row.append((None if m[1] == "r" else pitch(m[1]), x, d))
            x += d
        out.append((row, x))
    return out


def lead(inst, text, v=1.0, unit=0.5, oct=0, pan=None, legato=0.97, second=None, sv=0.6):
    """A melody. second: an instrument that sings a chord note below the longer notes."""
    def go(p, t0, n, bars):
        rows = read(text, unit)
        assert len(rows) == n, (p.name, inst, "bars", len(rows), n)
        for b, (row, x) in enumerate(rows):
            assert abs(x - p.bar) < 1e-6, (p.name, inst, "bar %d has %.2f beats" % (b + 1, x), text.split("|")[b])
            arch = 0.9 + 0.1 * math.sin(math.pi * ((b % 4) + 0.5) / 4)
            for m, s, d in row:
                if m is None:
                    continue
                t = t0 + b * p.bar + s
                ch = p.chord_at(bars, t)
                if (d >= 1 or s == 0) and m % 12 not in ch.pcs and any((m - c) % 12 == 1 for c in ch.pcs):
                    p.warn.append("%s bar %d: %s over %s" % (inst, b + 1, text.split("|")[b].strip(), ch.pcs))
                p.add(inst, m + 12 * oct, t, d * legato, v * arch * (1.05 if s == 0 else 1.0), pan)
                if second and d >= 0.5:
                    lower = [q for q in range(m - 9, m - 2) if q % 12 in ch.pcs]
                    if lower:
                        p.add(second, lower[-1] + 12 * oct, t, d * legato, v * arch * sv, None if pan is None else -pan)
    return go


def grid(p, t0, n, text):
    """(time, length, sign) of a pattern; - makes a sign longer; | separates bars, which are repeated in turn."""
    pats = [q.strip().replace(" ", "") for q in text.split("|")]
    for b in range(n):
        q = pats[b % len(pats)]
        u = p.bar / len(q)
        for i, c in enumerate(q):
            if c not in ".-":
                k = i + 1
                while k < len(q) and q[k] == "-":
                    k += 1
                yield t0 + b * p.bar + i * u, (k - i) * u, c


def arp(inst, pat, v=0.6, lo=55, hold=1.0, pan=None):
    """Broken chords: digits count the chord notes from lo upwards."""
    def go(p, t0, n, bars):
        for t, d, c in grid(p, t0, n, pat):
            up = p.chord_at(bars, t).up(lo)
            p.add(inst, up[int(c, 16)], t, max(d, hold), v * (1.12 if (t - t0) % p.bar == 0 else 0.92), pan)
    return go


def comp(inst, pat, v=0.5, n=3, c=62, ln=0.9, roll=0.0, pan=None):
    """Chords struck in a rhythm: X loud, x normal, o soft. roll: seconds between the strings."""
    def go(p, t0, bars_n, bars):
        for t, d, s in grid(p, t0, bars_n, pat):
            for i, m in enumerate(p.chord_at(bars, t).close(n, c)):
                p.add(inst, m, t + i * roll * p.bpm / 60, d * ln, v * {"X": 1.2, "x": 1.0, "o": 0.66}[s], pan)
    return go


def pad(inst, v=0.5, n=3, c=60, pan=None):
    def go(p, t0, _, bars):
        for t, d, ch in bars:
            for m in ch.close(n, c):
                p.add(inst, m, t, d * 0.99, v, pan)
    return go


def bass(inst, pat="1---", v=0.8, lo=33, ln=0.92):
    def go(p, t0, n, bars):
        for t, d, c in grid(p, t0, n, pat):
            p.add(inst, p.chord_at(bars, t).degree(c, lo), t, d * ln, v)
    return go


def walk(inst="upright", v=0.8, lo=33):
    """A walking bass: chord notes on the strong beats, a neighbour of the next root before the change."""
    def go(p, t0, n, bars):
        for i, (t, d, ch) in enumerate(bars):
            nxt = bars[(i + 1) % len(bars)][2].degree("1", lo)
            r = ch.degree("1", lo)
            line = [r, ch.degree("3", lo), ch.degree("5", lo), nxt + (1 if nxt <= ch.degree("5", lo) else -1)][:int(d)] if d >= 4 else [r, nxt + (1 if nxt <= r else -1)]
            for k, m in enumerate(line):
                p.add(inst, m, t + k, 0.92, v * (1.05 if k % 2 == 0 else 0.92))
    return go


def kit(v=1.0, **lines):
    """Drums: every line is a pattern; X loud, x normal, o soft; h is the high, l the low variant."""
    def go(p, t0, n, bars):
        for inst, pat in lines.items():
            for t, d, s in grid(p, t0, n, pat):
                m = {"h": 76, "l": 48, "H": 76, "L": 48}.get(s, 60)
                if inst in ("timpani", "tom"):
                    m = {"1": 41, "5": 36}.get(s, {"h": 50, "l": 41}.get(s, 45)) if inst == "tom" else p.chord_at(bars, t).degree(s if s in "15" else "1", 38) + p.shift
                p.add(inst, m, t, 0.2, v * {"X": 1.25, "o": 0.6, "H": 1.2, "L": 1.2}.get(s, 1.0) * (0.93 + 0.07 * ((t - t0) % p.bar == 0)))
    return go


def hit(inst, m, at, d=1.0, v=1.0):
    """A single note, at beats after the start of the section."""
    def go(p, t0, n, bars):
        p.add(inst, m, t0 + at, d, v)
    return go


# ---------------------------------------------------------------- the pieces
PIECES = {}


def piece(name, bpm, **kw):
    def deco(f):
        def make():
            p = Piece(name, bpm, **kw)
            f(p)
            return p
        PIECES[name] = make
        return f
    return deco


SONG_A = "d5 b4 a4 g4 | b4 d5 g4 a4 | b4. c5' d5 g5 | f#5 e5 d5- | d5 b4 a4 g4 | b4 d5 e5 g5 | a5. g5' e5 c5 | d5---"
SONG_B = "e5. d5' c5 e5 | d5. c5' b4 d5 | c5. b4' a4 c5 | b4 a4 g4 f#4 | d5 b4 a4 g4 | b4 d5 g5 f#5 | e5 d5 a4 b4 | g4---"
CHORDS_A = "G | Em7 | Cmaj7 | D | G/B | Em7 | Am7 | D7sus4 D7"
CHORDS_B = "C | G/B | Am7 | D7 | Em7 | Cmaj7 | D7 | G"
# the same song as a waltz, two bars for one
WALTZ_A = "d5- b4 | a4- g4 | b4- d5 | g4- a4 | b4- c5 | d5- g5 | f#5- e5 | d5-- | d5- b4 | a4- g4 | b4- d5 | e5- g5 | a5- g5 | e5- c5 | d5-- | r--"
WALTZ_CA = "G | G | Em7 | Em7 | Cmaj7 | C | D | D | G/B | G/B | Em7 | Em7 | Am7 | Am7 | D7sus4 | D7"
WALTZ_B = "e5- d5 | c5- e5 | d5- c5 | b4- d5 | c5- b4 | a4- c5 | b4- a4 | g4- f#4 | d5- b4 | a4- g4 | b4- d5 | g5- f#5 | e5- d5 | a4- b4 | g4-- | r--"
WALTZ_CB = "C | C | G/B | G/B | Am7 | Am7 | D7 | D7 | Em7 | Em7 | Cmaj7 | Cmaj7 | D7 | D7 | G | G"


@piece("title", 78, room=(2.8, 4500), wet=1.1, level=-19)
def _(p):
    p.play("G | G/B | Cadd9 | D7sus4", lead("musicbox", "d5 b4 a4 g4 | b4 d5 g4 a4 | r--- | r---", 1.0, 1, 1), arp("harp", "........ | ........ | 01234567 | 76543210", 0.6, 48, 1.5), pad("warm", 0.7, 3, 55))
    p.play(CHORDS_A, lead("flute", SONG_A, 1.0, 1), arp("harp", "02432343", 0.62, 43, 1.2), pad("warm", 0.8, 3, 55), bass("upright", "1-------", 0.6))
    p.play(CHORDS_A, lead("horn", SONG_A, 1.0, 1), lead("strings", SONG_A, 0.75, 1, 1), pad("choir", 0.62, 4, 62), arp("harp", "0243546576453423", 0.6, 43, 1.0), bass("tuba", "1---5---", 0.6), bass("upright", "1---5---", 0.7), kit(0.8, timpani="1.......|1...5...", triangle="....x..."))
    p.play(CHORDS_B, lead("strings", SONG_B, 0.95, 1, 1), lead("flute", SONG_B, 0.6, 1, 1), lead("horn", "g4--- | d4--- | e4--- | f#4--- | g4--- | e4--- | f#4- c5- | b4---", 0.8, 1), pad("choir", 0.5, 4, 60), arp("harp", "02432343", 0.6, 43, 1.0), bass("upright", "1---5---", 0.8), kit(0.7, timpani="1......."))
    p.play("G | Cadd9 | G | D7sus4", lead("musicbox", "d5 b4 a4 g4 | b4 d5 g4 a4 | d5 b4 a4 g4 | b4 d5 g4 a4", 0.9, 1, 1), pad("warm", 0.7, 3, 55), arp("harp", "0-2-4-2-", 0.5, 43, 2.0))


@piece("prelude", 128, bar=3, room=(1.4, 5000))
def _(p):
    ca = "F | F/A | Bb | C7 | Dm | Bb | Gm7 | C7 | F | F/A | Bb | Bdim | F/C | C7 | F | F"
    a = "c5- a4 | f4- a4 | d5- c5 | bb4-- | a4- f4 | d4- f4 | g4- a4 | g4-- | c5- a4 | f4- a4 | d5- e5 | f5-- | a5- f5 | e5- g4 | f4-- | r--"
    gt = comp("guitar", ".xx", 0.55, 3, 60, 0.8, 0.012)
    p.play(ca, lead("clarinet", a, 0.95, 1), gt, bass("upright", "1--", 0.8), arp("celesta", "...|...|...|.45|...|...|...|.54", 0.4, 60))
    p.shift = -2
    p.play(WALTZ_CA, lead("flute", WALTZ_A, 0.95, 1), gt, bass("upright", "1--|5--", 0.8), arp("harp", "0-2|4-2", 0.5, 50, 1.5), pad("warm", 0.5, 3, 57))
    p.shift = 0
    p.play(ca, lead("fiddle", a, 0.8, 1, 1), lead("clarinet", a, 0.7, 1, second="clarinet"), gt, bass("upright", "1-5", 0.8), arp("glock", "...|.4.|...|.45|...|.4.|...|.54", 0.4, 72), kit(0.6, shaker="x.o.o.", triangle="x..|..."))


@piece("ariamere", 98, room=(1.9, 5000))
def _(p):
    ca = "D | A/C# | Bm7 | F#m | G | D/F# | Em7 | A7"
    a = "a4-- d5 f#5--- | e5-- c#5 a4--- | d5-- e5 f#5- a5- | f#5-- e5 c#5--- | b4-- c#5 d5- g5- | f#5-- e5 d5--- | e5- f#5- g5- b5- | a5--- g5- e5-"
    a2 = "a4-- d5 f#5--- | e5-- c#5 a4--- | d5-- e5 f#5- a5- | f#5-- e5 c#5--- | b4-- c#5 d5- g5- | f#5-- e5 d5--- | e5- g5- f#5- e5- | d5-------"
    ca2 = "D | A/C# | Bm7 | F#m | G | D/F# | Em7 A7 | D"
    b = "f#5- b5- a5- f#5- | a5-- f#5 c#5--- | e5- f#5- g5- d5- | f#5------- | g5- f#5- e5- b4- | a#4-- c#5 e5--- | d5-- c#5 b4- d5- | d5- b4- c#5- e5-"
    cb = "Bm | F#m/A | G | D/F# | Em7 | F#7 | Bm7 | E7 A7"
    pn = arp("piano", "0-2-4-2-3-2-4-2-", 0.5, 45, 1.0)
    p.play(ca, lead("fiddle", a, 0.9), pn, bass("upright", "1---5---", 0.7), pad("warm", 0.5, 3, 57))
    p.play(ca2, lead("fiddle", a2, 0.85, second="flute"), pn, bass("upright", "1---5---", 0.75), pad("strings", 0.45, 3, 57), arp("harp", "........|....4567|........|....7654", 0.4, 57))
    p.play(cb, lead("flute", b, 0.95), arp("harp", "02432343", 0.6, 45, 1.0), pad("strings", 0.55, 3, 59), bass("upright", "1---1-5-", 0.75))
    p.play(ca2, lead("strings", a2, 0.8), lead("flute", a2, 0.5, oct=1), pn, bass("upright", "1---5---", 0.8), pad("horn", 0.3, 2, 57), kit(0.5, triangle="x.......", brush="..o...o."))


@piece("meadowsong", 132, room=(1.1, 5500))
def _(p):
    ca = "G | G | C | D | G | Em | Am D | G"
    a = "g4 b4 d5 b4 g5- d5- | b4 d5 g5 d5 b4- g4- | c5 e5 g5 e5 c5- e5- | d5 f#5 a5 f#5 d5--- | g5 f#5 g5 d5 b4- d5- | e5 d5 e5 b4 g4- b4- | c5 b4 c5 e5 d5 c5 b4 a4 | g4- b4- g4---"
    cb = "C | G | Am | D | C | G/B | Am7 D7 | G"
    b = "e5-- f#5 g5- e5- | d5-- b4 g4--- | c5-- d5 e5- c5- | a4- d5- f#5--- | g5-- e5 c5- e5- | d5-- g5 b5--- | a5- g5- f#5 e5 d5 c5 | b4- a4- g4---"
    gt = comp("guitar", ".x.x.x.x", 0.5, 3, 62, 0.5, 0.008)
    bs = bass("upright", "1-5-1-5-", 0.8)
    dr = kit(0.8, clap="..x...x.", tamb="x.xox.xo", kick="x...x...")
    p.play(ca, lead("fiddle", a, 1.0), gt, bs, kit(0.6, tamb="x.xox.xo"))
    p.play(ca, lead("fiddle", a, 0.9), lead("whistle", a, 0.6, oct=1), gt, bs, dr)
    p.play(cb, lead("accordion", b, 0.95, second="accordion"), gt, bs, kit(0.6, tamb="x.xox.xo"))
    p.play(cb, lead("accordion", b, 0.8), lead("fiddle", b, 0.7, second="fiddle"), gt, bs, dr)
    p.play(ca, lead("fiddle", a, 0.9), lead("accordion", a, 0.6), lead("whistle", a, 0.55, oct=1), gt, bs, dr)


@piece("chorus", 222, bar=6, room=(1.3, 5000))
def _(p):
    ca = "Dm | C | Bb | A7 | Dm | F/C | Gm A7 | Dm"
    a = "d5- a4 f4- a4 | c5- g4 e4- g4 | d5- e5 f5- d5 | e5- c#5 a4-- | a5- f5 d5- f5 | g5- f5 c5- a4 | bb4- d5 c#5- e5 | d5-----"
    cb = "F | C | Dm | Bb | F | C | Gm7 | A7"
    b = "f5- a5 c6- a5 | g5- e5 c5-- | f5- g5 a5- f5 | d5- f5 bb5-- | a5- g5 f5- c5 | e5- g5 c5-- | d5- f5 g5- bb5 | a5- g5 e5- c#5"
    oom = [bass("tuba", "1--5--", 0.6, 34), comp("guitar", "..x..x", 0.55, 3, 60, 0.7, 0.01)]
    p.play(ca, lead("accordion", a, 0.95, 1), *oom)
    p.play(ca, lead("accordion", a, 0.85, 1, second="accordion"), lead("whistle", a, 0.5, 1, 1), *oom, kit(0.7, frame="l..h.h", tamb="...x.."))
    p.play(cb, lead("fiddle", b, 0.9, 1), pad("accordion", 0.4, 3, 57), *oom, kit(0.7, frame="l..h.h", tamb="...x..", clap="...x.."))
    p.play(cb, lead("fiddle", b, 0.8, 1, second="fiddle"), lead("horn", b, 0.6, 1, -1), pad("accordion", 0.4, 3, 57), *oom, kit(0.7, frame="l..h.h", tamb="...x..", clap="...x.."))


@piece("embersong", 84, room=(1.8, 4500))
def _(p):
    ca = "Em | Em7 | C | D | Em | Bm7 | Cmaj7 | D"
    a = "e5--- g5- a5- | b5--- a5- g5- | a5-- g5 e5--- | d5-- e5 d5- a4- | b4--- d5- e5- | d5-- e5 b4--- | g4- a4- c5- e5- | d5-------"
    cb = "Am7 | Em | Am7 | Em7 | C | G/B | Am7 | B7sus4"
    b = "c5- e5- g5- e5- | b4-- d5 e5--- | a5- g5- e5- c5- | b4--- e5--- | g5-- a5 g5- e5- | d5-- e5 d5- b4- | c5- b4- a4- c5- | b4-------"
    k = arp("koto", "0..2.3.4|0..4.3.2", 0.7, 52, 1.0)
    dr = kit(0.7, frame="l.....h.|l..l..h.", block="....h...|......h.")
    p.play(ca, lead("whistle", a, 0.85), k, bass("upright", "1-----5-", 0.7), pad("warm", 0.5, 2, 52))
    p.play(ca, lead("whistle", a, 0.8), lead("koto", a, 0.6), k, bass("upright", "1--1--5-", 0.75), dr, arp("marimba", "0.2.3.2.4.2.3.2.", 0.5, 52))
    p.play(cb, lead("clarinet", b, 0.8), k, arp("marimba", "0.2.3.2.4.2.3.2.", 0.5, 52), pad("strings", 0.42, 3, 57), bass("upright", "1--1--5-", 0.75), dr)
    p.play(ca, lead("strings", a, 0.7), lead("whistle", a, 0.6), k, bass("upright", "1--1--5-", 0.75), pad("hum", 0.4, 3, 57), dr)


@piece("rondo", 114, room=(1.3, 5500))
def _(p):
    ca = "C | G7/B | Am | Em | F | C/E | Dm7 | G7"
    a = "g5 e5 c5 e5 g5- e5- | f5 d5 b4 d5 f5- d5- | e5 c5 a4 c5 e5- c5- | d5- b4- g4--- | a4 c5 f5 c5 a5- f5- | g5 e5 c5 e5 g5- c6- | a5- f5- d5- f5- | d5- b4- g4---"
    ca2 = "C | G7/B | Am | Em | F | C/E | Dm7 G7 | C"
    a2 = "g5 e5 c5 e5 g5- e5- | f5 d5 b4 d5 f5- d5- | e5 c5 a4 c5 e5- c5- | d5- b4- g4--- | a4 c5 f5 c5 a5- f5- | g5 e5 c5 e5 g5- c6- | a5 f5 d5 f5 b4 d5 g5 f5 | e5- g5- c5---"
    b = "a4- c5- e5--- | d5- b4- g#4--- | c5- e5- a5--- | f#5- a5- c5--- | b4- d5- g5--- | a5-- g5 f#5- d5- | g5- f5- d5- b4- | g4- a4- b4- d5-"
    cb = "Am | E7 | Am | D7 | G | D7/F# | G7 | G7"
    t = kit(0.8, tick="h.l.h.l.")
    pz = comp("pizz", "..x...x.", 0.6, 3, 62, 0.5)
    p.play(ca, lead("musicbox", a, 0.95), pz, bass("pizz", "1---5---", 0.8, 40), t)
    p.play(ca2, lead("clarinet", a2, 0.85), lead("glock", a2, 0.4), pz, bass("upright", "1---5---", 0.8), t, kit(0.6, triangle="....x..."))
    p.play(cb, lead("bassoon", b, 0.95, oct=-1), comp("pizz", ".x.x.x.x", 0.5, 3, 64, 0.5), bass("upright", "1---5---", 0.8), t, kit(0.6, block="..h...hh"))
    p.play(ca2, lead("flute", a2, 0.8, second="clarinet"), lead("musicbox", a2, 0.6), pz, bass("upright", "1-5-1-5-", 0.8), t, kit(0.7, rim="..x...x.", triangle="....x..."))


@piece("canticle", 90, room=(2.0, 4200))
def _(p):
    ca = "D | D | Eb | D | Gm | D | Cm | D"
    a = "d5- eb5 f#5 g5- f#5- | eb5- d5--- r- | g5- a5 bb5 g5--- | f#5 eb5 d5----- | bb5- a5- g5--- | a5- f#5- d5--- | eb5- g5- eb5- c5- | d5-------"
    cb = "Gm | F | Eb | D | Gm | F | Eb | D"
    b = "d5-- bb4 g4- bb4- | c5-- a4 f4- a4- | bb4-- g4 eb4- g4- | a4- f#4- d4--- | g5-- f5 d5- bb4- | a5-- g5 f5- c5- | g5- f5- eb5- bb4- | a4- d5- f#5---"
    dr = kit(0.8, frame="l..hl.h.|l..hl.hh")
    s = arp("santur", "0.2.3.2.4.3.2.3.", 0.5, 50, 0.8)
    p.play(ca, lead("oboe", a, 0.95), bass("sub", "1-------", 0.6, 38), pad("warm", 0.5, 2, 50), kit(0.6, frame="l.....h."))
    p.play(ca, lead("oboe", a, 0.85), lead("santur", a, 0.5), s, bass("upright", "1--1--5-", 0.7), dr)
    p.play(cb, lead("fiddle", b, 0.8), s, bass("upright", "1--1--5-", 0.75), pad("strings", 0.42, 3, 55), dr, kit(0.5, tamb="..x...x."))
    p.play(cb, lead("strings", b, 0.6), lead("oboe", b, 0.7), s, bass("upright", "1--1--5-", 0.75), pad("hum", 0.4, 3, 55), dr, kit(0.5, tamb="..x...x."))


@piece("cadenza", 152, bar=3, room=(2.2, 5500))
def _(p):
    ca = "Em | B7/D# | Em/D | A7/C# | C | G/B | Am7 | B7 | Em | B7/D# | Em/D | A7/C# | C | B7 | Em | Em"
    a = "b4- e5 | f#5- d#5 | g5- e5 | a5- g5 | g5- e5 | d5- b4 | c5 d5 e5 | f#5-- | b5- g5 | a5- f#5 | g5- e5 | e5- c#5 | e5- c5 | b4- d#5 | e5-- | r--"
    cb = "G | D/F# | Em | Bm | C | G/B | Am7 | D7 | G | D/F# | Em | Bm | C | Cm | G/D | B7"
    b = "d5- g5 | a5- f#5 | g5- b5 | b5- f#5 | e5- g5 | d5- g5 | c5- e5 | d5-- | b5- a5 | a5- f#5 | g5- f#5 | f#5- d5 | e5- g5 | eb5- g5 | d5- b4 | d#5--"
    w = [comp("strings", ".xx", 0.34, 3, 62, 0.5), bass("upright", "1--", 0.8)]
    p.play(ca, lead("celesta", a, 0.95, 1), comp("pizz", ".xx", 0.5, 3, 62, 0.5), bass("upright", "1--", 0.7), kit(0.6, sleigh="x....."))
    p.play(ca, lead("strings", a, 0.85, 1), lead("celesta", a, 0.4, 1, 1), *w, kit(0.7, sleigh="x.x.x."))
    p.play(cb, lead("fiddle", b, 0.8, 1, second="fiddle"), pad("horn", 0.32, 2, 57), *w, arp("harp", "0.2.4.|5.4.2.", 0.5, 52), kit(0.7, sleigh="x.x.x.", triangle="x.."))
    p.play(ca, lead("strings", a, 0.8, 1), lead("flute", a, 0.55, 1, 1), lead("glock", a, 0.35, 1, 1), *w, pad("horn", 0.32, 2, 57), kit(0.7, sleigh="x.x.x.", timpani="1..|..."))


@piece("route", 128, room=(1.2, 5500), level=-17.5)
def _(p):
    ca = "D | A | Bm | G | D/F# | G | Em7 | A"
    ca2 = "D | A | Bm | G | D/F# | G | Em7 A7 | D"
    a = "a4 d5 f#5 a5- f#5 d5- | e5-- c#5 a4--- | b4 d5 f#5 b5- a5 f#5- | g5-- f#5 d5--- | a4 d5 f#5 a5- b5 a5- | g5- f#5 e5 d5- b4- | e5- f#5 g5 b5- g5- | a5--- e5---"
    a2 = "a4 d5 f#5 a5- f#5 d5- | e5-- c#5 a4--- | b4 d5 f#5 b5- a5 f#5- | g5-- f#5 d5--- | a4 d5 f#5 a5- b5 a5- | g5- f#5 e5 d5- b4- | e5 f#5 g5 b5 a5 g5 f#5 e5 | d5----- r-"
    cb = "G | D/F# | Em7 | A | Bm7 | G | A7 | D"
    b = "b4. a4' g4 b4 | a4. g4' f#4 a4 | g4. f#4' e4 g4 | f#4 e4 d4 c#4 | a4 f#4 e4 d4 | f#4 a4 d5 c#5 | b4 a4 e4 f#4 | d4---"
    ans = "r------- | r---- a5 f#5 d5 | r------- | r---- e5 c#5 a4 | r------- | r---- g5 f#5 d5 | r---- c#5 e5 g5 | f#5- a5- d5- r-"
    gt = comp("guitar", "x.xxoxxo", 0.5, 4, 62, 0.8, 0.008)
    bs = bass("upright", "1--11-5-", 0.85)
    dr = kit(0.75, kick="x...x.x.", brush="..x...x.", shaker="xoxoxoxo")
    p.play(ca, lead("flute", a, 1.0), gt, bs, kit(0.6, shaker="xoxoxoxo", kick="x...x..."))
    p.play(ca2, lead("flute", a2, 0.9, second="clarinet"), lead("glock", a2, 0.22), gt, bs, dr)
    p.play(cb, lead("horn", b, 1.0, 1), lead("flute", ans, 0.7), gt, pad("strings", 0.45, 3, 62), bs, dr)
    p.play(cb, lead("strings", b, 0.8, 1, 1), lead("horn", b, 0.7, 1), lead("glock", ans, 0.4), gt, bs, pad("choir", 0.28, 3, 62), dr, kit(0.7, crash="x.......|........|........|........|........|........|........|........"))
    p.play(ca2, lead("flute", a2, 0.85), lead("fiddle", a2, 0.65, second="clarinet"), gt, bs, dr, pad("strings", 0.35, 3, 57))


@piece("forest", 196, bar=6, room=(2.0, 4600), level=-19)
def _(p):
    ca = "Am | D/A | Am | G | C | G/B | Am7 | E7sus4"
    a = "e5- c5 a4- c5 | d5- e5 f#5-- | e5- d5 c5- a4 | b4- d5 g4-- | c5- d5 e5- g5 | d5- b4 g4- b4 | c5- b4 a4- g4 | a4- b4 e4--"
    cb = "F | C/E | Dm7 | Am | F | G | Am | Am"
    b = "a5- g5 f5- c5 | g5- e5 c5-- | f5- e5 d5- a4 | c5- e5 a4-- | a4- c5 f5- a5 | g5- d5 b4- d5 | e5- c5 a4- b4 | a4-----"
    h = arp("harp", "024342", 0.6, 45, 1.6)
    m = arp("marimba", "0.2.3.|.4.3.2", 0.45, 57)
    p.play(ca, lead("clarinet", a, 0.95, 1), h, bass("upright", "1-----", 0.6), pad("warm", 0.45, 2, 57))
    p.play(ca, lead("clarinet", a, 0.85, 1), lead("flute", "r----- | r-- a5- f#5 | r----- | r-- b5- g5 | r----- | r-- g5- d5 | r----- | e5-----", 0.55, 1), h, m, bass("upright", "1--5--", 0.7), kit(0.5, shaker="x.ox.o"))
    p.play(cb, lead("flute", b, 0.9, 1, second="clarinet"), h, m, pad("strings", 0.42, 3, 57), bass("upright", "1--5--", 0.7), kit(0.5, shaker="x.ox.o", block="....h."))
    p.play(ca, lead("oboe", a, 0.75, 1), h, m, pad("hum", 0.35, 3, 57), bass("upright", "1--5--", 0.7), kit(0.5, shaker="x.ox.o", triangle="x....."))


@piece("coast", 204, bar=6, room=(1.7, 5000), level=-18.5)
def _(p):
    ca = "F | Bb/F | F | C | Dm | Bb | Gm7 | C7"
    a = "a5- g5 f5- c5 | d5- f5 bb5-- | a5- g5 f5- a5 | g5----- | f5- e5 d5- a4 | bb4- d5 f5-- | g5- f5 d5- bb4 | c5- e5 g5--"
    ca2 = "F | Bb/F | F | C | Dm | Bb | Gm7 C7 | F"
    a2 = "a5- g5 f5- c5 | d5- f5 bb5-- | a5- g5 f5- a5 | g5----- | f5- e5 d5- a4 | bb4- d5 f5-- | g5- f5 e5- c5 | f5-----"
    cb = "Bb | F/A | Gm7 | F | Bb | F/A | G7 | C7"
    b = "d5- f5 bb5- a5 | a5- f5 c5-- | bb4- d5 g5- f5 | f5- c5 a4-- | d5- f5 bb5- d6 | c6- a5 f5-- | g5- b4 d5- f5 | e5- g5 c5--"
    gt = arp("guitar", "024324", 0.62, 48, 1.2)
    p.play(ca, lead("flute", a, 0.9, 1), gt, bass("upright", "1-----", 0.75), pad("warm", 0.45, 3, 57))
    p.play(ca2, lead("accordion", a2, 0.8, 1, second="accordion"), gt, bass("upright", "1--5--", 0.8), kit(0.55, shaker="x.ox.o", frame="l.....|l..l.."))
    p.play(cb, lead("fiddle", b, 0.8, 1), gt, pad("accordion", 0.34, 3, 57), bass("upright", "1--5--", 0.8), kit(0.55, shaker="x.ox.o", frame="l.....|l..l.."))
    p.play(ca2, lead("flute", a2, 0.8, 1, second="clarinet"), lead("vibes", a2, 0.4, 1), gt, bass("upright", "1--5--", 0.8), kit(0.55, shaker="x.ox.o", triangle="x....."))


@piece("marsh", 96, swing=0.62, room=(1.8, 3800), level=-19)
def _(p):
    ca = "Em | Em | Am | Em | C7 | B7 | Em | B7"
    a = "e3- r g3 a3 bb3 a3 g3 | e3--- b2--- | a3- r c4 b3 a3 g3 a3 | e3------ r | g3- bb3 g3 e3- c3- | f#3- a3 f#3 d#3- b2- | e3- g3- b3- e4- | d#4 b3 a3 f#3 b2---"
    cb = "Am7 | Em7 | Am7 | Em7 | F#m7b5 | B7 | Em | B7"
    b = "c5-- b4 a4- e4- | g4-- a4 b4--- | c5-- d5 e5- c5- | b4------ r | a4- c5- e5- c5- | d#5-- c5 b4- a4- | g4- b4- e5--- | d#5--- b4---"
    dr = kit(0.7, block="h..l..h.|..h..l.l", shaker="x.xox.xo", kick="x....x..")
    p.play(ca, lead("bassoon", a, 1.0), comp("pizz", "..x...x.", 0.5, 3, 62, 0.4), bass("upright", "1---5---", 0.75), kit(0.5, block="h..l..h.|..h..l.l"))
    p.play(ca, lead("bassoon", a, 0.95), lead("marimba", a, 0.55, oct=2), comp("pizz", "..x...x.", 0.5, 3, 62, 0.4), bass("upright", "1--11-5-", 0.8), dr)
    p.play(cb, lead("clarinet", b, 0.9), arp("marimba", "0.2.3.2.|4.3.2.3.", 0.55, 52), pad("warm", 0.45, 3, 55), bass("upright", "1--11-5-", 0.8), dr)
    p.play(ca, lead("bassoon", a, 0.9), lead("vibes", "r------- | r---- b4 e5 g5 | r------- | r---- g5 e5 b4 | r------- | r---- a4 c5 d#5 | r------- | r---- d#5 b4 a4", 0.6), comp("pizz", "..x...x.", 0.5, 3, 62, 0.4), bass("upright", "1--11-5-", 0.8), dr)


@piece("autumn", 90, room=(1.9, 4600), level=-18.5)
def _(p):
    ca = "Dm | Bb | F | C | Dm | Bb | Gm7 | A7"
    a = "a5-- f5 d5- d5- | f5-- d5 bb4--- | a4- c5- f5- g5- | e5--- g5- e5- | a5-- f5 d5- d5- | bb5-- a5 f5--- | g5- f5- d5- bb4- | c#5- e5- a4---"
    cb = "F | C/E | Dm | Am | Bb | F/A | Gm7 | A7"
    b = "c5-- d5 f5- a5- | g5-- f5 e5- c5- | f5-- e5 d5- a4- | c5-- b4 a4--- | bb4-- c5 d5- f5- | a5-- g5 f5- c5- | bb4- d5- g5- f5- | e5--- c#5---"
    gt = arp("guitar", "0.243.42", 0.62, 45, 1.2)
    p.play(ca, lead("oboe", a, 0.95), gt, bass("upright", "1-----5-", 0.7), pad("warm", 0.45, 3, 55))
    p.play(ca, lead("fiddle", a, 0.8), lead("oboe", a, 0.5, oct=-1), gt, pad("strings", 0.42, 3, 57), bass("upright", "1---5---", 0.75), kit(0.5, brush="..o...o.", shaker="x.o.x.o."))
    p.play(cb, lead("horn", b, 0.9, oct=-1), gt, arp("harp", "........|....4567|........|....7654", 0.5, 57), pad("strings", 0.5, 3, 60), bass("upright", "1---5---", 0.8), kit(0.5, brush="..o...o.", shaker="x.o.x.o."))
    p.play(ca, lead("strings", a, 0.8), lead("flute", a, 0.45, oct=1), gt, pad("horn", 0.3, 2, 57), bass("upright", "1---5---", 0.8), kit(0.5, brush="..o...o.", shaker="x.o.x.o."))


@piece("desert", 102, room=(2.0, 4200), level=-18.5)
def _(p):
    ca = "E | F/E | E | Dm/E | E | F | Dm | E"
    a = "e5-- f5 g#5- a5- | c6- b5 a5 f5--- | g#5-- f5 e5--- | f5 e5 d5- e5--- | b4- e5- g#5- b5- | a5-- c6 a5- f5- | d5- f5- a5- f5- | e5-------"
    cb = "Am | E | F | E | Am | G | F | E"
    b = "c5-- b4 a4- e5- | g#4-- b4 e5--- | a4-- c5 f5- e5- | e5- d5- b4--- | a5-- g5 e5- c5- | d5-- b4 g4- b4- | c5- a4- f4- a4- | g#4- b4- e4---"
    dr = kit(0.85, frame="l..hl.h.|l.hhl.h.", shaker="x.oox.oo")
    s = arp("santur", "0.2.3.4.3.2.3.2.", 0.46, 52, 0.8)
    p.play(ca, lead("oboe", a, 0.95), bass("sub", "1-------", 0.6, 40), pad("warm", 0.4, 2, 52), kit(0.7, frame="l..h..h."))
    p.play(ca, lead("oboe", a, 0.85), lead("santur", a, 0.45), s, bass("upright", "1--1--1-", 0.75, 40), dr)
    p.play(cb, lead("strings", b, 0.75), s, bass("upright", "1--1--5-", 0.8, 33), pad("hum", 0.35, 3, 55), dr, kit(0.5, tamb="..x...xo"))
    p.play(ca, lead("strings", a, 0.65), lead("oboe", a, 0.65), s, bass("upright", "1--1--1-", 0.8, 40), dr, kit(0.5, tamb="..x...xo", clap="....x..."))


@piece("snow", 74, room=(3.0, 5500), wet=1.15, level=-19.5)
def _(p):
    ca = "G | Em7 | Cmaj7 | G/B | Am7 | Em7 | Cmaj7 | D"
    a = "a4- g4- a4- d5- | g4- a4- b4- a4- | e5--- d5- b4- | d5------- | a4- g4- a4- c5- | b4- d5- g5- f#5- | e5- d5- g4- a4- | a4-------"
    cb = "Em | Bm7 | C | G | Am7 | Bm7 | C | D"
    b = "g5--- f#5- e5- | f#5--- d5--- | e5--- d5- c5- | d5--- b4--- | c5- d5- e5- g5- | f#5--- d5--- | e5- g5- b5- a5- | a5-------"
    c = arp("celesta", "0.2.4.5.6.5.4.2.", 0.5, 62, 1.0)
    p.play(ca, lead("celesta", a, 0.95, oct=1), pad("strings", 0.45, 3, 60), bass("sub", "1-------", 0.4, 40))
    p.play(ca, lead("flute", a, 0.85, oct=1), c, pad("strings", 0.45, 4, 60), bass("upright", "1-------", 0.6), kit(0.5, sleigh="x...x..."))
    p.play(cb, lead("strings", b, 0.8), c, pad("hum", 0.5, 3, 60), bass("upright", "1---5---", 0.6), kit(0.5, sleigh="x...x...", triangle="x......."))


@piece("volcano", 136, room=(1.7, 3800), level=-17)
def _(p):
    ca = "Cm | Cm | Ab | G | Cm | Eb | Fm | G7"
    a = "c4-- eb4 g4- c5- | bb4-- g4 eb4--- | c5-- ab4 eb4- c5- | b4--- g4--- | c5-- d5 eb5- g5- | f5-- eb5 bb4--- | ab4- c5- f5- eb5- | d5--- b4---"
    cb = "Ab | Bb | Cm | Cm | Ab | Bb | G | G"
    b = "eb5- c5 ab4 eb5- c5- | f5- d5 bb4 f5- d5- | g5-- f5 eb5- d5- | c5------- | c5- eb5 ab5 g5- eb5- | d5- f5 bb5 ab5- f5- | g5--- f5- d5- | b4- d5- g4---"
    m = arp("marimba", "0123213201232132", 0.55, 48)
    dr = kit(0.8, tom="1..h1.h.|1..h1.hh", kick="x...x...", shaker="xoxoxoxo", snare="....x..o")
    bs = bass("tuba", "1..1..5.", 0.7, 31)
    p.play(ca, lead("horn", a, 1.0), m, bs, kit(0.7, tom="1..h1.h.|1..h1.hh"))
    p.play(ca, lead("horn", a, 0.9), lead("brass", a, 0.7), m, bs, comp("marcato", "x.x.x.xx", 0.42, 3, 58, 0.5), dr)
    p.play(cb, lead("strings", b, 0.85), pad("horn", 0.4, 3, 55), m, bs, comp("marcato", "x.xxx.xx", 0.42, 3, 58, 0.5), dr)
    p.play(cb, lead("brass", b, 0.8), lead("flute", b, 0.4, oct=1), pad("choir", 0.42, 3, 60), m, bs, comp("marcato", "x.xxx.xx", 0.42, 3, 58, 0.5), dr, kit(0.8, crash="x.......|........|........|........"))


@piece("cave", 66, room=(4.2, 3800), wet=1.35, level=-21)
def _(p):
    c1 = "Dm9 | Bbmaj7 | Gm9 | Asus4 | Dm9 | Bbmaj7 | Gm9 | Am7"
    p.play(c1, pad("warm", 0.7, 3, 52), lead("vibes", "r--- | a4-- f4 | r--- | d5-- e5 | r--- | f5-- d5 | r--- | c5-- a4", 0.8, 1), kit(0.9, drip="...h....|......l.|..h.....|.....h.."), bass("sub", "1-------", 0.5, 34))
    p.play(c1, pad("hum", 0.6, 3, 55), lead("clarinet", "a4--- | r- f4- | bb4-- a4 | e4--- | a4- d5- | r- f4- | bb4- g4- | a4---", 0.6, 1), arp("harp", "0..2...3|..4.....|0..2...3|..5.....", 0.5, 50, 2.0), kit(0.8, drip="..h....l|......h.|........|...l..h."), bass("sub", "1-------", 0.5, 34))


@piece("undersong", 96, bar=5, room=(3.4, 3600), wet=1.2, level=-19.5)
def _(p):
    c1 = "Em9 | Cmaj7 | Am9 | Bm7 | Em9 | G/D | Cmaj7 | Bsus4"
    h = arp("harp", "0.2.4.3.2.", 0.62, 40, 1.8)
    p.play(c1, h, pad("hum", 0.6, 3, 52), bass("sub", "1----", 0.55, 28))
    p.play(c1, h, lead("choir", "g4 a4 g4 d5 a4 | g4---- | e4 g4 a4 c5 b4 | a4---- | g4 a4 b4 e5 d5 | d5-- b4- | c5 b4 a4 g4 a4 | b4----", 0.75, 1), pad("warm", 0.55, 3, 52), bass("sub", "1--5-", 0.55, 28), kit(0.6, frame="l....|l..l."))
    p.play("Am9 | Em7 | Fmaj7 | Bm7 | Am9 | Em7 | Cmaj7 | Bsus4", h, lead("vibes", "c5-- b4 a4 | b4-- g4- | a4-- c5 e5 | d5---- | e5-- c5 b4 | g4-- b4- | e5 d5 b4 g4 a4 | b4----", 0.75, 1), pad("choir", 0.4, 3, 55), bass("sub", "1--5-", 0.55, 28), kit(0.6, frame="l..h.|l..l.", drip="....h.....|.......l.."))


@piece("ruins", 78, bar=3, room=(3.6, 3800), wet=1.25, level=-20)
def _(p):
    c1 = "Am | G | F | Em | Am | C | Dm | E"
    a = "e5- d5 | b4-- | c5- a4 | g4-- | a4- c5 | e5- g5 | f5- d5 | e5--"
    c2 = "F | G | Am | Am | F | G | E7sus4 | E"
    b = "a5- g5 | d5- b4 | c5- b4 | a4-- | c5- a4 | b4- d5 | e5-- | g#4--"
    h = arp("harp", "0.2.4.|5.4.2.", 0.6, 45, 1.8)
    p.play(c1, h, pad("hum", 0.55, 3, 55), bass("sub", "1--", 0.5, 33))
    p.play(c1, lead("oboe", a, 0.85, 1), h, pad("hum", 0.5, 3, 55), bass("sub", "1--", 0.5, 33), kit(0.6, frame="l..|..."))
    p.play(c2, lead("choir", b, 0.8, 1), h, pad("warm", 0.5, 3, 55), bass("upright", "1--", 0.6), kit(0.6, frame="l..|l.h"))
    p.play(c1, lead("choir", a, 0.7, 1), lead("horn", a, 0.55, 1, -1), h, pad("strings", 0.4, 3, 57), bass("upright", "1--", 0.6), kit(0.6, frame="l..|l.h", timpani="1..|...|...|..."))


@piece("refrain", 64, room=(3.6, 4800), wet=1.2, level=-18.5)
def _(p):
    h = arp("harp", "0243546576453423", 0.55, 43, 1.0)
    p.play(CHORDS_A, lead("choir", SONG_A, 0.9, 1), h, pad("warm", 0.6, 3, 55), bass("upright", "1-------", 0.6), lead("bells", "g4--- | r--- | r--- | d4--- | g4--- | r--- | r--- | d4---", 0.5, 1))
    p.play(CHORDS_B, lead("strings", SONG_B, 0.85, 1, 1), lead("choir", SONG_B, 0.7, 1, second="choir"), h, pad("horn", 0.34, 3, 55), bass("upright", "1---5---", 0.7), bass("tuba", "1-------", 0.4), kit(0.6, timpani="1.......|........"), lead("bells", "c5--- | r--- | r--- | d4--- | r--- | r--- | d5--- | g4---", 0.5, 1))


@piece("indoor", 92, room=(1.0, 5000), level=-20)
def _(p):
    ca = "Fmaj7 | Dm7 | Gm7 | C7 | Am7 | Dm7 | Gm7 C7 | F"
    a = "a4- c5- f5- e5- | d5--- a4--- | bb4- d5- f5- d5- | e5--- c5--- | c5- e5- g5- e5- | f5-- e5 d5- a4- | bb4- d5- c5- bb4- | a4-------"
    cb = "Bb | C7/Bb | Am7 | D7 | Gm7 | C7 | Fmaj7 | C7"
    b = "d5-- f5 bb5- a5- | g5-- e5 c5--- | c5-- e5 g5- e5- | f#5-- e5 d5--- | bb4- d5- g5- f5- | e5- d5- c5- bb4- | a4- c5- e5--- | g4--- r---"
    l = arp("piano", "0-2-4-2-", 0.5, 43, 1.0)
    p.play(ca, lead("piano", a, 0.95), l)
    p.play(ca, lead("clarinet", a, 0.75), l, bass("upright", "1---5---", 0.6), arp("celesta", "........|....4.5.", 0.4, 65))
    p.play(cb, lead("clarinet", b, 0.75), l, pad("warm", 0.4, 3, 57), bass("upright", "1---5---", 0.6))
    p.play(ca, lead("piano", a, 0.9, second="piano"), l, bass("upright", "1---5---", 0.6), pad("warm", 0.35, 3, 57))


@piece("haven", 138, bar=6, room=(2.2, 5200), level=-20)
def _(p):
    ca = "G | D/F# | Em | C | G/B | Am7 | D7 | G"
    a = "g4- a4 g4- d5 | a4----- | g4- a4 b4- d5 | e5--- d5 c5 | d5- b4 g4- b4 | c5- b4 a4-- | a4- b4 c5- f#4 | g4-----"
    cb = "C | G/B | Am | G | C | D | Em | D"
    b = "e5- g5 e5- c5 | d5- g5 d5- b4 | c5- e5 c5- a4 | b4-- d5-- | e5- g5 c6-- | a5- f#5 d5-- | g5- e5 b4-- | a4-----"
    h = arp("harp", "024342", 0.62, 43, 1.8)
    p.play(ca, lead("celesta", a, 0.95, 1, 1), h, pad("warm", 0.45, 3, 57))
    p.play(ca, lead("flute", a, 0.75, 1, 1), lead("celesta", a, 0.4, 1, 1), h, pad("strings", 0.36, 3, 57), bass("upright", "1-----", 0.5))
    p.play(cb, lead("clarinet", b, 0.75, 1), h, pad("strings", 0.36, 3, 57), bass("upright", "1-----", 0.5), arp("celesta", "......|...456", 0.4, 67))


@piece("shop", 122, room=(0.9, 5500), level=-19)
def _(p):
    ca = "C | A7 | Dm7 | G7 | C | A7 | Dm7 G7 | C"
    a = "e5 r g5 r e5 c5 r- | c#5 r e5 r g5 e5 r- | d5 r f5 r a5 f5 d5 f5 | b4- d5- g4--- | e5 r g5 r c6 g5 r- | a5 r g5 r e5 c#5 r- | d5 f5 a5 f5 g5 f5 d5 b4 | c5- g4- c5- r-"
    cb = "F | C | D7 | G7 | F | C/E | D7 | G7"
    b = "a5-- g5 f5- c5- | g5-- e5 c5--- | f#5-- e5 d5- a4- | b4- d5- f5--- | a5-- c6 a5- f5- | g5-- c6 g5- e5- | f#5- a5- c6- a5- | b5- g5- f5- d5-"
    pz = comp("pizz", "..x...x.", 0.55, 3, 62, 0.4)
    bs = bass("upright", "1---5---", 0.75)
    p.play(ca, lead("clarinet", a, 0.9, legato=0.7), pz, bs, kit(0.6, rim="..x...x.", hat="x.o.x.o."))
    p.play(ca, lead("clarinet", a, 0.8, legato=0.7), lead("glock", a, 0.35), pz, bs, kit(0.6, rim="..x...x.", hat="x.o.x.o.", triangle="x......."))
    p.play(cb, lead("flute", b, 0.8), pz, bass("upright", "1-5-1-5-", 0.75), kit(0.6, brush="..x...x.", hat="x.o.x.o."))
    p.play(ca, lead("musicbox", a, 0.75), lead("bassoon", a, 0.5, oct=-1, legato=0.7), pz, bs, kit(0.6, rim="..x...x.", hat="x.o.x.o."))


@piece("lab", 108, room=(1.2, 5200), level=-19.5)
def _(p):
    ca = "Am7 | D9 | Am7 | D9 | Fmaj7 | G | C | E7"
    a = "a4 c5 e5 g5- e5 c5- | f#5-- e5 c5- a4- | a4 c5 e5 a5- g5 e5- | f#5--- r--- | e5-- c5 a4- c5- | d5-- b4 g4- b4- | c5 d5 e5 g5- e5 c5- | b4- g#4- e4---"
    cb = "Dm7 | G7 | Cmaj7 | Am7 | Dm7 | G7 | E7sus4 | E7"
    b = "f5- a5- g5- f5- | d5-- f5 b4--- | e5- g5- b5- g5- | c5-- e5 a4--- | f5- e5- d5- c5- | b4-- d5 f5--- | e5- d5- b4- a4- | g#4--- b4---"
    m = arp("marimba", "0.2.3.4.3.2.4.2.", 0.55, 57)
    p.play(ca, lead("vibes", a, 0.85), m, bass("pizz", "1---5---", 0.7, 40), kit(0.5, tick="h...l..."))
    p.play(ca, lead("flute", a, 0.75), m, comp("pizz", "..x..x..", 0.45, 3, 62, 0.4), bass("upright", "1--1--5-", 0.7), kit(0.5, tick="h...l...", shaker="x.oox.oo"))
    p.play(cb, lead("clarinet", b, 0.75), m, pad("warm", 0.4, 3, 57), bass("upright", "1--1--5-", 0.7), kit(0.5, tick="h...l...", shaker="x.oox.oo"))


@piece("home", 104, bar=3, room=(1.0, 5000), level=-20, shift=-5)
def _(p):
    l = arp("guitar", "0.2.4.", 0.55, 43, 1.6)
    p.play(WALTZ_CA, lead("guitar", WALTZ_A, 1.0, 1), l, bass("upright", "1--", 0.5))
    p.play(WALTZ_CB, lead("clarinet", WALTZ_B, 0.7, 1), l, bass("upright", "1--|5--", 0.55), pad("warm", 0.4, 3, 57), arp("glock", "...|...|...|.4.", 0.3, 79))
    p.play(WALTZ_CA, lead("piano", WALTZ_A, 0.8, 1, second="piano"), l, bass("upright", "1--|5--", 0.55), pad("warm", 0.35, 3, 57), kit(0.5, brush="..o.o."))


@piece("cafe", 134, swing=0.64, room=(0.9, 4800), level=-19)
def _(p):
    ca = "Bbmaj7 | G7 | Cm7 | F7 | Dm7 | G7 | Cm7 F7 | Bb6"
    a = "d5- r bb4 d5 f5 r- | f5- r d5 b4- g4- | eb5- r c5 eb5 g5 r- | a5- g5 f5 eb5- c5- | f5-- a5 f5- d5- | b4- d5 f5 g5--- | g5 eb5 c5 eb5 a4 c5 eb5 g5 | f5- d5- bb4---"
    cb = "D7 | D7 | G7 | G7 | C7 | C7 | F7 | F7"
    b = "f#5-- a5 f#5- d5- | c5- a4- f#4--- | f5-- g5 f5- d5- | b4- g4- f4--- | e5-- g5 e5- c5- | bb4- g4- e4--- | a4- c5- eb5- g5- | f5------ r"
    cp = comp("piano", ".x..x...|x....x..", 0.42, 4, 60, 0.6)
    dr = kit(0.6, brush="..x...x.", hat="x..xx..x", kick="o.......")
    p.play(ca, lead("clarinet", a, 0.9), cp, walk(), dr)
    p.play(ca, lead("vibes", a, 0.8), cp, walk(), dr)
    p.play(cb, lead("piano", b, 0.85, oct=0), cp, walk(), dr)
    p.play(ca, lead("clarinet", a, 0.8, second="vibes"), cp, walk(), dr)


@piece("inn", 138, bar=3, room=(1.0, 5000), level=-19)
def _(p):
    ca = "D | G | D | A7 | D | G | A7 | D | D | Em | Bm | A | D | G | A7 | D"
    a = "f#5- e5 | d5- b4 | a4- d5 | e5-- | f#5- g5 | b5- g5 | e5- c#5 | d5-- | a5- f#5 | g5- e5 | f#5- d5 | e5-- | a5- f#5 | b5- g5 | a5 g5 e5 | d5--"
    cb = "G | G | D | D | A7 | A7 | D | D | G | G | D | Bm | Em | A7 | D | D"
    b = "b4- d5 | g5-- | f#5- d5 | a4-- | e5- g5 | a5- g5 | f#5-- | d5-- | b5- a5 | g5- d5 | f#5- a5 | d5-- | g5- e5 | c#5- e5 | d5-- | r--"
    w = [comp("guitar", ".xx", 0.52, 3, 60, 0.7, 0.01), bass("upright", "1--", 0.8)]
    p.play(ca, lead("accordion", a, 0.9, 1), *w)
    p.play(cb, lead("fiddle", b, 0.8, 1), pad("accordion", 0.3, 3, 57), *w, kit(0.5, frame="l.h.h."))
    p.play(ca, lead("accordion", a, 0.75, 1, second="accordion"), lead("fiddle", a, 0.6, 1), *w, kit(0.6, frame="l.h.h.", tamb="..x.x."))


@piece("arena", 118, room=(2.4, 4500), level=-17.5)
def _(p):
    ca = "Bb | F/A | Gm | Dm | Eb | Bb/D | Cm7 | F7"
    a = "bb4- r bb4 d5- f5- | c5-- a4 f4--- | d5- r d5 g5- bb5- | a5--- f5--- | g5- f5- eb5- g5- | f5-- d5 bb4--- | eb5- d5- c5- eb5- | f5-------"
    cb = "Eb | F | Dm | Gm | Eb | F | Bb | F7"
    b = "g5-- f5 eb5- bb4- | a4- c5- f5--- | f5-- e5 d5- a4- | bb4- d5- g5--- | bb5-- a5 g5- eb5- | f5- g5- a5- c6- | bb5--- f5--- | a4- c5- eb5---"
    dr = kit(0.8, snare="x.ooxoxo|x.ooxooo", kick="x...x...", timpani="1...5...")
    p.play(ca, lead("brass", a, 0.95, second="brass"), bass("tuba", "1-5-1-5-", 0.7, 34), comp("horn", "..x...x.", 0.4, 3, 58, 0.5), dr)
    p.play(cb, lead("horn", b, 0.95, oct=-1), lead("strings", b, 0.6), bass("tuba", "1-5-1-5-", 0.7, 34), comp("marcato", ".x.x.x.x", 0.36, 3, 60, 0.5), dr)
    p.play(ca, lead("brass", a, 0.9, second="brass"), lead("flute", a, 0.45, oct=1), bass("tuba", "1-5-1-5-", 0.7, 34), comp("horn", "..x...x.", 0.4, 3, 58, 0.5), dr, kit(0.8, crash="x.......|........|........|........"))


@piece("concert", 70, room=(2.6, 5000), wet=1.1, level=-20, shift=-4)
def _(p):
    l = arp("piano", "0-2-4-6-4-2-4-2-", 0.42, 41, 1.6)
    p.play(CHORDS_A, lead("piano", SONG_A, 1.0, 1, 0), l)
    p.play(CHORDS_B, lead("piano", SONG_B, 1.0, 1, 0, second="piano"), l, pad("strings", 0.34, 3, 57))
    p.play(CHORDS_A, lead("fiddle", SONG_A, 0.75, 1, 0), l, arp("piano", "........|....6.7.", 0.4, 60), pad("strings", 0.34, 3, 57), bass("upright", "1---5---", 0.5))


@piece("hall", 96, room=(2.6, 5000), level=-19)
def _(p):
    ca = "Dm | A/C# | F/C | G/B | Bb | F/A | Gm | A"
    a = "a5- f5 g5 a5- d5- | e5- c#5 d5 e5- a4- | f5- c5 d5 f5- a5- | g5- d5 e5 g5- b4- | d5- bb4 c5 d5- f5- | c5- a4 bb4 c5- f5- | bb4- g4 a4 bb4- d5- | c#5--- e5---"
    cb = "F | C/E | Dm | Am | Bb | F/A | Gm C7 | F"
    b = "c5- f5 g5 a5- f5- | g5- e5 f5 g5- c5- | f5- d5 e5 f5- a5- | e5- c5 d5 e5- a4- | d5- f5 e5 d5- bb4- | c5- f5 e5 f5- a4- | bb4- d5- c5 bb4 a4 g4 | a4- c5- f5---"
    c = arp("cembalo", "0.2.3.2.4.2.3.2.", 0.55, 50, 0.4)
    p.play(ca, lead("cembalo", a, 0.9), c, bass("upright", "1---1---", 0.7))
    p.play(ca, lead("fiddle", a, 0.75), lead("oboe", a, 0.45, oct=-1), c, bass("bassoon", "1-5-1-5-", 0.45, 36), pad("strings", 0.32, 3, 57))
    p.play(cb, lead("oboe", b, 0.8), c, bass("bassoon", "1-5-1-5-", 0.45, 36), pad("strings", 0.36, 3, 60))
    p.play(cb, lead("strings", b, 0.7), lead("flute", b, 0.55, oct=1), c, bass("bassoon", "1-5-1-5-", 0.45, 36), pad("horn", 0.3, 2, 57))


@piece("cantor", 58, room=(4.4, 4200), wet=1.3, level=-20.5)
def _(p):
    p.play(CHORDS_A, lead("organ", SONG_A, 0.75, 1), pad("organ", 0.42, 3, 55), bass("organ", "1-------", 0.5, 31))
    p.play(CHORDS_B, lead("organ", SONG_B, 0.75, 1, second="organ"), pad("organ", 0.4, 3, 55), bass("organ", "1---5---", 0.5, 31), pad("hum", 0.3, 3, 60))


@piece("clock", 84, room=(2.4, 5000), level=-20.5)
def _(p):
    ca = "Am | E7/G# | Am/G | D/F# | F | C/E | Dm7 | E7"
    a = "a5 e5 c5 e5 a5- c6- | b5 g#5 e5 g#5 b5- e5- | g5 e5 c5 e5 g5- c6- | a5- f#5- d5--- | a5 f5 c5 f5 a5- c6- | g5 e5 c5 e5 g5- c6- | f5- a5- d5- f5- | e5--- g#4---"
    p.play(ca, lead("musicbox", a, 0.9), bass("pizz", "1---5---", 0.6, 40), kit(1.0, tick="h.l.h.l."))
    p.play(ca, lead("musicbox", a, 0.8), pad("warm", 0.45, 3, 57), lead("clarinet", "e5------- | e5------- | c5------- | a4--- d5--- | c5------- | g4------- | f4--- a4--- | g#4-------", 0.5), bass("upright", "1---5---", 0.6), kit(1.0, tick="h.l.h.l."))


@piece("hush_soft", 60, room=(4.4, 3400), wet=1.35, level=-21.5)
def _(p):
    c1 = "Em | Cmaj7 | Am9 | Bsus4 | Em | G/D | Cmaj7 | Bsus4"
    p.play(c1, lead("piano", "b4--- | g4- f#4- | e4--- | f#4--- | b4- e5- | d5--- | b4- g4- | f#4---", 0.85, 1), pad("warm", 0.6, 3, 52), bass("sub", "1-------", 0.4, 28), kit(0.4, tick="h.......|........"))
    p.play(c1, lead("piano", "b4--- | g4- f#4- | e4--- | f#4--- | b4- e5- | d5--- | b4- g4- | f#4---", 0.75, 1), pad("hum", 0.5, 3, 57), lead("muted", "r--- | r- b4- | r--- | r- e5- | r--- | r- g5- | r--- | f#5---", 0.4, 1), bass("sub", "1-------", 0.4, 28), kit(0.4, tick="h.......|........"))


@piece("hush", 100, room=(1.6, 3600), level=-18)
def _(p):
    ca = "Cm | Cm | Fm | G7 | Cm | Ab | Db | G7"
    a = "g4- r- g4- r- | ab4- g4- eb4--- | f4- r- ab4- r- | g4--- b3--- | c5- r- c5- r- | eb5- c5- ab4--- | f4- ab4- db5--- | b4--- g4---"
    m = kit(0.9, tick="h.l.l.l.")
    o = arp("marcato", "0.1.2.1.", 0.55, 43, 0.3)
    p.play(ca, lead("muted", a, 0.9), o, bass("pizz", "1...1...", 0.8, 36), m)
    p.play(ca, lead("muted", a, 0.8), lead("bassoon", a, 0.6, oct=-1), o, bass("tuba", "1...1...", 0.6, 36), pad("hum", 0.36, 3, 57), m, kit(0.7, snare="x...x.oo", kick="x...x..."))
    p.play("Ab | Eb | Fm | Cm | Ab | Eb | Fm | G7", lead("strings", "c5--- eb5--- | bb4--- g4--- | ab4--- c5--- | g4------- | c5--- ab5--- | g5--- eb5--- | f5--- c5--- | b4--- d5---", 0.7), o, bass("tuba", "1...1...", 0.6, 36), m, kit(0.7, snare="x...x.oo", kick="x...x..."))


@piece("mystery", 94, room=(1.9, 4200), level=-19.5)
def _(p):
    ca = "Gm | Gm | Cm | Gm | Eb7 | D7 | Gm | D7"
    a = "g4- r bb4 a4 g4- d4 | f#4-- g4 d4--- | c5- r eb5 d5 c5- g4 | bb4-- a4 g4--- | g4 bb4 db5- bb4 g4- r | f#4 a4 c5- a4 f#4- r | g4- bb4- d5- g5- | f#5--- d5---"
    vb = comp("vibes", "...x....|.....x..", 0.4, 3, 64, 1.5)
    pz = bass("pizz", "1..5..1.", 0.85, 36)
    p.play(ca, pz, vb, lead("bassoon", a, 0.9, oct=-1), kit(0.5, hat="..x...x."))
    p.play(ca, pz, vb, lead("clarinet", a, 0.8, oct=0), pad("warm", 0.4, 3, 53), kit(0.5, hat="..x...x.", rim="....x...", frame="l......."))


@piece("rubato", 120, room=(1.3, 4800), level=-17.5)
def _(p):
    ca = "Dm | Dm | A7 | A7 | A7 | A7 | Dm | D7 | Gm | Dm | A7 | Dm | Gm | Dm | E7 | A7"
    a = "a4 d5 f5 a5- g5 f5- | e5 f5 e5 d5 a4--- | g5- r e5 c#5- a4- | a5 g5 e5 g5 c#5--- | a4 c#5 e5 g5- f5 e5- | g5 e5 c#5 a4 e5--- | d5- r f5 a5- d6- | c6 a5 f#5 d5 c5--- | bb4 d5 g5 bb5- a5 g5- | a5- f5- d5--- | g5 e5 c#5 e5 g5 e5 c#5 a4 | d5--- a4- d5- | bb5-- a5 g5- d5- | a5-- g5 f5- d5- | g#5- b5- e5- d5- | c#5- e5- a5---"
    hab = [bass("upright", "1--5--5-", 0.85), comp("accordion", "x..x..x.", 0.38, 3, 60, 0.4), kit(0.75, rim="x..x..x.", kick="x.....x.", shaker="xoxoxoxo")]
    p.play(ca, lead("fiddle", a, 1.0), comp("guitar", "..x...x.", 0.5, 3, 62, 0.4, 0.008), *hab)
    p.play("Dm | Gm | C7 | F | Bb | Gm | A7 | A7", lead("clarinet", "f5-- e5 d5- a4- | bb4-- d5 g5--- | e5-- d5 c5- g4- | a4-- c5 f5--- | d5- f5- bb5- a5- | g5- d5- bb4--- | a4 c#5 e5 g5 a5 g5 e5 c#5 | a4--- r---", 0.9), comp("guitar", "x.xxx.xx", 0.45, 3, 62, 0.4, 0.008), *hab)
    p.play(ca, lead("fiddle", a, 0.85, second="fiddle"), lead("accordion", a, 0.6), comp("pizz", "..x...x.", 0.5, 3, 62, 0.4), *hab, kit(0.6, tamb="..x...x."))


FAST = dict(kick="x...x.x.", snare="..x...x.", hat="xoxoxoxo")


@piece("battle", 156, room=(1.2, 4800), level=-16.5)
def _(p):
    ca = "Am | Am | F | G | Am | Am | F | E"
    a = "a4- r e5 a5-- g5 | e5- r d5 c5- e5- | f5- r e5 c5- a4- | d5- r b4 g4- d5- | a4- r e5 a5-- b5 | c6- r b5 a5- e5- | a5- g5- f5- c5- | b4- e5- g#5---"
    cb = "Dm | G | C | Am | Dm | E | Am | E"
    b = "f5-- e5 d5- a5- | g5-- f5 d5- b4- | e5-- d5 c5- g5- | e5------ r | f5-- g5 a5- f5- | g#5-- a5 b5- g#5- | a5-- g5 e5- c5- | b4- g#4- e5---"
    o = arp("marcato", "0010201000102010", 0.42, 57, 0.2)
    bs = bass("upright", "1.111.1.", 0.9, 33)
    p.play("Am | Am | F | E", o, bs, lead("horn", "e4------- | a4------- | c5------- | b4--- g#4---", 0.7), kit(0.75, **FAST), kit(0.8, crash="x.......|........|........|........"))
    p.play(ca, lead("brass", a, 0.9), o, bs, kit(0.75, **FAST))
    p.play(ca, lead("strings", a, 0.8), lead("flute", a, 0.55, oct=1), pad("horn", 0.4, 3, 57), o, bs, kit(0.75, **FAST), kit(0.8, crash="x.......|........|........|........"))
    p.play(cb, lead("horn", b, 1.0, oct=-1), lead("fiddle", b, 0.7), o, bs, kit(0.75, kick="x..x..x.", snare="....x...", hat="xoxoxoxo"))
    p.play(cb, lead("brass", b, 0.85), lead("strings", b, 0.6, second="strings"), pad("choir", 0.3, 3, 60), o, bs, kit(0.75, **FAST), kit(0.8, crash="x.......|........|........|........"))


@piece("battle_rare", 160, room=(1.6, 5500), level=-17)
def _(p):
    ca = "E | C#m | A | B | E/G# | A | F#m7 | B7"
    a = "b5 r b5 r g#5- b5- | e5-- g#5 c#6--- | c#6 r c#6 r a5- c#6- | b5--- f#5--- | b5 r b5 r g#5- b5- | c#6-- b5 a5- e5- | a5- c#6- e6- c#6- | b5--- a5---"
    c = arp("celesta", "0246424602464246", 0.36, 64, 0.5)
    bs = bass("upright", "1.111.1.", 0.85, 33)
    p.play("E | C#m | A | B", c, bs, kit(0.6, hat="xoxoxoxo", kick="x...x..."), lead("bells", "b4--- g#4--- | e4------- | c#5--- a4--- | b4-------", 0.5))
    p.play(ca, lead("flute", a, 1.1), lead("fiddle", a, 0.6), c, bs, comp("marcato", "x.xxx.xx", 0.36, 3, 60, 0.4), kit(0.7, **FAST))
    p.play(ca, lead("strings", a, 0.7), lead("glock", a, 0.4), c, bs, pad("horn", 0.4, 3, 57), comp("marcato", "x.xxx.xx", 0.36, 3, 60, 0.4), kit(0.7, **FAST), kit(0.7, tamb="xoxoxoxo", crash="x.......|........|........|........"))
    p.play("A | B | G#m | C#m | A | B | E | B7", lead("horn", "c#5--- e5--- | d#5--- b4--- | b4--- d#5--- | e5------- | c#5--- a4--- | d#5--- f#5--- | e5------- | f#5--- a4---", 0.85), lead("flute", "r---- c#6 e6 c#6 | r---- b5 f#5 b5 | r---- b5 d#6 b5 | r---- g#5 e5 g#5 | r---- c#6 e6 c#6 | r---- f#5 b5 f#5 | g#5 b5 e6 b5 g#5 b5 e5 g#5 | a5- f#5- d#5---", 0.55), c, bs, pad("strings", 0.4, 3, 60), kit(0.7, **FAST))


@piece("duel", 150, room=(1.3, 4800), level=-16.5)
def _(p):
    ca = "Dm | Bb | C | Dm | Dm | Bb | Gm | A"
    a = "d5- r d5 f5- a5- | bb5-- a5 f5- d5- | g5- r g5 e5- c5- | f5-- e5 d5--- | a5- r a5 d6- c6- | bb5-- a5 f5--- | g5- bb5- a5- g5- | e5--- c#5---"
    cb = "F | C | Gm | Dm | Bb | F | Gm | A7"
    b = "a5-- g5 f5- c5- | g5-- f5 e5- c5- | bb4- d5- g5- bb5- | a5------ r | d6-- c6 bb5- f5- | c6-- bb5 a5- f5- | bb5- a5- g5- d5- | e5- a5- c#6---"
    o = arp("marcato", "0.0120210.012021", 0.44, 50, 0.2)
    bs = bass("upright", "11.11.1.", 0.9, 33)
    p.play(ca, lead("brass", a, 0.95), o, bs, comp("piano", "x..x..x.", 0.4, 3, 58, 0.5), kit(0.8, **FAST), kit(0.8, crash="x.......|........|........|........"))
    p.play(ca, lead("strings", a, 0.8, second="strings"), lead("flute", a, 0.4, oct=1), o, bs, comp("horn", "x..x..x.", 0.38, 3, 58, 0.5), kit(0.8, **FAST))
    p.play(cb, lead("horn", b, 0.95, oct=-1), lead("fiddle", b, 0.7), o, bs, pad("strings", 0.36, 3, 60), kit(0.8, kick="x..x..x.", snare="....x..o", hat="xoxoxoxo", tamb="..x...x."))
    p.play(ca, lead("brass", a, 0.85, second="brass"), lead("fiddle", a, 0.55), o, bs, comp("piano", "x..x..x.", 0.4, 3, 58, 0.5), pad("choir", 0.28, 3, 60), kit(0.8, **FAST), kit(0.8, crash="x.......|........|........|........"))


@piece("boss", 164, room=(1.7, 4500), level=-16)
def _(p):
    ca = "Cm | Cm | Ab | Bb | Cm | Cm | Db | G"
    a = "c5- r g4 c5- eb5- | d5- r bb4 g4--- | eb5- r c5 ab4- c5- | d5- r f5 bb5- ab5- | g5- r eb5 c5- g5- | f5- eb5- d5- eb5- | f5-- ab5 db5--- | d5- b4- g4---"
    cb = "Ab | Eb | Fm | Cm | Ab | Bb | G | G"
    b = "c6-- bb5 ab5- eb5- | bb5-- ab5 g5- eb5- | ab5-- g5 f5- c5- | g5------ r | c5- eb5- ab5- c6- | bb5-- ab5 f5- d5- | g5- f5- d5- b4- | g4- b4- d5- g5-"
    o = arp("marcato", "0010012000100210", 0.46, 48, 0.2)
    bs = [bass("tuba", "1..1..1.", 0.6, 31), bass("upright", "11111111", 0.8, 31)]
    dr = kit(0.85, kick="x..x..x.", snare="....x..x", hat="xoxoxoxo", timpani="1......5")
    st = comp("choir", "X-------|x-------", 0.36, 3, 60, 0.9)
    p.play("Cm | Cm | Db | G", o, *bs, dr, st, kit(0.8, crash="x.......|........|........|........"))
    p.play(ca, lead("brass", a, 0.95), o, *bs, dr)
    p.play(ca, lead("strings", a, 0.75, second="strings"), lead("horn", a, 0.8, oct=-1), o, *bs, dr, st)
    p.play(cb, lead("choir", b, 0.7), lead("fiddle", b, 0.6), pad("horn", 0.4, 3, 55), o, *bs, dr, kit(0.8, crash="x.......|........|........|........"))
    p.play(cb, lead("brass", b, 0.8), lead("strings", b, 0.6), lead("flute", b, 0.35, oct=0), o, *bs, dr, st)


@piece("finale", 152, room=(2.0, 4800), level=-16)
def _(p):
    o = arp("marcato", "0.0120210.012021", 0.42, 50, 0.2)
    bs = [bass("tuba", "1..1..5.", 0.55, 31), bass("upright", "11.11.1.", 0.85, 31)]
    dr = kit(0.8, kick="x..x..x.", snare="....x..x", hat="xoxoxoxo", timpani="1.......")
    cr = kit(0.8, crash="x.......|........|........|........")
    p.play("Em | Cmaj7 | D | Em", lead("bells", "d5 b4 a4 g4 | b4 d5 g4 a4 | r--- | r---", 0.6, 1), o, *bs, kit(0.8, tom="1..h1.h.|1..h1.hh"))
    p.play("Em7 | G | Cmaj7 | D | Em7 | G/B | Am7 | D7sus4 D7", lead("horn", SONG_A, 1.0, 1), o, *bs, dr, pad("strings", 0.36, 3, 62), cr)
    p.play(CHORDS_B, lead("strings", SONG_B, 0.8, 1, 1), lead("horn", SONG_B, 0.8, 1), o, *bs, dr, pad("choir", 0.34, 3, 62))
    p.play(CHORDS_A, lead("choir", SONG_A, 0.8, 1), lead("brass", SONG_A, 0.75, 1), lead("glock", SONG_A, 0.25, 1, 1), o, *bs, dr, cr, arp("harp", "0243546576453423", 0.45, 48, 0.5))
    p.play(CHORDS_B, lead("choir", SONG_B, 0.7, 1), lead("brass", SONG_B, 0.8, 1, second="brass"), lead("strings", SONG_B, 0.6, 1, 1), o, *bs, dr, cr)


@piece("victory", 132, room=(1.4, 5200), level=-17.5)
def _(p):
    p.play("G C | D", lead("brass", "d5 b4 a4 g4 c5- e5- | d5-- f#5 a5--- ", 1.0, second="brass"), bass("tuba", "1---1---|1-1-1---", 0.7, 34), kit(0.8, snare="x.xxx.xx|x.x.xxxx", timpani="1...1...|1.......", crash="x.......|x......."))
    ca = "G | Em7 | C | D7"
    a = "g5-- d5 b4- d5- | g5- a5- b5- g5- | e5-- g5 c6- g5- | a5- f#5- d5---"
    gt = comp("guitar", "..xx.xx.", 0.5, 3, 62, 0.5, 0.008)
    dr = kit(0.7, kick="x...x...", brush="..x...x.", shaker="xoxoxoxo")
    p.play(ca, lead("flute", a, 0.9), gt, bass("upright", "1--11-5-", 0.8), dr)
    p.play("G | Em7 | C D7 | G", lead("flute", "g5-- d5 b4- d5- | g5- a5- b5- g5- | e5- g5- f#5- a5- | g5--- r---", 0.8, second="clarinet"), lead("glock", "g5-- d5 b4- d5- | g5- a5- b5- g5- | e5- g5- f#5- a5- | g5--- r---", 0.3), gt, bass("upright", "1--11-5-", 0.8), dr)


@piece("evolve", 112, room=(2.6, 5500), wet=1.1, level=-19)
def _(p):
    h = arp("harp", "0123456789876543", 0.6, 48, 0.6)
    p.play("C | D/C | C | D/C | Eb | F/Eb | G | G", h, pad("strings", 0.5, 3, 60), arp("celesta", "7.8.9.8.7.6.7.8.", 0.4, 60), lead("horn", "g4------- | f#4------- | g4------- | a4------- | bb4------- | c5------- | d5------- | b4-------", 0.6), bass("sub", "1-------", 0.45, 36), kit(0.6, timpani="1......."))


@piece("festival", 140, room=(1.2, 5500), level=-17.5)
def _(p):
    ca = "G | D7 | G | D7 | G | C | D7 | G"
    a = "d5 g5 b5 g5 d5- b4- | c5 f#5 a5 f#5 c5- a4- | b4 d5 g5 d5 b5- g5- | a5- f#5- d5--- | d5 g5 b5 g5 d5- g5- | e5 g5 c6 g5 e5- c5- | d5 f#5 a5 c6 b5 a5 g5 f#5 | g5- d5- g5- r-"
    cb = "C | G | D7 | G | C | G/B | A7 | D7"
    b = "e5-- f5 g5- e5- | d5-- g5 b5--- | a5- f#5- d5- c5- | b4- d5- g5--- | e5-- g5 c6- g5- | d5-- g5 b5- g5- | c#5- e5- g5- e5- | f#5- a5- c6- a5-"
    oom = [bass("tuba", "1-5-1-5-", 0.7, 34), comp("accordion", ".x.x.x.x", 0.36, 3, 62, 0.4)]
    dr = kit(0.8, kick="x...x...", snare="..x...xo", tamb="xoxoxoxo", clap="..x...x.")
    p.play(ca, lead("whistle", a, 0.9), *oom, kit(0.6, tamb="xoxoxoxo", kick="x...x..."))
    p.play(ca, lead("brass", a, 0.75), lead("whistle", a, 0.5, oct=0), *oom, dr)
    p.play(cb, lead("fiddle", b, 0.85, second="fiddle"), *oom, dr, pad("horn", 0.32, 2, 57))
    p.play(ca, lead("fiddle", a, 0.7), lead("whistle", a, 0.6), lead("glock", a, 0.25), *oom, dr, kit(0.7, crash="x.......|........|........|........"))


# ---------------------------------------------------------------- into files
def bake(name):
    p = PIECES[name]()
    x = p.render()
    raw = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    f = os.path.join(OUT, name + ".ogg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(Y.SR), "-ac", "2", "-i", "-", "-ar", "24000", "-c:a", "libvorbis", "-q:a", "0", "-map_metadata", "-1", f], input=raw, check=True)
    return name, len(x) / Y.SR, os.path.getsize(f), float(np.abs(x).max()), Y.loudness(x), p.warn, len(p.ev)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(PIECES)
    size = 0
    with Pool(4) as pool:
        for n, sec, b, peak, loud, warn, ev in pool.imap_unordered(bake, names):
            size += b
            print("%-12s %5.1f s %4d kB  peak %.2f  %5.1f dB  %4d notes" % (n, sec, b // 1024, peak, loud, ev), flush=True)
            for w in warn:
                print("      check", w)
    print("%d pieces, %.1f MB" % (len(names), size / 1e6))


if __name__ == "__main__":
    main()
