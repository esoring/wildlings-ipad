"""The player's own house in Meadowsong: furnishing it, and what grows and strolls about in it."""
import functools
import random

import pygame

from .. import clock, icons, land, ui
from ..actors import Critter, Prop
from ..data.home import FURNITURE, RUG, RUGS, START, TROPHIES
from ..settings import TILE
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

HOME = "meadowsong/homestead"
# all numbers are tiles of the map: the room begins at 8, 2
FLOOR = pygame.Rect(9, 4, 14, 9)            # free tiles inside the walls
WALL = 3                                    # row of the things on the wall
DOOR = (16, 12)
PLAN = (19, 12)                             # the easel with the plan of the house
KEEP = {(15, 12), DOOR, (17, 12), (16, 11), PLAN}        # the way in stays free
WINDOWS = {11, 15, 16, 20}
_rugs = {}


def items(st):
    if "items" not in st.home:
        st.home["items"] = [list(i) for i in START]
        for k, _, _ in START:
            st.furniture[k] = st.furniture.get(k, 0) + 1
    return st.home["items"]


def owned(st):
    out = dict(st.furniture)
    for t in st.trophies:
        if t in TROPHIES:
            out[TROPHIES[t]] = max(1, out.get(TROPHIES[t], 0))
    return out


def in_chest(st):
    """[(key, how many)] that are not standing anywhere."""
    out = []
    own, put = owned(st), [i[0] for i in items(st)]
    for k in FURNITURE:
        n = own.get(k, 0) - put.count(k)
        if n > 0:
            out.append((k, n))
    return out


def size(key):
    if key in RUGS:
        return RUG
    i = land.things.info(key)
    return (i[9].get("w", 1) if i else 1), 1


def tiles(key, x, y):
    w, h = size(key)
    return [(x + i, y - j) for i in range(w) for j in range(h)]


def rug(key):
    if key not in _rugs:
        a, b = RUGS[key]
        w, h = RUG[0] * TILE - 8, RUG[1] * TILE - 12
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        dark = tuple(int(c * 0.72) for c in a)
        s.fill(b, (0, 0, w, h))
        for y in range(2, h, 6):
            s.fill((0, 0, 0, 0), (0, y, 4, 3))
            s.fill((0, 0, 0, 0), (w - 4, y, 4, 3))
        s.fill(dark, (4, 0, w - 8, h))
        s.fill(a, (8, 4, w - 16, h - 8))
        pygame.draw.rect(s, b, (14, 10, w - 28, h - 20), 2)
        for i in range(3):
            cx, cy = w // 2 + (i - 1) * 32, h // 2
            for r, c in ((14, b), (10, dark), (5, b)):
                pygame.draw.polygon(s, c, [(cx - r, cy), (cx, cy - r), (cx + r, cy), (cx, cy + r)])
        _rugs[key] = icons.quick(s)
    return _rugs[key]


# ---------------------------------------------------------------- the house itself
def dress(ow):
    """Puts everything where it belongs when the player comes in."""
    st = ow.state
    if not st.has("homestead"):
        return
    place(ow)
    for i, c in enumerate(c for c in st.party[1:] if not c.fainted):
        if i > 2:
            break
        x, y = random.randint(10, 21), random.randint(8, 11)
        if (x, y) not in ow.prop_tiles and (x, y) not in KEEP:
            ow.extras["pet%d" % i] = Critter(x, y, c.species, c.rare, 3, "pet%d" % i, c.name)


def place(ow):
    st = ow.state
    for k in [k for k in ow.props if k.startswith("home:")]:
        del ow.props[k]
    for i, (key, x, y) in enumerate(items(st)):
        if key in RUGS:
            continue
        f = FURNITURE[key]
        p = Prop(key, x, y, not f.get("wall"), "home:%d" % i, f["desc"])
        if key == "planter:0":
            g = st.garden.get("pot:%d,%d" % (x, y))
            if g:
                p.key = "berry:%d" % g[0] if ripe(st, g) else "fern:1"
        ow.props[p.id] = p
    ow.props["home:plan"] = Prop("easel:3", PLAN[0], PLAN[1], True, "home:plan")
    ow.occupied()


