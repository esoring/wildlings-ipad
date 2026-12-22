"""Wildlings in high resolution, part 3: surfaces, colours and the animation library (build time only)."""
import colorsys
import math

import hd
from creature_hd import CH, CW, GX, GY, Painter, face, top
from creature_plans import FLOATERS, PLANS
from hd import OUTLINE, mix, shade

TAU = 2 * math.pi
sin, cos = math.sin, math.cos

# ---------------------------------------------------------------------------
# surfaces
SKIN = {"quad": "fur", "biped": "fur", "bird": "feather", "serpent": "scale", "fish": "scale", "blob": "slime", "golem": "rock", "wisp": "ghost",
        "plant": "leaf", "turtle": "skin", "crab": "chitin", "frog": "skin", "dragon": "scale", "mech": "metal", "jelly": "slime", "worm": "skin",
        "snail": "skin", "moth": "fur", "bug": "chitin", "flyer": "fur", "star": "skin", "doll": "gloss"}
SKIN_OF = {
    "Puddlet": "gloss", "Torrentail": "gloss", "Pupseal": "gloss", "Walrumble": "skin", "Sproutle": "gloss", "Thornback": "skin", "Snugpod": "leaf",
    "Bloomelle": "smooth", "Gargoling": "rock", "Gargrim": "rock", "Nuggit": "metal", "Cogling": "metal", "Chimlet": "metal", "Carillune": "metal",
    "Ferrox": "metal", "Grimstump": "bark", "Crystite": "ice", "Dunewyrm": "bigscale", "Gecklet": "scale", "Basilisun": "scale", "Salamini": "skin",
    "Salamagma": "skin", "Glacimaw": "ice", "Frostling": "ice", "Emperice": "feather", "Sphinkit": "skin", "Sphynxar": "skin", "Umbravex": "scale",
    "Masquire": "cloth", "Zephyrling": "smooth", "Skimmerix": "chitin", "Constellar": "gloss", "Lotusage": "smooth", "Cactling": "skin",
    "Saguardo": "skin", "Shroomp": "gloss", "Fungrim": "gloss", "Dillo": "bigscale", "Armordillo": "bigscale", "Elderoak": "bark", "Padshell": "gloss",
    "Lilytort": "gloss", "Squirmlet": "gloss", "Ampede": "chitin", "Smogre": "speck", "Budlet": "gloss", "Lotlet": "gloss", "Glimmlet": "ghost",
    "Puffume": "ghost", "Vernalope": "fur", "Solstallion": "gloss", "Equinoxen": "fur",
}
# surface of the second colour, where it differs from the body
SKIN2 = {"slime": "gloss", "ghost": "ghost", "rock": "rock", "metal": "metal", "bark": "bark", "leaf": "leaf", "scale": "smooth", "bigscale": "skin",
         "chitin": "chitin", "ice": "ice", "speck": "speck"}
SKIN3 = {"metal": "metal", "chitin": "chitin", "rock": "gloss"}


class Mats(dict):
    """Material table; a raw (r, g, b) colour used as a key becomes a material on demand."""

    def __init__(self, sp, surf, *a):
        super().__init__(*a)
        self.sp, self.surf = sp, surf

    def __missing__(self, key):
        if isinstance(key, (tuple, list)) and len(key) >= 3:
            m = self.sp.material(tuple(int(v) for v in key[:3]), surf=self.surf, name="raw%d" % len(self))
            self[tuple(key)] = m
            return m
        raise KeyError(key)


