"""Paints the rooms behind the doors; part of tools/gen_caves.py (build time only)."""
import numpy as np

import furniture_hd as FU
import gen_caves as GC
import hd
import things_hd
import world_build as B
import world_paint as P
from wildlings.data.rooms import ROOMS
from world_terrain import CENTRE, WATER

A = 32
H = 64                      # height of the walls in pixels
PAPER = {     # wallpaper, wainscot
    "cream": ((246, 230, 196), (190, 140, 96)), "mint": ((200, 232, 214), (240, 246, 244)), "sand": ((238, 214, 168), (172, 122, 82)), "white": ((238, 242, 248), (186, 204, 222)),
    "green": ((190, 214, 160), (168, 118, 78)), "rose": ((246, 208, 206), (214, 150, 136)), "blue": ((182, 208, 238), (236, 242, 250)), "lilac": ((216, 202, 238), (158, 134, 188)),
    "gold": ((246, 222, 150), (150, 96, 80)), "night": ((92, 104, 160), (60, 66, 112)), "wine": ((190, 100, 104), (112, 66, 72)),
}
MASON = {"stone": (150, 152, 176), "brick": (186, 116, 96), "sandstone": (222, 180, 122), "metal": (134, 146, 170), "wood": (180, 126, 82), "bark": (134, 100, 72), "cloth": (236, 214, 168)}
FLOOR = {"wood": (198, 144, 94), "plank": (166, 120, 82), "tile": (222, 232, 240), "parquet": (210, 154, 98), "marble": (220, 224, 240), "stone": (150, 154, 176), "ice": (190, 218, 242),
         "hay": (222, 184, 104), "arena": (212, 172, 118), "sandstone": (216, 174, 120), "sand": (230, 196, 142), "tatami": (214, 206, 142), "moss": (128, 156, 92)}
RUG = {"red": (190, 70, 74), "blue": (76, 114, 190), "teal": (74, 164, 158), "green": (96, 150, 92), "lilac": (150, 120, 200), "violet": (128, 74, 156), "brown": (160, 110, 74), "wine": (140, 60, 80)}
DEEP = {k: v for k, v in FU.DEPTH.items()}


