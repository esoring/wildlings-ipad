"""Who one meets and how strong they are; puts battles together."""
import random

from . import clock, settings
from .battle.core import Battle, Team
from .battle.rules import GAUGE
from .creature import MAX_LEVEL, RARE_CHANCE, Creature
from .data import habitats
from .data.species import LEGENDARY, SPECIES, evo_by_level

# species that behave in a certain way; the rest go by their type
TEMPER = {
    "fierce": {"Joeyjab", "Beetlit", "Dunefin", "Gargoling", "Magmite", "Hissling", "Stinglet", "Cinderwing", "Mantling", "Webbit", "Pinchell", "Runeguard", "Frostling"},
    "shy": {"Fawnlet", "Fennik", "Squirmlet", "Fluffin", "Starlet", "Glimmlet", "Trillet", "Frostail", "Budlet", "Nibbit", "Sphinkit", "Zephyrling", "Lumimote", "Aurorfox", "Emberkit", "Sproutle", "Puddlet"},
    "curious": {"Whiskit", "Boltpup", "Ottide", "Pupseal", "Pengwee", "Rascoon", "Magpix", "Snowpuff", "Chimlet", "Croakle", "Zapling", "Glitchit", "Peeplet", "Duskit"},
}
NIGHT_FOLK = {"Hootle", "Gloomoth", "Webbit", "Lumimote", "Duskit", "Wispur", "Echowing", "Maskling", "Grimstump", "Gargoling", "Starlet", "Rascoon", "Glimmlet"}


def progress(st):
    """Finished chapters of the three stories, 0 to 24, and a little more after the finale."""
    n = sum(1 for k, v in st.steps.items() if v == "done" and len(k) == 2 and k[0] in "ABC")
    return n + (3 if st.has("finale") else 0)


def target_level(st):
    return 6 + 1.6 * progress(st)


def level_cap(st):
    """With the challenge rule nobody grows beyond the next Warden."""
    return int(target_level(st)) + 3 if "level_cap" in st.rules else MAX_LEVEL


def usual_level(st, base):
    """Around which level the wild ones of a place are: the land grows with the player, but far places stay stronger."""
    goal = target_level(st)
    base = min(base, goal + 4)              # whoever goes far away early meets strong ones, but no walls
    lv = base + 0.8 * max(0.0, goal - base) - max(0.0, 2.5 - 0.6 * progress(st))       # the first steps are gentle
    if st.has("finale"):
        lv = max(lv, 30 + base * 0.7)
    return int(round(lv))


def deep_level(st, depth):
    """In the Undersong every floor is a level stronger, and the first one is worth the trip at any time."""
    return max(26, int(target_level(st)) - 5) + depth


def wild_level(st, base, rng=random):
    return max(2, usual_level(st, base) + rng.choice((-2, -1, -1, 0, 0, 1, 1, 2)))


def grown(species, level, rng=random, phase="day", chance=0.55):
    """A wild one of this level may already have grown up."""
    for _ in range(3):
        nxt = evo_by_level(species, max(1, level - 3), phase)
        if not nxt or rng.random() > chance:
            break
        species = nxt
    return species


def forced(species, level, boss=False):
    """Trainers' Wildlings always have the form that fits their level."""
    for _ in range(3):
        nxt = evo_by_level(species, level)
        if not nxt and level >= 30:
            r = [e for e in SPECIES[species]["evo"] if e[0] in ("item", "bond", "place", "weather")]
            nxt = r[0][2] if r else None
        if not nxt:
            break
        species = nxt
    return species


