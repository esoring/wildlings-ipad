"""The map of Lirien: a window over the blurred land with zoom, clouds over unknown places, legend, markers and travel."""
import math

import pygame

from .. import clock, icons, mapart, places, touch, ui
from ..data import habitats
from ..data.region import HARVEST, LONE, PLACES, SUNSTAGE, ZONES
from ..settings import SCREEN_H, SCREEN_W, opt
from ..ui import DIM, EDGE, GOLD, INK, LINE, OFF, Scene, text

BUILDING = {"prelude": "windmill:red:0", "ariamere": "opera:blue:0", "cadenza": "castle:slate:0", "rondo": "clocktower:rust:0", "meadowsong": "barn:red:0", "chorus": "arena:blue:0",
            "embersong": "bathhouse:red:0", "canticle": "temple:sand:0"}
TOWN = {
    "prelude": "A sleepy village by the sea. Your grandmother grew up here, and it smells of fresh bread.", "ariamere": "Town of music students on the shore of Lake Legato. Warden Maren keeps the *Tide Chime*.",
    "cadenza": "A castle in the eternal snow. Warden Isolde keeps the *Frost Chime*.", "rondo": "Clockmakers and miners. Nothing here is ever late. Warden Tolland keeps the *Iron Chime*.",
    "meadowsong": "Fields, barns and the sanctuary. The Wardens Barley and Rye keep the *Meadow Chime*.", "chorus": "The great harbour, home of the Chorus Cup. Warden Volta keeps the *Spark Chime*.",
    "embersong": "Hot springs and good food under the volcano. Warden Brasa keeps the *Ember Chime*.", "canticle": "Tents around an old temple. Warden Sefa keeps the *Dune Chime*."}
LAND = {        # landmarks: name, tile, text
    "sunstage": ("Sunstage", SUNSTAGE, "A stage of warm stone, older than every town."), "harvest": ("Harvest Stones", HARVEST, "A ring of stones that hums when the wind is right."),
    "old_cantor": ("Old Cantor", "wild/old_cantor", "The oldest tree of the land. Somebody lives in it."), "refrain_shrine": ("Refrain Shrine", "wild/refrain_shrine", "Where the Song is said to end. Or to begin."),
    "crossroads_inn": ("Crossroads Inn", "wild/crossroads_inn", "Beds, stew and good stories."), "ranger_lodge": ("Ranger Lodge", "wild/ranger_lodge", "Rangers with muddy boots and work for you."),
    "beekeeper": ("The Beekeeper", "wild/beekeeper", "Honey. Ring twice, then duck."), "herbalist": ("Odette's Hut", "wild/herbalist", "Herbs, hot meals, sharp tongue."),
    "hermit": ("The Hermit", "wild/hermit", "Somebody who likes riddles better than visitors."), "shipwreck": ("The Shipwreck", "wild/shipwreck", "She ran aground in the year of the Great Dissonance."),
}
CAVE = {        # caves: map -> door
    "echo_hollow": "wild/echo_hollow", "glasswind": "cadenza/glasswind", "mine": "rondo/mine", "crescendo": "wild/crescendo_cave", "spire_a": "wild/spire", "vault": "wild/undersong_gate",
    "grotto_falls": "wild/grotto_falls", "grotto_strand": "wild/grotto_strand", "grotto_tomb": "wild/grotto_tomb", "grotto_den": "wild/grotto_den", "grotto_drift": "wild/grotto_drift", "grotto_fen": "wild/grotto_fen"}
MARKS = ("marker", "star", "heart", "gift", "leaf", "question")
EVENT = {"festival": "flag", "shimmer": "star", "swarm": "pawprint", "merchant": "coin", "storm": "storm", "bounty": "sword"}
STORY_ICON = {"A": "mask", "B": "wing", "C": "music", "P": "sea", "F": "note", "side": "quest"}
FIT, LEG = 522 / 208, 156


