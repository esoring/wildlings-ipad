"""The battle itself, without any pictures: teams go in, actions go in, events come out.

Two sides with one or two places each. Every place belongs to a team, so a friend can stand next to the player.
turn(actions) plays one round and returns events (dicts with "e" = kind) that the scene shows one after another.
All chance comes from self.rng, so a battle can be repeated exactly.
"""
import random

from ..creature import MAX_LEVEL, RARE_CHANCE, xp_for_level, yields_xp
from ..data.items import ITEMS
from ..data.moves import MOVES, STAT_WORDS
from ..data.species import LEGENDARY
from ..data.traits import ABILITIES
from . import rules as R

GASP = {"name": "Last Gasp", "pp": 99}
STATUS_TEXT = {"burn": "%s was burned!", "poison": "%s was poisoned!", "para": "%s is paralysed! It may be too stiff to move.",
               "sleep": "%s fell asleep!", "chill": "%s is chilled to the bone!"}
WEATHER_START = {"sunny": "The sun comes out!", "rain": "It starts to rain!", "storm": "A thunderstorm breaks loose!", "snow": "Snow begins to fall!",
                 "fog": "Thick fog rolls in!", "sand": "A sandstorm rises!", "ash": "Ash rains from the sky!"}
WEATHER_END = {"sunny": "The sun hides again.", "rain": "The rain stops.", "storm": "The storm moves on.", "snow": "The snow stops.", "fog": "The fog lifts.",
               "sand": "The sand settles.", "ash": "The ash settles."}
DIFFICULTY = {"story": (0.75, 1.15), "normal": (1.0, 1.0), "hard": (1.12, 0.95)}     # damage of foes, damage of the player's side


class Team:
    """Someone with Wildlings: the player, a friend, a trainer, or the wild."""

    def __init__(self, name, members, look=None, ai=1, human=False, wild=False, items=(), talks=None, crescendo=False, limit=6):
        self.name, self.members, self.look = name, list(members), look
        self.ai, self.human, self.wild = ai, human, wild
        self.items = list(items)            # names of care items a trainer may use
        self.talks = talks or {}
        self.crescendo = crescendo
        self.met = set()                    # uids of its members that took part

    def alive(self):
        return [m for m in self.members if not m.fainted]


class Fighter:
    def __init__(self, battle, c, side, pos, team, boss=None):
        self.b, self.c, self.side, self.pos, self.team = battle, c, side, pos, team
        self.stages = dict.fromkeys(("atk", "def", "mag", "res", "spd", "acc", "eva", "crit"), 0)
        self.turn_in = battle.round
        self.guard = self.cover = self.flinch = False
        self.chain = 0                      # Braces in a row
        self.last = None                    # name of its last move
        self.boss = boss
        self.young = min(1.0, 0.55 + c.level / 100)     # legends are grown up from the start, the teams they meet early are not
        self.scale = boss.get("hp", 1.0) * self.young if boss else 1.0
        self.acts = boss.get("acts", 1) if boss else 1
        self.shield = self.shield_max = boss.get("shield", 0) if boss else 0
        self.phase = 0
        self.dazed = False
        self.types = list(c.types)
        self.name = c.name

    @property
    def at(self):
        return self.side, self.pos

    @property
    def max_hp(self):
        return int(self.c.max_hp * self.scale)

    @property
    def hp(self):
        return self.c.hp

    @property
    def down(self):
        return self.c.hp <= 0

    @property
    def ab(self):
        return ABILITIES.get(self.c.ability, {})

    @property
    def held(self):
        return ITEMS[self.c.item] if self.c.item else {}

    @property
    def used(self):
        return self.b.used.setdefault(self.c.uid, set())

    def once(self, key):
        """True the first time in this battle."""
        if key in self.used:
            return False
        self.used.add(key)
        return True

    def stat(self, k, ignore=0):
        """ignore: 1 = no raises, -1 = no drops (critical hits look past them)."""
        n = self.stages[k]
        if ignore == 1:
            n = min(0, n)
        elif ignore == -1:
            n = max(0, n)
        v = self.c.stat(k) * R.stage(n)
        if self.b.buff(self) == "power" and k in ("atk", "mag") or self.b.buff(self) == "guard" and k in ("def", "res") or self.b.buff(self) == "speed" and k == "spd":
            v *= 1.1
        if k == "spd":
            if self.c.status == "para":
                v *= 0.5
            elif self.c.status == "chill":
                v *= 0.7
            v *= self.ab.get("weather_spd", {}).get(self.b.weather, 1.0)
        if k == "atk" and self.c.status == "burn":
            v *= 0.72
        return v

    def low(self):
        return self.hp * 3 <= self.max_hp


