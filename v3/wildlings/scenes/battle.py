"""Turn-based battles.

The battle logic is a generator (Battle.flow) that yields UI events
('msg', 'hp', 'anim', 'choose_action', ...). The scene plays each event,
then sends the result back into the generator. This keeps game rules and
animation timing in one readable place.
"""
import math
import random

import pygame

from .. import sprites, clock, touch
from .. import fx as vfx
from ..creature import Creature, STATUS_LABEL
from ..data.items import ITEMS
from ..data.moves import MOVES
from ..data.species import SPECIES, STARTER_LINES
from ..data.trainers import TRAINERS
from ..data.types import (effectiveness, TYPE_COLORS, WEATHER_POWER, TIME_POWER, WEATHER_INTRO, NIGHT_INTRO,
                          WEATHER_NAMES)
from .. import items_logic
from ..settings import (SCREEN_W, SCREEN_H, TEXT, TEXT_LIGHT, CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS, DOWN_KEYS,
                        LEFT_KEYS, RIGHT_KEYS, BORDER)
from ..ui import Scene, panel, text, font, hp_bar, type_badge, cursor, is_key, wrap, cond_badge

STAT_TEXT = {"atk": "Attack", "def": "Defense", "spd": "Speed"}
STATUS_TEXT = {"burn": "was burned", "poison": "was poisoned", "para": "is paralyzed", "sleep": "fell asleep",
               "chill": "was chilled to the bone"}
STATUS_COLORS = {"burn": (238, 120, 60), "poison": (170, 90, 200), "para": (230, 190, 40), "sleep": (140, 140, 160),
                 "chill": (110, 190, 240)}
IMMUNE = {"burn": "FIRE", "para": "VOLT", "poison": "METAL", "chill": "FROST"}
IMMUNE2 = {"poison": "TOXIC"}
WEATHER_START = {"sunny": "The sunlight turned harsh!", "rain": "It started to rain!",
                 "storm": "A thunderstorm broke out!", "snow": "It started to snow!",
                 "fog": "A thick fog rolled in!", "sand": "A sandstorm kicked up!", "ash": "Volcanic ash began to fall!"}
WEATHER_END = {"sunny": "The harsh sunlight faded.", "rain": "The rain stopped.", "storm": "The storm passed.",
               "snow": "The snow stopped falling.", "fog": "The fog lifted.", "sand": "The sandstorm died down.",
               "ash": "The ash settled."}


def immune(status, types):
    return IMMUNE.get(status) in types or IMMUNE2.get(status) in types


def stage_mult(s):
    return (2 + s) / 2 if s >= 0 else 2 / (2 - s)


class Side:
    def __init__(self, party, idx=0):
        self.party = party
        self.idx = idx
        self.reset()

    def reset(self):
        self.stages = {"atk": 0, "def": 0, "spd": 0}

    @property
    def active(self):
        return self.party[self.idx]

    def next_alive(self):
        for i, c in enumerate(self.party):
            if not c.fainted:
                return i
        return None


class EncounterFlash(Scene):
    opaque = False

    def update(self, dt):
        super().update(dt)
        if self.t > 0.9:
            self.close()

    def draw(self, surf):
        if self.t < 0.45:
            if int(self.t * 12) % 2 == 0:
                ov = pygame.Surface((SCREEN_W, SCREEN_H))
                ov.fill((255, 255, 255))
                ov.set_alpha(170)
                surf.blit(ov, (0, 0))
        else:
            p = (self.t - 0.45) / 0.45
            n = 8
            h = SCREEN_H // n
            for i in range(n):
                w = int(SCREEN_W * min(1, p * 1.3))
                x = 0 if i % 2 == 0 else SCREEN_W - w
                pygame.draw.rect(surf, (10, 10, 16), (x, i * h, w, h + 1))


def trainer_team(tid, st):
    """(species, level) pairs a trainer sends out right now: rival starter resolved, levels scaled
    with the player's Sigils for trainers that have "scale", and evolved where the level allows."""
    from ..data.maps import tier
    from ..data.species import SPECIES
    t = TRAINERS[tid]
    add = t.get("scale", 0) * tier(len(st.sigils))
    out = []
    for sp, lv in t["team"]:
        lv = min(100, lv + add)
        if sp == "RIVAL":
            sp = STARTER_LINES[st.rival_starter or "Puddlet"][0]
        for _ in range(3):
            nxt = next((r[2] for r in SPECIES[sp]["evo"] if r[0] == "lv" and lv >= r[1]), None)
            if not nxt:
                break
            sp = nxt
        out.append((sp, lv))
    return out


def trainer_money(tid, st):
    from ..data.maps import tier
    t = TRAINERS[tid]
    if not t.get("scale"):
        return t["money"]
    return int(t["money"] * (1 + 0.5 * tier(len(st.sigils))))


