"""Windows, lettering and widgets in the style of the world map: navy panels with a light pixel border."""
import os

import pygame

from . import settings as S
from .data.types import TYPE_COLORS, TYPE_NAMES
from .settings import SCREEN_H, SCREEN_W

NAVY, NAVY_D, NAVY_L = (43, 51, 82), (30, 36, 60), (62, 73, 112)
LINE, EDGE = (208, 206, 238), (18, 22, 40)
INK, DIM, OFF = (240, 241, 252), (164, 172, 206), (112, 120, 156)
GOLD, TEAL, ROSE, LEAF, SKY, AMBER = (255, 214, 104), (104, 220, 206), (248, 118, 130), (134, 220, 126), (124, 184, 255), (255, 166, 84)
PAPER, PAPER_INK, PAPER_EDGE = (246, 236, 210), (78, 60, 52), (196, 168, 122)

FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")
_FONTS = {"s": ("jersey10.ttf", 19), "l": ("jersey15.ttf", 27), "h": ("jersey20.ttf", 34), "x": ("jersey25.ttf", 41)}
_fonts, _texts, _panels = {}, {}, {}


def font(size="s"):
    f = _fonts.get(size)
    if f is None:
        n, px = _FONTS[size]
        f = _fonts[size] = pygame.font.Font(os.path.join(FONT_DIR, n), px)
    return f


def height(size="s"):
    return {"s": 20, "l": 27, "h": 34, "x": 41}[size]


def small():
    """Size for longer explanations: grows with the big-text option."""
    return "l" if S.opt["big_text"] else "s"


def render(s, size="s", color=INK):
    key = (s, size, color)
    t = _texts.get(key)
    if t is None:
        if len(_texts) > 900:
            for k in list(_texts)[:450]:
                del _texts[k]
        t = _texts[key] = font(size).render(s, False, color)
    return t


def width(s, size="s"):
    return font(size).size(s)[0]


def text(surf, s, pos, size="s", color=INK, align="left", shadow=None, max_w=None):
    """Draws one line; returns its rectangle. align: left, center or right."""
    s = str(s)
    if max_w and width(s, size) > max_w:
        while s and width(s + "...", size) > max_w:
            s = s[:-1]
        s = s.rstrip() + "..."
    t = render(s, size, color)
    x, y = pos
    if align == "center":
        x -= t.get_width() // 2
    elif align == "right":
        x -= t.get_width()
    if shadow is not None:
        surf.blit(render(s, size, shadow), (x + (1 if size == "s" else 2), y + (1 if size == "s" else 2)))
    surf.blit(t, (x, y))
    return pygame.Rect(x, y, t.get_width(), t.get_height())


# ---------------------------------------------------------------- longer texts with *highlights*
def layout(s, size, w):
    """Lines of (text, highlighted?) runs. A star starts and ends a highlight, | breaks the line."""
    f = font(size)
    space = f.size(" ")[0]
    lines, line, x, hot = [], [], 0, False
    for para in str(s).replace("\n", "|").split("|"):
        for word in para.split(" "):
            bits, cur, start = [], "", hot
            for ch in word:
                if ch == "*":
                    if cur:
                        bits.append((cur, start))
                    cur, hot = "", not hot
                    start = hot
                else:
                    cur += ch
            if cur:
                bits.append((cur, start))
            ww = sum(f.size(b)[0] for b, _ in bits)
            if x and x + space + ww > w:
                lines.append(line)
                line, x = [], 0
            if x:
                line.append((" ", False))
                x += space
            line += bits
            x += ww
        lines.append(line)
        line, x = [], 0
    while lines and not lines[-1]:
        lines.pop()
    return lines


def draw_lines(surf, lines, x, y, size="s", color=INK, hot=GOLD, chars=None, lead=None, align="left", w=0):
    """Draws laid-out lines, only the first `chars` letters if given. Returns the y below."""
    lead = lead or height(size) + (4 if size == "s" else 5)
    f = font(size)
    for ln in lines:
        cx = x
        if align == "center":
            cx = x + (w - sum(f.size(b)[0] for b, _ in ln)) // 2
        for b, h in ln:
            if chars is not None:
                if chars <= 0:
                    return y
                b, chars = b[:chars], chars - len(b)
            if b.strip():
                surf.blit(render(b, size, hot if h else color), (cx, y))
            cx += f.size(b)[0]
        y += lead
    return y


def paragraph(surf, s, rect, size=None, color=INK, hot=GOLD, align="left", lead=None):
    """Wrapped text; rect = (x, y, w). Returns the y below."""
    size = size or small()
    return draw_lines(surf, layout(s, size, rect[2]), rect[0], rect[1], size, color, hot, None, lead, align, rect[2])


