"""The title: a parade of Wildlings through the seasons, three adventures to continue, and the start of a new one."""
import math
import random

import pygame

from .. import audio, creature_gfx, fx, icons, mapart, people_gfx, places, state, store, ui
from ..data.region import PLACES, ZONES
from ..data.species import LEGENDARY, SPECIES
from ..settings import SCREEN_W, TITLE, opt
from ..ui import DIM, EDGE, GOLD, INK, OFF, Scene, text

SCENES = ["meadow0", "coast", "forest1", "meadow2", "city", "snow", "desert", "refrain", "volcano", "sea"]
HOLD = 13.0
TIPS = ["Pet your partner now and then. It fights better for friends.", "Wildlings you surprise from behind lose their first turn.", "Fire and Wind together make a *Firestorm*. Try other pairs, too!",
        "Some Wildlings only come out at night, in the rain or in one season.", "Rustling grass hides something. Usually something good.", "Every Haven has a *nestbox* for friends who don't fit into the team.",
        "Press the map key at any time, wherever you are.", "A friend who travels with you fights beside you.", "Harmony grows when you hit where it hurts. Save it for a *Crescendo*.",
        "The shop in every town sells something the others don't have.", "Sneak up on shy Wildlings by holding the back button.", "People have day jobs. Whoever you are looking for may be somewhere else at night."]


