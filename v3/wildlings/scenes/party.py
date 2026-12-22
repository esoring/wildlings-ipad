"""Team cards, the picker used by battles and items, the summary of one Wildling, learning moves."""
import math

import pygame

from .. import creature_gfx, icons, settings, ui
from ..battle import rules as R
from ..creature import MAX_LEVEL, STATUS_NAMES, xp_for_level
from ..data.items import ITEMS
from ..data.moves import CAT_NAMES, MOVES
from ..data.species import SPECIES, evo_hint, evolutions, family
from ..data.traits import ABILITIES, KIND_NAMES, PERSONALITIES, STAT_NAMES, STAT_SHORT, STATS, TALENT_LEVELS, TALENTS
from ..data.types import TYPE_COLORS, TYPE_NAMES
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text
from .battle import STATUS_COL


def card(surf, r, c, on, t, note=None, style=None, grey=False):
    """One Wildling in a list: picture, name, level, health, types."""
    ui.panel(surf, r, style or ("pick" if on else "box"), False)
    cx, gy = r.x + 42, r.bottom - 13
    anim = "idle" if c.fainted or not on else "walk"
    s, dx, dy = creature_gfx.mini(c.species, anim, 0 if c.fainted else t, c.rare, False, ("flat", (90, 96, 130), 0.6) if grey or c.fainted else None)
    surf.blit(s, (cx + dx, gy + dy))
    x = r.x + 84
    ink = OFF if grey else INK
    w = r.right - 12 - x
    text(surf, c.name, (x, r.y + 4), "l", ink, shadow=EDGE, max_w=w - 66)
    nx = x + min(w - 66, ui.width(c.name, "l")) + 6
    if c.rare:
        icons.draw(surf, "star", (nx, r.y + 8), 16)
        nx += 18
    if c.fav:
        icons.draw(surf, "heart", (nx, r.y + 8), 16)
    text(surf, "Lv %d" % c.level, (r.right - 12, r.y + 9), "s", DIM, "right")
    ui.hp_bar(surf, x, r.y + 33, w, c.hp, c.max_hp)
    y = r.y + 46
    tx = x
    for ty in c.types:
        icons.draw(surf, "type_" + ty, (tx, y), 20)
        tx += 23
    if c.fainted:
        ui.badge(surf, "Fainted", tx + 2, y - 1, (110, 80, 100))
    elif c.status:
        ui.badge(surf, STATUS_NAMES[c.status], tx + 2, y - 1, STATUS_COL[c.status])
    elif c.item:
        icons.draw(surf, c.item, (tx + 2, y - 1), 22)
    text(surf, "%d/%d" % (c.hp, c.max_hp), (r.right - 12, y + 1), "s", ink, "right")
    if note:
        ui.badge(surf, note[0], r.right - 86 - ui.width(note[0], "s"), y - 1, note[1])


def match(c, foes):
    """Is this one a good choice against these foes? (text, colour) or None."""
    give = max((R.effect(MOVES[m["name"]]["type"], g.types) for g in foes for m in c.moves if MOVES[m["name"]]["power"]), default=1)
    take = max((R.effect(t, c.types) for g in foes for t in g.types), default=1)
    if give >= 1.5 and take <= 1:
        return "Good choice", (76, 160, 90)
    if take >= 1.5 and give < 1.5:
        return "Risky", (190, 84, 70)
    if give >= 1.5:
        return "Bold", (200, 140, 50)
    return None


