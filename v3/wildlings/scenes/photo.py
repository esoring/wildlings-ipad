"""Taking pictures of Wildlings, and the album they end up in."""
import math

import pygame

from .. import audio, clock, creature_gfx, fx, people_gfx, settings, touch, ui
from ..actors import Critter, Partner
from ..places import zone_name
from ..settings import DIRS, SCREEN_H, SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

FRAME = (380, 252)
WORDS = [(95, "*Perfect!* One can almost hear it breathe."), (80, "*Wonderfully sharp!* Flint will be jealous."), (60, "A good picture."), (35, "A little crooked, but alive."), (0, "Is that a Wildling or a thumb?")]
MOST = 150                  # pictures in the album; the poorest makes room


def rate(off, tiles, still, lively, group):
    """0..100: off 0 (middle) to 1 (edge), distance in tiles, seconds of keeping still, a good moment, others in the picture."""
    q = 44 * (1 - off) + 24 * min(1, still / 1.3) + max(0, 16 - 3 * max(0, tiles - 2)) + (11 if lively else 4) + 5 * min(1, group)
    return int(max(0, min(100, q)))


def keep(st, p):
    st.photos.append(p)
    if len(st.photos) > MOST:
        seen = {}
        for q in st.photos:
            seen[q[0]] = seen.get(q[0], 0) + 1
        st.photos.remove(min((q for q in st.photos if seen[q[0]] > 1 and q is not p), key=lambda q: q[3], default=st.photos[0]))


