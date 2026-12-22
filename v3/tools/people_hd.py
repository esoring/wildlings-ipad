"""People in high resolution (build time only): one figure model for the overworld, battles and portraits.

Units: x right, y down, origin on the ground between the feet. Views: front, side (facing left), back.
"""
import math

import hd
from creature_hd import Painter, feather, leaf, spike
from hd import FAR, OUTLINE, mix, shade, spline

sin, cos, PI = math.sin, math.cos, math.pi
TAU = 2 * PI

# body proportions: head radius, torso height and half width, leg length, arm length, limb radius, neck
WALKER = dict(hr=8.7, th=12.5, tw=6.6, leg=14.0, arm=12.0, lr=2.75, neck=0.0)
FIGHTER = dict(hr=9.9, th=21.5, tw=9.3, leg=31.0, arm=23.5, lr=3.5, neck=2.7)


def skin_ramp(c):
    """Soft tones for skin: warm rose in the shadow, never glaring."""
    deep, mid = mix(c, (112, 44, 62), 0.62), mix(c, (190, 92, 88), 0.40)
    k = [(0, deep), (2, mid), (4, c), (5.6, mix(c, (255, 244, 226), 0.38)), (7, mix(c, (255, 252, 244), 0.72))]
    out = []
    for t in range(8):
        for (a, ca), (b, cb) in zip(k, k[1:]):
            if a <= t <= b:
                out.append(mix(ca, cb, (t - a) / (b - a)))
                break
    return out


class Body(Painter):
    def __init__(self, sp, look, prop, view, pose, gx, gy, s=1.0):
        super().__init__(sp, s, pose)
        self.m = (s, 0.0, 0.0, s, gx, gy)
        self.L, self.p, self.view = look, dict(prop), view
        b = look.get("build", 1.0)
        h = look.get("h", 1.0)
        self.p["tw"] *= b
        self.p["lr"] *= 0.5 + 0.5 * b
        self.p["leg"] *= h
        self.p["th"] *= 0.5 + 0.5 * h
        self.p["arm"] *= 0.4 + 0.6 * h
        self.big = sp.S * s >= 1.8


def mats(sp, L, big):
    c = "cloth" if big else "smooth"
    f = lambda k, d: tuple(L.get(k) or d)
    top, bot = f("top", (90, 130, 200)), f("bot", (70, 74, 110))
    hair = f("hair", (90, 60, 44))
    skin = f("skin", (248, 208, 172))
    m = sp.material
    M = {
        "skin": m(skin, surf="smooth", name="skin"), "hair": m(hair, surf="smooth", name="hair"), "top": m(top, surf=c, name="top"),
        "top2": m(f("top2", mix(top, (255, 255, 255), 0.55)), surf=c, name="top2"), "bot": m(bot, surf=c, name="bot"),
        "shoe": m(f("shoe", (92, 60, 46)), surf="gloss" if big else "smooth", name="shoe"), "hat": m(f("hatc", top), surf=c, name="hat"),
        "hat2": m(f("hat2", (250, 240, 214)), surf=c, name="hat2"), "acc": m(f("acc", (226, 76, 76)), surf=c, name="acc"),
        "metal": m(f("metal", (226, 192, 96)), surf="metal" if big else "smooth", name="metal"), "white": m((244, 244, 250), name="white"),
        "dark": m((52, 44, 66), name="dark"), "leather": m((150, 100, 62), surf="skin" if big else "smooth", name="leather"),
        "glow": m(f("glow", (140, 226, 255)), True, name="glow"), "wood": m((166, 112, 66), surf="bark" if big else "smooth", name="wood"),
        "beard": m(f("beardc", hair), name="beard"),
    }
    sp.ramps[M["skin"]] = skin_ramp(skin)
    return M


# ---------------------------------------------------------------------------
# face
def _human_eye(sp, x, y, w, h, col, st, side, big, lash=False):
    K, W = sp.ink("ek", (34, 24, 44)), sp.ink("ew", (255, 255, 255))
    if not big:
        x, y = math.floor(x), math.floor(y)
        c, d = sp.ink("ec", col), sp.ink("ed", shade(col, 0.62))

        def dot(i, j, k):
            if 0 <= y + j < sp.H and 0 <= x + i < sp.W and not sp.dry:
                sp.over[int(y + j), int(x + i)] = k
        if st == "closed":
            for i in (0, 1, 2):
                dot(i - 1 + (side < 0) * 0, 1, K)
            return
        if st == "happy":
            for i, j in ((-1, 1), (0, 0), (1, 1)):
                dot(i, j, K)
            return
        for i in (0, 1):
            dot(i, -1, K)
            dot(i, 0, K if i == (0 if side < 0 else 0) else d)
            dot(i, 1, d if i else K)
            dot(i, 2, c)
        dot(0 if side < 0 else 0, -1, W)
        if lash:
            dot(-1 if side < 0 else 2, -1, K)
        if st == "angry":
            dot(1 if side < 0 else 0, -2, K)
            dot(0 if side < 0 else 1, -2 if False else -3, K)
        return
    rx, ry = w / 2, h / 2
    lw = max(1.3, h * 0.10)
    if st == "closed":
        sp.iline([(x + cos(a) * rx * 1.05, y + ry * 0.15 + sin(a) * ry * 0.42) for a in [0.15 + i * (PI - 0.3) / 8 for i in range(9)]], lw, K)
        return
    if st == "happy":
        sp.iline([(x + cos(a) * rx * 1.05, y + ry * 0.45 + sin(a) * ry * 0.85) for a in [PI + 0.2 + i * (PI - 0.4) / 8 for i in range(9)]], lw * 1.2, K)
        return
    sh = {"half": 0.52, "sad": 0.86, "angry": 0.84, "wide": 1.14, "calm": 0.72}.get(st, 1.0)
    # white of the eye, iris, pupil, light
    sp.iell(x, y, rx * 1.02, ry * sh, W)
    y0 = y - ry * sh
    ir = min(rx * 0.72, ry * 0.86)
    sp.iell(x, y + ry * 0.06, ir, ry * 0.90 * min(1, sh), sp.ink("ed", shade(col, 0.55)), clip=False, y0=y0, y1=y + ry * sh)
    sp.iell(x, y + ry * 0.30, ir * 0.84, ry * 0.56 * min(1, sh), sp.ink("ec", col), y0=y0, y1=y + ry * sh)
    sp.iell(x, y + ry * 0.52, ir * 0.56, ry * 0.24 * min(1, sh), sp.ink("el", mix(col, (255, 255, 255), 0.5)), y0=y0, y1=y + ry * sh)
    sp.iell(x, y + ry * 0.05, ir * 0.42, ry * 0.42 * min(1, sh), K, y0=y0)
    sp.iell(x - ir * 0.36, y - ry * 0.34 * sh, max(1.0, ir * 0.36), max(1.0, ry * 0.24), W, y0=y0)
    sp.iell(x + ir * 0.40, y + ry * 0.42, max(0.7, ir * 0.17), max(0.7, ry * 0.12), W)
    # upper lid
    n = 9
    tilt = {"angry": 0.34, "sad": -0.26}.get(st, 0.0) * (1 if side < 0 else -1)
    pts = []
    for i in range(n):
        a = PI * 1.06 + i * (PI * 0.88) / (n - 1)
        px, py = cos(a) * rx * 1.12, sin(a) * ry * 1.06 * sh
        pts.append((x + px, y + py + px * tilt))
    sp.iline(pts, lw * 1.45, K)
    e = pts[0] if side < 0 else pts[-1]
    sp.iline([e, (e[0] + side * rx * 0.34, e[1] + (-ry * 0.16 if lash else ry * 0.16))], lw * (1.3 if lash else 1.0), K)
    if lash:
        sp.iline([e, (e[0] + side * rx * 0.26, e[1] - ry * 0.40)], lw * 0.9, K)


