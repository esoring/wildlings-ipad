"""Creature sprites: layered, shaded pixel art drawn entirely in code.

Each creature is built from parts (legs, body, head, features). Every part is
drawn flat on its own layer, then shaded automatically from its silhouette
(light comes from the top left). A dark seam is added where it overlaps what is
already there. Finally the face (big shiny eyes, blush, mouth) and an outline are
added. Geometry is written in 64x64 units and rendered on a 96x96 canvas.
"""
import math
import random

import pygame

from .data.species import SPECIES

CV = 96                 # canvas size in pixels
K = CV / 64             # geometry units -> canvas pixels
GROUND = 58             # feet line in geometry units
OUTLINE = (28, 22, 40)
_cache = {}


# ---------------------------------------------------------------------------
# helpers (coordinates in 64-unit geometry space)
def shade(c, f):
    if f >= 1:
        return tuple(min(255, int(v + (255 - v) * (f - 1))) for v in c[:3])
    return tuple(max(0, int(v * f)) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def E(s, col, cx, cy, rx, ry, width=0):
    r = pygame.Rect(round((cx - rx) * K), round((cy - ry) * K), max(1, round(rx * 2 * K)), max(1, round(ry * 2 * K)))
    pygame.draw.ellipse(s, col, r, max(1, round(width * K)) if width else 0)


def C(s, col, cx, cy, r):
    pygame.draw.circle(s, col, (round(cx * K), round(cy * K)), max(1, round(r * K)))


def P(s, col, pts):
    pygame.draw.polygon(s, col, [(round(x * K), round(y * K)) for x, y in pts])


def L(s, col, a, b, w=1):
    pygame.draw.line(s, col, (round(a[0] * K), round(a[1] * K)), (round(b[0] * K), round(b[1] * K)),
                     max(1, round(w * K)))


def R(s, col, x, y, w, h, radius=0):
    pygame.draw.rect(s, col, (round(x * K), round(y * K), max(1, round(w * K)), max(1, round(h * K))),
                     border_radius=round(radius * K))


# ---------------------------------------------------------------------------
# shading pipeline
def _mask(surf):
    return pygame.mask.from_surface(surf, 90)


def _edge(m, dx, dy):
    """Pixels of m whose neighbour at (x+dx, y+dy) lies outside m."""
    s = pygame.Mask(m.get_size())
    s.draw(m, (-dx, -dy))
    r = m.copy()
    r.erase(s, (0, 0))
    return r


def _apply(surf, region, mult=None, add=None):
    if region.count() == 0:
        return surf
    alt = surf.copy()
    if mult:
        alt.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
    if add:
        alt.fill(add, special_flags=pygame.BLEND_RGB_ADD)
    return region.to_surface(setsurface=alt, unsetsurface=surf)


def shade_layer(lay):
    m = _mask(lay)
    if m.count() == 0:
        return lay
    mid = _edge(m, 5, 8)
    low = _edge(m, 2, 4)
    rim = _edge(m, 1, 1)
    hi = _edge(m, -1, -2)
    hi.erase(low, (0, 0))
    glow = _edge(m, -3, -5)
    glow.erase(hi, (0, 0))
    glow.erase(mid, (0, 0))
    lay = _apply(lay, mid, (222, 216, 236))
    lay = _apply(lay, low, (206, 196, 226))
    lay = _apply(lay, rim, (190, 180, 214))
    lay = _apply(lay, glow, add=(16, 16, 12))
    lay = _apply(lay, hi, add=(52, 48, 34))
    return lay


def seam(canvas, lay):
    """Darken the pixels of canvas that ring the new layer: an inner outline."""
    m = _mask(lay)
    d = pygame.Mask(m.get_size())
    for o in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.draw(m, o)
    d.erase(m, (0, 0))
    ring = d.overlap_mask(_mask(canvas), (0, 0))
    return _apply(canvas, ring, (92, 82, 118))


def outlined(surf, color=OUTLINE):
    sil = _mask(surf).to_surface(setcolor=color + (255,), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(sil, (dx, dy))
    out.blit(surf, (0, 0))
    return out


class Art:
    def __init__(self):
        self.canvas = pygame.Surface((CV, CV), pygame.SRCALPHA)
        self.lay = None

    def begin(self):
        self.lay = pygame.Surface((CV, CV), pygame.SRCALPHA)
        return self.lay

    def end(self, shaded=True, line=True):
        lay, self.lay = self.lay, None
        if shaded:
            lay = shade_layer(lay)
        if line:
            self.canvas = seam(self.canvas, lay)
        self.canvas.blit(lay, (0, 0))


# ---------------------------------------------------------------------------
# geometry
def _geom(shape, s):
    g = {"eyes": "side"}
    if shape == "quad":
        bw, bh, leg = 30 * s, 16 * s, 8 * s
        bx, by = 34, GROUND - leg - bh / 2 + 2
        g.update(bw=bw, bh=bh, bx=bx, by=by, leg=leg,
                 head=(bx - bw * 0.48, by - bh * 0.55, 9 * s),
                 tail=(bx + bw * 0.47, by - bh * 0.15), back=(bx + bw * 0.05, by - bh * 0.48))
    elif shape == "biped":
        bw, bh, leg = 18 * s, 22 * s, 6 * s
        bx, by = 32, GROUND - leg - bh / 2 + 2
        g.update(bw=bw, bh=bh, bx=bx, by=by, leg=leg, eyes="front",
                 head=(bx - 1, by - bh * 0.5 - 7 * s, 10 * s),
                 tail=(bx + bw * 0.45, by + bh * 0.2), back=(bx + 2, by - bh * 0.3))
    elif shape == "bird":
        bw, bh, leg = 22 * s, 16 * s, 7 * s
        bx, by = 34, GROUND - leg - bh / 2 + 2
        g.update(bw=bw, bh=bh, bx=bx, by=by, leg=leg,
                 head=(bx - bw * 0.42, by - bh * 0.68, 7.5 * s),
                 tail=(bx + bw * 0.45, by - bh * 0.05), back=(bx + bw * 0.1, by - bh * 0.4))
    elif shape == "blob":
        bw, bh = 30 * s, 24 * s
        bx, by = 32, GROUND - bh / 2
        g.update(bw=bw, bh=bh, bx=bx, by=by, eyes="front", headless=True,
                 head=(bx, by - bh * 0.12, bh * 0.5),
                 tail=(bx + bw * 0.45, by + bh * 0.05), back=(bx + bw * 0.1, by - bh * 0.42))
    elif shape == "serpent":
        pts = []
        n = 10
        for i in range(n):
            t = i / (n - 1)
            x = 52 - 30 * t * (0.6 + 0.4 * s)
            y = GROUND - 6 - (math.sin(t * math.pi * 1.6) * 5 + t * 22) * s
            r = (4 + 5 * t) * s
            pts.append((x, y, r))
        hx, hy, _ = pts[-1]
        g.update(pts=pts, bx=32, by=GROUND - 16 * s, bw=28 * s, bh=20 * s,
                 head=(hx - 3 * s, hy - 3 * s, 9 * s), tail=(pts[0][0], pts[0][1]),
                 back=(pts[n // 2][0], pts[n // 2][1] - pts[n // 2][2]))
    elif shape == "bug":
        bx, by = 34, GROUND - 9 * s
        g.update(bx=bx, by=by, bw=28 * s, bh=14 * s,
                 head=(bx - 14 * s, by - 4 * s, 6.5 * s),
                 tail=(bx + 18 * s, by), back=(bx + 2 * s, by - 7 * s))
    elif shape == "fish":
        bw, bh = 26 * s, 18 * s
        bx, by = 32, 34
        g.update(bw=bw, bh=bh, bx=bx, by=by, float=True, headless=True,
                 head=(bx - bw * 0.28, by - bh * 0.08, bh * 0.45),
                 tail=(bx + bw * 0.5, by), back=(bx, by - bh * 0.5))
    elif shape == "golem":
        bw, bh = 30 * s, 28 * s
        bx, by = 32, GROUND - 5 * s - bh / 2
        g.update(bw=bw, bh=bh, bx=bx, by=by, eyes="front",
                 head=(bx, by - bh * 0.5 - 1 * s, 9 * s),
                 tail=(bx + bw * 0.5, by), back=(bx, by - bh * 0.5))
    elif shape == "wisp":
        bx, by = 32, 30
        r = 12 * s
        g.update(bx=bx, by=by, bw=r * 2, bh=r * 2, r=r, eyes="front", float=True, headless=True,
                 head=(bx, by, r), tail=(bx + r * 0.8, by - r * 0.6), back=(bx, by - r))
    # Young creatures get big chibi heads.
    cute = max(0.0, min(1.0, (0.86 - s) / 0.34))
    g["cute"] = cute
    if not g.get("headless") and shape != "golem":
        hx, hy, hr = g["head"]
        hs = 1 + 0.3 * cute
        g["head"] = (hx - hr * (hs - 1) * 0.35, hy - hr * (hs - 1) * 0.75, hr * hs)
    return g


# ---------------------------------------------------------------------------
# bodies
def _draw_body(A, shape, g, c1, c2, s):
    dark = shade(c1, 0.8)
    cute = g["cute"]
    if shape == "quad":
        bx, by, bw, bh, leg = g["bx"], g["by"], g["bw"], g["bh"], g["leg"]
        lw = 5.5 * s * (1 + 0.15 * cute)
        for group in ((1, 3), (0, 2)):
            lay = A.begin()
            for i, dx in enumerate((-0.30, -0.10, 0.16, 0.36)):
                if i not in group:
                    continue
                x = bx + dx * bw + (1.5 * s if i in (1, 3) else 0)
                col = dark if i in (1, 3) else c1
                R(lay, col, x - lw / 2, by, lw, GROUND - by, radius=lw * 0.45)
            A.end()
        lay = A.begin()
        E(lay, c1, bx, by, bw / 2, bh / 2)
        E(lay, c2, bx - bw * 0.05, by + bh * 0.24, bw * 0.32, bh * 0.22)
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, c1, hx, hy, hr)
        E(lay, c2, hx - hr * 0.55, hy + hr * 0.42, hr * 0.62, hr * 0.42)
        A.end()
        C(A.canvas, OUTLINE, hx - hr * 1.08, hy + hr * 0.22, max(0.8, hr * 0.13))
    elif shape == "biped":
        bx, by, bw, bh, leg = g["bx"], g["by"], g["bw"], g["bh"], g["leg"]
        lay = A.begin()
        for dx in (-0.25, 0.25):
            R(lay, dark, bx + dx * bw - 3.2 * s, by + bh * 0.3, 6.4 * s, GROUND - by - bh * 0.3, radius=2.6 * s)
        A.end()
        lay = A.begin()
        E(lay, c1, bx, by, bw / 2, bh / 2)
        E(lay, c2, bx, by + bh * 0.1, bw * 0.3, bh * 0.32)
        A.end()
        lay = A.begin()
        for side in (-1, 1):
            E(lay, shade(c1, 0.92), bx + side * bw * 0.52, by - bh * 0.02, 3.4 * s, 6.5 * s)
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, c1, hx, hy, hr)
        A.end()
    elif shape == "bird":
        bx, by, bw, bh, leg = g["bx"], g["by"], g["bw"], g["bh"], g["leg"]
        lay = A.begin()
        for dx in (-3, 3):
            L(lay, (230, 160, 60), (bx + dx * s, by + bh * 0.3), (bx + dx * s, GROUND), max(1, 1.6 * s))
            L(lay, (230, 160, 60), (bx + dx * s, GROUND), (bx + dx * s - 3 * s, GROUND), max(1, 1.4 * s))
        A.end(shaded=False, line=False)
        lay = A.begin()
        tx, ty = g["tail"]
        P(lay, dark, [(tx - 4 * s, ty - 3 * s), (tx + 9 * s, ty - 8 * s), (tx + 10 * s, ty + 1 * s), (tx - 4 * s, ty + 4 * s)])
        A.end()
        lay = A.begin()
        E(lay, c1, bx, by, bw / 2, bh / 2)
        E(lay, c2, bx - bw * 0.15, by + bh * 0.15, bw * 0.3, bh * 0.28)
        A.end()
        lay = A.begin()
        E(lay, dark, bx + bw * 0.1, by - bh * 0.02, bw * 0.34, bh * 0.3)
        P(lay, dark, [(bx + bw * 0.1, by - bh * 0.1), (bx + bw * 0.52, by + bh * 0.05), (bx + bw * 0.3, by + bh * 0.25)])
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, c1, hx, hy, hr)
        A.end()
        lay = A.begin()
        P(lay, (250, 190, 60), [(hx - hr * 0.78, hy - hr * 0.1), (hx - hr * 1.75, hy + hr * 0.22),
                                (hx - hr * 0.78, hy + hr * 0.52)])
        A.end()
    elif shape == "blob":
        bx, by, bw, bh = g["bx"], g["by"], g["bw"], g["bh"]
        lay = A.begin()
        for side in (-1, 1):
            E(lay, dark, bx + side * bw * 0.28, GROUND - 2 * s, 5 * s, 3 * s)
        A.end()
        lay = A.begin()
        E(lay, c1, bx, by, bw / 2, bh / 2)
        E(lay, c2, bx, by + bh * 0.22, bw * 0.3, bh * 0.22)
        A.end()
    elif shape == "serpent":
        pts = g["pts"]
        lay = A.begin()
        for i, (x, y, r) in enumerate(pts):
            C(lay, c1, x, y, r)
        for x, y, r in pts[1:]:
            E(lay, c2, x, y + r * 0.5, r * 0.7, r * 0.32)
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, c1, hx, hy, hr)
        E(lay, c2, hx - hr * 0.5, hy + hr * 0.45, hr * 0.6, hr * 0.35)
        A.end()
    elif shape == "bug":
        bx, by = g["bx"], g["by"]
        lay = A.begin()
        for dx in (-9, -3, 3):
            x = bx + dx * s
            L(lay, OUTLINE, (x, by + 2 * s), (x - 3 * s, GROUND), max(1, 1.3 * s))
            L(lay, OUTLINE, (x + 2 * s, by + 2 * s), (x + 5 * s, GROUND), max(1, 1.3 * s))
        A.end(shaded=False, line=False)
        lay = A.begin()
        E(lay, c1, bx + 8 * s, by, 11 * s, 8 * s)
        for k in range(3):
            L(lay, c2, (bx + (4 + k * 4) * s, by - 7 * s), (bx + (4 + k * 4) * s, by + 7 * s), max(1, 1.6 * s))
        A.end()
        lay = A.begin()
        E(lay, shade(c1, 0.92), bx - 4 * s, by - 1 * s, 7 * s, 6 * s)
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, c1, hx, hy, hr)
        A.end()
    elif shape == "fish":
        bx, by, bw, bh = g["bx"], g["by"], g["bw"], g["bh"]
        lay = A.begin()
        tx, ty = g["tail"]
        P(lay, dark, [(tx - 4 * s, ty), (tx + 8 * s, ty - 9 * s), (tx + 5 * s, ty), (tx + 8 * s, ty + 9 * s)])
        P(lay, dark, [(bx - 4 * s, by - bh * 0.4), (bx + 4 * s, by - bh * 0.85), (bx + 8 * s, by - bh * 0.35)])
        A.end()
        lay = A.begin()
        E(lay, c1, bx, by, bw / 2, bh / 2)
        E(lay, c2, bx - 2 * s, by + bh * 0.22, bw * 0.35, bh * 0.2)
        A.end()
        lay = A.begin()
        P(lay, dark, [(bx + 0 * s, by + 1 * s), (bx + 7 * s, by - 1 * s), (bx + 6 * s, by + 5 * s)])
        A.end()
    elif shape == "golem":
        bx, by, bw, bh = g["bx"], g["by"], g["bw"], g["bh"]
        lay = A.begin()
        for side in (-1, 1):
            R(lay, dark, bx + side * bw * 0.25 - 4.5 * s, by + bh * 0.3, 9 * s, bh * 0.2 + 6 * s, radius=2 * s)
        A.end()
        lay = A.begin()
        for side in (-1, 1):
            E(lay, shade(c1, 0.9), bx + side * bw * 0.58, by + bh * 0.05, 6.5 * s, 10.5 * s)
        A.end()
        lay = A.begin()
        R(lay, c1, bx - bw / 2, by - bh / 2, bw, bh, radius=8 * s)
        L(lay, c2, (bx - bw * 0.3, by + bh * 0.1), (bx - bw * 0.1, by + bh * 0.25), max(1, 1.5 * s))
        L(lay, c2, (bx + bw * 0.2, by - bh * 0.1), (bx + bw * 0.3, by + bh * 0.15), max(1, 1.5 * s))
        A.end()
        lay = A.begin()
        hx, hy, hr = g["head"]
        C(lay, shade(c1, 0.97), hx, hy, hr)
        A.end()
    elif shape == "wisp":
        bx, by, r = g["bx"], g["by"], g["r"]
        lay = A.begin()
        P(lay, c1, [(bx - r * 0.8, by - r * 0.3), (bx + r * 1.4, by - r * 2.0), (bx + r * 0.9, by + r * 0.2)])
        P(lay, c1, [(bx - r * 0.6, by + r * 0.5), (bx - r * 0.3, by + r * 1.8), (bx + r * 0.4, by + r * 0.6)])
        A.end()
        lay = A.begin()
        C(lay, c1, bx, by, r)
        A.end()
        lay = A.begin()
        C(lay, c2, bx, by + r * 0.15, r * 0.6)
        C(lay, shade(c2, 1.4), bx - r * 0.12, by, r * 0.3)
        A.end(shaded=False, line=False)


