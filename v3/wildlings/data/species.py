"""All 151 Wildling species.

Each species has: num, types, base (hp, atk, def, spd), catch rate (0-255),
base xp yield, evo (a list of evolution rules), look (a recipe for
creature_art), dex text and extra learnset moves.

Evolution rules:
    ("lv", 16, "Flarelynx")              reach a level
    ("lv", 26, "Stagrove", "day")        reach a level during the day (or "night")
    ("item", "Spark Crystal", "Lumenaut") use an evolution Crystal
    ("bond", 3, "Maestrill")             reach a level with that many bond hearts
    ("weather", "storm", "Stormtalon", 32)  reach a level while that weather lasts
    ("place", "cantor", "Elderoak", 34)  reach a level in that zone
"""
from .moves import LADDERS, COMMON, EXTRA_LADDER


def lk(plan, c1, c2, c3, eye, size, **kw):
    d = dict(plan=plan, c1=c1, c2=c2, c3=c3, eye=eye, size=size)
    d.update(kw)
    return d


def _bs(total, w):
    """Spread a base stat total over (hp, atk, def, spd) by weights."""
    t = float(sum(w))
    out = [max(10, int(round(total * v / t))) for v in w]
    out[0] += total - sum(out)
    return tuple(out)


SPECIES = {}


def W(num, name, types, total, w, catch, xp, look, dex, evo=None, extra=()):
    SPECIES[name] = {
        "num": num, "types": list(types), "base": _bs(total, w), "catch": catch, "xp": xp,
        "evo": list(evo or []), "look": look, "dex": dex, "extra": list(extra),
    }


# colours used a lot
INK = (40, 30, 34)
DARK = (34, 28, 48)
CREAM = (250, 236, 206)
WHITE = (246, 246, 250)
PINK = (250, 160, 180)
GOLD = (255, 206, 80)
RED = (220, 60, 60)

# ---------------------------------------------------------------- starters
W(1, "Emberkit", ["FIRE"], 200, (39, 52, 43, 66), 45, 62,
  lk("quad", (238, 116, 52), (255, 222, 160), (255, 200, 80), (90, 50, 30), 0.62, ears="pointy", tail="flame",
     pat=("belly", "muzzle"), mouth="fang"),
  "A playful kit whose tail flame flickers brighter when it is happy.",
  [("lv", 16, "Flarelynx")], [(7, "Swipe"), (14, "Whet Claws")])
W(2, "Flarelynx", ["FIRE"], 270, (58, 70, 60, 82), 45, 142,
  lk("quad", (226, 88, 44), (255, 214, 150), (255, 190, 70), (120, 40, 30), 0.84, ears="pointy", tail="flame",
     x=("mane",), pat=("belly",), eyes="fierce", b=dict(ll=1.15)),
  "It stalks prey through dry grass, its mane smouldering like coals.",
  [("lv", 34, "Pyrolynx")], [(20, "Pounce"), (30, "Swift Dash")])
W(3, "Pyrolynx", ["FIRE", "BRAWL"], 365, (78, 102, 78, 100), 45, 236,
  lk("quad", (204, 58, 44), (255, 196, 110), (255, 190, 60), (150, 30, 30), 1.0, ears="pointy", tail="flame",
     x=("mane", "back_flames"), horns="back", pat=("belly",), eyes="fierce", mouth="fangs", b=dict(ll=1.2, sn=0.6)),
  "Legends say a single roar from Pyrolynx can melt a glacier. It fights with blazing paws.",
  None, [(34, "Hammer Fist"), (40, "Rising Fist")])
W(4, "Puddlet", ["WATER"], 200, (44, 48, 65, 43), 45, 63,
  lk("quad", (92, 186, 222), (218, 246, 255), (255, 142, 128), (40, 60, 110), 0.6, ears="frill", tail="fin",
     pat=("belly",), b=dict(sn=0.2)),
  "It keeps its skin moist by rolling in morning dew.",
  [("lv", 16, "Torrentail")], [(7, "Toughen Up"), (14, "Quick Strike")])
W(5, "Torrentail", ["WATER"], 270, (59, 63, 82, 66), 45, 142,
  lk("quad", (64, 132, 222), (196, 232, 255), (120, 220, 255), (30, 50, 100), 0.84, ears="fin", tail="fin",
     x=("fin",), pat=("belly",), eyes="fierce", b=dict(bl=1.1), tsz=1.3),
  "Its powerful tail can launch it across rivers in a single bound.",
  [("lv", 34, "Abyssurge")], [(30, "Head Ram")])
W(6, "Abyssurge", ["WATER", "DRAKE"], 365, (82, 88, 100, 95), 45, 236,
  lk("serpent", (34, 74, 150), (120, 220, 200), (255, 210, 90), (255, 210, 80), 1.0, ears="fin", horns="back",
     horn_c="c3", x=("fins", "spikes"), sc="c2", pat=("underside",), eyes="fierce", mouth="fangs"),
  "A sea serpent of the old tides. Sailors say the ocean goes still when it surfaces.",
  None, [(34, "Drake Breath"), (44, "Drake Pulse")])
W(7, "Sproutle", ["GRASS"], 200, (45, 49, 52, 45), 45, 64,
  lk("quad", (130, 204, 96), (236, 250, 170), (250, 140, 160), (40, 70, 30), 0.6, x=("sprout",), pat=("belly",),
     b=dict(sn=0.25, ll=0.9)),
  "The sprout on its head sways toward the sun all day long.",
  [("lv", 16, "Thornback")], [(7, "Toughen Up"), (14, "Glower")])
W(8, "Thornback", ["GRASS"], 270, (62, 64, 80, 62), 45, 142,
  lk("quad", (84, 168, 76), (210, 240, 150), (240, 230, 190), (30, 60, 20), 0.84, x=("spikes", "leaf_head"),
     pat=("belly",), eyes="fierce", sc="ivory", b=dict(bh=1.1)),
  "Thorny vines along its back protect it from predators.",
  [("lv", 34, "Elderoak")], [(30, "Mend")])
W(9, "Elderoak", ["GRASS", "EARTH"], 365, (95, 92, 110, 68), 45, 236,
  lk("turtle", (96, 150, 70), (130, 96, 60), (250, 210, 220), (30, 40, 20), 1.05, x=("tree",), sk=(150, 112, 76),
     fruit="c3", eyes="calm"),
  "An entire grove grows on its back. It has walked the land for centuries.",
  None, [(34, "Clay Shot"), (42, "Quake")])

# ------------------------------------------------------- Sunny Meadow
W(10, "Fluffin", ["NORMAL"], 185, (40, 45, 40, 60), 255, 50,
  lk("biped", (244, 232, 212), (255, 190, 200), (250, 180, 190), (80, 60, 90), 0.58, ears="long", tail="nub",
     pat=("belly",)),
  "Timid and fluffy. Its long ears hear danger from far away.",
  [("lv", 18, "Hopscarf")], [(12, "Swift Dash"), (20, "Mend")])
W(11, "Hopscarf", ["NORMAL", "BRAWL"], 320, (70, 88, 65, 97), 120, 140,
  lk("biped", (230, 212, 180), (220, 60, 70), (255, 230, 220), (60, 40, 40), 0.88, ears="long", tail="nub",
     scarf=1, sfc="c2", pat=("belly",), pm=(252, 242, 222), eyes="fierce", mouth="smirk"),
  "A swift kickboxer whose scarf flutters like a battle flag.",
  None, [(18, "Leg Sweep"), (24, "Whet Claws"), (33, "Full Tilt")])
W(12, "Peeplet", ["NORMAL", "GALE"], 185, (40, 45, 40, 60), 255, 50,
  lk("bird", (206, 164, 112), (250, 234, 204), (250, 170, 60), (40, 30, 30), 0.55, pat=("belly",)),
  "It chirps at sunrise so loudly that whole villages wake up.",
  [("lv", 14, "Gustwing")])
W(13, "Gustwing", ["NORMAL", "GALE"], 255, (55, 62, 55, 83), 120, 122,
  lk("bird", (170, 120, 80), (246, 226, 190), (250, 170, 60), (40, 30, 30), 0.78, x=("crest",), cc="c1",
     pat=("belly",), eyes="fierce", tl=1.2, b=dict(beak=0.7)),
  "It rides warm updrafts for hours without flapping once.",
  [("weather", "storm", "Stormtalon", 30), ("lv", 38, "Stormtalon")])
W(14, "Stormtalon", ["GALE", "VOLT"], 350, (75, 95, 70, 110), 45, 210,
  lk("bird", (90, 92, 146), (230, 230, 250), (255, 216, 90), (200, 160, 40), 1.0, x=("crest", "wings_feather"),
     cc="c1", pat=("belly",), eyes="fierce", b=dict(hook=1, spread=1, beak=0.8), wm="c3"),
  "Lightning follows its wingbeats. It nests on the highest peak in any storm.",
  None, [(32, "Zap"), (36, "Volt Bolt")])
W(15, "Nibbit", ["NORMAL"], 180, (45, 52, 35, 48), 255, 48,
  lk("quad", (196, 160, 120), (250, 230, 200), (255, 240, 230), (40, 30, 30), 0.52, ears="round", tail="thin", plain_tail=1,
     pat=("belly",), mouth="tiny", x=("whiskers",), b=dict(sn=0.3, ll=0.75)),
  "It stuffs seeds into its cheeks and forgets where it buried most of them.",
  [("lv", 19, "Hoardle")], [(5, "Swipe"), (13, "Gnash")])
W(16, "Hoardle", ["NORMAL"], 300, (80, 85, 70, 65), 127, 128,
  lk("quad", (166, 124, 84), (246, 220, 180), (255, 240, 230), (40, 30, 30), 0.82, ears="round", tail="fluffy",
     pat=("belly",), mouth="grin", x=("whiskers",), b=dict(bh=1.15, bl=1.05, sn=0.35), tsz=1.2),
  "Its cheeks hold a whole winter of food. It shares only with true friends.",
  None, [(19, "Gnash"), (28, "Belly Flop")])
