"""Everybody who walks around: the player, friends, townspeople and Wildlings."""
import math
import random
from functools import cached_property

import pygame

from . import creature_gfx, fx, icons, land, people_gfx, ui
from .settings import DIRS, OPPOSITE, TILE

WALK, RUN, SNEAK = 0.205, 0.118, 0.36        # seconds for one tile
EMOTES = {"!": "bang", "?": "ask", "...": "dots"}


def toward(ax, ay, bx, by):
    """Direction from one tile to another."""
    dx, dy = bx - ax, by - ay
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


class Actor:
    """Something that stands on a tile and walks from tile to tile."""
    solid = True
    kind = "person"

    def __init__(self, x, y, d="down", look="man", name="", id_=""):
        self.x, self.y, self.dir = x, y, d
        self.px, self.py = x, y              # tile it comes from
        self.k = 1.0                         # way to the tile, 0..1
        self.time = WALK
        self.look, self.name, self.id = look, name, id_
        self.t = random.random() * 3
        self.steps = random.random()         # walking cycle
        self.path = []
        self.after = None                    # called when the path is done
        self.stuck = 0.0
        self.emote, self.emote_t = None, 0.0
        self.pose = None                     # wave cheer sad sit fish hold
        self.pose_t = 0.0
        self.alpha = 255
        self.hidden = False
        self.hop = 0.0
        self.fade = 0                        # new in a scene: becomes visible at this speed
        self.ghost = False                   # walks through others (scripts)
        self.swim = False
        self.tag = None                      # free text over the head
        self.gone = False
        self.run = False
        self.bob = 0.0

    # ---------------------------------------------------------------- place
    @property
    def moving(self):
        return self.k < 1.0

    def pixel(self):
        """Ground point in map pixels."""
        k = self.k
        return ((self.px + (self.x - self.px) * k) * TILE + 16, (self.py + (self.y - self.py) * k) * TILE + 28)

    def put(self, x, y, d=None):
        self.x = self.px = x
        self.y = self.py = y
        self.k = 1.0
        self.path = []
        if d:
            self.dir = d

    def face(self, x, y):
        if (x, y) != (self.x, self.y):
            self.dir = toward(self.x, self.y, x, y)

    def step(self, d, time=WALK):
        """Start walking one tile (the caller has checked the way)."""
        dx, dy = DIRS[d]
        self.dir = d
        self.px, self.py = self.x, self.y
        self.x += dx
        self.y += dy
        self.k = 0.0
        self.time = time

    def show(self, emote, time=1.3):
        self.emote, self.emote_t = emote, time

    def do(self, pose, time=0.0):
        """A pose; time 0 holds it until the next step."""
        self.pose, self.pose_t = pose, time or 1e9
        self.t = 0.0

    # ---------------------------------------------------------------- life
    def update(self, dt, ow):
        self.t += dt
        if self.emote:
            self.emote_t -= dt
            if self.emote_t <= 0:
                self.emote = None
        if self.pose:
            self.pose_t -= dt
            if self.pose_t <= 0:
                self.pose = None
        if self.hop > 0:
            self.hop = max(0.0, self.hop - dt)
        if self.fade:
            self.alpha = min(255, self.alpha + self.fade * dt)
            if self.alpha == 255:
                self.fade = 0
        if self.k < 1.0:
            self.k = min(1.0, self.k + dt / self.time)
            self.steps = (self.steps + dt / self.time * 0.5) % 1.0
            if self.k >= 1.0:
                self.arrived(ow)
        if self.k >= 1.0 and self.path:
            self.next_step(ow)

    def next_step(self, ow):
        nx, ny = self.path[0]
        d = toward(self.x, self.y, nx, ny)
        if not self.ghost and ow.blocked_by(nx, ny, self):
            self.stuck += 1 / 30
            self.dir = d
            if self.stuck > 1.2:             # somebody will not make room: walk through
                self.stuck = 0.0
            else:
                return
        self.stuck = 0.0
        self.path.pop(0)
        self.pose = None
        self.step(d, RUN if self.run else self.pace())

    def pace(self):
        return WALK

    def arrived(self, ow):
        if not self.path and self.after:
            f, self.after = self.after, None
            f()

    def go(self, path, after=None, run=False):
        self.path, self.after, self.run = list(path), after, run
        if not self.path and after:
            self.after = None
            after()

    # ---------------------------------------------------------------- picture
    def sprite(self):
        if self.pose:
            return people_gfx.walker(self.look, self.dir if self.pose in ("fish", "sit") else "down", self.pose, self.t)
        if self.moving:
            return people_gfx.walker(self.look, self.dir, "run" if self.time < 0.15 else "sneak" if self.time > 0.3 and self.kind == "player" else "walk", self.t, self.steps)
        return people_gfx.walker(self.look, self.dir, "idle", self.t)

    def height(self):
        return 58

    def draw(self, surf, cx, cy, ow):
        if self.hidden:
            return
        gx, gy = self.pixel()
        x, y = int(gx - cx), int(gy - cy)
        if self.hop > 0:
            y -= int(math.sin(min(1.0, self.hop / 0.34) * math.pi) * 12)
        s, dx, dy = self.sprite()
        if self.alpha < 255:
            s = s.convert_alpha() if s.get_bitsize() == 8 else s
            s = s.copy()
            s.fill((255, 255, 255, self.alpha), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(s, (x + dx, y + dy))
        return s, x + dx, y + dy

    def draw_over(self, surf, cx, cy, ow):
        """Bubbles above the head."""
        if self.hidden or not self.emote:
            return
        gx, gy = self.pixel()
        bubble(surf, int(gx - cx), int(gy - cy) - self.height(), self.emote, self.emote_t)


def bubble(surf, x, y, what, t=1.0):
    """Little speech bubble with a sign, a note, a heart or an icon."""
    y -= 34 - int(max(0.0, t - 1.15) * 40)
    r = pygame.Rect(x - 17, y, 34, 30)
    for q, c in ((r, (40, 44, 70)), (r.inflate(-4, -4), (250, 250, 255))):
        surf.fill(c, q.inflate(-4, 0))
        surf.fill(c, q.inflate(0, -4))
    pygame.draw.polygon(surf, (40, 44, 70), [(x - 6, y + 29), (x + 6, y + 29), (x, y + 37)])
    pygame.draw.polygon(surf, (250, 250, 255), [(x - 4, y + 27), (x + 4, y + 27), (x, y + 33)])
    if what in ("!", "?"):
        ui.text(surf, what, (x + 1, y + 1), "l", (216, 62, 70) if what == "!" else (70, 100, 200), "center")
    elif what == "...":
        for i in range(3):
            if int(t * 4) % 4 != i:
                surf.fill((70, 76, 110), (x - 10 + i * 8, y + 13, 5, 5))
    else:
        icons.draw(surf, what, (x - 11, y + 4), 22)


class Person(Actor):
    """Someone of the world with a little life of their own: strolls, looks around, turns to the player."""

    def __init__(self, x, y, d="down", look="man", name="", id_="", wander=0, still=False):
        super().__init__(x, y, d, look, name, id_)
        self.home = (x, y)
        self.rest = d
        self.wander, self.still = wander, still
        self.wait = random.uniform(1, 4)
        self.busy = False                    # a script holds this person
        self.umbrella = None                 # colour number of an open umbrella
        self.greeted = False

    def update(self, dt, ow):
        super().update(dt, ow)
        if self.busy or self.moving or self.path or self.pose:
            return
        self.wait -= dt
        near = abs(ow.player.x - self.x) + abs(ow.player.y - self.y)
        if near <= 2 and not self.still:
            if self.wait < 1.0:
                self.wait = 1.0
            if self.t % 1.0 < 0.5:
                self.face(ow.player.x, ow.player.y)
            return
        if self.wait > 0:
            return
        self.wait = random.uniform(1.4, 4.5)
        if self.wander:
            d = random.choice(tuple(DIRS))
            nx, ny = self.x + DIRS[d][0], self.y + DIRS[d][1]
            if max(abs(nx - self.home[0]), abs(ny - self.home[1])) <= self.wander and ow.can_walk(self, nx, ny):
                self.step(d, 0.3)
                return
            self.dir = d
        elif not self.still and random.random() < 0.6:
            self.dir = random.choice(tuple(DIRS))
        else:
            self.dir = self.rest


class Player(Actor):
    kind = "player"

    def __init__(self, x, y, d="down"):
        super().__init__(x, y, d, "player", "", "player")
        self.trail = []                      # tiles the player left, newest last
        self.sneaking = False
        self.boat = False
        self.tail = []                       # those who follow

    def step(self, d, time=WALK):
        self.trail = (self.trail + [(self.x, self.y)])[-8:]
        super().step(d, time)
        for f in self.tail:
            f.follow()

    def arrived(self, ow):
        super().arrived(ow)
        if ow.script is None and ow.ready:
            ow.arrived()

    def height(self):
        return 64


class Follower(Actor):
    """Walks in the player's footsteps, some tiles behind."""
    solid = False

    def __init__(self, owner, back, look=None, name="", id_=""):
        super().__init__(owner.x, owner.y, owner.dir, look or "pip", name, id_)
        self.owner, self.back = owner, back
        self.hidden = True
        self.calm = 0.0

    def reset(self):
        self.put(self.owner.x, self.owner.y, self.owner.dir)
        self.hidden = True

    def follow(self):
        """Called when the player starts a step."""
        tr = self.owner.trail
        if len(tr) < self.back:
            return
        g = tr[-self.back]
        if g == (self.x, self.y):
            return
        if abs(g[0] - self.x) + abs(g[1] - self.y) != 1:
            self.put(g[0], g[1], self.dir)
        else:
            self.pose = None
            self.step(toward(self.x, self.y, *g), self.owner.time)
        self.hidden = False


class Friend(Follower):
    """A human companion."""


class Mon:
    """Shared drawing of small Wildlings."""

    @staticmethod
    def blit(surf, sp, rare, anim, t, x, y, flip, look=None, size=1.0):
        s, dx, dy = creature_gfx.frame(sp, "mini", creature_gfx.MINI[anim][0] + int(t * creature_gfx.MINI[anim][2]) % creature_gfx.MINI[anim][1], rare, flip, look, size)
        surf.blit(s, (x + dx, y + dy))
        return s, x + dx, y + dy


class Partner(Follower):
    """The Wildling that walks with the player."""
    kind = "partner"

    def __init__(self, owner, c):
        super().__init__(owner, 1, name=c.name, id_="partner")
        self.c = c
        self.flip = False
        self.happy = 0.0
        self.nose = 0.0                      # it has smelled something

    def update(self, dt, ow):
        super().update(dt, ow)
        self.happy = max(0.0, self.happy - dt)
        self.calm = 0.0 if self.moving else self.calm + dt
        if self.dir == "right":
            self.flip = True
        elif self.dir == "left":
            self.flip = False

    def anim(self):
        if self.moving:
            return "walk"
        if self.happy > 0:
            return "happy"
        if self.calm > 22:
            return "sleep"
        return "idle"

    def height(self):
        return 52

    def draw(self, surf, cx, cy, ow):
        if self.hidden:
            return
        gx, gy = self.pixel()
        x, y = int(gx - cx), int(gy - cy)
        if self.hop > 0:
            y -= int(math.sin(min(1.0, self.hop / 0.34) * math.pi) * 14)
        return Mon.blit(surf, self.c.species, self.c.rare, self.anim(), self.t, x, y, self.flip)


class Critter(Actor):
    """A Wildling that belongs to a scene, a garden or the sanctuary and strolls about."""
    kind = "critter"

    def __init__(self, x, y, species, rare=False, wander=2, id_="", name=""):
        super().__init__(x, y, "left", "", name, id_)
        self.species, self.rare = species, rare
        self.home, self.wander = (x, y), wander
        self.flip = random.random() < 0.5
        self.wait = random.uniform(0.5, 3)
        self.asleep = False
        self.happy = 0.0
        self.grey = False
        self.busy = False
        self.c = None

    def update(self, dt, ow):
        super().update(dt, ow)
        self.happy = max(0.0, self.happy - dt)
        if self.dir in ("left", "right"):
            self.flip = self.dir == "right"
        if self.busy or self.asleep or self.moving or self.path or not self.wander:
            return
        self.wait -= dt
        if self.wait <= 0:
            self.wait = random.uniform(0.8, 3.5)
            d = random.choice(tuple(DIRS))
            nx, ny = self.x + DIRS[d][0], self.y + DIRS[d][1]
            if max(abs(nx - self.home[0]), abs(ny - self.home[1])) <= self.wander and ow.can_walk(self, nx, ny):
                self.step(d, 0.34)

    def anim(self):
        return "walk" if self.moving else "sleep" if self.asleep else "happy" if self.happy > 0 else "idle"

    def height(self):
        return 48

    def draw(self, surf, cx, cy, ow):
        if self.hidden:
            return
        gx, gy = self.pixel()
        x, y = int(gx - cx), int(gy - cy)
        if self.hop > 0:
            y -= int(math.sin(min(1.0, self.hop / 0.34) * math.pi) * 14)
        look = ("mix", (150, 150, 164), 0.75) if self.grey else None
        r = Mon.blit(surf, self.species, self.rare, self.anim(), self.t, x, y, self.flip, look)
        if self.asleep and int(self.t * 1.5) % 3:
            ui.text(surf, "z", (x + 14 + int(self.t * 3) % 4, y - 46 - int(self.t * 6) % 8), "s", (250, 250, 255), shadow=(40, 40, 70))
        return r


# how wild ones behave: sees the player from so many tiles, seconds per tile when calm and when excited
MOODS = {
    "calm": (3, 0.42, 0.24), "shy": (5, 0.40, 0.155), "curious": (6, 0.40, 0.26), "fierce": (6, 0.42, 0.185), "sleepy": (1, 0.6, 0.2), "proud": (7, 0.6, 0.3),
}


class Wild(Critter):
    """A wild Wildling: strolls, sleeps, comes closer, hides or attacks. Touching it starts a battle."""
    kind = "wild"

    def __init__(self, x, y, c, mood="calm", water=False, group=None):
        super().__init__(x, y, c.species, c.rare, 4)
        self.c = c
        self.mood = mood
        self.water = water
        self.asleep = mood == "sleepy"
        self.alert = 0.0                     # it has noticed the player
        self.tired = 0.0                     # stops chasing for a while
        self.life = random.uniform(50, 110)
        self.group = group or []
        self.sparkle = 0.0
        self.special = None                  # legendary or event: its own script

    def may(self, ow, nx, ny):
        m = ow.area.map
        if self.water:
            return m.is_water(nx, ny) and m.top_at(nx, ny) in (0, 15) and not ow.blocked_by(nx, ny, self)
        return ow.can_walk(self, nx, ny) and ow.wild_ground(nx, ny)

    def update(self, dt, ow):
        Actor.update(self, dt, ow)
        self.happy = max(0.0, self.happy - dt)
        if self.dir in ("left", "right"):
            self.flip = self.dir == "right"
        self.life -= dt
        self.tired = max(0.0, self.tired - dt)
        if self.rare or self.special:
            self.sparkle -= dt
            if self.sparkle <= 0:
                self.sparkle = 0.22
                gx, gy = self.pixel()
                ow.parts.add("p_star", gx + random.uniform(-18, 18), gy - random.uniform(4, 44), 0, -14, 0.7, 16, light=(60, 54, 20))
        if self.moving or self.busy:
            return
        p = ow.player
        dist = abs(p.x - self.x) + abs(p.y - self.y)
        see, slow, fast = MOODS[self.mood]
        if p.sneaking or ow.state.buff_on("quiet"):
            see = max(1, see // 2)
        if self.asleep:
            if dist <= 2 and p.moving and p.time < 0.15 and random.random() < 0.08:
                self.asleep = False
                self.mood = random.choice(("shy", "fierce", "calm"))
                self.show("!", 0.8)
            return
        self.wait -= dt
        sees = dist <= see and not ow.quiet and self.tired <= 0 and (dist <= 2 or not self.behind(p))
        if sees and self.mood in ("shy", "fierce", "curious", "proud"):
            if not self.alert:
                self.show({"shy": "!", "fierce": "!", "curious": "?", "proud": "..."}[self.mood], 0.9)
                if self.mood != "curious":
                    ow.sfx("alert" if self.mood == "fierce" else "blip")
                self.wait = 0.45
                self.face(p.x, p.y)
            self.alert = 3.0
        elif self.alert:
            self.alert = max(0.0, self.alert - dt)
            if self.alert == 0 and self.mood == "fierce":
                self.tired = 3.0
        if self.wait > 0:
            return
        if self.alert and self.mood == "shy":
            self.hurry(ow, p, -1, fast)
        elif self.alert and self.mood == "fierce":
            if dist > 1:
                self.hurry(ow, p, 1, fast)
        elif self.alert and self.mood == "curious" and dist > 2:
            self.hurry(ow, p, 1, slow)
            self.wait = random.uniform(0.1, 0.6)
        elif self.alert and self.mood in ("curious", "proud"):
            self.face(p.x, p.y)
            self.wait = 0.4
            if self.mood == "curious" and random.random() < 0.06:
                self.happy = 0.9
        else:
            self.wait = random.uniform(0.5, 2.6)
            d = random.choice(tuple(DIRS))
            nx, ny = self.x + DIRS[d][0], self.y + DIRS[d][1]
            if max(abs(nx - self.home[0]), abs(ny - self.home[1])) <= self.wander and self.may(ow, nx, ny):
                self.step(d, slow)

    def behind(self, p):
        """The player stands where this Wildling is not looking."""
        d = toward(self.x, self.y, p.x, p.y)
        look = self.dir if self.dir in ("left", "right") else ("right" if self.flip else "left")
        return d == OPPOSITE[look]

    def hurry(self, ow, p, way, time):
        dx, dy = (p.x - self.x) * way, (p.y - self.y) * way
        opts = []
        for d, (a, b) in DIRS.items():
            s = a * dx + b * dy
            if s > 0 or way < 0:
                opts.append((-s + random.random() * 0.8, d))
        for _, d in sorted(opts):
            nx, ny = self.x + DIRS[d][0], self.y + DIRS[d][1]
            if (nx, ny) == (p.x, p.y):
                if way > 0:
                    return
                continue
            if self.may(ow, nx, ny):
                self.step(d, time)
                return
        self.wait = 0.3

    def draw(self, surf, cx, cy, ow):
        if self.hidden:
            return
        gx, gy = self.pixel()
        x, y = int(gx - cx), int(gy - cy)
        if self.hop > 0:
            y -= int(math.sin(min(1.0, self.hop / 0.34) * math.pi) * 14)
        r = Mon.blit(surf, self.species, self.rare, self.anim(), self.t, x, y, self.flip)
        if self.water:
            w = r[0].get_width() + 6
            pygame.draw.ellipse(surf, (196, 230, 246), (x - w // 2, y - 7 + int(self.t * 3) % 2, w, 10), 2)
        if self.asleep and int(self.t * 1.5) % 3:
            ui.text(surf, "z", (x + 14 + int(self.t * 3) % 4, y - 46 - int(self.t * 6) % 8), "s", (250, 250, 255), shadow=(40, 40, 70))
        return r


class Prop:
    """An object that is there only for a while: devices, crates, seasonal decoration."""

    def __init__(self, key, x, y, solid=True, id_="", text=None, dy=0):
        self.key, self.x, self.y, self.solid, self.id, self.text, self.dy = key, x, y, solid, id_, text, dy
        self.gone = False

    @cached_property
    def wide(self):
        i = land.things.info(self.key)
        return i[9].get("w", 1) if i else 1

    def float_chime(self, surf, cx, cy):
        """A Chime ("chime:<town>") floats above its tile, for example over a pedestal. "show:<icon>" is a trophy on a pedestal of its own."""
        from .scenes.moments import draw_chime
        t = pygame.time.get_ticks() / 1000 + self.x
        x, y = self.x * TILE + 16 - cx, self.y * TILE - 34 - cy + int(math.sin(t * 2) * 3)
        if self.key[:5] == "show:":
            i = land.things.info("pedestal:0")
            surf.blit(land.things.get("pedestal:0", 0, False, 0)[0], (self.x * TILE + i[4] - cx, (self.y + 1) * TILE + i[5] - cy))
            fx.add_glow(surf, x, y, 30, (40, 36, 24))
            icons.draw(surf, self.key[5:], (x - 20, y - 22), 40)
            return
        fx.add_glow(surf, x, y + 16, 34, (50, 46, 30))
        draw_chime(surf, x, y, self.key[6:], 0.5, t)


class Drop:
    """Something lying on the ground."""

    def __init__(self, x, y, item, n=1, id_="", hidden=False):
        self.x, self.y, self.item, self.n, self.id, self.hidden = x, y, item, n, id_, hidden
        self.t = random.random() * 3

    def draw(self, surf, cx, cy):
        x, y = self.x * TILE + 16 - cx, self.y * TILE + 26 - cy
        fx.shadow(surf, x, y + 1, 10, 4, 70)
        icons.draw(surf, self.item, (x - 14, y - 27 + int(math.sin(self.t * 3) * 2)), 28)
