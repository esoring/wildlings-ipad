"""Everything that is remembered about an adventure, and the save slots."""
import json
import random
import time as _time

from . import clock, store
from .creature import Creature
from .data.items import ITEMS
from .settings import MAX_PARTY

SLOTS = (1, 2, 3)
NO_ROOM = "There is no room to save on this device."
FOG_W, FOG_H = 38, 26            # cells of 8 x 8 tiles on the world map
# name: default; lists, dicts and sets are copied for each new game
FIELDS = dict(
    name="Kit", look={"body": "kit_a", "skin": "light", "hair": "brown", "outfit": "red"}, coins=600, bag={}, bag_fav=[], bag_new=[], harmony=0,
    map="world", x=60, y=66, dir="down", respawn=["prelude/home", 6, 6], time=0.0, clock=float(clock.START_MINUTE), flags=set(), steps={}, tracked="",
    chimes=[], score=[0, 0], clues=[], dex={}, fog="", towns=set(), caves=set(), marks=[], companion="", friends={}, memory={}, journal=[], buffs={},
    stats={}, achievements=set(), difficulty="normal", rules=[], rep={"rangers": 0, "wardens": 0, "scholars": 0}, taken=set(), cleared=set(),
    follow=0, presets=[], kin={}, home={}, garden={}, eggs=[], nest=[], sanctuary=[], furniture={}, trophies=[], photos=[], recipes=set(), events={},
    day=0, depth=0, tmap=None, stuck=[], boat=False, wins={}, records={}, letters=[], shards=0, seed=0, starter="", forced_weather="", fished={}, ship="",
    played_scenes=[], news=[], mount="", counters={},
)


def _copy(v):
    return type(v)(v) if isinstance(v, (list, dict, set)) else v


