"""Persistent player state + save/load."""
import json
import os
import sys

from . import clock
from .creature import Creature
from .settings import SAVE_FILE, MAX_PARTY

# In the browser build (pygbag) files vanish when the page reloads, so the
# save game lives in the browser's localStorage instead.
WEB = sys.platform == "emscripten"
WEB_SAVE_KEY = "wildlings2_save"


def _web_storage():
    import platform  # pygbag exposes the JavaScript window here
    return platform.window.localStorage


class State:
    def __init__(self, name="Kit"):
        self.name = name
        self.party = []
        self.box = []
        self.bag = {}
        self.money = 500
        self.flags = set()
        self.sigils = []
        self.map = "willowbrook"
        self.x, self.y = 6, 9
        self.dir = "down"
        self.respawn = ("willowbrook", 6, 9)
        self.seen = set()
        self.caught = set()
        self.time = 0.0
        self.starter = None
        self.rival_starter = None
        # 2.0
        self.clock = float(clock.START_MINUTE)   # game minutes since the adventure began
        self.visited = set()                     # map ids, for the region map
        self.achievements = set()
        self.stats = {}                          # counters for achievements
        self.faced = set()                       # species battled at least once (shows their types)
        self.forced_weather = None

    # ---- helpers ----
    def has(self, flag):
        return flag in self.flags

    def cond(self, show_if=None, hide_if=None):
        if show_if and not all(f in self.flags for f in show_if):
            return False
        if hide_if and any(f in self.flags for f in hide_if):
            return False
        return True

    def add_item(self, item, n=1):
        self.bag[item] = self.bag.get(item, 0) + n

    def use_item(self, item):
        if self.bag.get(item, 0) > 0:
            self.bag[item] -= 1
            if self.bag[item] <= 0:
                del self.bag[item]
            return True
        return False

    def add_creature(self, c):
        """Returns 'party' or 'box'."""
        self.caught.add(c.species)
        self.seen.add(c.species)
        if len(self.party) < MAX_PARTY:
            self.party.append(c)
            return "party"
        c.heal_full()
        self.box.append(c)
        return "box"

    def sync_sigil_flags(self):
        """Flags scripts and triggers can test: sigils_1 .. sigils_N, and gate_open with five Sigils."""
        for i in range(1, len(self.sigils) + 1):
            self.flags.add("sigils_%d" % i)
        if len(self.sigils) >= 5:
            self.flags.add("gate_open")

    def bump(self, key, n=1):
        self.stats[key] = self.stats.get(key, 0) + n
        return self.stats[key]

    def stat(self, key):
        return self.stats.get(key, 0)

    @property
    def phase(self):
        return clock.phase(self.clock)

    def first_alive(self):
        for i, c in enumerate(self.party):
            if not c.fainted:
                return i
        return None

    def heal_party(self):
        for c in self.party:
            c.heal_full()

    # ---- persistence ----
    def to_dict(self):
        return {
            "name": self.name, "party": [c.to_dict() for c in self.party], "box": [c.to_dict() for c in self.box],
            "bag": self.bag, "money": self.money, "flags": sorted(self.flags), "sigils": self.sigils,
            "map": self.map, "x": self.x, "y": self.y, "dir": self.dir, "respawn": list(self.respawn),
            "seen": sorted(self.seen), "caught": sorted(self.caught), "time": self.time,
            "starter": self.starter, "rival_starter": self.rival_starter,
            "clock": self.clock, "visited": sorted(self.visited), "achievements": sorted(self.achievements),
            "stats": self.stats, "faced": sorted(self.faced), "version": 2,
        }

    @classmethod
    def from_dict(cls, d):
        s = cls(d["name"])
        s.party = [Creature.from_dict(c) for c in d["party"]]
        s.box = [Creature.from_dict(c) for c in d["box"]]
        s.bag = dict(d["bag"])
        s.money = d["money"]
        s.flags = set(d["flags"])
        s.sigils = list(d["sigils"])
        s.map, s.x, s.y, s.dir = d["map"], d["x"], d["y"], d["dir"]
        s.respawn = tuple(d["respawn"])
        s.seen, s.caught = set(d["seen"]), set(d["caught"])
        s.time = d.get("time", 0.0)
        s.starter = d.get("starter")
        s.rival_starter = d.get("rival_starter")
        s.clock = float(d.get("clock", clock.START_MINUTE))
        s.visited = set(d.get("visited", []))
        s.achievements = set(d.get("achievements", []))
        s.stats = dict(d.get("stats", {}))
        s.faced = set(d.get("faced", []))
        s.sync_sigil_flags()
        return s

    def save(self, path=SAVE_FILE):
        if WEB and path == SAVE_FILE:
            try:
                _web_storage().setItem(WEB_SAVE_KEY, json.dumps(self.to_dict()))
                return
            except Exception as e:  # storage blocked: keep a copy for this visit
                print("browser save failed, using a temporary file:", e)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.to_dict(), f, indent=1)
        os.replace(tmp, path)

    @staticmethod
    def exists(path=SAVE_FILE):
        if WEB and path == SAVE_FILE:
            try:
                if _web_storage().getItem(WEB_SAVE_KEY):
                    return True
            except Exception:
                pass
        return os.path.exists(path)

    @classmethod
    def load(cls, path=SAVE_FILE):
        if WEB and path == SAVE_FILE:
            try:
                data = _web_storage().getItem(WEB_SAVE_KEY)
            except Exception:
                data = None
            if data:
                return cls.from_dict(json.loads(str(data)))
        with open(path) as f:
            return cls.from_dict(json.load(f))
