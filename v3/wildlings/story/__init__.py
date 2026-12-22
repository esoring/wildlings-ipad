"""The stories: quests made of steps, and the teller that knows which of them are going on.

A step has a text for the tracker, a place for the map, something that starts it and a scene that is played then:
    on: "talk <person>"   the player speaks to somebody        "enter <map>"  the player comes into a map or zone
        "step x,y[,r]"    the player walks near a spot         "auto"         starts by itself as soon as it can
        "use x,y"         the player looks at an object        "until"        waits until until(state) holds
        "still x,y[,r]"   the player stands there and listens
A scene that returns "stay" leaves the quest where it is. watch(stage) looks on after every step and may return a scene, too.
"""
from .. import clock, places

QUESTS = {}
ORDER = []
CLUES = {         # key -> (short name, text for the journal)
    "ink": ("Ink stains", "Rubato's white glove had fresh ink on its fingertips."),
    "card": ("Map paper", "The calling cards are cut from old map paper. You can see bits of coastline on the back."),
    "left": ("Left-handed", "The writing on the cards leans to the left. Rubato writes with the left hand."),
    "glue": ("Pine glue", "The mask smells of pine glue, the kind one uses for binding books and mounting maps."),
    "feather": ("A Magpix feather", "A black and white feather. Rubato's partner is a Magpix that comes when somebody whistles three notes."),
    "path": ("The secret path", "Rubato used a path that is on no map. Well: on one map. Yours."),
    "eyes": ("Green eyes", "Behind the mask: bright green eyes, and they were laughing."),
    "name": ("The scratched-out name", "Rubato knew the name that was scratched out in the Underhall: Ottilie Quill."),
}
SUSPECTS = [("pip", "Pip"), ("orrin", "Orrin"), ("tamsin", "Tamsin"), ("linden", "Professor Linden"), ("coda", "Coda")]


class Step:
    def __init__(self, text, at=None, on="auto", cast=(), props=(), hide=(), run=None, until=None, night=False, base=None, near=None, when=None, music=None, watch=None, lines=None):
        self.text, self.at, self.on, self.cast, self.props, self.hide = text, at, on.split(), list(cast), list(props), list(hide)
        self.run, self.until, self.night, self.near, self.when, self.music, self.watch = run, until, night, near, when, music, watch
        self.lines = lines or {}        # what the others in this step have to say: {id: text}
        self.base = base or (at.split(":")[0].lstrip("@") if isinstance(at, str) else "")

    def _there(self, st, lines):
        """Entries whose "if=<condition>" holds."""
        for c in lines:
            w = c.split()
            if all(holds(st, o[3:]) for o in w if o.startswith("if=")):
                yield w

    def spots(self, st):
        """[(id, (map, x, y), facing, options)] of the people in this step: "pip prelude:3,4 left wander if=!B3"."""
        out = []
        for w in self._there(st, self.cast):
            s = w[1] if ":" in w[1] else "%s:%s" % (self.base, w[1])
            out.append((w[0], places.spot(s), w[2] if len(w) > 2 else "down", w[3:]))
        return out

    def things(self, st):
        out = []
        for w in self._there(st, self.props):
            s = w[2] if ":" in w[2] else "%s:%s" % (self.base, w[2])
            out.append((w[0], w[1], places.spot(s), "free" not in w))
        return out


ICONS = {"P": "sea", "A": "mask", "B": "wing", "C": "music", "F": "note", "side": "quest", "hunt": "star"}


class Quest:
    """A chapter of a story or a side mission."""

    def __init__(self, id_, title, story, need=None, blurb="", giver=None, reward="", level=0, after=None):
        self.id, self.title, self.story, self.need, self.blurb = id_, title, story, need, blurb
        self.giver, self.reward, self.level, self.after = giver, reward, level, after
        self.icon = ICONS[story]
        self.steps = []
        QUESTS[id_] = self
        ORDER.append(id_)

    def step(self, text, at=None, on="auto", **kw):
        def deco(fn):
            self.steps.append(Step(text, at, on, run=fn, **kw))
            return fn
        return deco

    def wait(self, text, at=None, until=None, **kw):
        """A step without a scene that waits for something."""
        self.steps.append(Step(text, at, "until", until=until, **kw))

    @property
    def main(self):
        return self.story not in ("side", "hunt")