W(17, "Squirmlet", ["BUG"], 165, (45, 30, 40, 50), 255, 40,
  lk("worm", (120, 200, 80), (240, 240, 140), (240, 80, 80), INK, 0.5, pat=("spots",), pm="c2", x=("antennae",),
     ac="c3"),
  "It munches leaves all day and sleeps curled up under a big one.",
  [("lv", 7, "Snugpod")], [(1, "Bump")])
W(18, "Snugpod", ["BUG"], 195, (50, 25, 80, 40), 120, 72,
  lk("blob", (150, 200, 90), (210, 240, 150), (240, 220, 120), INK, 0.6, eyes="calm", mouth="flat",
     x=("leaf_head",), b=dict(bh=1.2, feet=0)),
  "Wrapped in silk and leaves, it dreams of the sky.",
  [("lv", 12, "Papillume")], [(7, "Toughen Up")])
W(19, "Papillume", ["BUG", "MYSTIC"], 320, (60, 60, 60, 105), 45, 178,
  lk("moth", (250, 170, 210), (255, 240, 250), (120, 200, 250), INK, 0.78, b=dict(butterfly=1), eyespots=1,
     pat=("spots", "tips"), wc="c1", hc=(250, 230, 240)),
  "Scales from its wings glitter like stardust and soothe anyone they touch.",
  None, [(12, "Breeze Cut"), (16, "Charm Song"), (24, "Mind Spark")])
W(20, "Beetlit", ["BUG"], 190, (45, 52, 58, 35), 255, 52,
  lk("bug", (96, 176, 84), (196, 236, 120), (240, 220, 120), INK, 0.52, b=dict(kind="beetle"), pat=("spots",)),
  "It rolls dew drops into balls and drinks them one at a time.",
  [("lv", 22, "Goliathorn")], [(9, "Toughen Up")])
W(21, "Goliathorn", ["BUG", "BRAWL"], 340, (80, 112, 104, 44), 60, 182,
  lk("bug", (70, 60, 120), (150, 140, 200), (240, 200, 90), (255, 220, 120), 1.0, b=dict(kind="beetle", horn=1.4),
     horn_c="c3", eyes="fierce"),
  "It can lift a boulder fifty times its weight with its great horn.",
  None, [(22, "Jab"), (29, "Hammer Fist")])
W(22, "Budlet", ["GRASS"], 190, (45, 45, 50, 50), 255, 52,
  lk("plant", (110, 190, 90), (255, 150, 180), (255, 230, 120), INK, 0.52, flower="c2", b=dict(arms=1)),
  "It shuffles around on tiny roots, turning its bud toward the warmest spot.",
  [("item", "Leaf Crystal", "Bloomelle")], [(10, "Charm Song")])
W(23, "Bloomelle", ["GRASS", "MYSTIC"], 330, (70, 70, 80, 110), 75, 176,
  lk("biped", (120, 196, 100), (255, 160, 200), (255, 230, 130), (60, 40, 70), 0.78, x=("petals",), pc="c2",
     pat=("belly",), pm=(230, 250, 200), eyes="calm", mouth="smile"),
  "It dances in meadows at dusk. Flowers bloom wherever it twirls.",
  None, [(1, "Charm Song"), (20, "Moon Ray")])
W(24, "Zapling", ["VOLT"], 195, (35, 52, 35, 73), 190, 56,
  lk("quad", (86, 168, 236), (228, 246, 255), (255, 214, 72), (54, 66, 130), 0.58, ears="pointy", tail="bolt",
     pat=("tips", "socks", "belly"), x=("collar",), mc="c3", tsz=1.35, b=dict(sn=0.3)),
  "Static crackles in its fur. It recharges by napping on rooftops in storms.",
  [("lv", 22, "Voltaur")], [(6, "Quick Strike")])
W(25, "Voltaur", ["VOLT"], 330, (65, 92, 60, 113), 75, 170,
  lk("quad", (250, 200, 40), (255, 240, 170), (90, 200, 255), (60, 40, 20), 0.95, ears="pointy", tail="bolt",
     horns="bolt", x=("mane",), mc="c3", pat=("belly",), eyes="fierce", b=dict(ll=1.25)),
  "It gallops faster than thunder can follow and leaves scorched hoofprints.",
  None, [(22, "Swift Dash"), (31, "Volt Rush")])
W(26, "Hootle", ["NORMAL", "GALE"], 200, (55, 40, 45, 60), 190, 56,
  lk("bird", (150, 116, 90), (240, 220, 190), (250, 200, 90), (255, 210, 80), 0.58, ears="tuft", pat=("belly",),
     b=dict(round=1, beak=0.35, turn=0.08), es=1.25),
  "It only comes out at night. Its round eyes can count the stars.",
  [("lv", 24, "Mystrix")], [(9, "Lullaby")])
W(27, "Mystrix", ["MYSTIC", "GALE"], 330, (85, 75, 70, 100), 75, 170,
  lk("bird", (96, 80, 130), (220, 210, 240), (255, 220, 120), (255, 220, 90), 0.95, ears="tuft",
     x=("wings_feather",), pat=("belly",), eyes="calm", b=dict(round=1, spread=1, beak=0.4, turn=0.1), wm="c2", es=1.2),
  "A silent hunter of the moonlit forest. It reads dreams through closed eyelids.",
  None, [(24, "Moon Ray"), (34, "Mind Ripple")])

# ------------------------------------------------------- Mossveil Forest
W(28, "Mossnail", ["GRASS"], 195, (50, 40, 70, 35), 255, 54,
  lk("snail", (196, 200, 150), (120, 170, 80), (220, 160, 110), INK, 0.56, x=("moss",)),
  "Moss grows on its shell and it naps on rainy logs.",
  [("lv", 24, "Shellmoss")], [(5, "Toughen Up")])
W(29, "Shellmoss", ["GRASS", "STONE"], 320, (85, 70, 125, 40), 90, 160,
  lk("snail", (170, 170, 140), (110, 150, 80), (170, 230, 210), INK, 0.88, x=("moss", "crystals"), eyes="calm"),
  "Its shell is studded with crystals that hum softly in the rain.",
  None, [(24, "Rock Lob")])
W(30, "Gloomoth", ["BUG", "SHADE"], 195, (45, 50, 40, 60), 190, 56,
  lk("moth", (110, 90, 150), (200, 180, 230), (255, 230, 120), INK, 0.55, pat=("tips",), b=dict(feather_ant=1)),
  "Drawn to lanterns, it flutters near campfires and steals the warmth.",
  [("lv", 24, "Duskmoth")], [(7, "Silk Shot")])
W(31, "Duskmoth", ["BUG", "SHADE"], 325, (65, 82, 60, 118), 75, 168,
  lk("moth", (76, 60, 120), (255, 190, 80), (255, 230, 120), (255, 220, 120), 0.92, eyespots=1, pat=("tips",),
     b=dict(feather_ant=1), hc=(250, 220, 140)),
  "The eye patterns on its wings stare down any predator at dusk.",
  None, [(24, "Dusk Slash")])
W(32, "Lumimote", ["MYSTIC"], 190, (40, 40, 45, 65), 190, 58,
  lk("wisp", (255, 240, 170), (255, 255, 230), (255, 200, 120), (90, 70, 40), 0.48, glow1=1, x=("sparkle",)),
  "A mote of light that wanders forests at night, guiding lost travellers home.",
  [("lv", 26, "Auralis")])
W(33, "Auralis", ["MYSTIC", "SPIRIT"], 330, (75, 80, 65, 110), 60, 176,
  lk("wisp", (200, 240, 255), (255, 255, 255), (255, 210, 250), (80, 70, 140), 0.88, x=("halo", "sparkle"),
     b=dict(arms=1), eyes="calm"),
  "It shimmers like the northern lights. Seeing one is said to bring a year of luck.",
  None, [(26, "Soul Drain"), (36, "Starfall")])
W(34, "Shroomp", ["GRASS", "TOXIC"], 195, (55, 45, 55, 40), 190, 56,
  lk("plant", (236, 80, 70), (250, 240, 220), (255, 250, 240), INK, 0.52, b=dict(kind="mushroom"),
     pat=("spots",)),
  "It puffs sleepy spores when startled, then waddles away.",
  [("lv", 24, "Fungrim")], [(8, "Spore Puff")])
W(35, "Fungrim", ["GRASS", "TOXIC"], 325, (90, 90, 85, 60), 75, 170,
  lk("plant", (150, 70, 160), (240, 230, 210), (200, 255, 120), (230, 255, 120), 0.9, b=dict(kind="mushroom", arms=1),
     pat=("spots",), pm="c3", eyes="fierce", mouth="grin"),
  "Its glowing cap lures creatures into the deep woods at night.",
  None, [(24, "Sludge Toss")])
W(36, "Fawnlet", ["NORMAL"], 195, (45, 50, 40, 60), 190, 58,
  lk("quad", (190, 130, 86), (250, 230, 200), (255, 240, 220), INK, 0.6, ears="pointy", tail="nub",
     pat=("spots", "belly"), pm="c2", b=dict(ll=1.25, lw=0.8, sn=0.3)),
  "Its spots fade as it grows. Which way it grows depends on sun or moon.",
  [("lv", 26, "Stagrove", "day"), ("lv", 26, "Duskstag", "night")], [(8, "Quick Strike")])
W(37, "Stagrove", ["NORMAL", "GRASS"], 335, (78, 92, 75, 90), 60, 178,
  lk("quad", (176, 120, 80), (246, 226, 196), (130, 200, 90), INK, 1.0, ears="pointy", horns="antler",
     antler_leaves=1, tail="nub", pat=("belly",), b=dict(ll=1.35, lw=0.9, neck=0.6, sn=0.4)),
  "Leaves sprout on its antlers every spring. It guards the forest by day.",
  None, [(26, "Keen Leaf"), (34, "Root Grip")])
W(38, "Duskstag", ["NORMAL", "SHADE"], 335, (72, 98, 70, 95), 60, 178,
  lk("quad", (70, 60, 100), (150, 140, 190), (140, 220, 255), (140, 230, 255), 1.0, ears="pointy", horns="antler",
     horn_c="c3", tail="nub", pat=("belly",), eyes="calm", b=dict(ll=1.35, lw=0.9, neck=0.6, sn=0.4)),
  "Its antlers glow faintly like moonlight on water. It walks unseen at night.",
  None, [(26, "Sly Strike"), (34, "Night Prowl")])
