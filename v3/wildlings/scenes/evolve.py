"""A Wildling grows up."""
import math
import random

import pygame

from .. import creature_gfx, fx, ui
from ..data.types import TYPE_COLORS
from ..settings import SCREEN_H, SCREEN_W
from ..ui import EDGE, GOLD, INK, Scene, text


class Evolve(Scene):
    """on_close(True when it evolved)."""

    def __init__(self, game, c, target, can_stop=True):
        super().__init__(game)
        self.c, self.target, self.can_stop = c, target, can_stop
        self.old_name = c.name
        self.a = creature_gfx.Anim(c.species, c.rare, 1)
        self.b = creature_gfx.Anim(target, c.rare, 1)
        self.parts = fx.Particles(220)
        self.stage, self.at = 0, 0.0
        self.toast_ok = False
        self.new = []
        game.music("evolve")
        from .. import audio
        audio.cry(c.species)

    def act(self, a):
        if a == "b" and self.stage == 1 and self.can_stop:
            self.stage, self.at = 9, 0.0
            self.sfx("back")
        elif a in ("a", "b") and self.stage in (3, 9) and self.at > 0.8:
            self.leave()

    def tap(self, pos):
        if not super().tap(pos):
            self.act("a")
        return True

    def leave(self):
        ok = self.stage == 3
        if ok and self.new:
            mv = self.new.pop(0)
            if self.c.learn(mv):
                self.sfx("learn")
                self.game.push(ui.Dialogue(self.game, "*%s* learned *%s*!" % (self.c.name, mv)), lambda r: self.leave())
            else:
                from .party import LearnMove
                self.game.push(LearnMove(self.game, self.c, mv), lambda r: self.leave())
            return
        ow = self.game.overworld
        if ow:
            ow.play_music()
        self.close(ok)

    def update(self, dt):
        super().update(dt)
        self.at += dt
        self.a.update(dt)
        self.b.update(dt)
        self.parts.update(dt)
        x, y = SCREEN_W // 2, 330
        if self.stage == 0 and self.at > 1.6:
            self.stage, self.at = 1, 0.0
            self.sfx("evolve")
        elif self.stage == 1:
            if random.random() < dt * 46:
                a = random.uniform(0, math.tau)
                r = 240
                self.parts.add(random.choice(("p_note", "p_star")), x + math.cos(a) * r, y - 60 + math.sin(a) * r * 0.8, -math.cos(a) * 260, -math.sin(a) * 210, 0.85, 24, curve=1.6, light=(60, 50, 20))
            if self.at > 4.2:
                self.stage, self.at = 2, 0.0
                old = self.c.species
                self.new = self.c.evolve(self.target)
                st = self.game.state
                if st:
                    st.see(self.target, self.c.rare)
                    if not st.caught(self.target):
                        st.bump("species")
                    st.dex[self.target][1] += 1
                    st.bump("evolved")
                self.sfx("caught")
                for k in range(40):
                    a = k * math.tau / 40
                    v = random.uniform(160, 420)
                    self.parts.add("p_star", x, y - 60, math.cos(a) * v, math.sin(a) * v, 1.0, 26, drag=1.2, light=(80, 70, 30))
                from .. import audio
                audio.cry(self.target)
        elif self.stage == 2 and self.at > 0.9:
            self.stage, self.at = 3, 0.0
            self.game.music("victory")
            self.b.play("happy")

    def draw(self, surf):
        self.hot = []
        col = TYPE_COLORS[self.c.types[0]]
        surf.fill(tuple(v // 6 + 12 for v in col))
        x, y = SCREEN_W // 2, 330
        for k in range(9):
            r = int((k * 70 + self.t * 60) % 630)
            v = max(0.0, 1 - r / 630)
            pygame.draw.circle(surf, tuple(int(q // 6 + 12 + q * 0.22 * v) for q in col), (x, y - 40), r, 10)
        fx.shadow(surf, x, y + 6, 90, 18, 110)
        white = ("flat", (255, 255, 255), 1.0)
        if self.stage == 0 or self.stage == 9:
            self.a.draw(surf, x, y)
        elif self.stage == 1:
            k = self.at / 4.2
            f = 2 + k * k * 22
            new = math.sin(self.at * f) > 1 - 1.7 * k
            (self.b if new else self.a).draw(surf, x, y, False, white if k > 0.12 else ("flat", (255, 255, 255), 0.5))
        else:
            k = max(0.0, 1 - self.at * 1.4) if self.stage == 2 else 0
            self.b.draw(surf, x, y, False, ("flat", (255, 255, 255), round(k * 4) / 4) if k > 0.12 else None)
        self.parts.draw(surf)
        box = pygame.Rect(60, 470, 840, 110)
        ui.panel(surf, box, "window")
        if self.stage in (0, 1):
            s = "%s begins to sing a new song..." % self.old_name
        elif self.stage == 9:
            s = "%s stopped singing and stays the way it is." % self.old_name
        else:
            s = "%s grew into *%s*!" % (self.old_name, self.target)
        ui.paragraph(surf, s, (box.x + 30, box.y + 28, 780), "l")
        if self.stage == 1 and self.can_stop:
            ui.hints(surf, self, [("b", "Not yet")], box.right - 24, box.bottom - 38, "right")
        elif self.stage in (3, 9) and self.at > 0.8:
            ui.hints(surf, self, [("a", "On we go")], box.right - 24, box.bottom - 38, "right")