def count(lines):
    return sum(len(b) for ln in lines for b, _ in ln)


# ---------------------------------------------------------------- panels
def _steps(w, h, u):
    """Rectangles that make a box with stepped pixel corners."""
    return ((3 * u, 0, w - 6 * u, h), (u, u, w - 2 * u, h - 2 * u), (0, 3 * u, w, h - 6 * u)) if u > 1 else ((1, 0, w - 2, h), (0, 1, w, h - 2))


def _shape(s, r, u, col):
    x, y, w, h = r
    for a, b, c, d in _steps(w, h, u):
        if c > 0 and d > 0:
            s.fill(col, (x + a, y + b, c, d))


STYLES = {
    # fill, border, outline, light upper line, corner unit, border width
    "window": (NAVY, LINE, EDGE, NAVY_L, 3, 3), "box": (NAVY_D, (92, 102, 148), None, None, 2, 2), "row": (NAVY_L, None, None, None, 2, 0),
    "pick": ((92, 106, 166), GOLD, None, None, 2, 2), "glass": ((24, 28, 50, 190), (208, 206, 238, 150), None, None, 2, 2),
    "tag": ((24, 28, 50, 210), None, None, None, 2, 0), "paper": (PAPER, PAPER_EDGE, (112, 84, 62), (255, 250, 232), 3, 3),
    "gold": ((120, 88, 40), GOLD, EDGE, (164, 124, 58), 3, 3), "rose": ((112, 44, 66), ROSE, EDGE, (150, 64, 88), 3, 3),
    "violet": ((66, 46, 104), (188, 156, 240), EDGE, (92, 66, 140), 3, 3),
    "teal": ((28, 88, 96), TEAL, EDGE, (44, 118, 122), 3, 3), "button": ((70, 82, 128), LINE, EDGE, (96, 110, 164), 2, 2),
    "button_on": ((186, 140, 58), (255, 240, 190), EDGE, (222, 178, 88), 2, 2), "off": ((48, 54, 80), (92, 98, 128), EDGE, None, 2, 2),
}


def panel(surf, rect, style="window", shadow=True):
    x, y, w, h = [int(v) for v in rect]
    if w < 8 or h < 8:
        return pygame.Rect(x, y, w, h)
    key = (w, h, style, shadow, S.opt["contrast"])
    p = _panels.get(key)
    if p is None:
        fill, line, edge, top, u, b = STYLES[style]
        if S.opt["contrast"] and style in ("window", "box", "glass", "tag"):
            fill = (12, 14, 26)
        p = pygame.Surface((w + 8, h + 10), pygame.SRCALPHA)
        o = 2 if edge else 0
        if shadow and edge:
            _shape(p, (4 - o, 8 - o, w + 2 * o, h + 2 * o - 2), u, (0, 0, 0, 80))
        if edge:
            _shape(p, (4 - o, 4 - o, w + 2 * o, h + 2 * o), u, edge)
        if line:
            _shape(p, (4, 4, w, h), u, line)
        if fill:
            _shape(p, (4 + b, 4 + b, w - 2 * b, h - 2 * b), max(1, u - 1), fill)
        if top:
            p.fill(top, (4 + b + 2 * u, 4 + b, w - 2 * b - 4 * u, 2))
        if len(_panels) > 160:
            for k in list(_panels)[:80]:
                del _panels[k]
        from .icons import quick
        _panels[key] = quick(p)
    surf.blit(p, (x - 4, y - 4))
    return pygame.Rect(x, y, w, h)


def window(surf, rect, title=None, icon=None, scene=None, style="window", close=True):
    """A window with a title bar; with a scene, its X is a button. Returns the free area inside."""
    from . import icons
    r = panel(surf, rect, style)
    if not title:
        return r.inflate(-24, -20)
    x = r.x + 16
    if icon and icons.exists(icon):
        icons.draw(surf, icon, (r.x + 12, r.y + 8), 32)
        x += 34
    text(surf, title, (x, r.y + 7), "h", INK, shadow=EDGE)
    surf.fill(LINE, (r.x + 3, r.y + 48, r.w - 6, 2))
    surf.fill(EDGE, (r.x + 3, r.y + 50, r.w - 6, 2))
    if scene is not None and close:
        b = pygame.Rect(r.right - 46, r.y + 9, 32, 32)
        panel(surf, b, "button", False)
        for k in (0, 1):
            pygame.draw.line(surf, INK, (b.x + 10 + k, b.y + 10), (b.right - 12 + k, b.bottom - 11), 2)
            pygame.draw.line(surf, INK, (b.right - 12 + k, b.y + 10), (b.x + 10 + k, b.bottom - 11), 2)
        scene.zone(b.inflate(16, 16), lambda: scene.act("b"))
    return pygame.Rect(r.x + 14, r.y + 60, r.w - 28, r.h - 72)


