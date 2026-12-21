"""Achievements: goals with a progress counter and a reward.

Each entry: id, name, description, category, tier (1 bronze, 2 silver, 3 gold),
a progress function  st -> (current, goal)  and the reward, a list of
(item, count); the item "$" means coins. Rewards go straight to the bag when
the achievement unlocks, and the bigger the goal, the bigger the reward.
"""
from .species import SPECIES

LEGENDS = ("Aetherion", "Solarion", "Noctyra")
WARDENS = ("juno", "ivy", "marlow", "forge", "sahra", "pyra", "glacia", "lyra")
WEATHER_KINDS = ("sunny", "rain", "storm", "snow", "fog", "sand", "ash")
CATEGORIES = ["Story", "Explorer", "Collector", "Battle", "World"]
TIER_NAMES = {1: "Bronze", 2: "Silver", 3: "Gold"}
TIER_COLORS = {1: (205, 127, 70), 2: (176, 186, 204), 3: (246, 196, 60)}


def _flag(name):
    return lambda st: (1 if name in st.flags else 0, 1)


def _stat(key, goal):
    return lambda st: (st.stat(key), goal)


def _outdoor_visited(st):
    from .maps import OUTDOOR
    return len([k for k in OUTDOOR if k in st.visited])


def _types_caught(st):
    return len({t for s in st.caught if s in SPECIES for t in SPECIES[s]["types"]})


def _best_level(st):
    return max([c.level for c in st.party + st.box] or [0])


def _gifts(st):
    return len([f for f in st.flags if f.startswith("gift_")])


def _wardens(st):
    return len([w for w in WARDENS if "beat_" + w in st.flags])


