"""Move definitions.

Each move: type, power, acc (None = never misses), pp, plus optional effects:
  status=(name, chance%)      inflict burn / poison / para / sleep / chill on the foe
  self_stat={stat: stages}    raise/lower the user's stats (after damage on attacking moves)
  self_chance=%               chance for self_stat on attacking moves (default 100)
  foe_stat={stat: stages}     raise/lower the foe's stats
  stat_chance=%               chance for foe_stat on damaging moves (default 100)
  heal=fraction               heal user by fraction of max HP
  drain=fraction              heal user by fraction of damage dealt
  recoil=fraction             user takes fraction of damage dealt
  priority=int                moves first
  crit=True                   high critical-hit ratio
  weather=kind                changes the weather of the battle for five turns
  boost={cond: mult}          extra power in a weather or time of day (e.g. {"sunny": 1.5, "night": 1.5})
  sure=(cond, ...)            never misses in these conditions
"""


def _m(type_, power, acc, pp, desc, **eff):
    d = {"type": type_, "power": power, "acc": acc, "pp": pp, "desc": desc}
    d.update(eff)
    return d


MOVES = {
    # NORMAL
    "Tackle": _m("NORMAL", 40, 100, 35, "A full-body charge."),
    "Scratch": _m("NORMAL", 40, 100, 35, "Rakes the foe with claws."),
    "Pounce": _m("NORMAL", 45, 100, 30, "A playful leap onto the foe."),
    "Growl": _m("NORMAL", 0, 100, 40, "A cute growl that lowers the foe's Attack.", foe_stat={"atk": -1}),
    "Leer": _m("NORMAL", 0, 100, 30, "An intimidating glare that lowers Defense.", foe_stat={"def": -1}),
    "Quick Strike": _m("NORMAL", 40, 100, 30, "Always strikes first.", priority=1),
    "Headbutt": _m("NORMAL", 70, 95, 15, "A hard headfirst ram."),
    "Swift Dash": _m("NORMAL", 60, None, 20, "A blur of speed that never misses."),
    "Hyper Fang": _m("NORMAL", 80, 90, 15, "A bite with huge front teeth. High critical ratio.", crit=True),
    "Body Slam": _m("NORMAL", 85, 100, 15, "May paralyze the foe.", status=("para", 30)),
    "Mega Impact": _m("NORMAL", 120, 90, 5, "Huge power, but the user takes recoil.", recoil=0.33),
    "Sharpen": _m("NORMAL", 0, None, 30, "Raises the user's Attack.", self_stat={"atk": 1}),
    "Harden": _m("NORMAL", 0, None, 30, "Raises the user's Defense.", self_stat={"def": 1}),
    "Rally Cry": _m("NORMAL", 0, None, 15, "A rousing cry. Raises Attack and Speed.", self_stat={"atk": 1, "spd": 1}),
    "Mend": _m("NORMAL", 0, None, 10, "Restores half of max HP.", heal=0.5),
    "Struggle": _m("NORMAL", 50, None, 99, "A desperate attack used when out of PP.", recoil=0.25),
    # FIRE
    "Ember": _m("FIRE", 40, 100, 25, "Small flames. May burn.", status=("burn", 10)),
    "Flame Fang": _m("FIRE", 65, 95, 15, "A blazing bite. May burn.", status=("burn", 10)),
    "Scorch Haze": _m("FIRE", 0, 85, 15, "A sinister heat that burns the foe.", status=("burn", 100)),
    "Flare Dash": _m("FIRE", 75, 100, 15, "Charges cloaked in fire. Some recoil.", recoil=0.2),
    "Blaze Burst": _m("FIRE", 90, 100, 15, "An explosion of fire. May burn.", status=("burn", 10)),
    "Heat Wave": _m("FIRE", 95, 90, 10, "A scorching wind. Much stronger in harsh sunlight.", status=("burn", 10),
                    boost={"sunny": 1.3}),
    "Pyroclasm": _m("FIRE", 110, 85, 5, "A volcanic eruption. May burn.", status=("burn", 30)),
    "Solar Call": _m("FIRE", 0, None, 5, "Summons harsh sunlight for five turns.", weather="sunny"),
    # WATER
    "Splash Shot": _m("WATER", 40, 100, 25, "A jet of water."),
    "Aqua Jet": _m("WATER", 40, 100, 20, "A streak of water that always strikes first.", priority=1),
    "Bubble Spray": _m("WATER", 65, 100, 20, "May lower the foe's Speed.", foe_stat={"spd": -1}, stat_chance=10),
    "Aqua Veil": _m("WATER", 0, None, 20, "A veil of water sharply raises Defense.", self_stat={"def": 2}),
    "Whirlpool": _m("WATER", 75, 95, 15, "Traps the foe in a spinning current. Lowers Speed.", foe_stat={"spd": -1},
                    stat_chance=30),
    "Tide Crash": _m("WATER", 90, 100, 15, "Crashes into the foe like a wave."),
    "Hydro Lance": _m("WATER", 100, 90, 10, "A piercing lance of pressurised water."),
    "Tsunami": _m("WATER", 110, 80, 5, "A towering wall of water."),
    "Raincall": _m("WATER", 0, None, 5, "Calls a rain shower for five turns.", weather="rain"),
    # GRASS
    "Vine Lash": _m("GRASS", 40, 100, 25, "Whips the foe with vines."),
    "Sap Drain": _m("GRASS", 60, 100, 15, "Drains HP from the foe.", drain=0.5),
    "Spore Puff": _m("GRASS", 0, 75, 15, "Sleep-inducing spores.", status=("sleep", 100)),
    "Razor Leaf": _m("GRASS", 60, 95, 25, "Sharp leaves. High critical ratio.", crit=True),
    "Leaf Shield": _m("GRASS", 0, None, 20, "Wraps the user in leaves. Raises Defense, restores a little HP.",
                      self_stat={"def": 1}, heal=0.2),
    "Root Grip": _m("GRASS", 75, 100, 15, "Roots squeeze the foe and drain its strength.", drain=0.3),
    "Thorn Storm": _m("GRASS", 90, 100, 10, "A storm of thorns."),
    "Petal Blizzard": _m("GRASS", 100, 95, 10, "A whirl of razor petals."),
    "Solar Burst": _m("GRASS", 120, 85, 5, "A blast of gathered sunlight. Stronger in the sun, weaker at night.",
                      boost={"sunny": 1.5, "night": 0.6}),
    # VOLT
    "Spark": _m("VOLT", 40, 100, 30, "An electric jolt. May paralyze.", status=("para", 10)),
    "Static Wave": _m("VOLT", 0, 90, 20, "A weak current that paralyzes.", status=("para", 100)),
    "Arc Lash": _m("VOLT", 60, 100, 20, "A whip of crackling current.", status=("para", 10)),
    "Charge Up": _m("VOLT", 0, None, 20, "Stores electricity. Raises Attack and Speed.", self_stat={"atk": 1, "spd": 1}),
    "Volt Bolt": _m("VOLT", 80, 100, 15, "A strong bolt. May paralyze.", status=("para", 10)),
    "Volt Rush": _m("VOLT", 90, 100, 15, "A reckless electric tackle. Some recoil.", recoil=0.25),
    "Thunderclap": _m("VOLT", 110, 75, 10, "A thunderous strike. Never misses in rain or storms.",
                      status=("para", 30), sure=("rain", "storm")),
    "Thunderhead": _m("VOLT", 0, None, 5, "Gathers storm clouds for five turns.", weather="storm"),
    # STONE
    "Pebble Toss": _m("STONE", 40, 100, 25, "Hurls small stones."),
    "Rock Throw": _m("STONE", 55, 95, 20, "Throws a heavy rock."),
    "Stone Wall": _m("STONE", 0, None, 20, "Sharply raises Defense.", self_stat={"def": 2}),
    "Rock Slide": _m("STONE", 75, 90, 10, "Large boulders rain down."),
    "Crystal Spear": _m("STONE", 85, 95, 10, "A spear of sharp crystal. High critical ratio.", crit=True),
    "Stone Edge": _m("STONE", 100, 80, 5, "Stabs with jagged stones. High critical ratio.", crit=True),
    "Boulder Crush": _m("STONE", 120, 80, 5, "Slams a massive boulder down."),
    # EARTH
    "Mud Slap": _m("EARTH", 40, 100, 25, "Flings mud. Lowers the foe's Speed.", foe_stat={"spd": -1}, stat_chance=50),
    "Sand Veil": _m("EARTH", 0, None, 20, "Kicks up sand to hide in. Raises Defense and Speed.",
                    self_stat={"def": 1, "spd": 1}),
    "Mud Bomb": _m("EARTH", 65, 95, 15, "A ball of hard mud."),
    "Burrow Strike": _m("EARTH", 80, 100, 10, "Digs under the foe and strikes from below."),
    "Quake": _m("EARTH", 100, 100, 10, "Shakes the ground violently."),
    "Fault Line": _m("EARTH", 120, 80, 5, "Splits the earth open beneath the foe."),
    "Dust Storm": _m("EARTH", 0, None, 5, "Whips up a sandstorm for five turns.", weather="sand"),
    # GALE
    "Gust": _m("GALE", 40, 100, 35, "A gust of wind."),
    "Feather Dart": _m("GALE", 40, 100, 25, "A quick volley of feathers. Always first.", priority=1),
    "Tailwind": _m("GALE", 0, None, 20, "Sharply raises Speed.", self_stat={"spd": 2}),
    "Wing Slice": _m("GALE", 60, 100, 25, "Strikes with sharp wings."),
    "Air Blade": _m("GALE", 75, 95, 15, "A blade of air. High critical ratio.", crit=True),
    "Dive Bomb": _m("GALE", 90, 95, 10, "Dives at the foe from high above."),
    "Cyclone": _m("GALE", 100, 85, 10, "A spinning column of wind. Stronger in storms.", boost={"storm": 1.3}),
    "Tempest": _m("GALE", 110, 70, 10, "A raging windstorm. Never misses in storms.", sure=("storm",)),
    # FROST
    "Frost Breath": _m("FROST", 40, 100, 25, "Icy breath. May lower Speed.", foe_stat={"spd": -1}, stat_chance=20),
    "Ice Shard": _m("FROST", 40, 100, 30, "Fast shards of ice. Always first.", priority=1),
    "Snow Veil": _m("FROST", 0, None, 20, "Hides in swirling snow. Raises Defense.", self_stat={"def": 1, "spd": 1}),
    "Rime Fang": _m("FROST", 65, 95, 15, "A freezing bite. May chill the foe.", status=("chill", 10)),
    "Frost Beam": _m("FROST", 90, 100, 10, "A beam of ice. May chill the foe.", status=("chill", 10)),
    "Ice Hammer": _m("FROST", 100, 90, 10, "Pounds with a fist of ice."),
    "Glacier Storm": _m("FROST", 110, 75, 5, "A howling blizzard. Never misses in snow.", status=("chill", 20),
                        sure=("snow",)),
    "Hail Call": _m("FROST", 0, None, 5, "Brings a snowfall for five turns.", weather="snow"),
    # BUG
    "Bug Bite": _m("BUG", 50, 100, 25, "Bites with tough mandibles."),
    "Silk Shot": _m("BUG", 0, 95, 30, "Sticky silk sharply lowers the foe's Speed.", foe_stat={"spd": -2}),
    "Swarm Sting": _m("BUG", 65, 100, 20, "A stinger jab. May poison.", status=("poison", 20)),
    "Glow Beam": _m("BUG", 75, 100, 15, "A beam of bioluminescent light."),
    "Molt": _m("BUG", 0, None, 10, "Sheds its shell. Restores HP and raises Defense.", heal=0.35,
               self_stat={"def": 1}),
    "Scissor Strike": _m("BUG", 80, 100, 15, "Slashes with scissor-like claws. High critical ratio.", crit=True),
    "Great Horn": _m("BUG", 110, 85, 10, "Rams with a mighty horn."),
    # TOXIC
    "Acid Spit": _m("TOXIC", 40, 100, 30, "A splash of acid. May lower Defense.", foe_stat={"def": -1},
                    stat_chance=20),
    "Toxic Fang": _m("TOXIC", 50, 100, 25, "A venomous bite. May poison.", status=("poison", 30)),
    "Toxic Mist": _m("TOXIC", 0, 90, 20, "A poisonous mist.", status=("poison", 100)),
    "Sludge Toss": _m("TOXIC", 65, 100, 20, "Hurls toxic sludge. May poison.", status=("poison", 20)),
    "Corrode": _m("TOXIC", 0, 100, 20, "Acid eats at the foe's armour. Sharply lowers Defense.",
                  foe_stat={"def": -2}),
    "Venom Lance": _m("TOXIC", 90, 100, 10, "A spear of venom. May poison.", status=("poison", 20)),
    "Smog Burst": _m("TOXIC", 110, 80, 5, "A choking blast of smog. May poison.", status=("poison", 30)),
    # BRAWL
    "Jab": _m("BRAWL", 40, 100, 30, "A quick, light punch."),
    "Low Sweep": _m("BRAWL", 55, 100, 20, "Sweeps the foe's legs. Lowers Speed.", foe_stat={"spd": -1}),
    "Palm Strike": _m("BRAWL", 65, 100, 20, "A sharp open-palm strike. High critical ratio.", crit=True),
    "Power Up": _m("BRAWL", 0, None, 20, "Flexes. Raises Attack and Defense.", self_stat={"atk": 1, "def": 1}),
    "Brick Smash": _m("BRAWL", 80, 100, 15, "A karate chop that can break bricks."),
    "Uppercut": _m("BRAWL", 90, 95, 10, "A rising punch to the chin."),
    "Fury Rush": _m("BRAWL", 120, 100, 5, "An all-out flurry. Lowers the user's Defense.",
                    self_stat={"def": -1}),
    # METAL
    "Metal Claw": _m("METAL", 50, 95, 30, "Steel claws. May raise the user's Attack.", self_stat={"atk": 1},
                     self_chance=20),
    "Iron Wall": _m("METAL", 0, None, 15, "Turns the body to iron. Sharply raises Defense.", self_stat={"def": 2}),
    "Gear Grind": _m("METAL", 70, 100, 15, "Grinds the foe between spinning gears."),
    "Steel Wing": _m("METAL", 70, 90, 20, "Strikes with wings of steel. May raise Defense.", self_stat={"def": 1},
                     self_chance=20),
    "Chrome Beam": _m("METAL", 85, 100, 10, "A dazzling beam of polished light."),
    "Iron Bash": _m("METAL", 100, 90, 10, "A full-weight slam of solid iron."),
    "Meteor Smash": _m("METAL", 115, 85, 5, "Smashes down like a meteor. May raise Attack.",
                       self_stat={"atk": 1}, self_chance=20),
    # SHADE
    "Shadow Bite": _m("SHADE", 55, 100, 25, "A bite from the shadows."),
    "Dread Gaze": _m("SHADE", 0, 100, 20, "A terrifying stare. Sharply lowers Defense.", foe_stat={"def": -2}),
    "Feint Strike": _m("SHADE", 60, None, 20, "A sly attack that never misses."),
    "Dusk Slash": _m("SHADE", 70, 100, 15, "Slashes from the shadows. High critical ratio.", crit=True),
    "Night Prowl": _m("SHADE", 80, 100, 15, "Strikes unseen. Much stronger at night.", boost={"night": 1.4}),
    "Void Pulse": _m("SHADE", 90, 100, 10, "A pulse from the void."),
    "Umbral Rend": _m("SHADE", 120, 90, 5, "Power stolen from the Umbral Shard. High critical ratio.", crit=True),
    # MYSTIC
    "Mind Spark": _m("MYSTIC", 50, 100, 25, "A spark of psychic light."),
    "Charm Song": _m("MYSTIC", 0, 100, 20, "A sweet song that sharply lowers the foe's Attack.", foe_stat={"atk": -2}),
    "Lullaby": _m("MYSTIC", 0, 60, 15, "A soothing song that induces sleep.", status=("sleep", 100)),
    "Calm Focus": _m("MYSTIC", 0, None, 20, "Raises Attack and Defense.", self_stat={"atk": 1, "def": 1}),
    "Psy Wave": _m("MYSTIC", 70, 100, 15, "A ripple of mental force."),
    "Moon Ray": _m("MYSTIC", 80, 100, 15, "A ray of moonlight. Stronger at night.", boost={"night": 1.4}),
    "Prism Beam": _m("MYSTIC", 90, 100, 10, "A beam split into every colour."),
    "Starfall": _m("MYSTIC", 100, 90, 10, "Calls down falling stars."),
    "Aether Lance": _m("MYSTIC", 130, 90, 5, "A lance of pure aether. Legendary power."),
    # SPIRIT
    "Chill Touch": _m("SPIRIT", 40, 100, 30, "An icy, ghostly touch. May paralyze.", status=("para", 10)),
    "Curse Wail": _m("SPIRIT", 0, 100, 15, "A haunting wail. Lowers the foe's Attack and Defense.",
                     foe_stat={"atk": -1, "def": -1}),
    "Phantom Claw": _m("SPIRIT", 65, 100, 20, "Claws from beyond. High critical ratio.", crit=True),
    "Soul Drain": _m("SPIRIT", 70, 100, 15, "Siphons the foe's life force.", drain=0.5),
    "Hex Bolt": _m("SPIRIT", 75, 100, 15, "A cursed bolt of ghostly energy."),
    "Haunt": _m("SPIRIT", 90, 100, 10, "Strikes from every direction at once. Stronger in fog.", boost={"fog": 1.3}),
    "Spectral Storm": _m("SPIRIT", 110, 85, 5, "A storm of wailing spirits."),
    "Mist Shroud": _m("SPIRIT", 0, None, 5, "Covers the field in thick fog for five turns.", weather="fog"),
    # DRAKE
    "Drake Breath": _m("DRAKE", 60, 100, 20, "Draconic breath. May paralyze.", status=("para", 30)),
    "Scale Shield": _m("DRAKE", 0, None, 15, "Hardens its scales. Raises Attack and Defense.",
                       self_stat={"atk": 1, "def": 1}),
    "Drake Claw": _m("DRAKE", 80, 100, 15, "Slashes with sharp claws."),
    "Drake Pulse": _m("DRAKE", 90, 100, 10, "A shockwave from a draconic roar."),
    "Drake Fury": _m("DRAKE", 120, 90, 5, "A wild rampage. The user takes some recoil.", recoil=0.25),
}

