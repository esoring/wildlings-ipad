"""Furniture, instruments and room fittings, drawn like the outdoor objects (build time only)."""
import math
import random

import hd
from hd import spline

# kind: (width in tiles, height in units, frames, variants)
SPEC = {
    "bed": (1, 52, 1, 5), "bigbed": (2, 58, 1, 3), "bunk": (1, 76, 1, 2), "table": (2, 30, 1, 5), "longtable": (3, 34, 1, 3), "desk": (2, 34, 1, 4),
    "chair": (1, 30, 1, 2), "stool": (1, 20, 1, 1), "books": (2, 52, 1, 4), "wardrobe": (2, 54, 1, 2), "dresser": (1, 36, 1, 3),
    "stove": (2, 44, 1, 2), "hearth": (2, 54, 4, 1), "sofa": (2, 30, 1, 4), "armchair": (1, 30, 1, 3), "fern": (1, 44, 1, 4), "floorlamp": (1, 44, 1, 2),
    "counter": (3, 28, 1, 2), "counter1": (1, 28, 1, 2), "goods": (2, 48, 1, 3), "healharp": (2, 62, 4, 1), "nestbox": (2, 56, 1, 1), "harp": (1, 48, 1, 1),
    "drums": (2, 36, 1, 1), "cello": (1, 42, 1, 1), "gramophone": (1, 42, 1, 1), "stand": (1, 34, 1, 1), "organ": (4, 92, 1, 1),
    "easel": (1, 44, 1, 4), "loom": (2, 46, 1, 1), "wheel": (1, 34, 1, 1), "anvil": (1, 26, 1, 1), "furnace": (2, 56, 4, 1), "press": (2, 50, 1, 1),
    "globe": (1, 36, 1, 1), "maptable": (3, 32, 1, 1), "telescope": (3, 78, 1, 1), "labtable": (2, 40, 2, 2), "incubator": (1, 40, 2, 1),
    "aquarium": (2, 42, 4, 1), "showcase": (1, 40, 1, 5), "skeleton": (4, 62, 1, 1), "armor": (1, 46, 1, 1), "throne": (2, 66, 1, 1),
    "marble": (1, 68, 1, 1), "stairs": (2, 48, 1, 2), "screen": (2, 40, 1, 1), "curtain": (3, 74, 1, 2), "seats": (3, 28, 1, 1), "trophy": (1, 32, 1, 5),
    "plush": (1, 26, 1, 5), "musicbox": (1, 26, 1, 1), "snowglobe": (1, 28, 1, 1), "coatrack": (1, 44, 1, 1), "cage": (1, 40, 1, 1),
    "beehouse": (2, 40, 1, 1), "bucket": (1, 24, 1, 2), "sacks": (1, 28, 1, 2), "hay": (2, 26, 1, 1), "gearbox": (2, 58, 4, 1), "arcade": (1, 46, 2, 1),
    # hung on the wall: the footprint is the wall tile below which nothing stands
    "window": (1, 40, 1, 2), "bigwindow": (2, 46, 1, 1), "painting": (1, 40, 1, 7), "wallclock": (1, 40, 1, 1), "wallmap": (2, 42, 1, 2), "mirror": (1, 40, 1, 1),
    "wallshelf": (2, 34, 1, 3), "board": (2, 40, 1, 2), "drape": (1, 46, 1, 4), "sconce": (1, 38, 4, 1), "stainedglass": (2, 56, 1, 1), "antlers": (1, 38, 1, 1),
    # large set pieces
    "cabin": (8, 78, 1, 1), "mast": (1, 176, 1, 1), "helm": (1, 34, 1, 1), "railing": (2, 22, 1, 1), "metronome": (5, 138, 4, 1), "vaultdoor": (3, 70, 1, 2),
    "lyrestone": (3, 74, 2, 1), "crystalgate": (3, 46, 1, 2), "crystalgate2": (1, 62, 1, 1), "lever": (1, 28, 1, 2), "waterwheel": (3, 60, 4, 1), "minecart": (2, 34, 1, 2),
}
M = 10
WALL = ("window", "bigwindow", "painting", "wallclock", "wallmap", "mirror", "wallshelf", "board", "drape", "sconce", "stainedglass", "antlers")
DEPTH = {"bed": 2, "bigbed": 2, "bunk": 2, "longtable": 2, "maptable": 2, "organ": 2, "telescope": 2, "skeleton": 2, "metronome": 2, "lyrestone": 2, "cabin": 3}
FABRICS = [(206, 84, 80), (84, 128, 206), (108, 170, 104), (226, 172, 84), (150, 108, 190)]