W(39, "Webbit", ["BUG", "SHADE"], 190, (40, 55, 40, 55), 190, 55,
  lk("bug", (96, 80, 130), (236, 80, 110), (250, 236, 200), (255, 80, 80), 0.6, b=dict(kind="spider"),
     pat=("spots",)),
  "It spins webs between ferns and waits patiently for dew to collect.",
  [("lv", 22, "Arachnight")], [(4, "Silk Shot")])
W(40, "Arachnight", ["BUG", "SHADE"], 325, (70, 100, 70, 85), 75, 168,
  lk("bug", (60, 50, 90), (220, 50, 90), (250, 236, 200), (255, 60, 80), 0.95, b=dict(kind="spider", ab=1.2, knee=1.2),
     pat=("stripes",), eyes="fierce"),
  "Its web shimmers like a starry sky. Moths fly into it on purpose.",
  None, [(22, "Venom Fang"), (30, "Night Prowl")])
W(41, "Duskit", ["SHADE"], 195, (40, 55, 35, 65), 190, 58,
  lk("quad", (80, 70, 110), (200, 190, 230), (190, 120, 255), (255, 210, 90), 0.58, ears="pointy",
     tail="fluffy", pat=("tips",), b=dict(sn=0.45, ll=0.9)),
  "A sly fox kit that plays tricks on campers and vanishes in the shade.",
  [("item", "Dusk Crystal", "Noctifox")], [(5, "Quick Strike")])
W(42, "Noctifox", ["SHADE", "MYSTIC"], 340, (70, 95, 65, 110), 60, 180,
  lk("quad", (60, 46, 100), (210, 190, 250), (180, 120, 255), (255, 210, 90), 0.94, ears="pointy",
     tail="fluffy", pat=("tips", "belly"), x=("sparkle",), eyes="fierce", tsz=1.5, b=dict(ll=1.15, sn=0.5)),
  "Its tail sweeps the night sky. Each flick leaves a trail of tiny stars.",
  None, [(1, "Moon Ray"), (30, "Night Prowl")])
W(43, "Mantling", ["BUG", "GRASS"], 195, (40, 58, 42, 55), 190, 56,
  lk("bug", (150, 210, 110), (220, 250, 170), (236, 250, 220), INK, 0.55, b=dict(kind="mantis"), x=("folded",)),
  "It practises its swipes on falling leaves and rarely misses.",
  [("lv", 24, "Mantiscythe")], [(6, "Glower")])
W(44, "Mantiscythe", ["BUG", "GALE"], 330, (65, 110, 65, 90), 75, 172,
  lk("bug", (110, 196, 90), (220, 250, 150), (236, 250, 220), (200, 40, 40), 0.9, b=dict(kind="mantis"),
     x=("folded",), eyes="fierce"),
  "Its scythes cut grass so cleanly that the blades keep growing as if nothing happened.",
  None, [(24, "Wing Slice"), (32, "Scissor Strike")])

# ------------------------------------------------------- city parks
W(45, "Whiskit", ["NORMAL"], 190, (40, 52, 38, 60), 255, 54,
  lk("quad", (236, 170, 90), (255, 240, 220), (255, 200, 200), (90, 160, 60), 0.56, ears="pointy", tail="thin",
     pat=("stripes", "belly"), pm=(200, 120, 60), x=("whiskers",), mouth="cat", b=dict(sn=0.2)),
  "It naps on warm car hoods and knows every shortcut in town.",
  [("lv", 22, "Stalkat")], [(5, "Swipe")])
W(46, "Stalkat", ["NORMAL"], 320, (62, 92, 58, 108), 90, 162,
  lk("quad", (210, 130, 60), (255, 230, 200), (255, 200, 200), (110, 190, 60), 0.86, ears="pointy", tail="thin",
     pat=("stripes", "belly"), pm=(150, 80, 40), x=("whiskers",), eyes="fierce", mouth="cat",
     b=dict(ll=1.1, bl=1.1, sn=0.25)),
  "Silent on rooftops, it can leap from one building to the next.",
  None, [(22, "Pounce"), (30, "Sly Strike")])
W(47, "Rascoon", ["NORMAL"], 195, (50, 50, 40, 55), 190, 56,
  lk("quad", (150, 150, 160), (236, 236, 240), (60, 60, 70), INK, 0.6, ears="round", tail="fluffy",
     pat=("mask", "rings"), mk="c3", pm="c3", b=dict(sn=0.45)),
  "It washes everything before eating it, even things that are not food.",
  [("lv", 24, "Rummagoon")], [(7, "Swipe")])
W(48, "Rummagoon", ["NORMAL", "SHADE"], 325, (80, 90, 70, 85), 90, 166,
  lk("biped", (120, 120, 132), (226, 226, 232), (50, 50, 60), INK, 0.88, ears="round", tail="fluffy",
     pat=("mask", "rings", "belly"), mk="c3", pm="c3", eyes="fierce", mouth="smirk", x=("claws",), b=dict(sn=0.4)),
  "A masked bandit of back alleys. It never forgets who gave it snacks.",
  None, [(24, "Sly Strike"), (30, "Shadow Bite")])
W(49, "Plugbug", ["BUG", "VOLT"], 190, (45, 45, 45, 55), 190, 54,
  lk("bug", (240, 200, 60), (90, 90, 110), (120, 220, 255), INK, 0.5, b=dict(kind="beetle"), pat=("bands",),
     pm="c2", x=("antennae",), ac="c3"),
  "It nibbles on cables and gives anyone who pets it a tiny shock.",
  [("lv", 24, "Ampede")], [(4, "Zap")])
W(50, "Ampede", ["BUG", "VOLT"], 325, (65, 90, 70, 100), 75, 168,
  lk("worm", (240, 200, 60), (70, 70, 90), (120, 220, 255), (120, 230, 255), 0.92, b=dict(legs=1, seg=7),
     pat=("bands",), pm="c2", x=("antennae",), ac="c3", eyes="fierce"),
  "A many-legged power line. When it runs, every street lamp flickers.",
  None, [(24, "Arc Lash"), (32, "Volt Bolt")])
W(51, "Magpix", ["GALE", "SHADE"], 300, (60, 80, 55, 105), 120, 150,
  lk("bird", (50, 54, 70), (246, 246, 250), (80, 150, 255), (255, 230, 120), 0.7, pat=("belly",),
     x=("sparkle",), wm="c3", tl=1.5, b=dict(beak=0.6)),
  "It collects shiny keys, coins and buttons and hides them in its nest.",
  None, [(1, "Feather Dart"), (12, "Sly Strike")])
W(52, "Puffume", ["TOXIC"], 190, (50, 45, 50, 45), 190, 55,
  lk("blob", (180, 140, 210), (230, 210, 240), (150, 230, 120), INK, 0.52, float=1, x=("cloud",),
     b=dict(float=1)),
  "A puff of smoky gas. It smells like burnt toast and lavender.",
  [("lv", 26, "Smogre")], [(6, "Poison Mist")])
W(53, "Smogre", ["TOXIC"], 325, (85, 85, 85, 70), 75, 166,
  lk("golem", (120, 100, 150), (90, 74, 120), (170, 240, 120), (170, 240, 120), 0.95, x=("cloud", "cracks"),
     eyes="glow", mouth="grin"),
  "It lumbers out of factory chimneys. Its breath clears a crowd instantly.",
  None, [(26, "Smog Burst"), (34, "Belly Flop")])

# ------------------------------------------------------- Fernhollow & Mirewood Marsh
W(54, "Croakle", ["WATER"], 195, (55, 48, 45, 47), 255, 55,
  lk("frog", (90, 190, 120), (230, 250, 200), (250, 120, 120), INK, 0.66, pat=("belly",), b=dict(er=1.15)),
  "Its croak echoes across the marsh. A full chorus can rattle windows.",
  [("lv", 20, "Bogbellow")], [(5, "Grumble"), (12, "Mud Fling")])
W(55, "Bogbellow", ["WATER", "EARTH"], 330, (100, 85, 85, 60), 75, 170,
  lk("frog", (110, 140, 80), (230, 220, 170), (230, 110, 80), INK, 1.0, pat=("belly", "spots"), pm=(80, 100, 60),
     eyes="calm", mouth="wide", b=dict(bw=1.2, bh=1.1)),
  "It sits in the mud so still that birds land on its head.",
  None, [(20, "Clay Shot"), (30, "Burrow Strike")])
W(56, "Oozlet", ["TOXIC"], 190, (55, 45, 45, 45), 190, 54,
  lk("blob", (150, 200, 80), (210, 240, 140), (120, 60, 160), INK, 0.52, x=("drip",), mouth="open"),
  "A bubbling puddle that slurps up anything left lying around.",
  [("lv", 26, "Sludgemaw")], [(5, "Acid Spit")])
W(57, "Sludgemaw", ["TOXIC", "WATER"], 330, (100, 90, 80, 60), 75, 168,
  lk("blob", (110, 160, 60), (190, 230, 120), (150, 70, 190), (255, 240, 120), 1.0, x=("drip",), mouth="fangs",
     eyes="fierce", b=dict(arms=1, bw=1.15)),
  "Its mouth is a swamp of its own. Rangers ask visitors not to feed it.",
  None, [(26, "Sludge Toss"), (34, "Maelstrom")])
W(58, "Skimmerix", ["BUG", "DRAKE"], 340, (65, 95, 60, 120), 45, 182,
  lk("dragon", (50, 160, 170), (190, 250, 230), (255, 120, 80), (255, 90, 70), 0.85, x=("wings_insect",),
     pat=("belly", "bands"), pm=(30, 110, 130), tail="thin", tsz=1.3, eyes="fierce", b=dict(arms=0.6)),
  "It skims marsh water at blinding speed. Its wings hum like a distant engine.",
  None, [(1, "Drake Breath"), (24, "Wing Slice"), (36, "Drake Claw")])
