"""The land at runtime: painted chunks with season palettes, tile data, and the sprites of all objects."""
import json
import os
import struct
import zlib

import pygame

from .settings import TILE, SCREEN_W, SCREEN_H

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
FRAMES = 8
KEEP = 26                 # unpacked chunks in memory (a quarter megabyte each)
WATER_FPS = 7.0
# overlay codes of the world builder
NONE, GRASS, FLOWER, TREE, STONES, FENCE, HEDGE, CROP, REEDS, FACE, STAIRS, BRIDGE, BUILD, PROP, PEAK, LILY, WALL, \
    GAP, BRAMBLE, BOULDER = range(20)
SPRING, SUMMER, AUTUMN, SNOW, DESERT, ASH, MARSH, CENTRE, BEACH, WATER, LAVA, ROCK, ROAD, STONE, SLATE, BRICK, SANDSTONE, \
    SOIL, PLANK, POOL = range(20)
CAVE_FLOOR, ICE_FLOOR, VOID = 20, 21, 22
SURFACE = {ROAD: "dirt", STONE: "stone", SLATE: "stone", BRICK: "stone", SANDSTONE: "sand", SOIL: "dirt", PLANK: "wood", BEACH: "sand",
           DESERT: "sand", SNOW: "snow", ASH: "ash", WATER: "water", CAVE_FLOOR: "stone", ICE_FLOOR: "ice"}


class Pack:
    """File with a JSON head and zlib blocks."""

    def __init__(self, name):
        self.path = os.path.join(ASSETS, name)
        with open(self.path, "rb") as f:
            f.read(4)
            n = struct.unpack("<I", f.read(4))[0]
            self.head = json.loads(zlib.decompress(f.read(n)))
        self.base = 8 + n
        self.f = open(self.path, "rb")

    def read(self, at):
        self.f.seek(self.base + at[0])
        return zlib.decompress(self.f.read(at[1]))

    def colours(self):
        """[(quarter, [season][frame] -> colour)]."""
        raw = self.read(self.head["colours"])
        out, p = [], 0
        for _ in range(self.head["colours"][2]):
            q, n = raw[p], raw[p + 1]
            p += 2
            rows = []
            for _s in range(4):
                rows.append([tuple(raw[p + i * 3:p + i * 3 + 3]) for i in range(n)])
                p += n * 3
            out.append((q, rows))
        return out


