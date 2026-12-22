"""The Sanctuary of Meadowsong: Wildlings from the nestbox live here as they like. Happy ones find things, and two who get on well lay an egg."""
import math
import random

import pygame

from .. import audio, clock, creature_gfx, fx, icons, land, ui
from ..actors import Critter
from ..creature import can_pair, make_egg
from ..ui import DIM, EDGE, GOLD, INK, LEAF, ROSE, SCREEN_W, Scene, text

# name, backdrop, icon, whoever feels at home there
HABITATS = [
    ("Meadow", "meadow%d", "sunny", ("NORMAL", "GRASS", "GALE", "BRAWL", "MYSTIC")),
    ("Pond", "marsh", "type_WATER", ("WATER", "TOXIC", "DRAKE")),
    ("Rocks", "desert", "type_STONE", ("STONE", "EARTH", "METAL", "FIRE", "BRAWL")),
    ("Old Wood", "forest%d", "leaf", ("BUG", "SHADE", "SPIRIT", "GRASS", "TOXIC")),
    ("Ice Cellar", "ice", "snow", ("FROST", "VOLT", "GALE", "MYSTIC")),
]
ROOM = 6                    # places in every habitat
CLOSE = 60                  # so happy they must be for the nest
EGGS = 6                    # more eggs than this nobody can carry
PADDOCK = pygame.Rect(48, 129, 17, 5)          # the fenced meadow in the open world


# ---------------------------------------------------------------- rules (state: [uid, habitat, happiness 0-100, day of the last game])
def residents(st):
    """[(entry, Wildling)]. Whoever has left the nestbox has moved out here as well."""
    by = {c.uid: c for c in st.box}
    st.sanctuary = [e for e in st.sanctuary if e[0] in by]
    if st.nest and not (st.nest[0] in by and st.nest[1] in by):
        st.nest = []
    return [(e, by[e[0]]) for e in st.sanctuary]


def at_home(c, h):
    return any(t in HABITATS[h][3] for t in c.types)


def feels(all_, e, c):
    """(happiness it tends towards, whom it gets on with)."""
    pals = [o for f, o in all_ if f[1] == e[1] and o is not c and can_pair(c, o)[0]]
    return 45 + 35 * at_home(c, e[1]) + 20 * bool(pals), pals


def days_pass(st, rng=random):
    """What has happened since the last visit -> {thing found: number}."""
    from ..living import LOOT
    today = clock.day_number(st.clock)
    n = min(7, today - st.memory.get("sanct_day", today))        # after a week the basket at the gate is full
    st.memory["sanct_day"] = today
    found = {}
    all_ = residents(st)
    for _ in range(max(0, n)):
        for e, c in all_:
            goal = feels(all_, e, c)[0]
            e[2] += max(-12, min(12, goal - e[2]))
            if rng.random() < e[2] / 115:
                k = LOOT[rng.choice(c.types)]
                found[k] = found.get(k, 0) + 1
    for k, v in found.items():
        st.add_item(k, v)
    return found


def play_with(st, e, c):
    """Once a day. False: it has had enough for today."""
    today = clock.day_number(st.clock)
    if e[3] == today:
        return False
    e[2], e[3] = min(100, e[2] + 15), today
    c.add_bond(4)
    return True


def lay(st, rng=random):
    """The egg of the two in the nest, if it is time -> the young one or None."""
    all_ = {e[0]: c for e, c in residents(st)}
    if not st.nest or clock.day_number(st.clock) <= st.nest[2] or len(st.eggs) >= EGGS:
        return None
    a, b = all_[st.nest[0]], all_[st.nest[1]]
    st.nest = []
    young = make_egg(a, b, rng)
    st.eggs.append([young, 900 if young.rare else 500])
    return young


def dress(ow):
    """Some of the residents stroll about on the paddock next to Willa."""
    for k in [k for k in ow.extras if k.startswith("res:")]:
        del ow.extras[k]
    if ow.area.kind != "world" or not ow.state.has("sanctuary"):
        return
    for e, c in residents(ow.state)[:8]:
        x, y = random.randrange(PADDOCK.left, PADDOCK.right), random.randrange(PADDOCK.top, PADDOCK.bottom)
        if not ow.area.map.is_solid(x, y) and not ow.blocked_by(x, y, None):
            ow.extras["res:%s" % e[0]] = Critter(x, y, c.species, c.rare, 4, "res:%s" % e[0], c.name)
    ow.occupied()


def petted(st, id_):
    for e, c in residents(st):
        if id_ == "res:%s" % e[0]:
            play_with(st, e, c)


