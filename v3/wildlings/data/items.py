"""Everything that fits in a bag. The name is the key; `cat` is the page of the bag it is on."""
from .types import TYPES

CATS = ("Orbs", "Care", "Held", "Growth", "Food", "Materials", "Sheets", "Treasure", "Key")
ITEMS = {}


def _i(cat, name, kind, price, desc, **kw):
    ITEMS[name] = dict(cat=cat, kind=kind, price=price, desc=desc, **kw)


# ---------------------------------------------------------------- orbs: glass, with a golden clasp
_i("Orbs", "Bond Orb", "orb", 200, "A glass orb with a golden clasp. A quiet place for a Wildling that wants to come along.", mult=1.0, color=(60, 200, 190))
_i("Orbs", "Glow Orb", "orb", 600, "Warm light inside makes shy Wildlings curious. Works better than a Bond Orb.", mult=1.5, color=(250, 170, 70))
_i("Orbs", "Star Orb", "orb", 1200, "A tiny night sky under glass. For Wildlings that are hard to win over.", mult=2.2, color=(70, 80, 180))
_i("Orbs", "Swift Orb", "orb", 1000, "Works wonders when it is the very first thing you do.", mult=1.0, special="swift", color=(250, 220, 90))
_i("Orbs", "Moonlit Orb", "orb", 1000, "Shines at dusk, at night and deep in caves.", mult=1.0, special="moon", color=(130, 110, 210))
_i("Orbs", "Prism Orb", "orb", 1000, "Best for species you have never befriended before.", mult=1.0, special="prism", color=(240, 130, 200))
_i("Orbs", "Tide Orb", "orb", 1000, "Smells of the sea. Best for Water Wildlings and for whatever bites on your line.", mult=1.0, special="tide", color=(70, 150, 240))
_i("Orbs", "Lullaby Orb", "orb", 1000, "Hums softly. A sleeping Wildling will hardly notice it.", mult=1.0, special="sleep", color=(180, 190, 240))
_i("Orbs", "Patience Orb", "orb", 1000, "Works better with every turn that passes.", mult=1.0, special="patience", color=(150, 170, 120))
_i("Orbs", "Homely Orb", "orb", 800, "Lined with soft felt. Whoever moves in likes you at once and is healed.", mult=1.0, special="home", color=(236, 120, 110))
_i("Orbs", "Aria Orb", "orb", 0, "It sings one perfect note. No Wildling has ever said no to it.", mult=255.0, color=(255, 236, 150))

# ---------------------------------------------------------------- care
_i("Care", "Honey Drop", "heal", 250, "Heals 30 HP.", amount=30)
_i("Care", "Honeycomb", "heal", 650, "Heals 80 HP.", amount=80)
_i("Care", "Royal Honey", "heal", 1300, "Heals 200 HP.", amount=200)
_i("Care", "Sunpetal Tea", "cure", 400, "Cures every ailment.")
_i("Care", "Waking Bell", "revive", 1500, "Its ring wakes a Wildling that has fainted, with half of its HP.", amount=0.5)
_i("Care", "Dawn Bell", "revive", 4000, "Wakes a Wildling that has fainted, fresh as the morning.", amount=1.0)
_i("Care", "Breath Mint", "pp", 900, "Gives every move of a Wildling 10 breaths back.", amount=10)
_i("Care", "Courage Candy", "boost", 450, "In battle: raises Attack and Magic.", stat={"atk": 1, "mag": 1})
_i("Care", "Stone Cookie", "boost", 450, "In battle: raises Defense and Will. Mind your teeth.", stat={"def": 1, "res": 1})
_i("Care", "Wind Candy", "boost", 450, "In battle: raises Speed twice.", stat={"spd": 2})
_i("Care", "Tuning Tonic", "harmony", 800, "In battle: fills two notes of the Harmony gauge.", amount=2)
_i("Care", "Calm Spray", "spray", 500, "Wild Wildlings take no notice of you for three minutes.", minutes=180)
_i("Care", "Sweet Incense", "incense", 900, "For three minutes, more Wildlings come out, and rarer ones too.", minutes=180)