class RoomPainter(GC.CavePainter):
    def __init__(self, key):
        r = self.room = ROOMS[key]
        self.key = key
        w, h = r["size"]
        cw, ch = (w + 2 + 15) // 16 * 16, (h + 2 + 15) // 16 * 16
        ox, oy = self.o = ((cw - w) // 2, (ch - h) // 2)
        fl = np.zeros((ch, cw), bool)
        fl[oy:oy + h - 1, ox + 1:ox + w - 1] = True
        ex = ox + r["ex"]
        n = 2 if w >= 18 and w % 2 == 0 else 1                 # wide doors for halls
        ex -= n - 1
        fl[oy + h - 1, ex:ex + n] = True
        self.fl = fl
        solid = ~fl
        solid[oy:oy + 2] = True
        top = np.zeros((ch, cw), np.uint8)
        top[oy:oy + 2, ox + 1:ox + w - 1] = B.FACE
        kind = r["floor"]
        base = {"wood": 18, "plank": 18, "parquet": 18, "hay": 17, "sand": 16, "sandstone": 16, "arena": 16, "moss": 7, "tatami": 17}.get(kind, 14)
        mat = np.full((ch, cw), base, np.uint8)
        mat[~fl] = GC.VOID
        objs, texts = [], {}
        for it in r["f"]:
            k, x, y = it[:3]
            nm = k.split(":")[0]
            wd, dp = things_hd.SPEC[nm][0], FU.DEPTH.get(nm, 1)
            if (y + 1) * 16 < things_hd.SPEC[nm][1] - 6:
                print("too tall for its place:", key, k, y)
            objs.append([k, x + ox, y + oy, 4, None])
            solid[y + oy - dp + 1:y + oy + 1, x + ox:x + ox + wd] = True
            for j in range(dp):
                for i in range(wd):
                    texts["%d,%d" % (x + ox + i, y + oy - j)] = it[3] if len(it) > 3 else nm
        for it in r["wall"] if False else r["w"]:
            k, x = it[:2]
            nm = k.split(":")[0]
            objs.append([k, x + ox, oy + 1, 4, None])
            for i in range(things_hd.SPEC[nm][0]):
                texts["%d,%d" % (x + ox + i, oy + 1)] = it[2] if len(it) > 2 else nm
        for x, y, a, b in r.get("water", ()):
            s = np.s_[y + oy:y + oy + b, x + ox:x + ox + a]
            mat[s] = WATER
            solid[s] = True
        self.solid_, self.top, self.mat = solid, top, mat
        objs.sort(key=lambda o: (o[2], o[1]))
        self.head = dict(objects=objs, view=[ox, oy, w, h], exit=[ex, oy + h - 1, n], texts=texts)
        self.cave = {"theme": "room"}
        self.X0 = self.Y0 = 0
        self.h, self.wd = ch * A, cw * A
        self.win = (0, 0, cw, ch)
        self.C = P.Colours()
        P.make_materials(self.C)
        self.shadow = np.zeros((self.h, self.wd), bool)
        self.by, self.bx = np.arange(self.h)[:, None].astype(np.int32), np.arange(self.wd)[None, :].astype(np.int32)
        self.bayer = np.tile(P.BAYER, (self.h // 4, self.wd // 4))
        self.n8, self.n30 = self.noise(18, 1), self.noise(68, 2, 3)
        self.hash = (((self.bx * 73856093) ^ (self.by * 19349663)).astype(np.uint32) * np.uint32(2654435761) >> np.uint32(16)).astype(np.uint16) % 1000
        self.gm = np.full((self.h, self.wd), CENTRE, np.uint8)
        self.paint_room()
        self.apply_shadow()

    def five(self, name, c):
        r = hd.ramp(c)
        self.C.mat(name, 4, [[r[1], r[2], r[3], r[4], r[5], r[6]]] * 4)
        return self.C[name] * 16

    def paint_room(self):
        r = self.room
        (ox, oy), (w, h) = self.o, r["size"]
        C = self.C
        C.mat("void", 4, [[(12, 10, 22), (26, 22, 42), (66, 56, 84), (110, 96, 126)]] * 4)
        self.code = np.full((self.h, self.wd), C["void"] * 16, np.int32)
        fl = P.up(self.fl)
        bx, by = self.bx - (ox + 1) * A, self.by - oy * A
        s = self.floor_pattern(r["floor"], bx, by)
        self.code[fl] = (self.five("floor", FLOOR[r["floor"]]) + s)[fl]
        wallpx = fl & (by < H)
        self.wall_pattern(r["wall"], bx, by, wallpx, (w - 2) * A)
        fr = ~fl & P.ndi.binary_dilation(fl, np.ones((3, 3)), 7)
        self.code[fr] = C["void"] * 16 + 2
        self.code[~fl & P.ndi.binary_dilation(fl, np.ones((3, 3)), 1)] = C["void"] * 16 + 1
        ed = ~fl & P.ndi.binary_dilation(fl, np.ones((3, 3)), 3) & ~P.ndi.binary_dilation(fl, np.ones((3, 3)), 1)
        self.code[ed] = C["void"] * 16 + 3
        for i in range(1, 13):
            self.shadow |= self.shift(wallpx, i, 0) & fl & ~wallpx
        for i in range(1, 5):
            self.shadow |= self.shift(~fl, 0, i) & fl & ~wallpx
        for k, (x, y, a, b, c) in enumerate(r["rug"]):
            self.rug("rug%d" % k, x + ox, y + oy, a, b, RUG[c])
        if r.get("court"):
            self.court(*r["court"])
        t = self.mat == WATER
        if t.any():
            px = P.up(t)
            d = P.ndi.distance_transform_edt(px)
            st = self.five("rim", (236, 240, 248))
            ids = np.array([C["water0"], C["water1"], C["water2"]], np.int32) * 16
            code = ids[np.where(d > 40, 0, np.where(d > 22, 1, 2))]
            fo = C["foam"] * 16
            code = np.where(d <= 8, st + np.where(d <= 1, 1, np.where(d <= 3, 5, 4)), np.where(d <= 10, fo + 2, np.where(d <= 12, fo + 3, code)))
            self.code[px] = code[px]
        ex, ey, en = self.head["exit"]
        m = np.zeros_like(fl)
        m[ey * A - 18:ey * A + 14, ex * A + 1:(ex + en) * A - 1] = True
        k = self.five("mat", (150, 66, 70))
        z = np.where(self.rim(m, 2), 1, np.where(self.rim(m, 5), 5, np.where((self.by // 3) % 2 == 0, 2, 3)))
        self.code[m] = (k + z)[m]
        m = np.zeros_like(fl)
        m[ey * A + 14:ey * A + 32, ex * A:(ex + en) * A] = True
        g = self.five("light", (250, 236, 190))
        self.code[m] = (g + np.clip(4 - (self.by - ey * A - 14) // 4, 0, 4) + self.bx * 0)[m]

    def floor_pattern(self, kind, bx, by):
        n = self.n30 + self.bayer * 0.3
        if kind in ("wood", "plank"):
            q, f = by // 10, by % 10
            s = np.where(f == 0, 0, np.where(f == 1, 4, np.where((q * 37) % 5 == 1, 2, 3)))
            off = bx + (q * 61) % 137
            s = np.where((off % 137 < 1) & (f > 0), 0, np.where((off % 137 == 1) & (f > 0), 4, s))
            s = np.where((((bx + q * 29) // 17 + q * 5) % 5 == 0) & (f == 4 + q % 4), np.maximum(1, s - 1), s)
        elif kind == "parquet":
            u, v = bx // 32, by // 32
            f = np.where((u + v) % 2 == 0, by % 8, bx % 8)
            q = np.where((u + v) % 2 == 0, by // 8 + u * 3, bx // 8 + v * 5)
            s = np.where(f == 0, 1, np.where(f == 1, 4, np.where((q * 37) % 5 < 2, 2, 3)))
        elif kind in ("tile", "marble", "ice"):
            fx, fy = bx % 32, by % 32
            chk = (bx // 32 + by // 32) % 2
            s = np.where(chk, 4, 3) if kind != "marble" else np.where(chk, 4, 2)
            s = np.where((fx == 0) | (fy == 0), 1, np.where((fx == 1) | (fy == 1), np.minimum(5, s + 1), s))
            if kind == "marble":
                v = np.abs(np.sin((bx * 0.045 + by * 0.03 + self.n30 * 3.2)))
                s = np.where((v < 0.05) & (fx > 1) & (fy > 1), s - 1, s)
            if kind == "ice":
                s = np.where(((bx + by) % 64 < 3) | ((bx + by) % 64 == 6), 5, s)
        elif kind in ("stone", "sandstone"):
            q = self.blocks(40, 26, 4, 1, 0.8)
            s = np.array([1, 1, 3, 4, 5, 2])[np.clip(q, 0, 5)] if kind == "sandstone" else np.array([0, 0, 2, 3, 4, 1])[np.clip(q, 0, 5)]
        elif kind == "tatami":
            fx, fy = bx % 64, by % 32
            s = np.where((fy < 2) | (fy > 29), 0, np.where((fx < 1), 1, np.where(by % 3 == 0, 3, 4)))
        else:
            s = np.where(n > 0.30, 4, 3)
            s = np.where(self.hash < 30, np.maximum(1, s - 1), np.where(self.hash > 970, np.minimum(5, s + 1), s))
            if kind in ("hay", "moss"):
                ys, xs, r = self.scatter(9, 11, 5, 0.9)
                for k, tt in enumerate((["4...", ".444"], ["..1", ".1.", "1.."], ["5..", ".55"], ["22", "..2"], ["444"])):
                    self.stamp(s, ys[r % 5 == k], xs[r % 5 == k], P.tpl([t.replace("5", "4") for t in tt]))
        return np.asarray(s, np.int32)

    def wall_pattern(self, wall, bx, by, px, width):
        if wall in PAPER:
            up, low = self.five("paper", PAPER[wall][0]), self.five("panel", PAPER[wall][1])
            pat = np.where((bx // 10) % 2 == 0, 3, 4)
            pat = np.where(((bx % 20 == 5) & (by % 14 == 7)) | ((bx % 20 == 15) & (by % 14 == 0)), 5, pat)
            code = up + pat
            z = np.where(bx % 22 < 2, 1, np.where((bx % 22 < 4), 4, 3))
            z = np.where((by >= 47) & (by < 59) & (bx % 22 > 5) & (bx % 22 < 20), np.where((by == 47) | (bx % 22 == 6), 1, np.where((by == 58) | (bx % 22 == 19), 4, 2)), z)
            lo = by >= 42
            code = np.where(lo, low + z, code)
            code = np.where((by >= 40) & (by < 42), low + 5, np.where((by >= 42) & (by < 44), low + 1, code))
            code = np.where(by < 4, low + 5, np.where(by < 6, low + 3, np.where(by < 8, up + 2, code)))
            code = np.where(by >= 61, low + 0, code)
        else:
            m = self.five("mason", MASON[wall])
            if wall == "wood":
                q, f = by // 11, by % 11
                s = np.where(f == 0, 0, np.where(f == 1, 5, np.where((q * 37) % 5 == 1, 2, 3)))
                s = np.where((((bx + q * 29) // 21 + q * 3) % 4 == 0) & (f == 5), 1, s)
            elif wall == "bark":
                s = np.clip(np.rint(2.6 + np.sin(bx * 0.36 + self.n8 * 1.8) * 1.2 + self.n30), 0, 5)
            elif wall == "cloth":
                s = np.where((bx // 24) % 2 == 0, 4, 3) + np.where(bx % 24 < 2, -2, 0)
                s = np.where(by < 8, np.where((bx // 8) % 2 == 0, 5, 1), s)
            elif wall == "metal":
                s = np.where(bx % 48 < 2, 1, np.where(bx % 48 < 4, 5, 3))
                s = np.where(by % 30 == 6, 1, np.where(by % 30 == 7, 4, s))
                s = np.where((bx % 48 > 6) & (bx % 48 < 10) & (by % 30 > 9) & (by % 30 < 13), 5, s)
            else:
                q = self.blocks(26 if wall == "brick" else 38, 11 if wall == "brick" else 16, 9)
                s = np.array([0, 0, 3, 4, 5, 2])[np.clip(q, 0, 5)]
            s = np.where(by < 3, 5, np.where(by < 5, 2, s))
            s = np.where(by >= 58, np.maximum(0, s - 2), s)
            code = m + np.clip(s, 0, 5).astype(np.int32)
        dk = (bx < 3) | (bx >= width - 3)
        code = np.where(dk & (code % 16 > 0), code - 1, code)
        self.code[px] = code[px]

    def rug(self, name, x, y, w, h, c):
        m = np.zeros((self.h, self.wd), bool)
        m[y * A - 4:(y + h) * A + 0, x * A + 2:(x + w) * A - 2] = True
        k = self.five(name, c)
        g = self.five(name + "g", (240, 206, 130))
        gx, gy = (self.bx - x * A) % 24, (self.by - y * A) % 24
        d = np.abs(gx - 12) + np.abs(gy - 12)
        z = k + np.where(d < 3, 5, np.where(d < 6, 4, np.where((gx + gy) % 24 < 2, 2, 3)))
        z = np.where(self.rim(m, 2), k + 0, np.where(self.rim(m, 5), g + 4, np.where(self.rim(m, 7), k + 1, np.where(self.rim(m, 10), k + 4, z))))
        self.code[m] = z[m]

    def court(self, x, y, w, h):
        """Duelling field: white lines and a circle."""
        x, y = (x + self.o[0]) * A, (y + self.o[1]) * A
        w, h = w * A, h * A
        m = np.zeros((self.h, self.wd), bool)
        m[y:y + h, x:x + w] = True
        ln = self.rim(m, 4)
        cy, cx = y + h // 2, x + w // 2
        ln |= m & (np.abs(self.by - cy) < 2)
        r = np.hypot(self.bx - cx, self.by - cy)
        ln |= m & (np.abs(r - min(w, h) * 0.24) < 2)
        base = self.C["floor"] * 16
        self.code[ln] = base + 5
        k = m & ~ln & (r < min(w, h) * 0.24)
        self.code[k & (self.code // 16 == self.C["floor"])] = base + 4
