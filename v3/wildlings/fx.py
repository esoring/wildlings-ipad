"""Light, weather and particles, shared by the battles and the land."""
import math
import os
import random
import struct
import zlib

import pygame

from . import icons, settings
from .settings import SCREEN_H, SCREEN_W

_cache = {}


def _keep(key, fn, limit=600):
    s = _cache.get(key)
    if s is None:
        if len(_cache) > limit:
            for k in list(_cache)[:200]:
                del _cache[k]
        s = _cache[key] = fn()
    return s


def glow(radius, color):
    """Soft light to blit with BLEND_RGB_ADD."""
    def make():
        r = max(2, int(radius))
        s = pygame.Surface((r * 2, r * 2))
        steps = min(14, r)
        for i in range(steps):
            k = (i + 1) / steps
            pygame.draw.circle(s, [int(c * k * k) for c in color], (r, r), int(r * (1 - i / steps)))
        return s.convert()
    return _keep(("glow", int(radius), tuple(color)), make)


def add_glow(surf, x, y, radius, color):
    g = glow(radius, color)
    surf.blit(g, (int(x) - g.get_width() // 2, int(y) - g.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)


def sprite(name, size, turn=0, alpha=255):
    """A particle picture in steps of size, turn (of 12) and alpha."""
    size = max(4, int(size) // 2 * 2)
    alpha = max(0, min(255, int(alpha) // 32 * 32 + 31))
    turn = int(turn) % 12

    def make():
        s = icons.get(name, size)
        if turn:
            s = pygame.transform.rotate(s, turn * 30)
        if alpha < 255:
            s = s.copy()
            s.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        return icons.quick(s)
    return _keep((name, size, turn, alpha), make)


class Particles:
    """A handful of little pictures and streaks that fly about."""

    def __init__(self, limit=170):
        self.p = []
        self.limit = limit

    def add(self, name, x, y, vx=0.0, vy=0.0, life=0.6, size=20, grow=0.0, grav=0.0, spin=0.0, delay=0.0, drag=0.0, turn=0.0, fade=True, light=None, curve=0.0):
        if len(self.p) < self.limit:
            self.p.append([name, x, y, vx, vy, life, life, size, grow, grav, spin, delay, drag, turn, fade, light, curve])

    def update(self, dt):
        keep = []
        for q in self.p:
            if q[11] > 0:
                q[11] -= dt
                keep.append(q)
                continue
            q[5] -= dt
            if q[5] <= 0:
                continue
            if q[12]:
                k = max(0.0, 1 - q[12] * dt)
                q[3] *= k
                q[4] *= k
            if q[16]:
                a = q[16] * dt
                q[3], q[4] = q[3] * math.cos(a) - q[4] * math.sin(a), q[3] * math.sin(a) + q[4] * math.cos(a)
            q[4] += q[9] * dt
            q[1] += q[3] * dt
            q[2] += q[4] * dt
            q[7] += q[8] * dt
            q[13] += q[10] * dt
            keep.append(q)
        self.p = keep

    def draw(self, surf, ox=0, oy=0):
        for q in self.p:
            if q[11] > 0 or q[7] < 2:
                continue
            k = q[5] / q[6]
            if q[15]:
                add_glow(surf, q[1] + ox, q[2] + oy, q[7] * 1.1, [int(c * min(1, k * 1.6)) for c in q[15]])
            if q[0]:
                s = sprite(q[0], q[7], q[13], 255 * min(1.0, k * 2.4) if q[14] else 255)
                surf.blit(s, (int(q[1] + ox) - s.get_width() // 2, int(q[2] + oy) - s.get_height() // 2))


def text_pop(surf, s, x, y, k, color, size="l"):
    """A word or number that jumps up and fades; k runs from 0 to 1."""
    from .ui import text
    up = 34 * (1 - (1 - min(1, k * 2.4)) ** 2)
    if k < 0.86 or int(k * 60) % 2:
        text(surf, s, (int(x), int(y - up)), size, color, "center", shadow=(30, 22, 50))


# ---------------------------------------------------------------- backgrounds of battles
PATH = os.path.join(os.path.dirname(__file__), "assets", "scenes.bin")
_scenes = {}


def backdrop(name):
    """The painted scene as a plain surface (1000 x 640)."""
    if not _scenes:
        import json
        f = open(PATH, "rb")             # stays open: in the browser every open() copies the whole file
        assert f.read(4) == b"WLS1"
        n = struct.unpack("<I", f.read(4))[0]
        _scenes.update(json.loads(f.read(n)))
        _scenes.update(at=8 + n, file=f)
    at = _scenes["s"].get(name) or _scenes["s"]["meadow1"]
    f = _scenes["file"]
    f.seek(_scenes["at"] + at[0])
    raw = zlib.decompress(f.read(at[1]))
    w, h = _scenes["w"], _scenes["h"]
    s = pygame.image.frombuffer(memoryview(raw)[768:], (w, h), "P")
    s.set_palette([tuple(raw[i * 3:i * 3 + 3]) for i in range(256)])
    return s.convert()


def has_backdrop(name):
    if not _scenes:
        backdrop("meadow1")
    return name in _scenes["s"]


# ---------------------------------------------------------------- weather
class Weather:
    """Rain, snow, sand and so on in front of the picture."""

    def __init__(self, kind="clear", w=SCREEN_W, h=SCREEN_H):
        self.w, self.h = w, h
        self.t = 0.0
        self.flash = 0.0
        self.next = 4.0
        self.kind = None
        self.k = 1.0
        self.set(kind)

    def set(self, kind):
        if kind == self.kind:
            return
        self.kind = kind
        n = {"rain": 90, "storm": 120, "snow": 80, "sand": 60, "ash": 54, "petals": 26, "leaves": 26}.get(kind, 0)
        if settings.opt["particles"] != "full":
            n //= 3
        r = random.random
        self.p = [[r() * self.w, r() * self.h, 0.6 + r() * 0.8, r() * 6.28] for _ in range(n)]

    def update(self, dt, dx=0.0, dy=0.0):
        """dx, dy: how far the camera moved, so that drops stay in the world."""
        self.t += dt
        k, w, h = self.kind, self.w, self.h
        if k in ("rain", "storm"):
            vx, vy = (-150, 760) if k == "rain" else (-330, 900)
        elif k == "snow":
            vx, vy = -26, 66
        elif k == "sand":
            vx, vy = -620, 40
        elif k == "ash":
            vx, vy = 24, 44
        elif k in ("petals", "leaves"):
            vx, vy = -46, 58
        else:
            return
        for p in self.p:
            s = p[2]
            p[0] = (p[0] + (vx * s + (math.sin(self.t * 1.6 + p[3]) * 30 if k not in ("rain", "storm", "sand") else 0)) * dt - dx) % w
            p[1] = (p[1] + vy * s * dt - dy) % h
        if k == "storm":
            self.flash = max(0.0, self.flash - dt * 3)
            self.next -= dt
            if self.next <= 0:
                self.next = random.uniform(3.5, 9)
                self.flash = 1.0
                return "thunder"

    def draw(self, surf):
        k = self.kind
        if k in ("rain", "storm"):
            col = (176, 204, 240) if k == "rain" else (150, 170, 220)
            lx, ly = (3, -15) if k == "rain" else (6, -17)
            line = pygame.draw.line
            for x, y, s, _ in self.p:
                line(surf, col, (x, y), (x + lx * s, y + ly * s))
        elif k in ("snow", "ash"):
            col = (255, 255, 255) if k == "snow" else (84, 74, 82)
            for x, y, s, _ in self.p:
                r = 2 if s < 0.9 else 3
                surf.fill(col, (x, y, r, r))
        elif k == "sand":
            for x, y, s, _ in self.p:
                pygame.draw.line(surf, (238, 206, 148), (x, y), (x + 26 * s, y - 2))
        elif k in ("petals", "leaves"):
            cols = ((255, 190, 214), (255, 220, 234)) if k == "petals" else ((226, 120, 50), (240, 176, 70))
            for i, (x, y, s, a) in enumerate(self.p):
                w = 3 + int(2 * abs(math.sin(self.t * 3 + a)))
                surf.fill(cols[i % 2], (x, y, w, 3))
        elif k == "fog":
            f = _keep(("fog", self.w, self.h), lambda: _fog(self.w, self.h))
            o = int(self.t * 14) % f.get_width()
            surf.blit(f, (-o, 0))
            surf.blit(f, (f.get_width() - o, 0))
        elif k == "sunny":
            s = _keep(("sun", self.w), lambda: _sun(self.w))
            surf.blit(s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        elif k == "aurora":
            for i in (0, 1):
                s = _keep(("aurora", self.w, i), lambda: _aurora(self.w, i))
                surf.blit(s, (int(math.sin(self.t * (0.11 + 0.07 * i) + i * 2) * 90) - 100, int(math.sin(self.t * 0.23 + i) * 14) - 14), special_flags=pygame.BLEND_RGB_ADD)
        if self.flash > 0 and settings.opt["flashes"]:
            v = int(120 * self.flash) // 12 * 12
            tint(surf, (v, v, v), pygame.BLEND_RGB_ADD)


def _fog(w, h):
    rng = random.Random(3)
    small = pygame.Surface((w // 16, h // 16), pygame.SRCALPHA)
    small.fill((226, 232, 240, 84))
    for _ in range(26):
        x, y, r = rng.randrange(w // 16), rng.randrange(h // 16), rng.randrange(4, 12)
        for q in (-w // 16, 0, w // 16):
            pygame.draw.ellipse(small, (232, 238, 246, rng.choice((66, 104, 124))), (x + q - r, y - r // 2, r * 2, r))
    return icons.quick(pygame.transform.smoothscale(small, (w, h)))


def _aurora(w, i):
    """A curtain of northern lights: green below, violet above."""
    s = pygame.Surface(((w + 200) // 4, 90))
    for x in range(s.get_width()):
        a = x / 26 + i * 2.2
        foot = 52 + 16 * math.sin(a) + 9 * math.sin(a * 2.3 + 1)
        k = (0.55 + 0.45 * math.sin(a * 1.7 + i * 3)) * (0.78 + 0.22 * math.sin(x * 1.9))
        for y in range(90):
            d = foot - y
            f = k * (max(0.0, 1 - d / 58) if d > 0 else max(0.0, 1 + d / 5))
            v = min(1.0, max(0.0, d / 46))
            s.set_at((x, y), (int((22 + 58 * v) * f), int((92 - 62 * v) * f), int((62 + 24 * v) * f)))
    return pygame.transform.smoothscale(s, (w + 200, 360))


def _sun(w):
    s = pygame.Surface((w // 8, 40))
    for i in range(6):
        x = w // 8 * (0.35 + i * 0.13)
        pygame.draw.polygon(s, (38, 33, 16) if i % 2 else (24, 20, 10), [(x, 0), (x + 5 + i, 0), (x - 26 + i * 2, 40), (x - 40, 40)])
    for y in range(40):
        s.fill((255 - y * 6 - y // 2,) * 3, (0, y, w // 8, 1), pygame.BLEND_RGB_MULT)       # they fade before they end
    return pygame.transform.smoothscale(s, (w, 420))


def tint(surf, color, how=pygame.BLEND_RGB_MULT, rect=None):
    """Multiplies the picture with a light colour, for evenings and nights, or adds it. In the browser a blit is three times faster than fill()."""
    if tuple(color) == (255, 255, 255) and how == pygame.BLEND_RGB_MULT:
        return
    s = _keep("wash", lambda: pygame.Surface(surf.get_size()))
    r = pygame.Rect(rect or surf.get_rect())
    if s.get_width() < r.w or s.get_height() < r.h:
        s = _cache["wash"] = pygame.Surface(r.size)
    if s.get_at((0, 0))[:3] != tuple(color):
        s.fill(color)
    surf.blit(s, r, (0, 0, r.w, r.h), special_flags=how)


def shadow(surf, x, y, rx, ry, a=80):
    s = _keep(("shadow", int(rx), int(ry), a), lambda: _shadow(int(rx), int(ry), a))
    surf.blit(s, (int(x) - s.get_width() // 2, int(y) - s.get_height() // 2))


def _shadow(rx, ry, a):
    s = pygame.Surface((rx * 2, ry * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (18, 14, 44, a), s.get_rect())
    return icons.quick(s)
