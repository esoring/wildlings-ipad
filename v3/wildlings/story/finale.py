"""The Last Refrain: everybody who belongs to the Song, in one hall. And afterwards there is soup."""
from .. import clock, encounters
from ..creature import Creature
from . import Quest
from .song import AUTUMN, LULLABY, REFRAIN, SPRING, SUMMER, WINTER, once
from .common import sing

F = Quest("F", "The Last Refrain", "F", "A8 B8 C8", reward="The land has its Song again. All of it, with the silence in the middle.",
          blurb="Four verses, eight Chimes and one breath. The Song of Lirien needs everybody. Really everybody.")

QUAY = ["brine 31,26 up", "basil 29,25 right", "linden 27,25 right", "coda 25,25 right", "largo 23,25 right", "presto 22,25 right", "orrin 30,24 down", "pip 32,24 down", "tamsin 28,23 down",
        "juniper 27,23 down look=juniper_r", "isolde 22,23 down", "sefa 23,23 down", "maren 24,23 right", "barley 25,23 down", "rye 26,23 down", "volta 32,23 left", "brasa 25,24 down", "tolland 26,24 right"]

QUAY_LINES = {
    "basil": "Thirty litres. Leek and potato. You cannot save a song on an empty stomach.",
    "linden": "I have packed three notebooks, two lenses and an umbrella. I have forgotten my shoes. One only ever notices such things at the harbour.",
    "coda": "I have drawn up a seating plan for the boat. Nobody has looked at it. It is a very good seating plan.",
    "largo": "... I was told to be here at six. ... I came yesterday. ... To be on the safe side.",
    "presto": "Are we OFF? Are we off NOW? What about NOW?",
    "orrin": "I have counted the strings of my lute four times. There are still five of them. You have no idea how much that calms me.",
    "pip": "An island that you can only reach by boat! With a secret hall! And NOBODY has ever stolen anything from it! ... I am only saying.",
    "tamsin": "Juniper has packed for both of us. Like in the old days. There are four jars of jam in my rucksack.",
    "juniper": "Sordina set out before sunrise, in the small dinghy. She said that somebody ought to sweep in front of the door over there.",
    "maren": "The water is holding its breath today. That is a good sign. Or a very big wave.",
    "barley": "We have left the farm alone with the Fluffins. Rye says that it will be all right.", "rye": "I never said that.",
    "volta": "I offered to put an engine on the boat. The captain said \"no\" before I had got as far as the \"en\".",
    "brasa": "Water everywhere. I do not like it. But I would not miss this for all the lava in the world.",
    "tolland": "Hm. Good boat. Old. The third plank from the left ought to be replaced. ... I have replaced it.",
    "sefa": "In Canticle we have been sweeping sand out of the concert hall for twenty years. Today I would like to bring home a song instead.",
    "isolde": "I have closed the Frost Hall for a day. For the first time in nineteen years. The sign says \"Back soon\". It felt very daring.",
}


@F.step("Everybody is waiting at the quay of Port Chorus. Captain Brine is counting them. Again.", at="chorus:31,25", on="talk brine", base="chorus", cast=QUAY, props=["pot pot:0 28,25"], lines=QUAY_LINES)
def f_quay(s):
    if once(s, "f_quay"):
        yield from s.talk("""
            brine:surprised| ... seventeen, eighteen, nineteen. And a soup pot.
            brine| I said a *rowing boat*, little sailor. I said four people. Five, if nobody breathes in.
            basil:happy| The pot is coming with us!
            volta| I could put an eng-
            brine| No.
            presto:happy| I can row! I can row REALLY fast!
            largo| ... In circles.
            ? Everybody has to come. / Then we will go several times.
            brine| (He looks along the quay for a long time.) My grandfather always used to say: one day the whole land will want to get into this boat. We laughed at him.
        """)
    i = yield from s.ask("brine", "It will get loud over there, I can feel it in my knee. Is your team well rested? Then *all aboard*. Soup first!", ["Cast off!", "Not yet"], 1)
    if i:
        yield from s.say("brine", "We are not going to get any fewer. Take your time.")
        return "stay"
    s.sfx("row")
    s.weather("clear")
    yield from s.time_to(17.7, "Captain Brine rows there and back five times. He does not complain once. He does mention it, though.")
    yield from s.warp("world:177,199", "up", "white")


