"""The Lost Song: with the musician Orrin to the forgotten verses, one in every corner of the land."""
from .. import encounters
from ..creature import Creature
from . import Quest
from .common import BOX, apart, crowd, recruit, sing, together

WITH = ["orrin"]
SPRING = ["up", "up", "right", "up", "left", "up"]
SUMMER = ["right", "up", "right", "up", "right", "down", "up"]
AUTUMN = ["up", "right", "down", "down", "left", "down", "left"]
WINTER = ["left", "down", "left", "up", "down", "left", "right", "left"]
LULLABY = ["down", "left", "down", "up", "left", "down"]
REFRAIN = ["up", "right", "left", "down", None, "right", "up", "down", "left", None]      # the music box with its rests

VERSES = {
    "spring": "Under the snow there is somebody small,|knocking three times at the shell of it all.|Do not go helping, and do not say \"come\".|Listen. It knows where the light's coming from.",
    "summer": "Thunder has drums, and the crickets have strings,|nobody cares who is first when it sings.|Loud is allowed, and so's out of tune.|Stay for a while. It is only high noon.",
    "autumn": "Leaf after leaf lets the old branches go.|None of them falls twice, and all of them know.|Open your hand. What you cannot keep|sinks through the evening and falls asleep.",
    "winter": "Snow on the path, but the path is still there.|Somebody sang here. It hangs in the air.|Put one foot down, then the other, and wait.|There is a light on, however late.",
}


def verse(s, key):
    """A verse is found: everybody hears it, and Orrin gets a string."""
    s.sfx("harp")
    s.ow.flash = 0.8
    yield from s.wait(0.6)
    yield from s.note(VERSES[key])
    s.flag("verse_" + key)
    s.rep("scholars", 25)


def guardian(s, species, d, boss, backdrop, **kw):
    """The one who watches over a verse. It wants to be sung with, not beaten."""
    c = Creature(species, int(s.level()) + d, smart=True, rare=False)
    r = yield from s.battle([encounters.Team("", [c], wild=True)], WITH, size=(2, 1), music="boss", backdrop=backdrop, kind="boss", coins=0, boss=dict(calm=True, **boss), **kw)
    s.st.see(species)
    return r == "win"


def once(s, key):
    """True the first time: long talks are not repeated when a step is tried again."""
    if key in s.st.played_scenes:
        return False
    s.st.played_scenes.append(key)
    return True


# ================================================================ C1
C1 = Quest("C1", "Three Sounds", "C", "prologue_done", reward="Whoever can stand still hears more. The lake thinks so, too.",
           blurb="The musician Orrin believes that the forgotten verses of the Song are still out there, waiting to be listened to.")


@C1.step("Visit the musician Orrin in the Conservatory of Ariamere.", at="@ariamere/conservatory", on="talk orrin", base="ariamere/conservatory", cast=["orrin 12,6 up"])
def c1_orrin(s):
    s.face("orrin", "up")
    i = yield from s.talk("""
        | A man with a feather in his hat is standing in front of the organ. He has one finger raised, and he does not move.
        orrin| Psst. ... There is a rest here.
        @wait 1.2
        orrin| ... Still.
        @wait 1.0
        @face orrin player
        orrin:happy| *Now.* Thank you. I wrote it yesterday. It is the best part of the piece. Unfortunately everybody always claps into it.
        orrin| You are {player}. The professor wrote that you have a music box that stops too early. May I?
        @sfx musicbox
        @wait 2.4
        | Four notes. Then the box waits.
        orrin:surprised| ... But it does not stop too early. Do you hear that? It is *waiting*. As if it were somebody else's turn.
        orrin| This is the refrain. Everybody in Lirien can hum it, even the garden gate. But once upon a time the Song had *verses*. Four of them, one for every season, one for every corner of the land.
        orrin:sad| Since the night of Canticle nobody remembers them. There are people who sang them for fifty years. They open their mouths, and then they look at you as if they had walked into a room and forgotten why.
        ? Are they gone for ever? / What rhymes with "season"?
    """)
    i = yield from s.talk(("""
        orrin| One does not lose a song like a glove. ... Well. I have lost eleven gloves, and not one of them was *gone*. They were all somewhere.
    """ if i == 0 else """
        orrin:happy| "Reason". "Treason". "Freezin'". You see? One could start right away!
    """) + """
        orrin| I believe that the land still knows them. It is only that nobody asks. And those who ask do not wait for the answer.
        orrin| We could go and look for them. But first of all one has to be able to *listen*. Can you?
        ? Of course! / Sorry, what did you say?
    """)
    yield from s.talk(("""
        orrin| That is what everybody says. It is usually the last thing that they hear.
    """ if i == 0 else """
        orrin:happy| Ha! ... Very good. Honest people have better ears.
    """) + """
        orrin| There are three sounds at Lake Legato that nobody knows, because everybody only ever walks past them. The first one is at the end of the *long pier*, here in town.
        orrin| Go there. Stand at the very end. And then: nothing. *Stand still* and wait. It comes by itself.
    """)


@C1.step("The first sound: stand at the very end of the long pier in Ariamere and keep still.", at="world:123,68", on="still 123,68,1", base="world")
def c1_pier(s):
    yield from s.talk("""
        | At first you hear nothing. Then you hear that the nothing is made of a great many things.
        @sfx splash
        | The water under the planks says something. It thinks about it. It says it once more, a little differently.
        @wait 0.6
        @sfx note_down
        @wait 0.8
        @sfx note_right
        @wait 0.6
        | And far out, where there is nothing to be seen, somebody answers: *ding. ... dong.* A bell buoy, older than the town. It rocks as the lake breathes.
    """)
    s.spawn("orrin", "123,72", "up")
    yield from s.approach("orrin", "player")
    yield from s.talk("""
        orrin:happy| You have heard it. One can see that from behind. Your ears are standing differently.
        orrin| When I was little and could not sleep, that buoy always... no. That is not possible. I was not here when I was little. ... Strange. Never mind.
        orrin| That was the wet one. The second one is dry. On the *north shore*, where the reeds are. It needs wind. And wind only comes if one does not call it.
    """)


@C1.step("The second sound: walk round the lake to the reeds on the north shore, and keep still.", at="world:130,52", on="still 130,52,2", base="world")
def c1_reeds(s):
    yield from s.talk("""
        | No wind. A dragonfly sits down on your shoe, thinks better of it and flies on.
        @wait 0.7
        @sfx wind
        | Then it comes across the lake, and the reeds bow, one after the other. Every one of them has a note of its own. Somebody has bitten them all off at different lengths.
        | It sounds as if a finger were running along a very long flute.
    """)
    s.critter("gull", "Gullip", "131,52")
    s.actor("gull").ghost = True
    s.hop("gull")
    yield from s.tell("A Gullip lands, looks you up and down, and takes you for a post. It makes itself comfortable.")
    s.spawn("orrin", "127,50", "down")
    yield from s.walk("orrin", "129,51")
    s.face("orrin", "player")
    i = yield from s.talk("""
        orrin| Do not move. You have been accepted as a post. That is a great honour. They only sit down next to things that do not want anything from them.
        orrin| It is the Nibbits who cut the reeds. They have no idea that they are building a flute. I find that this is true of most people.
        orrin| The third sound does not exist by day. On the *west shore*, after dark. I will bring sandwiches.
        ? Let's wait there until it is dark. / I still have things to do.
    """)
    if i == 0:
        yield from s.time_to(20.6, "Orrin has brought four sandwiches and forgotten the bread. It is a very nice evening.")


