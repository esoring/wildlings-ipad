"""Objects of towns and wilds in high resolution (build time only). Units: 16 per tile, drawn at 32 pixels per tile."""
import math
import random

import numpy as np

import flora_art as FA
import hd
from hd import mix, spline

LIT = (255, 222, 130)
# kind: (tiles wide, height of the picture in units, frames, variants)
import furniture_hd as FU

SPEC = {
    "lamp": (1, 44, 1, 1), "streetlamp": (1, 56, 1, 1), "lantern": (1, 40, 1, 1), "torch": (1, 40, 4, 1), "bench": (2, 28, 1, 1),
    "banner": (1, 52, 4, 3), "barrels": (2, 34, 1, 1), "crates": (1, 36, 1, 1), "haystack": (1, 32, 1, 1), "cart": (2, 36, 1, 1),
    "boat": (3, 30, 1, 2), "logs": (2, 30, 1, 1), "mailbox": (1, 32, 1, 1), "well": (2, 48, 1, 1), "planter": (1, 32, 1, 1),
    "statue": (1, 54, 1, 2), "stall": (3, 52, 1, 3), "pillar": (1, 54, 1, 2), "cafetable": (1, 44, 1, 1), "snowman": (1, 36, 1, 2),
    "scarecrow": (1, 44, 1, 1), "beehive": (1, 32, 1, 1), "container": (3, 40, 1, 2), "obelisk": (1, 62, 1, 1),
    "clothesline": (3, 40, 4, 1), "flowerbed": (2, 24, 1, 1), "piano": (2, 38, 1, 1), "signpost": (1, 44, 1, 1), "workbench": (2, 32, 1, 1),
    "crane": (2, 110, 1, 1), "poster": (1, 40, 1, 1), "ship": (8, 150, 1, 1), "campfire": (1, 34, 4, 1), "bones": (2, 28, 1, 1),
    "fossil": (2, 26, 1, 1), "tent": (2, 42, 1, 1), "skull": (1, 26, 1, 1), "fountain": (3, 66, 4, 2), "sign": (1, 30, 1, 1),
    "bramble": (1, 30, 1, 3), "boulder": (1, 34, 1, 3), "crystal": (1, 34, 1, 3), "chest": (1, 28, 2, 1), "orb": (1, 22, 1, 1),
    "mute": (1, 48, 2, 1), "berry": (1, 34, 4, 5), "pot": (1, 34, 1, 1), "nest": (2, 28, 1, 1), "trough": (2, 24, 1, 1),
    "tripod": (1, 40, 1, 1), "parcel": (1, 24, 1, 1), "note": (1, 34, 1, 1), "buoy": (1, 30, 1, 1), "goal": (1, 60, 1, 1), "ice": (1, 36, 1, 1),
    "flagpole": (1, 60, 4, 2), "pumpkin": (1, 26, 1, 2), "maypole": (1, 84, 4, 1), "cave": (3, 58, 1, 4), "bigtree": (7, 160, 1, 1),
    "dolmen": (3, 56, 1, 1), "shipwreck": (6, 90, 1, 1), "machine": (2, 52, 2, 1), "gate": (2, 50, 2, 1), "pedestal": (1, 34, 1, 1),
}
M = 10                        # free units left and right
SPEC.update(FU.SPEC)


def _snow(sp, base, s, name):
    m = sp.material((236, 244, 252), name=name)
    sp.ramps[m] = FA._snow_ramp() if s == 3 else list(sp.ramps[base])
    return m


def leaves(s):
    return [(112, 186, 84), (78, 156, 72), (214, 138, 58), None][s]