def draw_rugs(ow, surf, cx, cy):
    for key, x, y in items(ow.state):
        if key in RUGS:
            surf.blit(rug(key), (x * TILE + 4 - cx, (y + 1 - RUG[1]) * TILE + 6 - cy))


def ripe(st, g):
    return clock.day_number(st.clock) >= g[1] + 2


def use(ow, k, key, at):
    """The plan of the house and the planters. True if handled."""
    st = ow.state
    if tuple(at) == PLAN:
        ow.sfx("menu")
        ow.game.push(HomeEdit(ow.game, ow))
        return True
    spot = "pot:%d,%d" % tuple(at)
    if key != "planter:0" and spot not in st.garden:
        return False
    from ..living import BERRIES
    g = st.garden.get(spot)
    if g and ripe(st, g):
        n = 4
        del st.garden[spot]
        st.add_item(BERRIES[g[0]], n)
        st.bump("berries", n)
        ow.sfx("item")
        ow.player.show(BERRIES[g[0]], 1.2)
        ow.game.toast("%s x%d" % (BERRIES[g[0]], n), "Home-grown!", BERRIES[g[0]], "window", None)
    elif g:
        ow.say_quick("A small green shoot. %s" % ("Tomorrow it will be ready." if clock.day_number(st.clock) == g[1] + 1 else "In two days it will carry four %s." % BERRIES[g[0]]))
    else:
        have = [b for b in BERRIES if st.count(b)]
        if not have:
            ow.say_quick("Good dark earth. A berry would like it here: %s." % ", ".join(BERRIES))
            return True

        def plant(i):
            if i is not None and i < len(have):
                st.use_item(have[i])
                st.garden[spot] = [BERRIES.index(have[i]), clock.day_number(st.clock)]
                ow.sfx("dig")
                place(ow)
        ow.game.push(ui.Menu(ow.game, [(b, b, True) for b in have] + [("Nothing", None, True)], None, "What would you like to plant?"), plant)
        return True
    place(ow)
    return True


