"""Typing a name or a search word, with keys or with fingers."""
import pygame

from .. import ui
from ..settings import SCREEN_W
from ..ui import DIM, EDGE, GOLD, INK, Scene, text

ROWS = ("ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZÄÖÜß", "0123456789", "-'. ")


class TextEntry(Scene):
    """on_close(text or None)."""
    opaque = False

    def __init__(self, game, title, value="", top=12, empty=False, suggestions=()):
        super().__init__(game)
        self.title, self.value, self.top, self.empty = title, value, top, empty
        self.suggestions = list(suggestions)
        self.x = self.y = 0
        self.wiped = -9.0           # when Backspace was pressed last
        self.typed = False          # letters come from the keyboard: the arrow grid steps back
        self.r = pygame.Rect(150, 70, 660, 500)

    def keys(self):
        rows = [list(r) for r in ROWS]
        rows[4] += ["abc" if not self.lower else "ABC", "Delete", "Done"]
        return rows

    @property
    def lower(self):
        return bool(self.value) and not self.value.endswith((" ", "-", ".")) if not hasattr(self, "_case") else self._case

    def put(self, ch):
        if len(self.value) < self.top:
            self.value += ch.lower() if self.lower and ch != "ß" else ch
            self.sfx("blip")
        else:
            self.sfx("no")

    def press(self, k):
        if k == "Delete":
            self.value = self.value[:-1]
            self.sfx("back")
        elif k == "Done":
            self.finish()
        elif k in ("abc", "ABC"):
            self._case = not self.lower
            self.sfx("move")
        else:
            self.put(k)

    def finish(self):
        v = self.value.strip()
        if v or self.empty:
            self.sfx("ok")
            self.close(v)
        else:
            self.sfx("no")

    def key(self, e):
        if getattr(e, "pad", False):
            return False
        if e.key == pygame.K_RETURN or e.key == pygame.K_KP_ENTER:
            self.finish()
            return True
        if e.key == pygame.K_BACKSPACE:
            self.act("b")               # with nothing left to delete it goes back: iPad keyboards have no Esc
            return True
        if e.key == pygame.K_ESCAPE:
            self.close(None)
            return True
        ch = getattr(e, "unicode", "")
        if ch and ch.isprintable() and (ch.isalnum() or ch in "-'. "):
            self.typed = True
            if len(self.value) < self.top:
                self.value += ch
                self.sfx("blip")
            return True
        return False

    def act(self, a):
        rows = self.keys()
        if a in ("up", "down"):
            self.y = (self.y + (1 if a == "down" else -1)) % len(rows)
            self.x = min(self.x, len(rows[self.y]) - 1)
            self.sfx("move")
        elif a in ("left", "right"):
            self.x = (self.x + (1 if a == "right" else -1)) % len(rows[self.y])
            self.sfx("move")
        elif a == "a":
            self.press(rows[self.y][self.x])
        elif a == "b":
            before, self.wiped = self.wiped, self.t
            if self.value:
                self.value = self.value[:-1]
            elif self.t - before > 0.7:         # whoever clears the field in a hurry must not end up outside
                self.close(None)

    def draw(self, surf):
        self.hot = []
        ui.dim(surf, 130)
        r = ui.window(surf, self.r, self.title, "journal", self)
        q = pygame.Rect(r.x + 60, r.y + 4, r.w - 120, 52)
        ui.panel(surf, q, "paper", False)
        s = self.value + ("_" if int(self.t * 2) % 2 else "")
        text(surf, s, (q.centerx - ui.width(self.value, "h") // 2, q.y + 7), "h", ui.PAPER_INK)
        y = r.y + 72
        for j, row in enumerate(self.keys()):
            x = r.x + 6
            for i, k in enumerate(row):
                w = 56 if len(k) == 1 else 116
                c = pygame.Rect(x, y, w, 46)
                on = (i, j) == (self.x, self.y) and not self.typed
                ui.panel(surf, c, "button_on" if on else "button", False)
                lab = "space" if k == " " else k.lower() if len(k) == 1 and self.lower and k != "ß" else k
                text(surf, lab, (c.centerx, c.y + (10 if len(lab) < 3 else 13)), "l" if len(lab) < 3 or len(k) > 1 else "s", INK, "center", shadow=EDGE)

                def go(i=i, j=j, k=k):
                    self.x, self.y = i, j
                    self.press(k)
                self.zone(c, go)
                x += w + 5
            y += 52
        if self.suggestions:
            x = r.x + 6
            for s in self.suggestions:
                w = ui.width(s, "s") + 24
                c = pygame.Rect(x, y + 6, w, 30)
                ui.panel(surf, c, "tag", False)
                text(surf, s, (c.centerx, c.y + 6), "s", GOLD, "center")
                self.zone(c, lambda s=s: setattr(self, "value", s))
                x += w + 8
        text(surf, "Type with the keyboard or tap the letters.", (r.x + 6, r.bottom - 24), "s", DIM)