def holds(st, need):
    """Conditions: flags and finished quests ("A1"), "!" for not, joined by spaces; "a|b" is either; "chimes>3", "level>20"."""
    if not need:
        return True
    if callable(need):
        return bool(need(st))
    for w in need.split():
        ok = False
        for alt in w.split("|"):
            neg = alt[0] == "!"
            k = alt.lstrip("!")
            if ">" in k:
                a, b = k.split(">")
                v = {"chimes": len(st.chimes), "level": max((c.level for c in st.party), default=0), "caught": st.caught_count(), "party": len(st.party)}.get(a, st.stat(a)) > int(b)
            elif k in QUESTS:
                v = st.steps.get(k) == "done"
            elif k in ("day", "night", "dawn", "dusk"):
                v = st.phase == k or (k == "night" and st.phase == "dusk")
            else:
                v = k in st.flags
            ok = ok or v != neg
        if not ok:
            return False
    return True


class Teller:
    """Keeps an eye on all quests while the player walks around."""

    def __init__(self, ow):
        self.ow = ow
        self.st = ow.state
        self.check_new()

    # ------------------------------------------------------------ what is going on
    def check_new(self):
        """Main chapters open by themselves; side missions wait for somebody to ask."""
        for k in ORDER:
            q = QUESTS[k]
            if k in self.st.steps or q.story == "side" or not holds(self.st, q.need):
                continue
            self.st.steps[k] = 0
            if q.main and self.st.has("prologue_done"):
                self.ow.game.toast(q.title, "A new chapter begins.", q.icon, "gold", "quest")
            if q.main and not self.st.tracked:
                self.st.tracked = k

    def active(self):
        """[(quest, step)] with the tracked one first."""
        out = []
        for k, n in self.st.steps.items():
            if n != "done" and k in QUESTS and n < len(QUESTS[k].steps):
                q = QUESTS[k]
                s = q.steps[n]
                if holds(self.st, s.when):
                    out.append((q, s))
        out.sort(key=lambda e: (e[0].id != self.st.tracked, not e[0].main))
        return out

    def offers(self):
        """Side missions somebody would like to talk about."""
        return [QUESTS[k] for k in ORDER if k not in self.st.steps and QUESTS[k].giver and holds(self.st, QUESTS[k].need)]

    def tracked(self):
        k = self.st.tracked
        if k in QUESTS and self.st.steps.get(k, "done") != "done":
            q = QUESTS[k]
            n = self.st.steps[k]
            if n < len(q.steps):
                return q, q.steps[n]
        for q, s in self.active():
            if q.main:
                self.st.tracked = q.id
                return q, s
        return None

    def target(self, q=None, s=None):
        """(map, x, y) of a step."""
        if s is None:
            t = self.tracked()
            if not t:
                return None
            q, s = t
        if s.at:
            at = s.at(self.st) if callable(s.at) else s.at
            return places.spot(at) if at else None
        if s.on[0] == "talk":
            return self.ow.living.where(s.on[1])
        return None

    # ------------------------------------------------------------ triggers
    def busy(self):
        return self.ow.script is not None

    def open_now(self, s):
        return not s.night or self.st.phase in ("night", "dusk")

    def on_talk(self, who):
        active = self.active()
        for q, s in active:
            if s.on[0] == "talk" and s.on[1] in (who, who.split("#")[0]) and self.open_now(s) and self.in_place(s, who):
                self.start(q, s)
                return True
        for q in self.offers():
            if q.giver == who:
                self.start(q, q.steps[0], True)
                return True
        for q, s in active:
            if who in s.lines:
                from ..script import Stage
                self.ow.run_script(Stage(self.ow, s.base).say(who, s.lines[who]))
                return True
        return False

    def in_place(self, s, who):
        """Another story may have called <who> away from the place where this scene plays."""
        return all(at[0] == self.ow.area.name for id_, at, _, _ in s.spots(self.st) if id_ == who)

    def on_use(self, m, x, y):
        for q, s in self.active():
            if s.on[0] == "use" and self.open_now(s) and (m, x, y) in self._spots(s):
                self.start(q, s)
                return True
        return False

    def _spots(self, s):
        """Where a "use" step can be done: "use 4,1" or "use 4,1|19,1"."""
        return [places.spot(w if ":" in w else "%s:%s" % (s.base, w)) for w in s.on[1].split("|")]

    def on_step(self):
        """After every step and every change of map: does something begin here?"""
        from ..script import Stage
        ow = self.ow
        if ow.script or not ow.ready:
            return False
        p, m = ow.player, ow.area
        for q, s in self.active():
            k = s.on[0]
            if not self.open_now(s):
                continue
            g = s.watch(Stage(ow, s.base)) if s.watch else None
            if g:
                ow.run_script(g)
                return True
            if k == "auto" and s.run or k == "until" and s.until and s.until(self.st) and (not s.near or m.name == s.near):
                self.start(q, s)
                return True
            if k == "enter" and (m.name == s.on[1] or m.zone(p.x, p.y) == s.on[1]):
                self.start(q, s)
                return True
            if k == "step" and self._near(s):
                self.start(q, s)
                return True
        return False

    def _near(self, s):
        w = s.on[1].split(",")
        if w[0] == "deep":                     # anywhere from the fifth floor of the Undersong on
            return self.ow.area.kind == "deep" and self.ow.area.depth >= 5
        r = int(w[2]) if len(w) > 2 else 1
        n, x, y = places.spot("%s:%s,%s" % (s.base, w[0], w[1]))
        p = self.ow.player
        return n == self.ow.area.name and max(abs(p.x - x), abs(p.y - y)) <= r

    def on_still(self, seconds):
        """Once a second while the player stands around: steps for people who can listen."""
        ow = self.ow
        if ow.script or not ow.ready:
            return
        for q, s in self.active():
            if s.on[0] == "still" and self.open_now(s) and self._near(s):
                x, y = ow.player.pixel()
                ow.parts.add("p_note", x + 14, y - 50, 8, -26, 1.0, 20)
                ow.sfx(("note_down", "note_left", "note_right", "note_up")[seconds % 4])
                if seconds >= 4:
                    self.start(q, s)
                return

    def start(self, q, s, new=False):
        from ..script import Stage
        ow = self.ow
        stage = Stage(ow, s.base)

        def run():
            r = None
            yield from self.gather(s)
            if s.run:
                r = yield from s.run(stage)
            for who in list(stage.pushed):
                ow.extras.pop(who, None)
            if r == "stay":
                ow.refresh_people()
                return
            self.advance(q, new)
            ow.refresh_people()
        ow.run_script(run())

    def gather(self, s):
        """Whoever is still running to their place gets there before the scene begins."""
        ow = self.ow
        for who, (m, x, y), d, opt in s.spots(self.st):
            a = ow.people.get(who)
            if "run" not in opt or m != ow.area.name or not a:
                continue
            t = 0.0
            while (a.moving or a.path) and t < 2.5:
                t += ow.dt
                yield
            if (a.x, a.y) != (x, y) and (ow.player.x, ow.player.y) != (x, y):
                a.path = []
                a.put(x, y, d)

    def advance(self, q, new=False):
        st = self.st
        n = st.steps.get(q.id, 0)
        if n == "done":
            return
        n += 1
        if n >= len(q.steps):
            st.steps[q.id] = "done"
            st.set(q.id + "_done")
            st.bump("quests_main" if q.main else "quests")
            st.journal.append([q.id, int(st.clock)])
            if q.id in ("B1", "C1") and not st.count("Glider"):      # whoever begins with another story shall fly, too
                st.letters.append([clock.day_number(st.clock), "Pip", "Dear {player}! I found this on our roof. I have NO idea whose it is. It folds out in a second, and you can fly to any town you already know with it. "
                                   "You choose the town on the map, under the open sky. I have not tried it. Definitely not. Say hello to the clouds! - Pip", "Glider", 1])
                self.ow.game.toast("A letter from Pip", "There is something heavy in it. It is in your journal.", "gift", "paper", "page")
            if st.tracked == q.id:
                st.tracked = ""
            if q.id != "P":
                self.ow.game.toast("%s: finished!" % q.title, q.reward.replace("*", ""), "trophy" if q.main else "quest", "gold", "quest_done")
            self.check_new()
        else:
            st.steps[q.id] = n
            if new:
                self.ow.game.toast(q.title, "New side mission", "quest", "window", "quest")
                if not st.tracked:
                    st.tracked = q.id
            if new:
                st.steps[q.id] = n
        self.ow.autosave()

    def marks(self):
        """ids of people with something to say: {id: "main" / "side"}."""
        out = {}
        for q in self.offers():
            out[q.giver] = "side"
        for q, s in self.active():
            if s.on[0] == "talk" and self.open_now(s) and self.in_place(s, s.on[1]):
                out[s.on[1]] = "main" if q.main else "side"
        return out


def chapter_list(story):
    return [QUESTS[k] for k in ORDER if QUESTS[k].story == story]


def load_all():
    """Import every chapter (they register themselves)."""
    from . import prologue, thief, quiet, song, finale, side, hunts  # noqa: F401
