"""Title screen and name entry."""
import math

import pygame

from .. import sprites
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
            g.push(Dialogue(g, "Arrow keys / WASD: move.   Shift: run.\n"
                               "Z / Space / Enter: talk, confirm.\n"
                               "X / Backspace: cancel, open the menu.   M: Region Map.\n\n"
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
        text(seal, "NEW!", (56, 80), 18, (255, 236, 200), center=True, bold=True)
        seal = pygame.transform.rotozoom(seal, 14 + math.sin(self.t * 3) * 4, 1.0)
        surf.blit(seal, seal.get_rect(center=(SCREEN_W // 2 + 330, 92 + bob)))
        r = pygame.Rect(SCREEN_W // 2 - 150, 250, 300, len(self.options) * 48 + 30)
        panel(surf, r)
        for i, o in enumerate(self.options):
            text(surf, o, (r.x + 70, r.y + 20 + i * 48), 34, TEXT, bold=(i == self.sel))
            if i == self.sel:
                cursor(surf, r.x + 40, r.y + 33 + i * 48, self.t)
        text(surf, "A creature-collecting adventure  -  made with Python & pygame", (SCREEN_W // 2, SCREEN_H - 24),
             22, (40, 50, 70), center=True)


class NameEntry(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.name = ""
        # Browsers do not always deliver TEXTINPUT events, so typed letters are
        # also taken from KEYDOWN; a TEXTINPUT that repeats one is skipped.
        self.has_textinput = False
        self.pending = None
        pygame.key.start_text_input()

    def _add(self, text_in):
        for ch in text_in:
            if (ch.isalnum() or ch in " -_'") and len(self.name) < 10:
                self.name += ch

    def handle(self, event):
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
        r = pygame.Rect(180, 140, 600, 330)
        panel(surf, r)
        img = pygame.transform.scale(sprites.person("player", "down", 0), (128, 128))
        surf.blit(img, (r.x + 30, r.y + 40))
        text(surf, "What is your name?", (r.x + 190, r.y + 50), 40, TEXT, bold=True)
        box = pygame.Rect(r.x + 190, r.y + 120, 360, 60)
        pygame.draw.rect(surf, (255, 255, 255), box, border_radius=8)
        pygame.draw.rect(surf, (58, 66, 96), box, 3, border_radius=8)
        caret = "_" if int(self.t * 2) % 2 == 0 else " "
        text(surf, self.name + caret, (box.x + 20, box.y + 14), 44, TEXT, bold=True)
        text(surf, "Type your name, then press Enter.", (r.x + 190, r.y + 210), 28, (100, 100, 120))
        text(surf, "Backspace on an empty name goes back.", (r.x + 190, r.y + 246), 28, (100, 100, 120))