# ---------------------------------------------------------------- held things
_CHARM = {
    "NORMAL": "Plain", "FIRE": "Ember", "WATER": "Tide", "GRASS": "Leaf", "VOLT": "Spark", "STONE": "Pebble", "EARTH": "Dune", "GALE": "Feather",
    "FROST": "Snow", "BUG": "Beetle", "TOXIC": "Thistle", "BRAWL": "Knuckle", "METAL": "Iron", "SHADE": "Dusk", "MYSTIC": "Prism", "SPIRIT": "Ghost",
    "DRAKE": "Scale",
}
for _t in TYPES:
    _i("Held", _CHARM[_t] + " Charm", "held", 2200, "Makes %s moves a seventh stronger." % _t.capitalize(), power={_t: 1.15}, type=_t)
_i("Held", "Honey Pin", "held", 3000, "Sweet and sticky. Heals its holder a little every turn.", regen=0.0625)
_i("Held", "Grit Band", "held", 3000, "Sometimes its holder simply refuses to fall.", grit=15)
_i("Held", "Feather Anklet", "held", 2500, "Raises Speed by a tenth.", stat={"spd": 1.1})
_i("Held", "Iron Plate", "held", 2500, "Raises Defense by an eighth.", stat={"def": 1.125})
_i("Held", "Moon Bead", "held", 2500, "Raises Will by an eighth.", stat={"res": 1.125})
_i("Held", "Frost Fang", "held", 2500, "Raises Attack by a tenth.", stat={"atk": 1.1})
_i("Held", "Leaf Brooch", "held", 2500, "Raises Magic by a tenth.", stat={"mag": 1.1})
_i("Held", "Tuning Fork", "held", 3500, "Duo combos of its holder are a fifth stronger.", combo=1.2)
_i("Held", "Echo Bell", "held", 3500, "Its holder heals from a part of the damage it deals.", drain=0.1)
_i("Held", "Lucky Clover", "held", 2800, "Critical hits happen twice as often.", crit=2.0)
_i("Held", "Quiet Bell", "held", 2000, "Cures its holder's first ailment in a battle.", cure_once=True)
_i("Held", "Berry Pouch", "held", 1800, "Heals a third of its holder's HP once when it gets low.", snack=0.33)
_i("Held", "Glass Heart", "held", 4000, "A quarter stronger, but every attack costs its holder a little HP.", glass=1.25)
_i("Held", "Ember Heart", "held", 4500, "Its holder's critical hits do even more damage.", critdmg=1.3, crit=1.3)
_i("Held", "Big Drum", "held", 3500, "Its holder's Crescendo is a fifth stronger.", crescendo=1.2)
_i("Held", "Rain Cape", "held", 2400, "Weather cannot hurt its holder and does not weaken its moves.", cape=True)
_i("Held", "Study Beads", "held", 2600, "Its holder gains a third more experience.", xp=1.33)
_i("Held", "Friend Ribbon", "held", 2000, "Friendship grows twice as fast.", bond=2.0)
_i("Held", "Gold Bell", "held", 3000, "Half again as many coins after a battle its holder fought in.", coins=1.5)
_i("Held", "Stay Stone", "held", 800, "Its holder does not evolve.", stay=True)

# ---------------------------------------------------------------- growth
_CR = {
    "Ember Crystal": ((250, 110, 50), "A crystal with a flame inside."), "Tide Crystal": ((70, 150, 240), "It always feels cool and damp, like a pebble from the sea."),
    "Leaf Crystal": ((90, 200, 90), "A green crystal with a tiny leaf inside."), "Spark Crystal": ((250, 220, 60), "It crackles quietly. Your hair stands up when you hold it."),
    "Frost Crystal": ((170, 230, 255), "Ice that never melts, not even in the desert."), "Moon Crystal": ((214, 214, 250), "It glows at night like a little piece of the moon."),
    "Sun Crystal": ((255, 180, 60), "It stays warm even in the dark."), "Dusk Crystal": ((120, 70, 160), "A dark crystal that seems to swallow light."),
}
for _n, (_c, _d) in _CR.items():
    _i("Growth", _n, "crystal", 2500, _d + " Some Wildlings evolve when they touch it.", color=_c)