BEACH = ["sordina 177,193 up", "orrin 176,197 up", "pip 179,197 up", "tamsin 180,196 left", "juniper 181,196 left look=juniper_r", "linden 181,198 up", "basil 182,197 left", "coda 183,196 left", "presto 183,198 up", "largo 185,197 left",
         "maren 174,197 right", "barley 173,196 right", "rye 172,196 right", "volta 171,197 right", "brasa 172,198 up", "tolland 170,196 right", "sefa 169,197 right", "isolde 173,198 up", "brine 179,199 up"]


@F.step("Sordina is already there. She is standing in front of the Hall of the Refrain, and she is not going in.", at="world:177,194", on="step 177,195,3", base="world", cast=BEACH, music="hush_soft")
def f_door(s):
    st = s.st
    yield from s.walk("player", "177,195")
    s.ow.player.dir = "up"
    yield from s.talk("""
        | Sordina is standing in front of the door with a broom in her hand. The doorstep has not been this clean for three hundred years.
        sordina| Do go in. Please. I will follow in a moment. I have only... I am not quite finished here.
        ? There is nothing left to sweep. / We are not going in without you.
        @face sordina player
        sordina:sad| I put my hands over the ears of a whole country, {player}. For somebody like that nobody keeps a seat free.
        | Behind you nobody says a word. Not even Presto.
    """)
    yield from s.walk("orrin", "178,194")
    s.face("orrin", "left")
    s.face("sordina", "orrin")
    yield from s.talk("""
        orrin| Excuse me. I believe that this is yours. You left it on your seat.
        | He holds out the small wooden whistle. She does not take it.
        sordina| Keep it. It does not work, anyway. The B sticks. One has to hold it...
        orrin| ... crooked.
        @music off
        @wait 1.3
        @sfx hit_weak
        | The broom falls over. Nobody picks it up.
    """)
    yield from s.say("orrin", "There is something that I have been carrying around with me since Canticle. I was afraid of the answer. Do you know *this* one?" if st.has("sibling_told") else
                     "There is something that I hum when I cannot sleep. I have always known it, and I never knew where from. Do you know *this* one?")
    yield from hum(s)
    yield from s.talk("""
        @wait 1.0
        sordina:sad| ... It is too long.
        @wait 0.6
        sordina| The third note. I always held it too long. Because you *still* were not asleep.
        @wait 1.4
        sordina| ... *Ori?*
        @wait 1.2
        orrin:sad| "If you get lost, stand still."
        sordina| "Whoever is searching has to walk..."
        orrin| "... and whoever is lost has to stand still." I did that, S. I did everything right. I stood still for a very, very long time.
        sordina:sad| And I *ran*! I ran everywhere! To the well! To the caravans! To the sweet shop, three times! Everywhere where *you* would have run to! You had never once in your life done what I told you!
        @wait 0.8
        sordina| It never even crossed my mind that this one time you...
        @wait 1.2
        | She does not get any further. Orrin puts his lute down in the grass. He has never done that before, not even in the rain.
    """)
    yield from s.walk("orrin", "178,193")
    s.face("orrin", "sordina")
    s.emote("sordina", "heart")
    s.emote("orrin", "heart")
    yield from s.wait(1.4)
    yield from s.talk("""
        | And then they are both standing still. This time in the same place.
        @wait 1.8
        pip| (I am not crying. I have got ink in my eye.)
        presto:sad| That'sherBROTHER! Largo! LARGO! He's her BROTHER!
        largo| ... Yes. ... They both hold their heads like that. ... I had been wondering whether to say something.
        orrin| You have got cold hands. You always had cold hands.
        sordina| And you have got a *beard*.
        orrin| It is a small one.
        sordina:happy| "Only one more hour." I said that every evening. It was never only one hour.
        orrin:happy| I know. I scratched it into the wall.
        sordina:surprised| That was *you*? I had to pay for that wall, Ori!
        @wait 0.8
        @face sordina up
        sordina:sad| ... I cannot go in there. *She* is in there. I put her in chains.
        orrin| Then you will have to tell her that you are sorry. That is how it is done. Somebody taught me that, after the business with the cello.
        | He takes her hand. Then he takes yours as well, because you happen to be standing there.
        orrin:happy| Come along, everybody. And if anyone gets lost: *stand still*.
    """)
    st.set("siblings")
    s.sfx("door")
    yield from s.warp("refrain:24,26", "up")


