"""Icons for the bag, the menus and the map, 48 x 48 pixels (build time only).

    python tools/icons_hd.py [sheet.png]      -> wildlings/assets/icons.bin
"""
import json
import math
import os
import struct
import sys
import zlib
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]

import numpy as np

import hd
from wildlings.data.items import ITEMS
from wildlings.data.moves import MOVES
from wildlings.data.types import TYPE_COLORS, TYPES

GOLD, SILVER, IRON, WOOD, PAPER = (244, 200, 88), (206, 212, 230), (128, 132, 156), (170, 116, 74), (248, 238, 210)
RED, BLUE, GREEN, YEL, PINK, PURP, ORANGE, BROWN = (226, 74, 74), (84, 144, 236), (104, 190, 92), (252, 214, 92), (246, 150, 180), (150, 110, 214), \
    (246, 146, 62), (150, 100, 70)
WHITE, DARK = (250, 250, 252), (58, 52, 84)
D = {}


def icon(*names, **kw):
    def deco(fn):
        for n in names:
            D[n] = (fn, n, kw)
        return fn
    return deco


class I:
    """Short names for the drawing functions; the box is 24 x 24 units."""

    def __init__(self):
        self.c = hd.Canvas(24, 24, 2.0)
        for n in ("ell", "cap", "chain", "box", "poly", "dell", "dcap", "dline", "dpoly"):
            setattr(self, n, getattr(self.c, n))

    def iell(self, x, y, rx, ry, ink, rot=0.0):
        self.c.iell(x * 2, y * 2, max(1.2, rx * 2), max(1.2, ry * 2), ink, rot=rot)

    def iline(self, pts, w, ink):
        self.c.iline([(a * 2, b * 2) for a, b in pts], w * 2, ink)

    def m(self, col, surf="smooth", glow=False):
        return self.c.material(col, glow, surf)

    def star(self, x, y, r, m, r2=0.45, n=5, rot=-math.pi / 2, **kw):
        pts = []
        for k in range(n * 2):
            a, q = rot + k * math.pi / n, r if k % 2 == 0 else r * r2
            pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
        return self.poly(pts, m, **kw)

    def note(self, x, y, m, s=1.0, two=False):
        self.ell(x, y, 2.6 * s, 1.9 * s, m, rot=-0.4)
        self.cap(x + 2.2 * s, y - 0.6 * s, x + 2.2 * s, y - 10 * s, 0.7 * s, 0.7 * s, m, join=True)
        if two:
            self.ell(x + 8 * s, y - 1.6 * s, 2.6 * s, 1.9 * s, m, rot=-0.4, join=True)
            self.cap(x + 10.2 * s, y - 2.2 * s, x + 10.2 * s, y - 11.6 * s, 0.7 * s, 0.7 * s, m, join=True)
            self.poly([(x + 1.5 * s, y - 10.6 * s), (x + 10.9 * s, y - 12.6 * s), (x + 10.9 * s, y - 9.4 * s), (x + 1.5 * s, y - 7.4 * s)], m, join=True)
        else:
            self.cap(x + 2.2 * s, y - 10 * s, x + 6 * s, y - 6.6 * s, 1.0 * s, 0.5 * s, m, join=True)

    def jar(self, x, y, w, h, m, lid, fill=None, level=0.7):
        g = self.m((214, 236, 246), "gloss")
        self.box(x - w / 2, y - h, w, h, g if fill is None else m, 2.2)
        if fill is not None:
            self.box(x - w / 2 + 0.2, y - h, w - 0.4, h * (1 - level), g, 1.6, bias=0.2)
        self.box(x - w / 2 - 0.4, y - h - 2.6, w + 0.8, 3.6, lid, 1.2, bias=0.1)


def TC(t):
    return TYPE_COLORS[t]


# ---------------------------------------------------------------- items
@icon(*[n for n, d in ITEMS.items() if d["kind"] == "orb"])
def orb(i, n, kw):
    d = ITEMS[n]
    glass, gold = i.m(hd.mix(d["color"], (255, 255, 255), 0.12), "gloss"), i.m(GOLD, "metal")
    i.ell(12, 12.6, 9.4, 9.4, glass)
    in_ = i.m(hd.mix(d["color"], (255, 255, 255), 0.62), "smooth", True)
    sp = d.get("special")
    if sp == "swift":
        i.poly([(13.5, 6.5), (8.6, 13.6), (11.8, 13.6), (10.6, 19), (15.8, 11.6), (12.4, 11.6)], in_, line=False)
    elif sp == "moon":
        i.ell(12, 13, 4.6, 4.6, in_, line=False)
        i.ell(14, 11.8, 3.8, 3.8, glass, line=False)
    elif sp == "prism":
        for k, c in enumerate((RED, YEL, GREEN, BLUE)):
            i.cap(7.6 + k * 2.9, 17 - abs(k - 1.5), 7.6 + k * 2.9, 9.4 + abs(k - 1.5), 0.9, 0.9, i.m(hd.mix(c, WHITE, 0.3)), line=False)
    elif sp == "tide":
        i.chain([(6.4, 14, 0.9), (9, 11.6, 1.2), (12, 14, 1.2), (15, 11.6, 1.2), (17.6, 14, 0.9)], in_, line=False)
    elif sp == "sleep":
        i.note(10.6, 16, in_, 0.7)
    elif sp == "patience":
        i.poly([(8.6, 8.4), (15.4, 8.4), (12, 13)], in_, line=False)
        i.poly([(8.6, 17.6), (15.4, 17.6), (12, 13)], in_, line=False)
    elif sp == "home":
        i.poly([(7, 13), (12, 8.4), (17, 13)], in_, line=False)
        i.box(8.8, 13, 6.4, 4.4, in_, 0.3, line=False)
    elif n == "Glow Orb":
        i.ell(12, 13, 3.6, 3.6, in_, line=False)
    elif n == "Star Orb":
        i.star(12, 13.2, 4.8, in_, line=False)
    elif n == "Aria Orb":
        i.note(9.6, 16.4, in_, 0.75, True)
    else:
        i.ell(12, 13.4, 2.2, 2.2, in_, line=False)
    i.iell(8.4, 8.4, 2.2, 1.4, i.c.ink("hl", WHITE), rot=-0.6)
    i.box(8.8, 1.6, 6.4, 3.6, gold, 1.2)
    i.ell(12, 1.9, 1.6, 1.4, gold)


@icon("Honey Drop", "Honeycomb", "Royal Honey", "Wild Honey")
def honey(i, n, kw):
    h = i.m((250, 180, 50), "gloss")
    if n == "Honey Drop":
        i.poly([(12, 2.6), (15, 8), (18.4, 13.4), (17.4, 18.6), (12, 21.4), (6.6, 18.6), (5.6, 13.4), (9, 8)], h)
        i.iell(9, 13.6, 1.3, 2.4, i.c.ink("hl", WHITE), rot=0.3)
    elif n == "Honeycomb":
        for x, y in ((7, 8), (14, 7), (10.6, 13.4), (17.4, 13), (7, 18.6), (14, 19)):
            i.star(x, y, 3.8, h, 0.9, 6, 0)
            i.dell(x, y, 1.8, 1.8, i.m((206, 126, 30)), tone=-0.4)
    else:
        lid = i.m(GOLD if n == "Royal Honey" else RED, "metal" if n == "Royal Honey" else "cloth")
        i.jar(12, 21.4, 14, 14, h, lid, 1, 0.82)
        i.box(7.2, 12, 9.6, 5.4, i.m(PAPER), 0.6)
        i.ell(12, 14.6, 1.8, 1.8, h)
        if n == "Royal Honey":
            g = i.m(GOLD, "metal")
            i.poly([(7.6, 5), (7, 1), (9.8, 3), (12, 0.8), (14.2, 3), (17, 1), (16.4, 5)], g)


@icon("Sunpetal Tea", "Mood Tea")
def tea(i, n, kw):
    c = i.m(WHITE, "gloss")
    i.ell(18.2, 12.6, 3.2, 3.4, c)
    i.dell(18.2, 12.6, 1.5, 1.8, i.m((120, 130, 160)))
    i.poly([(4, 9), (17.6, 9), (16.4, 17), (13.6, 19.4), (8, 19.4), (5.2, 17)], c)
    i.ell(10.8, 9.2, 6.8, 2.2, i.m((214, 130, 60) if n == "Sunpetal Tea" else (190, 110, 200)))
    i.ell(10.8, 20.6, 7.6, 1.6, c)
    if n == "Sunpetal Tea":
        for k in range(6):
            a = k * math.pi / 3
            i.ell(10.8 + math.cos(a) * 2.4, 9 + math.sin(a) * 1.0, 1.4, 0.9, i.m(YEL), rot=a, line=False)
    s = i.m((236, 240, 250))
    for x in (8, 13):
        i.chain([(x, 6.4, 0.5), (x + 1, 4.6, 0.6), (x, 2.6, 0.4)], s, line=False)


@icon("Waking Bell", "Dawn Bell", "Echo Bell", "Quiet Bell", "Gold Bell", "chime")
def bell(i, n, kw):
    col = {"Waking Bell": SILVER, "Dawn Bell": GOLD, "Echo Bell": (110, 196, 190), "Quiet Bell": (170, 160, 220), "Gold Bell": GOLD, "chime": GOLD}[n]
    m = i.m(col, "metal")
    i.ell(12, 20, 2, 2, i.m(hd.mix(col, DARK, 0.4)))
    i.poly([(12, 4), (16, 5.6), (17.6, 11), (18.4, 16), (21, 18.6), (3, 18.6), (5.6, 16), (6.4, 11), (8, 5.6)], m, h=0.9)
    i.dcap(5.6, 16.2, 18.4, 16.2, 0.6, i.m(hd.mix(col, DARK, 0.45)))
    i.ell(12, 3.4, 1.8, 1.6, m)
    if n == "Dawn Bell":
        for a in (-0.9, 0, 0.9):
            i.cap(12 + math.sin(a) * 3.4, 1.8 - math.cos(a) * 0.4, 12 + math.sin(a) * 5.6, 0.6 - math.cos(a) * 0.4, 0.5, 0.3, i.m(YEL))
    if n in ("Quiet Bell",):
        i.dell(12, 11.6, 2.4, 2.4, i.m((90, 80, 150)))
    if n in ("chime", "Gold Bell"):
        i.dcap(8.4, 9.4, 15.6, 9.4, 0.5, i.m((180, 120, 40)))
    i.iell(9.2, 8.6, 0.9, 2.6, i.c.ink("hl", WHITE), rot=0.2)


@icon("Breath Mint", "River Herb", "Sourleaf", "Kelp", "Sunbather")
def herb(i, n, kw):
    col = {"Breath Mint": (110, 214, 160), "River Herb": (90, 170, 110), "Sourleaf": (170, 210, 80), "Kelp": (70, 130, 90)}.get(n, GREEN)
    m, v = i.m(col, "leaf"), i.m(hd.mix(col, DARK, 0.3))
    i.cap(12, 22, 12, 8, 0.8, 0.6, v)
    sets = ((12, 7, 0, 5.4), (7.6, 13, -0.9, 4.8), (16.4, 13, 0.9, 4.8), (8.4, 18.4, -1.2, 3.6), (15.6, 18.4, 1.2, 3.6))
    if n == "Kelp":
        for x, s in ((7, 1), (12, -1), (17, 1)):
            i.chain([(x, 22, 1.6), (x + 1.6 * s, 17, 2.0), (x - 1.2 * s, 11, 2.0), (x + 1.4 * s, 5, 1.4), (x, 2, 0.6)], m)
        return
    for x, y, a, r in sets:
        i.ell(x, y, r * 0.52, r, m, rot=a)
        i.dcap(x - math.sin(a) * r * 0.7 * -1, y + math.cos(a) * r * 0.7, x + math.sin(a) * r * 0.7, y - math.cos(a) * r * 0.7, 0.28, v)


