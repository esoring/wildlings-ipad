"""The picture of the continent for the map window and the little map: ground and buildings in the colours of the season,
clouds over everything that nobody has seen yet."""
import random

import pygame

from . import icons, land

PX = 5                         # pixels per tile
CELL = 8 * PX
COLS, ROWS = 38, 26
W, H = 304 * PX, 208 * PX
_base = {"tag": None, "pic": None}
_view = {"tag": None, "pic": None, "bits": None, "mini": None, "raw": None}
_puffs, _small, _faces, _sea = [], {}, {}, []
SEA = [         # ferry lines: name of the ports, way points in tiles
    ("strand", "chorus", [(24, 78), (10, 88), (3, 104), (8, 132), (14, 156), (30, 172), (66, 192), (108, 190), (134, 178)]),
    ("chorus", "palmsong", [(134, 178), (112, 188), (88, 194), (62, 188)]),
]


def small(key, k, season=0):
    """A building or object at k times its size: (picture, dx, dy) from the lower left corner of its ground."""
    tag = (key, round(k, 3), season)
    out = _small.get(tag)
    if out is None:
        g = land.things.get(key, season, False)
        if g is None:
            return None
        s = g[0].copy()
        s.set_palette_at(0, (46, 42, 66))
        s.set_colorkey(0)
        s = s.convert_alpha()
        size = max(1, round(s.get_width() * k)), max(1, round(s.get_height() * k))
        out = _small[tag] = (icons.quick(pygame.transform.smoothscale(s, size)), g[1] * k, g[2] * k)
    return out


def base(seasons):
    """Ground and buildings, everything visible."""
    tag = tuple(seasons)
    if _base["tag"] != tag:
        m = land.world()
        s, scale, colour, ref = land.map_picture(m)
        colour(seasons)
        pic = s.convert()
        rows = []
        for objs in m.objects.values():
            for o in objs:
                i = land.things.info(o[0])
                if i and i[2] * i[3] > 2600 and not o[0].startswith("tree"):
                    rows.append(o)
        rows.sort(key=lambda o: o[2])
        k = PX / 32
        for o in rows:
            q = o[3] if o[3] < 5 else 4
            g = small(o[0], k, seasons[q])
            pic.blit(g[0], (o[1] * PX + g[1], (o[2] + 1) * PX + g[2]))
        _small.clear()
        _base.update(tag=tag, pic=pic)
    return _base["pic"]


def seen_cells(bits):
    """Known cells; the open sea hides nothing, so it is never covered."""
    if not _sea:
        m, w = land.world(), 304
        wet = [all(m.mat[(j * 8 + r) * w + i * 8:(j * 8 + r) * w + i * 8 + 8].count(land.WATER) == 8 for r in range(8)) for j in range(ROWS) for i in range(COLS)]
        for j in range(ROWS):
            for i in range(COLS):
                _sea.append(all(wet[jj * COLS + ii] for jj in range(max(0, j - 1), min(ROWS, j + 2)) for ii in range(max(0, i - 1), min(COLS, i + 2))))
    return [1 if b or o else 0 for b, o in zip(bits, _sea)]


def puffs():
    if not _puffs:
        rng = random.Random(5)
        for _ in range(6):
            s = pygame.Surface((46, 42), pygame.SRCALPHA)
            blobs = [(23 + rng.randint(-10, 10), 22 + rng.randint(-5, 6), rng.randint(8, 13)) for _ in range(6)] + [(23, 23, 16)]
            for x, y, r in blobs:
                pygame.draw.circle(s, (128, 146, 196), (x, y + 2), r)
            for x, y, r in blobs:
                pygame.draw.circle(s, (176, 192, 228), (x, y - 1), r - 1)
            for x, y, r in blobs:
                pygame.draw.circle(s, (206, 218, 242), (x - 1, y - 3), max(3, r - 4))
            for x, y, r in blobs[:4]:
                pygame.draw.circle(s, (228, 236, 250), (x - 3, y - 6), max(2, r - 8))
            _puffs.append(icons.quick(pygame.transform.scale(s, (92, 84))))
    return _puffs


