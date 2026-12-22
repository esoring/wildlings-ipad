"""The bag: categories, search, favourites, sorting; and what happens when something is used."""
import pygame

from .. import encounters, icons, ui
from ..creature import apply_item, can_use
from ..data.items import CATS, ITEMS, ORDER, sell_price
from ..data.moves import MOVES
from ..data.species import evo_by_item
from ..data.types import TYPE_NAMES
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text

SORTS = ("Order", "Name", "Amount", "Value", "Newest")
BATTLE = ("heal", "cure", "revive", "pp", "boost", "harmony")
CAT_ICON = {"All": "bag", "Orbs": "Bond Orb", "Care": "Honey Drop", "Held": "Tide Charm", "Growth": "Star Syrup", "Food": "Sunmelon", "Materials": "Iron Scrap", "Sheets": "Blank Score",
            "Treasure": "Pearl", "Key": "Quiet House Key"}


class BagScreen(Scene):
    """mode: all, battle, orbs, held, pick. on_close: None or {"item": name, "on": index} in a battle, a name for held and pick."""
    last = {}

    def __init__(self, game, mode="all", battle=None, want=None, title="Bag"):
        super().__init__(game)
        self.mode, self.battle, self.want, self.title = mode, battle, want, title
        self.st = game.state
        self.query = ""
        self.sort = self.st.counters.get("bag_sort", 0) if self.st else 0
        self.r = pygame.Rect(16, 14, 928, 612)
        self.cats = ["All"] + list(CATS) if mode == "all" else ["All"]
        self.cat = self.last.get(mode, 0) if mode == "all" else 0
        self.list = ui.List([], (self.r.x + 22, self.r.y + 104, 500, 440), 44, self.row, self.choose, gap=5, moved=self.moved)
        self.refresh()

    def allowed(self, n):
        k = ITEMS[n]["kind"]
        if self.mode == "battle":
            return k in BATTLE
        if self.mode == "orbs":
            return k == "orb"
        if self.mode == "held":
            return k == "held"
        if self.mode == "pick":
            return self.want(n)
        return True

    def refresh(self):
        cat = self.cats[self.cat]
        q = self.query.lower()
        out = [n for n in self.st.bag if self.allowed(n) and (cat == "All" or ITEMS[n]["cat"] == cat) and (not q or q in n.lower() or q in ITEMS[n]["desc"].lower())]
        s = SORTS[self.sort]
        key = {"Order": lambda n: ORDER[n], "Name": lambda n: n, "Amount": lambda n: -self.st.count(n), "Value": lambda n: -(ITEMS[n].get("price") or 0),
               "Newest": lambda n: -(self.st.bag_new.index(n) if n in self.st.bag_new else -1)}[s]
        out.sort(key=lambda n: (n not in self.st.bag_fav, key(n)))
        self.list.set(out)
        if self.mode == "all":
            BagScreen.last["all"] = self.cat

    def moved(self, n):
        pass

    def set_cat(self, i):
        self.cat = i % len(self.cats)
        self.list.i = self.list.top = 0
        self.sfx("move")
        self.refresh()

    # ---------------------------------------------------------------- input
    def act(self, a):
        if a in ("l", "left") and len(self.cats) > 1:
            self.set_cat(self.cat - 1)
        elif a in ("r", "right") and len(self.cats) > 1:
            self.set_cat(self.cat + 1)
        elif a in ("up", "down"):
            self.list.move(a)
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        elif a == "map":
            self.next_sort()
        elif a == "team":
            self.favourite()
        elif a == "journal":
            self.search()
        elif a in ("b", "bag"):
            if self.query:
                self.query = ""
                self.refresh()
            else:
                self.sfx("back")
                self.close(None)

    def next_sort(self):
        self.sort = (self.sort + 1) % len(SORTS)
        self.st.counters["bag_sort"] = self.sort
        self.sfx("move")
        self.refresh()

    def favourite(self):
        n = self.list.item
        if n:
            (self.st.bag_fav.remove if n in self.st.bag_fav else self.st.bag_fav.append)(n)
            self.sfx("ok")
            self.refresh()

    def search(self):
        from .entry import TextEntry

        def done(s):
            if s is not None:
                self.query = s
                self.refresh()
        self.game.push(TextEntry(self.game, "Search the bag", self.query, 14, True), done)

    def choose(self, n):
        self.sfx("ok")
        d = ITEMS[n]
        if self.mode in ("held", "pick"):
            self.close(n)
        elif self.mode == "orbs":
            self.close({"item": n})
        elif self.mode == "battle":
            if d["kind"] == "harmony":
                self.close({"item": n, "on": self.battle.b.teams[0][0].members.index(self.battle.b.at(self.battle.who).c)})
                return
            from .party import PartyPicker
            team = self.battle.b.at(self.battle.who).team.members
            field = [f.c for f in self.battle.b.place[0] if f]

            def ok(c):
                if d["kind"] == "boost" and c not in field:
                    return False, "%s is not fighting right now." % c.name
                return can_use(n, c, True)
            self.game.push(PartyPicker(self.game, team, "%s: for whom?" % n, ok), lambda c: c and self.close({"item": n, "on": team.index(c)}))
        else:
            self.menu(n)

    def menu(self, n):
        d = ITEMS[n]
        opts = []
        k = d["kind"]
        if k in ("heal", "cure", "revive", "pp", "crystal", "level", "bond", "respec", "ability", "potential", "mood", "sheet", "dish", "spray", "incense", "tmap") or n in KEY_USE:
            opts.append(("Read" if k == "sheet" else "Open" if k == "tmap" else "Serve" if k == "dish" else "Use", n))
        if k == "held":
            opts.append(("Give to hold", "team"))
        opts.append(("Not a favourite" if n in self.st.bag_fav else "Favourite", "heart"))

        def done(i):
            if i is None:
                return
            what = opts[i][0]
            if "avourite" in what:
                self.favourite()
            elif what == "Give to hold":
                self.give(n)
            else:
                self.use(n)
        self.game.push(ui.Menu(self.game, opts, title=n), done)

    # ---------------------------------------------------------------- using
    def tell(self, s, then=None):
        self.game.push(ui.Dialogue(self.game, s), (lambda r: then()) if then else None)

    def give(self, n):
        from .party import PartyPicker

        def done(c):
            if not c:
                return
            old = c.item
            self.st.use_item(n)
            c.item = n
            if old:
                self.st.add_item(old)
            self.sfx("item")
            self.refresh()
            self.tell("%s now holds the *%s*.%s" % (c.name, n, " You put the %s back into the bag." % old if old else ""))
        self.game.push(PartyPicker(self.game, self.st.party, "Who should hold it?", note=lambda c: (c.item, (90, 110, 170)) if c.item else None), done)

    def use(self, n):
        d = ITEMS[n]
        k = d["kind"]
        if n in KEY_USE:
            self.close(None)
            self.game.overworld.use_key(n)
            return
        if k in ("spray", "incense", "tmap"):
            self.game.overworld.use_field_item(n)
            self.refresh()
            return
        if k == "dish":
            self.serve(n)
            return
        from .party import PartyPicker
        note = None
        if k == "sheet":
            note = lambda c: ("Can read it", (76, 160, 90)) if c.can_learn(d["move"]) and not c.has_move(d["move"]) else None
        elif k == "crystal":
            note = lambda c: ("It glows!", (200, 140, 50)) if evo_by_item(c.species, n) else None
        self.game.push(PartyPicker(self.game, self.st.party, "%s: for whom?" % n, lambda c: self.usable(n, c), note=note), lambda c: c and self.apply(n, c))

    def usable(self, n, c):
        if ITEMS[n]["kind"] == "level" and "level_cap" in self.st.rules and c.level >= encounters.level_cap(self.st):
            return False, "The rule of your challenge: nobody beyond level %d for now." % c.level
        return can_use(n, c)

    def apply(self, n, c):
        d, k = ITEMS[n], ITEMS[n]["kind"]
        st = self.st
        if k == "sheet":
            def learned(ok):
                if ok:
                    st.use_item(n)
                    st.bump("sheets")
                self.refresh()
            if c.learn(d["move"]):
                self.sfx("learn")
                learned(True)
                self.tell("*%s* learned *%s*!" % (c.name, d["move"]))
            else:
                from .party import LearnMove
                self.game.push(LearnMove(self.game, c, d["move"]), learned)
            return
        st.use_item(n)
        if k == "crystal":
            from .evolve import Evolve
            self.game.push(Evolve(self.game, c, evo_by_item(c.species, n), False), lambda r: self.refresh())
            return
        if k == "level":
            from ..creature import xp_for_level
            ev = c.gain_xp(max(1, xp_for_level(c.level + 1) - c.xp))
            self.sfx("levelup")
            self.refresh()
            self.tell("*%s* reached level %d!" % (c.name, c.level), lambda: after_growth(self.game, c, ev))
            return
        msg = apply_item(n, c)
        self.sfx("heal" if k in ("heal", "cure", "revive", "pp") else "item")
        self.refresh()
        if msg:
            self.tell(msg)

    def serve(self, n):
        def done(i):
            if i == 0:
                from ..cooking import serve
                self.sfx("eat")
                self.st.use_item(n)
                self.refresh()
                self.tell(serve(self.st, n))
        self.game.push(ui.Dialogue(self.game, "Share the *%s* with your team?" % n, choices=["Dig in!", "Not now"], cancel=1), done)

    # ---------------------------------------------------------------- drawing
    def row(self, surf, r, n, on):
        d = ITEMS[n]
        ui.panel(surf, r, "pick" if on else "box", False)
        icons.draw(surf, n, (r.x + 8, r.y + 2), 40)
        text(surf, n, (r.x + 58, r.y + 8), "l", INK if on else DIM, shadow=EDGE if on else None, max_w=r.w - 150)
        x = r.right - 12
        if d["kind"] != "key":
            text(surf, "x%d" % self.st.count(n), (x, r.y + 8), "l", INK, "right")
        if n in self.st.bag_fav:
            icons.draw(surf, "heart", (r.right - 92, r.y + 12), 20)
        elif n in self.st.bag_new[-6:] and self.mode == "all":
            text(surf, "new", (r.right - 74, r.y + 13), "s", GOLD, "right")

    def draw(self, surf):
        self.hot = []
        surf.fill((38, 44, 74))
        r = ui.window(surf, self.r, self.title, "bag", self)
        text(surf, "%d coins" % self.st.coins, (self.r.right - 66, self.r.y + 15), "l", GOLD, "right", shadow=EDGE)
        if len(self.cats) > 1:
            ui.tabs(surf, self, self.cats, self.cat, r.x, r.y, self.set_cat, icons_=[CAT_ICON[c] for c in self.cats], pad=12, gap=5)
        else:
            text(surf, {"orbs": "Which orb?", "battle": "What will help?", "held": "What should it hold?"}.get(self.mode, "Choose one"), (r.x + 4, r.y + 4), "l", DIM)
        if self.query:
            ui.badge(surf, 'Search: "%s"' % self.query, r.x + 520, r.y + 8, (90, 110, 170))
        self.list.draw(surf, self)
        n = self.list.item
        q = pygame.Rect(self.list.rect.right + 16, self.list.rect.y, r.right - self.list.rect.right - 16, 400)
        ui.panel(surf, q, "box", False)
        if n:
            d = ITEMS[n]
            icons.draw(surf, n, (q.centerx - 48, q.y + 14), 96)
            text(surf, n, (q.centerx, q.y + 116), "l", GOLD, "center", shadow=EDGE, max_w=q.w - 16)
            y = ui.paragraph(surf, d["desc"], (q.x + 18, q.y + 150, q.w - 36), "s", INK) or q.y + 230
            y = q.y + 252
            if d["kind"] == "sheet":
                m = MOVES[d["move"]]
                ui.type_badge(surf, m["type"], q.x + 18, y)
                text(surf, "Power %s, aim %s" % (m["power"] or "-", m["acc"] or "sure"), (q.x + 102, y + 2), "s", DIM)
                ui.paragraph(surf, m["desc"], (q.x + 18, y + 30, q.w - 36), "s", DIM, lead=18)
            elif self.mode == "orbs" and self.battle:
                for k, f in enumerate(self.battle.b.fighters(1)):
                    text(surf, f.name, (q.x + 18, y + k * 30), "s", DIM)
                    self.battle.draw_chance(surf, n, f, q.right - 14, y - 2 + k * 30)
            elif sell_price(n):
                text(surf, "Worth %d coins" % sell_price(n), (q.x + 18, q.bottom - 30), "s", DIM)
        else:
            text(surf, "Nothing here yet.", (q.centerx, q.y + 150), "l", DIM, "center")
        b = pygame.Rect(q.x, q.bottom + 8, q.w, 32)
        if self.mode == "all":
            items = [("map", "Sort: %s" % SORTS[self.sort]), ("team", "Favourite")]
            ui.hints(surf, self, items, b.x, b.y + 2)
            ui.hints(surf, self, [("journal", "Search"), ("a", "Choose"), ("b", "Back")], r.right, r.bottom - 26, "right")
        else:
            ui.hints(surf, self, [("a", "Choose"), ("b", "Back")], r.right, r.bottom - 26, "right")


KEY_USE = ("Lirien Map", "Fishing Rod", "Whistle", "Camera", "Season Harp", "Chrono Charm", "Cooking Pot", "Shovel", "Music Box")


def after_growth(game, c, ev, then=None):
    """Learning and evolving after a level that was not won in a battle."""
    todo = [v for k, v in ev if k == "learn"]

    def step(_=None):
        if todo:
            mv = todo.pop(0)
            if c.has_move(mv):
                step()
            elif c.learn(mv):
                game.sfx("learn")
                game.push(ui.Dialogue(game, "*%s* learned *%s*!" % (c.name, mv)), step)
            else:
                from .party import LearnMove
                game.push(LearnMove(game, c, mv), step)
            return
        st = game.state
        ow = game.overworld
        t = c.evolve_target(st.phase, ow.weather if ow else "", ow.zone if ow else "")
        if t:
            from .evolve import Evolve
            game.push(Evolve(game, c, t), then and (lambda r: then()))
        elif then:
            then()
    step()
