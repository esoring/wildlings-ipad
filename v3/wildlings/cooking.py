"""Recipes for the stove and plans for the workbench, and what a dish does."""
from .data.items import ITEMS

RECIPES = {        # dish: ingredients
    "Traveller's Porridge": {"Wheat": 2, "Blushberry": 1}, "Basil's Ferry Soup": {"Kelp": 1, "Pepperroot": 1, "Sea Salt": 1, "Mushroom": 1}, "Pepper Stew": {"Pepperroot": 2, "Mushroom": 1},
    "Bitter Nut Bread": {"Wheat": 2, "Bitter Nut": 2}, "Sourleaf Salad": {"Sourleaf": 2, "River Herb": 1}, "Sunmelon Tart": {"Sunmelon": 2, "Wheat": 1}, "Moonplum Pudding": {"Moonplum": 2, "Wild Honey": 1},
    "Mushroom Skewers": {"Mushroom": 3}, "Honey Cake": {"Wild Honey": 1, "Wheat": 2}, "Kelp Rolls": {"Kelp": 2, "Sea Salt": 1}, "Pumpkin Pancakes": {"Pumpkin": 1, "Wheat": 1},
    "Radish Broth": {"Snow Radish": 2, "River Herb": 1}, "Date Balls": {"Desert Date": 2, "Bitter Nut": 1}, "Harvest Pie": {"Pumpkin": 1, "Wheat": 2, "Bitter Nut": 1},
    "Festival Dumplings": {"Wheat": 2, "Mushroom": 1, "Sourleaf": 1}, "Grand Picnic": {"Sunmelon": 1, "Pumpkin": 1, "Wild Honey": 1, "Desert Date": 1, "Snow Radish": 1},
}
FIRST = ["Traveller's Porridge", "Mushroom Skewers"]                       # what Uncle Basil teaches on the first evening
TEACH = {          # cook: [(dish, price of the lesson)]
    "delphine": [("Sourleaf Salad", 300), ("Kelp Rolls", 500), ("Sunmelon Tart", 700)], "bruno": [("Pumpkin Pancakes", 500), ("Bitter Nut Bread", 500), ("Festival Dumplings", 900)],
    "salvo": [("Pepper Stew", 400), ("Radish Broth", 500), ("Date Balls", 900)], "martha": [("Honey Cake", 500), ("Harvest Pie", 700), ("Moonplum Pudding", 1200)], "odette": [("Moonplum Pudding", 1000)],
}
PLANS = {          # thing: (materials, how many come out, chimes needed)
    "Bond Orb": ({"Sea Glass": 1, "Smooth Stone": 1}, 2, 0), "Glow Orb": ({"Sea Glass": 1, "Glow Moss": 2}, 2, 1), "Star Orb": ({"Star Sand": 2, "Sea Glass": 2}, 2, 3), "Moonlit Orb": ({"Glow Moss": 2, "Amber": 1}, 2, 2),
    "Tide Orb": ({"Seashell": 2, "Sea Glass": 1}, 2, 1), "Homely Orb": ({"Soft Fluff": 2, "Driftwood": 1}, 2, 0), "Swift Orb": ({"Bright Feather": 2, "Amber": 1}, 2, 2), "Lullaby Orb": ({"Soft Fluff": 2, "Silk Thread": 1}, 2, 2),
    "Honeycomb": ({"Amber": 1, "Silk Thread": 1}, 1, 1), "Calm Spray": ({"Seashell": 2, "Glow Moss": 1}, 1, 1), "Bond Treat": ({"Soft Fluff": 1, "Seashell": 1, "Bright Feather": 1}, 1, 0), "Tuning Tonic": ({"Crystal Splinter": 1, "Glow Moss": 1}, 1, 3),
    "Sweet Incense": ({"Volcano Ash": 1, "Amber": 1}, 1, 2), "Feather Anklet": ({"Bright Feather": 4, "Gold Thread": 1}, 1, 3), "Iron Plate": ({"Iron Scrap": 6}, 1, 3), "Rain Cape": ({"Silk Thread": 4, "Seashell": 2}, 1, 2),
    "Berry Pouch": ({"Silk Thread": 2, "Soft Fluff": 2}, 1, 1), "Friend Ribbon": ({"Silk Thread": 3, "Gold Thread": 1}, 1, 2), "Moon Bead": ({"Glow Moss": 4, "Crystal Splinter": 2}, 1, 3), "Frost Fang": ({"Crystal Splinter": 3, "Iron Scrap": 2}, 1, 4),
    "Tuning Fork": ({"Iron Scrap": 4, "Crystal Splinter": 3}, 1, 4), "Big Drum": ({"Driftwood": 5, "Silk Thread": 3}, 1, 4), "Echo Bell": ({"Old Gear": 3, "Gold Thread": 2, "Crystal Splinter": 2}, 1, 5), "Glass Heart": ({"Sea Glass": 6, "Volcano Ash": 3}, 1, 5),
    "Ember Heart": ({"Volcano Ash": 6, "Amber": 3}, 1, 6), "Star Syrup": ({"Star Sand": 4, "Amber": 2, "Gold Thread": 1}, 1, 6),
}


def can_make(st, needs, n=1):
    return all(st.count(i) >= k * n for i, k in needs.items())


def how_many(st, needs):
    return min(st.count(i) // k for i, k in needs.items())


def pay(st, needs, n=1):
    for i, k in needs.items():
        st.use_item(i, k * n)


def known(st):
    return [d for d in RECIPES if d in st.recipes]


def serve(st, dish):
    """The whole team eats. Returns what happens; the dish has already been taken from the bag or paid for."""
    d = ITEMS[dish]
    out = []
    st.bump("meals")
    if d.get("team_heal"):
        for c in st.party:
            if not c.fainted:
                c.hp = min(c.max_hp, c.hp + d["team_heal"])
                if d.get("cure"):
                    c.status, c.sleep_turns = None, 0
                if d.get("pp"):
                    c.heal_full()
        out.append("Everybody feels better.")
    if d.get("team_bond"):
        for c in st.party:
            c.add_bond(d["team_bond"])
        out.append("Your team moves closer together.")
    if d.get("buff"):
        st.buffs[d["buff"]] = max(st.time, st.buffs.get(d["buff"], 0)) + d["minutes"]
        out.append(d["desc"])
    from .data.traits import PERSONALITIES
    fans = [c for c in st.party if PERSONALITIES[c.pers][2] == d["taste"] and not c.fainted]
    for c in fans:
        c.add_bond(5)
    if fans:
        out.append("*%s* loves the taste!" % fans[0].name)
    return "Delicious! " + " ".join(out)
