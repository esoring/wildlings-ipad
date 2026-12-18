"""Wildlings 2.0 interiors: floors, walls and furniture.

Every building in the world has a room behind its door (see data/interiors.py).
Rooms use the theme "interior"; their floor, wallpaper and rug colours come from
the map spec ("floor", "wall", "rug", "court"). Furniture is ordinary decor and
is drawn in depth order like the props outside, so people can stand behind a
counter or walk past a bookshelf.

Art is drawn at 16 px per tile and scaled x2, like the rest of the world.
"""
import math
import random

import pygame

from .sprites import shade, mix, outlined
from .pixel import shade_layer

ART = 16
SC = 2
OUTLINE = (34, 28, 40)
_cache = {}

FLOORS = {"wood": (196, 150, 100), "tile": (226, 228, 234), "stone": (176, 168, 156), "metal": (146, 152, 162),
          "dark": (62, 52, 86), "sand": (222, 172, 122), "marble": (232, 228, 222), "carpet": (58, 66, 116),
          "arena": (206, 170, 124), "lab": (218, 224, 230), "plank": (150, 110, 74)}
WALLS = {"cream": (236, 222, 190), "blue": (166, 192, 224), "green": (178, 208, 166), "rose": (232, 186, 190),
         "brick": (172, 94, 74), "stone": (150, 146, 150), "metal": (124, 132, 146), "purple": (72, 52, 100),
         "white": (238, 240, 244), "wood": (168, 118, 78), "sand": (224, 186, 136), "teal": (150, 214, 204),
         "night": (44, 48, 86), "mint": (184, 226, 206)}
RUGS = {"red": (176, 62, 62), "blue": (64, 96, 170), "green": (70, 140, 90), "gold": (200, 160, 70),
        "purple": (110, 70, 150), "teal": (50, 150, 150), "brown": (140, 96, 60), "rose": (200, 110, 140)}
TYPE_COURT = {"volt": (250, 210, 60), "metal": (150, 170, 200), "mystic": (200, 110, 230), "grass": (90, 190, 90),
              "water": (70, 150, 240), "fire": (240, 110, 50), "frost": (150, 220, 250), "earth": (210, 160, 90)}
PALETTE = [(220, 70, 70), (70, 120, 220), (80, 180, 100), (240, 200, 70), (160, 90, 210), (60, 190, 190),
           (240, 140, 60), (236, 120, 170)]


def _rng(*parts):
    return random.Random(":".join(str(p) for p in parts))


def _up(surf):
    return pygame.transform.scale(surf, (surf.get_width() * SC, surf.get_height() * SC))


# ---------------------------------------------------------------------------
# floors (32 x 32 tiles at art resolution)
def floor_tex(kind):
    key = ("floor", kind)
    if key in _cache:
        return _cache[key]
    base = FLOORS.get(kind, FLOORS["wood"])
    rng = _rng("floor", kind)
    s = pygame.Surface((32, 32))
    s.fill(base)
    if kind in ("wood", "arena", "plank"):
        for row in range(8):
            y = row * 4
            off = (row * 11) % 16
            col = shade(base, (0.93, 1.0, 1.05, 0.97)[row % 4])
            pygame.draw.rect(s, col, (0, y, 32, 4))
            pygame.draw.line(s, shade(base, 1.1), (0, y), (31, y))
            pygame.draw.line(s, shade(base, 0.72), (0, y + 3), (31, y + 3))
            for x in (off, off + 16):
                pygame.draw.line(s, shade(base, 0.7), (x % 32, y), (x % 32, y + 2))
        for _ in range(40):
            x, y = rng.randrange(32), rng.randrange(32)
            if y % 4 not in (0, 3):
                s.set_at((x, y), shade(base, rng.choice((0.86, 0.9, 1.08))))
    elif kind in ("tile", "lab"):
        for ty in range(4):
            for tx in range(4):
                col = base if (tx + ty) % 2 == 0 else shade(base, 0.94)
                pygame.draw.rect(s, col, (tx * 8, ty * 8, 8, 8))
                s.set_at((tx * 8 + 1, ty * 8 + 1), shade(col, 1.06))
        for i in range(0, 32, 8):
            pygame.draw.line(s, shade(base, 0.82), (i, 0), (i, 31))
            pygame.draw.line(s, shade(base, 0.82), (0, i), (31, i))
    elif kind == "marble":
        for i in range(0, 32, 16):
            pygame.draw.line(s, shade(base, 0.86), (i, 0), (i, 31))
            pygame.draw.line(s, shade(base, 0.86), (0, i), (31, i))
        for _ in range(5):
            x, y = rng.randrange(32), rng.randrange(32)
            for _ in range(rng.randint(4, 9)):
                s.set_at((x % 32, y % 32), shade(base, 0.84))
                x += rng.choice((1, 1, 0))
                y += rng.choice((1, 0, -1))
    elif kind == "stone":
        s.fill(shade(base, 0.7))
        for ty in range(4):
            off = 4 if ty % 2 else 0
            for tx in range(-1, 4):
                col = shade(base, rng.uniform(0.92, 1.06))
                pygame.draw.rect(s, col, (tx * 8 + off + 1, ty * 8 + 1, 7, 7), border_radius=1)
                s.set_at((tx * 8 + off + 2, ty * 8 + 2), shade(col, 1.1))
    elif kind == "sand":
        s.fill(shade(base, 0.8))
        for ty in range(4):
            for tx in range(4):
                col = shade(base, rng.uniform(0.94, 1.05))
                pygame.draw.rect(s, col, (tx * 8 + 1, ty * 8 + 1, 7, 7), border_radius=2)
    elif kind in ("metal", "dark"):
        for py in (0, 16):
            for px in (0, 16):
                pygame.draw.rect(s, shade(base, 0.72), (px, py, 16, 16), 1)
                pygame.draw.line(s, shade(base, 1.14), (px + 1, py + 1), (px + 14, py + 1))
                for (rx, ry) in ((2, 2), (13, 2), (2, 13), (13, 13)):
                    s.set_at((px + rx, py + ry), shade(base, 1.3))
                for k in range(3, 13, 4):
                    pygame.draw.line(s, shade(base, 0.88), (px + k, py + 6), (px + k + 2, py + 4))
                    pygame.draw.line(s, shade(base, 0.88), (px + k, py + 11), (px + k + 2, py + 9))
        if kind == "dark":
            for (x, y) in ((8, 0), (24, 16), (0, 24)):
                pygame.draw.line(s, (170, 80, 220), (x, y), (x + 3, y))
    elif kind == "carpet":
        for _ in range(160):
            s.set_at((rng.randrange(32), rng.randrange(32)), shade(base, rng.choice((0.9, 1.1, 1.16))))
        for (x, y) in ((6, 7), (22, 21)):
            col = (236, 220, 150)
            s.set_at((x, y), col)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                s.set_at((x + dx, y + dy), shade(col, 0.8))
    _cache[key] = s
    return s


