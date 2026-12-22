"""Bake all people into wildlings/assets/people.bin (build time only).

  python tools/gen_people.py [names ...]

Blocks per look: "o" overworld figure (52 x 74), "f" portrait with expressions, "b" battle figure, "r" battle figure from behind
(friends and the player). Pack: b"WLP1", u32 length + zlib(json index), then palettes and bz2 blocks.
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
import hd                       # noqa: E402
import people_hd as PH          # noqa: E402
import people_looks as PL       # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "wildlings", "assets", "people.bin")
CACHE = os.path.join(os.path.dirname(HERE), "build", "cache_people")
SRC = b"".join(open(os.path.join(HERE, f), "rb").read() for f in ("hd.py", "creature_hd.py", "people_hd.py", "gen_people.py"))
FRIENDS = ("kit_a", "kit_b", "pip", "pip_r", "rubato", "tamsin", "orrin", "juniper_r", "barley", "rye", "maren", "volta", "brasa", "tolland", "sefa", "isolde", "reverie", "linden", "basil", "alda", "coda", "presto", "largo")
VIEWS = ("front", "side", "back")
FACES = {"neutral": (None, None), "talk": (None, "open"), "happy": ("happy", "open"), "angry": ("angry", "frown"), "sad": ("sad", "frown"), "wow": ("wide", "o"), "blink": ("closed", None), "smirk": ("half", "smirk")}
STANCE = {
    "down": (dict(armL=(0.10, 0.15), armR=(0.10, 0.15)), {}), "hip": (dict(armL=(0.72, 1.75), armR=(0.12, 0.2)), {}), "both": (dict(armL=(0.72, 1.75), armR=(0.72, 1.75)), {}),
    "ready": (dict(armL=(0.35, 2.0), armR=(0.15, 0.25)), {"holdL": "orb"}), "cross": (dict(armL=(0.35, 1.75), armR=(0.35, 1.75)), {}),
    "up": (dict(armL=(1.25, -1.15), armR=(0.72, 1.75)), {"holdL": "orb"}), "card": (dict(armL=(1.10, -1.35), armR=(0.72, 1.75)), {"holdL": "card"}),
    "baton": (dict(armL=(1.05, -1.0), armR=(0.35, 1.6)), {}),
}
SPECIAL = {"kit_a": "ready", "kit_b": "ready", "rubato": "card", "pip_r": "card", "sordina": "baton", "volta": "cross", "coda": "cross", "largo": "both", "presto": "up", "maren": "hip", "tolland": "hip", "reverie": "up",
           "tamsin": "hip", "pip": "ready", "orrin": "down", "isolde": "down", "sefa": "down", "brasa": "both", "barley": "both", "rye": "hip"}


def emote(kind, i=0):
    p = PH.idle_pose(0, 4, "front")
    if kind == "wave":
        p.update(armL=(2.30, -0.45 + 0.8 * i), eyes="happy", mouth="open")
    elif kind == "cheer":
        p.update(armL=(2.55, -0.25), armR=(2.55, -0.25), eyes="happy", mouth="open", bob=2.4 * i, legL=(0, 0, 2.0 * i), legR=(0, 0, 2.0 * i))
    elif kind == "sad":
        p.update(hdy=1.3, eyes="closed", armL=(0.0, 0.05), armR=(0.0, 0.05))
    elif kind == "blink":
        p.update(eyes="closed")
    elif kind == "hold":
        p.update(armL=(2.75, 0.30), armR=(2.75, 0.30), eyes="happy")
    return p


def overworld(look):
    out = []
    names = {}

    def add(key, frames):
        names[key] = [len(out), len(frames)]
        out.extend(frames)
    fast = look.get("play") or look.get("main")
    for v in VIEWS:
        add("idle_" + v, [(v, PH.idle_pose(i, 4, v)) for i in (0, 1)])
        add("walk_" + v, [(v, PH.walk_pose(i, 8, v)) for i in range(8)])
        if fast:
            add("run_" + v, [(v, PH.walk_pose(i, 8, v, True)) for i in range(8)])
        if look.get("play"):
            q = []
            for i in range(8):
                p = PH.walk_pose(i, 8, v)
                p.update(crouch=0.20, lean=0.22 if v == "side" else 0.0, hdy=0.6)
                q.append((v, p))
            add("sneak_" + v, q)
            p = PH.idle_pose(0, 4, v)
            p.update(armL=(0.75, 0.75), armR=(0.45, 1.15), holdL="rod")
            q = dict(p, armL=(1.5, 0.3), armR=(1.2, 0.8))
            add("fish_" + v, [(v, q), (v, p)])
            p = PH.idle_pose(0, 4, v)
            p.update(crouch=0.42, legL=(0.9, -1.2, 0) if v == "side" else (0, 0, 3), legR=(0.8, -1.2, 0) if v == "side" else (0, 0, 3))
            add("sit_" + v, [(v, p)])
    add("blink", [("front", emote("blink"))])
    add("wave", [("front", emote("wave", i)) for i in (0, 1)])
    add("cheer", [("front", emote("cheer", i)) for i in (0, 1)])
    add("sad", [("front", emote("sad"))])
    if look.get("play"):
        add("hold", [("front", emote("hold"))])
    return out, names


def stance(name):
    k = SPECIAL.get(name) or ("ready", "hip", "down", "cross", "up", "ready")[sum(map(ord, name)) % 6]
    return STANCE[k]


def battle(name, view):
    arms, hold = stance(name)
    out, names = [], {}
    base = dict(turn=0.6 if view == "front" else 0.0, stance=0.8)
    n = 6
    fr = []
    for i in range(n):
        p = PH.idle_pose(i, n, view)
        s = math_sin(i / n)
        a = {k: (v[0] + 0.02 * s, v[1] + 0.03 * s) for k, v in arms.items()}
        p.update(base, **a, **hold)
        p["bob"] = 0.35 * s
        p["sway"] = 1.0
        fr.append((view, p))
    names["idle"] = [0, n]
    out += fr
    # wind up, throw, follow through
    side = "L" if view == "front" else "R"
    other = "R" if side == "L" else "L"
    for i, (arm, orb, bob) in enumerate((((0.9, 1.5), 1, -0.6), ((1.9, -0.9), 1, 0.4), ((2.4, -0.5), 1, 0.9), ((1.45, 0.25), 0, 0.2), ((0.85, 0.45), 0, -0.6))):
        p = PH.idle_pose(0, 6, view)
        p.update(base, bob=bob, t=i / 5, sway=1.6, mouth="open" if i in (3, 4) else None)
        p["arm" + side], p["arm" + other] = arm, (0.45, 0.6)
        p["hold" + side] = "orb" if orb else "none"
        out.append((view, p))
    names["throw"] = [n, 5]
    if view == "front":
        p = PH.idle_pose(0, 6, view)
        p.update(base, armL=(2.55, -0.25), armR=(2.55, -0.25), eyes="happy", mouth="open", holdL="none")
        out.append((view, p))
        p = PH.idle_pose(0, 6, view)
        p.update(base, armL=(0.05, 0.1), armR=(0.05, 0.1), eyes="sad", mouth="frown", hdy=1.4, holdL="none")
        out.append((view, p))
        names["win"], names["lose"] = [n + 5, 1], [n + 6, 1]
    return out, names


def math_sin(t):
    import math
    return math.sin(t * 2 * math.pi)


def plan(name):
    """block -> (S, canvas w, h, ground x, y, scale, proportions, frames, names)"""
    L = PL.LOOKS[name]
    o, on = overworld(L)
    out = {"o": (1.0, 72, 92, 36, 84, 1.0, PH.WALKER, o, on)}
    hat = {"topper": (5.0, 0.90), "witch": (5.0, 0.90), "chef": (3.6, 0.95), "crown": (2.0, 1.0), "straw": (1.8, 0.94), "ranger": (1.8, 0.94), "brim": (1.8, 0.94), "cap": (1.6, 1.0), "sailorcap": (1.6, 1.0), "helmet": (1.8, 1.0),
           "beanie": (2.6, 1.0), "turban": (1.6, 1.0)}.get(L.get("hat"), (0.0, 1.0))
    if L.get("style") in ("mohawk", "bun", "afro") and not L.get("hat"):
        hat = (2.2, 0.97)
    h, th = L.get("h", 1.0), PH.FIGHTER["th"] * (0.5 + 0.5 * L.get("h", 1.0))
    s = hat[1]
    neck = PH.FIGHTER["leg"] * h + th + 1.0                # height of the shoulders in units
    gy = 26.6 + hat[0] * 0.8 + neck * s
    fr = [("front", dict(PH.idle_pose(0, 4, "front"), turn=0.35, eyes=e, mouth=m)) for e, m in FACES.values()]
    out["f"] = (5.0, 34, 34, 17, gy, s, PH.FIGHTER, fr, {k: [i, 1] for i, k in enumerate(FACES)})
    b, bn = battle(name, "front")
    out["b"] = (2.1, 104, 104, 52, 98, 1.0, PH.FIGHTER, b, bn)
    if name in FRIENDS:
        b, bn = battle(name, "back")
        out["r"] = (2.1, 104, 104, 52, 98, 1.0, PH.FIGHTER, b, bn)
    return out


def shot(look, spec, frame, dry=False):
    S, w, h, gx, gy, s, prop, _, _ = spec
    view, pose = frame
    cv = hd.Canvas(w, h, S, dry=dry)
    PH.draw(cv, look, prop, view, pose, gx, gy, s)
    return cv


def key_of(name):
    return hashlib.sha1(SRC + repr((name, sorted(PL.LOOKS[name].items(), key=str), name in FRIENDS, sorted(PL.SKINS.items()), sorted(PL.HAIRS.items()), sorted(PL.OUTFITS.items()))).encode()).hexdigest()[:20]


def bake(name):
    path = os.path.join(CACHE, "%s_%s.bin" % (name, key_of(name)))
    if os.path.exists(path):
        return name, path, 0.0
    t0 = time.time()
    L = PL.LOOKS[name]
    play = bool(L.get("play"))
    pl = plan(name)
    pal, index, src = [], {}, {}
    ims = {}
    for bn, spec in pl.items():
        ims[bn] = []
        for fi, f in enumerate(spec[7]):
            cv = shot(L, spec, f)
            c, tab = cv.render()
            lut = np.zeros(int(c.max()) + 1 if c.max() < 100000 else 101000, np.uint8)
            for k, (nm, rgb) in tab.items():
                key = nm if play else rgb
                if key not in index:
                    index[key] = len(index) + 1
                    pal.append(rgb)
                    src[key] = (bn, fi, k)
                lut[k] = index[key]
            ims[bn].append(lut[c])
    assert len(pal) < 256, (name, len(pal))
    head = {"n": len(pal), "i": {}}
    extra = b""
    if play:                                 # palettes for skins, hair and outfits
        head["v"] = {}
        for cat, table, keys in (("skin", PL.SKINS, ("skin",)), ("hair", PL.HAIRS, ("hair",)), ("outfit", PL.OUTFITS, None)):
            idx = None
            cols = {}
            for vn, val in table.items():
                L2 = dict(L)
                if keys:
                    L2[keys[0]] = val
                else:
                    L2.update(val)
                dry = {}
                new = []
                for nm, i in sorted(index.items(), key=lambda q: q[1]):
                    bn, fi, k = src[nm]
                    if (bn, fi) not in dry:
                        dry[bn, fi] = shot(L2, pl[bn], pl[bn][7][fi], dry=True)
                    new.append(dry[bn, fi].colour(k)[1])
                cols[vn] = new
            first = {"skin": ("skin", "skd", "skl", "cheek"), "hair": ("hair", "brow", "beard"), "outfit": ("top", "top2", "bot", "shoe", "acc", "hat", "hat2")}[cat]
            idx = [i for nm, i in sorted(index.items(), key=lambda q: q[1]) if nm.split(".")[0] in first]
            head["v"][cat] = {"idx": idx, "at": len(pal) * 3 + len(extra), "names": list(table)}
            for vn in table:
                extra += b"".join(bytes(cols[vn][i - 1]) for i in idx)
    blocks = []
    for bn, spec in pl.items():
        a = np.stack(ims[bn])
        S, _, _, gx, gy = spec[:5]
        ys, xs = np.where(a.any((0, 2)))[0], np.where(a.any((0, 1)))[0]
        y0, y1, x0, x1 = int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1
        if bn != "f" and (x0 <= 0 or y0 <= 0 or x1 >= a.shape[2] or y1 >= a.shape[1]):
            print("touches the edge:", name, bn, flush=True)
        if bn == "f":
            y0, y1, x0, x1 = 0, a.shape[1], 0, a.shape[2]
            a[:, :3, :] = 0                # contour of the cut-off shoulders wraps around to the first rows
        a = a[:, y0:y1, x0:x1]
        d = bz2.compress(a.tobytes(), 9)
        blocks.append(d)
        head["i"][bn] = [x1 - x0, y1 - y0, len(a), round(x0 - gx * S), round(y0 - gy * S) if bn != "f" else 0, len(d), spec[8]]
    head["e"] = len(extra)
    h = json.dumps(head, separators=(",", ":")).encode()
    os.makedirs(CACHE, exist_ok=True)
    with open(path + ".tmp", "wb") as fh:
        fh.write(struct.pack("<I", len(h)) + h + b"".join(bytes(c) for c in pal) + extra + b"".join(blocks))
    os.replace(path + ".tmp", path)
    return name, path, time.time() - t0


def main():
    args = sys.argv[1:]
    names = args or list(PL.LOOKS)
    t0 = time.time()
    with Pool(4) as p:
        res = list(p.imap_unordered(bake, names, chunksize=1))
    print("%d people, %d drawn, %.0f s" % (len(res), sum(1 for r in res if r[2]), time.time() - t0))
    if args:
        return
    path = {n: p for n, p, _ in res}
    index, body, pos = {}, [], 0
    sizes = {}
    for n in names:
        d = open(path[n], "rb").read()
        a = struct.unpack("<I", d[:4])[0]
        head = json.loads(d[4:4 + a])
        body.append(d[4 + a:])
        q = pos + head["n"] * 3 + head.pop("e")
        for bn, i in head["i"].items():       # [w, h, frames, x, y, offset, length, animations]
            sizes[bn] = sizes.get(bn, 0) + i[5]
            head["i"][bn] = i[:5] + [q, i[5], i[6]]
            q += i[5]
        head["p"] = pos
        index[n] = head
        pos += len(d) - 4 - a
    used = set(path.values())
    for f in os.listdir(CACHE):
        if os.path.join(CACHE, f) not in used:
            os.remove(os.path.join(CACHE, f))
    h = zlib.compress(json.dumps(index, separators=(",", ":")).encode(), 9)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as fh:
        fh.write(b"WLP1" + struct.pack("<I", len(h)) + h + b"".join(body))
    print("people.bin %.2f MB, index %d kB, blocks %s" % (os.path.getsize(OUT) / 1e6, len(h) // 1000, {k: v // 1000 for k, v in sizes.items()}))


if __name__ == "__main__":
    main()