_i("Growth", "Star Syrup", "level", 4000, "Raises a Wildling's level by one.")
_i("Growth", "Bond Treat", "bond", 600, "A home-made treat. Your Wildling will not forget it.", amount=18)
_i("Growth", "Blank Score", "respec", 1500, "Clears all talents of a Wildling so you can choose them again.")
_i("Growth", "Voice Drops", "ability", 3000, "Changes a Wildling's ability to another one its species can have.")
_i("Growth", "Shining Star", "potential", 0, "Raises a Wildling's potential in every stat.", amount=4)
_i("Growth", "Mood Tea", "mood", 2500, "A new blend, a new personality. You never know which.")

# ---------------------------------------------------------------- food: ingredients and dishes
for _n, _p, _t, _d in (
        ("Pepperroot", 60, "spicy", "Hot enough to make a Snowpuff sweat."), ("Sunmelon", 80, "sweet", "Round, yellow and full of sunshine."),
        ("Blushberry", 50, "sour", "Bite into one and you will see where the name comes from."), ("Bitter Nut", 50, "bitter", "An honest nut."),
        ("Wheat", 30, "mild", "Grown on the fields of Meadowsong."), ("Moonplum", 120, "sweet", "Ripens only at night."),
        ("Sourleaf", 40, "sour", "Good in salads, funny in tea."), ("River Herb", 40, "bitter", "Grows where the water is clear."),
        ("Mushroom", 60, "mild", "This one is safe. Probably."), ("Sea Salt", 40, "mild", "From the pans of Siren Strand."),
        ("Kelp", 40, "bitter", "The sea's own salad."), ("Pumpkin", 90, "sweet", "The pride of Rondo Ridge in autumn."),
        ("Snow Radish", 70, "spicy", "Crunchy, white and a little rude."), ("Desert Date", 90, "sweet", "Sticky fingers guaranteed."),
        ("Wild Honey", 110, "sweet", "The bees of Murmurwood are proud of it.")):
    _i("Food", _n, "ingredient", _p, _d, taste=_t)
for _n, _t, _d, _kw in (
        ("Traveller's Porridge", "mild", "Heals the whole team by 50 HP.", dict(team_heal=50)),
        ("Basil's Ferry Soup", "spicy", "The whole team is healed and free of ailments.", dict(team_heal=999, cure=True)),
        ("Pepper Stew", "spicy", "Attack and Magic are a tenth stronger for ten minutes.", dict(buff="power", minutes=600)),
        ("Bitter Nut Bread", "bitter", "Defense and Will are a tenth stronger for ten minutes.", dict(buff="guard", minutes=600)),
        ("Sourleaf Salad", "sour", "Speed is a tenth higher for ten minutes.", dict(buff="speed", minutes=600)),
        ("Sunmelon Tart", "sweet", "The whole team grows fonder of you.", dict(team_bond=10)),
        ("Moonplum Pudding", "sweet", "Rare Wildlings show up three times as often for ten minutes.", dict(buff="rare", minutes=600)),
        ("Mushroom Skewers", "mild", "The team learns a quarter faster for ten minutes.", dict(buff="xp", minutes=600)),
        ("Honey Cake", "sweet", "Wildlings are easier to befriend for ten minutes.", dict(buff="catch", minutes=600)),
        ("Kelp Rolls", "bitter", "Fish bite twice as often for ten minutes.", dict(buff="fish", minutes=600)),
        ("Pumpkin Pancakes", "sweet", "Heals the whole team by 120 HP.", dict(team_heal=120)),
        ("Radish Broth", "spicy", "Ailments miss your team half the time for ten minutes.", dict(buff="health", minutes=600)),
        ("Date Balls", "sweet", "Coins from battles rise by half for ten minutes.", dict(buff="coins", minutes=600)),
        ("Harvest Pie", "mild", "Eggs hatch twice as fast for ten minutes.", dict(buff="egg", minutes=600)),
        ("Festival Dumplings", "mild", "Starts every battle with two Harmony notes for ten minutes.", dict(buff="harmony", minutes=600)),
        ("Grand Picnic", "sweet", "Full HP, full breath, happy faces. For very special days.", dict(team_heal=999, cure=True, pp=True, team_bond=15))):
    _i("Food", _n, "dish", 400, _d, taste=_t, **_kw)

