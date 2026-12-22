"""Every building of the region, put together from the parts in arch.py (build time only)."""
import math

import numpy as np

import hd
from arch import Arch, hsh

WARM = (255, 214, 120)
STYLES = {      # wall kind, wall colour, roof colour, roof kind, timber, shutters
    "red": ("plaster", (240, 226, 200), (208, 82, 66), "tiles", (124, 82, 58), (84, 138, 92)),
    "rust": ("bricks", (190, 112, 86), (150, 84, 66), "tiles", (104, 72, 58), (72, 104, 122)),
    "blue": ("plaster", (240, 240, 236), (74, 126, 196), "tiles", (128, 150, 172), (92, 160, 190)),
    "slate": ("stones", (166, 168, 184), (92, 106, 142), "slate", (92, 74, 70), (142, 84, 92)),
    "thatch": ("plaster", (244, 230, 198), (222, 184, 104), "thatch", (132, 92, 62), (96, 144, 84)),
    "green": ("plaster", (244, 234, 208), (96, 152, 92), "shake", (128, 88, 60), (214, 152, 72)),
    "wine": ("plaster", (238, 222, 200), (132, 62, 82), "tiles", (84, 58, 58), (164, 72, 70)),
    "wood": ("planks", (168, 120, 78), (120, 104, 76), "shake", (112, 76, 52), (92, 136, 84)),
}


def common(a, style):
    wk, wc, rc, rk, tc, sc = STYLES[style]
    m = {
        "wall": a.mat("wall", wc), "roof": a.mat("roof", rc, winter="snow"), "timber": a.mat("timber", tc), "shut": a.mat("shut", sc),
        "glass": a.mat("glass", (134, 186, 214), night=WARM), "frame": a.mat("frame", (250, 244, 230)), "stone": a.mat("stone", (166, 160, 156)),
        "joint": a.mat("joint", (214, 196, 176) if wk == "bricks" else (150, 146, 150)), "wood": a.mat("wood", (150, 98, 62)),
        "door": a.mat("door", (156, 96, 60)), "snowcap": a.mat("snowcap", (176, 164, 158), winter="snow"),
        "brick": a.mat("brick", (176, 98, 78)), "gold": a.mat("gold", (240, 202, 100)), "white": a.mat("white", (250, 248, 244)),
        "iron": a.mat("iron", (74, 70, 84)),
    }
    return m, wk, rk


def wall(a, k, m, kind):
    if kind == "bricks":
        a.bricks(k, m["wall"], m["joint"])
    else:
        getattr(a, kind)(k, m["wall"])


def body(a, m, wk, x0, x1, z1, base=8, timber=True, posts=None):
    """Front wall with a stone foot and a timber frame."""
    k = a.rect(x0, 0, x1, z1)
    wall(a, k, m, wk)
    a.stones(a.rect(x0 - 1, 0, x1 + 1, base), m["stone"], 8, 13)
    a.fill(a.rect(x0 - 1, base - 1, x1 + 1, base), m["stone"], 6)
    a.fill(a.rect(x1 - 3, base, x1, z1), m["wall"], 2.4)
    if timber:
        for x in posts or (x0 + 2, x1 - 3):
            a.beam(x, base, x, z1, m["timber"], 5)
        a.beam(x0, z1 - 12, x1, z1 - 12, m["timber"], 4)
    return k


def house(style, seed=0):
    a = Arch(5, 4, 22, seed)
    m, wk, rk = common(a, style)
    v = seed % 4
    timber = style in ("red", "thatch", "wine", "green")
    curve = 9 if style == "wine" else 0
    tall = 58
    body(a, m, wk, 7, 153, tall + 4, timber=timber, posts=(9, 46, 114, 150) if v % 2 == 0 else (9, 56, 104, 150))
    box = m["wood"] if style not in ("slate",) else None
    top = "arch" if style in ("blue", "wine") else "flat"
    if style == "wine":
        for x in (18, 122):
            a.window(x, 20, 22, 24, m["timber"], a.mat("paper", (246, 232, 200), night=WARM), top="flat")
    else:
        a.window(20 if v % 2 else 16, 20, 20, 22, m["frame"], m["glass"], m["shut"] if style != "slate" else None, box, top)
        a.window(120 if v % 2 else 124, 20, 20, 22, m["frame"], m["glass"], m["shut"] if style != "slate" else None, box, top)
    a.door(None, 22, 36, m["door"] if style != "blue" else a.mat("bluedoor", (64, 116, 168)), m["frame"] if wk != "planks" else m["timber"], m["glass"], step=m["stone"])
    chx = 26 if v in (0, 3) else 118
    a.chimney(chx, 104, 142, m["brick"], m["joint"], snow=m["snowcap"])
    a.roof(-6, 166, tall, 128, m["roof"], 13, 13, rk, curve=curve)
    if v == 0:                                           # one wide dormer above the door
        dorm(a, m, wk, 80, 24, 72, 108, timber)
    elif v == 1:                                         # a front gable at the side
        k = a.rect(8, tall - 2, 72, tall + 12)
        wall(a, k, m, wk)
        a.gable(40, 34, tall + 8, 116, m["wall"], m["roof"], kind=wk, joint=m["joint"], timber=m["timber"] if timber else None)
        a.window(32, tall + 14, 16, 18, m["frame"], m["glass"], None, None, "arch")
    elif v == 2:                                         # two small dormers
        dorm(a, m, wk, 46, 15, 74, 98, timber)
        dorm(a, m, wk, 114, 15, 74, 98, timber)
    else:
        dorm(a, m, wk, 112, 20, 72, 104, timber)
    porch(a, m, 80, 44, tall - 13)
    if style in ("slate", "wine"):
        a.lantern(60, 34, a.mat("lamp", (250, 214, 130), night=(255, 226, 140)))
        a.lantern(100, 34, a.mat("lamp", (250, 214, 130)))
    if style in ("thatch", "green", "red") and v in (1, 2):
        ivy(a, 146, 8, 40)
    return a


def porch(a, m, xc, w, z):
    """Little roof over the door."""
    a.roof(xc - w / 2, xc + w / 2, z, z + 14, m["roof"], 5, 5, ridge=False, th=7)
    for x in (xc - w / 2 + 5, xc + w / 2 - 6):
        a.beam(x, z - 9, x + (6 if x < xc else -6), z, m["timber"], 3)


