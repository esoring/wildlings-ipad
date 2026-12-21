"""World maps, built with a tiny grid-drawing helper.

Tile legend
  .  ground          ,  path / road     "  tall grass (wild encounters)
  T  tree / pillar   #  cliff / wall    ~  water / void    L  lava
  f  flowers         r  boulder         =  bridge          c  crystal
  F  fence           h  hedge           v  crop field      b  barrel     x  crate
  :  lawn            z  crosswalk
  0-9 edge warp (walking off the map edge on this tile changes map)
Signs, items, NPCs, buildings, decor props and triggers are listed per map with
coordinates. Decor kinds and their footprints live in world_art.PROPS.

Every building door leads inside: interiors are generated in data/interiors.py.

Wildlings 2.0 world (Aldermere):

                         skyreach_summit
                               |
                         shadow_ruins
                               |
          frostpeak_pass - aurora_city          (north: fixed levels)
               |
          cinder_volcano
               |  Ranger Gate (5 Sigils)
  fernhollow - brightwater_city - echo_caves - tidewater_coast
      |              |                                |
  mirewood_marsh  mossveil_forest            ironridge_city - dunesea_desert - sunspire_oasis
                     |
                 sunny_meadow - willowbrook

The five lowland Wardens (Juno, Ivy, Marlow, Forge, Sahra) can be challenged in
any order: their teams and the wild Wildlings of those areas grow with every
Sigil the player holds (see "scale").
"""
import random

WALKABLE = set('.,"f=:z0123456789')


class Grid:
    def __init__(self, w, h, fill="."):
        self.w, self.h = w, h
        self.g = [[fill] * w for _ in range(h)]

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def get(self, x, y):
        return self.g[y][x]

    def fill(self, x, y, w, h, ch, only=None):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < self.w and 0 <= yy < self.h:
                    if only is None or self.g[yy][xx] in only:
                        self.g[yy][xx] = ch

    def border(self, ch, t=1):
        self.fill(0, 0, self.w, t, ch)
        self.fill(0, self.h - t, self.w, t, ch)
        self.fill(0, 0, t, self.h, ch)
        self.fill(self.w - t, 0, t, self.h, ch)

    def ellipse(self, cx, cy, rx, ry, ch, only=None):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / (rx + 0.5)) ** 2 + ((yy - cy) / (ry + 0.5)) ** 2 <= 1.0:
                    if 0 <= xx < self.w and 0 <= yy < self.h:
                        if only is None or self.g[yy][xx] in only:
                            self.g[yy][xx] = ch

    def scatter(self, ch, density, seed, area=None, only="."):
        rng = random.Random(seed)
        x0, y0, w, h = area or (0, 0, self.w, self.h)
        for yy in range(y0, y0 + h):
            for xx in range(x0, x0 + w):
                if self.g[yy][xx] in only and rng.random() < density:
                    self.g[yy][xx] = ch

    def path(self, points, w=2, ch=","):
        """Draw a w-wide path through a list of (x, y) waypoints (axis aligned)."""
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            xa, xb = sorted((x1, x2))
            ya, yb = sorted((y1, y2))
            self.fill(xa, ya, xb - xa + w, yb - ya + w, ch)

    def clear(self, x, y, w, h, ch="."):
        """Clear a rectangle of trees/rocks/grass (for buildings and props)."""
        self.fill(x, y, w, h, ch)

    def rows(self):
        return ["".join(r) for r in self.g]


def _clear_line(g, x, y, dx, dy, n):
    """Make sure a trainer's line of sight is open ground."""
    for i in range(1, n + 1):
        xx, yy = x + dx * i, y + dy * i
        if g.get(xx, yy) not in WALKABLE:
            g.put(xx, yy, ".")


def _npc(id_, x, y, look, dir_="down", **kw):
    d = {"id": id_, "x": x, "y": y, "look": look, "dir": dir_}
    d.update(kw)
    return d


def _exits(g, digit, side, a, b):
    """Mark edge-warp tiles: side 'n', 's', 'w' or 'e', from a to b inclusive."""
    for k in range(a, b + 1):
        if side == "n":
            g.put(k, 0, digit)
        elif side == "s":
            g.put(k, g.h - 1, digit)
        elif side == "w":
            g.put(0, k, digit)
        else:
            g.put(g.w - 1, k, digit)


# ===========================================================================
# The south: home and the first routes
def willowbrook():
    g = Grid(32, 24)
    g.border("T")
    g.fill(0, 0, 32, 2, "T")
    g.fill(0, 22, 32, 2, "T")
    g.scatter("f", 0.05, 11, (1, 2, 30, 16))
    g.fill(1, 18, 30, 2, "~")
    g.path([(14, 0), (14, 21)])
    g.fill(14, 18, 2, 2, "=")
    g.fill(2, 9, 28, 2, ",")
    g.put(6, 8, ",")
    g.put(21, 8, ",")
    g.fill(6, 16, 8, 1, ",")
    g.fill(9, 20, 12, 1, ",")
    g.fill(10, 12, 3, 3, "v")
    for y in range(12, 16):
        g.put(9, y, "F")
        g.put(13, y, "F")
    g.fill(9, 15, 5, 1, "F")
    for (x, y) in [(2, 12), (28, 13), (27, 5), (29, 16), (2, 16)]:
        g.put(x, y, "T")
    for (x, y) in [(16, 3), (17, 3), (28, 8), (28, 11), (1, 20), (2, 20), (29, 20), (30, 20)]:
        g.put(x, y, "h")
    g.put(17, 7, "x")
    _exits(g, "1", "n", 14, 15)
    return {
        "name": "Willowbrook Village", "theme": "meadow", "rows": g.rows(),
        "warps": {"1": ("sunny_meadow", "1")},
        "buildings": [(4, 4, "house", "home", "red"), (18, 4, "lab", "lab"), (4, 12, "house", "wb_house", "thatch")],
        "decor": [("clothesline", 9, 5), ("mailbox", 8, 8), ("planter", 4, 8, 1), ("barrels", 2, 7),
                  ("well", 24, 13), ("stall", 17, 13), ("lamp", 13, 8), ("lamp", 16, 11), ("lamp", 13, 17),
                  ("bench", 17, 16), ("boat", 24, 19), ("haystack", 3, 15), ("logs", 26, 21), ("planter", 8, 16, 2)],
        "signs": [(20, 11, "Willowbrook Village\nWhere every journey begins."),
                  (12, 20, "South: the Aldermere Sea.\nNothing but waves for miles.")],
        "npcs": [
            _npc("prof", 22, 8, "prof", "left", script="prof"),
            _npc("rook_town", 24, 8, "rook", "left", script="rook_town", hide_if=["got_starter"]),
            _npc("villager1", 20, 16, "girl", "down", wander=True,
                 text=[("beat_rook5", "Did you hear? You and Rook saved the whole region!"),
                       (None, "Wildlings live in the tall grass. Walk through it and they'll jump out!\n"
                              "At night different Wildlings come out. Owls, moths... spooky ones too!")]),
            _npc("villager2", 11, 11, "old", "down",
                 text="Eight Wardens guard Aldermere. Five of them live in the lowlands, and you can visit "
                      "them in any order you like.\nThe other three wait beyond the Ranger Gate up north."),
            _npc("merchant", 20, 13, "hiker", "left",
                 text="Fresh berries, crisp cabbages! ...What, no coins? Ha!\n"
                      "For orbs and potions, the Mart in Brightwater City has everything."),
            _npc("fisher", 19, 20, "sailor", "up",
                 text="Shh! The Bubblops are biting today.\n"
                      "Rain brings out the water Wildlings, you know. I always fish in the rain."),
        ],
        "triggers": [{"tiles": [(14, 2), (15, 2)], "script": "no_leave", "unless": ["got_starter"]}],
        "start": (6, 9),
    }