def face(P, M, hx, hy, hr):
    sp, L, view, pose = P.sp, P.L, P.view, P.pose
    if view == "back" or L.get("faceless"):
        return
    big = P.big
    eye = tuple(L.get("eye", (88, 62, 48)))
    st = pose.get("eyes")
    turn = pose.get("turn", 0.0)
    old = L.get("old")
    ey = hy + hr * 0.10
    R = P.r(hr) * sp.S
    if view == "side":
        xs = [(-0.62, -1)]
    else:
        xs = [(-0.40 - 0.20 * turn, -1), (0.40 - 0.20 * turn, 1)]
    lash = bool(L.get("fem"))
    w, h = R * (0.32 if big else 0.25), R * (0.46 if big else 0.4) * (1.06 if lash else 0.94) * L.get("es", 1.0)
    skin_d = sp.ink("skd", mix(sp.ramps[M["skin"]][1], sp.ramps[M["skin"]][2], 0.5))
    line = sp.ink("skl", mix(sp.ramps[M["skin"]][0], OUTLINE, 0.35))
    for (fx, side) in xs:
        x, y = P.px(hx + fx * hr, ey)
        k = 1 - 0.16 * turn * (1 if side < 0 else 0)
        if not (L.get("eyecover") and side > 0):
            _human_eye(sp, x, y, w * k * (0.86 if view == "side" else 1), h, eye, st, side, big, lash)
        if big:                                    # brows
            b = pose.get("brow", {"angry": 1.0, "sad": -0.8, "wide": 0.0}.get(st, 0.0))
            up = {"wide": 0.18, "happy": 0.10, "surprised": 0.2}.get(st, 0.0) + pose.get("browup", 0.0)
            bc = sp.ink("brow", mix(tuple(L.get("browc") or L.get("hair", (90, 60, 44))), OUTLINE, 0.45))
            bx, by = x, y - h * (0.80 + up)
            inn, out = -side * w * 0.55, side * w * 0.62
            sp.iline([(bx + inn, by + b * h * 0.16), (bx + (inn + out) * 0.55, by - h * 0.06 - abs(b) * 0.02 * h), (bx + out, by - b * h * 0.10 + h * 0.06)],
                     max(1.3, R * (0.045 if lash else 0.065)), bc)
        elif old:
            x0 = math.floor(x)
            c = sp.ink("brow", mix(tuple(L.get("hair", (90, 60, 44))), OUTLINE, 0.15))
            for i in (0, 1):
                if not sp.dry:
                    sp.over[int(math.floor(y)) - 3, int(x0 + i)] = c
    hp = P.hpid
    fx = -0.20 * turn if view != "side" else -0.5
    # cheeks
    if L.get("blush", True):
        for s in ((-1, 1) if view != "side" else (0,)):
            cx = hx + (fx + s * 0.60) * hr if view != "side" else hx - hr * 0.42
            P.sp.dell(*P.xy(cx, hy + hr * 0.46), P.r(hr) * 0.16, P.r(hr) * 0.09, None, {hp}, tone=None)
            x, y = P.px(cx, hy + hr * 0.48)
            c = sp.ink("cheek", mix(tuple(L.get("skin", (248, 208, 172))), (240, 96, 96), 0.34))
            if big:
                for i in (-1, 0, 1):
                    sp.iline([(x + i * R * 0.07 - R * 0.02, y + R * 0.05), (x + i * R * 0.07 + R * 0.02, y - R * 0.05)], max(1.0, R * 0.028), c)
            elif not sp.dry:
                x, y = math.floor(x), math.floor(y)
                for i in (0, 1):
                    sp.over[int(y), int(x + i - (s > 0))] = c
    # nose
    if big:
        nx, ny = P.px(hx + (fx - 0.03 - 0.10 * turn) * hr, hy + hr * 0.40)
        if view == "side":
            nx = P.px(hx - hr * 0.93, 0)[0]
        sp.iline([(nx - R * 0.035, ny - R * 0.03), (nx - R * 0.05, ny + R * 0.05), (nx + R * 0.02, ny + R * 0.07)], max(1.1, R * 0.030), skin_d)
        if old:
            for s in (-1, 1):
                a, b = P.px(hx + (fx + s * 0.34) * hr, hy + hr * 0.50)
                sp.iline([(a, b), (a + s * R * 0.09, b + R * 0.12)], max(1.0, R * 0.026), skin_d)
    # mouth
    if L.get("beard") in ("full", "long") or L.get("cover"):
        if not pose.get("mouth"):
            return
    mx, my = P.px(hx + (fx if view != "side" else -0.60) * hr, hy + hr * 0.66)
    ms = pose.get("mouth")
    if big:
        lw = max(1.2, R * 0.036)
        if ms == "open":
            sp.iell(mx, my + R * 0.02, R * 0.13, R * 0.12, line)
            sp.iell(mx, my + R * 0.03, R * 0.13 - lw * 0.7, R * 0.12 - lw * 0.7, sp.ink("md", (128, 34, 56)))
            sp.iell(mx, my + R * 0.09, R * 0.07, R * 0.045, sp.ink("mt", (236, 110, 128)))
            sp.iline([(mx - R * 0.07, my - R * 0.045), (mx + R * 0.07, my - R * 0.045)], max(1, R * 0.03), sp.ink("ew", (255, 255, 255)))
        elif ms == "grin":
            pts = [(mx - R * 0.19, my - R * 0.03), (mx, my + R * 0.01), (mx + R * 0.19, my - R * 0.03), (mx + R * 0.12, my + R * 0.09), (mx, my + R * 0.13), (mx - R * 0.12, my + R * 0.09)]
            sp.ipoly(spline(pts, 4, closed=True), line)
            q = [(mx + (a - mx) * 0.84, my + R * 0.04 + (b - my - R * 0.04) * 0.72) for a, b in pts]
            sp.ipoly(spline(q, 4, closed=True), sp.ink("ew", (255, 255, 255)))
        else:
            c = {"frown": -0.06, "flat": 0.0, "smirk": 0.05, "o": 0.0}.get(ms, 0.065)
            if ms == "o":
                sp.iell(mx, my, R * 0.055, R * 0.07, line)
            else:
                pts = [(mx + t * R * 0.15, my + (1 - t * t) * c * R - (R * 0.05 * (t + 1) / 2 if ms == "smirk" else 0)) for t in (-1, -0.5, 0, 0.5, 1)]
                sp.iline(pts, lw, line)
        if L.get("lips"):
            sp.iline([(mx - R * 0.06, my + R * 0.045), (mx + R * 0.06, my + R * 0.045)], max(1.0, R * 0.04), sp.ink("lips", tuple(L["lips"])))
    else:
        md = sp.ink("md", (150, 52, 62))
        if sp.dry:
            return
        mx, my = int(math.floor(mx)), int(math.floor(my))
        if ms == "open":
            for i in (0, 1):
                sp.over[my, mx + i - (view != "side")] = md
                sp.over[my + 1, mx + i - (view != "side")] = md
        else:
            for i in (0, 1):
                sp.over[my, mx + i - (view != "side")] = line


# ---------------------------------------------------------------------------
# hair
def _strands(P, pid, lines, tone=-0.55, r=0.16):
    for q in lines:
        P.DL(q, r, None, {pid}, tone)


def hair_back(P, M, hx, hy, hr):
    """Hair behind the head and body."""
    st, v = P.L.get("style", "short"), P.view
    m = M["hair"]
    t = P.pose.get("t", 0.0) * TAU
    sw = P.pose.get("sway", 0.4) * sin(t)
    th = P.p["th"]
    if v == "front":
        if st in ("long", "wavy", "hime"):
            ln = hr * (0.4 if P.L.get("longer") is None else P.L["longer"]) + th * 0.75
            w = 1.10 if st != "wavy" else 1.22
            q = [(hx - hr * 0.9, hy - hr * 0.5), (hx - hr * w, hy + hr * 0.4), (hx - hr * (w + 0.02) + sw * 0.4, hy + ln * 0.8), (hx - hr * 0.72 + sw, hy + ln + hr * 0.35), (hx - hr * 0.25 + sw, hy + ln),
                 (hx + hr * 0.25 + sw, hy + ln), (hx + hr * 0.72 + sw, hy + ln + hr * 0.35), (hx + hr * (w + 0.02) + sw * 0.4, hy + ln * 0.8), (hx + hr * w, hy + hr * 0.4), (hx + hr * 0.9, hy - hr * 0.5)]
            pid = P.G(spline(q, 4, closed=True), m, bias=-0.22)
            _strands(P, pid, [[(hx + f * hr, hy), (hx + f * hr * 1.05 + sw * 0.7, hy + ln)] for f in (-0.8, -0.5, 0.5, 0.8)])
        elif st == "twin":
            for s in (-1, 1):
                P.T([(hx + s * hr * 0.92, hy - hr * 0.30, hr * 0.20), (hx + s * hr * 1.30, hy + hr * 0.12, hr * 0.29), (hx + s * hr * 1.30 + sw, hy + hr * 0.95, hr * 0.26), (hx + s * hr * 1.16 + sw * 1.6, hy + hr * 1.70, hr * 0.06)],
                    m, smooth=5, bias=-0.1)
        elif st in ("pony", "highpony"):
            P.T([(hx + hr * 0.5, hy - hr * 0.8, hr * 0.26), (hx + hr * 1.10, hy - hr * 0.50, hr * 0.34), (hx + hr * 1.28 + sw, hy + hr * 0.35, hr * 0.30), (hx + hr * 1.05 + sw * 1.5, hy + hr * 1.15, hr * 0.07)], m, smooth=5, bias=-0.2)
        elif st == "curly":
            for k in range(9):
                a = PI * 0.90 + k * PI * 1.20 / 8 - PI * 0.0
                P.E(hx + cos(a) * hr * 0.98, hy - hr * 0.10 + sin(a) * hr * 0.88, hr * 0.42, hr * 0.42, m, join=k > 0, bias=-0.05)
        elif st == "afro":
            for k in range(12):
                a = PI * 0.82 + k * PI * 1.36 / 11
                P.E(hx + cos(a) * hr * 1.05, hy - hr * 0.30 + sin(a) * hr * 1.02, hr * 0.46, hr * 0.46, m, join=k > 0)
        elif st == "bob":
            P.E(hx, hy + hr * 0.20, hr * 1.14, hr * 1.02, m, bias=-0.2)
        elif st == "braids":
            for s in (-1, 1):
                for j in range(5):
                    P.E(hx + s * hr * (1.02 + 0.02 * j) + sw * j * 0.2, hy + hr * (0.42 + 0.36 * j), hr * (0.24 - 0.018 * j), hr * 0.24, m, join=False, bias=-0.06)
                P.E(hx + s * hr * 1.10 + sw, hy + hr * 2.2, hr * 0.12, hr * 0.18, M["acc"])
    elif v == "side":
        if st in ("long", "wavy", "hime"):
            ln = th * 0.95 + hr * 0.3
            q = [(hx + hr * 0.1, hy - hr * 0.8), (hx + hr * 0.95, hy - hr * 0.2), (hx + hr * 1.02 + sw * 0.5, hy + ln * 0.6), (hx + hr * 0.98 + sw, hy + ln + hr * 0.2), (hx + hr * 0.45 + sw, hy + ln), (hx + hr * 0.10, hy + hr * 0.8)]
            pid = P.G(spline(q, 4, closed=True), m, bias=-0.1)
            _strands(P, pid, [[(hx + f * hr, hy), (hx + f * hr * 1.05 + sw * 0.7, hy + ln)] for f in (0.45, 0.72)])
        elif st == "twin":
            P.T([(hx + hr * 0.35, hy - hr * 0.35, hr * 0.24), (hx + hr * 0.95, hy + hr * 0.10, hr * 0.38), (hx + hr * 1.05 + sw, hy + hr * 0.95, hr * 0.32), (hx + hr * 0.95 + sw * 1.6, hy + hr * 1.7, hr * 0.07)], m, smooth=5)
        elif st in ("pony", "highpony"):
            P.T([(hx + hr * 0.72, hy - hr * 0.45, hr * 0.24), (hx + hr * 1.30, hy - hr * 0.25, hr * 0.34), (hx + hr * 1.48 + sw, hy + hr * 0.55, hr * 0.30), (hx + hr * 1.30 + sw * 1.6, hy + hr * 1.35, hr * 0.07)], m, smooth=5)
        elif st == "bob":
            P.E(hx + hr * 0.26, hy + hr * 0.22, hr * 0.98, hr * 1.00, m, bias=-0.1)


# tips of single locks over the forehead: x, y (head radii), width
LOCKS = {
    "short": [(1.00, 0.24, 0.20), (0.62, -0.04, 0.22), (0.24, -0.10, 0.22), (-0.96, 0.24, 0.20), (-0.70, 0.02, 0.22), (-0.32, -0.02, 0.24)],
    "part": [(1.02, 0.50, 0.17), (0.86, 0.10, 0.20), (0.56, -0.22, 0.20), (-1.02, 0.50, 0.17), (-0.86, 0.10, 0.20), (-0.56, -0.18, 0.22), (-0.24, -0.36, 0.20)],
    "bob": [(0.96, 0.80, 0.17), (0.66, 0.06, 0.21), (0.34, -0.06, 0.21), (-0.96, 0.80, 0.17), (-0.68, 0.06, 0.21), (-0.36, 0.02, 0.21), (-0.02, -0.02, 0.21)],
    "hime": [(0.66, 0.00, 0.18), (0.40, 0.00, 0.17), (0.14, 0.00, 0.17), (-0.66, 0.00, 0.18), (-0.40, 0.00, 0.17), (-0.13, 0.00, 0.17)],
    "slick": [(0.80, -0.42, 0.18), (0.45, -0.60, 0.18), (-0.80, -0.42, 0.18), (-0.45, -0.60, 0.18), (0.0, -0.62, 0.18)],
}


