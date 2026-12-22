"""After the finale: rumours about the ten old Wildlings. Each of them wants to be found in its own way."""
from .. import clock, encounters
from ..creature import Creature
from . import Quest
from .common import ally, sing
from .side import flees
from .song import AUTUMN, REFRAIN, WINTER


def meets(s, species, line, backdrop=None, weather=None, **boss):
    """The old Wildling itself. It can be befriended; if it faints or one of you gives up, it comes back another time."""
    c = Creature(species, int(s.level(2)), smart=True, luck=2)
    s.st.see(species, c.rare)
    box = []
    with_friend = bool(ally(s))
    if weather:
        s.weather(weather)
    s.ow.fight([encounters.Team("", [c], wild=True)], ally(s), box.append, size=(2 if with_friend else 1, 1), kind="wild", music="boss", backdrop=backdrop, wild=True,
               before=[("", None, line)], boss=dict(hp=2.4 if with_friend else 1.6, calm=True, end="%s has had enough for today. It nods to you.", **boss))
    r = yield from s.until(box)
    if weather:
        s.weather("")
    if r == "caught":
        yield from s.ow.new_friends([c])
        return True
    if r == "lose":
        yield from s.ow.faint()
    elif r == "win":
        yield from s.tell("*%s* bows its head and is gone. It is not angry. It will be here again, whenever you are ready with an orb." % species)
    return False


def not_yet(s, hint):
    yield from s.tell(hint)
    return "stay"


def season(s, k):
    return s.ow.season_here() == k


# ---------------------------------------------------------------- the four voices of the year
Q = Quest("H_vernalope", "Where It Walks, It Blooms", "hunt", "finale", reward="Vernalope travels with you.", level=50,
          blurb="In spring the ranger Svea finds flowers in Murmurwood that stand in a row. Each of them grows in a hoof print.")


@Q.step("In *spring*, stand still in the clearing of the old trees in Murmurwood.", at="world:66,55", on="still 66,55,3")
def vernalope(s):
    if not season(s, 0):
        return (yield from not_yet(s, "It is quiet in the clearing. Under the leaves the buds are asleep. When it is *spring* here in the west, somebody will walk across this grass."))
    yield from s.talk("""
        | You stand still. A flower opens next to your left shoe. Then one next to the right one.
        | Behind you somebody breathes, and it smells of rain and wet earth. Don't turn round. Not yet. ... *Now.*
    """)
    s.critter("leg", "Vernalope", "66,53")
    yield from s.talk("""
        @emote leg note
        | *Vernalope!* It remembers you. It lowers its antlers, and there are cherry blossoms on them. It would like to know how much you have grown.
    """)
    ok = yield from meets(s, "Vernalope", "*Vernalope* scrapes the ground, and spring begins once more.", "forest0", weather="sunny")
    return None if ok else "stay"


Q = Quest("H_solstallion", "Faster Than Noon", "hunt", "finale", reward="Solstallion travels with you.", level=50,
          blurb="On the southern beaches they tell of a horse of light. When it gallops, the shadows have to run after it.")
RACE = [("In *summer*, stand still on the beach north of the old Sunstage and look for a glow.", "world:42,139"), ("After it! It is running south along the coast.", "world:42,152"),
        ("Don't let up! It has stopped at the water, in the far west.", "world:28,153")]


def race(i, text, at):
    xy = at.split(":")[1]

    @Q.step(text, at=at, on=("still %s,4", "step %s,4", "talk leg")[i].replace("%s", xy), cast=["leg %s left mon=Solstallion" % xy] if i else [])
    def run(s):
        if i == 0:
            if not season(s, 1):
                return (yield from not_yet(s, "The sea is glittering, but it is only glittering. When it is *summer* here in the south, something else will be glittering, too."))
            s.critter("leg", "Solstallion", xy)
        if i < 2:
            yield from s.tell("Hoofbeats like a drum roll. *Solstallion* throws up its head, looks at you, and laughs. A horse can laugh. This one can." if i == 0 else
                              "There it is! It is trotting on the spot and waiting for you. The moment you come near, it is off.")
            yield from flees(s, "leg", RACE[i + 1][1].split(":")[1])
            return None
        yield from s.talk("""
            | You are out of breath. You are standing in front of it with your hands on your knees, and you are laughing. It has waited for you.
            @emote leg heart
            | Whoever keeps running although they cannot win: *that* is somebody Solstallion likes.
        """)
        ok = yield from meets(s, "Solstallion", "*Solstallion* rears up, and it is noon!", "coast", weather="sunny")
        return None if ok else "stay"
    return run


