"""Touch controls for the browser build.

The web page (see tools/web/page.html) draws an on-screen pad around the game:
a D-pad, A, B, MENU, MAP and a RUN switch. Its JavaScript function wlRead()
returns a bitmask of the buttons held (plus any tapped since the last call,
so a quick tap is never lost, plus 256 while RUN is on). Every frame poll()
turns changes into ordinary key events, so each scene works with the pad
exactly as with a keyboard:

    D-pad = arrow keys    A = Z    B = X    MENU = Esc    MAP = M    RUN = Shift

Touches on the game picture itself (a finger, or the mouse on a computer)
become gestures: a short press without moving is a tap, handed to the top
scene's tap(pos); sliding a finger is a drag, which scrolls the scenes that
have a drag_step (pixels per list row) and a drag_by(rows) method, or goes
pixel by pixel to a scene with drag_px((dx, dy)).
"""
import sys

import pygame

from .settings import SCREEN_W, SCREEN_H

WEB = sys.platform == "emscripten"

# bit of wlRead() -> key it stands for
PAD = ((1, pygame.K_UP), (2, pygame.K_DOWN), (4, pygame.K_LEFT), (8, pygame.K_RIGHT),
       (16, pygame.K_z), (32, pygame.K_x), (64, pygame.K_ESCAPE), (128, pygame.K_m))
REPEAT_DELAY, REPEAT_EVERY = 0.38, 0.11

held_keys = set()      # keys held on the pad right now
run = False            # the RUN toggle
_mask = 0
_repeat = {}           # direction -> seconds until it repeats
_last_finger = -10000  # pygame ticks of the last finger touch
_press = None          # the finger or mouse press being followed
TAP_SLOP = 14          # game pixels a press may wander and still be a tap
source = None          # tests can set a function returning (mask, run)


def _read():
    if source is not None:
        return source()
    if not WEB:
        return 0, False
    try:
        import platform  # pygbag exposes the JavaScript window here
        v = int(float(str(platform.window.wlRead())))
        return v & 255, bool(v & 256)
    except Exception:
        return 0, False


def _key_event(kind, key):
    return pygame.event.Event(kind, key=key, mod=0, unicode="", scancode=0, pad=True)


def poll(dt):
    """Key events for what changed on the pad since the last frame."""
    global _mask, run
    mask, run = _read()
    events = []
    for bit, key in PAD:
        was, now = _mask & bit, mask & bit
        if now and not was:
            held_keys.add(key)
            events.append(_key_event(pygame.KEYDOWN, key))
        elif was and not now:
            held_keys.discard(key)
            events.append(_key_event(pygame.KEYUP, key))
    _mask = mask
    return events


def repeats(dt):
    """Directions that repeat because they are held down (for menus)."""
    out = []
    for a in ("up", "down", "left", "right"):
        if held(a):
            left = _repeat.get(a, REPEAT_DELAY) - dt
            if left <= 0:
                left += REPEAT_EVERY
                out.append(a)
            _repeat[a] = left
        else:
            _repeat.pop(a, None)
    return out


def held(action):
    """Is a key (or pad button) for this action held down?"""
    from . import settings
    if any(settings.PAD_ACTIONS.get(k) == action for k in held_keys):
        return True
    real = pygame.key.get_pressed()
    return any(real[k] for k in settings.keys[action])


def _pos(event):
    if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
        return int(event.x * SCREEN_W), int(event.y * SCREEN_H)
    return event.pos


def gesture(event):
    """Taps and drags in a finger or mouse event.

    Returns None when the event is not a touch or click, else a list of
    ("tap", (x, y)) and ("drag", (dx, dy)) items."""
    global _last_finger, _press
    t = event.type
    if t in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
        _last_finger = pygame.time.get_ticks()
        who = ("finger", getattr(event, "finger_id", 0))
    elif t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        # a finger also arrives as an imitated mouse; that copy is dropped
        if getattr(event, "touch", False) or pygame.time.get_ticks() - _last_finger < 700:
            return []
        if t != pygame.MOUSEMOTION and event.button != 1:
            return []
        who = ("mouse", 0)
    else:
        return None
    pos = _pos(event)
    if t in (pygame.FINGERDOWN, pygame.MOUSEBUTTONDOWN):
        if _press is None or _press["who"] == who:
            _press = {"who": who, "start": pos, "last": pos, "drag": False, "acc": 0.0}
        return []
    if _press is None or _press["who"] != who:
        return []
    if t in (pygame.FINGERMOTION, pygame.MOUSEMOTION):
        sx, sy = _press["start"]
        if not _press["drag"] and abs(pos[0] - sx) + abs(pos[1] - sy) > TAP_SLOP:
            _press["drag"] = True
        out = []
        if _press["drag"]:
            d = (pos[0] - _press["last"][0], pos[1] - _press["last"][1])
            if d != (0, 0):
                out.append(("drag", d))
        _press["last"] = pos
        return out
    done, _press = _press, None    # released
    return [] if done["drag"] else [("tap", done["start"])]


def drag_rows(scene, dy):
    """Whole list rows a drag of dy pixels moves; the rest is kept for the next one.
    Positive means the finger went up, so the list should show later rows."""
    step = getattr(scene, "drag_step", 0)
    if not step or _press is None:
        return 0
    _press["acc"] -= dy
    rows = int(_press["acc"] / step)
    _press["acc"] -= rows * step
    return rows


def hit(rect, pos, grow=0):
    """Does a tap at pos land on rect (optionally with a few pixels of slack)?"""
    return pygame.Rect(rect).inflate(grow * 2, grow * 2).collidepoint(pos)