def hair_front(P, M, hx, hy, hr):
    st, v = P.L.get("style", "short"), P.view
    m = M["hair"]
    t = P.pose.get("t", 0.0) * TAU
    sw = P.pose.get("sway", 0.4) * sin(t)
    big = P.big
    hat = P.L.get("hat")
    if st == "bald":
        if v == "back" or v == "side":
            P.DE(hx + (hr * 0.62 if v == "side" else 0), hy + hr * 0.35, hr * (0.45 if v == "side" else 1.0), hr * 0.35, m, {P.hpid}, rag=0)
        elif not hat:
            for s in (-1, 1):
                P.E(hx + s * hr * 0.98, hy + hr * 0.10, hr * 0.16, hr * 0.34, m)
        return
    if v == "back":
        pid = P.E(hx, hy - hr * 0.06, hr * 1.12, hr * 1.10, m)
        if st in ("curly", "afro"):
            for k in range(12):
                a = k * TAU / 12
                P.E(hx + cos(a) * hr * 0.9, hy - hr * 0.1 + sin(a) * hr * 0.85, hr * (0.42 if st == "curly" else 0.52), hr * (0.42 if st == "curly" else 0.52), m, join=True)
        elif st in ("messy", "spiky"):
            for k in range(9):
                a = PI * 1.02 + k * PI * 0.96 / 8
                spike(P, m, hx + cos(a) * hr * 0.90, hy + sin(a) * hr * 0.90, hr * 0.52, a + 0.15 * (-1) ** k, width=0.8, join=True, cone=False)
            for k in range(5):
                spike(P, m, hx + (k - 2) * hr * 0.42, hy + hr * 0.80, hr * 0.45, PI / 2 + (k - 2) * -0.12, width=0.8, join=True, cone=False)
        elif st in ("long", "wavy", "hime"):
            ln = hr * 0.4 + P.p["th"] * 0.75
            q = [(hx - hr * 1.05, hy), (hx - hr * 1.10 + sw * 0.4, hy + ln * 0.8), (hx - hr * 0.7 + sw, hy + ln + hr * 0.35), (hx + sw, hy + ln + hr * 0.12), (hx + hr * 0.7 + sw, hy + ln + hr * 0.35),
                 (hx + hr * 1.10 + sw * 0.4, hy + ln * 0.8), (hx + hr * 1.05, hy)]
            P.G(spline(q, 4, closed=True), m, join=True)
            _strands(P, pid, [[(hx + f * hr, hy - hr * 0.4), (hx + f * hr * 1.05 + sw * 0.7, hy + ln)] for f in (-0.7, -0.35, 0.0, 0.35, 0.7)])
        elif st == "twin":
            for s in (-1, 1):
                P.T([(hx + s * hr * 0.92, hy - hr * 0.30, hr * 0.22), (hx + s * hr * 1.30, hy + hr * 0.12, hr * 0.29), (hx + s * hr * 1.30 + sw, hy + hr * 0.95, hr * 0.26), (hx + s * hr * 1.16 + sw * 1.6, hy + hr * 1.70, hr * 0.06)], m, smooth=5)
        elif st in ("pony", "highpony"):
            P.T([(hx, hy - hr * 0.35, hr * 0.26), (hx + sw * 0.4, hy + hr * 0.25, hr * 0.36), (hx + sw, hy + hr * 1.05, hr * 0.30), (hx + sw * 1.6, hy + hr * 1.75, hr * 0.07)], m, smooth=5)
        elif st == "bob":
            P.E(hx, hy + hr * 0.30, hr * 1.14, hr * 0.92, m, join=True)
        elif st == "braids":
            for s in (-1, 1):
                for j in range(5):
                    P.E(hx + s * hr * 0.72 + sw * j * 0.2, hy + hr * (0.62 + 0.34 * j), hr * 0.24, hr * 0.24, m)
        elif st == "bun":
            P.E(hx, hy - hr * 1.0, hr * 0.46, hr * 0.42, m)
        elif st == "mohawk":
            for k in range(4):
                spike(P, M["acc"] if P.L.get("dyed") else m, hx, hy - hr * (0.95 - 0.4 * k), hr * 0.7, -PI / 2, width=0.7)
        _strands(P, pid, [[(hx + f * hr * 0.4, hy - hr * 0.95), (hx + f * hr * 0.9, hy + hr * 0.6)] for f in (-0.7, 0.0, 0.7)], -0.35)
        return
    # front and side: cap with a hairline cut out for the face
    side = v == "side"
    if side:
        line = {"slick": [(-0.98, -0.35), (-0.70, -0.55), (-0.10, -0.42), (0.10, 0.10), (0.22, 0.62)],
                "short": [(-1.06, -0.10), (-0.78, -0.02), (-0.55, -0.30), (-0.30, -0.08), (0.02, 0.05), (0.10, 0.55)],
                "bob": [(-1.08, -0.05), (-0.80, 0.02), (-0.50, -0.20), (-0.16, 0.10), (-0.10, 0.98)],
                "hime": [(-1.05, -0.04), (-0.60, -0.04), (-0.20, -0.04), (-0.16, 0.85)]}
    else:
        line = {"slick": [(-1.02, 0.10), (-0.86, -0.38), (-0.40, -0.62), (0.30, -0.62), (0.86, -0.38), (1.02, 0.10)],
                "short": [(-1.06, 0.22), (-0.88, -0.10), (-0.66, -0.02), (-0.46, -0.34), (-0.16, -0.06), (0.10, -0.38), (0.42, -0.08), (0.62, -0.36), (0.88, -0.10), (1.06, 0.22)],
                "bob": [(-1.14, 0.95), (-0.86, 0.90), (-0.86, 0.02), (-0.50, -0.16), (-0.1, -0.06), (0.30, -0.20), (0.86, 0.02), (0.86, 0.90), (1.14, 0.95)],
                "hime": [(-1.10, 0.95), (-0.82, 0.95), (-0.82, -0.10), (-0.4, -0.08), (0.0, -0.10), (0.4, -0.08), (0.82, -0.10), (0.82, 0.95), (1.10, 0.95)],
                "part": [(-1.06, 0.45), (-0.88, 0.05), (-0.62, -0.18), (-0.20, -0.52), (0.10, -0.60), (0.55, -0.22), (0.88, 0.05), (1.06, 0.45)]}
    kind = {"messy": "short", "spiky": "short", "long": "part", "wavy": "part", "pony": "short", "highpony": "slick", "twin": "short", "bun": "slick", "curly": "short", "afro": "slick",
            "braids": "part", "mohawk": "slick", "side": "part"}.get(st, st)
    kind = P.L.get("fringe", kind)
    q = line.get(kind) or line["short"]
    turn = P.pose.get("turn", 0.0) * -0.16
    crown = []
    n = 13
    a0, a1 = (PI * 1.02, PI * 2.16) if side else (PI * 0.97, PI * 2.03)
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n - 1)
        bump = 1.0
        if st in ("messy", "spiky"):
            bump = 1.0 + (0.20 if st == "spiky" else 0.10) * (i % 2)
        crown.append((hx + cos(a) * hr * 1.10 * bump, hy - hr * 0.10 + sin(a) * hr * 1.10 * bump))
    low = [(hx + (x + turn * (1 - abs(x))) * hr, hy + y * hr) for x, y in q]
    if side:
        if st in ("long", "wavy", "bob", "hime", "twin", "pony", "braids"):
            pass
        pts = crown + [(hx + hr * 0.62, hy + hr * 0.78)] + low[::-1]
    else:
        pts = crown + low[::-1]
    pid = P.G(pts, m, round_=0.9, tilt=(-0.05, -0.18))
    if st == "mohawk":
        for k in range(5):
            j = k - 2
            spike(P, M["acc"] if P.L.get("dyed") else m, hx + j * hr * (0.13 if not side else 0.44), hy - hr * ((0.72 if not side else 0.98) - 0.05 * abs(j)), hr * (1.02 - 0.16 * abs(j)),
                  -PI / 2 + (0.13 * j if not side else 0.30), width=0.52, cone=False)
    if st in ("messy", "spiky") and not hat:
        for k in range(7):
            a = PI * 1.10 + k * PI * 0.80 / 6
            spike(P, m, hx + cos(a) * hr * 0.92, hy - hr * 0.08 + sin(a) * hr * 0.92, hr * (0.62 if st == "spiky" else 0.42), a + (0.30 if side else 0.10 * (k - 3)), width=0.75, join=True, cone=False, tilt=(-0.05, -0.18))
    if st in ("curly", "afro"):
        for k in range(7):
            a = PI * 1.08 + k * PI * 0.84 / 6
            P.E(hx + cos(a) * hr * 0.86, hy - hr * 0.16 + sin(a) * hr * 0.80, hr * (0.36 if st == "curly" else 0.50), hr * (0.34 if st == "curly" else 0.48), m, join=True)
        if side and st == "curly":
            for dx, dy in ((0.75, 0.0), (0.72, 0.42), (0.42, 0.62)):
                P.E(hx + dx * hr, hy + dy * hr, hr * 0.36, hr * 0.34, m, join=True)
    if st == "bun" and not hat:
        P.E(hx + (hr * 0.55 if side else 0), hy - hr * 1.18, hr * 0.44, hr * 0.40, m)
    # shine and strands
    if big:
        pids = {pid}
        part = P.L.get("parting", 0.12)
        if st not in ("curly", "afro", "mohawk") and not side:
            tips = LOCKS.get(kind, ())
            for k, (tx, ty, w) in enumerate(tips):
                ox = part + (tx - part) * 0.42
                q = [(hx + (ox + turn) * hr, hy - hr * 0.98, hr * w * 0.55), (hx + (part + (tx - part) * 0.86 + turn) * hr, hy - hr * 0.62, hr * w), (hx + (tx * 1.02 + turn) * hr, hy + hr * (ty - 0.62) / 2, hr * w * 0.86),
                     (hx + (tx + turn - 0.03 * (1 if tx > part else -1)) * hr, hy + hr * ty, hr * 0.015)]
                pids.add(P.T(q, m, smooth=5, bias=-0.02 * (k % 3)))
        rx = [-0.70, -0.55, -0.42, -0.28, -0.12, 0.05, 0.20]
        for k, f in enumerate(rx):
            h = (0.10, 0.17, 0.12, 0.20, 0.13, 0.17, 0.09)[k]
            y = 0.70 - 0.14 * abs(f)
            P.DC(hx + (f + turn) * hr, hy - hr * (y + h * 0.5), hx + (f * 1.05 + turn) * hr, hy - hr * (y - h * 0.5), hr * 0.055, None, pids, tone=0.42)
    else:
        P.DC(hx - hr * 0.55, hy - hr * 0.72, hx - hr * 0.05, hy - hr * 0.86, hr * 0.08, None, {pid}, tone=0.55)


