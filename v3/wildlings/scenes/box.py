"""The nestbox: all Wildlings that are not travelling with the player. Search, filters, sorting, favourites, comparing."""
import pygame

from .. import creature_gfx, icons, ui
from ..data.species import SPECIES
from ..data.traits import PERSONALITIES
from ..data.types import TYPES
from ..settings import MAX_PARTY
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text
from .party import PartyPicker, Summary, card

SORTS = ("Newest", "Level", "Name", "Number", "Potential", "Friendship", "Type")
COLS = 7


class BoxScreen(Scene):
    def __init__(self, game, pick=None, title="Nestbox"):
        """pick(c) -> bool lets the player choose one (trade, eggs): on_close(creature)."""
        super().__init__(game)
        self.st = game.state
        self.pick, self.title = pick, title
        self.sort, self.word, self.typ, self.only = 0, "", None, None
        self.side = "box"                      # box or team
        self.ti = 0
        self.held = None                       # chosen for moving
        self.r = pygame.Rect(14, 12, 932, 616)
        self.list = ui.List([], (self.r.x + 16, self.r.y + 104, 562, 432), 84, self.cell, self.choose, cols=COLS, gap=4)
        self.refresh()

    # ---------------------------------------------------------------- what is shown
    def refresh(self):
        out = [c for c in self.st.box if self.fits(c)]
        k = SORTS[self.sort]
        if k == "Newest":
            out = out[::-1]
        else:
            out.sort(key={"Level": lambda c: (-c.level, c.species), "Name": lambda c: c.name.lower(), "Number": lambda c: (SPECIES[c.species]["num"], -c.level), "Potential": lambda c: -sum(c.pot),
                          "Friendship": lambda c: -c.bond, "Type": lambda c: (TYPES.index(c.types[0]), -c.level)}[k])
        out.sort(key=lambda c: not c.fav)
        self.list.set(out)
        self.homes = {e[0] for e in self.st.sanctuary}       # who lives in the sanctuary

    def fits(self, c):
        if self.pick and not self.pick(c):
            return False
        if self.typ and self.typ not in c.types:
            return False
        if self.only == "rare" and not c.rare or self.only == "fav" and not c.fav or self.only == "evo" and not (SPECIES[c.species]["evo"]) or self.only == "best" and c.stars < 4:
            return False
        w = self.word.lower()
        return not w or w in c.species.lower() or w in c.name.lower() or w in c.pers.lower() or w in c.ability.lower() or any(w == t.lower() for t in c.types) or any(w in m["name"].lower() for m in c.moves)

    @property
    def cur(self):
        if self.side == "team":
            return self.st.party[self.ti] if self.ti < len(self.st.party) else None
        return self.list.item

    # ---------------------------------------------------------------- keys
    def act(self, a):
        if a == "b":
            if self.held:
                self.held = None
                self.sfx("back")
                return
            self.sfx("back")
            self.close(None)
        elif a in ("l", "journal"):
            self.sort = (self.sort + 1) % len(SORTS)
            self.sfx("move")
            self.refresh()
        elif a == "r":
            self.filters()
        elif a == "a":
            if self.cur:
                self.choose(self.cur)
            elif self.held and self.side == "team":
                self.drop_at(None)
        elif self.side == "box":
            if a == "right" and (self.list.i % COLS == COLS - 1 or self.list.i >= len(self.list.items) - 1) and not self.pick:
                self.side, self.ti = "team", min(self.ti, max(0, len(self.st.party) - 1))
                self.sfx("move")
            else:
                self.list.move(a)
        else:
            if a in ("up", "down"):
                self.ti = (self.ti + (1 if a == "down" else -1)) % MAX_PARTY
                self.sfx("move")
            elif a == "left" and self.list.items:
                self.side = "box"
                self.sfx("move")

    def drag_by(self, rows):
        self.list.drag(rows)

    def filters(self):
        opts = [("Search...", "quest", True), ("Clear the search", "undo", bool(self.word or self.typ or self.only)), ("By type", "type_" + (self.typ or "NORMAL"), True), ("Rare colours", "star", True),
                ("Favourites", "heart", True), ("Four stars and more", "trophy", True), ("Can still evolve", "arrow_up", True)]

        def done(i):
            if i is None:
                return
            if i == 0:
                from .entry import TextEntry
                self.game.push(TextEntry(self.game, "Name, type, move, ability or personality", self.word, 14, True), self.searched)
                return
            if i == 1:
                self.word, self.typ, self.only = "", None, None
            elif i == 2:
                self.game.push(TypePicker(self.game), self.typed)
                return
            else:
                self.only = {3: "rare", 4: "fav", 5: "best", 6: "evo"}[i]
            self.refresh()
        self.game.push(ui.Menu(self.game, opts, title="Show only"), done)

    def searched(self, s):
        if s is not None:
            self.word = s.strip()
            self.refresh()

    def typed(self, t):
        self.typ = t
        self.refresh()

    # ---------------------------------------------------------------- one Wildling
    def choose(self, c):
        if self.pick:
            self.game.push(ui.Menu(self.game, [("Choose %s" % c.name, "check", True), ("Look closely", "dex", True)]), lambda i: self.close(c) if i == 0 else self.look(c) if i == 1 else None)
            return
        if self.held:
            self.drop_at(c)
            return
        inbox = self.side == "box"
        opts = [("Take along" if inbox else "To the nestbox", "team" if inbox else "box", True), ("Swap places", "swap", True), ("Look closely", "dex", True), ("Compare", "trophy", bool(self.st.party)),
                ("Not a favourite" if c.fav else "Favourite", "heart", True), ("Give a name", "paint", True), ("Take the item", "bag", bool(c.item)), ("Set free", "leaf", inbox and not c.fav and c.mark != "partner")]

        def done(i):
            if i is None:
                return
            (self.move, self.hold, self.look, self.compare, self.fav, self.rename, self.take, self.free)[i](c)
        self.game.push(ui.Menu(self.game, opts, title=c.name), done)

    def move(self, c):
        st = self.st
        if c in st.box:
            if len(st.party) >= MAX_PARTY:
                def got(o):
                    if o:
                        i, j = st.party.index(o), st.box.index(c)
                        st.party[i], st.box[j] = c, o
                        o.heal_full()
                        self.sfx("swap")
                        self.refresh()
                self.game.push(PartyPicker(self.game, st.party, "Who makes room for %s?" % c.name), got)
                return
            st.box.remove(c)
            st.party.append(c)
        else:
            if sum(not p.fainted for p in st.party) <= 1 and not c.fainted or len(st.party) < 2:
                self.sfx("no")
                self.game.push(ui.Dialogue(self.game, "Somebody has to stay with you who can still walk!"))
                return
            st.party.remove(c)
            c.heal_full()
            st.box.append(c)
            self.ti = min(self.ti, len(st.party) - 1)
        self.sfx("swap")
        self.refresh()

    def hold(self, c):
        self.held = c
        self.sfx("ok")

    def drop_at(self, o):
        """Put the held one where the other one is."""
        st, c = self.st, self.held
        self.held = None
        if o is None:
            if c in st.box:
                self.move(c)
            return
        if o is c:
            return
        a, b = (st.party if c in st.party else st.box), (st.party if o in st.party else st.box)
        i, j = a.index(c), b.index(o)
        a[i], b[j] = o, c
        if not any(not p.fainted for p in st.party):
            a[i], b[j] = c, o
            self.sfx("no")
            return
        for p in st.box:
            if p in (c, o):
                p.heal_full()
        self.sfx("swap")
        self.refresh()

    def look(self, c):
        members = self.list.items if c in self.list.items else self.st.party
        self.game.push(Summary(self.game, members, members.index(c)))

    def compare(self, c):
        others = [m for m in self.st.party if m is not c]

        def got(o):
            if o:
                s = Summary(self.game, [c, o], 0, tab=1)
                s.other = o
                self.game.push(s)
        self.game.push(PartyPicker(self.game, others, "Compare with whom?"), got)

    def fav(self, c):
        c.fav = not c.fav
        self.sfx("ok")
        self.refresh()

    def rename(self, c):
        from .entry import TextEntry

        def done(s):
            if s is not None:
                c.nickname = s.strip() or None
        self.game.push(TextEntry(self.game, "Name for %s" % c.species, c.nickname or "", 12, True), done)

    def take(self, c):
        if c.item:
            self.st.add_item(c.item)
            self.game.toast(c.item, "Back in the bag.", c.item, "window", "item")
            c.item = None

    def free(self, c):
        def done(i):
            if i == 0:
                if c.item:
                    self.st.add_item(c.item)
                self.st.box.remove(c)
                self.st.bump("freed")
                gift = "Bond Treat" if c.level > 15 else "Honey Drop"
                self.st.add_item(gift)
                self.sfx("poof")
                self.refresh()
                self.game.push(ui.Dialogue(self.game, "*%s* looks back one more time and runs off. It has left a *%s* for you." % (c.name, gift)))
        self.game.push(ui.Dialogue(self.game, "Set *%s* free? It will go back to where the wind takes it, and you will not get it back." % c.name, choices=["Yes, take care!", "No, stay"], cancel=1), done)

    # ---------------------------------------------------------------- drawing
    def cell(self, surf, r, c, on):
        on = on and self.side == "box"
        ui.panel(surf, r, "pick" if on else "box", False)
        if c is self.held:
            pygame.draw.rect(surf, GOLD, r, 3)
        s, dx, dy = creature_gfx.mini(c.species, "walk" if on else "idle", self.t if on else 0, c.rare, False)
        surf.set_clip(r.inflate(-4, -4))
        surf.blit(s, (r.centerx + dx, r.bottom - 16 + dy))
        surf.set_clip(None)
        text(surf, str(c.level), (r.x + 6, r.y + 3), "s", INK, shadow=EDGE)
        x = r.right - 20
        for k, i in ((c.rare, "star"), (c.fav, "heart"), (bool(c.item), "bag"), (c.uid in self.homes, "leaf")):
            if k:
                icons.draw(surf, i, (x, r.y + 4), 16)
                x -= 17

    def draw(self, surf):
        self.hot = []
        surf.fill((38, 58, 66))
        r = ui.window(surf, self.r, "%s  (%d)" % (self.title, len(self.list.items if self.pick else self.st.box)), "box", self)
        x = r.x
        text(surf, "Sorted by", (x, r.y + 6), "s", DIM)
        ui.button(surf, self, (x + 78, r.y, 118, 30), SORTS[self.sort], lambda: self.act("l"), size="s")
        ui.button(surf, self, (x + 204, r.y, 110, 30), "Search", self.filters, size="s", icon=None)
        note = " ".join(filter(None, [('"%s"' % self.word) if self.word else "", self.typ.capitalize() if self.typ else "", {"rare": "rare colours", "fav": "favourites", "best": "four stars", "evo": "can evolve"}.get(self.only, "")]))
        if note:
            text(surf, "Only: " + note, (x + 324, r.y + 6), "s", GOLD, max_w=230)
        self.list.draw(surf, self)
        if not self.list.items:
            text(surf, "Nobody here." if not note else "Nobody fits.", (x + 200, r.y + 160), "l", DIM)
        # the team on the right
        px = self.r.x + 592
        if self.pick:
            c = self.cur
            if c:
                self.detail(surf, pygame.Rect(px, r.y, self.r.right - 14 - px, 478), c)
        else:
            text(surf, "Your team", (px, r.y + 4), "l", GOLD, shadow=EDGE)
            for i in range(MAX_PARTY):
                q = pygame.Rect(px, r.y + 38 + i * 56, self.r.right - 14 - px, 52)
                on = self.side == "team" and i == self.ti
                if i < len(self.st.party):
                    small(surf, q, self.st.party[i], on, self.t, self.st.party[i] is self.held)
                else:
                    ui.panel(surf, q, "pick" if on else "box", False)
                    text(surf, "free", (q.centerx, q.y + 15), "s", OFF, "center")

                def tap(i=i):
                    if self.side == "team" and self.ti == i or self.held:
                        self.side, self.ti = "team", i
                        self.act("a")
                    else:
                        self.side, self.ti = "team", i
                        self.sfx("move")
                self.zone(q, tap)
            c = self.cur
            if c:
                q = pygame.Rect(px, r.y + 378, self.r.right - 14 - px, 106)
                ui.panel(surf, q, "box", False)
                text(surf, c.name, (q.x + 12, q.y + 6), "l", INK, shadow=EDGE, max_w=q.w - 90)
                text(surf, "Lv %d" % c.level, (q.right - 12, q.y + 10), "s", DIM, "right")
                ui.types_row(surf, c.types, q.x + 12, q.y + 36, 74)
                ui.stars(surf, c.stars, q.right - 102, q.y + 38)
                text(surf, "%s, %s" % (c.pers, c.ability), (q.x + 12, q.y + 64), "s", DIM, max_w=q.w - 24)
                ui.hearts(surf, c.hearts, q.x + 12, q.y + 84)
                text(surf, PERSONALITIES[c.pers][2], (q.right - 12, q.y + 82), "s", OFF, "right")
        if self.held:
            text(surf, "Where should %s go?" % self.held.name, (r.x, r.bottom - 24), "s", GOLD)
        ui.hints(surf, self, [("a", "Choose"), ("l", "Sort"), ("r", "Search"), ("b", "Back")], r.right, r.bottom - 26, "right")

    def detail(self, surf, q, c):
        ui.panel(surf, q, "box", False)
        card(surf, pygame.Rect(q.x + 6, q.y + 6, q.w - 12, 80), c, True, self.t)
        y = q.y + 100
        for a, b in (("Personality", c.pers), ("Ability", c.ability), ("Voice", c.voice_name), ("Size", c.size_word)):
            text(surf, a, (q.x + 14, y), "s", DIM)
            text(surf, b, (q.right - 14, y), "s", INK, "right")
            y += 24
        ui.stars(surf, c.stars, q.x + 14, y + 4)


