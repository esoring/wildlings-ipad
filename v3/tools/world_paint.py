"""Third stage of the world builder: paints every pixel of the land.

The picture is made of codes: material * 16 + shade. A colour table gives each code one colour per season, and
animated codes (water, lava, wind in the grass) one colour per animation frame. The game shows the ground as
8-bit surfaces, so changing seasons and moving water are just palette changes. Build time only (numpy, scipy).
"""
import time

import numpy as np
from scipy import ndimage as ndi

import flora_art
import world_build as B
from world_build import (ROAD, STONE, SLATE, BRICK, SANDSTONE, SOIL, POOL, GRASS, FLOWER, FACE, STAIRS, BRIDGE, CROP, PEAK,
                         WALL, HEDGE)
from world_terrain import (H, W, SPRING, SUMMER, AUTUMN, SNOW, DESERT, ASH, MARSH, CENTRE, BEACH, WATER, LAVA)

A = 16
PH, PW = H * A, W * A
FRAMES = 8
GLOBAL_Q = 4             # "quarter" of everything that always follows the calendar
QUARTER = {SPRING: 0, SUMMER: 1, AUTUMN: 2, SNOW: 3, CENTRE: 4, DESERT: 4, ASH: 4, MARSH: 0, BEACH: 4}


def up(m):
    return np.repeat(np.repeat(m, A, 0), A, 1)


def blur(m, s):
    """Two box passes: close to a gaussian of the same width and much faster."""
    k = max(3, int(round(s * 2.45)) | 1)
    return ndi.uniform_filter(ndi.uniform_filter(m.astype(np.float32), k, mode="nearest"), k, mode="nearest")


