"""Walking through Lirien: movement, meetings, doors, battles and everything that starts a scene."""
import random


from .. import audio, clock, deep, encounters, fx, land, living, people_gfx, places, settings, touch, ui
from ..actors import RUN, SNEAK, WALK, Critter, Friend, Partner, Person, Player, Prop, Wild
from ..data.cast import CAST, look_of, name_of
from ..data.region import PLACES, ZONES
from ..settings import DIRS, OPPOSITE, SCREEN_H, SCREEN_W, TILE
from ..story import Teller
from .ow_act import Act
from .ow_draw import Draw

MAX_WILD = 7
SPAWN_EVERY = 1.1


class Overworld(Draw, Act, ui.Scene):
    wants_menu = True
    pause_clock = False
    always_update = True

    def __init__(self, game, state):
        super().__init__(game)
        game.state, game.overworld = state, self
        self.state = state
        people_gfx.set_player(**state.look)
        self.dt = 0.0
        self.parts = fx.Particles(150)
        self.sky = fx.Weather("clear")
        self.weather = "clear"
        self.zone = ""
        self.seasons = [0, 0, 0, 0, 0]
        self.shake = self.flash = self.dark = self.dark_goal = 0.0
        self.cam_goal, self.cam_off, self.cam_speed = None, [0.0, 0.0], 1.0
        self.script = None
        self.scene_music = None
        self.queue = []                      # scripts that wait
        self.ready = False
        self.people, self.extras, self.props = {}, {}, {}
        self.drops, self.wilds, self.rustles, self.bushes = [], [], [], {}
        self.banner = None
        self.quiet = False                   # nobody attacks
        self.quiet_t = 0.0
        self.order = []                      # directions, last pressed first
        self.turn_t = 0.0
        self.stood = 0.0
        self.spawn_t = 0.0
        self.last_day = clock.day_number(state.clock)
        self.last_phase = state.phase
        self.player = Player(state.x, state.y, state.dir)
        self.partner = self.friend = None
        self.stand_in = False
        self.tap_goal = None
        self.hint = None
        self.init_draw()
        self.living = living.Living(self)
        self.teller = Teller(self)
        self.area = None
        self.load(state.map, state.x, state.y, state.dir)
        self.living.new_day(first=True)

    # ------------------------------------------------------------------ maps
    def load(self, name, x, y, d="down", story=False):
        st = self.state
        if name == "undersong":
            name = self.next_floor(1)
        elif name.startswith("undersong"):
            pass
        self.ready = False
        old = self.area.name if self.area else None
        self.area = places.area(name)
        m = self.area.map
        if self.area.kind == "deep":
            if (x, y) == (0, 0):
                x, y = m.free_in(m.start, random.Random(m.rng.random()))
            self.seasons = [m.tone] * 5
        else:
            self.seasons = places.seasons(st)
        m.set_seasons(self.seasons)
        m.open = {tuple(int(v) for v in k.split(":")[1].split(",")) for k in st.cleared if k.split(":")[0] == name}
        if self.area.kind != "deep":
            m.shut = set()
        st.map, st.x, st.y, st.dir = name, x, y, d
        p = self.player
        p.put(x, y, d)
        p.trail = []
        p.boat = p.swim = bool(self.area.kind == "world" and m.is_water(x, y))
        p.pose = None
        self.wilds, self.drops, self.rustles, self.bushes = [], [], [], {}
        self.parts.p = []
        if not story:
            self.extras, self.props = {}, {}
            self.cam_goal = None
            self.cam_off = [0.0, 0.0]
        else:
            self.props = {k: v for k, v in self.props.items() if getattr(v, "keep", False)}
        self.new_leader()
        self.new_friend()
        self.build_statics()
        self.refresh_people(True)
        self.living.enter(old)
        self.deep = None
        if self.area.kind == "deep":
            deep.dress(self)
        z = self.area.zone(x, y)
        self.zone = ""
        self.enter_zone(z, first=True)
        self.look_at_sky(True)
        if self.area.kind == "world":
            st.explore(x, y)
        self.ready = True
        self.quiet_t = max(self.quiet_t, 1.0)

    def next_floor(self, depth):
        st = self.state
        st.depth = depth
        st.counters["deep_seed"] = st.counters.get("deep_seed", 0) + 1
        st.records["deep"] = max(st.records.get("deep", 0), depth)
        st.taken = {t for t in st.taken if not t.startswith("undersong:")}
        return "undersong:%d:%d" % (depth, st.counters["deep_seed"])

    def place_name(self):
        return self.area.title(self.player.x, self.player.y)

    def enter_zone(self, z, first=False):
        """The player has come into another zone: banner, music, fog and discoveries."""
        st = self.state
        old, self.zone = self.zone, z
        if self.area.kind == "world":
            town = z in PLACES
            if town and z not in st.towns:
                st.towns.add(z)
                st.bump("towns")
                self.discovery(PLACES[z]["name"], "New town discovered", "town")
            elif not town and z not in st.caves:
                st.caves.add(z)
                st.bump("zones")
                if z != "sea":
                    self.discovery(ZONES[z][0], "New area discovered", "map")
            elif old and old != "sea" or first:
                self.show_banner()
            name = "town_" + z if town else z
            if name not in st.played_scenes:
                st.played_scenes.append(name)
        else:
            if self.area.kind == "cave" and z not in st.caves:
                st.caves.add(z)
                st.bump("zones")
                self.discovery(self.area.title(), "New place discovered", "cave")
            else:
                self.banner = None
                self.show_banner()
        self.play_music()

    def show_banner(self, sub=None):
        t = self.place_name()
        if t:
            if sub is None:
                sub = "%s, %s" % (clock.SEASONS[self.season_here()], clock.WEATHER_NAMES.get(self.weather, "") or clock.PHASE_NAMES[self.state.phase]) if self.area.outdoor else ""
            self.banner = [t, sub.rstrip(", "), 0.0, None]

    def discovery(self, name, what, icon):
        self.banner = [name, what, 0.0, icon]
        self.sfx("discover")

    def season_here(self):
        p = self.player
        return self.seasons[self.area.quarter(p.x, p.y)]

    def play_music(self):
        p = self.player
        if self.scene_music:
            self.game.music(self.scene_music)
            return
        here = (self.area.name, self.zone)
        self.game.music(next((s.music for q, s in self.teller.active() if s.music and s.base in here), None) or self.living.music() or self.area.music(p.x, p.y))

    def look_at_sky(self, now=False):
        """Weather at the player's place."""
        st, p = self.state, self.player
        a = self.area
        if a.outdoor:
            w = clock.weather(a.climate(p.x, p.y), st.clock, st.forced_weather or st.events.get("weather"), self.season_here())
        else:
            w = "none"
        if w != self.weather or now:
            if not now and a.outdoor and w not in ("clear", "none") and self.weather in ("clear", "sunny"):
                self.living.weather_news(w)
            self.weather = w
            kind = w if w not in ("clear", "none") else "clear"
            if kind == "clear" and a.outdoor:
                kind = {0: "petals", 2: "leaves"}.get(self.season_here(), "clear") if self.zone not in ("sea", "tacet", "crescendo", "canticle") else "clear"
                if a.climate(p.x, p.y) == "snow" and st.phase == "night":
                    kind = "aurora"
            self.sky.set(kind)

    def time_jump(self):
        self.look_at_sky(True)
        self.wilds = []
        self.refresh_people(True)
        self.season_check()
        self.living.new_day()

    def season_check(self):
        if self.area.kind != "deep":
            s = places.seasons(self.state)
            if s != self.seasons:
                self.seasons = s
                self.area.map.set_seasons(s)
                self.new_season_look()

    # ------------------------------------------------------------------ who is here
    def new_leader(self):
        c = self.state.leader()
        p = self.player
        if c is None or p.boat or self.area.kind == "room" and self.area.name.endswith("quiet"):
            self.partner = None
            p.tail = [f for f in (self.friend,) if f]
            return
        if self.partner is None or self.partner.c is not c or self.partner.owner is not p:
            self.partner = Partner(p, c)
        else:
            self.partner.reset()
        self.partner.back = 1
        p.tail = [f for f in (self.partner, self.friend) if f]

    def new_friend(self):
        who = self.state.companion
        if not who or self.player.boat or self.stand_in:
            self.friend = None
            self.player.tail = [f for f in (self.partner,) if f]
            return
        look = "pip_r" if who == "pip" and self.state.has("A8_done") else who
        if self.friend is None or self.friend.id != who or self.friend.look != look:
            self.friend = Friend(self.player, 2 if self.partner else 1, look, CAST[who][0], who)
        else:
            self.friend.reset()
        self.friend.back = 2 if self.partner else 1
        self.player.tail = [f for f in (self.partner, self.friend) if f]

    def refresh_people(self, new=False):
        """Puts everybody where they belong now: daily life first, then the people of running quests."""
        name = self.area.name
        self.player.look = self.state.memory.get("costume", "player")
        want = {}
        for f in self.living.folk_on(name):
            want[f["id"]] = f
        hide = set()
        for q, s in reversed(self.teller.active()):
            hide.update(s.hide)
            for who, (m, x, y), d, opts in s.spots(self.state):
                if m == name:
                    base = who.split("#")[0]
                    nm, look = name_of(base), look_of(base)
                    want[who] = dict(id=who, name=self.game.fmt(nm), look=next((o[5:] for o in opts if o.startswith("look=")), look), x=x, y=y, dir=d, wander=2 if "wander" in opts else 0,
                                     still="wander" not in opts, species=next((o[4:] for o in opts if o.startswith("mon=")), None), story=True, sleep="sleep" in opts, grey="grey" in opts,
                                     run="run" in opts)
                elif who in want:
                    del want[who]
        who = self.state.companion
        if not want.get(who, {}).get("story"):
            hide.add(who)
        for k in hide:
            want.pop(k, None)
        if (who in want) != self.stand_in:   # the companion has a part of their own in this scene
            self.stand_in = who in want
            self.new_friend()
        old = {} if new else self.people
        self.people = {}
        for k, f in want.items():
            a = old.get(k)
            if a is not None and getattr(a, "spec", None) == (f["x"], f["y"], f["look"], f.get("species")):
                self.people[k] = a
                continue
            if f.get("species"):
                n = Critter(f["x"], f["y"], f["species"], False, f["wander"], k, f["name"])
                n.asleep, n.grey = f.get("sleep", False), f.get("grey", False)
            else:
                n = Person(f["x"], f["y"], f["dir"], f["look"], f["name"], k, f["wander"], f.get("still", False))
            n.spec = (f["x"], f["y"], f["look"], f.get("species"))
            n.data = f
            if a is not None and not new and f.get("run", not f.get("story")):
                # someone changes the place: walk there if it is near
                path = self.area.map.path((a.x, a.y), (f["x"], f["y"]), 900)
                if path and len(path) < 30:
                    n.put(a.x, a.y, a.dir)
                    n.go(path, run=bool(f.get("run")))
            self.people[k] = n
        # objects of running quests
        self.props = {k: v for k, v in self.props.items() if not getattr(v, "quest", False)}
        for q, s in self.teller.active():
            for id_, key, (m, x, y), solid in s.things(self.state):
                if m == name:
                    pr = Prop(key, x, y, solid, id_)
                    pr.quest = True
                    self.props[id_] = pr
        self.occupied()

    def occupied(self):
        """Tiles where somebody stands."""
        o = {}
        for a in self.people.values():
            if a.solid and not a.hidden:
                o[(a.x, a.y)] = a
        for a in self.extras.values():
            if a.solid and not a.hidden:
                o[(a.x, a.y)] = a
        self.taken_tiles = o
        self.prop_tiles = {}
        for pr in self.props.values():
            if pr.solid:
                w = (land.things.info(pr.key) or [0] * 10)[9].get("w", 1) if land.things.info(pr.key) else 1
                for i in range(w):
                    self.prop_tiles[(pr.x + i, pr.y)] = pr
        return o

    def blocked_by(self, x, y, me):
        """Is somebody else in the way?"""
        a = self.taken_tiles.get((x, y))
        if a is not None and a is not me:
            return True
        if (x, y) in self.prop_tiles:
            return True
        if me is not self.player and (x, y) == (self.player.x, self.player.y):
            return True
        for w in self.wilds:
            if w is not me and (w.x, w.y) == (x, y):
                return True
        return False

    def can_walk(self, a, x, y):
        """Townspeople and Wildlings stay off stairs, doors and roads out."""
        m = self.area.map
        return m.can_step(a.x, a.y, x, y) and not self.blocked_by(x, y, a) and (x, y) not in self.area.doors and (x, y - 1) not in self.area.doors

    def wild_ground(self, x, y):
        z = self.area.zone(x, y)
        return z not in PLACES

    def find_path(self, a, goal, near=False):
        m = self.area.map
        block = {t for t, o in self.taken_tiles.items() if o is not a} | set(self.prop_tiles)
        if a is not self.player:
            block.add((self.player.x, self.player.y))
        block.discard(goal)
        p = m.path((a.x, a.y), goal, 6000, block, near)
        if p is None:
            p = m.path((a.x, a.y), goal, 6000, (), near)
        return p

    # ------------------------------------------------------------------ keys
    def act(self, a):
        if a in DIRS:
            if a in self.order:
                self.order.remove(a)
            self.order.insert(0, a)
            self.tap_goal = None
            return
        if self.script or not self.ready:
            return
        p = self.player
        if a == "a":
            if not p.moving:
                self.interact()
        elif a == "menu":
            from .menu import MainMenu
            self.sfx("menu")
            self.game.push(MainMenu(self.game))
        elif a == "map":
            self.open_map()
        elif a == "journal":
            from .journal import Journal
            self.sfx("menu")
            self.game.push(Journal(self.game))
        elif a == "team":
            from .menu import TeamScreen
            self.sfx("menu")
            self.game.push(TeamScreen(self.game), lambda r: self.new_leader())
        elif a == "bag":
            from .bag import BagScreen
            self.sfx("menu")
            self.game.push(BagScreen(self.game))
        elif a == "call":
            if not p.moving:
                self.pet_partner()
        elif a == "r":
            self.next_tracked()
        elif a == "l":
            settings.opt["minimap"] = not settings.opt["minimap"]
            self.sfx("move")

    def release(self, a):
        pass

    def tap(self, pos):
        if super().tap(pos):
            return True
        if self.script or not self.ready:
            return True
        cx, cy = self.view_at
        x, y = (pos[0] + cx) // TILE, (pos[1] + cy) // TILE
        if self.who_at(x, y + 1) and not self.who_at(x, y):
            y += 1                            # tapped on the head
        p = self.player
        if (x, y) == (p.x, p.y):
            self.interact()
            return True
        if abs(p.x - x) + abs(p.y - y) == 1 and (self.who_at(x, y) or self.area.map.is_solid(x, y) or (x, y) in self.prop_tiles):
            p.face(x, y)
            self.interact()
            return True
        solid = self.area.map.is_solid(x, y) or self.who_at(x, y)
        path = self.area.map.path((p.x, p.y), (x, y), 2600, set(self.prop_tiles) | set(self.taken_tiles), near=bool(solid))
        if path:
            self.tap_goal = (path, (x, y) if solid else None)
            self.sfx("blip")
        return True

    def next_tracked(self):
        act = [q for q, s in self.teller.active()]
        if len(act) > 1:
            ids = [q.id for q in act]
            i = ids.index(self.state.tracked) if self.state.tracked in ids else -1
            order = sorted(ids)
            i = order.index(self.state.tracked) if self.state.tracked in order else -1
            self.state.tracked = order[(i + 1) % len(order)]
            self.sfx("move")
            self.track_t = 0.0

    def open_map(self, mode="look"):
        if not self.state.count("Lirien Map") and not self.state.has("map"):
            self.say_quick("You have no map yet.")
            return
        from .worldmap import WorldMap
        self.sfx("map")
        self.game.push(WorldMap(self.game, mode))

    # ------------------------------------------------------------------ time
    def update(self, dt):
        super().update(dt)
        st = self.game.stack
        i = st.index(self) if self in st else 0
        if any(s.opaque for s in st[i + 1:]):
            return
        self.dt = dt
        top = self.game.top is self
        self.area.map.update(dt)
        self.occupied()
        if self.script is None and self.queue and top:
            self.script = self.queue.pop(0)
        if self.script is not None:
            self.run_step()
        elif top and self.ready:
            self.control(dt)
        self.player.update(dt, self)
        if self.partner:
            self.partner.update(dt, self)
        if self.friend:
            self.friend.update(dt, self)
        for a in list(self.people.values()) + list(self.extras.values()):
            a.update(dt, self)
        self.quiet_t = max(0.0, self.quiet_t - dt)
        self.quiet = bool(self.script) or self.quiet_t > 0 or not top
        for w in list(self.wilds):
            w.update(dt, self)
        self.life(dt, top)
        self.update_draw(dt)

    def run_script(self, gen):
        """Starts a scene of the story (or lets it wait for the present one)."""
        if self.script is None:
            self.script = gen
            self.player.path = []
            self.tap_goal = None
        else:
            self.queue.append(gen)

    def run_step(self):
        try:
            next(self.script)
        except StopIteration:
            self.script = None
            self.scene_music = None
            self.play_music()
            self.cam_goal = None
            self.dark_goal = 0.0
            self.quiet_t = max(self.quiet_t, 1.2)
            if self.stand_in:
                self.refresh_people()
            if self.ready and not self.queue:
                self.teller.on_step()

    def life(self, dt, top):
        """Clock, weather, wild ones, events."""
        st = self.state
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn_t = SPAWN_EVERY
            if top and not self.script:
                self.spawn_wilds()
            self.look_at_sky()
            ph = st.phase
            if ph != self.last_phase:
                self.last_phase = ph
                self.refresh_people()
                self.teller.on_step()
            day = clock.day_number(st.clock)
            if day != self.last_day:
                self.last_day = day
                self.season_check()
                self.living.new_day()
                self.refresh_people()
        self.living.update(dt)

    # ------------------------------------------------------------------ walking
    def control(self, dt):
        p = self.player
        self.turn_t = max(0.0, self.turn_t - dt)
        if p.moving:
            self.stood = 0.0
            return
        p.sneaking = touch.held("b") and not p.boat
        d = next((a for a in self.order if touch.held(a)), None)
        for a in list(self.order):
            if not touch.held(a) and a != d:
                self.order.remove(a)
        if d is None:
            if self.tap_goal:
                self.walk_tap()
                return
            self.stood += dt
            if int(self.stood) != int(self.stood - dt):
                self.teller.on_still(int(self.stood))
            return
        if p.pose:
            p.pose = None
        if p.dir != d and self.stood > 0.1:
            p.dir = d
            self.stood = 0.0
            self.turn_t = 0.075
            return
        if self.turn_t > 0:
            return
        self.try_step(d)

    def walk_tap(self):
        p = self.player
        path, use = self.tap_goal
        if not path:
            self.tap_goal = None
            if use:
                p.face(*use)
                self.interact()
            return
        nx, ny = path[0]
        if abs(nx - p.x) + abs(ny - p.y) != 1:
            self.tap_goal = None
            return
        from ..actors import toward
        old = (p.x, p.y)
        self.try_step(toward(p.x, p.y, nx, ny), len(path) > 4)
        if (p.x, p.y) == old:
            self.tap_goal = None
        else:
            path.pop(0)

    def step_time(self, force_run=False):
        p = self.player
        if p.boat:
            return 0.13
        if p.sneaking:
            return SNEAK
        run = touch.held("run") or touch.run
        if run != settings.opt["auto_run"] or force_run:
            if self.area.kind == "room":
                return 0.15
            return RUN * (0.76 if self.state.count("Swift Boots") else 1.0)
        return WALK

    def try_step(self, d, force_run=False):
        p, m = self.player, self.area.map
        out = self.area.leave(p.x, p.y, d)
        if out:
            self.go_through(out)
            return
        nx, ny = p.x + DIRS[d][0], p.y + DIRS[d][1]
        p.dir = d
        for w in self.wilds:
            if (w.x, w.y) == (nx, ny) or w.moving and (w.px, w.py) == (nx, ny):
                self.contact(w, True)
                return
        if self.blocked_by(nx, ny, p):
            self.bump()
            return
        if p.boat:
            if m.can_step(p.x, p.y, nx, ny, True):
                ashore = not m.is_water(nx, ny)
                self.depart(d, 0.13)
                if ashore:
                    p.boat = p.swim = False
                    self.sfx("splash")
                    self.new_leader()
                    self.new_friend()
            else:
                self.bump()
            return
        if m.can_step(p.x, p.y, nx, ny):
            self.depart(d, self.step_time(force_run))
        elif m.is_water(nx, ny) and self.state.count("Skiff") and m.top_at(nx, ny) in (0, 15) and self.area.kind == "world":
            p.boat = p.swim = True
            self.partner = self.friend = None
            self.sfx("splash")
            self.depart(d, 0.2)
        else:
            self.bump()

    def depart(self, d, time):
        p = self.player
        p.step(d, time)
        self.foot(p)

    def bump(self):
        if self.stood == 0.0 and self.turn_t <= 0:
            self.turn_t = 0.28
            self.sfx("bump")
        self.player.pose = None

    def arrived(self):
        """The player stands on a new tile."""
        st, p, a = self.state, self.player, self.area
        st.x, st.y, st.dir = p.x, p.y, p.dir
        n = st.bump("steps")
        lead = st.leader()
        if lead and n % 90 == 0:
            lead.add_bond(1)
        if n % 64 == 0:
            self.hatch_eggs(64)
        if a.kind == "world":
            d = a.enter(p.x, p.y)
            if d:
                self.go_in(d)
                return
            if n % 2 == 0:
                st.explore(p.x, p.y)
            z = a.zone(p.x, p.y)
            if z != self.zone:
                self.enter_zone(z)
                self.look_at_sky()
        elif a.kind == "deep":
            if deep.stepped(self):
                return
        if self.teller.on_step():
            return
        if self.living.stepped(p.x, p.y):
            return
        g = st.memory.get("guide")
        if g and a.kind == "world" and abs(g[0] - p.x) + abs(g[1] - p.y) <= 3:
            st.memory.pop("guide")                       # the place marked on the map is reached
            self.sfx("discover")
            p.show("star", 1.4)
        for r in list(self.rustles):
            if (r[0], r[1]) == (p.x, p.y):
                self.rustles.remove(r)
                self.surprise(r)
                return
        for w in self.wilds:
            if (w.x, w.y) == (p.x, p.y) and not w.moving:
                self.contact(w, True)
                return

    def go_in(self, d):
        n, x, y, f, door = d
        why = self.living.locked(n, door)
        p = self.player
        if why:
            p.put(p.x, p.y + 1, "up")
            for g in (self.partner, self.friend):
                if g:
                    g.reset()
            self.sfx("no")
            self.say_quick(why)
            return
        self.sfx("door" if self.area.kind == "world" and "/" in n else "stairs")
        self.travel(n, x, y, f)

    def go_through(self, out):
        n, x, y, f = out
        why = self.living.locked_exit(self.area.name, n)
        if why:
            self.say_quick(why)
            return
        self.sfx("door" if n == "world" and self.area.kind == "room" else "stairs")
        self.travel(n, x, y, f)

    def travel(self, n, x, y, f, kind="fade", after=None):
        self.ready = False

        def go():
            self.load(n, x, y, f)

        def done(r):
            if after:
                after()
            self.teller.on_step()
            self.autosave(True)
        self.game.push(ui.Fade(self.game, go, kind, 0.22), done)

    # ------------------------------------------------------------------ wild ones
    def spawn_wilds(self):
        a, m, p, st = self.area, self.area.map, self.player, self.state
        if a.kind == "room" or a.name == "ferry" or self.living.calm_place():
            self.wilds = []
            return
        keep = []
        for w in self.wilds:
            far = max(abs(w.x - p.x), abs(w.y - p.y))
            if w.special or not (far > 24 or w.life < 0 and far > 13):
                keep.append(w)
        self.wilds = keep
        top = MAX_WILD if a.kind == "world" else 5
        if st.buff_on("incense"):
            top += 3
        if p.boat:
            top = 5
        rustle = a.kind == "world" and len(self.rustles) < 2 and random.random() < 0.16
        if len(self.wilds) < top or rustle:
            for _ in range(9):
                x = p.x + random.choice((-1, 1)) * random.randint(6, 17)
                y = p.y + random.choice((-1, 1)) * random.randint(4, 12)
                if not m.inside(x, y) or self.blocked_by(x, y, None):
                    continue
                z = a.zone(x, y)
                if z in PLACES:
                    continue
                water = m.is_water(x, y)
                if water and (m.top_at(x, y) not in (0, 15) or not p.boat and random.random() < 0.6):
                    continue
                if not water and (m.is_solid(x, y) or m.top_at(x, y) in (10, 11) or m.mat_at(x, y) == land.ROAD):
                    continue
                grass = m.top_at(x, y) == land.GRASS
                if a.kind == "world" and not water and not grass and random.random() < 0.45:
                    continue
                if rustle and grass and len([r for r in self.rustles if r]) < 2:
                    self.rustles.append([x, y, random.uniform(14, 26)])
                    return
                if len(self.wilds) >= top:
                    return
                self.add_wild(x, y, z, water)
                return
        for r in self.rustles:
            r[2] -= SPAWN_EVERY
        self.rustles = [r for r in self.rustles if r[2] > 0 and max(abs(r[0] - p.x), abs(r[1] - p.y)) < 26]

    def wild_zone(self, z):
        return {"crescendo": "crescendo_in", "refrain": "refrain_in"}.get(z, z) if self.area.kind == "cave" else z

    def make_wild(self, x, y, z, water=False, hidden=False):
        a, st = self.area, self.state
        return encounters.wild(st, self.wild_zone(z), a.level(x, y), st.phase, self.weather, self.seasons[a.quarter(x, y)], water, hidden, a.depth)

    def add_wild(self, x, y, z, water=False, c=None, mood=None):
        c = c or self.make_wild(x, y, z, water)
        if c is None:
            return None
        w = Wild(x, y, c, mood or encounters.mood(c, self.state.phase), water)
        self.wilds.append(w)
        self.state.see(c.species, c.rare, z)
        self.living.saw(w)
        return w

    def surprise(self, r):
        """Something jumps out of the rustling grass."""
        z = self.area.zone(r[0], r[1])
        if random.random() < 0.22:
            self.living.found_in_grass()
            return
        c = self.make_wild(r[0], r[1], z, hidden=True)
        if c:
            self.state.see(c.species, c.rare, z)
            self.fight_wild([c], None)

    def contact(self, w, mine):
        """Player and wild Wildling meet. mine: the player walked into it."""
        if self.script or self.quiet and not mine or not self.ready:
            return
        if w.special:
            w.special(w)
            return
        p = self.player
        first = None
        if mine and (w.asleep or w.behind(p) and not w.alert):
            first = "us"
        elif not mine and OPPOSITE[p.dir] != w.dir and not (p.dir == OPPOSITE[w.dir]):
            first = "them"
        group = [w.c]
        for o in self.wilds:
            if o is not w and not o.special and abs(o.x - w.x) + abs(o.y - w.y) <= 3 and len(group) < 2 and o.water == w.water:
                group.append(o.c)
        self.fight_wild(group, w, first)

    def fight_wild(self, group, w=None, first=None):
        st = self.state
        two = bool(st.companion) or len(st.party) > 1 and encounters.progress(st) >= 1 and random.random() < 0.3 and sum(not c.fainted for c in st.party) > 1
        if two and len(group) < 2 and random.random() < 0.6:
            z = self.area.zone(self.player.x, self.player.y)
            c = self.make_wild(self.player.x, self.player.y, z, bool(w and w.water))
            if c:
                group.append(c)
                st.see(c.species, c.rare, z)
        if not two:
            group = group[:1]
        foes = [encounters.Team("", group, wild=True)]
        size = (2 if two else 1, len(group))

        def done(r):
            self.after_wild(r, w, group)
        rare = any(c.rare for c in group)
        kw = {}
        if "one_each" in st.rules:
            met = st.memory.setdefault("one_each", [])
            kw["can_catch"] = self.zone not in met
            if self.zone in met:
                self.game.toast("No orbs here", "You have already met your Wildling of this place.", "shield", "window")
            else:
                met.append(self.zone)
        self.fight(foes, [st.companion] if st.companion else (), done, size=size, kind="wild", music="battle_rare" if rare else "battle", first=first, wild=True, **kw)

    def fight(self, foes, friends=(), done=None, size=None, kind="trainer", backdrop=None, music="duel", before=(), after=None, coins=None, wild=False, story=False, **kw):
        """Puts a battle on the screen; done(result) is called afterwards."""
        from .battle import BattleScene
        st, p, a = self.state, self.player, self.area
        light = self.daylight() if a.outdoor else (255, 255, 255)
        terrain = {"forest": "forest"}.get(a.zone(p.x, p.y), "meadow") if a.kind == "world" else "cave"
        if not wild:
            kw.setdefault("coins", encounters.prize(foes, st) if coins is None else coins)
        b = encounters.build(st, foes, friends, size, kind, self.weather, terrain, **kw)
        self.battle = b
        first_new = [t for t in foes for m in t.members]
        for t in foes:
            for m in t.members[:b.size[1]]:
                if not wild:
                    st.see(m.species, m.rare)

        def end(r):
            self.after_battle(b, r)
            if done:
                done(r)
        name = backdrop or a.backdrop(p.x, p.y, self.seasons)
        place = a.zone(p.x, p.y)
        sc = BattleScene(self.game, b, end, name, light, music, before=before, after=after, place=place)
        self.sfx("encounter")
        self.game.music(music)
        gx, gy = p.pixel()
        cx, cy = self.view_at
        self.player.path = []
        self.tap_goal = None
        self.game.push(ui.Fade(self.game, lambda: self.game.stack.insert(self.game.stack.index(self) + 1, sc), "battle", 0.42, focus=(int(gx - cx), int(gy - cy) - 24)))
        return first_new

    def after_battle(self, b, r):
        st = self.state
        st.harmony = b.gauge[0]
        st.bump("battles")
        st.bump("wins" if r in ("win", "caught") else "losses" if r == "lose" else "runs")
        for k in ("combos", "crits", "cres"):
            st.bump(k, b.stats[k])
        st.records["max_dmg"] = max(st.records.get("max_dmg", 0), b.stats["max_dmg"])
        for c in b.fell:
            st.bump("beaten")
        if len(b.teams[0]) > 1:
            st.bump("duo_battles")
        self.new_kin(b)
        self.play_music()
        self.occupied()
        self.living.after_battle(b, r)
        self.grown = [c for c in st.party if b.levels.get(c.uid)] if isinstance(b.levels, dict) else []
        if r != "lose" and self.grown:
            self.run_script(self.evolutions(list(self.grown)))
        if "retire" in st.rules:
            for c in [c for c in st.party if c.fainted]:
                if len(st.party) > 1:
                    st.party.remove(c)
                    c.heal_full()
                    c.mark = c.mark or "retired"
                    st.box.append(c)
                    self.game.toast("%s retires" % c.name, "The rules of your challenge.", "undo", "window")
        self.new_leader()

    def new_kin(self, b):
        """Wildlings that fight side by side grow closer."""
        st = self.state
        me = next((t for t in b.teams[0] if t.human), None)
        ids = sorted(str(c.uid) for c in st.party if me and c.uid in me.met)
        for i, x in enumerate(ids):
            for y in ids[i + 1:]:
                k = x + "|" + y
                st.kin[k] = st.kin.get(k, 0) + 1

    def evolutions(self, grown):
        from .evolve import Evolve
        from ..script import Stage
        s = Stage(self)
        for c in grown:
            for _ in range(2):
                t = c.evolve_target(self.state.phase, self.weather, self.zone)
                if not t:
                    break
                ok = yield from s.scene(Evolve(self.game, c, t))
                if not ok:
                    break
        self.new_leader()

    def after_wild(self, r, w, group):
        if w in self.wilds and r in ("win", "caught"):
            self.wilds.remove(w)
        elif w in self.wilds:
            w.tired, w.alert, w.life = 8.0, 0.0, min(w.life, 20)
        self.wilds = [o for o in self.wilds if o is w or o.c not in group]
        self.quiet_t = 2.2
        b = self.battle
        if r == "lose":
            self.run_script(self.faint())
            return
        got = b.caught if isinstance(b.caught, list) else [b.caught] if b.caught else []
        if got:
            self.run_script(self.new_friends(got))
        if r == "win":
            self.state.bump("won_" + self.zone)
            self.living.loot(b)

    def new_friends(self, got):
        from ..script import Stage
        s = Stage(self)
        for c in got:
            first = not self.state.caught(c.species)
            c.met = None
            self.state.bump("caught")
            if c.rare:
                self.state.bump("rares")
            if first:
                from .dex import DexNew
                self.state.add_creature(c, self.place_name())
                yield from s.scene(DexNew(self.game, c))
            else:
                self.state.add_creature(c, self.place_name())
            i = yield from s.tell("Would you like to give *%s* a name of its own?" % c.species, choices=["Yes", "No"], cancel=1)
            if i == 0:
                from .entry import TextEntry
                n = yield from s.scene(TextEntry(self.game, "Name for %s" % c.species, "", 12, True))
                if n:
                    c.nickname = n
            if c in self.state.box:
                yield from s.tell("Your team is full. *%s* waits for you in the nestbox of every Haven." % c.name)
        self.new_leader()
        self.living.caught(got)
        self.autosave()

    def faint(self):
        """The whole team is exhausted: back to the last Haven."""
        from ..script import Stage
        s = Stage(self)
        st = self.state
        lost = 0 if st.difficulty == "story" else min(1500, st.coins // (20 if st.difficulty == "normal" else 10))
        yield from s.wait(0.3)
        st.coins -= lost
        st.bump("faints")

        def go():
            st.heal_party()
            self.load(*st.respawn[:3], "down")
        yield from s.fade(go, hold=0.6)
        yield from s.tell("You carried your tired team to the nearest safe place. Everybody has rested well." + (" (%d coins got lost on the way.)" % lost if lost else ""))

    # ------------------------------------------------------------------ small things
    def say_quick(self, txt, who=None, look=None, mood="neutral"):
        self.game.push(ui.Dialogue(self.game, txt, who, look, mood, side="right"))

    def autosave(self, soft=False):
        """Saves on its own; soft: not more often than every half minute."""
        st = self.state
        if not settings.opt["autosave"] or self.game.headless:
            return
        if soft and st.time - getattr(self, "saved_at", -99) < 30:
            return
        self.saved_at = st.time
        st.save()
        self.save_t = 1.6

    def add_rep(self, who, n):
        st = self.state
        old = living.rank(st.rep.get(who, 0))
        st.rep[who] = st.rep.get(who, 0) + n
        new = living.rank(st.rep[who])
        if new > old:
            self.living.promoted(who, new)

    def hatch_eggs(self, n):
        st = self.state
        if not st.eggs:
            return
        n = n * (2 if st.buff_on("egg") else 1)
        for e in list(st.eggs):
            e[1] -= n
            if e[1] <= 0 and not self.script:
                st.eggs.remove(e)
                self.run_script(self.hatch(e[0]))
                break

    def hatch(self, c):
        from ..script import Stage
        from .moments import Hatch
        s = Stage(self)
        yield from s.scene(Hatch(self.game, c))
        self.state.bump("hatched")
        yield from s.join(c)


def start(game, state, intro=False):
    """Begin or continue an adventure."""
    from .. import story
    story.load_all()
    places.name_isle(state.memory.get("isle"))
    audio.stop_music()
    game.toasts = []
    ow = Overworld(game, state)
    game.replace_all(ow)
    ow.teller.on_step()
    return ow


__all__ = ["Overworld", "start", "SCREEN_W", "SCREEN_H"]