class Tiles:
    """Walking rules and tile lookups for any map (continent, cave or room)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.solid = self.top = self.mat = self.hgt = self.zone = self.quarter = b""
        self.open = set()              # solid tiles that were cleared (brambles, boulders, gates)
        self.shut = set()              # free tiles that are blocked for now

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def is_solid(self, x, y):
        if not self.inside(x, y):
            return True
        if (x, y) in self.open:
            return False
        return bool(self.solid[y * self.w + x]) or (x, y) in self.shut

    def top_at(self, x, y):
        return self.top[y * self.w + x] if self.inside(x, y) else 0

    def mat_at(self, x, y):
        return self.mat[y * self.w + x] if self.inside(x, y) else WATER

    def is_water(self, x, y):
        return self.inside(x, y) and self.mat[y * self.w + x] == WATER and self.top[y * self.w + x] != BRIDGE

    def can_step(self, x, y, nx, ny, boat=False):
        """May someone go from one tile to its neighbour?"""
        if not self.inside(nx, ny):
            return False
        if boat:
            if self.is_water(nx, ny):
                return self.top_at(nx, ny) in (NONE, LILY)
            if not self.is_water(x, y):
                return False
            return not self.is_solid(nx, ny)          # going ashore
        if self.is_solid(nx, ny):
            return False
        if (nx, ny) in self.open or (x, y) in self.open:
            return True
        a, b = self.hgt[y * self.w + x], self.hgt[ny * self.w + nx]
        if a != b:
            return self.top_at(x, y) == STAIRS or self.top_at(nx, ny) == STAIRS
        return True

    def surface(self, x, y):
        t = self.top_at(x, y)
        if t == GRASS:
            return "tall"
        if t == BRIDGE:
            return "wood"
        if t == STAIRS:
            return "stone"
        return SURFACE.get(self.mat_at(x, y), "grass")

    def path(self, start, goal, limit=4000, blocked=(), near=False):
        """Shortest way as a list of tiles, or None. near: any tile next to the goal will do."""
        from collections import deque
        if start == goal:
            return []
        prev = {start: None}
        q = deque([start])
        while q and len(prev) < limit:
            x, y = q.popleft()
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                n = (x + dx, y + dy)
                if n in prev:
                    continue
                if n == goal and near:
                    out = []
                    c = (x, y)
                    while c != start:
                        out.append(c)
                        c = prev[c]
                    return out[::-1]
                if n in blocked or not self.can_step(x, y, *n):
                    continue
                prev[n] = (x, y)
                if n == goal:
                    out = [n]
                    c = (x, y)
                    while c != start:
                        out.append(c)
                        c = prev[c]
                    return out[::-1]
                q.append(n)
        return None


class ChunkMap(Tiles):
    """A painted map that is unpacked piece by piece around the camera."""

    def __init__(self, pack, head, colours):
        super().__init__(head["w"], head["h"])
        self.pack, self.head = pack, head
        self.name = head["name"]
        self.col = colours
        self.cs = head["chunk"]
        self.px = self.cs * TILE
        for k in ("solid", "top", "mat", "hgt", "zone", "quarter"):
            if k in head["layers"]:
                setattr(self, k, pack.read(head["layers"][k]))
        self.chunks = {tuple(int(v) for v in k.split(",")): at for k, at in head["chunks"].items()}
        self.live = {}                  # (cx, cy) -> [surface, colour ids, moving entries, palette tag]
        self.order = []
        self.season = [0, 0, 0, 0, 0]   # one season for each quarter
        self.frame = 0
        self.t = 0.0
        self.objects = {}               # chunk -> objects
        for o in head.get("objects", ()):
            self.objects.setdefault((o[1] // self.cs, o[2] // self.cs), []).append(o)
        self.at = {(o[1], o[2]): o for o in head.get("objects", ()) if o[4]}
        self.pals = {}

    def set_seasons(self, seasons):
        seasons = list(seasons)
        if seasons != self.season:
            self.season = seasons
            self.pals = {}

    def _palette(self, key):
        """(palette for frame 0, {index: 8 colours}) of a chunk in the present seasons."""
        p = self.pals.get(key)
        if p is None:
            ids = self.live[key][1]
            pal, move = [], []
            for i, c in enumerate(ids):
                q, rows = self.col[c]
                r = rows[self.season[q]]
                pal.append(r[0])
                if len(r) > 1:
                    move.append((i, r))
            pal += [(0, 0, 0)] * (256 - len(pal))
            p = self.pals[key] = (pal, move)
        return p

    def load(self, key):
        at = self.chunks.get(key)
        if at is None:
            return None
        e = self.live.get(key)
        if e is None:
            raw = self.pack.read(at)
            n = struct.unpack_from("<H", raw)[0]
            ids = struct.unpack_from("<%dH" % n, raw, 2)
            s = pygame.image.frombuffer(memoryview(raw)[2 + n * 2:], (self.px, self.px), "P")
            e = self.live[key] = [s, ids, None, raw]
            while len(self.order) >= KEEP:
                old = self.order.pop(0)
                self.live.pop(old, None)
                self.pals.pop(old, None)
        elif self.order and self.order[-1] == key:
            return self._tint(key, e)
        if key in self.order:
            self.order.remove(key)
        self.order.append(key)
        return self._tint(key, e)

    def _tint(self, key, e):
        tag = (tuple(self.season), self.frame)
        if e[2] != tag:
            pal, move = self._palette(key)
            if e[2] is None or e[2][0] != tag[0]:
                e[0].set_palette(pal)
            f = self.frame
            for i, r in move:
                e[0].set_palette_at(i, r[f])
            e[2] = tag
        return e[0]

    def update(self, dt):
        self.t += dt
        self.frame = int(self.t * WATER_FPS) % FRAMES

    def draw(self, surf, cx, cy, view=None):
        """cx, cy: map pixel at the upper left corner of the screen."""
        vw, vh = view or (SCREEN_W, SCREEN_H)
        px = self.px
        for j in range(cy // px, (cy + vh - 1) // px + 1):
            for i in range(cx // px, (cx + vw - 1) // px + 1):
                s = self.load((i, j))
                if s:
                    surf.blit(s, (i * px - cx, j * px - cy))

    def preload(self, cx, cy, dx, dy):
        """Unpack one chunk that will come into view soon."""
        px = self.px
        x = cx + SCREEN_W // 2 + dx * (SCREEN_W // 2 + 260)
        y = cy + SCREEN_H // 2 + dy * (SCREEN_H // 2 + 260)
        for ox, oy in ((0, 0), (-dy * 300, -dx * 300), (dy * 300, dx * 300)):
            k = ((x + ox) // px, (y + oy) // px)
            if k in self.chunks and k not in self.live:
                self.load(k)
                return

    def patch(self, surf, x, y, w, h, cx, cy):
        """Blit a piece of the ground again (grass in front of someone's feet)."""
        px = self.px
        for j in range(y // px, (y + h - 1) // px + 1):
            for i in range(x // px, (x + w - 1) // px + 1):
                e = self.live.get((i, j))
                if not e:
                    continue
                r = pygame.Rect(x - i * px, y - j * px, w, h).clip((0, 0, px, px))
                surf.blit(e[0], (i * px + r.x - cx, j * px + r.y - cy), r)

    def near(self, cx, cy, margin=1):
        """Objects of all chunks that may touch the screen."""
        px = self.px
        out = []
        for j in range((cy - 160) // px, (cy + SCREEN_H + 330) // px + 1):
            for i in range((cx - 480) // px, (cx + SCREEN_W + 64) // px + 1):
                out += self.objects.get((i, j), ())
        return out


# ---------------------------------------------------------------------------
class Things:
    """Sprites of buildings, trees and objects; offsets count from the lower left corner of the footprint."""

    def __init__(self):
        self.pack = None
        self.raw = {}
        self.cache = {}

    def open(self):
        if self.pack is None:
            self.pack = Pack("things.bin")
        return self.pack.head["s"]

    def info(self, key):
        """[block at, length, w, h, ox, oy, frames, colours, night?, extras]."""
        return self.open().get(key)

    def exists(self, key):
        return key in self.open()

    def _data(self, key):
        if key not in self.raw:
            self.raw[key] = self.pack.read(self.info(key))
        return self.raw[key]

    def palette(self, key, season, night):
        at = self.info(key)
        raw, n = self._data(key), at[7]
        step = 24 if at[8] else 12
        o = (12 if night and at[8] else 0) + season * 3
        return [(255, 0, 255)] + [tuple(raw[i * step + o:i * step + o + 3]) for i in range(n)] + [(0, 0, 0)] * (255 - n)

    def get(self, key, season=0, night=False, frame=0, sway=0):
        """(surface, ox, oy). sway: the crown leans that many pixels."""
        at = self.info(key)
        if at is None:
            return None
        w, h, ox, oy, nf, n, nt = at[2:9]
        night = bool(night and nt)
        frame %= nf
        k = (key, season, night, frame, sway)
        s = self.cache.get(k)
        if s is None:
            raw = self._data(key)
            p = n * (24 if nt else 12) + frame * w * h
            px = raw[p:p + w * h]
            if sway:
                rows = []
                for y in range(h):
                    d = int(round(sway * (1 - y / h) ** 1.4))
                    r = px[y * w:(y + 1) * w]
                    if d > 0:
                        r = b"\0" * d + r[:-d]
                    elif d < 0:
                        r = r[-d:] + b"\0" * -d
                    rows.append(r)
                px = b"".join(rows)
            s = pygame.image.frombuffer(px, (w, h), "P")
            s.set_palette(self.palette(key, season, night))
            s.set_colorkey(0)
            if len(self.cache) > 700:
                for q in list(self.cache)[:250]:
                    del self.cache[q]
            self.cache[k] = s
        return s, ox, oy


things = Things()
_world = None


def world():
    """The continent (opened once)."""
    global _world
    if _world is None:
        p = Pack("world.bin")
        _world = ChunkMap(p, p.head, p.colours())
    return _world


def map_picture(m):
    """The picture of the world map and a function that colours it for the present seasons."""
    w, h, scale = m.head["map"][:3]
    raw = m.pack.read(m.head["map"][3:5])
    n = struct.unpack_from("<H", raw)[0]
    ids = struct.unpack_from("<%dH" % n, raw, 2)
    s = pygame.image.frombuffer(memoryview(raw)[2 + n * 2:], (w, h), "P")

    def colour(seasons):
        s.set_palette(([m.col[c][1][seasons[m.col[c][0]]][0] for c in ids] + [(0, 0, 0)] * 256)[:256])
    s_ref = (s, raw)
    return s, scale, colour, s_ref