BEHIND = {"wings", "bat_wings", "mane", "tree_back", "volcano_back", "flame_tail", "bolt_tail", "tail_long",
          "tail_feathers", "coral"}
FLAT = {"sparkle", "lava_cracks", "runes", "eyespots", "antenna"}


def _feature(lay, f, g, c1, c2, s, shape):
    hx, hy, hr = g["head"]
    tx, ty = g["tail"]
    bkx, bky = g["back"]
    dark = shade(c1, 0.75)
    if f == "ears_pointy":
        for dx in (-0.55, 0.25):
            x = hx + dx * hr
            P(lay, c1, [(x - hr * 0.32, hy - hr * 0.55), (x + hr * 0.05, hy - hr * 1.62), (x + hr * 0.47, hy - hr * 0.5)])
            P(lay, mix(c2, (255, 170, 180), 0.35),
              [(x - hr * 0.12, hy - hr * 0.68), (x + hr * 0.05, hy - hr * 1.28), (x + hr * 0.26, hy - hr * 0.68)])
    elif f == "ears_long":
        for dx in (-0.45, 0.35):
            x = hx + dx * hr
            E(lay, c1, x, hy - hr * 1.5, hr * 0.33, hr * 0.95)
            E(lay, c2, x, hy - hr * 1.42, hr * 0.15, hr * 0.68)
    elif f == "ears_round":
        for dx in (-0.7, 0.7):
            C(lay, c1, hx + dx * hr, hy - hr * 0.8, hr * 0.38)
            C(lay, c2, hx + dx * hr, hy - hr * 0.8, hr * 0.2)
    elif f == "horns":
        for dx in (-0.3, 0.35):
            x = hx + dx * hr
            P(lay, (240, 236, 220), [(x - hr * 0.18, hy - hr * 0.7), (x + hr * 0.35, hy - hr * 1.7), (x + hr * 0.22, hy - hr * 0.65)])
    elif f == "leaf_head":
        P(lay, (90, 190, 70), [(hx, hy - hr * 0.8), (hx - hr * 0.9, hy - hr * 2.0), (hx + hr * 0.2, hy - hr * 1.5)])
        P(lay, (130, 220, 90), [(hx + hr * 0.1, hy - hr * 0.8), (hx + hr * 1.1, hy - hr * 1.9), (hx + hr * 0.3, hy - hr * 1.4)])
        L(lay, (50, 120, 50), (hx, hy - hr * 0.8), (hx - hr * 0.6, hy - hr * 1.7), 0.8)
    elif f == "flame_tail":
        for k, col in enumerate([(255, 110, 40), (255, 180, 60), (255, 236, 150)]):
            r = (7 - k * 2) * s
            P(lay, col, [(tx - r * 0.3, ty + r * 0.6), (tx + r * 0.6, ty - r * 2.2), (tx + r * 1.3, ty - r * 0.2),
                         (tx + r * 0.9, ty + r * 0.8)])
    elif f == "flame_top":
        for k, col in enumerate([(80, 230, 160), (160, 255, 200)]):
            r = (8 - k * 3) * s
            P(lay, col, [(hx - r * 0.7, hy - hr * 0.6), (hx - r * 0.2, hy - hr - r * 1.6), (hx + r * 0.3, hy - hr - r * 0.6),
                         (hx + r * 0.6, hy - hr - r * 1.3), (hx + r * 0.8, hy - hr * 0.6)])
    elif f == "bolt_tail":
        pts = [(tx - 1 * s, ty), (tx + 6 * s, ty - 6 * s), (tx + 3 * s, ty - 7 * s), (tx + 10 * s, ty - 14 * s),
               (tx + 6 * s, ty - 6 * s), (tx + 9 * s, ty - 5 * s), (tx + 2 * s, ty + 2 * s)]
        P(lay, (255, 220, 60), pts)
    elif f == "tail_long":
        for i in range(6):
            t = i / 5
            C(lay, c1 if i < 5 else c2, tx + 12 * s * t, ty - 6 * s * math.sin(t * 2.5), (3.6 - 2 * t) * s)
    elif f == "tail_feathers":
        for k, ang in enumerate((-0.6, -0.2, 0.2)):
            ex = tx + math.cos(ang) * 14 * s
            ey = ty + math.sin(ang) * 14 * s - 4 * s
            P(lay, c2 if k == 1 else dark, [(tx - 2 * s, ty - 2 * s), (ex, ey - 3 * s), (ex + 2 * s, ey + 2 * s), (tx, ty + 2 * s)])
    elif f == "mane":
        for k in range(8):
            a = math.pi * (0.4 + k * 0.2)
            C(lay, dark, hx + math.cos(a) * hr * 0.95 + hr * 0.3, hy - math.sin(a) * hr * 0.95 + hr * 0.1, hr * 0.5)
    elif f == "spikes":
        for k in range(4):
            if shape in ("quad", "bug"):
                x = bkx - g["bw"] * 0.3 + k * g["bw"] * 0.18
                y = bky + abs(k - 1.5) * 1.2 * s
            elif shape == "serpent":
                x, y, r = g["pts"][2 + k * 2]
                y -= r * 0.8
            elif shape == "golem":
                x = bkx - 12 * s + k * 8 * s
                y = bky + 3 * s
            else:
                x = bkx - 7 * s + k * 5 * s
                y = bky + 1
            hgt = 9 if shape == "golem" else 6
            P(lay, c2, [(x - 2.6 * s, y + 1), (x, y - hgt * s), (x + 2.6 * s, y + 1)])
    elif f == "fins":
        P(lay, c2, [(bkx - 5 * s, bky + 1), (bkx + 1 * s, bky - 7 * s), (bkx + 5 * s, bky + 1)])
        P(lay, c2, [(hx + hr * 0.6, hy - hr * 0.2), (hx + hr * 1.5, hy - hr * 0.9), (hx + hr * 1.1, hy + hr * 0.2)])
    elif f == "shell":
        E(lay, c2, bkx + 3 * s, bky + 5 * s, 10 * s, 9 * s)
        E(lay, shade(c2, 0.7), bkx + 3 * s, bky + 5 * s, 10 * s, 9 * s, max(0.7, 1.2 * s))
        E(lay, shade(c2, 0.7), bkx + 3 * s, bky + 5 * s, 5 * s, 4.5 * s, max(0.7, 1.2 * s))
    elif f == "antenna":
        for dx in (-0.4, 0.3):
            x = hx + dx * hr
            L(lay, OUTLINE, (x, hy - hr * 0.8), (x - hr * 0.5, hy - hr * 1.9), max(0.7, s))
            C(lay, c2, x - hr * 0.5, hy - hr * 1.9, max(1, hr * 0.22))
    elif f == "wings":
        col = shade(c2, 1.1)
        P(lay, col, [(bkx, bky + 2 * s), (bkx - 6 * s, bky - 18 * s), (bkx + 12 * s, bky - 16 * s), (bkx + 8 * s, bky)])
        P(lay, shade(col, 0.85), [(bkx + 2 * s, bky + 2 * s), (bkx + 16 * s, bky - 8 * s), (bkx + 12 * s, bky + 4 * s)])
        L(lay, shade(col, 0.75), (bkx + 1 * s, bky), (bkx - 2 * s, bky - 14 * s), 0.7)
        L(lay, shade(col, 0.75), (bkx + 3 * s, bky), (bkx + 8 * s, bky - 14 * s), 0.7)
    elif f == "bat_wings":
        P(lay, dark, [(bkx - 2 * s, bky + 3 * s), (bkx - 4 * s, bky - 14 * s), (bkx + 6 * s, bky - 10 * s),
                      (bkx + 14 * s, bky - 16 * s), (bkx + 14 * s, bky - 4 * s), (bkx + 6 * s, bky + 2 * s)])
    elif f == "crest":
        for k in range(3):
            P(lay, c2 if k == 1 else shade(c1, 0.85),
              [(hx + (k - 1) * hr * 0.35, hy - hr * 0.7), (hx + (k - 0.5) * hr * 0.5 + hr * 0.3, hy - hr * (1.6 + 0.3 * (k == 1))),
               (hx + (k - 1) * hr * 0.35 + hr * 0.4, hy - hr * 0.7)])
    elif f == "blades":
        P(lay, (230, 250, 200), [(hx + hr * 0.6, hy + hr * 0.8), (hx - hr * 1.6, hy + hr * 1.6), (hx + hr * 0.4, hy + hr * 1.5)])
    elif f == "scarf":
        bx, by, bh = g["bx"], g["by"], g["bh"]
        R(lay, c2, bx - 8 * s, by - bh * 0.5 - 1, 16 * s, 4 * s, radius=1.5 * s)
        P(lay, c2, [(bx + 5 * s, by - bh * 0.4), (bx + 14 * s, by - bh * 0.1), (bx + 10 * s, by - bh * 0.05)])
    elif f == "eyespots":
        C(lay, (250, 240, 200), bkx + 4 * s, bky - 9 * s, 3 * s)
        C(lay, OUTLINE, bkx + 4 * s, bky - 9 * s, 1.5 * s)
    elif f == "sparkle":
        rng = random.Random(int(hx * 7 + hy))
        for _ in range(4):
            x, y = rng.uniform(8, 56), rng.uniform(6, 40)
            col = (255, 250, 200)
            P(lay, col, [(x - 2.6, y), (x, y - 0.6), (x + 2.6, y), (x, y + 0.6)])
            P(lay, col, [(x, y - 2.6), (x + 0.6, y), (x, y + 2.6), (x - 0.6, y)])
    elif f == "crown":
        P(lay, (255, 215, 80), [(hx - hr * 0.5, hy - hr * 0.8), (hx - hr * 0.5, hy - hr * 1.4), (hx - hr * 0.2, hy - hr * 1.1),
                                (hx, hy - hr * 1.5), (hx + hr * 0.2, hy - hr * 1.1), (hx + hr * 0.5, hy - hr * 1.4),
                                (hx + hr * 0.5, hy - hr * 0.8)])
    elif f == "crystal":
        for k, (dx, h) in enumerate(((-4, 9), (1, 13), (6, 8))):
            x = bkx + dx * s
            P(lay, (170, 240, 255) if k != 1 else (220, 250, 255),
              [(x - 2.5 * s, bky + 2 * s), (x, bky - h * s), (x + 2.5 * s, bky + 2 * s)])
    elif f == "claws":
        for k, (dx, dy) in enumerate(((-1.6, 0.6), (-1.0, 1.1))):
            x, y = hx + dx * hr, hy + dy * hr
            C(lay, c1 if k == 0 else shade(c1, 0.88), x, y, hr * 0.7)
            P(lay, (0, 0, 0, 0), [(x - hr * 0.8, y - hr * 0.1), (x - hr * 0.1, y), (x - hr * 0.8, y + hr * 0.25)])
    elif f == "lava_cracks":
        bx, by = g["bx"], g["by"]
        for k in range(3):
            x0 = bx - 8 * s + k * 7 * s
            L(lay, (255, 150, 40), (x0, by - 6 * s), (x0 + 3 * s, by), max(1, 1.4 * s))
            L(lay, (255, 150, 40), (x0 + 3 * s, by), (x0, by + 5 * s), max(1, 1.4 * s))
    elif f == "volcano_back":
        P(lay, shade(c1, 0.85), [(bkx - 10 * s, bky + 3 * s), (bkx - 4 * s, bky - 12 * s), (bkx + 4 * s, bky - 12 * s),
                                 (bkx + 10 * s, bky + 3 * s)])
        E(lay, (255, 130, 30), bkx, bky - 12 * s, 4 * s, 2 * s)
        C(lay, (255, 200, 60), bkx - 1 * s, bky - 16 * s, 2 * s)
    elif f == "coral":
        for dx in (-6, 0, 6):
            x = bkx + dx * s
            L(lay, c2, (x, bky + 2 * s), (x, bky - 9 * s), max(1, 2 * s))
            L(lay, c2, (x, bky - 4 * s), (x + 3 * s, bky - 8 * s), max(1, 1.5 * s))
    elif f == "runes":
        bx, by = g["bx"], g["by"]
        for k in range(3):
            x = bx - 8 * s + k * 8 * s
            R(lay, c2, x, by, max(1, 2 * s), max(1, 5 * s))
            R(lay, c2, x - s, by + 2 * s, max(1, 4 * s), max(1, s))
    elif f == "tree_back":
        P(lay, (110, 80, 50), [(bkx - 2 * s, bky + 2 * s), (bkx - 1 * s, bky - 8 * s), (bkx + 2 * s, bky - 8 * s), (bkx + 3 * s, bky + 2 * s)])
        C(lay, (60, 160, 70), bkx, bky - 13 * s, 8 * s)
        C(lay, (90, 190, 80), bkx - 3 * s, bky - 16 * s, 4 * s)