def sunny_meadow():
    g = Grid(30, 36)
    g.border("T", 2)
    g.fill(0, 0, 30, 5, "T")
    for (cx, cy, rx, ry) in [(7, 9, 5, 3), (22, 10, 5, 3), (8, 22, 5, 3), (21, 25, 6, 3), (6, 31, 3, 2), (24, 31, 3, 2)]:
        g.ellipse(cx, cy, rx, ry, '"')
    g.ellipse(24, 17, 3, 2, "~")
    g.fill(4, 15, 3, 2, "T")
    g.fill(19, 29, 2, 2, "T")
    g.scatter("f", 0.05, 21, (2, 5, 26, 29))
    g.scatter("T", 0.025, 22, (2, 5, 26, 29))
    g.path([(14, 0), (14, 35)])
    _exits(g, "2", "n", 14, 15)
    _exits(g, "1", "s", 14, 15)
    _clear_line(g, 11, 27, 1, 0, 3)
    _clear_line(g, 18, 15, -1, 0, 3)
    g.fill(16, 20, 5, 1, "F")
    return {
        "name": "Sunny Meadow", "theme": "meadow", "rows": g.rows(),
        "decor": [("logs", 6, 17), ("stump", 24, 20), ("haystack", 9, 14)],
        "warps": {"1": ("willowbrook", "1"), "2": ("mossveil_forest", "2")},
        "encounters": [("Fluffin", 2, 5, 25), ("Peeplet", 2, 5, 25), ("Nibbit", 2, 5, 15), ("Wigglet", 2, 4, 15),
                       ("Beetlit", 3, 5, 10), ("Budlet", 3, 5, 5), ("Zapling", 4, 6, 5),
                       ("Hootle", 3, 6, 22, "night")],
        "signs": [(17, 32, "SUNNY MEADOW\nNorth: Mossveil Forest"),
                  (12, 7, "TRAINER TIP: Weaken a wild Wildling before throwing an orb.\n"
                          "Sleeping or paralyzed ones are even easier to catch!")],
        "items": [(4, 22, "Potion", 2), (26, 6, "Bond Orb", 3)],
        "npcs": [
            _npc("tim", 11, 27, "boy", "right", trainer="tim", sight=3,
                 intro="Hey! Our eyes met, so we have to battle! That's the rule!",
                 after="I'm gonna train in the grass some more."),
            _npc("mia", 18, 15, "girl", "left", trainer="mia", sight=3,
                 intro="Ooh, a new trainer! Let me see your Wildlings!",
                 after="Fluffins are the cutest, don't you think?"),
            _npc("rook_meadow", 15, 2, "rook", "down", script="rook_meadow", show_if=["got_starter"],
                 hide_if=["beat_rook2"]),
        ],
        "triggers": [{"tiles": [(14, 4), (15, 4)], "script": "rook_meadow", "unless": ["beat_rook2"]}],
    }


def mossveil_forest():
    g = Grid(40, 34)
    g.scatter("T", 0.55, 31)
    g.border("T", 2)
    for (cx, cy, rx, ry) in [(19, 29, 7, 3), (8, 19, 5, 8), (19, 12, 12, 3), (30, 9, 6, 4), (20, 6, 4, 2), (33, 22, 5, 4),
                             (4, 26, 3, 3), (13, 22, 4, 3)]:
        g.ellipse(cx, cy, rx, ry, ".")
    for (cx, cy, rx, ry) in [(13, 22, 3, 2), (5, 18, 2, 4), (15, 15, 4, 1), (25, 16, 4, 2), (34, 10, 3, 3), (23, 9, 3, 1),
                             (33, 23, 4, 3), (21, 30, 4, 2)]:
        g.ellipse(cx, cy, rx, ry, '"')
    g.ellipse(25, 16, 5, 3, '"', only="T")
    g.scatter("f", 0.05, 33, (2, 2, 36, 30))
    g.fill(0, 0, 40, 6, "T")
    g.path([(19, 33), (19, 26), (8, 26), (8, 12), (30, 12), (30, 7), (20, 7), (20, 0)])
    g.fill(17, 5, 7, 2, ".", only="T")
    g.fill(18, 2, 6, 3, ".", only="T")
    g.put(21, 4, "T")
    _exits(g, "3", "n", 20, 21)
    _exits(g, "2", "s", 19, 20)
    _clear_line(g, 5, 20, 1, 0, 3)
    _clear_line(g, 34, 9, -1, 0, 3)
    for (x, y) in [(3, 26), (13, 14), (36, 22)]:
        g.ellipse(x, y, 1, 1, ".", only="T")
    return {
        "name": "Mossveil Forest", "theme": "forest", "rows": g.rows(),
        "decor": [("logs", 2, 24), ("stump", 5, 23), ("stump", 13, 29), ("logs", 22, 27)],
        "warps": {"2": ("sunny_meadow", "2"), "3": ("brightwater_city", "3")},
        "encounters": [("Mossnail", 5, 8, 15), ("Shroomp", 5, 8, 15), ("Fawnlet", 6, 9, 15), ("Wigglet", 5, 7, 10),
                       ("Snugpod", 7, 9, 5), ("Peeplet", 6, 8, 10), ("Mantling", 8, 10, 5, "day"),
                       ("Gloomoth", 6, 9, 15, "night"), ("Lumimote", 7, 10, 10, "night"),
                       ("Webbit", 6, 9, 12, "night"), ("Duskit", 8, 10, 4, "night"), ("Hootle", 7, 9, 8, "night")],
        "signs": [(22, 30, "MOSSVEIL FOREST\nNorth: Brightwater City")],
        "items": [(3, 26, "Potion", 2), (13, 14, "Bond Orb", 5), (36, 22, "Super Potion", 1)],
        "npcs": [
            _npc("leo", 5, 20, "bugboy", "right", trainer="leo", sight=3,
                 intro="Bugs are the best! I'll prove it!", after="I'm going to find a Mantiscythe someday."),
            _npc("fern", 34, 9, "ranger", "left", trainer="fern", sight=3,
                 intro="The forest is restless lately. Show me you respect it!",
                 after="Strange people in dark cloaks have been seen in the woods..."),
            _npc("vesper_forest", 19, 3, "vesper", "right", script="forest_vesper", show_if=["beat_rook2"],
                 hide_if=["vesper1"]),
            _npc("rook_forest", 22, 3, "rook", "left", script="forest_vesper", show_if=["beat_rook2"],
                 hide_if=["vesper1"]),
        ],
        # Row 5 (x 17-23) is the only way into the clearing where Rook and Vesper stand, from the
        # forest and from the north exit alike, so the scene cannot be walked around.
        "triggers": [{"tiles": [(x, 5) for x in range(17, 24)], "script": "forest_vesper", "if": ["beat_rook2"],
                      "unless": ["vesper1"]}],
    }


