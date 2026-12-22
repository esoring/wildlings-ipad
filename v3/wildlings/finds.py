"""Things that lie around: placed once from a fixed seed, plus fresh finds every day."""
import random

from . import clock, land, places
from .actors import Drop
from .data.region import PLACES

COMMON = {      # zone kind -> things one may find
    "meadow": ["Honey Drop", "Bond Orb", "Wheat", "Blushberry", "Soft Fluff", "Bright Feather", "Sunpetal Tea", "Bitter Nut", "Sourleaf"],
    "forest": ["Mushroom", "Wild Honey", "Bitter Nut", "Glow Moss", "Silk Thread", "Honey Drop", "Bond Orb", "Moonplum", "Amber"],
    "coast": ["Seashell", "Driftwood", "Sea Glass", "Kelp", "Sea Salt", "Bond Orb", "Message in a Bottle", "Star Sand", "Pearl"],
    "marsh": ["River Herb", "Sourleaf", "Mushroom", "Glow Moss", "Old Gear", "Honey Drop", "Sunpetal Tea"],
    "autumn": ["Pumpkin", "Amber", "Bitter Nut", "Iron Scrap", "Mushroom", "Glow Orb", "Honeycomb", "Silk Thread"],
    "desert": ["Desert Date", "Old Coin", "Crystal Splinter", "Smooth Stone", "Glow Orb", "Honeycomb", "Star Sand", "Amber"],
    "volcano": ["Volcano Ash", "Iron Scrap", "Crystal Splinter", "Pepperroot", "Smooth Stone", "Honeycomb", "Star Orb"],
    "snow": ["Snow Radish", "Crystal Splinter", "Soft Fluff", "Bright Feather", "Honeycomb", "Star Orb", "Gold Thread"],
    "cave": ["Smooth Stone", "Iron Scrap", "Crystal Splinter", "Glow Moss", "Old Gear", "Bond Orb", "Honey Drop"],
    "deep": ["Crystal Splinter", "Star Sand", "Gold Thread", "Old Gear", "Royal Honey", "Star Orb", "Dawn Bell", "Star Syrup"],
}
SPECIAL = ["Treasure Map", "Star Syrup", "Star Orb", "Waking Bell", "Breath Mint", "Old Coin", "Pearl", "Tuning Tonic", "Royal Honey", "Bond Treat", "Gold Lump", "Leaf Crystal", "Tide Crystal", "Moon Crystal", "Spark Crystal",
           "Ember Crystal", "Dusk Crystal", "Frost Crystal", "Sun Crystal", "Lullaby Orb", "Patience Orb", "Swift Orb", "Prism Orb", "Shining Star"]
KIND = {"allegro": "meadow", "strand": "coast", "murmurwood": "forest", "cantor": "forest", "legato": "coast", "andante": "meadow", "quaver": "forest", "highsong": "meadow", "mirewater": "marsh", "lull": "meadow",
        "siren": "coast", "southroad": "meadow", "russet": "autumn", "tacet": "desert", "crescendo": "volcano", "cinder": "meadow", "tremolo": "snow", "fermata": "coast", "palmsong": "coast", "refrain": "coast",
        "hermit": "coast", "driftglass": "coast"}
SHARDS = 30
_spots = None


def _good(m, reach, x, y):
    i = y * m.w + x
    return reach[i] and not m.solid[i] and m.top[i] in (land.NONE, land.GRASS, land.FLOWER) and m.mat[i] not in (land.ROAD, land.WATER)


