"""Rooms behind every door: size, floor, wall, furniture. Painted by tools/gen_caves.py, used by the game for doors and texts.

Coordinates: row 0-1 are the wall, column 0 and the last one are outside, the way out is in the middle of the last row.
f: furniture (key, x, y of the lower left tile[, text])     w: things on the wall (key, x[, text])     rug: (x, y, w, h, colour)
"""


def room(w, h, floor="wood", wall="cream", f=(), w_=(), rug=(), music="indoor", ex=None, **kw):
    r = dict(size=(w, h), floor=floor, wall=wall, f=list(f), w=list(w_), rug=list(rug), music=music, ex=w // 2 if ex is None else ex)
    r.update(kw)
    return r


def haven(wall="mint", k=0):
    return room(14, 10, "tile", wall, music="haven", haven=True, f=[
        ("healharp:0", 6, 3), ("counter:0", 4, 4), ("counter:0", 7, 4), ("nestbox:0", 11, 3), ("fern:%d" % (k % 4), 1, 3), ("fern:%d" % ((k + 2) % 4), 12, 8),
        ("sofa:%d" % (k % 4), 1, 7), ("table:4", 1, 8), ("armchair:%d" % (k % 3), 11, 7)],
        w_=[("window:0", 2), ("board:0", 9, "haven_board"), ("window:0", 12), ("wallclock:0", 4)], rug=[(6, 5, 3, 4, "teal")])


def shop(wall="blue", k=0, name="shop"):
    return room(14, 10, "tile", wall, music="shop", shop=name, f=[
        ("counter:1", 1, 4), ("goods:0", 5, 2), ("goods:1", 7, 2), ("goods:2", 9, 2), ("goods:1", 11, 2), ("goods:0", 8, 6), ("goods:2", 10, 6), ("crates:0", 12, 8),
        ("barrels:0", 1, 8), ("fern:1", 12, 5)],
        w_=[("window:1", 2), ("wallshelf:1", 3)], rug=[(5, 6, 2, 3, "blue")])


ROOMS = {}


def add(place, id_, r):
    ROOMS[(place, id_)] = r
    return r


# ------------------------------------------------------------------ Prelude
add("prelude", "home", room(13, 10, "wood", "cream", [
    ("stove:0", 1, 2), ("dresser:0", 3, 2), ("hearth:0", 6, 2), ("books:2", 9, 2), ("table:0", 3, 6), ("chair:0", 3, 4), ("chair:1", 4, 7), ("bed:1", 11, 4), ("dresser:2", 10, 3),
    ("armchair:1", 8, 5), ("fern:0", 1, 8), ("musicbox:0", 11, 6, "home_box"), ("sacks:0", 1, 4)],
    [("window:0", 4), ("painting:4", 9, "home_painting"), ("window:0", 11)], [(6, 4, 3, 2, "red")]))
add("prelude", "map_house", room(14, 10, "wood", "sand", [
    ("maptable:0", 5, 6), ("books:0", 1, 2), ("books:1", 3, 2), ("globe:0", 1, 5), ("desk:0", 10, 3), ("bed:0", 12, 5), ("stool:0", 8, 6), ("dresser:1", 12, 2), ("fern:1", 1, 8),
    ("sacks:1", 11, 8), ("easel:0", 9, 8)],
    [("wallmap:0", 5), ("window:1", 8), ("wallmap:0", 9), ("painting:5", 7)], [(4, 4, 6, 4, "blue")]))
add("prelude", "lab", room(18, 11, "tile", "white", [
    ("labtable:0", 1, 3), ("labtable:1", 3, 3), ("incubator:0", 6, 2), ("incubator:0", 7, 2), ("nestbox:0", 9, 3), ("books:0", 12, 2), ("books:3", 14, 2), ("desk:1", 13, 6),
    ("globe:0", 16, 3), ("aquarium:0", 1, 7), ("fern:2", 1, 9), ("fern:0", 16, 9), ("counter:1", 5, 6), ("counter:1", 8, 6)],
    [("board:1", 3), ("window:0", 6), ("window:0", 8), ("wallmap:1", 10)], [(7, 7, 4, 3, "green")], music="lab"))
add("prelude", "mill", room(10, 10, "plank", "stone", [
    ("gearbox:0", 1, 3), ("gearbox:0", 6, 3), ("sacks:0", 1, 5), ("sacks:0", 1, 6), ("sacks:1", 2, 7), ("table:4", 6, 6), ("stool:0", 5, 6), ("bucket:1", 8, 4), ("barrels:0", 6, 8)],
    [("window:1", 4)], []))
add("prelude", "haven", haven("mint", 0))
add("prelude", "shop", shop("blue", 0, "prelude"))
add("prelude", "elder_house", room(12, 9, "wood", "green", [
    ("bigbed:0", 8, 4), ("hearth:0", 4, 2), ("armchair:0", 3, 4), ("armchair:2", 6, 4), ("books:1", 1, 2), ("fern:1", 10, 7), ("table:1", 2, 7), ("trophy:2", 7, 2)],
    [("window:0", 7), ("painting:4", 9), ("wallclock:0", 3)], [(3, 5, 4, 2, "green")]))
add("prelude", "baker_house", room(12, 9, "tile", "rose", [
    ("stove:0", 1, 2), ("hearth:0", 3, 2), ("counter:0", 1, 5), ("goods:1", 6, 2), ("table:2", 7, 6), ("chair:0", 7, 5), ("sacks:0", 10, 2), ("sacks:1", 10, 4), ("barrels:0", 1, 7), ("fern:3", 10, 7)],
    [("window:0", 8), ("wallshelf:1", 9)], [(5, 6, 2, 2, "red")]))
# ------------------------------------------------------------------ Ariamere
add("ariamere", "conservatory", room(24, 16, "parquet", "blue", [
    ("organ:0", 10, 5), ("curtain:0", 5, 4), ("curtain:0", 16, 4), ("harp:0", 7, 5), ("cello:0", 15, 5), ("stand:0", 9, 6), ("stand:0", 14, 6), ("drums:0", 17, 5), ("piano:0", 5, 6),
    ("seats:0", 5, 10), ("seats:0", 9, 10), ("seats:0", 13, 10), ("seats:0", 17, 10), ("seats:0", 5, 12), ("seats:0", 9, 12), ("seats:0", 13, 12), ("seats:0", 17, 12),
    ("marble:0", 2, 6), ("marble:0", 21, 6), ("marble:0", 2, 12), ("marble:0", 21, 12)],
    [("stainedglass:0", 2), ("drape:1", 5), ("drape:1", 18), ("stainedglass:0", 20)], [(11, 7, 2, 8, "red")], music="concert"))
add("ariamere", "tide_hall", room(20, 15, "marble", "blue", [
    ("marble:0", 3, 5), ("marble:0", 16, 5), ("marble:0", 3, 11), ("marble:0", 16, 11), ("statue:0", 7, 3), ("statue:0", 12, 3), ("aquarium:0", 1, 3), ("aquarium:0", 17, 3), ("fern:0", 1, 13), ("fern:0", 18, 13)],
    [("drape:1", 5), ("bigwindow:0", 9), ("drape:1", 14)], [(8, 4, 4, 10, "blue")], music="hall", water=[(1, 7, 2, 4), (17, 7, 2, 4)], court=(8, 5, 4, 7)))
add("ariamere", "haven", haven("blue", 1))
add("ariamere", "shop", shop("mint", 1, "ariamere"))
add("ariamere", "cafe", room(14, 10, "wood", "mint", [
    ("counter:0", 1, 4), ("stove:0", 1, 2), ("goods:1", 4, 2), ("table:0", 6, 5), ("table:1", 10, 5), ("table:2", 6, 8), ("table:0", 10, 8), ("chair:0", 6, 4), ("chair:0", 10, 4), ("fern:1", 12, 3),
    ("gramophone:0", 9, 2)], [("window:0", 6), ("window:0", 8), ("painting:0", 11)], [], music="cafe"))
add("ariamere", "luthier_house", room(12, 9, "wood", "sand", [
    ("workbench:0", 1, 3), ("cello:0", 4, 2), ("cello:0", 5, 2), ("harp:0", 6, 2), ("desk:3", 8, 3), ("logs:0", 1, 7), ("bed:3", 10, 5), ("stand:0", 7, 5), ("stool:0", 3, 4)],
    [("window:1", 3), ("wallmap:1", 7)], [(4, 5, 3, 2, "brown")]))
add("ariamere", "fisher_house", room(12, 9, "wood", "blue", [
    ("aquarium:0", 1, 2), ("aquarium:0", 3, 2), ("bed:1", 10, 4), ("stove:0", 6, 2), ("table:2", 5, 6), ("chair:0", 5, 5), ("barrels:0", 1, 7), ("bucket:0", 3, 7), ("dresser:0", 9, 2)],
    [("window:0", 5), ("painting:0", 8)], []))
add("ariamere", "painter_house", room(13, 10, "wood", "white", [
    ("easel:0", 2, 3), ("easel:1", 4, 3), ("easel:2", 6, 3), ("easel:3", 9, 5), ("table:3", 2, 7), ("stool:0", 8, 6), ("bed:4", 11, 4), ("wardrobe:1", 8, 2), ("fern:0", 11, 8), ("bucket:1", 7, 7)],
    [("bigwindow:0", 2), ("painting:3", 5), ("painting:1", 7), ("painting:0", 10)], [(6, 6, 3, 2, "lilac")]))
add("ariamere", "poet_house", room(12, 9, "wood", "lilac", [
    ("books:0", 1, 2), ("books:1", 3, 2), ("books:0", 5, 2), ("desk:0", 8, 3), ("bed:4", 10, 5), ("armchair:1", 3, 5), ("table:3", 4, 7), ("fern:2", 1, 7)],
    [("window:1", 7), ("painting:2", 10)], [(3, 5, 3, 2, "lilac")]))
# ------------------------------------------------------------------ Castle Cadenza
add("cadenza", "castle", room(28, 18, "marble", "stone", [
    ("throne:0", 13, 4), ("armor:0", 4, 3), ("armor:0", 7, 3), ("armor:0", 20, 3), ("armor:0", 23, 3), ("marble:0", 9, 7), ("marble:0", 18, 7), ("marble:0", 9, 12), ("marble:0", 18, 12),
    ("marble:0", 4, 9), ("marble:0", 23, 9), ("statue:0", 2, 14), ("statue:0", 25, 14), ("longtable:0", 3, 7), ("longtable:1", 21, 7), ("harp:0", 11, 4), ("cello:0", 16, 4), ("stairs:0", 25, 4)],
    [("stainedglass:0", 9), ("drape:3", 12), ("drape:3", 15), ("stainedglass:0", 17), ("drape:1", 5), ("drape:1", 22), ("sconce:0", 8), ("sconce:0", 19)],
    [(13, 5, 2, 12, "violet")], music="castle", court=(10, 6, 8, 8)))
add("cadenza", "haven", haven("lilac", 2))
add("cadenza", "shop", shop("stone", 2, "cadenza"))
add("cadenza", "frost_hall", room(20, 15, "ice", "white", [
    ("marble:0", 3, 5), ("marble:0", 16, 5), ("marble:0", 3, 11), ("marble:0", 16, 11), ("crystal:0", 6, 3), ("crystal:0", 13, 3), ("crystal:0", 2, 13), ("crystal:0", 17, 13), ("statue:0", 9, 3)],
    [("drape:1", 4), ("bigwindow:0", 6), ("bigwindow:0", 12), ("drape:1", 15)], [], music="hall", court=(7, 5, 6, 7)))
add("cadenza", "observatory", room(16, 12, "wood", "night", [
    ("telescope:0", 6, 5), ("globe:0", 3, 3), ("books:1", 11, 2), ("books:0", 13, 2), ("desk:2", 11, 6), ("maptable:0", 2, 8), ("fern:2", 14, 10), ("stairs:0", 1, 3)],
    [("bigwindow:0", 5), ("bigwindow:0", 8), ("painting:2", 4)], [(5, 6, 6, 3, "blue")], music="lab"))
add("cadenza", "knight_house", room(12, 9, "stone", "stone", [
    ("armor:0", 1, 2), ("armor:0", 2, 2), ("hearth:0", 5, 2), ("bed:1", 10, 4), ("table:4", 4, 6), ("chair:0", 4, 5), ("wardrobe:0", 8, 2), ("trophy:0", 3, 2), ("barrels:0", 1, 7)],
    [("antlers:0", 4), ("drape:0", 7), ("window:1", 10)], [(4, 3, 4, 1, "red")]))
add("cadenza", "weaver_house", room(12, 9, "wood", "rose", [
    ("loom:0", 1, 3), ("loom:0", 4, 3), ("hearth:0", 7, 2), ("wardrobe:1", 9, 2), ("table:1", 7, 6), ("chair:0", 7, 5), ("bed:0", 10, 5), ("sacks:1", 1, 7), ("sacks:0", 2, 7)],
    [("window:0", 3), ("drape:2", 6)], [(3, 5, 3, 3, "red")]))
add("cadenza", "champion_house", room(14, 10, "parquet", "gold", [
    ("trophy:0", 1, 2), ("trophy:1", 2, 2), ("trophy:3", 3, 2), ("books:3", 4, 2), ("hearth:0", 6, 2), ("bigbed:1", 11, 4), ("piano:0", 2, 6), ("armchair:1", 7, 4), ("fern:3", 12, 8), ("trophy:4", 9, 2)],
    [("window:0", 3), ("painting:5", 9), ("window:0", 11)], [(5, 5, 5, 3, "violet")]))
add("cadenza", "skater_house", room(12, 9, "wood", "blue", [
    ("bed:1", 10, 4), ("trophy:3", 1, 2), ("trophy:1", 2, 2), ("wardrobe:0", 4, 2), ("hearth:0", 7, 2), ("sofa:1", 6, 6), ("snowglobe:0", 3, 2), ("fern:1", 1, 7)],
    [("window:0", 3), ("drape:1", 10)], [(6, 4, 3, 1, "blue")]))
# ------------------------------------------------------------------ Rondo Ridge
add("rondo", "iron_hall", room(20, 15, "stone", "brick", [
    ("furnace:0", 2, 3), ("furnace:0", 16, 3), ("anvil:0", 5, 4), ("anvil:0", 14, 4), ("pillar:0", 3, 7), ("pillar:0", 16, 7), ("pillar:0", 3, 12), ("pillar:0", 16, 12), ("workbench:0", 7, 2),
    ("workbench:0", 11, 2), ("minecart:1", 1, 10), ("minecart:0", 17, 10)],
    [("sconce:0", 5), ("drape:0", 9), ("drape:0", 10), ("sconce:0", 14)], [], music="hall", court=(7, 5, 6, 7), lava=[(8, 13, 0, 0)]))
add("rondo", "museum", room(20, 13, "marble", "gold", [
    ("skeleton:0", 8, 5), ("showcase:1", 2, 4), ("showcase:2", 4, 4), ("showcase:0", 15, 4), ("showcase:3", 17, 4), ("showcase:4", 2, 9), ("fossil:0", 4, 9), ("armor:0", 14, 9), ("statue:1", 17, 9),
    ("marble:0", 6, 8), ("marble:0", 13, 8), ("fern:0", 1, 11), ("fern:0", 18, 11)],
    [("painting:0", 3), ("painting:4", 5), ("bigwindow:0", 9), ("painting:1", 14), ("painting:6", 16)], [(8, 7, 4, 4, "red")], music="museum"))
add("rondo", "haven", haven("sand", 3))
add("rondo", "shop", shop("sand", 3, "rondo"))
add("rondo", "clocktower", room(12, 11, "plank", "wood", [
    ("gearbox:0", 1, 3), ("gearbox:0", 3, 3), ("gearbox:0", 7, 3), ("gearbox:0", 9, 3), ("workbench:0", 1, 6), ("stairs:0", 9, 6), ("table:3", 3, 9), ("stool:0", 4, 7)],
    [("wallclock:0", 5), ("wallclock:0", 6)], [(4, 5, 4, 2, "green")], music="clock"))
add("rondo", "smith_house", room(12, 9, "stone", "brick", [
    ("furnace:0", 1, 3), ("anvil:0", 4, 3), ("bed:0", 10, 4), ("table:4", 6, 6), ("chair:0", 6, 5), ("wardrobe:0", 7, 2), ("crates:0", 1, 7), ("barrels:0", 2, 7)],
    [("window:1", 5), ("antlers:0", 9)], []))
add("rondo", "potter_house", room(12, 9, "tile", "sand", [
    ("wheel:0", 3, 5), ("wheel:0", 5, 5), ("furnace:0", 1, 3), ("goods:0", 6, 2), ("dresser:0", 8, 2), ("bed:3", 10, 4), ("pot:0", 1, 7), ("pot:0", 2, 7), ("pot:0", 9, 7)],
    [("window:0", 4), ("wallshelf:1", 8)], []))
add("rondo", "miner_house", room(12, 9, "wood", "wood", [
    ("bunk:0", 10, 4), ("bunk:1", 9, 4), ("hearth:0", 4, 2), ("table:4", 3, 6), ("chair:0", 3, 5), ("chair:0", 4, 5), ("minecart:1", 1, 7), ("showcase:2", 1, 2), ("crates:0", 7, 2)],
    [("window:1", 2), ("sconce:0", 7)], [(3, 3, 4, 1, "brown")]))
add("rondo", "weaver2_house", room(12, 9, "wood", "green", [
    ("loom:0", 1, 3), ("sofa:2", 5, 3), ("wardrobe:0", 8, 2), ("bed:2", 10, 5), ("table:0", 4, 7), ("fern:3", 1, 7), ("chair:0", 4, 6)],
    [("window:0", 4), ("painting:3", 6)], [(4, 4, 4, 2, "green")]))
add("rondo", "gardener_house", room(12, 9, "wood", "mint", [
    ("fern:0", 1, 2), ("fern:1", 2, 2), ("fern:2", 3, 2), ("fern:3", 4, 2), ("stove:0", 6, 2), ("bed:2", 10, 4), ("table:4", 4, 6), ("chair:0", 4, 5), ("bucket:0", 8, 2), ("fern:3", 1, 7), ("planter:0", 9, 7)],
    [("window:0", 5), ("wallshelf:2", 8)], [(4, 6, 4, 1, "green")]))
# ------------------------------------------------------------------ Meadowsong
add("meadowsong", "meadow_hall", room(20, 14, "hay", "wood", [
    ("hay:0", 1, 3), ("hay:0", 3, 3), ("hay:0", 15, 3), ("hay:0", 17, 3), ("cart:0", 1, 7), ("haystack:0", 17, 7), ("haystack:0", 18, 8), ("trough:0", 8, 2), ("trough:0", 10, 2), ("sacks:0", 1, 12), ("sacks:0", 18, 12),
    ("nest:0", 5, 3), ("nest:0", 13, 3)],
    [("drape:2", 7), ("window:1", 4), ("window:1", 15), ("drape:2", 12)], [], music="hall", court=(6, 5, 8, 6)))
add("meadowsong", "haven", haven("green", 0))
add("meadowsong", "shop", shop("green", 0, "meadowsong"))
add("meadowsong", "farm_house", room(12, 9, "wood", "cream", [
    ("stove:1", 1, 2), ("longtable:0", 3, 6), ("chair:0", 3, 4), ("chair:0", 5, 4), ("bigbed:2", 8, 4), ("dresser:0", 7, 2), ("sacks:0", 1, 7), ("bucket:0", 4, 2), ("hay:0", 9, 7)],
    [("window:0", 5), ("antlers:0", 3), ("window:0", 9)], []))
add("meadowsong", "homestead", room(16, 12, "wood", "cream", [], [("window:0", 3), ("bigwindow:0", 7), ("window:0", 12)], [], music="home", housing=True))
add("meadowsong", "weaver3_house", room(12, 9, "wood", "rose", [
    ("loom:0", 1, 3), ("hearth:0", 5, 2), ("bed:0", 10, 4), ("sofa:0", 4, 5), ("plush:0", 8, 2), ("plush:2", 9, 2), ("table:0", 7, 7), ("fern:1", 1, 7)],
    [("window:0", 4), ("painting:3", 8)], [(4, 3, 4, 1, "red")]))
add("meadowsong", "fishing_hut", room(10, 8, "plank", "wood", [
    ("aquarium:0", 1, 2), ("crates:0", 8, 2), ("barrels:0", 6, 2), ("counter:0", 1, 5), ("bucket:0", 8, 5), ("trophy:3", 4, 2)], [("window:1", 4), ("painting:0", 5)], []))
# ------------------------------------------------------------------ Port Chorus
add("chorus", "arena", room(26, 18, "arena", "blue", [
    ("seats:0", 2, 4), ("seats:0", 6, 4), ("seats:0", 17, 4), ("seats:0", 21, 4), ("seats:0", 2, 6), ("seats:0", 21, 6), ("marble:0", 10, 4), ("marble:0", 15, 4), ("flagpole:0", 11, 3), ("flagpole:1", 14, 3), ("trophy:0", 12, 3),
    ("trophy:1", 13, 3), ("counter:0", 2, 14), ("counter:0", 21, 14), ("nestbox:0", 22, 16), ("fern:0", 1, 16), ("fern:0", 24, 11)],
    [("drape:0", 4), ("drape:1", 9), ("bigwindow:0", 12), ("drape:1", 16), ("drape:0", 21)], [], music="arena", court=(7, 6, 12, 8)))
add("chorus", "foundation", room(20, 14, "tile", "lilac", [
    ("counter:1", 8, 5), ("sofa:1", 2, 5), ("sofa:1", 16, 5), ("fern:2", 1, 3), ("fern:2", 18, 3), ("marble:0", 5, 5), ("marble:0", 14, 5), ("marble:0", 5, 11), ("marble:0", 14, 11), ("stairs:1", 16, 9),
    ("showcase:0", 9, 9, "gala_case"), ("table:0", 2, 9), ("nest:0", 2, 3), ("statue:0", 3, 12), ("statue:0", 16, 12), ("stairs:0", 11, 3)],
    [("drape:3", 6), ("painting:4", 8, "sordina_painting"), ("drape:3", 13), ("bigwindow:0", 2), ("bigwindow:0", 16)], [(8, 6, 4, 7, "violet")], music="hush_soft"))
add("chorus", "haven", haven("white", 1))
add("chorus", "shop", room(18, 11, "tile", "sand", [
    ("counter:0", 1, 4), ("counter:0", 7, 4), ("counter:0", 13, 4), ("goods:0", 4, 2), ("goods:1", 10, 2), ("goods:2", 16, 2), ("goods:0", 3, 7), ("goods:1", 7, 7), ("goods:2", 11, 7), ("barrels:0", 14, 9), ("crates:0", 1, 9),
    ("fern:0", 16, 9)], [("window:0", 2), ("window:0", 8), ("window:0", 14)], [(8, 8, 2, 2, "blue")], music="shop", shop="chorus"))
add("chorus", "spark_hall", room(20, 15, "stone", "night", [
    ("gearbox:0", 1, 3), ("gearbox:0", 17, 3), ("machine:0", 5, 3), ("machine:0", 13, 3), ("arcade:0", 8, 3), ("arcade:0", 11, 3), ("pillar:0", 3, 7), ("pillar:0", 16, 7), ("drums:0", 9, 2), ("streetlamp:0", 4, 12), ("streetlamp:0", 15, 12)],
    [("drape:1", 4), ("drape:1", 15), ("board:1", 7), ("board:1", 11)], [], music="hall", court=(7, 5, 6, 7)))
add("chorus", "flat_a", room(14, 10, "wood", "sand", [
    ("sofa:2", 2, 5), ("table:0", 2, 7), ("books:0", 1, 2), ("arcade:0", 4, 2), ("bed:1", 12, 4), ("bed:0", 10, 4), ("stove:0", 6, 2), ("fern:1", 12, 8), ("plush:3", 9, 2)],
    [("bigwindow:0", 8), ("painting:6", 5)], [(2, 5, 4, 3, "green")]))
add("chorus", "flat_b", room(14, 10, "wood", "blue", [
    ("bigbed:1", 11, 4), ("desk:2", 1, 3), ("gramophone:0", 4, 2), ("sofa:3", 5, 5), ("table:1", 5, 7), ("books:3", 7, 2), ("cage:0", 9, 2), ("fern:3", 1, 8)],
    [("bigwindow:0", 2), ("painting:2", 6), ("window:0", 12)], [(4, 5, 5, 3, "blue")]))
add("chorus", "captain_house", room(13, 9, "plank", "wood", [
    ("helm:0", 6, 2), ("globe:0", 1, 3), ("maptable:0", 4, 6), ("bed:1", 11, 4), ("books:1", 2, 2), ("showcase:4", 9, 2), ("aquarium:0", 1, 7), ("barrels:0", 10, 7)],
    [("window:1", 4), ("wallmap:0", 7), ("window:1", 11)], [(4, 4, 4, 1, "blue")]))
add("chorus", "cafe", room(14, 10, "tile", "brick", [
    ("counter:0", 1, 4), ("stove:0", 1, 2), ("goods:0", 4, 2), ("table:2", 7, 5), ("table:0", 10, 5), ("table:1", 7, 8), ("table:2", 10, 8), ("chair:0", 7, 4), ("chair:0", 10, 4), ("gramophone:0", 12, 2), ("fern:0", 12, 8)],
    [("window:0", 7), ("window:0", 9), ("painting:6", 11)], [], music="cafe"))
add("chorus", "warehouse", room(20, 13, "stone", "metal", [
    ("crates:0", 2, 3), ("crates:0", 3, 3), ("crates:0", 5, 3), ("crates:0", 2, 5), ("container:0", 7, 4), ("container:1", 11, 4), ("container:1", 7, 8), ("crates:0", 15, 3), ("crates:0", 16, 5), ("barrels:0", 17, 8), ("barrels:0", 2, 10),
    ("crates:0", 13, 9), ("crates:0", 14, 9), ("minecart:0", 16, 11)], [("window:1", 5), ("window:1", 10), ("window:1", 15)], [], music="mystery"))
add("chorus", "lighthouse", room(11, 11, "stone", "white", [
    ("stairs:0", 7, 3), ("machine:0", 2, 3), ("table:3", 2, 7), ("stool:0", 4, 7), ("bed:1", 9, 7), ("barrels:0", 1, 9), ("lever:0", 5, 2)], [("window:1", 2), ("window:1", 5)], [(4, 5, 3, 2, "blue")], music="indoor"))
# ------------------------------------------------------------------ Embersong
add("embersong", "bathhouse", room(24, 14, "tile", "wood", [
    ("counter:0", 10, 5), ("screen:0", 2, 4), ("screen:0", 20, 4), ("fern:0", 5, 3), ("fern:0", 18, 3), ("lantern:0", 9, 3), ("lantern:0", 14, 3), ("bucket:1", 8, 8), ("bucket:1", 15, 8), ("table:4", 7, 11), ("table:0", 15, 11)],
    [("drape:0", 7), ("drape:0", 16), ("bigwindow:0", 11), ("mirror:0", 4), ("mirror:0", 19)], [(11, 7, 2, 6, "red")], music="bath", water=[(1, 6, 6, 5), (17, 6, 6, 5)]))
add("embersong", "ember_hall", room(20, 15, "sandstone", "wine", [
    ("torch:0", 4, 3), ("torch:0", 15, 3), ("torch:0", 6, 3), ("torch:0", 13, 3), ("pillar:0", 3, 7), ("pillar:0", 16, 7), ("pillar:0", 3, 12), ("pillar:0", 16, 12), ("stove:1", 8, 2), ("stove:1", 10, 2), ("fern:3", 1, 13), ("fern:3", 18, 13)],
    [("drape:0", 5), ("drape:0", 14), ("bigwindow:0", 9)], [], music="hall", court=(7, 5, 6, 7)))
add("embersong", "haven", haven("rose", 3))
add("embersong", "shop", shop("wine", 1, "embersong"))
add("embersong", "lantern_house", room(12, 9, "wood", "wine", [
    ("lantern:0", 1, 2), ("lantern:0", 3, 2), ("workbench:0", 5, 2), ("lantern:0", 8, 2), ("bed:3", 10, 4), ("table:3", 4, 6), ("stool:0", 6, 6), ("screen:0", 1, 7)],
    [("window:1", 4), ("sconce:0", 7), ("sconce:0", 9)], [(4, 4, 3, 1, "red")]))
add("embersong", "cook_house", room(12, 9, "tile", "cream", [
    ("stove:0", 1, 2), ("stove:1", 3, 2), ("counter:0", 1, 5), ("table:2", 6, 6), ("table:4", 8, 6), ("bed:0", 10, 3), ("sacks:0", 6, 2), ("fern:3", 10, 7), ("pot:0", 7, 2)],
    [("window:0", 5), ("wallshelf:1", 7)], [(5, 7, 3, 1, "red")]))
add("embersong", "old_house", room(12, 9, "tatami", "sand", [
    ("bed:4", 10, 4), ("table:4", 4, 5), ("screen:0", 1, 3), ("fern:1", 7, 2), ("musicbox:0", 8, 2), ("books:1", 5, 2), ("stand:0", 1, 7)],
    [("window:1", 3), ("painting:5", 8)], [(3, 6, 5, 2, "wine")]))
# ------------------------------------------------------------------ Canticle Camp
add("canticle", "temple", room(24, 16, "sandstone", "sandstone", [
    ("pillar:0", 4, 5), ("pillar:0", 19, 5), ("pillar:0", 4, 9), ("pillar:0", 19, 9), ("pillar:1", 4, 13), ("pillar:0", 19, 13), ("torch:0", 7, 3), ("torch:0", 16, 3), ("statue:0", 9, 4), ("statue:0", 14, 4),
    ("stairs:1", 11, 6), ("crates:0", 2, 14), ("tripod:0", 21, 12), ("fossil:0", 20, 7), ("pedestal:0", 12, 3)],
    [("wallmap:1", 5), ("wallmap:1", 17), ("sconce:0", 10), ("sconce:0", 13)], [], music="ruins"))
add("canticle", "haven", haven("sand", 2))
add("canticle", "shop", shop("sandstone", 2, "canticle"))
add("canticle", "dune_hall", room(20, 15, "sand", "sandstone", [
    ("pillar:0", 3, 5), ("pillar:0", 16, 5), ("pillar:1", 3, 11), ("pillar:1", 16, 11), ("showcase:1", 6, 3), ("showcase:4", 13, 3), ("fossil:0", 9, 3), ("obelisk:0", 1, 3), ("obelisk:0", 18, 3), ("skull:0", 2, 13), ("bones:0", 16, 13)],
    [("drape:0", 5), ("drape:0", 14), ("sconce:0", 8), ("sconce:0", 11)], [], music="hall", court=(7, 5, 6, 7)))
add("canticle", "scholar_tent", room(12, 9, "sand", "cloth", [
    ("maptable:0", 3, 6), ("books:0", 1, 2), ("books:1", 3, 2), ("showcase:3", 6, 2), ("desk:2", 8, 3), ("bed:3", 10, 6), ("crates:0", 1, 7), ("tripod:0", 9, 7)],
    [("wallmap:1", 7)], [(3, 4, 4, 3, "red")]))
# ------------------------------------------------------------------ lone houses
add("wild", "crossroads_inn", room(18, 12, "wood", "wood", [
    ("counter:0", 1, 4), ("barrels:0", 1, 2), ("goods:0", 3, 2), ("hearth:0", 8, 2), ("longtable:0", 6, 7), ("longtable:1", 11, 7), ("chair:0", 6, 5), ("chair:0", 8, 5), ("chair:0", 11, 5), ("chair:0", 13, 5), ("piano:0", 14, 3),
    ("stairs:0", 11, 2), ("fern:0", 16, 10), ("table:2", 2, 9), ("cello:0", 16, 3)],
    [("antlers:0", 7), ("window:1", 6), ("painting:1", 10), ("window:1", 14)], [(7, 3, 4, 1, "red")], music="inn"))
add("wild", "herbalist", room(12, 9, "wood", "green", [
    ("books:2", 1, 2), ("stove:1", 3, 2), ("pot:0", 5, 3), ("books:2", 6, 2), ("table:4", 3, 6), ("fern:0", 8, 2), ("fern:2", 9, 2), ("bed:2", 10, 4), ("fern:1", 1, 7), ("stool:0", 5, 6)],
    [("window:1", 5), ("wallshelf:2", 8)], [(3, 4, 4, 1, "green")]))
add("wild", "ranger_lodge", room(16, 11, "wood", "wood", [
    ("hearth:0", 7, 2), ("bunk:0", 1, 4), ("bunk:1", 2, 4), ("maptable:0", 6, 7), ("nestbox:0", 11, 3), ("wardrobe:0", 13, 3), ("sofa:2", 11, 7), ("nest:0", 2, 8), ("crates:0", 14, 9), ("coatrack:0", 5, 2)],
    [("antlers:0", 5), ("window:1", 3), ("window:1", 10), ("wallmap:0", 12)], [(6, 3, 4, 2, "green")]))
add("wild", "beekeeper", room(10, 8, "wood", "gold", [
    ("beehouse:0", 1, 2), ("stove:1", 4, 2), ("table:4", 3, 5), ("bed:3", 8, 4), ("goods:0", 6, 2), ("pot:0", 1, 6)], [("window:1", 3)], []))
add("wild", "hermit", room(10, 8, "plank", "wood", [
    ("books:0", 1, 2), ("books:1", 3, 2), ("bed:4", 8, 4), ("table:3", 3, 5), ("telescope:0", 5, 4), ("fern:1", 1, 6)], [("window:1", 7)], [(3, 6, 3, 1, "blue")]))
add("wild", "old_cantor", room(14, 12, "moss", "bark", [
    ("pedestal:0", 6, 3), ("nest:0", 2, 4), ("nest:0", 10, 4), ("logs:0", 1, 10), ("lantern:0", 4, 3), ("lantern:0", 9, 3), ("fern:1", 12, 9), ("fern:0", 1, 7)], [("sconce:0", 5), ("sconce:0", 8)], [], music="cantor"))
add("wild", "shipwreck", room(16, 10, "plank", "wood", [
    ("barrels:0", 1, 3), ("crates:0", 4, 3), ("helm:0", 7, 3), ("showcase:4", 12, 3), ("maptable:0", 9, 6), ("bones:0", 2, 7), ("crates:0", 13, 8), ("barrels:0", 11, 8), ("bunk:0", 14, 4)],
    [("window:1", 3), ("wallmap:0", 9), ("window:1", 13)], [], music="mystery"))
