"""Trees and plants as season sets: every kind is drawn four times (spring, summer, autumn, winter) with the
same outline, then packed into one index picture with four palettes. Build time only."""
import math
import random

import pygame

from wildlings import creature_art as CA

SNOW = [(120, 146, 176), (170, 194, 218), (214, 228, 242), (240, 247, 253), (255, 255, 255)]
SEASONS = ("spring", "summer", "autumn", "winter")
LEAF = {      # leaf colour per season; None = snow-laden
    "oak": [(98, 178, 74), (58, 142, 66), (212, 134, 46), None],
    "oak2": [(112, 188, 84), (70, 156, 72), (198, 96, 44), None],
    "birch": [(160, 208, 92), (122, 186, 82), (240, 196, 66), None],
    "cherry": [(248, 176, 204), (92, 172, 84), (226, 138, 78), None],
    "maple": [(206, 160, 66), (214, 128, 52), (212, 74, 42), None],
    "maple2": [(188, 178, 70), (226, 152, 52), (232, 112, 44), None],
    "pine": [(44, 118, 80), (36, 104, 74), (44, 106, 72), "tips"],
    "willow": [(128, 178, 92), (100, 156, 82), (186, 164, 72), None],
}
TRUNK = (124, 84, 56)


class Tree(CA.Sprite):
    """A creature-sized canvas; snow materials get a hand-made ramp."""

    def snow_material(self, base):
        m = self.material(base)
        r = self.ramps[m]
        self.ramps[m] = [CA._mix(r[0], (54, 78, 96), 0.4), CA._mix(r[1], (120, 150, 172), 0.55), SNOW[2], SNOW[3], SNOW[4]]
        return m


def _leafmat(sp, kind, s):
    c = LEAF[kind][s]
    if c is None:
        base = LEAF[kind][1]
        g = (base[0] + base[1] + base[2]) // 3
        return sp.snow_material(CA._mix(base, (g, g, g), 0.55))
    if c == "tips":
        return sp.material(LEAF[kind][1])
    m = sp.material(c)
    if kind == "cherry" and s == 0:
        sp.ramps[m] = [(188, 98, 142), (226, 140, 178), (248, 184, 210), (254, 216, 232), (255, 241, 247)]
    return m


def _round(sp, kind, s, rng, cx, top, w, h, trunk_h, trunk_c=TRUNK, blobs=7, trunk_w=3.0):
    """Trunk plus a crown of overlapping leaf balls."""
    t = sp.material(trunk_c)
    base = 60.0
    sp.cap(cx, base - trunk_h - 3, cx, base - 1.5, trunk_w * 0.8, trunk_w, t)
    sp.cap(cx - trunk_w * 0.6, base - 1.8, cx + trunk_w * 0.9, base - 1.6, 1.6, 1.6, t, join=True)
    m = _leafmat(sp, kind, s)
    cy = top + h * 0.55
    back = []
    for i in range(blobs):
        a = math.pi * 2 * i / blobs + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.30, 0.36) * w
        back.append((cx + math.cos(a) * w * 0.27, cy + math.sin(a) * h * 0.24, r * 0.92, r * 0.82))
    back.sort(key=lambda b: -b[1])
    for x, y, rx, ry in back:
        sp.ell(x, y, rx, ry, m, join=False)
    sp.ell(cx - w * 0.08, cy - h * 0.12, w * 0.28, h * 0.26, m)
    # leaf texture: little light and dark commas
    for _ in range(int(w * h / 16)):
        x, y = rng.randint(int(cx - w / 2), int(cx + w / 2)), rng.randint(int(top), int(top + h))
        i = y * CA.W + x
        if 0 <= i < len(sp.mat) - 1 and sp.mat[i] == m:
            d = rng.choice((-0.36, 0.34))
            sp.lt[i] += d
            if sp.mat[i + 1] == m:
                sp.lt[i + 1] += d


