"""Menu screens: pause, party, summary, bag, shop, storage box, dex, starter pick, move learning, credits."""
import math

import pygame

from .. import sprites, items_logic
from ..creature import STATUS_LABEL
from ..data.items import ITEMS, ITEM_ORDER, shop_stock
from ..data.moves import MOVES
from ..data.species import SPECIES, STARTERS, dex_order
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
        self.labels = ["Team", "Bag", "Wilddex", "Trainer Card", "Save", "Quit to Title", "Close"]
        super().__init__(game, self.labels, pos=(SCREEN_W - 260, 20), width=240)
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
        elif label == "Wilddex":
            g.push(DexScene(g))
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

    def draw(self, surf):
        super().draw(surf)
        st = self.game.state
        r = pygame.Rect(self.rect.x, self.rect.bottom + 10, self.rect.w, 70)
        panel(surf, r)
        text(surf, "$ %d" % st.money, (r.x + 20, r.y + 12), 28, TEXT, bold=True)
        text(surf, "Sigils: %d/4" % len(st.sigils), (r.x + 20, r.y + 40), 24, TEXT)


class TrainerCard(Scene):
    def handle(self, event):
        if is_key(event, CONFIRM_KEYS) or is_key(event, CANCEL_KEYS):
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
        text(surf, "Warden Sigils", (r.x + 40, r.y + 270), 32, (100, 100, 130), bold=True)
        names = ["Leaf Sigil", "Wave Sigil", "Flame Sigil", "Frost Sigil"]
        cols = [(110, 196, 80), (90, 140, 240), (238, 120, 60), (140, 220, 230)]
        for i, n in enumerate(names):
            x = r.x + 80 + i * 160
            y = r.y + 340
            have = n in st.sigils
            pygame.draw.circle(surf, cols[i] if have else (200, 200, 205), (x, y), 30)
            pygame.draw.circle(surf, (50, 50, 70), (x, y), 30, 3)
            if have:
                pygame.draw.polygon(surf, (255, 255, 255), [(x, y - 16), (x + 12, y), (x, y + 16), (x - 12, y)])
            text(surf, n.split()[0], (x, y + 46), 22, TEXT, center=True)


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

    def draw(self, surf):
        draw_bg(surf, self.t, self.title or "Team")
        for i, c in enumerate(self.party):
            x = 30 + (i % 2) * 460
            y = 90 + (i // 2) * 150
            r = pygame.Rect(x, y, 440, 136)
            sel = i == self.sel
            fill = (255, 246, 214) if sel else (246, 246, 240)
            if c.fainted:
                fill = (236, 200, 200) if not sel else (250, 210, 200)
            border = (232, 92, 72) if sel else (58, 66, 96)
            if self.swap_from == i:
                border = (80, 150, 240)
            panel(surf, r, fill=fill, border=border)
            bob = int(math.sin(self.t * 8) * 3) if sel and not c.fainted else 0
            surf.blit(sprites.creature(c.species, 96), (r.x + 6, r.y + 14 + bob))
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

    def draw(self, surf):
        c = self.cs[self.idx]
        draw_bg(surf, self.t, "Summary")
        left = pygame.Rect(30, 90, 380, 520)
        panel(surf, left)
        pygame.draw.ellipse(surf, (220, 226, 240), (left.x + 60, left.y + 230, 260, 50))
        bob = int(math.sin(self.t * 3) * 4)
        surf.blit(sprites.creature(c.species, 256), (left.x + 62, left.y + 20 + bob))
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
        evo = SPECIES[c.species]["evo"]
        if evo:
            text(surf, "Evolves at Lv %d" % evo[0], (right.right - 24, right.y + 22), 24, (120, 120, 140), right=True)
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
class BagScene(Scene):
    def __init__(self, game, battle=None):
        super().__init__(game)
        self.battle = battle
        self.sel = 0
        self.note = None

    def items(self):
        bag = self.game.state.bag
        return [i for i in ITEM_ORDER if bag.get(i, 0) > 0]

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
            else:
                st.use_item(item)
                g.sfx("heal")
                self.note = items_logic.apply(item, c)
                if self.sel >= len(self.items()):
                    self.sel = max(0, len(self.items()) - 1)
        g.push(PartyScene(g, mode="item", title="Use %s" % item), target)

    def draw(self, surf):
        draw_bg(surf, self.t, "Bag")
        items = self.items()
        lst = pygame.Rect(30, 90, 520, 520)
        panel(surf, lst)
        if not items:
            text(surf, "Your bag is empty.", (lst.x + 30, lst.y + 30), 30)
        for i, it in enumerate(items):
            y = lst.y + 24 + i * 52
            if ITEMS[it]["kind"] == "orb":
                surf.blit(sprites.orb(ITEMS[it]["color"], 28), (lst.x + 44, y))
            else:
                pygame.draw.rect(surf, (120, 200, 160) if ITEMS[it]["kind"] != "revive" else (240, 200, 80),
                                 (lst.x + 48, y + 2, 20, 26), border_radius=5)
                pygame.draw.rect(surf, (50, 60, 80), (lst.x + 48, y + 2, 20, 26), 2, border_radius=5)
            text(surf, it, (lst.x + 90, y + 2), 32, TEXT, bold=(i == self.sel))
            text(surf, "x%d" % self.game.state.bag[it], (lst.right - 30, y + 2), 30, TEXT, right=True)
            if i == self.sel:
                cursor(surf, lst.x + 18, y + 14, self.t)
        info = pygame.Rect(570, 90, 360, 300)
        panel(surf, info)
        if items:
            it = items[min(self.sel, len(items) - 1)]
            text(surf, it, (info.x + 24, info.y + 22), 34, TEXT, bold=True)
            for i, line in enumerate(wrap(ITEMS[it]["desc"], font(28), info.w - 48)):
                text(surf, line, (info.x + 24, info.y + 72 + i * 32), 28)
        text(surf, "$ %d" % self.game.state.money, (info.x + 24, info.bottom - 46), 30, TEXT, bold=True)
        if self.note:
            nb = pygame.Rect(570, 410, 360, 200)
            panel(surf, nb)
            for i, line in enumerate(wrap(self.note, font(28), nb.w - 40)[:5]):
                text(surf, line, (nb.x + 20, nb.y + 20 + i * 32), 28)


class Shop(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.stock = shop_stock(len(game.state.sigils))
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
            q = pygame.Rect(610, 410, 320, 100)
            panel(surf, q, border=(232, 92, 72))
            it = self.stock[self.sel]
            text(surf, "x %d" % self.qty, (q.x + 30, q.y + 20), 40, TEXT, bold=True)
            text(surf, "$ %d" % (self.qty * ITEMS[it]["price"]), (q.right - 30, q.y + 26), 32, TEXT, right=True)
            text(surf, "Up/Down: amount", (q.x + 30, q.y + 66), 22, (110, 110, 130))
        nb = pygame.Rect(610, 530, 320, 80)
        panel(surf, nb)
        for i, line in enumerate(wrap(self.note, font(24), nb.w - 30)[:2]):
            text(surf, line, (nb.x + 16, nb.y + 14 + i * 26), 24)


class BoxScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.col = 0
        self.sel = [0, 0]
        self.note = "Move Wildlings between your team and the Box."
        self.scroll = 0

    def lists(self):
        st = self.game.state
        return [st.party, st.box]

    def handle(self, event):
        st = self.game.state
        lst = self.lists()[self.col]
        if is_key(event, CANCEL_KEYS):
            self.close()
        elif is_key(event, LEFT_KEYS) or is_key(event, RIGHT_KEYS):
            self.col ^= 1
            self.game.sfx("move")
        elif lst and is_key(event, UP_KEYS):
            self.sel[self.col] = (self.sel[self.col] - 1) % len(lst)
            self.game.sfx("move")
        elif lst and is_key(event, DOWN_KEYS):
            self.sel[self.col] = (self.sel[self.col] + 1) % len(lst)
            self.game.sfx("move")
        elif lst and is_key(event, CONFIRM_KEYS):
            i = min(self.sel[self.col], len(lst) - 1)
            c = lst[i]
            if self.col == 0:
                if len(st.party) <= 1:
                    self.note = "You can't deposit your last Wildling!"
                    return
                st.party.pop(i)
                c.heal_full()
                st.box.append(c)
                self.note = "%s was sent to the Box." % c.name
            else:
                if len(st.party) >= MAX_PARTY:
                    self.note = "Your team is full!"
                    return
                st.box.pop(i)
                st.party.append(c)
                self.note = "%s joined your team." % c.name
            self.game.sfx("blip")
            for k in (0, 1):
                n = len(self.lists()[k])
                self.sel[k] = min(self.sel[k], max(0, n - 1))

    def draw(self, surf):
        draw_bg(surf, self.t, "Storage Box")
        for k, (title, lst) in enumerate(zip(("Team", "Box"), self.lists())):
            r = pygame.Rect(30 + k * 460, 90, 440, 430)
            panel(surf, r, border=(232, 92, 72) if self.col == k else (58, 66, 96))
            text(surf, "%s (%d)" % (title, len(lst)), (r.x + 20, r.y + 14), 30, (90, 96, 130), bold=True)
            sel = min(self.sel[k], max(0, len(lst) - 1))
            start = max(0, sel - 6)
            for j, c in enumerate(lst[start:start + 7]):
                i = start + j
                y = r.y + 54 + j * 52
                surf.blit(sprites.creature(c.species, 48), (r.x + 40, y - 6))
                text(surf, c.name, (r.x + 100, y + 6), 30, TEXT, bold=(i == sel and self.col == k))
                text(surf, "Lv%d" % c.level, (r.right - 24, y + 6), 28, TEXT, right=True)
                if i == sel and self.col == k:
                    cursor(surf, r.x + 16, y + 18, self.t)
        nb = pygame.Rect(30, 540, SCREEN_W - 60, 70)
        panel(surf, nb)
        text(surf, self.note, (nb.x + 24, nb.y + 22), 28)


class DexScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.order = dex_order()
        self.sel = 0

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
        start = max(0, min(self.sel - 4, len(self.order) - 10))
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
        text(surf, "Left/Right to browse, Z to choose", (nb.x + 30, nb.bottom - 40), 24, (110, 110, 130))


class LearnMove(Scene):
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

    def draw(self, surf):
        box = pygame.Rect(16, 494, SCREEN_W - 32, 132)
        panel(surf, box)
        if self.stage == "ask":
            lines = wrap("%s wants to learn %s, but already knows 4 moves. Forget a move to make room?"
                         % (self.c.name, self.move), font(30), box.w - 260)
            for i, l in enumerate(lines[:3]):
                text(surf, l, (box.x + 24, box.y + 20 + i * 34), 30)
            for i, o in enumerate(["Yes", "No"]):
                text(surf, o, (box.right - 140, box.y + 30 + i * 44), 32, TEXT, bold=True)
                if i == self.sel:
                    cursor(surf, box.right - 166, box.y + 42 + i * 44, self.t)
        else:
            r = pygame.Rect(140, 60, 680, 420)
            panel(surf, r)
            text(surf, "Forget which move?", (r.x + 30, r.y + 20), 32, (90, 96, 130), bold=True)
            opts = [m["name"] for m in self.c.moves] + ["(Don't learn %s)" % self.move]
            for i, o in enumerate(opts):
                y = r.y + 70 + i * 52
                if i < len(self.c.moves):
                    type_badge(surf, MOVES[o]["type"], r.x + 60, y + 2, 86, 24)
                text(surf, o, (r.x + 160, y), 32, TEXT)
                if i == self.sel:
                    cursor(surf, r.x + 30, y + 12, self.t)
            nm = MOVES[self.move]
            text(surf, "New: %s (%s, Pow %s)" % (self.move, nm["type"], nm["power"] or "-"),
                 (r.x + 30, r.bottom - 50), 28, (200, 80, 60), bold=True)
            text(surf, "Choose a move to forget.", (box.x + 24, box.y + 30), 30)


class Credits(Scene):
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

    def total_h(self):
        n = len(self.LINES) + len(self.game.state.party) * 3
        return n * 46

    def done(self):
        return self.y + self.total_h() < SCREEN_H // 2

    def update(self, dt):
        super().update(dt)
        fast = pygame.key.get_pressed()[pygame.K_z] or pygame.key.get_pressed()[pygame.K_SPACE]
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
            text(surf, "Press Z to continue", (SCREEN_W // 2, SCREEN_H - 40), 28, (180, 180, 200), center=True)