def draw(kind, var, s, f=0, dry=False):
    """s: season 0-3, f: frame."""
    FA._texture()
    if kind in FU.SPEC:
        return FU.draw(kind, var, s, f, dry)
    tw, hh, nf, nv = SPEC[kind]
    W = tw * 16 + 2 * M
    sp = hd.Canvas(W, hh, 2.0, floor=hh - 1, dry=dry)
    rng = random.Random("%s:%d" % (kind, var))
    yb = hh - 4                # ground line
    L = M                      # left edge of the footprint
    cx = W / 2
    S = 2.0
    mat, ell, cap, box, poly, chain = sp.material, sp.ell, sp.cap, sp.box, sp.poly, sp.chain
    WOOD, IRON = (150, 104, 66), (92, 90, 108)

    def snowtop(base, *ells):
        c = _snow(sp, base, s, "cap%d" % base)
        for x, y, rx, ry in ells:
            sp.dell(x, y, rx, ry, c, None, rag=0.15)

    if kind == "lamp":
        w, i = mat(WOOD, surf="bark"), mat(IRON, surf="metal")
        g = mat((255, 236, 170), True, name="lit")
        ell(cx, yb - 1, 3.4, 1.8, mat((150, 148, 156), surf="rock"))
        cap(cx, yb - 1, cx, yb - 29, 1.5, 1.2, w)
        cap(cx - 1, yb - 26, cx + 6, yb - 29, 0.7, 0.7, i)
        box(cx + 3.4, yb - 27, 5.4, 6.4, g, 1.0)
        for a in (3.4, 8.4):
            box(cx + a - 0.2, yb - 27, 0.8, 6.4, i, 0.2, line=False)
        poly([(cx + 2.2, yb - 27), (cx + 10, yb - 27), (cx + 6.1, yb - 30.6)], i)
        box(cx + 2.8, yb - 21, 6.6, 1.2, i, 0.4)
    elif kind == "streetlamp":
        i = mat((70, 84, 108), surf="metal")
        g = mat((255, 240, 190), True, name="lit")
        ell(cx, yb - 1, 4.2, 2.0, i)
        box(cx - 2.2, yb - 8, 4.4, 7, i, 1)
        cap(cx, yb - 6, cx, yb - 40, 1.3, 0.9, i)
        chain(spline([(cx - 8, yb - 38, 0.7), (cx - 5, yb - 42, 0.7), (cx, yb - 39, 0.8), (cx + 5, yb - 42, 0.7), (cx + 8, yb - 38, 0.7)], 5), i)
        for d in (-8, 8):
            ell(cx + d, yb - 35, 3.3, 3.5, g)
            box(cx + d - 2, yb - 39.6, 4, 1.6, i, 0.6)
        ell(cx, yb - 44, 1.4, 1.8, i)
    elif kind == "lantern":
        st = mat((160, 156, 166), surf="rock")
        r = mat((214, 76, 62), name="paper")
        g = mat((255, 206, 130), True, name="lit")
        box(cx - 4.6, yb - 3, 9.2, 3, st, 0.8)
        cap(cx, yb - 3, cx, yb - 16, 2.0, 1.6, st)
        box(cx - 4.4, yb - 18.6, 8.8, 2.6, st, 0.8)
        box(cx - 3.6, yb - 26, 7.2, 7.6, g, 1.2)
        for d in (-3.4, -0.4, 2.6):
            box(cx + d, yb - 26, 0.9, 7.6, r, 0.2, line=False)
        p = poly([(cx - 7.4, yb - 25), (cx + 7.4, yb - 25), (cx + 3, yb - 31), (cx - 3, yb - 31)], st, round_=0.8)
        snowtop(st, (cx, yb - 30, 6, 2.0))
        ell(cx, yb - 32, 1.5, 1.7, st)
    elif kind in ("torch", "campfire"):
        fl, f2, f3 = mat((248, 120, 48), True), mat((255, 190, 74), True), mat((255, 244, 180), True)
        w = mat(WOOD, surf="bark")
        if kind == "torch":
            cap(cx, yb, cx, yb - 20, 1.3, 1.6, w)
            box(cx - 3, yb - 23, 6, 4, mat(IRON, surf="metal"), 1)
            y, k = yb - 22, 1.0
        else:
            st = mat((146, 142, 152), surf="rock")
            for a in range(9):
                t = a * math.tau / 9
                if math.sin(t) < 0.2:
                    ell(cx + math.cos(t) * 7, yb - 2.6 + math.sin(t) * 2.4, 2.0, 1.7, st)
            for d in (-1, 1):
                cap(cx + d * 5.6, yb - 1.4, cx - d * 3, yb - 6, 1.5, 1.3, w)
            y, k = yb - 4, 1.25
        sw = (0, 0.9, 0.2, -0.9)[f]
        for m, r, h in ((fl, 4.0, 10), (f2, 2.7, 7), (f3, 1.4, 4)):
            pts = [(cx - r * k, y), (cx - r * k * 0.9, y - h * 0.45 * k), (cx + sw * k - 0.4, y - h * k * (1 + 0.1 * (f % 2))), (cx + r * k * 0.8, y - h * 0.5 * k), (cx + r * k, y), (cx, y + 1.6 * k)]
            poly([q[:2] for q in spline(pts, 4, True)], m, line=m == fl)
        if kind == "campfire":
            for a in range(9):
                t = a * math.tau / 9
                if math.sin(t) >= 0.2:
                    ell(cx + math.cos(t) * 7, yb - 2.6 + math.sin(t) * 2.4, 2.2, 1.8, st)
    elif kind == "bench":
        w, i = mat((178, 122, 74)), mat(IRON, surf="metal")
        for x in (L + 4, L + 28):
            cap(x, yb, x, yb - 14, 1.0, 1.0, i)
        for k in range(2):
            box(L + 1, yb - 15.4 + k * 3.6, 30, 2.8, w, 0.8)
        box(L + 0.5, yb - 7.6, 31, 3.0, w, 0.8)
        snowtop(w, (cx, yb - 7.4, 14, 1.0), (cx, yb - 15.2, 14, 0.8))
        for x in (L + 4, L + 28):
            cap(x, yb - 4.6, x, yb, 0.9, 0.9, i)
    elif kind in ("banner", "flagpole"):
        w = mat((206, 208, 220), surf="metal") if kind == "flagpole" else mat(WOOD)
        col = [(206, 74, 70), (70, 120, 200), (92, 160, 92)][var]
        c = mat(col, surf="cloth", name="cloth")
        g = mat((240, 204, 104), surf="metal", name="gold")
        ell(cx - 5, yb - 1, 2.6, 1.4, mat((150, 148, 156), surf="rock"))
        H = 41 if kind == "banner" else 52
        cap(cx - 5, yb - 1, cx - 5, yb - H, 0.9, 0.8, w)
        ell(cx - 5, yb - H - 1, 1.6, 1.6, g)
        ph = f * math.tau / 4
        if kind == "banner":
            cap(cx - 6, yb - H + 3, cx + 8, yb - H + 3, 0.7, 0.7, w)
            pts = [(cx - 4, yb - H + 3)] + [(cx - 4 + 11, yb - H + 3)]
            right = [(cx + 7 + math.sin(ph + j * 1.1) * 0.7 * j / 3, yb - H + 3 + j * 4.4) for j in range(1, 6)]
            left = [(cx - 4 + math.sin(ph + j * 1.1) * 0.7 * j / 3, yb - H + 3 + j * 4.4) for j in range(5, 0, -1)]
            p = poly(pts + right + [(cx + 1.5 + math.sin(ph + 5.5), yb - H + 21)] + left, c, round_=0.5)
            y = yb - H + 12
            sp.dell(cx + 1.5, y, 3.4, 3.4, g, {p})
            sp.dell(cx + 1.5, y, 2.2, 2.2, c, {p})
        else:
            top = [(cx - 4 + j * 3.4, yb - H + 1 + math.sin(ph - j * 1.0) * 0.9 * j / 3) for j in range(7)]
            low = [(x, y + 11) for x, y in reversed(top)]
            p = poly(top + low, c, round_=0.4)
            sp.dell(cx + 6, yb - H + 6.6, 3, 3, g, {p})
    elif kind == "barrels":
        w, i = mat((168, 114, 70), surf="bark"), mat(IRON, surf="metal")
        top = mat((206, 156, 100))
        for x, y in ((cx - 7.4, yb), (cx + 7.6, yb - 0.6), (cx + 0.2, yb - 3)):
            chain([(x, y - 3.6, 5.0), (x, y - 8, 5.8), (x, y - 12.6, 5.0)], w)
            ell(x, y - 15.4, 4.8, 2.0, top)
            for yy in (4.4, 12):
                sp.dline([(x - 5.6, y - yy - 0.6), (x, y - yy + 0.9), (x + 5.6, y - yy - 0.6)], 0.55, i, {sp.part - 1})
            snowtop(top, (x, y - 15.6, 4.0, 1.4))
    elif kind in ("crates", "parcel"):
        w = mat((196, 146, 92) if kind == "crates" else (214, 172, 120))
        d = mat((150, 104, 64) if kind == "crates" else (206, 82, 74))

        def crate(x, y, z):
            p = box(x, y - z, z, z, w, 0.8)
            q = box(x, y - z - z * 0.30, z, z * 0.34, w, 0.8, bias=0.25)
            if kind == "crates":
                for a in (0.06, 0.86):
                    sp.dpoly([(x + z * a, y - z), (x + z * (a + 0.1), y - z), (x + z * (a + 0.1), y), (x + z * a, y)], d, {p})
                sp.dline([(x + 1, y - 1), (x + z - 1, y - z + 1)], 0.8, d, {p})
            else:
                sp.dpoly([(x + z * 0.42, y - z * 1.3), (x + z * 0.58, y - z * 1.3), (x + z * 0.58, y), (x + z * 0.42, y)], d, {p, q})
                sp.dpoly([(x, y - z * 0.58), (x + z, y - z * 0.58), (x + z, y - z * 0.42), (x, y - z * 0.42)], d, {p})
            snowtop(w, (x + z / 2, y - z * 1.12, z * 0.42, z * 0.10))
        if kind == "crates":
            crate(cx - 8, yb, 11.5)
            crate(cx + 2, yb - 0.4, 8)
            crate(cx - 6, yb - 14.6, 9)
        else:
            crate(cx - 5.5, yb, 10.5)
    elif kind == "haystack":
        h = mat((230, 190, 98), surf="fur")
        ell(cx, yb - 7, 8.4, 7.2, h)
        ell(cx - 1.2, yb - 7.4, 6.4, 6.0, h, bias=0.10)
        for r in (0.7, 0.42, 0.16):
            sp.dline([(cx - 1.2 + math.cos(i * 0.42) * 6 * r, yb - 7.4 + math.sin(i * 0.42) * 5.6 * r) for i in range(16)], 0.3, None, {sp.part}, -0.5)
        snowtop(h, (cx, yb - 13, 6.4, 1.8))
    elif kind == "cart":
        w, i, h = mat((172, 118, 72)), mat(IRON, surf="metal"), mat((226, 186, 96), surf="fur")
        cap(L + 24, yb - 8, L + 36, yb - 4, 1.0, 0.8, w)
        ell(L + 13, yb - 15, 10, 5, h)
        ell(L + 18, yb - 14, 8, 4.4, h)
        p = poly([(L + 1, yb - 14), (L + 27, yb - 14), (L + 25, yb - 5), (L + 3, yb - 5)], w)
        for yy in (11, 8):
            sp.dline([(L + 1, yb - yy), (L + 27, yb - yy)], 0.3, None, {p}, -0.6)
        for x in (L + 8, L + 21):
            ell(x, yb - 4.4, 4.6, 4.6, w)
            ell(x, yb - 4.4, 3.3, 3.3, mat((92, 62, 48)), line=False)
            for a in range(4):
                t = a * math.pi / 4
                cap(x - math.cos(t) * 3.6, yb - 4.4 - math.sin(t) * 3.6, x + math.cos(t) * 3.6, yb - 4.4 + math.sin(t) * 3.6, 0.5, 0.5, w, line=False)
            ell(x, yb - 4.4, 1.1, 1.1, i)
        snowtop(h, (L + 15, yb - 18, 9, 2))
    elif kind == "boat":
        h = mat([(206, 92, 74), (76, 134, 190)][var])
        w = mat((186, 134, 84))
        inn = mat((116, 78, 56))
        p = poly([q[:2] for q in spline([(L - 1, yb - 13), (L + 7, yb - 12), (L + 24, yb - 11.4), (L + 41, yb - 12), (L + 50, yb - 15), (L + 44, yb - 3), (L + 24, yb - 1), (L + 5, yb - 3)], 5, True)], h, round_=0.8)
        sp.dline(spline([(L + 1, yb - 8.6), (L + 24, yb - 6.6), (L + 47, yb - 9.6)], 6), 0.7, mat((248, 240, 226)), {p})
        ell(L + 24, yb - 12.6, 21, 3.4, inn)
        for x in (L + 13, L + 25, L + 36):
            box(x, yb - 15, 3.4, 4.4, w, 0.6)
        chain(spline([(L - 1, yb - 13.4, 0.9), (L + 12, yb - 10.2, 0.9), (L + 24, yb - 9.6, 0.9), (L + 40, yb - 11, 0.9), (L + 50, yb - 15.4, 0.9)], 5), w)
        cap(L + 14, yb - 17, L + 34, yb - 9, 0.7, 0.7, w)
        ell(L + 35, yb - 8.6, 2.4, 1.2, w)
        snowtop(inn, (L + 24, yb - 12.8, 16, 1.6))
    elif kind == "logs":
        m, t = mat((142, 100, 66), surf="bark"), mat((228, 192, 138))
        for x, y in ((L + 6, 0), (L + 16, 0), (L + 26, 0), (L + 11, -8), (L + 21, -8)):
            ell(x, yb - 5 + y, 5.0, 5.0, m)
            p = ell(x, yb - 5 + y, 3.8, 3.8, t)
            for r in (0.66, 0.3):
                sp.dline([(x + math.cos(i * 0.4) * 3.8 * r, yb - 5 + y + math.sin(i * 0.4) * 3.8 * r) for i in range(17)], 0.24, None, {p}, -0.5)
        snowtop(m, (L + 11, yb - 17.4, 4, 1.4), (L + 21, yb - 17.4, 4, 1.4))
    elif kind == "mailbox":
        w, r = mat(WOOD, surf="bark"), mat((206, 78, 70), surf="gloss")
        cap(cx, yb, cx, yb - 11, 1.3, 1.2, w)
        box(cx - 5.6, yb - 20, 11.2, 8.6, r, 3.6)
        sp.dline([(cx - 4.4, yb - 14.4), (cx + 4.4, yb - 14.4)], 0.5, None, {sp.part}, -0.8)
        box(cx - 3, yb - 17.4, 6, 1.2, mat((70, 40, 44)), 0.4, line=False)
        y = mat((246, 206, 96))
        cap(cx + 6, yb - 15, cx + 6, yb - 21, 0.6, 0.6, y)
        box(cx + 5.6, yb - 22, 4, 2.6, y, 0.4)
        snowtop(r, (cx, yb - 20, 5, 1.2))
    elif kind == "well":
        st, w, r = mat((158, 156, 168), surf="rock"), mat(WOOD, surf="bark"), mat((186, 88, 70), surf="scale")
        for x in (cx - 11, cx + 11):
            cap(x, yb - 6, x, yb - 32, 1.2, 1.1, w)
        cap(cx - 11, yb - 25, cx + 11, yb - 25, 1.1, 1.1, w)
        ell(cx, yb - 11, 12.6, 4.6, st)
        ell(cx, yb - 11.4, 9.6, 3.0, mat((40, 60, 92)))
        cap(cx, yb - 25, cx, yb - 14, 0.35, 0.35, mat((226, 208, 170)))
        poly([(cx - 12.6, yb - 10.6), (cx - 6, yb - 7.4), (cx + 6, yb - 7.4), (cx + 12.6, yb - 10.6), (cx + 11.6, yb - 1.6), (cx + 5, yb), (cx - 5, yb), (cx - 11.6, yb - 1.6)], st, round_=0.4)
        poly([(cx - 16, yb - 29), (cx + 16, yb - 29), (cx + 11, yb - 41), (cx - 11, yb - 41)], r, round_=0.3)
        snowtop(r, (cx, yb - 40, 12, 3.4))
    elif kind == "planter":
        t = mat((196, 116, 80))
        g = mat(leaves(s) or (226, 236, 246), surf="foliage", name="leaf")
        poly([(cx - 5.6, yb - 8), (cx + 5.6, yb - 8), (cx + 4.2, yb), (cx - 4.2, yb)], t)
        box(cx - 6.4, yb - 10, 12.8, 2.8, t, 0.8)
        for dx, dy, r in ((-3.4, -13, 3.6), (3.4, -13, 3.6), (0, -16, 4.2)):
            ell(cx + dx, yb + dy, r, r * 0.92, g, tuft=0.1, teeth=8)
        for i, (dx, dy) in enumerate(((-4, -14), (0, -18.4), (3.6, -14.6), (-1, -13), (2, -17))):
            c = sp.ink("f%d" % (i % 2), [[(250, 160, 190), (255, 240, 246)], [(238, 84, 92), (252, 214, 96)], [(232, 150, 60), (250, 214, 110)], [(232, 240, 250), (210, 224, 242)]][s][i % 2])
            sp.iell((cx + dx) * S, (yb + dy) * S, 2.2, 2.0, c)
    elif kind == "statue":
        st = mat((168, 166, 178), surf="rock")
        b = mat((196, 160, 104) if var else (150, 172, 170), surf="metal")
        box(cx - 7, yb - 5, 14, 5, st, 0.8)
        box(cx - 5.6, yb - 13, 11.2, 8.6, st, 0.8)
        box(cx - 6.6, yb - 15, 13.2, 2.6, st, 0.8)
        y = yb - 15
        if var:                                       # a young deer-like Wildling
            for x in (-3.4, -1.4, 2.2, 4.0):
                cap(cx + x, y - 6, cx + x, y - 0.6, 0.9, 0.7, b)
            ell(cx + 0.4, y - 8, 5.6, 3.6, b)
            cap(cx - 3.6, y - 9, cx - 5, y - 14, 2.0, 1.6, b, join=True)
            ell(cx - 5.8, y - 15.6, 3.0, 2.6, b)
            ell(cx - 2.6, y - 18.2, 0.9, 2.4, b, rot=0.5)
            ell(cx - 7.0, y - 18.6, 0.9, 2.4, b, rot=-0.3)
            ell(cx + 6.2, y - 10, 1.4, 1.1, b)
        else:                                         # a singer with a lyre
            poly([(cx - 4.4, y), (cx - 2.6, y - 12), (cx + 2.6, y - 12), (cx + 4.4, y)], b, round_=0.9)
            ell(cx, y - 12, 3.4, 3.4, b)
            ell(cx, y - 17.4, 3.0, 3.3, b)
            cap(cx + 3, y - 12.6, cx + 5.4, y - 16.6, 1.1, 0.9, b)
            cap(cx - 3, y - 12.6, cx - 4.6, y - 9, 1.1, 0.9, b)
            chain(spline([(cx + 3.4, y - 17, 0.5), (cx + 4.4, y - 21, 0.5), (cx + 7, y - 19, 0.5), (cx + 9.4, y - 22, 0.5), (cx + 9, y - 17.4, 0.5)], 4), b)
        snowtop(st, (cx, yb - 14.8, 6, 0.8))
    elif kind == "stall":
        w = mat((176, 124, 78))
        c1 = mat([(74, 132, 200), (96, 176, 168), (206, 84, 66)][var])
        c2 = mat((250, 244, 230))
        for x in (L + 3, L + 45):
            cap(x, yb, x, yb - 34, 1.0, 1.0, w)
        p = box(L + 1, yb - 13, 46, 12.6, w, 0.8)
        for k in range(1, 6):
            sp.dline([(L + 1 + k * 7.7, yb - 13), (L + 1 + k * 7.7, yb)], 0.3, None, {p}, -0.6)
        box(L - 0.6, yb - 15.4, 49.2, 3.4, w, 0.8, bias=0.2)
        goods = [[(150, 190, 214), (232, 150, 130), (170, 200, 190)], [(250, 208, 196), (236, 224, 180), (190, 180, 236)], [(150, 88, 58), (172, 104, 64), (206, 146, 84)]][var]
        gm = [mat(c, surf="gloss" if var != 2 else "smooth") for c in goods]
        for k in range(8):
            x = L + 6 + k * 5.2
            if var == 0:
                ell(x, yb - 17, 2.9, 1.3, gm[k % 3], rot=-0.2)
                poly([(x + 2, yb - 17.4), (x + 4.4, yb - 19), (x + 4.4, yb - 16)], gm[k % 3])
            else:
                ell(x, yb - 17.2, 2.3, 2.0, gm[k % 3])
                ell(x + 2, yb - 19.4, 1.9, 1.7, gm[(k + 1) % 3])
        n = 7
        for k in range(n):
            x0, x1 = L - 3 + k * 54 / n, L - 3 + (k + 1) * 54 / n
            t0, t1 = L + 3 + k * 42 / n, L + 3 + (k + 1) * 42 / n
            poly([(t0, yb - 42), (t1, yb - 42), (x1, yb - 32), (x0, yb - 32)], c1 if k % 2 == 0 else c2, bevel=False, line=False, bias=0.02)
            ell((x0 + x1) / 2, yb - 32, (x1 - x0) / 2, 2.8, c1 if k % 2 == 0 else c2, bias=-0.1)
        snowtop(c2, (cx, yb - 41, 20, 2.4))
    elif kind == "pillar":
        st = mat((226, 194, 142), surf="rock")
        box(cx - 6.6, yb - 4, 13.2, 4, st, 0.8)
        top = yb - (34 if var == 0 else 17)
        p = cap(cx, yb - 5, cx, top, 4.6, 4.2, st)
        for x in (-2.4, 0, 2.4):
            sp.dline([(cx + x, yb - 5), (cx + x * 0.94, top)], 0.35, None, {p}, -0.35)
        if var == 0:
            box(cx - 6.4, top - 4, 12.8, 4, st, 0.8)
            box(cx - 7.4, top - 6.6, 14.8, 3.2, st, 0.8)
        else:
            poly([(cx - 4.4, top + 1), (cx - 3.4, top - 5), (cx - 0.6, top - 2), (cx + 1.8, top - 6), (cx + 4.4, top + 1)], st)
            ell(cx + 8, yb - 2, 3.2, 2.2, st)
    elif kind == "cafetable":
        i, t = mat(IRON, surf="metal"), mat((250, 246, 238))
        c = mat((220, 90, 80))
        cap(cx, yb, cx, yb - 32, 0.6, 0.6, i)
        for k in range(6):
            a0, a1 = -14 + k * 28 / 6, -14 + (k + 1) * 28 / 6
            poly([(cx, yb - 37), (cx + a0, yb - 27), (cx + a1, yb - 27)], c if k % 2 else t, line=False, round_=0.4, tilt=(a0 / 40, -0.2))
            ell(cx + (a0 + a1) / 2, yb - 27, 2.4, 1.6, c if k % 2 else t)
        ell(cx, yb - 1, 3, 1.4, i)
        ell(cx, yb - 11, 8, 3, t)
        cu = mat((120, 176, 206))
        for d in (-3.6, 3.4):
            box(cx + d - 1.3, yb - 14.4, 2.8, 2.8, cu, 0.8)
    elif kind == "snowman":
        sn = mat((240, 246, 253))
        sp.ramps[sn] = FA._snow_ramp()
        for y, r in ((6, 6.6), (14.4, 5.0), (21.4, 3.8)):
            ell(cx, yb - y, r, r * 0.95, sn)
        r = mat([(206, 74, 70), (76, 130, 200)][var], surf="cloth")
        cap(cx - 3.6, yb - 18, cx + 3.6, yb - 18, 1.3, 1.3, r)
        cap(cx + 2.6, yb - 17.6, cx + 4, yb - 12.4, 1.2, 1.0, r)
        k = sp.ink("coal", (52, 46, 60))
        for x, y in ((-1.4, 22.2), (1.4, 22.2), (0, 14.6), (0, 11.6)):
            sp.iell((cx + x) * S, (yb - y) * S, 1.5, 1.6, k)
        cap(cx, yb - 21, cx + 3.6, yb - 20.4, 0.8, 0.3, mat((240, 140, 60)))
        w = mat(WOOD)
        cap(cx - 4.4, yb - 14.6, cx - 10, yb - 18.6, 0.5, 0.4, w)
        cap(cx + 4.4, yb - 14.6, cx + 10, yb - 18, 0.5, 0.4, w)
        h = mat((70, 66, 86))
        box(cx - 4.6, yb - 26, 9.2, 1.6, h, 0.5)
        box(cx - 3.0, yb - 31, 6, 5.6, h, 0.8)
    elif kind == "scarecrow":
        w, h = mat(WOOD, surf="bark"), mat((236, 200, 118), surf="fur")
        sh, ov = mat((200, 84, 72), surf="cloth"), mat((82, 116, 170), surf="cloth")
        cap(cx, yb, cx, yb - 14, 1.0, 1.0, w)
        cap(cx - 10, yb - 20.6, cx + 10, yb - 20.6, 2.2, 2.2, sh)
        for d in (-1, 1):
            for k in range(3):
                cap(cx + d * 11, yb - 20.6, cx + d * 14, yb - 22.6 + k * 2, 0.5, 0.3, h)
        box(cx - 4.4, yb - 23, 8.8, 13, sh, 1.6)
        box(cx - 4.0, yb - 17, 8, 8.4, ov, 1.2)
        ell(cx, yb - 27.6, 4.2, 4.2, mat((240, 218, 170)))
        k = sp.ink("ink", (66, 50, 56))
        sp.iell((cx - 1.4) * S, (yb - 28) * S, 1.2, 1.4, k)
        sp.iell((cx + 1.6) * S, (yb - 28) * S, 1.2, 1.4, k)
        sp.iline([((cx - 1.6) * S, (yb - 25.8) * S), (cx * S, (yb - 25.2) * S), ((cx + 1.8) * S, (yb - 25.8) * S)], 1.2, k)
        ell(cx, yb - 30.8, 7.6, 1.8, h)
        poly([(cx - 4, yb - 31), (cx + 4, yb - 31), (cx + 1, yb - 37)], h, round_=0.8)
    elif kind == "beehive":
        h, w = mat((232, 186, 92), surf="fur"), mat(WOOD)
        for x in (-5, 5):
            cap(cx + x, yb, cx + x, yb - 4, 0.9, 0.9, w)
        box(cx - 8, yb - 6, 16, 2.6, w, 0.6)
        for k, r in enumerate((6.6, 6.4, 5.6, 4.2, 2.4)):
            ell(cx, yb - 8 - k * 3.0, r, 2.3, h)
        sp.iell(cx * S, (yb - 9) * S, 3.0, 2.6, sp.ink("hole", (70, 44, 40)))
        snowtop(h, (cx, yb - 20, 4, 2))
    elif kind == "container":
        c = mat([(196, 92, 76), (72, 140, 166)][var], surf="metal")
        p = box(L, yb - 21, 48, 21, c, 0.8)
        for k in range(12):
            sp.dline([(L + 2 + k * 4, yb - 19), (L + 2 + k * 4, yb - 2)], 0.6, None, {p}, -0.5)
            sp.dline([(L + 3.4 + k * 4, yb - 19), (L + 3.4 + k * 4, yb - 2)], 0.4, None, {p}, 0.3)
        box(L, yb - 28, 48, 7.6, c, 0.8, bias=0.2)
        snowtop(c, (cx, yb - 25, 23, 2.6))
    elif kind == "obelisk":
        st = mat((222, 188, 134), surf="rock")
        box(cx - 7.4, yb - 4, 14.8, 4, st, 0.8)
        box(cx - 6, yb - 8, 12, 4.6, st, 0.8)
        p = poly([(cx - 4.8, yb - 8), (cx + 4.8, yb - 8), (cx + 3.4, yb - 46), (cx - 3.4, yb - 46)], st, round_=0.7)
        poly([(cx - 3.6, yb - 45.6), (cx + 3.6, yb - 45.6), (cx, yb - 53)], mat((246, 206, 104), surf="metal"))
        k = sp.ink("glyph", (150, 104, 70))
        for j in range(7):
            y = (yb - 13 - j * 4.4) * S
            sp.iline([((cx - 2) * S, y), ((cx + rng.uniform(0, 2)) * S, y)], 1.4, k)
            sp.iell((cx + rng.uniform(-1.6, 1.6)) * S, y - 3.4, 1.4, 1.4, k)
    elif kind == "clothesline":
        w = mat(WOOD, surf="bark")
        for x in (L + 2, L + 46):
            cap(x, yb, x, yb - 27, 1.0, 0.9, w)
            cap(x - 2.6, yb - 26, x + 2.6, yb - 26, 0.7, 0.7, w)
        chain(spline([(L + 2, yb - 26, 0.3), (L + 24, yb - 23.6, 0.3), (L + 46, yb - 26, 0.3)], 8), mat((236, 226, 200)))
        ph = f * math.tau / 4
        for k, (c, h) in enumerate((((248, 246, 240), 13), ((226, 110, 104), 10), ((116, 170, 214), 13), ((250, 214, 112), 9))):
            x = L + 6 + k * 9.6
            y = yb - 24.8 + math.sin((x - L) / 48 * math.pi) * 1.6
            o = math.sin(ph + k) * 1.0
            poly([(x, y), (x + 7.6, y), (x + 7.6 + o, y + h), (x + 3.8 + o * 0.6, y + h - 0.6), (x + o, y + h)], mat(c, surf="cloth"), round_=0.6)
    elif kind == "flowerbed":
        st = mat((168, 162, 170), surf="rock")
        so = mat((122, 84, 60))
        g = mat(leaves(s) or (226, 236, 246), surf="foliage", name="leaf")
        box(L, yb - 5, 32, 5, st, 1.4)
        ell(cx, yb - 6, 14.6, 3, so)
        for k in range(7):
            x = L + 4 + k * 4
            ell(x, yb - 8.4 - (k % 2) * 1.4, 2.8, 2.6, g, tuft=0.12, teeth=7)
        cols = [[(250, 150, 186), (255, 240, 246), (246, 208, 98)], [(240, 84, 92), (252, 214, 96), (150, 110, 214)], [(232, 140, 60), (250, 206, 100), (190, 76, 66)], [(236, 243, 252), (214, 226, 244), (236, 243, 252)]][s]
        for k in range(9):
            c = sp.ink("f%d" % (k % 3), cols[k % 3])
            sp.iell((L + 3.4 + k * 3.2) * S, (yb - 10.4 - (k * 5 % 4) * 0.8) * S, 2.4, 2.2, c)
    elif kind == "piano":
        b, w = mat((64, 54, 72), surf="gloss"), mat((252, 250, 244))
        for x in (L + 4, L + 27):
            cap(x, yb - 8, x, yb, 1.3, 0.9, b)
        box(L + 1, yb - 26, 30, 14, b, 1.0)
        box(L + 0, yb - 28, 32, 2.8, b, 0.8)
        box(L + 0.6, yb - 13, 31, 5, b, 1.0)
        box(L + 2.4, yb - 14.4, 27.2, 3.0, w, 0.3)
        k = sp.ink("key", (46, 38, 54))
        for j in range(11):
            if j % 7 not in (2, 6):
                sp.ipoly([((L + 4.4 + j * 2.4) * S, (yb - 14.4) * S), ((L + 5.6 + j * 2.4) * S, (yb - 14.4) * S), ((L + 5.6 + j * 2.4) * S, (yb - 12.8) * S), ((L + 4.4 + j * 2.4) * S, (yb - 12.8) * S)], k)
        box(L + 10, yb - 23, 12, 7, mat((246, 236, 206)), 0.4)
    elif kind in ("signpost", "sign"):
        w, t = mat((172, 120, 74)), mat(WOOD, surf="bark")
        k = sp.ink("ink", (92, 60, 46))
        if kind == "sign":
            for x in (-4.6, 4.6):
                cap(cx + x, yb, cx + x, yb - 8, 0.9, 0.9, t)
            box(cx - 8, yb - 18, 16, 10.6, w, 1.0)
            for j, ln in enumerate((9, 11, 6)):
                sp.iline([((cx - 5.6) * S, (yb - 15.6 + j * 2.8) * S), ((cx - 5.6 + ln) * S, (yb - 15.6 + j * 2.8) * S)], 1.5, k)
            snowtop(w, (cx, yb - 18, 7, 1.0))
        else:
            cap(cx, yb, cx, yb - 32, 1.2, 1.1, t)
            for j, d in enumerate((1, -1, 1)):
                y = yb - 29 + j * 6.4
                poly([(cx - 7 * d, y), (cx + 6 * d, y), (cx + 9.4 * d, y + 2.4), (cx + 6 * d, y + 4.8), (cx - 7 * d, y + 4.8)], w, round_=0.3)
                sp.iline([((cx - 4.6) * S, (y + 2.4) * S), ((cx + 4) * S, (y + 2.4) * S)], 1.4, k)
    elif kind == "workbench":
        w, i = mat((180, 128, 80)), mat(IRON, surf="metal")
        for x in (L + 3, L + 28):
            cap(x, yb, x, yb - 10, 1.3, 1.3, w)
        box(L, yb - 13, 32, 4, w, 0.8)
        box(L + 4, yb - 17, 7, 4.4, i, 0.8)
        cap(L + 16, yb - 15, L + 24, yb - 16.4, 0.7, 0.7, w)
        box(L + 22.6, yb - 19, 3, 5, i, 0.6)
        cap(L + 13, yb - 14.4, L + 15.4, yb - 20, 0.6, 0.5, i)
    elif kind == "crane":
        y, i = mat((244, 188, 70)), mat(IRON, surf="metal")
        box(L + 3, yb - 8, 26, 8, i, 1)
        for x in (L + 9, L + 23):
            cap(x, yb - 8, x, yb - 74, 1.2, 1.2, y)
        for k in range(8):
            a, b = (L + 9, L + 23) if k % 2 else (L + 23, L + 9)
            cap(a, yb - 8 - k * 8.2, b, yb - 16.2 - k * 8.2, 0.7, 0.7, y)
        box(L + 7, yb - 84, 18, 11, y, 1)
        box(L + 9, yb - 82, 7, 6, mat((150, 206, 226), surf="gloss"), 0.6)
        cap(L + 16, yb - 86, L + 40, yb - 98, 1.2, 0.9, y)
        cap(L + 16, yb - 82, L + 40, yb - 97, 0.8, 0.7, y)
        cap(L + 39, yb - 97, L + 39, yb - 60, 0.3, 0.3, i)
        chain(spline([(L + 39, yb - 60, 0.7), (L + 39, yb - 56, 0.7), (L + 36.6, yb - 54.6, 0.7), (L + 35.6, yb - 57, 0.6)], 4), i)
    elif kind in ("poster", "note"):
        w, p1, p2 = mat((168, 116, 72)), mat((250, 244, 226)), mat((250, 214, 120))
        for x in (-6, 6):
            cap(cx + x, yb, cx + x, yb - 21, 1.0, 1.0, w)
        box(cx - 9, yb - 23, 18, 14, w, 0.8)
        box(cx - 7.4, yb - 21.4, 7, 9.6, p1, 0.3)
        box(cx + 0.8, yb - 20.6, 6.6, 7.4, p2, 0.3)
        k = sp.ink("ink", (96, 76, 92))
        for j in range(4):
            sp.iline([((cx - 6.2) * S, (yb - 19.4 + j * 2) * S), ((cx - 1.8) * S, (yb - 19.4 + j * 2) * S)], 1.1, k)
        sp.iell((cx + 4) * S, (yb - 17.4) * S, 3.4, 3.4, sp.ink("red", (214, 84, 76)))
        if kind == "poster":
            poly([(cx - 11, yb - 23), (cx + 11, yb - 23), (cx, yb - 29)], w)
        snowtop(w, (cx, yb - 25, 7, 1.8))
    elif kind == "ship":
        h, w, sl = mat((150, 94, 64), surf="bark"), mat((206, 160, 104)), mat((250, 246, 234), surf="cloth")
        b = mat((74, 120, 184))
        X = L
        for x, top in ((X + 40, 128), (X + 84, 118)):
            cap(x, yb - 30, x, yb - top, 1.8, 1.2, w)
        for x, y0, y1, r in ((X + 40, 116, 82, 21), (X + 40, 80, 46, 25), (X + 84, 106, 76, 18), (X + 84, 74, 46, 21)):
            cap(x - r, yb - y0, x + r, yb - y0, 0.9, 0.9, w)
            q = spline([(x - r, yb - y0), (x + r, yb - y0), (x + r + 2.4, yb - (y0 + y1) / 2), (x + r - 1, yb - y1), (x, yb - y1 - 3), (x - r + 1, yb - y1), (x - r + 2.4, yb - (y0 + y1) / 2)], 4, True)
            p = poly([v[:2] for v in q], sl, round_=0.7)
            sp.dell(x + 1, yb - (y0 + y1) / 2, 5, 5, b, {p}) if y0 in (80, 74) else None
        p = poly([v[:2] for v in spline([(X - 6, yb - 33), (X + 10, yb - 29), (X + 64, yb - 26), (X + 112, yb - 30), (X + 136, yb - 41), (X + 122, yb - 12), (X + 104, yb), (X + 22, yb), (X + 4, yb - 12)], 5, True)], h, round_=0.6)
        for k in range(4):
            sp.dline(spline([(X - 2 + k * 3, yb - 24 + k * 6), (X + 64, yb - 19 + k * 5.4), (X + 128 - k * 5, yb - 28 + k * 7)], 8), 0.4, None, {p}, -0.6)
        chain(spline([(X - 6, yb - 34, 1.6), (X + 30, yb - 28.6, 1.6), (X + 64, yb - 27.4, 1.6), (X + 112, yb - 31, 1.6), (X + 137, yb - 42, 1.4)], 6), w)
        cap(X + 134, yb - 40, X + 146, yb - 50, 1.4, 0.8, w)
        gl = mat((255, 226, 150), True, name="lit")
        for x in (X + 18, X + 32, X + 46, X + 60, X + 74, X + 88, X + 102):
            ell(x, yb - 15 + abs(x - X - 60) * 0.03, 2.3, 2.3, w)
            ell(x, yb - 15 + abs(x - X - 60) * 0.03, 1.4, 1.4, gl)
        box(X + 2, yb - 46, 20, 14, h, 1)
        box(X + 0, yb - 48.6, 24, 3.4, w, 1)
        for x in (X + 6, X + 14):
            box(x, yb - 43, 4.6, 5, gl, 0.6)
        r = mat((206, 74, 70))
        poly([(X + 40, yb - 128), (X + 54, yb - 124), (X + 40, yb - 120)], r)
    elif kind == "bones":
        m = mat((244, 236, 218))
        cap(L + 2, yb - 2, L + 26, yb - 2.4, 1.2, 1.0, m)
        for k in range(5):
            x = L + 6 + k * 4.4
            h = (8, 12, 14, 12, 8)[k]
            chain(spline([(x, yb - 2, 0.8), (x - 2.8, yb - h * 0.7, 0.9), (x + 1.4, yb - h - 1, 0.6)], 5), m)
        ell(L + 29, yb - 4, 4.0, 3.4, m)
        sp.iell((L + 30) * S, (yb - 4.6) * S, 2, 2.2, sp.ink("hole", (84, 66, 66)))
    elif kind == "fossil":
        st, m = mat((206, 164, 112), surf="rock"), mat((248, 238, 214))
        ell(cx, yb - 4, 15, 5, st)
        ell(cx, yb - 6, 12.6, 4.8, st)
        q = [(cx - 1 + math.cos(t * 0.5) * (8 - t * 0.42), yb - 6.4 + math.sin(t * 0.5) * (4 - t * 0.21), 1.3 - t * 0.05) for t in range(18)]
        chain(q, m)
        for t in range(0, 14, 2):
            a = t * 0.5
            cap(cx - 1 + math.cos(a) * (7 - t * 0.4), yb - 6.4 + math.sin(a) * (3.5 - t * 0.2), cx - 1 + math.cos(a) * (9.6 - t * 0.42), yb - 6.4 + math.sin(a) * (4.8 - t * 0.21), 0.4, 0.4, m, line=False)
    elif kind == "tent":
        c, d = mat((214, 176, 116), surf="cloth"), mat((74, 52, 58))
        w = mat(WOOD)
        poly([(cx, yb - 26), (cx + 15, yb), (cx - 15, yb)], c, round_=0.5)
        poly([(cx, yb - 26), (cx + 5, yb - 28), (cx + 19, yb - 3), (cx + 15, yb)], c, bias=-0.35)
        poly([(cx, yb - 20), (cx + 5.6, yb), (cx - 5.6, yb)], d)
        poly([(cx - 1, yb - 20), (cx - 4.6, yb), (cx - 8, yb)], c, bias=0.2)
        cap(cx, yb - 24, cx, yb - 30, 0.6, 0.6, w)
    elif kind == "skull":
        m = mat((246, 238, 220))
        ell(cx, yb - 8, 6.6, 6, m)
        box(cx - 3.4, yb - 4.4, 6.8, 4.4, m, 1.2)
        k = sp.ink("hole", (74, 58, 62))
        for x in (-2.6, 2.6):
            sp.iell((cx + x) * S, (yb - 7.6) * S, 2.9, 3.2, k)
        chain(spline([(cx - 6, yb - 11, 1.4), (cx - 10, yb - 13, 1.1), (cx - 11, yb - 17.4, 0.5)], 4), m)
        chain(spline([(cx + 6, yb - 11, 1.4), (cx + 10, yb - 13, 1.1), (cx + 11, yb - 17.4, 0.5)], 4), m)
    elif kind == "fountain":
        st = mat((190, 190, 206), surf="rock")
        wa = mat((96, 178, 234) if var == 0 else (196, 228, 246), surf="gloss", name="water")
        hi = mat((214, 242, 255), True)
        ell(cx, yb - 8, 24, 9.4, st)
        ell(cx, yb - 10, 21, 7.4, wa)
        for k in range(5):
            a = k * 1.257 + (f * 0.3 if var == 0 else 0)
            sp.dell(cx + math.cos(a) * 14, yb - 10 + math.sin(a) * 4.6, 3.2, 0.7, hi)
        poly([v[:2] for v in spline([(cx - 24, yb - 8), (cx - 15, yb - 2.2), (cx, yb - 0.4), (cx + 15, yb - 2.2), (cx + 24, yb - 8), (cx + 22, yb - 1.6), (cx + 12, yb + 2.2), (cx, yb + 3), (cx - 12, yb + 2.2), (cx - 22, yb - 1.6)], 4, True)], st, round_=0.7)
        cap(cx, yb - 10, cx, yb - 29, 3.2, 2.2, st)
        ell(cx, yb - 29, 12, 4.6, st)
        ell(cx, yb - 30.4, 10, 3.2, wa)
        cap(cx, yb - 31, cx, yb - 42, 1.8, 1.3, st)
        ell(cx, yb - 43, 6.4, 2.6, st)
        ell(cx, yb - 44, 5, 1.7, wa)
        ell(cx, yb - 48, 2.0, 2.4, mat((246, 208, 110), surf="metal"))
        o = (f * 1.5) if var == 0 else 0
        for d in (-1, 1):                              # falling water or icicles
            for r0, y0, y1, n in ((6, 43, 31, 3), (11.4, 29, 11, 5)):
                for k in range(n):
                    x = cx + d * (r0 - k * 2.4 + (0.6 if k else 0))
                    ln = (y0 - y1) * (1 if var == 0 else 0.35 + 0.13 * (k % 3))
                    cap(x, yb - y0 + 1, x + d * 0.8, yb - y0 + ln, 0.75, 0.55 if var == 0 else 0.15, wa if (k + f) % 2 else hi, line=False)
            if var == 0:
                for k in range(3):
                    sp.dell(cx + d * (6 + k * 4 + o % 3), yb - 10 + (k % 2), 1.8, 0.7, hi)
    elif kind == "bramble":
        c = [(112, 88, 98), (150, 170, 196), (158, 120, 76)][var]
        m = mat(c, surf="bark")
        r = mat((206, 72, 92) if var != 1 else (150, 200, 236))
        g = mat(leaves(s) or (226, 236, 246), surf="foliage", name="leaf")
        for k in range(6):
            a = rng.uniform(-8, 8)
            b = rng.uniform(-8, 8)
            chain(spline([(cx + a, yb - 1, 1.3), (cx + (a + b) / 2 + rng.uniform(-6, 6), yb - rng.uniform(8, 16), 1.2), (cx + b, yb - rng.uniform(3, 12), 0.8)], 6), m)
        for k in range(12):
            x, y = cx + rng.uniform(-9, 9), yb - rng.uniform(3, 15)
            poly([(x - 0.9, y), (x + 0.9, y), (x + rng.uniform(-1, 1), y - 3)], r)
        for k in range(5):
            ell(cx + rng.uniform(-8, 8), yb - rng.uniform(3, 14), 2.2, 1.8, g, tuft=0.15, teeth=6)
    elif kind == "boulder":
        m = mat([(150, 148, 160), (206, 160, 106), (92, 82, 90)][var], surf="rock")
        q = [(cx + math.cos(i * math.tau / 9 + 0.3) * (9.4 + rng.uniform(-1, 0.8)), yb - 10 + math.sin(i * math.tau / 9 + 0.3) * (9.6 + rng.uniform(-1, 0.8))) for i in range(9)]
        p = poly(q, m, round_=1.0, tilt=(-0.06, -0.1))
        sp.dline([(cx - 3, yb - 17), (cx - 0.6, yb - 12), (cx - 2.4, yb - 8), (cx + 1.4, yb - 4)], 0.5, None, {p}, -0.9)
        sp.dline([(cx - 0.6, yb - 12), (cx + 4, yb - 10)], 0.4, None, {p}, -0.8)
        snowtop(m, (cx - 1, yb - 18, 6.4, 2.2))
    elif kind in ("crystal", "ice"):
        c = (150, 222, 246) if kind == "ice" else [(150, 210, 250), (214, 160, 250), (250, 208, 130)][var]
        m = mat(c, surf="ice")
        for x, h, w, t in ((-5.4, 13, 2.6, -0.25), (5.6, 15, 2.8, 0.25), (0, 23, 3.8, 0.0), (-2.6, 9, 2.0, -0.1), (3.2, 8, 2.0, 0.12)):
            X = cx + x
            poly([(X - w, yb - 1), (X - w * 1.1 + t * h, yb - h * 0.72), (X + t * h * 1.2, yb - h), (X + w * 1.1 + t * h, yb - h * 0.72), (X + w, yb - 1)], m, round_=0.9)
    elif kind == "chest":
        w, g = mat((168, 108, 64), surf="bark"), mat((244, 204, 98), surf="metal")
        if f == 0:
            box(cx - 8, yb - 9, 16, 9, w, 0.8)
            box(cx - 8.6, yb - 15, 17.2, 7, w, 3.0)
        else:
            box(cx - 8.6, yb - 18, 17.2, 6, w, 2.6, bias=-0.2)
            box(cx - 8, yb - 12, 16, 4.4, mat((66, 42, 46)), 0.4)
            box(cx - 8, yb - 9, 16, 9, w, 0.8)
        for x in (-6.6, 5.0):
            box(cx + x, yb - (15 if f == 0 else 9), 1.8, 15 if f == 0 else 9, g, 0.3, line=False)
        box(cx - 1.8, yb - 10, 3.6, 4.4, g, 0.8)
    elif kind == "orb":                               # an item lying in the grass: a glass orb with a golden clasp
        gl, g = mat((130, 206, 220), surf="gloss"), mat((244, 204, 98), surf="metal")
        ell(cx, yb - 6, 5.6, 5.6, gl)
        box(cx - 5.8, yb - 6.8, 11.6, 1.7, g, 0.5, line=False)
        ell(cx, yb - 6, 1.7, 1.7, g)
    elif kind == "mute":                              # machine of the Hush: a black cone that swallows sound
        b, v2 = mat((70, 64, 92), surf="metal"), mat((176, 140, 236), True, name="lit2")
        for x in (-7, 7):
            cap(cx + x, yb, cx, yb - 12, 1.1, 1.1, b)
        cap(cx, yb - 1, cx, yb - 12, 1.1, 1.1, b)
        ell(cx, yb - 15, 5.6, 4.6, b)
        poly([(cx - 3.4, yb - 17), (cx + 3.4, yb - 17), (cx + 11, yb - 38), (cx - 11, yb - 38)], b, round_=0.6)
        ell(cx, yb - 38, 11, 3.8, b)
        ell(cx, yb - 38.4, 8.8, 2.6, mat((30, 24, 46)))
        for k in range(3):
            sp.dell(cx, yb - 22 - k * 5 - f * 1.6, 4.2 + k * 1.5, 0.6, v2, None)
        ell(cx, yb - 15, 1.8, 1.8, v2)
    elif kind == "berry":                             # f: growth 0-3
        g = mat(leaves(0), surf="foliage", name="leaf")
        so = mat((126, 88, 62))
        ell(cx, yb - 1.4, 7, 2.2, so)
        c = [(232, 78, 92), (96, 128, 226), (250, 204, 84), (168, 104, 214), (240, 146, 70)][var]
        m = mat(c, surf="gloss")
        if f == 0:
            for d in (-1, 1):
                ell(cx + d * 1.8, yb - 4, 2.0, 1.2, g, rot=d * -0.5)
        elif f == 1:
            cap(cx, yb - 2, cx, yb - 9, 0.7, 0.6, g)
            for d, y in ((-1, 6), (1, 8), (-1, 10.4)):
                ell(cx + d * 2.8, yb - y, 2.9, 1.6, g, rot=d * -0.4)
        else:
            cap(cx, yb - 2, cx, yb - 8, 1.2, 1.0, mat(WOOD, surf="bark"))
            for dx, dy, r in ((-4.6, -9, 4.4), (4.6, -9, 4.4), (0, -14, 5.4), (0, -9, 5)):
                ell(cx + dx, yb + dy, r, r * 0.9, g, tuft=0.08, teeth=9, bias=-0.1)
            if f == 3:
                for dx, dy in ((-5, -8), (5, -9.4), (0, -12), (-2.6, -15.6), (3, -15)):
                    ell(cx + dx, yb + dy, 2.0, 2.0, m)
            else:
                w = sp.ink("bloom", (255, 244, 248))
                for dx, dy in ((-5, -9), (5, -10), (0, -13), (-2.6, -16.6), (3, -16)):
                    sp.iell((cx + dx) * S, (yb + dy) * S, 2.2, 2.2, w)
    elif kind == "pot":
        i, st = mat((84, 80, 98), surf="metal"), mat((226, 160, 88))
        w = mat(WOOD, surf="bark")
        fl = mat((250, 150, 60), True)
        for d in (-1, 1):
            cap(cx + d * 9, yb, cx, yb - 26, 0.8, 0.8, w)
        for k in range(3):
            poly([(cx - 3 + k * 2, yb - 1), (cx - 2 + k * 2, yb - 6 - k % 2 * 2), (cx + k * 2, yb - 1)], fl, line=False)
        ell(cx, yb - 10, 7.2, 5.6, i)
        ell(cx, yb - 14, 6.8, 2.0, i)
        ell(cx, yb - 14.2, 5.6, 1.4, st)
        cap(cx, yb - 26, cx, yb - 16, 0.4, 0.4, i)
    elif kind == "nest":
        n, e = mat((196, 150, 90), surf="fur"), mat((250, 240, 222), surf="speck")
        ell(cx, yb - 6, 14, 5.6, n)
        for d in (-4.6, 4.4):
            ell(cx + d, yb - 9.4, 3.6, 4.6, e)
        poly([v[:2] for v in spline([(cx - 14, yb - 6), (cx, yb - 3.4), (cx + 14, yb - 6), (cx + 10, yb), (cx, yb + 1), (cx - 10, yb)], 5, True)], n, round_=0.8)
    elif kind == "trough":
        w, g = mat((168, 116, 72)), mat((206, 224, 120), surf="fur")
        ell(cx, yb - 8.4, 13, 2.8, g)
        p = box(L + 1, yb - 8, 30, 7, w, 1.0)
        sp.dline([(L + 1, yb - 4.4), (L + 31, yb - 4.4)], 0.3, None, {p}, -0.6)
        for x in (L + 4, L + 28):
            box(x - 1.4, yb - 9, 2.8, 9, w, 0.6)
    elif kind == "tripod":
        w, b = mat(WOOD), mat((72, 74, 92), surf="metal")
        for x in (-6, 6, 0.6):
            cap(cx + x, yb, cx, yb - 17, 0.7, 0.7, w)
        box(cx - 6, yb - 26, 12, 9, b, 1.4)
        ell(cx, yb - 21.4, 3.6, 3.6, b)
        ell(cx, yb - 21.4, 2.2, 2.2, mat((150, 210, 236), surf="gloss"))
        box(cx + 1, yb - 28, 4, 2.4, b, 0.6)
    elif kind == "buoy":
        r, w = mat((222, 84, 72), surf="gloss"), mat((250, 248, 240))
        g = mat((255, 230, 140), True, name="lit")
        ell(cx, yb - 4, 7, 4.4, r)
        poly([(cx - 4.4, yb - 6), (cx + 4.4, yb - 6), (cx + 2, yb - 19), (cx - 2, yb - 19)], r, round_=0.8)
        sp.dpoly([(cx - 6, yb - 14), (cx + 6, yb - 14), (cx + 6, yb - 10.4), (cx - 6, yb - 10.4)], w, {sp.part})
        ell(cx, yb - 21, 2, 2.2, g)
    elif kind == "goal":
        w = mat((240, 240, 246))
        r = mat((226, 84, 76))
        for k in range(9):
            cap(cx, yb - k * 5, cx, yb - k * 5 - 5, 1.2, 1.2, r if k % 2 else w, line=False)
        c = [mat((250, 250, 252)), mat((60, 56, 72))]
        for j in range(3):
            for i in range(4):
                box(cx + 1 + i * 4, yb - 47 + j * 4, 4, 4, c[(i + j) % 2], 0.1, line=False)
    elif kind == "pumpkin":
        m = mat((236, 138, 52))
        for d in (-4.4, 4.4, -2.4, 2.4, 0):
            ell(cx + d, yb - 6, 4.6, 5.8, m)
        cap(cx, yb - 11, cx + 1.4, yb - 15, 1.1, 0.8, mat((110, 146, 74)))
        if var:
            k = sp.ink("glow", (255, 226, 120))
            for d in (-3, 3):
                sp.ipoly([((cx + d - 1.6) * S, (yb - 6.4) * S), ((cx + d + 1.6) * S, (yb - 6.4) * S), ((cx + d) * S, (yb - 9.4) * S)], k)
            sp.iline([((cx - 4) * S, (yb - 4) * S), ((cx - 1.4) * S, (yb - 2.6) * S), ((cx + 1.4) * S, (yb - 2.6) * S), ((cx + 4) * S, (yb - 4) * S)], 2.4, k)
    elif kind == "maypole":
        w = mat((250, 246, 236))
        cols = [mat(c, surf="cloth") for c in ((236, 110, 140), (250, 206, 96), (118, 186, 120), (112, 162, 226))]
        cap(cx, yb, cx, yb - 72, 1.5, 1.2, w)
        ph = f * math.tau / 4
        for k in range(6):
            x = (k - 2.5) * 3.4
            chain(spline([(cx, yb - 70, 0.7), (cx + x * 1.6 + math.sin(ph + k) * 1, yb - 52, 0.8), (cx + x * 1.2 + math.sin(ph + k + 1) * 1.6, yb - 30, 0.8), (cx + x * 1.5 + math.sin(ph + k + 2) * 2, yb - 16, 0.7)], 6), cols[k % 4])
        g = mat(leaves(0), surf="foliage")
        ell(cx, yb - 71, 6.6, 2.6, g, tuft=0.15)
        for k in range(5):
            ell(cx - 5 + k * 2.5, yb - 71.6 + (k % 2), 1.4, 1.4, cols[k % 4])
    elif kind == "pedestal":
        st, g = mat((196, 196, 212), surf="rock"), mat((246, 208, 110), surf="metal")
        box(cx - 6.6, yb - 4, 13.2, 4, st, 0.8)
        cap(cx, yb - 5, cx, yb - 14, 4, 3.4, st)
        box(cx - 6, yb - 18, 12, 4, st, 0.8)
        box(cx - 6.2, yb - 18.6, 12.4, 1.2, g, 0.4, line=False)
    elif kind == "machine":
        b, v2, br = mat((86, 82, 112), surf="metal"), mat((176, 140, 236), True, name="lit2"), mat((206, 170, 110), surf="metal")
        box(L + 1, yb - 24, 30, 24, b, 1.6)
        for x in (L + 7, L + 25):
            cap(x, yb - 24, x, yb - 38, 2.4, 2.2, br)
            ell(x, yb - 39, 3.4, 2.0, br)
        ell(cx, yb - 13, 7.6, 7.6, br)
        ell(cx, yb - 13, 5.8, 5.8, v2)
        t = f * math.pi / 4
        for k in range(4):
            sp.dcap(cx, yb - 13, cx + math.cos(t + k * math.pi / 2) * 5.4, yb - 13 + math.sin(t + k * math.pi / 2) * 5.4, 0.7, b, None)
        for k in range(3):
            ell(L + 4 + k * 3.6, yb - 3.6, 1.1, 1.1, v2 if (k + f) % 2 else br)
    elif kind == "gate":
        st, w = mat((160, 158, 172), surf="rock"), mat((150, 98, 60), surf="bark")
        i = mat(IRON, surf="metal")
        if f == 0:
            p = box(L + 3, yb - 30, 26, 30, w, 0.8)
            for k in range(1, 5):
                sp.dline([(L + 3 + k * 5.2, yb - 30), (L + 3 + k * 5.2, yb)], 0.35, None, {p}, -0.6)
            for y in (8, 23):
                box(L + 3, yb - y, 26, 2, i, 0.4, line=False)
        for x in (L - 2, L + 27):
            box(x, yb - 34, 7, 34, st, 1.0)
            box(x - 1, yb - 38, 9, 4.6, st, 1.0)
        snowtop(st, (L + 1.5, yb - 37.6, 4, 1), (L + 30.5, yb - 37.6, 4, 1))
    elif kind == "cave":
        c = [(142, 138, 150), (88, 78, 86), (214, 170, 114), (170, 180, 206)][var]
        m = mat(c, surf="rock")
        d = mat((34, 26, 44))
        for x, y, rx, ry in ((L + 7, 13, 13, 15), (L + 41, 13, 13, 15), (L + 14, 27, 13, 13), (L + 34, 27, 13, 13), (L + 24, 33, 15, 14), (L + 24, 14, 22, 18)):
            n = 11
            q = [(x + math.cos(i * math.tau / n + x) * rx * rng.uniform(0.86, 1.06), yb - y + math.sin(i * math.tau / n + x) * ry * rng.uniform(0.88, 1.06)) for i in range(n)]
            poly(q, m, round_=0.9, tilt=(-0.05, -0.1))
        q = [(L + 14, yb + 1), (L + 14.6, yb - 15), (L + 18, yb - 22), (L + 24, yb - 24.6), (L + 30, yb - 22), (L + 33.4, yb - 15), (L + 34, yb + 1)]
        poly(q, d, bevel=False, bias=-0.3)
        for x, y, r in ((L + 13, 2, 3.4), (L + 35.4, 2.2, 3.6), (L + 12.4, 8, 2.8), (L + 36, 9, 3.0)):
            ell(x, yb - y, r, r * 0.9, m)
        g = mat([(110, 164, 74), (96, 148, 68), (180, 130, 60), (226, 236, 246)][s] if var in (0,) else [(196, 160, 104), (90, 80, 86), (206, 164, 108), (236, 243, 251)][var], name="moss")
        for k in range(12):
            x = L + 2 + k * 4
            y = yb - 37 - 9 * math.sin((k + 0.5) / 12 * math.pi) + rng.uniform(-1, 2)
            if not 12 < x - L < 0:
                sp.dell(x, y + 4, 4.4, 2.6, g, None, rag=0.4)
        snowtop(m, (L + 24, yb - 45, 14, 3.4), (L + 9, yb - 38, 7, 2.4), (L + 40, yb - 38, 7, 2.4))
    elif kind == "dolmen":
        m = mat((156, 152, 164), surf="rock")
        g = mat([(110, 164, 74), (96, 148, 68), (180, 130, 60), (226, 236, 246)][s], name="moss")
        d = mat((46, 38, 64))
        gl = mat((190, 214, 255), True, name="lit2")
        poly([(L + 8, yb), (L + 9, yb - 30), (L + 39, yb - 30), (L + 40, yb)], m, bias=-0.3)
        box(L + 14, yb - 26, 20, 26, d, 1.2)
        q = [(cx + math.cos(t * 0.55) * (7 - t * 0.38), yb - 14 + math.sin(t * 0.55) * (7 - t * 0.38)) for t in range(18)]
        sp.dline(q, 0.6, gl)
        for x in (L + 2, L + 34):
            poly([(x, yb), (x - 0.6, yb - 16), (x + 1.4, yb - 32), (x + 10, yb - 33), (x + 12, yb - 15), (x + 11.6, yb)], m, round_=0.8)
        poly([(L - 5, yb - 31), (L - 3, yb - 41), (L + 14, yb - 45), (L + 36, yb - 44), (L + 52, yb - 39), (L + 53, yb - 31), (L + 30, yb - 28.6)], m, round_=0.8)
        for x, y, r in ((L + 6, 42, 9), (L + 24, 45, 11), (L + 43, 41, 8)):
            sp.dell(x, yb - y, r, 2.6, g, None, rag=0.35)
    elif kind == "shipwreck":
        h, w = mat((132, 100, 82), surf="bark"), mat((178, 146, 112))
        d = mat((44, 34, 48))
        sl = mat((222, 214, 196), surf="cloth")
        cap(L + 54, yb - 22, L + 44, yb - 74, 1.8, 1.3, w)
        cap(L + 34, yb - 58, L + 60, yb - 63, 1.0, 0.9, w)
        poly([(L + 35, yb - 58), (L + 59, yb - 62.6), (L + 58, yb - 44), (L + 52, yb - 40), (L + 47, yb - 46), (L + 40, yb - 38), (L + 37, yb - 46)], sl, round_=0.5)
        p = poly([v[:2] for v in spline([(L - 4, yb - 26), (L + 14, yb - 27), (L + 50, yb - 22), (L + 84, yb - 26), (L + 102, yb - 38), (L + 92, yb - 12), (L + 74, yb), (L + 14, yb), (L, yb - 10)], 5, True)], h, round_=0.6)
        for k in range(4):
            sp.dline(spline([(L - 2, yb - 21 + k * 5), (L + 46, yb - 17 + k * 4.4), (L + 94 - k * 4, yb - 25 + k * 6)], 8), 0.4, None, {p}, -0.7)
        poly([(L + 36, yb + 1), (L + 34, yb - 9), (L + 39, yb - 16), (L + 46, yb - 14), (L + 54, yb - 17), (L + 61, yb - 9), (L + 60, yb + 1)], d, bevel=False)
        for x0, y0, x1, y1 in ((L + 34, 10, L + 42, 4), (L + 61, 11, L + 55, 3), (L + 48, 17, L + 49, 10)):
            cap(x0, yb - y0, x1, yb - y1, 1.2, 0.8, w)
        chain(spline([(L - 4, yb - 27, 1.4), (L + 20, yb - 27, 1.4), (L + 32, yb - 25, 1.2)], 5), w)
        chain(spline([(L + 62, yb - 24, 1.2), (L + 84, yb - 27, 1.4), (L + 103, yb - 39, 1.2)], 5), w)
        g = mat((104, 156, 112), surf="fur")
        for x in (L + 8, L + 24, L + 72, L + 88):
            ell(x, yb - 1.4, 5, 2.4, g)
    elif kind == "bigtree":
        b = mat((140, 98, 68), surf="bark")
        c = leaves(s)
        m = mat(c or (228, 238, 248), surf="foliage", name="leaf")
        if c is None:
            sp.ramps[m] = FA._snow_ramp()
        d = mat((52, 34, 40))
        gl = mat((255, 222, 140), True, name="lit")
        for x, y, rx, ry in ((cx - 36, 78, 25, 20), (cx + 36, 78, 25, 20), (cx - 20, 104, 28, 24), (cx + 22, 104, 28, 24), (cx, 124, 30, 24)):
            ell(x, yb - y, rx, ry, m, tuft=0.05, teeth=17, bias=-0.12)
        for d2, t2 in ((-1, 0), (1, 0.4)):
            chain(spline([(cx + d2 * 10, yb - 40, 9), (cx + d2 * 20, yb - 58, 6), (cx + d2 * 34, yb - 74, 3.4)], 6), b)
        poly([v[:2] for v in spline([(cx - 21, yb - 30), (cx - 17, yb - 66), (cx - 8, yb - 78), (cx + 8, yb - 78), (cx + 17, yb - 66), (cx + 21, yb - 30), (cx + 27, yb - 8), (cx + 38, yb), (cx + 14, yb + 1), (cx - 14, yb + 1), (cx - 38, yb), (cx - 27, yb - 8)], 5, True)], b, round_=1.0)
        for x0, x1 in ((-24, -44), (24, 44), (-16, -30), (17, 30)):
            chain(spline([(cx + x0 * 0.7, yb - 12, 6), (cx + (x0 + x1) / 2, yb - 4, 3.6), (cx + x1, yb - 0.6, 1.4)], 5), b)
        for x, y, rx, ry in ((cx - 26, 70, 15, 11), (cx + 28, 71, 15, 11), (cx, 88, 22, 15), (cx - 12, 98, 14, 12), (cx + 14, 99, 14, 12)):
            ell(x, yb - y, rx, ry, m, tuft=0.07, teeth=13, bias=-0.04)
        ell(cx, yb - 17, 10.4, 12.6, b, bias=0.1)
        poly([v[:2] for v in spline([(cx - 8, yb + 1), (cx - 8.4, yb - 14), (cx - 4, yb - 24), (cx + 4, yb - 24), (cx + 8.4, yb - 14), (cx + 8, yb + 1)], 5, True)], d, bevel=False)
        for x, y in ((-13, 44), (12, 52), (2, 62)):
            ell(cx + x, yb - y, 3.6, 3.8, b, bias=0.1)
            ell(cx + x, yb - y, 2.3, 2.6, gl)
    return sp