W(59, "Grimstump", ["GRASS", "SPIRIT"], 330, (90, 90, 95, 55), 60, 170,
  lk("golem", (124, 92, 66), (96, 70, 52), (170, 255, 190), (170, 255, 200), 0.9, x=("sprout", "cracks", "moss"),
     eyes="glow", mouth="open", b=dict(head=0, bw=0.9)),
  "An old stump that woke up one foggy night. It moans when lumberjacks pass.",
  None, [(1, "Chill Touch"), (20, "Root Grip"), (30, "Haunt")])
W(60, "Hissling", ["TOXIC"], 190, (45, 55, 40, 50), 190, 55,
  lk("serpent", (150, 110, 190), (240, 220, 140), (220, 80, 120), (255, 220, 90), 0.55, pat=("bands",),
     pm=(110, 80, 150), b=dict(th=0.75, rise=0.65), mouth="fang"),
  "It hides in reeds and hisses a warning before it ever bites.",
  [("lv", 28, "Viperath")], [(8, "Glower")])
W(61, "Viperath", ["TOXIC", "SHADE"], 335, (75, 100, 70, 90), 75, 172,
  lk("serpent", (90, 50, 130), (240, 210, 110), (220, 60, 120), (255, 220, 90), 0.95, pat=("bands", "underside"),
     pm=(240, 210, 110), x=("collar",), pc="c3", horns="small", eyes="fierce", mouth="fangs",
     b=dict(th=0.85)),
  "It flares its hood to frighten foes. The markings look like a grinning face.",
  None, [(28, "Venom Lance"), (36, "Night Prowl")])
W(62, "Padshell", ["WATER", "GRASS"], 195, (55, 40, 60, 40), 190, 56,
  lk("turtle", (90, 170, 90), (180, 230, 120), (255, 170, 200), INK, 0.56, sk=(140, 200, 120), x=("flower",)),
  "It floats on ponds pretending to be a lily pad.",
  [("lv", 26, "Lilytort")], [(7, "Toughen Up")])
W(63, "Lilytort", ["WATER", "GRASS"], 330, (95, 70, 110, 55), 75, 168,
  lk("turtle", (70, 150, 90), (160, 220, 120), (255, 170, 210), INK, 0.98, sk=(130, 190, 110),
     x=("flower", "shell_dome"), eyes="calm"),
  "A floating garden. Frogs and fish live in the shade of its leaves.",
  None, [(26, "Bubble Spray"), (34, "Petal Whirl")])
W(64, "Lotlet", ["WATER", "MYSTIC"], 195, (50, 40, 45, 60), 150, 58,
  lk("plant", (250, 190, 220), (120, 200, 160), (255, 240, 150), (60, 40, 90), 0.5, flower="c1",
     b=dict(leaf=1.3)),
  "It meditates on still water and only opens its petals at dawn.",
  [("item", "Tide Crystal", "Lotusage")], [(8, "Calm Focus")])
W(65, "Lotusage", ["WATER", "MYSTIC"], 340, (85, 70, 80, 105), 60, 178,
  lk("biped", (250, 196, 226), (120, 200, 170), (255, 240, 150), (60, 40, 90), 0.88, x=("petals", "halo"),
     pc="c1", pat=("belly",), pm=(250, 240, 250), eyes="calm", mouth="smile"),
  "A sage of the oasis pools. It is said to know the answer to any question.",
  None, [(1, "Mind Ripple"), (30, "Hydro Lance")])
W(66, "Wispur", ["SPIRIT"], 195, (40, 52, 40, 63), 190, 60,
  lk("wisp", (170, 140, 250), (230, 220, 255), (255, 240, 255), (60, 40, 110), 0.5),
  "A drifting wisp that giggles in the fog. Those who follow it get lost.",
  [("item", "Ember Crystal", "Phantorch")], [(5, "Curse Wail")])
W(67, "Phantorch", ["SPIRIT", "FIRE"], 345, (70, 105, 65, 105), 60, 185,
  lk("wisp", (90, 60, 160), (60, 40, 100), (150, 255, 200), (150, 255, 200), 0.92, x=("flame_head",),
     b=dict(arms=1), eyes="glow", mouth="grin"),
  "A lantern ghost. Its green flame never burns wood, only courage.",
  None, [(1, "Cinder Puff"), (30, "Blaze Burst")])

# ------------------------------------------------------- Echo Caves
W(68, "Pebblit", ["STONE"], 195, (45, 55, 70, 25), 255, 56,
  lk("golem", (150, 140, 130), (120, 110, 104), (255, 140, 60), INK, 0.55, x=("rocks",), mouth="flat",
     b=dict(head=0)),
  "Often mistaken for an ordinary rock, until it rolls away.",
  [("lv", 25, "Bouldrum")], [(6, "Toughen Up")])
W(69, "Bouldrum", ["STONE", "BRAWL"], 340, (80, 108, 122, 30), 90, 175,
  lk("golem", (138, 126, 114), (110, 98, 90), (255, 140, 60), INK, 1.0, x=("rocks",), eyes="fierce", mouth="flat"),
  "It drums on its chest before a fight. The echo shakes the whole cave.",
  None, [(25, "Jab"), (32, "Hammer Fist")])
W(70, "Echowing", ["SHADE", "GALE"], 190, (40, 45, 35, 70), 190, 55,
  lk("flyer", (100, 86, 140), (180, 150, 200), (220, 120, 200), (30, 20, 40), 0.58, ears="bat", mouth="fang"),
  "It sees with sound. In total darkness it can find a single falling pebble.",
  [("lv", 22, "Sonarix")], [(6, "Glower")])
W(71, "Sonarix", ["SHADE", "GALE"], 325, (75, 80, 70, 100), 90, 165,
  lk("flyer", (80, 60, 120), (170, 130, 200), (255, 120, 200), (255, 220, 120), 0.94, ears="bat", mouth="fangs",
     eyes="fierce", b=dict(ws=1.3)),
  "Its screech can crack stone. Cave explorers hum to tell it they are friends.",
  None, [(22, "Air Blade"), (30, "Void Pulse")])
W(72, "Crystite", ["STONE", "MYSTIC"], 300, (60, 65, 115, 60), 120, 150,
  lk("golem", (150, 200, 230), (110, 150, 200), (230, 250, 255), (60, 80, 140), 0.7, x=("crystals",),
     b=dict(head=0), eyes="calm"),
  "A living geode. It glows brighter the deeper underground it goes.",
  None, [(1, "Mind Spark"), (20, "Crystal Spear")])
W(73, "Molekin", ["EARTH"], 190, (50, 55, 45, 40), 190, 54,
  lk("quad", (130, 100, 90), (250, 190, 190), (240, 230, 200), INK, 0.56, ears="round", tail="nub",
     pat=("muzzle",), eyes="calm", b=dict(sn=0.6, ll=0.7)),
  "It digs tunnels so straight that miners use them as maps.",
  [("lv", 26, "Drillmole")], [(5, "Swipe")])
W(74, "Drillmole", ["EARTH", "METAL"], 330, (80, 108, 85, 57), 75, 168,
  lk("biped", (110, 84, 76), (250, 190, 190), (190, 196, 210), INK, 0.92, ears="round", pat=("belly",),
     x=("headband", "claws"), bc="c3", eyes="fierce", b=dict(sn=0.6, bw=1.15)),
  "Its claws are hard as steel and spin like drill bits.",
  None, [(26, "Steel Claw"), (34, "Burrow Strike")])
W(75, "Nuggit", ["METAL"], 195, (45, 50, 75, 25), 190, 56,
  lk("blob", (240, 200, 80), (255, 240, 170), (200, 150, 60), INK, 0.5, mouth="smile", b=dict(bh=0.9)),
  "A golden lump that rolls toward anyone carrying coins.",
  [("lv", 30, "Ferrox")], [(8, "Toughen Up")])
W(76, "Ferrox", ["METAL", "EARTH"], 345, (85, 105, 120, 35), 60, 180,
  lk("quad", (150, 156, 170), (100, 106, 124), (240, 200, 80), INK, 1.05, horns="ox", horn_c="c3",
     x=("plates",), sc="c2", eyes="fierce", b=dict(bh=1.2, bl=1.1, ll=0.9, lw=1.3)),
  "An ox of living iron. Mining towns ring bells when it walks by.",
  None, [(30, "Iron Bash"), (38, "Quake")])
W(77, "Glimmlet", ["MYSTIC"], 190, (40, 40, 45, 65), 190, 56,
  lk("blob", (130, 230, 230), (230, 255, 250), (255, 255, 200), (40, 70, 90), 0.48, float=1, x=("antenna",),
     ac="c3", b=dict(float=1)),
  "A glowing sprite of the deep caves. It loves the hum of electricity.",
  [("item", "Spark Crystal", "Lumenaut")], [(7, "Charm Song")])
W(78, "Lumenaut", ["VOLT", "MYSTIC"], 340, (70, 70, 80, 120), 60, 178,
  lk("mech", (230, 236, 246), (120, 130, 160), (120, 240, 255), (120, 240, 255), 0.85,
     x=("antenna", "visor"), b=dict(hh=1.2)),
  "It drifts through tunnels in a suit of light, mapping every star it can see.",
  None, [(1, "Zap"), (28, "Prism Beam")])
W(79, "Gargoling", ["STONE", "SHADE"], 200, (50, 55, 70, 25), 150, 58,
  lk("biped", (130, 130, 150), (100, 100, 120), (255, 120, 120), (255, 120, 120), 0.56, horns="small",
     x=("wings_bat",), wc="c1", wm="c2", eyes="fierce", mouth="fang"),
  "It sits perfectly still on ledges. When nobody looks, it moves.",
  [("lv", 32, "Gargrim")], [(6, "Glower")])
W(80, "Gargrim", ["STONE", "SHADE"], 350, (85, 105, 115, 45), 60, 184,
  lk("biped", (110, 110, 132), (80, 80, 100), (255, 100, 100), (255, 100, 100), 1.0, horns="curl",
     x=("wings_bat", "claws"), wc="c1", wm="c2", eyes="fierce", mouth="fangs", b=dict(bw=1.2)),
  "Once a guardian statue of the old kings, it still keeps watch over ruins.",
  None, [(32, "Jagged Edge"), (40, "Dusk Slash")])

