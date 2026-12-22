"""The credits: everybody walks home, straight through the whole year."""
import math

import pygame

from .. import creature_gfx, fx, icons, people_gfx, ui
from ..data.cast import look_of
from ..data.region import PLACES
from ..data.species import SPECIES
from ..settings import SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text
from .menu import play_time

GAP, SPEED = 86, 165
ACTS = [        # backdrop, who walks past (None = a gap, "!" = in a hurry), headline, lines
    ("meadow0", ["basil", "Fluffin", "linden", "barley", "Sproutle", "rye"], "The Stolen Song", ["A story in three voices,", "made for one player in particular."]),
    ("sea", ["maren", "Rapidotter", "brine", "Gullip", "volta", "Boltpup"], "The Land", ["Eight towns, one lake, four corners", "and exactly one season for each of them."]),
    ("forest1", ["tamsin", "Fawnlet", "juniper", "Hootle", "Budlet", "Mossnail"], "The Wildlings", ["151 of them. Tamsin has counted.", "Twice."]),
    ("city", ["quill", None, None, "pip", "Magpix", "Trillet"], "The Calling Cards", ["No treasure was harmed.", "One piece of cake is still missing."]),
    ("volcano", ["brasa", "Salamini", "tolland", "Coalump", "sefa", "Fennik"], "Heating, hammers and sand", ["The halls are open again.", "Please wipe your feet."]),
    ("autumn", ["presto!", "Whiskit!", None, None, None, None, None, None, "largo", "Mossnail"], "Haste and leisure", ["Presto and Largo.", "Largo will be along in a moment."]),
    ("meadow3", ["isolde", "Snowpuff", "coda", "Shellmoss", "reverie", "Pengwee"], "Silence", ["With kind permission of the snow."]),
    ("refrain", ["orrin", "Nullaby", "sordina", None, "Lyrawyn"], "The Song of Lirien", ["Spring, summer, autumn, winter", "and one rest."]),
]


class Credits(Scene):
    pause_clock = True
    toast_ok = False

    def __init__(self, game):
        super().__init__(game)
        self.i = 0
        self.at = 0.0           # seconds into this act
        self.fast = 1.0
        self.pic, self.old, self.mix = fx.backdrop(ACTS[0][0]), None, 1.0
        st = game.state
        self.cast = [a[1] for a in ACTS] + [[None, "player"] + [c.species for c in st.party]]
        game.music("title")

    @property
    def over(self):
        return self.i >= len(ACTS)

    def update(self, dt):
        dt *= self.fast
        self.at += dt
        self.mix = min(1.0, self.mix + dt * 1.2)
        row = self.cast[min(self.i, len(ACTS))]
        if not self.over and self.at * SPEED > SCREEN_W + 80 + GAP * len(row):
            self.i += 1
            self.at = 0.0
            self.old, self.mix = self.pic, 0.0
            self.pic = fx.backdrop(ACTS[self.i][0] if not self.over else "meadow1")

    def act(self, a):
        if self.over:
            if self.at > 2.5:
                self.close()
        elif a in ("b", "menu"):
            self.i, self.at = len(ACTS), 0.0
            self.old, self.mix, self.pic = self.pic, 0.0, fx.backdrop("meadow1")
        elif a == "a":
            self.fast = 1.0 if self.fast > 1 else 4.0

    def tap(self, pos):
        self.act("a")

    def walker(self, surf, who, x, y):
        fast = who.endswith("!")
        who = who.rstrip("!")
        if who in SPECIES:
            rare = self.over and next((c.rare for c in self.game.state.party if c.species == who), False)
            s, dx, dy = creature_gfx.mini(who, "walk", self.t * (1.6 if fast else 1.0), rare, True)
            if who == "Lyrawyn":
                y -= 170 + math.sin(self.t * 2) * 14
        else:
            s, dx, dy = people_gfx.walker("player" if who == "player" else look_of(who), "right", "run" if fast else "walk", self.t * (1.5 if fast else 0.8))
        w, h = s.get_size()
        s = pygame.transform.scale(s, (w * 2, h * 2))
        s.set_colorkey(0)
        if y > 500:
            fx.shadow(surf, x, y, 40, 11)
        surf.blit(s, (int(x + dx * 2), int(y + dy * 2)))

    def draw(self, surf):
        self.hot = []
        pan = int(20 + 20 * math.sin(self.t * 0.15))
        if self.mix < 1.0 and self.old:
            surf.blit(self.old, (-pan, 0))
            self.pic.set_alpha(int(255 * self.mix))
        surf.blit(self.pic, (-pan, 0))
        self.pic.set_alpha(None)
        row = self.cast[min(self.i, len(ACTS))]
        for k, who in enumerate(row):
            if who:
                hurry = 1.5 if who.endswith("!") else 1.0
                x = self.at * SPEED * hurry - 60 - k * GAP
                if self.over:           # the player's own team comes to a halt in the middle
                    x = min(x, SCREEN_W // 2 + GAP * (len(row) / 2 - k))
                if -120 < x < SCREEN_W + 120:
                    self.walker(surf, who, x, 548 + (k % 2) * 14)
        k = min(1.0, self.at * 1.4)
        if self.over:
            self.last(surf, k)
        else:
            _, _, head, lines = ACTS[self.i]
            y = 64 - int((1 - k) * 30)
            ui.panel(surf, (230, y - 18, 500, 92 + 34 * len(lines)), "glass")
            text(surf, head, (SCREEN_W // 2, y), "x", GOLD, "center", shadow=EDGE)
            for i, l in enumerate(lines):
                text(surf, l, (SCREEN_W // 2, y + 62 + i * 34), "l", INK, "center", shadow=EDGE)
            ui.hints(surf, self, [("a", "Faster" if self.fast == 1 else "Slower"), ("b", "Skip")], 936, 608, "right")

    def last(self, surf, k):
        st = self.game.state
        r = pygame.Rect(180, 40, 600, 300)
        ui.panel(surf, r, "glass")
        text(surf, "Thank you for playing.", (480, 60), "x", GOLD, "center", shadow=EDGE)
        text(surf, "And for listening.", (480, 112), "l", INK, "center", shadow=EDGE)
        a, b = st.score
        rows = [("clock", "On the road", play_time(st.time)), ("dex", "Wildlings befriended", "%d of %d" % (st.caught_count(), len(SPECIES))), ("town", "Towns visited", "%d of %d" % (sum(t in st.towns for t in PLACES), len(PLACES))),
                ("mask", "%s against Rubato" % st.name, "%d : %d" % (a, b)), ("star", "Longest rest", "one breath")]
        for i, (ic, n, v) in enumerate(rows):
            if self.at > 0.5 + i * 0.35:
                y = 160 + i * 34
                icons.draw(surf, ic, (r.x + 40, y - 2), 28)
                text(surf, n, (r.x + 84, y), "s", DIM)
                text(surf, v, (r.right - 44, y - 4), "l", INK, "right")
        if self.at > 2.5:
            ui.hints(surf, self, [("a", "The land goes on singing")], 936, 608, "right")