def materials(sp, L, skin, tint=None):
    f = tint or (lambda c, k: c)
    c1 = f(tuple(L["c1"]), 1)
    c2 = f(tuple(L.get("c2") or shade(tuple(L["c1"]), 1.3)), 2)
    c3 = f(tuple(L.get("c3") or (240, 200, 80)), 3)
    s2 = SKIN2.get(skin, skin)
    s3 = SKIN3.get(skin, "smooth")
    mat = sp.material
    M = Mats(sp, s2, {
        "c1": mat(c1, bool(L.get("glow1")), skin, "c1"), "c2": mat(c2, False, s2, "c2"), "c3": mat(c3, False, s3, "c3"),
        "dark": mat(mix(shade(c1, 0.42), (40, 30, 56), 0.5), False, "smooth", "dark"), "ivory": mat((238, 228, 204), False, "gloss", "ivory"),
        "white": mat((244, 244, 250), name="whitem"), "pink": mat(L.get("pink", (246, 152, 172)), name="pink"),
        "gold": mat((250, 206, 84), False, "metal", "gold"), "leaf": mat((104, 184, 76), False, "smooth", "leaf"),
        "leafd": mat((70, 130, 60), name="leafd"), "bark": mat((132, 94, 62), False, "bark", "bark"),
        "root": mat(L.get("root", (150, 110, 74)), name="root"), "gill": mat(shade(c2, 0.82), name="gill"),
        "cloud": mat((246, 248, 255), name="cloud"), "glass": mat(L.get("glass", (214, 236, 255)), False, "gloss", "glass"),
        "visor": mat(L.get("visor_c", (90, 230, 255)), True, name="visor"), "halo": mat((255, 236, 150), True, name="halo"),
        "glowc3": mat(c3, True, name="glowc3"), "mouthin": mat((150, 46, 66), name="mouthin"),
        "blush": mat(mix(c1, (255, 120, 140), 0.55), name="blush"),
        "fire": [mat(f(L.get("fire1", (246, 98, 40)), 4), True, name="fire0"), mat(f(L.get("fire2", (255, 168, 54)), 4), True, name="fire1"),
                 mat(f(L.get("fire3", (255, 236, 150)), 4), True, name="fire2")],
    })
    for k in ("sk", "ft", "ex1", "ex2"):
        if L.get(k):
            M[k] = mat(f(tuple(L[k]), 2), False, "skin", k)
    return M


# ---------------------------------------------------------------------------
# rare colours: the same drawing with other pigments
RARE = {}         # per species: hue turn, saturation factor, lightness factor


def rare_tint(num, look):
    turn, sat, lum = RARE.get(num) or ((0.36, 0.52, 0.64, 0.45, 0.22, 0.78)[num * 7 % 6], 1.0, 1.0)

    def f(c, k):
        h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in c[:3]))
        chroma = (max(c[:3]) - min(c[:3])) / 255.0
        if chroma < 0.16:              # greys, whites and blacks take on a real colour
            nh = (0.08 + num * 0.381) % 1.0
            s = 0.42 if l > 0.75 else 0.38
            l = min(l, 0.86)
            h = nh if k != 2 else (nh + 0.08) % 1.0
        else:
            h = (h + turn * (1.0 if k in (1, 3) else 0.82 if k == 2 else 0.9)) % 1.0
            if 0.14 < h < 0.24:        # muddy greens lean to gold or leaf
                h = 0.125 if h < 0.19 else 0.27
            s = min(1.0, s * sat)
        l = max(0.10, min(0.93, l * lum))
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return (int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5))
    return f


def rare_look(num, L):
    """Pattern colours given as raw values turn with the rest."""
    f = rare_tint(num, L)
    out = dict(L)
    for k in ("pm", "bc", "pc", "mc", "hc", "sfc", "cc", "wm", "wc", "mk"):
        v = L.get(k)
        if isinstance(v, tuple):
            out[k] = f(v, 2)
    return out, f


# ---------------------------------------------------------------------------
# drawing
def size_of(L):
    return 0.42 + 0.58 * L.get("size", 0.8)