# ------------------------------------------------------- Tidewater Coast
W(81, "Bubblop", ["WATER"], 195, (45, 40, 45, 65), 255, 55,
  lk("fish", (110, 184, 244), (240, 250, 255), (255, 160, 120), (30, 40, 70), 0.62, pat=("belly",)),
  "It blows bubbles that pop into little rainbows.",
  [("lv", 24, "Coralisk")], [(5, "Bump")])
W(82, "Coralisk", ["WATER", "STONE"], 335, (80, 85, 100, 70), 90, 175,
  lk("serpent", (250, 120, 120), (255, 220, 200), (255, 170, 120), (60, 30, 40), 0.95, x=("coral",),
     pat=("underside",), b=dict(rise=0.8), eyes="fierce"),
  "Coral grows along its spine. Reef fish follow it like a moving home.",
  None, [(24, "Rock Lob"), (34, "Crystal Spear")])
W(83, "Pinchell", ["WATER"], 200, (45, 70, 70, 15), 190, 60,
  lk("crab", (230, 110, 80), (255, 210, 170), (255, 240, 220), INK, 0.56, pat=("belly",)),
  "It snips at toes on the beach and then pretends to be a shell.",
  [("lv", 28, "Clawdron")], [(5, "Toughen Up")])
W(84, "Clawdron", ["WATER", "METAL"], 355, (75, 112, 120, 48), 75, 178,
  lk("crab", (200, 60, 50), (240, 200, 160), (200, 210, 230), INK, 1.0, b=dict(claw=1.4), x=("spikes",),
     eyes="fierce"),
  "Its armoured claw can crush an anchor. Fishermen give it a wide berth.",
  None, [(28, "Steel Claw"), (36, "Iron Bash")])
W(85, "Gullip", ["WATER", "GALE"], 190, (45, 45, 40, 60), 255, 54,
  lk("bird", (246, 246, 250), (180, 190, 200), (255, 180, 60), INK, 0.55, wc=(180, 190, 200), b=dict(beak=0.8)),
  "It steals fries from beach-goers and screams about it.",
  [("lv", 24, "Pelicrest")], [(8, "Water Dash")])
W(86, "Pelicrest", ["WATER", "GALE"], 325, (90, 80, 85, 70), 90, 166,
  lk("bird", (240, 240, 246), (160, 176, 190), (255, 170, 50), INK, 0.95, x=("crest", "wings_feather"),
     cc="c3", wc="c1", wm="c2", b=dict(beak=1.5, spread=1), eyes="calm"),
  "It carries water in its huge beak and drops it on wildfires.",
  None, [(24, "Air Blade"), (32, "Tide Crash")])
W(87, "Jellop", ["WATER", "TOXIC"], 190, (55, 40, 45, 50), 190, 55,
  lk("jelly", (190, 160, 250), (240, 220, 255), (255, 255, 255), (60, 40, 90), 0.6),
  "A wobbly jellyfish that drifts with the tide and glows on summer nights.",
  [("lv", 26, "Medusail")], [(6, "Acid Spit")])
W(88, "Medusail", ["WATER", "TOXIC"], 330, (90, 80, 80, 80), 75, 168,
  lk("jelly", (120, 200, 250), (220, 250, 255), (255, 150, 220), (40, 60, 110), 0.98, x=("crown",),
     b=dict(tl=1.4, tentacles=6), eyes="calm"),
  "It sails the open sea like a glass ship. Its trailing threads sting.",
  None, [(26, "Venom Lance"), (34, "Maelstrom")])
W(89, "Starlet", ["WATER", "MYSTIC"], 190, (40, 45, 45, 60), 190, 56,
  lk("star", (255, 176, 96), (255, 230, 180), (255, 110, 140), (90, 50, 40), 0.5, pat=("spots",)),
  "A little sea star that washes up after meteor showers.",
  [("item", "Moon Crystal", "Constellar")], [(6, "Charm Song")])
W(90, "Constellar", ["MYSTIC", "WATER"], 345, (75, 75, 80, 115), 60, 180,
  lk("star", (76, 86, 180), (150, 176, 255), (255, 240, 150), (255, 240, 170), 0.9, float=1, pat=("spots",),
     x=("sparkle", "crown"), eyes="glow", b=dict(spin=0.1)),
  "Its body holds a map of the night sky. Sailors used it to find their way.",
  None, [(1, "Starfall"), (30, "Hydro Lance")])
W(91, "Pupseal", ["WATER"], 200, (65, 40, 50, 45), 190, 58,
  lk("quad", (226, 232, 240), (250, 250, 255), (40, 40, 50), INK, 0.58, tail="fin", pat=("spots",),
     pm=(170, 180, 196), x=("whiskers",), mouth="smile", b=dict(ll=0.32, lw=1.3, bl=1.15, sn=0.35, haunch=0)),
  "It balances shells on its nose and claps for itself.",
  [("lv", 30, "Walrumble")], [(7, "Grumble")])
W(92, "Walrumble", ["WATER", "FROST"], 350, (115, 95, 90, 50), 60, 182,
  lk("quad", (150, 120, 110), (230, 210, 200), (250, 246, 230), INK, 1.08, x=("tusks", "whiskers"),
     pat=("belly",), eyes="calm", b=dict(ll=0.55, bh=1.3, bl=1.15, sn=0.8), tail="fin"),
  "It sleeps on ice floes and wakes with a rumble that cracks them.",
  None, [(30, "Icicle Dart"), (38, "Hoarfrost Fist")])
W(93, "Ottide", ["WATER"], 195, (45, 52, 40, 58), 190, 56,
  lk("quad", (150, 100, 70), (240, 220, 190), (120, 200, 250), INK, 0.56, ears="round", tail="taper",
     pat=("belly",), x=("whiskers",), b=dict(bl=1.1, ll=0.75, sn=0.3)),
  "It floats on its back and cracks shells on its tummy.",
  [("lv", 26, "Rapidotter")], [(6, "Water Dash")])
W(94, "Rapidotter", ["WATER", "BRAWL"], 330, (75, 100, 65, 90), 75, 170,
  lk("biped", (130, 84, 56), (240, 214, 180), (70, 150, 230), INK, 0.9, ears="round", tail="taper",
     pat=("belly",), x=("headband", "whiskers"), bc="c3", eyes="fierce", mouth="smirk"),
  "A river champion that fights with lightning-quick water jabs.",
  None, [(26, "Palm Strike"), (34, "Tide Crash")])

# ------------------------------------------------------- workshops and cities
W(95, "Boltpup", ["VOLT"], 195, (45, 52, 40, 58), 190, 56,
  lk("quad", (250, 210, 80), (90, 90, 110), (120, 220, 255), INK, 0.58, ears="floppy", tail="bolt",
     pat=("socks", "belly"), x=("collar",), pc=(220, 60, 60), b=dict(sn=0.45)),
  "A loyal pup that wags so hard it powers the porch light.",
  [("lv", 28, "Mechanine")], [(5, "Bump")])
W(96, "Mechanine", ["VOLT", "METAL"], 345, (75, 100, 85, 85), 75, 176,
  lk("mech", (150, 160, 184), (90, 96, 116), (90, 230, 255), (90, 230, 255), 0.9, x=("antenna",)),
  "It patrols the factory district at night and never misses a shift.",
  None, [(28, "Grinding Gears"), (36, "Iron Bash")])
W(97, "Cogling", ["METAL"], 195, (45, 50, 70, 30), 190, 56,
  lk("blob", (190, 190, 200), (130, 130, 150), (255, 180, 80), INK, 0.5, x=("gear", "antenna"), ac="c3",
     mouth="flat"),
  "It ticks quietly. When it stops, it means it is thinking.",
  [("lv", 30, "Cogitron")], [(7, "Toughen Up")])
W(98, "Cogitron", ["METAL", "MYSTIC"], 345, (75, 85, 100, 85), 60, 178,
  lk("mech", (200, 180, 120), (120, 100, 70), (255, 210, 100), (255, 220, 120), 0.92, x=("halo", "visor"),
     b=dict(hh=1.15)),
  "A brass thinking machine. It once solved a puzzle that took scholars a century.",
  None, [(30, "Mind Ripple"), (38, "Chrome Beam")])
W(99, "Glitchit", ["VOLT", "SPIRIT"], 195, (40, 50, 40, 65), 150, 58,
  lk("wisp", (80, 240, 200), (200, 255, 240), (255, 80, 200), (20, 40, 40), 0.5, eyes="dot"),
  "It lives inside old arcade machines and flickers between screens.",
  [("lv", 30, "Pixelynx")], [(6, "Zap")])
W(100, "Pixelynx", ["VOLT", "SPIRIT"], 345, (65, 90, 65, 125), 60, 180,
  lk("quad", (60, 200, 200), (200, 255, 240), (255, 80, 200), (255, 80, 200), 0.92, ears="pointy",
     tail="bolt", pat=("stripes",), pm="c3", eyes="glow", b=dict(ll=1.1)),
  "A lynx made of light and code. It blinks across city screens in an instant.",
  None, [(30, "Hex Bolt"), (38, "Volt Rush")])

# ------------------------------------------------------- the desert
W(101, "Stinglet", ["TOXIC", "EARTH"], 195, (40, 60, 55, 40), 190, 56,
  lk("crab", (210, 170, 90), (240, 220, 160), (150, 60, 160), INK, 0.52, tail="stinger", tc="c1"),
  "It hides under sand with only its stinger poking out.",
  [("lv", 30, "Scorpex")], [(6, "Venom Fang")])
W(102, "Scorpex", ["TOXIC", "EARTH"], 345, (70, 110, 100, 65), 60, 180,
  lk("crab", (170, 110, 60), (230, 190, 120), (150, 60, 170), INK, 0.98, tail="stinger", tc="c1", tsz=1.4,
     b=dict(claw=1.25), eyes="fierce"),
  "The desert's knight. Its armoured tail strikes faster than a sandstorm.",
  None, [(30, "Venom Lance"), (38, "Burrow Strike")])
