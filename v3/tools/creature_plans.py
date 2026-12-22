"""Wildlings in high resolution, part 2: the body plans (build time only)."""
import math

from creature_hd import (FAR, back, crystal, ears, feather, flame, head_features, horns, leaf, pattern_body, plates_on, prehead, spike, tail, wings)
from hd import spline

PI = math.pi
TAU_ = 2 * math.pi


def head_bone(P, A):
    hx, hy, hr = A["head"]
    px, py = A.get("hp") or (hx + hr * 0.45, hy + hr * 0.75)
    return P.bone("head", px, py)


def _toes(P, pid, x, lw, n=2):
    for k in range(n):
        tx = x - lw * (0.95 - k * 0.55)
        P.DL([(tx, -lw * 0.62), (tx - 0.10, -lw * 0.10)], 0.13, None, {pid}, -0.95)


def _claws(P, M, x, lw, n=3):
    for k in range(n):
        spike(P, M["ivory"], x - lw * (1.25 - k * 0.45), -lw * 0.34, lw * 0.62, 2.5 - k * 0.35, width=0.55, line=False)


def leg(P, M, L, A, x, ytop, lw, m, bias=0.0, toe=-0.9, foot_m=None, foot=True):
    n = A["nleg"] = A.get("nleg", -1) + 1
    with P.bone("leg%d" % n, x, ytop):
        pid = P.T([(x, ytop, lw * 1.30), (x + 0.3, ytop * 0.5 - lw * 0.4, lw * 1.02), (x - 0.4, -lw * 0.9, lw * 0.84)], m, smooth=4, bias=bias,
                  blend=None if bias else P.melt(x + 0.4, ytop - lw * 0.5, lw * 0.7, lw * 2.0))
        if foot:
            P.E(x + toe, -lw * 0.72, lw * 1.34, lw * 0.76, m, join=True, bias=bias)
            if foot_m is not None:
                P.DE(x + toe, -lw * 0.55, lw * 1.5, lw * 0.9, foot_m, {pid})
            _toes(P, pid, x + toe, lw * 1.05)
            if "claws" in L.get("x", ()):
                _claws(P, M, x + toe, lw)
    return pid


def _paw(P, M, L, x, lw, m, pid, bias, foot_m):
    P.E(x - lw * 0.38, -lw * 0.60, lw * 1.16, lw * 0.66, m, join=True, bias=bias)
    if foot_m is not None:
        P.DE(x - lw * 0.3, -lw * 0.8, lw * 1.55, lw * 1.25, foot_m, {pid})
    _toes(P, pid, x - lw * 0.10, lw)
    if "claws" in L.get("x", ()):
        _claws(P, M, x, lw * 0.9)


def qleg(P, M, L, A, x, ytop, lw, m, bias=0.0, foot_m=None, lean=-0.6, melt=0.0):
    """A column leg that grows out of the body."""
    n = A["nleg"] = A.get("nleg", -1) + 1
    with P.bone("leg%d" % n, x, ytop):
        xb = x + lean
        bl = P.melt(x, ytop - lw * 0.3, lw * 1.25, lw * 2.6) if melt else None
        pid = P.T([(x, ytop, lw * 1.25), ((x + xb) / 2 + 0.35, ytop * 0.52, lw * 1.0), (xb, -lw * 0.85, lw * 0.86)], m, smooth=4, bias=bias, blend=bl)
        _paw(P, M, L, xb, lw, m, pid, bias, foot_m)
    return pid


def fore_leg(P, M, L, A, x, ytop, ll, lw, m, bias=0.0, foot_m=None, melt=True):
    """Shoulder, elbow, wrist, paw."""
    n = A["nleg"] = A.get("nleg", -1) + 1
    with P.bone("leg%d" % n, x, ytop):
        ye = -ll * 1.02
        bl = P.melt(x + 0.2, ytop, lw * 1.75, lw * 3.3) if melt else None
        pid = P.T([(x + 0.2, ytop, lw * 1.75), (x + 1.0, (ytop + ye) / 2, lw * 1.45), (x + 0.9, ye, lw * 1.08), (x - 0.2, ye * 0.45, lw * 0.80), (x - 0.5, -lw * 0.8, lw * 0.82)], m,
                  smooth=5, bias=bias, blend=bl)
        _paw(P, M, L, x - 0.5, lw, m, pid, bias, foot_m)
    return pid


def hind_leg(P, M, L, A, x, ytop, ll, lw, th, m, bias=0.0, foot_m=None, melt=True):
    """Thigh, knee, hock, paw: a runner's leg."""
    n = A["nleg"] = A.get("nleg", -1) + 1
    cr = P.pose.get("crouch", 0.0)
    with P.bone("leg%d" % n, x, ytop):
        yk = -ll * (1.02 - 0.25 * cr)
        yh = -ll * 0.52
        bl = P.melt(x + 0.7, ytop - th * 0.25, th * 0.75, th * 1.5) if melt else None
        pid = P.T([(x + 0.8, ytop, th * 0.98), (x + 0.2, (ytop * 0.55 + yk * 0.45), th * 0.92), (x - 1.2, yk, lw * 1.35)], m, smooth=4, bias=bias, blend=bl)
        P.T([(x - 1.2, yk, lw * 1.35), (x + 1.2, (yk + yh) / 2, lw * 1.0), (x + 2.3, yh, lw * 0.80), (x + 1.4, -lw * 0.9, lw * 0.76)], m, smooth=5, bias=bias, join=True)
        _paw(P, M, L, x + 1.2, lw, m, pid, bias, foot_m)
    return pid


def _foot_mat(L, M, A):
    return M[L["fm"]] if L.get("fm") else (M["c2"] if "socks" in A["pat"] else None)