@icon("Courage Candy", "Stone Cookie", "Wind Candy", "Bond Treat", "Voice Drops")
def candy(i, n, kw):
    if n == "Stone Cookie":
        b = i.m((190, 178, 160), "rock")
        i.ell(12, 12.6, 9.2, 8.6, b)
        for x, y in ((9, 9), (14.6, 10), (10.4, 15.4), (15.6, 15.6), (7, 13)):
            i.ell(x, y, 1.3, 1.1, i.m((110, 90, 90)))
    elif n == "Bond Treat":
        b = i.m((222, 162, 96), "speck")
        i.ell(8.6, 9.6, 4.6, 4.4, b)
        i.ell(15.4, 9.6, 4.6, 4.4, b, join=True)
        i.poly([(4.6, 11.6), (19.4, 11.6), (12, 20.8)], b, join=True)
        i.dell(8.4, 9, 1.8, 1.4, i.m(PINK))
        i.dell(15.6, 9, 1.8, 1.4, i.m(PINK))
    elif n == "Voice Drops":
        for x, y, c in ((8, 9, PINK), (15.6, 8, (130, 200, 240)), (11, 16, YEL), (18, 16, GREEN)):
            i.ell(x, y, 3.7, 3.3, i.m(c, "gloss"))
            i.iell(x - 1.2, y - 1.2, 0.8, 0.6, i.c.ink("hl", WHITE))
    else:
        c = i.m(RED if n == "Courage Candy" else (120, 210, 240), "gloss")
        w = i.m(YEL if n == "Courage Candy" else WHITE)
        i.poly([(7, 12), (2, 7.4), (3, 12), (1.6, 16.4)], w)
        i.poly([(17, 12), (22, 7.4), (21, 12), (22.4, 16.4)], w)
        i.ell(12, 12, 6, 6, c)
        i.dcap(8.6, 15.4, 13, 7, 0.9, w)
        i.dcap(12, 17, 16.4, 9, 0.9, w)
        i.iell(9.8, 9.2, 1.2, 0.8, i.c.ink("hl", WHITE), rot=-0.6)


@icon("Tuning Tonic", "Star Syrup", "Calm Spray")
def bottle(i, n, kw):
    col = {"Tuning Tonic": (250, 206, 90), "Star Syrup": (170, 110, 226), "Calm Spray": (120, 206, 214)}[n]
    m = i.m(col, "gloss")
    if n == "Calm Spray":
        i.box(6, 9, 12, 13, m, 2.4)
        g = i.m(GOLD, "metal")
        i.box(9.6, 5, 4.8, 5, g, 0.8)
        i.ell(18.6, 5, 3.2, 2.8, i.m(PINK, "cloth"))
        i.cap(13, 5.4, 16, 5.2, 0.7, 0.7, g)
        i.dell(12, 16, 3, 3, i.m(WHITE))
    else:
        i.ell(12, 15, 7.4, 6.8, m)
        i.box(10, 4, 4, 7, m, 0.8)
        i.box(9.4, 1.6, 5.2, 3.6, i.m(WOOD), 0.8)
        l = i.m(PAPER)
        i.ell(12, 15.4, 3.9, 3.7, l)
        if n == "Star Syrup":
            i.star(12, 15.6, 2.9, i.m((236, 170, 60)), line=False)
        else:
            i.note(11, 17.2, i.m((150, 90, 40)), 0.42)
    i.iell(8.2, 12.2, 0.8, 1.8, i.c.ink("hl", WHITE), rot=0.3)


@icon("Sweet Incense")
def incense(i, n, kw):
    i.poly([(4, 15), (20, 15), (17.4, 21), (6.6, 21)], i.m((196, 120, 90), "gloss"))
    i.ell(12, 15, 8, 1.8, i.m((110, 80, 70)))
    i.cap(12, 15, 14.6, 6, 0.6, 0.6, i.m((110, 70, 90)))
    i.ell(14.7, 5.6, 1.0, 1.0, i.m(ORANGE, "smooth", True))
    i.chain([(14.6, 4, 0.5), (12, 3, 0.8), (13.4, 1.4, 0.4)], i.m((226, 200, 240)), line=False)


@icon(*[n for n, d in ITEMS.items() if d["kind"] == "held" and "type" in d])
def charm(i, n, kw):
    t = ITEMS[n]["type"]
    i.chain([(5, 2, 0.6), (8, 6, 0.6), (12, 7.4, 0.6), (16, 6, 0.6), (19, 2, 0.6)], i.m((130, 96, 80), "cloth"))
    i.ell(12, 14, 8.2, 8.2, i.m(GOLD, "metal"))
    i.ell(12, 14, 6.4, 6.4, i.m(TC(t), "gloss"))
    symbol(i, t, 12, 14, 0.62, i.m(hd.mix(TC(t), WHITE, 0.72)))


def symbol(i, t, x, y, s, m):
    """A sign for every type."""
    p = lambda *q: [(x + a * s, y + b * s) for a, b in q]
    kw = dict(line=False)
    if t == "FIRE":
        i.poly(p((0, -7), (3.4, -2), (5, 2), (3, 6), (0, 7), (-3, 6), (-5, 2), (-2.6, -0.6), (-2, -3.4)), m, **kw)
    elif t == "WATER":
        i.poly(p((0, -7), (4, -0.6), (5, 3), (3, 6.4), (0, 7), (-3, 6.4), (-5, 3), (-4, -0.6)), m, **kw)
    elif t == "GRASS":
        i.poly(p((-5.6, 5.6), (-5, -2), (0, -6), (6, -6), (5.6, 0), (2, 5), (-3.4, 5)), m, **kw)
    elif t == "VOLT":
        i.poly(p((2, -7), (-5, 1), (-0.6, 1), (-2, 7), (5, -1.4), (0.8, -1.4)), m, **kw)
    elif t == "STONE":
        i.poly(p((-5.6, 5), (-6, 0), (-2, -5.4), (3, -5), (6, 0), (5, 5)), m, **kw)
    elif t == "EARTH":
        i.poly(p((-7, 5.4), (-3, -2), (-0.6, 1), (2.6, -5), (7, 5.4)), m, **kw)
    elif t == "GALE":
        i.chain([(x - 6 * s, y - 2 * s, 0.9 * s), (x + 2 * s, y - 2 * s, 1.2 * s), (x + 5 * s, y - 4.4 * s, 1.1 * s), (x + 2.4 * s, y - 6 * s, 0.7 * s)], m, **kw)
        i.chain([(x - 5 * s, y + 2 * s, 0.9 * s), (x + 4 * s, y + 2 * s, 1.2 * s), (x + 6 * s, y + 4.6 * s, 1.0 * s), (x + 3 * s, y + 5.6 * s, 0.7 * s)], m, **kw)
    elif t == "FROST":
        for k in range(3):
            a = k * math.pi / 3
            i.cap(x + math.cos(a) * 6.4 * s, y + math.sin(a) * 6.4 * s, x - math.cos(a) * 6.4 * s, y - math.sin(a) * 6.4 * s, 0.95 * s, 0.95 * s, m, **kw)
    elif t == "BUG":
        i.ell(x, y + 2 * s, 3.6 * s, 4.6 * s, m, **kw)
        i.ell(x, y - 3.6 * s, 2.2 * s, 1.9 * s, m, **kw)
        for q in (-1, 1):
            i.cap(x + q * 1.2 * s, y - 5 * s, x + q * 4 * s, y - 7 * s, 0.6 * s, 0.6 * s, m, **kw)
    elif t == "TOXIC":
        for a, b, r in ((-2.4, 2, 3.6), (3, 3.4, 2.6), (1.6, -3.4, 2.4)):
            i.ell(x + a * s, y + b * s, r * s, r * s, m, **kw)
    elif t == "BRAWL":
        i.box(x - 5 * s, y - 4 * s, 10 * s, 8.6 * s, m, 2 * s, **kw)
        i.cap(x - 5 * s, y + 1.4 * s, x + 1 * s, y + 1.4 * s, 1.5 * s, 1.5 * s, m, **kw)
    elif t == "METAL":
        i.star(x, y, 6.8 * s, m, 0.72, 8, **kw)
        i.dell(x, y, 2.2 * s, 2.2 * s, i.m(TC(t)))
    elif t == "SHADE":
        i.ell(x, y, 6 * s, 6 * s, m, **kw)
        i.dell(x + 2.6 * s, y - 1.6 * s, 4.8 * s, 4.8 * s, i.m(TC(t)))
    elif t == "MYSTIC":
        i.star(x, y, 7 * s, m, 0.36, 4, **kw)
    elif t == "SPIRIT":
        i.poly(p((-5, 6), (-5, -2), (-2.6, -6), (2.6, -6), (5, -2), (5, 6), (2.6, 3.8), (0, 6), (-2.6, 3.8)), m, **kw)
    elif t == "DRAKE":
        i.poly(p((-6, -5), (0, -1.6), (6, -5), (4.4, 2), (0, 6.6), (-4.4, 2)), m, **kw)
    else:
        i.ell(x, y, 5 * s, 5 * s, m, **kw)
        i.dell(x, y, 2.4 * s, 2.4 * s, i.m(TC(t)))


@icon("Honey Pin", "Grit Band", "Feather Anklet", "Iron Plate", "Moon Bead", "Frost Fang", "Leaf Brooch", "Tuning Fork", "Lucky Clover", "Berry Pouch",
      "Glass Heart", "Ember Heart", "Big Drum", "Rain Cape", "Study Beads", "Friend Ribbon", "Stay Stone")