# ---------------------------------------------------------------- materials
for _n, _p, _d in (
        ("Driftwood", 40, "Smooth and light. The sea has already sanded it."), ("Smooth Stone", 40, "Fits exactly into a hand."),
        ("Soft Fluff", 60, "Shed fur, warm and dusty."), ("Bright Feather", 70, "It still wants to fly."), ("Iron Scrap", 80, "Tolland's smiths pay for it."),
        ("Sea Glass", 80, "Old bottles, finished by the waves."), ("Amber", 140, "Sunlight that forgot to go home."), ("Silk Thread", 90, "Stronger than it looks."),
        ("Crystal Splinter", 160, "It rings when you flick it."), ("Glow Moss", 90, "Bright enough to read by."), ("Seashell", 50, "Put it to your ear."),
        ("Volcano Ash", 70, "Finest grey powder. Good for glazes."), ("Old Gear", 110, "It must have belonged to something important."),
        ("Gold Thread", 260, "Spun in Cadenza for stage curtains."), ("Star Sand", 240, "Every grain has five points.")):
    _i("Materials", _n, "material", _p, _d)

# ---------------------------------------------------------------- music sheets teach a move for good
SHEETS = ("Quake", "Rockfall", "Scorching Wind", "Great Wave", "Thunderclap", "Frost Beam", "Solar Burst", "Moon Ray", "Void Pulse", "Haunt", "Hammer Fist",
          "Air Blade", "Iron Bash", "Venom Lance", "Drake Claw", "Healing Song", "Cheer On", "Stand Guard", "Duet", "Discord", "Swift Dash", "Fair Wind",
          "Raincall", "Solar Call", "Snowcall", "Dust Storm")
for _n in SHEETS:
    _i("Sheets", "Sheet: " + _n, "sheet", 3000, "Teaches %s to a Wildling that can learn it. Can be read again and again." % _n, move=_n)

# ---------------------------------------------------------------- treasure
for _n, _p, _d in (
        ("Old Coin", 600, "Two hundred years old. It shows a lyre."), ("Pearl", 900, "A small, perfect pearl."), ("Tide Pearl", 3000, "The sea itself seems to turn inside it."),
        ("Gold Lump", 2400, "Heavy for its size."), ("Dune Idol", 3600, "A little clay singer with an open mouth."), ("Silver Spoon", 800, "Engraved: Property of the Andantino."),
        ("Sun Disc", 4200, "A golden disc from the old concert hall."), ("Message in a Bottle", 100, "The ink has run. One word is left: LISTEN."),
        ("Blue Rose", 1500, "Someone left it behind on purpose.")):
    _i("Treasure", _n, "treasure", _p, _d)
_i("Treasure", "Treasure Map", "tmap", 0, "Half a sketch and a red cross. Open it to see where to dig.")
_i("Treasure", "Song Shard", "shard", 0, "A splinter of the old Song. Old Cantor's keeper would love to have it.")