# ===========================================================================
# The hub
def brightwater_city():
    g = Grid(48, 40)
    g.border("T", 2)
    g.fill(23, 0, 2, 15, ",")
    g.fill(23, 25, 2, 15, ",")
    g.fill(0, 19, 18, 2, ",")
    g.fill(30, 19, 18, 2, ",")
    for x in range(18, 30):
        if x not in (23, 24):
            g.put(x, 15, "h")
            g.put(x, 24, "h")
    for y in range(15, 25):
        if y not in (19, 20):
            g.put(18, y, "h")
            g.put(29, y, "h")
    g.fill(10, 19, 1, 2, "z")
    g.fill(38, 19, 1, 2, "z")
    g.fill(23, 9, 2, 1, "z")
    g.fill(23, 31, 2, 1, "z")
    for x in list(range(19, 23)) + list(range(25, 29)):
        g.put(x, 2, "F")
    # pocket park
    g.fill(10, 10, 7, 6, ":")
    for (x, y) in [(10, 10), (16, 10), (10, 15), (16, 15)]:
        g.put(x, y, "T")
    # city park with tall grass and a pond
    g.fill(26, 28, 19, 9, ":")
    g.ellipse(31, 32, 4, 2, '"')
    g.ellipse(41, 33, 3, 2, '"')
    g.ellipse(36, 29, 2, 1, "~")
    for (x, y) in [(26, 28), (44, 28), (26, 36), (35, 35), (44, 36), (38, 33)]:
        g.put(x, y, "T")
    g.scatter("f", 0.08, 501, (26, 28, 19, 9), only=":")
    for (x, y) in [(2, 9), (2, 13), (45, 13), (45, 25), (20, 36), (2, 25)]:
        g.put(x, y, "T")
    _exits(g, "6", "n", 23, 24)
    _exits(g, "3", "s", 23, 24)
    _exits(g, "4", "w", 19, 20)
    _exits(g, "5", "e", 19, 20)
    _clear_line(g, 34, 15, 0, 1, 2)
    _clear_line(g, 8, 22, 1, 0, 3)
    _clear_line(g, 35, 34, -1, 0, 3)
    return {
        "name": "Brightwater City", "theme": "city", "rows": g.rows(), "scale": 5,
        "warps": {"3": ("mossveil_forest", "3"), "4": ("fernhollow", "4"), "5": ("echo_caves", "5"),
                  "6": ("cinder_volcano", "6")},
        "buildings": [(3, 3, "hall", "bw_hall", "volt"), (12, 3, "apartment", "bw_apt1", "brick"),
                      (18, 4, "cafe", "bw_cafe", "brick"), (3, 11, "apartment", "bw_apt2", "cream"),
                      (26, 4, "museum", "bw_museum"), (36, 7, "tower", "bw_tower", "glass"),
                      (26, 12, "apartment", "bw_apt3", "blue"), (4, 23, "haven2", "bw_haven"),
                      (11, 23, "mart", "bw_mart"), (4, 30, "apartment", "bw_apt4", "rose"),
                      (12, 30, "apartment", "bw_apt5", "mint"), (36, 22, "station", "bw_station")],
        "decor": [("fountain", 22, 18), ("bench", 19, 17), ("bench", 26, 17), ("bench", 19, 22), ("bench", 26, 22),
                  ("streetlamp", 22, 6), ("streetlamp", 25, 6), ("streetlamp", 22, 12), ("streetlamp", 25, 11),
                  ("streetlamp", 22, 27), ("streetlamp", 25, 27), ("streetlamp", 22, 34), ("streetlamp", 25, 34),
                  ("streetlamp", 5, 18), ("streetlamp", 14, 18), ("streetlamp", 7, 21), ("streetlamp", 33, 18),
                  ("streetlamp", 42, 18), ("streetlamp", 32, 21), ("streetlamp", 19, 16), ("streetlamp", 28, 16),
                  ("streetlamp", 19, 23), ("streetlamp", 28, 23),
                  ("busstop", 14, 21), ("vending", 16, 23, 0), ("vending", 17, 23, 1), ("bin", 21, 8),
                  ("bin", 26, 26), ("hydrant", 9, 18), ("car", 5, 20, 0), ("car", 33, 20, 1), ("car", 41, 19, 2),
                  ("billboard", 30, 2, 0), ("neon", 17, 5, 1), ("kiosk", 19, 27), ("bikes", 33, 26),
                  ("flowerbed", 12, 12), ("bench", 13, 14), ("signpost", 25, 36), ("flowerbed", 31, 9),
                  ("planter", 2, 18, 1), ("bin", 44, 21), ("planter", 9, 27, 2), ("planter", 10, 27, 3)],
        "encounters": [("Whiskit", 8, 11, 25), ("Plugbug", 9, 12, 20), ("Puffume", 9, 12, 15), ("Peeplet", 8, 10, 15),
                       ("Nibbit", 8, 11, 10), ("Fluffin", 8, 10, 10, "day"), ("Rascoon", 8, 11, 22, "night"),
                       ("Hootle", 9, 11, 8, "night"), ("Magpix", 10, 12, 5)],
        "signs": [(21, 37, "BRIGHTWATER CITY\nThe bright heart of Aldermere."),
                  (21, 3, "RANGER GATE\nNorth: Cinder Volcano. Trainers need five Sigils to pass."),
                  (3, 21, "WEST: Fernhollow Town\nand Mirewood Marsh beyond."),
                  (44, 18, "EAST: Echo Caves\nthen Port Saltmere and Ironridge City."),
                  (8, 8, "BRIGHTWATER WARDEN HALL\nWarden Juno - the Spark of the City.")],
        "items": [(44, 3, "Great Orb", 2), (2, 37, "Super Potion", 2), (43, 30, "Leaf Crystal", 1)],
        "npcs": [
            _npc("bw_guide", 25, 37, "boy", "left",
                 text="Welcome to Brightwater City! Roads lead everywhere from here.\n"
                      "West to the marshes, east to the coast and the iron mines... "
                      "Pick whatever biome you like. The Wardens don't care about the order!"),
            _npc("ranger_gate", 22, 3, "ranger", "right",
                 text=[("gate_open", "Five Sigils! The volcano road is all yours. Stay safe up there."),
                       (None, "The road north climbs Cinder Volcano. Only trainers with five Sigils may pass.\n"
                              "Juno, Ivy, Marlow, Forge and Sahra each hold one.")]),
            _npc("bw_lady", 9, 28, "girl", "down", wander=True,
                 text="The Mart sells different things in every city. "
                      "The Brightwater Mart even has Swift Orbs. They work best on the very first turn!"),
            _npc("bw_scientist", 31, 10, "prof", "down",
                 text=[("vesper1", "The museum has a new exhibit on the Umbral Shard. A woman in a dark cloak "
                                   "stared at it for an hour yesterday... creepy."),
                       (None, "Have you been to the museum? It's all about Aldermere's legends.")]),
            _npc("bw_kid", 40, 27, "boy", "left", wander=True,
                 text="The Station rents Skygliders to trainers with two Sigils.\n"
                      "You can fly to any place you've already been!"),
            _npc("bw_old", 30, 25, "old", "down",
                 text="In the evening the city lights up like a lantern festival. "
                      "Rascoons come out to raid the bins at night, too."),
            _npc("jules", 35, 34, "swimmer", "left", trainer="jules", sight=3,
                 intro="Morning jog, evening jog, battle jog! Let's go!", after="Phew. Time for a smoothie."),
            _npc("zoe", 8, 22, "girl", "right", trainer="zoe", sight=3,
                 intro="Check out my kickflip! ...And my Wildlings!", after="I'm gonna skate to Ironridge someday."),
            _npc("pell", 34, 15, "sailor", "down", trainer="pell", sight=2,
                 intro="I'm on my lunch break. Let's make this quick!", after="Back to the spreadsheets..."),
            _npc("rook_city", 24, 21, "rook", "down", script="rook_city", hide_if=["beat_rook3"],
                 show_if=["rook_city_on"]),
        ],
        "triggers": [
            {"tiles": [(23, 2), (24, 2)], "script": "gate_block", "unless": ["gate_open"]},
        ],
        # Rook finds you on your first step anywhere in the city once you hold two Sigils: walking in,
        # leaving a building (Juno's Sigil can be the second one) or landing with the Skyglider. After a
        # loss he waits at his spot (rook_city_on) for a rematch instead.
        "step_scripts": [
            {"script": "rook_city", "if": ["sigils_2"], "unless": ["beat_rook3", "rook_city_on"]},
        ],
    }


# ===========================================================================
# The west: forest town and the marsh
def fernhollow():
    g = Grid(30, 22)
    g.border("T")
    g.fill(0, 20, 30, 2, "T")
    g.scatter("f", 0.05, 41, (1, 1, 28, 19))
    g.ellipse(8, 17, 3, 1, "~")
    g.path([(1, 6), (29, 6)])
    g.path([(14, 6), (14, 21)])
    g.fill(16, 12, 9, 1, ",")
    g.fill(5, 14, 9, 1, ",")
    _exits(g, "4", "e", 6, 7)
    _exits(g, "6", "s", 14, 15)
    g.fill(24, 15, 4, 2, "v")
    g.fill(23, 17, 6, 1, "F")
    for y in (15, 16):
        g.put(23, y, "F")
        g.put(28, y, "F")
    for (x, y) in [(1, 8), (2, 8), (27, 1), (28, 1), (1, 15), (12, 18), (13, 18)]:
        g.put(x, y, "h")
    g.fill(11, 1, 3, 4, ".")
    return {
        "name": "Fernhollow Town", "theme": "meadow", "rows": g.rows(),
        "decor": [("well", 10, 9), ("lamp", 13, 5), ("lamp", 16, 9), ("lamp", 25, 13), ("bench", 17, 9),
                  ("barrels", 20, 4), ("crates", 10, 4), ("planter", 4, 5, 3), ("haystack", 27, 13),
                  ("clothesline", 8, 11), ("mailbox", 21, 11)],
        "warps": {"4": ("brightwater_city", "4"), "6": ("mirewood_marsh", "6")},
        "buildings": [(5, 2, "heal", "fh_haven"), (15, 2, "shop", "fh_shop"), (22, 8, "house", "fern_house1"),
                      (3, 10, "house", "fern_house2")],
        "signs": [(19, 18, "FERNHOLLOW TOWN\nEast: Brightwater City  South: Mirewood Marsh")],
        "npcs": [
            _npc("ivy_busy", 12, 3, "ivy", "down", hide_if=["beat_nyx"],
                 text="I'm Ivy, the Grove Warden. I'm sorry, I can't battle right now.\n"
                      "Something is poisoning Mirewood Marsh to the south. The reeds are dying and the "
                      "Croakles have gone silent. Until I know why, my mind is not on battles."),
            _npc("ivy", 12, 3, "ivy", "down", trainer="ivy", leader=True, sigil="Leaf Sigil", show_if=["beat_nyx"],
                 reward=[("Great Orb", 5), ("Leaf Crystal", 1)], defeated_pos=(11, 4),
                 intro="You drove the Eclipse Circle out of the marsh! The reeds are already greener.\n"
                       "Now let the forest judge your bond. I won't hold back!",
                 after="The Leaf Sigil is yours. Take this Leaf Crystal too - some Wildlings bloom when they touch it."),
            _npc("fh_old", 20, 15, "old", "left",
                 text="Type matchups matter! FIRE burns GRASS, GRASS drinks WATER, WATER douses FIRE.\n"
                      "And in the rain, WATER moves hit harder while FIRE fizzles."),
            _npc("fh_girl", 21, 17, "girl", "down", wander=True,
                 text="The Haven heals your Wildlings for free. You can open your Storage Box at the PC inside!"),
            _npc("fh_kid", 4, 18, "boy", "up", wander=True,
                 text=[("beat_nyx", "The marsh smells like flowers again. Thanks, trainer!"),
                       (None, "People in dark cloaks walked down to the marsh with big machines.")]),
            _npc("fh_researcher", 11, 8, "prof", "down",
                 text="I study evolution. Some Wildlings evolve by level, some only at night or by day, "
                      "and some need a Crystal. Check a Wildling's summary to see how!"),
        ],
    }


