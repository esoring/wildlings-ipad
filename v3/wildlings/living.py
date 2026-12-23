"""The life of the land: who is where at what time, what is different today, what people say and what the road brings."""
import math
import random

import pygame

from . import clock, encounters, finds, fx, icons, land, places, settings, ui
from .actors import Drop, Person, Prop
from .data import folk
from .data.helpers import FOLK, FRIEND_LINES, WARDEN_LINES
from .data.region import PLACES, ZONES
from .data.items import ITEMS
from .scenes import home, sanctuary
from .settings import DIRS, TILE

STOPS = {"South shaft": (15, 41), "East shaft": (52, 28), "Upper gallery": (29, 13)}        # where the carts of the mine stop
RANKS = (0, 20, 60, 120, 200, 320)
RANK_NAMES = {
    "rangers": ("Passer-by", "Trail Friend", "Junior Ranger", "Ranger", "Pathfinder", "Voice of the Woods"),
    "wardens": ("Beginner", "Challenger", "Duellist", "Veteran", "Champion's Peer", "Legend of the Halls"),
    "scholars": ("Curious Guest", "Student", "Assistant", "Scholar", "Doctor of Songs", "Professor Extraordinary"),
}
FACTIONS = {"rangers": "Rangers of Murmurwood", "wardens": "Guild of Wardens", "scholars": "Scholars of Canticle"}
RANK_GIFTS = {
    "rangers": [None, ("Calm Spray", 3), ("Bond Treat", 3), ("Star Orb", 5), ("Leaf Brooch", 1), ("Shining Star", 2)],
    "wardens": [None, ("Honeycomb", 3), ("Tuning Tonic", 3), ("Grit Band", 1), ("Dawn Bell", 2), ("Shining Star", 2)],
    "scholars": [None, ("Glow Orb", 4), ("Study Beads", 1), ("Voice Drops", 1), ("Star Syrup", 3), ("Shining Star", 2)],
}
FESTIVALS = [      # season: (name, town, text)
    ("Blossom Festival", "prelude", "Today Prelude dances around the maypole. Come and sing along!"),
    ("Lantern Regatta", "chorus", "Port Chorus lets its lanterns float on the water tonight. The biggest fish of the day wins a prize!"),
    ("Harvest Fair", "rondo", "Rondo Ridge weighs pumpkins and Wildlings today. Bring the biggest that you have!"),
    ("Snow Ball", "cadenza", "At Castle Cadenza the snowmen are being judged today. Bring gloves!"),
]
MERCHANT_SPOTS = {"prelude": (23, 13), "ariamere": (24, 10), "cadenza": (28, 15), "rondo": (17, 13), "meadowsong": (26, 13), "chorus": (31, 15), "embersong": (22, 13), "canticle": (17, 13)}
SWARMS = ["Chimlet", "Trillet", "Lumimote", "Skimmerix", "Glimmlet", "Sphinkit", "Starlet", "Zephyrling", "Dunefin", "Lotlet", "Duskit", "Frostail", "Salamini", "Mantling", "Boltpup", "Runeguard"]
LOOT = {"FIRE": "Volcano Ash", "WATER": "Seashell", "GRASS": "River Herb", "VOLT": "Old Gear", "STONE": "Smooth Stone", "EARTH": "Smooth Stone", "GALE": "Bright Feather", "FROST": "Crystal Splinter", "BUG": "Silk Thread",
        "TOXIC": "Mushroom", "BRAWL": "Iron Scrap", "METAL": "Iron Scrap", "SHADE": "Glow Moss", "MYSTIC": "Star Sand", "SPIRIT": "Glow Moss", "DRAKE": "Amber", "NORMAL": "Soft Fluff"}
BERRIES = ["Blushberry", "Moonplum", "Bitter Nut", "Pepperroot", "Wild Honey"]
WET = ("rain", "storm", "sand", "ash")
DECO = {0: ["flowerbed:0", "flowerbed:0", "banner:0"], 1: ["lantern:0", "banner:1", "planter:0"], 2: ["pumpkin:0", "pumpkin:1", "haystack:0"], 3: ["snowman:0", "snowman:1", "lantern:0"]}


def rank(n):
    return sum(n >= r for r in RANKS) - 1


_umbrellas = {}


def umbrella(n):
    s = _umbrellas.get(n)
    if s is None:
        a, b = [((226, 78, 84), (250, 214, 196)), ((70, 120, 216), (206, 224, 250)), ((250, 190, 70), (255, 240, 206)), ((96, 176, 104), (222, 244, 210)), ((150, 96, 200), (232, 214, 250))][n % 5]
        s = pygame.Surface((56, 52), pygame.SRCALPHA)
        pygame.draw.line(s, (70, 50, 50), (28, 4), (28, 50), 3)
        box = pygame.Rect(2, 4, 52, 40)
        pygame.draw.ellipse(s, (40, 30, 50), box.inflate(4, 4))
        pygame.draw.ellipse(s, a, box)
        for k in (0.62, 0.24):
            q = pygame.Rect(0, 0, int(52 * k), 40)
            q.center = box.center
            pygame.draw.ellipse(s, b if k == 0.62 else a, q)
        s.fill((0, 0, 0, 0), (0, 24, 56, 30))
        pygame.draw.line(s, (70, 50, 50), (28, 23), (28, 50), 3)
        pygame.draw.line(s, (40, 30, 50), (3, 23), (52, 23), 2)
        pygame.draw.line(s, (255, 255, 255), (12, 14), (18, 9), 2)
        _umbrellas[n] = icons.quick(s)
    return s