class PartyPicker(Scene):
    """Choose a team member -> on_close(creature or None). ok(c) -> (bool, reason)."""
    opaque = False

    def __init__(self, game, members, title, ok=None, cancel=True, foes=(), note=None, info=True):
        super().__init__(game)
        self.title, self.ok, self.cancel, self.foes, self.note = title, ok or (lambda c: (True, "")), cancel, foes, note
        self.r = pygame.Rect(30, 60, 900, 500 if len(members) > 4 else 400)
        self.list = ui.List(list(members), (self.r.x + 22, self.r.y + 66, self.r.w - 44, (3 if len(members) > 4 else 2) * 96), 88, self.row, self.choose, cols=2, gap=8)
        for i, c in enumerate(members):
            if self.ok(c)[0]:
                self.list.i = i
                break
        self.why = ""

    def row(self, surf, r, c, on):
        good = self.ok(c)[0]
        note = self.note(c) if self.note else match(c, self.foes) if self.foes and good else None
        card(surf, r, c, on, self.t, note, grey=not good)

    def choose(self, c):
        good, why = self.ok(c)
        if good:
            self.sfx("ok")
            self.close(c)
        else:
            self.sfx("no")
            self.why = why

    def act(self, a):
        if self.list.move(a):
            self.why = ""
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        elif a == "b" and self.cancel:
            self.sfx("back")
            self.close(None)
        elif a in ("l", "journal") and self.list.item:
            self.game.push(Summary(self.game, self.list.items, self.list.i, look_only=True))

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 120)
        ui.window(surf, self.r, self.title, "team", self if self.cancel else None)
        self.list.draw(surf, self)
        y = self.r.bottom - 42
        if self.why:
            text(surf, self.why, (self.r.x + 26, y), "s", (255, 170, 150))
        ui.hints(surf, self, [("a", "Choose"), ("l", "Look")] + ([("b", "Back")] if self.cancel else []), self.r.right - 22, y - 2, "right")


# ---------------------------------------------------------------- one Wildling in detail
def move_row(surf, r, name, on, pp=None, note=None):
    m = MOVES[name]
    ui.panel(surf, r, "pick" if on else "box", False)
    icons.draw(surf, "type_" + m["type"], (r.x + 8, r.centery - 14), 28)
    text(surf, name, (r.x + 44, r.y + 4), "l", INK, shadow=EDGE, max_w=r.w - 120)
    s = CAT_NAMES[m["cat"]] + ("  |  Power %d" % m["power"] if m["power"] else "")
    text(surf, s, (r.x + 44, r.y + 27), "s", DIM)
    if pp is not None:
        text(surf, "%d/%d" % (pp, m["pp"]), (r.right - 10, r.y + 8), "s", DIM, "right")
    if note:
        text(surf, note, (r.right - 10, r.y + 27), "s", GOLD, "right")


def move_info(surf, r, name, c=None, title=None):
    """The full story of a move."""
    m = MOVES[name]
    ui.panel(surf, r, "box", False)
    x, y, w = r.x + 14, r.y + 10, r.w - 28
    if title:
        text(surf, title, (x, y), "s", GOLD)
        y += 22
    text(surf, name, (x, y), "l", INK, shadow=EDGE, max_w=w)
    y += 32
    ui.type_badge(surf, m["type"], x, y)
    ui.badge(surf, CAT_NAMES[m["cat"]], x + 82, y, (84, 96, 150))
    y += 32
    for lab, v in (("Power", m["power"] or "-"), ("Aim", "%d%%" % m["acc"] if m["acc"] else "always"), ("Breaths", m["pp"])):
        text(surf, lab, (x, y), "s", DIM)
        text(surf, str(v), (x + w, y), "s", INK, "right")
        y += 20
    if c and m["power"] and m["type"] in c.types:
        text(surf, "Its own type: a third stronger", (x, y), "s", (150, 230, 150))
        y += 20
    ui.paragraph(surf, m["desc"], (x, y + 4, w), "s", DIM, lead=18)