class Battle:
    def __init__(self, ours, theirs, size=1, kind="wild", weather="clear", phase="day", terrain="meadow", rng=None, difficulty="normal",
                 harmony=0, can_run=True, can_catch=None, first=None, boss=None, buffs=(), catch_bonus=1.0, team_xp=True, xp_target=None, cap=MAX_LEVEL, no_items=False,
                 seen=None, story=None, coins=0):
        """ours, theirs: list of teams (one or two). size: places on each side, or (ours, theirs).
        first: "us" / "them" when one side was surprised. boss: dict for the foe in place 0."""
        self.rng = rng or random.Random()
        self.kind = kind
        self.teams = (list(ours), list(theirs))
        self.size = (size, size) if isinstance(size, int) else tuple(size)
        self.weather, self.weather_turns, self.base_weather = weather, 0, weather
        self.phase, self.terrain = phase, terrain
        self.difficulty = difficulty
        self.gauge = [min(R.GAUGE, harmony), 0]
        self.can_run = can_run
        self.can_catch = kind == "wild" if can_catch is None else can_catch
        self.first = first
        self.boss = dict(boss, _in=False) if boss else None      # a copy: the same fight may be tried again
        self.buffs = set(buffs)
        self.catch_bonus = catch_bonus
        self.team_xp, self.xp_target, self.cap, self.no_items = team_xp, xp_target, cap, no_items
        self.coins = coins
        self.seen = seen or set()           # species already befriended (for Prism Orbs)
        self.story = story or {}
        self.round = 0
        self.runs = 0
        self.used = {}
        self.echo = [None, None]            # last attacking type of each side: (type, place, round)
        self.place = [[None] * self.size[0], [None] * self.size[1]]
        self.result = None
        self.caught = None
        self.fell = []                      # foes that fainted, for rewards and statistics
        self.ev = []
        self.stats = {"combos": 0, "crits": 0, "cres": 0, "turns": 0, "lost": 0, "max_dmg": 0}
        self.levels = {}

    # ------------------------------------------------------------ helpers
    def out(self, e, **kw):
        kw["e"] = e
        self.ev.append(kw)

    def say(self, s, **kw):
        self.out("text", s=s, **kw)

    def flush(self):
        ev, self.ev = self.ev, []
        return ev

    def buff(self, f):
        """Dish buffs only help the player's own Wildlings."""
        if f.team.human:
            for b in ("power", "guard", "speed"):
                if b in self.buffs:
                    return b
        return None

    def team_of(self, side, pos):
        t = self.teams[side]
        return t[min(pos, len(t) - 1)]

    def fighters(self, side=None):
        return [f for s in ((0, 1) if side is None else (side,)) for f in self.place[s] if f and not f.down]

    def at(self, spot):
        return self.place[spot[0]][spot[1]]

    def partner(self, f):
        for g in self.place[f.side]:
            if g and g is not f and not g.down:
                return g
        return None

    def bench(self, side, pos):
        """Members that could take this place: [(index, creature)]."""
        t = self.team_of(side, pos)
        out = [f.c for f in self.place[side] if f and not f.down]
        return [(i, m) for i, m in enumerate(t.members) if not m.fainted and m not in out]

    def note(self, side, n):
        if side == 0 or any(t.crescendo for t in self.teams[1]):
            old = self.gauge[side]
            self.gauge[side] = max(0, min(R.GAUGE, old + n))
            if self.gauge[side] != old:
                self.out("gauge", side=side, n=self.gauge[side])

    # ------------------------------------------------------------ start and entering
    def start(self):
        """Everybody walks on. Returns events."""
        for side in (1, 0):
            for pos in range(self.size[side]):
                b = self.bench(side, pos)
                if b:
                    self._enter(side, pos, b[0][1], start=True)
        for f in sorted(self.fighters(), key=lambda f: -f.stat("spd")):
            self._arrive(f)
        if self.first == "us":
            self.say("You took them by surprise!")
        elif self.first == "them":
            self.say("They caught you off guard!")
        return self.flush()

    def _enter(self, side, pos, c, start=False):
        team = self.team_of(side, pos)
        boss = self.boss if side == 1 and pos == 0 and self.boss and not any(x.get("_in") for x in (self.boss,)) else None
        f = Fighter(self, c, side, pos, team, boss)
        if boss:
            boss["_in"] = True
            c.hp = f.max_hp
        self.place[side][pos] = f
        team.met.add(c.uid)
        self.out("enter", at=(side, pos), c=c, start=start, team=team, boss=bool(boss))
        return f

    def _arrive(self, f):
        """Abilities that work on coming in."""
        ab = f.ab
        if ab.get("summon") and self.weather != ab["summon"]:
            self._show(f)
            self.set_weather(ab["summon"], 5)
        if ab.get("enter_foe"):
            self._show(f)
            for g in self.fighters(1 - f.side):
                self.change(g, ab["enter_foe"], by=f)
        if ab.get("enter_self"):
            self._show(f)
            self.change(f, ab["enter_self"], by=f)
        if ab.get("note") and f.once("note"):
            self._show(f)
            self.note(f.side, ab["note"])
        if f.c.talent(3, 2) and f.once("chord"):
            self.note(f.side, 1)

    def _show(self, f):
        self.out("ability", at=f.at, s=f.c.ability)

    def needed(self):
        """Places that need a new fighter: [(side, pos)]."""
        if self.result:
            return []
        return [(s, p) for s in (0, 1) for p in range(self.size[s])
                if (self.place[s][p] is None or self.place[s][p].down) and self.bench(s, p)]

    def replace(self, side, pos, index):
        """Send a member into an empty place. Returns events."""
        c = self.team_of(side, pos).members[index]
        self._arrive(self._enter(side, pos, c))
        return self.flush()

    # ------------------------------------------------------------ one round
    def turn(self, actions):
        """actions: {(side, pos): action or list of actions}. Missing ones are chosen by the computer."""
        self.round += 1
        self.stats["turns"] += 1
        todo = []
        for f in self.fighters():
            f.guard = f.cover = f.flinch = False
            if (self.first == "us" and f.side == 1 or self.first == "them" and f.side == 0) and self.round == 1:
                continue
            a = actions.get(f.at)
            if a is None:
                from .ai import choose
                a = choose(self, f)
            for k, one in enumerate(a if isinstance(a, list) else [a]):
                todo.append((f, one, k))
        order = sorted(todo, key=lambda x: (-self._prio(x[0], x[1]), x[2], -x[0].stat("spd"), self.rng.random()))
        for f, a, _ in order:
            if self.result:
                break
            if f.down or self.at(f.at) is not f:
                continue
            self._act(f, a)
            self._check_end()
        if not self.result:
            self._end_of_round()
            self._check_end()
        self.first = None
        return self.flush()

    def _prio(self, f, a):
        d = a["do"]
        if d in ("run", "orb", "item"):
            return 20
        if d == "switch":
            return 15
        if d == "move":
            m = self.move_of(f, a["i"])
            p = MOVES[m["name"]].get("priority", 0)
            return p - (0.5 if f.ab.get("slow_last") else 0)
        return 0

    def move_of(self, f, i):
        ms = f.c.moves
        if not any(m["pp"] > 0 for m in ms):
            return GASP
        return ms[i % len(ms)]

    def _act(self, f, a):
        d = a["do"]
        if f.dazed and d == "move":
            f.dazed = False
            self.say("%s is still dazed!" % f.name)
            return
        if d == "move":
            self._use(f, a)
        elif d == "switch":
            self._switch(f, a["to"])
        elif d == "item":
            self._item(f, a)
        elif d == "orb":
            self._orb(f, a)
        elif d == "run":
            self._run(f)

    def _switch(self, f, index):
        c = f.team.members[index]
        if c.fainted or any(g and g.c is c for g in self.place[f.side]):
            return
        self.out("leave", at=f.at, c=f.c, how="back", team=f.team)
        self._arrive(self._enter(f.side, f.pos, c))

    def _run(self, f):
        self.runs += 1
        foe = max((g.stat("spd") for g in self.fighters(1)), default=1)
        chance = 0.55 + 0.35 * (f.stat("spd") / max(1, foe) - 0.6) + 0.25 * (self.runs - 1)
        if not self.can_run:
            self.say("There is no way out!")
        elif self.rng.random() < chance:
            self.result = "run"
            self.say("Got away safely!")
        else:
            self.say("Could not get away!")

    # ------------------------------------------------------------ items and orbs
    def _item(self, f, a):
        name, d = a["item"], ITEMS[a["item"]]
        who = f.team.members[a["on"]] if "on" in a else f.c
        g = next((x for x in self.place[f.side] if x and x.c is who), None)
        self.out("item", at=f.at, item=name, on=who.uid, who=f.team.name)
        self.say("%s used %s." % ("You" if f.team.human else f.team.name, name))
        k = d["kind"]
        if k in ("heal", "revive"):
            top = g.max_hp if g else who.max_hp
            who.hp = min(top, max(0, who.hp) + d["amount"]) if k == "heal" else max(1, int(top * d["amount"]))
            if g:
                self.out("heal", at=g.at, hp=who.hp)
        elif k == "cure":
            self._cure(who, g)
        elif k == "pp":
            for m in who.moves:
                m["pp"] = min(MOVES[m["name"]]["pp"], m["pp"] + d["amount"])
        elif k == "boost" and g:
            self.change(g, d["stat"], by=g)
        elif k == "harmony":
            self.note(f.side, d["amount"])

    def _cure(self, c, f=None):
        if c.status:
            c.status, c.sleep_turns = None, 0
            if f:
                self.out("status", at=f.at, st=None)

    def catch_chance(self, item, f):
        """0..1 for throwing this orb at a wild Wildling now."""
        d, c = ITEMS[item], f.c
        if d["mult"] >= 255:
            return 1.0
        mult, sp = d["mult"], d.get("special")
        if sp == "swift" and self.round == 0:
            mult = 4.0
        elif sp == "moon" and (self.phase in ("night", "dusk") or self.terrain in ("cave", "ice", "ruins")):
            mult = 2.8
        elif sp == "prism" and c.species not in self.seen:
            mult = 2.4
        elif sp == "tide" and ("WATER" in c.types or c.mark == "fish"):
            mult = 2.8
        elif sp == "sleep" and c.status == "sleep":
            mult = 3.2
        elif sp == "patience":
            mult = min(3.5, 1.0 + 0.3 * self.round)
        p = (c.data["catch"] / 255) ** 0.75 * (1 - 0.72 * c.hp / f.max_hp) * mult
        p *= 1.9 if c.status == "sleep" else 1.4 if c.status else 1.0
        p *= max(0.65, 1.22 - c.level / 130)
        # surroundings: night makes the creatures of the day drowsy and the other way round, rough weather makes them glad of a roof
        day = "GRASS" in c.types or "BUG" in c.types
        dark = "SHADE" in c.types or "SPIRIT" in c.types
        if self.phase == "night" and day or self.phase == "day" and dark:
            p *= 1.2
        if self.weather in ("rain", "storm", "snow", "sand", "ash") and R.weather_power(self.weather, c.types[0]) <= 1:
            p *= 1.15
        p *= self.catch_bonus * (1.25 if "catch" in self.buffs else 1.0) * {"story": 1.3, "hard": 0.9}.get(self.difficulty, 1.0)
        return max(0.004, min(1.0, p * 1.05))

    def _orb(self, f, a):
        g = self.at(a["t"])
        if not g or g.down:
            g = next(iter(self.fighters(1)), None)
            if not g:
                return
        p = self.catch_chance(a["item"], g)
        step = p ** (1 / 3)
        shakes = 0
        while shakes < 3 and self.rng.random() < step:
            shakes += 1
        ok = shakes == 3
        self.out("orb", at=g.at, item=a["item"], shakes=shakes, ok=ok, c=g.c)
        if ok:
            self.caught = g.c
            g.c.orb = a["item"]
            if ITEMS[a["item"]].get("special") == "home":
                g.c.bond = max(g.c.bond, 130)
                g.c.hp, g.c.status = g.c.max_hp, None
            self.place[1][g.pos] = None
            self._xp(g, 0.7)
            if not self.fighters(1):
                self.result = "caught"
            else:
                self.teams[1][min(g.pos, len(self.teams[1]) - 1)].members.remove(g.c)

    # ------------------------------------------------------------ using a move
    def targets(self, f, name, aim=None):
        """Fighters a move will hit."""
        m = MOVES[name]
        foes = self.fighters(1 - f.side)
        if m["cat"] == "status" and not any(k in m for k in ("status", "foe_stat")):
            return []
        if m.get("spread") == "all":
            p = self.partner(f)
            return foes + ([p] if p else [])
        if m.get("spread") == "foes":
            return foes
        g = self.at(aim) if aim else None
        if g is None or g.down or g is f:
            g = self.rng.choice(foes) if foes else None
        return [g] if g else []

    def combo(self, f, name):
        """The duo combo this move would finish right now, or None."""
        m, e = MOVES[name], self.echo[f.side]
        if not m["power"] or not e or self.round - e[2] > 1:
            return None
        return R.combo_for(e[0], m["type"])

    def _can_move(self, f):
        c = f.c
        if f.flinch:
            self.say("%s hesitated!" % f.name)
            return False
        if c.status == "sleep":
            c.sleep_turns -= 2 if f.ab.get("sleeper") or f.c.talent(2, 1) else 1
            if c.sleep_turns <= 0:
                self._cure(c, f)
                self.say("%s woke up!" % f.name)
                return True
            self.say("%s is fast asleep." % f.name)
            if f.ab.get("sleeper"):
                self.heal(f, 0.12)
            return False
        if c.status == "para" and self.rng.random() < 0.2:
            self.say("%s is too stiff to move!" % f.name)
            return False
        if c.status == "chill" and self.rng.random() < 0.12:
            self.say("%s is shivering too much!" % f.name)
            return False
        return True

    def _use(self, f, a):
        slot = self.move_of(f, a["i"])
        name, m = slot["name"], MOVES[slot["name"]]
        if not self._can_move(f):
            f.chain = 0
            return
        slot["pp"] = max(0, slot["pp"] - 1)
        cres = bool(a.get("cres")) and self.gauge[f.side] >= R.GAUGE
        if cres:
            self.gauge[f.side] = 0
            self.out("gauge", side=f.side, n=0)
            self.stats["cres"] += f.side == 0
        combo = self.combo(f, name)
        targets = self.targets(f, name, a.get("t"))
        if combo and combo.get("spread"):
            targets = self.fighters(1 - f.side)
        if cres and m["power"] and len(self.fighters(1 - f.side)) > 1 and m.get("spread") != "all":
            targets = self.fighters(1 - f.side)
        # someone steps in front
        if len(targets) == 1 and targets[0].side != f.side:
            g = self.partner(targets[0])
            if g and g.cover:
                targets = [g]
        self.out("move", at=f.at, m=name, to=[g.at for g in targets], cres=cres, combo=combo, c=f.c)
        f.last = name
        if m["power"]:
            f.chain = 0
            self.echo[f.side] = None if combo else (m["type"], f.pos, self.round)
            if combo:
                self.stats["combos"] += f.side == 0
                self.note(f.side, 1)
            self._attack(f, name, m, targets, cres, combo)
        else:
            self._help(f, name, m, targets, cres)

    def _sure(self, f, m):
        return m["acc"] is None or any(w in (self.weather, self.phase) for w in m.get("sure", ()))

    def _misses(self, f, g, m):
        if self._sure(f, m):
            return False
        acc = m["acc"] / 100 * R.stage_acc(f.stages["acc"]) / R.stage_acc(g.stages["eva"]) * f.ab.get("acc", 1.0)
        acc *= 1.1 if f.c.talent(1, 2) else 1.0
        if self.weather == "fog" and "fog" not in f.ab.get("weather_spd", {}):
            acc *= 0.88
        return self.rng.random() >= acc

    def damage(self, f, g, name, cres=False, combo=None, crit=False, roll=None, spread=False):
        """Damage of a hit, plus its effectiveness."""
        m = MOVES[name]
        t = m["type"]
        eff = R.effect(t, g.types)
        if g.ab.get("absorb") == t:
            return 0, 0.0
        if eff == 0:
            return 0, 0.0
        a, d = ("atk", "def") if m["cat"] == "phys" else ("mag", "res")
        A, D = f.stat(a, -1 if crit else 0), g.stat(d, 1 if crit else 0)
        p = m["power"]
        if m.get("duet") and self.partner(f) and MOVES.get(self.partner(f).last or "", {}).get("duet"):
            p *= 2
        v = (0.4 * f.c.level + 2) * p * A / max(1, D) / 50 + 2
        v *= R.STAB if t in f.types else 1.0
        v *= eff
        w = R.weather_power(self.weather, t)
        if w < 1 and f.held.get("cape"):
            w = 1
        v *= w
        if t in R.TERRAIN.get(self.terrain, ("", ()))[1]:
            v *= R.TERRAIN_POWER
        if t in R.TIME_BONUS.get(self.phase, ()):
            v *= 1.1
        for cond, k in m.get("boost", {}).items():
            if cond in (self.weather, self.phase) or cond == "night" and self.phase == "dusk":
                v *= 1 + (k - 1) * 0.8
        v *= self._own_factors(f, t, combo) * self._foe_factors(g, m, t, eff)
        if combo:
            v *= combo["power"] * f.ab.get("combo", 1.0) * f.held.get("combo", 1.0) * (1.2 if f.c.talent(2, 0) else 1.0)
        if cres:
            v *= R.CRESCENDO * f.held.get("crescendo", 1.0)
        if crit:
            v *= R.CRIT * f.held.get("critdmg", 1.0)
        if spread:
            v *= 0.8
        if f.boss:
            v *= R.BOSS[f.acts] * f.young
        foe, own = DIFFICULTY[self.difficulty]
        v *= foe if f.side == 1 else own
        v *= roll if roll is not None else self.rng.uniform(0.88, 1.0)
        return max(1, int(v)), eff

    def _own_factors(self, f, t, combo):
        ab, k = f.ab, 1.0
        k *= ab.get("power", {}).get(t, 1.0)
        if ab.get("low") == t and f.low():
            k *= 1.5
        if ab.get("stab") and t in f.types:
            k *= ab["stab"]
        k *= ab.get("slow_last", 1.0)
        if self.phase in ("night", "dusk"):
            k *= ab.get("night", 1.0)
        else:
            k *= ab.get("dawn", 1.0)
        c = f.c
        if c.talent(1, 0) and t in f.types:
            k *= 1.12
        if c.talent(4, 0):
            k *= 1.1
        if c.talent(2, 2) and self.round <= f.turn_in + 1:
            k *= 1.2
        h = f.held
        k *= h.get("power", {}).get(t, 1.0) * h.get("glass", 1.0)
        p = self.partner(f)
        if p:
            k *= p.ab.get("aura", 1.0) * (1.12 if p.c.talent(4, 2) else 1.0)
        return k

    def _foe_factors(self, g, m, t, eff):
        ab, k = g.ab, 1.0
        taken = ab.get("taken", {})
        k *= taken.get(t, 1.0) * taken.get(m["cat"], 1.0)
        if ab.get("full_guard") and g.hp >= g.max_hp:
            k *= ab["full_guard"]
        k *= ab.get("weather_def", {}).get(self.weather, 1.0)
        if g.c.status == "chill" and t == "FROST":
            k *= 1.2
        p = self.partner(g)
        if p:
            k *= p.ab.get("shield", 1.0)
        if g.shield > 0:
            k *= 0.55
        if g.dazed:
            k *= 1.3
        if g.boss and self.round > R.TIRED:
            k *= 1 + 0.15 * (self.round - R.TIRED)
        return k

    def crit_chance(self, f, m):
        ch = 1 / 18 * (2.5 if m.get("crit") else 1.0) * f.ab.get("crit", 1.0) * f.held.get("crit", 1.0) * (1 + f.stages["crit"])
        ch *= 1.5 if f.c.talent(1, 2) else 1.0
        return ch * (1.25 if f.c.hearts >= 3 else 1.0)

    def _attack(self, f, name, m, targets, cres, combo):
        if not targets:
            self.say("But there was nobody there!")
            return
        dealt, hit_any, best = 0, False, 0
        many = len(targets) > 1
        for g in targets:
            if g.down:
                continue
            if g.guard and not cres:
                self.out("block", at=g.at)
                self.say("%s braced itself!" % g.name)
                continue
            if not cres and self._misses(f, g, m):
                self.out("miss", at=g.at)
                self.say("%s dodged it!" % g.name if many else "It missed!")
                continue
            if g.ab.get("absorb") == m["type"]:
                self._show(g)
                self.heal(g, 0.25)
                self.say("%s soaked it up!" % g.name)
                continue
            crit = not g.ab.get("nocrit") and self.rng.random() < self.crit_chance(f, m)
            dmg, eff = self.damage(f, g, name, cres, combo, crit, spread=many)
            if eff == 0:
                self.out("miss", at=g.at, none=True)
                self.say("It has no effect on %s." % g.name)
                continue
            dealt += self._hurt(f, g, dmg, eff, crit, m)
            hit_any = True
            best = max(best, eff)
            if crit:
                self.stats["crits"] += f.side == 0
        if not hit_any:
            return
        for g in targets:
            if not g.down:
                self._side_effects(f, g, m, combo, cres)
        if best > 1:
            self.note(f.side, 1)
        self._after_attack(f, m, dealt, combo)

    def _hurt(self, f, g, dmg, eff, crit, m):
        """Takes HP away, with everything that can stop the last blow."""
        c = g.c
        full = c.hp >= g.max_hp
        real = min(c.hp, dmg)
        c.hp -= real
        saved = ""
        if c.hp <= 0 and g.scale == 1.0:
            if full and g.ab.get("sturdy"):
                saved = g.c.ability
            elif g.c.talent(4, 1) and g.once("unshaken"):
                saved = "Unshaken"
            elif self.rng.random() * 100 < g.held.get("grit", 0):
                saved = c.item
            elif c.hearts >= 5 and g.team.human and self.rng.random() < 0.15:
                saved = "friendship"
            if saved:
                c.hp = 1
                real -= 1
        if f.side == 0:
            self.stats["max_dmg"] = max(self.stats["max_dmg"], real)
        self.out("hit", at=g.at, hp=c.hp, dmg=real, eff=eff, crit=crit, type=m["type"])
        if crit:
            self.say("A critical hit!", quick=True)
        if eff > 1.0:
            self.say("It's very effective!", quick=True, eff=1)
        elif eff < 1.0:
            self.say("It's not very effective...", quick=True, eff=-1)
        if saved:
            self.say("%s held on for you!" % g.name if saved == "friendship" else "%s held on with %s!" % (g.name, saved))
        if g.shield > 0 and (eff > 1 or crit or m.get("_cres")):
            self._crack(g)
        if g.boss:
            self._phases(g)
        if c.hp <= 0:
            self._faint(g, f)
        else:
            if eff > 1 and c.talent(3, 1):
                self.change(g, {"atk": 1, "mag": 1}, by=g, quiet=True)
            if g.ab.get("hit_boost") and self.rng.random() * 100 < g.ab.get("hit_chance", 100):
                self._show(g)
                self.change(g, g.ab["hit_boost"], by=g)
            self._when_low(g)
        return real

    def _crack(self, g):
        g.shield -= 1
        self.out("shield", at=g.at, n=g.shield, top=g.shield_max)
        if g.shield <= 0:
            g.dazed = True
            self.say(g.boss.get("break", "%s's shield is broken!") % g.name if "%s" in g.boss.get("break", "%s") else g.boss["break"], hold=True)
            self.note(0, 2)

    def _when_low(self, g):
        c = g.c
        if c.hp > 0 and g.low():
            if c.talent(3, 0) and g.once("second wind"):
                self.say("%s gets its second wind!" % g.name)
                self.heal(g, 0.25)
            if g.held.get("snack") and g.once("snack"):
                self.out("item", at=g.at, item=c.item, on=c.uid, who=g.name)
                self.say("%s nibbles something from its pouch." % g.name)
                self.heal(g, g.held["snack"])

    def _phases(self, g):
        ph = g.boss.get("phases", ())
        while g.phase < len(ph) and (g.c.hp <= g.max_hp * ph[g.phase]["at"]):
            p = ph[g.phase]
            if p.get("stop", True):
                g.c.hp = max(g.c.hp, max(1, int(g.max_hp * p["at"])))       # a phase cannot be skipped
            g.phase += 1
            self.out("phase", at=g.at, n=g.phase, hp=g.c.hp, id=p.get("id"))
            if p.get("text"):
                self.say(p["text"], hold=True)
            self._cure(g.c, g)
            for k in g.stages:
                g.stages[k] = max(0, g.stages[k])
            if p.get("types"):
                g.types = list(p["types"])
                self.out("types", at=g.at, types=g.types)
            if p.get("stat"):
                self.change(g, p["stat"], by=g)
            if p.get("weather"):
                self.set_weather(p["weather"], p.get("turns", 99))
            if p.get("moves"):
                g.c.set_moves(p["moves"])
            if p.get("shield"):
                g.shield = g.shield_max = p["shield"]
                self.out("shield", at=g.at, n=g.shield, top=g.shield_max)
            if p.get("acts"):
                g.acts = p["acts"]
            if p.get("help"):
                for t in self.teams[0]:
                    for m in t.alive():
                        m.hp = min(m.max_hp, m.hp + int(m.max_hp * p["help"]))
                for h in self.fighters(0):
                    self.out("heal", at=h.at, hp=h.hp)
            if p.get("join") and self.size[1] > 1 and self.place[1][1] is None:
                self.teams[1][-1].members.append(p["join"])
                self._arrive(self._enter(1, 1, p["join"]))
            g.dazed = False

    def _side_effects(self, f, g, m, combo, cres):
        luck = f.ab.get("luck", 1.0) * (1.5 if f.c.talent(4, 0) else 1.0) * (2.0 if cres else 1.0)
        rnd = self.rng.random
        if m.get("status") and rnd() * 100 < m["status"][1] * luck:
            self.afflict(g, m["status"][0], f)
        if combo and combo.get("status") and rnd() * 100 < combo["status"][1] * luck:
            self.afflict(g, combo["status"][0], f)
        if m.get("foe_stat") and rnd() * 100 < m.get("stat_chance", 100) * luck:
            self.change(g, m["foe_stat"], by=f)
        if combo and combo.get("foe"):
            self.change(g, combo["foe"], by=f)
        if m.get("touch") and not f.down:
            self._touched(f, g)

    def _touched(self, f, g):
        """Something may happen to whoever touches."""
        t = g.ab.get("touched")
        if t and not f.c.status and self.rng.random() * 100 < t[1]:
            self._show(g)
            self.afflict(f, t[0], g)
        if g.ab.get("thorns"):
            self._show(g)
            self.lose(f, g.ab["thorns"], "%s pricked itself!")

    def _after_attack(self, f, m, dealt, combo):
        if f.down:
            return
        dr = m.get("drain", 0) + f.ab.get("drain", 0) + f.held.get("drain", 0)
        if dr and dealt:
            self.heal(f, 0, max(1, int(dealt * dr)))
        if m.get("heal"):
            self.heal(f, m["heal"])
        if m.get("recoil"):
            self.lose(f, 0, "%s is hurt by the recoil!", max(1, int(dealt * m["recoil"])) if m["power"] else 1)
        if f.held.get("glass"):
            self.lose(f, 0.08, "%s's Glass Heart hurts a little.")
        if f.down:
            return
        if m.get("self_stat") and self.rng.random() * 100 < m.get("self_chance", 100):
            self.change(f, m["self_stat"], by=f)
        if combo and combo.get("own"):
            self.change(f, combo["own"], by=f)
        if combo and combo.get("team_heal"):
            for g in self.fighters(f.side):
                self.heal(g, combo["team_heal"])

    # ------------------------------------------------------------ status moves
    def _help(self, f, name, m, targets, cres):
        x = 2 if cres else 1
        did = False
        if m.get("guard"):
            ok = self.rng.random() < 0.45 ** f.chain
            f.chain += 1
            if ok:
                f.guard = True
                self.say("%s braces itself!" % f.name)
            else:
                self.say("But it lost its footing!")
            return
        f.chain = 0
        if m.get("cover"):
            f.cover = bool(self.partner(f))
            if f.cover:
                self.say("%s steps in front of %s!" % (f.name, self.partner(f).name))
        if m.get("weather"):
            did = True
            if self.weather == m["weather"]:
                self.say("But nothing changed.")
            else:
                self.set_weather(m["weather"], 5 * x)
        if m.get("reset"):
            did = True
            for g in self.fighters():
                g.stages = dict.fromkeys(g.stages, 0)
            self.out("reset")
            self.say("All stat changes are gone.")
        for g in targets:
            if g.side != f.side:
                if g.guard:
                    self.out("block", at=g.at)
                    self.say("%s braced itself!" % g.name)
                    continue
                if not cres and self._misses(f, g, m):
                    self.out("miss", at=g.at)
                    self.say("It missed!")
                    continue
            if m.get("status"):
                did = True
                if R.effect(m["type"], g.types) == 0:
                    self.say("It has no effect on %s." % g.name)
                elif not self.afflict(g, m["status"][0], f, loud=True):
                    pass
            if m.get("foe_stat"):
                self.change(g, {k: v * x for k, v in m["foe_stat"].items()}, by=f)
        if m.get("self_stat"):
            self.change(f, {k: v * x for k, v in m["self_stat"].items()}, by=f)
        if m.get("team_stat"):
            for g in self.fighters(f.side):
                self.change(g, {k: v * x for k, v in m["team_stat"].items()}, by=f)
        if m.get("partner_stat"):
            self.change(self.partner(f) or f, {k: v * x for k, v in m["partner_stat"].items()}, by=f)
        if m.get("heal"):
            self.heal(f, min(1.0, m["heal"] * x), tell=not did)
        if m.get("team_heal"):
            for g in self.fighters(f.side):
                self.heal(g, min(1.0, m["team_heal"] * x))
        if m.get("team_cure"):
            for g in self.fighters(f.side):
                self._cure(g.c, g)
            for c in f.team.members:
                c.status = None
            self.say("Everyone feels fresh again.")

    def heal(self, f, frac, amount=None, tell=False):
        if f.down:
            return
        n = amount if amount is not None else max(1, int(f.max_hp * frac))
        if f.c.hp >= f.max_hp:
            if tell:
                self.say("%s is already in the best of health." % f.name)
            return
        f.c.hp = min(f.max_hp, f.c.hp + n)
        self.out("heal", at=f.at, hp=f.c.hp)

    def lose(self, f, frac, text, amount=None):
        """Damage that is not an attack."""
        if f.down:
            return
        n = amount if amount is not None else max(1, int(f.max_hp * frac / (3 if f.scale > 1 else 1)))
        f.c.hp = max(0, f.c.hp - n)
        self.out("hit", at=f.at, hp=f.c.hp, dmg=n, eff=1.0, crit=False, soft=True)
        if text:
            self.say(text % f.name)
        if f.boss:
            self._phases(f)
        if f.c.hp <= 0:
            self._faint(f, None)

    def afflict(self, g, st, by, loud=False, bounced=False):
        c = g.c
        why = None
        t = g.types
        if c.status:
            why = "%s already has other worries." % g.name
        elif st in g.ab.get("immune", ()) or st == "burn" and "FIRE" in t or st == "poison" and ("TOXIC" in t or "METAL" in t) or st == "para" and "VOLT" in t or \
                st == "chill" and "FROST" in t:
            why = "%s does not mind that at all." % g.name
        elif g.boss and st == "sleep":
            why = "%s is much too awake." % g.name
        elif (c.talent(2, 1) or "health" in self.buffs and g.team.human) and self.rng.random() < 0.5:
            why = "%s shrugs it off." % g.name
        if why:
            if loud:
                self.say(why)
            return False
        if g.ab.get("mirror") and by and by is not g and not bounced:
            self._show(g)
            self.say("%s hands it back!" % g.name)
            return self.afflict(by, st, g, loud, True)
        c.status = st
        c.sleep_turns = self.rng.randint(2, 4) if st == "sleep" else 0
        self.out("status", at=g.at, st=st)
        self.say(STATUS_TEXT[st] % g.name)
        if g.held.get("cure_once") and g.once("quiet bell"):
            self.say("%s's %s rings softly." % (g.name, c.item))
            self._cure(c, g)
        return True

    def change(self, g, stats, by=None, quiet=False):
        if g.down:
            return
        for k, n in stats.items():
            old = g.stages[k]
            g.stages[k] = max(-5, min(5, old + n))
            d = g.stages[k] - old
            word = STAT_WORDS.get(k, k)
            if d:
                self.out("stat", at=g.at, k=k, n=d)
                if not quiet:
                    self.say("%s's %s %s!" % (g.name, word, {1: "rose", 2: "rose sharply"}.get(d, "soared") if d > 0 else {-1: "fell", -2: "fell sharply"}.get(d, "crashed")),
                             quick=True)
            elif not quiet and len(stats) == 1:
                self.say("%s's %s cannot go any %s." % (g.name, word, "higher" if n > 0 else "lower"))

    def set_weather(self, w, turns=5):
        self.weather, self.weather_turns = w, turns
        self.out("weather", w=w)
        if w in WEATHER_START:
            self.say(WEATHER_START[w])

    # ------------------------------------------------------------ falling, winning, learning
    def _faint(self, g, by):
        self.out("faint", at=g.at, c=g.c, calm=bool(g.boss and g.boss.get("calm")))
        self.say((g.boss.get("end") if g.boss and g.boss.get("end") else "%s has no strength left!") .replace("%s", g.name))
        if g.side == 1:
            self.fell.append(g.c)
            self._xp(g)
        else:
            self.stats["lost"] += g.team.human
            self.note(0, 1)
            if g.team.human:
                g.c.add_bond(-1)
        if by and not by.down and by.side != g.side:
            by.c.wins += 1
            if by.ab.get("after_ko"):
                self._show(by)
                best = max(("atk", "mag", "def", "res", "spd"), key=by.c.stat)
                self.change(by, {best: 1}, by=by)

    def _xp(self, g, factor=1.0):
        """Experience for the player's team after a foe fell or was befriended."""
        me = next((t for t in self.teams[0] if t.human), None)
        if not me:
            return
        base = yields_xp(g.c) * g.c.level / 7 * factor * (1.4 if self.kind != "wild" else 1.0) * (2.5 if g.boss else 1.0) * (1.25 if "xp" in self.buffs else 1.0)
        fought = [m for m in me.members if m.uid in me.met and not m.fainted]
        for i, m in enumerate(me.members):
            if m.fainted:
                continue
            share = 1.0 / max(1, len(fought)) ** 0.5 if m in fought else 0.5 if self.team_xp else 0
            if not share:
                continue
            n = base * share
            if self.xp_target:                         # catch up quickly, but do not run away from the story
                gap = self.xp_target - m.level
                n *= min(2.6, 1 + 0.14 * gap) if gap > 0 else max(0.35, 1 + 0.1 * gap)
            n *= ITEMS[m.item].get("xp", 1.0) if m.item else 1.0
            n = max(1, int(n * (1.1 if m.hearts >= 4 else 1.0)))
            if self.cap < MAX_LEVEL:
                n = min(n, xp_for_level(self.cap) - m.xp)
                if n <= 0:
                    continue
            old = m.level
            f = next((x for x in self.place[0] if x and x.c is m), None)
            ev = m.gain_xp(n)
            self.out("xp", i=i, uid=m.uid, n=n, ev=ev, name=m.name, old=old, at=f.at if f else None, hp=m.hp, main=m in fought)
            if ev:
                self.levels[m.uid] = m.level

    def _check_end(self):
        if self.result:
            return
        us = any(t.alive() for t in self.teams[0] if t.human) or not any(t.human for t in self.teams[0]) and any(t.alive() for t in self.teams[0])
        them = any(t.alive() for t in self.teams[1])
        if not them:
            self.result = "win"
        elif not us:
            self.result = "lose"
        for s in (0, 1):
            for p, f in enumerate(self.place[s]):
                if f and f.down and not self.result and not self.bench(s, p):
                    self.place[s][p] = f

    def _end_of_round(self):
        if self.round == R.TIRED and self.boss and self.boss["_in"]:
            self.say("%s is getting tired." % self.place[1][0].name)
        if self.weather_turns:
            self.weather_turns -= 1
            if self.weather_turns == 0 and self.weather != self.base_weather:
                self.say(WEATHER_END.get(self.weather, "The sky clears."))
                self.weather = self.base_weather
                self.out("weather", w=self.weather)
        for f in sorted(self.fighters(), key=lambda f: -f.stat("spd")):
            if f.down or self.result:
                continue
            c, ab = f.c, f.ab
            if self.weather == "sand" and not (set(f.types) & {"STONE", "EARTH", "METAL"}) and "sand" not in ab.get("weather_spd", {}) and not f.held.get("cape"):
                self.lose(f, 0.05, "The sand stings %s!")
            if c.status == "burn":
                self.lose(f, 0.06, "%s is hurt by its burn.")
            elif c.status == "poison":
                self.lose(f, 0.09, "%s is hurt by the poison.")
            elif c.status == "chill":
                self.lose(f, 0.04, "%s shivers.")
                if self.rng.random() < 0.25 or self.weather == "sunny":
                    self._cure(c, f)
                    self.say("%s has warmed up again." % f.name)
            if f.down:
                continue
            up = ab.get("regen", 0) + f.held.get("regen", 0) + ab.get("weather_heal", {}).get(self.weather, 0)
            p = self.partner(f)
            if p and p.c.talent(4, 2):
                up += 0.05
            if up and c.hp < f.max_hp:
                self.heal(f, up / (2 if f.scale > 1 else 1))
            if c.status and (self.rng.random() * 100 < ab.get("cure", 0) or c.hearts >= 4 and f.team.human and self.rng.random() < 0.15):
                self.say("%s shakes it off!" % f.name)
                self._cure(c, f)
        self._check_end()

    # ------------------------------------------------------------ rewards
    def coins_won(self):
        if self.result != "win":
            return 0
        n = self.coins
        me = next((t for t in self.teams[0] if t.human), None)
        if me and any(m.item and ITEMS[m.item].get("coins") and m.uid in me.met for m in me.members):
            n *= 1.5
        return int(n * (1.5 if "coins" in self.buffs else 1.0))


def rare_chance(luck=1.0):
    return RARE_CHANCE * luck


def is_great(c):
    return c.species in LEGENDARY
