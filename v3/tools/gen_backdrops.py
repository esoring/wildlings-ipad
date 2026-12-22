"""Battle backgrounds, 1000 x 640 pixels, painted once at build time.

    python tools/gen_backdrops.py [folder for previews] [names...]   -> wildlings/assets/scenes.bin
"""
import json
import math
import os
import random
import struct
import sys
import zlib
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import flora_art as FA
import props_art as PA
from hd import mix
from world_paint import ALWAYS_SNOW, BAYER, GRASSES
from world_terrain import ASH, AUTUMN, BEACH, CENTRE, DESERT, MARSH, SNOW, SPRING, SUMMER

F = np.float32
W, H, HOR = 1000, 640, 246
OUT = os.path.join(ROOT, "wildlings", "assets", "scenes.bin")


def noise(w, h, sx, sy, seed, octaves=4):
    rng = np.random.default_rng(seed)
    out, amp = np.zeros((h, w), F), 1.0
    for _ in range(octaves):
        gw, gh = int(w / sx) + 4, int(h / sy) + 4
        g = rng.random((gh, gw)).astype(F)
        z = ndimage.zoom(g, ((h + 2 * sy) / gh + 0.01, (w + 2 * sx) / gw + 0.01), order=3 if max(sx, sy) > 3 else 1)[:h, :w]
        z = np.pad(z, ((0, h - z.shape[0]), (0, w - z.shape[1])), "edge") if z.shape != (h, w) else z
        out += z * amp
        amp *= 0.52
        sx, sy = max(1.5, sx / 2), max(1.5, sy / 2)
    out -= out.min()
    return out / out.max()