def hum(s):
    """The lullaby, with the third note far too long."""
    yield from s.wait(0.5)
    for i, d in enumerate(LULLABY):
        s.sfx("note_" + d)
        yield from s.wait(1.2 if i == 2 else 0.42)


HALL = ["sordina 21,13 up", "orrin 22,13 up", "pip 26,13 up", "tamsin 27,13 up", "juniper 28,14 up look=juniper_r", "linden 19,17 up", "basil 21,17 up", "presto 23,18 up", "largo 25,18 up", "coda 26,16 up",
        "maren 13,12 right", "barley 14,14 right", "rye 14,15 right", "volta 17,16 up", "brasa 28,17 up", "tolland 30,16 up", "sefa 33,14 left", "isolde 34,12 left", "brine 24,20 up"]
CHIMES = (("ariamere", "15,12", "right"), ("meadowsong", "16,14", "up"), ("chorus", "18,15", "right"), ("home", "20,16", "up"), ("embersong", "27,15", "down"), ("rondo", "29,15", "left"), ("canticle", "31,14", "down"), ("cadenza", "32,12", "left"))
RINGS = ["ch%d chime:%s %s free" % (i, t, at) for i, (t, at, _) in enumerate(CHIMES)]
SHE = "lyra 24,10 down mon=Lyrawyn"
LITTLE = "null 33,19 left mon=Nullaby"


def later(s):
    """The fight has to wait: back to the beach."""
    yield from s.tell("It is too much for now. But everybody stays. Nobody goes home before the end.")
    s.weather("")
    yield from s.warp("world:177,194", "down")
    return "stay"


def beast(species, d, moves):
    def make(s):
        c = Creature(species, int(s.level()) + d, smart=True, rare=False)
        c.set_moves(moves)
        return encounters.Team("", [c], wild=True)
    return make


