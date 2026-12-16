"""Move definitions.

Each move: type, power, acc (None = never misses), pp, plus optional effects:
  status=(name, chance%)      inflict burn / poison / para / sleep on the foe
  self_stat={stat: stages}    raise/lower the user's stats
  foe_stat={stat: stages}     raise/lower the foe's stats
  stat_chance=%               chance for foe_stat on damaging moves (default 100)
  heal=fraction               heal user by fraction of max HP
  drain=fraction              heal user by fraction of damage dealt
  recoil=fraction             user takes fraction of damage dealt
  priority=int                moves first
  crit=True                   high critical-hit ratio
"""


def _m(type_, power, acc, pp, desc, **eff):
    d = {"type": type_, "power": power, "acc": acc, "pp": pp, "desc": desc}
    d.update(eff)
    return d


MOVES = {
    # NORMAL
    "Tackle": _m("NORMAL", 40, 100, 35, "A full-body charge."),
    "Scratch": _m("NORMAL", 40, 100, 35, "Rakes the foe with claws."),
    "Growl": _m("NORMAL", 0, 100, 40, "A cute growl that lowers the foe's Attack.", foe_stat={"atk": -1}),
    "Leer": _m("NORMAL", 0, 100, 30, "An intimidating glare that lowers Defense.", foe_stat={"def": -1}),
    "Quick Strike": _m("NORMAL", 40, 100, 30, "Always strikes first.", priority=1),
    "Headbutt": _m("NORMAL", 70, 95, 15, "A hard headfirst ram."),
    "Swift Dash": _m("NORMAL", 60, None, 20, "A blur of speed that never misses."),
    "Body Slam": _m("NORMAL", 85, 100, 15, "May paralyze the foe.", status=("para", 30)),
    "Mega Impact": _m("NORMAL", 120, 90, 5, "Huge power, but the user takes recoil.", recoil=0.33),
    "Sharpen": _m("NORMAL", 0, None, 30, "Raises the user's Attack.", self_stat={"atk": 1}),
    "Harden": _m("NORMAL", 0, None, 30, "Raises the user's Defense.", self_stat={"def": 1}),
    "Mend": _m("NORMAL", 0, None, 10, "Restores half of max HP.", heal=0.5),
    "Struggle": _m("NORMAL", 50, None, 99, "A desperate attack used when out of PP.", recoil=0.25),
    # FIRE
    "Ember": _m("FIRE", 40, 100, 25, "Small flames. May burn.", status=("burn", 10)),
    "Flame Fang": _m("FIRE", 65, 95, 15, "A blazing bite. May burn.", status=("burn", 10)),
    "Scorch Haze": _m("FIRE", 0, 85, 15, "A sinister heat that burns the foe.", status=("burn", 100)),
    "Blaze Burst": _m("FIRE", 90, 100, 15, "An explosion of fire. May burn.", status=("burn", 10)),
    "Pyroclasm": _m("FIRE", 110, 85, 5, "A volcanic eruption. May burn.", status=("burn", 30)),
    # WATER
    "Splash Shot": _m("WATER", 40, 100, 25, "A jet of water."),
    "Bubble Spray": _m("WATER", 65, 100, 20, "May lower the foe's Speed.", foe_stat={"spd": -1}, stat_chance=10),
    "Aqua Veil": _m("WATER", 0, None, 20, "A veil of water sharply raises Defense.", self_stat={"def": 2}),
    "Tide Crash": _m("WATER", 90, 100, 15, "Crashes into the foe like a wave."),
    "Tsunami": _m("WATER", 110, 80, 5, "A towering wall of water."),
    # GRASS
    "Vine Lash": _m("GRASS", 40, 100, 25, "Whips the foe with vines."),
    "Sap Drain": _m("GRASS", 60, 100, 15, "Drains HP from the foe.", drain=0.5),
    "Spore Puff": _m("GRASS", 0, 75, 15, "Sleep-inducing spores.", status=("sleep", 100)),
    "Toxic Mist": _m("GRASS", 0, 90, 20, "A poisonous mist.", status=("poison", 100)),
    "Razor Leaf": _m("GRASS", 60, 95, 25, "Sharp leaves. High critical ratio.", crit=True),
    "Thorn Storm": _m("GRASS", 90, 100, 10, "A storm of thorns."),
    "Solar Burst": _m("GRASS", 120, 85, 5, "A blast of gathered sunlight."),
    # VOLT
    "Spark": _m("VOLT", 40, 100, 30, "An electric jolt. May paralyze.", status=("para", 10)),
    "Static Wave": _m("VOLT", 0, 90, 20, "A weak current that paralyzes.", status=("para", 100)),
    "Volt Bolt": _m("VOLT", 80, 100, 15, "A strong bolt. May paralyze.", status=("para", 10)),
    "Thunderclap": _m("VOLT", 110, 75, 10, "A thunderous strike. May paralyze.", status=("para", 30)),
    # STONE
    "Pebble Toss": _m("STONE", 40, 100, 25, "Hurls small stones."),
    "Stone Wall": _m("STONE", 0, None, 20, "Sharply raises Defense.", self_stat={"def": 2}),
    "Rock Slide": _m("STONE", 75, 90, 10, "Large boulders rain down."),
    "Quake": _m("STONE", 100, 100, 10, "Shakes the ground violently."),
    "Boulder Crush": _m("STONE", 120, 80, 5, "Slams a massive boulder down."),
    # GALE
    "Gust": _m("GALE", 40, 100, 35, "A gust of wind."),
    "Tailwind": _m("GALE", 0, None, 20, "Sharply raises Speed.", self_stat={"spd": 2}),
    "Wing Slice": _m("GALE", 60, 100, 25, "Strikes with sharp wings."),
    "Air Blade": _m("GALE", 75, 95, 15, "A blade of air. High critical ratio.", crit=True),
    "Tempest": _m("GALE", 110, 70, 10, "A raging windstorm."),
    # FROST
    "Frost Breath": _m("FROST", 40, 100, 25, "Icy breath. May lower Speed.", foe_stat={"spd": -1}, stat_chance=20),
    "Ice Shard": _m("FROST", 40, 100, 30, "Fast shards of ice. Always first.", priority=1),
    "Rime Fang": _m("FROST", 65, 95, 15, "A freezing bite."),
    "Frost Beam": _m("FROST", 90, 100, 10, "A beam of ice. May lower Speed.", foe_stat={"spd": -1}, stat_chance=10),
    "Glacier Storm": _m("FROST", 110, 75, 5, "A howling blizzard."),
    # SHADE
    "Toxic Fang": _m("SHADE", 50, 100, 25, "A venomous bite. May poison.", status=("poison", 30)),
    "Dread Gaze": _m("SHADE", 0, 100, 20, "A terrifying stare. Sharply lowers Defense.", foe_stat={"def": -2}),
    "Dusk Slash": _m("SHADE", 70, 100, 15, "Slashes from the shadows. High critical ratio.", crit=True),
    "Hex Bolt": _m("SHADE", 75, 100, 15, "A cursed bolt of dark energy."),
    "Void Pulse": _m("SHADE", 90, 100, 10, "A pulse from the void."),
    "Umbral Rend": _m("SHADE", 120, 90, 5, "Power stolen from the Umbral Shard. High critical ratio.", crit=True),
    # MYSTIC
    "Mind Spark": _m("MYSTIC", 50, 100, 25, "A spark of psychic light."),
    "Lullaby": _m("MYSTIC", 0, 60, 15, "A soothing song that induces sleep.", status=("sleep", 100)),
    "Calm Focus": _m("MYSTIC", 0, None, 20, "Raises Attack and Defense.", self_stat={"atk": 1, "def": 1}),
    "Moon Ray": _m("MYSTIC", 80, 100, 15, "A ray of moonlight."),
    "Starfall": _m("MYSTIC", 100, 90, 10, "Calls down falling stars."),
    "Aether Lance": _m("MYSTIC", 130, 90, 5, "A lance of pure aether. Legendary power."),
}