def bay(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


_tex = {}


def tile(seed, n=512):
    """A tileable noise texture for the ground."""
    if seed not in _tex:
        rng = np.random.default_rng(seed)
        out = np.zeros((n, n), F)
        for s, a in ((64, 1.0), (24, 0.8), (9, 0.6), (4, 0.5)):
            out += ndimage.gaussian_filter(rng.random((n, n)).astype(F), s / 2.6, mode="wrap") * s * a
        out -= out.mean()
        _tex[seed] = out / (out.std() * 2.4)
    return _tex[seed]


def ramp(t, cols, dither=1.0):
    """Colours of a ramp for tone values 0 .. len-1, with a fine dither between the steps."""
    c = np.array(cols, F)
    h, w = t.shape
    i = np.clip(np.floor(t + 0.5 + bay(h, w) * dither), 0, len(c) - 1).astype(int)
    return c[i]


class Pic:
    def __init__(self, seed):
        self.a = np.zeros((H, W, 3), F)
        self.rng = random.Random(seed)
        self.seed = seed
        self.glow = []

    # ------------------------------------------------------------ painting helpers
    def sky(self, cols, y1=HOR + 6, steps=14):
        n = len(cols)
        rows = [np.array(cols[min(n - 1, int(k * (n - 1) / steps))], F) * (1 - (k * (n - 1) / steps) % 1) + np.array(cols[min(n - 1, int(k * (n - 1) / steps) + 1)], F) * ((k * (n - 1) / steps) % 1)
                for k in range(steps + 1)]
        t = np.repeat(np.linspace(0, steps, y1)[:, None], W, 1).astype(F)
        self.a[:y1] = ramp(t, rows, 0.9)

    def clouds(self, light, shade, y0=10, y1=170, cover=0.52, sx=190, sy=52, seed=1):
        h = y1 - y0
        d = noise(W, h, sx, sy, self.seed * 7 + seed, 5)
        yy = np.linspace(0, 1, h)[:, None]
        d = d - (1 - np.sin(yy * math.pi)) * 0.28
        m = d > cover
        lit = d - np.roll(np.roll(d, 7, 0), 5, 1)
        t = 1.5 + lit * 16 + (d - cover) * 2.2
        cols = [mix(shade, light, k / 4) for k in range(5)]
        px = ramp(t, cols, 0.8)
        edge = (d > cover - 0.012) & ~m
        self.a[y0:y1][m] = px[m]
        self.a[y0:y1][edge] = self.a[y0:y1][edge] * 0.5 + np.array(light, F) * 0.5

    def ridge(self, base, amp, scale, cols, seed, snow=None, peak=1.0, y1=HOR + 14, detail=0.5):
        """A mountain chain; cols: four tones from dark to light, snow: height share with snow on top."""
        x = np.arange(W)
        n = noise(W, 8, scale, 8, self.seed * 13 + seed, 5)[4]
        n = np.abs(n - 0.5) * 2 if peak > 1 else n
        top = base - amp * (1 - n if peak > 1 else n) ** peak
        yy = np.arange(y1)[:, None]
        m = yy >= top[None, :]
        rock = noise(W, y1, 46, 60, self.seed * 17 + seed, 5)
        d = yy - top[None, :]
        slope = np.gradient(ndimage.gaussian_filter1d(top, 5))
        t = 1.4 - slope[None, :] * 1.2 + (rock - 0.5) * 4.6 * detail - np.clip(d / 180, 0, 1) * 0.5
        t += (rock - np.roll(rock, 3, 1)) * 22 * detail
        px = ramp(t, cols, 0.7)
        self.a[:y1][m] = px[m]
        if snow:
            lim = snow * amp * (0.55 + rock * 0.9)
            s = m & (d < lim)
            sp = ramp(1.6 - slope[None, :] * 1.6 + (rock - 0.5) * 3, [(150, 170, 206), (192, 208, 232), (226, 236, 248), (250, 252, 255)], 0.7)
            self.a[:y1][s] = sp[s]
        return top

    def hill(self, base, amp, scale, cols, seed, y1=HOR + 26):
        n = noise(W, 8, scale, 8, self.seed * 19 + seed, 3)[4]
        top = base - amp * n
        yy = np.arange(y1)[:, None]
        m = yy >= top[None, :]
        r = noise(W, y1, 30, 14, self.seed * 23 + seed, 4)
        t = 2.6 - np.clip((yy - top[None, :]) / 60, 0, 1) * 1.6 + (r - 0.5) * 2.6
        px = ramp(t, cols, 0.8)
        self.a[:y1][m] = px[m]
        return top

    def ground(self, cols, seed=1, power=1.0, arena=0.9, y0=HOR, base=2.0, fade=None, far=0.6):
        """Ground in perspective; cols: five tones."""
        h = H - y0
        y = np.arange(h)[:, None] + 9.0
        z = (h + 9.0) / y
        x = np.arange(W)[None, :] - W / 2
        t0, t1 = tile(seed), tile(seed + 50)
        u, v = (x * z * 0.62), np.repeat(z * 300, W, 1)
        n = t0[(v.astype(int)) % 512, (u.astype(int)) % 512] + 0.7 * t1[((v * 2.3).astype(int)) % 512, ((u * 2.3).astype(int)) % 512]
        k = np.clip(1.2 - (z - 1) / 14, 0.25, 1.0)
        t = base + n * 1.25 * power * k - (1 - y / (h + 9)) * 0.0
        e = ((x - 0) / 430.0) ** 2 + ((np.arange(h)[:, None] + y0 - 440) / 118.0) ** 2
        t = t + np.clip(1.25 - e, 0, 0.5) * 2 * arena
        t = t - np.clip((np.abs(x) - 360) / 320, 0, 1) * 0.8
        px = ramp(t, cols, 1.0)
        if fade:
            q = np.clip(1 - np.arange(h)[:, None] / (h * 0.34), 0, 1) * far
            q = np.floor(q * 6 + 0.5 + bay(h, W)) / 6
            px = px * (1 - q[..., None]) + np.array(fade, F) * q[..., None]
        self.a[y0:] = px
        return t

    def im(self):
        return Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8))

    def put(self, im):
        self.a = np.asarray(im.convert("RGB")).astype(F)

    def tufts(self, cols, n=700, size=1.0, spread=0.9, tall=1.0):
        im = self.im()
        d = ImageDraw.Draw(im)
        pts = sorted(self.rng.random() ** 0.8 for _ in range(n))
        for q in pts:
            x, y = self.rng.uniform(0, W), HOR + 8 + q * (H - HOR)
            e = ((x - W / 2) / 390) ** 2 + ((y - 440) / 96) ** 2
            if e < 1 and self.rng.random() < spread:
                continue
            s = (2 + q * 9) * size
            for k in range(3 + int(q * 3)):
                a = self.rng.uniform(-0.6, 0.6)
                l = s * self.rng.uniform(0.7, 1.3) * tall
                bx = x + (k - 2) * s * 0.22
                c = self.rng.choice(cols)
                d.line([(bx, y), (bx + math.sin(a) * l * 0.5, y - l * 0.6), (bx + math.sin(a) * l, y - l)], fill=tuple(c), width=1 + int(q * 2.2 * size))
        self.put(im)

    def dots(self, cols, n=260, size=1.0, spread=0.7):
        """Flowers, pebbles, leaves."""
        im = self.im()
        d = ImageDraw.Draw(im)
        for _ in range(n):
            q = self.rng.random() ** 0.8
            x, y = self.rng.uniform(0, W), HOR + 12 + q * (H - HOR)
            e = ((x - W / 2) / 390) ** 2 + ((y - 440) / 96) ** 2
            if e < 1 and self.rng.random() < spread:
                continue
            r = (0.8 + q * 2.6) * size
            c = self.rng.choice(cols)
            d.ellipse((x - r, y - r * 0.7 + 1, x + r, y + r * 0.7 + 1), fill=tuple(mix(c, (40, 40, 70), 0.45)))
            d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=tuple(c))
        self.put(im)

    def paste(self, rgba, x, y, tint=None, amt=0.0, shadow=0.0):
        """Picture with its foot at (x, y)."""
        a = np.asarray(rgba).astype(F)
        h, w = a.shape[:2]
        x0, y0 = int(x - w / 2), int(y - h)
        if shadow:
            self.shade(x, y - 3, w * 0.36, max(3, w * 0.07), shadow)
        sx0, sy0 = max(0, -x0), max(0, -y0)
        sx1, sy1 = min(w, W - x0), min(h, H - y0)
        if sx0 >= sx1 or sy0 >= sy1:
            return
        a = a[sy0:sy1, sx0:sx1]
        c = a[..., :3]
        if tint is not None:
            c = c * (1 - amt) + np.array(tint, F) * amt
        k = a[..., 3:] / 255
        t = self.a[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1]
        t[:] = t * (1 - k) + c * k

    def shade(self, x, y, rx, ry, k=0.3, col=(20, 18, 52)):
        yy, xx = np.mgrid[max(0, int(y - ry)):min(H, int(y + ry) + 1), max(0, int(x - rx)):min(W, int(x + rx) + 1)]
        e = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1
        s = np.s_[max(0, int(y - ry)):min(H, int(y + ry) + 1), max(0, int(x - rx)):min(W, int(x + rx) + 1)]
        t = self.a[s]
        t[e] = t[e] * (1 - k) + np.array(col, F) * k

    def tree(self, kind, var, s, x, y, S, tint=None, amt=0.0, flip=False, shadow=0.0):
        r = tree(kind, var, s, S)
        self.paste(r[:, ::-1] if flip else r, x, y, tint, amt, shadow)

    def prop(self, kind, var, s, under, x, y, S):
        self.paste(prop(kind, var, s, under, S), x, y, shadow=0.22)

    def thing(self, key, x, y, season=0, night=False, tint=None, amt=0.0, flip=False, k=1.0):
        r = thing(key, season, night)
        if k != 1.0:
            r = np.asarray(Image.fromarray(r).resize((int(r.shape[1] * k), int(r.shape[0] * k)), Image.LANCZOS if k < 1 else Image.NEAREST))
            r = r.copy()
            r[..., 3] = np.where(r[..., 3] > 110, 255, 0)
        self.paste(r[:, ::-1] if flip else r, x, y, tint, amt)

    def rows(self, kinds, s, y, S, n, tint, amt, seed, x0=-20, x1=W + 20, jitter=6, gap=None):
        rng = random.Random(self.seed * 31 + seed)
        spots = []
        for i in range(n):
            x = x0 + (x1 - x0) * (i + rng.uniform(-0.35, 0.35)) / max(1, n - 1)
            if gap and gap[0] < x < gap[1]:
                continue
            spots.append((y + rng.uniform(-jitter, jitter), x))
        for yy, x in sorted(spots):
            self.tree(rng.choice(kinds), rng.randrange(4), s, x, yy, S * rng.uniform(0.88, 1.12), tint, amt, rng.random() < 0.5)

    def water(self, y0, y1, cols, seed=3, glint=(255, 255, 255), k=0.02):
        h = y1 - y0
        y = np.arange(h)[:, None]
        z = 1 + y / 7.0
        n = noise(W, h, 70, 5, self.seed * 5 + seed, 4)
        t = 0.6 + y / h * (len(cols) - 1.4) + (n - 0.5) * 2.4
        px = ramp(t, cols, 0.9)
        self.a[y0:y1] = px
        rng = np.random.default_rng(seed)
        for _ in range(int(h * W * k / 14)):
            yy = rng.integers(0, h)
            l = int(3 + yy / h * 22 * rng.random())
            x = rng.integers(0, W - l)
            self.a[y0 + yy, x:x + l] = np.array(glint, F) * 0.75 + self.a[y0 + yy, x:x + l] * 0.25

    def rays(self, n, col, amt, seed=5, y1=430):
        """Slanting light through leaves or windows."""
        rng = random.Random(seed)
        for _ in range(n):
            x, w = rng.uniform(100, 900), rng.uniform(24, 70)
            yy = np.arange(0, y1)[:, None]
            xx = np.arange(W)[None, :]
            c = x - yy * 0.42
            m = np.clip(1 - np.abs(xx - c) / w, 0, 1) * np.clip(1 - yy / y1, 0, 1) * amt
            m = np.floor(m * 10 + 0.5 + bay(y1, W)) / 10
            self.a[:y1] += np.array(col, F) * np.clip(m, 0, 1)[..., None]

    def light(self, x, y, r, col, amt=0.5):
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
        m = np.clip(1 - d, 0, 1) ** 1.6 * amt
        m = np.floor(m * 12 + 0.5 + bay(H, W)) / 12
        self.a += np.array(col, F) * np.clip(m, 0, 1)[..., None]

    def poly(self, pts, col):
        im = self.im()
        ImageDraw.Draw(im).polygon(pts, fill=tuple(col))
        self.put(im)

    def lines(self, segs, col, w=1):
        im = self.im()
        d = ImageDraw.Draw(im)
        for s in segs:
            d.line(s, fill=tuple(col), width=w)
        self.put(im)


