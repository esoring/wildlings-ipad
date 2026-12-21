"""Title screen and name entry."""
import math

import pygame

from .. import sprites, touch
from ..settings import SCREEN_W, SCREEN_H, TEXT, TEXT_LIGHT, HIGHLIGHT, CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS, DOWN_KEYS
from ..state import State, WEB
from ..ui import Scene, Dialogue, Fade, panel, text, font, cursor, is_key

PARADE = ["Emberkit", "Puddlet", "Sproutle", "Zapling", "Fluffin", "Lumimote", "Peeplet", "Magmite", "Frostling",
          "Wispur", "Bubblop", "Pebblit", "Aetherion"]


class Title(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.has_save = State.exists()
        self.options = (["Continue"] if self.has_save else []) + ["New Game", "Controls"] + ([] if WEB else ["Quit"])
        self.sel = 0
        game.music("title")

    def handle(self, event):
        if self.t < 0.3:
            # In the browser the key that started the page is still queued (and any pressed while
            # loading); without this it would pick Continue / New Game before the title is seen.
            return
        if is_key(event, UP_KEYS):
            self.sel = (self.sel - 1) % len(self.options)
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 1) % len(self.options)
            self.game.sfx("move")
        elif is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            self.pick(self.options[self.sel])

    def option_panel(self):
        return pygame.Rect(SCREEN_W // 2 - 150, 250, 300, len(self.options) * 48 + 30)

    def tap(self, pos):
        if self.t < 0.3:
            return
        r = self.option_panel()
        for i, o in enumerate(self.options):
            if touch.hit((r.x, r.y + 12 + i * 48, r.w, 48), pos, 4):
                self.sel = i
                self.game.sfx("blip")
                self.pick(o)
                return

    def pick(self, opt):
        g = self.game
        if opt == "Continue":
            try:
                g.state = State.load()
            except Exception as e:  # corrupted save
                g.push(Dialogue(g, "The save file could not be loaded:\n%s" % e))
                return
            self.start()
        elif opt == "New Game":
            g.push(NameEntry(g), self.named)
        elif opt == "Controls":
            g.push(Dialogue(g, "Walk: tap the spot you want to reach, or use the D-pad. RUN switches running "
                               "on and off. Tap people and signs to talk to them.\n\n"
                               "A or a tap: talk, confirm.   B: back.   MENU: the menu.   MAP: the Region Map.\n\n"
                               "In lists, battles and shops: tap something to look at it, tap it again to use it. "
                               "Slide long lists to scroll.\n\n"
                               "A keyboard works too: arrow keys, Z, X, Shift and M.\n\n"
                               "Walk through tall grass to find wild Wildlings. Weaken them, then throw a Bond Orb!\n"
                               "Earn the eight Warden Sigils and stop your rival before the Umbral Shard consumes him."))
        elif opt == "Quit":
            g.running = False

    def named(self, name):
        if not name:
            return
        self.game.state = State(name)
        self.start(new=True)

    def start(self, new=False):
        g = self.game

        def go():
            from .overworld import Overworld
            ow = Overworld(g)
            g.replace_all(ow)
            if new:
                from .story import new_game_intro
                ow.run_script(new_game_intro(ow))
        g.push(Fade(g, go, 0.8))

    def draw(self, surf):
        surf.blit(sprites.battle_bg("meadow", (SCREEN_W, SCREEN_H)), (0, 0))
        # parade
        for i, sp in enumerate(PARADE):
            x = (i * 170 - self.t * 60) % (len(PARADE) * 170) - 120
            y = 420 + int(abs(math.sin(self.t * 4 + i)) * -14)
            img = sprites.creature(sp, 144, flip=False)
            sh = pygame.Surface((70, 12), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (20, 40, 20, 60), sh.get_rect())
            surf.blit(sh, (x + 37, 551))
            surf.blit(img, (x, y))
        # logo
        bob = int(math.sin(self.t * 2) * 6)
        for dx, dy in ((4, 4), (-2, -2), (2, -2), (-2, 2), (2, 2)):
            col = (40, 30, 60) if (dx, dy) != (4, 4) else (20, 20, 30)
            text(surf, "WILDLINGS", (SCREEN_W // 2 + dx, 120 + bob + dy), 120, col, center=True, bold=True)
        text(surf, "WILDLINGS", (SCREEN_W // 2, 120 + bob), 120, HIGHLIGHT, center=True, bold=True)
        text(surf, "~ Shards of Rivalry ~", (SCREEN_W // 2, 195 + bob), 40, (255, 255, 255), shadow=(40, 30, 60),
             center=True, bold=True)
        # version 2.0 seal, tilted, beside the logo
        seal = pygame.Surface((112, 112), pygame.SRCALPHA)
        pts = []
        for k in range(24):
            ang = k * math.pi / 12
            rr = 54 if k % 2 == 0 else 46
            pts.append((56 + math.cos(ang) * rr, 56 + math.sin(ang) * rr))
        pygame.draw.polygon(seal, (40, 30, 60), [(x + 3, y + 3) for x, y in pts])
        pygame.draw.polygon(seal, (232, 92, 72), pts)
        pygame.draw.circle(seal, (255, 236, 200), (56, 56), 38, 3)
        text(seal, "2.0", (56, 48), 44, (255, 255, 255), shadow=(120, 30, 30), center=True, bold=True)
        text(seal, "TOUCH", (56, 80), 17, (255, 236, 200), center=True, bold=True)
        seal = pygame.transform.rotozoom(seal, 14 + math.sin(self.t * 3) * 4, 1.0)
        surf.blit(seal, seal.get_rect(center=(SCREEN_W // 2 + 330, 92 + bob)))
        r = self.option_panel()
        panel(surf, r)
        for i, o in enumerate(self.options):
            text(surf, o, (r.x + 70, r.y + 20 + i * 48), 34, TEXT, bold=(i == self.sel))
            if i == self.sel:
                cursor(surf, r.x + 40, r.y + 33 + i * 48, self.t)
        text(surf, "A creature-collecting adventure  -  made with Python & pygame", (SCREEN_W // 2, SCREEN_H - 24),
             22, (40, 50, 70), center=True)


class NameEntry(Scene):
    """Name your hero: tap the letters on the screen keyboard, pick them with the pad
    (D-pad and A, B deletes), or type on a real keyboard."""
    MAX = 10
    # rows of (label, width in key units); every row is 10 units wide
    ROWS = [[(c, 1) for c in "1234567890"], [(c, 1) for c in "ABCDEFGHIJ"], [(c, 1) for c in "KLMNOPQRST"],
            [(c, 1) for c in "UVWXYZ-'"] + [("SPACE", 2)], [("Aa", 2), ("DEL", 4), ("OK", 4)]]
    KW, KH, GAP = 66, 50, 6
    PANEL = pygame.Rect(100, 30, 760, 570)

    def __init__(self, game):
        super().__init__(game)
        self.name = ""
        # Browsers do not always deliver TEXTINPUT events, so typed letters are
        # also taken from KEYDOWN; a TEXTINPUT that repeats one is skipped.
        self.has_textinput = False
        self.pending = None
        self.lower = False          # letters after the first are small, like on a phone
        self.cur = (1, 0)           # row and key of the pad cursor
        pygame.key.start_text_input()

    # ---- the screen keyboard ----
    def keys(self):
        """[(row, index, label, rect)] for every key."""
        x0 = (SCREEN_W - (10 * self.KW + 9 * self.GAP)) // 2
        y0 = self.PANEL.y + 178
        out = []
        for r, row in enumerate(self.ROWS):
            u = 0
            for k, (label, w) in enumerate(row):
                rect = pygame.Rect(x0 + u * (self.KW + self.GAP), y0 + r * (self.KH + self.GAP),
                                   w * self.KW + (w - 1) * self.GAP, self.KH)
                out.append((r, k, label, rect))
                u += w
        return out

    def shown(self, label):
        return label.lower() if self.lower and len(label) == 1 and label.isalpha() else label

    def press_key(self, label):
        if label == "Aa":
            self.lower = not self.lower
            self.game.sfx("move")
        elif label == "DEL":
            if self.name:
                self.name = self.name[:-1]
                self.lower = bool(self.name) and not self.name.endswith(" ")
                self.game.sfx("move")
            else:
                self.game.sfx("bump")
        elif label == "OK":
            self.finish()
        else:
            ch = " " if label == "SPACE" else self.shown(label)
            if len(self.name) < self.MAX and (self.name or ch != " "):
                self.name += ch
                self.lower = not self.name.endswith(" ")
                self.game.sfx("blip")
            else:
                self.game.sfx("bump")

    def finish(self):
        if self.name.strip():
            self.game.sfx("blip")
            self.close(self.name.strip())
        else:
            self.game.sfx("bump")

    def move_cursor(self, dr, dk):
        r, k = self.cur
        if dk:
            k = (k + dk) % len(self.ROWS[r])
        else:
            # keep roughly the same column when changing rows
            mid = sum(w for _, w in self.ROWS[r][:k]) + self.ROWS[r][k][1] / 2
            r = (r + dr) % len(self.ROWS)
            u, k = 0, 0
            for i, (_, w) in enumerate(self.ROWS[r]):
                if u <= mid < u + w:
                    k = i
                    break
                u += w
            else:
                k = len(self.ROWS[r]) - 1
        self.cur = (r, k)
        self.game.sfx("move")

    def tap(self, pos):
        for r, k, label, rect in self.keys():
            if touch.hit(rect, pos, self.GAP // 2):
                self.cur = (r, k)
                self.press_key(label)
                return

    # ---- keyboard and pad ----
    def _add(self, text_in):
        for ch in text_in:
            if (ch.isalnum() or ch in " -_'") and len(self.name) < self.MAX:
                self.name += ch

    def handle(self, event):
        arrows = {pygame.K_UP: (-1, 0), pygame.K_DOWN: (1, 0), pygame.K_LEFT: (0, -1), pygame.K_RIGHT: (0, 1)}
        if event.type == pygame.KEYDOWN and event.key in arrows:
            self.move_cursor(*arrows[event.key])
            return
        if getattr(event, "pad", False):
            if event.type != pygame.KEYDOWN:
                return
            if event.key == pygame.K_z:                 # A: press the key under the cursor
                r, k = self.cur
                self.press_key(self.ROWS[r][k][0])
            elif event.key == pygame.K_x:               # B: delete, or go back when empty
                if self.name:
                    self.press_key("DEL")
                else:
                    self.close(None)
            elif event.key == pygame.K_ESCAPE:
                self.close(None)
            return
        if event.type == pygame.TEXTINPUT:
            self.has_textinput = True
            if self.pending is not None and event.text == self.pending:
                self.pending = None
                return
            self._add(event.text)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                if not self.name:
                    self.close(None)   # iPad keyboards often have no Esc key
                    return
                self.name = self.name[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.name.strip():
                    self.game.sfx("blip")
                    self.close(self.name.strip())
            elif event.key == pygame.K_ESCAPE:
                self.close(None)
            elif not self.has_textinput and getattr(event, "unicode", ""):
                before = self.name
                self._add(event.unicode)
                if self.name != before:
                    self.pending = event.unicode

    def close(self, result=None):
        pygame.key.stop_text_input()
        super().close(result)

    def draw(self, surf):
        surf.blit(sprites.battle_bg("meadow", (SCREEN_W, SCREEN_H)), (0, 0))
        r = self.PANEL
        panel(surf, r)
        img = pygame.transform.scale(sprites.person("player", "down", 0), (112, 112))
        surf.blit(img, (r.x + 26, r.y + 16))
        text(surf, "What is your name?", (r.x + 160, r.y + 24), 40, TEXT, bold=True)
        box = pygame.Rect(r.x + 160, r.y + 76, 420, 60)
        pygame.draw.rect(surf, (255, 255, 255), box, border_radius=8)
        pygame.draw.rect(surf, (58, 66, 96), box, 3, border_radius=8)
        caret = "_" if int(self.t * 2) % 2 == 0 else " "
        text(surf, self.name + caret, (box.x + 20, box.y + 12), 44, TEXT, bold=True)
        text(surf, "%d/%d" % (len(self.name), self.MAX), (box.right + 14, box.y + 20), 24, (120, 120, 140))
        for row, k, label, rect in self.keys():
            special = label in ("Aa", "DEL", "OK", "SPACE")
            fill = (232, 92, 72) if label == "OK" else ((214, 220, 238) if special else (240, 242, 250))
            pygame.draw.rect(surf, fill, rect, border_radius=9)
            on = (row, k) == self.cur
            pygame.draw.rect(surf, (232, 92, 72) if on and label != "OK" else (58, 66, 96), rect, 3 if on else 2,
                             border_radius=9)
            shown = {"Aa": "abc" if not self.lower else "ABC"}.get(label, self.shown(label))
            col = (255, 255, 255) if label == "OK" else TEXT
            text(surf, shown, rect.center, 24 if special else 30, col, center=True, bold=True)
        y = self.PANEL.bottom - 76
        text(surf, "Tap the letters, then OK. A keyboard works too.", (SCREEN_W // 2, y), 24, (100, 100, 120),
             center=True)
        text(surf, "D-pad and A pick letters, B deletes; B on an empty name goes back.", (SCREEN_W // 2, y + 30),
             22, (120, 120, 140), center=True)