def dim(surf, a=130, color=(10, 12, 26)):
    key = ("dim", a, color)
    s = _panels.get(key)
    if s is None:
        s = _panels[key] = pygame.Surface((SCREEN_W, SCREEN_H))
        s.fill(color)
        s.set_alpha(a)
    surf.blit(s, (0, 0))


def blurred(surf, dark=0.62):
    """A soft, darkened copy of the picture, as the background of the map and big menus."""
    s = pygame.transform.smoothscale(surf, (SCREEN_W // 8, SCREEN_H // 8))
    s = pygame.transform.smoothscale(s, (SCREEN_W, SCREEN_H))
    k = int(255 * dark)
    s.fill((k, k, min(255, k + 20)), special_flags=pygame.BLEND_RGB_MULT)
    return s


# ---------------------------------------------------------------- small widgets
def bar(surf, rect, value, color, back=(22, 26, 44), tick=None):
    x, y, w, h = [int(v) for v in rect]
    surf.fill(EDGE, (x - 2, y - 1, w + 4, h + 2))
    surf.fill(EDGE, (x - 1, y - 2, w + 2, h + 4))
    surf.fill(back, (x, y, w, h))
    n = int(round(w * max(0.0, min(1.0, value))))
    if value > 0:
        n = max(2, n)
    if n:
        surf.fill(color, (x, y, n, h))
        surf.fill(tuple(min(255, c + 46) for c in color), (x, y, n, max(1, h // 3)))
        surf.fill(tuple(int(c * 0.76) for c in color), (x, y + h - max(1, h // 4), n, max(1, h // 4)))
    if tick:
        for t in tick:
            surf.fill(EDGE, (x + int(w * t), y, 2, h))


def hp_color(v):
    return (92, 214, 112) if v > 0.5 else (244, 196, 66) if v > 0.22 else (240, 84, 84)


def hp_bar(surf, x, y, w, hp, top, h=8):
    v = hp / max(1, top)
    bar(surf, (x, y, w, h), v, hp_color(v))


def badge(surf, s, x, y, color, w=None, ink=(255, 255, 255), size="s"):
    w = w or width(s, size) + 16
    h = 22
    d = tuple(int(c * 0.55) for c in color)
    for r, c in (((x, y, w, h), d), ((x + 1, y + 1, w - 2, h - 2), color)):
        _shape(surf, r, 1, c)
    surf.fill(tuple(min(255, c + 40) for c in color), (x + 3, y + 1, w - 6, 2))
    text(surf, s, (x + w // 2, y + 1), size, ink, "center", shadow=d)
    return pygame.Rect(x, y, w, h)


def type_badge(surf, t, x, y, w=74):
    return badge(surf, TYPE_NAMES[t], x, y, tuple(int(c * 0.92) for c in TYPE_COLORS[t]), w)


def types_row(surf, types, x, y, w=74, gap=6):
    for i, t in enumerate(types):
        type_badge(surf, t, x + i * (w + gap), y, w)
    return x + len(types) * (w + gap)


def hearts(surf, n, x, y, top=5):
    from . import icons
    for i in range(top):
        icons.draw(surf, "heart" if i < n else "heart_off", (x + i * 18, y), 16)


def stars(surf, n, x, y, top=5):
    from . import icons
    for i in range(top):
        icons.draw(surf, "star" if i < n else "star_off", (x + i * 18, y), 16)


def cursor(surf, x, y, t=0.0, color=GOLD):
    """A pointing triangle that nods."""
    d = int((t * 3) % 2)
    x += d * 2
    for i, h in enumerate((14, 14, 10, 10, 6, 6, 2, 2)):
        surf.fill(EDGE, (x + i, y - h // 2 - 2, 2, h + 4))
    for i, h in enumerate((12, 12, 8, 8, 4, 4)):
        surf.fill(color, (x + 1 + i, y - h // 2, 1, h))


def keycap(surf, act, x, y, name=None):
    """The key (or on-screen button) for an action; returns its width."""
    n = name or S.key_name(act)
    w = max(24, width(n) + 12)
    _shape(surf, (x, y + 2, w, 24), 2, EDGE)
    _shape(surf, (x + 1, y + 1, w - 2, 22), 2, (222, 222, 242))
    _shape(surf, (x + 1, y + 20, w - 2, 4), 1, (150, 152, 190))
    text(surf, n, (x + w // 2, y + 1), "s", (40, 44, 72), "center")
    return w


def hints(surf, scene, items, x, y, align="left", gap=20, shadow=EDGE):
    """Key hints: [(action, label)]. Each one is a button for fingers too; what the pad has no button for stands on the cap itself."""
    names = [S.key_name(a) for a, s in items]
    ws = [max(24, width(n or s) + 12) + (7 + width(s) if n else 0) for n, (a, s) in zip(names, items)]
    total = sum(ws) + gap * (len(items) - 1)
    if align == "right":
        x -= total
    elif align == "center":
        x -= total // 2
    for (a, s), n, w in zip(items, names, ws):
        k = keycap(surf, a, x, y, n or s)
        if n:
            text(surf, s, (x + k + 7, y + 2), "s", INK, shadow=shadow)
        if scene is not None:
            scene.zone((x - 8, y - 8, w + 16, 42), lambda a=a: scene.act(a))
        x += w + gap
    return x


def button(surf, scene, rect, label, fn, on=False, enabled=True, icon=None, size="l"):
    from . import icons
    r = pygame.Rect(rect)
    panel(surf, r, "button_on" if on else "button" if enabled else "off", False)
    tw = width(label, size) + (38 if icon else 0)
    x = r.centerx - tw // 2
    if icon:
        icons.draw(surf, icon, (x, r.centery - 16), 32)
        x += 38
    text(surf, label, (x, r.centery - height(size) // 2), size, INK if enabled else OFF, shadow=EDGE)
    if scene is not None and enabled:
        scene.zone(r, fn)
    return r


def tabs(surf, scene, names, i, x, y, fn, size="s", pad=14, gap=6, icons_=None):
    """A row of tabs; fn(index) is called on a tap. Returns the x after the last one."""
    from . import icons
    for k, n in enumerate(names):
        ic = icons_[k] if icons_ else None
        show = n if not ic or k == i else ""
        w = (width(show, size) if show else 0) + pad * 2 + (26 if ic else 0) - (6 if ic and not show else 0)
        r = pygame.Rect(x, y, w, height(size) + 14)
        panel(surf, r, "pick" if k == i else "box", False)
        tx = r.x + pad
        if ic:
            icons.draw(surf, ic, (r.x + pad - 4, r.centery - 12), 24)
            tx += 26
        if show:
            text(surf, show, (tx, r.y + 7), size, INK if k == i else DIM, shadow=EDGE if k == i else None)
        if scene is not None:
            scene.zone(r.inflate(4, 10), lambda k=k: fn(k))
        x += w + gap
    return x


# ---------------------------------------------------------------- lists
class List:
    """A scrolling list or grid that works with keys, taps and dragging.

    row(surf, rect, item, picked) draws one entry; pick(item) is called when it is chosen."""

    def __init__(self, items, rect, row_h, row, pick=None, cols=1, gap=4, moved=None):
        self.items, self.rect, self.row_h, self.row, self.pick = items, pygame.Rect(rect), row_h, row, pick
        self.cols, self.gap, self.moved = cols, gap, moved
        self.i, self.top = 0, 0
        self.frac = 0.0

    @property
    def rows(self):
        return max(1, (self.rect.h + self.gap) // (self.row_h + self.gap))

    @property
    def item(self):
        return self.items[self.i] if 0 <= self.i < len(self.items) else None

    def set(self, items, keep=True):
        old = self.item
        self.items = items
        if keep and old in items:
            self.i = items.index(old)
        self.i = max(0, min(self.i, len(items) - 1))
        self._show()

    def _show(self):
        r = self.i // self.cols
        if r < self.top:
            self.top = r
        elif r >= self.top + self.rows:
            self.top = r - self.rows + 1
        self.top = max(0, min(self.top, max(0, (len(self.items) + self.cols - 1) // self.cols - self.rows)))

    def move(self, a):
        """Handles a direction; returns True when it did something."""
        n = len(self.items)
        d = {"up": -self.cols, "down": self.cols, "left": -1 if self.cols > 1 else 0, "right": 1 if self.cols > 1 else 0}.get(a, 0)
        if not d or not n:
            return False
        old = self.i
        i = self.i + d
        if a in ("up", "down"):
            if i < 0:
                i = (n - 1) // self.cols * self.cols + self.i % self.cols
                i = min(i, n - 1)
            elif i >= n:
                i = n - 1 if self.i // self.cols < (n - 1) // self.cols else self.i % self.cols
        else:
            i = max(0, min(n - 1, i))
        self.i = i
        self._show()
        if self.i != old:
            self._sound()
            if self.moved:
                self.moved(self.item)
        return self.i != old

    @staticmethod
    def _sound():
        from . import audio
        audio.sfx("move")

    def page(self, d):
        self.i = max(0, min(len(self.items) - 1, self.i + d * self.rows * self.cols))
        self._show()

    def drag(self, rows):
        last = max(0, (len(self.items) + self.cols - 1) // self.cols - self.rows)
        self.top = max(0, min(last, self.top + rows))
        r = self.i // self.cols
        if r < self.top:
            self.i = self.top * self.cols + self.i % self.cols
        elif r >= self.top + self.rows:
            self.i = min(len(self.items) - 1, (self.top + self.rows - 1) * self.cols + self.i % self.cols)

    def tapped(self, i):
        """First tap selects, a tap on the selected entry chooses it."""
        if i == self.i:
            if self.pick:
                self.pick(self.items[i])
        else:
            self.i = i
            self._sound()
            if self.moved:
                self.moved(self.item)

    def draw(self, surf, scene, focus=True):
        r = self.rect
        cw = (r.w - self.gap * (self.cols - 1)) // self.cols
        bar_ = (len(self.items) + self.cols - 1) // self.cols > self.rows
        if bar_ and self.cols == 1:
            cw -= 14
        for k in range(self.top * self.cols, min(len(self.items), (self.top + self.rows) * self.cols)):
            q = k - self.top * self.cols
            c = pygame.Rect(r.x + (q % self.cols) * (cw + self.gap), r.y + (q // self.cols) * (self.row_h + self.gap), cw, self.row_h)
            self.row(surf, c, self.items[k], k == self.i and focus)
            if scene is not None:
                scene.zone(c, lambda k=k: self.tapped(k))
        if bar_:
            total = (len(self.items) + self.cols - 1) // self.cols
            x = r.right - 7
            surf.fill(NAVY_D, (x, r.y, 6, r.h))
            h = max(24, r.h * self.rows // total)
            y = r.y + (r.h - h) * self.top // max(1, total - self.rows)
            surf.fill(LINE, (x, y, 6, h))


# ---------------------------------------------------------------- scenes
class Scene:
    """Base of everything on the scene stack."""
    opaque = True               # hides what is below
    pause_clock = True          # the clock of the world stands still
    always_update = False       # goes on when something lies on top
    wants_menu = False          # gets "menu" as it is instead of "b"
    toast_ok = True

    def __init__(self, game):
        self.game = game
        self.hot = []
        self.on_close = None
        self.t = 0.0

    def zone(self, rect, fn):
        """Area that reacts to a tap; the last one drawn wins."""
        self.hot.append((pygame.Rect(rect), fn))

    def act(self, a):
        """An action (up, down, left, right, a, b, l, r, menu, map ...) was pressed."""

    def release(self, a):
        pass

    def key(self, event):
        """Raw key event before it becomes an action. True: used up."""
        return False

    def tap(self, pos):
        for r, fn in reversed(self.hot):
            if r.collidepoint(pos):
                fn()
                return True
        return False

    def wheel(self, y):
        """Mouse wheel or two fingers on a trackpad."""
        if y and hasattr(self, "drag_by"):
            self.drag_by(-1 if y > 0 else 1)

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass

    def sfx(self, name):
        self.game.sfx(name)

    def close(self, result=None):
        self.game.pop(self, result)


class Dialogue(Scene):
    """Somebody speaks: a box with a portrait and text that appears letter by letter.

    pages: texts (a * marks highlights). choices: options after the last page -> on_close(index)."""
    opaque = False
    pause_clock = True

    def __init__(self, game, pages, who=None, look=None, mood="neutral", choices=None, cancel=None, side="left", auto=None, style="window", quiet=False):
        super().__init__(game)
        self.pages = [game.fmt(p) for p in ([pages] if isinstance(pages, str) else pages)]
        self.who, self.look, self.mood, self.side = game.fmt(who) if who else None, look, mood, side
        self.choices, self.cancel = choices, cancel
        self.i, self.n, self.pick = 0, 0.0, 0
        self.auto, self.style, self.quiet = auto, style, quiet
        self.wait = 0.0
        self._lay()

    def _lay(self):
        self.box = pygame.Rect(24, SCREEN_H - 172, SCREEN_W - 48, 150)
        left = self.box.x + (186 if self.look and self.side == "left" else 26)
        w = self.box.w - 52 - (166 if self.look else 0)
        size = "l"
        lines = layout(self.pages[self.i], size, w)
        if len(lines) > 4:
            size = "s"
            lines = layout(self.pages[self.i], size, w)
        self.size, self.lines, self.tx = size, lines, left
        self.total = count(lines)
        self.n, self.wait = 0.0, 0.0

    @property
    def ready(self):
        return self.n >= self.total

    @property
    def asking(self):
        return self.choices and self.i == len(self.pages) - 1 and self.ready

    def act(self, a):
        if self.asking:
            if a in ("up", "down"):
                self.pick = (self.pick + (1 if a == "down" else -1)) % len(self.choices)
                self.sfx("move")
            elif a == "a" and self.t > 0.12:
                self.sfx("ok")
                self.close(self.pick)
            elif a == "b" and self.cancel is not None:
                self.sfx("back")
                self.close(self.cancel)
            return
        if a in ("a", "b"):
            if not self.ready:
                self.n = self.total
                self.t = 0.0
            else:
                self.next()

    def next(self):
        if self.choices and self.i == len(self.pages) - 1:
            return
        if self.i + 1 < len(self.pages):
            self.i += 1
            self._lay()
            self.sfx("blip")
        else:
            self.close(None)

    def tap(self, pos):
        if self.asking:
            if not super().tap(pos) and self.cancel is None:
                return True
            return True
        self.act("a")
        return True

    def update(self, dt):
        super().update(dt)
        if not self.ready:
            old = int(self.n)
            self.n = min(self.total, self.n + S.TEXT_SPEEDS[S.opt["text_speed"]] * dt)
            if not self.quiet and int(self.n) // 3 != old // 3 and self.who:
                self.game.voice(self.look or self.who)
            if self.ready:
                self.t = 0.0
        elif self.auto and not self.choices:
            self.wait += dt
            if self.wait > self.auto:
                self.next()

    def draw(self, surf):
        from . import people_gfx
        self.hot = []
        b = self.box
        panel(surf, b, self.style)
        ink = PAPER_INK if self.style == "paper" else INK
        hot = (170, 60, 60) if self.style == "paper" else GOLD
        if self.look and people_gfx.exists(self.look):
            px = b.x + 6 if self.side == "left" else b.right - 176
            talk = not self.ready and int(self.t * 9) % 2
            p = people_gfx.portrait(self.look, "talk" if talk and self.mood == "neutral" else self.mood, None, self.side == "right")
            surf.blit(p, (px, b.bottom - 3 - p.get_height()))
        if self.who:
            w = width(self.who, "l") + 28
            nx = b.x + (182 if self.look and self.side == "left" else 18)
            panel(surf, (nx, b.y - 22, w, 36), "gold" if self.style != "paper" else "paper", False)
            text(surf, self.who, (nx + 14, b.y - 19), "l", INK if self.style != "paper" else PAPER_INK, shadow=EDGE if self.style != "paper" else None)
        y = b.y + (22 if self.who else 18)
        draw_lines(surf, self.lines, self.tx, y, self.size, ink, hot, int(self.n))
        if self.ready and not self.asking:
            d = int(self.t * 3) % 2 * 3
            x, y = b.right - 34, b.bottom - 26 + d
            for i, w in enumerate((16, 12, 8, 4)):
                surf.fill(GOLD if self.style != "paper" else hot, (x + (16 - w) // 2, y + i * 3, w, 3))
        if self.asking:
            self._choices(surf)

    def _choices(self, surf):
        size = "l" if max(width(self.game.fmt(c), "l") for c in self.choices) < 620 else "s"
        w = max(width(self.game.fmt(c), size) for c in self.choices) + 66
        rh = 40
        h = rh * len(self.choices) + 20
        r = pygame.Rect(SCREEN_W - 30 - w, self.box.y - h - 12, w, h)
        if self.look and self.side == "right":
            r.right = SCREEN_W - 210
        panel(surf, r, "window")
        for i, c in enumerate(self.choices):
            q = pygame.Rect(r.x + 8, r.y + 10 + i * rh, r.w - 16, rh - 4)
            if i == self.pick:
                panel(surf, q, "pick", False)
                cursor(surf, q.x + 8, q.centery, self.t)
            text(surf, self.game.fmt(c), (q.x + 28, q.centery - height(size) // 2), size, INK if i == self.pick else DIM)

            def go(i=i):
                self.pick = i
                self.sfx("ok")
                self.close(i)
            self.zone(q, go)


class Menu(Scene):
    """A small list of options over the picture: [(label, icon or None, enabled)] -> on_close(index or None)."""
    opaque = False

    def __init__(self, game, items, pos=None, title=None, i=0, w=0):
        super().__init__(game)
        self.items = [(it, None, True) if isinstance(it, str) else tuple(it) + (True,) * (3 - len(it)) for it in items]
        self.i, self.title = i, title
        ic = any(it[1] for it in self.items)
        self.rh = 42 if len(self.items) < 9 else 36
        self.w = max(w, max(width(it[0], "l") for it in self.items) + (92 if ic else 56), width(title, "l") + 40 if title else 0)
        self.h = self.rh * len(self.items) + 20 + (38 if title else 0)
        x, y = pos or ((SCREEN_W - self.w) // 2, (SCREEN_H - self.h) // 2)
        self.r = pygame.Rect(max(10, min(SCREEN_W - 10 - self.w, x)), max(10, min(SCREEN_H - 10 - self.h, y)), self.w, self.h)
        self.ic = ic

    def act(self, a):
        n = len(self.items)
        if a in ("up", "down"):
            self.i = (self.i + (1 if a == "down" else -1)) % n
            self.sfx("move")
        elif a == "a":
            self.choose(self.i)
        elif a == "b":
            self.sfx("back")
            self.close(None)

    def choose(self, i):
        self.i = i
        if self.items[i][2]:
            self.sfx("ok")
            self.close(i)
        else:
            self.sfx("no")

    def tap(self, pos):
        if not super().tap(pos) and not self.r.collidepoint(pos):
            self.sfx("back")
            self.close(None)
        return True

    def draw(self, surf):
        from . import icons
        self.hot = []
        panel(surf, self.r, "window")
        y = self.r.y + 10
        if self.title:
            text(surf, self.title, (self.r.centerx, y + 2), "l", GOLD, "center", shadow=EDGE)
            y += 38
        for i, (label, icon, on) in enumerate(self.items):
            q = pygame.Rect(self.r.x + 8, y + i * self.rh, self.r.w - 16, self.rh - 3)
            if i == self.i:
                panel(surf, q, "pick", False)
            x = q.x + 12
            if self.ic:
                if icon:
                    icons.draw(surf, icon, (x, q.centery - 14), 28, grey=not on)
                x += 38
            elif i == self.i:
                cursor(surf, q.x + 8, q.centery, self.t)
                x += 14
            else:
                x += 14
            text(surf, label, (x, q.centery - height("l") // 2), "l", OFF if not on else INK if i == self.i else DIM)
            self.zone(q, lambda i=i: self.choose(i))


class Amount(Scene):
    """Asks for a number -> on_close(n or None). line(n) gives the text under it."""
    opaque = False

    def __init__(self, game, title, top, line=None, icon=None, n=1):
        super().__init__(game)
        self.title, self.top, self.line, self.icon, self.n = title, max(1, top), line, icon, n
        self.r = pygame.Rect(SCREEN_W // 2 - 210, 190, 420, 220)

    def add(self, d):
        old = self.n
        self.n = max(1, min(self.top, self.n + d)) if not (d == -1 and self.n == 1) else self.top if self.t > 0.2 else 1
        if d == 1 and old == self.top:
            self.n = 1
        self.sfx("move")

    def act(self, a):
        d = {"up": 1, "down": -1, "right": 10, "left": -10}.get(a)
        if d:
            self.add(d)
        elif a == "a":
            self.sfx("ok")
            self.close(self.n)
        elif a == "b":
            self.sfx("back")
            self.close(None)

    def draw(self, surf):
        from . import icons
        self.hot = []
        dim(surf, 100)
        self.zone((0, 0, SCREEN_W, SCREEN_H), lambda: self.act("b"))
        self.zone(self.r, lambda: None)
        panel(surf, self.r, "window")
        text(surf, self.title, (self.r.centerx, self.r.y + 14), "l", INK, "center", shadow=EDGE)
        if self.icon:
            icons.draw(surf, self.icon, (self.r.x + 24, self.r.y + 62), 48)
        text(surf, "%d" % self.n, (self.r.centerx, self.r.y + 62), "x", GOLD, "center", shadow=EDGE)
        text(surf, "of %d" % self.top, (self.r.centerx, self.r.y + 104), "s", DIM, "center")
        for k, (lab, d) in enumerate((("-10", -10), ("-1", -1), ("+1", 1), ("+10", 10))):
            q = pygame.Rect(self.r.x + (24 if k < 2 else 268) + (k % 2) * 66, self.r.y + 116, 60, 34)
            panel(surf, q, "button", False)
            text(surf, lab, (q.centerx, q.y + 9), "s", INK, "center")
            self.zone(q, lambda d=d: self.add(d))
        if self.line:
            text(surf, self.line(self.n), (self.r.centerx, self.r.y + 156), "s", INK, "center")
        hints(surf, self, [("a", "Yes"), ("b", "No")], self.r.centerx, self.r.bottom - 36, "center")


class Fade(Scene):
    """Closes the picture, does something, and opens it again. kind: fade, iris, stripes, white."""
    opaque = False
    toast_ok = False

    def __init__(self, game, middle, kind="fade", time=0.32, focus=None, hold=0.0):
        super().__init__(game)
        self.middle, self.kind, self.time, self.focus, self.hold = middle, kind, time, focus or (SCREEN_W // 2, SCREEN_H // 2), hold
        self.done = False

    def act(self, a):
        pass

    def tap(self, pos):
        return True

    def update(self, dt):
        self.t += min(dt, 0.034)
        if not self.done and self.t >= self.time:
            self.done = True
            if self.middle:
                self.middle()
            self.t = self.time
        if self.t >= 2 * self.time + self.hold:
            self.close()

    def draw(self, surf):
        k = self.t / self.time if self.t < self.time else 1.0 if self.t < self.time + self.hold else 2 + self.hold / self.time - self.t / self.time
        curtain(surf, max(0.0, min(1.0, k)), self.kind, self.focus)


def curtain(surf, k, kind="fade", focus=(SCREEN_W // 2, SCREEN_H // 2)):
    """How far the picture is closed: 0 open, 1 closed."""
    if k <= 0:
        return
    if kind in ("fade", "white"):
        s = _panels.get(("curtain", kind))
        if s is None:
            s = _panels[("curtain", kind)] = pygame.Surface((SCREEN_W, SCREEN_H))
            s.fill((255, 255, 255) if kind == "white" else (8, 8, 18))
        s.set_alpha(int(255 * k))
        surf.blit(s, (0, 0))
    elif kind == "iris":
        r = int((1 - k) * 760)
        if r <= 4:
            surf.fill((8, 8, 18))
            return
        u = 8
        fx, fy = focus
        for y in range(0, SCREEN_H, u):
            d = abs(y + u // 2 - fy)
            if d >= r:
                surf.fill((8, 8, 18), (0, y, SCREEN_W, u))
            else:
                h = int((r * r - d * d) ** 0.5) // u * u
                surf.fill((8, 8, 18), (0, y, max(0, fx - h), u))
                surf.fill((8, 8, 18), (fx + h, y, SCREEN_W, u))
    elif kind == "battle":                     # tiles close from two corners
        n = 64
        for j in range(SCREEN_H // n):
            for i in range(SCREEN_W // n):
                d = (i + j if (i + j) % 2 else SCREEN_W // n + SCREEN_H // n - 2 - i - j) / 23
                w = int(n * max(0.0, min(1.0, k * 1.9 - d * 0.9)))
                if w > 0:
                    surf.fill((10, 10, 24), (i * n + (n - w) // 2, j * n + (n - w) // 2, w, w))
    elif kind == "stripes":
        n = 10
        h = SCREEN_H // n
        for i in range(n):
            w = int(SCREEN_W * min(1.0, max(0.0, k * 1.6 - i * 0.06)))
            surf.fill((8, 8, 18), (0 if i % 2 else SCREEN_W - w, i * h, w, h))


# ---------------------------------------------------------------- pop-ups
TOAST_TIME = 3.4


def draw_toast(surf, toast):
    from . import icons
    t = toast["t"]
    k = min(1.0, t * 5, (TOAST_TIME - t) * 5)
    head, body, icon = toast["head"], toast.get("body", ""), toast.get("icon")
    size = "l" if width(body, "l") <= 540 else "s"
    w = min(max(260, width(head, "s") + 84, width(body, size) + 84), 800)
    lines = layout(body, size, w - 72)[:3]
    h = 58 + (height(size) + 4) * (len(lines) - 1)
    y = int(-h - 12 + (h + 26) * k)
    r = pygame.Rect((SCREEN_W - w) // 2, y, w, h)
    panel(surf, r, toast.get("style", "gold"))
    if icon and icons.exists(icon):
        icons.draw(surf, icon, (r.x + 10, r.y + 9), 40)
    text(surf, head, (r.x + 60, r.y + 6), "s", (255, 240, 200))
    draw_lines(surf, lines, r.x + 60, r.y + (25 if size == "l" else 29), size)