# ---------------------------------------------------------------- the picture
class Mover:
    """A resident in the picture: strolls, stops, sleeps at night."""

    def __init__(self, e, c, i, night, x):
        self.e, self.c = e, c
        self.home = self.x = x              # everyone keeps to a stretch of their own, so that they do not pile up
        self.y = random.uniform(330, 452)
        self.goal = None
        self.wait = random.uniform(0, 3)
        self.flip = random.random() < 0.5
        self.anim = creature_gfx.Anim(c.species, c.rare, i)
        self.asleep = night and c.types[0] not in ("SHADE", "SPIRIT")
        if self.asleep:
            self.anim.rest("sleep")

    def update(self, dt):
        self.anim.update(dt)
        if self.asleep or not self.anim.loop:
            return
        if self.goal is None:
            self.wait -= dt
            if self.wait <= 0:
                self.goal = (max(180, min(800, self.home + random.uniform(-70, 70))), random.uniform(330, 452))
            return
        dx, dy = self.goal[0] - self.x, self.goal[1] - self.y
        d = math.hypot(dx, dy)
        if d < 4:
            self.goal, self.wait = None, random.uniform(1.5, 6)
            return
        self.flip = dx > 0
        self.x += dx / d * 52 * dt
        self.y += dy / d * 52 * dt

    def draw(self, surf, t):
        k = (0.56 + (self.y - 330) / 122 * 0.12) * self.c.size
        hop = abs(math.sin(t * 7 + self.x * 0.02)) * 7 if self.goal and not self.asleep else 0
        fx.shadow(surf, int(self.x), int(self.y), int(52 * k), int(15 * k), 80)
        self.box = self.anim.draw(surf, self.x, self.y - hop, self.flip, None, round(k * 20) / 20)


SIGN, NEST = "sign", "nest"