CHOIR = ["cr#1 117,60 left mon=Croakle", "cr#2 118,59 left mon=Croakle", "cr#3 119,58 left mon=Croakle", "cr#4 116,61 up mon=Croakle", "cr#5 116,57 down mon=Croakle"]


@C1.step("The third sound: go to the west shore of Lake Legato at night, and keep still. Quite still.", at="world:115,59", on="still 115,59,2", night=True, base="world", cast=CHOIR)
def c1_choir(s):
    if once(s, "c1_choir"):
        yield from s.talk("""
            | A moment ago there was singing here. But when you came, the whole bank shut its mouth, and it has been staring at you ever since.
            | You stand there. You stand there until the night has forgotten you.
            @wait 0.6
            @sfx note_down
            | One begins. *Croak.* Another one answers. A third. And then the entire shore, and every one of them is singing something different, and all of it together is right.
        """)
        s.spawn("orrin", "113,58", "right")
        yield from s.talk("""
            orrin| (Do you notice? No conductor. Nobody is beating time. They listen to *each other*. That is all. People study for forty years and never find out.)
            @wait 0.4
            @shake 0.8
            @sfx roar
            | *BOOOOORK.*
            orrin:surprised| ... Oh, dear. The bass.
        """)
    else:
        s.spawn("orrin", "113,58", "right")
    s.critter("bass", "Bogbellow", "116,59")
    s.hop("bass")
    yield from s.talk("""
        | Something as big as a cupboard has climbed out of the reeds. It is singing so loudly that it hears nothing but itself. One after another, the small ones fall silent.
        orrin| It means well. It has only forgotten that there are others. We have to get its attention. Politely. Do you have anything heavy?
    """)
    if not (yield from guardian(s, "Bogbellow", 0, dict(hp=1.7, shield=2, phases=[dict(at=0.5, text="Bogbellow has to breathe in. For the first time tonight it hears the others. It looks surprised.", shield=2, stat={"atk": -1})],
                                                        end="Bogbellow closes its mouth and listens. It even blushes a little."), "marsh")):
        return "stay"
    yield from s.talk("""
        | Bogbellow slides back into the water up to its eyes. And then it sings along: quite softly, quite deep, exactly where something had been missing.
        orrin:happy| And now you. Turn the crank!
    """)
    if not (yield from sing(s, 5, "The night concert", tries=4, start=3)):
        return "stay"
    yield from s.talk("""
        | For the length of one song there is nobody on the whole lake who is alone.
        @wait 0.6
        orrin| I have been looking for the verses for eleven years. Always on my own. One hears better like that, I thought.
        orrin| Now I believe: one only hears *oneself* better.
        orrin| The verses are in the four corners of the land. The year begins in the west. In Murmurwood there is a tree that has been humming since before there were people. *Old Cantor.*
    """)
    yield from recruit(s, "orrin", "When I am thinking, I walk into lamp posts. It would be practical to have somebody with me who says \"lamp post\". May I come along?")
    s.rep("scholars", 20)
    yield from s.give("Tuning Fork")


# ================================================================ C2
C2 = Quest("C2", "The Voice in the Egg", "C", "C1", reward="The Spring Verse, a green string, and somebody small who thinks that you are the world.",
           blurb="Old Cantor has been holding a single note for twenty years. Somebody has to tell it how the song goes on.")
CHICKS = ["chick#1 82,16 down mon=Trillet if=!C2_a", "chick#2 101,18 left mon=Trillet if=!C2_b", "chick#3 86,30 up mon=Trillet if=!C2_c"]


@C2.step("Go to Old Cantor, the giant tree in the heart of Murmurwood.", at="@wild/old_cantor", on="enter wild/old_cantor", base="wild/old_cantor", cast=["orrin 5,6 up", "fennimore 8,5 left"], props=["egg nest:0 6,4"])
def c2_tree(s):
    yield from s.walk("player", "6,7")
    s.ow.player.dir = "up"
    yield from s.talk("""
        fennimore| Come in, come in. Mind your heads. The tree is ticklish there.
        orrin| It is humming. One single note. An A. ... No. It is *holding* it. The way one holds a door open for somebody.
        fennimore| It has been holding that note for twenty years. Before that, it sang. Every spring, when the first egg of the year hatched up here. I was there, as a boy. I know exactly what it *felt* like. I only do not know any more what it was that I heard.
        | In the middle of the moss lies a single egg, as white as chalk.
        fennimore| That is the first one this year. It ought to have hatched long ago. But it is afraid.
        | Orrin kneels down and puts his ear to the shell. He stays like that for quite a while.
        orrin| There is somebody in there. He is practising. ... And he believes that he is the only one.
    """)
    if s.has("west_frozen") and not s.has("west_free"):
        yield from s.say("fennimore", "And now there is snow outside. In the wrong season. I would not come out, either.", mood="sad")
    yield from s.talk("""
        fennimore| It has three siblings. Rascals, all of them! They hatched last year, and they have been playing *hide-and-seek* round the tree ever since. If the little one could hear them...
        orrin:happy| Then we will seek. Prick up your ears, {player}: whoever hides usually giggles.
    """)


def c2_giggle(s):
    """The chicks give themselves away when one is near."""
    p = s.ow.player
    if s.ow.area.name == "world" and (p.x + p.y) % 3 == 0:
        for k, a in s.ow.people.items():
            if k.startswith("chick") and abs(a.x - p.x) + abs(a.y - p.y) < 12:
                a.show("p_note", 1.0)
                s.sfx("note_up")


@C2.step("Three young Trillets are playing hide-and-seek around Old Cantor. Find them! They giggle when you are close.", at=None, on="talk chick", base="world", cast=CHICKS, watch=c2_giggle)
def c2_chicks(s):
    f = s.ow.front()
    k = next((k for k, a in s.ow.people.items() if k.startswith("chick") and (a.x, a.y) == f), None) or next(k for k in s.ow.people if k.startswith("chick"))
    n = int(k[-1])
    s.actor(k).busy = True
    yield from s.tell({1: "The Trillet has hidden behind its own wing. It is quite sure that you cannot see it.", 2: "This one gives itself away because it giggles in thirds.", 3: "This one has won. Nobody has found it for two days. It is very proud and very hungry."}[n])
    s.flag("C2_" + "abc"[n - 1])
    s.hop(k)
    s.ow.puff(*s.actor(k).pixel(), 6)
    yield from s.vanish(k)
    left = 3 - sum(s.has("C2_" + c) for c in "abc")
    if left:
        yield from s.tell("It flutters off towards the tree. *%d* still missing." % left)
        return "stay"
    yield from s.tell("It flutters off towards the tree. Those were all three of them!")


