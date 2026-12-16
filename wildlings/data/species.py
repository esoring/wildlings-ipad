"""All Wildling species.

Fields: types, base (hp, atk, def, spd), catch rate (0-255), base xp yield,
evo (level, species) or None, look (sprite recipe), dex text, extra learnset.
"""
from .moves import LADDERS


def _s(num, types, base, catch, xp, evo, shape, c1, c2, feats, size, dex, extra=None):
    return {
        "num": num, "types": types, "base": base, "catch": catch, "xp": xp, "evo": evo,
        "look": {"shape": shape, "c1": c1, "c2": c2, "feats": feats, "size": size},
        "dex": dex, "extra": extra or [],
    }


SPECIES = {
    # --- Starters ---------------------------------------------------------
    "Emberkit": _s(1, ["FIRE"], (39, 52, 43, 65), 45, 62, (16, "Flarelynx"), "quad",
                   (236, 112, 48), (255, 214, 102), ["ears_pointy", "flame_tail"], 0.62,
                   "A playful kit whose tail flame flickers brighter when it is happy.",
                   [(7, "Scratch"), (14, "Sharpen")]),
    "Flarelynx": _s(2, ["FIRE"], (58, 70, 60, 82), 45, 142, (34, "Pyrolynx"), "quad",
                    (222, 84, 42), (255, 200, 80), ["ears_pointy", "flame_tail", "mane"], 0.82,
                    "It stalks prey through dry grass, its mane smouldering like coals.",
                    [(30, "Swift Dash")]),
    "Pyrolynx": _s(3, ["FIRE"], (78, 100, 78, 100), 45, 236, None, "quad",
                   (200, 52, 40), (255, 190, 60), ["ears_pointy", "flame_tail", "mane", "horns"], 1.0,
                   "Legends say a single roar from Pyrolynx can melt a glacier."),
    "Puddlet": _s(4, ["WATER"], (44, 48, 65, 43), 45, 63, (16, "Torrentail"), "quad",
                  (84, 160, 232), (200, 240, 255), ["fins", "tail_long"], 0.6,
                  "It keeps its skin moist by rolling in morning dew.",
                  [(7, "Harden"), (14, "Quick Strike")]),
    "Torrentail": _s(5, ["WATER"], (59, 63, 80, 58), 45, 142, (34, "Abyssurge"), "quad",
                     (60, 128, 220), (190, 230, 255), ["fins", "tail_long", "spikes"], 0.82,
                     "Its powerful tail can launch it across rivers in a single bound.",
                     [(30, "Headbutt")]),
    "Abyssurge": _s(6, ["WATER"], (79, 83, 100, 78), 45, 236, None, "serpent",
                    (40, 90, 200), (170, 220, 255), ["fins", "horns", "spikes"], 1.0,
                    "A sea serpent said to command the tides of the deep ocean."),
    "Sproutle": _s(7, ["GRASS"], (45, 49, 49, 45), 45, 64, (16, "Thornback"), "quad",
                   (120, 200, 90), (230, 250, 160), ["leaf_head"], 0.6,
                   "The leaf on its head sways toward the sun all day long.",
                   [(7, "Toxic Mist"), (14, "Harden")]),
    "Thornback": _s(8, ["GRASS"], (60, 62, 63, 60), 45, 142, (34, "Elderoak"), "quad",
                    (80, 170, 70), (200, 240, 140), ["leaf_head", "spikes"], 0.82,
                    "Thorny vines along its back protect it from predators.",
                    [(30, "Mend")]),
    "Elderoak": _s(9, ["GRASS", "STONE"], (80, 82, 100, 80), 45, 236, None, "quad",
                   (60, 140, 64), (150, 112, 70), ["tree_back", "leaf_head"], 1.0,
                   "An entire grove grows on its back. It has walked the land for centuries."),
    # --- Meadow -----------------------------------------------------------
    "Fluffin": _s(10, ["NORMAL"], (40, 45, 40, 56), 255, 50, (18, "Hopscarf"), "biped",
                  (240, 226, 204), (250, 180, 190), ["ears_long"], 0.55,
                  "Timid and fluffy. Its long ears hear danger from far away.",
                  [(12, "Swift Dash"), (20, "Mend")]),
    "Hopscarf": _s(11, ["NORMAL"], (70, 85, 65, 95), 120, 140, None, "biped",
                   (226, 208, 178), (220, 60, 70), ["ears_long", "scarf"], 0.85,
                   "A swift fighter whose scarf flutters like a battle flag.",
                   [(24, "Sharpen"), (33, "Mega Impact")]),
    "Peeplet": _s(12, ["NORMAL", "GALE"], (40, 45, 40, 56), 255, 50, (14, "Gustwing"), "bird",
                  (200, 160, 110), (250, 230, 200), [], 0.5,
                  "It chirps loudly at dawn, waking up entire villages."),
    "Gustwing": _s(13, ["NORMAL", "GALE"], (63, 60, 55, 71), 120, 122, (32, "Stormtalon"), "bird",
                   (150, 120, 90), (240, 220, 180), ["crest"], 0.75,
                   "It patrols its territory riding warm air currents."),
    "Stormtalon": _s(14, ["GALE", "VOLT"], (83, 90, 75, 101), 45, 216, None, "bird",
                     (90, 90, 140), (255, 220, 90), ["crest", "tail_feathers"], 1.0,
                     "Lightning crackles from its wings when it dives through storm clouds.",
                     [(36, "Volt Bolt")]),
    "Beetlit": _s(15, ["GRASS"], (40, 40, 55, 40), 255, 45, (20, "Mantiscythe"), "bug",
                  (150, 200, 60), (80, 124, 40), ["antenna"], 0.5,
                  "It burrows under fallen leaves and nibbles on roots."),
    "Mantiscythe": _s(16, ["GRASS", "GALE"], (70, 105, 70, 90), 90, 160, None, "bug",
                      (100, 190, 80), (220, 250, 150), ["antenna", "blades", "wings"], 0.85,
                      "Its scythe-like arms can cut through a tree trunk in one swing.",
                      [(22, "Air Blade")]),
    "Zapling": _s(17, ["VOLT"], (35, 50, 35, 85), 190, 60, (24, "Voltaur"), "blob",
                  (255, 220, 60), (255, 150, 50), ["ears_pointy", "bolt_tail"], 0.5,
                  "It stores static in its cheeks by rubbing against wool.",
                  [(8, "Quick Strike")]),
    "Voltaur": _s(18, ["VOLT"], (70, 90, 60, 110), 75, 180, None, "quad",
                  (255, 210, 50), (60, 60, 84), ["mane", "bolt_tail", "horns"], 0.9,
                  "It gallops faster than a thunderclap and leaves scorch marks behind."),
    # --- Forest -----------------------------------------------------------
    "Mossnail": _s(19, ["GRASS"], (50, 40, 70, 25), 190, 58, (22, "Shellmoss"), "blob",
                   (176, 190, 130), (110, 160, 70), ["shell", "antenna"], 0.55,
                   "Moss grows on its shell. It moves slowly but never gives up.",
                   [(6, "Harden"), (16, "Mend")]),
    "Shellmoss": _s(20, ["GRASS", "STONE"], (80, 65, 110, 30), 75, 160, None, "blob",
                    (150, 166, 116), (90, 140, 60), ["shell", "antenna", "spikes"], 0.85,
                    "Its shell is as hard as granite and covered in tiny flowers."),
    "Gloomoth": _s(21, ["SHADE"], (45, 45, 40, 60), 190, 55, (22, "Duskmoth"), "bug",
                   (120, 90, 160), (60, 40, 90), ["wings", "antenna"], 0.55,
                   "It only flies at night, drawn to the light of campfires."),
    "Duskmoth": _s(22, ["SHADE", "GALE"], (70, 75, 60, 95), 75, 165, None, "bug",
                   (90, 60, 140), (230, 200, 90), ["wings", "antenna", "eyespots"], 0.9,
                   "The eye patterns on its wings hypnotize anyone who stares too long.",
                   [(24, "Lullaby")]),
    "Lumimote": _s(23, ["MYSTIC"], (45, 35, 45, 60), 120, 65, (28, "Auralis"), "wisp",
                   (250, 240, 200), (170, 220, 255), ["sparkle"], 0.5,
                   "A drifting mote of light. Travelers who follow it never get lost.",
                   [(14, "Mend")]),
    "Auralis": _s(24, ["MYSTIC"], (80, 80, 75, 95), 45, 190, None, "biped",
                  (240, 220, 255), (150, 200, 255), ["wings", "crown", "sparkle"], 0.9,
                  "It dances under the aurora. Its song can calm any storm."),
    # --- Caves ------------------------------------------------------------
    "Pebblit": _s(25, ["STONE"], (40, 70, 85, 20), 255, 60, (25, "Bouldrum"), "golem",
                  (152, 142, 132), (112, 102, 96), [], 0.5,
                  "It is often mistaken for an ordinary rock and stepped on.",
                  [(6, "Harden")]),
    "Bouldrum": _s(26, ["STONE"], (80, 105, 125, 30), 90, 175, None, "golem",
                   (130, 120, 110), (90, 80, 76), ["spikes"], 1.0,
                   "It drums on its own chest, causing small earthquakes."),
    "Echowing": _s(27, ["SHADE", "GALE"], (40, 45, 35, 70), 190, 55, (24, "Sonarix"), "bird",
                   (90, 80, 124), (200, 150, 200), ["ears_pointy", "bat_wings"], 0.5,
                   "It maps dark caves with high-pitched squeaks."),
    "Sonarix": _s(28, ["SHADE", "GALE"], (75, 80, 70, 100), 90, 165, None, "bird",
                  (70, 60, 112), (220, 120, 200), ["ears_pointy", "bat_wings"], 0.85,
                  "Its sonic screech can shatter stone walls."),
    "Crystite": _s(29, ["STONE", "MYSTIC"], (60, 60, 95, 50), 120, 140, None, "blob",
                   (160, 230, 240), (120, 140, 200), ["crystal"], 0.6,
                   "It feeds on minerals. Its crystals glow brighter in the dark."),
    # --- Coast ------------------------------------------------------------
    "Bubblop": _s(30, ["WATER"], (45, 40, 45, 65), 255, 55, (26, "Coralisk"), "fish",
                  (110, 180, 240), (240, 250, 255), [], 0.5,
                  "It blows bubbles to confuse predators, then darts away."),
    "Coralisk": _s(31, ["WATER", "STONE"], (80, 85, 95, 75), 90, 175, None, "serpent",
                   (240, 120, 140), (255, 220, 200), ["spikes", "coral"], 0.95,
                   "A living reef. Small fish make their homes in its coral spines."),
    "Pinchell": _s(32, ["WATER", "STONE"], (45, 70, 80, 40), 190, 60, (28, "Clawdron"), "bug",
                   (230, 100, 70), (250, 200, 170), ["claws"], 0.55,
                   "It pinches anything that comes near, including its own trainer."),
    "Clawdron": _s(33, ["WATER", "STONE"], (75, 110, 115, 55), 75, 175, None, "bug",
                   (200, 70, 60), (250, 190, 150), ["claws", "spikes"], 0.95,
                   "Its giant claw can crack boulders like walnuts."),
    # --- Volcano ----------------------------------------------------------
    "Magmite": _s(34, ["FIRE"], (45, 55, 50, 40), 190, 60, (30, "Volcadon"), "blob",
                  (100, 80, 80), (255, 120, 40), ["lava_cracks"], 0.55,
                  "Its body is cooled lava. Touching it will burn your fingers."),
    "Volcadon": _s(35, ["FIRE", "STONE"], (90, 110, 105, 50), 60, 190, None, "golem",
                   (84, 62, 62), (255, 110, 30), ["lava_cracks", "volcano_back"], 1.0,
                   "A walking volcano. When it is angry, the crater on its back erupts."),
    "Cinderwing": _s(36, ["FIRE", "GALE"], (65, 85, 60, 95), 90, 160, None, "bird",
                     (240, 90, 50), (255, 220, 80), ["crest", "flame_tail"], 0.8,
                     "It nests inside active craters and bathes in embers."),
    # --- Frostpeak --------------------------------------------------------
    "Frostling": _s(37, ["FROST"], (45, 50, 45, 55), 190, 60, (35, "Glacimaw"), "biped",
                    (180, 220, 255), (240, 250, 255), ["crystal"], 0.55,
                    "It giggles as it makes snowflakes fall from clear skies."),
    "Glacimaw": _s(38, ["FROST", "STONE"], (95, 115, 95, 75), 60, 200, None, "quad",
                   (140, 190, 240), (230, 245, 255), ["spikes", "horns"], 1.0,
                   "Its icy jaws can freeze a waterfall solid in an instant."),
    "Snowpuff": _s(39, ["FROST", "NORMAL"], (55, 45, 55, 45), 190, 60, (33, "Blizzbear"), "blob",
                   (250, 250, 255), (170, 200, 240), ["ears_round"], 0.55,
                   "It rolls down mountain slopes and grows bigger as it goes."),
    "Blizzbear": _s(40, ["FROST"], (100, 110, 85, 55), 60, 190, None, "biped",
                    (240, 245, 255), (150, 180, 230), ["ears_round", "claws"], 1.0,
                    "One swipe of its paw summons a whiteout."),
    # --- Ruins ------------------------------------------------------------
    "Wispur": _s(41, ["SHADE"], (40, 50, 40, 70), 150, 60, (38, "Phantorch"), "wisp",
                 (130, 90, 200), (200, 160, 255), [], 0.5,
                 "A lonely wisp that follows travelers, hoping to be noticed."),
    "Phantorch": _s(42, ["SHADE", "FIRE"], (70, 100, 65, 100), 60, 185, None, "wisp",
                    (100, 60, 170), (120, 255, 180), ["flame_top", "crown"], 0.9,
                    "Its ghostly green flame burns without heat and lures the lost.",
                    [(38, "Blaze Burst")]),
    "Runeguard": _s(43, ["STONE", "MYSTIC"], (95, 95, 120, 45), 45, 200, None, "golem",
                    (120, 110, 150), (120, 240, 255), ["runes"], 1.0,
                    "An ancient guardian built to protect the ruins. Its runes still glow."),
    # --- Legendary / special ---------------------------------------------
    "Aetherion": _s(44, ["MYSTIC", "GALE"], (106, 120, 100, 110), 8, 300, None, "bird",
                    (250, 250, 255), (255, 210, 120), ["crest", "tail_feathers", "crown", "sparkle"], 1.2,
                    "The guardian of Skyreach. It is said to appear only to trainers with a true bond.",
                    [(1, "Aether Lance"), (1, "Mend")]),
    "Umbravex": _s(45, ["SHADE"], (85, 115, 80, 100), 0, 220, None, "quad",
                   (44, 32, 64), (210, 40, 84), ["ears_pointy", "spikes", "horns", "mane"], 1.0,
                   "A creature twisted by the Umbral Shard. It knows only hunger for power.",
                   [(1, "Umbral Rend")]),
}

STARTERS = ["Emberkit", "Puddlet", "Sproutle"]
# Rival picks the starter that beats yours
RIVAL_COUNTER = {"Emberkit": "Puddlet", "Puddlet": "Sproutle", "Sproutle": "Emberkit"}
STARTER_LINES = {
    "Emberkit": ["Emberkit", "Flarelynx", "Pyrolynx"],
    "Puddlet": ["Puddlet", "Torrentail", "Abyssurge"],
    "Sproutle": ["Sproutle", "Thornback", "Elderoak"],
}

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
    for lv, mv in sp["extra"]:
        add(lv, mv)
    result = sorted(((lv, mv) for mv, lv in moves.items()), key=lambda x: (x[0], x[1]))
    _learnsets[name] = result
    return result


def dex_order():
    return sorted(SPECIES, key=lambda n: SPECIES[n]["num"])