@F.step("Sing the whole Song in the Hall of the Refrain, all together.", at="@wild/refrain_shrine", on="step 24,14,30", base="refrain", cast=HALL + [LITTLE], music="ruins")
def f_song(s):
    ow = s.ow
    yield from s.walk("player", "24,13")
    ow.player.dir = "up"
    if once(s, "f_song"):
        yield from s.talk("""
            | For the first time in three hundred years the hall is full. Somebody coughs. The echo coughs back. It is delighted.
            isolde| The Chimes, please. I was told that a certain *thief* had...
            pip| What an INTERESTING ceiling they have here.
        """)
        for i, (t, at, note) in enumerate(CHIMES):
            s.prop("ch%d" % i, "chime:" + t, at, False)
            s.sfx("note_" + note)
            yield from s.wait(0.34)
        yield from s.talk("""
            orrin| Four verses. Then one breath, for everybody together. And after that the refrain. Everybody sings what they know. Whoever knows nothing hums. And whoever cannot hum *listens*. That is at least as important.
            largo| ... I can do that.
            volta| And who is conducting?
            @wait 0.8
            | It becomes very quiet. One after another they all look at Sordina. Sordina looks at the baton in her hand.
            sordina:sad| ... No. Nobody. It never needed anybody.
            | She puts it into the pocket of her coat. Then she does not know what to do with her hands. So Orrin takes one of them, and Juniper takes the other.
        """)
        ow.dark_goal = 0.25
        for song, txt in ((SPRING, "*Spring.* Barley and Rye begin at the same time and in two different places. They meet somewhere in the middle."),
                          (SUMMER, "*Summer.* Volta sings too loudly. Brasa sings more loudly. Outside on the beach a Gullip joins in and is wrong."),
                          (AUTUMN, "*Autumn.* Nobody knew that Tolland could sing. He has a voice like a mine in the evening sun."),
                          (WINTER, "*Winter.* Isolde and Coda, so softly that one can see their breath.")):
            s.sfx("harp")
            ow.flash = 0.35
            for d in song[:5]:
                s.sfx("note_" + d)
                yield from s.wait(0.2)
            yield from s.tell(txt)
        s.music(None)
        yield from s.talk("""
            | And now the *fifth*. Everybody breathes in.
            @wait 1.8
            | It does not stay quiet.
            @shake 1.0
            @sfx thunder
            | It comes out of the stone. First it is a hum. Then it is a hundred songs at once, and not one of them has an end.
            orrin:surprised| That is not the Song! That is...
            sordina:surprised| ... everything that nobody was allowed to sing. For twenty years. I always wondered where it had gone.
        """)
        ow.flash = 1.0
        s.shake(1.4)
        s.sfx("shield")
        s.critter("lyra", "Lyrawyn", "24,10")
        yield from s.talk("""
            @music boss
            | The light tears itself out of the stone, and it has wings. *Lyrawyn.* The first singer. Her eyes are shut, and she is *screaming*.
            tamsin| She is not angry! She is not even *awake*! She is having a nightmare, and all of Lirien is in it!
            pip:angry| Then we will wake her up! {player}! You take the left wing, I take the right! And don't you dare win without me!
        """)
    r = yield from s.battle([beast("Lyrawyn", 2, ["Tempest", "Thunderclap", "Discord", "Starfall"])(s)], ["pip"], size=(2, 1), music="boss", backdrop="refrain", kind="boss", coins=0, before=[("", None, "*First movement. Allegro furioso.*")],
                            boss=dict(hp=2.0, acts=2, shield=4, calm=True, phases=[dict(at=0.95, text="A storm breaks loose in the middle of the hall. Pip has to hold on to her hat!", weather="storm"),
                                                                                  dict(at=0.45, text="A hundred songs at once! Pip whistles three notes in the middle of it all, and Magpix knows exactly what she means.", shield=3, stat={"spd": 1}, help=0.25)],
                                      end="The storm is out of breath. Lyrawyn is not."))
    if r != "win":
        return (yield from later(s))
    s.st.heal_party()