class Sanctuary(Scene):
    always_update = True

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.h = 0
        self.night = self.st.phase == "night"
        self.found = days_pass(self.st)
        self.parts = fx.Particles()
        self.sel = SIGN
        young = lay(self.st)
        self.enter(0)
        if young:
            self.sfx("rare" if young.rare else "item_big")
            game.push(ui.Dialogue(game, "In the nest lies an *egg*, still warm! Willa puts it carefully into your bag. It hatches while you walk."))

    def enter(self, h):
        self.h = h % len(HABITATS)
        season = game_season(self.game)
        name = HABITATS[self.h][1]
        self.back = fx.backdrop(name % season if "%" in name else name)
        self.all = residents(self.st)
        mine = [(i, e, c) for i, (e, c) in enumerate(self.all) if e[1] == self.h and e[0] not in self.st.nest]
        self.movers = [Mover(e, c, i, self.night, 190 + (k + random.uniform(0.2, 0.8)) * 590 / len(mine)) for k, (i, e, c) in enumerate(mine)]
        self.sel = min(self.movers, key=lambda m: m.x) if self.movers else SIGN

    def living(self, h):
        return sum(e[1] == h for e, _ in self.all)

    # ------------------------------------------------------------ choosing
    def row(self):
        return [SIGN] + sorted(self.movers, key=lambda m: m.x) + [NEST]

    def act(self, a):
        if a in ("left", "right"):
            r = self.row()
            self.sel = r[(r.index(self.sel) + (1 if a == "right" else -1)) % len(r)]
            self.sfx("move")
        elif a in ("l", "r", "up", "down"):
            self.sfx("move")
            self.enter(self.h + (1 if a in ("r", "down") else -1))
        elif a == "a":
            self.found = {}
            if self.sel == SIGN:
                self.move_in()
            elif self.sel == NEST:
                self.nest()
            else:
                self.ask(self.sel)
        elif a in ("b", "menu"):
            self.sfx("back")
            self.close()

    def say(self, t, choices=(), cancel=0, then=None):
        self.game.push(ui.Dialogue(self.game, t, choices=list(choices), cancel=cancel), then)

    def pick(self, title, ok, then):
        from .box import BoxScreen
        self.game.push(BoxScreen(self.game, ok, title), lambda c: c and then(c))

    def move_in(self):
        here = {e[0] for e, _ in self.all}
        if self.living(self.h) >= ROOM:
            self.say("There is no more room here. Six is a good number, says Willa. With seven they begin to vote.")
        elif not any(c.uid not in here for c in self.st.box):
            self.say("Nobody is waiting in your nestbox. Put a Wildling in there first, then it can move in here.")
        else:
            def done(c):
                self.st.sanctuary.append([c.uid, self.h, 50, 0])
                audio.cry(c.species)
                self.enter(self.h)
                self.sel = next(m for m in self.movers if m.c is c)
                self.love(self.sel, 3)
            self.pick("Who would like to move in?", lambda c: c.uid not in here, done)

    def ask(self, m):
        self.sfx("ok")
        items = [("Play", "heart", m.e[3] != clock.day_number(self.st.clock)), ("Give it a berry", "Blushberry", True), ("Another habitat", "leaf", True), ("Back to the nestbox", "box", True)]

        def done(i):
            if i == 0:
                play_with(self.st, m.e, m.c)
                self.st.bump("pets")
                self.love(m, 5)
            elif i == 1:
                self.feed(m)
            elif i == 2:
                self.move(m)
            elif i == 3:
                self.st.sanctuary.remove(m.e)
                self.sfx("poof")
                self.enter(self.h)
        self.game.push(ui.Menu(self.game, items, (min(660, int(m.x) + 40), 230), m.c.name), done)

    def feed(self, m):
        from ..living import BERRIES
        have = [b for b in BERRIES if self.st.count(b)]
        if not have:
            self.say("There are no berries in your bag. They grow on bushes everywhere in Lirien.")
            return

        def done(i):
            if i is not None:
                self.st.use_item(have[i])
                m.e[2] = min(100, m.e[2] + 8)
                m.c.add_bond(2)
                self.sfx("eat")
                self.love(m, 3)
        self.game.push(ui.Menu(self.game, [("%s x%d" % (b, self.st.count(b)), b, True) for b in have], (min(660, int(m.x) + 40), 230), "Which one?"), done)

    def move(self, m):
        def done(i):
            if i is not None and i != self.h:
                m.e[1] = i
                self.enter(i)
                self.sel = next(o for o in self.movers if o.c is m.c)
                self.sfx("swap")
        self.game.push(ui.Menu(self.game, [(h[0] + ("  (at home)" if at_home(m.c, i) else ""), h[2], self.living(i) < ROOM and i != self.h) for i, h in enumerate(HABITATS)], None, "Where would %s like to go?" % m.c.name), done)

    def love(self, m, n):
        """Hearts and a jump."""
        m.asleep = False
        m.anim.base = "idle"
        m.anim.play("happy")
        m.goal = None
        audio.cry(m.c.species)
        for i in range(n):
            self.parts.add("p_heart", m.x + random.uniform(-34, 34), m.y - 90 - random.uniform(0, 30), random.uniform(-10, 10), -36, 1.2, 22, fade=True)

    def nest(self):
        """Two who get on very well with each other."""
        st = self.st
        happy = {e[0] for e, _ in self.all if e[2] >= CLOSE}
        by = {e[0]: c for e, c in self.all}
        if st.nest:
            a, b = by[st.nest[0]].name, by[st.nest[1]].name

            def out(i):
                if i == 1:
                    st.nest = []
                    self.enter(self.h)
            late = len(st.eggs) >= EGGS
            self.say("*%s* and *%s* are sitting in the nest and humming. %s" % (a, b, "You are carrying six eggs already. Let one hatch first!" if late else "Come back tomorrow."), ["Leave them in peace", "Call them out"], 0, out)
            return
        firsts = {u for u in happy if any(v != u and v in happy and can_pair(by[u], by[v])[0] for v in happy)}
        if not firsts:
            self.say("The nest is empty. When two of them are *very happy* here and their songs match, they may sit in it. The next day there will be an egg. (At the moment %d of %d are happy enough.)" % (len(happy), len(by)))
            return

        def second(a, b):
            st.nest = [a.uid, b.uid, clock.day_number(st.clock)]
            self.enter(self.h)
            self.sel = NEST
            self.sfx("harp")
            self.say("*%s* and *%s* sit down in the nest and begin to hum, in two voices. Tomorrow you should have a look." % (a.name, b.name))

        def first(a):
            self.pick("And with whom?", lambda c: c is not a and c.uid in happy and can_pair(a, c)[0], lambda b: second(a, b))
        self.say("Two happy ones may sit in the nest. The young one takes after the *first* and learns something from *both*.", then=lambda i: self.pick("Who sits down in the nest first?", lambda c: c.uid in firsts, first))

    # ------------------------------------------------------------ drawing
    def update(self, dt):
        super().update(dt)
        self.parts.update(dt)
        for m in self.movers:
            m.update(dt)

    def draw(self, surf):
        self.hot = []
        surf.blit(self.back, (-20, 0))
        if self.night:
            fx.tint(surf, (104, 112, 170))
        s = land.things.get("sign:0", 0, False, 0)[0]
        surf.blit(s, (70 - s.get_width() // 2, 440 - s.get_height()))
        self.label(surf, "Move in", 70)
        self.zone((20, 370, 100, 96), lambda: self.tapped(SIGN))
        s = land.things.get("nest:0", 0, False, 0)[0]
        surf.blit(s, (884 - s.get_width() // 2, 440 - s.get_height()))
        if self.st.nest:
            for i, u in enumerate(self.st.nest[:2]):
                c = next(c for e, c in self.all if e[0] == u)
                f, dx, dy = creature_gfx.mini(c.species, "idle", self.t + i, c.rare, i == 0)
                surf.blit(f, (868 + i * 32 + dx, 432 + dy))
        self.label(surf, "Nest", 884)
        self.zone((830, 370, 110, 96), lambda: self.tapped(NEST))
        for m in sorted(self.movers, key=lambda m: m.y):
            m.draw(surf, self.t)
            self.zone(m.box, lambda m=m: self.tapped(m))
        self.parts.draw(surf, 0, 0)
        x, y = (70, 374) if self.sel == SIGN else (884, 372) if self.sel == NEST else (int(self.sel.x), self.sel.box.y - 8)
        d = int(abs((self.t * 2) % 2 - 1) * 5)
        pygame.draw.polygon(surf, EDGE, [(x - 12, y - 20 - d), (x + 12, y - 20 - d), (x, y - 2 - d)])
        pygame.draw.polygon(surf, GOLD, [(x - 8, y - 17 - d), (x + 8, y - 17 - d), (x, y - 6 - d)])
        ui.panel(surf, (12, 10, 936, 50), "window")
        ui.tabs(surf, self, ["%s %d/%d" % (h[0], self.living(i), ROOM) for i, h in enumerate(HABITATS)], self.h, 24, 19, self.enter, icons_=[h[2] for h in HABITATS])
        self.card(surf)
        if self.found:
            r = pygame.Rect(SCREEN_W // 2 - 210, 74, 420, 92)
            ui.panel(surf, r, "gold")
            text(surf, "In the basket at the gate:", (r.x + 16, r.y + 8), "s", INK, shadow=EDGE)
            for i, (k, v) in enumerate(list(self.found.items())[:7]):
                icons.draw(surf, k, (r.x + 16 + i * 56, r.y + 32), 32)
                text(surf, "x%d" % v, (r.x + 42 + i * 56, r.y + 60), "s", INK, shadow=EDGE)

    @staticmethod
    def label(surf, t, x):
        r = pygame.Rect(0, 0, ui.width(t) + 16, 24)
        r.midtop = (x, 444)
        ui.panel(surf, r, "tag", False)
        text(surf, t, (x, r.y + 2), "s", INK, "center")

    def tapped(self, what):
        if self.sel is what:
            self.act("a")
        else:
            self.sel = what
            self.sfx("move")

    def card(self, surf):
        r = pygame.Rect(12, 482, 936, 146)
        ui.panel(surf, r, "window")
        if self.sel in (SIGN, NEST):
            t = ("Let a Wildling from your nestbox move in here. In the *%s* these feel at home:" % HABITATS[self.h][0]) if self.sel == SIGN else \
                "Two who are *very happy* here and whose songs match may sit in the nest. The next day there is an egg in it."
            y = ui.paragraph(surf, t, (r.x + 20, r.y + 14, r.w - 40), "l")
            if self.sel == SIGN:
                ui.types_row(surf, HABITATS[self.h][3], r.x + 20, y + 6)
        else:
            e, c = self.sel.e, self.sel.c
            text(surf, c.name, (r.x + 20, r.y + 10), "h", GOLD, shadow=EDGE)
            text(surf, "Lv. %d" % c.level, (r.x + 34 + ui.width(c.name, "h"), r.y + 18), "s", DIM)
            icons.draw(surf, "heart", (r.right - 262, r.y + 14), 24)
            ui.bar(surf, (r.right - 230, r.y + 20, 206, 12), e[2] / 100, LEAF if e[2] >= CLOSE else GOLD if e[2] >= 35 else ROSE)
            pals = feels(self.all, e, c)[1]
            better = [h[0] for i, h in enumerate(HABITATS) if at_home(c, i)]
            t = "The *%s* is just right for it. " % HABITATS[self.h][0] if at_home(c, self.h) else "It would feel more at home here: *%s*. " % ", ".join(better)
            t += "It gets on well with *%s*." % " and ".join(p.name for p in pals[:2]) if pals else "It is still looking for somebody who sings like it does."
            ui.paragraph(surf, t, (r.x + 20, r.y + 48, r.w - 40), "s")
        ui.hints(surf, self, [("left", "Choose"), ("a", {SIGN: "Move in", NEST: "Look"}.get(self.sel, "Play and more") if isinstance(self.sel, str) else "Play and more"), ("r", "Next habitat"), ("b", "Back")], r.right - 20, r.bottom - 32, "right")


def game_season(game):
    ow = game.overworld
    return ow.season_here() if ow else 0
