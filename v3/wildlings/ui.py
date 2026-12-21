"""UI building blocks: fonts, panels, text, dialogue and menu scenes."""
import math

import pygame

from . import touch
from .settings import (SCREEN_W, SCREEN_H, PANEL, BORDER, TEXT, TEXT_LIGHT, HIGHLIGHT, GREEN, YELLOW, RED,
                       CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS, DOWN_KEYS, LEFT_KEYS, RIGHT_KEYS)
from .data.types import TYPE_COLORS

_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        f = pygame.font.Font(None, size)
        f.set_bold(bold)
        _fonts[key] = f
    return _fonts[key]


def text(surf, msg, pos, size=28, color=TEXT, shadow=None, center=False, right=False, bold=False):
    f = font(size, bold)
    img = f.render(str(msg), True, color)
    r = img.get_rect()
    if center:
        r.center = pos
    elif right:
        r.topright = pos
    else:
        r.topleft = pos
    if shadow:
        surf.blit(f.render(str(msg), True, shadow), r.move(2, 2))
    surf.blit(img, r)
    return r


def wrap(msg, f, width):
    lines = []
    for para in str(msg).split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if f.size(test)[0] <= width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def panel(surf, rect, fill=PANEL, border=BORDER, radius=10, width=4):
    rect = pygame.Rect(rect)
    shadow = rect.move(4, 4)
    pygame.draw.rect(surf, (0, 0, 0, 80) if surf.get_flags() & pygame.SRCALPHA else (20, 20, 30), shadow,
                     border_radius=radius)
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, width, border_radius=radius)
    inner = rect.inflate(-width * 2 - 2, -width * 2 - 2)
    pygame.draw.rect(surf, (255, 255, 255), inner, 1, border_radius=max(0, radius - 4))
    return rect


def hp_color(frac):
    if frac > 0.5:
        return GREEN
    if frac > 0.2:
        return YELLOW
    return RED


def hp_bar(surf, x, y, w, h, frac):
    frac = max(0.0, min(1.0, frac))
    pygame.draw.rect(surf, (40, 40, 50), (x - 2, y - 2, w + 4, h + 4), border_radius=4)
    pygame.draw.rect(surf, (90, 90, 100), (x, y, w, h), border_radius=3)
    if frac > 0:
        pygame.draw.rect(surf, hp_color(frac), (x, y, max(2, int(w * frac)), h), border_radius=3)


