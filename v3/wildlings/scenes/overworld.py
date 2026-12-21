"""The walking-around part of the game."""
import math
import random
from collections import deque

import pygame

from .. import sprites, world_art, fx, clock, touch
from ..creature import Creature
from ..data.maps import MAPS, WALKABLE, ENCOUNTER_RATE
from ..data.items import ITEMS
from ..data.trainers import TRAINERS
from ..settings import (SCREEN_W, SCREEN_H, TILE, DIRS, OPPOSITE, CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS, DOWN_KEYS,
                        LEFT_KEYS, RIGHT_KEYS, TEXT_LIGHT)
from ..ui import Scene, Dialogue, Fade, Notice, text, font, panel, is_key, cond_badge
from ..data.types import WEATHER_SPAWN, TIME_SPAWN
from ..data.species import SPECIES

CLIMATE_OF_THEME = {"meadow": "temperate", "town": "temperate", "forest": "forest", "cave": "cave",
                    "coast": "coast", "volcano": "volcano", "snow": "snow", "ruins": "ruins", "summit": "summit",
                    "city": "city", "desert": "desert", "marsh": "marsh", "interior": "indoor", "neon": "city",
                    "industrial": "city", "oasis": "desert"}

# props that glow: (height of the light above the prop's base, unused, light even by day 0..1)
LIGHT_PROPS = {"lamp": (52, 1.0, 0.0), "campfire": (18, 1.0, 0.8), "streetlamp": (60, 1.0, 0.0),
               "neon": (36, 1.0, 0.35), "torch": (40, 1.0, 0.5), "lantern": (40, 1.0, 0.0),
               "vending": (24, 1.0, 0.0)}
LIGHT_COLORS = {"lamp": ((150, 110, 40), 52), "streetlamp": ((160, 140, 90), 60), "campfire": ((130, 76, 22), 50),
                "window": ((120, 92, 36), 22), "neon": ((120, 60, 140), 46), "torch": ((140, 80, 20), 44),
                "lantern": ((150, 110, 40), 40), "door": ((130, 110, 70), 30), "sign": ((90, 110, 140), 40),
                "vending": ((70, 90, 120), 26), "crystal": ((50, 110, 130), 40)}
WINDOW_LIKE = ("window", "door", "sign")

MAP_MUSIC = {"willowbrook": "town", "sunny_meadow": "route", "mossveil_forest": "forest", "fernhollow": "town",
             "echo_caves": "cave", "tidewater_coast": "coast", "cinder_volcano": "volcano",
             "frostpeak_pass": "snow", "shadow_ruins": "ruins", "skyreach_summit": "summit",
             "brightwater_city": "city", "mirewood_marsh": "marsh", "ironridge_city": "industrial",
             "dunesea_desert": "desert", "sunspire_oasis": "desert", "aurora_city": "neon"}


def map_music(key):
    spec = MAPS.get(key, {})
    return spec.get("music") or MAP_MUSIC.get(key, "route")


# ---------------------------------------------------------------------------
class Actor:
    def __init__(self, x, y, look, d="down"):
        self.x, self.y = x, y
        self.px, self.py = float(x * TILE), float(y * TILE)
        self.look = look
        self.dir = d
        self.moving = False
        self.progress = 0.0
        self.speed = 4.0
        self.anim = 0.0
        self.path = []
        self.path_done = None
        self.visible = True
        self.exclaim = 0.0

    def start_move(self, d):
        self.dir = d
        dx, dy = DIRS[d]
        self.fx, self.fy = self.x, self.y
        self.x, self.y = self.x + dx, self.y + dy
        self.moving = True
        self.progress = 0.0

    def update(self, dt):
        arrived = False
        if self.exclaim > 0:
            self.exclaim -= dt
        if self.moving:
            self.progress += self.speed * dt
            self.anim += self.speed * dt
            t = min(1.0, self.progress)
            self.px = (self.fx + (self.x - self.fx) * t) * TILE
            self.py = (self.fy + (self.y - self.fy) * t) * TILE
            if self.progress >= 1.0:
                self.moving = False
                self.px, self.py = self.x * TILE, self.y * TILE
                arrived = True
        return arrived

    def frame(self):
        if not self.moving:
            return 0
        return int(self.anim * 2) % 4

    def place(self, x, y):
        self.x, self.y = x, y
        self.px, self.py = x * TILE, y * TILE
        self.moving = False


class NPC(Actor):
    def __init__(self, spec):
        super().__init__(spec["x"], spec["y"], spec["look"], spec.get("dir", "down"))
        self.spec = spec
        self.id = spec["id"]
        self.speed = 3.5
        self.wander_t = random.uniform(2, 5)


