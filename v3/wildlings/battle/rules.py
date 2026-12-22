"""Numbers of the battle: type chart in milder steps, weather, time, terrain, duo combos."""
from ..data.types import WEATHER_POWER, effectiveness

STEP = {0: 0.0, 0.25: 0.4, 0.5: 0.62, 1.0: 1.0, 2.0: 1.6, 4.0: 2.3}
STAB = 1.3
CRIT = 1.5
GAUGE = 5                      # Harmony notes for a Crescendo
CRESCENDO = 1.9
TIRED = 14                     # from this round on big ones get weaker, so that no fight lasts for ever
BOSS = {1: 1.1, 2: 0.8}        # damage of a big one by its actions per round: it stands against two, and long


def effect(move_type, types):
    """Damage factor of a move type against these types."""
    return STEP.get(effectiveness(move_type, types), 1.0)


# ground of the battle -> types that feel at home there
TERRAIN = {
    "meadow": ("Open meadow", ("GRASS", "NORMAL", "GALE")), "coast": ("Sea breeze", ("WATER", "GALE")), "forest": ("Deep woods", ("GRASS", "BUG")),
    "marsh": ("Bog", ("TOXIC", "WATER")), "autumn": ("Windy hills", ("GALE", "SPIRIT")), "desert": ("Hot sand", ("EARTH", "FIRE")),
    "volcano": ("Hot rock", ("FIRE", "STONE")), "snow": ("Fresh snow", ("FROST",)), "cave": ("Cave", ("STONE", "SHADE")), "ice": ("Ice cave", ("FROST", "STONE")),
    "ruins": ("Old stones", ("SPIRIT", "MYSTIC")), "hush": ("Silent hall", ("METAL", "SPIRIT")), "refrain": ("Singing island", ("MYSTIC", "GALE")),
    "city": ("City square", ("METAL", "VOLT")), "stage": ("Concert stage", ("MYSTIC", "BRAWL")), "sea": ("Rolling deck", ("WATER", "GALE")),
}
TERRAIN_POWER = 1.12
TIME_BONUS = {"night": ("SHADE", "SPIRIT"), "dusk": ("SHADE", "SPIRIT"), "dawn": ("MYSTIC",), "day": ("GRASS", "BUG")}


def weather_power(w, t):
    return {1.5: 1.3, 1.2: 1.12, 1.3: 1.2, 0.5: 0.65, 0.7: 0.8, 0.8: 0.88}.get(WEATHER_POWER.get(w, {}).get(t, 1.0), 1.0)


# ---------------------------------------------------------------- duo combos
# A move answers the last attack of its own side: these pairs of types sing together.
def _c(a, b, name, power, text, **kw):
    COMBOS[frozenset((a, b))] = dict(name=name, power=power, text=text, types=(a, b), **kw)


COMBOS = {}
_c("FIRE", "GALE", "Firestorm", 1.35, "Wind and flames sweep over both foes. May burn.", spread=True, status=("burn", 30))
_c("WATER", "VOLT", "Live Water", 1.45, "The current runs through the water. May paralyse.", status=("para", 35))
_c("GRASS", "EARTH", "Deep Roots", 1.3, "The ground itself helps. Heals your side a little.", team_heal=0.1)
_c("FROST", "GALE", "Blizzard Waltz", 1.3, "Whirling snow over both foes. May chill.", spread=True, status=("chill", 30))
_c("STONE", "FIRE", "Magma Rain", 1.45, "Molten rock. Lowers Defense.", foe={"def": -1})
_c("SHADE", "MYSTIC", "Twilight", 1.45, "Light and dark at once. Lowers Will.", foe={"res": -1})
_c("METAL", "VOLT", "Magnet Storm", 1.4, "Everything flies about. Lowers Speed.", foe={"spd": -1})
_c("BUG", "GRASS", "Pollen Swarm", 1.35, "A cloud of golden dust. May put to sleep.", status=("sleep", 25))
_c("WATER", "FROST", "Black Ice", 1.4, "Slippery! Sharply lowers Speed.", foe={"spd": -2})
_c("WATER", "FIRE", "Steam Burst", 1.35, "Hot steam over both foes.", spread=True)
_c("TOXIC", "WATER", "Swamp Tide", 1.35, "A tide you do not want to swim in. Often poisons.", status=("poison", 60))
_c("EARTH", "WATER", "Mudslide", 1.3, "Mud everywhere. Lowers the Speed of both foes.", spread=True, foe={"spd": -1})
_c("BRAWL", "STONE", "Rock Breaker", 1.45, "Lowers Defense.", foe={"def": -1})
_c("SPIRIT", "SHADE", "Ghost Dance", 1.45, "Lowers Magic.", foe={"mag": -1})
_c("DRAKE", "FIRE", "Wyrmfire", 1.45, "The oldest fire there is. May burn.", status=("burn", 40))
_c("MYSTIC", "SPIRIT", "Moon Choir", 1.35, "Voices from both sides. Heals your side a little.", team_heal=0.1)
_c("GALE", "VOLT", "Thunder Gale", 1.45, "Lightning rides the wind. May paralyse.", status=("para", 25))
_c("EARTH", "STONE", "Landslide", 1.35, "Half a hill comes down on both foes.", spread=True)
_c("METAL", "BRAWL", "Drumbeat", 1.4, "Raises Attack.", own={"atk": 1})
_c("DRAKE", "GALE", "Sky Dance", 1.4, "Raises Speed.", own={"spd": 1})
_c("GRASS", "WATER", "Spring Rain", 1.2, "Everything grows. Heals your side.", team_heal=0.16)
_c("MYSTIC", "FROST", "Aurora", 1.35, "Lights in the sky. Raises Will.", own={"res": 1})
_c("FIRE", "METAL", "Forge Song", 1.4, "Raises Attack.", own={"atk": 1})
_c("BUG", "TOXIC", "Hornet Hum", 1.35, "Often poisons.", status=("poison", 60))
_c("EARTH", "GALE", "Dust Devil", 1.35, "Sand in everyone's eyes. Hits both foes.", spread=True)
_c("NORMAL", "MYSTIC", "Two Voices", 1.35, "Raises Magic.", own={"mag": 1})
_c("NORMAL", "GALE", "Tailspin", 1.3, "Raises Speed.", own={"spd": 1})
_c("NORMAL", "BRAWL", "One-Two", 1.35, "Lowers Attack.", foe={"atk": -1})
_c("STONE", "FROST", "Glacier Wall", 1.3, "Raises Defense.", own={"def": 1})
_c("VOLT", "FIRE", "Plasma", 1.45, "Too bright to look at. May burn.", status=("burn", 25))
_c("SPIRIT", "FIRE", "Will-o'-Wisps", 1.35, "Cold blue fire. Often burns.", status=("burn", 60))
_c("BUG", "GALE", "Locust Wind", 1.3, "Hits both foes.", spread=True)
_c("MYSTIC", "WATER", "Moon Tide", 1.35, "Lowers Attack.", foe={"atk": -1})
_c("DRAKE", "SHADE", "Nightmare", 1.45, "May put to sleep.", status=("sleep", 20))


def combo_for(a, b):
    return COMBOS.get(frozenset((a, b))) if a and b and a != b else None


def stage(n):
    return 1 + 0.3 * n if n >= 0 else 1 / (1 - 0.3 * n)


def stage_acc(n):
    return 1 + 0.2 * n if n >= 0 else 1 / (1 - 0.2 * n)
