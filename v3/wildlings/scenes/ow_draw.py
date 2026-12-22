"""How the land is drawn: ground, objects, people, light, weather and the displays on top."""
import math
import random

import pygame

from .. import clock, fx, icons, land, living, mapart, people_gfx, places, settings, ui
from ..actors import Drop
from ..data.region import PLACES
from ..settings import SCREEN_H, SCREEN_W, TILE
from ..ui import DIM, EDGE, GOLD, INK, text

WARM = (104, 74, 30)
GLOW = {"crystal:0": (36, 60, 96), "crystal:1": (70, 40, 90), "crystal:2": (96, 54, 24), "machine:0": (60, 40, 92), "mute:0": (66, 40, 96), "torch:0": (120, 66, 24), "campfire:0": (128, 70, 24),
        "aquarium:0": (30, 70, 96), "lyrestone:0": (60, 80, 120), "metronome:0": (70, 44, 110), "healharp:0": (40, 96, 96), "crystalgate:0": (40, 60, 110)}
CAVE_LIGHT = {"ship": (112, 124, 190), "rock": (176, 172, 206), "ice": (196, 210, 232), "mine": (188, 176, 184), "ash": (214, 178, 170), "quiet": (178, 174, 212), "sandstone": (206, 192, 184), "vault": (190, 184, 214),
              "undersong": (178, 174, 216), "roof": (255, 255, 255), "sand": (198, 192, 206), "summit": (255, 255, 255)}
STEP_DUST = {"dirt": (150, 122, 84), "sand": (226, 200, 146), "snow": (240, 246, 255), "ash": (110, 100, 106)}


