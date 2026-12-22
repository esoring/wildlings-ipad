"""Quick check of the written data: every step of every quest, people, trainers and the names used in scenes, and of reading saved games.

Run:  python tools/check.py        (prints what is wrong; exit code 1 if anything is)
"""
import ast
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((960, 640))

from wildlings import land, living, people_gfx, places, story  # noqa: E402
from wildlings.creature import Creature  # noqa: E402
from wildlings.data.cast import look_of  # noqa: E402
from wildlings.data.folk import FOLK, TRAINERS  # noqa: E402
from wildlings.data.items import ITEMS  # noqa: E402
from wildlings.data.region import ZONES  # noqa: E402
from wildlings.data.species import SPECIES  # noqa: E402
from wildlings.game import Game  # noqa: E402
from wildlings.scenes.entry import TextEntry  # noqa: E402
from wildlings.state import State  # noqa: E402

bad = []


def wrong(*a):
    bad.append(" ".join(str(x) for x in a))


def free(m, x, y):
    """None if somebody can stand there."""
    a = places.area(m)
    if not a.map.inside(x, y):
        return "outside"
    return "solid" if a.map.is_solid(x, y) else "water" if a.map.is_water(x, y) else None


def quests():
    st = State("Kit")
    for q in story.QUESTS.values():
        for i, s in enumerate(q.steps):
            who = "%s step %d:" % (q.id, i)
            try:
                at = s.at(st) if callable(s.at) else s.at
                if at:
                    places.spot(at)
                k = s.on[0]
                if k not in ("talk", "enter", "step", "still", "auto", "use", "until"):
                    wrong(who, "unknown trigger", k)
                for w in s.on[1].split("|") if k in ("use", "step", "still") and s.on[1] != "deep" else ():
                    xy = ",".join(w.split(",")[:2])
                    places.spot(xy if ":" in xy else "%s:%s" % (s.base, xy))
                if k == "enter" and s.on[1] in places.CAVES and s.on[1] in ZONES:
                    wrong(who, "a cave and a zone are both called", s.on[1])
                if k == "enter" and s.on[1] not in places.PLACES and s.on[1] not in land.world().head.get("zones", ()):
                    places.area(s.on[1])
                if k == "talk" and s.on[1] not in FOLK and not any(c.split("#")[0].split()[0] == s.on[1] for c in s.cast):
                    wrong(who, "nobody is called", s.on[1])
            except Exception as e:
                wrong(who, repr(e))
                continue
            for c in s.cast + ["%s %s" % (p.split()[0], p.split()[2]) for p in s.props]:
                w = c.split()
                m, x, y = places.spot(w[1] if ":" in w[1] else "%s:%s" % (s.base, w[1]))
                f = free(m, x, y)
                if f and c in s.cast and not (f == "water" and "mon=" in c):
                    wrong(who, c, "stands on something", f)
            for c in s.cast:
                o = dict(e.split("=", 1) for e in c.split()[2:] if "=" in e)
                if "mon" in o:
                    if o["mon"] not in SPECIES:
                        wrong(who, "unknown Wildling", o["mon"])
                elif (o.get("look") or look_of(c.split()[0].split("#")[0])) not in people_gfx._index:
                    wrong(who, "no picture for", c)
            for p in s.props:
                k = p.split()[1]
                if not k.startswith("chime:") and not land.things.exists(k):
                    wrong(who, "no picture for", k)


def scenes():
    """Names of things and Wildlings in the calls of the story."""
    d = os.path.join(HERE, "wildlings", "story")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".py"):
            continue
        for n in ast.walk(ast.parse(open(os.path.join(d, f), encoding="utf-8").read())):
            if not isinstance(n, ast.Call):
                continue
            name = getattr(n.func, "attr", getattr(n.func, "id", ""))
            arg = [a.value if isinstance(a, ast.Constant) else [e.value for e in a.elts if isinstance(e, ast.Constant)] if isinstance(a, ast.List) else None for a in n.args]
            at = "%s:%d" % (f, n.lineno)
            if name in ("give", "take") and arg and isinstance(arg[0], str) and arg[0] not in ITEMS:
                wrong(at, "unknown item", arg[0])
            if name in ("gift", "Creature", "see") and arg and isinstance(arg[0], str) and arg[0] not in SPECIES:
                wrong(at, "unknown Wildling", arg[0])
            if name == "critter" and isinstance(arg[1], str) and arg[1] not in SPECIES:
                wrong(at, "unknown Wildling", arg[1])
            if name in ("team", "warden"):
                specs = arg[1] if name == "team" else arg[2]
                for s in specs if isinstance(specs, list) else ():
                    if s not in SPECIES:
                        wrong(at, "unknown Wildling", s)
            if name == "prop" and isinstance(arg[1], str) and not arg[1].startswith("chime:") and not land.things.exists(arg[1]):
                wrong(at, "no picture for", arg[1])


def folk():
    for k, w in FOLK.items():
        for t, (m, d, r) in w["spots"].items():
            n, x, y = places.spot(m)
            f = free(n, x, y)
            if f:
                wrong(k, t, m, "stands on something", f)
    for k, (x, y, d, x2, y2) in living.trainer_spots().items():
        for tx, ty in ((x, y), (x2, y2)) if len(TRAINERS[k]) > 8 else ((x, y),):
            f = free("world", tx, ty)
            if f:
                wrong("trainer", k, tx, ty, "stands on something", f)
        z = places.area("world").zone(x, y)
        if z in places.PLACES:
            wrong("trainer", k, "is in town:", z)


def saves():
    """A saved game comes back whole; a file that is something else is refused."""
    st = State("Zoë")
    st.party = [Creature("Emberkit", 9)]
    st.set("map")
    text = json.dumps(st.to_dict())
    back = State.read(text, 2)
    if not back or back.slot != 2 or {**back.to_dict(), "saved": 0} != {**json.loads(text), "saved": 0}:
        wrong("a saved game changes when it is read")
    for other in ("", "hello", "[]", "3", "{}", text[:-9], text.replace("Emberkit", "Nobody"), text.replace('"version": 3', '"version": 2'), '{"version": 3, "party": 7}'):
        if State.read(other, 1):
            wrong("this is taken for a saved game:", other[:60])
    st = State()
    if places.known(st) != 0:
        wrong("the map is known before the first step")
    st.explore(152, 104, 38)
    if places.known(st) != 100:
        wrong("the whole map counts as", places.known(st), "percent")


def entry():
    """Backspace clears a name without leaving the window; pressed later, on the empty field, it goes back."""
    g, out = Game(headless=True), []
    g.push(TextEntry(g, "Name", "Kit"), out.append)
    e = g.top
    for i in range(6):
        e.act("b")
        e.update(0.1)
    if out or e.value:
        wrong("clearing a name leaves the window")
    e.update(1.0)
    e.act("b")
    if out != [None]:
        wrong("Backspace on an empty name does not go back")


if __name__ == "__main__":
    story.load_all()
    land.world()
    people_gfx.portrait("pip")
    quests()
    scenes()
    folk()
    saves()
    entry()
    print("\n".join(bad) or "everything is fine: %d quests, %d people" % (len(story.QUESTS), len(FOLK)))
    sys.exit(bool(bad))
