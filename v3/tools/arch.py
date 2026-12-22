"""Toolkit for buildings in high resolution (build time only).

A drawing is an array of codes 1 + material * 10 + shade (0-7 dark to light, 8 contour). Materials know their colours
in every season (snow lies on roofs in winter) and at night (lit windows), so one drawing serves all of them.
Coordinates: x to the right from the left side of the footprint, z up from the ground line; 32 pixels per tile.
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import flora_art as FA
import hd

PAD = 14
FOOT = 4                      # pixels between the ground line and the lower end of the footprint
INK = (30, 22, 40)


def hsh(a, b, s=0):
    a, b = np.asarray(a).astype(np.int64), np.asarray(b).astype(np.int64)
    v = ((a * 73856093) ^ (b * 19349663) ^ (int(s) * 83492791)) & 0x7fffffff
    v = (v * 1540483477) & 0xffffffff
    return ((v >> 9) & 0xffff) / 65535.0


ICONS = {
    "heart": ["..##...##..", ".####.####.", "###########", "###########", ".#########.", "..#######..", "...#####...", "....###....", ".....#....."],
    "bag": ["....###....", "...#...#...", "..#.....#..", ".#########.", "###########", "###########", "###########", "###########", ".#########."],
    "cup": ["...#..#....", "..#..#.....", "...#..#....", ".########..", ".##########", ".########.#", ".########.#", ".##########", "..######...", ".#########."],
    "bed": ["#..........", "#..........", "#.##.......", "#.#########", "###########", "###########", "#.........#", "#.........#"],
    "note": ["....#######", "....#######", "....#.....#", "....#.....#", "....#.....#", "....#.....#", "..###...###", ".####..####", ".####..####", "..##....##."],
    "mute": ["#...####..#", ".#..####.#.", "..#.#...#..", "...##..#...", "....#.#....", "....##.....", "..###.#....", ".#### ..#...", ".####....#.", "..##......#"],
    "leaf": ["......####.", "...######..", "..#######..", ".########..", ".#######...", ".######....", ".####......", ".#.........", "#.........."],
    "book": [".####.####.", "#####.#####", "#.###.###.#", "#####.#####", "#.###.###.#", "#####.#####", "#####.#####", ".####.####.", ".....#....."],
    "anvil": ["###########", "..#########", "....#####..", ".....###...", ".....###...", "....#####..", "...#######.", "...#######."],
    "drop": [".....#.....", "....###....", "....###....", "...#####...", "..#######..", ".#########.", ".#########.", ".#########.", "..#######..", "....###...."],
    "flame": [".....#.....", "....##.....", "....###..#.", "..#.####.#.", ".##.#####..", ".#########.", "###########", "###########", ".#########.", "..#######.."],
    "bolt": ["......###..", ".....###...", "....###....", "...######..", "..######...", "....###....", "...###.....", "..###......", "..#........"],
    "frost": [".....#.....", "..#.###.#..", "...#.#.#...", ".#..###..#.", "###########", ".#..###..#.", "...#.#.#...", "..#.###.#..", ".....#....."],
    "gear": ["....###....", ".#.#####.#.", ".#########.", "..###.###..", "###.....###", "###.....###", "..###.###..", ".#########.", ".#.#####.#.", "....###...."],
    "dune": [".....#.....", "....###....", "...#####...", "..###.###..", ".###...###.", "###.....###", "###########", "..#.....#..", "###########"],
    "flower": ["....###....", "..#.###.#..", ".####.####.", ".###...###.", "####...####", ".###...###.", ".####.####.", "..#.###.#..", "....###...."],
    "fish": ["....####...", "#..######..", "##########.", "###########", "##########.", "#..######..", "....####..."],
}


class Arch:
    def __init__(self, wt, ht, up=0, seed=0):
        """wt, ht: footprint in tiles; up: extra pixels above it."""
        self.fw, self.fh = wt * 32, ht * 32
        self.w, self.h = self.fw + 2 * PAD, self.fh + up + 6
        self.ox, self.oy = -PAD, -up - 6              # picture position relative to the footprint
        self.c = np.zeros((self.h, self.w), np.int32)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        self.X, self.Z = xx - PAD, self.h - 1 - FOOT - yy
        self.mats, self.names = [], {}
        self.lights, self.smoke, self.meta = [], [], {}
        self.seed = seed
        self.dx = (wt // 2) * 32 + 16                 # middle of the door
        self.n = ndi.zoom(np.random.default_rng(seed + 5).uniform(-1, 1, (self.h // 14 + 3, self.w // 18 + 3)), (14, 18), order=1)[:self.h, :self.w]

    # -- colours ---------------------------------------------------------------
    def mat(self, name, rgb, winter=None, autumn=None, night=None):
        """winter "snow": covered in white; night: colour of lit glass."""
        if name in self.names:
            return self.names[name]
        r = hd.ramp(rgb)
        rs = [r, r, r, r]
        if winter == "snow":
            rs[3] = FA._snow_ramp()
        elif winter:
            rs[3] = hd.ramp(winter)
        if autumn:
            rs[2] = hd.ramp(autumn)
        self.mats.append((rs, hd.ramp(night, True) if night else None))
        self.names[name] = len(self.mats) - 1
        return self.names[name]

    # -- masks -------------------------------------------------------------------
    def rect(self, x0, z0, x1, z1):
        return (self.X >= x0) & (self.X < x1) & (self.Z >= z0) & (self.Z < z1)

    def poly(self, pts):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([(x + PAD, self.h - 1 - FOOT - z) for x, z in pts], fill=1)
        return np.asarray(im, bool)

    def ell(self, cx, cz, rx, rz, z0=None):
        k = ((self.X + 0.5 - cx) / rx) ** 2 + ((self.Z + 0.5 - cz) / rz) ** 2 <= 1
        return k if z0 is None else k & (self.Z >= z0)

    def arch(self, xc, z0, w, h):
        """Opening with a round top."""
        r = w / 2
        return self.rect(xc - r, z0, xc + r, z0 + h - r) | self.ell(xc, z0 + h - r, r, r, z0 + h - r)

    # -- painting ------------------------------------------------------------------
    def fill(self, k, m, s=4.0):
        s = np.clip(np.rint(np.broadcast_to(s, k.shape)), 0, 7).astype(np.int32)
        self.c[k] = (1 + m * 10 + s)[k]

    def dark(self, k, n=1):
        q = k & (self.c > 0)
        s = (self.c - 1) % 10
        t = np.clip(s - n, 0, 7)
        self.c[q] = (self.c - s + t)[q]

    @staticmethod
    def move(k, dx, dz):
        o = np.zeros_like(k)
        h, w = k.shape
        dy = -dz
        o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = k[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
        return o

    def rim(self, k, m, s=1, lit=None):
        """Contour just inside a mask; lit: shade of the upper left side."""
        e = k & ~(self.move(k, 1, 0) & self.move(k, -1, 0) & self.move(k, 0, 1) & self.move(k, 0, -1))
        self.fill(e, m, s)
        if lit is not None:
            self.fill(k & ~(self.move(k, 1, 0) & self.move(k, 0, -1)), m, lit)

    def plate(self, k, m, s=4, hi=6, lo=2):
        """Flat piece with a light upper left and a dark lower right edge."""
        self.fill(k, m, s)
        self.fill(k & ~(self.move(k, -1, 0) & self.move(k, 0, 1)), m, lo)
        self.fill(k & ~(self.move(k, 1, 0) & self.move(k, 0, -1)), m, hi)

    # -- surfaces --------------------------------------------------------------------
    def tiles(self, k, m, th=8, tw=10, top=5.2, bot=3.5, round_=True, v=0.7):
        """Roof tiles in rows, lighter towards the ridge."""
        if not k.any():
            return
        z0, z1 = self.Z[k].min(), self.Z[k].max() + 1
        d = self.Z - z0
        row, f = d // th, d % th
        x = self.X + (row % 2) * (tw // 2) + 999 * tw
        col, g = x // tw, x % tw
        s = bot + (top - bot) * (d / max(1, z1 - z0)) + (hsh(row, col, self.seed) - 0.5) * 2 * v
        s = np.where(f == 0, s + 1.0, np.where(f == th - 1, s - 2.0, np.where(f == th - 2, s - 0.8, s)))
        s = np.where((g == 0) & (f > 0), s - 1.4, np.where((g == 1) & (f > 0) & (f < th - 2), s + 0.5, s))
        if round_:
            s = np.where((f == 0) & ((g <= 1) | (g == tw - 1)), bot - 1.8, np.where((f == 1) & (g == 0), bot - 1.8, s))
        self.fill(k, m, s)

    def thatch(self, k, m):
        z0 = self.Z[k].min()
        d = self.Z - z0
        lane = (self.X + (np.sin(self.X * 0.35) * 1.5).astype(int))
        s = 4.0 + (hsh(lane, d // 9, self.seed) - 0.5) * 2.4 + (hsh(lane // 2, d // 23, 3) - 0.5) * 1.2
        band = (d + (np.sin(self.X * 0.18) * 2).astype(int)) % 26
        s = np.where(band == 0, 1.0, np.where(band == 1, 2.0, np.where(band > 22, s + 0.8, s)))
        s = np.where(d < 4, np.where(hsh(lane, 1, 2) < 0.4, 1, s - 1.2), s)
        self.fill(k, m, s)

    def plaster(self, k, m, s=5.0):
        r = hsh(self.X, self.Z, self.seed)
        t = s + self.n * 0.55
        t = np.where(r < 0.02, t - 1, np.where(r > 0.985, t + 1, t))
        self.fill(k, m, t)

    def bricks(self, k, m, joint, bh=6, bw=13, v=0.8):
        row, f = self.Z // bh, self.Z % bh
        x = self.X + (row % 2) * (bw // 2) + 999 * bw
        col, g = x // bw, x % bw
        s = 4 + (hsh(row, col, self.seed + 1) - 0.5) * 2 * v + np.where(f == bh - 1, 0.8, 0)
        self.fill(k, m, s)
        self.fill(k & ((f == 0) | (g == 0)), joint, 4)

    def stones(self, k, m, bh=11, bw=19, base=4.2):
        z = self.Z + (self.n * 1.6).astype(int)
        row, f = z // bh, z % bh
        x = self.X + row * 7 + 999 * bw + (self.n * 2).astype(int)
        col, g = x // bw, x % bw
        s = base + (hsh(row, col, self.seed + 2) - 0.5) * 1.9 + np.where((f == bh - 1) | (g == 1), 0.9, 0) - np.where((f == 1) | (g == bw - 1), 0.6, 0)
        s = np.where((f == 0) | (g == 0), base - 2.4, s)
        self.fill(k, m, s)

    def planks(self, k, m, pw=9, up=True, base=4.0, v=0.8):
        a, b = (self.X + 990, self.Z) if up else (self.Z + 990, self.X)
        col, g = a // pw, a % pw
        s = base + (hsh(col, 3, self.seed) - 0.5) * 2 * v
        grain = hsh(a, b // 11 + col * 7, 5)
        s = np.where(grain < 0.10, s - 0.9, np.where(grain > 0.94, s + 0.7, s))
        last = pw - 1 if up else 0
        s = np.where(g == last, base - 2.4, np.where(g == (0 if up else pw - 1), s + 0.9, s))
        self.fill(k, m, s)

    def logs(self, k, m, r=10):
        f = (self.Z % r) / (r - 1.0)
        s = 1.6 + 4.2 * np.sin(np.clip(f, 0, 1) * math.pi * 0.92 + 0.12) + (hsh(self.X // 9, self.Z // r, 4) - 0.5) * 0.9 + (f - 0.5) * 0.8
        self.fill(k, m, s)

    def metal(self, k, m, pw=7, base=4.0):
        g = self.X % pw
        s = base + np.array([-1.6, 0.6, 1.4, 0.7, 0.2, -0.3, -0.8, -1.0, -1.2, -1.4])[g] + self.n * 0.5
        self.fill(k, m, s)

    def drum(self, xc, r, z0, z1, m, r2=None, kind="plaster", base=4.6, joint=None):
        """Round tower: r at the foot, r2 at the top; lit from the left."""
        r2 = r if r2 is None else r2
        t = np.clip((self.Z - z0) / max(1, z1 - z0), 0, 1)
        rr = r + (r2 - r) * t
        u = (self.X + 0.5 - xc) / rr
        k = (np.abs(u) <= 1) & (self.Z >= z0) & (self.Z < z1)
        before = self.c.copy()
        if kind == "stone":
            self.stones(k, m, base=base)
        elif kind == "brick":
            self.bricks(k, m, joint if joint is not None else m)
        elif kind == "wood":
            self.planks(k, m, base=base)
        else:
            self.plaster(k, m, base)
        self.round_shade(k, u)
        return k

    def round_shade(self, k, u, amp=1.0):
        s = (self.c - 1) % 10
        d = np.where(u < -0.86, -0.7, np.where(u < -0.25, 0.9, np.where(u < 0.25, 0, np.where(u < 0.62, -0.9, np.where(u < 0.86, -1.8, -2.6))))) * amp
        self.c[k] = (self.c - s + np.clip(np.rint(s + d), 0, 7).astype(np.int32))[k]

    def cone(self, xc, r, z0, z1, m, th=7, tw=9, flare=0.0):
        """Pointed round roof."""
        t = np.clip((self.Z - z0) / max(1, z1 - z0), 0, 1)
        rr = np.maximum(0.6, r * ((1 - t) + flare * (1 - t) ** 4))
        u = (self.X + 0.5 - xc) / rr
        k = (np.abs(u) <= 1) & (self.Z >= z0) & (self.Z < z1)
        dz = (self.Z - z0 + (1 - u * u) * 3).astype(int)
        row, f = dz // th, dz % th
        a = np.arcsin(np.clip(u, -1, 1)) * r * 0.9 + (row % 2) * tw / 2 + 999 * tw
        col, g = (a // tw).astype(int), (a % tw).astype(int)
        s = 4.2 + (hsh(row, col, self.seed) - 0.5) * 1.2
        s = np.where(f == 0, s + 0.8, np.where(f == th - 1, s - 1.7, s))
        s = np.where(g == 0, s - 1.1, s)
        self.fill(k, m, s)
        self.round_shade(k, u)
        self.fill(k & (dz <= 1), m, 1)
        return k

    def dome(self, xc, z0, rx, rz, m, ribs=6, base=4.2, tiles=False):
        k = self.ell(xc, z0, rx, rz, z0)
        u = (self.X + 0.5 - xc) / rx
        v = np.clip((self.Z + 0.5 - z0) / rz, 0, 1)
        w = np.sqrt(np.maximum(0.02, 1 - v * v))
        uu = np.clip(u / w, -1, 1)
        nz = np.sqrt(np.maximum(0, 1 - uu * uu)) * w
        d = -uu * w * 0.5 + v * 0.62 + nz * 0.55
        s = base - 1.9 + 4.2 * np.clip(d, 0, 1.05)
        an = np.arcsin(uu) * ribs / math.pi * 2
        f = an - np.floor(an)
        s = np.where(f < 0.10, s - 1.3, np.where(f < 0.2, s + 0.5, s))
        s = np.where((np.floor(v * rz) % 9 == 0) & (f >= 0.1), s - 0.5, s)
        self.fill(k, m, s)
        return k

    # -- parts -------------------------------------------------------------------------
    def beam(self, x0, z0, x1, z1, m, r=3, s=4):
        """Timber from one point to the other."""
        n = math.hypot(x1 - x0, z1 - z0) or 1
        nx, nz = -(z1 - z0) / n * r / 2, (x1 - x0) / n * r / 2
        k = self.poly([(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)])
        self.plate(k, m, s, s + 1.6, s - 2.2)

    def roof(self, x0, x1, z0, z1, m, il=12, ir=12, kind="tiles", curve=0, ridge=True, th=8, tw=10, fascia=None):
        """Front slope of a roof with its eaves at z0 and the ridge at z1."""
        if curve:                                      # eaves that turn up at the corners
            n = 14
            low = [(x0 + (x1 - x0) * i / n, z0 + curve * (abs(2 * i / n - 1) ** 3)) for i in range(n + 1)]
            side = [(x1 - ir * (t / 5) ** 0.55, z0 + curve + (z1 - z0 - curve) * t / 5) for t in range(1, 6)]
            side2 = [(x0 + il * (t / 5) ** 0.55, z0 + curve + (z1 - z0 - curve) * t / 5) for t in range(5, 0, -1)]
            pts = low + side + side2
        else:
            pts = [(x0, z0), (x1, z0), (x1 - ir, z1), (x0 + il, z1)]
        k = self.poly(pts)
        if kind == "thatch":
            self.thatch(k, m)
        elif kind == "slate":
            self.tiles(k, m, 7, 8, round_=False, v=0.6)
        elif kind == "metal":
            self.metal(k, m)
        elif kind == "shake":
            self.tiles(k, m, 9, 7, round_=False, v=1.0)
        elif kind == "plank":
            self.planks(k, m, 8, False)
        else:
            self.tiles(k, m, th, tw)
        # lit left and dark right edge, thick eaves
        for d, s in ((0, 1), (1, 6), (2, 5)):
            self.fill(k & ~self.move(k, d + 1, 0) & (self.move(k, d, 0) if d else k), m, s)
        for d, s in ((0, 0), (1, 1), (2, 2)):
            self.fill(k & ~self.move(k, -d - 1, 0) & (self.move(k, -d, 0) if d else k), m, s)
        low = k & ~self.move(k, 0, 3)
        self.fill(low, fascia if fascia is not None else m, 2 if fascia is None else 4)
        self.fill(k & ~self.move(k, 0, 1), fascia if fascia is not None else m, 0 if fascia is None else 1)
        self.fill(k & self.move(k, 0, 3) & ~self.move(k, 0, 4), m, 6)
        if ridge:
            a, b = x0 + il - 2, x1 - ir + 2
            q = self.rect(a, z1 - 3, b, z1 + 3)
            g = (self.X + 990) % 9
            self.fill(q, m, np.where(g == 0, 1, np.where(self.Z >= z1 + 1, 6.4, np.where(self.Z >= z1 - 1, 5, 3))))
            self.rim(q, m, 1)
            self.fill(self.rect(a + 1, z1 + 1, b - 1, z1 + 2), m, np.where(g == 0, 2, 7))
        # shadow on the wall below
        sh = self.move(k, 0, -7) & ~k
        self.dark(sh, 1)
        self.dark(self.move(k, 0, -4) & ~k, 1)
        return k

    def gable(self, xc, half, z0, z1, wall, roof, over=7, thick=9, kind="plaster", joint=None, timber=None):
        """Front gable: triangular wall with the roof edge around it."""
        g = (z1 - z0) / half
        k = self.poly([(xc - half, z0), (xc + half, z0), (xc, z1)])
        getattr(self, kind)(k, wall, *([joint] if kind == "bricks" else []))
        self.dark(k & self.poly([(xc - half, z0 - 9), (xc + half, z0 - 9), (xc, z1 - 9)]) ^ k, 1)
        if timber is not None:
            self.beam(xc - half + 4, z0 + 2, xc + half - 4, z0 + 2, timber, 4)
            self.beam(xc, z0 + 2, xc, z1 - 6, timber, 4)
        oz = over * g
        for side in (1, -1):                       # right slope first, the lit left one on top
            a = [(xc, z1 + thick), (xc + side * (half + over), z0 - oz + thick), (xc + side * (half + over), z0 - oz), (xc, z1)]
            q = self.poly(a)
            d = np.abs(self.X - xc) * g + self.Z - z1            # 0 at the lower, thick at the upper edge
            s = np.where(d > thick - 2, 6 if side < 0 else 4, np.where(d < 1.5, 0, np.where(d < 3, 2, 4.4 if side < 0 else 2.8)))
            j = (self.Z // 6) % 2 == 0
            s = np.where((np.abs(self.X - xc) % 8 == 0) & (d > 2) & j, s - 1.5, s)
            self.fill(q, roof, s)
            self.rim(q, roof, 0)
            sh = self.poly([(x, z - 5) for x, z in a]) & k & ~q
            self.dark(sh, 1)
        return k

    def window(self, x, z, w=18, h=20, frame=None, glass=None, shutter=None, box=None, top="flat", bars=True, light=True, sill=True):
        """x, z: lower left corner."""
        k = self.rect(x, z, x + w, z + h) if top == "flat" else self.arch(x + w / 2, z, w, h) if top == "arch" else self.ell(x + w / 2, z + h / 2, w / 2, h / 2)
        out = k | self.move(k, 1, 0) | self.move(k, -1, 0) | self.move(k, 0, 1) | self.move(k, 0, -1)
        out |= self.move(out, 1, 0) | self.move(out, -1, 0) | self.move(out, 0, 1)
        self.plate(out, frame, 5, 6, 2)
        self.rim(out, frame, 1)
        t = (self.X - x) + (self.Z - z)
        s = np.where((t % 26 > 13) & (t % 26 < 19), 6, np.where((t % 26 > 20) & (t % 26 < 23), 5, 3.4))
        s = np.where(self.Z - z > h - 4, s - 1.4, s)
        self.fill(k, glass, s)
        self.rim(k, glass, 1)
        if bars and top != "round":
            xm = x + w // 2
            self.fill(self.rect(xm - 1, z, xm + 1, z + h) & k, frame, 5)
            zm = z + int(h * 0.55)
            self.fill(self.rect(x, zm, x + w, zm + 2) & k, frame, 5)
        elif bars:
            self.fill(k & ((np.abs(self.X + 0.5 - x - w / 2) < 1) | (np.abs(self.Z + 0.5 - z - h / 2) < 1)), frame, 5)
        if shutter is not None:
            for a in (x - 11, x + w + 3):
                q = self.rect(a, z - 1, a + 8, z + h + 1)
                self.fill(q, shutter, np.where((self.Z - z) % 4 == 0, 2.4, 4.6))
                self.rim(q, shutter, 1)
        if sill and top != "round":
            q = self.rect(x - 4, z - 5, x + w + 4, z - 2)
            self.plate(q, frame, 5, 7, 1)
        if box is not None:
            self.flowerbox(x - 3, z - 9, w + 6, box)
        if light:
            self.lights.append((x + w / 2, z + h / 2, 26 + w * 0.5))

    def flowerbox(self, x, z, w, wood):
        q = self.rect(x, z, x + w, z + 6)
        self.plate(q, wood, 3.5, 5, 1)
        g = self.mat("boxleaf", (90, 156, 72), winter=(200, 214, 226))
        cols = [self.mat("fl%d" % i, c, winter=(238, 242, 250)) for i, c in enumerate(((236, 92, 104), (250, 206, 90), (246, 244, 250)))]
        for i in range(int(w)):
            t = hsh(i, x, 7)
            hh = 3 + int(t * 4)
            self.fill(self.rect(x + i, z + 5, x + i + 1, z + 5 + hh), g, 3 + 3 * t)
        for i in range(1, int(w) - 2, 4):
            c = cols[int(hsh(i, x, 9) * 2.99)]
            zz = z + 8 + int(hsh(i, x, 8) * 3)
            self.fill(self.rect(x + i, zz, x + i + 3, zz + 3), c, 5)
            self.fill(self.rect(x + i + 2, zz, x + i + 3, zz + 1), c, 2)

    def door(self, xc=None, w=22, h=36, m=None, frame=None, glass=None, top="arch", double=False, step=None, knob=(240, 206, 110), z=0):
        xc = self.dx if xc is None else xc
        k = self.arch(xc, z, w, h) if top == "arch" else self.rect(xc - w / 2, z, xc + w / 2, z + h)
        out = k.copy()
        for _ in range(3):
            out |= self.move(out, 1, 0) | self.move(out, -1, 0) | self.move(out, 0, 1)
        out &= self.Z >= z
        self.plate(out, frame, 4.6, 6, 2)
        self.rim(out, frame, 1)
        self.planks(k, m, 6 if w < 30 else 7)
        self.rim(k, m, 1)
        if double:
            self.fill(self.rect(xc - 1, z, xc + 1, z + h) & k, m, 0)
        kn = self.mat("brass", knob)
        if glass is not None:
            if double:
                for a in (xc - w / 4, xc + w / 4):
                    q = self.rect(a - w / 8, z + h * 0.44, a + w / 8, z + h * 0.80) & k
                    self.fill(q, glass, np.where((self.X + self.Z) % 9 < 3, 6, 4))
                    self.rim(q, glass, 1)
            else:
                q = self.ell(xc, z + h * 0.70, w * 0.22, w * 0.22)
                self.fill(q, glass, np.where((self.X + self.Z) % 7 < 2, 6, 4))
                self.rim(q, frame, 2)
        for a in ((xc - 4, xc + 2) if double else (xc + w / 2 - 6,)):
            q = self.rect(a, z + h * 0.42, a + 2, z + h * 0.42 + 3)
            self.fill(q, kn, 6)
        if step is not None:
            for i, (ex, hh) in enumerate(((8, 0), (5, 3))):
                q = self.rect(xc - w / 2 - ex, z - 4 + hh, xc + w / 2 + ex, z - 4 + hh + 4)
                self.fill(q, step, np.where(self.Z - z == -4 + hh + 3, 6, 3.6))
                self.rim(q, step, 1)
        self.lights.append((xc, z + h * 0.6, 34))

    def awning(self, x0, x1, z, m1, m2, d=15, sw=9):
        """Striped cloth in front of a shop window; z is its upper edge."""
        k = self.poly([(x0 + 4, z), (x1 - 4, z), (x1, z - d), (x0, z - d)])
        st = ((self.X - x0) // sw) % 2 == 0
        t = (z - self.Z) / d
        s = 5.6 - t * 2.2
        lap = np.abs(((self.X - x0) % sw) - (sw - 1) / 2.0)
        hang = self.rect(x0, z - d - 5, x1, z - d + 1) & (self.Z > z - d - 5 + (lap > sw * 0.30) + (lap > sw * 0.42) * 2)
        for kk, ss in ((k, s), (hang, np.where(self.Z < z - d - 1, 3.0, 4.0))):
            self.fill(kk & st, m1, ss)
            self.fill(kk & ~st, m2, ss)
        self.fill(k & ~self.move(k, 0, -1), m1, 6)
        both = k | hang
        e = both & ~(self.move(both, 1, 0) & self.move(both, -1, 0) & self.move(both, 0, 1))
        self.dark(e, 3)
        self.dark(self.move(both, 0, -6) & ~both, 2)

    def chimney(self, x, z0, z1, m, joint, w=14, snow=None, smoke=True):
        k = self.rect(x, z0, x + w, z1)
        self.bricks(k, m, joint, 5, 8)
        self.round_shade(k, (self.X - x - w / 2) / (w / 2) * 0.8, 0.8)
        self.rim(k, m, 1)
        q = self.rect(x - 2, z1, x + w + 2, z1 + 4)
        self.plate(q, snow if snow is not None else joint, 5, 6, 2)
        self.rim(q, joint, 1)
        self.fill(self.rect(x + 3, z1 + 3, x + w - 3, z1 + 4), m, 0)
        if smoke:
            self.smoke.append((x + w / 2, z1 + 6))

    def icon(self, name, x, z, m, s=5, scale=1):
        """Small picture; x, z: lower left corner."""
        rows = [r.replace(" ", ".") for r in ICONS[name]]
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == "#":
                    zz = z + (len(rows) - 1 - j) * scale
                    self.fill(self.rect(x + i * scale, zz, x + (i + 1) * scale, zz + scale), m, s)

    def sign(self, xc, z, icon, board, ink, w=30, h=20, hang=True, scale=1):
        """Board with a picture above a door."""
        k = self.rect(xc - w / 2, z, xc + w / 2, z + h)
        self.planks(k, board, 7, False)
        self.rim(k, board, 1)
        q = k & self.move(k, 2, 0) & self.move(k, -2, 0) & self.move(k, 0, 2) & self.move(k, 0, -2)
        self.rim(q, board, 6)
        rows = ICONS[icon]
        self.icon(icon, xc - len(rows[0]) * scale // 2, z + (h - len(rows) * scale) // 2, ink, 5, scale)
        if hang:
            for a in (xc - w / 2 + 5, xc + w / 2 - 6):
                self.fill(self.rect(a, z + h, a + 1, z + h + 4), board, 1)

    def medal(self, xc, zc, r, icon, ring, face, ink, scale=1):
        k = self.ell(xc, zc, r, r)
        self.plate(k, ring, 5, 7, 2)
        q = self.ell(xc, zc, r - 3, r - 3)
        self.fill(q, face, 4 + (self.Z - zc) / r * 0.8)
        self.rim(q, ring, 1)
        rows = ICONS[icon]
        self.icon(icon, int(xc - len(rows[0]) * scale / 2), int(zc - len(rows) * scale / 2), ink, 6, scale)

    def column(self, x, z0, z1, m, w=11):
        k = self.rect(x - w / 2, z0, x + w / 2, z1)
        u = (self.X + 0.5 - x) / (w / 2)
        s = np.where(u < -0.7, 3, np.where(u < -0.1, 6, np.where(u < 0.4, 5, np.where(u < 0.75, 3, 2))))
        s = np.where(np.abs(u * w / 2 % 3) < 0.6, s - 0.6, s)
        self.fill(k, m, s)
        for a, b, e in ((z0, z0 + 4, 2), (z1 - 4, z1, 3)):
            q = self.rect(x - w / 2 - e, a, x + w / 2 + e, b)
            self.plate(q, m, 5, 7, 2)
            self.rim(q, m, 1)

    def banner(self, x, z, w, h, m, icon=None, ink=None):
        """Long cloth hanging down from z."""
        k = self.rect(x, z - h, x + w, z) & ~((np.abs(self.X + 0.5 - x - w / 2) < (z - h + 7 - self.Z)) & (self.Z < z - h + 7))
        s = 4.4 + np.sin((self.X - x) / w * 6.0) * 0.9
        self.fill(k, m, s)
        self.rim(k, m, 1)
        self.fill(self.rect(x - 2, z - 1, x + w + 2, z + 2), self.mat("brass", (240, 206, 110)), 5)
        if icon:
            self.icon(icon, int(x + w / 2 - 5.5), int(z - h * 0.6), ink, 6)

    def flag(self, x, z, h, m):
        self.fill(self.rect(x, z, x + 2, z + h), self.mat("pole", (120, 112, 120)), np.where(self.X == x, 5, 2))
        k = self.poly([(x + 2, z + h), (x + 20, z + h - 5), (x + 2, z + h - 12)])
        self.fill(k, m, 4.5 + np.sin(self.X * 0.6) * 1.2)
        self.rim(k, m, 1)

    def steps(self, x0, x1, z0, n, m, h=4, inset=4):
        for i in range(n):
            q = self.rect(x0 + i * inset, z0 + i * h, x1 - i * inset, z0 + (i + 1) * h)
            self.fill(q, m, np.where((self.Z - z0) % h == h - 1, 6, np.where((self.Z - z0) % h == 0, 2, 4)))
            self.rim(q, m, 1)
            self.fill(q & (self.Z == z0 + (i + 1) * h - 1), m, 6)

    def lantern(self, x, z, glass):
        k = self.rect(x - 3, z, x + 4, z + 8)
        self.fill(k, glass, 5)
        self.rim(k, self.mat("iron", (74, 70, 84)), 1)
        self.fill(self.rect(x - 1, z + 8, x + 2, z + 11), self.mat("iron", (74, 70, 84)), 2)
        self.lights.append((x, z + 4, 30))

    # -- result ----------------------------------------------------------------------------
    def finish(self):
        """(index array, palettes [day or night][season] -> colours, offset, info)."""
        c = self.c
        full = c > 0
        ring = np.zeros_like(c)
        for dx, dz, k in ((1, 0, 9), (0, -1, 9), (-1, 0, 8), (0, 1, 8)):
            nb = np.zeros_like(c)
            h, w = c.shape
            dy = -dz
            nb[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = c[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
            f = (nb > 0) & ~full & (ring == 0)
            ring[f] = nb[f] - (nb[f] - 1) % 10 + k
        c = np.where(ring > 0, ring, c)
        vals = np.unique(c[c > 0])
        table, index, out = [], {}, np.zeros(c.shape, np.uint8)
        for v in vals:
            m, s = divmod(int(v) - 1, 10)
            ramps, night = self.mats[m]

            def col(r):
                return tuple(r[s]) if s < 8 else hd.mix(r[0], INK, 0.55 if s == 8 else 0.78)
            day = tuple(col(r) for r in ramps)
            nt = tuple(tuple(night[min(7, s + 1)]) if s < 8 else col(night) for _ in ramps) if night else day
            key = (day, nt)
            if key not in index:
                index[key] = len(index) + 1
                table.append(key)
            out[c == v] = index[key]
        if len(table) > 255:
            raise ValueError("too many colours: %d" % len(table))
        ys, xs = np.where(out.any(1))[0], np.where(out.any(0))[0]
        y0, x0 = int(ys[0]), int(xs[0])
        out = out[y0:int(ys[-1]) + 1, x0:int(xs[-1]) + 1]
        gz = self.h - 1 - FOOT                       # picture row of z = 0

        def pt(x, z):
            return x, gz - z + self.oy
        info = dict(self.meta)
        info["lights"] = [(round(pt(x, z)[0]), round(pt(x, z)[1]), round(r)) for x, z, r in self.lights]
        info["smoke"] = [(round(pt(x, z)[0]), round(pt(x, z)[1])) for x, z in self.smoke]
        for k in ("clock", "blades", "steam"):
            if k in info:
                info[k] = [(round(pt(x, z)[0]), round(pt(x, z)[1]), r) for x, z, r in info[k]]
        return out, table, (self.ox + x0, self.oy + y0), info
