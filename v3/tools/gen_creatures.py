"""Bake all Wildlings into wildlings/assets/creatures.bin (build time only).

  python tools/gen_creatures.py [names or numbers ...] [--force]

Every animation frame is drawn from scratch, so movements are smooth. Unchanged species come from a cache.
Pack: b"WLC1", u32 length + zlib(json index), then bz2 blocks. A block holds palette indexes of all its frames.
"""
import bz2
import hashlib
import json
import os
import struct
import sys
import time
import zlib
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import creature_hd as CH_                      # noqa: E402
import creature_poses as CP                    # noqa: E402
from wildlings.data.species import SPECIES     # noqa: E402

BIG, SMALL = 3.5, 1.2
OUT = os.path.join(os.path.dirname(HERE), "wildlings", "assets", "creatures.bin")
CACHE = os.path.join(os.path.dirname(HERE), "build", "cache_creatures")
SRC = b"".join(open(os.path.join(HERE, f), "rb").read() for f in ("hd.py", "creature_hd.py", "creature_plans.py", "creature_poses.py"))
# block -> (scale, [(animation, frame)])
BLOCKS = {
    "idle": (BIG, [("idle", i) for i in range(12)] + [("blink", i) for i in (5, 6, 7)]),
    "attack": (BIG, [("attack", i) for i in range(8)]), "special": (BIG, [("special", i) for i in range(8)]),
    "hurt": (BIG, [("hurt", i) for i in range(3)]), "sleep": (BIG, [("sleep", i) for i in range(6)]), "happy": (BIG, [("happy", i) for i in range(8)]),
    "mini": (SMALL, [("idle", i) for i in (0, 3, 6, 9)] + [("walk", i) for i in range(8)] + [("sleep", i) for i in (1, 4)] + [("happy", i) for i in (0, 1, 2, 3)]),
}


def key_of(name):
    s = SPECIES[name]
    return hashlib.sha1(SRC + repr((name, s["num"], sorted(s["look"].items()), BIG, SMALL, sorted(BLOCKS.items()), 3)).encode()).hexdigest()[:20]


def bake(name):
    path = os.path.join(CACHE, "%s_%s.bin" % (name, key_of(name)))
    if os.path.exists(path):
        return name, path, 0.0
    t0 = time.time()
    sp = SPECIES[name]
    L = sp["look"]
    RL, tint = CP.rare_look(sp["num"], L)
    poses = {(a, i): p for a, i, p in CP.frames(L)}
    colours = {}                                   # name -> (normal, rare)
    drawn = {}
    meta = {}
    for bn, (S, fr) in BLOCKS.items():
        codes = []
        for f in fr:
            cv, A = CP.draw(name, L, poses[f], S)
            c, tab = cv.render()
            rare, _ = CP.draw(name, RL, poses[f], S, tint, dry=True)
            names = {}
            for k, (nm, rgb) in tab.items():
                nm2, rgb2 = rare.colour(k)
                assert nm2 == nm, (name, f, nm, nm2)
                colours.setdefault((nm.split(".")[0], rgb, rgb2), len(colours) + 1)
                names[k] = colours[(nm.split(".")[0], rgb, rgb2)]
            codes.append((c, names))
            if f == ("idle", 0) and S == BIG:
                meta["head"] = [round(v / S, 1) for v in A["head_px"]]
                meta["mouth"] = [round(v / S, 1) for v in A["mouth_px"]]
                meta["float"] = int(A["float"])
        drawn[bn] = codes
    # merge equal colours
    pal, index = [], {}
    remap = [0] * (len(colours) + 1)
    for (nm, a, b), i in colours.items():
        k = (a, b)
        if k not in index:
            index[k] = len(index) + 1
            pal.append(k)
        remap[i] = index[k]
    assert len(pal) < 256, (name, len(pal))
    blocks, info = [], {}
    edge = []
    for bn, codes in drawn.items():
        S = BLOCKS[bn][0]
        ims = []
        for c, names in codes:
            lut = np.zeros(int(c.max()) + 1, np.uint8)
            for k, v in names.items():
                lut[k] = remap[v]
            ims.append(lut[c])
        a = np.stack(ims)
        ys, xs = np.where(a.any((0, 2)))[0], np.where(a.any((0, 1)))[0]
        y0, y1, x0, x1 = int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1
        if x0 <= 1 or y0 <= 1 or x1 >= a.shape[2] - 1 or (y1 >= a.shape[1] - 1):
            edge.append(bn)
        a = a[:, y0:y1, x0:x1]
        blocks.append(bz2.compress(a.tobytes(), 9))
        info[bn] = [x1 - x0, y1 - y0, len(ims), round(x0 - CH_.GX * S), round(y0 - CH_.GY * S), len(blocks[-1])]
        if bn == "idle":
            f = a[0]
            fx, fy = np.where(f.any(0))[0], np.where(f.any(1))[0]
            meta["box"] = [int(fx[0]) + info[bn][3], int(fy[0]) + info[bn][4], int(fx[-1] - fx[0]) + 1, int(fy[-1] - fy[0]) + 1]
            low = f[-max(3, int(4 * S)):].any(0) if not meta["float"] else f.any(0)
            w = np.where(low)[0]
            meta["foot"] = [int(w[0]) + info[bn][3], int(w[-1]) + info[bn][3]]
    head = {"i": info, "m": {k: meta[k] for k in ("head", "mouth", "float", "box", "foot")}, "n": len(pal)}
    palb = b"".join(bytes(a) for a, _ in pal) + b"".join(bytes(b) for _, b in pal)
    h = json.dumps(head, separators=(",", ":")).encode()
    os.makedirs(CACHE, exist_ok=True)
    with open(path + ".tmp", "wb") as fh:
        fh.write(struct.pack("<III", len(h), len(palb), len(edge)) + h + palb + b"".join(blocks))
    os.replace(path + ".tmp", path)
    if edge:
        print("touches the edge:", name, edge, flush=True)
    return name, path, time.time() - t0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    num = {str(s["num"]): n for n, s in SPECIES.items()}
    names = [num.get(a, a) for a in args] or sorted(SPECIES, key=lambda n: SPECIES[n]["num"])
    t0 = time.time()
    with Pool(4) as p:
        res = []
        for r in p.imap_unordered(bake, names, chunksize=1):
            res.append(r)
    print("%d species, %d drawn, %.0f s" % (len(res), sum(1 for r in res if r[2]), time.time() - t0))
    if args:
        return
    path = {n: p for n, p, _ in res}
    index, body, pos = {}, [], 0
    for n in names:
        d = open(path[n], "rb").read()
        a, b, _ = struct.unpack("<III", d[:12])
        head = json.loads(d[12:12 + a])
        body.append(d[12 + a:])
        q = pos + b
        for bn in BLOCKS:                    # [w, h, frames, x, y, offset, length]
            i = head["i"][bn]
            head["i"][bn] = i[:5] + [q, i[5]]
            q += i[5]
        head["p"] = pos
        index[n] = head
        pos += len(d) - 12 - a
    used = set(path.values())
    for f in os.listdir(CACHE):              # drop stale cache files
        if os.path.join(CACHE, f) not in used:
            os.remove(os.path.join(CACHE, f))
    h = zlib.compress(json.dumps(index, separators=(",", ":")).encode(), 9)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as fh:
        fh.write(b"WLC1" + struct.pack("<I", len(h)) + h + b"".join(body))
    print("creatures.bin %.2f MB, index %d kB" % (os.path.getsize(OUT) / 1e6, len(h) // 1000))


if __name__ == "__main__":
    main()