def mirewood_marsh():
    g = Grid(40, 36)
    g.scatter("T", 0.07, 201)
    g.border("T", 2)
    for (cx, cy, rx, ry) in [(9, 19, 6, 4), (33, 11, 4, 3), (12, 30, 4, 2)]:
        g.ellipse(cx, cy, rx, ry, "~")
    g.fill(14, 17, 18, 3, "~")
    for (cx, cy, rx, ry) in [(26, 10, 5, 3), (6, 9, 4, 2), (26, 23, 4, 2), (8, 26, 3, 2), (15, 24, 2, 2),
                             (35, 21, 2, 3)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".T")
    g.path([(19, 0), (19, 16)])
    g.fill(19, 17, 2, 3, "=")
    g.path([(19, 20), (19, 28), (30, 28)])
    g.path([(6, 7), (6, 8), (19, 8)], w=1)
    g.clear(4, 3, 5, 4)
    g.fill(25, 25, 13, 9, ".", only='"T')
    g.clear(22, 27, 4, 3)
    _exits(g, "6", "n", 19, 20)
    _clear_line(g, 16, 21, 1, 0, 3)
    _clear_line(g, 13, 9, 1, 0, 3)
    _clear_line(g, 24, 28, -1, 0, 3)
    _clear_line(g, 28, 24, 0, 1, 2)
    for (x, y) in [(36, 6), (3, 32), (37, 16), (14, 34), (22, 33)]:
        g.ellipse(x, y, 1, 1, ".", only='T"')
    return {
        "name": "Mirewood Marsh", "theme": "marsh", "rows": g.rows(), "scale": 5,
        "warps": {"6": ("fernhollow", "6")},
        "buildings": [(4, 3, "hut", "marsh_hut")],
        "decor": [("tent", 27, 26, 1), ("tent", 33, 26, 1), ("banner", 25, 25), ("banner", 37, 25),
                  ("generator", 34, 30), ("pipes", 26, 31), ("crates", 30, 32), ("barrels", 35, 32),
                  ("drill", 31, 29), ("lantern", 21, 9), ("lantern", 18, 21), ("reeds", 16, 16), ("reeds", 22, 20),
                  ("reeds", 4, 24), ("lilypad", 8, 18, 1), ("lilypad", 11, 21), ("lilypad", 25, 18, 1),
                  ("logs", 10, 12), ("stump", 30, 6)],
        "encounters": [("Croakle", 10, 13, 18), ("Oozlet", 10, 13, 15), ("Hissling", 11, 14, 15),
                       ("Padshell", 10, 13, 15), ("Lotlet", 12, 14, 5), ("Skimmerix", 13, 15, 4),
                       ("Croakle", 11, 14, 18, "rain"), ("Grimstump", 13, 15, 5, "night"),
                       ("Wispur", 12, 14, 10, ("night", "fog")), ("Webbit", 11, 13, 8, "night"),
                       ("Gloomoth", 11, 13, 6, "night")],
        "signs": [(21, 4, "MIREWOOD MARSH\nMind the mud. Mind the snakes. Mind the mind-reading frogs.")],
        "items": [(36, 6, "Tide Crystal", 1), (3, 32, "Super Potion", 2), (37, 16, "Great Orb", 3),
                  (14, 34, "Full Heal", 2), (22, 33, "Ether", 1)],
        "npcs": [
            _npc("marsh_ranger", 21, 3, "ranger", "down",
                 text=[("beat_nyx", "The pumps are off and the water is clearing. You did it!"),
                       (None, "Eclipse goons set up camp in the south of the marsh. They're pumping something "
                              "out of the bog with huge machines... and everything nearby is wilting.")]),
            _npc("moe", 16, 21, "sailor", "right", trainer="moe", sight=3,
                 intro="You stepped on my fishing line! Battle me!", after="Bogbellows croak louder in the rain."),
            _npc("pip", 13, 9, "bugboy", "right", trainer="pip", sight=3,
                 intro="Skimmerix zip over the water like little dragons! I'll catch one... after I beat you!",
                 after="Grimstumps only wake up after dark. Spooky!"),
            _npc("grunt_m1", 24, 28, "grunt", "left", trainer="grunt_m1", sight=3,
                 intro="Hey! This bog is Eclipse property now. Get lost!",
                 after="Admin Nyx is gonna be so mad..."),
            _npc("grunt_m2", 28, 24, "grunt", "down", trainer="grunt_m2", sight=2,
                 intro="The Mire Stone is almost drained. Nobody interrupts the extraction!",
                 after="We just follow orders, kid..."),
            _npc("nyx", 30, 27, "nyx", "down", script="nyx", hide_if=["beat_nyx"]),
        ],
    }


# ===========================================================================
# The east: caves, coast, iron and sand
def echo_caves():
    g = Grid(44, 26, "#")
    for (cx, cy, rx, ry) in [(7, 12, 6, 5), (20, 7, 9, 4), (33, 10, 7, 6), (22, 19, 10, 4), (37, 20, 6, 4),
                             (12, 19, 4, 3)]:
        g.ellipse(cx, cy, rx, ry, ".")
    for (cx, cy, rx, ry) in [(6, 9, 3, 2), (20, 5, 5, 1), (35, 13, 3, 2), (20, 22, 5, 1), (7, 15, 3, 1), (36, 7, 3, 1)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".")
    g.ellipse(24, 12, 2, 1, "~", only="#.")
    g.scatter("c", 0.04, 51, only=".")
    g.scatter("r", 0.03, 52, only=".")
    g.path([(0, 12), (10, 12), (10, 8), (30, 8), (30, 16), (14, 16), (14, 20), (43, 20)])
    _exits(g, "5", "w", 12, 13)
    _exits(g, "6", "e", 20, 21)
    _clear_line(g, 20, 5, 0, 1, 2)
    _clear_line(g, 27, 12, 1, 0, 3)
    _clear_line(g, 36, 17, 0, 1, 2)
    for (x, y) in [(5, 10), (37, 6), (21, 23), (27, 12), (36, 17)]:
        g.put(x, y, ".")
    return {
        "name": "Echo Caves", "theme": "cave", "rows": g.rows(), "scale": 5,
        "warps": {"5": ("brightwater_city", "5"), "6": ("tidewater_coast", "6")},
        "encounters": [("Pebblit", 10, 13, 25), ("Echowing", 10, 13, 25), ("Molekin", 11, 14, 15),
                       ("Nuggit", 11, 14, 12), ("Crystite", 12, 14, 6), ("Glimmlet", 12, 14, 5),
                       ("Gargoling", 13, 14, 4), ("Gloomoth", 10, 13, 8)],
        "items": [(5, 10, "Super Potion", 1), (37, 6, "Great Orb", 3), (21, 23, "Spark Crystal", 1)],
        "npcs": [
            _npc("bruno", 20, 5, "hiker", "down", trainer="bruno", sight=2,
                 intro="Hah! You walked right into my rock zone!", after="These caves echo for miles."),
            _npc("kai", 27, 12, "boy", "right", trainer="kai", sight=3,
                 intro="Who's there?! Oh, a trainer. Let's battle in the dark!",
                 after="Crystites glow when they're happy."),
            _npc("lia", 36, 17, "girl", "down", trainer="lia", sight=2,
                 intro="I map these tunnels for a living. You're not on my map!",
                 after="Moonlit Orbs work wonders in caves. It's always night down here."),
        ],
    }