@C2.step("The siblings are home. Go back into Old Cantor.", at="@wild/old_cantor", on="enter wild/old_cantor", base="wild/old_cantor", cast=["orrin 5,6 up", "fennimore 8,5 left", "chick#1 5,4 right mon=Trillet", "chick#2 7,4 left mon=Trillet", "chick#3 6,5 up mon=Trillet"], props=["egg nest:0 6,4"])
def c2_egg(s):
    yield from s.walk("player", "6,6")
    s.ow.player.dir = "up"
    yield from s.talk("""
        | Three Trillets are sitting round the egg and chirping all at once. They tell it everything: the wood, the wind, the berries, who won.
        @wait 0.6
        @sfx note_up
        | Somebody knocks on the inside of the shell. *Tap. Tap.*
        orrin| Now no "come on", {player}. Only *answer*. Always exactly what it says. Then it knows that somebody has heard it.
    """)
    if not (yield from sing(s, 6, "The voice in the egg", tries=4, start=2, song=SPRING)):
        yield from s.tell("The egg has withdrawn. Come in again when you are ready to listen.")
        yield from s.warp("world:89,20", "down")
        return "stay"
    s.sfx("break")
    s.unprop("egg")
    c = s.critter("baby", "Trillet", "6,4")
    c.hop = 0.34
    s.music("prelude")
    yield from s.talk("""
        | The shell cracks. Something very small, very damp and very indignant looks out. It takes a breath.
        | And the *tree sings*.
    """)
    yield from verse(s, "spring")
    yield from s.talk("""
        fennimore:surprised| That... that is it. *That is it!* "Do not go helping, and do not say 'come'." My mother used to sing that when I was learning to... excuse me. I have got moss in my eye.
        orrin| It was there the whole time. It was only waiting for somebody else to dare to go first.
        | A long green thread hangs down from the bark, as fine as hair. When you touch it, it hums.
        orrin:happy| A string! One does not get that every day. I will wind it round my finger. With three more of them, one could build something.
        | The small Trillet has decided that yours is the first face in the world. It hops after you.
        fennimore| Take it with you. It wants to know whether the rest of the world is as loud as its siblings.
    """)
    s.remove("baby")
    yield from s.gift("Trillet", max(5, int(s.level()) - 2))
    yield from s.say("orrin", "Summer lives in the south. On the *Lull Downs*, below Meadowsong, there is a stage without a roof and without a curtain. I have always wanted to know who is on.")


# ================================================================ C3
C3 = Quest("C3", "A Drum Out of the Blue", "C", "C2", reward="The Summer Verse, a golden string, and a sheep that sang along.",
           blurb="The Sunstage on the Lull Downs is older than every town. Its four stones want to be struck in the right order.")
STONES = {"47,139": "north", "55,145": "east", "47,151": "south", "39,145": "west"}
MENHIRS = ["st_n dolmen:0 47,139", "st_e dolmen:0 55,145", "st_s dolmen:0 47,151", "st_w dolmen:0 39,145"]


@C3.step("Go to the Sunstage on the Lull Downs, south of Meadowsong.", at="world:47,145", on="step 47,145,5", base="world", cast=["orrin 46,146 right"], props=MENHIRS)
def c3_stage(s):
    yield from s.walk("player", "47,146")
    s.face("orrin", "player")
    i = yield from s.talk("""
        orrin| The *Sunstage*. Whoever built it had no roof and no curtain. Only the sun.
        | Four stones stand around the stage: one in the north, one in the east, one in the south, one in the west. Something has been carved into the floor in the middle.
        paper| I begin where the day begins.|I am loudest where it stands highest.|I grow soft where it goes to bed.|And last of all I greet the one whom it never visits.
        orrin| When one strikes the stones, they sound. But they insist on the right order. I tried it once. A sheep was offended.
        ? Who is speaking there? / And what is the right order?
    """)
    yield from s.say("orrin", "The Song. It always talks about itself. Artists." if i == 0 else "If I knew that, the sheep would still be talking to me.", mood="happy")


@C3.step("Strike the four stones of the Sunstage in the right order. \"I begin where the day begins...\"", at=None, on="use " + "|".join(STONES), base="world", cast=["orrin 46,146 down"], props=MENHIRS)
def c3_stones(s):
    ow = s.ow
    d = STONES["%d,%d" % ow.front()]
    order = ("east", "south", "west", "north")
    n = s.st.memory.get("c3", 0)
    x, y = ow.player.pixel()
    s.sfx({"east": "note_right", "south": "note_down", "west": "note_left", "north": "note_up"}[d])
    ow.puff(x, y - 40, 8)
    if d != order[n]:
        s.st.memory["c3"] = 0
        yield from s.tell("The note hangs in the air, a bit crooked. All the stones fall silent again. Somewhere a sheep shakes its head." if n else "The stone sounds, but nothing answers. That cannot be the beginning.")
        return "stay"
    s.st.memory["c3"] = n + 1
    if n < 3:
        yield from s.tell(("The *eastern* stone sounds, clear and cool, like the first hour of a day.", "The *southern* stone joins in, so loudly that your hat would fly off if you had one.", "The *western* stone hums along, soft and red. Three of them are sounding now. Who is still missing?")[n])
        return "stay"
    s.st.memory.pop("c3")
    yield from s.talk("""
        | The *northern* stone was the only one that had never been warm. Now it is. The whole stage begins to hum.
        orrin:surprised| {player}? That dark thing up there. That was not there just now.
    """)


@C3.step("A thunderstorm out of the blue! Go back to the middle of the Sunstage.", at="world:47,146", on="step 47,146,2", base="world", cast=["orrin 46,146 right"], props=MENHIRS, music="boss")
def c3_storm(s):
    ow = s.ow
    s.weather("storm")
    ow.dark_goal = 0.3
    yield from s.walk("player", "47,146")
    ow.player.dir = "up"
    s.sfx("thunder")
    s.shake(1.0)
    ow.flash = 1.0
    c = s.critter("sun", "Solstallion", "47,143")
    c.hop = 0.34
    yield from s.talk("""
        | Between two flashes of lightning it is standing there: as golden as noon, with a mane made of light. *Solstallion.*
        orrin| It does not want to hurt us! It wants to know whether we can keep up with a thunderstorm! *Louder*, {player}!
    """)
    ok = yield from guardian(s, "Solstallion", 3, dict(hp=2.5, acts=2, shield=3, phases=[dict(at=0.55, text="Solstallion stamps its hoof. The thunder comes in, exactly on the beat!", shield=3, stat={"atk": 1}),
                                                                                       dict(at=0.2, text="The clouds tear open. Solstallion is shining so brightly that one has to laugh.", weather="sunny", help=0.3)],
                                                         end="Solstallion throws back its head. That was exactly loud enough."), "stage")
    if not ok:
        s.weather("")
        return "stay"
    s.weather("sunny")
    ow.dark_goal = 0.0
    s.music("festival")
    for i, (sp, at) in enumerate((("Fluffin", "44,148"), ("Nibbit", "50,147"), ("Fluffin", "51,144"), ("Croakle", "43,144"), ("Zapling", "49,149"))):
        a = s.critter("aud%d" % i, sp, at)
        a.happy = 9.0
    s.spawn("f1", "45,150", "up", "farmer", "Farmer")
    s.spawn("f2", "49,151", "up", "kid", "Boy with a pot")
    yield from s.talk("""
        | The last thunder rolls away across the sea. And one after another they all come out again who had been hiding from the storm: Fluffins, Nibbits, a farmer, a boy with a saucepan.
        | Nobody has asked them to. They simply join in.
    """)
    yield from sing(s, 7, "Everybody at once", tries=9, start=3, song=SUMMER)
    yield from verse(s, "summer")
    yield from s.talk("""
        orrin:happy| That was wrong! All of it! The farmer sang in E, the boy sang in saucepan, and it was the most beautiful thing that I have ever...
        @wait 0.5
        orrin| When I was little, I was afraid of thunder. Somebody always used to count with me. "One, two, three, and it is only a drum." ... And then it really was only a drum.
        ? Who was that? / That is a good trick.
        orrin:sad| I do not know any more. I only remember the hand.
        | On the southern stone hangs a long golden hair. It is still warm. Orrin winds it round his finger, next to the green one.
        @vanish sun
    """)
    s.weather("")
    yield from s.give("Big Drum")
    yield from s.give("Sun Crystal")
    yield from s.say("orrin", "Autumn, then. In the *Russet Hills*, on the way to Rondo, there is a ring of stones. One goes there when it gets dark. Do not ask me why. I have always been told: *when it gets dark*.")


