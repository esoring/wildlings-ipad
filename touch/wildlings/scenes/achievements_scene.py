"""Achievements page: every goal with its medal, progress and reward."""
import pygame

from .. import touch
from ..data.achievements import ACHIEVEMENTS, CATEGORIES, TIER_NAMES, TIER_COLORS, progress, reward_text, revealed
from ..settings import SCREEN_W, TEXT, CANCEL_KEYS, UP_KEYS, DOWN_KEYS, LEFT_KEYS, RIGHT_KEYS
from ..ui import Scene, panel, text, font, is_key, medal
from .menus import draw_bg


def _fit(msg, size, width, bold=False):
    f = font(size, bold)
    if f.size(msg)[0] <= width:
        return msg
    while msg and f.size(msg + "...")[0] > width:
        msg = msg[:-1]
    return msg + "..."


class AchievementsScene(Scene):
    ROW = 84
    VISIBLE = 5

    def __init__(self, game):
        super().__init__(game)
        self.tabs = ["All"] + CATEGORIES
        self.tab = 0
        self.sel = 0
        self.scroll = 0

    def items(self):
        cat = self.tabs[self.tab]
        st = self.game.state
        lst = [a for a in ACHIEVEMENTS if cat == "All" or a["cat"] == cat]
        # unlocked first within each tab keeps it readable; the rest by how close they are
        done = [a for a in lst if a["id"] in st.achievements]
        todo = [a for a in lst if a["id"] not in st.achievements]
        todo.sort(key=lambda a: -(progress(a, st)[0] / max(1, progress(a, st)[1])) if revealed(a, st) else 1)
        return done + todo

    def handle(self, event):
        n = len(self.items())
        if is_key(event, CANCEL_KEYS):
            self.close()
        elif is_key(event, LEFT_KEYS) or is_key(event, RIGHT_KEYS):
            self.tab = (self.tab + (1 if is_key(event, RIGHT_KEYS) else -1)) % len(self.tabs)
            self.sel = self.scroll = 0
            self.game.sfx("move")
        elif is_key(event, UP_KEYS) and n:
            self.sel = (self.sel - 1) % n
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS) and n:
            self.sel = (self.sel + 1) % n
            self.game.sfx("move")
        if self.sel < self.scroll:
            self.scroll = self.sel
        elif self.sel >= self.scroll + self.VISIBLE:
            self.scroll = self.sel - self.VISIBLE + 1

    drag_step = ROW

    def tab_rects(self):
        st = self.game.state
        out, x = [], 20
        for name in self.tabs:
            lst = [a for a in ACHIEVEMENTS if name == "All" or a["cat"] == name]
            n_got = len([a for a in lst if a["id"] in st.achievements])
            label = "%s %d/%d" % (name, n_got, len(lst))
            w = font(20, True).size(label)[0] + 26
            out.append((label, pygame.Rect(x, 80, w, 34)))
            x += w + 8
        return out

    def tap(self, pos):
        """Tap a category tab, or an achievement to mark it."""
        for i, (label, r) in enumerate(self.tab_rects()):
            if touch.hit(r, pos, 4):
                if i != self.tab:
                    self.tab = i
                    self.sel = self.scroll = 0
                    self.game.sfx("move")
                return
        n = len(self.items())
        for k in range(min(self.VISIBLE, n - self.scroll)):
            if touch.hit((30, 122 + 12 + k * self.ROW, SCREEN_W - 74, self.ROW - 6), pos):
                self.sel = self.scroll + k
                self.game.sfx("move")
                return

    def drag_by(self, rows):
        n = len(self.items())
        if n > self.VISIBLE:
            self.scroll = max(0, min(n - self.VISIBLE, self.scroll + rows))
            self.sel = max(self.scroll, min(self.scroll + self.VISIBLE - 1, self.sel))

    def draw(self, surf):
        st = self.game.state
        draw_bg(surf, self.t, "Achievements")
        got = len(st.achievements)
        r = pygame.Rect(SCREEN_W - 300, 14, 280, 54)
        panel(surf, r, fill=(44, 52, 74))
        text(surf, "%d / %d unlocked" % (got, len(ACHIEVEMENTS)), (r.centerx, r.centery), 28, (255, 236, 190),
             center=True, bold=True)
        # tabs
        for i, (label, tr) in enumerate(self.tab_rects()):
            on = i == self.tab
            pygame.draw.rect(surf, (250, 246, 236) if on else (78, 88, 124), tr, border_radius=8)
            text(surf, label, tr.center, 20, TEXT if on else (220, 226, 244), center=True, bold=True)
        lr = pygame.Rect(20, 122, SCREEN_W - 40, self.ROW * self.VISIBLE + 24)
        panel(surf, lr)
        items = self.items()
        for k, a in enumerate(items[self.scroll:self.scroll + self.VISIBLE]):
            i = self.scroll + k
            y = lr.y + 12 + k * self.ROW
            unlocked = a["id"] in st.achievements
            show = revealed(a, st)
            row = pygame.Rect(lr.x + 10, y, lr.w - 34, self.ROW - 6)
            if i == self.sel:
                pygame.draw.rect(surf, (255, 236, 200), row, border_radius=10)
                pygame.draw.rect(surf, (232, 92, 72), row, 2, border_radius=10)
            elif unlocked:
                pygame.draw.rect(surf, (246, 242, 226), row, border_radius=10)
            medal(surf, row.x + 40, row.y + 42, a["tier"], 22, locked=not unlocked)
            name = a["name"] if show else "???"
            desc = a["desc"] if show else "Keep playing the story to reveal this achievement."
            text(surf, name, (row.x + 80, row.y + 6), 26, TEXT if unlocked or show else (130, 130, 150), bold=True)
            tcol = TIER_COLORS[a["tier"]]
            text(surf, TIER_NAMES[a["tier"]], (row.x + 86 + font(26, True).size(name)[0], row.y + 10), 18,
                 tuple(max(0, c - 50) for c in tcol), bold=True)
            text(surf, _fit(desc, 20, row.w - 380), (row.x + 80, row.y + 34), 20, (80, 84, 108))
            rew = ("Reward: " + reward_text(a)) if show else "Reward: ???"
            text(surf, _fit(rew, 18, row.w - 380), (row.x + 80, row.y + 56), 18,
                 (60, 140, 80) if unlocked else (120, 120, 140))
            # progress
            px, pw = row.right - 270, 220
            if unlocked:
                pygame.draw.rect(surf, (90, 180, 100), (px, row.y + 28, pw, 22), border_radius=11)
                text(surf, "Unlocked!", (px + pw // 2, row.y + 39), 20, (255, 255, 255), center=True, bold=True)
            else:
                cur, goal = progress(a, st) if show else (0, 1)
                frac = cur / max(1, goal)
                pygame.draw.rect(surf, (214, 218, 232), (px, row.y + 28, pw, 22), border_radius=11)
                if frac > 0:
                    pygame.draw.rect(surf, (240, 170, 60), (px, row.y + 28, max(22, int(pw * frac)), 22),
                                     border_radius=11)
                label = ("%s / %s" % (format(cur, ","), format(goal, ","))) if show and goal > 1 else (
                    "Not yet" if show else "???")
                text(surf, label, (px + pw // 2, row.y + 39), 20, TEXT, center=True, bold=True)
        n = len(items)
        if n > self.VISIBLE:
            h = lr.h - 24
            bar = max(30, h * self.VISIBLE // n)
            y0 = lr.y + 12 + (h - bar) * self.scroll // max(1, n - self.VISIBLE)
            pygame.draw.rect(surf, (200, 204, 220), (lr.right - 18, lr.y + 12, 6, h), border_radius=3)
            pygame.draw.rect(surf, (120, 126, 160), (lr.right - 18, y0, 6, bar), border_radius=3)
        text(surf, "Tap a category, slide the list to scroll, B to close.   Rewards go straight to your Bag.",
             (SCREEN_W // 2, lr.bottom + 16), 20, (220, 226, 244), center=True)