_cache = {}


def tree(kind, var, s, S):
    S = round(S * 5) / 5
    k = ("t", kind, var % 4, s, S)
    if k not in _cache:
        a = np.asarray(FA.draw(kind, var % 4, s, S).image())
        rows = np.where(a[..., 3].any(1))[0]
        cols = np.where(a[..., 3].any(0))[0]
        _cache[k] = a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return _cache[k]


def prop(kind, var, s, under, S):
    k = ("p", kind, var, s, under, S)
    if k not in _cache:
        a = np.asarray(PA.draw(kind, var, s, under, S).image())
        rows = np.where(a[..., 3].any(1))[0]
        cols = np.where(a[..., 3].any(0))[0]
        _cache[k] = a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    return _cache[k]


def thing(key, season=0, night=False):
    k = ("x", key, season, night)
    if k not in _cache:
        import pygame
        if not pygame.display.get_surface():
            pygame.display.init()
            pygame.display.set_mode((8, 8))
        from wildlings.land import things
        s = things.get(key, season, night)[0].convert_alpha()
        r = s.get_bounding_rect()
        s = s.subsurface(r)
        _cache[k] = np.frombuffer(pygame.image.tobytes(s, "RGBA"), np.uint8).reshape(r.h, r.w, 4).copy()
    return _cache[k]


SCENES = {}


def scene(*names):
    def deco(fn):
        for i, n in enumerate(names):
            SCENES[n] = (fn, i)
        return fn
    return deco


SKY = {0: [(86, 158, 236), (142, 200, 248), (206, 234, 250), (244, 246, 236)], 1: [(56, 140, 232), (110, 186, 246), (182, 226, 250), (240, 246, 232)],
       2: [(106, 142, 212), (172, 184, 222), (240, 208, 180), (252, 226, 178)], 3: [(120, 158, 214), (166, 194, 228), (210, 224, 240), (238, 242, 248)]}
FARM = {0: (188, 214, 236), 1: (178, 212, 238), 2: (226, 204, 186), 3: (214, 226, 242)}


@scene("meadow0", "meadow1", "meadow2", "meadow3")
def meadow(p, s):
    p.sky(SKY[s])
    p.clouds((255, 255, 255), FARM[s], cover=(0.54, 0.6, 0.5, 0.48)[s])
    f = FARM[s]
    m = [mix(c, f, 0.62) for c in ((86, 96, 140), (112, 124, 166), (146, 158, 190), (182, 192, 214))]
    p.ridge(214, 92, 210, m, 2, 0.5 if s in (0, 3) else 0.22, 1.5)
    g = (GRASSES[SPRING], GRASSES[SUMMER], GRASSES[AUTUMN], GRASSES[SPRING])[s][s]
    p.hill(224, 36, 260, [mix(c, f, 0.46) for c in g[:4]], 4)
    kinds = (("cherry", "birch", "oak"), ("oak", "oak", "birch"), ("maple", "oak", "birch"), ("pine", "birch", "oak"))[s]
    p.rows(kinds, s, 236, 0.6, 30, f, 0.34, 3)
    p.hill(250, 20, 330, [mix(c, f, 0.2) for c in g[:4]], 5)
    p.ground(g, 1, 0.9, 0.9, y0=HOR, fade=mix(g[3], f, 0.3), far=0.5)
    p.rows(kinds, s, 262, 1.2, 9, f, 0.12, 8, gap=(260, 760))
    p.tufts([g[1], g[1], g[2], g[4]] if s != 3 else [g[0], g[1], (150, 160, 170)], 560)
    if s != 3:
        p.dots(([(255, 170, 200), (255, 250, 240), (250, 214, 90)], [(250, 220, 80), (250, 250, 240), (240, 100, 80)], [(226, 120, 50), (240, 180, 70), (190, 80, 50)])[s], 300, 0.9)
    p.prop("rock", 0, s, SNOW if s == 3 else SPRING, 108, 372, 2.6)
    p.prop("bush", 1, s, SNOW if s == 3 else SPRING, 910, 360, 3.0)
    p.tree(kinds[0], 1, s, 26, 400, 3.4, shadow=0.24)
    p.tree(kinds[1], 2, s, 984, 420, 3.6, flip=True, shadow=0.24)