class Draw:
    """Drawing part of the overworld scene."""

    def init_draw(self):
        self.view_at = (0, 0)
        self.statics = {}
        self.hud_t = 0.0
        self.track_t = 0.0
        self.save_t = 0.0
        self.cave_mini = None
        self.light_now = (255, 255, 255)
        self.lamp_now = 0.0
        self.foot_n = 0
        self.prints = []                  # footprints: x, y, t, colour, direction
        self.flakes = 0.0
        self.talk_k, self.talk_t = 0.0, 0.0   # the picture moves up while somebody speaks

    # ------------------------------------------------------------------ preparation
    def build_statics(self):
        """Objects of the map by chunk: [sort line, x, y, right, bottom, key, quarter, facts, tile]."""
        m = self.area.map
        th = land.things
        out = {}
        for key, objs in m.objects.items():
            rows = []
            for o in objs:
                i = th.info(o[0])
                if not i:
                    continue
                if (o[1], o[2]) in m.open and o[0].split(":")[0] in ("bramble", "boulder", "ice", "gate"):
                    continue
                x, y = o[1] * TILE + i[4], (o[2] + 1) * TILE + i[5]
                rows.append([(o[2] + 1) * TILE - 6, x, y, x + i[2], y + i[3], o[0], o[3], i, (o[1], o[2])])
            rows.sort(key=lambda r: r[0])
            out[key] = rows
        self.statics = out
        self.cave_mini = None

    def new_season_look(self):
        self.living.decorate()

    def update_draw(self, dt):
        self.parts.update(dt)
        self.hud_t += dt
        self.track_t += dt
        self.save_t = max(0.0, self.save_t - dt)
        self.shake = max(0.0, self.shake - dt)
        self.flash = max(0.0, self.flash - dt * 1.8)
        k = min(1.0, dt * 3)
        self.dark += (self.dark_goal - self.dark) * k
        if self.banner:
            self.banner[2] += dt
            if self.banner[2] > 3.2:
                self.banner = None
        for d in self.drops:
            d.t += dt
        for q in self.prints:
            q[2] -= dt
        if self.prints and self.prints[0][2] <= 0:
            self.prints = [q for q in self.prints if q[2] > 0]
        px, py = self.player.pixel()
        # the camera glides to its goal
        gx, gy = (self.cam_goal[0] - px, self.cam_goal[1] - py) if self.cam_goal else (0.0, 0.0)
        k = min(1.0, dt * 3.4 * self.cam_speed)
        self.cam_off[0] += (gx - self.cam_off[0]) * k
        self.cam_off[1] += (gy - self.cam_off[1]) * k
        if not self.cam_goal and abs(self.cam_off[0]) + abs(self.cam_off[1]) < 1.5:
            self.cam_off = [0.0, 0.0]
        if isinstance(self.game.top, ui.Dialogue):
            self.talk_t = 0.7
        self.talk_t = self.talk_t - dt if self.script else min(0.0, self.talk_t) if self.game.top is self else self.talk_t
        self.talk_k += ((1.0 if self.talk_t > 0 else 0.0) - self.talk_k) * min(1.0, dt * 6)
        if self.talk_k < 0.004 and self.talk_t <= 0:
            self.talk_k = 0.0
        old = self.view_at
        self.view_at = self.camera()
        if self.area.outdoor:
            r = self.sky.update(dt, self.view_at[0] - old[0], self.view_at[1] - old[1])
            if r == "thunder":
                self.sfx("thunder")
            self.light_now = self.daylight()
            self.lamp_now = clock.lamps(self.state.clock)
        else:
            t = self.area.cave["theme"] if self.area.cave else None
            self.lamp_now = 1.0 if t else max(0.35, clock.lamps(self.state.clock))
            if t:
                c = CAVE_LIGHT.get(t, (190, 186, 214))
                if self.state.count("Lantern") and t not in ("ship", "summit"):
                    c = tuple(min(255, v + 24) for v in c)
                self.light_now = c
            else:
                n = clock.lamps(self.state.clock)
                self.light_now = tuple(int(255 - (255 - v) * n) for v in (214, 204, 226))
        d = self.player
        if d.moving:
            m = self.area.map
            dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[d.dir]
            m.preload(self.view_at[0], self.view_at[1], dx, dy)

    def daylight(self):
        c = clock.light(self.state.clock)
        w = {"rain": (212, 220, 236), "storm": (178, 186, 214), "fog": (236, 238, 244), "sand": (255, 236, 200), "ash": (226, 208, 208), "snow": (240, 244, 255)}.get(self.weather)
        if w:
            c = tuple(a * b // 255 for a, b in zip(c, w))
        if self.area.kind == "cave" and self.area.cave["theme"] == "ship":
            c = CAVE_LIGHT["ship"]
        return tuple(c)

    def camera(self):
        px, py = self.player.pixel()
        x, y = px + self.cam_off[0] - SCREEN_W / 2, py + self.cam_off[1] - SCREEN_H / 2 - 24
        vx, vy, vw, vh = (v * TILE for v in self.area.view)
        x = vx + (vw - SCREEN_W) / 2 if vw <= SCREEN_W else max(vx, min(vx + vw - SCREEN_W, x))
        y = vy + (vh - SCREEN_H) / 2 if vh <= SCREEN_H else max(vy, min(vy + vh - SCREEN_H, y))
        if self.talk_k:                       # whoever is looked at stays above the text box
            y += self.talk_k * max(0.0, py + self.cam_off[1] - y - (330 if self.area.kind == "room" else 372))
        if self.shake > 0 and settings.opt["shake"]:
            x += random.uniform(-5, 5) * min(1, self.shake * 3)
            y += random.uniform(-4, 4) * min(1, self.shake * 3)
        return int(x), int(y)

    # ------------------------------------------------------------------ traces
    def foot(self, p):
        """Sound, dust and prints of a step."""
        m = self.area.map
        s = m.surface(p.x, p.y)
        self.foot_n += 1
        gx, gy = p.px * TILE + 16, p.py * TILE + 28
        if p.boat:
            if self.foot_n % 3 == 0:
                self.sfx("row")
            for i in (-1, 1):
                self.parts.add("p_bubble", gx + i * 12, gy, i * 18, 8, 0.7, 12)
            return
        fast = p.time < 0.15
        if self.foot_n % 2 == 0 or not fast:
            self.sfx("step_" + s)
        if s == "tall":
            self.living_grass(p.x, p.y)
        elif s in STEP_DUST:
            if s in ("snow", "sand", "ash"):
                self.prints.append([gx, gy, 6.0, tuple(int(v * 0.84) for v in STEP_DUST[s]), p.dir])
            if fast:
                self.parts.add("p_puff", gx, gy - 2, random.uniform(-12, 12), -12, 0.42, 14, 12)
        elif fast and self.foot_n % 2:
            self.parts.add("p_puff", gx, gy - 2, random.uniform(-12, 12), -12, 0.34, 10, 10)

    def living_grass(self, x, y):
        q = self.seasons[self.area.quarter(x, y)]
        n = {0: "p_petal", 1: "p_GRASS", 2: "leaf", 3: "p_FROST"}[q]
        for _ in range(3):
            self.parts.add(n, x * TILE + random.uniform(4, 28), y * TILE + 22, random.uniform(-34, 34), random.uniform(-70, -30), 0.5, 11, 0, 150, random.uniform(-6, 6))

    def puff(self, gx, gy, n=10):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(20, 90)
            self.parts.add("p_puff", gx, gy, math.cos(a) * v, math.sin(a) * v - 10, 0.7, 22, 22, drag=2.5)

    # ------------------------------------------------------------------ the picture
    def draw(self, surf):
        self.hot = []
        a, m = self.area, self.area.map
        cx, cy = self.view_at
        if a.kind == "room" or a.view[2] * TILE < SCREEN_W or a.view[3] * TILE < SCREEN_H or self.talk_k and a.kind != "world":
            surf.fill((14, 14, 24))
        m.draw(surf, cx, cy)
        for x, y, t, col, d in self.prints:
            if t > 0:
                x, y = x - cx, y - cy
                if t < 1.5 and int(t * 20) % 2:
                    continue
                if d in ("left", "right"):
                    surf.fill(col, (x - 6, y - 4, 4, 2))
                    surf.fill(col, (x + 2, y, 4, 2))
                else:
                    surf.fill(col, (x - 6, y - 4, 2, 4))
                    surf.fill(col, (x + 3, y, 2, 4))
        for r in self.rustles:
            self.draw_rustle(surf, r, cx, cy)
        for d in self.drops:
            if not d.hidden and cx - 40 < d.x * TILE < cx + SCREEN_W and cy - 40 < d.y * TILE < cy + SCREEN_H + 30:
                d.draw(surf, cx, cy)
        self.living.draw_ground(surf, cx, cy)
        lights = []
        self.sprites(surf, cx, cy, lights)
        self.living.draw_over(surf, cx, cy)
        self.parts.draw(surf, -cx, -cy)
        if self.light_now != (255, 255, 255):
            fx.tint(surf, self.light_now)
        self.draw_lights(surf, cx, cy, lights)
        self.living.draw_glow(surf, cx, cy)
        if a.outdoor:
            self.sky.draw(surf)
        if self.dark > 0.02:
            v = int(255 * (1 - self.dark))
            fx.tint(surf, (v, v, min(255, v + 12)))
        if self.flash > 0 and settings.opt["flashes"]:
            v = int(230 * self.flash)
            fx.tint(surf, (v, v, v), pygame.BLEND_RGB_ADD)
        for q in self.everybody():
            q.draw_over(surf, cx, cy, self)
        self.draw_marks(surf, cx, cy)
        top = self.game.top
        if top is self or not (top.opaque or getattr(top, "bare", False)):
            self.hud(surf, cx, cy)

    def everybody(self):
        out = [self.player]
        if self.partner:
            out.append(self.partner)
        if self.friend:
            out.append(self.friend)
        out += self.people.values()
        out += self.extras.values()
        out += self.wilds
        return out

    def draw_rustle(self, surf, r, cx, cy):
        x, y = r[0] * TILE - cx, r[1] * TILE - cy
        if -40 < x < SCREEN_W and -40 < y < SCREEN_H and int(self.t * 9 + r[0]) % 9 < 5:
            d = int(math.sin(self.t * 34) * 2)
            for i in (6, 16, 26):
                pygame.draw.line(surf, (236, 250, 190), (x + i, y + 26), (x + i + d * 2, y + 8), 2)
                pygame.draw.line(surf, (90, 160, 70), (x + i + 3, y + 28), (x + i + 3 + d, y + 12), 2)

    def sprites(self, surf, cx, cy, lights):
        m, th = self.area.map, land.things
        night = self.lamp_now > 0.45
        t = self.t
        px = m.px
        rows = []
        x0, x1, y0, y1 = cx, cx + SCREEN_W, cy, cy + SCREEN_H
        for j in range((cy - 170) // px, (cy + SCREEN_H + 350) // px + 1):
            for i in range((cx - 500) // px, (cx + SCREEN_W + 100) // px + 1):
                for r in self.statics.get((i, j), ()):
                    if r[3] > x0 and r[1] < x1 and r[4] > y0 and r[2] < y1:
                        rows.append((r[0], 0, r))
        for pr in self.props.values():
            if not (x0 - 200 < pr.x * TILE < x1 + 200 and y0 - 60 < pr.y * TILE < y1 + 260):
                continue
            if pr.key[:6] == "chime:" or pr.key[:5] == "show:":
                rows.append(((pr.y + 1) * TILE, 2, pr.float_chime))
                continue
            i = th.info(pr.key)
            if i:
                x, y = pr.x * TILE + i[4], (pr.y + 1) * TILE + i[5]
                rows.append(((pr.y + 1) * TILE - 6, 0, [0, x, y, x + i[2], y + i[3], pr.key, self.area.quarter(pr.x, pr.y), i, (pr.x, pr.y)]))
        rows += self.living.sprites()
        for q in self.everybody():
            if q.hidden:
                continue
            gx, gy = q.pixel()
            if x0 - 70 < gx < x1 + 70 and y0 - 20 < gy < y1 + 120:
                rows.append((gy + (0.5 if q is self.player else 0), 1, q))
        rows.sort(key=lambda r: (r[0], r[1]))
        wind = {"storm": 3.2, "rain": 1.6, "sand": 2.6, "snow": 1.4}.get(self.weather, 1.1)
        for _, kind, r in rows:
            if kind == 1:
                self.draw_actor(surf, r, cx, cy)
                continue
            if kind == 2:
                r(surf, cx, cy)
                continue
            _, x, y, _, _, key, q, info, tile = r
            f = 0
            sway = 0
            if info[6] > 1:
                f = self.living.frame_of(key, tile)
                if f is None:
                    f = int(t * 6 + tile[0] * 3)
            if key[:5] == "tree:" and self.area.outdoor:
                sway = int(round(math.sin(t * 1.25 + tile[0] * 0.9 + tile[1] * 0.5) * wind))
            s = th.get(key, self.seasons[q], night, f, sway)
            surf.blit(s[0], (x - cx, y - cy))
            ex = info[9]
            if ex:
                self.extras_of(surf, key, ex, info, tile, x - info[4] - cx, y - info[5] - cy, lights, night, q)
        self.water_under(surf, cx, cy)

    def extras_of(self, surf, key, ex, info, tile, x, y, lights, night, q):
        """Moving parts, smoke and lights of an object; x, y: lower left corner of the footprint on the screen."""
        if "lights" in ex and self.lamp_now > 0:
            col = GLOW.get(key, WARM)
            always = key in GLOW and self.area.cave is not None or key in ("mute:0", "machine:0")
            if always or info[8] or info[6] > 1:
                for l in ex["lights"]:
                    lights.append((x + l[0], y + l[1], l[2], col))
        if "smoke" in ex and ex["smoke"] and random.random() < self.dt * 1.6:
            for l in ex["smoke"]:
                self.parts.add("p_puff", x + l[0] + self.view_at[0], y + l[1] + self.view_at[1], random.uniform(4, 14), -26, 2.4, 12, 9, fade=True)
        if "steam" in ex and random.random() < self.dt * 4:
            l = random.choice(ex["steam"])
            self.parts.add("p_puff", x + l[0] + random.uniform(-8, 8) + self.view_at[0], y + l[1] + self.view_at[1], random.uniform(-4, 10), -30, 2.6, 18, 14)
        if "blades" in ex:
            for bx, by, _ in ex["blades"]:
                s = land.things.get("blades:0", 0, False, int(self.t * (7 if self.weather in ("storm", "rain") else 4)))
                surf.blit(s[0], (x + bx + s[1], y + by + s[2]))
        if "clock" in ex:
            for bx, by, r in ex["clock"]:
                h = clock.hour(self.state.clock)
                for a, l, w in ((h / 12, r * 0.55, 3), (h % 1, r * 0.85, 2)):
                    a = a * math.tau - math.pi / 2
                    pygame.draw.line(surf, (50, 40, 60), (x + bx, y + by), (x + bx + math.cos(a) * l, y + by + math.sin(a) * l), w)
        if "beam" in ex and self.lamp_now > 0.3 and not self.living.lamp_out():
            a = math.sin(self.t * 0.55)
            for i in range(7):
                fx.add_glow(surf, x + 48 + a * i * 62, y - 198 + abs(a) * i * 3, 34 + i * 13, (60 - i * 6, 54 - i * 6, 30 - i * 3))

    def draw_actor(self, surf, q, cx, cy):
        gx, gy = q.pixel()
        x, y = int(gx - cx), int(gy - cy)
        m = self.area.map
        water = getattr(q, "water", False)
        if q is self.player and q.boat:
            self.draw_boat(surf, q, x, y)
            return
        if not water and q.alpha > 200:
            fx.shadow(surf, x, y, 13, 5, 74)
        r = q.draw(surf, cx, cy, self)
        if r is None:
            return
        u = getattr(q, "umbrella", None)
        if u is not None and u is not False:
            s = living.umbrella(u)
            surf.blit(s, (x - 28 + (5 if q.dir == "left" else -5), y - q.height() - 14))
        if m.top_at(q.x, q.y) == land.GRASS or q.moving and m.top_at(q.px, q.py) == land.GRASS:
            m.patch(surf, int(gx) - 16, int(gy) - 9, 32, 13, cx, cy)

    def draw_boat(self, surf, q, x, y):
        bob = int(math.sin(self.t * 2.4) * 2)
        s, dx, dy = people_gfx.walker("player", q.dir, "idle", self.t)
        surf.blit(s, (x + dx, y + dy - 6 + bob))
        up = q.dir in ("up", "down")
        w, h = (34, 24) if up else (54, 20)
        r = pygame.Rect(x - w // 2, y - 14 + bob, w, h)
        for c, i in (((70, 44, 34), 0), ((158, 104, 62), 2), ((196, 140, 86), 5)):
            q2 = r.inflate(-i * 2, -i)
            q2.bottom = r.bottom - i // 2
            pygame.draw.ellipse(surf, c, q2)
        surf.fill((70, 44, 34), (r.x + 4, r.y + h // 2 - 6, w - 8, 3))
        surf.fill((226, 176, 112), (r.x + 5, r.y + h // 2 - 8, w - 10, 3))
        pygame.draw.arc(surf, (216, 240, 250), (r.x - 6, r.bottom - 8, w + 12, 12), math.pi, math.tau, 2)

    def water_under(self, surf, cx, cy):
        """Mirror images of those who stand at the edge of the water."""
        m = self.area.map
        if self.area.kind != "world" or settings.opt["particles"] != "full":
            return
        for q in (self.player, self.partner, self.friend):
            if not q or q.hidden or getattr(q, "boat", False) or not m.is_water(q.x, q.y + 1) or m.top_at(q.x, q.y + 1) not in (0, 15):
                continue
            if q is self.partner:
                from ..creature_gfx import mini
                s, dx, dy = mini(q.c.species, "walk" if q.moving else "idle", q.t, q.c.rare, q.flip)
            else:
                s, dx, dy = q.sprite()
            gx, gy = q.pixel()
            f = pygame.transform.flip(s, False, True)
            f.set_colorkey(0)
            f.set_alpha(74)
            y = int(gy - cy) + 10
            clip = pygame.Rect(int(gx - cx) - 30, (q.y + 1) * TILE - cy + 4, 60, 58)
            surf.set_clip(clip)
            surf.blit(f, (int(gx - cx) + dx + int(math.sin(self.t * 4) * 1.5), y))
            surf.set_clip(None)

    def draw_lights(self, surf, cx, cy, lights):
        k = self.lamp_now
        if k <= 0:
            return
        k = min(1.0, k)
        small = settings.opt["particles"] != "full"
        for n, (x, y, r, col) in enumerate(lights):
            if small and n % 2:
                continue
            w = 1 + 0.05 * math.sin(self.t * 5 + n)
            fx.add_glow(surf, x, y, int(r * 1.25 * w) // 3 * 3, tuple(int(c * k) // 6 * 6 for c in col))
        if self.area.cave and self.area.cave["theme"] not in ("summit",):
            gx, gy = self.player.pixel()
            r = 210 if self.state.count("Lantern") else 150
            fx.add_glow(surf, gx - cx, gy - cy - 24, r, (52, 44, 34) if r > 200 else (34, 32, 36))
        elif self.area.outdoor and self.state.count("Lantern") and k > 0.6:
            gx, gy = self.player.pixel()
            fx.add_glow(surf, gx - cx, gy - cy - 24, 120, (54, 42, 20))

    # ------------------------------------------------------------------ signs over heads
    def draw_marks(self, surf, cx, cy):
        if self.script:
            return
        marks = self.teller.marks()
        bob = int(math.sin(self.t * 4) * 3)
        for who, kind in marks.items():
            a = self.people.get(who)
            if a and not a.hidden and not a.emote:
                gx, gy = a.pixel()
                x, y = int(gx - cx), int(gy - cy) - a.height() - 22 + bob
                if -30 < x < SCREEN_W + 30 and -30 < y < SCREEN_H + 30:
                    pygame.draw.circle(surf, (40, 34, 60), (x, y), 13)
                    pygame.draw.circle(surf, (255, 206, 80) if kind == "main" else (120, 190, 255), (x, y), 11)
                    text(surf, "!", (x + 1, y - 14), "l", (60, 40, 30) if kind == "main" else (24, 40, 80), "center")
        t = self.teller.tracked()
        if t and t[1].at and t[1].on[0] in ("step", "still", "use", "until", "auto", "enter"):
            g = self.teller.target(*t)
            if g and g[0] == self.area.name:
                x, y = g[1] * TILE + 16 - cx, g[2] * TILE + 10 - cy
                if -30 < x < SCREEN_W + 30 and -30 < y < SCREEN_H + 30 and max(abs(g[1] - self.player.x), abs(g[2] - self.player.y)) > 1:
                    y -= 22 - bob
                    pygame.draw.polygon(surf, (40, 34, 60), [(x - 12, y - 14), (x + 12, y - 14), (x, y + 4)])
                    pygame.draw.polygon(surf, (255, 206, 80), [(x - 8, y - 12), (x + 8, y - 12), (x, y)])

    # ------------------------------------------------------------------ displays
    def goal_tile(self):
        """Tile of this map one should walk to: a goal set on the map, else the tracked quest."""
        w = self.state.memory.get("guide")
        g = ("world", w[0], w[1]) if w else self.teller.target()
        if not g:
            return None
        n, x, y = g
        me = self.area.name
        if n == me:
            return x, y
        if me == "world":
            return places.outside(n)
        a = self.area
        if a.kind == "room":
            h = places.HATCHES.get(me)
            if h and n == h[2]:
                return a.cell(*h[0])
            ex = a.map.head["exit"]
            return ex[0], ex[1]
        for k, e in a.exits.items():
            if e[3] == n:
                return e[0], e[1]
        for k, e in a.exits.items():
            if e[3] is not None:
                if n in ("spire_b", "spire_c", "summit") and k in ("up", "north"):
                    return e[0], e[1]
        for k, e in a.exits.items():
            if k in ("south", "down"):
                return e[0], e[1]
        return None

    def hud(self, surf, cx, cy):
        if self.script or not self.ready:
            if self.banner and not self.script:
                self.draw_banner(surf)
            return
        mini = settings.opt["minimap"] and (self.area.kind == "world" and self.state.has("map") or self.area.kind in ("cave", "deep"))
        y = 12
        if mini:
            self.draw_mini(surf, pygame.Rect(SCREEN_W - 172, 12, 160, 118))
            y = 134
        self.draw_clock(surf, SCREEN_W - 12, y)
        self.draw_tracker(surf, cx, cy)
        self.draw_hint(surf, cx, cy)
        if self.banner:
            self.draw_banner(surf)
        self.living.hud(surf)
        if self.save_t > 0:
            icons.draw(surf, "save", (SCREEN_W - 40, SCREEN_H - 42), 24)
            text(surf, "Saved", (SCREEN_W - 46, SCREEN_H - 38), "s", INK, "right", shadow=EDGE)

    def draw_clock(self, surf, right, y):
        st = self.state
        t = clock.clock_text(st.clock, settings.opt["clock24"])
        w = ui.width(t, "s") + 62
        r = pygame.Rect(right - w, y, w, 28)
        ui.panel(surf, r, "tag", False)
        ph = st.phase
        w2 = self.weather
        ic = w2 if w2 in ("rain", "storm", "snow", "fog", "sand", "ash", "sunny") else {"day": "sun", "dawn": "dawn", "dusk": "dusk", "night": "moon"}[ph]
        icons.draw(surf, {0: "spring", 1: "summer", 2: "autumn", 3: "winter"}[self.season_here() if self.area.outdoor else clock.season(st.clock)], (r.x + 6, r.y + 4), 20)
        icons.draw(surf, ic, (r.x + 28, r.y + 4), 20)
        text(surf, t, (r.right - 8, r.y + 5), "s", INK, "right")

    def draw_banner(self, surf):
        name, sub, t, icon = self.banner
        k = min(1.0, t / 0.3, (3.2 - t) / 0.3)
        w = max(ui.width(name, "h"), ui.width(sub, "s")) + 70 + (50 if icon else 0)
        h = 74 if sub else 54
        r = pygame.Rect(18, int(-h + (h + 14) * ui_ease(k)), w, h)
        ui.panel(surf, r, "gold" if icon else "window")
        x = r.x + 24
        if icon:
            icons.draw(surf, icon, (r.x + 16, r.centery - 20), 40)
            x += 48
        text(surf, name, (x, r.y + 8), "h", INK, shadow=EDGE)
        if sub:
            text(surf, sub, (x, r.y + 45), "s", GOLD if icon else DIM)

    def draw_tracker(self, surf, cx, cy):
        t = self.teller.tracked()
        if not t or self.banner:
            return
        q, s = t
        w = 316
        lines = ui.layout(self.game.fmt(s.text) + ("  (at night)" if s.night and not self.teller.open_now(s) else ""), "s", w - 54)[:3]
        h = 30 + len(lines) * 24
        r = pygame.Rect(12, 12, w, h)
        ui.panel(surf, r, "tag", False)
        icons.draw(surf, q.icon, (r.x + 9, r.y + 8), 26)
        text(surf, q.title, (r.x + 42, r.y + 6), "s", GOLD, shadow=EDGE)
        ui.draw_lines(surf, lines, r.x + 42, r.y + 26, "s", INK)
        self.zone_(r)
        if settings.opt["quest_arrow"]:
            g = self.goal_tile()
            if g:
                self.draw_arrow(surf, g, cx, cy)

    def zone_(self, r):
        from .journal import Journal
        self.hot.append((r, lambda: (self.sfx("menu"), self.game.push(Journal(self.game)))))

    def draw_arrow(self, surf, g, cx, cy):
        """A little arrow that circles the player and points to the goal."""
        p = self.player
        dx, dy = g[0] - p.x, g[1] - p.y
        d = math.hypot(dx, dy)
        x, y = g[0] * TILE + 16 - cx, g[1] * TILE + 16 - cy
        if d < 9 and 20 < x < SCREEN_W - 20 and 20 < y < SCREEN_H - 20:
            return
        gx, gy = p.pixel()
        a = math.atan2(dy, dx)
        r = 58 + 3 * math.sin(self.t * 4)
        x, y = gx - cx + math.cos(a) * r, gy - cy - 24 + math.sin(a) * r * 0.86
        pts = [(x + math.cos(a + o) * l, y + math.sin(a + o) * l) for o, l in ((0, 13), (2.5, 11), (math.pi, 4), (-2.5, 11))]
        pygame.draw.polygon(surf, (40, 34, 60), [(x + (u - x) * 1.4, y + (v - y) * 1.4) for u, v in pts])
        pygame.draw.polygon(surf, (255, 206, 80), pts)

    def draw_hint(self, surf, cx, cy):
        h = self.hint_now()
        if not h:
            return
        label, x, y = h
        x, y = x * TILE + 16 - cx, y * TILE - cy
        if settings.touch_mode:
            w = ui.width(label, "s") + 20
        else:
            w = ui.width(label, "s") + 24 + max(24, ui.width(settings.key_name("a"), "s") + 12)
        r = pygame.Rect(int(x - w // 2), int(y - 46), w, 28)
        r.clamp_ip((6, 6, SCREEN_W - 12, SCREEN_H - 12))
        ui.panel(surf, r, "tag", False)
        if settings.touch_mode:
            text(surf, label, (r.centerx, r.y + 5), "s", INK, "center")
        else:
            k = ui.keycap(surf, "a", r.x + 6, r.y + 3)
            text(surf, label, (r.x + 12 + k, r.y + 5), "s", INK)
        self.hot.append((r, self.interact))

    # ------------------------------------------------------------------ minimap
    def world_mini(self):
        """Half-sized map of the continent with clouds, in the colours of the season."""
        return mapart.mini(self.seasons, list(self.state.fog_bits()))

    def draw_mini(self, surf, r):
        ui.panel(surf, r, "window", False)
        q = r.inflate(-12, -12)
        p = self.player
        gx, gy = p.pixel()
        if self.area.kind == "world":
            s = self.world_mini()
            x, y = gx / TILE * 2.5, gy / TILE * 2.5
            ox, oy = x - q.w / 2, y - q.h / 2
            ox, oy = max(0, min(s.get_width() - q.w, ox)), max(0, min(s.get_height() - q.h, oy))
            surf.blit(s, q, (int(ox), int(oy), q.w, q.h))

            def at(tx, ty):
                return q.x + tx * 2.5 - ox, q.y + ty * 2.5 - oy
            for k in self.state.towns:
                tx, ty = at(*places.town_center(k))
                if q.collidepoint(tx, ty):
                    pygame.draw.circle(surf, (24, 28, 50), (tx, ty), 5)
                    pygame.draw.circle(surf, (96, 160, 255), (tx, ty), 3)
        else:
            ox, oy, k = self.draw_cave_mini(surf, q)

            def at(tx, ty):
                return q.x + tx * k - ox, q.y + ty * k - oy
        g = self.goal_tile()
        if g:
            tx, ty = at(*g)
            tx, ty = max(q.x + 5, min(q.right - 6, tx)), max(q.y + 5, min(q.bottom - 6, ty))
            pygame.draw.circle(surf, (40, 34, 60), (tx, ty), 6)
            pygame.draw.circle(surf, (255, 206, 80), (tx, ty), 4 + int(self.t * 3) % 2)
        for w in self.wilds:
            if w.rare or w.special:
                tx, ty = at(w.x, w.y)
                if q.collidepoint(tx, ty):
                    pygame.draw.circle(surf, (255, 130, 190), (tx, ty), 4)
        tx, ty = at(gx / TILE, gy / TILE)
        pygame.draw.circle(surf, (255, 255, 255), (tx, ty), 6)
        pygame.draw.circle(surf, (228, 70, 76), (tx, ty), 4)
        self.hot.append((r, lambda: self.open_map()))

    def draw_cave_mini(self, surf, q):
        m, p = self.area.map, self.player
        k = 4
        if self.cave_mini is None:
            self.cave_mini = pygame.Surface((m.w * k, m.h * k))
            self.cave_mini.fill((30, 34, 58))
            self.cave_seen = set()
        c = (p.x // 2, p.y // 2)
        if c not in self.cave_seen:
            self.cave_seen.add(c)
            for y in range(max(0, p.y - 7), min(m.h, p.y + 8)):
                for x in range(max(0, p.x - 9), min(m.w, p.x + 10)):
                    if (x - p.x) ** 2 / 81 + (y - p.y) ** 2 / 49 <= 1 and not m.is_solid(x, y):
                        col = (96, 150, 220) if m.mat_at(x, y) == land.WATER else (236, 120, 60) if m.mat_at(x, y) == land.LAVA else (148, 156, 196)
                        self.cave_mini.fill(col, (x * k, y * k, k, k))
        ox, oy = p.x * k - q.w / 2, p.y * k - q.h / 2
        surf.fill((30, 34, 58), q)
        surf.set_clip(q)
        surf.blit(self.cave_mini, (int(q.x - ox), int(q.y - oy)))
        surf.set_clip(None)
        return ox, oy, k


def ui_ease(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 2


__all__ = ["Draw", "Drop", "PLACES"]