W(103, "Fennik", ["EARTH"], 195, (40, 50, 40, 65), 190, 56,
  lk("quad", (236, 200, 140), (255, 240, 210), (255, 180, 170), (80, 50, 30), 0.55, ears="pointy", esz=1.45,
     tail="fluffy", pat=("tips", "belly"), b=dict(sn=0.35)),
  "Its huge ears hear beetles moving under the sand.",
  [("lv", 26, "Miragex")], [(5, "Quick Strike")])
W(104, "Miragex", ["EARTH", "MYSTIC"], 340, (70, 85, 65, 120), 60, 178,
  lk("quad", (240, 190, 110), (255, 240, 210), (120, 220, 255), (80, 170, 255), 0.95, ears="pointy", esz=1.35,
     tail="ribbon", tc="c3", x=("gem", "sparkle"), gc="c3", eyes="calm", b=dict(ll=1.2, sn=0.45)),
  "It bends the shimmering air to show travellers mirages of water.",
  None, [(26, "Mind Ripple"), (34, "Dust Storm")])
W(105, "Dunefin", ["EARTH", "DRAKE"], 210, (55, 65, 50, 40), 45, 64,
  lk("fish", (200, 160, 100), (250, 220, 170), (240, 110, 70), INK, 0.6, x=("fin",), b=dict(bl=1.1),
     pat=("belly",), mouth="fang"),
  "It swims through dunes as if they were water. Only its fin shows.",
  [("lv", 30, "Sandrake")], [(10, "Sand Cloak")])
W(106, "Sandrake", ["EARTH", "DRAKE"], 290, (68, 88, 68, 66), 45, 150,
  lk("serpent", (190, 140, 80), (250, 220, 160), (240, 100, 60), (255, 210, 80), 0.85, x=("fins", "sail"),
     sc="c3", pat=("underside",), horns="back", eyes="fierce", b=dict(th=1.1, rise=0.8)),
  "It tunnels in long loops beneath the desert, leaving ridges behind.",
  [("lv", 50, "Dunewyrm")], [(30, "Drake Claw")])
W(107, "Dunewyrm", ["EARTH", "DRAKE"], 410, (95, 120, 95, 100), 45, 270,
  lk("quad", (186, 128, 74), (240, 210, 150), (80, 200, 196), (90, 230, 230), 1.15, horns="ox",
     horn_c="ivory", x=("sail",), sc="c3", pat=("belly", "bands"), pm=(150, 96, 56), eyes="fierce",
     mouth="fangs", tail="club", tc="c1", b=dict(ll=0.85, lw=1.35, bl=1.3, bh=1.1, sn=0.8, neck=0.3)),
  "The king of the dunes. Its sail glows turquoise when sandstorms gather.",
  None, [(50, "Fault Line"), (55, "Drake Fury")])
W(108, "Cactling", ["GRASS"], 195, (50, 55, 50, 40), 190, 56,
  lk("plant", (90, 170, 100), (200, 240, 160), (255, 120, 170), INK, 0.52, b=dict(kind="cactus"),
     flower="c3"),
  "It stores water for weeks and shares it with thirsty travellers.",
  [("lv", 28, "Saguardo")], [(8, "Toughen Up")])
W(109, "Saguardo", ["GRASS", "BRAWL"], 340, (90, 105, 95, 50), 75, 175,
  lk("plant", (70, 150, 90), (180, 230, 150), (255, 110, 160), INK, 1.02, b=dict(kind="cactus", arms=1),
     flower="c3", eyes="fierce", mouth="flat"),
  "A spiny sentinel of the desert. It punches anyone who harms the oasis.",
  None, [(28, "Hammer Fist"), (36, "Thorn Storm")])
W(110, "Dillo", ["EARTH"], 195, (45, 50, 70, 30), 190, 56,
  lk("turtle", (200, 160, 120), (170, 130, 100), (255, 220, 200), INK, 0.52, sk=(230, 200, 170),
     x=("bands",)),
  "It rolls into a ball and bounces down dunes for fun.",
  [("lv", 26, "Armordillo")], [(6, "Toughen Up")])
W(111, "Armordillo", ["EARTH", "METAL"], 345, (80, 90, 125, 50), 75, 176,
  lk("turtle", (160, 160, 176), (110, 110, 130), (240, 200, 80), INK, 1.0, sk=(210, 180, 150),
     x=("spikes",), sc="c3", eyes="fierce"),
  "Its banded shell is harder than iron. It rolls down hills like a wrecking ball.",
  None, [(26, "Ironclad"), (34, "Iron Bash")])
W(112, "Gecklet", ["EARTH"], 195, (40, 52, 40, 63), 190, 56,
  lk("quad", (240, 180, 80), (255, 230, 170), (230, 90, 60), (40, 30, 20), 0.52, tail="thin", pat=("spots",),
     pm="c3", tsz=1.2, b=dict(ll=0.5, bl=1.25, sn=0.65, hr=0.82)),
  "It basks on hot rocks until it glows faintly orange.",
  [("item", "Sun Crystal", "Basilisun")], [(5, "Quick Strike")])
W(113, "Basilisun", ["EARTH", "FIRE"], 345, (70, 100, 75, 100), 60, 180,
  lk("quad", (240, 130, 50), (255, 220, 140), (255, 230, 90), (255, 230, 120), 0.98, tail="thin", x=("sail", "crest"),
     sc="c3", cc="c3", pat=("belly",), eyes="fierce", tsz=1.3, b=dict(ll=0.62, bl=1.35, sn=0.8, hr=0.78)),
  "It runs across the dunes so fast that the sand turns to glass behind it.",
  None, [(1, "Fire Bite"), (30, "Scorching Wind")])
W(114, "Sphinkit", ["MYSTIC"], 200, (50, 45, 50, 55), 120, 58,
  lk("quad", (230, 200, 130), (255, 240, 200), (80, 140, 220), (40, 90, 160), 0.56, ears="pointy",
     tail="thin", x=("headband",), bc="c3", eyes="calm", b=dict(sn=0.25)),
  "It asks riddles in its sleep. Nobody has answered one correctly.",
  [("lv", 32, "Sphynxar")], [(7, "Calm Focus")])
W(115, "Sphynxar", ["MYSTIC", "EARTH"], 360, (90, 85, 90, 95), 45, 186,
  lk("quad", (220, 180, 100), (255, 236, 190), (60, 120, 220), (60, 130, 220), 1.05, ears="pointy",
     x=("wings_feather", "headband", "gem"), bc="c3", gc="c3", wc="c2", wm="c1", eyes="calm", tail="thin",
     b=dict(ll=1.0, sn=0.3)),
  "Guardian of the old concert town in the desert. It lets only those pass who answer its riddle.",
  None, [(32, "Prism Beam"), (40, "Quake")])
W(116, "Joeyjab", ["BRAWL"], 200, (45, 60, 40, 55), 190, 58,
  lk("biped", (210, 150, 100), (250, 220, 180), (220, 60, 60), INK, 0.56, ears="long", esz=0.75,
     tail="taper", pat=("belly",), x=("headband",), bc="c3"),
  "It practises punches on cactus pads and pretends the spines do not hurt.",
  [("lv", 26, "Boxaroo")], [(5, "Jab")])
W(117, "Boxaroo", ["BRAWL"], 340, (85, 115, 70, 70), 75, 176,
  lk("biped", (190, 120, 76), (246, 214, 170), (220, 50, 50), INK, 1.0, ears="long", esz=0.75, tail="taper",
     tsz=1.2, pat=("belly",), x=("headband",), bc="c3", eyes="fierce", mouth="smirk", b=dict(bw=1.15)),
  "The desert's boxing champion. It wears its own red mittens with pride.",
  None, [(26, "Rising Fist"), (34, "Fury Rush")])

# ------------------------------------------------------- the volcano
W(118, "Magmite", ["FIRE"], 190, (45, 55, 50, 40), 190, 60,
  lk("blob", (240, 110, 50), (255, 200, 80), (255, 240, 150), (60, 20, 10), 0.52, x=("back_flames", "drip"),
     mouth="open"),
  "A blob of living lava. Its footprints harden into rock.",
  [("lv", 30, "Volcadon")], [(6, "Toughen Up")])
W(119, "Volcadon", ["FIRE", "STONE"], 360, (95, 112, 103, 50), 60, 190,
  lk("golem", (92, 66, 66), (130, 100, 90), (255, 120, 40), (255, 160, 60), 1.05, x=("cracks", "volcano"),
     eyes="fierce", b=dict(head=0)),
  "A walking volcano. When it is angry, smoke pours from the crater on its back.",
  None, [(30, "Rockfall"), (40, "Pyroclasm")])
W(120, "Salamini", ["FIRE"], 195, (40, 55, 40, 60), 190, 58,
  lk("quad", (250, 120, 90), (255, 220, 160), (255, 200, 60), INK, 0.54, tail="flame", ears="frill",
     ic="c3", pat=("spots",), pm="c3", b=dict(ll=0.5, bl=1.25, sn=0.6, hr=0.85)),
  "It bathes in hot springs. Its skin sizzles when it rains.",
  [("lv", 26, "Salamagma")], [(5, "Quick Strike")])
W(121, "Salamagma", ["FIRE", "DRAKE"], 345, (75, 100, 70, 100), 60, 180,
  lk("quad", (200, 60, 70), (255, 190, 110), (255, 200, 60), (255, 220, 90), 1.0, tail="flame", ears="frill",
     ic="c3", x=("back_flames",), pat=("belly", "spots"), pm=(255, 150, 60), eyes="fierce", mouth="fangs",
     tsz=1.3, b=dict(ll=0.55, bl=1.4, sn=0.8, hr=0.8)),
  "It swims through magma rivers. Volcanologists name eruptions after it.",
  None, [(26, "Drake Breath"), (36, "Blaze Burst")])
