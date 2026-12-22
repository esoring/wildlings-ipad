"""Special moments that fill the whole screen: a Chime is won, an egg hatches, the night sky, the record shelf."""
import math
import random

import pygame

from .. import audio, creature_gfx, fx, icons, ui
from ..data.region import PLACES
from ..settings import SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

CHIMES = {      # town: (name, colour, what it does)
    "ariamere": ("Tide Chime", (80, 160, 246), "It sounds like a drop falling into a very deep well."), "meadowsong": ("Meadow Chime", (120, 206, 100), "It sounds like wind that has found a wheat field."),
    "chorus": ("Spark Chime", (250, 214, 70), "It sounds like a good idea."), "embersong": ("Ember Chime", (246, 116, 60), "It sounds like the first log on a cold evening."),
    "rondo": ("Iron Chime", (170, 182, 204), "It sounds like a hammer that knows exactly what it wants."), "canticle": ("Dune Chime", (226, 178, 96), "It sounds like footsteps, very far away, coming closer."),
    "cadenza": ("Frost Chime", (160, 226, 250), "It sounds like the moment before the first snowflake lands."), "home": ("Alda's Chime", (214, 160, 250), "It sounds like somebody humming in the next room."),
}
ORDER = ("home", "ariamere", "meadowsong", "chorus", "embersong", "rondo", "canticle", "cadenza")


