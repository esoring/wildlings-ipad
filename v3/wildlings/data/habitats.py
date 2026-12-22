"""Where Wildlings live. One entry: name, how common, then the conditions that must hold.

Conditions: day, night, dusk (morning or evening), rain, storm, snow, fog, sunny, sand, ash; spring, summer, autumn, winter;
water (swims in open water), hidden (only where the grass rustles)."""

ZONES = {
    "strand": "Bubblop 8; Gullip 8 day; Pinchell 6; Peeplet 5 day; Fluffin 3; Starlet 5 night; Jellop 7 water; Bubblop 6 water; Pupseal 3 water winter; Puddlet 1 hidden; Ottide 3 water",
    "allegro": "Fluffin 9; Peeplet 8 day; Nibbit 8; Squirmlet 7 day; Budlet 6; Whiskit 5; Hootle 6 night; Gloomoth 4 night; Trillet 2 spring; Trillet 2 hidden; Zapling 3 storm; Croakle 5 rain; Snowpuff 5 winter; Emberkit 1 hidden summer",
    "murmurwood": "Squirmlet 7 day; Beetlit 7; Mossnail 7; Shroomp 6; Fawnlet 6 day; Hootle 7 night; Gloomoth 7 night; Webbit 5 night; Lumimote 4 night; Budlet 4; Sproutle 1 hidden; Mossnail 4 rain; Frostling 7 winter; Snowpuff 6 winter; Chimlet 1 hidden",
    "cantor": "Fawnlet 7 day; Lumimote 6 night; Grimstump 3 night; Mantling 6 day; Mossnail 6; Shroomp 6; Hootle 5 night; Duskit 4 night; Skimmerix 1 hidden; Budlet 5 spring; Sproutle 1 hidden; Trillet 3 day",
    "legato": "Croakle 8; Gullip 6 day; Lotlet 5; Budlet 5; Padshell 6; Puddlet 1 hidden; Skimmerix 2 day; Ottide 7 water; Padshell 6 water; Bubblop 7 water; Lotlet 4 water; Pupseal 4 water winter; Starlet 4 night water; Zapling 3 storm",
    "andante": "Whiskit 7; Nibbit 6; Fawnlet 5 day; Plugbug 6; Zapling 5; Zapling 6 storm; Trillet 4 day; Magpix 4; Joeyjab 5 day; Rascoon 6 night; Hootle 5 night; Snowpuff 5 winter; Fluffin 5; Ottide 5 water",
    "quaver": "Webbit 6; Mantling 6 day; Gloomoth 6 night; Duskit 5 night; Rascoon 6; Shroomp 6; Beetlit 6; Puffume 4; Wispur 5 night; Wispur 5 fog; Chimlet 2; Hootle 4 night; Hissling 3; Glimmlet 2 hidden; Croakle 5 water",
    "highsong": "Dillo 6 day; Pebblit 8; Joeyjab 7; Magpix 5; Zephyrling 2; Cogling 3; Peeplet 5 day; Hootle 5 night; Maskling 3 night; Zapling 4; Snowpuff 5 winter; Pebblit 4 hidden; Bubblop 5 water",
    "mirewater": "Croakle 9; Hissling 7; Oozlet 6; Padshell 7; Puffume 5; Wispur 6 night; Wispur 6 fog; Mossnail 6; Lotlet 5; Skimmerix 2 day; Webbit 4 night; Croakle 6 water; Padshell 6 water; Oozlet 5 water; Runeguard 1 hidden fog",
    "lull": "Fluffin 7; Whiskit 5; Boltpup 5; Fawnlet 6 day; Budlet 5; Trillet 5 day; Plugbug 5; Zapling 4; Joeyjab 4; Rascoon 5 night; Lumimote 5 night; Snowpuff 6 winter; Beetlit 5; Emberkit 1 hidden; Croakle 5 water",
    "siren": "Bubblop 7; Pinchell 7; Gullip 7 day; Starlet 6 night; Glimmlet 3 night; Jellop 7 water; Pupseal 5 water; Ottide 5 water; Bubblop 5 water; Starlet 4 water night; Fennik 3 day; Puddlet 1 hidden",
    "southroad": "Boltpup 6; Rascoon 5; Magpix 6; Mantling 5 day; Croakle 5; Zapling 5; Nibbit 4; Salamini 4 day; Duskit 4 night; Glitchit 2 night; Ottide 7 water; Bubblop 5 water; Snowpuff 5 winter; Emberkit 1 hidden",
    "russet": "Duskit 5; Fawnlet 6; Chimlet 4; Mantling 5 day; Grimstump 5 night; Maskling 5 night; Nuggit 4; Webbit 5; Magpix 5; Beetlit 5; Rascoon 5; Hootle 5 night; Mossnail 4 rain; Snowpuff 6 winter; Runeguard 1 hidden; Gargoling 2 night; Croakle 5 water",
    "tacet": "Fennik 7; Cactling 7; Stinglet 7; Gecklet 6 day; Dillo 5; Sphinkit 2; Dunefin 3; Dunefin 4 sand; Maskling 5 night; Wispur 4 night; Echowing 4 night; Dunefin 2 hidden; Sphinkit 2 hidden",
    "crescendo": "Magmite 7; Salamini 7; Cinderwing 5; Coalump 6; Puffume 5; Emberkit 1 hidden; Gargoling 4 night; Nuggit 4; Cinderwing 5 ash; Stinglet 3",
    "cinder": "Salamini 5; Cinderwing 5; Joeyjab 6; Gullip 6 day; Cactling 5; Boltpup 5; Glimmlet 4 night; Pinchell 5; Starlet 4 night; Glitchit 3 night; Jellop 6 water; Pinchell 5 water; Pupseal 5 water; Magmite 2",
    "tremolo": "Frostling 7; Snowpuff 7; Frostail 5; Flurrkin 6; Hootle 4 night; Pebblit 4; Pengwee 4; Flurrkin 5 snow; Aurorfox 1 hidden night; Pengwee 8 water; Pupseal 7 water; Zephyrling 3",
    "fermata": "Starlet 7 night; Pinchell 7; Gullip 6 day; Glimmlet 5 night; Bubblop 6; Pupseal 6 water; Jellop 7 water; Ottide 5 water; Starlet 5 water; Glitchit 3 night; Lotlet 4",
    "palmsong": "Gullip 6 day; Skimmerix 4 day; Pinchell 6; Zephyrling 4; Fennik 4; Budlet 4; Glimmlet 5 night; Lumimote 4 night; Trillet 3 day; Jellop 6 water; Starlet 6 water; Pupseal 4 water; Aurorfox 1 hidden",
    "refrain": "Lumimote 6; Starlet 6 night; Hootle 5 night; Runeguard 3; Glimmlet 5; Chimlet 6; Zephyrling 5; Trillet 5 day; Lotlet 4; Jellop 5 water; Starlet 6 water; Pupseal 5 water",
    "hermit": "Zephyrling 6; Grimstump 5 night; Maskling 5 night; Runeguard 2; Dillo 5 day; Sphinkit 3; Joeyjab 5 day; Gullip 5 day; Jellop 6 water; Pupseal 6 water",
    "driftglass": "Crystite 5; Glimmlet 6 night; Starlet 6 night; Gullip 6 day; Pinchell 6; Skimmerix 3 day; Bubblop 5; Jellop 6 water; Starlet 5 water; Pupseal 5 water",
    "sea": "Jellop 7 water; Bubblop 6 water; Pupseal 5 water; Starlet 5 water night; Ottide 4 water; Pengwee 2 water winter; Pinchell 2",
    # caves
    "echo_hollow": "Echowing 9; Pebblit 8; Molekin 6; Crystite 2; Glimmlet 1 hidden",
    "glasswind": "Frostling 8; Echowing 6; Crystite 5; Frostail 5; Nuggit 5; Flurrkin 3",
    "summit": "Flurrkin 7; Frostail 6; Zephyrling 5; Snowpuff 6; Aurorfox 1 night; Pengwee 3",
    "mine": "Nuggit 8; Molekin 7; Pebblit 7; Cogling 5; Coalump 5; Glimmlet 3; Echowing 5",
    "crescendo_in": "Magmite 8; Salamini 7; Coalump 7; Cinderwing 5; Emberkit 1",
    "quiet_house": "Cogling 6; Glitchit 5; Maskling 5; Duskit 5",
    "underhall": "Maskling 6; Gargoling 6; Sphinkit 5; Stinglet 5; Wispur 6; Runeguard 2",
    "spire_a": "Cogling 6; Glitchit 6; Gargoling 5; Wispur 4", "spire_b": "Cogling 6; Glitchit 6; Gargoling 5; Duskit 4", "spire_c": "Glitchit 4",
    "vault": "Runeguard 5; Chimlet 6; Gargoling 6; Maskling 5",
    "grotto_falls": "Lotlet 6; Glimmlet 5; Croakle 6; Echowing 4", "grotto_strand": "Starlet 6; Pinchell 7; Crystite 4",
    "grotto_tomb": "Sphinkit 6; Maskling 6; Gargoling 5", "grotto_den": "Snowpuff 6; Frostail 6; Frostling 6; Aurorfox 1",
    "grotto_drift": "Crystite 7; Starlet 6; Glimmlet 6", "grotto_fen": "Hissling 6; Wispur 6; Oozlet 6",
    "roof": "Gargoling 7; Starlet 6 night; Hootle 6 night; Peeplet 5 day; Magpix 6; Duskit 5 night; Flurrkin 4; Gargrim 1 night",
    "refrain_in": "Lumimote 5; Chimlet 5; Runeguard 4",
}
DEEP = [       # the Undersong, by depth
    "Echowing 6; Crystite 6; Glimmlet 6; Wispur 6; Chimlet 5; Maskling 5; Runeguard 3",
    "Gargoling 6; Cogling 5; Glitchit 6; Magmite 6; Coalump 6; Stinglet 5; Sphinkit 4; Dunefin 3",
    "Frostail 6; Snowpuff 5; Flurrkin 6; Zephyrling 5; Starlet 6; Runeguard 4; Frostling 6",
    "Duskit 6; Lumimote 5; Dunefin 5; Nuggit 5; Skimmerix 4; Runeguard 4; Sphinkit 5; Grimstump 5; Emberkit 1; Puddlet 1; Sproutle 1",
]
FISH = {       # what bites, by zone kind: name, weight, conditions
    "lake": "Bubblop 7; Ottide 5; Croakle 6; Lotlet 3; Padshell 5; Starlet 2 night; Puddlet 1",
    "sea": "Bubblop 6; Jellop 6; Pinchell 5; Pupseal 4; Starlet 4 night; Ottide 3; Puddlet 1",
    "marsh": "Croakle 7; Oozlet 6; Padshell 6; Hissling 2; Lotlet 3",
    "ice": "Pengwee 7; Pupseal 7; Bubblop 4; Starlet 2 night",
}
SEASON_WORDS = ("spring", "summer", "autumn", "winter")


def _parse(s):
    out = []
    for part in s.split(";"):
        w = part.split()
        out.append((w[0], float(w[1]), tuple(w[2:])))
    return out


ZONES = {k: _parse(v) for k, v in ZONES.items()}
DEEP = [_parse(v) for v in DEEP]
FISH = {k: _parse(v) for k, v in FISH.items()}


def holds(words, phase, weather, season):
    """Do the conditions hold? (water and hidden are looked at by the caller)"""
    for w in words:
        if w in ("water", "hidden"):
            continue
        if w in SEASON_WORDS:
            ok = SEASON_WORDS[season] == w
        elif w == "day":
            ok = phase in ("day", "dawn", "dusk")
        elif w == "night":
            ok = phase in ("night", "dusk")
        elif w == "dusk":
            ok = phase in ("dawn", "dusk")
        elif w == "rain":
            ok = weather in ("rain", "storm")
        else:
            ok = weather == w
        if not ok:
            return False
    return True


def places_of(species):
    """Zones where a species can be met: [(zone, conditions)]."""
    out = []
    for z, rows in ZONES.items():
        w = [r[2] for r in rows if r[0] == species]
        if w:
            out.append((z, min(w, key=len)))
    return out