def draw(kind, var, s, f=0, dry=False):
    tw, hh, nf, nv = SPEC[kind]
    W = tw * 16 + 2 * M
    sp = hd.Canvas(W, hh, 2.0, floor=hh - 1, dry=dry)
    rng = random.Random("%s:%d" % (kind, var))
    yb, L, cx, S = hh - 4, M, W / 2, 2.0
    R = L + tw * 16
    mat, ell, cap, box, poly, chain = sp.material, sp.ell, sp.cap, sp.box, sp.poly, sp.chain
    WOOD, DARK, PALE, IRON, GOLD = (176, 122, 78), (128, 84, 58), (214, 168, 114), (96, 96, 114), (240, 200, 96)

    def lines(p, x0, x1, ys, t=-0.6):
        for y in ys:
            sp.dline([(x0, y), (x1, y)], 0.35, None, {p}, t)

    def table(x, w, h, d, m, leg=None, cloth=None):
        """Table seen from the front: legs, apron, top with depth d. Returns the y of the top's middle."""
        lg = leg if leg is not None else m
        for a in (x + 2.2, x + w - 2.2):
            cap(a, yb - h + 2, a, yb - 0.4, 1.3, 1.1, lg)
        box(x + 1, yb - h, w - 2, 4.4, m, 0.6)
        box(x, yb - h - d, w, d + 1.4, cloth if cloth is not None else m, 1.2, bias=0.22)
        if cloth is not None:
            n = max(3, int(w // 5))
            for k in range(n):
                a = x + (k + 0.5) * w / n
                ell(a, yb - h + 1.8, w / n / 2, 2.8, cloth, line=False, bias=-0.05)
        return yb - h - d / 2

    if kind in ("bed", "bigbed"):
        w = 13.6 if kind == "bed" else 29
        c = mat(FABRICS[var % 5], surf="cloth")
        c2 = mat(hd.mix(FABRICS[var % 5], (255, 250, 240), 0.62), surf="cloth")
        wd, wh = mat(WOOD), mat((250, 248, 244), surf="cloth")
        x = cx - w / 2
        box(x - 0.6, yb - 40, w + 1.2, 12, wd, 2.6)
        box(x, yb - 30, w, 29, wd, 1.4)
        box(x + 0.8, yb - 31, w - 1.6, 13, wh, 1.6, bias=0.1)
        n = 1 if kind == "bed" else 2
        for k in range(n):
            ell(x + w * (k + 0.5) / n, yb - 27.4, w / n * 0.38, 3.0, wh, bias=0.16)
        p = box(x + 0.2, yb - 22, w - 0.4, 18, c, 1.8)
        box(x + 0.2, yb - 23.4, w - 0.4, 4.4, c2, 1.6, bias=0.1)
        for k in range(1, 3 * n + 1):
            sp.dline([(x + k * w / (3 * n + 1), yb - 18), (x + k * w / (3 * n + 1), yb - 4)], 0.4, c2, {p}, None)
        lines(p, x + 0.6, x + w - 0.6, (yb - 14, yb - 9), -0.5)
        box(x - 0.6, yb - 4.6, w + 1.2, 4.6, wd, 1.2)
    elif kind == "bunk":
        wd, wh = mat(WOOD), mat((250, 248, 244), surf="cloth")
        for lv, z in ((0, 0), (1, 30)):
            c = mat(FABRICS[(var + lv * 2) % 5], surf="cloth")
            box(cx - 7.4, yb - 32 - z, 14.8, 31 if lv == 0 else 26, wd, 1.2)
            box(cx - 6.4, yb - 31 - z, 12.8, 10, wh, 1.4, bias=0.1)
            ell(cx, yb - 27.6 - z, 4.6, 2.6, wh, bias=0.16)
            box(cx - 6.6, yb - 22 - z, 13.2, 16, c, 1.6)
        for x in (cx - 7.6, cx + 7.6):
            cap(x, yb - 66, x, yb, 0.9, 0.9, wd)
        for k in range(5):
            cap(cx + 3, yb - 8 - k * 5, cx + 7, yb - 8 - k * 5, 0.6, 0.6, wd)
    elif kind in ("table", "longtable", "maptable"):
        wd = mat(WOOD if var != 3 else DARK)
        cl = mat([(250, 246, 236), (214, 92, 84), (106, 160, 208), (232, 190, 110), (124, 178, 116)][var % 5], surf="cloth") if kind != "maptable" and var < 3 else None
        y = table(L + 0.5, tw * 16 - 1, 10, 9 if kind == "table" else 13, wd, cloth=cl)
        ch, tea = mat((250, 250, 252), surf="gloss"), mat((186, 112, 70))
        if kind == "maptable":
            pa, sea, land = mat((240, 226, 186)), mat((110, 168, 206)), mat((122, 176, 96))
            p = box(L + 6, y - 5.4, 36, 9.6, pa, 0.6, bias=0.2)
            sp.dell(cx, y - 0.6, 14, 3.6, land, {p}, rag=0.16)
            sp.dell(cx + 5, y - 1, 3, 1.1, sea, {p})
            sp.dline([(cx - 12, y - 1), (cx - 4, y + 1.2), (cx + 4, y - 2), (cx + 12, y + 0.4)], 0.45, mat((206, 80, 70)), {p})
            cap(L + 3, y + 3, L + 3, y - 4, 1.2, 1.2, mat((56, 60, 90), surf="gloss"))
            cap(L + 3, y - 4, L + 6.4, y - 13, 0.5, 0.3, mat((250, 250, 250), surf="feather"))
            cap(R - 5, y + 2, R - 2, y - 3, 1.0, 1.0, pa)
        elif var in (0, 1):
            ell(cx - 7, y, 3.0, 1.7, ch)
            ell(cx - 7, y - 0.8, 1.9, 1.0, tea)
            ell(cx + 7, y, 3.0, 1.7, ch)
            ell(cx + 7, y - 0.8, 1.9, 1.0, tea)
            v = mat((104, 156, 206), surf="gloss")
            chain([(cx, y, 1.8), (cx, y - 3.4, 2.4), (cx, y - 6, 1.4)], v)
            for dx, dy, col in ((-2, -10, (250, 150, 170)), (1.8, -11, (252, 214, 96)), (0, -13, (240, 110, 110))):
                cap(cx, y - 6, cx + dx, y + dy, 0.35, 0.35, mat((100, 160, 84)))
                ell(cx + dx, y + dy, 1.7, 1.7, mat(col))
        elif var == 2:
            br, ck = mat((224, 168, 96)), mat((250, 226, 214))
            ell(cx - 6, y - 1, 5, 2.4, br)
            box(cx + 2, y - 5, 8.4, 5, ck, 1.2)
            ell(cx + 6.2, y - 5.4, 4.2, 1.5, mat((246, 160, 176)))
            ell(cx + 6.2, y - 7.4, 1.1, 1.1, mat((222, 60, 70), surf="gloss"))
        elif var == 3:
            for k in range(4):
                box(L + 5 + k * 0.6, y - 2.2 - k * 2.0, 9, 2.2, mat(FABRICS[k]), 0.5)
            pa = mat((250, 246, 232))
            box(cx + 2, y - 2.6, 9, 5, pa, 0.4, bias=0.2)
        elif var == 4:
            fr = [mat(c, surf="gloss") for c in ((222, 70, 64), (244, 190, 70), (130, 180, 84))]
            ell(cx, y - 0.4, 6.4, 2.6, mat(PALE))
            for k, (dx, dy) in enumerate(((-3, -2.4), (0, -2.8), (3, -2.4), (-1.4, -4.8), (1.6, -4.8))):
                ell(cx + dx, y + dy, 1.9, 1.9, fr[k % 3])
    elif kind in ("desk", "labtable"):
        wd = mat(WOOD if kind == "desk" else (226, 232, 240), surf="smooth" if kind == "desk" else "gloss")
        box(L + 0.5, yb - 14, 31, 14, wd, 1)
        for k in (0, 1):
            p = box(L + 2 + k * 15, yb - 12, 13, 10.4, wd, 0.8, bias=0.08)
            lines(p, L + 3 + k * 15, L + 14 + k * 15, (yb - 7,))
            ell(L + 8.5 + k * 15, yb - 9.6, 0.8, 0.8, mat(GOLD, surf="metal"))
            ell(L + 8.5 + k * 15, yb - 4.6, 0.8, 0.8, mat(GOLD, surf="metal"))
        box(L - 0.5, yb - 21, 33, 8, wd, 1, bias=0.24)
        y = yb - 17
        if kind == "desk":
            pa = mat((250, 246, 232))
            if var in (0, 1):
                q = box(L + 9, y - 2.4, 11, 5, pa, 0.4, bias=0.2)
                lines(q, L + 10.4, L + 18.6, (y - 0.8, y + 0.8), -1.2)
                cap(L + 24, y - 1, L + 27, y - 9, 0.5, 0.3, mat((252, 252, 255), surf="feather"))
                ell(L + 24, y, 1.7, 1.4, mat((50, 54, 84), surf="gloss"))
            if var in (0, 2):
                for k in range(3):
                    box(L + 2, y - 2 - k * 2.2, 6.4, 2.4, mat(FABRICS[k + var]), 0.4)
            if var == 1:
                g = mat((255, 226, 150), True, name="lit")
                cap(L + 5, y + 1, L + 5, y - 7, 0.6, 0.5, mat(GOLD, surf="metal"))
                poly([(L + 1.6, y - 6), (L + 8.4, y - 6), (L + 6.6, y - 11), (L + 3.4, y - 11)], mat((96, 168, 140)))
                ell(L + 5, y - 5.6, 2.6, 0.9, g)
            if var == 2:
                for k in range(3):
                    q = box(L + 11 + k * 6.4, y - 1.6 - k, 6, 4.2, pa, 0.3, bias=0.2, rot=0.12 * (k - 1))
                    sp.dell(L + 14 + k * 6.4, y + 0.4 - k, 0.7, 0.5, mat((60, 56, 90)), {q})
            if var == 3:
                w2, i = mat((206, 160, 104)), mat(IRON, surf="metal")
                chain([(L + 8, y - 1, 2.4), (L + 11.4, y - 1.6, 1.6), (L + 14.4, y - 2.2, 2.0)], mat((200, 116, 62), surf="gloss"))
                cap(L + 14, y - 2.2, L + 22, y - 5, 0.6, 0.5, mat(DARK))
                box(L + 24, y - 3, 6, 4, w2, 0.6)
                cap(L + 20, y + 1.4, L + 23, y - 2, 0.5, 0.4, i)
        else:
            gl = [mat(c, surf="gloss") for c in ((132, 214, 230), (246, 156, 190), (170, 220, 120))]
            i = mat(IRON, surf="metal")
            if var == 0:
                for k in range(3):
                    x = L + 5 + k * 5.4
                    poly([(x - 2.4, y + 1), (x + 2.4, y + 1), (x + 0.8, y - 4), (x - 0.8, y - 4)], gl[k], round_=0.7)
                    cap(x, y - 4, x, y - 6.4 - f * (k == 1), 0.8, 0.9, mat((236, 246, 250), surf="gloss"))
                box(L + 21, y - 1, 8, 2, i, 0.5)
                cap(L + 27, y - 1, L + 27, y - 10, 0.9, 0.8, i)
                cap(L + 24, y - 5, L + 28, y - 12, 1.3, 1.1, mat((240, 244, 250), surf="gloss"))
            else:
                box(L + 3, y - 14, 17, 13, mat((74, 84, 112)), 1.4)
                g = mat((110, 226, 214), True, name="lit")
                q = box(L + 4.6, y - 12.4, 13.8, 9.6, g, 0.8)
                pts = [(L + 5.4 + k * 1.5, y - 7.6 + math.sin(k * 1.3 + f * 2) * 3) for k in range(9)]
                sp.dline(pts, 0.5, mat((240, 255, 250)), {q})
                box(L + 22, y - 2, 8, 3.4, mat((250, 246, 232)), 0.4, bias=0.2)
    elif kind in ("chair", "stool"):
        wd, c = mat(WOOD), mat((206, 100, 88), surf="cloth")
        if kind == "chair" and var == 0:
            box(cx - 5, yb - 21, 10, 13, wd, 2.0)
            box(cx - 3.4, yb - 19, 6.8, 7, wd, 1.4, bias=0.12)
        for x in (cx - 4.4, cx + 4.4):
            cap(x, yb - 7, x, yb, 0.9, 0.8, wd)
        box(cx - 5.6, yb - 11, 11.2, 5, wd, 1.6, bias=0.1)
        ell(cx, yb - 9.8, 4.6, 2.2, c, bias=0.1)
        if kind == "chair" and var == 1:
            box(cx - 5.2, yb - 17, 10.4, 14, wd, 2.0)
            box(cx - 3.4, yb - 15, 6.8, 7.4, wd, 1.4, bias=0.12)
    elif kind in ("books", "goods", "nestbox"):
        wd = mat({"books": WOOD, "goods": PALE, "nestbox": (206, 156, 104)}[kind])
        dk = mat((92, 62, 52))
        top = hh - 6
        box(L + 0.6, yb - top, 30.8, top, wd, 1.2)
        rows = 4 if kind == "books" else 3
        hgt = (top - 5) / rows
        for r in range(rows):
            y1 = yb - 2.4 - r * hgt
            box(L + 2.4, y1 - hgt + 1.8, 27.2, hgt - 1.8, dk, 0.4, line=False)
            if kind == "books" and var in (0, 1) or (kind == "books" and r % 2 == 0 and var == 3):
                x = L + 3
                while x < L + 27.4:
                    w = rng.uniform(1.7, 3.0)
                    h = rng.uniform(0.62, 0.92) * (hgt - 2)
                    if rng.random() < 0.1:
                        x += w
                        continue
                    q = box(x, y1 - h, w, h, mat(rng.choice([(196, 82, 78), (82, 116, 184), (104, 156, 100), (222, 180, 92), (140, 100, 170), (226, 218, 200), (90, 150, 160)])), 0.3)
                    sp.dline([(x + 0.4, y1 - h * 0.76), (x + w - 0.4, y1 - h * 0.76)], 0.3, mat(GOLD), {q})
                    x += w + 0.1
            elif kind == "books" and var == 2:
                for k in range(4):
                    x = L + 6 + k * 6.6
                    c = mat(rng.choice([(150, 200, 120), (226, 150, 96), (206, 100, 120), (240, 210, 130), (130, 180, 210)]), surf="gloss")
                    box(x - 2.3, y1 - 5.4, 4.6, 5.4, c, 1.4)
                    box(x - 1.7, y1 - 6.8, 3.4, 1.8, mat((236, 226, 206)), 0.5)
            elif kind == "books":
                for k in range(3):
                    x = L + 7 + k * 9
                    g = mat(GOLD if (k + r) % 2 else (214, 220, 232), surf="metal")
                    poly([(x - 2.4, y1 - 7), (x + 2.4, y1 - 7), (x + 0.9, y1 - 2.6), (x - 0.9, y1 - 2.6)], g, round_=0.7)
                    box(x - 1.8, y1 - 2.2, 3.6, 2.2, mat(DARK), 0.4)
            elif kind == "goods":
                for k in range(5):
                    x = L + 5.4 + k * 5.4
                    c = [[(232, 90, 86), (250, 214, 110), (104, 170, 226)], [(150, 206, 120), (246, 170, 190), (250, 240, 220)], [(120, 196, 206), (226, 150, 90), (180, 140, 214)]][var][(k + r) % 3]
                    if r == 1:
                        ell(x, y1 - 2.6, 2.4, 2.5, mat(c, surf="gloss"))
                    elif r == 0:
                        box(x - 2.4, y1 - 5.6, 4.8, 5.6, mat(c), 0.7)
                    else:
                        chain([(x, y1 - 1.8, 1.8), (x, y1 - 4.4, 1.6), (x, y1 - 7, 0.8)], mat(c, surf="gloss"))
            else:
                for k in range(4):
                    x = L + 6 + k * 6.6
                    c = [(236, 110, 104), (110, 160, 230), (246, 206, 104), (126, 200, 140), (190, 140, 224)][(k + r * 2) % 5]
                    ell(x, y1 - 1.4, 3.0, 1.5, mat((222, 180, 116), surf="fur"))
                    ell(x, y1 - 4.4, 2.6, 2.7, mat(c, surf="gloss"))
                    sp.iell((x - 0.9) * S, (y1 - 5.4) * S, 1.4, 1.2, sp.ink("gl", (255, 255, 255)))
        box(L - 0.6, yb - top - 1.8, 33.2, 3.2, wd, 1, bias=0.16)
        if kind == "nestbox":
            g = mat((160, 236, 226), True, name="lit")
            ell(cx, yb - top - 4.4, 3.6, 3.4, g)
            ell(cx, yb - top - 1.6, 5, 1.6, mat(GOLD, surf="metal"))
    elif kind in ("wardrobe", "dresser"):
        wd = mat([(176, 122, 78), (236, 230, 220), (150, 100, 80)][var])
        g = mat(GOLD, surf="metal")
        if kind == "wardrobe":
            box(L + 1, yb - 46, 30, 46, wd, 1.4)
            box(L - 0.4, yb - 48.6, 32.8, 4.4, wd, 1.4, bias=0.14)
            for k in (0, 1):
                box(L + 2.6 + k * 13.6, yb - 42, 13.2, 32, wd, 1, bias=0.06)
                box(L + 4.6 + k * 13.6, yb - 39.6, 9.2, 12, wd, 1, bias=-0.1)
                box(L + 4.6 + k * 13.6, yb - 25, 9.2, 12.6, wd, 1, bias=-0.1)
                ell(cx - 1.4 + k * 2.8, yb - 26, 0.8, 1.5, g)
            box(L + 2.6, yb - 8.4, 26.8, 6.4, wd, 1, bias=0.05)
            ell(cx, yb - 5.2, 1, 1, g)
        else:
            box(cx - 7.4, yb - 20, 14.8, 20, wd, 1)
            box(cx - 8, yb - 24, 16, 5.4, wd, 1, bias=0.2)
            for k in range(3):
                box(cx - 6.2, yb - 17.4 + k * 5.8, 12.4, 5, wd, 0.7, bias=0.05)
                ell(cx, yb - 15 + k * 5.8, 0.8, 0.8, g)
            if var == 0:
                chain([(cx, yb - 23, 1.6), (cx, yb - 25.4, 2.1), (cx, yb - 28, 1.0)], mat((120, 170, 214), surf="gloss"))
            elif var == 1:
                box(cx - 3.4, yb - 30, 6.8, 8, wd, 0.6)
                sp.dell(cx, yb - 26, 2, 2.6, mat((250, 190, 150)), {sp.part})
            else:
                g2 = mat((255, 226, 150), True, name="lit")
                cap(cx, yb - 22, cx, yb - 26, 1.2, 0.8, wd)
                poly([(cx - 4, yb - 26), (cx + 4, yb - 26), (cx + 2.4, yb - 31), (cx - 2.4, yb - 31)], g2)
    elif kind == "stove":
        st = mat((232, 236, 242), surf="gloss") if var == 0 else mat((96, 100, 118), surf="metal")
        i = mat(IRON, surf="metal")
        box(L + 0.5, yb - 16, 31, 16, st, 1.2)
        box(L - 0.4, yb - 22, 32.8, 7.4, st, 1.2, bias=0.22)
        if var == 0:
            box(L + 2, yb - 13.6, 12.6, 11.6, mat((74, 76, 96)), 1)
            g = mat((255, 176, 84), True, name="fire")
            box(L + 3.6, yb - 11, 9.4, 6.4, g, 0.8)
            for x in (L + 6, L + 13):
                ell(x, yb - 19, 2.8, 1.3, i)
            box(L + 17, yb - 13.6, 13, 11.6, mat(PALE), 0.8)
            ell(L + 28, yb - 8, 0.7, 1.4, mat(GOLD))
            ell(L + 23.6, yb - 18.8, 6, 2.2, mat((150, 160, 180), surf="metal"))
            ell(L + 23.6, yb - 18.5, 4.6, 1.5, mat((120, 190, 226), surf="gloss"))
            chain(spline([(L + 23.6, yb - 21, 0.7), (L + 23.6, yb - 27, 0.7), (L + 27, yb - 27, 0.7), (L + 27, yb - 24.6, 0.7)], 4), i)
            r = mat((206, 86, 78), surf="gloss")
            box(L + 2.4, yb - 27, 7.4, 7.4, r, 1.6)
            ell(L + 6.1, yb - 27, 4, 1.4, r)
            ell(L + 6.1, yb - 28.6, 0.9, 0.9, i)
        else:
            g = mat((255, 160, 70), True, name="fire")
            box(L + 4, yb - 13, 10, 9, g, 1.4)
            for k in range(3):
                cap(L + 6 + k * 3, yb - 13, L + 6 + k * 3, yb - 4, 0.45, 0.45, i, line=False)
            for x in (L + 8, L + 22):
                ell(x, yb - 19, 5, 2, mat((60, 60, 78), surf="metal"))
            cap(L + 28, yb - 20, L + 28, yb - 40, 2.2, 2.2, i)
            p = mat((150, 156, 176), surf="metal")
            box(L + 17, yb - 28, 11, 8.6, p, 1.6)
            ell(L + 22.5, yb - 28, 6, 1.8, p)
    elif kind in ("hearth", "furnace"):
        st = mat((176, 120, 98) if kind == "hearth" else (120, 112, 128), surf="rock")
        dk = mat((46, 34, 40))
        t = hh - 6
        box(L - 1, yb - t, 34, t, st, 1.2)
        box(L - 2, yb - t * 0.62, 36, 4.4, mat(WOOD if kind == "hearth" else IRON), 1, bias=0.14)
        box(L + 6, yb - 23, 20, 22, dk, 3)
        w = mat((120, 80, 56), surf="bark")
        cap(L + 9, yb - 3, L + 22, yb - 5, 1.6, 1.5, w)
        cap(L + 23, yb - 3, L + 10, yb - 5.4, 1.5, 1.4, w)
        sw = (0, 1.1, 0.3, -1.1)[f]
        for col, r, h in (((255, 122, 48), 6.6, 15), ((255, 190, 72), 4.4, 10.6), ((255, 240, 170), 2.3, 6)):
            m = mat(col, True, name="fire")
            pts = [(cx - r, yb - 5), (cx - r * 0.9, yb - 5 - h * 0.5), (cx - r * 0.3 + sw * 0.4, yb - 5 - h * 0.62), (cx + sw, yb - 5 - h * (1 + 0.08 * (f % 2))), (cx + r * 0.6, yb - 5 - h * 0.5), (cx + r, yb - 5), (cx, yb - 3)]
            poly([q[:2] for q in spline(pts, 4, True)], m, line=False)
        if kind == "hearth":
            ell(L + 6, yb - t * 0.62 - 2.6, 1.8, 2.8, mat((110, 160, 200), surf="gloss"))
            g = mat((255, 226, 150), True, name="lit")
            cap(L + 26, yb - t * 0.62, L + 26, yb - t * 0.62 - 5, 1.0, 1.0, mat((250, 246, 230)))
            ell(L + 26, yb - t * 0.62 - 7, 0.9, 1.7, g)
        else:
            cap(L + 28, yb - t + 2, L + 28, yb - t - 4, 3, 2.6, mat(IRON, surf="metal"))
    elif kind in ("sofa", "armchair"):
        c = mat([(196, 92, 88), (92, 130, 190), (118, 164, 116), (222, 176, 110)][var % 4], surf="cloth")
        wd = mat(DARK)
        w = 31 if kind == "sofa" else 15.4
        x = cx - w / 2
        for a in (x + 2, x + w - 2):
            cap(a, yb - 3, a, yb, 1, 0.9, wd)
        box(x + 1, yb - 23, w - 2, 17, c, 3.4)
        n = 2 if kind == "sofa" else 1
        for k in range(n):
            box(x + 3 + k * (w - 6) / n, yb - 20.6, (w - 6) / n - 0.4, 11, c, 2.4, bias=0.1)
            box(x + 3 + k * (w - 6) / n, yb - 11, (w - 6) / n - 0.4, 6, c, 2, bias=0.18)
        box(x + 2, yb - 6, w - 4, 4, c, 1.2, bias=-0.1)
        for a in (x, x + w - 4.4):
            box(a, yb - 15, 4.4, 13, c, 2.2, bias=0.05)
    elif kind == "fern":
        t = mat([(196, 116, 80), (104, 140, 180), (236, 230, 220), (150, 110, 80)][var])
        g = mat([(92, 164, 84), (72, 146, 98), (126, 178, 84), (92, 156, 76)][var], surf="leaf")
        poly([(cx - 5.4, yb - 9), (cx + 5.4, yb - 9), (cx + 4, yb), (cx - 4, yb)], t)
        box(cx - 6.2, yb - 11, 12.4, 3, t, 1)
        if var in (0, 2):
            for a in (-1.25, -0.8, -0.35, 0.1, 0.5, 0.95, 1.35):
                ln = 17 - abs(a) * 3
                x1, y1 = cx + math.sin(a) * ln * 0.72, yb - 11 - math.cos(a) * ln
                chain(spline([(cx, yb - 11, 1.5), (cx + math.sin(a) * ln * 0.45, yb - 11 - math.cos(a) * ln * 0.8, 1.9), (x1, y1 + 3 * abs(a), 0.5)], 5), g)
        elif var == 1:
            for dx, dy, r in ((-3.6, -15, 4.2), (3.6, -15.6, 4.2), (0, -20, 5), (-2, -26, 3.8), (2.6, -25, 3.6)):
                ell(cx + dx, yb + dy, r, r * 0.92, g, tuft=0.12, teeth=8)
        else:
            cap(cx, yb - 10, cx, yb - 24, 1.1, 0.9, mat((140, 104, 74)))
            for dx, dy, r in ((-4, -25, 4.6), (4, -25.4, 4.6), (0, -30, 5.4), (0, -25, 4.8)):
                ell(cx + dx, yb + dy, r, r, g, tuft=0.1, teeth=9)
            for dx, dy in ((-4, -27), (3, -24), (1, -31)):
                ell(cx + dx, yb + dy, 1.3, 1.3, mat((250, 170, 70), surf="gloss"))
    elif kind == "floorlamp":
        g = mat((255, 232, 170) if var == 0 else (250, 190, 170), True, name="lit")
        i = mat(IRON if var else DARK, surf="metal")
        ell(cx, yb - 1, 4, 1.8, i)
        cap(cx, yb - 1, cx, yb - 28, 0.8, 0.7, i)
        poly([(cx - 6.4, yb - 26), (cx + 6.4, yb - 26), (cx + 3.6, yb - 37), (cx - 3.6, yb - 37)], g, round_=0.4)
    elif kind in ("counter", "counter1"):
        wd = mat((196, 142, 92) if var == 0 else (232, 238, 244))
        tp = mat((244, 232, 210) if var == 0 else (120, 190, 184))
        w = tw * 16 + (0 if kind == "counter1" else 0)
        box(L, yb - 16, w, 16, wd, 0.6)
        for k in range(tw):
            q = box(L + 1.4 + k * 16, yb - 13, 13.2, 11, wd, 0.8, bias=0.07)
        box(L - 0.6, yb - 22.4, w + 1.2, 7.4, tp, 1, bias=0.2)
    elif kind == "healharp":
        wd, g = mat((206, 160, 104)), mat(GOLD, surf="metal")
        glow = [mat((190, 244, 236), True, name="lit"), mat((255, 250, 214), True, name="lit")]
        ell(cx, yb - 3, 15, 4.6, mat((236, 240, 246), surf="gloss"))
        ell(cx, yb - 5, 12, 3.4, mat((150, 214, 206)))
        chain(spline([(cx - 9, yb - 6, 1.6), (cx - 11, yb - 30, 1.5), (cx - 5, yb - 47, 1.9), (cx + 1, yb - 42, 1.7), (cx + 8, yb - 46, 1.5), (cx + 13, yb - 40, 1.2)], 7), g)
        chain(spline([(cx - 9, yb - 6, 2.4), (cx + 2, yb - 12, 2.0), (cx + 13, yb - 40, 1.4)], 8), wd)
        for k in range(8):
            x = cx - 8.6 + k * 2.5
            y0 = yb - 44 + (0, 2, 3.4, 3.6, 2.2, 0.8, 0.6, 2.8)[k]
            y1 = yb - 8.4 - k * 1.5 - k * k * 0.34
            cap(x, y0, x + 0.4, y1, 0.42, 0.42, glow[(k + f) % 2], line=False)
        for k in range(3):
            a = (f / 4 + k / 3) * math.tau
            ell(cx + math.cos(a) * 13, yb - 25 + math.sin(a) * 14, 1.3, 1.3, glow[0], line=False)
    elif kind == "harp":
        g = mat(GOLD, surf="metal")
        chain(spline([(cx - 4, yb - 2, 1.2), (cx - 5.6, yb - 24, 1.1), (cx - 1, yb - 36, 1.4), (cx + 3, yb - 31, 1.2), (cx + 7, yb - 34, 1.0)], 6), g)
        chain(spline([(cx - 4, yb - 2, 1.7), (cx + 3, yb - 8, 1.5), (cx + 7, yb - 33, 1.0)], 7), mat((200, 130, 80)))
        for k in range(5):
            cap(cx - 3.4 + k * 2, yb - 33 + (0, 1.4, 3.2, 2.6, 1.6)[k], cx - 3 + k * 1.7, yb - 5 - k * 2.4, 0.35, 0.35, mat((250, 250, 240)), line=False)
        ell(cx - 3, yb - 1.4, 4, 1.4, g)
    elif kind == "drums":
        r, h, g = mat((206, 80, 78), surf="gloss"), mat((248, 246, 238)), mat(GOLD, surf="metal")
        i = mat(IRON, surf="metal")
        ell(cx, yb - 8, 8, 7.6, r)
        ell(cx, yb - 8, 6.4, 6.2, h)
        for x, y, w in ((cx - 9.6, yb - 13, 5.6), (cx + 9.6, yb - 13, 5.6), (cx - 4.4, yb - 18.4, 4.4), (cx + 4.4, yb - 18.4, 4.4)):
            box(x - w, y - 1, w * 2, 6.4, r, 1.4)
            ell(x, y - 1.2, w, 2, h)
        for d in (-1, 1):
            cap(cx + d * 14, yb, cx + d * 14, yb - 25, 0.5, 0.5, i)
            ell(cx + d * 14, yb - 25.6, 5, 1.2, g, rot=-0.12 * d)
    elif kind == "cello":
        w, d = mat((196, 108, 58), surf="gloss"), mat((74, 50, 44))
        ell(cx, yb - 8, 6.4, 6.6, w)
        ell(cx, yb - 17, 4.8, 5, w, join=True)
        box(cx - 3.4, yb - 14.4, 6.8, 3, w, 1, join=True, line=False)
        cap(cx, yb - 18, cx, yb - 34, 0.9, 0.8, d)
        ell(cx, yb - 35.4, 1.5, 1.7, d)
        for x in (-0.5, 0.5):
            cap(cx + x, yb - 34, cx + x, yb - 7, 0.2, 0.2, mat((250, 244, 220)), line=False)
        cap(cx + 5, yb - 2, cx + 7.6, yb - 30, 0.45, 0.35, d)
    elif kind == "gramophone":
        w, g = mat(WOOD), mat(GOLD, surf="metal")
        box(cx - 6, yb - 12, 12, 12, w, 1)
        box(cx - 7, yb - 15, 14, 3.8, w, 1, bias=0.16)
        ell(cx, yb - 15.4, 4.8, 1.6, mat((46, 44, 60), surf="gloss"))
        chain(spline([(cx + 4, yb - 16, 0.8), (cx + 5, yb - 21, 1.0), (cx, yb - 24, 1.8)], 5), g)
        ell(cx - 2.4, yb - 28, 7.4, 7.8, g, tuft=0.05, teeth=9)
        ell(cx - 2.8, yb - 28.4, 3.8, 4.2, mat((166, 116, 60)))
    elif kind == "stand":
        i = mat(IRON, surf="metal")
        for d in (-1, 0, 1):
            cap(cx, yb - 7, cx + d * 5, yb, 0.5, 0.5, i)
        cap(cx, yb - 4, cx, yb - 20, 0.6, 0.6, i)
        q = box(cx - 7, yb - 28, 14, 9.6, mat((252, 248, 234)), 0.6, bias=0.1)
        lines(q, cx - 6, cx + 6, (yb - 26, yb - 24.8, yb - 23.6, yb - 22.4), -0.8)
        k = sp.ink("ink", (60, 56, 90))
        for x, y in ((-4, -24), (-1.4, -25.4), (1.4, -23.4), (4, -25)):
            sp.iell((cx + x) * S, (yb + y) * S, 1.6, 1.3, k)
    elif kind == "organ":
        w, g, d = mat((146, 92, 62)), mat((236, 214, 150), surf="metal"), mat((80, 52, 48))
        box(L, yb - 40, 64, 40, w, 1.4)
        for k in range(17):
            h = 30 + 18 * abs(math.cos(k * math.pi / 16)) + (6 if k in (0, 16) else 0)
            x = L + 4 + k * 3.5
            cap(x, yb - 36, x, yb - 36 - h, 1.6, 1.6, g)
            box(x - 1, yb - 41, 2, 2.6, d, 0.3, line=False)
        box(L - 1, yb - 38, 66, 5, w, 1.2, bias=0.14)
        box(L + 14, yb - 30, 36, 13, d, 1)
        for k in range(2):
            q = box(L + 16, yb - 27 + k * 4.6, 32, 3.8, mat((250, 248, 240)), 0.4, bias=0.12)
            for j in range(15):
                box(L + 17.4 + j * 2.1, yb - 27 + k * 4.6, 0.9, 2.1, d, 0.1, line=False)
        box(L + 20, yb - 7, 24, 7, w, 1, bias=0.18)
        for x in (L + 5, L + 53):
            box(x, yb - 28, 6, 22, w, 0.8, bias=0.1)
    elif kind == "easel":
        w = mat(WOOD)
        for d in (-1, 1):
            cap(cx + d * 2, yb - 36, cx + d * 7, yb, 0.8, 0.8, w)
        cap(cx, yb - 38, cx, yb - 8, 0.8, 0.8, w)
        c = [((150, 206, 236), (104, 170, 96)), ((250, 190, 130), (120, 90, 150)), ((70, 80, 140), (240, 230, 170)), ((246, 240, 224), (206, 90, 80))][var]
        q = box(cx - 8.6, yb - 33, 17.2, 20, mat(c[0]), 0.6, bias=0.14)
        a = mat(c[1])
        if var == 0:
            sp.dell(cx - 3, yb - 14, 8, 5, a, {q})
            sp.dell(cx + 6, yb - 15, 6, 6, a, {q})
            sp.dell(cx + 3.6, yb - 28, 2, 2, mat((255, 240, 170)), {q})
        elif var == 1:
            sp.dpoly([(cx - 9, yb - 13), (cx - 9, yb - 20), (cx - 3, yb - 26), (cx + 2, yb - 19), (cx + 5, yb - 23), (cx + 9, yb - 17), (cx + 9, yb - 13)], a, {q})
        elif var == 2:
            sp.dell(cx + 3, yb - 27, 3.2, 3.2, a, {q})
            sp.dpoly([(cx - 9, yb - 13), (cx - 9, yb - 17), (cx, yb - 19), (cx + 9, yb - 16), (cx + 9, yb - 13)], mat((40, 46, 90)), {q})
        else:
            sp.dline(spline([(cx - 6, yb - 17), (cx - 2, yb - 27), (cx + 2, yb - 19), (cx + 6, yb - 28)], 5), 0.8, a, {q})
        box(cx - 9, yb - 13.6, 18, 2.2, w, 0.6)
    elif kind == "loom":
        w = mat(WOOD)
        for x in (L + 2, L + 30):
            cap(x, yb, x, yb - 38, 1.3, 1.2, w)
        for y in (38, 26, 8):
            cap(L + 1, yb - y, L + 31, yb - y, 1.3, 1.3, w)
        q = box(L + 5, yb - 25, 22, 16, mat((214, 96, 88), surf="cloth"), 0.4)
        for k, c in enumerate(((246, 214, 120), (104, 150, 206), (246, 240, 224))):
            sp.dpoly([(L + 5, yb - 22 + k * 4.4), (L + 27, yb - 22 + k * 4.4), (L + 27, yb - 20.4 + k * 4.4), (L + 5, yb - 20.4 + k * 4.4)], mat(c), {q})
        for k in range(10):
            cap(L + 6 + k * 2.2, yb - 37, L + 6 + k * 2.2, yb - 25, 0.25, 0.25, mat((246, 240, 224)), line=False)
    elif kind == "wheel":
        w, c = mat(WOOD), mat((196, 120, 86), surf="gloss")
        for d in (-1, 1):
            cap(cx + d * 5, yb, cx + d * 4, yb - 14, 0.9, 0.9, w)
        ell(cx, yb - 3.4, 6, 2.2, w)
        ell(cx, yb - 15, 7, 2.6, mat((170, 172, 184), surf="metal"))
        chain([(cx, yb - 16, 3.0), (cx, yb - 20, 4.2), (cx, yb - 24, 2.8), (cx, yb - 26, 3.2)], c)
        ell(cx, yb - 28, 2.6, 0.9, mat((110, 64, 52)))
    elif kind == "anvil":
        w, i = mat((142, 100, 66), surf="bark"), mat((108, 112, 134), surf="metal")
        box(cx - 5, yb - 9, 10, 9, w, 1.6)
        poly([(cx - 3.4, yb - 9), (cx + 3.4, yb - 9), (cx + 2.4, yb - 13), (cx - 2.4, yb - 13)], i)
        poly([(cx - 11, yb - 17.6), (cx + 7, yb - 18), (cx + 7, yb - 12.6), (cx - 4, yb - 12.6)], i, round_=0.4)
        cap(cx + 1, yb - 19, cx + 9, yb - 21, 0.7, 0.7, mat(WOOD))
        box(cx - 1.6, yb - 21.4, 4, 3.2, i, 0.6)
    elif kind == "press":
        w, i = mat(WOOD), mat(IRON, surf="metal")
        for x in (L + 4, L + 28):
            box(x - 2, yb - 42, 4, 42, w, 0.8)
        box(L + 1, yb - 44, 30, 6, w, 1.2, bias=0.1)
        cap(cx, yb - 40, cx, yb - 26, 1.8, 1.8, i)
        cap(cx, yb - 32, cx + 11, yb - 34, 0.8, 1.0, i)
        box(L + 7, yb - 27, 18, 4.6, i, 0.8)
        box(L + 3, yb - 17, 26, 6, w, 1, bias=0.18)
        box(L + 8, yb - 19, 16, 4, mat((252, 248, 234)), 0.4, bias=0.2)
        box(L + 5, yb - 12, 22, 5, w, 0.8)
    elif kind == "globe":
        w, g = mat(DARK), mat(GOLD, surf="metal")
        for d in (-1, 1):
            cap(cx, yb - 9, cx + d * 5, yb, 0.9, 0.9, w)
        cap(cx, yb - 6, cx, yb - 12, 1.0, 0.8, w)
        p = ell(cx, yb - 20, 7.4, 7.4, mat((104, 170, 214), surf="gloss"))
        l_ = mat((128, 180, 96))
        for x, y, a, b in ((-2, -22, 3.6, 2.4), (3.4, -18, 2.6, 3), (-3, -16, 2, 1.4), (2.6, -25, 1.6, 1)):
            sp.dell(cx + x, yb + y, a, b, l_, {p}, rag=0.2)
        chain(spline([(cx - 1, yb - 29, 0.7), (cx + 7.6, yb - 25, 0.7), (cx + 8.4, yb - 17, 0.7), (cx + 2, yb - 11.6, 0.7)], 6), g)
    elif kind == "telescope":
        w, g, b = mat(DARK), mat(GOLD, surf="metal"), mat((84, 104, 160), surf="gloss")
        for d in (-1, 0, 1):
            cap(cx, yb - 32, cx + d * 13, yb - abs(d) * 0 - (3 if d == 0 else 0), 1.5, 1.3, w)
        ell(cx, yb - 33, 3.6, 3.4, g)
        cap(cx - 15, yb - 24, cx - 4, yb - 36, 2.4, 3.0, g)
        cap(cx - 5, yb - 35, cx + 14, yb - 56, 4.6, 5.6, b)
        cap(cx + 13, yb - 55, cx + 17, yb - 59.4, 6.6, 6.8, g)
        ell(cx + 18.6, yb - 61, 5.2, 5.6, mat((170, 220, 244), surf="gloss"), rot=0.8)
    elif kind == "incubator":
        i, g = mat((206, 214, 226), surf="metal"), mat((186, 240, 224) if f == 0 else (214, 250, 236), True, name="lit")
        box(cx - 6.6, yb - 9, 13.2, 9, i, 1.4)
        ell(cx, yb - 18, 6.8, 9.6, g)
        e = ell(cx, yb - 15, 4.2, 5.4, mat((252, 236, 206)))
        for x, y in ((-1.4, -17), (1.6, -14), (-0.6, -12)):
            sp.dell(cx + x, yb + y, 1.0, 0.9, mat((236, 150, 110)), {e})
        ell(cx, yb - 28, 3, 1.6, i)
        ell(cx - 3.6, yb - 4.6, 1.1, 1.1, mat((110, 226, 140), True, name="lit"))
    elif kind == "aquarium":
        w = mat(DARK)
        box(L + 1, yb - 14, 30, 14, w, 1)
        p = box(L + 0.6, yb - 35, 30.8, 21.6, mat((108, 186, 226), surf="gloss"), 1.4)
        sp.dpoly([(L + 1, yb - 17), (L + 10, yb - 18), (L + 20, yb - 16.6), (L + 31, yb - 18), (L + 31, yb - 14), (L + 1, yb - 14)], mat((234, 210, 150)), {p})
        gm = mat((84, 170, 110))
        for x in (L + 6, L + 25):
            for k in range(3):
                sp.dcap(x + k * 1.6 - 1.6, yb - 17, x + k * 1.8 - 1.8 + math.sin(f * 1.57 + k) * 1.0, yb - 26 - k * 2, 0.7, gm, {p})
        for k, c in enumerate(((250, 150, 80), (250, 220, 110), (240, 110, 130))):
            x = L + 8 + (k * 8 + f * 1.4) % 18
            y = yb - 22 - k * 3.4
            sp.dell(x, y, 2.2, 1.3, mat(c), {p})
            sp.dpoly([(x - 1.8, y), (x - 3.8, y - 1.4), (x - 3.8, y + 1.4)], mat(c), {p})
        bb = sp.ink("bub", (232, 248, 255))
        for k in range(4):
            sp.iell((L + 16 + (k % 2) * 1.4) * S, (yb - 18 - ((k * 4.4 + f * 1.1) % 15)) * S, 1.6, 1.6, bb)
        box(L, yb - 37, 32, 3, w, 1)
    elif kind == "showcase":
        w = mat(DARK)
        box(cx - 7, yb - 13, 14, 13, w, 1)
        p = box(cx - 6.4, yb - 31, 12.8, 18.4, mat((198, 226, 238), surf="gloss"), 1.2)
        box(cx - 7, yb - 15, 14, 3.2, mat((160, 60, 74), surf="cloth"), 0.8, bias=0.1)
        y = yb - 17
        if var == 0:
            g = mat(GOLD, surf="metal")
            poly([(cx - 4, y + 1), (cx + 4, y + 1), (cx + 2.2, y - 6), (cx - 2.2, y - 6)], g, round_=0.8)
            ell(cx, y + 1.6, 1.2, 1.2, g)
            ell(cx, y - 7, 1.4, 1.4, g)
        elif var == 1:
            m = mat((206, 164, 112), surf="rock")
            ell(cx, y - 2.4, 4.8, 4.2, m)
            chain([(cx + math.cos(t * 0.6) * (3.2 - t * 0.2), y - 2.4 + math.sin(t * 0.6) * (2.8 - t * 0.18), 0.6) for t in range(14)], mat((246, 236, 214)), line=False)
        elif var == 2:
            m = mat((170, 140, 240), surf="ice")
            poly([(cx - 3.4, y + 1), (cx - 4, y - 4), (cx, y - 11), (cx + 4, y - 4), (cx + 3.4, y + 1)], m)
        elif var == 3:
            q = box(cx - 4.4, y - 7, 8.8, 8, mat((236, 218, 174)), 0.4)
            lines(q, cx - 3.4, cx + 3.4, (y - 5, y - 3, y - 1), -1)
        else:
            g = mat(GOLD, surf="metal")
            box(cx - 4, y - 3.4, 8, 5, mat((170, 90, 60)), 0.8)
            box(cx - 4.6, y - 5.6, 9.2, 3, mat((190, 110, 72)), 0.8, bias=0.12)
            ell(cx, y - 1, 0.9, 1.1, g)
        box(cx - 7, yb - 33, 14, 2.8, w, 0.8)
    elif kind == "skeleton":
        b, w = mat((246, 238, 218)), mat(DARK)
        box(L, yb - 6, 64, 6, w, 1.2, bias=0.1)
        for x in (L + 18, L + 44):
            cap(x, yb - 6, x, yb - 24, 0.6, 0.6, mat(IRON, surf="metal"))
        chain(spline([(L + 3, yb - 20, 0.8), (L + 12, yb - 26, 1.4), (L + 24, yb - 32, 2.0), (L + 38, yb - 33, 2.0), (L + 46, yb - 40, 1.8), (L + 50, yb - 47, 1.6)], 6), b)
        for k in range(7):
            x = L + 20 + k * 3.4
            chain(spline([(x, yb - 31, 0.8), (x - 2.4, yb - 24, 0.8), (x + 0.6, yb - 17 - (k % 2), 0.6)], 5), b)
        for x in (L + 19, L + 40):
            chain([(x, yb - 29, 1.4), (x + 2.4, yb - 18, 1.0), (x + 0.4, yb - 8, 1.0)], b)
            ell(x + 1.6, yb - 7, 2.6, 1.2, b)
        ell(L + 54, yb - 48, 6.4, 4.6, b)
        ell(L + 59, yb - 45.6, 4.4, 2.6, b, join=True)
        sp.iell((L + 54.4) * S, (yb - 49) * S, 2.6, 2.8, sp.ink("hole", (74, 58, 66)))
        for k in range(3):
            poly([(L + 47 + k * 2.6, yb - 51), (L + 48.6 + k * 2.6, yb - 57 - k), (L + 50 + k * 2.6, yb - 52)], b)
    elif kind == "armor":
        i, g = mat((186, 196, 214), surf="metal"), mat(GOLD, surf="metal")
        ell(cx, yb - 1.2, 6, 1.8, mat(DARK))
        for d in (-1, 1):
            cap(cx + d * 2.6, yb - 14, cx + d * 2.8, yb - 2, 2.0, 1.6, i)
        ell(cx, yb - 20, 5.4, 7, i)
        for d in (-1, 1):
            ell(cx + d * 5.8, yb - 24, 2.8, 2.6, i)
            cap(cx + d * 6.4, yb - 22, cx + d * 5.6, yb - 14, 1.5, 1.3, i)
        ell(cx, yb - 31, 4.2, 4.8, i)
        box(cx - 3, yb - 32.4, 6, 1.4, mat((40, 40, 56)), 0.3, line=False)
        chain(spline([(cx, yb - 36, 1.2), (cx + 3, yb - 39, 1.6), (cx + 6, yb - 35, 0.8)], 5), mat((206, 80, 90), surf="feather"))
        cap(cx + 8, yb - 1, cx + 8, yb - 36, 0.6, 0.5, g)
    elif kind == "throne":
        g, c = mat(GOLD, surf="metal"), mat((160, 60, 90), surf="cloth")
        box(cx - 11, yb - 48, 22, 46, g, 3)
        box(cx - 8.4, yb - 44, 16.8, 26, c, 2.4, bias=0.1)
        for d in (-1, 1):
            ell(cx + d * 10, yb - 50, 2.4, 2.6, g)
            box(cx + d * 12 - 2.4, yb - 20, 4.8, 19, g, 1.4)
            ell(cx + d * 12, yb - 21, 3, 2.2, g)
        box(cx - 9.6, yb - 18, 19.2, 7, c, 2, bias=0.16)
        box(cx - 9.6, yb - 11, 19.2, 10, g, 1)
        poly([(cx - 6, yb - 48), (cx - 5, yb - 56), (cx - 2, yb - 51), (cx, yb - 58), (cx + 2, yb - 51), (cx + 5, yb - 56), (cx + 6, yb - 48)], g)
    elif kind == "marble":
        st = mat((232, 234, 244), surf="gloss")
        g = mat(GOLD, surf="metal")
        box(cx - 7.4, yb - 4, 14.8, 4, st, 0.8)
        p = cap(cx, yb - 5, cx, yb - 52, 5, 4.6, st)
        for x in (-2.8, 0, 2.8):
            sp.dline([(cx + x, yb - 5), (cx + x * 0.94, yb - 52)], 0.35, None, {p}, -0.5)
        box(cx - 6.4, yb - 55, 12.8, 3.6, g, 0.8)
        box(cx - 7.8, yb - 59, 15.6, 4.4, st, 0.8)
    elif kind == "stairs":
        st, dk = mat((206, 172, 132)), mat((52, 40, 52))
        n = 7
        if var == 0:
            for k in range(n):
                y = yb - k * 5.6
                box(L + 1, y - 5.6, 30, 5.8, st, 0.4, bias=0.10 - k * 0.09)
                box(L + 1, y - 6.4, 30, 2.4, st, 0.4, bias=0.26 - k * 0.09)
            for x in (L + 0.4, L + 31.6):
                cap(x, yb - 4, x, yb - 43, 1.4, 1.2, mat(DARK))
        else:
            box(L, yb - 27, 32, 27, dk, 1.2)
            for k in range(4):
                box(L + 2, yb - 24 + k * 5.4, 28, 5.2, st, 0.4, bias=0.12 - (3 - k) * 0.24 - 0.1)
            for a in ((L - 0.4, yb - 28.6, 32.8, 3), (L - 0.4, yb - 28, 3, 28), (L + 29.4, yb - 28, 3, 28)):
                box(a[0], a[1], a[2], a[3], mat(DARK), 1)
    elif kind == "screen":
        w = mat(WOOD)
        for k in range(3):
            q = box(L + 1 + k * 10.2, yb - 33 + (k % 2), 9.8, 32, mat((246, 236, 214)), 0.8, bias=0.08 * (1 - k))
            sp.dell(L + 6 + k * 10.2, yb - 20 + k * 3, 2.8, 2.8, mat([(236, 130, 150), (120, 170, 210), (236, 190, 100)][k]), {q})
            for a in (L + 1 + k * 10.2, L + 10.6 + k * 10.2):
                cap(a, yb, a, yb - 34, 0.7, 0.7, w)
    elif kind == "curtain":
        c = mat([(176, 52, 66), (74, 84, 160)][var], surf="cloth")
        g = mat(GOLD, surf="metal")
        for k in range(8):
            x = L + 3 + k * 6
            box(x - 3.4, yb - 62, 6.8, 62, c, 3, bias=0.10 if k % 2 else -0.06)
        for k in range(6):
            ell(L + 4 + k * 8, yb - 60, 5, 5.4, c, bias=0.12)
            ell(L + 4 + k * 8, yb - 55.4, 1.2, 1.4, g)
        box(L - 1, yb - 67, 50, 4.6, g, 1)
    elif kind == "seats":
        c, w = mat((176, 60, 76), surf="cloth"), mat(DARK)
        for k in range(3):
            x = L + 1.4 + k * 15.6
            box(x, yb - 20, 13.8, 17, c, 3)
            box(x + 1.4, yb - 18, 11, 10, c, 2, bias=0.12)
            box(x + 0.6, yb - 9, 12.6, 5, c, 1.6, bias=0.2)
        for k in range(4):
            box(L - 0.2 + k * 15.6, yb - 13, 2.6, 13, w, 0.8)
    elif kind == "trophy":
        g = mat([GOLD, (206, 214, 228), (206, 140, 90), (150, 206, 236), (240, 150, 180)][var], surf="metal")
        w = mat(DARK)
        box(cx - 5, yb - 5, 10, 5, w, 0.8)
        cap(cx, yb - 5, cx, yb - 11, 1.2, 1.0, g)
        poly([(cx - 5.4, yb - 23), (cx + 5.4, yb - 23), (cx + 2.6, yb - 11), (cx - 2.6, yb - 11)], g, round_=0.8)
        ell(cx, yb - 23, 5.4, 1.6, g, bias=0.1)
        for d in (-1, 1):
            chain(spline([(cx + d * 4.6, yb - 21, 0.7), (cx + d * 8, yb - 19, 0.7), (cx + d * 4, yb - 14, 0.7)], 5), g)
        sp.dell(cx, yb - 17.6, 1.8, 1.8, mat((255, 250, 226)), {sp.part - 3})
    elif kind == "plush":
        c = [(216, 160, 104), (120, 180, 230), (250, 214, 110), (176, 140, 220), (240, 150, 170)][var]
        m, b = mat(c, surf="fur"), mat(hd.mix(c, (255, 250, 236), 0.6))
        k = sp.ink("k", (54, 44, 60))
        for d in (-1, 1):
            ell(cx + d * 3.8, yb - 1.6, 2.4, 1.8, m)
            ell(cx + d * (3.4 if var != 3 else 5), yb - 19, 1.8, 3.4 if var in (0, 3) else 2.2, m, rot=0.35 * d)
        ell(cx, yb - 5.6, 5.4, 5.2, m)
        ell(cx, yb - 5, 3.2, 3.4, b, line=False)
        ell(cx, yb - 13, 6.2, 5.4, m)
        for d in (-1, 1):
            sp.iell((cx + d * 2.4) * S, (yb - 13.4) * S, 1.6, 2.2, k)
            ell(cx + d * 5.4, yb - 7, 1.8, 2.2, m)
        sp.iell(cx * S, (yb - 11) * S, 1.4, 1.0, k)
    elif kind == "musicbox":
        w, g = mat((170, 84, 74)), mat(GOLD, surf="metal")
        box(cx - 7, yb - 9, 14, 9, w, 1)
        poly([(cx - 7, yb - 10), (cx + 7, yb - 10), (cx + 6, yb - 19), (cx - 6, yb - 19)], w, bias=0.1)
        ell(cx, yb - 10, 4.6, 1.8, g)
        chain([(cx, yb - 11, 0.6), (cx, yb - 14, 1.2), (cx, yb - 16.4, 0.9)], mat((250, 236, 240)))
        for k in (-4, 0, 4):
            ell(cx + k, yb - 4.4, 1.2, 1.2, g)
    elif kind == "snowglobe":
        w = mat(DARK)
        p = ell(cx, yb - 13, 7.4, 7.6, mat((170, 210, 240), surf="gloss"))
        sp.dell(cx, yb - 8, 6.6, 3, mat((250, 252, 255)), {p})
        sp.dpoly([(cx - 3, yb - 9), (cx, yb - 18), (cx + 3, yb - 9)], mat((74, 140, 110)), {p})
        d = sp.ink("sn", (255, 255, 255))
        for x, y in ((-4, -15), (3.6, -17), (4.4, -12), (-2.4, -18.6)):
            sp.iell((cx + x) * S, (yb + y) * S, 1.1, 1.1, d)
        box(cx - 6, yb - 6, 12, 6, w, 1.4)
    elif kind == "coatrack":
        w = mat(WOOD)
        for d in (-1, 1):
            cap(cx, yb - 5, cx + d * 5, yb, 0.8, 0.8, w)
        cap(cx, yb, cx, yb - 36, 0.9, 0.8, w)
        for d in (-1, 1):
            cap(cx, yb - 32, cx + d * 5, yb - 35, 0.6, 0.6, w)
        c = mat((110, 140, 96), surf="cloth")
        chain([(cx + 4.4, yb - 33, 1.6), (cx + 5, yb - 26, 3.0), (cx + 5, yb - 17, 3.4)], c)
        ell(cx - 5, yb - 35.4, 4.4, 1.4, mat((206, 160, 96)))
        ell(cx - 5, yb - 37, 2.4, 1.8, mat((206, 160, 96)))
    elif kind == "cage":
        g = mat(GOLD, surf="metal")
        ell(cx, yb - 2, 6.6, 2.2, g)
        for k in range(7):
            x = -6 + k * 2
            chain(spline([(cx + x, yb - 3, 0.35), (cx + x * 1.04, yb - 16, 0.35), (cx, yb - 25, 0.35)], 5), g)
        ell(cx, yb - 26.4, 1.6, 1.4, g)
        b = mat((110, 180, 226), surf="feather")
        ell(cx, yb - 9, 2.6, 3, b)
        ell(cx - 0.8, yb - 13, 2.0, 1.9, b)
    elif kind == "beehouse":
        w, y = mat((240, 200, 110)), mat((226, 168, 74))
        for x, z in ((L + 3, 24), (L + 18, 28)):
            box(x, yb - z, 12, z - 3, w, 1)
            lines(sp.part, x + 1, x + 11, (yb - z * 0.68, yb - z * 0.36), -0.8)
            box(x - 1, yb - z - 2.6, 14, 4, y, 1, bias=0.14)
            box(x + 3, yb - 8, 6, 1.6, mat((86, 60, 50)), 0.6, line=False)
        k = sp.ink("bee", (60, 46, 40))
        for x, y2 in ((L + 1, -30), (L + 16, -24), (L + 27, -33)):
            sp.iell(x * S, (yb + y2) * S, 2, 1.5, sp.ink("beey", (250, 206, 80)))
            sp.iell((x + 0.7) * S, (yb + y2) * S, 0.8, 1.5, k)
    elif kind == "bucket":
        w = mat((170, 176, 190), surf="metal") if var == 0 else mat(WOOD)
        chain(spline([(cx - 5, yb - 11, 0.5), (cx, yb - 18, 0.5), (cx + 5, yb - 11, 0.5)], 6), mat(IRON))
        poly([(cx - 5.6, yb - 11), (cx + 5.6, yb - 11), (cx + 4, yb), (cx - 4, yb)], w, round_=0.8)
        ell(cx, yb - 11, 5.6, 2, mat((110, 180, 226), surf="gloss") if var == 0 else mat((250, 246, 236)))
    elif kind == "sacks":
        c = mat((214, 188, 140) if var == 0 else (196, 206, 214), surf="cloth")
        for x, y, r in ((cx - 4, 0, 5.2), (cx + 4.4, 0, 5.0), (cx, -8, 4.8)):
            ell(x, yb - 5 + y, r, 5.6, c)
            ell(x, yb - 11 + y, 1.6, 1.4, c)
    elif kind == "hay":
        h = mat((230, 190, 98), surf="fur")
        box(L + 1, yb - 12, 30, 12, h, 1.6)
        box(L + 5, yb - 21, 22, 10, h, 1.6, bias=0.1)
        t = mat((176, 110, 70))
        for x in (L + 8, L + 23):
            sp.dpoly([(x, yb - 12), (x + 1.4, yb - 12), (x + 1.4, yb), (x, yb)], t)
    elif kind in ("gearbox", "waterwheel"):
        g, i, w = mat(GOLD, surf="metal"), mat(IRON, surf="metal"), mat(WOOD)
        if kind == "gearbox":
            box(L, yb - 50, 32, 50, mat((150, 104, 74)), 1.4)
            box(L + 2.4, yb - 47, 27.2, 44, mat((62, 48, 54)), 1, line=False)
            gears = ((L + 11, yb - 32, 9, 8, 1), (L + 23.4, yb - 21, 6.4, 6, -1), (L + 10, yb - 13, 6, 6, -1), (L + 24, yb - 40, 5, 5, -1))
        else:
            for x in (L + 4, R - 4):
                cap(x, yb, cx, yb - 26, 1.6, 1.4, w)
            gears = ((cx, yb - 26, 21, 10, 1),)
        for x, y, r, n, d in gears:
            m = g if (x + n) % 2 < 1 or kind == "gearbox" else w
            a0 = d * f * math.tau / n / 4
            if kind == "gearbox":
                for k in range(n):
                    a = a0 + k * math.tau / n
                    cap(x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, x + math.cos(a) * r * 1.08, y + math.sin(a) * r * 1.08, r * 0.15, r * 0.12, m)
                ell(x, y, r * 0.88, r * 0.88, m, puff=0.6)
                ell(x, y, r * 0.42, r * 0.42, mat((62, 48, 54)), line=False)
            else:
                m = w
                for rr in (r, r * 0.74):
                    chain([(x + math.cos(t * math.tau / 24) * rr, y + math.sin(t * math.tau / 24) * rr, 1.0) for t in range(25)], m)
                for k in range(n):
                    a = a0 + k * math.tau / n
                    cap(x, y, x + math.cos(a) * r, y + math.sin(a) * r, 0.7, 0.7, m)
                    ca, sa = math.cos(a), math.sin(a)
                    poly([(x + ca * r * 0.72 - sa * 1.2, y + sa * r * 0.72 + ca * 1.2), (x + ca * r * 1.1 - sa * 1.2, y + sa * r * 1.1 + ca * 1.2), (x + ca * r * 1.1 + sa * 1.2, y + sa * r * 1.1 - ca * 1.2), (x + ca * r * 0.72 + sa * 1.2, y + sa * r * 0.72 - ca * 1.2)], m)
            for k in range(4 if kind == "gearbox" else 0):
                a = a0 + k * math.tau / 4
                cap(x, y, x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, r * 0.09, r * 0.09, m, line=False)
            ell(x, y, max(1.2, r * 0.16), max(1.2, r * 0.16), i)
    elif kind == "arcade":
        c = mat((94, 84, 160), surf="gloss")
        box(cx - 7, yb - 38, 14, 38, c, 1.6)
        g = mat([(120, 230, 200), (250, 210, 120)][f], True, name="lit")
        q = box(cx - 5.4, yb - 34, 10.8, 10, g, 0.8)
        sp.dell(cx + (2 if f else -2), yb - 28, 1.4, 1.4, mat((240, 90, 110)), {q})
        box(cx - 7.4, yb - 21, 14.8, 5, mat((226, 226, 238)), 1, bias=0.2)
        ell(cx - 3, yb - 20, 1, 1, mat((230, 70, 80)))
        ell(cx + 2.4, yb - 19, 0.8, 0.7, mat((250, 206, 80)))
        box(cx - 6, yb - 38, 12, 3.4, mat((240, 120, 150), True, name="lit"), 0.8)
    # ------------------------------------------------------------------ on the wall
    elif kind in ("window", "bigwindow"):
        w = mat((250, 246, 238) if var == 0 else WOOD)
        sk = mat((170, 216, 246), name="sky")
        ww = 12 if kind == "window" else 28
        t = yb - 10 - (20 if kind == "window" else 25)
        h = 20 if kind == "window" else 25
        box(cx - ww / 2 - 1.4, t - 1.4, ww + 2.8, h + 2.8, w, 1.4)
        p = box(cx - ww / 2, t, ww, h, sk, 0.8)
        for k in (0.3, 0.42):
            sp.dline([(cx - ww / 2 + ww * k + 5, t), (cx - ww / 2 + ww * k - 3, t + h)], 0.8 if k == 0.3 else 0.4, None, {p}, 1.4)
        for k in range(1, 2 if kind == "window" else 3):
            x = cx - ww / 2 + ww * k / (2 if kind == "window" else 3)
            cap(x, t, x, t + h, 0.6, 0.6, w)
        cap(cx - ww / 2, t + h * 0.45, cx + ww / 2, t + h * 0.45, 0.6, 0.6, w)
        c = mat([(226, 110, 100), (110, 160, 206)][var], surf="cloth")
        for d in (-1, 1):
            poly([(cx + d * (ww / 2 + 2.4), t - 2), (cx + d * (ww / 2 - 3), t - 2), (cx + d * (ww / 2 - 0.6), t + h * 0.6), (cx + d * (ww / 2 + 2), t + h + 1)], c, round_=0.6)
        box(cx - ww / 2 - 3, t + h + 1, ww + 6, 2.2, w, 0.8)
        cap(cx - ww / 2 - 3.4, t - 2.4, cx + ww / 2 + 3.4, t - 2.4, 0.8, 0.8, mat(GOLD, surf="metal"))
    elif kind == "painting":
        g = mat(GOLD if var % 2 == 0 else WOOD, surf="metal")
        box(cx - 7, yb - 29, 14, 14, g, 1)
        c = [(160, 210, 240), (250, 190, 130), (60, 70, 130), (190, 226, 170), (240, 220, 190), (206, 190, 230), (250, 236, 200)][var]
        p = box(cx - 5.4, yb - 27.4, 10.8, 10.8, mat(c), 0.3, line=False)
        a = [(104, 170, 96), (206, 96, 80), (246, 232, 170), (230, 120, 150), (120, 90, 80), (90, 110, 180), (190, 80, 90)][var]
        m = mat(a)
        if var in (0, 1):
            sp.dpoly([(cx - 5.4, yb - 16.6), (cx - 5.4, yb - 21), (cx - 1, yb - 25), (cx + 2, yb - 20), (cx + 5.4, yb - 22), (cx + 5.4, yb - 16.6)], m, {p})
        elif var == 2:
            sp.dell(cx + 1.6, yb - 23.6, 2.2, 2.2, m, {p})
            sp.dpoly([(cx - 5.4, yb - 16.6), (cx - 5.4, yb - 19), (cx + 5.4, yb - 18), (cx + 5.4, yb - 16.6)], mat((40, 46, 80)), {p})
        elif var == 3:
            for x, y in ((-2.6, -23), (2.4, -22), (0, -19)):
                sp.dell(cx + x, yb + y, 1.6, 1.6, m, {p})
        elif var == 4:
            sp.dell(cx, yb - 19, 3.4, 3.4, mat((120, 90, 110)), {p})
            sp.dell(cx, yb - 23.6, 2.2, 2.4, mat((244, 206, 172)), {p})
            sp.dell(cx, yb - 25, 2.4, 1.4, m, {p})
        elif var == 5:
            sp.dline(spline([(cx - 4, yb - 18), (cx - 1, yb - 25), (cx + 1.6, yb - 19), (cx + 4, yb - 25)], 4), 0.8, m, {p})
        else:
            sp.dell(cx, yb - 22, 3.8, 3.0, m, {p})
            sp.dell(cx, yb - 22, 2.2, 1.6, mat((250, 236, 200)), {p})
    elif kind == "wallclock":
        w = mat(WOOD)
        ell(cx, yb - 24, 6.4, 6.4, w)
        p = ell(cx, yb - 24, 5, 5, mat((252, 248, 236)))
        k = sp.ink("k", (54, 48, 70))
        for a in range(12):
            t = a * math.tau / 12
            sp.iell((cx + math.cos(t) * 4) * S, (yb - 24 + math.sin(t) * 4) * S, 0.8, 0.8, k)
        sp.iline([(cx * S, (yb - 24) * S), (cx * S, (yb - 27.2) * S)], 1.2, k)
        sp.iline([(cx * S, (yb - 24) * S), ((cx + 2.2) * S, (yb - 23) * S)], 1.2, k)
        cap(cx, yb - 17, cx, yb - 12, 0.4, 0.4, mat(GOLD))
        ell(cx, yb - 11, 1.8, 1.8, mat(GOLD, surf="metal"))
    elif kind == "wallmap":
        q = box(L + 1, yb - 33, 30, 21, mat((238, 224, 184)), 0.6)
        if var == 0:
            p2 = mat((130, 190, 220))
            sp.dell(cx, yb - 22.6, 13, 8.6, p2, {q})
            sp.dell(cx, yb - 23, 10.4, 6.4, mat((130, 180, 100)), {q}, rag=0.18)
            sp.dell(cx + 3, yb - 26, 4.4, 2.2, mat((240, 246, 252)), {q}, rag=0.1)
            sp.dell(cx + 6.4, yb - 21.6, 3.4, 2.8, mat((226, 186, 116)), {q}, rag=0.1)
            sp.dell(cx - 2, yb - 23.6, 2.2, 1.2, p2, {q})
        else:
            lines(q, L + 3, L + 29, (yb - 30, yb - 28.4, yb - 26.8, yb - 25.2, yb - 21, yb - 19.4, yb - 17.8, yb - 16.2), -0.7)
            k = sp.ink("ink", (60, 56, 90))
            for x, y in ((5, -28), (9, -26), (13, -29), (17, -27), (22, -25), (26, -28), (6, -18), (11, -17), (16, -20), (21, -18), (26, -17)):
                sp.iell((L + x) * S, (yb + y) * S, 1.8, 1.4, k)
        for x in (L, L + 32):
            cap(x, yb - 34, x, yb - 11, 1.0, 1.0, mat(DARK))
    elif kind == "mirror":
        ell(cx, yb - 23, 6.4, 9.4, mat(GOLD, surf="metal"))
        p = ell(cx, yb - 23, 4.8, 7.6, mat((206, 232, 244), surf="gloss"))
        sp.dline([(cx - 2, yb - 18), (cx + 2.4, yb - 28)], 0.8, None, {p}, 1.4)
    elif kind == "wallshelf":
        w = mat(WOOD)
        box(L + 1, yb - 14, 30, 2.8, w, 0.6, bias=0.12)
        for x in (L + 5, L + 27):
            poly([(x - 1, yb - 11.4), (x + 1, yb - 11.4), (x, yb - 8)], w)
        y = yb - 14
        if var == 0:
            for k in range(6):
                box(L + 4 + k * 2.6, y - 6 - (k * 7 % 3), 2.3, 6 + (k * 7 % 3), mat(FABRICS[k % 5]), 0.3)
            chain([(L + 25, y - 1.4, 1.6), (L + 25, y - 4, 2), (L + 25, y - 6, 1)], mat((120, 180, 200), surf="gloss"))
        elif var == 1:
            for k in range(4):
                c = mat([(240, 240, 246), (120, 170, 214), (240, 190, 150), (170, 206, 140)][k], surf="gloss")
                box(L + 4 + k * 6.6, y - 4, 4.6, 4, c, 1)
        else:
            g = mat((104, 164, 88), surf="leaf")
            for k in range(3):
                x = L + 6 + k * 10
                box(x - 2.4, y - 4, 4.8, 4, mat((200, 120, 84)), 0.8)
                for a in (-0.7, 0, 0.7):
                    ell(x + math.sin(a) * 3, y - 5.6 - math.cos(a) * 1.6, 1.5, 2.6, g, rot=a)
    elif kind == "board":
        w = mat(WOOD)
        q = box(L + 0.6, yb - 33, 30.8, 22, w, 1.2)
        p = box(L + 2.4, yb - 31.2, 27.2, 18.4, mat((206, 164, 112), surf="speck") if var == 0 else mat((74, 110, 96)), 0.4, line=False)
        if var == 0:
            for x, y, c in ((4, -29, (252, 248, 236)), (12, -30, (250, 226, 150)), (20, -28, (206, 230, 246)), (6, -21, (246, 206, 206)), (15, -20.4, (252, 248, 236)), (23, -19.6, (214, 240, 206))):
                r = box(L + x, yb + y, 6, 6.6, mat(c), 0.3)
                lines(r, L + x + 1, L + x + 5, (yb + y + 2, yb + y + 3.6), -0.9)
                sp.iell((L + x + 3) * S, (yb + y + 0.6) * S, 1.2, 1.2, sp.ink("pin", (214, 70, 70)))
        else:
            c = sp.ink("chalk", (240, 246, 240))
            for x0, y0, x1, y1 in ((5, -28, 14, -28), (5, -25, 18, -25), (5, -22, 11, -22), (20, -20, 24, -28), (24, -28, 27, -20), (21.4, -23, 26, -23)):
                sp.iline([((L + x0) * S, (yb + y0) * S), ((L + x1) * S, (yb + y1) * S)], 1.2, c)
    elif kind == "drape":
        c = mat([(176, 60, 76), (74, 110, 176), (104, 150, 96), (120, 92, 160)][var], surf="cloth")
        g = mat(GOLD, surf="metal")
        cap(cx - 7, yb - 39, cx + 7, yb - 39, 0.9, 0.9, g)
        p = poly([(cx - 5.6, yb - 39), (cx + 5.6, yb - 39), (cx + 5.6, yb - 14), (cx, yb - 9), (cx - 5.6, yb - 14)], c, round_=0.4)
        chain(spline([(cx - 2, yb - 21, 0.6), (cx - 3.4, yb - 29, 0.6), (cx - 1, yb - 31, 0.6)], 4), g, line=False)
        chain(spline([(cx + 2, yb - 21, 0.6), (cx + 3.4, yb - 29, 0.6), (cx + 1, yb - 31, 0.6)], 4), g, line=False)
        cap(cx - 2, yb - 21, cx + 2, yb - 21, 0.7, 0.7, g, line=False)
        for x in (-1, 0, 1):
            cap(cx + x, yb - 21, cx + x, yb - 29, 0.2, 0.2, g, line=False)
    elif kind == "sconce":
        i = mat(IRON, surf="metal")
        cap(cx, yb - 14, cx, yb - 20, 1.0, 0.8, i)
        ell(cx, yb - 21, 3, 1.4, i)
        sw = (0, 0.8, 0.2, -0.8)[f]
        for c, r, h in (((255, 150, 60), 2.6, 8), ((255, 226, 130), 1.4, 5)):
            m = mat(c, True, name="lit")
            poly([q[:2] for q in spline([(cx - r, yb - 22), (cx - r * 0.8, yb - 22 - h * 0.5), (cx + sw, yb - 22 - h), (cx + r * 0.8, yb - 22 - h * 0.5), (cx + r, yb - 22)], 4, True)], m, line=False)
    elif kind == "stainedglass":
        w = mat((150, 150, 170), surf="rock")
        poly([(cx - 13, yb - 10), (cx - 13, yb - 34), (cx - 8, yb - 44), (cx, yb - 48), (cx + 8, yb - 44), (cx + 13, yb - 34), (cx + 13, yb - 10)], w, round_=0.2)
        cols = [(240, 120, 120), (250, 206, 110), (120, 190, 240), (150, 210, 130), (200, 140, 230)]
        p = poly([(cx - 11, yb - 12), (cx - 11, yb - 33), (cx - 7, yb - 42), (cx, yb - 45.6), (cx + 7, yb - 42), (cx + 11, yb - 33), (cx + 11, yb - 12)], mat((150, 206, 246), name="sky"), line=False)
        for k in range(8):
            a = k * math.tau / 8
            sp.dpoly([(cx, yb - 30), (cx + math.cos(a) * 9, yb - 30 + math.sin(a) * 9), (cx + math.cos(a + 0.78) * 9, yb - 30 + math.sin(a + 0.78) * 9)], mat(cols[k % 5], True, name="glass%d" % (k % 5)), {p})
        sp.dell(cx, yb - 30, 3, 3, mat((255, 246, 200), True, name="glassc"), {p})
        for k in range(5):
            sp.dpoly([(cx - 11 + k * 4.4, yb - 19), (cx - 6.6 + k * 4.4, yb - 19), (cx - 6.6 + k * 4.4, yb - 12), (cx - 11 + k * 4.4, yb - 12)], mat(cols[(k * 2) % 5], True, name="glass%d" % ((k * 2) % 5)), {p})
        i = sp.ink("lead", (60, 60, 84))
        for k in range(8):
            a = k * math.tau / 8
            sp.iline([((cx) * S, (yb - 30) * S), ((cx + math.cos(a) * 9) * S, (yb - 30 + math.sin(a) * 9) * S)], 1.0, i)
        sp.iline([((cx - 11) * S, (yb - 19.4) * S), ((cx + 11) * S, (yb - 19.4) * S)], 1.2, i)
    elif kind == "antlers":
        w, b = mat(WOOD), mat((236, 220, 190))
        ell(cx, yb - 18, 4.4, 5, w)
        for d in (-1, 1):
            chain(spline([(cx + d, yb - 20, 1.2), (cx + d * 6, yb - 25, 1.0), (cx + d * 7, yb - 32, 0.5)], 5), b)
            cap(cx + d * 5, yb - 24.4, cx + d * 8.4, yb - 26, 0.8, 0.4, b)
            cap(cx + d * 6.4, yb - 27, cx + d * 4.4, yb - 31, 0.7, 0.4, b)
    # ------------------------------------------------------------------ set pieces
    elif kind == "cabin":
        w, wh, r = mat((156, 100, 68)), mat((244, 236, 218)), mat((74, 108, 164))
        g = mat((255, 226, 150), True, name="lit")
        br = mat(GOLD, surf="metal")
        p = box(L + 1, yb - 42, 126, 42, wh, 1.4)
        for k in range(1, 7):
            sp.dline([(L + 1, yb - k * 6), (R - 1, yb - k * 6)], 0.35, None, {p}, -0.6)
        box(L + 1, yb - 6, 126, 6, w, 0.8)
        box(L - 2, yb - 47, 132, 6.4, r, 1.6, bias=0.1)
        box(L + 24, yb - 66, 80, 20, wh, 1.4)
        box(L + 21, yb - 70, 86, 5.4, r, 1.6, bias=0.1)
        for k in range(5):
            box(L + 29 + k * 14.6, yb - 62, 11, 10, g, 1)
            cap(L + 34.5 + k * 14.6, yb - 62, L + 34.5 + k * 14.6, yb - 52, 0.5, 0.5, w, line=False)
        for x in (L + 14, L + 34, L + 94, L + 114):
            ell(x, yb - 25, 5.6, 5.6, br)
            ell(x, yb - 25, 3.8, 3.8, g)
        box(cx - 9, yb - 33, 18, 33, w, 1.6)
        box(cx - 7.4, yb - 31, 14.8, 31, mat((120, 74, 56)), 1.2, bias=0.05)
        ell(cx, yb - 23, 3.6, 3.6, g)
        ell(cx + 5, yb - 13, 1.0, 1.0, br)
        ring = mat((232, 90, 80))
        chain([(L + 54 - 2 + math.cos(t * math.tau / 16) * 5, yb - 20 + math.sin(t * math.tau / 16) * 5, 1.5) for t in range(17)], ring)
    elif kind == "mast":
        w, sl = mat((176, 124, 80), surf="bark"), mat((248, 242, 228), surf="cloth")
        g = mat((255, 226, 150), True, name="lit")
        cap(cx, yb, cx, yb - 164, 3.0, 1.8, w)
        ell(cx, yb - 1, 5.4, 2.2, mat(DARK))
        for k in range(3):
            box(cx - 3.6, yb - 40 - k * 46, 7.2, 2, mat(IRON, surf="metal"), 0.5)
        q = box(cx - 10, yb - 118, 20, 10, w, 1.2)
        lines(q, cx - 9, cx + 9, (yb - 114, yb - 111))
        box(cx - 11, yb - 120, 22, 3, w, 1, bias=0.14)
        cap(cx - 11, yb - 152, cx + 11, yb - 152, 1.2, 1.2, w)
        for k in range(5):
            ell(cx - 9 + k * 4.5, yb - 148, 2.8, 3.4, sl)
        poly([(cx + 1, yb - 168), (cx + 12, yb - 164.6), (cx + 1, yb - 161)], mat((214, 78, 72)))
        cap(cx + 3, yb - 32, cx + 8, yb - 32, 0.6, 0.6, mat(IRON))
        box(cx + 6, yb - 31, 4.6, 6, g, 1)
    elif kind == "helm":
        w, g = mat((170, 108, 66)), mat(GOLD, surf="metal")
        poly([(cx - 3.4, yb), (cx + 3.4, yb), (cx + 2, yb - 14), (cx - 2, yb - 14)], w)
        for k in range(8):
            a = k * math.tau / 8 + 0.2
            cap(cx, yb - 18, cx + math.cos(a) * 10.4, yb - 18 + math.sin(a) * 10.4, 0.7, 0.9, w)
        chain([(cx + math.cos(t * math.tau / 20) * 7.2, yb - 18 + math.sin(t * math.tau / 20) * 7.2, 1.2) for t in range(21)], w)
        ell(cx, yb - 18, 2.2, 2.2, g)
    elif kind == "railing":
        w = mat((226, 206, 172))
        cap(L, yb - 13, R, yb - 13, 1.0, 1.0, w)
        for k in range(5):
            chain([(L + k * 8, yb, 0.9), (L + k * 8, yb - 6, 1.4), (L + k * 8, yb - 12, 0.8)], w)
    elif kind == "metronome":
        w, g, i = mat((104, 74, 124)), mat(GOLD, surf="metal"), mat((130, 126, 160), surf="metal")
        dk = mat((40, 32, 62))
        gl = mat((190, 130, 250), True, name="lit")
        poly([(cx - 34, yb), (cx + 34, yb), (cx + 14, yb - 112), (cx - 14, yb - 112)], w, round_=0.2)
        poly([(cx - 26, yb - 14), (cx + 26, yb - 14), (cx + 10, yb - 104), (cx - 10, yb - 104)], dk, line=False)
        box(cx - 38, yb - 10, 76, 10, w, 1.6, bias=0.12)
        box(cx - 16, yb - 118, 32, 8, g, 1.6)
        ell(cx, yb - 121, 5, 5, gl)
        for k in range(8):
            a = -20 + k * 5.6
            ell(cx + a, yb - 17 - 0 * k, 2.0, 2.0, gl if k % 2 == f % 2 else i)
        for k in range(9):
            y = yb - 28 - k * 8
            h = 24 - k * 1.6
            sp.dline([(cx - h * 0.4, y), (cx + h * 0.4, y)], 0.4, g, None)
        a = (-0.42, -0.14, 0.42, 0.14)[f]
        x1, y1 = cx + math.sin(a) * 92, yb - 22 - math.cos(a) * 80
        cap(cx, yb - 22, x1, y1, 1.5, 0.9, i)
        mx, my = cx + math.sin(a) * 58, yb - 22 - math.cos(a) * 52
        box(mx - 5, my - 6, 10, 12, g, 2)
        ell(cx, yb - 22, 4, 4, g)
        for d in (-1, 1):
            chain(spline([(cx + d * 36, yb - 8, 1.2), (cx + d * 41, yb - 30, 1.0), (cx + d * 34, yb - 54, 1.0), (cx + d * 26, yb - 50, 0.9)], 7), i)
    elif kind == "vaultdoor":
        st, g = mat((92, 112, 172), surf="rock"), mat(GOLD, surf="metal")
        box(L - 3, yb - 58, 54, 58, st, 4)
        if var == 0:
            p = box(L + 4, yb - 52, 40, 52, mat((120, 140, 200), surf="metal"), 3)
            sp.dline([(cx, yb - 52), (cx, yb)], 0.7, None, {p}, -1.4)
            ell(cx, yb - 28, 13, 13, g, puff=0.5)
            ell(cx, yb - 28, 10, 10, mat((70, 88, 150)), line=False, puff=0.4)
            for k in range(8):
                a = k * math.tau / 8
                ell(cx + math.cos(a) * 7.2, yb - 28 + math.sin(a) * 7.2, 1.9, 1.9, mat([(120, 206, 240), (150, 214, 120), (250, 226, 110), (250, 130, 90), (180, 184, 200), (232, 180, 110), (190, 230, 250), (240, 160, 210)][k], True, name="gem%d" % k))
        else:
            box(L + 4, yb - 52, 40, 52, mat((24, 26, 54)), 3)
            gl = mat((150, 180, 250), True, name="lit")
            for k in range(5):
                ell(cx, yb - 6 - k * 9, 12 - k * 1.4, 1.0, gl, line=False)
    elif kind == "lyrestone":
        st, g = mat((206, 208, 226), surf="rock"), mat(GOLD, surf="metal")
        gl = mat((170, 220, 250) if f == 0 else (214, 240, 255), True, name="lit")
        ell(cx, yb - 4, 25, 5, st)
        ell(cx, yb - 8, 19, 4.6, st, bias=0.1)
        box(cx - 6, yb - 20, 12, 13, st, 1.4)
        for d in (-1, 1):
            chain(spline([(cx + d * 3, yb - 20, 1.8), (cx + d * 13, yb - 32, 2.0), (cx + d * 11, yb - 48, 1.7), (cx + d * 17, yb - 62, 1.3), (cx + d * 13, yb - 65, 1.0)], 7), g)
        cap(cx - 13, yb - 54, cx + 13, yb - 54, 1.5, 1.5, g)
        cap(cx - 4, yb - 20, cx + 4, yb - 20, 2.0, 2.0, g)
        for k in range(7):
            x = -7.5 + k * 2.5
            cap(cx + x, yb - 53, cx + x * 0.4, yb - 21, 0.45, 0.45, gl, line=False)
    elif kind in ("crystalgate", "crystalgate2"):
        c = mat([(150, 120, 240), (110, 200, 236)][var], surf="ice")
        gl = mat((226, 214, 255), True, name="lit")
        n = 7 if kind == "crystalgate" else 6
        for k in range(n):
            if kind == "crystalgate":
                x, y, h = L + 3 + k * 7, yb - (k % 2) * 4, 26 + (k * 5 % 4) * 4
            else:
                x, y, h = cx + (-3, 3, -2, 4, -4, 1)[k], yb - 36 + k * 7, 20
            t = (k * 7 % 5 - 2) * 0.9
            poly([(x - 4, y), (x - 3.4 + t * 0.4, y - h * 0.7), (x + t, y - h), (x + 3.4 + t * 0.5, y - h * 0.66), (x + 4, y)], c)
            cap(x - 1, y - 4, x - 1 + t * 0.6, y - h * 0.7, 0.5, 0.4, gl, line=False)
    elif kind == "lever":
        i, w = mat(IRON, surf="metal"), mat(DARK)
        box(cx - 6, yb - 6, 12, 6, w, 1.2)
        d = -1 if var == 0 else 1
        cap(cx, yb - 6, cx + d * 6, yb - 17, 1.0, 0.9, i)
        ell(cx + d * 6.4, yb - 18, 2.4, 2.4, mat((220, 80, 76) if var == 0 else (110, 200, 120), surf="gloss"))
        ell(cx, yb - 6, 2.4, 1.6, i)
    elif kind == "minecart":
        i, w = mat((120, 122, 142), surf="metal"), mat((150, 100, 66))
        for x in (L + 8, L + 24):
            ell(x, yb - 3.4, 3.4, 3.4, i)
            ell(x, yb - 3.4, 1.3, 1.3, w)
        if var:
            for x, y, r in ((L + 9, -20, 4.6), (L + 17, -21.6, 5), (L + 24, -19.6, 4.2)):
                ell(x, yb + y, r, r * 0.8, mat([(150, 120, 230), (240, 190, 90), (120, 200, 220)][int(x) % 3], surf="ice"))
        p = poly([(L + 1, yb - 20), (L + 31, yb - 20), (L + 27, yb - 5), (L + 5, yb - 5)], i, round_=0.4)
        box(L - 0.4, yb - 21.6, 32.8, 3, i, 0.8, bias=0.15)
        for x in (L + 8, L + 16, L + 24):
            sp.dline([(x, yb - 19), (x, yb - 5)], 0.4, None, {p}, -0.7)
    return sp
