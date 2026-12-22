"""Animated Wildlings at runtime: frames come ready-drawn from assets/creatures.bin and are unpacked when needed."""
import bz2
import json
import os
import struct
import zlib

import pygame

from .icons import quick

PATH = os.path.join(os.path.dirname(__file__), "assets", "creatures.bin")
FPS = {"idle": 9, "attack": 14, "special": 11, "hurt": 9, "sleep": 4, "happy": 12}
BLINK = {5: 12, 6: 13, 7: 14}
MINI = {"idle": (0, 4, 3), "walk": (4, 8, 11), "sleep": (12, 2, 1.2), "happy": (14, 4, 8)}      # first frame, count, frames per second
_index = {}
_base = 0
_file = None
_blocks = {}          # (species, block) -> list of index surfaces
_order = []
_surf = {}
KEEP = 26             # unpacked blocks kept in memory


def _open():
    global _base, _file
    if _index:
        return
    f = _file = open(PATH, "rb")         # stays open: in the browser every open() copies the whole file
    assert f.read(4) == b"WLC1"
    n = struct.unpack("<I", f.read(4))[0]
    _index.update(json.loads(zlib.decompress(f.read(n))))
    _base = 8 + n


def _read(pos, n):
    _file.seek(_base + pos)
    return _file.read(n)


def meta(sp):
    _open()
    return _index[sp]["m"]


def palette(sp, rare=False):
    key = (sp, "pal", rare)
    if key not in _surf:
        e = _index[sp]
        n = e["n"]
        d = _read(e["p"] + (n * 3 if rare else 0), n * 3)
        _surf[key] = [(255, 0, 255)] + [tuple(d[i:i + 3]) for i in range(0, n * 3, 3)] + [(0, 0, 0)] * (255 - n)
    return _surf[key]


def block(sp, name):
    """Palette indexes of every frame of a block (unpacks it on first use)."""
    _open()
    key = (sp, name)
    b = _blocks.get(key)
    if b is None:
        w, h, n, x, y, off, ln = _index[sp]["i"][name]
        raw = bz2.decompress(_read(off, ln))
        b = [raw[i * w * h:(i + 1) * w * h] for i in range(n)]
        _blocks[key] = b
        while len(_blocks) > KEEP + (60 if name == "mini" else 0):
            old = _order.pop(0)
            _blocks.pop(old, None)
            for k in [k for k in _surf if k[0] == old[0] and k[1] == old[1]]:
                del _surf[k]
    elif _order and _order[-1] == key:
        return b
    if key in _order:
        _order.remove(key)
    _order.append(key)
    return b


def loaded(sp, name):
    return (sp, name) in _blocks


def _colours(sp, rare, look):
    pal = palette(sp, rare)
    if look is None:
        return pal
    kind, c, t = look                       # ("flat", colour, 1.0) or ("mix", colour, amount)
    if kind == "flat":
        return [c] * 256
    return [tuple(int(v + (w - v) * t) for v, w in zip(p, c)) for p in pal]


def frame(sp, name, i, rare=False, flip=False, look=None, scale=1.0):
    """(surface, dx, dy): blit at ground point + (dx, dy)."""
    b = block(sp, name)
    i %= len(b)
    key = (sp, name, i, rare, flip, look, scale)
    s = _surf.get(key)
    w, h, _, x, y = _index[sp]["i"][name][:5]
    if s is None:
        s = pygame.image.frombuffer(b[i], (w, h), "P")
        s.set_palette(_colours(sp, rare, look))
        s.set_colorkey(0)
        if flip:
            s = pygame.transform.flip(s, True, False)
            s.set_colorkey(0)
        if scale != 1.0:
            s = quick(pygame.transform.smoothscale(s.convert_alpha(), (max(1, int(w * scale)), max(1, int(h * scale)))))
        if len(_surf) > 900:
            for k in list(_surf)[:300]:
                del _surf[k]
        _surf[key] = s
    dx = -(x + w) if flip else x
    return s, int(dx * scale), int(y * scale)


def anchor(sp, what, flip=False, scale=1.0):
    """Position of the head or mouth relative to the ground point."""
    m = meta(sp)
    ux, uy = m[what]
    S = 3.5
    x, y = (ux - 58.0) * S, (uy - 82.0) * S
    return ((-x if flip else x) * scale, y * scale)


class Anim:
    """Plays the animations of one Wildling; falls back to idle when a move is over."""

    def __init__(self, sp, rare=False, seed=0):
        self.sp, self.rare = sp, rare
        self.name, self.t, self.loop = "idle", (seed * 0.37) % 1.3, True
        self.blink = 1.5 + (seed * 0.73) % 2.0
        self.then = None
        self.base = "idle"

    def play(self, name, loop=False, then=None):
        self.name, self.t, self.loop, self.then = name, 0.0, loop, then

    def rest(self, name):
        """Pose to return to: idle or sleep."""
        if self.base != name:
            self.base = name
            if self.loop:
                self.name, self.t = name, 0.0

    def length(self):
        return _index[self.sp]["i"][self.name][2] / FPS[self.name] if self.name != "idle" else 12 / 9

    def update(self, dt):
        self.t += dt
        self.blink -= dt
        if self.blink < -0.7:
            self.blink = 2.0 + (self.t * 7.3) % 2.6
        if not self.loop and self.t >= self.length():
            self.name, self.t, self.loop = self.base, 0.0, True
            if self.then:
                f, self.then = self.then, None
                f()

    def index(self):
        i = int(self.t * FPS[self.name])
        if self.name == "idle":
            i %= 12
            if self.blink <= 0 and i in BLINK:
                return BLINK[i]
            return i
        n = _index[self.sp]["i"][self.name][2]
        return i % n if self.loop else min(i, n - 1)

    def draw(self, surf, gx, gy, flip=False, look=None, scale=1.0):
        s, dx, dy = frame(self.sp, self.name, self.index(), self.rare, flip, look, scale)
        surf.blit(s, (int(gx) + dx, int(gy) + dy))
        return pygame.Rect(int(gx) + dx, int(gy) + dy, s.get_width(), s.get_height())


def mini(sp, anim="idle", t=0.0, rare=False, flip=False, look=None):
    """Overworld-sized frame."""
    a, n, fps = MINI[anim]
    return frame(sp, "mini", a + int(t * fps) % n, rare, flip, look)


def _box(sp):
    x, y, w, h = meta(sp)["box"]
    return x, y, w, h


def icon(sp, size=64, rare=False, silhouette=None):
    """Portrait that fills a size x size box."""
    key = (sp, "icon", size, rare, silhouette)
    if key not in _surf:
        use = "mini" if size <= 60 else "idle"
        s, dx, dy = frame(sp, use, 0, rare, False, ("flat", silhouette, 1.0) if silhouette else None)
        s = s.convert_alpha()
        r = s.get_bounding_rect()
        s = s.subsurface(r).copy()
        f = min(size / r.w, size / r.h)
        if use == "mini" and f >= 1:
            f = 1.0 if f < 1.6 else 2.0 if r.w * 2 <= size and r.h * 2 <= size else 1.0
        out = pygame.Surface((size, size), pygame.SRCALPHA)
        if f != 1.0:
            nw, nh = max(1, int(r.w * f)), max(1, int(r.h * f))
            s = pygame.transform.scale(s, (nw, nh)) if f == 2.0 else pygame.transform.smoothscale(s, (nw, nh))
        out.blit(s, ((size - s.get_width()) // 2, size - s.get_height() if size > 60 else (size - s.get_height()) // 2))
        _surf[key] = quick(out)
    return _surf[key]