def tidewater_coast():
    g = Grid(44, 34)
    g.fill(31, 0, 13, 34, "~")
    for (cx, cy, rx, ry) in [(31, 6, 3, 4), (30, 15, 2, 3), (31, 28, 3, 4)]:
        g.ellipse(cx, cy, rx, ry, "~")
    g.border("T", 2)
    g.fill(42, 0, 2, 34, "~")
    g.fill(31, 0, 13, 2, "~")
    g.fill(31, 32, 13, 2, "~")
    g.fill(0, 0, 44, 4, "T", only=".fT")
    for (cx, cy, rx, ry) in [(9, 9, 6, 4), (25, 10, 4, 4), (8, 30, 4, 2), (26, 17, 3, 3), (13, 14, 3, 2)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".")
    g.scatter("T", 0.03, 61, (2, 4, 28, 28))
    g.scatter("f", 0.03, 62, (2, 4, 28, 28))
    g.path([(0, 24), (20, 24), (20, 0)])
    g.fill(19, 22, 18, 1, "=", only="~")
    g.fill(22, 22, 9, 1, ",")
    g.put(21, 3, "T")
    g.fill(17, 4, 6, 2, ".")
    g.fill(4, 22, 12, 1, ",")
    g.path([(8, 22), (8, 24)], w=1)
    g.fill(20, 30, 1, 1, ",")
    g.path([(20, 26), (20, 30)], w=1)
    _exits(g, "7", "n", 20, 21)
    _exits(g, "6", "w", 24, 25)
    _clear_line(g, 17, 12, 1, 0, 3)
    _clear_line(g, 24, 8, -1, 0, 3)
    for (x, y) in [(4, 8), (27, 30), (13, 14)]:
        g.put(x, y, ".")
    return {
        "name": "Tidewater Coast & Port Saltmere", "theme": "coast", "rows": g.rows(), "scale": 5,
        "decor": [("barrels", 15, 20), ("crates", 9, 21), ("lamp", 3, 23), ("lamp", 17, 23), ("lamp", 23, 21),
                  ("boat", 33, 25), ("boat", 37, 19), ("bench", 10, 23), ("cart", 2, 26), ("planter", 3, 21, 4)],
        "warps": {"6": ("echo_caves", "6"), "7": ("ironridge_city", "7")},
        "encounters": [("Bubblop", 11, 14, 20), ("Pinchell", 11, 14, 20), ("Gullip", 11, 14, 20),
                       ("Ottide", 12, 15, 12), ("Pupseal", 12, 15, 10), ("Peeplet", 11, 13, 8),
                       ("Jellop", 11, 14, 14, "rain"), ("Jellop", 11, 14, 8, "storm"),
                       ("Starlet", 12, 14, 7, "night")],
        "buildings": [(4, 18, "heal", "salt_haven"), (10, 18, "shop", "salt_shop"), (22, 26, "house", "saltmere_house")],
        "signs": [(16, 23, "PORT SALTMERE\nNorth: Ironridge City.  West: Echo Caves")],
        "items": [(4, 8, "Great Orb", 3), (27, 30, "Revive", 1), (13, 14, "Super Potion", 2)],
        "npcs": [
            _npc("finn", 17, 12, "sailor", "right", trainer="finn", sight=3,
                 intro="Ahoy! Ready to get soaked?", after="The sea's calm today. Too calm."),
            _npc("nia", 24, 8, "swimmer", "left", trainer="nia", sight=3,
                 intro="I just got out of the water. Let's warm up with a battle!",
                 after="Gullips ride the sea breeze all day."),
            _npc("gus", 35, 22, "sailor", "left", trainer="gus", sight=4,
                 intro="You scared off the fish! Now you owe me a battle!",
                 after="I once hooked a Coralisk the size of a boat. Honest!"),
            _npc("salt_sailor", 13, 25, "sailor", "up",
                 text=[("beat_rook4", "That spiky-haired kid... I heard he went north to the ruins. Be careful."),
                       (None, "Ships from Ironridge bring steel down the coast. "
                              "Lately there's Eclipse cargo on them too. Purple crates. Heavy ones.")]),
            _npc("salt_kid", 17, 28, "boy", "left", wander=True,
                 text="Captain Marlow is the Tide Warden. Starlets wash up on the beach at night!"),
            _npc("marlow", 20, 3, "marlow", "down", trainer="marlow", leader=True, sigil="Wave Sigil",
                 reward=[("Super Potion", 3), ("Tide Crystal", 1)], defeated_pos=(18, 4),
                 intro="Har har! I'm Captain Marlow, the Tide Warden!\n"
                       "The road north to Ironridge is steep. Show me you can weather a storm!",
                 after="The Wave Sigil suits you. Take a Tide Crystal for the road, sailor!"),
        ],
    }


def ironridge_city():
    g = Grid(40, 34)
    g.border("T", 2)
    g.fill(19, 9, 2, 25, ",")
    g.fill(4, 9, 36, 2, ",")
    g.fill(19, 14, 2, 1, "z")
    g.fill(12, 9, 1, 2, "z")
    g.scatter("T", 0.12, 301, (2, 22, 16, 10))
    g.ellipse(7, 26, 4, 3, '"')
    g.ellipse(13, 28, 3, 2, '"')
    g.ellipse(35, 15, 2, 2, '"')
    for (x, y) in [(2, 12), (2, 18), (37, 31), (16, 31), (22, 31)]:
        g.put(x, y, "T")
    _exits(g, "7", "s", 19, 20)
    _exits(g, "8", "e", 9, 10)
    _clear_line(g, 21, 26, -1, 0, 3)
    _clear_line(g, 16, 12, 0, 1, 2)
    for (x, y) in [(3, 31), (37, 28), (14, 30)]:
        g.put(x, y, ".")
    return {
        "name": "Ironridge City", "theme": "industrial", "rows": g.rows(), "scale": 5,
        "warps": {"7": ("tidewater_coast", "7"), "8": ("dunesea_desert", "8")},
        "buildings": [(3, 3, "hall", "ir_hall", "metal"), (12, 4, "haven2", "ir_haven"), (23, 4, "mart", "ir_mart"),
                      (30, 3, "apartment", "ir_apt1", "grey"), (24, 14, "factory", "ir_factory"),
                      (5, 13, "apartment", "ir_apt2", "brick"), (11, 13, "apartment", "ir_apt3", "grey")],
        "decor": [("rail", 22, 23), ("rail", 25, 23), ("rail", 28, 23), ("rail", 31, 23), ("rail", 34, 23),
                  ("container", 30, 26, 0), ("container", 33, 26, 1), ("container", 30, 29, 3), ("tank", 25, 26),
                  ("tank", 27, 26, 1), ("crane", 36, 13), ("pipes", 24, 20), ("cone", 22, 20), ("cone", 23, 21),
                  ("streetlamp", 18, 12), ("streetlamp", 21, 16), ("streetlamp", 18, 24), ("streetlamp", 21, 30),
                  ("streetlamp", 10, 8), ("streetlamp", 29, 8), ("streetlamp", 35, 11), ("barrels", 33, 20),
                  ("crates", 32, 21), ("bin", 17, 8), ("vending", 22, 8, 1), ("signpost", 37, 8), ("bench", 15, 11)],
        "encounters": [("Boltpup", 12, 15, 20), ("Cogling", 12, 15, 20), ("Plugbug", 12, 15, 15),
                       ("Nuggit", 12, 15, 15), ("Puffume", 12, 15, 10), ("Magpix", 14, 16, 5),
                       ("Glitchit", 13, 16, 12, "night"), ("Rascoon", 12, 14, 10, "night"),
                       ("Boltpup", 13, 16, 10, "storm")],
        "signs": [(21, 31, "IRONRIDGE CITY\nForged in steel, cooled in rain."),
                  (36, 11, "EAST: Dunesea Desert"), (8, 8, "IRONRIDGE WARDEN HALL\nWarden Forge - the Unbending Anvil.")],
        "items": [(3, 31, "Super Potion", 2), (37, 28, "Great Orb", 3), (14, 30, "Growth Tonic", 1)],
        "npcs": [
            _npc("ir_block1", 38, 9, "grunt", "left", hide_if=["beat_corvin"],
                 text="Road's closed. Admin Corvin's orders. Nobody goes east to the desert."),
            _npc("ir_block2", 38, 10, "grunt", "left", hide_if=["beat_corvin"],
                 text="You wanna pass? Take it up with the boss in the Ironworks. Heh, good luck."),
            _npc("ir_foreman", 30, 20, "hiker", "down",
                 text=[("beat_corvin", "We got our factory back! Forge says the Eclipse Engine they built here "
                                       "was shipped north. To Aurora City..."),
                       (None, "The Eclipse Circle took over our Ironworks! They're building some kind of engine in "
                              "there. Purple light, awful humming...")]),
            _npc("ir_kid", 9, 20, "boy", "down", wander=True,
                 text="Cogitrons can solve math homework. Mine can't, it's still a Cogling."),
            _npc("ir_miner", 17, 21, "hiker", "right",
                 text="Rain cools the forges. In a storm the Boltpups go wild, running all over town!"),
            _npc("gil", 21, 26, "hiker", "left", trainer="gil", sight=3,
                 intro="Break's over! Let's see what you're made of!", after="Back to the mine shaft..."),
            _npc("dee", 16, 12, "girl", "down", trainer="dee", sight=2,
                 intro="I fix engines and I break opponents!", after="Need a wrench? No? Okay."),
        ],
    }