# Learn ladders per type: (level, move)
LADDERS = {
    "NORMAL": [(1, "Tackle"), (3, "Growl"), (9, "Quick Strike"), (17, "Headbutt"), (28, "Body Slam"), (42, "Mega Impact")],
    "FIRE": [(1, "Ember"), (12, "Flame Fang"), (20, "Scorch Haze"), (26, "Blaze Burst"), (38, "Pyroclasm")],
    "WATER": [(1, "Splash Shot"), (11, "Bubble Spray"), (21, "Aqua Veil"), (25, "Tide Crash"), (38, "Tsunami")],
    "GRASS": [(1, "Vine Lash"), (10, "Sap Drain"), (15, "Spore Puff"), (19, "Razor Leaf"), (27, "Thorn Storm"), (40, "Solar Burst")],
    "VOLT": [(1, "Spark"), (13, "Static Wave"), (22, "Volt Bolt"), (37, "Thunderclap")],
    "STONE": [(1, "Pebble Toss"), (11, "Stone Wall"), (20, "Rock Slide"), (31, "Quake"), (43, "Boulder Crush")],
    "GALE": [(1, "Gust"), (10, "Tailwind"), (15, "Wing Slice"), (25, "Air Blade"), (39, "Tempest")],
    "FROST": [(1, "Frost Breath"), (12, "Ice Shard"), (20, "Rime Fang"), (29, "Frost Beam"), (41, "Glacier Storm")],
    "SHADE": [(1, "Toxic Fang"), (12, "Dread Gaze"), (18, "Dusk Slash"), (26, "Hex Bolt"), (34, "Void Pulse")],
    "MYSTIC": [(1, "Mind Spark"), (11, "Lullaby"), (19, "Calm Focus"), (24, "Moon Ray"), (35, "Starfall")],
}
