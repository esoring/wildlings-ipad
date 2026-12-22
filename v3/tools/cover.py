"""Paints the pictures of the web page around the game (tools/web/): the loading screen, its runner and the icon.

    python tools/cover.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pygame  # noqa: E402

from wildlings import creature_gfx, fx  # noqa: E402
from wildlings.scenes.title import _letters  # noqa: E402

OUT = ROOT / "tools" / "web"


def cover():
    s = pygame.Surface((1000, 640))
    s.blit(fx.backdrop("meadow0"), (0, 0))
    for sp, x, y, flip in (("Sproutle", 372, 424, True), ("Puddlet", 636, 428, False), ("Emberkit", 508, 470, False)):
        f, dx, dy = creature_gfx.frame(sp, "idle", 0, flip=flip)
        fx.shadow(s, x, y, 54, 14, 80)
        s.blit(f, (x + dx, y + dy))
    pygame.image.save(s, str(OUT / "cover.jpg"))


def logo():
    rows = [_letters("Wildlings", 118, (255, 246, 190), (255, 150, 62))[0], _letters("The Stolen Song", 44, (246, 240, 255), (186, 160, 255), (40, 26, 84))[0]]
    s = pygame.Surface((560, 200), pygame.SRCALPHA)
    for letters, gap, y in ((rows[0], 3, 0), (rows[1], 1, 112)):
        x = (560 - sum(w + gap for _, w in letters)) // 2 + (40 if y else 0)
        for f, w in letters:
            s.blit(f, (x - (4 if y else 10), y))
            x += w + gap
    pygame.image.save(s.subsurface(s.get_bounding_rect()), str(OUT / "logo.png"))


def runner():
    a, n, _ = creature_gfx.MINI["walk"]
    s = pygame.Surface((64 * n, 56), pygame.SRCALPHA)
    for i in range(n):
        f, dx, dy = creature_gfx.frame("Emberkit", "mini", a + i, flip=True)
        s.blit(f, (64 * i + 32 + dx, 54 + dy))
    pygame.image.save(s, str(OUT / "runner.png"))
    print("runner has", n, "steps")


def icon():
    s = pygame.Surface((180, 180))
    for y in range(180):
        k = y / 179
        s.fill([int(a + (b - a) * k) for a, b in zip((124, 184, 255), (108, 78, 190))], (0, y, 180, 1))
    s.blit(creature_gfx.icon("Emberkit", 150), (15, 18))
    pygame.image.save(s, str(OUT / "icon.png"))


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((960, 640))
    cover(), logo(), runner(), icon()