def draw(name, L, pose, S=3.0, tint=None, dry=False):
    """One frame: (Canvas, anchors)."""
    plan = L.get("plan", "blob")
    size = L.get("size", 0.8)
    cute = L.get("cute")
    if cute is None:
        cute = max(0.0, min(1.0, (0.80 - size) / 0.24))
    floating = plan in FLOATERS or bool(L.get("float") or L.get("b", {}).get("float"))
    sp = hd.Canvas(CW, CH, S, floor=None if floating or pose.get("air") else GY + 0.7, dry=dry)
    P = Painter(sp, size_of(L), pose)
    P.skin = SKIN_OF.get(name) or SKIN[plan]
    M = materials(sp, L, P.skin, tint)
    pat = L.get("pat") or ()
    if isinstance(pat, str):
        pat = (pat,)
    A = {"cute": float(cute), "pid": {}, "pat": tuple(pat), "types": ()}
    with P.bone("root", 0.0, -24.0 if floating else 0.0):
        PLANS[plan](P, L, M, A)
        L = A.get("L", L)
        hx, hy, hr = A["head"]
        px, py = A.get("hp") or (hx + hr * 0.45, hy + hr * 0.75)
        with P.bone("head", px, py):
            face(sp, P, L, M, A)
            top(P, L, M, A, sp)
            A["head_px"] = P.px(hx, hy)
            A["mouth_px"] = A.get("mouth_px") or P.px(*(A.get("mouth_at") or (hx - hr * 0.8, hy + hr * 0.3)))
    A["float"] = floating or bool(A.get("float"))
    return sp, A


# ---------------------------------------------------------------------------
# animation library: every function returns the pose of frame i out of n
def _idle(i, n, kind):
    a = TAU * i / n
    s = sin(a)
    p = {"t": i / n, "breath": s, "wave": (0.8, a), "root": {"sy": 1 + 0.018 * s, "sx": 1 - 0.010 * s},
         "head": {"dy": -0.45 * sin(a - 0.6), "rot": 0.025 * sin(a - 0.9)}, "tail": {"rot": 0.10 * s},
         "armL": {"rot": 0.06 * sin(a - 0.4)}, "armR": {"rot": -0.06 * sin(a - 0.4)}, "wingL": {"rot": 0.05 * s}, "wingR": {"rot": -0.05 * s}}
    if i in (8, 9):
        p["ear1"] = {"rot": (0.16, -0.08)[i - 8]}
    if i in (2, 3):
        p["ear0"] = {"rot": (-0.12, 0.06)[i - 2]}
    if kind == "float":
        f = sin(2 * a)
        p["root"] = {"dy": -1.2 * s}
        p["wingL"] = {"rot": 0.35 * f, "sy": 1 - 0.10 * f}
        p["wingR"] = {"rot": -0.35 * f, "sy": 1 - 0.10 * f}
    elif kind == "blob":
        p["root"] = {"sy": 1 + 0.035 * s, "sx": 1 - 0.022 * s}
    elif kind == "spread":
        p["wingL"] = {"rot": 0.10 * s}
        p["wingR"] = {"rot": -0.10 * s}
    return p


def _attack(i, n, kind):
    rot, dx, sy, eyes, mouth = ((0.10, 1.5, 0.95, "angry", None), (0.15, 2.4, 0.90, "angry", None), (-0.10, -3.0, 1.06, "angry", "roar"),
                                (-0.20, -6.4, 1.02, "angry", "roar"), (-0.17, -6.0, 1.0, "angry", "roar"), (-0.08, -3.2, 1.0, "angry", None),
                                (-0.02, -1.0, 1.0, "angry", None), (0.0, 0.0, 1.0, None, None))[i]
    f = max(0.0, -rot / 0.20)
    b = max(0.0, rot / 0.15)
    p = {"t": i / n, "breath": 0.0, "wave": (1.6, TAU * i / n * 1.0), "eyes": eyes, "mouth": mouth, "attack": f,
         "root": {"rot": rot * (0.75 if kind != "float" else 1.2), "dx": dx, "sy": sy, "dy": -1.4 * f if kind != "blob" else -3.0 * f},
         "head": {"rot": -0.18 * f + 0.10 * b, "dx": -1.4 * f + 0.6 * b}, "tail": {"rot": 0.30 * f - 0.18 * b},
         "leg0": {"rot": 0.55 * f - 0.12 * b}, "leg2": {"rot": 0.50 * f - 0.15 * b}, "leg1": {"rot": -0.42 * f}, "leg3": {"rot": -0.40 * f},
         "armL": {"rot": 1.25 * f - 0.9 * b}, "armR": {"rot": 0.5 * f + 0.3 * b}, "ear0": {"rot": 0.25 * f}, "ear1": {"rot": 0.25 * f},
         "wingL": {"rot": 0.45 * b - 0.35 * f}, "wingR": {"rot": -0.45 * b + 0.35 * f}, "air": f > 0.3 and kind != "ground"}
    if kind == "biped":
        p["leg0"], p["leg1"] = {"rot": -0.35 * f}, {"rot": 0.45 * f}
    if kind == "crab":
        p["armL"] = {"rot": -0.35 * f + 0.25 * b, "dx": -2.0 * f}
        p["armR"] = {"rot": -0.45 * f + 0.25 * b, "dx": -1.5 * f}
    return p


