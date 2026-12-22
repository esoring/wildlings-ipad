"""What scenes of the story can do. Scripts are generators; everything that takes time is used with "yield from"."""
from . import audio, clock, encounters, places, ui
from .actors import RUN, Critter, Person, Prop
from .creature import Creature
from .data.cast import look_of, name_of
from .data.items import ITEMS
from .settings import DIRS, OPPOSITE


class Stage:
    """The stage of a scene: the land with its people, seen by a script."""

    def __init__(self, ow, base=""):
        self.ow, self.game, self.st = ow, ow.game, ow.state
        self.base = base                      # short spots like "9,6" belong to this place
        self.pushed = []                      # actors that only live for this scene

    # ------------------------------------------------------------ helpers
    def spot(self, s):
        if isinstance(s, str) and ":" not in s and s[0] != "@":
            s = "%s:%s" % (self.base, s)
        return places.spot(s)

    def actor(self, who):
        ow = self.ow
        if who in ("player", "kit"):
            return ow.player
        if who == "partner":
            return ow.partner
        return ow.people.get(who) or ow.extras.get(who) or (ow.friend if ow.friend and ow.friend.id == who else None)

    def has(self, *flags):
        return self.st.has(*flags)

    def flag(self, *flags):
        self.st.set(*flags)

    def wait(self, t):
        while t > 0:
            t -= self.ow.dt
            yield

    def until(self, box):
        while not box:
            yield
        return box[0]

    def scene(self, scene):
        """Open another scene and wait for what it returns."""
        box = []
        self.game.push(scene, box.append)
        r = yield from self.until(box)
        return r

    # ------------------------------------------------------------ speaking
    def say(self, who, *pages, mood="neutral", choices=None, cancel=None, look=None, name=None, style="window", auto=None):
        """Somebody says something. Returns the choice."""
        side = "right" if who and who not in ("player", "kit") else "left"
        nm = name if name is not None else (name_of(who) if who else None)
        lk = look if look is not None else look_of(who) if who else None
        a = self.actor(who) if who else None
        if a is not None and look is None and getattr(a, "look", None):
            lk = a.look
            nm = nm if name is None and who in ("player", "kit") else (name or a.name or nm)
        d = ui.Dialogue(self.game, list(pages), nm, lk, mood, choices, cancel, side, auto, style)
        r = yield from self.scene(d)
        return r

    def tell(self, *pages, choices=None, cancel=None):
        r = yield from self.say(None, *pages, choices=choices, cancel=cancel)
        return r

    def note(self, *pages):
        """Something written on paper."""
        self.game.sfx("page")
        yield from self.say(None, *pages, style="paper")

    def talk(self, txt):
        """A whole conversation: lines "who:mood| text", "| text" for the narrator, "@command ..." and "? a / b" for a choice."""
        ans = None
        lines = [l.strip() for l in txt.strip().split("\n") if l.strip()]
        i = 0
        while i < len(lines):
            l = lines[i]
            i += 1
            if l[0] == "@":
                yield from self.command(l[1:].split())
                continue
            head, _, s = l.partition("|")
            who, _, mood = head.strip().partition(":")
            pages = [s.strip()]
            while i < len(lines) and lines[i].startswith("+"):       # another page of the same speaker
                pages.append(lines[i][1:].strip())
                i += 1
            ch = None
            if i < len(lines) and lines[i][0] == "?":
                ch = [c.strip() for c in lines[i][1:].split("/")]
                i += 1
            if who == "paper":
                yield from self.note(*pages)
                continue
            r = yield from self.say(who or None, *pages, mood=mood or "neutral", choices=ch)
            if ch:
                ans = r
        return ans

    def command(self, w):
        k, a = w[0], w[1:]
        if k == "wait":
            yield from self.wait(float(a[0]))
        elif k == "sfx":
            self.game.sfx(a[0])
        elif k == "music":
            self.ow.scene_music = None if a[0] == "off" else a[0]
            self.ow.play_music()
        elif k == "emote":
            self.emote(a[0], a[1] if len(a) > 1 else "!")
            yield from self.wait(0.55)
        elif k == "face":
            self.face(a[0], a[1])
        elif k == "walk":
            yield from self.walk(a[0], a[1], run="run" in a[2:], wait="go" not in a[2:])
        elif k == "pose":
            self.pose(a[0], a[1], float(a[2]) if len(a) > 2 else 0)
        elif k == "hop":
            self.hop(a[0])
            yield from self.wait(0.36)
        elif k == "shake":
            self.ow.shake = float(a[0])
        elif k == "flash":
            self.ow.flash = 1.0
        elif k == "remove":
            self.remove(a[0])
        elif k == "vanish":
            yield from self.vanish(a[0])
        elif k == "cam":
            yield from self.cam(None if a[0] == "off" else a[0])
        elif k == "dark":
            self.ow.dark_goal = 0.0 if a[0] == "off" else float(a[0])
            yield from self.wait(0.6)
        elif k == "spawn":
            self.spawn(a[0], a[1], a[2] if len(a) > 2 else "down")
        elif k == "weather":
            self.weather("" if a[0] == "off" else a[0])
        else:
            raise ValueError("unknown command %s" % k)

    def ask(self, who, page, choices, cancel=None, mood="neutral"):
        r = yield from self.say(who, page, mood=mood, choices=choices, cancel=cancel)
        return r

    # ------------------------------------------------------------ moving about
    def walk(self, who, to, run=False, wait=True):
        a = self.actor(who)
        if a is None:
            return
        m, x, y = self.spot(to)
        while a.moving:
            yield
        path = self.ow.find_path(a, (x, y))
        if path is None:
            a.put(x, y)
            return
        a.hidden = False
        a.pose = None
        box = []
        a.go(path, lambda: box.append(1), run)
        if wait:
            n = 0.0
            while not box and n < 12:
                n += self.ow.dt
                yield
            if not box:
                a.put(x, y)

    def approach(self, who, target="player", run=False):
        """Walk up to somebody."""
        a, b = self.actor(who), self.actor(target)
        if a is None or b is None:
            return
        while a.moving:
            yield
        if abs(a.x - b.x) + abs(a.y - b.y) > 1:
            path = self.ow.find_path(a, (b.x, b.y), near=True)
            if path:
                box = []
                a.go(path, lambda: box.append(1), run)
                n = 0.0
                while not box and n < 12:
                    n += self.ow.dt
                    yield
        a.face(b.x, b.y)
        b.face(a.x, a.y)

    def face(self, who, at):
        a = self.actor(who)
        if a is None:
            return
        if at in DIRS:
            a.dir = at
        else:
            b = self.actor(at)
            if b:
                a.face(b.x, b.y)

    def emote(self, who, what="!", t=1.2):
        a = self.actor(who)
        if a:
            a.show(what, t)
            self.game.sfx({"!": "alert", "?": "blip"}.get(what, "blip"))

    def pose(self, who, pose, t=0):
        a = self.actor(who)
        if a:
            if pose == "off":
                a.pose = None
            elif isinstance(a, Person) or who in ("player", "kit"):
                a.do(pose, t)
            else:
                a.happy = t or 1.5

    def hop(self, who):
        a = self.actor(who)
        if a:
            a.hop = 0.34
            self.game.sfx("jump")

    def spawn(self, who, at, d="down", look=None, name=None, keep=False):
        """Somebody appears for this scene (keep: stays until the map is left)."""
        m, x, y = self.spot(at)
        ow = self.ow
        p = Person(x, y, d, look or look_of(who) or "man", self.game.fmt(name or name_of(who)), who, still=True)
        p.busy = True
        f = ow.friend if who == self.st.companion else None
        if f:                                 # the friend who follows the player takes part from where they are
            ow.stand_in = True
            ow.new_friend()
            path = ow.find_path(f, (x, y))
            if path:
                p.put(f.x, f.y, f.dir)
                p.go(path, lambda: setattr(p, "dir", d))
        else:
            p.alpha, p.fade = 0, 700
        ow.extras[who] = p
        if not keep:
            self.pushed.append(who)
        return p

    def critter(self, id_, species, at, rare=False, wander=0, keep=False, grey=False):
        m, x, y = self.spot(at)
        c = Critter(x, y, species, rare, wander, id_, species)
        c.grey = grey
        c.busy = not wander
        self.ow.extras[id_] = c
        if not keep:
            self.pushed.append(id_)
        return c

    def awake(self, *ids):
        """Grey Wildlings get their colours back (no ids: all of them on this map)."""
        for k, a in list(self.ow.people.items()) + list(self.ow.extras.items()):
            if isinstance(a, Critter) and a.grey and (not ids or k in ids):
                a.grey = a.asleep = False
                a.hop, a.happy = 0.34, 2.0
                self.ow.puff(*a.pixel(), 5)
                audio.cry(a.species)
                yield from self.wait(0.18)

    def costume(self, look=None):
        """The player wears something else for a while."""
        if look:
            self.st.memory["costume"] = look
        else:
            self.st.memory.pop("costume", None)
        self.ow.player.look = look or "player"

    def scurry(self, who, to):
        """Somebody dashes off while the scene goes on."""
        a, (_, x, y) = self.actor(who), self.spot(to)
        path = self.ow.find_path(a, (x, y)) if a else None
        if path:
            a.go(path, None, True)

    def remove(self, who):
        self.ow.extras.pop(who, None)
        self.ow.people.pop(who, None)
        if who in self.pushed:
            self.pushed.remove(who)

    def vanish(self, who):
        """Fades away."""
        a = self.actor(who)
        if a:
            a.fade = 0
            while a.alpha > 0:
                a.alpha = max(0, a.alpha - 420 * self.ow.dt)
                yield
            self.remove(who)

    def poof(self, who):
        """Gone in a puff of smoke."""
        a = self.actor(who)
        if a:
            gx, gy = a.pixel()
            self.ow.puff(gx, gy - 20, 14)
            self.game.sfx("poof")
            self.remove(who)
            yield from self.wait(0.5)

    def cam(self, to=None, speed=1.0):
        """Look at a spot or a person; None goes back to the player."""
        ow = self.ow
        if to is None:
            ow.cam_goal = None
        elif self.actor(to):
            a = self.actor(to)
            ow.cam_goal = a.pixel()
        else:
            m, x, y = self.spot(to)
            ow.cam_goal = (x * 32 + 16, y * 32 + 16)
        ow.cam_speed = speed
        t = 0.0
        while t < 0.9 / speed:
            t += ow.dt
            yield

    # ------------------------------------------------------------ pictures and sound
    def fade(self, fn=None, kind="fade", time=0.35, hold=0.15):
        """Dark, something happens, light."""
        box = []
        self.game.push(ui.Fade(self.game, fn or (lambda: None), kind, time, hold=hold), lambda r: box.append(1))
        yield from self.until(box)

    def warp(self, to, d="down", kind="fade"):
        def go():
            m, x, y = self.spot(to)
            self.ow.load(m, x, y, d, story=True)
        yield from self.fade(go, kind)

    def music(self, name=None):
        self.ow.scene_music = name
        self.ow.play_music()

    def sfx(self, name):
        self.game.sfx(name)

    def shake(self, t=0.5):
        self.ow.shake = t

    def weather(self, kind=""):
        self.st.forced_weather = kind
        self.ow.look_at_sky(True)

    def time_to(self, hour, text=None):
        """Lets time pass until an hour of the day."""
        def go():
            self.st.clock = clock.next_time(self.st.clock, hour)
            self.ow.time_jump()
        yield from self.fade(go, hold=0.5)
        if text:
            yield from self.tell(text)

    def prop(self, id_, key, at, solid=True, text=None):
        m, x, y = self.spot(at)
        self.ow.props[id_] = Prop(key, x, y, solid, id_, text)

    def unprop(self, id_):
        self.ow.props.pop(id_, None)

    # ------------------------------------------------------------ things and Wildlings
    def give(self, item, n=1, quiet=False):
        self.st.add_item(item, n)
        self.game.sfx("item_big" if ITEMS[item]["kind"] == "key" or ITEMS[item]["price"] >= 2000 else "item")
        if not quiet:
            yield from self.scene(ui.Got(self.game, item, n))

    def furnish(self, key):
        """A piece of furniture for the player's own house."""
        from .data.home import FURNITURE
        self.st.furniture[key] = self.st.furniture.get(key, 0) + 1
        self.game.sfx("item_big")
        yield from self.tell("Something for your own four walls: *%s*!" % FURNITURE[key]["name"] + ("" if self.st.has("homestead") else " Now you only need the four walls."))

    def coins(self, n):
        self.st.coins += n
        self.st.bump("coins", n)
        self.game.sfx("coins")
        yield from self.tell("You receive *%d coins*." % n)

    def take(self, item, n=1):
        return self.st.use_item(item, n)

    def heal(self):
        self.st.heal_party()
        self.game.sfx("heal")

    def gift(self, species, level=5, rare=False, nickname=None, mark="", ask=True):
        """A Wildling joins the player."""
        c = Creature(species, level, rare=rare)
        c.mark = mark
        c.nickname = nickname
        yield from self.join(c, ask)
        return c

    def join(self, c, ask=True):
        where = self.st.add_creature(c, self.ow.place_name())
        self.game.sfx("caught")
        yield from self.tell("*%s* is now your friend!" % c.name + ("" if where == "party" else " It moves into the nestbox."))
        if ask and not c.nickname:
            i = yield from self.tell("Would you like to give it a name of its own?", choices=["Yes", "No"], cancel=1)
            if i == 0:
                from .scenes.entry import TextEntry
                n = yield from self.scene(TextEntry(self.game, "Name for %s" % c.species, "", 12, True))
                if n:
                    c.nickname = n
        self.ow.new_leader()

    # ------------------------------------------------------------ battles
    def battle(self, foes, friends=(), must=True, size=None, backdrop=None, music="duel", before=(), after=None, coins=None, **kw):
        """foes: teams from encounters.team(). Returns "win" or "lose". must: a lost fight can be tried again until it is won."""
        ow, st = self.ow, self.st
        while True:
            fresh = [encounters.copy_team(t) for t in foes]
            snap = [(c, c.hp, c.status, [m["pp"] for m in c.moves]) for c in st.party]
            box = []
            ow.fight(fresh, friends, box.append, size=size, backdrop=backdrop, music=music, before=before, after=after, coins=coins, can_run=False, story=True, **kw)
            r = yield from self.until(box)
            if r in ("win", "caught") or not must:
                if r == "lose":
                    st.heal_party()
                return r
            for c, hp, status, pp in snap:
                c.hp, c.status = c.max_hp, None
                for m in c.moves:
                    m["pp"] = max(m["pp"], 1)
                c.heal_full()
            i = yield from self.tell("Your team catches its breath. Nothing is lost yet.", choices=["Try again", "Change the team first", "Come back later"])
            if i == 1:
                from .scenes.menu import TeamScreen
                yield from self.scene(TeamScreen(self.game))
            elif i == 2:
                return "lose"

    def level(self, d=0):
        """Level that fits the player's progress, d above it; the difference counts less while everybody is still small."""
        lv = encounters.target_level(self.st)
        return lv + d * min(1.0, lv / 16)

    def team(self, who, specs, d=0, ai=2, name=None, look=None, **kw):
        """A trainer's team around the level of the story."""
        return encounters.team(name or name_of(who), look or look_of(who), specs, self.level(d), ai=ai, **kw)

    # ------------------------------------------------------------ the story
    def clue(self, key):
        from .story import CLUES
        if key not in self.st.clues:
            self.st.clues.append(key)
            self.game.toast("New clue", CLUES[key][0], "quest", "violet", "page")

    def point(self, mine=True):
        """The score of the race for the Chimes."""
        self.st.score[0 if mine else 1] += 1
        a, b = self.st.score
        self.game.toast("%s: %d, Rubato: %d" % (self.st.name, a, b), "A point for you!" if mine else "This one goes to Rubato.", "chime" if mine else "mask", "gold" if mine else "violet",
                        "achieve" if mine else "no")

    def chime(self, town):
        """A Warden's Chime is won."""
        if town not in self.st.chimes:
            self.st.chimes.append(town)
        from .scenes.moments import ChimeWon
        yield from self.scene(ChimeWon(self.game, town))

    def rep(self, faction, n):
        self.ow.add_rep(faction, n)


def opposite(d):
    return OPPOSITE[d]


__all__ = ["Stage", "RUN", "opposite"]
