"""Bakes the continent into wildlings/assets/world.bin and all objects into things.bin (build time only).

    python tools/gen_world.py            everything (about a minute on four cores)
    python tools/gen_world.py --quick    keep the painted windows of the last run

world.bin: b"WLW1", length of the packed head, the zlib-packed head (JSON), then blocks.
A chunk is 16 x 16 tiles = 512 x 512 pixels, 8 bit. Its palette is a list of numbers into the shared colour table;
each colour there belongs to a quarter of the land (0-3, 4 = follows the calendar) and has one colour per season, or
eight per season if it moves.
"""
import hashlib
import json
import os
import pickle
import struct
import sys
import time
import zlib
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]

import numpy as np

import world_build as B
import world_paint as P

R = B.R
CH = R.CHUNK
CW, CHH = B.W // CH, B.H // CH
ASSETS = os.path.join(ROOT, "wildlings", "assets")
CACHE = os.path.join(ROOT, "build", "cache_world")
WIN = (4, 3)                    # chunks per window
MAP = 5                         # pixels per tile in the picture of the world map
_world = None


def digest(*names):
    h = hashlib.sha1()
    for n in names:
        h.update(open(os.path.join(ROOT, n), "rb").read())
    return h.hexdigest()[:12]


TILES = ("tools/world_build.py", "tools/world_terrain.py", "wildlings/data/region.py")


def world():
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "tiles_%s.pkl" % digest(*TILES))
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    w = B.World()
    P.prepare(w)
    w.tree_list = P.tree_list(w)
    pickle.dump(w, open(p, "wb"))
    return w


# ---------------------------------------------------------------------------
# ground
def reduce_codes(a, info):
    """At most 255 colours: rare ones give way to their nearest neighbour of the same kind."""
    vals, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    if len(vals) <= 255:
        return a
    key = {}
    for i, v in enumerate(vals):                           # equal colours first
        q, cols, an = info[int(v)]
        key.setdefault((q, tuple(cols), str(an) if an else ""), []).append(i)
    target = np.arange(len(vals))
    for g in key.values():
        for i in g[1:]:
            target[i] = g[0]
            cnt[g[0]] += cnt[i]
            cnt[i] = 0
    live = [i for i in range(len(vals)) if cnt[i]]
    feat = {i: np.array(info[int(vals[i])][1], float).ravel() for i in live}
    still = [i for i in live if info[int(vals[i])][2] is None]
    while len(live) > 255:
        still.sort(key=lambda i: cnt[i])
        i = still.pop(0)
        q = info[int(vals[i])][0]
        cand = [j for j in still if info[int(vals[j])][0] == q] or still
        j = min(cand, key=lambda j: float(((feat[i] - feat[j]) ** 2).sum()))
        target[target == i] = j
        cnt[j] += cnt[i]
        cnt[i] = 0
        live.remove(i)
    return vals[target[inv]].reshape(a.shape)


