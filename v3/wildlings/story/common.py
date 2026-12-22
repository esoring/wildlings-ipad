"""What several chapters share: Rubato's entrances and exits, Pip's pencils, duels with Wardens."""
import random

from .. import encounters
from ..data.cast import CAST
from ..data.region import PLACES


def ally(s):
    """The friend at the player's side, as a battle wants it."""
    return [s.st.companion] if s.st.companion else []


def warden(s, who, specs, n=3, d=2, line=None, **kw):
    """The duel for a Chime. It has to be won, but one may come back later: then the step returns "stay"."""
    t = s.team(who, specs[:n + bool(ally(s))], d, ai=3, crescendo=True)
    before = [(CAST[who][0], who, line)] if line else ()
    r = yield from s.battle([t], ally(s), music="boss", before=before, **kw)
    if r != "win":
        return False
    s.rep("wardens", 20)
    return True


def tile(ow, x, y):
    """A tile of the present map, written as a spot."""
    return "%s:%d,%d" % (ow.area.name, x - ow.area.off[0], y - ow.area.off[1])


# ---------------------------------------------------------------- friends who are elsewhere
def apart(s, why=None, to=None, everybody=False):
    """Pip stays behind. She always has a reason, and always just before Rubato appears. everybody: other friends wait as well.
    Returns True if Pip has said goodbye."""
    st, ow = s.st, s.ow
    who = st.companion
    if not who or who != "pip" and not everybody:
        return False
    f = ow.friend
    at = (f.x, f.y) if f and not f.hidden else (ow.player.x, ow.player.y)
    st.memory["away"] = who
    st.companion = ""
    ow.new_friend()
    if who != "pip" or not why:
        s.game.toast("%s waits for you" % CAST[who][0], "This part you do alone.", "team", "teal", None)
        return False
    p = s.spawn("pip", tile(ow, *at))
    p.ghost = True
    p.face(ow.player.x, ow.player.y)
    yield from s.say("pip", *([why] if isinstance(why, str) else why), mood="smirk")
    if to:
        yield from s.walk("pip", to, run=True)
    yield from s.vanish("pip")
    return True


def together(s, txt=None):
    """... and comes back afterwards."""
    st, ow = s.st, s.ow
    who = st.memory.pop("away", None)
    if not who or st.companion:
        return
    if who == "pip" and txt:
        p, m = ow.player, ow.area.map
        spot = next(((x, y) for r in (5, 4, 3, 2, 1) for x, y in ((p.x + r, p.y), (p.x - r, p.y), (p.x, p.y + r), (p.x, p.y - r))
                     if m.inside(x, y) and not m.is_solid(x, y) and not m.is_water(x, y) and m.path((x, y), (p.x, p.y), 300)), (p.x, p.y))
        s.spawn("pip", tile(ow, *spot))
        s.emote("pip", "!")
        yield from s.approach("pip", "player", run=True)
        yield from s.talk(txt)
        s.remove("pip")
    st.companion = who
    ow.new_friend()


# ---------------------------------------------------------------- Rubato
TEAM = ["Magpix", "Duskit", "Maskling", "Whiskit", "Wispur"]


def rubato(s, n, extra=None, d=1, **kw):
    """Rubato's team: n members, the last one is always the Magpix; extra: what belongs to today's disguise."""
    names = TEAM[1:n - bool(extra)] + ([extra] if extra else []) + ["Magpix"]
    return s.team("rubato", names[-n:], d, ai=3, **kw)


def appears(s, at, d="down"):
    """Rubato, in a puff of smoke."""
    s.spawn("rubato", at, d)
    a = s.actor("rubato")
    x, y = a.pixel()
    s.ow.puff(x, y - 30, 16)
    a.hop = 0.34
    s.sfx("poof")
    s.music("duel")
    yield from s.wait(0.6)


def glides(s, line=None):
    """... and gone."""
    if line:
        yield from s.say("rubato", line, mood="happy")
    s.pose("rubato", "wave", 0.8)
    yield from s.wait(0.6)
    s.hop("rubato")
    yield from s.wait(0.2)
    yield from s.poof("rubato")
    s.music(None)


def round_over(s, won, town):
    """Who gets the Chime of a town. Nothing is lost for ever: with every round you win, Rubato returns a lost one."""
    st = s.st
    lost = st.memory.setdefault("stolen", [])
    if not won:
        st.chimes.append(town)               # earned from the Warden all the same, so the world treats it as won
        lost.append(town)
        s.point(False)
        yield from s.tell("Rubato has the Chime of *%s*. For now." % PLACES[town]["name"])
        return
    s.point(True)
    yield from s.chime(town)
    if lost:
        old = lost.pop(0)
        yield from s.say("rubato", "And because a wager is a wager: this one here you lent me the other day. I have polished it.", mood="smirk")
        yield from s.chime(old)


def crowd(s, spots):
    """People who only stand around: [("noble", "4,8", "right"), ...]"""
    for i, (look, at, d) in enumerate(spots):
        s.spawn("guest%d" % i, at, d, look, " ")


def pick(*lines):
    return random.choice(lines)


__all__ = ["ally", "apart", "appears", "crowd", "encounters", "glides", "pick", "round_over", "rubato", "together", "warden"]