# ---------------------------------------------------------------------------
# hats and things on the head
def hats(P, M, hx, hy, hr):
    h, v = P.L.get("hat"), P.view
    x = P.L.get("x", ())
    side, backv = v == "side", v == "back"
    if "glasses" in x or "round" in x or "shades" in x:
        K = P.sp.ink("frame", tuple(P.L.get("framec", (60, 46, 70))))
        G = P.sp.ink("lens", (214, 236, 250))
        if not backv:
            turn = P.pose.get("turn", 0.0)
            R = P.r(hr) * P.sp.S
            es = [(-0.62, 0.8)] if side else [(-0.40 - 0.20 * turn, 1), (0.40 - 0.20 * turn, 1)]
            for f, k in es:
                cx, cy = P.px(hx + f * hr, hy + hr * 0.12)
                r = R * 0.29
                if P.big:
                    if "shades" in x:
                        P.sp.iell(cx, cy, r * k * 1.05, r * 0.86, K)
                        P.sp.iline([(cx - r * 0.4, cy - r * 0.3), (cx - r * 0.05, cy - r * 0.45)], max(1, r * 0.14), P.sp.ink("lensl", (150, 150, 180)))
                    else:
                        n = 26
                        P.sp.iline([(cx + cos(i * TAU / n) * r * k * 1.05, cy + sin(i * TAU / n) * r * 1.0) for i in range(n + 1)], max(1.3, R * 0.045), K)
                        P.sp.iline([(cx - r * 0.55, cy - r * 0.35), (cx - r * 0.25, cy - r * 0.62)], max(1.0, R * 0.04), P.sp.ink("ew", (255, 255, 255)))
                elif not P.sp.dry:
                    cx, cy = int(math.floor(cx)), int(math.floor(cy))
                    if "shades" in x:
                        for i in range(-1, 3):
                            for j in (-1, 0, 1):
                                P.sp.over[cy + j, cx + i] = K
                    else:
                        for i, j in ((-1, -1), (-1, 0), (-1, 1), (-1, 2), (2, -1), (2, 0), (2, 1), (2, 2), (0, 3), (1, 3), (0, -2), (1, -2)):
                            P.sp.over[cy + j, cx + i] = K
            if not side and P.big:
                a, b = P.px(hx + (-0.12 - 0.2 * turn) * hr, hy + hr * 0.08), P.px(hx + (0.12 - 0.2 * turn) * hr, hy + hr * 0.08)
                P.sp.iline([a, b], max(1.2, R * 0.045), K)
    if "earmuffs" in x:                       # the Hush wears ear defenders
        for s in ((-1, 1) if not side else (0.25,)):
            P.E(hx + s * hr * (1.06 if not side else 1), hy + hr * 0.12, hr * (0.24 if not side else 0.36), hr * 0.36, M["acc"])
        q = [(hx + cos(a) * hr * 1.17, hy - hr * 0.06 + sin(a) * hr * 1.20, hr * 0.085) for a in [PI * 1.02 + i * PI * 0.96 / 10 for i in range(11)]]
        if side:
            q = [(hx + hr * (0.25 - 0.10 * sin(i * PI / 6)), hy + hr * (0.0 - 0.21 * i), hr * 0.08) for i in range(7)]
        P.T(q, M["dark"])
    if "goggles" in x and not backv:
        y = hy - hr * 0.52
        P.DC(hx - hr * 1.1, y, hx + hr * 1.1, y, hr * 0.13, M["dark"], None)
        for f in ((-0.40, 0.40) if not side else (-0.62,)):
            P.E(hx + f * hr, y, hr * 0.30, hr * 0.27, M["metal"])
            P.E(hx + f * hr, y, hr * 0.20, hr * 0.17, M["glow"], line=False)
    if "headband" in x:
        P.DC(hx - hr * 1.15, hy - hr * 0.48, hx + hr * 1.15, hy - hr * 0.48, hr * 0.13, M["acc"], None)
    if "flower" in x:
        fx, fy = (hx + hr * 0.72, hy - hr * 0.62) if not side else (hx + hr * 0.25, hy - hr * 0.55)
        for k in range(5):
            a = k * TAU / 5 - PI / 2
            P.E(fx + cos(a) * hr * 0.20, fy + sin(a) * hr * 0.20, hr * 0.17, hr * 0.15, M["acc"], line=P.big)
        P.E(fx, fy, hr * 0.12, hr * 0.12, M["metal"], line=False)
    if "bow" in x:
        bx, by = (hx + hr * 0.0, hy - hr * 1.05) if not side else (hx + hr * 0.45, hy - hr * 0.85)
        for s in (-1, 1):
            P.G([(bx, by), (bx + s * hr * 0.52, by - hr * 0.32), (bx + s * hr * 0.46, by + hr * 0.02), (bx + s * hr * 0.50, by + hr * 0.30)], M["acc"], bulge=0.08)
        P.E(bx, by, hr * 0.13, hr * 0.15, M["acc"])
    if "clip" in x and not backv:
        P.DC(hx + hr * (0.52 if not side else -0.2), hy - hr * 0.42, hx + hr * (0.80 if not side else 0.12), hy - hr * 0.30, hr * 0.07, M["acc"], None)
    if "halfmask" in x and not backv:          # a white domino mask with pointed corners
        turn = P.pose.get("turn", 0.0)
        cx = hx - 0.2 * turn * hr
        q = [(cx - hr * 0.92, hy - hr * 0.42), (cx - hr * 0.45, hy - hr * 0.24), (cx, hy - hr * 0.10), (cx + hr * 0.45, hy - hr * 0.24), (cx + hr * 0.92, hy - hr * 0.42), (cx + hr * 0.80, hy + hr * 0.30),
             (cx + hr * 0.38, hy + hr * 0.46), (cx, hy + hr * 0.20), (cx - hr * 0.38, hy + hr * 0.46), (cx - hr * 0.80, hy + hr * 0.30)]
        if side:
            q = [(hx - hr * 1.02, hy - hr * 0.16), (hx - hr * 0.3, hy - hr * 0.40), (hx + hr * 0.12, hy - hr * 0.30), (hx - hr * 0.1, hy + hr * 0.28), (hx - hr * 0.6, hy + hr * 0.44), (hx - hr * 1.0, hy + hr * 0.24)]
        P.G(q, M["white"], bulge=0.05)
    if not h:
        return
    m, m2 = M["hat"], M["hat2"]
    top = hy - hr * {"straw": 0.74, "ranger": 0.74, "witch": 0.76, "brim": 0.76, "cap": 0.84, "sailorcap": 0.82, "beanie": 0.80, "bandana": 0.80, "helmet": 0.84, "chef": 0.72, "turban": 0.74}.get(h, 0.60)
    if h in ("cap", "sailorcap", "police"):
        P.E(hx + (hr * 0.08 if side else 0), top + hr * 0.02, hr * 1.12, hr * 0.80, m, puff=0.95)
        if h == "cap":
            if not backv:
                if side:
                    P.E(hx - hr * 1.12, top + hr * 0.42, hr * 0.62, hr * 0.17, m2, rot=0.12)
                else:
                    P.E(hx - 0.15 * hr * P.pose.get("turn", 0), top + hr * 0.52, hr * 0.86, hr * 0.25, m2)
            P.E(hx, top - hr * 0.76, hr * 0.12, hr * 0.09, m2, line=False)
            if not side and not backv:
                P.E(hx, top + hr * 0.02, hr * 0.26, hr * 0.24, m2, line=False)
        else:
            P.DC(hx - hr * 1.15, top + hr * 0.50, hx + hr * 1.15, top + hr * 0.50, hr * 0.17, m2, None)
            if not backv:
                P.E(hx - (hr * 0.85 if side else 0), top + hr * 0.66, hr * (0.5 if side else 0.8), hr * 0.15, M["dark"])
                P.E(hx - (hr * 0.8 if side else 0), top + hr * 0.10, hr * 0.17, hr * 0.17, M["metal"], line=False)
    elif h in ("straw", "ranger", "witch", "brim"):
        P.E(hx, top + hr * 0.34, hr * 1.66, hr * (0.44 if not side else 0.36), m, bias=0.05)
        if h == "witch":
            P.G(spline([(hx - hr * 0.86, top + hr * 0.30), (hx - hr * 0.40, top - hr * 0.72), (hx + hr * 0.35, top - hr * 1.55), (hx + hr * 0.85, top - hr * 1.40), (hx + hr * 0.52, top - hr * 0.80), (hx + hr * 0.86, top + hr * 0.30)], 4, closed=True), m)
        else:
            P.E(hx, top - hr * 0.10, hr * 0.92, hr * 0.68, m)
        P.DC(hx - hr * 0.95, top + hr * 0.20, hx + hr * 0.95, top + hr * 0.20, hr * 0.13, m2, None)
        if "feather" in x:
            feather(P, M["acc"], hx + hr * 0.6, top + hr * 0.1, hr * 1.25, -0.95, width=0.34)
    elif h == "topper":
        P.E(hx, top + hr * 0.30, hr * 1.42, hr * 0.32, m)
        P.G([(hx - hr * 0.80, top + hr * 0.22), (hx - hr * 0.90, top - hr * 1.10), (hx + hr * 0.90, top - hr * 1.10), (hx + hr * 0.80, top + hr * 0.22)], m, bulge=0.03)
        P.E(hx, top - hr * 1.10, hr * 0.90, hr * 0.16, m, bias=0.2)
        P.DC(hx - hr * 0.95, top + hr * 0.05, hx + hr * 0.95, top + hr * 0.05, hr * 0.14, m2, None)
    elif h == "beret":
        P.E(hx + hr * 0.22, top - hr * 0.10, hr * 1.22, hr * 0.56, m, rot=0.18)
        P.C(hx + hr * 0.3, top - hr * 0.6, hx + hr * 0.36, top - hr * 0.85, hr * 0.08, hr * 0.06, m)
    elif h == "beanie":
        P.E(hx, top - hr * 0.04, hr * 1.08, hr * 0.84, m)
        P.T([(hx - hr * 1.02, top + hr * 0.38, hr * 0.20), (hx, top + hr * 0.52, hr * 0.22), (hx + hr * 1.02, top + hr * 0.38, hr * 0.20)], m2, smooth=5)
        P.E(hx, top - hr * 0.95, hr * 0.30, hr * 0.30, m2, tuft=0.2, teeth=8)
    elif h == "chef":
        for dx, dy, r in ((-0.55, -0.55, 0.52), (0.55, -0.55, 0.52), (0.0, -0.78, 0.60), (-0.2, -0.4, 0.5), (0.25, -0.4, 0.5)):
            P.E(hx + dx * hr, top + dy * hr, hr * r, hr * r * 0.9, M["white"], join=(dx, dy) != (-0.55, -0.55))
        P.B(hx - hr * 0.86, top - hr * 0.35, hr * 1.72, hr * 0.72, M["white"], r=1.0)
    elif h == "helmet":
        P.E(hx, top + hr * 0.02, hr * 1.16, hr * 0.90, M["metal"])
        P.E(hx, top + hr * 0.50, hr * 1.30, hr * 0.20, M["metal"])
        if not backv:
            P.E(hx - (hr * 0.8 if side else 0), top - hr * 0.12, hr * 0.28, hr * 0.28, M["glow"])
    elif h == "hood":
        q = [(hx + cos(a) * hr * 1.20, hy - hr * 0.06 + sin(a) * hr * 1.20, hr * 0.26) for a in [PI * 0.80 + i * PI * 1.40 / 12 for i in range(13)]]
        if backv:
            P.E(hx, hy - hr * 0.05, hr * 1.24, hr * 1.24, m)
        elif side:
            P.G(spline([(hx - hr * 0.75, hy - hr * 0.95), (hx + hr * 0.3, hy - hr * 1.30), (hx + hr * 1.18, hy - hr * 0.5), (hx + hr * 1.10, hy + hr * 0.75), (hx + hr * 0.20, hy + hr * 1.05), (hx - hr * 0.02, hy + hr * 0.1), (hx - hr * 0.40, hy - hr * 0.55)], 4, closed=True), m)
        else:
            P.T(q, m, smooth=2)
    elif h == "crown":
        cw = hr * 0.78
        q = [(hx - cw, top + 1), (hx - cw * 1.1, top - hr * 0.65), (hx - cw * 0.5, top - hr * 0.25), (hx, top - hr * 0.82), (hx + cw * 0.5, top - hr * 0.25), (hx + cw * 1.1, top - hr * 0.65), (hx + cw, top + 1)]
        P.G(q, M["metal"], tilt=(-0.2, -0.3), round_=0.35)
        P.E(hx, top - hr * 0.1, hr * 0.14, hr * 0.16, M["glow"], line=False)
    elif h == "turban":
        P.E(hx, top - hr * 0.02, hr * 1.16, hr * 0.84, m)
        for a, b in (((-1.0, 0.25), (0.7, -0.65)), ((-0.95, -0.1), (0.3, -0.8)), ((-0.6, 0.5), (1.05, -0.2))):
            P.DL([(hx + a[0] * hr, top + a[1] * hr), (hx + b[0] * hr, top + b[1] * hr)], 0.2, None, None, -0.5)
        if not backv:
            P.E(hx - (hr * 0.8 if side else 0), top + hr * 0.18, hr * 0.17, hr * 0.20, M["metal"])
    elif h == "bandana":
        P.E(hx, top + hr * 0.10, hr * 1.10, hr * 0.74, m)
        for s in (1, 1.5):
            P.T([(hx + hr * 0.95, top + hr * 0.45, hr * 0.14), (hx + hr * 1.35, top + hr * 0.45 * s, hr * 0.12), (hx + hr * 1.6, top + hr * 0.75 * s, hr * 0.05)], m, smooth=4)
    elif h == "leafhat":
        for k in range(9):
            a = -PI / 2 + (k - 4) * 0.36
            leaf(P, m if k % 2 else m2, hx + cos(a) * hr * 0.55, top + hr * 0.3 + sin(a) * hr * 0.5, hr * 0.95, a, width=0.42)


