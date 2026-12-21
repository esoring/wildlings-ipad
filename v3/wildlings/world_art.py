"""Overworld art: painted ground layers, trees, buildings and props.

The ground of a whole map (grass, paths, water, cliffs, fields) is painted once
at 16 px per tile, using masks for organic edges, then scaled x2. Everything
that can stand in front of a character (trees, houses, props) is a separate
sprite drawn in depth order by the overworld.
"""
import math
import random

import pygame

from .settings import TILE
from .sprites import THEMES, shade, mix, outlined, orb
from .pixel import shade_layer, _edge, _apply
from . import city_art, interior_art

ART = 16
SC = TILE // ART
OUTLINE = (34, 28, 40)
_cache = {}

PATHS = set(",z0123456789")
NEW_THEMES = ("city", "industrial", "neon", "desert", "oasis", "marsh")
DIR4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _rng(*parts):
    return random.Random(":".join(str(p) for p in parts))


def _up(surf):
    return pygame.transform.scale(surf, (surf.get_width() * SC, surf.get_height() * SC))


def _sprite(surf, line=True):
    return _up(outlined(surf, OUTLINE) if line else surf)


# ---------------------------------------------------------------------------
# mask helpers
_circles = {}


def _circle(r):
    if r not in _circles:
        s = pygame.Surface((2 * r + 1, 2 * r + 1), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 255, 255), (r, r), r)
        _circles[r] = pygame.mask.from_surface(s)
    return _circles[r]


def _corner(r, cx, cy):
    """Mask of an r x r square minus a quarter disc centred at (cx, cy)."""
    key = ("corner", r, cx, cy)
    if key not in _cache:
        s = pygame.Surface((r, r), pygame.SRCALPHA)
        s.fill((255, 255, 255))
        pygame.draw.circle(s, (0, 0, 0, 0), (cx, cy), r)
        _cache[key] = pygame.mask.from_surface(s)
    return _cache[key]


def dilate(m, n=1):
    for _ in range(n):
        d = m.copy()
        for o in DIR4:
            d.draw(m, o)
        m = d
    return m


def erode(m, n=1):
    for _ in range(n):
        e = m.copy()
        for dx, dy in DIR4:
            e.erase(_edge(m, dx, dy), (0, 0))
        m = e
    return m


def minus(a, b):
    r = a.copy()
    r.erase(b, (0, 0))
    return r


def _tiled(tex, size):
    s = pygame.Surface(size, pygame.SRCALPHA)
    tw, th = tex.get_size()
    for y in range(0, size[1], th):
        for x in range(0, size[0], tw):
            s.blit(tex, (x, y))
    return s


class Region:
    """A set of tiles turned into a smooth, slightly ragged pixel mask."""

    def __init__(self, gm, chars, rng, bite=(1, 3), corner=5, step=3):
        self.gm, self.chars = gm, chars
        W, H = gm.w * ART, gm.h * ART
        m = pygame.Mask((W, H))
        full = pygame.Mask((ART, ART), fill=True)
        cut = pygame.Mask((W, H))
        for y in range(gm.h):
            for x in range(gm.w):
                if not self.has(x, y):
                    continue
                X, Y = x * ART, y * ART
                m.draw(full, (X, Y))
                n = [self.has(x + dx, y + dy) for dx, dy in DIR4]
                if bite[1] > 0:
                    for i in range(0, ART, step):
                        for side, (ex, ey) in enumerate(((X + i, Y), (X + ART - 1, Y + i), (X + i, Y + ART - 1),
                                                         (X, Y + i))):
                            if not n[side]:
                                r = rng.randint(*bite)
                                if r:
                                    cut.draw(_circle(r), (ex - r + rng.randint(-1, 1), ey - r))
                if corner:
                    r = corner
                    if not n[0] and not n[3]:
                        cut.draw(_corner(r, r, r), (X, Y))
                    if not n[0] and not n[1]:
                        cut.draw(_corner(r, 0, r), (X + ART - r, Y))
                    if not n[2] and not n[3]:
                        cut.draw(_corner(r, r, 0), (X, Y + ART - r))
                    if not n[2] and not n[1]:
                        cut.draw(_corner(r, 0, 0), (X + ART - r, Y + ART - r))
        m.erase(cut, (0, 0))
        self.mask = m

    def has(self, x, y):
        gm = self.gm
        if 0 <= x < gm.w and 0 <= y < gm.h:
            return gm.base_rows[y][x] in self.chars
        x, y = min(max(x, 0), gm.w - 1), min(max(y, 0), gm.h - 1)
        return gm.base_rows[y][x] in self.chars


# ---------------------------------------------------------------------------
# textures (64x64, art resolution)
def _speckle(s, rng, cols, n, size=1):
    w, h = s.get_size()
    for _ in range(n):
        x, y = rng.randrange(w), rng.randrange(h)
        c = rng.choice(cols)
        if size == 1:
            s.set_at((x, y), c)
        else:
            pygame.draw.rect(s, c, (x, y, size, rng.choice((1, size))))


def _tuft(s, x, y, dark, light):
    for dx, hgt in ((-2, 2), (0, 3), (2, 2)):
        pygame.draw.line(s, dark, (x + dx, y), (x + dx + (dx > 0) - (dx < 0), y - hgt + 1))
    s.set_at((x, y - 2), light)