def _cloud(pic, i, j):
    n = i * 7 + j * 13 + (i * j) % 5
    p = puffs()[n % 6]
    pic.blit(p, (i * CELL + 20 - 46 + (n * 5) % 13 - 6, j * CELL + 20 - 42 + (n * 3) % 11 - 5))


def view(seasons, bits):
    """The picture with clouds over unknown cells; only what has changed is painted again."""
    tag = tuple(seasons)
    b = base(seasons)
    raw, bits = bits, seen_cells(bits)
    if _view["tag"] != tag or _view["pic"] is None:
        pic = b.copy()
        for j in range(-1, ROWS + 1):
            for i in range(-1, COLS + 1):
                if not bits[max(0, min(ROWS - 1, j)) * COLS + max(0, min(COLS - 1, i))]:
                    _cloud(pic, i, j)
        _view.update(tag=tag, pic=pic, bits=list(bits), mini=pygame.transform.smoothscale(pic, (W // 2, H // 2)))
        return pic
    pic, old = _view["pic"], _view["bits"]
    new = [n for n in range(COLS * ROWS) if bits[n] and not old[n]]
    gone = any(old[n] and not bits[n] for n in range(COLS * ROWS))
    if gone:                                    # another game was loaded
        _view["pic"] = None
        return view(seasons, raw)
    if new:
        a = [pygame.Rect((n % COLS - 1) * CELL, (n // COLS - 1) * CELL, 3 * CELL, 3 * CELL) for n in new]
        r = a[0].unionall(a[1:]).clip(pic.get_rect())
        pic.set_clip(r)
        pic.blit(b, r, r)
        for jj in range(max(-1, r.top // CELL - 2), min(ROWS, r.bottom // CELL + 1) + 1):
            for ii in range(max(-1, r.left // CELL - 2), min(COLS, r.right // CELL + 1) + 1):
                if not bits[max(0, min(ROWS - 1, jj)) * COLS + max(0, min(COLS - 1, ii))]:
                    _cloud(pic, ii, jj)
        pic.set_clip(None)
        q = pygame.Rect(r.x // 2, r.y // 2, r.w // 2, r.h // 2)
        _view["mini"].blit(pygame.transform.smoothscale(pic.subsurface(r), q.size), q)
    _view["bits"] = list(bits)
    return pic


def mini(seasons, bits):
    """Half as large, for the little map in the corner."""
    if _view["tag"] != tuple(seasons) or _view["raw"] != bits:
        view(seasons, bits)
        _view["raw"] = list(bits)
    return _view["mini"]


def forget():
    _view.update(tag=None, pic=None, bits=None, mini=None)
    _base.update(tag=None, pic=None)


def face(look, size, ring=(255, 255, 255), back=(70, 92, 140)):
    """A round button with somebody's face."""
    from . import people_gfx
    key = (people_gfx._resolve(look), size, ring)
    s = _faces.get(key)
    if s is None:
        p = people_gfx.portrait(look, "neutral").convert_alpha()
        w = p.get_width()
        c = pygame.Surface((w, w), pygame.SRCALPHA)
        c.fill(back)
        c.blit(p, (0, 0))
        n = int(w * 0.62)
        c = pygame.transform.smoothscale(c.subsurface(((w - n) // 2, int(w * 0.10), n, n)), (size, size))
        mask = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (size // 2, size // 2), size // 2 - 1)
        c.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        s = pygame.Surface((size + 6, size + 6), pygame.SRCALPHA)
        pygame.draw.circle(s, (24, 28, 50), (size // 2 + 3, size // 2 + 3), size // 2 + 3)
        pygame.draw.circle(s, ring, (size // 2 + 3, size // 2 + 3), size // 2 + 2)
        s.blit(c, (3, 3))
        if len(_faces) > 40:
            _faces.clear()
        _faces[key] = icons.quick(s)
    return s
