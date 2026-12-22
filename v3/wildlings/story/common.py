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
    names = TEAM[1:n - bool(extra)] + ([extra] if extra else []) + [("Magpix", min(0, n - 4))]       # a Magpix is born strong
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


def recruit(s, who, line):
    """Somebody new would like to travel along."""
    st, ow = s.st, s.ow
    st.set("friend_" + who)
    name = CAST[who][0]
    if st.companion and st.companion != who:
        other = CAST[st.companion][0]
        i = yield from s.ask(who, line, ["%s, come with me!" % name, "%s is with me. Let's meet there." % other], 1)
        if i:
            return
    st.companion = who
    ow.refresh_people()
    ow.new_friend()
    yield from s.tell("*%s* travels with you now and fights by your side." % name)


# ---------------------------------------------------------------- the music box
BOX = ["up", "right", "left", "down", "right", "up", "down", "left"]     # the first four notes are Alda's music box


def sing(s, n, title="Against the Mute", tries=3, start=2, song=None):
    """Play the melody of the music box, n notes of it. False: the player would rather come back later."""
    from ..scenes.echo import Echo
    song = (song or BOX)[:n]
    while True:
        r = yield from s.scene(Echo(s.game, title, "box", song, len(song), tries, start))
        if (r or 0) >= len(song):
            return True
        i = yield from s.tell("Not quite. But nobody has heard it.", choices=["Once more", "Later"], cancel=1)
        if i:
            return False


def mute_off(s, at, n, title="Against the Mute"):
    """A Mute falls silent. True if it did."""
    if not (yield from sing(s, n, title)):
        return False
    m, x, y = s.spot(at)
    s.flag("mute:%s:%d,%d" % (m, x, y))
    s.sfx("break")
    s.ow.flash = 0.7
    s.ow.puff(x * 32 + 16, y * 32, 12)
    s.st.bump("mutes")
    yield from s.wait(0.5)
    return True


def homestead(s):
    """The house at the edge of Meadowsong: thanks from the twins, in whichever story they need help first."""
    if s.has("homestead"):
        return
    yield from s.talk("""
        rye| There is something else. We have talked about it. I have talked, Barley has nodded.
        barley:happy| I nodded a LOT!
        rye| The house with the green roof at the edge of the village has been empty since Great-Aunt Clover moved to the sea. A house needs somebody who comes home to it.
        barley:happy| It's yours! It leaks only when it rains!
    """)
    s.flag("homestead")
    s.sfx("item_big")
    yield from s.tell("*You have a home in Meadowsong!* It stands at the western edge of the village. You can furnish it, plant a garden and sleep there.")


def crowd(s, spots):
    """People who only stand around: [("noble", "4,8", "right"), ...]"""
    for i, (look, at, d) in enumerate(spots):
        s.spawn("guest%d" % i, at, d, look, " ")


def pick(*lines):
    return random.choice(lines)


__all__ = ["BOX", "ally", "apart", "appears", "crowd", "encounters", "glides", "homestead", "mute_off", "pick", "recruit", "round_over", "rubato", "sing", "together", "warden"]