def pnoise(scale, seed, octaves=2):
    """Pixel noise -1..1, computed at quarter size."""
    n = B.noise(scale / 4, seed, octaves, (PH // 4 + 2, PW // 4 + 2))
    n = ndi.zoom(n, 4, order=1)
    return n[:PH, :PW].astype(np.float32)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47


class Colours:
    """Code -> (quarter, four season colours, animation or None)."""

    def __init__(self):
        self.info = {}
        self.names = {}
        self.next_mat = 1
        self.extra = 4096

    def mat(self, name, q, ramps, anim=None):
        """ramps: one list of colours, or four (one per season). anim: {shade: f(season, frame) -> colour}."""
        i = self.next_mat
        self.next_mat += 1
        self.names[name] = i
        if not isinstance(ramps[0][0], (tuple, list)):
            ramps = [ramps] * 4
        for k in range(len(ramps[0])):
            self.info[i * 16 + k] = (q, [tuple(r[k]) for r in ramps], None)
        for k, f in (anim or {}).items():
            fr = [[tuple(f(s, t)) for t in range(FRAMES)] for s in range(4)]
            self.info[i * 16 + k] = (q, [fr[s][0] for s in range(4)], fr)
        return i

    def code(self, q, cols):
        key = (q, tuple(cols))
        if key not in self.names:
            self.names[key] = self.extra
            self.info[self.extra] = (q, [tuple(c) for c in cols], None)
            self.extra += 1
        return self.names[key]

    def __getitem__(self, name):
        return np.uint16(self.names[name])


def mul(c, f, tint=(18, 16, 48)):
    return tuple(int(c[i] * f + tint[i] * (1 - f) * 0.55) for i in range(3))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# deep, dark, base, light, highlight for each season
WINTER = [(166, 184, 212), (200, 214, 234), (228, 237, 247), (241, 247, 252), (255, 255, 255)]
GRASSES = {
    SPRING: [[(72, 148, 66), (96, 174, 76), (122, 198, 88), (146, 214, 100), (182, 232, 124)],
             [(56, 130, 62), (78, 156, 70), (102, 182, 80), (126, 200, 92), (162, 220, 112)],
             [(134, 116, 54), (164, 146, 62), (192, 174, 76), (210, 192, 92), (232, 214, 122)], WINTER],
    CENTRE: [[(76, 146, 66), (102, 172, 76), (130, 196, 88), (154, 212, 102), (188, 230, 126)],
             [(66, 134, 62), (90, 160, 70), (118, 186, 80), (142, 202, 92), (176, 220, 114)],
             [(138, 110, 52), (170, 140, 60), (200, 168, 74), (216, 186, 90), (236, 210, 120)], WINTER],
    SUMMER: [[(84, 148, 58), (112, 176, 68), (142, 200, 78), (166, 214, 92), (198, 232, 118)],
             [(88, 142, 54), (118, 170, 62), (150, 196, 74), (174, 210, 86), (206, 228, 110)],
             [(142, 114, 50), (174, 144, 58), (206, 174, 72), (222, 192, 90), (240, 214, 120)],
             [(170, 184, 200), (202, 214, 226), (228, 236, 242), (241, 246, 250), (255, 255, 255)]],
    AUTUMN: [[(110, 138, 60), (138, 164, 68), (166, 188, 80), (186, 204, 94), (212, 222, 122)],
             [(120, 128, 54), (148, 154, 62), (178, 178, 76), (196, 196, 90), (220, 216, 118)],
             [(150, 98, 46), (184, 126, 54), (214, 154, 68), (228, 174, 86), (244, 202, 118)], WINTER],
    MARSH: [[(66, 112, 70), (84, 134, 78), (106, 156, 88), (128, 174, 98), (160, 196, 118)],
            [(60, 104, 64), (78, 126, 72), (98, 146, 80), (120, 164, 92), (152, 188, 112)],
            [(98, 94, 56), (120, 118, 64), (144, 140, 76), (164, 158, 90), (190, 182, 114)],
            [(150, 166, 180), (178, 194, 206), (204, 216, 226), (222, 232, 240), (242, 248, 252)]],
}
ALWAYS_SNOW = [[(172, 190, 218), (204, 218, 238), (232, 240, 249), (243, 248, 253), (255, 255, 255)]] * 4


def make_materials(C):
    for m, r in GRASSES.items():
        C.mat("g%d" % m, QUARTER[m], r)
        # tall grass: ground gap, dark stem, stem, light stem, tip shimmer in 8 wind phases
        ramps = []
        for s in range(4):
            g = r[s]
            if s == 3:
                ramps.append([(120, 150, 170), (140, 166, 182), (168, 192, 206), (196, 214, 226)])
            else:
                ramps.append([mul(g[0], 0.82), mul(g[0], 0.96), mix(g[0], g[1], 0.75), g[2]])

        def tip(ph, r=r):
            def f(s, t):
                g = r[s]
                hot = (ph - t) % FRAMES
                base = g[3] if s != 3 else (216, 230, 240)
                hi = mix(g[4], (255, 255, 255), 0.25) if s != 3 else (255, 255, 255)
                return hi if hot == 0 else mix(base, hi, 0.45) if hot in (1, 7) else base
            return f
        C.mat("t%d" % m, QUARTER[m], [x + [x[3]] * 8 for x in ramps], {4 + p: tip(p) for p in range(8)})
    C.mat("g%d" % SNOW, 3, ALWAYS_SNOW, {5: lambda s, t: (255, 255, 255) if t in (0, 1) else (228, 237, 248),
                                         6: lambda s, t: (255, 255, 255) if t in (4, 5) else (236, 243, 250)})
    C.mat("t%d" % SNOW, 3, [[(112, 144, 162), (130, 160, 174), (158, 186, 198), (188, 210, 220)] + [(214, 230, 240)] * 8] * 4)
    d = [(188, 146, 86), (214, 174, 106), (236, 202, 132), (246, 218, 152), (253, 234, 178)]
    C.mat("g%d" % DESERT, 4, [d, d, [mul(c, 0.98) for c in d], [mix(c, (238, 232, 226), 0.25) for c in d]])
    a = [(58, 48, 60), (76, 65, 76), (95, 83, 93), (112, 99, 107), (134, 119, 124)]
    C.mat("g%d" % ASH, 4, a, {5: lambda s, t: [(150, 60, 40), (190, 80, 44), (230, 110, 50), (255, 150, 70), (230, 110, 50),
                                                 (190, 80, 44), (150, 60, 40), (120, 56, 48)][t]})
    b = [(206, 178, 122), (226, 200, 142), (246, 226, 168), (252, 236, 186), (255, 246, 210)]
    C.mat("g%d" % BEACH, 4, [b, b, b, [mix(c, (236, 240, 246), 0.35) for c in b]])
    for m in (ASH, DESERT, BEACH):
        base = {ASH: [(70, 60, 58), (92, 80, 70), (120, 106, 88), (150, 134, 108)],
                DESERT: [(134, 128, 66), (160, 154, 80), (188, 180, 100), (214, 206, 130)],
                BEACH: [(150, 150, 84), (176, 176, 98), (200, 200, 118), (222, 222, 146)]}[m]
        C.mat("t%d" % m, 4, base + [mix(base[3], (255, 255, 230), 0.35)] * 8)
    C.mat("road", 4, [[(150, 112, 76), (184, 146, 100), (222, 188, 134), (234, 204, 152), (244, 220, 174), (202, 164, 114)],
                      [(150, 112, 74), (186, 148, 98), (226, 192, 134), (238, 208, 152), (248, 224, 174), (206, 168, 112)],
                      [(140, 100, 68), (172, 132, 90), (208, 170, 118), (222, 188, 136), (236, 206, 158), (188, 148, 102)],
                      [(150, 136, 130), (180, 166, 156), (214, 204, 194), (228, 220, 212), (243, 240, 236), (196, 184, 174)]])

    def paving(name, ramp):
        w = [mix(c, (226, 234, 244), 0.38) for c in ramp]
        C.mat(name, 4, [ramp, ramp, [mix(c, (214, 170, 110), 0.06) for c in ramp], w])
    paving("stone", [(118, 116, 132), (156, 154, 168), (190, 188, 200), (208, 207, 217), (228, 228, 236), (174, 172, 186)])
    paving("slate", [(110, 122, 154), (144, 158, 188), (178, 192, 216), (198, 210, 230), (222, 232, 246), (162, 176, 204)])
    paving("brick", [(132, 82, 70), (166, 108, 88), (200, 142, 114), (216, 162, 132), (234, 190, 160), (184, 126, 102)])
    paving("sandstone", [(166, 132, 88), (198, 164, 112), (226, 196, 142), (238, 212, 162), (249, 230, 188), (212, 180, 128)])
    soil = [(84, 56, 40), (106, 72, 50), (130, 90, 62), (150, 108, 74), (172, 130, 92)]
    C.mat("soil", 1, [soil, soil, soil, [mix(c, (226, 234, 242), 0.55) for c in soil]])
    ws = [mix(c, (226, 234, 242), 0.55) for c in soil]
    C.mat("crop", 1, [[(54, 120, 54), (84, 156, 66), (124, 190, 84), (170, 216, 110), soil[2], soil[2]],
                      [(60, 116, 44), (98, 150, 52), (140, 180, 64), (190, 208, 86), (236, 196, 70), (250, 226, 120)],
                      [(150, 104, 40), (190, 140, 48), (220, 172, 60), (240, 200, 84), (250, 222, 120), (255, 240, 170)],
                      [ws[1], ws[2], ws[2], ws[2], ws[2], ws[2]]])
    # water: deep, mid, shallow, edge; then 8 shimmer phases for each depth
    wt = [(38, 100, 196), (48, 122, 216), (72, 152, 232), (116, 192, 242)]
    ww = [mix(c, (120, 160, 200), 0.22) for c in wt]
    for d in range(3):
        base = [wt[d], wt[d], mix(wt[d], (60, 110, 170), 0.12), ww[d]]

        def shim(ph, d=d, base=base):
            def f(s, t):
                k = (ph - t) % FRAMES
                hi = mix(base[s], (236, 248, 255), (0.34, 0.42, 0.6)[d])
                return hi if k == 0 else mix(base[s], hi, 0.5) if k in (1, 7) else base[s]
            return f
        C.mat("water%d" % d, 4, [[base[s]] * 9 for s in range(4)], {1 + p: shim(p) for p in range(8)})
    foam = (240, 250, 255)
    edge = (130, 204, 244)
    C.mat("foam", 4, [[foam, edge, edge, edge, (188, 228, 250)]] * 4,
          {1: lambda s, t: foam if t in (0, 1, 2) else edge, 2: lambda s, t: foam if t in (3, 4) else edge,
           3: lambda s, t: foam if t in (5, 6) else mix(edge, wt[2], 0.5)})
    C.mat("fall", 4, [[(150, 206, 246)] * 8] * 4, {p: (lambda s, t, p=p: [(252, 254, 255), (226, 242, 254), (178, 220, 250), (140, 198, 244),
                                                                          (116, 182, 238), (140, 198, 244), (190, 226, 250), (240, 250, 255)][(p - t) % 8])
                                                          for p in range(8)})
    C.mat("pool", 4, [[(96, 176, 186), (124, 206, 208), (164, 228, 224), (214, 246, 240)]] * 4,
          {2: lambda s, t: (214, 246, 240) if t < 4 else (164, 228, 224), 3: lambda s, t: (164, 228, 224) if t < 4 else (232, 252, 248)})
    lv = [(176, 40, 24), (214, 64, 26), (242, 104, 34), (253, 150, 50), (255, 196, 84), (255, 232, 150), (253, 150, 50), (242, 104, 34)]
    C.mat("lava", 4, [[lv[p] for p in range(8)] + [(96, 34, 34), (60, 30, 40)]] * 4,
          {p: (lambda s, t, p=p: lv[(p + t) % 8]) for p in range(8)})

    def cliff(name, r):
        w = [mix(c, (214, 226, 240), 0.14) for c in r]
        C.mat(name, 4, [r, r, r, w])
    cliff("rock_brown", [(74, 46, 38), (104, 66, 48), (138, 90, 60), (170, 116, 76), (200, 146, 98), (226, 176, 124)])
    cliff("rock_grey", [(62, 66, 90), (88, 94, 120), (118, 126, 152), (148, 156, 180), (182, 190, 210), (214, 222, 236)])
    cliff("rock_sand", [(120, 78, 50), (154, 106, 64), (190, 138, 84), (216, 168, 106), (236, 196, 134), (250, 220, 164)])
    cliff("rock_ash", [(34, 28, 38), (50, 42, 52), (68, 58, 68), (88, 76, 84), (110, 96, 102), (136, 120, 124)])
    cliff("rock_rust", [(82, 46, 36), (116, 66, 44), (152, 92, 56), (184, 120, 72), (212, 150, 94), (236, 182, 122)])
    C.mat("plank", 4, [[(84, 54, 40), (116, 78, 52), (152, 106, 68), (178, 128, 84), (204, 156, 106), (226, 184, 134)]] * 3 +
          [[(110, 92, 90), (138, 116, 104), (170, 142, 122), (196, 172, 150), (222, 206, 190), (242, 238, 234)]])
    fl = [(255, 255, 255), (255, 214, 84), (250, 130, 160), (176, 140, 250), (255, 170, 80), (110, 170, 255)]
    for m in (SPRING, SUMMER, AUTUMN, CENTRE):
        g = GRASSES[m]
        # petals exist in spring and summer; in autumn few survive; in winter they are gone
        rows = []
        for s in range(4):
            if s == 0:
                rows.append(list(fl))
            elif s == 1:
                rows.append([fl[0], fl[1], g[1][2], fl[3], fl[4], g[1][3]])
            elif s == 2:
                rows.append([g[2][3], g[2][3], (222, 120, 80), g[2][2], (240, 170, 80), g[2][2]])
            else:
                rows.append([g[3][2]] * 6)
        two = [r + r for r in rows]
        an = {}
        for k in range(6):
            an[k] = lambda s, t, k=k, rows=rows, g=g: rows[s][k] if t < 4 else g[s][2]
            an[6 + k] = lambda s, t, k=k, rows=rows, g=g: rows[s][k] if t >= 4 else g[s][2]
        C.mat("fl%d" % m, QUARTER[m], two, an)
    C.mat("snowrock", 3, [(94, 104, 140), (128, 142, 178), (166, 182, 212), (206, 220, 240), (234, 242, 251), (255, 255, 255),
                          (52, 56, 82)])


def tpl(rows):
    return [(y, x, int(c)) for y, r in enumerate(rows) for x, c in enumerate(r) if c != "."]


TUFTS = [tpl(t) for t in (["3.3", "131", ".1."], [".3.", "313", ".1."], ["1.1", ".1."], ["33", "3."], ["11"], ["4"], ["1"],
                           [".4", "31", "1."], ["3..3", "1331", ".11."], ["0.0", "101"], ["33.", "133", ".11"])]


class Painter:
    def __init__(self, w, verbose=False):
        self.w = w
        self.C = Colours()
        make_materials(self.C)
        self.rng = np.random.default_rng(505)
        self.code = np.zeros((PH, PW), np.uint16)
        self.shadow = np.zeros((PH, PW), bool)
        self.by = np.arange(PH)[:, None]
        self.bx = np.arange(PW)[None, :]
        self.bayer = np.tile(BAYER, (PH // 4, PW // 4))
        self.n8 = pnoise(9, 1)
        self.n30 = pnoise(34, 2, 3)
        for step in ("ground", "tall_grass", "flowers", "roads", "soil", "water", "special", "cliffs", "bridges", "shadows",
                     "mountains", "trees", "apply_shadow"):
            t = time.time()
            getattr(self, step)()
            if verbose:
                print("  %-13s %.1f s" % (step, time.time() - t))

    # -- helpers -----------------------------------------------------------
    def smooth(self, tiles, sigma=4.5, amp=0.12):
        return blur(up(tiles), sigma) + self.n8 * amp > 0.5

    def scatter(self, gy, gx, seed, prob=1.0):
        """Jittered grid of stamp positions."""
        rng = np.random.default_rng(seed)
        ys, xs = np.mgrid[0:PH // gy, 0:PW // gx]
        ys = (ys * gy + rng.integers(0, gy, ys.shape)).ravel()
        xs = (xs * gx + rng.integers(0, gx, xs.shape)).ravel()
        k = rng.random(len(ys)) < prob
        return ys[k], xs[k], rng

    def stamp(self, sh, ys, xs, t, mask=None):
        for dy, dx, c in t:
            y, x = ys + dy, xs + dx
            ok = (y < PH) & (x < PW)
            y, x = y[ok], x[ok]
            if mask is not None:
                ok = mask[y, x]
                y, x = y[ok], x[ok]
            sh[y, x] = c

    def rim(self, m):
        """1-pixel inner edges: (any side, top side, bottom side)."""
        u = np.zeros_like(m)
        u[1:] = m[:-1]
        d = np.zeros_like(m)
        d[:-1] = m[1:]
        l = np.zeros_like(m)
        l[:, 1:] = m[:, :-1]
        r = np.zeros_like(m)
        r[:, :-1] = m[:, 1:]
        return m & ~(u & d & l & r), m & ~u, m & ~d

    # -- layers --------------------------------------------------------------
    def ground(self):
        w = self.w
        base = w.mat.copy()
        soft = np.isin(base, (SPRING, SUMMER, AUTUMN, CENTRE, MARSH, SNOW, DESERT, ASH, BEACH))
        und = np.where(soft, base, w.biome)
        und = np.where((base == WATER) & ~soft, 255, und)
        dry = und != 255
        idx = ndi.distance_transform_edt(~dry, return_indices=True)[1]
        self.under = und = und[idx[0], idx[1]]
        best = np.full((PH, PW), -9, np.float32)
        gm = np.zeros((PH, PW), np.uint8)
        for m in (SPRING, SUMMER, AUTUMN, CENTRE, MARSH):
            f = blur(up(und == m), 15) + self.bayer * 0.42
            f += 0.001 * m
            k = f > best
            best[k] = f[k]
            gm[k] = m
        for m, sig, amp in ((SNOW, 6, 0.16), (DESERT, 7, 0.2), (ASH, 7, 0.2), (BEACH, 5, 0.14)):
            f = blur(up(und == m), sig) + self.n8 * amp + self.bayer * 0.16
            gm[f > 0.5] = m
        self.gm = gm
        # light and dark patches with dithered borders, then tufts
        t = self.n30 + self.bayer * 0.22
        sh = np.full((PH, PW), 2, np.uint8)
        sh[t > 0.42] = 3
        sh[t < -0.5] = 1
        grassy = np.isin(gm, (SPRING, SUMMER, AUTUMN, CENTRE, MARSH))
        ys, xs, rng = self.scatter(9, 11, 6, 0.62)
        kind = rng.integers(0, len(TUFTS), len(ys))
        for k, tf in enumerate(TUFTS):
            self.stamp(sh, ys[kind == k], xs[kind == k], tf, grassy)
        snow = gm == SNOW
        sh[snow] = np.where(self.n30[snow] + self.bayer[snow] * 0.3 > 0.3, 3, np.where(self.n30[snow] + self.bayer[snow] * 0.3 < -0.42, 1, 2))
        ys, xs, rng = self.scatter(15, 17, 7, 0.5)
        kind = rng.integers(0, 4, len(ys))
        self.stamp(sh, ys[kind == 0], xs[kind == 0], tpl(["5"]), snow)
        self.stamp(sh, ys[kind == 1], xs[kind == 1], tpl(["6"]), snow)
        self.stamp(sh, ys[kind == 2], xs[kind == 2], tpl(["111", "..1"]), snow)
        self.stamp(sh, ys[kind == 3], xs[kind == 3], tpl([".44", "44."]), snow)
        # sand: wind ripples and grains
        sand = np.isin(gm, (DESERT, BEACH))
        rip = np.sin((self.by + 5 * np.sin(self.bx / 23.0 + self.n30 * 2.4) + self.n30 * 14) * 2 * np.pi / 11.0)
        s2 = np.full(sand.shape, 2, np.uint8)
        s2[(rip > 0.86) & (self.n30 > -0.2)] = 3
        s2[(rip < -0.93) & (self.n30 > 0.05)] = 1
        sh[sand] = s2[sand]
        ys, xs, rng = self.scatter(10, 13, 8, 0.5)
        kind = rng.integers(0, 4, len(ys))
        for k, tt in enumerate((["1"], ["4"], ["11"], ["34"])):
            self.stamp(sh, ys[kind == k], xs[kind == k], tpl(tt), sand)
        ash = gm == ASH
        ys, xs, rng = self.scatter(12, 14, 9, 0.7)
        kind = rng.integers(0, 6, len(ys))
        for k, tt in enumerate((["1"], ["3.", "13"], ["11.", ".01", "..0"], ["33", "11"], ["0..", ".00"], ["5"])):
            sel = kind == k if k != 5 else (kind == k) & (rng.random(len(ys)) < 0.35)
            self.stamp(sh, ys[sel], xs[sel], tpl(tt), ash)
        # darker, leaf-littered floor under the trees
        wood = blur(up(w.top == B.TREE), 7) > 0.42
        k = wood & (sh > 0) & ~sand & ~ash
        sh[k] = np.maximum(0, sh[k].astype(int) - 1)
        self.sh = sh
        ids = np.zeros(32, np.uint16)
        for m in (SPRING, SUMMER, AUTUMN, CENTRE, MARSH, SNOW, DESERT, ASH, BEACH):
            ids[m] = self.C["g%d" % m]
        self.ids = ids
        self.code = (ids[gm] * 16 + sh).astype(np.uint16)

    def tall_grass(self):
        """Dense blades in rows, one row every 8 pixels, tips catching the wind."""
        w = self.w
        m = self.smooth(w.top == GRASS, 3.2, 0.10)
        tid = np.zeros(32, np.uint16)
        for k in (SPRING, SUMMER, AUTUMN, CENTRE, MARSH, SNOW, DESERT, ASH, BEACH):
            tid[k] = self.C["t%d" % k]
        blade = ["...4....", "..34..4.", ".43.3.34", ".32.34.3", "32.4233.", "23.32323", "12312212", "11211121", "10110110"]
        gm = self.gm
        sh = np.full((PH, PW), 255, np.uint8)
        sh[m] = 0
        for row in range(0, PH // 8):
            y0 = row * 8 - 1
            off = (row % 2) * 4
            for dy, r in enumerate(blade):
                y = y0 + dy
                if not 0 <= y < PH:
                    continue
                pat = np.array([255 if c == "." else int(c) for c in r], np.uint8)
                line = np.tile(pat, PW // 8 + 1)[8 - off:8 - off + PW] if off else np.tile(pat, PW // 8)[:PW]
                k = m[y] & (line != 255)
                sh[y][k] = line[k]
        ph = (((self.bx + self.by // 2) // 14) % FRAMES).astype(np.uint8)
        tip = sh == 4
        sh = np.where(tip, 4 + ph, sh)
        k = sh != 255
        self.code[k] = (tid[gm] * 16 + sh)[k]
        self.tall = m

    def flowers(self):
        w = self.w
        t = up(w.top == FLOWER)
        ys, xs, rng = self.scatter(7, 8, 10, 0.62)
        ok = t[ys, xs] & (ys > 2) & (xs > 2) & (ys < PH - 4) & (xs < PW - 4)
        ys, xs = ys[ok], xs[ok]
        col = ((xs // 40 + ys // 34) % 6 + (rng.random(len(xs)) < 0.25)) % 6
        fid = np.zeros(32, np.uint16)
        for k in (SPRING, SUMMER, AUTUMN, CENTRE):
            fid[k] = self.C["fl%d" % k]
        gm = self.gm[ys, xs]
        ok = fid[gm] > 0
        ys, xs, col, gm = ys[ok], xs[ok], col[ok], gm[ok]
        b = fid[gm] * 16
        g = self.ids[gm] * 16
        for dy, dx in ((3, 0), (3, 1), (2, 1)):
            self.code[ys + dy, xs + dx] = g + 0
        # petals sway one pixel between the two halves of the animation
        for dy, dx in ((0, 0), (1, -1), (1, 1), (2, 0)):
            self.code[ys + dy, xs + dx] = b + col
            self.code[ys + dy, xs + dx + 1] = np.where((dy == 1) & (dx == -1), self.code[ys + dy, xs + dx + 1], b + 6 + col)
        self.code[ys + 1, xs] = b + 1

    def paved(self, tiles, name, pattern, sigma=2.6, amp=0.05, cond=None):
        m = self.smooth(tiles, sigma, amp)
        if cond is not None:
            m &= cond
        if not m.any():
            return m
        sh = pattern
        edge, top, bot = self.rim(m)
        in2 = self.rim(m & ~edge)[0]
        s = np.where(edge, 0, np.where(in2, 4, sh)).astype(np.uint16)
        self.code[m] = (self.C[name] * 16 + s)[m]
        return m

    def blocks(self, bw, bh, seed, round_=False):
        """Staggered paving stones: joint dark, top-left light, stones vary in tone."""
        row = self.by // bh
        x = self.bx + (row % 2) * (bw // 2)
        col = x // bw
        h = ((row * 7349 + col * 9151 + seed) * 2654435761 >> 7) % 100
        s = np.where(h < 18, 5, np.where(h > 82, 3, 2)).astype(np.uint8)
        fy, fx = self.by % bh, x % bw
        s = np.where((fy == 1) | (fx == 1), np.where(s == 5, 2, np.minimum(4, s + 1)), s)
        s = np.where((fy == 0) | (fx == 0), 1, s)
        if round_:
            s = np.where(((fy == 1) | (fy == bh - 1)) & ((fx == 1) | (fx == bw - 1)), 1, s)
        return s

    def roads(self):
        w = self.w
        m = self.smooth((w.mat == ROAD) | (w.top == BRIDGE) & w.road, 5.0, 0.13)
        sh = np.full((PH, PW), 2, np.uint8)
        t = self.n30 + self.bayer * 0.3
        sh[t > 0.35] = 3
        sh[t < -0.55] = 5
        ys, xs, rng = self.scatter(9, 10, 12, 0.6)
        kind = rng.integers(0, 6, len(ys))
        for k, tt in enumerate((["1"], ["4"], ["55", ".1"], ["33", "3."], ["44", "11"], ["1.", ".5"])):
            self.stamp(sh, ys[kind == k], xs[kind == k], tpl(tt))
        edge, top, bot = self.rim(m)
        e2, t2, b2 = self.rim(m & ~edge)
        sh[e2] = 1
        sh[t2] = 1
        sh[edge] = 0
        self.code[m] = (self.C["road"] * 16 + sh)[m]
        self.road_px = m
        self.paved(w.mat == STONE, "stone", self.blocks(12, 8, 1, True))
        self.paved(w.mat == SLATE, "slate", self.blocks(16, 12, 2))
        self.paved(w.mat == BRICK, "brick", self.blocks(10, 5, 3))
        self.paved(w.mat == SANDSTONE, "sandstone", self.blocks(18, 11, 4), 4, 0.12)
        d = np.hypot(self.bx - (B.R.SUNSTAGE[0] + 0.5) * A, (self.by - (B.R.SUNSTAGE[1] + 0.5) * A) * 1.35)
        ring = (d < 8.6 * A) & (self.code // 16 == self.C["sandstone"])
        k = (d // 11).astype(int)
        f = d % 11
        s = np.where(f < 1.6, 0, np.where(f < 3.2, 4, np.where(k % 2 == 0, 2, 3)))
        s = np.where(d < 3.2 * A, np.where((np.abs(f - 5) < 1) & (d > 30), 5, 3), s)
        self.code[ring] = (self.C["sandstone"] * 16 + s)[ring]
        d = np.hypot(self.bx - (B.R.HARVEST[0] + 0.5) * A, (self.by - (B.R.HARVEST[1] + 0.5) * A) * 1.2)
        k = (d < 2.4 * A) & (np.abs(d % 9 - 4) < 0.9) | (np.abs(d - 5.6 * A) < 1.2)
        self.code[k] = self.C["stone"] * 16 + 1

    def soil(self):
        w = self.w
        m = self.smooth(w.mat == SOIL, 2.2, 0.05)
        fy = self.by % 8
        s = np.where(fy < 2, 0, np.where(fy == 2, 1, np.where(fy == 5, 4, np.where(fy == 4, 3, 2))))
        s = np.where((self.bx * 7 + self.by * 13) % 23 == 0, 1, s)
        s = np.broadcast_to(s, (PH, PW)).copy()
        s[self.rim(m)[0]] = 0
        self.code[m] = (self.C["soil"] * 16 + s)[m].astype(np.uint16)
        ys, xs = np.where(w.top == CROP)
        art = [["..55..", ".5445.", ".4334.", "..32..", ".2132.", "..11.."], [".5..5.", "545.54", ".4.44.", ".32.3.", ".2132.", "..10.."]]
        for y, x in zip(ys, xs):
            for j in range(2):
                for i in range(2):
                    a = art[(x + y + i + j) % 2]
                    for dy, r in enumerate(a):
                        for dx, c in enumerate(r):
                            if c != ".":
                                self.code[y * A + j * 8 + dy - 1, x * A + i * 8 + dx + 1] = self.C["crop"] * 16 + int(c)

    def water(self):
        w = self.w
        wet = w.mat == WATER
        f = blur(up(wet), 4.6) + self.n8 * 0.10
        m = f > 0.5
        crisp = up(np.isin(w.top, (BRIDGE,)) | w.street | (w.top == B.BUILD))
        m &= ~(crisp & ~up(wet))
        self.water_px = m
        d = ndi.distance_transform_edt(m)
        depth = np.where(d > 46 + self.n30 * 16, 0, np.where(d > 17 + self.n30 * 6, 1, 2))
        dith = (self.bayer > 0.2)
        depth = np.where((d > 12) & (depth == 2) & dith & (d > 14 + self.n30 * 6), 1, depth)
        ids = np.array([self.C["water0"], self.C["water1"], self.C["water2"]], np.uint16)
        code = ids[depth] * 16
        # shimmer: short dashes whose light runs along them
        rng = np.random.default_rng(13)
        ys, xs = np.mgrid[0:PH // 9, 0:PW // 26]
        o = rng.integers(0, 26, ys.shape)
        y0 = (ys * 9 + rng.integers(0, 9, ys.shape)).ravel()
        x0 = (xs * 26 + o).ravel()
        ln = rng.integers(5, 13, len(y0))
        ph = rng.integers(0, 8, len(y0))
        for i in range(13):
            k = (i < ln) & (x0 + i < PW) & (y0 < PH)
            yy, xx = y0[k], x0[k] + i
            code[yy, xx] = ids[depth[yy, xx]] * 16 + 1 + (ph[k] + i // 2) % 8
            k2 = k & (i > 1) & (i < ln - 3) & (y0 + 1 < PH)
            yy, xx = y0[k2] + 1, x0[k2] + i
            code[yy, xx] = ids[depth[yy, xx]] * 16 + 1 + (ph[k2] + i // 2 + 5) % 8
        fo = self.C["foam"] * 16
        code = np.where(d <= 1.5, fo, np.where(d <= 3, fo + 1, np.where(d <= 4.3, fo + 2, np.where(d <= 5.6, fo + 3, code))))
        self.code[m] = code[m].astype(np.uint16)
        # the far bank shows a strip of earth above the water line
        bank = np.zeros((PH, PW), np.uint8)
        land = ~m
        run = np.zeros((PH, PW), np.uint8)
        for k in range(1, 6):
            run[k:] = np.where((run[k:] == 0) & m[k:] & land[:-k], k, run[k:])
        rock = self.rock_of()
        up_beach = up(np.isin(self.under, (BEACH,)))
        b = (run > 0) & ~up_beach
        s = np.array([0, 4, 3, 2, 1, 0], np.uint8)[run]
        s = np.where((self.bx * 5 + (self.by // 3) * 11) % 13 < 2, np.maximum(0, s.astype(int) - 1), s)
        self.code[b] = (rock * 16 + s)[b].astype(np.uint16)
        k = (run == 5) & ~up_beach
        dn = np.roll(k, 1, 0)
        self.code[dn & m] = fo
        # wet sand
        near = ndi.distance_transform_edt(~m)
        k = (self.gm == BEACH) & ~m & (near < 5.5 + self.n8 * 2)
        self.code[k] = self.ids[BEACH] * 16 + 1
        k &= near < 2
        self.code[k] = self.ids[BEACH] * 16 + 0
        # waterfalls where a brook meets a cliff
        fall = up((w.top == FACE) & (w.mat == WATER))
        self.code[fall] = (self.C["fall"] * 16 + ((self.by // 2 + (self.bx * 5 // 3) % 5) % 8))[fall].astype(np.uint16)

    def rock_of(self):
        t = np.zeros(32, np.uint16)
        for m in range(32):
            t[m] = self.C["rock_brown"]
        t[SNOW] = self.C["rock_grey"]
        t[DESERT] = self.C["rock_sand"]
        t[ASH] = self.C["rock_ash"]
        t[AUTUMN] = self.C["rock_rust"]
        t[BEACH] = self.C["rock_brown"]
        return t[up(self.under)]

    def special(self):
        w = self.w
        m = self.smooth(w.mat == LAVA, 4.5, 0.12)
        d = ndi.distance_transform_edt(m)
        flow = self.n8 * 3.2 + self.n30 * 6 + self.by / 9.0
        s = (np.floor(flow) % 8).astype(np.uint8)
        s = np.where(d < 1.6, 9, np.where(d < 3.2, 8, s))
        self.code[m] = (self.C["lava"] * 16 + s)[m]
        self.lava_px = m
        m = self.smooth(w.mat == POOL, 3.6, 0.06)
        d = ndi.distance_transform_edt(m)
        h = (self.bx // 5 * 31 + self.by // 3 * 17) % 11
        s = np.where(h == 0, 2, np.where(h == 5, 3, 1))
        s = np.where(d < 2, 0, s)
        self.code[m] = (self.C["pool"] * 16 + s)[m]
        o = ndi.binary_dilation(m, iterations=5) & ~m
        d2 = ndi.distance_transform_edt(~m)
        peb = ((self.bx // 6 * 13 + self.by // 5 * 29) % 5)
        s = np.where((self.bx % 6 == 0) | (self.by % 5 == 0), 1, np.where(peb < 2, 4, 3))
        s = np.where(d2 > 4.1, 0, s)
        self.code[o] = (self.C["rock_grey"] * 16 + s)[o].astype(np.uint16)

    def cliffs(self):
        """South faces of terraces and sea cliffs, plus the rims on the other sides."""
        w = self.w
        face = (w.top == FACE) & (w.mat != WATER)
        sea = w.cliff_coast & (w.top != BRIDGE) & (w.mat == WATER)
        allf = face | sea
        px = up(allf)
        # rounded ends
        px &= blur(px, 2.2) > 0.36
        self.face_px = px
        rock = self.rock_of()
        # offset below the top edge and above the foot
        v = np.zeros((PH, PW), np.int16)
        run = np.zeros(PW, np.int16)
        for y in range(PH):
            run = np.where(px[y], run + 1, 0)
            v[y] = run
        foot = np.zeros((PH, PW), np.int16)
        run = np.zeros(PW, np.int16)
        for y in range(PH - 1, -1, -1):
            run = np.where(px[y], run + 1, 0)
            foot[y] = run
        rng = np.random.default_rng(21)
        colw = rng.integers(0, 6, PW + 8)
        jit = np.repeat(rng.integers(-1, 2, PW // 5 + 2), 5)[:PW]
        c2 = (self.bx + jit[None, :] * (v // 5)) // 4
        tone = ((c2 * 7349 ^ (v // 9) * 911) % 7)
        s = np.array([2, 3, 2, 1, 3, 4, 2], np.uint8)[np.clip(tone, 0, 6)]
        crack = ((self.bx + jit[None, :] * (v // 4)) % 9 == 0) | ((v % 9 == 0) & ((c2 * 31 + v // 9) % 3 == 0))
        s = np.where(crack, np.maximum(0, s.astype(int) - 2), s)
        s = np.where(v <= 2, 5, np.where(v == 3, 1, s))
        s = np.where(foot <= 2, 0, np.where(foot <= 4, np.minimum(s, 1), s))
        self.code[px] = (rock * 16 + s)[px].astype(np.uint16)
        # grass hangs over the top edge
        top = (v == 1)
        ys, xs = np.where(top)
        ln = (rng.integers(0, 4, PW)[xs] + rng.integers(0, 2, len(xs)))
        gsrc = self.gm
        for k in range(0, 5):
            sel = (k < ln + 1) & (ys + k < PH)
            y, x = ys[sel] + k, xs[sel]
            m = gsrc[np.maximum(0, ys[sel] - 2), x]
            ok = np.isin(m, (SPRING, SUMMER, AUTUMN, CENTRE, MARSH, SNOW))
            y, x, m, l2 = y[ok], x[ok], m[ok], ln[sel][ok]
            self.code[y, x] = self.ids[m] * 16 + np.where(k == l2, 0, np.where(k == 0, 3, 1))
        # foam at the foot of sea cliffs
        seaf = up(sea)
        k = np.zeros((PH, PW), bool)
        k[1:] = seaf[:-1] & px[:-1] & ~px[1:]
        k &= self.water_px | up(w.sea)
        fo = self.C["foam"] * 16
        ys, xs = np.where(k)
        for j, c in enumerate((fo, fo + 1, fo + 2, fo + 3)):
            ok = ys + j < PH
            self.code[ys[ok] + j, xs[ok]] = c
        # rims: a light line inside, a dark line outside where the ground drops to the north, east or west
        hg = up(w.hgt.astype(np.int16))
        solidface = px
        for dy, dx in ((-1, 0), (0, 1), (0, -1)):
            nb = np.roll(np.roll(hg, -dy, 0), -dx, 1)
            drop = (hg > nb) & ~solidface & ~self.water_px
            nf = np.roll(np.roll(px, -dy, 0), -dx, 1)
            drop &= ~nf
            drop &= ~up(w.top == STAIRS)
            for k, c in ((0, 1), (1, 4), (2, 3)):
                q = np.roll(np.roll(drop, dy * k * -1, 0), dx * k * -1, 1) if k else drop
                q = q & (hg > 1) & ~solidface
                self.code[q] = (rock * 16 + c)[q].astype(np.uint16)
            out = np.roll(np.roll(drop, dy, 0), dx, 1) & ~solidface
            self.code[out] = (rock * 16)[out].astype(np.uint16)
            if dx == 1:
                for k in range(2, 6):
                    self.shadow |= np.roll(drop, k, 1) & (np.roll(hg, k, 1) > hg)
        # stairs
        st = up(w.top == STAIRS)
        fy = self.by % 4
        s = np.where(fy == 0, 4, np.where(fy == 1, 3, np.where(fy == 2, 2, 0)))
        s = np.broadcast_to(s, (PH, PW)).copy()
        l = np.roll(st, 1, 1)
        r = np.roll(st, -1, 1)
        s[st & (~l | ~r)] = 1
        self.code[st] = (rock * 16 + s)[st].astype(np.uint16)
        # shadow at the foot of the faces
        below = np.zeros((PH, PW), bool)
        for k in range(1, 6):
            below[k:] |= px[:-k] & ~px[k:]
        self.shadow |= below & ~self.water_px & ~st

    def bridges(self):
        w = self.w
        br = w.top == BRIDGE
        b = up(br)
        l, r = up(np.roll(br, 1, 1)), up(np.roll(br, -1, 1))
        wetv = up(np.roll(w.mat == WATER, 1, 0) | np.roll(w.mat == WATER, -1, 0))
        # planks run across the walking direction
        lab, n = ndi.label(br)
        for i, sl in enumerate(ndi.find_objects(lab)):
            m = lab[sl] == i + 1
            hh, ww = m.shape
            horiz = ww >= hh
            ps = np.s_[sl[0].start * A:sl[0].stop * A, sl[1].start * A:sl[1].stop * A]
            pm = up(m)
            yy, xx = np.mgrid[0:hh * A, 0:ww * A]
            t = xx if horiz else yy
            o = yy if horiz else xx
            q = t // 5
            s = np.where(t % 5 == 0, 1, np.where((q * 37) % 5 == 0, 4, np.where((q * 37) % 5 == 1, 2, 3)))
            s = np.where((o * 7 + q * 13) % 29 == 0, 1, s)
            e = ~ndi.binary_erosion(np.pad(pm, 1), iterations=1)[1:-1, 1:-1] & pm
            e2 = ~ndi.binary_erosion(np.pad(pm, 3), iterations=3)[3:-3, 3:-3] & pm
            s = np.where(e2, 5, s)
            s = np.where(e, 0, s)
            c = self.code[ps]
            c[pm] = (self.C["plank"] * 16 + s)[pm]
            # posts and shadow on the water
            sh = np.zeros_like(pm)
            y0, x0 = ps[0].stop, ps[1].start
            dn = np.roll(np.pad(pm, ((0, 6), (0, 0))), 5, 0)
            tgt = self.shadow[ps[0].start:ps[0].stop + 6, ps[1]]
            tgt |= dn[:tgt.shape[0]] & ~np.pad(pm, ((0, 6), (0, 0)))[:tgt.shape[0]]

    def shadows(self):
        """Soft ground shadows of buildings (light comes from the upper left)."""
        w = self.w
        R = B.R
        rects = []
        for key, p in R.PLACES.items():
            ox, oy = p["o"]
            rects += [(ox + b[0], oy + b[1]) + R.SIZES[b[2]] for b in p["b"] if b[2] not in ("bigtent",)]
        rects += [(v[1], v[2]) + R.SIZES[v[0]] for k, v in R.LONE.items() if v[0] not in ("shipwreck",)]
        for x, y, bw, bh in rects:
            X, Y = x * A, y * A
            for k in range(0, bh * A - 4):
                xs = (x + bw) * A
                ln = min(9, 2 + k // 3)
                self.shadow[Y + 6 + k, xs:xs + ln] = True
            self.shadow[(y + bh) * A:(y + bh) * A + 3, X + 1:X + bw * A + 6] = True

    # -- mountains -----------------------------------------------------------
    def peak_tpl(self, w, h, seed, snow=True, crater=False):
        """One mountain: lit left flank, dark right flank, snow cap with a ragged lower edge."""
        rng = np.random.default_rng(seed)
        out = np.full((h, w), 255, np.uint8)
        apex = w * rng.uniform(0.44, 0.54)
        ridge = apex
        jl = jr = 0.0
        cap = h * rng.uniform(0.46, 0.6)
        zig = np.repeat(rng.integers(-7, 8, w // 4 + 2), 4)[:w]
        tex = rng.integers(0, 100, (h // 3 + 2, w // 3 + 2))
        for y in range(h):
            t = (y + 1) / h
            prof = t ** 0.92
            jl = 0.8 * jl + rng.uniform(-1.3, 1.3)
            jr = 0.8 * jr + rng.uniform(-1.3, 1.3)
            x0 = int(max(0, apex - apex * prof + jl))
            x1 = int(min(w - 1, apex + (w - 1 - apex) * prof + jr))
            ridge += rng.uniform(-1.2, 1.7)
            ridge = min(max(ridge, x0 + 2), x1 - 1)
            for x in range(x0, x1 + 1):
                left = x < ridge
                d = tex[y // 3][(x + y // 2) // 3 % tex.shape[1]]
                if left:
                    s = 3 if d < 62 else (2 if d < 88 else 4)
                    if (x - y // 2) % 13 == 0:
                        s = 2
                else:
                    s = 1 if d < 66 else (0 if d < 84 else 2)
                    if (x + y // 2) % 11 == 0:
                        s = 0
                if snow and y < cap + zig[x] * (0.35 + 0.65 * t):
                    s = (5 if d < 80 else 4) if left else (3 if d < 70 else 2)
                out[y, x] = s
            out[y, x0] = 6
            out[y, x1] = 6
        for x in range(w):
            col = np.where(out[:, x] != 255)[0]
            if len(col):
                out[col[0], x] = 6
        return out

    def mountains(self):
        w = self.w
        P = (w.top == PEAK) & ~w.cone
        base = self.C["snowrock"] * 16
        fill = up(P)
        # rough rock between the peaks
        t = ((self.bx // 5 * 7919 ^ self.by // 4 * 7349) % 9)
        s = np.where(t < 2, 1, np.where(t > 6, 3, 2))
        s = np.where(self.n30 > 0.1, np.minimum(5, s + 2), s)
        self.code[fill] = (base + s)[fill].astype(np.uint16)
        tpls = []
        rng = np.random.default_rng(77)
        for i in range(10):
            ww = int(rng.integers(4, 8))
            hh = int(rng.integers(max(3, ww - 1), ww + 2))
            tpls.append((ww, hh, self.peak_tpl(ww * A, hh * A, 700 + i)))
        spots = []
        for y in range(H):
            for x in range(-2, W):
                h = (x * 73856093 ^ y * 19349663) % 1000
                if h < 190:
                    tw, th, tp = tpls[(x * 31 + y * 17) % len(tpls)]
                    x1, y1 = x + tw, y - th + 1
                    if x < 0 or x1 > W or y1 < 0:
                        continue
                    reg = P[y1:y + 1, x:x1]
                    if reg.mean() > 0.93 and P[y, x:x1].all() and P[max(0, y1 - 1), x + 1:x1 - 1].all():
                        spots.append((y, x, tw, th, tp))
        spots.sort(key=lambda q: q[0])
        for y, x, tw, th, tp in spots:
            px = np.s_[(y - th + 1) * A:(y + 1) * A, x * A:(x + tw) * A]
            k = tp != 255
            c = self.code[px]
            c[k] = base + tp[k]
        self.peaks = len(spots)
        # foot of the range: snow drifts up against the rock
        e = self.rim(fill)[2]
        for k in range(1, 5):
            self.shadow |= np.roll(e, k, 0) & ~fill
        self.volcano()

    def volcano(self):
        w = self.w
        cone = w.cone
        if not cone.any():
            return
        (vx, vy), _ = B.R.VOLCANO
        cx, base_y = (vx + 0.5) * A, 0
        ys, xs = np.where(cone)
        y1 = (ys.max() + 1) * A
        x0, x1 = xs.min() * A, (xs.max() + 1) * A
        top_y = (vy - 11.5) * A
        fill = up(cone)
        rng = np.random.default_rng(88)
        px = self.bx - cx
        t = np.clip((self.by - top_y) / (y1 - top_y), 0, 1)
        half = (0.24 + 0.80 * t ** 0.85) * (x1 - x0) / 2
        jag = np.repeat(rng.integers(-4, 5, PH // 4 + 1), 4)[:PH][:, None]
        body = (np.abs(px + jag * 0.6) < half) & (self.by >= top_y) & (self.by < y1 - np.abs(px) * 0.10)
        rock = self.C["rock_ash"] * 16
        u = px / np.maximum(half, 1)
        rid = np.sin(u * 9 + self.n8 * 1.2 + t * 2.0)
        s = np.where(u < -0.35, 4, np.where(u < 0.15, 3, np.where(u < 0.6, 2, 1)))
        s = np.where(rid > 0.72, np.minimum(5, s + 1), np.where(rid < -0.72, np.maximum(0, s - 1), s))
        s = np.where(((self.bx // 3 + self.by // 2 * 3) * 7919 % 17) == 0, np.maximum(0, s - 1), s)
        full = body | fill
        self.code[full] = (rock + s)[full].astype(np.uint16)
        e = self.rim(full)[0]
        self.code[e] = rock
        # crater with glowing lava, and streams down the flanks
        rx, ry = 0.24 * (x1 - x0) / 2, 11
        q = (px / rx) ** 2 + ((self.by - top_y - 5) / ry) ** 2
        lav = self.C["lava"] * 16
        flow = (np.floor(self.by / 6.0 + self.n8 * 2) % 8).astype(np.uint16)
        self.code[q < 1.25] = rock + 5
        self.code[q < 1.0] = rock + 0
        self.code[q < 0.72] = (lav + flow)[q < 0.72]
        for off, amp, ph, wd in ((-0.05, 14, 0.0, 6.0), (0.35, 22, 1.4, 5.0), (-0.45, 18, 2.6, 4.0)):
            line = px - (off * half + np.sin(t * 7 + ph) * amp * t)
            m = (np.abs(line) < wd * (0.7 + 0.6 * t)) & (self.by > top_y + 6) & body & (t < (0.96, 0.8, 0.62)[int(ph)] if ph < 3 else True)
            self.code[m] = (lav + flow)[m]
            e = (np.abs(line) < wd * (0.7 + 0.6 * t) + 1.6) & ~m & body & (self.by > top_y + 8) & (t < 0.97)
            self.code[e & (self.code // 16 != self.C["lava"])] = lav + 8
        self.cone_box = (x0, int(top_y), x1, y1)

    # -- trees ----------------------------------------------------------------
    def trees(self):
        """Trees nobody can walk behind are painted into the ground; the rest stay sprites."""
        w = self.w
        walk = ~w.solid() | (w.mat == WATER)
        dyn = []
        n = 0
        for o in sorted((o for o in w.objs if o[0].startswith("tree:")), key=lambda o: (o[2], o[1])):
            kind, x, y, var = o[0][5:], o[1], o[2], o[3]
            if kind == "auto":
                kind = "pine" if w.biome[y, x] == SNOW else "oak"
            cx, cy = x * A + 8, y * A + 14
            rr = 11 if kind not in ("cactus", "dead", "palm") else 6
            ey, ex = np.ogrid[-4:5, -rr:rr + 5]
            m = ((ex - 1) / rr) ** 2 + (ey / 4.0) ** 2 <= 1
            sl = np.s_[max(0, cy - 4):cy + 5, max(0, cx - rr):cx + rr + 5]
            t = self.shadow[sl]
            t |= m[:t.shape[0], :t.shape[1]]
            box = walk[max(0, y - 3):y, max(0, x - 1):x + 2]
            if box.any():
                dyn.append((kind, x, y, var))
                continue
            n += 1
            idx, pal, (tw, th), (ox, oy) = flora_art.tree_set(kind, var)
            q = QUARTER.get(int(self.under[y, x]), 4)
            codes = np.array([0] + [self.C.code(q, p) for p in pal], np.uint16)
            a = codes[np.frombuffer(idx, np.uint8).reshape(th, tw)]
            y0, x0 = cy + oy, cx + ox
            sy, sx = max(0, -y0), max(0, -x0)
            c = self.code[y0 + sy:y0 + th, x0 + sx:x0 + tw]
            a = a[sy:sy + c.shape[0], sx:sx + c.shape[1]]
            c[a > 0] = a[a > 0]
            s = self.shadow[y0 + sy:y0 + th, x0 + sx:x0 + tw]
            s[a > 0] = False
        self.dyn_trees = dyn
        self.static_trees = n

    def apply_shadow(self):
        """Shadowed pixels get their own darker codes."""
        k = self.shadow & (self.code > 0)
        vals = np.unique(self.code[k])
        lut = np.arange(65536, dtype=np.uint16)
        for v in vals:
            q, cols, an = self.C.info[int(v)]
            if int(v) >= 4096:
                continue
            c2 = [mul(c, 0.74) for c in cols]
            n = self.C.extra
            self.C.extra += 1
            self.C.info[n] = (q, c2, [[mul(c, 0.74) for c in row] for row in an] if an else None)
            lut[v] = n
        self.code[k] = lut[self.code[k]]

    # ------------------------------------------------------------------
    def rgb(self, season=0, frame=0, seasons=None, box=None):
        """Preview picture."""
        sv = seasons or [season] * 5
        n = max(self.C.info) + 1
        lut = np.zeros((n, 3), np.uint8)
        for c, (q, cols, an) in self.C.info.items():
            s = 3 if q == 3 and seasons is None else sv[q]
            lut[c] = an[s][frame] if an else cols[s]
        code = self.code if box is None else self.code[box[1]:box[3], box[0]:box[2]]
        return lut[code]
