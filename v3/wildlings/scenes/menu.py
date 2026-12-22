"""The main menu of the game, the team page and the options."""
import pygame

from .. import audio, clock, icons, people_gfx, settings, ui
from ..creature import apply_item, can_use
from ..data.items import ITEMS
from ..data.region import PLACES
from ..settings import MAX_PARTY, SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text
from .moments import ORDER, draw_chime
from .party import Summary, card


def play_time(t):
    return "%d:%02d" % (int(t) // 3600, int(t) // 60 % 60)


class MainMenu(Scene):
    """Opens over the darkened land."""
    wants_menu = True

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.back = None
        st = self.st
        self.items = [("Map", "map", self.map), ("Team", "team", self.team), ("Bag", "bag", self.bag), ("Wildex", "dex", self.dex), ("Journal", "journal", self.journal), ("Achievements", "trophy", self.deeds),
                      ("Save", "save", self.save), ("Options", "gear", self.options), ("To the title", "home", self.title)]
        self.i = st.memory.get("menu_i", 0) % len(self.items)
        self.saved = 0.0

    def act(self, a):
        n = len(self.items)
        if a in ("b", "menu"):
            self.sfx("back")
            self.close()
        elif a in ("left", "right"):
            r, c = divmod(self.i, 3)
            self.i = r * 3 + (c + (1 if a == "right" else -1)) % 3
            self.sfx("move")
        elif a in ("up", "down"):
            self.i = (self.i + (3 if a == "down" else -3)) % n
            self.sfx("move")
        elif a == "a":
            self.go(self.i)
        elif a == "map":
            self.map()
        elif a in ("team", "bag", "journal"):
            getattr(self, a)()

    def go(self, i):
        self.i = i
        self.st.memory["menu_i"] = i
        self.sfx("ok")
        self.items[i][2]()

    def map(self):
        ow = self.game.overworld
        if not self.st.count("Lirien Map") and not self.st.has("map"):
            self.sfx("no")
            self.game.push(ui.Dialogue(self.game, "You have no map yet."))
            return
        self.close()
        ow.open_map()

    def team(self):
        self.game.push(TeamScreen(self.game), lambda r: self.game.overworld.new_leader())

    def bag(self):
        from .bag import BagScreen
        self.game.push(BagScreen(self.game))

    def dex(self):
        from .dex import Dex
        self.game.push(Dex(self.game))

    def journal(self):
        from .journal import Journal
        self.game.push(Journal(self.game))

    def deeds(self):
        from .journal import Deeds
        self.game.push(Deeds(self.game))

    def save(self):
        ok = self.st.save()
        self.saved = 2.0
        self.sfx("achieve" if ok else "no")
        self.game.toast("Saved" if ok else "Not saved", "Slot %d. Sleep well!" % self.st.slot if ok else "There is no room to save on this device.", "save", "window" if ok else "rose", None)

    def options(self):
        self.game.push(Options(self.game))

    def title(self):
        def done(i):
            if i == 0:
                self.st.save()
            if i in (0, 1):
                from .title import Title
                audio.stop_music()
                self.game.state = self.game.overworld = None
                self.game.replace_all(Title(self.game))
        self.game.push(ui.Dialogue(self.game, "Back to the title screen?", choices=["Save and leave", "Leave without saving", "Stay"], cancel=2), done)

    def draw(self, surf):
        self.hot = []
        if self.back is None:
            self.back = ui.blurred(surf, 0.5)
        surf.blit(self.back, (0, 0))
        st = self.st
        ow = self.game.overworld
        r = ui.window(surf, (40, 34, 560, 480), "Menu", "home", self)
        cw, ch = (r.w - 24) // 3, 122
        for i, (n, ic, fn) in enumerate(self.items):
            q = pygame.Rect(r.x + (i % 3) * (cw + 12), r.y + 4 + (i // 3) * (ch + 10), cw, ch)
            on = i == self.i
            ui.panel(surf, q, "pick" if on else "box", False)
            k = 64 if on else 56
            icons.draw(surf, ic, (q.centerx - k // 2, q.y + 12 + (56 - k) // 2), k)
            text(surf, n, (q.centerx, q.bottom - 36), "l", INK if on else DIM, "center", shadow=EDGE if on else None)
            if n == "Team" and any(c.free_talents() for c in st.party):
                icons.draw(surf, "quest", (q.right - 34, q.y + 8), 26)
            if n == "Journal" and st.letters:
                icons.draw(surf, "quest", (q.right - 34, q.y + 8), 26)
            self.zone(q, lambda i=i: self.go(i))
        # who, where, when
        p = pygame.Rect(616, 34, 304, 480)
        ui.panel(surf, p, "window")
        pt = people_gfx.portrait("player", "neutral")
        surf.set_clip(p.inflate(-6, -6))
        surf.blit(pt, (p.centerx - pt.get_width() // 2, p.y + 4))
        surf.set_clip(None)
        y = p.y + 172
        surf.fill((206, 204, 236), (p.x + 3, y - 4, p.w - 6, 2))
        text(surf, st.name, (p.centerx, y + 2), "l", GOLD, "center", shadow=EDGE)
        y += 38
        s = clock.SEASONS[ow.season_here()] if ow else ""
        rows = [("marker", ow.place_name() if ow else ""), ("clock", "Day %d, %s" % (clock.day_number(st.clock), clock.clock_text(st.clock, settings.opt["clock24"]))), ("spring" if s == "Spring" else s.lower() or "sun", s), ("coin", "%d coins" % st.coins),
                ("dex", "%d befriended" % st.caught_count()), ("sand", "Played %s" % play_time(st.time))]
        for ic, s in rows:
            if icons.exists(ic):
                icons.draw(surf, ic, (p.x + 18, y), 24)
            text(surf, s, (p.x + 52, y + 3), "s", INK, max_w=p.w - 66)
            y += 29
        text(surf, "Score against Rubato  %d : %d" % tuple(st.score), (p.x + 20, y + 6), "s", DIM)
        b = pygame.Rect(40, 526, 880, 84)
        ui.panel(surf, b, "window")
        for i, t in enumerate(ORDER):
            have = t in st.chimes or t == "home" and st.has("prologue_done")
            gone = t in st.memory.get("stolen", ())
            draw_chime(surf, b.x + 62 + i * 108, b.y + 20, t, 0.62, self.t + i * 0.5, grey=gone or not have)
            if gone:                             # Rubato has it at the moment
                icons.draw(surf, "mask", (b.x + 70 + i * 108, b.y + 46), 28)


# ---------------------------------------------------------------- the team
class TeamScreen(Scene):
    """Order of the team, who walks along, quick healing, team presets."""

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.i, self.held = 0, None
        self.r = pygame.Rect(14, 12, 932, 616)

    def act(self, a):
        n = len(self.st.party)
        if a == "b":
            if self.held is not None:
                self.held = None
                self.sfx("back")
                return
            self.sfx("back")
            self.close()
        elif a in ("left", "right") and n:
            self.i = min(n - 1, self.i ^ 1)
            self.sfx("move")
        elif a in ("up", "down") and n:
            self.i = (self.i + (2 if a == "down" else -2)) % 6
            self.i = min(n - 1, self.i)
            self.sfx("move")
        elif a == "a" and n:
            self.choose(self.i)
        elif a in ("l", "journal"):
            self.quick_heal()
        elif a == "r":
            self.presets()

    def choose(self, i):
        st = self.st
        self.i = i
        if self.held is not None:
            a, b = self.held, i
            if a != b:
                lead = st.party[st.follow % len(st.party)] if st.follow >= 0 else None
                st.party[a], st.party[b] = st.party[b], st.party[a]
                if lead:
                    st.follow = st.party.index(lead)
                self.sfx("swap")
            self.held = None
            return
        c = st.party[i]
        walks = st.follow >= 0 and st.party[st.follow % len(st.party)] is c
        opts = [("Look closely", "dex", True), ("Move", "swap", len(st.party) > 1), ("Stop walking along" if walks else "Walk along with me", "pawprint", True), ("Use an item", "bag", True), ("Held item: " + (c.item or "none"), c.item or "gift", True),
                ("Give a name", "paint", True), ("Not a favourite" if c.fav else "Favourite", "heart", True)]

        def done(k):
            if k is None:
                return
            if k == 0:
                self.game.push(Summary(self.game, st.party, i))
            elif k == 1:
                self.held = i
            elif k == 2:
                st.follow = -1 if walks else i
                self.sfx("ok")
            elif k == 3:
                self.use_on(c)
            elif k == 4:
                self.hold(c)
            elif k == 5:
                from .entry import TextEntry
                self.game.push(TextEntry(self.game, "Name for %s" % c.species, c.nickname or "", 12, True), lambda s: s is not None and setattr(c, "nickname", s.strip() or None))
            elif k == 6:
                c.fav = not c.fav
        self.game.push(ui.Menu(self.game, opts, title=c.name), done)

    def use_on(self, c):
        from .bag import BagScreen
        st = self.st

        def got(n):
            if not n:
                return
            ok, why = can_use(n, c)
            if not ok:
                self.sfx("no")
                self.game.push(ui.Dialogue(self.game, why))
                return
            if ITEMS[n]["kind"] in ("heal", "cure", "revive", "pp", "bond", "respec", "ability", "potential", "mood"):
                st.use_item(n)
                self.sfx("heal")
                self.game.push(ui.Dialogue(self.game, apply_item(n, c)))
            else:
                self.game.push(BagScreen(self.game))
        self.game.push(BagScreen(self.game, "pick", want=lambda n: ITEMS[n]["kind"] in ("heal", "cure", "revive", "pp", "bond", "respec", "ability", "potential", "mood"), title="For %s" % c.name), got)

    def hold(self, c):
        from .bag import BagScreen
        st = self.st

        def got(n):
            if n:
                if c.item:
                    st.add_item(c.item)
                st.use_item(n)
                c.item = n
                self.sfx("ok")

        def menu(i):
            if i == 0:
                self.game.push(BagScreen(self.game, "pick", want=lambda n: ITEMS[n]["kind"] == "held", title="Something to hold"), got)
            elif i == 1 and c.item:
                st.add_item(c.item)
                c.item = None
                self.sfx("item")
        self.game.push(ui.Menu(self.game, [("Give something", "gift", any(ITEMS[n]["kind"] == "held" for n in st.bag)), ("Take it off", "undo", bool(c.item))], title=c.item or "Empty paws"), menu)

    def quick_heal(self):
        """Uses the cheapest things that do the job."""
        st = self.st
        used = {}

        def use(n, c):
            st.use_item(n)
            apply_item(n, c)
            used[n] = used.get(n, 0) + 1
        for c in st.party:
            if c.fainted:
                n = next((n for n in ("Waking Bell", "Dawn Bell") if st.count(n)), None)
                if n:
                    use(n, c)
            if c.fainted:
                continue
            if c.status and st.count("Sunpetal Tea"):
                use("Sunpetal Tea", c)
            while c.hp < c.max_hp * 0.85:
                miss = c.max_hp - c.hp
                own = [n for n in ("Honey Drop", "Honeycomb", "Royal Honey") if st.count(n)]
                if not own:
                    break
                n = next((n for n in own if ITEMS[n]["amount"] >= miss), own[-1])
                use(n, c)
        if used:
            self.sfx("heal")
            self.game.push(ui.Dialogue(self.game, "Everybody has been looked after. Used: " + ", ".join("%d %s" % (k, n) for n, k in used.items()) + "."))
        else:
            self.sfx("no")
            hurt = any(c.hp < c.max_hp * 0.85 or c.status for c in st.party)
            self.game.push(ui.Dialogue(self.game, "You have nothing left that would help." if hurt else "Everybody is well."))

    def presets(self):
        """Teams that can be called up again."""
        st = self.st
        opts = [("Remember this team", "save", len(st.presets) < 5)]
        for p in st.presets:
            opts.append((p[0], "team", all(st.find(u) for u in p[1])))
        if st.presets:
            opts.append(("Forget one", "undo", True))

        def done(i):
            if i is None:
                return
            if i == 0:
                from .entry import TextEntry

                def named(s):
                    if s:
                        st.presets.append([s, [c.uid for c in st.party]])
                        self.sfx("ok")
                self.game.push(TextEntry(self.game, "Name of this team", "Team %d" % (len(st.presets) + 1), 12, False), named)
            elif i <= len(st.presets):
                self.load(st.presets[i - 1])
            else:
                self.game.push(ui.Menu(self.game, [(p[0], "team", True) for p in st.presets], title="Forget which?"), lambda k: k is not None and st.presets.pop(k))
        self.game.push(ui.Menu(self.game, opts, title="Teams"), done)

    def load(self, p):
        st = self.st
        new = [st.find(u) for u in p[1]]
        new = [c for c in new if c]
        if not new or all(c.fainted for c in new):
            self.sfx("no")
            return
        rest = [c for c in st.party + st.box if c not in new]
        for c in st.party:
            if c not in new:
                c.heal_full()
        st.party[:], st.box[:] = new, [c for c in st.box if c in rest] + [c for c in st.party if c in rest]
        self.i = 0
        self.sfx("swap")

    def draw(self, surf):
        self.hot = []
        st = self.st
        surf.fill((42, 60, 88))
        r = ui.window(surf, self.r, "Team", "team", self)
        for i in range(MAX_PARTY):
            q = pygame.Rect(r.x + (i % 2) * 456, r.y + (i // 2) * 128, 446, 118)
            if i >= len(st.party):
                ui.panel(surf, q, "box", False)
                text(surf, "free", (q.centerx, q.y + 48), "s", OFF, "center")
                continue
            c = st.party[i]
            top = pygame.Rect(q.x, q.y, q.w, 82)
            ui.panel(surf, q, "gold" if i == self.held else "pick" if i == self.i else "box", False)
            card(surf, top.inflate(-8, -6), c, i == self.i, self.t)
            y = q.bottom - 30
            icons.draw(surf, "pawprint", (q.x + 12, y), 20, grey=not (st.follow >= 0 and st.follow % len(st.party) == i))
            ui.hearts(surf, c.hearts, q.x + 40, y + 2)
            ui.bar(surf, (q.x + 142, y + 7, 110, 5), c.xp_progress(), (110, 190, 255))
            if c.free_talents():
                text(surf, "New talent!", (q.x + 264, y + 1), "s", GOLD)
            elif c.item:
                icons.draw(surf, c.item, (q.x + 262, y - 2), 24)
                text(surf, c.item, (q.x + 290, y + 1), "s", DIM, max_w=140)

            def tap(i=i):
                if self.i == i or self.held is not None:
                    self.choose(i)
                else:
                    self.i = i
                    self.sfx("move")
            self.zone(q, tap)
        y = r.y + 392
        q = pygame.Rect(r.x, y, r.w, 100)
        ui.panel(surf, q, "box", False)
        if st.party:
            from ..battle.rules import combo_for
            c = st.party[min(self.i, len(st.party) - 1)]
            text(surf, "Good together", (q.x + 14, q.y + 8), "s", GOLD)
            x = q.x + 14
            for o in st.party:
                if o is c:
                    continue
                k = "|".join(sorted((str(c.uid), str(o.uid))))
                n = st.kin.get(k, 0)
                best = next((k_["name"] for a in c.types for b in o.types for k_ in [combo_for(a, b)] if k_), None)
                text(surf, o.name, (x, q.y + 32), "s", INK, max_w=150)
                text(surf, best or "no duo combo", (x, q.y + 52), "s", (150, 230, 150) if best else OFF, max_w=150)
                ui.hearts(surf, min(5, n // 6), x, q.y + 74)
                x += 172
        if st.eggs:
            left = min(e[1] for e in st.eggs)
            icons.draw(surf, "egg", (r.x, r.bottom - 30), 26)
            text(surf, "%d egg%s: %s" % (len(st.eggs), "s" * (len(st.eggs) > 1), "something knocks from inside!" if left < 60 else "it moves now and then" if left < 250 else "warm, and very quiet"), (r.x + 32, r.bottom - 24), "s", GOLD if left < 60 else DIM)
        ui.hints(surf, self, [("a", "Choose"), ("l", "Quick healing"), ("r", "Teams"), ("b", "Back")], r.right, r.bottom - 26, "right")


# ---------------------------------------------------------------- options
BOOL = ("Off", "On")
ROWS = [       # key, label, values (None = 0..10), names, help
    ("music", "Music", None, None, "How loud the music plays."), ("sound", "Sounds", None, None, "How loud everything else is."),
    ("text_speed", "Text speed", ("slow", "normal", "fast", "instant"), ("Slow", "Normal", "Fast", "At once"), "How fast people speak."),
    ("battle_speed", "Battle speed", (1.0, 1.5, 2.0, 3.0), ("Normal", "Brisk", "Fast", "Very fast"), "How fast battles run."),
    ("battle_fx", "Battle effects", ("full", "short", "off"), ("All", "Short", "None"), "None skips the effects of moves completely."),
    ("friend_orders", "Friends in battle", (False, True), ("Decide themselves", "Follow my orders"), "Who gives the orders to a friend who fights beside you?"),
    ("auto_run", "Always run", (False, True), BOOL, "The run key then makes you walk."), ("minimap", "Little map", (False, True), BOOL, "The little map in the corner."),
    ("quest_arrow", "Quest arrow", (False, True), BOOL, "Shows the way to the goal of the quest you follow."), ("type_hints", "Battle hints", (False, True), BOOL, "Shows how well a move works against a foe you know."),
    ("team_xp", "Team learns together", (False, True), BOOL, "Everybody gets experience, not only those who fought."), ("skip_seen", "Short intros", (False, True), BOOL, "Shorter intros for Wildlings you have met before."),
    ("autosave", "Save by itself", (False, True), BOOL, "Saves whenever you walk through a door or finish something."), ("clock24", "24-hour clock", (False, True), BOOL, "18:30 or 6:30 pm."),
    ("big_text", "Big text", (False, True), BOOL, "Small texts are written larger."), ("contrast", "High contrast", (False, True), BOOL, "Darker windows behind the text."),
    ("flashes", "Flashes of light", (False, True), BOOL, "Turn this off if bright flashes bother you."), ("shake", "Shaking picture", (False, True), BOOL, "Turn this off if it makes you dizzy."),
    ("particles", "Little effects", ("full", "few"), ("All", "Few"), "Few helps slow devices."),
]


class Options(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.r = pygame.Rect(60, 14, 840, 612)
        self.rows = list(ROWS) + [("keys", "Keys...", (), (), "Choose your own keys."), ("challenge", "Difficulty and rules...", (), (), "How strong trainers are, and extra rules for a challenge.")]
        if not game.state:
            self.rows.pop()
        self.list = ui.List(self.rows, (self.r.x + 16, self.r.y + 64, self.r.w - 32, 440), 38, self.row, self.change, gap=2)

    def row(self, surf, r, o, on):
        k, lab, vals, names, _ = o
        ui.panel(surf, r, "pick" if on else "box", False)
        text(surf, lab, (r.x + 16, r.y + 6), "l", INK if on else DIM)
        if k in ("keys", "challenge"):
            text(surf, ">", (r.right - 30, r.y + 6), "l", GOLD)
            return
        v = settings.opt[k]
        if vals is None:
            ui.bar(surf, (r.right - 260, r.y + 14, 200, 10), v / 10, (120, 184, 255))
            text(surf, str(v), (r.right - 20, r.y + 6), "l", INK, "right")
        else:
            n = names[vals.index(v)] if v in vals else str(v)
            text(surf, "< %s >" % n if on else n, (r.right - 20, r.y + 6), "l", GOLD if on else INK, "right")

    def step(self, d):
        k, lab, vals, names, _ = self.list.item
        if k in ("keys", "challenge"):
            return
        if vals is None:
            settings.opt[k] = max(0, min(10, settings.opt[k] + d))
            audio.refresh()
        else:
            i = vals.index(settings.opt[k]) if settings.opt[k] in vals else 0
            settings.opt[k] = vals[(i + d) % len(vals)]
            if k in ("contrast", "big_text"):
                ui._panels.clear()
        self.sfx("move")
        settings.save()

    def change(self, o):
        if o[0] == "keys":
            self.game.push(Keys(self.game))
        elif o[0] == "challenge":
            self.game.push(Challenge(self.game))
        elif o[2] is None:
            settings.opt[o[0]] = (settings.opt[o[0]] + 1) % 11
            audio.refresh()
            self.sfx("move")
            settings.save()
        else:
            self.step(1)

    def act(self, a):
        if a in ("left", "right"):
            self.step(1 if a == "right" else -1)
        elif a == "a":
            self.change(self.list.item)
        elif a == "b":
            self.sfx("back")
            settings.save()
            self.close()
        else:
            self.list.move(a)

    def drag_by(self, rows):
        self.list.drag(rows)

    def draw(self, surf):
        self.hot = []
        surf.fill((44, 48, 72))
        r = ui.window(surf, self.r, "Options", "gear", self)
        self.list.draw(surf, self)
        text(surf, self.list.item[4], (r.x, r.bottom - 26), "s", GOLD, max_w=500)
        ui.hints(surf, self, [("left", ""), ("right", "Change"), ("b", "Back")], r.right, r.bottom - 28, "right")


class Keys(Scene):
    """Choose a key for every action."""

    def __init__(self, game):
        super().__init__(game)
        self.r = pygame.Rect(130, 14, 700, 612)
        self.items = list(settings.KEY_LABELS) + ["reset"]
        self.list = ui.List(self.items, (self.r.x + 16, self.r.y + 64, self.r.w - 32, 470), 36, self.row, self.choose, gap=2)
        self.wait = None
        self.msg = ""

    def row(self, surf, r, k, on):
        ui.panel(surf, r, "gold" if self.wait == k else "pick" if on else "box", False)
        if k == "reset":
            text(surf, "Back to the usual keys", (r.x + 16, r.y + 5), "l", GOLD)
            return
        text(surf, settings.KEY_LABELS[k], (r.x + 16, r.y + 5), "l", INK if on else DIM)
        s = "press a key..." if self.wait == k else "  ".join(pygame.key.name(c).capitalize() for c in settings.keys[k][:3])
        text(surf, s, (r.right - 16, r.y + 5), "l", GOLD if self.wait == k else INK, "right")

    def choose(self, k):
        if k == "reset":
            settings.reset_keys()
            self.msg = "Everything is as it was."
            self.sfx("ok")
            return
        self.wait = k
        self.t = 0.0
        self.sfx("ok")

    def key(self, e):
        if self.wait is None or self.t < 0.15 or getattr(e, "pad", False):
            return False
        k, self.wait = self.wait, None
        if e.key == pygame.K_ESCAPE and k != "menu":
            return True
        ok = settings.bind(k, e.key)
        self.msg = "%s is now on %s." % (settings.KEY_LABELS[k].split(":")[0], pygame.key.name(e.key).capitalize()) if ok else "That key is the only one for something else."
        self.sfx("ok" if ok else "no")
        return True

    def act(self, a):
        if self.wait:
            return
        if a == "a":
            self.choose(self.list.item)
        elif a == "b":
            self.sfx("back")
            self.close()
        else:
            self.list.move(a)

    def draw(self, surf):
        self.hot = []
        surf.fill((44, 48, 72))
        r = ui.window(surf, self.r, "Keys", "gear", self)
        self.list.draw(surf, self)
        text(surf, self.msg, (r.x, r.bottom - 24), "s", GOLD, max_w=420)
        ui.hints(surf, self, [("a", "New key"), ("b", "Back")], r.right, r.bottom - 26, "right")


LEVELS = [("story", "Story", "Gentle foes, no lost coins. For those who want to know how it goes on."), ("normal", "Adventure", "The way it is meant to be."), ("hard", "Virtuoso", "Foes plan ahead, are a little stronger and use items.")]
RULES = [("no_items", "No items in duels", "You may not use anything from your bag against trainers."), ("retire", "The tired retire", "Whoever faints goes back to the nestbox."), ("level_cap", "Level limit", "Nobody grows beyond the level of the next Warden."),
         ("one_each", "One per place", "Only the first Wildling you meet in every area may come with you.")]


class Challenge(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.i = 0

    def act(self, a):
        n = len(LEVELS) + len(RULES)
        if a in ("up", "down"):
            self.i = (self.i + (1 if a == "down" else -1)) % n
            self.sfx("move")
        elif a == "a":
            self.pick(self.i)
        elif a == "b":
            self.sfx("back")
            self.close()

    def pick(self, i):
        self.i = i
        st = self.st
        if i < len(LEVELS):
            st.difficulty = LEVELS[i][0]
        else:
            k = RULES[i - len(LEVELS)][0]
            if k in st.rules:
                st.rules.remove(k)
            else:
                st.rules.append(k)
        self.sfx("ok")

    def draw(self, surf):
        self.hot = []
        surf.fill((44, 48, 72))
        r = ui.window(surf, (130, 40, 700, 560), "Difficulty and rules", "shield", self)
        y = r.y
        for i, (k, n, d) in enumerate(LEVELS + RULES):
            if i == len(LEVELS):
                text(surf, "Extra rules for a challenge", (r.x + 4, y + 6), "s", GOLD)
                y += 30
            q = pygame.Rect(r.x, y, r.w, 54)
            on = self.st.difficulty == k if i < len(LEVELS) else k in self.st.rules
            ui.panel(surf, q, "pick" if i == self.i else "box", False)
            icons.draw(surf, "check" if on else "star_off", (q.x + 10, q.y + 12), 28, grey=not on)
            text(surf, n, (q.x + 52, q.y + 5), "l", GOLD if on else INK, shadow=EDGE)
            text(surf, d, (q.x + 52, q.y + 31), "s", DIM)
            self.zone(q, lambda i=i: self.pick(i))
            y += 60
        ui.hints(surf, self, [("a", "Choose"), ("b", "Back")], r.right, r.bottom - 22, "right")


__all__ = ["MainMenu", "TeamScreen", "Options", "Keys", "Challenge", "PLACES", "SCREEN_H", "SCREEN_W"]
