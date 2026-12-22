"""Paints caves and halls into wildlings/assets/caves.bin (build time only, about half a minute)."""
import json
import math
import os
import sys
import time
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]

import numpy as np
from scipy import ndimage as ndi

import gen_world as G
import hd
import world_build as B
import world_paint as P
from wildlings.data.caves import CAVES
from world_terrain import DESERT, SNOW, ASH, WATER, LAVA, CENTRE

A = 32
CAVE_FLOOR, ICE_FLOOR, VOID = 20, 21, 22
WALL_H = {"ship": 0}
# floor ramp, wall ramp (dark ... light), joint style, wall height in pixels, outline softness
THEMES = {
    "rock": dict(floor=((66, 68, 92), (92, 94, 120), (112, 114, 140), (130, 132, 156), (152, 154, 176)), wall="rock_grey", h=50, soft=10, kind="rough"),
    "mine": dict(floor=((82, 62, 56), (112, 84, 70), (136, 104, 84), (156, 122, 98), (180, 146, 116)), wall="rock_brown", h=50, soft=10, kind="rough"),
    "sand": dict(floor=((156, 116, 80), (190, 146, 98), (212, 170, 116), (228, 190, 136), (244, 214, 166)), wall="rock_sand", h=48, soft=10, kind="rough"),
    "ice": dict(floor=((96, 128, 176), (130, 164, 206), (164, 196, 228), (192, 218, 242), (226, 242, 252)), wall="rock_grey", h=50, soft=10, kind="rough"),
    "ash": dict(floor=((40, 32, 40), (62, 50, 58), (80, 66, 72), (98, 82, 86), (122, 104, 104)), wall="rock_ash", h=52, soft=10, kind="rough"),
    "summit": dict(floor=((168, 188, 222), (200, 216, 240), (222, 234, 248), (238, 246, 253), (252, 254, 255)), wall="rock_grey", h=50, soft=12, kind="snow"),
    "sandstone": dict(floor=((150, 108, 74), (186, 142, 96), (212, 170, 118), (228, 192, 140), (244, 216, 170)), wall="rock_sand", h=56, soft=2.4, kind="blocks"),
    "quiet": dict(floor=((104, 98, 136), (142, 136, 172), (176, 170, 202), (202, 198, 224), (228, 226, 242)), wall="q_wall", h=58, soft=2.4, kind="tiles"),
    "vault": dict(floor=((40, 52, 96), (58, 76, 130), (78, 100, 160), (104, 130, 190), (150, 176, 222)), wall="v_wall", h=58, soft=2.4, kind="tiles"),
    "undersong": dict(floor=((26, 28, 62), (36, 40, 84), (48, 54, 106), (62, 70, 128), (92, 104, 168)), wall="u_wall", h=52, soft=6, kind="blocks"),
    "roof": dict(floor=((40, 48, 82), (62, 74, 116), (80, 94, 140), (100, 116, 162), (134, 152, 196)), wall="q_wall", h=0, soft=2.4, kind="slates"),
    "ship": dict(floor=((92, 58, 44), (128, 84, 58), (160, 110, 74), (184, 134, 92), (210, 164, 118)), wall="plank", h=0, soft=2.4, kind="planks"),
}


