"""Creature instances: stats, levels, moves, status."""
import random

from .data.species import SPECIES, learnset, evo_by_level
from .data.moves import MOVES

STAT_NAMES = ["hp", "atk", "def", "spd"]
STATUS_LABEL = {"burn": "BRN", "poison": "PSN", "para": "PAR", "sleep": "SLP", "chill": "CHL"}


def xp_for_level(level):
    return int(0.75 * level ** 3) if level > 1 else 0


class Creature:
    def __init__(self, species, level, ivs=None, nickname=None, smart=False):
        self.species = species
        self.level = level
        self.nickname = nickname
        self.ivs = ivs or [random.randint(0, 15) for _ in range(4)]
        self.xp = xp_for_level(level)
        self.status = None
        self.sleep_turns = 0
        self.moves = []
        for lv, mv in learnset(species):
            if lv <= level and mv not in [m["name"] for m in self.moves]:
                self.moves.append({"name": mv, "pp": MOVES[mv]["pp"]})
        self.moves = self.moves[-4:]
        if smart:
            self.pick_smart_moves()
        self.hp = self.max_hp

    def pick_smart_moves(self):
        """Trainer movesets: strongest attacks (varied types) plus one utility move."""
        known = [mv for lv, mv in learnset(self.species) if lv <= self.level]
        known = list(dict.fromkeys(known))
        def score(m):
            mv = MOVES[m]
            return mv["power"] * (1.5 if mv["type"] in self.types else 1) + 6 * mv.get("priority", 0)

        attacks = sorted((m for m in known if MOVES[m]["power"] > 0), key=lambda m: -score(m))
        status = [m for m in known if MOVES[m]["power"] == 0]
        chosen, types = [], set()
        for m in attacks:
            if len(chosen) >= 3:
                break
            if score(m) >= 60 and MOVES[m]["type"] not in types:
                chosen.append(m)
                types.add(MOVES[m]["type"])
        for m in attacks:
            if len(chosen) >= 3:
                break
            if m not in chosen:
                chosen.append(m)
        if status:
            chosen.append(status[-1])
        for m in attacks:
            if len(chosen) >= 4:
                break
            if m not in chosen:
                chosen.append(m)
        self.moves = [{"name": m, "pp": MOVES[m]["pp"]} for m in chosen[:4]]

    # ----- derived -----
    @property
    def data(self):
        return SPECIES[self.species]

    @property
    def name(self):
        return self.nickname or self.species

    @property
    def types(self):
        return self.data["types"]

    def _stat(self, i):
        base = self.data["base"][i]
        if i == 0:
            return int((2 * base + self.ivs[0]) * self.level / 100) + self.level + 10
        return int((2 * base + self.ivs[i]) * self.level / 100) + 5

    @property
    def max_hp(self):
        return self._stat(0)

    @property
    def atk(self):
        return self._stat(1)

    @property
    def defense(self):
        return self._stat(2)

    @property
    def spd(self):
        return self._stat(3)

    @property
    def fainted(self):
        return self.hp <= 0

    def xp_progress(self):
        lo, hi = xp_for_level(self.level), xp_for_level(self.level + 1)
        if self.level >= 100:
            return 1.0
        return max(0.0, min(1.0, (self.xp - lo) / max(1, hi - lo)))

    def xp_to_next(self):
        return max(0, xp_for_level(self.level + 1) - self.xp)

    # ----- changes -----
    def heal_full(self):
        self.hp = self.max_hp
        self.status = None
        self.sleep_turns = 0
        for m in self.moves:
            m["pp"] = MOVES[m["name"]]["pp"]

    def gain_xp(self, amount):
        """Adds xp; returns list of events: ('level', newlevel), ('learn', move) ..."""
        events = []
        self.xp += amount
        while self.level < 100 and self.xp >= xp_for_level(self.level + 1):
            old_max = self.max_hp
            self.level += 1
            self.hp += self.max_hp - old_max
            events.append(("level", self.level))
            for lv, mv in learnset(self.species):
                if lv == self.level and mv not in [m["name"] for m in self.moves]:
                    events.append(("learn", mv))
        return events

    def evolve_target(self, phase="day"):
        """Species this one would evolve into by level right now, or None."""
        return evo_by_level(self.species, self.level, phase)

    def can_evolve(self, phase="day"):
        return self.evolve_target(phase) is not None

    def evolve(self, target=None):
        old_max = self.max_hp
        self.species = target or self.evolve_target()
        self.hp = max(1, self.hp + self.max_hp - old_max) if self.hp > 0 else 0
        new_moves = []
        for lv, mv in learnset(self.species):
            if lv == self.level and mv not in [m["name"] for m in self.moves]:
                new_moves.append(mv)
        return new_moves

    def learn(self, move, replace_index=None):
        entry = {"name": move, "pp": MOVES[move]["pp"]}
        if replace_index is None:
            if len(self.moves) < 4:
                self.moves.append(entry)
                return True
            return False
        self.moves[replace_index] = entry
        return True

    # ----- save -----
    def to_dict(self):
        return {"species": self.species, "level": self.level, "xp": self.xp, "hp": self.hp,
                "status": self.status, "ivs": self.ivs, "nickname": self.nickname,
                "moves": self.moves}

    @classmethod
    def from_dict(cls, d):
        c = cls(d["species"], d["level"], ivs=d["ivs"], nickname=d.get("nickname"))
        c.xp = d["xp"]
        c.hp = d["hp"]
        c.status = d.get("status")
        c.moves = [dict(m) for m in d["moves"]]
        return c
