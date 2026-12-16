"""World maps, built with a tiny grid-drawing helper.

Tile legend
  .  ground          ,  path            "  tall grass (wild encounters)
  T  tree / pillar   #  cliff / wall    ~  water / void    L  lava
  f  flowers         r  boulder         =  bridge          c  crystal
  F  fence           h  hedge           v  crop field      b  barrel     x  crate
  0-9 edge warp (walking off the map edge on this tile changes map)
Signs, items, NPCs, buildings, decor props and triggers are listed per map with
coordinates. Decor kinds and their footprints live in world_art.PROPS.
"""
import random

WALKABLE = set('.,"f=0123456789')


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


# ---------------------------------------------------------------------------
def willowbrook():
    g = Grid(32, 24)
    g.border("T")
    g.fill(0, 0, 32, 2, "T")
    g.fill(0, 22, 32, 2, "T")
    g.scatter("f", 0.05, 11, (1, 2, 30, 16))
    # river along the south with a wooden bridge
    g.fill(1, 18, 30, 2, "~")
    g.path([(14, 0), (14, 21)])
    g.fill(14, 18, 2, 2, "=")
    # crossroads and paths to the doors
    g.fill(2, 9, 28, 2, ",")
    g.put(6, 8, ",")
    g.put(21, 8, ",")
    g.fill(6, 16, 8, 1, ",")
    g.fill(9, 20, 12, 1, ",")
    # the farmhouse garden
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
    for x in (14, 15):
        g.put(x, 0, "1")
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
                       (None, "Wildlings live in the tall grass. Walk through it and they'll jump out!")]),
            _npc("villager2", 11, 11, "old", "down",
                 text="When I was young, Wardens guarded the four corners of Aldermere.\n"
                      "Earn all four Sigils and the whole region will know your name."),
            _npc("merchant", 20, 13, "hiker", "left",
                 text="Fresh berries, crisp cabbages! ...What, no coins? Ha! Come back when you're a famous trainer.\n"
                      "For orbs and potions, the shop in Fernhollow has everything."),
            _npc("fisher", 19, 20, "sailor", "up",
                 text="Shh! The Bubblops are biting today.\n"
                      "This river runs all the way down to the Aldermere Sea."),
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
    for x in (14, 15):
        g.put(x, 0, "2")
        g.put(x, 35, "1")
    _clear_line(g, 11, 27, 1, 0, 3)
    _clear_line(g, 18, 15, -1, 0, 3)
    g.fill(16, 20, 5, 1, "F")
    return {
        "name": "Sunny Meadow", "theme": "meadow", "rows": g.rows(),
        "decor": [("logs", 6, 17), ("stump", 24, 20), ("haystack", 9, 14)],
        "warps": {"1": ("willowbrook", "1"), "2": ("mossveil_forest", "2")},
        "encounters": [("Fluffin", 2, 5, 35), ("Peeplet", 2, 5, 35), ("Beetlit", 3, 5, 20), ("Zapling", 4, 6, 10)],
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
    g.put(21, 4, "T")
    g.put(19, 2, ".")
    g.put(22, 2, ".")
    for x in (20, 21):
        g.put(x, 0, "3")
    for x in (19, 20):
        g.put(x, 33, "2")
    _clear_line(g, 5, 20, 1, 0, 3)
    _clear_line(g, 34, 9, -1, 0, 3)
    for (x, y) in [(3, 26), (13, 14), (36, 22)]:
        g.ellipse(x, y, 1, 1, ".", only="T")
    return {
        "name": "Mossveil Forest", "theme": "forest", "rows": g.rows(),
        "decor": [("logs", 2, 24), ("stump", 5, 23), ("stump", 13, 29), ("logs", 22, 27)],
        "warps": {"2": ("sunny_meadow", "2"), "3": ("fernhollow", "3")},
        "encounters": [("Beetlit", 6, 9, 20), ("Mossnail", 6, 9, 20), ("Gloomoth", 7, 10, 20), ("Fluffin", 7, 9, 10),
                       ("Peeplet", 7, 9, 10), ("Lumimote", 8, 11, 10), ("Zapling", 8, 10, 10)],
        "signs": [(22, 30, "MOSSVEIL FOREST\nThe Grove Warden watches the northern path.")],
        "items": [(3, 26, "Potion", 2), (13, 14, "Bond Orb", 5), (36, 22, "Super Potion", 1)],
        "npcs": [
            _npc("leo", 5, 20, "bugboy", "right", trainer="leo", sight=3,
                 intro="Bugs are the best! I'll prove it!", after="I'm going to find a Mantiscythe someday."),
            _npc("fern", 34, 9, "ranger", "left", trainer="fern", sight=3,
                 intro="The forest is restless lately. Show me you respect it!",
                 after="Strange people in black cloaks have been seen in the woods..."),
            _npc("ivy", 20, 4, "ivy", "down", trainer="ivy", leader=True, sigil="Leaf Sigil",
                 reward=[("Great Orb", 5)], defeated_pos=(18, 5),
                 intro="I am Ivy, the Grove Warden. No one passes to Fernhollow without proving their bond.\n"
                       "Let the forest judge you!",
                 after="The Leaf Sigil proves your bond with nature. Fernhollow lies just north."),
            _npc("vesper_forest", 19, 2, "vesper", "right", show_if=["beat_ivy"], hide_if=["vesper1"]),
            _npc("rook_forest", 22, 2, "rook", "left", show_if=["beat_ivy"], hide_if=["vesper1"]),
        ],
        "triggers": [{"tiles": [(20, 3)], "script": "forest_vesper", "if": ["beat_ivy"], "unless": ["vesper1"]}],
    }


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
    for y in (6, 7):
        g.put(29, y, "4")
    for x in (14, 15):
        g.put(x, 21, "3")
    g.fill(24, 15, 4, 2, "v")
    g.fill(23, 17, 6, 1, "F")
    for y in (15, 16):
        g.put(23, y, "F")
        g.put(28, y, "F")
    for (x, y) in [(1, 8), (2, 8), (27, 1), (28, 1), (1, 15), (12, 18), (13, 18)]:
        g.put(x, y, "h")
    return {
        "name": "Fernhollow Town", "theme": "meadow", "rows": g.rows(),
        "decor": [("well", 10, 9), ("lamp", 13, 5), ("lamp", 16, 9), ("lamp", 25, 13), ("bench", 17, 9),
                  ("barrels", 20, 4), ("crates", 10, 4), ("planter", 4, 5, 3), ("haystack", 27, 13),
                  ("clothesline", 8, 11), ("mailbox", 21, 11)],
        "warps": {"3": ("mossveil_forest", "3"), "4": ("echo_caves", "4")},
        "buildings": [(5, 2, "heal", None), (15, 2, "shop", None), (22, 8, "house", "fern_house1"),
                      (3, 10, "house", "fern_house2")],
        "signs": [(19, 18, "FERNHOLLOW TOWN\nEast: Echo Caves")],
        "npcs": [
            _npc("fh_old", 20, 15, "old", "left",
                 text="Type matchups matter! FIRE burns GRASS, GRASS drinks WATER, WATER douses FIRE.\n"
                      "VOLT is useless against STONE, and SHADE fears MYSTIC light."),
            _npc("fh_girl", 21, 17, "girl", "down", wander=True,
                 text="The Haven heals your Wildlings for free. You can also reach your Storage Box there!"),
            _npc("fh_kid", 4, 18, "boy", "up", wander=True,
                 text=[("vesper1", "A boy with spiky hair ran east into the caves. He looked really angry."),
                       (None, "I want to be a Warden when I grow up!")]),
            _npc("fh_researcher", 11, 8, "prof", "down",
                 text="I study evolution. When a Wildling grows strong enough, it transforms!\n"
                      "Keep battling and you'll see."),
        ],
    }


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
    for y in (12, 13):
        g.put(0, y, "4")
    for y in (20, 21):
        g.put(43, y, "5")
    _clear_line(g, 20, 5, 0, 1, 2)
    _clear_line(g, 27, 12, 1, 0, 3)
    for (x, y) in [(5, 10), (37, 6), (21, 23), (27, 12)]:
        g.put(x, y, ".")
    return {
        "name": "Echo Caves", "theme": "cave", "rows": g.rows(),
        "warps": {"4": ("fernhollow", "4"), "5": ("tidewater_coast", "5")},
        "encounters": [("Pebblit", 11, 15, 30), ("Echowing", 11, 15, 30), ("Crystite", 13, 16, 10),
                       ("Gloomoth", 12, 14, 15), ("Zapling", 13, 15, 10), ("Bouldrum", 16, 17, 5)],
        "items": [(5, 10, "Super Potion", 1), (37, 6, "Great Orb", 3), (21, 23, "Ether", 1)],
        "npcs": [
            _npc("bruno", 20, 5, "hiker", "down", trainer="bruno", sight=2,
                 intro="Hah! You walked right into my rock zone!", after="These caves echo for miles."),
            _npc("kai", 27, 12, "boy", "right", trainer="kai", sight=3,
                 intro="Who's there?! Oh, a trainer. Let's battle in the dark!",
                 after="Crystites glow when they're happy."),
            _npc("rook_caves", 38, 20, "rook", "left", show_if=["vesper1"], hide_if=["beat_rook3"]),
        ],
        "triggers": [{"tiles": [(35, y) for y in range(2, 25)], "script": "rook_caves", "unless": ["beat_rook3"]}],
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
    for x in (20, 21):
        g.put(x, 0, "6")
    for y in (24, 25):
        g.put(0, y, "5")
    _clear_line(g, 17, 12, 1, 0, 3)
    _clear_line(g, 24, 8, -1, 0, 3)
    for (x, y) in [(4, 8), (27, 30), (13, 14)]:
        g.put(x, y, ".")
    return {
        "name": "Tidewater Coast & Port Saltmere", "theme": "coast", "rows": g.rows(),
        "decor": [("barrels", 15, 20), ("crates", 9, 21), ("lamp", 3, 23), ("lamp", 17, 23), ("lamp", 23, 21),
                  ("boat", 33, 25), ("boat", 37, 19), ("bench", 10, 23), ("cart", 2, 26), ("planter", 3, 21, 4)],
        "warps": {"5": ("echo_caves", "5"), "6": ("cinder_volcano", "6")},
        "encounters": [("Bubblop", 15, 19, 25), ("Pinchell", 15, 19, 25), ("Gustwing", 16, 20, 20),
                       ("Peeplet", 15, 17, 10), ("Zapling", 16, 19, 10), ("Coralisk", 21, 22, 5), ("Hopscarf", 19, 21, 5)],
        "buildings": [(4, 18, "heal", None), (10, 18, "shop", None), (22, 26, "house", "saltmere_house")],
        "signs": [(16, 23, "PORT SALTMERE\nNorth: Cinder Volcano (Tide Warden's permission required)")],
        "items": [(4, 8, "Great Orb", 3), (27, 30, "Revive", 1), (13, 14, "Super Potion", 2)],
        "npcs": [
            _npc("finn", 17, 12, "sailor", "right", trainer="finn", sight=3,
                 intro="Ahoy! Ready to get soaked?", after="The sea's calm today. Too calm."),
            _npc("nia", 24, 8, "swimmer", "left", trainer="nia", sight=3,
                 intro="I just got out of the water. Let's warm up with a battle!",
                 after="Gustwings ride the sea breeze all day."),
            _npc("gus", 35, 22, "sailor", "left", trainer="gus", sight=4,
                 intro="You scared off the fish! Now you owe me a battle!",
                 after="I once hooked a Coralisk the size of a boat. Honest!"),
            _npc("salt_sailor", 13, 25, "sailor", "up",
                 text=[("beat_rook4", "That spiky-haired kid... I heard he went north to the ruins. Be careful."),
                       (None, "A boy with spiky hair came through here asking about the Shadow Ruins.\n"
                              "A woman in a dark cloak was with him. Gave me the chills.")]),
            _npc("salt_kid", 17, 28, "boy", "left", wander=True,
                 text="Captain Marlow is the Tide Warden. He guards the road to the volcano!"),
            _npc("marlow", 20, 3, "marlow", "down", trainer="marlow", leader=True, sigil="Wave Sigil",
                 reward=[("Super Potion", 3)], defeated_pos=(18, 4),
                 intro="Har har! I'm Captain Marlow, the Tide Warden!\n"
                       "The volcano road is dangerous. Show me you can weather a storm!",
                 after="The Wave Sigil suits you. Cinder Volcano lies north - mind the heat!"),
        ],
    }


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
    for x in (19, 20):
        g.put(x, 0, "7")
        g.put(x, 39, "6")
    _clear_line(g, 14, 16, 0, 1, 2)
    _clear_line(g, 33, 12, -1, 0, 2)
    for (x, y) in [(4, 32), (35, 29), (6, 8)]:
        g.ellipse(x, y, 1, 1, ".", only="rT#L")
    return {
        "name": "Cinder Volcano", "theme": "volcano", "rows": g.rows(),
        "decor": [("campfire", 27, 36), ("tent", 21, 37), ("barrels", 21, 31)],
        "warps": {"6": ("tidewater_coast", "6"), "7": ("frostpeak_pass", "7")},
        "encounters": [("Magmite", 21, 25, 30), ("Cinderwing", 22, 26, 15), ("Pebblit", 21, 24, 15),
                       ("Bouldrum", 25, 27, 10), ("Echowing", 22, 25, 15), ("Voltaur", 26, 27, 5)],
        "buildings": [(22, 32, "heal", None)],
        "signs": [(26, 37, "CINDER VOLCANO\nHaven Camp - rest before the climb.")],
        "items": [(4, 32, "Hyper Potion", 1), (35, 29, "Ultra Orb", 2), (6, 8, "Revive", 1)],
        "npcs": [
            _npc("grunt1", 14, 16, "grunt", "down", trainer="grunt1", sight=2,
                 intro="Hey! The Eclipse Circle is busy here. Scram, kid!",
                 after="The boss gave that spiky kid something special... heh."),
            _npc("rex", 33, 12, "hiker", "left", trainer="rex", sight=2,
                 intro="Feel the heat of my flames!", after="Volcadons sleep inside the crater, they say."),
            _npc("rook_volcano", 8, 21, "rook_dark", "down", show_if=["beat_rook3"], hide_if=["beat_rook4"]),
            _npc("pyra", 19, 3, "pyra", "down", trainer="pyra", leader=True, sigil="Flame Sigil",
                 reward=[("Ultra Orb", 3)], defeated_pos=(17, 5),
                 intro="I'm Pyra, the Ember Warden. The peak beyond is no place for the weak-willed.\n"
                       "Let's see if your spirit burns hot enough!",
                 after="Frostpeak Pass lies beyond. Glacia is waiting - and she's cold as ice."),
        ],
        "triggers": [{"tiles": [(x, 23) for x in range(2, 38)], "script": "rook_volcano", "if": ["beat_rook3"],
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
    for x in (19, 20):
        g.put(x, 0, "8")
        g.put(x, 39, "7")
    _clear_line(g, 34, 22, -1, 0, 3)
    _clear_line(g, 16, 13, 0, 1, 3)
    for (x, y) in [(4, 10), (36, 30), (24, 14)]:
        g.ellipse(x, y, 1, 1, ".", only="Tr")
    return {
        "name": "Frostpeak Pass", "theme": "snow", "rows": g.rows(),
        "decor": [("campfire", 19, 32), ("snowman", 12, 30), ("snowman", 27, 30), ("tent", 10, 30),
                  ("lamp", 21, 36), ("lamp", 13, 36), ("barrels", 18, 34)],
        "warps": {"7": ("cinder_volcano", "7"), "8": ("shadow_ruins", "8")},
        "encounters": [("Snowpuff", 27, 31, 25), ("Frostling", 27, 31, 25), ("Bouldrum", 28, 32, 15),
                       ("Gustwing", 28, 31, 10), ("Hopscarf", 29, 32, 10), ("Stormtalon", 32, 33, 5),
                       ("Glacimaw", 34, 34, 3)],
        "buildings": [(22, 31, "heal", None), (13, 31, "shop", None)],
        "signs": [(26, 36, "FROSTPEAK LODGE\nNorth: Shadow Ruins")],
        "items": [(4, 10, "Hyper Potion", 2), (36, 30, "Ultra Orb", 3), (24, 14, "Ether", 2)],
        "npcs": [
            _npc("hana", 34, 22, "girl", "left", trainer="hana", sight=3,
                 intro="Fresh powder and a fresh opponent!", after="Snowpuffs roll all the way down the slope."),
            _npc("odo", 16, 13, "hiker", "down", trainer="odo", sight=3,
                 intro="The summit's my goal! You're just a pebble on the path!",
                 after="I've heard the sky above the ruins is sealed by something dark."),
            _npc("lodge_keeper", 21, 28, "old", "down",
                 text="Brrr! The Frost Warden Glacia guards the road to the Shadow Ruins.\n"
                      "Lately strange purple light has been glowing up there..."),
            _npc("glacia", 19, 3, "glacia", "down", trainer="glacia", leader=True, sigil="Frost Sigil",
                 reward=[("Hyper Potion", 3), ("Revive", 2)], defeated_pos=(16, 4),
                 intro="I am Glacia, the Frost Warden. A cloaked woman and a boy with burning eyes passed here.\n"
                       "They carried something wicked. If you mean to follow, prove your strength!",
                 after="Go. The Shadow Ruins lie north. Save your friend - before the Shard consumes him."),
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
    for x in (19, 20):
        g.put(x, 0, "9")
        g.put(x, 39, "8")
    _clear_line(g, 12, 25, -1, 0, 3)
    _clear_line(g, 34, 15, -1, 0, 2)
    for (x, y) in [(4, 37), (35, 5), (15, 24)]:
        g.put(x, y, ".")
    return {
        "name": "Shadow Ruins", "theme": "ruins", "rows": g.rows(),
        "decor": [("statue", 25, 36), ("statue", 28, 36)],
        "warps": {"8": ("frostpeak_pass", "8"), "9": ("skyreach_summit", "9")},
        "encounters": [("Wispur", 33, 37, 25), ("Duskmoth", 33, 37, 20), ("Sonarix", 34, 38, 20),
                       ("Auralis", 35, 38, 10), ("Runeguard", 36, 39, 5), ("Phantorch", 38, 39, 5),
                       ("Crystite", 34, 37, 15)],
        "items": [(4, 37, "Full Heal", 3), (35, 5, "Hyper Potion", 2), (15, 24, "Revive", 2)],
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
    for x in (14, 15):
        g.put(x, 31, "9")
    return {
        "name": "Skyreach Summit", "theme": "summit", "rows": g.rows(),
        "warps": {"9": ("shadow_ruins", "9")},
        "encounters": [("Stormtalon", 40, 44, 20), ("Auralis", 40, 44, 20), ("Voltaur", 40, 44, 15),
                       ("Glacimaw", 40, 44, 15), ("Phantorch", 40, 44, 10), ("Runeguard", 41, 44, 10),
                       ("Mantiscythe", 40, 43, 10)],
        "npcs": [
            _npc("aetherion", 14, 5, "legend", "down", script="aetherion", hide_if=["aetherion_done"]),
            _npc("rook_summit", 17, 14, "rook", "left", script="rook_summit"),
            _npc("sage", 11, 24, "ivy", "right", trainer="sage", sight=3,
                 intro="Few reach the summit. Let the sky test you.",
                 after="Aetherion has watched over Aldermere for a thousand years."),
        ],
    }


_BUILDERS = [willowbrook, sunny_meadow, mossveil_forest, fernhollow, echo_caves, tidewater_coast,
             cinder_volcano, frostpeak_pass, shadow_ruins, skyreach_summit]

MAPS = {}
for _b in _BUILDERS:
    MAPS[_b.__name__] = _b()

# Encounter rate per step in tall grass
ENCOUNTER_RATE = 0.12
