"""Trees in high resolution as season sets (build time only).

Every kind is drawn once per variant; spring, summer, autumn and winter share the same picture and differ only in
their colours. Units: canvas 80 x 88, trunk foot at (40, 82), 16 units per tile.
"""
import math
import random

import numpy as np

import hd
from hd import mix, spline

SNOW = (232, 240, 250)
W, H = 80, 88
FOOT = (40, 82)
LEAF = {      # leaf colour per season; None = laden with snow
    "oak": [(98, 178, 74), (62, 146, 66), (214, 138, 48), None],
    "oak2": [(116, 190, 84), (74, 158, 72), (200, 100, 46), None],
    "birch": [(162, 210, 92), (126, 188, 82), (242, 200, 70), None],
    "cherry": [(248, 180, 208), (96, 174, 86), (228, 142, 80), None],
    "maple": [(206, 164, 70), (216, 132, 54), (214, 78, 44), None],
    "maple2": [(190, 180, 72), (228, 156, 54), (234, 116, 46), None],
    "pine": [(46, 120, 82), (38, 106, 76), (46, 108, 74), (52, 104, 92)],
    "willow": [(130, 180, 92), (102, 158, 84), (188, 166, 74), None],
}


def _texture():
    """Small leaf dabs, light above dark, tiled."""
    if "foliage" in hd.TEX:
        return
    T = hd.T
    rng = np.random.default_rng(12)
    a = np.zeros((T, T), np.float32)
    dab = [(0, 0, 1.0), (0, 1, 1.0), (0, 2, 0.7), (1, -1, 0.6), (1, 0, 0.8), (1, 1, 0.3), (2, 0, -1.0), (2, 1, -1.0), (2, 2, -0.7), (1, 3, -0.8)]
    for gy in range(0, T, 6):
        for gx in range(0, T, 7):
            y, x = gy + rng.integers(0, 4), gx + (gy // 6 % 2) * 3 + rng.integers(0, 3)
            f = rng.uniform(0.6, 1.1)
            for dy, dx, v in dab:
                a[(y + dy) % T, (x + dx) % T] = v * f
    hd.TEX["foliage"] = a
    hd.SURF["foliage"] = ("foliage", 1.25, 0.0)
    b = np.zeros((T, T), np.float32)
    for x in range(0, T, 4):
        for y in range(T):
            b[y, (x + (y // 5) % 2) % T] = -0.8 if (y + x * 3) % 11 else 0
            b[y, (x + 1 + (y // 5) % 2) % T] = 0.5
    hd.TEX["needles"] = b
    hd.SURF["needles"] = ("needles", 0.9, 0.0)


def _snow_ramp():
    return [(104, 130, 164), (138, 164, 194), (178, 200, 222), (208, 224, 240), (230, 240, 249), (243, 248, 253), (251, 253, 255), (255, 255, 255)]


def _leaf(sp, kind, s, surf="foliage", key="leaf"):
    c = LEAF[kind][s]
    if c is None:
        m = sp.material((228, 238, 248), surf=surf, name=key)
        sp.ramps[m] = _snow_ramp()
        return m
    m = sp.material(c, surf=surf, name=key)
    if kind == "cherry" and s == 0:
        sp.ramps[m] = [(170, 84, 128), (200, 112, 154), (228, 144, 182), (242, 170, 200), (250, 194, 216), (254, 216, 231), (255, 234, 243), (255, 246, 250)]
    return m


def _trunk(sp, c, s):
    m = sp.material(c if s != 3 else mix(c, (150, 150, 170), 0.18), surf="bark", name="trunk")
    return m


def _round(sp, kind, s, rng, cx, top, w, h, trunk_h, trunk_c=(124, 84, 56), blobs=8, trunk_w=3.4):
    """Trunk with roots plus a crown of overlapping leaf balls."""
    t = _trunk(sp, trunk_c, s)
    base = 82.0
    sp.chain([(cx, base - trunk_h - 5, trunk_w * 0.72), (cx + 0.3, base - trunk_h * 0.45, trunk_w * 0.8), (cx, base - 1.6, trunk_w)], t)
    for d, l in ((-1, 1.8), (1, 2.1), (0.2, 0.6)):
        sp.cap(cx, base - 3.4, cx + d * l * trunk_w * 0.62, base - 1.2, trunk_w * 0.55, 0.8, t, join=True)
    for d in (-1, 1):
        sp.cap(cx, base - trunk_h * 0.7, cx + d * w * 0.20, base - trunk_h - 5, trunk_w * 0.42, trunk_w * 0.3, t, join=True)
    m = _leaf(sp, kind, s)
    cy = top + h * 0.55
    back = []
    for i in range(blobs):
        a = math.pi * 2 * i / blobs + rng.uniform(-0.18, 0.18)
        r = rng.uniform(0.27, 0.33) * w
        back.append((cx + math.cos(a) * w * 0.31, cy + math.sin(a) * h * 0.27, r * 0.96, r * 0.86, rng.uniform(0, 6)))
    back.sort(key=lambda b: -b[1])
    for i, (x, y, rx, ry, ph) in enumerate(back):
        sp.ell(x, y, rx, ry, m, bias=-0.26 + 0.18 * (1 - (y - top) / h), tuft=0.07, teeth=13, tphase=ph, puff=0.96)
    sp.ell(cx - w * 0.07, cy - h * 0.10, w * 0.33, h * 0.31, m, tuft=0.06, teeth=15, bias=-0.05)
    sp.ell(cx + w * 0.14, cy + h * 0.10, w * 0.23, h * 0.20, m, tuft=0.07, teeth=11, bias=-0.12)


def draw(kind, var, s, S=2.0, dry=False):
    """One tree in one season."""
    _texture()
    rng = random.Random("%s:%d" % (kind, var))
    sp = hd.Canvas(W, H, S, floor=FOOT[1], dry=dry)
    k = 1.0 + 0.06 * (var % 3 - 1)
    x0, base = FOOT
    if kind == "oak":
        _round(sp, "oak2" if var == 3 else "oak", s, rng, x0, base - 49 * k, 44 * k, 38 * k, 12, blobs=9)
    elif kind == "maple":
        _round(sp, "maple2" if var % 2 else "maple", s, rng, x0, base - 48 * k, 42 * k, 37 * k, 12, (110, 70, 50), 9)
    elif kind == "cherry":
        _round(sp, "cherry", s, rng, x0, base - 46 * k, 45 * k, 34 * k, 13, (104, 70, 64), 9)
        if s in (0, 1, 2, 3):
            c = sp.ink("blossom", [(255, 250, 252), (250, 220, 110), (250, 190, 110), (255, 255, 255)][s])
            for _ in range(26):
                a, r = rng.uniform(0, 6.28), rng.uniform(0.15, 0.95)
                X, Y = (x0 + math.cos(a) * r * 20 * k) * S, (base - 28 * k + math.sin(a) * r * 14 * k) * S
                sp.iell(X, Y, 1.1, 1.0, c, clip=True)
    elif kind == "birch":
        _round(sp, "birch", s, rng, x0, base - 54 * k, 33 * k, 40 * k, 17, (228, 228, 222), 8, 2.7)
        ink = sp.ink("mark", (70, 66, 74))
        for y, x, l in ((79, -1.6, 2.0), (75, 0.4, 1.8), (70.5, -1.8, 1.6), (66.5, 0.6, 1.5)):
            sp.iline([((x0 + x) * S, y * S), ((x0 + x + l) * S, y * S)], 1.6, ink)
    elif kind == "pine":
        t = _trunk(sp, (104, 72, 52), s)
        sp.cap(x0, 70, x0, base - 1.4, 2.6, 3.2, t)
        m = sp.material(LEAF["pine"][s], surf="needles", name="leaf")
        sn = sp.material((236, 244, 252), name="cap")
        sp.ramps[sn] = _snow_ramp() if s == 3 else list(sp.ramps[m])
        tiers = [(14, 18.0, 19), (25, 15.2, 18), (36, 12.0, 17), (46.5, 8.4, 16)]
        for n, (up, w, hh) in enumerate(tiers):
            y, w = base - up * k, w * k
            tip = y - hh * k
            q = [(x0, tip), (x0 + w * 0.30, y - hh * 0.52), (x0 + w * 0.62, y - 5.2), (x0 + w, y + 0.6)]
            z = 6
            for i in range(1, z):
                f = 1 - 2 * i / z
                q.append((x0 + w * f * 0.94, y + (2.6 if i % 2 else 0.0) + 1.6 * (1 - f * f)))
            q += [(x0 - w, y + 0.2), (x0 - w * 0.60, y - 5.4), (x0 - w * 0.28, y - hh * 0.50)]
            p = sp.poly(q, m, tilt=(-0.10, -0.22), round_=1.0, bias=-0.06 * (3 - n) * 0.5, axis=0.0)
            cap = [(x0, tip), (x0 + w * 0.42, y - hh * 0.40), (x0 + w * 0.62, y - 4.4), (x0 + w * 0.36, y - 6.6), (x0 + w * 0.12, y - 4.2), (x0 - w * 0.14, y - 7.2), (x0 - w * 0.40, y - 3.6),
                   (x0 - w * 0.78, y - 1.6), (x0 - w * 0.46, y - hh * 0.42)]
            sp.dpoly(cap, sn, {p}, tone=0.30)
    elif kind == "willow":
        t = _trunk(sp, (112, 88, 62), s)
        sp.chain([(x0 - 1, 50, 3.4), (x0 + 0.6, 66, 3.8), (x0, base - 1.6, 5.0)], t)
        for d in (-1, 1):
            sp.cap(x0, base - 4, x0 + d * 6.4, base - 1.2, 2.2, 0.9, t, join=True)
        m = _leaf(sp, "willow", s)
        for i in range(17):
            x = x0 - 24 + i * 3.0
            ln = 17 + (i * 7 + var * 3) % 12 - abs(i - 8) * 0.3
            y1 = 36 + abs(i - 8) * 0.9
            sp.chain([(x, y1, 2.5), (x + (x - x0) * 0.06, y1 + ln * 0.55, 2.0), (x + (x - x0) * 0.05, y1 + ln, 0.8)], m, bias=-0.14 - 0.10 * (i % 2))
        for x, y, rx, ry in ((-15, 40, 11, 9), (15, 40, 11, 9), (-6, 34, 13, 10), (8, 35, 13, 10), (0, 30, 12, 9)):
            sp.ell(x0 + x, y, rx, ry, m, tuft=0.06, teeth=13)
    elif kind == "palm":
        t = sp.material((178, 132, 84), surf="smooth", name="trunk")
        lean = (-6, 6, -4, 5)[var]
        pts = spline([(x0, base - 1.8, 3.2), (x0 + lean * 0.2, 65, 2.6), (x0 + lean, 47, 2.2)], 6)
        p = sp.chain(pts, t)
        for i in range(1, 12):
            f = i / 12
            x, y = x0 + lean * f * f, base - 2 - 34 * f
            sp.dcap(x - 4, y + 0.6, x + 4, y - 0.4, 0.45, None, {p}, tone=-0.55)
        g = [(74, 168, 86), (66, 160, 82), (96, 164, 78), (120, 176, 146)][s]
        m = sp.material(g, surf="smooth", name="leaf")
        hx, hy = x0 + lean, 46
        for n, a in enumerate((2.75, 0.4, 3.4, -0.25, 3.95, -0.8, 4.7, 1.2, 1.9)):
            ex, ey = hx + math.cos(a) * 20, hy + math.sin(a) * 10 + 7 + 4 * abs(math.cos(a))
            mx, my = hx + math.cos(a) * 11, hy + math.sin(a) * 11 - 3
            q = spline([(hx, hy, 1.4), (mx, my, 3.0), (ex, ey, 0.7)], 7)
            p = sp.chain(q, m, bias=-0.12 if n > 6 else 0.0)
            for i in range(2, len(q) - 1):
                (xa, ya, ra), (xb, yb, _) = q[i], q[i - 1]
                dx, dy = xa - xb, ya - yb
                l = math.hypot(dx, dy) or 1
                sp.dcap(xa, ya, xa - dy / l * ra - dx * 0.4 + dx / l * 1.4, ya + dx / l * ra + dy / l * 1.4, 0.3, None, {p}, tone=-0.7)
        c = sp.material((140, 96, 58), name="nut")
        for dx, dy in ((-2.6, 3.4), (2.9, 3.9), (0.2, 5.0)):
            sp.ell(hx + dx, hy + dy, 2.3, 2.3, c)
    elif kind == "cactus":
        m = sp.material([(92, 158, 92), (86, 152, 88), (92, 150, 86), (110, 158, 122)][s], surf="smooth", name="leaf")
        h = (36, 28, 33, 21)[var]
        ps = {sp.cap(x0, base - h, x0, base - 2.4, 5.2, 5.6, m)}
        if var != 3:
            ps.add(sp.chain(spline([(x0 + 2, base - h * 0.42, 2.8), (x0 + 11, base - h * 0.42, 3.0), (x0 + 12, base - h * 0.60, 2.9), (x0 + 12, base - h * 0.82, 2.7)], 4), m))
        if var in (0, 2):
            ps.add(sp.chain(spline([(x0 - 2, base - h * 0.28, 2.8), (x0 - 11, base - h * 0.30, 2.8), (x0 - 12, base - h * 0.45, 2.7), (x0 - 12, base - h * 0.62, 2.5)], 4), m))
        for dx in (-2.6, 0.2, 3.0):
            sp.dline([(x0 + dx, base - h - 3), (x0 + dx, base - 2)], 0.3, None, ps, -0.6)
        ink = sp.ink("spine", (240, 242, 216))
        for y in range(int(base - h), int(base) - 3, 4):
            for dx in (-1.2, 1.6, 4.2, -4.0):
                sp.iell((x0 + dx) * S, (y + (dx > 0) * 2) * S, 0.8, 0.8, ink, clip=True)
        if var in (1, 2):
            f = sp.material((248, 124, 164), name="flower")
            for a in range(5):
                sp.ell(x0 + math.cos(a * 1.257) * 2, base - h - 5.4 + math.sin(a * 1.257) * 1.4, 1.7, 1.5, f)
            sp.ell(x0, base - h - 5.4, 1.1, 1.0, sp.material((255, 224, 110), name="flower2"))
    elif kind == "dead":
        t = sp.material((80, 64, 68), surf="bark", name="trunk")
        sp.chain([(x0 + 1, 46, 2.2), (x0 - 0.8, 62, 3.0), (x0, base - 1.8, 4.4)], t)
        for d in (-1, 1):
            sp.cap(x0, base - 4, x0 + d * 6, base - 1.2, 2.0, 0.8, t, join=True)
        for pts in ([(x0, 60, 2.4), (x0 - 9, 48, 1.7), (x0 - 14, 38, 0.9)], [(x0, 55, 2.2), (x0 + 10, 44, 1.6), (x0 + 17, 42, 0.9)], [(x0 + 1, 49, 2.0), (x0 - 2, 36, 1.4), (x0 + 2, 27, 0.8)],
                    [(x0 - 9, 48, 1.3), (x0 - 16, 47, 0.7)], [(x0 + 10, 44, 1.2), (x0 + 11, 34, 0.7)])[: 5 if var % 2 == 0 else 3]:
            sp.chain(spline(pts, 4), t, join=True)
        if var != 1:
            ink = sp.ink("ember", (255, 156, 66))
            for y, dx in ((72, -1.0), (66, 1.0), (57, 0.0)):
                sp.iline([((x0 + dx) * S, y * S), ((x0 + dx + 0.8) * S, (y + 2.4) * S)], 1.4, ink)
    return sp


KINDS = ("oak", "birch", "maple", "cherry", "pine", "willow", "palm", "cactus", "dead")
_cache = {}


def tree_set(kind, var, S=2.0):
    """(index array with 0 = clear, [four season colours per index], offset of the crop from the foot in pixels)."""
    key = (kind, var, S)
    if key not in _cache:
        code, tab = draw(kind, var, 0, S).render()
        dry = [draw(kind, var, s, S, dry=True) for s in range(1, 4)]
        pal, index = [], {}
        lut = {}
        for c, (nm, rgb) in tab.items():
            cols = (rgb,) + tuple(d.colour(c)[1] for d in dry)
            if cols not in index:
                index[cols] = len(index) + 1
                pal.append(cols)
            lut[c] = index[cols]
        out = np.zeros(code.shape, np.uint8)
        for c, i in lut.items():
            out[code == c] = i
        ys, xs = np.where(out.any(1))[0], np.where(out.any(0))[0]
        y0, x0 = int(ys[0]), int(xs[0])
        out = out[y0:int(ys[-1]) + 1, x0:int(xs[-1]) + 1]
        _cache[key] = (out, pal, (x0 - int(FOOT[0] * S), y0 - int(FOOT[1] * S)))
    return _cache[key]


def sheet(path, seasons=(0, 1, 2, 3)):
    """Preview: kinds down, variants and seasons across."""
    from PIL import Image
    cw, ch = 116, 128
    im = Image.new("RGB", (cw * 4 * len(seasons), ch * len(KINDS)), (124, 190, 96))
    for j, k in enumerate(KINDS):
        for v in range(4):
            a, pal, (ox, oy) = tree_set(k, v)
            for n, s in enumerate(seasons):
                lut = np.zeros((len(pal) + 1, 4), np.uint8)
                for i, cols in enumerate(pal):
                    lut[i + 1] = cols[s] + (255,)
                t = Image.fromarray(lut[a], "RGBA")
                im.paste(t, ((n * 4 + v) * cw + cw // 2 + ox, j * ch + ch - 8 + oy), t)
    im.save(path)
