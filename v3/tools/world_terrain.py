"""Terrain stage of the world builder: turns the outlines in data/region.py into tile layers.

Needs numpy and scipy (build time only). Everything is deterministic.
"""
import heapq

import numpy as np
from scipy import ndimage as ndi

from wildlings.data import region as R

W, H = R.W, R.H
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

# ground materials (tile layer "mat")
SPRING, SUMMER, AUTUMN, SNOW, DESERT, ASH, MARSH, CENTRE = range(8)
BEACH, WATER, LAVA, ROCK = 8, 9, 10, 11
BIOME_ID = {"spring": SPRING, "summer": SUMMER, "autumn": AUTUMN, "snow": SNOW, "desert": DESERT, "ash": ASH,
            "marsh": MARSH, "centre": CENTRE}


def noise(scale, seed, octaves=3, shape=(H, W)):
    """Smooth value noise in about -1..1; scale is the size of the blobs in cells."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1.0, scale / 2 ** o)
        gh, gw = int(shape[0] / s) + 4, int(shape[1] / s) + 4
        g = rng.uniform(-1, 1, (gh, gw)).astype(np.float32)
        yy = np.arange(shape[0], dtype=np.float32) / s + 1
        xx = np.arange(shape[1], dtype=np.float32) / s + 1
        out += amp * ndi.map_coordinates(g, np.meshgrid(yy, xx, indexing="ij"), order=3, mode="nearest")
        tot += amp
        amp *= 0.5
    return out / tot * 1.5


def inside(poly, ss=4):
    """Fraction of each tile covered by a polygon (even-odd rule, ss x ss samples)."""
    ys = (np.arange(H * ss) + 0.5) / ss
    xs = (np.arange(W * ss) + 0.5) / ss
    m = np.zeros((H * ss, W * ss), bool)
    pts = np.array(poly, float)
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        if y0 == y1:
            continue
        rows = np.where((ys >= min(y0, y1)) & (ys < max(y0, y1)))[0]
        if not len(rows):
            continue
        xc = x0 + (ys[rows] - y0) * (x1 - x0) / (y1 - y0)
        for r, c in zip(rows, xc):
            m[r, np.searchsorted(xs, c):] ^= True
    return m.reshape(H, ss, W, ss).mean((1, 3)).astype(np.float32)


def sdf(mask):
    """Signed distance in tiles: positive inside."""
    return (ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)).astype(np.float32)


def line_dist(pts):
    """Distance of every tile centre to a polyline [(x, y[, w])] and the width there."""
    best = np.full((H, W), 1e9, np.float32)
    width = np.zeros((H, W), np.float32)
    px, py = XX + 0.5, YY + 0.5
    for a, b in zip(pts, pts[1:]):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy or 1e-6
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / l2, 0, 1)
        d = np.hypot(px - (ax + dx * t), py - (ay + dy * t))
        w = (a[2] if len(a) > 2 else 0) * (1 - t) + (b[2] if len(b) > 2 else 0) * t
        m = d < best
        best[m] = d[m]
        width[m] = w[m]
    return best, width


def town_ground():
    """Everything within a few tiles of a street, house or garden, with a natural outline."""
    f = np.zeros((H, W), bool)
    for p in R.PLACES.values():
        ox, oy = p["o"]
        rects = list(p["streets"]) + [(b[0], b[1]) + R.SIZES[b[2]] for b in p["b"]]
        for k in ("soil", "flowers", "water", "pond", "spring", "yard", "wall"):
            rects += [r[:4] for r in p.get(k, [])]
        rects += [(d[1], d[2], 2, 1) for d in p.get("decor", [])] + [(t[0], t[1], 1, 1) for t in p.get("trees", [])]
        rects += [(c[0], c[1], 3, 3) for c in p.get("caves", [])] + [r[:4] for r in p.get("fence", [])]
        for x, y, w, h in rects:
            f[max(0, oy + y):max(0, oy + y + h), max(0, ox + x):max(0, ox + x + w)] = True
    d = ndi.distance_transform_edt(~f)
    return d <= 1.6 + noise(5, 17, 2) * 0.9


def smooth_mask(cov, seed, amp=0.35, scale=7):
    """Coverage + noise -> natural outline."""
    f = ndi.gaussian_filter(cov, 0.8) - 0.5
    return f + noise(scale, seed) * amp * np.exp(-(f / 0.32) ** 2) > 0


def majority(m, n=1):
    """Remove one-tile bumps and gaps so shorelines read well."""
    k = np.ones((3, 3))
    for _ in range(n):
        c = ndi.convolve(m.astype(int), k, mode="nearest")
        m = np.where(c >= 6, True, np.where(c <= 3, False, m))
    return m


class Land:
    """All tile layers."""

    def __init__(self):
        self.rng = np.random.default_rng(303)
        self.flat = town_ground()                   # levelled town ground
        self.coast()
        self.biomes()
        self.heights()
        self.water()
        self.forests()

    # ------------------------------------------------------------------
    def coast(self):
        land = smooth_mask(inside(R.MAINLAND), 11, 0.5, 9)
        self.island = np.zeros((H, W), np.uint8)
        for i, (name, poly) in enumerate(R.ISLANDS.items()):
            m = smooth_mask(inside(poly), 40 + i, 0.3, 5)
            land |= m
            self.island[m] = i + 1
        land = majority(land, 2)
        lab, n = ndi.label(land)
        size = ndi.sum(land, lab, range(1, n + 1))
        for i, s in enumerate(size):
            if s < 9:
                land[lab == i + 1] = False
        hole, n = ndi.label(~land)
        sea = hole[0, 0]
        land |= (hole != sea)                         # no accidental lagoons
        self.land = land

    def biomes(self):
        jx, jy = noise(10, 21) * 5, noise(10, 22) * 5
        self.mat = np.full((H, W), CENTRE, np.uint8)
        for name, poly in R.BIOMES:
            cov = inside(poly)
            f = ndi.map_coordinates(ndi.gaussian_filter(cov, 1.0), [YY + jy, XX + jx], order=1, mode="nearest")
            self.mat[f > 0.5] = BIOME_ID[name]
        self.biome = self.mat.copy()

    def water(self):
        wm = np.zeros((H, W), bool)
        self.river = np.zeros((H, W), bool)
        jx, jy = noise(9, 31) * 1.6, noise(9, 32) * 1.6
        for name, pts in R.RIVERS.items():
            q = [R.P(x, y) + (w / 3.7,) for x, y, w in pts]
            d, w = line_dist(q)
            d = ndi.map_coordinates(d, [YY + jy, XX + jx], order=1, mode="nearest")
            m = d < np.maximum(w, 1.3)
            m[self.flat & (name != "lento")] &= False
            self.river |= m
            wm |= m
        for i, (name, poly) in enumerate(R.LAKES.items()):
            m = smooth_mask(inside(poly), 60 + i, 0.4, 6)
            wm |= m
        wm = majority(wm & self.land, 1)
        self.fresh = wm
        self.sea = ~self.land
        self.wet = self.sea | wm
        self.mat[self.wet] = WATER
        # beaches: gentle shores, chosen by noise; the south coast is mostly cliffs like in the picture
        dsea = ndi.distance_transform_edt(self.land)
        south = ndi.uniform_filter1d(np.roll(self.sea, -2, 0).astype(np.float32), 5, axis=0) * self.land
        want = noise(17, 71, 2) + 0.15 - 0.9 * (ndi.maximum_filter(south, 5) > 0.3)
        bay = np.zeros((H, W), bool)
        for x, y, r in ((226, 372, 12), (250, 790, 26), (410, 800, 16), (600, 745, 10), (1180, 470, 14), (880, 765, 12),
                        (150, 215, 10), (190, 700, 14), (1040, 850, 8), (300, 505, 9)):
            cx, cy = R.P(x, y)
            bay |= np.hypot(XX - cx, YY - cy) < r / 3.7 * 1.6
        isl = self.island > 0
        beach = self.land & ~self.wet & (dsea <= 2.4 + noise(6, 72) * 1.4) & ((want > 0.12) | bay | isl)
        beach &= ~np.isin(self.biome, (SNOW, ASH)) & ~self.flat
        beach = majority(beach, 1) & self.land & ~self.wet
        self.beach = beach
        self.mat[beach & (self.biome != DESERT)] = BEACH
        self.cliff_coast = np.zeros((H, W), bool)     # sea tiles that show a cliff face
        up = np.roll(self.land & ~beach, 1, 0)
        self.cliff_coast = self.sea & up

    def heights(self):
        hgt = np.ones((H, W), np.uint8)
        for i, (poly, h) in enumerate(R.PLATEAUS):
            m = smooth_mask(inside(poly), 80 + i, 0.45, 7) & self.land
            m = majority(m, 2)
            hgt[m] = np.maximum(hgt[m], h)
        # extra terraces scattered over the wilds
        n = noise(15, 91, 2)
        dsea = ndi.distance_transform_edt(self.land)
        extra = (n > 0.62) & (dsea > 6) & np.isin(self.biome, (SPRING, SUMMER, AUTUMN, CENTRE, DESERT))
        extra = majority(extra, 3)
        lab, k = ndi.label(extra)
        for i in range(1, k + 1):
            m = lab == i
            if m.sum() < 40:
                extra[m] = False
        hgt[extra & (hgt == 1)] = 2
        near_town = ndi.binary_dilation(self.flat, iterations=3)
        hgt[near_town] = 1
        for y in range(H - 1):                        # a terrace is at least two tiles deep
            thin = (hgt[y] > 1) & (hgt[y + 1] < hgt[y]) & (hgt[max(0, y - 1)] < hgt[y])
            hgt[y][thin] = hgt[y + 1][thin]
        self.hgt = hgt
        # mountains and the volcano cone are solid
        peak = np.zeros((H, W), bool)
        for i, poly in enumerate(R.MOUNTAINS):
            peak |= smooth_mask(inside(poly), 100 + i, 0.4, 6)
        self.peak = peak & self.land & ~self.flat
        (vx, vy), vr = R.VOLCANO
        self.vd = np.hypot((XX - vx), (YY - vy) * 1.12) + noise(8, 120) * 2.4

    def forests(self):
        f = np.zeros((H, W), np.float32)
        for i, (poly, dens) in enumerate(R.FORESTS):
            cov = inside(poly)
            f = np.maximum(f, ndi.gaussian_filter(cov, 1.6) * dens)
        n = noise(8, 140, 3)
        wood = f * 0.9 + n * 0.42 > 0.5
        stray = (noise(5, 141, 2) > 0.95) & np.isin(self.biome, (SPRING, SUMMER, AUTUMN, CENTRE, SNOW))
        self.forest_f = f
        self.wood = majority(wood | stray, 1) & self.land & ~self.wet & ~self.flat & ~self.beach
        self.wood &= ~np.isin(self.biome, (DESERT, ASH))


def route(cost, a, b):
    """Cheapest path between two tiles (4 neighbours)."""
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dist = {(ax, ay): 0.0}
    prev = {}
    q = [(0.0, ax, ay)]
    while q:
        d, x, y = heapq.heappop(q)
        if (x, y) == (bx, by):
            break
        if d > dist[(x, y)]:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if not (0 <= nx < W and 0 <= ny < H):
                continue
            nd = d + cost[ny, nx]
            if nd < dist.get((nx, ny), 1e18):
                dist[(nx, ny)] = nd
                prev[(nx, ny)] = (x, y)
                heapq.heappush(q, (nd + 0.3 * (abs(nx - bx) + abs(ny - by)) * 0, nx, ny))
    out = [(bx, by)]
    while out[-1] != (ax, ay):
        out.append(prev[out[-1]])
    return out[::-1]
