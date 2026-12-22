"""Third stage of the world builder: paints every pixel of the land, 32 per tile.

The picture is made of codes: material * 16 + shade. A colour table gives each code one colour per season, and
animated codes (water, lava, wind in the grass) one colour per animation frame. The game shows the ground as
8-bit surfaces, so changing seasons and moving water are just palette changes. The land is painted in windows with
a margin; everything random depends on world coordinates only, so the windows fit together and can be painted in
parallel. Build time only (numpy, scipy).
"""
import math
import time

import numpy as np
from scipy import ndimage as ndi

import flora_art
import hd
import world_build as B
from world_build import (ROAD, STONE, SLATE, BRICK, SANDSTONE, SOIL, POOL, GRASS, FLOWER, FACE, STAIRS, BRIDGE, CROP, PEAK)
from world_terrain import (H, W, SPRING, SUMMER, AUTUMN, SNOW, DESERT, ASH, MARSH, CENTRE, BEACH, WATER, LAVA)

A = 32
PH, PW = H * A, W * A
FRAMES = 8
MARGIN = 7
QUARTER = {SPRING: 0, SUMMER: 1, AUTUMN: 2, SNOW: 3, CENTRE: 4, DESERT: 4, ASH: 4, MARSH: 0, BEACH: 4}    # 4 follows the calendar
GREEN = (SPRING, SUMMER, AUTUMN, CENTRE, MARSH)
F = np.float32


def up(m):
    return np.repeat(np.repeat(m, A, 0), A, 1)


def blur(m, s):
    """Two box passes: close to a gaussian of the same width and much faster."""
    k = max(3, int(round(s * 2.45)) | 1)
    return ndi.uniform_filter(ndi.uniform_filter(m.astype(F), k, mode="nearest"), k, mode="nearest")


_grids = {}
_ground = {}


def grid(scale, seed, octaves=2, step=8):
    """Coarse noise for the whole land, one value per 8 pixels."""
    key = (scale, seed, octaves, step)
    if key not in _grids:
        _grids[key] = B.noise(scale / step, seed, octaves, (PH // step + 3, PW // step + 3)).astype(F)
    return _grids[key]


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], F) / 16 - 0.47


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
        return self.names[name]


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
        C.mat("fs%d" % m, QUARTER[m], [r + [g[s][0], g[s][1]] for s, r in enumerate(rows)])
    C.mat("snowrock", 3, [(94, 104, 140), (128, 142, 178), (166, 182, 212), (206, 220, 240), (234, 242, 251), (255, 255, 255),
                          (52, 56, 82)])


def tpl(rows):
    return [(y, x, int(c)) for y, r in enumerate(rows) for x, c in enumerate(r) if c != "."]


TUFTS = [tpl(t) for t in (
    ["...3...", "3..3..3", ".3.3.3.", ".13331.", "..111.."], [".3....", "..3..3", "3.3.3.", ".3331.", "..11.."], ["1...1", ".1.1.", "..1.."], ["33", "3."], ["..3", ".33"],
    ["4.", "34"], [".33.", "3443", ".33.", "..1."], ["...4", "..3.", ".3..", "13..", "1..."], ["1..1..", ".1.1.1", "..11.."], ["4....", ".3...", "..3.3", "..33.", "..1.."], ["11"], ["1", "1"],
    ["..3..", "3.3..", ".33.3", ".1331", "..11."], ["1.."], [".4..4", "3.33.", ".331.", "..1.."])]
CROPS = [tpl(t) for t in (
    [".....55.....", "....5445....", "..3.5445.3..", ".343.44.343.", "..343443.3..", "...3433433..", "....2332....", ".3...22...3.", ".233.22.332.", "..2332332...", "....1221....", ".....11....."],
    ["...5....5...", "..545..545..", "..545..545..", "...44..44...", ".3..4334..3.", ".343.33.343.", "..334334433.", "....3333....", ".2...22..2..", ".223.22.322.", "...222222...", ".....11.....",])]
FLOWERS = [tpl(t) for t in ([".22.", "2112", "2112", ".22."], [".2.2.", "22122", ".111.", "22122", ".2.2."], ["2.2", ".1.", "2.2"], [".2.", "212", ".2."], ["22.", "212", ".22"])]


