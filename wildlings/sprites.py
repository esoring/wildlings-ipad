"""Procedurally generated pixel art: creatures, characters, tiles, buildings.

Everything is drawn with pygame primitives on a small canvas and scaled up
with nearest-neighbour filtering to get a crisp retro look. No asset files.
"""
import math
import random

import pygame

from .settings import TILE, ART
from .data.species import SPECIES

OUTLINE = (28, 22, 40)
_cache = {}


# ---------------------------------------------------------------------------
# helpers
def shade(c, f):
    if f >= 1:
        return tuple(min(255, int(v + (255 - v) * (f - 1))) for v in c[:3])
    return tuple(max(0, int(v * f)) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def E(s, col, cx, cy, rx, ry, width=0):
    r = pygame.Rect(round(cx - rx), round(cy - ry), max(1, round(rx * 2)), max(1, round(ry * 2)))
    pygame.draw.ellipse(s, col, r, width)


def C(s, col, cx, cy, r):
    pygame.draw.circle(s, col, (round(cx), round(cy)), max(1, round(r)))


def P(s, col, pts):
    pygame.draw.polygon(s, col, [(round(x), round(y)) for x, y in pts])


def L(s, col, a, b, w=1):
    pygame.draw.line(s, col, (round(a[0]), round(a[1])), (round(b[0]), round(b[1])), w)


def outlined(surf, color=OUTLINE):
    mask = pygame.mask.from_surface(surf)
    sil = mask.to_surface(setcolor=color + (255,), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(sil, (dx, dy))
    out.blit(surf, (0, 0))
    return out


def scale(surf, f):
    w, h = surf.get_size()
    return pygame.transform.scale(surf, (int(w * f), int(h * f)))


# Creatures live in creature_art; re-exported here for convenience.
from .creature_art import creature, white_silhouette, creature_canvas, footprint  # noqa: E402,F401


# ---------------------------------------------------------------------------
# Orbs
def orb(color, size=24):
    """A Bond Orb: a tinted glass sphere with a gold clasp and a glowing seed."""
    key = ("orb", color, size)
    if key not in _cache:
        s = pygame.Surface((12, 12), pygame.SRCALPHA)
        dark = tuple(max(0, int(c * 0.62)) for c in color)
        light = tuple(min(255, int(c + (255 - c) * 0.55)) for c in color)
        C(s, OUTLINE, 6, 7, 5)
        C(s, dark, 6, 7, 4)
        C(s, color, 6, 6, 3)
        C(s, light, 5, 5, 1)
        # glowing seed in the middle
        s.set_at((6, 7), (255, 250, 210))
        s.set_at((7, 8), light)
        # gold clasp on top
        s.fill(OUTLINE, (4, 0, 5, 3))
        s.fill((236, 190, 70), (5, 1, 3, 1))
        s.set_at((6, 1), (255, 236, 150))
        # glass shine
        s.set_at((4, 5), (255, 255, 255))
        s.set_at((3, 6), (255, 255, 255))
        _cache[key] = pygame.transform.scale(s, (size, size))
    return _cache[key]


# ---------------------------------------------------------------------------
# Characters (16x16 art, 32x32 on screen)
LOOKS = {
    "player": dict(hair=(70, 44, 30), skin=(250, 214, 180), shirt=(220, 64, 60), pants=(52, 64, 120), hat=(220, 64, 60)),
    "rook": dict(hair=(236, 150, 40), skin=(246, 206, 170), shirt=(60, 112, 200), pants=(44, 44, 56), style="spiky"),
    "rook_dark": dict(hair=(150, 70, 170), skin=(220, 190, 170), shirt=(46, 30, 66), pants=(24, 20, 32), style="spiky",
                      aura=(150, 60, 200)),
    "prof": dict(hair=(220, 220, 224), skin=(240, 206, 170), shirt=(244, 244, 244), pants=(110, 86, 64), coat=True),
    "mom": dict(hair=(120, 60, 40), skin=(250, 214, 180), shirt=(240, 150, 170), pants=(90, 70, 120), style="long"),
    "girl": dict(hair=(200, 110, 60), skin=(250, 214, 180), shirt=(250, 200, 80), pants=(80, 130, 200), style="long"),
    "boy": dict(hair=(50, 40, 30), skin=(230, 190, 150), shirt=(90, 180, 90), pants=(70, 70, 90), hat=(60, 120, 220)),
    "old": dict(hair=(200, 200, 200), skin=(240, 206, 170), shirt=(150, 120, 90), pants=(90, 80, 70)),
    "hiker": dict(hair=(90, 60, 40), skin=(220, 170, 130), shirt=(190, 120, 60), pants=(90, 80, 60), hat=(120, 90, 50)),
    "ranger": dict(hair=(60, 90, 50), skin=(240, 200, 160), shirt=(70, 130, 70), pants=(90, 80, 50), hat=(80, 120, 60)),
    "bugboy": dict(hair=(60, 50, 40), skin=(250, 214, 180), shirt=(240, 240, 220), pants=(60, 120, 60), hat=(240, 220, 80)),
    "sailor": dict(hair=(40, 40, 40), skin=(220, 180, 140), shirt=(245, 245, 250), pants=(40, 60, 130), hat=(245, 245, 250)),
    "swimmer": dict(hair=(240, 200, 80), skin=(240, 190, 150), shirt=(60, 170, 230), pants=(240, 190, 150), style="long"),
    "grunt": dict(hair=(30, 26, 40), skin=(230, 196, 170), shirt=(40, 34, 56), pants=(30, 26, 40), hat=(110, 60, 160)),
    "vesper": dict(hair=(80, 30, 110), skin=(236, 210, 210), shirt=(36, 24, 52), pants=(36, 24, 52), style="long",
                   coat=True, coat_col=(36, 24, 52)),
    "ivy": dict(hair=(70, 150, 70), skin=(246, 214, 180), shirt=(110, 180, 90), pants=(70, 110, 60), style="long"),
    "marlow": dict(hair=(240, 240, 240), skin=(210, 160, 120), shirt=(40, 70, 140), pants=(40, 50, 80), hat=(40, 70, 140),
                   coat=True, coat_col=(40, 70, 140)),
    "pyra": dict(hair=(230, 60, 40), skin=(240, 200, 160), shirt=(250, 140, 40), pants=(120, 40, 30), style="spiky"),
    "glacia": dict(hair=(190, 230, 250), skin=(246, 230, 230), shirt=(140, 190, 240), pants=(230, 240, 255), style="long",
                   coat=True, coat_col=(140, 190, 240)),
    "nurse": dict(hair=(240, 150, 190), skin=(250, 220, 200), shirt=(250, 250, 250), pants=(250, 250, 250), style="long",
                  coat=True, coat_col=(250, 250, 250)),
}


def _soft_shade(s):
    """Small-sprite shading: a dark rim at the bottom right, a lit rim at the top left."""
    from .creature_art import _edge, _apply
    m = pygame.mask.from_surface(s, 90)
    low = _edge(m, 1, 1)
    hi = _edge(m, -1, -1)
    hi.erase(low, (0, 0))
    s = _apply(s, low, (206, 196, 226))
    return _apply(s, hi, add=(34, 30, 22))


def _person(look, d, frame):
    lk = LOOKS[look]
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    skin, hair, shirt, pants = lk["skin"], lk["hair"], lk["shirt"], lk["pants"]
    step = [0, 1, 0, -1][frame % 4]
    side = d in ("left", "right")
    # legs
    if lk.get("coat"):
        col = lk.get("coat_col", shirt)
        pygame.draw.rect(s, shade(col, 0.85), (4 if not side else 5, 11, 8 if not side else 6, 3))
        pygame.draw.rect(s, OUTLINE, (5 + (step > 0), 14, 2, 1))
        pygame.draw.rect(s, OUTLINE, (9 - (step < 0), 14, 2, 1))
    elif side:
        pygame.draw.rect(s, pants, (6 + step, 12, 2, 3))
        pygame.draw.rect(s, shade(pants, 0.8), (8 - step, 12, 2, 3))
    else:
        pygame.draw.rect(s, pants, (5, 12, 2, 3 - (step > 0)))
        pygame.draw.rect(s, pants, (9, 12, 2, 3 - (step < 0)))
    # body
    if side:
        pygame.draw.rect(s, shirt, (5, 8, 6, 5))
        arm_x = 7 + step
        pygame.draw.rect(s, shade(shirt, 0.85), (arm_x, 9, 2, 3))
        pygame.draw.rect(s, skin, (arm_x, 12, 2, 1))
    else:
        pygame.draw.rect(s, shirt, (4, 8, 8, 5))
        pygame.draw.rect(s, shade(shirt, 0.85), (3, 8 + max(0, step), 1, 4))
        pygame.draw.rect(s, shade(shirt, 0.85), (12, 8 + max(0, -step), 1, 4))
        pygame.draw.rect(s, skin, (3, 12 + max(0, step), 1, 1))
        pygame.draw.rect(s, skin, (12, 12 + max(0, -step), 1, 1))
    # head
    pygame.draw.rect(s, skin, (4, 2, 8, 7), border_radius=2)
    style = lk.get("style")
    if d == "up":
        pygame.draw.rect(s, hair, (4, 1, 8, 7), border_radius=2)
        if style == "long":
            pygame.draw.rect(s, hair, (4, 6, 8, 4))
    else:
        pygame.draw.rect(s, hair, (4, 1, 8, 3), border_radius=1)
        if d == "down":
            pygame.draw.rect(s, hair, (4, 3, 1, 3 if style != "long" else 6))
            pygame.draw.rect(s, hair, (11, 3, 1, 3 if style != "long" else 6))
            s.set_at((6, 5), OUTLINE)
            s.set_at((6, 6), OUTLINE)
            s.set_at((9, 5), OUTLINE)
            s.set_at((9, 6), OUTLINE)
        elif d == "left":
            pygame.draw.rect(s, hair, (8, 2, 4, 5 if style != "long" else 8))
            s.set_at((5, 5), OUTLINE)
            s.set_at((5, 6), OUTLINE)
        else:
            pygame.draw.rect(s, hair, (4, 2, 4, 5 if style != "long" else 8))
            s.set_at((10, 5), OUTLINE)
            s.set_at((10, 6), OUTLINE)
    if style == "spiky":
        for x in (4, 7, 10):
            P(s, hair, [(x, 2), (x + 1, -1), (x + 2, 2)])
    if lk.get("hat"):
        pygame.draw.rect(s, lk["hat"], (4, 0, 8, 3))
        if d == "down":
            pygame.draw.rect(s, shade(lk["hat"], 0.8), (3, 2, 10, 1))
        elif d == "left":
            pygame.draw.rect(s, shade(lk["hat"], 0.8), (2, 2, 6, 1))
        elif d == "right":
            pygame.draw.rect(s, shade(lk["hat"], 0.8), (8, 2, 6, 1))
    s = _soft_shade(s)
    s = outlined(s)
    base = pygame.Surface((16, 16), pygame.SRCALPHA)
    E(base, (0, 0, 0, 70), 8, 14.5, 5, 1.5)
    base.blit(s, (0, 0))
    s = base
    if lk.get("aura"):
        a = pygame.Surface((16, 16), pygame.SRCALPHA)
        m = pygame.mask.from_surface(s)
        sil = m.to_surface(setcolor=lk["aura"] + (110,), unsetcolor=(0, 0, 0, 0))
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            a.blit(sil, (dx, dy))
        a.blit(s, (0, 0))
        s = a
    return s


def person(look, d="down", frame=0):
    if look == "seal":
        return seal_sprite(frame)
    if look == "legend":
        return creature("Aetherion", 48)
    key = ("p", look, d, frame % 4)
    if key not in _cache:
        _cache[key] = scale(_person(look, d, frame), 2)
    return _cache[key]


def seal_sprite(frame):
    key = ("seal", frame % 4)
    if key not in _cache:
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        glow = 120 + 40 * (frame % 2)
        E(s, (120, 40, 180, glow), 8, 9, 7, 7)
        P(s, (60, 20, 90), [(8, 1), (13, 8), (8, 15), (3, 8)])
        P(s, (170, 90, 230), [(8, 3), (11, 8), (8, 12), (5, 8)])
        _cache[key] = scale(outlined(s), 2)
    return _cache[key]


def exclaim():
    key = ("excl",)
    if key not in _cache:
        s = pygame.Surface((8, 10), pygame.SRCALPHA)
        pygame.draw.rect(s, (255, 255, 255), (0, 0, 8, 10), border_radius=2)
        pygame.draw.rect(s, (220, 40, 40), (3, 1, 2, 5))
        pygame.draw.rect(s, (220, 40, 40), (3, 7, 2, 2))
        _cache[key] = scale(outlined(s), 2)
    return _cache[key]


# ---------------------------------------------------------------------------
# Tiles
THEMES = {
    "meadow": dict(ground=(128, 202, 98), path=(222, 198, 142), grass=(72, 164, 72), tree="round",
                   leaf=(56, 146, 76), wall=(140, 130, 120), water=(70, 150, 232), sky=((150, 210, 255), (220, 245, 255)),
                   floor=(150, 210, 110)),
    "forest": dict(ground=(92, 160, 80), path=(176, 146, 98), grass=(46, 118, 56), tree="pine",
                   leaf=(36, 104, 60), wall=(110, 100, 90), water=(60, 130, 200), sky=((110, 170, 130), (190, 230, 190)),
                   floor=(110, 170, 90)),
    "cave": dict(ground=(122, 108, 100), path=(152, 138, 124), grass=(96, 86, 82), tree="rockcol",
                 leaf=(100, 90, 86), wall=(72, 62, 64), water=(50, 90, 150), sky=((40, 34, 44), (90, 80, 86)),
                 floor=(130, 116, 106)),
    "coast": dict(ground=(240, 224, 168), path=(206, 176, 128), grass=(150, 198, 98), tree="palm",
                  leaf=(70, 160, 80), wall=(170, 150, 120), water=(50, 154, 222), sky=((120, 200, 255), (230, 250, 255)),
                  floor=(240, 224, 170)),
    "volcano": dict(ground=(112, 80, 70), path=(144, 110, 88), grass=(88, 76, 76), tree="dead",
                    leaf=(70, 50, 44), wall=(72, 48, 48), water=(230, 90, 30), sky=((80, 30, 30), (200, 100, 60)),
                    floor=(130, 96, 80)),
    "snow": dict(ground=(236, 242, 252), path=(204, 212, 230), grass=(196, 216, 244), tree="pine_snow",
                 leaf=(50, 110, 90), wall=(160, 180, 212), water=(140, 196, 240), sky=((180, 210, 240), (245, 250, 255)),
                 floor=(230, 238, 250)),
    "ruins": dict(ground=(98, 86, 118), path=(138, 128, 158), grass=(118, 74, 150), tree="pillar",
                  leaf=(150, 140, 170), wall=(64, 54, 86), water=(26, 18, 46), sky=((30, 20, 50), (100, 60, 130)),
                  floor=(110, 96, 130)),
    "summit": dict(ground=(206, 214, 236), path=(238, 238, 248), grass=(180, 206, 242), tree="spire",
                   leaf=(170, 220, 255), wall=(150, 150, 192), water=(120, 170, 240), sky=((90, 140, 230), (255, 230, 200)),
                   floor=(220, 226, 246)),
}


# ---------------------------------------------------------------------------
# Battle backgrounds (painted at half resolution, scaled x2)
def _cloud(s, x, y, w, col=(255, 255, 255)):
    shadow = shade(col, 0.88)
    for k, (dx, dy, r) in enumerate(((0, 0, w * 0.22), (w * 0.22, -w * 0.1, w * 0.26), (w * 0.48, -w * 0.02, w * 0.22),
                                     (w * 0.68, 0.04 * w, w * 0.16))):
        pygame.draw.circle(s, shadow, (int(x + dx), int(y + dy + 2)), int(r))
    for k, (dx, dy, r) in enumerate(((0, 0, w * 0.22), (w * 0.22, -w * 0.1, w * 0.26), (w * 0.48, -w * 0.02, w * 0.22),
                                     (w * 0.68, 0.04 * w, w * 0.16))):
        pygame.draw.circle(s, col, (int(x + dx), int(y + dy)), int(r))
    pygame.draw.rect(s, shadow, (int(x - w * 0.1), int(y + w * 0.08), int(w * 0.9), 3))


def _hills(s, y0, amp, col, seed, w, h, step=1.0):
    rng = random.Random(seed)
    phase = rng.uniform(0, 6)
    pts = [(0, h)]
    for x in range(0, w + 8, 8):
        y = y0 - amp * (0.5 + 0.5 * math.sin(x / (40 * step) + phase)) - amp * 0.3 * math.sin(x / 13 + phase * 2)
        pts.append((x, y))
    pts.append((w, h))
    pygame.draw.polygon(s, col, pts)


def _pines(s, base, col, seed, w, size=(14, 26), gap=(8, 16), snow=False):
    rng = random.Random(seed)
    x = rng.randint(-10, 0)
    while x < w + 10:
        hgt = rng.randint(*size)
        wid = hgt // 2.6
        pygame.draw.polygon(s, col, [(x, base - hgt), (x - wid, base), (x + wid, base)])
        if snow:
            pygame.draw.polygon(s, (240, 246, 255), [(x, base - hgt), (x - wid * 0.35, base - hgt * 0.62),
                                                     (x + wid * 0.35, base - hgt * 0.62)])
        x += rng.randint(*gap)


def battle_bg(theme, size):
    key = ("bg", theme, size)
    if key in _cache:
        return _cache[key]
    W, H = size[0] // 2, size[1] // 2
    th = THEMES[theme]
    s = pygame.Surface((W, H))
    top, bottom = th["sky"]
    horizon = int(H * 0.56)
    bands = 10
    for i in range(bands):
        y0, y1 = int(horizon * i / bands), int(horizon * (i + 1) / bands) + 1
        pygame.draw.rect(s, mix(top, bottom, (i / (bands - 1)) ** 1.2), (0, y0, W, y1 - y0))
    rng = random.Random(theme)
    if theme == "meadow":
        pygame.draw.circle(s, (255, 250, 220), (int(W * 0.82), 34), 14)
        pygame.draw.circle(s, (255, 255, 240), (int(W * 0.82), 34), 10)
        for _ in range(5):
            _cloud(s, rng.randrange(W), rng.randrange(18, 70), rng.randrange(40, 70))
        _hills(s, horizon - 10, 26, (150, 200, 170), 1, W, H)
        _hills(s, horizon + 4, 18, (110, 180, 110), 2, W, H, 0.7)
        for _ in range(9):
            x = rng.randrange(W)
            pygame.draw.rect(s, (90, 70, 50), (x - 1, horizon - 4, 2, 6))
            pygame.draw.circle(s, (70, 150, 80), (x, horizon - 8), 6)
            pygame.draw.circle(s, (100, 180, 100), (x - 2, horizon - 10), 3)
    elif theme == "forest":
        for i in range(5):
            x = rng.randrange(W)
            beam = pygame.Surface((40, horizon), pygame.SRCALPHA)
            pygame.draw.polygon(beam, (255, 255, 220, 26), [(10, 0), (24, 0), (40, horizon), (14, horizon)])
            s.blit(beam, (x, 0))
        _pines(s, horizon - 6, (80, 130, 110), 3, W, (30, 50), (10, 18))
        _pines(s, horizon + 4, (50, 100, 70), 4, W, (24, 40), (8, 14))
        _pines(s, horizon + 10, (36, 80, 54), 5, W, (18, 30), (7, 12))
    elif theme in ("cave", "ruins"):
        if theme == "ruins":
            for _ in range(60):
                s.set_at((rng.randrange(W), rng.randrange(horizon)), (220, 200, 255))
            pygame.draw.circle(s, (230, 210, 255), (int(W * 0.78), 38), 16)
            pygame.draw.circle(s, mix(top, bottom, 0.15), (int(W * 0.78) + 7, 33), 14)
            for i in range(6):
                x = 20 + i * 80 + rng.randrange(-10, 10)
                hgt = rng.randrange(40, 80)
                pygame.draw.rect(s, (60, 46, 86), (x, horizon - hgt, 14, hgt + 4))
                pygame.draw.rect(s, (76, 60, 104), (x - 3, horizon - hgt, 20, 5))
                if i % 2:
                    pygame.draw.arc(s, (60, 46, 86), (x, horizon - hgt - 30, 80, 60), 0, math.pi, 8)
            _hills(s, horizon + 6, 6, (70, 56, 96), 7, W, H)
        else:
            _hills(s, horizon, 30, (64, 56, 62), 8, W, H)
            for _ in range(22):
                x = rng.randrange(W)
                hgt = rng.randrange(14, 50)
                wid = rng.randrange(5, 12)
                pygame.draw.polygon(s, (54, 46, 54), [(x - wid, 0), (x, hgt), (x + wid, 0)])
                pygame.draw.line(s, (80, 70, 80), (x - wid // 2, 0), (x, hgt - 2))
            for _ in range(10):
                x, y = rng.randrange(W), rng.randrange(horizon - 30, horizon)
                pygame.draw.polygon(s, (110, 200, 230), [(x - 3, y + 6), (x, y - 6), (x + 3, y + 6)])
    elif theme == "coast":
        pygame.draw.circle(s, (255, 250, 220), (int(W * 0.2), 40), 15)
        for _ in range(4):
            _cloud(s, rng.randrange(W), rng.randrange(16, 60), rng.randrange(40, 70))
        sea_top = horizon - 34
        for i in range(8):
            c = mix((70, 150, 220), (40, 120, 200), i / 7)
            pygame.draw.rect(s, c, (0, sea_top + i * 5, W, 5))
        for _ in range(40):
            x, y = rng.randrange(W), rng.randrange(sea_top, horizon)
            pygame.draw.line(s, (200, 235, 255), (x, y), (x + rng.randrange(3, 8), y))
        _hills(s, sea_top + 2, 10, (120, 150, 140), 9, W // 3, sea_top + 6)
    elif theme == "volcano":
        pygame.draw.polygon(s, (60, 30, 32), [(W * 0.25, horizon), (W * 0.5, 30), (W * 0.62, 30), (W * 0.9, horizon)])
        pygame.draw.polygon(s, (255, 120, 40), [(W * 0.5, 30), (W * 0.62, 30), (W * 0.58, 40), (W * 0.54, 38)])
        for k in range(3):
            x = W * 0.53 + k * 6
            pygame.draw.line(s, (240, 100, 30), (x, 36), (x - 10 + k * 8, horizon - 4), 2)
        for _ in range(8):
            x, y = W * 0.56 + rng.uniform(-30, 30), rng.uniform(0, 26)
            pygame.draw.circle(s, (90, 60, 60), (int(x), int(y)), rng.randrange(6, 12))
        _hills(s, horizon + 4, 10, (80, 50, 46), 10, W, H)
        for _ in range(40):
            pygame.draw.circle(s, (255, rng.randrange(120, 200), 60), (rng.randrange(W), rng.randrange(horizon)), 1)
    elif theme in ("snow", "summit"):
        if theme == "snow":
            for k, (col, base, amp) in enumerate((((170, 190, 220), horizon - 4, 70), ((200, 214, 236), horizon + 2, 46))):
                pts = [(0, H)]
                x = -20
                while x < W + 40:
                    peak = rng.randrange(amp // 2, amp)
                    pts += [(x, base), (x + 30, base - peak), (x + 60, base)]
                    x += rng.randrange(50, 80)
                pts.append((W, H))
                pygame.draw.polygon(s, col, pts)
                for i in range(1, len(pts) - 1, 3):
                    if i + 1 < len(pts) - 1:
                        px, py = pts[i + 1]
                        pygame.draw.polygon(s, (250, 252, 255), [(px, py), (px - 10, py + 14), (px + 10, py + 14)])
            _pines(s, horizon + 8, (70, 110, 110), 11, W, (14, 24), (8, 14), snow=True)
        else:
            pygame.draw.circle(s, (255, 236, 200), (int(W * 0.5), horizon - 10), 30)
            pygame.draw.circle(s, (255, 246, 220), (int(W * 0.5), horizon - 10), 22)
            for i in range(12):
                _cloud(s, i * 44 - 10 + rng.randrange(-8, 8), horizon - 2 + rng.randrange(-4, 6), 60,
                       (250, 246, 255))
            for _ in range(4):
                x, y = rng.randrange(W), rng.randrange(20, horizon - 40)
                pygame.draw.polygon(s, (170, 170, 210), [(x - 12, y), (x + 12, y), (x + 6, y + 10), (x - 4, y + 12)])
                pygame.draw.rect(s, (130, 200, 120), (x - 12, y - 2, 24, 3))
    # the floor
    floor = th["floor"]
    pygame.draw.rect(s, floor, (0, horizon, W, H - horizon))
    for i, y in enumerate(range(horizon, H, 3)):
        t = (y - horizon) / (H - horizon)
        pygame.draw.line(s, shade(floor, 1.04 - 0.1 * t if i % 2 else 0.98 - 0.08 * t), (0, y), (W, y))
    pygame.draw.line(s, shade(floor, 0.82), (0, horizon), (W, horizon))
    for _ in range(70):
        x, y = rng.randrange(W), rng.randrange(horizon + 2, H)
        c = shade(floor, rng.choice((0.85, 1.12)))
        if theme in ("meadow", "forest", "coast"):
            pygame.draw.line(s, shade(floor, 0.8), (x, y), (x - 1, y - 2))
            pygame.draw.line(s, shade(floor, 0.8), (x + 2, y), (x + 3, y - 2))
        else:
            pygame.draw.rect(s, c, (x, y, 2, 1))
    s = pygame.transform.scale(s, size)
    _cache[key] = s
    return s


def platform(theme, w, h):
    key = ("plat", theme, w, h)
    if key not in _cache:
        th = THEMES[theme]
        W, H = w // 2, h // 2
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        top = th["grass"] if theme in ("meadow", "forest", "coast") else th["floor"]
        if theme == "coast":
            top = (230, 214, 160)
        pygame.draw.ellipse(s, shade(top, 0.6), (0, 2, W, H - 2))
        pygame.draw.ellipse(s, shade(top, 0.85), (1, 0, W - 2, H - 4))
        pygame.draw.ellipse(s, top, (4, 1, W - 8, H - 8))
        pygame.draw.ellipse(s, shade(top, 1.12), (W * 0.18, 2, W * 0.5, H * 0.3))
        rng = random.Random(theme + "plat")
        for _ in range(14):
            a = rng.uniform(0, math.tau)
            x = W / 2 + math.cos(a) * (W / 2 - 6)
            y = (H - 4) / 2 + math.sin(a) * ((H - 4) / 2 - 3)
            if theme in ("meadow", "forest"):
                pygame.draw.line(s, shade(top, 0.7), (x, y), (x - 1, y - 3))
                pygame.draw.line(s, shade(top, 1.2), (x + 2, y), (x + 3, y - 3))
            else:
                pygame.draw.rect(s, shade(top, 0.8), (int(x), int(y), 2, 1))
        _cache[key] = pygame.transform.scale(s, (w, h))
    return _cache[key]