def _special(i, n, kind):
    p = {"t": (i * 2 / n) % 1.0, "wave": (1.2, TAU * i / n * 2)}
    if i < 3:
        c = (i + 1) / 3.0
        p.update(eyes="closed", crouch=0.35 * c, breath=-0.8 * c, head={"rot": -0.14 * c, "dy": 1.4 * c, "dx": -0.4 * c},
                 root={"sy": 1 - 0.05 * c, "sx": 1 + 0.03 * c, "dy": 0.8 * c if kind == "float" else 0}, tail={"rot": -0.22 * c},
                 armL={"rot": -0.5 * c}, armR={"rot": 0.5 * c}, wingL={"rot": -0.30 * c}, wingR={"rot": 0.30 * c}, ear0={"rot": 0.2 * c}, ear1={"rot": 0.25 * c})
    elif i < 7:
        k = 0.35 * (-1) ** i
        p.update(eyes="angry", mouth="roar", breath=1.0, head={"rot": 0.10, "dy": -1.6, "dx": k}, root={"sy": 1.05, "sx": 0.98, "rot": 0.05, "dx": k * 0.6,
                 "dy": -1.5 if kind == "float" else 0}, tail={"rot": 0.26 + 0.05 * k}, armL={"rot": 1.15 + 0.1 * k}, armR={"rot": -1.15}, wingL={"rot": 0.42},
                 wingR={"rot": -0.42}, ear0={"rot": -0.12}, ear1={"rot": 0.12})
    else:
        p.update(eyes="half", breath=0.2, head={"dy": -0.4}, root={"sy": 1.01}, tail={"rot": 0.08}, armL={"rot": 0.3}, armR={"rot": -0.3})
    return p


def _hurt(i, n, kind):
    f = (1.0, 0.8, 0.4)[i]
    return {"t": 0.1 * i, "eyes": "hurt", "mouth": "open" if i < 2 else None, "breath": -0.5, "wave": (1.2, 2.0 + i),
            "root": {"rot": 0.13 * f, "dx": 2.4 * f, "sy": 1 - 0.04 * f}, "head": {"rot": 0.16 * f, "dx": 1.0 * f}, "tail": {"rot": -0.30 * f},
            "leg0": {"rot": -0.18 * f}, "leg2": {"rot": -0.22 * f}, "armL": {"rot": 0.9 * f}, "armR": {"rot": -0.9 * f},
            "wingL": {"rot": -0.3 * f}, "wingR": {"rot": 0.3 * f}, "ear0": {"rot": 0.35 * f}, "ear1": {"rot": 0.40 * f}}


def _sleep(i, n, kind):
    a = TAU * i / n
    s = sin(a)
    p = {"t": i / n * 1.0, "eyes": "closed", "breath": 1.4 * s, "crouch": 1.0, "wave": (0.25, a), "root": {"sy": 0.96 + 0.022 * s, "sx": 1.02 - 0.010 * s},
         "head": {"dy": 3.0 - 0.4 * s, "rot": -0.12, "dx": -0.6}, "tail": {"rot": 0.12}, "armL": {"rot": -0.10}, "armR": {"rot": 0.10},
         "wingL": {"rot": -0.12}, "wingR": {"rot": 0.12}, "ear0": {"rot": -0.22}, "ear1": {"rot": 0.30}}
    if kind == "float":
        p["root"] = {"dy": 7.0 - 0.7 * s, "rot": -0.05}
        p["head"] = {"dy": 1.0, "rot": -0.10}
        p["wingL"], p["wingR"] = {"rot": -0.45, "sy": 0.85}, {"rot": 0.45, "sy": 0.85}
    return p


