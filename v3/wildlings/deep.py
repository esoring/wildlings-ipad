"""The Undersong, floor by floor: stairs, chests, resting places and the keepers of the deep."""
import random

from . import encounters
from .actors import Prop, Wild
from .creature import Creature
from .script import Stage

KEEPERS = [
    ["Sonarix", "Lumenaut", "Phantorch", "Carillune", "Masquire", "Runeguard"], ["Gargrim", "Cogitron", "Pixelynx", "Volcadon", "Scorpex", "Sphynxar"],
    ["Aurorfox", "Blizzbear", "Tempestral", "Constellar", "Glacimaw", "Emperice"], ["Noctifox", "Auralis", "Dunewyrm", "Ferrox", "Duskstag", "Elderoak", "Abyssurge", "Pyrolynx"],
]
PRIZES = [("Star Syrup", 2), ("Moonlit Orb", 5), ("Shining Star", 1), ("Gold Lump", 1), ("Aria Orb", 1), ("Star Syrup", 4), ("Voice Drops", 2), ("Shining Star", 2)]


def dress(ow):
    """Puts everything on a floor that the player has just reached (the same things after loading a saved game)."""
    a, m, st = ow.area, ow.area.map, ow.state
    rng = random.Random(a.name)
    me = (ow.player.x, ow.player.y)
    used = [me]
    harp = m.free_in(m.start, rng, used)
    used.append(harp)
    ow.props["harp"] = Prop("lyrestone:0", harp[0], harp[1], True, "harp")
    down = m.free_in(m.goal, rng, used)
    used.append(down)
    ow.props["down"] = Prop("stairs:1", down[0], down[1], False, "down")
    if a.depth % 5 == 1 and a.depth > 1:
        c = m.free_in(m.start, rng, used)
        used.append(c)
        ow.props["fire"] = Prop("campfire:0", c[0], c[1], True, "fire")
    rooms = [c for c in m.cells if c not in (m.start, m.goal)] or [m.goal]
    for i in range(1 + (rng.random() < 0.4)):
        c = m.free_in(rng.choice(rooms), rng, used)
        used.append(c)
        ow.props["chest%d" % i] = Prop("chest:0", c[0], c[1], True, "chest%d" % i)
    ow.deep = {"down": down, "keeper": None}
    if a.depth % 5 == 0 and a.name not in st.taken:
        sp = rng.choice(KEEPERS[m.tone])
        c = Creature(sp, encounters.deep_level(st, a.depth) + 5, smart=True, rng=rng, luck=8)
        c.mark = "undersong"
        c.pot = [min(15, p + 5) for p in c.pot]
        w = Wild(down[0], down[1], c, "calm")
        w.busy, w.life = True, 1e9
        w.special = lambda w: ow.run_script(_keeper(ow, w))
        ow.wilds.append(w)
        ow.deep["keeper"] = w
    ow.occupied()


def _keeper(ow, w):
    s = Stage(ow, ow.area.name)
    st = ow.state
    yield from s.tell("*%s* guards the stairs. It does not look angry. It looks as if it wanted to know whether you know your part." % w.c.species)
    i = yield from s.tell("Face the keeper of the deep?", choices=["Yes!", "Not yet"], cancel=1)
    if i:
        return
    box = []
    ow.fight([encounters.Team("", [w.c], wild=True)], [st.companion] if st.companion else (), box.append, size=(2 if st.companion else 1, 1), kind="wild", music="boss", wild=True,
             boss=dict(hp=1.8, shield=2, calm=True, end="%s bows and steps aside."))
    r = yield from s.until(box)
    if r == "lose":
        yield from ow.faint()
        return
    if r not in ("win", "caught"):
        return
    st.taken.add(ow.area.name)
    if w in ow.wilds:
        ow.wilds.remove(w)
    ow.deep["keeper"] = None
    st.bump("keepers")
    if r == "caught":
        yield from ow.new_friends([w.c])
    n, m = PRIZES[(ow.area.depth // 5 - 1) % len(PRIZES)]
    yield from s.tell("The keeper steps aside. Behind it lies something that has been waiting for a long time.")
    yield from s.give(n, m)


def stepped(ow):
    """True if the player has gone down the stairs."""
    d = ow.deep
    if not d or (ow.player.x, ow.player.y) != d["down"] or d["keeper"]:
        return False
    ow.sfx("stairs")
    ow.travel(ow.next_floor(ow.area.depth + 1), 0, 0, "down")
    return True


def harp(ow):
    s = Stage(ow, ow.area.name)
    d = ow.area.depth
    i = yield from s.tell("A harp made of stone. One string leads upwards, back to the daylight. (Depth %d, your record: %d)" % (d, ow.state.records.get("deep", d)), choices=["Back to the daylight", "Go on singing"], cancel=1)
    if i == 0:
        ow.sfx("harp")
        yield from s.wait(0.5)
        from .data.caves import CAVES
        e = CAVES["vault"]["exits"]["down"]

        def go():
            ow.load("vault", e[0], e[1], "down")
        yield from s.fade(go, kind="white", time=0.6)


def fire(ow):
    s = Stage(ow, ow.area.name)
    yield from s.tell("Somebody has left a fire here. Your team moves closer together.")
    ow.state.heal_party()
    ow.sfx("heal")
    yield from s.wait(0.6)
    yield from s.tell("Everybody has rested well. Even the walls hum more softly here.")