def draw(kind, var, s):
    """One tree in one season on a 64 x 64 canvas, trunk foot at (32, 60)."""
    rng = random.Random("%s:%d" % (kind, var))
    sp = Tree(floor=60)
    k = 1.0 + 0.05 * (var % 3 - 1)
    if kind == "oak":
        _round(sp, "oak2" if var == 3 else "oak", s, rng, 32, 60 - 39 * k, 35 * k, 31 * k, 9)
    elif kind == "maple":
        _round(sp, "maple2" if var % 2 else "maple", s, rng, 32, 60 - 38 * k, 34 * k, 30 * k, 9, (110, 70, 50))
    elif kind == "cherry":
        _round(sp, "cherry", s, rng, 32, 60 - 37 * k, 35 * k, 27 * k, 11, (104, 70, 64))
    elif kind == "birch":
        _round(sp, "birch", s, rng, 32, 60 - 42 * k, 26 * k, 31 * k, 14, (226, 226, 220), 6, 2.2)
        for y, x in ((57, 31), (54, 33), (50, 31), (47, 32)):
            sp.dot(x, y, (70, 66, 74))
            sp.dot(x + 1, y, (70, 66, 74))
    elif kind == "pine":
        t = sp.material((104, 72, 52))
        sp.cap(32, 50, 32, 58.5, 2.2, 2.6, t)
        m = sp.material(LEAF["pine"][min(s, 2)])
        sn = sp.material((236, 244, 252))
        tiers = [(52, 14.5), (43, 12.0), (34, 9.4), (25.5, 6.6)]
        for n, (y, w) in enumerate(tiers):
            y, w = 60 - (60 - y) * k, w * k
            tip = y - 15 * k
            pts = [(32, tip), (32 + w * 0.55, y - 4), (32 + w, y + 0.5), (32 + w * 0.5, y - 0.6), (32 + w * 0.18, y + 1.6),
                   (32 - w * 0.2, y - 0.4), (32 - w * 0.55, y + 1.4), (32 - w, y), (32 - w * 0.5, y - 5)]
            p = sp.poly(pts, m, cone=True, tilt=(-0.1, -0.2))
            for _ in range(int(w * 2)):
                x, yy = rng.randint(int(32 - w), int(32 + w)), rng.randint(int(tip), int(y))
                i = yy * CA.W + x
                if sp.pid[i] == p:
                    sp.lt[i] += rng.choice((-0.35, 0.3))
            if LEAF["pine"][s] == "tips":
                cap = [(32, tip), (32 + w * 0.46, y - 5.5), (32 + w * 0.2, y - 7), (32 + w * 0.05, y - 4.5),
                       (32 - w * 0.25, y - 7), (32 - w * 0.6, y - 3.2), (32 - w * 0.42, y - 7)]
                sp.dpoly(cap, sn, {p}, tone=0.35)
    elif kind == "willow":
        t = sp.material((112, 88, 62))
        sp.cap(31, 38, 32, 58, 3.0, 4.0, t)
        m = _leafmat(sp, "willow", s)
        for i in range(12):
            x = 13.5 + i * 3.4
            ln = 13 + (i * 7 + var * 3) % 10
            sp.cap(x, 28, x + (x - 32) * 0.07, 31 + ln, 2.1, 1.0, m, join=False, bias=-0.22)
        for x, y, rx, ry in ((20, 31, 8, 7), (44, 31, 8, 7), (27, 26, 10, 8), (38, 27, 10, 8), (32, 23, 9, 7)):
            sp.ell(x, y, rx, ry, m)
    elif kind == "palm":
        t = sp.material((176, 130, 82))
        lean = (-5, 5, -3, 4)[var]
        pts = CA._spline([(32, 58, 2.6), (32 + lean * 0.2, 46, 2.1), (32 + lean, 32, 1.8)], 5)
        sp.chain(pts, t)
        for i in range(1, 8):
            sp.dcap(28 + lean * i / 14, 57 - i * 3.4, 37 + lean * i / 14, 56.5 - i * 3.4, 0.5, None, tone=-0.4)
        g = [(70, 164, 84), (62, 156, 80), (92, 160, 76), (110, 170, 140)][s]
        m = sp.material(g)
        hx, hy = 32 + lean, 31
        for a in (2.75, 0.4, 3.35, -0.2, 3.9, -0.8, 4.7):
            ex, ey = hx + math.cos(a) * 15, hy + math.sin(a) * 8 + 5 + 3 * abs(math.cos(a))
            mx, my = hx + math.cos(a) * 8, hy + math.sin(a) * 8 - 2
            sp.chain(CA._spline([(hx, hy, 1.7), (mx, my, 2.4), (ex, ey, 0.8)], 4), m)
        c = sp.material((140, 96, 58))
        sp.ell(hx - 2, hy + 3, 2, 2, c)
        sp.ell(hx + 2.5, hy + 3.4, 2, 2, c)
    elif kind == "cactus":
        m = sp.material((86, 150, 88))
        h = (26, 20, 24, 16)[var]
        sp.cap(32, 60 - h, 32, 58, 4.2, 4.6, m)
        if var != 3:
            sp.chain([(34, 60 - h * 0.45, 2.4), (41, 60 - h * 0.45, 2.4), (42, 60 - h * 0.8, 2.3)], m)
        if var in (0, 2):
            sp.chain([(30, 60 - h * 0.3, 2.3), (23, 60 - h * 0.32, 2.3), (22, 60 - h * 0.62, 2.1)], m)
        for y in range(int(60 - h), 58, 4):
            sp.dot(31, y, (238, 240, 214))
            sp.dot(34, y + 2, (238, 240, 214))
        if var in (1, 2):
            f = sp.material((246, 120, 160))
            sp.ell(32, 59 - h - 3, 2.4, 2.0, f)
    elif kind == "dead":
        t = sp.material((74, 58, 62))
        sp.cap(32, 34, 32, 58, 2.2, 3.4, t)
        for pts in ([(32, 44, 1.8), (24, 36, 1.4), (20, 28, 0.9)], [(32, 40, 1.6), (40, 32, 1.3), (45, 31, 0.8)],
                    [(32, 36, 1.6), (30, 26, 1.1), (33, 20, 0.7)])[: 3 if var % 2 == 0 else 2]:
            sp.chain(pts, t)
        for x, y in ((31, 52), (33, 47), (32, 41)):
            if var != 1:
                sp.dot(x, y, (255, 150, 60))
    return sp.render()


