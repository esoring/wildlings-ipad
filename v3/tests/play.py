"""Plays the game without a window: the whole story from the ferry to the end, then things that were broken once.

    python3 tests/play.py            about a minute; ends with "everything is fine" or with what is wrong
    python3 tests/play.py cab        the three stories in another order (abc, cab, bca, or mix: A1 B1 C1 A2 ...)

Battles of the story are decided by dice; tests/fuzz_battle.py plays battles for real.
"""
import os
import random
import re
import sys
import tempfile
import time
import traceback

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame

from wildlings import clock, cooking, encounters, game, places, settings, state, store
from wildlings.battle import rules
from wildlings.creature import Creature
from wildlings.data.folk import FOLK
from wildlings.data.items import sell_price
from wildlings.data.region import PLACES, ZONES
from wildlings.data.texts import FURNITURE
from wildlings.scenes import overworld, ow_act, shop
from wildlings.scenes.battle import BattleScene
from wildlings.state import State
from wildlings.story import QUESTS

store.FOLDER = tempfile.mkdtemp(prefix="wildlings_test_")          # never the player's own saved games
bad = []


def check(ok, *what):
    if not ok:
        bad.append(" ".join(str(w) for w in what))
        print("WRONG:", bad[-1], flush=True)


def trouble(self):
    check(False, "an error in the game:", traceback.format_exc(limit=-2))


game.Game.trouble = trouble


class Player:
    """Goes where the story wants to have it, talks, and presses A."""

    def __init__(self, st, new=False):
        self.g, self.st, self.rng = game.Game(headless=True), st, random.Random(1)
        overworld.start(self.g, st, new)
        self.ow = self.g.overworld
        self.used = 0

    def step(self, secs, key=None):
        def press(kind):
            return [pygame.event.Event(kind, key=settings.keys[key][0], unicode="", mod=0)] if key else ()
        self.g.step(1 / 20, press(pygame.KEYDOWN))
        self.g.step(1 / 20, press(pygame.KEYUP))
        for _ in range(int(secs * 20) - 2):
            self.g.step(1 / 20)

    def settle(self):
        """Until the player can walk again."""
        g, ow = self.g, self.ow
        for n in range(1500):
            t, kind = g.top, type(g.top).__name__
            if t is ow and not ow.script:
                return
            if kind == "Dialogue" and t.choices and t.i == len(t.pages) - 1:
                t.n = t.total
                t.close(0 if self.rng.random() < 0.6 else self.rng.randrange(len(t.choices)))
                self.step(0.1)
            elif kind == "BattleScene":
                self.step(0.3)
                g.stack[:] = [s for s in g.stack if s is not t and type(s).__name__ != "Fade"]
                rubato = any(team.name == "Rubato" for team in t.b.teams[1])
                t.done("caught" if t.b.kind == "wild" and t.b.boss else "lose" if rubato and self.rng.random() < 0.4 else "win")
            elif kind == "TextEntry":
                t.close(t.value or "Kit")
            elif kind in ("Echo", "Timing"):
                self.step(0.3)
                t.close(99)
            elif kind in ("Overworld", "Fade"):
                self.step(0.25)
            else:
                leave = kind in ("Shop", "Kitchen", "BoxScreen", "TeamScreen", "Bracket", "Sanctuary") or n % 60 == 59
                self.step(0.1 if kind == "Dialogue" else 0.4, "b" if leave else "a")
        raise RuntimeError("stuck in " + kind)

    def goto(self, area, x, y):
        """Beside a spot, looking at it."""
        ow = self.ow
        if ow.area.name != area:
            ow.load(area, x, y, "down")
        m, to = ow.area.map, (x, y, "down")
        for d, (dx, dy) in settings.DIRS.items():
            a, b = x - dx, y - dy
            if m.inside(a, b) and not m.is_solid(a, b) and not m.is_water(a, b) and not ow.blocked_by(a, b, ow.player):
                to = (a, b, d)
                break
        ow.player.put(*to)
        ow.quiet = True
        self.step(0.1)

    def talk(self, who, spot=None):
        """who may stand for several people: "sph" is any of sph#1, sph#2 ..."""
        ow = self.ow
        self.goto(*(ow.living.where(who) or spot))
        a = next(p for k, p in ow.people.items() if k == who or k.split("#")[0] == who)
        self.goto(ow.area.name, a.x, a.y)
        ow.meet(a)
        self.step(0.2)
        self.settle()

    def quest(self, q):
        """One quest, to its end."""
        for _ in range(99):
            self.settle()
            i = self.st.steps.get(q.id)
            if i == "done":
                return
            if i is None:
                raise RuntimeError("has not begun")
            self.do(q, q.steps[i])
            self.step(0.2)
        raise RuntimeError("stays at step %s: %s" % (i, q.steps[i].text))

    def do(self, q, s):
        st, ow = self.st, self.ow
        if s.night and st.phase not in ("night", "dusk"):
            st.clock = clock.next_time(st.clock, 22)
            ow.time_jump()
        kind, to = s.on[0], s.on[1] if len(s.on) > 1 else ""
        if kind == "talk":
            spots = [e for e in s.spots(st) if e[0].split("#")[0] == to]
            if to == "sph":                                    # three of them, to be greeted in a certain order
                to = ("sph#2", "sph#1", "sph#3")[st.counters.get("greet", 0)]
                spots = [e for e in spots if e[0] == to]
            self.talk(to, spots[0][1] if spots else None)
        elif kind == "enter" and to != ow.area.name and (to in PLACES or to in ZONES):
            self.goto("world", *(places.town_center(to) if to in PLACES else ow.teller.target(q, s)[1:]))
            ow.teller.on_step()
        elif kind == "enter":
            if to != ow.area.name:
                a = places.area(to)
                ow.load(to, *(a.map.head["exit"] if a.kind == "room" else next(iter(a.exits.values())))[:2], "up")
            ow.teller.on_step()
        elif kind in ("step", "still"):
            area, x, y = places.spot("%s:%s" % (s.base, ",".join(to.split(",")[:2])))
            if ow.area.name != area:
                ow.load(area, x, y, "down")
            if kind == "still":                                 # near it, on firm ground, without moving
                m = ow.area.map
                x, y = min(((a, b) for a in range(x - 12, x + 13) for b in range(y - 12, y + 13) if m.inside(a, b) and not m.is_solid(a, b) and not m.is_water(a, b)),
                           key=lambda t: abs(t[0] - x) + abs(t[1] - y))
            ow.player.put(x, y, "down")
            ow.quiet = True
            self.step(6 if kind == "still" else 0.1)
            if kind == "step":
                ow.teller.on_step()
        elif kind == "use":
            spots = ow.teller._spots(s)
            self.used += 1
            self.goto(*spots[self.used % len(spots)])
            if not ow.script:
                ow.interact()
        elif kind == "until" and not s.until(st):               # time has to pass
            st.clock += 60
            ow.time_jump()
        else:
            ow.teller.on_step()


