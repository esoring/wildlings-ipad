"""Rooms behind every door.

build_interiors(MAPS) adds one map per building, keyed "in:<map>:<index>".
Rooms are generated from a template per building kind (haven, mart, house,
lab, apartment lobby, office tower, cafe, station, museum, Warden Hall,
factory, observatory, hut, adobe and the Eclipse Tower) and filled with the
people, gifts and notes listed in INFO.

Room legend: '#' wall, '.' floor, ':' rug, '0' the way out (bottom wall).
Decor entries are (kind, x, y, var[, inspect]) where inspect is a text, a
list of (flag, text) pairs, or "script:<name>".
"""

SIZES = {"house": (5, 4), "heal": (5, 4), "shop": (5, 4), "lab": (7, 4), "apartment": (5, 5), "tower": (6, 6),
         "mart": (5, 4), "haven2": (5, 4), "station": (7, 4), "cafe": (4, 3), "museum": (7, 5), "hall": (7, 5),
         "factory": (8, 5), "observatory": (6, 5), "hut": (4, 3), "adobe": (5, 4)}

PLACE = {"willowbrook": "Willowbrook", "brightwater_city": "Brightwater", "fernhollow": "Fernhollow",
         "mirewood_marsh": "Mirewood", "tidewater_coast": "Port Saltmere", "ironridge_city": "Ironridge",
         "sunspire_oasis": "Sunspire", "cinder_volcano": "Volcano Camp", "frostpeak_pass": "Frostpeak Lodge",
         "aurora_city": "Aurora", "dunesea_desert": "Dunesea"}

HAVEN_BOARD = ("HAVEN NOTICE BOARD\n"
               "- The PC opens your Storage Box. Choose a stored Wildling and pick SUMMARY to inspect it.\n"
               "- Full team? New catches go straight to the Box.\n"
               "- Healing here makes this Haven your safe spot if all your Wildlings faint.")
MART_POSTER = ("WEEKLY DEALS!\nBuy 10 Bond Orbs and get a Great Orb for free.\n"
               "Every Mart stocks something special - check them all!")
WEATHER_NOTE = ("A weather chart:\nRAIN - Water moves x1.5, Fire moves x0.5.\nSUN - Fire moves x1.5.\n"
                "STORM - Volt moves x1.5.  SNOW - Frost moves x1.5.\nSAND - Stone and Earth x1.3.  "
                "FOG - Spirit moves stronger.")
TYPE_NOTE = ("A worn notebook:\n'FIRE beats GRASS, FROST, BUG and METAL. WATER beats FIRE, STONE and EARTH. "
             "GRASS beats WATER, STONE and EARTH. VOLT beats WATER, GALE and METAL - but EARTH shrugs it off "
             "completely!'")
NIGHT_NOTE = ("'Night Watch Journal'\nAfter dusk, SHADE and SPIRIT Wildlings come out far more often, and their "
              "moves hit harder. Bugs and plants mostly go to sleep.")
EVOLVE_NOTE = ("'Evolution, a Primer'\nMost Wildlings evolve at a certain level. Some only evolve by day or by "
               "night, and some need a Crystal. A Wildling's summary page tells you how it evolves.")


