"""Icons from assets/icons.bin: items, menus, map signs, weather, types."""
import json
import os
import struct
import zlib

import pygame

PATH = os.path.join(os.path.dirname(__file__), "assets", "icons.bin")
_head = {}
_blob = b""
_surf = {}


def quick(s):
    """A finished picture with transparent parts, stored run by run: the browser draws it up to 70 times faster."""
    s.set_alpha(255, pygame.RLEACCEL)
    return s


def _open():
    global _blob
    if not _head:
        with open(PATH, "rb") as f:
            assert f.read(4) == b"WLI1"
            n = struct.unpack("<I", f.read(4))[0]
            d = json.loads(zlib.decompress(f.read(n)))
            _blob = zlib.decompress(f.read())
        _head.update(d["s"])


def exists(name):
    _open()
    return name in _head


def get(name, size=48, grey=False):
    _open()
    key = (name, size, grey)
    s = _surf.get(key)
    if s is None:
        if name not in _head:
            name = "question"
        off, n = _head[name]
        pal = [(255, 0, 255)] + [tuple(_blob[off + i * 3:off + i * 3 + 3]) for i in range(n)]
        if grey:
            pal = [tuple(int((c[0] * 3 + c[1] * 5 + c[2] * 2) / 10 * 0.5 + 46) for _ in range(3)) for c in pal]
        s = pygame.image.frombuffer(_blob[off + n * 3:off + n * 3 + 2304], (48, 48), "P")
        s.set_palette(pal + [(0, 0, 0)] * (256 - len(pal)))
        s.set_colorkey(0)
        s = s.convert_alpha()
        if size == 96:
            s = pygame.transform.scale(s, (96, 96))
        elif size != 48:
            s = pygame.transform.smoothscale(s, (size, size))
        _surf[key] = quick(s)
    return s


def draw(surf, name, pos, size=48, grey=False):
    surf.blit(get(name, size, grey), pos)
