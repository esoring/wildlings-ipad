"""Elemental types and the effectiveness chart."""

TYPES = ["NORMAL", "FIRE", "WATER", "GRASS", "VOLT", "STONE", "GALE", "FROST", "SHADE", "MYSTIC"]

TYPE_COLORS = {
    "NORMAL": (168, 168, 140),
    "FIRE": (238, 120, 60),
    "WATER": (90, 140, 240),
    "GRASS": (110, 196, 80),
    "VOLT": (246, 206, 50),
    "STONE": (182, 160, 100),
    "GALE": (150, 190, 240),
    "FROST": (140, 220, 230),
    "SHADE": (112, 88, 150),
    "MYSTIC": (240, 120, 190),
}

# attacker -> defender -> multiplier (missing = 1.0)
_CHART = {
    "NORMAL": {"STONE": 0.5, "SHADE": 0.5},
    "FIRE": {"GRASS": 2, "FROST": 2, "FIRE": 0.5, "WATER": 0.5, "STONE": 0.5},
    "WATER": {"FIRE": 2, "STONE": 2, "WATER": 0.5, "GRASS": 0.5},
    "GRASS": {"WATER": 2, "STONE": 2, "FIRE": 0.5, "GRASS": 0.5, "GALE": 0.5},
    "VOLT": {"WATER": 2, "GALE": 2, "GRASS": 0.5, "VOLT": 0.5, "STONE": 0},
    "STONE": {"FIRE": 2, "VOLT": 2, "GALE": 2, "FROST": 2, "GRASS": 0.5, "STONE": 0.5},
    "GALE": {"GRASS": 2, "VOLT": 0.5, "STONE": 0.5},
    "FROST": {"GRASS": 2, "GALE": 2, "FIRE": 0.5, "WATER": 0.5, "FROST": 0.5},
    "SHADE": {"MYSTIC": 2, "SHADE": 2, "NORMAL": 0.5},
    "MYSTIC": {"SHADE": 2, "MYSTIC": 0.5},
}


def effectiveness(move_type, defender_types):
    mult = 1.0
    for t in defender_types:
        mult *= _CHART.get(move_type, {}).get(t, 1.0)
    return mult
