"""One Wildling: six stats, personality, potential, talents, voice, friendship, and how it grows."""
import random

from .data.items import ITEMS
from .data.moves import MOVES
from .data.species import SPECIES, LEGENDARY, evo_by_item, evo_by_level, family, learnset
from .data.traits import ABILITIES, KINDS, MARKS, PERSONALITIES, STATS, TALENT_LEVELS, TALENTS, VOICES, abilities, size_word

STATUS_NAMES = {"burn": "Burned", "poison": "Poisoned", "para": "Paralysed", "sleep": "Asleep", "chill": "Chilled"}
STATUS_SHORT = {"burn": "BRN", "poison": "PSN", "para": "PAR", "sleep": "SLP", "chill": "CHL"}
MAX_LEVEL = 100
RARE_CHANCE = 1 / 420
_base = {}


def xp_for_level(level):
    return int(0.75 * level ** 3) if level > 1 else 0


def base_stats(name):
    """Six base values from the four of the species: attackers lean towards the kind of moves they learn."""
    b = _base.get(name)
    if b is None:
        sp = SPECIES[name]
        hp, atk, df, spd = sp["base"]
        phys = spec = 0.1
        for lv, mv in learnset(name):
            m = MOVES[mv]
            if m["power"] >= 60 and m["type"] in sp["types"]:
                if m["cat"] == "phys":
                    phys += m["power"]
                else:
                    spec += m["power"]
        k = phys / (phys + spec)
        soft = {"MYSTIC", "SPIRIT", "FROST", "WATER", "GRASS", "GALE"}
        hard = {"STONE", "METAL", "EARTH", "BUG", "BRAWL"}
        d = sum((t in hard) - (t in soft) for t in sp["types"]) / len(sp["types"]) * 0.13
        d += ((sp["num"] * 7) % 5 - 2) * 0.02
        b = _base[name] = (hp, round(atk * (0.74 + 0.36 * k)), round(df * (1 + d)), round(atk * (1.1 - 0.36 * k)), round(df * (1 - d)), spd)
    return b


def yields_xp(c):
    return SPECIES[c.species]["xp"]