for n_, (t_, a_) in enumerate(RACE):
    race(n_, t_, a_)


Q = Quest("H_equinoxen", "The Weight of a Leaf", "hunt", "finale", reward="Equinoxen travels with you.", level=50,
          blurb="On autumn evenings something heavy stands between the Harvest Stones of Rondo. It leaves no tracks, but it empties every basket.")


@Q.step("In *autumn*, at dusk or at night, stand still between the Harvest Stones near Rondo. Bring a *Pumpkin*.", at="world:219,77", on="still 219,77,3")
def equinoxen(s):
    if not season(s, 2) or s.st.phase not in ("dusk", "night"):
        return (yield from not_yet(s, "The stones are standing there and waiting. An *autumn* evening, it says in the old songs, when the light and the dark weigh the same."))
    if not s.st.count("Pumpkin"):
        return (yield from not_yet(s, "Something is snuffling behind the stones. It is searching the ground for something round and orange. You have no *Pumpkin* with you."))
    s.take("Pumpkin")
    yield from s.tell("You put the pumpkin down in the middle of the circle, take three steps back, and hum the verse of autumn.")
    yield from sing(s, 6, "The verse of autumn", 3, 3, AUTUMN)
    s.critter("leg", "Equinoxen", "219,74")
    s.shake(0.6)
    yield from s.talk("""
        | The ground trembles, very gently. *Equinoxen* comes out between the stones. It eats the pumpkin in one bite, and with great care, as if it were counting the seeds.
        @emote leg heart
        | Then it looks at you, and in its eyes you see all the evenings of the year.
    """)
    ok = yield from meets(s, "Equinoxen", "*Equinoxen* lowers its horns. Between them hangs the evening sun.", "autumn")
    return None if ok else "stay"


Q = Quest("H_boreowl", "The Last Question", "hunt", "finale", reward="Boreowl travels with you.", level=50,
          blurb="On the peak of Tremolo Summit somebody sits at night and asks the snow a question. The snow doesn't know the answer.")


@Q.step("At *night*, stand still on the peak of Tremolo Summit, high above Cadenza.", at="summit:27,9", on="still 27,9,3", night=True)
def boreowl(s):
    s.critter("leg", "Boreowl", "27,7")
    yield from s.talk("""
        | You stand still. The northern lights move across the sky like a curtain that somebody has forgotten to close.
        | *Boreowl* is sitting on the stone, as if it had been sitting there the whole time. Perhaps it has. It turns its head right round, once, and hums the beginning of a verse. Then it waits.
    """)
    if not (yield from sing(s, 7, "The verse of winter", 2, 4, WINTER)):
        s.remove("leg")
        return "stay"
    yield from s.tell("It closes its eyes. That was the answer. One more thing it would like to know, though: whether you can *fly*.")
    ok = yield from meets(s, "Boreowl", "*Boreowl* spreads its wings, and it begins to snow upwards.", "ice", weather="snow")
    return None if ok else "stay"


# ---------------------------------------------------------------- sky, sun, moon and shadow
Q = Quest("H_aetherion", "The One Above the Clouds", "hunt", "finale", reward="Aetherion travels with you.", level=54,
          blurb="The hermit Thaddeus lives on an island in the north-east because the sky is lower there. Some nights somebody knocks. From above.")


@Q.step("Sail to Hermit's Rest in the far north-east and ask Thaddeus about the one above the clouds.", at="@wild/hermit", on="talk thaddeus")
def aetherion_ask(s):
    yield from s.talk("""
        thaddeus| So you have come. I have been expecting you. Not today. In general.
        thaddeus| You ask about *Aetherion*. It has been sleeping up there since the Song broke. Now that it is whole again, it is turning over in its sleep. Have you noticed that the weather has got better *ideas*?
        thaddeus:smirk| It comes when one calls it. But not with a shout. Everybody shouts at the sky. Go to the southern tip of the island and call it *softly*.
    """)


