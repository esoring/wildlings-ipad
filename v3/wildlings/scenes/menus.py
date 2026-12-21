"""Menu screens: pause, party, summary, bag, shop, storage box, dex, starter pick, move learning, credits."""
import math

import pygame

from .. import sprites, items_logic, touch
from ..creature import STATUS_LABEL
from ..data.items import ITEMS, ITEM_ORDER, shop_stock
from ..data.moves import MOVES
from ..data.species import SPECIES, STARTERS, dex_order, evo_hint
from ..data.types import TYPE_COLORS
from ..settings import (SCREEN_W, SCREEN_H, TEXT, TEXT_LIGHT, HIGHLIGHT, CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS,
                        DOWN_KEYS, LEFT_KEYS, RIGHT_KEYS, MAX_PARTY)
from ..ui import Scene, Dialogue, Menu, panel, text, font, hp_bar, type_badge, cursor, is_key, wrap

BG = (52, 60, 88)
BG2 = (64, 74, 108)


def draw_bg(surf, t, title=None):
    surf.fill(BG)
    for i in range(-2, 14):
        x = int((i * 90 + t * 20) % (SCREEN_W + 180)) - 90
        pygame.draw.line(surf, BG2, (x, 0), (x - 300, SCREEN_H), 30)
    if title:
        r = pygame.Rect(20, 14, font(40, True).size(title)[0] + 50, 54)
        panel(surf, r, fill=(44, 52, 74), border=HIGHLIGHT)
        text(surf, title, (r.x + 25, r.y + 13), 40, TEXT_LIGHT, bold=True)


def status_tag(surf, c, x, y):
    from .battle import STATUS_COLORS
    if c.fainted:
        pygame.draw.rect(surf, (200, 60, 60), (x, y, 56, 22), border_radius=5)
        text(surf, "FNT", (x + 28, y + 11), 20, (255, 255, 255), center=True, bold=True)
    elif c.status:
        pygame.draw.rect(surf, STATUS_COLORS[c.status], (x, y, 56, 22), border_radius=5)
        text(surf, STATUS_LABEL[c.status], (x + 28, y + 11), 20, (255, 255, 255), center=True, bold=True)


# ---------------------------------------------------------------------------
class PauseMenu(Menu):
    def __init__(self, game):
        self.labels = ["Team", "Bag", "Map", "Wilddex", "Achievements", "Trainer Card", "Save", "Quit to Title",
                       "Close"]
        super().__init__(game, self.labels, pos=(SCREEN_W - 260, 16), width=240)
        self.game = game

    def handle(self, event):
        if is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            self.pick(self.sel)
        elif is_key(event, CANCEL_KEYS):
            self.close()
        else:
            super().handle(event)

    def pick(self, i):
        g = self.game
        st = g.state
        label = self.labels[i]
        if label == "Team":
            if st.party:
                g.push(PartyScene(g, mode="view"))
        elif label == "Bag":
            g.push(BagScene(g))
        elif label == "Map":
            if st.bag.get("Region Map"):
                from .worldmap import WorldMap
                g.push(WorldMap(g))
            else:
                g.push(Dialogue(g, "You don't have a map yet. Professor Hawthorne might have one!"))
        elif label == "Wilddex":
            g.push(DexScene(g))
        elif label == "Achievements":
            from .achievements_scene import AchievementsScene
            g.push(AchievementsScene(g))
        elif label == "Trainer Card":
            g.push(TrainerCard(g))
        elif label == "Save":
            st.save()
            g.sfx("heal")
            g.push(Dialogue(g, "%s saved the game." % st.name))
        elif label == "Quit to Title":
            def ans(r):
                if r == 0:
                    from .title import Title
                    g.state = None
                    g.overworld = None
                    g.replace_all(Title(g))
            g.push(Dialogue(g, "Quit to the title screen? Unsaved progress will be lost.", choices=["Yes", "No"]), ans)
        else:
            self.close()

    def inside(self, pos):
        return self.rect.collidepoint(pos) or self.money_rect().collidepoint(pos)

    def money_rect(self):
        return pygame.Rect(self.rect.x, self.rect.bottom + 10, self.rect.w, 70)

    def draw(self, surf):
        super().draw(surf)
        st = self.game.state
        r = self.money_rect()
        panel(surf, r)
        text(surf, "$ %d" % st.money, (r.x + 20, r.y + 12), 28, TEXT, bold=True)
        text(surf, "Sigils: %d/8" % len(st.sigils), (r.x + 20, r.y + 40), 24, TEXT)


SIGILS = [("Volt Sigil", (242, 200, 40)), ("Leaf Sigil", (110, 196, 80)), ("Wave Sigil", (90, 140, 240)),
          ("Iron Sigil", (160, 170, 196)), ("Dune Sigil", (220, 170, 90)), ("Flame Sigil", (238, 120, 60)),
          ("Frost Sigil", (140, 220, 230)), ("Starlit Sigil", (200, 110, 230))]


def sigil_icon(surf, x, y, col, have, r=26):
    pygame.draw.circle(surf, col if have else (200, 200, 205), (x, y), r)
    pygame.draw.circle(surf, (50, 50, 70), (x, y), r, 3)
    if have:
        k = r * 0.55
        pygame.draw.polygon(surf, (255, 255, 255), [(x, y - k), (x + k * 0.75, y), (x, y + k), (x - k * 0.75, y)])
        pygame.draw.polygon(surf, tuple(max(0, c - 60) for c in col), [(x, y - k), (x + k * 0.75, y), (x, y + k),
                                                                       (x - k * 0.75, y)], 2)