def _wall_face(out, X, Y, wall, style, upper, lower):
    """One 16 x 16 tile of a wall face. Patterns use absolute coordinates so they run on."""
    pygame.draw.rect(out, wall, (X, Y, ART, ART))
    dark, light = shade(wall, 0.86), shade(wall, 1.08)
    if style in ("cream", "green", "rose", "mint", "teal"):
        for x in range(X, X + ART):
            if x % 8 == 0:
                pygame.draw.line(out, dark, (x, Y), (x, Y + ART - 1))
            elif x % 8 == 4:
                for y in range(Y + (x // 8) % 2 * 3, Y + ART, 6):
                    out.set_at((x, y), light)
    elif style in ("blue", "white"):
        for y in range(Y + 2, Y + ART, 6):
            for x in range(X + (y // 6) % 2 * 3 + 1, X + ART, 6):
                out.set_at((x, y), dark)
    elif style == "brick":
        for y in range(Y, Y + ART, 4):
            pygame.draw.line(out, shade(wall, 0.7), (X, y + 3), (X + ART - 1, y + 3))
            off = 0 if (y // 4) % 2 == 0 else 4
            for x in range(X, X + ART):
                if (x + off) % 8 == 0:
                    pygame.draw.line(out, shade(wall, 0.7), (x, y), (x, y + 2))
            out.set_at((X + (y * 3) % ART, y + 1), light)
    elif style in ("stone", "sand"):
        for y in range(Y, Y + ART, 8):
            pygame.draw.line(out, shade(wall, 0.78), (X, y + 7), (X + ART - 1, y + 7))
            off = 0 if (y // 8) % 2 == 0 else 6
            for x in range(X, X + ART):
                if (x + off) % 12 == 0:
                    pygame.draw.line(out, shade(wall, 0.78), (x, y), (x, y + 6))
    elif style in ("metal", "purple", "night"):
        for x in range(X, X + ART):
            if x % 16 == 0:
                pygame.draw.line(out, shade(wall, 0.7), (x, Y), (x, Y + ART - 1))
                pygame.draw.line(out, shade(wall, 1.15), (x + 1, Y), (x + 1, Y + ART - 1))
        if Y % 32 == 0:
            out.set_at((X + 3, Y + 3), shade(wall, 1.3))
            out.set_at((X + 12, Y + 3), shade(wall, 1.3))
        if style == "purple" and lower:
            pygame.draw.line(out, (190, 90, 240), (X, Y + 9), (X + ART - 1, Y + 9))
    elif style == "wood":
        for x in range(X, X + ART):
            if x % 5 == 0:
                pygame.draw.line(out, shade(wall, 0.8), (x, Y), (x, Y + ART - 1))
    if upper:
        pygame.draw.rect(out, shade(wall, 0.66), (X, Y, ART, 3))
        pygame.draw.line(out, shade(wall, 1.2), (X, Y + 3), (X + ART - 1, Y + 3))
    if lower:
        base = (126, 88, 60) if style not in ("metal", "purple", "night", "white") else shade(wall, 0.6)
        pygame.draw.rect(out, base, (X, Y + ART - 4, ART, 4))
        pygame.draw.line(out, shade(base, 1.25), (X, Y + ART - 4), (X + ART - 1, Y + ART - 4))


def paint(gm):
    """The static floor-and-walls layer of an interior map, scaled to screen size."""
    spec = gm.spec
    W, H = gm.w * ART, gm.h * ART
    out = pygame.Surface((W, H))
    out.fill((14, 14, 22))
    rows = gm.base_rows

    def solid(x, y):
        if 0 <= x < gm.w and 0 <= y < gm.h:
            return rows[y][x] == "#"
        return True

    fkind = spec.get("floor", "wood")
    ftex = floor_tex(fkind)
    for y in range(gm.h):
        for x in range(gm.w):
            if not solid(x, y):
                out.blit(ftex, (x * ART, y * ART), ((x * ART) % 32, (y * ART) % 32, ART, ART))

    # a court painted on arena floors
    court = spec.get("court")
    if court:
        col = TYPE_COURT.get(court, (240, 240, 240))
        x0, y0, x1, y1 = 2 * ART + 4, 3 * ART + 4, (gm.w - 2) * ART - 4, (gm.h - 2) * ART - 4
        pygame.draw.rect(out, col, (x0, y0, x1 - x0, y1 - y0), 2)
        my = (y0 + y1) // 2
        pygame.draw.line(out, col, (x0, my), (x1 - 1, my), 2)
        pygame.draw.circle(out, col, ((x0 + x1) // 2, my), 18, 2)
        pygame.draw.circle(out, shade(col, 0.8), ((x0 + x1) // 2, my), 5)

    # rugs
    rug = RUGS.get(spec.get("rug", "red"), RUGS["red"])
    for y in range(gm.h):
        for x in range(gm.w):
            if rows[y][x] != ":":
                continue
            X, Y = x * ART, y * ART
            pygame.draw.rect(out, rug, (X, Y, ART, ART))
            n = [0 <= y - 1 and rows[y - 1][x] == ":", x + 1 < gm.w and rows[y][x + 1] == ":",
                 y + 1 < gm.h and rows[y + 1][x] == ":", x - 1 >= 0 and rows[y][x - 1] == ":"]
            band, trim = shade(rug, 0.7), shade(rug, 1.35)
            if not n[0]:
                pygame.draw.rect(out, band, (X, Y + 1, ART, 3))
                pygame.draw.line(out, trim, (X, Y + 2), (X + ART - 1, Y + 2))
                for k in range(X + 1, X + ART, 2):
                    out.set_at((k, Y), shade(rug, 1.2))
            if not n[2]:
                pygame.draw.rect(out, band, (X, Y + ART - 4, ART, 3))
                pygame.draw.line(out, trim, (X, Y + ART - 3), (X + ART - 1, Y + ART - 3))
                for k in range(X + 1, X + ART, 2):
                    out.set_at((k, Y + ART - 1), shade(rug, 1.2))
            if not n[3]:
                pygame.draw.rect(out, band, (X + 1, Y, 3, ART))
                pygame.draw.line(out, trim, (X + 2, Y), (X + 2, Y + ART - 1))
            if not n[1]:
                pygame.draw.rect(out, band, (X + ART - 4, Y, 3, ART))
                pygame.draw.line(out, trim, (X + ART - 3, Y), (X + ART - 3, Y + ART - 1))
            cx, cy = X + 8, Y + 8
            pygame.draw.polygon(out, shade(rug, 1.22), [(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)], 1)
            out.set_at((cx, cy), shade(rug, 1.4))

    # walls: faces where floor is below, dark tops elsewhere
    wstyle = spec.get("wall", "cream")
    wall = WALLS.get(wstyle, WALLS["cream"])
    top_col = (58, 48, 56) if wstyle not in ("purple", "night") else (30, 24, 44)
    for y in range(gm.h):
        for x in range(gm.w):
            if not solid(x, y):
                continue
            X, Y = x * ART, y * ART
            below1 = y + 1 < gm.h and not solid(x, y + 1)
            below2 = y + 2 < gm.h and solid(x, y + 1) and not solid(x, y + 2)
            if (below1 or below2) and 0 < x < gm.w - 1:
                upper = below2 or (below1 and (y == 0 or not solid(x, y - 1)))
                _wall_face(out, X, Y, wall, wstyle, upper=upper, lower=below1)
            else:
                pygame.draw.rect(out, top_col, (X, Y, ART, ART))
                for dx, dy, a, b in ((0, 1, (0, ART - 1), (ART - 1, ART - 1)), (1, 0, (ART - 1, 0), (ART - 1, ART - 1)),
                                     (-1, 0, (0, 0), (0, ART - 1)), (0, -1, (0, 0), (ART - 1, 0))):
                    if not solid(x + dx, y + dy):
                        pygame.draw.line(out, shade(top_col, 1.7), (X + a[0], Y + a[1]), (X + b[0], Y + b[1]))

    # soft shadow where the floor meets a wall
    sh = pygame.Surface((W, H), pygame.SRCALPHA)
    for y in range(gm.h):
        for x in range(gm.w):
            if solid(x, y):
                continue
            X, Y = x * ART, y * ART
            if solid(x, y - 1):
                pygame.draw.rect(sh, (20, 10, 20, 70), (X, Y, ART, 3))
                pygame.draw.rect(sh, (20, 10, 20, 34), (X, Y + 3, ART, 2))
            if solid(x - 1, y):
                pygame.draw.rect(sh, (20, 10, 20, 50), (X, Y, 2, ART))
            if solid(x + 1, y):
                pygame.draw.rect(sh, (20, 10, 20, 34), (X + ART - 2, Y, 2, ART))
    out.blit(sh, (0, 0))

    # the way out: a door mat in the gap of the front wall
    for y in range(gm.h):
        for x in range(gm.w):
            if rows[y][x] == "0":
                X, Y = x * ART, y * ART
                pygame.draw.rect(out, (40, 30, 34), (X, Y + 10, ART, 6))
                pygame.draw.rect(out, (150, 70, 60), (X + 1, Y + 2, ART - 2, 9), border_radius=1)
                pygame.draw.rect(out, (190, 110, 80), (X + 2, Y + 3, ART - 4, 7), 1)
                for k in range(X + 3, X + ART - 3, 2):
                    out.set_at((k, Y + 6), (120, 52, 46))
    return _up(out)


# ---------------------------------------------------------------------------
# furniture
# kind: (footprint w, h, blocked offsets or None for all; [] = walk-through / wall decoration)
PROPS = {
    "counter": (3, 1, None), "counter5": (5, 1, None), "shelf": (2, 1, None), "bookshelf": (2, 1, None),
    "bed": (1, 2, None), "itable": (2, 1, None), "stool": (1, 1, None), "tv": (1, 1, None), "plant": (1, 1, None),
    "sofa": (2, 1, None), "fridge": (1, 1, None), "stove": (1, 1, None), "pc": (1, 1, None), "healer": (2, 1, None),
    "display": (1, 1, None), "fossil": (2, 1, None), "machine": (2, 1, None), "conveyor": (3, 1, None),
    "engine": (3, 2, None), "telescope": (2, 2, None), "desk": (2, 1, None), "coffee": (1, 1, None),
    "cafetable": (1, 1, None), "bench_in": (2, 1, None), "ticket": (1, 1, None), "rope": (1, 1, None),
    "aquarium": (2, 1, None), "lamp_in": (1, 1, None), "dresser": (2, 1, None), "orbtable": (2, 1, None),
    "server": (1, 1, None), "workbench": (2, 1, None), "piano": (2, 1, None), "cauldron": (1, 1, None),
    # wall decorations (placed on the back wall, two tiles tall, never block)
    "painting": (2, 2, []), "iwindow": (2, 2, []), "poster": (1, 2, []), "clock": (1, 2, []),
    "elevator": (2, 2, []), "mailboxes": (2, 2, []), "hearth": (2, 2, []), "banner_in": (1, 2, []),
    "bulletin": (2, 2, []), "stairs": (2, 2, []), "shelfwall": (2, 2, []), "screen": (3, 2, []),
}
ANIMATED = {"tv": 2, "healer": 2, "machine": 2, "conveyor": 2, "engine": 4, "hearth": 4, "aquarium": 2, "server": 2,
            "pc": 2, "screen": 2, "cauldron": 2}
PHASE_VAR = {"day": 0, "dawn": 1, "dusk": 2, "night": 3}


def _box(s, rect, col, top=None, top_h=3):
    x, y, w, h = rect
    pygame.draw.rect(s, col, rect)
    pygame.draw.line(s, shade(col, 1.18), (x, y), (x + w - 1, y))
    pygame.draw.line(s, shade(col, 0.72), (x, y + h - 1), (x + w - 1, y + h - 1))
    pygame.draw.line(s, shade(col, 0.84), (x + w - 1, y), (x + w - 1, y + h - 1))
    if top is not None:
        pygame.draw.rect(s, top, (x, y, w, top_h))
        pygame.draw.line(s, shade(top, 1.12), (x, y), (x + w - 1, y))
        pygame.draw.line(s, shade(top, 0.8), (x, y + top_h - 1), (x + w - 1, y + top_h - 1))


def _frame(s, rect, col=(120, 84, 56)):
    pygame.draw.rect(s, col, rect)
    x, y, w, h = rect
    pygame.draw.line(s, shade(col, 1.3), (x, y), (x + w - 1, y))
    pygame.draw.line(s, shade(col, 1.3), (x, y), (x, y + h - 1))
    pygame.draw.line(s, shade(col, 0.7), (x, y + h - 1), (x + w - 1, y + h - 1))
    pygame.draw.line(s, shade(col, 0.7), (x + w - 1, y), (x + w - 1, y + h - 1))


def _books(s, x0, y, w, rng, h=6):
    x = x0
    while x < x0 + w - 1:
        bw = rng.choice((1, 2, 2))
        col = rng.choice(PALETTE + [(90, 60, 40), (230, 220, 200)])
        bh = h - rng.choice((0, 0, 1, 2))
        if x + bw > x0 + w:
            break
        pygame.draw.rect(s, col, (x, y + h - bh, bw, bh))
        s.set_at((x, y + h - bh), shade(col, 1.3))
        x += bw
        if rng.random() < 0.12:
            x += 1


def prop_art(kind, theme, frame, var):
    rng = _rng("furn", kind, var)
    if kind in ("counter", "counter5"):
        w = 48 if kind == "counter" else 80
        s = pygame.Surface((w, 26), pygame.SRCALPHA)
        face, top = [((168, 116, 76), (210, 164, 112)), ((236, 240, 244), (250, 252, 255)),
                     ((120, 128, 142), (176, 184, 196)), ((60, 44, 84), (104, 80, 140)),
                     ((214, 168, 120), (238, 206, 160))][var % 5]
        lay = pygame.Surface((w, 26), pygame.SRCALPHA)
        pygame.draw.rect(lay, face, (1, 11, w - 2, 14))
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        _box(s, (0, 7, w, 6), top)
        for x in range(8, w - 4, 16):
            pygame.draw.rect(s, shade(face, 0.86), (x - 6, 15, 12, 7), 1)
        if var == 1:
            pygame.draw.rect(s, (60, 180, 170), (1, 16, w - 2, 2))
            for x in range(10, w - 6, 14):
                pygame.draw.circle(s, (240, 80, 90), (x, 21), 2)
        elif var == 0:
            _box(s, (3, 2, 9, 6), (90, 96, 110))
            pygame.draw.rect(s, (120, 220, 160), (5, 3, 5, 2))
        elif var == 3:
            pygame.draw.line(s, (200, 100, 250), (1, 17), (w - 2, 17))
        return s
    if kind == "shelf":
        s = pygame.Surface((32, 30), pygame.SRCALPHA)
        _box(s, (1, 2, 30, 27), (226, 228, 236))
        for y in (4, 12, 20):
            pygame.draw.rect(s, (200, 204, 214), (3, y, 26, 7))
            pygame.draw.line(s, (150, 154, 166), (3, y + 7), (28, y + 7))
            x = 4
            while x < 27:
                kind2 = rng.random()
                col = rng.choice(PALETTE)
                if kind2 < 0.5:
                    pygame.draw.rect(s, col, (x, y + 2, 3, 5))
                    s.set_at((x, y + 2), shade(col, 1.4))
                    x += 4
                else:
                    pygame.draw.circle(s, col, (x + 1, y + 5), 2)
                    s.set_at((x, y + 4), (255, 255, 255))
                    x += 4
        return s
    if kind == "bookshelf":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        wood = (132, 88, 56) if var != 1 else (96, 70, 60)
        _box(s, (1, 1, 30, 30), wood)
        for y in (3, 11, 19):
            pygame.draw.rect(s, shade(wood, 0.55), (3, y, 26, 7))
            _books(s, 3, y + 1, 26, rng)
        pygame.draw.rect(s, shade(wood, 0.8), (3, 27, 26, 2))
        return s
    if kind == "bed":
        s = pygame.Surface((16, 34), pygame.SRCALPHA)
        blanket = PALETTE[var % len(PALETTE)]
        _box(s, (1, 1, 14, 6), (150, 100, 64))
        lay = pygame.Surface((16, 34), pygame.SRCALPHA)
        pygame.draw.rect(lay, (240, 240, 246), (2, 6, 12, 26), border_radius=2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (252, 252, 255), (3, 7, 10, 5), border_radius=2)
        pygame.draw.rect(s, blanket, (2, 14, 12, 18), border_radius=1)
        pygame.draw.line(s, shade(blanket, 1.3), (2, 14), (13, 14))
        pygame.draw.line(s, shade(blanket, 0.75), (2, 31), (13, 31))
        for y in (19, 24):
            pygame.draw.line(s, shade(blanket, 0.86), (3, y), (12, y))
        pygame.draw.rect(s, (130, 86, 56), (1, 31, 14, 2))
        return s
    if kind == "itable":
        s = pygame.Surface((32, 22), pygame.SRCALPHA)
        for x in (4, 26):
            pygame.draw.rect(s, (110, 74, 48), (x, 12, 2, 9))
        cloth = [(244, 244, 250), (230, 120, 110), (140, 190, 230), (240, 220, 140)][var % 4]
        lay = pygame.Surface((32, 22), pygame.SRCALPHA)
        pygame.draw.rect(lay, cloth, (1, 4, 30, 11), border_radius=2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        for x in range(3, 29, 4):
            pygame.draw.line(s, shade(cloth, 0.88), (x, 12), (x, 14))
        pygame.draw.ellipse(s, (250, 250, 252), (6, 6, 7, 4))
        pygame.draw.ellipse(s, (250, 250, 252), (19, 6, 7, 4))
        pygame.draw.rect(s, (120, 170, 220), (14, 2, 3, 6))
        pygame.draw.circle(s, (240, 90, 110), (15, 2), 2)
        return s
    if kind == "stool":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.rect(s, (110, 74, 48), (4, 8, 2, 7))
        pygame.draw.rect(s, (110, 74, 48), (10, 8, 2, 7))
        pygame.draw.ellipse(s, (168, 116, 76), (3, 5, 10, 5))
        pygame.draw.ellipse(s, (200, 150, 100), (4, 5, 8, 3))
        return s
    if kind == "tv":
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        _box(s, (1, 15, 14, 8), (120, 82, 54))
        pygame.draw.line(s, (90, 60, 40), (8, 16), (8, 21))
        _box(s, (1, 3, 14, 11), (40, 42, 52))
        scr = [(90, 170, 230), (120, 210, 150)][frame % 2] if var != 9 else (30, 30, 40)
        pygame.draw.rect(s, scr, (3, 5, 10, 7))
        pygame.draw.line(s, shade(scr, 1.3), (3, 5), (12, 5))
        pygame.draw.circle(s, shade(scr, 0.6), (8 + frame % 2, 9), 2)
        pygame.draw.line(s, (60, 60, 70), (5, 3), (3, 0))
        pygame.draw.line(s, (60, 60, 70), (10, 3), (12, 0))
        return s
    if kind == "plant":
        s = pygame.Surface((16, 28), pygame.SRCALPHA)
        _box(s, (4, 20, 8, 7), (196, 110, 70))
        pygame.draw.rect(s, (220, 140, 96), (3, 19, 10, 2))
        leaf = (70, 150, 80) if var % 2 == 0 else (90, 170, 90)
        lay = pygame.Surface((16, 28), pygame.SRCALPHA)
        for (cx, cy, r) in ((8, 8, 5), (4, 12, 4), (12, 12, 4), (8, 15, 4), (6, 5, 3), (11, 6, 3)):
            pygame.draw.circle(lay, leaf, (cx, cy), r)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        for (x, y) in ((6, 7), (10, 10), (5, 13), (9, 4)):
            pygame.draw.line(s, shade(leaf, 1.3), (x, y), (x + 1, y - 1))
        return s
    if kind == "sofa":
        s = pygame.Surface((32, 22), pygame.SRCALPHA)
        col = [(170, 70, 70), (70, 110, 170), (90, 150, 110), (150, 110, 170), (200, 160, 90)][var % 5]
        lay = pygame.Surface((32, 22), pygame.SRCALPHA)
        pygame.draw.rect(lay, col, (2, 2, 28, 12), border_radius=3)
        pygame.draw.rect(lay, col, (0, 8, 32, 12), border_radius=3)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, shade(col, 1.12), (5, 11, 11, 5), border_radius=2)
        pygame.draw.rect(s, shade(col, 1.12), (16, 11, 11, 5), border_radius=2)
        pygame.draw.line(s, shade(col, 0.7), (16, 11), (16, 15))
        pygame.draw.rect(s, (90, 60, 40), (3, 20, 2, 2))
        pygame.draw.rect(s, (90, 60, 40), (27, 20, 2, 2))
        return s
    if kind == "fridge":
        s = pygame.Surface((16, 30), pygame.SRCALPHA)
        lay = pygame.Surface((16, 30), pygame.SRCALPHA)
        pygame.draw.rect(lay, (236, 240, 246), (1, 1, 14, 28), border_radius=2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.line(s, (170, 176, 190), (2, 11), (13, 11))
        pygame.draw.rect(s, (150, 156, 170), (11, 4, 2, 5))
        pygame.draw.rect(s, (150, 156, 170), (11, 14, 2, 7))
        pygame.draw.rect(s, PALETTE[var % 8], (4, 16, 3, 3))
        return s
    if kind == "stove":
        s = pygame.Surface((16, 22), pygame.SRCALPHA)
        _box(s, (1, 6, 14, 15), (226, 228, 236))
        pygame.draw.rect(s, (60, 60, 70), (1, 4, 14, 4))
        for x in (4, 11):
            pygame.draw.circle(s, (120, 120, 130), (x, 6), 2, 1)
        pygame.draw.rect(s, (70, 74, 86), (3, 11, 10, 7))
        pygame.draw.rect(s, (230, 140, 60), (4, 15, 8, 2))
        pygame.draw.rect(s, (190, 120, 80), (8, 1, 6, 4), border_radius=1)
        return s
    if kind == "pc":
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        _box(s, (0, 14, 16, 9), (200, 204, 214) if var != 1 else (90, 70, 120))
        pygame.draw.rect(s, (150, 156, 168), (2, 16, 4, 6))
        _box(s, (2, 3, 12, 10), (70, 74, 86))
        scr = [(70, 200, 190), (90, 220, 210)][frame % 2]
        pygame.draw.rect(s, scr, (3, 4, 10, 7))
        for y in (5, 7, 9):
            pygame.draw.line(s, shade(scr, 0.6), (4, y), (4 + (y * 3 + frame) % 6 + 2, y))
        pygame.draw.rect(s, (70, 74, 86), (7, 12, 2, 3))
        return s
    if kind == "healer":
        s = pygame.Surface((32, 28), pygame.SRCALPHA)
        lay = pygame.Surface((32, 28), pygame.SRCALPHA)
        pygame.draw.rect(lay, (236, 240, 246), (1, 8, 30, 19), border_radius=3)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (60, 180, 170), (1, 20, 30, 3))
        _box(s, (3, 4, 26, 6), (200, 206, 216))
        for i in range(6):
            x = 6 + i * 4
            col = (255, 120, 130) if (i + frame) % 2 == 0 else (250, 200, 210)
            pygame.draw.circle(s, col, (x, 6), 2)
            s.set_at((x - 1, 5), (255, 255, 255))
        pygame.draw.rect(s, (40, 60, 70), (11, 11, 10, 7))
        heart = (255, 110, 130) if frame % 2 == 0 else (255, 160, 170)
        pygame.draw.circle(s, heart, (15, 14), 2)
        pygame.draw.circle(s, heart, (18, 14), 2)
        pygame.draw.polygon(s, heart, [(13, 14), (20, 14), (16, 17)])
        return s
    if kind == "display":
        s = pygame.Surface((16, 28), pygame.SRCALPHA)
        _box(s, (2, 17, 12, 10), (150, 110, 80) if var != 1 else (80, 60, 100))
        pygame.draw.rect(s, (226, 236, 246), (2, 4, 12, 13))
        inner = pygame.Surface((10, 11), pygame.SRCALPHA)
        if var == 0:      # fossil skull
            pygame.draw.ellipse(inner, (226, 214, 190), (1, 3, 8, 6))
            pygame.draw.circle(inner, (90, 80, 70), (4, 6), 1)
            pygame.draw.line(inner, (226, 214, 190), (6, 8), (9, 9))
        elif var == 1:    # a sliver of dark stone
            pygame.draw.polygon(inner, (80, 40, 110), [(5, 1), (8, 6), (5, 10), (2, 6)])
            pygame.draw.line(inner, (200, 120, 255), (5, 2), (5, 8))
        elif var == 2:    # antique orb
            pygame.draw.circle(inner, (180, 220, 230), (5, 6), 4)
            pygame.draw.rect(inner, (220, 180, 70), (1, 5, 9, 2))
        elif var == 3:    # crystal
            pygame.draw.polygon(inner, (120, 220, 240), [(5, 0), (8, 5), (5, 10), (2, 5)])
            pygame.draw.line(inner, (220, 250, 255), (4, 2), (4, 6))
        elif var == 4:    # feather
            pygame.draw.line(inner, (250, 230, 160), (2, 10), (8, 1))
            for k in range(2, 8):
                pygame.draw.line(inner, (250, 200, 90), (2 + k * 0.75, 10 - k), (5 + k * 0.6, 10 - k + 1))
        else:             # an old map
            pygame.draw.rect(inner, (230, 210, 160), (1, 2, 8, 7))
            pygame.draw.line(inner, (160, 110, 70), (2, 4), (7, 7))
            inner.set_at((6, 4), (200, 60, 60))
        s.blit(inner, (3, 6))
        pygame.draw.line(s, (255, 255, 255), (4, 5), (4, 9))
        pygame.draw.rect(s, (110, 120, 140), (2, 4, 12, 13), 1)
        return s
    if kind == "fossil":
        s = pygame.Surface((32, 30), pygame.SRCALPHA)
        _box(s, (1, 22, 30, 7), (150, 146, 150))
        bone = (230, 220, 196)
        pts = [(4, 18), (9, 15), (14, 14), (19, 14), (23, 10), (25, 5), (28, 4)]
        for a, b in zip(pts, pts[1:]):
            pygame.draw.line(s, bone, a, b, 2)
        for x in (10, 13, 16, 19):
            pygame.draw.line(s, bone, (x, 14), (x - 1, 19))
        for x in (9, 19):
            pygame.draw.line(s, bone, (x, 15), (x, 22))
        pygame.draw.ellipse(s, bone, (26, 2, 5, 4))
        pygame.draw.line(s, bone, (4, 18), (1, 20))
        return s
    if kind == "machine":
        s = pygame.Surface((32, 30), pygame.SRCALPHA)
        body = (110, 118, 130) if var != 1 else (70, 56, 96)
        lay = pygame.Surface((32, 30), pygame.SRCALPHA)
        pygame.draw.rect(lay, body, (1, 4, 30, 25), border_radius=2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.circle(s, (230, 230, 220), (9, 12), 4)
        pygame.draw.circle(s, (60, 60, 70), (9, 12), 4, 1)
        a = frame * 1.3 + var
        pygame.draw.line(s, (200, 50, 50), (9, 12), (9 + 3 * math.cos(a), 12 + 3 * math.sin(a)))
        for i in range(3):
            on = (i + frame) % 2 == 0
            pygame.draw.rect(s, (90, 230, 120) if on else (40, 90, 60), (18 + i * 4, 9, 3, 2))
        pygame.draw.rect(s, (40, 44, 54), (17, 14, 12, 8))
        pygame.draw.rect(s, (250, 200, 60), (1, 25, 30, 2))
        for x in range(2, 30, 4):
            pygame.draw.line(s, (40, 40, 40), (x, 25), (x + 1, 26))
        return s
    if kind == "conveyor":
        s = pygame.Surface((48, 18), pygame.SRCALPHA)
        _box(s, (0, 9, 48, 7), (80, 84, 96))
        pygame.draw.rect(s, (50, 52, 60), (0, 8, 48, 3))
        for x in range(2 + frame * 2, 48, 4):
            pygame.draw.line(s, (100, 104, 116), (x, 8), (x, 10))
        for x in (6, 22, 38):
            xx = x + frame * 3
            _box(s, (xx - 4, 2, 9, 7), (190, 150, 100))
            pygame.draw.line(s, (150, 110, 70), (xx, 2), (xx, 8))
        for x in (3, 45):
            pygame.draw.rect(s, (60, 60, 70), (x - 1, 15, 3, 3))
        return s
    if kind == "engine":
        s = pygame.Surface((48, 46), pygame.SRCALPHA)
        lay = pygame.Surface((48, 46), pygame.SRCALPHA)
        pygame.draw.rect(lay, (54, 46, 72), (2, 14, 44, 31), border_radius=3)
        pygame.draw.rect(lay, (70, 60, 92), (10, 4, 28, 14), border_radius=3)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pulse = (0, 30, 60, 30)[frame % 4]
        core = (150 + pulse // 2, 60, 210 + pulse // 3)
        pygame.draw.circle(s, shade(core, 0.6), (24, 28), 10)
        pygame.draw.circle(s, core, (24, 28), 7)
        pygame.draw.circle(s, (240, 200, 255), (22, 26), 2)
        for x in (6, 42):
            pygame.draw.rect(s, (90, 80, 110), (x - 2, 6, 4, 38))
            pygame.draw.rect(s, (200, 90, 240), (x - 1, 10 + (frame * 5) % 26, 2, 3))
        pygame.draw.polygon(s, (220, 190, 90), [(24, 6), (27, 10), (24, 14), (21, 10)])
        return s
    if kind == "telescope":
        s = pygame.Surface((32, 44), pygame.SRCALPHA)
        for a, b in (((16, 26), (8, 42)), ((16, 26), (24, 42)), ((16, 26), (16, 42))):
            pygame.draw.line(s, (90, 84, 100), a, b, 2)
        lay = pygame.Surface((32, 44), pygame.SRCALPHA)
        pygame.draw.polygon(lay, (200, 196, 214), [(4, 30), (26, 4), (31, 9), (10, 34)])
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.line(s, (220, 180, 80), (12, 21), (17, 26), 2)
        pygame.draw.ellipse(s, (60, 70, 120), (25, 3, 6, 6))
        return s
    if kind == "desk":
        s = pygame.Surface((32, 24), pygame.SRCALPHA)
        wood = (150, 104, 70) if var != 1 else (60, 52, 80)
        _box(s, (1, 9, 30, 14), shade(wood, 0.9), top=wood, top_h=4)
        pygame.draw.rect(s, shade(wood, 0.7), (20, 13, 9, 8), 1)
        _box(s, (5, 1, 10, 8), (50, 54, 66))
        pygame.draw.rect(s, (110, 190, 230) if var != 1 else (200, 110, 240), (6, 2, 8, 5))
        pygame.draw.rect(s, (246, 246, 240), (19, 6, 7, 4))
        pygame.draw.line(s, (170, 170, 180), (20, 7), (24, 7))
        return s
    if kind == "coffee":
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        _box(s, (1, 14, 14, 9), (150, 104, 70))
        _box(s, (3, 3, 10, 12), (190, 194, 204))
        pygame.draw.rect(s, (50, 52, 60), (5, 8, 6, 4))
        pygame.draw.rect(s, (250, 250, 250), (6, 11, 3, 3))
        pygame.draw.circle(s, (220, 70, 60), (10, 5), 1)
        return s
    if kind == "cafetable":
        s = pygame.Surface((16, 18), pygame.SRCALPHA)
        pygame.draw.rect(s, (70, 70, 80), (7, 8, 2, 8))
        pygame.draw.ellipse(s, (60, 60, 70), (4, 14, 8, 3))
        pygame.draw.ellipse(s, (240, 236, 226), (1, 4, 14, 7))
        pygame.draw.ellipse(s, (200, 196, 186), (1, 6, 14, 5), 1)
        pygame.draw.rect(s, (250, 250, 250), (4, 4, 3, 3))
        pygame.draw.rect(s, (120, 70, 40), (5, 4, 1, 1))
        pygame.draw.rect(s, PALETTE[var % 8], (9, 3, 3, 4))
        return s
    if kind == "bench_in":
        s = pygame.Surface((32, 18), pygame.SRCALPHA)
        for x in (3, 27):
            pygame.draw.rect(s, (90, 94, 106), (x, 9, 2, 8))
        _box(s, (1, 2, 30, 4), (180, 130, 84))
        _box(s, (1, 7, 30, 4), (196, 146, 96))
        return s
    if kind == "ticket":
        s = pygame.Surface((16, 28), pygame.SRCALPHA)
        lay = pygame.Surface((16, 28), pygame.SRCALPHA)
        pygame.draw.rect(lay, (70, 130, 200), (2, 2, 12, 25), border_radius=2)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (200, 240, 255), (4, 5, 8, 6))
        pygame.draw.rect(s, (30, 40, 60), (5, 15, 6, 2))
        for i in range(3):
            pygame.draw.rect(s, (240, 240, 250), (4 + i * 3, 19, 2, 2))
        return s
    if kind == "rope":
        s = pygame.Surface((16, 18), pygame.SRCALPHA)
        pygame.draw.rect(s, (210, 170, 70), (2, 4, 2, 12))
        pygame.draw.ellipse(s, (240, 210, 110), (1, 2, 4, 3))
        pygame.draw.ellipse(s, (180, 140, 60), (0, 15, 6, 2))
        pygame.draw.lines(s, (190, 40, 50), False, [(4, 6), (8, 9), (12, 9), (15, 6)], 2)
        return s
    if kind == "aquarium":
        s = pygame.Surface((32, 26), pygame.SRCALPHA)
        _box(s, (1, 16, 30, 9), (110, 76, 52))
        pygame.draw.rect(s, (90, 170, 220), (2, 3, 28, 13))
        pygame.draw.rect(s, (130, 200, 240), (2, 3, 28, 3))
        pygame.draw.rect(s, (220, 200, 150), (2, 14, 28, 2))
        for (x, y, c) in ((8, 9, (250, 140, 60)), (20, 7, (250, 220, 80)), (14, 12, (240, 90, 120))):
            xx = x + (frame * 2 if c[1] > 100 else -frame * 2)
            pygame.draw.ellipse(s, c, (xx, y, 4, 3))
            s.set_at((xx - 1, y + 1), c)
        pygame.draw.line(s, (60, 150, 80), (25, 15), (24, 9))
        pygame.draw.line(s, (60, 150, 80), (27, 15), (28, 10))
        pygame.draw.rect(s, (60, 70, 90), (1, 2, 30, 15), 1)
        return s
    if kind == "lamp_in":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        pygame.draw.rect(s, (80, 70, 60), (7, 10, 2, 20))
        pygame.draw.ellipse(s, (80, 70, 60), (4, 28, 8, 3))
        pygame.draw.polygon(s, (250, 226, 160), [(4, 11), (12, 11), (10, 3), (6, 3)])
        pygame.draw.line(s, (255, 246, 210), (6, 4), (5, 10))
        return s
    if kind == "dresser":
        s = pygame.Surface((32, 24), pygame.SRCALPHA)
        wood = (156, 108, 70)
        _box(s, (1, 6, 30, 17), wood, top=shade(wood, 1.15))
        for y in (10, 16):
            for x in (3, 17):
                pygame.draw.rect(s, shade(wood, 0.86), (x, y, 12, 5), 1)
                s.set_at((x + 6, y + 2), (230, 200, 120))
        pygame.draw.rect(s, PALETTE[var % 8], (22, 1, 4, 5))
        pygame.draw.circle(s, (250, 250, 250), (8, 4), 2)
        return s
    if kind == "orbtable":
        s = pygame.Surface((32, 22), pygame.SRCALPHA)
        _box(s, (1, 8, 30, 13), (200, 206, 216), top=(236, 240, 246), top_h=4)
        if var == 0:
            for x, col in ((8, (240, 90, 60)), (16, (60, 150, 240)), (24, (80, 190, 90))):
                pygame.draw.circle(s, (220, 236, 240), (x, 6), 3)
                pygame.draw.circle(s, col, (x, 6), 2)
                pygame.draw.rect(s, (220, 180, 70), (x - 3, 6, 7, 1))
        else:
            for x in (8, 16, 24):
                pygame.draw.ellipse(s, (170, 176, 188), (x - 3, 7, 7, 3))
        return s
    if kind == "server":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        _box(s, (1, 2, 14, 29), (44, 46, 58) if var != 1 else (46, 32, 66))
        for y in range(5, 28, 4):
            pygame.draw.line(s, (70, 74, 90), (3, y + 2), (12, y + 2))
            on = (y + frame * 4) % 8 < 4
            s.set_at((4, y), (90, 240, 140) if on else (40, 80, 60))
            s.set_at((6, y), (240, 200, 80) if not on else (90, 70, 40))
            if var == 1:
                s.set_at((11, y), (220, 110, 255) if on else (80, 40, 100))
        return s
    if kind == "workbench":
        s = pygame.Surface((32, 22), pygame.SRCALPHA)
        _box(s, (1, 8, 30, 13), (120, 96, 70), top=(160, 126, 90), top_h=3)
        pygame.draw.rect(s, (150, 150, 160), (4, 4, 8, 4))
        pygame.draw.line(s, (200, 60, 50), (16, 7), (22, 2), 2)
        pygame.draw.circle(s, (170, 170, 180), (26, 5), 3, 1)
        return s
    if kind == "piano":
        s = pygame.Surface((32, 26), pygame.SRCALPHA)
        _box(s, (1, 2, 30, 23), (40, 34, 40))
        pygame.draw.rect(s, (246, 246, 240), (3, 13, 26, 5))
        for x in range(4, 28, 3):
            pygame.draw.rect(s, (30, 26, 30), (x, 13, 2, 3))
        pygame.draw.rect(s, (230, 200, 120), (12, 5, 8, 5))
        return s
    if kind == "cauldron":
        s = pygame.Surface((16, 20), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (50, 48, 56), (1, 6, 14, 13))
        pygame.draw.ellipse(s, (70, 68, 78), (1, 5, 14, 5))
        brew = (110, 200, 90) if frame % 2 == 0 else (140, 220, 110)
        pygame.draw.ellipse(s, brew, (3, 6, 10, 3))
        s.set_at((6 + frame, 4), (190, 240, 170))
        pygame.draw.circle(s, (240, 120, 40), (8, 19), 2)
        return s
    # ---------------- wall decorations ----------------
    if kind == "iwindow":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        sky = [((120, 190, 250), (200, 236, 255)), ((250, 170, 160), (255, 220, 170)),
               ((240, 130, 80), (120, 70, 140)), ((20, 24, 60), (50, 50, 100))][var % 4]
        _frame(s, (4, 4, 24, 20), (236, 236, 240))
        for y in range(6, 22):
            t = (y - 6) / 16
            pygame.draw.line(s, mix(sky[0], sky[1], t), (6, y), (25, y))
        if var % 4 == 3:
            for (x, y) in ((9, 9), (20, 8), (14, 13), (23, 15)):
                s.set_at((x, y), (255, 255, 230))
            pygame.draw.circle(s, (250, 246, 220), (21, 11), 2)
        else:
            pygame.draw.circle(s, (255, 255, 255), (10, 10), 2)
            pygame.draw.circle(s, (255, 255, 255), (12, 10), 2)
            pygame.draw.rect(s, (90, 160, 90) if var % 4 == 0 else (110, 120, 110), (6, 18, 20, 4))
        pygame.draw.line(s, (236, 236, 240), (16, 6), (16, 21))
        pygame.draw.line(s, (236, 236, 240), (6, 13), (25, 13))
        for x0 in (2, 25):
            pygame.draw.rect(s, (200, 80, 80) if var != 9 else (90, 90, 160), (x0, 3, 5, 22), border_radius=1)
            pygame.draw.line(s, (230, 120, 110), (x0 + 1, 4), (x0 + 1, 23))
        return s
    if kind == "painting":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        _frame(s, (3, 5, 26, 18), (190, 150, 60))
        pic = pygame.Surface((22, 14))
        if var % 4 == 0:
            for y in range(14):
                pygame.draw.line(pic, mix((250, 170, 110), (250, 220, 170), y / 14), (0, y), (21, y))
            pygame.draw.polygon(pic, (110, 100, 140), [(0, 14), (7, 4), (13, 14)])
            pygame.draw.polygon(pic, (140, 120, 160), [(8, 14), (15, 6), (22, 14)])
            pygame.draw.circle(pic, (255, 240, 200), (17, 4), 2)
        elif var % 4 == 1:
            pic.fill((120, 190, 250))
            pygame.draw.rect(pic, (50, 120, 200), (0, 8, 22, 6))
            pygame.draw.polygon(pic, (240, 240, 240), [(8, 8), (11, 2), (11, 8)])
            pygame.draw.line(pic, (120, 80, 50), (7, 9), (13, 9))
        elif var % 4 == 2:
            pic.fill((60, 70, 140))
            pygame.draw.polygon(pic, (250, 240, 200), [(11, 3), (2, 9), (9, 8), (11, 12), (13, 8), (20, 9)])
            for (x, y) in ((3, 2), (18, 3), (15, 12)):
                pic.set_at((x, y), (255, 255, 255))
        else:
            pic.fill((90, 130, 100))
            pygame.draw.circle(pic, (240, 200, 170), (11, 6), 3)
            pygame.draw.rect(pic, (70, 60, 120), (7, 9, 9, 5))
            pygame.draw.rect(pic, (60, 40, 30), (8, 2, 7, 2))
        s.blit(pic, (5, 7))
        return s
    if kind == "poster":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        col = PALETTE[var % 8]
        pygame.draw.rect(s, (250, 248, 240), (2, 5, 12, 16))
        pygame.draw.rect(s, col, (3, 6, 10, 8))
        pygame.draw.circle(s, shade(col, 1.5), (8, 10), 3)
        s.set_at((7, 9), OUTLINE)
        s.set_at((9, 9), OUTLINE)
        for y in (16, 18):
            pygame.draw.line(s, (150, 150, 160), (4, y), (11, y))
        s.set_at((8, 4), (200, 60, 60))
        return s
    if kind == "clock":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        pygame.draw.circle(s, (120, 84, 56), (8, 10), 6)
        pygame.draw.circle(s, (250, 248, 236), (8, 10), 5)
        pygame.draw.line(s, OUTLINE, (8, 10), (8, 6))
        pygame.draw.line(s, OUTLINE, (8, 10), (11, 11))
        return s
    if kind == "elevator":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        _frame(s, (3, 2, 26, 26), (150, 156, 170))
        pygame.draw.rect(s, (196, 202, 214), (5, 6, 11, 22))
        pygame.draw.rect(s, (186, 192, 206), (16, 6, 11, 22))
        pygame.draw.line(s, (120, 126, 140), (16, 6), (16, 27))
        pygame.draw.rect(s, (40, 40, 50), (12, 3, 8, 3))
        s.set_at((15, 4), (250, 120, 60))
        return s
    if kind == "mailboxes":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        _frame(s, (4, 6, 24, 18), (170, 150, 110))
        for y in (8, 14, 19):
            for x in (6, 13, 20):
                pygame.draw.rect(s, (200, 180, 140), (x, y, 6, 4))
                s.set_at((x + 5, y + 2), (120, 100, 70))
        return s
    if kind == "hearth":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        stone = (150, 140, 136)
        pygame.draw.rect(s, stone, (2, 6, 28, 26))
        for y in range(8, 30, 5):
            pygame.draw.line(s, shade(stone, 0.8), (2, y), (29, y))
        pygame.draw.rect(s, (120, 84, 56), (0, 4, 32, 4))
        pygame.draw.rect(s, (36, 26, 28), (8, 14, 16, 18))
        flick = [(0, 0), (1, -1), (0, -2), (-1, -1)][frame % 4]
        pygame.draw.polygon(s, (240, 120, 40), [(10, 31), (16 + flick[0], 17 + flick[1]), (22, 31)])
        pygame.draw.polygon(s, (255, 210, 90), [(13, 31), (16 - flick[0], 22 + flick[1]), (19, 31)])
        pygame.draw.rect(s, (110, 70, 44), (10, 29, 12, 2))
        return s
    if kind == "banner_in":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        col = list(TYPE_COURT.values())[var % len(TYPE_COURT)]
        pygame.draw.line(s, (200, 170, 80), (2, 3), (13, 3))
        pygame.draw.polygon(s, col, [(3, 4), (12, 4), (12, 22), (7, 18), (3, 22)])
        pygame.draw.polygon(s, shade(col, 0.7), [(3, 4), (12, 4), (12, 22), (7, 18), (3, 22)], 1)
        pygame.draw.circle(s, (250, 240, 200), (7, 10), 2)
        return s
    if kind == "bulletin":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        _frame(s, (3, 4, 26, 20), (130, 90, 60))
        pygame.draw.rect(s, (196, 150, 100), (5, 6, 22, 16))
        for (x, y, c) in ((7, 8, (250, 250, 240)), (15, 7, (250, 230, 120)), (20, 13, (170, 220, 250)),
                          (8, 15, (250, 190, 200))):
            pygame.draw.rect(s, c, (x, y, 6, 6))
            s.set_at((x + 3, y), (220, 50, 50))
            pygame.draw.line(s, (150, 150, 160), (x + 1, y + 3), (x + 4, y + 3))
        return s
    if kind == "stairs":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        for i in range(6):
            y = 26 - i * 4
            pygame.draw.rect(s, shade((170, 130, 90), 1 - i * 0.06), (3 + i, y, 26 - i * 2, 4))
            pygame.draw.line(s, (210, 170, 120), (3 + i, y), (28 - i, y))
        pygame.draw.rect(s, (30, 26, 30), (9, 2, 14, 4))
        return s
    if kind == "shelfwall":
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        for y in (8, 18):
            pygame.draw.rect(s, (140, 96, 62), (3, y + 6, 26, 2))
            _books(s, 4, y, 22, rng)
        return s
    if kind == "screen":
        s = pygame.Surface((48, 32), pygame.SRCALPHA)
        _frame(s, (2, 3, 44, 22), (40, 40, 50))
        col = [(90, 60, 150), (130, 70, 180)][frame % 2] if var == 1 else [(60, 130, 200), (70, 150, 210)][frame % 2]
        pygame.draw.rect(s, col, (4, 5, 40, 18))
        if var == 1:
            pygame.draw.circle(s, (240, 200, 255), (24, 14), 6)
            pygame.draw.circle(s, col, (27, 13), 5)
        else:
            for i, h in enumerate((5, 9, 7, 12, 10)):
                pygame.draw.rect(s, (240, 240, 250), (8 + i * 7, 21 - h, 4, h))
        return s
    raise KeyError(kind)