class Living:
    def __init__(self, ow):
        self.ow = ow
        self.st = ow.state
        self.game = ow.game
        self.flock = None                    # birds that pass by
        self.flock_t = random.uniform(15, 40)
        self.flies = []                      # fireflies and butterflies: x, y, vx, vy, t, colour
        self.star = None                     # a shooting star: x, y, t
        self.star_t = random.uniform(30, 80)
        self.walk_t = 6.0
        self.sniffed = set()
        self.check_t = 1.0

    # ------------------------------------------------------------------ people
    def here(self, f):
        """Is this person part of the world now?"""
        from .story import holds
        return holds(self.st, f.get("if"))

    def rough_at(self, spot):
        """Bad weather there? The answer is the same wherever the player is, also indoors."""
        a, st, xy = places.area("world"), self.st, places.outside(*spot)
        return clock.weather(a.climate(*xy), st.clock, st.forced_weather or st.events.get("weather"), self.ow.seasons[a.quarter(*xy)]) in WET

    def spot_of(self, f):
        """(map, x, y, facing, wander) for the hour and the weather."""
        sp = f["spots"]
        ph = self.st.phase
        order = {"dawn": ("dawn", "day"), "day": ("day",), "dusk": ("dusk", "day"), "night": ("night", "dusk", "day")}[ph]
        if "wet" in sp and self.rough_at(places.spot(next(iter(sp.values()))[0])):
            order = ("wet",) + order
        for k in order:
            if k in sp:
                s, d, w = sp[k]
                return places.spot(s) + (d, w)
        s, d, w = next(iter(sp.values()))
        return places.spot(s) + (d, w)

    def where(self, id_):
        for q, s in self.ow.teller.active() if hasattr(self.ow, "teller") else ():
            for who, at, d, o in s.spots(self.st):
                if who == id_:
                    return at
        f = FOLK.get(id_)
        if f and self.here(f):
            return self.spot_of(f)[:3]
        if id_ in folk.TRAINERS:
            t = trainer_spots()[id_]
            return ("world",) + t[:2]
        return None

    def folk_on(self, name):
        out = []
        for id_, f in FOLK.items():
            if not self.here(f):
                continue
            m, x, y, d, w = self.spot_of(f)
            if m == name:
                out.append(dict(id=id_, name=self.game.fmt(f["name"]), look="pip_r" if id_ == "pip" and self.st.has("A8_done") else f["look"], x=x, y=y, dir=d, wander=w, folk=f))
        if name == "world":
            ph = self.st.phase
            for id_, t in folk.TRAINERS.items():
                x, y, d, x2, y2 = trainer_spots()[id_]
                if ph == "night" and sum(id_.encode()) % 3:
                    continue
                out.append(dict(id=id_, name=t[0].split(" & ")[0], look=t[1], x=x, y=y, dir=d, wander=0, still=True, trainer=id_))
                if len(t) > 8:
                    n, look, _ = t[8]["pair"]
                    out.append(dict(id=id_ + "+", name=n, look=look, x=x2, y=y2, dir=d, wander=0, still=True, trainer=id_))
            e = self.st.events
            if e.get("kind") == "merchant":
                m, x, y = places.spot("%s:%d,%d" % ((e["town"],) + MERCHANT_SPOTS[e["town"]]))
                out.append(dict(id="wandering", name="Balthasar", look="merchant", x=x, y=y, dir="down", wander=0, still=True, folk=dict(role="wandering", lines=[], id="wandering")))
            if e.get("kind") == "festival" and ph != "night":
                t = e["town"]
                x, y = FEST_SPOT[t]
                m, x, y = places.spot("%s:%d,%d" % (t, x, y))
                out.append(dict(id="festival", name="Festival Master", look="bard", x=x, y=y, dir="down", wander=0, still=True, folk=dict(role="festival", lines=[], id="festival")))
        return out

    # ------------------------------------------------------------------ a new map, a new day, new weather
    def enter(self, old):
        self.flies, self.flock, self.star = [], None, None
        self.ow.drops = finds.near(self.ow)
        self.bushes()
        self.decorate()
        self.umbrellas()
        sanctuary.dress(self.ow)
        if self.ow.area.name == home.HOME:
            home.dress(self.ow)
        elif self.ow.area.name == "mine" and self.st.count("Rail Pass"):
            for n, (x, y) in STOPS.items():
                self.ow.props["cart:" + n] = Prop("minecart:0", x, y, True, "cart:" + n)
            self.ow.occupied()

    def bushes(self):
        if self.ow.area.kind != "world":
            return
        day = clock.day_number(self.st.clock)
        for (x, y, k) in finds.bushes():
            id_ = "bush:%d,%d" % (x, y)
            picked = self.st.garden.get(id_)
            p = Prop("berry:%d" % k, x, y, True, id_)
            p.keep = True
            p.empty = picked is not None and day < picked + 2
            self.ow.props[id_] = p

    def decorate(self):
        """Every season dresses up the towns in its own way."""
        ow = self.ow
        for k in [k for k in ow.props if k.startswith("deco")]:
            del ow.props[k]
        if ow.area.kind != "world":
            return
        for t in PLACES:
            slots = town_slots(t)
            if not slots:
                continue
            x, y = slots[0]
            s = ow.seasons[ow.area.quarter(x, y)]
            for i, (x, y) in enumerate(slots):
                ow.props["deco:%s:%d" % (t, i)] = Prop(DECO[s][i % 3], x, y, True, "deco:%s:%d" % (t, i))
        e = self.st.events
        if e.get("kind") == "festival":
            t = e["town"]
            m, x, y = places.spot("%s:%d,%d" % ((t,) + FEST_SPOT[t]))
            ow.props["deco:fest"] = Prop("maypole:0", x + 2, y, True, "deco:fest")
            for i, (dx, dy) in enumerate(((-2, 0), (4, 0))):
                ow.props["deco:fest%d" % i] = Prop("banner:%d" % i, x + dx, y + dy, True, "deco:fest%d" % i)
        ow.occupied()

    def new_day(self, first=False):
        """What is special about today?"""
        st = self.st
        day = clock.day_number(st.clock)
        if st.events.get("day") == day:
            return
        rng = random.Random("%d:day%d" % (st.seed, day))
        e = {"day": day, "kind": "", "text": ""}
        s = clock.season(st.clock)
        known = [z for z in st.caves if z in ZONES and z not in ("sea", "refrain")]
        towns = [t for t in st.towns if t in PLACES]
        if clock.season_day(st.clock) == 3 and FESTIVALS[s][1] in towns:
            n, t, text = FESTIVALS[s]
            e.update(kind="festival", town=t, name=n, text=text)
        elif day > 1 and known and st.has("prologue_done"):
            k = rng.choice(("shimmer", "swarm", "swarm", "merchant", "merchant", "storm", "bounty", ""))
            z = rng.choice(sorted(known))
            if k == "shimmer":
                e.update(kind=k, zone=z, text="Travellers report Wildlings in *strange colours* in %s. Look closely today!" % ZONES[z][0])
            elif k == "swarm":
                sp = rng.choice(SWARMS)
                e.update(kind=k, zone=z, species=sp, text="A whole crowd of *%s* has turned up in %s. Nobody knows why, not even they themselves." % (sp, ZONES[z][0]))
            elif k == "merchant" and towns:
                t = rng.choice(sorted(towns))
                e.update(kind=k, town=t, text="The travelling merchant *Balthasar* has set up his carpet in %s. Only today!" % PLACES[t]["name"])
            elif k == "storm":
                e.update(kind=k, weather="storm" if clock.season(st.clock) != 3 else "snow", text="The Harpers warn: today a big storm crosses the whole land. *Storm Wildlings* love it, and at the coast one sees *a grey ship*.")
            elif k == "bounty":
                e.update(kind="bounty", zone=z, text="Coins lie on the roads today, says Anselm. A purse must have had a hole: *half again as many coins* from every battle.")
        st.events = e
        if e["text"]:
            st.news = (st.news + [[day, e["text"]]])[-12:]
            self.game.toast(e.get("name") or "News of the day", e["text"].replace("*", ""), "journal" if e["kind"] != "festival" else "music", "window", "page")
        if st.nest and day > st.nest[2]:
            self.game.toast("News from the Sanctuary", "Something new lies in the nest!", "egg", "teal", "page")
        self.ow.drops = finds.near(self.ow)
        self.bushes()
        self.decorate()
        self.ow.look_at_sky(True)

    def weather_news(self, w):
        """People and Wildlings notice that the weather turns."""
        ow = self.ow
        ow.refresh_people()
        self.umbrellas()
        if ow.partner and not ow.partner.hidden:
            ow.partner.show({"rain": "rain", "storm": "storm", "snow": "snow", "sunny": "sunny"}.get(w, "?"), 1.6)

    def umbrellas(self):
        wet = self.ow.weather in ("rain", "storm") and self.ow.area.outdoor
        for i, a in enumerate(self.ow.people.values()):
            a.umbrella = (i % 5) if wet and isinstance(a, Person) and i % 4 else None

    def music(self):
        e = self.st.events
        if self.ow.area.kind == "world" and e.get("kind") == "festival" and e.get("town") == self.ow.zone and self.st.phase != "night":
            return "festival"
        return None

    # ------------------------------------------------------------------ doors
    def locked(self, n, door):
        """Why a door will not open, or None."""
        st = self.st
        if n == "spire_a" and not st.has("spire_open"):
            return "The gate of the spire has no handle. It hums, very softly, and you forget what you wanted here."
        if n == "vault" and not st.has("vault_open"):
            return "A round stone door with eight hollows, arranged like bells on a string. It does not move."
        if n == "refrain" and not st.has("refrain_open"):
            return "The door of the shrine is closed. Behind it somebody seems to hold their breath."
        if n == "cadenza/champion_house" and not st.has("finale"):
            return "\"Reverie. Please do not ring. I can hear you coming.\""
        if n == "meadowsong/homestead" and not st.has("homestead"):
            return "An empty house with a green roof. There is a sign on the door: \"To let. Ask the Wardens of Meadowsong.\""
        if n == "wild/shipwreck" and self.st.phase not in ("night", "dusk") and not st.has("S_ship_done"):
            return "The wreck creaks. The door is stuck fast. Perhaps at night, when the tide is different..."
        return None

    def locked_exit(self, here, n):
        st = self.st
        if n == "quiet_house" and not (st.count("Quiet House Key") or st.has("quiet_open")):
            return "At the bottom of the stairs there is a violet door. It is locked."
        if n == "underhall" and not st.has("underhall_open"):
            return "The stairs are blocked by a stone slab. Two lyres are carved into it, one the wrong way round."
        if n == "roof" and not st.has("roof_open"):
            return "The stairs to the roof are closed off with a velvet rope. \"Slippery! - Isolde\""
        if n == "undersong" and not st.has("A8_done"):
            return "The great vault door is shut."
        return None

    # ------------------------------------------------------------------ every step
    def stepped(self, x, y):
        """Something may happen on this tile. True if it does."""
        ow = self.ow
        if ow.area.kind == "world":
            for a in ow.people.values():
                t = getattr(a, "data", {}).get("trainer")
                if t and not a.hidden and t not in self.st.wins and self.sees(a, x, y, 4):
                    ow.run_script(self.challenge(a, t))
                    return True
        self.sniff(x, y)
        return False

    def sees(self, a, x, y, n):
        dx, dy = DIRS[a.dir]
        m = self.ow.area.map
        for i in range(1, n + 1):
            u, v = a.x + dx * i, a.y + dy * i
            if (u, v) == (x, y):
                return True
            if m.is_solid(u, v):
                return False
        return False

    def sniff(self, x, y):
        """The Wildling at your heels notices hidden things."""
        ow, p = self.ow, self.ow.partner
        if not p or p.hidden:
            return
        r = 5 if p.c.ability == "Treasure Nose" or self.st.companion == "pip" else 3
        for d in ow.drops:
            if d.hidden and d.id not in self.sniffed and abs(d.x - x) + abs(d.y - y) <= r:
                self.sniffed.add(d.id)
                d.near = True
                p.show("!", 1.4)
                p.happy = 1.4
                ow.sfx("sniff")
                if not self.st.has("tip_sniff"):
                    self.st.set("tip_sniff")
                    ow.say_quick("*%s* has smelled something! Look for a tiny sparkle on the ground and press %s there." % (p.c.name, "A" if settings.touch_mode else settings.key_name("a")))
                return

    # ------------------------------------------------------------------ trainers by the road
    def trainer_team(self, id_, again=False):
        t = folk.TRAINERS[id_]
        st = self.st
        a = trainer_spots()[id_]
        base = self.ow.area.level(a[0], a[1]) if self.ow.area.kind == "world" else 8
        goal = encounters.target_level(st)
        base = min(base, goal)
        lv = base + 0.65 * (goal - base) + (1 if again else 0) + t[4] * 0.5 * min(1.0, goal / 16)
        teams = [encounters.team(t[0].split(" & ")[0], t[1], t[3], lv, ai=1 + again)]
        if len(t) > 8:
            n, look, specs = t[8]["pair"]
            teams.append(encounters.team(n, look, specs, lv, ai=1 + again))
        return teams

    def challenge(self, a, id_):
        from .script import Stage
        ow, st = self.ow, self.st
        s = Stage(ow)
        t = folk.TRAINERS[id_]
        a.show("!", 1.0)
        ow.sfx("alert")
        yield from s.wait(0.55)
        ow.game.music("duel")
        yield from s.approach(a.id)
        yield from s.say(a.id, t[5])
        yield from self.trainer_fight(s, a, id_)

    def trainer_fight(self, s, a, id_, again=False):
        ow, st = self.ow, self.st
        t = folk.TRAINERS[id_]
        r = yield from s.battle(self.trainer_team(id_, again), [st.companion] if st.companion else (), must=False)
        if r == "lose":
            yield from ow.faint()
            return
        st.wins[id_] = clock.day_number(st.clock)
        st.bump("trainers")
        ow.add_rep("wardens", 3)
        yield from s.say(a.id, t[6])
        a.go(ow.find_path(a, a.home) or [])

    # ------------------------------------------------------------------ talking
    def talk(self, a):
        f = getattr(a, "data", None) or {}
        st = self.st
        self.st.bump("talks")
        if f.get("trainer"):
            self.talk_trainer(a, f["trainer"])
            return
        k = f.get("folk") or FOLK.get(a.id)
        if not k or not (f.get("folk") or k["lines"]):
            self.talk_traveller(a)
            return
        from . import roles
        role = getattr(roles, "role_" + str(k.get("role")), None) if k.get("role") and f.get("folk") else None      # not while they play a part in a scene
        if role:
            from .script import Stage
            s = Stage(self.ow, self.ow.area.name)
            self.ow.run_script(role(self, s, a, k))
            return
        self.ow.run_script(self.small_talk(a, k))

    def holds(self, cond, a=None, k=None):
        """Conditions of a line."""
        from .story import holds
        st, ow = self.st, self.ow
        sea = clock.SEASONS[ow.season_here() if ow.area.outdoor else clock.season(st.clock)].lower()
        for w in cond.split():
            neg = w[0] == "!"
            q = w.lstrip("!")
            if q in ("first", "again", "gift"):
                continue
            if q in ("rain", "storm", "snow", "fog", "sand", "ash", "sunny"):
                ok = ow.weather == q or q == "rain" and ow.weather == "storm"
            elif q in ("spring", "summer", "autumn", "winter"):
                ok = sea == q
            elif q.startswith("has:"):
                ok = st.count(q[4:].replace("_", " ")) > 0
            elif q in ("dawn", "day", "dusk", "night"):
                ok = st.phase == q
            elif q in ZONES or q in PLACES:
                ok = ow.zone == q
            else:
                ok = holds(st, q)
            if ok == neg:
                return False
        return True

    def pick_line(self, id_, lines, first=False, again=False):
        """The line that fits best and has not been said lately."""
        st = self.st
        if first:
            for c, l in lines:
                if "first" in c.split():
                    return l
        mem = st.memory.setdefault("said:" + id_, [])
        opts = []
        for i, (c, l) in enumerate(lines):
            w = c.split()
            if "gift" in w or "first" in w and len(lines) > 1 or not self.holds(c):
                continue
            score = (4 if i not in mem else 0) + min(3, len(w)) * 1.5 + random.random() + (2 if "again" in w and again else -6 if "again" in w else 0)
            opts.append((score, i, l))
        if not opts:
            return lines[0][1] if lines else "Good day!"
        _, i, l = max(opts)
        st.memory["said:" + id_] = (mem + [i])[-3:]
        return l

    def small_talk(self, a, k):
        """A few words, and people remember who talks to them."""
        from .script import Stage
        s = Stage(self.ow)
        st = self.st
        id_ = k["id"]
        day = clock.day_number(st.clock)
        m = st.memory.setdefault("met:" + id_, [0, 0])        # number of different days, last day
        first = m[0] == 0
        same = m[1] == day
        if not same:
            m[0], m[1] = m[0] + 1, day
        if m[0] >= 3 and k.get("gift") and not st.has("gift_" + id_):
            l = next((l for c, l in k["lines"] if "gift" in c.split()), "This is for you.")
            yield from s.say(a.id, l, mood="happy")
            st.set("gift_" + id_)
            yield from s.give(k["gift"])
            return
        l = self.pick_line(id_, k["lines"], first, same)
        if m[0] == 2 and not same and random.random() < 0.5:
            l = random.choice(("{player}! Back again! ", "There you are again, {player}! ", "Ah, {player}! ")) + l
        yield from s.say(a.id, l, mood="happy" if first else "neutral")

    def talk_trainer(self, a, id_):
        from .script import Stage
        st = self.st
        s = Stage(self.ow)
        t = folk.TRAINERS[id_]

        def run():
            if id_ not in st.wins:
                yield from s.say(a.id, t[5])
                yield from self.trainer_fight(s, a, id_)
                return
            if clock.day_number(st.clock) - st.wins[id_] >= 2:
                i = yield from s.say(a.id, t[7], "We have been practising. How about a rematch?", choices=["Let's go!", "Another time"], cancel=1)
                if i == 0:
                    st.bump("rematches")
                    yield from self.trainer_fight(s, a, id_, True)
                return
            yield from s.say(a.id, t[7])
        self.ow.run_script(run())

    def talk_traveller(self, a):
        lines = [l for c, l in folk.TRAVEL_LINES if self.holds(c)]
        special = [l for c, l in folk.TRAVEL_LINES if c and self.holds(c)]
        self.ow.say_quick(random.choice(special if special and random.random() < 0.6 else lines), a.name or "Traveller", a.look)

    def talk_friend(self, a):
        """The friend who travels with you."""
        from . import roles
        from .script import Stage
        k = FOLK[a.id]
        self.ow.run_script(roles.role_friend(self, Stage(self.ow), a, k))

    def petted(self, a):
        self.st.bump("pets")
        sanctuary.petted(self.st, a.id)

    # ------------------------------------------------------------------ wild ones
    def saw(self, w):
        if w.rare:
            self.ow.sfx("rare")
            if self.ow.partner:
                self.ow.partner.show("star", 1.8)
            self.game.toast("Something glitters!", "A %s in a rare colour is somewhere near you." % w.species, "star", "gold", None)

    def found_in_grass(self):
        z = self.ow.zone
        item = random.choice(finds.COMMON.get(finds.KIND.get(z, "meadow"), finds.COMMON["meadow"]))
        self.st.add_item(item)
        from .scenes.ow_act import Got
        self.ow.sfx("item")
        self.game.push(Got(self.game, item, 1))

    def loot(self, b):
        """Wild ones leave something behind now and then."""
        if not b.fell or random.random() > 0.34:
            return
        c = b.fell[0]
        item = LOOT[random.choice(c.types)]
        self.st.add_item(item)
        self.game.toast(item, "Found after the battle. You have %d." % self.st.count(item), item, "window", "item")

    def caught(self, got):
        for c in got:
            self.st.bump("caught_" + self.ow.zone)

    def after_battle(self, b, r):
        c = self.st.companion
        if c and r != "run":
            self.st.friends[c] = self.st.friends.get(c, 0) + 1
            if c == "orrin":
                for m in self.st.party:
                    m.add_bond(1)

    def promoted(self, who, n):
        st = self.st
        name = RANK_NAMES[who][n]
        self.game.toast("New rank: %s" % name, FACTIONS[who], "shield", "gold", "achieve")
        g = RANK_GIFTS[who][n]
        if g:
            st.letters.append([clock.day_number(st.clock), FACTIONS[who], "You are now *%s*. With our thanks and a small present!" % name, g[0], g[1]])

    # ------------------------------------------------------------------ time passes
    def update(self, dt):
        ow = self.ow
        self.check_t -= dt
        if self.check_t <= 0:
            self.check_t = 1.7
            if ow.script is None:
                from . import achievements
                achievements.check(self.game)
        if not ow.area.outdoor or ow.area.kind == "cave":
            return
        self._flock(dt)
        self._flies(dt)
        self._stars(dt)
        self._walkers(dt)
        e = self.st.events
        if (e.get("kind") == "festival" and self.st.phase in ("night", "dusk") and ow.zone == e.get("town") or self.st.has("party")) and ow.area.outdoor and random.random() < dt * 0.8:
            self.firework()

    def firework(self):
        ow = self.ow
        cx, cy = ow.view_at
        x, y = cx + random.randint(120, 840), cy + random.randint(50, 220)
        col = random.choice(("p_FIRE", "p_VOLT", "p_MYSTIC", "p_star", "p_WATER", "p_heart"))
        for i in range(26):
            a = i / 26 * math.tau
            v = random.uniform(70, 130)
            ow.parts.add(col, x, y, math.cos(a) * v, math.sin(a) * v, 1.3, 16, grav=50, drag=1.3, light=(50, 40, 30) if i % 4 == 0 else None)
        ow.sfx("firework")

    def _flock(self, dt):
        ow = self.ow
        if self.flock is None:
            self.flock_t -= dt
            if self.flock_t <= 0 and ow.weather not in ("storm", "snow", "sand", "ash"):
                night = self.st.phase == "night"
                sp = random.choice(("Echowing", "Hootle") if night else ("Peeplet", "Gullip", "Gustwing", "Zephyrling"))
                way = random.choice((-1, 1))
                cx, cy = ow.view_at
                self.flock = [sp, cx - 260 if way > 0 else cx + 1220, cy + random.randint(80, 420), way * random.uniform(90, 130), random.randint(3, 6), 0.0]
            return
        f = self.flock
        f[1] += f[3] * dt
        f[5] += dt
        if f[5] > 15:
            self.flock, self.flock_t = None, random.uniform(35, 90)

    def _flies(self, dt):
        """Fireflies on warm nights, butterflies by day."""
        ow = self.ow
        s = ow.season_here()
        ph = self.st.phase
        kind = None
        if ow.weather in ("clear", "sunny", "fog"):
            if ph == "night" and s in (0, 1):
                kind = "fire"
            elif ph in ("day", "dawn") and s in (0, 1):
                kind = "butter"
        if ow.area.climate(ow.player.x, ow.player.y) in ("snow", "desert", "volcano"):
            kind = None
        top = 0 if kind is None else 12 if kind == "fire" else 4
        if settings.opt["particles"] != "full":
            top //= 2
        cx, cy = ow.view_at
        if len(self.flies) < top and random.random() < dt * 3:
            self.flies.append([kind, cx + random.randint(0, 960), cy + random.randint(60, 600), random.uniform(-20, 20), random.uniform(-12, 12), 0.0, random.randrange(4), random.uniform(6, 14)])
        for q in self.flies:
            q[5] += dt
            q[3] += random.uniform(-60, 60) * dt
            q[4] += random.uniform(-50, 50) * dt
            q[1] += q[3] * dt
            q[2] += q[4] * dt
        self.flies = [q for q in self.flies if q[5] < q[7] and -60 < q[1] - cx < 1020 and -60 < q[2] - cy < 700]

    def _stars(self, dt):
        ow = self.ow
        if self.star:
            self.star[2] += dt
            if self.star[2] > 0.9:
                self.star, self.star_t = None, random.uniform(50, 140)
            return
        if self.st.phase == "night" and ow.weather == "clear":
            self.star_t -= dt
            if self.star_t <= 0:
                self.star = [random.randint(100, 700), random.randint(20, 120), 0.0]
                ow.sfx("star")
                self.st.bump("shooting_stars")
                if ow.partner:
                    ow.partner.show("star", 1.4)

    def _walkers(self, dt):
        """Travellers on the roads by day."""
        ow = self.ow
        self.walk_t -= dt
        p = ow.player
        for k in [k for k in ow.extras if k.startswith("walker")]:
            a = ow.extras[k]
            if not a.path and not a.moving or max(abs(a.x - p.x), abs(a.y - p.y)) > 30:
                if max(abs(a.x - p.x), abs(a.y - p.y)) > 13:
                    del ow.extras[k]
                elif not a.path and not a.moving and a.wait <= 0:
                    self.send_on(a)
        if self.walk_t > 0 or ow.script or self.st.phase == "night" or ow.area.kind != "world" or p.boat:
            return
        self.walk_t = random.uniform(9, 22)
        if sum(k.startswith("walker") for k in ow.extras) >= 2 or ow.zone in PLACES:
            return
        m = ow.area.map
        for _ in range(30):
            x, y = p.x + random.choice((-1, 1)) * random.randint(16, 22), p.y + random.randint(-13, 13)
            if m.inside(x, y) and m.mat_at(x, y) == land.ROAD and not m.is_solid(x, y) and not ow.blocked_by(x, y, None):
                look, name = random.choice(folk.TRAVELLERS)
                a = Person(x, y, "down", look, name, "walker%d" % random.randrange(999), 0, True)
                a.wait = 0
                a.data = {}
                ow.extras[a.id] = a
                self.send_on(a)
                return

    def send_on(self, a):
        ow, p = self.ow, self.ow.player
        m = ow.area.map
        a.wait = 3.0
        side = 1 if p.x >= a.x else -1
        for _ in range(24):
            x, y = p.x + side * random.randint(12, 20), p.y + random.randint(-12, 12)
            if m.inside(x, y) and m.mat_at(x, y) == land.ROAD and not m.is_solid(x, y):
                path = m.path((a.x, a.y), (x, y), 2600)
                if path:
                    a.go(path)
                    return

    # ------------------------------------------------------------------ drawing
    def draw_ground(self, surf, cx, cy):
        if self.ow.area.name == home.HOME:
            home.draw_rugs(self.ow, surf, cx, cy)
        lantern = self.st.count("Lantern")
        for d in self.ow.drops:
            if d.hidden and (lantern or getattr(d, "near", False)):
                k = (self.ow.t * 1.3 + d.x * 0.37) % 1.6
                if k < 0.5:
                    s = fx.sprite("p_star", 8 + 12 * math.sin(k / 0.5 * math.pi))
                    surf.blit(s, (d.x * TILE + 16 - cx - s.get_width() // 2, d.y * TILE + 18 - cy - s.get_height() // 2))
        if self.flock:
            sp, x, y, v, n, t = self.flock
            for i in range(n):
                fx.shadow(surf, int(x - cx - abs(i - n // 2) * 40 * (1 if v > 0 else -1)), int(y - cy + (i - n // 2) * 34 + 150), 15, 5, 40)

    def draw_over(self, surf, cx, cy):
        if self.flock:
            from .creature_gfx import mini
            sp, x, y, v, n, t = self.flock
            for i in range(n):
                s, dx, dy = mini(sp, "walk", t + i * 0.13, False, v > 0)
                surf.blit(s, (int(x - cx - abs(i - n // 2) * 40 * (1 if v > 0 else -1)) + dx, int(y - cy + (i - n // 2) * 34 + math.sin(t * 2 + i) * 5) + dy))
        for q in self.flies:
            x, y = int(q[1] - cx), int(q[2] - cy)
            if q[0] == "butter":
                w = abs(math.sin(q[5] * 11)) * 5 + 1
                c = ((250, 210, 90), (240, 240, 255), (240, 140, 120), (150, 170, 250))[q[6]]
                surf.fill((60, 50, 60), (x, y - 1, 2, 6))
                surf.fill(c, (x - int(w), y - 2, int(w), 5))
                surf.fill(c, (x + 2, y - 2, int(w), 5))

    def draw_glow(self, surf, cx, cy):
        """After the night has been painted over the land."""
        for q in self.flies:
            if q[0] == "fire":
                k = max(0.0, math.sin(q[5] * 2.1 + q[6]))
                fx.add_glow(surf, q[1] - cx, q[2] - cy, 15, (int(90 * k) // 10 * 10, int(110 * k) // 10 * 10, int(30 * k) // 10 * 10))
                if k > 0.4:
                    surf.fill((240, 255, 170), (int(q[1] - cx) - 1, int(q[2] - cy) - 1, 3, 3))
        if self.star:
            x, y, t = self.star
            for i in range(9):
                u = max(0.0, t - i * 0.022)
                fx.add_glow(surf, x + u * 420, y + u * 150, max(3, 9 - i), (170 - i * 17, 170 - i * 17, 150 - i * 14))

    def frame_of(self, key, tile):
        """Picture number of things that show a state."""
        k = key.split(":")[0]
        if k == "chest":
            return 1 if self.ow.chest_open(tile) else 0
        if k in ("mute", "machine", "metronome"):
            n = self.ow.area.name
            off = self.st.has("mute:%s:%d,%d" % (n, tile[0], tile[1])) or self.st.has("quiet:" + n) or self.st.has("B8_done") and n != "ferry"
            if k == "metronome":
                return 0 if off else None
            return 0 if off else 1
        if k == "gate":
            return 1 if tile in self.ow.area.map.open else 0
        if k == "lyrestone":
            return 1 if self.st.has("lyrestone") else 0
        if k == "incubator":
            return int(self.ow.t * 1.5) % 2
        if k == "berry":                      # leaves, then blossoms, then fruit
            p = self.ow.prop_tiles.get(tile)
            return 3 if not getattr(p, "empty", False) else 2 if clock.day_number(self.st.clock) > self.st.garden.get(p.id, 0) else 1
        return None

    def lamp_out(self):
        return not self.st.has("S_lighthouse_done")

    def hud(self, surf):
        """Little pictures of the dishes that are still working."""
        st = self.st
        names = {"power": "Pepper Stew", "guard": "Bitter Nut Bread", "speed": "Sourleaf Salad", "rare": "Moonplum Pudding", "xp": "Mushroom Skewers", "catch": "Honey Cake", "fish": "Kelp Rolls", "health": "Radish Broth",
                 "coins": "Date Balls", "egg": "Harvest Pie", "harmony": "Festival Dumplings", "quiet": "Calm Spray", "incense": "Sweet Incense"}
        x = 14
        for b, t in st.buffs.items():
            left = t - st.time
            if left > 0 and b in names:
                r = pygame.Rect(x, settings.SCREEN_H - 46, 74, 34)
                ui.panel(surf, r, "tag", False)
                icons.draw(surf, names[b], (r.x + 5, r.y + 4), 26)
                ui.text(surf, "%d:%02d" % (left // 60, left % 60), (r.x + 34, r.y + 8), "s")
                x += 80

    # ------------------------------------------------------------------ things
    def use(self, k, key, at):
        """Objects with a special use here. True if handled."""
        ow = self.ow
        if ow.area.kind == "deep" and k in ("lyrestone", "campfire"):
            from . import deep
            ow.run_script(deep.harp(ow) if k == "lyrestone" else deep.fire(ow))
            return True
        if ow.area.name == home.HOME and k in ("easel", "planter", "berry", "fern") and home.use(ow, k, key, at):
            return True
        if k == "minecart" and ow.area.name == "mine" and self.st.count("Rail Pass"):
            ow.run_script(self.ride(tuple(at)))
            return True
        if k == "berry" and getattr(ow.prop_tiles.get(tuple(at)), "empty", False):
            ow.say_quick("Only leaves. In a day or two there will be fruit again.")
            return True
        if k == "arcade" or k == "organ" and ow.area.name == "ariamere/conservatory":
            return False
        if k in ("lantern", "banner", "snowman", "pumpkin", "maypole", "flowerbed", "haystack") and ow.area.kind == "world":
            ow.say_quick({"lantern": "A paper lantern. Somebody has painted a tiny Lumimote on it.", "banner": "The banner flaps in the wind. It says: \"Louder!\"", "snowman": "The snowman wears a scarf from Oda's workshop. It suits it.",
                          "pumpkin": "Knock knock. It sounds hollow. It sounds like soup.", "maypole": "The ribbons turn in the wind, first to the left, then to the right.", "flowerbed": "Freshly planted. A little sign says: \"Please only smell\".",
                          "haystack": "It smells of summer."}[k])
            return True
        return False

    def ride(self, at):
        """With the Rail Pass the carts of Rondo Mine take you from stop to stop."""
        from .script import Stage
        s = Stage(self.ow)
        to = [n for n, p in STOPS.items() if p != at]
        i = yield from s.tell("The cart rolls up and rattles invitingly. Where to?", choices=to + ["Stay here"], cancel=len(to))
        if i is None or i >= len(to):
            return
        x, y = STOPS[to[i]]
        s.sfx("roar")
        s.shake(0.6)
        yield from s.wait(0.5)
        yield from s.warp("mine:%d,%d" % (x, y + 1), "down", "white")
        s.shake(0.4)

    def chest(self, at):
        rng = random.Random("%s%s" % (self.ow.area.name, at))
        if self.ow.area.kind == "deep":
            d = self.ow.area.depth
            pool = ["Star Orb", "Royal Honey", "Star Syrup", "Dawn Bell", "Tuning Tonic", "Gold Lump", "Star Sand", "Gold Thread", "Shining Star" if d > 8 else "Crystal Splinter", "Voice Drops", "Prism Orb", "Moonlit Orb"]
            return rng.choice(pool), 1 + (rng.random() < 0.3)
        return rng.choice(["Star Orb", "Honeycomb", "Old Coin", "Glow Orb"]), 1

    def heal_here(self):
        from . import roles
        from .script import Stage
        self.ow.run_script(roles.heal(self, Stage(self.ow, self.ow.area.name)))

    def may_sleep(self):
        return self.st.has("sleep:" + self.ow.area.name)

    def pick_berry(self, at):
        ow, st = self.ow, self.st
        p = ow.prop_tiles.get(tuple(at))
        if not p or getattr(p, "empty", True):
            return
        k = int(p.key.split(":")[1])
        n = random.choice((1, 2, 2, 3))
        st.garden[p.id] = clock.day_number(st.clock)
        p.empty = True
        st.add_item(BERRIES[k], n)
        st.bump("berries", n)
        ow.sfx("item")
        ow.living_grass(at[0], at[1])
        ow.player.show(BERRIES[k], 1.2)
        self.game.toast("%s x%d" % (BERRIES[k], n), "%d in the bag" % st.count(BERRIES[k]), BERRIES[k], "window", None)

    def play_tune(self, kind):
        from .scenes.echo import Echo
        st = self.st
        day = clock.day_number(st.clock)

        def done(n):
            if n is None:
                return
            best = st.records.get("echo", 0)
            st.records["echo"] = max(best, n)
            if n >= 5 and st.memory.get("tune") != day:
                st.memory["tune"] = day
                for c in st.party:
                    c.add_bond(3)
                self.ow.say_quick("Bravo! %d notes without a mistake. People have stopped to listen, and your team is proud of you." % n)
        self.game.push(Echo(self.game, title="Play along", tone=kind), done)

    def arcade(self):
        from .scenes.echo import Echo
        st = self.st

        def done(n):
            if n is None:
                return
            best = st.records.get("echo", 0)
            st.records["echo"] = max(best, n)
            if n >= 12 and not st.has("echo_prize"):
                st.set("echo_prize")
                st.add_item("Swift Orb", 3)
                from .scenes.ow_act import Got
                self.game.push(Got(self.game, "Swift Orb", 3))
            else:
                self.ow.say_quick("%d notes. Best: %d. \"P.Q.\" holds the record of the house with 11." % (n, st.records["echo"]))
        self.game.push(Echo(self.game, title="Echo!", tone="arcade"), done)

    def gramophone(self):
        from .scenes.moments import Records
        self.game.push(Records(self.game))

    # ------------------------------------------------------------------ key items
    def friends_known(self):
        return [w for w in ("pip", "tamsin", "orrin") if self.st.has("friend_" + w)]

    def call_friend(self):
        from . import roles
        from .script import Stage
        self.ow.run_script(roles.whistle(self, Stage(self.ow)))

    def camp(self):
        """Rest and cook anywhere under the open sky."""
        from .script import Stage
        from .scenes.kitchen import Kitchen
        ow, st = self.ow, self.st
        s = Stage(ow)
        x, y = ow.front()
        if ow.area.kind == "room" or ow.area.map.is_solid(x, y) or ow.area.map.is_water(x, y) or ow.zone in PLACES:
            yield from s.tell("There is no room for a campfire here. Outside the towns, on a free spot, that is where it is cosy.")
            return
        i = yield from s.tell("A good place for a rest. Shall we make a fire?", choices=["Cook something", "Sit by the fire", "Move on"], cancel=2)
        if i == 2:
            return
        ow.props["camp"] = Prop("campfire:0", x, y, True, "camp")
        ow.occupied()
        ow.sfx("fx_fire")
        ow.player.do("sit")
        yield from s.wait(0.7)
        if i == 0:
            yield from s.scene(Kitchen(self.game))
        else:
            yield from s.wait(0.6)
            for c in st.party:
                c.hp = min(c.max_hp, c.hp + c.max_hp // 3) if not c.fainted else 0
                c.add_bond(2)
            who = st.companion
            if who:
                l = self.pick_line(who, FRIEND_LINES[who])
                yield from s.say(who, l)
            if ow.partner:
                yield from s.tell(ow.partner_line(ow.partner.c))
            st.clock += 45
            yield from s.tell("The fire crackles. Your team has rested a little and moved closer together.")
        ow.player.pose = None
        ow.puff(x * TILE + 16, y * TILE + 16, 6)
        ow.props.pop("camp", None)
        ow.occupied()

    def turn_time(self):
        from .script import Stage
        s = Stage(self.ow)
        i = yield from s.tell("The Chrono Charm ticks expectantly. What time shall it be?", choices=["Morning", "Midday", "Evening", "Night", "Leave it"], cancel=4)
        if i == 4:
            return
        self.ow.sfx("clock")
        yield from s.time_to((6.2, 12.0, 18.4, 21.0)[i])

    def turn_season(self):
        from .script import Stage
        s = Stage(self.ow)
        st = self.st
        i = yield from s.tell("Four strings, four seasons. Which one do you play? (The north keeps its winter.)", choices=["Spring", "Summer", "Autumn", "Winter", "Let the year walk on"], cancel=None)
        st.set("harp_ready")
        st.counters["harp"] = i if i < 4 else -1
        self.ow.sfx("harp")

        def go():
            self.ow.time_jump()
        yield from s.fade(go, hold=0.5)

    def music_box(self):
        from .script import Stage
        s = Stage(self.ow)
        self.ow.sfx("musicbox")
        self.ow.player.do("hold", 3.0)
        yield from s.wait(2.6)
        if self.st.has("finale"):
            yield from s.tell("Four notes. Then the fifth, very softly: a rest, exactly as long as a breath. And then the melody goes on.")
        else:
            yield from s.tell("Four notes. Then the box waits, as if somebody else were to go on.")
        if self.ow.partner:
            self.ow.partner.show("p_note", 1.5)


# ---------------------------------------------------------------- places that are looked up once
_trainers = None
_slots = {}
FEST_SPOT = {"prelude": (18, 16), "chorus": (32, 15), "rondo": (17, 14), "cadenza": (25, 15)}


def trainer_spots():
    """{id: (x, y, facing, x2, y2)}: free places next to the road with a view of it."""
    global _trainers
    if _trainers is not None:
        return _trainers
    m = places.area("world").map
    reach = m.pack.read(m.head["layers"]["reach"])
    from .data.region import P
    used = set()
    out = {}

    def good(x, y):
        return m.inside(x, y) and places.ZONE_KEYS[m.zone[y * m.w + x]] not in places.PLACES and reach[y * m.w + x] and not m.is_solid(x, y) and m.mat_at(x, y) not in (land.ROAD, land.WATER) and m.top_at(x, y) in (land.NONE, land.FLOWER, land.GRASS) and (x, y) not in used
    for id_, t in folk.TRAINERS.items():
        px, py = P(*t[2])
        px, py = int(px), int(py)
        best = None
        for r in range(0, 9):
            for y in range(py - r, py + r + 1):
                for x in range(px - r, px + r + 1):
                    if max(abs(x - px), abs(y - py)) != r or not good(x, y):
                        continue
                    if len(t) > 8 and not good(x + 1, y):
                        continue
                    for d, (dx, dy) in (("down", (0, 1)), ("left", (-1, 0)), ("right", (1, 0)), ("up", (0, -1))):
                        if len(t) > 8 and dx:
                            continue
                        road = [i for i in (1, 2, 3) if m.mat_at(x + dx * i, y + dy * i) == land.ROAD]
                        free = all(not m.is_solid(x + dx * i, y + dy * i) and m.hgt[(y + dy * i) * m.w + x + dx * i] == m.hgt[y * m.w + x] for i in (1, 2))
                        if free:
                            s = (3 - len(road)) * 3 + r + (m.top_at(x, y) == land.GRASS) * 2 + (not road) * 4
                            if best is None or s < best[0]:
                                best = (s, x, y, d)
            if best and best[0] <= r + 1:
                break
        if best is None:
            best = (0, px, py, "down")
        _, x, y, d = best
        used.update({(x, y), (x + 1, y)})
        out[id_] = (x, y, d, x + 1, y)
    _trainers = out
    return out


def town_slots(t):
    """Free places in a town where seasonal decoration stands in nobody's way."""
    if t in _slots:
        return _slots[t]
    m = places.area("world").map
    o, (w, h) = PLACES[t]["o"], PLACES[t]["size"]
    doors = places.area("world").doors
    busy = set()
    for f in FOLK.values():
        for s, d, wd in f["spots"].values():
            n, x, y = places.spot(s)
            if n == "world":
                busy.update({(x + i, y + j) for i in range(-1, 2) for j in range(-1, 2)})
    for k, (x, y) in list(MERCHANT_SPOTS.items()) + list(FEST_SPOT.items()):
        if k == t:
            busy.update({(o[0] + x + i, o[1] + y + j) for i in range(-3, 6) for j in range(-1, 3)})
    for x, y in doors:
        busy.update({(x + i, y + j) for i in range(-2, 3) for j in range(0, 4)})
    f = PLACES[t]["fly"]
    busy.update({(o[0] + f[0] + i, o[1] + f[1] + j) for i in range(-1, 2) for j in range(-1, 2)})
    rng = random.Random(t)
    opts = [(x, y) for y in range(o[1] + 2, o[1] + h - 2) for x in range(o[0] + 2, o[0] + w - 2)
            if (x, y) not in busy and m.mat_at(x, y) not in (land.WATER, land.SOIL, land.PLANK) and all(not m.is_solid(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
            and m.top_at(x, y) in (land.NONE, land.FLOWER) and len({m.hgt[(y + j) * m.w + x + i] for i in (-1, 0, 1) for j in (-1, 0, 1)}) == 1]
    rng.shuffle(opts)
    out = []
    for x, y in opts:
        if all(abs(x - a) + abs(y - b) >= 7 for a, b in out):
            out.append((x, y))
            if len(out) >= 6:
                break
    _slots[t] = out
    return out


__all__ = ["Living", "Drop", "ITEMS", "rank", "FACTIONS", "RANKS", "RANK_NAMES", "WARDEN_LINES", "FESTIVALS"]