@F.step("Something is falling out of the noise. Do not leave the hall.", at="@wild/refrain_shrine", on="step 24,14,30", base="refrain", cast=HALL + [LITTLE, SHE], props=RINGS, music="boss")
def f_shadow(s):
    ow = s.ow
    if once(s, "f_shadow"):
        yield from s.talk("""
            pip:surprised| She is not even *looking* at us! That is like fencing with the weather!
            @shake 1.0
            @sfx roar
            @dark 0.35
        """)
        s.critter("umbra", "Umbravex", "26,11")
        ow.puff(*s.actor("umbra").pixel(), 18)
        yield from s.talk("""
            | Something black drops out of the noise, like a wrong note out of a piano. It has teeth.
            linden:surprised| That is... that is the *last note* of the Great Dissonance! It has been hanging in the air since that night! Nobody ever let it die away!
            tamsin:angry| It is going for the others! {player}! *With me!*
        """)
    else:
        s.critter("umbra", "Umbravex", "26,11")
    r = yield from s.battle([beast("Umbravex", 2, ["Midnight Rend", "Drake Claw", "Dread Gaze", "Night Prowl"])(s)], ["tamsin"], size=(2, 1), music="boss", backdrop="refrain", kind="boss", coins=0, before=[("", None, "*Second movement. Much too dark.*")],
                            boss=dict(hp=1.9, acts=2, shield=4, calm=True, phases=[dict(at=0.6, text="The shadow splits, and joins again somewhere else. Tamsin counts aloud so that you know where she is.", shield=3, stat={"atk": 1}),
                                                                                  dict(at=0.25, text="It is not hissing any more. It is *whimpering*. Twenty years is a long time to fall.", stat={"atk": -1, "def": -1}, help=0.3)],
                                      end="The shadow shrinks until it is no bigger than a cat."))
    if r != "win":
        s.remove("umbra")
        return (yield from later(s))
    s.st.heal_party()
    yield from s.tell("It looks at Tamsin, hisses once more for the sake of appearances, and slips through a crack in the floor, down into the deep.")
    yield from s.vanish("umbra")
    yield from s.say("tamsin", "Let it go. We will find that one again one day. Somewhere where it is dark, and where nobody shouts at it.")


