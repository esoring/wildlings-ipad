"""Blueprint of Lirien: coastline, biomes, rivers, roads, towns and landmarks.

Shared by the world builder (tools/gen_world.py), which paints the land from it, and by the
game, which needs the same buildings, doors and names. Outlines are written in the pixels of
the design picture they were traced from; P() turns those into tiles.
"""

W, H = 304, 208          # size of the continent in tiles
CHUNK = 16               # tiles per chunk side


def P(x, y):
    """Design-picture pixels -> tile coordinates."""
    return ((x - 100) / 3.7, (y - 125) / 3.7)


def _poly(*pts):
    return [P(x, y) for x, y in pts]


MAINLAND = _poly(
    (116, 318), (118, 285), (122, 250), (132, 225), (150, 208), (172, 190), (200, 180), (235, 178), (262, 186),
    (290, 190), (320, 188), (350, 178), (376, 172), (386, 152), (404, 138), (430, 134), (456, 140), (474, 156),
    (486, 172), (505, 166), (520, 152), (545, 156), (575, 148), (610, 142), (640, 134), (668, 128), (700, 134),
    (730, 140), (765, 148), (800, 158), (830, 162), (850, 178), (864, 194), (880, 184), (905, 184), (918, 196),
    (950, 199), (990, 201), (1015, 210), (1037, 226), (1050, 250), (1066, 272), (1088, 286), (1120, 298),
    (1160, 300), (1192, 316), (1202, 345), (1202, 385), (1194, 412), (1188, 432), (1168, 442), (1174, 470),
    (1152, 492), (1138, 520), (1130, 560), (1120, 600), (1132, 620), (1162, 633), (1187, 658), (1207, 690),
    (1210, 715), (1197, 747), (1172, 768), (1152, 792), (1110, 810), (1077, 814), (1062, 837), (1050, 862),
    (1030, 868), (1012, 850), (998, 828), (965, 817), (935, 807), (905, 788), (878, 778), (858, 784), (842, 773),
    (848, 757), (868, 744), (884, 726), (904, 706), (925, 692), (948, 660), (930, 650), (912, 668), (888, 692),
    (863, 714), (835, 732), (800, 747), (765, 754), (735, 752), (706, 764), (682, 770), (662, 756), (646, 748),
    (560, 748), (545, 762), (520, 777), (500, 792), (480, 814), (455, 824), (425, 820), (400, 810), (370, 792),
    (340, 770), (300, 754), (262, 744), (225, 724), (200, 707), (178, 696), (188, 680), (194, 655), (175, 632),
    (160, 610), (160, 585), (172, 565), (195, 545), (216, 534), (240, 524), (270, 520), (300, 511), (316, 498),
    (312, 470), (300, 450), (270, 428), (244, 420), (232, 396), (205, 378), (170, 366), (140, 351), (122, 335))

# name -> outline of an island
ISLANDS = {
    "fermata_a": _poly((160, 484), (172, 470), (190, 466), (208, 474), (214, 488), (204, 502), (184, 506), (168, 500)),
    "fermata_b": _poly((134, 508), (146, 498), (164, 502), (170, 514), (158, 524), (140, 522)),
    "gull_rock": _poly((254, 484), (264, 476), (276, 482), (276, 492), (262, 496), (254, 492)),
    "twin_rocks": _poly((122, 720), (134, 710), (148, 716), (150, 728), (136, 734), (124, 730)),
    "twin_rocks2": _poly((148, 764), (160, 756), (174, 762), (174, 772), (160, 778), (148, 772)),
    "palmsong": _poly((192, 826), (206, 806), (232, 796), (262, 796), (292, 804), (312, 822), (310, 842), (286, 856),
                      (252, 860), (218, 854), (198, 842)),
    "refrain": _poly((640, 846), (656, 826), (690, 808), (724, 800), (742, 786), (768, 786), (796, 802), (816, 820),
                     (836, 840), (836, 860), (806, 872), (764, 866), (726, 864), (690, 862), (656, 862)),
    "hermits_rest": _poly((1078, 208), (1088, 190), (1110, 180), (1138, 184), (1152, 200), (1144, 218), (1118, 230),
                          (1092, 226)),
    "driftglass": _poly((1144, 548), (1154, 528), (1168, 522), (1182, 534), (1190, 552), (1180, 568), (1160, 572),
                        (1146, 562)),
}

# rivers: list of (x, y, half width) in picture pixels
LENTO = [(905, 205, 6), (886, 240, 9), (870, 268, 10), (846, 290, 11), (820, 308, 12), (808, 332, 12), (816, 360, 12),
         (834, 378, 12), (836, 402, 12), (822, 428, 12), (828, 455, 13), (850, 474, 13), (860, 500, 14), (850, 530, 14),
         (866, 556, 14), (905, 566, 13), (946, 570, 13), (974, 590, 13), (972, 616, 13), (952, 640, 14), (938, 664, 15),
         (916, 692, 18), (890, 716, 22)]
SILVERBROOK = [(505, 394, 9), (498, 420, 9), (506, 446, 9), (494, 466, 9), (462, 468, 9), (438, 460, 9), (428, 438, 10),
               (404, 426, 12), (384, 432, 13), (366, 446, 11), (342, 442, 10), (326, 416, 10), (296, 402, 10),
               (262, 396, 12), (236, 392, 14)]