@scene("forest0", "forest1", "forest2", "forest3")
def forest(p, s):
    far = ((150, 200, 170), (120, 186, 150), (226, 190, 140), (196, 214, 234))[s]
    p.a[:] = far
    p.sky([mix(far, (255, 255, 240), 0.35), far, mix(far, (60, 110, 100), 0.2)], HOR + 20)
    kinds = (("oak", "birch", "pine", "cherry"), ("oak", "oak", "pine", "birch"), ("maple", "oak", "birch", "pine"), ("pine", "pine", "oak", "birch"))[s]
    g = (GRASSES[SPRING][0], GRASSES[SPRING][1], GRASSES[AUTUMN][2], GRASSES[SPRING][3])[s]
    g = [mix(c, (20, 50, 60), 0.16 if s != 3 else 0.06) for c in g]
    im = p.im()
    d = ImageDraw.Draw(im)
    for lay, (n, w, amt) in enumerate(((34, 7, 0.62), (22, 13, 0.4))):
        for k in range(n):
            x = (k + p.rng.uniform(0.1, 0.9)) * W / n
            c = mix((70, 56, 60), far, amt)
            d.rectangle((x, 0, x + w * p.rng.uniform(0.7, 1.3), HOR + 10 + lay * 6), fill=tuple(c))
            d.rectangle((x, 0, x + 2 + lay, HOR + 10 + lay * 6), fill=tuple(mix(c, (255, 250, 220), 0.16)))
    p.put(im)
    p.rows(kinds, s, 226, 1.0, 24, far, 0.46, 3)
    p.ground(g, 5, 1.2, 0.8, y0=HOR - 4, fade=mix(g[2], far, 0.5), far=0.6)
    p.rows(kinds, s, 262, 1.7, 13, far, 0.2, 7, jitter=10)
    p.rows(kinds, s, 292, 2.4, 8, far, 0.05, 9, gap=(170, 830))
    p.tufts([g[0], g[1], g[2], g[4]], 640, 1.1)
    p.dots(([(250, 240, 250), (190, 160, 240)], [(250, 240, 200), (150, 200, 250)], [(230, 120, 50), (196, 80, 44), (240, 190, 80)], [(255, 255, 255)])[s], 320)
    for x, y, k in ((160, 380, 0), (846, 372, 1), (90, 470, 2)):
        p.prop("mushroom" if s != 3 else "rock", k, s, SNOW if s == 3 else SPRING, x, y, 2.4)
    p.prop("stump", 0, s, SNOW if s == 3 else SPRING, 930, 470, 3.0)
    p.tree(kinds[0], 0, s, 4, 470, 4.4, shadow=0.24)
    p.tree(kinds[2], 3, s, 1000, 440, 4.2, flip=True, shadow=0.24)
    if s != 3:
        p.rays(5, (255, 244, 190), 0.17)


@scene("coast")
def coast(p, s):
    p.sky([(64, 150, 234), (120, 196, 246), (190, 232, 250), (238, 248, 240)], 206)
    p.clouds((255, 255, 255), (186, 214, 240), 20, 160, 0.56)
    p.hill(206, 16, 180, [mix(c, (190, 222, 240), 0.5) for c in GRASSES[SUMMER][1][:4]], 3, 208)
    p.water(200, 330, [(120, 206, 232), (84, 186, 226), (52, 156, 214), (60, 176, 214), (120, 220, 226)], 3)
    p.thing("lighthouse:white:0", 760, 222, 1, tint=(190, 222, 240), amt=0.18, k=0.7)
    sand = [(196, 158, 104), (220, 186, 126), (240, 212, 152), (250, 228, 174), (255, 242, 204)]
    keep = p.a[:330].copy()
    p.ground(sand, 9, 0.8, 0.7, y0=280)
    x = np.arange(W)
    edge = 306 + np.sin(x / 90) * 8 + np.sin(x / 37 + 1) * 4 + np.abs(x - 500) / 500 * -16
    yy = np.arange(330)[:, None]
    m = yy < edge
    p.a[:330][m] = keep[m]
    for o, c in ((0, (255, 255, 255)), (3, (236, 250, 250)), (7, (204, 176, 126)), (10, (214, 186, 134))):
        for k in range(3):
            p.a[np.clip(edge + o + k, 0, H - 1).astype(int), x] = c
    p.dots([(255, 250, 240), (250, 190, 170), (180, 150, 110)], 160, 0.9)
    p.prop("shell", 0, 1, BEACH, 250, 400, 2.2)
    p.prop("rock", 2, 1, BEACH, 890, 372, 3.2)
    p.tufts([(130, 170, 80), (164, 196, 96), (100, 140, 70)], 60, 1.6)
    p.tree("palm", 0, 1, 60, 430, 4.0, shadow=0.24)
    p.tree("palm", 2, 1, 966, 452, 4.4, flip=True, shadow=0.24)


@scene("marsh")
def marsh(p, s):
    f = (150, 180, 170)
    p.sky([(110, 146, 156), (146, 176, 170), (190, 206, 178), (214, 218, 176)])
    p.clouds((206, 218, 204), (140, 164, 164), 0, 170, 0.42)
    p.hill(236, 34, 220, [mix(c, f, 0.5) for c in GRASSES[MARSH][0][:4]], 2)
    p.rows(("willow", "dead", "willow"), 0, 238, 0.8, 18, f, 0.42, 4)
    g = GRASSES[MARSH][0]
    t = p.ground(g, 12, 1.1, 0.8, fade=mix(g[2], f, 0.5), far=0.6)
    h = H - HOR
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    n = tile(77)[(np.repeat(z * 150, W, 1)).astype(int) % 512, (x * z * 0.36).astype(int) % 512]
    e = (x / 400.0) ** 2 + ((np.arange(h)[:, None] + HOR - 440) / 112.0) ** 2
    m = (n > 0.16) & (e > 1.02)
    w = ramp(1.5 + n * 2 + noise(W, h, 60, 4, 8, 3) * 1.6, [(48, 88, 96), (66, 114, 112), (92, 142, 128), (132, 176, 146)], 0.9)
    p.a[HOR:][m] = w[m]
    rim = m & ~ndimage.binary_erosion(m, iterations=2)
    p.a[HOR:][rim] = np.array((60, 84, 58), F)
    p.rows(("willow", "dead"), 0, 268, 1.6, 9, f, 0.2, 9, gap=(240, 780))
    p.tufts([g[0], g[1], g[3], (150, 160, 80)], 420, 1.4, 1.0, 1.4)
    p.thing("reeds:0", 190, 420) if False else None
    p.tree("willow", 1, 0, 40, 420, 3.8, shadow=0.2)
    p.tree("dead", 2, 0, 962, 430, 4.2, flip=True, shadow=0.2)
    p.prop("mushroom", 1, 0, MARSH, 846, 400, 2.6)
    p.prop("logs1", 0, 0, MARSH, 160, 500, 2.8)


