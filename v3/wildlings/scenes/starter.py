"""Three broken crates, three young Wildlings: which one comes to you?"""
import math

import pygame

from .. import audio, creature_gfx, fx, ui
from ..data.species import SPECIES
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

NAMES = ["Emberkit", "Puddlet", "Sproutle"]
WORDS = {
    "Emberkit": ("Warm and brave", "It sneezes sparks and is proud of each of them. Fast and fierce, but it cannot take many hits."),
    "Puddlet": ("Calm and tough", "It has never been in a hurry in its life. Very little can knock it over."),
    "Sproutle": ("Patient and clever", "It smells of wet grass and remembers every face. Balanced in everything it does."),
}
BARS = [("hp", "Health"), ("atk", "Attack"), ("def", "Defence"), ("spd", "Speed")]


class Choose(Scene):
    """on_close(name of the species)."""

    def __init__(self, game, backdrop="sea"):
        super().__init__(game)
        self.pic = fx.backdrop(backdrop)
        self.pic.fill((118, 118, 150), special_flags=pygame.BLEND_RGB_MULT)
        self.i = 1
        self.a = [creature_gfx.Anim(n, False, k * 3) for k, n in enumerate(NAMES)]
        self.open = [0.0, 0.0, 0.0]
        self.parts = fx.Particles(80)
        self.gone = 0.0

    def act(self, a):
        if self.gone or self.t < 0.4:
            return
        if a in ("left", "right"):
            self.go((self.i + (1 if a == "right" else -1)) % 3)
        elif a == "a":
            self.ask(self.i)

    def go(self, i):
        if i != self.i:
            self.i = i
            self.sfx("move")
            self.a[i].play("happy")
            audio.cry(NAMES[i])

    def pick(self, i):
        if self.gone:
            return
        if i == self.i:
            self.ask(i)
        else:
            self.go(i)

    def ask(self, i):
        n = NAMES[i]
        audio.cry(n)
        self.a[i].play("happy")

        def done(k):
            if k == 0:
                self.gone = 0.01
                self.sfx("rare")
                for q in range(26):
                    self.parts.add("p_" + SPECIES[n]["types"][0], self.x(i), 330, math.cos(q) * 150, math.sin(q) * 110 - 60, 1.0, 26, grav=90, spin=3)
        self.game.push(ui.Dialogue(self.game, "*%s* steps towards you. Shall it be your partner?" % n, choices=["Yes, come here!", "Let me think"], cancel=1), done)

    @staticmethod
    def x(i):
        return 170 + i * 310

    def update(self, dt):
        super().update(dt)
        for k, a in enumerate(self.a):
            a.update(dt)
            g = 1.0 if k == self.i else 0.0
            self.open[k] += (g - self.open[k]) * min(1.0, dt * 9)
        self.parts.update(dt)
        if self.gone:
            self.gone += dt
            if self.gone > 1.3:
                self.close(NAMES[self.i])

    def draw(self, surf):
        self.hot = []
        surf.blit(self.pic, (-20, 0))
        text(surf, "Three young Wildlings look at you.", (SCREEN_W // 2, 22), "h", INK, "center", shadow=EDGE)
        for k, n in enumerate(NAMES):
            o = self.open[k]
            x, y = self.x(k), 352 + int(10 * o)
            if self.gone and k != self.i:
                continue
            c = {"FIRE": (120, 66, 26), "WATER": (30, 74, 130), "GRASS": (44, 104, 40)}[SPECIES[n]["types"][0]]
            fx.add_glow(surf, x, y - 60, int(110 + 60 * o), tuple(int(v * (0.35 + 0.65 * o)) for v in c))
            fx.shadow(surf, x, y, 62, 17, 110)
            hop = abs(math.sin(self.t * 3.2)) * 7 * o
            self.a[k].draw(surf, x, y - hop, flip=k == 2)
            self.zone((x - 150, 110, 300, 290), lambda k=k: self.pick(k))
            if k == self.i and not self.gone:
                r = pygame.Rect(x - 78, 78, 156, 40)
                ui.panel(surf, r, "gold", False)
                text(surf, n, (x, r.y + 6), "l", INK, "center", shadow=(120, 70, 20))
                pygame.draw.polygon(surf, GOLD, [(x - 9, r.bottom + 4), (x + 9, r.bottom + 4), (x, r.bottom + 14 + int(math.sin(self.t * 5) * 2))])
        self.parts.draw(surf, 0, 0)
        if self.gone:
            return
        n = NAMES[self.i]
        q = pygame.Rect(110, 418, 740, 172)
        ui.panel(surf, q, "window")
        ui.types_row(surf, SPECIES[n]["types"], q.x + 18, q.y + 16)
        text(surf, WORDS[n][0], (q.x + 122, q.y + 12), "l", GOLD, shadow=EDGE)
        ui.paragraph(surf, WORDS[n][1], (q.x + 18, q.y + 52, 400), "s", INK, lead=23)
        b = SPECIES[n]["base"]
        for k, (key, word) in enumerate(BARS):
            v = b[k] if isinstance(b, (tuple, list)) else b[key]
            y = q.y + 20 + k * 34
            text(surf, word, (q.x + 460, y), "s", DIM)
            ui.bar(surf, (q.x + 540, y + 5, 180, 10), v / 90, (124, 206, 140))
        ui.hints(surf, self, [("left", ""), ("right", "Look"), ("a", "Choose")], q.right - 4, 602, "right")


__all__ = ["Choose", "SCREEN_H"]
