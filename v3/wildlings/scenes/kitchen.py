"""Cooking on a stove or a campfire, and building things at a workbench."""
import pygame

from .. import cooking, icons, ui
from ..data.items import ITEMS, ORDER
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text


class Maker(Scene):
    """Shared page of kitchen and workbench: a list on the left, what is needed on the right."""
    TITLE, ICON, VERB = "", "", "Make"

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.r = pygame.Rect(24, 20, 912, 600)
        self.tab = 0
        self.list = ui.List([], (self.r.x + 16, self.r.y + 104, 470, 420), 48, self.row, self.choose, gap=4)
        self.refresh()

    def tabs(self):
        return []

    def rows(self):
        return []

    def needs(self, n):
        return {}

    def makes(self, n):
        return 1

    def refresh(self):
        self.list.set(self.rows())

    def set_tab(self, i):
        self.tab = i % len(self.tabs())
        self.sfx("move")
        self.list.i = self.list.top = 0
        self.refresh()

    def act(self, a):
        if self.list.move(a):
            return
        if a == "b":
            self.sfx("back")
            self.close()
        elif a == "a" and self.list.item is not None:
            self.choose(self.list.item)
        elif a in ("l", "r") and len(self.tabs()) > 1:
            self.set_tab(self.tab + (1 if a == "r" else -1))

    def drag_by(self, rows):
        self.list.drag(rows)

    def label(self, n):
        return n

    def icon(self, n):
        return n

    def describe(self, n):
        return ITEMS[n]["desc"]

    def owned(self, n):
        return self.st.count(n)

    def row(self, surf, r, n, on):
        k = cooking.how_many(self.st, self.needs(n)) if self.needs(n) else 1
        ui.panel(surf, r, "pick" if on else "box", False)
        icons.draw(surf, self.icon(n), (r.x + 8, r.y + 4), 40, grey=not k)
        text(surf, self.label(n), (r.x + 58, r.y + 11), "l", INK if on else DIM if k else OFF, shadow=EDGE if on else None, max_w=r.w - 130)
        if self.needs(n):
            text(surf, "x%d" % (k * self.makes(n)) if k else "-", (r.right - 12, r.y + 11), "l", (150, 230, 150) if k else OFF, "right")

    def choose(self, n):
        pass

    def draw(self, surf):
        self.hot = []
        surf.fill((58, 44, 52) if self.ICON == "hand" else (56, 46, 40))
        r = ui.window(surf, self.r, self.TITLE, self.ICON, self)
        if self.tabs():
            ui.tabs(surf, self, self.tabs(), self.tab, r.x, r.y - 4, self.set_tab, "l")
        self.list.draw(surf, self)
        if not self.list.items:
            text(surf, "Nothing here yet.", (r.x + 40, r.y + 80), "l", DIM)
        q = pygame.Rect(self.r.x + 502, self.r.y + 104, self.r.right - 16 - self.r.x - 502, 420)
        ui.panel(surf, q, "box", False)
        n = self.list.item
        if n is not None:
            self.side(surf, q, n)
        ui.hints(surf, self, [("a", self.VERB)] + ([("r", "Tabs")] if len(self.tabs()) > 1 else []) + [("b", "Leave")], r.right, r.bottom - 26, "right")

    def side(self, surf, q, n):
        icons.draw(surf, self.icon(n), (q.x + 18, q.y + 16), 72)
        text(surf, self.label(n), (q.x + 104, q.y + 22), "l", GOLD, shadow=EDGE, max_w=q.w - 116)
        text(surf, "You have %d" % self.owned(n), (q.x + 104, q.y + 54), "s", DIM)
        y = ui.paragraph(surf, self.describe(n), (q.x + 18, q.y + 100, q.w - 36), "s", INK)
        y = max(y + 14, q.y + 170)
        need = self.needs(n)
        if need:
            text(surf, "You need", (q.x + 18, y), "s", GOLD)
            y += 24
            for i, k in need.items():
                have = self.st.count(i)
                icons.draw(surf, i, (q.x + 18, y), 32, grey=have < k)
                text(surf, i, (q.x + 60, y + 7), "s", INK if have >= k else OFF)
                text(surf, "%d / %d" % (have, k), (q.right - 18, y + 7), "s", (150, 230, 150) if have >= k else (250, 160, 150), "right")
                y += 36


