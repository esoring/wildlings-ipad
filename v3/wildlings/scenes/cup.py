"""The tournament board of the Chorus Cup."""
import pygame

from .. import fx, land, people_gfx, ui
from ..ui import EDGE, GOLD, INK, OFF, Scene, text

W, H = 196, 54
COLS = (24, 260, 496, 732)
TROPHY = {"Bronze Cup": "trophy:2", "Silver Cup": "trophy:1", "Golden Cup": "trophy:0"}


class Bracket(Scene):
    """field: [(name, look)] of eight, number 0 is the player. won: who is still in after every round."""

    def __init__(self, game, name, field, won, rnd):
        super().__init__(game)
        self.name, self.field, self.won, self.rnd = name, field, won, rnd
        self.back = fx.backdrop("stage")
        self.sfx("cheer")

    def act(self, a):
        if a in ("a", "b", "menu") and self.t > 0.6:
            self.sfx("ok")
            self.close()

    def tap(self, pos):
        self.act("a")
        return True

    @staticmethod
    def spot(col, i):
        """Middle of the box of place i in a column."""
        n = 8 >> col
        return COLS[col] + W // 2, 118 + int((i + 0.5) * 480 / n)

    def draw(self, surf):
        surf.blit(self.back, (-20, 0))
        surf.fill((74, 74, 100), special_flags=pygame.BLEND_RGB_MULT)
        ui.panel(surf, (240, 16, 480, 56), "gold")
        text(surf, "%s: %s" % (self.name, ("round one", "semi-final", "the final", "the winner")[self.rnd]), (480, 26), "h", INK, "center", shadow=EDGE)
        new = min(1.0, self.t / 0.7)
        for col in range(3):
            for i in range(8 >> col):
                x, y = self.spot(col, i)
                x2, y2 = self.spot(col + 1, i // 2)
                on = col + 1 < len(self.won) and self.won[col][i] in self.won[col + 1]
                c = GOLD if on else (96, 100, 140)
                m = (COLS[col] + W + COLS[col + 1]) // 2
                pygame.draw.lines(surf, EDGE, False, [(x + W // 2, y), (m, y), (m, y2), (x2 - W // 2, y2)], 7)
                pygame.draw.lines(surf, c, False, [(x + W // 2, y), (m, y), (m, y2), (x2 - W // 2, y2)], 3)
        for col in range(4):
            for i in range(8 >> col):
                self.box(surf, col, i, new if col == self.rnd else 1.0)
        x, y = self.spot(3, 0)
        fx.add_glow(surf, x, y - 74, 70, (70, 60, 30))
        s = land.things.get(TROPHY[self.name], 0, False, 0)[0]
        surf.blit(s, (x - s.get_width() // 2, y - 40 - s.get_height()))
        if self.t > 0.6:
            ui.panel(surf, (760, 588, 180, 40), "tag", False)
            ui.hints(surf, None, [("a", "On we go!")], 850, 596, "center")

    def box(self, surf, col, i, k):
        x, y = self.spot(col, i)
        r = pygame.Rect(x - W // 2, y - H // 2, W, H)
        who = self.won[col][i] if col < len(self.won) else None
        if who is None:
            ui.panel(surf, r, "glass", False)
            return
        out = col + 1 < len(self.won) and who not in self.won[col + 1]
        up = col == self.rnd < 3 and i < 2                       # the next match of the player
        ui.panel(surf, r, "gold" if up or col == 3 else "off" if out else "row", False)
        if k < 0.5:
            return
        name, look = self.field[who]
        s, dx, dy = people_gfx.walker(look, "down", "wave" if up and who == 0 else "idle", self.t)
        surf.set_clip(r)
        surf.blit(s, (r.x + 28 + dx, r.bottom + 6 + dy))
        surf.set_clip(None)
        text(surf, self.game.state.name if who == 0 else name, (r.x + 54, r.y + 16), "s", OFF if out else GOLD if who == 0 and not up else INK, shadow=EDGE, max_w=W - 60)