# ---------------------------------------------------------------- key things
for _n, _d in (
        ("Lirien Map", "Drawn by the Quills, with room for everything you will find. Open it at any time."),
        ("Music Box", "Grandma Alda's box. It plays four notes and stops, as if it were waiting for the fifth."),
        ("Whistle", "Calls the companion of your choice, wherever you are."), ("Lantern", "Lights up dark places and shows what is hidden in them."),
        ("Skiff", "A small sailing boat. Step into the water from any beach or jetty to use it."),
        ("Fishing Rod", "Face the water and use it. Patience is included."), ("Swift Boots", "You run a third faster."),
        ("Cooking Pot", "Cook at any campfire or stove."), ("Camera", "Take pictures of wild Wildlings. Someone might want to see them."),
        ("Chrono Charm", "A clockmaker's masterpiece. It can turn morning into evening."), ("Season Harp", "Four strings, four seasons. Played at the right place, the year follows."),
        ("Shovel", "For treasure maps, and for soil that has something to hide."), ("Toolbox", "Build and repair things at any workbench."),
        ("Quiet House Key", "A cold little key without a label."), ("Museum Ticket", "Admits two."), ("Gala Invitation", "Gold print on black paper."),
        ("Rail Pass", "Free rides on the carts of Rondo Mine."), ("Glider", "Folds out in a second. Take off from the map to any town you know."),
        ("Calling Card", "\"Stolen time, borrowed treasure. - Rubato\"")):
    _i("Key", _n, "key", 0, _d)

ORDER = {n: i for i, n in enumerate(ITEMS)}
CATCH_ORBS = [n for n, d in ITEMS.items() if d["kind"] == "orb"]
CHARM_OF = {d["type"]: n for n, d in ITEMS.items() if d["kind"] == "held" and "type" in d}

# ---------------------------------------------------------------- shops: stock grows with the Chimes you have earned
BASIC = [(0, "Bond Orb"), (0, "Honey Drop"), (0, "Sunpetal Tea"), (1, "Glow Orb"), (1, "Honeycomb"), (1, "Waking Bell"), (2, "Calm Spray"), (2, "Breath Mint"),
         (2, "Sweet Incense"), (4, "Star Orb"), (4, "Royal Honey"), (5, "Tuning Tonic"), (6, "Dawn Bell"), (6, "Star Syrup")]
SPECIAL = {
    "prelude": ["Homely Orb", "Wheat", "Blushberry", "Friend Ribbon"], "ariamere": ["Tide Orb", "Tide Crystal", "Tide Charm", "Moon Bead", "Sheet: Fair Wind", "River Herb", "Kelp"],
    "meadowsong": ["Leaf Crystal", "Leaf Charm", "Honey Pin", "Bond Treat", "Wheat", "Sunmelon", "Pepperroot", "Sheet: Cheer On"],
    "chorus": ["Swift Orb", "Prism Orb", "Spark Crystal", "Spark Charm", "Tuning Fork", "Courage Candy", "Stone Cookie", "Wind Candy", "Study Beads", "Sheet: Duet",
               "Sheet: Thunderclap", "Sea Salt"],
    "embersong": ["Ember Crystal", "Ember Charm", "Patience Orb", "Glass Heart", "Sheet: Scorching Wind", "Mood Tea", "Pepperroot"],
    "rondo": ["Iron Plate", "Iron Charm", "Pebble Charm", "Heavy Bones", "Sheet: Rockfall", "Old Gear", "Pumpkin", "Blank Score", "Big Drum"],
    "canticle": ["Sun Crystal", "Dune Charm", "Dusk Crystal", "Rain Cape", "Sheet: Quake", "Desert Date", "Stay Stone"],
    "cadenza": ["Frost Crystal", "Moon Crystal", "Moonlit Orb", "Lullaby Orb", "Snow Charm", "Prism Charm", "Lucky Clover", "Echo Bell", "Voice Drops", "Snow Radish",
                "Gold Thread", "Sheet: Frost Beam"],
}
SPECIAL["rondo"].remove("Heavy Bones")


def stock(place, chimes):
    out = [n for need, n in BASIC if chimes >= need]
    return out + [n for n in SPECIAL.get(place, []) if n not in out]


def sell_price(name):
    d = ITEMS[name]
    return d["price"] if d["kind"] == "treasure" else d["price"] // 2
