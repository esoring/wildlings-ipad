"""Second stage of the world builder: roads, towns, plants, cliffs, stairs and the walkable map."""
from collections import deque

import numpy as np
from scipy import ndimage as ndi

from wildlings.data import region as R
from world_terrain import (Land, noise, line_dist, inside, route, majority, W, H, XX, YY, SPRING, SUMMER, AUTUMN, SNOW,
                           DESERT, ASH, MARSH, CENTRE, BEACH, WATER, LAVA, ROCK)

ROAD, STONE, SLATE, BRICK, SANDSTONE, SOIL, PLANK, POOL = 12, 13, 14, 15, 16, 17, 18, 19
PAVE = {"lawn": ROAD, "stone": STONE, "slate": SLATE, "brick": BRICK, "sand": SANDSTONE}
# overlay codes
NONE, GRASS, FLOWER, TREE, STONES, FENCE, HEDGE, CROP, REEDS, FACE, STAIRS, BRIDGE, BUILD, PROP, PEAK, LILY, WALL, \
    GAP, BRAMBLE, BOULDER = range(20)
SOLID_TOP = {TREE, STONES, FENCE, HEDGE, CROP, REEDS, FACE, BUILD, PROP, PEAK, LILY, WALL, GAP, BRAMBLE, BOULDER}
# props a character can walk over
FLAT_PROPS = {"rail"}
PROP_W = {"fountain": 3, "stall": 3, "boat": 3, "container": 3, "pipes": 3, "billboard": 3, "conveyor": 3, "rail": 3,
          "ship": 8, "car": 2, "bench": 2, "barrels": 2, "logs": 2, "cart": 2, "clothesline": 3, "flowerbed": 2,
          "piano": 2, "fossil": 2, "bones": 2, "telescope": 2, "well": 2, "workbench": 2, "tent": 2, "banner": 1,
          "crane": 2, "machine": 2, "signpost": 1}
PROP_H = {"fountain": 2, "ship": 3}


