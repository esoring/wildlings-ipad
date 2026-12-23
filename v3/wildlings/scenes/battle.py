"""The battle on the screen: shows the events of battle/core.py one after another and asks for orders."""
import math
import random

import pygame

from .. import creature_gfx, fx, icons, people_gfx, settings, touch, ui
from ..battle import rules as R
from ..battle.ai import choose, next_member
from ..creature import STATUS_NAMES
from ..data.items import ITEMS
from ..data.moves import CAT_NAMES, MOVES
from ..data.types import TYPE_COLORS, TYPE_NAMES
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text

BOX = pygame.Rect(12, 508, 936, 122)
SPOTS = {1: (((302, 452),), ((660, 452),)), 2: (((352, 474), (196, 400)), ((612, 474), (768, 400)))}
WALL = {1: (((92, 430),), ((872, 430),)), 2: (((52, 484), (66, 380)), ((910, 484), (898, 380)))}
STATUS_COL = {"burn": (226, 90, 50), "poison": (156, 84, 190), "para": (206, 166, 40), "sleep": (110, 122, 180), "chill": (80, 160, 214)}
STAT_LABEL = {"atk": "ATK", "def": "DEF", "mag": "MAG", "res": "WIL", "spd": "SPD", "acc": "AIM", "eva": "EVA", "crit": "CRIT"}
SHOTS = {      # particle, number, size, spread, spin, curve, arc height, light
    "FIRE": ("p_FIRE", 16, 26, 16, 0, 0, 0, (120, 60, 10)), "WATER": ("p_WATER", 16, 22, 12, 0, 0, 26, None), "GRASS": ("p_GRASS", 14, 22, 26, 9, 0.8, 0, None),
    "VOLT": ("p_VOLT", 8, 24, 20, 0, 0, 0, (110, 100, 30)), "STONE": ("p_STONE", 7, 30, 18, 7, 0, 60, None), "EARTH": ("p_EARTH", 9, 26, 26, 4, 0, 40, None),
    "GALE": ("p_GALE", 10, 34, 26, 0, 0, 0, None), "FROST": ("p_FROST", 14, 24, 20, 5, 0, 0, (30, 60, 90)), "BUG": ("p_BUG", 12, 20, 34, 6, 2.2, 0, None),
    "TOXIC": ("p_TOXIC", 12, 24, 18, 2, 0, 34, None), "BRAWL": ("p_BRAWL", 5, 30, 10, 0, 0, 0, None), "METAL": ("p_METAL", 8, 26, 16, 10, 0, 0, None),
    "SHADE": ("p_SHADE", 9, 30, 12, 8, 0, 0, (50, 20, 90)), "MYSTIC": ("p_MYSTIC", 14, 24, 26, 5, 1.2, 0, (90, 50, 90)), "SPIRIT": ("p_SPIRIT", 9, 28, 30, 0, 2.6, 0, (50, 50, 110)),
    "DRAKE": ("p_DRAKE", 14, 28, 14, 3, 0, 0, (60, 40, 120)), "NORMAL": ("p_note", 7, 24, 20, 0, 0, 0, None),
}
BIG = 100


