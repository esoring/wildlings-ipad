"""The mirror: build, skin, hair and clothes of the player."""
import random

import pygame

from .. import fx, people_gfx, ui
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, GOLD, INK, Scene, text

ROWS = [("body", "Build"), ("skin", "Skin"), ("hair", "Hair"), ("outfit", "Clothes")]
SWATCH = {
    "skin": {"light": (250, 214, 186), "warm": (240, 190, 150), "tan": (214, 158, 112), "brown": (160, 106, 72), "dark": (104, 68, 52)},
    "hair": {"brown": (128, 82, 52), "black": (56, 52, 72), "blond": (240, 206, 112), "red": (212, 92, 52), "silver": (206, 212, 226), "blue": (84, 138, 222), "pink": (244, 142, 186), "green": (100, 180, 112)},
    "outfit": {"red": (224, 74, 70), "blue": (74, 126, 222), "green": (84, 170, 92), "violet": (146, 96, 204), "sun": (246, 192, 72), "rose": (242, 146, 172), "night": (62, 66, 110), "snow": (232, 240, 250),
               "autumn": (206, 122, 60), "champion": (214, 176, 84)},
}
NAMES = {"kit_a": "Short hair", "kit_b": "Long hair", "champion": "champion's coat", "sun": "sunshine", "night": "midnight", "snow": "snow white", "autumn": "autumn leaves"}


class LookEditor(Scene):
    """on_close(look or None). Changes are shown at once and taken back with B."""

    def __init__(self, game, look, title="Mirror", new=False):
        super().__init__(game)
        self.look, self.old, self.title, self.new = look, dict(look), title, new
        self.c = {"body": ["kit_a", "kit_b"], **people_gfx.choices()}
        if game.state is None or not game.state.has("champion"):
            self.c["outfit"] = [o for o in self.c["outfit"] if o != "champion" or look.get("outfit") == o]
        self.i, self.spin, self.pose, self.pose_t = 0, 0.0, "idle", 0.0
        people_gfx.set_player(**look)
        self.back = None

    def act(self, a):
        if a in ("up", "down"):
            self.i = (self.i + (1 if a == "down" else -1)) % 5
            self.sfx("move")
        elif a in ("left", "right") and self.i < 4:
            self.turn(self.i, 1 if a == "right" else -1)
        elif a in ("l", "r"):
            self.dice()
        elif a == "a":
            if self.i < 4:
                self.turn(self.i, 1)
            else:
                self.done()
        elif a == "b":
            self.look.clear()
            self.look.update(self.old)
            people_gfx.set_player(**self.look)
            self.sfx("back")
            self.close(None)

    def turn(self, i, d):
        k = ROWS[i][0]
        o = self.c[k]
        self.pick(i, o[(o.index(self.look[k]) + d) % len(o)] if self.look[k] in o else o[0])

    def pick(self, i, v):
        self.i = i
        self.look[ROWS[i][0]] = v
        people_gfx.set_player(**self.look)
        self.sfx("blip")
        self.pose, self.pose_t = random.choice(("cheer", "wave")), 0.9

    def dice(self):
        for i, (k, _) in enumerate(ROWS):
            self.look[k] = random.choice(self.c[k])
        people_gfx.set_player(**self.look)
        self.sfx("swap")
        self.pose, self.pose_t = "cheer", 0.9

    def done(self):
        self.sfx("ok")
        self.close(self.look)

    def update(self, dt):
        super().update(dt)
        self.spin += dt
        self.pose_t -= dt
        if self.pose_t <= 0:
            self.pose = "idle"

    def draw(self, surf):
        self.hot = []
        if self.back is None:
            self.back = fx.backdrop("meadow0")
        surf.blit(self.back, (-20, 0))
        surf.fill((206, 212, 232), special_flags=pygame.BLEND_RGB_MULT)
        q = ui.window(surf, pygame.Rect(410, 40, 520, 560), self.title, "paint", self)
        # figures on the left: large, walking and the face
        fx.shadow(surf, 205, 520, 74, 18, 90)
        s, dx, dy = people_gfx.fighter("player", "idle", self.t, scale=2.0)
        surf.blit(s, (205 + dx, 520 + dy))
        d = ("down", "left", "up", "right")[int(self.spin / 1.3) % 4]
        w, dx, dy = people_gfx.walker("player", d if self.pose == "idle" else "down", "walk" if self.pose == "idle" else self.pose, self.t, phase=self.t * 1.7 % 1 if self.pose == "idle" else None)
        w2 = pygame.transform.scale(w, (w.get_width() * 2, w.get_height() * 2))
        w2.set_colorkey(w.get_colorkey())
        fx.shadow(surf, 350, 520, 26, 9, 80)
        surf.blit(w2, (350 + dx * 2, 520 + dy * 2))
        ui.panel(surf, (28, 40, 148, 148), "window")
        surf.set_clip((34, 46, 136, 136))
        surf.fill((96, 132, 190), (34, 46, 136, 136))
        p = people_gfx.portrait("player", "happy" if self.pose != "idle" else "neutral")
        surf.blit(p, (102 - p.get_width() // 2, 46 + 136 - p.get_height()))
        surf.set_clip(None)
        y = q.y
        for i, (k, n) in enumerate(ROWS):
            o = self.c[k]
            h = 86
            r = pygame.Rect(q.x, y, q.w, h)
            ui.panel(surf, r, "pick" if self.i == i else "row", False)
            text(surf, n, (r.x + 12, r.y + 4), "s", GOLD if self.i == i else DIM)
            v = self.look[k]
            text(surf, NAMES.get(v, v).capitalize(), (r.right - 12, r.y + 4), "s", INK, "right")
            if k == "body":
                for j, b in enumerate(o):
                    z = pygame.Rect(r.x + 12 + j * 236, r.y + 28, 224, 42)
                    ui.button(surf, self, z, NAMES[b], lambda i=i, b=b: self.pick(i, b), on=v == b)
            else:
                for j, b in enumerate(o):
                    z = pygame.Rect(r.x + 14 + j * 47, r.y + 34, 40, 38)
                    if v == b:
                        pygame.draw.rect(surf, (255, 255, 255), z.inflate(8, 8), 0, 8)
                        pygame.draw.rect(surf, (36, 40, 66), z.inflate(4, 4), 0, 7)
                    pygame.draw.rect(surf, tuple(int(c * 0.72) for c in SWATCH[k][b]), z, 0, 6)
                    pygame.draw.rect(surf, SWATCH[k][b], (z.x, z.y, z.w, z.h - 5), 0, 6)
                    self.zone(z.inflate(7, 12), lambda i=i, b=b: self.pick(i, b))
            y += h + 6
        ui.button(surf, self, pygame.Rect(q.x, 542, 200, 42), "Surprise me", self.dice, icon="swap")
        ui.button(surf, self, pygame.Rect(q.right - 230, 542, 230, 42), "That's me!", self.done, on=self.i == 4, icon="check")


__all__ = ["LookEditor", "SCREEN_W", "SCREEN_H"]