def draw_chime(surf, x, y, town, size=1.0, t=0.0, grey=False):
    """A glass bell on a ring, in the colour of its town."""
    c = (120, 124, 144) if grey else CHIMES[town][1]
    n = round(math.sin(t * 2.4) * 8)
    m = int(44 * size) + 4               # room beside and above the middle of the ring

    def make():
        s = pygame.Surface((m * 2, m + int(80 * size)), pygame.SRCALPHA)
        _chime(s, m, m // 2, c, size, n / 80)
        return icons.quick(s)
    surf.blit(fx._keep(("chime", c, round(size, 2), n), make), (int(x) - m, int(y) - m // 2))


def _chime(surf, x, y, c, size, sw):
    w = int(30 * size)
    pts = []
    for k in range(13):
        a = k / 12
        half = w * (0.34 + 0.66 * a ** 1.9)
        pts.append((a, half))

    def at(px, py):
        ca, sa = math.cos(sw), math.sin(sw)
        return x + px * ca - py * sa, y + px * sa + py * ca
    h = w * 2.0
    left = [at(-hw, a * h) for a, hw in pts]
    right = [at(hw, a * h) for a, hw in reversed(pts)]
    dark = tuple(int(v * 0.45) for v in c)
    pygame.draw.polygon(surf, dark, left + right)
    inner = [at(-hw + 3 * size, a * h) for a, hw in pts] + [at(hw - 3 * size, a * h - 2) for a, hw in reversed(pts)]
    pygame.draw.polygon(surf, c, inner)
    lite = tuple(min(255, int(v * 0.5 + 140)) for v in c)
    pygame.draw.polygon(surf, lite, [at(-pts[k][1] * 0.62, pts[k][0] * h) for k in range(2, 11)] + [at(-pts[k][1] * 0.36, pts[k][0] * h) for k in range(10, 1, -1)])
    pygame.draw.circle(surf, GOLD, at(0, -5 * size), int(7 * size), max(2, int(3 * size)))
    pygame.draw.line(surf, GOLD, at(-w * 1.02, h), at(w * 1.02, h), max(2, int(5 * size)))
    pygame.draw.circle(surf, dark, at(0, h + 8 * size), int(6 * size))
    pygame.draw.circle(surf, GOLD, at(0, h + 7 * size), int(4 * size))


class ChimeWon(Scene):
    pause_clock = True

    def __init__(self, game, town):
        super().__init__(game)
        self.town = town
        self.parts = fx.Particles(160)
        game.music("evolve")
        self.rung = False

    def update(self, dt):
        super().update(dt)
        if not self.rung and self.t > 0.5:
            self.rung = True
            self.sfx("achieve")
            for i in range(50):
                a = random.random() * math.tau
                v = random.uniform(60, 260)
                self.parts.add(random.choice(("p_star", "p_note")), 480, 250, math.cos(a) * v, math.sin(a) * v - 40, random.uniform(0.8, 1.8), random.choice((16, 24)), grav=80)
        self.parts.update(dt)

    def act(self, a):
        if a in ("a", "b") and self.t > 1.6:
            self.close()

    def tap(self, pos):
        self.act("a")
        return True

    def draw(self, surf):
        self.hot = []
        n, c, d = CHIMES[self.town]
        k = tuple(int(v * 0.22 + 14) for v in c)
        surf.fill(k)
        for i in range(16):
            a = i / 16 * math.tau + self.t * 0.12
            pygame.draw.polygon(surf, tuple(min(255, int(v * 1.35)) for v in k), [(480, 260), (480 + math.cos(a) * 900, 260 + math.sin(a) * 900), (480 + math.cos(a + 0.18) * 900, 260 + math.sin(a + 0.18) * 900)])
        z = min(1.0, self.t * 1.6)
        fx.add_glow(surf, 480, 250, int(190 * z), tuple(int(v * 0.4) for v in c))
        draw_chime(surf, 480, 250 - int(90 * z), self.town, 2.6 * z + 0.05, self.t * (2.6 if self.t < 2.5 else 1.0))
        self.parts.draw(surf, 0, 0)
        if self.t > 0.9:
            text(surf, n, (480, 416), "x", GOLD, "center", shadow=EDGE)
            text(surf, d, (480, 462), "l", INK, "center", shadow=EDGE)
            self.row(surf, 520)
        if self.t > 1.6:
            ui.hints(surf, self, [("a", "Go on")], 936, 604, "right")

    def row(self, surf, y):
        st = self.game.state
        have = set(st.chimes) - set(st.memory.get("stolen", ())) | {"home"}
        for i, t in enumerate(ORDER):
            draw_chime(surf, 480 + (i - 3.5) * 62, y, t, 0.6, self.t + i * 0.4, grey=t not in have)


class Hatch(Scene):
    """An egg cracks and somebody new looks around."""

    def __init__(self, game, c):
        super().__init__(game)
        self.c = c
        self.anim = creature_gfx.Anim(c.species, c.rare, 2)
        self.parts = fx.Particles(120)
        self.open = False
        game.music("evolve")

    def update(self, dt):
        super().update(dt)
        if self.t > 2.4 and not self.open:
            self.open = True
            self.sfx("evolve")
            audio.cry(self.c.species)
            self.anim.play("happy")
            for i in range(46):
                a = random.random() * math.tau
                self.parts.add(random.choice(("p_star", "p_heart", "p_puff")), 480, 300, math.cos(a) * random.uniform(40, 240), math.sin(a) * random.uniform(40, 220), random.uniform(0.6, 1.4), 22, grav=120)
        if self.open:
            self.anim.update(dt)
        self.parts.update(dt)

    def act(self, a):
        if a in ("a", "b") and self.t > 3.4:
            self.close()

    def tap(self, pos):
        self.act("a")
        return True

    def draw(self, surf):
        self.hot = []
        surf.fill((60, 52, 92))
        for i in range(12):
            a = i / 12 * math.tau + self.t * 0.1
            pygame.draw.polygon(surf, (74, 64, 110), [(480, 300), (480 + math.cos(a) * 900, 300 + math.sin(a) * 900), (480 + math.cos(a + 0.24) * 900, 300 + math.sin(a + 0.24) * 900)])
        fx.add_glow(surf, 480, 300, 210, (70, 60, 40))
        pygame.draw.ellipse(surf, (44, 38, 70), (360, 400, 240, 44))
        if not self.open:
            sh = math.sin(self.t * 30) * (6 if 1.0 < self.t % 1.3 or self.t > 1.8 else 0)
            draw_egg(surf, 480 + int(sh), 330, 1.0 + max(0, self.t - 2.1) * 0.4, self.c, min(3, int(self.t / 0.6)))
        else:
            self.anim.draw(surf, 480, 424)
        self.parts.draw(surf, 0, 0)
        if self.open:
            text(surf, "It is a %s!" % self.c.species, (480, 470), "x", GOLD, "center", shadow=EDGE)
            text(surf, "Potential", (420, 526), "s", DIM, "right")
            ui.stars(surf, self.c.stars, 432, 527)
            if self.c.rare:
                icons.draw(surf, "star", (540, 520), 28)
                text(surf, "a rare colour!", (572, 526), "s", GOLD)
        else:
            text(surf, "Something is moving in the egg...", (480, 480), "l", INK, "center", shadow=EDGE)


def draw_egg(surf, x, y, k, c, cracks=0):
    from ..data.types import TYPE_COLORS
    col = TYPE_COLORS[c.types[0]]
    w, h = int(96 * k), int(122 * k)
    r = pygame.Rect(0, 0, w, h)
    r.center = (x, y)
    pygame.draw.ellipse(surf, (60, 46, 60), r.inflate(8, 8))
    pygame.draw.ellipse(surf, (246, 238, 222), r)
    pygame.draw.ellipse(surf, (255, 252, 244), (r.x + w * 0.18, r.y + h * 0.12, w * 0.4, h * 0.36))
    for i, (a, b, s) in enumerate(((0.3, 0.62, 0.2), (0.68, 0.42, 0.16), (0.62, 0.78, 0.22), (0.24, 0.36, 0.12))):
        pygame.draw.ellipse(surf, tuple(int(v * 0.6 + 90) for v in col), (r.x + w * (a - s / 2), r.y + h * (b - s / 2), w * s, h * s))
    pts = [(0.06, 0.52), (0.2, 0.44), (0.32, 0.56), (0.46, 0.45), (0.6, 0.57), (0.74, 0.46), (0.94, 0.54)]
    n = 1 + cracks * 2
    if n > 1:
        pygame.draw.lines(surf, (90, 66, 70), False, [(r.x + a * w, r.y + b * h) for a, b in pts[:n + 1]], 3)


STARS = [      # name, points (0..1), lines, story
    ("The Lyre", [(0.2, 0.2), (0.28, 0.55), (0.5, 0.75), (0.72, 0.55), (0.8, 0.2), (0.42, 0.3), (0.58, 0.3)], [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (2, 6)],
     "The Lyre never sets. The first singer hung it up there, they say, so that everybody could tune by it."),
    ("The Four Voices", [(0.2, 0.3), (0.4, 0.6), (0.6, 0.25), (0.8, 0.6)], [(0, 1), (1, 2), (2, 3)],
     "Spring, summer, autumn, winter: four stars that take turns. Whoever sings shines a little brighter."),
    ("The Thief", [(0.3, 0.2), (0.5, 0.25), (0.65, 0.2), (0.5, 0.5), (0.35, 0.8), (0.68, 0.76), (0.8, 0.42)], [(0, 1), (1, 2), (1, 3), (3, 4), (3, 5), (1, 6)],
     "It wanders from house to house across the whole sky. The other stars count themselves every morning. Not one has ever been missing."),
    ("The Rest", [(0.3, 0.45), (0.7, 0.45), (0.7, 0.55), (0.3, 0.55)], [(0, 1), (1, 2), (2, 3), (3, 0)],
     "A dark spot between four faint stars. The old astronomers wrote next to it: \"Something is missing here. Do not fill it in.\""),
    ("The Big Whiskit", [(0.2, 0.6), (0.3, 0.3), (0.42, 0.48), (0.6, 0.48), (0.72, 0.3), (0.8, 0.6), (0.5, 0.82)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 0)],
     "It has been waiting next to an empty bowl for ten thousand years. It is a very patient constellation. For a Whiskit."),
]


class Framed(Scene):
    """A painted landscape in a golden frame, with somebody very small in it."""

    def __init__(self, game, name, title):
        super().__init__(game)
        from .. import people_gfx
        s = fx.backdrop(name).convert()
        you = people_gfx.walker("player", "up", "idle", 0)[0]
        s.blit(you, (228, 470))
        if game.state.leader():
            c = game.state.leader()
            m = creature_gfx.mini(c.species, "idle", 0, c.rare, True)[0]
            s.blit(m, (176, 478 + you.get_height() - m.get_height()))
        self.pic = pygame.transform.smoothscale(s, (700, 448))
        self.title = title
        self.sfx("achieve")

    def act(self, a):
        if a in ("a", "b") and self.t > 1:
            self.close()

    def draw(self, surf):
        surf.fill((44, 34, 40))
        r = pygame.Rect(130, 66, 700, 448)
        for i, c in ((26, (74, 48, 30)), (22, (186, 136, 62)), (14, (236, 194, 104)), (8, (150, 100, 46)), (3, (40, 28, 26))):
            surf.fill(c, r.inflate(i * 2, i * 2))
        surf.blit(self.pic, r)
        ui.panel(surf, (300, 556, 360, 54), "gold")
        text(surf, self.title, (480, 568), "l", EDGE, "center")


class Stars(Scene):
    """Looking through the telescope."""

    def __init__(self, game):
        super().__init__(game)
        rng = random.Random(3)
        self.dust = [(rng.randrange(SCREEN_W), rng.randrange(SCREEN_H), rng.random()) for _ in range(240)]
        self.i = 0
        st = game.state
        st.bump("stars")
        if st.leader():
            st.leader().add_bond(1)

    def act(self, a):
        if a in ("left", "right"):
            self.i = (self.i + (1 if a == "right" else -1)) % len(STARS)
            self.t = 0
            self.sfx("star")
        elif a in ("b", "a"):
            self.close()

    def draw(self, surf):
        self.hot = []
        surf.fill((14, 16, 40))
        for x, y, b in self.dust:
            k = int(90 + 120 * b * (0.7 + 0.3 * math.sin(self.t * 2 + x)))
            surf.fill((k, k, min(255, k + 40)), (x, y, 2 if b > 0.8 else 1, 2 if b > 0.8 else 1))
        n, pts, lines, story = STARS[self.i]
        p = [(250 + a * 460, 70 + b * 340) for a, b in pts]
        k = min(1.0, self.t * 0.9)
        for j, (a, b) in enumerate(lines):
            u = max(0.0, min(1.0, k * len(lines) - j))
            if u:
                x0, y0 = p[a]
                x1, y1 = p[b]
                pygame.draw.line(surf, (90, 110, 190), (x0, y0), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u), 2)
        for x, y in p:
            fx.add_glow(surf, x, y, 22, (60, 70, 110))
            icons.draw(surf, "p_star", (int(x) - 12, int(y) - 12), 24)
        ui.panel(surf, (120, 470, 720, 120), "window")
        text(surf, n, (480, 482), "l", GOLD, "center", shadow=EDGE)
        ui.paragraph(surf, story, (146, 514, 668), "s", INK, align="center")
        ui.hints(surf, self, [("left", "Turn"), ("right", "Turn"), ("b", "Back")], 936, 604, "right")


TRACKS = {      # what the gramophone can play once the player has heard it in its place
    "route": "Allegro Road", "forest": "Under the Leaves", "marsh": "The Slow Water", "autumn": "Amber Waltz", "desert": "Nothing but Sand", "snow": "White Breath", "coast": "Salt and Gulls", "volcano": "Crescendo",
    "prelude": "Prelude", "ariamere": "Ariamere", "meadowsong": "Meadowsong", "chorus": "Port Chorus", "embersong": "Embersong", "rondo": "Rondo", "canticle": "Canticle", "cadenza": "Cadenza", "cantor": "Old Cantor",
    "cafe": "Two Cups, Please", "undersong": "The Undersong", "refrain": "The Fifth Verse", "title": "Song of Lirien",
}


class Records(Scene):
    """The gramophone: music for the house."""
    opaque = False

    def __init__(self, game):
        super().__init__(game)
        st = game.state
        z = {"town_" + k: k for k in PLACES}
        from ..data.region import TOWN_ZONE, ZONES
        have = {"title"}
        for n in st.played_scenes:
            k = z.get(n)
            have.add(TOWN_ZONE[k][0] if k else ZONES[n][2] if n in ZONES else "")
        self.items = [k for k in TRACKS if k in have]
        self.list = ui.List(self.items, (260, 140, 440, 340), 44, self.row, self.choose, gap=4)

    def row(self, surf, r, k, on):
        ui.panel(surf, r, "pick" if on else "box", False)
        icons.draw(surf, "music", (r.x + 8, r.y + 8), 28)
        text(surf, TRACKS[k], (r.x + 48, r.y + 9), "l", INK if on else DIM)
        if self.game.overworld and self.game.overworld.scene_music == k:
            icons.draw(surf, "note", (r.right - 40, r.y + 8), 28)

    def choose(self, k):
        self.game.music(k)
        self.game.state.memory["record"] = k
        self.sfx("ok")

    def act(self, a):
        if a == "b":
            self.close()
        elif a == "a" and self.list.item:
            self.choose(self.list.item)
        else:
            self.list.move(a)

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 120)
        r = ui.window(surf, (240, 70, 480, 480), "Records", "music", self)
        self.list.draw(surf, self)
        ui.hints(surf, self, [("a", "Play"), ("b", "Back")], r.right, r.bottom - 26, "right")
