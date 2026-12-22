"""Buying and selling."""
import pygame

from .. import icons, ui
from ..data.items import CATS, ITEMS, ORDER, sell_price
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text


def coin_box(surf, st, x, y):
    s = "%d" % st.coins
    w = ui.width(s, "l") + 50
    ui.panel(surf, (x - w, y, w, 36), "tag", False)
    icons.draw(surf, "coin", (x - w + 6, y + 5), 26)
    text(surf, s, (x - 12, y + 5), "l", GOLD, "right", shadow=EDGE)


class Shop(Scene):
    """goods: item names or (name, price). on_close(number of things bought)."""

    def __init__(self, game, goods, title="Shop", sell=True, off=1.0, look=None, limits=None):
        super().__init__(game)
        self.st = game.state
        self.goods = [(g, int(ITEMS[g]["price"] * off)) if isinstance(g, str) else g for g in goods]
        self.title, self.can_sell, self.look, self.limits = title, sell, look, limits if limits is not None else {}
        self.tab, self.cat = 0, 0
        self.bought = 0
        self.r = pygame.Rect(24, 20, 912, 600)
        self.list = ui.List(self.goods, (self.r.x + 16, self.r.y + 104, 500, 420), 48, self.row, self.choose, gap=4)

    def cats(self):
        own = {ITEMS[n]["cat"] for n in self.st.bag if ITEMS[n]["kind"] != "key" and sell_price(n) > 0}
        return ["All"] + [c for c in CATS if c in own]

    def refresh(self):
        if self.tab == 0:
            self.list.set(self.goods)
        else:
            cs = self.cats()
            self.cat = min(self.cat, len(cs) - 1)
            own = [n for n in self.st.bag if ITEMS[n]["kind"] != "key" and sell_price(n) > 0 and (self.cat == 0 or ITEMS[n]["cat"] == cs[self.cat])]
            self.list.set([(n, sell_price(n)) for n in sorted(own, key=ORDER.get)])

    def set_tab(self, i):
        if i != self.tab and (i == 0 or self.can_sell):
            self.tab, self.cat = i, 0
            self.sfx("move")
            self.list.i = self.list.top = 0
            self.refresh()

    def set_cat(self, i):
        self.cat = i
        self.sfx("move")
        self.list.i = self.list.top = 0
        self.refresh()

    def act(self, a):
        if self.list.move(a):
            return
        if a == "b":
            self.sfx("back")
            self.close(self.bought)
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        elif a in ("l", "r"):
            self.set_tab(1 - self.tab)
        elif a in ("left", "right") and self.tab == 1:
            n = len(self.cats())
            self.set_cat((self.cat + (1 if a == "right" else -1)) % n)

    def drag_by(self, rows):
        self.list.drag(rows)

    def choose(self, g):
        n, p = g
        st = self.st
        if self.tab == 0:
            top = min(99, st.coins // p if p else 1)
            if n in self.limits:
                top = min(top, self.limits[n])
            if n.startswith("Sheet: ") and st.count(n):
                self.sfx("no")
                self.game.push(ui.Dialogue(self.game, "You already have this sheet. It can be read again and again."))
                return
            if top < 1:
                self.sfx("no")
                self.game.push(ui.Dialogue(self.game, "Sold out for today." if n in self.limits and self.limits[n] < 1 else "You do not have enough coins for that."))
                return
            if n.startswith("Sheet: ") or ITEMS[n]["kind"] in ("key",):
                top = 1

            def done(k):
                if k:
                    st.coins -= p * k
                    st.bump("spent", p * k)
                    st.add_item(n, k)
                    if n in self.limits:
                        self.limits[n] -= k
                    self.bought += k
                    self.sfx("coins")
                    if ITEMS[n]["kind"] == "orb" and n == "Bond Orb" and k >= 10:
                        st.add_item("Homely Orb")
                        self.game.toast("A little extra", "One Homely Orb for a good customer!", "Homely Orb", "window", "item")
            self.game.push(ui.Amount(self.game, "Buy %s" % n, top, lambda k: "%d coins" % (p * k), n), done)
        else:
            def done(k):
                if k:
                    st.use_item(n, k)
                    st.coins += p * k
                    st.bump("sold", k)
                    self.sfx("coins")
                    self.refresh()
            self.game.push(ui.Amount(self.game, "Sell %s" % n, st.count(n), lambda k: "for %d coins" % (p * k), n), done)

    def row(self, surf, r, g, on):
        n, p = g
        ok = self.tab or self.st.coins >= p and self.limits.get(n, 1) > 0
        ui.panel(surf, r, "pick" if on else "box", False)
        icons.draw(surf, n, (r.x + 8, r.y + 4), 40)
        text(surf, n, (r.x + 58, r.y + 11), "l", INK if on else DIM if ok else OFF, shadow=EDGE if on else None, max_w=r.w - 160)
        text(surf, "%d" % p, (r.right - 34, r.y + 11), "l", GOLD if ok else OFF, "right")
        icons.draw(surf, "coin", (r.right - 30, r.y + 14), 20)

    def draw(self, surf):
        self.hot = []
        surf.fill((40, 46, 78))
        r = ui.window(surf, self.r, self.title, "coin", self)
        coin_box(surf, self.st, self.r.right - 60, self.r.y + 7)
        x = ui.tabs(surf, self, ["Buy", "Sell"] if self.can_sell else ["Buy"], self.tab, r.x, r.y - 4, self.set_tab, "l", icons_=["bag", "coin"][:2 if self.can_sell else 1])
        if self.tab == 1:
            ui.tabs(surf, self, self.cats(), self.cat, x + 14, r.y, self.set_cat, pad=9, gap=4)
        self.list.draw(surf, self)
        if not self.list.items:
            text(surf, "Nothing in this pocket.", (r.x + 40, r.y + 80), "l", DIM)
        q = pygame.Rect(self.r.x + 532, self.r.y + 104, self.r.right - 16 - self.r.x - 532, 420)
        ui.panel(surf, q, "box", False)
        if self.list.item:
            n, p = self.list.item
            d = ITEMS[n]
            icons.draw(surf, n, (q.centerx - 48, q.y + 16), 96)
            text(surf, n, (q.centerx, q.y + 122), "l", GOLD, "center", shadow=EDGE)
            text(surf, d["cat"], (q.centerx, q.y + 150), "s", DIM, "center")
            y = ui.paragraph(surf, d["desc"], (q.x + 18, q.y + 178, q.w - 36), "s", INK) or q.y + 270
            text(surf, "In your bag: %d" % self.st.count(n), (q.x + 18, q.bottom - 58), "s", DIM)
            if n in self.limits:
                text(surf, "Left today: %d" % self.limits[n], (q.x + 18, q.bottom - 34), "s", DIM)
            if d["kind"] == "crystal" and self.st.party:
                from ..data.species import evo_by_item
                fits = [c.name for c in self.st.party if evo_by_item(c.species, n)]
                if fits:
                    text(surf, "Good for: " + ", ".join(fits), (q.x + 18, q.bottom - 82), "s", (150, 230, 150), max_w=q.w - 36)
            elif d["kind"] == "sheet" and self.st.party:
                fits = [c.name for c in self.st.party if c.can_learn(d["move"]) and not c.has_move(d["move"])]
                text(surf, "Good for: " + (", ".join(fits) or "nobody in your team"), (q.x + 18, q.bottom - 82), "s", (150, 230, 150) if fits else DIM, max_w=q.w - 36)
            y = y and 0
        ui.hints(surf, self, [("a", "Buy" if self.tab == 0 else "Sell")] + ([("r", "Buy or sell")] if self.can_sell else []) + [("b", "Leave")], r.right, r.bottom - 26, "right")


__all__ = ["Shop", "coin_box", "SCREEN_H", "SCREEN_W"]