def dunesea_desert():
    g = Grid(48, 36)
    g.border("T", 2)
    g.scatter("T", 0.03, 401, (2, 2, 44, 32))
    g.scatter("r", 0.03, 402, (2, 2, 44, 32))
    for (x, y, w, h) in [(7, 3, 6, 3), (38, 26, 6, 5), (3, 25, 4, 3), (14, 29, 3, 3), (40, 4, 4, 3)]:
        g.fill(x, y, w, h, "#")
    for (cx, cy, rx, ry) in [(16, 8, 5, 3), (40, 15, 4, 3), (11, 18, 5, 3), (29, 31, 6, 2), (32, 20, 3, 2),
                             (5, 13, 3, 2)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".T")
    g.path([(0, 10), (22, 10), (22, 25), (47, 25)])
    g.clear(26, 6, 12, 9)
    g.clear(5, 29, 9, 5)
    _exits(g, "8", "w", 10, 11)
    _exits(g, "9", "e", 25, 26)
    _clear_line(g, 14, 13, 0, 1, 3)
    _clear_line(g, 36, 22, 0, 1, 2)
    for (x, y) in [(44, 8), (6, 16), (36, 33), (2, 33)]:
        g.ellipse(x, y, 1, 1, ".", only='Tr"#')
    return {
        "name": "Dunesea Desert", "theme": "desert", "rows": g.rows(), "scale": 5,
        "warps": {"8": ("ironridge_city", "8"), "9": ("sunspire_oasis", "9")},
        "decor": [("drill", 28, 7), ("drill", 35, 7), ("tent", 30, 13, 2), ("tent", 34, 13, 1), ("generator", 27, 12),
                  ("banner", 26, 6), ("banner", 37, 6), ("crates", 37, 10), ("barrels", 32, 14), ("bones", 30, 8),
                  ("obelisk", 6, 30), ("obelisk", 12, 30), ("statue", 9, 29), ("obelisk", 6, 33), ("obelisk", 12, 33),
                  ("skull", 18, 20), ("bones", 40, 19), ("cactus_s", 24, 5), ("cactus_s", 45, 31), ("skull", 3, 7),
                  ("signpost", 3, 12), ("tent", 44, 22, 2), ("campfire", 43, 23)],
        "encounters": [("Stinglet", 12, 15, 20), ("Cactling", 12, 15, 20), ("Dillo", 12, 15, 15),
                       ("Joeyjab", 12, 15, 12), ("Gecklet", 12, 15, 12, "day"), ("Fennik", 12, 15, 18, "night"),
                       ("Dunefin", 14, 16, 4), ("Dunefin", 14, 16, 10, "sand"), ("Sphinkit", 14, 16, 4),
                       ("Sphinkit", 14, 16, 6, "night")],
        "signs": [(4, 12, "DUNESEA DESERT\nEast: Sunspire Oasis. Carry water. Respect the sun."),
                  (9, 32, "THE SUN SHRINE\n'When the sun stands high, the guardian of noon descends.'")],
        "items": [(44, 8, "Sun Crystal", 1), (6, 16, "Hyper Potion", 1), (36, 33, "Great Orb", 4),
                  (2, 33, "Revive", 1)],
        "npcs": [
            _npc("tess", 14, 13, "hiker", "down", trainer="tess", sight=3,
                 intro="The dunes shift every night. So do my battle plans!",
                 after="Sandstorms make EARTH moves stronger. Use it!"),
            _npc("omar", 36, 22, "old", "down", trainer="omar", sight=2,
                 intro="Ruins, fossils, battles! I dig them all!", after="The Sun Shrine is older than the Wardens..."),
            _npc("grunt_d1", 25, 11, "grunt", "right", trainer="grunt_d1", sight=2,
                 intro="Dig site's off limits! Eclipse business!", after="Ugh, sand in my boots AND a loss."),
            _npc("grunt_d2", 33, 9, "grunt", "down", trainer="grunt_d2", sight=2,
                 intro="We already found what we came for. You're too late!", after="The Chief's got it..."),
            _npc("digchief", 31, 11, "grunt", "down", script="digchief", hide_if=["dig_done"]),
            _npc("desert_camper", 42, 22, "sailor", "down",
                 text="I'm watching the stars tonight. Fenniks come out after sunset, ears first!"),
            _npc("solarion", 9, 31, "legend:Solarion", "down", script="solarion", show_if=["beat_rook5"],
                 hide_if=["solarion_done"]),
        ],
    }


def sunspire_oasis():
    g = Grid(34, 28)
    g.border("T", 2)
    g.fill(12, 2, 10, 2, "#")
    g.path([(0, 16), (9, 16), (9, 9), (24, 9), (24, 22), (9, 22), (9, 16)])
    g.fill(11, 11, 13, 11, ":", only=".")
    g.ellipse(17, 15, 5, 3, "~")
    for (x, y) in [(11, 12), (23, 12), (11, 20), (23, 20), (17, 11)]:
        g.put(x, y, "T")
    g.ellipse(29, 14, 2, 3, '"')
    g.fill(2, 24, 5, 2, '"')
    g.fill(28, 25, 4, 1, '"')
    _exits(g, "9", "w", 16, 17)
    return {
        "name": "Sunspire Oasis", "theme": "oasis", "rows": g.rows(), "scale": 5,
        "warps": {"9": ("dunesea_desert", "9")},
        "buildings": [(3, 4, "heal", "oasis_haven", "teal"), (26, 4, "shop", "oasis_shop", "blue"),
                      (3, 17, "adobe", "oasis_home1", "sand"), (27, 18, "adobe", "oasis_home2", "rose")],
        "decor": [("obelisk", 12, 4), ("obelisk", 21, 4), ("torch", 14, 5), ("torch", 19, 5), ("stall", 12, 24),
                  ("parasol", 27, 11, 0), ("table", 28, 11), ("parasol", 30, 11, 1), ("torch", 8, 8),
                  ("torch", 26, 9), ("lantern", 8, 24), ("lantern", 26, 15), ("planter", 16, 24, 1),
                  ("planter", 17, 24, 2), ("cart", 20, 25)],
        "encounters": [("Padshell", 12, 15, 20), ("Lotlet", 12, 15, 12), ("Cactling", 12, 15, 18),
                       ("Gecklet", 12, 15, 18, "day"), ("Fennik", 12, 15, 12, "night"),
                       ("Croakle", 12, 15, 14, "rain"), ("Dillo", 12, 15, 10)],
        "signs": [(1, 15, "SUNSPIRE OASIS\nThe Sun Temple rises in the north.")],
        "items": [(31, 25, "Revive", 1)],
        "npcs": [
            _npc("sahra", 17, 5, "sahra", "down", trainer="sahra", leader=True, sigil="Dune Sigil",
                 reward=[("Hyper Potion", 2), ("Sun Crystal", 1)], defeated_pos=(15, 5),
                 intro="I am Sahra, the Dune Warden. The desert tests everyone - with heat, with thirst, with "
                       "sand in places sand should never be.\nLet's see if you endure!",
                 after="The Dune Sigil is yours. And a Sun Crystal - hold it to the light and something "
                       "wonderful may happen."),
            _npc("oasis_merchant", 13, 23, "hiker", "down",
                 text="Dates! Figs! Water fresh from the spring! ...Sorry, they're only for decoration."),
            _npc("oasis_girl", 20, 23, "girl", "up", wander=True,
                 text="Gecklets bask on the warm stones all day. At night they hide and the Fenniks come out."),
            _npc("oasis_old", 29, 9, "old", "down",
                 text=[("dig_done", "You stopped the diggers? Thank you. But they say the sliver they found "
                                    "was already sent north... to a boy with spiky hair."),
                       (None, "Strangers dig in the desert to the west. They are looking for something buried "
                              "long ago - a sliver of a dark stone.")]),
            _npc("amir", 27, 16, "boy", "left", trainer="amir", sight=2,
                 intro="Sunspire's best trainer, that's me! Well, second best.", after="Okay, third best."),
        ],
    }


