"""Elemental types, the effectiveness chart, and how weather and time of day
change the power of moves."""

TYPES = ["NORMAL", "FIRE", "WATER", "GRASS", "VOLT", "STONE", "EARTH", "GALE", "FROST",
         "BUG", "TOXIC", "BRAWL", "METAL", "SHADE", "MYSTIC", "SPIRIT", "DRAKE"]

TYPE_COLORS = {
    "NORMAL": (168, 164, 136),
    "FIRE": (238, 112, 52),
    "WATER": (84, 140, 238),
    "GRASS": (104, 192, 72),
    "VOLT": (242, 200, 40),
    "STONE": (180, 156, 92),
    "EARTH": (206, 160, 92),
    "GALE": (138, 176, 238),
    "FROST": (120, 210, 226),
    "BUG": (160, 186, 40),
    "TOXIC": (164, 84, 176),
    "BRAWL": (196, 64, 52),
    "METAL": (156, 164, 188),
    "SHADE": (96, 76, 108),
    "MYSTIC": (236, 104, 176),
    "SPIRIT": (116, 96, 188),
    "DRAKE": (102, 72, 226),
}

# attacker -> defender -> multiplier (missing = 1.0)
_CHART = {
    "NORMAL": {"STONE": 0.5, "METAL": 0.5, "SPIRIT": 0},
    "FIRE": {"GRASS": 2, "FROST": 2, "BUG": 2, "METAL": 2,
             "FIRE": 0.5, "WATER": 0.5, "STONE": 0.5, "DRAKE": 0.5},
    "WATER": {"FIRE": 2, "STONE": 2, "EARTH": 2,
              "WATER": 0.5, "GRASS": 0.5, "DRAKE": 0.5},
    "GRASS": {"WATER": 2, "STONE": 2, "EARTH": 2,
              "FIRE": 0.5, "GRASS": 0.5, "GALE": 0.5, "BUG": 0.5, "TOXIC": 0.5, "METAL": 0.5, "DRAKE": 0.5},
    "VOLT": {"WATER": 2, "GALE": 2, "METAL": 2,
             "GRASS": 0.5, "VOLT": 0.5, "DRAKE": 0.5, "EARTH": 0},
    "STONE": {"FIRE": 2, "FROST": 2, "GALE": 2, "BUG": 2,
              "BRAWL": 0.5, "EARTH": 0.5, "METAL": 0.5},
    "EARTH": {"FIRE": 2, "VOLT": 2, "STONE": 2, "TOXIC": 2, "METAL": 2,
              "GRASS": 0.5, "BUG": 0.5, "GALE": 0},
    "GALE": {"GRASS": 2, "BUG": 2, "BRAWL": 2,
             "VOLT": 0.5, "STONE": 0.5, "METAL": 0.5},
    "FROST": {"GRASS": 2, "EARTH": 2, "GALE": 2, "DRAKE": 2,
              "FIRE": 0.5, "WATER": 0.5, "FROST": 0.5, "METAL": 0.5},
    "BUG": {"GRASS": 2, "MYSTIC": 2, "SHADE": 2,
            "FIRE": 0.5, "BRAWL": 0.5, "GALE": 0.5, "TOXIC": 0.5, "SPIRIT": 0.5, "METAL": 0.5},
    "TOXIC": {"GRASS": 2, "MYSTIC": 2,
              "TOXIC": 0.5, "EARTH": 0.5, "STONE": 0.5, "SPIRIT": 0.5, "METAL": 0},
    "BRAWL": {"NORMAL": 2, "STONE": 2, "FROST": 2, "METAL": 2, "SHADE": 2,
              "BUG": 0.5, "TOXIC": 0.5, "GALE": 0.5, "MYSTIC": 0.5, "SPIRIT": 0},
    "METAL": {"STONE": 2, "FROST": 2,
              "FIRE": 0.5, "WATER": 0.5, "VOLT": 0.5, "METAL": 0.5},
    "SHADE": {"MYSTIC": 2, "SPIRIT": 2,
              "BRAWL": 0.5, "SHADE": 0.5, "BUG": 0.5},
    "MYSTIC": {"BRAWL": 2, "TOXIC": 2, "DRAKE": 2, "SHADE": 2,
               "MYSTIC": 0.5, "METAL": 0.5, "FIRE": 0.5},
    "SPIRIT": {"SPIRIT": 2, "MYSTIC": 2,
               "SHADE": 0.5, "NORMAL": 0},
    "DRAKE": {"DRAKE": 2,
              "METAL": 0.5, "MYSTIC": 0.5},
}


def effectiveness(move_type, defender_types):
    mult = 1.0
    for t in defender_types:
        mult *= _CHART.get(move_type, {}).get(t, 1.0)
    return mult


def weaknesses(defender_types):
    """Attacking types that hit these defender types super-effectively."""
    return [t for t in TYPES if effectiveness(t, defender_types) > 1]


# ---------------------------------------------------------------------------
# Weather and time of day
WEATHER_NAMES = {
    "clear": "Clear skies", "sunny": "Harsh sunlight", "rain": "Rain", "storm": "Thunderstorm",
    "snow": "Snowfall", "fog": "Thick fog", "sand": "Sandstorm", "ash": "Ashfall", "none": "",
}

# weather -> type -> damage multiplier
WEATHER_POWER = {
    "sunny": {"FIRE": 1.5, "GRASS": 1.2, "WATER": 0.5},
    "rain": {"WATER": 1.5, "VOLT": 1.2, "FIRE": 0.5},
    "storm": {"VOLT": 1.5, "WATER": 1.2, "GALE": 1.2, "FIRE": 0.7},
    "snow": {"FROST": 1.5, "FIRE": 0.8, "GRASS": 0.8},
    "fog": {"SPIRIT": 1.3, "SHADE": 1.2},
    "sand": {"STONE": 1.3, "EARTH": 1.3, "GALE": 0.8},
    "ash": {"FIRE": 1.3, "TOXIC": 1.2, "GRASS": 0.8},
}

# time phase -> type -> damage multiplier

# what a battle says about the conditions at the start

# which wild Wildlings show up more often in which conditions (weight multipliers by type)

TYPE_NAMES = {t: t.capitalize() for t in TYPES}