def build(name):
    """Tiles of a cave: (solid, top, mat, hgt)."""
    c = CAVES[name]
    w, h = c["size"]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    natural = c["theme"] in ("rock", "ice", "ash", "sand", "mine", "summit")
    n = ndi.zoom(np.random.default_rng(sum(map(ord, name))).uniform(-1, 1, (h // 3 + 3, w // 3 + 3)), 3, order=1)[:h, :w]
    fl = np.zeros((h, w), bool)
    for cx, cy, rx, ry in c.get("rooms", ()):
        fl |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1 + (n * 0.22 if natural else 0)
    for x, y, a, b in c.get("built", ()):
        fl[y:y + b, x:x + a] = True
    for pts, r in c.get("paths", ()):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            l2 = max(1e-6, (x1 - x0) ** 2 + (y1 - y0) ** 2)
            t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / l2, 0, 1)
            d = np.hypot(xx - x0 - t * (x1 - x0), yy - y0 - t * (y1 - y0))
            fl |= d < r + (n * 0.35 if natural else 0) + 0.2
    if "pieces" in c:
        fl = pieces(c, w, h)
    # an exit is a gap in the wall
    for k, (x, y, d, _, _) in c.get("exits", {}).items():
        if natural and k != "cabin":
            s = 1 if d == "up" else -1
            for j in range(0, 4):
                if 0 <= y - s * j < h:
                    fl[y - s * j, x - 1:x + 2] = True
    if "pieces" not in c:
        fl[0:2] = False
        fl[-1:] = False
        fl[:, 0:1] = False
        fl[:, -1:] = False
    if natural:
        for _ in range(3):                                   # no floor strips that are only one tile high
            up_ = np.roll(fl, 1, 0)
            dn = np.roll(fl, -1, 0)
            fl &= ~(~up_ & ~dn)
        k = ndi.convolve(fl.astype(int), np.ones((3, 3), int), mode="constant")
        fl = (fl & (k >= 4)) | (k >= 7)
        fl[0:2] = False
        fl[-1:] = False
    top = np.zeros((h, w), np.uint8)
    mat = np.full((h, w), CAVE_FLOOR, np.uint8)
    mat[~fl] = VOID
    solid = ~fl
    if THEMES[c["theme"]]["h"]:
        face = fl & ~np.roll(fl, 1, 0)                        # the wall covers the first row below its edge
        top[face] = B.FACE
        solid |= face
    for key, m, sol in (("water", WATER, True), ("lava", LAVA, True), ("ice", ICE_FLOOR, False)):
        for cx, cy, rx, ry in c.get(key, ()):
            q = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1) & fl & (top == 0)
            mat[q] = m
            if sol:
                solid[q] = True
    for x, y, a, b in c.get("planks", ()):
        s = np.s_[y:y + b, x:x + a]
        q = np.isin(mat[s], (WATER, LAVA))
        top[s][q] = B.BRIDGE
        solid[s][q] = False
    for cx, cy, rx, ry in c.get("moss", ()):
        q = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1 + n * 0.3) & ~solid & (top == 0) & (mat == CAVE_FLOOR)
        top[q] = B.GRASS
    if c["theme"] == "ship":
        mat[~fl] = WATER
        mat[fl] = P.B.PLANK
    for key, x, y in c.get("things", ()):
        import things_hd
        wd = things_hd.SPEC[key.split(":")[0]][0] if not key.startswith("tree") else 1
        solid[y, x:x + wd] = True
        if top[y, x] == B.GRASS:
            top[y, x:x + wd] = 0
    return fl, solid, top, mat


PAD = 4                      # tiles painted around the pieces so that their openings run on


def pieces(c, w, h):
    """Rooms of the Undersong."""
    fl = np.zeros((h, w), bool)
    shapes = [
        lambda x, y: abs(x) < 5.6 and abs(y) < 5.2, lambda x, y: math.hypot(x, y) < 6.2, lambda x, y: abs(x) + abs(y) < 7.6,
        lambda x, y: (abs(x) < 6 and abs(y) < 2.6) or (abs(y) < 5.6 and abs(x) < 2.6), lambda x, y: math.hypot(x, y) < 6.6 and not (abs(x) < 1.6 and abs(y) < 1.6),
        lambda x, y: abs(x) < 6.2 and abs(y) < 5.4 and not (3 < abs(x) < 4.4 and 2 < abs(y) < 3.6), lambda x, y: (x < 1 and y < 1 and abs(x) < 6 and abs(y) < 6) or (x > -2 and y > -2 and x < 6 and y < 5.6),
        lambda x, y: math.hypot(x * 0.8, y * 1.2) < 5.4, lambda x, y: abs(x) < 3 and abs(y) < 5.6 or abs(y) < 3.4 and abs(x) < 6.4,
        lambda x, y: math.hypot(x, y) < 6.4]
    for j in range(2):
        for i in range(5):
            f = shapes[(j * 5 + i) % len(shapes)]
            for y in range(16):
                for x in range(16):
                    dx, dy = x - 7.5, y - 8.0
                    if f(dx, dy) or abs(dx) < 1.1 or (abs(dy - 0.5) < 1.6):
                        fl[j * 16 + y, i * 16 + x] = True
    return fl


