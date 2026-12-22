"""Game clock, seasons, day phases and weather.

Time is counted in game minutes since the adventure began. One real second is one game minute, a day lasts
24 real minutes and a season three days. The weather depends on the climate of an area, the season and the
3-hour slot of the day, so it is the same for every place of one climate and changes on its own.
"""
import math
import random

MINUTES_PER_DAY = 24 * 60
START_MINUTE = 7 * 60 + 30       # a new game starts on the morning of day 1
SLOT_MINUTES = 180
DAYS_PER_SEASON = 3
SEASONS = ("Spring", "Summer", "Autumn", "Winter")
PHASE_NAMES = {"dawn": "Dawn", "day": "Day", "dusk": "Dusk", "night": "Night"}


def minute_of_day(t):
    return t % MINUTES_PER_DAY


def hour(t):
    return minute_of_day(t) / 60.0


def day_number(t):
    return int(t // MINUTES_PER_DAY) + 1


def season(t):
    """0 spring, 1 summer, 2 autumn, 3 winter."""
    return int(t // MINUTES_PER_DAY) // DAYS_PER_SEASON % 4


def season_day(t):
    return int(t // MINUTES_PER_DAY) % DAYS_PER_SEASON + 1


def phase(t):
    h = hour(t)
    if 5 <= h < 7.5:
        return "dawn"
    if 7.5 <= h < 17.5:
        return "day"
    if 17.5 <= h < 20:
        return "dusk"
    return "night"


def is_night(t):
    return phase(t) == "night"


def clock_text(t, h24=True):
    m = int(minute_of_day(t))
    if h24:
        return "%02d:%02d" % (m // 60, m % 60)
    h = m // 60
    return "%d:%02d %s" % ((h - 1) % 12 + 1, m % 60, "am" if h < 12 else "pm")


# light: multiply colour at some hours, blended in between
_LIGHT = [(0, (92, 108, 184)), (4.4, (96, 112, 188)), (5.4, (150, 138, 196)), (6.4, (244, 200, 190)), (7.6, (255, 248, 236)),
          (10, (255, 255, 255)), (15.5, (255, 255, 252)), (17.2, (255, 238, 208)), (18.6, (255, 192, 158)), (19.6, (196, 146, 186)),
          (20.8, (118, 120, 192)), (22, (92, 108, 184)), (24, (92, 108, 184))]


def light(t):
    """Colour of the daylight; the picture is multiplied by it."""
    h = hour(t)
    for (a, ca), (b, cb) in zip(_LIGHT, _LIGHT[1:]):
        if a <= h <= b:
            k = (h - a) / (b - a)
            return tuple(int(x + (y - x) * k) for x, y in zip(ca, cb))
    return (255, 255, 255)


def lamps(t):
    """0..1: how much lamps and windows shine."""
    h = hour(t)
    if 7 <= h < 17.6:
        return 0.0
    if 17.6 <= h < 19.6:
        return (h - 17.6) / 2
    if 5.4 <= h < 7:
        return (7 - h) / 1.6
    return 1.0


# ---------------------------------------------------------------- weather
WEATHER_TABLE = {        # climate -> [(kind, weight in spring, summer, autumn, winter)]
    "temperate": [("clear", 6, 5, 5, 5), ("sunny", 2, 5, 1, 1), ("rain", 3, 1, 3, 1), ("storm", 1, 1, 1, 0), ("fog", 1, 0, 3, 1),
                  ("snow", 0, 0, 0, 5)],
    "forest": [("clear", 4, 4, 4, 4), ("rain", 4, 2, 3, 1), ("fog", 2, 1, 3, 2), ("sunny", 2, 3, 1, 0), ("storm", 1, 1, 1, 0),
               ("snow", 0, 0, 0, 4)],
    "marsh": [("fog", 4, 3, 5, 5), ("rain", 3, 2, 3, 1), ("clear", 2, 3, 2, 2), ("storm", 1, 2, 1, 0), ("snow", 0, 0, 0, 2)],
    "coast": [("sunny", 3, 6, 2, 1), ("clear", 4, 3, 4, 4), ("rain", 2, 1, 3, 2), ("storm", 1, 1, 2, 2), ("snow", 0, 0, 0, 1)],
    "desert": [("sunny", 5, 6, 4, 3), ("sand", 3, 4, 3, 3), ("clear", 3, 1, 4, 5)],
    "volcano": [("ash", 4, 4, 4, 4), ("sunny", 1, 2, 1, 0), ("clear", 3, 2, 3, 4)],
    "snow": [("snow", 5, 3, 5, 6), ("clear", 3, 4, 3, 2), ("fog", 2, 1, 2, 2), ("sunny", 1, 3, 1, 1)],
}
WEATHER_NAMES = {"clear": "Clear", "sunny": "Sunshine", "rain": "Rain", "storm": "Storm", "snow": "Snow", "fog": "Fog",
                 "sand": "Sandstorm", "ash": "Ashfall", "none": ""}


def weather(climate, t, forced=None, quarter_season=None):
    """Weather of a climate at time t. forced overrides everything (story scenes)."""
    if forced:
        return forced
    table = WEATHER_TABLE.get(climate)
    if not table:
        return "none"                      # caves and rooms
    s = season(t) if quarter_season is None else quarter_season
    slot = int(t // SLOT_MINUTES)
    rng = random.Random("%s:%d:%d" % (climate, slot, s))
    if slot < 4:                           # a friendly first morning
        return "clear" if climate != "snow" else "snow"
    r = rng.uniform(0, sum(row[1 + s] for row in table))
    for row in table:
        r -= row[1 + s]
        if r <= 0:
            return row[0]
    return table[-1][0]


def forecast(climate, t, slots=4, quarter_season=None):
    base = int(t // SLOT_MINUTES)
    return [((base + i) * SLOT_MINUTES, weather(climate, (base + i) * SLOT_MINUTES, None, quarter_season)) for i in range(slots)]


def next_time(t, h):
    """The next moment it is h o'clock."""
    d = t - minute_of_day(t) + h * 60
    return d if d > t + 1 else d + MINUTES_PER_DAY


def moon(t):
    """0..1 brightness of the moon over an 8 day cycle."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (day_number(t) % 8) / 8)