def beard(P, M, hx, hy, hr):
    b, v = P.L.get("beard"), P.view
    if not b or v == "back":
        return
    m = M["beard"]
    side = v == "side"
    tx = -0.20 * P.pose.get("turn", 0.0) * hr if not side else -hr * 0.45
    if b in ("full", "long"):
        ln = 0.75 if b == "full" else 1.55
        q = [(-0.95, 0.15), (-0.72, 0.45), (-0.25, 0.42), (0.0, 0.50), (0.25, 0.42), (0.72, 0.45), (0.95, 0.15), (0.80, 0.85), (0.35, 0.72 + ln * 0.7), (0.0, 0.85 + ln * 0.8), (-0.35, 0.72 + ln * 0.7), (-0.80, 0.85)]
        if side:
            q = [(-0.55, 0.42), (-0.15, 0.30), (0.22, 0.05), (0.30, 0.60), (-0.05, 0.75 + ln * 0.6), (-0.35, 0.90 + ln * 0.7), (-0.62, 0.70 + ln * 0.4), (-0.62, 0.62)]
            tx = -hr * 0.25
        pid = P.G(spline([(hx + tx + a * hr, hy + c * hr) for a, c in q], 3, closed=True), m)
        if P.big:
            _strands(P, pid, [[(hx + tx + f * hr, hy + hr * 0.6), (hx + tx + f * hr * 0.6, hy + hr * (0.8 + ln * 0.6))] for f in (-0.5, -0.2, 0.1, 0.4)], -0.5, 0.14)
        for s in ((-1, 1) if not side else (0.3,)):
            P.T([(hx + tx, hy + hr * 0.50, hr * 0.13), (hx + tx + s * hr * 0.34, hy + hr * 0.52, hr * 0.13), (hx + tx + s * hr * 0.58, hy + hr * 0.66, hr * 0.04)], m, smooth=4, join=False)
    elif b == "stache":
        for s in ((-1, 1) if not side else (0.6,)):
            P.T([(hx + tx + s * hr * 0.04, hy + hr * 0.50, hr * 0.15), (hx + tx + s * hr * 0.36, hy + hr * 0.56, hr * 0.15), (hx + tx + s * hr * 0.70, hy + hr * 0.40, hr * 0.05)], m, smooth=5)
    elif b == "goatee":
        P.E(hx + tx, hy + hr * 0.92, hr * 0.22, hr * 0.26, m)


# ---------------------------------------------------------------------------
# clothes and limbs
def leg(P, M, side, x, hip, view):
    """side -1 left, 1 right of the picture; for the side view -1 is the near leg."""
    p, pose, L = P.p, P.pose, P.L
    lr, ln = p["lr"], p["leg"]
    rot, bend, lift = pose.get("legL" if side < 0 else "legR", (0.0, 0.0, 0.0))
    kind = L.get("bottom", "pants")
    bare = kind in ("shorts", "skirt", "dress", "swim")
    boots = "boots" in L.get("x", ())
    far = FAR * 0.8 if view == "side" and side > 0 else 0.0
    cl, sk = M["bot"], M["skin"] if not L.get("tights") else M["dark"]
    if view == "side":
        a = PI / 2 + rot
        kx, ky = x + cos(a) * ln * 0.50, -hip + sin(a) * ln * 0.50
        b = a - bend * 1.0
        b = PI / 2 + rot + bend
        fx, fy = kx + cos(b) * ln * 0.46, ky + sin(b) * ln * 0.46 - lift
        fy = min(fy, -1.6)
        pts = [(x, -hip, lr * 1.12), (kx, ky, lr * 0.98), (fx, fy, lr * 0.82)]
        P.T(pts, sk if bare else cl, smooth=3, bias=far)
        if kind in ("shorts", "swim"):
            P.C(x, -hip, x + (kx - x) * 0.8, -hip + (ky + hip) * 0.8, lr * 1.25, lr * 1.2, cl, bias=far)
        if boots:
            P.C(kx + (fx - kx) * 0.35, ky + (fy - ky) * 0.35, fx, fy, lr * 1.0, lr * 0.98, M["shoe"], bias=far)
        fr = 0.30 * max(0.0, bend)
        P.E(fx - lr * 0.55, fy + lr * 0.32, lr * 1.42, lr * 0.74, M["shoe"], rot=fr, bias=far)
    elif P.big:
        st = pose.get("stance", 0.0)
        fx, fy = x + side * p["tw"] * (0.10 + 0.34 * st) + rot * 3.0, -lr * 0.95 - lift
        kx, ky = x + (fx - x) * 0.46 + side * lr * 0.12, (-hip + fy) / 2 - lr * 0.4 - lift * 0.3
        wide = L.get("cutleg", 1.0)
        m = sk if bare else cl
        bl = P.melt(x - side * lr * 0.2, -hip, lr * 0.9, lr * 1.9)
        pid = P.T([(x, -hip, lr * 1.34), (x + (kx - x) * 0.5, (-hip + ky) / 2, lr * 1.22), (kx, ky, lr * (0.98 if bare else 1.02 * wide)), (kx + (fx - kx) * 0.45, ky + (fy - ky) * 0.45, lr * (0.90 if bare else 0.98 * wide)),
                   (fx, fy - lr * 0.3, lr * (0.62 if bare else 0.86 * wide))], m, smooth=3, blend=bl)
        if not bare:
            P.DL([(kx - lr * 0.8, ky + lr * 0.1), (kx, ky + lr * 0.35), (kx + lr * 0.8, ky)], lr * 0.07, None, {pid}, -0.5)
            P.DL([(fx - lr * 0.8, fy - lr * 0.9), (fx + lr * 0.3, fy - lr * 0.7)], lr * 0.06, None, {pid}, -0.45)
        if kind in ("shorts", "swim"):
            P.C(x, -hip, x + (kx - x) * 0.8, -hip + (ky + hip) * 0.85, lr * 1.42, lr * 1.40, cl, blend=bl)
        if boots:
            P.C(kx + (fx - kx) * 0.30, ky + (fy - ky) * 0.30, fx, fy - lr * 0.3, lr * 1.06, lr * 0.96, M["shoe"])
            P.C(kx + (fx - kx) * 0.30 - lr * 0.7, ky + (fy - ky) * 0.30, kx + (fx - kx) * 0.30 + lr * 0.7, ky + (fy - ky) * 0.30, lr * 0.34, lr * 0.34, M["shoe"], bias=0.12)
        if view == "front":
            P.E(fx + side * lr * 0.20, fy + lr * 0.34, lr * 1.04, lr * 1.00, M["shoe"], rot=-side * 0.18)
            P.DC(fx - lr * 0.75 + side * lr * 0.25, fy + lr * 1.10, fx + lr * 0.75 + side * lr * 0.25, fy + lr * 1.10, lr * 0.20, M["white"] if L.get("sole", 1) else M["dark"], {P.sp.part})
            if not boots:
                P.DL([(fx - lr * 0.35 + side * lr * 0.15, fy + lr * 0.05), (fx + lr * 0.45 + side * lr * 0.15, fy + lr * 0.12)], lr * 0.09, M["white"], {P.sp.part}, 0)
        else:
            P.E(fx, fy + lr * 0.30, lr * 0.98, lr * 0.86, M["shoe"])
    else:
        spread = p["tw"] * 0.07 * side
        fx, fy = x + spread + rot * 3.0, -1.7 - lift
        ky = (-hip + fy) / 2 - lift * 0.25
        kx = (x + fx) / 2 + side * 0.15 * lr + rot * 1.5
        P.T([(x, -hip, lr * 1.15), (kx, ky, lr * 1.0), (fx, fy - lr * 0.35, lr * 0.84)], sk if bare else cl, smooth=3, bias=far)
        if kind in ("shorts", "swim"):
            P.C(x, -hip, x + (kx - x) * 0.8, -hip + (ky + hip) * 0.85, lr * 1.28, lr * 1.22, cl)
        if boots:
            P.C(kx + (fx - kx) * 0.4, ky + (fy - ky) * 0.4, fx, fy - lr * 0.3, lr * 1.02, lr * 0.98, M["shoe"])
        P.E(fx + side * lr * 0.12, fy + lr * (0.18 if view == "front" else 0.0), lr * 1.06, lr * (0.86 if view == "front" else 0.70), M["shoe"])