def adventure(team=(("Emberkit", 20), ("Trillet", 20), ("Fluffin", 20)), area="ariamere"):
    """A player in the middle of things."""
    st = State("Kit")
    st.party = [Creature(name, level, rare=False) for name, level in team]
    st.steps["P"], st.starter, st.clock = "done", "Emberkit", 9.0 * 60
    for f in ("prologue_done", "P_done", "map", "friend_pip", "met_rubato", "alda_chime"):
        st.set(f)
    st.add_item("Bond Orb", 10)
    st.map, st.x, st.y = "world", *places.town_center(area)
    p = Player(st)
    p.ow.quiet_t = 1e9                                          # no wild ones unasked
    return p


def wild_battle(p, *foes, size):
    """Starts a battle and waits for the first question."""
    p.ow.fight([encounters.Team("", list(foes), wild=True)], (), lambda r: p.ow.after_wild(r, None, list(foes)), size=(size, len(foes)), kind="wild", wild=True)
    while not scene(p):
        p.step(0.1)
    return asked(p)


def scene(p):
    return next((s for s in p.g.stack if isinstance(s, BattleScene)), None)


def asked(p, order=None):
    """Gives an order, then waits until the battle asks again; None when it is over."""
    if order:
        scene(p).answer = order
        p.step(0.2)
    for _ in range(900):
        s = scene(p)
        if s is None:
            return None
        if s.mode == "cmd" and p.g.top is s:
            return s
        s.skip = True
        p.step(0.1, None if p.g.top is s else "a")
    raise RuntimeError("the battle hangs")


