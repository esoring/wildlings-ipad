"""The Region Map: every area you have visited, drawn onto a map of Aldermere.

Unvisited areas stay hidden in the fog; a dotted trail hints that a road leads
somewhere new. With the Skyglider you can fly to any visited town or city.
"""
import math

import pygame

from .. import clock, touch
from ..data.maps import MAPS, OUTDOOR
from ..settings import SCREEN_W, SCREEN_H, CONFIRM_KEYS, CANCEL_KEYS, UP_KEYS, DOWN_KEYS, LEFT_KEYS, RIGHT_KEYS, TEXT
from ..sprites import THEMES, shade, mix
from ..ui import Scene, Dialogue, Fade, panel, text, font, is_key, weather_icon, wrap

NODES = {
    "willowbrook": (300, 560), "sunny_meadow": (300, 494), "mossveil_forest": (300, 428),
    "brightwater_city": (300, 350), "fernhollow": (172, 350), "mirewood_marsh": (150, 448),
    "echo_caves": (430, 350), "tidewater_coast": (560, 370), "ironridge_city": (590, 268),
    "dunesea_desert": (716, 252), "sunspire_oasis": (842, 262), "cinder_volcano": (300, 270),
    "frostpeak_pass": (230, 204), "aurora_city": (300, 140), "shadow_ruins": (420, 108),
    "skyreach_summit": (540, 84),
}
KIND = {"willowbrook": "town", "sunny_meadow": "route", "mossveil_forest": "forest", "brightwater_city": "city",
        "fernhollow": "town", "mirewood_marsh": "marsh", "echo_caves": "cave", "tidewater_coast": "coast",
        "ironridge_city": "city", "dunesea_desert": "desert", "sunspire_oasis": "oasis",
        "cinder_volcano": "volcano", "frostpeak_pass": "snow", "aurora_city": "city", "shadow_ruins": "ruins",
        "skyreach_summit": "summit"}
DESC = {
    "willowbrook": "Your quiet home village by the sea.",
    "sunny_meadow": "Rolling hills full of young Wildlings.",
    "mossveil_forest": "An old, mossy forest. Spooky things stir at night.",
    "brightwater_city": "The bright heart of Aldermere, with a museum, a station and a cafe. Warden: Juno (Volt).",
    "fernhollow": "A leafy little town at the edge of the marsh. Warden: Ivy (Grove).",
    "mirewood_marsh": "Misty wetlands full of TOXIC and WATER Wildlings.",
    "echo_caves": "Dark, echoing tunnels between the city and the coast.",
    "tidewater_coast": "Sunny beaches and the harbour of Port Saltmere. Warden: Marlow (Tide).",
    "ironridge_city": "A city of mines, rails and forges. Warden: Forge (Metal).",
    "dunesea_desert": "Endless dunes, sandstorms and an ancient Sun Shrine.",
    "sunspire_oasis": "A green jewel in the desert. Warden: Sahra (Dune).",
    "cinder_volcano": "A smoking volcano beyond the Ranger Gate. Warden: Pyra (Ember).",
    "frostpeak_pass": "A snowy mountain pass with a cozy lodge. Warden: Glacia (Frost).",
    "aurora_city": "The city of the northern lights. Warden: Lyra (Starlit).",
    "shadow_ruins": "Ancient ruins, shrouded in fog and old secrets.",
    "skyreach_summit": "The roof of the world, high above the clouds.",
}
CLIMATE = {"meadow": "temperate", "town": "temperate", "forest": "forest", "cave": "cave", "coast": "coast",
           "volcano": "volcano", "snow": "snow", "ruins": "ruins", "summit": "summit", "city": "city",
           "desert": "desert", "marsh": "marsh", "neon": "city", "industrial": "city", "oasis": "desert"}
LAND = (226, 214, 176)


def links():
    out = set()
    for k in OUTDOOR:
        for digit, target in MAPS[k].get("warps", {}).items():
            if len(target) == 2:
                out.add(tuple(sorted((k, target[0]))))
    return sorted(out)