def arm(P, M, side, sx, sy, view, front=True):
    p, pose, L = P.p, P.pose, P.L
    ln, r = p["arm"], p["lr"] * 0.86
    rot, bend = pose.get("armL" if side < 0 else "armR", (0.0, 0.12))
    sl = L.get("sleeve", 1.0)
    m = M["top"] if not L.get("sleevec") else M[L["sleevec"]]
    far = FAR * 0.8 if view == "side" and side > 0 else 0.0
    out = side if view != "side" else -1
    a = PI / 2 - rot * out if view != "side" else PI / 2 + rot
    a1 = a - (0.10 * out if view != "side" else 0)
    ex, ey = sx + cos(a1) * ln * 0.50, sy + sin(a1) * ln * 0.50
    b = a1 - bend * (-out if view != "side" else -1.0) * 1.0
    if view != "side":
        b = a1 + bend * out
    hx, hy = ex + cos(b) * ln * 0.46, ey + sin(b) * ln * 0.46
    w = 1.0 + (0.35 if L.get("wide") else 0.0)
    bl = P.melt(sx - side * r * 0.55, sy + r * 0.35, r * 0.75, r * 1.9) if P.big and view != "side" else None
    if P.big:
        if sl < 1:
            k0 = 0.0 if sl <= 0 else min(0.9, sl * 1.5)
            P.T([(sx + (ex - sx) * k0, sy + (ey - sy) * k0, r * (1.06 - 0.14 * k0)), (ex, ey, r * 0.90), (hx, hy, r * 0.70)], M["skin"], smooth=3, bias=far, blend=bl if sl <= 0 else None)
            if sl > 0:
                k = min(1.0, sl * 2)
                P.C(sx, sy, sx + (ex - sx) * k, sy + (ey - sy) * k, r * 1.22, r * 1.20, m, bias=far, blend=bl)
        else:
            q = [(sx, sy, r * 1.18), (sx + (ex - sx) * 0.55, sy + (ey - sy) * 0.55, r * 1.10), (ex, ey, r * 1.00 * w), (hx, hy, r * 0.86 * w * (1.2 if L.get("wide") else 1))]
            pid = P.T(q, m, smooth=3, bias=far, blend=bl)
            fold = [(ex - r * 0.9, ey - r * 0.1), (ex + r * 0.1, ey + r * 0.15), (ex + r * 0.9, ey - r * 0.25)]
            P.DL(fold, r * 0.07, None, {pid}, -0.55)
            if L.get("cuff"):
                P.C(hx - cos(b) * r * 0.7, hy - sin(b) * r * 0.7, hx, hy, r * 1.05 * w, r * 1.08 * w, M[L["cuff"]], bias=far)
    elif sl < 1:
        P.T([(sx, sy, r * 1.02), (ex, ey, r * 0.92), (hx, hy, r * 0.80)], M["skin"], smooth=3, bias=far)
        if sl > 0:
            k = min(1.0, sl * 2)
            P.C(sx, sy, sx + (ex - sx) * k, sy + (ey - sy) * k, r * 1.18, r * 1.14, m, bias=far)
    else:
        P.T([(sx, sy, r * 1.10), (ex, ey, r * 1.02 * w), (hx, hy, r * 0.95 * w * (1.15 if L.get("wide") else 1))], m, smooth=3, bias=far)
        if L.get("cuff"):
            P.E(hx - cos(b) * r * 0.3, hy - sin(b) * r * 0.3, r * 1.12, r * 1.02, M[L["cuff"]], bias=far)
    hm = M["skin"] if not L.get("glove") else M[L["glove"]]
    gx, gy = hx + cos(b) * r * 0.9, hy + sin(b) * r * 0.9
    P.E(gx, gy, r * 0.96, r * 1.00, hm, bias=far)
    if P.big:
        k = side if view != "side" else -1
        P.E(gx - k * r * 0.55, gy - r * 0.10, r * 0.34, r * 0.52, hm, rot=0.3 * k, join=True, bias=far)
        for f in (-0.30, 0.10, 0.46):
            P.DL([(gx + f * r, gy + r * 0.25), (gx + f * r, gy + r * 0.92)], 0.12, None, {P.sp.part}, -0.7)
    hold = pose.get("hold" + ("L" if side < 0 else "R")) or (L.get("hold") if side < 0 else L.get("hold2"))
    if hold and hold != "none":
        prop(P, M, hold, gx, gy, b, view)
    return gx, gy


def prop(P, M, kind, x, y, a, view):
    k = P.p["arm"] / 12.0
    if kind == "orb":
        r = 2.6 * (1 + 0.35 * (k - 1))
        P.E(x, y + r * 0.4, r, r, M["glow"])
        P.C(x - r * 0.9, y + r * 0.4, x + r * 0.9, y + r * 0.4, r * 0.16, r * 0.16, M["metal"])
    elif kind == "baton":
        P.C(x, y, x - 8 * k, y - 9 * k, 0.55 * k, 0.32 * k, M["white"])
        P.E(x + 0.6 * k, y + 0.6 * k, 1.1 * k, 1.0 * k, M["wood"])
    elif kind == "staff":
        P.C(x, y + 12 * k, x - 1 * k, y - 17 * k, 0.75 * k, 0.75 * k, M["wood"])
        P.E(x - 1 * k, y - 18 * k, 2.2 * k, 2.2 * k, M["glow"])
    elif kind == "hammer":
        P.C(x, y + 4 * k, x - 2 * k, y - 10 * k, 0.8 * k, 0.8 * k, M["wood"])
        P.B(x - 6 * k, y - 14 * k, 8 * k, 5 * k, M["metal"], r=0.8)
    elif kind == "rod":
        P.C(x, y, x - 9 * k, y - 15 * k, 0.6 * k, 0.3 * k, M["wood"])
        P.DL([(x - 9 * k, y - 15 * k), (x - 10 * k, y)], 0.16, M["white"], None, 0)
    elif kind == "lute":
        P.E(x + 1.5 * k, y + 1.0 * k, 3.6 * k, 4.4 * k, M["wood"], rot=0.6)
        P.C(x - 0.6 * k, y - 2 * k, x - 6.6 * k, y - 9 * k, 0.8 * k, 0.7 * k, M["leather"])
        P.E(x + 1.3 * k, y + 0.6 * k, 1.1 * k, 1.1 * k, M["dark"], line=False)
    elif kind == "book":
        P.B(x - 3.2 * k, y - 4 * k, 6 * k, 6.6 * k, M["acc"], r=0.6)
        P.DC(x - 2.0 * k, y - 2 * k, x + 1.8 * k, y - 2 * k, 0.4 * k, M["metal"], None)
    elif kind == "basket":
        P.E(x, y + 2.4 * k, 4.0 * k, 2.8 * k, M["wood"])
        for d in (-1.6, 0.4, 2.0):
            P.E(x + d * k, y + 0.2 * k, 1.4 * k, 1.3 * k, M["acc"])
    elif kind == "broom":
        P.C(x, y + 6 * k, x, y - 12 * k, 0.6 * k, 0.6 * k, M["wood"])
        P.G([(x - 1 * k, y + 5 * k), (x + 1 * k, y + 5 * k), (x + 3 * k, y + 11 * k), (x - 3 * k, y + 11 * k)], M["metal"])
    elif kind == "brush":
        P.C(x + 1 * k, y + 2 * k, x - 3 * k, y - 5 * k, 0.5 * k, 0.5 * k, M["wood"])
        P.E(x - 3.4 * k, y - 5.8 * k, 1.0 * k, 1.5 * k, M["acc"], rot=-0.5)
    elif kind == "card":
        P.B(x - 1.6 * k, y - 4 * k, 3.4 * k, 4.6 * k, M["white"], r=0.4, rot=0) if False else P.B(x - 1.6 * k, y - 4 * k, 3.4 * k, 4.6 * k, M["white"], r=0.4)
    elif kind == "lantern":
        P.C(x, y, x, y + 2 * k, 0.4 * k, 0.4 * k, M["metal"])
        P.B(x - 2 * k, y + 2 * k, 4 * k, 5 * k, M["glow"], r=0.8)


