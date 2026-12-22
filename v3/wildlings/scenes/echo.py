"""Little games of skill: repeating a melody, and stopping a needle at the right moment."""
import math
import random

import pygame

from .. import icons, settings, ui
from ..settings import DIRS, SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

COLORS = {"up": (250, 206, 90), "right": (240, 116, 106), "down": (104, 200, 140), "left": (108, 160, 250)}
ORDER = ("up", "right", "down", "left")
PLACE = {"up": (0, -1), "right": (1, 0), "down": (0, 1), "left": (-1, 0)}


class Echo(Scene):
    """Listen and repeat, one note more each time -> on_close(number of notes, or None if stopped at once).

    song: a fixed melody (for the stories), None in it is a rest: then the right thing is to do nothing;
    goal: enough notes to finish."""
    opaque = False

    def __init__(self, game, title="Echo", tone="piano", song=None, goal=None, tries=1, start=3):
        super().__init__(game)
        self.title, self.tone, self.goal, self.tries = title, tone, goal, tries
        self.fixed = list(song) if song else None
        self.song = self.fixed[:start] if self.fixed else [random.choice(ORDER) for _ in range(start)]
        self.pos, self.mode, self.wait = 0, "ready", 0.8
        self.lit, self.lit_t = None, 0.0
        self.rest = 0.0                      # how far a rest has gone, 0..1
        self.best = 0
        self.msg = "Listen..."
        self.pops = []

    def note(self, d):
        self.lit, self.lit_t = d, 0.3
        if d is None:
            return
        self.sfx("note_%s" % d)
        self.pops.append([d, 0.0])

    def act(self, a):
        if self.mode == "end":
            if a in ("a", "b"):
                self.close(self.best)
            return
        if a == "b":
            self.close(self.best if self.best else None)
        elif a in DIRS and self.mode == "play":
            self.press(a)

    def press(self, d):
        if self.mode != "play":
            return
        self.note(d)
        if d != self.song[self.pos]:
            self.tries -= 1
            self.game.sfx("no")
            if self.tries > 0:
                self.mode, self.wait, self.pos = "ready", 1.1, 0
                self.msg = "Not quite. Listen once more..." if self.song[self.pos] else "That was the rest. Let it be."
            else:
                self.finish(False)
            return
        self.right()

    def right(self):
        self.pos, self.rest = self.pos + 1, 0.0
        if self.pos == len(self.song):
            self.best = len(self.song)
            if self.goal and self.best >= self.goal or self.fixed and self.best >= len(self.fixed):
                self.finish(True)
                return
            self.song.append(self.fixed[len(self.song)] if self.fixed else random.choice(ORDER))
            self.mode, self.wait, self.pos = "ready", 0.9, 0
            self.msg = random.choice(("Lovely!", "Beautiful!", "Go on!", "You have an ear for it!"))

    def finish(self, won):
        self.mode = "end"
        self.msg = "Wonderful! The whole melody!" if won else "The melody had %d notes. You managed %d." % (len(self.song), self.best) if self.best else "Oops. Music takes practice."
        self.game.sfx("achieve" if won else "back")

    def update(self, dt):
        super().update(dt)
        self.lit_t -= dt
        if self.lit_t <= 0:
            self.lit = None
        for p in self.pops:
            p[1] += dt
        self.pops = [p for p in self.pops if p[1] < 0.6]
        if self.mode == "play" and self.song[self.pos] is None:
            self.rest += dt / 1.1
            if self.rest >= 1:
                self.right()
        elif self.mode in ("ready", "show"):
            self.wait -= dt
            if self.wait <= 0:
                if self.mode == "ready":
                    self.mode, self.pos = "show", 0
                if self.pos < len(self.song):
                    self.note(self.song[self.pos])
                    self.wait = max(0.3, 0.56 - len(self.song) * 0.018) if self.song[self.pos] else 0.9
                    self.pos += 1
                else:
                    self.mode, self.pos = "play", 0
                    self.msg = "Your turn!"

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 120)
        r = ui.window(surf, (230, 60, 500, 520), self.title, "music", self)
        text(surf, self.msg, (r.centerx, r.y + 2), "l", GOLD, "center", shadow=EDGE)
        cx, cy = r.centerx, r.y + 222
        for d in ORDER:
            px, py = PLACE[d]
            on = self.lit == d
            q = pygame.Rect(0, 0, 104, 104)
            q.center = (cx + px * 112, cy + py * 112)
            c = COLORS[d]
            col = c if on else tuple(int(v * 0.5) for v in c)
            ui._shape(surf, q.inflate(6, 6), 3, EDGE)
            ui._shape(surf, q, 3, tuple(min(255, v + 40) for v in col))
            ui._shape(surf, q.inflate(-8, -8), 2, col)
            pts = {"up": [(0, -20), (22, 16), (-22, 16)], "down": [(0, 20), (22, -16), (-22, -16)], "left": [(-20, 0), (16, -22), (16, 22)], "right": [(20, 0), (-16, -22), (-16, 22)]}[d]
            pygame.draw.polygon(surf, (255, 255, 255) if on else tuple(min(255, v + 80) for v in col), [(q.centerx + a, q.centery + b) for a, b in pts])
            self.zone(q.inflate(8, 8), lambda d=d: self.press(d))
        k = self.rest if self.mode == "play" else 1 - self.wait / 0.9 if self.mode == "show" and self.pos and self.song[self.pos - 1] is None else 0
        if k > 0:                            # a rest: a ring that closes by itself
            pygame.draw.circle(surf, (70, 78, 120), (cx, cy), 40, 6)
            pygame.draw.arc(surf, GOLD, (cx - 40, cy - 40, 80, 80), math.pi / 2 - math.tau * k, math.pi / 2, 6)
        icons.draw(surf, "moon" if k > 0 else "note", (cx - 24, cy - 24), 48, grey=self.mode != "play" and k <= 0)
        for d, t in self.pops:
            px, py = PLACE[d]
            k = int(t * 90)
            icons.draw(surf, "p_note", (cx + px * 112 - 12 + int(math.sin(t * 9) * 8), cy + py * 112 - 60 - k), 24)
        n = len(self.song)
        w = min(26, 420 // max(1, n))
        for i in range(n):
            done = i < self.pos if self.mode in ("play", "show") else self.mode == "end" and i < self.best
            h = 8 if self.song[i] else 2
            surf.fill(GOLD if done else (70, 78, 120), (r.centerx - n * w // 2 + i * w + 2, r.bottom - 34 - h, w - 6, h))
        ui.hints(surf, self, [("b", "Stop")] if self.mode != "end" else [("a", "Done")], r.right, r.bottom - 24, "right")


class Timing(Scene):
    """A needle swings to and fro: stop it in the green, several times -> on_close(points 0..3 per round)."""
    opaque = False

    def __init__(self, game, title, rounds=3, speed=1.0, words=("Stop!", "Again!", "Once more!"), icon="star", item=None):
        super().__init__(game)
        self.title, self.rounds, self.speed, self.words, self.icon, self.item = title, rounds, speed, words, icon, item
        self.n, self.pts, self.k = 0, [], 0.0
        self.goal = random.uniform(0.25, 0.75)
        self.hold, self.last = 0.0, None

    def act(self, a):
        if a == "a" and self.t > 0.25:
            if self.n >= self.rounds:
                self.close(sum(self.pts))
            elif self.hold <= 0:
                d = abs(self.k - self.goal)
                p = 3 if d < 0.035 else 2 if d < 0.09 else 1 if d < 0.17 else 0
                self.pts.append(p)
                self.last = ("Perfect!", "Good!", "Almost!", "Missed!")[3 - p]
                self.sfx("harmony" if p == 3 else "ok" if p else "no")
                self.hold = 0.9
        elif a == "b" and self.n == 0 and self.hold <= 0:
            self.close(None)

    def tap(self, pos):
        if not super().tap(pos):
            self.act("a")
        return True

    def update(self, dt):
        super().update(dt)
        if self.hold > 0:
            self.hold -= dt
            if self.hold <= 0:
                self.n += 1
                self.goal = random.uniform(0.18, 0.82)
            return
        if self.n < self.rounds:
            v = self.speed * (0.8 + self.n * 0.22)
            self.k = 0.5 - 0.5 * math.cos(self.t * v * 2.6)

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 110)
        r = ui.window(surf, (200, 170, 560, 280), self.title, self.icon, self if self.n == 0 else None)
        if self.item:
            icons.draw(surf, self.item, (r.centerx - 32, r.y), 64)
        end = self.n >= self.rounds
        s = "That makes %d of %d points." % (sum(self.pts), self.rounds * 3) if end else self.last if self.hold > 0 else self.words[self.n % len(self.words)]
        text(surf, s, (r.centerx, r.y + 72), "l", GOLD, "center", shadow=EDGE)
        b = pygame.Rect(r.x + 20, r.y + 112, r.w - 40, 34)
        surf.fill(EDGE, b.inflate(6, 6))
        surf.fill((70, 40, 60), b)
        for w, c in ((0.17, (190, 130, 60)), (0.09, (120, 170, 80)), (0.035, (110, 230, 130))):
            x0, x1 = max(0.0, self.goal - w), min(1.0, self.goal + w)
            surf.fill(c, (b.x + int(x0 * b.w), b.y, int((x1 - x0) * b.w), b.h))
        x = b.x + int(self.k * b.w)
        surf.fill(EDGE, (x - 4, b.y - 8, 8, b.h + 16))
        surf.fill(INK, (x - 2, b.y - 6, 4, b.h + 12))
        for i in range(self.rounds):
            p = self.pts[i] if i < len(self.pts) else -1
            icons.draw(surf, "star" if p == 3 else "chime" if p == 2 else "note" if p == 1 else "star_off", (r.centerx - self.rounds * 20 + i * 40, r.y + 160), 32, grey=p <= 0)
        ui.hints(surf, self, [("a", "Done" if end else "Stop the needle")], r.right, r.bottom - 26, "right")


__all__ = ["Echo", "Timing", "DIM", "SCREEN_H", "SCREEN_W", "settings"]