# ---------------------------------------------------------------------------
# face
def _blit_alpha(canvas, draw):
    tmp = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
    draw(tmp)
    canvas.blit(tmp, (0, 0))


def _face(A, g, shape, c1, red=False):
    cv = A.canvas
    hx, hy, hr = g["head"]
    cute = g["cute"]
    mode = g["eyes"]
    pupil = (200, 24, 56) if red else OUTLINE
    iris = (238, 70, 90) if red else (78, 66, 120)
    if mode == "side":
        eyes = [(hx - hr * 0.36, hy - hr * 0.1)]
    else:
        gap = 0.4 if shape != "golem" else 0.45
        eyes = [(hx - hr * gap, hy - hr * 0.02), (hx + hr * gap, hy - hr * 0.02)]
    rx = hr * (0.2 + 0.08 * cute)
    ry = hr * (0.27 + 0.11 * cute)
    fierce = cute < 0.2 and shape not in ("blob", "wisp", "golem")
    # blush
    if cute > 0.25 and shape not in ("golem", "fish", "bug", "wisp") and not red:
        def blush(t):
            col = (255, 120, 150, 120)
            if mode == "side":
                E(t, col, eyes[0][0] + rx * 1.9, eyes[0][1] + ry * 1.35, max(1.0, rx * 0.9), max(0.7, ry * 0.4))
            else:
                for i, (ex, ey) in enumerate(eyes):
                    side = -1 if i == 0 else 1
                    E(t, col, ex + side * rx * 1.1, ey + ry * 1.45, max(1.0, rx * 0.95), max(0.7, ry * 0.42))
        _blit_alpha(cv, blush)
    for i, (ex, ey) in enumerate(eyes):
        X, Y = ex * K, ey * K
        RX, RY = max(1.2, rx * K), max(1.6, ry * K)
        pygame.draw.ellipse(cv, pupil, (round(X - RX), round(Y - RY), max(2, round(RX * 2)), max(3, round(RY * 2))))
        if RX >= 2:
            pygame.draw.ellipse(cv, iris, (round(X - RX * 0.6), round(Y + RY * 0.05), max(1, round(RX * 1.2)),
                                           max(1, round(RY * 0.8))))
        sw = max(1, round(RX * 0.75))
        sh = max(1, round(RY * 0.7))
        pygame.draw.rect(cv, (255, 255, 255), (round(X - RX * 0.75), round(Y - RY * 0.75), sw, sh))
        if RX >= 2.5:
            pygame.draw.rect(cv, (255, 255, 255), (round(X + RX * 0.25), round(Y + RY * 0.3), 1, 1))
        if fierce:
            # a heavy brow slanting down toward the snout
            lid = shade(c1, 0.8)
            if mode == "side":
                a, b = (X - RX - 1, Y - RY * 0.15), (X + RX + 1, Y - RY - 1.5)
            else:
                side = -1 if i == 0 else 1
                a, b = (X - side * (RX + 1), Y - RY - 1.5), (X + side * (RX + 1), Y - RY * 0.15)
            pygame.draw.polygon(cv, lid, [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] - 4), (a[0], a[1] - 4)])
            pygame.draw.line(cv, OUTLINE, a, b, 1)
    # mouth
    mc = shade(OUTLINE, 1.2)
    if mode == "front":
        my = hy + hr * (0.42 if shape != "blob" else 0.36)
        w = hr * 0.16
        L(cv, mc, (hx - w, my), (hx, my + w * 0.7), 0.6)
        L(cv, mc, (hx, my + w * 0.7), (hx + w, my), 0.6)
    elif shape in ("quad", "serpent", "biped"):
        L(cv, mc, (hx - hr * 0.95, hy + hr * 0.55), (hx - hr * 0.6, hy + hr * 0.62), 0.6)