HIGHBROOK = [(622, 296, 6), (616, 314, 8), (604, 332, 10)]       # falls from the peaks into the lake
RIVERS = {"lento": LENTO, "silverbrook": SILVERBROOK, "highbrook": HIGHBROOK}
LAKES = {
    "legato": _poly((500, 398), (506, 376), (528, 360), (546, 340), (574, 322), (604, 318), (626, 326), (628, 344),
                    (606, 354), (574, 362), (552, 376), (540, 394), (520, 406)),
    "mirror_pond": _poly((332, 236), (350, 228), (368, 236), (366, 250), (346, 254), (334, 248)),
    "fen_a": _poly((300, 470), (322, 462), (340, 470), (336, 486), (316, 490), (302, 484)),
    "quaver_pond": _poly((560, 548), (580, 540), (598, 550), (592, 566), (568, 568), (558, 560)),
    "lull_pond": _poly((416, 640), (438, 630), (458, 640), (452, 656), (428, 660), (416, 652)),
    "russet_tarn": _poly((890, 340), (906, 330), (922, 338), (920, 352), (902, 358), (890, 352)),
}

# polygons painted over each other in this order
BIOMES = [
    ("spring", _poly((90, 120), (500, 120), (500, 470), (300, 500), (90, 460))),
    ("summer", _poly((90, 460), (300, 500), (420, 520), (640, 560), (900, 600), (960, 640), (1100, 900), (90, 900))),
    ("autumn", _poly((840, 180), (1100, 180), (1230, 300), (1230, 640), (960, 640), (880, 560), (850, 470),
                     (830, 420), (810, 340))),
    ("snow", _poly((470, 120), (880, 120), (872, 250), (850, 292), (800, 318), (770, 322), (742, 312), (690, 318),
                   (650, 300), (600, 296), (560, 286), (520, 270), (492, 236), (476, 190))),
    ("desert", _poly((1040, 318), (1000, 338), (992, 380), (962, 418), (992, 446), (984, 472), (934, 492), (944, 514),
                     (1000, 512), (1046, 522), (1070, 560), (1100, 596), (1150, 600), (1230, 480), (1230, 300),
                     (1120, 290), (1062, 306))),
    ("ash", _poly((996, 640), (1040, 612), (1110, 606), (1165, 628), (1230, 680), (1230, 760), (1152, 800), (1090, 778),
                  (1030, 770), (984, 724), (974, 676))),
    ("marsh", _poly((262, 420), (300, 408), (336, 428), (360, 456), (420, 446), (430, 478), (390, 500), (340, 520),
                    (300, 520), (262, 500))),
]
# quarters whose season can be frozen by the Hush
QUARTER_OF_BIOME = {"spring": 0, "summer": 1, "autumn": 2, "snow": 3, "desert": 1, "ash": 1, "marsh": 0, "centre": 2}

FORESTS = [      # outline, density 0..1
    (_poly((124, 230), (170, 190), (250, 180), (330, 190), (380, 180), (386, 260), (340, 300), (260, 340), (180, 352),
           (126, 320)), 0.95),                                             # Murmurwood
    (_poly((370, 230), (480, 190), (520, 280), (500, 330), (430, 350), (360, 340), (340, 300)), 0.85),
    (_poly((530, 500), (690, 500), (690, 590), (610, 610), (600, 660), (530, 680), (470, 640), (500, 580)), 0.9),  # Quaver Woods
    (_poly((710, 500), (840, 495), (850, 560), (790, 590), (720, 570)), 0.75),
    (_poly((440, 395), (640, 420), (640, 470), (540, 470), (440, 440)), 0.6),
    (_poly((720, 365), (815, 365), (815, 470), (720, 470)), 0.7),
    (_poly((850, 310), (930, 320), (960, 410), (980, 440), (900, 470), (850, 440)), 0.8),       # Russet Hills
    (_poly((870, 200), (930, 200), (930, 290), (860, 300)), 0.8),
    (_poly((870, 500), (1040, 520), (1040, 600), (1000, 620), (990, 580), (900, 550)), 0.6),
    (_poly((230, 380), (440, 370), (440, 420), (340, 410), (250, 395)), 0.45),
    (_poly((190, 560), (330, 570), (330, 690), (220, 690), (180, 620)), 0.55),
    (_poly((370, 570), (500, 570), (500, 690), (370, 690)), 0.4),
    (_poly((380, 715), (540, 710), (500, 790), (420, 800)), 0.6),
    (_poly((680, 680), (840, 675), (830, 730), (700, 755)), 0.65),
    (_poly((880, 690), (980, 700), (1030, 770), (1040, 850), (960, 810), (870, 770)), 0.5),
    (_poly((200, 800), (300, 800), (300, 850), (200, 850)), 0.45),
    (_poly((700, 800), (830, 810), (820, 865), (690, 860)), 0.3),
    (_poly((1080, 185), (1150, 185), (1150, 225), (1080, 225)), 0.5),
    (_poly((1144, 525), (1190, 525), (1190, 570), (1144, 570)), 0.4),
]

MOUNTAINS = [    # solid peaks
    _poly((484, 176), (520, 150), (600, 138), (672, 126), (672, 178), (640, 196), (632, 246), (590, 262), (548, 262),
          (520, 236), (496, 208)),
    _poly((672, 126), (760, 144), (836, 160), (866, 206), (858, 236), (838, 252), (822, 286), (800, 292), (782, 262),
          (770, 200), (740, 172), (672, 160)),
]
VOLCANO = (P(1077, 690), 25.0)       # centre and radius of the cone in tiles