class Summary(Scene):
    """Everything about one Wildling."""
    TABS = ("About", "Values", "Moves", "Talents")

    def __init__(self, game, members, i=0, look_only=False, tab=0):
        super().__init__(game)
        self.members, self.i, self.look_only, self.tab = members, i, look_only, tab
        self.r = pygame.Rect(16, 14, 928, 612)
        self.k = 0
        self.other = None            # compared with
        self.pose = 0.0
        self._new()

    @property
    def c(self):
        return self.members[self.i]

    def _new(self):
        self.anim = creature_gfx.Anim(self.c.species, self.c.rare, 1)
        self.k = 0
        free = self.c.free_talents()
        if self.tab == 3 and free:
            self.k = free[0] * 3 + 1
        elif self.tab == 3:
            self.k = 1

    def act(self, a):
        n = len(self.members)
        if a == "b":
            if self.other:
                self.other = None
                return
            self.sfx("back")
            self.close()
        elif a in ("l", "r"):
            self.set_tab((self.tab + (1 if a == "r" else -1)) % 4)
        elif self.tab == 3 and a in ("up", "down", "left", "right"):
            k, d = divmod(self.k, 3)
            if a in ("left", "right"):
                d = max(0, min(2, d + (1 if a == "right" else -1)))
            else:
                k = max(0, min(4, k + (1 if a == "down" else -1)))
            self.k = k * 3 + d
            self.sfx("move")
        elif self.tab == 2 and a in ("up", "down"):
            self.k = (self.k + (1 if a == "down" else -1)) % len(self.c.moves)
            self.sfx("move")
        elif a in ("left", "right", "up", "down") and n > 1:
            self.go(1 if a in ("right", "down") else -1)
        elif a == "a":
            self.use()

    def go(self, d):
        self.i = (self.i + d) % len(self.members)
        self.other = None
        self.sfx("move")
        self._new()
        from .. import audio
        audio.cry(self.c.species, 1.0)

    def set_tab(self, t):
        self.tab = t
        self.sfx("move")
        self.k = 0
        if t == 3:
            free = self.c.free_talents()
            self.k = (free[0] if free else 0) * 3 + 1

    def use(self):
        c = self.c
        if self.tab == 0:
            self.pet()
        elif self.tab == 1:
            others = [m for m in self.members if m is not c]
            if others:
                self.game.push(PartyPicker(self.game, others, "Compare with whom?"), lambda o: setattr(self, "other", o))
        elif self.tab == 2 and not self.look_only:
            self.moves_menu()
        elif self.tab == 3 and not self.look_only:
            self.talent()

    def pet(self):
        from .. import audio
        self.anim.play("happy" if not self.c.fainted else "hurt")
        audio.cry(self.c.species)

    def moves_menu(self):
        c = self.c
        opts = [("Move up", "arrow_up", self.k > 0), ("Move down", "arrow_down", self.k < len(c.moves) - 1), ("Remember a move", "music", bool(c.reminder()))]

        def done(i):
            if i in (0, 1):
                j = self.k + (-1 if i == 0 else 1)
                c.moves[self.k], c.moves[j] = c.moves[j], c.moves[self.k]
                self.k = j
            elif i == 2:
                self.game.push(Remember(self.game, c))
        self.game.push(ui.Menu(self.game, opts, title=c.moves[self.k]["name"]), done)

    def talent(self):
        c = self.c
        tier, opt = divmod(self.k, 3)
        if tier not in c.free_talents():
            self.sfx("no")
            return
        name = TALENTS[tier][opt][0]

        def done(i):
            if i == 0:
                old = c.max_hp
                c.talents[tier] = opt
                c.hp += max(0, c.max_hp - old) if c.hp > 0 else 0
                self.sfx("learn")
                self.anim.play("happy")
                if self.game.state:
                    self.game.state.bump("talents")
        self.game.push(ui.Dialogue(self.game, "Should %s take up *%s*? Star Syrup can open talents again later." % (c.name, name), choices=["Yes, this one", "Not yet"], cancel=1), done)

    def update(self, dt):
        super().update(dt)
        self.anim.update(dt)

    def tap(self, pos):
        return super().tap(pos)

    # ---------------------------------------------------------------- drawing
    def draw(self, surf):
        self.hot = []
        c = self.c
        surf.fill((38, 44, 74))
        r = ui.window(surf, self.r, c.name + (" the %s" % c.species if c.nickname else ""), c.orb if c.orb in ITEMS else "Bond Orb", self)
        # left: the Wildling itself
        left = pygame.Rect(r.x, r.y, 300, r.h)
        ui.panel(surf, left, "box", False)
        k = tuple(int(v * 0.45 + 40) for v in TYPE_COLORS[c.types[0]])
        pygame.draw.ellipse(surf, k, (left.x + 40, left.y + 216, 220, 44))
        pygame.draw.ellipse(surf, tuple(min(255, v + 24) for v in k), (left.x + 56, left.y + 220, 188, 32))
        self.anim.draw(surf, left.centerx, left.y + 240)
        self.zone((left.x + 30, left.y + 40, 240, 210), self.pet)
        text(surf, "Lv %d" % c.level, (left.x + 14, left.y + 10), "l", INK, shadow=EDGE)
        if c.rare:
            icons.draw(surf, "star", (left.right - 38, left.y + 10), 24)
        if c.fav:
            icons.draw(surf, "heart", (left.right - 66, left.y + 10), 24)
        y = left.y + 270
        ui.types_row(surf, c.types, left.x + 16, y, 84)
        ui.hearts(surf, c.hearts, left.right - 108, y + 3)
        y += 32
        ui.hp_bar(surf, left.x + 16, y + 4, 180, c.hp, c.max_hp, 10)
        text(surf, "%d/%d" % (c.hp, c.max_hp), (left.right - 14, y), "s", INK, "right")
        y += 24
        ui.bar(surf, (left.x + 16, y + 4, 180, 6), c.xp_progress(), (110, 190, 255))
        text(surf, "%d XP to go" % c.xp_to_next() if c.level < MAX_LEVEL else "Top level", (left.right - 14, y - 2), "s", DIM, "right")
        y += 24
        if c.title:
            text(surf, c.title, (left.x + 16, y), "s", GOLD, max_w=270)
            y += 20
        if len(self.members) > 1:
            for d, x in ((-1, left.x + 20), (1, left.right - 76)):
                q = pygame.Rect(x, left.bottom - 48, 56, 36)
                ui.panel(surf, q, "button", False)
                ui.text(surf, "<" if d < 0 else ">", (q.centerx, q.y + 3), "l", INK, "center")
                self.zone(q, lambda d=d: self.go(d))
            text(surf, "%d of %d" % (self.i + 1, len(self.members)), (left.centerx, left.bottom - 40), "s", DIM, "center")
        # right: tabs
        x = left.right + 14
        ui.tabs(surf, self, self.TABS, self.tab, x, r.y, self.set_tab, icons_=["dex", "trophy", "music", "star"])
        if c.free_talents():
            icons.draw(surf, "quest", (r.right - 26, r.y + 4), 24)
        body = pygame.Rect(x, r.y + 44, r.right - x, r.h - 84)
        (self.about, self.values, self.moves, self.talents)[self.tab](surf, body, c)
        hint = {0: "Stroke", 1: "Compare", 2: "Change", 3: "Choose"}[self.tab]
        items = [("l", "Tabs"), ("b", "Back")]
        if not (self.look_only and self.tab in (2, 3)) and not (self.tab == 1 and len(self.members) < 2):
            items.insert(0, ("a", hint))
        ui.hints(surf, self, items, r.right, r.bottom - 28, "right")

    def about(self, surf, r, c):
        up, down, taste, txt = PERSONALITIES[c.pers]
        y = r.y
        rows = [("Ability", c.ability, ABILITIES[c.ability]["desc"]), ("Personality", c.pers, txt)]
        for lab, v, d in rows:
            q = pygame.Rect(r.x, y, r.w, 78)
            ui.panel(surf, q, "box", False)
            text(surf, lab, (q.x + 12, q.y + 7), "s", DIM)
            text(surf, v, (q.x + 110, q.y + 3), "l", GOLD, shadow=EDGE)
            ui.paragraph(surf, d, (q.x + 12, q.y + 34, q.w - 24), "s", INK, lead=18)
            y += 84
        q = pygame.Rect(r.x, y, r.w, 128)
        ui.panel(surf, q, "box", False)
        it = c.item
        facts = [("Size", c.size_word), ("Voice", c.voice_name), ("Kind", KIND_NAMES.get(c.kind, c.kind.capitalize())), ("Likes", taste), ("Holds", it or "nothing")]
        if c.met:
            facts.append(("Met", "%s, Lv %d" % (c.met[0] or "far away", c.met[1])))
        for k, (a, b) in enumerate(facts):
            xx, yy = q.x + 12 + (k % 2) * (q.w // 2), q.y + 10 + k // 2 * 26
            text(surf, a, (xx, yy), "s", DIM)
            text(surf, str(b), (xx + 56, yy), "s", INK, max_w=q.w // 2 - 66)
        text(surf, "Won battles: %d" % c.wins, (q.x + 12, q.y + 94), "s", DIM)
        y += 134
        h = evo_hint(c.species)
        q = pygame.Rect(r.x, y, r.w, r.bottom - y)
        ui.panel(surf, q, "box", False)
        text(surf, "Growing up", (q.x + 12, q.y + 7), "s", DIM)
        ui.paragraph(surf, "|".join(h) if h else "It is fully grown.", (q.x + 12, q.y + 28, q.w - 24), "s", INK, lead=18)

    def values(self, surf, r, c):
        up, down = PERSONALITIES[c.pers][:2]
        o = self.other
        top = max([c.stat(s) for s in STATS] + ([o.stat(s) for s in STATS] if o else [])) * 1.05
        q = pygame.Rect(r.x, r.y, r.w, 290)
        ui.panel(surf, q, "box", False)
        for k, s in enumerate(STATS):
            y = q.y + 14 + k * 45
            col = (150, 230, 150) if s == up else (250, 160, 150) if s == down else INK
            text(surf, STAT_NAMES[s], (q.x + 14, y), "l", col)
            v = c.stat(s)
            text(surf, str(v), (q.x + 166, y), "l", INK, "right", shadow=EDGE)
            ui.bar(surf, (q.x + 180, y + (2 if o else 8), 250, 10), v / top, (120, 184, 255))
            if o:
                w = o.stat(s)
                ui.bar(surf, (q.x + 180, y + 16, 250, 8), w / top, (250, 170, 110))
                d = v - w
                text(surf, "%+d" % d if d else "same", (q.right - 14, y + 4), "s", (150, 230, 150) if d > 0 else (250, 160, 150) if d < 0 else DIM, "right")
            else:
                p = c.pot[k]
                text(surf, "best" if p == 15 else "great" if p >= 12 else "good" if p >= 8 else "fair" if p >= 4 else "low", (q.right - 14, y + 4), "s", GOLD if p >= 12 else DIM, "right")
        q = pygame.Rect(r.x, r.y + 298, r.w, r.h - 298)
        ui.panel(surf, q, "box", False)
        if o:
            text(surf, c.name, (q.x + 14, q.y + 10), "l", (120, 184, 255))
            text(surf, "compared with", (q.x + 14, q.y + 40), "s", DIM)
            text(surf, o.name, (q.x + 14, q.y + 58), "l", (250, 170, 110))
            text(surf, "Power %d : %d" % (c.power_rating(), o.power_rating()), (q.right - 14, q.y + 12), "l", INK, "right")
        else:
            text(surf, "Potential", (q.x + 14, q.y + 12), "s", DIM)
            ui.stars(surf, c.stars, q.x + 110, q.y + 13)
            text(surf, "Power", (q.x + 14, q.y + 38), "s", DIM)
            text(surf, str(c.power_rating()), (q.x + 110, q.y + 33), "l", GOLD, shadow=EDGE)
            if up:
                text(surf, "%s: more %s, less %s." % (c.pers, STAT_NAMES[up], STAT_NAMES[down]), (q.x + 14, q.y + 66), "s", DIM)

    def moves(self, surf, r, c):
        for k, m in enumerate(c.moves):
            q = pygame.Rect(r.x, r.y + k * 56, 296, 50)
            move_row(surf, q, m["name"], k == self.k, m["pp"])

            def go(k=k):
                if self.k == k and not self.look_only:
                    self.moves_menu()
                self.k = k
            self.zone(q, go)
        move_info(surf, pygame.Rect(r.x + 304, r.y, r.w - 304, 300), c.moves[min(self.k, len(c.moves) - 1)]["name"], c)
        q = pygame.Rect(r.x, r.y + 308, r.w, r.h - 308)
        ui.panel(surf, q, "box", False)
        nxt = [(lv, mv) for lv, mv in _learnset(c.species) if lv > c.level][:3]
        text(surf, "Coming up", (q.x + 12, q.y + 8), "s", DIM)
        for k, (lv, mv) in enumerate(nxt):
            icons.draw(surf, "type_" + MOVES[mv]["type"], (q.x + 12, q.y + 30 + k * 23), 20)
            text(surf, "Level %d: %s" % (lv, mv), (q.x + 38, q.y + 31 + k * 23), "s", INK)
        if not nxt:
            text(surf, "It has learned everything it can by itself.", (q.x + 12, q.y + 32), "s", INK)

    def talents(self, surf, r, c):
        cw = (r.w - 58) // 3
        free = c.free_talents()
        for t, lv in enumerate(TALENT_LEVELS):
            y = r.y + t * 63
            open_ = c.level >= lv
            text(surf, "Lv", (r.x + 20, y + 8), "s", INK if open_ else OFF, "center")
            text(surf, str(lv), (r.x + 20, y + 24), "l", GOLD if t in free else INK if open_ else OFF, "center")
            for o in range(3):
                name, desc, icon = TALENTS[t][o][:3]
                q = pygame.Rect(r.x + 50 + o * (cw + 4), y, cw, 58)
                k = t * 3 + o
                mine = c.talents[t] == o
                ui.panel(surf, q, "gold" if mine else "pick" if k == self.k else "box", False)
                icons.draw(surf, icon, (q.x + 7, q.y + 15), 28, grey=not mine and t not in free)
                ink = INK if mine or t in free else OFF
                ui.paragraph(surf, name, (q.x + 41, q.y + (9 if ui.width(name, "s") > cw - 48 else 18), cw - 46), "s", ink, lead=17)
                if k == self.k:
                    pygame.draw.rect(surf, GOLD, q.inflate(2, 2), 2)

                def go(k=k):
                    if self.k == k and not self.look_only:
                        self.talent()
                    self.k = k
                self.zone(q, go)
        q = pygame.Rect(r.x, r.y + 5 * 63 + 2, r.w, r.bottom - r.y - 5 * 63 - 2)
        ui.panel(surf, q, "box", False)
        name, desc = TALENTS[self.k // 3][self.k % 3][:2]
        text(surf, name, (q.x + 14, q.y + 8), "l", GOLD, shadow=EDGE)
        ui.paragraph(surf, desc, (q.x + 14, q.y + 38, q.w - 28), "s", INK, lead=18)


def _learnset(sp):
    from ..data.species import learnset
    return learnset(sp)


# ---------------------------------------------------------------- learning
class LearnMove(Scene):
    """Four moves are known already: which one makes room? -> on_close(True when learned)."""

    def __init__(self, game, c, mv):
        super().__init__(game)
        self.c, self.mv, self.k = c, mv, 0
        self.anim = creature_gfx.Anim(c.species, c.rare, 2)

    def update(self, dt):
        super().update(dt)
        self.anim.update(dt)

    def act(self, a):
        n = len(self.c.moves) + 1
        if a in ("up", "down"):
            self.k = (self.k + (1 if a == "down" else -1)) % n
            self.sfx("move")
        elif a == "a":
            self.choose(self.k)
        elif a == "b":
            self.choose(n - 1)

    def choose(self, k):
        if k != self.k:
            self.k = k
            self.sfx("move")
            return
        c = self.c
        if k >= len(c.moves):
            def no(i):
                if i == 0:
                    if self.mv not in c.taught:
                        c.taught.append(self.mv)
                    self.close(False)
            self.game.push(ui.Dialogue(self.game, "Leave *%s* for later? You can let %s remember it at any time." % (self.mv, c.name), choices=["Yes, later", "No, wait"], cancel=1), no)
            return
        old = c.moves[k]["name"]

        def yes(i):
            if i == 0:
                if old not in c.taught:
                    c.taught.append(old)
                c.learn(self.mv, k)
                self.sfx("learn")
                self.anim.play("happy")
                self.close(True)
        self.game.push(ui.Dialogue(self.game, "Forget *%s* and learn *%s*?" % (old, self.mv), choices=["Yes", "No"], cancel=1), yes)

    def draw(self, surf):
        self.hot = []
        surf.fill((38, 44, 74))
        c = self.c
        r = ui.window(surf, (30, 24, 900, 592), "%s wants to learn %s" % (c.name, self.mv), "music", None)
        ui.panel(surf, (r.x, r.y, 230, 300), "box", False)
        self.anim.draw(surf, r.x + 115, r.y + 230)
        text(surf, "%s, Lv %d" % (c.name, c.level), (r.x + 115, r.y + 262), "s", INK, "center")
        text(surf, "But four moves are all it can keep in mind.", (r.x + 246, r.y + 2), "s", DIM)
        y = r.y + 26
        for k, m in enumerate(c.moves):
            q = pygame.Rect(r.x + 246, y + k * 55, 290, 50)
            move_row(surf, q, m["name"], k == self.k, m["pp"], "forget?" if k == self.k else None)
            self.zone(q, lambda k=k: self.choose(k))
        q = pygame.Rect(r.x + 246, y + 4 * 55, 290, 44)
        ui.panel(surf, q, "pick" if self.k == len(c.moves) else "box", False)
        text(surf, "Do not learn it now", (q.x + 16, q.y + 9), "l", INK if self.k == len(c.moves) else DIM)
        self.zone(q, lambda: self.choose(len(c.moves)))
        move_info(surf, pygame.Rect(r.x + 548, y, r.right - r.x - 548, 264), self.mv, c, "New")
        if self.k < len(c.moves):
            old, new = MOVES[c.moves[self.k]["name"]], MOVES[self.mv]
            q = pygame.Rect(r.x, r.y + 308, r.w, 160)
            ui.panel(surf, q, "box", False)
            for j, (n, m, x, col) in enumerate(((c.moves[self.k]["name"], old, q.x + 20, (250, 170, 110)), (self.mv, new, q.x + 440, (120, 184, 255)))):
                text(surf, n, (x, q.y + 10), "l", col, shadow=EDGE)
                for l, (lab, v, top) in enumerate((("Power", m["power"], 150), ("Aim", m["acc"] or 100, 100), ("Breaths", m["pp"], 40))):
                    yy = q.y + 46 + l * 24
                    text(surf, lab, (x, yy), "s", DIM)
                    ui.bar(surf, (x + 76, yy + 4, 200, 10), v / top, col)
                    text(surf, str(v or "-"), (x + 290, yy), "s", INK)
                ui.paragraph(surf, m["desc"], (x, q.y + 120, 390), "s", DIM, lead=16)
        ui.hints(surf, self, [("a", "Choose"), ("b", "Not now")], r.right, r.bottom - 26, "right")


class Remember(Scene):
    """Moves it knew once or could know by now."""

    def __init__(self, game, c):
        super().__init__(game)
        self.c = c
        self.list = ui.List(c.reminder(), (46, 100, 400, 460), 50, lambda s, r, m, on: move_row(s, r, m, on), self.choose, gap=5)

    def act(self, a):
        if a == "b":
            self.sfx("back")
            self.close()
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        else:
            self.list.move(a)

    def choose(self, mv):
        def done(ok):
            self.list.set(self.c.reminder())
        if self.c.learn(mv):
            self.sfx("learn")
            done(True)
        else:
            self.game.push(LearnMove(self.game, self.c, mv), done)

    def draw(self, surf):
        self.hot = []
        surf.fill((38, 44, 74))
        r = ui.window(surf, (30, 24, 900, 592), "What %s remembers" % self.c.name, "music", self)
        self.list.draw(surf, self)
        if self.list.item:
            move_info(surf, pygame.Rect(462, 100, 440, 300), self.list.item, self.c)
        else:
            text(surf, "Nothing it does not know already.", (462, 110), "s", DIM)
        ui.hints(surf, self, [("a", "Learn"), ("b", "Back")], r.right, r.bottom - 26, "right")