class Slice:
    """The part of the world that a window needs, with its own tile coordinates."""

    def __init__(self, w, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        s = np.s_[y0:y1, x0:x1]
        for k in ("mat", "top", "biome", "hgt", "land", "sea", "fresh", "road", "street", "cone", "cliff_coast", "under"):
            setattr(self, k, getattr(w, k)[s])


def prepare(w):
    """Global helpers that every window shares."""
    base = w.mat
    soft = np.isin(base, GREEN + (SNOW, DESERT, ASH, BEACH))
    und = np.where(soft, base, w.biome)
    und = np.where((base == WATER) & ~soft, 255, und)
    idx = ndi.distance_transform_edt(und == 255, return_indices=True)[1]
    w.under = und[idx[0], idx[1]]
    w.walk = ~w.solid() | (w.mat == WATER)
    p = (w.top == PEAK)
    w.peak_d = ndi.distance_transform_edt(p).astype(F)
    for a in ((18, 1), (68, 2, 3), (150, 5, 2), (34, 6, 3), (120, 7, 2)):
        grid(*a)
    return w


class Painter:
    def __init__(self, w, win=None, verbose=False):
        """win: tiles (x0, y0, x1, y1) without the margin."""
        win = win or (0, 0, W, H)
        self.win = win
        X0, Y0, X1, Y1 = max(0, win[0] - MARGIN), max(0, win[1] - MARGIN), min(W, win[2] + MARGIN), min(H, win[3] + MARGIN)
        self.world = w
        self.w = Slice(w, X0, Y0, X1, Y1)
        self.X0, self.Y0 = X0 * A, Y0 * A
        self.h, self.wd = (Y1 - Y0) * A, (X1 - X0) * A
        self.C = Colours()
        make_materials(self.C)
        self.shadow = np.zeros((self.h, self.wd), bool)
        self.by = (np.arange(self.h) + self.Y0)[:, None].astype(np.int32)
        self.bx = (np.arange(self.wd) + self.X0)[None, :].astype(np.int32)
        self.bayer = np.tile(BAYER, (self.h // 4, self.wd // 4))
        self.n8 = self.noise(18, 1)
        self.n30 = self.noise(68, 2, 3)
        self.hash = (((self.bx * 73856093) ^ (self.by * 19349663)).astype(np.uint32) * np.uint32(2654435761) >> np.uint32(16)).astype(np.uint16) % 1000
        for step in ("ground", "tall_grass", "flowers", "roads", "soil", "water", "special", "cliffs", "bridges", "shadows", "mountains", "props", "joined", "trees", "apply_shadow"):
            t = time.time()
            getattr(self, step)()
            if verbose:
                print("  %-13s %.1f s" % (step, time.time() - t))

    # -- helpers -----------------------------------------------------------
    def noise(self, scale, seed, octaves=2, step=8):
        g = grid(scale, seed, octaves, step)
        y, x = (np.arange(self.h) + self.Y0) / step, (np.arange(self.wd) + self.X0) / step
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = (y - yi).astype(F)[:, None], (x - xi).astype(F)[None, :]
        r0, r1 = g[yi], g[yi + 1]
        a = r0[:, xi] * (1 - fx) + r0[:, xi + 1] * fx
        b = r1[:, xi] * (1 - fx) + r1[:, xi + 1] * fx
        return a * (1 - fy) + b * fy

    def smooth(self, tiles, sigma=9.0, amp=0.12):
        return blur(up(tiles), sigma) + self.n8 * amp > 0.5

    def scatter(self, gy, gx, seed, prob=1.0):
        """Jittered grid of stamp positions (window pixels) and one random number for each."""
        gy0, gx0 = max(0, self.Y0 // gy - 1), max(0, self.X0 // gx - 1)
        ys, xs = np.mgrid[gy0:(self.Y0 + self.h) // gy + 1, gx0:(self.X0 + self.wd) // gx + 1]
        a = (ys * 7919 + xs * 104729 + seed * 1299709).astype(np.uint32) * np.uint32(2654435761)
        a ^= a >> np.uint32(15)
        a = a * np.uint32(2246822519)
        a ^= a >> np.uint32(13)
        y = ys * gy + (a % np.uint32(gy)).astype(int) - self.Y0
        x = xs * gx + ((a >> np.uint32(8)) % np.uint32(gx)).astype(int) - self.X0
        r = ((a >> np.uint32(12)) % np.uint32(4096)).astype(int)
        k = (r / 4096.0 < prob) & (y >= 0) & (x >= 0) & (y < self.h) & (x < self.wd)
        r2 = ((a >> np.uint32(3)) ^ (a >> np.uint32(19))) % np.uint32(9973)
        return y[k], x[k], r2[k].astype(int)

    def stamp(self, sh, ys, xs, t, mask=None):
        for dy, dx, c in t:
            y, x = ys + dy, xs + dx
            ok = (y < self.h) & (x < self.wd)
            y, x = y[ok], x[ok]
            if mask is not None:
                ok = mask[y, x]
                y, x = y[ok], x[ok]
            sh[y, x] = c

    @staticmethod
    def rim(m, n=1):
        """Pixels of m within n pixels of its border."""
        a = m.copy()
        for _ in range(n):
            b = a.copy()
            b[1:] &= a[:-1]
            b[:-1] &= a[1:]
            b[:, 1:] &= a[:, :-1]
            b[:, :-1] &= a[:, 1:]
            a = b
        return m & ~a

    def put(self, code, sh, k):
        c = np.asarray(code, np.int32) * 16 + np.asarray(sh, np.int32)
        self.code[k] = np.broadcast_to(c, k.shape)[k] if c.ndim else c

    def paste(self, a, x0, y0, codes):
        """Index picture onto the ground (window pixels); 0 is clear."""
        h, w = a.shape
        sy, sx = max(0, -y0), max(0, -x0)
        ey, ex = min(h, self.h - y0), min(w, self.wd - x0)
        if sy >= ey or sx >= ex:
            return
        a = a[sy:ey, sx:ex]
        k = a > 0
        self.code[y0 + sy:y0 + ey, x0 + sx:x0 + ex][k] = codes[a[k]]
        self.shadow[y0 + sy:y0 + ey, x0 + sx:x0 + ex][k] = False

    def ellipse_shadow(self, cx, cy, rx, ry):
        x0, x1, y0, y1 = max(0, int(cx - rx)), min(self.wd, int(cx + rx) + 1), max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)
        if x0 < x1 and y0 < y1:
            yy, xx = np.ogrid[y0:y1, x0:x1]
            self.shadow[y0:y1, x0:x1] |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1

    # -- layers --------------------------------------------------------------
    def ground(self):
        w = self.w
        und = w.under
        best = np.full((self.h, self.wd), -9, F)
        gm = np.zeros((self.h, self.wd), np.uint8)
        here = set(np.unique(und))
        for m in GREEN:
            if m not in here:
                continue
            f = blur(up(und == m), 30) + self.bayer * 0.42 + 0.001 * m
            k = f > best
            best[k] = f[k]
            gm[k] = m
        for m, sig, amp in ((SNOW, 12, 0.16), (DESERT, 14, 0.2), (ASH, 14, 0.2), (BEACH, 10, 0.14)):
            if m in here:
                f = blur(up(und == m), sig) + self.n8 * amp + self.bayer * 0.16
                gm[(f > 0.5) | (best < -1) & (up(und == m))] = m
        self.gm = gm
        t = self.n30 + self.bayer * 0.26
        sh = np.full((self.h, self.wd), 2, np.uint8)
        sh[t > 0.40] = 3
        sh[t < -0.46] = 1
        grassy = np.isin(gm, GREEN)
        for seed, prob in ((6, 0.8), (61, 0.45)):
            ys, xs, r = self.scatter(15, 17, seed, prob)
            kind = r % len(TUFTS)
            for k, tf in enumerate(TUFTS):
                self.stamp(sh, ys[kind == k], xs[kind == k], tf, grassy)
        snow = gm == SNOW
        if snow.any():
            t = self.n30[snow] + self.bayer[snow] * 0.3
            sh[snow] = np.where(t > 0.3, 3, np.where(t < -0.42, 1, 2))
            ys, xs, r = self.scatter(22, 24, 7, 0.6)
            for k, tt in enumerate((["5"], ["6"], ["1111.", "...11"], ["..444", "444.."], ["1.", ".1"], [".4.", "454", ".4."], ["33333", ".33.."], ["111"])):
                self.stamp(sh, ys[r % 8 == k], xs[r % 8 == k], tpl(tt), snow)
        sand = np.isin(gm, (DESERT, BEACH))
        if sand.any():
            rip = np.sin((self.by + 9 * np.sin(self.bx / 44.0 + self.n30 * 2.4) + self.n30 * 26) * 2 * np.pi / 19.0)
            s2 = np.full(sand.shape, 2, np.uint8)
            s2[(rip > 0.82) & (self.n30 > -0.25)] = 3
            s2[(rip > 0.965) & (self.n30 > 0.1)] = 4
            s2[(rip < -0.92) & (self.n30 > 0.0)] = 1
            s2 = np.where((self.hash < 14), 1, np.where(self.hash > 984, 4, s2))
            sh[sand] = s2[sand]
            ys, xs, r = self.scatter(26, 28, 8, 0.5)
            for k, tt in enumerate((["1"], [".4.", "443", ".1."], ["111", "..1"], ["344", ".33"], [".33", "1.."])):
                self.stamp(sh, ys[r % 5 == k], xs[r % 5 == k], tpl(tt), sand)
        ash = gm == ASH
        if ash.any():
            sh[ash] = np.where(self.hash < 25, 1, np.where(self.hash > 975, 3, sh))[ash]
            ys, xs, r = self.scatter(20, 24, 9, 0.75)
            for k, tt in enumerate((["11", ".1"], [".333.", "33321", "13211", ".111."], ["11....", ".011..", "...01.", "....10"], ["3333", "2211"], ["0...", ".00.", "...0", "...0"], ["5.", ".5"], ["33.", "431", ".1."])):
                sel = (r % 7 == k) & ((k != 5) | (r % 3 == 0))
                self.stamp(sh, ys[sel], xs[sel], tpl(tt), ash)
        wood = blur(up(w.top == B.TREE), 14) + self.bayer * 0.1 > 0.42
        k = wood & (sh > 0) & ~sand & ~ash & (sh < 5)
        sh[k] -= 1
        ids = np.zeros(32, np.int32)
        for m in GREEN + (SNOW, DESERT, ASH, BEACH):
            ids[m] = self.C["g%d" % m]
        self.ids = ids
        self.code = (ids[gm] * 16 + sh).astype(np.int32)

    def blades(self):
        """Four strips of tall grass, 96 pixels wide and seamless."""
        if not hasattr(Painter, "_strips"):
            rng = np.random.default_rng(31)
            out = []
            for _ in range(4):
                a = np.full((26, 96), 255, np.uint8)
                order = list(range(34))
                rng.shuffle(order)
                for i in order:
                    x0 = i * 96 / 34 + rng.uniform(-1, 1)
                    hh = int(rng.integers(13, 25))
                    lean = rng.uniform(-5, 5)
                    for j in range(hh):
                        t = j / hh
                        x = x0 + lean * t ** 1.6
                        y = 25 - j
                        tone = 1 if t < 0.28 else 2 if t < 0.62 else 3 if t < 0.86 else 4
                        a[y, int(x) % 96] = tone
                        if t < 0.6:
                            a[y, int(x + 1) % 96] = max(0, tone - 1)
                out.append(a)
            Painter._strips = out
        return Painter._strips

    def tall_grass(self):
        """Dense blades in rows, tips catching the wind."""
        w = self.w
        m = self.smooth(w.top == GRASS, 8.6, 0.16)
        self.tall = m
        if not m.any():
            return
        tid = np.zeros(32, np.int32)
        for k in GREEN + (SNOW, DESERT, ASH, BEACH):
            tid[k] = self.C["t%d" % k]
        sh = np.full((self.h, self.wd), 255, np.uint8)
        sh[m] = 0
        strips = self.blades()
        for row in range(self.Y0 // 11, (self.Y0 + self.h) // 11 + 3):
            yb = row * 11 - self.Y0                     # ground line of this row
            if not 0 <= yb < self.h:
                continue
            cols = m[yb]
            if not cols.any():
                continue
            st = strips[row % 4]
            xs = (self.bx[0] + (row * 37) % 96) % 96
            for j in range(26):
                y = yb - 25 + j
                if 0 <= y < self.h:
                    line = st[j][xs]
                    k = cols & (line != 255)
                    sh[y][k] = line[k]
        ph = (((self.bx + self.by * 0.55 + self.n30 * 26).astype(np.int32) // 24) % FRAMES).astype(np.uint8)
        sh = np.where(sh == 4, 4 + ph, sh)
        k = sh != 255
        self.code[k] = (tid[self.gm] * 16 + sh)[k]

    def flowers(self):
        t = up(self.w.top == FLOWER)
        if not t.any():
            return
        ys, xs, r = self.scatter(10, 11, 10, 0.72)
        ok = t[ys, xs] & (ys > 4) & (xs > 4) & (ys < self.h - 12) & (xs < self.wd - 8)
        ys, xs, r = ys[ok], xs[ok], r[ok]
        col = (((xs + self.X0) // 80 + (ys + self.Y0) // 68) % 6 + (r % 4 == 0)) % 6
        fid, sid = np.zeros(32, np.int32), np.zeros(32, np.int32)
        for k in (SPRING, SUMMER, AUTUMN, CENTRE):
            fid[k], sid[k] = self.C["fl%d" % k], self.C["fs%d" % k]
        gm = self.gm[ys, xs]
        ok = fid[gm] > 0
        ys, xs, col, gm, r = ys[ok], xs[ok], col[ok], gm[ok], r[ok]
        f, st = fid[gm] * 16, sid[gm] * 16
        for dy, dx in ((4, 2), (5, 2), (6, 1), (7, 1), (6, 3), (5, 4)):              # stem and two leaves
            self.code[ys + dy, xs + dx] = st + (6 if dx == 2 else 7)
        for v, art in enumerate(FLOWERS):
            q = r // 7 % len(FLOWERS) == v
            y, x, c, ff, ss = ys[q], xs[q], col[q], f[q], st[q]
            cells = {(a, b): k for a, b, k in art}
            for (a, b), k in cells.items():                                          # the head sways one pixel to the right and back
                if (a, b - 1) in cells and cells[a, b - 1] == k:
                    self.code[y + a, x + b] = ss + (1 if k == 1 else c)
                else:
                    self.code[y + a, x + b] = ff + (1 if k == 1 else c)
            for (a, b), k in cells.items():
                if (a, b + 1) not in cells:
                    self.code[y + a, x + b + 1] = ff + 6 + (1 if k == 1 else c)

    def blocks(self, bw, bh, seed, joint=1, wob=0.0):
        """Staggered paving stones: dark joints, lit upper left edges, stones vary in tone."""
        by, bx = self.by, self.bx
        if wob:
            by = by + (self.n8 * wob).astype(np.int32)
            bx = bx + (self.noise(34, 6, 3) * wob).astype(np.int32)
        row = by // bh
        x = bx + (row % 2) * (bw // 2)
        col = x // bw
        h = ((row * 7349 + col * 9151 + seed) * 48271 >> 5) % 100
        s = np.where(h < 20, 5, np.where(h > 80, 3, 2)).astype(np.int8)
        fy, fx = by % bh, x % bw
        lit = (fy == joint) | (fx == joint)
        dark = (fy == bh - 1) | (fx == bw - 1)
        s = np.where(lit, np.where(s == 5, 2, np.minimum(4, s + 1)), np.where(dark, np.where(s == 3, 2, 5), s))
        s = np.where(self.hash < 22, np.where(s == 5, 1, 5), np.where(self.hash > 985, 4, s))
        corner = ((fy <= joint) | (fy >= bh - 1)) & ((fx <= joint) | (fx >= bw - 1))
        return np.where((fy < joint) | (fx < joint) | corner, 1, s)

    def paved(self, tiles, name, pattern, sigma=5.2, amp=0.05):
        if not tiles.any():
            return
        m = self.smooth(tiles, sigma, amp)
        s = pattern()
        s = np.where(self.rim(m, 2), 0, np.where(self.rim(m, 4), 4, s))
        self.put(self.C[name], s, m)

    def fringe(self, m, seed, n=60):
        """Blades of grass leaning over the edge of a path."""
        e = self.rim(m, 1)
        ys, xs = np.where(e)
        h = ((ys + self.Y0) * 48611 + (xs + self.X0) * 22193 + seed) % 1009
        k = h < n
        ys, xs, h = ys[k], xs[k], h[k]
        ok = np.isin(self.gm[ys, xs], GREEN) & (ys > 6) & (xs > 6) & (ys < self.h - 8) & (xs < self.wd - 8)
        ys, xs, h = ys[ok], xs[ok], h[ok]
        for v, t in enumerate((["3...3", ".3.3.", ".232.", "..1.."], ["..3.", "3.3.", ".32.", ".11."], [".4..", "..3.3", "3.33.", ".221."])):
            q = h % 3 == v
            for dy, dx, c in tpl(t):
                y, x = ys[q] + dy - 2, xs[q] + dx - 2
                self.code[y, x] = self.ids[self.gm[y, x]] * 16 + c

    def roads(self):
        w = self.w
        m = self.smooth((w.mat == ROAD) | (w.top == BRIDGE) & w.road, 10.0, 0.13)
        self.road_px = m
        if m.any():
            sh = np.full((self.h, self.wd), 2, np.uint8)
            t = self.n30 + self.bayer * 0.3
            sh[t > 0.35] = 3
            sh[t < -0.5] = 5
            sh = np.where(self.hash < 18, 5, np.where(self.hash > 982, 4, sh)).astype(np.uint8)
            ys, xs, r = self.scatter(15, 17, 12, 0.7)
            for k, tt in enumerate((["1"], [".44.", "4432", ".11."], ["55..", ".551", "...1"], ["333", ".33"], ["44", "31"], ["1..", ".55"], [".443.", "44332", "43321", ".111."], ["5555"])):
                self.stamp(sh, ys[r % 8 == k], xs[r % 8 == k], tpl(tt))
            deep = blur(m, 5) + self.bayer * 0.16 < 0.80
            sh[deep] = np.where(sh[deep] == 3, 2, np.where(sh[deep] == 2, 5, sh[deep]))
            sh[self.rim(m, 3)] = 1
            sh[self.rim(m, 1)] = 0
            self.put(self.C["road"], sh, m)
            self.fringe(m, 1)
        self.paved(w.mat == STONE, "stone", lambda: self.blocks(24, 16, 1, 2, 1.6))
        self.paved(w.mat == SLATE, "slate", lambda: self.blocks(32, 22, 2))
        self.paved(w.mat == BRICK, "brick", lambda: self.blocks(20, 10, 3))
        self.paved(w.mat == SANDSTONE, "sandstone", lambda: self.blocks(36, 22, 4, 1, 1.0), 8, 0.12)
        R = B.R
        cx, cy = (R.SUNSTAGE[0] + 0.5) * A, (R.SUNSTAGE[1] + 0.5) * A
        if self.X0 - 400 < cx < self.X0 + self.wd + 400 and self.Y0 - 400 < cy < self.Y0 + self.h + 400:
            d = np.hypot(self.bx - cx, (self.by - cy) * 1.35)
            ring = (d < 8.6 * A) & (self.code // 16 == self.C["sandstone"])
            k = (d // 22).astype(int)
            f = d % 22
            an = np.arctan2((self.by - cy) * 1.35, self.bx - cx)
            seat = ((an * d / 30).astype(int) * 7 + k) % 5
            s = np.where(f < 2, 0, np.where(f < 5, 4, np.where(f > 19, 1, np.where(k % 2 == 0, np.where(seat < 2, 5, 2), 3))))
            s = np.where(d < 3.2 * A, np.where((np.abs(f - 10) < 1.4) & (d > 50), 5, np.where(self.hash < 30, 2, 3)), s)
            self.put(self.C["sandstone"], s, ring)
        cx, cy = (R.HARVEST[0] + 0.5) * A, (R.HARVEST[1] + 0.5) * A
        if self.X0 - 300 < cx < self.X0 + self.wd + 300 and self.Y0 - 300 < cy < self.Y0 + self.h + 300:
            d = np.hypot(self.bx - cx, (self.by - cy) * 1.2)
            k = (d < 2.4 * A) & (np.abs(d % 18 - 8) < 1.4) | (np.abs(d - 5.6 * A) < 2.0)
            self.code[k] = self.C["stone"] * 16 + 1

    def soil(self):
        w = self.w
        if not (w.mat == SOIL).any():
            return
        m = self.smooth(w.mat == SOIL, 4.4, 0.05)
        fy = self.by % 16
        s = np.where(fy < 3, 0, np.where(fy < 5, 1, np.where((fy > 7) & (fy < 11), 4, np.where(fy < 13, 3, 2))))
        s = np.where(self.hash < 60, np.maximum(0, s - 1), np.where(self.hash > 960, np.minimum(4, s + 1), s))
        s[self.rim(m, 2)] = 0
        self.put(self.C["soil"], s, m)
        ys, xs = np.where(w.top == CROP)
        c0 = self.C["crop"] * 16
        for y, x in zip(ys, xs):
            for j in range(2):
                for i in range(2):
                    Y, X = y * A + j * 16 - 1, x * A + i * 16 + 2
                    if 0 <= Y < self.h - 14 and X < self.wd - 14:
                        for dy, dx, c in CROPS[(x + y + i + j) % 2]:
                            self.code[Y + dy, X + dx] = c0 + c

    def water(self):
        w = self.w
        wet = w.mat == WATER
        if not wet.any():
            self.water_px = np.zeros((self.h, self.wd), bool)
            return
        f = blur(up(wet), 9.2) + self.n8 * 0.10
        m = f > 0.5
        crisp = up((w.top == BRIDGE) | w.street | (w.top == B.BUILD))
        m &= ~(crisp & ~up(wet))
        self.water_px = m
        d = ndi.distance_transform_edt(m).astype(F)
        depth = np.where(d > 92 + self.n30 * 32 + self.bayer * 16, 0, np.where(d > 34 + self.n30 * 12 + self.bayer * 12, 1, 2)).astype(np.uint8)
        ids = np.array([self.C["water0"], self.C["water1"], self.C["water2"]], np.int32) * 16
        code = ids[depth]
        ys, xs, r = self.scatter(15, 46, 13)
        ln, ph = 9 + r % 17, r // 17 % 8
        for i in range(26):                      # dashes whose light runs along them
            for row, a, b, q in ((0, 0, 0, 0), (1, 3, 5, 5), (2, 9, 12, 2)):
                k = (i >= a) & (i < ln - b) & (xs + i < self.wd) & (ys + row < self.h)
                yy, xx = ys[k] + row, xs[k] + i
                code[yy, xx] = ids[depth[yy, xx]] + 1 + (ph[k] + i // 3 + q) % 8
        fo = self.C["foam"] * 16
        wob = d + self.n8 * 1.5
        code = np.where(d <= 2.2, fo, np.where(wob <= 5, fo + 1, np.where(wob <= 8, fo + 2, np.where(wob <= 11, fo + 3, code))))
        self.code[m] = code[m]
        # the far bank shows a strip of earth above the water line
        run = np.zeros((self.h, self.wd), np.uint8)
        land = ~m
        for k in range(1, 11):
            run[k:] = np.where((run[k:] == 0) & m[k:] & land[:-k], k, run[k:])
        rock = self.rock_of()
        beach = np.zeros_like(m)
        beach[10:] = np.isin(self.gm[:-10], (BEACH,))
        b = (run > 0) & ~beach
        s = np.array([0, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0], np.uint8)[run]
        s = np.where((self.bx + (self.by // 5) * 11) % 23 < 3, np.maximum(0, s.astype(int) - 2), s)
        self.put(rock, s, b)
        k = (run == 10) & ~beach
        dn = np.zeros_like(k)
        dn[1:] = k[:-1]
        dn[2:] |= k[:-2]
        self.code[dn & m] = fo
        near = ndi.distance_transform_edt(~m)
        k = (self.gm == BEACH) & ~m & (near < 11 + self.n8 * 4)
        self.code[k] = self.ids[BEACH] * 16 + 1
        self.code[k & (near < 4)] = self.ids[BEACH] * 16

    def rock_of(self):
        t = np.full(32, self.C["rock_brown"], np.int32)
        t[SNOW], t[DESERT], t[ASH], t[AUTUMN] = self.C["rock_grey"], self.C["rock_sand"], self.C["rock_ash"], self.C["rock_rust"]
        return t[up(self.w.under)]

    def special(self):
        w = self.w
        self.lava_px = np.zeros((self.h, self.wd), bool)
        if (w.mat == LAVA).any():
            m = self.smooth(w.mat == LAVA, 9, 0.12)
            d = ndi.distance_transform_edt(m)
            flow = self.n8 * 2.6 + self.n30 * 6 + self.by / 18.0
            s = (np.floor(flow) % 8).astype(np.uint8)
            s = np.where(d < 3, 9, np.where(d < 6, 8, s))
            self.put(self.C["lava"], s, m)
            self.lava_px = m
        if (w.mat == POOL).any():
            m = self.smooth(w.mat == POOL, 7.2, 0.06)
            d = ndi.distance_transform_edt(m)
            h = (self.bx // 9 * 31 + self.by // 4 * 17) % 13
            s = np.where(h == 0, 2, np.where(h == 5, 3, 1))
            self.put(self.C["pool"], np.where(d < 4, 0, s), m)
            d2 = ndi.distance_transform_edt(~m)
            o = (d2 > 0) & (d2 < 11)
            peb = ((self.bx // 12 * 13 + self.by // 10 * 29) % 5)
            s = np.where((self.bx % 12 < 1) | (self.by % 10 < 1), 0, np.where((self.bx % 12 < 3) | (self.by % 10 < 3), 5, np.where(peb < 2, 4, 3)))
            self.put(self.C["rock_grey"], np.where(d2 > 9, 0, s), o)

    @staticmethod
    def runs(px):
        """Distance below the upper end of every vertical run."""
        v = np.zeros(px.shape, np.int32)
        run = np.zeros(px.shape[1], np.int32)
        for y in range(px.shape[0]):
            run = np.where(px[y], run + 1, 0)
            v[y] = run
        return v

    def rock_tex(self, sx=1.0, sy=1.0):
        t = hd.TEX["rock"]
        return t[(self.by * sy).astype(np.int32) % hd.T, (self.bx * sx).astype(np.int32) % hd.T]

    @staticmethod
    def shift(a, dy, dx):
        """a moved by (dy, dx), zero outside."""
        o = np.zeros_like(a)
        h, wd = a.shape
        o[max(0, dy):h + min(0, dy), max(0, dx):wd + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):wd + min(0, -dx)]
        return o

    def skirt(self, m, high, side=0.26):
        """The wall below the edge of m: how far down it each pixel is (0 = none) and which way it faces."""
        k = np.zeros(m.shape, np.int16)
        face = np.zeros(m.shape, np.int8)
        for i in range(1, high + 1):
            for s, f in ((0, 0), (-1, -1), (1, 1)):
                d = int(round(side * i))
                if s and not d:
                    continue
                q = self.shift(m, i, s * d) & ~m & (k == 0)
                k[q] = i
                face[q] = f
        return k, face

    def cliffs(self):
        """Terraces: smooth outlines with a wall below them; sea cliffs; stairs."""
        w = self.w
        st_t = w.top == STAIRS
        coast = w.cliff_coast & (w.top != BRIDGE)
        rock = self.rock_of()
        wall = np.zeros((self.h, self.wd), np.int16)        # position on the wall
        high = np.ones((self.h, self.wd), np.int16)
        side = np.zeros((self.h, self.wd), np.int8)
        tops = []
        D = 30
        extra = None
        for lv in range(int(w.hgt.max()), 1, -1):
            t = w.hgt >= lv
            if not t.any():
                continue
            m = self.smooth(t, 9.5, 0.16)
            if extra is not None:
                m |= extra
            k, f = self.skirt(m, D)
            q = k > 0
            wall[q], side[q], high[q] = k[q], f[q], D
            extra = m | q
            tops.append((m, k, f))
        if coast.any():                                    # the land stands high above the sea
            near = blur(up(ndi.binary_dilation(coast)), 8) > 0.5
            k, f = self.skirt(~self.water_px, 26, 0.12)
            q = (k > 0) & near & self.water_px & (wall == 0)
            wall[q], side[q], high[q] = k[q], f[q], 26
            sea_wall = q
        else:
            sea_wall = np.zeros_like(self.water_px)
        px = wall > 0
        if not px.any() and not st_t.any():
            return
        v = wall / high
        t = 2.6 + self.rock_tex(1.0, 0.8) * 0.9 + 1.1 * (0.5 - v) + self.n30 * 0.4
        t = np.where(side < 0, t + 0.5, np.where(side > 0, t - 0.95, t))
        s = np.clip(np.rint(t), 0, 4).astype(np.int32)
        s = np.where(wall <= 2, 5, np.where(wall == 3, 1, s))
        s = np.where((side > 0) & (wall <= 2), 4, s)
        ends = px & ~self.shift(px, -1, 0) & ~self.shift(px, -2, 0)
        for i in range(1, 6):                              # rubble line at the foot
            e = self.shift(ends, -i, 0) & px
            s = np.where(e, np.minimum(s, 1), s)
        s = np.where(ends | (px & ~self.shift(px, -1, 0)), 0, s)
        s = np.where(px & ~self.shift(px, 0, 1) & (wall > 3), 0, np.where(px & ~self.shift(px, 0, -1) & (wall > 3), 0, s))
        self.put(rock, s, px)
        # a river falls over the edge where the terrace carries water
        falls = (w.top == FACE) & (w.mat == WATER)
        if falls.any():
            above = np.zeros_like(falls)
            above[1:] = (w.mat[:-1] == WATER)
            falls &= above
            fall = up(ndi.binary_dilation(falls, np.ones((3, 1)))) & px & self.water_px & ~sea_wall
            if fall.any():
                wide = self.smooth(falls, 5, 0.0)
                fall &= self.shift(wide, 0, 0) | self.shift(wide, -8, 0) | self.shift(wide, 8, 0)
                self.put(self.C["fall"], (self.by // 4 + (self.bx * 3 // 5) % 7 + self.bx // 11) % 8, fall)
                foam = np.zeros_like(fall)
                for i in range(1, 9):
                    foam |= self.shift(fall, i, 0)
                foam &= ~fall & self.water_px & ~px
                self.code[foam & (self.hash < 700)] = self.C["foam"] * 16 + 1
        hang = px & (wall == 1) & (side == 0)
        ys, xs = np.where(hang)
        hh = ((xs + self.X0) * 7919 + (xs + self.X0) // 3 * 104729) % 97
        ln = 2 + hh % 7 + (hh % 5 == 0) * 3
        for k in range(0, 13):                             # grass hangs over the edge
            sel = (k <= ln) & (ys + k < self.h)
            y, x = ys[sel] + k, xs[sel]
            m = self.gm[np.maximum(0, ys[sel] - 4), x]
            ok = np.isin(m, GREEN + (SNOW,)) & px[y, x]
            y, x, m, l2 = y[ok], x[ok], m[ok], ln[sel][ok]
            self.code[y, x] = self.ids[m] * 16 + np.where(k >= l2 - 1, 0, np.where(k < 2, 3, np.where((x + self.X0) % 3 == 0, 2, 1)))
        fo = self.C["foam"] * 16
        ys, xs = np.where(self.shift(sea_wall, 1, 0) & ~px & self.water_px)
        for j, c in enumerate((fo, fo, fo + 1, fo + 1, fo + 2, fo + 2, fo + 3, fo + 3)):
            ok = ys + j < self.h
            y, x = ys[ok] + j, xs[ok]
            q = self.water_px[y, x] & ~px[y, x]
            self.code[y[q], x[q]] = c
        # the edge of the terrace itself: a stony rim behind and at the sides
        for m, k, f in tops:
            m2 = m & ~px & ~self.water_px
            open_n = m2 & ~self.shift(m, 1, 0)
            for j, c in enumerate((0, 5, 4, 2)):
                self.put(rock, c, self.shift(open_n, j, 0) & m2)
            for dx, cs in ((1, (0, 5, 4)), (-1, (0, 4, 1))):
                e = m2 & ~self.shift(m, 0, dx)
                for j, c in enumerate(cs):
                    self.put(rock, c, self.shift(e, 0, dx * j) & m2)
        # stairs replace the wall
        if st_t.any():
            stair = up(st_t)
            zone_ = stair.copy()
            for i in range(1, 15):
                zone_ |= (self.shift(stair, i, 0) | self.shift(stair, -i, 0)) & px
            fy = self.by % 8
            s = np.where(fy < 1, 5, np.where(fy < 4, 4, np.where(fy < 5, 3, np.where(fy < 7, 1, 0))))
            s = np.where(self.hash < 40, np.maximum(0, s - 1), s)
            l, r = ~self.shift(zone_, 0, 5), ~self.shift(zone_, 0, -5)
            s = np.where(l | r, np.where(self.shift(zone_, 0, 2) & self.shift(zone_, 0, -2), 4, 1), s)
            self.put(rock, s, zone_)
            px = px & ~zone_
        below = np.zeros_like(px)
        for k in range(1, 11):
            below |= self.shift(px, k, 0)
        for k in range(1, 9):
            below |= self.shift(px & (side > 0), 0, k)
        self.shadow |= below & ~px & ~self.water_px & ~up(st_t)
        self.wall_px = px

    def bridges(self):
        w = self.w
        br = w.top == BRIDGE
        lab, n = ndi.label(br)
        for i, sl in enumerate(ndi.find_objects(lab)):
            m = lab[sl] == i + 1
            hh, ww = m.shape
            horiz = ww >= hh
            ps = np.s_[sl[0].start * A:sl[0].stop * A, sl[1].start * A:sl[1].stop * A]
            pm = up(m)
            yy, xx = self.by[ps[0]] + 0 * self.bx[:, ps[1]], self.bx[:, ps[1]] + 0 * self.by[ps[0]]
            t, o = (xx, yy) if horiz else (yy, xx)
            q = t // 10
            s = np.where(t % 10 < 1, 0, np.where(t % 10 == 1, 4, np.where((q * 37) % 5 == 1, 2, 3)))
            grain = ((o // 13 + q * 5) % 4 == 0) & (t % 10 == 4 + q % 4)
            s = np.where(grain, np.maximum(1, s - 1), s)
            s = np.where(((o % 32 == 6) | (o % 32 == 26)) & (np.abs(t % 10 - 5) < 1), 1, s)
            e6 = ~ndi.binary_erosion(np.pad(pm, 6), iterations=6)[6:-6, 6:-6] & pm
            e4 = ~ndi.binary_erosion(np.pad(pm, 4), iterations=4)[4:-4, 4:-4] & pm
            e1 = ~ndi.binary_erosion(np.pad(pm, 1), iterations=1)[1:-1, 1:-1] & pm
            s = np.where(e6, 1, s)
            s = np.where(e4, np.where((t // 24) % 2 == 0, 5, 4), s)
            s = np.where(e1, 0, s)
            c = self.code[ps]
            c[pm] = (self.C["plank"] * 16 + s)[pm]
            tgt = self.shadow[ps[0].start:ps[0].stop + 12, ps[1]]
            pad = np.pad(pm, ((0, 12), (0, 0)))
            dn = np.zeros_like(pad)
            dn[10:] = pad[:-10]
            tgt |= (dn & ~pad)[:tgt.shape[0]]

    def shadows(self):
        """Ground shadows of buildings (light comes from the upper left)."""
        R = B.R
        rects = []
        for key, p in R.PLACES.items():
            ox, oy = p["o"]
            rects += [(ox + b[0], oy + b[1]) + R.SIZES[b[2]] for b in p["b"] if b[2] not in ("bigtent",)]
        rects += [(v[1], v[2]) + R.SIZES[v[0]] for k, v in R.LONE.items() if v[0] not in ("shipwreck",)]
        for x, y, bw, bh in rects:
            X, Y = x * A - self.X0, y * A - self.Y0
            if X > self.wd + 64 or Y > self.h + 64 or X + bw * A < -64 or Y + bh * A < -64:
                continue

            def fill(y0, y1, x0, x1):
                self.shadow[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
            for k in range(0, bh * A - 8):
                fill(Y + 12 + k, Y + 13 + k, X + bw * A, X + bw * A + min(20, 4 + k // 3))
            fill(Y + bh * A, Y + bh * A + 6, X + 2, X + bw * A + 12)

    # -- mountains -----------------------------------------------------------
    def relief(self, hgt, tone, top_only, base):
        """Seen from the south and above: every point moves up by its height; nearer rows cover farther ones."""
        h, wd = hgt.shape
        out = np.full((h, wd), -1, np.int32)
        depth = np.full((h, wd), -1, np.int32)
        cols = np.arange(wd)
        ty = np.arange(h)[:, None] - np.rint(hgt).astype(np.int32)
        for y in range(h):
            on = top_only[y]
            if not on.any():
                continue
            c = cols[on]
            a = ty[y, c]
            b = ty[y + 1, c] if y + 1 < h else a + 1
            n = np.clip(b - a, 1, 40)
            for k in range(int(n.max())):
                q = k < n
                yy = a[q] + k
                ok = (yy >= 0) & (yy < h)
                out[yy[ok], c[q][ok]] = tone[y, c[q][ok]]
                depth[yy[ok], c[q][ok]] = y
        return out, depth

    def mountains(self):
        w = self.w
        P = (w.top == PEAK) & ~w.cone
        if P.any():
            fill = (blur(up(P), 19) + self.n8 * 0.20 + self.noise(34, 6, 3) * 0.10 > 0.5) & (blur(up(P), 5) > 0.12)
            d = ndi.distance_transform_edt(fill).astype(F)
            n1 = self.noise(150, 5, 2)
            n2 = self.noise(68, 2, 3)
            n3 = self.noise(34, 6, 3)
            ridge = 1 - np.abs(n1) * 1.7
            ridge2 = 1 - np.abs(n2 + n3 * 0.35) * 1.5
            hh = np.minimum(d, 190) ** 0.86 * (0.52 + 0.55 * np.clip(ridge, -0.4, 1) + 0.24 * np.clip(ridge2, -0.5, 1))
            hh = np.minimum(np.maximum(hh + n3 * np.minimum(d, 40) * 0.10, 0), d * 0.95 + 4)
            hh = ndi.gaussian_filter(hh, 1.2)
            gy, gx = np.gradient(hh)
            nz = 1.0
            nn = np.sqrt(gx * gx + gy * gy + nz)
            light = (gx * 0.62 + gy * 0.50 + 0.62) / nn         # light from the upper left
            t = 2.5 + (light - 0.55) * 4.2 + self.bayer * 0.5 + n3 * 0.5
            steep = np.sqrt(gx * gx + gy * gy)
            snow = hh + n3 * 26 - steep * 14 > 52
            tone = np.where(snow, np.clip(np.rint(4.4 + (light - 0.5) * 3.2), 2, 5), np.clip(np.rint(t), 0, 3)).astype(np.int32)
            crack = (self.rock_tex(0.9, 0.7) < -1.2) & ~snow
            tone = np.where(crack, np.maximum(0, tone - 1), tone)
            out, depth = self.relief(hh, tone, fill, None)
            k = out >= 0
            base = self.C["snowrock"] * 16
            self.code[fill & ~k] = base + 1
            self.code[k] = base + out[k]
            jump = np.zeros_like(k)                            # contour where a ridge stands in front of another
            jump[1:] = (depth[1:] - depth[:-1] > 9) & k[1:]
            jump |= k & ~np.roll(k, 1, 0) | k & ~np.roll(k, 1, 1) | k & ~np.roll(k, -1, 1)
            self.code[jump] = base + 6
            e = fill.copy()
            for s in range(1, 8):
                self.shadow[s:] |= e[:-s] & ~fill[s:]
        self.volcano()

    def volcano(self):
        w = self.w
        if not w.cone.any():
            return
        (vx, vy), _ = B.R.VOLCANO
        cx, cy = (vx + 0.5) * A - self.X0, (vy + 0.5) * A - self.Y0
        fill = (blur(up(w.cone), 24) + self.n8 * 0.14 > 0.5) & (blur(up(w.cone), 6) > 0.1)
        px, py = self.bx - self.X0 - cx, self.by - self.Y0 - cy
        r = np.hypot(px, py * 1.05) / (10.5 * A)
        an = np.arctan2(py, px)
        n3, n2 = self.noise(34, 6, 3), self.noise(68, 2, 3)
        rid = np.sin(an * 11 + n2 * 2.2) * 0.5 + np.sin(an * 23 + n3 * 2) * 0.25
        hh = np.clip(1 - r, 0, 1) ** 1.25 * 330 * (1 + rid * 0.10 * np.clip(r * 2, 0, 1))
        rim = 0.17
        hh = np.where(r < rim, 330 * (1 - rim) ** 1.25 - (rim - r) / rim * 46, hh)
        d = ndi.distance_transform_edt(fill).astype(F)
        hh = np.minimum(hh, d * 0.98 + 6)
        hh = ndi.gaussian_filter(hh, 1.0)
        gy, gx = np.gradient(hh)
        light = (gx * 0.62 + gy * 0.50 + 0.62) / np.sqrt(gx * gx + gy * gy + 1)
        t = 2.6 + (light - 0.45) * 3.6 + self.bayer * 0.5 + rid * 0.5 + self.rock_tex(1, 1) * 0.35
        tone = np.clip(np.rint(t), 0, 5).astype(np.int32)
        flow = (np.floor(r * 26 - n3 * 2.2 + self.n8) % 8).astype(np.int32)
        lava = r < rim * 0.86
        for a0, amp, ph, wd, reach in ((1.95, 0.22, 0.0, 9.0, 0.97), (1.05, 0.26, 1.7, 7.5, 0.80), (2.75, 0.2, 3.1, 6.5, 0.70), (0.25, 0.2, 4.0, 5.5, 0.55)):
            line = np.angle(np.exp(1j * (an - a0 - amp * np.sin(r * 9 + ph) * r))) * r * 10.5 * A
            lava |= (np.abs(line) < wd * (0.6 + 0.7 * r)) & (r > rim * 0.8) & (r < reach)
        crust = ndi.binary_dilation(lava, iterations=3) & ~lava
        tone = np.where(lava, 100 + flow, np.where(crust, 108, tone))
        out, depth = self.relief(hh, tone, fill, None)
        k = out >= 0
        rock, lav = self.C["rock_ash"] * 16, self.C["lava"] * 16
        self.code[fill & ~k] = rock + 1
        self.code[k] = np.where(out >= 100, lav + out - 100, rock + np.maximum(0, out))[k]
        jump = np.zeros_like(k)
        jump[1:] = (depth[1:] - depth[:-1] > 14) & k[1:]
        jump |= k & ~np.roll(k, 1, 0) | k & ~np.roll(k, 1, 1) | k & ~np.roll(k, -1, 1)
        self.code[jump] = rock

    # -- things ---------------------------------------------------------------
    def season_codes(self, pal, q):
        return np.array([0] + [self.C.code(q, p) for p in pal], np.int32)

    def joined(self):
        """Fences, hedges, walls, reeds and lily pads: they join up with their neighbours."""
        import things_hd
        w = self.w
        for code, kind in ((B.LILY, "lily"), (B.REEDS, "reeds"), (B.HEDGE, "hedge"), (B.WALL, "wall"), (B.FENCE, "fence")):
            m = w.top == code
            for y, x in zip(*np.where(m)):
                if kind in ("reeds", "lily"):
                    var = (int(x) + w.x0) * 7 + (int(y) + w.y0) * 3
                    var %= 3
                else:
                    def at(yy, xx):
                        return 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and bool(m[yy, xx])
                    var = at(y - 1, x) | at(y, x + 1) << 1 | at(y + 1, x) << 2 | at(y, x - 1) << 3
                key = (kind, var)
                if key not in _ground:
                    _ground[key] = things_hd.ground_thing(kind, var)
                a, table, (ox, oy) = _ground[key]
                q = QUARTER.get(int(w.under[y, x]), 4)
                if kind not in ("lily",):
                    self.ellipse_shadow(x * A + 19, y * A + 29, 17 if kind != "reeds" else 11, 5)
                self.paste(a, x * A + ox, y * A + oy, self.season_codes([t[0] for t in table], q))

        for p in B.R.PLACES.values():
            for d in p.get("decor", []):
                if d[0] == "rail":
                    if "rail" not in _ground:
                        _ground["rail"] = things_hd.ground_thing("rail", 0)
                    a, table, (ox, oy) = _ground["rail"]
                    for i in range(3):
                        x, y = p["o"][0] + d[1] + i - w.x0, p["o"][1] + d[2] - w.y0
                        if -1 <= x < w.x1 - w.x0 + 1 and -1 <= y < w.y1 - w.y0 + 1:
                            self.paste(a, x * A + ox, y * A + oy, self.season_codes([t[0] for t in table], 4))

    def props(self):
        """Small wild things that nobody can stand behind."""
        import props_art
        w = self.w
        for kind, x, y, var in sorted(self.world.objs, key=lambda o: (o[2], o[1])):
            if kind.startswith("tree:") or kind not in props_art.WILD:
                continue
            tx, ty = x - w.x0, y - w.y0
            if not (-3 <= tx < w.x1 - w.x0 + 3 and -1 <= ty < w.y1 - w.y0 + 5):
                continue
            tx2, ty2 = min(max(tx, 0), w.under.shape[1] - 1), min(max(ty, 0), w.under.shape[0] - 1)
            under = int(w.under[ty2, tx2])
            a, pal, (ox, oy) = props_art.wild(kind, var, under)
            cx, cy = tx * A + 16, ty * A + 27
            self.ellipse_shadow(cx + 3, cy, a.shape[1] * 0.46, 6)
            self.paste(a, cx + ox, cy + oy, self.season_codes(pal, QUARTER.get(under, 4)))

    def trees(self):
        """Trees nobody can walk behind are painted into the ground; the rest stay sprites."""
        w = self.w
        n = 0
        for kind, x, y, var, dyn in self.world.tree_list:
            tx, ty = x - w.x0, y - w.y0
            if not (-3 <= tx < w.x1 - w.x0 + 3 and -1 <= ty < w.y1 - w.y0 + 5):
                continue
            cx, cy = tx * A + 16, ty * A + 27
            rr = 23 if kind not in ("cactus", "dead", "palm") else 13
            self.ellipse_shadow(cx + 3, cy, rr, 9)
            if dyn:
                continue
            n += 1
            a, pal, (ox, oy) = flora_art.tree_set(kind, var)
            tx2, ty2 = min(max(tx, 0), w.under.shape[1] - 1), min(max(ty, 0), w.under.shape[0] - 1)
            self.paste(a, cx + ox, cy + oy, self.season_codes(pal, QUARTER.get(int(w.under[ty2, tx2]), 4)))
        self.static_trees = n

    def apply_shadow(self):
        """Shadowed pixels get their own darker codes."""
        k = self.shadow & (self.code > 0)
        vals = np.unique(self.code[k])
        lut = np.arange(max(self.C.info) + 2, dtype=np.int32)
        lut = np.concatenate([lut, np.arange(len(lut), len(lut) + 4096, dtype=np.int32)])
        for v in vals:
            q, cols, an = self.C.info[int(v)]
            n = self.C.extra
            self.C.extra += 1
            self.C.info[n] = (q, [mul(c, 0.72) for c in cols], [[mul(c, 0.72) for c in row] for row in an] if an else None)
            lut[v] = n
        self.code[k] = lut[self.code[k]]

    # ------------------------------------------------------------------
    def core(self):
        """The window without its margin."""
        x0, y0, x1, y1 = self.win
        return self.code[y0 * A - self.Y0:y1 * A - self.Y0, x0 * A - self.X0:x1 * A - self.X0]

    def rgb(self, seasons=(0, 1, 2, 3, 0), frame=0):
        """Preview picture of the window; one season for each quarter."""
        lut = np.zeros((max(self.C.info) + 1, 3), np.uint8)
        for c, (q, cols, an) in self.C.info.items():
            s = seasons[q]
            lut[c] = an[s][frame] if an else cols[s]
        return lut[self.core()]


def tree_list(w):
    """Every tree with a mark: True if it must stay a sprite because someone can stand behind it."""
    out = []
    for o in sorted((o for o in w.objs if o[0].startswith("tree:")), key=lambda o: (o[2], o[1])):
        kind, x, y, var = o[0][5:], o[1], o[2], o[3]
        if kind == "auto":
            kind = "pine" if w.biome[y, x] == SNOW else "oak"
        box = w.walk[max(0, y - 3):y, max(0, x - 1):x + 2]
        out.append((kind, x, y, var, bool(box.any())))
    return out