class Creature:
    counter = 0

    def __init__(self, species, level, potential=None, smart=False, rare=None, rng=random, ability=None, luck=1.0):
        self.species, self.level = species, max(1, min(MAX_LEVEL, int(level)))
        self.nickname = None
        top = species in LEGENDARY
        self.pot = list(potential) if potential else [rng.randint(6 if top else 0, 15) for _ in range(6)]
        self.rare = (rng.random() < RARE_CHANCE * luck) if rare is None else bool(rare)
        self.pers = rng.choice(list(PERSONALITIES))
        ab = abilities(species)
        self.ability = ability or (ab[-1] if len(ab) > 2 and rng.random() < 0.12 else rng.choice(ab[:2]))
        self.voice = rng.randrange(4)
        self.size = round(max(0.8, min(1.25, rng.gauss(1.0, 0.075))), 3)
        self.talents = [-1] * 5
        self.item = None
        self.bond = 60
        self.mark = ""
        self.fav = False
        self.orb = "Bond Orb"
        self.met = None                  # [place, level, day]
        self.uid = rng.getrandbits(40)
        self.wins = 0
        self.taught = []
        self.xp = xp_for_level(self.level)
        self.status, self.sleep_turns = None, 0
        self.moves = []
        for lv, mv in learnset(species):
            if lv <= self.level and mv not in [m["name"] for m in self.moves]:
                self.moves.append({"name": mv, "pp": MOVES[mv]["pp"]})
        self.moves = self.moves[-4:]
        if smart:
            self.pick_smart_moves()
        elif not any(MOVES[m["name"]]["power"] for m in self.moves):
            self.moves[0] = {"name": learnset(species)[0][1], "pp": 30}
        self.hp = self.max_hp

    # ---------------------------------------------------------- derived
    @property
    def data(self):
        return SPECIES[self.species]

    @property
    def name(self):
        return self.nickname or self.species

    @property
    def types(self):
        return SPECIES[self.species]["types"]

    @property
    def fainted(self):
        return self.hp <= 0

    def talent(self, tier, option):
        return self.talents[tier] == option

    def stat(self, k):
        i = STATS.index(k)
        b = base_stats(self.species)[i]
        v = (2 * b + self.pot[i]) * self.level / 100
        up, down = PERSONALITIES[self.pers][:2]
        f = (1.1 if up == k else 1.0) * (0.9 if down == k else 1.0)
        t = self.talents
        if k == "hp":
            f *= 1.12 if t[0] == 1 else 1.0
            return max(1, int((v * 1.35 + self.level + 12) * f))
        if k in ("atk", "mag") and t[0] == 0 or k == "spd" and t[0] == 2 or k in ("def", "res") and t[1] == 1:
            f *= 1.08
        if self.item:
            f *= ITEMS[self.item].get("stat", {}).get(k, 1.0)
        return max(1, int((v + 5) * f))

    @property
    def max_hp(self):
        return self.stat("hp")

    @property
    def hearts(self):
        return 5 if self.bond >= 250 else 4 if self.bond >= 200 else 3 if self.bond >= 140 else 2 if self.bond >= 90 else 1 if self.bond >= 45 else 0

    @property
    def stars(self):
        """Potential as 0..5 stars."""
        s = sum(self.pot)
        return 5 if s >= 78 else 4 if s >= 64 else 3 if s >= 50 else 2 if s >= 36 else 1 if s >= 22 else 0

    @property
    def kind(self):
        return KINDS.get(SPECIES[self.species]["look"]["plan"], "field")

    @property
    def title(self):
        return MARKS.get(self.mark, "")

    @property
    def size_word(self):
        return size_word(self.size)

    @property
    def voice_name(self):
        return VOICES[self.voice]

    def power_rating(self):
        return int(sum(self.stat(s) for s in STATS) * (0.7 + self.level / 200))

    def xp_progress(self):
        lo, hi = xp_for_level(self.level), xp_for_level(self.level + 1)
        return 1.0 if self.level >= MAX_LEVEL else max(0.0, min(1.0, (self.xp - lo) / max(1, hi - lo)))

    def xp_to_next(self):
        return max(0, xp_for_level(self.level + 1) - self.xp) if self.level < MAX_LEVEL else 0

    def has_move(self, name):
        return any(m["name"] == name for m in self.moves)

    def free_talents(self):
        """Tiers that are open but not chosen yet."""
        return [i for i, lv in enumerate(TALENT_LEVELS) if self.level >= lv and self.talents[i] < 0]

    def auto_talents(self, rng=random):
        for i in self.free_talents():
            self.talents[i] = rng.randrange(3)
        return self

    # ---------------------------------------------------------- moves
    def pick_smart_moves(self):
        """What a thoughtful trainer would teach: strong attacks of different types and one helpful move."""
        known = list(dict.fromkeys(mv for lv, mv in learnset(self.species) if lv <= self.level))
        b = base_stats(self.species)

        def score(m):
            mv = MOVES[m]
            fit = (b[1] if mv["cat"] == "phys" else b[3]) / max(b[1], b[3])
            return mv["power"] * (1.35 if mv["type"] in self.types else 1) * fit * (mv["acc"] or 100) / 100 + 6 * mv.get("priority", 0)

        attacks = sorted((m for m in known if MOVES[m]["power"]), key=lambda m: -score(m))
        helps = [m for m in known if not MOVES[m]["power"] and m not in ("Brace", "Stand Guard", "Cheer On", "Discord")]
        chosen, types = [], set()
        for m in attacks:
            if len(chosen) < 3 and MOVES[m]["type"] not in types and score(m) > 25:
                chosen.append(m)
                types.add(MOVES[m]["type"])
        for m in attacks:
            if len(chosen) < 3 and m not in chosen:
                chosen.append(m)
        if helps:
            chosen.append(helps[-1])
        for m in attacks:
            if len(chosen) < 4 and m not in chosen:
                chosen.append(m)
        self.moves = [{"name": m, "pp": MOVES[m]["pp"]} for m in chosen[:4]] or [{"name": "Bump", "pp": 35}]

    def set_moves(self, names):
        self.moves = [{"name": m, "pp": MOVES[m]["pp"]} for m in names[:4]]
        return self

    def learn(self, move, slot=None):
        e = {"name": move, "pp": MOVES[move]["pp"]}
        if slot is None:
            if len(self.moves) >= 4:
                return False
            self.moves.append(e)
        else:
            self.moves[slot] = e
        return True

    def can_learn(self, move):
        """Can this one read that music sheet?"""
        mv = MOVES[move]
        if move in [m for _, m in learnset(self.species)] or mv["type"] in self.types or mv["type"] == "NORMAL":
            return True
        near = {"FIRE": ("DRAKE", "STONE"), "WATER": ("FROST", "DRAKE"), "GRASS": ("BUG", "EARTH"), "VOLT": ("METAL", "GALE"), "STONE": ("EARTH", "METAL", "BRAWL"),
                "EARTH": ("STONE", "BRAWL", "METAL"), "GALE": ("DRAKE", "BUG", "NORMAL"), "FROST": ("WATER",), "TOXIC": ("BUG", "SHADE"), "BRAWL": ("NORMAL", "EARTH", "FIRE"),
                "METAL": ("STONE", "VOLT"), "SHADE": ("SPIRIT", "TOXIC"), "MYSTIC": ("SPIRIT", "NORMAL"), "SPIRIT": ("SHADE", "MYSTIC"), "DRAKE": ("FIRE",), "BUG": ("GRASS",)}
        return any(t in near.get(mv["type"], ()) for t in self.types)

    def reminder(self):
        """Moves it knew once or could know by now."""
        have = [m["name"] for m in self.moves]
        return [m for m in dict.fromkeys([mv for lv, mv in learnset(self.species) if lv <= self.level] + self.taught) if m not in have]

    # ---------------------------------------------------------- care and growth
    def heal_full(self):
        self.hp = self.max_hp
        self.status, self.sleep_turns = None, 0
        for m in self.moves:
            m["pp"] = MOVES[m["name"]]["pp"]

    def add_bond(self, n):
        if n > 0:
            n *= (1.25 if self.pers == "Cheerful" else 1) * (ITEMS[self.item].get("bond", 1) if self.item else 1)
        old = self.hearts
        self.bond = max(0, min(255, self.bond + int(round(n))))
        return self.hearts > old

    def gain_xp(self, amount):
        """Adds experience; returns events: ("level", n), ("learn", move), ("talent", tier)."""
        ev = []
        if self.level >= MAX_LEVEL:
            return ev
        self.xp += int(amount)
        while self.level < MAX_LEVEL and self.xp >= xp_for_level(self.level + 1):
            old = self.max_hp
            self.level += 1
            if self.hp > 0:
                self.hp += self.max_hp - old
            self.add_bond(2)
            ev.append(("level", self.level))
            for lv, mv in learnset(self.species):
                if lv == self.level and not self.has_move(mv):
                    ev.append(("learn", mv))
            if self.level in TALENT_LEVELS:
                ev.append(("talent", TALENT_LEVELS.index(self.level)))
        return ev

    def evolve_target(self, phase="day", weather="", zone=""):
        if self.item and ITEMS[self.item].get("stay"):
            return None
        return evo_by_level(self.species, self.level, phase, self.hearts, weather, zone)

    def evolve(self, target):
        """Returns moves the new form learns at this level."""
        old_hp, old = self.max_hp, abilities(self.species)
        slot = old.index(self.ability) if self.ability in old else 0
        self.species = target
        ab = abilities(target)
        self.ability = self.ability if self.ability in ab else ab[min(slot, len(ab) - 1)]
        if self.hp > 0:
            self.hp = max(1, self.hp + self.max_hp - old_hp)
        self.add_bond(10)
        return [mv for lv, mv in learnset(target) if lv == self.level and not self.has_move(mv)]

    # ---------------------------------------------------------- saving
    def to_dict(self):
        d = {"s": self.species, "l": self.level, "x": self.xp, "h": self.hp, "p": self.pot, "pe": self.pers, "a": self.ability, "v": self.voice,
             "z": self.size, "b": self.bond, "u": self.uid, "o": self.orb, "m": [[m["name"], m["pp"]] for m in self.moves]}
        for k, v, empty in (("n", self.nickname, None), ("r", self.rare, False), ("t", self.talents, [-1] * 5), ("i", self.item, None), ("k", self.mark, ""),
                            ("f", self.fav, False), ("st", self.status, None), ("sl", self.sleep_turns, 0), ("me", self.met, None), ("w", self.wins, 0),
                            ("ta", self.taught, [])):
            if v != empty:
                d[k] = v
        return d

    @classmethod
    def from_dict(cls, d):
        c = cls(d["s"], d["l"], potential=d["p"], rare=d.get("r", False), ability=d["a"])
        c.xp, c.pers, c.voice, c.size, c.bond, c.uid, c.orb = d["x"], d["pe"], d["v"], d["z"], d["b"], d["u"], d.get("o", "Bond Orb")
        c.moves = [{"name": m, "pp": pp} for m, pp in d["m"] if m in MOVES] or c.moves
        c.nickname, c.talents, c.item, c.mark, c.fav = d.get("n"), list(d.get("t", [-1] * 5)), d.get("i"), d.get("k", ""), d.get("f", False)
        c.status, c.sleep_turns, c.met, c.wins, c.taught = d.get("st"), d.get("sl", 0), d.get("me"), d.get("w", 0), list(d.get("ta", []))
        if c.ability not in ABILITIES:
            c.ability = abilities(c.species)[0]
        if c.item not in ITEMS:
            c.item = None
        c.hp = min(d["h"], c.max_hp)
        return c


