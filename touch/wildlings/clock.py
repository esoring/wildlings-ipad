"""Game clock, day phases and weather.

Time is counted in game minutes since the adventure began (State.clock).
One real second is one game minute, so a full day lasts 24 real minutes.
Weather depends on the climate of an area and the 3-hour slot of the day,
so it is the same for every area of one climate and changes on its own.
"""
import math
import random

MINUTES_PER_DAY = 24 * 60
GAME_MINUTES_PER_SECOND = 1.0
START_MINUTE = 8 * 60          # a new game starts at 08:00 on day 1
SLOT_MINUTES = 180             # weather can change every 3 game hours

PHASE_NAMES = {"dawn": "Dawn", "day": "Day", "dusk": "Dusk", "night": "Night"}


def minute_of_day(t):
    return t % MINUTES_PER_DAY


def hour(t):
    return int(minute_of_day(t) // 60)


def day_number(t):
    return int(t // MINUTES_PER_DAY) + 1


def phase(t):
    h = minute_of_day(t) / 60.0
    if 5 <= h < 7:
        return "dawn"
    if 7 <= h < 17:
        return "day"
    if 17 <= h < 20:
        return "dusk"
    return "night"


def is_night(t):
    return phase(t) == "night"


def clock_text(t):
    m = int(minute_of_day(t))
    return "%02d:%02d" % (m // 60, m % 60)


def darkness(t):
    """0 at midday, about 0.6 in the middle of the night, smooth in between."""
    h = minute_of_day(t) / 60.0
    if 7 <= h < 17:
        return 0.0
    if 17 <= h < 20.5:
        return 0.6 * (h - 17) / 3.5
    if 4.5 <= h < 7:
        return 0.6 * (7 - h) / 2.5
    return 0.6


def tint(t):
    """Colour of the light overlay: warm at dusk, pink at dawn, deep blue at night."""
    p = phase(t)
    if p == "dusk":
        return (150, 84, 96)
    if p == "dawn":
        return (120, 90, 140)
    return (18, 24, 70)


def sky_glow(t):
    """Extra warm wash in the hour around sunrise and sunset (0..1)."""
    h = minute_of_day(t) / 60.0
    best = min(abs(h - 18.0), abs(h - 6.0))
    return max(0.0, 1.0 - best / 1.4)


# ---------------------------------------------------------------- weather
WEATHER_TABLE = {
    "temperate": [("clear", 6), ("sunny", 3), ("rain", 2), ("storm", 1), ("fog", 1)],
    "forest": [("clear", 4), ("rain", 3), ("fog", 2), ("sunny", 2), ("storm", 1)],
    "marsh": [("fog", 4), ("rain", 3), ("clear", 2), ("storm", 1)],
    "coast": [("sunny", 4), ("clear", 3), ("rain", 2), ("storm", 2)],
    "city": [("clear", 5), ("sunny", 2), ("rain", 3), ("storm", 1), ("fog", 1)],
    "desert": [("sunny", 5), ("sand", 3), ("clear", 2)],
    "volcano": [("ash", 4), ("sunny", 2), ("clear", 2)],
    "snow": [("snow", 5), ("clear", 2), ("fog", 2), ("sunny", 1)],
    "ruins": [("fog", 4), ("clear", 2), ("rain", 2), ("storm", 1)],
    "summit": [("clear", 3), ("storm", 3), ("snow", 2), ("sunny", 2)],
    "cave": [("none", 1)],
    "indoor": [("none", 1)],
}

WEATHER_ICON = {"clear": "Clear", "sunny": "Sunny", "rain": "Rain", "storm": "Storm", "snow": "Snow",
                "fog": "Fog", "sand": "Sandstorm", "ash": "Ashfall", "none": ""}


def weather(climate, t, forced=None):
    """Weather for a climate at time t. forced overrides everything (story scenes)."""
    if forced:
        return forced
    table = WEATHER_TABLE.get(climate or "temperate") or [("clear", 1)]
    if len(table) == 1:
        return table[0][0]
    slot = int(t // SLOT_MINUTES)
    rng = random.Random("%s:%d" % (climate, slot))
    total = sum(w for _, w in table)
    r = rng.uniform(0, total)
    for kind, w in table:
        r -= w
        if r <= 0:
            return kind
    return table[-1][0]


def forecast(climate, t, slots=3):
    """The next few weather slots: [(start_minute, kind), ...]."""
    out = []
    base = int(t // SLOT_MINUTES)
    for i in range(slots):
        st = (base + i) * SLOT_MINUTES
        out.append((st, weather(climate, st)))
    return out


def phase_fraction(t):
    """Smooth 0..1 day curve, used for gentle colour changes."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (minute_of_day(t) - 60 * 2) / MINUTES_PER_DAY)