# ================================================================ C4
C4 = Quest("C4", "What the Stones Keep", "C", "C3", reward="The Autumn Verse, a string of silver and black, and lighter pockets.",
           blurb="After the harvest people used to go to the Harvest Stones and leave something there. It was never wheat.")


@C4.step("Go to the Harvest Stones in the Russet Hills.", at="world:218,79", on="step 218,79,4", base="world", cast=["orrin 217,79 right"])
def c4_ring(s):
    yield from s.walk("player", "218,80")
    s.face("orrin", "player")
    yield from s.talk("""
        orrin| Seven stones. There used to be eight. One of them got up and left, they say. I would like to know where it lives now.
        | Every stone has a face. Wind and rain have washed it out until nothing is left but the attention.
    """)
    if s.st.phase not in ("dusk", "night"):
        i = yield from s.ask("orrin", "It is too bright. They are still asleep. We could sit down here until it gets dark. I have brought an apple. It has already been bitten into, but only by me.", ["Wait until dusk", "I will come back in the evening"], 1)
        if i == 0:
            yield from s.time_to(18.6, "You share the apple. The shadows of the stones grow until they touch each other.")


@C4.step("Stand in the ring of the Harvest Stones when it is getting dark.", at="world:218,79", on="step 218,79,2", night=True, base="world", cast=["orrin 217,79 right"], music="mystery")
def c4_dusk(s):
    yield from s.walk("player", "219,79")
    s.face("player", "orrin")
    if once(s, "c4_dusk"):
        i = yield from s.talk("""
            | Between day and night there is a moment that belongs to neither of them. It seems to you that the stones have opened their eyes.
            orrin| They are not statues. They are the *audience*. In the old days everybody came here after the harvest and told them what they had lost that year. One was allowed to leave it here. And then one walked home, a bit lighter.
            orrin| I will begin. I lose things all the time. Umbrellas. The way. The thread. ... But I believe that does not count.
            @wait 0.8
            orrin:sad| I have lost where I come from. My first memory is sand in my mouth and a song in my ear. A caravan found me, in the dunes behind Canticle. I was seven. Or eight. They asked me what I was called, and I said: "Ori". They thought that something was missing at the end, and so they added it.
            orrin| I have never been sad about it. One cannot miss somebody whom one does not remember. That is what I always thought.
            | One of the stones hums, very low.
            orrin| It has taken it. ... Now you, if you like.
            ? My grandmother. / The way home, now and then. / Nothing yet.
        """)
        yield from s.talk(("""
            | You tell them about Alda. About her hands, about the crank of the music box, about the last letter. The stones listen as only stones can.
            orrin| I do not believe that you have lost her. You have only got to carry her yourself now.
        """, """
            orrin:happy| That is the very best sort of way.
            | A stone hums. It sounds as if it knew that one.
        """, """
            orrin| Then you still have everything ahead of you. I mean that nicely. ... I do not know whether I mean that nicely.
        """)[i])
        s.weather("fog")
        s.shake(0.7)
        s.sfx("shield")
        yield from s.talk("""
            | Fog rises out of the grass. And two of the stones take a step forward.
            orrin:surprised| That is *not* in any of the books.
            orrin| Hold on tight, {player}! First they want to see that we can hold on. Only then do they show us how to let go!
        """)
    s.weather("fog")
    lv = int(s.level()) + 2
    r = yield from s.battle([encounters.Team("", [Creature("Runeguard", lv, smart=True, rare=False), Creature("Gargrim", lv, smart=True, rare=False)], wild=True)], WITH, size=(2, 2), music="boss", backdrop="autumn", coins=0)
    if r != "win":
        s.weather("")
        return "stay"
    s.music("autumn")
    c = s.critter("eq", "Equinoxen", "212,77")
    yield from s.talk("""
        | The two stones go back to their places as if nothing had happened. One of them is missing a piece of its nose.
        | Then something else comes through the fog. It is half light and half dark, and it is very heavy, and yet not one leaf rustles under its hooves. *Equinoxen.*
    """)
    c.ghost = True
    yield from s.walk("eq", "216,81")
    yield from s.wait(0.4)
    yield from s.talk("""
        | It stops between you and looks from one to the other for a long time, as if it were weighing something. It seems to come out even.
        orrin| (Listen. The leaves.)
    """)
    if not (yield from sing(s, 7, "The song of the stones", tries=4, start=3, song=AUTUMN)):
        s.weather("")
        return "stay"
    yield from verse(s, "autumn")
    yield from s.walk("eq", "222,83")
    yield from s.vanish("eq")
    s.weather("")
    yield from s.talk("""
        orrin| "Open your hand." ... I used to believe that this verse was sad. It is not sad at all. It is only finished.
        | A long hair is hanging from a thorn, one half silver and one half black. The third string.
        orrin| Only winter is left. But before that I would like to ask somebody a question. In *Canticle*, deep below the temple, there is a stone that answers. A *lyrestone*. It is said that one has to bring it three verses before it even listens.
    """)
    yield from s.give("Grit Band")
    yield from s.give("Amber", 3)


# ================================================================ C5
C5 = Quest("C5", "A Lullaby in Stone", "C", "C4", reward="A song that belongs to nobody. Or to somebody after all.",
           blurb="Below the temple of Canticle stands a stone that answers. Orrin has a question for it.")


