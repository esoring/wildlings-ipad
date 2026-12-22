"""What makes one Wildling different from the next: abilities, talents, personalities, marks and growth."""

STATS = ("hp", "atk", "def", "mag", "res", "spd")
STAT_NAMES = {"hp": "HP", "atk": "Attack", "def": "Defense", "mag": "Magic", "res": "Will", "spd": "Speed"}
STAT_SHORT = {"hp": "HP", "atk": "ATK", "def": "DEF", "mag": "MAG", "res": "WIL", "spd": "SPD"}

# ---------------------------------------------------------------- abilities
# Every key is a rule the battle knows (see battle/core.py):
#   low TYPE        that type is half again as strong below a third of the HP
#   power {TYPE: x} / taken {TYPE: x}    damage dealt / taken; taken "phys" and "spec" work too
#   absorb TYPE     heals instead of being hurt            immune (status, ...)       nocrit
#   enter_foe / enter_self {stat: n}, summon weather       when it comes in
#   touched (status, chance)  when touched                 regen x        heals every turn
#   weather_spd {w: x}, weather_heal {w: x}, weather_def {w: x}
#   sturdy  cannot fall in one hit from full HP            full_guard x   less damage at full HP
#   after_ko {stat: n}, hit_boost {stat: n} when hit       luck x         side effects of its moves
#   aura x  partner's damage                               shield x       partner takes less
#   combo x duo combos                                     note n         Harmony notes on entering
#   crit x, acc x, slow_last x (moves last, hits harder)   mirror  hands ailments back      cure chance per turn
#   drain x heals from damage dealt                        thick (halves chosen types)      field: works on the road
ABILITIES = {
    "Last Ember": dict(desc="Fire moves grow by half when HP runs low.", low="FIRE"),
    "High Tide": dict(desc="Water moves grow by half when HP runs low.", low="WATER"),
    "Wild Roots": dict(desc="Grass moves grow by half when HP runs low.", low="GRASS"),
    "Overcharge": dict(desc="Volt moves grow by half when HP runs low.", low="VOLT"),
    "Swarm Heart": dict(desc="Bug moves grow by half when HP runs low.", low="BUG"),
    "Deep Frost": dict(desc="Frost moves grow by half when HP runs low.", low="FROST"),
    "Dragon Blood": dict(desc="Drake moves grow by half when HP runs low.", low="DRAKE"),
    "Warm Coat": dict(desc="Takes only half damage from Frost and Fire moves.", taken={"FROST": 0.5, "FIRE": 0.5}),
    "Sun Dancer": dict(desc="Half again as fast in sunshine.", weather_spd={"sunny": 1.5}),
    "Rain Dancer": dict(desc="Half again as fast in rain and storms.", weather_spd={"rain": 1.5, "storm": 1.5}),
    "Snow Dancer": dict(desc="Half again as fast in falling snow.", weather_spd={"snow": 1.5}),
    "Sand Dancer": dict(desc="Half again as fast in a sandstorm. The sand does not hurt it.", weather_spd={"sand": 1.5}),
    "Mist Walker": dict(desc="Takes a quarter less damage in fog and moves faster in it.", weather_spd={"fog": 1.3}, weather_def={"fog": 0.75}),
    "Rain Drinker": dict(desc="Heals a little every turn while it rains.", weather_heal={"rain": 0.08, "storm": 0.08}),
    "Sunbather": dict(desc="Heals a little every turn in sunshine.", weather_heal={"sunny": 0.08}),
    "Spring Source": dict(desc="Water moves heal it instead of hurting it.", absorb="WATER"),
    "Lightning Rod": dict(desc="Volt moves heal it instead of hurting it.", absorb="VOLT"),
    "Leaf Eater": dict(desc="Grass moves heal it instead of hurting it.", absorb="GRASS"),
    "Fire Eater": dict(desc="Fire moves heal it instead of hurting it.", absorb="FIRE"),
    "Hot Skin": dict(desc="Whoever touches it may be burned.", touched=("burn", 30)),
    "Prickly": dict(desc="Whoever touches it loses a little HP.", thorns=0.1),
    "Tingling Fur": dict(desc="Whoever touches it may be paralysed.", touched=("para", 30)),
    "Venom Skin": dict(desc="Whoever touches it may be poisoned.", touched=("poison", 30)),
    "Sleepy Dust": dict(desc="Whoever touches it may fall asleep.", touched=("sleep", 15)),
    "Tail Puff": dict(desc="Puffs itself up when it comes in. Lowers the foes' Attack.", enter_foe={"atk": -1}),
    "Eerie Eyes": dict(desc="Its look lowers the foes' Magic when it comes in.", enter_foe={"mag": -1}),
    "Head Start": dict(desc="Its Speed rises when it comes in.", enter_self={"spd": 1}),
    "Hard Shell": dict(desc="Critical hits cannot get through its shell.", nocrit=True, taken={"phys": 0.92}),
    "Rock Solid": dict(desc="Cannot be knocked out by a single hit at full HP.", sturdy=True),
    "Round Body": dict(desc="Takes a third less damage while its HP is full.", full_guard=0.67),
    "Heavy Bones": dict(desc="Its Attack rises when it is hit.", hit_boost={"atk": 1}, hit_chance=50),
    "Soft Wool": dict(desc="Physical hits hurt a fifth less.", taken={"phys": 0.8}),
    "Clear Mind": dict(desc="Special hits hurt a fifth less.", taken={"spec": 0.8}),
    "Sound Sleeper": dict(desc="Heals twice as fast asleep and never stays asleep for long.", sleeper=True, immune=("para",)),
    "Free Spirit": dict(desc="Cannot be put to sleep or paralysed.", immune=("sleep", "para")),
    "Pure Water": dict(desc="Cannot be burned or poisoned.", immune=("burn", "poison")),
    "Shaggy Fur": dict(desc="Cannot be chilled or burned.", immune=("chill", "burn")),
    "Self Healer": dict(desc="Often shakes off an ailment at the end of a turn.", cure=35),
    "Echo Mirror": dict(desc="Hands every ailment back to the one who caused it.", mirror=True),
    "Quick Recovery": dict(desc="Heals a little every turn.", regen=0.05),
    "Keen Eye": dict(desc="Its moves are much more accurate.", acc=1.25),
    "Sharp Claws": dict(desc="Lands critical hits twice as often.", crit=2.0),
    "Lucky Star": dict(desc="Side effects of its moves happen twice as often.", luck=2.0),
    "Winner's Smile": dict(desc="Its best stat rises when a foe falls.", after_ko=True),
    "Lead Voice": dict(desc="Starts with a note on the Harmony gauge.", note=1),
    "Second Voice": dict(desc="Its partner's moves are a sixth stronger.", aura=1.17),
    "Big Sister": dict(desc="Its partner takes a fifth less damage.", shield=0.8),
    "Perfect Pitch": dict(desc="Duo combos it finishes are a quarter stronger.", combo=1.25),
    "Life Sipper": dict(desc="Heals from a part of the damage it deals.", drain=0.12),
    "Steady Beat": dict(desc="Moves last, but its moves hit a quarter harder.", slow_last=1.25),
    "Sky Caller": dict(desc="Brings rain when it comes in.", summon="rain"),
    "Sun Caller": dict(desc="Brings sunshine when it comes in.", summon="sunny"),
    "Snow Caller": dict(desc="Brings snow when it comes in.", summon="snow"),
    "Sand Caller": dict(desc="Brings a sandstorm when it comes in.", summon="sand"),
    "Mist Caller": dict(desc="Brings fog when it comes in.", summon="fog"),
    "Treasure Nose": dict(desc="Finds hidden things on the road more often.", field="nose", crit=1.3),
    "Night Owl": dict(desc="A fifth stronger at dusk and at night.", night=1.2),
    "Early Bird": dict(desc="A fifth stronger at dawn and by day.", dawn=1.2),
    # the great ones
    "Season's Voice": dict(desc="Its own season answers: its types are a fifth stronger, and it heals a little every turn.", stab=1.2, regen=0.04),
    "First Song": dict(desc="Starts with two Harmony notes, and its partner is stronger.", note=2, aura=1.15),
    "Swallowed Song": dict(desc="Half the damage of special moves disappears without a sound.", taken={"spec": 0.5}),
    "Sun and Moon": dict(desc="Stronger at every hour of the day.", night=1.15, dawn=1.15),
}