NEW = "Try something new"


class Kitchen(Maker):
    TITLE, ICON, VERB = "Kitchen", "cooking", "Cook"

    def __init__(self, game):
        self.ICON = "Cooking Pot"
        super().__init__(game)

    def rows(self):
        return sorted(cooking.known(self.st), key=ORDER.get) + [NEW]

    def needs(self, n):
        return cooking.RECIPES.get(n, {})

    def icon(self, n):
        return "quest" if n == NEW else n

    def describe(self, n):
        return "Put two to five different ingredients into the pot and see what happens. Who knows, it may become a new recipe!" if n == NEW else ITEMS[n]["desc"]

    def owned(self, n):
        return len(cooking.known(self.st)) if n == NEW else self.st.count(n)

    def side(self, surf, q, n):
        super().side(surf, q, n)
        if n == NEW:
            text(surf, "Known recipes: %d of %d" % (len(cooking.known(self.st)), len(cooking.RECIPES)), (q.x + 18, q.y + 190), "s", DIM)

    def choose(self, n):
        from .echo import Timing
        st = self.st
        if n == NEW:
            self.game.push(Experiment(self.game), lambda r: self.refresh())
            return
        need = self.needs(n)
        if not cooking.can_make(st, need):
            self.sfx("no")
            return

        def stirred(p):
            if p is None:
                return
            k = 3 if p >= 8 else 2 if p >= 5 else 1
            cooking.pay(st, need)
            st.add_item(n, k)
            st.bump("cooked", k)
            st.set("ate_" + n.split()[0])
            self.refresh()
            self.sfx("item_big" if k == 3 else "item")

            def eat(i):
                if i == 0:
                    st.use_item(n)
                    self.sfx("eat")
                    self.refresh()
                    self.game.push(ui.Dialogue(self.game, cooking.serve(st, n)))
            self.game.push(ui.Dialogue(self.game, {3: "Perfect! That is enough for *three* portions of %s!", 2: "It smells wonderful. *Two* portions of %s!", 1: "A little burnt at the edges, but one portion of %s is fine."}[k] % n,
                                       choices=["Eat one now", "Pack it up"], cancel=1), eat)
        self.sfx("fx_fire")
        self.game.push(Timing(self.game, "Stir at the right moment!", 3, 1.0, ("Stir!", "Now the spices!", "Off the fire!"), "star", n), stirred)