def _happy(i, n, kind):
    a = TAU * i / n
    h = abs(sin(a))
    sq = 0.07 * (1 - h) ** 3
    p = {"t": (2 * i / n) % 1.0, "eyes": "happy", "mouth": "open", "breath": h, "wave": (1.8, 2 * a), "air": True,
         "root": {"dy": -5.0 * h * (0.75 if kind == "float" else 1), "sy": 1 - sq + 0.03 * h, "sx": 1 + sq * 0.9 - 0.02 * h, "rot": 0.035 * sin(a)},
         "head": {"dy": -0.6 * h, "rot": 0.05 * sin(a)}, "tail": {"rot": 0.30 * sin(2 * a)}, "armL": {"rot": 0.9 + 0.5 * h}, "armR": {"rot": -0.9 - 0.5 * h},
         "wingL": {"rot": 0.5 * sin(2 * a)}, "wingR": {"rot": -0.5 * sin(2 * a)}, "ear0": {"rot": -0.18 * h}, "ear1": {"rot": 0.18 * h}}
    for k in range(4):
        p["leg%d" % k] = {"rot": (0.22 if k in (0, 2) else -0.22) * h}
    return p


def _walk(i, n, kind):
    a = TAU * i / n
    s = sin(a)
    p = {"t": i / n, "breath": 0.3 * s, "wave": (1.0, a), "walk": 1.0, "root": {"dy": -0.7 * abs(s), "rot": 0.012 * sin(2 * a)},
         "head": {"dy": 0.35 * abs(s), "rot": 0.03 * sin(2 * a - 0.5)}, "tail": {"rot": 0.13 * s}, "armL": {"rot": -0.45 * s}, "armR": {"rot": 0.45 * s},
         "ear0": {"rot": 0.06 * sin(2 * a)}, "ear1": {"rot": -0.06 * sin(2 * a)}}
    for k in range(4):
        ph = a if k in (0, 3) else a + math.pi
        if kind == "biped":
            ph = a + math.pi * k
        p["leg%d" % k] = {"rot": 0.46 * sin(ph), "dy": -1.1 * max(0.0, cos(ph))}
    if kind == "float":
        f = sin(2 * a)
        p["root"] = {"dy": -1.0 * s, "rot": -0.05}
        p["wingL"], p["wingR"] = {"rot": 0.45 * f, "sy": 1 - 0.12 * f}, {"rot": -0.45 * f, "sy": 1 - 0.12 * f}
    elif kind == "blob":
        h = max(0.0, s)
        p["root"] = {"dy": -2.4 * h, "sy": 1 + 0.10 * s, "sx": 1 - 0.08 * s}
    elif kind == "spread":
        p["wingL"], p["wingR"] = {"rot": 0.12 * s}, {"rot": -0.12 * s}
    return p


ANIMS = {"idle": (_idle, 12, 9), "attack": (_attack, 8, 14), "special": (_special, 8, 11), "hurt": (_hurt, 3, 9), "sleep": (_sleep, 6, 4),
         "happy": (_happy, 8, 12), "walk": (_walk, 8, 12)}          # function, frames, frames per second
BLINK = {5: "half", 6: "closed", 7: "half"}


def kind_of(L):
    plan = L.get("plan", "blob")
    if plan in FLOATERS or L.get("float") or L.get("b", {}).get("float"):
        return "float"
    if plan in ("biped", "golem", "mech"):
        return "biped"
    if plan == "crab":
        return "crab"
    if plan in ("blob", "star") or plan == "plant":
        return "blob"
    if plan == "bird" and L.get("b", {}).get("spread"):
        return "spread"
    return "quad"


def frames(L):
    """[(animation, index, pose)] for one species, blink frames at the end."""
    k = kind_of(L)
    out = []
    for name, (fn, n, _) in ANIMS.items():
        for i in range(n):
            out.append((name, i, fn(i, n, k)))
    for i, e in BLINK.items():
        p = _idle(i, 12, k)
        p["eyes"] = e
        out.append(("blink", i, p))
    return out