def fly_point(key):
    """Where the Skyglider lands: in front of the town's Haven (or None for wild areas)."""
    spec = MAPS[key]
    for b in spec.get("buildings", []):
        if b[2] in ("heal", "haven2"):
            from ..data.interiors import SIZES
            w, h = SIZES[b[2]]
            return (b[0] + w // 2, b[1] + h)
    if "start" in spec:
        return tuple(spec["start"])
    return None


def outer_map(key):
    spec = MAPS.get(key, {})
    return spec["interior"]["outer"] if spec.get("interior") else key


class WorldMap(Scene):
    def __init__(self, game, fly=None):
        super().__init__(game)
        st = game.state
        self.here = outer_map(st.map)
        self.visited = [k for k in OUTDOOR if k in st.visited or k == self.here]
        self.can_fly = bool(st.bag.get("Skyglider")) if fly is None else bool(fly and st.bag.get("Skyglider"))
        self.indoors = bool(MAPS.get(st.map, {}).get("interior"))
        self.sel = self.here if self.here in NODES else (self.visited[0] if self.visited else None)
        self.links = links()
        self.bg = None

    # ------------------------------------------------------------------
    def handle(self, event):
        if is_key(event, CANCEL_KEYS) or (event.type == pygame.KEYDOWN and event.key == pygame.K_m):
            self.close()
            return
        for keys, (dx, dy) in ((UP_KEYS, (0, -1)), (DOWN_KEYS, (0, 1)), (LEFT_KEYS, (-1, 0)), (RIGHT_KEYS, (1, 0))):
            if is_key(event, keys):
                self.step(dx, dy)
                return
        if is_key(event, CONFIRM_KEYS) and self.sel:
            self.try_fly()

    def tap(self, pos):
        """Tap an area to read about it; with the Skyglider, tap it again to fly there."""
        best, best_d = None, 34 ** 2
        for k in self.visited:
            if k in NODES:
                x, y = NODES[k]
                d = (x - pos[0]) ** 2 + (y + 8 - pos[1]) ** 2
                if d < best_d:
                    best, best_d = k, d
        if best is None:
            return
        if best == self.sel:
            self.try_fly()
        else:
            self.sel = best
            self.game.sfx("move")

    def step(self, dx, dy):
        if not self.sel:
            return
        sx, sy = NODES[self.sel]
        best, best_d = None, 1e9
        for k in self.visited:
            if k == self.sel or k not in NODES:
                continue
            x, y = NODES[k]
            vx, vy = x - sx, y - sy
            along = vx * dx + vy * dy
            if along <= 0:
                continue
            across = abs(vx * dy - vy * dx)
            d = along + across * 2.2
            if d < best_d:
                best, best_d = k, d
        if best:
            self.sel = best
            self.game.sfx("move")

    def try_fly(self):
        g = self.game
        if not self.can_fly:
            return
        dest = fly_point(self.sel)
        if dest is None:
            g.push(Dialogue(g, "The Skyglider can only land in towns and cities."))
            return
        if self.indoors:
            g.push(Dialogue(g, "You can't unfold a Skyglider indoors! Step outside first."))
            return
        if self.sel == self.here:
            g.push(Dialogue(g, "You're already here!"))
            return
        name = MAPS[self.sel]["name"]

        def answer(r):
            if r == 0:
                self.fly_to(self.sel, dest)

        g.push(Dialogue(g, "Fly to %s?" % name, choices=["Fly!", "Not now"]), answer)

    def fly_to(self, key, dest):
        g = self.game
        ow = g.overworld
        g.sfx("fly")
        g.state.bump("flights")
        # close the map and any menus it was opened from
        while g.top is not None and g.top is not ow:
            g.pop(g.top)

        def mid():
            ow.load_map(key, dest[0], dest[1], "down")

        g.push(Fade(g, mid, 1.0, color=(250, 250, 255)))

    # ------------------------------------------------------------------
    def paint_background(self):
        s = pygame.Surface((SCREEN_W, SCREEN_H))
        for y in range(SCREEN_H):
            pygame.draw.line(s, mix((40, 90, 150), (26, 60, 110), y / SCREEN_H), (0, y), (SCREEN_W, y))
        for i in range(70):
            x = (i * 137) % SCREEN_W
            y = (i * 71) % SCREEN_H
            pygame.draw.line(s, (70, 120, 180), (x, y), (x + 8, y))
        # the island, half lost in fog: a union of soft discs around every area
        fog = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for k, (x, y) in NODES.items():
            pygame.draw.circle(fog, LAND + (255,), (x, y), 74)
        for a, b in self.links:
            pygame.draw.line(fog, LAND + (255,), NODES[a], NODES[b], 90)
        edge = pygame.mask.from_surface(fog).outline()
        s.blit(fog, (0, 0))
        if len(edge) > 2:
            pygame.draw.lines(s, (150, 130, 96), True, edge, 3)
        # explored land takes on its own colours
        land = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for k in self.visited:
            th = THEMES[MAPS[k]["theme"]]
            col = th.get("lawn", th["ground"]) if MAPS[k]["theme"] in ("city", "neon", "industrial") else th["ground"]
            x, y = NODES[k]
            for r, a in ((70, 70), (56, 120), (40, 200)):
                pygame.draw.circle(land, col + (a,), (x, y), r)
        s.blit(land, (0, 0))
        # paper grain
        for i in range(900):
            x, y = (i * 193) % SCREEN_W, (i * 389) % SCREEN_H
            if s.get_at((x, y))[2] < 150:
                s.set_at((x, y), shade(s.get_at((x, y))[:3], 0.92))
        return s

    def draw_icon(self, surf, kind, x, y):
        if kind == "city":
            for dx, h, c in ((-9, 16, (150, 160, 190)), (0, 24, (120, 140, 180)), (9, 12, (180, 170, 200))):
                pygame.draw.rect(surf, c, (x + dx - 4, y + 6 - h, 8, h))
                pygame.draw.rect(surf, (40, 40, 60), (x + dx - 4, y + 6 - h, 8, h), 1)
                for wy in range(y + 9 - h, y + 4, 4):
                    pygame.draw.line(surf, (250, 230, 140), (x + dx - 2, wy), (x + dx + 1, wy))
        elif kind == "town":
            pygame.draw.rect(surf, (240, 230, 210), (x - 8, y - 4, 16, 11))
            pygame.draw.polygon(surf, (200, 80, 70), [(x - 11, y - 3), (x, y - 13), (x + 11, y - 3)])
            pygame.draw.rect(surf, (120, 80, 50), (x - 2, y + 1, 4, 6))
            pygame.draw.rect(surf, (40, 40, 60), (x - 8, y - 4, 16, 11), 1)
        elif kind in ("forest", "marsh"):
            for dx in (-7, 6, 0):
                pygame.draw.polygon(surf, (40, 110, 60) if kind == "forest" else (70, 110, 70),
                                    [(x + dx - 7, y + 6), (x + dx, y - 12 + abs(dx)), (x + dx + 7, y + 6)])
        elif kind == "cave":
            pygame.draw.polygon(surf, (120, 110, 100), [(x - 13, y + 7), (x - 4, y - 12), (x + 6, y - 9), (x + 14, y + 7)])
            pygame.draw.ellipse(surf, (30, 24, 30), (x - 5, y - 2, 10, 9))
        elif kind == "coast":
            pygame.draw.circle(surf, (250, 210, 90), (x - 6, y - 4), 6)
            pygame.draw.arc(surf, (60, 130, 220), (x - 12, y - 2, 24, 14), math.pi, 2 * math.pi, 3)
        elif kind == "desert":
            pygame.draw.ellipse(surf, (230, 190, 120), (x - 14, y - 2, 28, 10))
            pygame.draw.rect(surf, (80, 150, 80), (x - 2, y - 12, 4, 14))
            pygame.draw.rect(surf, (80, 150, 80), (x - 7, y - 8, 3, 6))
            pygame.draw.rect(surf, (80, 150, 80), (x + 4, y - 6, 3, 5))
        elif kind == "oasis":
            pygame.draw.ellipse(surf, (60, 170, 210), (x - 12, y - 2, 24, 10))
            pygame.draw.line(surf, (130, 90, 50), (x + 4, y + 2), (x + 6, y - 12), 3)
            for a in (-2.6, -1.9, -1.2, -0.5):
                pygame.draw.line(surf, (60, 150, 70), (x + 6, y - 12), (x + 6 + 9 * math.cos(a), y - 12 + 6 * math.sin(a) + 4), 3)
        elif kind in ("volcano", "snow", "summit"):
            col = {"volcano": (120, 80, 70), "snow": (200, 214, 236), "summit": (170, 180, 220)}[kind]
            pygame.draw.polygon(surf, col, [(x - 15, y + 7), (x, y - 14), (x + 15, y + 7)])
            if kind == "volcano":
                pygame.draw.polygon(surf, (250, 120, 40), [(x - 4, y - 8), (x, y - 14), (x + 4, y - 8)])
            else:
                pygame.draw.polygon(surf, (255, 255, 255), [(x - 5, y - 7), (x, y - 14), (x + 5, y - 7)])
            pygame.draw.polygon(surf, (40, 40, 60), [(x - 15, y + 7), (x, y - 14), (x + 15, y + 7)], 1)
        elif kind == "ruins":
            for dx in (-8, 0, 8):
                pygame.draw.rect(surf, (150, 130, 180), (x + dx - 3, y - 10 + abs(dx) // 2, 6, 17 - abs(dx) // 2))
            pygame.draw.rect(surf, (120, 100, 150), (x - 12, y + 5, 24, 3))
        else:
            pygame.draw.circle(surf, (250, 240, 220), (x, y), 6)
            pygame.draw.circle(surf, (40, 40, 60), (x, y), 6, 2)

    def draw(self, surf):
        st = self.game.state
        if self.bg is None:
            self.bg = self.paint_background()
        surf.blit(self.bg, (0, 0))
        vis = set(self.visited)
        # roads: walked ones solid, roads into the unknown fade out
        for a, b in self.links:
            pa, pb = NODES[a], NODES[b]
            if a in vis and b in vis:
                pygame.draw.line(surf, (120, 90, 60), pa, pb, 6)
                pygame.draw.line(surf, (236, 214, 160), pa, pb, 2)
            elif a in vis or b in vis:
                src, dst = (pa, pb) if a in vis else (pb, pa)
                for i in range(1, 6):
                    t = i / 12
                    x = src[0] + (dst[0] - src[0]) * t
                    y = src[1] + (dst[1] - src[1]) * t
                    pygame.draw.circle(surf, (120, 90, 60), (int(x), int(y)), 3 - i // 3)
        # areas
        for k in self.visited:
            x, y = NODES[k]
            selected = k == self.sel
            if selected:
                r = 24 + int(2 * math.sin(self.t * 5))
                pygame.draw.circle(surf, (255, 240, 140), (x, y), r, 3)
            pygame.draw.circle(surf, (250, 246, 230), (x, y), 17)
            pygame.draw.circle(surf, (90, 70, 50), (x, y), 17, 2)
            self.draw_icon(surf, KIND.get(k, "route"), x, y + 2)
            if fly_point(k) and any(b[2] in ("heal", "haven2") for b in MAPS[k].get("buildings", [])):
                hx, hy = x + 14, y - 14
                pygame.draw.circle(surf, (255, 255, 255), (hx, hy), 7)
                pygame.draw.circle(surf, (230, 80, 100), (hx - 2, hy - 1), 3)
                pygame.draw.circle(surf, (230, 80, 100), (hx + 2, hy - 1), 3)
                pygame.draw.polygon(surf, (230, 80, 100), [(hx - 5, hy), (hx + 5, hy), (hx, hy + 5)])
            label = MAPS[k]["name"].split(" & ")[0]
            f = font(17, True)
            w = f.size(label)[0]
            lx, ly = x - w // 2, y + 20
            pygame.draw.rect(surf, (250, 246, 230), (lx - 4, ly - 1, w + 8, 18), border_radius=4)
            text(surf, label, (lx, ly), 17, (60, 46, 36), bold=True)
        # you are here
        if self.here in NODES:
            from .. import sprites
            x, y = NODES[self.here]
            img = sprites.person("player", "down", 0)
            bob = int(abs(math.sin(self.t * 4)) * 4)
            surf.blit(img, (x - img.get_width() // 2, y - 50 - bob))
        # title and info
        panel(surf, pygame.Rect(16, 12, 300, 48), fill=(250, 246, 230))
        text(surf, "Region Map of Aldermere", (32, 24), 24, (70, 50, 40), bold=True)
        explored = "%d / %d areas explored" % (len(self.visited), len(OUTDOOR))
        text(surf, explored, (SCREEN_W - 20, 20), 20, (240, 240, 250), right=True, bold=True)
        if self.sel:
            r = pygame.Rect(560, 430, 384, 196)
            panel(surf, r, fill=(250, 246, 230))
            spec = MAPS[self.sel]
            text(surf, spec["name"], (r.x + 16, r.y + 12), 24, (70, 50, 40), bold=True)
            y = r.y + 46
            for line in wrap(DESC.get(self.sel, ""), font(19), r.w - 32):
                text(surf, line, (r.x + 16, y), 19, TEXT)
                y += 22
            climate = spec.get("climate") or CLIMATE.get(spec["theme"], "temperate")
            kind = clock.weather(climate, st.clock) if climate not in ("cave", "indoor") else "none"
            night = st.phase in ("night", "dusk")
            if kind != "none":
                weather_icon(surf, kind, r.x + 30, r.bottom - 30, night)
                from ..data.types import WEATHER_NAMES
                text(surf, "Now: " + WEATHER_NAMES.get(kind, kind), (r.x + 50, r.bottom - 42), 19, TEXT, bold=True)
            else:
                text(surf, "Underground - no weather", (r.x + 16, r.bottom - 42), 19, TEXT, bold=True)
            if self.can_fly and fly_point(self.sel) and self.sel != self.here:
                text(surf, "Tap again: fly", (r.right - 16, r.bottom - 42), 19, (40, 120, 200), right=True, bold=True)
        hint = "Tap an area to read about it.   B / MAP: close" + ("   Tap a town again to fly." if self.can_fly else "")
        text(surf, hint, (20, SCREEN_H - 26), 18, (230, 236, 250))