# ---------------------------------------------------------------- eggs
def can_pair(a, b):
    """(yes or no, why)."""
    if a is b:
        return False, "It needs company."
    if a.species in LEGENDARY or b.species in LEGENDARY:
        return False, "Songs like that are sung only once."
    if family(a.species)[0] == family(b.species)[0]:
        return (True, "They hum the same tune.") if a.voice != b.voice else (False, "They have the same voice and keep singing over each other.")
    if a.kind != b.kind:
        return False, "They do not understand each other's songs."
    if a.voice == b.voice:
        return False, "They have the same voice and keep singing over each other."
    return True, "Their voices go well together."


def make_egg(a, b, rng=random, luck=1.0):
    """The young one of two Wildlings: species of the first, the best of both."""
    pot = [rng.randint(0, 15) for _ in range(6)]
    for i in rng.sample(range(6), 3 + (rng.random() < 0.4)):
        pot[i] = rng.choice((a, b)).pot[i]
    c = Creature(family(a.species)[0], 1, potential=pot, luck=luck * (6 if a.rare or b.rare else 2), rng=rng)
    if rng.random() < 0.6:
        c.pers = rng.choice((a, b)).pers
    if a.ability in abilities(c.species) and rng.random() < 0.7:
        c.ability = a.ability
    c.size = round(max(0.8, min(1.25, (a.size + b.size) / 2 + rng.gauss(0, 0.05))), 3)
    own = [m for _, m in learnset(c.species)]
    gifts = [m["name"] for p in (a, b) for m in p.moves if MOVES[m["name"]]["power"] and m["name"] not in own and MOVES[m["name"]]["type"] in c.types + ["NORMAL"]]
    gifts += [m["name"] for m in b.moves if m["name"] in own]
    if gifts:
        mv = rng.choice(gifts)
        if not c.has_move(mv):
            c.taught.append(mv)
            c.learn(mv, None if len(c.moves) < 4 else 3)
    c.mark, c.bond = "egg", 120
    return c