class WorldMap(Scene):
    drag_step = 1

    def __init__(self, game, mode="look"):
        super().__init__(game)
        self.st, self.ow, self.mode = game.state, game.overworld, mode
        self.r = pygame.Rect(16, 10, 928, 620)
        self.v = pygame.Rect(20, 62, 920, 522)
        self.back = None
        st, ow = self.st, self.ow
        self.me = places.outside(ow.area.name, *(ow.player.x, ow.player.y))
        self.seasons = tuple(places.seasons(st))
        self.bits = list(st.fog_bits())
        self.pic = mapart.view(self.seasons, self.bits)
        self.legend = st.memory.get("map_legend", 1)
        self.z = FIT
        self.zi = 0
        self.zooms = (FIT, 5.0, 10.0)
        self.ux, self.uy = float(self.me[0]), float(self.me[1])
        if mode == "treasure" and st.tmap:
            self.ux, self.uy = st.tmap[0] + 0.5, st.tmap[1] + 0.5
            self.zi, self.z = 1, 5.0
        self.cx, self.cy = 152.0, 104.0
        self.free = False
        self.cx, self.cy = self.aim()
        self.shot, self.shot_tag = None, None
        self.pins = self.make_pins()
        self.moved = 0.0
        self.busy = None               # picture of a flight
        old = st.memory.get("map_seen")
        self.fresh = [n for n in range(len(self.bits)) if self.bits[n] and old and old[n] != "1"][:140]
        st.memory["map_seen"] = "".join("1" if b else "0" for b in self.bits)
        st.set("map_used")

    # ---------------------------------------------------------------- what there is to see
    def open_at(self, x, y):
        i, j = int(x) // 8, int(y) // 8
        return 0 <= i < 38 and 0 <= j < 26 and bool(self.bits[j * 38 + i])

    def make_pins(self):
        st, out = self.st, []
        for k, p in PLACES.items():
            if k in st.towns:
                x, y = p["o"][0] + p["size"][0] / 2, p["o"][1] + p["size"][1] / 2
                out.append(dict(kind="town", id=k, x=x, y=y, name=p["name"], text=TOWN[k]))
        for k, (n, at, d) in LAND.items():
            x, y = at if isinstance(at, tuple) else places.front_of(at)[1:]
            if self.open_at(x, y):
                out.append(dict(kind="land", id=k, x=x + 0.5, y=y + 0.5, name=n, text=d))
        for k, door in CAVE.items():
            x, y = places.front_of(door)[1:]
            if self.open_at(x, y) and (k in st.caves or not k.startswith("grotto")):
                been = k in st.caves
                a = places.CAVES[k]
                out.append(dict(kind="cave", id=k, x=x + 0.5, y=y - 0.5, name=a["name"].split(",")[0], text="Around level %d." % a["level"] + (" You have been inside." if been else " You have not been inside yet.")))
        for i, m in enumerate(st.marks):
            out.append(dict(kind="mark", id=i, x=m[0] + 0.5, y=m[1] + 0.5, name="Your marker", text="Placed by you.", icon=m[2]))
        seen = {}
        for q, s in self.ow.teller.active():
            t = self.ow.teller.target(q, s)
            if not t:
                continue
            x, y = places.outside(*t)
            n = seen[(x // 6, y // 6)] = seen.get((x // 6, y // 6), 0) + 1
            out.append(dict(kind="quest", id=q.id, x=x + 0.5, y=y + 0.5, name=q.title, text=self.game.fmt(s.text), icon=STORY_ICON[q.story], on=st.tracked == q.id, dx=(n - 1) * 22))
        for q in self.ow.teller.offers():
            w = self.ow.living.where(q.giver)
            if w:
                x, y = places.outside(*w)
                if self.open_at(x, y):
                    out.append(dict(kind="offer", id=q.id, x=x + 0.5, y=y + 0.5, name="Somebody needs help", text="Talk to people here.", icon="talk", dx=0))
        e = st.events
        z = e.get("zone") or e.get("town")
        if e.get("kind") in EVENT and z:
            x, y = self.middle(z)
            if self.open_at(x, y) or z in st.towns or z in st.caves:
                out.append(dict(kind="event", id="event", x=x, y=y, name=e.get("name", "Today"), text=e.get("text", ""), icon=EVENT[e["kind"]], dx=-24))
        if st.tmap:
            out.append(dict(kind="cross", id="cross", x=st.tmap[0] + 0.5, y=st.tmap[1] + 0.5, name="X marks the spot", text="The treasure of your old map. Bring a shovel."))
        g = st.memory.get("guide")
        if g:
            out.append(dict(kind="guide", id="guide", x=g[0] + 0.5, y=g[1] + 0.5, name="Your goal", text="The arrow shows you the way."))
        return out

    @staticmethod
    def middle(z):
        if z in PLACES:
            return places.town_center(z)
        o = ZONES[z][1]
        return (sum(p[0] for p in o) / len(o), sum(p[1] for p in o) / len(o)) if o else (150, 190)

    # ---------------------------------------------------------------- geometry
    def middle_x(self):
        return self.v.x + (self.v.w - (LEG if self.legend else 0)) / 2

    def at(self, x, y):
        return self.middle_x() + (x - self.cx) * self.z, self.v.centery + (y - self.cy) * self.z

    def tile(self, pos):
        return self.cx + (pos[0] - self.middle_x()) / self.z, self.cy + (pos[1] - self.v.centery) / self.z

    def aim(self):
        """Middle of the picture that keeps the cursor in sight."""
        z = self.zooms[self.zi]
        hw, hh = (self.v.w - (LEG if self.legend else 0)) / 2 / z, self.v.h / 2 / z
        x = 152.0 if hw * 2 >= 296 else max(hw - 4, min(308 - hw, self.ux))
        y = 104.0 if hh * 2 >= 204 else max(hh - 3, min(211 - hh, self.uy))
        return x, y

    def near(self, x, y, reach):
        best, bd = None, reach
        order = {"cross": -4, "guide": 3, "quest": -3, "mark": -2, "town": -4, "event": 2, "offer": 3}
        for p in self.pins:
            px, py = self.at(p["x"], p["y"])
            d = math.hypot(px + p.get("dx", 0) - x, py - y) + order.get(p["kind"], 0)
            if d < bd:
                best, bd = p, d
        return best

    def chosen(self):
        return self.near(*self.at(self.ux, self.uy), 20)

    # ---------------------------------------------------------------- input
    def act(self, a):
        if self.busy:
            return
        if a in ("b", "map", "menu"):
            self.sfx("back")
            self.close()
        elif a == "r":
            self.zoom(1)
        elif a == "l":
            self.zoom(-1)
        elif a == "a":
            self.press()
        elif a in ("team", "journal"):
            self.toggle_legend()
        elif a == "bag":
            self.home()

    def toggle_legend(self):
        self.legend = 0 if self.legend else 1
        self.st.memory["map_legend"] = self.legend
        self.sfx("move")

    def home(self):
        self.ux, self.uy = float(self.me[0]), float(self.me[1])
        self.free = False
        self.sfx("move")

    def zoom(self, d):
        n = max(0, min(len(self.zooms) - 1, self.zi + d))
        if n != self.zi:
            self.zi = n
            self.free = False
            self.sfx("page")

    def wheel(self, y):
        self.zoom(1 if y > 0 else -1)

    def drag_px(self, d):
        if self.busy or self.zi == 0:
            return
        self.free = True
        z = self.z
        x, y = self.cx - d[0] / z, self.cy - d[1] / z
        x, y = max(0, min(304, x)), max(0, min(208, y))
        self.ux += x - self.cx
        self.uy += y - self.cy
        self.cx, self.cy = x, y

    def tap(self, pos):
        if self.busy:
            return True
        if super().tap(pos):
            return True
        if self.v.collidepoint(pos):
            p = self.near(pos[0], pos[1], 26)
            was = self.chosen()
            if p and was is p:
                self.press()
            elif p:
                self.ux, self.uy = p["x"], p["y"]
                self.sfx("move")
            else:
                x, y = self.tile(pos)
                if math.hypot((x - self.ux) * self.z, (y - self.uy) * self.z) < 18:
                    self.press()
                else:
                    self.ux, self.uy = max(1, min(303, x)), max(1, min(207, y))
            return True
        return False

    def can_fly(self):
        ow = self.ow
        if not self.st.count("Glider"):
            return "You need a glider to travel through the air."
        if not (ow.area.kind == "world" or ow.area.outdoor and ow.area.name != "ferry"):
            return "You can only take off under the open sky."
        if ow.living.calm_place() or self.st.has("no_fly"):
            return "Not now. Something is going on here."
        return None

    def press(self):
        p = self.chosen()
        st = self.st
        x, y = int(self.ux), int(self.uy)
        opts = []
        if p and p["kind"] == "town":
            opts.append(("Travel here", "Glider", self.can_fly() is None, lambda: self.fly(p["id"])))
        if p and p["kind"] == "quest" and st.tracked != p["id"]:
            opts.append(("Follow this quest", "pin", True, lambda: self.follow(p["id"])))
        if p and p["kind"] in ("guide",):
            opts.append(("Forget this goal", "undo", True, lambda: self.guide(None)))
        elif p and p["kind"] != "quest":
            opts.append(("Show me the way", "arrow_up", True, lambda: self.guide([int(p["x"]), int(p["y"])])))
        if p and p["kind"] == "mark":
            i = p["id"]
            opts.append(("Another picture", "paint", True, lambda: self.repaint(i)))
            opts.append(("Take it away", "undo", True, lambda: self.unmark(i)))
        elif opts:
            opts.append(("Place a marker", "marker", len(st.marks) < 24, lambda: self.mark(x, y)))
        if not opts:
            self.mark(x, y)
            return
        self.sfx("ok")

        def done(i):
            if i is not None:
                opts[i][3]()
        if len(opts) == 1:
            opts[0][3]()
        else:
            self.game.push(ui.Menu(self.game, [o[:3] for o in opts], title=p["name"]), done)

    def mark(self, x, y):
        st = self.st
        if len(st.marks) >= 24:
            self.sfx("no")
            return
        st.marks.append([x, y, "marker"])
        self.sfx("discover")
        self.pins = self.make_pins()

    def repaint(self, i):
        def done(k):
            if k is not None:
                self.st.marks[i][2] = MARKS[k]
                self.pins = self.make_pins()
        self.game.push(ui.Menu(self.game, [(m.capitalize(), m, True) for m in MARKS], title="Which picture?"), done)

    def unmark(self, i):
        self.st.marks.pop(i)
        self.sfx("poof")
        self.pins = self.make_pins()

    def follow(self, q):
        self.st.tracked = q
        self.st.memory.pop("guide", None)
        self.pins = self.make_pins()

    def guide(self, to):
        if to:
            self.st.memory["guide"] = to
        else:
            self.st.memory.pop("guide", None)
        self.sfx("ok")
        self.pins = self.make_pins()

    def fly(self, town):
        why = self.can_fly()
        if why:
            self.sfx("no")
            self.game.push(ui.Dialogue(self.game, why))
            return
        self.busy = Flight(self, town)
        self.sfx("jump")

    # ---------------------------------------------------------------- frame by frame
    def update(self, dt):
        super().update(dt)
        if self.busy:
            self.busy.update(dt)
            return
        dx = (touch.held("right") and 1 or 0) - (touch.held("left") and 1 or 0)
        dy = (touch.held("down") and 1 or 0) - (touch.held("up") and 1 or 0)
        if (dx or dy) and self.t > 0.15:
            self.moved = min(1.0, self.moved + dt * 3)
            v = (150 + 250 * self.moved) * dt / self.z * (0.72 if dx and dy else 1)
            self.ux, self.uy = max(1, min(303, self.ux + dx * v)), max(1, min(207, self.uy + dy * v))
            self.free = False
        else:
            if self.moved > 0:
                p = self.chosen()
                if p:                          # the cursor settles on a place nearby
                    k = min(1.0, dt * 10)
                    self.ux += (p["x"] + p.get("dx", 0) / self.z - self.ux) * k
                    self.uy += (p["y"] - self.uy) * k
            self.moved = max(0.0, self.moved - dt * 1.2)
        g = self.zooms[self.zi]
        if abs(self.z - g) > 0.004:
            self.z += (g - self.z) * min(1.0, dt * 11)
            if abs(self.z - g) < 0.02:
                self.z = g
        if not self.free:
            ax, ay = self.aim()
            k = min(1.0, dt * 9)
            self.cx += (ax - self.cx) * k
            self.cy += (ay - self.cy) * k
            if abs(ax - self.cx) * self.z < 0.6 and abs(ay - self.cy) * self.z < 0.6:
                self.cx, self.cy = ax, ay

    # ---------------------------------------------------------------- drawing
    def ground(self, surf, v):
        """The visible part of the picture, scaled."""
        tag = (round(self.cx, 3), round(self.cy, 3), round(self.z, 3), self.legend)
        if tag != self.shot_tag or self.shot is None:
            if self.shot is None:
                self.shot = pygame.Surface(v.size).convert()
            s = self.shot
            s.fill((36, 98, 204))
            k = self.z / mapart.PX
            ox, oy = self.at(0, 0)
            ox, oy = ox - v.x, oy - v.y
            x0, y0 = max(0, int(-ox / k)), max(0, int(-oy / k))
            x1, y1 = min(mapart.W, int(math.ceil((v.w - ox) / k))), min(mapart.H, int(math.ceil((v.h - oy) / k)))
            if x1 > x0 and y1 > y0:
                part = self.pic.subsurface((x0, y0, x1 - x0, y1 - y0))
                size = max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k))
                f = pygame.transform.smoothscale if k < 0.99 else pygame.transform.scale
                s.blit(f(part, size) if k != 1.0 else part, (round(ox + x0 * k), round(oy + y0 * k)))
            self.shot_tag = tag
        surf.blit(self.shot, v)

    def draw(self, surf):
        if self.busy:
            self.busy.draw(surf)
            return
        self.hot = []
        if self.back is None:
            self.back = ui.blurred(surf, 0.62)
        surf.blit(self.back, (0, 0))
        r, v = self.r, self.v
        ui.window(surf, r, "Map", "map", self)
        self.ground(surf, v)
        surf.set_clip(v)
        self.draw_sea(surf)
        self.draw_fresh(surf)
        p = self.chosen()
        self.draw_pins(surf, p)
        x, y = self.at(*self.me)
        f = mapart.face("player", 34 if self.zi == 0 else 40)
        surf.blit(f, (int(x) - f.get_width() // 2, int(y) - f.get_height() // 2))
        self.draw_cursor(surf, p, x, y)
        surf.set_clip(None)
        if self.legend:
            self.draw_legend(surf)
        if math.hypot(self.ux - self.me[0], self.uy - self.me[1]) > 1.2 or self.zi:
            self.draw_info(surf, p)
        # header: day, time, how much is known
        st = self.st
        n = round(100 * sum(self.bits) / 560)
        text(surf, "Day %d   %s" % (clock.day_number(st.clock), clock.clock_text(st.clock, opt["clock24"])), (r.x + 170, r.y + 8), "s", DIM)
        text(surf, "%d%% of the land is known" % min(100, n), (r.x + 170, r.y + 27), "s", DIM)
        surf.fill(EDGE, (r.x + 3, v.bottom, r.w - 6, 2))
        surf.fill(LINE, (r.x + 3, v.bottom + 2, r.w - 6, 2))
        items = [("r", "Zoom In"), ("l", "Zoom Out"), ("a", "Choose" if p else "Place Marker"), ("journal", "Legend"), ("b", "Close")]
        ui.hints(surf, self, items, r.x + 26, v.bottom + 12, gap=30)

    def draw_sea(self, surf):
        """Dashed ferry lines between ports the player knows."""
        for a, b, pts in mapart.SEA:
            if not self.st.has("port_" + a) or not self.st.has("port_" + b):
                continue
            xy = [self.at(*p) for p in pts]
            left = 0.0
            for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
                d = math.hypot(x1 - x0, y1 - y0)
                k = left
                while k < d:
                    e = min(d, k + 8)
                    pygame.draw.line(surf, (226, 236, 255), (x0 + (x1 - x0) * k / d, y0 + (y1 - y0) * k / d), (x0 + (x1 - x0) * e / d, y0 + (y1 - y0) * e / d), 2)
                    k += 15
                left = k - d

    def draw_fresh(self, surf):
        """Clouds drift away from what is newly known."""
        k = (self.t - 0.25) / 1.1
        if not self.fresh or k >= 1:
            return
        z = self.z / mapart.PX
        ps = mapart.puffs()
        a = int(255 * (1 - max(0.0, k)))
        for n in self.fresh:
            i, j = n % 38, n // 38
            x, y = self.at(i * 8 + 4, j * 8 + 4)
            d = max(0.0, k) * 34
            q = n * 2.4
            s = pygame.transform.scale(ps[n % 6], (int(92 * z), int(84 * z)))
            s.set_alpha(a)
            surf.blit(s, (x - s.get_width() / 2 + math.cos(q) * d, y - s.get_height() / 2 + math.sin(q) * d * 0.6))

    def draw_pins(self, surf, sel):
        big = self.z < 7.5
        t = self.t
        order = {"land": 0, "cave": 1, "town": 2, "event": 3, "offer": 4, "mark": 5, "cross": 6, "guide": 7, "quest": 8}
        for p in sorted(self.pins, key=lambda p: (p is sel, order[p["kind"]], p["y"])):
            x, y = self.at(p["x"], p["y"])
            x, y = int(x) + p.get("dx", 0), int(y)
            if not self.v.inflate(80, 80).collidepoint(x, y):
                continue
            k = p["kind"]
            if k == "town":
                if big:
                    f = max(0.35, min(1.0, 1.35 - self.z / 7.5))
                    g = mapart.small(BUILDING[p["id"]], 0.29 * (f if self.z > FIT + 0.05 else 1.0), self.seasons[3] if p["id"] == "cadenza" else 0)
                    if g and self.z < 4.4:
                        s = outlined(BUILDING[p["id"]], g[0])
                        surf.blit(s, (x - s.get_width() // 2, y + 4 - s.get_height()))
                dot(surf, x, y + 6, (40, 132, 255), 9)
                if self.z > 4 or p is sel:
                    label(surf, p["name"], x, y + 20, p is sel)
            elif k in ("land", "cave"):
                (dot if k == "land" else gem)(surf, x, y, (34, 178, 92) if k == "land" else (104, 52, 190), 7 if self.zi == 0 else 9)
                if self.z > 7 or p is sel:
                    label(surf, p["name"], x, y + 13, p is sel)
            elif k == "mark":
                icons.draw(surf, p["icon"], (x - 13, y - (24 if p["icon"] == "marker" else 13)), 26)
            elif k == "cross":
                for w, c in ((9, (60, 20, 30)), (5, (236, 66, 70))):
                    pygame.draw.line(surf, c, (x - 9, y - 9), (x + 9, y + 9), w)
                    pygame.draw.line(surf, c, (x + 9, y - 9), (x - 9, y + 9), w)
            elif k == "guide":
                pygame.draw.circle(surf, (24, 28, 50), (x, y), 12 + int(2 * math.sin(t * 4)), 5)
                pygame.draw.circle(surf, (104, 230, 214), (x, y), 11 + int(2 * math.sin(t * 4)), 3)
            else:
                on = p.get("on")
                b = int(3 * abs(math.sin(t * 3.4))) if on else 0
                n = 32 if on else 24
                yy = y - 30 - b if k == "quest" else y - 26
                ui.panel(surf, (x - n // 2 - 3, yy - 3, n + 6, n + 6), "gold" if on else "tag", False)
                icons.draw(surf, p["icon"], (x - n // 2, yy), n)
                pygame.draw.polygon(surf, (24, 28, 50), [(x - 5, yy + n + 3), (x + 5, yy + n + 3), (x, yy + n + 9)])
        if self.z > 4:
            for z, d in ZONES.items():
                if d[1] and z in self.st.caves:
                    x, y = self.at(*self.middle(z))
                    if self.v.inflate(-40, -20).collidepoint(x, y):
                        text(surf, " ".join(d[0].upper()), (int(x), int(y) - 40), "s", (252, 250, 236), "center", shadow=(40, 44, 70))

    def draw_cursor(self, surf, p, mx, my):
        x, y = self.at(self.ux, self.uy)
        n = 17
        if p:
            n = 24 if p["kind"] != "town" else 30
        if math.hypot(x - mx, y - my) < 8:
            n = 27
        n += int(1.6 * math.sin(self.t * 5))
        x, y = int(x), int(y)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for w, c, o in ((5, (24, 28, 50), 1), (3, (255, 255, 255), 0)):
                    cx, cy = x + sx * n, y + sy * n
                    for (lx, ly) in ((10, w), (w, 10)):
                        q = pygame.Rect(0, 0, lx + o * 2, ly + o * 2)
                        q.x = cx - (q.w if sx > 0 else 0) + (o if sx > 0 else -o)
                        q.y = cy - (q.h if sy > 0 else 0) + (o if sy > 0 else -o)
                        surf.fill(c, q)

    def draw_legend(self, surf):
        v = self.v
        q = pygame.Rect(v.right - LEG + 2, v.y + 8, LEG - 10, v.h - 16)
        ui.panel(surf, q, "window")
        text(surf, "Legend", (q.x + 14, q.y + 8), "l", INK, shadow=EDGE)
        surf.fill((112, 122, 168), (q.x + 10, q.y + 40, q.w - 20, 2))
        self.zone((q.x, q.y, q.w, 42), self.toggle_legend)
        y = q.y + 48
        x = q.x + 28
        f = mapart.face("player", 24)
        rows = ["Player", "Town / City", "Landmark", "Dungeon /|Cave", "Quest", "Marker", "Route", "Sea Route", "Mountain", "Forest", "Water", "Desert", "Snow"]
        for i, n in enumerate(rows):
            c = y + 14
            if i == 0:
                surf.blit(f, (x - 15, c - 15))
            elif i == 1:
                dot(surf, x, c, (40, 132, 255), 9)
            elif i == 2:
                dot(surf, x, c, (34, 178, 92), 9)
            elif i == 3:
                gem(surf, x, c, (104, 52, 190), 9)
            elif i == 4:
                icons.draw(surf, "quest", (x - 12, c - 12), 24)
            elif i == 5:
                icons.draw(surf, "marker", (x - 12, c - 12), 24)
            elif i == 6:
                surf.fill(EDGE, (x - 15, c - 4, 30, 8))
                surf.fill((236, 206, 150), (x - 14, c - 3, 28, 6))
            elif i == 7:
                for k in range(3):
                    surf.fill((226, 236, 255), (x - 14 + k * 11, c - 1, 7, 3))
            else:
                patch(surf, i - 8, x, c)
            for k, part in enumerate(n.split("|")):
                text(surf, part, (q.x + 50, c - 9 - (8 if "|" in n else 0) + k * 16), "s", INK)
            y += 30
        surf.fill((112, 122, 168), (q.x + 10, y + 3, q.w - 20, 2))
        nx, ny = q.centerx, y + 10
        text(surf, "N", (nx, ny), "s", INK, "center")
        pygame.draw.polygon(surf, (244, 246, 255), [(nx, ny + 18), (nx - 10, ny + 44), (nx, ny + 37)])
        pygame.draw.polygon(surf, (190, 198, 226), [(nx, ny + 18), (nx + 10, ny + 44), (nx, ny + 37)])

    def draw_info(self, surf, p):
        """What lies under the cursor."""
        v, st = self.v, self.st
        x, y = self.at(self.ux, self.uy)
        w, h = 330, 112
        q = pygame.Rect(v.x + 8, v.bottom - h - 8, w, h)
        if q.inflate(40, 40).collidepoint(x, y):
            q.y = v.y + 8
        a = places.area("world")
        z = a.zone(max(0, min(303, int(self.ux))), max(0, min(207, int(self.uy))))
        known = self.open_at(self.ux, self.uy)
        ui.panel(surf, q, "window")
        if p:
            text(surf, p["name"], (q.x + 14, q.y + 8), "l", GOLD, shadow=EDGE, max_w=w - 28)
            ui.paragraph(surf, p["text"], (q.x + 14, q.y + 38, w - 28), "s", INK, lead=20)
            if p["kind"] == "town":
                i = 0 if st.has("chime_" + p["id"]) or p["id"] in st.chimes else 1
                if p["id"] != "prelude":
                    icons.draw(surf, "chime" if i == 0 else "chime_off", (q.right - 34, q.y + 8), 24)
        elif not known:
            text(surf, "Unknown land", (q.x + 14, q.y + 8), "l", DIM, shadow=EDGE)
            ui.paragraph(surf, "Clouds hide what is here. Go and have a look!", (q.x + 14, q.y + 40, w - 28), "s", OFF, lead=20)
        else:
            text(surf, places.zone_name(z), (q.x + 14, q.y + 8), "l", INK, shadow=EDGE, max_w=w - 28)
            qn = a.map.quarter[int(self.uy) * a.map.w + int(self.ux)]
            s = self.seasons[qn] if qn < 5 else self.seasons[4]
            icons.draw(surf, clock.SEASONS[s].lower(), (q.x + 12, q.y + 38), 24)
            text(surf, clock.SEASONS[s], (q.x + 42, q.y + 41), "s", INK)
            cl = (ZONES[z][4] if z in ZONES else a_climate(z))
            we = clock.weather(cl, st.clock, None, s)
            ic = {"clear": "sun", "sunny": "sunny"}.get(we, we)
            if icons.exists(ic):
                icons.draw(surf, ic, (q.x + 140, q.y + 38), 24)
            text(surf, clock.WEATHER_NAMES.get(we, ""), (q.x + 170, q.y + 41), "s", INK)
            if z in ZONES and z in habitats.ZONES:
                sp = {r[0] for r in habitats.ZONES[z]}
                got = sum(1 for n in sp if st.caught(n))
                text(surf, "Wildlings around level %d" % self.level_of(z), (q.x + 14, q.y + 66), "s", DIM)
                ui.bar(surf, (q.x + 14, q.y + 92, 190, 8), got / max(1, len(sp)), (120, 210, 150))
                text(surf, "%d of %d" % (got, len(sp)), (q.right - 14, q.y + 86), "s", GOLD if got == len(sp) else INK, "right")
            elif z in PLACES:
                text(surf, TOWN[z].split(".")[0] + ".", (q.x + 14, q.y + 68), "s", DIM, max_w=w - 28)

    def level_of(self, z):
        from .. import encounters
        return encounters.usual_level(self.st, ZONES[z][5])


def a_climate(z):
    from ..data.region import TOWN_ZONE
    return TOWN_ZONE[z][2]


_out, _patch = {}, []


def outlined(key, s):
    """A dark rim makes the building stand out from the ground."""
    k = (key, s.get_size())
    o = _out.get(k)
    if o is None:
        m = pygame.mask.from_surface(s, 110)
        d = m.to_surface(setcolor=(30, 32, 56, 255), unsetcolor=(0, 0, 0, 0))
        o = pygame.Surface((s.get_width() + 4, s.get_height() + 4), pygame.SRCALPHA)
        for x, y in ((0, 2), (4, 2), (2, 0), (2, 4), (1, 1), (3, 1), (1, 3), (3, 3)):
            o.blit(d, (x, y))
        o.blit(s, (2, 2))
        _out[k] = o
    return o


def dot(surf, x, y, col, r):
    pygame.draw.circle(surf, (22, 26, 52), (x, y), r + 1)
    pygame.draw.circle(surf, (250, 252, 255), (x, y), r)
    pygame.draw.circle(surf, col, (x, y), r - 2)
    surf.fill((250, 252, 255), (x - 2, y - 2, 4, 4))


def gem(surf, x, y, col, r):
    pygame.draw.circle(surf, (22, 26, 52), (x, y), r + 1)
    pygame.draw.circle(surf, (250, 252, 255), (x, y), r)
    pygame.draw.circle(surf, col, (x, y), r - 2)
    pygame.draw.polygon(surf, (250, 252, 255), [(x, y - 4), (x + 4, y), (x, y + 4), (x - 4, y)])


def label(surf, s, x, y, on):
    w = ui.width(s, "s") + 12
    q = pygame.Rect(x - w // 2, y, w, 22)
    ui.panel(surf, q, "gold" if on else "tag", False)
    text(surf, s, (x, y + 2), "s", INK, "center", shadow=EDGE)


def patch(surf, i, x, y):
    """Little pictures of the grounds for the legend."""
    if not _patch:
        cols = [((116, 104, 96), (240, 244, 252)), ((40, 128, 62), (90, 180, 86)), ((36, 110, 220), (108, 180, 250)), ((232, 186, 98), (248, 214, 140)), ((222, 234, 248), (255, 255, 255))]
        for k, (a, b) in enumerate(cols):
            s = pygame.Surface((32, 24), pygame.SRCALPHA)
            if k == 0:
                pygame.draw.polygon(s, (30, 32, 56), [(16, 0), (32, 22), (0, 22)])
                pygame.draw.polygon(s, a, [(16, 2), (29, 20), (3, 20)])
                pygame.draw.polygon(s, b, [(16, 2), (22, 11), (18, 9), (15, 13), (12, 9), (10, 11)])
            elif k == 1:
                surf_tree = mapart.small("tree:oak:1", 0.24)
                if surf_tree:
                    t = surf_tree[0]
                    s = pygame.Surface((32, max(24, t.get_height())), pygame.SRCALPHA)
                    s.blit(t, ((32 - t.get_width()) // 2, 0))
            else:
                pygame.draw.ellipse(s, (30, 32, 56), (0, 3, 32, 19))
                pygame.draw.ellipse(s, a, (2, 5, 28, 15))
                for m in ((7, 9, 8), (16, 13, 9), (12, 16, 5)):
                    s.fill(b, (m[0], m[1], m[2], 2))
            _patch.append(s)
    s = _patch[i]
    surf.blit(s, (x - s.get_width() // 2, y - s.get_height() // 2))


class Flight:
    """With the glider over the land: the map rushes by below."""

    def __init__(self, wm, town):
        self.wm, self.town = wm, town
        self.t = 0.0
        self.a = [float(v) * mapart.PX for v in wm.me]
        x, y = places.town_center(town)
        self.b = [x * mapart.PX, y * mapart.PX]
        d = math.hypot(self.a[0] - self.b[0], self.a[1] - self.b[1])
        self.time = 1.5 + min(1.6, d / 700)
        self.left = self.b[0] < self.a[0]
        self.pic = mapart.base(wm.seasons)
        self.gone = False
        self.buf = pygame.Surface((SCREEN_W // 2, SCREEN_H // 2)).convert()

    def update(self, dt):
        self.t += dt
        if self.t >= self.time and not self.gone:
            self.gone = True
            wm = self.wm
            ow = wm.ow
            x, y = places.town_center(self.town)
            wm.st.bump("trips")
            wm.close()
            ow.travel("world", x, y, "down", "white")

    def draw(self, surf):
        k = min(1.0, self.t / self.time)
        e = k * k * (3 - 2 * k)
        x, y = self.a[0] + (self.b[0] - self.a[0]) * e, self.a[1] + (self.b[1] - self.a[1]) * e - math.sin(k * math.pi) * 12
        w, h = self.buf.get_size()
        ox, oy = int(x - w / 2), int(y - h / 2)
        self.buf.fill((36, 98, 204))
        self.buf.blit(self.pic, (-ox, -oy))
        surf.blit(pygame.transform.scale(self.buf, (SCREEN_W, SCREEN_H)), (0, 0))
        up = math.sin(k * math.pi)
        cx, cy = SCREEN_W // 2, SCREEN_H // 2
        s = pygame.Surface((70, 26), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (16, 22, 46, 90), s.get_rect())
        surf.blit(s, (cx - 35 + int(up * 22), cy + 30 + int(up * 70)))
        g = icons.get("Glider", 96)
        g = pygame.transform.flip(g, True, False) if self.left else g
        by = int(math.sin(self.t * 5) * 5 - up * 26)
        f = mapart.face("player", 34)
        surf.blit(f, (cx - f.get_width() // 2, cy + by + 14))
        surf.blit(g, (cx - 48, cy - 62 + by))
        # clouds pass by above
        for i, p in enumerate(mapart.puffs()[:4]):
            v = 1.5 + i * 0.4
            dx, dy = (self.b[0] - self.a[0]) * e * v, (self.b[1] - self.a[1]) * e * v
            px, py = (i * 353 - dx) % (SCREEN_W + 240) - 120, (i * 211 + 90 - dy) % (SCREEN_H + 200) - 100
            c = pygame.transform.scale(p, (184, 168))
            c.set_alpha(150)
            surf.blit(c, (px, py))


class Voyage(Scene):
    """By ferry along the dashed line."""

    def __init__(self, game, a, b):
        super().__init__(game)
        line = next(l for l in mapart.SEA if {l[0], l[1]} == {a, b}) if any({l[0], l[1]} == {a, b} for l in mapart.SEA) else None
        if line:
            pts = line[2] if line[0] == a else line[2][::-1]
        else:                                  # change boats in Port Chorus
            pts = mapart.SEA[0][2] + mapart.SEA[1][2][1:]
            pts = pts if a == "strand" else pts[::-1]
        self.pts = [(x * mapart.PX, y * mapart.PX) for x, y in pts]
        self.len = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(self.pts, self.pts[1:])]
        self.time = 2.4 + sum(self.len) / 900
        self.pic = mapart.view(tuple(places.seasons(game.state)), list(game.state.fog_bits()))
        self.buf = pygame.Surface((SCREEN_W // 2, SCREEN_H // 2)).convert()
        self.trail = []

    def act(self, a):
        if a in ("a", "b"):
            self.t = max(self.t, self.time - 0.2)

    def tap(self, pos):
        self.act("a")
        return True

    def update(self, dt):
        super().update(dt)
        if self.t >= self.time:
            self.close(True)

    def draw(self, surf):
        k = min(1.0, self.t / self.time)
        d = k * k * (3 - 2 * k) * sum(self.len)
        x, y, left = self.pts[-1][0], self.pts[-1][1], False
        for (p, q, n) in zip(self.pts, self.pts[1:], self.len):
            if d <= n:
                x, y = p[0] + (q[0] - p[0]) * d / n, p[1] + (q[1] - p[1]) * d / n
                left = q[0] < p[0]
                break
            d -= n
        w, h = self.buf.get_size()
        ox, oy = int(x - w / 2), int(y - h / 2)
        b = self.buf
        b.fill((36, 98, 204))
        b.blit(self.pic, (-ox, -oy))
        self.trail = (self.trail + [(x, y + 4, self.t)])[-60:]
        for tx, ty, t0 in self.trail[::3]:
            r = 2 + int((self.t - t0) * 5)
            if r < 9:
                pygame.draw.circle(b, (190, 220, 250), (int(tx - ox), int(ty - oy)), r, 1)
        g = mapart.small("ship:0", 0.13) or mapart.small("boat:0", 0.8)
        s = pygame.transform.flip(g[0], True, False) if left else g[0]
        b.blit(s, (int(x - ox - s.get_width() / 2), int(y - oy - s.get_height() + 6 + math.sin(self.t * 4) * 1.5)))
        surf.blit(pygame.transform.scale(b, (SCREEN_W, SCREEN_H)), (0, 0))


__all__ = ["WorldMap", "Flight", "Voyage", "LONE"]