# ---------------------------------------------------------------------------
# things that belong to the ground: they join up with their neighbours (bits: 1 north, 2 east, 4 south, 8 west)
GROUND = {"fence": 16, "hedge": 16, "wall": 16, "reeds": 3, "lily": 3, "rail": 1}


def ground(kind, var, s, dry=False):
    FA._texture()
    sp = hd.Canvas(20, 26, 2.0, floor=25, dry=dry)
    x0, yb = 2, 24                                    # tile: 2..18 x 8..24
    cx = 10
    rng = random.Random("%s:%d" % (kind, var))
    n, e, so, we = var & 1, var & 2, var & 4, var & 8
    if kind == "fence":
        w = sp.material((214, 176, 128))
        c = _snow(sp, w, s, "fcap")
        if n:
            for x in (-0.9, 0.9):
                sp.cap(cx + x * 0.1, 8, cx + x * 0.1, 16, 1.0, 1.0, w)
        for y in (13.4, 18.4):
            if we:
                sp.box(x0 - 1, y, cx - x0 + 1, 2.4, w, 0.5)
            if e:
                sp.box(cx, y, 9, 2.4, w, 0.5)
        if so:
            sp.cap(cx, 18, cx, 25, 1.0, 1.0, w)
        sp.box(cx - 1.9, 9.4, 3.8, 14, w, 0.8)
        sp.poly([(cx - 2.2, 10), (cx + 2.2, 10), (cx, 7)], w)
        sp.dell(cx, 9.2, 2.2, 1.2, c, None)
        if we or e:
            sp.dpoly([(x0 - 1 if we else cx, 13.2), (19 if e else cx, 13.2), (19 if e else cx, 14.2), (x0 - 1 if we else cx, 14.2)], c, None)
    elif kind == "hedge":
        c = [(98, 172, 84), (70, 146, 70), (150, 140, 62), None][s]
        m = sp.material(c or (228, 238, 248), surf="foliage", name="leaf")
        if c is None:
            sp.ramps[m] = FA._snow_ramp()
        for dx, dy in ((-4, 0), (4, 0), (0, -3), (-4, -7), (4, -7), (0, -9)):
            sp.ell(cx + dx, yb - 6 + dy, 5.2, 5.0, m, tuft=0.06, teeth=9, bias=-0.1, line=dy == 0)
    elif kind == "wall":
        m = sp.material((166, 168, 186), surf="rock")
        c = _snow(sp, m, s, "wcap")
        sp.box(x0 - (1 if we else 0), 11, 16 + (1 if we else 0) + (1 if e else 0), 13, m, 0.6)
        sp.box(x0 - (1.6 if we else 0.6), 7, 17 + (1 if we else 0) + (1 if e else 0), 5, m, 0.8, bias=0.15)
        sp.dpoly([(x0 - 2, 6.6), (20, 6.6), (20, 9), (x0 - 2, 9)], c, None)
    elif kind == "reeds":
        g = sp.material([(120, 176, 84), (102, 156, 78), (186, 154, 82), (210, 206, 180)][s])
        b = sp.material((136, 88, 60))
        for i in range(6):
            x = cx + (i - 2.5) * 2.4 + rng.uniform(-0.6, 0.6)
            h = rng.uniform(9, 16)
            t = rng.uniform(-1.6, 1.6)
            sp.chain(spline([(x, yb - 1, 0.7), (x + t * 0.4, yb - h * 0.6, 0.6), (x + t, yb - h, 0.3)], 4), g)
            if i % 2 == var % 2:
                sp.cap(x + t * 0.9, yb - h + 1, x + t, yb - h - 2.4, 1.0, 0.9, b)
    elif kind == "lily":
        g = sp.material([(96, 176, 96), (80, 160, 88), (150, 158, 76), (150, 190, 180)][s])
        pk = sp.material([(250, 190, 214), (250, 170, 200), (246, 220, 180), (230, 240, 250)][s])
        for x, y, r in ((cx - 3, yb - 7, 4.6), (cx + 4, yb - 11, 3.8)):
            sp.ell(x, y, r, r * 0.62, g)
            sp.dpoly([(x, y), (x + r, y - 1.4), (x + r, y + 0.8)], None, None, tone=-1.2)
        if var != 1:
            for a in range(5):
                t = a * math.tau / 5
                sp.ell(cx - 3 + math.cos(t) * 1.7, yb - 8 + math.sin(t) * 1.1, 1.3, 1.0, pk)
            sp.ell(cx - 3, yb - 8, 0.9, 0.7, sp.material((250, 214, 110)))
    elif kind == "rail":
        w, i = sp.material((132, 92, 64), surf="bark"), sp.material((150, 154, 170), surf="metal")
        for k in range(4):
            sp.box(x0 + 1 + k * 4, 12, 2.4, 12, w, 0.4)
        for y in (13.6, 20.6):
            sp.box(x0 - 1, y, 18, 1.5, i, 0.3)
    return sp