_BY_TYPE = {          # abilities a type can bring along, commonest first
    "NORMAL": ("Soft Wool", "Free Spirit", "Second Voice", "Treasure Nose", "Winner's Smile"), "FIRE": ("Last Ember", "Hot Skin", "Sun Dancer", "Fire Eater"),
    "WATER": ("High Tide", "Rain Dancer", "Spring Source", "Pure Water", "Rain Drinker"), "GRASS": ("Wild Roots", "Sunbather", "Prickly", "Leaf Eater"),
    "VOLT": ("Overcharge", "Tingling Fur", "Lightning Rod", "Head Start"), "STONE": ("Rock Solid", "Hard Shell", "Heavy Bones", "Steady Beat"),
    "EARTH": ("Sand Dancer", "Heavy Bones", "Big Sister", "Rock Solid"), "GALE": ("Keen Eye", "Head Start", "Early Bird", "Free Spirit"),
    "FROST": ("Deep Frost", "Snow Dancer", "Shaggy Fur", "Snow Caller"), "BUG": ("Swarm Heart", "Hard Shell", "Lucky Star", "Quick Recovery"),
    "TOXIC": ("Venom Skin", "Sleepy Dust", "Self Healer", "Lucky Star"), "BRAWL": ("Winner's Smile", "Sharp Claws", "Tail Puff", "Heavy Bones"),
    "METAL": ("Hard Shell", "Round Body", "Steady Beat", "Clear Mind"), "SHADE": ("Night Owl", "Eerie Eyes", "Sharp Claws", "Life Sipper"),
    "MYSTIC": ("Clear Mind", "Echo Mirror", "Perfect Pitch", "Lead Voice"), "SPIRIT": ("Mist Walker", "Eerie Eyes", "Life Sipper", "Echo Mirror"),
    "DRAKE": ("Dragon Blood", "Tail Puff", "Sharp Claws", "Warm Coat"),
}
_OWN = {              # species with abilities of their own
    "Vernalope": ("Season's Voice",), "Solstallion": ("Season's Voice",), "Equinoxen": ("Season's Voice",), "Boreowl": ("Season's Voice",),
    "Nullaby": ("Swallowed Song",), "Lyrawyn": ("First Song",), "Aetherion": ("Sun and Moon",), "Solarion": ("Sun Caller",), "Noctyra": ("Night Owl",),
    "Umbravex": ("Eerie Eyes",), "Trillet": ("Lead Voice", "Perfect Pitch"), "Maestrill": ("Lead Voice", "Perfect Pitch", "Second Voice"),
    "Carillune": ("Second Voice", "Lead Voice"), "Chimlet": ("Second Voice", "Lead Voice"), "Magpix": ("Treasure Nose", "Night Owl"),
    "Rascoon": ("Treasure Nose", "Night Owl"), "Rummagoon": ("Treasure Nose", "Night Owl"), "Nibbit": ("Treasure Nose", "Head Start"),
    "Hoardle": ("Treasure Nose", "Round Body"), "Walrumble": ("Soft Wool", "Shaggy Fur"), "Snowpuff": ("Soft Wool", "Shaggy Fur"),
    "Blizzbear": ("Shaggy Fur", "Big Sister"), "Hootle": ("Night Owl", "Keen Eye"), "Mystrix": ("Night Owl", "Clear Mind"),
    "Puffume": ("Sleepy Dust", "Mist Caller"), "Smogre": ("Sleepy Dust", "Mist Caller"), "Sandrake": ("Sand Dancer", "Dragon Blood", "Sand Caller"),
    "Dunewyrm": ("Sand Caller", "Dragon Blood"), "Croakle": ("Rain Dancer", "Sky Caller"), "Bogbellow": ("Rain Dancer", "Sky Caller"),
    "Fluffin": ("Soft Wool", "Head Start"), "Pupseal": ("Round Body", "Pure Water"), "Aurorfox": ("Snow Caller", "Clear Mind"),
    "Whiskit": ("Sound Sleeper", "Night Owl"), "Stalkat": ("Sound Sleeper", "Night Owl", "Sharp Claws"), "Dillo": ("Round Body", "Sound Sleeper"),
    "Armordillo": ("Round Body", "Sound Sleeper", "Hard Shell"), "Fennik": ("Sand Dancer", "Warm Coat"), "Miragex": ("Sand Dancer", "Warm Coat", "Mist Caller"),
    "Pengwee": ("Warm Coat", "Snow Dancer"), "Emperice": ("Warm Coat", "Snow Dancer", "Big Sister"),
}