def held(i, n, kw):
    g = i.m(GOLD, "metal")
    if n == "Honey Pin":
        i.star(12, 12, 9, g, 0.9, 6, 0)
        i.star(12, 12, 6.4, i.m((250, 180, 50), "gloss"), 0.9, 6, 0)
        i.iell(9.8, 9.6, 1.4, 0.9, i.c.ink("hl", WHITE), rot=-0.6)
    elif n == "Grit Band":
        r = i.m(RED, "cloth")
        i.ell(12, 9.6, 9.8, 7, r)
        i.dell(12, 8.6, 7, 4.2, i.m((110, 30, 50)))
        i.poly([(9.6, 14), (4.6, 22), (8.6, 22), (12, 16)], r)
        i.poly([(14.4, 14), (19.4, 22), (15.4, 22), (12, 16)], r)
        i.star(12, 14, 4, g)
    elif n == "Feather Anklet":
        i.ell(12, 6, 8, 3.6, i.m((150, 110, 80), "cloth"))
        i.dell(12, 5.8, 5.6, 1.9, i.m((60, 50, 70)))
        for x, a, c in ((7, 0.25, WHITE), (12, 0, (130, 200, 240)), (17, -0.25, WHITE)):
            i.ell(x, 15, 2.2, 6.4, i.m(c, "feather"), rot=a)
    elif n == "Iron Plate":
        i.poly([(4, 4), (12, 2), (20, 4), (19, 14), (12, 22), (5, 14)], i.m(IRON, "metal"))
        for x, y in ((6.6, 6), (17.4, 6), (12, 18.6)):
            i.ell(x, y, 1.1, 1.1, g)
        i.dcap(12, 5, 12, 16, 0.6, i.m((90, 94, 116)))
    elif n == "Moon Bead":
        i.chain([(4, 3, 0.5), (8, 6, 0.5), (12, 7, 0.5), (16, 6, 0.5), (20, 3, 0.5)], i.m((110, 100, 150)))
        b = i.m((214, 220, 250), "gloss", True)
        i.ell(12, 14, 7, 7, i.m((90, 100, 180), "gloss"))
        i.ell(11, 14, 4.4, 4.8, b, line=False)
        i.ell(13.6, 13, 3.8, 4.2, i.m((90, 100, 180), "gloss"), line=False)
    elif n == "Frost Fang":
        i.chain([(7, 3, 0.5), (12, 5, 0.5), (17, 3, 0.5)], i.m((110, 90, 90)))
        i.poly([(7.4, 5), (16.6, 5), (15, 13), (12, 22), (9, 13)], i.m((206, 236, 252), "ice"))
        i.box(7, 3.6, 10, 3.4, g, 0.8)
    elif n == "Leaf Brooch":
        m = i.m(GREEN, "leaf")
        i.poly([(3, 21), (3.4, 12), (8, 5.6), (14, 3), (21, 3), (21, 10), (18.4, 16), (12, 20.6)], m)
        i.dcap(4, 20, 19, 5, 0.6, g)
        i.ell(12, 12, 2.6, 2.6, i.m(RED, "gloss"))
    elif n == "Tuning Fork":
        s = i.m(SILVER, "metal")
        i.chain([(7.6, 2, 1.5), (7.6, 9, 1.5), (9, 12.6, 1.6), (12, 14, 1.7), (15, 12.6, 1.6), (16.4, 9, 1.5), (16.4, 2, 1.5)], s)
        i.cap(12, 14, 12, 20, 1.5, 1.5, s, join=True)
        i.ell(12, 21, 2.2, 2, i.m(BLUE, "gloss"))
    elif n == "Lucky Clover":
        m = i.m((96, 190, 90), "leaf")
        i.cap(12, 12, 15, 22, 0.8, 0.8, i.m((70, 140, 70)))
        for a in range(4):
            b = math.pi / 4 + a * math.pi / 2
            x, y = 12 + math.cos(b) * 5, 10.6 + math.sin(b) * 5
            i.ell(x, y, 4.1, 4.1, m)
            i.dell(x, y, 1.6, 1.6, i.m((170, 230, 140)), soft=True)
    elif n == "Berry Pouch":
        i.ell(12, 15, 8.4, 6.8, i.m((190, 130, 80), "cloth"))
        i.poly([(7, 9.4), (5.6, 4), (18.4, 4), (17, 9.4)], i.m((190, 130, 80), "cloth"))
        i.cap(7, 9.4, 17, 9.4, 0.9, 0.9, i.m(RED))
        for x, y in ((9.4, 4), (12.6, 3), (15, 4.4)):
            i.ell(x, y, 2, 2, i.m((214, 60, 90), "gloss"))
    elif n in ("Glass Heart", "Ember Heart", "Friend Ribbon"):
        if n == "Friend Ribbon":
            c = i.m(PINK, "cloth")
            i.poly([(12, 11), (5, 22), (9, 21), (12, 15)], c)
            i.poly([(12, 11), (19, 22), (15, 21), (12, 15)], c)
            i.ell(6.6, 9, 5.4, 4.4, c, rot=0.3)
            i.ell(17.4, 9, 5.4, 4.4, c, rot=-0.3)
            i.ell(12, 10, 2.6, 2.8, i.m((230, 100, 140), "cloth"))
            return
        c = i.m((186, 226, 246) if n == "Glass Heart" else (236, 84, 50), "ice" if n == "Glass Heart" else "gloss", n == "Ember Heart")
        i.ell(7.8, 9, 5.4, 5.4, c)
        i.ell(16.2, 9, 5.4, 5.4, c, join=True)
        i.poly([(3, 11.4), (21, 11.4), (12, 22)], c, join=True)
        i.iell(6.6, 7.4, 1.6, 1.1, i.c.ink("hl", WHITE), rot=-0.6)
        if n == "Glass Heart":
            i.iline([(13, 5), (11, 9.6), (14, 12), (12, 17)], 0.5, i.c.ink("crack", (90, 130, 170)))
        else:
            symbol(i, "FIRE", 12, 13, 0.6, i.m(YEL, "smooth", True))
    elif n == "Big Drum":
        i.box(4, 8, 16, 11, i.m(RED, "cloth"), 2)
        for k in range(4):
            i.dline([(4.6 + k * 4, 10), (6.6 + k * 4, 18), (8.6 + k * 4, 10)], 0.4, g)
        i.ell(12, 19, 8.2, 2.6, i.m(WOOD))
        i.ell(12, 8, 8.4, 3.2, i.m(WOOD))
        i.ell(12, 7.6, 7.2, 2.4, i.m(PAPER))
    elif n == "Rain Cape":
        c = i.m((250, 206, 80), "gloss")
        i.poly([(12, 3), (17, 7), (21, 20), (12, 22), (3, 20), (7, 7)], c)
        i.ell(12, 6, 4.6, 4.2, c)
        i.dell(12, 7, 2.8, 2.8, i.m((110, 80, 60)))
        i.ell(12, 12.6, 1.0, 1.0, g)
    elif n == "Study Beads":
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            i.ell(12 + math.cos(a) * 7.6, 10.4 + math.sin(a) * 7, 2.2, 2.2, i.m((BLUE, WHITE)[k % 2], "gloss"))
        i.ell(12, 20, 2.0, 2.6, i.m(RED, "cloth"))
    elif n == "Stay Stone":
        i.ell(12, 13.4, 9.2, 7.6, i.m((150, 152, 170), "rock"))
        i.dell(12, 13, 3.6, 3.6, i.m((90, 92, 112)))
        i.dcap(9.6, 13, 14.4, 13, 0.7, i.m(WHITE))


@icon(*[n for n, d in ITEMS.items() if d["kind"] == "crystal"], "Crystal Splinter", "Amber", "Song Shard")
def crystal(i, n, kw):
    col = ITEMS[n].get("color", {"Crystal Splinter": (190, 170, 250), "Amber": (250, 166, 50), "Song Shard": (130, 230, 230)}.get(n, WHITE))
    m = i.m(col, "ice")
    if n == "Amber":
        i.ell(12, 13, 8, 7.4, i.m(col, "gloss"))
        i.dell(13, 14, 2, 1.2, i.m((120, 60, 20)))
        i.iell(8.8, 9.6, 1.8, 1.2, i.c.ink("hl", WHITE), rot=-0.6)
        return
    if n in ("Crystal Splinter", "Song Shard"):
        i.poly([(10, 2), (16, 8), (14.6, 19), (10, 22), (7, 13)], m)
        i.dline([(10.4, 3), (11.4, 12), (10, 21)], 0.35, i.m(hd.mix(col, WHITE, 0.6)))
        if n == "Song Shard":
            i.note(17.4, 21, i.m(GOLD), 0.5)
        return
    i.poly([(3.6, 14), (6, 9), (9.4, 12), (9, 21), (5.4, 21)], m)
    i.poly([(20.4, 13), (17.6, 8), (14.6, 11), (15, 21), (19, 21)], m)
    i.poly([(8.4, 8), (12, 1.6), (15.8, 8), (15.4, 21.6), (8.8, 21.6)], m)
    t = {"Ember": "FIRE", "Tide": "WATER", "Leaf": "GRASS", "Spark": "VOLT", "Frost": "FROST", "Moon": "SHADE", "Sun": "MYSTIC", "Dusk": "SPIRIT"}[n.split()[0]]
    symbol(i, t, 12, 13.4, 0.5, i.m(hd.mix(col, WHITE, 0.8), "smooth", True))
    i.dline([(9.4, 8.6), (9.6, 20)], 0.4, i.m(hd.mix(col, WHITE, 0.7)))


@icon("Blank Score", *[n for n, d in ITEMS.items() if d["kind"] == "sheet"])
def sheet(i, n, kw):
    p = i.m(PAPER)
    i.poly([(5, 2), (19, 3), (20, 21), (4, 22)], p)
    ln = i.m((150, 130, 120))
    for k in range(5):
        i.dcap(6, 8.4 + k * 2, 18, 8.6 + k * 2, 0.22, ln)
    if n == "Blank Score":
        return
    c = i.m(hd.mix(TC(MOVES[ITEMS[n]["move"]]["type"]), DARK, 0.15))
    i.box(5.6, 3.4, 12.8, 2.6, c, 0.5)
    i.note(7.6, 17, c, 0.6)
    i.note(13.4, 15, c, 0.6)


@icon("Shining Star")
def shining(i, n, kw):
    i.star(12, 12.6, 11, i.m(YEL, "gloss", True))
    i.star(12, 12.8, 5.6, i.m((255, 246, 200), "smooth", True), line=False)


FRUIT = {"Sunmelon": YEL, "Blushberry": (240, 96, 130), "Moonplum": (130, 110, 210), "Pumpkin": ORANGE, "Desert Date": (150, 84, 50), "Bitter Nut": (160, 110, 60),
         "Snow Radish": (244, 244, 250), "Pepperroot": (226, 60, 44)}


@icon(*FRUIT)
def fruit(i, n, kw):
    m, leaf = i.m(FRUIT[n], "gloss"), i.m(GREEN, "leaf")
    if n == "Sunmelon":
        i.ell(12, 13.4, 8.8, 8, m)
        for a in (-5, 0, 5):
            i.dell(12 + a, 13.4, 0.8, 6.8, i.m((240, 150, 50)))
        i.cap(12, 6, 14, 2.6, 0.9, 0.6, i.m((110, 140, 60)))
        i.ell(16.4, 4, 3, 1.6, leaf, rot=0.3)
    elif n == "Blushberry":
        for x, y in ((8, 11), (15.6, 10.4), (11.8, 16.6)):
            i.ell(x, y, 4.2, 4.2, m)
            i.iell(x - 1.4, y - 1.4, 0.8, 0.6, i.c.ink("hl", WHITE))
        i.ell(9, 4.6, 3.4, 1.6, leaf, rot=0.4)
        i.ell(15.4, 4.4, 3.4, 1.6, leaf, rot=-0.4)
    elif n == "Moonplum":
        i.ell(12, 13.6, 8, 8, m)
        i.dell(9.4, 12, 2.6, 4, i.m((206, 200, 250)), soft=True)
        i.cap(12, 6, 13.4, 2, 0.8, 0.6, i.m(BROWN))
        i.ell(17, 4.4, 3.4, 1.6, leaf, rot=0.4)
    elif n == "Pumpkin":
        for x, r in ((6.4, 4.2), (17.6, 4.2), (9, 4.8), (15, 4.8), (12, 5)):
            i.ell(x, 14, r, 7, m)
        i.cap(12, 7.4, 13.4, 3, 1.3, 1.0, i.m((110, 130, 60)))
    elif n == "Desert Date":
        for x, y, a in ((8, 10, 0.4), (15, 9, -0.3), (12, 16, 0.1)):
            i.ell(x, y, 3.2, 4.8, m, rot=a)
        i.cap(12, 4, 12, 1.6, 0.7, 0.7, leaf)
    elif n == "Bitter Nut":
        i.ell(12, 14, 7.2, 7.4, m)
        i.poly([(4.4, 11), (7, 5), (12, 3), (17, 5), (19.6, 11), (12, 12.4)], i.m((110, 80, 60), "scale"))
        i.cap(12, 3.4, 12.6, 1.4, 0.8, 0.8, i.m(BROWN))
    elif n == "Snow Radish":
        i.poly([(6, 8), (18, 8), (17, 14), (12.6, 22.4), (7.6, 14)], m)
        i.dell(12, 9.6, 5, 1.6, i.m(PINK), soft=True)
        for a in (-0.6, 0, 0.6):
            i.ell(12 + a * 6, 4.4, 1.5, 4, leaf, rot=a)
    else:
        i.chain([(9, 6, 3.6), (9.6, 11, 3.4), (13, 16, 2.4), (18, 19.4, 0.8)], m)
        i.cap(8.4, 4, 8, 1.4, 1.0, 0.8, leaf)
        i.iell(8, 7, 0.8, 1.8, i.c.ink("hl", WHITE))


