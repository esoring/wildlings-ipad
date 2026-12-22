"""Maps of the game: the continent, caves, rooms and the endless Undersong, with their doors, exits, names and facts.

A spot is written as text: "prelude:17,14" (tile of a town), "world:50,63", "prelude/home:3,5" (tile of a room, as in
data/rooms.py), "echo_hollow:24,8" (tile of a cave) or "@prelude/home" (in front of a door).
"""
import functools
import random

from . import clock, land
from .data.caves import CAVES
from .data.region import LONE, PLACES, TOWN_ZONE, ZONES, ZONE_KEYS
from .data.rooms import ROOMS
from .settings import OPPOSITE

DOOR_TO = {}                 # door on the continent -> (map, exit)
for _n, _c in CAVES.items():
    for _k, _e in _c.get("exits", {}).items():
        if _e[3] == "world":
            DOOR_TO[_e[4]] = (_n, _k)
HATCHES = {                  # stairs inside rooms that lead into dungeons: room -> (tile of the room, direction, map, exit)
    "chorus/foundation": ((16, 10), "up", "quiet_house", "south"),
    "canticle/temple": ((12, 7), "up", "underhall", "south"),
    "cadenza/castle": ((25, 5), "up", "roof", "south"),
}
TOWN_BACKDROP = {"prelude": "meadow", "ariamere": "coast", "cadenza": "cityw", "rondo": "autumn", "meadowsong": "meadow", "chorus": "city", "embersong": "city", "canticle": "desert"}
ROOM_NAMES = {
    "home": "Uncle Basil's House", "map_house": "Quill & Daughter", "lab": "Professor Linden's Laboratory", "mill": "The Old Mill", "haven": "Haven", "shop": "Shop",
    "conservatory": "Ariamere Conservatory", "tide_hall": "Tide Hall", "cafe": "Cafe", "castle": "Castle Cadenza", "frost_hall": "Frost Hall", "observatory": "Observatory",
    "iron_hall": "Iron Hall", "museum": "Museum of Made Things", "clocktower": "Clock Tower", "meadow_hall": "Meadow Hall", "homestead": "Your Homestead", "arena": "Chorus Cup Arena",
    "foundation": "Sordine Foundation", "spark_hall": "Spark Hall", "warehouse": "Harbour Warehouse", "lighthouse": "Lighthouse", "bathhouse": "The Steaming Kettle",
    "ember_hall": "Ember Hall", "temple": "Temple of Canticle", "dune_hall": "Dune Hall", "scholar_tent": "Scholars' Tent", "crossroads_inn": "Crossroads Inn", "herbalist": "Odette's Hut",
    "ranger_lodge": "Ranger Lodge", "beekeeper": "The Beekeeper", "hermit": "The Hermit", "old_cantor": "Old Cantor", "shipwreck": "The Shipwreck", "fishing_hut": "Fishing Hut",
}
_inner = None
_maps = {}
_areas = {}


def inner():
    global _inner
    if _inner is None:
        p = land.Pack("inner.bin")
        _inner = (p, p.head["maps"], p.colours())
    return _inner


def _open(name):
    m = _maps.pop(name, None)
    if m is None:
        p, maps, col = inner()
        m = land.ChunkMap(p, maps[name], col)
    _maps[name] = m
    while len(_maps) > 4:
        _maps.pop(next(iter(_maps)))
    return m


