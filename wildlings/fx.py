"""Ambient life for the overworld: particles, weather, smoke, light and shadows.

Everything here is cosmetic. Particles live in world coordinates (pixels) and
are only spawned around the camera, so cost stays constant on big maps.
"""
import math
import random as _random

import pygame

from .settings import SCREEN_W, SCREEN_H, TILE

# Cosmetic randomness gets its own generator so it never disturbs gameplay rolls.
random = _random.Random()

_glows = {}


def glow(radius, color):
    """A soft radial light, blitted with BLEND_RGB_ADD."""
    key = (radius, color)
    if key not in _glows:
        s = pygame.Surface((radius * 2, radius * 2))
        s.fill((0, 0, 0))
        for r in range(radius, 0, -1):
            t = 1 - r / radius
            k = t * t
            pygame.draw.circle(s, tuple(int(c * k) for c in color), (radius, radius), r)
        _glows[key] = s
    return _glows[key]


_vignettes = {}


def vignette(kind):
    """Darkness with a soft hole of light, sized 2x the screen."""
    if kind not in _vignettes:
        w, h = SCREEN_W * 2, SCREEN_H * 2
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        dark, inner, outer = {"cave": ((8, 6, 14), 170, 520), "ruins": ((20, 6, 34), 200, 620)}[kind]
        s.fill(dark + (205 if kind == "cave" else 150,))
        steps = 40
        for i in range(steps):
            t = i / steps
            r = int(outer - (outer - inner) * t)
            a = int((205 if kind == "cave" else 150) * (1 - t) ** 1.6)
            pygame.draw.circle(s, dark + (a,), (w // 2, h // 2), r)
        _vignettes[kind] = s
    return _vignettes[kind]


_clouds = {}


def cloud_shadow(seed):
    if seed not in _clouds:
        rng = _random.Random(seed)
        w, h = rng.randint(260, 420), rng.randint(140, 220)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for _ in range(7):
            rx, ry = rng.randint(w // 5, w // 3), rng.randint(h // 4, h // 3)
            cx, cy = rng.randint(rx, w - rx), rng.randint(ry, h - ry)
            pygame.draw.ellipse(s, (20, 40, 60, 255), (cx - rx, cy - ry, rx * 2, ry * 2))
        s.set_alpha(34)
        _clouds[seed] = s
    return _clouds[seed]


# ---------------------------------------------------------------------------
class P:
    __slots__ = ("kind", "x", "y", "vx", "vy", "life", "age", "col", "size", "seed")

    def __init__(self, kind, x, y, vx=0.0, vy=0.0, life=3.0, col=(255, 255, 255), size=2):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.life, self.age, self.col, self.size = life, 0.0, col, size
        self.seed = random.random() * 100


AMBIENT = {
    # theme: list of (kind, target count)
    "meadow": [("butterfly", 4), ("petal", 10)],
    "forest": [("leaf", 14), ("firefly", 12), ("butterfly", 2)],
    "coast": [("gull", 2), ("butterfly", 2), ("spray", 8)],
    "cave": [("dust", 26)],
    "volcano": [("ember", 30), ("ash", 16)],
    "snow": [("snow", 70)],
    "ruins": [("wisp", 22)],
    "summit": [("sparkle", 26), ("wind", 6)],
}


BATTLE_KINDS = {"petal", "leaf", "firefly", "dust", "ember", "ash", "snow", "wisp", "sparkle", "butterfly"}


class Ambient:
    def __init__(self, theme, map_w, map_h, outdoors=True, battle=False):
        self.theme = theme
        self.battle = battle
        self.parts = []
        self.map_w, self.map_h = map_w, map_h
        self.wind = 1.0
        self.t = 0.0
        self.clouds = []
        if theme in ("meadow", "coast", "forest", "snow") and outdoors:
            rng = _random.Random(theme)
            for i in range(5):
                self.clouds.append([rng.uniform(-400, map_w + 400), rng.uniform(-200, map_h), i + hash(theme) % 7,
                                    rng.uniform(14, 24)])

    # -- spawning ------------------------------------------------------
    def _spawn(self, kind, cam, anywhere):
        cx, cy = cam
        rng = random
        x = cx + rng.uniform(-60, SCREEN_W + 60)
        y = cy + rng.uniform(-60, SCREEN_H + 60)
        if kind == "butterfly":
            col = rng.choice([(255, 250, 250), (255, 220, 90), (250, 150, 200), (150, 200, 255), (255, 170, 80)])
            return P(kind, x, y, life=rng.uniform(10, 20), col=col)
        if kind == "petal":
            if not anywhere:
                x = cx - 30
            col = rng.choice([(255, 210, 225), (255, 255, 255), (255, 240, 180)])
            return P(kind, x, y, rng.uniform(25, 45), rng.uniform(4, 12), rng.uniform(8, 14), col)
        if kind == "leaf":
            if not anywhere:
                y = cy - 20
            col = rng.choice([(110, 170, 70), (200, 150, 50), (220, 110, 50), (150, 190, 80)])
            return P(kind, x, y, rng.uniform(-8, 14), rng.uniform(18, 30), rng.uniform(8, 14), col)
        if kind == "firefly":
            return P(kind, x, y, life=rng.uniform(6, 12), col=(200, 255, 120))
        if kind == "dust":
            return P(kind, x, y, rng.uniform(-4, 4), rng.uniform(-3, 3), rng.uniform(6, 12), (220, 210, 200))
        if kind == "ember":
            if not anywhere:
                y = cy + SCREEN_H + 10
            col = rng.choice([(255, 140, 40), (255, 200, 80), (255, 100, 40)])
            return P(kind, x, y, rng.uniform(-6, 6), rng.uniform(-40, -20), rng.uniform(4, 9), col)
        if kind == "ash":
            if not anywhere:
                y = cy - 10
            return P(kind, x, y, rng.uniform(4, 12), rng.uniform(10, 20), rng.uniform(8, 14), (120, 110, 110))
        if kind == "snow":
            if not anywhere:
                y = cy - 10
                x = cx + rng.uniform(-200, SCREEN_W)
            sz = rng.choice((1, 1, 2, 2, 3))
            return P(kind, x, y, rng.uniform(10, 30), 18 + sz * 14, 20, (255, 255, 255), sz)
        if kind == "wisp":
            col = rng.choice([(190, 120, 255), (140, 200, 255), (220, 150, 255)])
            return P(kind, x, y, rng.uniform(-5, 5), rng.uniform(-14, -6), rng.uniform(5, 10), col)
        if kind == "sparkle":
            return P(kind, x, y, life=rng.uniform(1.0, 2.2), col=rng.choice([(255, 255, 255), (255, 240, 180),
                                                                            (190, 220, 255)]))
        if kind == "wind":
            if not anywhere:
                x = cx - 120
            return P(kind, x, y, rng.uniform(260, 360), 0, 3.5, (255, 255, 255))
        if kind == "gull":
            if not anywhere:
                x = cx - 40
            return P(kind, x, cy + rng.uniform(20, SCREEN_H * 0.6), rng.uniform(50, 80), rng.uniform(-6, 6),
                     30, (250, 250, 250))
        if kind == "spray":
            return P(kind, x, y, 0, -8, rng.uniform(0.6, 1.2), (240, 250, 255))
        return None

    def burst(self, kind, x, y, n=6):
        for _ in range(n):
            if kind == "grass":
                a = random.uniform(-math.pi * 0.9, -math.pi * 0.1)
                sp = random.uniform(30, 70)
                self.parts.append(P("bit", x + random.uniform(-8, 8), y, math.cos(a) * sp, math.sin(a) * sp,
                                    random.uniform(0.35, 0.6), random.choice([(90, 170, 70), (130, 200, 90)]), 2))
            elif kind == "dust":
                self.parts.append(P("puff", x + random.uniform(-6, 6), y, random.uniform(-12, 12),
                                    random.uniform(-14, -4), random.uniform(0.3, 0.5), (230, 220, 200), 3))
            elif kind == "snowpuff":
                self.parts.append(P("puff", x + random.uniform(-6, 6), y, random.uniform(-12, 12),
                                    random.uniform(-14, -4), random.uniform(0.3, 0.5), (255, 255, 255), 3))
            elif kind == "splash":
                a = random.uniform(-math.pi, 0)
                self.parts.append(P("bit", x, y, math.cos(a) * 40, math.sin(a) * 50, 0.5, (220, 240, 255), 2))
            elif kind == "heart":
                self.parts.append(P("heart", x + random.uniform(-10, 10), y, random.uniform(-6, 6), -40, 1.0,
                                    (250, 90, 120), 3))
                break

    def smoke(self, x, y):
        self.parts.append(P("smoke", x + random.uniform(-2, 2), y, random.uniform(4, 10) * self.wind,
                            random.uniform(-26, -18), random.uniform(2.2, 3.2), (226, 226, 230), 4))

    # -- update --------------------------------------------------------
    def update(self, dt, cam):
        self.t += dt
        self.wind = 1.0 + 0.5 * math.sin(self.t * 0.3)
        cx, cy = cam
        counts = {}
        alive = []
        for p in self.parts:
            p.age += dt
            if p.age >= p.life:
                continue
            k = p.kind
            if k == "butterfly":
                p.vx += math.sin(self.t * 1.3 + p.seed) * 30 * dt + random.uniform(-40, 40) * dt
                p.vy += math.cos(self.t * 1.1 + p.seed * 2) * 30 * dt + random.uniform(-40, 40) * dt
                p.vx = max(-40, min(40, p.vx))
                p.vy = max(-30, min(30, p.vy))
            elif k in ("petal", "leaf", "ash"):
                p.x += math.sin(p.age * 2 + p.seed) * 14 * dt
            elif k == "firefly":
                p.vx = math.sin(self.t * 0.7 + p.seed) * 14
                p.vy = math.cos(self.t * 0.9 + p.seed * 1.7) * 10
            elif k == "wisp":
                p.x += math.sin(p.age * 1.5 + p.seed) * 10 * dt
            elif k in ("bit",):
                p.vy += 160 * dt
            elif k == "smoke":
                p.vx *= 1 - 0.3 * dt
            p.x += p.vx * dt * (self.wind if k in ("petal", "snow", "ash", "smoke") else 1)
            p.y += p.vy * dt
            margin = 140
            if k not in ("smoke", "bit", "puff", "heart") and not (
                    cx - margin < p.x < cx + SCREEN_W + margin and cy - margin < p.y < cy + SCREEN_H + margin):
                continue
            alive.append(p)
            counts[k] = counts.get(k, 0) + 1
        self.parts = alive
        for kind, n in AMBIENT.get(self.theme, []):
            if self.battle and kind not in BATTLE_KINDS:
                continue
            have = counts.get(kind, 0)
            if have < n:
                first = not hasattr(self, "_primed")
                for _ in range(n - have if first else min(n - have, 1 if random.random() < dt * n * 0.5 else 0)):
                    p = self._spawn(kind, cam, anywhere=first or kind in ("butterfly", "firefly", "dust", "wisp",
                                                                          "sparkle", "spray"))
                    if p:
                        if first and kind not in ("butterfly", "gull"):
                            p.age = random.uniform(0, p.life * 0.8)
                        self.parts.append(p)
        self._primed = True
        for c in self.clouds:
            c[0] += c[3] * dt
            c[1] += c[3] * 0.25 * dt
            if c[0] > self.map_w + 500:
                c[0] = -500
                c[1] = random.uniform(-200, self.map_h)

    # -- drawing -------------------------------------------------------
    def draw_world(self, surf, cam):
        """Particles that live on the ground plane (drawn above sprites)."""
        cx, cy = cam
        t = self.t
        for p in self.parts:
            x, y = int(p.x - cx), int(p.y - cy)
            k = p.kind
            fade = min(1.0, p.age * 3, (p.life - p.age) * 2)
            if k == "butterfly":
                flap = abs(math.sin(t * 14 + p.seed))
                w = 1 + int(flap * 3)
                pygame.draw.rect(surf, (40, 30, 40), (x, y - 1, 2, 4))
                pygame.draw.rect(surf, p.col, (x - w, y - 2, w, 3))
                pygame.draw.rect(surf, p.col, (x + 2, y - 2, w, 3))
            elif k in ("petal", "leaf"):
                ph = math.sin(p.age * 5 + p.seed)
                w = 2 + int(abs(ph) * 2)
                pygame.draw.rect(surf, p.col, (x, y, w, 2))
            elif k == "firefly":
                a = 0.5 + 0.5 * math.sin(t * 3 + p.seed * 3)
                if a > 0.15:
                    g = glow(12, tuple(int(c * a * fade) for c in (90, 140, 40)))
                    surf.blit(g, (x - 12, y - 12), special_flags=pygame.BLEND_RGB_ADD)
                    pygame.draw.rect(surf, (230, 255, 160), (x, y, 2, 2))
            elif k == "dust":
                a = fade * (0.5 + 0.5 * math.sin(t * 2 + p.seed))
                c = tuple(int(v * a) for v in (90, 84, 80))
                surf.fill(c, (x, y, 2, 2), special_flags=pygame.BLEND_RGB_ADD)
            elif k == "ember":
                a = fade * (0.6 + 0.4 * math.sin(t * 9 + p.seed))
                g = glow(8, tuple(int(c * a) for c in (120, 50, 10)))
                surf.blit(g, (x - 8, y - 8), special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.rect(surf, p.col, (x, y, 2, 2))
            elif k == "ash":
                pygame.draw.rect(surf, p.col, (x, y, 2, 2))
            elif k == "snow":
                pygame.draw.rect(surf, p.col, (x, y, p.size, p.size))
            elif k == "wisp":
                a = fade * (0.6 + 0.4 * math.sin(t * 2 + p.seed))
                g = glow(14, tuple(int(c * a * 0.45) for c in p.col))
                surf.blit(g, (x - 14, y - 14), special_flags=pygame.BLEND_RGB_ADD)
                pygame.draw.rect(surf, p.col, (x, y, 2, 2))
            elif k == "sparkle":
                a = math.sin(p.age / p.life * math.pi)
                r = int(1 + a * 4)
                c = tuple(int(v * a) for v in p.col)
                pygame.draw.line(surf, c, (x - r, y), (x + r, y))
                pygame.draw.line(surf, c, (x, y - r), (x, y + r))
            elif k == "wind":
                a = math.sin(p.age / p.life * math.pi)
                c = tuple(int(v * a * 0.5) for v in (255, 255, 255))
                surf.fill(c, (x, y, 60, 2), special_flags=pygame.BLEND_RGB_ADD)
            elif k == "gull":
                flap = math.sin(t * 8 + p.seed)
                wy = int(flap * 4)
                pygame.draw.line(surf, (60, 60, 70), (x - 8, y + wy), (x, y), 2)
                pygame.draw.line(surf, (60, 60, 70), (x + 8, y + wy), (x, y), 2)
                sh = pygame.Surface((14, 5), pygame.SRCALPHA)
                pygame.draw.ellipse(sh, (0, 0, 0, 40), sh.get_rect())
                surf.blit(sh, (x - 7, y + 90))
            elif k == "spray":
                pass
            elif k == "smoke":
                life = p.age / p.life
                r = int(p.size + life * 9)
                a = int(150 * (1 - life) * min(1, p.age * 4))
                s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(s, p.col + (a,), (r + 1, r + 1), r)
                pygame.draw.circle(s, (255, 255, 255, a // 2), (r, r - r // 3), max(1, r // 2))
                surf.blit(s, (x - r, y - r))
            elif k == "bit":
                pygame.draw.rect(surf, p.col, (x, y, p.size, p.size))
            elif k == "puff":
                life = p.age / p.life
                r = int(2 + life * 5)
                a = int(160 * (1 - life))
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, p.col + (a,), (r, r), r)
                surf.blit(s, (x - r, y - r))
            elif k == "heart":
                a = 1 - p.age / p.life
                s = pygame.Surface((9, 8), pygame.SRCALPHA)
                pygame.draw.circle(s, (250, 90, 120, int(255 * a)), (2, 2), 2)
                pygame.draw.circle(s, (250, 90, 120, int(255 * a)), (6, 2), 2)
                pygame.draw.polygon(s, (250, 90, 120, int(255 * a)), [(0, 3), (8, 3), (4, 7)])
                surf.blit(pygame.transform.scale(s, (18, 16)), (x - 9, y - 8))

    def draw_clouds(self, surf, cam):
        cx, cy = cam
        for x, y, seed, _ in self.clouds:
            img = cloud_shadow(seed)
            sx, sy = int(x - cx), int(y - cy)
            if -img.get_width() < sx < SCREEN_W and -img.get_height() < sy < SCREEN_H:
                surf.blit(img, (sx, sy))


def draw_light(surf, theme, focus, t):
    """Theme lighting: dark caves with a light around the player, warm volcano glow."""
    if theme in ("cave", "ruins"):
        v = vignette(theme)
        fx, fy = focus
        flick = int(math.sin(t * 7) * 2)
        surf.blit(v, (fx - v.get_width() // 2 + flick, fy - v.get_height() // 2))
    elif theme == "volcano":
        a = int(18 + 8 * math.sin(t * 1.7))
        surf.fill((a + 10, a // 3, 0), special_flags=pygame.BLEND_RGB_ADD)
    elif theme == "snow":
        surf.fill((8, 10, 18), special_flags=pygame.BLEND_RGB_ADD)