class Room:
    def __init__(self, w, h, floor="wood", wall="cream", rug="red"):
        self.w, self.h = w, h
        self.g = [["#"] * w for _ in range(h)]
        for y in range(2, h - 1):
            for x in range(1, w - 1):
                self.g[y][x] = "."
        self.g[h - 1][w // 2] = "0"
        self.floor, self.wall, self.rug = floor, wall, rug
        self.court = None
        self.decor, self.npcs, self.items, self.triggers = [], [], [], []
        self.spots = []
        self.music = "indoor"

    @property
    def entry(self):
        return (self.w // 2, self.h - 2)

    def fill(self, x, y, w, h, ch):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.g[yy][xx] = ch

    def add(self, kind, x, y, var=0, inspect=None):
        self.decor.append((kind, x, y, var, inspect) if inspect is not None else (kind, x, y, var))

    def person(self, id_, x, y, look, d="down", **kw):
        n = {"id": id_, "x": x, "y": y, "look": look, "dir": d}
        n.update(kw)
        self.npcs.append(n)
        return n

    def rows(self):
        return ["".join(r) for r in self.g]


# ---------------------------------------------------------------------------
# templates
def t_haven(info):
    r = Room(13, 10, "tile", info.get("wall", "mint"), "rose")
    r.music = "haven"
    r.add("bulletin", 2, 0, 0, HAVEN_BOARD)
    r.add("clock", 6, 0)
    r.add("iwindow", 9, 0)
    r.add("plant", 1, 2, 0)
    r.add("plant", 3, 2, 1)
    r.add("healer", 7, 2)
    r.add("counter5", 4, 3, 1)
    r.add("pc", 11, 2, 0, "script:pc")
    r.add("sofa", 1, 6, 1)
    r.add("plant", 11, 8, 0)
    r.fill(5, 4, 3, 5, ":")
    r.person(info["id"] + "_nurse", 6, 2, "nurse", "down", script="haven_nurse")
    r.spots = [(10, 5), (3, 7), (9, 7)]
    return r


def t_mart(info):
    r = Room(13, 9, "tile", info.get("wall", "blue"), "blue")
    r.add("iwindow", 4, 0)
    r.add("poster", 7, 0, 3, MART_POSTER)
    r.add("poster", 9, 0, 1, MART_POSTER)
    r.add("counter", 2, 3, 0)
    r.add("fridge", 10, 2, 1, "A cooler full of fizzy berry soda. Sadly, it's not for sale to trainers on the job.")
    r.add("fridge", 11, 2, 5, "A cooler full of fizzy berry soda. Sadly, it's not for sale to trainers on the job.")
    r.add("shelf", 6, 4, 0, "Shelves stacked with orbs, potions and sprays.")
    r.add("shelf", 9, 4, 1, "Shelves stacked with orbs, potions and sprays.")
    r.add("shelf", 9, 6, 2, "Shelves stacked with orbs, potions and sprays.")
    r.add("plant", 1, 7, 0)
    r.person(info["id"] + "_clerk", 3, 2, "clerk", "down", script="clerk", place=info["outer"])
    r.spots = [(8, 5), (11, 7)]
    return r


def _house_a(r, info):
    r.add("iwindow", 2, 0)
    r.add("painting", 5, 0, info.get("art", 0))
    r.add("clock", 8, 0)
    r.add("bookshelf", 1, 2, 0, info.get("books", EVOLVE_NOTE))
    r.add("dresser", 6, 2, info.get("art", 0))
    r.add("bed", 9, 2, info.get("art", 0) + 1)
    r.add("itable", 4, 5, info.get("art", 0))
    r.add("stool", 3, 5)
    r.add("stool", 6, 5)
    r.add("plant", 1, 7)
    r.add("lamp_in", 9, 7)
    r.fill(3, 4, 5, 3, ":")
    r.spots = [(7, 4), (2, 5), (8, 6)]


def _house_b(r, info):
    r.add("hearth", 4, 0)
    r.add("iwindow", 7, 0)
    r.add("bed", 1, 2, info.get("art", 0) + 3)
    r.add("dresser", 2, 2, info.get("art", 0) + 2)
    r.add("tv", 6, 2, 0, "script:tv")
    r.add("bookshelf", 8, 2, 1, info.get("books", TYPE_NOTE))
    r.add("sofa", 5, 4, info.get("art", 0) + 1)
    r.add("itable", 2, 6, 1)
    r.add("plant", 9, 7, 1)
    r.fill(4, 5, 4, 2, ":")
    r.spots = [(3, 4), (8, 5), (7, 7)]


def _house_c(r, info):
    r.add("iwindow", 6, 0)
    r.add("shelfwall", 1, 0, 0)
    r.add("poster", 9, 0, info.get("art", 0) + 2)
    r.add("fridge", 1, 2, 3, info.get("fridge", "Leftover berry pie. It smells wonderful."))
    r.add("stove", 2, 2)
    r.add("counter", 3, 2, 4)
    r.add("bed", 9, 2, info.get("art", 0) + 4)
    r.add("itable", 6, 5, 3)
    r.add("stool", 5, 5)
    r.add("stool", 8, 5)
    r.add("aquarium", 1, 6, 0, "Little fish dart between the water plants.")
    r.add("plant", 9, 7, 0)
    r.spots = [(4, 4), (7, 3), (3, 7)]


def t_house(info):
    r = Room(11, 9, "wood", info.get("wall", "cream"), info.get("rug", "red"))
    (_house_a, _house_b, _house_c)[info.get("layout", 0) % 3](r, info)
    return r


def t_home(info):
    r = Room(11, 9, "wood", "cream", "green")
    r.add("iwindow", 2, 0)
    r.add("painting", 5, 0, 0, "A watercolour of Willowbrook in spring. Mom painted it.")
    r.add("poster", 4, 0, 4, "A poster of the four Wardens of the old days. Someone has added four more with a pen.")
    r.add("fridge", 1, 2, 2, "There's a bowl of berries and a note: 'Eat something, {player}! - Mom'")
    r.add("stove", 2, 2)
    r.add("tv", 5, 2, 0, "script:tv")
    r.add("bookshelf", 7, 2, 0, EVOLVE_NOTE)
    r.add("bed", 9, 2, 0, "script:bed")
    r.add("itable", 2, 5, 0)
    r.add("stool", 1, 5)
    r.add("stool", 4, 5)
    r.add("plant", 1, 7, 1)
    r.add("lamp_in", 9, 7)
    r.fill(4, 3, 3, 2, ":")
    r.person("home_mom", 6, 5, "mom", "left", script="home_mom")
    return r


def t_lab(info):
    r = Room(15, 10, "lab", "white", "blue")
    r.add("screen", 6, 0, 0, "A chart of Wildling sightings. Lines climb steeply at night and in bad weather.")
    r.add("poster", 5, 0, 2, TYPE_NOTE)
    r.add("iwindow", 11, 0)
    r.add("bookshelf", 1, 2, 0, EVOLVE_NOTE)
    r.add("bookshelf", 3, 2, 1, NIGHT_NOTE)
    r.add("pc", 9, 2, 0, "Prof. Hawthorne's research notes: 'Eight Wardens, eight Sigils. The bond between trainer "
                         "and Wildling grows with every battle they share.'")
    r.add("machine", 10, 2, 0, "A Wildling analyzer. It hums quietly.")
    r.add("machine", 12, 2, 0, "A Wildling analyzer. It hums quietly.")
    r.add("orbtable", 6, 4, 1, "Three empty orb stands. This is where the starter Wildlings waited for their partners.")
    r.add("desk", 2, 6, 0)
    r.add("workbench", 11, 6)
    r.add("plant", 1, 8)
    r.add("plant", 13, 8, 1)
    r.spots = [(4, 4), (10, 5), (5, 7)]
    return r


def t_apartment(info):
    style = info.get("style", "cream")
    wall = {"brick": "brick", "cream": "cream", "blue": "blue", "mint": "mint", "rose": "rose", "grey": "stone",
            "violet": "purple", "sand": "sand"}.get(style, "cream")
    r = Room(13, 9, "marble" if style not in ("grey", "brick") else "wood", wall, info.get("rug", "brown"))
    r.add("mailboxes", 1, 0, 0, "Rows of little mailboxes. One label reads 'Out catching Wildlings - back soon!'")
    r.add("elevator", 5, 0, 0, "The elevator to the apartments upstairs. Residents only!")
    r.add("stairs", 9, 0, 0, "The stairs lead up to private apartments.")
    r.add("plant", 1, 2)
    r.add("plant", 11, 2, 1)
    r.add("sofa", 1, 5, info.get("art", 1))
    r.add("lamp_in", 3, 5)
    r.add("bulletin", 3, 0, 0, info.get("board", "RESIDENTS' BOARD\n'Lost: one Nibbit. Answers to Mister "
                                                  "Crumbs. Likes cheese.'"))
    r.fill(4, 4, 5, 3, ":")
    r.spots = [(9, 4), (3, 3), (10, 6)]
    return r


def t_tower(info):
    r = Room(15, 10, "marble", "white" if info.get("style") != "gold" else "cream", "gold")
    r.add("elevator", 1, 0)
    r.add("screen", 9, 0, 0, "Stock prices, weather, and a commercial for Swift Orbs. 'Be FIRST!'")
    r.add("elevator", 12, 0)
    r.add("painting", 4, 0, 2)
    r.add("plant", 4, 2)
    r.add("plant", 10, 2, 1)
    r.add("counter5", 5, 3, 2)
    r.add("sofa", 1, 6, 1)
    r.add("sofa", 12, 6, 1)
    r.add("plant", 1, 8, 1)
    r.add("plant", 13, 8)
    r.fill(6, 4, 3, 5, ":")
    r.person(info["id"] + "_desk", 7, 2, "clerk", "down",
             text=info.get("desk_text", "Welcome! Visitors may wait in the lobby. The offices upstairs are "
                                        "closed to the public."))
    r.spots = [(3, 4), (11, 4), (10, 7)]
    return r


def t_cafe(info):
    r = Room(12, 9, "wood", info.get("wall", "rose"), "brown")
    r.add("shelfwall", 3, 0, 1, "Jars of coffee beans and tea leaves from all over Aldermere.")
    r.add("iwindow", 5, 0)
    r.add("iwindow", 8, 0)
    r.add("coffee", 1, 2, 0, "The espresso machine hisses happily.")
    r.add("counter", 2, 3, 0)
    r.add("cafetable", 7, 4, 1)
    r.add("cafetable", 9, 4, 3)
    r.add("cafetable", 7, 6, 5)
    r.add("cafetable", 9, 6, 2)
    r.add("plant", 10, 2)
    r.add("plant", 1, 7, 1)
    r.spots = [(3, 2), (8, 5), (10, 7)]     # the first resident works behind the counter
    return r


def t_station(info):
    r = Room(17, 10, "tile", "blue", "blue")
    r.add("ticket", 1, 2, 0, "A ticket machine. The trains are down for repairs - but the Skyglider counter is open!")
    r.add("ticket", 2, 2, 0, "A ticket machine. The trains are down for repairs - but the Skyglider counter is open!")
    r.add("clock", 8, 0)
    r.add("screen", 12, 0, 0, "DEPARTURES\nSkyglider - any visited town - ON TIME\nTrain to Ironridge - DELAYED\n"
                              "Train to Aurora City - CANCELLED (snow)")
    r.add("poster", 4, 0, 1, "SKYGLIDER RENTAL\nFly to any town you have visited! Open the Region Map and pick a "
                             "place. For trainers with two Sigils or more.")
    r.add("counter5", 6, 3, 2)
    r.add("bench_in", 2, 6)
    r.add("bench_in", 12, 6)
    r.add("plant", 15, 2)
    r.add("plant", 15, 8, 1)
    r.add("plant", 1, 8)
    r.fill(7, 4, 3, 5, ":")
    r.person(info["id"] + "_master", 8, 2, "clerk", "down", script="station_master")
    r.spots = [(5, 5), (11, 5), (14, 7)]
    return r


def t_museum(info):
    r = Room(19, 11, "marble", "stone", "red")
    r.add("painting", 2, 0, 0, "'Sunset over Skyreach' - an old painting of the northern peaks.")
    r.add("painting", 6, 0, 2, "'The Guardian of the Sky' - a radiant winged Wildling spreads its wings over "
                               "Aldermere. The plaque reads: AETHERION.")
    r.add("painting", 11, 0, 1, "'The First Voyage' - the founders of Port Saltmere arrive by sea.")
    r.add("painting", 15, 0, 3, "'Portrait of the First Wardens'. There were only four of them back then.")
    r.add("display", 2, 2, 0, "A fossil skull of an ancient Wildling. Its teeth are as long as your fingers!")
    r.add("display", 4, 2, 4, "A golden feather said to have fallen from Aetherion itself.")
    r.add("display", 14, 2, 2, "An antique orb made of glass and brass, over 300 years old.")
    r.add("display", 16, 2, 3, "Crystals glow with trapped elements. Touching the right Wildling with one can make it "
                               "evolve.")
    r.add("fossil", 8, 3, 0, "The skeleton of a Dunewyrm, found in the Dunesea Desert. The guide says it is still "
                             "growing - very, very slowly.")
    for x in (7, 8, 9, 10):
        r.add("rope", x, 4)
    r.add("display", 5, 6, 1, [("vesper1", "The Umbral Shard exhibit. 'A dark stone that whispers what you want to "
                                           "hear. Its shards were scattered and sealed long ago.' One sliver is "
                                           "missing from the case..."),
                               (None, "The Umbral Shard exhibit. 'A dark stone that whispers what you want to hear. "
                                      "Its shards were scattered and sealed long ago.'")])
    r.add("display", 13, 6, 5, "An ancient map. It marks four sacred places: a SUN SHRINE in the desert, a STAR "
                               "DOME in the north, the SHADOW RUINS... and a peak above the clouds.")
    r.add("plant", 1, 9)
    r.add("plant", 17, 9, 1)
    r.spots = [(16, 7), (3, 8), (11, 7)]
    return r


HALLS = {
    "bw_hall": {"warden": "juno", "court": "volt", "wall": "blue", "var": 0,
                "trainers": [("hall_bw1", "worker", 5, 10, "right", "Watch your step! These floors carry 10,000 volts!",
                              "Okay, maybe 100 volts. It's a nice floor."),
                             ("hall_bw2", "girl", 9, 6, "left", "Juno is my idol! You'll have to get past me first!",
                              "Juno's going to zap you good. Just saying.")],
                "guide": "Juno uses VOLT Wildlings. EARTH moves hit them hard, and EARTH types ignore VOLT attacks "
                         "completely! GRASS types resist them too."},
    "ir_hall": {"warden": "forge", "court": "metal", "wall": "metal", "var": 1,
                "trainers": [("hall_ir1", "hiker", 5, 10, "right", "Clang! You've entered the forge. Feel the heat!",
                              "Bent like a horseshoe..."),
                             ("hall_ir2", "worker", 9, 6, "left", "My Wildlings are built tougher than tank armor!",
                              "Hmm. Need more rivets.")],
                "guide": "Forge's METAL Wildlings shrug off most attacks. FIRE, EARTH and BRAWL moves melt, crack "
                         "and dent them!"},
    "au_hall": {"warden": "lyra", "court": "mystic", "wall": "night", "var": 2,
                "trainers": [("hall_au1", "lady", 5, 10, "right", "I foresaw your arrival. I also foresaw my victory!",
                              "...I should get my crystal ball checked."),
                             ("hall_au2", "lady", 9, 6, "left", "The stars whisper your name. They say you'll lose!",
                              "The stars were wrong. Again.")],
                "guide": "Lyra trusts MYSTIC and SHADE Wildlings. BUG and SHADE moves work wonders on MYSTIC types. "
                         "Bring something sturdy!"},
}
WARDENS = {
    "juno": dict(look="juno", sigil="Volt Sigil", reward=[("Great Orb", 3), ("Spark Crystal", 1)],
                 intro="Bzzt! I'm Juno, the Volt Warden of Brightwater! This whole city runs on electricity - and so "
                       "does my team.\nLet's light this place up!",
                 after="Shocking! You earned the Volt Sigil. Here, take a Spark Crystal - some Wildlings evolve "
                       "when it crackles near them."),
    "forge": dict(look="forge", sigil="Iron Sigil", reward=[("Ultra Orb", 2), ("Super Potion", 3)],
                  intro="I'm Forge, the Metal Warden. Steel is honest: it doesn't bend for anyone.\n"
                        "Show me your mettle, kid!",
                  after="Hammered flat. The Iron Sigil is yours - you've earned every bit of it."),
    "lyra": dict(look="lyra", sigil="Starlit Sigil", reward=[("Hyper Potion", 3), ("Moon Crystal", 1)],
                 intro="I am Lyra, the Starlit Seer. I saw this battle in the stars... but not how it ends.\n"
                       "Show me!",
                 after="The stars were right about you. Take the Starlit Sigil - its light can pierce the barrier "
                       "around the Eclipse Tower."),
}


def t_hall(info):
    h = HALLS[info["id"]]
    r = Room(15, 16, "arena", h["wall"], "gold")
    r.court = h["court"]
    r.music = "hall"
    for x in (3, 11):
        r.add("banner_in", x, 0, h["var"])
    r.add("banner_in", 7, 0, h["var"])
    r.add("statue", 5, 2)
    r.add("statue", 9, 2)
    for (x, y) in ((1, 5), (13, 5), (1, 10), (13, 10)):
        r.add("plant", x, y, (x + y) % 2)
    w = WARDENS[h["warden"]]
    r.person(h["warden"], 7, 3, w["look"], "down", trainer=h["warden"], leader=True, sigil=w["sigil"],
             reward=w["reward"], defeated_pos=(6, 3), intro=w["intro"], after=w["after"], boss=True)
    for (tid, look, x, y, d, intro, after) in h["trainers"]:
        r.person(tid, x, y, look, d, trainer=tid, sight=3, intro=intro, after=after)
    r.person(info["id"] + "_guide", 9, 13, "ranger", "left", text=h["guide"])
    return r


def t_factory(info):
    r = Room(19, 14, "metal", "metal", "brown")
    r.music = "eclipse"
    r.add("screen", 2, 0, 1, [("beat_corvin", "The screen is dark now."),
                              (None, "PROJECT ECLIPSE ENGINE - 97% complete. Destination: AURORA CITY.")])
    r.add("poster", 14, 0, 3, "SAFETY FIRST! 214 days without an accident. (Someone crossed out the number.)")
    r.add("engine", 8, 2, 0, [("beat_corvin", "The Eclipse Engine is cold and silent. Forge's crew is taking it "
                                              "apart bolt by bolt."),
                              (None, "The Eclipse Engine. A purple light pulses inside, and the air tastes like "
                                     "metal.")])
    r.add("server", 1, 2, 1)
    r.add("server", 17, 2, 1)
    r.add("conveyor", 2, 5)
    r.add("conveyor", 2, 8)
    r.add("machine", 13, 5)
    r.add("machine", 15, 5, 1)
    r.add("crates", 2, 11)
    r.add("barrels", 15, 11)
    r.add("workbench", 12, 9)
    r.person("corvin", 9, 4, "corvin", "down", script="corvin", hide_if=["beat_corvin"])
    r.person("grunt_f1", 6, 10, "grunt", "right", trainer="grunt_f1", sight=3,
             intro="Intruder in the Ironworks! Get 'em!", after="The Admin's gonna have my badge for this...")
    r.person("grunt_f2", 12, 7, "grunt", "left", trainer="grunt_f2", sight=3,
             intro="Nobody gets near the Engine. Nobody!", after="Fine. Go see Corvin. He'll flatten you.")
    r.person("ir_factory_worker", 3, 12, "worker", "up",
             text=[("beat_corvin", "We're free! Forge says we can have the rest of the week off. Woohoo!"),
                   (None, "They locked us in here to build that awful machine... Please, stop them!")])
    r.person("ir_factory_worker2", 16, 9, "worker", "left",
             text=[("beat_corvin", "Take this as thanks. Ironridge never forgets a friend."),
                   (None, "Psst... Admin Corvin uses METAL and STONE Wildlings. FIRE and WATER moves, kid!")],
             gift={"item": "Spark Crystal", "n": 1, "need": ("flag", "beat_corvin"),
                   "lack": "Psst... Admin Corvin uses METAL and STONE Wildlings. FIRE and WATER moves, kid!",
                   "ask": "You stopped Corvin! Take this Spark Crystal. I found it in the scrap pile.",
                   "after": "Ironridge never forgets a friend."})
    return r


def t_observatory(info):
    r = Room(13, 11, "carpet", "night", "purple")
    r.add("iwindow", 2, 0, 0)
    r.add("painting", 9, 0, 2, "A star chart shaped like a great bird with crescent wings.")
    r.add("bookshelf", 1, 2, 1, NIGHT_NOTE)
    r.add("telescope", 5, 2, 0, "script:telescope")
    r.add("pc", 10, 2, 1, "STAR LOG: 'The Moon Crystal glows when certain Wildlings are near it at night. Starlet "
                          "and the moon have an old friendship...'")
    r.add("plant", 11, 9)
    r.add("plant", 1, 9, 1)
    r.add("lamp_in", 11, 5)
    r.fill(4, 5, 5, 4, ":")
    r.person("noctyra", 6, 5, "legend:Noctyra", "down", script="noctyra", show_if=["beat_rook5"],
             hide_if=["noctyra_done"])
    r.person("au_astronomer", 9, 5, "prof", "left",
             text="At night the aurora makes MYSTIC and SPIRIT Wildlings restless. Moonlit Orbs catch them easily.",
             gift={"item": "Moonlit Orb", "n": 3, "ask": "A fellow night owl! Take these Moonlit Orbs. They shine "
                                                       "brightest under the stars - and in caves.",
                   "after": "At night the aurora makes MYSTIC and SPIRIT Wildlings restless."})
    return r


def t_hut(info):
    r = Room(9, 8, "plank", "wood", "green")
    r.add("shelfwall", 1, 0, 2, "Jars of dried herbs, mushrooms and... is that a Croakle tongue?")
    r.add("iwindow", 5, 0, 0)
    r.add("cauldron", 4, 3, 0, "A bubbling green brew. It smells like mint and swamp.")
    r.add("bed", 7, 2, 2)
    r.add("barrels", 1, 5)
    r.add("plant", 7, 6, 1)
    r.spots = [(2, 3), (6, 5)]
    return r


def t_adobe(info):
    r = Room(11, 8, "sand", "sand", info.get("rug", "teal"))
    r.add("iwindow", 2, 0)
    r.add("painting", 6, 0, 0)
    r.add("plant", 1, 2)
    r.add("dresser", 6, 2, 3)
    r.add("bed", 9, 2, info.get("art", 3))
    r.add("itable", 4, 4, 3)
    r.add("plant", 1, 6, 1)
    r.fill(3, 3, 4, 3, ":")
    r.spots = [(7, 4), (2, 4), (8, 6)]
    return r


def t_eclipse(info):
    r = Room(17, 20, "dark", "purple", "purple")
    r.music = "eclipse"
    for x in range(1, 16):
        if x != 2:
            r.g[7][x] = "#"
        if x != 14:
            r.g[13][x] = "#"
    r.add("banner_in", 5, 0, 2)
    r.add("banner_in", 13, 0, 2)
    r.add("screen", 10, 0, 1, "A broadcast loops: 'A NEW DAWN BEGINS IN DARKNESS.'")
    r.add("engine", 7, 2, 0, [("beat_vesper1", "The engine is silent. Its purple core has gone grey."),
                              (None, "A second Eclipse Engine, bigger than the one in Ironridge. It's pulling light "
                                     "out of the sky itself...")])
    for x in (1, 2, 14, 15):
        r.add("server", x, 2, 1)
    r.add("desk", 4, 9, 1)
    r.add("desk", 10, 9, 1)
    r.add("machine", 12, 11, 1)
    r.add("server", 1, 14, 1)
    r.add("server", 15, 16, 1)
    r.add("machine", 1, 16, 1)
    r.person("vesper_t", 8, 4, "vesper", "down", hide_if=["beat_vesper1"])
    r.triggers.append({"tiles": [(x, 6) for x in range(1, 16)], "script": "vesper_tower", "unless": ["beat_vesper1"]})
    r.person("nyx2", 2, 8, "nyx", "down", trainer="nyx2", sight=2, defeated_pos=(3, 8),
             intro="You again! The marsh was just a rehearsal, brat. This tower is the real show!",
             after="Go on up. Lady Vesper will finish what I couldn't.")
    r.person("corvin2", 14, 14, "corvin", "down", trainer="corvin2", sight=2, defeated_pos=(15, 14),
             intro="So the factory brat climbs the tower. My engines are already running - you're too late!",
             after="Tch. The Admin before the stairs is meaner than me. Good luck.")
    r.person("grunt_t1", 4, 16, "grunt", "right", trainer="grunt_t1", sight=3,
             intro="Visitors aren't allowed in the Eclipse Tower!", after="I should've stayed in the marsh...")
    r.person("grunt_t2", 12, 16, "grunt", "left", trainer="grunt_t2", sight=3,
             intro="Turn back, kid! The ritual can't be stopped!", after="Okay, maybe it can...")
    r.person("grunt_t3", 8, 11, "grunt", "up", trainer="grunt_t3", sight=2,
             intro="Lady Vesper is busy. Leave a message after the BATTLE!", after="...Beep.")
    return r


TEMPLATES = {"heal": t_haven, "haven2": t_haven, "shop": t_mart, "mart": t_mart, "house": t_house, "lab": t_lab,
             "apartment": t_apartment, "tower": t_tower, "cafe": t_cafe, "station": t_station, "museum": t_museum,
             "hall": t_hall, "factory": t_factory, "observatory": t_observatory, "hut": t_hut, "adobe": t_adobe}


# ---------------------------------------------------------------------------
# who lives where
def G(item, n=1, ask=None, after=None, need=None, lack=None):
    return {"item": item, "n": n, "ask": ask, "after": after, "need": need, "lack": lack}


INFO = {
    # ---------------- Willowbrook ----------------
    "home": {"name": "Your House"},
    "lab": {"name": "Hawthorne Lab", "people": [
        ("scholar", "This is the Professor's lab. He's always outside showing off to new trainers... Here, take this "
                 "for your journey!", G("Calm Spray", 2, "Here, take these Calm Sprays. They keep wild Wildlings "
                                                       "away for a while - handy when your team is tired.",
                                       "Calm Spray works for 200 steps. Don't forget to reapply!")),
        ("girl", "I'm studying how weather changes which Wildlings appear. Storms bring out VOLT types in "
                 "droves!", None)]},
    "wb_house": {"name": "Grandma Ada's House", "layout": 1, "art": 1, "people": [
        ("old", "Rook used to sneak in here for cookies, you know. He always took two.\nYou two be good to each "
                "other out there.", G("Potion", 3, "Off on an adventure? Take these potions, dear. And a cookie.",
                                      "Rook used to sneak in here for cookies, you know. He always took two."))]},
    # ---------------- Brightwater City ----------------
    "bw_hall": {"name": "Brightwater Warden Hall"},
    "bw_apt1": {"name": "Brightwater Apartments", "style": "brick", "people": [
        ("lady", "I walk my Fluffin in the park every morning. The tall grass there is full of city Wildlings!",
         G("Great Orb", 2, "Oh, a young trainer! My husband left these Great Orbs lying around. Take them!",
           "I walk my Fluffin in the park every morning.")),
        ("boy", "Did you know you can see a Wildling's types in battle once you've faced one before? "
                "The first time it's just '???'!", None)]},
    "bw_apt2": {"name": "Cream Court Apartments", "style": "cream", "people": [
        ("old", "Wildlings in the Storage Box don't gain experience. But you can look at their summary "
                "any time from a Haven PC!", None),
        ("girl", "Ugh, the Rascoons got into our trash again. They only come out at night!", None)]},
    "bw_apt3": {"name": "Bluebell Apartments", "style": "blue", "people": [
        ("worker", "I fix the city's power lines. Juno's VOLT Wildlings help a lot.\nTake this, it restores PP "
                   "when your moves run dry.", G("Ether", 2, "Here, take these Ethers. They restore 10 PP to every "
                                                              "move.", "Juno's VOLT Wildlings keep the city running."))]},
    "bw_apt4": {"name": "Rosewood Apartments", "style": "rose", "people": [
        ("lady", "When a Wildling wants to learn a new move but already knows four, you can compare them side by "
                 "side before you decide what to forget.", None),
        ("boy", "Hootles only come out at night. I stay up late to watch them! Don't tell my mom.", None)]},
    "bw_apt5": {"name": "Mint Garden Apartments", "style": "mint", "people": [
        ("scholar", "I'm writing a book on every Wildling in Aldermere. Show me a Wilddex with 20 caught "
                    "species and I'll share something special.",
         G("Growth Tonic", 1, "Twenty species! Remarkable. Take this Growth Tonic - it raises a Wildling's level "
                              "by one.", "Every Wildling has a story. Keep collecting them!",
           need=("caught", 20), lack="Come back when your Wilddex shows 20 caught species."))]},
    "bw_cafe": {"name": "Brightwater Cafe", "wall": "rose", "people": [
        ("barista", "Welcome to the Brightwater Cafe!",
         G("Super Potion", 1, "First visit? Have a Berry Smoothie on the house! ...Okay, it's a Super Potion in a "
                              "cup. Same thing.", "Come back any time! Today's special: Lightning Latte.")),
        ("girl", "I come here every evening to watch the city lights switch on.", None),
        ("hiker", "Sandstorms in the Dunesea make STONE and EARTH moves stronger. Plan your team!", None)]},
    "bw_museum": {"name": "Aldermere Museum", "people": [
        ("scholar", "Welcome to the Aldermere Museum. Legends say four great Wildlings watch over our land: one in "
                    "the sky, one in the sun, one under the stars... and one that should never wake.",
         G("Prism Orb", 2, "A young trainer! Take these Prism Orbs - they shine on Wildlings you've never caught "
                           "before.", "Legends say four great Wildlings watch over Aldermere.")),
        ("boy", "That big skeleton is a Dunewyrm! So cool!", None),
        ("old", "The Umbral Shard? A dark stone. It shows you what you want to see. Nothing good comes of it.",
         None)]},
    "bw_tower": {"name": "Brightwater Tower", "style": "glass", "people": [
        ("worker", "Our company makes orbs. Our newest is the Swift Orb - it's best on the very first turn!",
         G("Swift Orb", 2, "Here, have a couple of samples! Throw them right at the start of a battle.",
           "Our company makes orbs. Our newest is the Swift Orb!")),
        ("lady", "I'm waiting for a job interview. Wish me luck!", None)],
        "desk_text": "Welcome to Brightwater Tower! The offices upstairs are closed to visitors."},
    "bw_haven": {"name": "Brightwater Haven", "people": [
        ("boy", "When you black out, you wake up at the last Haven where you healed. So heal often!", None),
        ("girl", "I left my Hopscarf in the Box for a while. I checked on it with the PC - it looked bored.", None)]},
    "bw_mart": {"name": "Brightwater Mart", "people": [
        ("old", "Swift Orbs, Calm Spray... this Mart has fancy stuff. The Mart in Ironridge sells Prism Orbs!",
         None)]},
    "bw_station": {"name": "Brightwater Station", "people": [
        ("worker", "With a Skyglider, you can fly to any town you've visited. Open the map and pick a place.", None),
        ("girl", "I'm flying home to Sunspire Oasis. Have you been? The water is so blue!", None)]},
    # ---------------- Fernhollow ----------------
    "fh_haven": {"name": "Fernhollow Haven", "people": [
        ("girl", "Poisoned Wildlings keep losing HP in battle. A Full Heal cures them!", None)]},
    "fh_shop": {"name": "Fernhollow Shop", "people": [
        ("old", "This shop sells Leaf Crystals. Some GRASS Wildlings evolve when they touch one!", None)]},
    "fern_house1": {"name": "Fernhollow Cottage", "layout": 0, "art": 2, "people": [
        ("old", "A family of Fluffins lives here with us. Make yourself at home!",
         G("Super Potion", 2, "Here dear, for the road. The marsh is no place for tired Wildlings.",
           "A family of Fluffins lives here with us.")),
        ("lady", "My husband says Fluffins evolve at level 18. I say they're perfect as they are.", None)]},
    "fern_house2": {"name": "Fernhollow Cottage", "layout": 2, "art": 3, "people": [
        ("lady", "My son went off to be a trainer last year. He sends letters from Port Saltmere!\n"
                 "He says Starlets wash up on the beach at night.", None)]},
    # ---------------- Mirewood Marsh ----------------
    "marsh_hut": {"name": "Hermit's Hut", "people": [
        ("old", "The marsh is full of TOXIC Wildlings. Poison won't wear off by itself, mind you.",
         G("Full Heal", 3, "Hm. You look like you'll need these. Full Heals - cures poison, sleep, everything.",
           "The marsh is full of TOXIC Wildlings. Poison won't wear off by itself."))]},
    # ---------------- Port Saltmere ----------------
    "salt_haven": {"name": "Saltmere Haven", "people": [
        ("sailor", "Rain is a WATER trainer's best friend. Marlow always battles in the rain, if he can.", None)]},
    "salt_shop": {"name": "Saltmere Shop", "people": [
        ("swimmer", "Tide Crystals come from the sea floor. Some WATER Wildlings evolve with one.", None)]},
    "saltmere_house": {"name": "Fisher's House", "layout": 2, "art": 1, "fridge": "Fresh fish. Lots of fresh fish.",
                       "people": [
        ("sailor", "The sea's been strange since those Eclipse folks came through. Even the Bubblops seem nervous.",
         G("Great Orb", 3, "You helped scare off those cloaked folks? Take these, matey.",
           "The sea's been strange since those Eclipse folks came through.")),
        ("boy", "My dad caught a Coralisk once. It was THIS big!", None)]},
    # ---------------- Ironridge City ----------------
    "ir_hall": {"name": "Ironridge Warden Hall"},
    "ir_haven": {"name": "Ironridge Haven", "people": [
        ("worker", "Rain cools the forges and sends the Boltpups running wild. Bring a Moonlit Orb at night!", None)]},
    "ir_mart": {"name": "Ironridge Mart", "people": [
        ("worker", "Prism Orbs are best on Wildlings you've never caught before. Great for filling your Wilddex!",
         None)]},
    "ir_apt1": {"name": "Ironridge Flats", "style": "grey", "people": [
        ("hiker", "Thirty years in the mines. Here, take this. It got me out of a few tight spots.",
         G("Revive", 1, "Thirty years in the mines. Take this Revive - it got me out of a few tight spots.",
           "The mines go deeper than anyone knows.")),
        ("girl", "Cogling evolves at level 30. It takes forever!", None)]},
    "ir_factory": {"name": "Ironworks"},
    "ir_apt2": {"name": "Smelter Row", "style": "brick", "people": [
        ("worker", "METAL types resist almost everything. FIRE, EARTH and BRAWL moves are your friends.", None)]},
    "ir_apt3": {"name": "Gearwheel Flats", "style": "grey", "people": [
        ("lady", "I can't stand the noise of wild battles. I spray Calm Spray whenever I go out.",
         G("Calm Spray", 2, "Here, take two. Wild Wildlings leave you alone for 200 steps.",
           "I can't stand the noise of wild battles.")),
        ("boy", "Glitchits only show up at night. They live in old computers!", None)]},
    # ---------------- Sunspire Oasis ----------------
    "oasis_haven": {"name": "Sunspire Haven", "wall": "teal", "people": [
        ("girl", "Gecklets bask in the sun. A Sun Crystal makes them evolve!", None)]},
    "oasis_shop": {"name": "Sunspire Shop", "people": [
        ("old", "We sell Sun Crystals and Prism Orbs. Water? Sorry, that's for the camels.", None)]},
    "oasis_home1": {"name": "Beekeeper's Home", "rug": "gold", "art": 4, "people": [
        ("old", "My bees make the sweetest honey in Aldermere. My tonic is famous!",
         G("Growth Tonic", 1, "A trainer! Take a bottle of my Growth Tonic - it raises a Wildling's level by one.",
           "My bees make the sweetest honey in Aldermere."))]},
    "oasis_home2": {"name": "Sunspire Home", "rug": "rose", "art": 6, "people": [
        ("lady", "The Sun Shrine in the desert is older than the Wardens. My grandmother said a golden guardian "
                 "visits it when the sun is high - but only after a great darkness has been lifted.", None),
        ("boy", "Sandstorms! Fenniks love them. I don't.", None)]},
    # ---------------- North ----------------
    "volcano_haven": {"name": "Volcano Haven Camp", "people": [
        ("hiker", "Ashfall makes FIRE and TOXIC moves stronger. Watch out for Pyra's team in the ash!", None)]},
    "frost_haven": {"name": "Frostpeak Lodge Haven", "people": [
        ("girl", "Snow makes FROST moves stronger. Glacia loves a good blizzard.", None)]},
    "frost_shop": {"name": "Frostpeak Lodge Shop", "people": [
        ("hiker", "Frost Crystals and Moonlit Orbs. Everything a mountain trainer needs!", None)]},
    "au_hall": {"name": "Aurora Warden Hall"},
    "au_haven": {"name": "Aurora Haven", "people": [
        ("lady", "Healing is free, as always. The Eclipse Tower people never come in here. Good.", None)]},
    "au_mart": {"name": "Aurora Mart", "people": [
        ("girl", "This Mart has everything: Moon Crystals, Dusk Crystals, every special orb...", None)]},
    "eclipse_tower": {"name": "Eclipse Tower"},
    "au_observatory": {"name": "Star Dome Observatory"},
    "au_apt1": {"name": "Aurora Heights", "style": "violet", "people": [
        ("lady", "Some Wildlings only evolve when they touch a Dusk Crystal. They say it swallows light.",
         G("Dusk Crystal", 1, "I found this Dusk Crystal in the ruins years ago. It gives me the creeps. Please, "
                              "take it!", "Some Wildlings only evolve with a Dusk Crystal."))]},
    "au_apt2": {"name": "Aurora Gardens", "style": "rose", "people": [
        ("old", "When I was young, there were only four Wardens. Now there are eight! The world keeps growing.",
         None),
        ("girl", "Maskling look scary but they just want to play. At night they're everywhere in the park!", None)]},
    "au_cafe": {"name": "Northern Lights Cafe", "wall": "mint", "people": [
        ("barista", "Hot cocoa? You look frozen.",
         G("Hyper Potion", 1, "Here, on the house. Hot cocoa... in a Hyper Potion bottle. Don't ask.",
           "Hot cocoa? You look frozen.")),
        ("hiker", "Up at the Shadow Ruins, a thick fog hides SPIRIT Wildlings. Their moves hit harder in fog.",
         None)]},
    "au_tower": {"name": "Aurora Tower", "style": "glass", "people": [
        ("worker", "The Eclipse Circle bought the tower next door with gold coins. Nobody asked questions.",
         G("Ultra Orb", 2, "You're the one standing up to the Eclipse Circle? Take these Ultra Orbs.",
           "Nobody asked where their gold came from."))],
        "desk_text": "Welcome to Aurora Tower. If you're looking for the Eclipse Tower, it's the purple one. "
                     "Please don't go there."},
}


def _resident_spec(bid, i, entry, spot):
    look, text, gift = entry
    n = {"id": "%s_p%d" % (bid, i), "x": spot[0], "y": spot[1], "look": look, "dir": "down", "text": text}
    if gift:
        n["gift"] = gift
    return n


def build_interiors(maps):
    """Add a room for every building of every outdoor map."""
    for key in list(maps):
        spec = maps[key]
        for i, b in enumerate(spec.get("buildings", [])):
            bx, by, kind, bid = b[:4]
            style = b[4] if len(b) > 4 else None
            bw, bh = SIZES[kind]
            door = (bx + bw // 2, by + bh - 1)
            info = dict(INFO.get(bid, {}))
            info.update({"id": bid, "outer": key, "style": info.get("style", style)})
            if bid == "home":
                room = t_home(info)
            elif bid == "eclipse_tower":
                room = t_eclipse(info)
            else:
                room = TEMPLATES[kind](info)
            for j, person in enumerate(info.get("people", [])):
                spot = room.spots[j % len(room.spots)] if room.spots else room.entry
                room.npcs.append(_resident_spec(bid, j, person, spot))
            name = info.get("name") or "%s %s" % (PLACE.get(key, ""), kind.title())
            ex, ey = room.entry
            maps["in:%s:%d" % (key, i)] = {
                "name": name, "theme": "interior", "rows": room.rows(), "floor": room.floor, "wall": room.wall,
                "rug": room.rug, "court": room.court, "decor": room.decor, "npcs": room.npcs, "items": room.items,
                "triggers": room.triggers, "climate": "indoor", "music": room.music, "battle_theme": "interior",
                "warps": {"0": (key, door[0], door[1] + 1, "down")},
                "interior": {"outer": key, "door": door, "kind": kind, "id": bid, "entry": (ex, ey)},
            }