# ---------------------------------------------------------------------------
class GameMap:
    def __init__(self, key):
        spec = MAPS[key]
        self.key = key
        self.spec = spec
        self.name = spec["name"]
        self.theme = spec["theme"]
        self.rows = [list(r) for r in spec["rows"]]
        self.h = len(self.rows)
        self.w = max(len(r) for r in self.rows)
        for r in self.rows:
            r.extend("T" * (self.w - len(r)))
        self.base_rows = [r[:] for r in self.rows]
        self.blocked_extra = set()
        self.doors = {}
        self.buildings = []
        self.objects = []          # (sort_y, kind, params) drawn in depth order
        self.chimneys = []
        for bi, b in enumerate(spec.get("buildings", [])):
            bx, by, kind, extra = b[:4]
            style = b[4] if len(b) > 4 else world_art.default_style(kind, extra, bx, by)
            bw, bh = world_art.BUILD_SIZE[kind]
            self.buildings.append((bx, by, kind, style))
            for yy in range(by, by + bh):
                for xx in range(bx, bx + bw):
                    self.blocked_extra.add((xx, yy))
            self.doors[(bx + bw // 2, by + bh - 1)] = (kind, extra, bi)
            self.objects.append(((by + bh) * TILE, "building", (bx, by, kind, style)))
        self.inspect = {}
        self.counters = set()
        for d in spec.get("decor", []):
            kind, x, y = d[:3]
            var = d[3] if len(d) > 3 else 0
            fw, fh, blocks = world_art.PROPS[kind]
            for (ox, oy) in (blocks if blocks is not None else [(i, j) for i in range(fw) for j in range(fh)]):
                self.blocked_extra.add((x + ox, y + oy))
                if kind.startswith("counter"):
                    self.counters.add((x + ox, y + oy))
            if len(d) > 4 and d[4] is not None:
                for i in range(fw):
                    for j in range(fh):
                        self.inspect[(x + i, y + j)] = d[4]
            self.objects.append(((y + fh) * TILE, "prop", (kind, x, y, fw, fh, var)))
        self.signs = {}
        for (x, y, msg) in spec.get("signs", []):
            self.signs[(x, y)] = msg
            self.rows[y][x] = "s"
        self.items = {}
        for i, (x, y, item, n) in enumerate(spec.get("items", [])):
            self.items[(x, y)] = (item, n, "item_%s_%d" % (key, i))
            self.rows[y][x] = "o"
        rng = random.Random(key)
        self.variants = [[rng.randrange(4) for x in range(self.w)] for y in range(self.h)]
        self.glints = []
        for y in range(self.h):
            for x in range(self.w):
                ch = self.rows[y][x]
                v = self.variants[y][x]
                bottom = (y + 1) * TILE
                if ch == "T":
                    self.objects.append((bottom, "tree", (x, y, (x * 7 + y * 13 + (x * y) % 5) % 6)))
                elif ch == "F":
                    self.objects.append((bottom, "fence", (x, y)))
                elif ch in "hbxrcs":
                    self.objects.append((bottom, "tileprop", (x, y, ch, v)))
                elif ch == "o":
                    self.objects.append((bottom, "item", (x, y)))
                elif ch in "~L" and rng.random() < 0.55:
                    kind = "lava" if ch == "L" else ("void" if self.theme == "ruins" else "water")
                    self.glints.append((x * TILE + rng.randrange(4, 22), y * TILE + rng.randrange(6, 26), kind,
                                        rng.random() * 4))
        self.objects.sort(key=lambda o: o[0])

    def tile(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.rows[y][x]
        return None

    def walkable(self, x, y, flags):
        ch = self.tile(x, y)
        if ch is None or (x, y) in self.blocked_extra:
            return False
        if (x, y) in self.items:
            return self.items[(x, y)][2] in flags
        return ch in WALKABLE


# ---------------------------------------------------------------------------
class ScriptRunner:
    def __init__(self, ow, gen):
        self.ow = ow
        if not hasattr(gen, "send"):
            gen = (cmd for cmd in gen)  # plain list/iterator of commands
        self.gen = gen
        self.ready = True
        self.value = None
        self.done = False

    def _done(self, value=None):
        self.ready = True
        self.value = value

    def update(self):
        while self.ready and not self.done:
            self.ready = False
            try:
                cmd = self.gen.send(self.value)
            except StopIteration:
                self.done = True
                return
            self.value = None
            self.ow.exec(cmd, self._done)

    def cancel(self):
        self.done = True
        try:
            self.gen.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
class Overworld(Scene):
    def __init__(self, game):
        super().__init__(game)
        game.overworld = self
        st = game.state
        self.player = Actor(st.x, st.y, "player", st.dir)
        self.player.speed = 5.0
        self.map = None
        self.npcs = []
        self.script = None
        self.timers = []
        self.turn_timer = 0.0
        self.banner_t = 0.0
        self.pending_scripts = []
        self.follower = Actor(st.x, st.y, "follower", st.dir)
        self.follower.hface = "left"
        self.smoke_t = 0.0
        self.rustle = {}
        self.rustle_t = 1.0
        self.load_map(st.map, st.x, st.y, st.dir, announce=True)

    # ------------------------------------------------------------------
    def load_map(self, key, x, y, d, announce=True):
        st = self.game.state
        self.walk, self.walk_then, self.walk_mark = [], None, None
        if key not in MAPS:          # a save from an older build: go home
            key, (x, y), d = "willowbrook", MAPS["willowbrook"]["start"], "down"
        self.map = GameMap(key)
        st.map = key
        self.player.place(x, y)
        self.player.dir = d
        st.x, st.y, st.dir = x, y, d
        self.npcs = [NPC(s) for s in self.map.spec.get("npcs", [])]
        self.refresh_npcs()
        ground = world_art.paint_ground(self.map)
        try:
            ground = ground.convert()
        except pygame.error:
            pass
        self.ground = ground
        self.ambient = fx.Ambient(self.map.theme, self.map.w * TILE, self.map.h * TILE)
        self.climate = self.map.spec.get("climate") or CLIMATE_OF_THEME.get(self.map.theme, "temperate")
        self.outdoors = self.climate not in ("cave", "indoor")
        self.weather_slot = None
        self.weather_kind = "none"
        if not hasattr(self, "weather_fx"):
            self.weather_fx = fx.WeatherFX(None)
        self.update_weather()
        st.visited.add(key)
        self.chimneys = []
        for (bx, by, kind, style) in self.map.buildings:
            _, chim = world_art.building(kind, self.map.theme, style, font(20, True))
            ox, oy = world_art.building_offset(kind)
            for (cx, cy) in chim:
                self.chimneys.append((bx * TILE + ox + cx, by * TILE + oy + cy))
        self.place_follower()
        if announce:
            self.banner_t = 2.5
        self.game.music(map_music(key))

    def update_weather(self):
        st = self.game.state
        slot = (int(st.clock // clock.SLOT_MINUTES), st.forced_weather, self.climate)
        if slot == self.weather_slot:
            return
        self.weather_slot = slot
        kind = clock.weather(self.climate, st.clock, st.forced_weather) if self.outdoors else "none"
        self.weather_kind = kind
        self.game.field_weather = kind
        self.weather_fx.set(kind if kind not in ("none", "clear") else None)

    def place_follower(self):
        p, f = self.player, self.follower
        dx, dy = DIRS[OPPOSITE[p.dir]]
        bx, by = p.x + dx, p.y + dy
        if self.map.walkable(bx, by, self.game.state.flags) and not self.occupied(bx, by, p):
            f.place(bx, by)
        else:
            f.place(p.x, p.y)
        f.dir = p.dir

    def follower_creature(self):
        st = self.game.state
        i = st.first_alive() if st.party else None
        return st.party[i] if i is not None else None

    def update_follower(self, dt):
        p, f = self.player, self.follower
        f.speed = p.speed
        f.update(dt)
        if p.moving and not f.moving:
            tx, ty = p.fx, p.fy
            if (f.x, f.y) != (tx, ty):
                dx, dy = tx - f.x, ty - f.y
                if abs(dx) + abs(dy) == 1:
                    d = {(1, 0): "right", (-1, 0): "left", (0, 1): "down", (0, -1): "up"}[(dx, dy)]
                    f.start_move(d)
                    if d in ("left", "right"):
                        f.hface = d
                else:
                    f.place(tx, ty)

    def refresh_npcs(self):
        st = self.game.state
        for n in self.npcs:
            s = n.spec
            n.visible = st.cond(s.get("show_if"), s.get("hide_if"))
            if s.get("trainer") and s.get("defeated_pos") and st.has("beat_" + s["trainer"]) and not n.moving:
                if (n.x, n.y) != tuple(s["defeated_pos"]):
                    n.place(*s["defeated_pos"])
                    n.dir = "right" if s["defeated_pos"][0] < s["x"] else "left"

    def npc(self, id_):
        for n in self.npcs:
            if n.id == id_:
                return n
        return None

    def actor(self, who):
        return self.player if who == "player" else self.npc(who)

    def occupied(self, x, y, ignore=None):
        if (self.player.x, self.player.y) == (x, y) and ignore is not self.player:
            return True
        for n in self.npcs:
            if n.visible and n is not ignore and (n.x, n.y) == (x, y):
                return True
            if n.visible and n.moving and n is not ignore and (n.fx, n.fy) == (x, y):
                return True
        return False

    def can_walk(self, actor, x, y):
        return self.map.walkable(x, y, self.game.state.flags) and not self.occupied(x, y, actor)

    # ------------------------------------------------------------------
    # scripts
    def run_script(self, gen):
        if gen is None:
            return
        if self.script and not self.script.done:
            self.pending_scripts.append(gen)
            return
        self.script = ScriptRunner(self, gen)
        self.script.update()

    @property
    def busy(self):
        return self.script is not None and not self.script.done

    def exec(self, cmd, done):
        from . import commands
        commands.execute(self, cmd, done)

    # ------------------------------------------------------------------
    def handle(self, event):
        if is_key(event, UP_KEYS + DOWN_KEYS + LEFT_KEYS + RIGHT_KEYS):
            self.walk, self.walk_then = [], None     # a quick D-pad press also stops a tapped walk
        if self.busy or self.player.moving:
            return
        if is_key(event, CONFIRM_KEYS):
            self.interact()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m and self.game.state.bag.get("Region Map"):
            from .worldmap import WorldMap
            self.game.push(WorldMap(self.game))
        elif is_key(event, CANCEL_KEYS) or (event.type == pygame.KEYDOWN and event.key == pygame.K_m):
            from .menus import PauseMenu
            self.game.push(PauseMenu(self.game))

    def try_wander(self, n, d):
        dx, dy = DIRS[d]
        tx, ty = n.x + dx, n.y + dy
        hx, hy = n.spec["x"], n.spec["y"]
        if abs(tx - hx) > 2 or abs(ty - hy) > 2:
            return
        if (tx, ty) in self.map.doors or self.map.tile(tx, ty) in ('"',) or not self.can_walk(n, tx, ty):
            return
        if (tx, ty) in ((self.follower.x, self.follower.y),):
            return
        for trig in self.map.spec.get("triggers", []):
            if (tx, ty) in [tuple(t) for t in trig["tiles"]]:
                return
        n.speed = 2.6
        n.start_move(d)

    def held_dir(self):
        keys = touch.pressed()
        for d, ks in (("up", UP_KEYS), ("down", DOWN_KEYS), ("left", LEFT_KEYS), ("right", RIGHT_KEYS)):
            if any(keys[k] for k in ks):
                self.walk, self.walk_then = [], None     # the pad takes over from a tapped walk
                return d
        if self.walk:
            return self.walk[0]
        return None

    # ------------------------------------------------------------------
    # touch: tap a spot to walk there; tap a person, sign or item to go and use it
    def tap(self, pos):
        if self.busy or self.game.top is not self:
            return
        cx, cy = self.camera()
        tx, ty = (pos[0] + cx) // TILE, (pos[1] + cy) // TILE
        if self.map.tile(tx, ty) is None:
            return
        self.walk, self.walk_then = self.plan_walk(tx, ty)
        self.walk_mark = (tx, ty, 0.0)

    def interactable(self, x, y):
        if any(n.visible and (n.x, n.y) == (x, y) for n in self.npcs):
            return True
        if (x, y) in self.map.inspect or (x, y) in self.map.signs:
            return True
        item = self.map.items.get((x, y))
        return bool(item) and item[2] not in self.game.state.flags

    def plan_walk(self, tx, ty):
        """Directions to walk for a tap on tile (tx, ty), and what to do on arrival:
        None, or (direction to face, NPC there) before interacting."""
        p, m = self.player, self.map
        start = (p.x, p.y)
        interior = bool(m.spec.get("interior"))
        exit_mat = interior and m.tile(tx, ty) == "0"
        f = self.follower
        if (not exit_mat and (f.x, f.y) == (tx, ty) and self.follower_creature() is not None
                and abs(f.x - p.x) + abs(f.y - p.y) == 1):
            return [], (next(d for d, v in DIRS.items() if v == (f.x - p.x, f.y - p.y)), None)

        def passable(x, y):
            if interior and m.tile(x, y) == "0" and (x, y) != (tx, ty):
                return False         # don't leave the building on the way
            return self.can_walk(p, x, y)

        dist, prev = {start: 0}, {start: None}
        queue = deque([start])
        while queue:
            cur = queue.popleft()
            for d, (dx, dy) in DIRS.items():
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt not in dist and passable(*nxt):
                    dist[nxt], prev[nxt] = dist[cur] + 1, (cur, d)
                    queue.append(nxt)

        def route(goal):
            out = []
            while prev[goal] is not None:
                goal, d = prev[goal]
                out.append(d)
            return out[::-1]

        goals = []    # (tile to stand on, direction to face or None, steps after it)
        npc = next((n for n in self.npcs if n.visible and (n.x, n.y) == (tx, ty)), None)
        if exit_mat:
            if (tx, ty) == start:
                goals.append((start, None, ["down"]))
            else:
                goals.append(((tx, ty), None, []))
        elif self.interactable(tx, ty):
            for d, (dx, dy) in DIRS.items():
                stand = (tx - dx, ty - dy)
                if stand in m.counters:          # someone behind a shop counter
                    stand = (tx - 2 * dx, ty - 2 * dy)
                goals.append((stand, d, []))
        elif (tx, ty) in m.doors:
            goals.append(((tx, ty + 1), None, ["up"]))
        elif (tx, ty) in dist:
            extra = []
            ch = m.tile(tx, ty)
            if ch.isdigit() and ch != "0":       # a way out at the edge of the map
                extra = (["left"] if tx == 0 else ["right"] if tx == m.w - 1 else
                         ["up"] if ty == 0 else ["down"] if ty == m.h - 1 else [])
            goals.append(((tx, ty), None, extra))
        reachable = [g for g in goals if g[0] in dist]
        if reachable:
            stand, face, extra = min(reachable, key=lambda g: dist[g[0]])
            return route(stand) + extra, ((face, npc) if face else None)
        # out of reach (water, a wall...): get as close as possible
        best = min(dist, key=lambda t: (abs(t[0] - tx) + abs(t[1] - ty), dist[t]))
        return route(best), None

    def end_walk(self):
        """A tapped walk has arrived: turn to what was tapped and use it."""
        face, npc = self.walk_then
        self.walk_then = None
        p = self.player
        if npc is not None and npc.visible and abs(npc.x - p.x) + abs(npc.y - p.y) == 1:
            face = next(d for d, v in DIRS.items() if v == (npc.x - p.x, npc.y - p.y))
        p.dir = face
        self.interact()

    def update(self, dt):
        super().update(dt)
        st = self.game.state
        if self.banner_t > 0:
            self.banner_t -= dt
        for t in list(self.timers):
            t[0] -= dt
            if t[0] <= 0:
                self.timers.remove(t)
                t[1]()
        # NPC movement
        for n in self.npcs:
            if not n.visible:
                continue
            if n.update(dt):
                pass
            if not n.moving and n.path:
                d = n.path.pop(0)
                dx, dy = DIRS[d]
                n.start_move(d)
            elif not n.moving and n.path_done:
                cb, n.path_done = n.path_done, None
                cb()
            elif not n.moving and n.spec.get("wander") and not self.busy:
                n.wander_t -= dt
                if n.wander_t <= 0:
                    n.wander_t = random.uniform(1.5, 4.5)
                    d = random.choice(list(DIRS))
                    n.dir = d
                    if random.random() < 0.55:
                        self.try_wander(n, d)
        # player
        p = self.player
        arrived = p.update(dt)
        if arrived:
            st.x, st.y = p.x, p.y
            if not p.path and not self.busy:
                self.on_step()
        if not p.moving and p.path:
            d = p.path.pop(0)
            p.start_move(d)
        elif not p.moving and p.path_done:
            cb, p.path_done = p.path_done, None
            cb()
        self.update_follower(dt)
        self.update_fx(dt)
        if self.script:
            self.script.update()
            if self.script.done:
                self.script = None
                self.refresh_npcs()
                if self.pending_scripts:
                    self.run_script(self.pending_scripts.pop(0))
        if (self.walk or self.walk_then) and (self.busy or self.game.top is not self):
            self.walk, self.walk_then = [], None
        if not self.busy and not p.moving and self.game.top is self:
            self.input_move(dt)
            if self.walk_then and not self.walk and not p.moving and not self.busy and self.game.top is self:
                self.end_walk()
        if self.walk_mark:
            x, y, mt = self.walk_mark
            self.walk_mark = (x, y, mt + dt) if mt + dt < 0.6 else None
        st.dir = p.dir

    def update_fx(self, dt):
        cam = self.camera()
        self.ambient.update(dt, cam)
        self.update_weather()
        self.weather_fx.update(dt)
        self.smoke_t -= dt
        if self.smoke_t <= 0:
            self.smoke_t = 0.32
            for (x, y) in self.chimneys:
                if cam[0] - 60 < x < cam[0] + SCREEN_W + 60 and cam[1] - 120 < y < cam[1] + SCREEN_H + 60:
                    self.ambient.smoke(x, y)
        # now and then a patch of tall grass rustles: something is hiding in there
        for k in list(self.rustle):
            self.rustle[k] -= dt
            if self.rustle[k] <= 0:
                del self.rustle[k]
        self.rustle_t -= dt
        if self.rustle_t <= 0:
            self.rustle_t = random.uniform(1.2, 3.0)
            p = self.player
            for _ in range(8):
                x, y = p.x + random.randint(-7, 7), p.y + random.randint(-5, 5)
                if self.map.tile(x, y) == '"' and (x, y) != (p.x, p.y) and self.map.spec.get("encounters"):
                    self.rustle[(x, y)] = 0.7
                    self.ambient.burst("grass", x * TILE + TILE / 2, y * TILE + 10, 3)
                    break
        p = self.player
        if p.moving and p.progress < 0.05 and getattr(self, "_last_step", None) != (p.x, p.y):
            self._last_step = (p.x, p.y)
            ch = self.map.tile(p.x, p.y)
            foot = (p.px + TILE / 2, p.py + TILE - 4)
            if ch == '"':
                self.ambient.burst("grass", p.x * TILE + TILE / 2, p.y * TILE + TILE - 6, 5)
            elif p.speed > 6:
                self.ambient.burst("snowpuff" if self.map.theme in ("snow", "summit") else "dust", *foot, n=3)

    def input_move(self, dt):
        p = self.player
        d = self.held_dir()
        if d is None:
            self.turn_timer = 0
            return
        if d != p.dir and self.turn_timer <= 0:
            p.dir = d
            self.turn_timer = 0.09
            return
        if self.turn_timer > 0:
            self.turn_timer -= dt
            if self.turn_timer > 0:
                return
        p.speed = 8.5 if touch.running() else 4.6
        dx, dy = DIRS[d]
        nx, ny = p.x + dx, p.y + dy
        if self.map.tile(nx, ny) is None:
            ch = self.map.tile(p.x, p.y)
            if ch and ch.isdigit():
                self.warp(ch)
            else:
                self.walk, self.walk_then = [], None
            return
        if (nx, ny) in self.map.doors and d == "up":
            self.door(self.map.doors[(nx, ny)])
            return
        if self.map.spec.get("interior") and d == "down" and self.map.tile(p.x, p.y) == "0":
            self.warp("0")
            return
        if self.can_walk(p, nx, ny):
            p.start_move(d)
            if self.walk and self.walk[0] == d:
                self.walk.pop(0)
        else:
            if self.walk:                       # something stepped into the tapped route
                self.walk, self.walk_then = [], None
                return
            if self.bump_t <= 0:
                self.game.sfx("bump")
                self.bump_t = 0.3
        self.bump_t -= dt

    bump_t = 0.0

    # ------------------------------------------------------------------
    def on_step(self):
        st = self.game.state
        p = self.player
        if self.map.spec.get("interior") and self.map.tile(p.x, p.y) == "0":
            self.warp("0")
            return
        # triggers
        for trig in self.map.spec.get("triggers", []):
            if (p.x, p.y) in [tuple(t) for t in trig["tiles"]]:
                if st.cond(trig.get("if"), trig.get("unless")):
                    from .story import SCRIPTS
                    self.run_script(SCRIPTS[trig["script"]](self, None))
                    return
        # scripts that start on any step in this map
        for trig in self.map.spec.get("step_scripts", []):
            if st.cond(trig.get("if"), trig.get("unless")):
                from .story import SCRIPTS
                self.run_script(SCRIPTS[trig["script"]](self, None))
                return
        # trainers
        for n in self.npcs:
            s = n.spec
            if not n.visible or not s.get("trainer") or not s.get("sight") or st.has("beat_" + s["trainer"]):
                continue
            dx, dy = DIRS[n.dir]
            for i in range(1, s["sight"] + 1):
                tx, ty = n.x + dx * i, n.y + dy * i
                if (tx, ty) == (p.x, p.y):
                    from .story import trainer_script
                    self.run_script(trainer_script(self, n, spotted=True))
                    return
                if not self.map.walkable(tx, ty, st.flags) or self.occupied(tx, ty, n):
                    break
        st.bump("steps")
        if st.phase == "night":
            st.bump("night_steps")
        if st.stat("spray_steps") > 0:
            st.stats["spray_steps"] -= 1
            if st.stats["spray_steps"] == 0:
                from .story import say
                self.run_script(iter([say("The Calm Spray wore off.")]))
            return
        # wild encounters
        if self.map.tile(p.x, p.y) == '"' and self.map.spec.get("encounters") and st.party:
            if random.random() < ENCOUNTER_RATE:
                self.start_wild()

    def start_wild(self, species=None, level=None, done=None, opts=None):
        if species is None:
            pick = self.pick_wild()
            if pick is None:
                return
            species, level = pick
        foe = Creature(species, level)
        self.start_battle(wild=foe, done=done, opts=opts or {})

    def cond_ok(self, cond):
        """Encounter conditions: 'day', 'night', 'dawn', 'dusk' or a weather kind (or a tuple of them)."""
        if not cond:
            return True
        conds = cond if isinstance(cond, (tuple, list)) else (cond,)
        ph = self.game.state.phase
        for c in conds:
            if c == "day" and ph in ("dawn", "day"):
                return True
            if c == "night" and ph in ("dusk", "night"):
                return True
            if c == ph or c == self.weather_kind:
                return True
        return False

    def encounter_table(self):
        """(species, lo, hi, weight) entries that can appear right now, weights changed by weather and time."""
        from ..data.maps import scaled_levels
        st = self.game.state
        out = []
        wmods = WEATHER_SPAWN.get(self.weather_kind, {})
        tmods = TIME_SPAWN.get(st.phase, {})
        for e in self.map.spec.get("encounters", []):
            sp, lo, hi, w = e[:4]
            if len(e) > 4 and not self.cond_ok(e[4]):
                continue
            types = SPECIES[sp]["types"]
            mult = max(wmods.get(t, 1.0) for t in types) * max(tmods.get(t, 1.0) for t in types)
            lo, hi = scaled_levels(self.map.spec, lo, hi, len(st.sigils))
            out.append((sp, lo, hi, w * mult))
        return out

    def pick_wild(self):
        table = self.encounter_table()
        if not table:
            return None
        total = sum(e[3] for e in table)
        r = random.uniform(0, total)
        for sp, lo, hi, w in table:
            r -= w
            if r <= 0:
                break
        return sp, random.randint(lo, hi)

    def start_battle(self, wild=None, trainer=None, done=None, opts=None):
        from .battle import Battle, EncounterFlash
        opts = opts or {}

        def after(result):
            self.game.music(map_music(self.map.key))
            st = self.game.state
            if result == "lose" and not opts.get("can_lose"):
                if self.script:
                    self.script.cancel()
                    self.script = None
                self.pending_scripts.clear()
                from .story import blackout
                self.run_script(blackout(self))
                return
            if done:
                done(result)

        def begin():
            opts.setdefault("weather", self.weather_kind)
            opts.setdefault("cave", self.climate == "cave")
            b = Battle(self.game, wild=wild, trainer=trainer, theme=self.map.spec.get("battle_theme", self.map.theme),
                       opts=opts)
            self.game.push(b, after)

        self.game.sfx("encounter")
        self.game.music("boss" if opts.get("boss") else "battle")
        self.game.push(EncounterFlash(self.game), lambda r: begin())

    def warp(self, digit):
        target = self.map.spec["warps"][digit]
        if len(target) == 4:
            key, tx, ty, d = target
            self.game.sfx("door")
            self.game.push(Fade(self.game, lambda: self.load_map(key, tx, ty, d, announce=False), 0.4))
            return
        target_map, target_digit = target
        p = self.player
        mine = sorted([(y, x) for y in range(self.map.h) for x in range(self.map.w)
                       if self.map.tile(x, y) == digit and self._edge(self.map, x, y)])
        idx = mine.index((p.y, p.x)) if (p.y, p.x) in mine else 0
        tm = GameMap(target_map)
        theirs = sorted([(y, x) for y in range(tm.h) for x in range(tm.w)
                         if tm.tile(x, y) == target_digit and self._edge(tm, x, y)])
        ty, tx = theirs[min(idx, len(theirs) - 1)]
        if ty == 0:
            d = "down"
        elif ty == tm.h - 1:
            d = "up"
        elif tx == 0:
            d = "right"
        else:
            d = "left"

        def mid():
            self.load_map(target_map, tx, ty, d)

        self.game.push(Fade(self.game, mid, 0.5))

    @staticmethod
    def _edge(m, x, y):
        return x == 0 or y == 0 or x == m.w - 1 or y == m.h - 1

    # ------------------------------------------------------------------
    def facing(self):
        dx, dy = DIRS[self.player.dir]
        return self.player.x + dx, self.player.y + dy

    def interact(self):
        st = self.game.state
        fx_, fy_ = self.facing()
        fx, fy = fx_, fy_
        for n in self.npcs:
            if n.visible and (n.x, n.y) == (fx, fy):
                self.talk(n)
                return
        if (fx, fy) in self.map.counters:
            dx, dy = DIRS[self.player.dir]
            for n in self.npcs:
                if n.visible and (n.x, n.y) == (fx + dx, fy + dy):
                    self.talk(n)
                    return
        if (fx, fy) in self.map.inspect:
            self.inspect(self.map.inspect[(fx, fy)])
            return
        f = self.follower
        c = self.follower_creature()
        if c and (f.x, f.y) == (fx, fy) and not f.moving:
            from .story import say
            if f.x != self.player.x:
                f.hface = "left" if f.x > self.player.x else "right"
            self.ambient.burst("heart", f.px + TILE / 2, f.py - 6)
            self.game.sfx("blip")
            mood = ("is happy to be walking with you!", "looks at you proudly.", "nuzzles you affectionately.",
                    "seems full of energy today!")
            msg = "%s %s" % (c.name, random.choice(mood)) if c.hp > c.max_hp // 3 else \
                "%s looks tired. Maybe it needs some rest..." % c.name
            self.run_script(iter([say(msg)]))
            return
        if (fx, fy) in self.map.signs:
            from .story import say
            self.run_script(iter([say(self.map.signs[(fx, fy)])]))
            return
        if (fx, fy) in self.map.items:
            item, n, flag = self.map.items[(fx, fy)]
            if flag not in st.flags:
                from .story import pickup
                self.run_script(pickup(self, item, n, flag))
                return
        if (fx, fy) in self.map.doors and self.player.dir == "up":
            self.door(self.map.doors[(fx, fy)])

    def talk(self, n):
        from .story import SCRIPTS, trainer_script, say
        st = self.game.state
        s = n.spec
        if n.look not in ("seal", "legend") and not n.look.startswith("legend:"):
            n.dir = OPPOSITE[self.player.dir]
        if s.get("gift") and "gift_" + n.id not in st.flags and not s.get("trainer"):
            from .story import gift_script
            self.run_script(gift_script(self, n))
        elif s.get("script"):
            self.run_script(SCRIPTS[s["script"]](self, n))
        elif s.get("trainer") and not st.has("beat_" + s["trainer"]):
            self.run_script(trainer_script(self, n, spotted=False))
        elif s.get("trainer"):
            self.run_script(iter([say(s.get("after", "..."), TRAINERS[s["trainer"]]["name"])]))
        else:
            t = s.get("text", "...")
            if isinstance(t, list):
                for cond, msg in t:
                    if cond is None or st.has(cond):
                        t = msg
                        break
            self.run_script(iter([say(t)]))

    def door(self, door):
        kind, extra, index = door
        key = "in:%s:%d" % (self.map.key, index)
        if key not in MAPS:
            from .story import door_script
            self.run_script(door_script(self, kind, extra))
            return
        if extra == "eclipse_tower" and not self.game.state.has("beat_lyra"):
            from .story import say
            self.run_script(iter([say("A shimmering purple barrier seals the doors of the Eclipse Tower.\n"
                                      "Maybe a Warden's power could break through it...")]))
            return
        ex, ey = MAPS[key]["interior"]["entry"]
        self.game.sfx("door")
        self.game.push(Fade(self.game, lambda: self.load_map(key, ex, ey, "up", announce=False), 0.4))

    def inspect(self, what):
        from .story import say, SCRIPTS
        st = self.game.state
        if isinstance(what, list):
            for cond, msg in what:
                if cond is None or st.has(cond):
                    what = msg
                    break
        if isinstance(what, str) and what.startswith("script:"):
            self.run_script(SCRIPTS[what[7:]](self, None))
        else:
            self.run_script(iter([say(what)]))

    # ------------------------------------------------------------------
    def camera(self):
        mw, mh = self.map.w * TILE, self.map.h * TILE
        p = self.player
        if mw <= SCREEN_W:
            cx = (mw - SCREEN_W) // 2
        else:
            cx = int(min(max(p.px + TILE / 2 - SCREEN_W / 2, 0), mw - SCREEN_W))
        if mh <= SCREEN_H:
            cy = (mh - SCREEN_H) // 2
        else:
            cy = int(min(max(p.py + TILE / 2 - SCREEN_H / 2, 0), mh - SCREEN_H))
        return cx, cy

    def draw(self, surf):
        surf.fill((14, 14, 22))
        m = self.map
        cx, cy = self.camera()
        t = self.t
        theme = m.theme
        surf.blit(self.ground, (-cx, -cy))
        x0, y0 = max(0, cx // TILE), max(0, cy // TILE)
        x1, y1 = min(m.w, (cx + SCREEN_W) // TILE + 2), min(m.h, (cy + SCREEN_H) // TILE + 2)
        flags = self.game.state.flags
        # animated ground: swaying grass and flowers, glinting water
        for y in range(y0, y1):
            row = m.rows[y]
            for x in range(x0, x1):
                ch = row[x]
                if ch == '"':
                    fr = int(t * 1.6 - x * 0.35 + y * 0.1) % 2
                    jx = 0
                    if (x, y) in self.rustle:
                        fr = int(t * 14) % 2
                        jx = int(math.sin(t * 40) * 2)
                    surf.blit(world_art.grass_blades(theme, m.variants[y][x], fr), (x * TILE - cx + jx, y * TILE - cy))
                elif ch == "f":
                    fr = int(t * 1.2 + x * 0.5) % 2
                    surf.blit(world_art.flowers(theme, m.variants[y][x], fr), (x * TILE - cx, y * TILE - cy))
        for (gx, gy, kind, ph) in m.glints:
            sx, sy = gx - cx, gy - cy
            if -16 < sx < SCREEN_W and -16 < sy < SCREEN_H:
                k = int(t * 2.2 + ph * 3)
                if k % 4 != 3 or kind == "void":
                    surf.blit(world_art.glint(kind, int(t * 6 + ph)), (sx - 8, sy - 3))
        # depth-sorted sprites
        drawables = []
        view = pygame.Rect(cx - 96, cy - 64, SCREEN_W + 192, SCREEN_H + 160)
        for o in m.objects:
            sort_y, kind, prm = o
            if sort_y < view.top or sort_y > view.bottom + 96:
                continue
            drawables.append((sort_y, 0, kind, prm))
        for a in [n for n in self.npcs if n.visible] + [self.player]:
            drawables.append((a.py + TILE, 1, "actor", a))
        f = self.follower
        if self.follower_creature() is not None:
            drawables.append((f.py + TILE - 0.5, 1, "follower", f))
        drawables.sort(key=lambda d: (d[0], d[1]))
        if self.walk_mark:
            mx, my, mt = self.walk_mark
            k = 1 - mt / 0.6
            rw, rh = int(30 - 10 * k), int(14 - 5 * k)
            ring = pygame.Surface((rw + 4, rh + 4), pygame.SRCALPHA)
            pygame.draw.ellipse(ring, (255, 244, 170, int(230 * k)), ring.get_rect(), 3)
            surf.blit(ring, (mx * TILE + TILE // 2 - rw // 2 - 2 - cx, my * TILE + TILE - 10 - rh // 2 - 2 - cy))
        lights = []
        fnt = font(20, True)
        frame = int(t * 3) % 4
        for sort_y, _, kind, prm in drawables:
            if kind == "actor":
                self.draw_actor(surf, prm, cx, cy)
            elif kind == "follower":
                self.draw_follower(surf, prm, cx, cy)
            elif kind == "tree":
                x, y, v = prm
                img = world_art.tree(theme, v)
                sx = x * TILE + TILE // 2 - img.get_width() // 2 - cx
                if -img.get_width() < sx < SCREEN_W:
                    surf.blit(img, (sx, (y + 1) * TILE - img.get_height() + 2 - cy))
            elif kind == "building":
                bx, by, bkind, style = prm
                img, _ = world_art.building(bkind, theme, style, fnt)
                ox, oy = world_art.building_offset(bkind)
                surf.blit(img, (bx * TILE + ox - cx, by * TILE + oy - cy))
                bw, bh = world_art.BUILD_SIZE[bkind]
                for spot in world_art.window_spots(bkind, bw, bh, style):
                    lk = spot[2] if len(spot) > 2 else "window"
                    lights.append((bx * TILE + spot[0] - cx, by * TILE + spot[1] - cy, lk, bx + spot[0]))
            elif kind == "prop":
                pk, x, y, fw, fh, var = prm
                if pk == "iwindow":
                    var = {"day": 0, "dawn": 1, "dusk": 2, "night": 3}.get(self.game.state.phase, 0)
                img = world_art.prop(pk, theme, int(t * 6), var)
                surf.blit(img, ((x + fw / 2) * TILE - img.get_width() // 2 - cx, (y + fh) * TILE - img.get_height() - cy))
                if pk in LIGHT_PROPS:
                    gx = (x + fw / 2) * TILE - cx
                    gy = (y + fh) * TILE - cy - LIGHT_PROPS[pk][0]
                    lights.append((gx, gy, pk, x))
            elif kind == "fence":
                x, y = prm
                img = world_art.prop("fence", theme, 0, world_art.fence_var(m, x, y))
                surf.blit(img, (x * TILE - cx, (y + 1) * TILE - img.get_height() - cy))
            elif kind == "tileprop":
                x, y, ch, v = prm
                pk = {"h": "hedge", "b": "barrel", "x": "crate", "r": "rock", "c": "crystal", "s": "sign"}[ch]
                img = world_art.prop(pk, theme, frame if pk == "crystal" and (x + y) % 3 == int(t) % 3 else 1,
                                     v if pk in ("hedge", "crate") else 0)
                surf.blit(img, (x * TILE + TILE // 2 - img.get_width() // 2 - cx,
                                (y + 1) * TILE - img.get_height() - cy))
            elif kind == "item":
                x, y = prm
                item = m.items.get((x, y))
                if item and item[2] not in flags:
                    bob = int(abs(math.sin(t * 2.5 + x)) * 4)
                    sh = pygame.Surface((18, 6), pygame.SRCALPHA)
                    pygame.draw.ellipse(sh, (0, 0, 0, 60), sh.get_rect())
                    surf.blit(sh, (x * TILE + 7 - cx, y * TILE + 22 - cy))
                    surf.blit(sprites.orb((60, 200, 190), 20), (x * TILE + 6 - cx, y * TILE + 6 - bob - cy))
                    if int(t * 2 + x) % 3 == 0:
                        gx, gy = x * TILE + 20 - cx, y * TILE + 6 - bob - cy
                        pygame.draw.line(surf, (255, 255, 255), (gx - 3, gy), (gx + 3, gy))
                        pygame.draw.line(surf, (255, 255, 255), (gx, gy - 3), (gx, gy + 3))
        self.ambient.draw_world(surf, (cx, cy))
        self.ambient.draw_clouds(surf, (cx, cy))
        p = self.player
        fx.draw_light(surf, theme, (int(p.px - cx + TILE / 2), int(p.py - cy + TILE / 2)), t)
        st = self.game.state
        dark = clock.darkness(st.clock) if self.outdoors else 0.0
        if self.outdoors:
            if self.weather_kind in ("rain", "storm", "fog", "snow", "sand", "ash"):
                dark = min(0.75, dark + 0.08)
            fx.daylight(surf, dark, clock.tint(st.clock), clock.sky_glow(st.clock) * 0.7)
        for gx, gy, kind, seed in lights:
            power = LIGHT_PROPS.get(kind, (0, 1.0, 0.0))[2]
            k = max(power, min(1.0, dark * 1.8)) if kind not in WINDOW_LIKE else min(1.0, max(0.0, dark - 0.15) * 2.2)
            if k <= 0.02:
                continue
            flick = 0.85 + 0.15 * math.sin(t * 9 + seed) if kind in ("campfire", "torch") else 1.0
            col, rad = LIGHT_COLORS.get(kind, ((120, 80, 26), 46))
            g = fx.glow(rad, tuple(int(c * k * flick) for c in col))
            surf.blit(g, (gx - rad, gy - rad), special_flags=pygame.BLEND_RGB_ADD)
        if self.outdoors:
            self.weather_fx.draw(surf, dark)
        cond_badge(surf, SCREEN_W - 12, 12, self.weather_kind if self.outdoors else "none", st.phase,
                   clock.clock_text(st.clock))
        if self.banner_t > 0:
            a = min(1, self.banner_t * 2, (2.5 - self.banner_t) * 4)
            w = font(30, True).size(m.name)[0] + 40
            r = pygame.Rect(16, int(-50 + 66 * a), w, 46)
            panel(surf, r, fill=(44, 52, 74), border=(240, 214, 120), width=3)
            text(surf, m.name, (r.x + 20, r.y + 12), 30, TEXT_LIGHT, bold=True)

    def draw_actor(self, surf, a, cx, cy):
        m = self.map
        img = sprites.person(a.look, a.dir, a.frame())
        ox = (TILE - img.get_width()) // 2
        oy = TILE - img.get_height() - 4
        bob = 0
        if a.look == "legend" or a.look.startswith("legend:"):
            bob = int(math.sin(self.t * 3) * 3)
        elif not a.moving and a.look not in ("seal",):
            bob = 0
        surf.blit(img, (a.px - cx + ox, a.py - cy + oy + bob))
        if m.tile(a.x, a.y) == '"' and not a.moving:
            fr = int(self.t * 1.6 - a.x * 0.35 + a.y * 0.1) % 2
            surf.blit(world_art.grass_overlay(m.theme, fr), (a.px - cx, a.py - cy + TILE // 2))
        if a.exclaim > 0:
            e = sprites.exclaim()
            surf.blit(e, (a.px - cx + 8, a.py - cy - 26))

    def draw_follower(self, surf, f, cx, cy):
        c = self.follower_creature()
        if c is None:
            return
        if f.dir in ("left", "right"):
            f.hface = f.dir
        size = 64
        img = sprites.creature(c.species, size, flip=(f.hface == "right"))
        hop = abs(math.sin(f.anim * math.pi)) * 5 if f.moving else abs(math.sin(self.t * 2.2)) * 1.5
        cxp, fy, fw, floating = sprites.footprint(c.species)
        base_y = f.py + TILE - 3 - cy
        if floating:
            hop += 6 + math.sin(self.t * 2.5) * 3
        sw = max(14, int(fw * size * 0.7))
        sh = pygame.Surface((sw, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 60), sh.get_rect())
        surf.blit(sh, (f.px - cx + TILE / 2 - sw / 2, base_y - 5))
        x = f.px - cx + TILE / 2 - (cxp if f.hface != "right" else 1 - cxp) * size
        y = base_y - fy * size - hop
        surf.blit(img, (x, y))
        if self.map.tile(f.x, f.y) == '"' and not f.moving:
            fr = int(self.t * 1.6 - f.x * 0.35 + f.y * 0.1) % 2
            surf.blit(world_art.grass_overlay(self.map.theme, fr), (f.px - cx, f.py - cy + TILE // 2))