@icon("Wheat")
def wheat(i, n, kw):
    m = i.m((240, 200, 100))
    for x, a in ((7, -0.25), (12, 0), (17, 0.25)):
        bx, by = 12 + (x - 12) * 0.35, 22
        i.cap(bx, by, x, 8, 0.6, 0.5, i.m((206, 164, 80)))
        for k in range(4):
            y = 4 + k * 3
            for s in (-1, 1):
                i.ell(x - (x - bx) * k * 0.12 + s * 1.5, y, 1.2, 1.9, m, rot=s * 0.5 + a)
    i.cap(9, 16.4, 15, 16.4, 0.9, 0.9, i.m(RED))


@icon("Mushroom")
def mushroom(i, n, kw):
    i.poly([(9, 12), (15, 12), (16, 21), (8, 21)], i.m((246, 234, 214)))
    i.poly([(2.6, 12.6), (4.6, 6.4), (12, 2.6), (19.4, 6.4), (21.4, 12.6), (12, 14.4)], i.m((206, 120, 80), "gloss"))
    for x, y, r in ((8, 7.6, 1.7), (14.6, 6.4, 1.5), (17, 10.6, 1.2), (11.4, 11, 1.2)):
        i.dell(x, y, r, r * 0.8, i.m(PAPER))


@icon("Sea Salt", "Star Sand", "Volcano Ash")
def powder(i, n, kw):
    c = {"Sea Salt": WHITE, "Star Sand": (250, 226, 150), "Volcano Ash": (130, 126, 138)}[n]
    if n == "Sea Salt":
        i.box(6, 8, 12, 13.6, i.m((170, 210, 236), "gloss"), 2)
        i.box(6.4, 12, 11.2, 9, i.m(c, "speck"), 1.6)
        i.ell(12, 7, 6, 3, i.m(SILVER, "metal"))
        for x in (9.6, 12, 14.4):
            i.iell(x, 6.4, 0.5, 0.4, i.c.ink("h", (70, 70, 100)))
        return
    i.ell(12, 18, 9.8, 4, i.m(c, "speck"))
    i.poly([(4, 18), (9, 11), (12, 8.6), (15, 11), (20, 18), (12, 20)], i.m(c, "speck"), join=True)
    if n == "Star Sand":
        for x, y in ((7, 7), (17, 6), (12, 4)):
            i.star(x, y, 2.3, i.m(YEL, "smooth", True))


DISH = {"Traveller's Porridge": ("bowl", (240, 224, 190), PINK), "Basil's Ferry Soup": ("pot", (240, 170, 80), GREEN), "Pepper Stew": ("bowl", (206, 70, 40), YEL),
        "Bitter Nut Bread": ("bread", (196, 130, 70), None), "Sourleaf Salad": ("bowl", (150, 206, 80), RED), "Sunmelon Tart": ("tart", YEL, ORANGE),
        "Moonplum Pudding": ("pudding", (150, 120, 220), WHITE), "Mushroom Skewers": ("skewer", (206, 120, 80), None), "Honey Cake": ("cake", (246, 190, 90), WHITE),
        "Kelp Rolls": ("roll", (60, 110, 80), WHITE), "Pumpkin Pancakes": ("pancake", (240, 160, 80), YEL), "Radish Broth": ("bowl", (240, 230, 200), PINK),
        "Date Balls": ("balls", (150, 90, 60), WHITE), "Harvest Pie": ("tart", (206, 140, 80), (150, 90, 50)), "Festival Dumplings": ("dumpling", (250, 240, 224), None),
        "Grand Picnic": ("basket", (190, 130, 80), RED)}


@icon(*DISH)
def dish(i, n, kw):
    form, c, c2 = DISH[n]
    a, plate = i.m(c, "speck" if form in ("bread", "pancake") else "smooth"), i.m(WHITE, "gloss")
    b = i.m(c2 or c)
    if form in ("bowl", "pot"):
        q = i.m((90, 130, 190) if form == "bowl" else (90, 90, 112), "gloss")
        i.poly([(2.6, 11), (21.4, 11), (19, 18), (14.6, 21.4), (9.4, 21.4), (5, 18)], q)
        i.ell(12, 11, 9.4, 3.4, q)
        i.ell(12, 10.6, 8, 2.6, a)
        for x, y in ((8.6, 10), (13, 11), (15.8, 9.8)):
            i.ell(x, y, 1.6, 1.1, b)
        if form == "pot":
            for x in (2, 22):
                i.ell(x, 13, 1.6, 1.6, q)
        for x in (9, 14):
            i.chain([(x, 6.6, 0.5), (x + 1, 4.4, 0.6), (x, 2.2, 0.3)], i.m((236, 240, 250)), line=False)
    elif form == "bread":
        i.ell(12, 13.4, 9.6, 6.6, a)
        for x in (7.6, 12, 16.4):
            i.dcap(x - 1, 9.6, x + 1.4, 15, 0.8, i.m((246, 214, 150)))
    elif form == "tart":
        i.ell(12, 16.4, 10, 4.6, plate)
        i.poly([(3.6, 11), (20.4, 11), (18.6, 17), (5.4, 17)], i.m((222, 170, 100)))
        i.ell(12, 11, 8.6, 3.6, i.m((236, 190, 120)))
        i.ell(12, 10.6, 7, 2.6, a)
        for k in range(5):
            i.ell(7.6 + k * 2.2, 10.4 + (k % 2) * 0.8, 1.2, 0.8, b, line=False)
    elif form == "pudding":
        i.ell(12, 18.6, 9.6, 3.2, plate)
        i.poly([(7.6, 6), (16.4, 6), (18.6, 18), (5.4, 18)], i.m(c, "gloss"))
        i.ell(12, 6.4, 4.8, 2.2, b)
        i.ell(12, 3.6, 1.8, 1.8, i.m((130, 110, 210), "gloss"))
    elif form == "skewer":
        i.cap(3, 21, 21, 3, 0.5, 0.5, i.m(WOOD))
        for k in range(4):
            i.ell(6.4 + k * 3.8, 17.6 - k * 3.8, 2.7, 2.7, a if k % 2 == 0 else i.m(GREEN))
    elif form == "cake":
        i.ell(12, 19, 10, 3, plate)
        i.box(5, 9, 14, 10, a, 1.6)
        i.box(5, 13, 14, 1.8, b, 0.4)
        i.box(4.6, 7, 14.8, 4, b, 1.6)
        i.ell(12, 5.6, 1.9, 1.9, i.m(RED, "gloss"))
    elif form == "roll":
        i.ell(12, 18.6, 10, 3.2, plate)
        for x, y in ((7, 15), (16.6, 15), (12, 9)):
            i.ell(x, y, 4.2, 4, a)
            i.ell(x, y - 0.6, 3, 2.7, b)
            i.ell(x, y - 0.6, 1.2, 1.0, i.m(ORANGE))
    elif form == "pancake":
        i.ell(12, 18.8, 10, 3.2, plate)
        for k in range(4):
            i.ell(12, 17 - k * 2.6, 7.6, 2.4, a)
        i.box(10.4, 6.4, 3.4, 2, b, 0.4)
        i.cap(17, 9.6, 17.6, 14, 1.0, 0.8, i.m((206, 120, 30), "gloss"))
    elif form == "balls":
        i.ell(12, 18.4, 10, 3.2, plate)
        for x, y in ((7.6, 15), (16.4, 15), (12, 15.6), (9.8, 10.6), (14.2, 10.6), (12, 6.4)):
            i.ell(x, y, 3, 2.9, i.m(c, "speck"))
    elif form == "dumpling":
        i.ell(12, 18, 10, 3.6, i.m(WOOD))
        for x, y in ((7, 14), (17, 14), (12, 11.4)):
            i.poly([(x - 4.4, y + 2.6), (x - 2.6, y - 2.4), (x, y - 4), (x + 2.6, y - 2.4), (x + 4.4, y + 2.6)], a)
            i.dcap(x, y - 3, x, y, 0.3, i.m((190, 170, 150)))
    else:
        i.chain([(4.6, 12, 0.9), (6, 5, 0.9), (12, 2.4, 0.9), (18, 5, 0.9), (19.4, 12, 0.9)], a)
        i.poly([(2.6, 11), (21.4, 11), (19.4, 21), (4.6, 21)], i.m(c, "cloth"))
        i.poly([(2.4, 9.6), (13, 9.6), (11, 14.4), (5, 13.4)], i.m(RED, "cloth"))
        i.ell(16.4, 10, 2.4, 2.2, i.m(YEL))


