"""Wildlings 2.0 world art: modern cities, industry, deserts, marshes.

Textures, trees, props and buildings for the newer themes (city, industrial,
neon, desert, oasis, marsh). Drawn at 16 px per tile like world_art and
scaled x2. world_art calls into this module for anything it doesn't know.
"""
import math
import random

import pygame

from .sprites import THEMES, shade, mix, outlined, orb
from .pixel import shade_layer, _edge, _apply

ART = 16
SC = 2
OUTLINE = (34, 28, 40)
_cache = {}

CITY_THEMES = ("city", "industrial", "neon")


def _rng(*parts):
    return random.Random(":".join(str(p) for p in parts))


def _up(surf):
    return pygame.transform.scale(surf, (surf.get_width() * SC, surf.get_height() * SC))


def _sprite(surf, line=True):
    return _up(outlined(surf, OUTLINE) if line else surf)


def _speckle(s, rng, cols, n, size=1):
    w, h = s.get_size()
    for _ in range(n):
        x, y = rng.randrange(w), rng.randrange(h)
        c = rng.choice(cols)
        if size == 1:
            s.set_at((x, y), c)
        else:
            pygame.draw.rect(s, c, (x, y, size, rng.choice((1, size))))


def _wood(s, rect, base=(168, 116, 70)):
    x, y, w, h = rect
    pygame.draw.rect(s, base, rect)
    pygame.draw.line(s, shade(base, 1.2), (x, y), (x + w - 1, y))
    pygame.draw.line(s, shade(base, 0.7), (x, y + h - 1), (x + w - 1, y + h - 1))


# ---------------------------------------------------------------------------
# ground textures (64x64 at art resolution)
def ground_tex(theme):
    th = THEMES[theme]
    base = th["ground"]
    rng = _rng("cg", theme)
    s = pygame.Surface((64, 64))
    s.fill(base)
    if theme in ("city", "neon"):
        seam = shade(base, 0.84 if theme == "city" else 0.78)
        for y in range(0, 64, 8):
            for x in range(0, 64, 8):
                c = shade(base, rng.choice((0.96, 1.0, 1.0, 1.03)))
                pygame.draw.rect(s, c, (x, y, 8, 8))
                pygame.draw.line(s, seam, (x, y + 7), (x + 7, y + 7))
                pygame.draw.line(s, seam, (x + 7, y), (x + 7, y + 7))
                s.set_at((x, y), shade(c, 1.08))
        _speckle(s, rng, [shade(base, 0.92), shade(base, 1.05)], 90)
        if theme == "neon":
            for _ in range(10):
                x, y = rng.randrange(8) * 8 + 7, rng.randrange(64)
                s.set_at((x, y), (110, 220, 240))
            for _ in range(30):
                s.set_at((rng.randrange(64), rng.randrange(64)), (226, 232, 250))
    elif theme == "industrial":
        _speckle(s, rng, [shade(base, 0.86), shade(base, 0.92), shade(base, 1.08)], 520)
        for _ in range(26):
            x, y = rng.randrange(64), rng.randrange(64)
            pygame.draw.rect(s, shade(base, 0.78), (x, y + 1, 2, 1))
            pygame.draw.rect(s, shade(base, 1.18), (x, y, 2, 1))
        for _ in range(2):
            x, y = rng.randrange(8, 56), rng.randrange(8, 56)
            pygame.draw.ellipse(s, shade(base, 0.82), (x, y, 9, 4))
            pygame.draw.ellipse(s, shade(base, 0.74), (x + 2, y + 1, 4, 2))
    elif theme in ("desert", "oasis"):
        for y in range(3, 64, 7 if theme == "desert" else 11):
            ph = rng.uniform(0, 6)
            for x in range(64):
                yy = y + int(round(math.sin(x / 7.0 + ph) * 1.5))
                s.set_at((x, yy % 64), shade(base, 0.9))
                s.set_at((x, (yy - 1) % 64), shade(base, 1.05))
        _speckle(s, rng, [shade(base, 0.93), shade(base, 1.06), shade(base, 0.86)], 160)
        if theme == "oasis":
            for _ in range(6):
                x, y = rng.randrange(4, 60), rng.randrange(4, 60)
                for dx, hgt in ((-1, 2), (0, 3), (1, 2)):
                    pygame.draw.line(s, (130, 170, 90), (x + dx, y), (x + dx, y - hgt + 1))
    elif theme == "marsh":
        for _ in range(14):
            x, y = rng.randrange(64), rng.randrange(64)
            pygame.draw.ellipse(s, shade(base, rng.choice((0.86, 0.9, 1.06))), (x - 5, y - 2, 10, 5))
        _speckle(s, rng, [shade(base, 0.82), shade(base, 1.12), (126, 150, 84)], 300)
        for _ in range(5):
            x, y = rng.randrange(64), rng.randrange(64)
            pygame.draw.ellipse(s, (82, 104, 96), (x, y, 4, 2))
            s.set_at((x + 1, y), (150, 176, 170))
    return s