# ---------------------------------------------------------------------------
def creature_canvas(species):
    key = ("canvas", species)
    if key in _cache:
        return _cache[key]
    look = SPECIES[species]["look"]
    shape, c1, c2, feats, s = look["shape"], look["c1"], look["c2"], look["feats"], look["size"]
    g = _geom(shape, s)
    A = Art()
    behind = BEHIND | ({"spikes"} if shape == "golem" else set())
    for f in feats:
        if f in behind:
            lay = A.begin()
            _feature(lay, f, g, c1, c2, s, shape)
            A.end(shaded=f not in FLAT, line=f not in FLAT)
    _draw_body(A, shape, g, c1, c2, s)
    for f in feats:
        if f not in behind:
            lay = A.begin()
            _feature(lay, f, g, c1, c2, s, shape)
            A.end(shaded=f not in FLAT, line=f not in FLAT and f != "scarf")
    _face(A, g, shape, c1, red=(species == "Umbravex"))
    out = outlined(A.canvas)
    _cache[key] = out
    return out


def footprint(species):
    """(centre x, feet y, width) as fractions of the sprite, plus whether it floats."""
    key = ("foot", species)
    if key not in _cache:
        look = SPECIES[species]["look"]
        g = _geom(look["shape"], look["size"])
        m = _mask(creature_canvas(species))
        rects = m.get_bounding_rects()
        r = rects[0].unionall(rects[1:]) if rects else pygame.Rect(0, 0, CV, CV)
        floating = bool(g.get("float"))
        feet = (GROUND * K + 1) / CV
        _cache[key] = (r.centerx / CV, feet, r.w / CV, floating)
    return _cache[key]


def _resize(img, size):
    w = img.get_width()
    if size == w:
        return img
    if size % w == 0:
        return pygame.transform.scale(img, (size, size))
    f = -(-size // w)
    big = pygame.transform.scale(img, (w * f, w * f))
    return pygame.transform.smoothscale(big, (size, size))


def creature(species, size=192, flip=False, silhouette=False):
    key = ("cr", species, size, flip, silhouette)
    if key not in _cache:
        img = _resize(creature_canvas(species), size)
        if flip:
            img = pygame.transform.flip(img, True, False)
        if silhouette:
            m = pygame.mask.from_surface(img)
            img = m.to_surface(setcolor=(40, 40, 56, 255), unsetcolor=(0, 0, 0, 0))
        _cache[key] = img
    return _cache[key]


def white_silhouette(species, size=192, flip=False):
    key = ("crw", species, size, flip)
    if key not in _cache:
        img = creature(species, size, flip)
        m = pygame.mask.from_surface(img)
        _cache[key] = m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    return _cache[key]