def spots():
    """All fixed finds of the continent: {id: (x, y, item, hidden)}; the same in every game."""
    global _spots
    if _spots is not None:
        return _spots
    m = places.area("world").map
    reach = m.pack.read(m.head["layers"]["reach"])
    rng = random.Random(4711)
    out = {}
    used = set()

    def put(x, y, item, hidden):
        if (x, y) in used:
            return
        used.add((x, y))
        out["f%d,%d" % (x, y)] = (x, y, item, hidden)
    special = list(SPECIAL)
    rng.shuffle(special)
    # hidden groves have the best things
    seen = set()
    for n, (sx, sy, size) in enumerate(m.head["secrets"]):
        key = (sx // 6, sy // 6)
        if key in seen:
            continue
        seen.add(key)
        opts = [(sx + dx, sy + dy) for dx in range(-4, 5) for dy in range(-4, 5) if m.inside(sx + dx, sy + dy) and _good(m, reach, sx + dx, sy + dy)]
        rng.shuffle(opts)
        for k, (x, y) in enumerate(opts[:2]):
            put(x, y, special[(n * 2 + k) % len(special)] if k else "Song Shard", False)
    shards = sum(1 for v in out.values() if v[2] == "Song Shard")
    # the rest is spread over the land, chunk by chunk
    for cy in range(m.h // 16):
        for cx in range(m.w // 16):
            opts = []
            for _ in range(26):
                x, y = cx * 16 + rng.randrange(16), cy * 16 + rng.randrange(16)
                if _good(m, reach, x, y):
                    z = places.ZONE_KEYS[m.zone[y * m.w + x]]
                    if z in KIND:
                        opts.append((x, y, z))
            if len(opts) < 4:
                continue
            n = 1 if len(opts) < 12 else 2
            for i in range(n):
                x, y, z = opts[i]
                r = rng.random()
                if shards < SHARDS and r < 0.22:
                    shards += 1
                    put(x, y, "Song Shard", False)
                elif r < 0.42:
                    put(x, y, special[rng.randrange(len(special))], rng.random() < 0.6)
                else:
                    put(x, y, rng.choice(COMMON[KIND[z]]), rng.random() < 0.45)
    _spots = out
    return out


def near(ow):
    """Drops for the present map."""
    st = ow.state
    a = ow.area
    out = []
    if a.kind == "world":
        for id_, (x, y, item, hidden) in spots().items():
            if id_ not in st.taken:
                out.append(Drop(x, y, item, 1, id_, hidden))
        out += daily(st)
    elif a.kind == "cave" and a.name != "ferry":
        m = a.map
        rng = random.Random("%s:%d" % (a.name, 5))
        free = [(x, y) for y in range(m.h) for x in range(m.w) if not m.is_solid(x, y) and m.mat[y * m.w + x] not in (land.WATER, land.LAVA)]
        for i in range(3 if len(free) > 200 else 1):
            x, y = rng.choice(free)
            id_ = "c:%s:%d" % (a.name, i)
            if id_ not in st.taken:
                out.append(Drop(x, y, rng.choice(SPECIAL if i == 0 else COMMON["cave"]), 1, id_, i == 2))
        rng = random.Random("%s:%d" % (a.name, clock.day_number(st.clock)))
        for i in range(max(2, len(free) // 130)):
            x, y = rng.choice(free)
            id_ = "d%d:%s:%d" % (clock.day_number(st.clock), a.name, i)
            if id_ not in st.taken:
                out.append(Drop(x, y, rng.choice(COMMON["cave"]), 1, id_, False))
    return out


_bushes = None


def bushes():
    """[(x, y, kind)]: berry bushes near the roads."""
    global _bushes
    if _bushes is None:
        m = places.area("world").map
        reach = m.pack.read(m.head["layers"]["reach"])
        rng = random.Random(97)
        taken = {(v[0], v[1]) for v in spots().values()}
        out = []
        for cy in range(m.h // 13):
            for cx in range(m.w // 13):
                for _ in range(30):
                    x, y = cx * 13 + rng.randrange(1, 12), cy * 13 + rng.randrange(1, 12)
                    if not _good(m, reach, x, y) or m.top_at(x, y) == land.GRASS or (x, y) in taken:
                        continue
                    if any(m.is_solid(x + i, y + j) or m.mat_at(x + i, y + j) == land.ROAD for i in (-1, 0, 1) for j in (-1, 0, 1)):
                        continue
                    z = places.ZONE_KEYS[m.zone[y * m.w + x]]
                    if z not in KIND or rng.random() < 0.45:
                        break
                    k = {"forest": (0, 2, 4), "autumn": (2, 2, 4), "desert": (3, 3, 3), "volcano": (3, 3, 3), "snow": (0, 3, 2), "marsh": (0, 1, 2), "coast": (0, 1, 3), "meadow": (0, 1, 4)}[KIND[z]]
                    out.append((x, y, rng.choice(k)))
                    break
        _bushes = out
    return _bushes


_daily = {}


def daily(st):
    """Fresh ingredients and materials: every day at other places."""
    day = clock.day_number(st.clock)
    if _daily.get("day") != (day, st.seed):
        m = places.area("world").map
        reach = m.pack.read(m.head["layers"]["reach"])
        rng = random.Random("%d:%d" % (st.seed, day))
        rows = []
        tries = 0
        while len(rows) < 110 and tries < 2200:
            tries += 1
            x, y = rng.randrange(m.w), rng.randrange(m.h)
            if _good(m, reach, x, y):
                z = places.ZONE_KEYS[m.zone[y * m.w + x]]
                if z in KIND:
                    pool = [i for i in COMMON[KIND[z]] if places_kind(i)]
                    rows.append((x, y, rng.choice(pool), rng.choice((1, 1, 1, 2))))
        _daily.update(day=(day, st.seed), rows=rows)
        for t in [t for t in st.taken if t[0] == "d" and t[1].isdigit() and int(t[1:].split(":")[0]) < day]:
            st.taken.discard(t)
    return [Drop(x, y, item, n, "d%d:%d" % (day, i)) for i, (x, y, item, n) in enumerate(_daily["rows"]) if "d%d:%d" % (day, i) not in st.taken]


def places_kind(item):
    from .data.items import ITEMS
    return ITEMS[item]["kind"] in ("ingredient", "material")


def treasure(st, rng=random):
    n = st.stat("treasures")
    good = ["Sun Disc", "Dune Idol", "Tide Pearl", "Gold Lump", "Shining Star", "Star Syrup", "Aria Orb"]
    return good[n % len(good)], 1


def treasure_spot(st):
    m = places.area("world").map
    reach = m.pack.read(m.head["layers"]["reach"])
    rng = random.Random("%d:t%d" % (st.seed, st.stat("maps")))
    while True:
        x, y = rng.randrange(m.w), rng.randrange(m.h)
        if _good(m, reach, x, y) and places.ZONE_KEYS[m.zone[y * m.w + x]] in KIND:
            return [x, y]


__all__ = ["near", "spots", "daily", "treasure", "treasure_spot", "PLACES"]
