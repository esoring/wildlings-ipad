"""Main loop and scene stack."""
import asyncio
import sys

import pygame

from . import clock
from . import touch

from . import audio
from .settings import SCREEN_W, SCREEN_H, FPS, TITLE, RIVAL_NAME


class Game:
    def __init__(self, headless=False):
        pygame.init()
        if not headless:
            audio.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.stack = []
        self.state = None
        self.running = True
        self.overworld = None
        self.toasts = []        # achievement pop-ups waiting to be shown
        self._ach_t = 0.0

    # ---- scene stack ----
    def push(self, scene, on_close=None):
        scene.on_close = on_close
        self.stack.append(scene)
        return scene

    def pop(self, scene, result=None):
        if scene in self.stack:
            self.stack.remove(scene)
        if scene.on_close:
            scene.on_close(result)

    def replace_all(self, scene):
        self.stack = [scene]

    @property
    def top(self):
        return self.stack[-1] if self.stack else None

    # ---- helpers ----
    def sfx(self, name):
        audio.sfx(name)

    def music(self, name):
        audio.play_music(name)

    def fmt(self, msg):
        name = self.state.name if self.state else "You"
        return str(msg).replace("{player}", name).replace("{rival}", RIVAL_NAME)

    # ---- loop ----
    def step(self, dt, events):
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            elif self.top:
                acts = touch.gesture(e)
                if acts is None:
                    self.top.handle(e)
                for kind, arg in acts or ():
                    top = self.top
                    if kind == "tap" and hasattr(top, "tap"):
                        top.tap(arg)
                    elif kind == "drag" and hasattr(top, "drag_by"):
                        rows = touch.drag_rows(top, arg)
                        if rows:
                            top.drag_by(rows)
        if self.state:
            self.state.time += dt
            if not getattr(self.top, "pause_clock", False):
                self.state.clock += dt * clock.GAME_MINUTES_PER_SECOND
        # update top scene; also let scenes below that want it (e.g. overworld anims) tick
        for sc in list(self.stack):
            if sc is self.top or getattr(sc, "always_update", False):
                sc.update(dt)
        self.check_achievements(dt)
        self.draw()

    def check_achievements(self, dt):
        """Twice a second, outside battles, unlock achievements and queue their pop-ups."""
        from .ui import TOAST_TIME
        if self.state and self.top is not None and getattr(self.top, "toast_ok", True):
            self._ach_t += dt
            if self._ach_t >= 0.5:
                self._ach_t = 0.0
                from .data import achievements
                for a in achievements.check(self.state):
                    self.toasts.append({"a": a, "t": 0.0})
        if self.toasts:
            if not self.state:
                self.toasts = []
                return
            if self.toasts[0]["t"] == 0.0:
                self.sfx("achieve")
            self.toasts[0]["t"] += dt
            if self.toasts[0]["t"] >= TOAST_TIME:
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

    async def run(self):
        """Main loop. It is async so the browser (pygbag) gets control back
        every frame; on a computer asyncio.run() drives it just the same."""
        from .scenes.title import Title
        self.push(Title(self))
        show_fps = False
        while self.running and self.stack:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            events = pygame.event.get()
            events += touch.poll(dt)         # the on-screen pad, as key events
            for e in events:
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F3:
                    show_fps = not show_fps   # F3: frame-rate counter
            self.step(dt, events)
            if show_fps:
                from .ui import text
                text(self.screen, "%d fps" % round(self.clock.get_fps()), (8, 6), 24, (255, 255, 255),
                     shadow=(0, 0, 0))
            pygame.display.flip()
            await asyncio.sleep(0)
        if sys.platform != "emscripten":
            pygame.quit()