@scene("autumn")
def autumn(p, s):
    f = (238, 206, 176)
    p.sky([(96, 134, 208), (164, 176, 220), (246, 206, 170), (255, 224, 166)])
    p.clouds((255, 244, 226), (226, 186, 186), 10, 180, 0.5)
    p.ridge(220, 74, 260, [mix(c, f, 0.55) for c in ((120, 80, 110), (150, 104, 120), (190, 140, 130), (220, 176, 150))], 2, None, 1.2)
    g = GRASSES[AUTUMN][2]
    p.hill(226, 50, 300, [mix(c, f, 0.4) for c in g[:4]], 4)
    p.thing("windmill:red:0", 700, 214, 2, tint=f, amt=0.24, k=0.8)
    p.thing("blades:0", 700, 196, 2, tint=f, amt=0.24, k=0.8)
    p.rows(("maple", "oak", "maple"), 2, 240, 0.7, 24, f, 0.28, 5)
    p.hill(252, 24, 380, [mix(c, f, 0.16) for c in g[:4]], 6)
    p.ground(g, 3, 1.0, 0.9, fade=mix(g[3], f, 0.3), far=0.5)
    p.rows(("maple", "birch"), 2, 266, 1.4, 8, f, 0.1, 8, gap=(250, 770))
    p.tufts([g[0], g[1], g[3], (240, 214, 130)], 620, 1.1, 0.9, 1.2)
    p.dots([(226, 100, 44), (240, 160, 60), (190, 70, 44)], 420, 1.1, 0.4)
    p.thing("pumpkin:0", 120, 402, 2)
    p.thing("pumpkin:0", 160, 416, 2)
    p.tree("maple", 0, 2, 20, 420, 3.8, shadow=0.24)
    p.tree("maple", 1, 2, 990, 430, 3.8, flip=True, shadow=0.24)


@scene("desert")
def desert(p, s):
    f = (250, 222, 180)
    p.sky([(70, 140, 220), (140, 190, 232), (232, 220, 200), (255, 232, 186)])
    p.clouds((255, 252, 240), (232, 212, 200), 10, 110, 0.62)
    p.ridge(212, 74, 170, [mix(c, f, 0.4) for c in ((150, 84, 70), (184, 112, 80), (214, 144, 96), (236, 180, 126))], 2, None, 0.8, detail=0.35)
    sand = [(190, 132, 78), (216, 164, 98), (238, 196, 126), (248, 214, 150), (255, 232, 180)]
    p.hill(232, 30, 180, [mix(c, f, 0.3) for c in sand[:4]], 4)
    for x, k in ((262, 0.7), (700, 0.8), (748, 0.62)):
        p.thing("pillar:0", x, 246, tint=f, amt=0.3, k=k)
    p.hill(250, 22, 260, sand[:4], 5)
    p.ground(sand, 21, 0.7, 0.6)
    h = H - HOR
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    r = np.sin(z * 60 + np.sin(x * z * 0.02) * 1.6 + tile(5)[(z * 90).astype(int).repeat(W, 1) % 512, (x * z * 0.3).astype(int) % 512] * 3)
    p.a[HOR:][r > 0.86] = p.a[HOR:][r > 0.86] * 0.93
    p.dots([(170, 120, 80), (140, 96, 70), (255, 240, 200)], 160, 0.8)
    p.prop("rock", 1, 1, DESERT, 130, 390, 3.4)
    p.prop("bones", 0, 1, DESERT, 860, 384, 3.0)
    p.tree("cactus", 1, 1, 50, 440, 3.8, shadow=0.24)
    p.tree("cactus", 2, 1, 950, 452, 4.2, flip=True, shadow=0.24)


@scene("volcano")
def volcano(p, s):
    p.sky([(58, 34, 64), (120, 50, 66), (206, 92, 60), (250, 160, 80)])
    p.clouds((150, 90, 96), (76, 48, 70), 0, 190, 0.42, 170, 60)
    im = p.im()
    d = ImageDraw.Draw(im)
    d.polygon([(330, 256), (452, 96), (480, 104), (520, 104), (552, 92), (700, 256)], fill=(70, 46, 62))
    p.put(im)
    rock = noise(W, 256, 40, 60, 5, 5)
    yy, xx = np.mgrid[0:256, 0:W]
    m = np.all(np.abs(p.a[:256] - np.array((70, 46, 62), F)) < 2, axis=2)
    t = 1.6 + (rock - 0.5) * 5 - (xx - 500) / 130.0 * 0.7 + (rock - np.roll(rock, 3, 1)) * 26
    p.a[:256][m] = ramp(t, [(46, 32, 50), (70, 46, 62), (98, 62, 72), (134, 84, 82)], 0.8)[m]
    lava = m & (np.abs(xx - 504 - np.sin(yy / 17) * 14 - np.sin(yy / 7) * 4) < 3 + yy / 40)
    p.a[:256][lava] = np.array((255, 150, 50), F)
    core = m & (np.abs(xx - 504 - np.sin(yy / 17) * 14 - np.sin(yy / 7) * 4) < yy / 70)
    p.a[:256][core] = np.array((255, 226, 120), F)
    p.light(504, 96, 130, (255, 130, 50), 0.7)
    p.ridge(244, 60, 90, [(38, 28, 44), (56, 38, 54), (80, 52, 64), (110, 70, 74)], 3, None, 0.8)
    ash = [(58, 46, 58), (80, 64, 74), (104, 86, 92), (126, 106, 108), (152, 130, 126)]
    p.ground(ash, 31, 1.2, 0.9, fade=(150, 80, 66), far=0.6)
    h = H - HOR
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    n = np.abs(tile(91)[(np.repeat(z * 210, W, 1)).astype(int) % 512, (x * z * 0.5).astype(int) % 512])
    e = (x / 400.0) ** 2 + ((np.arange(h)[:, None] + HOR - 440) / 108.0) ** 2
    k = np.clip((e - 1) * 1.6, 0, 1)
    for lim, c in ((0.075, (150, 44, 40)), (0.05, (246, 110, 40)), (0.022, (255, 220, 110))):
        m = n < lim * k
        p.a[HOR:][m] = np.array(c, F)
    p.dots([(60, 46, 56), (160, 140, 136)], 160, 1.0)
    for x, y, v, S in ((70, 390, 0, 4.4), (150, 356, 1, 2.4), (930, 400, 2, 4.4), (850, 352, 3, 2.6)):
        p.prop("rock", v, 1, ASH, x, y, S)