def type_badge(surf, t, x, y, w=74, h=22):
    col = TYPE_COLORS[t]
    pygame.draw.rect(surf, col, (x, y, w, h), border_radius=6)
    pygame.draw.rect(surf, (40, 40, 50), (x, y, w, h), 2, border_radius=6)
    text(surf, t, (x + w // 2, y + h // 2 + 1), 18, (255, 255, 255), shadow=(40, 40, 50), center=True, bold=True)


def cursor(surf, x, y, t=0):
    import math
    off = int(math.sin(t * 8) * 2)
    pygame.draw.polygon(surf, (232, 92, 72), [(x + off, y - 7), (x + 10 + off, y), (x + off, y + 7)])


def is_key(event, keys):
    return event.type == pygame.KEYDOWN and event.key in keys


def weather_icon(surf, kind, cx, cy, night=False):
    """A tiny drawn icon for a weather kind (about 26 px)."""
    import math
    if kind in ("clear", "sunny", None, "none", ""):
        if night:
            pygame.draw.circle(surf, (250, 240, 190), (cx, cy), 9)
            pygame.draw.circle(surf, (44, 52, 74), (cx + 5, cy - 3), 8)
        else:
            for k in range(8):
                a = k * math.pi / 4
                pygame.draw.line(surf, (255, 200, 60), (cx + math.cos(a) * 9, cy + math.sin(a) * 9),
                                 (cx + math.cos(a) * 13, cy + math.sin(a) * 13), 2)
            pygame.draw.circle(surf, (255, 214, 80) if kind != "sunny" else (255, 170, 40), (cx, cy), 7)
        return
    cloud = (230, 234, 242) if kind not in ("storm",) else (150, 156, 176)
    if kind in ("rain", "storm", "snow", "fog"):
        for dx, dy, r in ((-6, 0, 6), (0, -4, 7), (6, 0, 6)):
            pygame.draw.circle(surf, cloud, (cx + dx, cy + dy - 2), r)
        pygame.draw.rect(surf, cloud, (cx - 11, cy - 2, 22, 6), border_radius=3)
    if kind == "rain":
        for dx in (-6, 0, 6):
            pygame.draw.line(surf, (90, 150, 240), (cx + dx, cy + 7), (cx + dx - 2, cy + 12), 2)
    elif kind == "storm":
        pygame.draw.polygon(surf, (255, 220, 60), [(cx + 1, cy + 2), (cx - 4, cy + 9), (cx, cy + 9), (cx - 3, cy + 15),
                                                   (cx + 5, cy + 6), (cx + 1, cy + 6)])
    elif kind == "snow":
        for dx in (-6, 0, 6):
            pygame.draw.circle(surf, (255, 255, 255), (cx + dx, cy + 10), 2)
            pygame.draw.circle(surf, (150, 190, 240), (cx + dx, cy + 10), 2, 1)
    elif kind == "fog":
        for i, dy in enumerate((6, 10, 14)):
            pygame.draw.line(surf, (200, 206, 220), (cx - 10 + i * 2, cy + dy), (cx + 10 - i * 2, cy + dy), 2)
    elif kind == "sand":
        for i, dy in enumerate((-6, 0, 6)):
            pygame.draw.arc(surf, (220, 170, 90), (cx - 11 + i * 2, cy + dy - 5, 20, 10), 0, 3.0, 2)
    elif kind == "ash":
        pygame.draw.polygon(surf, (110, 90, 80), [(cx - 10, cy + 8), (cx, cy - 8), (cx + 10, cy + 8)])
        pygame.draw.polygon(surf, (255, 120, 40), [(cx - 3, cy - 3), (cx, cy - 8), (cx + 3, cy - 3)])
        for dx, dy in ((-8, -10), (6, -12), (10, -4)):
            pygame.draw.rect(surf, (90, 84, 84), (cx + dx, cy + dy, 2, 2))


def cond_badge(surf, x, y, weather, phase, clock_str, right=True):
    """Small panel with the time of day and the weather. (x, y) is its top-right corner by default."""
    from .data.types import WEATHER_NAMES
    label = clock_str
    wname = {"clear": "Clear", "sunny": "Sunny", "rain": "Rain", "storm": "Storm", "snow": "Snow", "fog": "Fog",
             "sand": "Sand", "ash": "Ash"}.get(weather, "")
    f = font(24, True)
    w = 44 + f.size(label)[0] + (14 + f.size(wname)[0] if wname else 0) + 16
    r = pygame.Rect(x - w if right else x, y, w, 34)
    bg = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(bg, (30, 34, 54, 200), bg.get_rect(), border_radius=9)
    pygame.draw.rect(bg, (240, 214, 120, 230), bg.get_rect(), 2, border_radius=9)
    surf.blit(bg, r)
    night = phase in ("night", "dusk")
    weather_icon(surf, weather if wname else "clear", r.x + 22, r.y + 16, night=night)
    text(surf, label, (r.x + 40, r.y + 8), 24, (250, 248, 236), bold=True)
    if wname:
        text(surf, wname, (r.x + 52 + f.size(label)[0], r.y + 8), 24, (200, 214, 250), bold=True)
    return r


# ---------------------------------------------------------------------------
class Scene:
    opaque = True

    def __init__(self, game):
        self.game = game
        self.on_close = None
        self.t = 0.0

    def handle(self, event):
        pass

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass

    def close(self, result=None):
        self.game.pop(self, result)


class Dialogue(Scene):
    """Typewriter text box. Optional choices shown after the last page."""
    opaque = False
    LINES = 3

    def __init__(self, game, msg, speaker=None, choices=None, cancel_index=None, auto=None):
        super().__init__(game)
        self.speaker = speaker
        self.choices = choices
        self.cancel_index = cancel_index if cancel_index is not None else (len(choices) - 1 if choices else None)
        self.auto = auto
        f = font(30)
        self.pages = []
        for block in str(msg).split("\n\n"):
            lines = wrap(block, f, SCREEN_W - 120)
            for i in range(0, len(lines), self.LINES):
                self.pages.append(lines[i:i + self.LINES])
        self.page = 0
        self.chars = 0.0
        self.sel = 0
        self.choosing = False

    def _page_len(self):
        return sum(len(l) for l in self.pages[self.page])

    def update(self, dt):
        super().update(dt)
        if not self.choosing:
            speed = 90 if not touch.pressed()[pygame.K_z] else 240
            self.chars = min(self._page_len(), self.chars + dt * speed)
            if self.auto is not None and self.chars >= self._page_len():
                self.auto -= dt
                if self.auto <= 0:
                    self._advance()

    def _advance(self):
        if self.chars < self._page_len():
            self.chars = self._page_len()
            return
        if self.page < len(self.pages) - 1:
            self.page += 1
            self.chars = 0
            self.game.sfx("blip")
            return
        if self.choices:
            self.choosing = True
            return
        self.game.sfx("blip")
        self.close(None)

    def handle(self, event):
        if self.choosing:
            if is_key(event, UP_KEYS):
                self.sel = (self.sel - 1) % len(self.choices)
                self.game.sfx("move")
            elif is_key(event, DOWN_KEYS):
                self.sel = (self.sel + 1) % len(self.choices)
                self.game.sfx("move")
            elif is_key(event, CONFIRM_KEYS):
                self.game.sfx("blip")
                self.close(self.sel)
            elif is_key(event, CANCEL_KEYS) and self.cancel_index is not None:
                self.close(self.cancel_index)
        elif is_key(event, CONFIRM_KEYS) or is_key(event, CANCEL_KEYS):
            self._advance()

    BOX = pygame.Rect(30, SCREEN_H - 170, SCREEN_W - 60, 150)

    def choice_panel(self):
        f = font(30)
        w = max(f.size(c)[0] for c in self.choices) + 70
        h = len(self.choices) * 40 + 24
        return pygame.Rect(self.BOX.right - w, self.BOX.y - h - 10, w, h)

    def tap(self, pos):
        """Tap anywhere to go on; when there are choices, tap one to pick it."""
        if not self.choosing:
            self._advance()
            return
        r = self.choice_panel()
        for i in range(len(self.choices)):
            if touch.hit((r.x, r.y + 10 + i * 40, r.w, 40), pos, 6):
                self.sel = i
                self.game.sfx("blip")
                self.close(i)
                return

    def draw(self, surf):
        box = self.BOX.copy()
        panel(surf, box)
        if self.speaker:
            w = font(26, True).size(self.speaker)[0] + 30
            tag = pygame.Rect(box.x + 20, box.y - 30, w, 36)
            panel(surf, tag, fill=(58, 66, 96), border=(30, 34, 52), radius=8, width=3)
            text(surf, self.speaker, (tag.x + 15, tag.y + 9), 26, TEXT_LIGHT, bold=True)
        remaining = int(self.chars)
        y = box.y + 22
        for line in self.pages[self.page]:
            shown = line[:max(0, remaining)]
            remaining -= len(line)
            text(surf, shown, (box.x + 30, y), 30, TEXT)
            y += 36
        if self.chars >= self._page_len() and not self.choosing:
            import math
            off = int(abs(math.sin(self.t * 5)) * 4)
            pygame.draw.polygon(surf, (232, 92, 72), [(box.right - 36, box.bottom - 28 + off),
                                                      (box.right - 22, box.bottom - 28 + off),
                                                      (box.right - 29, box.bottom - 20 + off)])
        if self.choosing:
            r = self.choice_panel()
            panel(surf, r)
            for i, c in enumerate(self.choices):
                text(surf, c, (r.x + 40, r.y + 16 + i * 40), 30)
                if i == self.sel:
                    cursor(surf, r.x + 16, r.y + 27 + i * 40, self.t)


class Menu(Scene):
    """Simple vertical list menu. Returns index or None on cancel."""
    opaque = False

    def __init__(self, game, options, pos=None, width=None, title=None, sel=0, cancel=True, info=None):
        super().__init__(game)
        self.options = options
        self.sel = sel
        self.cancel = cancel
        self.title = title
        self.info = info
        f = font(30)
        self.w = width or max(f.size(o)[0] for o in options) + 80
        self.h = len(options) * 42 + 28 + (40 if title else 0)
        if pos is None:
            pos = (SCREEN_W - self.w - 30, 30)
        self.rect = pygame.Rect(pos[0], pos[1], self.w, self.h)

    def handle(self, event):
        if is_key(event, UP_KEYS):
            self.sel = (self.sel - 1) % len(self.options)
            self.game.sfx("move")
        elif is_key(event, DOWN_KEYS):
            self.sel = (self.sel + 1) % len(self.options)
            self.game.sfx("move")
        elif is_key(event, CONFIRM_KEYS):
            self.game.sfx("blip")
            self.close(self.sel)
        elif is_key(event, CANCEL_KEYS) and self.cancel:
            self.close(None)

    def row_rect(self, i):
        y = self.rect.y + 16 + (40 if self.title else 0)
        return pygame.Rect(self.rect.x, y - 2 + i * 42, self.rect.w, 42)

    def inside(self, pos):
        return self.rect.collidepoint(pos)

    def tap(self, pos):
        """Tap an option to pick it; tap beside the menu to close it."""
        for i in range(len(self.options)):
            if touch.hit(self.row_rect(i), pos):
                self.sel = i
                touch.press(self, touch.CONFIRM)
                return
        if not self.inside(pos):
            touch.press(self, touch.CANCEL)

    def draw(self, surf):
        panel(surf, self.rect)
        y = self.rect.y + 16
        if self.title:
            text(surf, self.title, (self.rect.x + 20, y), 28, (90, 96, 130), bold=True)
            y += 40
        for i, o in enumerate(self.options):
            text(surf, o, (self.rect.x + 44, y + 4), 30)
            if i == self.sel:
                cursor(surf, self.rect.x + 20, y + 15, self.t)
            y += 42
        if self.info:
            msg = self.info(self.sel)
            if msg:
                r = pygame.Rect(30, SCREEN_H - 130, SCREEN_W - 60, 100)
                panel(surf, r)
                for i, line in enumerate(wrap(msg, font(28), r.w - 40)[:2]):
                    text(surf, line, (r.x + 20, r.y + 20 + i * 32), 28)


class Fade(Scene):
    """Fade to black, run a callback at the darkest point, fade back."""
    opaque = False

    def __init__(self, game, mid_callback=None, duration=0.5, color=(0, 0, 0), hold=0.0):
        super().__init__(game)
        self.cb = mid_callback
        self.d = duration
        self.color = color
        self.hold = hold
        self.fired = False

    def update(self, dt):
        super().update(dt)
        half = self.d / 2
        if self.t >= half and not self.fired:
            self.fired = True
            if self.cb:
                self.cb()
        if self.t >= self.d + self.hold:
            self.close()

    def draw(self, surf):
        half = self.d / 2
        if self.t < half:
            a = self.t / half
        elif self.t < half + self.hold:
            a = 1
        else:
            a = max(0.0, 1 - (self.t - half - self.hold) / half)
        ov = pygame.Surface((SCREEN_W, SCREEN_H))
        ov.fill(self.color)
        ov.set_alpha(int(255 * a))
        surf.blit(ov, (0, 0))


class Notice(Scene):
    """Big centred banner (e.g. area name / Sigil earned)."""
    opaque = False

    def __init__(self, game, msg, duration=1.6):
        super().__init__(game)
        self.msg = msg
        self.d = duration

    def update(self, dt):
        super().update(dt)
        if self.t > self.d:
            self.close()

    def handle(self, event):
        pass

    def draw(self, surf):
        a = min(1, self.t * 4, (self.d - self.t) * 4)
        w = font(36, True).size(self.msg)[0] + 60
        r = pygame.Rect(0, 0, w, 60)
        r.midtop = (SCREEN_W // 2, int(-60 + 90 * a))
        panel(surf, r, fill=(44, 52, 74), border=HIGHLIGHT)
        text(surf, self.msg, r.center, 36, TEXT_LIGHT, center=True, bold=True)


def medal(surf, x, y, tier, r=22, locked=False):
    """A round medal with a ribbon; tier 1 bronze, 2 silver, 3 gold."""
    from .data.achievements import TIER_COLORS
    col = (150, 154, 170) if locked else TIER_COLORS.get(tier, (200, 200, 200))
    dark = tuple(max(0, c - 70) for c in col)
    rib = (120, 126, 150) if locked else ((214, 70, 70), (70, 110, 214), (90, 170, 90))[(tier - 1) % 3]
    pygame.draw.polygon(surf, rib, [(x - r * 0.7, y - r * 1.25), (x - r * 0.15, y - r * 1.25), (x + r * 0.2, y - r * 0.4),
                                    (x - r * 0.4, y - r * 0.4)])
    pygame.draw.polygon(surf, rib, [(x + r * 0.7, y - r * 1.25), (x + r * 0.15, y - r * 1.25), (x - r * 0.2, y - r * 0.4),
                                    (x + r * 0.4, y - r * 0.4)])
    pygame.draw.circle(surf, dark, (x, y + 2), r)
    pygame.draw.circle(surf, col, (x, y), r)
    pygame.draw.circle(surf, dark, (x, y), int(r * 0.72), 2)
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r * (0.5 if k % 2 == 0 else 0.22)
        pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
    pygame.draw.polygon(surf, (255, 255, 255) if not locked else (190, 192, 204), pts)
    if not locked:
        pygame.draw.circle(surf, (255, 255, 255), (int(x - r * 0.45), int(y - r * 0.45)), max(2, r // 7))


TOAST_TIME = 3.8


def draw_toast(surf, toast):
    from .data.achievements import reward_text, TIER_COLORS
    a, t = toast["a"], toast["t"]
    k = max(0.0, min(1.0, t * 4, (TOAST_TIME - t) * 4))
    k = 1 - (1 - k) ** 3
    rew = "Reward: " + reward_text(a)
    w = max(360, min(SCREEN_W - 40, max(font(26, True).size(a["name"])[0], font(18).size(rew)[0]) + 100))
    h = 82
    x = SCREEN_W - int((w + 16) * k)
    r = pygame.Rect(x, 52, w, h)
    panel(surf, r, fill=(40, 46, 70), border=TIER_COLORS.get(a["tier"], HIGHLIGHT))
    medal(surf, r.x + 42, r.y + 44, a["tier"], 22)
    text(surf, "Achievement unlocked!", (r.x + 80, r.y + 10), 20, (255, 214, 110), bold=True)
    text(surf, a["name"], (r.x + 80, r.y + 30), 26, TEXT_LIGHT, bold=True)
    text(surf, rew, (r.x + 80, r.y + 58), 18, (196, 206, 228))
