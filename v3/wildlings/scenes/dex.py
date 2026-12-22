"""The Wildex: what the player knows about all Wildlings."""
import pygame

from .. import audio, creature_gfx, fx, icons, ui
from ..data import habitats
from ..data.region import ZONES
from ..data.species import LEGENDARY, SPECIES, dex_order, evo_hint, evolutions, family, previous
from ..data.traits import ABILITIES, abilities
from ..data.types import TYPE_COLORS, TYPES, weaknesses
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text

REWARDS = [      # befriended species -> thanks of Professor Linden
    (5, "Glow Orb", 5), (12, "Study Beads", 1), (25, "Star Orb", 5), (40, "Star Syrup", 2), (55, "Voice Drops", 2), (70, "Shining Star", 1), (90, "Star Syrup", 5), (110, "Shining Star", 2), (130, "Aria Orb", 1), (151, "Sun Disc", 5),
]
COND = {"night": "at night", "day": "by day", "dusk": "at dusk", "dawn": "at dawn", "rain": "in the rain", "storm": "in a storm", "snow": "in the snow", "sunny": "in bright sunshine", "fog": "in the fog", "sand": "in a sandstorm",
        "ash": "when ash falls", "spring": "in spring", "summer": "in summer", "autumn": "in autumn", "winter": "in winter", "water": "on the water", "hidden": "in rustling grass"}
HOW = {   # Wildlings that are not met in the wild
    "Emberkit": "Raised by hand and given to young travellers.", "Puddlet": "Raised by hand and given to young travellers.", "Sproutle": "Raised by hand and given to young travellers.",
}


def where(sp, st):
    """Texts: where one can meet this species."""
    out = []
    for z, cond in habitats.places_of(sp):
        key = z.replace("_in", "")
        name = ZONES[key][0] if key in ZONES else None
        if name is None:
            from ..places import zone_name
            try:
                name = zone_name(key)
            except KeyError:
                name = key
        if key not in st.caves and key not in st.towns and not st.has("dex_all"):
            name = "???"
        words = [COND[w] for w in cond.split() if w in COND] if isinstance(cond, str) else [COND[w] for w in cond if w in COND]
        out.append(name + (" (%s)" % ", ".join(words) if words and name != "???" else ""))
    seen = []
    for o in out:
        if o not in seen:
            seen.append(o)
    if seen.count("???"):
        seen = [s for s in seen if s != "???"] + ["places you have not found yet"]
    if not seen:
        p = previous(sp)
        if sp in HOW:
            seen = [HOW[sp]]
        elif sp in LEGENDARY:
            seen = ["Only songs know that."]
        elif p:
            seen = ["Grows out of %s." % p]
    return seen