@scene("snow")
def snow(p, s):
    f = (206, 222, 242)
    p.sky([(76, 116, 194), (128, 166, 222), (184, 208, 238), (232, 238, 248)])
    p.clouds((250, 252, 255), (190, 206, 234), 10, 170, 0.56)
    m = [mix(c, f, 0.36) for c in ((74, 90, 140), (100, 118, 168), (138, 156, 198), (184, 200, 226))]
    p.ridge(226, 150, 190, m, 2, 0.75, 1.7)
    g = ALWAYS_SNOW[0]
    p.hill(236, 34, 260, [mix(c, f, 0.3) for c in g[:4]], 4)
    p.rows(("pine",), 3, 240, 0.7, 32, f, 0.32, 5)
    p.ground(g, 14, 0.9, 0.5, fade=(236, 242, 250), far=0.4, base=2.2)
    p.rows(("pine",), 3, 268, 1.5, 11, f, 0.1, 8, gap=(230, 790))
    p.tufts([(150, 170, 196), (126, 150, 180)], 90, 1.1)
    p.prop("rock", 0, 3, SNOW, 134, 384, 3.0)
    p.thing("snowman:0", 846, 372, 3)
    p.tree("pine", 1, 3, 40, 440, 4.4, shadow=0.16)
    p.tree("pine", 2, 3, 970, 440, 4.6, flip=True, shadow=0.16)


def cavern(p, dark, wall, floor, gems, seed, icy=False):
    p.a[:] = dark
    r = noise(W, HOR + 60, 60, 70, seed, 5)
    yy, xx = np.mgrid[0:HOR + 60, 0:W]
    hole = ((xx - 500) / 300.0) ** 2 + ((yy - 210) / 120.0) ** 2 + (r - 0.5) * 0.9
    t = np.clip(hole * 1.7, 0, 3.2) + (r - 0.5) * 3 + (r - np.roll(r, 3, 1)) * 24
    p.a[:HOR + 60] = ramp(t, wall, 0.9)
    m = hole < 0.55
    p.a[:HOR + 60][m] = ramp(1.0 + (r - 0.5) * 2 - hole, [mix(dark, wall[0], 0.3), mix(dark, wall[1], 0.4), mix(dark, wall[1], 0.7)], 0.9)[m]
    p.ground(floor, seed + 3, 1.2, 1.0, y0=HOR + 4)
    im = p.im()
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    for _ in range(34):
        x, l, w = rng.uniform(0, W), rng.uniform(24, 130), rng.uniform(7, 20)
        if 300 < x < 700:
            l *= 0.6
        c = wall[rng.randrange(1, 3)]
        d.polygon([(x - w, 0), (x + w, 0), (x + rng.uniform(-3, 3), l)], fill=tuple(mix(c, dark, 0.35)))
        d.polygon([(x - w, 0), (x - w * 0.1, 0), (x + rng.uniform(-2, 1), l)], fill=tuple(c))
        if icy:
            d.line([(x - w * 0.5, 0), (x - 1, l * 0.8)], fill=(236, 250, 255), width=2)
    p.put(im)
    for x, y, v, S in ((60, 380, 0, 4.0), (170, 330, 1, 2.6), (930, 392, 2, 4.2), (840, 330, 3, 2.4)):
        p.prop("rock", v, 1, SNOW if icy else SPRING, x, y, S)
    for (x, y, key, c, k) in gems:
        p.thing(key, x, y, k=k)
        p.light(x, y - 24 * k, 120, c, 0.4)


@scene("cave")
def cave(p, s):
    cavern(p, (30, 26, 48), [(54, 46, 74), (74, 64, 94), (98, 86, 116), (130, 116, 142)], [(62, 54, 76), (82, 72, 94), (106, 94, 114), (128, 116, 134), (156, 144, 158)],
           [(214, 340, "crystal:0", (90, 120, 250), 2), (806, 350, "crystal:1", (200, 90, 220), 2), (640, 262, "crystal:0", (90, 120, 250), 1)], 4)


@scene("ice")
def ice(p, s):
    cavern(p, (28, 52, 96), [(60, 100, 152), (88, 138, 188), (130, 182, 220), (190, 226, 246)], [(112, 158, 204), (146, 190, 226), (180, 216, 240), (210, 234, 248), (242, 250, 255)],
           [(200, 340, "ice:0", (120, 200, 255), 2), (816, 346, "ice:0", (120, 200, 255), 2), (360, 262, "ice:0", (120, 200, 255), 1)], 9, True)


@scene("ruins")
def ruins(p, s):
    f = (222, 206, 214)
    p.sky([(70, 74, 150), (140, 118, 180), (232, 170, 170), (252, 212, 176)])
    p.clouds((255, 226, 214), (180, 140, 190), 10, 170, 0.52)
    p.ridge(226, 70, 200, [mix(c, f, 0.4) for c in ((110, 80, 120), (140, 106, 136), (176, 140, 152), (212, 178, 172))], 2, None, 1.0)
    p.thing("temple:sand:0", 500, 262, 1, tint=(210, 170, 180), amt=0.22)
    st = [(142, 118, 116), (170, 146, 134), (200, 176, 154), (220, 200, 176), (240, 224, 200)]
    p.ground(st, 8, 0.8, 0.5)
    h = H - HOR
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    v = z * 5.4
    u = x * z / 88.0
    row = np.floor(v)
    gapv, gapu = np.abs(v - row - 0.5) > 0.47, np.abs((u + row * 0.5) % 1 - 0.5) > 0.476
    m = (gapv | gapu) & (np.arange(h)[:, None] > 10)
    p.a[HOR:][m] = p.a[HOR:][m] * 0.76
    p.tufts([(120, 140, 80), (150, 166, 96)], 120, 1.0)
    for x, y, k in ((120, 330, 1), (214, 300, 1), (790, 300, 1), (884, 334, 1)):
        p.thing("pillar:0", x, y, k=k)
    p.thing("pillar:0", 46, 440, k=2)
    p.thing("obelisk:0", 956, 446, k=2)
    p.prop("rock", 1, 1, DESERT, 190, 372, 2.6)
    p.prop("rock", 3, 1, DESERT, 820, 366, 2.6)