def back_things(P, M, view, sy, layer):
    """Capes, backpacks; layer 0 is drawn before the body, 1 after."""
    L, p = P.L, P.p
    x = L.get("x", ())
    tw, th, ln = p["tw"], p["th"], p["leg"]
    t = P.pose.get("t", 0.0) * TAU
    sw = P.pose.get("sway", 0.4) * sin(t) * (tw / 6.6)
    if "cape" in x:
        m = M["hat"] if L.get("capec") is None else M[L["capec"]]
        low = sy + th + ln * L.get("cape_len", 0.62)
        run = P.pose.get("speed", 0.0) * tw * 0.7
        if view == "front" and layer == 0:
            q = [(-tw * 0.95, sy - 1), (-tw * 1.50, sy + th * 0.7), (-tw * 1.75 + sw, low), (-tw * 0.6 + sw, low - 1), (tw * 0.6 + sw, low - 1), (tw * 1.75 + sw, low), (tw * 1.50, sy + th * 0.7), (tw * 0.95, sy - 1)]
            P.G(q, m, bias=-0.35, bulge=0.03)
        elif view == "back" and layer == 1:
            q = [(-tw * 1.02, sy - 1.2), (-tw * 1.42, sy + th * 0.7), (-tw * 1.60 + sw, low), (-tw * 0.5 + sw, low + 1), (tw * 0.5 + sw, low + 1), (tw * 1.60 + sw, low), (tw * 1.42, sy + th * 0.7), (tw * 1.02, sy - 1.2)]
            pid = P.G(q, m, bulge=0.03, round_=0.9)
            _strands(P, pid, [[(f * tw * 0.6, sy + 2), (f * tw * 1.1 + sw, low)] for f in (-0.8, -0.25, 0.3, 0.8)], -0.45, 0.22)
        elif view == "side" and layer == 1:
            q = [(-tw * 0.10, sy - 1), (tw * 0.62, sy - 1), (tw * 1.10 + run * 0.5, sy + th * 0.6), (tw * 1.45 + sw + run * 1.6, low - run * 0.9), (tw * 0.30 + sw + run, low - run * 0.3), (tw * 0.10, sy + th * 0.5)]
            pid = P.G(q, m, bulge=0.03)
            _strands(P, pid, [[(tw * 0.4, sy + 1), (tw * 0.9 + sw + run * 1.2, low - run * 0.6)]], -0.45, 0.2)
    if "pack" in x:
        m = M["acc"] if L.get("packc") is None else M[L["packc"]]
        if view == "front" and layer == 0:
            P.B(-tw * 1.18, sy + th * 0.02, tw * 2.36, th * 0.78, m, r=1.8, bias=-0.3)
        elif view == "back" and layer == 1:
            pid = P.B(-tw * 0.92, sy + th * 0.02, tw * 1.84, th * 0.86, m, r=2.0)
            P.DL([(-tw * 0.8, sy + th * 0.30), (0, sy + th * 0.40), (tw * 0.8, sy + th * 0.30)], 0.24, None, {pid}, -0.8)
            P.B(-tw * 0.48, sy + th * 0.48, tw * 0.96, th * 0.30, m, r=1.0, bias=0.1)
        elif view == "side" and layer == 1:
            P.B(tw * 0.42, sy + th * 0.02, tw * 0.92, th * 0.78, m, r=1.7)
    if "satchel" in x and layer == 1:
        m = M["leather"]
        if view == "front":
            P.DL([(-tw * 0.75, sy + th * 0.02), (tw * 0.85, sy + th * 0.82)], 0.55, m, P.torso, 0.0)
            P.B(tw * 0.42, sy + th * 0.72, tw * 0.86, th * 0.40, m, r=0.8)
        elif view == "back":
            P.DL([(tw * 0.75, sy + th * 0.02), (-tw * 0.85, sy + th * 0.82)], 0.55, m, P.torso, 0.0)
            P.B(-tw * 1.24, sy + th * 0.72, tw * 0.86, th * 0.40, m, r=0.8)
        else:
            P.DL([(-tw * 0.1, sy + th * 0.02), (tw * 0.25, sy + th * 0.7)], 0.5, m, P.torso, 0.0)
            P.B(-tw * 0.18, sy + th * 0.68, tw * 0.90, th * 0.42, m, r=0.8)
    if "wings" in x:
        pass


def torso(P, M, view, sy):
    """Shirt, coat, dress; returns nothing. sy: shoulder height."""
    L, p = P.L, P.p
    tw, th, ln = p["tw"], p["th"], p["leg"]
    m, m2 = M["top"], M["top2"]
    kind = L.get("bottom", "pants")
    cut = L.get("cut", "tee")
    br = P.pose.get("breath", 0.0) * 0.012
    k = 0.80 if view == "side" else 1.0
    w = tw * k * (1 + br)
    hip = sy + th
    fem = L.get("fem")
    waist = 0.80 if fem else 0.92
    hipw = 0.98 if fem else 0.92
    t = P.pose.get("t", 0.0) * TAU
    sw = P.pose.get("sway", 0.4) * sin(t) * 0.8
    pts = [(-w * 0.55, sy - 0.9), (w * 0.55, sy - 0.9), (w * 0.98, sy + th * 0.10), (w * 0.98, sy + th * 0.34), (w * waist, sy + th * 0.66), (w * hipw, hip + 0.6), (-w * hipw, hip + 0.6), (-w * waist, sy + th * 0.66),
           (-w * 0.98, sy + th * 0.34), (-w * 0.98, sy + th * 0.10)]
    # pelvis
    P.E(0, hip - 0.2, w * 0.95, th * 0.17, M["bot"] if kind != "dress" else m)
    if kind in ("skirt", "dress", "robe", "coat"):
        sl = {"skirt": 0.52, "dress": 0.66, "robe": 0.94, "coat": 0.60}[kind] * L.get("hem", 1.0)
        sm = M["bot"] if kind == "skirt" else m
        low = hip + ln * sl
        flare = {"skirt": 1.55, "dress": 1.60, "robe": 1.38, "coat": 1.36}[kind] * (1.12 if view == "side" else 1.0)
        q = [(-w * 0.86, hip - th * 0.30), (w * 0.86, hip - th * 0.30), (w * flare * 0.92 + sw * 0.4, low - ln * 0.16), (w * flare + sw, low), (w * flare * 0.5 + sw, low + 1.0), (sw, low + 0.6), (-w * flare * 0.5 + sw, low + 1.0),
             (-w * flare + sw, low), (-w * flare * 0.92 + sw * 0.4, low - ln * 0.16)]
        pid = P.G(q, sm, round_=1.0)
        P.torso.add(pid)
        for f in (-0.62, -0.2, 0.25, 0.66):
            P.DL([(f * w * 0.7, hip), (f * w * flare + sw, low)], 0.14 if not P.big else 0.26, None, {pid}, -0.42)
        if L.get("trim"):
            P.DG([(-w * 3, low - ln * 0.10), (w * 3, low - ln * 0.10), (w * 3, low + 4), (-w * 3, low + 4)], M[L["trim"]], {pid})
        if kind == "coat" and view == "front":
            P.DG([(-w * 0.16, hip - th * 0.3), (w * 0.16, hip - th * 0.3), (w * 0.52 + sw, low + 3), (-w * 0.52 + sw, low + 3)], M["bot"], {pid}, tone=-0.5)
    pid = P.G(pts, m, bulge=0.05, round_=1.0, tilt=(-0.05, -0.05))
    P.torso.add(pid)
    T = {pid}
    if P.big:
        P.DL([(-w * 0.62, sy + th * 0.62), (-w * 0.2, sy + th * 0.70)], 0.2, None, T, -0.35)
        P.DL([(w * 0.70, sy + th * 0.50), (w * 0.30, sy + th * 0.66)], 0.2, None, T, -0.35)
    fr = view == "front"
    sd = view == "side"
    if cut in ("jacket", "coat", "vest", "blazer"):
        if fr:
            P.DG([(-w * 0.30, sy - 1), (w * 0.30, sy - 1), (w * 0.22, hip + 1), (-w * 0.22, hip + 1)], m2, T, bulge=0.02)
            for s in (-1, 1):
                P.DL([(s * w * 0.32, sy - 1), (s * w * 0.24, hip + 1)], 0.16 if not P.big else 0.26, None, T, -0.9)
            if cut in ("blazer", "coat"):
                for s in (-1, 1):
                    P.DG([(s * w * 0.30, sy - 1), (s * w * 0.62, sy + th * 0.10), (s * w * 0.42, sy + th * 0.22), (s * w * 0.26, sy + th * 0.46)], m, T, tone=0.35)
        elif sd:
            P.DG([(-w * 1.2, sy - 1), (-w * 0.58, sy - 1), (-w * 0.62, hip + 1), (-w * 1.2, hip + 1)], m2, T)
        if L.get("collar", 1) and not P.L.get("scarfc"):
            P.T([(-w * 0.52, sy - 0.2, tw * 0.16), (0, sy + th * 0.07, tw * 0.14), (w * 0.52, sy - 0.2, tw * 0.16)], m, smooth=4, bias=0.1) if fr else None
    elif cut == "overall":
        P.DG([(-w * 0.62, sy + th * 0.42), (w * 0.62, sy + th * 0.42), (w * 1.2, hip + 2), (-w * 1.2, hip + 2)], M["bot"], T)
        for s in ((-1, 1) if not sd else (0.1,)):
            P.DL([(s * w * 0.52, sy - 1), (s * w * 0.50, sy + th * 0.45)], tw * 0.13, M["bot"], T, 0)
            if fr:
                P.DE(s * w * 0.50, sy + th * 0.46, tw * 0.10, tw * 0.10, M["metal"], T, rag=0)
    elif cut == "apron":
        if fr:
            P.G([(-w * 0.55, sy + th * 0.22), (w * 0.55, sy + th * 0.22), (w * 0.86, hip), (w * 0.86, hip + ln * 0.38), (-w * 0.86, hip + ln * 0.38), (-w * 0.86, hip)], m2, bulge=0.03)
            P.DL([(-w * 0.9, sy + th * 0.72), (w * 0.9, sy + th * 0.72)], 0.2, None, None, -0.4)
        elif sd:
            P.G([(-w * 1.08, sy + th * 0.22), (-w * 0.40, sy + th * 0.22), (-w * 0.30, hip + ln * 0.36), (-w * 1.15, hip + ln * 0.38)], m2)
        else:
            P.DL([(-w * 0.9, sy + th * 0.72), (w * 0.9, sy + th * 0.72)], 0.4, m2, T, 0)
    elif cut == "stripes":
        for k_ in range(4):
            P.DC(-w * 1.2, sy + th * (0.16 + 0.24 * k_), w * 1.2, sy + th * (0.16 + 0.24 * k_), th * 0.050, m2, T)
    elif cut == "sash":
        P.DL([(-w * 0.8, sy), (w * 0.9, hip)], tw * 0.17, m2, T, 0)
    elif cut == "robe":
        if fr:
            P.DL([(-w * 0.45, sy - 1), (w * 0.10, sy + th * 0.55)], tw * 0.12, m2, T, 0)
            P.DL([(w * 0.45, sy - 1), (-w * 0.02, sy + th * 0.45)], tw * 0.12, m2, T, 0)
        P.DC(-w * 1.2, sy + th * 0.72, w * 1.2, sy + th * 0.72, th * 0.09, M["acc"], T)
    elif cut == "tux":
        if fr:
            P.DG([(-w * 0.34, sy - 1), (w * 0.34, sy - 1), (0, sy + th * 0.70)], M["white"], T)
            for s in (-1, 1):
                P.DL([(s * w * 0.36, sy - 1), (0, sy + th * 0.72)], 0.2, None, T, -0.9)
            P.G([(0, sy + th * 0.08), (-tw * 0.30, sy - th * 0.02), (-tw * 0.30, sy + th * 0.18)], M["acc"])
            P.G([(0, sy + th * 0.08), (tw * 0.30, sy - th * 0.02), (tw * 0.30, sy + th * 0.18)], M["acc"])
    elif cut == "sweater":
        P.DC(-w * 1.2, hip - 0.2, w * 1.2, hip - 0.2, th * 0.08, m2, T)
        if not (view == "back"):
            for f in (-0.6, -0.2, 0.2, 0.6):
                P.DE(f * w, sy + th * 0.42, tw * 0.11, tw * 0.11, m2, T, rag=0)
    if L.get("emblem") and fr:
        P.DE(-w * 0.42, sy + th * 0.30, tw * 0.17, tw * 0.17, M["acc"], T, rag=0)
        P.DL([(-w * 0.42 - tw * 0.1, sy + th * 0.30 - tw * 0.1), (-w * 0.42 + tw * 0.1, sy + th * 0.30 + tw * 0.1)], 0.16, M["white"], T, 0)
    if L.get("belt"):
        P.DC(-w * 1.2, hip - th * 0.06, w * 1.2, hip - th * 0.06, th * 0.055, M["leather"], T)
        if fr:
            P.DE(0, hip - th * 0.06, tw * 0.13, th * 0.07, M["metal"], T, rag=0)
    if L.get("buttons") and fr:
        for j in (0.25, 0.48, 0.71):
            P.DE(0, sy + th * j, tw * 0.075, tw * 0.075, M["metal"], T, rag=0)


