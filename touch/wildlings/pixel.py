"""Small mask-based shading helpers shared by the world and people art."""
import pygame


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
    """Soft top-left light on any opaque shape: darker lower-right rim, bright upper-left edge."""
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