@icon("Driftwood", "Smooth Stone", "Soft Fluff", "Bright Feather", "Iron Scrap", "Sea Glass", "Silk Thread", "Glow Moss", "Seashell", "Old Gear", "Gold Thread")
def material(i, n, kw):
    if n == "Driftwood":
        m = i.m((190, 160, 130), "bark")
        i.chain([(3, 17, 2.2), (10, 13, 2.8), (17, 12, 2.4), (21.4, 7.6, 1.2)], m)
        i.cap(11, 13, 13, 6, 1.5, 0.8, m, join=True)
    elif n == "Smooth Stone":
        i.ell(12, 13.6, 9.2, 6.8, i.m((150, 166, 186)))
        i.dcap(5, 12, 18, 9.6, 0.7, i.m((206, 216, 230)))
    elif n == "Soft Fluff":
        m = i.m((250, 240, 226), "fur")
        for x, y, r in ((8, 14, 5), (16, 14, 5), (12, 9, 5.4), (12, 15.6, 5.4)):
            i.ell(x, y, r, r * 0.94, m, tuft=0.12, join=True)
    elif n == "Bright Feather":
        i.ell(13, 10, 4.4, 9.6, i.m((90, 200, 220), "feather"), rot=0.6)
        i.dcap(7, 18, 18, 4, 0.5, i.m(WHITE))
        i.cap(7.4, 17.6, 4, 22, 0.7, 0.5, i.m(WHITE))
    elif n == "Iron Scrap":
        s = i.m(IRON, "metal")
        i.poly([(3, 14), (9, 9), (14, 12), (12, 19), (5, 20)], s)
        i.poly([(12, 8), (18, 4), (21, 10), (17, 16), (13, 13)], s)
        i.dell(16.6, 9.6, 1.4, 1.4, i.m((60, 60, 80)))
    elif n == "Sea Glass":
        for pts, c in (([(3, 15), (8, 9), (12, 13), (10, 20), (5, 20)], (110, 214, 190)), ([(11, 10), (15, 4), (21, 8), (18, 14)], (130, 190, 240)),
                       ([(13, 16), (19, 15), (20.4, 20), (14, 21.4)], (190, 236, 170))):
            i.poly(pts, i.m(c, "gloss"))
    elif n in ("Silk Thread", "Gold Thread"):
        c = (236, 226, 246) if n == "Silk Thread" else GOLD
        i.ell(12, 5, 6.4, 2.4, i.m(WOOD))
        i.box(7, 5.4, 10, 13, i.m(c, "metal"), 1.2)
        for k in range(5):
            i.dcap(7, 7.6 + k * 2.3, 17, 8.4 + k * 2.3, 0.3, i.m(hd.mix(c, DARK, 0.3)))
        i.ell(12, 19, 6.8, 2.6, i.m(WOOD))
    elif n == "Glow Moss":
        i.ell(12, 18, 9.6, 3.6, i.m((110, 104, 120), "rock"))
        m = i.m((150, 250, 160), "fur", True)
        for x, y, r in ((7, 14, 3.8), (16, 14, 4.2), (12, 11, 4.8)):
            i.ell(x, y, r, r * 0.86, m, tuft=0.16)
    elif n == "Seashell":
        m = i.m((250, 200, 190))
        i.poly([(12, 21.6), (4, 14), (3.4, 8), (7, 4), (12, 2.6), (17, 4), (20.6, 8), (20, 14)], m)
        for a in (-1.0, -0.5, 0, 0.5, 1.0):
            i.dcap(12, 20.6, 12 + math.sin(a) * 9, 12 - math.cos(a) * 8.4, 0.35, i.m((214, 130, 130)))
    else:
        i.star(12, 12, 10.4, i.m((190, 140, 80), "metal"), 0.78, 9)
        i.dell(12, 12, 4, 4, i.m((70, 50, 50)))
        i.dell(12, 12, 6.6, 6.6, i.m((160, 110, 60)), tone=0.2) if False else None


@icon("Old Coin", "coin", "Pearl", "Tide Pearl", "Gold Lump", "Dune Idol", "Silver Spoon", "Sun Disc", "Message in a Bottle", "Blue Rose", "Treasure Map")
def treasure(i, n, kw):
    g = i.m(GOLD, "metal")
    if n in ("Old Coin", "coin"):
        c = i.m((206, 150, 80), "metal") if n == "Old Coin" else g
        i.ell(12, 12.4, 9.4, 9.4, c)
        i.ell(12, 12.4, 7.2, 7.2, c, bias=-0.15)
        q = i.m((130, 86, 40) if n == "Old Coin" else (190, 130, 40))
        i.note(10.6, 16, q, 0.62)
    elif n in ("Pearl", "Tide Pearl"):
        i.poly([(2, 14), (6, 20), (18, 20), (22, 14), (12, 16.4)], i.m((214, 170, 190)))
        i.ell(12, 11, 7, 7, i.m((250, 244, 250) if n == "Pearl" else (120, 200, 250), "gloss", True))
        i.iell(9.6, 8.4, 1.8, 1.2, i.c.ink("hl", WHITE), rot=-0.6)
    elif n == "Gold Lump":
        i.poly([(3, 15), (6, 8), (12, 5), (18, 7.4), (21.4, 14), (18, 20), (8, 21)], i.m(GOLD, "rock"))
    elif n == "Dune Idol":
        m = i.m((214, 150, 96), "speck")
        i.poly([(7, 22), (6, 13), (9, 11), (15, 11), (18, 13), (17, 22)], m)
        i.ell(12, 7.4, 5.2, 5.6, m)
        k = i.c.ink("k", (80, 44, 30))
        i.iell(9.8, 6.4, 0.8, 0.6, k)
        i.iell(14.2, 6.4, 0.8, 0.6, k)
        i.iell(12, 9.8, 1.5, 1.7, k)
        i.dcap(8, 16, 16, 16, 0.5, i.m((150, 80, 50)))
    elif n == "Silver Spoon":
        s = i.m(SILVER, "metal")
        i.cap(9.6, 11, 20, 21, 1.0, 1.4, s)
        i.ell(7, 7.4, 4, 5.4, s, rot=-0.75)
        i.dell(6.8, 7.2, 2.4, 3.6, i.m((160, 168, 196)), rot=-0.75)
    elif n == "Sun Disc":
        i.star(12, 12, 11, g, 0.8, 12)
        i.ell(12, 12, 6, 6, i.m((250, 170, 70), "gloss"))
        k = i.c.ink("k", (120, 60, 30))
        i.iell(9.8, 11.4, 0.8, 0.9, k)
        i.iell(14.2, 11.4, 0.8, 0.9, k)
        i.iline([(9.8, 14.4), (12, 15.4), (14.2, 14.4)], 0.6, k)
    elif n == "Message in a Bottle":
        i.poly([(4, 20), (3, 12), (9, 6.6), (15, 12.6), (10, 19.6)], i.m((150, 214, 200), "gloss"))
        i.cap(12.4, 9.4, 17.6, 4.4, 2, 1.8, i.m((150, 214, 200), "gloss"), join=True)
        i.cap(18, 4, 20, 2.2, 1.6, 1.5, i.m(WOOD))
        i.cap(6.4, 16.6, 10.4, 11.6, 1.7, 1.7, i.m(PAPER))
    elif n == "Blue Rose":
        m = i.m((90, 120, 230))
        i.cap(12, 12, 11, 22.4, 0.8, 0.8, i.m((80, 150, 80)))
        i.ell(15, 18, 3.4, 1.6, i.m(GREEN, "leaf"), rot=-0.5)
        for a in range(5):
            b = a * 2 * math.pi / 5
            i.ell(12 + math.cos(b) * 3.6, 8 + math.sin(b) * 3.2, 3.8, 3.4, m)
        i.ell(12, 8, 3.4, 3.2, m, bias=0.1)
        i.dell(12, 8, 1.6, 1.4, i.m((50, 70, 160)))
    else:
        i.poly([(3, 5), (9, 3), (15, 5), (21, 3), (21, 19), (15, 21), (9, 19), (3, 21)], i.m((236, 210, 150)))
        r = i.m(RED)
        for k in range(4):
            i.dcap(5.6 + k * 2.4, 16 - k * 1.6, 6.8 + k * 2.4, 15.2 - k * 1.6, 0.45, i.m((120, 80, 50)))
        i.cap(15, 6.6, 18.6, 10.2, 0.8, 0.8, r)
        i.cap(18.6, 6.6, 15, 10.2, 0.8, 0.8, r)


# ---------------------------------------------------------------- key things
@icon("Lirien Map", "map")
def map_(i, n, kw):
    a, b = i.m((250, 240, 210)), i.m((226, 210, 170))
    i.poly([(2, 5), (8.6, 2.6), (8.6, 19), (2, 21.4)], a)
    i.poly([(8.6, 2.6), (15.4, 5), (15.4, 21.4), (8.6, 19)], b)
    i.poly([(15.4, 5), (22, 2.6), (22, 19), (15.4, 21.4)], a)
    i.dell(5.6, 10, 2, 3.4, i.m((120, 190, 110)))
    i.dell(12, 13, 2.4, 3, i.m((120, 190, 110)))
    i.dell(18.8, 9, 2, 3, i.m((110, 170, 220)))
    i.dline([(4, 17), (8, 14), (12, 9), (17, 14.6)], 0.4, i.m((220, 80, 70)))
    i.ell(17.6, 14.6, 1.6, 1.6, i.m(RED, "gloss"))


@icon("Music Box")
def musicbox(i, n, kw):
    w, g = i.m((150, 84, 90), "gloss"), i.m(GOLD, "metal")
    i.box(3.4, 12, 17.2, 9.4, w, 1.2)
    i.poly([(3.6, 12), (5.4, 3), (18.6, 3), (20.4, 12)], w)
    i.dpoly([(6, 11), (7, 4.6), (17, 4.6), (18, 11)], i.m((110, 50, 70)))
    i.note(10.4, 10.4, g, 0.5)
    i.dcap(4, 16, 20, 16, 0.5, g)
    i.ell(12, 16.6, 1.6, 1.6, g)
    i.cap(20.6, 17, 22.6, 14.6, 0.6, 0.6, g)
    i.ell(22.4, 14, 1.0, 1.0, g)


@icon("Whistle", "Lantern", "Skiff", "Fishing Rod", "Swift Boots", "Cooking Pot", "Camera", "Chrono Charm", "Season Harp", "Shovel", "Toolbox", "Quiet House Key",
      "Museum Ticket", "Gala Invitation", "Rail Pass", "Glider", "Calling Card")