@Q.step("Stand still on the southern tip of Hermit's Rest and call softly.", at="world:274,26", on="still 274,25,4")
def aetherion(s):
    yield from s.tell("You hum. So quietly that you can hardly hear it yourself. For a long time nothing happens.")
    if not (yield from sing(s, 8, "Call it softly", 2, 4, REFRAIN)):
        return "stay"
    s.weather("storm")
    s.sfx("thunder")
    s.shake(0.7)
    yield from s.wait(1.2)
    s.critter("leg", "Aetherion", "274,23")
    yield from s.talk("""
        | The clouds open like a curtain. *Aetherion* comes down, circling, very slowly, and the storm walks beside it like a dog.
        | It has to bend down a long way to look at you. "That was you?" says its look. "So small? And I heard you all the way up there?"
    """)
    ok = yield from meets(s, "Aetherion", "*Aetherion* breathes in, and the whole sky with it!", "sea", shield=1, phases=[dict(at=0.5, text="Aetherion calls the wind!", stat={"spd": 1})])
    s.weather("")
    return None if ok else "stay"


Q = Quest("H_solarion", "Twelve O'Clock", "hunt", "finale", reward="Solarion travels with you.", level=54,
          blurb="At noon the temple of Canticle has no shadow. Dr. Ibis has measured it. In the place where the shadow should be, it is warm.")


@Q.step("Around *noon*, stand still on the square in front of the temple of Canticle.", at="canticle:15,8", on="still 15,8,2")
def solarion(s):
    h = s.st.clock / 60 % 24
    if not 10.5 <= h <= 14.5:
        return (yield from not_yet(s, "Your shadow is still far too long. At *noon*, when it hides under your shoes, somebody else will be standing here."))
    s.weather("sunny")
    yield from s.talk("""
        | You stand still. Your shadow gets shorter. And shorter. It slips under your shoes - and is gone.
        @flash
        @wait 0.5
    """)
    s.critter("leg", "Solarion", "15,10")
    yield from s.talk("""
        | It hasn't come from anywhere. It was here the whole time, only too bright to be seen. *Solarion* looks at you as if you were the first person who had not blinked.
    """)
    ok = yield from meets(s, "Solarion", "*Solarion* opens its mane, and there is no shade anywhere!", "desert", shield=1, phases=[dict(at=0.5, text="Solarion glows white-hot!", stat={"mag": 1})])
    s.weather("")
    return None if ok else "stay"


Q = Quest("H_noctyra", "The Other Half of the Moon", "hunt", "finale", reward="Noctyra travels with you.", level=54,
          blurb="When the moon is full, there are two moons in Lake Legato. The poet Sybil has counted them. Twice.")


@Q.step("On a *bright moonlit night*, stand still on the shore of Lake Legato in Ariamere.", at="ariamere:10,5", on="still 10,6,3", night=True)
def noctyra(s):
    m = clock.moon(s.st.clock)
    if m < 0.6:
        return (yield from not_yet(s, "The moon is too thin tonight. It is only just bright enough to find itself. %s" % ("Tomorrow, perhaps." if clock.moon(s.st.clock + clock.MINUTES_PER_DAY) >= 0.6 else "In a few nights it will be round.")))
    s.weather("clear")
    yield from s.talk("""
        | The lake is as smooth as a mirror. One moon above, one moon below. Then the lower one *blinks*.
        @sfx splash
        @wait 0.6
    """)
    s.critter("leg", "Noctyra", "11,6")
    yield from s.talk("""
        | *Noctyra* climbs out of the water without a single drop running off it. All the crickets fall silent, and then they go on, but in a different key.
        @emote leg moon
        | You don't say anything. That was right.
    """)
    ok = yield from meets(s, "Noctyra", "*Noctyra* folds back its wings, and there are stars on the inside!", "coast", shield=1, phases=[dict(at=0.5, text="Noctyra hides in the moonlight!", stat={"eva": 1})])
    s.weather("")
    return None if ok else "stay"


Q = Quest("H_umbravex", "Where Nobody Shouts", "hunt", "finale", reward="Umbravex travels with you.", level=56,
          blurb="The shadow from the Hall of the Refrain has slipped away through a crack, down into the deep. It wasn't evil. It was only sung too loud.")