def draw(sp, look, prop_, view, pose, gx, gy, s=1.0):
    """Draw one person; returns the Body with .head = (x, y, r) in units."""
    P = Body(sp, look, prop_, view, pose, gx, gy, s)
    M = mats(sp, look, P.big)
    p = P.p
    P.torso = set()
    bob = pose.get("bob", 0.0)
    leg_len = p["leg"] * (1 - 0.0)
    drop = pose.get("crouch", 0.0) * leg_len
    hip = leg_len - drop + 1.0
    sy = -(hip + p["th"]) - bob
    hr = p["hr"] * look.get("hs", 1.0)
    lean = pose.get("lean", 0.0)
    hx = (-0.4 if view == "side" else 0.0) + pose.get("hdx", 0.0)
    hy = sy - p["neck"] - hr * 0.78 + pose.get("hdy", 0.0)
    L = look
    robe = L.get("bottom") == "robe"
    k = 0.44 if view != "side" else 0.10
    tw = p["tw"]
    # legs stay on the ground, the upper body leans
    order = (1, -1) if view != "side" else (1, -1)
    if not (robe and view != "side" and False):
        with P.bone("hips", 0, 0):
            for sd in order:
                leg(P, M, sd, sd * tw * k, hip + bob * 0.8, view)
    P.pose = dict(pose, upper={"rot": -lean})
    with P.bone("upper", 0, -hip):
        P.pose = dict(pose)
        with P.bone("head", 0, sy):
            hair_back(P, M, hx, hy, hr)
        back_things(P, M, view, sy, 0)
        if p["neck"]:
            P.C(0, sy + p["th"] * 0.08, hx, hy + hr * 0.6, hr * 0.40, hr * 0.33, M["skin"], bias=-0.22)
        shx = tw * ((0.98 if not P.big else 0.88) if view != "side" else 0.02)
        shy = sy + p["lr"] * 0.62
        up = pose.get("arms_front", False)
        if view == "side":
            arm(P, M, 1, shx - tw * 0.15, shy, view)
            torso(P, M, view, sy)
            back_things(P, M, view, sy, 1)
        elif view == "back":
            for sd in (-1, 1):
                arm(P, M, sd, sd * shx, shy, view)
            torso(P, M, view, sy)
            back_things(P, M, view, sy, 1)
        else:
            torso(P, M, view, sy)
            for sd in (1, -1):
                arm(P, M, sd, sd * shx, shy, view)
            back_things(P, M, view, sy, 1)
        with P.bone("head", 0, sy):
            sc = L.get("scarfc")
            if sc and view != "back":
                P.T([(-tw * 0.62, sy - 0.2, tw * 0.24), (0, sy + tw * 0.16, tw * 0.27), (tw * 0.62, sy - 0.2, tw * 0.24)], M[sc], smooth=5)
                e = 1 if view == "front" else 1.0
                sw = P.pose.get("sway", 0.4) * sin(pose.get("t", 0) * TAU)
                P.T([(tw * 0.35, sy + tw * 0.2, tw * 0.20), (tw * 0.55 * e + sw * 0.4, sy + tw * 0.9, tw * 0.19), (tw * 0.50 * e + sw, sy + tw * 1.5, tw * 0.17)], M[sc], smooth=4)
            # ears behind the hair, head, face
            if view != "back":
                P.hpid = None
                es = ((-1, 1) if view == "front" else ())
                for sd in es:
                    P.E(hx + sd * hr * 0.98 - 0.12 * hr * pose.get("turn", 0), hy + hr * 0.16, hr * 0.17, hr * 0.24, M["skin"])
            if view == "side":
                pf, bi = (0.62, 0.10) if P.big else (0.8, 0.05)
                P.hpid = P.E(hx, hy, hr * 0.98, hr * 0.96, M["skin"], puff=pf, bias=bi)
                P.E(hx - hr * 0.30, hy + hr * 0.42, hr * 0.62, hr * 0.52, M["skin"], join=True, puff=pf, bias=bi)
                P.E(hx - hr * 0.96, hy + hr * 0.30, hr * 0.13, hr * 0.12, M["skin"], join=True)
                P.E(hx + hr * 0.12, hy + hr * 0.20, hr * 0.16, hr * 0.22, M["skin"])
            else:
                pf, bi = (0.62, 0.10) if P.big else (0.8, 0.05)
                P.hpid = P.E(hx, hy, hr * 0.99, hr * 0.94, M["skin"], puff=pf, bias=bi)
                P.E(hx - 0.06 * hr * pose.get("turn", 0), hy + hr * 0.40, hr * 0.74, hr * 0.58, M["skin"], join=True, puff=pf, bias=bi)
            if "halfmask" in L.get("x", ()):
                hats(P, M, hx, hy, hr) if False else None
            hair_front(P, M, hx, hy, hr)
            beard(P, M, hx, hy, hr)
            if L.get("cover") and view != "back":          # scarf or mask over the mouth
                P.T([(hx - hr * 0.95, hy + hr * 0.52, hr * 0.26), (hx, hy + hr * 0.72, hr * 0.34), (hx + hr * 0.95, hy + hr * 0.52, hr * 0.26)], M[L["cover"]], smooth=5)
            hats(P, M, hx, hy, hr)
            face(P, M, hx, hy, hr)
            if "earring" in L.get("x", ()) and view == "front":
                for sd in (-1, 1):
                    P.E(hx + sd * hr * 1.0, hy + hr * 0.52, hr * 0.09, hr * 0.12, M["metal"], line=P.big)
    P.head = (hx, hy, hr)
    return P


# ---------------------------------------------------------------------------
# movements
def walk_pose(i, n, view, run=False):
    a = TAU * i / n
    s, c = sin(a), cos(a)
    A = 0.95 if run else 0.52
    pose = {"t": i / n, "sway": 1.4 if run else 0.8, "speed": 1.0 if run else 0.35}
    if view == "side":
        def lg(ph):
            r = -A * sin(ph)                      # negative: forward (to the left)
            fw = cos(ph)
            bend = (1.25 if run else 0.62) * max(0.0, fw) + (0.18 if run else 0.06)
            return (r * (0.62 if r > 0 else 0.75) * (-1) * -1, -bend if False else bend, (1.6 if run else 0.7) * max(0.0, fw))
        # leg angle: positive turns the foot to the left (forward)
        def leg_(ph):
            sw = sin(ph)
            fw = max(0.0, cos(ph))
            return (A * sw, -(1.35 if run else 0.70) * fw - (0.10 if run else 0.0), (1.2 if run else 0.5) * fw)
        pose["legL"], pose["legR"] = leg_(a), leg_(a + PI)
        B = 0.95 if run else 0.55
        el = 1.15 if run else 0.28
        pose["armL"], pose["armR"] = (-B * s, el), (B * s, el)
        pose["bob"] = (1.6 if run else 0.9) * abs(c) - (0.2 if run else 0.2)
        pose["lean"] = 0.20 if run else 0.04
    else:
        lift = 3.6 if run else 2.2
        pose["legL"] = (0.10 * s, 0, lift * max(0.0, s))
        pose["legR"] = (0.10 * s, 0, lift * max(0.0, -s))
        k = 0.42 if run else 0.16
        pose["armL"] = (0.10 + k * max(0.0, -s), 0.12 + (0.9 if run else 0.25) * max(0.0, -s))
        pose["armR"] = (0.10 + k * max(0.0, s), 0.12 + (0.9 if run else 0.25) * max(0.0, s))
        pose["bob"] = (1.6 if run else 0.8) * abs(s)
        pose["hdx"] = 0.35 * s
    return pose


def idle_pose(i, n, view):
    a = TAU * i / n
    s = sin(a)
    return {"t": i / n, "sway": 0.5, "breath": s, "bob": 0.0, "hdy": -0.35 * s, "armL": (0.06, 0.10 + 0.03 * s), "armR": (0.06, 0.10 + 0.03 * s), "legL": (0, 0, 0), "legR": (0, 0, 0)}