# Learn ladders per type: (level, move)
LADDERS = {
    "NORMAL": [(1, "Tackle"), (3, "Growl"), (9, "Quick Strike"), (17, "Headbutt"), (24, "Rally Cry"),
               (30, "Body Slam"), (44, "Mega Impact")],
    "FIRE": [(1, "Ember"), (11, "Flame Fang"), (18, "Scorch Haze"), (23, "Flare Dash"), (29, "Blaze Burst"),
             (35, "Solar Call"), (40, "Heat Wave"), (48, "Pyroclasm")],
    "WATER": [(1, "Splash Shot"), (9, "Aqua Jet"), (14, "Bubble Spray"), (20, "Aqua Veil"), (25, "Whirlpool"),
              (31, "Tide Crash"), (35, "Raincall"), (41, "Hydro Lance"), (50, "Tsunami")],
    "GRASS": [(1, "Vine Lash"), (8, "Sap Drain"), (13, "Spore Puff"), (18, "Razor Leaf"), (23, "Leaf Shield"),
              (28, "Root Grip"), (34, "Thorn Storm"), (42, "Petal Blizzard"), (50, "Solar Burst")],
    "VOLT": [(1, "Spark"), (10, "Static Wave"), (15, "Arc Lash"), (21, "Charge Up"), (27, "Volt Bolt"),
             (35, "Thunderhead"), (39, "Volt Rush"), (47, "Thunderclap")],
    "STONE": [(1, "Pebble Toss"), (9, "Rock Throw"), (15, "Stone Wall"), (22, "Rock Slide"),
              (30, "Crystal Spear"), (39, "Stone Edge"), (48, "Boulder Crush")],
    "EARTH": [(1, "Mud Slap"), (10, "Sand Veil"), (16, "Mud Bomb"), (24, "Burrow Strike"), (33, "Dust Storm"),
              (37, "Quake"), (49, "Fault Line")],
    "GALE": [(1, "Gust"), (8, "Feather Dart"), (13, "Tailwind"), (17, "Wing Slice"), (25, "Air Blade"),
             (32, "Dive Bomb"), (40, "Cyclone"), (48, "Tempest")],
    "FROST": [(1, "Frost Breath"), (10, "Ice Shard"), (15, "Snow Veil"), (21, "Rime Fang"), (30, "Frost Beam"),
              (35, "Hail Call"), (40, "Ice Hammer"), (48, "Glacier Storm")],
    "BUG": [(1, "Bug Bite"), (6, "Silk Shot"), (13, "Swarm Sting"), (19, "Glow Beam"), (26, "Molt"),
            (31, "Scissor Strike"), (45, "Great Horn")],
    "TOXIC": [(1, "Acid Spit"), (8, "Toxic Fang"), (13, "Toxic Mist"), (19, "Sludge Toss"), (26, "Corrode"),
              (33, "Venom Lance"), (46, "Smog Burst")],
    "BRAWL": [(1, "Jab"), (8, "Low Sweep"), (15, "Palm Strike"), (21, "Power Up"), (28, "Brick Smash"),
              (36, "Uppercut"), (47, "Fury Rush")],
    "METAL": [(1, "Metal Claw"), (12, "Iron Wall"), (18, "Gear Grind"), (24, "Steel Wing"), (32, "Chrome Beam"),
              (40, "Iron Bash"), (50, "Meteor Smash")],
    "SHADE": [(1, "Shadow Bite"), (9, "Dread Gaze"), (15, "Feint Strike"), (21, "Dusk Slash"),
              (29, "Night Prowl"), (37, "Void Pulse"), (52, "Umbral Rend")],
    "MYSTIC": [(1, "Mind Spark"), (9, "Charm Song"), (14, "Lullaby"), (19, "Calm Focus"), (24, "Psy Wave"),
               (30, "Moon Ray"), (37, "Prism Beam"), (45, "Starfall")],
    "SPIRIT": [(1, "Chill Touch"), (9, "Curse Wail"), (15, "Phantom Claw"), (21, "Soul Drain"), (27, "Hex Bolt"),
               (35, "Mist Shroud"), (38, "Haunt"), (49, "Spectral Storm")],
    "DRAKE": [(1, "Drake Breath"), (14, "Scale Shield"), (24, "Drake Claw"), (36, "Drake Pulse"),
              (50, "Drake Fury")],
}

# a short label for menus
def move_kind(mv):
    if mv["power"] > 0:
        return "Attack"
    if mv.get("weather"):
        return "Weather"
    if mv.get("heal"):
        return "Healing"
    return "Status"