@F.step("Lyrawyn is drawing breath. Do not leave the hall.", at="@wild/refrain_shrine", on="step 24,14,30", base="refrain", cast=HALL + [LITTLE, SHE], props=RINGS, music="boss")
def f_winter(s):
    st, ow = s.st, s.ow
    yield from s.walk("player", "24,13")
    ow.player.dir = "up"
    if once(s, "f_winter"):
        yield from s.talk("""
            @dark 0.2
            @sfx wind
            | Lyrawyn draws breath, and it turns cold. Not as cold as one winter. As cold as twenty.
            sordina:sad| That is not hers. That is *my* silence, {player}. That is what it sounds like from the inside.
            orrin| Then we will fight it together. That is what one has brothers for. {player}! In four-four time! ... No? Then just *go*!
        """)
    r = yield from s.battle([beast("Lyrawyn", 4, ["Glacier Storm", "Aether Lance", "Tempest", "Healing Song"])(s)], ["orrin"], size=(2, 1), music="finale", backdrop="refrain", kind="boss", coins=0, before=[("", None, "*Third movement. Twenty winters.*")],
                            boss=dict(hp=2.3, acts=2, shield=5, calm=True, phases=[dict(at=0.95, text="Snow is falling in the hall. It is falling upwards.", weather="snow"),
                                                                                  dict(at=0.6, text="Your hands are getting stiff. Then somebody behind you begins to *clap*. Quite slowly. It is Largo.", shield=3, help=0.35),
                                                                                  dict(at=0.3, text="Now all of them are clapping. Basil is beating the soup pot. Sordina is calling your name, much too loudly and in the wrong key!", weather="sunny", stat={"mag": -1, "spd": -1}, help=0.6)],
                                      end="Lyrawyn sinks down until her feathers touch the floor."))
    if r != "win":
        return (yield from later(s))
    st.heal_party()
    ow.dark_goal = 0.3
    yield from s.talk("""
        @music off
        | She has no strength left. And she *still* cannot stop. One song runs into the next. There is no gap in it. There is no place where anybody could begin.
        orrin:sad| It is no use. We can sing as much as we like. For her it is only *more noise*.
        @wait 0.6
        juniper| ... Look. (Very quietly.) Over there.
    """)
    yield from s.walk("null", "24,14" if (ow.player.x, ow.player.y) != (24, 14) else "25,13", run=False)
    yield from s.walk("player", "23,14", run=False)
    ow.player.dir = "up"
    yield from s.walk("null", "24,12", run=False)
    s.face("null", "up")
    yield from s.talk("""
        | Something small and pale has come out from behind a pillar. *Nullaby.* It walks past the Wardens. Past Sordina. Past you.
        sordina:surprised| No! Little one! It is much too big for you, it will...
        juniper| Let it. This time nobody has told it to.
        | It sits down in front of her and looks up. And then it does the only thing that it can do.
        @sfx debuff
        @dark 0.5
        @wait 2.4
        | *One breath long, it is quiet.* In the hall. On the island. In the whole land.
        @wait 1.6
        orrin| (He is whispering.) "The fifth verse is sung by nobody." ... *Nullaby!* It *is* a name! And I said that he was a tenor!
        @wait 0.6
        | Lyrawyn has opened her eyes.
        | You take out the music box and turn the crank. Four notes. Then it waits. And everybody in the hall knows what comes next.
    """)
    while not (yield from sing(s, len(REFRAIN), "The last Refrain", tries=9, start=5, song=REFRAIN)):
        yield from s.tell("Once more. Nobody here is in a hurry. Except for Presto.")
    ow.flash = 1.0
    ow.dark_goal = 0.0
    s.music("refrain")
    s.sfx("harp")
    for a in ow.people.values():
        if not getattr(a, "species", None):
            a.do("cheer", 4.0)
    yield from s.wait(1.8)
    yield from s.talk("""
        | Nobody is in time. Nobody is holding back. Twenty voices, eight Chimes, and in the middle one small silence that fits *exactly*.
        | The first singer listens. She puts her head on one side. And then she joins in.
        @flash
        @sfx harp
        @wait 1.6
        | When it is over, nobody claps. It would be like clapping at the sea.
    """)
    yield from s.walk("sordina", "23,11", run=False)
    s.face("sordina", "up")
    yield from s.talk("""
        sordina:sad| ... I was twenty-six. I thought that one had to hold you tight, so that it would be beautiful. I am sorry. I should have *asked*.
        @wait 1.2
        | Lyrawyn lowers her head until she can look into Sordina's eyes. Then she hums something. Down, and down again, and then up once more.
        @music off
    """)
    yield from hum(s)
    yield from s.talk("""
        orrin:surprised| ... But that is...
        sordina| She was there. Every evening, down in that cellar, when you could not get to sleep. She was lying in chains. And she *listened*.
        @wait 0.8
        | Of everything that happened down there, this is what she has kept. The third note is far too long.
        @wait 1.2
        @sfx door
        | Then the first singer spreads her wings, and somebody only just manages to get the door open in time.
    """)
    yield from s.vanish("lyra")
    st.set("lyrawyn_free")
    st.clock = clock.next_time(st.clock, 21.0)
    yield from s.warp("world:177,197", "up", "white")


SHORE = [c for c in BEACH if c.split()[0] not in ("sordina", "orrin")] + ["sordina 175,195 up", "orrin 176,195 up", "null 174,195 up mon=Nullaby"]