@C5.step("Go to the temple of Canticle together with Orrin.", at="@canticle/temple", on="enter canticle/temple", base="canticle/temple", cast=["orrin 13,10 up", "ibis 9,8 right"])
def c5_temple(s):
    yield from s.walk("player", "12,10")
    s.face("orrin", "player")
    s.face("ibis", "player")
    yield from s.talk("""
        ibis| You want to go down to the lyrestone? Good luck! I have been singing to it for eleven years. Arias. Marches. Once a shopping list. It has not even cleared its throat.
        orrin| Perhaps you should have asked it something.
        ibis:surprised| ... Asked it something.
    """)
    if s.has("underhall_open"):
        yield from s.say("orrin", "The slab is open. Somebody has been here with two hands and a friend. Oh. *You* have.")
        return
    yield from s.talk("""
        | At the foot of the stairs there is a slab of stone with two lyres. There is a hollow for a hand in each of them.
        ibis| It only opens for two. I have no assistant. I have only ever had teaspoons.
        @walk player 13,8
        @walk orrin 12,8
        @face player up
        @face orrin up
        orrin| At the same moment. One, two, three... no. That was in four-four time. The slab is in three-four. Again. *One*, two, three, *one*...
        @sfx shield
        @shake 1.0
        | The stone sinks into the floor as if it had only been waiting for company.
        ibis:happy| It DANCES! It wanted to DANCE! Eleven years!
    """)
    s.flag("underhall_open")


RIDDLES = (("*Say my name, and I am gone. What am I?*", ["An echo", "Silence", "Soup"], 1),
           ("*The more of me you take, the more of me you leave behind you. What am I?*", ["Steps", "Time", "Soup"], 0),
           ("*I was given to you, and yet the others use me more often than you do. What am I?*", ["Your hat", "Your soup", "Your name"], 2))


@C5.step("Find the lyrestone in the Underhall, below the temple. It stands in the oldest room, in the north.", at="underhall:32,10", on="step 32,10,3", base="underhall", cast=["orrin 31,11 up", "sphinx 32,7 down mon=Sphynxar"], music="ruins")
def c5_sphinx(s):
    yield from s.walk("player", "32,9")
    s.ow.player.dir = "up"
    if once(s, "c5_sphinx"):
        yield from s.talk("""
            | In front of the lyrestone there is something that you take for a statue, until it yawns.
            | *Sphynxar* looks at you as one looks at visitors without an appointment. The question is not spoken. It is simply there, in the middle of your head.
        """)
    right = 0
    for q, ch, a in RIDDLES:
        i = yield from s.tell(q, choices=list(ch))
        if i == a:
            right += 1
            s.sfx("ok")
        else:
            s.sfx("no")
            if ch[i].endswith(("Soup", "soup")):
                yield from s.say("orrin", "Soup is *always* a possible answer. It was only not the right one.", mood="happy")
    yield from s.tell(("Sphynxar sighs. It has seldom been so disappointed.", "Sphynxar tilts its head. One out of three. It has met worse.", "Sphynxar nods, slowly. Two. Not bad, for people with so few legs.", "Sphynxar raises both eyebrows. *Three.* It gets up out of pure respect.")[right],
                      "But in front of the stone it is not only the head that counts.")
    ok = yield from guardian(s, "Sphynxar", 2, dict(hp=2.6 - 0.3 * right, acts=1 if right == 3 else 2, shield=3, phases=[dict(at=0.5, text="Sphynxar smiles. That is almost worse than before.", shield=3, stat={"mag": 1})],
                                                      end="Sphynxar lies down again and moves over a little. Just enough."), "ruins")
    if not ok:
        return "stay"
    yield from s.walk("sphinx", "35,8")
    s.face("sphinx", "left")


@C5.step("Ask the lyrestone.", at="underhall:32,6", on="step 32,8,2", base="underhall", cast=["orrin 31,7 up", "sphinx 35,8 left mon=Sphynxar"], music="ruins")
def c5_stone(s):
    st = s.st
    yield from s.walk("player", "32,7")
    s.ow.player.dir = "up"
    yield from s.talk("""
        | Orrin takes his lute off his back. He plays the three verses, one after another, not like somebody who is playing something for you, but like somebody who is introducing himself.
        @wait 0.5
        @sfx harp
        | The strings of stone begin to tremble.
        orrin| And now the question. *What are you still waiting for?*
        @wait 1.0
        @music off
    """)
    for d in LULLABY:
        s.sfx("note_" + d)
        yield from s.wait(0.42)
    yield from s.talk("""
        | It is a lullaby. It is quite short. It goes down, and down again, and then up once more, like somebody who puts their head round the door one last time.
        | Orrin is humming along. He has been humming along since the *first note*.
        orrin:surprised| ... How did I know that?
        ? You know this song? / You must have heard it somewhere.
        orrin| I have always known it. I hum it when I cannot sleep. I thought that I had made it up myself.
        orrin:sad| It does not belong to the Song at all. It is not even good, the third note is far too long. Somebody must have sung it down here. So often that the *stone* learned it by heart.
    """)
    yield from sing(s, 6, "Orrin's lullaby", tries=9, start=4, song=LULLABY)
    yield from s.talk("""
        | At the foot of the lyrestone, at about the height of a child's knee, somebody has scratched something into the rock with a nail.
        paper| S + O WERE HERE.|IT IS VERY BORING.|S SAYS ONLY ONE MORE HOUR.|S ALWAYS SAYS THAT.
        orrin| O.
        @wait 1.2
        orrin| There are a lot of names with O.
    """)
    if st.has("ori_name"):
        i = yield from s.tell("You think of what Coda said on the stairs of the Spire. *She talks to somebody who is not there. She calls him Ori.*", choices=["(Tell him.)", "(Not yet.)"])
        if i == 0:
            yield from s.talk("""
                | You tell him. For as long as a whole song lasts, he does not say anything.
                orrin:sad| Sordina. ... S.
                orrin| Please do not say anything more. If it is not true, I will have lost her twice.
                orrin| First I would like to know how the Song ends. And then I will go to her and ask her whether she knows this one.
            """)
            s.flag("sibling_told")
        else:
            yield from s.tell("You keep it to yourself. Some things have to be said at the right moment. Or by the right person.")
        s.flag("sibling_hint")
    yield from s.talk("""
        orrin| Come. Only one verse is left, up on *Tremolo Summit*. Take a scarf. I am taking two. I always lose one.
    """)
    yield from s.give("Lullaby Orb", 3)
    yield from s.give("Sun Disc")


# ================================================================ C6
C6 = Quest("C6", "Stand Still If You Are Lost", "C", "C5", reward="The Winter Verse. And the Season Harp: four strings, four seasons, and you choose which.",
           blurb="The last verse is said to be on Tremolo Summit, above the clouds. The only thing up there is wind. And a rule.")


@C6.step("Climb Tremolo Summit, in the far north. The way up leads through the Glasswind Cave, at the western edge of Cadenza.", at="@cadenza/glasswind", on="enter summit", base="summit", cast=["orrin 23,42 up"], music="snow")
def c6_foot(s):
    yield from s.walk("player", "24,42")
    s.face("orrin", "player")
    s.face("player", "orrin")
    i = yield from s.talk("""
        orrin| Up here the wind takes every word out of your mouth and does not give it back.
        | He takes off one of his two scarves. He ties one end to his bag and the other end to yours.
        orrin| There is one rule for the mountain. *If you get lost, stand still.* Whoever is searching has to walk. Whoever is lost has to stand still. Otherwise you only keep running past each other.
        ? Where did you get that rule? / Understood.
    """)
    yield from s.say("orrin", "... I do not know. I have always had it. Somebody must have told me very often." if i == 0 else "Good. Say it once more. Somebody always made me say it once more.")