class Chest(Scene):
    """Everything one owns and has not put up yet -> on_close(key or None)."""
    opaque = False

    def __init__(self, game):
        super().__init__(game)
        self.r = pygame.Rect(120, 50, 720, 540)
        self.list = ui.List(in_chest(game.state), (self.r.x + 18, self.r.y + 66, 400, 420), 46, self.row, lambda it: self.close(it[0]), gap=4)

    def row(self, surf, r, it, on):
        ui.panel(surf, r, "pick" if on else "box", False)
        surf.blit(thumb(it[0], 38), (r.x + 8, r.y + 4))
        text(surf, FURNITURE[it[0]]["name"], (r.x + 54, r.y + 10), "l", INK, shadow=EDGE if on else None, max_w=r.w - 120)
        text(surf, "x%d" % it[1], (r.right - 12, r.y + 10), "l", DIM, "right")

    def act(self, a):
        if self.list.move(a):
            return
        if a == "a" and self.list.item:
            self.sfx("ok")
            self.close(self.list.item[0])
        elif a in ("b", "r"):
            self.sfx("back")
            self.close(None)

    def drag_by(self, rows):
        self.list.drag(rows)

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 110)
        r = ui.window(surf, self.r, "What would you like to put up?", "home", self)
        self.list.draw(surf, self)
        q = pygame.Rect(self.r.x + 436, r.y + 4, 264, 420)
        ui.panel(surf, q, "box", False)
        if not self.list.items:
            ui.paragraph(surf, "The chest is empty. You can build furniture at any *workbench*, and people whom you help sometimes have something for you.", (q.x + 16, q.y + 16, q.w - 32), "l", DIM)
        else:
            k = self.list.item[0]
            s = picture(k)
            top = max(150, s.get_height() + 20)
            surf.blit(s, (q.centerx - s.get_width() // 2, q.y + top // 2 - s.get_height() // 2 + 8))
            y = ui.paragraph(surf, FURNITURE[k]["name"], (q.x + 16, q.y + top + 14, q.w - 32), "l", GOLD) + 6
            ui.paragraph(surf, FURNITURE[k]["desc"], (q.x + 16, y, q.w - 32), "s", INK)
        ui.hints(surf, self, [("a", "Take it out"), ("b", "Back")], r.right, r.bottom - 22, "right")


def picture(key):
    """A piece of furniture as a plain picture."""
    if key in RUGS:
        return rug(key)
    if key[:5] == "show:":
        s = pygame.Surface((64, 96), pygame.SRCALPHA)
        p = land.things.get("pedestal:0", 0, False, 0)[0]
        s.blit(p, (32 - p.get_width() // 2, 96 - p.get_height()))
        icons.draw(s, key[5:], (12, 4), 40)
        return s
    return land.things.get(key, 0, False, 0)[0]


@functools.lru_cache(200)
def thumb(key, size, grey=False):
    """The same as a small square picture for lists."""
    s = picture(key).copy()
    if s.get_bitsize() == 8:
        s.set_palette_at(0, (44, 34, 40))        # the see-through colour would shine through the edges
        s.set_colorkey(0)
    s = s.convert_alpha()
    k = min(1.0, size / max(s.get_size()))
    s = pygame.transform.smoothscale(s, (max(1, round(s.get_width() * k)), max(1, round(s.get_height() * k))))
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.blit(s, s.get_rect(center=(size // 2, size // 2)))
    return icons.quick(pygame.transform.grayscale(out) if grey else out)


class HomeEdit(Scene):
    """Moving furniture: a cursor on the floor of the house."""
    opaque = False

    def __init__(self, game, ow):
        super().__init__(game)
        self.ow, self.st = ow, game.state
        self.x, self.y = FLOOR.center
        self.held = None               # key of the piece in our hands
        self.was = None                # where it came from, so that "back" can return it
        self.folk = [ow.player, ow.partner, ow.friend] + list(ow.extras.values())
        self.hid = [a for a in self.folk if a and not a.hidden]
        for a in self.hid:
            a.hidden = True

    # ------------------------------------------------------------ rules
    def fits(self, key, x, y):
        wall = FURNITURE[key].get("wall")
        ts = tiles(key, x, y)
        if wall:
            busy = {t for k, a, b in items(self.st) if FURNITURE[k].get("wall") for t in tiles(k, a, b)}
            return all(b == WALL and FLOOR.left <= a < FLOOR.right and a not in WINDOWS and (a, b) not in busy for a, b in ts)
        if not all(FLOOR.collidepoint(t) for t in ts):
            return False
        if key in RUGS:
            return not any(k in RUGS and set(ts) & set(tiles(k, a, b)) for k, a, b in items(self.st))
        busy = {t for k, a, b in items(self.st) if k not in RUGS and not FURNITURE[k].get("wall") for t in tiles(k, a, b)}
        return not any(t in busy or t in KEEP for t in ts)

    def at_cursor(self):
        """The piece under the cursor; rugs lie below everything else."""
        found = [it for it in items(self.st) if (self.x, self.y) in tiles(*it)]
        return next((it for it in found if it[0] not in RUGS), found[0] if found else None)

    # ------------------------------------------------------------ input
    def act(self, a):
        d = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(a)
        if d:
            self.x = max(FLOOR.left, min(FLOOR.right - 1, self.x + d[0]))
            self.y = max(WALL, min(FLOOR.bottom - 1, self.y + d[1]))
        elif a == "a":
            self.grab() if not self.held else self.drop()
        elif a == "r":
            self.stow() if self.held else self.open()
        elif a == "b" and self.held:
            if self.was:
                items(self.st).append(self.was)
            self.held = self.was = None
            self.sfx("back")
            place(self.ow)
        elif a in ("b", "menu"):
            self.done()

    def tap(self, pos):
        if super().tap(pos):
            return True
        cx, cy = self.ow.view_at
        x, y = int((pos[0] + cx) // TILE), int((pos[1] + cy) // TILE)
        if FLOOR.left <= x < FLOOR.right and WALL <= y < FLOOR.bottom:
            self.x, self.y = x, y
            self.act("a")
        return True

    def grab(self):
        it = self.at_cursor()
        if not it:
            self.open()
            return
        items(self.st).remove(it)
        spot = "pot:%d,%d" % (it[1], it[2])
        self.st.garden.pop(spot, None)
        self.held, self.was = it[0], it
        self.x, self.y = it[1], it[2]
        self.sfx("jump")
        place(self.ow)

    def drop(self):
        if not self.fits(self.held, self.x, self.y):
            self.sfx("no")
            return
        items(self.st).append([self.held, self.x, self.y])
        self.held = self.was = None
        self.sfx("chest")
        place(self.ow)

    def stow(self):
        """Back into the chest."""
        self.held = self.was = None
        self.sfx("item")

    def open(self):
        def got(k):
            if k:
                self.held, self.was = k, None
                self.y = WALL if FURNITURE[k].get("wall") else max(FLOOR.top, self.y)
        self.sfx("menu")
        self.game.push(Chest(self.game), got)

    def done(self):
        for a in self.hid:
            a.hidden = False
        ow = self.ow
        ow.player.put(*DOOR, "up")
        ow.new_leader()
        ow.new_friend()
        for k in [k for k in ow.extras if k.startswith("pet")]:
            if (ow.extras[k].x, ow.extras[k].y) in ow.prop_tiles:
                del ow.extras[k]
        ow.occupied()
        self.sfx("back")
        ow.autosave()
        self.close()

    # ------------------------------------------------------------ drawing
    def draw(self, surf):
        self.hot = []
        cx, cy = self.ow.view_at
        key = self.held
        it = None if key else self.at_cursor()
        ts = tiles(key, self.x, self.y) if key else tiles(*it) if it else [(self.x, self.y)]
        ok = self.fits(key, self.x, self.y) if key else True
        x, y = min(t[0] for t in ts), min(t[1] for t in ts)
        w, h = size(key or it[0]) if key or it else (1, 1)
        pygame.draw.rect(surf, (120, 230, 140) if key and ok else (240, 110, 100) if key else GOLD, (x * TILE - cx, y * TILE - cy, w * TILE, h * TILE), 3)
        if key:
            s = picture(key)
            i = land.things.info(key)
            if key in RUGS:
                pos = (self.x * TILE + 4 - cx, (self.y + 1 - RUG[1]) * TILE + 6 - cy)
            elif i:
                pos = (self.x * TILE + i[4] - cx, (self.y + 1) * TILE + i[5] - cy)
            else:
                pos = (self.x * TILE + 16 - s.get_width() // 2 - cx, (self.y + 1) * TILE - s.get_height() - cy)
            surf.blit(s, (pos[0], pos[1] - 6 - int(abs((self.t * 2) % 2 - 1) * 5)))
        name = FURNITURE[key or it[0]]["name"] if key or it else "Your home: %d pieces" % len(items(self.st))
        b = pygame.Rect(120, 548, 720, 78)
        ui.panel(surf, b, "window")
        text(surf, name, (b.x + 18, b.y + 9), "l", GOLD if key or it else INK, shadow=EDGE, max_w=480)
        if key:
            acts = [("a", "Put down"), ("r", "Into the chest"), ("b", "Put back")]
        else:
            acts = [("a", "Pick up" if it else "Put up"), ("r", "Chest"), ("b", "Done")]
        ui.hints(surf, self, acts, b.x + 18, b.y + 44)


__all__ = ["HOME", "Chest", "HomeEdit", "dress", "draw_rugs", "use"]