def key(i, n, kw):
    g, w = i.m(GOLD, "metal"), i.m(WOOD)
    if n == "Whistle":
        i.ell(9, 14, 6.4, 6, g)
        i.box(9, 8, 13, 5.4, g, 1, join=True)
        i.dell(9, 14, 2.6, 2.4, i.m((130, 90, 40)))
        i.chain([(4, 9, 0.5), (2.6, 5, 0.5), (6, 2, 0.5)], i.m(RED, "cloth"))
    elif n == "Lantern":
        k = i.m(IRON, "metal")
        i.chain([(6.6, 7, 0.6), (8, 2.6, 0.6), (12, 1.4, 0.6), (16, 2.6, 0.6), (17.4, 7, 0.6)], k)
        i.box(6, 8, 12, 11.6, i.m((255, 222, 130), "smooth", True), 1.4)
        symbol(i, "FIRE", 12, 14.4, 0.55, i.m((255, 150, 50), "smooth", True))
        for x in (6, 12, 18):
            i.cap(x, 8, x, 19.6, 0.5, 0.5, k) if x != 12 else None
        i.box(5, 5.6, 14, 3.2, k, 1)
        i.box(5, 19, 14, 3, k, 1)
    elif n == "Skiff":
        i.poly([(12.6, 2), (20.4, 14), (12.6, 14)], i.m(WHITE, "cloth"))
        i.poly([(11, 4), (4.6, 14), (11, 14)], i.m(RED, "cloth"))
        i.cap(11.8, 1.6, 11.8, 16, 0.7, 0.7, w)
        i.poly([(1.6, 15.4), (22.4, 15.4), (19, 21), (5, 21)], w)
        i.dcap(3, 17.4, 21, 17.4, 0.5, i.m(PAPER))
    elif n == "Fishing Rod":
        i.cap(3, 21.6, 18, 3, 1.3, 0.5, w)
        i.ell(7, 17.6, 2.2, 2.2, g)
        i.cap(18, 3, 19.4, 14, 0.25, 0.25, i.m(WHITE))
        i.ell(19.4, 16, 2, 2.4, i.m(RED, "gloss"))
        i.dell(19.4, 17.2, 2, 1.2, i.m(WHITE))
    elif n == "Swift Boots":
        for x, y in ((2, 0), (9, 2.4)):
            m = i.m((214, 90, 70), "gloss")
            i.poly([(x + 1, 3 + y), (x + 7, 3 + y), (x + 7, 12 + y), (x + 12.4, 15 + y), (x + 12.4, 18 + y), (x + 1, 18 + y)], m)
            i.box(x + 0.4, 17 + y, 12.6, 2.4, i.m((90, 60, 60)), 0.8)
            i.box(x + 0.4, 2 + y, 7.4, 2.6, i.m(PAPER, "fur"), 1)
            i.ell(x + 1.6, 9 + y, 1.6, 3.4, i.m(WHITE, "feather"), rot=-0.7)
    elif n == "Cooking Pot":
        k = i.m((96, 98, 124), "metal")
        i.ell(12, 14.6, 9, 7, k)
        i.ell(12, 9, 9.4, 3, k)
        i.ell(12, 8.6, 7.6, 2, i.m((240, 160, 80)))
        i.chain([(3, 9, 0.8), (5, 3, 0.8), (12, 1.2, 0.8), (19, 3, 0.8), (21, 9, 0.8)], k)
    elif n == "Camera":
        i.box(2, 7, 20, 13.6, i.m((90, 80, 110), "gloss"), 2)
        i.box(2, 10.4, 20, 6.4, i.m((180, 120, 90), "cloth"), 0.6)
        i.box(7.6, 4, 8.8, 4, i.m(SILVER, "metal"), 1)
        i.ell(12, 13.6, 5.2, 5.2, i.m(SILVER, "metal"))
        i.ell(12, 13.6, 3.6, 3.6, i.m((60, 90, 150), "gloss"))
        i.iell(10.8, 12.2, 1.0, 0.8, i.c.ink("hl", WHITE))
        i.ell(19, 8.8, 1.0, 1.0, i.m(RED, "gloss"))
    elif n == "Chrono Charm":
        i.ell(12, 2.6, 2, 2, g)
        i.ell(12, 13, 9.4, 9.4, g)
        i.ell(12, 13, 7.2, 7.2, i.m((250, 246, 234)))
        k = i.m(DARK)
        i.dcap(12, 13, 12, 8, 0.55, k)
        i.dcap(12, 13, 15.6, 14.6, 0.55, k)
        for a in range(4):
            i.dell(12 + math.cos(a * math.pi / 2) * 5.8, 13 + math.sin(a * math.pi / 2) * 5.8, 0.6, 0.6, i.m(RED))
    elif n == "Season Harp":
        i.chain([(6, 21, 1.6), (4, 12, 1.5), (6, 4, 1.5), (12, 2.6, 1.4), (18, 5, 1.3), (20, 9, 1.5)], g)
        i.cap(6, 21, 20, 9, 1.7, 1.4, i.m(WOOD), join=False)
        for k, c in enumerate((PINK, GREEN, ORANGE, (150, 210, 250))):
            x = 8.4 + k * 2.8
            i.cap(x, 3.6 + k * 0.5, x, 18.6 - k * 2.4, 0.4, 0.4, i.m(c, "smooth", True), line=False)
    elif n == "Shovel":
        i.cap(18, 5, 9, 14, 1.0, 1.0, w)
        i.ell(19, 4, 2.4, 1.4, w, rot=0.8)
        i.poly([(9.6, 10.4), (13.6, 14.4), (8, 21), (2.6, 21.4), (3, 16)], i.m(SILVER, "metal"))
    elif n == "Toolbox":
        i.chain([(7, 9, 0.9), (8, 4, 0.9), (16, 4, 0.9), (17, 9, 0.9)], i.m(IRON, "metal"))
        i.box(2.6, 9, 18.8, 11.6, i.m(RED, "gloss"), 1.4)
        i.box(2.6, 12.4, 18.8, 1.8, i.m((150, 40, 50)), 0.3)
        i.box(10, 11, 4, 4.4, g, 0.8)
    elif n == "Quiet House Key":
        s = i.m((170, 180, 206), "metal")
        i.ell(7, 7.6, 5, 5, s)
        i.dell(7, 7.6, 2.2, 2.2, i.m((60, 60, 90)))
        i.cap(10, 10.6, 20, 20, 1.2, 1.2, s, join=True)
        i.cap(16.6, 17, 19, 14.6, 1.0, 1.0, s, join=True)
        i.cap(19, 19.4, 21.4, 17, 1.0, 1.0, s, join=True)
    elif n in ("Museum Ticket", "Rail Pass"):
        c = (240, 190, 120) if n == "Museum Ticket" else (140, 190, 220)
        i.box(1.6, 7, 20.8, 11, i.m(c), 1.4, rot=-0.25)
        i.dcap(6.6, 7.6, 8.6, 18.8, 0.3, i.m(hd.mix(c, DARK, 0.4)))
        i.star(14.6, 11.6, 3.4, i.m(hd.mix(c, DARK, 0.5)), line=False)
    elif n in ("Gala Invitation", "Calling Card"):
        c = (54, 48, 78) if n == "Gala Invitation" else PAPER
        i.box(2.4, 5, 19.2, 13.6, i.m(c), 1, rot=-0.12)
        if n == "Gala Invitation":
            i.star(12, 12, 4.6, g, line=False)
            i.dcap(5, 17, 18, 15.4, 0.4, g)
        else:
            mask(i, 12, 11.6, 0.6, i.m((70, 80, 160)))
            i.dcap(6, 16.6, 17, 15.2, 0.35, i.m((120, 80, 90)))
    else:
        i.poly([(1.6, 11), (12, 2), (22.4, 11), (17, 10), (12, 7.6), (7, 10)], i.m(BLUE, "cloth"))
        i.poly([(9, 8.8), (12, 2.4), (15, 8.8), (12, 7.6)], i.m(YEL, "cloth"))
        for x in (6, 18):
            i.cap(x, 10, 12, 20, 0.4, 0.4, i.m(PAPER))
        i.cap(8.6, 20.4, 15.4, 20.4, 1.0, 1.0, w)


def mask(i, x, y, s, m):
    pts = [(-11, -4), (-6, -6), (0, -3.4), (6, -6), (11, -4), (10.4, 1), (6.4, 4.6), (2.4, 3), (0, 1), (-2.4, 3), (-6.4, 4.6), (-10.4, 1)]
    i.poly([(x + a * s, y + b * s) for a, b in pts], m)
    k = i.m(WHITE)
    for q in (-1, 1):
        i.dell(x + q * 5.4 * s, y - 0.8 * s, 2.7 * s, 1.5 * s, k, rot=q * -0.25)


# ---------------------------------------------------------------- menus, map, weather
@icon("heart", "heart_off", "star", "star_off", "note", "note_off")
def small(i, n, kw):
    off = n.endswith("_off")
    if n.startswith("heart"):
        c = i.m((74, 84, 124) if off else (246, 90, 110), "gloss")
        i.ell(7.4, 8.8, 5.8, 5.8, c)
        i.ell(16.6, 8.8, 5.8, 5.8, c, join=True)
        i.poly([(2.4, 11.6), (21.6, 11.6), (12, 22)], c, join=True)
        if not off:
            i.iell(6.4, 7.2, 1.8, 1.2, i.c.ink("hl", WHITE), rot=-0.6)
    elif n.startswith("star"):
        i.star(12, 12.8, 11.4, i.m((74, 84, 124) if off else (255, 210, 80), "gloss"), 0.48)
    else:
        i.note(6.6, 19, i.m((74, 84, 124) if off else (255, 214, 104), "gloss"), 1.45)


@icon("sun", "sunny", "clear", "moon", "cloud", "rain", "storm", "snow", "fog", "sand", "ash", "dawn", "dusk")
def sky(i, n, kw):
    y = i.m(YEL, "gloss", True)
    cl = i.m((236, 242, 252))
    if n in ("sun", "sunny", "clear", "dawn", "dusk"):
        if n == "clear":
            i.ell(9, 9, 6, 6, y)
            cloud(i, 13, 16, 0.8, cl)
            return
        c = y if n in ("sun", "sunny") else i.m((250, 160, 90) if n == "dusk" else (250, 180, 170), "gloss", True)
        cy = 12 if n in ("sun", "sunny") else 14
        for k in range(8):
            a = k * math.pi / 4
            if n in ("dawn", "dusk") and math.sin(a) > 0.1:
                continue
            i.cap(12 + math.cos(a) * 7.6, cy + math.sin(a) * 7.6, 12 + math.cos(a) * 10.6, cy + math.sin(a) * 10.6, 0.9, 0.7, c)
        i.ell(12, cy, 5.8, 5.8, c)
        if n in ("dawn", "dusk"):
            i.box(1, 15.4, 22, 6, i.m((110, 130, 190) if n == "dawn" else (90, 80, 140)), 1.2)
    elif n == "moon":
        m = i.m((226, 230, 255), "gloss", True)
        pts = [(12 + math.cos(a) * 9.6, 12 + math.sin(a) * 9.6) for a in np.linspace(-0.9, 3.6, 14)]
        pts += [(15 + math.cos(a) * 7.2, 8.6 + math.sin(a) * 7.2) for a in np.linspace(3.2, -0.3, 12)]
        i.poly(pts, m)
        i.star(17.4, 7, 2.4, i.m(YEL, "smooth", True))
    elif n == "fog":
        for k in range(4):
            i.cap(4 + (k % 2) * 2, 5.6 + k * 4.4, 18 + (k % 2) * 2.4, 5.6 + k * 4.4, 1.5, 1.5, cl)
    elif n == "sand":
        m = i.m((236, 190, 110))
        for k, (a, b) in enumerate(((3, 19), (6, 21), (2, 16))):
            i.chain([(a, 7 + k * 5, 1.2), (b - 3, 7 + k * 5, 1.4), (b, 5 + k * 5, 1.1)], m)
    else:
        cloud(i, 12, 9.4, 1.0, cl if n in ("snow", "cloud") else i.m((166, 178, 206) if n == "rain" else (120, 120, 150)))
        if n == "rain":
            for x in (6, 11, 16):
                i.cap(x + 1, 16, x, 20.4, 0.9, 0.9, i.m(BLUE, "gloss"))
        elif n == "storm":
            i.poly([(13.6, 13), (8.6, 18.4), (11.6, 18.4), (10, 23), (16, 16.6), (12.8, 16.6)], y)
        elif n == "snow":
            for x, yy in ((6, 18), (12, 20.4), (18, 18)):
                i.star(x, yy, 2.4, i.m(WHITE), 0.5, 6)
        elif n == "ash":
            for x, yy in ((6, 18), (12, 20.4), (18, 18)):
                i.ell(x, yy, 1.4, 1.2, i.m((96, 88, 100)))


def cloud(i, x, y, s, m):
    for a, b, r in ((-6, 1.6, 4), (6, 1.8, 3.8), (-1.6, -1.6, 5), (3.6, -0.6, 4), (0, 2.4, 4)):
        i.ell(x + a * s, y + b * s, r * s, r * 0.9 * s, m, join=True)


@icon("spring", "summer", "autumn", "winter")
def season(i, n, kw):
    if n == "spring":
        m = i.m((255, 176, 204))
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5
            i.ell(12 + math.cos(a) * 5.6, 12.4 + math.sin(a) * 5.6, 4.6, 4.2, m)
        i.ell(12, 12.4, 2.8, 2.8, i.m(YEL))
    elif n == "summer":
        sky(i, "sun", kw)
    elif n == "autumn":
        m = i.m((236, 130, 50), "leaf")
        i.poly([(12, 2), (14.4, 7.4), (20, 5.6), (18.4, 11), (22, 14), (15.4, 15.4), (12, 21), (8.6, 15.4), (2, 14), (5.6, 11), (4, 5.6), (9.6, 7.4)], m)
        i.dcap(12, 5, 12, 20, 0.45, i.m((160, 70, 30)))
        i.cap(12, 19, 12, 23, 0.7, 0.7, i.m((160, 70, 30)))
    else:
        m = i.m((190, 226, 255), "gloss")
        for k in range(3):
            a = math.pi / 2 + k * math.pi / 3
            c, s = math.cos(a), math.sin(a)
            i.cap(12 + c * 9.8, 12 + s * 9.8, 12 - c * 9.8, 12 - s * 9.8, 0.9, 0.9, m, join=k > 0)
            for q in (-1, 1):
                for d in (0.5, -0.5):
                    i.cap(12 + c * q * 6.4, 12 + s * q * 6.4, 12 + c * q * 9 - s * d * 5, 12 + s * q * 9 + c * d * 5, 0.7, 0.6, m, join=True)