@F.step("Go outside. All of you.", at="world:177,196", on="step 177,196,20", base="world", cast=SHORE, music="refrain")
def f_sky(s):
    ow = s.ow
    yield from s.walk("player", "177,196")
    ow.player.dir = "up"
    s.critter("lyra", "Lyrawyn", "177,194")
    s.actor("lyra").ghost = True
    yield from s.talk("""
        | Lyrawyn rises above the island. And wherever her shadow falls, somebody remembers something.
    """)
    s.sfx("harp")
    yield from s.vanish("lyra")
    for sky, txt in (("petals", "In the west an old tree opens all its blossoms at once. In the middle of the night."), ("sunny", "On the Sunstage the crickets start up as if it were noon."),
                     ("leaves", "In the Russet Hills every last leaf lets go, and it does not hurt."), ("snow", "And on Tremolo Summit an owl folds its wings together and says, for the first time in twenty years: *finished*.")):
        ow.sky.set(sky)
        s.sfx("note_" + {"petals": "up", "sunny": "right", "leaves": "down", "snow": "left"}[sky])
        yield from s.wait(1.3)
        yield from s.tell(txt)
    ow.sky.set("aurora")
    yield from s.talk("""
        | All four seasons at once, for one single night.
        @wait 1.0
        | And then, from far away across the water, comes the *answer*. Barking. Croaking. Bells. Six hundred voices from Port Chorus. And a trumpet, awfully.
        tamsin:happy| Two hundred and eleven. Two hundred and twelve. Two hundred and... no, let me! Today I *want* to count!
        | Nullaby has sat down in the sand. It leans its head against Sordina's shoe and listens with its eyes shut.
        orrin| It is terribly loud, isn't it?
        sordina:happy| ... Yes.
        @wait 1.0
        basil:happy| So! And *now* there is soup!
    """)
    ow.look_at_sky(True)
    s.st.set("party")
    yield from s.warp("prelude:18,14", "down", "white")


PARTY = ["basil 19,17 down", "pip 17,17 right", "quill 16,17 right", "orrin 10,14 down", "sordina 8,15 up", "null 9,15 down mon=Nullaby", "presto 16,14 right wander run", "largo 20,14 down", "barley 12,15 down", "rye 13,15 down",
         "volta 14,15 down", "tolland 12,17 up", "brasa 14,17 up", "maren 22,15 down", "isolde 23,15 down", "sefa 24,15 down", "coda 22,17 up", "linden 24,17 up", "tamsin 26,17 right", "juniper 28,17 left look=juniper_r", "brine 25,14 down"]

PARTY_LINES = {
    "pip": "I have not stolen anything all evening. It is *very* hard. Everything here is simply lying around!",
    "quill": "They have ordered a new map from me. With my mother's name on it, down in the corner, quite small. ... No. *Not* small.",
    "orrin": "I am sitting next to my sister. ... I only wanted to say that sentence once.",
    "sordina": "It is dreadfully loud here. ... Please do not do anything about it.",
    "presto": "I have danced with EVERYBODY! TWICE! What's NEXT?",
    "largo": "... I am still dancing the first one.",
    "barley": "Rye says that I sang it wrong.", "rye": "Barley sang it wrong. It was *wonderful*.",
    "volta": "The lights? Eleven Boltpups. They are taking turns. It is all perfectly safe. Do not touch the fountain.",
    "tolland": "Hm. Good table. ... Who made that? ... Oh. I did. Good table.",
    "brasa": "I only wanted to warm the soup up a little. It would be better not to stand next to the pot for the next hour.",
    "maren": "The lake has not been this still for years. It is not asleep. It is *listening*.",
    "isolde": "I have been informed that this is what is called \"fun\". It is acceptable. ... Is there any more of the cake?",
    "sefa": "At home they say: whoever can still hear the song when it is over has really been listening. ... Can you still hear it?",
    "coda": "I brought ear plugs for everybody. I have only just noticed that I forgot to put in my own.",
    "linden": "I wrote it all down! Eleven notebooks! And then Basil put the soup pot on them.",
    "tamsin": "Three hundred and six. ... That was a Fluffin. Or Basil's stomach.",
    "juniper": "Sordina has asked me whether I can teach her to climb trees. She wants to know what one can *hear* from up there.",
    "brine": "Ten crossings. In one day. With this back. I am not complaining. I am only mentioning it.",
}


@F.step("Soup in Prelude! Talk to them all for as long as you like. Basil has kept something for you.", at="prelude:19,16", on="talk basil", base="prelude", cast=PARTY,
        props=["ta longtable:0 12,16", "tb longtable:1 22,16", "pot pot:0 20,17", "pi piano:0 8,14", "fire campfire:0 27,17", "l1 lantern:0 11,17", "l2 lantern:0 26,14", "l3 lantern:0 6,14"], lines=PARTY_LINES, music="festival")