# ===========================================================================
# The north: beyond the Ranger Gate
def cinder_volcano():
    g = Grid(40, 40)
    g.border("#", 2)
    g.fill(0, 0, 40, 5, "#")
    for (cx, cy, rx, ry) in [(28, 25, 6, 3), (12, 10, 5, 3), (32, 34, 3, 2), (4, 15, 2, 4)]:
        g.ellipse(cx, cy, rx, ry, "L")
    for (cx, cy, rx, ry) in [(14, 34, 4, 2), (14, 22, 5, 2), (24, 13, 4, 3), (34, 20, 3, 5), (4, 26, 2, 4)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".")
    g.scatter("r", 0.04, 71, (2, 5, 36, 33))
    g.scatter("T", 0.03, 72, (2, 5, 36, 33))
    g.path([(19, 39), (19, 30), (8, 30), (8, 18), (30, 18), (30, 8), (19, 8), (19, 0)])
    g.put(20, 3, "#")
    g.fill(16, 5, 8, 2, ".")
    g.fill(19, 36, 6, 1, ",")
    _exits(g, "7", "n", 19, 20)
    _exits(g, "6", "s", 19, 20)
    _clear_line(g, 14, 16, 0, 1, 2)
    _clear_line(g, 33, 12, -1, 0, 2)
    for (x, y) in [(4, 32), (35, 29), (6, 8)]:
        g.ellipse(x, y, 1, 1, ".", only="rT#L")
    return {
        "name": "Cinder Volcano", "theme": "volcano", "rows": g.rows(),
        "decor": [("campfire", 27, 36), ("tent", 21, 37), ("barrels", 21, 31)],
        "warps": {"6": ("brightwater_city", "6"), "7": ("frostpeak_pass", "7")},
        "encounters": [("Magmite", 34, 38, 25), ("Salamini", 34, 38, 20), ("Cinderwing", 35, 39, 15),
                       ("Coalump", 35, 38, 15), ("Bouldrum", 36, 39, 10), ("Sonarix", 35, 38, 8, "night"),
                       ("Salamagma", 38, 40, 4)],
        "buildings": [(22, 32, "heal", "volcano_haven")],
        "signs": [(26, 37, "CINDER VOLCANO\nHaven Camp - rest before the climb.")],
        "items": [(4, 32, "Hyper Potion", 1), (35, 29, "Ultra Orb", 2), (6, 8, "Ember Crystal", 1)],
        "npcs": [
            _npc("grunt1", 14, 16, "grunt", "down", trainer="grunt1", sight=2,
                 intro="Hey! The Eclipse Circle is busy here. Scram, kid!",
                 after="The boss gave that spiky kid something special... heh."),
            _npc("rex", 33, 12, "hiker", "left", trainer="rex", sight=2,
                 intro="Feel the heat of my flames!", after="Volcadons sleep inside the crater, they say."),
            _npc("rook_volcano", 8, 21, "rook_dark", "down", script="rook_volcano", show_if=["gate_open"],
                 hide_if=["beat_rook4"]),
            _npc("pyra", 19, 3, "pyra", "down", trainer="pyra", leader=True, sigil="Flame Sigil",
                 reward=[("Ultra Orb", 3), ("Ember Crystal", 1)], defeated_pos=(17, 5),
                 intro="I'm Pyra, the Ember Warden. The peaks beyond are no place for the weak-willed.\n"
                       "Let's see if your spirit burns hot enough!",
                 after="Frostpeak Pass lies beyond, and Aurora City past that. Glacia is waiting - and she's cold "
                       "as ice."),
        ],
        "triggers": [{"tiles": [(x, 23) for x in range(2, 38)], "script": "rook_volcano", "if": ["gate_open"],
                      "unless": ["beat_rook4"]}],
    }


def frostpeak_pass():
    g = Grid(40, 40)
    g.scatter("T", 0.06, 81)
    g.border("T", 2)
    g.fill(0, 0, 40, 5, "T")
    g.ellipse(31, 8, 5, 2, "~")
    for (cx, cy, rx, ry) in [(26, 22, 5, 3), (14, 12, 5, 3), (32, 34, 4, 3), (5, 20, 2, 4), (25, 9, 3, 2), (8, 34, 3, 2)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".T")
    g.scatter("r", 0.02, 82, (2, 5, 36, 33))
    g.path([(19, 39), (19, 28), (30, 28), (30, 16), (9, 16), (9, 6), (19, 6), (19, 0)])
    g.put(20, 3, "T")
    g.fill(15, 4, 4, 2, ".")
    g.fill(15, 35, 10, 1, ",")
    g.fill(12, 29, 14, 6, ".")
    _exits(g, "8", "n", 19, 20)
    _exits(g, "7", "s", 19, 20)
    _clear_line(g, 34, 22, -1, 0, 3)
    _clear_line(g, 16, 13, 0, 1, 3)
    for (x, y) in [(4, 10), (36, 30), (24, 14)]:
        g.ellipse(x, y, 1, 1, ".", only="Tr")
    return {
        "name": "Frostpeak Pass", "theme": "snow", "rows": g.rows(),
        "decor": [("campfire", 19, 32), ("snowman", 12, 30), ("snowman", 27, 30), ("tent", 10, 30),
                  ("lamp", 21, 36), ("lamp", 13, 36), ("barrels", 18, 34)],
        "warps": {"7": ("cinder_volcano", "7"), "8": ("aurora_city", "8")},
        "encounters": [("Frostling", 38, 42, 20), ("Snowpuff", 38, 42, 20), ("Pengwee", 38, 42, 15),
                       ("Frostail", 39, 43, 8, "snow"), ("Flurrkin", 40, 43, 8), ("Stormtalon", 40, 43, 6),
                       ("Blizzbear", 42, 44, 4), ("Glacimaw", 43, 44, 3)],
        "buildings": [(22, 31, "heal", "frost_haven"), (13, 31, "shop", "frost_shop")],
        "signs": [(26, 36, "FROSTPEAK LODGE\nNorth: Aurora City")],
        "items": [(4, 10, "Hyper Potion", 2), (36, 30, "Ultra Orb", 3), (24, 14, "Frost Crystal", 1)],
        "npcs": [
            _npc("hana", 34, 22, "girl", "left", trainer="hana", sight=3,
                 intro="Fresh powder and a fresh opponent!", after="Snowpuffs roll all the way down the slope."),
            _npc("odo", 16, 13, "hiker", "down", trainer="odo", sight=3,
                 intro="The summit's my goal! You're just a pebble on the path!",
                 after="I've heard the sky above the ruins is sealed by something dark."),
            _npc("lodge_keeper", 21, 28, "old", "down",
                 text="Brrr! The Frost Warden Glacia guards the road to Aurora City.\n"
                      "At night the sky up there glows green and violet. Prettiest thing you'll ever see."),
            _npc("glacia", 19, 3, "glacia", "down", trainer="glacia", leader=True, sigil="Frost Sigil",
                 reward=[("Hyper Potion", 3), ("Revive", 2)], defeated_pos=(16, 4),
                 intro="I am Glacia, the Frost Warden. A cloaked woman and a boy with burning eyes passed here.\n"
                       "They carried something wicked. If you mean to follow, prove your strength!",
                 after="Go. Aurora City lies north. The Eclipse Circle has raised a tower there..."),
        ],
    }