def ease(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 2


class Mon:
    """One Wildling as it stands on the field."""

    def __init__(self, scene, at, c, team, boss):
        self.at, self.c, self.team, self.boss = at, c, team, boss
        self.home = SPOTS[scene.n[at[0]]][at[0]][min(at[1], scene.n[at[0]] - 1)]
        self.flip = at[0] == 0
        f = scene.b.at(at)
        self.top = f.max_hp if f else c.max_hp
        self.hp = float(c.hp)
        self.goal = c.hp
        self.types = list(c.types)
        self.status = c.status
        self.stages = {}
        self.shield = (f.shield, f.shield_max) if f else (0, 0)
        self.name, self.level = c.name, c.level
        self.xp = c.xp_progress()
        self.scale = (scene.b.boss or {}).get("scale", 1.35) if boss else 0.85 if c.size < 0.88 else 1.15 if c.size > 1.14 else 1.0
        self.anim = creature_gfx.Anim(c.species, c.rare, random.randrange(20))
        self.dx = self.dy = 0.0
        self.grow = 0.0              # 0 hidden .. 1 full size
        self.flash = 0.0
        self.white = False
        self.gone = False
        self.slide = 0.0             # the panel comes in
        self.blink = 0.0
        if self.status == "sleep":
            self.anim.rest("sleep")

    @property
    def x(self):
        return self.home[0] + self.dx

    @property
    def y(self):
        return self.home[1] + self.dy

    def mid(self):
        x0, y0, w, h = creature_gfx.meta(self.c.species)["box"]
        return self.x, self.y - max(46, min(120, h * 0.5)) * self.scale

    def mouth(self):
        ax, ay = creature_gfx.anchor(self.c.species, "mouth", self.flip, self.scale)
        return self.x + ax, self.y + ay

    def head(self):
        ax, ay = creature_gfx.anchor(self.c.species, "head", self.flip, self.scale)
        return self.x + ax, self.y + ay

    def draw(self, surf, ox, oy):
        if self.gone or self.grow <= 0.02:
            return
        x, y = self.x + ox, self.y + oy
        fx.shadow(surf, x, self.home[1] + oy + 2, 62 * self.scale * self.grow, 13 * self.scale * self.grow, 90)
        look = ("flat", (255, 255, 255), 0.85 if self.white else round(self.flash * 4) / 4 * 0.8) if self.white or self.flash > 0.12 else None
        if self.blink > 0 and int(self.blink * 20) % 2:
            return
        if self.grow >= 0.99:
            self.anim.draw(surf, x, y, self.flip, look, self.scale)
        else:
            s, dx, dy = creature_gfx.frame(self.c.species, "idle", 0, self.c.rare, self.flip, look or ("flat", (255, 255, 255), 0.85))
            k = self.grow * self.scale
            w, h = max(1, int(s.get_width() * k)), max(1, int(s.get_height() * k))
            q = pygame.transform.scale(s, (w, h))
            q.set_colorkey(s.get_colorkey())
            surf.blit(q, (int(x + dx * k), int(y + dy * k)))


class BattleScene(Scene):
    drag_step = 40

    def __init__(self, game, battle, done=None, backdrop="meadow1", light=(255, 255, 255), music="battle", intro=None, names=None, before=(), after=None,
                 place="", tips=None):
        """intro: first line; before: [(who, look, text)] said before it starts; after: {"win": [...], "lose": [...]} said at the end."""
        super().__init__(game)
        self.b, self.done = battle, done
        self.n = battle.size
        self.music = music
        self.intro_line, self.before, self.after = intro, before, after or {}
        self.place_name = place
        self.tips = tips or []
        pic = fx.backdrop(backdrop)
        fx.tint(pic, light)
        self.pic = pic
        self.mons = {}
        self.parts = fx.Particles()
        self.weather = fx.Weather(battle.weather if battle.weather in ("rain", "storm", "snow", "sand", "ash", "fog", "sunny") else "clear")
        self.weather_turns = 0
        self.pops = []               # [text, x, y, t, color, size]
        self.arcs = []               # lightning: [points, t, colour]
        self.shake = 0.0
        self.dark = 0.0
        self.dark_goal = 0.0
        self.banner = None           # [head, sub, colour, t, icons]
        self.cam = [0.0, 0.0]
        self.cam_goal = [0.0, 0.0]
        self.gauge = list(battle.gauge)
        self.gauge_t = 0.0
        self.people = []             # [look, side, pos, anim, t, dx]
        for side in (0, 1):
            for p, t in enumerate(battle.teams[side]):
                if t.look:
                    spot = WALL[max(self.n[side], len([q for q in battle.teams[side] if q.look]))][side][p]
                    self.people.append({"look": t.look, "side": side, "x": spot[0], "y": spot[1], "anim": "idle", "t": 0.0, "dx": -260.0 if side == 0 else 260.0, "team": t})
        # text
        self.lines, self.shown, self.hold, self.msg = [], 0.0, 0.0, ""
        self.mode = None
        self.sel = 0
        self.who = (0, 0)
        self.answer = None
        self.cres = False
        self.look = False
        self.last_cmd = {}
        self.last_orb = None
        self.last_move = {}
        self.aim = 0
        self.plan = {}
        self.dt = 0.0
        self.orb = None              # {"x","y","item","turn","open"}
        self.queue = []              # learning after the battle
        self.levelbox = None
        self.last_hit = None
        self.closing = False
        self.toast_ok = False
        self.co = self.main()
        self.picking = None             # the choice of a team member; the course of the battle waits for it

    # ------------------------------------------------------------------ time
    @property
    def speed(self):
        v = settings.opt["battle_speed"]
        return v * (2.4 if self.mode is None and touch.held("a") else 1.0)

    def wait(self, t):
        while t > 0:
            t -= self.dt * self.speed
            yield

    def update(self, dt):
        super().update(dt)
        self.dt = dt
        sp = self.speed
        for m in list(self.mons.values()):
            m.anim.update(dt * (sp if not m.anim.loop else 1))
            m.flash = max(0.0, m.flash - dt * 4 * sp)
            m.blink = max(0.0, m.blink - dt * sp)
            m.slide = min(1.0, m.slide + dt * 4)
            if m.hp != m.goal:
                d = (m.goal - m.hp) * min(1, dt * 5 * sp)
                step = m.top * dt * 0.25 * sp
                d = math.copysign(max(abs(d), step), m.goal - m.hp)
                m.hp = m.goal if abs(d) >= abs(m.goal - m.hp) else m.hp + d
        for p in self.people:
            p["t"] += dt
            if p["anim"] == "throw" and p["t"] > 0.7:
                p["anim"], p["t"] = "idle", 0.0
        self.parts.update(dt * sp)
        if self.weather.update(dt) == "thunder":
            self.sfx("thunder")
        self.shake = max(0.0, self.shake - dt * 26 * sp)
        self.dark += (self.dark_goal - self.dark) * min(1, dt * 8 * sp)
        for k in (0, 1):
            self.cam[k] += (self.cam_goal[k] - self.cam[k]) * min(1, dt * 5 * sp)
        self.gauge_t += dt
        for q in self.pops:
            q[3] += dt * sp
        self.pops = [q for q in self.pops if q[3] < 1]
        for q in self.arcs:
            q[1] -= dt * sp
        self.arcs = [q for q in self.arcs if q[1] > 0]
        if self.banner:
            self.banner[3] += dt * sp
        self.shown += dt * max(1, sp) * 1.6 * settings.TEXT_SPEEDS[settings.opt["text_speed"]] if self.lines else 0
        co = self.picking or self.co
        if co:
            try:
                next(co)
            except StopIteration:
                if co is self.picking:
                    self.picking = None
                else:
                    self.co = None

    # ------------------------------------------------------------------ the course of the battle
    def main(self):
        b = self.b
        self.game.music(self.music)
        yield from self.wait(0.25)
        for p in self.people:
            p["dx"] = 260.0 * (-1 if p["side"] == 0 else 1)
        t = 0.0
        while t < 1:
            t += self.dt * 2.6 * self.speed
            for p in self.people:
                p["dx"] = (1 - ease(t)) * 260.0 * (-1 if p["side"] == 0 else 1)
            yield
        for who, look, s in self.before:
            yield from self.speak(who, look, s)
        if self.intro_line:
            yield from self.say(self.intro_line, hold=0.5)
        yield from self.play(b.start())
        while not b.result:
            yield from self.fill()
            if b.result:
                break
            acts = yield from self.orders()
            events = b.turn(acts)
            for a in acts.values():
                self.give_back(a)
            yield from self.play(events)
        yield from self.wait(0.3)
        yield from self.ending()

    def fill(self):
        """Empty places get a new fighter."""
        b = self.b
        while True:
            todo = b.needed()
            if not todo:
                return
            side, pos = todo[0]
            team = b.team_of(side, pos)
            if side == 0 and team.human and any(not m.fainted for m in team.members):
                i = yield from self.pick_member(pos, must=True)
            else:
                i = next_member(b, side, pos)
            if side == 1 and team.look and len(team.alive()) == 1 and team.talks.get("last") and not team.talks.get("_last"):
                team.talks["_last"] = True
                yield from self.speak(team.name, team.look, team.talks["last"])
            yield from self.play(b.replace(side, pos, i))

    def ending(self):
        b = self.b
        r = b.result
        st = self.game.state
        foe = next((t for t in b.teams[1] if t.look), None)
        if r in ("win", "caught"):
            self.game.music("victory")
            for m in self.mons.values():
                if m.at[0] == 0 and not m.gone and not m.c.fainted and m.c.status != "sleep":
                    m.anim.play("happy")
            for p in self.people:
                p["anim"], p["t"] = ("win" if p["side"] == 0 else "lose"), 0.0
        elif r == "lose":
            for p in self.people:
                p["anim"], p["t"] = ("lose" if p["side"] == 0 else "win"), 0.0
        lines = self.after.get(r) or ([foe.talks["lose"]] if r == "win" and foe and foe.talks.get("lose") else [foe.talks["win"]] if r == "lose" and foe and foe.talks.get("win") else [])
        for s in lines:
            if isinstance(s, tuple):
                yield from self.speak(*s)
            else:
                yield from self.speak(foe.name if foe else None, foe.look if foe else None, s)
        coins = b.coins_won()
        if coins and st:
            st.coins += coins
            st.bump("coins", coins)
            self.sfx("coins")
            yield from self.say("You receive *%d coins*." % coins, hold=0.5)
        if r == "lose":
            yield from self.say("Your team needs a rest...", hold=0.8)
        for c, mv in self.queue:
            yield from self.learn(c, mv)
        self.lines = []
        self.closing = True
        done, self.done = self.done, None

        def leave():
            self.game.pop(self)
            if done:
                done(r)
        self.game.push(ui.Fade(self.game, leave, "fade", 0.25))
        yield

    # ------------------------------------------------------------------ text
    def say(self, s, hold=0.0, quick=False):
        s = self.game.fmt(s)
        self.msg = s
        self.lines = ui.layout(s, "l", BOX.w - 56)
        self.shown = 0.0
        n = ui.count(self.lines)
        self.skip = False
        while self.shown < n and not self.skip:
            yield
        self.shown = 9999
        self.skip = False
        t = (0.25 if quick else 0.55 + len(s) * 0.008) + hold
        while t > 0 and not self.skip:
            t -= self.dt * self.speed
            yield
        self.skip = False

    def speak(self, who, look, s):
        """Somebody says something during the battle; waits for a key."""
        self.answer = None
        d = ui.Dialogue(self.game, s if isinstance(s, list) else [s], who, look, side="left" if look and look.startswith(("kit", "player")) else "right")
        d.opaque = False
        self.lines = []
        self.game.push(d, lambda r: setattr(self, "answer", True))
        while self.answer is None:
            yield
        self.answer = None

    # ------------------------------------------------------------------ orders
    def orders(self):
        b = self.b
        if b.first == "them" and b.round == 0:
            return {}
        acts, spots = {}, []
        self.plan = {}
        self.cres = False
        for p in range(b.size[0]):
            f = b.place[0][p]
            if not f or f.down:
                continue
            if f.team.human or settings.opt.get("friend_orders"):
                spots.append((0, p))
            else:
                acts[(0, p)] = self.plan[(0, p)] = choose(b, f)
        i = 0
        while i < len(spots):
            a = yield from self.ask(spots[i])
            if a == "back":
                if i > 0:
                    i -= 1
                    self.give_back(acts.pop(spots[i], {}))
                    self.plan.pop(spots[i], None)
                continue
            acts[spots[i]] = self.plan[spots[i]] = a
            i += 1
        self.mode = None
        self.lines = []
        return acts

    def ask(self, at):
        self.who, self.mode, self.answer = at, "cmd", None
        self.sel = min(self.last_cmd.get(at, 0), len(self.commands()) - 1)
        self.lines = []
        m = self.mons.get(at)
        self.cam_goal = [0, 0]
        if m and self.n[0] > 1:
            m.anim.play("happy" if m.c.status != "sleep" else "sleep")
        while self.answer is None:
            yield
        a, self.answer = self.answer, None
        self.mode = None
        return a

    def commands(self):
        b, f = self.b, self.b.at(self.who)
        out = [("fight", "Fight", "sword")]
        if b.can_catch and f and f.team.human:
            out.append(("orb", "Orb", self.best_orb() or "Bond Orb"))
        if not b.no_items and f and f.team.human:
            out.append(("bag", "Bag", "bag"))
        out.append(("team", "Team", "team"))
        if b.can_run:
            out.append(("run", "Run", "run"))
        return out

    def best_orb(self):
        bag = self.game.state.bag if self.game.state else {}
        if self.last_orb and bag.get(self.last_orb):
            return self.last_orb
        orbs = [n for n in bag if ITEMS[n]["kind"] == "orb"]
        return min(orbs, key=lambda n: ITEMS[n]["price"] or 9999) if orbs else None

    def act(self, a):
        if self.closing:
            return
        if self.mode is None:
            if a in ("a", "b"):
                self.skip = True
            return
        getattr(self, "_act_" + self.mode)(a)

    def _act_cmd(self, a):
        c = self.commands()
        if a in ("left", "right"):
            self.sel = (self.sel + (1 if a == "right" else -1)) % len(c)
            self.sfx("move")
        elif a in ("up", "down"):
            half = (len(c) + 1) // 2
            self.sel = (self.sel + half) % len(c) if len(c) > 3 else self.sel
            self.sfx("move")
        elif a == "a":
            self.command(c[self.sel][0])
        elif a in ("l", "r", "journal"):
            self.look = not self.look
            self.sfx("move")
        elif a == "b":
            if self.look:
                self.look = False
            elif self.who[1] > 0 or self.n[0] > 1:
                self.sfx("back")
                self.answer = "back"

    def command(self, what):
        self.last_cmd[self.who] = [c[0] for c in self.commands()].index(what)
        self.sel = self.last_cmd[self.who]
        f = self.b.at(self.who)
        if what == "fight":
            self.sfx("ok")
            if not any(m["pp"] > 0 for m in f.c.moves):
                self.answer = {"do": "move", "i": 0}
                return
            self.mode = "moves"
            self.sel = min(self.last_move.get(f.c.uid, 0), len(f.c.moves) - 1)
        elif what == "orb":
            self.sfx("ok")
            from .bag import BagScreen
            self.game.push(BagScreen(self.game, mode="orbs", battle=self), self._bag_done)
        elif what == "bag":
            self.sfx("ok")
            from .bag import BagScreen
            self.game.push(BagScreen(self.game, mode="battle", battle=self), self._bag_done)
        elif what == "team":
            self.sfx("ok")
            self.picking = self.switch()
        elif what == "run":
            self.sfx("ok")
            self.answer = {"do": "run"}

    def _bag_done(self, r):
        """r: None, or {"item": name} / {"item": name, "on": index}."""
        if not r:
            return
        d = ITEMS[r["item"]]
        if d["kind"] == "orb":
            self.last_orb = r["item"]
            foes = [g for g in self.b.fighters(1)]
            if len(foes) > 1:
                self.pending = {"do": "orb", "item": r["item"]}
                self.mode, self.aim = "aim", 0
                return
            self.take(r["item"])
            self.answer = {"do": "orb", "item": r["item"], "t": foes[0].at}
        else:
            self.take(r["item"])
            self.answer = {"do": "item", "item": r["item"], "on": r.get("on", 0)}

    def take(self, item):
        if self.game.state:
            self.game.state.use_item(item)

    def give_back(self, a):
        """An orb or a remedy that was chosen but not used."""
        if a.get("item") and not a.get("used") and self.game.state:
            self.game.state.add_item(a["item"])

    def switch(self):
        i = yield from self.pick_member(self.who[1], must=False)
        if i is not None:
            self.answer = {"do": "switch", "to": i}
        else:
            self.mode = "cmd"

    def pick_member(self, pos, must):
        """Lets the player choose a team member; returns its index or None."""
        from .party import PartyPicker
        b = self.b
        team = b.team_of(0, pos)
        out = [f.c for f in b.place[0] if f and not f.down]
        planned = [a.get("to") for s, a in self.plan.items() if a.get("do") == "switch" and s != self.who]

        def ok(c):
            if c.fainted:
                return False, "%s needs a rest." % c.name
            if c in out:
                return False, "%s is fighting already." % c.name
            if team.members.index(c) in planned:
                return False, "%s is on its way already." % c.name
            return True, ""

        got = []
        foes = [g for g in b.fighters(1)]
        self.game.push(PartyPicker(self.game, team.members, "Who comes next?" if must else "Switch with whom?", ok, cancel=not must, foes=foes), got.append)
        while not got:
            yield
        yield
        return team.members.index(got[0]) if got[0] is not None else None

    # -- moves
    def _act_moves(self, a):
        mv = self.b.at(self.who).c.moves
        if a in ("left", "right"):
            i = self.sel ^ 1
            if i < len(mv):
                self.sel = i
                self.sfx("move")
        elif a in ("up", "down"):
            i = self.sel + (2 if a == "down" else -2)
            if 0 <= i < len(mv):
                self.sel = i
                self.sfx("move")
        elif a == "a":
            self.choose_move(self.sel)
        elif a in ("r", "l", "run"):
            self.toggle_cres()
        elif a == "b":
            self.sfx("back")
            self.mode, self.sel = "cmd", 0
            self.cres = False

    def toggle_cres(self):
        if self.b.gauge[0] >= R.GAUGE and not any(p.get("cres") for p in self.plan.values()):
            self.cres = not self.cres
            self.sfx("crescendo" if self.cres else "back")

    def choose_move(self, i):
        f = self.b.at(self.who)
        if i >= len(f.c.moves):
            return
        self.sel = i
        slot = f.c.moves[i]
        if slot["pp"] <= 0:
            self.sfx("no")
            self.pop_word("Out of breath!", self.mons[self.who], (250, 160, 150))
            return
        self.last_move[f.c.uid] = i
        m = MOVES[slot["name"]]
        a = {"do": "move", "i": i}
        if self.cres and m["power"]:
            a["cres"] = True
        foes = self.b.fighters(1)
        aimed = m["power"] or any(k in m for k in ("status", "foe_stat"))
        self.sfx("ok")
        if aimed and len(foes) > 1 and not m.get("spread") and not a.get("cres"):
            self.pending = a
            self.mode, self.aim = "aim", 0
            best = max(range(len(foes)), key=lambda k: R.effect(m["type"], foes[k].types))
            self.aim = best
            return
        a["t"] = foes[0].at if foes else (1, 0)
        self.answer = a

    def _act_aim(self, a):
        foes = self.b.fighters(1)
        if a in ("left", "right", "up", "down"):
            self.aim = (self.aim + 1) % len(foes)
            self.sfx("move")
        elif a == "a":
            self.shoot(foes[self.aim])
        elif a == "b":
            self.sfx("back")
            self.mode = "moves" if self.pending["do"] == "move" else "cmd"
            self.sel = self.pending.get("i", 0)

    def shoot(self, g):
        self.sfx("ok")
        a = dict(self.pending, t=g.at)
        if a["do"] == "orb":
            self.take(a["item"])
        self.answer = a

    def tap(self, pos):
        if self.mode is None:
            self.skip = True
            return True
        return super().tap(pos)

    # ------------------------------------------------------------------ showing events
    def play(self, events):
        for k, e in enumerate(events):
            fn = getattr(self, "ev_" + e["e"], None)
            if fn:
                r = fn(e)
                if r is not None:
                    yield from r

    def pop_word(self, s, m, color=INK, size="l", dy=0):
        x, y = m.mid() if hasattr(m, "mid") else m
        self.pops.append([s, x, y - 50 - dy, 0.0, color, size])

    def ev_text(self, e):
        if e.get("quick") and self.last_hit and settings.opt["battle_fx"] != "off":
            eff = e.get("eff")
            s, col = ("Critical!", (255, 226, 110)) if eff is None else ("Very effective!", (255, 190, 90)) if eff > 0 else ("Not very effective", (190, 200, 224))
            self.pop_word(s, self.last_hit, col, "l" if eff != -1 else "s", 40 if eff is None else 16)
            return self.wait(0.12)
        return self.say(e["s"], 0.7 if e.get("hold") else 0.0, e.get("quick", False))

    def _throw_from(self, at, team):
        for p in self.people:
            if p["team"] is team:
                p["anim"], p["t"] = "throw", 0.0
                return p["x"], p["y"] - 90
        return (-20, 380) if at[0] == 0 else (SCREEN_W + 20, 380)

    def ev_enter(self, e):
        at, c, team = e["at"], e["c"], e["team"]
        st = self.game.state
        m = Mon(self, at, c, team, e["boss"])
        self.mons[at] = m
        if at[0] == 1 and st:
            st.see(c.species, c.rare, self.place_name or None)
        if team.wild and at[0] == 1:
            m.dx = 0
            t = 0.0
            m.grow = 1.0
            m.white = True
            while t < 1:
                t += self.dt * 3.4 * self.speed
                m.dx = (1 - ease(t)) * 220
                yield
            m.white = False
            self.cry(c)
            m.anim.play("special")
            if c.rare:
                yield from self.sparkle(m)
            yield from self.say("%s!" % (("A shining *%s* appeared" if c.rare else "*%s* rises before you" if e["boss"] else "A wild *%s* appeared") % c.name), 0.2)
            return
        if at[0] == 0 or team.look:
            who = "Go" if team.human else team.name + " sends out"
            line = "Go, *%s*!" % c.name if team.human else "%s sends out *%s*!" % (team.name, c.name)
            x0, y0 = self._throw_from(at, team)
            self.sfx("throw")
            o = {"x": x0, "y": y0, "item": c.orb if c.orb in ITEMS else "Bond Orb", "turn": 0.0}
            self.orb = o
            self.lines = ui.layout(self.game.fmt(line), "l", BOX.w - 56)
            self.shown = 0
            t, (x1, y1) = 0.0, (m.home[0], m.home[1] - 40)
            while t < 1:
                t += self.dt * 2.7 * self.speed
                k = min(1, t)
                o["x"], o["y"] = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - math.sin(k * math.pi) * 90
                o["turn"] = k * 14
                yield
            self.orb = None
        self.sfx("orb_open")
        self.burst(m.home[0], m.home[1] - 50, "p_star", 12, 190, 22, light=(70, 70, 90))
        m.white = True
        t = 0.0
        while t < 1:
            t += self.dt * 4.2 * self.speed
            m.grow = 0.15 + 0.85 * ease(t)
            yield
        m.grow = 1.0
        yield from self.wait(0.08)
        m.white = False
        self.cry(c)
        m.anim.play("happy" if at[0] == 0 else "special")
        if c.rare:
            yield from self.sparkle(m)
        yield from self.wait(0.42)

    def sparkle(self, m):
        self.sfx("rare")
        x, y = m.mid()
        for k in range(18):
            a = k * math.tau / 9
            self.parts.add("p_star", x + math.cos(a) * 20, y + math.sin(a) * 20, math.cos(a) * 90, math.sin(a) * 90, 0.9, 10 + k % 3 * 8, delay=0.05 * (k // 9) + 0.02 * k, drag=1.4, spin=4, light=(60, 50, 20))
        yield from self.wait(0.7)

    def ev_leave(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        yield from self.say("%s, come back!" % m.name if m.team.human else "%s calls %s back." % (m.team.name, m.name), quick=True)
        m.white = True
        self.sfx("orb_close")
        t = 0.0
        while t < 1:
            t += self.dt * 4 * self.speed
            m.grow = max(0.0, 1 - t)
            yield
        m.gone = True

    def ev_ability(self, e):
        m = self.mons.get(e["at"])
        if m:
            self.sfx("ability")
            self.banner = [e["s"], m.name, (70, 90, 160), 0.0, m.c, m.at[0]]
            self.parts.add("p_ring", *m.mid(), life=0.5, size=30, grow=300)
            yield from self.wait(0.75)
            self.banner = None

    def ev_gauge(self, e):
        self.gauge[e["side"]] = e["n"]
        self.gauge_t = 0.0
        if e["side"] == 0 and e["n"] >= R.GAUGE:
            self.sfx("harmony")

    def ev_weather(self, e):
        w = e["w"]
        self.weather.set(w if w in ("rain", "storm", "snow", "sand", "ash", "fog", "sunny") else "clear")
        self.sfx({"storm": "thunder", "rain": "rain", "sand": "wind", "snow": "wind", "ash": "wind"}.get(w, "ability"))
        return self.wait(0.35)

    # -- moves
    def ev_move(self, e):
        at, m = e["at"], MOVES[e["m"]]
        u = self.mons.get(at)
        if not u:
            return
        self.move, self.move_to = e, [self.mons[t] for t in e["to"] if t in self.mons]
        full = settings.opt["battle_fx"]
        ty = m["type"]
        big = e["cres"] or m["power"] >= BIG
        self.lines = ui.layout("%s: *%s*!" % (u.name, e["m"]), "l", BOX.w - 56)
        self.shown = 0
        if e["combo"]:
            c = e["combo"]
            self.sfx("combo")
            self.banner = [c["name"], "Duo combo", TYPE_COLORS[c["types"][0]], 0.0, u.c, at[0], TYPE_COLORS[c["types"][1]]]
            self.dark_goal = 0.35
            yield from self.wait(0.85)
            self.banner = None
        if e["cres"]:
            self.sfx("crescendo")
            self.banner = ["Crescendo!", e["m"], (200, 140, 40), 0.0, u.c, at[0], (240, 200, 90)]
            self.dark_goal = 0.5
            x, y = u.mid()
            for k in range(16):
                a = k * math.tau / 16
                self.parts.add("p_note", x + math.cos(a) * 120, y + math.sin(a) * 90, -math.cos(a) * 150, -math.sin(a) * 110, 0.8, 26, delay=k * 0.02, light=(70, 50, 10))
            yield from self.wait(1.0)
            self.banner = None
        if full == "off":
            yield from self.wait(0.3)
            self.dark_goal = 0.0
            return
        if big:
            self.dark_goal = max(self.dark_goal, 0.3)
        side = 1 if at[0] == 0 else -1
        self.cam_goal = [-side * 10, 0]
        if not m["power"]:
            u.anim.play("special")
            self.sfx("fx_" + ty.lower())
            yield from self.wait(0.16)
            x, y = u.mid()
            for k in range(12):
                a = k * math.tau / 12
                self.parts.add("p_" + ty, x + math.cos(a) * 56, y + 40 + math.sin(a) * 16, 0, -110 - 40 * (k % 3), 0.7, 18, delay=k * 0.025, fade=True)
            self.parts.add("p_ring", x, y, life=0.5, size=30, grow=280)
            for t in self.move_to:
                if t is not u:
                    self.shots(u, t, ty, 0.6)
            yield from self.wait(0.6)
        elif m.get("touch"):
            u.anim.play("attack")
            yield from self.wait(0.14)
            tx = sum(t.x for t in self.move_to) / len(self.move_to) if self.move_to else u.x
            ty_ = sum(t.y for t in self.move_to) / len(self.move_to) if self.move_to else u.y
            dx, dy = tx - u.x - side * 96, ty_ - u.y + 2
            t = 0.0
            self.sfx("dash")
            while t < 1:
                t += self.dt * 7.5 * self.speed
                k = ease(t) if t < 1 else 1
                u.dx, u.dy = dx * k, dy * k - math.sin(min(1, t) * math.pi) * 24
                yield
            for q in self.move_to:
                self.impact(q, ty, big)
            self.sfx("fx_" + ty.lower())
        else:
            u.anim.play("special")
            yield from self.wait(0.24)
            self.sfx("fx_" + ty.lower())
            if ty == "VOLT":
                for t in self.move_to:
                    self.bolt(u.mouth(), t.mid())
                    self.arcs.append([self.zig((t.mid()[0] + 30, -20), t.mid()), 0.42, (255, 246, 160)])
            if ty in ("STONE", "EARTH"):
                self.shake = max(self.shake, 7 if not big else 13)
                for t in self.move_to:
                    x, y = t.mid()
                    for k in range(8 if not big else 14):
                        self.parts.add("p_STONE" if ty == "STONE" else "p_EARTH", x + random.uniform(-70, 70), y - 330 - k * 22, 0, 560, 0.6, random.choice((24, 30, 38)), spin=6, delay=k * 0.02)
                yield from self.wait(0.3)
            else:
                for t in self.move_to:
                    self.shots(u, t, ty, 1.7 if big else 1.0)
                yield from self.wait(0.44)
            for t in self.move_to:
                self.impact(t, ty, big)
        self.dark_goal = 0.0

    def shots(self, u, t, ty, k=1.0):
        name, n, size, spread, spin, curve, arc, light = SHOTS[ty]
        (x0, y0), (x1, y1) = u.mouth(), t.mid()
        life = 0.42
        n = int(n * k) if settings.opt["particles"] == "full" else max(3, int(n * k) // 3)
        for i in range(n):
            a, b = random.uniform(-spread, spread) * 0.4, random.uniform(-spread, spread)
            vx, vy = (x1 - x0) / life, (y1 + b - y0) / life
            g = 0
            if arc:
                vy -= arc * 4 / life
                g = arc * 8 / life ** 2
            self.parts.add(name, x0, y0 + a, vx, vy, life + 0.04, size * random.uniform(0.75, 1.2) * (1.15 if k > 1.4 else 1), grav=g, spin=spin, delay=i * 0.018, fade=False, light=light if i % 3 == 0 else None,
                           turn=random.randrange(12) if spin else 0)

    def impact(self, t, ty, big=False):
        x, y = t.mid()
        name = SHOTS[ty][0] if ty != "NORMAL" else "p_star"
        self.burst(x, y, name, 14 if big else 8, 260 if big else 190, 30 if big else 24, light=[c // 3 for c in TYPE_COLORS[ty]])
        self.parts.add("p_ring", x, y, life=0.32, size=26, grow=620 if big else 420)
        self.burst(x, y, "p_star", 5, 240, 26)

    def burst(self, x, y, name, n, v, size, light=None):
        if settings.opt["particles"] != "full":
            n = max(2, n // 3)
        for i in range(n):
            a = i * math.tau / n + random.uniform(-0.3, 0.3)
            s = v * random.uniform(0.5, 1.1)
            self.parts.add(name, x, y, math.cos(a) * s, math.sin(a) * s * 0.8 - 40, random.uniform(0.35, 0.6), size * random.uniform(0.6, 1.1), grow=-16, grav=220, drag=1.8, spin=random.uniform(-8, 8), light=light if i % 3 == 0 else None)

    @staticmethod
    def zig(a, b, n=9, amp=22):
        pts = [a]
        for i in range(1, n):
            k = i / n
            pts.append((a[0] + (b[0] - a[0]) * k + random.uniform(-amp, amp), a[1] + (b[1] - a[1]) * k + random.uniform(-amp, amp)))
        return pts + [b]

    def bolt(self, a, b):
        for k in range(3):
            self.arcs.append([self.zig(a, b), 0.3 + 0.08 * k, (255, 240, 140)])

    def back_home(self, u):
        """After a leap the attacker hops back."""
        x, y = u.dx, u.dy
        t = 0.0
        while t < 1:
            t += self.dt * 6.5 * self.speed
            k = max(0.0, 1 - t)
            u.dx, u.dy = x * k, y * k - math.sin(min(1, t) * math.pi) * 16
            yield
        u.dx = u.dy = 0.0

    def settle(self):
        for u in self.mons.values():
            if (abs(u.dx) > 1 or abs(u.dy) > 1) and not u.gone:
                return self.back_home(u)
        return None

    def ev_hit(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        m.goal = e["hp"]
        self.last_hit = m
        if e.get("soft"):
            m.flash = 0.6
            self.sfx("hurt")
            self.pop_word("-%d" % e["dmg"], m, (250, 180, 170), "s")
            yield from self.wait(0.35)
            return
        eff = e["eff"]
        m.flash = 1.0
        if m.c.status != "sleep":
            m.anim.play("hurt")
        self.shake = max(self.shake, 12 if e["crit"] else 9 if eff > 1.2 else 5 if eff > 0.8 else 2)
        self.sfx("crit" if e["crit"] else "hit_big" if eff > 1.2 else "hit" if eff > 0.8 else "hit_weak")
        self.pop_word(str(e["dmg"]), m, (255, 226, 110) if e["crit"] else (255, 196, 110) if eff > 1.2 else INK if eff > 0.8 else (190, 200, 224), "h" if e["crit"] or eff > 1.2 else "l", -20)
        push = 16 if m.at[0] == 1 else -16
        t = 0.0
        x = m.dx
        while t < 1:
            t += self.dt * 6 * self.speed
            m.dx = x + math.sin(min(1, t) * math.pi) * push
            yield
        m.dx = x
        s = self.settle()
        if s:
            yield from s
        self.cam_goal = [0, 0]
        yield from self.wait(0.12)

    def ev_miss(self, e):
        m = self.mons.get(e["at"])
        if m:
            self.sfx("miss")
            self.pop_word("No effect" if e.get("none") else "Miss", m, (200, 208, 230))
            if not e.get("none"):
                t = 0.0
                while t < 1:
                    t += self.dt * 5 * self.speed
                    m.dx = math.sin(min(1, t) * math.pi) * (46 if m.at[0] == 1 else -46)
                    yield
                m.dx = 0.0
        s = self.settle()
        if s:
            yield from s
        self.cam_goal = [0, 0]

    def ev_block(self, e):
        m = self.mons.get(e["at"])
        if m:
            self.sfx("block")
            x, y = m.mid()
            self.parts.add("shield", x, y, life=0.6, size=110, grow=60)
        s = self.settle()
        if s:
            yield from s
        yield from self.wait(0.2)

    def ev_heal(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        if m.gone:
            m.gone, m.grow, m.dy = False, 1.0, 0.0
        d = int(e["hp"] - m.goal)
        m.goal = e["hp"]
        self.sfx("heal")
        x, y = m.mid()
        for k in range(10):
            self.parts.add("p_heart" if k % 3 == 0 else "p_star", x + random.uniform(-56, 56), y + 50, 0, -90 - 50 * random.random(), 0.8, 16, delay=k * 0.03, light=(20, 60, 30))
        if d > 0:
            self.pop_word("+%d" % d, m, (150, 240, 160))
        yield from self.wait(0.4)

    def ev_status(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        m.status = e["st"]
        m.anim.rest("sleep" if e["st"] == "sleep" else "idle")
        if e["st"]:
            self.sfx("status")
            x, y = m.mid()
            name = {"burn": "p_FIRE", "poison": "p_TOXIC", "para": "p_VOLT", "sleep": "p_note", "chill": "p_FROST"}[e["st"]]
            for k in range(8):
                self.parts.add(name, x + random.uniform(-50, 50), y + random.uniform(-10, 40), 0, -70, 0.7, 20, delay=k * 0.04)
            return self.wait(0.3)

    def ev_stat(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        n = m.stages.get(e["k"], 0) + e["n"]
        m.stages[e["k"]] = max(-6, min(6, n))
        up = e["n"] > 0
        self.sfx("buff" if up else "debuff")
        x, y = m.mid()
        for k in range(7):
            self.parts.add("p_up" if up else "p_down", x + (k - 3) * 17, y + (44 if up else -60), 0, -130 if up else 130, 0.6, 18, delay=(k * 3 % 7) * 0.03)
        yield from self.wait(0.24)

    def ev_reset(self, e):
        for m in self.mons.values():
            m.stages = {}

    def ev_shield(self, e):
        m = self.mons.get(e["at"])
        if m:
            m.shield = (e["n"], e["top"])
            x, y = m.mid()
            if e["n"] < e["top"]:
                self.sfx("shield" if e["n"] else "break")
                self.parts.add("shield", x, y, life=0.4, size=90, grow=120)
                if e["n"] == 0:
                    self.shake = 14
                    self.burst(x, y, "p_METAL", 16, 320, 26)

    def ev_phase(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        m.goal = e["hp"]
        self.dark_goal = 0.55
        self.sfx("roar")
        self.cry(m.c)
        self.shake = 16
        m.white = True
        x, y = m.mid()
        self.parts.add("p_ring", x, y, life=0.7, size=40, grow=900)
        self.parts.add("p_ring", x, y, life=0.8, size=30, grow=600, delay=0.12)
        yield from self.wait(0.35)
        m.white = False
        m.anim.play("special")
        yield from self.wait(0.6)
        self.dark_goal = 0.0

    def ev_types(self, e):
        m = self.mons.get(e["at"])
        if m:
            m.types = list(e["types"])

    def ev_item(self, e):
        self.sfx("item")
        m = self.mons.get(e["at"])
        if m:
            x, y = m.head()
            self.parts.add(e["item"], x, y - 40, 0, -20, 0.9, 40)
        return self.wait(0.3)

    def ev_orb(self, e):
        m = self.mons.get(e["at"])
        x0, y0 = self._throw_from((0, 0), next(t for t in self.b.teams[0] if t.human))
        x1, y1 = m.mid()
        o = self.orb = {"x": x0, "y": y0, "item": e["item"], "turn": 0.0}
        self.lines = ui.layout("You throw a *%s*!" % e["item"], "l", BOX.w - 56)
        self.shown = 0
        self.sfx("throw")
        t = 0.0
        while t < 1:
            t += self.dt * 2.2 * self.speed
            k = min(1, t)
            o["x"], o["y"] = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k - math.sin(k * math.pi) * 120
            o["turn"] = k * 18
            yield
        self.sfx("orb_open")
        self.burst(x1, y1, "p_star", 10, 180, 20, light=(80, 80, 110))
        m.white = True
        t = 0.0
        while t < 1:
            t += self.dt * 3.6 * self.speed
            m.grow = max(0.0, 1 - t)
            m.dy = -40 * t
            yield
        m.grow, m.dy = 0.0, 0.0
        floor = m.home[1] - 16
        t, y = 0.0, o["y"]
        while t < 1:
            t += self.dt * 2.6 * self.speed
            k = min(1, t)
            o["y"] = y + (floor - y) * (k * k if k < 0.6 else 0.36 + 0.64 * (1 - abs(math.sin((k - 0.6) / 0.4 * math.pi)) * 0.4 * (1 - k))) if k < 1 else floor
            yield
        o["turn"] = 0
        self.sfx("orb_land")
        yield from self.wait(0.35)
        for s in range(min(3, e["shakes"])):
            self.sfx("orb_shake%d" % (s + 1))
            self.parts.add("p_note", o["x"] + 18, o["y"] - 20, 20, -70, 0.9, 22, light=(50, 40, 10))
            t = 0.0
            while t < 1:
                t += self.dt * 2.6 * self.speed
                o["turn"] = math.sin(min(1, t) * math.tau) * 1.6
                yield
            o["turn"] = 0
            yield from self.wait(0.32)
        if e["ok"]:
            self.sfx("caught")
            self.burst(o["x"], o["y"], "p_star", 16, 230, 26, light=(90, 80, 30))
            for k in range(8):
                self.parts.add("p_note", o["x"] + random.uniform(-40, 40), o["y"], random.uniform(-30, 30), -120, 1.1, 24, delay=k * 0.05)
            m.gone = True
            yield from self.say("*%s* sings along! It wants to come with you." % e["c"].name, 0.9)
            self.orb = None
        else:
            self.sfx("orb_open")
            self.orb = None
            self.burst(o["x"], o["y"], "p_star", 10, 220, 20)
            t = 0.0
            while t < 1:
                t += self.dt * 4 * self.speed
                m.grow = ease(t)
                yield
            m.grow, m.white = 1.0, False
            self.cry(m.c)
            yield from self.say(("Oh no, it broke free!", "So close to a first note!", "Almost! It was humming already!")[min(2, e["shakes"])], 0.2)

    def ev_faint(self, e):
        m = self.mons.get(e["at"])
        if not m:
            return
        yield from self.wait(0.15)
        self.sfx("ko")
        self.cry(m.c, 0.75)
        x, y = m.mid()
        m.anim.play("hurt")
        t = 0.0
        while t < 1:
            t += self.dt * 1.7 * self.speed
            m.dy = ease(t) * 14
            m.flash = 0.9
            m.grow = 1.0 if t < 0.4 else max(0.05, 1 - (t - 0.4) / 0.6)
            if random.random() < 0.5:
                self.parts.add("p_note" if random.random() < 0.5 else "p_star", x + random.uniform(-50, 50), y + random.uniform(-10, 40), random.uniform(-14, 14), -110, 0.9, 18, light=(40, 40, 60))
            yield
        m.gone = True

    def ev_xp(self, e):
        st = self.game.state
        c = next((x for t in self.b.teams[0] if t.human for x in t.members if x.uid == e["uid"]), None)
        m = self.mons.get(e["at"]) if e["at"] else None
        if m and not m.gone:
            self.pop_word("+%d XP" % e["n"], (m.x, m.y - 90), (150, 214, 255), "s")
            self.sfx("xp")
            ups = [x for x in e["ev"] if x[0] == "level"]
            goal = 1.0 if ups else c.xp_progress()
            while m.xp < goal - 0.005:
                m.xp = min(goal, m.xp + self.dt * 1.5 * self.speed)
                yield
            if ups:
                m.xp = 0.0
        for k, v in e["ev"]:
            if k == "level":
                if m:
                    m.level, m.top = c.level, self.b.at(m.at).max_hp if self.b.at(m.at) else c.max_hp
                    m.goal = e["hp"]
                    m.xp = c.xp_progress()
                    self.sfx("levelup")
                    x, y = m.mid()
                    for q in range(14):
                        self.parts.add("p_star", x + random.uniform(-60, 60), y + 60, 0, -170, 0.8, 20, delay=q * 0.02, light=(50, 60, 20))
                    m.anim.play("happy")
                    self.levelbox = c
                    yield from self.say("*%s* reached level %d!" % (c.name, v), 0.7)
                    self.levelbox = None
                else:
                    self.pops.append(["%s: level %d!" % (c.name, v), 480, 250 + 26 * (e["i"] % 4), 0.0, (190, 230, 255), "l"])
                    self.sfx("levelup")
                    yield from self.wait(0.3)
            elif k == "learn":
                if m:
                    yield from self.learn(c, v)
                else:
                    self.queue.append((c, v))
            elif k == "talent":
                self.game.toast("A new talent to choose", c.name, "star", "gold", None)

    def learn(self, c, mv):
        if c.has_move(mv):
            return
        if c.learn(mv):
            self.sfx("learn")
            yield from self.say("*%s* learned *%s*!" % (c.name, mv), 0.4)
            return
        from .party import LearnMove
        got = []
        self.lines = []
        self.game.push(LearnMove(self.game, c, mv), got.append)
        while not got:
            yield
        yield

    def cry(self, c, pitch=1.0):
        from .. import audio
        audio.cry(c.species, pitch)

    # ------------------------------------------------------------------ drawing
    def draw(self, surf):
        self.hot = []
        sh = self.shake if settings.opt["shake"] else 0
        ox = int(self.cam[0] + (random.uniform(-sh, sh) if sh else 0))
        oy = int(self.cam[1] + (random.uniform(-sh, sh) * 0.6 if sh else 0))
        surf.blit(self.pic, (-20 + ox, oy - 4))
        if self.dark > 0.02:
            v = int(255 * (1 - self.dark)) // 8 * 8
            fx.tint(surf, (v, v, min(255, v + 16)), rect=(0, 0, SCREEN_W, BOX.y + 90))
        for p in sorted(self.people, key=lambda p: p["y"]):
            s, dx, dy = people_gfx.fighter(p["look"], p["anim"], p["t"])
            x, y = p["x"] + p["dx"] + ox, p["y"] + oy
            fx.shadow(surf, x, y, 34, 9)
            if p["side"] == 0:
                s = self._flipped(p["look"], p["anim"], p["t"], s)
                dx = -(dx + s.get_width())
            surf.blit(s, (int(x + dx), int(y + dy)))
        for m in sorted(self.mons.values(), key=lambda m: m.y):
            m.draw(surf, ox, oy)
        if self.orb:
            o = self.orb
            s = fx.sprite(o["item"], 40, 0)
            if o["turn"]:
                s = pygame.transform.rotate(s, -o["turn"] * 20)
            surf.blit(s, (int(o["x"] + ox) - s.get_width() // 2, int(o["y"] + oy) - s.get_height() // 2))
        for pts, t, col in self.arcs:
            pts = [(x + ox, y + oy) for x, y in pts]
            pygame.draw.lines(surf, (150, 130, 255), False, pts, 7)
            pygame.draw.lines(surf, col, False, pts, 4)
            pygame.draw.lines(surf, (255, 255, 255), False, pts, 2)
        self.parts.draw(surf, ox, oy)
        self.weather.draw(surf)
        if self.mode == "aim":
            self.draw_aim(surf)
        for s, x, y, t, col, size in self.pops:
            fx.text_pop(surf, s, x, y, t, col, size)
        self.draw_hud(surf)
        if self.banner:
            self.draw_banner(surf)
        self.draw_box(surf)
        if self.levelbox:
            self.draw_levelbox(surf)
        if self.look and self.mode == "cmd":
            self.draw_look(surf)

    _flip = {}

    def _flipped(self, look, anim, t, s):
        k = (id(s), look, anim)
        q = self._flip.get(k)
        if q is None or q[0] is not s:
            f = pygame.transform.flip(s, True, False)
            f.set_colorkey(s.get_colorkey())
            if len(self._flip) > 40:
                self._flip.clear()
            q = self._flip[k] = (s, f)
        return q[1]

    def draw_aim(self, surf):
        foes = self.b.fighters(1)
        for k, g in enumerate(foes):
            m = self.mons.get(g.at)
            if not m:
                continue
            x, y = m.mid()
            r = pygame.Rect(0, 0, 190, 190)
            r.center = (x, y)
            self.zone(r, lambda g=g: self.shoot(g))
            if k == self.aim:
                a = 78 + 6 * math.sin(self.t * 7)
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        cx, cy = x + sx * a, y + sy * a
                        pygame.draw.lines(surf, EDGE, False, [(cx, cy - sy * 24), (cx, cy), (cx - sx * 24, cy)], 9)
                        pygame.draw.lines(surf, GOLD, False, [(cx, cy - sy * 24), (cx, cy), (cx - sx * 24, cy)], 5)

    # -- panels
    def draw_hud(self, surf):
        for side in (0, 1):
            y = 12
            for p in range(self.n[side]):
                m = self.mons.get((side, p))
                if not m or m.gone or m.slide <= 0 or (m.grow < 0.5 and not self.orb):
                    y += 78 if self.n[side] > 1 else 0
                    continue
                w = 440 if m.boss else 318 if self.n[side] == 1 else 292
                x = 12 if side == 0 else SCREEN_W - 12 - w
                off = int((1 - ease(m.slide)) * (w + 20))
                y += self.panel(surf, m, x - off if side == 0 else x + off, y, w) + 6
        self.draw_gauge(surf)
        # weather and ground in the middle
        x, y = SCREEN_W // 2, 12
        if self.weather.kind not in (None, "clear"):
            r = pygame.Rect(x - 25, y, 50, 40)
            ui.panel(surf, r, "glass", False)
            icons.draw(surf, self.weather.kind, (r.centerx - 16, r.y + 4), 32)

    def panel(self, surf, m, x, y, w):
        own = m.team.human
        two = self.n[m.at[0]] > 1 and not m.boss
        h = 74 if two else 90
        if not own and not m.boss:
            h -= 6
        r = pygame.Rect(x, y, w, h)
        ui.panel(surf, r, "glass", False)
        lx = x + 14
        name_w = w - 96
        text(surf, m.name, (lx, y + 5), "l", INK, shadow=EDGE, max_w=name_w)
        nx = lx + min(name_w, ui.width(m.name, "l")) + 6
        if m.c.rare:
            icons.draw(surf, "star", (nx, y + 8), 16)
            nx += 18
        if self.game.state and m.at[0] == 1 and m.team.wild and self.game.state.caught(m.c.species):
            icons.draw(surf, "check", (nx, y + 8), 16)
        text(surf, "Lv %d" % m.level, (x + w - 12, y + 9), "s", DIM, "right", shadow=EDGE)
        by = y + 33
        ui.hp_bar(surf, lx, by, w - 28, m.hp, m.top, 10 if not two else 8)
        if m.boss:
            ph = (self.b.boss or {}).get("phases", ())
            for q in ph:
                xx = lx + int((w - 28) * q["at"])
                surf.fill(EDGE, (xx - 1, by - 2, 3, 14))
        ty = by + (15 if not two else 12)
        tx = lx
        for t in m.types:
            icons.draw(surf, "type_" + t, (tx, ty), 20)
            tx += 23
            if not two and w > 300 and len(m.types) == 1:
                text(surf, TYPE_NAMES[t], (tx, ty + 1), "s", DIM)
                tx += ui.width(TYPE_NAMES[t], "s") + 6
        if m.status:
            tx = ui.badge(surf, STATUS_NAMES[m.status], tx + 2, ty, STATUS_COL[m.status]).right + 4
        if m.shield[1]:
            for q in range(m.shield[1]):
                icons.draw(surf, "shield", (tx + 4 + q * 20, ty), 20, grey=q >= m.shield[0])
            tx += m.shield[1] * 20 + 8
        if own or m.at[0] == 0:
            text(surf, "%d/%d" % (max(0, round(m.hp)), m.top), (x + w - 12, ty + 1), "s", INK, "right", shadow=EDGE)
        else:
            text(surf, "%d%%" % max(1 if m.hp > 0 else 0, round(100 * m.hp / m.top)), (x + w - 12, ty + 1), "s", DIM, "right", shadow=EDGE)
        # raised and lowered values
        sx = tx + 2
        for k, n in m.stages.items():
            if n and sx < x + w - 110:
                s = ("+" if n > 0 else "") + "%d" % n
                text(surf, STAT_LABEL[k] + s, (sx, ty + 1), "s", (150, 230, 150) if n > 0 else (250, 160, 150))
                sx += ui.width(STAT_LABEL[k] + s, "s") + 6
        if own:
            ui.bar(surf, (lx, y + h - 10, w - 28, 4), m.xp, (110, 190, 255))
        return h

    def draw_gauge(self, surf):
        n = self.gauge[0]
        full = n >= R.GAUGE
        y = 12 + (96 if self.n[0] == 1 else 2 * 80)
        r = pygame.Rect(12, y, 172, 34)
        ui.panel(surf, r, "gold" if full or self.cres else "glass", False)
        for k in range(R.GAUGE):
            on = k < n
            d = math.sin(self.t * 6 - k * 0.7) * 2 if full else (-4 * max(0, 1 - self.gauge_t * 3) if on and k == n - 1 else 0)
            icons.draw(surf, "note" if on else "note_off", (r.x + 12 + k * 30, int(r.y + 5 + d)), 24)
        if self.mode == "moves" and full and not any(p.get("cres") for p in self.plan.values()):
            q = pygame.Rect(r.right + 8, y, 0, 34)
            label = "Crescendo on" if self.cres else "Crescendo"
            q.w = ui.width(label, "s") + (54 if not settings.touch_mode else 24)
            ui.panel(surf, q, "button_on" if self.cres else "button", False)
            xx = q.x + 12
            if not settings.touch_mode:
                ui.keycap(surf, "r", xx - 2, y + 4)
            text(surf, label, (q.right - 12, y + 10), "s", INK, "right", shadow=EDGE)
            self.zone(r.union(q), self.toggle_cres)
        foe = self.b.gauge[1] if any(t.crescendo for t in self.b.teams[1]) else None
        if foe is not None:
            y2 = 12 + (90 if self.n[1] == 1 else 2 * 74)
            r = pygame.Rect(SCREEN_W - 12 - 142, y2, 142, 28)
            ui.panel(surf, r, "rose" if self.gauge[1] >= R.GAUGE else "glass", False)
            for k in range(R.GAUGE):
                icons.draw(surf, "note" if k < self.gauge[1] else "note_off", (r.x + 11 + k * 24, r.y + 4), 20)

    def draw_banner(self, surf):
        head, sub, col, t, c, side = self.banner[:6]
        col2 = self.banner[6] if len(self.banner) > 6 else col
        k = min(1, t * 6)
        h = int(92 * k)
        y = 236 - h // 2
        s = pygame.Rect(0, y, SCREEN_W, h)
        surf.fill([v * 6 // 10 for v in col], s)
        surf.fill([v * 6 // 10 for v in col2], (SCREEN_W // 2, y, SCREEN_W // 2, h))
        if h > 20:
            for i in range(14):
                x = int((i * 90 + t * 700) % (SCREEN_W + 180)) - 120
                pygame.draw.polygon(surf, [min(255, int(v * 0.8)) for v in (col if x < SCREEN_W // 2 else col2)], [(x + 30, y), (x + 62, y), (x + 32, y + h), (x, y + h)])
            surf.fill((250, 246, 236), (0, y, SCREEN_W, 3))
            surf.fill((250, 246, 236), (0, y + h - 3, SCREEN_W, 3))
            x = 480 + (1 - ease(t * 3)) * (300 if side else -300)
            text(surf, sub, (x, y + 12), "s", (255, 246, 220), "center", shadow=EDGE)
            text(surf, head, (x, y + 32), "h", (255, 255, 255), "center", shadow=EDGE)
            pic = creature_gfx.icon(c.species, 88, c.rare)
            surf.blit(pic if side else pygame.transform.flip(pic, True, False), (150 if side == 0 else SCREEN_W - 240, y + 2))

    # -- the box at the bottom
    def draw_box(self, surf):
        if self.mode in (None, "aim"):
            if self.lines or self.mode == "aim":
                ui.panel(surf, BOX, "window")
                if self.mode == "aim":
                    f = self.b.fighters(1)[self.aim]
                    text(surf, "Aim at %s" % f.name, (BOX.x + 28, BOX.y + 20), "h", INK, shadow=EDGE)
                    ui.hints(surf, self, [("left", "Change"), ("a", "This one"), ("b", "Back")], BOX.x + 28, BOX.bottom - 36)
                    if self.pending["do"] == "move":
                        self.draw_effect(surf, MOVES[self.b.at(self.who).c.moves[self.pending["i"]]["name"]], f, BOX.right - 30, BOX.y + 24)
                    elif f.team.wild:
                        self.draw_chance(surf, self.pending["item"], f, BOX.right - 30, BOX.y + 24)
                else:
                    ui.draw_lines(surf, self.lines, BOX.x + 28, BOX.y + 24, "l", chars=int(self.shown))
        elif self.mode == "cmd":
            self.draw_cmd(surf)
        elif self.mode == "moves":
            self.draw_moves(surf)

    def draw_cmd(self, surf):
        f = self.b.at(self.who)
        ui.panel(surf, BOX, "window")
        text(surf, "What should", (BOX.x + 24, BOX.y + 16), "s", DIM)
        text(surf, f.name, (BOX.x + 24, BOX.y + 34), "h", INK, shadow=EDGE, max_w=330)
        text(surf, "do?", (BOX.x + 24, BOX.y + 66), "s", DIM)
        tip = self.plan_line()
        if tip:
            text(surf, tip, (BOX.x + 24, BOX.bottom - 30), "s", GOLD, max_w=350)
        else:
            ui.hints(surf, self, [("l", "Look closer")] + ([("b", "Back")] if self.who[1] > 0 else []), BOX.x + 24, BOX.bottom - 34)
        c = self.commands()
        x0, w, gap = BOX.x + 384, BOX.w - 396, 8
        cols = 3 if len(c) > 4 else 2 if len(c) == 4 else len(c)
        rows = (len(c) + cols - 1) // cols
        if len(c) == 5:
            boxes = [pygame.Rect(x0, BOX.y + 10, 196, 102)] + [pygame.Rect(x0 + 204 + (k % 2) * ((w - 204) // 2 + 2), BOX.y + 10 + (k // 2) * 54, (w - 204) // 2 - 6, 48) for k in range(4)]
        else:
            cw, ch = (w - gap * (cols - 1)) // cols, (102 - gap * (rows - 1)) // rows
            boxes = [pygame.Rect(x0 + (k % cols) * (cw + gap), BOX.y + 10 + (k // cols) * (ch + gap), cw, ch) for k in range(len(c))]
        for k, (what, label, icon) in enumerate(c):
            r = boxes[k]
            on = k == self.sel
            ui.panel(surf, r, "button_on" if on else "button", False)
            tw = ui.width(label, "l") + 42
            x = r.centerx - tw // 2
            icons.draw(surf, icon, (x, r.centery - 16), 32)
            text(surf, label, (x + 40, r.centery - ui.height("l") // 2), "l", INK, shadow=EDGE)
            if what == "orb":
                n = self.game.state.count(icon) if self.game.state else 0
                text(surf, "x%d" % n, (r.right - 10, r.bottom - 20), "s", DIM, "right")
            self.zone(r, lambda w_=what: self.command(w_))

    def plan_line(self):
        """What the friend is about to do."""
        for at, a in self.plan.items():
            f = self.b.at(at)
            if f and not f.team.human and a["do"] == "move":
                return "%s will use %s." % (f.name, f.c.moves[a["i"]]["name"] if a["i"] < len(f.c.moves) else "something")
        return ""

    def combo_hint(self, f, name):
        """A duo combo this move may start or finish."""
        m = MOVES[name]
        if not m["power"]:
            return None
        got = self.b.combo(f, name)
        if got:
            return got
        for at, a in self.plan.items():
            g = self.b.at(at)
            if g and g is not f and a["do"] == "move" and a["i"] < len(g.c.moves):
                q = MOVES[g.c.moves[a["i"]]["name"]]
                if q["power"]:
                    c = R.combo_for(q["type"], m["type"])
                    if c:
                        return c
        return None

    def draw_effect(self, surf, m, g, x, y, small=False):
        """How well a move works on that foe."""
        if not m["power"] or not settings.opt["type_hints"]:
            return
        e = R.effect(m["type"], g.types)
        s, col = (("No effect", (150, 150, 170)) if e == 0 else ("Weak", (120, 134, 176)) if e < 0.9 else ("Normal", (92, 104, 150)) if e < 1.2 else ("Strong", (214, 130, 50)) if e < 2 else ("Very strong", (220, 80, 60)))
        ui.badge(surf, s, x - ui.width(s, "s") - 16, y, col)

    def draw_chance(self, surf, item, f, x, y):
        p = self.b.catch_chance(item, f)
        s, col = ("Surely", (70, 170, 90)) if p > 0.85 else ("Very likely", (96, 170, 80)) if p > 0.55 else ("Likely", (150, 160, 60)) if p > 0.3 else ("Perhaps", (206, 140, 50)) if p > 0.12 else ("Hardly", (200, 84, 70))
        ui.badge(surf, s, x - ui.width(s, "s") - 16, y, col)

    def draw_moves(self, surf):
        f = self.b.at(self.who)
        ui.panel(surf, BOX, "window")
        foes = self.b.fighters(1)
        for k, slot in enumerate(f.c.moves):
            m = MOVES[slot["name"]]
            r = pygame.Rect(BOX.x + 10 + (k % 2) * 306, BOX.y + 10 + (k // 2) * 53, 300, 48)
            on = k == self.sel
            ui.panel(surf, r, "pick" if on else "box", False)
            icons.draw(surf, "type_" + m["type"], (r.x + 8, r.y + 8), 32)
            out = slot["pp"] <= 0
            text(surf, slot["name"], (r.x + 48, r.y + 4), "l", OFF if out else INK, shadow=EDGE, max_w=170)
            top = m["pp"]
            text(surf, "%d/%d" % (slot["pp"], top), (r.right - 10, r.y + 7), "s", (250, 130, 120) if slot["pp"] * 4 <= top else DIM, "right")
            c = self.combo_hint(f, slot["name"])
            if c:
                icons.draw(surf, "combo", (r.x + 46, r.y + 25), 20)
                text(surf, c["name"], (r.x + 68, r.y + 27), "s", GOLD)
            elif not m["power"]:
                text(surf, CAT_NAMES[m["cat"]], (r.x + 48, r.y + 27), "s", DIM)
            if m["power"] and foes and settings.opt["type_hints"]:
                best = max(foes, key=lambda g: R.effect(m["type"], g.types))
                self.draw_effect(surf, m, best, r.right - 4, r.y + 23)
            self.zone(r, lambda k=k: self.choose_move(k))
        slot = f.c.moves[self.sel]
        m = MOVES[slot["name"]]
        x, y, w = BOX.x + 630, BOX.y + 10, BOX.w - 640
        q = ui.type_badge(surf, m["type"], x, y)
        ui.badge(surf, CAT_NAMES[m["cat"]], x + 82, y, (84, 96, 150))
        if m["power"]:
            text(surf, "Power %d" % m["power"], (x + w - 4, y + 2), "s", INK, "right")
        ui.paragraph(surf, m["desc"], (x, y + 26, w), "s", DIM, lead=17)
        ui.hints(surf, self, [("a", "Use"), ("b", "Back")], x, BOX.bottom - 32)

    def draw_levelbox(self, surf):
        from ..data.traits import STAT_NAMES, STATS
        c = self.levelbox
        r = pygame.Rect(SCREEN_W // 2 - 150, 120, 300, 206)
        ui.panel(surf, r, "window")
        surf.blit(creature_gfx.icon(c.species, 56, c.rare), (r.x + 14, r.y + 10))
        text(surf, c.name, (r.x + 80, r.y + 14), "l", INK, shadow=EDGE, max_w=200)
        text(surf, "Level %d" % c.level, (r.x + 80, r.y + 40), "l", GOLD, shadow=EDGE)
        for k, s in enumerate(STATS):
            x, y = r.x + 20 + (k % 2) * 138, r.y + 78 + (k // 2) * 38
            text(surf, STAT_NAMES[s], (x, y), "s", DIM)
            text(surf, str(c.stat(s)), (x + 118, y - 4), "l", INK, "right")

    def draw_look(self, surf):
        """Everything one can know about the field."""
        ui.dim(surf, 110)
        b = self.b
        r = pygame.Rect(90, 70, 780, 430)
        ui.panel(surf, r, "window")
        name, types = R.TERRAIN[b.terrain]
        text(surf, "A closer look", (r.x + 24, r.y + 14), "h", INK, shadow=EDGE)
        ui.paragraph(surf, "*%s* helps %s attacks." % (name, " and ".join(TYPE_NAMES[t] for t in types)), (r.x + 24, r.y + 52, 720), "s", DIM)
        y = r.y + 78
        fs = b.fighters()
        for k, f in enumerate(sorted(fs, key=lambda f: (-f.stat("spd")))):
            q = pygame.Rect(r.x + 20 + (k % 2) * 374, y + (k // 2) * 160, 366, 152)
            ui.panel(surf, q, "box", False)
            surf.blit(creature_gfx.icon(f.c.species, 56, f.c.rare), (q.x + 10, q.y + 8))
            text(surf, f.name, (q.x + 76, q.y + 8), "l", INK, max_w=200)
            text(surf, "%s in line" % ("1st", "2nd", "3rd", "4th")[min(3, k)], (q.right - 12, q.y + 12), "s", GOLD, "right")
            ui.types_row(surf, f.types, q.x + 76, q.y + 36)
            from ..data.traits import ABILITIES
            text(surf, f.c.ability, (q.x + 14, q.y + 70), "s", GOLD)
            ui.paragraph(surf, ABILITIES[f.c.ability]["desc"], (q.x + 14, q.y + 88, q.w - 28), "s", DIM, lead=16)
            st = "  ".join("%s %+d" % (STAT_LABEL[s], n) for s, n in f.stages.items() if n)
            text(surf, st or "No changes", (q.x + 14, q.bottom - 24), "s", INK if st else OFF)
        ui.hints(surf, self, [("b", "Close")], r.right - 100, r.bottom - 38)
        self.hot = []
        self.zone((0, 0, SCREEN_W, SCREEN_H), lambda: self.act("b"))