W(122, "Cinderwing", ["FIRE", "GALE"], 320, (65, 85, 60, 110), 90, 165,
  lk("bird", (230, 90, 50), (255, 200, 120), (255, 210, 80), (255, 220, 120), 0.9, x=("flame_head",
     "wings_feather"), wm="c3", tail="flame", b=dict(spread=1, hook=1), eyes="fierce"),
  "It nests in volcano vents. Its feathers drift down like glowing embers.",
  None, [(1, "Cinder Puff"), (24, "Air Blade"), (36, "Flare Dash")])
W(123, "Coalump", ["FIRE", "STONE"], 300, (75, 70, 110, 45), 120, 150,
  lk("golem", (70, 64, 70), (50, 44, 50), (255, 150, 60), (255, 170, 70), 0.62, x=("cracks", "rocks"), eyes="glow",
     b=dict(head=0)),
  "A chunk of coal that never stops smouldering. Miners keep one for warmth.",
  None, [(1, "Cinder Puff"), (20, "Rock Lob")])

# ------------------------------------------------------- the snow
W(124, "Frostling", ["FROST"], 195, (45, 50, 45, 55), 190, 60,
  lk("blob", (190, 230, 255), (240, 250, 255), (120, 200, 255), (40, 70, 120), 0.52, x=("crystals",),
     mouth="smile"),
  "It is born in fresh snow and loves building tiny ice sculptures.",
  [("lv", 30, "Glacimaw")], [(6, "Toughen Up")])
W(125, "Glacimaw", ["FROST", "STONE"], 370, (95, 115, 95, 65), 60, 195,
  lk("quad", (150, 200, 240), (230, 246, 255), (200, 240, 255), (40, 80, 160), 1.1, x=("crystals",),
     horns="crystal", eyes="fierce", mouth="fangs", b=dict(bh=1.25, ll=0.85, lw=1.4, sn=0.7)),
  "A glacier with jaws. Mountain climbers listen for its grinding steps.",
  None, [(30, "Rockfall"), (40, "Hoarfrost Fist")])
W(126, "Snowpuff", ["FROST", "NORMAL"], 200, (55, 45, 55, 45), 190, 60,
  lk("biped", (246, 246, 250), (200, 220, 240), (120, 180, 255), (40, 50, 80), 0.56, ears="round",
     pat=("belly",), x=("cheeks",)),
  "A round little cub that tumbles down snowy slopes on purpose.",
  [("lv", 32, "Blizzbear")], [(7, "Grumble")])
W(127, "Blizzbear", ["FROST", "BRAWL"], 355, (105, 112, 85, 53), 60, 190,
  lk("biped", (236, 240, 246), (170, 200, 230), (120, 180, 255), (40, 50, 80), 1.08, ears="round",
     pat=("belly",), x=("claws",), eyes="fierce", mouth="fangs", b=dict(bw=1.3, bh=1.15)),
  "When it roars, the mountain answers with an avalanche.",
  None, [(32, "Hammer Fist"), (40, "Hoarfrost Fist")])
W(128, "Pengwee", ["FROST", "WATER"], 195, (50, 45, 50, 50), 190, 58,
  lk("bird", (60, 70, 110), (246, 246, 250), (255, 180, 60), INK, 0.54, pat=("belly",), b=dict(round=1, ll=0.6)),
  "It slides on its belly across frozen lakes and squeaks with joy.",
  [("lv", 30, "Emperice")], [(6, "Water Dash")])
W(129, "Emperice", ["FROST", "WATER"], 345, (90, 90, 85, 80), 60, 178,
  lk("biped", (40, 50, 90), (246, 246, 250), (255, 200, 60), INK, 1.0, pat=("belly",), x=("crown",),
     eyes="calm", b=dict(beak=0.8, nohead=0, bw=1.15)),
  "It rules the frozen coast with dignity. Its crown is a crest of ice.",
  None, [(30, "Frost Beam"), (38, "Tide Crash")])
W(130, "Frostail", ["FROST"], 195, (40, 50, 40, 65), 150, 58,
  lk("quad", (230, 240, 255), (180, 210, 255), (140, 200, 255), (60, 100, 180), 0.56, ears="pointy",
     tail="fluffy", pat=("tips",), b=dict(sn=0.4)),
  "Its tail sparkles with frost. It only appears after fresh snowfall.",
  [("item", "Frost Crystal", "Aurorfox")], [(6, "Frost Breath")])
W(131, "Aurorfox", ["FROST", "MYSTIC"], 350, (70, 85, 70, 125), 45, 182,
  lk("quad", (200, 230, 250), (150, 250, 210), (210, 150, 255), (120, 80, 200), 0.98, ears="pointy",
     tail="ribbon", tc="c2", horns="crystal", x=("sparkle", "collar"), pc="c3", eyes="calm", tsz=1.4,
     b=dict(ll=1.15, sn=0.45)),
  "Its tails ripple with the colours of the northern lights.",
  None, [(1, "Moon Ray"), (34, "Frost Beam")])
W(132, "Flurrkin", ["FROST", "GALE"], 315, (60, 75, 60, 120), 90, 160,
  lk("wisp", (220, 240, 255), (255, 255, 255), (150, 210, 255), (60, 110, 190), 0.62, x=("cloud",),
     b=dict(arms=1)),
  "A gust of snowflakes with a mischievous grin. It loves snowball fights.",
  None, [(1, "Breeze Cut"), (20, "Icicle Dart"), (30, "Air Blade")])

# ------------------------------------------------------- ruins and old halls
W(133, "Maskling", ["SPIRIT"], 195, (45, 50, 45, 55), 190, 58,
  lk("wisp", (70, 60, 100), (246, 240, 230), (220, 60, 80), (255, 80, 90), 0.52, pat=("mask",), mk="c2",
     eyes="glow"),
  "It wears a mask it found in the ruins and will not show its real face.",
  [("lv", 30, "Masquire")], [(6, "Curse Wail")])
W(134, "Masquire", ["SPIRIT", "BRAWL"], 345, (75, 105, 80, 85), 60, 180,
  lk("biped", (60, 50, 90), (246, 240, 230), (220, 60, 80), (255, 80, 90), 1.0, pat=("mask",), mk="c2",
     x=("scarf", "claws"), sfc="c3", eyes="glow", mouth="none"),
  "A masked duelist of the old court. It bows before every battle.",
  None, [(30, "Palm Strike"), (38, "Phantom Claw")])
W(135, "Runeguard", ["STONE", "MYSTIC"], 360, (95, 95, 125, 45), 45, 200,
  lk("golem", (120, 110, 150), (90, 84, 120), (120, 240, 255), (120, 240, 255), 1.0, x=("runes",), eyes="glow",
     mouth="none"),
  "Ancient runes glow on its body. It was built to protect the secrets of the first musicians.",
  None, [(1, "Mind Spark"), (36, "Starfall")])
W(136, "Chimlet", ["METAL", "MYSTIC"], 195, (45, 40, 60, 50), 150, 58,
  lk("blob", (200, 210, 230), (150, 160, 190), (255, 210, 120), INK, 0.5, float=1, x=("bell", "bow"), bc=(220, 80, 120),
     b=dict(float=1), mouth="o"),
  "A tiny wind chime that rings whenever a friend comes near.",
  [("lv", 32, "Carillune")], [(6, "Charm Song")])
W(137, "Carillune", ["METAL", "MYSTIC"], 350, (80, 80, 105, 85), 60, 180,
  lk("jelly", (190, 196, 220), (130, 140, 170), (255, 220, 130), (60, 70, 120), 0.9, x=("halo",),
     b=dict(tentacles=4, tl=1.0), eyes="calm"),
  "A floating bell of the neon city. Its song calms even the angriest crowd.",
  None, [(32, "Chrome Beam"), (40, "Prism Beam")])
W(138, "Zephyrling", ["GALE"], 205, (45, 50, 45, 65), 120, 62,
  lk("serpent", (236, 240, 250), (190, 210, 240), (255, 220, 110), (60, 90, 160), 0.56, x=("cloud",),
     horns="small", horn_c="c3", pat=("underside",), b=dict(th=0.6, rise=0.8)),
  "A wisp of a sky serpent that rides the wind around the summit.",
  [("lv", 36, "Tempestral")], [(6, "Fair Wind")])
W(139, "Tempestral", ["GALE", "DRAKE"], 385, (85, 105, 85, 110), 45, 230,
  lk("serpent", (100, 100, 150), (200, 200, 232), (255, 220, 90), (255, 230, 120), 1.05, horns="bolt",
     horn_c="c3", x=("cloud", "mane"), mc=(236, 240, 250), pat=("bands",), pm="c3", eyes="fierce"),
  "Its coils hold a living storm. Pilots change course when they see it.",
  None, [(36, "Drake Pulse"), (44, "Tempest")])

# ------------------------------------------------------- Legends
W(140, "Aetherion", ["MYSTIC", "GALE"], 440, (106, 120, 100, 114), 5, 300,
  lk("quad", (246, 246, 252), (255, 220, 140), (140, 200, 255), (90, 140, 230), 1.15, ears="pointy",
     x=("wings_feather", "halo", "mane", "sparkle"), mc="c2", wc="c1", wm="c2", tail="ribbon", tc="c2",
     horns="unicorn", horn_c="c2", eyes="fierce", b=dict(ll=1.3, neck=0.5, sn=0.4)),
  "The guardian of the sky. Legends say it drew the first map of the world from above.",
  None, [(1, "Aether Lance"), (50, "Tempest")])
W(141, "Solarion", ["FIRE", "MYSTIC"], 440, (100, 125, 95, 120), 5, 300,
  lk("quad", (255, 190, 70), (255, 240, 180), (255, 120, 50), (255, 100, 40), 1.15, ears="pointy",
     x=("mane", "halo", "back_flames"), mc="c3", tail="flame", eyes="fierce", mouth="fangs",
     b=dict(ll=1.2, sn=0.55)),
  "It walks the desert at noon. Where it steps, the sand blooms with flowers of light.",
  None, [(1, "Solar Burst"), (50, "Pyroclasm")])