def _letters(word, px, top, low, rim=(34, 28, 62), glow=(255, 255, 255)):
    """Big letters with a colour gradient, a light upper edge and a dark outline."""
    import os
    f = pygame.font.Font(os.path.join(ui.FONT_DIR, "jersey25.ttf"), px)
    out = []
    for ch in word:
        m = f.render(ch, False, (255, 255, 255)).convert_alpha()
        w, h = m.get_size()
        g = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            k = max(0.0, min(1.0, (y - h * 0.2) / (h * 0.62)))
            k = 0.0 if k < 0.06 else k
            g.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, low)) + (255,), (0, y, w, 1))
        g.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        shape = pygame.mask.from_surface(m, 100)
        dark, light = shape.to_surface(setcolor=rim + (255,), unsetcolor=(0, 0, 0, 0)), shape.to_surface(setcolor=glow + (255,), unsetcolor=(0, 0, 0, 0))
        n = max(2, px // 22)
        s = pygame.Surface((w + n * 4, h + n * 5), pygame.SRCALPHA)
        for dx in range(-n, n + 1):
            for dy in range(-n, n + 3):
                if abs(dx) + abs(dy) <= n + 2:
                    s.blit(dark, (n * 2 + dx, n * 2 + dy))
        s.blit(light, (n * 2, n * 2 - max(1, n // 3)))
        s.blit(g, (n * 2, n * 2 + max(1, n // 3)))
        out.append((icons.quick(s), w))
    return out, f.get_height()


class Title(Scene):
    pause_clock = True

    def __init__(self, game, quick=False):
        super().__init__(game)
        from .. import story
        story.load_all()
        game.state = None
        game.overworld = None
        self.big, self.bh = _letters("Wildlings", 118, (255, 246, 190), (255, 150, 62))
        self.sub, self.sh = _letters("The Stolen Song", 44, (246, 240, 255), (186, 160, 255), (40, 26, 84))
        self.scene_i = random.randrange(len(SCENES)) if quick else 0
        self.scene_t = 0.0
        self.pic, self.old_pic = fx.backdrop(SCENES[self.scene_i]), None
        self.parade = []
        self.next = 0.2
        self.weather = fx.Weather("clear")
        self.slots = None
        self.i = 0
        self.mode = "slots" if quick else "press"
        self.heist = 9.0
        self.gone = False                    # has the thief taken the letter?
        self.fetch = 0                       # the empty place that waits for a file
        self.tip = random.choice(TIPS)
        if quick:
            self.look_up()
        game.music("title")

    # ---------------------------------------------------------------- slots
    def look_up(self):
        self.slots = [state.slot_meta(n) for n in state.SLOTS]
        last = max((s["saved"] for s in self.slots if s), default=0)
        self.i = next((i for i, s in enumerate(self.slots) if s and s["saved"] == last), 0)

    def key(self, e):
        if self.mode == "press":
            self.wake()
            return True
        return False

    def wake(self):
        if self.t < 0.3:
            return
        audio.init()
        self.game.music("title")
        self.sfx("ok")
        self.mode = "slots"
        self.look_up()
        if not store.available() and self.game.stack[-1] is self:
            self.game.push(ui.Dialogue(self.game, "This browser does not let the game store anything. You can play, but your adventure will not be kept. Usually it helps to leave *private browsing*."))

    def act(self, a):
        if self.mode == "press":
            self.wake()
            return
        if a in ("left", "right") and self.i < 3:
            self.i = (self.i + (1 if a == "right" else -1)) % 3
            self.sfx("move")
        elif a in ("left", "right"):
            self.i = 3 + (self.i - 3 + (1 if a == "right" else -1)) % 2
            self.sfx("move")
        elif a == "down" and self.i < 3:
            self.i = 3 + (self.i > 1)
            self.sfx("move")
        elif a == "up" and self.i >= 3:
            self.i = 0 if self.i == 3 else 2
            self.sfx("move")
        elif a == "a":
            self.choose(self.i)
        elif a == "menu":
            self.choose(3)

    wants_menu = True

    def tap(self, pos):
        if self.mode == "press":
            self.wake()
            return True
        return super().tap(pos)

    def choose(self, i):
        self.i = i
        if i == 3:
            from .menu import Options
            self.sfx("ok")
            self.game.push(Options(self.game))
        elif i == 4:
            self.sfx("ok")
            self.game.push(ui.Dialogue(self.game, ["*%s* was made with Python and pygame-ce. Every picture, every tune and every Wildling was made for this game." % TITLE,
                                                   "Lettering: *Jersey* by Sarah Cadigan-Fried (SIL Open Font License).", "Thank you for playing. Say hello to a Fluffin from me!"]))
        elif self.slots[i]:
            self.sfx("ok")
            m = self.slots[i]

            def done(k):
                if k == 0:
                    self.load(i + 1)
                elif k == 1:
                    self.copy(i)
                elif k == 2:
                    self.erase(i)
                elif k == 3:
                    store.keep("wildlings-%s-day%d.json" % ("".join(c for c in m["name"] if c.isalnum()), m["day"]), store.load("slot%d" % (i + 1)))
            free = any(s is None for s in self.slots)
            items = [("Continue", "save", True), ("Copy", "swap", free), ("Erase", "undo", True)] + [("Keep as a file", "bag", True)] * store.WEB
            self.game.push(ui.Menu(self.game, items, title=m["name"]), done)
        else:
            self.sfx("ok")

            def fresh(k):
                if k == 0:
                    NewGame(self.game, i + 1).begin()
                elif k == 1:
                    self.fetch = i + 1
                    store.ask_file()
            if store.WEB:
                self.game.push(ui.Menu(self.game, [("New adventure", "star", True), ("Fetch from a file", "bag", True)]), fresh)
            else:
                fresh(0)

    def arrived(self, raw):
        """The file the player picked for an empty place."""
        st = state.State.read(raw, self.fetch)
        problem = st.save() if st else "This file is not a saved adventure of Wildlings 3.0."
        if problem:
            self.game.push(ui.Dialogue(self.game, problem))
        else:
            self.look_up()
            self.i = self.fetch - 1
            self.sfx("item")
        self.fetch = 0

    def copy(self, i):
        j = next(k for k, s in enumerate(self.slots) if s is None)
        if not all(store.save(k % (j + 1), store.load(k % (i + 1))) for k in ("slot%d", "slot%d_meta")):
            state.erase(j + 1)
            self.game.push(ui.Dialogue(self.game, state.NO_ROOM))
            return
        self.look_up()
        self.i = j
        self.sfx("item")

    def erase(self, i):
        def sure(k):
            if k == 1:
                state.erase(i + 1)
                self.sfx("poof")
                self.look_up()
                self.i = i
        self.game.push(ui.Dialogue(self.game, "Really erase the adventure of *%s*? It cannot be brought back." % self.slots[i]["name"], choices=["No, keep it", "Erase it"], cancel=0), sure)

    def load(self, slot):
        st = state.State.load(slot)
        if not st:
            self.game.push(ui.Dialogue(self.game, "This adventure cannot be read."))
            return

        def go():
            from .overworld import start
            start(self.game, st)
        audio.stop_music()
        self.game.push(ui.Fade(self.game, go, "iris", 0.5))

    # ---------------------------------------------------------------- the parade
    def update(self, dt):
        super().update(dt)
        raw = store.fetched() if self.fetch else ""
        if raw:
            self.arrived(raw)
        self.scene_t += dt
        if self.scene_t > HOLD:
            self.scene_t = 0.0
            self.scene_i = (self.scene_i + 1) % len(SCENES)
            self.old_pic, self.pic = self.pic, fx.backdrop(SCENES[self.scene_i])
            self.weather = fx.Weather({"snow": "snow", "forest1": "clear"}.get(SCENES[self.scene_i], "clear"))
            self.tip = random.choice(TIPS)
        if self.scene_t > 1.4:
            self.old_pic = None
        self.weather.update(dt)
        self.next -= dt
        if self.next <= 0 and len(self.parade) < 6:
            self.next = random.uniform(1.5, 2.6)
            row = random.randrange(3)
            if random.random() < 0.16:
                self.parade.append([None, random.choice(("player", "tamsin", "orrin", "sailor", "girl", "boy", "dancer", "scout")), -70.0, row, random.uniform(92, 110), random.random() * 9])
            else:
                sp = random.choice([s for s in SPECIES if s not in LEGENDARY])
                self.parade.append([sp, random.random() < 0.06, -110.0, row, random.uniform(64, 120), random.random() * 9])
        for p in self.parade:
            p[2] += p[4] * dt
            p[5] += dt
        self.parade = [p for p in self.parade if p[2] < SCREEN_W + 120]
        self.heist -= dt
        if self.heist < -7.5:
            self.gone = not self.gone
            self.heist = 11.0

    def draw(self, surf):
        self.hot = []
        surf.blit(self.pic, (-20 + int(math.sin(self.t * 0.12) * 18), 0))
        if self.old_pic:
            self.old_pic.set_alpha(int(255 * (1 - self.scene_t / 1.4)))
            surf.blit(self.old_pic, (-20 + int(math.sin(self.t * 0.12) * 18), 0))
        slots = self.mode == "slots"
        for p in sorted(self.parade, key=lambda p: p[3]):
            y = 398 + p[3] * 52 if not slots else 330 + p[3] * 10
            if p[0] is None:
                k = 1.5
                s, dx, dy = people_gfx.walker(p[1], "right", "walk", p[5], phase=p[5] * 1.8 % 1)
                s2 = pygame.transform.scale(s, (int(s.get_width() * k), int(s.get_height() * k)))
                s2.set_colorkey(s.get_colorkey())
                fx.shadow(surf, int(p[2]), y, 20, 7, 70)
                surf.blit(s2, (p[2] + dx * k, y + dy * k))
            else:
                s, dx, dy = creature_gfx.mini(p[0], "walk", p[5], p[1], True)
                s2 = pygame.transform.scale(s, (s.get_width() * 3 // 2, s.get_height() * 3 // 2))
                s2.set_colorkey(s.get_colorkey())
                fx.shadow(surf, int(p[2]), y, 30, 9, 70)
                surf.blit(s2, (p[2] + dx * 1.5, y + dy * 1.5))
        self.weather.draw(surf)
        self.draw_logo(surf, 8 if slots else 46)
        if self.mode == "press":
            if self.t % 1.1 < 0.75:
                ui.panel(surf, (SCREEN_W // 2 - 190, 556, 380, 46), "glass", False)
                text(surf, "Press any key or tap", (SCREEN_W // 2, 563), "l", INK, "center", shadow=EDGE)
        else:
            self.draw_slots(surf)

    def draw_logo(self, surf, y):
        t = self.t
        w = sum(a[1] + 3 for a in self.big)
        x = (SCREEN_W - w) // 2
        for i, (s, lw) in enumerate(self.big):
            k = min(1.0, max(0.0, t * 2.2 - i * 0.14))
            k = 1 - (1 - k) ** 3
            surf.blit(s, (x - 10, y - int((1 - k) * 220) + int(math.sin(t * 1.9 + i * 0.7) * 5)))
            x += lw + 3
        # the second line, and somebody who cannot keep the fingers off it
        w = sum(a[1] + 1 for a in self.sub) + 0
        x0 = x = (SCREEN_W - w) // 2 + 40
        yy = y + 112
        k = min(1.0, max(0.0, (t - 1.5) * 1.6))
        if k <= 0:
            return
        h = self.heist
        steal = 6                             # the "o" in "Stolen"
        xs = []
        for i, (s, lw) in enumerate(self.sub):
            xs.append(x)
            x += lw + 1
        tx = xs[steal]
        run = -h * 150 - 60 if h < 0 else None
        px = x0 - 160 + run if run is not None else None
        there = px is not None and px > tx - 6
        for i, (s, lw) in enumerate(self.sub):
            if i == steal and (self.gone and not there or not self.gone and there):
                continue
            s.set_alpha(int(255 * k))
            surf.blit(s, (xs[i] - 4, yy + int(math.sin(t * 1.9 + i * 0.45) * 2)))
        if px is not None and px < SCREEN_W + 60:
            s, dx, dy = people_gfx.walker("rubato", "right", "run", t, phase=t * 2.9 % 1)
            fy = yy + 16
            if self.gone != there:            # carries the letter: on the way with it, or bringing it back
                o = self.sub[steal][0]
                o.set_alpha(255)
                surf.blit(o, (px - o.get_width() // 2, fy + dy - 26 + int(math.sin(t * 16) * 2)))
            surf.blit(s, (px + dx, fy + dy))
        badge = pygame.Rect(xs[-1] + self.sub[-1][1] + 14, yy + 12, 50, 30)
        if t > 2.4:
            ui.panel(surf, badge, "gold", False)
            text(surf, "3.0", (badge.centerx, badge.y + 1), "l", INK, "center", shadow=(120, 70, 20))

    def draw_slots(self, surf):
        for i in range(3):
            m = self.slots[i]
            r = pygame.Rect(24 + i * 308, 196 + 160, 296, 208)
            on = self.i == i
            ui.panel(surf, r, "pick" if on else "window")
            self.zone(r, lambda i=i: self.choose(i))
            if not m:
                icons.draw(surf, "star", (r.centerx - 24, r.y + 48), 48, not on)
                text(surf, "New adventure", (r.centerx, r.y + 108), "l", INK if on else DIM, "center", shadow=EDGE)
                continue
            f = face(m["look"], 58)
            surf.blit(f, (r.x + 10, r.y + 10))
            text(surf, m["name"], (r.x + 86, r.y + 8), "l", GOLD if on else INK, shadow=EDGE, max_w=196)
            text(surf, "Day %d,  %d:%02d h" % (m["day"], m["time"] // 3600, m["time"] // 60 % 60), (r.x + 86, r.y + 38), "s", DIM)
            icons.draw(surf, "flag", (r.x + 82, r.y + 58), 18)
            text(surf, place_of(m), (r.x + 104, r.y + 57), "s", INK, max_w=184)
            for k in range(8):
                icons.draw(surf, "chime" if k < m["chimes"] else "chime_off", (r.x + 12 + k * 26, r.y + 84), 24)
            text(surf, "%d : %d" % tuple(m["score"]), (r.right - 14, r.y + 87), "s", GOLD, "right")
            for k, (sp, lv, rare) in enumerate(m["team"][:6]):
                x, y = r.x + 8 + (k % 6) * 47, r.y + 116
                ic = creature_gfx.icon(sp, 44, rare)
                surf.blit(ic, (x, y))
                text(surf, str(lv), (x + 22, y + 44), "s", DIM, "center")
            icons.draw(surf, "dex", (r.x + 12, r.bottom - 28), 20)
            text(surf, "%d befriended" % m["caught"], (r.x + 36, r.bottom - 27), "s", DIM)
            text(surf, "%d %s" % (m["done"], "story" if m["done"] == 1 else "stories"), (r.right - 14, r.bottom - 27), "s", DIM, "right")
        ui.button(surf, self, pygame.Rect(24, 578, 176, 42), "Options", lambda: self.choose(3), on=self.i == 3, icon="gear")
        ui.button(surf, self, pygame.Rect(208, 578, 176, 42), "About", lambda: self.choose(4), on=self.i == 4, icon="heart")
        ui.panel(surf, (396, 578, 540, 42), "glass", False)
        ui.paragraph(surf, self.tip, (410, 589, 516), "s", INK)


def face(look, size):
    old = dict(people_gfx.player)
    people_gfx.set_player(**look)
    s = mapart.face("player", size, ring=(214, 212, 240))
    people_gfx.set_player(**old)
    return s


def place_of(m):
    z = m["place"]
    if z == "world":
        return "Lirien"
    if z in PLACES:
        return PLACES[z]["name"]
    if z in ZONES:
        return ZONES[z][0]
    if z.startswith("undersong"):
        return "The Undersong"
    if z in places.CAVES:
        return places.CAVES[z]["name"]
    p = z.split("/")[0]
    return PLACES[p]["name"] if p in PLACES else "Lirien"


class NewGame:
    """Look, name and difficulty of a new adventure."""

    def __init__(self, game, slot):
        self.game = game
        self.st = state.State("Kit")
        self.st.slot = slot

    def begin(self):
        from .looks import LookEditor
        self.game.push(LookEditor(self.game, self.st.look, "Who are you?", True), self.named)

    def named(self, look):
        if look is None:
            return
        from .entry import TextEntry
        self.game.push(TextEntry(self.game, "What is your name?", self.st.name, 10, False, ["Kit", "Robin", "Noa", "Mika", "Sam", "Lou"]), self.level)

    def level(self, name):
        if name is None:
            self.begin()
            return
        self.st.name = name
        self.game.push(Level(self.game, self.st), self.go)

    def go(self, r):
        if r is None:
            self.named(self.st.look)
            return
        st = self.st
        st.map, st.x, st.y, st.dir = "ferry", 12, 14, "up"
        st.clock = 21 * 60.0 + 20
        opt["seen_title"] = 1

        def start():
            from .overworld import start
            start(self.game, st, True)
        audio.stop_music()
        self.game.push(ui.Fade(self.game, start, "iris", 0.7, hold=0.3))


class Level(Scene):
    """How hard shall it be?"""
    opaque = False

    def __init__(self, game, st):
        super().__init__(game)
        self.st, self.i = st, 1

    def act(self, a):
        if a in ("up", "down"):
            self.i = (self.i + (1 if a == "down" else -1)) % 3
            self.sfx("move")
        elif a == "a":
            self.pick(self.i)
        elif a == "b":
            self.sfx("back")
            self.close(None)

    def pick(self, i):
        from .menu import LEVELS
        self.st.difficulty = LEVELS[i][0]
        self.sfx("ok")
        self.close(True)

    def draw(self, surf):
        from .menu import LEVELS
        self.hot = []
        ui.dim(surf, 120)
        q = ui.window(surf, pygame.Rect(170, 130, 620, 380), "How shall it be?", "shield", self)
        for i, (k, n, d) in enumerate(LEVELS):
            r = pygame.Rect(q.x, q.y + i * 82, q.w, 74)
            ui.panel(surf, r, "pick" if i == self.i else "row", False)
            icons.draw(surf, ("heart", "star", "crown")[i], (r.x + 14, r.y + 18), 38)
            text(surf, n, (r.x + 68, r.y + 8), "l", GOLD if i == self.i else INK, shadow=EDGE)
            ui.paragraph(surf, d, (r.x + 68, r.y + 40, r.w - 80), "s", INK if i == self.i else DIM)
            self.zone(r, lambda i=i: self.pick(i))
        text(surf, "You can change this at any time.", (q.x + 2, q.bottom - 22), "s", OFF)
        ui.hints(surf, self, [("a", "Choose"), ("b", "Back")], q.right, q.bottom - 26, "right")