PLATEAUS = [     # outline, height
    (_poly((384, 150), (430, 136), (474, 156), (484, 200), (478, 246), (430, 254), (388, 244), (378, 196)), 2),
    (_poly((398, 158), (430, 146), (464, 164), (470, 210), (430, 226), (396, 214)), 3),
    (_poly((344, 462), (418, 474), (500, 482), (506, 506), (430, 512), (352, 500)), 2),
    (_poly((536, 428), (636, 426), (640, 456), (540, 458)), 2),
    (_poly((914, 214), (1010, 214), (1046, 256), (1062, 300), (1006, 312), (918, 312)), 2),
    (_poly((868, 380), (950, 372), (968, 420), (930, 458), (872, 446)), 2),
    (_poly((1120, 322), (1186, 330), (1190, 392), (1136, 400), (1116, 360)), 2),
    (_poly((226, 640), (320, 618), (336, 668), (300, 700), (232, 690)), 2),
    (_poly((716, 372), (800, 368), (806, 398), (724, 404)), 2),
    (_poly((980, 780), (1090, 774), (1150, 790), (1070, 812), (1000, 812)), 2),
    (_poly((718, 512), (800, 508), (806, 540), (726, 548)), 2),
    (_poly((722, 800), (764, 792), (796, 812), (780, 838), (730, 836)), 2),
]

# roads: way points in picture pixels, half width in tiles
ROADS = [
    ("allegro", 1.5, [(290, 357), (345, 357), (452, 357), (454, 392), (525, 397), (590, 410), (662, 410), (662, 484)]),
    ("andante", 1.5, [(523, 397), (523, 440), (523, 484), (523, 560), (440, 562), (353, 560)]),
    ("cross", 1.5, [(523, 484), (600, 484), (700, 484), (790, 484), (860, 484), (890, 484), (930, 470), (1010, 470),
                    (1050, 470)]),
    ("highsong", 1.5, [(700, 484), (700, 410), (716, 392), (717, 340), (712, 300), (702, 270)]),
    ("russet", 1.5, [(717, 357), (815, 357), (842, 357), (846, 322), (880, 312), (936, 312), (985, 304)]),
    ("ridge", 1.5, [(985, 304), (1056, 308), (1070, 330), (1096, 356), (1098, 430), (1080, 470), (1056, 470)]),
    ("tacet", 1.5, [(1056, 470), (1056, 590), (1024, 604), (1014, 652), (942, 652), (842, 652)]),
    ("lento", 1.5, [(842, 652), (780, 652), (706, 654), (700, 676), (662, 690), (640, 702)]),
    ("quaver", 1.4, [(700, 484), (700, 574), (716, 596), (708, 610), (622, 612), (620, 650)]),
    ("quaver2", 1.4, [(716, 596), (712, 654)]),
    ("lull", 1.5, [(353, 560), (353, 690), (400, 697), (500, 700), (560, 704)]),
    ("ember", 1.3, [(1024, 604), (1040, 628), (1052, 650)]),
    ("murmur", 1.0, [(300, 350), (322, 322), (326, 292), (300, 276), (262, 268), (232, 262)]),
    ("cantor", 1.0, [(326, 292), (372, 280), (420, 276), (432, 252)]),
    ("sunstage", 1.0, [(353, 640), (320, 652), (292, 672)]),
    ("harvest", 1.0, [(842, 357), (872, 372), (896, 396), (908, 420)]),
    ("inn", 1.0, [(790, 484), (790, 470)]),
    ("herb", 1.0, [(523, 560), (512, 590), (508, 628)]),
    ("undersong", 1.0, [(480, 700), (470, 722)]),
    ("strand", 1.0, [(290, 357), (262, 372), (226, 372)]),
    ("cinder", 1.0, [(942, 668), (944, 720), (960, 770), (1010, 800), (1032, 836)]),
]

# towns: origin (top left tile) and size of the levelled ground
PLACES = {
    "prelude": {"name": "Prelude", "o": (32, 47), "size": (36, 27), "pave": "lawn"},
    "ariamere": {"name": "Ariamere", "o": (114, 65), "size": (42, 28), "pave": "stone"},
    "cadenza": {"name": "Castle Cadenza", "o": (137, 21), "size": (50, 28), "pave": "slate"},
    "rondo": {"name": "Rondo Ridge", "o": (222, 33), "size": (36, 25), "pave": "brick"},
    "meadowsong": {"name": "Meadowsong", "o": (46, 104), "size": (44, 31), "pave": "lawn"},
    "chorus": {"name": "Port Chorus", "o": (104, 141), "size": (56, 32), "pave": "stone"},
    "embersong": {"name": "Embersong", "o": (181, 128), "size": (38, 26), "pave": "brick"},
    "canticle": {"name": "Canticle Camp", "o": (243, 78), "size": (32, 26), "pave": "sand"},
}

# ---------------------------------------------------------------------------
# footprint (w, h) of every building kind, door in the middle of the bottom row
SIZES = {"house": (5, 4), "heal": (5, 4), "shop": (5, 4), "lab": (7, 4), "apartment": (5, 5), "cafe": (4, 3),
         "museum": (7, 5), "hall": (7, 5), "observatory": (6, 5), "hut": (4, 3), "factory": (8, 5),
         "windmill": (3, 4), "opera": (9, 6), "castle": (15, 9), "arena": (11, 7), "lighthouse": (3, 5),
         "barn": (7, 5), "bathhouse": (9, 5), "forge": (7, 5), "clocktower": (3, 5), "bigtent": (5, 4),
         "temple": (11, 6), "lodge": (6, 4), "inn": (7, 5), "mansion": (9, 6), "cave": (3, 2), "bigtree": (7, 5),
         "dolmen": (3, 2), "spire": (5, 4), "shrine": (5, 4), "shipwreck": (6, 3), "market": (6, 4)}


