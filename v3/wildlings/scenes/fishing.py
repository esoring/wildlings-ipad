"""Fishing: wait for the float to dip, then reel in, but let go whenever it pulls. -> ("mon", Wildling), ("item", name, n) or None."""
import math
import random

import pygame

from .. import clock, encounters, fx, icons, ui
from ..data.species import SPECIES
from ..settings import DIRS, SCREEN_W, TILE
from ..ui import EDGE, GOLD, INK, LEAF, ROSE, Scene, text

JUNK = [("Driftwood", 24), ("Seashell", 22), ("Kelp", 20), ("Sea Glass", 14), ("Old Coin", 9), ("Pearl", 6), ("Message in a Bottle", 3), ("Tide Pearl", 1.2)]
LAKE = "legato"             # what lives in waters without a list of their own
WATERS = {"chorus": "strand", "embersong": "cinder", "grotto_strand": "strand", "grotto_drift": "driftglass"}


def length(c, rng=random):
    """Centimetres from nose to tail."""
    return max(9, int((sum(SPECIES[c.species]["base"]) / 100) ** 2.4 * 7.5 * c.size ** 3 * rng.uniform(0.85, 1.2)))


class Line:
    """The tug-of-war on the line, without any picture."""

    def __init__(self, power, rng=random):
        self.power, self.rng = power, rng         # power 0: something that does not swim
        self.dist, self.tension = 1.0, 0.25
        self.pull, self.t = False, 1.2

    def update(self, dt, reel):
        """-> "caught", "snap", "away" or None."""
        p = self.power
        self.t -= dt
        if self.t <= 0 and p:
            self.pull = not self.pull
            self.t = self.rng.uniform(0.5, 0.9 + p) if self.pull else self.rng.uniform(0.9, 2.2 - p)
        if reel:
            self.dist -= dt * (0.08 if self.pull else 0.34 - 0.1 * p)
            self.tension += dt * (0.75 + 0.75 * p if self.pull else 0.1)
        else:
            self.dist += dt * (0.05 + 0.12 * p if self.pull else 0.01)
            self.tension -= dt * 0.8
        self.tension = max(0.0, self.tension)
        return "caught" if self.dist <= 0 else "snap" if self.tension >= 1 else "away" if self.dist >= 1.35 else None