class Dex(Scene):
    COLS = 8

    def __init__(self, game, start=None):
        super().__init__(game)
        self.st = game.state
        self.r = pygame.Rect(14, 12, 932, 616)
        self.typ, self.only = None, 0
        self.all = dex_order()
        self.list = ui.List(self.all, (self.r.x + 16, self.r.y + 106, 640, 432), 84, self.cell, self.choose, cols=self.COLS, gap=4)
        if start in self.all:
            self.list.i = self.all.index(start)
            self.list._show()

    def fits(self, n):
        st = self.st
        ok = {0: True, 1: st.seen(n) and not st.caught(n), 2: st.caught(n), 3: not st.caught(n)}[self.only]
        return ok and (not self.typ or st.seen(n) and self.typ in SPECIES[n]["types"])

    def refresh(self):
        self.list.set([n for n in self.all if self.fits(n)])

    def act(self, a):
        if self.list.move(a):
            return
        if a == "b":
            self.sfx("back")
            self.close()
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        elif a in ("l", "journal"):
            self.only = (self.only + 1) % 4
            self.sfx("move")
            self.refresh()
        elif a == "r":
            from .box import TypePicker

            def done(t):
                self.typ = t
                self.refresh()
            self.game.push(TypePicker(self.game), done)

    def drag_by(self, rows):
        self.list.drag(rows)

    def choose(self, n):
        if not self.st.seen(n):
            self.sfx("no")
            return
        self.sfx("ok")
        self.game.push(Entry(self.game, [m for m in self.list.items if self.st.seen(m)], n))

    def cell(self, surf, r, n, on):
        st = self.st
        ui.panel(surf, r, "pick" if on else "box", False)
        num = SPECIES[n]["num"]
        text(surf, "%03d" % num, (r.x + 5, r.y + 2), "s", DIM if st.seen(n) else OFF)
        if st.seen(n):
            c = st.caught(n)
            s, dx, dy = creature_gfx.mini(n, "walk" if on else "idle", self.t if on else 0, False, False, None if c else ("flat", (24, 28, 50), 1.0))
            surf.set_clip(r.inflate(-4, -4))
            surf.blit(s, (r.centerx + dx, r.bottom - 10 + dy))
            surf.set_clip(None)
            if c:
                icons.draw(surf, "check", (r.right - 20, r.y + 3), 16)
            if st.dex[n][2]:
                icons.draw(surf, "star", (r.right - 20, r.y + 20), 16)
        else:
            text(surf, "?", (r.centerx, r.y + 26), "h", OFF, "center")

    def draw(self, surf):
        self.hot = []
        st = self.st
        surf.fill((72, 44, 52))
        r = ui.window(surf, self.r, "Wildex", "dex", self)
        seen, got = len(st.dex), st.caught_count()
        x = r.x
        ui.button(surf, self, (x, r.y, 150, 32), ("All", "Seen only", "Befriended", "Still missing")[self.only], lambda: self.act("l"), size="s")
        ui.button(surf, self, (x + 158, r.y, 120, 32), self.typ.capitalize() if self.typ else "All types", lambda: self.act("r"), size="s")
        text(surf, "Seen %d" % seen, (x + 300, r.y + 8), "s", INK)
        text(surf, "Befriended %d of %d" % (got, len(SPECIES)), (x + 390, r.y + 8), "s", GOLD)
        self.list.draw(surf, self)
        q = pygame.Rect(self.r.x + 666, self.r.y + 106, 250, 432)
        ui.panel(surf, q, "box", False)
        n = self.list.item
        if n and st.seen(n):
            c = st.caught(n)
            s = creature_gfx.icon(n, 128, silhouette=None if c else (24, 28, 50))
            surf.blit(s, (q.centerx - s.get_width() // 2, q.y + 20))
            text(surf, n, (q.centerx, q.y + 160), "l", GOLD, "center", shadow=EDGE)
            t = SPECIES[n]["types"]
            ui.types_row(surf, t, q.centerx - (len(t) * 80 - 6) // 2, q.y + 194)
            y = q.y + 230
            for w in where(n, st)[:4]:
                y = ui.paragraph(surf, w, (q.x + 14, y, q.w - 28), "s", INK, lead=18) + 6
        else:
            text(surf, "Never met", (q.centerx, q.y + 120), "l", OFF, "center")
        y = q.bottom - 66
        nxt = next((k for k in REWARDS if got < k[0]), None)
        if nxt:
            text(surf, "Next thank-you at %d:" % nxt[0], (q.x + 14, y), "s", DIM)
            icons.draw(surf, nxt[1], (q.x + 12, y + 22), 28)
            text(surf, nxt[1] + (" x%d" % nxt[2] if nxt[2] > 1 else ""), (q.x + 46, y + 28), "s", INK)
        ui.bar(surf, (r.x, r.bottom - 14, 380, 8), got / len(SPECIES), (120, 214, 140))
        ui.hints(surf, self, [("a", "Open"), ("l", "Filter"), ("r", "Type"), ("b", "Back")], r.right, r.bottom - 26, "right")


class Entry(Scene):
    """One species in detail."""

    def __init__(self, game, names, n):
        super().__init__(game)
        self.st = game.state
        self.names, self.i = names, names.index(n)
        self.rare = False
        self._new()

    @property
    def n(self):
        return self.names[self.i]

    def _new(self):
        self.anim = creature_gfx.Anim(self.n, self.rare and self.st.dex[self.n][2] > 0, 1)
        if self.st.caught(self.n):
            audio.cry(self.n)

    def act(self, a):
        if a in ("left", "right", "up", "down"):
            self.i = (self.i + (1 if a in ("right", "down") else -1)) % len(self.names)
            self.sfx("move")
            self._new()
        elif a == "a":
            if self.st.caught(self.n):
                self.anim.play("special" if int(self.t) % 2 else "attack")
                audio.cry(self.n)
        elif a == "r" and self.st.dex[self.n][2]:
            self.rare = not self.rare
            self._new()
        elif a == "b":
            self.sfx("back")
            self.close()

    def update(self, dt):
        super().update(dt)
        self.anim.update(dt)

    def draw(self, surf):
        self.hot = []
        st, n = self.st, self.n
        d = SPECIES[n]
        c = st.caught(n)
        surf.fill((72, 44, 52))
        r = ui.window(surf, (14, 12, 932, 616), "%03d  %s" % (d["num"], n), "dex", self)
        left = pygame.Rect(r.x, r.y, 330, 330)
        ui.panel(surf, left, "box", False)
        k = tuple(int(v * 0.4 + 36) for v in TYPE_COLORS[d["types"][0]])
        pygame.draw.ellipse(surf, k, (left.x + 40, left.bottom - 76, 250, 46))
        self.anim.draw(surf, left.centerx, left.bottom - 54, look=None if c else ("flat", (24, 28, 50), 1.0))
        ui.types_row(surf, d["types"], left.x + 14, left.y + 12)
        if st.dex[n][2]:
            icons.draw(surf, "star", (left.right - 40, left.y + 10), 26)
            self.zone((left.right - 60, left.y, 60, 50), lambda: self.act("r"))
        text(surf, "Seen %d   Befriended %d" % (st.dex[n][0], st.dex[n][1]), (left.x + 14, left.bottom + 8), "s", DIM)
        # weak points
        y = left.bottom + 36
        w = weaknesses(d["types"])
        weak = [t for t, v in w.items() if v > 1] if isinstance(w, dict) else [t for t in w]
        q = pygame.Rect(r.x, y, 330, r.bottom - y - 34)
        ui.panel(surf, q, "box", False)
        text(surf, "Weak against", (q.x + 12, q.y + 8), "s", GOLD)
        for i, t in enumerate(weak[:14]):
            icons.draw(surf, "type_" + t, (q.x + 12 + i % 9 * 34, q.y + 32 + i // 9 * 34), 28)
        if c:
            text(surf, "Abilities", (q.x + 12, q.y + 72), "s", GOLD)
            for i, ab in enumerate(abilities(n)):
                text(surf, ab, (q.x + 12 + i % 2 * 156, q.y + 94 + i // 2 * 20), "s", INK)
        # right side
        x = left.right + 14
        q = pygame.Rect(x, r.y, r.right - x, 104)
        ui.panel(surf, q, "box", False)
        ui.paragraph(surf, d["dex"] if c else "You have not learned much about it yet. Befriend one!", (q.x + 14, q.y + 14, q.w - 28), "l" if ui.width(d["dex"], "l") < 980 else "s", INK if c else DIM)
        q = pygame.Rect(x, r.y + 112, r.right - x, 170)
        ui.panel(surf, q, "box", False)
        text(surf, "Where to find it", (q.x + 14, q.y + 8), "s", GOLD)
        y = q.y + 32
        for w_ in where(n, st)[:6]:
            icons.draw(surf, "marker", (q.x + 12, y), 16)
            text(surf, w_, (q.x + 34, y), "s", INK, max_w=q.w - 48)
            y += 22
        q = pygame.Rect(x, r.y + 290, r.right - x, r.bottom - r.y - 324)
        ui.panel(surf, q, "box", False)
        text(surf, "Family", (q.x + 14, q.y + 8), "s", GOLD)
        fam = family(n)
        fx_ = q.x + 20
        stages = []
        todo = [fam[0]]
        while todo:
            stages.append(todo)
            todo = [e for m in todo for e in evolutions(m)]
        step = min(190, (q.w - 40) // max(1, len(stages)))
        for s_, names in enumerate(stages):
            for j, m in enumerate(names):
                yy = q.y + 34 + j * (150 // max(1, len(names)))
                size = 88 if len(names) == 1 else 62
                know = st.seen(m)
                img = creature_gfx.icon(m, size, silhouette=None if st.caught(m) else (24, 28, 50) if know else (52, 58, 90))
                surf.blit(img, (fx_ + s_ * step, yy))
                text(surf, m if know else "???", (fx_ + s_ * step + size // 2, yy + size), "s", GOLD if m == n else INK if know else OFF, "center")
                h = evo_hint(m)
                if h and c:
                    for z, line in enumerate(h[:3]):
                        text(surf, line, (fx_ + s_ * step + 100, yy + 14 + z * 18), "s", DIM, max_w=step - 60)
        items = [("a", "Listen")] if c else []
        if st.dex[n][2]:
            items.append(("r", "Colours"))
        ui.hints(surf, self, items + [("left", "Turn the page"), ("b", "Back")], r.right, r.bottom - 26, "right")


class DexNew(Scene):
    """A new friend: its page is written."""

    def __init__(self, game, c):
        super().__init__(game)
        self.c = c
        self.anim = creature_gfx.Anim(c.species, c.rare, 1)
        self.parts = fx.Particles(80)
        self.anim.play("happy")
        self.sfx("quest_done")
        audio.cry(c.species)

    def update(self, dt):
        super().update(dt)
        self.anim.update(dt)
        self.parts.update(dt)

    def act(self, a):
        if a in ("a", "b") and self.t > 0.6:
            self.close()

    def tap(self, pos):
        self.act("a")
        return True

    def draw(self, surf):
        self.hot = []
        c = self.c
        d = SPECIES[c.species]
        st = self.game.state
        surf.fill((64, 48, 74))
        k = tuple(int(v * 0.45 + 40) for v in TYPE_COLORS[d["types"][0]])
        for i in range(0, 640, 40):
            surf.fill(tuple(int(v * 0.7) for v in k), (0, i, 960, 20))
        fx.add_glow(surf, 270, 310, 220, (50, 46, 40))
        pygame.draw.ellipse(surf, k, (120, 408, 300, 56))
        self.anim.draw(surf, 270, 438)
        r = ui.panel(surf, (470, 70, 450, 470), "window")
        text(surf, "A new page in the Wildex", (r.x + 22, r.y + 16), "s", DIM)
        text(surf, "%03d  %s" % (d["num"], c.species), (r.x + 22, r.y + 38), "h", GOLD, shadow=EDGE)
        ui.types_row(surf, d["types"], r.x + 22, r.y + 84)
        if c.rare:
            icons.draw(surf, "star", (r.right - 60, r.y + 40), 32)
        y = ui.paragraph(surf, d["dex"], (r.x + 22, r.y + 122, r.w - 44), "l", INK) + 14
        for a, b in (("Personality", c.pers), ("Ability", c.ability), ("Size", c.size_word), ("Voice", c.voice_name)):
            text(surf, a, (r.x + 22, y), "s", DIM)
            text(surf, b, (r.x + 140, y), "s", INK)
            y += 22
        ui.paragraph(surf, ABILITIES[c.ability]["desc"], (r.x + 22, y + 4, r.w - 44), "s", DIM)
        ui.stars(surf, c.stars, r.x + 22, r.bottom - 36)
        text(surf, "%d of %d befriended" % (st.caught_count(), len(SPECIES)), (r.right - 22, r.bottom - 36), "s", GOLD, "right")
        ui.hints(surf, self, [("a", "Wonderful!")], 936, 604, "right")


__all__ = ["Dex", "DexNew", "Entry", "REWARDS", "TYPES"]