@C6.step("Climb on up to the peak.", at="summit:14,20", on="step 14,20,4", base="summit", music="snow")
def c6_storm(s):
    ow = s.ow
    s.weather("snow")
    s.sfx("wind")
    s.shake(0.8)
    yield from s.tell("The wind drops for a moment. Then it comes back from all sides at once, and it has brought the whole mountain with it.")
    if s.actor("orrin"):
        s.emote("orrin", "!")
    ow.flash = 1.0
    s.sfx("rain")
    yield from s.say("orrin", "{player}? Pla-", mood="surprised")
    yield from apart(s, everybody=True)
    s.weather("fog")
    yield from s.tell("White. Above, below, everywhere. The scarf on your bag has gone slack.")


def c6_lost(s):
    if s.ow.area.name != "summit":
        return None
    n = s.st.bump("c6_steps")
    if n % 26 == 0:
        return s.tell(("You think that you have passed this rock before. Or was it a different one? What was the rule again?", "There are footprints in the snow! ... They are your own.", "What did Orrin say? *Whoever is searching has to walk. Whoever is lost...*")[n // 26 % 3 - 1])


@C6.step("You have lost Orrin in the blizzard. What was the rule of the mountain?", at=None, on="still 24,24,40", base="summit", music="hush_soft", watch=c6_lost)
def c6_found(s):
    st, ow = s.st, s.ow
    yield from s.talk("""
        | You stand still. It is difficult. Everything in you wants to run.
        | The cold is counting. A hundred. Two hundred. You take out the music box and turn the crank, so that there is something of you to be found.
        @sfx musicbox
        @wait 2.4
        | Four notes. Then the box waits.
        @wait 1.4
        | And somewhere in all that white somebody hums the next four.
    """)
    p, m = ow.player, ow.area.map
    at = next(((p.x + dx * r, p.y + dy * r) for r in (6, 5, 4, 3, 2, 1) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
               if m.inside(p.x + dx * r, p.y + dy * r) and not m.is_solid(p.x + dx * r, p.y + dy * r) and m.path((p.x + dx * r, p.y + dy * r), (p.x, p.y), 300)), (p.x, p.y))
    s.spawn("orrin", "summit:%d,%d" % at)
    yield from s.approach("orrin", "player", run=True)
    yield from s.talk("""
        orrin:surprised| There you are! *There* you are! You stood still!
        ? You told me to! / I was afraid.
        orrin:sad| Nobody ever does that. ... I was afraid, too.
        orrin| {player}. Just now, when I was searching for you, I remembered something. I was in a storm once. I was very small. And I stood still, as I had been told to. For a very, very long time.
        orrin| And nobody came.
        @wait 0.9
        orrin| I always thought that I had been forgotten. But maybe somebody *ran*. Everywhere. And always just past me.
        | The wind has died down. For a while neither of you says anything. Then he ties the scarf again, this time with a double knot.
    """)
    s.weather("")
    s.remove("orrin")
    yield from together(s)


@C6.step("Go up to the pedestal on the peak of Tremolo Summit.", at="summit:27,9", on="step 27,9,3", base="summit", cast=["orrin 26,10 up", "owl 27,7 down mon=Boreowl"], music="snow")
def c6_peak(s):
    st, ow = s.st, s.ow
    yield from s.walk("player", "27,10")
    ow.player.dir = "up"
    if st.phase != "night":
        yield from s.time_to(22.0)
    s.weather("clear")
    if once(s, "c6_peak"):
        yield from s.talk("""
            | Up here there is no wind any more. You are standing above the clouds. Over you the sky is moving, green and violet, as slowly as if somebody were turning over in their sleep.
            | On the pedestal sits an owl as tall as a door, and as white as a page on which nobody has written anything yet. *Boreowl.*
            orrin| (Very quietly.) It has been listening to us since the foot of the mountain. I believe that it wants to hear whether we mean it.
        """)
    ok = yield from guardian(s, "Boreowl", 3, dict(hp=2.6, acts=2, shield=4, phases=[dict(at=0.6, text="Boreowl spreads its wings. For a moment there is no mountain any more, only stars.", shield=3, weather="snow"),
                                                                                    dict(at=0.25, text="Boreowl folds its wings together. It has heard enough. It only wants to know how it ends.", stat={"atk": -1, "mag": -1}, help=0.3)],
                                                     end="Boreowl closes its eyes, one after the other."), "ice")
    if not ok or not (yield from sing(s, 8, "The song in the ice", tries=4, start=4, song=WINTER)):
        s.weather("")
        return "stay"
    yield from verse(s, "winter")
    yield from s.talk("""
        orrin| "There is a light on, however late."
        orrin:sad| ... I would so like to know *where*.
        | Boreowl plucks a feather from its wing and lays it in the snow. The quill is as thin as a hair. When you blow on it, it hums.
        orrin:happy| The fourth string! Give me your hand, a knife and a quarter of an hour.
        | It takes forty minutes. Then it is finished: a small harp made of driftwood, with one string for each season.
    """)
    yield from s.vanish("owl")
    s.weather("")
    yield from s.give("Season Harp")
    yield from s.tell("With the *Season Harp* you can call any season you like: use it from your bag, under the open sky. Only the north keeps its winter. The north is a little hard of hearing.")
    yield from s.talk("""
        orrin| I have a letter in my bag. I have had it since Tuesday. *Port Chorus* wants a concert. All four verses, in the arena. With six hundred seats.
        ? That's wonderful! / And what did you write back?
        orrin| I wrote back "no". ... I believe that I forgot to post it.
    """)


# ================================================================ C7
C7 = Quest("C7", "Six Hundred Croakles", "C", "C6", reward="A whole hall that sang, and a small wooden whistle.",
           blurb="Port Chorus wants to hear the four verses. Their finder is hiding between the towels.")


@C7.step("Orrin's concert is tonight. Find him in the arena of Port Chorus.", at="@chorus/arena", on="talk orrin", base="chorus/arena", cast=["orrin 3,15 down", "vox 6,13 left"])
def c7_towel(s):
    s.face("vox", "player")
    i = yield from s.talk("""
        vox:surprised| (whispers as loudly as other people shout) He is behind the COUNTER! He has been sitting there since TWO! In a few hours six hundred people are coming, and my STAR is sitting between the TOWELS!
        orrin:sad| Go away, please. I am a towel.
        ? You are not a towel. / You are a very beautiful towel.
        orrin| I have never played to more than three Croakles and one Gullip. There are six hundred seats out there. I have counted them. Every single one has two armrests. That makes one thousand two hundred.
        orrin:sad| What if I forget the verses? *Everybody* has forgotten them. Perhaps it is catching.
        ? Imagine that they are Croakles. / I will stand right next to you. / Then don't play.
    """)
    yield from s.say("orrin", ("... Six hundred Croakles. ... That would be *wonderful*.", "Right next to me? ... Good. And cough if I am about to walk into something.", "... But then who will? ... Oh. That was a trick.")[i], mood=("happy", "neutral", "surprised")[i])
    i = yield from s.ask("vox", "The doors open at NIGHTFALL! Is he coming? Tell me that he is coming!", ["Wait until the evening", "Later"], 1)
    if i == 0:
        yield from s.time_to(20.3, "Orrin tunes the lute. Then he tunes it again. Then Vox takes the lute away from him.")


HALL = [("grandpa", "3,5", "down"), ("kid_f", "4,5", "down"), ("noble_f", "6,5", "down"), ("sailor", "8,5", "down"), ("woman", "3,7", "right"), ("man", "5,7", "right"), ("worker", "3,9", "right"), ("grandma", "3,11", "right"), ("kid", "4,11", "right"),
        ("scholar", "17,5", "down"), ("dancer", "19,5", "down"), ("baker", "21,5", "down"), ("noble", "20,7", "left"), ("girl", "22,7", "left"), ("fisher", "21,9", "left"), ("boy", "22,11", "left"), ("bard", "20,11", "left")]


@C7.step("The concert begins at nightfall, in the arena of Port Chorus.", at="@chorus/arena", on="enter chorus/arena", night=True, base="chorus/arena", cast=["orrin 12,8 down", "vox 5,13 up"], props=["lamp1 lamp:0 10,7", "lamp2 lamp:0 14,7"], music="concert")
def c7_concert(s):
    st, ow = s.st, s.ow
    after = st.has("B8_done")
    crowd(s, HALL)
    s.spawn("sordina", "20,14", "up", None, "?")
    if after:
        s.spawn("juniper", "21,14", "up", "juniper_r")
    s.spawn("brine", "17,13", "up")
    yield from s.walk("player", "13,9")
    ow.player.dir = "down"
    if once(s, "c7"):
        yield from s.talk("""
            | It is full. People are standing on the stairs, children are sitting on shoulders. Six hundred people, and all of them are coughing.
            | Orrin comes out and bows to the wrong side. Then he sees you.
            orrin| Good evening, dear Croakles.
            | Somebody laughs. Somebody else croaks. Orrin's shoulders come down from his ears.
            orrin:happy| This is the Song of Lirien. I did not write it. I only asked for it.
        """)
    if not (yield from sing(s, 8, "The concert", tries=6, start=4, song=BOX)):
        yield from s.warp("chorus:14,18", "down")
        return "stay"
    yield from s.talk("""
        | Spring. In the third row somebody begins to cry and does not know why. Summer. A grandfather sings along, wrong and happy. Autumn. Nobody is coughing any more.
        @music off
        @sfx debuff
        @dark 0.55
        | And then, in the middle of winter: *nothing*. Orrin's fingers are moving, but the lute is silent. Six hundred mouths are open, and not a sound comes out.
    """)
    boss = "hush2" if after else "coda"
    s.spawn("hush1", "14,14", "up")
    s.spawn(boss, "12,14", "up")
    yield from s.walk("hush1", "14,11", wait=False)
    yield from s.walk(boss, "12,11")
    yield from s.talk("""
        hush1:angry| The Maestra may have given up. *We* have not! Somebody has to finish what she began!
        hush2| There is a Mute under the stage. We put it there weeks ago. It was expensive.
        orrin:angry| Take it out again. These people have waited for twenty years!
    """ if after else """
        coda| I beg your pardon. This is taking too long.
        coda| These people were doing well. They had forgotten it. Do you have any idea how restful it is to have forgotten something beautiful? And then you come along with a *lute*.
        orrin:angry| They had not forgotten it! They *missed* it. That is not the same thing!
    """)
    teams = [s.team("hush1", ["Duskmoth", "Echowing", "Mystrix"], 1, ai=3), s.team("hush2", ["Phantorch", "Dillo", "Noctifox"], 1, ai=3)] if after else [s.team("coda", ["Mystrix", "Shellmoss", "Wispur"], 2, ai=3), s.team("hush1", ["Duskmoth", "Echowing"], 0, ai=2)]
    r = yield from s.battle(teams, WITH, size=(2, 2), music="boss", backdrop="stage", coins=900)
    if r != "win":
        ow.dark_goal = 0.0
        yield from s.warp("chorus:14,18", "down")
        return "stay"
    yield from s.talk("""
        hush1:sad| ... My grandfather is sitting in the fourth row. He is *singing*. I did not know that he could.
    """ if after else """
        | Coda straightens her glasses. She looks round the hall. Nobody has gone home.
        coda| ... How odd. They are sitting in silence and waiting. I should have thought that this was what we wanted.
        coda| Come. We have other engagements.
    """)
    for w in ("hush1", boss):
        yield from s.vanish(w)
    ow.dark_goal = 0.2
    yield from s.talk("""
        | Under the stage something goes out with a sigh. But it stays quiet. Orrin is looking at his lute. Two strings have snapped.
        orrin:sad| I cannot go on. I am sorry. I...
        @wait 1.2
        @sfx note_up
        @wait 0.4
        | In the last row somebody hums. A child. *Four notes.*
        @wait 0.6
        | Then its grandmother, and she knows how it goes on. Then the dock workers. Then everybody.
    """)
    ow.dark_goal = 0.0
    ow.flash = 1.0
    s.music("refrain")
    for k, a in ow.extras.items():
        if k.startswith("guest"):
            a.do("cheer", 3.0)
    yield from s.wait(1.4)
    yield from s.talk("""
        | Nobody beats time. Everybody only listens to the one next to them. For the first time in twenty years six hundred people are singing the Song of Lirien, and it is not even tidy.
        | Orrin has sat down on the edge of the stage and put his lute away. He is *listening*.
    """)
    yield from s.tell("In the last row, next to Juniper, sits *Sordina*. She had asked you not to tell anybody. Now she gets up, quickly, and holds her hand in front of her mouth." if after else
                      "In the last row, right by the door, a woman in a dark coat stands up. Her hair is white, although she is not old at all. She is holding her hand in front of her mouth.")
    yield from s.walk("sordina", "13,16", run=True)
    yield from s.vanish("sordina")
    yield from s.talk("""
        | When you look again, the door is swinging. There is something lying on her seat.
        | It is a small *wooden whistle*. It is old, and somebody must have carried it around in a pocket for a very long time.
        | Orrin picks it up, looks at it, and blows into it without hesitating. It sounds dreadful.
        orrin| One has to hold it *crooked*. Otherwise the B sticks.
        @wait 1.0
        orrin:surprised| ... How do I know that?
        @wait 0.6
        | The fourth verse is over. All at once six hundred people breathe in. And wait.
        | Nothing follows. They look at each other, a little embarrassed, as if they had wanted to sit down where there is no chair.
    """)
    s.flag("whistle_found")
    yield from s.approach("brine", "player")
    yield from s.talk("""
        brine| There used to be a *fifth* one. So my grandfather said. It was never sung on land. Only on *Refrain Isle*, down in the south, where all the currents meet.
        brine| The Andantino will not get in there. But I have a rowing boat that is even more stubborn than I am. Come down to the quay whenever you are ready.
    """)
    yield from s.coins(2000)
    yield from s.give("Study Beads")
    yield from s.give("Prism Orb", 3)


# ================================================================ C8
C8 = Quest("C8", "The Fifth Verse", "C", "C7", reward="Now you know the whole Song. It cannot be sung by two.",
           blurb="On Refrain Isle there is a hall in which a verse was sung that nobody can describe.")


@C8.step("Captain Brine is waiting with the rowing boat at the quay of Port Chorus.", at="chorus:34,24", on="talk brine", base="chorus", cast=["brine 34,24 down", "orrin 33,23 right"])
def c8_boat(s):
    i = yield from s.ask("brine", "There is the boat. Her name is Nevertheless. Off to *Refrain Isle*?", ["Cast off!", "Not yet"], 1)
    if i:
        return "stay"
    s.flag("refrain_open")
    s.sfx("row")
    yield from s.warp("world:177,198", "up", "white")
    s.spawn("orrin", "176,198", "up")
    s.spawn("brine", "178,199", "up")
    yield from s.talk("""
        | Four hours, two showers and one argument with a Pelicrest later there is sand under your feet.
        brine| I will wait here. Up there is the *Hall of the Refrain*. My grandfather always took off his cap when he went past. I never found out why.
        orrin| It is so quiet here. But not empty. Do you notice the difference?
    """)


@C8.step("Enter the Hall of the Refrain.", at="@wild/refrain_shrine", on="step 24,26,4", base="refrain", cast=["orrin 22,14 up", "bell 21,11 right mon=Carillune", "choir 25,11 left mon=Maestrill", "null 34,17 left mon=Nullaby if=B8_done"], music="ruins")
def c8_hall(s):
    yield from s.walk("player", "23,14")
    s.ow.player.dir = "up"
    if once(s, "c8_hall"):
        yield from s.talk("""
            | The hall is as large as a harbour, and there is not one speck of dust in it. In the middle stands the largest lyrestone that you have ever seen.
            paper| THE FIFTH VERSE IS SUNG BY NOBODY.|PLEASE DO NOT DISTURB.
            orrin| "By Nobody." ... Maybe that is a name. Mr. Nobody. A tenor, I should think.
            | Two old Wildlings are standing in front of the stone, very upright. They are looking at you like two teachers on the first day of school.
            orrin| Oh. An *audition*.
        """)
    lv = int(s.level()) + 3
    r = yield from s.battle([encounters.Team("", [Creature("Carillune", lv, smart=True, rare=False), Creature("Maestrill", lv, smart=True, rare=False)], wild=True)], WITH, size=(2, 2), music="boss", backdrop="refrain", coins=0)
    if r != "win":
        yield from s.warp("world:177,194", "down")
        return "stay"
    yield from s.talk("""
        | Carillune looks at Maestrill. Maestrill looks at Carillune. Then they step aside, one to the left and one to the right.
        @walk orrin 22,11
        orrin| So. All four verses. And after that comes... whatever comes.
        @sfx harp
        @wait 0.8
        | Spring, summer, autumn, winter. The stone hums along. Then the last note dies away. And you wait.
        @wait 1.4
        | Nothing.
    """)
    done = set()
    while len(done) < 3:
        ch = ["Sing louder", "Sing it backwards", "Dance"]
        i = yield from s.tell("What could be missing?", choices=ch)
        done.add(i)
        yield from s.talk(("""
            @shake 0.5
            | You sing until your ears are ringing. Up on the ceiling a Glimmlet falls out of bed.
            orrin| That was very loud. And very not it.
        """, """
            | Winter, autumn, summer, spring. You are cold, then you are warm, then an egg closes.
            orrin| I would rather not do that again.
        """, """
            @hop player
            @hop orrin
            @hop player
            | Maestrill puts a wing over its eyes.
            orrin:happy| It was not it. But I do not regret anything!
        """)[i])
    yield from s.talk("""
        orrin:sad| I do not know. I have tried everything that one can *do*, {player}. Let us sit down for a while.
    """)


@C8.step("\"The fifth verse is sung by nobody.\" You have tried everything that one can do. What is left?", at=None, on="still 23,14,9", base="refrain", cast=["orrin 22,11 down", "bell 19,11 right mon=Carillune", "choir 27,11 left mon=Maestrill", "null 34,17 left mon=Nullaby if=B8_done"], music="ruins")
def c8_rest(s):
    st, ow = s.st, s.ow
    s.music(None)
    ow.scene_music = "hush_soft"
    yield from s.talk("""
        | You do nothing.
        @wait 0.8
        | You hear the sea in the stone, and Orrin's breath, and your own.
        @wait 1.2
        | And there it is.
        orrin:surprised| ... {player}. It is not *missing*. It has never been missing.
        orrin| *It is the rest.*
        orrin| Four verses, and between them one breath, for everybody together. That is why nobody could remember it. And that is why nobody could ever *forget* it!
        orrin:happy| Your music box! It is not broken! It is not waiting for anybody to go on! Four notes, and then it *listens*! It has been playing the fifth verse the whole time!
        orrin| Once more. All of it. And where there is nothing: *leave it out*. With all your might.
    """)
    if not (yield from sing(s, len(REFRAIN), "The whole Song", tries=6, start=5, song=REFRAIN)):
        yield from s.tell("It is not easy to do nothing at the right moment. The stone has time.")
        return "stay"
    ow.flash = 1.0
    s.music("refrain")
    s.sfx("harp")
    yield from s.talk("""
        @shake 0.8
        | The stone lights up from the inside. It is quiet, but not as it is under a Mute. It is the kind of silence in which everybody is about to breathe in.
        | And deep below your feet somebody *does* breathe in. Somebody very big, who has been asleep for a very long time.
    """)
    if st.has("A8_done"):
        yield from s.tell("You remember the voices in the First Vault. *The first singer.* So this is where she went when the chains broke: *Lyrawyn*.")
    if st.has("B8_done"):
        s.hop("null")
        yield from s.talk("""
            | Behind one of the pillars something small and pale is standing. It must have been here for days. *Nullaby.*
            | It came because it is quiet here. And now it is looking at the stone as if somebody had just called it by its name.
            orrin| (Let it be. It is listening.)
        """)
    yield from s.talk("""
        orrin| She is waiting for the Song. But two people cannot sing it, {player}. I believe that is the whole point.
        orrin| It needs everybody. The loud ones and the quiet ones. Those who steal and those who search. Even the ones who put their hands over their ears.
    """)
    s.rep("scholars", 60)
    st.trophies.append("refrain")
    yield from s.give("Aria Orb")
    yield from s.give("Shining Star", 2)
    st.set("C8_done")
    if not st.has("A8_done") or not st.has("B8_done"):
        yield from s.say("orrin", "There are still people missing. %s We will come back when they are all here." % (
            "A thief, for example, who is always in such a hurry." if not st.has("A8_done") else "Somebody who thinks that silence is the opposite of a song, for example."))
    i = yield from s.ask("orrin", "Captain Brine is waiting on the beach. He is asleep, but he is waiting very reliably. Shall we go back?", ["Back to Port Chorus", "I will stay a little longer"], 1)
    if i == 0:
        yield from s.warp("chorus:34,25", "down", "white")