W(142, "Noctyra", ["SHADE", "MYSTIC"], 440, (100, 115, 100, 125), 5, 300,
  lk("moth", (40, 40, 90), (150, 170, 255), (255, 240, 170), (255, 240, 170), 1.15, eyespots=1,
     pat=("spots", "tips"), x=("crown",), b=dict(ws=1.25, tails=1), hc=(70, 70, 130), eyes="glow"),
  "It appears only on moonless nights. Its wings hold every star that has ever fallen.",
  None, [(1, "Moon Ray"), (50, "Starfall")])
W(143, "Umbravex", ["SHADE", "DRAKE"], 420, (90, 120, 85, 125), 3, 280,
  lk("quad", (48, 36, 70), (210, 40, 84), (210, 40, 84), (255, 60, 90), 1.05, ears="pointy", horns="spike",
     x=("spikes", "mane"), eyes="fierce", mouth="fangs", b=dict(ll=1.2, sn=0.7), mc="c1"),
  "A beast born from the last dark note of the Great Dissonance. Its shadow moves even when it stands still.",
  None, [(1, "Midnight Rend"), (50, "Drake Fury")])

W(144, "Trillet", ["NORMAL", "GALE"], 200, (48, 40, 44, 68), 90, 60,
  lk("bird", (96, 196, 176), (255, 242, 206), (255, 176, 84), (70, 60, 40), 0.55, ears="tuft", pat=("belly",),
     x=("notes",), wm=(255, 214, 120), b=dict(beak=0.45, turn=0.3)),
  "It learns every tune it hears and hums it back a little happier.",
  [("bond", 3, "Maestrill")], [(5, "Charm Song"), (12, "Lullaby")])
W(145, "Maestrill", ["MYSTIC", "GALE"], 345, (80, 62, 72, 100), 45, 178,
  lk("bird", (58, 150, 150), (255, 226, 150), (255, 176, 84), (60, 40, 40), 0.92, x=("crest", "notes"), cc="c2", tail="lyre",
     pat=("belly",), eyes="calm", wm=(255, 206, 110), tsz=0.9, b=dict(beak=0.6, tl=0.8)),
  "When it raises its tail, even the wind waits for the first note.",
  None, [(26, "Lullaby"), (34, "Moon Ray")])
W(146, "Vernalope", ["GRASS", "MYSTIC"], 410, (95, 85, 90, 120), 3, 270,
  lk("quad", (186, 226, 150), (255, 246, 236), (255, 150, 186), (60, 110, 70), 1.05, ears="pointy", horns="antler", antler_leaves=1, al="c3",
     horn_c=(222, 190, 150), tail="leaf", tc2="c3", pat=("belly", "spots"), x=("flower", "sparkle", "petalmane"), spark=(255, 190, 214),
     eyes="calm", b=dict(ll=1.35, lw=0.88, neck=0.75, sn=0.45)),
  "Guardian of spring. Where its hooves touch the ground, the first flowers of the year open.",
  None, [(1, "Moon Ray"), (50, "Solar Lance")])
W(147, "Solstallion", ["FIRE", "DRAKE"], 410, (90, 115, 80, 120), 3, 270,
  lk("quad", (250, 204, 104), (255, 244, 206), (240, 92, 44), (140, 60, 30), 1.08, ears="pointy", esz=0.8, tail="horse", tc="c3",
     x=("horsemane", "sparkle"), mc="c3", horns="unicorn", horn_c="gold", pat=("socks",), eyes="fierce", mouth="smile",
     b=dict(ll=1.45, lw=0.92, neck=0.95, sn=0.95, hr=0.86)),
  "Guardian of summer. It gallops along the horizon on the longest day and pulls the sun behind it.",
  None, [(1, "Drake Breath"), (50, "Drake Fury")])
W(148, "Equinoxen", ["EARTH", "GRASS"], 410, (115, 110, 105, 60), 3, 270,
  lk("quad", (178, 98, 56), (244, 196, 116), (232, 140, 44), (90, 60, 30), 1.12, ears="floppy", horns="ox", hsz=1.45, horn_c="gold",
     x=("tree", "leafmane"), crown_c="c3", tail="leaf", tc2="c3", pat=("socks",), eyes="calm",
     b=dict(bh=1.18, bl=1.12, ll=0.95, lw=1.35, sn=0.75)),
  "Guardian of autumn. It carries one ripe tree on its back and lets the hungry eat first.",
  None, [(1, "Quake"), (50, "Solar Lance")])
W(149, "Boreowl", ["FROST", "GALE"], 410, (100, 75, 100, 110), 3, 270,
  lk("bird", (232, 240, 252), (150, 188, 238), (255, 214, 110), (70, 120, 230), 1.05, ears="tuft", x=("wings_feather", "crystals", "sparkle"),
     spark=(200, 236, 255), cc="c2", wc="c1", wm="c2", pat=("belly",), eyes="calm",
     b=dict(round=1, spread=1, beak=0.4, turn=0.1), es=1.2),
  "Guardian of winter. Its wings are so quiet that snow falls louder.",
  None, [(1, "Frost Beam"), (50, "Tempest")])
W(150, "Nullaby", ["METAL", "SPIRIT"], 430, (105, 80, 120, 90), 3, 290,
  lk("doll", (238, 236, 244), (196, 200, 220), (104, 92, 176), (120, 110, 200), 1.05, eyes="calm", mouth="none"),
  "People built it to swallow one sad song. It learned to swallow all of them.",
  None, [(1, "Lullaby"), (50, "Moon Ray")])
W(151, "Lyrawyn", ["MYSTIC", "GALE"], 440, (110, 80, 100, 130), 3, 300,
  lk("bird", (250, 246, 238), (176, 224, 246), (255, 204, 104), (80, 110, 200), 1.02, horns="lyre", horn_c="gold", hsz=1.0,
     tail="ribbon", tc="c2", tsz=1.25, x=("wings_feather", "notes", "sparkle"), wc="c1", wm="c2", eyes="calm",
     b=dict(neck=0.9, spread=1, beak=0.5, ws=1.0, ll=0.8)),
  "The first singer. Every song in Lirien is a memory of the one it sang to wake the world.",
  None, [(1, "Charm Song"), (50, "Starfall")])

# ---------------------------------------------------------------- tables
STARTERS = ["Emberkit", "Puddlet", "Sproutle"]
STARTER_LINES = {
    "Emberkit": ["Emberkit", "Flarelynx", "Pyrolynx"],
    "Puddlet": ["Puddlet", "Torrentail", "Abyssurge"],
    "Sproutle": ["Sproutle", "Thornback", "Elderoak"],
}
CHOIR = ["Vernalope", "Solstallion", "Equinoxen", "Boreowl"]
LEGENDARY = {"Aetherion", "Solarion", "Noctyra", "Umbravex", "Nullaby", "Lyrawyn"} | set(CHOIR)

# which crystal evolves which species
CRYSTALS = {}
for _n, _sp in SPECIES.items():
    for _rule in _sp["evo"]:
        if _rule[0] == "item":
            CRYSTALS.setdefault(_rule[1], []).append(_n)

_PREV = {}
for _n, _sp in SPECIES.items():
    for _rule in _sp["evo"]:
        _PREV[_rule[2]] = _n


def evo_by_level(name, level, phase="day", hearts=0, weather="", zone=""):
    """Species this one becomes on growing to this level under these conditions, or None."""
    for rule in SPECIES[name]["evo"]:
        kind = rule[0]
        if kind == "lv" and level >= rule[1]:
            if len(rule) == 4 and (rule[3] == "night") != (phase in ("night", "dusk")):
                continue
            return rule[2]
        if kind == "bond" and hearts >= rule[1]:
            return rule[2]
        if kind == "weather" and weather == rule[1] and level >= rule[3]:
            return rule[2]
        if kind == "place" and zone == rule[1] and level >= rule[3]:
            return rule[2]
    return None


def evo_by_item(name, item):
    for rule in SPECIES[name]["evo"]:
        if rule[0] == "item" and rule[1] == item:
            return rule[2]
    return None


def evo_hint(name):
    """How this species evolves, one short text per way."""
    parts = []
    for rule in SPECIES[name]["evo"]:
        if rule[0] == "lv":
            parts.append("Level %d%s" % (rule[1], {"day": " by day", "night": " at night"}.get(rule[3], "") if len(rule) == 4 else ""))
        elif rule[0] == "bond":
            parts.append("Level up with %d hearts" % rule[1])
        elif rule[0] == "weather":
            parts.append("Level %d in a %s" % (rule[3], rule[1]))
        elif rule[0] == "place":
            parts.append("Level %d at a special place" % rule[3])
        else:
            parts.append(rule[1])
    return parts


def evolutions(name):
    return [rule[2] for rule in SPECIES[name]["evo"]]


def previous(name):
    return _PREV.get(name)


def family(name):
    """The whole evolution family, base form first."""
    base = name
    while previous(base):
        base = previous(base)
    out, todo = [], [base]
    while todo:
        n = todo.pop(0)
        if n not in out:
            out.append(n)
            todo.extend(evolutions(n))
    return out


_learnsets = {}


def learnset(name):
    """Level-sorted list of (level, move) for a species."""
    if name in _learnsets:
        return _learnsets[name]
    sp = SPECIES[name]
    moves = {}

    def add(lv, mv):
        if mv not in moves or moves[mv] > lv:
            moves[mv] = lv

    t1 = sp["types"][0]
    for lv, mv in LADDERS[t1]:
        add(lv, mv)
    if t1 != "NORMAL":
        for lv, mv in LADDERS["NORMAL"][:3]:
            add(lv, mv)
    if len(sp["types"]) > 1:
        for i, (lv, mv) in enumerate(LADDERS[sp["types"][1]]):
            add(max(1, lv + 5) if i else 6, mv)
    for lv, mv in COMMON + [m for t in sp["types"] for m in EXTRA_LADDER.get(t, [])] + sp["extra"]:
        add(lv, mv)
    result = sorted(((lv, mv) for mv, lv in moves.items()), key=lambda x: (x[0], x[1]))
    _learnsets[name] = result
    return result


def dex_order():
    return sorted(SPECIES, key=lambda n: SPECIES[n]["num"])