class Area:
    """One map with its facts."""

    def __init__(self, name):
        self.name = name
        self.room = self.cave = None
        self.texts = {}
        self.off = (0, 0)
        self.outdoor = False
        self.depth = 0
        if name == "world":
            self.kind = "world"
            self.map = land.world()
            self.view = (0, 0, self.map.w, self.map.h)
            self.doors = {tuple(int(v) for v in k.split(",")): tuple(d) for k, d in self.map.head["doors"].items()}
            self.outdoor = True
            self.exits = {}
        elif name.startswith("undersong"):
            self.kind = "deep"
            self.cave = CAVES["undersong"]
            self.depth = int(name.split(":")[1]) if ":" in name else 1
            self.map = Deep(self.depth, int(name.split(":")[2]) if name.count(":") > 1 else 0)
            self.view = (0, 0, self.map.w, self.map.h)
            self.doors, self.exits = {}, {}
        elif name in CAVES:
            self.kind = "cave"
            self.cave = CAVES[name]
            self.map = _open(name)
            self.view = tuple(self.map.head["view"])
            self.doors = {}
            self.exits = self.cave["exits"]
            self.outdoor = bool(self.cave.get("outdoor"))
        else:
            self.kind = "room"
            p, i = name.split("/")
            self.room = ROOMS[(p, i)]
            self.map = _open(name)
            self.view = tuple(self.map.head["view"])
            self.off = self.view[:2]
            self.texts = {tuple(int(v) for v in k.split(",")): t for k, t in self.map.head["texts"].items()}
            self.doors, self.exits = {}, {}
        for o in self.map.head.get("objects", ()):
            if o[4]:
                self.texts[(o[1], o[2])] = o[4]

    # ---------------------------------------------------------------- facts
    @property
    def place(self):
        """Town or "wild" for rooms, else the name."""
        return self.name.split("/")[0]

    def zone(self, x, y):
        """Key of the zone or town a tile of the continent belongs to; caves and rooms give their own name."""
        if self.kind == "world":
            m = self.map
            return ZONE_KEYS[m.zone[y * m.w + x]] if m.inside(x, y) else "sea"
        return self.cave_key if self.cave else self.name

    @property
    def cave_key(self):
        return "undersong" if self.kind == "deep" else self.name

    def title(self, x=0, y=0):
        if self.kind == "world":
            return zone_name(self.zone(x, y))
        if self.kind == "deep":
            return "The Undersong, depth %d" % self.depth
        if self.cave:
            return self.cave["name"]
        p, i = self.name.split("/")
        if i in ("haven", "shop", "cafe"):
            return "%s, %s" % (ROOM_NAMES[i], PLACES[p]["name"])
        return ROOM_NAMES.get(i, "")

    def music(self, x, y):
        if self.kind == "world":
            z = self.zone(x, y)
            return TOWN_ZONE[z][0] if z in PLACES else ZONES[z][2]
        if self.cave:
            return self.cave["music"]
        return self.room["music"]

    def climate(self, x, y):
        if self.kind == "world":
            z = self.zone(x, y)
            return TOWN_ZONE[z][2] if z in PLACES else ZONES[z][4]
        return "snow" if self.name == "summit" else "none"

    def quarter(self, x, y):
        m = self.map
        return m.quarter[y * m.w + x] if m.quarter and m.inside(x, y) else 4

    def level(self, x, y):
        if self.kind == "world":
            z = self.zone(x, y)
            return ZONES[z][5] if z in ZONES else 8
        if self.kind == "deep":
            return 28 + self.depth
        return self.cave["level"] if self.cave else 8

    def backdrop(self, x, y, seasons):
        """Battle background that fits a tile."""
        if self.kind == "world":
            z = self.zone(x, y)
            s = seasons[self.quarter(x, y)]
            if z in PLACES:
                b = TOWN_BACKDROP[z]
                if b == "city" and s == 3:
                    b = "cityw"
            else:
                b = ZONES[z][3]
                mat = self.map.mat_at(x, y)
                if b in ("coast", "meadow") and mat not in (land.BEACH, land.WATER) and b == "coast" and not self._shore(x, y):
                    b = "meadow"
            if b in ("meadow", "forest"):
                return "%s%d" % (b, s)
            if b == "autumn":
                return "autumn" if s == 2 else "meadow%d" % s
            return b
        if self.cave:
            return {"ferry": "sea"}.get(self.name, self.cave["backdrop"])
        if self.name in ("chorus/arena", "ariamere/conservatory", "cadenza/castle"):
            return "stage"
        return "stage" if "court" in self.room else "hush" if self.name == "chorus/foundation" else "ruins" if self.name == "canticle/temple" else "stage"

    def _shore(self, x, y):
        m = self.map
        return any(m.mat_at(x + dx, y + dy) in (land.WATER, land.BEACH) for dx in (-5, 0, 5) for dy in (-5, 0, 5))

    # ---------------------------------------------------------------- ways out
    def leave(self, x, y, d):
        """Where one gets by walking in direction d from a tile, or None: (map, x, y, facing)."""
        if self.kind == "world":
            return None
        if self.kind == "room":
            ex, ey, w = self.map.head["exit"]
            if d == "down" and y == ey and ex <= x < ex + w:
                return front_of(self.name) + ("down",)
            h = HATCHES.get(self.name)
            if h and d == h[1] and abs(x - self.off[0] - h[0][0]) <= 1 and y - self.off[1] == h[0][1]:
                e = CAVES[h[2]]["exits"][h[3]]
                return (h[2], e[0], e[1], e[2])
            return None
        for k, (ex, ey, f, target, at) in self.exits.items():
            if target is None or d != OPPOSITE[f] or y != ey or abs(x - ex) > 1:
                continue
            if target == "world":
                return front_of("%s/%s" % at) + ("down",)
            if target == "room":
                n = "%s/%s" % at
                h = HATCHES[n]
                a = area(n)
                return (n, h[0][0] + a.off[0], h[0][1] + a.off[1], "down")
            if target == "undersong":
                return ("undersong", 0, 0, "down")
            e = CAVES[target]["exits"][at]
            return (target, e[0], e[1], e[2])
        return None

    def enter(self, x, y):
        """Door of the continent on this tile -> (map, x, y, facing, door id) or None."""
        d = self.doors.get((x, y))
        if d is None:
            return None
        if d in DOOR_TO:
            n, k = DOOR_TO[d]
            e = CAVES[n]["exits"][k]
            return (n, e[0], e[1], e[2], d)
        n = "%s/%s" % d
        ex, ey, w = inner()[1][n]["exit"]
        return (n, ex + (w - 1) // 2, ey, "up", d)

    def cell(self, x, y):
        """Tile of a room or town as written in the data -> tile of the map."""
        return x + self.off[0], y + self.off[1]


def area(name):
    a = _areas.get(name)
    if a is None or (name != "world" and a.map is not _maps.get(name) and a.kind != "deep"):
        a = Area(name)
        if a.kind == "deep":
            return a
        _areas[name] = a
        if len(_areas) > 6:
            for k in [k for k in _areas if k not in ("world", name)][:2]:
                del _areas[k]
    return a


def door_tile(name):
    """Tile of the door of a room or cave on the continent."""
    p, i = name.split("/")
    for k, d in land.world().head["doors"].items():
        if d[0] == p and d[1] == i:
            x, y = k.split(",")
            return int(x), int(y)
    raise KeyError(name)


def front_of(name):
    x, y = door_tile(name)
    return ("world", x, y + 1)


def outside(name, x=0, y=0):
    """Where a map lies on the continent (for the world map): tile of the continent."""
    seen = 0
    while name != "world" and seen < 6:
        seen += 1
        if name.startswith("undersong"):
            name = "vault"
        if name == "ferry":
            return (28, 74)
        if name in CAVES:
            for e in CAVES[name]["exits"].values():
                if e[3] == "world":
                    return front_of("%s/%s" % e[4])[1:]
            for e in CAVES[name]["exits"].values():
                if e[3] == "room":
                    return front_of("%s/%s" % e[4])[1:]
                if e[3] in CAVES and e[3] != name:
                    name = e[3]
                    break
        else:
            return front_of(name)[1:]
    return (x, y)


def spot(s):
    """Text -> (map, x, y)."""
    if not isinstance(s, str):
        return s
    if s[0] == "@":
        return front_of(s[1:])
    n, xy = s.rsplit(":", 1)              # floors of the Undersong have colons in their names
    x, y = (int(v) for v in xy.split(","))
    if n in PLACES:
        o = PLACES[n]["o"]
        return "world", o[0] + x, o[1] + y
    if "/" in n:
        v = inner()[1][n]["view"]
        return n, x + v[0], y + v[1]
    return n, x, y


def zone_name(z):
    return ZONES[z][0] if z in ZONES else PLACES[z]["name"] if z in PLACES else CAVES[z]["name"] if z in CAVES else ROOM_NAMES.get(z.split("/")[-1], z)


def name_isle(n=None):
    """The island on which Ottilie left the name free bears the one the player chose."""
    ZONES["driftglass"] = (n or "The Nameless Isle",) + ZONES["driftglass"][1:]


def town_center(p):
    o, f = PLACES[p]["o"], PLACES[p]["fly"]
    return o[0] + f[0], o[1] + f[1]


# ---------------------------------------------------------------- the year walks around the land like a round
def seasons(st):
    """Season of each quarter: west, south, east, north, and the calendar."""
    c = clock.season(st.clock)
    out = [c, (c + 1) % 4, (c + 2) % 4, 3, c]
    if st.has("harp_ready") and st.counters.get("harp", -1) >= 0:
        out = [st.counters["harp"]] * 3 + [3, st.counters["harp"]]
    if st.has("west_frozen") and not st.has("west_free"):
        out[0] = 3
    return out


# ---------------------------------------------------------------- the endless Undersong
class Deep(land.ChunkMap):
    """A floor of the Undersong: painted pieces of 16 x 16 tiles put together in a new way every time."""

    def __init__(self, depth, seed):
        pack, maps, col = inner()
        src = maps["undersong"]
        rng = random.Random("%d:%d" % (seed, depth))
        self.rng = rng
        gw, gh = (3, 2) if depth < 4 else (3, 3) if depth < 12 else (4, 3)
        layers = {k: pack.read(src["layers"][k]) for k in ("solid", "top", "mat", "quarter")}
        W = src["w"]
        # which rooms exist and how they are joined
        cells = [(0, rng.randrange(gh))]
        links = set()
        want = min(gw * gh, 4 + depth // 3)
        while len(cells) < want:
            c = rng.choice(cells)
            n = rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            q = (c[0] + n[0], c[1] + n[1])
            if 0 <= q[0] < gw and 0 <= q[1] < gh:
                if q not in cells:
                    cells.append(q)
                    links.add(frozenset((c, q)))
                elif rng.random() < 0.15:
                    links.add(frozenset((c, q)))
        head = dict(name="undersong", w=gw * 16, h=gh * 16, chunk=16, layers={}, chunks={}, objects=[], view=[0, 0, gw * 16, gh * 16], exit=None)
        solid, top, mat = (bytearray(b"\1" * (gw * gh * 256)), bytearray(gw * gh * 256), bytearray(bytes([land.VOID]) * (gw * gh * 256)))
        w = gw * 16
        pieces = list(range(10))
        rng.shuffle(pieces)
        for i, (cx, cy) in enumerate(cells):
            p = pieces[i % 10]
            px, py = p % 5, p // 5
            head["chunks"]["%d,%d" % (cx, cy)] = src["chunks"]["%d,%d" % (px, py)]
            for y in range(16):
                a = (py * 16 + y) * W + px * 16
                b = (cy * 16 + y) * w + cx * 16
                solid[b:b + 16] = layers["solid"][a:a + 16]
                top[b:b + 16] = layers["top"][a:a + 16]
                mat[b:b + 16] = layers["mat"][a:a + 16]
        super().__init__(pack, head, col)
        self.solid, self.top, self.mat = bytes(solid), bytes(top), bytes(mat)
        self.hgt = bytes(gw * gh * 256)
        self.quarter = bytes([4]) * (gw * gh * 256)
        self.cells, self.links = cells, links
        self.start = cells[0]
        # the farthest room holds the way down
        dist = {cells[0]: 0}
        todo = [cells[0]]
        while todo:
            c = todo.pop(0)
            for l in links:
                if c in l:
                    q = next(iter(l - {c}))
                    if q not in dist:
                        dist[q] = dist[c] + 1
                        todo.append(q)
        self.goal = max(cells, key=lambda c: dist[c])
        # closed openings
        for (cx, cy) in cells:
            x, y = cx * 16, cy * 16
            for d, (dx, dy) in (("left", (-1, 0)), ("right", (1, 0)), ("up", (0, -1)), ("down", (0, 1))):
                if frozenset(((cx, cy), (cx + dx, cy + dy))) in links:
                    continue
                if dy:
                    tiles = [(x + i, y + (0 if dy < 0 else 15)) for i in range(16)]
                else:
                    tiles = [(x + (0 if dx < 0 else 15), y + i) for i in range(16)]
                free = [t for t in tiles if not self.solid[t[1] * w + t[0]]]
                if not free:
                    continue
                self.shut.update(free)
                if dy:
                    head["objects"].append(["crystalgate:%d" % rng.randrange(2) if len(free) > 1 else "crystalgate2:0", min(f[0] for f in free), free[0][1], 4, None])
                else:
                    for f in free:
                        head["objects"].append(["crystalgate2:0", f[0], f[1], 4, None])
        self.objects = {}
        for o in head["objects"]:
            self.objects.setdefault((o[1] // 16, o[2] // 16), []).append(o)
        self.tone = (depth // 5) % 4

    def free_in(self, cell, rng, avoid=()):
        """A free tile near the middle of a room."""
        x0, y0 = cell[0] * 16, cell[1] * 16
        opts = [(x0 + i, y0 + j) for j in range(3, 13) for i in range(3, 13)
                if not self.is_solid(x0 + i, y0 + j) and (x0 + i, y0 + j) not in avoid and sum(not self.is_solid(x0 + i + a, y0 + j + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3]
        return rng.choice(opts)


@functools.lru_cache(1)
def _cells():
    """Which cells of the map's clouds (8 x 8 tiles, state.FOG_W x FOG_H) hold any land."""
    w, sea = land.world(), bytes([land.WATER])
    return [any(w.mat[y * w.w + x: y * w.w + x + 8].strip(sea) for y in range(j, j + 8)) for j in range(0, w.h, 8) for x in range(0, w.w, 8)]


def known(st):
    """How much of the land the player has uncovered, in percent."""
    a = _cells()
    return 100 * sum(b for b, dry in zip(st.fog_bits(), a) if dry) // sum(a)