@scene("hush")
def hush(p, s):
    wall = [(44, 46, 66), (58, 62, 84), (74, 80, 104), (96, 104, 130)]
    p.a[:] = wall[1]
    yy, xx = np.mgrid[0:HOR + 10, 0:W]
    t = 1.2 + np.sin(xx / 16.0) * 0.25 + (yy / 256.0) * 1.0
    p.a[:HOR + 10] = ramp(t, wall, 0.8)
    im = p.im()
    d = ImageDraw.Draw(im)
    for k in range(9):
        x = 40 + k * 116
        d.rectangle((x - 9, 0, x + 9, HOR + 10), fill=(86, 94, 120))
        d.rectangle((x - 9, 0, x - 5, HOR + 10), fill=(126, 136, 164))
        d.rectangle((x + 6, 0, x + 9, HOR + 10), fill=(56, 60, 84))
    for k in range(8):
        x = 98 + k * 116
        d.polygon([(x - 26, 16), (x + 26, 16), (x + 26, 150), (x, 170), (x - 26, 150)], fill=(108, 90, 140))
        d.polygon([(x - 26, 16), (x - 20, 16), (x - 20, 154), (x - 26, 150)], fill=(140, 122, 172))
        d.rectangle((x - 13, 76, x + 13, 82), fill=(232, 232, 246))        # the rest: a bar hanging from a line
        d.rectangle((x - 7, 82, x + 7, 90), fill=(232, 232, 246))
    d.rectangle((0, 226, W, 232), fill=(120, 128, 156))
    d.rectangle((0, HOR, W, HOR + 12), fill=(40, 42, 60))
    p.put(im)
    fl = [(60, 64, 86), (76, 82, 104), (94, 102, 126), (114, 122, 146), (146, 154, 178)]
    p.ground(fl, 6, 0.35, 0.8, y0=HOR + 10)
    h = H - HOR - 10
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    m = (np.abs((z * 6) % 1 - 0.5) > 0.475) | (np.abs((x * z / 120.0) % 1 - 0.5) > 0.482)
    p.a[HOR + 10:][m] = p.a[HOR + 10:][m] * 0.78
    c = ((np.floor(z * 6) + np.floor(x * z / 120.0)) % 2).astype(bool)
    p.a[HOR + 10:][c] = p.a[HOR + 10:][c] * 1.05
    for x in (110, 890):
        p.thing("mute:0", x, 352, k=1.6 if False else 2)
        p.light(x, 270, 150, (150, 120, 250), 0.3)
    for x in (300, 700):
        p.light(x, 60, 260, (200, 210, 255), 0.16)


@scene("refrain")
def refrain(p, s):
    f = (240, 214, 240)
    p.sky([(76, 92, 196), (146, 140, 226), (226, 176, 226), (255, 220, 214)])
    im = p.im()
    d = ImageDraw.Draw(im)
    for _ in range(120):
        x, y = p.rng.uniform(0, W), p.rng.uniform(0, 150) ** 1.0
        d.point((x, y), fill=(255, 255, 255))
    p.put(im)
    p.clouds((255, 240, 250), (206, 170, 226), 40, 236, 0.5, 210, 46)
    p.water(214, 262, [(196, 170, 230), (166, 160, 232), (140, 160, 236), (170, 196, 244)], 5)
    g = [(76, 150, 140), (98, 178, 152), (130, 206, 166), (168, 226, 182), (220, 246, 206)]
    p.hill(254, 16, 300, [mix(c, f, 0.3) for c in g[:4]], 4)
    p.ground(g, 2, 0.9, 0.9, fade=(210, 220, 220), far=0.5)
    for x, y, k in ((330, 268, 0.6), (420, 262, 0.5), (584, 262, 0.5), (676, 268, 0.6)):
        p.thing("lyrestone:0", x, y, tint=f, amt=0.2, k=k)
    p.thing("lyrestone:0", 90, 372, k=1)
    p.thing("lyrestone:0", 910, 376, k=1, flip=True)
    p.tufts([g[0], g[1], g[4], (250, 230, 150)], 520)
    p.dots([(255, 250, 220), (255, 190, 220), (190, 200, 255)], 420, 1.0, 0.5)
    p.tree("cherry", 0, 0, 4, 436, 3.6, shadow=0.2)
    p.tree("cherry", 2, 0, 1000, 440, 3.8, flip=True, shadow=0.2)
    p.light(500, 240, 420, (255, 230, 200), 0.2)


@scene("city", "cityw")
def city(p, s):
    se = 3 if s else 0
    p.sky(SKY[3] if s else [(74, 150, 234), (130, 194, 248), (200, 232, 250), (244, 246, 232)])
    p.clouds((255, 255, 255), (190, 212, 236), 10, 150, 0.55)
    p.rows(("oak", "birch") if not s else ("pine",), se, 236, 1.0, 16, (190, 212, 236), 0.4, 3)
    row = [("house:blue:0", 90), ("shop:blue:0", 262), ("clocktower:rust:0", 392), ("cafe:brick:0", 508), ("house:red:0", 664), ("inn:rust:0", 868)] if not s else \
        [("house:slate:0", 90), ("shop:blue:0", 262), ("house:blue:0", 436), ("lodge:green:0", 640), ("house:slate:0", 850)]
    for k, x in row:
        p.thing(k, x, 266, se)
    p.a[HOR:HOR + 16] = np.array((206, 214, 230) if s else (150, 146, 160), F)
    c = [(150, 146, 158), (172, 168, 178), (194, 190, 198), (212, 208, 214), (232, 228, 230)] if not s else [(176, 186, 206), (200, 210, 226), (222, 230, 242), (238, 243, 250), (252, 253, 255)]
    p.ground(c, 6, 0.4, 0.5, y0=HOR + 14)
    h = H - HOR - 14
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    v = z * 9
    row = np.floor(v)
    m = ((np.abs(v - row - 0.5) > 0.45) | (np.abs((x * z / 52.0 + row * 0.5) % 1 - 0.5) > 0.465)) & (np.arange(h)[:, None] > 14)
    p.a[HOR + 14:][m] = p.a[HOR + 14:][m] * (0.86 if not s else 0.94)
    p.thing("streetlamp:0", 150, 356, se, k=1)
    p.thing("streetlamp:0", 850, 356, se, k=1)
    p.thing("flowerbed:0", 240, 324, se)
    p.thing("flowerbed:0", 760, 324, se)
    p.thing("barrels:0", 50, 404, se, k=2)
    p.thing("crates:0", 960, 410, se, k=2)