def table(zone, phase, weather, season, water=False, hidden=False, depth=0):
    rows = habitats.DEEP[(depth // 5) % 4] if zone == "undersong" else habitats.ZONES.get(zone)
    if not rows:
        return []
    out = []
    for n, w, cond in rows:
        if ("water" in cond) != water or ("hidden" in cond and not hidden):
            continue
        if habitats.holds(cond, phase, weather, season):
            out.append((n, w * (6 if "hidden" in cond else 1)))
    return out


def pick(rows, rng=random):
    t = rng.uniform(0, sum(w for _, w in rows))
    for n, w in rows:
        t -= w
        if t <= 0:
            return n
    return rows[-1][0]


def luck(st, zone=""):
    """How much more often other-coloured ones show up."""
    k = 1.0
    if st.buff_on("rare"):
        k *= 3
    if st.companion == "tamsin":
        k *= 1.5
    if st.events.get("kind") == "shimmer" and st.events.get("zone") == zone:
        k *= 6
    return k


def wild(st, zone, base, phase, weather, season, water=False, hidden=False, depth=0, rng=random):
    rows = table(zone, phase, weather, season, water, hidden, depth)
    if not rows:
        return None
    if st.events.get("kind") == "swarm" and st.events.get("zone") == zone and not water:
        rows = rows + [(st.events["species"], sum(w for _, w in rows) * 0.8)]
    lv = wild_level(st, base, rng) if zone != "undersong" else deep_level(st, depth) + rng.randint(-1, 2)
    sp = grown(pick(rows, rng), lv, rng, phase)
    c = Creature(sp, lv, luck=luck(st, zone), rng=rng)
    if hidden and rng.random() < 0.35:
        for k in rng.sample(range(6), 2):
            c.pot[k] = max(c.pot[k], rng.randint(12, 15))
        c.hp = c.max_hp
    return c


def mood(c, phase, rng=random):
    if phase == "day" and c.species in NIGHT_FOLK and rng.random() < 0.7:
        return "sleepy"
    if phase == "night" and c.species not in NIGHT_FOLK and rng.random() < 0.45:
        return "sleepy"
    from .data.species import family
    base = family(c.species)[0]
    r = rng.random()
    for m, names in TEMPER.items():
        if base in names and r < 0.72:
            return m
    if r < 0.12:
        return "fierce"
    if r < 0.24:
        return "sleepy"
    return "calm"


# ---------------------------------------------------------------- teams
def member(spec, level, ability=None):
    """spec: "Name", ("Name", +2) or a ready Creature."""
    if isinstance(spec, Creature):
        return spec
    n, d = spec if isinstance(spec, tuple) else (spec, 0)
    lv = max(3, int(round(level + d)))
    sp = forced(n, lv) if n not in LEGENDARY else n
    c = Creature(sp, lv, potential=[min(15, 5 + lv // 5)] * 6, smart=True, rare=False)
    c.auto_talents()
    return c


def team(name, look, specs, level, ai=1, talks=None, items=(), crescendo=False):
    return Team(name, [member(s, level) for s in specs], look=look, ai=ai, items=items, talks=talks, crescendo=crescendo)


FRIENDS = {
    # who: (name, look, team, difference in level)
    "pip": ("Pip", "pip", ["Nibbit", "Trillet", "Budlet"], -2),
    "pip_true": ("Pip", "pip_r", ["Magpix", "Duskit", "Maestrill", "Hootle"], 2),
    "tamsin": ("Tamsin", "tamsin", ["Fawnlet", "Hootle", "Mantling"], 0),
    "orrin": ("Orrin", "orrin", ["Chimlet", "Lotlet", "Snowpuff"], 0),
    "rubato": ("Rubato", "rubato", ["Magpix", "Duskit", "Hootle"], 1),
    "juniper": ("Juniper", "juniper_r", ["Boltpup", "Joeyjab"], 1),
    "presto": ("Presto", "presto", ["Zapling", "Whiskit"], 0),
    "largo": ("Largo", "largo", ["Mossnail", "Dillo"], 0),
}


def friend_team(st, who, level=None):
    n, look, specs, d = FRIENDS["pip_true" if who == "pip" and st.has("A8_done") else who]
    best = max((c.level for c in st.party), default=5)
    lv = (level if level is not None else max(best - 1, min(best + 1, target_level(st)))) + d
    size = 2 if lv < 18 else 3
    return Team(n, [member(s, lv) for s in specs[:size]], look=look, ai=2)


def player_team(st):
    return Team(st.name, st.party, look="player", human=True)


def build(st, theirs, friends=(), size=None, kind="trainer", weather="clear", terrain="meadow", **kw):
    """A Battle from foe teams and friends (names from FRIENDS or ready teams)."""
    ours = [player_team(st)] + [f if isinstance(f, Team) else friend_team(st, f) for f in friends]
    if size is None:
        a = 2 if len(ours) > 1 else 1
        b = 2 if len(theirs) > 1 or (a == 2 and len(theirs[0].members) > 1) else 1
        size = (a, b)
    kw.setdefault("xp_target", target_level(st) + 2)
    rules = set(st.rules)
    if st.difficulty == "hard" and kind != "wild":
        for t in theirs:
            t.ai, t.items = min(3, t.ai + 1), t.items or ["Honeycomb"]
    return Battle(ours, theirs, size=size, kind=kind, weather=weather if weather != "none" else "clear", phase=st.phase, terrain=terrain, difficulty=st.difficulty,
                  cap=level_cap(st), harmony=min(GAUGE, st.harmony), buffs=st.active_buffs(), team_xp=settings.opt["team_xp"], no_items="no_items" in rules and kind != "wild",
                  seen={s for s, e in st.dex.items() if e[1]}, **kw)


def prize(teams, st):
    """Coins for beating trainers."""
    k = 1.5 if st.events.get("kind") == "bounty" else 1.0
    return int(k * sum(12 + m.level * 9 for t in teams for m in t.members))


def copy_team(t):
    """A fresh copy, so that a fight can be tried again."""
    n = Team(t.name, [Creature.from_dict(m.to_dict()) for m in t.members], look=t.look, ai=t.ai, human=t.human, wild=t.wild, items=t.items, talks=t.talks, crescendo=t.crescendo)
    for m in n.members:
        m.heal_full()
    return n