def small(surf, r, c, on, t, held=False):
    ui.panel(surf, r, "gold" if held else "pick" if on else "box", False)
    s, dx, dy = creature_gfx.mini(c.species, "walk" if on else "idle", t if on else 0, c.rare, False, ("flat", (90, 96, 130), 0.6) if c.fainted else None)
    surf.set_clip(r.inflate(-4, -4))
    surf.blit(s, (r.x + 34 + dx, r.bottom - 6 + dy))
    surf.set_clip(None)
    text(surf, c.name, (r.x + 68, r.y + 4), "l", INK, shadow=EDGE, max_w=r.w - 130)
    text(surf, "Lv %d" % c.level, (r.right - 10, r.y + 8), "s", DIM, "right")
    ui.hp_bar(surf, r.x + 70, r.y + 36, r.w - 84, c.hp, c.max_hp, 7)


class TypePicker(Scene):
    opaque = False

    def __init__(self, game):
        super().__init__(game)
        self.r = pygame.Rect(240, 130, 480, 330)
        self.list = ui.List(list(TYPES), (self.r.x + 18, self.r.y + 64, self.r.w - 36, 230), 40, self.row, self.choose, cols=4, gap=6)

    def row(self, surf, r, t, on):
        ui.panel(surf, r, "pick" if on else "box", False)
        icons.draw(surf, "type_" + t, (r.x + 6, r.y + 7), 26)
        text(surf, t.capitalize(), (r.x + 36, r.y + 11), "s", INK)

    def choose(self, t):
        self.sfx("ok")
        self.close(t)

    def act(self, a):
        if a == "a":
            self.choose(self.list.item)
        elif a == "b":
            self.close(None)
        else:
            self.list.move(a)

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 120)
        ui.window(surf, self.r, "Which type?", "type_NORMAL", self)
        self.list.draw(surf, self)
