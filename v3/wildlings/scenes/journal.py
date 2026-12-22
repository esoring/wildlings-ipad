"""The journal: stories and side missions, the case of the masked thief, letters and news, friends, achievements."""
import pygame

from .. import achievements, clock, icons, living, people_gfx, ui
from ..data.cast import CAST, name_of
from ..places import zone_name
from ..story import CLUES, ORDER, QUESTS, holds
from ..ui import DIM, EDGE, GOLD, INK, OFF, PAPER_INK, Scene, text

STORY = {"P": "Prologue", "A": "Stolen Time", "B": "The Quiet", "C": "The Lost Song", "F": "Finale", "side": "Side mission", "hunt": "Old Wildlings"}
COL = {"P": (120, 184, 255), "A": (176, 130, 230), "B": (130, 200, 150), "C": (240, 190, 90), "F": (250, 140, 160), "side": (150, 170, 210), "hunt": (240, 200, 110)}


class Journal(Scene):
    TABS = ("Now", "Done", "Rubato", "Post", "People")
    ICONS = ("quest", "check", "mask", "gift", "heart")

    def __init__(self, game, tab=0):
        super().__init__(game)
        self.st = game.state
        self.ow = game.overworld
        self.r = pygame.Rect(14, 12, 932, 616)
        self.tab = tab
        self.k = 0
        self.scroll = 0
        self.list = ui.List([], (self.r.x + 16, self.r.y + 106, 420, 436), 56, self.row, self.choose, gap=4)
        self.fill()

    def fill(self):
        st = self.st
        if self.tab == 0:
            act = self.ow.teller.active()
            self.list.set([("quest", q, s) for q, s in act] + [("offer", q, None) for q in self.ow.teller.offers() if self.known_place(q)], keep=False)
        elif self.tab == 1:
            self.list.set([("done", QUESTS[k], None) for k in reversed([j[0] for j in st.journal]) if k in QUESTS], keep=False)
        elif self.tab == 3:
            self.list.set([("letter",) + tuple(l) for l in reversed(st.letters)] + [("news", d, t) for d, t in reversed(st.news)], keep=False)
        else:
            self.list.set([], keep=False)

    def known_place(self, q):
        """Rumours: only about towns the player knows."""
        w = self.ow.living.where(q.giver)
        if not w:
            return False
        from .. import places
        z = places.area("world").zone(*places.outside(*w))
        return z in self.st.towns or z in self.st.caves

    def set_tab(self, i):
        self.tab = i % len(self.TABS)
        self.k = 0
        self.sfx("page")
        self.fill()

    def act(self, a):
        if a in ("l", "r"):
            self.set_tab(self.tab + (1 if a == "r" else -1))
        elif a in ("b", "journal"):
            self.sfx("back")
            self.close()
        elif self.tab in (0, 1, 3):
            if a == "a" and self.list.item:
                self.choose(self.list.item)
            elif a in ("left", "right"):
                self.set_tab(self.tab + (1 if a == "right" else -1))
            else:
                self.list.move(a)
        elif a in ("left", "right"):
            self.set_tab(self.tab + (1 if a == "right" else -1))

    def drag_by(self, rows):
        self.list.drag(rows)

    def choose(self, it):
        st = self.st
        if it[0] == "quest":
            st.tracked = it[1].id
            self.sfx("ok")
        elif it[0] == "letter":
            i = next((i for i, l in enumerate(st.letters) if tuple(l) == tuple(it[1:])), None)
            if i is not None:
                d, who, body, item, n = st.letters[i]
                if item:
                    st.letters[i][3] = None
                    st.add_item(item, n)
                    from .ow_act import Got
                    self.sfx("item")
                    self.game.push(Got(self.game, item, n))
                self.fill()

    # ---------------------------------------------------------------- drawing
    def row(self, surf, r, it, on):
        st = self.st
        ui.panel(surf, r, "pick" if on else "box", False)
        if it[0] in ("quest", "done", "offer"):
            q = it[1]
            surf.fill(COL[q.story], (r.x + 4, r.y + 6, 5, r.h - 12))
            icons.draw(surf, q.icon if it[0] != "offer" else "talk", (r.x + 16, r.y + 12), 32)
            text(surf, q.title, (r.x + 58, r.y + 5), "l", INK if on else DIM, shadow=EDGE if on else None, max_w=r.w - 100)
            sub = "Finished on day %d" % clock.day_number(next((j[1] for j in st.journal if j[0] == q.id), 0)) if it[0] == "done" else "Somebody needs help" if it[0] == "offer" else STORY[q.story]
            text(surf, sub, (r.x + 58, r.y + 32), "s", OFF if not on else DIM)
            if it[0] == "quest" and st.tracked == q.id:
                icons.draw(surf, "pin", (r.right - 36, r.y + 14), 28)
        elif it[0] == "letter":
            icons.draw(surf, "gift" if it[4] else "check", (r.x + 12, r.y + 12), 32)
            text(surf, "A letter: " + it[2], (r.x + 54, r.y + 5), "l", INK if on else DIM, max_w=r.w - 70)
            text(surf, "Day %d" % it[1] + (", with a present" if it[4] else ""), (r.x + 54, r.y + 32), "s", GOLD if it[4] else OFF)
        else:
            icons.draw(surf, "journal", (r.x + 12, r.y + 12), 32)
            text(surf, "News of day %d" % it[1], (r.x + 54, r.y + 5), "l", INK if on else DIM)
            text(surf, it[2].replace("*", ""), (r.x + 54, r.y + 32), "s", OFF, max_w=r.w - 70)

    def draw(self, surf):
        self.hot = []
        surf.fill((70, 54, 44))
        r = ui.window(surf, self.r, "Journal", "journal", self)
        ui.tabs(surf, self, self.TABS, self.tab, r.x, r.y - 2, self.set_tab, "l", icons_=self.ICONS)
        q = pygame.Rect(self.r.x + 450, self.r.y + 106, 466, 436)
        if self.tab in (0, 1, 3):
            self.list.draw(surf, self)
            if not self.list.items:
                text(surf, ("Nothing to do. How lovely!", "Nothing finished yet.", "", "No post today.")[self.tab], (r.x + 60, r.y + 120), "l", DIM)
            ui.panel(surf, q, "paper", False)
            if self.list.item:
                self.page(surf, q.inflate(-40, -32), self.list.item)
        elif self.tab == 2:
            self.case(surf, pygame.Rect(r.x, self.r.y + 106, r.w, 436))
        else:
            self.people(surf, pygame.Rect(r.x, self.r.y + 106, r.w, 436))
        items = [("a", {0: "Follow", 3: "Open"}.get(self.tab, ""))] if self.tab in (0, 3) else []
        ui.hints(surf, self, items + [("r", "Tabs"), ("b", "Back")], r.right, r.bottom - 26, "right")

    def page(self, surf, r, it):
        ink, soft = PAPER_INK, (130, 104, 82)
        if it[0] in ("quest", "done", "offer"):
            q, s = it[1], it[2]
            y = r.y
            text(surf, STORY[q.story], (r.x, y), "s", soft)
            if q.level:
                text(surf, "About level %d" % q.level, (r.right, y), "s", soft, "right")
            y = ui.paragraph(surf, q.title, (r.x, y + 20, r.w), "h", ink, (170, 60, 60)) + 6
            y = ui.paragraph(surf, self.game.fmt(q.blurb), (r.x, y, r.w), "s", ink, (170, 60, 60)) + 14
            if it[0] == "quest":
                n = self.st.steps.get(q.id, 0)
                for i, e in enumerate(q.steps[:n + 1]):
                    if i < n - 3:
                        continue
                    icons.draw(surf, "check" if i < n else "marker", (r.x, y), 18)
                    y = ui.paragraph(surf, self.game.fmt(e.text), (r.x + 26, y, r.w - 26), "s", soft if i < n else ink, (170, 60, 60)) + 6
                if s.night:
                    y = ui.paragraph(surf, "Only in the evening and at night.", (r.x + 26, y, r.w - 26), "s", (90, 80, 160)) + 6
                t = self.ow.teller.target(q, s)
                if t:
                    from .. import places
                    z = places.area("world").zone(*places.outside(*t))
                    text(surf, "Where: " + (zone_name(z) if z in self.st.towns or z in self.st.caves else "somewhere new"), (r.x, r.bottom - 62), "s", soft)
            elif it[0] == "offer":
                w = self.ow.living.where(q.giver)
                from .. import places
                z = places.area("world").zone(*places.outside(*w)) if w else ""
                nm = name_of(q.giver) if q.giver else "Somebody"
                y = ui.paragraph(surf, "They say that *%s* in %s could use some help." % (nm, zone_name(z) if z else "the land"), (r.x, y, r.w), "s", ink, (170, 60, 60))
            if q.reward and (not q.main or it[0] == "done"):
                t = ("" if q.main else "Reward: ") + q.reward
                ui.paragraph(surf, t, (r.x, r.bottom - 20 * len(ui.layout(t, "s", r.w)) + 6, r.w), "s", (150, 100, 30), (170, 60, 60))
        elif it[0] == "letter":
            text(surf, "Day %d" % it[1], (r.right, r.y), "s", soft, "right")
            y = ui.paragraph(surf, "Dear %s," % self.st.name, (r.x, r.y + 20, r.w), "l", ink)
            y = ui.paragraph(surf, self.game.fmt(it[3]), (r.x, y + 12, r.w), "l", ink, (170, 60, 60))
            text(surf, it[2], (r.right, y + 30), "l", ink, "right")
            if it[4]:
                icons.draw(surf, it[4], (r.x, r.bottom - 64), 48)
                text(surf, "%s x%d is enclosed." % (it[4], it[5]), (r.x + 60, r.bottom - 46), "s", (150, 100, 30))
        else:
            text(surf, "News of day %d" % it[1], (r.x, r.y), "s", soft)
            ui.paragraph(surf, it[2], (r.x, r.y + 30, r.w), "l", ink, (170, 60, 60))

    def case(self, surf, r):
        """Everything known about the thief."""
        st = self.st
        left = pygame.Rect(r.x, r.y, 280, r.h)
        ui.panel(surf, left, "violet", False)
        known = st.has("A1_done") or st.has("prologue_done")
        p = people_gfx.portrait("rubato", "neutral")
        surf.set_clip(left.inflate(-6, -6))
        surf.blit(p, (left.centerx - p.get_width() // 2, left.y + 14))
        surf.set_clip(None)
        text(surf, "Rubato" if known else "?", (left.centerx, left.y + 184), "h", GOLD, "center", shadow=EDGE)
        text(surf, "Phantom thief", (left.centerx, left.y + 220), "s", DIM, "center")
        a, b = st.score
        text(surf, "%d : %d" % (a, b), (left.centerx, left.y + 252), "x", INK, "center", shadow=EDGE)
        text(surf, st.name, (left.x + 50, left.y + 300), "s", DIM, "center")
        text(surf, "Rubato", (left.right - 50, left.y + 300), "s", DIM, "center")
        ui.paragraph(surf, "The race for the Chimes. Whoever has fewer points owes the other one an ice cream. In winter, too.", (left.x + 18, left.y + 330, left.w - 36), "s", DIM, align="center")
        x = left.right + 14
        text(surf, "Clues", (x, r.y), "l", GOLD, shadow=EDGE)
        text(surf, "%d of %d" % (len(st.clues), len(CLUES)), (r.right, r.y + 4), "s", DIM, "right")
        for i, (k, (n, d)) in enumerate(CLUES.items()):
            q = pygame.Rect(x + (i % 2) * 308, r.y + 34 + (i // 2) * 100, 300, 94)
            have = k in st.clues
            ui.panel(surf, q, "paper" if have else "box", False)
            if have:
                text(surf, n, (q.x + 12, q.y + 8), "s", (170, 60, 60))
                ui.paragraph(surf, d, (q.x + 12, q.y + 28, q.w - 24), "s", PAPER_INK, lead=16)
            else:
                text(surf, "?", (q.centerx, q.y + 28), "h", OFF, "center")

    def people(self, surf, r):
        """Friends and factions."""
        st = self.st
        text(surf, "Friends", (r.x, r.y), "l", GOLD, shadow=EDGE)
        for i, w in enumerate(("pip", "tamsin", "orrin")):
            q = pygame.Rect(r.x + i * 304, r.y + 32, 294, 170)
            ui.panel(surf, q, "gold" if st.companion == w else "box", False)
            if not st.has("friend_" + w):
                text(surf, "Somebody you have", (q.centerx, q.y + 60), "s", OFF, "center")
                text(surf, "not met yet", (q.centerx, q.y + 80), "s", OFF, "center")
                continue
            look = "pip_r" if w == "pip" and st.has("A8_done") else w
            p = people_gfx.portrait(look, "happy")
            surf.set_clip(q.inflate(-6, -6))
            surf.blit(p, (q.x - 22, q.bottom - p.get_height() - 2))
            surf.set_clip(None)
            text(surf, CAST[w][0], (q.x + 146, q.y + 12), "l", INK, shadow=EDGE)
            n = st.friends.get(w, 0)
            ui.hearts(surf, min(5, n // 8), q.x + 146, q.y + 44)
            ui.paragraph(surf, {"pip": "Finds hidden things and draws the map a little wider.", "tamsin": "Rare Wildlings show themselves more often.", "orrin": "Your team learns a little faster and grows fonder of you."}[w], (q.x + 146, q.y + 68, q.w - 156), "s", DIM, lead=17)
            if st.companion == w:
                text(surf, "travels with you", (q.x + 146, q.bottom - 28), "s", GOLD)
        text(surf, "Reputation", (r.x, r.y + 214), "l", GOLD, shadow=EDGE)
        for i, (f, n) in enumerate(living.FACTIONS.items()):
            q = pygame.Rect(r.x, r.y + 246 + i * 62, r.w, 56)
            ui.panel(surf, q, "box", False)
            p = st.rep.get(f, 0)
            k = living.rank(p)
            icons.draw(surf, {"rangers": "leaf", "wardens": "chime", "scholars": "journal"}[f], (q.x + 12, q.y + 12), 32)
            text(surf, n, (q.x + 56, q.y + 6), "l", INK, shadow=EDGE)
            text(surf, living.RANK_NAMES[f][k], (q.x + 56, q.y + 32), "s", GOLD)
            lo = living.RANKS[k]
            hi = living.RANKS[k + 1] if k + 1 < len(living.RANKS) else None
            ui.bar(surf, (q.x + 420, q.y + 22, 320, 12), 1.0 if hi is None else (p - lo) / (hi - lo), (130, 200, 150))
            text(surf, "%d" % p if hi is None else "%d / %d" % (p, hi), (q.right - 14, q.y + 18), "s", DIM, "right")


class Deeds(Scene):
    """Achievements."""

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.r = pygame.Rect(14, 12, 932, 616)
        order = sorted(achievements.A, key=lambda k: (k not in self.st.achievements, -achievements.value(self.st, k) / achievements.A[k]["goal"]))
        self.list = ui.List(order, (self.r.x + 16, self.r.y + 104, self.r.w - 32, 436), 68, self.row, lambda k: None, cols=2, gap=6)

    def row(self, surf, r, k, on):
        d = achievements.A[k]
        done = k in self.st.achievements
        hid = d["secret"] and not done
        ui.panel(surf, r, "gold" if done else "pick" if on else "box", False)
        icons.draw(surf, d["icon"] if not hid else "question", (r.x + 10, r.y + 10), 46, grey=not done)
        text(surf, d["name"] if not hid else "???", (r.x + 68, r.y + 5), "l", INK if done or on else DIM, shadow=EDGE, max_w=r.w - 130)
        text(surf, d["desc"] if not hid else "Something you find by chance.", (r.x + 68, r.y + 32), "s", INK if done else DIM, max_w=r.w - 80)
        if done:
            icons.draw(surf, "check", (r.right - 34, r.y + 8), 24)
        else:
            v = achievements.value(self.st, k)
            ui.bar(surf, (r.x + 70, r.bottom - 13, r.w - 170, 5), v / d["goal"], (120, 200, 250))
            text(surf, "%d/%d" % (v, d["goal"]), (r.right - 10, r.bottom - 20), "s", DIM, "right")

    def act(self, a):
        if a in ("b", "a"):
            self.sfx("back")
            self.close()
        else:
            self.list.move(a)

    def drag_by(self, rows):
        self.list.drag(rows)

    def draw(self, surf):
        self.hot = []
        surf.fill((76, 60, 36))
        r = ui.window(surf, self.r, "Achievements", "trophy", self)
        n = len(self.st.achievements)
        text(surf, "%d of %d" % (n, len(achievements.A)), (r.x, r.y + 2), "l", GOLD, shadow=EDGE)
        text(surf, "You are called: " + achievements.title(self.st), (r.right, r.y + 2), "l", INK, "right", shadow=EDGE)
        self.list.draw(surf, self)
        k = self.list.item
        if k:
            d = achievements.A[k]
            icons.draw(surf, d["item"], (r.x, r.bottom - 32), 30)
            text(surf, "%s x%d" % (d["item"], d["n"]), (r.x + 38, r.bottom - 26), "s", DIM)
        ui.hints(surf, self, [("b", "Back")], r.right, r.bottom - 26, "right")


__all__ = ["Journal", "Deeds", "ORDER", "holds"]