class Experiment(Scene):
    """Choose ingredients for a new dish."""

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.pot = []
        self.r = pygame.Rect(120, 60, 720, 520)
        own = [n for n in self.st.bag if ITEMS[n]["kind"] == "ingredient"]
        self.list = ui.List(sorted(own, key=ORDER.get), (self.r.x + 18, self.r.y + 66, 420, 390), 46, self.row, self.choose, gap=4)

    def row(self, surf, r, n, on):
        ui.panel(surf, r, "gold" if n in self.pot else "pick" if on else "box", False)
        icons.draw(surf, n, (r.x + 8, r.y + 4), 38)
        text(surf, n, (r.x + 56, r.y + 10), "l", INK, shadow=EDGE if on else None)
        text(surf, "x%d" % self.st.count(n), (r.right - 12, r.y + 10), "l", INK, "right")
        if on:
            pygame.draw.rect(surf, GOLD, r.inflate(2, 2), 2)

    def choose(self, n):
        if n in self.pot:
            self.pot.remove(n)
        elif len(self.pot) < 5:
            self.pot.append(n)
        self.sfx("ok")

    def act(self, a):
        if self.list.move(a):
            return
        if a == "a" and self.list.item:
            self.choose(self.list.item)
        elif a == "r":
            self.cook()
        elif a == "b":
            self.sfx("back")
            self.close()

    def cook(self):
        st = self.st
        if len(self.pot) < 1:
            self.sfx("no")
            return
        got = None
        for d, need in cooking.RECIPES.items():
            if set(need) == set(self.pot):
                got = d
        for n in self.pot:
            st.use_item(n)
        self.pot = []
        self.list.set([n for n in self.list.items if st.count(n)])
        self.sfx("fx_fire")
        if got:
            new = got not in st.recipes
            st.recipes.add(got)
            st.add_item(got)
            st.bump("cooked")
            if new:
                st.bump("inventions")
                self.game.toast("New recipe!", got, got, "gold", "achieve")
            self.game.push(ui.Dialogue(self.game, ("You have invented something: *%s*! The recipe is now in your head." if new else "Aha, that makes *%s*.") % got))
        else:
            for c in st.party:
                if not c.fainted:
                    c.hp = min(c.max_hp, c.hp + 20)
            near = max(len(set(need) & set(self.pot)) for need in cooking.RECIPES.values()) if self.pot else 0
            self.game.push(ui.Dialogue(self.game, "Hm. It is... edible. Your team eats it out of politeness and gets 20 HP back." + (" Something was missing." if near else "")))

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 150)
        r = ui.window(surf, self.r, "Try something new", "Cooking Pot", self)
        self.list.draw(surf, self)
        if not self.list.items:
            ui.paragraph(surf, "You have no ingredients. They grow on bushes, lie around in the open, and every shop sells a few.", (r.x + 10, r.y + 20, 390), "l", DIM)
        x = self.r.x + 456
        text(surf, "In the pot", (x, r.y + 6), "l", GOLD, shadow=EDGE)
        for i in range(5):
            q = pygame.Rect(x + (i % 3) * 78, r.y + 44 + (i // 3) * 78, 72, 72)
            ui.panel(surf, q, "box", False)
            if i < len(self.pot):
                icons.draw(surf, self.pot[i], (q.x + 12, q.y + 12), 48)
        ui.paragraph(surf, "Recipes use between one and five different things. Similar tastes often go together.", (x, r.y + 214, 236), "s", DIM)
        ui.hints(surf, self, [("a", "In or out"), ("r", "Cook!"), ("b", "Back")], r.right, r.bottom - 22, "right")


class Workbench(Maker):
    TITLE, ICON, VERB = "Workbench", "Toolbox", "Build"

    def tabs(self):
        return ["Things", "Furniture"] if self.st.has("homestead") else []

    def rows(self):
        st = self.st
        if self.tab == 1:
            from ..data.home import FURNITURE
            return [k for k, f in FURNITURE.items() if f.get("mats")]
        return [n for n, (m, k, c) in cooking.PLANS.items() if len(st.chimes) >= c]

    def needs(self, n):
        if self.tab == 1:
            from ..data.home import FURNITURE
            return FURNITURE[n]["mats"]
        return cooking.PLANS[n][0]

    def makes(self, n):
        return 1 if self.tab else cooking.PLANS[n][1]

    def label(self, n):
        if self.tab == 1:
            from ..data.home import FURNITURE
            return FURNITURE[n]["name"]
        return n + (" x%d" % self.makes(n) if self.makes(n) > 1 else "")

    def icon(self, n):
        return "home" if self.tab else n

    def describe(self, n):
        if self.tab == 1:
            from ..data.home import FURNITURE
            return FURNITURE[n]["desc"]
        return ITEMS[n]["desc"]

    def owned(self, n):
        return self.st.furniture.get(n, 0) if self.tab else self.st.count(n)

    def side(self, surf, q, n):
        if self.tab == 1:
            from .. import land
            s = land.things.get(n, 0, False, 0)
            if s is not None:
                s = s[0] if isinstance(s, tuple) else s
                k = min(1.0, 96 / max(s.get_size()))
                s = pygame.transform.scale(s, (int(s.get_width() * k), int(s.get_height() * k))) if k < 1 else s
                surf.blit(s, (q.right - 20 - s.get_width(), q.y + 12))
        super().side(surf, q, n)

    def choose(self, n):
        st = self.st
        need = self.needs(n)
        if not cooking.can_make(st, need):
            self.sfx("no")
            return

        def done(k):
            if not k:
                return
            cooking.pay(st, need, k)
            if self.tab == 1:
                st.furniture[n] = st.furniture.get(n, 0) + k
            else:
                st.add_item(n, k * self.makes(n))
            st.bump("crafted", k)
            self.sfx("fx_metal")
            self.refresh()
            self.game.toast("Built!", "%s%s" % (self.label(n), " (%d times)" % k if k > 1 else ""), self.icon(n), "window", "item_big")
        top = cooking.how_many(st, need)
        if top == 1:
            done(1)
        else:
            self.game.push(ui.Amount(self.game, "How many times?", top, lambda k: "", self.icon(n)), done)