class World(Land):
    def __init__(self):
        super().__init__()
        self.top = np.zeros((H, W), np.uint8)
        self.objs = []            # (kind, x, y, var) wild props and trees
        self.secrets = []         # (x, y, kind) centres of hidden places
        self.mat0 = self.mat.copy()
        self.volcano()
        self.roads()
        self.landmarks()
        self.towns()
        self.lone()
        self.cliffs()
        self.trees()
        self.plants()
        self.zones()
        self.connect()

    # ------------------------------------------------------------------
    def volcano(self):
        cone = (self.vd < 10.5) & self.land
        self.cone = cone
        ring = (self.vd < 24) & (self.vd >= 10.5) & self.land & (self.biome == ASH)
        n = noise(9, 201, 2)
        lava = ring & (n > 0.62) & (self.vd > 13)
        (vx, vy), _ = R.VOLCANO
        # two streams running down to the east and the south
        for pts in ([(vx + 6, vy + 3), (vx + 13, vy + 8), (vx + 16, vy + 15), (vx + 23, vy + 18)],
                    [(vx - 4, vy + 8), (vx - 6, vy + 15), (vx - 2, vy + 21)]):
            d, _ = line_dist([(x, y, 1) for x, y in pts])
            lava |= (d < 1.5 + noise(5, 203) * 0.6) & self.land & (self.vd > 8)
        self.lava = lava
        self.mat[lava] = LAVA
        self.peak |= cone

    def roads(self):
        """Dirt roads along the way points; they cut through woods and terraces and bridge rivers."""
        self.road = np.zeros((H, W), bool)
        self.bridge = np.zeros((H, W), bool)
        wob = noise(7, 210, 2)
        for name, hw, pts in R.ROADS:
            q = [R.P(x, y) + (hw * 0.72,) for x, y in pts]
            d, w = line_dist(q)
            m = d + wob * 0.35 < w
            self.road |= m
            clear = d < w + 2.2
            self.wood &= ~(d < w + 0.9)
            self.peak &= ~(clear & (name != "ember"))
            if name not in ("cantor", "sunstage", "harvest"):
                lower = clear & (self.hgt > 1)
                self.hgt[lower] = 1
        self.road &= self.land
        self.bridge = self.road & self.fresh & ~self.flat
        r = self.road & ~self.flat & ~self.bridge
        self.mat[r & (self.mat != WATER)] = ROAD
        self.mat[self.road & (self.mat == LAVA)] = ROAD
        self.top[self.bridge] = BRIDGE

    def landmarks(self):
        cx, cy = R.SUNSTAGE
        d = np.hypot((XX - cx), (YY - cy) * 1.35)
        m = d < 8.5
        self.hgt[d < 11] = 1
        self.wood &= ~(d < 11)
        self.mat[m & (YY > cy - 7) & (self.mat != WATER)] = SANDSTONE
        self.sunstage = d
        cx, cy = R.HARVEST
        d = np.hypot((XX - cx), (YY - cy) * 1.2)
        self.wood &= ~(d < 8)
        self.hgt[d < 8.5] = 2
        self.harvest = d
        self.mat[(d < 2.2)] = STONE
        for i in range(8):
            a = np.pi * 2 * i / 8 + 0.2
            x, y = int(round(cx + np.cos(a) * 5.4)), int(round(cy + np.sin(a) * 4.2))
            if i != 2:
                self.put_obj("menhir", x, y, i % 3)

    def put_obj(self, kind, x, y, var=0, solid=True):
        self.objs.append((kind, int(x), int(y), int(var)))
        if solid:
            self.top[y, x] = PROP

    # ------------------------------------------------------------------
    def towns(self):
        self.street = np.zeros((H, W), bool)
        self.doors = {}
        for key, p in R.PLACES.items():
            ox, oy = p["o"]
            pave = PAVE[p["pave"]]
            w, h = p["size"]

            def rect(x, y, rw, rh):
                return slice(max(0, oy + y), min(H, oy + y + rh)), slice(max(0, ox + x), min(W, ox + x + rw))
            box = rect(0, 0, w, h)
            fl = self.flat[box]
            self.wood[box] &= ~fl
            self.peak[box] &= ~fl
            self.hgt[box] = np.where(fl & ~self.sea[box], 1, self.hgt[box])
            for r in p.get("water", []) + p.get("pond", []):
                s = rect(*r)
                self.mat[s] = WATER
                self.fresh[s] = True
                self.top[s] = NONE
            for r in p.get("spring", []):
                self.mat[rect(*r)] = POOL
            for r in p["streets"]:
                s = rect(*r)
                ok = self.land[s] & (self.mat[s] != POOL)
                self.mat[s] = np.where(ok, pave, self.mat[s])
                self.street[s] |= ok
                self.fresh[s] &= ~ok
                self.top[s] = np.where(ok, NONE, self.top[s])
            for r in p.get("soil", []):
                self.mat[rect(*r)] = SOIL
                self.top[rect(*r)] = CROP
            for r in p.get("flowers", []):
                s = rect(*r)
                self.top[s] = np.where((self.mat[s] != pave) & (self.mat[s] != WATER), FLOWER, self.top[s])
            for r in p.get("dock", []):
                s = rect(*r)
                self.mat[s] = np.where(np.isin(self.mat[s], (WATER,)), WATER, self.mat[s])
                self.top[s] = BRIDGE
            for (fx, fy, fw, fh, gaps) in p.get("fence", []):
                for xx in range(fx, fx + fw):
                    for yy in range(fy, fy + fh):
                        if (xx in (fx, fx + fw - 1) or yy in (fy, fy + fh - 1)) and (xx, yy) not in gaps:
                            if self.top[oy + yy, ox + xx] == NONE and self.mat[oy + yy, ox + xx] != pave:
                                self.top[oy + yy, ox + xx] = FENCE
            for r in p.get("wall", []):
                self.top[rect(*r)] = WALL
            for x, y, kind, bid, st in p["b"]:
                bw, bh = R.SIZES[kind]
                self.top[rect(x, y, bw, bh)] = BUILD
                self.place_door(key, ox, oy, x, y, kind, bid, pave)
            for x, y, bid in p.get("caves", []):
                self.top[rect(x, y, 3, 2)] = BUILD
                self.place_door(key, ox, oy, x, y, "cave", bid, pave)
            for d in p.get("decor", []):
                kind, x, y = d[0], d[1], d[2]
                if kind in FLAT_PROPS:
                    continue
                pw, ph = PROP_W.get(kind, 1), PROP_H.get(kind, 1)
                self.top[rect(x, y - ph + 1, pw, ph)] = PROP
            for s in p.get("signs", []):
                self.top[oy + s[1], ox + s[0]] = PROP
            for t in p.get("trees", []):
                x, y = ox + t[0], oy + t[1]
                if self.top[y, x] in (NONE, FLOWER) and self.mat[y, x] not in (WATER, pave):
                    self.top[y, x] = TREE
                    self.objs.append(("tree:" + (t[2] if len(t) > 2 else "auto"), x, y, (x * 7 + y * 3) % 4))

    def place_door(self, key, ox, oy, x, y, kind, bid, pave):
        dx, dy = R.door_of(kind, x, y)
        gx, gy = ox + dx, oy + dy
        self.doors[(key, bid)] = (gx, gy)
        fy = gy + 1
        for k in range(6):                     # a short walk from the door to the street
            if not (0 <= fy + k < H) or self.street[fy + k, gx] or self.top[fy + k, gx] not in (NONE, FLOWER, GRASS, FENCE):
                break
            self.mat[fy + k, gx] = pave
            self.top[fy + k, gx] = NONE
            self.street[fy + k, gx] = True

    def lone(self):
        for key, (kind, x, y, st, sign) in R.LONE.items():
            w, h = R.SIZES[kind]
            pad = np.s_[max(0, y - 1):y + h + 3, max(0, x - 2):x + w + 2]
            self.wood[pad] = False
            self.peak[pad] = False
            self.hgt[pad] = 1 if key != "old_cantor" else 3
            wet = np.isin(self.mat[pad], (WATER, LAVA))
            base = self.biome[pad]
            self.mat[pad] = np.where(wet, np.where(base == BEACH, BEACH, base), self.mat[pad])
            self.land[pad] = True
            self.sea[pad] = False
            self.fresh[pad] = False
            self.cliff_coast[pad] = False
            self.top[pad] = NONE
            self.top[y:y + h, x:x + w] = BUILD
            dx, dy = R.door_of(kind, x, y)
            self.doors[("wild", key)] = (dx, dy)
            if sign:
                self.top[dy + 1, dx + 2] = PROP
            if kind not in ("cave", "shipwreck", "dolmen", "bigtree"):
                self.mat[dy + 1:dy + 3, dx] = ROAD

    # ------------------------------------------------------------------
    def cliffs(self):
        """South sides of terraces become cliff faces (solid), sea cliffs too."""
        h = self.hgt.astype(int)
        for k in range(1, 3):
            up = np.roll(h, k, 0)
            up[:k] = 1
            face = (up - h >= k) & self.land & (self.top != BUILD)
            if k == 2:
                face &= (np.roll(h, 1, 0) <= h) | (np.roll(self.top, 1, 0) == FACE)
            face &= ~self.street & ~self.bridge
            self.top[face] = FACE
            self.wood &= ~face
        wet_face = (self.top == FACE) & (self.mat == WATER)
        self.waterfall = wet_face.copy()
        for name in ("highbrook",):
            pass

    def tree_kind(self, x, y):
        b = self.biome[y, x]
        r = (x * 7919 + y * 104729 + (x * y) % 97) % 100
        if self.mat[y, x] == BEACH:
            return "palm"
        if b == SNOW:
            return "pine"
        if b == AUTUMN:
            return "maple" if r < 78 else "birch"
        if b == MARSH:
            return "willow" if r < 60 else "oak"
        if b == DESERT:
            return "cactus"
        if b == ASH:
            return "dead"
        z = self.forest_f[y, x]
        if z > 0.75:
            return "pine" if r < 38 else "oak"
        if b == SPRING:
            return "cherry" if r > 90 else "birch" if r > 78 else "oak"
        return "birch" if r > 88 else "oak"

    def trees(self):
        free = self.wood & (self.top == NONE) & ~self.road & ~self.street & self.land & ~np.isin(self.mat, (WATER, LAVA, ROAD))
        free &= ~self.peak
        self.wood = free
        self.top[free] = TREE
        ys, xs = np.where(free)
        for x, y in zip(xs, ys):
            if (x + y) % 2 == 0:
                self.objs.append(("tree:" + self.tree_kind(x, y), int(x), int(y), int((x * 5 + y * 11) % 4)))
        self.top[self.peak & (self.top == NONE)] = PEAK

    def plants(self):
        rng = np.random.default_rng(404)
        open_ = (self.top == NONE) & self.land & ~self.flat & ~np.isin(self.mat, (WATER, LAVA, ROAD, SANDSTONE, STONE, POOL))
        near_road = ndi.distance_transform_edt(~self.road)
        n = noise(6, 301, 3)
        g = open_ & (n + 0.28 * (near_road < 9) > 0.42) & np.isin(self.mat, (SPRING, SUMMER, AUTUMN, CENTRE, MARSH, SNOW))
        g |= open_ & (self.mat == ASH) & (n > 0.75)
        g |= open_ & (self.mat == DESERT) & (n > 0.85)
        g = majority(g, 1) & open_ & (near_road > 1.6)
        self.top[g] = GRASS
        f = open_ & ~g & (noise(5, 302, 2) > 0.72) & np.isin(self.mat, (SPRING, SUMMER, AUTUMN, CENTRE))
        self.top[f] = FLOWER
        # scattered rocks, stumps, cacti, bones, reeds and lily pads
        left = open_ & ~g & ~f & (near_road > 1.5) & (self.harvest > 7) & (self.sunstage > 10)
        ys, xs = np.where(left)
        pick = rng.random(len(xs))
        for x, y, r in zip(xs, ys, pick):
            m = self.mat[y, x]
            if self.top[y - 1:y + 2, x - 1:x + 2].any():
                continue
            if m == DESERT and r < 0.05:
                self.put_obj(("tree:cactus", "rock", "cactus_s", "bones", "rock")[int(r * 1000) % 5], x, y, int(r * 9999) % 4)
            elif m == ASH and r < 0.07:
                self.put_obj(("tree:dead", "rock", "rock")[int(r * 1000) % 3], x, y, int(r * 9999) % 4)
            elif m == BEACH and r < 0.05:
                self.put_obj(("tree:palm", "rock", "shell")[int(r * 1000) % 3], x, y, int(r * 9999) % 4, solid=int(r * 1000) % 3 != 2)
            elif m == SNOW and r < 0.03:
                self.put_obj(("rock", "tree:pine", "stump")[int(r * 1000) % 3], x, y, int(r * 9999) % 4)
            elif m in (SPRING, SUMMER, AUTUMN, CENTRE, MARSH) and r < 0.022:
                self.put_obj(("rock", "stump", "logs1", "bush", "mushroom", "bush")[int(r * 9999) % 6], x, y, int(r * 9999) % 4,
                             solid=int(r * 9999) % 6 != 4)
        shore = self.fresh & (ndi.distance_transform_edt(self.fresh) <= 1.5) & (self.top == NONE)
        r2 = rng.random((H, W))
        marshy = ndi.maximum_filter(self.biome == MARSH, 5)
        reeds = shore & (r2 < 0.10 + 0.25 * marshy)
        self.top[reeds] = REEDS
        calm = self.fresh & ~shore & ~self.bridge & (self.top == NONE) & (noise(4, 303, 2) > 0.7)
        self.top[calm & (r2 < 0.4)] = LILY

    # ------------------------------------------------------------------
    def zones(self):
        z = np.full((H, W), 255, np.uint8)
        dflt = {SPRING: "allegro", SUMMER: "lull", AUTUMN: "russet", SNOW: "tremolo", DESERT: "tacet", ASH: "crescendo",
                MARSH: "mirewater", CENTRE: "andante"}
        for b, k in dflt.items():
            z[self.biome == b] = R.ZONE_ID[k]
        for k, spec in R.ZONES.items():
            if spec[1] is None or k in ("tacet", "crescendo", "tremolo", "mirewater"):
                continue
            m = (inside(spec[1]) > 0.5) & ~np.isin(self.biome, (DESERT, ASH, SNOW, MARSH))
            z[m & self.land] = R.ZONE_ID[k]
        for k in ("fermata", "palmsong", "refrain", "hermit", "driftglass"):
            z[(inside(R.ZONES[k][1]) > 0.5) & (self.island > 0)] = R.ZONE_ID[k]
        dl = ndi.distance_transform_edt(~self.land, return_indices=True)[1]
        far = ndi.distance_transform_edt(~self.land)
        z = np.where(self.land, z, z[dl[0], dl[1]])
        z[(~self.land) & (far > 5)] = R.ZONE_ID["sea"]
        for k, p in R.PLACES.items():
            x, y = p["o"]
            w, h = p["size"]
            s = np.s_[max(0, y):y + h, max(0, x):x + w]
            z[s] = np.where(self.land[s] | (self.top[s] == BRIDGE), R.ZONE_ID[k], z[s])
        self.zone = z

    # ------------------------------------------------------------------
    # walking
    def solid(self):
        s = np.isin(self.top, list(SOLID_TOP)) | (self.mat == LAVA) | (self.mat == POOL)
        s |= (self.mat == WATER) & (self.top != BRIDGE)
        for d in self.doors.values():
            s[d[1], d[0]] = False
        return s

    def flood(self, start, solid=None, blocks=()):
        s = self.solid() if solid is None else solid
        seen = np.zeros((H, W), bool)
        q = deque([start])
        seen[start[1], start[0]] = True
        hg, tp = self.hgt, self.top
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H) or seen[ny, nx] or s[ny, nx]:
                    continue
                if hg[ny, nx] != hg[y, x] and tp[ny, nx] != STAIRS and tp[y, x] != STAIRS:
                    continue
                seen[ny, nx] = True
                q.append((nx, ny))
        return seen

    def connect(self):
        """Give every terrace a staircase and every hidden clearing a way in."""
        start = (R.PLACES["prelude"]["o"][0] + 18, R.PLACES["prelude"]["o"][1] + 16)
        self.start = start
        for rnd in range(12):
            reach = self.flood(start)
            walk = ~self.solid() & self.land
            miss = walk & ~reach
            # areas cut off only by height or woods (islands need a boat)
            lab, n = ndi.label(miss)
            changed = 0
            for i in range(1, n + 1):
                m = lab == i
                size = int(m.sum())
                if size < 6:
                    ys, xs = np.where(m & (self.top != BRIDGE))
                    for x, y in zip(xs, ys):
                        if (x, y) not in self.doors.values():
                            self.top[y, x] = STONES
                            self.objs.append(("rock", int(x), int(y), int((x + y) % 4)))
                    continue
                if self.make_stairs(m, reach) or self.make_gap(m, reach, size):
                    changed += 1
            if not changed:
                break
        self.reach = self.flood(start)

    def make_stairs(self, m, reach):
        """Two-wide steps down a south face between an unreachable terrace and reachable ground."""
        best = None
        ys, xs = np.where(self.top == FACE)
        for x, y in zip(xs, ys):
            if x + 1 >= W or self.top[y, x + 1] != FACE or self.mat[y, x] == WATER:
                continue
            top_y = y
            while self.top[top_y, x] == FACE:
                top_y -= 1
            bot_y = y
            while self.top[bot_y, x] == FACE:
                bot_y += 1
            a, b = m, reach
            up = a[top_y, x] and a[top_y, x + 1] and b[bot_y, x] and b[bot_y, x + 1]
            dn = b[top_y, x] and b[top_y, x + 1] and a[bot_y, x] and a[bot_y, x + 1]
            if up or dn:
                sc = (x * 31 + y * 17) % 13 - 40 * bool(self.road[bot_y, x] or self.road[top_y, x])
                if best is None or sc < best[0]:
                    best = (sc, x, top_y + 1, bot_y)
        if best:
            _, x, y0, y1 = best
            self.top[y0:y1, x:x + 2] = STAIRS
            return True
        # a ramp up the side of the terrace
        for dx, dy in ((1, 0), (-1, 0), (0, -1)):
            sh = np.roll(np.roll(reach, dy, 0), dx, 1)
            c = m & sh & (np.roll(np.roll(self.hgt, dy, 0), dx, 1) != self.hgt)
            ys, xs = np.where(c)
            if len(xs):
                k = len(xs) // 2
                self.top[ys[k], xs[k]] = STAIRS
                return True
        return False

    def make_gap(self, m, reach, size):
        """A narrow trail through the trees, sometimes shut by something a partner can clear."""
        if size > 4000:
            return False
        cost = np.full((H, W), 1e6)
        cost[self.top == TREE] = 1.5
        cost[~self.solid()] = 0.4
        cost[(self.top == TREE) & (self.hgt != 1)] = 4
        cost[np.isin(self.top, (STONES, REEDS, PROP))] = 60
        cost[self.top == FACE] = 90
        cost[self.mat == WATER] = 1e6
        ys, xs = np.where(m)
        k = len(xs) // 2
        near = ndi.distance_transform_edt(~reach, return_indices=True)
        d, idx = near[0], near[1]
        j = int(np.argmin(d[ys, xs]))
        if d[ys[j], xs[j]] > 26:
            return False
        a = (int(xs[j]), int(ys[j]))
        b = (int(idx[1][a[1], a[0]]), int(idx[0][a[1], a[0]]))
        path = route(cost, a, b)
        if sum(cost[y, x] for x, y in path) > 900:
            return False
        cut = [(x, y) for x, y in path if self.solid()[y, x]]
        for x, y in cut:
            stair = self.top[y, x] == FACE
            self.top[y, x] = STAIRS if stair else NONE
        prev = None
        for x, y in path:                      # a step wherever the trail changes level
            if prev and self.hgt[y, x] != self.hgt[prev[1], prev[0]] and self.top[y, x] != STAIRS \
                    and self.top[prev[1], prev[0]] != STAIRS:
                self.top[y, x] = STAIRS
            prev = (x, y)
        gone = set(cut)
        self.objs = [o for o in self.objs if (o[1], o[2]) not in gone]
        if cut and size >= 12:
            sx, sy = int(xs[k]), int(ys[k])
            self.secrets.append((sx, sy, size))
            if len(self.secrets) % 3 == 0:
                x, y = cut[len(cut) // 2]
                self.top[y, x] = BRAMBLE if self.biome[y, x] not in (SNOW, DESERT, ASH) else BOULDER
        return True