class TrainerCard(Scene):
    def handle(self, event):
        if is_key(event, CONFIRM_KEYS) or is_key(event, CANCEL_KEYS):
            self.close()

    def tap(self, pos):
        self.close()

    def draw(self, surf):
        st = self.game.state
        draw_bg(surf, self.t, "Trainer Card")
        r = pygame.Rect(120, 110, 720, 420)
        panel(surf, r)
        img = pygame.transform.scale(sprites.person("player", "down"), (160, 160))
        surf.blit(img, (r.right - 210, r.y + 40))
        rows = [("Name", st.name), ("Money", "$ %d" % st.money),
                ("Wilddex", "Seen %d   Caught %d" % (len(st.seen), len(st.caught))),
                ("Play time", "%d:%02d" % (st.time // 3600, (st.time // 60) % 60))]
        for i, (k, v) in enumerate(rows):
            text(surf, k, (r.x + 40, r.y + 40 + i * 50), 32, (100, 100, 130), bold=True)
            text(surf, v, (r.x + 220, r.y + 40 + i * 50), 32)
        text(surf, "Warden Sigils", (r.x + 40, r.y + 236), 30, (100, 100, 130), bold=True)
        for i, (n, col) in enumerate(SIGILS):
            x = r.x + 80 + (i % 4) * 150
            y = r.y + 300 + (i // 4) * 84
            sigil_icon(surf, x, y, col, n in st.sigils, 24)
            text(surf, n.split()[0], (x, y + 38), 20, TEXT, center=True)
        text(surf, "Achievements: %d" % len(st.achievements), (r.right - 40, r.y + 236), 26, (100, 100, 130),
             right=True, bold=True)


# ---------------------------------------------------------------------------
class PartyScene(Scene):
    """modes: view, switch (battle), forced (battle, must pick), item (choose target)."""

    def __init__(self, game, mode="view", battle=None, title=None):
        super().__init__(game)
        self.mode = mode
        self.battle = battle
        self.sel = 0
        self.note = {"view": "Choose a Wildling.", "switch": "Switch to which Wildling?",
                     "forced": "Choose a Wildling to send out!", "item": "Use on which Wildling?"}[mode]
        self.swap_from = None
        self.title = title

    @property
    def party(self):
        return self.game.state.party

    def handle(self, event):
        n = len(self.party)
        if is_key(event, UP_KEYS):
            self.sel = (self.sel - 2) % n if n > 2 else (self.sel - 1) % n
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 2) % n if n > 2 else (self.sel + 1) % n
            self.game.sfx("move")
        elif is_key(event, LEFT_KEYS) or is_key(event, RIGHT_KEYS):
            self.sel = self.sel ^ 1 if (self.sel ^ 1) < n else self.sel
            self.game.sfx("move")
        elif is_key(event, CANCEL_KEYS):
            if self.swap_from is not None:
                self.swap_from = None
                self.note = "Choose a Wildling."
            elif self.mode != "forced":
                self.close(None)
        elif is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            self.pick()

    def pick(self):
        c = self.party[self.sel]
        g = self.game
        if self.mode == "view":
            if self.swap_from is not None:
                a, b = self.swap_from, self.sel
                self.party[a], self.party[b] = self.party[b], self.party[a]
                self.swap_from = None
                self.note = "Choose a Wildling."
                return

            def sub(r):
                if r == 0:
                    g.push(SummaryScene(g, self.party, self.sel))
                elif r == 1:
                    self.swap_from = self.sel
                    self.note = "Move %s where?" % c.name
            g.push(Menu(g, ["Summary", "Move", "Cancel"], pos=(SCREEN_W - 230, SCREEN_H - 240), width=200), sub)
        elif self.mode in ("switch", "forced"):
            if c.fainted:
                self.note = "%s has no energy left to battle!" % c.name
                return
            if self.battle and self.sel == self.battle.player.idx:
                self.note = "%s is already in battle!" % c.name
                return

            def sub(r):
                if r == 0:
                    self.close(self.sel)
                elif r == 1:
                    g.push(SummaryScene(g, self.party, self.sel))
            g.push(Menu(g, ["Send out", "Summary"] + (["Cancel"] if True else []),
                        pos=(SCREEN_W - 230, SCREEN_H - 240), width=200), sub)
        elif self.mode == "item":
            self.close(self.sel)

    @staticmethod
    def card(i):
        return pygame.Rect(30 + (i % 2) * 460, 90 + (i // 2) * 150, 440, 136)

    def tap(self, pos):
        for i in range(len(self.party)):
            if touch.hit(self.card(i), pos, 6):
                self.sel = i
                touch.press(self, touch.CONFIRM)
                return

    def draw(self, surf):
        draw_bg(surf, self.t, self.title or "Team")
        for i, c in enumerate(self.party):
            r = self.card(i)
            sel = i == self.sel
            fill = (255, 246, 214) if sel else (246, 246, 240)
            if c.fainted:
                fill = (236, 200, 200) if not sel else (250, 210, 200)
            border = (232, 92, 72) if sel else (58, 66, 96)
            if self.swap_from == i:
                border = (80, 150, 240)
            panel(surf, r, fill=fill, border=border)
            bob = int(math.sin(self.t * 8) * 3) if sel and not c.fainted else 0
            surf.blit(sprites.creature_icon(c.species, 92, max_f=4), (r.x + 8, r.y + 16 + bob))
            text(surf, c.name, (r.x + 110, r.y + 16), 32, TEXT, bold=True)
            text(surf, "Lv%d" % c.level, (r.right - 20, r.y + 18), 28, TEXT, right=True, bold=True)
            for k, t in enumerate(c.types):
                type_badge(surf, t, r.x + 110 + k * 82, r.y + 50, 76, 22)
            status_tag(surf, c, r.right - 76, r.y + 50)
            hp_bar(surf, r.x + 110, r.y + 88, 230, 14, c.hp / c.max_hp)
            text(surf, "%d/%d" % (c.hp, c.max_hp), (r.right - 20, r.y + 84), 26, TEXT, right=True)
        nb = pygame.Rect(30, SCREEN_H - 90, SCREEN_W - 60, 70)
        panel(surf, nb)
        text(surf, self.note, (nb.x + 24, nb.y + 22), 30)


class SummaryScene(Scene):
    def __init__(self, game, creatures, idx):
        super().__init__(game)
        self.cs = creatures
        self.idx = idx

    def handle(self, event):
        if is_key(event, CANCEL_KEYS) or is_key(event, CONFIRM_KEYS):
            self.close()
        elif is_key(event, UP_KEYS) or is_key(event, LEFT_KEYS):
            self.idx = (self.idx - 1) % len(self.cs)
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS) or is_key(event, RIGHT_KEYS):
            self.idx = (self.idx + 1) % len(self.cs)
            self.game.sfx("move")

    def tap(self, pos):
        self.close()

    def draw(self, surf):
        c = self.cs[self.idx]
        draw_bg(surf, self.t, "Summary")
        left = pygame.Rect(30, 90, 380, 520)
        panel(surf, left)
        pygame.draw.ellipse(surf, (220, 226, 240), (left.x + 60, left.y + 230, 260, 50))
        bob = int(math.sin(self.t * 3) * 4)
        surf.blit(sprites.creature_icon(c.species, 220, max_f=6, bottom=True), (left.x + 80, left.y + 36 + bob))
        text(surf, c.name, (left.x + 24, left.y + 300), 40, TEXT, bold=True)
        text(surf, "Lv %d" % c.level, (left.right - 24, left.y + 304), 34, TEXT, right=True, bold=True)
        if c.nickname:
            text(surf, c.species, (left.x + 24, left.y + 340), 26, (100, 100, 120))
        for k, t in enumerate(c.types):
            type_badge(surf, t, left.x + 24 + k * 100, left.y + 346, 92, 26)
        status_tag(surf, c, left.right - 80, left.y + 348)
        for i, line in enumerate(wrap(SPECIES[c.species]["dex"], font(26), left.w - 48)[:4]):
            text(surf, line, (left.x + 24, left.y + 392 + i * 28), 26, (70, 70, 90))
        right = pygame.Rect(430, 90, 500, 220)
        panel(surf, right)
        stats = [("HP", "%d / %d" % (c.hp, c.max_hp)), ("Attack", c.atk), ("Defense", c.defense), ("Speed", c.spd)]
        for i, (k, v) in enumerate(stats):
            text(surf, k, (right.x + 24, right.y + 20 + i * 38), 30, (100, 100, 130), bold=True)
            text(surf, str(v), (right.x + 220, right.y + 20 + i * 38), 30)
        text(surf, "XP to next level: %d" % c.xp_to_next(), (right.x + 24, right.y + 176), 26, (80, 110, 200))
        hint = evo_hint(c.species)
        if hint:
            text(surf, hint, (right.right - 24, right.y + 22), 22, (120, 120, 140), right=True)
        mv = pygame.Rect(430, 324, 500, 286)
        panel(surf, mv)
        for i, m in enumerate(c.moves):
            d = MOVES[m["name"]]
            y = mv.y + 22 + i * 64
            type_badge(surf, d["type"], mv.x + 20, y + 4, 86, 24)
            text(surf, m["name"], (mv.x + 122, y + 2), 30, TEXT, bold=True)
            text(surf, "PP %d/%d" % (m["pp"], d["pp"]), (mv.right - 20, y + 4), 26, TEXT, right=True)
            pw = "-" if not d["power"] else d["power"]
            text(surf, "Pow %s  %s" % (pw, d["desc"]), (mv.x + 122, y + 32), 20, (100, 100, 120))


# ---------------------------------------------------------------------------
def item_icon(surf, item, x, y):
    """Small icon for an item: orbs, bottles, crystals and key items."""
    it = ITEMS[item]
    k = it["kind"]
    if k == "orb":
        surf.blit(sprites.orb(it["color"], 28), (x - 4, y))
    elif k == "crystal":
        col = it["color"]
        pts = [(x + 10, y), (x + 20, y + 10), (x + 10, y + 28), (x, y + 10)]
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.polygon(surf, tuple(min(255, v + 70) for v in col), [(x + 10, y + 2), (x + 15, y + 10), (x + 10, y + 12), (x + 5, y + 10)])
        pygame.draw.polygon(surf, (50, 60, 80), pts, 2)
    elif k == "key":
        pygame.draw.rect(surf, (230, 200, 120), (x, y + 4, 22, 22), border_radius=4)
        pygame.draw.rect(surf, (120, 90, 50), (x, y + 4, 22, 22), 2, border_radius=4)
        pygame.draw.line(surf, (120, 90, 50), (x + 5, y + 12), (x + 17, y + 12), 2)
        pygame.draw.line(surf, (120, 90, 50), (x + 5, y + 18), (x + 14, y + 18), 2)
    else:
        col = {"revive": (240, 200, 80), "level": (250, 140, 190), "spray": (170, 200, 250),
               "cure": (250, 170, 90), "pp": (150, 130, 240)}.get(k, (120, 200, 160))
        pygame.draw.rect(surf, col, (x + 2, y + 6, 18, 22), border_radius=5)
        pygame.draw.rect(surf, (200, 200, 210), (x + 6, y + 1, 10, 6), border_radius=2)
        pygame.draw.rect(surf, (50, 60, 80), (x + 2, y + 6, 18, 22), 2, border_radius=5)


class BagScene(Scene):
    ROWS = 9
    LIST = pygame.Rect(30, 90, 520, 520)
    drag_step = 54

    def __init__(self, game, battle=None):
        super().__init__(game)
        self.battle = battle
        self.sel = 0
        self.top = 0
        self.note = None

    def items(self):
        bag = self.game.state.bag
        out = [i for i in ITEM_ORDER if bag.get(i, 0) > 0]
        if self.battle:
            out = [i for i in out if ITEMS[i]["kind"] in ("orb", "heal", "cure", "revive", "pp")]
        return out

    def handle(self, event):
        items = self.items()
        if is_key(event, CANCEL_KEYS):
            self.close(None)
            return
        if not items:
            return
        if is_key(event, UP_KEYS):
            self.sel = (self.sel - 1) % len(items)
            self.note = None
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 1) % len(items)
            self.note = None
            self.game.sfx("move")
        elif is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            self.use(items[min(self.sel, len(items) - 1)])

    def tap(self, pos):
        """Tap an item to read about it, tap it again to use it."""
        n = len(self.items())
        for row in range(self.ROWS):
            i = self.top + row
            if i < n and touch.hit((self.LIST.x, self.LIST.y + 14 + row * 54, self.LIST.w, 54), pos):
                if i == self.sel:
                    touch.press(self, touch.CONFIRM)
                else:
                    self.sel = i
                    self.note = None
                    self.game.sfx("move")
                return

    def drag_by(self, rows):
        n = len(self.items())
        if n > self.ROWS:
            self.top = max(0, min(n - self.ROWS, self.top + rows))
            self.sel = max(self.top, min(self.top + self.ROWS - 1, self.sel))
            self.note = None

    def _fix_sel(self):
        n = len(self.items())
        if self.sel >= n:
            self.sel = max(0, n - 1)

    def use(self, item):
        g = self.game
        st = g.state
        kind = ITEMS[item]["kind"]
        if kind == "orb":
            if self.battle:
                self.close((item, None))
            else:
                self.note = "Orbs can only be thrown during battles with wild Wildlings."
            return
        if kind == "spray":
            st.use_item(item)
            st.stats["spray_steps"] = st.stat("spray_steps") + ITEMS[item]["steps"]
            g.sfx("heal")
            self.note = "You sprayed the %s. Wild Wildlings will keep their distance for a while." % item
            self._fix_sel()
            return
        if kind == "key":
            if item in ("Region Map", "Skyglider"):
                from .worldmap import WorldMap
                g.push(WorldMap(g))
            return

        def target(idx):
            if idx is None:
                return
            c = st.party[idx]
            ok, why = items_logic.can_use(item, c)
            if not ok:
                self.note = why
                return
            if self.battle:
                self.close((item, idx))
                return
            st.use_item(item)
            if kind == "crystal":
                from ..data.species import evo_by_item
                new = evo_by_item(c.species, item)
                g.push(EvolveScene(g, c, new))
                self.note = None
            elif kind == "level":
                g.sfx("heal")
                from ..creature import xp_for_level
                events = c.gain_xp(max(0, xp_for_level(c.level + 1) - c.xp))
                self.note = "%s grew to level %d!" % (c.name, c.level)
                moves = [e[1] for e in events if e[0] == "learn"]
                new = c.evolve_target(st.phase)
                g.push(EvolveScene(g, c, new, moves_first=moves, intro=self.note))
            else:
                g.sfx("heal")
                self.note = items_logic.apply(item, c)
            self._fix_sel()
        g.push(PartyScene(g, mode="item", title="Use %s" % item), target)

    def draw(self, surf):
        draw_bg(surf, self.t, "Bag")
        items = self.items()
        lst = self.LIST.copy()
        panel(surf, lst)
        if not items:
            text(surf, "Your bag is empty.", (lst.x + 30, lst.y + 30), 30)
        if self.sel < self.top:
            self.top = self.sel
        elif self.sel >= self.top + self.ROWS:
            self.top = self.sel - self.ROWS + 1
        for row, i in enumerate(range(self.top, min(len(items), self.top + self.ROWS))):
            it = items[i]
            y = lst.y + 24 + row * 54
            item_icon(surf, it, lst.x + 48, y)
            text(surf, it, (lst.x + 90, y + 2), 30, TEXT, bold=(i == self.sel))
            if ITEMS[it]["kind"] != "key":
                text(surf, "x%d" % self.game.state.bag[it], (lst.right - 30, y + 2), 28, TEXT, right=True)
            if i == self.sel:
                cursor(surf, lst.x + 18, y + 14, self.t)
        if self.top > 0:
            pygame.draw.polygon(surf, HIGHLIGHT, [(lst.centerx - 10, lst.y + 12), (lst.centerx + 10, lst.y + 12), (lst.centerx, lst.y + 2)])
        if self.top + self.ROWS < len(items):
            pygame.draw.polygon(surf, HIGHLIGHT, [(lst.centerx - 10, lst.bottom - 12), (lst.centerx + 10, lst.bottom - 12), (lst.centerx, lst.bottom - 2)])
        info = pygame.Rect(570, 90, 360, 300)
        panel(surf, info)
        if items:
            it = items[min(self.sel, len(items) - 1)]
            text(surf, it, (info.x + 24, info.y + 22), 32, TEXT, bold=True)
            for i, line in enumerate(wrap(ITEMS[it]["desc"], font(26), info.w - 48)[:6]):
                text(surf, line, (info.x + 24, info.y + 68 + i * 30), 26)
            if ITEMS[it]["kind"] == "crystal":
                from ..data.species import CRYSTALS
                st = self.game.state
                who = [n for n in CRYSTALS.get(it, []) if n in st.seen]
                if who:
                    text(surf, "Works on: " + ", ".join(who), (info.x + 24, info.bottom - 80), 22, (90, 110, 170))
        text(surf, "$ %d" % self.game.state.money, (info.x + 24, info.bottom - 46), 30, TEXT, bold=True)
        if self.note:
            nb = pygame.Rect(570, 410, 360, 200)
            panel(surf, nb)
            for i, line in enumerate(wrap(self.note, font(28), nb.w - 40)[:5]):
                text(surf, line, (nb.x + 20, nb.y + 20 + i * 32), 28)


class EvolveScene(Scene):
    """Evolution outside of battle (crystals, tonics): flash, reveal, then learn new moves."""

    def __init__(self, game, creature, new, moves_first=(), intro=None):
        super().__init__(game)
        self.c = creature
        self.old = creature.species
        self.new = new
        self.queue = list(moves_first)
        self.msgs = []
        self.stage = "intro" if new else "moves"
        self.timer = 0.0
        self.line = intro or ("What? %s is evolving!" % creature.name if new else "")
        if new:
            game.sfx("evolve")
        self._next_move_if_needed()

    def _next_move_if_needed(self):
        if self.stage != "moves":
            return
        while self.queue:
            mv = self.queue.pop(0)
            if any(m["name"] == mv for m in self.c.moves):
                continue
            if len(self.c.moves) < 4:
                self.c.learn(mv)
                self.msgs.append("%s learned %s!" % (self.c.name, mv))
                continue

            def done(idx, mv=mv):
                if idx is None:
                    self.msgs.append("%s did not learn %s." % (self.c.name, mv))
                else:
                    old = self.c.moves[idx]["name"]
                    self.c.learn(mv, idx)
                    self.msgs.append("%s forgot %s and learned %s!" % (self.c.name, old, mv))
                self._next_move_if_needed()
            self.game.push(LearnMove(self.game, self.c, mv), done)
            return
        self.stage = "done"
        if self.msgs:
            self.line = self.msgs[-1]

    def update(self, dt):
        super().update(dt)
        if self.stage == "intro":
            self.timer += dt
            if self.timer > 4.0:
                st = self.game.state
                moves = self.c.evolve(self.new)
                st.seen.add(self.new)
                st.caught.add(self.new)
                st.bump("evolved")
                self.game.sfx("evolve")
                self.line = "Congratulations! %s evolved into %s!" % (SPECIES[self.old].get("name", self.old), self.new)
                self.queue = moves + self.queue
                self.stage = "reveal"

    def handle(self, event):
        if not is_key(event, CONFIRM_KEYS + CANCEL_KEYS):
            return
        if self.stage == "reveal":
            self.stage = "moves"
            self._next_move_if_needed()
        elif self.stage == "done":
            self.close(None)

    def tap(self, pos):
        touch.press(self, touch.CONFIRM)

    def draw(self, surf):
        surf.fill((24, 22, 40))
        t = self.timer
        cx, cy = SCREEN_W // 2, 280
        for i in range(14):
            a = self.t * 0.6 + i * math.tau / 14
            r = 160 + 20 * math.sin(self.t * 2 + i)
            pygame.draw.line(surf, (60, 56, 96), (cx, cy), (cx + math.cos(a) * r * 2, cy + math.sin(a) * r * 2), 6)
        if self.stage == "intro":
            # alternate silhouettes faster and faster
            speed = 2 + t * 3
            show_new = math.sin(t * speed * math.pi) > 0 and t > 1.0
            img = sprites.creature(self.new if show_new else self.old, 256, silhouette=t > 0.8)
        else:
            img = sprites.creature(self.c.species, 256)
        surf.blit(img, img.get_rect(center=(cx, cy)))
        if self.stage == "intro" and t > 3.4:
            a = int(255 * min(1.0, (t - 3.4) / 0.6))
            fl = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            fl.fill((255, 255, 255, a))
            surf.blit(fl, (0, 0))
        box = pygame.Rect(16, 494, SCREEN_W - 32, 132)
        panel(surf, box)
        line = self.line
        if self.stage == "moves" and self.msgs:
            line = self.msgs[-1]
        for i, l in enumerate(wrap(line, font(30), box.w - 48)[:3]):
            text(surf, l, (box.x + 24, box.y + 22 + i * 34), 30)


class Shop(Scene):
    def __init__(self, game, place=None):
        super().__init__(game)
        self.stock = shop_stock(len(game.state.sigils), place)
        self.sel = 0
        self.qty = None
        self.note = "Welcome! Pick an item."

    def handle(self, event):
        st = self.game.state
        n = len(self.stock) + 1
        if self.qty is not None:
            item = self.stock[self.sel]
            price = ITEMS[item]["price"]
            mx = max(1, min(99, st.money // price))
            if is_key(event, UP_KEYS) or is_key(event, RIGHT_KEYS):
                self.qty = self.qty % mx + 1
                self.game.sfx("move")
            elif is_key(event, DOWN_KEYS) or is_key(event, LEFT_KEYS):
                self.qty = (self.qty - 2) % mx + 1
                self.game.sfx("move")
            elif is_key(event, CANCEL_KEYS):
                self.qty = None
            elif is_key(event, CONFIRM_KEYS):
                cost = price * self.qty
                if cost > st.money:
                    self.note = "You don't have enough money."
                    self.game.sfx("bump")
                else:
                    st.money -= cost
                    st.add_item(item, self.qty)
                    st.bump("bought", self.qty)
                    self.game.sfx("catch")
                    self.note = "Here you go! %d %s." % (self.qty, item + ("s" if self.qty > 1 else ""))
                    if item == "Bond Orb" and self.qty >= 10:
                        st.add_item("Great Orb", 1)
                        self.note += " And a bonus Great Orb!"
                self.qty = None
            return
        if is_key(event, UP_KEYS):
            self.sel = (self.sel - 1) % n
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 1) % n
            self.game.sfx("move")
        elif is_key(event, CANCEL_KEYS):
            self.close()
        elif is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            if self.sel == len(self.stock):
                self.close()
            elif st.money < ITEMS[self.stock[self.sel]]["price"]:
                self.note = "You don't have enough money."
            else:
                self.qty = 1

    QTY = pygame.Rect(610, 404, 320, 112)
    QTY_BUTTONS = (("-", pygame.Rect(630, 466, 60, 38), pygame.K_DOWN),
                   ("+", pygame.Rect(700, 466, 60, 38), pygame.K_UP),
                   ("BUY", pygame.Rect(800, 466, 110, 38), pygame.K_z))

    def tap(self, pos):
        """Tap an item to read about it, tap it again to buy; then -, + and BUY."""
        if self.qty is not None:
            for label, r, key in self.QTY_BUTTONS:
                if touch.hit(r, pos, 4):
                    touch.press(self, key)
                    return
        for i in range(len(self.stock) + 1):
            if touch.hit((30, 90 + 16 + i * 48, 560, 48), pos):
                if self.qty is not None and i != self.sel:
                    self.qty = None
                if i == self.sel or i == len(self.stock):
                    self.sel = i
                    touch.press(self, touch.CONFIRM)
                else:
                    self.sel = i
                    self.game.sfx("move")
                return

    def draw(self, surf):
        st = self.game.state
        draw_bg(surf, self.t, "Shop")
        lst = pygame.Rect(30, 90, 560, 520)
        panel(surf, lst)
        for i, it in enumerate(self.stock + ["Leave"]):
            y = lst.y + 24 + i * 48
            text(surf, it, (lst.x + 60, y), 32, TEXT, bold=(i == self.sel))
            if it != "Leave":
                text(surf, "$ %d" % ITEMS[it]["price"], (lst.right - 30, y), 30, TEXT, right=True)
            if i == self.sel:
                cursor(surf, lst.x + 30, y + 12, self.t)
        info = pygame.Rect(610, 90, 320, 300)
        panel(surf, info)
        text(surf, "Money: $ %d" % st.money, (info.x + 20, info.y + 20), 30, TEXT, bold=True)
        if self.sel < len(self.stock):
            it = self.stock[self.sel]
            text(surf, "In bag: %d" % st.bag.get(it, 0), (info.x + 20, info.y + 60), 28)
            for i, line in enumerate(wrap(ITEMS[it]["desc"], font(26), info.w - 40)):
                text(surf, line, (info.x + 20, info.y + 110 + i * 30), 26)
        if self.qty is not None:
            q = self.QTY
            panel(surf, q, border=(232, 92, 72))
            it = self.stock[self.sel]
            text(surf, "x %d" % self.qty, (q.x + 26, q.y + 12), 40, TEXT, bold=True)
            text(surf, "$ %d" % (self.qty * ITEMS[it]["price"]), (q.right - 26, q.y + 18), 32, TEXT, right=True)
            for label, r, key in self.QTY_BUTTONS:
                buy = label == "BUY"
                pygame.draw.rect(surf, (232, 92, 72) if buy else (236, 238, 246), r, border_radius=9)
                pygame.draw.rect(surf, (58, 66, 96), r, 2, border_radius=9)
                text(surf, label, r.center, 26 if buy else 32, (255, 255, 255) if buy else TEXT, center=True,
                     bold=True)
        nb = pygame.Rect(610, 530, 320, 80)
        panel(surf, nb)
        for i, line in enumerate(wrap(self.note, font(24), nb.w - 30)[:2]):
            text(surf, line, (nb.x + 16, nb.y + 14 + i * 26), 24)


class BoxScene(Scene):
    """Your team on the left, the Box as a grid, and a preview of the selected Wildling.
    Z opens Summary / Withdraw / Deposit for it, so stored Wildlings can be inspected in place."""
    COLS, ROWS = 5, 5

    def __init__(self, game):
        super().__init__(game)
        self.col = 1 if game.state.box else 0
        self.sel = [0, 0]
        self.scroll = 0
        self.note = "Tap a Wildling, then tap it again for Summary or to move it.   B: close"

    def lists(self):
        st = self.game.state
        return [st.party, st.box]

    def current(self):
        lst = self.lists()[self.col]
        if not lst:
            return None
        return lst[min(self.sel[self.col], len(lst) - 1)]

    def handle(self, event):
        lst = self.lists()[self.col]
        n = len(lst)
        if is_key(event, CANCEL_KEYS):
            self.close()
            return
        moved = False
        if self.col == 0:
            if is_key(event, UP_KEYS) and n:
                self.sel[0] = (self.sel[0] - 1) % n
                moved = True
            elif is_key(event, DOWN_KEYS) and n:
                self.sel[0] = (self.sel[0] + 1) % n
                moved = True
            elif is_key(event, RIGHT_KEYS):
                self.col = 1
                moved = True
        else:
            i = min(self.sel[1], max(0, n - 1))
            if is_key(event, LEFT_KEYS):
                if n == 0 or i % self.COLS == 0:
                    self.col = 0
                else:
                    self.sel[1] = i - 1
                moved = True
            elif is_key(event, RIGHT_KEYS) and i + 1 < n and (i + 1) % self.COLS:
                self.sel[1] = i + 1
                moved = True
            elif is_key(event, UP_KEYS) and i - self.COLS >= 0:
                self.sel[1] = i - self.COLS
                moved = True
            elif is_key(event, DOWN_KEYS):
                if i + self.COLS < n:
                    self.sel[1] = i + self.COLS
                    moved = True
                elif i // self.COLS < (n - 1) // self.COLS:
                    self.sel[1] = n - 1
                    moved = True
        if moved:
            self.game.sfx("move")
        row = self.sel[1] // self.COLS
        if row < self.scroll:
            self.scroll = row
        elif row >= self.scroll + self.ROWS:
            self.scroll = row - self.ROWS + 1
        if is_key(event, CONFIRM_KEYS) and lst:
            self.game.sfx("blip")
            self.actions()

    TEAM = pygame.Rect(20, 84, 300, 444)
    GRID = pygame.Rect(334, 84, 362, 444)
    drag_step = 76

    def cell(self, k):
        """Box grid slot k on screen (counted from the first row shown)."""
        return pygame.Rect(self.GRID.x + 14 + (k % self.COLS) * 68, self.GRID.y + 50 + (k // self.COLS) * 76, 64, 70)

    def tap(self, pos):
        """Tap a Wildling to look at it, tap it again for Summary / Withdraw / Deposit."""
        st = self.game.state
        hit_col = hit_i = None
        for i in range(len(st.party)):
            if touch.hit((self.TEAM.x + 10, self.TEAM.y + 44 + i * 64, self.TEAM.w - 20, 60), pos):
                hit_col, hit_i = 0, i
        start = self.scroll * self.COLS
        for k in range(min(self.COLS * self.ROWS, len(st.box) - start)):
            if touch.hit(self.cell(k), pos, 2):
                hit_col, hit_i = 1, start + k
        if hit_col is None:
            return
        if hit_col == self.col and hit_i == self.sel[self.col]:
            self.game.sfx("blip")
            self.actions()
        else:
            self.col = hit_col
            self.sel[hit_col] = hit_i
            self.game.sfx("move")

    def drag_by(self, rows):
        n = len(self.game.state.box)
        total = (n + self.COLS - 1) // self.COLS
        if total <= self.ROWS:
            return
        self.scroll = max(0, min(total - self.ROWS, self.scroll + rows))
        row = self.sel[1] // self.COLS
        row = max(self.scroll, min(self.scroll + self.ROWS - 1, row))
        self.sel[1] = min(n - 1, row * self.COLS + self.sel[1] % self.COLS)

    def actions(self):
        g = self.game
        lst = self.lists()[self.col]
        i = min(self.sel[self.col], len(lst) - 1)
        c = lst[i]
        opts = ["Summary", "Deposit" if self.col == 0 else "Withdraw", "Cancel"]

        def pick(r):
            if r == 0:
                g.push(SummaryScene(g, lst, i))
            elif r == 1:
                self.transfer(i)

        g.push(Menu(g, opts, pos=(SCREEN_W - 262, 330), width=230, title=c.name), pick)

    def transfer(self, i):
        st = self.game.state
        lst = self.lists()[self.col]
        c = lst[i]
        if self.col == 0:
            if len(st.party) <= 1:
                self.note = "You can't deposit your last Wildling!"
                self.game.sfx("bump")
                return
            st.party.pop(i)
            c.heal_full()
            st.box.append(c)
            self.note = "%s was sent to the Box." % c.name
        else:
            if len(st.party) >= MAX_PARTY:
                self.note = "Your team is full! Deposit a Wildling first."
                self.game.sfx("bump")
                return
            st.box.pop(i)
            st.party.append(c)
            self.note = "%s joined your team." % c.name
        self.game.sfx("blip")
        for k in (0, 1):
            n = len(self.lists()[k])
            self.sel[k] = min(self.sel[k], max(0, n - 1))

    def draw(self, surf):
        st = self.game.state
        draw_bg(surf, self.t, "Storage Box")
        # team
        tr = self.TEAM.copy()
        panel(surf, tr, border=(232, 92, 72) if self.col == 0 else (58, 66, 96))
        text(surf, "Team (%d/%d)" % (len(st.party), MAX_PARTY), (tr.x + 18, tr.y + 12), 26, (90, 96, 130), bold=True)
        for i, c in enumerate(st.party):
            y = tr.y + 48 + i * 64
            on = self.col == 0 and i == self.sel[0]
            if on:
                pygame.draw.rect(surf, (255, 236, 200), (tr.x + 10, y - 4, tr.w - 20, 60), border_radius=8)
            surf.blit(sprites.creature_icon(c.species, 52), (tr.x + 16, y - 2))
            text(surf, c.name, (tr.x + 78, y + 2), 24, TEXT, bold=on)
            text(surf, "Lv%d" % c.level, (tr.right - 16, y + 2), 22, TEXT, right=True)
            hp_bar(surf, tr.x + 80, y + 34, tr.w - 110, 8, c.hp / max(1, c.max_hp))
        # box grid
        br = self.GRID.copy()
        panel(surf, br, border=(232, 92, 72) if self.col == 1 else (58, 66, 96))
        text(surf, "Box (%d)" % len(st.box), (br.x + 18, br.y + 12), 26, (90, 96, 130), bold=True)
        if not st.box:
            text(surf, "The Box is empty.", (br.centerx, br.centery), 24, (120, 120, 140), center=True)
        start = self.scroll * self.COLS
        for k, c in enumerate(st.box[start:start + self.COLS * self.ROWS]):
            i = start + k
            cx, cy = self.cell(k).topleft
            on = self.col == 1 and i == self.sel[1]
            pygame.draw.rect(surf, (255, 236, 200) if on else (232, 236, 246), (cx, cy, 64, 70), border_radius=10)
            if on:
                pygame.draw.rect(surf, (232, 92, 72), (cx, cy, 64, 70), 3, border_radius=10)
            surf.blit(sprites.creature_icon(c.species, 52), (cx + 6, cy + 4))
            text(surf, "%d" % c.level, (cx + 60, cy + 50), 18, (90, 96, 130), right=True, bold=True)
        rows = (len(st.box) + self.COLS - 1) // self.COLS
        if rows > self.ROWS:
            h = br.h - 70
            bar_h = max(30, h * self.ROWS // rows)
            y0 = br.y + 50 + (h - bar_h) * self.scroll // max(1, rows - self.ROWS)
            pygame.draw.rect(surf, (200, 204, 220), (br.right - 12, br.y + 50, 6, h), border_radius=3)
            pygame.draw.rect(surf, (120, 126, 160), (br.right - 12, y0, 6, bar_h), border_radius=3)
        # preview
        pr = pygame.Rect(710, 84, 230, 444)
        panel(surf, pr)
        c = self.current()
        if c:
            bob = int(math.sin(self.t * 3) * 3)
            pygame.draw.ellipse(surf, (220, 226, 240), (pr.x + 45, pr.y + 140, 140, 26))
            surf.blit(sprites.creature_icon(c.species, 128, max_f=5, bottom=True), (pr.x + 51, pr.y + 22 + bob))
            text(surf, c.name, (pr.x + 16, pr.y + 172), 26, TEXT, bold=True)
            text(surf, "Lv %d" % c.level, (pr.right - 16, pr.y + 174), 22, TEXT, right=True, bold=True)
            for k, t in enumerate(c.types):
                type_badge(surf, t, pr.x + 16 + k * 104, pr.y + 206, 98, 24)
            hp_bar(surf, pr.x + 16, pr.y + 242, pr.w - 32, 10, c.hp / max(1, c.max_hp))
            text(surf, "HP %d/%d" % (c.hp, c.max_hp), (pr.x + 16, pr.y + 256), 20, (90, 96, 130))
            status_tag(surf, c, pr.right - 72, pr.y + 256)
            for k, m in enumerate(c.moves):
                d = MOVES[m["name"]]
                y = pr.y + 292 + k * 34
                pygame.draw.circle(surf, TYPE_COLORS[d["type"]], (pr.x + 24, y + 11), 7)
                text(surf, m["name"], (pr.x + 38, y), 22, TEXT)
            text(surf, "Tap again: Summary", (pr.centerx, pr.bottom - 24), 20, (80, 110, 200), center=True, bold=True)
        nb = pygame.Rect(20, 546, SCREEN_W - 40, 70)
        panel(surf, nb)
        text(surf, self.note, (nb.x + 24, nb.y + 22), 26)


class DexScene(Scene):
    drag_step = 49

    def __init__(self, game):
        super().__init__(game)
        self.order = dex_order()
        self.sel = 0

    def first_row(self):
        return max(0, min(self.sel - 4, len(self.order) - 10))

    def tap(self, pos):
        start = self.first_row()
        for j in range(min(10, len(self.order) - start)):
            if touch.hit((30, 90 + 18 + j * 49, 380, 49), pos):
                self.sel = start + j
                self.game.sfx("move")
                return

    def drag_by(self, rows):
        self.sel = max(0, min(len(self.order) - 1, self.sel + rows))

    def handle(self, event):
        if is_key(event, CANCEL_KEYS) or is_key(event, CONFIRM_KEYS):
            self.close()
        elif is_key(event, UP_KEYS):
            self.sel = (self.sel - 1) % len(self.order)
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 1) % len(self.order)
        elif is_key(event, LEFT_KEYS):
            self.sel = max(0, self.sel - 9)
        elif is_key(event, RIGHT_KEYS):
            self.sel = min(len(self.order) - 1, self.sel + 9)

    def draw(self, surf):
        st = self.game.state
        draw_bg(surf, self.t, "Wilddex")
        text(surf, "Seen %d  Caught %d / %d" % (len(st.seen), len(st.caught), len(self.order)),
             (SCREEN_W - 30, 30), 30, TEXT_LIGHT, right=True, bold=True)
        lst = pygame.Rect(30, 90, 380, 520)
        panel(surf, lst)
        start = self.first_row()
        for j, sp in enumerate(self.order[start:start + 10]):
            i = start + j
            y = lst.y + 18 + j * 49
            name = sp if sp in st.seen else "-----"
            text(surf, "%03d" % SPECIES[sp]["num"], (lst.x + 50, y + 6), 28, (110, 110, 130))
            text(surf, name, (lst.x + 120, y + 6), 30, TEXT, bold=(i == self.sel))
            if sp in st.caught:
                surf.blit(sprites.orb((60, 200, 190), 20), (lst.right - 44, y + 6))
            if i == self.sel:
                cursor(surf, lst.x + 18, y + 18, self.t)
        sp = self.order[self.sel]
        r = pygame.Rect(430, 90, 500, 520)
        panel(surf, r)
        if sp in st.seen:
            img = sprites.creature(sp, 256, silhouette=sp not in st.caught)
            surf.blit(img, (r.x + 122, r.y + 10))
            text(surf, sp, (r.x + 30, r.y + 280), 40, TEXT, bold=True)
            for k, t in enumerate(SPECIES[sp]["types"]):
                type_badge(surf, t, r.x + 30 + k * 100, r.y + 330, 92, 26)
            if sp in st.caught:
                for i, line in enumerate(wrap(SPECIES[sp]["dex"], font(28), r.w - 60)):
                    text(surf, line, (r.x + 30, r.y + 380 + i * 32), 28)
            else:
                text(surf, "Catch it to learn more.", (r.x + 30, r.y + 380), 28, (120, 120, 140))
        else:
            text(surf, "???", r.center, 60, (170, 170, 180), center=True, bold=True)


# ---------------------------------------------------------------------------
class StarterSelect(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.sel = 0

    def handle(self, event):
        if is_key(event, LEFT_KEYS):
            self.sel = (self.sel - 1) % 3
            self.game.sfx("move")
        elif is_key(event, RIGHT_KEYS):
            self.sel = (self.sel + 1) % 3
            self.game.sfx("move")
        elif is_key(event, CONFIRM_KEYS):
            sp = STARTERS[self.sel]
            self.game.sfx("blip")

            def ans(r):
                if r == 0:
                    self.close(sp)
            t = SPECIES[sp]["types"][0]
            self.game.push(Dialogue(self.game, "So you want %s, the %s type Wildling?" % (sp, t),
                                    "Prof. Hawthorne", choices=["Yes", "No"]), ans)

    def tap(self, pos):
        """Tap a Wildling to meet it, tap it again to choose it."""
        for i in range(3):
            if touch.hit((170 + i * 310 - 140, 110, 280, 330), pos):
                if i == self.sel:
                    touch.press(self, touch.CONFIRM)
                else:
                    self.sel = i
                    self.game.sfx("move")
                return

    def draw(self, surf):
        draw_bg(surf, self.t, "Choose your partner")
        for i, sp in enumerate(STARTERS):
            x = 170 + i * 310
            r = pygame.Rect(x - 140, 110, 280, 330)
            sel = i == self.sel
            panel(surf, r, fill=(255, 246, 214) if sel else (240, 240, 236),
                  border=(232, 92, 72) if sel else (58, 66, 96))
            bob = int(math.sin(self.t * 6) * 6) if sel else 0
            pygame.draw.ellipse(surf, (210, 214, 226), (x - 90, 330, 180, 40))
            surf.blit(sprites.creature(sp, 224), (x - 112, 130 + bob))
            text(surf, sp, (x, 390), 36, TEXT, center=True, bold=True)
            type_badge(surf, SPECIES[sp]["types"][0], x - 46, 410, 92, 24)
        sp = STARTERS[self.sel]
        nb = pygame.Rect(30, 470, SCREEN_W - 60, 140)
        panel(surf, nb)
        for i, line in enumerate(wrap(SPECIES[sp]["dex"], font(30), nb.w - 60)):
            text(surf, line, (nb.x + 30, nb.y + 24 + i * 34), 30)
        text(surf, "Tap a Wildling to meet it, tap it again to choose it.", (nb.x + 30, nb.bottom - 40), 24,
             (110, 110, 130))


class LearnMove(Scene):
    """A Wildling wants a fifth move: compare every known move with the new one before choosing."""
    opaque = False

    def __init__(self, game, creature, move):
        super().__init__(game)
        self.c = creature
        self.move = move
        self.stage = "ask"
        self.sel = 0

    def handle(self, event):
        if self.stage == "ask":
            if is_key(event, UP_KEYS) or is_key(event, DOWN_KEYS):
                self.sel ^= 1
                self.game.sfx("move")
            elif is_key(event, CONFIRM_KEYS):
                self.game.sfx("blip")
                if self.sel == 0:
                    self.stage = "pick"
                    self.sel = 0
                else:
                    self.close(None)
            elif is_key(event, CANCEL_KEYS):
                self.close(None)
        else:
            n = len(self.c.moves) + 1
            if is_key(event, UP_KEYS):
                self.sel = (self.sel - 1) % n
                self.game.sfx("move")
            elif is_key(event, DOWN_KEYS):
                self.sel = (self.sel + 1) % n
                self.game.sfx("move")
            elif is_key(event, CANCEL_KEYS):
                self.close(None)
            elif is_key(event, CONFIRM_KEYS):
                self.game.sfx("blip")
                self.close(None if self.sel == len(self.c.moves) else self.sel)

    def tap(self, pos):
        if self.stage == "ask":
            for i in range(2):
                if touch.hit((SCREEN_W - 16 - 180, 494 + 22 + i * 44, 170, 44), pos, 4):
                    self.sel = i
                    touch.press(self, touch.CONFIRM)
                    return
            return
        y = 20 + 64 + 30 + 56
        for i in range(len(self.c.moves) + 1):
            if touch.hit((40 + 14, y + i * 48 - 6, SCREEN_W - 80 - 28, 44), pos, 2):
                if i == self.sel:
                    touch.press(self, touch.CONFIRM)
                else:
                    self.sel = i
                    self.game.sfx("move")
                return

    @staticmethod
    def _effects(d):
        out = []
        if d.get("status"):
            out.append("%d%% %s" % (d["status"][1], {"burn": "burn", "poison": "poison", "para": "paralysis",
                                                    "sleep": "sleep", "chill": "chill"}.get(d["status"][0],
                                                                                           d["status"][0])))
        if d.get("heal"):
            out.append("heals")
        if d.get("drain"):
            out.append("drains HP")
        if d.get("priority"):
            out.append("strikes first")
        if d.get("recoil"):
            out.append("recoil")
        if d.get("weather"):
            out.append("calls %s" % d["weather"])
        names = {"atk": "Attack", "def": "Defense", "spd": "Speed", "acc": "Accuracy", "eva": "Evasion"}
        for key, who in (("self_stat", "user"), ("foe_stat", "foe")):
            for stat, n in (d.get(key) or {}).items():
                out.append("%s %s %s%d" % (who, names.get(stat, stat), "+" if n > 0 else "-", abs(n)))
        if d.get("crit"):
            out.append("high critical ratio")
        if d.get("boost"):
            out.append("stronger in " + "/".join(sorted(d["boost"])))
        return ", ".join(out)

    def draw_row(self, surf, r, y, name, on, new=False):
        d = MOVES[name]
        if on:
            pygame.draw.rect(surf, (255, 236, 200), (r.x + 14, y - 6, r.w - 28, 44), border_radius=8)
        if new:
            pygame.draw.rect(surf, (226, 246, 226), (r.x + 14, y - 6, r.w - 28, 44), border_radius=8)
            pygame.draw.rect(surf, (90, 180, 100), (r.x + 14, y - 6, r.w - 28, 44), 2, border_radius=8)
        type_badge(surf, d["type"], r.x + 26, y + 2, 86, 24)
        text(surf, name, (r.x + 126, y + 2), 26, TEXT, bold=on or new)
        stab = d["type"] in self.c.types and d["power"]
        text(surf, str(d["power"] or "-") + ("*" if stab else ""), (r.x + 420, y + 2), 26, TEXT)
        text(surf, "-" if d["acc"] is None else "%d" % d["acc"], (r.x + 500, y + 2), 26, TEXT)
        text(surf, str(d["pp"]), (r.x + 580, y + 2), 26, TEXT)
        if new:
            text(surf, "NEW", (r.right - 30, y + 4), 22, (60, 150, 70), right=True, bold=True)

    def draw(self, surf):
        box = pygame.Rect(16, 494, SCREEN_W - 32, 132)
        if self.stage == "ask":
            panel(surf, box)
            lines = wrap("%s wants to learn %s, but already knows 4 moves. Compare them and forget one?"
                         % (self.c.name, self.move), font(30), box.w - 260)
            for i, l in enumerate(lines[:3]):
                text(surf, l, (box.x + 24, box.y + 20 + i * 34), 30)
            for i, o in enumerate(["Yes", "No"]):
                text(surf, o, (box.right - 140, box.y + 30 + i * 44), 32, TEXT, bold=True)
                if i == self.sel:
                    cursor(surf, box.right - 166, box.y + 42 + i * 44, self.t)
            return
        r = pygame.Rect(40, 20, SCREEN_W - 80, 600)
        panel(surf, r)
        text(surf, "%s wants to learn %s" % (self.c.name, self.move), (r.x + 26, r.y + 16), 30, (90, 96, 130),
             bold=True)
        for k, t in enumerate(self.c.types):
            type_badge(surf, t, r.right - 220 + k * 100, r.y + 20, 92, 24)
        hy = r.y + 64
        for label, x in (("Move", 126), ("Power", 420), ("Acc", 500), ("PP", 580)):
            text(surf, label, (r.x + x, hy), 20, (120, 120, 140), bold=True)
        y = hy + 30
        self.draw_row(surf, r, y, self.move, False, new=True)
        y += 56
        for i, m in enumerate(self.c.moves):
            self.draw_row(surf, r, y + i * 48, m["name"], i == self.sel)
            if i == self.sel:
                cursor(surf, r.x + 8, y + i * 48 + 14, self.t)
        ky = y + len(self.c.moves) * 48
        keep = "Keep all moves (don't learn %s)" % self.move
        if self.sel == len(self.c.moves):
            pygame.draw.rect(surf, (255, 236, 200), (r.x + 14, ky - 6, r.w - 28, 40), border_radius=8)
            cursor(surf, r.x + 8, ky + 12, self.t)
        text(surf, keep, (r.x + 126, ky), 24, TEXT, bold=self.sel == len(self.c.moves))
        # side-by-side comparison
        cr = pygame.Rect(r.x + 20, ky + 48, r.w - 40, r.bottom - ky - 66)
        pygame.draw.rect(surf, (238, 240, 248), cr, border_radius=10)
        new = MOVES[self.move]
        half = cr.w // 2
        cols = [("LEARN", self.move, new, (60, 150, 70))]
        if self.sel < len(self.c.moves):
            old_name = self.c.moves[self.sel]["name"]
            cols.insert(0, ("FORGET", old_name, MOVES[old_name], (200, 80, 60)))
        for k, (tag, name, d, col) in enumerate(cols):
            x = cr.x + 16 + k * half
            text(surf, "%s  %s" % (tag, name), (x, cr.y + 10), 22, col, bold=True)
            lines = wrap(d["desc"], font(19), half - 30)
            for j, line in enumerate(lines[:2]):
                text(surf, line, (x, cr.y + 38 + j * 22), 19, TEXT)
            eff = self._effects(d)
            if eff:
                text(surf, "Effect: " + eff, (x, cr.y + 84), 18, (110, 110, 130))
        if self.sel < len(self.c.moves):
            od = MOVES[self.c.moves[self.sel]["name"]]
            diff = (new["power"] or 0) - (od["power"] or 0)
            msg = "Power %s" % ("%+d" % diff if diff else "same")
            colr = (60, 150, 70) if diff > 0 else ((200, 80, 60) if diff < 0 else (110, 110, 130))
            text(surf, msg, (cr.centerx, cr.bottom - 24), 20, colr, center=True, bold=True)
        text(surf, "* same type as %s: extra power" % self.c.name, (r.right - 24, r.bottom - 30), 18,
             (120, 120, 140), right=True)


class Credits(Scene):
    toast_ok = False
    LINES = [
        "WILDLINGS", "Shards of Rivalry", "",
        "The Umbral Shard is broken.", "Vesper has fled into the night,", "and Rook is himself again.", "",
        "Four Wardens. Dozens of Wildlings.", "One rivalry that made you both stronger.", "",
        "~ Starring ~", "{player}", "Rook", "Prof. Hawthorne", "Warden Ivy", "Captain Marlow", "Warden Pyra",
        "Warden Glacia", "and Vesper of the Eclipse Circle", "", "~ And your Wildlings ~", "@party", "",
        "Thank you for playing!", "", "Your journey isn't over:", "Skyreach Summit now lies open...", "",
        "THE END?",
    ]

    def __init__(self, game):
        super().__init__(game)
        self.y = SCREEN_H + 20

    def handle(self, event):
        if is_key(event, CONFIRM_KEYS) and self.done():
            self.close()

    def tap(self, pos):
        touch.press(self, touch.CONFIRM)

    def total_h(self):
        n = len(self.LINES) + len(self.game.state.party) * 3
        return n * 46

    def done(self):
        return self.y + self.total_h() < SCREEN_H // 2

    def update(self, dt):
        super().update(dt)
        keys = touch.pressed()
        fast = keys[pygame.K_z] or keys[pygame.K_SPACE]
        if not self.done():
            self.y -= dt * (55 if not fast else 220)

    def draw(self, surf):
        surf.fill((14, 12, 30))
        for i in range(60):
            x = (i * 157) % SCREEN_W
            yy = (i * 97 + int(self.t * 10)) % SCREEN_H
            surf.set_at((x, yy), (200, 200, 255))
        y = self.y
        for line in self.LINES:
            if line == "@party":
                for c in self.game.state.party:
                    img = sprites.creature(c.species, 96)
                    surf.blit(img, img.get_rect(center=(SCREEN_W // 2, int(y) + 40)))
                    text(surf, "%s  Lv%d" % (c.name, c.level), (SCREEN_W // 2, int(y) + 100), 28, TEXT_LIGHT,
                         center=True)
                    y += 138
                continue
            big = line in ("WILDLINGS", "THE END?")
            text(surf, self.game.fmt(line), (SCREEN_W // 2, int(y)), 56 if big else 32,
                 HIGHLIGHT if big or line.startswith("~") else TEXT_LIGHT, center=True, bold=big)
            y += 46
        if self.done():
            text(surf, "Tap to continue", (SCREEN_W // 2, SCREEN_H - 40), 28, (180, 180, 200), center=True)