class Battle(Scene):
    toast_ok = False
    ENEMY_POS = (700, 284)
    PLAYER_POS = (250, 486)

    def __init__(self, game, wild=None, trainer=None, theme="meadow", opts=None):
        super().__init__(game)
        st = game.state
        self.opts = opts or {}
        self.theme = theme
        self.phase = clock.phase(st.clock)
        self.darkness = clock.darkness(st.clock)
        self.field_weather = self.opts.get("weather") or getattr(game, "field_weather", "clear") or "clear"
        self.weather = self.field_weather
        self.weather_turns = 0
        self.cave = self.opts.get("cave", theme in ("cave",))
        self.turn = 0
        self.known = set(st.faced) | set(st.caught)
        self.weather_fx = vfx.WeatherFX(self.weather if self.weather != "none" else None, SCREEN_W, 480)
        self.ambient = vfx.Ambient(theme, SCREEN_W, 480, outdoors=False, battle=True)
        self.trainer_id = trainer
        self.trainer = TRAINERS[trainer] if trainer else None
        self.player = Side(st.party, st.first_alive() or 0)
        if wild:
            self.enemy = Side([wild])
        else:
            team = [Creature(sp, lv, ivs=[10, 10, 10, 10], smart=True) for sp, lv in trainer_team(trainer, st)]
            self.enemy = Side(team)
        self.disp = {"player": float(self.player.active.hp), "enemy": float(self.enemy.active.hp)}
        self.xp_disp = self.player.active.xp_progress()
        self.fx = {s: {"visible": False, "dx": 0.0, "dy": 0.0, "scale": 1.0, "white": 0.0, "blink": False, "clip": 0.0}
                   for s in ("player", "enemy")}
        self.participants = {self.player.idx}
        self.run_attempts = 0
        self.msg = ""
        self.chars = 0.0
        self.msg_auto = None
        self.mode = None
        self.menu_sel = 0
        self.move_sel = 0
        self.anim = None
        self.evolve_info = None
        self.throw_info = None
        self.result = None
        self.flow = self.run()
        self.intro_t = 0.0
        self._send(None)

    # ------------------------------------------------------------------
    # helpers
    def side(self, s):
        return self.player if s == "player" else self.enemy

    def foe(self, s):
        return "enemy" if s == "player" else "player"

    def nm(self, s, cap=True):
        c = self.side(s).active
        if s == "player":
            return c.name
        pre = "Foe " if self.trainer else "Wild "
        return (pre if cap else pre.lower()) + c.name

    # ------------------------------------------------------------------
    # flow
    def run(self):
        st = self.game.state
        e = self.enemy.active
        st.seen.add(e.species)
        st.faced.add(e.species)
        if self.trainer:
            t = self.trainer
            yield ("msg", "%s %s wants to battle!" % (t["cls"], t["name"]))
            yield ("msg", "%s sent out %s!" % (t["name"], e.name), 0.4)
            yield ("send_out", "enemy")
        else:
            self.fx["enemy"]["visible"] = True
            yield ("anim", "slide_in", "enemy", 0.6)
            yield ("msg", "A wild %s appeared!" % e.name)
        yield ("msg", "Go, %s!" % self.player.active.name, 0.4)
        yield ("send_out", "player")
        note = self.conditions_note()
        if note:
            yield ("msg", note)
        while True:
            self.turn += 1
            action = yield ("choose_action",)
            kind = action[0]
            p_move = None
            if kind == "run":
                if self.trainer:
                    yield ("msg", "There's no running from a trainer battle!")
                    continue
                self.run_attempts += 1
                ps, es = self.speed("player"), self.speed("enemy")
                chance = 1.0 if ps >= es else (ps * 128 / max(1, es) + 30 * self.run_attempts) / 256
                if random.random() < chance:
                    self.game.sfx("run")
                    yield ("msg", "Got away safely!")
                    return "run"
                yield ("msg", "Couldn't get away!")
            elif kind == "item":
                item, target = action[1], action[2]
                if ITEMS[item]["kind"] == "orb":
                    if self.trainer:
                        yield ("msg", "You can't catch another trainer's Wildling!")
                        continue
                    st.use_item(item)
                    res = yield from self.throw(item)
                    if res:
                        return res
                else:
                    st.use_item(item)
                    c = st.party[target]
                    msg = items_logic.apply(item, c)
                    yield ("msg", "%s used a %s." % (st.name, item), 0.4)
                    if target == self.player.idx:
                        yield ("hp", "player", c.hp)
                    self.game.sfx("heal")
                    yield ("msg", msg)
            elif kind == "switch":
                yield from self.switch_in(action[1], recall=True)
            elif kind == "move":
                p_move = action[1]
            e_move = self.enemy_choice()
            order = [("enemy", e_move)]
            if p_move is not None:
                if self.goes_first("player", p_move, "enemy", e_move):
                    order.insert(0, ("player", p_move))
                else:
                    order.append(("player", p_move))
            for s, mv in order:
                if self.side(s).active.fainted or self.side(self.foe(s)).active.fainted:
                    break
                yield from self.do_move(s, mv)
            for s in ("player", "enemy"):
                yield from self.end_turn(s)
            yield from self.weather_tick()
            out = yield from self.check_faints()
            if out:
                return out

    def conditions_note(self):
        """Explain the weather / night the first time the player meets them in battle."""
        st = self.game.state
        w = self.weather
        if w in WEATHER_INTRO and not st.stat("wx_" + w):
            st.bump("wx_" + w)
            return WEATHER_INTRO[w]
        if self.phase == "night" and not st.stat("wx_night"):
            st.bump("wx_night")
            return NIGHT_INTRO
        return None

    def power_mod(self, mv):
        """Damage multiplier from weather, time of day and the move's own boosts."""
        t = mv["type"]
        m = WEATHER_POWER.get(self.weather, {}).get(t, 1.0) * TIME_POWER.get(self.phase, {}).get(t, 1.0)
        b = mv.get("boost") or {}
        m *= b.get(self.weather, 1.0) * b.get(self.phase, 1.0)
        return m

    def set_weather(self, kind, turns=5):
        self.weather = kind
        self.weather_turns = turns
        self.weather_fx.set(kind if kind != "none" else None)

    def weather_tick(self):
        if self.weather_turns > 0:
            self.weather_turns -= 1
            if self.weather_turns == 0:
                old = self.weather
                self.set_weather(self.field_weather, 0)
                if old != self.field_weather:
                    yield ("msg", WEATHER_END.get(old, "The weather returned to normal."))

    def move_name(self, s, idx):
        if idx < 0:
            return "Struggle"
        return self.side(s).active.moves[idx]["name"]

    def priority(self, s, idx):
        return MOVES[self.move_name(s, idx)].get("priority", 0)

    def speed(self, s):
        side = self.side(s)
        c = side.active
        v = c.spd * stage_mult(side.stages["spd"])
        if c.status in ("para", "chill"):
            v *= 0.5
        return v

    def goes_first(self, a, am, b, bm):
        pa, pb = self.priority(a, am), self.priority(b, bm)
        if pa != pb:
            return pa > pb
        sa, sb = self.speed(a), self.speed(b)
        if sa != sb:
            return sa > sb
        return random.random() < 0.5

    def enemy_choice(self):
        c = self.enemy.active
        usable = [i for i, m in enumerate(c.moves) if m["pp"] > 0]
        if not usable:
            return -1
        if not self.trainer or self.trainer.get("ai") == "random":
            return random.choice(usable)
        target = self.player.active
        best, best_score = usable[0], -1
        for i in usable:
            mv = MOVES[c.moves[i]["name"]]
            if mv["power"] > 0:
                score = mv["power"] * effectiveness(mv["type"], target.types) * (1.5 if mv["type"] in c.types else 1)
                score *= (mv["acc"] or 100) / 100
            else:
                score = 0
                if mv.get("status") and not target.status and not immune(mv["status"][0], target.types):
                    score = 45
                if mv.get("heal") and c.hp < c.max_hp * 0.45:
                    score = 90
                if mv.get("self_stat") and max(self.enemy.stages.values()) < 2:
                    score = 30
                if mv.get("foe_stat") and min(self.player.stages.values()) > -2:
                    score = 25
                if mv.get("weather") and self.weather != mv["weather"]:
                    boost = sum(1 for m in c.moves if MOVES[m["name"]]["type"] in
                                WEATHER_POWER.get(mv["weather"], {}) and
                                WEATHER_POWER[mv["weather"]][MOVES[m["name"]]["type"]] > 1)
                    score = 20 + 15 * boost
            score *= random.uniform(0.75, 1.25)
            if score > best_score:
                best, best_score = i, score
        return best

    def do_move(self, s, idx):
        side, fs = self.side(s), self.foe(s)
        a, d = side.active, self.side(fs).active
        name = self.move_name(s, idx)
        mv = MOVES[name]
        if a.status == "sleep":
            a.sleep_turns -= 1
            if a.sleep_turns <= 0:
                a.status = None
                yield ("msg", "%s woke up!" % self.nm(s))
            else:
                yield ("anim", "status", s, 0.5)
                yield ("msg", "%s is fast asleep." % self.nm(s))
                return
        if a.status == "para" and random.random() < 0.25:
            yield ("anim", "status", s, 0.5)
            yield ("msg", "%s is paralyzed! It can't move!" % self.nm(s))
            return
        if idx >= 0:
            a.moves[idx]["pp"] -= 1
        yield ("msg", "%s used %s!" % (self.nm(s), name), 0.35)
        acc = mv["acc"]
        sure = self.weather in mv.get("sure", ()) or self.phase in mv.get("sure", ())
        if acc is not None and not sure:
            if self.weather == "fog" and mv["type"] not in ("SPIRIT", "SHADE"):
                acc *= 0.9
            if random.random() * 100 >= acc:
                yield ("msg", "But it missed!")
                return
        yield ("anim", "attack", s, 0.35)
        if mv["power"] > 0:
            eff = effectiveness(mv["type"], d.types)
            if eff == 0:
                yield ("msg", "It doesn't affect %s..." % self.nm(fs, cap=False))
                return
            crit = random.random() < (1 / 8 if mv.get("crit") else 1 / 16)
            A = a.atk * stage_mult(side.stages["atk"]) * (0.5 if a.status == "burn" else 1)
            D = d.defense * stage_mult(self.side(fs).stages["def"])
            base = ((2 * a.level / 5 + 2) * mv["power"] * A / max(1, D)) / 50 + 2
            stab = 1.5 if mv["type"] in a.types else 1.0
            cond = self.power_mod(mv)
            dmg = max(1, int(base * stab * eff * cond * (1.5 if crit else 1) * random.uniform(0.85, 1.0)))
            dmg = min(dmg, d.hp)
            self.game.sfx("super" if eff > 1 else "hit")
            yield ("anim", "hit", fs, 0.45)
            d.hp -= dmg
            yield ("hp", fs, d.hp)
            if s == "player":
                st_ = self.game.state
                if crit:
                    st_.bump("crits")
                if eff > 1:
                    st_.bump("super_hits")
                if dmg >= 100:
                    st_.bump("big_hits")
            if crit:
                yield ("msg", "A critical hit!")
            if eff > 1:
                yield ("msg", "It's super effective!")
            elif eff < 1:
                yield ("msg", "It's not very effective...")
            if mv.get("drain") and not a.fainted:
                heal = max(1, int(dmg * mv["drain"]))
                a.hp = min(a.max_hp, a.hp + heal)
                yield ("hp", s, a.hp)
                yield ("msg", "%s drained energy!" % self.nm(s))
            if mv.get("recoil"):
                rec = max(1, int(dmg * mv["recoil"]))
                a.hp = max(0, a.hp - rec)
                yield ("hp", s, a.hp)
                yield ("msg", "%s is hit with recoil!" % self.nm(s))
            if not d.fainted:
                if d.status == "chill" and mv["type"] == "FIRE":
                    d.status = None
                    yield ("msg", "The heat thawed %s out!" % self.nm(fs, cap=False))
                if mv.get("status") and random.random() * 100 < mv["status"][1]:
                    yield from self.inflict(fs, mv["status"][0], quiet=True)
                if mv.get("foe_stat") and random.random() * 100 < mv.get("stat_chance", 100):
                    yield from self.change_stats(fs, mv["foe_stat"])
            if mv.get("self_stat") and not a.fainted and random.random() * 100 < mv.get("self_chance", 100):
                yield from self.change_stats(s, mv["self_stat"])
        else:
            did = False
            if mv.get("weather"):
                did = True
                if self.weather == mv["weather"]:
                    yield ("msg", "But the weather is already like that!")
                else:
                    self.set_weather(mv["weather"])
                    self.game.sfx("super")
                    yield ("msg", WEATHER_START.get(mv["weather"], "The weather changed!"))
            if mv.get("status"):
                did = True
                yield from self.inflict(fs, mv["status"][0], quiet=False)
            if mv.get("foe_stat"):
                did = True
                yield from self.change_stats(fs, mv["foe_stat"])
            if mv.get("self_stat"):
                did = True
                yield from self.change_stats(s, mv["self_stat"])
            if mv.get("heal"):
                did = True
                if a.hp >= a.max_hp:
                    yield ("msg", "%s's HP is already full!" % self.nm(s))
                else:
                    a.hp = min(a.max_hp, a.hp + int(a.max_hp * mv["heal"]))
                    self.game.sfx("heal")
                    yield ("hp", s, a.hp)
                    yield ("msg", "%s regained health!" % self.nm(s))
            if not did:
                yield ("msg", "But nothing happened!")

    def inflict(self, s, status, quiet):
        c = self.side(s).active
        if c.status or immune(status, c.types):
            if not quiet:
                yield ("msg", "But it failed!")
            return
        c.status = status
        if status == "sleep":
            c.sleep_turns = random.randint(2, 4)
        elif status == "chill":
            c.sleep_turns = random.randint(3, 5)
        yield ("anim", "status", s, 0.5)
        yield ("msg", "%s %s!" % (self.nm(s), STATUS_TEXT[status]))

    def change_stats(self, s, changes):
        side = self.side(s)
        for stat, n in changes.items():
            cur = side.stages[stat]
            new = max(-6, min(6, cur + n))
            if new == cur:
                yield ("msg", "%s's %s won't go any %s!" % (self.nm(s), STAT_TEXT[stat], "higher" if n > 0 else "lower"))
                continue
            side.stages[stat] = new
            yield ("anim", "up" if n > 0 else "down", s, 0.5)
            word = ("sharply " if abs(n) >= 2 else "") + ("rose" if n > 0 else "fell")
            yield ("msg", "%s's %s %s!" % (self.nm(s), STAT_TEXT[stat], word))

    def end_turn(self, s):
        c = self.side(s).active
        if c.fainted:
            return
        if c.status == "chill":
            dmg = max(1, c.max_hp // 16)
            c.hp = max(0, c.hp - dmg)
            yield ("anim", "status", s, 0.4)
            yield ("hp", s, c.hp)
            yield ("msg", "%s is hurt by the cold!" % self.nm(s))
            c.sleep_turns -= 1
            if c.sleep_turns <= 0 and not c.fainted:
                c.status = None
                yield ("msg", "%s warmed up again." % self.nm(s))
            return
        if c.status not in ("burn", "poison"):
            return
        dmg = max(1, c.max_hp // 8)
        c.hp = max(0, c.hp - dmg)
        yield ("anim", "status", s, 0.4)
        yield ("hp", s, c.hp)
        yield ("msg", "%s is hurt by its %s!" % (self.nm(s), "burn" if c.status == "burn" else "poison"))

    def check_faints(self):
        st = self.game.state
        if self.enemy.active.fainted:
            self.game.sfx("faint")
            yield ("faint", "enemy")
            yield ("msg", "%s fainted!" % self.nm("enemy"))
            st.bump("knockouts")
            yield from self.award_xp()
            nxt = self.enemy.next_alive()
            if self.trainer and nxt is not None:
                self.enemy.idx = nxt
                self.enemy.reset()
                self.participants = {self.player.idx} if not self.player.active.fainted else set()
                st.seen.add(self.enemy.active.species)
                st.faced.add(self.enemy.active.species)
                self.disp["enemy"] = float(self.enemy.active.hp)
                yield ("msg", "%s sent out %s!" % (self.trainer["name"], self.enemy.active.name), 0.4)
                yield ("send_out", "enemy")
            else:
                if self.trainer:
                    t = self.trainer
                    self.game.music("victory")
                    yield ("msg", "You defeated %s %s!" % (t["cls"], t["name"]))
                    yield ("show_trainer",)
                    yield ("msg", "%s: \"%s\"" % (t["name"], t["lose"]))
                    prize = trainer_money(self.trainer_id, st)
                    st.money += prize
                    st.bump("trainer_wins")
                    st.bump("coins_won", prize)
                    if self.trainer.get("boss") or self.trainer_id in ("juno", "ivy", "marlow", "forge", "sahra",
                                                                         "pyra", "glacia", "lyra"):
                        st.bump("boss_wins")
                    if all(not c.fainted for c in st.party):
                        st.bump("flawless")
                    yield ("msg", "You got %d coins for winning!" % prize)
                yield from self.evolutions()
                return "win"
        if self.player.active.fainted:
            self.game.sfx("faint")
            yield ("faint", "player")
            yield ("msg", "%s fainted!" % self.player.active.name)
            if st.first_alive() is None:
                yield ("msg", "You have no more Wildlings that can fight!")
                return "lose"
            idx = yield ("choose_switch", True)
            yield from self.switch_in(idx, recall=False)
        return None

    def switch_in(self, idx, recall):
        if recall:
            yield ("msg", "%s, come back!" % self.player.active.name, 0.3)
            yield ("recall", "player")
        self.player.idx = idx
        self.player.reset()
        self.participants.add(idx)
        c = self.player.active
        self.disp["player"] = float(c.hp)
        self.xp_disp = c.xp_progress()
        yield ("msg", "Go, %s!" % c.name, 0.3)
        yield ("send_out", "player")

    def award_xp(self):
        st = self.game.state
        e = self.enemy.active
        base = e.data["xp"] * e.level / 7 * (1.5 if self.trainer else 1.0)
        for i, c in enumerate(st.party):
            if c.fainted:
                continue
            amt = int(base if i in self.participants else base * 0.5)
            if amt <= 0:
                continue
            active = i == self.player.idx
            old_level = c.level
            events = c.gain_xp(amt)
            yield ("msg", "%s gained %d XP!" % (c.name, amt), 0.5 if not active else None)
            if active:
                yield ("xp", c.level - old_level, c.xp_progress())
            for ev in events:
                if ev[0] == "level":
                    self.game.sfx("levelup")
                    if active:
                        self.disp["player"] = float(c.hp)
                    yield ("msg", "%s grew to level %d!" % (c.name, ev[1]))
                elif ev[0] == "learn":
                    yield from self.learn_move(c, ev[1])

    def learn_move(self, c, mv):
        if any(m["name"] == mv for m in c.moves):
            return
        if len(c.moves) < 4:
            c.learn(mv)
            self.game.sfx("levelup")
            yield ("msg", "%s learned %s!" % (c.name, mv))
            return
        idx = yield ("learn", c, mv)
        if idx is None:
            yield ("msg", "%s did not learn %s." % (c.name, mv))
        else:
            old = c.moves[idx]["name"]
            c.learn(mv, idx)
            yield ("msg", "%s forgot %s... and learned %s!" % (c.name, old, mv))

    def evolutions(self):
        st = self.game.state
        for c in st.party:
            new = None if c.fainted else c.evolve_target(st.phase)
            if new:
                old = c.species
                yield ("msg", "What? %s is evolving!" % c.name)
                yield ("evolve", old, new)
                new_moves = c.evolve(new)
                st.bump("evolved")
                st.seen.add(new)
                st.caught.add(new)
                self.game.sfx("evolve")
                yield ("msg", "Congratulations! %s evolved into %s!" % (old, new))
                for mv in new_moves:
                    yield from self.learn_move(c, mv)

    def orb_mult(self, item, e):
        it = ITEMS[item]
        sp = it.get("special")
        st = self.game.state
        if sp == "swift":
            return 4.0 if self.turn <= 1 else 1.0
        if sp == "moon":
            return 3.0 if (self.phase in ("dusk", "night") or self.cave) else 1.0
        if sp == "prism":
            return 2.5 if e.species not in st.caught else 1.0
        return it["mult"]

    def throw(self, item):
        st = self.game.state
        e = self.enemy.active
        yield ("msg", "%s threw a %s!" % (st.name, item), 0.3)
        st.bump("orbs_thrown")
        rate = e.data["catch"]
        hpf = (3 * e.max_hp - 2 * e.hp) / (3 * e.max_hp)
        sb = 2.0 if e.status == "sleep" else (1.5 if e.status else 1.0)
        a = hpf * rate * self.orb_mult(item, e) * sb
        p = min(1.0, a / 255)
        q = p ** 0.25
        checks = 0
        while checks < 4 and random.random() < q:
            checks += 1
        caught = checks == 4
        shakes = min(3, checks)
        yield ("throw", shakes, caught, ITEMS[item]["color"])
        if not caught:
            yield ("msg", ["Oh no! It broke free!", "Argh! Almost had it!", "Shoot! It was so close!",
                           "Gah! It was so close, too!"][shakes])
            return None
        self.game.sfx("catch")
        self.game.music("victory")
        yield ("msg", "Gotcha! %s was caught!" % e.name)
        st.bump("catches")
        st.bump("catch_" + self.phase)
        if self.weather and self.weather != "none":
            st.bump("catch_wx_" + self.weather)
        if item != "Bond Orb":
            st.bump("special_orb_catch")
        if checks == 4 and shakes == 3 and e.hp == e.max_hp:
            st.bump("full_hp_catch")
        where = st.add_creature(e)
        if where == "box":
            yield ("msg", "Your team is full. %s was sent to the Storage Box." % e.name)
        else:
            yield ("msg", "%s joined your team!" % e.name)
        yield from self.evolutions()
        return "caught"

    # ------------------------------------------------------------------
    # event driving
    def _send(self, value):
        try:
            ev = self.flow.send(value)
        except StopIteration as stop:
            self.result = stop.value or "win"
            self.mode = "end"
            self.end_t = 0.0
            return
        self.start_event(ev)

    def start_event(self, ev):
        kind = ev[0]
        self.ev = ev
        self.mode = kind
        if kind == "msg":
            self.msg = ev[1]
            self.chars = 0.0
            self.msg_auto = ev[2] if len(ev) > 2 else None
        elif kind == "hp":
            pass
        elif kind == "xp":
            self.xp_levels = ev[1]
            self.xp_target = ev[2]
        elif kind == "anim":
            self.anim = {"kind": ev[1], "side": ev[2], "t": 0.0, "d": ev[3]}
        elif kind in ("send_out", "faint", "recall"):
            d = {"send_out": 0.5, "faint": 0.6, "recall": 0.35}[kind]
            self.anim = {"kind": kind, "side": ev[1], "t": 0.0, "d": d}
            if kind == "send_out":
                self.fx[ev[1]].update(visible=True, scale=0.0, white=1.0, clip=0.0, dy=0.0, dx=0.0)
                c = self.side(ev[1]).active
                self.disp[ev[1]] = float(c.hp)
                if ev[1] == "player":
                    self.xp_disp = c.xp_progress()
                self.game.sfx("orb")
        elif kind == "choose_action":
            self.menu_sel = self.menu_sel if self.menu_sel < 4 else 0
            self.mode = "action"
        elif kind == "choose_switch":
            from .menus import PartyScene
            self.game.push(PartyScene(self.game, mode="forced", battle=self), lambda r: self._send(r))
        elif kind == "learn":
            from .menus import LearnMove
            self.game.push(LearnMove(self.game, ev[1], ev[2]), lambda r: self._send(r))
        elif kind == "throw":
            shakes, caught, color = ev[1], ev[2], ev[3]
            self.throw_info = {"t": 0.0, "shakes": shakes, "caught": caught, "color": color, "last_shake": -1,
                               "d": 1.1 + shakes * 0.7 + 0.7}
            self.game.sfx("orb")
        elif kind == "evolve":
            self.evolve_info = {"t": 0.0, "old": ev[1], "new": ev[2], "d": 4.0}
            self.game.sfx("evolve")
        elif kind == "show_trainer":
            self.show_trainer = True
            self._send(None)

    def update(self, dt):
        super().update(dt)
        self.ambient.update(dt, (0, 0))
        self.weather_fx.update(dt)
        m = self.mode
        if m == "msg":
            speed = 70 * (3 if touch.pressed()[pygame.K_z] else 1)
            self.chars = min(len(self.msg), self.chars + dt * speed)
            if self.chars >= len(self.msg) and self.msg_auto is not None:
                self.msg_auto -= dt
                if self.msg_auto <= 0:
                    self._send(None)
        elif m == "hp":
            s, target = self.ev[1], self.ev[2]
            c = self.side(s).active
            rate = max(c.max_hp / 0.9, 20)
            if self.disp[s] > target:
                self.disp[s] = max(target, self.disp[s] - rate * dt)
            else:
                self.disp[s] = min(target, self.disp[s] + rate * dt)
            if abs(self.disp[s] - target) < 0.01:
                self.disp[s] = float(target)
                self._send(None)
        elif m == "xp":
            if self.xp_levels > 0:
                self.xp_disp += dt * 1.5
                if self.xp_disp >= 1.0:
                    self.xp_disp = 0.0
                    self.xp_levels -= 1
            else:
                self.xp_disp = min(self.xp_target, self.xp_disp + dt * 1.2)
                if self.xp_disp >= self.xp_target - 1e-6:
                    self._send(None)
        elif m in ("anim", "send_out", "faint", "recall"):
            a = self.anim
            a["t"] += dt
            p = min(1.0, a["t"] / a["d"])
            fx = self.fx[a["side"]]
            k = a["kind"]
            sign = 1 if a["side"] == "player" else -1
            if k == "attack":
                fx["dx"] = math.sin(p * math.pi) * 30 * sign
            elif k == "hit":
                fx["blink"] = int(p * 8) % 2 == 1
            elif k == "slide_in":
                fx["dx"] = (1 - p) * 500 * (-sign)
            elif k == "send_out":
                fx["scale"] = min(1.0, p * 1.4)
                fx["white"] = 1 - p
            elif k == "recall":
                fx["scale"] = 1 - p
                fx["white"] = p
            elif k == "faint":
                fx["clip"] = p
            elif k in ("up", "down", "status"):
                fx["tint"] = (k, p)
            if p >= 1.0:
                fx["dx"] = 0.0
                fx["blink"] = False
                fx.pop("tint", None)
                if k == "recall":
                    fx["visible"] = False
                if k == "faint":
                    fx["visible"] = False
                    fx["clip"] = 0.0
                if k == "send_out":
                    fx["white"] = 0.0
                    fx["scale"] = 1.0
                self.anim = None
                self._send(None)
        elif m == "throw":
            ti = self.throw_info
            ti["t"] += dt
            t = ti["t"]
            fx = self.fx["enemy"]
            if 0.5 <= t < 0.8:
                fx["scale"] = 1 - (t - 0.5) / 0.3
                fx["white"] = (t - 0.5) / 0.3
            elif t >= 0.8 and t < 1.1 + ti["shakes"] * 0.7:
                fx["scale"] = 0.0
            shake_i = int((t - 1.1) / 0.7) if t >= 1.1 else -1
            if 0 <= shake_i < ti["shakes"] and shake_i != ti["last_shake"]:
                ti["last_shake"] = shake_i
                self.game.sfx("shake")
            end_shakes = 1.1 + ti["shakes"] * 0.7
            if t >= end_shakes and not ti["caught"]:
                q = min(1.0, (t - end_shakes) / 0.3)
                fx["scale"] = q
                fx["white"] = 1 - q
            if t >= ti["d"]:
                if not ti["caught"]:
                    fx["scale"] = 1.0
                    fx["white"] = 0.0
                else:
                    fx["visible"] = False
                self.throw_info = None if not ti["caught"] else ti
                self._send(None)
        elif m == "evolve":
            self.evolve_info["t"] += dt
            if self.evolve_info["t"] >= self.evolve_info["d"]:
                self.evolve_info = None
                self._send(None)
        elif m == "end":
            self.end_t += dt
            if self.end_t > 0.3:
                self.mode = "closed"
                self.close(self.result)

    def handle(self, event):
        m = self.mode
        if m == "msg":
            if is_key(event, CONFIRM_KEYS) or is_key(event, CANCEL_KEYS):
                if self.chars < len(self.msg):
                    self.chars = len(self.msg)
                else:
                    self.game.sfx("blip")
                    self._send(None)
        elif m == "action":
            self._handle_grid(event, "menu_sel", 4)
            if is_key(event, CONFIRM_KEYS):
                self.game.sfx("blip")
                self.choose_action(self.menu_sel)
        elif m == "fight":
            n = len(self.player.active.moves)
            self._handle_grid(event, "move_sel", n)
            if is_key(event, CONFIRM_KEYS):
                c = self.player.active
                if all(mm["pp"] <= 0 for mm in c.moves):
                    self.game.sfx("blip")
                    self.mode = "action"
                    self._send(("move", -1))
                    return
                if c.moves[self.move_sel]["pp"] <= 0:
                    self.game.sfx("bump")
                    return
                self.game.sfx("blip")
                self.mode = "busy"
                self._send(("move", self.move_sel))
            elif is_key(event, CANCEL_KEYS):
                self.mode = "action"

    # ---- touch: the action and move buttons in the bottom panel ----
    @staticmethod
    def action_cell(i):
        return pygame.Rect(550 + 14 + (i % 2) * 180, 494 + 20 + (i // 2) * 52, 170, 50)

    @staticmethod
    def move_cell(i):
        return pygame.Rect(16 + 14 + (i % 2) * 290, 494 + 18 + (i // 2) * 52, 280, 50)

    def tap(self, pos):
        """Tap to go on; tap FIGHT / BAG / TEAM / RUN; tap a move to see it, tap it again to use it."""
        m = self.mode
        if m == "msg":
            touch.press(self, touch.CONFIRM)
        elif m == "action":
            for i in range(4):
                if touch.hit(self.action_cell(i), pos, 4):
                    self.menu_sel = i
                    touch.press(self, touch.CONFIRM)
                    return
        elif m == "fight":
            for i in range(len(self.player.active.moves)):
                if touch.hit(self.move_cell(i), pos, 4):
                    if i == self.move_sel:
                        touch.press(self, touch.CONFIRM)
                    else:
                        self.move_sel = i
                        self.game.sfx("move")
                    return

    def _handle_grid(self, event, attr, n):
        sel = getattr(self, attr)
        if is_key(event, LEFT_KEYS) and sel % 2 == 1:
            sel -= 1
        elif is_key(event, RIGHT_KEYS) and sel % 2 == 0 and sel + 1 < n:
            sel += 1
        elif is_key(event, UP_KEYS) and sel >= 2:
            sel -= 2
        elif is_key(event, DOWN_KEYS) and sel + 2 < n:
            sel += 2
        if sel != getattr(self, attr):
            self.game.sfx("move")
        setattr(self, attr, min(sel, n - 1))

    def choose_action(self, i):
        from .menus import PartyScene, BagScene
        if i == 0:
            self.mode = "fight"
            self.move_sel = min(self.move_sel, len(self.player.active.moves) - 1)
        elif i == 1:
            def got(r):
                if r is None:
                    self.mode = "action"
                else:
                    self.mode = "busy"
                    self._send(("item", r[0], r[1]))
            self.game.push(BagScene(self.game, battle=self), got)
        elif i == 2:
            def got(r):
                if r is None:
                    self.mode = "action"
                else:
                    self.mode = "busy"
                    self._send(("switch", r))
            self.game.push(PartyScene(self.game, mode="switch", battle=self), got)
        elif i == 3:
            self.mode = "busy"
            self._send(("run",))

    # ------------------------------------------------------------------
    # drawing
    def draw_creature(self, surf, s):
        fx = self.fx[s]
        if not fx["visible"] or fx["blink"]:
            return
        c = self.side(s).active
        size = 256
        flip = s == "player"
        img = sprites.creature(c.species, size, flip)
        cx, by = self.ENEMY_POS if s == "enemy" else self.PLAYER_POS
        sc = fx["scale"]
        if sc <= 0.01:
            return
        fcx, fy, fw, floating = sprites.footprint(c.species)
        if flip:
            fcx = 1 - fcx
        # soft ground shadow
        if fx["clip"] <= 0:
            sw = max(30, int(fw * size * (0.62 if floating else 0.82) * sc))
            sh = pygame.Surface((sw, max(10, sw // 5)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (10, 10, 30, 70 if floating else 90), sh.get_rect())
            gx = cx - size / 2 + fcx * size + fx["dx"]
            gy = by - size + fy * size
            surf.blit(sh, sh.get_rect(center=(gx, gy)))
        phase = 0.0 if s == "enemy" else 1.7
        breath = math.sin(self.t * 2.4 + phase)
        if floating:
            fx_dy = -14 + math.sin(self.t * 2.0 + phase) * 7
        else:
            fx_dy = 0
        if sc < 1:
            img = pygame.transform.scale(img, (max(1, int(size * sc)), max(1, int(size * sc))))
        elif fx["clip"] <= 0 and fx["white"] <= 0 and not c.fainted:
            sy = 1 + 0.022 * breath
            sx = 1 - 0.01 * breath
            img = pygame.transform.scale(img, (int(size * sx), int(size * sy)))
        if fx["white"] > 0:
            wimg = sprites.white_silhouette(c.species, size, flip)
            if sc < 1:
                wimg = pygame.transform.scale(wimg, img.get_size())
            img = img.copy()
            w2 = wimg.copy()
            w2.set_alpha(int(255 * min(1, fx["white"])))
            img.blit(w2, (0, 0))
        r = img.get_rect(midbottom=(cx + fx["dx"], by + fx["dy"] + fx_dy))
        if fx["clip"] > 0:
            h = int(img.get_height() * (1 - fx["clip"]))
            if h <= 0:
                return
            sub = img.subsurface((0, 0, img.get_width(), h))
            surf.blit(sub, (r.x, r.y + img.get_height() - h))
        else:
            surf.blit(img, r)
        tint = fx.get("tint")
        if tint:
            k, p = tint
            col = {"up": (255, 120, 90), "down": (90, 140, 255), "status": (200, 120, 230)}[k]
            for i in range(5):
                yy = r.centery + (60 - ((p * 120 + i * 30) % 120)) * (1 if k == "down" else -1) * -1
                xx = r.x + 30 + i * (r.w - 60) / 4
                pygame.draw.polygon(surf, col, [(xx - 6, yy + (6 if k != "down" else -6)), (xx, yy), (xx + 6, yy + (6 if k != "down" else -6))])

    def draw_info(self, surf, s):
        c = self.side(s).active
        if not self.fx[s]["visible"] and self.mode not in ("faint",):
            return
        if s == "enemy":
            r = pygame.Rect(40, 36, 440, 96)
        else:
            r = pygame.Rect(510, 320, 420, 130)
        panel(surf, r, fill=(250, 248, 236))
        text(surf, c.name, (r.x + 20, r.y + 14), 32, TEXT, bold=True)
        text(surf, "Lv%d" % c.level, (r.right - 20, r.y + 16), 28, TEXT, right=True, bold=True)
        nx = r.x + 22 + font(32, True).size(c.name)[0] + 8
        if s == "enemy" and c.species in self.game.state.caught and not self.trainer:
            surf.blit(sprites.orb((60, 200, 190), 18), (nx, r.y + 18))
            nx += 24
        known = s == "player" or c.species in self.known
        for i, t in enumerate(c.types if known else ["?"]):
            bx = nx + 4 + i * 66
            if t == "?":
                pygame.draw.rect(surf, (150, 150, 160), (bx, r.y + 17, 62, 20), border_radius=6)
                pygame.draw.rect(surf, (40, 40, 50), (bx, r.y + 17, 62, 20), 2, border_radius=6)
                text(surf, "???", (bx + 31, r.y + 28), 18, (255, 255, 255), center=True, bold=True)
            else:
                type_badge(surf, t, bx, r.y + 17, 62, 20)
        if c.status:
            sr = pygame.Rect(r.x + 20, r.y + 52, 52, 22)
            pygame.draw.rect(surf, STATUS_COLORS[c.status], sr, border_radius=5)
            text(surf, STATUS_LABEL[c.status], sr.center, 20, (255, 255, 255), center=True, bold=True)
        text(surf, "HP", (r.x + 84, r.y + 54), 22, (230, 160, 40), bold=True)
        hp_bar(surf, r.x + 116, r.y + 55, r.w - 140, 14, self.disp[s] / c.max_hp)
        if s == "player":
            text(surf, "%d / %d" % (math.ceil(self.disp[s]), c.max_hp), (r.right - 24, r.y + 76), 28, TEXT, right=True)
            text(surf, "XP", (r.x + 20, r.y + 104), 20, (80, 130, 220), bold=True)
            pygame.draw.rect(surf, (60, 60, 70), (r.x + 50, r.y + 106, r.w - 74, 8), border_radius=3)
            pygame.draw.rect(surf, (80, 160, 250), (r.x + 50, r.y + 106, int((r.w - 74) * self.xp_disp), 8),
                             border_radius=3)

    def draw(self, surf):
        surf.blit(sprites.battle_bg(self.theme, (SCREEN_W, 480), self.phase), (0, 0))
        ex, ey = self.ENEMY_POS
        px, py = self.PLAYER_POS
        surf.blit(sprites.platform(self.theme, 320, 80), (ex - 160, ey - 44))
        surf.blit(sprites.platform(self.theme, 380, 90), (px - 190, py - 50))
        self.draw_creature(surf, "enemy")
        self.draw_creature(surf, "player")
        self.ambient.draw_world(surf, (0, 0))
        field = surf.subsurface((0, 0, SCREEN_W, 480))
        if not self.cave and self.theme != "interior" and self.darkness > 0.01:
            vfx.daylight(field, self.darkness * 0.75, clock.tint(self.game.state.clock))
        self.weather_fx.draw(field, self.darkness)
        if getattr(self, "show_trainer", False) and self.trainer:
            img = pygame.transform.scale(sprites.person(self.trainer["look"], "down"), (128, 128))
            surf.blit(img, img.get_rect(midbottom=(ex, ey - 10)))
        if self.throw_info:
            self.draw_throw(surf)
        self.draw_info(surf, "enemy")
        self.draw_info(surf, "player")
        w = self.weather if self.weather not in ("none", None) else ("clear" if not self.cave else None)
        st = self.game.state
        cond_badge(surf, SCREEN_W - 16, 14, w or "none", self.phase, clock.clock_text(st.clock))
        if self.weather_turns > 0:
            text(surf, "%d turns left" % self.weather_turns, (SCREEN_W - 22, 52), 20, (250, 248, 236),
                 shadow=(20, 20, 30), right=True)
        if self.trainer:
            alive = sum(1 for c in self.enemy.party if not c.fainted)
            for i in range(len(self.enemy.party)):
                col = (60, 200, 190) if i < alive else (120, 120, 130)
                surf.blit(sprites.orb(col, 16), (60 + i * 20, 138))
        self.draw_bottom(surf)
        if self.evolve_info:
            self.draw_evolve(surf)
        if self.t < 0.4:
            ov = pygame.Surface((SCREEN_W, SCREEN_H))
            ov.fill((10, 10, 16))
            ov.set_alpha(int(255 * (1 - self.t / 0.4)))
            surf.blit(ov, (0, 0))

    def draw_throw(self, surf):
        ti = self.throw_info
        t = ti["t"]
        ex, ey = self.ENEMY_POS
        target = (ex, ey - 90)
        ground = (ex, ey - 22)
        if t < 0.5:
            p = t / 0.5
            x = 160 + (target[0] - 160) * p
            y = 430 + (target[1] - 430) * p - math.sin(p * math.pi) * 180
            ang = p * 720
        elif t < 0.8:
            x, y = target
            ang = 0
        elif t < 1.1:
            p = (t - 0.8) / 0.3
            x = target[0]
            y = target[1] + (ground[1] - target[1]) * (p * p)
            ang = 0
        else:
            x, y = ground
            ang = 0
            st = t - 1.1
            i = int(st / 0.7)
            if i < ti["shakes"]:
                ph = (st % 0.7) / 0.7
                if ph < 0.5:
                    ang = math.sin(ph / 0.5 * math.pi * 2) * 25
            end_shakes = 1.1 + ti["shakes"] * 0.7
            if t >= end_shakes and not ti["caught"]:
                return
        img = pygame.transform.rotate(sprites.orb(ti["color"], 36), ang)
        surf.blit(img, img.get_rect(center=(x, y)))
        if ti["caught"] and t >= 1.1 + ti["shakes"] * 0.7:
            for k in range(3):
                a = -math.pi / 2 + (k - 1) * 0.6
                d = 30 + (t - (1.1 + ti["shakes"] * 0.7)) * 60
                sx, sy = x + math.cos(a) * d, y + math.sin(a) * d
                pygame.draw.polygon(surf, (255, 230, 90), [(sx, sy - 7), (sx + 3, sy), (sx, sy + 7), (sx - 3, sy)])

    def draw_evolve(self, surf):
        ei = self.evolve_info
        ov = pygame.Surface((SCREEN_W, SCREEN_H))
        ov.fill((14, 12, 30))
        ov.set_alpha(235)
        surf.blit(ov, (0, 0))
        t = ei["t"]
        freq = 2 + t * 4
        show_new = (math.sin(t * freq * 2) > 0) if t < 3.2 else True
        sp = ei["new"] if show_new else ei["old"]
        if t < 3.2:
            img = sprites.white_silhouette(sp, 256)
        else:
            img = sprites.creature(sp, 256)
        surf.blit(img, img.get_rect(center=(SCREEN_W // 2, 250)))
        for k in range(12):
            a = k / 12 * math.pi * 2 + t
            r = 160 + math.sin(t * 3 + k) * 20
            pygame.draw.circle(surf, (255, 240, 180), (int(SCREEN_W / 2 + math.cos(a) * r), int(260 + math.sin(a) * r)), 3)

    def draw_bottom(self, surf):
        r = pygame.Rect(0, 480, SCREEN_W, 160)
        pygame.draw.rect(surf, (44, 52, 74), r)
        pygame.draw.rect(surf, (240, 214, 120), r, 4)
        m = self.mode
        if m not in ("msg", "action", "fight") and self.msg:
            box = pygame.Rect(16, 494, SCREEN_W - 32, 132)
            panel(surf, box)
            for i, line in enumerate(wrap(self.msg, font(32), box.w - 50)[:3]):
                text(surf, line, (box.x + 26, box.y + 22 + i * 36), 32)
        if m == "msg":
            box = pygame.Rect(16, 494, SCREEN_W - 32, 132)
            panel(surf, box)
            lines = wrap(self.msg, font(32), box.w - 50)
            remaining = int(self.chars)
            for i, line in enumerate(lines[:3]):
                text(surf, line[:max(0, remaining)], (box.x + 26, box.y + 22 + i * 36), 32)
                remaining -= len(line) + 1
            if self.chars >= len(self.msg) and self.msg_auto is None:
                off = int(abs(math.sin(self.t * 5)) * 4)
                pygame.draw.polygon(surf, (232, 92, 72), [(box.right - 36, box.bottom - 28 + off),
                                                          (box.right - 22, box.bottom - 28 + off),
                                                          (box.right - 29, box.bottom - 20 + off)])
        elif m == "action":
            box = pygame.Rect(16, 494, 520, 132)
            panel(surf, box)
            text(surf, "What will", (box.x + 26, box.y + 26), 32)
            text(surf, "%s do?" % self.player.active.name, (box.x + 26, box.y + 64), 32, bold=True)
            mb = pygame.Rect(550, 494, 394, 132)
            panel(surf, mb)
            for i, label in enumerate(["FIGHT", "BAG", "TEAM", "RUN"]):
                x = mb.x + 50 + (i % 2) * 180
                y = mb.y + 30 + (i // 2) * 52
                cell = self.action_cell(i)
                pygame.draw.rect(surf, (255, 236, 200) if i == self.menu_sel else (236, 238, 246), cell,
                                 border_radius=10)
                text(surf, label, (x, y), 34, TEXT, bold=True)
                if i == self.menu_sel:
                    cursor(surf, x - 26, y + 12, self.t)
        elif m == "fight":
            c = self.player.active
            box = pygame.Rect(16, 494, 620, 132)
            panel(surf, box)
            for i, mm in enumerate(c.moves):
                x = box.x + 50 + (i % 2) * 290
                y = box.y + 28 + (i // 2) * 52
                cell = self.move_cell(i)
                pygame.draw.rect(surf, (255, 236, 200) if i == self.move_sel else (236, 238, 246), cell,
                                 border_radius=10)
                pygame.draw.rect(surf, TYPE_COLORS[MOVES[mm["name"]]["type"]], (cell.x, cell.y + 8, 6, cell.h - 16),
                                 border_radius=3)
                col = TEXT if mm["pp"] > 0 else (170, 170, 170)
                text(surf, mm["name"], (x, y), 32, col, bold=True)
                if i == self.move_sel:
                    cursor(surf, x - 26, y + 11, self.t)
            info = pygame.Rect(650, 494, 294, 132)
            panel(surf, info)
            mm = c.moves[self.move_sel]
            mv = MOVES[mm["name"]]
            type_badge(surf, mv["type"], info.x + 20, info.y + 18, 90, 26)
            pp_col = TEXT if mm["pp"] > mv["pp"] // 4 else (220, 80, 60)
            text(surf, "PP %d/%d" % (mm["pp"], mv["pp"]), (info.right - 20, info.y + 20), 28, pp_col, right=True)
            pw = "-" if mv["power"] == 0 else str(mv["power"])
            ac = "-" if mv["acc"] is None else str(mv["acc"])
            text(surf, "Power %s   Acc %s" % (pw, ac), (info.x + 20, info.y + 58), 26)
            if mv["power"]:
                pm = self.power_mod(mv)
                if abs(pm - 1.0) > 0.04:
                    text(surf, ("x%.1f" % pm), (info.right - 20, info.y + 58), 26,
                         (40, 150, 60) if pm > 1 else (210, 100, 40), right=True, bold=True)
            elif mv.get("weather"):
                text(surf, "Weather", (info.right - 20, info.y + 58), 24, (90, 110, 190), right=True, bold=True)
            eff = effectiveness(mv["type"], self.enemy.active.types) if mv["power"] else None
            if eff is not None and self.enemy.active.species in self.known:
                label, col = (("Super effective", (40, 160, 60)) if eff > 1 else
                              ("Not very effective", (200, 110, 40)) if 0 < eff < 1 else
                              ("No effect", (180, 60, 60)) if eff == 0 else ("Normal damage", (110, 110, 120)))
                text(surf, label, (info.x + 20, info.y + 92), 24, col, bold=True)