def pack(fn, night=("lit",), S=2.0):
    """Drawings for four seasons -> (index array, table of (day colours, night colours), crop offset)."""
    code, tab = fn(0, False).render()
    dry = [fn(s, True) for s in range(1, 4)]
    table, index = [], {}
    out = np.zeros(code.shape, np.uint8)
    for c, (nm, rgb) in tab.items():
        day = (rgb,) + tuple(d.colour(c)[1] for d in dry)
        base = nm.split(".")[0]
        if base in night and "." in nm:
            t = int(nm.split(".")[1])
            r = hd.ramp(LIT, True)
            nt = (r[min(7, t + 2)] if t < 8 else r[0],) * 4
        elif base == "sky":
            nt = tuple(hd.mix(c, (24, 30, 74), 0.86) for c in day)
        else:
            nt = day
        key = (day, nt)
        if key not in index:
            index[key] = len(index) + 1
            table.append(key)
        out[code == c] = index[key]
    out[:2] = 0                                       # contour that wrapped around from the other edge
    out[-4:] = 0
    ys, xs = np.where(out.any(1))[0], np.where(out.any(0))[0]
    y0, x0 = int(ys[0]), int(xs[0])
    return out[y0:int(ys[-1]) + 1, x0:int(xs[-1]) + 1], table, (x0, y0)