class CavePainter(P.Painter):
    def __init__(self, name):
        c = self.cave = CAVES[name]
        self.name = name
        self.fl, self.solid_, self.top, self.mat = build(name)
        if "pieces" in c:
            self.fl, self.top, self.mat = (np.pad(a, 16, mode="wrap") for a in (self.fl, self.top, self.mat))
            ex = np.zeros_like(self.fl)                        # outside the pieces only the openings run on
            for y in range(self.fl.shape[0]):
                for x in range(self.fl.shape[1]):
                    ex[y, x] = 16 <= y < self.fl.shape[0] - 16 and 16 <= x < self.fl.shape[1] - 16
            self.inner = ex
        self.th = THEMES[c["theme"]]
        h, w = self.fl.shape
        self.X0 = self.Y0 = 0
        self.h, self.wd = h * A, w * A
        self.win = (0, 0, w, h)
        self.C = P.Colours()
        P.make_materials(self.C)
        self.shadow = np.zeros((self.h, self.wd), bool)
        self.by, self.bx = np.arange(self.h)[:, None].astype(np.int32), np.arange(self.wd)[None, :].astype(np.int32)
        self.bayer = np.tile(P.BAYER, (self.h // 4, self.wd // 4))
        self.n8, self.n30 = self.noise(18, 1), self.noise(68, 2, 3)
        if "pieces" in c:                                      # every piece must fit to every other one
            fx = np.minimum(self.bx % 512, 511 - self.bx % 512) / 60.0
            fy = np.minimum(self.by % 512, 511 - self.by % 512) / 60.0
            k = np.clip(np.minimum(fx, fy), 0, 1)
            self.n8, self.n30 = self.n8 * k, self.n30 * k
        self.hash = (((self.bx * 73856093) ^ (self.by * 19349663)).astype(np.uint32) * np.uint32(2654435761) >> np.uint32(16)).astype(np.uint16) % 1000
        self.gm = np.full((self.h, self.wd), CENTRE, np.uint8)
        self.materials()
        self.paint()
        self.apply_shadow()

    def materials(self):
        C, t = self.C, self.th

        def lerp(a, b, k):
            return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
        f = [tuple(v) for v in t["floor"]]
        ramps = [f] * 4
        if self.cave["theme"] == "undersong":                  # deeper floors change colour: four tints instead of seasons
            ramps = [f, [(v[0], int(v[1] * 1.35), int(v[2] * 0.92)) for v in f], [(int(v[0] * 1.7), int(v[1] * 0.9), int(v[2] * 1.02)) for v in f],
                     [(int(v[0] * 2.0 + 10), int(v[1] * 0.95), int(v[2] * 0.66)) for v in f]]
        C.mat("floor", 4, ramps)
        C.mat("q_wall", 4, [(48, 42, 76), (78, 70, 112), (104, 96, 142), (130, 122, 168), (160, 152, 196), (204, 198, 230)])
        C.mat("v_wall", 4, [(24, 30, 66), (40, 52, 98), (58, 74, 128), (78, 96, 154), (108, 128, 184), (240, 206, 112)])
        u = [(16, 16, 42), (30, 32, 72), (42, 46, 96), (56, 62, 120), (78, 86, 152), (128, 142, 214)]
        ur = [u, [(v[0], int(v[1] * 1.3), int(v[2] * 0.9)) for v in u], [(int(v[0] * 1.7), int(v[1] * 0.9), v[2]) for v in u], [(min(255, int(v[0] * 2.0 + 8)), int(v[1] * 0.95), int(v[2] * 0.66)) for v in u]]
        C.mat("u_wall", 4, ur)
        C.mat("void", 4, {"summit": [(150, 168, 204), (170, 186, 218), (188, 204, 232)], "roof": [(92, 108, 156), (112, 128, 176), (150, 168, 212)]}.get(self.cave["theme"], [(12, 10, 22), (20, 18, 34), (30, 28, 48)]))
        C.mat("carpet", 4, [(74, 44, 96), (104, 62, 130), (128, 80, 154), (150, 100, 176), (230, 196, 116)])
        C.mat("rail", 4, [(60, 44, 44), (104, 72, 54), (136, 96, 68), (110, 112, 130), (168, 172, 190), (214, 218, 230)])
        moss = {"rock": (92, 140, 130), "mine": (128, 132, 78), "ice": (176, 214, 236), "ash": (118, 92, 76), "sand": (168, 158, 96), "summit": (160, 188, 210), "sandstone": (150, 146, 88), "undersong": (96, 120, 190)}.get(self.cave["theme"], (110, 130, 120))
        r = hd.ramp(moss)
        if self.cave["theme"] in ("ice", "summit", "roof"):
            r = [(104, 134, 182), (126, 160, 204), (150, 184, 222), (176, 206, 236), (206, 228, 246), (230, 243, 252), (255, 255, 255), (255, 255, 255)]
        C.mat("moss", 4, [[r[0], r[1], r[3], r[4]] + [r[5]] * 8] * 4,
              {4 + k: (lambda k: (lambda s, f: r[6] if (f - k) % 8 in (0, 1) else r[5]))(k) for k in range(8)})
        gl = [(110, 140, 230), (150, 180, 250), (210, 226, 255)]
        C.mat("glow", 4, [[lerp(gl[0], gl[1], 0.5)] * 8] * 4, {k: (lambda k: (lambda s, f: gl[2] if (f - k) % 8 == 0 else gl[1] if (f - k) % 8 in (1, 7) else gl[0]))(k) for k in range(8)})

    def paint(self):
        t, C = self.th, self.C
        kind = t["kind"]
        n = self.n30 + self.bayer * 0.3
        s = np.full((self.h, self.wd), 2, np.int32)
        s[n > 0.36] = 3
        s[n < -0.42] = 1
        by, bx = self.by, self.bx
        if kind == "rough":
            s = np.where(self.hash < 22, np.maximum(0, s - 1), np.where(self.hash > 980, np.minimum(4, s + 1), s))
            ys, xs, r = self.scatter(20, 24, 9, 0.75)
            for k, tt in enumerate((["11", ".1"], [".444.", "44431", "13211", ".000."], ["11....", ".011..", "...01.", "....10"], ["3333", "2211"], ["0...", ".00.", "...0", "...0"], ["44.", "431", ".1."], ["..11", "110."])):
                self.stamp(s, ys[r % 7 == k], xs[r % 7 == k], P.tpl(tt))
        elif kind == "snow":
            ys, xs, r = self.scatter(22, 24, 7, 0.6)
            for k, tt in enumerate((["1111.", "...11"], ["..444", "444.."], ["1.", ".1"], [".4.", "454".replace("5", "4"), ".4."], ["33333", ".33.."])):
                self.stamp(s, ys[r % 5 == k], xs[r % 5 == k], P.tpl(tt))
        elif kind == "blocks":
            q = self.blocks(40, 26, 4, 1, 1.0) if self.cave["theme"] == "sandstone" else self.blocks(64, 32, 4, 1, 0.6)
            s = np.array([0, 0, 2, 3, 4, 1])[np.clip(q, 0, 5)]
            s = np.where((n < -0.5) & (s > 1), s - 1, s)
        elif kind == "tiles":
            fx, fy = bx % 32, by % 32
            chk = (bx // 32 + by // 32) % 2
            s = np.where(chk, 3, 2)
            s = np.where((fx == 0) | (fy == 0), 1, np.where((fx == 1) | (fy == 1), np.minimum(4, s + 1), s))
            s = np.where((fx + fy) % 37 == 9, np.minimum(4, s + 1), s)
            if self.cave["theme"] == "vault":
                d = np.abs(fx - 16) + np.abs(fy - 16)
                s = np.where(d < 5, 4, np.where(d < 7, 1, s))
        elif kind == "slates":
            row, f = by // 16, by % 16
            gx = (bx + (row % 2) * 12) % 24
            curve = np.abs(gx - 12) * 0.34                       # rounded lower ends
            s = np.where(f > 12 - curve * 0.9, 1, np.where(f < 3, 1, np.where((row * 7 + (bx + (row % 2) * 12) // 24 * 5) % 7 == 0, 2, 3)))
            s = np.where((gx < 1), 1, np.where((f == 4) & (gx > 3) & (gx < 20), 4, s))
            s = np.where(n > 0.52, np.minimum(4, s + 1), s)
        elif kind == "planks":
            q = by // 11
            f = by % 11
            s = np.where(f == 0, 0, np.where(f == 1, 4, np.where((q * 37) % 5 == 1, 2, 3)))
            s = np.where(((bx + q * 61) % 148 < 2) & (f > 0), 0, s)
            s = np.where(((bx // 13 + q * 5) % 4 == 0) & (f == 4 + q % 4), np.maximum(1, s - 1), s)
        self.code = np.asarray(C["floor"] * 16 + s, np.int32)
        fl = P.up(self.fl)
        soft = P.blur(fl, t["soft"]) + (self.n8 * 0.13 if t["soft"] > 5 else 0) > 0.5
        open_ = soft
        # features on the floor
        if self.cave["theme"] == "undersong":
            self.lines(open_)
        for x0, y0, w, h in self.cave.get("carpet", ()):
            k = np.zeros_like(open_)
            k[y0 * A:(y0 + h) * A, x0 * A - 6:(x0 + w) * A + 6] = True
            k &= open_
            e = self.rim(k, 3)
            z = np.where((bx // 8 + by // 8) % 2 == 0, 2, 1)
            z = np.where(e, 4, np.where(self.rim(k, 5), 0, z))
            self.put(C["carpet"], z, k)
        self.wet(open_)
        m = self.top == B.GRASS
        if m.any():
            self.moss(m, open_)
        for x0, y0, x1, y1 in self.cave.get("rails", ()):
            self.rails(x0, y0, x1, y1, open_)
        if t["h"]:
            self.walls(open_)
        elif kind == "slates":
            self.drop(open_)
        else:
            self.sea(open_)
        self.exits()

    def lines(self, open_):
        """Glowing staves in the floor."""
        for k in range(5):
            y = (np.sin(self.bx / 512.0 * 2 * np.pi) * 26 + 246 + k * 14).astype(np.int32)
            q = (self.by % 512 == y) & open_ & (self.hash % 7 != 0)
            self.code[q] = (self.C["glow"] * 16 + (self.bx // 26) % 8 + 0 * self.by)[q]

    def moss(self, m, open_):
        px = self.smooth(m, 8.6, 0.16) & open_
        s = np.full((self.h, self.wd), 255, np.uint8)
        s[px] = 0
        for row in range(0, self.h // 11 + 3):
            yb = row * 11
            if not 0 <= yb < self.h:
                continue
            cols = px[yb]
            if not cols.any():
                continue
            st = self.blades()[row % 4]
            xs = (self.bx[0] + (row * 37) % 96) % 96
            for j in range(8, 26):
                y = yb - 25 + j
                if 0 <= y < self.h:
                    line = st[j][xs]
                    k = cols & (line != 255)
                    s[y][k] = line[k]
        ph = (((self.bx + self.by * 0.55 + self.n30 * 26).astype(np.int32) // 24) % 8).astype(np.uint8)
        s = np.where(s == 4, 4 + ph, s)
        self.put(self.C["moss"], s, s != 255)

    def wet(self, open_):
        for m, name in ((WATER, "water"), (LAVA, "lava")):
            t = self.mat == m
            if not t.any() or self.cave["theme"] == "ship":
                continue
            px = self.smooth(t, 9, 0.12) & open_
            d = ndi.distance_transform_edt(px)
            if name == "lava":
                flow = self.n8 * 2.6 + self.n30 * 6 + self.by / 18.0
                s = np.where(d < 3, 9, np.where(d < 6, 8, np.floor(flow) % 8))
                self.put(self.C["lava"], s, px)
            else:
                ids = np.array([self.C["water0"], self.C["water1"], self.C["water2"]], np.int32) * 16
                code = ids[np.where(d > 40, 0, np.where(d > 18, 1, 2))]
                fo = self.C["foam"] * 16
                code = np.where(d <= 2.2, fo, np.where(d <= 5, fo + 1, np.where(d <= 8, fo + 2, np.where(d <= 11, fo + 3, code))))
                self.code[px] = code[px]
        t = self.mat == ICE_FLOOR
        if t.any():
            px = self.smooth(t, 6, 0.08) & open_
            a = (self.bx + self.by) % 90
            s = np.where(a < 5, 4, np.where((a > 9) & (a < 12), 4, 3))
            s = np.where(self.rim(px, 2), 1, np.where(self.rim(px, 4), 4, s))
            self.put(self.C["floor"], s, px)
        br = self.top == B.BRIDGE
        if br.any():
            pm = P.up(br)
            f = self.bx % 10
            q = self.bx // 10
            s = np.where(f < 1, 0, np.where(f == 1, 4, np.where((q * 37) % 5 == 1, 2, 3)))
            s = np.where(self.rim(pm, 1), 0, np.where(self.rim(pm, 4), 4, s))
            self.put(self.C["plank"], s, pm)
            self.shadow |= self.shift(pm, 10, 0) & ~pm

    def rails(self, x0, y0, x1, y1, open_):
        cy = y0 * A + 20
        k = np.zeros_like(open_)
        k[cy - 11:cy + 9, x0 * A:x1 * A] = True
        k &= open_
        tie = (self.bx % 16 < 6)
        self.put(self.C["rail"], np.where(self.bx % 16 == 0, 1, 2), k & tie)
        for dy in (-7, 4):
            for j, c in ((0, 5), (1, 4), (2, 3)):
                q = np.zeros_like(k)
                q[cy + dy + j] = True
                self.put(self.C["rail"], c, q & k)

    def walls(self, open_):
        t, C = self.th, self.C
        mass = ~open_
        H = t["h"]
        k, f = self.skirt(mass, H, 0.10 if t["soft"] > 5 else 0.0)
        px = k > 0
        v = k / H
        wall = C[t["wall"]]
        if t["soft"] > 5:
            tex = self.rock_tex(1.0, 0.8) * 0.95
        elif t["kind"] == "blocks":
            q = self.blocks(34, 15, 9)
            tex = np.array([-2.2, -2.0, 0, 0.7, 1.3, -0.6])[np.clip(q, 0, 5)]
        else:
            tex = np.where(self.bx % 32 < 2, -1.6, np.where(self.bx % 32 < 4, 1.0, 0)) + np.where((k > H * 0.62) & (k < H * 0.62 + 3), 1.6, 0) - np.where((k > H * 0.62 + 3) & (k < H * 0.62 + 5), 1.4, 0)
        s = 2.75 + tex + 1.2 * (0.5 - v) + self.n30 * 0.35 + np.where(f < 0, 0.4, np.where(f > 0, -0.6, 0)) - (1.0 if self.cave["theme"] == "sandstone" else 0)
        s = np.clip(np.rint(s), 0, 4).astype(np.int32)
        s = np.where(k <= 2, 5, np.where(k <= 4, 4, s))
        s = np.where(k > H - 3, 0, np.where(k > H - 6, np.minimum(s, 1), s))
        self.put(wall, s, px)
        # upper side of the rock: textured near the edge, dark behind
        d = ndi.distance_transform_edt(mass)
        vo = C["void"]
        if t["soft"] > 5:
            fade = d + self.n8 * 9 + self.bayer * 10
            top = np.where(fade < 26, np.clip(np.rint(1.6 + self.rock_tex(1.0, 1.0) * 0.9), 0, 3), -1)
        else:
            fade = d
            top = np.where(d < 9, 3, -1)
        q = mass & (top >= 0)
        self.put(wall, np.maximum(0, top), q)
        q = mass & (top < 0)
        self.put(vo, np.where(fade < 44, 1, 0), q)
        self.put(wall, 5, mass & (d <= 2))
        self.put(wall, 1, mass & (d > 2) & (d <= 3.4))
        sh = np.zeros_like(px)
        for i in range(1, 12):
            sh |= self.shift(px, i, 0)
        self.shadow |= sh & open_ & ~px

    def drop(self, open_):
        """The castle roof: snow on the edges, walls below them, and far down the roofs of the town."""
        C, bx, by = self.C, self.bx, self.by
        out = ~open_
        cx, cy = bx // 88, (by + (bx // 88 % 2) * 40) // 80                    # houses far below
        fx, fy = bx % 88, (by + (bx // 88 % 2) * 40) % 80
        r = (cx * 7 + cy * 13) % 5
        house = (fx > 12 + r) & (fx < 74 - r * 2) & (fy > 18) & (fy < 62 - r)
        s = np.where(house, np.where(fy < 40, 2, 1), 0)
        s = np.where(house & (np.abs(fy - 40) < 1), 2, s)
        self.put(C["void"], s, out)
        lit = house & (fy > 46) & (fy < 52) & ((fx // 9 + r) % 3 == 0) & (fx % 9 < 5)
        self.put(C["carpet"], 4, lit & out)
        side = np.zeros_like(open_)
        for i in range(1, 47):
            side |= self.shift(open_, i, 0)
        side &= out
        k = self.runs(side)
        brick = np.where((k % 11 == 0) | ((bx + (k // 11 % 2) * 11) % 22 == 0), 0, np.where(k % 11 == 1, 3, 2))
        self.put(C["q_wall"], np.where(k <= 4, 0, np.where(k > 34, np.minimum(brick, 1), brick)), side)
        snow = open_ & (ndi.distance_transform_edt(open_) + self.n8 * 7 + self.n30 * 5 < 11)
        self.put(C["moss"], np.where(self.rim(snow, 2), 3, 5), snow)
        cap = side & (k <= 6 + self.n8 * 4)
        self.put(C["moss"], np.where(k <= 3, 5, 3), cap)

    def sea(self, open_):
        """The ferry: planks in the middle of moving water."""
        hull = open_
        w = ~hull
        ids = np.array([self.C["water0"], self.C["water1"]], np.int32) * 16
        depth = np.where(self.n30 > 0.25, 1, 0)
        code = ids[depth]
        ys, xs, r = self.scatter(15, 46, 13)
        ln, ph = 9 + r % 17, r // 17 % 8
        for i in range(26):
            for row, a, b, q in ((0, 0, 0, 0), (1, 3, 5, 5), (2, 9, 12, 2)):
                k = (i >= a) & (i < ln - b) & (xs + i < self.wd) & (ys + row < self.h)
                yy, xx = ys[k] + row, xs[k] + i
                code[yy, xx] = ids[depth[yy, xx]] + 1 + (ph[k] + i // 3 + q) % 8
        self.code[w] = code[w]
        side = np.zeros_like(hull)
        for i in range(1, 27):
            side |= self.shift(hull, i, 0)
        side &= w
        k = self.runs(side)
        self.put(self.C["plank"], np.where(k <= 3, 5, np.where(k % 8 == 0, 0, np.where(k % 8 == 1, 3, 1))), side)
        fo = self.C["foam"] * 16
        near = ndi.distance_transform_edt(~(hull | side))
        q = w & ~side & (near < 9 + self.n8 * 3)
        self.code[q] = fo + 1
        self.code[q & (near < 4)] = fo
        e = self.rim(hull, 7)
        self.put(self.C["plank"], np.where((self.bx // 14 + self.by // 14) % 2 == 0, 5, 4), e)
        self.put(self.C["plank"], 0, self.rim(hull, 9) & ~e | self.rim(hull, 1))

    def exits(self):
        """Light falls in where the way out is."""
        for k, (x, y, d, target, _) in self.cave.get("exits", {}).items():
            if target is None:
                continue
            s = 1 if d == "up" else -1
            cx, cy = x * A + 16, (y * A + 32 if s > 0 else y * A + 6)
            r = np.hypot((self.bx - cx) / 40.0, (self.by - cy) / 34.0)
            q = (r < 1 + self.bayer * 0.35) & (self.code // 16 == self.C["floor"])
            self.code[q] = self.C["floor"] * 16 + 4


def bake(name):
    if isinstance(name, tuple):
        import gen_rooms
        p = gen_rooms.RoomPainter(name)
        return "%s/%s" % name, G.cut(p.code, p.C.info, 0, 0), p.solid_, p.top, p.mat, p.head
    p = CavePainter(name)
    code, top, mat = p.code, p.top, p.mat
    if "pieces" in CAVES[name]:
        code, top, mat = code[512:-512, 512:-512], top[16:-16, 16:-16], mat[16:-16, 16:-16]
    c = CAVES[name]
    q = c.get("quarter", 4)
    objs = sorted(([k, x, y, q, None] for k, x, y in c.get("things", ())), key=lambda o: (o[2], o[1]))
    return name, G.cut(code, p.C.info, 0, 0), p.solid_, top, mat, dict(objects=objs, view=[0, 0, c["size"][0], c["size"][1]], q=q)


def preview(name, out):
    from PIL import Image
    p = CavePainter(name)
    im = Image.fromarray(p.rgb((0, 0, 0, 3, 0)))
    im.save(out)
    return p


def main():
    from wildlings.data.rooms import ROOMS
    t = time.time()
    p = G.Pack(b"WLK1")
    maps = {}
    with get_context("fork").Pool(4) as pool:
        for name, chunks, solid, top, mat, head in pool.imap(bake, list(CAVES) + list(ROOMS)):
            h, w = solid.shape
            z = np.zeros((h, w), np.uint8)
            q = head.pop("q", 4)
            ch = {"%d,%d" % (i, j): p.chunk(info, a) for i, j, info, a in chunks}
            maps[name] = dict(name=name, w=w, h=h, chunk=16, chunks=ch,
                              layers={"solid": p.add(G.layer(solid)), "top": p.add(G.layer(top)), "mat": p.add(G.layer(mat)), "hgt": p.add(G.layer(z)),
                                      "quarter": p.add(G.layer(z + q))}, **head)
    p.head["maps"] = maps
    p.write(os.path.join(G.ASSETS, "inner.bin"))
    print("%d maps, %.0f s" % (len(maps), time.time() - t))


if __name__ == "__main__":
    main()