def f_party(s):
    yield from s.talk("""
        basil:happy| There you are! Soup? The cake is all gone, I am afraid. Except for *one* last piece. I have put it aside. For you.
        | On the table there is a plate. On the plate there is a card.
        paper| TONIGHT, AT THE STROKE OF MIDNIGHT,|I SHALL STEAL THE LAST PIECE OF CAKE.|- R.
        basil:surprised| My CAKE!
        | Everybody looks at Pip. Pip has put on her most innocent face. She practises it in front of the mirror.
        pip:angry| At *midnight*, it says! It is only half past nine! I am a thief with *principles*!
        | Everybody looks at the plate. The plate is empty.
        pip:surprised| ... Somebody has stolen my *theft*!
        @wait 0.9
        | It is quiet for a moment. Then you all hear it: under the table somebody is chewing.
    """)
    if s.ow.partner:
        s.emote(s.ow.partner, "note")
    yield from s.talk("""
        | *{partner}* comes out, licks the icing off its nose, and looks at the moon as if it had never seen it before.
        ? It was me. / {partner}!
        pip:happy| ... An accomplice. *At last* I have an accomplice.
        @wait 0.6
        basil| It is late, little sailor. Alda's window is open. She would have liked all this noise. ... Go on in for a minute. We will save you some soup.
    """)


@F.step("Go home for a moment, into Grandma Alda's house.", at="@prelude/home", on="enter prelude/home", base="prelude/home", music="hush_soft")
def f_home(s):
    st, ow = s.st, s.ow
    ow.dark_goal = 0.3
    yield from s.talk("""
        | It is dark in the house. The window is open. The voices from the square come in quite small.
        | You put the music box on the shelf next to her bed. This is where it belongs. *Bring it home*, she had written.
        | Then you turn the crank once more.
        @music off
        @sfx musicbox
        @wait 2.4
        | Four notes. And the box waits.
        @wait 1.8
        @sfx note_up
        @wait 0.4
        @sfx note_right
        @wait 0.4
        @sfx note_down
        @wait 0.4
        @sfx note_left
        @wait 0.6
        | Outside on the square somebody hums the next four. Then somebody else. Then all of them.
        @wait 1.0
        @sfx chest
        | Something clicks. At the bottom of the box a small drawer springs open. It has been stuck for as long as you can remember.
        paper| It was never broken, you know.|It only ever wanted an answer.|When you hear one, you are home.| |- A.
        @wait 1.2
    """)
    st.flags.discard("party")
    s.weather("")
    st.set("finale")
    from ..scenes.credits import Credits
    yield from s.scene(Credits(s.game))
    st.clock = clock.next_time(st.clock, 8.0)
    ow.dark_goal = 0.0
    yield from s.warp("prelude:18,14", "down", "white")
    day = clock.day_number(st.clock)
    st.letters += [
        [day, "Reverie", "To whoever woke up the whole land: I was asleep. You woke me up, too. That has not happened to me for six years. Come to *Castle Cadenza* and do it again. - Reverie, champion (for the time being)", "", 0],
        [day, "Professor Linden", "Dear {player}, since that night old Wildlings have been seen everywhere that I only know from drawings! I have written down all the rumours for you. Look under \"side missions\" in your journal. And do take some orbs with you!", "Prism Orb", 5],
        [day, "Basil", "Sailor! The soup is still warm. Your room is always free. And whoever comes home with less than two new recipes does the washing up. - B.", "Honey Cake", 3]]
    s.game.toast("Three letters", "They are in your journal.", "gift", "paper", "page")
    yield from s.tell("The stories have been told. But the land goes on singing, and there is still a great deal in it that nobody has found yet.|"
                      "A champion is yawning in *Castle Cadenza*. The *gold cup* is waiting in Port Chorus. The *Undersong* still has no bottom. And old Wildlings are abroad again.")