def abilities(name):
    """Two or three abilities a species can have; the last one is the uncommon one."""
    if name in _OWN:
        return _OWN[name]
    from .species import SPECIES, family
    sp = SPECIES[name]
    n = SPECIES[family(name)[0]]["num"]
    a = _BY_TYPE[sp["types"][0]]
    out = [a[n % len(a)], a[(n + 1) % len(a)]]
    if len(sp["types"]) > 1:
        b = _BY_TYPE[sp["types"][1]]
        out.append(b[n % len(b)])
    else:
        out.append(a[(n + 2) % len(a)])
    return tuple(dict.fromkeys(out))


# ---------------------------------------------------------------- talents: one of three at each of five levels
TALENT_LEVELS = (10, 20, 30, 40, 50)
TALENTS = [
    [("Strong Voice", "+8% Attack and Magic", "note"), ("Deep Breath", "+12% HP", "heart"), ("Quick Tempo", "+8% Speed", "wing")],
    [("Home Key", "Moves of its own types are 12% stronger", "star"), ("Thick Skin", "+8% Defense and Will", "shield"),
     ("Sharp Ear", "Moves are more accurate, more critical hits", "eye")],
    [("Long Echo", "Duo combos are 20% stronger", "combo"), ("Steady Heart", "Ailments miss it half the time and end sooner", "heart"),
     ("First Beat", "20% stronger in the turn after it comes in", "bolt")],
    [("Second Wind", "Heals a quarter of its HP once when it gets low", "leaf"), ("Counterpoint", "Its Attack and Magic rise when a move is very effective on it", "sword"),
     ("Full Chord", "Brings a Harmony note into every battle", "note")],
    [("Virtuoso", "All its moves are 10% stronger", "crown"), ("Unshaken", "Stays standing with 1 HP once in every battle", "shield"),
     ("Conductor", "Its partner is 12% stronger and heals a little every turn", "hand")],
]