@Q.step("Go down into the Undersong, to the *fifth floor* or deeper. Stand still there, in the dark.", at="@wild/undersong_gate", on="still deep")
def umbravex(s):
    p = s.ow.player
    yield from s.talk("""
        @dark 0.8
        | You stand still. It is so dark that it makes no difference whether you open or close your eyes. You don't call. You don't sing. You are simply here.
        @wait 1.2
        | After a long while the darkness next to you sits down.
        @wait 0.8
        | You say quietly that nobody will shout. It takes a very long time to think about that.
        @dark 0.3
    """)
    x, y = next(((x, y) for x, y in ((p.x, p.y - 1), (p.x + 1, p.y), (p.x - 1, p.y), (p.x, p.y + 1)) if s.ow.can_walk(p, x, y)), (p.x, p.y - 1))
    s.critter("leg", "Umbravex", "%s:%d,%d" % (s.ow.area.name, x, y))
    s.emote("leg", "?")
    ok = yield from meets(s, "Umbravex", "*Umbravex* spreads out its shadow. It is not a threat. It is a question.", "cave", shield=1, phases=[dict(at=0.5, text="Umbravex sinks into its own shadow!", stat={"def": 1})])
    s.ow.dark_goal = 0.0
    return None if ok else "stay"


# ---------------------------------------------------------------- the rest and the singer
Q = Quest("H_nullaby", "Under the Piano", "hunt", "finale", reward="Nullaby travels with you.",
          blurb="Nullaby sleeps under the piano in the Conservatory of Ariamere. Sordina says that it sometimes looks at the door.")


@Q.step("Sit down with Nullaby in the Conservatory of Ariamere and do nothing at all.", at="@ariamere/conservatory", on="still 6,9,2", base="ariamere/conservatory", cast=["null 6,7 down mon=Nullaby sleep"])
def nullaby(s):
    s.pose("player", "sit")
    yield from s.talk("""
        | You sit down next to it on the floor. You do nothing. It is harder than it sounds.
        @wait 1.5
        | A student comes, sees the two of you, and tiptoes out again.
        @wait 1.5
        | The clock ticks. The sun moves one floorboard further.
        @wait 1.5
    """)
    a = s.actor("null")
    if a:
        a.asleep = False
    yield from s.talk("""
        @emote null heart
        | *Nullaby* opens its eyes. It looks at the door. It looks at you. Then it shifts closer, just a little, until its side touches yours.
    """)
    if s.actor("sordina"):
        yield from s.say("sordina", "... It has never done that with me. I always *wanted* something from it. Take it with you, {player}. It has seen enough rooms. And come by on Sundays.", mood="happy")
    s.remove("null")
    yield from s.gift("Nullaby", int(s.level()))


Q = Quest("H_lyrawyn", "One More Verse", "hunt", "finale H_vernalope H_solstallion H_equinoxen H_boreowl", reward="Lyrawyn travels with you.", level=58,
          blurb="The four voices of the year travel with you. On Refrain Isle somebody has heard it and has put the kettle on, so to speak.")


@Q.step("Go to the Hall of the Refrain on Refrain Isle and sing the Song, all of it.", at="refrain:24,11", on="step 24,12,2")
def lyrawyn(s):
    s.critter("leg", "Lyrawyn", "24,9")
    yield from s.talk("""
        @emote leg note
        | *Lyrawyn* is sitting by the lyrestone, combing her feathers. When she sees you she hums a note. It is the first one of the music box.
        | She sang alone for such a long time. And then she was silent for such a long time. Now she would like to know what it sounds like *out there*.
    """)
    if not (yield from sing(s, len(REFRAIN), "The whole Song", 3, 4, REFRAIN)):
        yield from s.warp("refrain:24,20", "up")
        return "stay"
    ok = yield from meets(s, "Lyrawyn", "*Lyrawyn* laughs, and the whole hall laughs with her. One more verse!", "refrain", shield=1, phases=[dict(at=0.6, text="Lyrawyn sings the second voice!", stat={"mag": 1, "spd": 1})])
    if not ok:
        yield from s.warp("refrain:24,20", "up")
        return "stay"
    yield from s.tell("The hall is empty now. But when you close the door behind you, it hums. It is only a room again, and it is looking forward to *visitors*.")