KINDS = ("oak", "birch", "maple", "cherry", "pine", "willow", "palm", "cactus", "dead")
FOOT = (32, 60)
_cache = {}


def unify(images):
    """Season pictures -> (index bytes with 0 = clear, [(4 colours)...]), all the same size."""
    w, h = images[0].get_size()
    raw = [pygame.image.tobytes(im, "RGBA") for im in images]
    pal, out = {}, bytearray(w * h)
    for i in range(w * h):
        px = tuple(r[i * 4:i * 4 + 4] for r in raw)
        if all(p[3] < 128 for p in px):
            continue
        key = tuple(tuple(p[:3]) if p[3] >= 128 else None for p in px)
        out[i] = pal.setdefault(key, len(pal) + 1)
    return bytes(out), list(pal), (w, h)


def tree_set(kind, var):
    """(index bytes, palette of 4-season colours, crop rect) for one tree."""
    key = (kind, var)
    if key not in _cache:
        ims = [draw(kind, var, s) for s in range(4)]
        box = ims[0].get_bounding_rect()
        for im in ims[1:]:
            box.union_ip(im.get_bounding_rect())
        ims = [im.subsurface(box).copy() for im in ims]
        idx, pal, size = unify(ims)
        _cache[key] = (idx, pal, size, (box.x - FOOT[0], box.y - FOOT[1]))
    return _cache[key]
