"""Main loop and scene stack."""
import asyncio
import sys

import pygame

from . import audio, settings, touch
from .settings import FPS, SCREEN_H, SCREEN_W, TITLE

GAME_MINUTES_PER_SECOND = 1.0


class Game:
    def __init__(self, headless=False):
        pygame.init()
        settings.load()
        if not headless:
            audio.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.stack = []
        self.state = None
        self.running = True
        self.overworld = None
        self.toasts = []
        self.headless = headless      # tests: no sound, no automatic saving
        self.troubles = []            # when mistakes in the code happened lately

    # ---------------------------------------------------------------- scenes
    def push(self, scene, on_close=None):
        scene.on_close = on_close
        self.stack.append(scene)
        return scene

    def pop(self, scene, result=None):
        if scene in self.stack:
            self.stack.remove(scene)
        fn, scene.on_close = scene.on_close, None
        if fn:
            fn(result)

    def replace_all(self, scene):
        self.stack = [scene]

    @property
    def top(self):
        return self.stack[-1] if self.stack else None

    # ---------------------------------------------------------------- helpers
    def sfx(self, name):
        audio.sfx(name)

    def music(self, name):
        audio.play_music(name)

    def voice(self, look):
        audio.voice(look)

    def fmt(self, msg):
        s = self.state
        return str(msg).replace("{player}", s.name if s else "Kit").replace("{partner}", s.partner_name() if s else "partner")

    def toast(self, head, body="", icon=None, style="gold", sound="achieve"):
        self.toasts.append({"head": head, "body": body, "icon": icon, "style": style, "sound": sound, "t": 0.0})

    # ---------------------------------------------------------------- loop
    def events(self, events):
        acted = False            # taps belong to the last picture: after a key or a tap, what was there may be gone
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
                continue
            top = self.top
            if not top:
                return
            if e.type in (pygame.KEYDOWN, pygame.KEYUP):
                settings.touch_mode = bool(getattr(e, "pad", False))
                if e.type == pygame.KEYDOWN and top.key(e):
                    continue
                a = settings.action(e)
                if a is None:
                    continue
                if a == "menu" and not top.wants_menu:
                    a = "b"
                if e.type == pygame.KEYDOWN:
                    acted = True
                    top.act(a)
                else:
                    top.release(a)
                continue
            if e.type == pygame.MOUSEWHEEL:
                top.wheel(e.y)
                continue
            for kind, arg in touch.gesture(e) or ():
                top = self.top
                if kind == "tap" and not acted:
                    if e.type == pygame.FINGERUP:
                        settings.touch_mode = True
                    acted = True
                    top.tap(arg)
                elif kind == "drag":
                    if hasattr(top, "drag_px"):
                        top.drag_px(arg)
                    elif hasattr(top, "drag_by"):
                        rows = touch.drag_rows(top, arg[1])
                        if rows:
                            top.drag_by(rows)

    def step(self, dt, events=()):
        self.events(events)
        for a in touch.repeats(dt):
            if self.top and not self.top.wants_menu:
                self.top.act(a)
        if self.state:
            self.state.time += dt
            if self.top is not None and not self.top.pause_clock:
                self.state.clock += dt * GAME_MINUTES_PER_SECOND
        for sc in list(self.stack):
            if sc is self.top or sc.always_update:
                sc.update(dt)
        self._toasts(dt)
        audio.update(dt)
        self.draw()

    def _toasts(self, dt):
        from .ui import TOAST_TIME
        t = self.toasts[0] if self.toasts else None
        if t and (t["t"] > 0 or self.top is not None and self.top.toast_ok):        # one that has begun runs out, wherever the player goes
            if t["t"] == 0.0 and t["sound"]:
                self.sfx(t["sound"])
            t["t"] += dt
            if t["t"] >= TOAST_TIME:
                self.toasts.pop(0)

    def draw(self):
        start = 0
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].opaque:
                start = i
                break
        for sc in self.stack[start:]:
            sc.draw(self.screen)
        if self.toasts and self.toasts[0]["t"] > 0:
            from .ui import draw_toast
            draw_toast(self.screen, self.toasts[0])

    def trouble(self, e):
        """A mistake in the code must not freeze the picture: one is skipped, several in a row lead back to the title."""
        import traceback
        from .scenes.title import Title
        from .ui import Dialogue
        traceback.print_exception(e)
        now = pygame.time.get_ticks()
        self.troubles = [t for t in self.troubles if now - t < 3000] + [now]
        if len(self.troubles) < 5:
            return
        self.troubles = []
        at = traceback.extract_tb(e.__traceback__)[-1]
        self.toasts = []
        self.replace_all(Title(self, True))
        self.push(Dialogue(self, ["Something went wrong, and the game had to stop there. Your last save is safe.",
                                  "If you report it, please mention this: *%s* in %s, line %s." % (type(e).__name__, at.filename.rsplit("/", 1)[-1], at.lineno)]))

    async def run(self):
        """Async, so the browser gets control back every frame; on a computer asyncio.run() drives it just the same."""
        from .scenes.title import Title
        self.push(Title(self))
        show = False
        while self.running and self.stack:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            events = pygame.event.get() + touch.poll(dt)
            for e in events:
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F3:
                    show = not show
            try:
                self.step(dt, events)
            except Exception as e:
                self.trouble(e)
            if show:
                from .ui import text
                text(self.screen, "%d fps" % round(self.clock.get_fps()), (SCREEN_W - 8, 6), "s", (255, 255, 255), "right", shadow=(0, 0, 0))
            pygame.display.flip()
            await asyncio.sleep(0)
        if sys.platform != "emscripten":
            pygame.quit()