# ---------------------------------------------------------------- personalities: (stat up, stat down, favourite taste, what it is like)
PERSONALITIES = {
    "Fiery": ("atk", "res", "spicy", "It wants to be first at everything."), "Gentle": ("res", "atk", "sweet", "It carries bugs out of the way before it runs."),
    "Curious": ("mag", "def", "sour", "It looks under every single stone."), "Stubborn": ("def", "spd", "bitter", "It has decided, and that is that."),
    "Dreamy": ("mag", "spd", "sweet", "It is often somewhere else with its thoughts."), "Mischievous": ("spd", "def", "sour", "Check your pockets."),
    "Proud": ("atk", "def", "spicy", "It knows exactly how good it looks."), "Shy": ("spd", "atk", "mild", "It hides behind your legs when strangers come."),
    "Cheerful": (None, None, "sweet", "It hums all day long. Friendship grows faster."), "Lazy": ("hp", "spd", "mild", "It has never missed a nap."),
    "Careful": ("res", "mag", "bitter", "It tests the ground before every step."), "Wild": ("atk", "mag", "spicy", "It has grass in its fur and does not mind."),
}

# ---------------------------------------------------------------- voices (used for pairs) and marks
VOICES = ("Soprano", "Alto", "Tenor", "Bass")
MARKS = {             # how or when it was found: shown next to its name
    "soloist": "Soloist", "storm": "Stormborn", "moon": "Moonlit", "dawn": "Early riser", "snow": "Snowborn", "fish": "Deep Catch", "egg": "Hatched by you",
    "festival": "Festival star", "undersong": "From the Undersong", "gift": "A gift", "partner": "First partner", "choir": "Voice of a season", "traveller": "From across the sea", "retired": "Retired",
}
KINDS = {             # body plan -> kind: Wildlings of one kind can have eggs together
    "quad": "field", "biped": "field", "blob": "soft", "wisp": "soft", "jelly": "soft", "star": "soft", "worm": "soft", "snail": "soft", "bird": "sky",
    "flyer": "sky", "serpent": "scale", "turtle": "scale", "dragon": "scale", "fish": "water", "crab": "water", "frog": "water", "bug": "bug", "moth": "bug",
    "plant": "leaf", "golem": "stone", "mech": "stone", "doll": "stone",
}


def size_word(size):
    return "tiny" if size < 0.86 else "small" if size < 0.94 else "huge" if size > 1.17 else "big" if size > 1.07 else "medium"


KIND_NAMES = {"field": "Field folk", "soft": "Soft folk", "sky": "Sky folk", "scale": "Scale folk", "water": "Water folk", "bug": "Small folk", "leaf": "Leaf folk",
              "stone": "Stone folk"}