class State:
    def __init__(self, name="Kit"):
        for k, v in FIELDS.items():
            setattr(self, k, _copy(v))
        self.look = dict(FIELDS["look"])
        self.rep = dict(FIELDS["rep"])
        self.name = name
        self.seed = random.getrandbits(30)
        self.party, self.box = [], []
        self.slot = 1
        self.saved = 0                       # time of the last save, as the slot has it
        self._fog = None

    # ---------------------------------------------------------------- flags and counters
    def has(self, *flags):
        return all(f in self.flags for f in flags)

    def set(self, *flags):
        self.flags.update(flags)

    def bump(self, key, n=1):
        self.stats[key] = self.stats.get(key, 0) + n
        return self.stats[key]

    def stat(self, key):
        return self.stats.get(key, 0)

    @property
    def phase(self):
        return clock.phase(self.clock)

    def partner_name(self):
        for c in self.party:
            if c.mark == "partner":
                return c.name
        return self.party[0].name if self.party else "your partner"

    # ---------------------------------------------------------------- bag
    def add_item(self, item, n=1):
        assert item in ITEMS, item
        if item not in self.bag and item not in self.bag_new:
            self.bag_new = (self.bag_new + [item])[-30:]
        self.bag[item] = self.bag.get(item, 0) + n

    def use_item(self, item, n=1):
        if self.bag.get(item, 0) < n:
            return False
        self.bag[item] -= n
        if self.bag[item] <= 0:
            del self.bag[item]
        return True

    def count(self, item):
        return self.bag.get(item, 0)

    # ---------------------------------------------------------------- Wildlings
    def see(self, species, rare=False, where=None):
        e = self.dex.setdefault(species, [0, 0, 0, []])       # seen, befriended, rare ones seen, places
        e[0] += 1
        e[2] += bool(rare)
        if where and where not in e[3]:
            e[3] = (e[3] + [where])[-12:]

    def seen(self, species):
        return species in self.dex

    def caught(self, species):
        return self.dex.get(species, (0, 0))[1] > 0

    def caught_count(self):
        return sum(1 for e in self.dex.values() if e[1])

    def add_creature(self, c, place="", count=True):
        """Returns "party" or "box"."""
        if species_new := not self.caught(c.species):
            self.bump("species")
        if count:
            self.see(c.species, c.rare)
            self.dex[c.species][1] += 1
        if c.met is None:
            c.met = [place, c.level, clock.day_number(self.clock)]
        self.last_new = species_new
        if len(self.party) < MAX_PARTY:
            self.party.append(c)
            return "party"
        c.heal_full()
        self.box.append(c)
        return "box"

    def find(self, uid):
        for c in self.party + self.box:
            if c.uid == uid:
                return c
        return None

    def heal_party(self):
        for c in self.party:
            c.heal_full()

    def leader(self):
        """The Wildling that walks behind the player."""
        if self.follow < 0 or not self.party:
            return None
        c = self.party[self.follow % len(self.party)]
        return c if not c.fainted else next((p for p in self.party if not p.fainted), None)

    # ---------------------------------------------------------------- dishes
    def buff_on(self, name):
        return self.buffs.get(name, 0) > self.time

    def active_buffs(self):
        return [b for b, t in self.buffs.items() if t > self.time]

    # ---------------------------------------------------------------- fog of the world map
    def fog_bits(self):
        if self._fog is None:
            self._fog = bytearray(FOG_W * FOG_H)
            if self.fog:
                v = int(self.fog, 16)
                for i in range(FOG_W * FOG_H):
                    self._fog[i] = v >> i & 1
        return self._fog

    def explore(self, x, y, r=1):
        """Clears the fog around a tile; returns how many cells are new."""
        f = self.fog_bits()
        cx, cy, new = x // 8, y // 8, 0
        for j in range(cy - r, cy + r + 1):
            for i in range(cx - r, cx + r + 1):
                if 0 <= i < FOG_W and 0 <= j < FOG_H and not f[j * FOG_W + i]:
                    f[j * FOG_W + i] = 1
                    new += 1
        return new

    # ---------------------------------------------------------------- saving
    def to_dict(self):
        if self._fog is not None:
            self.fog = "%x" % sum(1 << i for i, b in enumerate(self._fog) if b)
        d = {}
        for k in FIELDS:
            v = getattr(self, k)
            d[k] = sorted(v) if isinstance(v, set) else round(v, 1) if isinstance(v, float) else v
        d["party"] = [c.to_dict() for c in self.party]
        d["box"] = [c.to_dict() for c in self.box]
        d["eggs"] = [[c.to_dict(), n] for c, n in self.eggs]
        d["version"] = 3
        d["saved"] = int(_time.time())
        return d

    @classmethod
    def from_dict(cls, d):
        s = cls(d.get("name", "Kit"))
        for k, v in FIELDS.items():
            if k in d:
                setattr(s, k, set(d[k]) if isinstance(v, set) else d[k])
        s.party = [Creature.from_dict(c) for c in d.get("party", [])]
        s.box = [Creature.from_dict(c) for c in d.get("box", [])]
        s.eggs = [[Creature.from_dict(c), n] for c, n in d.get("eggs", [])]
        s.bag = {k: v for k, v in s.bag.items() if k in ITEMS and v > 0}
        s._fog = None
        return s

    def meta(self):
        """What the title screen shows about a slot."""
        return {"name": self.name, "time": int(self.time), "chimes": len(self.chimes) + self.has("prologue_done"), "score": self.score, "place": self.map, "zone": self.ship or "", "look": self.look,
                "team": [[c.species, c.level, c.rare] for c in self.party], "caught": self.caught_count(), "day": clock.day_number(self.clock),
                "difficulty": self.difficulty, "saved": int(_time.time()), "done": sum(1 for v in self.steps.values() if v == "done")}

    def save(self):
        """Returns "" when it worked, or what to tell the player."""
        slot = self.slot
        if (slot_meta(slot) or {}).get("saved", 0) > self.saved:
            return "This adventure is further on in another window. Go on playing there."
        old = store.load("slot%d" % slot)
        if old:
            store.save("slot%d_old" % slot, old)
        meta = self.meta()
        if not (store.save("slot%d" % slot, json.dumps(self.to_dict(), separators=(",", ":"))) and store.save("slot%d_meta" % slot, json.dumps(meta, separators=(",", ":")))):
            return NO_ROOM
        self.saved = meta["saved"]
        return ""

    @classmethod
    def read(cls, raw, slot):
        """A saved game from its text, which may come from any file; None if it is not one."""
        try:
            d = json.loads(raw)
            if d["version"] != 3:
                raise ValueError("another version")
            s = cls.from_dict(d)
            s.slot = slot
            s.meta()
            return s
        except (AttributeError, LookupError, TypeError, ValueError) as e:
            print("cannot read this adventure:", repr(e))
            return None

    @classmethod
    def load(cls, slot):
        for key in ("slot%d" % slot, "slot%d_old" % slot):
            raw = store.load(key)
            s = cls.read(raw, slot) if raw else None
            if s:
                s.saved = (slot_meta(slot) or {}).get("saved", 0)
                return s
        return None


def slot_meta(slot):
    raw = store.load("slot%d_meta" % slot)
    if raw and store.load("slot%d" % slot):
        try:
            return json.loads(raw)
        except ValueError:
            pass
    return None


def erase(slot):
    for k in ("slot%d", "slot%d_old", "slot%d_meta"):
        store.delete(k % slot)
