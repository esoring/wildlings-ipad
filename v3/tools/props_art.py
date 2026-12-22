"""Small things of the wild in high resolution, with a colour set for every season (build time only).

Units: canvas 64 x 64, ground point at (32, 56), 16 units per tile.
"""
import math
import random

import numpy as np

import flora_art as FA
import hd
from hd import mix, spline
from world_terrain import ASH, AUTUMN, BEACH, DESERT, MARSH, SNOW

WILD = ("rock", "stump", "logs1", "bush", "mushroom", "shell", "menhir", "cactus_s", "bones")
FOOT = (32, 56)
_cache = {}


def _cap(sp, base, s, name="cap"):
    """Material that is snow in winter and like its base otherwise."""
    m = sp.material((236, 244, 252), name=name)
    sp.ramps[m] = FA._snow_ramp() if s == 3 else list(sp.ramps[base])
    return m


def draw(kind, var, s, under, S=2.0, dry=False):
    FA._texture()
    rng = random.Random("%s:%d" % (kind, var))
    sp = hd.Canvas(64, 64, S, floor=FOOT[1], dry=dry)
    x0, y0 = FOOT
    if kind == "rock":
        c = {SNOW: (150, 160, 184), DESERT: (206, 158, 104), ASH: (88, 78, 86), BEACH: (168, 152, 140), AUTUMN: (152, 136, 130)}.get(under, (142, 146, 158))
        m = sp.material(c, surf="rock", name="rock")
        ps = set()
        big = (8.4, 6.6, 9.4, 5.6)[var % 4]
        blobs = [(0, 0, big, big * 0.82)] + [(rng.uniform(0.5, 0.9) * big * d, rng.uniform(0, 1.5), big * rng.uniform(0.45, 0.62), big * rng.uniform(0.40, 0.55)) for d in ((1,) if var % 2 else (-1, 1))]
        blobs.sort(key=lambda b: b[1])
        for dx, dy, rx, ry in blobs:
            n = 9
            q = [(x0 + dx + math.cos(i * math.tau / n + var) * rx * rng.uniform(0.86, 1.08), y0 - ry * 0.86 + dy * 0.3 + math.sin(i * math.tau / n + var) * ry * rng.uniform(0.88, 1.06)) for i in range(n)]
            p = sp.poly(q, m, round_=1.0, tilt=(-0.05, -0.12))
            ps.add(p)
            cap = _cap(sp, m, s)
            sp.dell(x0 + dx - rx * 0.12, y0 - ry * 1.66 + dy * 0.3, rx * 0.86, ry * 0.52, cap, {p}, rag=0.25)
        if under not in (SNOW, DESERT, ASH, BEACH):
            g = sp.material([(110, 164, 74), (96, 148, 68), (160, 146, 66), (226, 236, 246)][s], name="moss")
            sp.dell(x0 - big * 0.4, y0 - 2.0, big * 0.5, 2.0, g, ps, rag=0.5)
            for i in range(5):
                x = x0 - big + i * big * 0.5
                sp.cap(x, y0 - 0.4, x + rng.uniform(-1, 1), y0 - rng.uniform(2.2, 4.2), 0.7, 0.35, g, line=False)
    elif kind == "stump":
        m = sp.material((132, 92, 62), surf="bark", name="bark")
        t = sp.material((222, 184, 130), name="wood")
        for d in (-1, 1, 0.3):
            sp.cap(x0, y0 - 3.5, x0 + d * 7.4, y0 - 1.0, 2.6, 0.9, m, join=d != -1)
        sp.cap(x0, y0 - 8.4, x0, y0 - 2.6, 5.4, 5.8, m, join=True)
        p = sp.ell(x0, y0 - 9.2, 5.5, 3.1, t, bias=0.1)
        for r in (0.72, 0.44, 0.18):
            n = 18
            sp.dline([(x0 + math.cos(i * math.tau / n) * 5.5 * r, y0 - 9.2 + math.sin(i * math.tau / n) * 3.1 * r) for i in range(n + 1)], 0.24, None, {p}, -0.5)
        cap = _cap(sp, t, s)
        if s == 3 or not dry:
            sp.dell(x0 - 1, y0 - 10.2, 4.4, 1.9, cap, {p}, rag=0.2)
        g = sp.material([(122, 176, 82), (104, 156, 74), (196, 122, 60), (226, 236, 246)][s], name="moss")
        sp.cap(x0 + 5.0, y0 - 1.0, x0 + 6.4, y0 - 4.4, 0.8, 0.4, g, line=False)
        sp.cap(x0 + 5.8, y0 - 1.0, x0 + 8.0, y0 - 3.4, 0.8, 0.4, g, line=False)
        mu = sp.material((222, 96, 76), name="shroom")
        if var % 2 == 0:
            sp.cap(x0 - 6.6, y0 - 1.2, x0 - 6.6, y0 - 3.2, 0.8, 0.7, t)
            sp.ell(x0 - 6.6, y0 - 4.0, 2.1, 1.5, mu)
    elif kind == "logs1":
        m = sp.material((140, 98, 64), surf="bark", name="bark")
        t = sp.material((226, 190, 136), name="wood")
        for dx, dy in ((-5.2, 0), (5.2, 0), (0, -7.4)):
            sp.cap(x0 + dx - 2, y0 - 5.0 + dy, x0 + dx + 5, y0 - 4.4 + dy, 4.4, 4.4, m)
            p = sp.ell(x0 + dx - 2.4, y0 - 5.0 + dy, 4.0, 4.2, t)
            for r in (0.66, 0.3):
                sp.dline([(x0 + dx - 2.4 + math.cos(i * 0.4) * 4 * r, y0 - 5 + dy + math.sin(i * 0.4) * 4.2 * r) for i in range(17)], 0.24, None, {p}, -0.5)
        cap = _cap(sp, m, s)
        sp.dell(x0 + 2.6, y0 - 15.6, 4.4, 1.6, cap, None, rag=0.2)
    elif kind == "bush":
        c = [(104, 176, 80), (74, 150, 70), (206, 126, 54), None][s]
        if under == MARSH and c:
            c = mix(c, (96, 130, 90), 0.4)
        m = sp.material(c or (228, 238, 248), surf="foliage", name="leaf")
        if c is None:
            sp.ramps[m] = FA._snow_ramp()
        for dx, dy, rx, ry in ((-6.4, -4.8, 5.4, 4.8), (6.4, -4.8, 5.6, 4.8), (0, -8.2, 6.6, 5.6), (0, -4.6, 7.4, 4.8)):
            sp.ell(x0 + dx, y0 + dy, rx, ry, m, tuft=0.08, teeth=9, tphase=dx, bias=-0.1)
        b = sp.ink("berry", [(250, 240, 250), (232, 70, 84), (222, 60, 60), (240, 246, 252)][s])
        b2 = sp.ink("berry2", [(255, 214, 236), (255, 150, 150), (255, 140, 120), (255, 255, 255)][s])
        for i in range(8 if var % 2 == 0 else 0):
            a, r = rng.uniform(0, 6.28), rng.uniform(0.1, 0.9)
            X, Y = (x0 + math.cos(a) * r * 9.5) * S, (y0 - 6.6 + math.sin(a) * r * 4.6) * S
            sp.iell(X, Y, 1.9, 1.9, b, clip=True)
            sp.iell(X - 0.5, Y - 0.6, 0.8, 0.8, b2, clip=True)
    elif kind == "mushroom":
        t = sp.material((244, 232, 214), name="stem")
        h = sp.material(((222, 74, 66), (190, 120, 74), (120, 110, 200), (236, 160, 70))[var % 4], surf="gloss", name="capm")
        for dx, k in ((3.4, 0.62), (-1.6, 1.0)):
            sp.cap(x0 + dx, y0 - 1.2, x0 + dx, y0 - 4.4 * k, 1.5 * k, 1.2 * k, t)
            p = sp.ell(x0 + dx, y0 - 5.6 * k, 4.2 * k, 3.0 * k, h)
            w = sp.material((255, 248, 236), name="dot") if dx > 0 else w
            for a, b, r in ((-1.8, -6.2, 0.7), (1.0, -6.9, 0.8), (2.2, -5.0, 0.6)):
                sp.dell(x0 + dx + a * k, y0 + b * k, r * k, r * k * 0.8, w, {p})
    elif kind == "shell":
        m = sp.material(((250, 190, 170), (250, 224, 170), (200, 190, 240), (255, 214, 224))[var % 4], name="shell")
        q = [(x0, y0 - 1)] + [(x0 + math.cos(a) * 4.6, y0 - 1.6 + math.sin(a) * 4.8) for a in [math.pi * (1.02 + 0.096 * i) for i in range(11)]]
        p = sp.poly(q, m, round_=0.9)
        for a in (1.25, 1.5, 1.75):
            sp.dline([(x0, y0 - 1), (x0 + math.cos(math.pi * a) * 4.4, y0 - 1.6 + math.sin(math.pi * a) * 4.6)], 0.24, None, {p}, -0.6)
    elif kind == "menhir":
        m = sp.material((150, 146, 158), surf="rock", name="rock")
        h = (25, 21, 28)[var % 3]
        q = [(x0 - 5.6, y0 - 1), (x0 - 6.2, y0 - h * 0.5), (x0 - 4.4, y0 - h * 0.92), (x0 - 1.0, y0 - h), (x0 + 3.6, y0 - h * 0.90), (x0 + 5.8, y0 - h * 0.45), (x0 + 6.0, y0 - 1)]
        p = sp.poly(q, m, round_=0.8, tilt=(-0.08, -0.05))
        cap = _cap(sp, m, s)
        sp.dell(x0 - 0.6, y0 - h * 0.98, 5.4, 2.6, cap, {p}, rag=0.2)
        ink = sp.ink("rune", (250, 206, 120))
        cx, cy = x0 * S, (y0 - h * 0.55) * S
        sp.iell(cx - 2, cy + 6, 2.6, 2.0, ink, rot=-0.4)
        sp.iline([(cx + 0.4, cy + 6), (cx + 0.4, cy - 8)], 1.5, ink)
        if var % 3:
            sp.iline([(cx + 0.4, cy - 8), (cx + 6, cy - 4)], 1.8, ink)
        g = sp.material([(110, 164, 74), (96, 148, 68), (160, 146, 66), (226, 236, 246)][s], name="moss")
        for i in range(6):
            x = x0 - 6 + i * 2.4
            sp.cap(x, y0 - 0.4, x + rng.uniform(-1, 1), y0 - rng.uniform(2.0, 4.6), 0.7, 0.35, g, line=False)
    elif kind == "cactus_s":
        m = sp.material((104, 166, 96), name="leaf")
        for dx, r in ((-4.5, 3.4), (4.2, 3.8), (0, 4.8)):
            p = sp.ell(x0 + dx, y0 - r * 0.92, r, r * 1.02, m)
            for a in (-0.5, 0, 0.5):
                sp.dline([(x0 + dx + a * r, y0 - r * 1.7), (x0 + dx + a * r * 1.5, y0 - 1)], 0.25, None, {p}, -0.55)
        f = sp.material((250, 150, 96), name="flower")
        sp.ell(x0, y0 - 9.8, 2.0, 1.4, f)
    elif kind == "bones":
        m = sp.material((240, 232, 214), name="bone")
        for i in range(4):
            x = x0 - 6 + i * 4
            sp.chain(spline([(x, y0 - 1, 0.7), (x - 1.6, y0 - 5.6, 0.8), (x + 1.2, y0 - 8.6 + i * 0.6, 0.5)], 5), m)
        sp.cap(x0 - 8, y0 - 1.4, x0 + 8, y0 - 1.6, 1.0, 0.8, m)
        sp.ell(x0 + 9.4, y0 - 2.8, 3.0, 2.6, m)
        ink = sp.ink("hole", (70, 56, 60))
        sp.iell((x0 + 10.2) * S, (y0 - 3.2) * S, 1.6, 1.8, ink)
    return sp


def pack(fn, S=2.0):
    """Four season drawings -> (index array, palette of season colours, crop offset from the foot)."""
    code, tab = fn(0, False).render()
    dry = [fn(s, True) for s in range(1, 4)]
    pal, index = [], {}
    out = np.zeros(code.shape, np.uint8)
    for c, (nm, rgb) in tab.items():
        cols = (rgb,) + tuple(d.colour(c)[1] for d in dry)
        if cols not in index:
            index[cols] = len(index) + 1
            pal.append(cols)
        out[code == c] = index[cols]
    ys, xs = np.where(out.any(1))[0], np.where(out.any(0))[0]
    y0, x0 = int(ys[0]), int(xs[0])
    return out[y0:int(ys[-1]) + 1, x0:int(xs[-1]) + 1], pal, (x0, y0)


def wild(kind, var, under):
    key = (kind, var % 4, under)
    if key not in _cache:
        a, pal, (x0, y0) = pack(lambda s, dry: draw(kind, var % 4, s, under, dry=dry))
        _cache[key] = (a, pal, (x0 - int(FOOT[0] * 2), y0 - int(FOOT[1] * 2)))
    return _cache[key]