def plan_quad(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    cr = P.pose.get("crouch", 0.0)
    heavy = b.get("lw", 1.0) >= 1.25
    low = b.get("ll", 1.0) <= 0.75
    runner = cute < 0.55 and not heavy and not low          # grown and built for running
    g = 1.0 - cute
    bl = (29 + 1.5 * g) * b.get("bl", 1.0)
    bh = (16.5 - (1.6 if runner else 0.0)) * b.get("bh", 1.0)
    ll = (7.5 + (2.6 if runner else 0.6 * g)) * b.get("ll", 1.0) * (1 - 0.78 * cr)
    lw = (3.2 - (0.55 if runner else 0.0)) * b.get("lw", 1.0)
    hr = (9.5 - 0.9 * g) * b.get("hr", 1.0) * (1 + 0.32 * cute)
    sn = b.get("sn", 0.45)
    neck = b.get("neck", 0.22 if runner else 0.0)
    br = 1 + 0.022 * P.pose.get("breath", 0.0)
    bx, by = 3.5, -(ll + bh * 0.5)
    fx, rx_ = bx - bl * 0.27, bx + bl * 0.27
    hx = bx - bl * (0.44 + 0.05 * (runner and neck > 0)) - neck * 3
    hy = by - bh * 0.30 - hr * 0.68 - neck * hr * 1.0
    A.update(head=(hx, hy, hr), hp=(bx - bl * 0.30, by - bh * 0.12), turn=b.get("turn", 0.45 - 0.3 * cute), body=(bx, by, bl / 2, bh / 2),
             back=[(bx - bl * 0.18, by - bh * 0.47), (bx + bl * 0.06, by - bh * (0.42 if runner else 0.5)), (bx + bl * 0.3, by - bh * 0.42)],
             tail=(bx + bl * 0.45, by - bh * 0.16), belly=(bx - bl * 0.02, by + bh * 0.44, bl * 0.46, bh * 0.20), belly_tone=-0.12,
             wing=(bx - bl * 0.10, by - bh * 0.22))
    leg_m = M[L.get("lc", "c1")]
    foot_m = _foot_mat(L, M, A)
    tail(P, L, M, A)
    winged = "wings_feather" in L.get("x", ())
    if winged:
        A["wing_ox"] = {1: -0.55, -1: 1.0}
        A["ws"] = 1.12
        wings(P, L, M, A, sides=(1,))
    back(P, dict(L, x=tuple(v for v in L.get("x", ()) if v != "wings_feather")) if winged else L, M, A)
    if runner:
        fore_leg(P, M, L, A, fx + 3.0, by + bh * 0.05, ll, lw * 0.95, leg_m, FAR, foot_m, melt=False)
        hind_leg(P, M, L, A, rx_ + 2.6, by + bh * 0.05, ll, lw * 0.95, bh * 0.36, leg_m, FAR, foot_m, melt=False)
    else:
        for x, ln in ((fx + 2.6, -0.4), (rx_ + 2.6, 0.3)):
            qleg(P, M, L, A, x, by + bh * 0.1, lw * 0.95, leg_m, bias=FAR, foot_m=foot_m, lean=ln)
    if runner:
        A["pid"]["body"] = bp = P.E(bx + bl * 0.02, by - bh * 0.02, bl * 0.44, bh * 0.42 * br, M["c1"], rot=-0.05)
        P.E(bx - bl * 0.27, by + bh * 0.02, bl * 0.235, bh * 0.56 * br, M["c1"], join=True, rot=0.12)
        P.E(bx + bl * 0.29, by - bh * 0.02, bl * 0.205, bh * 0.48, M["c1"], join=True)
    else:
        A["pid"]["body"] = bp = P.E(bx, by, bl / 2, bh / 2 * br, M["c1"], rot=-0.06)
        P.E(bx - bl * 0.27, by + bh * 0.04, bl * 0.25, bh * 0.56 * br, M["c1"], join=True)
    pattern_body(P, L, M, A)
    P.soft(bx + bl * 0.03, by + bh * 0.02, bl * 0.12, bh * 0.50, -0.14, {bp})
    if runner:
        hind_leg(P, M, L, A, rx_, by + bh * 0.06, ll, lw, bh * 0.40, leg_m, 0.0, foot_m)
        fore_leg(P, M, L, A, fx, by + bh * 0.08, ll, lw, leg_m, 0.0, foot_m)
    else:
        if cute < 0.5 and b.get("haunch", 1):
            P.E(rx_ + 1.0, by + bh * 0.10, bl * 0.17, bh * 0.38, M["c1"], rot=0.25, blend=P.melt(rx_ + 1.2, by - bh * 0.10, bh * 0.32, bh * 0.70))
        A["nleg"] = 1
        qleg(P, M, L, A, fx, by + bh * 0.22, lw, leg_m, foot_m=foot_m, lean=-0.5, melt=1)
        qleg(P, M, L, A, rx_, by + bh * 0.22, lw, leg_m, foot_m=foot_m, lean=0.2, melt=1)
    if winged:
        wings(P, L, M, A, sides=(-1,))
    with head_bone(P, A):
        if neck > 0:
            P.T([(bx - bl * 0.30, by - bh * 0.10, bh * 0.42), ((bx - bl * 0.30 + hx + hr * 0.25) / 2 + 0.6, (by - bh * 0.1 + hy + hr * 0.35) / 2, bh * 0.34),
                 (hx + hr * 0.25, hy + hr * 0.35, hr * 0.56)], M["c1"], smooth=5, blend=P.melt(bx - bl * 0.29, by + bh * 0.02, bh * 0.46, bh * 0.92))
        if P.skin == "fur" and "mane" not in L.get("x", ()) and "collar" not in L.get("x", ()) and cute < 0.85:
            P.E(bx - bl * (0.36 + 0.05 * (neck > 0)), by - bh * (0.02 + 0.10 * (neck > 0)), bl * 0.15, bh * 0.40, M["c2" if "belly" in A["pat"] else "c1"], tuft=0.24, teeth=11, rot=0.2)
        prehead(P, L, M, A)
        hm = M[L.get("hc", "c1")]
        hp = P.E(hx, hy, hr * 1.04, hr * (0.96 - 0.04 * runner), hm)
        A["pid"]["head"] = hp
        if P.skin == "fur" and cute < 0.75:
            P.E(hx + hr * 0.62, hy + hr * 0.42, hr * 0.46, hr * 0.34, hm, join=True, rot=0.5, tuft=0.34, teeth=7, tphase=0.45)
        if sn > 0:
            turn = A["turn"]
            grown = cute < 0.55
            ext = hr * ((0.22 if not grown else 0.10) + (0.0 if not grown else 0.52) * sn)
            snx = hx - hr * (0.38 + 0.45 * turn) - (hr * 0.22 * sn if not grown else ext)
            sny = hy + hr * (0.30 if not grown else 0.34)
            srx, sry = hr * (0.34 + 0.3 * sn), hr * (0.30 + 0.05 * sn)
            sm = M[L.get("snc", L.get("hc", "c1"))]
            if grown:                 # a tapering muzzle with a jaw
                P.T([(hx - hr * 0.30, hy + hr * 0.22, hr * 0.60), (snx + srx * 0.5, sny - hr * 0.02, sry * 1.18), (snx - srx * 0.45, sny + hr * 0.02, sry * 0.86)], sm, smooth=4, join=True)
                P.E(snx + srx * 0.45, sny + sry * 0.62, srx * 0.85, sry * 0.52, sm, join=True)
                P.soft(hx - hr * 0.55, hy - hr * 0.42, hr * 0.42, hr * 0.13, 0.22, {hp})
                A["nose"] = (snx - srx * 0.45 - sry * 0.66, sny - sry * 0.34)
                A["mouth_at"] = (snx + srx * 0.10, sny + sry * 0.52)
            else:
                P.E(snx, sny, srx, sry, sm, join=True, puff=0.9)
                A["nose"] = (snx - hr * (0.27 + 0.26 * sn), sny - hr * 0.14)
                A["mouth_at"] = (snx + hr * 0.02, sny + hr * 0.10)
            if "muzzle" in A["pat"]:
                P.DE(snx + hr * 0.05, sny + hr * 0.08, hr * (0.36 + 0.3 * sn), hr * 0.3, M["c2"], {hp})
            A.setdefault("mouth", "smile")
        head_features(P, L, M, A)


def _arm(P, M, L, A, name, x0, y0, x1, y1, r0, r1, am, hx, hy, hand_r, hand_m, bias=0.0, glove=False):
    with P.bone(name, x0, y0):
        mx, my = (x0 + x1) / 2 + (x1 - x0) * 0.22, (y0 + y1) / 2 + 0.3
        P.T([(x0, y0, r0), (mx, my, (r0 + r1) / 2), (x1, y1, r1)], am, smooth=5, bias=bias, blend=None if bias else P.melt(x0 + 0.8, y0 - 0.6, r0 * 0.5, r0 * 1.9))
        pid = P.E(hx, hy, hand_r, hand_r * 0.95, hand_m, join=not glove, bias=bias)
        if glove:
            P.E(hx + hand_r * 0.55, hy - hand_r * 0.45, hand_r * 0.42, hand_r * 0.34, hand_m, join=True, bias=bias)
        else:
            for k in (-0.35, 0.25):
                P.DL([(hx + k * hand_r, hy + hand_r * 0.25), (hx + k * hand_r * 1.1, hy + hand_r * 0.95)], 0.13, None, {pid}, -0.8)
        if "claws" in L.get("x", ()):
            for k in range(3):
                spike(P, M["ivory"], hx - hand_r * 0.6 + k * hand_r * 0.6, hy + hand_r * 0.65, 2.7, 1.85 - 0.2 * k, width=0.5)
        if "blades" in L.get("x", ()):
            spike(P, M["c3"], hx, hy, 13, -2.3, width=0.3, tilt=(-0.4, -0.4))


def plan_biped(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    cr = P.pose.get("crouch", 0.0)
    bw = 9.5 * b.get("bw", 1.0)
    bh = 12.0 * b.get("bh", 1.0)
    ll = 5.5 * b.get("ll", 1.0) * (1 - 0.7 * cr)
    hr = 9.5 * b.get("hr", 1.0) * (1 + 0.22 * cute)
    turn = b.get("turn", 0.22)
    br = 1 + 0.02 * P.pose.get("breath", 0.0)
    bx, by = 1.5, -(ll + bh)
    hx, hy = bx - turn * 3, by - bh * 0.78 - hr * 0.62 - b.get("neck", 0) * 3
    if b.get("nohead"):
        hx, hy, hr = bx, by - bh * 0.25, bw * 0.85
    A.update(head=(hx, hy, hr), hp=(bx, by - bh * 0.55), turn=turn, body=(bx, by, bw, bh), tail=(bx + bw * 0.7, by + bh * 0.45),
             back=[(bx + bw * 0.3, by - bh * 0.75), (bx + bw * 0.65, by - bh * 0.35)], wing=(bx + bw * 0.25, by - bh * 0.55),
             belly=(bx - bw * 0.12, by + bh * 0.18, bw * 0.62, bh * 0.66), belly_lines=1)
    tail(P, L, M, A)
    back(P, L, M, A)
    am = M[L.get("ac", "c1")]
    arm = b.get("arm", 1.0)
    glove = bool(L.get("gc"))
    hand_m = M[L["gc"]] if glove else am
    hand_r = 2.6 * arm * (1.5 if glove else 1.0)
    if arm:
        _arm(P, M, L, A, "armR", bx + bw * 0.78, by - bh * 0.42, bx + bw * 1.12, by + bh * 0.2, 2.5 * arm, 2.0 * arm, am, bx + bw * 1.15,
             by + bh * 0.28, hand_r, hand_m, FAR, glove)
    leg_m = M[L.get("lc", "c1")]
    foot_m = _foot_mat(L, M, A)
    lw = b.get("lw", 1.0)
    leg(P, M, L, A, bx + bw * 0.42, by + bh * 0.5, 2.9 * lw, leg_m, bias=FAR, toe=-1.3, foot_m=foot_m)
    bp = A["pid"]["body"] = P.E(bx, by, bw * br, bh, M["c1"])
    if P.skin == "fur":
        P.E(bx, by + bh * 0.55, bw * 0.98 * br, bh * 0.52, M["c1"], join=True)
    pattern_body(P, L, M, A)
    leg(P, M, L, A, bx - bw * 0.42, by + bh * 0.55, 3.1 * lw, leg_m, toe=-1.3, foot_m=foot_m)
    if L.get("scarf") or "scarf" in L.get("x", ()):
        sc = M[L.get("sfc", "c3")]
        P.T([(bx - bw * 0.9, by - bh * 0.80, 2.0), (bx, by - bh * 0.66, 2.3), (bx + bw * 0.9, by - bh * 0.74, 2.0)], sc, smooth=5)
        P.wave = (2.2, P.t * 2 * PI)
        P.T([(bx + bw * 0.7, by - bh * 0.7, 1.8), (bx + bw * 1.4, by - bh * 0.4, 1.7), (bx + bw * 1.9, by - bh * 0.55, 1.5), (bx + bw * 2.4, by - bh * 0.35, 1.0)],
            sc, smooth=5)
        P.wave = None
    if not b.get("nohead"):
        with head_bone(P, A):
            prehead(P, L, M, A)
            hm = M[L.get("hc", "c1")]
            hp = A["pid"]["head"] = P.E(hx, hy, hr * 1.02, hr * 0.96, hm)
            if P.skin == "fur" and cute < 0.8:
                for s in (-1, 1):
                    P.E(hx + s * hr * 0.74, hy + hr * 0.40, hr * 0.34, hr * 0.30, hm, join=True, rot=0.4 * s, tuft=0.30, teeth=7, tphase=0.2)
            sn = b.get("sn", 0)
            if sn:
                snx, sny = hx - hr * (0.35 + 0.45 * turn), hy + hr * 0.32
                P.E(snx, sny, hr * (0.3 + 0.25 * sn), hr * 0.28, M[L.get("snc", L.get("hc", "c1"))], join=True)
                A["nose"] = (snx - hr * (0.18 + 0.20 * sn), sny - hr * 0.14)
                A["mouth_at"] = (snx + hr * 0.05, sny + hr * 0.08)
            if b.get("beak"):
                beak(P, L, M, A, hx - hr * 0.10, hy + hr * 0.10, hr, b["beak"], False)
            head_features(P, L, M, A)
    else:
        A["pid"]["head"] = A["pid"]["body"]
        prehead(P, L, M, A)
    if arm:
        _arm(P, M, L, A, "armL", bx - bw * 0.78, by - bh * 0.42, bx - bw * 1.15, by + bh * 0.18, 2.7 * arm, 2.2 * arm, am, bx - bw * 1.18,
             by + bh * 0.26, hand_r, hand_m, 0.0, glove)


def beak(P, L, M, A, hx, hy, hr, bk, hook):
    """Two-part beak; it opens when the mouth pose says so."""
    A["mouth"] = "none"
    bm = M[L.get("bkc", "c3")]
    op = 0.36 if P.pose.get("mouth") else 0.0
    ln = hr * (0.24 + 0.62 * bk)
    bx = hx - hr * 0.64
    if op:
        with P.bone("beak", bx, hy + hr * 0.20):
            P.G([(bx + hr * 0.1, hy + hr * 0.24), (bx - ln * 0.80, hy + hr * (0.30 + op)), (bx + hr * 0.02, hy + hr * 0.50)], bm, bias=-0.2, bulge=0.08)
            P.DG([(bx + hr * 0.1, hy + hr * 0.24), (bx - ln * 0.5, hy + hr * (0.28 + op * 0.6)), (bx + hr * 0.02, hy + hr * 0.36)], M["mouthin"], None)
    if hook:
        pid = P.G([(bx, hy - hr * 0.14), (bx - ln * 0.80, hy + hr * 0.02), (bx - ln * 1.04, hy + hr * 0.30), (bx - ln * 0.94, hy + hr * 0.52),
                   (bx - ln * 0.70, hy + hr * 0.32), (bx + hr * 0.08, hy + hr * 0.42)], bm, tilt=(-0.2, -0.3), bulge=0.05)
    else:
        pid = P.G([(bx, hy - hr * 0.06), (bx - ln, hy + hr * (0.24 - op * 0.3)), (bx + hr * 0.04, hy + hr * 0.46)], bm, tilt=(-0.2, -0.3), bulge=0.09)
    if not op:
        P.DL([(bx + hr * 0.06, hy + hr * 0.25), (bx - ln * 0.86, hy + hr * 0.25)], 0.12, None, {pid}, -0.9)
    P.DE(bx - ln * 0.22, hy + hr * 0.10, 0.34, 0.20, None, {pid}, tone=-1.2)


def plan_bird(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    cr = P.pose.get("crouch", 0.0)
    adult = cute < 0.45 and not b.get("round")
    bl = (27 if adult else 24) * b.get("bl", 1.0)
    bh = (15 if adult else 16) * b.get("bh", 1.0)
    ll = (7.5 if adult else 6.5) * b.get("ll", 1.0) * (1 - 0.8 * cr)
    hr = (6.9 if adult else 8.0) * b.get("hr", 1.0) * (1 + 0.32 * cute)
    br = 1 + 0.02 * P.pose.get("breath", 0.0)
    bx, by = 3.0, -(ll + bh * 0.5)
    if adult:
        hx, hy = bx - bl * 0.42, by - bh * 0.80 - hr * 0.55
    else:
        hx, hy = bx - bl * 0.36, by - bh * 0.62 - hr * 0.35
    nk = b.get("neck", 0.0)
    hx, hy = hx - nk * 2.5, hy - nk * 13
    A["adult"] = adult
    A.update(head=(hx, hy, hr), hp=(bx - bl * 0.22, by - bh * 0.15), turn=b.get("turn", 0.5), body=(bx, by, bl / 2, bh / 2),
             tail=(bx + bl * 0.40, by + bh * 0.05), back=[(bx - bl * 0.1, by - bh * 0.5), (bx + bl * 0.2, by - bh * 0.4)],
             wing=(bx + bl * 0.10, by - bh * 0.40), belly=(bx - bl * 0.2, by + bh * 0.1, bl * 0.3, bh * 0.38),
             mouth="none", ws=1.25 * b.get("ws", 1.0), wing_ox={1: -0.62, -1: 1.0})
    tm = M[L.get("tc", "c1")]
    tx, ty = A["tail"]
    tl = 12.5 * b.get("tl", 1.0)
    with P.bone("tail", tx, ty):
        for k, a in enumerate((-0.34, -0.12, 0.10, 0.30)):
            feather(P, tm if k % 2 == 0 or not L.get("wm") else M[L["wm"]], tx - 2.5, ty, tl * (1 - 0.07 * abs(k - 1)), a, width=0.30, bias=0.02 - 0.08 * k)
        if L.get("tail"):
            tail(P, L, M, A)
    spread = b.get("spread")
    if spread:
        wings(P, L, M, A, sides=(1,))
    L2 = dict(L, x=tuple(v for v in L.get("x", ()) if not v.startswith("wings_"))) if spread else L
    back(P, L2, M, A)
    lm = M[L.get("lc", "c3")]
    for k, x in enumerate((bx + 2.8, bx - 2.0)):
        bias = FAR if k == 0 else 0.0
        with P.bone("leg%d" % (2 - k if k else 0), x, by + bh * 0.3):
            P.T([(x, by + bh * 0.3, 1.35), (x + 0.5, -ll * 0.45, 0.85), (x - 0.4, -0.9, 0.8)], lm, smooth=4, bias=bias)
            for a in (2.86, 3.14, 0.25):
                P.C(x - 0.4, -0.75, x - 0.4 + math.cos(a) * (3.1 if a > 1 else 1.6), -0.45 + math.sin(a) * 0.9, 0.72, 0.42, lm, bias=bias, join=True)
    pid = A["pid"]["body"] = P.E(bx, by, bl / 2, bh / 2 * br, M["c1"], rot=-0.40 if adult else -0.32)
    if adult:
        with head_bone(P, A):
            if nk:
                y0, y1 = by - bh * 0.10, hy + hr * 0.3
                P.T([(bx - bl * 0.24, y0, bh * 0.36), (bx - bl * 0.44, y0 + (y1 - y0) * 0.28, bh * 0.25), (hx + hr * 0.95, y0 + (y1 - y0) * 0.66, hr * 0.60),
                     (hx + hr * 0.30, y1, hr * 0.62)], M["c1"], smooth=7, join=True)
            else:
                P.T([(bx - bl * 0.26, by - bh * 0.18, bh * 0.36), ((bx - bl * 0.26 + hx + hr * 0.25) / 2, (by - bh * 0.18 + hy + hr * 0.35) / 2, (bh * 0.36 + hr * 0.7) / 2),
                     (hx + hr * 0.25, hy + hr * 0.35, hr * 0.70)], M["c1"], smooth=4, join=True)
    pattern_body(P, L, M, A)
    if not spread:
        wm = M[L.get("wc", "c1")]
        w2 = M[L["wm"]] if L.get("wm") else wm
        wx, wy = bx - bl * 0.06, by - bh * 0.12
        with P.bone("wingL", wx, wy):
            for k in range(5):       # folded flight feathers
                f = k / 4.0
                feather(P, w2, wx + bl * (0.10 + 0.05 * k), wy + bh * (0.30 - 0.06 * k), bl * (0.44 + 0.06 * k), 0.62 - 0.10 * k, width=0.25, bias=-0.10 - 0.03 * k)
            P.E(bx + bl * 0.10, by - bh * 0.02, bl * 0.27, bh * 0.33, wm, rot=0.32, bias=-0.02)
            for k in range(3):
                feather(P, wm, wx + bl * (0.02 + 0.10 * k), wy + bh * (0.26 - 0.04 * k), bl * 0.26, 0.72 - 0.12 * k, width=0.46, bias=0.04)
    with head_bone(P, A):
        prehead(P, L, M, A)
        hp = A["pid"]["head"] = P.E(hx, hy, hr, hr * 0.95, M[L.get("hc", "c1")])
        beak(P, L, M, A, hx, hy, hr, b.get("beak", 0.6), b.get("hook"))
        head_features(P, L, M, A)
    if spread:
        wings(P, L, M, A, sides=(-1,))


def plan_serpent(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    th = b.get("th", 1.0)
    hr = 7.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    cr = P.pose.get("crouch", 0.0)
    rise = b.get("rise", 1.0) * (1 - 0.45 * cr)
    t = P.t * 2 * PI
    sw = lambda k: 1.1 * math.sin(t - k)
    ctrl = [(28, -2.4 + 1.2 * math.sin(t), 0.7 * th), (26, -2.2, 1.7 * th), (20, -4.2, 3.6 * th), (10, -5.5, 5.8 * th), (-1, -6, 6.6 * th),
            (-8 + sw(0) * 0.3, -13 * rise, 6.2 * th), (-9 + sw(0.5) * 0.7, -23 * rise, 5.4 * th), (-7 + sw(1.0), -30 * rise, 4.8 * th)]
    path = spline(ctrl, 8)
    hx, hy = -10.0 + sw(1.2), -33 * rise - hr * 0.2
    A.update(head=(hx, hy, hr), hp=(-7, -29 * rise), turn=b.get("turn", 0.55), body=(4, -8, 14, 6), tail=(26, -2),
             back=[(14, -10), (4, -12), (-6, -19 * rise)])
    back(P, L, M, A)
    pid = A["pid"]["body"] = P.T(path, M["c1"])
    n = len(path)
    if "underside" in A["pat"] or "belly" in A["pat"]:
        for i in range(10, n - 1):
            (x1, y1, r1), (x2, y2, _) = path[i], path[i + 1]
            dx, dy = x2 - x1, y2 - y1
            d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            if ny < 0 or (abs(ny) < 0.3 and nx > 0):
                nx, ny = -nx, -ny
            P.DE(x1 + nx * r1 * 0.55, y1 + ny * r1 * 0.55, r1 * 0.60, r1 * 0.60, M["c2"], {pid}, rag=0)
            if i % 3 == 0:
                P.DL([(x1 + nx * r1 * 0.16, y1 + ny * r1 * 0.16), (x1 + nx * r1 * 0.98, y1 + ny * r1 * 0.98)], 0.14, None, {pid}, -0.6)
    if "bands" in A["pat"] or "rings" in A["pat"]:
        for i in range(12, n - 6, 8):
            x1, y1, r1 = path[i]
            dx, dy = path[i + 1][0] - x1, path[i + 1][1] - y1
            P.DE(x1, y1, r1 * 0.40, r1 * 1.05, M[L.get("pm", "c3")], {pid}, rot=math.atan2(dy, dx), rag=0)
    if "fins" in L.get("x", ()):
        for i in range(14, n - 4, 7):
            x1, y1, r1 = path[i]
            pf = P.G([(x1 - 2.2, y1 - r1 * 0.75), (x1 + 1.8, y1 - r1 * 0.75 - 6.0), (x1 + 2.2, y1 - r1 * 0.75 - 2.4), (x1 + 2.8, y1 - r1 * 0.55)],
                     M[L.get("fc", "c2")], tilt=(-0.1, -0.2), bulge=0.05)
            P.DL([(x1 - 0.4, y1 - r1 * 0.7), (x1 + 1.3, y1 - r1 * 0.75 - 4.6)], 0.14, None, {pf}, -0.5)
    with head_bone(P, A):
        prehead(P, L, M, A)
        hm = M[L.get("hc", "c1")]
        hp = A["pid"]["head"] = P.E(hx, hy, hr * 1.12, hr * 0.92, hm)
        sn = b.get("sn", 0.6)
        if sn:
            snx, sny = hx - hr * (0.75 + 0.3 * sn), hy + hr * 0.25
            P.E(snx, sny, hr * (0.45 + 0.25 * sn), hr * 0.38, hm, join=True, puff=0.9)
            P.soft(hx - hr * 0.3, hy - hr * 0.48, hr * 0.5, hr * 0.16, 0.30, {hp})
            A["nose"] = (snx - hr * (0.34 + 0.2 * sn), sny - hr * 0.16)
            A["mouth_at"] = (snx + hr * 0.15, sny + hr * 0.12)
        head_features(P, L, M, A)


def plan_fish(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bl = 26 * b.get("bl", 1.0)
    bh = 18 * b.get("bh", 1.0)
    bx, by = 1.0, -24.0 * b.get("alt", 1.0)
    hr = bh * 0.52
    t = P.t * 2 * PI
    fl = 0.22 * math.sin(t * 2)
    A.update(head=(bx - bl * 0.22, by - bh * 0.05, hr), hp=(bx, by), turn=0.85, body=(bx, by, bl / 2, bh / 2), float=True,
             tail=(bx + bl * 0.42, by), back=[(bx - bl * 0.1, by - bh * 0.48), (bx + bl * 0.15, by - bh * 0.45)],
             eyes_at=[(bx - bl * 0.27, by - bh * 0.12)], mouth_at=(bx - bl * 0.42, by + bh * 0.10), mouth=L.get("mouth", "o"), blush=False)
    fm = M[L.get("fc", "c2")]
    tx = bx + bl * 0.40

    def fin(pts, rays, **kw):
        pid = P.G(pts, fm, tilt=(0.0, -0.2), bulge=0.06, **kw)
        for a, c in rays:
            P.DL([a, c], 0.14, None, {pid}, -0.5)
    for s in (-1, 1):
        y = by + s * bh * 0.55
        fin([(tx - 2, by + s * 2.4), (tx + bl * (0.36 + fl * 0.5), y), (tx + bl * (0.24 + fl), by + s * bh * 0.05), (tx - 2, by - s * 0.6)],
            [((tx, by + s), (tx + bl * (0.27 + fl * 0.6), by + s * bh * f)) for f in (0.12, 0.26, 0.40)])
    fin([(bx - bl * 0.18, by - bh * 0.42), (bx - bl * 0.02, by - bh * 0.98), (bx + bl * 0.10, by - bh * 0.80), (bx + bl * 0.20, by - bh * 0.84),
         (bx + bl * 0.28, by - bh * 0.4)], [((bx + bl * (f - 0.08), by - bh * 0.42), (bx + bl * f, by - bh * 0.78)) for f in (0.0, 0.09, 0.18)], bias=-0.1)
    back(P, L, M, A)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bl / 2, bh / 2, M["c1"])
    if "belly" in A["pat"] or "underside" in A["pat"]:
        P.DE(bx - bl * 0.05, by + bh * 0.35, bl * 0.42, bh * 0.25, M["c2"], {pid})
    if "stripes" in A["pat"]:
        for k in range(3):
            P.DE(bx - bl * 0.08 + k * bl * 0.18, by, bl * 0.045, bh * 0.6, M[L.get("pm", "c3")], {pid}, rot=0.1)
    if "spots" in A["pat"]:
        for (fx, fy) in ((0.05, -0.25), (0.25, 0.05), (-0.05, 0.15), (0.16, -0.06), (0.32, -0.16)):
            P.DE(bx + fx * bl, by + fy * bh, 1.2, 1.1, M[L.get("pm", "c3")], {pid})
    P.DC(bx - bl * 0.12, by - bh * 0.30, bx - bl * 0.12, by + bh * 0.24, 0.20, None, {pid}, tone=-0.7)      # gill
    with P.bone("wingL", bx - bl * 0.05, by + bh * 0.12):
        fin([(bx - bl * 0.05, by + bh * 0.06), (bx + bl * 0.20, by + bh * (0.22 + fl * 0.5)), (bx + bl * 0.16, by + bh * (0.40 + fl * 0.5)),
             (bx + bl * 0.00, by + bh * 0.34)], [((bx - bl * 0.02, by + bh * 0.18), (bx + bl * 0.15, by + bh * (f + fl * 0.4))) for f in (0.22, 0.32)])
    if "lure" in L.get("x", ()):
        P.T([(bx - bl * 0.25, by - bh * 0.45, 0.7), (bx - bl * 0.4, by - bh * 0.9, 0.7), (bx - bl * 0.6, by - bh * 0.7, 0.7)], M["dark"], smooth=5)
        P.E(bx - bl * 0.62, by - bh * 0.6, 2.2, 2.2, M["glowc3"])


def plan_blob(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 13 * b.get("bw", 1.0)
    bh = 11.5 * b.get("bh", 1.0)
    fl = L.get("float") or b.get("float")
    br = P.pose.get("breath", 0.0)
    bw *= 1 - 0.022 * br
    bh *= 1 + 0.030 * br
    by = -(bh * 0.95) - (14 if fl else 0)
    bx = 0.0
    A.update(head=(bx - 0.5, by - bh * 0.12, bh * 0.85), hp=(bx, by + bh), turn=b.get("turn", 0.15), body=(bx, by, bw, bh),
             tail=(bx + bw * 0.8, by + bh * 0.3), back=[(bx - bw * 0.35, by - bh * 0.85), (bx + bw * 0.1, by - bh * 0.95),
                                                       (bx + bw * 0.55, by - bh * 0.75)], float=bool(fl),
             wing=(bx + bw * 0.3, by - bh * 0.4), belly=(bx - 1, by + bh * 0.3, bw * 0.6, bh * 0.5))
    tail(P, L, M, A)
    back(P, L, M, A)
    if b.get("feet", 1) and not fl:
        for k, x in enumerate((bx + bw * 0.45, bx - bw * 0.45)):
            with P.bone("leg%d" % (2 * k), x, -4):
                P.E(x - 1, -2.0, 3.4, 2.2, M[L.get("lc", "c1")], bias=FAR if k == 0 else 0.0)
    prehead(P, L, M, A)
    x_ = L.get("x", ())
    if "gear" in x_:
        for k in range(9):
            a = k * TAU_ / 9 + 0.17 + 0.05 * math.sin(P.t * TAU_)
            cx_, cy_ = bx + math.cos(a) * bw * 1.02, by + math.sin(a) * bh * 1.02
            P.G([(cx_ + math.cos(a + d) * r, cy_ + math.sin(a + d) * r) for d, r in ((0.60, 3.0), (2.45, 3.2), (-2.45, 3.2), (-0.60, 3.0))], M["c1"], bias=-0.12)
    if "bell" in x_:
        sw = 1.6 * math.sin(P.t * TAU_)
        P.C(bx + sw * 0.4, by + bh * 0.7, bx + sw, by + bh * 1.25, 0.7, 0.7, M["c3"])
        P.E(bx + sw, by + bh * 1.32, 2.3, 2.3, M["c3"])
        P.T([(bx - 1.6, by - bh * 0.98, 0.7), (bx - 1.5, by - bh * 1.26, 0.7), (bx + 1.5, by - bh * 1.26, 0.7), (bx + 1.6, by - bh * 0.98, 0.7)], M["c3"], smooth=5)
        q = [(-0.42, -0.98), (0.42, -0.98), (0.74, -0.55), (0.82, 0.10), (0.98, 0.62), (1.10, 0.92), (0.0, 1.04), (-1.10, 0.92), (-0.98, 0.62), (-0.82, 0.10), (-0.74, -0.55)]
        pid = A["pid"]["body"] = A["pid"]["head"] = P.G(spline([(bx + a * bw, by + b_ * bh) for a, b_ in q], 5, closed=True), M["c1"], round_=1.0, tilt=(-0.1, -0.1))
        P.DG([(bx - bw * 1.2, by + bh * 0.60), (bx + bw * 1.2, by + bh * 0.60), (bx + bw * 1.2, by + bh * 1.2), (bx - bw * 1.2, by + bh * 1.2)], M["c3"], {pid})
        P.DL([(bx - bw, by + bh * 0.62), (bx, by + bh * 0.70), (bx + bw, by + bh * 0.62)], 0.16, None, {pid}, -0.8)
    else:
        pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bw, bh, M["c1"], puff=0.92)
    if P.skin in ("slime", "gloss"):
        P.soft(bx + bw * 0.25, by + bh * 0.55, bw * 0.6, bh * 0.38, 0.34, {pid})
        P.DE(bx - bw * 0.42, by - bh * 0.52, bw * 0.17, bh * 0.10, None, {pid}, rot=-0.6, tone=1.5, rag=0)
    pattern_body(P, L, M, A)
    if "drip" in L.get("x", ()):
        t = P.t * 2 * PI
        for k, (fx, ln) in enumerate(((-0.55, 3.5), (0.1, 5.0), (0.6, 3.0), (-0.2, 2.2))):
            e = ln * (0.8 + 0.25 * math.sin(t + k * 1.7))
            P.T([(bx + fx * bw, by + bh * 0.6, 1.9), (bx + fx * bw, by + bh * 0.6 + e * 0.6, 1.3), (bx + fx * bw, by + bh * 0.6 + e, 1.5)], M["c1"],
                smooth=4, join=True)
    if b.get("arms"):
        for k, side in enumerate((1, -1)):
            with P.bone("armR" if side > 0 else "armL", bx + side * bw * 0.8, by + bh * 0.1):
                P.E(bx + side * bw * 0.98, by + bh * 0.2, 2.8, 2.4, M["c1"], bias=FAR if side > 0 else 0.0)
    if "shell" in L.get("x", ()):
        sp = P.E(bx + bw * 0.25, by - bh * 0.3, bw * 0.75, bh * 0.8, M["c3"])
        P.DE(bx + bw * 0.25, by - bh * 0.3, bw * 0.45, bh * 0.5, M["c2"], {sp})
        P.DE(bx + bw * 0.25, by - bh * 0.3, bw * 0.2, bh * 0.22, M["c3"], {sp})
    head_features(P, L, M, A)


def _facets(P, pid, bx, by, bw, bh):
    """Chipped edges on a boulder body."""
    for (x0, y0, x1, y1, x2, y2, tn) in ((-0.9, -0.3, -0.45, -0.75, -0.35, -0.2, 0.30), (0.25, -0.85, 0.75, -0.45, 0.35, -0.3, -0.30),
                                         (-0.75, 0.25, -0.3, 0.05, -0.45, 0.7, -0.25), (0.45, 0.15, 0.9, 0.2, 0.55, 0.7, -0.40), (-0.1, -0.5, 0.2, -0.2, -0.2, -0.05, 0.22)):
        P.DG([(bx + x0 * bw, by + y0 * bh), (bx + x1 * bw, by + y1 * bh), (bx + x2 * bw, by + y2 * bh)], None, {pid}, tone=tn)


def plan_golem(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 14 * b.get("bw", 1.0)
    bh = 13 * b.get("bh", 1.0)
    cr = P.pose.get("crouch", 0.0)
    by = -8 * (1 - 0.5 * cr) - bh
    bx = 0.5
    head = b.get("head", 1)
    hr = 6.5 * b.get("hr", 1.0)
    hx, hy = bx - 1, by - bh * 0.75 - hr * 0.35
    if not head:
        hx, hy, hr = bx - 1, by - bh * 0.25, bw * 0.6
    br = P.pose.get("breath", 0.0)
    A.update(head=(hx, hy, hr), hp=(bx, by - bh * 0.6), turn=0.15, body=(bx, by, bw, bh), tail=(bx + bw, by + bh * 0.4),
             back=[(bx - bw * 0.6, by - bh * 0.8), (bx, by - bh * 1.0), (bx + bw * 0.6, by - bh * 0.8)],
             wing=(bx + bw * 0.3, by - bh * 0.6), belly=(bx - 1, by + bh * 0.25, bw * 0.55, bh * 0.55))
    tail(P, L, M, A)
    back(P, L, M, A)
    lm = M[L.get("lc", "c1")]
    rocky = P.skin in ("rock", "ice")
    with P.bone("leg0", bx + bw * 0.62, by + bh * 0.5):
        P.T([(bx + bw * 0.62, by + bh * 0.5, 4.3), (bx + bw * 0.6, -3.5, 4.0)], lm, bias=FAR)
        P.E(bx + bw * 0.56, -2.2, 4.9, 2.4, lm, join=True, bias=FAR)
    with P.bone("armR", bx + bw * 0.98, by - bh * 0.45 - br * 0.25):
        P.T([(bx + bw * 0.98, by - bh * 0.45, 4.6), (bx + bw * 1.25, by + bh * 0.55, 4.0)], M["c1"], bias=FAR)
        P.E(bx + bw * 1.28, by + bh * 0.78, 5.0, 4.6, M[L.get("gc", "c1")], bias=FAR)
    if head:
        with head_bone(P, A):
            prehead(P, L, M, A)
            A["pid"]["head"] = hp = P.E(hx, hy, hr * 1.05, hr, M[L.get("hc", "c1")])
            if rocky:
                P.G([(hx - hr * 1.02, hy - hr * 0.18), (hx - hr * 0.7, hy - hr * 0.52), (hx + hr * 0.6, hy - hr * 0.52), (hx + hr * 0.95, hy - hr * 0.16)],
                    M[L.get("hc", "c1")], bias=0.1, line=False, join=True, h=9)
    pid = P.E(bx, by, bw, bh * (1 + 0.012 * br), M["c1"], puff=0.9)
    P.E(bx - bw * 0.55, by - bh * 0.62, bw * 0.55, bh * 0.45, M["c1"], join=True)
    P.E(bx + bw * 0.55, by - bh * 0.62, bw * 0.55, bh * 0.45, M["c1"], join=True)
    A["pid"]["body"] = pid
    if rocky:
        _facets(P, pid, bx, by, bw, bh)
    if not head:
        A["pid"]["head"] = pid
        prehead(P, L, M, A)
    pattern_body(P, L, M, A)
    x = L.get("x", ())
    if "cracks" in x or "runes" in x:
        gm = M["glowc3"]
        if "cracks" in x:
            segs = (((-0.62, -0.42), (-0.42, -0.16), (-0.22, 0.06), (-0.36, 0.45), (-0.28, 0.66)), ((0.22, -0.55), (0.45, -0.12), (0.30, 0.10), (0.38, 0.42)),
                    ((-0.02, 0.10), (0.12, 0.34), (0.06, 0.62)), ((-0.22, 0.06), (0.02, 0.0), (0.12, -0.18)), ((0.45, -0.12), (0.70, 0.02)))
            if not head:
                segs = (((-0.80, -0.30), (-0.66, 0.04), (-0.78, 0.30)), ((0.45, -0.50), (0.62, -0.12), (0.52, 0.14), (0.66, 0.42)), ((-0.30, 0.42), (-0.12, 0.58), (-0.20, 0.82)),
                        ((-0.12, 0.58), (0.12, 0.50), (0.28, 0.66)), ((0.52, 0.14), (0.36, 0.24)))
            for seg in segs:
                for (a, c) in zip(seg, seg[1:]):
                    P.DC(bx + a[0] * bw, by + a[1] * bh, bx + c[0] * bw, by + c[1] * bh, 0.55, gm, {pid}, tone=0.2)
        else:
            for (a, c) in (((-0.55, -0.1), (-0.25, -0.1)), ((-0.4, -0.3), (-0.4, 0.15)), ((0.2, 0.0), (0.55, 0.0)), ((0.38, -0.25), (0.38, 0.25)),
                           ((-0.1, 0.35), (0.15, 0.35)), ((-0.62, 0.3), (-0.42, 0.5)), ((0.55, 0.42), (0.42, 0.55))):
                P.DC(bx + a[0] * bw, by + a[1] * bh, bx + c[0] * bw, by + c[1] * bh, 0.5, gm, {pid}, tone=0.2)
    if "rocks" in x:
        for (fx, fy, fr) in ((-0.5, 0.1, 0.18), (0.4, 0.3, 0.15), (0.1, -0.35, 0.14), (-0.2, 0.55, 0.12)):
            P.DE(bx + fx * bw, by + fy * bh, fr * bw, fr * bw * 0.8, M["c2"], {pid}, tone=-0.15)
    with P.bone("leg1", bx - bw * 0.6, by + bh * 0.5):
        P.T([(bx - bw * 0.6, by + bh * 0.5, 4.5), (bx - bw * 0.62, -3.5, 4.2)], lm)
        P.E(bx - bw * 0.70, -2.3, 5.2, 2.5, lm, join=True)
    with P.bone("armL", bx - bw * 0.98, by - bh * 0.45 - br * 0.25):
        P.T([(bx - bw * 0.98, by - bh * 0.45, 4.9), (bx - bw * 1.25, by + bh * 0.55, 4.2)], M["c1"])
        hand = P.E(bx - bw * 1.3, by + bh * 0.8, 5.4, 5.0, M[L.get("gc", "c1")])
        for k in (-0.45, 0.0, 0.42):
            P.DL([(bx - bw * 1.3 + k * 5.4, by + bh * 0.8 + 0.4), (bx - bw * 1.3 + k * 5.0, by + bh * 0.8 + 4.6)], 0.18, None, {hand}, -0.9)
    head_features(P, L, M, A)


def plan_wisp(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    r = 10.5 * b.get("r", 1.0)
    t = P.t * 2 * PI
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    A.update(head=(bx, by + r * 0.1, r * 0.95), hp=(bx, by), turn=0.1, body=(bx, by, r, r), float=True,
             tail=(bx + r * 0.4, by + r * 0.75), back=[(bx - r * 0.4, by - r * 0.85), (bx + r * 0.3, by - r * 0.9)], wing=(bx + r * 0.2, by - r * 0.2))
    m = M["c1"]
    tip = b.get("tip", 1.0)
    s = lambda k, a: a * r * math.sin(t - k)
    if tip:
        P.T([(bx - r * 0.2, by - r * 0.2, r * 0.85), (bx + r * 0.25 + s(0.4, 0.05), by - r * 1.05, r * 0.55 * tip),
             (bx + r * 0.75 + s(1.0, 0.12), by - r * 1.6 + s(0.5, 0.05), r * 0.28 * tip), (bx + r * 1.2 + s(1.7, 0.18), by - r * 1.75 + s(1.0, 0.08), r * 0.06)], m,
            smooth=6, bias=0.1)
    P.T([(bx, by + r * 0.4, r * 0.7), (bx + r * 0.6 + s(0.5, 0.05), by + r * 0.95, r * 0.4), (bx + r * 1.1 + s(1.2, 0.08), by + r * 0.85 + s(0.4, 0.08), r * 0.2),
         (bx + r * 1.35 + s(1.8, 0.12), by + r * 0.5 + s(1.2, 0.10), r * 0.06)], m, smooth=6, join=True, bias=0.05)
    back(P, L, M, A)
    prehead(P, L, M, A)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, r, r * 0.98, m, join=True, puff=0.85)
    P.DE(bx - r * 0.12, by + r * 0.08, r * 0.70, r * 0.66, M["c2"], {pid}, tone=-0.08)
    P.DE(bx - r * 0.16, by + r * 0.05, r * 0.56, r * 0.52, M["c2"], {pid}, tone=0.16)
    if b.get("arms"):
        for side in (1, -1):
            with P.bone("armR" if side > 0 else "armL", bx + side * r, by + r * 0.3):
                P.T([(bx + side * r * 1.05, by + r * 0.30, 1.7), (bx + side * r * 1.32, by + r * 0.40, 2.3)], m, smooth=3, bias=FAR if side > 0 else 0.1)
    head_features(P, L, M, A)


def plan_plant(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    kind = b.get("kind", "bulb")
    t = P.t * 2 * PI
    br = P.pose.get("breath", 0.0)
    if kind == "mushroom":
        sw, sh = 8.0 * b.get("bw", 1.0), 10.5 * b.get("bh", 1.0) * (1 + 0.02 * br)
        cw, ch = 17 * b.get("cw", 1.0), 10.5 * b.get("ch", 1.0)
        sx, sy = 0.0, -sh - 1
        A.update(head=(sx, sy + sh * 0.1, sh * 0.85), hp=(sx, sy + sh), turn=0.12, body=(sx, sy, sw, sh),
                 back=[(sx - cw * 0.4, sy - sh - ch * 0.6), (sx + cw * 0.3, sy - sh - ch * 0.7)], wing=(sx + 2, sy - 4), tail=(sx + sw, sy + 3))
        back(P, L, M, A)
        for k, x in enumerate((sx + sw * 0.5, sx - sw * 0.5)):
            with P.bone("leg%d" % (2 * k), x, -4):
                P.E(x - 1, -1.8, 3.0, 2.0, M["c2"], bias=FAR if k == 0 else 0.0)
        stem = A["pid"]["body"] = A["pid"]["head"] = P.E(sx, sy, sw, sh, M["c2"], puff=0.9)
        cy = sy - sh * 0.95
        with P.bone("head", sx, cy + ch * 0.4):
            under = P.E(sx + 0.5, cy + ch * 0.42, cw * 0.93, ch * 0.42, M["gill"], bias=-0.35)
            for i in range(-5, 6):
                P.DL([(sx + 0.5 + i * cw * 0.05, cy + ch * 0.30), (sx + 0.5 + i * cw * 0.165, cy + ch * 0.80)], 0.16, None, {under}, -0.5)
            cap = P.E(sx + 0.5, cy, cw, ch, M["c1"])
            P.DG([(sx - cw * 1.1, cy + ch * 0.52), (sx - cw * 0.5, cy + ch * 0.62), (sx + cw * 0.55, cy + ch * 0.62), (sx + cw * 1.2, cy + ch * 0.52),
                  (sx + cw * 1.2, cy + ch * 1.2), (sx - cw * 1.1, cy + ch * 1.2)], M["gill"], {cap}, tone=-0.1)
            for i in range(-6, 7):
                P.DL([(sx + 0.5 + i * cw * 0.10, cy + ch * 0.62), (sx + 0.5 + i * cw * 0.12, cy + ch * 1.0)], 0.15, None, {cap}, -0.45)
            if "spots" in A["pat"]:
                for (fx, fy, fr) in ((-0.45, -0.35, 0.18), (0.15, -0.55, 0.22), (0.55, -0.15, 0.15), (-0.1, -0.05, 0.12), (-0.72, 0.16, 0.10), (0.36, 0.18, 0.11)):
                    P.DE(sx + fx * cw, cy + fy * ch, fr * cw, fr * cw * 0.8, M[L.get("pm", "c3")], {cap}, tone=0.12)
        A["head"] = (sx, sy + sh * 0.25, sh * 0.8)
        head_features(P, L, M, A)
        return
    if kind == "cactus":
        bw, bh = 7.5 * b.get("bw", 1.0), 14 * b.get("bh", 1.0) * (1 + 0.012 * br)
        bx, by = 0.0, -bh - 1
        A.update(head=(bx, by - bh * 0.35, bw * 1.05), hp=(bx, by + bh), turn=0.1, body=(bx, by, bw, bh), tail=(bx + bw, by), back=[(bx, by - bh)], wing=(bx, by))
        for k, x in enumerate((bx + bw * 0.5, bx - bw * 0.5)):
            with P.bone("leg%d" % (2 * k), x, -4):
                P.E(x - 1, -1.8, 3.2, 2.0, M["c1"], bias=FAR if k == 0 else 0.0)

        def ribs(pid, x0, y0, x1, y1, w):
            for f in (-0.5, 0.0, 0.5):
                P.DL([(x0 + f * w, y0), (x1 + f * w, y1)], 0.20, None, {pid}, -0.45)
        with P.bone("armR", bx + bw * 0.8, by + 1):
            P.T([(bx + bw * 0.8, by + 1, 2.7), (bx + bw * 1.5, by + 0.6, 2.7), (bx + bw * 1.75, by - 2.5, 2.6), (bx + bw * 1.7, by - 6.5, 2.4)], M["c1"], smooth=5, bias=FAR)
        pid = A["pid"]["body"] = A["pid"]["head"] = P.T([(bx, by + bh * 0.85, bw), (bx, by - bh * 0.55, bw)], M["c1"])
        ribs(pid, bx, by - bh * 0.95, bx, by + bh, bw * 1.1)
        for k in range(9):
            for f in (-0.72, -0.24, 0.24, 0.72):
                x, y = P.px(bx + f * bw, by - bh * 0.8 + k * bh * 0.22 + (0.8 if abs(f) > 0.5 else 0))
                if not (abs(f) < 0.7 and k < 5):
                    c = P.sp.ink("spine", (250, 244, 214))
                    P.sp.iline([(x - 1.5, y - 1), (x + 1, y + 0.5)], 1.0, c)
        with P.bone("armL", bx - bw * 0.8, by + 3):
            P.T([(bx - bw * 0.8, by + 3, 2.7), (bx - bw * 1.5, by + 2.8, 2.7), (bx - bw * 1.85, by - 0.5, 2.6), (bx - bw * 1.8, by - 5.5, 2.4)], M["c1"], smooth=5)
        if "flower" in L.get("x", ()):
            for k in range(6):
                a = k * 2 * PI / 6 - PI / 2
                P.E(bx + 1 + math.cos(a) * 2.4, by - bh * 0.98 + math.sin(a) * 1.8, 1.9, 1.4, M["c3"], rot=a)
            P.E(bx + 1, by - bh * 0.98, 1.2, 1.1, M["gold"])
        L = dict(L, x=tuple(v for v in L.get("x", ()) if v != "flower"))
        A["L"] = L
        head_features(P, L, M, A)
        return
    bw, bh = 13 * b.get("bw", 1.0) * (1 - 0.015 * br), 12 * b.get("bh", 1.0) * (1 + 0.02 * br)
    bx, by = 0.0, -bh - 2.5
    A.update(head=(bx, by + bh * 0.05, bh * 0.9), hp=(bx, by + bh), turn=0.15, body=(bx, by, bw, bh), tail=(bx + bw * 0.8, by + bh * 0.3),
             back=[(bx - bw * 0.3, by - bh * 0.85), (bx + bw * 0.3, by - bh * 0.85)], wing=(bx, by - bh * 0.5))
    lm = M[L.get("lc", "c2")]
    for k, a in enumerate((-1.95, -1.2, -2.55, -0.62)):
        sw = 0.07 * math.sin(t + k * 1.3)
        leaf(P, lm, bx + math.cos(a) * bw * 0.4, by - bh * 0.68, 13 * b.get("leaf", 1.0) * (0.92 if k < 2 else 1.0), a + sw, width=0.38,
             bias=(-0.14 if k < 2 else 0.0) + (FAR * 0.4 if k == 3 else 0.0))
    back(P, L, M, A)
    for k, x in enumerate((bx + bw * 0.45, bx - bw * 0.45)):
        with P.bone("leg%d" % (2 * k), x, by + bh * 0.6):
            P.C(x, by + bh * 0.6, x - 1, -1.0, 1.8, 1.4, M["root"], bias=FAR if k == 0 else 0.0)
            P.E(x - 1.5, -1.3, 2.6, 1.4, M["root"], join=True, bias=FAR if k == 0 else 0.0)
    prehead(P, L, M, A)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bw, bh, M["c1"], puff=0.92)
    for f in (-0.55, 0.0, 0.55):
        P.DL([(bx + f * bw * 0.35, by - bh), (bx + f * bw * 1.05, by - bh * 0.35), (bx + f * bw * 1.15, by + bh * 0.25)], 0.16, None, {pid}, -0.28)
    pattern_body(P, L, M, A)
    if b.get("arms"):
        for side in (1, -1):
            with P.bone("armR" if side > 0 else "armL", bx + side * bw * 0.85, by + bh * 0.2):
                leaf(P, lm, bx + side * bw * 0.9, by + bh * 0.2, 7, 0.4 if side > 0 else PI - 0.4, width=0.45, bias=FAR if side > 0 else 0.0)
    head_features(P, L, M, A)


def plan_turtle(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    cr = P.pose.get("crouch", 0.0)
    sw = 15 * b.get("bw", 1.0)
    sh = 10.5 * b.get("bh", 1.0)
    hr = 6.5 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    bx, by = 3.0, -6.0 * (1 - 0.55 * cr) - sh * 0.5
    hx, hy = bx - sw * 0.92 + cr * sw * 0.18, by + sh * 0.05 - b.get("neck", 0.3) * 6 * (1 - cr)
    A.update(head=(hx, hy, hr), hp=(bx - sw * 0.6, by + sh * 0.15), turn=0.5, body=(bx, by - sh * 0.35, sw, sh),
             back=[(bx - sw * 0.45, by - sh * 0.85), (bx, by - sh * 1.0), (bx + sw * 0.45, by - sh * 0.85)],
             tail=(bx + sw * 0.95, by + sh * 0.3), wing=(bx, by - sh * 0.6))
    skin = M["sk"] if "sk" in L else M["c2"]
    if L.get("tail"):
        tail(P, L, M, A)
    else:
        with P.bone("tail", bx + sw * 0.9, by + sh * 0.4):
            spike(P, skin, bx + sw * 0.86, by + sh * 0.42, 6.5, 0.12, width=0.62, cone=False)

    def foot(n, x, r, bias):
        with P.bone("leg%d" % n, x, by + sh * 0.35):
            pid = P.T([(x, by + sh * 0.35, r), (x - 0.4, -2.2, r * 0.94)], skin, bias=bias)
            P.E(x - 1.2, -2.0, r * 1.22, 2.3, skin, join=True, bias=bias)
            for k in range(3):
                P.E(x - 1.2 - r * 0.95 + k * r * 0.62, -0.9, 0.85, 0.75, M["ivory"], bias=bias)
    foot(0, bx - sw * 0.45 + 2.5, 3.2, FAR)
    foot(1, bx + sw * 0.5 + 2.5, 3.2, FAR)
    P.E(bx, by + sh * 0.35, sw * 0.95, sh * 0.42, skin)
    back(P, L, M, A)
    shell = A["pid"]["body"] = P.E(bx, by - sh * 0.25, sw, sh, M["c1"], puff=0.95)
    if "plates" not in L.get("x", ()):
        plates_on(P, shell, bx, by - sh * 0.25, sw, sh, M["c1"])
    P.DE(bx, by + sh * 0.62, sw * 1.05, sh * 0.2, M[L.get("rim", "c3")], {shell}, rag=0)
    for i in range(-5, 6):
        P.DL([(bx + i * sw * 0.17, by + sh * 0.42), (bx + i * sw * 0.18, by + sh * 0.85)], 0.14, None, {shell}, -0.35)
    foot(2, bx - sw * 0.45, 3.4, 0.0)
    foot(3, bx + sw * 0.5, 3.4, 0.0)
    with head_bone(P, A):
        P.T([(bx - sw * 0.6, by + sh * 0.15, 3.7), ((bx - sw * 0.6 + hx + hr * 0.3) / 2, (by + sh * 0.15 + hy + hr * 0.3) / 2 + 0.3, 3.4), (hx + hr * 0.3, hy + hr * 0.3, 3.2)],
            skin, smooth=4)
        prehead(P, L, M, A)
        hm = M[L.get("hc", "sk" if "sk" in L else "c2")]
        A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr * 0.95, hm)
        P.E(hx - hr * 0.5, hy + hr * 0.28, hr * 0.55, hr * 0.44, hm, join=True)
        A["head_mat"] = hm
        A["nose"] = (hx - hr * 0.92, hy + hr * 0.12)
        head_features(P, L, M, A)


def plan_crab(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 13 * b.get("bw", 1.0)
    bh = 8.0 * b.get("bh", 1.0)
    t = P.t * 2 * PI
    walk = P.pose.get("walk", 0.0)
    cr = P.pose.get("crouch", 0.0)
    bx, by = 2.0, -7.0 * (1 - 0.5 * cr) - bh * 0.5
    eb = 0.35 * math.sin(t)
    A.update(head=(bx - 2, by - bh * 0.1, bh * 0.95), hp=(bx, by), turn=0.25, body=(bx, by, bw, bh),
             back=[(bx - bw * 0.4, by - bh * 0.85), (bx + bw * 0.1, by - bh), (bx + bw * 0.55, by - bh * 0.8)],
             tail=(bx + bw, by), wing=(bx + 2, by - bh), eyes_at=[(bx - bw * 0.45, by - bh * 1.55 + eb), (bx + bw * 0.05, by - bh * 1.6 - eb)],
             mouth_at=(bx - bw * 0.25, by + bh * 0.20), mouth=L.get("mouth", "smile"), blush=False, eye_h=4.4)
    m = M["c1"]

    def crab_leg(x0, dx, k, bias):
        s = walk * math.sin(t + k * 2.1)
        lift = max(0, walk * math.cos(t + k * 2.1)) * 1.6
        kx, ky = x0 + dx * 0.62, by - 2.5 - lift
        fx, fy = x0 + dx + s * 2.0, -0.7 - lift
        P.T([(x0, by + 1, 1.6), (kx, ky, 1.35)], m, bias=bias)
        P.T([(kx, ky, 1.3), ((kx + fx) / 2 + dx * 0.10, (ky + fy) / 2 - 0.8, 1.05), (fx, fy, 0.45)], m, smooth=4, bias=bias)
    if L.get("tail"):
        tail(P, L, M, A)
    for k in range(3):
        crab_leg(bx + bw * (0.1 + 0.28 * k), 6.5, k + 0.5, FAR)

    def claw(name, cx, cy, cs, rot, bias, ax, ay):
        cl = M[L.get("cl", "c1")]
        with P.bone(name, ax, ay):
            P.T([(ax, ay, 2.3), ((ax + cx) / 2, (ay + cy) / 2 + 0.8, 2.0), (cx + 1.5, cy + 1, 2.1)], m, smooth=4, bias=bias)
            op = 0.12 + 0.10 * math.sin(t * 2 + (0 if bias else 1))
            pid = P.E(cx, cy, 5.2 * cs, 4.1 * cs, cl, rot=rot, bias=bias)
            with P.bone("_", cx, cy):
                a = PI + rot + 0.42 + op
                P.G([(cx - 1.4 * cs, cy - 3.9 * cs), (cx - 5.2 * cs + math.cos(a) * 1.5, cy - 5.8 * cs - op * 6), (cx - 9.6 * cs, cy - 4.4 * cs - op * 8),
                     (cx - 6.0 * cs, cy - 2.6 * cs), (cx - 3.6 * cs, cy + 0.6 * cs)], cl, join=False, bias=bias, bulge=0.06)
                P.G([(cx - 2.8 * cs, cy + 0.8 * cs), (cx - 8.6 * cs, cy - 0.6 * cs + op * 4), (cx - 5.8 * cs, cy + 3.0 * cs), (cx - 1.8 * cs, cy + 3.8 * cs)], cl, bias=bias - 0.1,
                    bulge=0.06)
            P.DE(cx + 0.5 * cs, cy - 1.6 * cs, 1.9 * cs, 0.9 * cs, None, {pid}, rot=rot, tone=0.35)
    cs = b.get("claw", 1.0)
    claw("armR", bx - bw * 1.08, by - bh * 1.55, 0.72 * cs, -0.4, FAR, bx - bw * 0.5, by - bh * 0.4)
    back(P, L, M, A)
    for (ex, ey) in A["eyes_at"]:
        P.T([(ex + 1, by - bh * 0.5, 1.15), (ex, ey + 1.5, 1.0)], m)
        P.E(ex, ey, 2.7, 2.8, m)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bw, bh, m, puff=0.9)
    if "belly" in A["pat"]:
        P.DE(bx, by + bh * 0.55, bw * 0.75, bh * 0.4, M["c2"], {pid})
    for f in (-0.62, -0.2, 0.25, 0.66):
        P.DE(bx + f * bw, by - bh * (0.62 - abs(f) * 0.25), bw * 0.07, bh * 0.10, None, {pid}, tone=0.45)
    P.DL([(bx - bw * 0.95, by + bh * 0.18), (bx - bw * 0.2, by + bh * 0.02 - 1), (bx + bw * 0.95, by + bh * 0.10)], 0.14, None, {pid}, -0.4)
    for k in range(3):
        crab_leg(bx - bw * 0.15 + bw * 0.28 * k, -3.6, k, 0.0)
    claw("armL", bx - bw * 1.3, by - bh * 0.35, cs, -0.35, 0.0, bx - bw * 0.7, by + bh * 0.1)


def plan_frog(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    br = P.pose.get("breath", 0.0)
    bw = 13 * b.get("bw", 1.0) * (1 - 0.01 * br)
    bh = 9.5 * b.get("bh", 1.0) * (1 + 0.03 * br)
    bx, by = 2.0, -bh * 0.95
    er = 3.6 * b.get("er", 1.0) * (1 + 0.2 * cute)
    e1, e2 = (bx - bw * 0.55, by - bh * 0.85), (bx + bw * 0.1, by - bh * 0.95)
    A.update(head=(bx - bw * 0.25, by - bh * 0.2, bh * 0.9), hp=(bx, by + bh * 0.8), turn=0.3, body=(bx, by, bw, bh),
             back=[(bx - bw * 0.2, by - bh * 0.9), (bx + bw * 0.4, by - bh * 0.8)], tail=(bx + bw, by),
             wing=(bx + 2, by - bh * 0.6), eyes_at=[e1, e2], es=1.15, mouth_at=(bx - bw * 0.50, by + bh * 0.02), mouth=L.get("mouth", "wide"))
    m = M["c1"]
    with P.bone("leg1", bx + bw * 0.7, by + bh * 0.35):
        P.E(bx + bw * 0.7, by + bh * 0.35, 5.0, 4.4, m, bias=FAR)
    back(P, L, M, A)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bw, bh, m, puff=0.9)
    for (ex, ey) in (e2, e1):
        P.E(ex, ey, er, er, m, join=True)
    if "belly" in A["pat"] or "throat" in A["pat"]:
        puff = 1 + 0.10 * max(0, br)
        P.DE(bx - bw * 0.35, by + bh * 0.5, bw * 0.55 * puff, bh * 0.45 * puff, M["c2"], {pid})
    pattern_body(P, L, M, A)

    def webbed(x, y, s, bias=0.0):
        for a in (2.7, 3.05, 3.4):
            P.C(x, y, x + math.cos(a) * 3.4 * s, y + 0.25 + abs(math.sin(a)) * 0.6, 0.95 * s, 0.75 * s, m, join=True, bias=bias)
    with P.bone("leg3", bx + bw * 0.65, by + bh * 0.4):
        P.E(bx + bw * 0.55, by + bh * 0.4, 5.6, 4.7, m, rot=0.4)
        P.E(bx + bw * 0.25, -1.6, 4.2, 1.7, m, join=True)
        webbed(bx + bw * 0.05, -1.2, 1.1)
    with P.bone("leg2", bx - bw * 0.5, by + bh * 0.4):
        P.C(bx - bw * 0.5, by + bh * 0.4, bx - bw * 0.7, -1.4, 1.7, 1.4, m)
        webbed(bx - bw * 0.72, -1.1, 0.9)


def plan_dragon(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    cr = P.pose.get("crouch", 0.0)
    bw = 9.5 * b.get("bw", 1.0)
    bh = 12.5 * b.get("bh", 1.0)
    ll = 7.0 * b.get("ll", 1.0) * (1 - 0.7 * cr)
    hr = 7.6 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    neck = b.get("neck", 1.0)
    bx, by = 3.0, -(ll + bh * 0.9)
    hx, hy = bx - bw * 0.9 - 3 * neck, by - bh * 0.85 - hr * 0.9 - 5 * neck
    A.update(head=(hx, hy, hr), hp=(bx - bw * 0.6, by - bh * 0.5), turn=b.get("turn", 0.5), body=(bx, by, bw, bh), tail=(bx + bw * 0.6, by + bh * 0.55),
             back=[(bx + bw * 0.1, by - bh * 0.85), (bx + bw * 0.65, by - bh * 0.45)], wing=(bx + bw * 0.25, by - bh * 0.6),
             belly=(bx - bw * 0.35, by + bh * 0.15, bw * 0.55, bh * 0.75), ws=1.25 * b.get("ws", 1.0), bs=1.1)
    if not L.get("tail"):
        L = dict(L, tail="spade" if not cute > 0.5 else "thin")
    tail(P, L, M, A)
    back(P, L, M, A)
    m = M["c1"]
    lw = 3.4 * b.get("lw", 1.0)
    P.E(bx + bw * 0.55, by + bh * 0.45, bw * 0.45, bh * 0.38, m, bias=FAR)
    leg(P, M, L, A, bx + bw * 0.6, by + bh * 0.6, lw, m, bias=FAR, toe=-1.6)
    if b.get("arms", 1):
        with P.bone("armR", bx - bw * 0.4, by - bh * 0.35):
            P.C(bx - bw * 0.4, by - bh * 0.35, bx - bw * 0.2, by + bh * 0.15, 1.8, 1.6, m, bias=FAR)
    bp = A["pid"]["body"] = P.E(bx, by, bw, bh, m, rot=0.25)
    if "belly" in A["pat"]:
        ex, ey, erx, ery = A["belly"]
        P.DE(ex, ey, erx, ery, M["c2"], {bp}, rot=0.25, rag=0)
        for k in range(6):
            yy = ey - ery * 0.75 + k * ery * 0.30
            P.DL([(ex - erx, yy), (ex, yy + 0.7), (ex + erx, yy)], 0.15, None, {bp}, -0.5)
    P.E(bx - bw * 0.15, by + bh * 0.55, bw * 0.5, bh * 0.4, m, rot=0.2)
    leg(P, M, L, A, bx - bw * 0.25, by + bh * 0.7, lw * 1.05, m, toe=-1.6)
    with head_bone(P, A):
        P.T([(bx - bw * 0.65, by - bh * 0.55, bw * 0.50), ((bx - bw * 0.65 + hx + hr * 0.4) / 2 + 1, (by - bh * 0.55 + hy + hr * 0.4) / 2, bw * 0.40),
             (hx + hr * 0.4, hy + hr * 0.4, hr * 0.55)], m, smooth=5)
        prehead(P, L, M, A)
        hm = M[L.get("hc", "c1")]
        hp = A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr * 0.9, hm)
        sn = b.get("sn", 0.8)
        snx, sny = hx - hr * (0.75 + 0.25 * sn), hy + hr * 0.28
        P.E(snx, sny, hr * (0.5 + 0.25 * sn), hr * 0.42, hm, join=True, puff=0.9)
        A["nose"] = (snx - hr * (0.42 + 0.2 * sn), sny - hr * 0.2)
        A["mouth_at"] = (snx + hr * 0.1, sny + hr * 0.15)
        A.setdefault("mouth", "fang")
        head_features(P, L, M, A)
    if b.get("arms", 1):
        with P.bone("armL", bx - bw * 0.7, by - bh * 0.3):
            P.C(bx - bw * 0.7, by - bh * 0.3, bx - bw * 1.05, by + bh * 0.15, 1.9, 1.6, m)
            for k in range(3):
                spike(P, M["ivory"], bx - bw * 1.1 - 1 + k * 1.1, by + bh * 0.2 + 1.2, 2.4, 1.9, width=0.55)


def plan_mech(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    s = b.get("bs", 1.0)
    cr = P.pose.get("crouch", 0.0)
    br = P.pose.get("breath", 0.0)
    bw, bh = 16 * s * b.get("bw", 1.0), 13 * s * b.get("bh", 1.0)
    ll = 7 * b.get("ll", 1.0) * (1 - 0.5 * cr)
    bx, by = -bw / 2 + 1, -ll - bh
    hw, hh = 14 * s * b.get("hw", 1.0), 11 * s * b.get("hh", 1.0)
    hx, hy = bx + bw / 2 - hw / 2 - 1, by - hh + 1.5 - 0.3 * br
    A.update(head=(hx + hw / 2, hy + hh / 2, hh * 0.62), hp=(hx + hw / 2, by), turn=0.1, body=(bx + bw / 2, by + bh / 2, bw / 2, bh / 2),
             back=[(bx + bw * 0.3, by + 1), (bx + bw * 0.75, by + 1)], tail=(bx + bw, by + bh * 0.7),
             wing=(bx + bw * 0.6, by + bh * 0.3), eyes=L.get("eyes", "glow"), mouth=L.get("mouth", "none"))
    m = M["c1"]

    def rivets(pid, pts):
        for x, y in pts:
            P.DE(x, y, 0.42, 0.42, None, {pid}, tone=0.7, rag=0)
            P.DE(x + 0.3, y + 0.35, 0.36, 0.36, None, {pid}, tone=-0.7, rag=0)

    def limb(name, x0, y0, x1, y1, r, bx0, by0, bw0, bh0, bias, foot):
        with P.bone(name, x0, y0):
            P.C(x0, y0, x1, y1, r, r * 0.92, M["c2"], bias=bias)
            for f in (0.3, 0.6):
                P.DL([(x0 + (x1 - x0) * f - r, y0 + (y1 - y0) * f), (x0 + (x1 - x0) * f + r, y0 + (y1 - y0) * f)], 0.22, None, {P.sp.part}, -0.6)
            pid = P.B(bx0, by0, bw0, bh0, m, r=1.3, bias=bias)
            if foot:
                P.DL([(bx0 + 0.6, by0 + bh0 * 0.62), (bx0 + bw0 - 0.6, by0 + bh0 * 0.62)], 0.15, None, {pid}, -0.6)
            else:
                for k in (0.36, 0.68):
                    P.DL([(bx0 + bw0 * k, by0 + bh0 * 0.45), (bx0 + bw0 * k, by0 + bh0)], 0.16, None, {pid}, -0.8)
    tail(P, L, M, A)
    back(P, L, M, A)
    limb("leg0", bx + bw * 0.75, by + bh * 0.8, bx + bw * 0.75, -2.5, 2.6, bx + bw * 0.75 - 3.4, -4.2, 6.6, 4.2, FAR, True)
    limb("armR", bx + bw, by + 3, bx + bw + 3, by + bh * 0.8, 2.2, bx + bw + 0.5, by + bh * 0.75, 5.5, 5.0, FAR, False)
    pid = A["pid"]["body"] = P.B(bx, by, bw, bh, m, r=2.5)
    P.DL([(bx + 1.2, by + bh * 0.80), (bx + bw - 1.2, by + bh * 0.80)], 0.16, None, {pid}, -0.6)
    P.DE(bx + bw * 0.5, by + bh * 0.44, bw * 0.27, bh * 0.31, M["dark"], {pid}, rag=0)
    P.DE(bx + bw * 0.5, by + bh * 0.44, bw * 0.21, bh * 0.24, M["glowc3"], {pid}, tone=0.15 + 0.25 * math.sin(P.t * 2 * PI), rag=0)
    P.DE(bx + bw * 0.46, by + bh * 0.38, bw * 0.08, bh * 0.08, M["white"], {pid}, tone=0.6, rag=0)
    rivets(pid, [(bx + 1.6, by + 1.6), (bx + bw - 1.6, by + 1.6), (bx + 1.6, by + bh - 1.6), (bx + bw - 1.6, by + bh - 1.6)])
    limb("leg1", bx + bw * 0.25, by + bh * 0.8, bx + bw * 0.25, -2.5, 2.8, bx + bw * 0.25 - 4.0, -4.4, 7.2, 4.4, 0.0, True)
    with head_bone(P, A):
        prehead(P, L, M, A)
        hp = A["pid"]["head"] = P.B(hx, hy, hw, hh, M[L.get("hc", "c1")], r=3.0)
        P.DL([(hx + 1, hy + hh * 0.84), (hx + hw - 1, hy + hh * 0.84)], 0.15, None, {hp}, -0.6)
        rivets(hp, [(hx + 1.8, hy + 1.8), (hx + hw - 1.8, hy + 1.8)])
        if "visor" in L.get("x", ()) or b.get("visor", 1):
            P.B(hx + 1.6, hy + hh * 0.27, hw - 3.2, hh * 0.48, M["dark"], r=1.8)
            v = P.B(hx + 2.2, hy + hh * 0.32, hw - 4.4, hh * 0.38, M["visor"], r=1.4, line=False, bias=-0.35)
            P.DG([(hx + 3.2, hy + hh * 0.32), (hx + 5.4, hy + hh * 0.32), (hx + 3.8, hy + hh * 0.7), (hx + 2.2, hy + hh * 0.7)], None, {v}, tone=0.5)
        A["head"] = (hx + hw / 2, hy + hh * 0.48, hh * 0.55)
        head_features(P, L, M, A)
    limb("armL", bx, by + 3, bx - 3.5, by + bh * 0.8, 2.4, bx - 7, by + bh * 0.75, 6.0, 5.4, 0.0, False)


def plan_jelly(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    t = P.t * 2 * PI
    pu = math.sin(t)
    bw, bh = 13 * b.get("bw", 1.0) * (1 + 0.035 * pu), 11 * b.get("bh", 1.0) * (1 - 0.045 * pu)
    bx, by = 0.0, -31.0 * b.get("alt", 1.0)
    A.update(head=(bx, by + bh * 0.1, bh * 0.85), hp=(bx, by), turn=0.1, body=(bx, by, bw, bh), float=True,
             back=[(bx - bw * 0.3, by - bh * 0.9), (bx + bw * 0.3, by - bh * 0.9)], tail=(bx + bw, by), wing=(bx, by - bh * 0.3))
    tm = M[L.get("tc", "c2")]
    n = b.get("tentacles", 5)
    order = [k for k in range(n) if k % 2] + [k for k in range(n) if not k % 2]
    for k in order:
        x0 = bx - bw * 0.7 + k * (bw * 1.4 / (n - 1))
        far = k % 2 == 1
        pts = [(x0, by + bh * 0.4, 1.8)]
        for j in range(1, 6):
            pts.append((x0 + math.sin(j * 1.1 + k - t) * (0.8 + 0.42 * j), by + bh * 0.4 + j * 3.4 * b.get("tl", 1.0) * (1 - 0.05 * pu), 1.65 - j * 0.24))
        P.T(pts, tm, smooth=4, bias=FAR * 0.6 if far else 0.0)
    back(P, L, M, A)
    pid = A["pid"]["body"] = A["pid"]["head"] = P.E(bx, by, bw, bh, M["c1"], puff=0.85, bias=0.08)
    P.soft(bx + bw * 0.2, by + bh * 0.3, bw * 0.6, bh * 0.4, 0.26, {pid})
    q = [(bx - bw * 1.1, by + bh * 1.2)]
    for i in range(13):
        f = -1 + i / 6.0
        q.append((bx + f * bw, by + bh * (0.52 + (0.12 if i % 2 else 0.0))))
    q.append((bx + bw * 1.1, by + bh * 1.2))
    P.DG(q, M["c2"], {pid}, tone=0.05)
    for (fx, fy, r) in ((-0.5, -0.45, 1.7), (0.45, -0.3, 1.4), (0.0, -0.68, 1.2), (-0.72, -0.05, 1.0), (0.70, 0.05, 1.0)):
        P.DE(bx + fx * bw, by + fy * bh, r, r * 0.85, M["c3"], {pid}, rag=0)
    head_features(P, L, M, A)


def plan_worm(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    n = b.get("seg", 4)
    r = 5.2 * b.get("r", 1.0)
    hr = 6.8 * b.get("hr", 1.0) * (1 + 0.25 * cute)
    t = P.t * 2 * PI
    walk = 0.35 + 1.0 * P.pose.get("walk", 0.0)
    xs = [20 - i * (r * 1.45) + 0.5 * walk * math.cos(t - i * 1.1) for i in range(n)]
    lift = [max(0.0, math.sin(t - i * 1.1)) * 1.5 * walk for i in range(n)]
    hx, hy = xs[-1] - r * 1.4, -r - hr * 0.65 - b.get("lift", 1.0) * 3 * (1 - P.pose.get("crouch", 0)) - lift[-1] * 0.5
    A.update(head=(hx, hy, hr), hp=(xs[-1], -r), turn=0.3, body=((xs[0] + xs[-1]) / 2, -r, (xs[0] - xs[-1]) / 2 + r, r),
             back=[(x, -2 * r - lift[i] - 0.8) for i, x in enumerate(xs)][1::2], tail=(xs[0] + r, -r), wing=(xs[len(xs) // 2], -r * 2))
    back(P, L, M, A)
    for k, x in enumerate(xs):
        y = -r - math.sin(k * 1.2) * 0.8 - (k / max(1, n - 1)) * 1.5 - lift[k]
        if b.get("legs", 1):
            P.T([(x - 0.6, y + r * 0.7, 1.0), (x - 1, -0.7 - lift[k] * 0.6, 0.85)], M[L.get("lc", "dark")], bias=FAR)
            P.T([(x - 3.1, y + r * 0.7, 1.05), (x - 3.5, -0.7 - lift[k] * 0.6, 0.9)], M[L.get("lc", "dark")])
        cm = M["c1"] if not ("bands" in A["pat"] and k % 2) else M[L.get("pm", "c2")]
        pid = P.E(x, y, r * (1.0 + 0.04 * k), r * (1.0 + 0.04 * k), cm, puff=0.95)
        P.soft(x + r * 0.55, y, r * 0.35, r * 0.9, -0.25, {pid})
        if "spots" in A["pat"]:
            P.DE(x + r * 0.1, y - r * 0.4, r * 0.32, r * 0.28, M[L.get("pm", "c3")], {pid}, rag=0)
        if "belly" in A["pat"]:
            P.DE(x - r * 0.1, y + r * 0.7, r * 0.8, r * 0.38, M["c2"], {pid}, rag=0)
        if k == 0:
            A["pid"]["body"] = pid
    with head_bone(P, A):
        P.T([(xs[-1], -r - lift[-1], r * 0.85), (hx + hr * 0.3, hy + hr * 0.5, hr * 0.6)], M["c1"])
        prehead(P, L, M, A)
        A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr, M[L.get("hc", "c1")])
        head_features(P, L, M, A)


def plan_snail(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    sr = 11 * b.get("sr", 1.0)
    hr = 6.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    t = P.t * 2 * PI
    cr = P.pose.get("crouch", 0.0)
    hx, hy = -12.0 + 3 * cr, -12.0 - b.get("lift", 1.0) * 2 + 5 * cr
    A.update(head=(hx, hy, hr), hp=(-6, -4), turn=0.25, body=(-2, -4, 15, 4), tail=(14, -3), back=[(1, -14 - sr), (8, -10 - sr * 0.8)], wing=(4, -14))
    foot = M["ft"] if "ft" in L else M["c2"]
    w = P.pose.get("walk", 0.0)
    P.E(-1 + 0.6 * w * math.sin(t), -3.2, 15.5 + 0.9 * w * math.sin(t), 3.4, foot, puff=0.9)
    P.T([(8, -2.6, 3.0), (15, -1.9, 1.7), (18.5 + w * math.sin(t), -1.2, 0.8)], foot, smooth=4, join=True)
    with head_bone(P, A):
        for k, side in enumerate((1, -1)):
            bx_ = hx + side * hr * 0.35 + 1
            sw = 0.5 * math.sin(t + k * 1.4)
            P.T([(bx_, hy - hr * 0.6, 0.95), (bx_ + side * 1.3 + 0.5, hy - hr * 1.15, 0.8), (bx_ + side * 2.0 + 1 + sw, hy - hr * 1.65, 0.7)], foot, smooth=4,
                bias=FAR * 0.5 if side > 0 else 0)
            P.E(bx_ + side * 2.0 + 1 + sw, hy - hr * 1.75, 1.7, 1.7, M[L.get("ac", "c3")])
        P.T([(-6, -3, 4.5), ((-5 + hx) / 2 - 0.5, (hy - 1) / 2, 4.2), (hx + 1, hy + 2, 4.2)], foot, smooth=4)
        A["pid"]["head"] = P.E(hx, hy, hr, hr * 0.95, foot)
        A["head_mat"] = foot
    back(P, L, M, A)
    cx, cy = 4.0, -4 - sr * 0.95
    shell = A["pid"]["body"] = P.E(cx, cy, sr, sr, M["c1"])
    pts = []                     # the spiral
    for i in range(34):
        a = 0.6 + i * 0.36
        rr = sr * 0.90 * (1 - i / 36.0)
        pts.append((cx + sr * 0.02 + math.cos(a) * rr, cy + math.sin(a) * rr))
    for (a, c) in zip(pts, pts[1:]):
        P.DC(a[0], a[1], c[0], c[1], sr * 0.055, M["c2"], {shell}, tone=-0.15)
    for (a, c) in zip(pts, pts[1:]):
        P.DC(a[0] + sr * 0.05, a[1] + sr * 0.06, c[0] + sr * 0.05, c[1] + sr * 0.06, sr * 0.022, None, {shell}, tone=-0.55)
    if "moss" in L.get("x", ()):
        for k, (fx, fy, fr) in enumerate(((-0.5, -0.65, 0.35), (0.0, -0.86, 0.33), (0.45, -0.72, 0.30), (0.75, -0.35, 0.24))):
            P.E(cx + fx * sr, cy + fy * sr, fr * sr, fr * sr * 0.62, M["leaf"], tuft=0.22, teeth=10, tphase=k * 0.3, join=k > 0, rot=0.7 * fx)
        for fx, fy in ((-0.35, -0.95), (0.35, -0.98)):
            leaf(P, M["leaf"], cx + fx * sr, cy + fy * sr, 4.5, -1.3 + fx + 0.1 * math.sin(t), width=0.4)


def plan_moth(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    ws = 1.0 * b.get("ws", 1.0)
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    hr = 5.6 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    hx, hy = bx - 0.5, by - 7 - hr * 0.4
    A.update(head=(hx, hy, hr), hp=(bx, by - 4), turn=0.12, body=(bx, by, 5, 8), float=True, back=[(bx, by - 4)], tail=(bx + 1, by + 8), wing=(bx, by - 3))
    fw = M[L.get("wc", "c1")]
    hw = M[L.get("hw", L.get("wc", "c1"))]
    butterfly = b.get("butterfly", 0)
    for side in (1, -1):
        bias = FAR if side == 1 else 0.0
        sx = side
        with P.bone("wingR" if side == 1 else "wingL", bx, by - 1):
            q = [(bx + sx * 1, by - 0.5), (bx + sx * 7 * ws, by - 0.5 * ws), (bx + sx * 12.5 * ws, by + 2.5 * ws), (bx + sx * 11.4 * ws, by + 8.4 * ws)]
            if b.get("tails"):
                q += [(bx + sx * 10.2 * ws, by + 12 * ws), (bx + sx * 9.6 * ws, by + 18 * ws), (bx + sx * 8.0 * ws, by + 11.5 * ws)]
            q += [(bx + sx * 5 * ws, by + 10.6 * ws), (bx + sx * 1.2, by + 5)]
            pid2 = P.G(spline(q, 4, closed=True), hw, bias=bias - 0.08, tilt=(0.0, -0.1), round_=0.4)
            for f in (0.25, 0.6, 0.95):
                P.DL([(bx + sx * 1.5, by + 1), (bx + sx * (12 - 6 * f) * ws, by + (3 + 7 * f) * ws)], 0.16, None, {pid2}, -0.45)
            if "spots" in A["pat"] or "eyespots" in A["pat"] or L.get("eyespots"):
                P.DE(bx + sx * 7.6 * ws, by + 5 * ws, 2.1 * ws, 2.1 * ws, M["c3"], {pid2}, rag=0)
                P.DE(bx + sx * 7.6 * ws, by + 5 * ws, 1.1 * ws, 1.1 * ws, M["dark"], {pid2}, rag=0)
            if butterfly:
                q = [(bx, by - 3), (bx + sx * 8 * ws, by - 17 * ws), (bx + sx * 15 * ws, by - 18 * ws), (bx + sx * 18.6 * ws, by - 13 * ws), (bx + sx * 15 * ws, by - 5 * ws),
                     (bx + sx * 4, by + 1)]
            else:
                q = [(bx, by - 3), (bx + sx * 9 * ws, by - 14 * ws), (bx + sx * 16 * ws, by - 15 * ws), (bx + sx * 20 * ws, by - 11 * ws), (bx + sx * 15.5 * ws, by - 3.4 * ws),
                     (bx + sx * 4, by + 1)]
            pid = P.G(spline(q, 5, closed=True), fw, bias=bias, tilt=(0.0, -0.15), round_=0.4)
            for f in (0.0, 0.3, 0.6, 0.9):
                P.DL([(bx + sx * 1, by - 2), (bx + sx * (13 + 4 * f) * ws, by - (16 - 11 * f) * ws)], 0.18, None, {pid}, -0.45)
            ex, ey = bx + sx * 12 * ws, by - 9.6 * ws
            if "bands" in A["pat"]:
                P.DL([(bx + sx * 5 * ws, by - 1.0 * ws), (bx + sx * 9.6 * ws, by - 6 * ws), (bx + sx * 10.5 * ws, by - 15 * ws)], 1.2, M["c2"], {pid}, 0.0)
            if "tips" in A["pat"]:
                P.DE(bx + sx * 18.5 * ws, by - 12 * ws, 4.2 * ws, 5.6 * ws, M["c2"], {pid}, rag=0.1)
            if "eyespots" in A["pat"] or "eyespots" in L.get("x", ()) or L.get("eyespots"):
                P.DE(ex, ey, 3.2 * ws, 3.2 * ws, M["c3"], {pid}, rag=0)
                P.DE(ex, ey, 2.0 * ws, 2.0 * ws, M["dark"], {pid}, rag=0)
                P.DE(ex - 0.7 * ws, ey - 0.7 * ws, 0.7 * ws, 0.7 * ws, M["white"], {pid}, tone=0.5, rag=0)
    body = A["pid"]["body"] = P.T([(bx, by - 4, 3.6), (bx + 0.5, by + 3, 3.3), (bx + 1, by + 9, 1.9)], M[L.get("bc", "c2")], smooth=5)
    for k in range(4):
        P.DL([(bx - 3.4 + 0.3 * k, by + 1 + k * 2.2), (bx + 0.4 * k, by + 1.7 + k * 2.2), (bx + 4.2, by + 1 + k * 2.2)], 0.18, M["dark"] if ("rings" in A["pat"] or "bands" in A["pat"])
             else None, {body}, 0.0 if ("rings" in A["pat"] or "bands" in A["pat"]) else -0.5)
    P.E(bx - 0.2, by - 4.6, 4.4, 3.2, M[L.get("bc", "c2")], tuft=0.24, teeth=12)
    with head_bone(P, A):
        prehead(P, L, M, A)
        A["head_mat"] = M[L.get("hc", "c2")]
        t = P.t * 2 * PI
        for side in (-1, 1):
            bx_ = hx + side * hr * 0.4
            if b.get("feather_ant", 1):
                m = M[L.get("ac", "dark")]
                sw = 0.3 * math.sin(t + side)
                q = spline([(bx_, hy - hr * 0.7), (bx_ + side * 2.6, hy - hr * 1.35), (bx_ + side * 6.4 + sw, hy - hr * 1.62)], 5)
                P.T([(a, c, 0.55) for a, c in q], m)
                for i in range(1, len(q) - 1):
                    f = math.sin(PI * i / len(q))
                    for d in (-1, 1):
                        P.C(q[i][0], q[i][1], q[i][0] + side * 0.9, q[i][1] + d * 2.1 * f, 0.36, 0.28, m, join=True)
            else:
                P.T([(bx_, hy - hr * 0.7, 0.7), (bx_ + side * 1.5, hy - hr * 1.35, 0.6), (bx_ + side * 4, hy - hr * 1.7, 0.5)], M["dark"], smooth=4)
                P.E(bx_ + side * 4, hy - hr * 1.75, 1.2, 1.2, M[L.get("ac", "dark")])
        A["pid"]["head"] = P.E(hx, hy, hr * 1.02, hr * 0.95, M[L.get("hc", "c2")])
        head_features(P, L, M, A)


def _bug_leg(P, m, x0, y0, xk, yk, xf, k, bias, r=1.0):
    """Hip, knee, foot; steps when walking."""
    t = P.t * 2 * PI
    w = P.pose.get("walk", 0.0)
    s, c = w * math.sin(t + k * 2.2), max(0, w * math.cos(t + k * 2.2))
    j = 0.25 * math.sin(t + k)
    P.T([(x0, y0, r), (xk + s * 1.2, yk - c * 1.4 + j, r * 0.86)], m, bias=bias)
    P.T([(xk + s * 1.2, yk - c * 1.4 + j, r * 0.84), (xf + s * 2.4, -0.55 - c * 1.6, r * 0.42)], m, bias=bias)


def _spider(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    ab = 9.5 * b.get("ab", 1.0)
    cr = P.pose.get("crouch", 0.0)
    br = P.pose.get("breath", 0.0)
    ax, ay = 8.0, -(6 * (1 - 0.6 * cr) + ab * 0.85)
    cr_ = ab * 0.62 * (1 + 0.25 * cute)
    cx, cy = ax - ab * 1.15, ay + ab * 0.35
    A.update(head=(cx, cy, cr_), hp=(cx + cr_, cy), turn=0.25, body=(ax, ay, ab, ab * 0.85),
             back=[(ax - ab * 0.3, ay - ab * 0.8), (ax + ab * 0.3, ay - ab * 0.75)], tail=(ax + ab, ay),
             wing=(ax, ay - ab * 0.5), eyes=L.get("eyes", "round"), blush=False)
    lm = M[L.get("lc", "c1")]
    kn = b.get("knee", 1.0) * (1 - 0.4 * cr)
    for k in range(4):
        rx_ = cx + 1 + k * 1.2
        _bug_leg(P, lm, rx_, cy, rx_ + 4 + k * 2.5, cy - 7 * kn - (k % 2) * 1.5, rx_ + 7 + k * 3.2, k + 0.5, FAR, 1.05)
    back(P, L, M, A)
    pid = A["pid"]["body"] = P.E(ax, ay, ab * (1 + 0.015 * br), ab * 0.85, M[L.get("abc", "c1")], rot=-0.2)
    if "spots" in A["pat"] or "mark" in A["pat"]:
        for (fx, fy, r1, r2) in ((0.15, -0.2, 0.32, 0.26), (0.5, 0.1, 0.18, 0.15), (-0.25, -0.45, 0.13, 0.11), (0.62, -0.32, 0.12, 0.10)):
            P.DE(ax + fx * ab, ay + fy * ab, ab * r1, ab * r2, M[L.get("pm", "c2")], {pid})
    if "stripes" in A["pat"]:
        for k in range(3):
            P.DE(ax - ab * 0.2 + k * ab * 0.4, ay, ab * 0.1, ab * 0.8, M[L.get("pm", "c2")], {pid}, rot=-0.3)
    A["mouth"] = "none"
    for k in (3, 2, 1, 0):
        rx_ = cx + 2.4 + k * 1.3
        _bug_leg(P, lm, rx_, cy + 0.6, (cx - 8.6, cx - 3.4, cx + 6.0, cx + 11.0)[k], cy - (6.6, 9.4, 9.6, 7.6)[k] * kn, (cx - 12.5, cx - 6.8, cx + 7.6, cx + 15.0)[k], k, 0.0, 1.25)
    P.E(cx + 2.6, cy + 0.3, cr_ * 0.95, cr_ * 0.80, M[L.get("hc", "c1")])
    prehead(P, L, M, A)
    if b.get("fangs", 1):
        for k in (-1, 1):
            spike(P, M[L.get("fc", "c3")], cx - cr_ * 0.35 + k * 1.4, cy + cr_ * 0.72, cr_ * 0.66, PI / 2 + 0.2 * k, width=0.5, bend=-0.4 * k)
    A["pid"]["head"] = P.E(cx, cy, cr_ * 1.05, cr_ * 0.95, M[L.get("hc", "c1")])
    head_features(P, L, M, A)
    if b.get("extra_eyes", 1):
        hx, hy, hr = A["head"]
        K, R_ = P.sp.ink("eyeK", (20, 14, 32)), P.sp.ink("spidey", (236, 52, 70))
        for k in (-1, 1):
            for f, g, s in ((0.42, -0.66, 1.0), (0.14, -0.80, 0.8)):
                x, y = P.px(hx - hr * 0.1 + k * hr * f, hy + hr * g)
                P.sp.iell(x, y, 1.9 * s, 1.9 * s, K)
                P.sp.iell(x, y, 1.1 * s, 1.1 * s, R_)


def _mantis(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    hr = 5.2 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    t = P.t * 2 * PI
    ax, ay = 8.0, -11.0
    tx0, ty0, tx1, ty1 = -1.0, -9.5, -4.5 + 0.4 * math.sin(t), -22.0
    hx, hy = tx1 - 1.5, ty1 - hr * 0.6
    A.update(head=(hx, hy, hr), hp=(tx1, ty1), turn=0.2, body=(ax, ay, 10, 4.5), back=[(ax - 3, ay - 4), (ax + 4, ay - 4)],
             tail=(ax + 10, ay - 3), wing=(ax - 4, ay - 4), eyes=L.get("eyes", "round"),
             eyes_at=[(hx - hr * 0.62, hy - hr * 0.15), (hx + hr * 0.55, hy - hr * 0.2)], es=1.1, blush=False,
             mouth_at=(hx - hr * 0.1, hy + hr * 0.45), mouth=L.get("mouth", "tiny"))
    m = M["c1"]
    lm = M[L.get("lc", "c1")]
    for k, (x0, x1) in enumerate(((tx0 + 2, tx0 + 6), (ax - 2, ax + 3))):
        _bug_leg(P, lm, x0, ay + 2, x1, ay - 3, x1 + 2.5, k, FAR, 0.95)
    back(P, L, M, A)
    pid = A["pid"]["body"] = P.E(ax, ay, 10.5, 4.6, m, rot=-0.28)
    if "bands" in A["pat"] or "stripes" in A["pat"]:
        for k in range(4):
            P.DE(ax - 3 + k * 3.0, ay - 0.6 - k * 0.8, 0.5, 4.6, M[L.get("pm", "c2")], {pid}, rot=-0.3)
    if "folded" in L.get("x", ()):
        for k, (dy, ln) in enumerate(((0.6, 17), (-0.8, 18.5))):
            leaf(P, M[L.get("wc", "c2")], ax - 9, ay + 1.6 + dy, ln, -0.27 + 0.05 * k, width=0.15, bias=-0.05 * k)
    for k, (x0, x1) in enumerate(((tx0, tx0 - 4), (ax - 4, ax - 7))):
        _bug_leg(P, lm, x0, ay + 2, x1, ay - 3, x1 - 2, k + 0.5, 0.0, 1.05)
    P.T([(tx0, ty0, 2.8), ((tx0 + tx1) / 2 + 0.6, (ty0 + ty1) / 2, 2.4), (tx1, ty1, 2.2)], m, smooth=4)

    def scythe(name, sx, sy, ex, ey, ang, ln, r, bias):
        with P.bone(name, sx, sy):
            P.T([(sx, sy, r), (ex, ey, r * 0.9)], m, bias=bias)
            pid = spike(P, M[L.get("sc", "c3")], ex, ey, ln, ang, width=0.30, bend=0.5, bias=bias, tilt=(-0.4, -0.4))
            for f in (0.25, 0.42, 0.58):
                x, y = ex + math.cos(ang + 0.12) * ln * f, ey + math.sin(ang + 0.12) * ln * f
                P.DL([(x, y), (x + 0.8, y + 0.7)], 0.16, None, {pid}, -0.8)
    scythe("armR", tx1 + 1, ty1 + 4.5, tx1 + 6.6, ty1 + 4.0, -1.25, 11.5, 1.5, FAR)
    with head_bone(P, A):
        prehead(P, L, M, A)
        A["pid"]["head"] = P.G([(hx - hr * 1.15, hy - hr * 0.45), (hx, hy - hr * 0.62), (hx + hr * 1.1, hy - hr * 0.55), (hx + hr * 0.8, hy + hr * 0.1), (hx + hr * 0.3, hy + hr * 0.85),
                                (hx - hr * 0.35, hy + hr * 0.85), (hx - hr * 0.85, hy + hr * 0.15)], M[L.get("hc", "c1")], tilt=(0.0, -0.2), bulge=0.10)
        for k in (-1, 1):
            P.T([(hx + k * hr * 0.3, hy - hr * 0.5, 0.6), (hx + k * hr * 0.6 + 1, hy - hr * 1.4, 0.5), (hx + k * hr * 1.0 + 2.4 + 0.4 * math.sin(t + k), hy - hr * 2.0, 0.4)], M["dark"],
                smooth=5)
        head_features(P, L, M, A)
    scythe("armL", tx1 - 0.3, ty1 + 5.0, tx1 - 8.2, ty1 + 8.6, -1.92, 13.0, 1.65, 0.0)


def plan_bug(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    kind = b.get("kind", "beetle")
    if kind == "spider":
        return _spider(P, L, M, A)
    if kind == "mantis":
        return _mantis(P, L, M, A)
    cr = P.pose.get("crouch", 0.0)
    ab = 10.5 * b.get("ab", 1.0)
    hr = 6.0 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    ll = 4.8 * b.get("ll", 1.0) * (1 - 0.7 * cr)
    ax, ay = 6.5, -(ll + ab * 0.60)
    tx, ty = ax - ab * 0.86, ay + ab * 0.10
    tr = ab * 0.56
    hx, hy = tx - tr * 0.80 - hr * 0.50, ty - hr * 0.10 - b.get("lift", 0.0) * 4
    A.update(head=(hx, hy, hr), hp=(tx, ty), turn=0.3, body=(ax, ay, ab, ab * 0.80),
             back=[(ax - ab * 0.4, ay - ab * 0.70), (ax + ab * 0.2, ay - ab * 0.76)], tail=(ax + ab * 0.9, ay),
             wing=(ax - ab * 0.2, ay - ab * 0.5), eyes=L.get("eyes", "round"), eye_dy=-0.1)
    lm = M[L.get("lc", "dark")]
    kn = b.get("knee", 1.0) * (1 - 0.6 * cr)
    hips = (tx - 1.0, tx + 5.0, ax + ab * 0.42)
    for k, x0 in enumerate(hips):
        _bug_leg(P, lm, x0 + 2.0, ay + ab * 0.42, x0 + (-1.5, 4.5, 7.0)[k], ay + ab * 0.10 - 1.5 * kn, x0 + (-3.0, 6.0, 10.0)[k], k + 0.5, FAR, 1.15)
    if L.get("tail"):
        tail(P, L, M, A)
    back(P, L, M, A)
    P.E(ax + 0.4, ay + ab * 0.34, ab * 0.90, ab * 0.40, M["dark"])
    pid = A["pid"]["body"] = P.E(ax, ay, ab, ab * 0.80, M[L.get("abc", "c1")], rot=-0.08)
    if "stripes" in A["pat"] or "bands" in A["pat"]:
        for k in range(3):
            P.DE(ax - ab * 0.15 + k * ab * 0.38, ay, ab * 0.10, ab * 0.85, M[L.get("pm", "c2")], {pid}, rot=-0.2)
    if "spots" in A["pat"]:
        for (fx, fy) in ((-0.30, -0.42), (0.25, -0.50), (0.02, 0.02), (0.55, -0.05), (-0.55, 0.05), (0.32, 0.30)):
            P.DE(ax + fx * ab, ay + fy * ab, ab * 0.13, ab * 0.12, M[L.get("pm", "c2")], {pid}, rag=0)
    seam = spline([(ax - ab * 0.72, ay - ab * 0.46), (ax - ab * 0.10, ay - ab * 0.36), (ax + ab * 0.55, ay - ab * 0.02), (ax + ab * 0.95, ay + ab * 0.30)], 5)
    P.DL(seam, 0.26, None, {pid}, -0.9)
    P.DL([(x + 0.1, y - 0.55) for x, y in seam], 0.18, None, {pid}, 0.55)
    for f in (0.20, 0.42):               # grooves along the wing case
        P.DL([(x, y + ab * f) for x, y in seam[2:-3]], 0.14, None, {pid}, -0.35)
    P.E(tx, ty, tr, tr * 0.98, M["c1"])
    P.soft(tx - tr * 0.1, ty - tr * 0.5, tr * 0.5, tr * 0.2, 0.2, None)
    for k, x0 in enumerate(hips):
        _bug_leg(P, lm, x0, ay + ab * 0.50, x0 + (-4.0, 0.5, 5.0)[k], ay + ab * 0.30 - 1.0 * kn, x0 + (-6.4, 1.0, 8.0)[k], k, 0.0, 1.35)
    with head_bone(P, A):
        prehead(P, L, M, A)
        if b.get("horn"):
            hl = b["horn"]
            hm = M[L.get("horn_c", "c3")]
            q = [(hx + hr * 0.05, hy - hr * 0.45, hr * 0.52), (hx - hr * 0.55, hy - hr * (1.05 + 0.25 * hl), hr * 0.42), (hx - hr * (1.55 + 0.25 * hl), hy - hr * (1.40 + 0.50 * hl), hr * 0.28)]
            pid = P.T(q, hm, smooth=7)
            for s in (-1, 1):
                spike(P, hm, q[-1][0] + hr * 0.1, q[-1][1], hr * 1.05, PI + 0.70 + s * 0.62, width=0.46, join=True, bend=0.35 * s)
            for f in (0.35, 0.6):
                P.DE(q[0][0] + (q[2][0] - q[0][0]) * f - hr * 0.05, q[0][1] + (q[2][1] - q[0][1]) * f - hr * 0.12, hr * 0.07, hr * 0.42, None, {pid}, rot=0.75, tone=-0.5, rag=0)
        A["pid"]["head"] = P.E(hx, hy, hr, hr * 0.95, M[L.get("hc", "c1")])
        if b.get("mandibles", 0) or b.get("horn"):
            for k in (-1, 1):
                spike(P, M["dark"], hx - hr * 0.62, hy + hr * 0.62 + k * 0.7, hr * 0.62, PI + 0.5 * k, width=0.5, bend=-0.6 * k)
            A["mouth"] = "none"
        head_features(P, L, M, A)


def plan_flyer(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw, bh = 8 * b.get("bw", 1.0), 8.5 * b.get("bh", 1.0)
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    hr = 7.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    hx, hy = bx - 0.5, by - bh * 0.6 - hr * 0.45
    if b.get("headless"):
        hx, hy, hr = bx, by, bw * 0.95
    A.update(head=(hx, hy, hr), hp=(bx, by), turn=0.12, body=(bx, by, bw, bh), float=True, wing=(bx, by - bh * 0.25),
             back=[(bx, by - bh * 0.8)], tail=(bx + bw * 0.5, by + bh * 0.8), ws=1.3 * b.get("ws", 1.0))
    if "wings_bat" not in L.get("x", ()) and "wings_feather" not in L.get("x", ()):
        L = dict(L, x=tuple(L.get("x", ())) + ("wings_bat",))
    tail(P, L, M, A)
    back(P, L, M, A)
    for side in (1, -1):
        x = bx + side * bw * 0.35
        P.T([(x, by + bh * 0.6, 1.2), (bx + side * bw * 0.45, by + bh * 1.2, 0.9)], M["dark"], bias=FAR if side > 0 else 0.0)
        for a in (0.9, 1.57, 2.2):
            P.C(bx + side * bw * 0.45, by + bh * 1.22, bx + side * bw * 0.45 + math.cos(a) * 1.7, by + bh * 1.22 + math.sin(a) * 1.7, 0.5, 0.3, M["dark"], join=True)
    pid = A["pid"]["body"] = P.E(bx, by, bw, bh, M["c1"], puff=0.92, tuft=0.05 if P.skin == "fur" else 0, teeth=18)
    pattern_body(P, L, M, A)
    if P.skin == "fur":
        P.E(bx, by - bh * 0.42, bw * 0.72, bh * 0.36, M["c2" if "belly" in A["pat"] else "c1"], tuft=0.26, teeth=12)
    if b.get("headless"):
        A["pid"]["head"] = pid
        prehead(P, L, M, A)
    else:
        with head_bone(P, A):
            prehead(P, L, M, A)
            A["pid"]["head"] = P.E(hx, hy, hr * 1.04, hr * 0.96, M[L.get("hc", "c1")])
            A["nose"] = (hx - hr * 0.05, hy + hr * 0.26)
            head_features(P, L, M, A)


def plan_star(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    R = 14.0 * b.get("r", 1.0)
    ri = R * (0.58 if cute > 0.4 else 0.5)
    fl = L.get("float") or b.get("float")
    t = P.t * 2 * PI
    cx, cy = 0.0, -(R * 0.81 + 0.6) - (12 if fl else 0)
    ta = b.get("spin", -0.12) + 0.05 * math.sin(t)
    pts = []
    for k in range(10):
        a = -PI / 2 + k * PI / 5 + ta
        rr = (R * (1 + 0.03 * math.sin(t + k * 1.3))) if k % 2 == 0 else ri
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    A.update(head=(cx, cy + R * 0.06, R * 0.44), hp=(cx, cy), turn=0.0, body=(cx, cy, R * 0.6, R * 0.6), float=bool(fl),
             tail=(cx + R * 0.7, cy), back=[(cx - R * 0.3, cy - R * 0.6), (cx + R * 0.3, cy - R * 0.6)],
             wing=(cx + R * 0.3, cy - R * 0.4), mouth_at=(cx, cy + R * 0.3))
    back(P, L, M, A)
    q = []
    for k, (x, y) in enumerate(pts):         # rounded points
        if k % 2 == 0:
            dx, dy = x - cx, y - cy
            q += [(cx + dx * 0.92 - dy * 0.10, cy + dy * 0.92 + dx * 0.10), (x, y), (cx + dx * 0.92 + dy * 0.10, cy + dy * 0.92 - dx * 0.10)][::-1]
        else:
            q.append((x, y))
    pid = A["pid"]["body"] = A["pid"]["head"] = P.G(spline(q, 4, closed=True), M["c1"], tilt=(-0.10, -0.15), round_=0.8)
    P.DG([(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in pts], M["c2"], {pid}, bulge=0.05)
    for k in range(5):
        a = -PI / 2 + k * 2 * PI / 5 + ta
        for f, r in ((0.80, 0.95), (0.66, 0.7)):
            P.DE(cx + math.cos(a) * R * f, cy + math.sin(a) * R * f, r, r, M["c3"] if "spots" in A["pat"] else None, {pid},
                 tone=None if "spots" in A["pat"] else 0.35, rag=0)
    prehead(P, L, M, A)
    head_features(P, L, M, A)


def plan_doll(P, L, M, A):
    """A silent figure in a bell-shaped robe; head and hands float free."""
    t = P.t * TAU_
    br = P.pose.get("breath", 0.0)
    cx, cy = 0.0, -22.0
    hr = 8.4
    hx, hy = cx - 0.4, cy - 21.5 - 0.5 * math.sin(t - 0.8)
    A.update(head=(hx, hy, hr), hp=(cx, cy - 12), turn=0.12, body=(cx, cy, 11, 14), float=True, back=[(cx, cy - 10)], tail=(cx, cy + 10), wing=(cx + 1, cy - 9))
    m, c2, c3 = M["c1"], M["c2"], M["c3"]
    for k in range(3):                  # rings of silence
        a = t + k * 2.1
        P.T([(cx + math.cos(j * TAU_ / 20) * (17 + 2.0 * k), cy + 9 - k * 6.5 + math.sin(j * TAU_ / 20) * 3.4 + 0.5 * math.sin(a), 0.36) for j in range(11)], M["glowc3"], bias=-0.2, line=False)
    with P.bone("armR", cx + 9, cy - 6):
        P.E(cx + 15.5, cy - 3 + 0.8 * math.sin(t + 1), 2.7, 2.5, m, bias=FAR)
        for k in range(3):
            P.C(cx + 15.5, cy - 3 + 0.8 * math.sin(t + 1), cx + 16.6 + k * 0.5, cy + 0.6 + 0.8 * math.sin(t + 1) - k * 0.5, 0.8, 0.6, m, join=True, bias=FAR)
    sw = 0.8 * math.sin(t)
    q = [(cx - 3.0, cy - 13.5), (cx + 3.4, cy - 13.5), (cx + 7.2, cy - 5), (cx + 9.6 + sw * 0.4, cy + 4), (cx + 13.4 + sw, cy + 13), (cx + 8.0 + sw, cy + 12.0), (cx + 4.6 + sw, cy + 15.4),
         (cx + 0.2 + sw, cy + 12.8), (cx - 4.4 + sw, cy + 15.4), (cx - 8.2 + sw, cy + 12.0), (cx - 12.8 + sw, cy + 13), (cx - 9.2 + sw * 0.4, cy + 4), (cx - 6.8, cy - 5)]
    body = A["pid"]["body"] = P.G(spline(q, 4, closed=True), m, round_=1.0)
    for f in (-0.62, -0.22, 0.20, 0.60):
        P.DL([(cx + f * 4.6, cy - 7), (cx + f * 9.6 + sw * 0.5, cy + 4), (cx + f * 13.0 + sw, cy + 13)], 0.30, None, {body}, -0.42)
    P.DG([(cx - 16, cy + 8.0), (cx + 16, cy + 8.0), (cx + 16, cy + 9.8), (cx - 16, cy + 9.8)], c3, {body})
    P.E(cx, cy - 11.5, 5.8, 2.6, c2)
    P.E(cx, cy - 1.0, 3.0, 3.0, c3)                      # the mute sign: a struck-out note
    P.sp.iline([P.px(cx - 1.5, cy - 2.5), P.px(cx + 1.5, cy + 0.5)], 1.6, P.sp.ink("white", (255, 255, 255)))
    with P.bone("armL", cx - 9, cy - 6):
        yy = cy - 2 + 0.8 * math.sin(t + 2.4)
        P.E(cx - 15.0, yy, 2.9, 2.7, m)
        for k in range(3):
            P.C(cx - 15.0, yy, cx - 16.4 - k * 0.5, yy + 3.8 - k * 0.6, 0.85, 0.65, m, join=True)
    with head_bone(P, A):
        P.E(hx + 0.6, hy - 0.2, hr * 1.12, hr * 1.08, c3, bias=-0.15)          # hood
        P.G([(hx - 2.5, hy - hr * 0.98), (hx + 2.4, hy - hr * 1.62), (hx + 5.4, hy - hr * 0.76)], c3, join=True, bias=-0.15, bulge=0.1)
        A["pid"]["head"] = P.E(hx - 0.6, hy + 0.4, hr * 0.90, hr * 0.88, m)
        for s in (-1, 1):
            P.DE(hx - 0.8 + s * 3.3, hy + 3.6, 0.55, 1.5, c3, {A["pid"]["head"]}, rag=0)
        head_features(P, L, M, A)


PLANS = {
    "quad": plan_quad, "biped": plan_biped, "bird": plan_bird, "serpent": plan_serpent, "fish": plan_fish, "blob": plan_blob, "golem": plan_golem,
    "wisp": plan_wisp, "plant": plan_plant, "turtle": plan_turtle, "crab": plan_crab, "frog": plan_frog, "dragon": plan_dragon, "mech": plan_mech,
    "jelly": plan_jelly, "worm": plan_worm, "snail": plan_snail, "moth": plan_moth, "bug": plan_bug, "flyer": plan_flyer, "star": plan_star, "doll": plan_doll,
}
FLOATERS = {"fish", "wisp", "jelly", "moth", "flyer", "doll"}