@icon("bag", "team", "dex", "journal", "gear", "save", "trophy", "quest", "home", "egg", "camera", "lock", "check", "marker", "town", "landmark", "cave", "sea",
      "chime_off", "mask", "talk", "shield", "sword", "bolt", "eye", "wing", "crown", "hand", "combo", "leaf", "pawprint", "undo", "hammer", "fish", "flag", "clock",
      "box", "swap", "run", "face", "gift", "question", "sound", "music", "arrow_up", "arrow_down", "pin", "skull", "cards", "paint")
def ui(i, n, kw):
    g, w, s = i.m(GOLD, "metal"), i.m(WOOD), i.m(SILVER, "metal")
    if n == "bag":
        m = i.m((206, 110, 70), "cloth")
        i.chain([(8, 6, 1), (9, 2, 1), (15, 2, 1), (16, 6, 1)], m)
        i.box(3.4, 5.4, 17.2, 16, m, 3)
        i.box(6, 12.6, 12, 7, i.m((180, 90, 60), "cloth"), 1.4)
        i.box(3.4, 5.4, 17.2, 6, i.m((226, 136, 84), "cloth"), 2.6)
        i.box(10.4, 9.8, 3.2, 4, g, 0.6)
    elif n in ("team", "pawprint"):
        m = i.m((250, 170, 90) if n == "team" else (240, 240, 250), "gloss")
        i.ell(12, 15.6, 6, 5, m)
        for x, y in ((5, 10), (9.4, 5.6), (14.6, 5.6), (19, 10)):
            i.ell(x, y, 2.4, 3, m)
    elif n == "dex":
        i.box(3.4, 2.6, 17.6, 19, i.m((70, 150, 150), "cloth"), 1.6)
        i.box(18, 3.6, 2.4, 17, i.m(PAPER), 0.4)
        i.box(3.4, 2.6, 3, 19, i.m((50, 110, 116), "cloth"), 1)
        pw = i.m(PAPER)
        i.ell(12.4, 13.6, 3, 2.5, pw)
        for x, y in ((9, 10.6), (11.2, 8.4), (13.8, 8.4), (16, 10.6)):
            i.ell(x, y, 1.1, 1.4, pw)
    elif n == "journal":
        i.box(3.4, 3, 14.6, 18.6, i.m((190, 80, 90), "cloth"), 1.4)
        i.box(6, 4.4, 11, 16, i.m(PAPER), 0.6)
        for k in range(4):
            i.dcap(7.6, 8 + k * 3, 15, 8 + k * 3, 0.3, i.m((150, 130, 120)))
        i.ell(18, 7, 2.6, 6.6, i.m((110, 180, 230), "feather"), rot=0.6)
        i.cap(14.6, 12, 12, 16, 0.5, 0.4, i.m(DARK))
    elif n in ("gear",):
        i.star(12, 12, 10.8, s, 0.76, 8)
        i.dell(12, 12, 3.6, 3.6, i.m((70, 76, 110)))
    elif n == "save":
        i.poly([(3, 3), (18, 3), (21, 6), (21, 21), (3, 21)], i.m((90, 130, 210), "gloss"))
        i.box(7, 3, 9, 6.4, s, 0.4)
        i.box(6, 12.4, 12, 8.6, i.m(PAPER), 0.4)
    elif n == "trophy":
        i.chain([(6, 5, 0.9), (2.6, 7, 0.9), (5, 11.6, 0.9), (8, 12, 0.9)], g)
        i.chain([(18, 5, 0.9), (21.4, 7, 0.9), (19, 11.6, 0.9), (16, 12, 0.9)], g)
        i.poly([(5.4, 2.6), (18.6, 2.6), (17, 11), (13.6, 14.6), (10.4, 14.6), (7, 11)], g)
        i.cap(12, 14, 12, 18, 1.4, 1.4, g)
        i.box(7, 18, 10, 3.8, w, 0.8)
        i.star(12, 7.6, 3, i.m(WHITE), line=False)
    elif n == "quest":
        m = i.m(YEL, "gloss", True)
        i.poly([(9, 2), (15, 2), (13.8, 14.6), (10.2, 14.6)], m)
        i.ell(12, 19.4, 2.6, 2.6, m)
    elif n == "question":
        m = i.m(WHITE, "gloss")
        i.chain([(7, 7, 1.7), (9, 3.6, 1.7), (14, 3.4, 1.8), (16.4, 7, 1.8), (13.6, 10.6, 1.7), (12, 14, 1.6)], m)
        i.ell(12, 19.6, 2.2, 2.2, m)
    elif n == "home":
        i.box(4.6, 11, 14.8, 10.4, i.m((250, 232, 200)), 0.6)
        i.poly([(1.6, 12.4), (12, 2.6), (22.4, 12.4), (20, 14), (12, 6.8), (4, 14)], i.m(RED, "scale"))
        i.box(10, 15, 4.4, 6.4, w, 0.6)
    elif n == "egg":
        m = i.m((250, 240, 220), "gloss")
        i.poly([(12, 2), (16.6, 6), (19, 13), (17.4, 19), (12, 21.8), (6.6, 19), (5, 13), (7.4, 6)], m)
        for x, y, r in ((9, 9, 1.8), (14.6, 12, 2.2), (9.6, 16, 1.7)):
            i.dell(x, y, r, r, i.m((120, 200, 180)))
    elif n == "camera":
        key(i, "Camera", kw)
    elif n == "lock":
        i.chain([(7.4, 11, 1.4), (7.4, 6, 1.4), (12, 2.8, 1.4), (16.6, 6, 1.4), (16.6, 11, 1.4)], s)
        i.box(4.4, 10, 15.2, 11.6, g, 1.6)
        i.dell(12, 15, 1.7, 1.7, i.m(DARK))
        i.dcap(12, 15, 12, 18.4, 0.8, i.m(DARK))
    elif n == "check":
        i.chain([(4, 12.6, 1.8), (9.6, 18.4, 2), (20, 5.6, 1.6)], i.m((120, 224, 120), "gloss"))
    elif n in ("marker", "flag", "pin"):
        if n == "pin":
            c = i.m(RED, "gloss")
            i.poly([(5, 9), (12, 23), (19, 9)], c)
            i.ell(12, 8.6, 7, 6.8, c, join=True)
            i.ell(12, 8.6, 2.8, 2.8, i.m(WHITE))
        else:
            i.cap(6, 2.4, 6, 22, 0.9, 0.9, w)
            i.poly([(6.6, 3), (20, 5), (16.4, 9), (20, 13), (6.6, 13.4)], i.m(RED if n == "marker" else GREEN, "cloth"))
    elif n == "town":
        for x, h, c in ((2.4, 12, (240, 210, 170)), (14.4, 10, (230, 220, 210))):
            i.box(x, 21.4 - h, 7.4, h, i.m(c), 0.4)
            i.poly([(x - 1, 21.6 - h), (x + 3.7, 15.6 - h), (x + 8.4, 21.6 - h)], i.m(BLUE if x < 10 else RED, "scale"))
        i.box(8.4, 7, 7.2, 14.4, i.m((250, 240, 220)), 0.4)
        i.poly([(7.4, 7.4), (12, 0.8), (16.6, 7.4)], i.m(BLUE, "scale"))
        i.box(10.6, 16, 2.8, 5.4, w, 0.4)
    elif n == "landmark":
        i.poly([(12, 1.6), (15, 9), (22.4, 9.4), (16.6, 14), (18.6, 21.4), (12, 17), (5.4, 21.4), (7.4, 14), (1.6, 9.4), (9, 9)], i.m((110, 210, 120), "gloss"))
    elif n == "cave":
        i.poly([(1.6, 21), (4, 9), (9, 4), (15, 3), (20, 9), (22.4, 21)], i.m((150, 120, 190), "rock"))
        i.poly([(7, 21), (7.6, 14), (12, 10), (16.4, 14), (17, 21)], i.m((50, 36, 76)))
    elif n == "sea":
        m = i.m(BLUE, "gloss")
        for k in range(3):
            y = 7 + k * 5.6
            i.chain([(2, y + 1, 1), (6, y - 1.4, 1.3), (10, y + 1, 1.3), (14, y - 1.4, 1.3), (18, y + 1, 1.3), (22, y - 1, 1)], m)
    elif n == "chime_off":
        m = i.m((82, 92, 132))
        i.poly([(12, 4), (16, 5.6), (17.6, 11), (18.4, 16), (21, 18.6), (3, 18.6), (5.6, 16), (6.4, 11), (8, 5.6)], m)
        i.ell(12, 3.4, 1.8, 1.6, m)
        i.ell(12, 20, 2, 2, m)
    elif n == "mask":
        mask(i, 12, 12, 1.0, i.m((74, 84, 176), "gloss"))
    elif n == "talk":
        i.ell(12, 10.4, 10, 7.6, i.m(WHITE, "gloss"))
        i.poly([(6, 15), (5, 22), (12, 16.6)], i.m(WHITE, "gloss"), join=True)
        for x in (7.6, 12, 16.4):
            i.dell(x, 10.4, 1.3, 1.3, i.m((90, 100, 150)))
    elif n == "shield":
        i.poly([(4, 4), (12, 2), (20, 4), (19, 14), (12, 22), (5, 14)], i.m((110, 160, 230), "metal"))
        i.dpoly([(12, 4), (18, 5.4), (17.2, 13.4), (12, 19.4)], i.m((170, 206, 250)))
    elif n == "sword":
        i.poly([(20.6, 2), (22, 6), (11, 17), (7.4, 13.4)], s)
        i.cap(5, 12.4, 12, 19, 1.2, 1.2, g)
        i.cap(8, 16.4, 4, 20.4, 1.3, 1.3, w)
        i.ell(3.4, 21, 1.7, 1.7, g)
    elif n == "bolt":
        i.poly([(14.6, 1.4), (4, 13.4), (11, 13.4), (8.4, 22.6), (20, 9.6), (12.8, 9.6)], i.m(YEL, "gloss", True))
    elif n == "eye":
        i.poly([(1.6, 12), (7, 6.4), (12, 5), (17, 6.4), (22.4, 12), (17, 17.6), (12, 19), (7, 17.6)], i.m(WHITE, "gloss"))
        i.dell(12, 12, 4.8, 4.8, i.m((80, 160, 210)))
        i.dell(12, 12, 2.2, 2.2, i.m(DARK))
        i.iell(10.4, 10.2, 1.0, 0.8, i.c.ink("hl", WHITE))
    elif n == "wing":
        m = i.m((226, 240, 255), "feather")
        for k in range(4):
            i.ell(10 + k * 1.6, 7 + k * 3.8, 9.4 - k * 1.5, 2.8, m, rot=-0.3 + k * 0.12)
    elif n == "crown":
        i.poly([(3, 19), (2, 6), (7.6, 11), (12, 3), (16.4, 11), (22, 6), (21, 19)], g)
        i.box(3, 17.4, 18, 4, g, 0.8)
        for x, c in ((7, RED), (12, BLUE), (17, GREEN)):
            i.ell(x, 19.4, 1.2, 1.2, i.m(c, "gloss"))
    elif n == "hand":
        m = i.m((250, 214, 180))
        i.ell(12, 15.6, 6.4, 6, m)
        for x, y in ((6.6, 6), (10.2, 3.6), (13.8, 3.8), (17.2, 6.4)):
            i.cap(x, y, x * 0.6 + 4.8, 13, 1.6, 1.8, m, join=True)
        i.cap(3.4, 13, 8, 17, 1.6, 2, m, join=True)
    elif n == "combo":
        i.note(4.6, 18.6, i.m(ORANGE, "gloss"), 1.0)
        i.note(12.6, 21, i.m(BLUE, "gloss"), 1.0)
        i.star(18.6, 5, 4.2, i.m(YEL, "gloss", True), 0.4, 4)
    elif n == "leaf":
        m = i.m(GREEN, "leaf")
        i.poly([(3, 21), (3.4, 12), (8, 5.6), (14, 3), (21, 3), (21, 10), (18.4, 16), (12, 20.6)], m)
        i.dcap(3.4, 20.6, 18, 6, 0.6, i.m((60, 130, 70)))
    elif n in ("undo", "swap"):
        m = i.m((130, 210, 250), "gloss")
        i.chain([(5, 9, 1.3), (12, 4, 1.4), (19, 9, 1.3)], m)
        i.poly([(15.4, 9.6), (22.4, 5), (21.6, 12.4)], m, join=True)
        i.chain([(19, 15.4, 1.3), (12, 20.4, 1.4), (5, 15.4, 1.3)], m)
        i.poly([(8.6, 14.8), (1.6, 19.4), (2.4, 12)], m, join=True)
    elif n == "hammer":
        i.cap(6, 21, 14, 8, 1.4, 1.2, w)
        i.poly([(8, 6), (12, 1.6), (21, 7), (18, 12)], s)
    elif n == "fish":
        m = i.m((110, 180, 236), "scale")
        i.poly([(18, 12), (23, 6.4), (22, 12), (23, 17.6)], m)
        i.ell(11, 12, 9, 5.6, m)
        i.dell(10, 15, 6, 2, i.m(WHITE), soft=True)
        i.iell(5.4, 10.6, 1.1, 1.1, i.c.ink("k", DARK))
    elif n == "clock":
        i.ell(12, 12, 10.2, 10.2, g)
        i.ell(12, 12, 8, 8, i.m(WHITE))
        i.dcap(12, 12, 12, 6.4, 0.8, i.m(DARK))
        i.dcap(12, 12, 16, 14, 0.8, i.m(DARK))
    elif n == "box":
        i.box(3, 6, 18, 15.6, w, 1.2)
        i.box(2.4, 4, 19.2, 5, i.m((200, 146, 96)), 1.2)
        i.ell(12, 14.4, 3.4, 3.4, i.m((70, 46, 40)))
        i.box(10.4, 7.4, 3.2, 3, g, 0.6)
    elif n == "run":
        key(i, "Swift Boots", kw)
    elif n == "face":
        i.ell(12, 13, 9, 8.6, i.m((252, 220, 186)))
        i.poly([(2.6, 12), (4, 4.6), (12, 1.6), (20, 4.6), (21.4, 12), (17, 8), (7, 8)], i.m((150, 90, 60)))
        k = i.c.ink("k", DARK)
        i.iell(8.4, 13.6, 1.1, 1.7, k)
        i.iell(15.6, 13.6, 1.1, 1.7, k)
        i.iline([(10, 17.6), (12, 18.4), (14, 17.6)], 0.6, k)
    elif n == "gift":
        i.box(3.6, 9, 16.8, 12.6, i.m((240, 110, 120), "gloss"), 1)
        i.box(2.4, 6.6, 19.2, 4.6, i.m((250, 140, 146), "gloss"), 1)
        i.box(10.4, 6.6, 3.2, 15, i.m(YEL), 0.4)
        i.ell(8.4, 4.4, 3.2, 2.2, i.m(YEL), rot=0.4)
        i.ell(15.6, 4.4, 3.2, 2.2, i.m(YEL), rot=-0.4)
    elif n == "sound":
        i.poly([(2.6, 8.6), (7, 8.6), (13, 3), (13, 21), (7, 15.4), (2.6, 15.4)], s)
        for r in (4, 8):
            i.chain([(14 + r * 0.6, 12 - r, 0.9), (14 + r * 1.0, 12, 1.0), (14 + r * 0.6, 12 + r, 0.9)], i.m((130, 210, 250), "gloss"))
    elif n == "music":
        i.note(4.6, 20, i.m((255, 214, 104), "gloss"), 1.25, True)
    elif n in ("arrow_up", "arrow_down"):
        q = 1 if n == "arrow_up" else -1
        c = i.m((120, 224, 120) if q > 0 else (250, 110, 110), "gloss")
        i.poly([(12, 12 - 10 * q), (21, 12), (15.4, 12), (15.4, 12 + 9 * q), (8.6, 12 + 9 * q), (8.6, 12), (3, 12)], c)
    elif n == "skull":
        i.star(12, 12, 11, i.m((250, 110, 90), "gloss"), 0.6, 8)
        i.dcap(12, 6.6, 12, 12.6, 1.4, i.m(WHITE))
        i.dell(12, 16.4, 1.5, 1.5, i.m(WHITE))
    elif n == "cards":
        for a, c in ((-0.3, (120, 130, 200)), (0.05, PAPER)):
            i.box(6 + a * 8, 3.4, 11.6, 17, i.m(c), 1.2, rot=a)
        i.star(12.4, 12, 4, i.m(RED), line=False)
    elif n == "paint":
        i.ell(11, 13, 9.6, 8, w)
        i.dell(14, 16.4, 2, 1.6, i.m((60, 50, 80)))
        for x, y, c in ((6, 11, RED), (10.4, 8.6, YEL), (15, 9.8, BLUE), (7, 16, GREEN)):
            i.ell(x, y, 1.8, 1.5, i.m(c, "gloss"))
        i.cap(15, 8, 21.4, 2.4, 0.8, 0.6, g)