def cut(core, info, x0, y0):
    """Painted window -> [(chunk x, chunk y, [colour info], pixels)]."""
    out = []
    n = CH * P.A
    for j in range(core.shape[0] // n):
        for i in range(core.shape[1] // n):
            a = reduce_codes(core[j * n:(j + 1) * n, i * n:(i + 1) * n], info)
            vals, inv = np.unique(a, return_inverse=True)
            out.append((x0 + i, y0 + j, [info[int(v)] for v in vals], inv.reshape(a.shape).astype(np.uint8)))
    return out


def paint(job):
    """One window -> its chunks and small pictures for the map (all five quarters x four seasons)."""
    cx, cy = job
    x1, y1 = min(CW, cx + WIN[0]), min(CHH, cy + WIN[1])
    p = P.Painter(_world, (cx * CH, cy * CH, x1 * CH, y1 * CH))
    small = [box(p.rgb((s, s, s, s, s)), 4) for s in range(4)]        # 8 pixels per tile
    return cx, cy, cut(p.core(), p.C.info, cx, cy), small


def box(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a[:h * k, :w * k].reshape(h, k, w, k, 3).astype(np.uint16).mean((1, 3)).astype(np.uint8)


def windows(quick=False):
    """All painted windows, from the cache if nothing changed."""
    global _world
    _world = world()
    d = digest(*TILES, "tools/world_paint.py", "tools/flora_art.py", "tools/props_art.py", "tools/hd.py", "tools/things_hd.py")
    path = os.path.join(CACHE, "windows.pkl")
    if os.path.exists(path):
        old, data = pickle.load(open(path, "rb"))
        if old == d or quick:
            return data
    jobs = [(x, y) for y in range(0, CHH, WIN[1]) for x in range(0, CW, WIN[0])]
    t = time.time()
    data = []
    with get_context("fork").Pool(4) as pool:
        for k, r in enumerate(pool.imap_unordered(paint, jobs, chunksize=1)):
            data.append(r)
    print("  painted %d windows in %.0f s" % (len(jobs), time.time() - t), flush=True)
    pickle.dump((d, data), open(path, "wb"))
    return data


class Pack:
    """Blocks behind a JSON head."""

    def __init__(self, magic):
        self.magic, self.head, self.blob, self.colours, self.index = magic, {}, bytearray(), [], {}

    def add(self, raw):
        z = zlib.compress(raw, 9)
        self.blob += z
        return [len(self.blob) - len(z), len(z)]

    def colour(self, info):
        q, cols, an = info
        key = (q, tuple(cols)) if not an else (q, tuple(tuple(r) for r in an))
        if key not in self.index:
            self.index[key] = len(self.colours)
            self.colours.append((q, an or [[c] for c in cols]))
        return self.index[key]

    def chunk(self, info, a):
        ids = [self.colour(i) for i in info]
        return self.add(struct.pack("<H", len(ids)) + struct.pack("<%dH" % len(ids), *ids) + a.tobytes())

    def write(self, path):
        still = [i for i, c in enumerate(self.colours) if len(c[1][0]) == 1]
        raw = bytearray()
        for q, rows in self.colours:
            raw += bytes((q, len(rows[0])))
            for r in rows:
                for c in r:
                    raw += bytes(c)
        self.head["colours"] = self.add(bytes(raw)) + [len(self.colours)]
        h = zlib.compress(json.dumps(self.head, separators=(",", ":")).encode(), 9)
        with open(path, "wb") as f:
            f.write(self.magic + struct.pack("<I", len(h)) + h + self.blob)
        print("%s: %.2f MB, %d colours (%d moving)" % (os.path.basename(path), os.path.getsize(path) / 1e6, len(self.colours), len(self.colours) - len(still)))


# ---------------------------------------------------------------------------
# objects that are drawn as sprites
CAVE = {"rock": 0, "ash": 1, "sand": 2, "snow": 3}


def objects(w):
    """[(sprite key, x, y of the lower left tile, quarter, text)], doors, sprite keys."""
    out, doors, build = [], {}, []

    def quarter(x, y):
        return P.QUARTER.get(int(w.under[min(B.H - 1, max(0, y)), min(B.W - 1, max(0, x))]), 4)

    def house(place, kind, bid, style, x, y, k):
        bw, bh = R.SIZES[kind]
        if kind == "cave":
            key = "cave:%d" % CAVE.get(style, 0)
        elif kind in ("bigtree", "dolmen", "shipwreck"):
            key = kind + ":0"
        else:
            key = "%s:%s:%d" % (kind, style, k % 4 if kind == "house" else 0)
        out.append([key, x, y + bh - 1, quarter(x + bw // 2, y + bh - 1), None])
        build.append([place, bid, kind, style, x, y, bw, bh])
    for key, p in R.PLACES.items():
        ox, oy = p["o"]
        for k, (x, y, kind, bid, st) in enumerate(p["b"]):
            house(key, kind, bid, st, ox + x, oy + y, k + len(key))
        for x, y, bid in p.get("caves", []):
            house(key, "cave", bid, "snow" if key == "cadenza" else "rock", ox + x, oy + y, 0)
        for d in p.get("decor", []):
            kind, x, y, var = d[0], ox + d[1], oy + d[2], d[3] if len(d) > 3 else 0
            if kind == "rail":
                continue
            out.append(["%s:%d" % (kind, var), x, y, quarter(x, y), d[4] if len(d) > 4 else None])
        for x, y, text in p.get("signs", []):
            out.append(["sign:0", ox + x, oy + y, quarter(ox + x, oy + y), text])
    for key, (kind, x, y, st, sign) in R.LONE.items():
        house("wild", kind, key, st, x, y, 0)
        if sign:
            dx, dy = R.door_of(kind, x, y)
            out.append(["sign:0", dx + 2, dy + 1, quarter(dx, dy), sign])
    for kind, x, y, var, dyn in w.tree_list:
        if dyn:
            out.append(["tree:%s:%d" % (kind, var), x, y, quarter(x, y), None])
    for y, x in zip(*np.where((w.top == B.BRAMBLE) | (w.top == B.BOULDER))):
        b = int(w.biome[y, x])
        kind = "bramble" if w.top[y, x] == B.BRAMBLE else "boulder"
        var = {P.SNOW: 1, P.DESERT: 2 if kind == "bramble" else 1, P.ASH: 2}.get(b, 0) if kind == "bramble" else {P.DESERT: 1, P.ASH: 2}.get(b, 0)
        out.append(["%s:%d" % (kind, var), int(x), int(y), quarter(x, y), None])
    for (pl, bid), (x, y) in w.doors.items():
        doors["%d,%d" % (x, y)] = [pl, bid]
    out.sort(key=lambda o: (o[2], o[1]))
    return out, doors, build


# extra sprites that scripts, quests and caves use
EXTRA = ["orb:0", "chest:0", "chest:0", "mute:0", "machine:0", "gate:0", "pot:0", "nest:0", "trough:0", "tripod:0", "parcel:0",
         "note:0", "buoy:0", "goal:0", "ice:0", "pedestal:0", "maypole:0", "torch:0", "lamp:0", "crates:0", "barrels:0",
         "campfire:0", "tent:0", "planter:0", "poster:0", "bench:0", "stall:0", "stall:1", "stall:2", "statue:0", "statue:1",
         "pillar:0", "pillar:1", "signpost:0", "lantern:0", "workbench:0", "scarecrow:0", "logs:0", "haystack:0"] + \
        ["%s:%d" % (k, v) for k, n in (("bramble", 3), ("boulder", 3), ("crystal", 3), ("berry", 5), ("flagpole", 2), ("pumpkin", 2),
                                       ("banner", 3), ("snowman", 2), ("cave", 4), ("boat", 2)) for v in range(n)] + \
        ["tree:%s:%d" % (k, v) for k in ("oak", "birch", "maple", "cherry", "pine", "willow", "palm", "cactus", "dead") for v in range(4)]


def merge(frames):
    """Frames with their own colour lists and crops -> one crop, one list."""
    x0 = min(o[0] for _, _, o in frames)
    y0 = min(o[1] for _, _, o in frames)
    x1 = max(o[0] + a.shape[1] for a, _, o in frames)
    y1 = max(o[1] + a.shape[0] for a, _, o in frames)
    table, index, out = [], {}, []
    for a, tab, (ox, oy) in frames:
        lut = np.zeros(256, np.uint8)
        for i, t in enumerate(tab):
            t = (tuple(tuple(c) for c in t[0]), tuple(tuple(c) for c in t[1]))
            if t not in index:
                index[t] = len(index) + 1
                table.append(t)
            lut[i + 1] = index[t]
        b = np.zeros((y1 - y0, x1 - x0), np.uint8)
        b[oy - y0:oy - y0 + a.shape[0], ox - x0:ox - x0 + a.shape[1]] = lut[a]
        out.append(b)
    if len(table) > 255:
        raise ValueError("too many colours")
    return out, table, (x0, y0)


def sprite(key):
    """All frames of one object; offsets count from the lower left corner of its footprint."""
    import buildings_hd
    import flora_art
    import things_hd
    p = key.split(":")
    info = {}
    if p[0] == "tree":
        a, pal, off = flora_art.tree_set(p[1], int(p[2]))
        frames = [(a, [(c, c) for c in pal], (off[0] + 16, off[1] - 5))]
    elif p[0] == "blades":
        frames = []
        for f in range(12):
            c = buildings_hd.blades(f, 12)
            a, tab, (x0, y0) = things_hd.pack(lambda s, dry: c)
            frames.append((a, tab, (x0 - 68, y0 - 68)))
    elif p[0] in buildings_hd.KINDS:
        a, tab, (ox, oy), info = buildings_hd.build(p[0], p[1], int(p[2])).finish()
        h = R.SIZES[p[0]][1] * 32
        frames = [(a, tab, (ox, oy - h))]
        info["lights"] = [(x, y - h, r) for x, y, r in info["lights"]]
        info["smoke"] = [(x, y - h) for x, y in info["smoke"]]
        for k in ("clock", "blades", "steam"):
            if k in info:
                info[k] = [(x, y - h, r) for x, y, r in info[k]]
    else:
        v = int(p[1])
        frames = [things_hd.thing(p[0], v, f) for f in range(things_hd.SPEC[p[0]][2])]
        if p[0] in things_hd.LIGHTS:
            dx, dy, r = things_hd.LIGHTS[p[0]]
            info["lights"] = [(things_hd.SPEC[p[0]][0] * 16 + dx, dy, r)]
        info["w"] = things_hd.SPEC[p[0]][0]
    f, table, off = merge(frames)
    night = any(a != b for a, b in table)
    raw = bytearray()
    for a, b in table:
        for c in (a + b) if night else a:
            raw += bytes(c)
    for a in f:
        raw += a.tobytes()
    return key, bytes(raw), [f[0].shape[1], f[0].shape[0], off[0], off[1], len(f), len(table), int(night), info]


def all_things():
    """Every sprite the game can show: from the land, the caves and rooms, and all furniture one can own."""
    import struct
    import zlib
    import furniture_hd
    from wildlings.data.caves import CAVES
    from wildlings.data.rooms import ROOMS
    with open(os.path.join(ASSETS, "world.bin"), "rb") as f:
        f.read(4)
        head = json.loads(zlib.decompress(f.read(struct.unpack("<I", f.read(4))[0])))
    keys = [o[0] for o in head["objects"]] + EXTRA + ["blades:0"]
    keys += [t[0] for c in CAVES.values() for t in c.get("things", ())]
    keys += [t[0] for r in ROOMS.values() for t in r["f"] + r["w"]]
    keys += ["%s:%d" % (k, v) for k, sp in furniture_hd.SPEC.items() for v in range(sp[3])]
    return keys


def things(keys):
    p = Pack(b"WLT1")
    p.head["s"] = {}
    with get_context("fork").Pool(4) as pool:
        for key, raw, meta in pool.imap(sprite, sorted(set(keys)), chunksize=4):
            p.head["s"][key] = p.add(raw) + meta
    p.write(os.path.join(ASSETS, "things.bin"))


# ---------------------------------------------------------------------------
# picture of the world map
def map_image(data):
    """One 8-bit picture whose palette knows all four seasons; every quarter has its own colours."""
    n = CH * 8
    full = [np.zeros((B.H * 8, B.W * 8, 3), np.uint8) for _ in range(4)]
    for cx, cy, _, small in data:
        for s in range(4):
            a = small[s]
            full[s][cy * n:cy * n + a.shape[0], cx * n:cx * n + a.shape[1]] = a
    from PIL import Image
    size = (B.W * MAP, B.H * MAP)
    im = np.concatenate([np.asarray(Image.fromarray(f).resize(size, Image.BOX)) for f in full], 2).astype(np.float32)
    q = np.zeros((B.H, B.W), np.uint8)
    for m, v in P.QUARTER.items():
        q[_world.under == m] = v
    q[(_world.mat == B.WATER)] = 5
    q = np.repeat(np.repeat(q, MAP, 0), MAP, 1)
    share = {0: 42, 1: 42, 2: 42, 3: 34, 4: 62, 5: 24}
    out = np.zeros(q.shape, np.uint8)
    pal = []
    rng = np.random.default_rng(3)
    for k, n in share.items():
        m = q == k
        v = im[m]
        if not len(v):
            continue
        sub = v[rng.integers(0, len(v), min(len(v), 24000))]
        c = sub[rng.integers(0, len(sub), n)].copy()
        for it in range(14):                               # k-means in the space of all four seasons
            d = ((sub[:, None, :] - c[None, :, :]) ** 2).sum(2)
            a = d.argmin(1)
            for j in range(n):
                w = a == j
                if w.any():
                    c[j] = sub[w].mean(0)
                else:
                    c[j] = sub[d.min(1).argmax()]
        best = np.concatenate([((v[i:i + 40000, None, :] - c[None]) ** 2).sum(2).argmin(1) for i in range(0, len(v), 40000)])
        out[m] = best + len(pal) + 1
        for j in range(n):
            col = np.clip(c[j], 0, 255).astype(int).reshape(4, 3)
            pal.append((4 if k == 5 else k, [tuple(int(t) for t in r) for r in col], None))
    return out, pal


def layer(a):
    return a.astype(np.uint8).tobytes()


def bake(quick=False):
    os.makedirs(ASSETS, exist_ok=True)
    data = windows(quick)
    w = _world
    p = Pack(b"WLW1")
    objs, doors, build = objects(w)
    chunks = {}
    for cx, cy, cs, _ in data:
        for i, j, info, a in cs:
            chunks["%d,%d" % (i, j)] = p.chunk(info, a)
    m, pal = map_image(data)
    q = np.zeros((B.H, B.W), np.uint8)
    for k, v in P.QUARTER.items():
        q[w.under == k] = v
    p.head.update(
        name="world", w=B.W, h=B.H, chunk=CH, chunks=chunks, objects=objs, doors=doors, buildings=build, start=list(w.start),
        secrets=[list(map(int, s)) for s in w.secrets], map=[m.shape[1], m.shape[0], MAP] + p.chunk([pal[0]] + pal, m),
        layers={"solid": p.add(layer(w.solid())), "top": p.add(layer(w.top)), "mat": p.add(layer(w.mat)), "hgt": p.add(layer(w.hgt)),
                "zone": p.add(layer(w.zone)), "quarter": p.add(layer(q)), "reach": p.add(layer(w.reach))})
    p.write(os.path.join(ASSETS, "world.bin"))
    print("  %d objects, %d doors, %d secrets" % (len(objs), len(doors), len(w.secrets)))
    things(all_things())


if __name__ == "__main__":
    t = time.time()
    if "--things" in sys.argv:
        things(all_things())
    else:
        bake("--quick" in sys.argv)
    print("%.0f s" % (time.time() - t))