A = [
    # ---- Story ----
    ("partner", "A Bond Begins", "Receive your first Wildling.", "Story", 1,
     _flag("got_starter"), [("Potion", 3)]),
    ("rook1", "Friendly Rivals", "Win your first battle against Rook.", "Story", 1,
     _flag("beat_rook1"), [("$", 500)]),
    ("sigil1", "First Sigil", "Earn your first Warden Sigil.", "Story", 1,
     lambda st: (len(st.sigils), 1), [("Great Orb", 3)]),
    ("sigil4", "Halfway There", "Earn four Warden Sigils.", "Story", 2,
     lambda st: (len(st.sigils), 4), [("Ultra Orb", 3), ("Revive", 1)]),
    ("sigil8", "Sigil Master", "Earn all eight Warden Sigils.", "Story", 3,
     lambda st: (len(st.sigils), 8), [("Growth Tonic", 2), ("$", 5000)]),
    ("nyx", "Lantern Out", "Stop the Eclipse Circle's plan in Mirewood Marsh.", "Story", 2,
     _flag("beat_nyx"), [("Full Heal", 3), ("Super Potion", 3)]),
    ("corvin", "Shut Down the Works", "Defeat Admin Corvin in the Ironworks.", "Story", 2,
     _flag("beat_corvin"), [("Hyper Potion", 3)]),
    ("tower", "Tower Breaker", "Defeat Vesper at the top of the Eclipse Tower.", "Story", 2,
     _flag("beat_vesper1"), [("Ultra Orb", 3), ("Ether", 2)]),
    ("vesper", "Circle Broken", "Defeat Vesper in the Shadow Ruins.", "Story", 3,
     _flag("beat_vesper"), [("Prism Orb", 3), ("$", 4000)]),
    ("champion", "Legend of Aldermere", "Beat Rook one last time at Skyreach Summit.", "Story", 3,
     _flag("beat_rook6"), [("$", 10000), ("Growth Tonic", 1)]),

    # ---- Explorer ----
    ("explore5", "Wanderer", "Visit 5 different areas.", "Explorer", 1,
     lambda st: (_outdoor_visited(st), 5), [("Calm Spray", 2)]),
    ("explore10", "Pathfinder", "Visit 10 different areas.", "Explorer", 2,
     lambda st: (_outdoor_visited(st), 10), [("Great Orb", 5), ("Super Potion", 2)]),
    ("explore16", "Cartographer", "Visit all 16 areas of Aldermere.", "Explorer", 3,
     lambda st: (_outdoor_visited(st), 16), [("Ultra Orb", 5), ("$", 3000)]),
    ("houses15", "Door to Door", "Step inside 15 different buildings.", "Explorer", 1,
     lambda st: (len([k for k in st.visited if k.startswith("in:")]), 15), [("Super Potion", 3)]),
    ("houses40", "Know Every Door", "Step inside 40 different buildings.", "Explorer", 2,
     lambda st: (len([k for k in st.visited if k.startswith("in:")]), 40), [("Growth Tonic", 1), ("Ether", 2)]),
    ("gifts10", "Good Neighbour", "Receive 10 gifts from the people of Aldermere.", "Explorer", 2,
     lambda st: (_gifts(st), 10), [("Hyper Potion", 3), ("Revive", 1)]),
    ("steps", "Long Walk", "Walk 10,000 steps.", "Explorer", 2,
     _stat("steps", 10000), [("Ultra Orb", 2), ("Calm Spray", 2)]),
    ("fly", "Sky High", "Fly somewhere with the Skyglider.", "Explorer", 1,
     _stat("flights", 1), [("$", 1000)]),

    # ---- Collector ----
    ("catch1", "Gotcha!", "Catch a wild Wildling.", "Collector", 1,
     _stat("catches", 1), [("Bond Orb", 5)]),
    ("dex10", "Budding Collector", "Catch 10 different kinds of Wildlings.", "Collector", 1,
     lambda st: (len(st.caught), 10), [("Great Orb", 5)]),
    ("dex30", "Seasoned Collector", "Catch 30 different kinds of Wildlings.", "Collector", 2,
     lambda st: (len(st.caught), 30), [("Ultra Orb", 3), ("Swift Orb", 2)]),
    ("dex60", "Wildling Expert", "Catch 60 different kinds of Wildlings.", "Collector", 2,
     lambda st: (len(st.caught), 60), [("Prism Orb", 3), ("Growth Tonic", 1)]),
    ("dex100", "Living Encyclopedia", "Catch 100 different kinds of Wildlings.", "Collector", 3,
     lambda st: (len(st.caught), 100), [("Growth Tonic", 3), ("$", 8000)]),
    ("types", "Rainbow Collection", "Catch Wildlings of all 17 types.", "Collector", 3,
     lambda st: (_types_caught(st), 17), [("Sun Crystal", 1), ("Moon Crystal", 1), ("Dusk Crystal", 1)]),
    ("evolve1", "Growing Up", "Evolve a Wildling.", "Collector", 1,
     _stat("evolved", 1), [("Super Potion", 3)]),
    ("evolve15", "Evolution Expert", "Evolve Wildlings 15 times.", "Collector", 2,
     _stat("evolved", 15), [("Growth Tonic", 1), ("Leaf Crystal", 1)]),
    ("legend1", "Myth Made Real", "Catch a legendary Wildling.", "Collector", 3,
     lambda st: (len([s for s in LEGENDS if s in st.caught]), 1), [("Ultra Orb", 5)]),
    ("legend3", "Keeper of Legends", "Catch Aetherion, Solarion and Noctyra.", "Collector", 3,
     lambda st: (len([s for s in LEGENDS if s in st.caught]), 3), [("$", 20000)]),
    ("box30", "Full House", "Keep 30 Wildlings in the Storage Box.", "Collector", 2,
     lambda st: (len(st.box), 30), [("$", 3000)]),
    ("lv50", "Powerhouse", "Raise a Wildling to level 50.", "Collector", 2,
     lambda st: (_best_level(st), 50), [("Hyper Potion", 5)]),
    ("lv70", "Unstoppable", "Raise a Wildling to level 70.", "Collector", 3,
     lambda st: (_best_level(st), 70), [("Revive", 5)]),

    # ---- Battle ----
    ("wins10", "Rising Trainer", "Win 10 trainer battles.", "Battle", 1,
     _stat("trainer_wins", 10), [("$", 1500)]),
    ("wins50", "Battle Veteran", "Win 50 trainer battles.", "Battle", 2,
     _stat("trainer_wins", 50), [("$", 6000), ("Ether", 3)]),
    ("wardens", "Warden Slayer", "Defeat all eight Wardens.", "Battle", 3,
     lambda st: (_wardens(st), 8), [("Prism Orb", 5)]),
    ("ko100", "Hundred Knockouts", "Defeat 100 Wildlings in battle.", "Battle", 2,
     _stat("knockouts", 100), [("Ether", 3), ("Hyper Potion", 2)]),
    ("super50", "Type Tactician", "Land 50 super-effective hits.", "Battle", 2,
     _stat("super_hits", 50), [("Revive", 2), ("Great Orb", 5)]),
    ("crit10", "Lucky Strikes", "Land 10 critical hits.", "Battle", 1,
     _stat("crits", 10), [("Swift Orb", 3)]),
    ("flawless10", "Clean Sweep", "Win 10 trainer battles without any of your Wildlings fainting.", "Battle", 2,
     _stat("flawless", 10), [("Revive", 3)]),

    # ---- World: time, weather and town life ----
    ("weather", "Storm Chaser", "Battle in all seven kinds of weather.", "World", 3,
     lambda st: (len([w for w in WEATHER_KINDS if st.stat("wx_" + w)]), 7), [("Ultra Orb", 3), ("Calm Spray", 3)]),
    ("nightcatch", "Moonlight Catch", "Catch a Wildling at night.", "World", 1,
     _stat("catch_night", 1), [("Moonlit Orb", 2)]),
    ("raincatch", "Singing in the Rain", "Catch a Wildling in rain or a thunderstorm.", "World", 1,
     lambda st: (st.stat("catch_wx_rain") + st.stat("catch_wx_storm"), 1), [("Swift Orb", 2)]),
    ("nightowl", "Night Owl", "Walk 1,000 steps at night.", "World", 2,
     _stat("night_steps", 1000), [("Moonlit Orb", 3), ("Dusk Crystal", 1)]),
    ("haven20", "Regular Guest", "Rest at a Haven 20 times.", "World", 1,
     _stat("heals", 20), [("Full Heal", 5)]),
    ("shopper", "Loyal Customer", "Buy 50 items at Marts.", "World", 2,
     _stat("bought", 50), [("$", 2500)]),
    ("rich", "Nest Egg", "Have 20,000 coins at once.", "World", 2,
     lambda st: (st.money, 20000), [("Prism Orb", 2), ("Ultra Orb", 2)]),
]

