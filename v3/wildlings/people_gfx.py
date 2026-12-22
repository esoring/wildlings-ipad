"""People at runtime: overworld figures, portraits and battle figures from assets/people.bin."""
import bz2
import json
import os
import struct
import zlib

import pygame

from .icons import quick

PATH = os.path.join(os.path.dirname(__file__), "assets", "people.bin")
VIEW = {"down": "front", "up": "back", "left": "side", "right": "side"}
_index = {}
_base = 0
_file = None
_blocks = {}
_order = []
_surf = {}
KEEP = {"o": 60, "f": 14, "b": 8, "r": 6}
# the player's own colours; changed by set_player()
player = {"body": "kit_a", "skin": "light", "hair": "brown", "outfit": "red"}


def _open():
    global _base, _file
    if _index:
        return
    f = _file = open(PATH, "rb")         # stays open: in the browser every open() copies the whole file
    assert f.read(4) == b"WLP1"
    n = struct.unpack("<I", f.read(4))[0]
    _index.update(json.loads(zlib.decompress(f.read(n))))
    _base = 8 + n


def _read(pos, n):
    _file.seek(_base + pos)
    return _file.read(n)


def exists(look):
    _open()
    return look in _index or look == "player"


def choices():
    """Skins, hair colours and outfits for the character editor."""
    _open()
    return {k: v["names"] for k, v in _index["kit_a"]["v"].items()}


def set_player(**kw):
    player.update(kw)
    for k in [k for k in _surf if k[0] in ("kit_a", "kit_b")]:
        del _surf[k]


def _resolve(look):
    if look == "player":
        return player["body"], (player["skin"], player["hair"], player["outfit"])
    return look, None


def _palette(look, variant):
    e = _index[look]
    n = e["n"]
    d = _read(e["p"], n * 3)
    pal = [(255, 0, 255)] + [tuple(d[i:i + 3]) for i in range(0, n * 3, 3)] + [(0, 0, 0)] * (255 - n)
    if variant:
        for cat, name in zip(("skin", "hair", "outfit"), variant):
            v = e["v"][cat]
            k = len(v["idx"])
            j = v["names"].index(name) if name in v["names"] else 0
            c = _read(e["p"] + v["at"] + j * k * 3, k * 3)
            for a, i in enumerate(v["idx"]):
                pal[i] = tuple(c[a * 3:a * 3 + 3])
    return pal


def block(look, name):
    _open()
    key = (look, name)
    b = _blocks.get(key)
    if b is None:
        w, h, n, x, y, off, ln, _ = _index[look]["i"][name]
        raw = bz2.decompress(_read(off, ln))
        b = [raw[i * w * h:(i + 1) * w * h] for i in range(n)]
        _blocks[key] = b
        same = [k for k in _order if k[1] == name]
        if len(same) >= KEEP[name]:
            old = same[0]
            _order.remove(old)
            _blocks.pop(old, None)
            for k in [k for k in _surf if k[0] == old[0] and k[1] == old[1]]:
                del _surf[k]
    if key in _order:
        _order.remove(key)
    _order.append(key)
    return b


def frame(look, blk, i, flip=False, tint=None, scale=1.0):
    """(surface, dx, dy) relative to the ground point; tint = (colour, amount)."""
    look, variant = _resolve(look)
    b = block(look, blk)
    i = min(i, len(b) - 1)
    key = (look, blk, i, flip, tint, variant, scale)
    s = _surf.get(key)
    w, h, _, x, y = _index[look]["i"][blk][:5]
    if s is None:
        pal = _palette(look, variant)
        if tint:
            c, t = tint
            pal = [tuple(int(v + (q - v) * t) for v, q in zip(p, c)) for p in pal]
        s = pygame.image.frombuffer(b[i], (w, h), "P")
        s.set_palette(pal)
        s.set_colorkey(0)
        if flip:
            s = pygame.transform.flip(s, True, False)
            s.set_colorkey(0)
        if scale != 1.0:
            s = quick(pygame.transform.smoothscale(s.convert_alpha(), (max(1, int(w * scale)), max(1, int(h * scale)))))
        if len(_surf) > 1500:
            for k in list(_surf)[:400]:
                del _surf[k]
        _surf[key] = s
    return s, int((-(x + w) if flip else x) * scale), int(y * scale)


def anims(look, blk="o"):
    _open()
    return _index[_resolve(look)[0]]["i"][blk][7]


def has(look, blk):
    _open()
    return blk in _index[_resolve(look)[0]]["i"]


def walker(look, d="down", anim="idle", t=0.0, phase=None, tint=None):
    """Overworld figure. anim: idle walk run sneak fish sit wave cheer sad blink hold; phase 0..1 for steps."""
    a = anims(look)
    v = VIEW[d]
    if anim in ("wave", "cheer", "sad", "blink", "hold"):
        key = anim if anim in a else "idle_front"
    else:
        key = "%s_%s" % (anim, v)
        if key not in a:
            key = ("walk_" if anim in ("run", "sneak") else "idle_") + v
    start, n = a[key]
    if phase is not None:
        i = int(phase * n) % n
    elif anim == "idle":
        i = 1 if (t % 1.8) > 0.9 else 0
        if d == "down" and (t % 4.1) > 3.96:
            start, n, i = a["blink"][0], 1, 0
    elif anim in ("wave", "cheer"):
        i = int(t * 5) % n
    else:
        i = int(t * 11) % n
    return frame(look, "o", start + i, d == "right", tint)


def portrait(look, mood="neutral", size=None, flip=False):
    a = anims(look, "f")
    mood = "wow" if mood == "surprised" else mood
    s, _, _ = frame(look, "f", a.get(mood, a["neutral"])[0], flip)
    if size and size != s.get_width():
        key = (_resolve(look), "pf", mood, size, flip)
        k2 = (key[0][0], "f", key)
        if k2 not in _surf:
            _surf[k2] = quick(pygame.transform.smoothscale(s.convert_alpha(), (size, size)))
        return _surf[k2]
    return s


def fighter(look, anim="idle", t=0.0, back=False, tint=None, scale=1.0):
    """Battle figure; anim: idle (loop), throw (once), win, lose."""
    blk = "r" if back and has(look, "r") else "b"
    a = anims(look, blk)
    start, n = a.get(anim, a["idle"])
    i = int(t * 5) % n if anim == "idle" else min(n - 1, int(t * 12))
    return frame(look, blk, start + i, False, tint, scale)