def whole_story(order):
    """From the ferry to the end; after every chapter the adventure is saved and loaded."""
    chapters = [a + str(i) for i in range(1, 9) for a in "ABC"] if order == "mix" else [a + str(i) for a in order.upper() for i in range(1, 9)]
    st = State("Kit")
    st.map, st.x, st.y, st.dir, st.clock = "ferry", 12, 14, "up", 21 * 60.0 + 20
    p = Player(st, True)
    for id_ in ["P"] + chapters + ["F"]:
        try:
            p.quest(QUESTS[id_])
        except Exception as e:
            check(False, "chapter", id_, "cannot be finished:", repr(e))
            return p
        st, a = p.st, p.ow
        st.map, st.x, st.y, st.dir = a.area.name, a.player.x, a.player.y, "down"
        st.save()
        new = State.load(1)
        check(new.to_dict() == st.to_dict(), "loading after", id_, "changes", [k for k, v in st.to_dict().items() if new.to_dict().get(k) != v])
        p = Player(new)
    check(len(p.st.chimes) == 7, len(p.st.chimes), "chimes at the end")
    check(not any(re.match("Dear ", text) or re.search(r" - [A-Z][\w. ]*$", text) for _, _, text, _, _ in p.st.letters), "a letter greets twice")
    return p


def lesson(p):
    """Uncle Basil teaches how to cook."""
    for _ in range(12):
        if not p.st.has("cooking"):
            p.talk("basil")
    check(p.st.has("cooking") and p.st.recipes, "Basil does not teach cooking")


def friends():
    """Two orbs hold in one battle; and one holds, but then the battle is lost."""
    for lost in (False, True):
        p, new = adventure(), [Creature("Nibbit", 5, rare=True), Creature("Fennik", 5, rare=False)]
        s = wild_battle(p, *new, size=1)
        s.b.catch_chance = lambda *a: 1.0
        s = asked(p, {"do": "orb", "item": "Bond Orb", "t": (1, 0)})
        if lost:
            for c in p.st.party:
                c.hp = 0
            s.b.result = "lose"
        asked(p, {"do": "orb", "item": "Bond Orb", "t": (1, 1)})
        p.settle()
        have = p.st.party + p.st.box
        check(new[0] in have and (lost or new[1] in have), "a befriended Wildling is gone", "after a lost battle" if lost else "when two were befriended")


def bag():
    """What is chosen in battle but not used goes back into the bag."""
    p = adventure()
    n = p.st.count("Bond Orb")
    s = wild_battle(p, Creature("Nibbit", 5), size=2)
    s.sel = [c[0] for c in s.commands()].index("orb")
    p.step(0.2, "a")
    p.step(0.2, "a")
    s = asked(p)
    check(s.who == (0, 1) and p.st.count("Bond Orb") == n - 1, "no orb was chosen")
    p.step(0.2, "b")
    s = asked(p)
    check(s.who == (0, 0) and p.st.count("Bond Orb") == n, "Back does not return the orb")
    s.b.catch_chance = lambda *a: 1.0
    for _ in range(2):                                          # both throw, the first one holds
        s.sel = [c[0] for c in s.commands()].index("orb")
        p.step(0.2, "a")
        p.step(0.2, "a")
        s = asked(p)
    p.settle()
    check(p.st.count("Bond Orb") == n - 1, "one orb was thrown, but", n - p.st.count("Bond Orb"), "are gone")


