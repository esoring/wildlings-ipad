"""Constants, options and key bindings."""
import json

import pygame

from . import store

SCREEN_W, SCREEN_H = 960, 640
TILE = 32
FPS = 60
TITLE = "Wildlings 3.0: The Stolen Song"
VERSION = "3.0"
MAX_PARTY = 6
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

# ---------------------------------------------------------------- keys
DEFAULT_KEYS = {
    "up": [pygame.K_UP, pygame.K_w], "down": [pygame.K_DOWN, pygame.K_s],
    "left": [pygame.K_LEFT, pygame.K_a], "right": [pygame.K_RIGHT, pygame.K_d],
    "a": [pygame.K_SPACE, pygame.K_RETURN, pygame.K_z, pygame.K_KP_ENTER], "b": [pygame.K_x, pygame.K_BACKSPACE],
    "menu": [pygame.K_c, pygame.K_ESCAPE], "map": [pygame.K_m], "run": [pygame.K_LSHIFT, pygame.K_RSHIFT],
    "l": [pygame.K_q, pygame.K_PAGEUP], "r": [pygame.K_e, pygame.K_PAGEDOWN],
    "journal": [pygame.K_j], "team": [pygame.K_t], "bag": [pygame.K_i], "call": [pygame.K_f, pygame.K_TAB],
}
KEY_LABELS = {
    "up": "Up", "down": "Down", "left": "Left", "right": "Right", "a": "A: choose, talk, act", "b": "B: back, sneak",
    "menu": "Menu", "map": "Map", "run": "Run", "l": "L: previous page, zoom out", "r": "R: next page, zoom in",
    "journal": "Journal", "team": "Team", "bag": "Bag", "call": "Play with your companion",
}
# the on-screen pad always means the same thing, whatever the keyboard is set to
PAD_ACTIONS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
               pygame.K_z: "a", pygame.K_x: "b", pygame.K_ESCAPE: "menu", pygame.K_m: "map"}

# ---------------------------------------------------------------- options
DEFAULTS = {
    "music": 7, "sound": 8, "text_speed": "normal", "battle_speed": 1.0, "battle_fx": "full", "auto_run": False,
    "minimap": True, "quest_arrow": True, "big_text": False, "contrast": False, "flashes": True, "shake": True,
    "team_xp": True, "autosave": True, "particles": "full", "skip_seen": True, "type_hints": True, "clock24": True,
    "friend_orders": False,
}
TEXT_SPEEDS = {"slow": 28, "normal": 55, "fast": 110, "instant": 100000}
opt = dict(DEFAULTS)
keys = {k: list(v) for k, v in DEFAULT_KEYS.items()}
_by_key = {}
touch_mode = False         # last input came from the screen


def rebuild_keys():
    _by_key.clear()
    for act, ks in keys.items():
        for k in ks:
            _by_key.setdefault(k, act)


def action(event):
    """Name of the action a key event stands for, or None."""
    if getattr(event, "pad", False):
        return PAD_ACTIONS.get(event.key)
    return _by_key.get(event.key)


def bind(act, key):
    """Give an action a new first key; the key is taken away from every other action."""
    for a, ks in keys.items():
        if key in ks and a != act:
            if len(ks) == 1:
                return False                 # would leave the other action without a key
            ks.remove(key)
    ks = keys[act]
    if key in ks:
        ks.remove(key)
    ks.insert(0, key)
    del ks[4:]
    rebuild_keys()
    save()
    return True


def reset_keys():
    keys.update({k: list(v) for k, v in DEFAULT_KEYS.items()})
    rebuild_keys()
    save()


def key_name(act):
    """What the player should press for an action."""
    if touch_mode:
        return {"a": "A", "b": "B", "menu": "MENU", "map": "MAP", "run": "RUN", "left": "<", "right": ">"}.get(act, "")
    ks = keys.get(act) or [0]
    n = pygame.key.name(ks[0])
    return {"escape": "Esc", "space": "Space", "return": "Enter", "left shift": "Shift", "page up": "PgUp", "tab": "Tab",
            "page down": "PgDn", "backspace": "Bksp"}.get(n, n.upper() if len(n) == 1 else n.capitalize())


def load():
    raw = store.load("options")
    if raw:
        try:
            d = json.loads(raw)
            for k, v in d.get("opt", {}).items():
                if k in DEFAULTS and isinstance(v, type(DEFAULTS[k])):
                    opt[k] = v
            for k, v in d.get("keys", {}).items():
                if k in keys and v and all(isinstance(i, int) for i in v):
                    keys[k] = list(v)
        except (ValueError, AttributeError):
            pass
    rebuild_keys()


def save():
    store.save("options", json.dumps({"opt": opt, "keys": keys}))


rebuild_keys()