# Story goals that would spoil a surprise stay "???" until the player gets close.
SECRET = {
    "nyx": lambda st: "mirewood_marsh" in st.visited,
    "corvin": lambda st: "ironridge_city" in st.visited,
    "tower": lambda st: "aurora_city" in st.visited,
    "vesper": lambda st: "beat_vesper1" in st.flags,
    "champion": lambda st: "beat_vesper" in st.flags,
    "legend3": lambda st: any(s in st.caught for s in LEGENDS),
}


def revealed(a, st):
    return a["id"] in st.achievements or a["id"] not in SECRET or SECRET[a["id"]](st)


ACHIEVEMENTS = [{"id": a[0], "name": a[1], "desc": a[2], "cat": a[3], "tier": a[4], "prog": a[5], "reward": a[6]}
                for a in A]
BY_ID = {a["id"]: a for a in ACHIEVEMENTS}


def progress(a, st):
    cur, goal = a["prog"](st)
    return min(cur, goal), goal


def reward_text(a):
    parts = []
    for item, n in a["reward"]:
        parts.append("%d coins" % n if item == "$" else ("%s x%d" % (item, n) if n > 1 else item))
    return ", ".join(parts)


def check(st):
    """Unlock every achievement whose goal is met; give its reward. Returns the new ones."""
    new = []
    for a in ACHIEVEMENTS:
        if a["id"] in st.achievements:
            continue
        cur, goal = a["prog"](st)
        if cur >= goal:
            st.achievements.add(a["id"])
            for item, n in a["reward"]:
                if item == "$":
                    st.money += n
                else:
                    st.add_item(item, n)
            new.append(a)
    return new
