"""Caves, halls and other places behind doors: outlines for the builder (tools/gen_caves.py) and facts for the game.

rooms: natural (cx, cy, rx, ry) ellipses or built (x, y, w, h) rectangles     paths: way points, half width in tiles
exits: name -> (x, y, direction one faces when arriving, target map, target)  target: exit name or ("place", door id)
things: (sprite key, x, y)
"""

CAVES = {
    "ferry": dict(
        name="The Night Ferry", size=(32, 32), theme="ship", music="coast", climate="ship", level=5, backdrop="coast",
        built=[(8, 9, 16, 14), (11, 5, 10, 4), (11, 23, 10, 3)], paths=[],
        things=[("cabin:0", 12, 8), ("mast:0", 16, 15), ("helm:0", 16, 22), ("crates:0", 9, 12), ("barrels:0", 21, 12), ("lamp:0", 11, 11), ("lamp:0", 21, 10),
                ("crates:0", 21, 20), ("barrels:0", 9, 20), ("railing:0", 8, 22), ("railing:0", 22, 22), ("bench:0", 10, 16), ("bench:0", 20, 16), ("lamp:0", 12, 24), ("lamp:0", 19, 24)],
        exits={"cabin": (16, 10, "down", None, None)}),
    "echo_hollow": dict(
        name="Echo Hollow", size=(48, 32), theme="rock", music="cave", climate="cave", level=7, backdrop="cave",
        rooms=[(24, 26, 7, 4), (10, 19, 7, 5), (37, 18, 8, 5), (24, 8, 11, 5), (7, 7, 5, 4)],
        paths=[([(24, 26), (15, 23), (10, 19)], 1.3), ([(24, 26), (32, 23), (37, 18)], 1.3), ([(37, 18), (35, 11), (24, 8)], 1.3),
               ([(10, 19), (6, 14), (7, 7)], 1.0)],
        water=[(41, 18, 3, 2)], moss=[(9, 20, 4, 3), (33, 17, 3, 3), (24, 27, 3, 2), (27, 8, 3, 2)],
        things=[("crystal:0", 14, 5), ("crystal:0", 33, 6), ("crystal:1", 5, 21), ("crystal:0", 44, 15), ("boulder:0", 6, 13),
                ("chest:0", 7, 6)],
        exits={"south": (24, 30, "up", "world", ("wild", "echo_hollow"))}),
    "glasswind": dict(
        name="Glasswind Cave", size=(48, 48), theme="ice", music="cave", climate="cave", level=20, backdrop="ice",
        rooms=[(24, 43, 6, 4), (24, 30, 12, 7), (9, 18, 6, 5), (38, 17, 7, 5), (24, 7, 8, 4)],
        paths=[([(24, 43), (24, 34)], 1.3), ([(15, 27), (9, 23), (9, 18)], 1.3), ([(33, 27), (38, 22), (38, 17)], 1.3),
               ([(38, 17), (36, 10), (24, 7)], 1.3), ([(9, 18), (12, 9), (24, 7)], 1.0), ([(24, 7), (24, 2)], 1.0)],
        ice=[(24, 30, 9.5, 5)], moss=[(9, 18, 4, 3), (38, 17, 4, 3)],
        things=[("crystal:0", 5, 16), ("crystal:0", 43, 14), ("crystal:0", 30, 5), ("ice:0", 20, 28), ("ice:0", 27, 31), ("ice:0", 23, 33),
                ("ice:0", 30, 28), ("ice:0", 17, 31), ("chest:0", 7, 15), ("boulder:0", 13, 9)],
        exits={"south": (24, 46, "up", "world", ("cadenza", "glasswind")), "north": (24, 3, "down", "summit", "south")}),
    "summit": dict(
        name="Tremolo Summit", size=(48, 48), theme="summit", music="snow", climate="summit", level=24, backdrop="snow", outdoor=True, quarter=3,
        rooms=[(24, 42, 6, 4), (10, 34, 7, 5), (36, 29, 9, 5), (13, 19, 8, 5), (25, 10, 12, 7)],
        paths=[([(24, 42), (15, 38), (10, 34)], 1.5), ([(10, 34), (22, 31), (36, 29)], 1.5), ([(36, 29), (30, 22), (13, 19)], 1.5),
               ([(13, 19), (12, 13), (25, 10)], 1.5)],
        moss=[(9, 34, 4, 3), (38, 29, 5, 3), (12, 19, 4, 3)],
        things=[("crystal:0", 18, 6), ("crystal:0", 32, 6), ("pedestal:0", 25, 6), ("ice:0", 43, 27), ("tree:pine:1", 6, 31), ("tree:pine:2", 14, 32),
                ("tree:pine:0", 41, 25), ("tree:pine:3", 31, 26), ("tree:pine:1", 8, 16), ("tree:pine:2", 34, 13)],
        exits={"south": (24, 45, "up", "glasswind", "north")}),
    "mine": dict(
        name="Rondo Mine", size=(64, 48), theme="mine", music="cave", climate="cave", level=15, backdrop="cave",
        rooms=[(12, 40, 7, 5), (33, 37, 13, 5), (10, 23, 7, 6), (53, 25, 8, 7), (33, 10, 15, 6), (55, 8, 6, 4)],
        paths=[([(12, 40), (33, 38)], 1.6), ([(33, 37), (48, 34), (53, 25)], 1.6), ([(22, 36), (12, 31), (10, 23)], 1.3),
               ([(53, 25), (46, 16), (33, 10)], 1.6), ([(10, 23), (16, 13), (33, 10)], 1.0), ([(33, 10), (55, 8)], 1.0)],
        moss=[(9, 23, 4, 3), (52, 26, 4, 3), (28, 37, 4, 2)], rails=[(5, 40, 44, 40), (44, 27, 58, 27)],
        things=[("crates:0", 20, 34), ("barrels:0", 40, 34), ("logs:0", 7, 37), ("lamp:0", 26, 34), ("lamp:0", 38, 41), ("lamp:0", 17, 37),
                ("crystal:2", 57, 21), ("crystal:2", 5, 20), ("machine:0", 32, 7), ("machine:0", 25, 8), ("machine:0", 40, 8),
                ("boulder:0", 48, 8), ("chest:0", 57, 7), ("workbench:0", 12, 37)],
        exits={"south": (12, 44, "up", "world", ("rondo", "mine"))}),
    "crescendo": dict(
        name="Crescendo Depths", size=(64, 48), theme="ash", music="volcano", climate="volcano_in", level=22, backdrop="volcano",
        rooms=[(32, 42, 7, 4), (15, 33, 10, 6), (46, 31, 12, 7), (13, 15, 9, 6), (42, 11, 15, 7)],
        paths=[([(32, 42), (24, 38), (15, 33)], 1.5), ([(32, 42), (40, 37), (46, 31)], 1.5), ([(15, 33), (9, 24), (13, 15)], 1.4),
               ([(46, 31), (50, 21), (42, 11)], 1.5), ([(13, 15), (28, 13), (42, 11)], 1.3)],
        lava=[(46, 32, 7, 3.4), (15, 35, 4, 2.4), (50, 9, 4, 2.4), (33, 14, 3, 1.8), (10, 13, 3, 2)], planks=[(40, 31, 12, 2)],
        moss=[(17, 31, 4, 3), (15, 17, 4, 3), (40, 28, 4, 2)],
        things=[("crystal:2", 7, 30), ("crystal:2", 56, 27), ("boulder:2", 20, 14), ("chest:0", 6, 16), ("machine:0", 41, 7), ("torch:0", 36, 8),
                ("torch:0", 47, 7)],
        exits={"south": (32, 46, "up", "world", ("wild", "crescendo_cave"))}),
    "quiet_house": dict(
        name="The Quiet House", size=(48, 48), theme="quiet", music="hush", climate="indoor", level=14, backdrop="hush",
        built=[(17, 36, 14, 8), (22, 12, 4, 25), (5, 27, 14, 8), (29, 27, 14, 8), (5, 17, 14, 8), (29, 17, 14, 8), (15, 4, 18, 9), (36, 4, 9, 9)],
        paths=[([(18, 32), (23, 32)], 0.9), ([(24, 32), (30, 32)], 0.9), ([(18, 22), (23, 22)], 0.9), ([(24, 22), (30, 22)], 0.9),
               ([(32, 9), (37, 9)], 0.9)],
        carpet=[(23, 13, 2, 30)],
        things=[("mute:0", 8, 30), ("mute:0", 39, 30), ("mute:0", 8, 20), ("mute:0", 39, 20), ("crates:0", 42, 7), ("chest:0", 38, 7),
                ("chest:0", 43, 11), ("machine:0", 23, 7), ("nest:0", 12, 21), ("nest:0", 33, 31)],
        exits={"south": (24, 43, "up", "room", ("chorus", "foundation"))}),
    "underhall": dict(
        name="Canticle Underhall", size=(64, 48), theme="sandstone", music="ruins", climate="cave", level=20, backdrop="ruins",
        built=[(25, 36, 14, 9), (30, 24, 4, 13), (8, 26, 16, 9), (40, 26, 16, 9), (20, 14, 24, 11), (6, 6, 12, 9), (46, 6, 12, 9), (26, 3, 12, 9)],
        paths=[([(23, 31), (31, 31)], 1.4), ([(33, 31), (41, 31)], 1.4), ([(17, 12), (21, 18)], 1.4), ([(47, 12), (43, 18)], 1.4), ([(32, 10), (32, 16)], 1.4)],
        moss=[(14, 31, 4, 2.4), (49, 31, 4, 2.4), (12, 11, 3, 2)],
        things=[("pillar:0", 27, 41), ("pillar:0", 36, 41), ("pillar:0", 23, 18), ("pillar:0", 40, 18), ("pillar:1", 23, 22), ("pillar:0", 40, 22),
                ("pillar:0", 28, 7), ("pillar:0", 35, 7), ("torch:0", 29, 39), ("torch:0", 34, 39), ("torch:0", 29, 17), ("torch:0", 34, 17),
                ("chest:0", 9, 9), ("chest:0", 54, 9), ("lyrestone:0", 31, 5), ("bones:0", 44, 33), ("statue:0", 12, 29)],
        exits={"south": (32, 44, "up", "room", ("canticle", "temple"))}),
    "spire_a": dict(
        name="Spire of Rests", size=(48, 32), theme="quiet", music="hush", climate="indoor", level=27, backdrop="hush",
        built=[(14, 16, 20, 13), (18, 5, 12, 12), (5, 18, 8, 8), (35, 18, 8, 8)], paths=[([(12, 22), (15, 22)], 0.9), ([(33, 22), (36, 22)], 0.9)],
        carpet=[(23, 8, 2, 21)],
        things=[("mute:0", 16, 19), ("mute:0", 31, 19), ("pillar:0", 18, 24), ("pillar:0", 29, 24), ("chest:0", 8, 21), ("machine:0", 38, 21), ("stairs:0", 23, 6)],
        exits={"south": (24, 28, "up", "world", ("wild", "spire")), "up": (24, 7, "down", "spire_b", "down")}),
    "spire_b": dict(
        name="Spire of Rests", size=(48, 32), theme="quiet", music="hush", climate="indoor", level=28, backdrop="hush",
        built=[(6, 6, 14, 9), (28, 6, 14, 9), (6, 19, 14, 9), (28, 19, 14, 9)],
        paths=[([(18, 10), (30, 10)], 0.9), ([(18, 24), (30, 24)], 0.9), ([(35, 12), (35, 21)], 0.9)],
        things=[("stairs:0", 11, 8), ("stairs:1", 11, 26), ("mute:0", 8, 9), ("machine:0", 33, 23), ("mute:0", 38, 9), ("chest:0", 17, 22), ("nest:0", 9, 23), ("pillar:0", 31, 10)],
        exits={"down": (12, 25, "up", "spire_a", "up"), "up": (12, 9, "down", "spire_c", "down")}),
    "spire_c": dict(
        name="Spire of Rests, Observatory of Silence", size=(48, 32), theme="quiet", music="hush", climate="indoor", level=30, backdrop="hush",
        rooms=[(24, 14, 15, 10)], built=[(21, 22, 6, 7)], paths=[],
        carpet=[(23, 12, 2, 16)],
        things=[("metronome:0", 22, 8), ("mute:0", 14, 10), ("mute:0", 33, 10), ("crystal:1", 11, 15), ("crystal:1", 36, 15)],
        exits={"down": (24, 27, "up", "spire_b", "up")}),
    "vault": dict(
        name="The First Vault", size=(48, 32), theme="vault", music="ruins", climate="cave", level=28, backdrop="ruins",
        built=[(17, 18, 14, 11), (10, 5, 28, 12), (22, 15, 4, 5)], paths=[], carpet=[(23, 8, 2, 21)],
        things=[("pedestal:0", 13, 9), ("pedestal:0", 16, 9), ("pedestal:0", 19, 9), ("pedestal:0", 28, 9), ("pedestal:0", 31, 9), ("pedestal:0", 34, 9),
                ("pedestal:0", 13, 14), ("pedestal:0", 34, 14), ("torch:0", 20, 21), ("torch:0", 27, 21), ("statue:0", 19, 26), ("statue:0", 28, 26), ("vaultdoor:0", 23, 7)],
        exits={"south": (24, 28, "up", "world", ("wild", "undersong_gate")), "down": (24, 8, "down", "undersong", None)}),
    "grotto_falls": dict(
        name="Grotto behind the Falls", size=(32, 16), theme="rock", music="cave", climate="cave", level=14, backdrop="cave",
        rooms=[(16, 10, 6, 4), (7, 7, 4, 3)], paths=[([(16, 10), (7, 7)], 1.2)], water=[(20, 8, 3, 2)], moss=[(14, 11, 3, 2)],
        things=[("crystal:0", 11, 5), ("chest:0", 5, 6)], exits={"south": (16, 14, "up", "world", ("wild", "grotto_falls"))}),
    "grotto_strand": dict(
        name="Tideworn Grotto", size=(32, 16), theme="sand", music="cave", climate="cave", level=13, backdrop="cave",
        rooms=[(16, 10, 6, 4), (25, 7, 4, 3)], paths=[([(16, 10), (25, 7)], 1.2)], water=[(11, 9, 3, 2.4)], moss=[(18, 11, 3, 2)],
        things=[("crystal:2", 21, 5), ("chest:0", 26, 6)], exits={"south": (16, 14, "up", "world", ("wild", "grotto_strand"))}),
    "grotto_tomb": dict(
        name="Buried Tomb", size=(32, 16), theme="sandstone", music="ruins", climate="cave", level=18, backdrop="ruins",
        built=[(10, 6, 12, 9), (23, 5, 6, 6)], paths=[([(20, 9), (25, 9)], 0.9)], moss=[(13, 11, 3, 2)],
        things=[("pillar:0", 12, 10), ("pillar:1", 19, 10), ("chest:0", 26, 8), ("bones:0", 13, 13)],
        exits={"south": (16, 14, "up", "world", ("wild", "grotto_tomb"))}),
    "grotto_den": dict(
        name="Frosted Den", size=(32, 16), theme="ice", music="cave", climate="cave", level=21, backdrop="ice",
        rooms=[(16, 10, 6, 4), (6, 8, 4, 3)], paths=[([(16, 10), (6, 8)], 1.2)], moss=[(18, 10, 3, 2)],
        things=[("crystal:0", 20, 6), ("chest:0", 5, 7), ("ice:0", 11, 9)], exits={"south": (16, 14, "up", "world", ("wild", "grotto_den"))}),
    "grotto_drift": dict(
        name="Driftglass Hollow", size=(32, 16), theme="rock", music="cave", climate="cave", level=19, backdrop="cave",
        rooms=[(16, 10, 7, 4), (26, 7, 4, 3)], paths=[([(16, 10), (26, 7)], 1.2)], water=[(12, 8, 3, 1.8)], moss=[(18, 11, 3, 2)],
        things=[("crystal:1", 20, 6), ("crystal:0", 9, 11), ("chest:0", 27, 6)], exits={"south": (16, 14, "up", "world", ("wild", "grotto_drift"))}),
    "grotto_fen": dict(
        name="Fen Hollow", size=(32, 16), theme="rock", music="cave", climate="cave", level=12, backdrop="cave",
        rooms=[(16, 10, 6, 4), (7, 9, 4, 3)], paths=[([(16, 10), (7, 9)], 1.2)], water=[(19, 8, 3, 2)], moss=[(14, 11, 4, 2)],
        things=[("crystal:1", 10, 6), ("chest:0", 5, 8)], exits={"south": (16, 14, "up", "world", ("wild", "grotto_fen"))}),
    "roof": dict(
        name="The Rooftops of Cadenza", size=(48, 48), theme="roof", music="castle", climate="summit", level=24, backdrop="cityw", outdoor=True, quarter=3,
        built=[(4, 35, 14, 7), (18, 37, 8, 2), (25, 32, 13, 10), (33, 24, 2, 9), (27, 16, 14, 8), (17, 19, 11, 2), (6, 14, 12, 9), (10, 9, 2, 6), (6, 4, 26, 6)], paths=[],
        things=[("flagpole:0", 5, 36), ("statue:0", 16, 36), ("lamp:0", 12, 36), ("statue:1", 26, 33), ("statue:1", 36, 33), ("snowman:0", 36, 40), ("lamp:0", 31, 33), ("flagpole:1", 40, 17), ("statue:0", 28, 17),
                ("lamp:0", 35, 17), ("statue:1", 7, 15), ("lamp:0", 15, 15), ("flagpole:0", 7, 5), ("flagpole:0", 30, 5), ("lamp:0", 14, 5), ("lamp:0", 24, 5), ("bench:0", 33, 40)],
        exits={"south": (9, 40, "up", "room", ("cadenza", "castle"))}),
    "refrain": dict(
        name="Hall of the Refrain", size=(48, 32), theme="vault", music="refrain", climate="cave", level=34, backdrop="refrain",
        rooms=[(24, 13, 16, 9)], built=[(21, 20, 6, 9)], paths=[], carpet=[(23, 11, 2, 18)],
        things=[("lyrestone:0", 23, 9), ("marble:0", 15, 9), ("marble:0", 33, 9), ("marble:0", 11, 14), ("marble:0", 37, 14), ("marble:0", 16, 19), ("marble:0", 32, 19), ("crystal:1", 19, 7), ("crystal:1", 29, 7)],
        exits={"south": (24, 28, "up", "world", ("wild", "refrain_shrine"))}),
    # sixteen-tile pieces that the endless Undersong is put together from: 5 x 2 rooms, openings in the middle of each side
    "undersong": dict(
        name="The Undersong", size=(80, 32), theme="undersong", music="undersong", climate="cave", level=30, backdrop="ruins", pieces=(5, 2),
        exits={}),
}

# what one finds in the chests: map -> {(x, y): (item, number)}
CHESTS = {
    "echo_hollow": {(7, 6): ("Moon Crystal", 1)}, "glasswind": {(7, 15): ("Star Syrup", 2)}, "mine": {(57, 7): ("Iron Plate", 1)},
    "crescendo": {(6, 16): ("Ember Heart", 1)}, "quiet_house": {(38, 7): ("Quiet Bell", 1), (43, 11): ("Star Orb", 5)},
    "underhall": {(9, 9): ("Sun Disc", 1), (54, 9): ("Star Syrup", 2)}, "spire_a": {(8, 21): ("Sunpetal Tea", 3)},
    "spire_b": {(17, 22): ("Aria Orb", 1)}, "grotto_falls": {(5, 6): ("Tide Pearl", 1)}, "grotto_strand": {(26, 6): ("Treasure Map", 1)},
    "grotto_tomb": {(26, 8): ("Dune Idol", 1)}, "grotto_den": {(5, 7): ("Frost Fang", 1)}, "grotto_drift": {(27, 6): ("Aria Orb", 1)},
    "grotto_fen": {(5, 8): ("Leaf Brooch", 1)},
}