def door_of(kind, x, y):
    w, h = SIZES[kind]
    return (x + w // 2, y + h - 1)


# b: buildings (x, y, kind, id, style)         streets: filled rectangles (x, y, w, h)
# lawn/soil/pond/flowers/grass: rectangles      fence: rectangles drawn as outlines with gaps (x, y, w, h, gaps)
# trees: (x, y[, kind])   hedge: (x, y, w, h)   decor: (kind, x, y, var[, text])   signs: (x, y, text)
PLACES["prelude"].update(
    b=[(3, 5, "house", "home", "red"), (10, 5, "house", "map_house", "red"), (18, 4, "lab", "lab", "slate"),
       (30, 5, "windmill", "mill", "red"), (22, 20, "heal", "haven", "teal"), (29, 20, "shop", "shop", "blue"),
       (9, 20, "house", "elder_house", "red"), (15, 20, "house", "baker_house", "rust")],
    streets=[(4, 15, 32, 2), (14, 11, 9, 9), (5, 9, 2, 7), (12, 9, 2, 7), (21, 8, 2, 4), (28, 0, 2, 16), (30, 9, 3, 7),
             (3, 15, 2, 5), (0, 19, 5, 2), (10, 24, 24, 2), (24, 17, 2, 8), (11, 17, 2, 8)],
    flowers=[(3, 10, 2, 2), (8, 10, 2, 2), (15, 9, 2, 2), (24, 9, 3, 2), (31, 17, 4, 2), (6, 22, 2, 2)],
    pond=[(1, 23, 6, 3)],
    fence=[(1, 4, 9, 7, ((5, 10), (6, 10)))],
    trees=[(0, 1), (3, 0), (7, 1, "cherry"), (13, 1), (16, 1, "cherry"), (24, 0), (26, 3), (34, 1), (34, 4), (0, 7),
           (0, 12), (34, 11), (34, 14), (7, 18), (20, 18, "cherry"), (27, 18), (34, 25), (8, 25), (0, 16), (26, 12, "cherry")],
    decor=[("fountain", 17, 13, 0, "The Overture Fountain. Its splashing always sounds a little like a tune."),
           ("bench", 15, 18, 0), ("bench", 20, 18, 0), ("lamp", 14, 11, 0), ("lamp", 22, 11, 0), ("lamp", 14, 19, 0),
           ("lamp", 22, 19, 0), ("mailbox", 8, 9, 0, "A mailbox with your family name on it."),
           ("mailbox", 14, 9, 0, "The flap is open. It is stuffed with letters asking for maps."),
           ("clothesline", 1, 8, 0), ("barrels", 8, 24, 0), ("crates", 34, 23, 0), ("well", 26, 10, 0),
           ("haystack", 33, 9, 0), ("cart", 33, 12, 0), ("flowerbed", 26, 8, 0), ("banner", 15, 11, 1),
           ("banner", 21, 11, 2)],
    signs=[(27, 13, "PRELUDE\nWhere every song begins."), (20, 8, "PROFESSOR LINDEN'S LABORATORY\nWildling Songs and Seasons"),
           (33, 14, "East: Allegro Road to Ariamere\nNorth: Murmurwood"), (5, 18, "West: Overture Strand and the ferry"), (9, 9, "QUILL & DAUGHTER\nMaps, drawn by hand. Please wipe your boots.")],
    fly=(24, 25))
PLACES["ariamere"].update(
    b=[(16, 1, "opera", "conservatory", "blue"), (29, 2, "hall", "tide_hall", "water"), (4, 12, "heal", "haven", "teal"),
       (10, 12, "shop", "shop", "blue"), (29, 12, "cafe", "cafe", "blue"), (3, 21, "house", "luthier_house", "blue"),
       (10, 21, "house", "fisher_house", "blue"), (18, 21, "house", "painter_house", "blue"),
       (28, 21, "house", "poet_house", "blue")],
    streets=[(0, 8, 42, 2), (15, 7, 13, 11), (3, 16, 36, 2), (37, 9, 2, 19), (4, 25, 34, 2), (22, 17, 2, 9), (32, 7, 2, 2)],
    flowers=[(26, 10, 2, 2), (25, 4, 3, 2), (24, 19, 3, 3), (8, 19, 6, 1), (35, 12, 2, 3)],
    water=[(0, 0, 13, 6)],
    dock=[(3, 4, 2, 4), (9, 3, 2, 5)],
    trees=[(14, 1), (14, 4), (26, 1), (27, 5, "cherry"), (37, 1), (40, 3), (40, 6), (40, 12), (40, 16, "cherry"), (40, 20),
           (40, 24), (0, 11), (1, 14), (0, 18, "cherry"), (0, 22), (1, 26), (16, 19), (25, 24), (34, 22), (35, 19, "cherry")],
    decor=[("fountain", 20, 11, 0, "A fountain shaped like a lyre. Coins glitter at the bottom."), ("lamp", 15, 7, 0),
           ("lamp", 27, 7, 0), ("lamp", 15, 17, 0), ("lamp", 27, 17, 0), ("bench", 16, 12, 0), ("bench", 25, 12, 0),
           ("boat", 0, 3, 0), ("boat", 5, 2, 1), ("cafetable", 33, 14, 0), ("cafetable", 34, 12, 0),
           ("piano", 24, 15, 0, "An outdoor piano. Anyone may play. Your partner taps one key and jumps."),
           ("banner", 18, 7, 2), ("banner", 23, 7, 2), ("planter", 13, 10, 0), ("planter", 9, 10, 0), ("signpost", 1, 10, 0)],
    signs=[(2, 10, "ARIAMERE\nThe lake that learned to sing."), (27, 8, "TIDE HALL\nWarden Maren, Tide Chime"),
           (14, 8, "ARIAMERE CONSERVATORY"), (36, 26, "South: Andante Fields and the crossroads")],
    fly=(6, 17))
PLACES["cadenza"].update(
    b=[(18, 0, "castle", "castle", "slate"), (7, 11, "heal", "haven", "teal"), (38, 11, "shop", "shop", "blue"),
       (37, 3, "hall", "frost_hall", "ice"), (5, 3, "observatory", "observatory", "plain"),
       (3, 18, "house", "knight_house", "slate"), (10, 18, "house", "weaver_house", "slate"),
       (34, 18, "house", "champion_house", "slate"), (42, 18, "house", "skater_house", "slate")],
    streets=[(24, 9, 4, 19), (16, 9, 20, 9), (4, 15, 42, 2), (4, 22, 43, 2), (7, 8, 2, 8), (39, 8, 2, 8), (1, 8, 7, 2),
             (1, 6, 3, 3)],
    trees=[(15, 1, "pine"), (13, 3, "pine"), (34, 1, "pine"), (35, 5, "pine"), (46, 2, "pine"), (48, 6, "pine"),
           (48, 11, "pine"), (48, 15, "pine"), (0, 13, "pine"), (1, 17, "pine"), (16, 20, "pine"), (19, 20, "pine"),
           (31, 20, "pine"), (40, 20, "pine"), (48, 20, "pine"), (0, 21, "pine")],
    wall=[(0, 25, 23, 1), (29, 25, 21, 1)],
    decor=[("fountain", 24, 12, 1, "The fountain has frozen in mid-splash."), ("lamp", 17, 9, 0), ("lamp", 34, 9, 0),
           ("lamp", 17, 17, 0), ("lamp", 34, 17, 0), ("banner", 21, 9, 2), ("banner", 30, 9, 2), ("statue", 20, 12, 0,
            "FIRST CHAMPION ALDA\n'She listened before she led.'"), ("statue", 31, 12, 0, "CHAMPION REVERIE\n'Undefeated for eleven winters.'"),
           ("snowman", 14, 13, 0), ("snowman", 36, 15, 1), ("bench", 19, 16, 0), ("bench", 31, 16, 0), ("logs", 44, 13, 0),
           ("streetlamp", 23, 24, 0), ("streetlamp", 28, 24, 0)],
    signs=[(23, 26, "CASTLE CADENZA\nPlease do not ski on the drawbridge."), (36, 8, "FROST HALL\nWarden Isolde, Frost Chime"),
           (5, 9, "Glasswind Cave\nThe only way to Tremolo Summit.")],
    caves=[(1, 4, "glasswind")],
    fly=(9, 16))
PLACES["rondo"].update(
    b=[(14, 1, "forge", "iron_hall", "metal"), (3, 7, "museum", "museum", "plain"), (12, 9, "heal", "haven", "teal"),
       (18, 9, "shop", "shop", "blue"), (24, 7, "clocktower", "clocktower", "rust"), (28, 8, "house", "smith_house", "rust"),
       (2, 19, "house", "potter_house", "rust"), (9, 19, "house", "miner_house", "rust"),
       (22, 19, "house", "weaver2_house", "rust"), (28, 19, "house", "gardener_house", "rust")],
    streets=[(0, 15, 36, 2), (14, 6, 9, 3), (16, 6, 3, 10), (5, 12, 3, 4), (11, 13, 14, 3), (24, 12, 3, 4), (29, 12, 3, 4),
             (3, 23, 31, 2), (16, 17, 3, 7), (32, 4, 3, 12)],
    flowers=[(2, 13, 2, 1), (9, 13, 2, 2), (20, 18, 2, 1), (33, 20, 2, 2)],
    trees=[(1, 1, "maple"), (4, 3, "maple"), (8, 1, "maple"), (11, 4, "maple"), (24, 2, "maple"), (28, 1, "maple"),
           (29, 5, "maple"), (0, 11, "maple"), (0, 18, "maple"), (7, 21, "maple"), (14, 20, "maple"), (20, 21, "maple"),
           (27, 22, "maple"), (34, 18, "maple"), (34, 22, "maple"), (11, 11, "maple")],
    decor=[("lamp", 14, 14, 0), ("lamp", 23, 14, 0), ("logs", 26, 3, 0), ("workbench", 22, 6, 0), ("barrels", 23, 5, 0),
           ("crates", 30, 6, 0), ("bench", 12, 17, 0), ("bench", 20, 17, 0), ("well", 14, 17, 0), ("cart", 8, 15, 0),
           ("rail", 32, 7, 0), ("planter", 27, 13, 0), ("haystack", 7, 18, 0)],
    signs=[(2, 14, "RONDO RIDGE\nThings made slowly last."), (13, 7, "IRON HALL\nWarden Tolland, Iron Chime"),
           (31, 6, "RONDO MINE\nHelmets on!"), (34, 14, "East: the Tacet, the silent desert")],
    caves=[(32, 1, "mine")],
    fly=(14, 14))
PLACES["meadowsong"].update(
    b=[(14, 6, "barn", "meadow_hall", "red"), (24, 7, "heal", "haven", "teal"), (30, 7, "shop", "shop", "blue"),
       (37, 6, "house", "farm_house", "thatch"), (4, 17, "house", "homestead", "green"),
       (6, 6, "house", "weaver3_house", "thatch"), (36, 26, "hut", "fishing_hut", "wood")],
    streets=[(3, 12, 41, 2), (21, 12, 2, 19), (16, 11, 3, 2), (6, 21, 17, 2), (8, 10, 2, 3), (23, 30, 17, 1), (37, 29, 3, 1), (38, 10, 2, 2)],
    soil=[(26, 16, 15, 3), (26, 21, 15, 3), (11, 18, 7, 2)],
    pond=[(25, 27, 9, 3)],
    fence=[(24, 15, 18, 10, ((24, 19), (24, 20))), (1, 23, 19, 8, ((9, 23), (10, 23))), (10, 16, 9, 5, ((14, 20), (13, 20)))],
    yard=[(2, 24, 17, 6)],
    flowers=[(24, 14, 3, 1), (12, 10, 2, 2), (3, 14, 5, 2), (30, 13, 6, 1), (19, 14, 2, 3)],
    trees=[(1, 1), (5, 2), (11, 2), (22, 2), (22, 5), (29, 2), (34, 3), (42, 2), (42, 8), (1, 8), (1, 14), (12, 14), (42, 14),
           (42, 26), (43, 29), (0, 21), (20, 24), (34, 26), (30, 25)],
    decor=[("haystack", 21, 9, 0), ("haystack", 22, 10, 0), ("cart", 34, 12, 0), ("barrels", 13, 9, 0), ("well", 28, 13, 0),
           ("scarecrow", 30, 17, 0), ("scarecrow", 38, 22, 0), ("statue", 19, 16, 1, "A bronze Fawnlet, polished by a thousand small hands."),
           ("mailbox", 9, 20, 0, "Your mailbox. It has your name on it!"), ("bench", 16, 14, 0), ("lamp", 20, 11, 0),
           ("lamp", 23, 14, 0), ("lamp", 20, 20, 0), ("logs", 2, 21, 0), ("beehive", 40, 10, 0), ("beehive", 41, 12, 0)],
    signs=[(24, 13, "MEADOWSONG\nListen to the grass grow."), (13, 11, "MEADOW HALL\nWardens Barley & Rye, Meadow Chime"),
           (20, 29, "South: Lull Downs"), (43, 11, "East: Andante Way"), (4, 22, "WILDLING SANCTUARY")],
    fly=(26, 11))
PLACES["chorus"].update(
    b=[(3, 4, "arena", "arena", "blue"), (17, 5, "mansion", "foundation", "violet"), (28, 8, "heal", "haven", "teal"),
       (39, 8, "market", "shop", "blue"), (46, 6, "hall", "spark_hall", "volt"), (2, 19, "apartment", "flat_a", "cream"),
       (9, 19, "apartment", "flat_b", "blue"), (16, 19, "house", "captain_house", "blue"), (23, 20, "cafe", "cafe", "brick"),
       (40, 18, "factory", "warehouse", "plain"), (51, 17, "lighthouse", "lighthouse", "white")],
    streets=[(0, 13, 56, 4), (35, 0, 3, 26), (0, 24, 50, 2), (28, 16, 11, 9), (7, 11, 4, 3), (20, 11, 4, 3), (47, 10, 5, 4),
             (15, 16, 1, 9), (22, 16, 1, 9), (49, 16, 7, 9)],
    flowers=[(27, 5, 6, 2), (39, 4, 5, 2), (14, 10, 2, 2)],
    dock=[(30, 26, 3, 6), (40, 26, 2, 4), (12, 26, 2, 4), (24, 29, 12, 2)],
    trees=[(1, 1), (15, 2), (26, 2), (33, 3), (39, 2), (45, 2), (53, 2), (54, 8), (1, 11), (27, 12), (34, 12), (54, 14, "palm"),
           (1, 23, "palm"), (8, 18, "palm"), (28, 23, "palm"), (38, 23, "palm"), (48, 23, "palm"), (15, 23, "palm")],
    decor=[("fountain", 32, 18, 0, "The Fountain of Many Voices. Every trickle sounds different."), ("streetlamp", 13, 12, 0),
           ("streetlamp", 27, 13, 0), ("streetlamp", 38, 12, 0), ("streetlamp", 45, 12, 0), ("streetlamp", 28, 16, 0),
           ("streetlamp", 38, 20, 0), ("bench", 30, 22, 0), ("bench", 34, 22, 0), ("stall", 24, 13, 0, "Fresh fish! Well, fresh-ish."),
           ("stall", 41, 14, 1, "Seashells, sea glass and one very old boot."), ("container", 44, 24, 0), ("container", 47, 24, 1),
           ("barrels", 18, 24, 0), ("barrels", 6, 25, 0), ("crates", 14, 25, 0), ("crane", 43, 25, 0), ("boat", 9, 28, 0), ("boat", 16, 28, 1),
           ("banner", 6, 11, 1), ("banner", 11, 11, 2), ("poster", 1, 14, 0), ("ship", 33, 27, 0)],
    signs=[(1, 12, "PORT CHORUS\nEvery voice is welcome."), (12, 11, "CHORUS CUP ARENA"), (16, 11, "SORDINE FOUNDATION FOR REST\n'Hush now. All will be well.'"),
           (45, 11, "SPARK HALL\nWarden Volta, Spark Chime"), (34, 1, "North: Quaver Woods"), (55, 12, "East: Embersong")],
    fly=(30, 13))
PLACES["embersong"].update(
    b=[(14, 5, "bathhouse", "bathhouse", "red"), (3, 5, "hall", "ember_hall", "fire"), (4, 18, "heal", "haven", "teal"),
       (10, 18, "shop", "shop", "blue"), (18, 18, "house", "lantern_house", "wine"), (25, 18, "house", "cook_house", "wine"),
       (32, 8, "house", "old_house", "wine")],
    streets=[(0, 13, 38, 3), (5, 10, 3, 4), (17, 10, 3, 4), (33, 12, 2, 2), (4, 22, 28, 2), (16, 15, 2, 8), (31, 15, 2, 9),
             (24, 9, 1, 5)],
    spring=[(25, 2, 5, 3), (25, 7, 4, 2)],
    flowers=[(11, 11, 3, 1), (21, 11, 3, 1), (23, 20, 2, 2)],
    trees=[(1, 1, "maple"), (11, 2), (12, 6, "maple"), (31, 1, "maple"), (36, 3), (36, 13), (1, 11), (1, 17, "maple"), (15, 24),
           (23, 17), (30, 17, "maple"), (35, 18), (36, 22, "maple"), (1, 23), (30, 6)],
    decor=[("lantern", 9, 12, 0), ("lantern", 13, 12, 0), ("lantern", 21, 12, 0), ("lantern", 27, 12, 0), ("lantern", 9, 16, 0),
           ("lantern", 14, 16, 0), ("lantern", 21, 16, 0), ("lantern", 27, 16, 0), ("bench", 26, 5, 0), ("barrels", 23, 5, 0),
           ("stall", 23, 16, 2, "Lava-roasted chestnuts. They come with a tiny fire extinguisher."), ("logs", 29, 10, 0),
           ("torch", 5, 11, 0), ("torch", 9, 10, 0)],
    signs=[(1, 12, "EMBERSONG\nWarm water, warm hearts."), (10, 11, "EMBER HALL\nWarden Brasa, Ember Chime"),
           (36, 12, "East: bridge to Mount Crescendo"), (13, 11, "THE STEAMING KETTLE\nBathhouse and inn")],
    fly=(6, 22))
PLACES["canticle"].update(
    b=[(10, 0, "temple", "temple", "sand"), (2, 8, "bigtent", "haven", "teal"), (2, 16, "bigtent", "shop", "blue"),
       (22, 9, "hall", "dune_hall", "earth"), (22, 18, "bigtent", "scholar_tent", "red")],
    streets=[(0, 14, 32, 3), (14, 6, 3, 20), (4, 12, 2, 3), (4, 20, 12, 1), (25, 13, 2, 3), (17, 22, 8, 1)],
    pond=[(6, 22, 5, 3)],
    trees=[(5, 21, "palm"), (11, 22, "palm"), (8, 25, "palm"), (0, 4, "cactus"), (30, 3, "cactus"), (30, 23, "cactus"),
           (19, 22, "palm"), (1, 23, "cactus")],
    decor=[("obelisk", 8, 7, 0, "Half the letters are gone: '...LISTEN, AND THE LAND WILL...'"), ("obelisk", 21, 6, 0, "Someone has scratched a tiny treble clef here."),
           ("campfire", 9, 10, 0), ("crates", 8, 9, 0), ("barrels", 7, 17, 0), ("bones", 28, 2, 0), ("fossil", 20, 17, 0,
            "A fossil, half dug out. A brush lies next to it."), ("torch", 13, 7, 0), ("torch", 17, 7, 0), ("cart", 19, 12, 0),
           ("tent", 28, 17, 0), ("skull", 3, 22, 0), ("pillar", 9, 4, 0), ("pillar", 22, 3, 0), ("pillar", 7, 12, 1)],
    signs=[(2, 13, "CANTICLE CAMP\nPlease do not sit on the history."), (28, 14, "DUNE HALL\nWarden Sefa, Dune Chime")],
    fly=(4, 12))


# ---------------------------------------------------------------------------
# lone buildings in the wild: key -> (kind, tile x, tile y, style, sign text)
def _at(kind, x, y):
    w, h = SIZES[kind]
    tx, ty = P(x, y)
    return int(tx - w // 2), int(ty - h)


LONE = {
    "crossroads_inn": ("inn",) + _at("inn", 790, 470) + ("rust", "CROSSROADS INN\nBeds, stew and good stories."),
    "herbalist": ("hut",) + _at("hut", 508, 626) + ("wood", "Madam Odette, herbs and hot meals.\nNo hawkers. Wildlings welcome."),
    "ranger_lodge": ("lodge",) + _at("lodge", 330, 286) + ("green", "RANGER LODGE, MURMURWOOD\nTread softly."),
    "beekeeper": ("hut",) + _at("hut", 416, 342) + ("wood", "HONEY. Ring twice, then duck."),
    "hermit": ("hut",) + _at("hut", 1115, 206) + ("wood", None),
    "old_cantor": ("bigtree",) + _at("bigtree", 431, 196) + ("green", None),
    "echo_hollow": ("cave",) + _at("cave", 214, 262) + ("rock", "ECHO HOLLOW\nIt answers back."),
    "crescendo_cave": ("cave",) + _at("cave", 1046, 672) + ("ash", "CRESCENDO DEPTHS\nHot. Very hot."),
    "undersong_gate": ("dolmen",) + _at("dolmen", 470, 734) + ("rock", "An old stone door. Someone carved a spiral of notes into it."),
    "refrain_shrine": ("shrine",) + _at("shrine", 757, 838) + ("white", None),
    "shipwreck": ("shipwreck",) + _at("shipwreck", 446, 812) + ("wood", None),
    "grotto_falls": ("cave",) + _at("cave", 640, 322) + ("rock", None),
    "grotto_strand": ("cave",) + _at("cave", 236, 716) + ("sand", None),
    "grotto_tomb": ("cave",) + _at("cave", 1158, 362) + ("sand", None),
    "grotto_den": ("cave",) + _at("cave", 640, 282) + ("snow", None),
    "grotto_drift": ("cave",) + _at("cave", 1167, 546) + ("rock", None),
    "grotto_fen": ("cave",) + _at("cave", 398, 466) + ("rock", None),
    "spire": ("spire",) + _at("spire", 1034, 840) + ("violet", "SPIRE OF RESTS\nProperty of the Sordine Foundation. No singing."),
}
# open-air landmarks painted on the ground
SUNSTAGE = tuple(int(v) for v in P(276, 664))
HARVEST = tuple(int(v) for v in P(908, 420))

# ferry landings: name, spot where one goes ashore
PORTS = {"strand": ("Overture Strand", "world:27,75"), "chorus": ("Port Chorus", "world:134,171"), "palmsong": ("Palmsong Isle", "world:58,188")}

# zone key -> (name, outline or None, music, battle backdrop, climate, base level)
ZONES = {
    "sea": ("Sea of Rests", None, "coast", "coast", "coast", 14),
    "allegro": ("Allegro Road", _poly((330, 300), (530, 270), (530, 430), (330, 420)), "route", "meadow", "temperate", 5),
    "strand": ("Overture Strand", _poly((90, 330), (250, 345), (262, 440), (90, 420)), "coast", "coast", "coast", 4),
    "murmurwood": ("Murmurwood", _poly((90, 160), (384, 150), (384, 262), (350, 330), (240, 344), (90, 345)), "forest", "forest", "forest", 6),
    "cantor": ("Old Cantor's Rise", _poly((378, 120), (492, 120), (500, 262), (380, 272)), "forest", "forest", "forest", 10),
    "legato": ("Lake Legato", _poly((495, 300), (650, 285), (650, 400), (495, 412)), "coast", "coast", "temperate", 8),
    "andante": ("Andante Fields", _poly((500, 408), (850, 408), (850, 508), (500, 508)), "route", "meadow", "temperate", 9),
    "quaver": ("Quaver Woods", _poly((500, 500), (850, 500), (860, 600), (700, 660), (470, 690), (480, 560)), "forest", "forest", "forest", 11),
    "highsong": ("Highsong Pass", _poly((640, 290), (850, 290), (850, 412), (640, 412)), "route", "meadow", "temperate", 12),
    "mirewater": ("Mirewater Fen", _poly((256, 410), (440, 410), (440, 500), (350, 526), (256, 520)), "marsh", "marsh", "marsh", 9),
    "lull": ("Lull Downs", _poly((140, 520), (520, 500), (510, 690), (560, 800), (140, 720)), "route", "meadow", "temperate", 10),
    "siren": ("Siren Strand", _poly((160, 690), (560, 716), (560, 840), (380, 840), (150, 740)), "coast", "coast", "coast", 12),
    "southroad": ("Lento Banks", _poly((680, 600), (960, 560), (980, 660), (880, 760), (660, 780)), "route", "meadow", "temperate", 13),
    "russet": ("Russet Hills", _poly((830, 170), (1070, 170), (1070, 320), (1000, 345), (990, 470), (930, 540), (1080, 540),
                                        (1120, 620), (960, 640), (860, 560), (830, 400)), "autumn", "autumn", "temperate", 14),
    "tacet": ("The Tacet", _poly((1040, 300), (1000, 338), (990, 380), (960, 418), (990, 446), (982, 474), (930, 492), (944, 516),
                                   (1046, 524), (1100, 600), (1160, 610), (1230, 480), (1230, 290), (1100, 280)), "desert", "desert", "desert", 16),
    "crescendo": ("Mount Crescendo", _poly((996, 640), (1030, 606), (1110, 600), (1230, 630), (1230, 770), (1150, 806),
                                              (1080, 782), (1020, 772), (980, 724), (970, 676)), "volcano", "volcano", "volcano", 18),
    "cinder": ("Cinder Cape", _poly((830, 690), (980, 668), (1000, 760), (1090, 778), (1140, 800), (1060, 880), (990, 880),
                                      (830, 800)), "coast", "meadow", "temperate", 17),
    "tremolo": ("Tremolo Peaks", _poly((470, 110), (880, 110), (880, 250), (850, 296), (640, 300), (520, 280), (476, 190)),
                 "snow", "snow", "snow", 19),
    "fermata": ("Fermata Islets", _poly((110, 455), (285, 455), (285, 530), (110, 530)), "coast", "coast", "coast", 13),
    "palmsong": ("Palmsong Isle", _poly((180, 786), (322, 786), (322, 870), (180, 870)), "coast", "coast", "coast", 16),
    "refrain": ("Refrain Isle", _poly((630, 776), (846, 776), (846, 882), (630, 882)), "refrain", "coast", "coast", 24),
    "hermit": ("Hermit's Rest", _poly((1070, 170), (1160, 170), (1160, 240), (1070, 240)), "coast", "coast", "coast", 18),
    "driftglass": ("Driftglass Key", _poly((1136, 515), (1200, 515), (1200, 580), (1136, 580)), "coast", "coast", "coast", 18),
}
TOWN_ZONE = {     # music, backdrop, climate
    "prelude": ("prelude", "meadow", "temperate"), "ariamere": ("ariamere", "coast", "temperate"),
    "cadenza": ("cadenza", "snow", "snow"), "rondo": ("rondo", "autumn", "temperate"),
    "meadowsong": ("meadowsong", "meadow", "temperate"), "chorus": ("chorus", "city", "coast"),
    "embersong": ("embersong", "meadow", "temperate"), "canticle": ("canticle", "desert", "desert"),
}
ZONE_ID = {k: i for i, k in enumerate(list(ZONES) + list(PLACES))}
ZONE_KEYS = list(ZONES) + list(PLACES)