class PhotoMode(Scene):
    opaque = False
    bare = True                    # the world without signs and maps

    def __init__(self, game):
        super().__init__(game)
        self.ow, self.st = game.overworld, game.state
        gx, gy = self.ow.player.pixel()
        cx, cy = self.ow.view_at
        dx, dy = DIRS[self.ow.player.dir]
        self.x, self.y = gx - cx + dx * 110, gy - cy - 20 + dy * 100
        self.still = 0.0
        self.whistled = 0.0
        self.flash = 0.0
        self.shot = None                 # (picture, entry, words)
        self.clamp()

    def clamp(self):
        w, h = FRAME
        self.x = max(w / 2 + 8, min(SCREEN_W - w / 2 - 8, self.x))
        self.y = max(h / 2 + 8, min(SCREEN_H - h / 2 - 60, self.y))

    # ------------------------------------------------------------ who is in the picture
    def subjects(self):
        """[(how far from the middle 0..1, actor)], the best one first."""
        cx, cy = self.ow.view_at
        out = []
        for q in self.ow.everybody():
            if q.hidden or not isinstance(q, (Critter, Partner)):
                continue
            gx, gy = q.pixel()
            dx, dy = (gx - cx - self.x) / (FRAME[0] / 2), (gy - cy - 22 - self.y) / (FRAME[1] / 2)
            if abs(dx) < 0.92 and abs(dy) < 0.86:
                out.append((min(1.0, math.hypot(dx, dy)), q))
        out.sort(key=lambda e: (isinstance(e[1], Partner), e[0]))
        return out

    def act(self, a):
        if self.shot:
            if self.t_shot > 0.5 and a in ("a", "b"):
                p = self.shot[1]
                if p and a == "a":
                    if all(q[0] != p[0] for q in self.st.photos):
                        self.ow.add_rep("scholars", 1)
                    keep(self.st, p)
                    self.sfx("item")
                elif p:
                    self.sfx("back")
                self.shot = None
        elif a == "a":
            self.click()
        elif a == "l" and self.whistled <= 0:
            self.whistled = 4.0
            self.sfx("whistle")
            for _, q in self.subjects():
                q.asleep = False
                q.happy, q.hop = 1.6, 0.34
                q.show("note", 1.4)
        elif a == "r":
            self.sfx("page")
            self.game.push(Album(self.game))
        elif a in ("b", "menu"):
            self.sfx("back")
            self.close()

    def click(self):
        ow = self.ow
        self.sfx("shutter")
        self.flash = 1.0
        s = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
        ow.draw(s)
        r = pygame.Rect(0, 0, *FRAME)
        r.center = (int(self.x), int(self.y))
        pic = s.subsurface(r).copy()
        found = self.subjects()
        entry, words = None, "A beautiful landscape. But without a *Wildling* it doesn't go into the album."
        if found:
            off, q = found[0]
            c = getattr(q, "c", None)
            sp, rare = (c.species, c.rare) if c else (q.species, q.rare)
            p = ow.player
            tiles = max(abs(q.x - p.x), abs(q.y - p.y))
            lively = getattr(q, "happy", 0) > 0 or getattr(q, "asleep", False) or q.hop > 0 or q.emote
            n = rate(off, tiles, self.still, lively, len(found) - 1)
            a = ow.area
            entry = [sp, clock.day_number(self.st.clock), ow.zone, n, bool(rare), self.st.phase, ow.weather, a.backdrop(p.x, p.y, ow.seasons)]
            words = next(w for k, w in WORDS if n >= k)
            self.st.see(sp, rare)
            audio.cry(sp)
        self.shot, self.t_shot = (pic, entry, words), 0.0

    # ------------------------------------------------------------ time and picture
    def update(self, dt):
        super().update(dt)
        self.flash = max(0.0, self.flash - dt * 3)
        self.whistled = max(0.0, self.whistled - dt)
        if self.shot:
            self.t_shot += dt
            return
        dx, dy = touch.held("right") - touch.held("left"), touch.held("down") - touch.held("up")
        self.still = 0.0 if dx or dy else self.still + dt
        self.x += dx * 330 * dt
        self.y += dy * 330 * dt
        self.clamp()

    def drag_px(self, d):
        if not self.shot:
            self.x += d[0]
            self.y += d[1]
            self.still = 0.0
            self.clamp()

    def draw(self, surf):
        self.hot = []
        w, h = FRAME
        r = pygame.Rect(0, 0, w, h)
        r.center = (int(self.x), int(self.y))
        for q in ((0, 0, SCREEN_W, r.y), (0, r.bottom, SCREEN_W, SCREEN_H - r.bottom), (0, r.y, r.x, h), (r.right, r.y, SCREEN_W - r.right, h)):
            surf.fill((92, 92, 110), q, special_flags=pygame.BLEND_RGB_MULT)
        sharp = min(1.0, self.still / 1.3)
        col = GOLD if sharp >= 1 else INK
        for x, y, a, b in ((r.x, r.y, 1, 1), (r.right, r.y, -1, 1), (r.x, r.bottom, 1, -1), (r.right, r.bottom, -1, -1)):
            pygame.draw.lines(surf, EDGE, False, [(x, y + b * 34), (x, y), (x + a * 34, y)], 7)
            pygame.draw.lines(surf, col, False, [(x, y + b * 33), (x, y), (x + a * 33, y)], 3)
        pygame.draw.circle(surf, col, r.center, int(46 - 26 * sharp), 2)
        if self.flash > 0 and settings.opt["flashes"]:
            surf.fill((int(200 * self.flash),) * 3, special_flags=pygame.BLEND_RGB_ADD)
        if self.shot:
            self.zone((0, 0, SCREEN_W, SCREEN_H), lambda: self.act("a"))
            self.draw_print(surf)
            return
        found = self.subjects()
        b = pygame.Rect(90, 588, 780, 42)
        ui.panel(surf, b, "window")
        name = found[0][1] if found else None
        if name:
            text(surf, name.c.species if getattr(name, "c", None) else name.species, (b.x + 16, b.y + 7), "l", GOLD, shadow=EDGE)
        ui.hints(surf, self, [("a", "Click!"), ("l", "Whistle"), ("r", "Album"), ("b", "Put away")], b.right - 14, b.y + 9, "right")

    def draw_print(self, surf):
        pic, p, words = self.shot
        k = min(1.0, self.t_shot * 4)
        r = pygame.Rect(0, 0, FRAME[0] + 28, FRAME[1] + 110)
        r.midtop = (SCREEN_W // 2, int(110 - (1 - k) * 60))
        pygame.draw.rect(surf, EDGE, r.inflate(6, 6))
        pygame.draw.rect(surf, (250, 246, 236), r)
        surf.blit(pic, (r.x + 14, r.y + 14))
        dark = (60, 50, 70)
        y = r.y + FRAME[1] + 24
        if p:
            text(surf, p[0], (r.x + 16, y), "l", dark, shadow=None)
            ui.stars(surf, stars_of(p[3]), r.right - 108, y + 6)
            text(surf, "%d / 100" % p[3], (r.right - 120, y + 4), "s", dark, "right", shadow=None)
        ui.paragraph(surf, words, (r.x + 16, y + (32 if p else 4), r.w - 32), "s", dark, (170, 90, 30))
        b = pygame.Rect(300, 588, 360, 42)
        ui.panel(surf, b, "window")
        ui.hints(surf, self, [("a", "Into the album"), ("b", "Throw away")] if p else [("a", "All right")], b.centerx, b.y + 9, "center")


def stars_of(q):
    return 5 if q >= 95 else 4 if q >= 80 else 3 if q >= 60 else 2 if q >= 35 else 1


class Album(Scene):
    """Six pictures on every page, the newest first."""

    def __init__(self, game):
        super().__init__(game)
        self.st = game.state
        self.page = 0
        self.made = {}

    @property
    def pages(self):
        return max(1, (len(self.st.photos) + 5) // 6)

    def act(self, a):
        if a in ("left", "right", "l", "r", "up", "down"):
            self.page = (self.page + (1 if a in ("right", "r", "down") else -1)) % self.pages
            self.made = {}
            self.sfx("page")
        elif a in ("b", "a", "menu"):
            self.sfx("back")
            self.close()

    def picture(self, i, p):
        if i not in self.made:
            s = pygame.transform.smoothscale(fx.backdrop(p[7]), (262, 168))
            if p[5] == "night":
                fx.tint(s, (110, 116, 180))
            f, dx, dy = creature_gfx.frame(p[0], "idle", 0, p[4], i % 2 == 0, None, 0.72)
            fx.shadow(s, 131, 146, 40, 10, 70)
            s.blit(f, (131 + dx, 148 + dy))
            self.made[i] = s
        return self.made[i]

    def draw(self, surf):
        self.hot = []
        surf.fill((58, 44, 48))
        r = ui.window(surf, pygame.Rect(14, 12, 932, 616), "Album  (%d species)" % len({p[0] for p in self.st.photos}), "camera", self)
        if not self.st.photos:
            surf.blit(people_gfx.portrait("photographer", "happy"), (r.x + 60, r.y + 120))
            ui.paragraph(surf, "The first page is always the hardest one. Go out and *click*!", (r.x + 330, r.y + 180, 460), "l")
        new = self.st.photos[::-1][self.page * 6:self.page * 6 + 6]
        for i, p in enumerate(new):
            q = pygame.Rect(r.x + 10 + i % 3 * 300, r.y + 4 + i // 3 * 246, 278, 232)
            pygame.draw.rect(surf, EDGE, q.move(3, 3))
            pygame.draw.rect(surf, (252, 248, 240), q)
            surf.blit(self.picture(i, p), (q.x + 8, q.y + 8))
            text(surf, p[0], (q.x + 10, q.y + 180), "s", (60, 50, 70), shadow=None)
            ui.stars(surf, stars_of(p[3]), q.right - 100, q.y + 182)
            text(surf, "Day %d, %s" % (p[1], zone_name(p[2])), (q.x + 10, q.y + 204), "s", (140, 124, 120), shadow=None, max_w=q.w - 20)
        text(surf, "Page %d of %d" % (self.page + 1, self.pages), (r.x + 8, r.bottom - 22), "s", DIM)
        ui.hints(surf, self, [("left", ""), ("right", "Turn the page"), ("b", "Back")], r.right, r.bottom - 26, "right")