@scene("stage")
def stage(p, s):
    im = Image.new("RGB", (W, H), (60, 20, 44))
    d = ImageDraw.Draw(im)
    for k in range(50):
        x = k * 20
        c = [(120, 26, 52), (154, 36, 62), (186, 52, 74), (154, 36, 62)][k % 4]
        d.rectangle((x, 0, x + 20, HOR + 24), fill=c)
    for k in range(9):
        x = k * 125
        d.pieslice((x - 10, -76, x + 135, 70), 0, 180, fill=(214, 160, 70))
        d.pieslice((x - 4, -80, x + 129, 62), 0, 180, fill=(140, 30, 56))
        d.pieslice((x + 14, -80, x + 111, 44), 0, 180, fill=(170, 44, 68))
    p.put(im)
    w = [(132, 84, 58), (158, 104, 68), (184, 126, 80), (206, 150, 96), (232, 184, 124)]
    p.ground(w, 7, 0.5, 0.9, y0=HOR + 20)
    h = H - HOR - 20
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    m = np.abs((x * z / 60.0) % 1 - 0.5) > 0.472
    p.a[HOR + 20:][m] = p.a[HOR + 20:][m] * 0.72
    m = np.abs((z * 7 + np.floor(x * z / 60.0) * 0.37) % 1 - 0.5) > 0.488
    p.a[HOR + 20:][m] = p.a[HOR + 20:][m] * 0.76
    for x0, x1 in ((300, 330), (700, 670)):
        yy, xx = np.mgrid[0:H, 0:W]
        c = x0 + (x1 - x0) * yy / 440
        k = np.clip(1 - np.abs(xx - c) / (24 + yy * 0.36), 0, 1) * np.clip((500 - yy) / 90, 0, 1)
        k = np.floor(np.minimum(k * 1.6, 1) * 8 + 0.5 + bay(H, W)) / 8
        p.a += np.array((255, 240, 190), F) * np.clip(k, 0, 1)[..., None] * 0.2
    p.thing("piano:0", 130, 372, k=2)
    p.thing("harp:0", 880, 378, k=2)
    p.thing("drums:0", 770, 312, k=1)
    p.thing("cello:0", 240, 312, k=1)


@scene("sea")
def sea(p, s):
    p.sky([(24, 28, 76), (40, 50, 112), (74, 84, 150), (126, 130, 180)], 220)
    im = p.im()
    d = ImageDraw.Draw(im)
    for _ in range(170):
        x, y = p.rng.uniform(0, W), p.rng.uniform(0, 190)
        d.point((x, y), fill=(255, 255, 255) if p.rng.random() < 0.6 else (180, 190, 240))
        if p.rng.random() < 0.1:
            d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill=(150, 160, 220))
    d.ellipse((730, 34, 794, 98), fill=(250, 246, 222))
    for x, y, r in ((750, 54, 7), (772, 72, 9), (766, 48, 4)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(228, 220, 200))
    p.put(im)
    p.light(762, 66, 190, (190, 200, 255), 0.35)
    p.clouds((120, 126, 176), (60, 66, 120), 90, 200, 0.6)
    p.water(206, 300, [(66, 78, 142), (48, 62, 124), (36, 50, 106), (44, 62, 122)], 3, (150, 170, 226))
    yy, xx = np.mgrid[206:300, 0:W]
    n = noise(W, 94, 26, 3, 9, 3)
    m = (np.abs(xx - 762) < 14 + (yy - 206) * 0.42) & (n > 0.54)
    p.a[206:300][m] = np.array((226, 226, 230), F)
    w = [(92, 64, 62), (114, 80, 70), (138, 98, 80), (160, 118, 92), (188, 146, 112)]
    p.ground(w, 7, 0.6, 0.9, y0=292)
    h = H - 292
    y = np.arange(h)[:, None] + 9.0
    z = (h + 9.0) / y
    x = np.arange(W)[None, :] - W / 2
    m = np.abs((x * z / 54.0) % 1 - 0.5) > 0.472
    p.a[292:][m] = p.a[292:][m] * 0.66
    m = np.abs((z * 6 + np.floor(x * z / 54.0) * 0.41) % 1 - 0.5) > 0.487
    p.a[292:][m] = p.a[292:][m] * 0.7
    im = p.im()
    d = ImageDraw.Draw(im)
    for k in range(18):
        x = 10 + k * 58
        d.rectangle((x, 244, x + 9, 304), fill=(122, 84, 70))
        d.rectangle((x, 244, x + 3, 304), fill=(164, 118, 92))
    d.rectangle((0, 238, W, 250), fill=(146, 102, 82))
    d.rectangle((0, 238, W, 241), fill=(196, 150, 116))
    d.rectangle((0, 296, W, 306), fill=(108, 74, 66))
    p.put(im)
    p.thing("barrels:0", 96, 396, k=2)
    p.thing("crates:0", 924, 400, k=2)
    p.thing("mast:0", 60, 470, k=2)
    p.light(96, 330, 200, (255, 190, 110), 0.3)
    p.light(900, 330, 200, (255, 190, 110), 0.22)


def make(name):
    fn, v = SCENES[name]
    p = Pic(sum(map(ord, name)) % 97 + 3)
    fn(p, v)
    im = p.im()
    q = im.quantize(255, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = (q.getpalette() + [0] * 768)[:768]
    raw = bytes(pal) + q.tobytes()
    return name, zlib.compress(raw, 9), im


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    names = sys.argv[2:] or list(SCENES)
    with get_context("fork").Pool(4) as pool:
        res = pool.map(make, names, chunksize=1)
    if folder:
        for n, _, im in res:
            im.save(os.path.join(folder, "bd_%s.png" % n))
    if not sys.argv[2:]:
        head, blob = {}, b""
        for n, z, _ in res:
            head[n] = [len(blob), len(z)]
            blob += z
        h = json.dumps({"w": W, "h": H, "s": head}, separators=(",", ":")).encode()
        with open(OUT, "wb") as f:
            f.write(b"WLS1" + struct.pack("<I", len(h)) + h + blob)
        print(len(res), "scenes", os.path.getsize(OUT) // 1024, "KB")
    print({n: len(z) // 1024 for n, z, _ in res})


if __name__ == "__main__":
    main()