def path_tex(theme):
    th = THEMES[theme]
    base = th["path"]
    rng = _rng("cp", theme)
    s = pygame.Surface((64, 64))
    s.fill(base)
    if theme in CITY_THEMES:
        _speckle(s, rng, [shade(base, 0.9), shade(base, 1.1), shade(base, 0.94)], 420)
        for _ in range(3):
            x, y = rng.randrange(64), rng.randrange(64)
            pts = [(x, y)]
            for _ in range(4):
                x += rng.randint(1, 3)
                y += rng.randint(-1, 1)
                pts.append((x, y))
            pygame.draw.lines(s, shade(base, 0.8), False, pts)
    elif theme == "oasis":
        for y in range(0, 64, 8):
            off = (y // 8 % 2) * 6
            for x in range(-12, 64, 12):
                c = shade(base, rng.choice((0.95, 1.0, 1.05)))
                pygame.draw.rect(s, c, (x + off, y, 12, 8))
                pygame.draw.rect(s, shade(base, 0.84), (x + off, y, 12, 8), 1)
                s.set_at((x + off + 1, y + 1), shade(base, 1.12))
    elif theme == "marsh":
        _speckle(s, rng, [shade(base, 0.88), shade(base, 1.08)], 260, 2)
        for _ in range(4):
            x, y = rng.randrange(60), rng.randrange(60)
            pygame.draw.ellipse(s, shade(base, 0.8), (x, y, 3, 4))
            pygame.draw.ellipse(s, shade(base, 0.8), (x + 4, y + 2, 3, 4))
    else:
        _speckle(s, rng, [shade(base, 0.9), shade(base, 1.08)], 260, 2)
        for _ in range(12):
            x, y = rng.randrange(1, 62), rng.randrange(1, 62)
            pygame.draw.rect(s, shade(base, 0.72), (x, y + 1, 2, 1))
            pygame.draw.rect(s, shade(base, 1.18), (x, y, 2, 1))
    return s


def lawn_tex(theme):
    base = THEMES[theme].get("lawn", (120, 190, 92))
    rng = _rng("lawn", theme)
    s = pygame.Surface((64, 64))
    s.fill(base)
    _speckle(s, rng, [shade(base, 0.92), shade(base, 1.07)], 300, 2)
    for _ in range(16):
        x, y = rng.randrange(2, 62), rng.randrange(3, 63)
        for dx, hgt in ((-2, 2), (0, 3), (2, 2)):
            pygame.draw.line(s, shade(base, 0.76), (x + dx, y), (x + dx + (dx > 0) - (dx < 0), y - hgt + 1))
        s.set_at((x, y - 2), shade(base, 1.2))
    return s


def ground_detail(s, theme, x, y, rng):
    base = THEMES[theme]["ground"]
    r = rng.random()
    if theme in ("city", "neon"):
        if r < 0.2:
            pygame.draw.ellipse(s, shade(base, 0.88), (x - 2, y, 5, 2))
        elif r < 0.3:
            s.set_at((x, y), (240, 240, 236))
    elif theme == "industrial":
        if r < 0.3:
            pygame.draw.line(s, (120, 110, 100), (x, y), (x + 3, y))
            s.set_at((x + 1, y - 1), (170, 160, 150))
        elif r < 0.5:
            for dx, hgt in ((-1, 2), (0, 3), (1, 2)):
                pygame.draw.line(s, (120, 140, 70), (x + dx, y), (x + dx, y - hgt + 1))
    elif theme in ("desert", "oasis"):
        if r < 0.25:
            pygame.draw.rect(s, shade(base, 0.75), (x, y, 2, 1))
            s.set_at((x, y - 1), shade(base, 1.15))
        elif r < 0.35:
            pygame.draw.line(s, (240, 236, 226), (x, y), (x + 3, y))
            pygame.draw.line(s, (240, 236, 226), (x + 1, y - 1), (x + 1, y + 1))
    elif theme == "marsh":
        if r < 0.4:
            for dx, hgt in ((-2, 3), (0, 4), (2, 3)):
                pygame.draw.line(s, (60, 96, 56), (x + dx, y), (x + dx, y - hgt + 1))
        elif r < 0.55:
            pygame.draw.circle(s, (220, 220, 150), (x, y), 1)


def bank(theme):
    return {
        "city": ((160, 160, 168), (120, 120, 130)), "neon": ((70, 64, 100), (46, 42, 70)),
        "industrial": ((120, 112, 104), (86, 80, 76)), "desert": ((214, 178, 118), (176, 138, 90)),
        "oasis": ((208, 180, 130), (170, 140, 100)), "marsh": ((86, 96, 62), (62, 70, 46)),
        "interior": ((150, 120, 90), (110, 84, 60)),
    }.get(theme, ((150, 112, 72), (112, 80, 52)))


def cliff(theme):
    return {
        "desert": ((220, 164, 110), (190, 122, 80), (150, 90, 60)),
        "oasis": ((222, 176, 124), (190, 136, 92), (150, 100, 70)),
        "industrial": ((130, 120, 114), (98, 90, 88), (70, 64, 64)),
        "city": ((176, 176, 186), (134, 134, 146), (100, 100, 112)),
        "neon": ((84, 78, 120), (58, 54, 90), (40, 36, 66)),
        "marsh": ((110, 110, 84), (82, 80, 62), (58, 56, 44)),
    }.get(theme)


def road_marks(out, gm):
    """Lane dashes on two-wide roads, zebra crossings on 'z' tiles."""
    rows = gm.base_rows
    road = set(",0123456789")
    col = (236, 214, 110) if gm.theme != "neon" else (120, 230, 250)

    def r(x, y):
        return 0 <= x < gm.w and 0 <= y < gm.h and rows[y][x] in road

    for y in range(gm.h - 1):
        for x in range(gm.w):
            if x % 2 == 0 and r(x, y) and r(x, y + 1) and not r(x, y - 1) and not r(x, y + 2):
                if r(x - 1, y) or r(x + 1, y):
                    pygame.draw.rect(out, col, (x * ART + 3, (y + 1) * ART - 1, 9, 2))
    for x in range(gm.w - 1):
        for y in range(gm.h):
            if y % 2 == 0 and r(x, y) and r(x + 1, y) and not r(x - 1, y) and not r(x + 2, y):
                if r(x, y - 1) or r(x, y + 1):
                    pygame.draw.rect(out, col, ((x + 1) * ART - 1, y * ART + 3, 2, 9))
    for y in range(gm.h):
        for x in range(gm.w):
            if rows[y][x] != "z":
                continue
            X, Y = x * ART, y * ART
            vert = r(x, y - 1) or r(x, y + 1)
            horiz = (r(x - 1, y) or r(x + 1, y)) and not vert
            for i in range(0, 16, 5):
                if horiz:
                    pygame.draw.rect(out, (236, 236, 240), (X + 1, Y + i + 1, 14, 3))
                else:
                    pygame.draw.rect(out, (236, 236, 240), (X + i + 1, Y + 1, 3, 14))


# ---------------------------------------------------------------------------
# trees for the new themes (32x30 canvas, anchored bottom centre like world_art.tree)
def tree(theme, style, var):
    W, H = 32, 30
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    cx = W // 2
    rng = _rng("ctree", theme, style, var)
    leaf = THEMES[theme]["leaf"]
    if style == "cactus":
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        g = shade(leaf, rng.choice((0.94, 1.0, 1.06)))
        if var % 4 == 3:   # barrel cactus
            pygame.draw.ellipse(lay, g, (cx - 7, 15, 14, 14))
            lay = shade_layer(lay)
            for dx in (-4, -1, 2, 5):
                pygame.draw.line(lay, shade(g, 0.72), (cx + dx, 17), (cx + dx, 27))
            for dx in (-3, 0, 3):
                lay.set_at((cx + dx, 15), (250, 130, 170))
            pygame.draw.circle(lay, (250, 120, 160), (cx, 15), 2)
        else:
            top = 4 + var % 3
            pygame.draw.rect(lay, g, (cx - 4, top, 8, 29 - top), border_radius=4)
            la = 13 + var % 2 * 2
            pygame.draw.rect(lay, g, (cx - 10, la, 7, 4), border_radius=2)
            pygame.draw.rect(lay, g, (cx - 10, la - 7, 4, 10), border_radius=2)
            if var % 2 == 0:
                ra = 17
                pygame.draw.rect(lay, g, (cx + 3, ra, 7, 4), border_radius=2)
                pygame.draw.rect(lay, g, (cx + 6, ra - 6, 4, 10), border_radius=2)
            lay = shade_layer(lay)
            for dx in (-2, 1):
                pygame.draw.line(lay, shade(g, 0.74), (cx + dx, top + 3), (cx + dx, 27))
            for _ in range(8):
                x, y = rng.randrange(cx - 4, cx + 4), rng.randrange(top + 2, 27)
                lay.set_at((x, y), (250, 246, 220))
            if var % 3 == 1:
                pygame.draw.circle(lay, (250, 120, 160), (cx, top), 2)
                lay.set_at((cx, top - 1), (255, 220, 230))
        s.blit(lay, (0, 0))
    elif style == "willow":
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        bark = (88, 70, 54)
        pygame.draw.polygon(lay, bark, [(cx - 4, 29), (cx - 2, 12), (cx + 2, 12), (cx + 5, 29)])
        pygame.draw.line(lay, bark, (cx - 2, 26), (cx - 7, 29), 2)
        pygame.draw.line(lay, bark, (cx + 2, 26), (cx + 8, 29), 2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        g = shade(leaf, rng.choice((0.92, 1.0, 1.08)))
        for bx, by, r in ((cx, 8, 9), (cx - 8, 11, 6), (cx + 8, 11, 6), (cx, 3, 6)):
            pygame.draw.circle(lay, g, (bx, by), r)
        for x in range(cx - 13, cx + 14, 2):
            ln = rng.randint(8, 15) - abs(x - cx) // 3
            pygame.draw.line(lay, shade(g, 0.9), (x, 10), (x, 10 + ln))
        lay = shade_layer(lay)
        for x in range(cx - 12, cx + 13, 3):
            ln = rng.randint(4, 12)
            pygame.draw.line(lay, (150, 160, 120), (x, 12), (x, 12 + ln))
        for _ in range(26):
            x, y = rng.randrange(W), rng.randrange(14)
            if lay.get_at((x, y)).a:
                lay.set_at((x, y), shade(g, 1.25))
        s.blit(lay, (0, 0))
    elif style == "crystaltree":
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.rect(lay, (70, 56, 96), (cx - 1, 14, 3, 15))
        pygame.draw.polygon(lay, (70, 56, 96), [(cx - 4, 29), (cx, 24), (cx + 4, 29)])
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        cols = ((120, 220, 250), (240, 120, 220), (170, 140, 255), (130, 240, 190))
        c = cols[var % len(cols)]
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        for (dx, top, w, h) in ((-6, 6, 5, 12), (0, 1, 6, 15), (6, 5, 5, 12)):
            x = cx + dx
            pygame.draw.polygon(lay, c, [(x - w, top + h), (x - w + 1, top + 3), (x, top), (x + w - 1, top + 3),
                                         (x + w, top + h), (x, top + h + 3)])
        lay = shade_layer(lay)
        for (dx, top) in ((-6, 7), (0, 2), (6, 6)):
            pygame.draw.line(lay, shade(c, 1.5), (cx + dx, top + 2), (cx + dx, top + 10))
        s.blit(lay, (0, 0))
    return _sprite(s)


# ---------------------------------------------------------------------------
# props
PROPS = {
    "streetlamp": (1, 1, None), "fountain": (3, 2, None), "car": (2, 1, None), "busstop": (2, 1, None),
    "vending": (1, 1, None), "billboard": (3, 1, [(0, 0), (2, 0)]), "neon": (1, 1, None), "bin": (1, 1, None),
    "hydrant": (1, 1, None), "cone": (1, 1, None), "container": (3, 2, None), "pipes": (3, 1, None),
    "tank": (2, 2, None), "cactus_s": (1, 1, None), "bones": (2, 1, None), "drill": (2, 2, None),
    "banner": (1, 1, None), "torch": (1, 1, None), "lantern": (1, 1, None), "parasol": (1, 1, None),
    "table": (1, 1, None), "skull": (1, 1, None), "generator": (2, 1, None), "obelisk": (1, 1, None),
    "kiosk": (2, 1, None), "bikes": (2, 1, None), "flowerbed": (2, 1, None), "signpost": (1, 1, None),
    "reeds": (1, 1, None), "lilypad": (1, 1, []), "crane": (2, 2, [(0, 1), (1, 1)]), "rail": (3, 1, []),
}
ANIMATED = {"fountain": 4, "neon": 2, "torch": 4, "lantern": 2, "drill": 2, "generator": 2, "vending": 1,
            "billboard": 2}
CAR_COLS = [(214, 64, 60), (60, 110, 210), (240, 200, 70), (236, 236, 240), (70, 160, 110), (150, 90, 190)]
NEON_COLS = [(255, 90, 190), (90, 230, 250), (255, 220, 90), (160, 120, 255)]


def prop_art(kind, theme, frame, var):
    snow = theme in ("snow", "summit")
    if kind == "streetlamp":
        s = pygame.Surface((16, 40), pygame.SRCALPHA)
        pole = (70, 74, 90) if theme != "neon" else (60, 54, 86)
        pygame.draw.rect(s, pole, (7, 9, 2, 30))
        pygame.draw.rect(s, shade(pole, 1.3), (7, 9, 1, 30))
        pygame.draw.rect(s, shade(pole, 0.8), (5, 36, 6, 4))
        pygame.draw.line(s, pole, (8, 9), (12, 7))
        pygame.draw.rect(s, shade(pole, 0.9), (10, 6, 6, 3))
        glow = (255, 240, 190) if theme != "neon" else (190, 240, 255)
        pygame.draw.rect(s, glow, (11, 9, 4, 1))
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (10, 5, 6, 1))
        return s
    if kind == "fountain":
        s = pygame.Surface((48, 36), pygame.SRCALPHA)
        lay = pygame.Surface((48, 36), pygame.SRCALPHA)
        stone = (196, 196, 206) if theme != "neon" else (130, 120, 170)
        pygame.draw.ellipse(lay, stone, (1, 14, 46, 21))
        lay = shade_layer(lay)
        pygame.draw.ellipse(lay, shade(stone, 0.8), (4, 16, 40, 15))
        water = (90, 170, 230) if theme != "neon" else (90, 200, 240)
        pygame.draw.ellipse(lay, water, (5, 17, 38, 13))
        for i in range(4):
            a = (frame + i) % 4
            x = 10 + i * 8
            pygame.draw.line(lay, shade(water, 1.35), (x + a, 21 + (i % 2) * 4), (x + a + 3, 21 + (i % 2) * 4))
        pygame.draw.rect(lay, stone, (21, 8, 6, 15))
        pygame.draw.ellipse(lay, shade(stone, 1.05), (16, 6, 16, 6))
        s.blit(lay, (0, 0))
        jet = (220, 244, 255)
        h = (12, 14, 13, 15)[frame % 4]
        pygame.draw.line(s, jet, (24, 6), (24, 6 - h // 2))
        for k, dx in enumerate((-1, 1)):
            pts = [(24, 6 - h // 2)]
            for t in range(1, 7):
                pts.append((24 + dx * t * 1.6, 6 - h // 2 + t * t * 0.45))
            pygame.draw.lines(s, jet, False, pts)
        for dx in (-8, 8):
            s.set_at((24 + dx, 17 + frame % 2), (240, 250, 255))
        return s
    if kind == "car":
        s = pygame.Surface((32, 20), pygame.SRCALPHA)
        col = CAR_COLS[var % len(CAR_COLS)]
        lay = pygame.Surface((32, 20), pygame.SRCALPHA)
        pygame.draw.rect(lay, col, (1, 8, 30, 8), border_radius=3)
        pygame.draw.polygon(lay, col, [(7, 9), (10, 3), (22, 3), (26, 9)])
        lay = shade_layer(lay)
        glass = (150, 200, 230)
        pygame.draw.polygon(lay, glass, [(9, 9), (11, 4), (15, 4), (15, 9)])
        pygame.draw.polygon(lay, glass, [(17, 9), (17, 4), (21, 4), (24, 9)])
        pygame.draw.line(lay, (230, 246, 255), (11, 8), (13, 5))
        pygame.draw.line(lay, shade(col, 0.7), (16, 10), (16, 14))
        pygame.draw.rect(lay, (255, 236, 160), (28, 10, 3, 2))
        pygame.draw.rect(lay, (230, 70, 60), (1, 10, 2, 2))
        s.blit(lay, (0, 0))
        for x in (8, 24):
            pygame.draw.circle(s, (40, 38, 46), (x, 16), 3)
            pygame.draw.circle(s, (150, 150, 160), (x, 16), 1)
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (10, 2, 12, 2))
        return s
    if kind == "busstop":
        s = pygame.Surface((32, 30), pygame.SRCALPHA)
        frame_c = (80, 86, 104)
        for x in (2, 28):
            pygame.draw.rect(s, frame_c, (x, 6, 2, 23))
        glass = pygame.Surface((32, 30), pygame.SRCALPHA)
        pygame.draw.rect(glass, (170, 210, 236, 150), (4, 8, 24, 16))
        s.blit(glass, (0, 0))
        pygame.draw.line(s, (230, 246, 255), (6, 22), (12, 10))
        pygame.draw.rect(s, (60, 120, 200), (0, 3, 32, 4))
        pygame.draw.rect(s, shade((60, 120, 200), 1.3), (0, 3, 32, 1))
        _wood(s, (6, 21, 20, 3), (170, 120, 76))
        pygame.draw.rect(s, (240, 200, 60), (24, 9, 4, 6))
        pygame.draw.rect(s, (60, 120, 200), (25, 10, 2, 2))
        return s
    if kind == "vending":
        s = pygame.Surface((16, 26), pygame.SRCALPHA)
        lay = pygame.Surface((16, 26), pygame.SRCALPHA)
        col = (210, 60, 70) if var % 2 == 0 else (60, 120, 210)
        pygame.draw.rect(lay, col, (2, 2, 12, 23), border_radius=1)
        lay = shade_layer(lay)
        pygame.draw.rect(lay, (210, 236, 250), (4, 4, 6, 12))
        for row in range(3):
            for k in range(2):
                c = ((250, 90, 90), (90, 200, 120), (250, 210, 80))[(row + k) % 3]
                pygame.draw.rect(lay, c, (5 + k * 3, 5 + row * 4, 2, 3))
        pygame.draw.rect(lay, (40, 36, 46), (4, 19, 6, 3))
        pygame.draw.rect(lay, (240, 230, 120), (11, 6, 2, 3))
        s.blit(lay, (0, 0))
        return s
    if kind == "billboard":
        s = pygame.Surface((48, 40), pygame.SRCALPHA)
        for x in (6, 40):
            pygame.draw.rect(s, (80, 84, 96), (x, 20, 3, 20))
        lay = pygame.Surface((48, 40), pygame.SRCALPHA)
        pygame.draw.rect(lay, (60, 62, 76), (1, 1, 46, 22))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        ads = [((250, 200, 90), (230, 90, 80)), ((120, 210, 240), (60, 110, 200)), ((250, 150, 200), (150, 80, 200))]
        a, b = ads[var % len(ads)]
        pygame.draw.rect(s, a, (3, 3, 42, 18))
        pygame.draw.rect(s, b, (3, 15, 42, 6))
        s.blit(orb(b, 14), (6, 4))
        for i, w in enumerate((18, 14, 20)):
            pygame.draw.rect(s, shade(b, 0.8), (24, 5 + i * 3, w // 2 + 4, 1))
        if frame % 2 and theme == "neon":
            pygame.draw.rect(s, (255, 255, 255), (3, 3, 42, 18), 1)
        return s
    if kind == "neon":
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        c = NEON_COLS[var % len(NEON_COLS)]
        pygame.draw.rect(s, (40, 36, 56), (7, 12, 2, 12))
        pygame.draw.rect(s, (30, 26, 44), (1, 1, 14, 12), border_radius=2)
        on = c if frame == 0 else shade(c, 0.86)
        shape = var // len(NEON_COLS) % 3
        if shape == 0:
            pygame.draw.circle(s, on, (8, 7), 4, 1)
            s.set_at((8, 7), on)
        elif shape == 1:
            pygame.draw.polygon(s, on, [(8, 3), (12, 10), (4, 10)], 1)
        else:
            pygame.draw.line(s, on, (4, 4), (12, 4))
            pygame.draw.line(s, on, (8, 4), (8, 10))
            pygame.draw.line(s, on, (4, 10), (12, 10))
        pygame.draw.rect(s, shade(c, 0.6), (1, 1, 14, 12), 1, border_radius=2)
        return s
    if kind == "bin":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        col = (70, 130, 90) if var % 2 == 0 else (90, 96, 110)
        pygame.draw.rect(lay, col, (4, 5, 8, 10), border_radius=1)
        pygame.draw.rect(lay, shade(col, 1.15), (3, 3, 10, 3), border_radius=1)
        lay = shade_layer(lay)
        for x in (6, 9):
            pygame.draw.line(lay, shade(col, 0.78), (x, 7), (x, 13))
        s.blit(lay, (0, 0))
        return s
    if kind == "hydrant":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        red = (220, 60, 56)
        pygame.draw.rect(lay, red, (5, 5, 6, 10), border_radius=2)
        pygame.draw.rect(lay, red, (3, 8, 10, 3))
        pygame.draw.rect(lay, shade(red, 1.1), (6, 3, 4, 3))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (240, 210, 90), (5, 14, 6, 2))
        return s
    if kind == "cone":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.polygon(s, (250, 130, 40), [(5, 14), (8, 3), (11, 14)])
        pygame.draw.rect(s, (250, 250, 250), (6, 8, 4, 2))
        pygame.draw.rect(s, (220, 100, 30), (3, 13, 10, 2))
        return s
    if kind == "container":
        s = pygame.Surface((48, 34), pygame.SRCALPHA)
        cols = [(200, 80, 60), (60, 120, 180), (80, 150, 90), (220, 170, 60)]
        c = cols[var % len(cols)]
        lay = pygame.Surface((48, 34), pygame.SRCALPHA)
        pygame.draw.rect(lay, shade(c, 1.12), (1, 2, 46, 10))
        pygame.draw.rect(lay, c, (1, 12, 46, 21))
        lay = shade_layer(lay)
        for x in range(4, 46, 4):
            pygame.draw.line(lay, shade(c, 0.78), (x, 13), (x, 31))
        pygame.draw.line(lay, shade(c, 0.6), (1, 12), (46, 12))
        pygame.draw.rect(lay, shade(c, 0.85), (33, 14, 12, 17), 1)
        pygame.draw.line(lay, shade(c, 0.7), (39, 14), (39, 30))
        s.blit(lay, (0, 0))
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (1, 2, 46, 4))
        return s
    if kind == "pipes":
        s = pygame.Surface((48, 22), pygame.SRCALPHA)
        lay = pygame.Surface((48, 22), pygame.SRCALPHA)
        for i, (y, c) in enumerate(((5, (150, 156, 170)), (12, (190, 120, 70)))):
            pygame.draw.rect(lay, c, (0, y, 48, 6), border_radius=3)
            for x in (6, 24, 42):
                pygame.draw.rect(lay, shade(c, 0.8), (x, y - 1, 3, 8))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        for x in (10, 36):
            pygame.draw.rect(s, (80, 80, 90), (x, 17, 2, 5))
        pygame.draw.circle(s, (220, 60, 50), (30, 4), 2)
        return s
    if kind == "tank":
        s = pygame.Surface((32, 40), pygame.SRCALPHA)
        lay = pygame.Surface((32, 40), pygame.SRCALPHA)
        c = (196, 200, 210) if var % 2 == 0 else (200, 170, 110)
        pygame.draw.rect(lay, c, (3, 8, 26, 30))
        pygame.draw.ellipse(lay, c, (3, 34, 26, 6))
        pygame.draw.ellipse(lay, shade(c, 1.12), (3, 4, 26, 9))
        lay = shade_layer(lay)
        for y in (16, 26):
            pygame.draw.line(lay, shade(c, 0.78), (3, y), (28, y))
        pygame.draw.line(lay, (80, 80, 90), (26, 10), (26, 36))
        for y in range(12, 36, 3):
            pygame.draw.line(lay, (80, 80, 90), (25, y), (27, y))
        s.blit(lay, (0, 0))
        if snow:
            pygame.draw.ellipse(s, (250, 252, 255), (4, 4, 24, 7))
        return s
    if kind == "cactus_s":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        g = (100, 160, 90)
        pygame.draw.ellipse(lay, g, (4, 5, 8, 10))
        pygame.draw.ellipse(lay, g, (1, 8, 5, 6))
        pygame.draw.ellipse(lay, g, (10, 7, 5, 6))
        lay = shade_layer(lay)
        lay.set_at((8, 5), (250, 120, 160))
        s.blit(lay, (0, 0))
        return s
    if kind == "bones":
        s = pygame.Surface((32, 16), pygame.SRCALPHA)
        bone = (236, 228, 206)
        pygame.draw.line(s, bone, (4, 11), (26, 9), 2)
        for i in range(5):
            x = 8 + i * 4
            pygame.draw.arc(s, bone, (x - 3, 3, 7, 10), 0.2, 2.9, 1)
        pygame.draw.ellipse(s, bone, (24, 5, 7, 6))
        s.set_at((27, 7), (60, 50, 50))
        return s
    if kind == "skull":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(lay, (226, 218, 196), (3, 5, 10, 8))
        pygame.draw.polygon(lay, (226, 218, 196), [(3, 7), (0, 3), (4, 6)])
        pygame.draw.polygon(lay, (226, 218, 196), [(13, 7), (16, 3), (12, 6)])
        lay = shade_layer(lay)
        for x in (6, 10):
            lay.set_at((x, 8), (60, 50, 50))
        s.blit(lay, (0, 0))
        return s
    if kind == "drill":
        s = pygame.Surface((32, 44), pygame.SRCALPHA)
        lay = pygame.Surface((32, 44), pygame.SRCALPHA)
        frame_c = (90, 70, 120)
        pygame.draw.polygon(lay, frame_c, [(4, 42), (14, 2), (18, 2), (28, 42), (24, 42), (16, 10), (8, 42)])
        pygame.draw.rect(lay, (60, 56, 70), (6, 30, 20, 10))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (150, 80, 200), (7, 31, 18, 3))
        bit = 34 + frame % 2
        pygame.draw.polygon(s, (170, 170, 180), [(13, bit), (19, bit), (16, bit + 8)])
        pygame.draw.circle(s, (200, 120, 255), (16, 5), 2)
        return s
    if kind == "banner":
        s = pygame.Surface((16, 34), pygame.SRCALPHA)
        pygame.draw.rect(s, (70, 64, 80), (3, 2, 2, 32))
        lay = pygame.Surface((16, 34), pygame.SRCALPHA)
        pygame.draw.polygon(lay, (90, 50, 140), [(5, 3), (15, 3), (15, 18), (10, 15), (5, 18)])
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.circle(s, (230, 200, 255), (10, 9), 3)
        pygame.draw.circle(s, (90, 50, 140), (11, 8), 3)
        return s
    if kind == "torch":
        s = pygame.Surface((16, 30), pygame.SRCALPHA)
        pygame.draw.rect(s, (110, 80, 50), (7, 10, 2, 20))
        pygame.draw.rect(s, (150, 110, 70), (5, 8, 6, 4))
        h = (6, 8, 5, 7)[frame % 4]
        pygame.draw.polygon(s, (240, 100, 30), [(5, 8), (8, 8 - h), (11, 8)])
        pygame.draw.polygon(s, (255, 210, 90), [(6, 8), (8, 8 - h * 0.6), (10, 8)])
        return s
    if kind == "lantern":
        s = pygame.Surface((16, 30), pygame.SRCALPHA)
        pygame.draw.rect(s, (90, 70, 50), (7, 6, 2, 24))
        pygame.draw.line(s, (90, 70, 50), (8, 6), (12, 6))
        glow = (255, 214, 120) if frame == 0 else (255, 200, 100)
        pygame.draw.rect(s, (200, 70, 60), (10, 7, 5, 8), border_radius=2)
        pygame.draw.rect(s, glow, (11, 8, 3, 6), border_radius=1)
        return s
    if kind == "parasol":
        s = pygame.Surface((16, 30), pygame.SRCALPHA)
        pygame.draw.rect(s, (200, 200, 200), (7, 8, 2, 21))
        lay = pygame.Surface((16, 30), pygame.SRCALPHA)
        c = ((230, 90, 80), (60, 150, 210), (240, 190, 60))[var % 3]
        pygame.draw.polygon(lay, c, [(0, 10), (8, 1), (16, 10)])
        lay = shade_layer(lay)
        for x in (4, 8, 12):
            pygame.draw.line(lay, (250, 250, 245), (8, 2), (x, 10))
        s.blit(lay, (0, 0))
        _wood(s, (3, 20, 10, 2), (180, 130, 80))
        return s
    if kind == "table":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (240, 240, 236), (2, 5, 12, 5))
        pygame.draw.rect(s, (110, 110, 120), (7, 9, 2, 6))
        for x in (0, 13):
            pygame.draw.rect(s, (170, 120, 80), (x, 9, 3, 5))
        pygame.draw.circle(s, (250, 250, 250), (8, 7), 1)
        return s
    if kind == "generator":
        s = pygame.Surface((32, 24), pygame.SRCALPHA)
        lay = pygame.Surface((32, 24), pygame.SRCALPHA)
        pygame.draw.rect(lay, (80, 76, 96), (2, 6, 28, 17), border_radius=2)
        lay = shade_layer(lay)
        for x in range(5, 19, 3):
            pygame.draw.line(lay, (50, 46, 60), (x, 9), (x, 19))
        s.blit(lay, (0, 0))
        c = (190, 110, 255) if frame % 2 == 0 else (140, 80, 200)
        pygame.draw.rect(s, c, (22, 10, 5, 4))
        pygame.draw.rect(s, (230, 200, 80), (22, 16, 2, 2))
        return s
    if kind == "obelisk":
        s = pygame.Surface((16, 36), pygame.SRCALPHA)
        lay = pygame.Surface((16, 36), pygame.SRCALPHA)
        stone = (214, 180, 120) if theme in ("desert", "oasis") else (150, 140, 170)
        pygame.draw.polygon(lay, stone, [(4, 34), (5, 6), (8, 1), (11, 6), (12, 34)])
        pygame.draw.rect(lay, shade(stone, 0.9), (2, 31, 12, 4))
        lay = shade_layer(lay)
        for y in (12, 18, 24):
            pygame.draw.line(lay, shade(stone, 0.7), (7, y), (9, y))
        lay.set_at((8, 8), (255, 200, 80))
        s.blit(lay, (0, 0))
        return s
    if kind == "kiosk":
        s = pygame.Surface((32, 30), pygame.SRCALPHA)
        lay = pygame.Surface((32, 30), pygame.SRCALPHA)
        pygame.draw.rect(lay, (236, 230, 214), (3, 12, 26, 17))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (60, 50, 50), (6, 15, 20, 6))
        for i, c in enumerate(((250, 200, 80), (240, 110, 90), (130, 200, 120), (250, 240, 230))):
            pygame.draw.rect(s, c, (7 + i * 5, 16, 3, 4))
        for i in range(6):
            c = (230, 80, 70) if i % 2 == 0 else (250, 250, 250)
            pygame.draw.polygon(s, c, [(1 + i * 5, 6), (6 + i * 5, 6), (6 + i * 5, 12), (3 + i * 5, 14),
                                       (1 + i * 5, 12)])
        return s
    if kind == "bikes":
        s = pygame.Surface((32, 16), pygame.SRCALPHA)
        for i, c in enumerate(((60, 120, 200), (220, 80, 70), (80, 160, 90))):
            x = 4 + i * 9
            pygame.draw.circle(s, (50, 50, 60), (x, 11), 3, 1)
            pygame.draw.circle(s, (50, 50, 60), (x + 6, 11), 3, 1)
            pygame.draw.line(s, c, (x, 11), (x + 3, 6))
            pygame.draw.line(s, c, (x + 3, 6), (x + 6, 11))
            pygame.draw.line(s, c, (x + 2, 6), (x + 5, 6))
        pygame.draw.line(s, (150, 150, 160), (1, 13), (31, 13))
        return s
    if kind == "flowerbed":
        s = pygame.Surface((32, 16), pygame.SRCALPHA)
        lay = pygame.Surface((32, 16), pygame.SRCALPHA)
        pygame.draw.rect(lay, (170, 170, 178), (1, 7, 30, 8))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (90, 70, 50), (3, 8, 26, 4))
        rng = _rng("bed", var)
        for i in range(8):
            x = 4 + i * 3
            c = rng.choice([(250, 90, 120), (255, 220, 80), (250, 250, 250), (170, 140, 255), (255, 150, 60)])
            pygame.draw.line(s, (70, 140, 60), (x + 1, 9), (x + 1, 6))
            pygame.draw.rect(s, c, (x, 4 + i % 2, 3, 3))
        return s
    if kind == "signpost":
        s = pygame.Surface((16, 26), pygame.SRCALPHA)
        pygame.draw.rect(s, (90, 96, 110), (7, 4, 2, 22))
        pygame.draw.polygon(s, (60, 140, 90), [(1, 4), (12, 4), (15, 7), (12, 10), (1, 10)])
        pygame.draw.polygon(s, (60, 110, 190), [(15, 12), (4, 12), (1, 15), (4, 18), (15, 18)])
        pygame.draw.line(s, (240, 240, 240), (3, 7), (10, 7))
        pygame.draw.line(s, (240, 240, 240), (6, 15), (13, 15))
        return s
    if kind == "reeds":
        s = pygame.Surface((16, 22), pygame.SRCALPHA)
        for i, x in enumerate((3, 6, 9, 12)):
            top = 4 + (i * 5) % 7
            pygame.draw.line(s, (90, 130, 70), (x, 21), (x + (i % 2), top))
            pygame.draw.rect(s, (120, 80, 50), (x + (i % 2) - 1, top, 3, 5), border_radius=1)
        return s
    if kind == "lilypad":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (80, 160, 80), (2, 6, 12, 7))
        pygame.draw.polygon(s, (0, 0, 0, 0), [(8, 9), (14, 7), (14, 10)])
        if var % 2:
            pygame.draw.circle(s, (250, 170, 200), (6, 8), 2)
            s.set_at((6, 8), (255, 240, 160))
        return s
    if kind == "crane":
        s = pygame.Surface((32, 60), pygame.SRCALPHA)
        y_c = (236, 190, 60)
        for x in (4, 12):
            pygame.draw.rect(s, y_c, (x, 10, 2, 48))
        for y in range(12, 58, 6):
            pygame.draw.line(s, shade(y_c, 0.8), (5, y), (13, y + 5))
        pygame.draw.rect(s, y_c, (0, 6, 32, 4))
        for x in range(2, 30, 4):
            pygame.draw.line(s, shade(y_c, 0.75), (x, 6), (x + 2, 9))
        pygame.draw.line(s, (60, 60, 70), (28, 10), (28, 28))
        pygame.draw.rect(s, (90, 90, 100), (25, 28, 6, 4))
        pygame.draw.rect(s, (70, 110, 170), (2, 12, 8, 6))
        return s
    if kind == "rail":
        s = pygame.Surface((48, 16), pygame.SRCALPHA)
        for x in range(1, 48, 5):
            _wood(s, (x, 3, 3, 12), (120, 90, 60))
        for y in (6, 11):
            pygame.draw.line(s, (150, 150, 160), (0, y), (47, y))
            pygame.draw.line(s, (200, 200, 210), (0, y - 1), (47, y - 1))
        return s
    raise KeyError(kind)


# ---------------------------------------------------------------------------
# modern buildings
TYPE_COLS = {"volt": (240, 200, 60), "grass": (90, 170, 90), "metal": (150, 160, 180), "earth": (200, 150, 90),
             "mystic": (190, 120, 230), "water": (70, 150, 230), "fire": (230, 100, 60), "frost": (140, 210, 240)}
WALLS = {"brick": (176, 94, 74), "cream": (226, 214, 186), "blue": (150, 166, 204), "mint": (168, 210, 188),
         "grey": (170, 172, 184), "sand": (220, 186, 136), "violet": (120, 100, 160), "rose": (214, 160, 170)}


class _B:
    def __init__(self, w, h, lift, eave=2):
        self.w, self.h, self.lift, self.eave = w, h, lift, eave
        self.W, self.H = w * ART + 2 * eave, h * ART + lift
        self.s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        self.lights = []
        self.chimneys = []
        self.labels = []
        self.x0, self.x1 = eave, self.W - eave
        self.base = self.H - 3

    def light(self, ax, ay, kind="window"):
        self.lights.append(((ax - self.eave) * SC, (ay - self.lift) * SC, kind))

    @property
    def door_cx(self):
        return self.eave + (self.w // 2) * ART + ART // 2

    def label(self, text, cx, cy, fg=(250, 248, 240), bg=(50, 60, 90), border=(30, 34, 50)):
        self.labels.append((text, cx, cy, fg, bg, border))


def _window(s, x, y, w, h, glass=(126, 184, 230), frame=(70, 70, 84), lit=False):
    pygame.draw.rect(s, frame, (x - 1, y - 1, w + 2, h + 2))
    g = glass if not lit else (250, 220, 140)
    pygame.draw.rect(s, g, (x, y, w, h))
    pygame.draw.line(s, shade(g, 1.3), (x, y + h - 1), (x + min(w, h) - 1, y))
    if w > 4 and h > 4:
        pygame.draw.line(s, shade(g, 1.15), (x + 2, y + h - 1), (x + min(w, h) + 1, y))


def _flat_roof(b, top, bottom, roof=(122, 120, 132), parapet=None, rng=None, details=True):
    s = b.s
    parapet = parapet or shade(roof, 1.2)
    pygame.draw.rect(s, parapet, (b.x0, top, b.x1 - b.x0, bottom - top))
    pygame.draw.rect(s, roof, (b.x0 + 2, top + 2, b.x1 - b.x0 - 4, bottom - top - 3))
    pygame.draw.line(s, shade(parapet, 1.15), (b.x0, top), (b.x1 - 1, top))
    pygame.draw.line(s, shade(parapet, 0.75), (b.x0, bottom - 1), (b.x1 - 1, bottom - 1))
    if details and rng is not None:
        for _ in range(rng.randint(1, 3)):
            w, h = rng.randint(6, 10), rng.randint(4, 6)
            x = rng.randrange(b.x0 + 4, max(b.x0 + 5, b.x1 - w - 4))
            y = rng.randrange(top + 3, max(top + 4, bottom - h - 2))
            pygame.draw.rect(s, (178, 180, 188), (x, y, w, h))
            pygame.draw.rect(s, (120, 122, 132), (x, y + h - 1, w, 1))
            pygame.draw.circle(s, (100, 100, 110), (x + w // 2, y + h // 2 - 1), min(w, h) // 2 - 1, 1)


def _facade(b, top, wall, rng, bricks=False):
    s = b.s
    lay = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.rect(lay, wall, (b.x0, top, b.x1 - b.x0, b.base - top))
    lay = shade_layer(lay)
    s.blit(lay, (0, 0))
    if bricks:
        for y in range(top + 2, b.base, 4):
            off = (y // 4 % 2) * 4
            for x in range(b.x0 + off, b.x1 - 1, 8):
                s.set_at((x, y), shade(wall, 0.84))
            pygame.draw.line(s, shade(wall, 0.92), (b.x0 + 1, y + 3), (b.x1 - 2, y + 3))
    pygame.draw.rect(s, (120, 118, 128), (b.x0, b.base, b.x1 - b.x0, 3))
    pygame.draw.line(s, (150, 148, 158), (b.x0, b.base), (b.x1 - 1, b.base))


def _glass_door(b, dw=12, dh=16, frame=(80, 84, 100), glass=(160, 210, 236), canopy=None):
    s = b.s
    cx = b.door_cx
    top = b.base - dh
    pygame.draw.rect(s, frame, (cx - dw // 2 - 1, top - 1, dw + 2, dh + 1))
    pygame.draw.rect(s, glass, (cx - dw // 2, top, dw, dh))
    pygame.draw.line(s, frame, (cx, top), (cx, b.base - 1))
    pygame.draw.line(s, shade(glass, 1.25), (cx - dw // 2 + 1, top + 6), (cx - dw // 2 + 4, top + 1))
    pygame.draw.line(s, shade(glass, 1.25), (cx + 1, top + 6), (cx + 4, top + 1))
    pygame.draw.rect(s, (150, 148, 156), (cx - dw // 2 - 2, b.base, dw + 4, 3))
    if canopy:
        pygame.draw.rect(s, canopy, (cx - dw // 2 - 4, top - 5, dw + 8, 4))
        pygame.draw.line(s, shade(canopy, 1.25), (cx - dw // 2 - 4, top - 5), (cx + dw // 2 + 3, top - 5))
        pygame.draw.line(s, shade(canopy, 0.7), (cx - dw // 2 - 4, top - 2), (cx + dw // 2 + 3, top - 2))
    b.light(cx, top + dh // 2, "door")


def _apartment(b, theme, style, rng):
    wall = WALLS.get(style, WALLS["brick"])
    roof_bot = 26
    _flat_roof(b, 0, roof_bot, rng=rng)
    _facade(b, roof_bot, wall, rng, bricks=style in ("brick", "rose"))
    s = b.s
    floors = [roof_bot + 5 + i * 18 for i in range(3)]
    cols = [b.x0 + i * ART + 4 for i in range(b.w)]
    for fy in floors:
        pygame.draw.line(s, shade(wall, 0.8), (b.x0, fy + 15), (b.x1 - 1, fy + 15))
        for i, wx in enumerate(cols):
            lit = rng.random() < 0.6
            _window(s, wx, fy, 8, 10, frame=shade(wall, 0.55))
            if lit:
                b.light(wx + 4, fy + 5)
            if (i + fy // 18) % 2 == 0:
                pygame.draw.rect(s, (90, 92, 104), (wx - 2, fy + 10, 12, 1))
                for k in range(wx - 2, wx + 10, 2):
                    pygame.draw.line(s, (90, 92, 104), (k, fy + 10), (k, fy + 13))
                pygame.draw.line(s, (130, 132, 146), (wx - 2, fy + 13), (wx + 9, fy + 13))
            elif rng.random() < 0.5:
                for k in range(3):
                    c = rng.choice([(250, 90, 120), (255, 220, 80), (170, 140, 255)])
                    pygame.draw.rect(s, (70, 140, 60), (wx + k * 3, fy + 11, 2, 1))
                    s.set_at((wx + k * 3, fy + 10), c)
    gy = roof_bot + 5 + 3 * 18
    for i, wx in enumerate(cols):
        if i == b.w // 2:
            continue
        _window(s, wx - 1, gy + 2, 10, 9, frame=shade(wall, 0.55))
        if rng.random() < 0.5:
            b.light(wx + 4, gy + 6)
    _glass_door(b, 12, 16, canopy=shade(wall, 0.6))


def _tower(b, theme, style, rng):
    s = b.s
    eclipse = style == "eclipse"
    glass = (92, 130, 186) if not eclipse else (54, 40, 84)
    if style == "gold":
        glass = (196, 160, 96)
    frame = (60, 66, 86) if not eclipse else (30, 24, 44)
    roof_bot = 20
    _flat_roof(b, 0, roof_bot, roof=(110, 114, 128) if not eclipse else (60, 50, 80), rng=rng)
    if eclipse:
        pygame.draw.circle(s, (220, 120, 255), (b.W // 2, 10), 5, 1)
        pygame.draw.circle(s, (60, 50, 80), (b.W // 2 + 2, 9), 4)
    else:
        pygame.draw.rect(s, (90, 90, 100), (b.W - 18, 2, 2, 12))
        s.set_at((b.W - 17, 1), (240, 60, 60))
    top = roof_bot
    pygame.draw.rect(s, glass, (b.x0, top, b.x1 - b.x0, b.base - top))
    for y in range(top, b.base):
        t = (y - top) / max(1, b.base - top)
        c = mix(shade(glass, 1.35), shade(glass, 0.85), t)
        pygame.draw.line(s, c, (b.x0, y), (b.x1 - 1, y))
    for x in range(b.x0, b.x1, 8):
        pygame.draw.line(s, frame, (x, top), (x, b.base - 1))
    lobby = b.base - 22
    for y in range(top + 2, lobby, 10):
        pygame.draw.line(s, frame, (b.x0, y), (b.x1 - 1, y))
        pygame.draw.line(s, frame, (b.x0, y + 1), (b.x1 - 1, y + 1))
        for x in range(b.x0 + 1, b.x1 - 4, 8):
            if rng.random() < 0.45:
                lit = (250, 230, 160) if not eclipse else (230, 120, 255)
                pygame.draw.rect(s, shade(lit, 0.85), (x + 1, y + 3, 5, 6))
                b.light(x + 4, y + 6, "window" if not eclipse else "neon")
    for k in range(3):
        x = b.x0 + 6 + k * 9
        pygame.draw.line(s, shade(glass, 1.6), (x, top + 4), (x + 18, lobby - 20))
    pygame.draw.rect(s, frame, (b.x0, lobby, b.x1 - b.x0, 3))
    pygame.draw.rect(s, (200, 200, 210) if not eclipse else (70, 60, 96), (b.x0, lobby + 3, b.x1 - b.x0,
                                                                            b.base - lobby - 3))
    for x in range(b.x0 + 4, b.x1 - 6, 12):
        if abs(x + 4 - b.door_cx) > 10:
            _window(s, x, lobby + 6, 8, 10, glass=(150, 200, 230) if not eclipse else (120, 80, 170), frame=frame)
    _glass_door(b, 14, 16, frame=frame, glass=(160, 210, 236) if not eclipse else (150, 100, 200))


def _shopfront(b, theme, style, rng, kind):
    s = b.s
    if kind == "mart":
        wall, band, text = (236, 236, 240), (56, 110, 200), "MART"
    else:
        wall, band, text = (250, 250, 252), (54, 176, 166), "HAVEN"
    roof_bot = 22
    _flat_roof(b, 0, roof_bot, roof=(130, 134, 146), rng=rng)
    _facade(b, roof_bot, wall, rng)
    pygame.draw.rect(s, band, (b.x0, roof_bot, b.x1 - b.x0, 12))
    pygame.draw.line(s, shade(band, 1.3), (b.x0, roof_bot), (b.x1 - 1, roof_bot))
    pygame.draw.line(s, shade(band, 0.7), (b.x0, roof_bot + 11), (b.x1 - 1, roof_bot + 11))
    b.label(text, b.W // 2, roof_bot + 6, fg=(255, 255, 255), bg=shade(band, 0.85), border=shade(band, 0.55))
    b.light(b.W // 2, roof_bot + 6, "sign")
    gy = roof_bot + 16
    if kind == "mart":
        for side in (0, 1):
            x = b.x0 + 3 if side == 0 else b.door_cx + 9
            w = b.door_cx - 9 - x if side == 0 else b.x1 - 3 - x
            _window(s, x, gy, w, b.base - gy - 4, glass=(176, 214, 236))
            for row in range(3):
                pygame.draw.line(s, (120, 130, 150), (x, gy + 5 + row * 7), (x + w - 1, gy + 5 + row * 7))
                for k in range(0, w - 2, 3):
                    c = rng.choice([(240, 90, 80), (250, 200, 80), (110, 190, 110), (90, 140, 220)])
                    pygame.draw.rect(s, c, (x + 1 + k, gy + 2 + row * 7, 2, 3))
            b.light(x + w // 2, gy + 10)
    else:
        for side in (0, 1):
            x = b.x0 + 4 if side == 0 else b.door_cx + 10
            _window(s, x, gy + 2, 18, 12, glass=(170, 220, 236))
            b.light(x + 9, gy + 8)
        ex, ey = b.door_cx, gy - 1
        pygame.draw.circle(s, (255, 255, 255), (ex, ey), 1)
        hx, hy = b.door_cx, b.base - 26
        pygame.draw.circle(s, (236, 76, 96), (hx - 2, hy - 1), 2)
        pygame.draw.circle(s, (236, 76, 96), (hx + 2, hy - 1), 2)
        pygame.draw.polygon(s, (236, 76, 96), [(hx - 4, hy), (hx + 4, hy), (hx, hy + 4)])
    _glass_door(b, 14, 16, frame=shade(band, 0.6))


def _station(b, theme, style, rng):
    s = b.s
    wall = (210, 206, 196)
    roof_bot = 30
    lay = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.ellipse(lay, (120, 160, 196), (b.x0 - 1, 2, b.x1 - b.x0 + 2, 52))
    pygame.draw.rect(lay, (0, 0, 0, 0), (0, roof_bot, b.W, b.H))
    lay = shade_layer(lay)
    for x in range(b.x0 + 6, b.x1 - 4, 7):
        pygame.draw.line(lay, (80, 110, 150), (x, 4), (x, roof_bot - 1))
    pygame.draw.line(lay, (190, 220, 240), (b.x0 + 10, 14), (b.x1 - 10, 14))
    lay.set_colorkey(None)
    s.blit(lay, (0, 0))
    _facade(b, roof_bot, wall, rng)
    for k in range(b.w + 1):
        x = b.x0 + k * (b.x1 - b.x0 - 4) // b.w
        pygame.draw.rect(s, shade(wall, 0.8), (x, roof_bot, 4, b.base - roof_bot))
        pygame.draw.line(s, shade(wall, 1.1), (x, roof_bot), (x, b.base - 1))
    pygame.draw.rect(s, (60, 140, 90), (b.x0, roof_bot, b.x1 - b.x0, 9))
    b.label("STATION", b.W // 2, roof_bot + 4, fg=(255, 255, 255), bg=(50, 120, 80), border=(30, 70, 50))
    b.light(b.W // 2, roof_bot + 4, "sign")
    for i in range(b.w):
        if i == b.w // 2:
            continue
        x = b.x0 + i * ART + 3
        _window(s, x, roof_bot + 14, 10, 12, glass=(150, 200, 230))
        b.light(x + 5, roof_bot + 20)
    pygame.draw.circle(s, (250, 250, 245), (b.door_cx, roof_bot + 17), 4)
    pygame.draw.circle(s, (60, 60, 70), (b.door_cx, roof_bot + 17), 4, 1)
    pygame.draw.line(s, (60, 60, 70), (b.door_cx, roof_bot + 17), (b.door_cx, roof_bot + 14))
    pygame.draw.line(s, (60, 60, 70), (b.door_cx, roof_bot + 17), (b.door_cx + 2, roof_bot + 17))
    _glass_door(b, 14, 14)


def _cafe(b, theme, style, rng):
    s = b.s
    wall = WALLS.get(style, WALLS["brick"])
    roof_bot = 14
    _flat_roof(b, 0, roof_bot, roof=(100, 90, 90), rng=rng, details=False)
    _facade(b, roof_bot, wall, rng, bricks=True)
    aw = (220, 70, 70) if style != "mint" else (60, 150, 120)
    for i, x in enumerate(range(b.x0, b.x1, 5)):
        c = aw if i % 2 == 0 else (250, 248, 240)
        pygame.draw.polygon(s, c, [(x, roof_bot + 6), (x + 5, roof_bot + 6), (x + 5, roof_bot + 12),
                                   (x + 2, roof_bot + 14), (x, roof_bot + 12)])
    pygame.draw.rect(s, (60, 46, 40), (b.x0 + 8, roof_bot, b.x1 - b.x0 - 16, 6))
    b.label("CAFE", b.W // 2, roof_bot + 3, fg=(250, 236, 200), bg=(70, 50, 44), border=(40, 28, 24))
    b.light(b.W // 2, roof_bot + 3, "sign")
    gy = roof_bot + 17
    for x in (b.x0 + 3, b.door_cx + 8):
        _window(s, x, gy, 14, b.base - gy - 3, glass=(236, 200, 140))
        pygame.draw.rect(s, (120, 80, 50), (x, gy + 8, 14, 1))
        for k in range(3):
            pygame.draw.rect(s, (250, 250, 250), (x + 2 + k * 4, gy + 5, 2, 3))
        b.light(x + 7, gy + 6)
    cx = b.door_cx
    pygame.draw.rect(s, (90, 60, 40), (cx - 6, b.base - 16, 12, 16))
    pygame.draw.rect(s, (236, 200, 140), (cx - 4, b.base - 14, 8, 6))
    s.set_at((cx + 3, b.base - 6), (240, 210, 90))
    b.light(cx, b.base - 10, "door")


def _museum(b, theme, style, rng):
    s = b.s
    stone = (226, 220, 206) if style != "dark" else (150, 140, 170)
    roof = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.polygon(roof, shade(stone, 0.95), [(b.x0 - 2, 26), (b.W // 2, 2), (b.x1 + 1, 26)])
    roof = shade_layer(roof)
    pygame.draw.polygon(roof, shade(stone, 0.85), [(b.x0 + 10, 23), (b.W // 2, 8), (b.x1 - 11, 23)])
    pygame.draw.circle(roof, (230, 190, 90), (b.W // 2, 17), 3)
    s.blit(roof, (0, 0))
    pygame.draw.rect(s, shade(stone, 1.04), (b.x0 - 2, 26, b.x1 - b.x0 + 4, 8))
    pygame.draw.line(s, shade(stone, 0.7), (b.x0 - 2, 33), (b.x1 + 1, 33))
    b.label("MUSEUM", b.W // 2, 30, fg=(80, 60, 40), bg=shade(stone, 1.06), border=shade(stone, 0.7))
    top = 34
    _facade(b, top, shade(stone, 0.9), rng)
    pygame.draw.rect(s, shade(stone, 0.7), (b.x0 + 4, top, b.x1 - b.x0 - 8, b.base - top - 6))
    n = 6
    for k in range(n):
        x = b.x0 + 4 + k * (b.x1 - b.x0 - 12) // (n - 1)
        if abs(x + 2 - b.door_cx) < 9:
            continue
        pygame.draw.rect(s, stone, (x, top, 6, b.base - top - 6))
        pygame.draw.line(s, shade(stone, 1.1), (x + 1, top), (x + 1, b.base - 7))
        pygame.draw.line(s, shade(stone, 0.8), (x + 4, top), (x + 4, b.base - 7))
        pygame.draw.rect(s, shade(stone, 1.05), (x - 1, top, 8, 2))
    for i in range(3):
        y = b.base - 6 + i * 2
        pygame.draw.rect(s, shade(stone, 1.0 - i * 0.06), (b.x0 - i, y, b.x1 - b.x0 + 2 * i, 2))
    cx = b.door_cx
    pygame.draw.rect(s, (110, 76, 50), (cx - 7, b.base - 22, 14, 16), border_top_left_radius=6,
                     border_top_right_radius=6)
    pygame.draw.line(s, (80, 54, 36), (cx, b.base - 22), (cx, b.base - 7))
    b.light(cx, b.base - 14, "door")
    for x in (b.x0 + 14, b.x1 - 20):
        pygame.draw.rect(s, (230, 190, 120), (x, top + 6, 6, 18))
        b.light(x + 3, top + 14)


def _hall(b, theme, style, rng):
    s = b.s
    col = TYPE_COLS.get(style, (90, 120, 200))
    wall = (232, 228, 220)
    lay = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.ellipse(lay, col, (b.x0 - 2, 0, b.x1 - b.x0 + 4, 56))
    pygame.draw.rect(lay, (0, 0, 0, 0), (0, 30, b.W, b.H))
    lay = shade_layer(lay)
    for x in range(b.x0 + 8, b.x1 - 6, 10):
        pygame.draw.line(lay, shade(col, 0.82), (x, 6), (x, 29))
    pygame.draw.line(lay, shade(col, 1.3), (b.x0 + 12, 8), (b.x1 - 12, 8))
    s.blit(lay, (0, 0))
    top = 30
    _facade(b, top, wall, rng)
    pygame.draw.rect(s, shade(col, 0.8), (b.x0, top, b.x1 - b.x0, 4))
    for x in (b.x0 + 4, b.x1 - 12):
        pygame.draw.rect(s, col, (x, top + 6, 8, 26))
        pygame.draw.polygon(s, col, [(x, top + 32), (x + 4, top + 28), (x + 8, top + 32)])
        pygame.draw.rect(s, shade(col, 1.25), (x + 1, top + 6, 2, 24))
        pygame.draw.circle(s, (250, 250, 250), (x + 4, top + 14), 2)
    ex, ey = b.door_cx, top + 14
    pygame.draw.circle(s, (60, 56, 70), (ex, ey), 10)
    pygame.draw.circle(s, col, (ex, ey), 8)
    pygame.draw.circle(s, shade(col, 1.35), (ex, ey), 8, 1)
    glyph = shade(col, 0.45)
    if style == "volt":
        pygame.draw.polygon(s, (255, 250, 220), [(ex + 1, ey - 6), (ex - 3, ey + 1), (ex, ey + 1), (ex - 1, ey + 6),
                                                 (ex + 3, ey - 1), (ex, ey - 1)])
    elif style == "grass":
        pygame.draw.polygon(s, (240, 255, 230), [(ex, ey - 6), (ex + 4, ey), (ex, ey + 6), (ex - 4, ey)])
        pygame.draw.line(s, glyph, (ex, ey - 4), (ex, ey + 5))
    elif style == "metal":
        pygame.draw.circle(s, (240, 244, 250), (ex, ey), 5, 2)
        for a in range(0, 360, 60):
            r = math.radians(a)
            s.set_at((int(ex + math.cos(r) * 6), int(ey + math.sin(r) * 6)), (240, 244, 250))
    elif style == "earth":
        pygame.draw.polygon(s, (255, 240, 210), [(ex - 5, ey + 4), (ex - 1, ey - 4), (ex + 1, ey), (ex + 3, ey - 2),
                                                 (ex + 6, ey + 4)])
    elif style == "mystic":
        pygame.draw.polygon(s, (255, 240, 255), [(ex, ey - 6), (ex + 2, ey - 2), (ex + 6, ey), (ex + 2, ey + 2),
                                                 (ex, ey + 6), (ex - 2, ey + 2), (ex - 6, ey), (ex - 2, ey - 2)])
    else:
        pygame.draw.circle(s, (250, 250, 250), (ex, ey), 3)
    b.light(ex, ey, "sign")
    pygame.draw.rect(s, (60, 60, 74), (b.x0 + 16, top + 28, b.x1 - b.x0 - 32, 8))
    b.label("WARDEN HALL", b.W // 2, top + 32, fg=(255, 250, 230), bg=(60, 60, 74), border=(30, 30, 40))
    for x in (b.x0 + 16, b.x1 - 30):
        _window(s, x, top + 40, 14, 12, glass=(170, 210, 236))
        b.light(x + 7, top + 46)
    cx = b.door_cx
    pygame.draw.rect(s, (60, 60, 74), (cx - 9, b.base - 20, 18, 20))
    pygame.draw.rect(s, shade(col, 0.9), (cx - 8, b.base - 19, 16, 19))
    pygame.draw.line(s, shade(col, 0.6), (cx, b.base - 19), (cx, b.base - 1))
    pygame.draw.line(s, shade(col, 1.3), (cx - 7, b.base - 18), (cx - 7, b.base - 2))
    b.light(cx, b.base - 10, "door")


def _factory(b, theme, style, rng):
    s = b.s
    wall = (150, 92, 76)
    top = 34
    for k, x in enumerate((b.x0 + 12, b.x1 - 22)):
        pygame.draw.rect(s, (120, 70, 60), (x, 0, 9, top + 4))
        for y in range(2, top, 4):
            pygame.draw.line(s, (100, 56, 48), (x, y), (x + 8, y))
        pygame.draw.rect(s, (230, 220, 220), (x, 6, 9, 2))
        pygame.draw.rect(s, (90, 50, 44), (x - 1, 0, 11, 2))
        b.chimneys.append(((x + 4) * SC, 0))
    teeth = 4
    tw = (b.x1 - b.x0) // teeth
    for k in range(teeth):
        x = b.x0 + k * tw
        roof = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
        pygame.draw.polygon(roof, (120, 124, 136), [(x, top), (x + tw - 1, top - 16), (x + tw - 1, top)])
        roof = shade_layer(roof)
        s.blit(roof, (0, 0))
        pygame.draw.polygon(s, (150, 200, 230), [(x + tw - 4, top - 12), (x + tw - 1, top - 15), (x + tw - 1, top - 2),
                                                 (x + tw - 4, top - 2)])
    _facade(b, top, wall, rng, bricks=True)
    pygame.draw.rect(s, (70, 72, 84), (b.x0, top, b.x1 - b.x0, 3))
    for i in range(b.w):
        if abs(i - b.w // 2) <= 1:
            continue
        x = b.x0 + i * ART + 3
        _window(s, x, top + 8, 10, 10, glass=(160, 190, 200), frame=(70, 50, 44))
        pygame.draw.line(s, (70, 50, 44), (x + 5, top + 8), (x + 5, top + 17))
        if rng.random() < 0.7:
            b.light(x + 5, top + 13)
    cx = b.door_cx
    dw = 26
    pygame.draw.rect(s, (60, 62, 72), (cx - dw // 2 - 2, b.base - 30, dw + 4, 30))
    for y in range(b.base - 28, b.base, 3):
        pygame.draw.line(s, (150, 154, 166), (cx - dw // 2, y), (cx + dw // 2 - 1, y))
        pygame.draw.line(s, (110, 114, 126), (cx - dw // 2, y + 1), (cx + dw // 2 - 1, y + 1))
    for k in range(-dw // 2, dw // 2, 6):
        pygame.draw.polygon(s, (240, 200, 60), [(cx + k, b.base - 33), (cx + k + 3, b.base - 33),
                                                (cx + k + 6, b.base - 31), (cx + k + 3, b.base - 31)])
    b.label("IRONWORKS", b.W // 2, top + 25 - 2, fg=(250, 220, 150), bg=(60, 50, 50), border=(30, 24, 24))
    b.light(cx, b.base - 15, "door")


def _observatory(b, theme, style, rng):
    s = b.s
    stone = (176, 172, 196) if theme == "neon" else (200, 196, 210)
    dome = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.ellipse(dome, (236, 238, 246), (b.x0 + 6, 2, b.x1 - b.x0 - 12, 56))
    pygame.draw.rect(dome, (0, 0, 0, 0), (0, 32, b.W, b.H))
    dome = shade_layer(dome)
    cx = b.W // 2
    pygame.draw.polygon(dome, (40, 40, 56), [(cx - 3, 3), (cx + 3, 3), (cx + 3, 31), (cx - 3, 31)])
    s.blit(dome, (0, 0))
    pygame.draw.line(s, (150, 150, 170), (cx, 14), (cx + 14, 0), 3)
    pygame.draw.line(s, (200, 200, 220), (cx, 14), (cx + 14, 0), 1)
    top = 32
    _facade(b, top, stone, rng)
    pygame.draw.rect(s, shade(stone, 0.8), (b.x0, top, b.x1 - b.x0, 4))
    for y in range(top + 6, b.base, 6):
        pygame.draw.line(s, shade(stone, 0.88), (b.x0 + 1, y), (b.x1 - 2, y))
    for x in (b.x0 + 6, b.x1 - 16):
        pygame.draw.rect(s, (60, 70, 110), (x, top + 12, 10, 14), border_top_left_radius=5, border_top_right_radius=5)
        pygame.draw.rect(s, (150, 190, 240), (x + 1, top + 13, 8, 12), border_top_left_radius=4,
                         border_top_right_radius=4)
        b.light(x + 5, top + 19)
    for k in range(5):
        s.set_at((b.x0 + 4 + k * 19, 8 + (k * 7) % 14), (255, 250, 210))
    pygame.draw.rect(s, (60, 50, 90), (b.door_cx - 7, b.base - 18, 14, 18), border_top_left_radius=6,
                     border_top_right_radius=6)
    pygame.draw.rect(s, (120, 100, 170), (b.door_cx - 5, b.base - 16, 10, 16), border_top_left_radius=5,
                     border_top_right_radius=5)
    b.light(b.door_cx, b.base - 9, "door")


def _hut(b, theme, style, rng):
    s = b.s
    wood = (140, 100, 66)
    for x in (b.x0 + 4, b.x1 - 7, b.door_cx - 12, b.door_cx + 9):
        pygame.draw.rect(s, (90, 64, 44), (x, b.base - 8, 3, 9))
    floor_y = b.base - 9
    lay = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.rect(lay, wood, (b.x0 + 2, 24, b.x1 - b.x0 - 4, floor_y - 24))
    lay = shade_layer(lay)
    s.blit(lay, (0, 0))
    for y in range(26, floor_y, 4):
        pygame.draw.line(s, shade(wood, 0.82), (b.x0 + 3, y), (b.x1 - 4, y))
    pygame.draw.rect(s, (110, 80, 54), (b.x0, floor_y, b.x1 - b.x0, 3))
    roof = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.polygon(roof, (200, 170, 90), [(0, 28), (b.W // 2, 0), (b.W - 1, 28)])
    roof = shade_layer(roof)
    for _ in range(140):
        x, y = rng.randrange(2, b.W - 2), rng.randrange(2, 27)
        if roof.get_at((x, y)).a:
            pygame.draw.line(roof, shade((200, 170, 90), rng.choice((0.82, 0.9, 1.12))), (x, y), (x, y + 2))
    s.blit(roof, (0, 0))
    _window(s, b.x0 + 6, 32, 9, 8, glass=(240, 210, 140), frame=(90, 64, 44))
    b.light(b.x0 + 10, 36)
    cx = b.door_cx
    pygame.draw.rect(s, (80, 56, 38), (cx - 5, floor_y - 15, 10, 15))
    pygame.draw.rect(s, (120, 84, 54), (cx - 4, floor_y - 14, 8, 14))
    b.light(cx, floor_y - 8, "door")


def _adobe(b, theme, style, rng):
    s = b.s
    wall = WALLS.get(style, WALLS["sand"])
    roof_bot = 20
    lay = pygame.Surface((b.W, b.H), pygame.SRCALPHA)
    pygame.draw.rect(lay, shade(wall, 1.08), (b.x0, 0, b.x1 - b.x0, roof_bot), border_top_left_radius=4,
                     border_top_right_radius=4)
    lay = shade_layer(lay)
    s.blit(lay, (0, 0))
    _facade(b, roof_bot, wall, rng)
    pygame.draw.line(s, shade(wall, 0.75), (b.x0, roof_bot), (b.x1 - 1, roof_bot))
    for x in range(b.x0 + 6, b.x1 - 4, 12):
        pygame.draw.rect(s, (120, 84, 54), (x, roof_bot + 2, 4, 3))
    for i in range(b.w):
        if i == b.w // 2:
            continue
        x = b.x0 + i * ART + 8
        pygame.draw.circle(s, shade(wall, 0.6), (x, roof_bot + 16), 5)
        pygame.draw.circle(s, (80, 140, 190), (x, roof_bot + 16), 4)
        pygame.draw.line(s, (180, 220, 240), (x - 2, roof_bot + 17), (x + 1, roof_bot + 14))
        b.light(x, roof_bot + 16)
    cx = b.door_cx
    pygame.draw.rect(s, shade(wall, 0.6), (cx - 6, b.base - 19, 12, 19), border_top_left_radius=6,
                     border_top_right_radius=6)
    pygame.draw.rect(s, (60, 120, 180), (cx - 5, b.base - 18, 10, 18), border_top_left_radius=5,
                     border_top_right_radius=5)
    b.light(cx, b.base - 9, "door")
    for x in (b.x0 + 2, b.x1 - 8):
        pygame.draw.rect(s, (190, 110, 80), (x, b.base - 8, 6, 8))
        pygame.draw.line(s, (90, 160, 80), (x + 3, b.base - 8), (x + 1, b.base - 13))
        pygame.draw.line(s, (90, 160, 80), (x + 3, b.base - 8), (x + 5, b.base - 12))


MODERN = {
    # kind: (footprint w, h, lift, painter)
    "apartment": (5, 5, 28, _apartment),
    "tower": (6, 6, 64, _tower),
    "mart": (5, 4, 16, lambda b, t, st, r: _shopfront(b, t, st, r, "mart")),
    "haven2": (5, 4, 16, lambda b, t, st, r: _shopfront(b, t, st, r, "haven")),
    "station": (7, 4, 22, _station),
    "cafe": (4, 3, 14, _cafe),
    "museum": (7, 5, 30, _museum),
    "hall": (7, 5, 30, _hall),
    "factory": (8, 5, 30, _factory),
    "observatory": (6, 5, 36, _observatory),
    "hut": (4, 3, 18, _hut),
    "adobe": (5, 4, 14, _adobe),
}
_lights = {}


def building(kind, theme, style, font=None):
    key = ("mb", kind, theme, style)
    if key in _cache:
        return _cache[key]
    w, h, lift, painter = MODERN[kind]
    b = _B(w, h, lift)
    painter(b, theme, style, _rng("mb", kind, style))
    if theme in ("snow", "summit", "neon") and kind not in ("museum", "hall", "station", "observatory"):
        pygame.draw.rect(b.s, (250, 252, 255), (b.x0 + 1, 0, b.x1 - b.x0 - 2, 3))
    img = _up(outlined(b.s, OUTLINE))
    if font:
        for (text, cx, cy, fg, bg, border) in b.labels:
            t = font.render(text, True, fg)
            r = pygame.Rect(0, 0, t.get_width() + 12, t.get_height() + 2)
            r.center = (cx * SC, cy * SC)
            pygame.draw.rect(img, border, r.inflate(4, 4), border_radius=3)
            pygame.draw.rect(img, bg, r, border_radius=2)
            img.blit(t, t.get_rect(center=r.center))
    _lights[(kind, style)] = b.lights
    _cache[key] = (img, b.chimneys)
    return _cache[key]


def offset(kind):
    return (-2 * SC, -MODERN[kind][2] * SC)


def lights(kind, style):
    return _lights.get((kind, style), [])