class Fishing(Scene):
    opaque = False

    def __init__(self, game):
        super().__init__(game)
        ow = self.ow = game.overworld
        self.st = game.state
        p = ow.player
        dx, dy = DIRS[p.dir]
        far = 2 if ow.area.map.is_water(p.x + dx * 2, p.y + dy * 2) else 1
        self.spot = ((p.x + dx * far) * TILE + 16, (p.y + dy * far) * TILE + 18)
        p.do("fish")
        self.down = False                  # the button is held
        self.dip = 0.0                     # the float bobs for a moment
        self.phase, self.pt = "cast", 0.0
        self.note = ""
        self.line = None
        self.sfx("whistle")

    # ------------------------------------------------------------ what bites
    def go(self, phase, note=""):
        self.phase, self.pt, self.note = phase, 0.0, note
        if phase == "wait":
            quick = 0.5 if self.st.buff_on("fish") else 1.0
            self.bite = random.uniform(1.6, 5.5) * quick
            self.nibble = [t for t in (random.uniform(0.5, 5) for _ in range(2)) if t < self.bite - 0.5]

    def draw_lot(self):
        """The Wildling or thing on the hook."""
        ow, st = self.ow, self.st
        z = ow.wild_zone(ow.zone)
        c = None
        if ow.zone != "prelude" and random.random() < 0.74:          # Grandpa Alder is right: there are no fish in his pond
            x, y = ow.player.x, ow.player.y
            own = encounters.table(z, st.phase, ow.weather, ow.season_here(), True)
            c = ow.make_wild(x, y, z if own else WATERS.get(ow.area.name if ow.area.cave else ow.zone, LAKE), True)
        if c:
            c.mark = c.mark or "fish"
            self.lot = ("mon", c)
            self.cm = length(c)
            return min(0.85, 0.25 + self.cm / 280 + (0.2 if c.rare else 0))
        k = encounters.pick(JUNK)
        self.lot = ("item", k, 1)
        return 0

    # ------------------------------------------------------------ input
    def act(self, a):
        if a == "a":
            self.down = True
            if self.phase == "wait":
                self.sfx("splash")
                self.go("cast", "Too early! Wait until the float goes under.")
            elif self.phase == "bite":
                self.sfx("hit_weak")
                self.line = Line(self.draw_lot())
                self.go("reel")
        elif a in ("b", "menu") and self.phase in ("wait", "cast", "bite"):
            self.sfx("back")
            self.leave(None)

    def release(self, a):
        if a == "a":
            self.down = False

    def leave(self, r):
        self.ow.player.pose = None
        self.close(r)

    # ------------------------------------------------------------ time
    def update(self, dt):
        super().update(dt)
        self.pt += dt
        x, y = self.spot
        parts = self.ow.parts
        if self.phase == "cast" and self.pt > (1.3 if self.note else 0.55):
            self.sfx("splash")
            parts.add("p_WATER", x, y, 0, -60, 0.4, 10, grav=300)
            self.go("wait")
        elif self.phase == "wait":
            if self.nibble and self.pt >= self.nibble[0]:
                self.nibble.pop(0)
                self.dip = 0.25
                self.sfx("blip")
            if self.pt >= self.bite:
                self.sfx("alert")
                self.sfx("splash")
                self.ow.player.show("!", 0.9)
                self.go("bite")
        elif self.phase == "bite" and self.pt > 0.9:
            self.go("cast", "It is gone. And so is the bait.")
        elif self.phase == "reel":
            was = self.line.pull
            r = self.line.update(dt, self.down)
            if self.line.pull and not was:
                self.sfx("splash")
            if self.line.pull and random.random() < dt * 14:
                parts.add("p_WATER", x + random.uniform(-14, 14), y, random.uniform(-50, 50), -90, 0.5, 9, grav=320)
            if r == "caught":
                self.landed()
            elif r:
                self.sfx("break" if r == "snap" else "miss")
                self.go("lost", "The line has *snapped*! Let go when it pulls." if r == "snap" else "It has got *away*.")
        elif self.phase == "lost" and self.pt > 2.2:
            self.leave(None)
        elif self.phase == "landed" and self.pt > 2.4:
            self.leave(self.lot)
        self.dip = max(0.0, self.dip - dt)

    def landed(self):
        self.sfx("item_big")
        if self.lot[0] == "item":
            self.leave(self.lot)
            return
        c = self.lot[1]
        n, best = self.st.fished.get(c.species, [0, 0])
        self.st.fished[c.species] = [n + 1, max(best, self.cm)]
        today = clock.day_number(self.st.clock)
        old = self.st.memory.get("fish_day", [0, 0])
        self.st.memory["fish_day"] = [today, max(self.cm, old[1] if old[0] == today else 0)]
        self.record = self.cm > best and n > 0
        self.go("landed")

    # ------------------------------------------------------------ drawing
    def draw(self, surf):
        self.hot = []
        self.zone((0, 0, SCREEN_W, 640), lambda: (self.act("a"), self.release("a")))
        cx, cy = self.ow.view_at
        px, py = self.ow.player.pixel()
        d = DIRS[self.ow.player.dir]
        tip = (px - cx + d[0] * 26 + (8 if not d[0] else 0), py - cy - 44 + d[1] * 4)
        k = min(1.0, self.pt / 0.5) if self.phase == "cast" else 1.0
        x, y = self.spot[0] - cx, self.spot[1] - cy
        near = 0.0
        if self.phase == "reel":
            near = 1 - max(0.15, min(1.0, self.line.dist))
            x += math.sin(self.pt * (9 if self.line.pull else 3)) * (7 if self.line.pull else 3)
        x, y = tip[0] + (x - tip[0]) * k * (1 - near * 0.6), tip[1] + (y - tip[1]) * k * (1 - near * 0.25) - math.sin(k * math.pi) * 40 * (k < 1)
        sag = 4 if self.phase == "reel" and self.down else 16
        pts = [(tip[0] + (x - tip[0]) * i / 8, tip[1] + (y - tip[1]) * i / 8 + math.sin(i / 8 * math.pi) * sag) for i in range(9)]
        if self.phase not in ("lost", "landed"):
            pygame.draw.lines(surf, (236, 240, 255), False, pts)
            under = self.phase == "bite" or self.phase == "reel" and self.line.pull
            bob = 5 if under else 4 if self.dip else int(math.sin(self.t * 3) * 1.5)
            if k >= 1:
                r = 6 + (self.t * 14) % 14
                pygame.draw.ellipse(surf, (190, 220, 250), (x - r, y - r * 0.4 + 3, r * 2, r * 0.8), 1)
            if not under:
                pygame.draw.circle(surf, EDGE, (int(x), int(y + bob)), 6)
                pygame.draw.circle(surf, (250, 250, 255), (int(x), int(y + bob)), 5)
                surf.fill((226, 70, 70), (int(x) - 4, int(y + bob) - 4, 8, 4))
            else:
                fx.add_glow(surf, x, y, 16, (30, 40, 60))
        self.panel(surf)

    def panel(self, surf):
        r = pygame.Rect(230, 534, 500, 88)
        ph = self.phase
        if ph == "landed":
            c = self.lot[1]
            r = pygame.Rect(230, 500, 500, 122)
            ui.panel(surf, r, "gold")
            from .. import creature_gfx
            surf.blit(creature_gfx.icon(c.species, 96, c.rare), (r.x + 14, r.y + 13))
            text(surf, "A %s!" % c.species, (r.x + 128, r.y + 16), "h", INK, shadow=EDGE)
            text(surf, "%d cm%s" % (self.cm, "  -  your biggest one so far!" if self.record else ""), (r.x + 128, r.y + 62), "l", INK, shadow=EDGE)
            return
        ui.panel(surf, r, "window")
        if ph != "reel":
            t = self.note or {"cast": "And... splash.", "wait": "Wait until the float goes *under*...", "bite": "*NOW!*"}[ph]
            ui.paragraph(surf, t, (r.x + 18, r.y + 12, r.w - 36), "l")
            ui.hints(surf, self, [("a", "Pull!")] + ([("b", "Pack up")] if ph != "lost" else []), r.right - 18, r.bottom - 32, "right")
            return
        ln = self.line
        text(surf, "LET GO!" if ln.pull else "Hold to reel in", (r.x + 18, r.y + 8), "l", ROSE if ln.pull else LEAF, shadow=EDGE)
        ui.keycap(surf, "a", r.right - 60, r.y + 10)
        icons.draw(surf, "fish", (r.x + 16 + int((r.w - 60) * min(1.0, max(0.0, 1 - ln.dist))), r.y + 34), 24)
        ui.bar(surf, (r.x + 20, r.y + 64, r.w - 40, 12), ln.tension, ROSE if ln.tension > 0.72 else GOLD if ln.tension > 0.45 else LEAF)