def thing(kind, var=0, f=0):
    """Offset is relative to the lower left corner of the footprint, in pixels."""
    a, table, (x0, y0) = pack(lambda s, dry: draw(kind, var, s, f, dry))
    hh = SPEC[kind][1]
    return a, table, (x0 - M * 2, y0 - (hh - 4) * 2 - 4 + (9 if kind in FU.WALL else 0))


def ground_thing(kind, var=0):
    """Offset relative to the upper left corner of the tile."""
    a, table, (x0, y0) = pack(lambda s, dry: ground(kind, var, s, dry))
    return a, table, (x0 - 4, y0 - 16)


# light kind -> (height above the ground in pixels, radius)
LIGHTS = {"lamp": (12, -48, 60), "streetlamp": (0, -72, 84), "lantern": (0, -44, 56), "torch": (0, -54, 66), "campfire": (0, -14, 92),
          "crystal": (0, -20, 44), "machine": (0, -26, 60), "mute": (0, -60, 44), "pumpkin": (0, -12, 34), "hearth": (0, -26, 88), "furnace": (0, -28, 78),
          "floorlamp": (0, -68, 72), "sconce": (0, -50, 58), "incubator": (0, -36, 46), "metronome": (0, -130, 120), "lyrestone": (0, -84, 92), "healharp": (0, -66, 70),
          "aquarium": (0, -34, 62), "crystalgate": (0, -50, 70)}