def aurora_city():
    g = Grid(44, 38)
    g.border("T", 2)
    g.fill(21, 0, 2, 38, ",")
    g.fill(3, 18, 38, 2, ",")
    g.fill(21, 13, 2, 1, "z")
    g.fill(21, 24, 2, 1, "z")
    g.fill(10, 18, 1, 2, "z")
    g.fill(32, 18, 1, 2, "z")
    g.fill(3, 29, 15, 7, ":")
    g.ellipse(8, 32, 4, 2, '"')
    g.ellipse(15, 33, 2, 2, '"')
    for (x, y) in [(3, 29), (17, 29), (3, 35), (12, 35), (17, 35)]:
        g.put(x, y, "T")
    for (x, y) in [(2, 12), (41, 22), (2, 22), (28, 35), (34, 35), (41, 35)]:
        g.put(x, y, "T")
    _exits(g, "8", "s", 21, 22)
    _exits(g, "9", "n", 21, 22)
    _clear_line(g, 8, 21, 1, 0, 3)
    _clear_line(g, 30, 21, 0, 1, 2)
    return {
        "name": "Aurora City", "theme": "neon", "rows": g.rows(),
        "warps": {"8": ("frostpeak_pass", "8"), "9": ("shadow_ruins", "9")},
        "buildings": [(3, 4, "hall", "au_hall", "mystic"), (12, 5, "haven2", "au_haven"), (24, 7, "mart", "au_mart"),
                      (30, 6, "tower", "eclipse_tower", "eclipse"), (35, 24, "observatory", "au_observatory"),
                      (3, 22, "apartment", "au_apt1", "violet"), (11, 22, "apartment", "au_apt2", "rose"),
                      (25, 22, "cafe", "au_cafe", "mint"), (36, 12, "tower", "au_tower", "glass")],
        "decor": [("streetlamp", 20, 6), ("streetlamp", 23, 6), ("streetlamp", 20, 15), ("streetlamp", 23, 15),
                  ("streetlamp", 20, 27), ("streetlamp", 23, 27), ("streetlamp", 20, 34), ("streetlamp", 23, 34),
                  ("streetlamp", 6, 17), ("streetlamp", 16, 17), ("streetlamp", 28, 17), ("streetlamp", 38, 17),
                  ("neon", 10, 9, 0), ("neon", 18, 9, 1), ("neon", 29, 11, 6), ("neon", 33, 21, 3),
                  ("neon", 24, 21, 5), ("neon", 9, 27, 2), ("billboard", 14, 13, 1), ("billboard", 26, 13, 2),
                  ("billboard", 29, 2, 0), ("vending", 18, 21, 0), ("vending", 19, 21, 1), ("bin", 24, 17),
                  ("fountain", 27, 30), ("bench", 26, 33), ("bench", 31, 33), ("bikes", 36, 21), ("kiosk", 6, 10),
                  ("signpost", 23, 36), ("car", 13, 19, 4), ("car", 35, 18, 5)],
        "encounters": [("Chimlet", 42, 45, 20), ("Magpix", 42, 45, 15), ("Stalkat", 43, 46, 15),
                       ("Maskling", 42, 45, 22, "night"), ("Rummagoon", 43, 46, 10, "night"),
                       ("Flurrkin", 43, 46, 10, "snow"), ("Frostail", 42, 45, 8, "snow"), ("Zephyrling", 44, 46, 4)],
        "signs": [(19, 36, "AURORA CITY\nCapital of the northern lights."),
                  (8, 10, "AURORA WARDEN HALL\nWarden Lyra - the Starlit Seer."),
                  (34, 13, "ECLIPSE TOWER\n'A new dawn begins in darkness.'")],
        "items": [(41, 3, "Ultra Orb", 2), (4, 36, "Moon Crystal", 1), (40, 32, "Hyper Potion", 2)],
        "npcs": [
            _npc("au_block1", 21, 2, "grunt", "down", hide_if=["beat_vesper1"],
                 text="The road to the Shadow Ruins is closed by order of Lady Vesper."),
            _npc("au_block2", 22, 2, "grunt", "down", hide_if=["beat_vesper1"],
                 text="If you have a problem with that, the Lady is at the top of the Eclipse Tower. Heh."),
            _npc("au_citizen", 18, 27, "girl", "down", wander=True,
                 text=[("beat_vesper1", "The tower's lights went dark! Did someone finally stand up to them?"),
                       (None, "That tower went up in a single month. Purple lights all night, and that humming...")]),
            _npc("au_old", 30, 26, "old", "left",
                 text="When the aurora dances, Maskling come out to play in the park. Harmless. Mostly."),
            _npc("au_reporter", 26, 16, "sailor", "down",
                 text="Aurora Daily here! Rumour says a boy with spiky hair walked into the Eclipse Tower and "
                      "walked out with glowing purple eyes."),
            _npc("kira", 8, 21, "girl", "right", trainer="kira", sight=3,
                 intro="Only the strongest trainers make it this far north. Prove you belong!",
                 after="You'll do. Good luck up there."),
            _npc("vex", 30, 21, "grunt", "down", trainer="vex", sight=2,
                 intro="I'm not Eclipse, I just like the look. Battle!", after="Seriously, I just like purple."),
        ],
    }


def shadow_ruins():
    g = Grid(40, 40)
    g.border("#", 2)
    g.fill(0, 0, 40, 4, "#")
    for (cx, cy, rx, ry) in [(8, 10, 3, 3), (32, 30, 3, 3), (5, 35, 2, 1)]:
        g.ellipse(cx, cy, rx, ry, "~")
    for (cx, cy, rx, ry) in [(14, 34, 4, 2), (26, 26, 6, 3), (5, 16, 2, 3), (34, 22, 3, 4), (13, 25, 2, 3)]:
        g.ellipse(cx, cy, rx, ry, '"', only=".")
    for y in range(6, 38, 4):
        for x in range(4, 37, 6):
            g.put(x, y, "T")
    g.fill(12, 3, 16, 11, "#")
    g.fill(13, 4, 14, 9, ".")
    for x in (13, 26):
        for y in (5, 8, 11):
            g.put(x, y, "T")
    g.scatter("c", 0.02, 91, (2, 4, 36, 34))
    g.path([(19, 39), (19, 30), (8, 30), (8, 20), (31, 20), (31, 10), (19, 10), (19, 0)])
    g.put(20, 2, "#")
    g.fill(18, 36, 6, 1, ",")
    _exits(g, "1", "n", 19, 20)
    _exits(g, "9", "s", 19, 20)
    _clear_line(g, 12, 25, -1, 0, 3)
    _clear_line(g, 34, 15, -1, 0, 2)
    for (x, y) in [(4, 37), (35, 5), (15, 24)]:
        g.put(x, y, ".")
    return {
        "name": "Shadow Ruins", "theme": "ruins", "rows": g.rows(),
        "decor": [("statue", 25, 36), ("statue", 28, 36)],
        "warps": {"9": ("aurora_city", "9"), "1": ("skyreach_summit", "1")},
        "encounters": [("Maskling", 46, 50, 20), ("Wispur", 46, 49, 15), ("Duskmoth", 46, 50, 15),
                       ("Sonarix", 47, 50, 12), ("Chimlet", 46, 49, 8), ("Runeguard", 48, 51, 8),
                       ("Gargrim", 48, 51, 8), ("Phantorch", 48, 51, 6, "night"), ("Masquire", 49, 51, 3)],
        "items": [(4, 37, "Full Heal", 3), (35, 5, "Hyper Potion", 2), (15, 24, "Dusk Crystal", 1)],
        "npcs": [
            _npc("shrine_keeper", 22, 37, "nurse", "left", script="heal_npc"),
            _npc("grunt2", 12, 25, "grunt", "left", trainer="grunt2", sight=3,
                 intro="Halt! The ritual must not be disturbed!", after="When the Shard awakens, the sky will fall."),
            _npc("grunt3", 34, 15, "grunt", "left", trainer="grunt3", sight=2,
                 intro="You again?! Lady Vesper said to stop anyone!", after="...I just wanted a cool cloak."),
            _npc("vesper_ruins", 25, 10, "vesper", "right", hide_if=["beat_vesper"]),
            _npc("rook_ruins", 19, 6, "rook_dark", "down", script="rook_after", hide_if=["rook_left_ruins"]),
            _npc("seal", 19, 2, "seal", "down", text="A wall of dark energy blocks the path to the sky.",
                 hide_if=["beat_rook5"]),
        ],
        "triggers": [{"tiles": [(28, 10), (28, 11)], "script": "ruins_finale", "unless": ["beat_rook5"]}],
    }


def skyreach_summit():
    g = Grid(30, 32)
    g.border("#", 2)
    g.fill(0, 0, 30, 3, "#")
    for (cx, cy, rx, ry) in [(7, 20, 4, 4), (22, 22, 4, 4), (8, 10, 3, 3), (22, 10, 4, 2)]:
        g.ellipse(cx, cy, rx, ry, '"')
    g.scatter("c", 0.04, 101, (2, 3, 26, 27))
    g.ellipse(14, 6, 4, 2, ".")
    g.path([(14, 31), (14, 8)])
    _exits(g, "1", "s", 14, 15)
    return {
        "name": "Skyreach Summit", "theme": "summit", "rows": g.rows(),
        "warps": {"1": ("shadow_ruins", "1")},
        "encounters": [("Zephyrling", 52, 56, 15), ("Stormtalon", 53, 56, 15), ("Auralis", 52, 56, 15),
                       ("Carillune", 53, 56, 10), ("Runeguard", 53, 56, 10), ("Flurrkin", 52, 55, 12),
                       ("Glacimaw", 54, 56, 8), ("Tempestral", 55, 57, 3)],
        "npcs": [
            _npc("aetherion", 14, 5, "legend", "down", script="aetherion", hide_if=["aetherion_done"]),
            _npc("rook_summit", 17, 14, "rook", "left", script="rook_summit"),
            _npc("sage", 11, 24, "ivy", "right", trainer="sage", sight=3,
                 intro="Few reach the summit. Let the sky test you.",
                 after="Aetherion has watched over Aldermere for a thousand years."),
        ],
    }


_BUILDERS = [willowbrook, sunny_meadow, mossveil_forest, brightwater_city, fernhollow, mirewood_marsh, echo_caves,
             tidewater_coast, ironridge_city, dunesea_desert, sunspire_oasis, cinder_volcano, frostpeak_pass,
             aurora_city, shadow_ruins, skyreach_summit]

MAPS = {}
for _b in _BUILDERS:
    MAPS[_b.__name__] = _b()
OUTDOOR = [b.__name__ for b in _BUILDERS]

# every building gets an interior map (keys "in:<map>:<index>")
from .interiors import build_interiors  # noqa: E402
build_interiors(MAPS)

# Encounter rate per step in tall grass
ENCOUNTER_RATE = 0.12

# How far wild levels rise per Sigil in areas that scale with the player (spec "scale": step)
SCALE_TIER_MAX = 4


def tier(sigils):
    return min(SCALE_TIER_MAX, max(0, sigils))


def scaled_levels(spec, lo, hi, sigils):
    step = spec.get("scale", 0)
    if not step:
        return lo, hi
    add = step * tier(sigils)
    return lo + add, hi + add