def dorm(a, m, wk, xc, half, z0, z1, timber):
    k = a.rect(xc - half + 3, z0, xc + half - 3, z0 + (z1 - z0) * 0.45)
    wall(a, k, m, wk)
    a.fill(a.rect(xc + half - 5, z0, xc + half - 3, z0 + (z1 - z0) * 0.45), m["wall"], 2)
    zz = int(z0 + (z1 - z0) * 0.42)
    a.gable(xc, half - 2, zz, z1, m["wall"], m["roof"], 6, 7, wk, m["joint"])
    w = max(12, int(half * 0.8))
    a.window(xc - w // 2, z0 + 5, w, 16, m["frame"], m["glass"], None, None, "flat", sill=False)


def ivy(a, x, z0, h):
    g = a.mat("ivy", (82, 142, 74), winter=(150, 150, 120), autumn=(206, 96, 60))
    for i in range(h * 3):
        t = hsh(i, x, 11)
        xx = x + (hsh(i, x, 12) - 0.5) * 16 * (1 - i / (h * 3) * 0.6)
        zz = z0 + i / 3
        a.fill(a.ell(xx, zz, 2.4, 2.0), g, 2 + 4 * t)


def heal(style="teal", seed=0):
    a = Arch(5, 4, 26, seed)
    m, _, _ = common(a, "blue")
    roof = a.mat("teal", (64, 170, 160), winter="snow")
    m["roof"] = roof
    pink = a.mat("pink", (240, 120, 140))
    body(a, m, "plaster", 7, 153, 64, timber=False)
    a.fill(a.rect(7, 10, 153, 13), roof, 4.4)
    a.window(15, 20, 26, 26, m["frame"], m["glass"], None, m["wood"], "arch")
    a.window(119, 20, 26, 26, m["frame"], m["glass"], None, m["wood"], "arch")
    a.chimney(122, 104, 138, m["brick"], m["joint"], snow=m["snowcap"])
    a.roof(-6, 166, 60, 124, roof, 14, 14)
    a.plaster(a.rect(47, 0, 113, 66), m["wall"], 5.6)
    a.stones(a.rect(46, 0, 114, 8), m["stone"], 8, 13)
    a.fill(a.rect(111, 8, 113, 66), m["wall"], 2.4)
    a.fill(a.rect(47, 8, 49, 66), m["white"], 6)
    a.gable(80, 35, 66, 130, m["wall"], roof, 8, 10)
    a.medal(80, 84, 14, "heart", m["gold"], m["white"], pink)
    a.door(None, 34, 40, a.mat("healdoor", (92, 178, 170)), m["frame"], m["glass"], "arch", True, m["stone"])
    a.lantern(55, 30, a.mat("lamp", (250, 214, 130), night=(255, 226, 140)))
    a.lantern(105, 30, a.mat("lamp", (250, 214, 130)))
    return a


def shop(style="blue", seed=0):
    a = Arch(5, 4, 20, seed)
    m, _, _ = common(a, "red")
    m["roof"] = a.mat("shoproof", (70, 110, 186), winter="snow")
    body(a, m, "planks", 7, 153, 62, timber=False)
    a.fill(a.rect(7, 8, 153, 62), m["wall"], np.where(a.Z % 8 == 0, 2.4, np.where(a.Z % 8 == 7, 6, 4.8)))
    for x in (12, 101):
        a.window(x, 14, 44, 26, m["frame"], m["glass"], None, None, "flat", bars=False)
        cols = [a.mat("ware%d" % i, c) for i, c in enumerate(((232, 96, 84), (96, 176, 120), (250, 200, 84), (120, 130, 220)))]
        for i in range(5):
            r = 3 + (i * 7 + x) % 3
            a.fill(a.ell(x + 6 + i * 8, 15 + r, r, r, 15), cols[(i + x) % 4], np.where(a.Z > 15 + r, 5, 3.4))
    a.chimney(24, 100, 132, m["brick"], m["joint"], snow=m["snowcap"])
    a.roof(-6, 166, 58, 122, m["roof"], 13, 13)
    dorm(a, m, "plaster", 40, 16, 74, 100, False)
    dorm(a, m, "plaster", 120, 16, 74, 100, False)
    a.door(None, 26, 38, m["door"], m["frame"], m["glass"], "flat", False, m["stone"])
    a.awning(6, 66, 54, a.mat("aw1", (72, 128, 206)), m["white"])
    a.awning(94, 154, 54, a.mat("aw1", (72, 128, 206)), m["white"])
    a.sign(80, 56, "bag", m["wood"], m["gold"], 34, 26, False, 2 if False else 1)
    return a


def lab(style="slate", seed=0):
    a = Arch(7, 4, 34, seed)
    m, _, _ = common(a, "slate")
    m["wall"] = a.mat("labwall", (240, 236, 226))
    dome = a.mat("dome", (120, 170, 190), winter="snow")
    body(a, m, "plaster", 7, 217, 70, timber=False)
    for z in (36, 66):
        a.plate(a.rect(5, z, 219, z + 4), m["stone"], 5, 6, 2)
    for x in (16, 48, 158, 190):
        a.window(x, 13, 18, 20, m["frame"], m["glass"], None, None, "flat")
        a.window(x, 43, 18, 20, m["frame"], m["glass"], None, None, "arch", sill=False)
    for x in (84, 124):
        a.window(x, 44, 16, 18, m["frame"], m["glass"], None, None, "arch", sill=False)
    a.roof(-6, 230, 68, 118, m["roof"], 18, 18, "slate")
    a.drum(172, 25, 96, 116, m["wall"])
    a.plate(a.rect(145, 114, 199, 118), m["stone"], 5, 6, 2)
    a.dome(172, 118, 25, 24, dome)
    a.fill(a.poly([(168, 120), (178, 120), (184, 143), (174, 143)]), m["iron"], 1)
    a.beam(172, 126, 186, 146, m["gold"], 7)
    a.chimney(40, 100, 132, m["brick"], m["joint"], snow=m["snowcap"])
    dorm(a, m, "plaster", 96, 18, 80, 110, False)
    k = a.rect(84, 0, 140, 44)
    a.stones(k, m["stone"], 9, 15)
    a.gable(112, 30, 42, 66, m["stone"], m["roof"], 6, 8, "stones")
    a.door(None, 30, 36, m["door"], m["frame"], m["glass"], "arch", True, m["stone"])
    a.medal(112, 50, 9, "leaf", m["gold"], a.mat("green", (92, 160, 92)), m["white"], 1)
    ivy(a, 212, 8, 44)
    return a


def apartment(style="cream", seed=0):
    a = Arch(5, 5, 14, seed)
    m, _, _ = common(a, "red")
    m["wall"] = a.mat("apt", {"cream": (236, 214, 176), "blue": (142, 176, 206)}[style])
    trim = a.mat("trim", {"cream": (188, 120, 88), "blue": (238, 240, 244)}[style])
    k = a.rect(6, 0, 154, 156)
    a.bricks(k, m["wall"], m["wall"], 6, 12, 0.5)
    a.fill(a.rect(151, 8, 154, 156), m["wall"], 2)
    a.stones(a.rect(4, 0, 156, 10), m["stone"], 9, 15)
    for z in (44, 80, 116):
        a.plate(a.rect(3, z, 157, z + 5), trim, 5, 6, 2)
        a.dark(a.rect(6, z - 5, 154, z), 1)
    for r, z in enumerate((54, 90, 126)):
        for i, x in enumerate((15, 49, 93, 127)):
            a.window(x, z, 18, 20, m["frame"], m["glass"], None, m["wood"] if (r + i + seed) % 3 == 0 else None, "flat")
    for x in (15, 122):
        a.window(x, 15, 24, 22, m["frame"], m["glass"], None, None, "flat")
    a.plate(a.rect(0, 152, 160, 160), trim, 5, 7, 2)
    a.fill(a.rect(4, 160, 156, 165), m["snowcap"], np.where(a.Z == 164, 6, 4))
    a.rim(a.rect(4, 160, 156, 165), m["snowcap"], 1)
    k = a.drum(120, 15, 160, 170, m["wood"], kind="wood")
    a.cone(120, 18, 169, 174, m["roof"], 3, 6)
    a.fill(a.rect(30, 164, 44, 172), m["brick"], 4)
    a.smoke.append((37, 172))
    a.door(None, 28, 34, m["door"], m["frame"], m["glass"], "flat", True, m["stone"])
    a.awning(58, 102, 46, trim, m["white"], 9, 8)
    for z in (80, 116):                              # balconies
        for x0 in ((89, 116) if seed % 2 else (45, 72),):
            a.fill(a.rect(x0[0], z + 5, x0[1], z + 17) & ((a.X % 4 < 1) | (a.Z >= z + 15) | (a.Z < z + 7)), m["iron"], 2)
    return a


def cafe(style="blue", seed=0):
    a = Arch(4, 3, 26, seed)
    m, wk, rk = common(a, "blue" if style == "blue" else "rust")
    body(a, m, wk, 6, 122, 54, timber=False)
    a.window(13, 14, 42, 26, m["frame"], m["glass"], None, m["wood"], "flat")
    a.chimney(20, 84, 112, m["brick"], m["joint"], snow=m["snowcap"])
    a.roof(-6, 134, 52, 102, m["roof"], 12, 12, rk)
    dorm(a, m, wk, 36, 16, 64, 90, False)
    a.door(None, 24, 36, m["door"], m["frame"], m["glass"], step=m["stone"])
    a.awning(8, 62, 50, a.mat("aw1", (214, 96, 84) if style == "blue" else (86, 140, 110)), m["white"])
    a.sign(80, 48, "cup", m["wood"], m["white"], 30, 20, False)
    return a


def museum(style="plain", seed=0):
    a = Arch(7, 5, 10, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("marble", (222, 210, 192))
    dark = a.mat("inner", (120, 96, 92))
    m["roof"] = a.mat("copper", (96, 164, 148), winter="snow")
    a.stones(a.rect(8, 0, 216, 92), st, 13, 26)
    a.roof(0, 224, 90, 132, m["roof"], 20, 20, "slate")
    a.fill(a.rect(44, 12, 180, 92), dark, 2.6 + (a.Z - 12) / 80)
    for x in (16, 192):
        a.window(x, 34, 18, 34, m["frame"], m["glass"], None, None, "arch")
    a.steps(28, 196, 0, 3, st, 4, 4)
    a.door(None, 34, 50, m["door"], m["gold"], m["glass"], "arch", True, None, z=12)
    a.banner(72, 78, 18, 46, a.mat("ban", (178, 72, 78)), "leaf", m["gold"])
    a.banner(134, 78, 18, 46, a.mat("ban", (178, 72, 78)), "book", m["gold"])
    for x in (46, 62, 98, 126, 162, 178):
        a.column(x, 12, 92, st, 12)
    a.plate(a.rect(32, 90, 192, 102), st, 5, 7, 2)
    a.rim(a.rect(32, 90, 192, 102), st, 1)
    a.gable(112, 80, 102, 142, st, st, 4, 7, "stones")
    a.medal(112, 114, 12, "leaf", m["gold"], st, m["gold"])
    return a


ELEMENT = {     # roof, accent, icon, wall
    "water": ((58, 124, 196), (92, 196, 226), "drop", (236, 240, 242)), "fire": ((196, 72, 54), (250, 156, 70), "flame", (226, 206, 190)),
    "volt": ((226, 178, 60), (110, 96, 180), "bolt", (214, 216, 230)), "ice": ((120, 176, 216), (206, 236, 250), "frost", (204, 214, 232)),
    "earth": ((186, 122, 72), (226, 178, 100), "dune", (232, 204, 156)),
}


def hall(style="water", seed=0):
    a = Arch(7, 5, 14, seed)
    m, _, _ = common(a, "slate")
    rc, ac, icon, wc = ELEMENT[style]
    m["wall"] = w = a.mat("hallw", wc)
    m["roof"] = roof = a.mat("hroof", rc, winter="snow")
    acc = a.mat("acc", ac)
    if style == "earth":                             # flat mud-brick house with round corners and beams
        a.plaster(a.rect(6, 0, 218, 104), w, 4.6)
        a.fill(a.rect(214, 0, 218, 104), w, 2.4)
        a.plaster(a.rect(34, 104, 190, 134), w, 4.8)
        a.fill(a.rect(186, 104, 190, 134), w, 2.4)
        for z, x0, x1 in ((98, 6, 218), (128, 34, 190)):
            for x in range(x0 + 10, x1 - 6, 17):
                a.fill(a.rect(x, z - 6, x + 5, z), m["timber"], np.where(a.Z == z - 1, 5, 3))
                a.dark(a.rect(x + 1, z - 14, x + 5, z - 6), 1)
            q = a.rect(x0 - 2, z, x1 + 2, z + 8)
            a.plate(q, w, 5.4, 7, 3)
        for i in range(9):
            a.fill(a.poly([(14 + i * 24, 40), (26 + i * 24, 52), (38 + i * 24, 40)]) & a.rect(8, 40, 216, 53), roof if i % 2 else acc, 4)
    else:
        a.stones(a.rect(8, 0, 216, 78), w, 12, 22, 4.6)
        a.fill(a.rect(213, 10, 216, 78), w, 2)
        a.stones(a.rect(5, 0, 219, 10), m["stone"], 9, 15)
        a.roof(-4, 228, 74, 134, roof, 22, 22, "slate" if style == "ice" else "tiles", curve=10 if style == "fire" else 0)
    for x in (18, 46, 160, 188):
        a.window(x, 24, 18, 32, m["frame"] if style != "earth" else m["timber"], m["glass"], None, None, "arch")
    k = a.rect(68, 0, 156, 82)
    if style == "earth":
        a.plaster(k, w, 5.2)
    else:
        a.stones(k, w, 12, 22, 5)
    a.fill(a.rect(153, 0, 156, 82), w, 2.4)
    a.fill(a.rect(68, 0, 70, 82), w, 6.4)
    a.gable(112, 46, 82, 138, w, roof, 9, 11, "stones" if style != "earth" else "plaster")
    a.medal(112, 98, 17, icon, m["gold"], acc, m["white"], 2 if False else 1)
    a.steps(76, 148, 0, 2, m["stone"], 4, 4)
    a.door(None, 38, 48, a.mat("hdoor", tuple(int(v * 0.72) for v in rc)), m["gold"], m["glass"], "arch", True, None, z=8)
    a.banner(72, 74, 13, 46, acc, None)
    a.banner(139, 74, 13, 46, acc, None)
    if style == "volt":
        for x in (36, 188):
            a.fill(a.rect(x - 2, 118, x + 2, 150), m["iron"], np.where(a.X < x, 4, 2))
            for z in (124, 131, 138):
                a.fill(a.ell(x, z, 8, 2.6), acc, np.where(a.Z >= z, 5, 3))
            a.fill(a.ell(x, 150, 6, 6), a.mat("orb", (250, 226, 120), night=(255, 250, 190)), 4 + (150 - a.Z) * -0.3)
            a.lights.append((x, 150, 34))
    if style == "fire":
        bowl = a.mat("bowl", (96, 74, 78))
        fl = a.mat("flame", (252, 164, 64), night=(255, 190, 90))
        for x in (60, 164):
            a.fill(a.rect(x - 3, 0, x + 3, 18), bowl, np.where(a.X < x, 5, 3))
            a.fill(a.ell(x, 22, 10, 7), bowl, np.where(a.Z > 24, 5, 3))
            a.fill(a.poly([(x - 8, 25), (x - 6, 34), (x - 2, 31), (x + 1, 42), (x + 5, 32), (x + 8, 36), (x + 8, 25)]), fl, 4 + (30 - a.Z) * 0.12)
            a.lights.append((x, 32, 48))
    if style == "ice":
        cr = a.mat("crys", (176, 222, 246))
        for x, h, w2 in ((20, 26, 7), (30, 16, 5), (204, 30, 8), (192, 18, 5)):
            q = a.poly([(x - w2, 0), (x - w2, h * 0.7), (x, h), (x + w2, h * 0.7), (x + w2, 0)])
            a.fill(q, cr, np.where(a.X < x, 6, 3.4))
            a.rim(q, cr, 1)
    return a


def observatory(style="plain", seed=0):
    a = Arch(6, 5, 34, seed)
    m, _, _ = common(a, "slate")
    w = m["wall"]
    copper = a.mat("copper", (106, 150, 176), winter="snow")
    a.stones(a.rect(8, 0, 184, 58), w, 11, 20)
    a.fill(a.rect(181, 8, 184, 58), w, 2)
    a.plate(a.rect(3, 55, 189, 64), m["stone"], 5, 6.5, 2)
    a.rim(a.rect(3, 55, 189, 64), m["stone"], 1)
    a.fill(a.rect(6, 64, 186, 69), m["snowcap"], np.where(a.Z == 68, 6, 4))
    a.drum(96, 62, 64, 100, w, kind="stone")
    for x in (52, 86, 120):
        a.window(x, 72, 18, 20, m["frame"], m["glass"], None, None, "arch", sill=False)
    a.plate(a.rect(30, 98, 162, 104), m["gold"], 4, 6, 2)
    a.dome(96, 104, 62, 60, copper, 9)
    k = a.poly([(90, 104), (112, 104), (136, 152), (116, 160)])
    a.fill(k, m["iron"], 1)
    a.rim(k, copper, 1)
    a.beam(100, 118, 134, 170, m["gold"], 15, 4)
    a.beam(128, 160, 138, 175, m["white"], 18, 4)
    for x in (22, 48, 138, 160):
        a.window(x, 18, 16, 24, m["frame"], m["glass"], None, None, "arch")
    a.door(None, 26, 38, m["door"], m["frame"], m["glass"], step=m["stone"])
    a.sign(112, 46, "book", m["wood"], m["gold"], 28, 16, False)
    return a


def hut(style="wood", seed=0):
    a = Arch(4, 3, 24, seed)
    m, _, _ = common(a, "wood")
    a.logs(a.rect(8, 0, 120, 52), m["wall"], 9)
    a.fill(a.rect(117, 0, 120, 52), m["wall"], 1.4)
    a.stones(a.rect(6, 0, 122, 6), m["stone"], 7, 12)
    a.window(20, 18, 22, 20, m["frame"], m["glass"], m["shut"], m["wood"], "flat")
    a.chimney(90, 72, 108, m["stone"], m["joint"], snow=m["snowcap"])
    a.roof(-8, 136, 48, 104, m["roof"], 16, 16, "shake")
    a.door(None, 24, 36, m["door"], m["timber"], m["glass"], step=m["stone"])
    a.beam(58, 0, 58, 48, m["timber"], 5)
    a.beam(102, 0, 102, 48, m["timber"], 5)
    a.roof(50, 110, 44, 60, m["roof"], 6, 6, "shake", ridge=False)
    herb = a.mat("herb", (110, 160, 88), winter=(150, 150, 118))
    for i in range(5):
        a.fill(a.ell(14 + i * 9, 41 - (i % 2) * 3, 2.6, 4.6), herb, 3 + i % 3)
    ivy(a, 10, 6, 36)
    return a


def lodge(style="green", seed=0):
    a = Arch(6, 4, 26, seed)
    m, _, _ = common(a, "wood")
    m["roof"] = a.mat("lroof", (74, 124, 84), winter="snow")
    a.logs(a.rect(8, 0, 184, 60), m["wall"], 10)
    a.fill(a.rect(181, 0, 184, 60), m["wall"], 1.4)
    a.stones(a.rect(5, 0, 187, 9), m["stone"], 9, 15)
    for x in (18, 50, 146):
        a.window(x, 22, 20, 22, m["frame"], m["glass"], m["shut"] if x != 50 else None, m["wood"], "flat")
    a.chimney(28, 100, 140, m["stone"], m["joint"], 16, snow=m["snowcap"])
    a.roof(-8, 200, 56, 128, m["roof"], 18, 18, "shake", th=9)
    a.logs(a.rect(80, 0, 144, 58), m["wall"], 10)
    a.gable(112, 40, 56, 126, m["wall"], m["roof"], 9, 11, "planks", timber=m["timber"])
    a.window(103, 72, 18, 18, m["frame"], m["glass"], None, None, "round")
    a.door(None, 28, 40, m["door"], m["timber"], m["glass"], "flat", True, m["stone"])
    a.medal(112, 51, 9, "leaf", m["gold"], a.mat("green", (92, 160, 92)), m["white"])
    a.lantern(88, 32, a.mat("lamp", (250, 214, 130), night=(255, 226, 140)))
    a.lantern(136, 32, a.mat("lamp", (250, 214, 130)))
    return a


def inn(style="rust", seed=0):
    a = Arch(7, 5, 12, seed)
    m, _, _ = common(a, "red")
    m["roof"] = a.mat("iroof", (176, 92, 62), winter="snow")
    body(a, m, "plaster", 8, 216, 88, 10, True, (10, 60, 86, 138, 164, 213))
    a.beam(8, 46, 216, 46, m["timber"], 6)
    for x0 in (12, 166):
        for i in range(2):
            a.beam(x0 + i * 24, 50, x0 + i * 24 + 22, 74, m["timber"], 3)
    for x in (28, 176):
        a.window(x, 18, 20, 20, m["frame"], m["glass"], m["shut"], m["wood"], "flat")
    for x in (28, 64, 142, 176):
        a.window(x, 53, 16, 18, m["frame"], m["glass"], None, None, "flat", sill=False)
    a.chimney(170, 118, 158, m["brick"], m["joint"], 16, snow=m["snowcap"])
    a.roof(-8, 232, 78, 144, m["roof"], 18, 18)
    dorm(a, m, "plaster", 44, 18, 92, 122, True)
    dorm(a, m, "plaster", 180, 18, 92, 122, True)
    k = a.rect(82, 0, 142, 84)
    a.stones(k, m["stone"], 10, 17, 4.6)
    a.gable(112, 34, 82, 138, m["wall"], m["roof"], 8, 10, timber=m["timber"])
    a.window(102, 56, 20, 20, m["frame"], m["glass"], None, m["wood"], "arch")
    a.door(None, 30, 40, m["door"], m["timber"], m["glass"], "arch", True, m["stone"])
    a.sign(66, 26, "bed", m["wood"], m["gold"], 26, 18, True)
    a.lantern(90, 32, a.mat("lamp", (250, 214, 130), night=(255, 226, 140)))
    a.lantern(134, 32, a.mat("lamp", (250, 214, 130)))
    return a


def factory(style="plain", seed=0):
    a = Arch(8, 5, 26, seed)
    m, _, _ = common(a, "rust")
    met = a.mat("metal", (150, 160, 176), winter="snow")
    a.bricks(a.rect(6, 0, 250, 60), m["wall"], m["joint"])
    a.fill(a.rect(247, 0, 250, 60), m["wall"], 2)
    a.metal(a.rect(6, 60, 250, 90), met, 8, 4.4)
    a.plate(a.rect(4, 58, 252, 62), m["iron"], 4, 5, 1)
    for i in range(5):                               # saw-tooth roof
        x = 6 + i * 49
        k = a.poly([(x, 88), (x, 124), (x + 48, 88)])
        a.metal(k, met, 8, 4.4)
        a.rim(k, met, 1)
        q = a.poly([(x + 3, 92), (x + 3, 117), (x + 14, 109), (x + 14, 92)])
        a.fill(q, m["glass"], np.where((a.X + a.Z) % 14 < 5, 6, 4))
        a.rim(q, m["iron"], 2)
        a.lights.append((x + 9, 102, 26))
    for x, z in ((214, 158), (234, 146)):
        a.drum(x, 9, 84, z, m["brick"], 7, "brick", joint=m["joint"])
        a.plate(a.rect(x - 9, z - 4, x + 9, z), m["iron"], 3, 5, 1)
        a.smoke.append((x, z + 2))
    for x in (20, 52, 196, 222):
        a.window(x, 24, 20, 22, m["iron"], m["glass"], None, None, "flat")
    k = a.rect(84, 0, 118, 48)
    a.fill(k, met, np.where(a.Z % 6 == 0, 1.6, np.where(a.Z % 6 == 5, 6, 4)))
    a.rim(k, m["iron"], 1)
    a.door(None, 28, 38, m["door"], m["iron"], m["glass"], "flat", True, m["stone"])
    a.sign(144, 46, "fish", a.mat("board", (232, 226, 206)), a.mat("aw1", (72, 128, 206)), 40, 14, False)
    return a


def windmill(style="red", seed=0):
    a = Arch(3, 4, 60, seed)
    m, _, _ = common(a, "red")
    a.drum(48, 40, 0, 112, m["wall"], 27)
    a.stones(a.drum(48, 41, 0, 14, m["stone"], 39), m["stone"], 9, 14)
    for z in (52, 90):
        a.fill(a.rect(10, z, 86, z + 4) & (a.c > 0), m["timber"], 4)
    a.window(39, 62, 18, 20, m["frame"], m["glass"], None, m["wood"], "arch")
    a.door(None, 24, 38, m["door"], m["frame"], m["glass"], step=m["stone"])
    a.cone(48, 33, 110, 148, m["roof"], 8, 10)
    a.fill(a.ell(48, 118, 7, 7), m["timber"], 4)
    a.fill(a.ell(47, 119, 3, 3), m["gold"], 5)
    a.meta["blades"] = [(48, 118, 62)]
    return a


def blades(frame, n=16):
    """One picture of the turning sails, 128 x 128 pixels around the axle."""
    c = hd.Canvas(68, 68, 2.0)
    wood = c.material((140, 96, 62), name="bwood")
    cloth = c.material((248, 240, 220), name="cloth", surf="cloth")
    for i in range(4):
        t = math.pi / 2 * i + math.pi / 2 * frame / n
        ca, sa = math.cos(t), math.sin(t)

        def p(u, v):
            return (34 + u * ca - v * sa, 34 + u * sa + v * ca)
        c.poly([p(6, 1), p(31, 1), p(31, 9), p(8, 8)], cloth)
        for u in (12, 18, 24):
            c.dcap(*p(u, 1), *p(u, 8.6), 0.35, wood)
        c.dcap(*p(7, 4.8), *p(31, 5), 0.35, wood)
        c.cap(*p(2, 0), *p(32, 0), 1.0, 0.7, wood)
    c.ell(34, 34, 3, 3, wood)
    return c


def opera(style="blue", seed=0):
    a = Arch(9, 6, 34, seed)
    m, _, _ = common(a, "blue")
    st = m["wall"] = a.mat("hall", (240, 232, 218))
    trim = a.mat("trim", (206, 190, 170))
    roof = m["roof"] = a.mat("oroof", (70, 128, 176), winter="snow")
    a.stones(a.rect(8, 0, 280, 104), st, 13, 26, 4.9)
    a.fill(a.rect(276, 0, 280, 104), st, 2.4)
    a.stones(a.rect(4, 0, 284, 12), m["stone"], 10, 18)
    a.plate(a.rect(4, 52, 284, 58), trim, 5, 7, 2)
    a.plate(a.rect(2, 100, 286, 108), trim, 5, 7, 2)
    a.rim(a.rect(2, 100, 286, 108), trim, 1)
    for x in (20, 50, 220, 250):
        a.window(x, 18, 18, 28, m["frame"], m["glass"], None, None, "arch")
        a.window(x, 64, 18, 28, m["frame"], m["glass"], None, None, "arch", sill=False)
    a.roof(-4, 292, 106, 150, roof, 26, 26)
    a.drum(144, 46, 140, 160, st)
    for x in (112, 128, 144, 160, 176):
        a.fill(a.arch(x, 142, 8, 15), m["glass"], 4)
        a.rim(a.arch(x, 142, 8, 15), trim, 2)
    a.plate(a.rect(94, 158, 194, 163), m["gold"], 4, 6, 2)
    a.dome(144, 163, 46, 44, roof, 8)
    a.fill(a.rect(142, 206, 146, 216), m["gold"], np.where(a.X < 144, 6, 3))
    a.fill(a.ell(144, 217, 4, 4), m["gold"], 5)
    k = a.rect(84, 0, 204, 104)
    a.fill(k, a.mat("inner", (112, 84, 96)), 2.4 + a.Z / 60)
    for x in (112, 176):
        a.window(x - 9, 62, 18, 28, m["frame"], m["glass"], None, None, "arch", sill=False)
    a.window(134, 62, 20, 30, m["frame"], m["glass"], None, None, "arch", sill=False)
    a.steps(76, 212, 0, 3, trim, 4, 4)
    for x in (108, 180):
        a.door(x, 22, 38, m["door"], m["gold"], m["glass"], "arch", False, None, z=12)
    a.door(None, 32, 42, m["door"], m["gold"], m["glass"], "arch", True, None, z=12)
    for x in (90, 126, 162, 198):
        a.column(x, 12, 104, st, 13)
    a.gable(144, 66, 106, 142, st, trim, 4, 7, "plaster")
    lyre(a, 144, 110, m["gold"])
    a.banner(66, 50, 12, 34, a.mat("ban", (70, 128, 196)), None)
    a.banner(210, 50, 12, 34, a.mat("ban", (70, 128, 196)), None)
    return a


def lyre(a, x, z, m):
    for s in (-1, 1):
        pts = [(x + s * 3, z), (x + s * 8, z + 5), (x + s * 7, z + 11), (x + s * 5, z + 16), (x + s * 9, z + 22)]
        for p, q in zip(pts, pts[1:]):
            a.beam(p[0], p[1], q[0], q[1], m, 3, 5)
    a.beam(x - 7, z + 17, x + 7, z + 17, m, 2, 6)
    for i in (-2, 0, 2):
        a.fill(a.rect(x + i, z + 2, x + i + 1, z + 17), m, 6)
    a.fill(a.ell(x, z + 1, 5, 3), m, 4)


def crenel(a, x0, x1, z, m, w=9, h=8):
    k = a.rect(x0, z, x1, z + h) & (((a.X - x0) // w) % 2 == 0)
    a.plate(k, m, 4.6, 6, 2)


def castle(style="slate", seed=0):
    a = Arch(15, 9, 60, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("cwall", (178, 182, 204))
    roof = m["roof"] = a.mat("croof", (76, 98, 160), winter="snow")
    snow = m["snowcap"]
    red = a.mat("ban", (92, 110, 196))

    def tower(x, r, h, rh, wins, flag=None):
        a.drum(x, r, 0, h, st, r * 0.96, "stone")
        a.plate(a.rect(x - r - 4, h - 5, x + r + 4, h + 1), st, 5, 6.5, 2)
        crenel(a, x - r - 4, x + r + 5, h, st, 6, 7)
        a.cone(x, r + 3, h + 5, h + 5 + rh, roof, 8, 9)
        for z in wins:
            a.window(x - 6, z, 12, 20, m["frame"], m["glass"], None, None, "arch", sill=False)
        if flag:
            a.flag(x - 1, h + rh + 2, 22, flag)
    # keep in the background
    a.stones(a.rect(150, 60, 330, 214), st, 13, 24, 3.9)
    a.fill(a.rect(326, 60, 330, 214), st, 1.6)
    a.roof(138, 342, 210, 262, roof, 30, 30, "slate")
    for x in (170, 200, 268, 298):
        a.window(x, 166, 14, 26, m["frame"], m["glass"], None, None, "arch")
    a.window(228, 160, 24, 36, m["frame"], a.mat("rose", (190, 150, 220), night=(255, 200, 230)), None, None, "arch")
    tower(142, 24, 218, 58, (180, 130), red)
    tower(338, 24, 218, 58, (180, 130), red)
    tower(240, 21, 262, 56, (228,), red)
    # curtain wall
    a.stones(a.rect(14, 0, 466, 104), st, 13, 24, 4.4)
    a.plate(a.rect(10, 100, 470, 107), st, 5, 6.5, 2)
    crenel(a, 10, 470, 107, st, 11, 9)
    a.fill(a.rect(12, 106, 468, 108), snow, 5)
    for x in (70, 100, 128, 340, 368, 398):
        a.window(x, 48, 12, 26, m["frame"], m["glass"], None, None, "arch")
    a.stones(a.rect(8, 0, 472, 12), m["stone"], 11, 19)
    # gate house
    a.stones(a.rect(184, 0, 296, 138), st, 13, 24, 5)
    a.fill(a.rect(292, 0, 296, 138), st, 2)
    a.plate(a.rect(180, 134, 300, 141), st, 5, 6.5, 2)
    crenel(a, 180, 300, 141, st, 10, 9)
    a.medal(240, 116, 14, "note", m["gold"], red, m["white"])
    a.steps(190, 290, 0, 3, m["stone"], 4, 5)
    k = a.arch(240, 12, 58, 84)
    a.fill(k, a.mat("gate", (72, 62, 78)), 1.4)
    out = k | a.move(k, 3, 0) | a.move(k, -3, 0) | a.move(k, 0, 3)
    a.plate(out & ~k & (a.Z >= 12), m["stone"], 5, 7, 2)
    a.door(None, 48, 70, m["door"], m["iron"], m["glass"], "arch", True, None, z=12)
    a.fill(a.rect(211, 74, 269, 96) & k & ((a.X % 8 < 2) | (a.Z % 9 < 2)), m["iron"], 3)
    a.banner(192, 104, 16, 60, red, "note", m["white"])
    a.banner(272, 104, 16, 60, red, "note", m["white"])
    tower(34, 32, 150, 60, (104, 48), red)
    tower(446, 32, 150, 60, (104, 48), red)
    for x in (204, 276):
        a.lantern(x, 34, a.mat("lamp", (250, 214, 130), night=(255, 226, 140)))
    return a


def arena(style="blue", seed=0):
    a = Arch(11, 7, 24, seed)
    m, _, _ = common(a, "blue")
    st = m["wall"] = a.mat("awall", (236, 224, 204))
    blue = a.mat("ablue", (64, 116, 196), winter="snow")
    dark = a.mat("inner", (86, 74, 96))
    seats = a.mat("seats", (206, 170, 140))
    a.fill(a.ell(176, 148, 172, 74), st, 4.4)                              # upper rim, seen from above
    a.fill(a.ell(176, 150, 158, 62), blue, np.where(a.X < 176, 5, 3.6))
    a.fill(a.ell(176, 146, 134, 48), dark, 2.4)
    for i, (rx, rz) in enumerate(((132, 46), (118, 39), (104, 32), (90, 25))):
        a.fill(a.ell(176, 144, rx, rz), seats, 3.2 + i % 2 * 1.4)
        q = a.ell(176, 144, rx, rz)
        a.fill(q & (hsh(a.X // 4, a.Z // 3, i) < 0.42), [a.mat("p%d" % j, c) for j, c in enumerate(((226, 96, 88), (92, 150, 214), (244, 206, 96), (126, 186, 116)))][i], 4.4)
    a.fill(a.ell(176, 142, 74, 18), a.mat("field", (118, 176, 100), winter=(228, 236, 246)), 4 + (a.Z - 142) / 14)
    k = a.poly([(4, 0), (4, 148)] + [(176 - 172 * math.cos(t / 24 * math.pi), 148 - 74 * math.sin(t / 24 * math.pi)) for t in range(25)] + [(348, 0)])
    a.stones(k, st, 13, 26, 4.8)
    u = (a.X - 176) / 172
    a.round_shade(k, u)
    lip = k & ~a.move(k, 0, -8)
    a.fill(lip, blue, np.where(a.X < 150, 5.4, np.where(a.X < 230, 4.4, 3.2)))
    a.fill(k & ~a.move(k, 0, -2), blue, 6.5)
    a.fill(a.move(lip, 0, -2) & ~lip & k, m["gold"], 5)
    for i in range(13):
        x = 22 + i * 25.7
        zt = 148 - 74 * math.sqrt(max(0, 1 - ((x - 176) / 172) ** 2))
        for z, h in ((int(zt - 46), 28),):
            q = a.arch(x, z, 15, h)
            a.fill(q, m["glass"], 2.6 + (a.Z - z) / 14)
            a.rim(q, st, 1)
            a.lights.append((x, z + 12, 26))
        if z > 58 and abs(x - 176) > 50:
            q = a.arch(x, 14, 15, 30)
            a.fill(q, dark, 2)
            a.rim(q, st, 1)
    a.stones(a.rect(4, 0, 348, 10), m["stone"], 10, 18)
    a.stones(a.rect(126, 0, 226, 92), st, 13, 26, 5.2)
    a.fill(a.rect(222, 0, 226, 92), st, 2.4)
    a.gable(176, 56, 90, 134, st, blue, 6, 10, "plaster")
    star(a, 176, 108, 13, m["gold"])
    a.steps(130, 222, 0, 2, m["stone"], 5, 5)
    a.door(None, 48, 56, m["door"], m["gold"], m["glass"], "arch", True, None, z=10)
    a.banner(132, 84, 15, 56, blue, None)
    a.banner(205, 84, 15, 56, blue, None)
    for x in (14, 70, 282, 338):
        zt = 148 - 74 * math.sqrt(max(0, 1 - ((x - 176) / 172) ** 2))
        a.flag(x, zt, 30, a.mat("ban", (226, 96, 88)))
    return a


def star(a, x, z, r, m):
    pts = [(x + math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.42), z + math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.42)) for i in range(10)]
    a.plate(a.poly(pts), m, 5, 7, 2)
    a.rim(a.poly(pts), m, 2)


def lighthouse(style="white", seed=0):
    a = Arch(3, 5, 74, seed)
    m, _, _ = common(a, "blue")
    red = a.mat("lred", (214, 84, 76))
    a.drum(48, 34, 0, 178, m["white"], 21, base=5)
    t = a.Z / 178
    for z0, z1 in ((36, 66), (96, 126), (152, 178)):
        k = a.rect(0, z0, 96, z1) & (np.abs(a.X + 0.5 - 48) <= 34 - 13 * t)
        a.fill(k, red, 4.4)
        a.round_shade(k, (a.X + 0.5 - 48) / (34 - 13 * t))
    a.stones(a.drum(48, 37, 0, 12, m["stone"], 35), m["stone"], 9, 14)
    for z in (74, 134):
        a.window(42, z, 12, 16, m["frame"], m["glass"], None, None, "arch")
    a.plate(a.rect(18, 176, 78, 182), m["iron"], 4, 6, 1)
    a.fill(a.rect(20, 182, 76, 191) & ((a.X % 5 == 0) | (a.Z >= 189)), m["iron"], 3)
    k = a.rect(33, 182, 63, 204)
    a.fill(k, a.mat("lens", (252, 236, 168), night=(255, 250, 200)), np.where(a.X % 10 == 3, 2, np.where(a.X < 44, 6, 4.6)))
    a.rim(k, m["iron"], 1)
    a.cone(48, 21, 203, 222, red, 6, 8)
    a.fill(a.ell(48, 224, 3, 3), m["gold"], 5)
    a.lights.append((48, 193, 120))
    a.meta["beam"] = True
    a.door(None, 24, 38, m["door"], m["frame"], m["glass"], step=m["stone"])
    return a


def barn(style="red", seed=0):
    a = Arch(7, 5, 10, seed)
    m, _, _ = common(a, "red")
    w = m["wall"] = a.mat("bwall", (196, 72, 62))
    roof = m["roof"] = a.mat("broof", (126, 96, 88), winter="snow")
    a.planks(a.rect(8, 0, 216, 72), w, 9)
    a.fill(a.rect(213, 0, 216, 72), w, 1.6)
    a.roof(-4, 228, 68, 128, roof, 10, 10, "shake")
    k = a.poly([(50, 0), (50, 74), (66, 112), (112, 142), (158, 112), (174, 74), (174, 0)])
    a.planks(k, w, 9, base=4.5)
    for pts in (((44, 68), (62, 112)), ((62, 112), (112, 146)), ((112, 146), (162, 112)), ((162, 112), (180, 68))):
        a.beam(*pts[0], *pts[1], roof, 11, 5 if pts[0][0] < 100 else 3)
        a.beam(pts[0][0], pts[0][1] - 5, pts[1][0], pts[1][1] - 5, m["white"], 3, 5)
    for x in (52, 172):
        a.fill(a.rect(x - 2, 0, x + 2, 72), m["white"], np.where(a.X < x, 6, 4))
    a.fill(a.rect(50, 70, 174, 74), m["white"], np.where(a.Z == 73, 7, 5))
    q = a.rect(98, 88, 126, 114)
    a.fill(q, a.mat("hay", (232, 194, 104)), 4 + (hsh(a.X // 2, a.Z, 3) - 0.5) * 3)
    a.rim(q, m["white"], 5)
    for x in (18, 186):
        a.window(x, 24, 20, 22, m["white"], m["glass"], None, None, "flat")
    a.door(None, 56, 58, w, m["white"], None, "flat", True, None)
    for x0, x1 in ((86, 110), (114, 138)):
        a.beam(x0, 4, x1, 28, m["white"], 3, 6)
        a.beam(x0, 28, x1, 4, m["white"], 3, 6)
        a.fill(a.rect(x0 - 1, 28, x1 + 1, 31), m["white"], 6)
    a.medal(112, 80, 8, "flower", m["white"], a.mat("green", (92, 160, 92)), m["gold"])
    return a


def bathhouse(style="red", seed=0):
    a = Arch(9, 5, 40, seed)
    m, _, _ = common(a, "wine")
    paper = a.mat("paper", (248, 236, 206), night=WARM)
    roof = m["roof"]
    wood = m["timber"]
    a.plaster(a.rect(12, 0, 276, 62), m["wall"], 5)
    a.stones(a.rect(8, 0, 280, 10), m["stone"], 10, 17)
    for x in (14, 58, 102, 186, 230, 273):
        a.beam(x, 0, x, 62, wood, 6)
    for x in (20, 64, 192, 236):
        k = a.rect(x, 16, x + 32, 46)
        a.fill(k, paper, 5)
        a.fill(k & (((a.X - x) % 11 == 10) | ((a.Z - 16) % 10 == 9)), wood, 3)
        a.rim(k, wood, 2)
        a.lights.append((x + 16, 30, 40))
    a.plaster(a.rect(60, 84, 228, 122), m["wall"], 5)
    a.roof(-6, 294, 58, 98, roof, 34, 34, curve=13)
    a.plaster(a.rect(62, 96, 226, 124), m["wall"], 5)
    for x in range(74, 214, 24):
        k = a.rect(x, 101, x + 17, 118)
        a.fill(k, paper, 5)
        a.fill(k & (((a.X - x) % 6 == 5) | ((a.Z - 101) % 8 == 7)), wood, 3)
        a.rim(k, wood, 2)
    a.roof(38, 250, 118, 164, roof, 30, 30, curve=13)
    a.fill(a.rect(62, 163, 72, 176) | a.rect(216, 163, 226, 176), m["gold"], 4)
    a.medal(144, 134, 15, "drop", m["gold"], a.mat("bath", (82, 158, 190)), m["white"])
    k = a.rect(114, 0, 174, 56)
    a.fill(k, a.mat("inner", (92, 62, 62)), 2.6)
    a.door(None, 44, 42, wood, m["gold"], paper, "flat", True, m["stone"])
    a.gable(144, 42, 58, 88, m["wall"], roof, 8, 10)
    cur = a.mat("curtain", (64, 96, 168))
    for i in range(4):
        q = a.rect(117 + i * 14, 34 - i % 2, 129 + i * 14, 54)
        a.fill(q, cur, 4.6 - ((a.X - 117 - i * 14) / 14.0) * 1.6)
        a.rim(q, cur, 1)
    a.icon("drop", 138, 38, m["white"], 6)
    for x in (108, 180):
        a.lantern(x, 34, a.mat("lampr", (232, 92, 70), night=(255, 160, 100)))
    a.meta["steam"] = [(70, 172, 1), (218, 172, 1)]
    return a


def forge(style="metal", seed=0):
    a = Arch(7, 5, 30, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("fwall", (150, 138, 138))
    roof = m["roof"] = a.mat("froof", (108, 116, 134), winter="snow")
    a.stones(a.rect(8, 0, 216, 80), st, 13, 23, 4.2)
    a.fill(a.rect(213, 0, 216, 80), st, 2)
    a.drum(36, 17, 100, 168, m["brick"], 15, "brick", joint=m["joint"])
    a.plate(a.rect(17, 162, 55, 169), m["iron"], 4, 6, 1)
    a.smoke.append((36, 172))
    a.fill(a.rect(24, 168, 48, 170), a.mat("glow", (250, 140, 60), night=(255, 170, 70)), 5)
    a.roof(-4, 228, 76, 130, roof, 16, 16, "metal")
    a.stones(a.rect(70, 0, 154, 84), st, 13, 23, 4.8)
    a.gable(112, 46, 82, 134, st, roof, 8, 11, "stones")
    a.medal(112, 98, 16, "gear", m["gold"], a.mat("steel", (120, 134, 160)), m["white"])
    fire = a.mat("fire", (252, 150, 60), night=(255, 180, 80))
    q = a.arch(38, 10, 34, 40)
    a.fill(q, fire, 5.6 - (a.Z - 10) / 14)
    a.rim(q, m["iron"], 1)
    a.fill(q & (a.X % 7 == 2), m["iron"], 1)
    a.lights.append((38, 26, 64))
    a.window(178, 24, 20, 28, m["frame"], m["glass"], None, None, "arch")
    a.steps(78, 146, 0, 2, m["stone"], 4, 4)
    a.door(None, 40, 50, a.mat("steeld", (104, 112, 132)), m["iron"], m["glass"], "flat", True, None, z=8)
    a.banner(74, 78, 13, 44, a.mat("ban", (196, 92, 66)), None)
    a.banner(138, 78, 13, 44, a.mat("ban", (196, 92, 66)), None)
    return a


def clocktower(style="rust", seed=0):
    a = Arch(3, 5, 74, seed)
    m, _, _ = common(a, "rust")
    k = a.rect(10, 0, 86, 172)
    a.bricks(k, m["wall"], m["joint"])
    for x in (10, 80):
        a.stones(a.rect(x, 0, x + 6, 172), m["stone"], 10, 9, 4.6 if x < 40 else 3)
    a.stones(a.rect(6, 0, 90, 12), m["stone"], 10, 15)
    for z in (56, 104, 166):
        a.plate(a.rect(5, z, 91, z + 7), m["stone"], 5, 7, 2)
    a.window(38, 72, 20, 26, m["frame"], m["glass"], None, None, "arch")
    q = a.ell(48, 138, 25, 25)
    a.plate(q, m["gold"], 5, 7, 2)
    q = a.ell(48, 138, 21, 21)
    a.fill(q, a.mat("face", (252, 248, 232), night=(255, 240, 190)), 5)
    a.rim(q, m["iron"], 2)
    for i in range(12):
        t = i * math.pi / 6
        a.fill(a.ell(48 + math.sin(t) * 17, 138 + math.cos(t) * 17, 1.6 if i % 3 else 2.4, 1.6 if i % 3 else 2.4), m["iron"], 2)
    a.meta["clock"] = [(48, 138, 15)]
    a.roof(-2, 98, 172, 222, m["roof"], 38, 38, ridge=False)
    a.fill(a.rect(46, 220, 50, 232), m["gold"], 5)
    a.fill(a.ell(48, 233, 4, 4), m["gold"], 5)
    a.door(None, 26, 38, m["door"], m["frame"], m["glass"], step=m["stone"])
    a.lights.append((48, 138, 60))
    return a


def bigtent(style="blue", seed=0):
    a = Arch(5, 4, 30, seed)
    m, _, _ = common(a, "red")
    c1 = a.mat("t1", {"blue": (74, 122, 196), "red": (206, 88, 74), "teal": (62, 166, 158)}[style])
    c2 = a.mat("t2", (244, 230, 200))
    low = [(4, 0), (8, 44), (80, 62), (152, 44), (156, 0)]
    k = a.poly(low)
    st = ((a.X + 8 + (a.X - 80) * (-0.10) * (a.Z / 50.0)) // 16).astype(int) % 2 == 0
    s = 4.8 + np.sin(a.X * 0.40) * 0.8 - np.where(a.X > 100, 0.9, 0)
    a.fill(k & st, c1, s)
    a.fill(k & ~st, c2, s)
    top = a.poly([(-4, 40), (24, 78), (80, 134), (136, 78), (164, 40), (120, 47), (80, 50), (40, 47)])
    ang = np.arctan2(a.X - 80.0, 140.0 - a.Z)
    st2 = np.floor(ang / 0.17 + 100).astype(int) % 2 == 0
    s2 = 5.2 - np.clip(ang, -1, 1) * 1.4 + np.where((ang / 0.17 + 100) % 1 < 0.12, -1.4, 0)
    a.fill(top & st2, c1, s2)
    a.fill(top & ~st2, c2, s2)
    a.rim(top, c1, 1)
    a.dark(a.move(top, 0, -6) & ~top, 1)
    for i in range(10):
        x = 2 + i * 17.3
        z = 40 + 9 * (1 - ((x - 80) / 84) ** 2)
        q = a.poly([(x - 8, z + 2), (x + 8, z + 2), (x, z - 9)])
        a.fill(q, c1 if i % 2 else c2, 4.4)
        a.rim(q, c1, 2)
    a.fill(a.rect(79, 132, 81, 152), m["timber"], 4)
    a.flag(79, 134, 22, c1)
    q = a.poly([(56, 0), (74, 46), (86, 46), (104, 0)])
    a.fill(q, a.mat("inner", (86, 62, 74), night=(196, 130, 90)), 2 + a.Z / 30)
    for pts in (((50, 0), (56, 0), (74, 46), (68, 44)), ((110, 0), (104, 0), (86, 46), (92, 44))):
        a.fill(a.poly(pts), c2, 6 if pts[0][0] < 80 else 3)
    a.lights.append((80, 22, 60))
    ic = {"blue": "bag", "red": "book", "teal": "heart"}[style]
    a.medal(80, 74, 11, ic, m["gold"], c1, m["white"])
    for x0, x1 in ((4, -8), (156, 168)):
        a.beam(x0, 34, x1, 0, m["timber"], 2)
    return a


def temple(style="sand", seed=0):
    a = Arch(11, 6, 26, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("tw", (230, 198, 146))
    st2 = a.mat("tw2", (206, 164, 112))
    gold = m["gold"]
    blue = a.mat("tb", (74, 150, 170))
    for i, (x0, x1, z0, z1) in enumerate(((6, 346, 0, 66), (44, 308, 66, 112), (84, 268, 112, 152), (120, 232, 152, 184))):
        a.stones(a.rect(x0, z0, x1, z1), st, 14, 27, 4.8 - i * 0.1)
        a.fill(a.rect(x1 - 5, z0, x1, z1), st2, 2.6)
        a.plate(a.rect(x0 - 5, z1 - 9, x1 + 5, z1), st, 5.4, 7, 2)
        a.rim(a.rect(x0 - 5, z1 - 9, x1 + 5, z1), st2, 1)
        k = a.rect(x0 + 4, z1 - 20, x1 - 4, z1 - 11)
        a.fill(k, np.where(((a.X - x0) // 9) % 2 == 0, 1, 0) * 0 + blue, np.where(((a.X - x0) // 9) % 2 == 0, 4.6, 2.8))
        a.dark(a.rect(x0, z1 - 25, x1, z1 - 20), 1)
    for x in (26, 58, 90, 262, 294, 326):
        a.column(x, 0, 48, st, 15)
    for x in (62, 290):
        a.window(x - 8, 72, 16, 22, st2, m["glass"], None, None, "arch", sill=False)
    k = a.rect(126, 0, 226, 88)
    a.stones(k, st, 14, 27, 5.2)
    a.fill(a.rect(222, 0, 226, 88), st2, 2.6)
    a.plate(a.rect(120, 82, 232, 94), st, 5.4, 7, 2)
    a.rim(a.rect(120, 82, 232, 94), st2, 1)
    a.medal(176, 70, 12, "note", gold, blue, m["white"])
    a.steps(128, 224, 0, 3, st, 5, 5)
    q = a.arch(176, 15, 44, 44)
    a.fill(q, a.mat("inner", (84, 60, 62)), 1.6)
    a.door(None, 36, 38, st2, gold, None, "arch", True, None, z=15)
    a.column(140, 0, 82, st, 14)
    a.column(212, 0, 82, st, 14)
    a.medal(176, 166, 13, "dune", gold, blue, m["white"])
    fl = a.mat("flame", (252, 164, 64), night=(255, 190, 90))
    for x in (114, 238):
        a.fill(a.rect(x - 4, 0, x + 4, 22), st2, np.where(a.X < x, 5, 3))
        a.fill(a.ell(x, 24, 9, 6), st2, 3)
        a.fill(a.poly([(x - 7, 27), (x - 5, 35), (x - 1, 32), (x + 2, 42), (x + 5, 33), (x + 7, 27)]), fl, 5)
        a.lights.append((x, 33, 46))
    return a


def mansion(style="violet", seed=0):
    a = Arch(9, 6, 16, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("mw", (228, 226, 238))
    roof = m["roof"] = a.mat("mr", (108, 96, 156), winter="snow")
    trim = a.mat("mt", (186, 180, 206))
    cur = a.mat("mg", (150, 150, 190), night=(206, 196, 250))
    a.plaster(a.rect(8, 0, 280, 110), st, 5.2)
    a.fill(a.rect(276, 0, 280, 110), st, 2.6)
    a.stones(a.rect(4, 0, 284, 12), m["stone"], 10, 18)
    a.plate(a.rect(5, 56, 283, 61), trim, 5, 7, 2)
    for x in (22, 54, 212, 244):
        a.window(x, 20, 20, 30, m["white"], cur, None, None, "flat")
        a.window(x, 67, 20, 32, m["white"], cur, None, None, "flat", sill=False)
    a.roof(-6, 294, 108, 166, roof, 24, 24, "slate")
    for x in (44, 244):
        dorm(a, m, "plaster", x, 17, 122, 150, False)
    a.plaster(a.rect(92, 0, 196, 116), st, 5.6)
    a.fill(a.rect(193, 0, 196, 116), st, 2.6)
    a.gable(144, 56, 114, 172, st, roof, 8, 11)
    a.medal(144, 132, 16, "mute", trim, roof, m["white"])
    for x in (104, 134, 164):
        a.window(x, 66, 20, 34, m["white"], cur, None, None, "arch", sill=False)
    a.steps(100, 188, 0, 3, trim, 4, 4)
    a.door(None, 36, 44, a.mat("mdoor", (92, 80, 132)), m["white"], cur, "arch", True, None, z=12)
    for x in (102, 186):
        a.column(x, 12, 60, st, 12)
    a.plate(a.rect(92, 58, 196, 65), trim, 5, 7, 2)
    a.banner(74, 104, 14, 56, roof, None)
    a.banner(200, 104, 14, 56, roof, None)
    return a


def shrine(style="white", seed=0):
    a = Arch(5, 4, 34, seed)
    m, _, _ = common(a, "blue")
    st = m["wall"] = a.mat("sw", (238, 236, 246))
    roof = m["roof"] = a.mat("sr", (126, 150, 214))
    cr = a.mat("scry", (150, 220, 240), night=(180, 240, 255))
    a.steps(6, 154, 0, 3, st, 5, 6)
    a.fill(a.rect(36, 15, 124, 76), a.mat("inner", (74, 76, 112)), 2 + a.Z / 40)
    q = a.poly([(80, 22), (68, 42), (74, 64), (80, 74), (86, 64), (92, 42)])
    a.fill(q, cr, np.where(a.X < 80, 6, 3.6))
    a.rim(q, cr, 2)
    a.lights.append((80, 46, 90))
    for x in (30, 52, 108, 130):
        a.column(x, 15, 78, st, 12)
    a.plate(a.rect(16, 76, 144, 88), st, 5.4, 7, 2)
    a.rim(a.rect(16, 76, 144, 88), st, 1)
    a.gable(80, 66, 88, 126, st, roof, 5, 9)
    a.medal(80, 100, 10, "note", m["gold"], roof, m["white"])
    a.dome(80, 126, 18, 16, roof, 5)
    a.fill(a.ell(80, 145, 4, 5), m["gold"], 5)
    return a


def spire(style="violet", seed=0):
    a = Arch(5, 4, 170, seed)
    m, _, _ = common(a, "slate")
    st = m["wall"] = a.mat("spw", (132, 124, 164))
    dk = a.mat("spd", (92, 84, 124))
    roof = a.mat("spr", (70, 62, 104), winter="snow")
    lit = a.mat("split", (178, 160, 226), night=(214, 180, 255))
    a.stones(a.rect(4, 0, 156, 16), m["stone"], 9, 15)
    for x in (26, 134):
        a.drum(x, 19, 0, 96, st, 17, "stone", base=3.8)
        a.cone(x, 22, 94, 146, roof, 7, 8)
        a.window(x - 6, 52, 12, 24, dk, lit, None, None, "arch")
    a.drum(80, 42, 0, 210, st, 28, "stone", base=4)
    for z in (70, 138, 204):
        a.plate(a.rect(80 - 44 + z * 0.06, z, 80 + 44 - z * 0.06, z + 7), dk, 4, 6, 1)
    for z in (88, 156):
        for x in (62, 88):
            a.window(x, z, 11, 32, dk, lit, None, None, "arch", sill=False)
    a.cone(80, 36, 208, 288, roof, 8, 9)
    a.fill(a.ell(80, 291, 4, 4), m["gold"], 5)
    a.medal(80, 60, 13, "mute", dk, roof, m["white"])
    a.steps(48, 112, 0, 2, m["stone"], 4, 4)
    a.door(None, 28, 38, a.mat("spdoor", (70, 60, 100)), dk, lit, "arch", True, None, z=8)
    return a


def market(style="blue", seed=0):
    a = Arch(6, 4, 24, seed)
    m, _, _ = common(a, "red")
    roof = m["roof"] = a.mat("mkroof", (78, 146, 170), winter="snow")
    a.planks(a.rect(8, 0, 184, 70), m["wood"], 9, base=5)
    a.fill(a.rect(181, 0, 184, 70), m["wood"], 2)
    a.roof(-6, 198, 64, 118, roof, 16, 16)
    a.plaster(a.rect(66, 100, 126, 122), m["wall"])
    a.roof(56, 136, 118, 140, roof, 12, 12)
    a.window(74, 103, 14, 13, m["frame"], m["glass"], None, None, "flat", sill=False)
    a.window(104, 103, 14, 13, m["frame"], m["glass"], None, None, "flat", sill=False)
    cols = [a.mat("ware%d" % i, c) for i, c in enumerate(((232, 96, 84), (118, 184, 96), (250, 200, 84), (240, 146, 70), (150, 110, 200)))]
    for x0, x1 in ((12, 90), (134, 180)):
        q = a.rect(x0, 0, x1, 20)
        a.planks(q, m["door"], 7, False)
        a.rim(q, m["door"], 1)
        for i in range((x1 - x0) // 9):
            for j in range(2):
                a.fill(a.ell(x0 + 5 + i * 9 + j * 4, 22 + j * 4, 4, 4, 18), cols[(i // 2 + x0) % 5], np.where(a.Z > 23 + j * 4, 5.6, 3.6))
        a.dark(a.rect(x0, 26, x1, 46), 2)
        a.awning(x0 - 6, x1 + 6, 60, cols[0] if x0 < 50 else a.mat("aw1", (72, 128, 206)), m["white"])
    a.door(None, 28, 40, m["door"], m["frame"], m["glass"], "flat", True, m["stone"])
    a.sign(112, 54, "bag", m["wood"], m["gold"], 34, 20, False)
    return a


KINDS = {"house": house, "heal": heal, "shop": shop, "lab": lab, "apartment": apartment, "cafe": cafe, "museum": museum,
         "hall": hall, "observatory": observatory, "hut": hut, "factory": factory, "windmill": windmill, "opera": opera,
         "castle": castle, "arena": arena, "lighthouse": lighthouse, "barn": barn, "bathhouse": bathhouse, "forge": forge,
         "clocktower": clocktower, "bigtent": bigtent, "temple": temple, "lodge": lodge, "inn": inn, "mansion": mansion,
         "shrine": shrine, "market": market, "spire": spire}


def build(kind, style, seed=0):
    return KINDS[kind](style, seed)