def battles():
    """Orbs that depend on the time, waking somebody up, and the ground."""
    p = adventure()
    s, chance = wild_battle(p, Creature("Nibbit", 5), size=1), []
    real = s.b.catch_chance
    s.b.catch_chance = lambda *a: chance.append(real(*a)) or 0.0
    for orb in ("Swift Orb", "Bond Orb"):                       # the Swift Orb is for the first round
        s.b.round = 0
        s.b.turn({(0, 0): {"do": "orb", "item": orb, "t": (1, 0)}})
    check(chance[0] > chance[1] * 1.5, "the Swift Orb is no better than others in the first round:", chance)
    m = s.mons[(0, 0)]
    m.gone = True
    for _ in s.ev_heal({"e": "heal", "at": (0, 0), "hp": 5}):
        pass
    check(not m.gone, "somebody woken up in battle stays invisible")
    p, a, zones = adventure(), places.area("world"), {}
    for x in range(4, a.map.w, 4):
        for y in range(4, a.map.h, 4):
            if not a.map.is_solid(x, y):
                zones.setdefault(a.zone(x, y), (x, y, "down"))
    grounds = set()
    for at in zones.values():
        p.ow.player.put(*at)
        p.ow.fight([encounters.Team("", [Creature("Nibbit", 5)], wild=True)], size=1, kind="wild", wild=True)
        grounds.add(p.ow.battle.terrain)
        p.g.stack[:] = [p.ow]
    check(len(grounds) > 6 and grounds <= set(rules.TERRAIN), "battles know only these grounds:", grounds)


def saving():
    """Never over a newer adventure, and never "Saved" when it was not."""
    state.erase(1)
    old = State("Kit")
    old.party = [Creature("Emberkit", 9)]
    check(not old.save(), "cannot save")
    new = State.load(1)
    new.coins = 5000
    later, clock_ = time.time() + 60, time.time
    time.time = lambda: later
    try:
        check(not new.save(), "the newer window cannot save")
    finally:
        time.time = clock_
    check(old.save() and State.load(1).coins == 5000, "a forgotten window overwrites the newer adventure")
    real, store.save = store.save, lambda key, text: False
    try:
        check(State.load(1).save(), "a failed save looks like a good one")
    finally:
        store.save = real


def rain():
    """Everybody is where they are said to be, wherever the player asks from."""
    p = adventure()
    p.st.forced_weather, p.st.clock = "rain", 12.0 * 60
    p.step(2)
    outside = {k: p.ow.living.where(k) for k in FOLK}
    p.ow.load("ariamere/haven", 5, 5, "up")
    p.step(2)
    inside = {k: p.ow.living.where(k) for k in FOLK}
    check(outside == inside, "in the rain these are looked for in the wrong place:", [k for k in FOLK if outside[k] != inside[k]])


def money():
    """Nothing from the shops sells for more than it cost, neither as it is nor cooked or built."""
    p, price, real = adventure(), {}, shop.Shop.__init__
    p.st.chimes, p.st.rep["wardens"] = list(PLACES), 999         # everything is on the shelves, and cheaper for a friend
    p.st.steps = dict.fromkeys(QUESTS, "done")                  # nobody asks for help instead

    def visit(self, *a):
        real(self, *a)
        price.update((n, min(c, price.get(n, c))) for n, c in self.goods)
    shop.Shop.__init__ = visit
    try:
        for who in [k for k, f in FOLK.items() if f.get("role") in ("clerk", "honey")]:
            p.talk(who)
    finally:
        shop.Shop.__init__ = real
    check(len(price) > 60, "only", len(price), "things for sale")
    made = [(n, {n: 1}, 1) for n in price] + [(n, need, 3) for n, need in cooking.RECIPES.items()] + [(n, need, k) for n, (need, k, _) in cooking.PLANS.items()]
    for n, need, k in made:
        if all(i in price for i in need):
            cost = sum(price[i] * c for i, c in need.items())
            check(cost >= k * sell_price(n), "endless money:", n, "costs", cost, "and sells for", k * sell_price(n))


def signs():
    """Whatever shows a sign ("Look", "Read") has something to say or to do."""
    p, own_text = adventure(), ("sign", "mailbox", "note")
    mute = [k for k in ow_act.LABEL if k not in FURNITURE and not hasattr(p.ow, "use_" + k) and k != "chest" and k not in own_text]
    p.goto("vault", 19, 26)
    p.ow.interact()
    check(not mute and p.g.top is not p.ow, "nothing happens at:", mute or "a statue")


if __name__ == "__main__":
    t = time.time()
    p = whole_story(sys.argv[1] if len(sys.argv) > 1 else "abc")
    for test in (lambda: lesson(p), friends, bag, battles, saving, rain, money, signs):
        try:
            test()
        except Exception:
            check(False, traceback.format_exc(limit=-3))
    print("%d things are wrong" % len(bad) if bad else "everything is fine", "(%.0f s)" % (time.time() - t))
    sys.exit(bool(bad))
