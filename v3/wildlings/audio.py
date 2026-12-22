"""Music, sounds, calls and voices. Everything is baked by tools/gen_audio.py; without a sound device the game runs silently."""
import array
import json
import os
import struct
import zlib

import pygame

from . import settings

RATE = 22050
DIR = os.path.join(os.path.dirname(__file__), "assets")
_on = False
_head, _blob = {}, b""
_sounds = {}
_now = None                    # name of the music that plays or fades in
_want = None                   # music to start once the old one has faded
_fade = 0.0
_jingle = 0.0                  # seconds until the music comes back after a jingle
_last = {}
_time = 0.0
_ulaw = None


def init():
    global _on
    try:
        pygame.mixer.init(RATE, -16, 2 if os.name != "emscripten" else 2, 1024)
        _on = pygame.mixer.get_init() is not None
        if _on:
            pygame.mixer.set_num_channels(12)
    except Exception as e:      # noqa: BLE001  no sound device
        print("no sound:", e)
        _on = False
    if _on:
        _open()


def _open():
    global _blob, _ulaw
    p = os.path.join(DIR, "sounds.bin")
    if _head or not os.path.exists(p):
        return
    with open(p, "rb") as f:
        assert f.read(4) == b"WLA1"
        n = struct.unpack("<I", f.read(4))[0]
        _head.update(json.loads(f.read(n)))
        _blob = f.read()
    _ulaw = []
    for i in range(256):
        u = ~i & 255
        v = (((u & 15) << 3) + 132 << ((u & 112) >> 4)) - 132
        _ulaw.append(-v if u & 128 else v)


def _load(name, pitch=1.0):
    """A baked sound; pitch in steps of 1/16 changes speed and height."""
    key = (name, int(pitch * 16))
    s = _sounds.get(key)
    if s is None:
        at = _head.get(name)
        if not at:
            _sounds[key] = False
            return False
        raw = zlib.decompress(_blob[at[0]:at[0] + at[1]])
        t = _ulaw
        if key[1] != 16:
            n = len(raw)
            step = key[1] / 16
            raw = bytes(raw[int(i * step)] for i in range(int(n / step)))
        ch = pygame.mixer.get_init()[2]
        a = array.array("h", [t[b] for b in raw for _ in range(ch)] if ch > 1 else [t[b] for b in raw])
        s = pygame.mixer.Sound(buffer=a.tobytes())
        if len(_sounds) > 260:
            for k in list(_sounds)[:80]:
                del _sounds[k]
        _sounds[key] = s
    return s


def _play(name, vol=1.0, pitch=1.0, gap=0.03):
    if not _on or settings.opt["sound"] <= 0:
        return
    if _time - _last.get(name, -9) < gap:
        return
    _last[name] = _time
    s = _load(name, pitch)
    if s:
        s.set_volume(min(1.0, vol * settings.opt["sound"] / 10))
        s.play()


ALIAS = {"pause": "ok", "learn": "levelup"}


def sfx(name):
    _play(name if name in _head else ALIAS.get(name, name))


def cry(species, pitch=1.0):
    _play("cry:" + species, 0.8, pitch, 0.2)


def voice(look):
    """A short syllable while somebody speaks."""
    n = sum(map(ord, str(look))) if look else 0
    _play("voice:%d" % (n % 8), 0.45, (14 + n // 8 % 6) / 16, 0.055)


def music_file(name):
    p = os.path.join(DIR, "music", name + ".ogg")
    return p if os.path.exists(p) else None


def play_music(name, fade=0.5):
    """Changes the music; the old piece fades out first."""
    global _want, _fade
    if name == _want or (_want is None and name == _now):
        return
    _want = name
    if _on and _now and pygame.mixer.music.get_busy():
        pygame.mixer.music.fadeout(int(fade * 1000))
        _fade = fade + 0.03
    else:
        _fade = 0.0


def stop_music():
    play_music("")


def volume():
    if _on:
        pygame.mixer.music.set_volume(0.75 * settings.opt["music"] / 10)


def update(dt):
    global _now, _want, _fade, _time
    _time += dt
    if _want is not None:
        _fade -= dt
        if _fade <= 0:
            _now, _want = _want, None
            if _on and _now and settings.opt["music"] > 0:
                p = music_file(_now)
                if p:
                    try:
                        pygame.mixer.music.load(p)
                        volume()
                        pygame.mixer.music.play(-1 if _now not in ONCE else 0)
                    except pygame.error as e:
                        print("music", _now, e)


ONCE = ("gameover",)


def refresh():
    """After the volume was changed in the settings."""
    global _now, _want
    volume()
    if _on and settings.opt["music"] > 0 and _now and not pygame.mixer.music.get_busy():
        _want, _now = _now, None
    elif _on and settings.opt["music"] <= 0:
        pygame.mixer.music.stop()