def ground_tex(theme):
    key = ("gtex", theme)
    if key in _cache:
        return _cache[key]
    if theme in NEW_THEMES:
        _cache[key] = city_art.ground_tex(theme)
        return _cache[key]
    th = THEMES[theme]
    base = th["ground"]
    rng = _rng("g", theme)
    s = pygame.Surface((64, 64))
    s.fill(base)
    if theme in ("meadow", "forest"):
        _speckle(s, rng, [shade(base, 0.93), shade(base, 0.9)], 260, 2)
        _speckle(s, rng, [shade(base, 1.06)], 160, 2)
        for _ in range(12):
            _tuft(s, rng.randrange(2, 62), rng.randrange(3, 63), shade(base, 0.78), shade(base, 1.18))
    elif theme == "coast":
        _speckle(s, rng, [shade(base, 0.95), shade(base, 0.92)], 300)
        _speckle(s, rng, [shade(base, 1.04)], 200)
        for _ in range(6):
            x, y = rng.randrange(64), rng.randrange(64)
            pygame.draw.line(s, shade(base, 0.9), (x, y), (x + 3, y))
    elif theme in ("cave", "volcano"):
        _speckle(s, rng, [shade(base, 0.9), shade(base, 0.86)], 260, 2)
        _speckle(s, rng, [shade(base, 1.08)], 120)
        for _ in range(5):
            x, y = rng.randrange(64), rng.randrange(64)
            pts = [(x, y)]
            for _ in range(3):
                x += rng.randint(-3, 3)
                y += rng.randint(1, 3)
                pts.append((x, y))
            pygame.draw.lines(s, shade(base, 0.75), False, pts)
            if theme == "volcano" and rng.random() < 0.5:
                s.set_at(pts[1], (230, 110, 40))
    elif theme in ("snow", "summit"):
        _speckle(s, rng, [shade(base, 0.96), shade(base, 0.93)], 220, 2)
        _speckle(s, rng, [(255, 255, 255)], 60)
    elif theme == "ruins":
        for y in range(0, 64, 8):
            off = 4 if (y // 8) % 2 else 0
            for x in range(-8, 64, 8):
                c = shade(base, rng.choice((0.94, 1.0, 1.04)))
                pygame.draw.rect(s, c, (x + off, y, 8, 8))
                pygame.draw.line(s, shade(base, 0.8), (x + off, y + 7), (x + off + 7, y + 7))
                pygame.draw.line(s, shade(base, 0.86), (x + off + 7, y), (x + off + 7, y + 7))
        _speckle(s, rng, [shade(base, 0.85)], 60)
    _cache[key] = s
    return s


def path_tex(theme):
    key = ("ptex", theme)
    if key in _cache:
        return _cache[key]
    if theme in NEW_THEMES:
        _cache[key] = city_art.path_tex(theme)
        return _cache[key]
    th = THEMES[theme]
    base = th["path"]
    rng = _rng("p", theme)
    s = pygame.Surface((64, 64))
    s.fill(base)
    if theme in ("ruins", "summit"):
        for y in range(0, 64, 8):
            off = (y // 8 % 2) * 5
            for x in range(-10, 64, 10):
                c = shade(base, rng.choice((0.95, 1.0, 1.05)))
                pygame.draw.rect(s, c, (x + off, y, 10, 8))
                pygame.draw.rect(s, shade(base, 0.82), (x + off, y, 10, 8), 1)
                s.set_at((x + off + 1, y + 1), shade(base, 1.12))
    else:
        _speckle(s, rng, [shade(base, 0.92), shade(base, 0.88)], 240, 2)
        _speckle(s, rng, [shade(base, 1.06)], 140)
        for _ in range(10):
            x, y = rng.randrange(1, 62), rng.randrange(1, 62)
            pygame.draw.rect(s, shade(base, 0.7), (x, y + 1, 3, 1))
            pygame.draw.rect(s, shade(base, 1.16), (x, y, 2, 1))
    _cache[key] = s
    return s


# ---------------------------------------------------------------------------
# palettes for banks and cliffs
def _bank(theme):
    if theme in NEW_THEMES or theme == "interior":
        return city_art.bank(theme)
    return {
        "meadow": ((150, 112, 72), (112, 80, 52)), "forest": ((130, 96, 62), (96, 68, 44)),
        "coast": ((218, 196, 140), (190, 162, 112)), "cave": ((98, 86, 82), (70, 60, 60)),
        "volcano": ((70, 46, 42), (48, 30, 30)), "snow": ((214, 228, 246), (170, 196, 228)),
        "ruins": ((70, 58, 96), (46, 36, 66)), "summit": ((196, 204, 230), (160, 168, 204)),
    }[theme]


def _cliff(theme):
    """(top colour, face colour, face line colour)."""
    w = THEMES[theme]["wall"]
    if city_art.cliff(theme):
        return city_art.cliff(theme)
    return {
        "cave": ((118, 104, 100), (84, 72, 74), (60, 50, 54)),
        "volcano": ((92, 64, 60), (62, 40, 40), (40, 26, 28)),
        "ruins": ((84, 72, 110), (64, 54, 88), (44, 36, 62)),
        "summit": ((226, 230, 248), (172, 176, 212), (136, 138, 180)),
    }.get(theme, (shade(w, 1.15), shade(w, 0.85), shade(w, 0.6)))


# ---------------------------------------------------------------------------
# the static ground layer
def paint_ground(gm):
    theme = gm.theme
    if theme == "interior":
        return interior_art.paint(gm)
    th = THEMES[theme]
    W, H = gm.w * ART, gm.h * ART
    rng = _rng("map", gm.key)
    out = _tiled(ground_tex(theme), (W, H))
    base_rows = gm.base_rows

    # ground decorations
    for y in range(gm.h):
        for x in range(gm.w):
            if base_rows[y][x] in ".T" and rng.random() < 0.22:
                _ground_detail(out, theme, x * ART, y * ART, rng)

    # lawns (":") and, in towns, the lawn under tall grass
    lawn_chars = ':"f' if theme in ("city", "industrial", "neon", "oasis") else ":"
    if any(c in r for r in base_rows for c in lawn_chars):
        lm = Region(gm, lawn_chars, rng, bite=(0, 2), corner=4).mask
        out = lm.to_surface(setsurface=_tiled(city_art.lawn_tex(theme), (W, H)), unsetsurface=out)
        out = _apply(out, minus(dilate(lm), lm), (190, 200, 186))

    # tall grass patches: darker, lusher ground beneath the blades
    if any('"' in r for r in base_rows):
        tg = Region(gm, '"', rng, bite=(1, 3), corner=5).mask
        out = _apply(out, tg, (205, 222, 200) if theme not in ("snow", "summit") else (225, 232, 245))
        out = _apply(out, minus(dilate(tg), tg), (226, 236, 222))

    # crops
    for y in range(gm.h):
        for x in range(gm.w):
            if base_rows[y][x] == "v":
                _crop(out, x, y, gm, theme)

    # paths (straight asphalt with kerbs in cities)
    urban = theme in city_art.CITY_THEMES
    pm = Region(gm, PATHS | {"="}, rng, bite=(0, 0) if urban else (1, 3), corner=0 if urban else 5).mask
    if pm.count():
        ptex = _tiled(path_tex(theme), (W, H))
        out = pm.to_surface(setsurface=ptex, unsetsurface=out)
        if urban:
            kerb = minus(dilate(pm), pm)
            out = kerb.to_surface(setcolor=(214, 214, 222, 255) if theme != "neon" else (110, 100, 150, 255),
                                  unsetsurface=out)
            out = _apply(out, minus(dilate(kerb), dilate(pm)), (176, 176, 186))
            out = _apply(out, minus(pm, erode(pm)), (150, 150, 160))
            city_art.road_marks(out, gm)
        else:
            edge_col = (200, 214, 196) if theme in ("meadow", "forest") else (214, 208, 214)
            out = _apply(out, minus(dilate(pm), pm), edge_col)
            out = _apply(out, _edge(pm, 0, -2), (222, 212, 210))
            out = _apply(out, _edge(pm, 0, -1), (214, 204, 204))

    # water, lava, void
    for chars, kind in (("~", "water"), ("L", "lava")):
        if any(c in r for r in base_rows for c in chars):
            out = _liquid(out, gm, chars, kind, theme, rng)

    # cliffs / walls
    if any("#" in r for r in base_rows):
        out = _cliffs(out, gm, theme, rng)

    # bridges on top of water
    for y in range(gm.h):
        for x in range(gm.w):
            if base_rows[y][x] == "=":
                _bridge(out, gm, x, y)

    # soft shadows under trees and rocks
    sh = pygame.Surface((W, H), pygame.SRCALPHA)
    for y in range(gm.h):
        for x in range(gm.w):
            ch = gm.rows[y][x]
            if ch == "T" and th["tree"] in ("round", "pine", "pine_snow", "palm", "dead", "willow", "cactus",
                                             "crystaltree"):
                pygame.draw.ellipse(sh, (20, 30, 20, 70), (x * ART - 2, y * ART + 9, ART + 4, 7))
            elif ch in "rbxhT":
                pygame.draw.ellipse(sh, (20, 20, 30, 60), (x * ART + 1, y * ART + 11, ART - 2, 5))
    out.blit(sh, (0, 0))
    return _up(out.convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() else out)


def _ground_detail(s, theme, X, Y, rng):
    x, y = X + rng.randrange(3, 13), Y + rng.randrange(4, 14)
    if theme in NEW_THEMES:
        city_art.ground_detail(s, theme, x, y, rng)
        return
    base = THEMES[theme]["ground"]
    r = rng.random()
    if theme in ("meadow", "forest"):
        if r < 0.45:
            _tuft(s, x, y, shade(base, 0.72), shade(base, 1.2))
        elif r < 0.7:
            c = rng.choice([(255, 255, 255), (255, 230, 90), (190, 170, 255)])
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                s.set_at((x + dx, y + dy), c)
            s.set_at((x, y), (255, 200, 80))
        elif r < 0.85 and theme == "forest":
            pygame.draw.rect(s, (230, 230, 220), (x, y, 1, 2))
            pygame.draw.rect(s, (210, 60, 50), (x - 1, y - 1, 3, 1))
            s.set_at((x, y - 1), (255, 250, 240))
        else:
            pygame.draw.rect(s, (150, 150, 140), (x, y, 2, 1))
            pygame.draw.rect(s, (100, 100, 96), (x, y + 1, 2, 1))
    elif theme == "coast":
        if r < 0.3:
            c = rng.choice([(250, 160, 170), (255, 240, 230), (240, 180, 110)])
            pygame.draw.circle(s, c, (x, y), 1)
            s.set_at((x, y), shade(c, 0.8))
        elif r < 0.5:
            for dx, dy in ((0, -2), (-2, 0), (2, 0), (-1, 2), (1, 2), (0, 0)):
                s.set_at((x + dx // 2 * 1, y + dy // 2), (240, 120, 90))
        else:
            _tuft(s, x, y, (150, 180, 90), (190, 220, 120))
    elif theme in ("cave", "volcano"):
        c = (130, 210, 230) if theme == "cave" and r < 0.25 else shade(base, 1.2)
        pygame.draw.polygon(s, c, [(x, y), (x + 1, y - 3), (x + 2, y)]) if r < 0.25 else \
            pygame.draw.rect(s, shade(base, 0.7), (x, y, 2, 2))
        if theme == "volcano" and r > 0.8:
            pygame.draw.line(s, (240, 120, 40), (x, y), (x + 2, y + 1))
    elif theme in ("snow", "summit"):
        if r < 0.5:
            s.set_at((x, y), (255, 255, 255))
            s.set_at((x + 1, y - 1), (200, 220, 250))
        else:
            pygame.draw.ellipse(s, shade(base, 0.94), (x - 2, y, 5, 2))
    elif theme == "ruins":
        if r < 0.3:
            col = (170, 120, 230)
            pygame.draw.line(s, col, (x, y - 2), (x, y + 1))
            pygame.draw.line(s, col, (x - 1, y - 1), (x + 1, y - 1))
        else:
            pygame.draw.line(s, shade(base, 0.7), (x, y), (x + 3, y + 2))


def _crop(s, x, y, gm, theme):
    X, Y = x * ART, y * ART
    soil = (124, 88, 56)
    pygame.draw.rect(s, soil, (X, Y, ART, ART))
    for yy in range(Y + 2, Y + ART, 5):
        pygame.draw.line(s, shade(soil, 0.78), (X, yy + 2), (X + ART - 1, yy + 2))
        pygame.draw.line(s, shade(soil, 1.12), (X, yy), (X + ART - 1, yy))
    kind = (y // 2 + x // 4) % 3
    rng = _rng("crop", x, y)
    for i, cx in enumerate((X + 4, X + 12)):
        cy = Y + 6 + (i % 2)
        if kind == 0:   # cabbages
            pygame.draw.circle(s, (70, 150, 60), (cx, cy + 3), 3)
            pygame.draw.circle(s, (120, 200, 90), (cx - 1, cy + 2), 2)
            s.set_at((cx - 1, cy + 1), (180, 240, 140))
        elif kind == 1:  # carrots
            pygame.draw.rect(s, (240, 130, 40), (cx - 1, cy + 4, 2, 2))
            for dx in (-2, 0, 2):
                pygame.draw.line(s, (80, 170, 70), (cx, cy + 4), (cx + dx, cy))
        else:  # wheat
            for dx in (-2, 0, 2):
                pygame.draw.line(s, (200, 170, 70), (cx + dx, cy + 6), (cx + dx, cy))
                pygame.draw.rect(s, (240, 210, 100), (cx + dx, cy - 1, 1, 3))
        if rng.random() < 0.3:
            s.set_at((cx + 3, cy + 6), (90, 170, 70))


def _liquid(out, gm, chars, kind, theme, rng):
    th = THEMES[theme]
    reg = Region(gm, chars, rng, bite=(0, 2), corner=6, step=4)
    m = reg.mask
    W, H = m.get_size()
    if kind == "lava":
        base, light, foam = (226, 88, 30), (255, 150, 50), (255, 226, 120)
        bank, bank_d = (66, 44, 40), (40, 26, 26)
        face_h = 5
    elif theme == "ruins":
        base, light, foam = (24, 16, 44), (44, 30, 76), (120, 80, 180)
        bank, bank_d = _bank(theme)
        face_h = 9
    else:
        base = th["water"]
        light, foam = shade(base, 1.18), (226, 244, 255)
        bank, bank_d = _bank(theme)
        face_h = 5
    # bank around the liquid
    ring = minus(dilate(m, 2), m)
    out = ring.to_surface(setcolor=bank + (255,), unsetsurface=out)
    out = _apply(out, minus(dilate(m, 3), dilate(m, 2)), (170, 170, 170))
    # liquid body: deep centre, lighter shallows
    body = pygame.Surface((W, H), pygame.SRCALPHA)
    body.fill(base)
    lt = _rng("liq", gm.key, kind)
    for _ in range(W * H // 180):
        x, y = lt.randrange(W), lt.randrange(H)
        pygame.draw.line(body, shade(base, 0.92 if kind != "lava" else 0.86), (x, y), (x + lt.randint(2, 5), y))
    if kind == "lava":
        for _ in range(W * H // 400):
            x, y = lt.randrange(W), lt.randrange(H)
            pygame.draw.circle(body, (255, 190, 80), (x, y), 1)
    out = m.to_surface(setsurface=body, unsetsurface=out)
    shallow = minus(m, erode(m, 3))
    out = shallow.to_surface(setcolor=light + (255,), unsetsurface=out) if kind != "water" else \
        _apply(out, shallow, add=(26, 26, 20))
    out = _apply(out, minus(m, erode(m, 1)), add=(40, 40, 30))
    # the bank face where land drops into the liquid (seen from above at an angle)
    face = _edge(m, 0, -face_h)
    out = face.to_surface(setcolor=bank_d + (255,), unsetsurface=out)
    lines = _edge(m, 0, -2)
    out = _apply(out, lines, (150, 140, 150))
    # foam where the face meets the surface
    meet = minus(_edge(m, 0, -(face_h + 1)), face)
    out = meet.to_surface(setcolor=foam + (255,), unsetsurface=out)
    return out


def _cliffs(out, gm, theme, rng):
    top_c, face_c, line_c = _cliff(theme)
    ruins = theme == "ruins"
    reg = Region(gm, "#", rng, bite=(0, 0) if ruins else (0, 2), corner=0 if ruins else 4, step=4)
    m = reg.mask
    W, H = m.get_size()
    fh = 12
    face = _edge(m, 0, fh)
    top = minus(m, face)
    # textures
    tt = pygame.Surface((64, 64))
    tt.fill(top_c)
    r = _rng("cliff", theme)
    _speckle(tt, r, [shade(top_c, 0.92), shade(top_c, 1.06)], 260, 2)
    for _ in range(10):
        x, y = r.randrange(64), r.randrange(64)
        pygame.draw.circle(tt, shade(top_c, 1.08), (x, y), r.randint(1, 3))
        pygame.draw.arc(tt, shade(top_c, 0.82), (x - 3, y - 3, 7, 7), 3.6, 6.0)
    ft = pygame.Surface((64, 64))
    ft.fill(face_c)
    if ruins:
        for y in range(0, 64, 5):
            off = (y // 5 % 2) * 4
            for x in range(-8, 64, 8):
                pygame.draw.rect(ft, shade(face_c, r.choice((0.94, 1.0, 1.06))), (x + off, y, 8, 5))
                pygame.draw.rect(ft, line_c, (x + off, y, 8, 5), 1)
    else:
        for y in range(2, 64, 4):
            pygame.draw.line(ft, shade(face_c, 0.88), (0, y), (63, y))
        for _ in range(26):
            x, y = r.randrange(64), r.randrange(64)
            pygame.draw.line(ft, line_c, (x, y), (x + r.randint(-1, 1), y + r.randint(2, 5)))
            pygame.draw.line(ft, shade(face_c, 1.12), (x + 1, y), (x + 1, y + 2))
        if theme == "volcano":
            for _ in range(5):
                x, y = r.randrange(64), r.randrange(64)
                pygame.draw.line(ft, (240, 110, 40), (x, y), (x + 1, y + 3))
    out = top.to_surface(setsurface=_tiled(tt, (W, H)), unsetsurface=out)
    out = face.to_surface(setsurface=_tiled(ft, (W, H)), unsetsurface=out)
    # lit lip on the top edge, dark base line, outline and floor shadow
    lip = top.overlap_mask(_shift(face, 0, -1), (0, 0))
    out = _apply(out, dilate(lip, 0), add=(40, 40, 40))
    out = _apply(out, _edge(m, 0, 1), (140, 130, 140))
    floor = minus(dilate(m), m)
    out = _apply(out, floor, (120, 112, 128))
    below = minus(_shift(m, 0, 3), m)
    out = _apply(out, below, (180, 172, 190))
    return out


def _shift(m, dx, dy):
    s = pygame.Mask(m.get_size())
    s.draw(m, (dx, dy))
    return s


def _bridge(s, gm, x, y):
    X, Y = x * ART, y * ART
    horiz = gm.tile(x - 1, y) not in ("~", "L") or gm.tile(x + 1, y) not in ("~", "L") or \
        gm.tile(x - 1, y) == "=" or gm.tile(x + 1, y) == "="
    if gm.tile(x, y - 1) == "=" or gm.tile(x, y + 1) == "=":
        horiz = False
    wood, dark = (176, 124, 76), (112, 74, 44)
    if horiz:
        pygame.draw.rect(s, (0, 0, 0), (X, Y + 2, ART, 13))
        for i in range(0, ART, 4):
            pygame.draw.rect(s, shade(wood, 1.0 + 0.06 * ((x * 4 + i) % 3 - 1)), (X + i, Y + 3, 3, 11))
            pygame.draw.line(s, dark, (X + i + 3, Y + 3), (X + i + 3, Y + 13))
        pygame.draw.rect(s, dark, (X, Y + 1, ART, 2))
        pygame.draw.rect(s, shade(wood, 1.15), (X, Y + 1, ART, 1))
        pygame.draw.rect(s, dark, (X, Y + 14, ART, 2))
    else:
        pygame.draw.rect(s, (0, 0, 0), (X + 1, Y, 14, ART))
        for i in range(0, ART, 4):
            pygame.draw.rect(s, shade(wood, 1.0 + 0.06 * ((y * 4 + i) % 3 - 1)), (X + 2, Y + i, 12, 3))
            pygame.draw.line(s, dark, (X + 2, Y + i + 3), (X + 13, Y + i + 3))
        pygame.draw.rect(s, dark, (X, Y, 2, ART))
        pygame.draw.rect(s, dark, (X + 14, Y, 2, ART))
        pygame.draw.line(s, shade(wood, 1.2), (X, Y), (X, Y + ART - 1))
        if gm.tile(x, y - 1) != "=" or y % 2 == 0:
            for px in (X, X + 14):
                pygame.draw.rect(s, (90, 60, 36), (px, Y + 2, 2, 4))


# ---------------------------------------------------------------------------
# animated ground pieces (drawn every frame, transparent backgrounds)
def _tuft_shape(s, x, y, g, sway, tall=9):
    dark, light = shade(g, 0.62), shade(g, 1.3)
    pts = [(x - 5, y), (x - 4, y - 4), (x - 3 + sway, y - tall + 2), (x - 1, y - 4), (x + sway, y - tall),
           (x + 1, y - 4), (x + 3 + sway, y - tall + 2), (x + 4, y - 4), (x + 5, y)]
    pygame.draw.polygon(s, dark, [(px, py + 1) for px, py in pts])
    pygame.draw.polygon(s, g, pts)
    pygame.draw.polygon(s, shade(g, 0.8), [(x - 2, y), (x, y - 5), (x + 3, y), ])
    pygame.draw.line(s, light, (x - 3, y - 3), (x - 3 + sway, y - tall + 3))
    pygame.draw.line(s, light, (x - 1, y - 4), (x + sway, y - tall + 1))
    pygame.draw.line(s, dark, (x - 5, y), (x + 5, y))


def grass_blades(theme, var, frame):
    key = ("blades", theme, var, frame)
    if key not in _cache:
        th = THEMES[theme]
        g = th["grass"]
        if theme in ("meadow", "forest", "coast"):
            g = shade(g, 1.08)
        s = pygame.Surface((ART, ART), pygame.SRCALPHA)
        sway = (0, 1)[frame % 2]
        for (x, y) in ((4, 8), (12, 7)):
            _tuft_shape(s, x, y, shade(g, 0.94), sway)
        for (x, y) in ((0, 15), (8, 15), (16, 15)):
            _tuft_shape(s, x, y, g, sway)
        if theme == "volcano" and var % 2 == 0:
            s.set_at((8, 9), (255, 140, 40))
        _cache[key] = _up(s)
    return _cache[key]


def grass_overlay(theme, frame=0):
    key = ("gover", theme, frame)
    if key not in _cache:
        full = grass_blades(theme, 0, frame)
        over = pygame.Surface((TILE, TILE // 2), pygame.SRCALPHA)
        over.blit(full, (0, -TILE // 2))
        _cache[key] = over
    return _cache[key]


def flowers(theme, var, frame):
    key = ("flw", theme, var, frame % 2)
    if key not in _cache:
        rng = _rng("fl", theme, var)
        cols = [(250, 90, 120), (255, 220, 80), (250, 250, 250), (170, 140, 255), (255, 150, 60)]
        if theme in ("snow", "summit"):
            cols = [(180, 220, 255), (255, 255, 255)]
        if theme == "volcano":
            cols = [(255, 140, 40), (255, 200, 60)]
        if theme == "ruins":
            cols = [(200, 140, 255), (140, 220, 255)]
        s = pygame.Surface((ART, ART), pygame.SRCALPHA)
        for i in range(3):
            x, y = rng.randrange(3, 13), rng.randrange(5, 14)
            c = rng.choice(cols)
            sway = (frame % 2) * (1 if i % 2 else -1) if rng.random() < 0.7 else 0
            pygame.draw.line(s, (70, 140, 60), (x, y + 2), (x + sway, y))
            fx = x + sway
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                s.set_at((fx + dx, y - 1 + dy), c)
            s.set_at((fx, y - 1), (255, 236, 140))
            s.set_at((x + 1, y + 2), (90, 170, 70))
        _cache[key] = _up(s)
    return _cache[key]


def glint(kind, phase):
    key = ("glint", kind, phase)
    if key not in _cache:
        s = pygame.Surface((8, 3), pygame.SRCALPHA)
        if kind == "water":
            n = (2, 4, 6, 4)[phase % 4]
            pygame.draw.line(s, (235, 248, 255, 230), (4 - n // 2, 1), (4 + n // 2, 1))
        elif kind == "lava":
            r = (0, 1, 1, 0)[phase % 4]
            pygame.draw.circle(s, (255, 220, 110), (4, 1), r + 0.5)
        elif kind == "void":
            c = (210, 180, 255, 255) if phase % 2 else (120, 90, 170, 255)
            s.set_at((4, 1), c)
        _cache[key] = _up(s)
    return _cache[key]


# ---------------------------------------------------------------------------
# trees and pillars (object sprites, anchored at their tile's bottom centre)
def tree(theme, var):
    key = ("tree", theme, var)
    if key in _cache:
        return _cache[key]
    th = THEMES[theme]
    style = th["tree"]
    if style in ("cactus", "willow", "crystaltree"):
        _cache[key] = city_art.tree(theme, style, var)
        return _cache[key]
    leaf = th["leaf"]
    rng = _rng("tree", theme, var)
    W, H = 32, 30
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    cx = W // 2
    bark, bark_d = (118, 80, 50), (84, 56, 36)
    if style == "round":
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.rect(lay, bark, (cx - 2, 16, 5, 13))
        pygame.draw.polygon(lay, bark, [(cx - 4, 29), (cx - 1, 25), (cx + 2, 25), (cx + 5, 29)])
        s.blit(shade_layer(lay), (0, 0))
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        hue = rng.choice((0.94, 1.0, 1.06))
        col = shade(leaf, hue)
        blobs = [(cx, 10, 9.5), (cx - 7, 14, 7), (cx + 7, 14, 7), (cx - 4, 5, 6.5), (cx + 4, 6, 6),
                 (cx, 16, 7)]
        if var % 2:
            blobs.append((cx + rng.choice((-8, 8)), 9, 5))
        for bx, by, r in blobs:
            pygame.draw.circle(lay, col, (bx + rng.randint(-1, 1), by), r)
        lay = shade_layer(lay)
        m = pygame.mask.from_surface(lay)
        for _ in range(55):
            x, y = rng.randrange(W), rng.randrange(H)
            if m.get_at((x, y)):
                c = shade(col, 1.25) if y < 10 and x < cx + 3 else shade(col, 0.8)
                pygame.draw.rect(lay, c, (x, y, 2, 1))
                if m.get_at((min(W - 1, x + 1), min(H - 1, y + 1))):
                    lay.set_at((x + 1, y + 1), shade(col, 0.7))
        if var == 3 and theme == "meadow":
            for _ in range(5):
                x, y = rng.randrange(6, 22), rng.randrange(5, 18)
                if m.get_at((x, y)):
                    pygame.draw.rect(lay, (230, 60, 60), (x, y, 2, 2))
                    lay.set_at((x, y), (255, 160, 150))
        s.blit(lay, (0, 0))
    elif style in ("pine", "pine_snow"):
        pygame.draw.rect(s, bark_d, (cx - 2, 22, 4, 7))
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        for i, (y, w) in enumerate(((1, 5), (7, 8), (13, 11))):
            pygame.draw.polygon(lay, shade(leaf, 1.0 + i * 0.05), [(cx, y), (cx - w, y + 10), (cx + w, y + 10)])
            pygame.draw.polygon(lay, shade(leaf, 0.85), [(cx - w, y + 10), (cx + w, y + 10), (cx + w - 2, y + 11),
                                                          (cx - w + 2, y + 11)])
        lay = shade_layer(lay)
        for i in range(12):
            x, y = rng.randrange(4, 24), rng.randrange(4, 23)
            if lay.get_at((x, y)).a:
                lay.set_at((x, y), shade(leaf, 1.25))
        if style == "pine_snow":
            for (y, w) in ((1, 3), (7, 6), (13, 9)):
                pygame.draw.polygon(lay, (250, 252, 255), [(cx, y), (cx - w + 1, y + 6), (cx - 1, y + 5),
                                                           (cx + 2, y + 6), (cx + w - 1, y + 5)])
        s.blit(lay, (0, 0))
    elif style == "palm":
        pts = [(cx - 2 + int(math.sin(t / 3) * 3), 28 - t * 2) for t in range(11)]
        for i, (x, y) in enumerate(pts):
            pygame.draw.rect(s, (170, 124, 70) if i % 2 else (140, 98, 56), (x, y, 4, 3))
        tx, ty = pts[-1][0] + 2, pts[-1][1] + 1
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        for ang in (-170, -130, -50, -10, -90, 160, 20):
            a = math.radians(ang)
            ex, ey = tx + math.cos(a) * 13, ty + math.sin(a) * 9 + 5
            mx, my = tx + math.cos(a) * 7, ty + math.sin(a) * 6 - 2
            pygame.draw.polygon(lay, leaf, [(tx, ty), (mx, my - 2), (ex, ey), (mx, my + 2)])
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        for dx in (-2, 1):
            pygame.draw.circle(s, (120, 80, 40), (tx + dx, ty + 3), 2)
    elif style == "dead":
        pygame.draw.polygon(s, (60, 42, 38), [(cx - 3, 29), (cx - 1, 6), (cx + 1, 6), (cx + 3, 29)])
        for (a, b, w) in (((cx, 16), (cx - 8, 8), 2), ((cx, 13), (cx + 8, 5), 2), ((cx - 6, 10), (cx - 9, 4), 1),
                          ((cx + 6, 7), (cx + 10, 6), 1), ((cx, 20), (cx + 6, 17), 1)):
            pygame.draw.line(s, (60, 42, 38), a, b, w)
        for _ in range(4):
            x, y = rng.randrange(cx - 2, cx + 2), rng.randrange(10, 27)
            s.set_at((x, y), (255, 130, 50))
    elif style == "rockcol":
        wall = th["wall"]
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        hgt = 18 + var * 2
        pygame.draw.polygon(lay, shade(wall, 1.25), [(cx - 7, 29), (cx - 3, 29 - hgt), (cx + 1, 29 - hgt - 2),
                                                     (cx + 4, 29 - hgt + 3), (cx + 8, 29)])
        lay = shade_layer(lay)
        pygame.draw.line(lay, shade(wall, 0.9), (cx, 29 - hgt + 4), (cx + 1, 26))
        if var % 2 == 0:
            pygame.draw.polygon(lay, (140, 220, 240), [(cx + 3, 29), (cx + 5, 22), (cx + 7, 29)])
        s.blit(lay, (0, 0))
    elif style == "pillar":
        stone = th["leaf"]
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        broken = var % 3
        top = 4 + broken * 4
        pygame.draw.rect(lay, stone, (cx - 5, top, 10, 29 - top))
        pygame.draw.rect(lay, shade(stone, 1.1), (cx - 7, 25, 14, 4))
        if broken == 0:
            pygame.draw.rect(lay, shade(stone, 1.1), (cx - 7, top - 2, 14, 4))
        else:
            pygame.draw.polygon(lay, stone, [(cx - 5, top), (cx - 2, top - 3), (cx + 1, top), (cx + 5, top - 2),
                                             (cx + 5, top + 1), (cx - 5, top + 1)])
        lay = shade_layer(lay)
        for x in range(cx - 3, cx + 4, 3):
            pygame.draw.line(lay, shade(stone, 0.8), (x, top + 2), (x, 24))
        if var % 2 == 0:
            pygame.draw.rect(lay, (180, 120, 255), (cx - 1, 15, 2, 4))
            lay.set_at((cx, 14), (230, 200, 255))
        for _ in range(4):
            x, y = rng.randrange(cx - 5, cx + 5), rng.randrange(top + 2, 26)
            pygame.draw.rect(lay, (80, 140, 80), (x, y, 2, 1))
        s.blit(lay, (0, 0))
    elif style == "spire":
        lay = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(lay, leaf, [(cx - 6, 29), (cx - 1, 2 + var), (cx + 6, 29)])
        pygame.draw.polygon(lay, shade(leaf, 1.15), [(cx + 2, 29), (cx + 6, 12 + var), (cx + 9, 29)])
        lay = shade_layer(lay)
        pygame.draw.line(lay, (250, 252, 255), (cx - 2, 26), (cx - 1, 6 + var))
        s.blit(lay, (0, 0))
    img = _sprite(s)
    _cache[key] = img
    return img


# ---------------------------------------------------------------------------
# props
PROPS = {
    # kind: (footprint w, h, blocked offsets or None for all)
    "well": (2, 1, None), "lamp": (1, 1, None), "bench": (2, 1, None), "mailbox": (1, 1, None),
    "stall": (3, 1, None), "clothesline": (3, 1, [(0, 0), (2, 0)]), "haystack": (1, 1, None),
    "logs": (2, 1, None), "stump": (1, 1, None), "boat": (3, 1, None), "campfire": (1, 1, None),
    "planter": (1, 1, None), "snowman": (1, 1, None), "cart": (2, 1, None), "barrels": (2, 1, None),
    "tent": (2, 1, None), "statue": (1, 1, None), "crates": (1, 1, None),
}
PROPS.update(city_art.PROPS)
PROPS.update(interior_art.PROPS)
ANIMATED_PROPS = {"campfire": 4, "lamp": 2}
ANIMATED_PROPS.update(city_art.ANIMATED)
ANIMATED_PROPS.update(interior_art.ANIMATED)


def prop(kind, theme, frame=0, var=0):
    frames = ANIMATED_PROPS.get(kind, 1)
    key = ("prop", kind, theme, frame % frames, var)
    if key not in _cache:
        _cache[key] = _sprite(_prop_art(kind, theme, frame % frames, var))
    return _cache[key]


def _wood(s, rect, base=(168, 116, 70)):
    x, y, w, h = rect
    pygame.draw.rect(s, base, rect)
    pygame.draw.line(s, shade(base, 1.2), (x, y), (x + w - 1, y))
    pygame.draw.line(s, shade(base, 0.7), (x, y + h - 1), (x + w - 1, y + h - 1))


def _prop_art(kind, theme, frame, var):
    snow = theme in ("snow", "summit")
    if kind == "barrel":
        s = pygame.Surface((16, 18), pygame.SRCALPHA)
        lay = pygame.Surface((16, 18), pygame.SRCALPHA)
        pygame.draw.rect(lay, (158, 104, 60), (3, 4, 10, 13), border_radius=3)
        lay = shade_layer(lay)
        for y in (6, 13):
            pygame.draw.line(lay, (80, 76, 84), (3, y), (12, y))
        for x in (6, 9):
            pygame.draw.line(lay, (120, 76, 44), (x, 5), (x, 15))
        pygame.draw.ellipse(lay, (190, 140, 90), (3, 2, 10, 4))
        pygame.draw.ellipse(lay, (120, 80, 48), (5, 3, 6, 2))
        s.blit(lay, (0, 0))
        return s
    if kind in ("crate", "crates"):
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        _wood(s, (2, 4, 12, 11), (176, 128, 80))
        pygame.draw.rect(s, (120, 82, 50), (2, 4, 12, 11), 1)
        pygame.draw.line(s, (120, 82, 50), (3, 5), (12, 13))
        if kind == "crates" or var:
            for i, c in enumerate(((220, 60, 50), (240, 160, 40), (110, 190, 70))):
                pygame.draw.circle(s, c, (5 + i * 3, 4), 2)
                s.set_at((4 + i * 3, 3), shade(c, 1.4))
        return s
    if kind == "fence":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        wood = (196, 150, 96) if not snow else (170, 130, 90)
        l, r, u, d = var & 1, var & 2, var & 4, var & 8
        if l or r or not (u or d):
            x0 = 0 if l else 6
            x1 = 16 if r else 10
            if not (l or r):
                x0, x1 = 3, 13
            for y in (7, 11):
                pygame.draw.rect(s, wood, (x0, y, x1 - x0, 2))
                pygame.draw.line(s, shade(wood, 1.2), (x0, y), (x1 - 1, y))
        if u:
            pygame.draw.rect(s, wood, (7, 0, 2, 8))
        if d:
            pygame.draw.rect(s, wood, (7, 8, 2, 8))
        pygame.draw.rect(s, shade(wood, 0.82), (6, 4, 4, 11))
        pygame.draw.rect(s, shade(wood, 1.15), (6, 4, 1, 11))
        pygame.draw.rect(s, shade(wood, 1.25), (6, 3, 4, 1))
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (6, 2, 4, 2))
        return s
    if kind == "hedge":
        s = pygame.Surface((18, 17), pygame.SRCALPHA)
        leaf = (70, 150, 70) if theme != "snow" else (60, 120, 90)
        lay = pygame.Surface((18, 17), pygame.SRCALPHA)
        for bx, by, r in ((9, 9, 7), (5, 11, 5), (13, 11, 5), (9, 6, 5)):
            pygame.draw.circle(lay, leaf, (bx, by), r)
        lay = shade_layer(lay)
        rng = _rng("hedge", var)
        for _ in range(12):
            x, y = rng.randrange(3, 15), rng.randrange(3, 15)
            if lay.get_at((x, y)).a:
                lay.set_at((x, y), shade(leaf, 1.3 if y < 9 else 0.75))
        if var % 3 == 0 and theme in ("meadow", "forest"):
            for _ in range(3):
                x, y = rng.randrange(4, 14), rng.randrange(4, 12)
                pygame.draw.rect(lay, (250, 120, 160), (x, y, 2, 2))
        if snow:
            pygame.draw.ellipse(lay, (250, 252, 255), (3, 1, 12, 5))
        s.blit(lay, (0, 0))
        return s
    if kind == "rock":
        wall = THEMES[theme]["wall"] if theme not in ("snow",) else (170, 180, 200)
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.polygon(lay, shade(wall, 1.2), [(2, 14), (3, 7), (7, 3), (12, 4), (14, 9), (14, 14)])
        lay = shade_layer(lay)
        pygame.draw.line(lay, shade(wall, 0.85), (8, 6), (9, 11))
        if snow:
            pygame.draw.polygon(lay, (250, 252, 255), [(4, 6), (7, 3), (12, 4), (13, 7), (8, 6)])
        s.blit(lay, (0, 0))
        return s
    if kind == "crystal":
        s = pygame.Surface((16, 18), pygame.SRCALPHA)
        for (x, top, w, c) in ((4, 6, 3, (110, 200, 230)), (9, 2, 4, (150, 230, 250)), (12, 8, 3, (120, 210, 240))):
            pygame.draw.polygon(s, c, [(x - w // 2 - 1, 17), (x - w // 2, top + 3), (x, top), (x + w // 2 + 1, top + 3),
                                       (x + w // 2 + 1, 17)])
            pygame.draw.line(s, shade(c, 1.3), (x, top + 1), (x, 16))
        if frame % 4 == 0:
            for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (0, 0)):
                s.set_at((9 + dx, 4 + dy), (255, 255, 255))
        return s
    if kind == "sign":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.rect(s, (110, 74, 44), (7, 9, 2, 7))
        _wood(s, (1, 2, 14, 8), (190, 140, 86))
        pygame.draw.rect(s, (110, 74, 44), (1, 2, 14, 8), 1)
        for y in (4, 6):
            pygame.draw.line(s, (120, 84, 54), (4, y), (11, y))
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (1, 1, 14, 2))
        return s
    if kind == "well":
        s = pygame.Surface((32, 34), pygame.SRCALPHA)
        lay = pygame.Surface((32, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(lay, (150, 150, 156), (3, 18, 26, 14))
        pygame.draw.rect(lay, (150, 150, 156), (3, 22, 26, 6))
        lay = shade_layer(lay)
        for y in (21, 25, 29):
            for x in range(4 + (y % 2) * 3, 28, 6):
                pygame.draw.line(lay, (110, 110, 118), (x, y), (x + 4, y))
        pygame.draw.ellipse(lay, (60, 60, 70), (6, 19, 20, 7))
        pygame.draw.ellipse(lay, (60, 110, 170), (8, 21, 16, 4))
        s.blit(lay, (0, 0))
        for x in (5, 25):
            _wood(s, (x, 6, 2, 17), (140, 96, 58))
        roof = pygame.Surface((32, 34), pygame.SRCALPHA)
        pygame.draw.polygon(roof, (150, 98, 60), [(1, 10), (16, 1), (31, 10), (28, 12), (4, 12)])
        roof = shade_layer(roof)
        for x in range(4, 29, 4):
            pygame.draw.line(roof, (110, 70, 42), (x, 11), (16, 2))
        if snow:
            pygame.draw.polygon(roof, (250, 252, 255), [(3, 9), (16, 1), (29, 9), (16, 5)])
        s.blit(roof, (0, 0))
        pygame.draw.line(s, (60, 50, 40), (16, 12), (16, 17))
        pygame.draw.rect(s, (130, 90, 56), (14, 16, 5, 4))
        return s
    if kind == "lamp":
        s = pygame.Surface((16, 32), pygame.SRCALPHA)
        pygame.draw.rect(s, (60, 56, 66), (7, 8, 2, 23))
        pygame.draw.rect(s, (80, 76, 86), (5, 29, 6, 3))
        pygame.draw.line(s, (60, 56, 66), (8, 8), (12, 6))
        glow = (255, 226, 130) if frame == 0 else (255, 210, 110)
        pygame.draw.rect(s, (50, 46, 56), (10, 6, 5, 7))
        pygame.draw.rect(s, glow, (11, 7, 3, 5))
        pygame.draw.polygon(s, (50, 46, 56), [(9, 6), (12, 3), (15, 6)])
        return s
    if kind == "bench":
        s = pygame.Surface((32, 16), pygame.SRCALPHA)
        for x in (4, 26):
            pygame.draw.rect(s, (90, 60, 40), (x, 9, 2, 6))
        _wood(s, (2, 3, 28, 3), (176, 120, 72))
        _wood(s, (2, 8, 28, 3), (176, 120, 72))
        if snow:
            pygame.draw.rect(s, (250, 252, 255), (2, 7, 28, 2))
        return s
    if kind == "mailbox":
        s = pygame.Surface((16, 18), pygame.SRCALPHA)
        pygame.draw.rect(s, (110, 74, 44), (7, 9, 2, 9))
        lay = pygame.Surface((16, 18), pygame.SRCALPHA)
        pygame.draw.rect(lay, (210, 60, 56), (3, 3, 10, 7), border_top_left_radius=4, border_top_right_radius=4)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        pygame.draw.rect(s, (240, 200, 80), (12, 2, 1, 4))
        pygame.draw.line(s, (130, 40, 40), (5, 6), (8, 6))
        return s
    if kind == "stall":
        s = pygame.Surface((48, 34), pygame.SRCALPHA)
        for x in (3, 43):
            pygame.draw.rect(s, (110, 74, 44), (x, 6, 2, 26))
        _wood(s, (1, 22, 46, 10), (170, 118, 72))
        for x in range(1, 46, 6):
            pygame.draw.line(s, (120, 82, 50), (x, 23), (x, 31))
        produce = [(220, 60, 50), (110, 190, 70), (240, 160, 40), (230, 200, 70), (150, 80, 160)]
        for i in range(6):
            bx = 3 + i * 7
            _wood(s, (bx, 17, 6, 5), (190, 140, 86))
            c = produce[i % len(produce)]
            for j in range(3):
                pygame.draw.circle(s, c, (bx + 1 + j * 2, 16), 1)
            s.set_at((bx + 1, 15), shade(c, 1.4))
        aw = pygame.Surface((48, 34), pygame.SRCALPHA)
        for i in range(8):
            c = (70, 130, 220) if i % 2 == 0 else (245, 245, 250)
            pygame.draw.polygon(aw, c, [(i * 6, 2), (i * 6 + 6, 2), (i * 6 + 6, 9), (i * 6 + 3, 11), (i * 6, 9)])
        aw = shade_layer(aw)
        s.blit(aw, (0, 0))
        return s
    if kind == "clothesline":
        s = pygame.Surface((48, 26), pygame.SRCALPHA)
        for x in (6, 40):
            _wood(s, (x, 4, 2, 21), (140, 96, 58))
        pygame.draw.line(s, (220, 220, 220), (7, 6), (24, 9))
        pygame.draw.line(s, (220, 220, 220), (24, 9), (41, 6))
        sway = 0
        shirt = pygame.Surface((48, 26), pygame.SRCALPHA)
        pygame.draw.polygon(shirt, (245, 245, 240), [(12, 7), (20, 8), (22, 11), (20, 12), (20, 18), (13, 18), (13, 12),
                                                     (10, 11)])
        pygame.draw.polygon(shirt, (90, 140, 220), [(27, 8), (35, 7), (35, 17), (32, 17), (31, 11), (30, 17), (27, 17)])
        pygame.draw.rect(shirt, (240, 120, 140), (37, 7, 3, 6))
        shirt = shade_layer(shirt)
        s.blit(shirt, (sway, 0))
        return s
    if kind == "haystack":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        lay = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(lay, (230, 196, 90), (1, 3, 14, 13))
        lay = shade_layer(lay)
        for x in range(3, 14, 2):
            pygame.draw.line(lay, (190, 150, 60), (x, 6), (x + 1, 13))
        s.blit(lay, (0, 0))
        return s
    if kind == "logs":
        s = pygame.Surface((32, 16), pygame.SRCALPHA)
        for i, (x, y) in enumerate(((2, 8), (12, 8), (22, 8), (7, 3), (17, 3))):
            pygame.draw.rect(s, (128, 86, 52), (x, y, 10, 6), border_radius=3)
            pygame.draw.ellipse(s, (210, 170, 120), (x, y, 5, 6))
            pygame.draw.ellipse(s, (170, 120, 76), (x + 1, y + 2, 2, 2))
        return s
    if kind == "stump":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.rect(s, (128, 86, 52), (3, 6, 10, 8))
        pygame.draw.ellipse(s, (210, 170, 120), (3, 3, 10, 5))
        pygame.draw.ellipse(s, (170, 120, 76), (6, 4, 4, 3), 1)
        pygame.draw.line(s, (90, 60, 40), (5, 8), (5, 13))
        return s
    if kind == "boat":
        s = pygame.Surface((48, 18), pygame.SRCALPHA)
        lay = pygame.Surface((48, 18), pygame.SRCALPHA)
        pygame.draw.polygon(lay, (170, 110, 64), [(1, 5), (47, 5), (42, 15), (6, 15)])
        lay = shade_layer(lay)
        pygame.draw.polygon(lay, (110, 70, 40), [(4, 6), (44, 6), (40, 12), (8, 12)])
        pygame.draw.line(lay, (220, 70, 60), (2, 8), (46, 8))
        for x in (16, 30):
            pygame.draw.rect(lay, (150, 100, 60), (x, 6, 3, 6))
        s.blit(lay, (0, 0))
        return s
    if kind == "campfire":
        s = pygame.Surface((16, 20), pygame.SRCALPHA)
        for i in range(6):
            a = i / 6 * math.tau
            pygame.draw.circle(s, (120, 116, 120), (8 + int(math.cos(a) * 5), 16 + int(math.sin(a) * 2)), 2)
        pygame.draw.line(s, (110, 70, 40), (4, 17), (12, 14), 2)
        pygame.draw.line(s, (110, 70, 40), (4, 14), (12, 17), 2)
        h = (8, 10, 7, 9)[frame]
        sw = (0, 1, -1, 0)[frame]
        pygame.draw.polygon(s, (240, 90, 30), [(4, 15), (8 + sw, 15 - h), (12, 15)])
        pygame.draw.polygon(s, (255, 190, 60), [(6, 15), (8 - sw, 15 - h * 0.65), (10, 15)])
        pygame.draw.polygon(s, (255, 246, 190), [(7, 15), (8, 15 - h * 0.35), (9, 15)])
        return s
    if kind == "planter":
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        _wood(s, (2, 9, 12, 6), (160, 108, 66))
        rng = _rng("planter", var)
        for i in range(4):
            x = 3 + i * 3
            pygame.draw.line(s, (70, 140, 60), (x + 1, 9), (x + 1, 6))
            c = rng.choice([(250, 90, 120), (255, 220, 80), (170, 140, 255), (255, 150, 60)])
            pygame.draw.rect(s, c, (x, 4, 3, 3))
            s.set_at((x + 1, 5), (255, 240, 160))
        return s
    if kind == "snowman":
        s = pygame.Surface((16, 22), pygame.SRCALPHA)
        lay = pygame.Surface((16, 22), pygame.SRCALPHA)
        pygame.draw.circle(lay, (248, 250, 255), (8, 16), 6)
        pygame.draw.circle(lay, (248, 250, 255), (8, 7), 4)
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        for p in ((7, 6), (9, 6), (8, 13), (8, 16)):
            s.set_at(p, (40, 40, 50))
        pygame.draw.line(s, (240, 130, 40), (8, 8), (11, 8))
        pygame.draw.rect(s, (200, 50, 60), (4, 10, 8, 2))
        return s
    if kind == "cart":
        s = pygame.Surface((32, 20), pygame.SRCALPHA)
        _wood(s, (3, 5, 24, 9), (170, 118, 72))
        pygame.draw.line(s, (110, 74, 44), (27, 10), (31, 12), 2)
        for i in range(4):
            pygame.draw.circle(s, (230, 200, 70), (7 + i * 5, 5), 2)
        for x in (8, 22):
            pygame.draw.circle(s, (90, 60, 40), (x, 15), 4)
            pygame.draw.circle(s, (150, 110, 70), (x, 15), 2)
        return s
    if kind == "barrels":
        s = pygame.Surface((32, 18), pygame.SRCALPHA)
        b = _prop_art("barrel", theme, 0, 0)
        s.blit(b, (1, 0))
        s.blit(b, (13, 0))
        return s
    if kind == "tent":
        s = pygame.Surface((32, 26), pygame.SRCALPHA)
        lay = pygame.Surface((32, 26), pygame.SRCALPHA)
        col = (200, 90, 70) if theme != "snow" else (90, 140, 200)
        if var == 1:
            col = (96, 60, 140)
        elif var == 2:
            col = (226, 206, 160)
        pygame.draw.polygon(lay, col, [(2, 25), (16, 3), (30, 25)])
        lay = shade_layer(lay)
        pygame.draw.polygon(lay, (50, 36, 40), [(12, 25), (16, 14), (20, 25)])
        s.blit(lay, (0, 0))
        if theme == "snow":
            pygame.draw.polygon(s, (250, 252, 255), [(10, 12), (16, 3), (22, 12), (16, 9)])
        return s
    if kind in city_art.PROPS:
        return city_art.prop_art(kind, theme, frame, var)
    if kind in interior_art.PROPS:
        return interior_art.prop_art(kind, theme, frame, var)
    if kind == "statue":
        s = pygame.Surface((16, 30), pygame.SRCALPHA)
        lay = pygame.Surface((16, 30), pygame.SRCALPHA)
        stone = THEMES[theme]["leaf"] if theme == "ruins" else (170, 170, 180)
        pygame.draw.rect(lay, stone, (2, 22, 12, 7))
        pygame.draw.ellipse(lay, stone, (4, 10, 8, 13))
        pygame.draw.circle(lay, stone, (8, 8), 4)
        pygame.draw.polygon(lay, stone, [(4, 6), (5, 1), (7, 5)])
        pygame.draw.polygon(lay, stone, [(12, 6), (11, 1), (9, 5)])
        lay = shade_layer(lay)
        s.blit(lay, (0, 0))
        if theme == "ruins":
            s.set_at((7, 8), (200, 140, 255))
            s.set_at((9, 8), (200, 140, 255))
        return s
    raise KeyError(kind)


def fence_var(gm, x, y):
    v = 0
    for bit, (dx, dy) in ((1, (-1, 0)), (2, (1, 0)), (4, (0, -1)), (8, (0, 1))):
        if gm.tile(x + dx, y + dy) == "F":
            v |= bit
    return v


# ---------------------------------------------------------------------------
# buildings
BUILD_SIZE = {"house": (5, 4), "heal": (5, 4), "shop": (5, 4), "lab": (7, 4)}
BUILD_SIZE.update({k: v[:2] for k, v in city_art.MODERN.items()})
ROOFS = {
    "red": ((196, 76, 60), "tile"), "blue": ((66, 104, 196), "tile"), "thatch": ((222, 182, 84), "thatch"),
    "green": ((86, 150, 96), "tile"), "teal": ((58, 170, 160), "tile"), "slate": ((112, 120, 150), "tile"),
    "purple": ((130, 90, 170), "tile"),
}
EAVE = 2      # art px the roof overhangs on each side
LIFT = 14     # art px the sprite extends above its footprint


def building_offset(kind=None):
    if kind in city_art.MODERN:
        return city_art.offset(kind)
    return (-EAVE * SC, -LIFT * SC)


def window_spots(kind, w, h, style=None):
    """Screen-pixel spots (relative to the building's top-left tile) that light up at night.
    Each is (x, y) or (x, y, light kind)."""
    if kind in city_art.MODERN:
        return city_art.lights(kind, style)
    slots = [i for i in range(w) if i != w // 2]
    if kind == "shop":
        slots = [i for i in slots if i not in (0, 1)]
    out = [((i * ART + 8) * SC, 33 * SC) for i in slots]
    out.append((((w // 2) * ART + 8) * SC, (h * ART - 8) * SC))
    return out


MODERN = city_art.MODERN


def default_style(kind, extra, bx, by):
    if kind in ("apartment", "cafe"):
        return ("brick", "cream", "blue", "mint", "rose")[(bx * 7 + by * 3) % 5]
    if kind == "tower":
        return ("glass", "gold", "glass")[(bx + by) % 3]
    if kind == "adobe":
        return ("sand", "rose", "sand", "cream")[(bx * 3 + by) % 4]
    if kind in city_art.MODERN:
        return "plain"
    if kind == "heal":
        return "teal"
    if kind == "shop":
        return "blue"
    if kind == "lab":
        return "slate"
    if extra == "home":
        return "red"
    return ("thatch", "green", "red", "blue")[(bx * 7 + by * 3) % 4]


def building(kind, theme, style, font=None):
    """Returns (sprite, chimney list of (x, y) in sprite pixels)."""
    key = ("bld", kind, theme, style)
    if key in _cache:
        return _cache[key]
    if kind in city_art.MODERN:
        return city_art.building(kind, theme, style, font)
    w, h = BUILD_SIZE[kind]
    W, H = w * ART + EAVE * 2, h * ART + LIFT
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    roof_col, roof_kind = ROOFS[style]
    snow = theme in ("snow", "summit")
    stone_house = theme in ("volcano", "desert", "oasis")
    wall = (238, 226, 198) if not stone_house else (176, 160, 150)
    if theme in ("desert", "oasis"):
        wall = (226, 196, 150)
    beam = (124, 82, 52)
    roof_bottom = LIFT + 24
    wall_top = roof_bottom - 3
    base_y = H - 4
    x0, x1 = EAVE, W - EAVE
    chimneys = []

    # walls
    lay = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.rect(lay, wall, (x0, wall_top, x1 - x0, base_y - wall_top))
    lay = shade_layer(lay)
    s.blit(lay, (0, 0))
    if not stone_house:
        posts = [x0, x1 - 3] + [x0 + i * ART - 2 for i in range(1, w) if i != w // 2 and i != w // 2 + 1]
        for px in posts:
            pygame.draw.rect(s, beam, (px, wall_top, 3, base_y - wall_top))
            pygame.draw.line(s, shade(beam, 1.25), (px, wall_top), (px, base_y - 1))
        pygame.draw.rect(s, beam, (x0, wall_top + 1, x1 - x0, 3))
        mid = wall_top + (base_y - wall_top) // 2 + 1
        pygame.draw.rect(s, beam, (x0, mid, x1 - x0, 2))
    else:
        for y in range(wall_top + 2, base_y, 4):
            off = (y // 4 % 2) * 4
            for x in range(x0 + off, x1, 8):
                pygame.draw.rect(s, shade(wall, 0.85), (x, y, 8, 4), 1)
    # foundation
    pygame.draw.rect(s, (132, 130, 138), (x0, base_y, x1 - x0, 4))
    for x in range(x0, x1, 5):
        pygame.draw.rect(s, (104, 102, 112), (x, base_y + (x // 5 % 2), 5, 3), 1)

    # door
    door_cx = EAVE + (w // 2) * ART + ART // 2
    dw = 10 if kind != "lab" else 14
    dtop = base_y - 17
    pygame.draw.rect(s, (96, 66, 44), (door_cx - dw // 2 - 1, dtop - 1, dw + 2, 18), border_top_left_radius=5,
                     border_top_right_radius=5)
    door_col = (150, 98, 58) if kind != "lab" else (150, 200, 230)
    pygame.draw.rect(s, door_col, (door_cx - dw // 2, dtop, dw, 17), border_top_left_radius=4,
                     border_top_right_radius=4)
    if kind == "lab":
        pygame.draw.line(s, (90, 110, 130), (door_cx, dtop), (door_cx, base_y))
        pygame.draw.line(s, (230, 245, 255), (door_cx - 5, dtop + 3), (door_cx - 3, dtop + 1))
    else:
        for x in range(door_cx - dw // 2 + 2, door_cx + dw // 2, 3):
            pygame.draw.line(s, shade(door_col, 0.78), (x, dtop + 2), (x, base_y - 1))
        s.set_at((door_cx + 3, dtop + 9), (240, 210, 90))
    pygame.draw.rect(s, (150, 148, 156), (door_cx - dw // 2 - 2, base_y, dw + 4, 4))
    pygame.draw.line(s, (186, 184, 192), (door_cx - dw // 2 - 2, base_y), (door_cx + dw // 2 + 1, base_y))

    # windows
    win_y = wall_top + 8
    slots = [i for i in range(w) if i != w // 2]
    if kind == "shop":
        slots = [i for i in slots if i not in (0, 1)]
    for i in slots:
        wx = EAVE + i * ART + 3
        ww = 10
        if kind == "lab":
            ww = 12
            wx -= 1
        pygame.draw.rect(s, (96, 66, 44), (wx - 1, win_y - 1, ww + 2, 11))
        pygame.draw.rect(s, (120, 180, 230), (wx, win_y, ww, 9))
        pygame.draw.polygon(s, (190, 230, 255), [(wx, win_y + 5), (wx + 5, win_y), (wx + 8, win_y), (wx, win_y + 8)])
        pygame.draw.line(s, (96, 66, 44), (wx + ww // 2, win_y), (wx + ww // 2, win_y + 8))
        pygame.draw.line(s, (96, 66, 44), (wx, win_y + 4), (wx + ww - 1, win_y + 4))
        if kind in ("house", "heal"):
            for sx in (wx - 4, wx + ww + 1):
                pygame.draw.rect(s, shade(roof_col, 0.9), (sx, win_y - 1, 3, 11))
                pygame.draw.line(s, shade(roof_col, 0.7), (sx + 1, win_y + 1), (sx + 1, win_y + 8))
            pygame.draw.rect(s, (150, 100, 60), (wx - 1, win_y + 10, ww + 2, 3))
            rng = _rng("box", kind, style, i)
            for k in range(4):
                c = rng.choice([(250, 90, 120), (255, 220, 80), (250, 250, 250), (170, 140, 255)])
                pygame.draw.rect(s, c, (wx + k * 3, win_y + 8, 2, 2))
                s.set_at((wx + k * 3, win_y + 10), (80, 160, 70))

    # shop awning and produce
    if kind == "shop":
        ax0, ax1 = EAVE + 1, EAVE + 2 * ART - 1
        for i, x in enumerate(range(ax0, ax1, 5)):
            c = (70, 130, 220) if i % 2 == 0 else (248, 248, 250)
            pygame.draw.polygon(s, c, [(x, wall_top + 4), (x + 5, wall_top + 4), (x + 5, wall_top + 11), (x + 2, wall_top + 13),
                                       (x, wall_top + 11)])
        pygame.draw.rect(s, (120, 180, 230), (ax0 + 2, wall_top + 14, ax1 - ax0 - 4, 6))
        for i in range(5):
            bx = ax0 + 1 + i * 6
            _wood(s, (bx, base_y - 6, 6, 6), (190, 140, 86))
            c = [(220, 60, 50), (110, 190, 70), (240, 160, 40), (230, 200, 70), (220, 60, 50)][i]
            for j in range(3):
                pygame.draw.circle(s, c, (bx + 1 + j * 2, base_y - 6), 1)

    # roof
    roof = pygame.Surface((W, H), pygame.SRCALPHA)
    top = 2 if kind != "lab" else 4
    inset = 7
    pygame.draw.polygon(roof, roof_col, [(0, roof_bottom), (inset, top), (W - inset, top), (W, roof_bottom)])
    roof = shade_layer(roof)
    if roof_kind == "tile":
        for row, y in enumerate(range(top + 3, roof_bottom, 4)):
            t = (y - top) / (roof_bottom - top)
            xa = inset * (1 - t)
            pygame.draw.line(roof, shade(roof_col, 0.72), (xa + 1, y + 2), (W - xa - 2, y + 2))
            off = 3 if row % 2 else 0
            for x in range(int(xa) + 2 + off, int(W - xa) - 2, 6):
                pygame.draw.line(roof, shade(roof_col, 0.8), (x, y), (x, y + 2))
                roof.set_at((x + 1, y), shade(roof_col, 1.2))
    else:
        rng = _rng("thatch", W)
        for _ in range(W * 4):
            x, y = rng.randrange(2, W - 2), rng.randrange(top + 2, roof_bottom - 1)
            t = (y - top) / (roof_bottom - top)
            if inset * (1 - t) + 1 < x < W - inset * (1 - t) - 1:
                pygame.draw.line(roof, shade(roof_col, rng.choice((0.8, 0.88, 1.12))), (x, y), (x, y + 2))
        pygame.draw.line(roof, shade(roof_col, 0.7), (1, roof_bottom - 1), (W - 2, roof_bottom - 1), 2)
    pygame.draw.line(roof, shade(roof_col, 1.25), (inset, top), (W - inset - 1, top))
    pygame.draw.line(roof, shade(roof_col, 0.6), (0, roof_bottom), (W - 1, roof_bottom))
    if snow:
        pygame.draw.polygon(roof, (250, 252, 255), [(3, top + 12), (inset, top), (W - inset, top), (W - 3, top + 12),
                                                    (W - 12, top + 10), (W // 2, top + 13), (12, top + 10)])
        for x in range(4, W - 4, 7):
            pygame.draw.line(roof, (220, 236, 255), (x, roof_bottom), (x, roof_bottom + 2 + x % 3))
    # chimney
    if kind in ("house", "heal"):
        cxp = W - 22
        pygame.draw.rect(s, (130, 126, 134), (cxp, 0, 8, 14))
        for y in range(1, 14, 3):
            pygame.draw.line(s, (100, 98, 108), (cxp, y), (cxp + 7, y))
        pygame.draw.rect(s, (90, 88, 98), (cxp - 1, 0, 10, 2))
        chimneys.append(((cxp + 4) * SC, 0))
    s.blit(roof, (0, 0))
    if kind in ("house", "heal"):
        cxp = W - 22
        pygame.draw.rect(s, (130, 126, 134), (cxp, 0, 8, top + 6))
        pygame.draw.line(s, (100, 98, 108), (cxp, 3), (cxp + 7, 3))
        pygame.draw.rect(s, (90, 88, 98), (cxp - 1, 0, 10, 2))
        pygame.draw.line(s, (160, 156, 164), (cxp, 2), (cxp, top + 5))
    if kind == "lab":
        pygame.draw.rect(s, (90, 96, 120), (W - 30, 0, 3, 8))
        pygame.draw.ellipse(s, (200, 206, 220), (W - 36, 0, 9, 5))
        pygame.draw.rect(s, (90, 96, 120), (14, 0, 2, 7))
        pygame.draw.polygon(s, (230, 80, 70), [(16, 0), (21, 2), (16, 4)])
    if kind == "heal":
        hx, hy = W // 2, top + 10
        pygame.draw.circle(s, (255, 255, 255), (hx, hy), 7)
        pygame.draw.circle(s, (200, 220, 220), (hx, hy), 7, 1)
        pygame.draw.circle(s, (236, 76, 96), (hx - 2, hy - 1), 2)
        pygame.draw.circle(s, (236, 76, 96), (hx + 2, hy - 1), 2)
        pygame.draw.polygon(s, (236, 76, 96), [(hx - 4, hy), (hx + 4, hy), (hx, hy + 4)])
    img = _up(outlined(s, OUTLINE))
    if font:
        label = {"heal": "HAVEN", "shop": "SHOP", "lab": "LAB"}.get(kind)
        if label:
            t = font.render(label, True, (250, 240, 214))
            bw_, bh_ = t.get_width() + 18, t.get_height() + 6
            cx = W * SC // 2
            cy = (roof_bottom - 4) * SC if kind != "heal" else (roof_bottom - 3) * SC
            r = pygame.Rect(0, 0, bw_, bh_)
            r.center = (cx, cy)
            pygame.draw.rect(img, (40, 28, 24), r.inflate(4, 4), border_radius=4)
            pygame.draw.rect(img, (140, 92, 56), r, border_radius=3)
            pygame.draw.line(img, (176, 124, 80), (r.x + 3, r.y + 2), (r.right - 4, r.y + 2), 2)
            img.blit(t, t.get_rect(center=r.center))
    _cache[key] = (img, chimneys)
    return _cache[key]