@icon(*["type_" + t for t in TYPES])
def type_icon(i, n, kw):
    t = n[5:]
    i.ell(12, 12, 10.8, 10.8, i.m(TC(t), "gloss"))
    symbol(i, t, 12, 12, 1.02, i.m(hd.mix(TC(t), WHITE, 0.82)))


@icon(*["st_" + s for s in ("burn", "poison", "para", "sleep", "chill")])
def status(i, n, kw):
    c = {"burn": (240, 100, 60), "poison": (170, 90, 200), "para": (240, 200, 60), "sleep": (140, 150, 210), "chill": (120, 200, 240)}[n[3:]]
    i.ell(12, 12, 10.8, 10.8, i.m(c, "gloss"))
    m = i.m(WHITE)
    if n == "st_sleep":
        for x, y, s in ((8, 14, 1.0), (15, 8.6, 0.7)):
            i.chain([(x - 3 * s, y - 3 * s, 0.9 * s), (x + 3 * s, y - 3 * s, 0.9 * s), (x - 3 * s, y + 3 * s, 0.9 * s), (x + 3 * s, y + 3 * s, 0.9 * s)], m, line=False)
    else:
        symbol(i, {"burn": "FIRE", "poison": "TOXIC", "para": "VOLT", "chill": "FROST"}[n[3:]], 12, 12, 1.0, m)


@icon(*["p_" + t for t in TYPES], "p_note", "p_heart", "p_star", "p_ring", "p_puff", "p_bubble", "p_petal", "p_up", "p_down")
def particle(i, n, kw):
    t = n[2:]
    if t == "note":
        i.note(7.6, 18.6, i.m((255, 226, 130), "smooth", True), 1.2)
    elif t == "heart":
        small(i, "heart", kw)
    elif t == "star":
        i.star(12, 12, 11, i.m((255, 244, 180), "smooth", True), 0.34, 4)
    elif t == "ring":
        c = i.m(WHITE, "smooth", True)
        i.chain([(12 + math.cos(a) * 9.6, 12 + math.sin(a) * 9.6, 1.2) for a in np.linspace(0, 6.283, 25)], c, line=False)
    elif t == "puff":
        cloud(i, 12, 12, 1.5, i.m((240, 240, 246)))
    elif t == "bubble":
        i.ell(12, 12, 9, 9, i.m((190, 226, 255), "gloss"))
        i.iell(8.6, 8.4, 2.0, 1.4, i.c.ink("hl", WHITE), rot=-0.6)
    elif t == "petal":
        i.ell(12, 12, 5, 9, i.m((255, 170, 204)), rot=0.7)
    elif t in ("up", "down"):
        ui(i, "arrow_" + t, kw)
    else:
        c = {"SHADE": (120, 90, 170), "NORMAL": (246, 240, 226), "GALE": (214, 240, 255), "METAL": (214, 220, 236), "EARTH": (206, 160, 104)}.get(t, hd.mix(TC(t), WHITE, 0.18))
        solid = t in ("STONE", "EARTH", "METAL", "BRAWL")
        symbol(i, t, 12, 12, 1.35, i.m(c, "rock" if t == "STONE" else "smooth", not solid))


ALIAS = {"Sheet": "sheet"}


def one(n):
    try:
        fn, name, kw = D[n]
        i = I()
        fn(i, name, kw)
        code, tab = i.c.render()
    except Exception:
        print("icon", n)
        raise
    cols, out = [], np.zeros(code.shape, np.uint8)
    for c, (_, rgb) in tab.items():
        if rgb not in cols:
            cols.append(rgb)
        out[code == c] = cols.index(rgb) + 1
    out[0], out[-1], out[:, 0], out[:, -1] = 0, 0, 0, 0
    return n, bytes(v for c in cols for v in c), len(cols), out.tobytes(), code.shape


def main():
    with get_context("fork").Pool(4) as p:
        res = p.map(one, list(D), chunksize=8)
    head, blob = {}, b""
    for n, pal, k, raw, sh in res:
        head[n] = [len(blob), k]
        blob += pal + raw
    z = zlib.compress(blob, 9)
    h = zlib.compress(json.dumps({"size": 48, "s": head}, separators=(",", ":")).encode(), 9)
    out = os.path.join(ROOT, "wildlings", "assets", "icons.bin")
    with open(out, "wb") as f:
        f.write(b"WLI1" + struct.pack("<I", len(h)) + h + z)
    print(len(head), "icons", os.path.getsize(out) // 1024, "KB")
    missing = [n for n in ITEMS if n not in head]
    print("without icon:", missing)
    if len(sys.argv) > 1:
        from PIL import Image
        cols = 24
        S = Image.new("RGB", (cols * 52 + 4, (len(res) + cols - 1) // cols * 52 + 4), (43, 51, 82))
        for q, (n, pal, k, raw, sh) in enumerate(res):
            a = np.frombuffer(raw, np.uint8).reshape(sh)
            lut = np.zeros((256, 4), np.uint8)
            for j in range(k):
                lut[j + 1] = tuple(pal[j * 3:j * 3 + 3]) + (255,)
            im = Image.fromarray(lut[a])
            S.paste(im, (4 + q % cols * 52, 4 + q // cols * 52), im)
        S.save(sys.argv[1])


if __name__ == "__main__":
    main()