# ---------------------------------------------------------------- using items on a Wildling (outside battle and inside)
def can_use(item, c, battle=False):
    """(yes or no, why not)."""
    d = ITEMS[item]
    k = d["kind"]
    if k == "heal":
        return (False, "It has fainted.") if c.fainted else (c.hp < c.max_hp, "%s is in the best of health." % c.name)
    if k == "cure":
        return bool(c.status) and not c.fainted, "%s has no ailment." % c.name
    if k == "revive":
        return c.fainted, "%s is wide awake." % c.name
    if k == "pp":
        return any(m["pp"] < MOVES[m["name"]]["pp"] for m in c.moves), "%s has plenty of breath." % c.name
    if k in ("boost", "harmony"):
        return battle and not c.fainted, "That only helps in a battle."
    if battle:
        return False, "Not in the middle of a battle!"
    if k == "crystal":
        return bool(evo_by_item(c.species, item)), "%s looks at it politely. Nothing happens." % c.name
    if k == "level":
        return c.level < MAX_LEVEL, "%s has learned everything there is." % c.name
    if k == "bond":
        return c.bond < 255, "%s could not like you any more than it does." % c.name
    if k == "respec":
        return any(t >= 0 for t in c.talents), "%s has not chosen any talents yet." % c.name
    if k == "ability":
        return len(abilities(c.species)) > 1, "%s's voice cannot change." % c.name
    if k == "potential":
        return any(p < 15 for p in c.pot), "%s is already perfect." % c.name
    if k == "mood":
        return True, ""
    if k == "sheet":
        if c.has_move(d["move"]):
            return False, "%s already knows %s." % (c.name, d["move"])
        return c.can_learn(d["move"]), "%s cannot read this sheet." % c.name
    if k == "held":
        return True, ""
    return False, "That is not for Wildlings."


def apply_item(item, c, rng=random):
    """Uses a simple item on a Wildling; returns the message. Level, sheet and crystal are handled by the menus."""
    d = ITEMS[item]
    k = d["kind"]
    if k == "heal":
        old = c.hp
        c.hp = min(c.max_hp, c.hp + d["amount"])
        return "%s got %d HP back." % (c.name, c.hp - old)
    if k == "cure":
        c.status, c.sleep_turns = None, 0
        return "%s feels fine again." % c.name
    if k == "revive":
        c.hp, c.status = max(1, int(c.max_hp * d["amount"])), None
        return "%s opens its eyes!" % c.name
    if k == "pp":
        for m in c.moves:
            m["pp"] = min(MOVES[m["name"]]["pp"], m["pp"] + d["amount"])
        return "%s takes a deep breath." % c.name
    if k == "bond":
        return "%s munches happily." % c.name + (" It has grown fonder of you!" if c.add_bond(d["amount"]) else "")
    if k == "respec":
        c.talents = [-1] * 5
        return "%s's talents are open again." % c.name
    if k == "ability":
        ab = abilities(c.species)
        c.ability = ab[(ab.index(c.ability) + 1) % len(ab)] if c.ability in ab else ab[0]
        return "%s's ability is now %s." % (c.name, c.ability)
    if k == "potential":
        c.pot = [min(15, p + d["amount"]) for p in c.pot]
        return "%s glows from the inside." % c.name
    if k == "mood":
        c.pers = rng.choice([p for p in PERSONALITIES if p != c.pers])
        return "%s seems %s now." % (c.name, c.pers.lower())
    return ""
