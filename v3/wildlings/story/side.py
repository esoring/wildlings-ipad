"""Side missions: people who need somebody with time, good shoes and a partner. Every mission has a reward one cannot simply buy."""
from .. import encounters, places
from ..creature import Creature
from . import Quest
from .common import ally, crowd, sing


# ---------------------------------------------------------------- helpers
def bring(s, who, need, line):
    """Hands the things over if they are all in the bag. Otherwise <who> says what is still missing."""
    st = s.st
    short = ["*%s* (%d of %d)" % (k, st.count(k), n) for k, n in need.items() if st.count(k) < n]
    if short:
        yield from s.say(who, line, "Still missing: %s." % ", ".join(short))
        return False
    for k, n in need.items():
        s.take(k, n)
    s.sfx("item")
    return True


def flees(s, who, *way):
    """Somebody with four paws (or two wings) gets away once more."""
    s.emote(who, "!")
    yield from s.wait(0.4)
    s.hop(who)
    yield from s.wait(0.2)
    for to in way:
        yield from s.walk(who, to, run=True)
    yield from s.vanish(who)


def egg(s, species, steps, rare=False):
    """An egg to carry about."""
    c = Creature(species, 1, rare=rare, luck=6)
    c.mark, c.bond = "egg", 120
    s.st.eggs.append([c, steps])
    s.sfx("item_big")
    yield from s.tell("You have an *egg* with you now. It hatches while you walk.")


def nearest(s, start):
    """Which of several ("fl#1", "fl#2" ...) stands next to the player."""
    p = s.ow.player
    return min((k for k in s.ow.people if k.startswith(start)), key=lambda k: abs(s.ow.people[k].x - p.x) + abs(s.ow.people[k].y - p.y), default=None)


def knows(s, *types):
    """The first Wildling of the team with one of these types."""
    return next((c for c in s.st.party if set(types) & set(c.types)), None)


# ================================================================ Prelude
Q = Quest("S_whiskit", "The Miller's Whiskit", "side", "prologue_done", giver="rudi", reward="The *Whistle*: calls a friend to your side, wherever you are.",
          blurb="Rudi's Whiskit has run away. In the mill the Nibbits are holding meetings.")


@Q.step("Talk to Rudi, the miller of Prelude.", at="@prelude/mill", on="talk rudi", base="prelude/mill")
def whiskit_ask(s):
    i = yield from s.talk("""
        rudi| Shh. Listen. Do you hear that?
        | You hear nothing at all.
        rudi:sad| Exactly! At this time my Whiskit usually chases the Nibbits through the flour. It ran off when that grey ship went past. Now the Nibbits sit between the sacks and hold *meetings*.
        rudi| It won't come when I whistle. I only ever whistle when there is work. Would you look for it? A partner with a good nose is worth more than ten millers.
        ? We will find it / Not now
    """)
    if i:
        return "stay"
    yield from s.say("rudi", "Thank you! It likes warm places, narrow places, and places where it is not allowed.", mood="happy")


@Q.step("Look for the Whiskit in Prelude. Perhaps somewhere warm, near your own front door?", at="prelude:9,12", on="step 9,12,3", cast=["whisk 9,12 down mon=Whiskit"])
def whiskit_one(s):
    yield from s.talk("""
        | A Whiskit is lying in the sun in front of your house. It opens one eye. Then it sees {partner}, and opens the other one.
    """)
    yield from flees(s, "whisk", "10,14")
    yield from s.tell("Gone, between the houses to the south. Your partner sniffs at the paw prints: *flour*.")


@Q.step("Follow the floury paw prints: a narrow place in the south of Prelude.", at="prelude:14,21", on="step 14,22,3", cast=["whisk 14,21 down mon=Whiskit"])
def whiskit_two(s):
    yield from s.talk("""
        | It is sitting in the gap behind the bakery, with half a roll in its mouth. Semolina's window is open.
        | The Whiskit looks at you. It looks at the roll. It decides for the roll *and* for running away.
    """)
    yield from flees(s, "whisk", "14,23", "9,24")


@Q.step("The Whiskit has run to the pond. Walk up to it slowly.", at="prelude:7,24", on="talk whisk", cast=["whisk 7,24 left mon=Whiskit"])
def whiskit_three(s):
    s.face("partner", "left")
    yield from s.talk("""
        | This time it does not run. It sits at the edge of the water and does not look at you. It looks at {partner}.
        @wait 0.6
        | {partner} sits down next to it. Neither of them does anything. Among Wildlings this is a long conversation.
        @wait 1.0
        @emote whisk heart
        | Then the Whiskit gets up, yawns, and walks home. Not because somebody whistled. Because somebody *waited*.
    """)
    yield from s.walk("whisk", "8,24")
    yield from s.vanish("whisk")


@Q.step("Tell Rudi in the mill that the meetings are over.", at="@prelude/mill", on="talk rudi", base="prelude/mill", cast=["rudi 4,6 down", "whisk 6,7 left mon=Whiskit"])
def whiskit_end(s):
    yield from s.talk("""
        rudi:happy| It is back! It came in, looked at the Nibbits, and the meeting was *adjourned*.
        @emote whisk note
        rudi| And you did not whistle even once? Hm. Then I have been doing it wrong for eleven years.
        rudi:happy| Take the thing. It doesn't work on Whiskits. But your friends will hear it, wherever they are. People come when one whistles. People are simple.
    """)
    yield from s.give("Whistle")


Q = Quest("S_parcel", "This Side Up", "side", "prologue_done", giver="anselm", reward="The *Swift Boots*: you run a third faster.",
          blurb="A parcel for the Crossroads Inn. It is fragile, it is urgent, and it has been travelling for three years.")


@Q.step("Talk to Anselm, the courier of Prelude.", at="prelude:12,14", on="talk anselm")
def parcel_ask(s):
    i = yield from s.talk("""
        anselm| Letters, letters, letters, and then this! A parcel for the *Crossroads Inn*. Right in the middle of the land. I would be gone for two days, and who delivers the letters then?
        anselm| You travel anyway. It says "Fragile". It says "Urgent". And it says "This side up", but not on which side.
        ? I will take it / My hands are full
    """)
    if i:
        return "stay"
    s.st.counters["clonk"] = 0
    yield from s.say("anselm", "Wonderful! Just one thing: *don't run* with it. Something inside goes \"clonk\" when one runs.", mood="happy")


def careful(s):
    """A clonk for every sprint."""
    p, st = s.ow.player, s.st
    if p.time < 0.15 and p.moving and s.ow.t - st.memory.get("clonk_t", -99) > 5:
        st.memory["clonk_t"] = s.ow.t
        st.counters["clonk"] = st.counters.get("clonk", 0) + 1
        s.game.toast("*Clonk.*", "Something in the parcel did not like that.", "gift", "paper", "bump")


@Q.step("Carry the parcel to Martha in the Crossroads Inn, in the middle of Lirien. Better not run!", at="@wild/crossroads_inn", on="talk martha", base="wild/crossroads_inn", watch=careful)
def parcel_martha(s):
    s.st.memory.pop("clonk_t", None)
    yield from s.talk("""
        martha:happy| A parcel! For me? Let me see... "To *Anselm*, courier, wherever he may be."
        martha| Oh dear. *That* one. It was here three years ago. I sent it on to Port Chorus, they sent it to Embersong, and Embersong to Canticle. He is always gone already when it arrives. He is really very fast.
        martha| The sender is his mother. She lives in Cadenza and knits.
        martha:smirk| Carry it back to him, child. And stand in his way until he opens it.
    """)


@Q.step("Bring the parcel back to Anselm in Prelude and don't let him run away.", at="prelude:12,14", on="talk anselm")
def parcel_end(s):
    n = s.st.counters.get("clonk", 0)
    yield from s.talk("""
        anselm:wow| For ME? I have carried nine thousand parcels, and not one of them was for me!
        @sfx page
        paper| Dear Anselm! Here are new boots. You always walk so much. They are a little big, you will grow into them. And do sit down once in a while. - Mum
        anselm| I am thirty-four. She thinks that I am still growing.
        anselm:happy| Size *forty-six*! You could keep a Mossnail in those. {player}, please. You need them more than I do. I am going to do something quite mad now.
        @wait 0.5
        anselm:happy| I am going to *sit down*.
    """)
    yield from s.give("Swift Boots")
    if n:
        yield from s.say("anselm", "There was a cake in it as well. Now there is a *powder* in it. Clonk, you say?", mood="smirk")
    else:
        yield from s.say("anselm", "And look, a cake! In one piece! You must have walked like a cloud. Here, we will share it. I mean: all for you.", mood="happy")
        yield from s.give("Honey Cake", 3)


Q = Quest("S_egg", "Keep Cool", "side", "A1|B1|C1", giver="alder", reward="An egg that snores, and a *Snow Charm*.",
          blurb="In the pond of Prelude there are no fish. Grandpa Alder has caught something all the same.")


@Q.step("Talk to Grandpa Alder at the pond of Prelude.", at="prelude:6,21", on="talk alder")
def egg_ask(s):
    i = yield from s.talk("""
        alder| Forty years. Forty years I have been fishing here, and there are no fish in it. That was the *point*.
        alder:sad| And this morning something bites. This.
        | He holds up his hat. In it lies an egg, pale blue and ice-cold. It is snoring.
        alder| It has to go north, to the snow. In Cadenza there is a girl on skates, *Lumi*, she knows about cold things. My knees have not known about anything for a long time.
        ? I will bring it to her / Later
    """)
    if i:
        return "stay"
    yield from s.say("alder", "Keep it *cool*. No campfire, no hot springs. And let nobody walk in front who breathes fire.")


def cool(s):
    """A partner of fire makes the egg sweat."""
    lead = s.st.leader()
    if lead and "FIRE" in lead.types and s.ow.t - s.st.memory.get("sweat", -99) > 40:
        s.st.memory["sweat"] = s.ow.t
        s.game.toast("The egg is sweating", "%s is a little too warm for it. Let somebody else lead the team." % lead.name, "egg", "paper", "blip")


@Q.step("Bring the cold egg to Lumi in Cadenza. Nobody who breathes fire should lead your team.", at="cadenza:24,18", on="talk lumi", watch=cool)
def egg_end(s):
    lead = s.st.leader()
    if lead and "FIRE" in lead.types:
        yield from s.say("lumi", "Stop! Not another step! *%s* is glowing, and the egg is already dripping. Let somebody else walk in front, please." % lead.name, mood="wow")
        return "stay"
    s.st.memory.pop("sweat", None)
    yield from s.talk("""
        lumi:wow| Is that... It *snores*! Then it is a Pengwee. They already sleep before they are born.
        lumi| It must have floated down on a piece of ice. The whole way from the glacier to a pond in Prelude!
        lumi:happy| I could keep it here. But listen: every time you talk, it snores more quietly. It has got used to your voice.
        lumi:happy| Take it with you. When it hatches it will think that you are a very tall Pengwee. And this is so that it stays strong in the south as well.
    """)
    yield from s.give("Snow Charm")
    yield from egg(s, "Pengwee", 500)


# ================================================================ Ariamere
Q = Quest("S_poem", "A Rhyme for Croakle", "side", giver="sybil", reward="A *Moon Bead*, and immortality in four lines.",
          blurb="The poet Sybil has been stuck on the same line since spring. It ends with \"Croakle\".")


@Q.step("Talk to the poet Sybil in Ariamere.", at="@ariamere/cafe", on="talk sybil")
def poem_ask(s):
    i = yield from s.talk("""
        sybil:sad| "O Lake Legato, silver-wet, where sits and sings the..." And there it is again. *Croakle.*
        sybil| Nothing rhymes with Croakle! I have thrown away eleven notebooks. The lake is full of them. The Croakles use them as rafts.
        sybil| You get around. Would you ask people who have to do with Croakles every day? They must have *some* word for it!
        ? I will find you a rhyme / Try "frog"
    """)
    if i:
        yield from s.say("sybil", "\"Frog\"? ... Please go away. Slowly. With your back to me.", mood="angry")
        return "stay"
    yield from s.say("sybil", "There is an old man by a pond in *Prelude*. And a fisherman in *Meadowsong*. Fishermen know words that are in no dictionary.", mood="happy")


@Q.step("Ask Grandpa Alder in Prelude what rhymes with Croakle.", at="prelude:6,21", on="talk alder")
def poem_alder(s):
    yield from s.talk("""
        alder| What rhymes with Croakle? You ask questions. Hm. Well, that one over there is a *local*. Hatched right here.
        alder| And he is *vocal*. My word, is he vocal. From nine in the evening till four in the morning.
        | You write it down: "local", "vocal".
        alder:happy| If I were a poet I would not sit by a pond. Or perhaps then all the more.
    """)


@Q.step("Ask Hinnerk, the fisherman of Meadowsong, what rhymes with Croakle.", at="meadowsong:34,29", on="talk hinnerk")
def poem_hinnerk(s):
    yield from s.talk("""
        hinnerk| Moin.
        | You ask him whether he knows a word that rhymes with Croakle.
        @wait 1.2
        hinnerk| ...
        @wait 1.6
        hinnerk| *Yokel.*
        | You write it down. When you look up, he has already turned back to the water. His ears are a little red.
    """)


@Q.step("Go back to Sybil. Now the poem can be finished.", at="@ariamere/cafe", on="talk sybil")
def poem_end(s):
    yield from s.say("sybil", "Local! Vocal! *Yokel!* This is a treasure chest! Quick, quick, before it dries up. You choose. My hand is trembling.", mood="wow")
    a = yield from s.ask("sybil", "\"O Lake Legato, silver-wet, where sits and sings the *Croakle*...\"", ["\"...a green and somewhat stout quartet, but passionately vocal!\"", "\"...he hasn't paid his rent as yet, but, after all, he's local!\""])
    b = yield from s.ask("sybil", "\"The moon looks down and thinks: how nice!\" And then?", ["\"I'll stay a little longer.\"", "\"But could you do that TWICE?\"", "\"Said some passing yokel.\""], mood="happy")
    one = ("a green and somewhat stout quartet,|but passionately vocal!", "he hasn't paid his rent as yet,|but, after all, he's local!")[a or 0]
    two = ("The moon looks down and thinks: how nice!|I'll stay a little longer.", "The moon looks down and thinks: how nice!|But could you do that TWICE?", "The moon looks down and thinks: how nice!|...so said a passing yokel.")[b or 0]
    s.sfx("page")
    yield from s.note("O Lake Legato, silver-wet,|where sits and sings the Croakle:|%s" % one, two)
    yield from s.talk("""
        | It is quite still in the cafe. Then the man with the newspaper begins to clap. He claps for a long time, and he is crying a little.
        @sfx achieve
        sybil:happy| They are *crying*! Nobody has ever cried! Well, they have. But never out of joy!
        sybil:happy| Take this. It hung above my desk and waited with me for an idea. Now it needs a new job.
    """)
    yield from s.give("Moon Bead")
    yield from s.coins(600)


Q = Quest("S_painter", "Three Views of Lirien", "side", "A1|B1|C1", giver="aurel", reward="Three crystals, a painting for your home, and a very small portrait.",
          blurb="The painter Aurel wants to paint all of Lirien. Unfortunately he cannot leave his picture alone for even a minute.")


@Q.step("Talk to the painter Aurel in Ariamere.", at="ariamere:11,8", on="talk aurel")
def painter_ask(s):
    i = yield from s.talk("""
        aurel| It is to be my greatest picture. All of Lirien on one canvas! There is only one problem.
        aurel| If I go and look at Lirien, who paints the picture? And if I paint the picture, who looks at Lirien?
        | He holds out a sketch pad and a box of chalk to you.
        aurel:happy| *You!* Three places: the falls in the north, the old stones at Rondo, and the stage by the sea in the south-west. Stand there quite still until you have seen everything. Then draw.
        ? Give me the chalk / I can only draw circles
    """)
    if i == 1:
        yield from s.say("aurel", "Circles! The sun, the moon, the Croakle! You can do more than you think. Come back when you know it.", mood="happy")
        return "stay"
    yield from s.say("aurel", "And please don't be *correct*. Correct is what the mapmakers do.")


VIEWS = {}


def view(key, text, at, words, ask, marks):
    """One of the three places: stand still, look, choose."""
    x = at.split(":")[1]

    @Q.step(text, at=at, on="still %s,3" % x)
    def run(s):
        yield from s.talk(words)
        i = yield from s.tell(ask, choices=[m[0] for m in marks])
        s.st.memory["view_" + key] = i or 0
        s.sfx("page")
        yield from s.tell(marks[i or 0][1])
    return run


view("falls", "Stand still in front of the falls north of Lake Legato and draw them.", "world:144,56",
     "| You stand still. At first there is only the roar. Then you notice that it has a melody: three high notes, one low one, and always a little different.",
     "What do you put on the paper?", [("The water", "You draw the water. It never holds still, so you draw it nine times, one on top of the other. It looks exactly right."),
                                          ("The rainbow", "You draw only the rainbow. Everybody will know that there must be a waterfall under it."),
                                          ("Your partner", "{partner} is sitting in the spray with its eyes shut. You draw that. The falls are somewhere behind it.")])
view("stones", "Stand still between the Harvest Stones south-west of Rondo and draw them.", "world:219,78",
     "| You stand still. A leaf falls, then another. The old stones stand in a circle, as if they had just stopped talking because you came.",
     "What do you put on the paper?", [("The stones", "You draw the stones, with faces. You are almost certain that one of them nods."),
                                          ("The leaves", "You draw every leaf. After the fortieth you understand why Aurel never gets finished."),
                                          ("The silence", "How does one draw silence? You leave the middle of the sheet empty. It is the best part of the picture.")])
view("stage", "Stand still on the old Sunstage by the sea in the south-west and draw it.", "world:46,145",
     "| You stand still. The stone rows are empty, and the sea is playing. It has been playing the same piece for a thousand years, and it is still sold out.",
     "What do you put on the paper?", [("The sea", "You draw the sea with a single line. It took you a whole while, and your hand knows that it was right."),
                                          ("The empty seats", "You draw the seats. Then you put a small Nibbit in the first row. Somebody has to listen."),
                                          ("Yourself", "You draw the stage and, very small, a figure on it, bowing. Nobody is watching. You bow for real, too.")])


@Q.step("Bring your three sketches to Aurel in Ariamere.", at="ariamere:11,8", on="talk aurel")
def painter_end(s):
    from ..scenes.moments import Framed
    st = s.st
    v = [st.memory.pop("view_" + k, 0) for k in ("falls", "stones", "stage")]
    yield from s.talk("""
        aurel| Show me. ... Aha. ... Oh.
        @wait 0.8
        aurel:wow| Those are all *wrong*. Wrong in exactly the right places!
    """)
    if v == [2, 2, 2]:
        yield from s.say("aurel", "Your partner, the silence, and somebody who bows to nobody. {player}, that is not a sketch. That is a confession.", mood="wow")
    yield from s.say("aurel", "Don't move! I have to... The brush! The BIG brush!", mood="happy")
    yield from s.fade(kind="white", hold=0.6)
    yield from s.scene(Framed(s.game, "meadow1", "Lirien, With a Dot"))
    yield from s.talk("""
        aurel:happy| There. That tiny dot, bottom left: that is you. Without a dot nobody can see how *big* it all is.
        aurel| My colours are made of crystals. Take the ones that are left. And this small one here is for your wall.
    """)
    for c in ("Tide Crystal", "Leaf Crystal", "Dusk Crystal"):
        yield from s.give(c)
    yield from s.furnish("painting:4")


Q = Quest("S_button", "The Button", "side", giver="pia", reward="An egg that has been waiting for forty-one years.",
          blurb="Pia found a button in the fountain of Ariamere. A good swap begins with something small.")


@Q.step("Talk to Pia in Ariamere.", at="ariamere:20,14", on="talk pia")
def button_ask(s):
    i = yield from s.talk("""
        pia| Look what I got out of the fountain! A *button*! With a little lyre on it. It is very old. Older than Moss, perhaps.
        pia:happy| Do you know what my grandpa did? He swapped a button for a ribbon, and the ribbon for a pan, and so on, and in the end he had a HOUSE. You just have to walk far enough.
        pia| I'm not allowed to go further than the bridge. But you are! Will you swap it for me?
        ? Let's see how far a button gets / No, thanks
    """)
    if i:
        return "stay"
    yield from s.say("pia", "First to a *weaver*! Weavers always need buttons. In Cadenza there is one. And you have to tell me everything afterwards!", mood="happy")


def swap(who, at, text, words):
    @Q.step(text, at=at, on="talk " + who)
    def run(s):
        yield from s.talk(words)
        s.sfx("swap")
    return run


swap("marga", "@cadenza/weaver_house", "You have: a button. Ask Marga, the weaver of Cadenza, what she would give for it.", """
    marga:wow| A lyre button! They stopped making these forty years ago. I need it. I don't know yet what for, but I need it.
    marga:happy| I'll give you a whole reel of *silver thread* for it. It holds a stage curtain, a kite or a promise.
    | You swap the button for a reel of silver thread.""")
swap("tonio", "@rondo/potter_house", "You have: silver thread. A potter cuts his clay with thread. Ask Tonio in Rondo.", """
    tonio| My wire has snapped, my clay is drying, and I have... Is that silver thread? Say that you don't need it!
    tonio:happy| Look, how it cuts! Like through butter. Here, a *jug*. It is a bit crooked. It pours round corners.
    | You swap the thread for a crooked jug.""")
swap("zahra", "canticle:5,24", "You have: a crooked jug. In the desert somebody surely needs one. Ask Zahra in Canticle.", """
    zahra| A jug that pours round corners? With us the wind blows from the side all day long. That is the first jug that *understands* the desert.
    zahra:happy| Take my *wind whistle* for it. You don't blow it. You hold it up, and the desert plays.
    | You swap the jug for a wind whistle.""")
swap("suna", "@embersong/old_house", "You have: a wind whistle. Grandma Suna in Embersong likes to listen. Ask her.", """
    suna| Hold it to the window, child. ... There. That is the sound that the hall made when it was empty, before the concert. I have not heard that for twenty years.
    suna| I will give you what I have kept from that evening: my *ticket*. Row nine. I don't need it any more. I was there.
    | You swap the whistle for a concert ticket, row nine.""")
swap("luca", "chorus:31,21", "You have: an old concert ticket. Luca in Port Chorus collects everything with numbers on it.", """
    luca:wow| ROW NINE? I have row one, two, three, four, five, six, seven, eight, ten and eleven! Do you know what that MEANS?
    luca:happy| Here! My best *marble*! There's a storm inside! A real one! Almost!
    | You swap the ticket for a glass marble with a storm in it.""")
swap("oda", "@meadowsong/weaver3_house", "You have: a glass marble. Grandma Oda in Meadowsong is knitting something that only has one eye.", """
    oda| One eye! I have knitted a Croakle, as big as life, and I had only one eye left. Show me. ... It *fits*. Now he is looking at us. Hm. He looks a bit stormy.
    oda:happy| Take him with you. He is finished, and finished things have to go out into the world.
    | You swap the marble for a knitted Croakle. It has one green eye, one stormy eye and a nose made of... a button?""")


@Q.step("You have: a knitted Croakle. Somebody in Prelude has been looking for its nose for forty-one years. Talk to Grandma Wren.", at="prelude:19,17", on="talk wren")
def button_end(s):
    yield from s.talk("""
        wren:happy| What a handsome fellow! Did Oda knit him? She gets her buttons from Marga in Cadenza, that's why...
        @wait 0.8
        wren:wow| ... That nose.
        wren| There is a lyre on it. {player}, that is *my* button. From my dancing dress.
        wren:happy| Alda and I danced on the edge of the fountain in Ariamere, the night she became champion. We both fell in. I came out one button short, and laughed until the sun rose. Forty-one years ago.
        @emote player note
        | You tell her about Pia, Marga, Tonio, Zahra, Suna, Luca and Oda. She wants to hear it twice.
        wren| Once around the whole land. And it comes back to me on the nose of a Croakle.
        wren| Wait. Alda left something here that night. "It will hatch when somebody comes who walks far enough", she said. I have always thought she meant herself.
    """)
    yield from egg(s, "Frostail", 900, rare=True)
    yield from s.say("wren", "Tell Pia: her grandpa was right. You just have to walk far enough.", mood="happy")
    yield from s.furnish("plush:2")


# ================================================================ Rondo
Q = Quest("S_bell", "The Bell Thief", "side", "chimes>0|B2|C2", giver="amalia", reward="The *Gold Bell*, on loan for ninety-nine years.", level=14,
          blurb="A golden bell has vanished from the museum of Rondo. There was no calling card. There was a nutshell.")


@Q.step("Talk to Curator Amalia in the museum of Rondo.", at="@rondo/museum", on="talk amalia")
def bell_ask(s):
    i = yield from s.talk("""
        amalia:angry| Stop! Nobody leaves the... oh. It is you. The *golden school bell* of Rondo is gone. Since last night.
        | You ask whether there was a calling card.
        amalia| That was the first thing I looked for. No card. No rose. *This.* A nutshell. And black and white fluff on the window sill.
        amalia| Either the great thieves of our time have become very small, or it was somebody with a beak. Would you have a look in the town?
        ? I will take the case / Not today
    """)
    if i:
        return "stay"
    yield from s.say("amalia", "It rings when somebody carries it. So keep your ears open!", mood="happy")


def bell_flight(text, at, r, words, *way):
    base, xy = at.split(":")

    @Q.step(text, at=at, on="step %s,%d" % (xy, r), cast=["mag %s left mon=Magpix" % xy])
    def run(s):
        s.sfx("harp")
        yield from s.tell(words)
        yield from flees(s, "mag", *way)
    return run


bell_flight("Listen for a little bell in the streets of Rondo.", "rondo:26,14", 3, "Ting! A Magpix is hopping across the square with something golden in its beak. Every hop rings. It is trying to hop more quietly. *Ting.*", "22,14")
bell_flight("Ting! It came from the west side of the town.", "rondo:11,15", 3, "The Magpix has put the bell down to polish it with its wing. It sees you. It looks at the bell. It has *decided*.", "14,16")


@Q.step("The Magpix has flown to the south-east corner of Rondo. Its nest must be there.", at="rondo:33,18", on="talk mag", cast=["mag 33,18 left mon=Magpix"], props=["nest1 nest:0 34,17"])
def bell_nest(s):
    st = s.st
    yield from s.tell("A nest as big as a cartwheel. In it: fourteen spoons, half a pair of spectacles, a door handle, a trumpet mouthpiece - and the golden bell. The Magpix spreads its wings in front of it.")
    shiny = next((k for k in ("Old Coin", "Silver Spoon", "Sea Glass", "Gold Thread", "Pearl", "Star Sand") if st.count(k)), None)
    i = yield from s.tell("What do you do?", choices=(["Offer a swap: %s" % shiny] if shiny else []) + ["A fair fight for it"])
    if shiny and i == 0:
        s.take(shiny)
        yield from s.talk("""
            | You hold out the %s. The Magpix tilts its head to the left. Then to the right. Then it rolls the bell in front of your feet with great dignity.
            @emote mag heart
            | It was not a thief. It was a *collector*.
        """ % shiny)
    else:
        r = yield from s.battle([encounters.team("Magpix", "", ["Magpix", "Magpix"], s.level(), ai=2)], ally(s), coins=0)
        if r != "win":
            return "stay"
        yield from s.tell("The Magpix ruffles its feathers, thinks it over, and pushes the bell towards you. It keeps the spoons.")
    s.sfx("harp")


@Q.step("Bring the golden bell back to Curator Amalia.", at="@rondo/museum", on="talk amalia", base="rondo/museum", cast=["mag 12,10 left mon=Magpix"])
def bell_end(s):
    yield from s.talk("""
        amalia:happy| The bell! And without a single scratch! It is even... polished?
        @emote mag note
        amalia:wow| And who is *that*? Did it come in behind you?
        | The Magpix hops onto the counter, takes the bell in its beak, and puts it into your hand.
        amalia| ... I have put it back into the case. Now it has it again. And you have it again. *How is it doing that?*
        @wait 0.8
        amalia:smirk| Very well. As a scholar one has to know when one has lost. The museum hereby lends you the bell. For ninety-nine years. Please sign here. And here signs the Magpix.
    """)
    yield from s.give("Gold Bell")


Q = Quest("S_gears", "The Late Tock", "side", "A1|B1|C1", giver="pendel", reward="The *Chrono Charm*: turns morning into evening whenever you like.", level=16,
          blurb="Since the great storm the clock of Rondo has been missing three wheels. Its tock comes late, and with it the whole town.")


@Q.step("Talk to Master Pendel in the clock tower of Rondo.", at="@rondo/clocktower", on="talk pendel")
def gears_ask(s):
    i = yield from s.talk("""
        pendel| Tick.
        @wait 1.3
        pendel| ... Tock. *There!* Did you hear? Late! For twenty years! Lunch is late, the school is late, and last week somebody missed his own birthday.
        pendel| It was the storm. Three wheels fell out of the tower that night and rolled down the hill. My legs are not made for hills. My ears hear them, though. They are still turning somewhere.
        ? I will look for the wheels / I am late myself
    """)
    if i:
        return "stay"
    yield from s.say("pendel", "One rings like iron on iron. One sounds muffled, as if it were stuck in something soft. And the third... the third one is *walking about*.")


@Q.step("Iron on iron: ask Gudrun in the smithy of Rondo about the first wheel.", at="@rondo/smith_house", on="talk gudrun")
def gears_one(s):
    if "gear1" not in s.st.played_scenes:
        yield from s.talk("""
            gudrun| WHAT? A wheel? That thing there? That's my paperweight! It has been lying on my bills for twenty years. Without it they fly away. And then I would have to *pay* them.
            gudrun:smirk| Bring me something else that is heavy. Two pieces of *Iron Scrap*, and I will make a new one.
        """)
        s.st.played_scenes.append("gear1")
    if not (yield from bring(s, "gudrun", {"Iron Scrap": 2}, "Two pieces of Iron Scrap! They lie about in caves and on the slopes, or some metal Wildling loses them.")):
        return "stay"
    yield from s.say("gudrun", "HA! Good and heavy! Here is your wheel. Say hello to Pendel. LOUDLY.", mood="happy")


@Q.step("Something soft: ask the gardener Florian in Rondo about the second wheel.", at="rondo:33,22", on="talk florian")
def gears_two(s):
    yield from s.talk("""
        florian| Something that turns inside something soft? Oh. *Ohhh.* That explains a lot. My big pumpkin has been ticking since August.
        florian| Of course I will cut it open. But only for somebody who takes it seriously. So: how heavy is it?
    """)
    i = yield from s.ask("florian", "Take your time. Look at it. It is looking at you, too.", ["Ninety pounds", "Two hundred pounds", "Three hundred pounds"])
    if i != 2:
        yield from s.say("florian", "Did you hear that, my little one? Don't listen. ... Think again. It eats better than I do.", mood="sad")
        return "stay"
    yield from s.talk("""
        florian:happy| THREE HUNDRED! And still growing! You have an eye for beauty.
        @sfx dig
        | He cuts a small, neat door into the pumpkin and reaches in up to the shoulder. Out comes a brass wheel, orange and sweet-smelling.
        florian| I'll close the door again. Then it can go on growing. It won't even have noticed.
    """)


@Q.step("The third wheel is walking about: something is ticking in front of Rondo Mine.", at="rondo:30,6", on="talk cog", cast=["cog 30,4 down mon=Cogitron"])
def gears_three(s):
    yield from s.talk("""
        | A Cogitron is marching up and down in front of the mine. Tick, tock, turn. Tick, tock, turn. In the middle of its chest sits a brass wheel that is much older than the rest.
        | It built it in when it was a small Cogling. It has been *on time* ever since.
    """)
    i = yield from s.tell("What do you do?", choices=(["Give it an Old Gear for it"] if s.st.count("Old Gear") else []) + ["Challenge it", "Come back later"])
    if s.st.count("Old Gear") and i == 0:
        s.take("Old Gear")
        yield from s.talk("""
            | You hold out the Old Gear. The Cogitron measures it. It unscrews its own wheel, screws in the new one, and stands still.
            @wait 0.8
            @emote cog heart
            | *Tick, tock.* It fits. It salutes, hands you Pendel's wheel, and marches back to its family.
        """)
        return
    if i == (2 if s.st.count("Old Gear") else 1):
        return "stay"
    r = yield from s.battle([encounters.team("Cogitron", "", ["Cogling", ("Cogitron", 1)], s.level(), ai=2)], ally(s), coins=0)
    if r != "win":
        return "stay"
    yield from s.tell("The Cogitron salutes. A bet is a bet. It unscrews Pendel's wheel, and three little Coglings bring it a new one at once.")


@Q.step("Bring the three wheels to Master Pendel in the clock tower.", at="@rondo/clocktower", on="talk pendel", base="rondo/clocktower", cast=["pendel 5,7 up"])
def gears_end(s):
    from ..scenes.echo import Timing
    yield from s.talk("""
        pendel:wow| All three! And one of them smells of soup!
        pendel| Now we need a steady hand. Mine is not steady. It has been waiting for the tock for twenty years. *You* set the pendulum going. When it is in the middle: let go.
    """)
    n = yield from s.scene(Timing(s.game, "The clock of Rondo", 3, 1.0, ("Tick...", "Tock...", "Tick..."), "clock", "Old Gear"))
    while (n or 0) < 4:
        yield from s.say("pendel", "Tick... tick... tock... tock. Hm. That is jazz. Once more, please.")
        n = yield from s.scene(Timing(s.game, "The clock of Rondo", 3, 0.85, ("Tick...", "Tock...", "Tick..."), "clock", "Old Gear"))
    s.sfx("clock")
    s.shake(0.4)
    yield from s.talk("""
        @wait 0.8
        | *Tick. Tock. Tick. Tock.* For a moment all of Rondo stands still and listens. Then somebody in the street shouts: "I'M LATE!", and somebody else: "No! You are ON TIME!"
        pendel:happy| Do you hear that? No, you don't hear it. That's *it*! One only hears a clock when something is wrong with it.
        pendel| When I was young I built this. It cannot stop time, nobody can. But it can take you by the hand and lead you to the evening. Or to the morning. I am not in a hurry any more.
    """)
    yield from s.give("Chrono Charm")


Q = Quest("S_carts", "The Cart That Never Stops", "side", "chimes>1|B3|C3", giver="bastian", reward="The *Rail Pass*, and an *Iron Charm*.", level=17,
          blurb="Cart number seven of Rondo Mine has been going in circles since Tuesday. The lunch for the whole shift is in it.")


@Q.step("Talk to the miner Bastian in front of Rondo Mine.", at="rondo:33,8", on="talk bastian")
def carts_ask(s):
    i = yield from s.talk("""
        bastian| Do you hear that rattling? That is number *seven*. Somebody left the brake off, and now it goes round and round. Since Tuesday.
        bastian:sad| Our lunch is in it. Hanne's dumplings. We stand at the rails and smell them going past.
        bastian| We are all too heavy to jump on. But somebody like you, light on their feet, with a good sense of rhythm...
        ? I will stop the cart / I would rather walk
    """)
    if i:
        return "stay"
    yield from s.say("bastian", "In the *south shaft*, right behind the entrance, the rails run past. Jump on and pull the brake. Not too early, not too late. And say hello to the dumplings.", mood="happy")


@Q.step("Wait at the rails in the south shaft of Rondo Mine and jump onto cart number seven.", at="mine:14,39", on="step 14,39,2")
def carts_ride(s):
    from ..scenes.echo import Timing
    yield from s.talk("""
        @sfx roar
        @shake 0.8
        | It rattles. It squeals. It smells of dumplings. *Here it comes!*
        @hop player
    """)
    n = yield from s.scene(Timing(s.game, "Pull the brake!", 4, 1.25, ("Left bend!", "Now!", "Right bend!", "NOW!"), "gear", "Iron Scrap"))
    s.sfx("break")
    if (n or 0) < 5:
        yield from s.tell("The cart takes the bend. You don't. You land softly in a heap of sand, and number seven rattles on without you.")
        yield from s.warp("mine:14,43", "up", "white")        # away from the rails, or the scene would begin again at once
        return "stay"
    yield from s.warp("mine:52,28", "right", "white")
    yield from s.talk("""
        @shake 0.4
        | Sparks, smoke, silence. The cart stands. You are at the other end of the mine, and the dumplings are still warm. How are they still warm?
    """)
    s.critter("mole1", "Molekin", "mine:54,28")
    s.critter("mole2", "Molekin", "mine:53,30")
    s.critter("mole3", "Molekin", "mine:55,30")
    yield from s.talk("""
        @emote mole1 !
        | Three little Molekins climb out from under the dumplings. They look at the brake. They look at you. They look *very* disappointed.
        @emote mole2 heart
        | They were the ones who had let it go. Again and again. It was the best week of their lives.
    """)


@Q.step("Tell Bastian that number seven has come to a stop.", at="rondo:33,8", on="talk bastian")
def carts_end(s):
    yield from s.talk("""
        bastian:happy| It is *quiet*! And the dumplings are here! Four are missing.
        | You tell him about the Molekins.
        bastian| Molekins! Hm. Hmm. You know what? On Sundays, when nobody is working, they may ride. *With* the brake.
        bastian:happy| And you may ride whenever you like. Step up to the rails and call. The cart comes. It is a good cart. It only wanted to be asked.
    """)
    yield from s.give("Rail Pass")
    yield from s.give("Iron Charm")


# ================================================================ Meadowsong
Q = Quest("S_fluffin", "Thirty Fluffins", "side", giver="willa", reward="The *Sanctuary of Meadowsong* opens its gate for you.",
          blurb="Somebody left the gate of the Sanctuary open. It was not a big gate. It was enough.")


@Q.step("Talk to Willa at the Sanctuary of Meadowsong.", at="meadowsong:8,22", on="talk willa")
def fluffin_ask(s):
    i = yield from s.talk("""
        willa:sad| Don't say anything. I know. The gate is open. It was open *all night*. I had thirty Fluffins in there!
        willa| Twenty-four have come home for breakfast. Six are still out. They are in the village, and they think it is a game.
        willa| If you catch all six for me, I will show you how the Sanctuary works. I could use somebody with patience. Mine has run away with the Fluffins.
        ? Six Fluffins? Easy! / Good luck!
    """)
    if i:
        return "stay"
    yield from s.say("willa", "\"Easy\", you say. I used to talk like that, too. Just go up to them and pick them up. They are all somewhere in *Meadowsong*.", mood="smirk")


FLUFF = {
    "fl#1": "It is sitting on the steps of the hall and greeting everybody who goes in. Nobody has told it that it does not work there.",
    "fl#2": "It has rolled itself up between the heads of cabbage. It is the only cabbage that is breathing.",
    "fl#3": "It is staring at the fishing hut. The fishing hut is staring back. You end the matter.",
    "fl#4": "It jumps straight into your arms, as if it had been waiting for the coach. It is snoring before you have turned round.",
    "fl#5": "This one is standing in the middle of the road with a very important face. It was probably the one who opened the gate.",
    "fl#6": "It is looking at its reflection in the pond. It likes what it sees. You have to carry it away backwards.",
}


@Q.step("Find the six Fluffins in Meadowsong and pick them up.", at="meadowsong:21,14", on="talk fl", base="meadowsong",
        cast=["fl#1 15,12 down mon=Fluffin if=!fl1", "fl#2 24,2 left mon=Fluffin if=!fl2", "fl#3 35,27 down mon=Fluffin wander if=!fl3", "fl#4 2,14 left mon=Fluffin wander if=!fl4", "fl#5 21,24 down mon=Fluffin if=!fl5",
              "fl#6 27,26 down mon=Fluffin wander if=!fl6"])
def fluffin_hunt(s):
    k = nearest(s, "fl#")
    if not k:
        return None
    s.hop(k)
    s.emote(k, "heart")
    yield from s.wait(0.4)
    s.flag(k.replace("#", ""))
    s.remove(k)
    s.ow.refresh_people()
    n = sum(s.has("fl%d" % i) for i in range(1, 7))
    s.sfx("item")
    yield from s.tell(FLUFF[k], "*%d of 6* Fluffins are back." % n if n < 6 else "*All six!* Your arms are full of Fluffin, and so is your nose.")
    return None if n >= 6 else "stay"


@Q.step("Bring the six Fluffins back to Willa.", at="meadowsong:8,22", on="talk willa")
def fluffin_end(s):
    yield from s.talk("""
        willa:happy| ... twenty-eight, twenty-nine, thirty. THIRTY! I count them every evening, and every evening I fall asleep while doing it.
        willa| You have a hand for this. So, listen: the *Sanctuary* is for Wildlings that don't want to fight all the time. They live here as they like, in the grass, by the water, among the rocks.
        willa:happy| Bring me some of yours! If they are happy they find things, and they put them in front of the gate for you. And if two of them get on *very* well, one morning there is an egg in the nest.
    """)
    s.flag("sanctuary")
    s.sfx("item_big")
    yield from s.tell("*The Sanctuary is open to you!* Talk to Willa to let Wildlings from your nestbox move in, to play with them and to collect what they have found.")
    yield from s.give("Bond Treat", 3)


Q = Quest("S_lost", "Lights in the Fen", "side", giver="magda", reward="The *Lantern*: it lights up caves and shows what is hidden in them.",
          blurb="Lasse wanted to see the singing lights of the Mirewater. That was before supper.")


@Q.step("Talk to Magda, the farmer's wife of Meadowsong.", at="meadowsong:34,25", on="talk magda", hide=["lasse"])
def lost_ask(s):
    i = yield from s.talk("""
        magda:sad| Have you seen *Lasse*? He has a straw hat and an excuse for everything. He told Mia that he is going to see the singing lights. In the *Mirewater*!
        magda| There is nothing in the fen but mud and... and I don't know what else. Jost is already looking in the east. Nobody is looking in the west.
        ? I will go to the fen / I am sure he is coming home
    """)
    if i:
        return "stay"
    yield from s.say("magda", "West of the crossroads, where the ground gets soft. The lights only come *in the dark*. Oh, if he only has his hat on!", mood="sad")


@Q.step("Go to the Mirewater after dark and look for the lights.", at="world:79,98", on="step 79,98,4", night=True, hide=["lasse"], cast=["mote#1 77,96 down mon=Lumimote", "mote#2 80,95 down mon=Lumimote", "mote#3 83,97 down mon=Lumimote"])
def lost_lights(s):
    yield from s.talk("""
        @dark 0.35
        | It is dark, and the fen is breathing. Then a small light rises out of the reeds. And a second. And a third. Each of them hums a note, and together it is a chord.
        @emote mote#1 note
        | They are not leading anybody astray. They are looking round to see whether you are *coming*.
        @walk mote#2 80,93 go
        @walk mote#1 79,93 go
        @walk mote#3 81,93
        @wait 0.4
        @dark off
        | The lights float to a hollow in the rock, right in front of you, and disappear inside.
    """)


@Q.step("Follow the lights into the hollow in the Mirewater.", at="@wild/grotto_fen", on="enter grotto_fen", base="grotto_fen", cast=["lasse 7,9 down", "torch 9,9 left mon=Phantorch"], hide=["lasse"])
def lost_found(s):
    yield from s.walk("player", "12,10")
    yield from s.talk("""
        @emote lasse !
        lasse:sad| Who is there? I am not afraid! There are two of us!
        | Next to the boy floats a *Phantorch*. It has put itself between him and the dark, and it looks at you the way a very old night watchman would.
        @walk player 9,10
        lasse| I followed the lights. And then I didn't know the way back. And then it came. It hasn't *said* anything. It just stayed. All the time.
        lasse:happy| When I was scared it got brighter. When I wasn't scared any more it got darker again, to save oil, I think.
        | The Phantorch looks at you for a long time. Then it puts something down in front of you: an old lantern, with a tiny Lumimote sleeping inside.
        @emote torch heart
        lasse| It says you should have it. Well. It doesn't say it. But one can *see* it saying it.
    """)
    yield from s.give("Lantern")
    yield from s.say("lasse", "Can we go home now? I am not tired. I am just a *bit* tired.", mood="blink")


@Q.step("Tell Magda that Lasse is home again.", at="@meadowsong/farm_house", on="talk magda", base="meadowsong/farm_house", cast=["magda 6,7 down", "lasse 8,6 left"])
def lost_end(s):
    yield from s.talk("""
        magda:happy| There he is! With mud up to his ears, and with the *hat*!
        lasse| Mum, I had a night watchman! Made of FIRE!
        magda| Of course, darling. Boots off.
        magda:happy| {player}, I don't know how to thank you. So I do what I always do when I don't know: I cook.
    """)
    yield from s.give("Harvest Pie", 3)
    s.rep("rangers", 5)


Q = Quest("S_honey", "The Honey Thief", "side", giver="hilde", reward="A *Honey Pin* and a cupboard full of honey.", level=12,
          blurb="Every morning a pot of honey is missing at the beekeeper's house. The tracks are as big as plates.")


@Q.step("Talk to Hilde in the beekeeper's house, east of Old Cantor.", at="@wild/beekeeper", on="talk hilde", base="wild/beekeeper")
def honey_ask(s):
    i = yield from s.talk("""
        hilde| One pot every night! The lid neatly put back on, and licked clean! I would almost be flattered.
        hilde| The bees say it is big, white and very polite. The bees exaggerate. But I'm not going out there at night. Will you keep watch for me?
        ? I will keep watch / I sleep at night
    """)
    if i:
        return "stay"
    yield from s.say("hilde", "It comes from the west, along the road, *when it is dark*. Take this, so that you don't fall asleep.")
    yield from s.give("Wild Honey")


@Q.step("Keep watch at night on the road west of the beekeeper's house.", at="world:81,61", on="step 81,61,3", night=True, cast=["bear 77,61 right mon=Blizzbear", "cub#1 76,60 right mon=Snowpuff", "cub#2 75,61 right mon=Snowpuff"])
def honey_night(s):
    yield from s.talk("""
        @emote bear !
        | Big. White. And polite: it wipes its paws on the grass before it steps onto the road. It is a *Blizzbear*, very far away from the snow. Behind it hide two little Snowpuffs.
        | The cubs are thin. The snow must have come too early for them, or too late. They smell the honey in your bag.
    """)
    i = yield from s.tell("What do you do?", choices=(["Share the honey"] if s.st.count("Wild Honey") else []) + ["Chase them away"])
    if s.st.count("Wild Honey") and i == 0:
        s.take("Wild Honey")
        yield from s.talk("""
            @walk player 78,61
            @emote cub#1 heart
            @emote cub#2 heart
            | They eat. It sounds like two small saws. The big one does not eat. It waits until the last drop is gone. Then it lays its huge head against your shoulder for a moment.
            @walk bear 74,62 go
            | In front of the house lies something the next morning that was not there before: a pin of amber, warm from being carried in a paw for a long time.
        """)
        s.flag("honey_shared")
        return
    r = yield from s.battle([encounters.team("Blizzbear", "", ["Snowpuff", ("Blizzbear", 1)], min(s.level(), 30), ai=2)], ally(s), coins=0)
    if r != "win":
        yield from s.walk("player", "86,60")
        return "stay"
    yield from s.tell("The Blizzbear shakes itself, takes its cubs, and trots off to the north. It does not look back. One of the cubs does.")


@Q.step("Tell Hilde who the honey thief was.", at="@wild/beekeeper", on="talk hilde", base="wild/beekeeper")
def honey_end(s):
    if s.has("honey_shared"):
        yield from s.talk("""
            hilde:wow| A mother! With *two* little ones! And I sat inside and put a chair against the door.
            hilde:happy| From today on there is a pot on the fence every evening. The bees agree. They have voted. This pin was lying on the doorstep. It is not for me, I think.
        """)
    else:
        yield from s.talk("""
            hilde| A mother with two little ones? ... Oh. And she put the lid back on every time.
            hilde| You did what I asked you to do. I just wish I had asked for something else. I'll put a pot on the fence tonight. Here, this was lying at the gate.
        """)
    yield from s.give("Honey Pin")
    yield from s.give("Royal Honey", 3)
    yield from s.give("Honeycomb", 5)


# ================================================================ Port Chorus
Q = Quest("S_skiff", "A Boat Called Whatever", "side", giver="brine", reward="The *Skiff*: the whole sea is yours now.", level=13,
          blurb="Behind Captain Brine's jetty lies half a boat. The captain says that it is not broken, only interrupted.")


@Q.step("Talk to Captain Brine at the harbour of Port Chorus.", at="chorus:34,24", on="talk brine")
def skiff_ask(s):
    i = yield from s.talk("""
        brine| You are looking at the sea as if it owed you something. I know that look. I had it, too, before I had a ship.
        brine| Behind the jetty lies a *skiff*. My first. She isn't broken. She is... *interrupted*. A plank here, a sail there, a few nails.
        brine:happy| Get me the material, and I'll do the hammering. In return you get a boat and I get my youth back. For an afternoon.
        ? What do you need? / I get seasick
    """)
    if i:
        return "stay"
    yield from s.say("brine", "*Driftwood*, three pieces, from any beach. *Silk Thread*, one reel, the Webbits in the woods lose it. And *Iron Scrap*, one piece, for the nails.")


@Q.step("Bring Captain Brine 3 Driftwood, 1 Silk Thread and 1 Iron Scrap.", at="chorus:34,24", on="talk brine")
def skiff_bring(s):
    if not (yield from bring(s, "brine", {"Driftwood": 3, "Silk Thread": 1, "Iron Scrap": 1}, "She is waiting, and so am I. But she does it more quietly.")):
        return "stay"
    yield from s.say("brine", "That's the stuff! Smell that? Salt, tar, and bad decisions! Give me a moment.", mood="happy")
    yield from s.fade(lambda: s.sfx("chest"), hold=1.0)
    from ..scenes.entry import TextEntry
    n = yield from s.scene(TextEntry(s.game, "What is the boat called?", s.st.memory.get("boat", ""), 14, True, ["Andante", "Whatever", "Croakle", "Alda"]))
    s.st.memory["boat"] = n or "Whatever"
    yield from s.say("brine", "*%s*! I have heard worse. Mine was called \"Oops\". She is in the water, on the west side of the jetty. Go on, step in!" % s.st.memory["boat"], mood="happy")


@Q.step("Your boat lies on the west side of the big jetty. Step in!", at="chorus:25,29", on="step 25,29,3", props=["skiff boat:0 22,29 free"])
def skiff_launch(s):
    yield from s.talk("""
        @shake 0.4
        | The boat rocks. Nobody is sitting in it yet. Two claws appear over the edge. Then two eyes on stalks.
    """)
    s.critter("claw", "Clawdron", "24,29")
    yield from s.talk("""
        @hop claw
        | A *Clawdron*! It looks at the freshly painted name. It looks at you. It has obviously already moved in.
    """)
    r = yield from s.battle([encounters.team("Clawdron", "", ["Pinchell", ("Clawdron", 1)], s.level(), ai=2)], ally(s), coins=0, backdrop="coast")
    if r != "win":
        yield from s.walk("player", "30,27")
        return "stay"
    yield from s.talk("""
        | The Clawdron salutes with the big claw, takes its towel, and moves one jetty further on.
        @spawn brine 28,29 left
        brine:happy| Ha! He has lived in there since my wedding! I had completely forgotten to mention him.
        brine| Listen, a skiff is easy: step into the water from any beach, and she is there. Don't ask how. *She is there.* Far out there are islands on which nobody has left a footprint for years.
    """)
    yield from s.give("Skiff")


Q = Quest("S_lighthouse", "One Long, Two Short", "side", giver="marit", reward="Light over the whole bay, two Tide Pearls and 1500 coins.",
          blurb="The lighthouse of Port Chorus is dark. Marit has tried everything, even asking nicely.")


@Q.step("Talk to Marit in the lighthouse of Port Chorus.", at="@chorus/lighthouse", on="talk marit", base="chorus/lighthouse")
def light_ask(s):
    i = yield from s.talk("""
        marit| Mind the last step, it isn't there. ... You see the lamp? No? *Nobody* sees it. That is precisely the problem.
        marit:sad| It has always flickered, my grandmother already used to complain about it. Since last week it's been out altogether. The lens is cracked, and there is no juice in the wires.
        marit| I need *Sea Glass*, two pieces, to patch it. And somebody with a spark in their whiskers who gives it a push.
        ? We will get it to shine / Try a candle
    """)
    if i:
        yield from s.say("marit", "A candle. For ships. ... I'll write that down for the days when I need cheering up.", mood="smirk")
        return "stay"
    yield from s.say("marit", "A *Volt* Wildling at the head of your team would do it. They like doing that. It tickles.", mood="happy")


@Q.step("Come back to Marit with 2 Sea Glass and a Volt Wildling at the head of your team.", at="@chorus/lighthouse", on="talk marit", base="chorus/lighthouse", cast=["marit 5,8 down"])
def light_end(s):
    lead = s.st.leader()
    if not lead or "VOLT" not in lead.types:
        yield from s.say("marit", "The lens is one thing. But without *Volt* at the head of your team it stays a very big magnifying glass. Zaplings and Plugbugs hang about on the roads round here.")
        return "stay"
    if not (yield from bring(s, "marit", {"Sea Glass": 2}, "Oh, a good spark you have there! Only the lens is missing now. Sea Glass washes up on every beach.")):
        return "stay"
    yield from s.talk("""
        marit| Right. The glass is in. Now you. When I say *now*.
        marit:happy| *Now!*
        @sfx fx_volt
        @flash
        @shake 0.4
        @wait 0.6
        | %s shakes itself, and every hair stands on end. Above you something hums, clicks, and begins to turn.
        marit:wow| It SHINES! It has never shone like that! Look, one can see all the way to Hermit's Rest!
        marit| And now the signal. Every night, for whoever is out there. My grandmother taught me: one long, two short, one long. *Here is the harbour, and there is soup.*
    """ % lead.name)
    s.st.set("S_lighthouse_done")
    yield from sing(s, 4, "One long, two short, one long", 9, 3, ["up", "down", "down", "up"])
    yield from s.give("Tide Pearl", 2)
    yield from s.coins(1500)
    yield from s.say("marit", "... That's odd. Out there, by the old wreck in the west. Something has *blinked back*.", mood="wow")


Q = Quest("S_ship", "The Ship That Never Arrived", "side", "S_lighthouse", giver="marit", reward="A *Ghost Charm*, the captain's helm, and somebody who prefers to stay.", level=18,
          blurb="For eighty years a grey ship has been waiting for a signal. Now it has seen one, and it is answering.")


@Q.step("Talk to Marit in the lighthouse again.", at="@chorus/lighthouse", on="talk marit", base="chorus/lighthouse")
def ship_ask(s):
    i = yield from s.talk("""
        marit| It blinks every night now. From the wreck on the west coast. I have written it down: "WHERE... HAVE... YOU... BEEN?"
        marit| I looked it up in the old logbook. Eighty years ago, in the great autumn storm, a ship was expected here: the *Lamento*. That night the lamp was out. She never came.
        marit:sad| Nobody has lived on that wreck for eighty years. But somebody is *waiting* there. Would you go there and tell them...? I don't know what. You will know.
        ? I will go / Perhaps later
    """)
    if i:
        return "stay"
    yield from s.say("marit", "Go *at night*. By day the door is only a door.")


@Q.step("Go aboard the wreck on the west coast at night.", at="@wild/shipwreck", on="enter wild/shipwreck", night=True, base="wild/shipwreck", cast=["halvard 8,5 down", "smutje 4,6 right", "mate 12,7 left"], music="mystery")
def ship_board(s):
    yield from s.walk("player", "8,7")
    yield from s.talk("""
        | It smells of salt and candles. Three figures turn round to you. You can see the wall through them.
        halvard| *Visitors!* Smutje, straighten your hat! ... I am Captain Halvard of the Lamento. Tell me, young person. Was that light *yours*?
        mate| One long, two short, one long. I said so. I SAID that it would come.
        smutje:sad| You said it for eighty years.
        halvard| We were right off the coast. The waves as high as houses. "We go on when we see the signal", I ordered. An order is an order. So we waited.
        halvard| "Here is the harbour..." How did it go on, mate?
        mate:happy| "... and there is *soup*", Captain.
        @wait 0.8
        | All three of them look at you. Very hopefully.
    """)


SOUPS = ("Pepper Stew", "Radish Broth", "Mushroom Skewers", "Kelp Rolls", "Harvest Pie", "Festival Dumplings", "Moonplum Pudding", "Bitter Nut Bread", "Sourleaf Salad", "Date Balls", "Honey Cake")


@Q.step("Bring the crew of the Lamento something warm to eat, at night. Best of all: soup.", at="@wild/shipwreck", on="talk halvard", night=True, base="wild/shipwreck", cast=["halvard 8,5 down", "smutje 4,6 right", "mate 12,7 left"], music="mystery")
def ship_soup(s):
    st = s.st
    got = [k for k in SOUPS if st.count(k)]
    if not got:
        yield from s.say("halvard", "No hurry. We have practice in waiting. But if you should happen to pass a kitchen... every dish is welcome.")
        return "stay"
    i = yield from s.ask("halvard", "Do I smell... No. I don't smell anything any more. But I *remember* smelling it. What do you have there?", got[:4] + ["Nothing yet"], len(got[:4]))
    if i is None or i >= len(got[:4]):
        return "stay"
    s.take(got[i])
    soup = got[i] in SOUPS[:2]
    yield from s.say("smutje", "%s! %s" % (got[i], "It's *soup*! Real soup!" if soup else "That's not soup. ... It's *better*. It's something somebody has carried here."), mood="wow")
    yield from s.talk("""
        | They sit down at the table, all three of them. The spoons clatter. The food runs straight through them and onto the floor. Nobody mentions it.
        @wait 0.8
        halvard:happy| Exactly like that. That's exactly how it was supposed to taste.
        halvard| Mate. Enter in the log: "Signal seen. Harbour reached. Food excellent." ... Eighty years, and I didn't know how to end the page.
        @music harp
        mate:happy| Permission to go ashore, Captain?
        halvard:happy| *Permission granted.*
        @sfx harp
        @flash
        @vanish smutje
        @vanish mate
        halvard| The helm is for you. She was a good ship. She only waited at the wrong place.
        @vanish halvard
        @music off
        @wait 0.6
        | It is quiet. On the captain's chair lies a small charm. And under the table something is hiding that didn't want to go ashore.
    """)
    yield from s.give("Ghost Charm")
    yield from s.furnish("helm:0")
    s.critter("wisp", "Wispur", "9,7")
    s.emote("wisp", "heart")
    yield from s.gift("Wispur", int(s.level()), mark="")
    s.remove("wisp")
    s.flag("S_ship_done")


Q = Quest("S_band", "The Broken Strings", "side", "chimes>1|B3|C3", giver="juke", reward="1800 coins, Courage Candy, and your picture on a record sleeve.",
          blurb="Juke's band has a concert tonight. What it does not have: a drummer, a singer and a second song.")


@Q.step("Talk to Juke in Port Chorus.", at="chorus:11,14", on="talk juke")
def band_ask(s):
    i = yield from s.talk("""
        juke:angry| DISASTER! My drummer has quit! He has a job at the Foundation now. As a *quiet person*! And my singer has a cold. She sounds like a Croakle.
        juke:wow| Wait. A CROAKLE. That's IT! Wildlings! The first band in the world with Wildlings!
        juke| I need one who can hit: *Stone, Brawl, Earth or Metal*. And one with a voice: *Water, Gale or Mystic*. Bring both in your team, and you play tonight as well. You look like tambourine.
        ? I am in! / Too loud for me
    """)
    if i:
        return "stay"


@Q.step("Come to Juke with a drummer (Stone, Brawl, Earth or Metal) and a singer (Water, Gale or Mystic) in your team.", at="chorus:11,14", on="talk juke")
def band_cast(s):
    a, b = knows(s, "STONE", "BRAWL", "EARTH", "METAL"), knows(s, "WATER", "GALE", "MYSTIC")
    if not a or not b or a is b and len([c for c in s.st.party if set(c.types) & {"STONE", "BRAWL", "EARTH", "METAL", "WATER", "GALE", "MYSTIC"}]) < 2:
        yield from s.say("juke", "Still missing: %s. Without that it's just me. And me alone is... well. *Loud.*" % " and ".join([t for t, c in (("a *drummer*", a), ("a *singer*", b)) if not c] or ["one of the two, nobody can do both"]))
        return "stay"
    s.st.memory["band"] = [a.name, b.name]
    yield from s.talk("""
        juke:wow| %s! Hit that barrel! ... *WHOA.* And %s! Give me an A! ... That was an F. I LOVE it!
        juke:happy| Tonight, when the lamps are on, on the square by the fountain! Come *in the dark*, wear something with fringes!
    """ % (a.name, b.name))


@Q.step("Play with the Broken Strings, after dark on the square of Port Chorus.", at="chorus:30,15", on="step 30,15,3", night=True, base="chorus", hide=["juke"])
def band_play(s):
    from ..scenes.echo import Echo
    a, b = s.st.memory.get("band", ["Drummer", "Singer"])
    s.spawn("juke", "31,14", "down")
    s.prop("drum", "drums:0", "33,14")
    crowd(s, [("lass", "28,16", "up"), ("kid", "30,16", "up"), ("sailor", "32,16", "up"), ("woman_b", "34,15", "left"), ("dancer", "27,15", "right"), ("grandma", "35,16", "up")])
    yield from s.walk("player", "29,14")
    s.face("player", "down")
    yield from s.talk("""
        juke:happy| GOOD EVENING, PORT CHORUS! We are The Broken Strings! We have ONE SONG! And tonight it has a SECOND VERSE!
        | %s raises its paws over the drums. %s takes a deep breath. You have the tambourine. *One, two, one two three four!*
    """ % (a, b))
    n = yield from s.scene(Echo(s.game, "The Broken Strings", "arcade", ["up", "up", "left", "right", "up", "down", "left", "down", "right", "up"], 6, 2, 3))
    s.sfx("firework")
    good = (n or 0) >= 6
    for i in range(6):
        s.hop("guest%d" % i)
        yield from s.wait(0.08)
    if good:
        yield from s.talk("""
            | The windows rattle. The Zaplings on the lamps flash in time. In the front row a grandmother is dancing who only wanted to buy fish.
            juke:happy| DID YOU HEAR THAT? They want it AGAIN! They want OUR ONE SONG AGAIN!
        """)
    else:
        yield from s.talk("""
            | It was wrong from the third bar on. It was wrong *with conviction*. The square is on its feet, and nobody has noticed that you were playing two different songs.
            juke:happy| That was the most honest concert of my life! Now we have TWO songs!
        """)
    yield from s.coins(1800 if good else 1200)
    yield from s.give("Courage Candy", 3)
    yield from s.furnish("drums:0")
    s.unprop("drum")


# ================================================================ Embersong
Q = Quest("S_springs", "Lukewarm", "side", giver="gustl", reward="Free baths for ever, an *Ember Crystal* and three Patience Orbs.", level=19,
          blurb="The hot spring of Embersong has become a warm spring. Gustl fears the worst: a cool spring.")


@Q.step("Talk to Gustl in the bathhouse of Embersong.", at="@embersong/bathhouse", on="talk gustl", base="embersong/bathhouse")
def springs_ask(s):
    i = yield from s.talk("""
        gustl:sad| Feel that. No, really. Put your hand in. ... *Lukewarm.* I came for a weekend, I stayed for the heat, and now I'm sitting in SOUP.
        gustl| Granny Koi says the water comes from Mount Crescendo, through an old pipe. Somebody must be sitting on it.
        gustl:sad| I would go myself. But I have been in the water since spring. I don't think I still have bones.
        ? I will have a look / Get out then
    """)
    if i:
        yield from s.say("gustl", "Out? There are clothes out there. And *appointments*.", mood="wow")
        return "stay"
    yield from s.say("gustl", "Through the tunnel of Mount Crescendo, in the *western* chamber. Hurry! My toes are getting thoughtful.", mood="happy")


@Q.step("Find out who is sitting on the hot spring: western chamber of the Crescendo Depths.", at="crescendo:15,31", on="talk vol", base="crescendo", cast=["vol 15,29 down mon=Volcadon sleep"])
def springs_vol(s):
    yield from s.talk("""
        | A *Volcadon*, as big as a coach. It is lying with its whole belly on the grate from which the hot water should come, and it is asleep. It has the face of somebody who has found the best place in the world.
        | You push. You might as well push the mountain.
    """)
    i = yield from s.tell("What do you do?", choices=["Wake it gently, with music", "Wake it with a bang", "Let it sleep for now"], cancel=2)
    if i == 2:
        return "stay"
    if i == 0 and (yield from sing(s, 5, "Good morning, Volcadon", 2, 3)):
        s.actor("vol").asleep = False
        yield from s.talk("""
            @wait 0.6
            @emote vol note
            | One eye opens. It listens to the end, very politely. Then it gets up, stretches until the ceiling crumbles, and turns round once.
            @sfx splash
            | Under it the water shoots up, boiling hot! The Volcadon lies down again. One metre further to the left. It was only the *second* best place after all.
        """)
        return
    s.actor("vol").asleep = False
    s.shake(0.8)
    s.sfx("roar")
    yield from s.tell("That was perhaps a little abrupt. It is awake. It has got out of bed on the wrong side, and its bed is *lava*.")
    r = yield from s.battle([encounters.Team("", [Creature("Volcadon", int(s.level()) + 1, smart=True, rare=False)], wild=True)], ally(s), size=(2, 1), kind="boss", music="boss", backdrop="volcano", coins=0,
                            boss=dict(hp=2.0, acts=1, calm=True, end="%s yawns. It has forgotten why it was angry.", phases=[dict(at=0.5, text="It is stamping its feet! The ground gets hot!", stat={"atk": 1})]))
    if r != "win":
        s.actor("vol").asleep = True
        return "stay"
    yield from s.tell("The Volcadon trudges off to the left, grumbling, and falls asleep again before it has finished lying down. Behind it the water shoots up, boiling hot.")


@Q.step("Go back to the bathhouse and test the water.", at="@embersong/bathhouse", on="talk koi", base="embersong/bathhouse")
def springs_end(s):
    yield from s.talk("""
        koi:happy| Hot! Hot, hot, hot! The way it has been since my great-grandmother. Did you hear Gustl? He sighed so loudly that the lanterns swayed.
        koi| Whoever brings the heat back never pays here again. That's a house rule. I have just made it.
        koi| And this got stuck in the sieve when the water came. The mountain sends it to you, I would say.
    """)
    yield from s.give("Ember Crystal")
    yield from s.give("Patience Orb", 3)


Q = Quest("S_chili", "For Very Small Babies", "side", "cooking", giver="salvo", reward="A *Glass Heart* and the respect of a very hot-headed cook.",
          blurb="Chef Salvo of Embersong says that nobody north of the volcano can cook. Uncle Basil would like a word.")


@Q.step("Talk to Chef Salvo in Embersong.", at="@embersong/cook_house", on="talk salvo")
def chili_ask(s):
    i = yield from s.talk("""
        salvo| BASIL? You learned to cook from *BASIL*? Ha! He puts CREAM into it! We were at the cooking school together. He cried when we cut onions!
        | You remember that Basil tells the same story the other way round.
        salvo:smirk| Bring me a *Pepper Stew*. One that you have cooked yourself. If I have to reach for the milk, you have won!
        ? Get the milk ready / I am not hungry
    """)
    if i:
        return "stay"


@Q.step("Cook a Pepper Stew and bring it to Chef Salvo.", at="@embersong/cook_house", on="talk salvo")
def chili_end(s):
    if not (yield from bring(s, "salvo", {"Pepper Stew": 1}, "Where is the Pepper Stew? I have already folded the napkin! *Pepperroot* grows here behind every house, a kitchen or a campfire you will find yourself.")):
        return "stay"
    yield from s.talk("""
        salvo| So. Let us see. One spoon. ... Hm. Mild. Almost like mil...
        @wait 1.2
        | He stops. A single drop of sweat runs down his forehead.
        salvo| ... It has... a *second* verse.
        @wait 0.8
        @shake 0.6
        @emote salvo !
        salvo:wow| MILK! *MILK!!*
        @wait 0.8
        | He drinks two jugs. Then he sits on the floor for a while, smiling.
        salvo:happy| There was cream in it. CREAM! First it pretends to be nice, and THEN! Basil, you genius! I never understood it. For thirty years!
        salvo:happy| Take this. It came out of my first oven. It is hot-tempered and fragile. Like me.
    """)
    yield from s.give("Glass Heart")
    yield from s.give("Pepperroot", 5)
    yield from s.say("salvo", "And when you see Basil, tell him... tell him that I still have his *knife*. He may come and get it. I'll cook.")


# ================================================================ Canticle
Q = Quest("S_fossil", "The Stone That Hums", "side", "A1|B1|C1", giver="samir", reward="A *Skimmerix*, after ten thousand years.",
          blurb="Samir has dug up half a wing made of stone. When the wind is right, it hums.")


@Q.step("Talk to the digger Samir in Canticle.", at="canticle:21,18", on="talk samir")
def fossil_ask(s):
    i = yield from s.talk("""
        samir| Slowly, slowly... Come here. Put your ear on this. Not THERE, that is Dr. Ibis's sandwich.
        | A slab of stone, and on it the print of half a wing, as fine as if somebody had breathed it on. When you hold your ear against it, it hums.
        samir:happy| You hear it as well! Ibis says I've had too much sun. That is no bone. That is something that is *asleep*.
        samir| The other half must be somewhere. The storm carried stones as far as Rondo. *Hanne* the miner finds everything there. Ask her! And then to Professor Linden, she has a machine for everything.
        ? Give me the stone / That is a job for scholars
    """)
    if i:
        return "stay"


@Q.step("Ask the miner Hanne in Rondo about the other half of the stone.", at="@rondo/miner_house", on="talk hanne")
def fossil_hanne(s):
    yield from s.talk("""
        hanne| A stone with half a wing? That hums? Hm. No. I only have a doorstop that...
        @wait 0.8
        | Both of you look at the doorstop.
        hanne:wow| For *six years* I have thought the door was humming!
        hanne:happy| Take it. But tell me what comes out. If it is another boot, I want it.
    """)


@Q.step("Bring both halves to Professor Linden's laboratory in Prelude.", at="@prelude/lab", on="talk linden", base="prelude/lab", cast=["linden 9,4 down"])
def fossil_lab(s):
    yield from s.talk("""
        linden:wow| Fascinating! Two halves of a print, and they hum in *thirds*! Put them on the table. No, not on that one, that one bites.
        @sfx orb_close
        | The halves fit together without a crack. The humming becomes deeper. And then it stops, as if something were waiting.
        linden| It's asleep. And how does one wake somebody who has been asleep for ten thousand years? *Carefully.* Play the rhythm of the wings to it. I'll turn the lamp to "spring morning".
    """)
    if not (yield from sing(s, 6, "The rhythm of the wings", 3, 3)):
        return "stay"
    yield from s.talk("""
        @flash
        @shake 0.5
        @sfx orb_open
        | A crack. A flake. And then four wings unfold, as clear as window glass, and the papers of a whole year of research fly through the room.
    """)
    s.critter("skim", "Skimmerix", "11,5")
    yield from s.talk("""
        @hop skim
        linden:wow| A *SKIMMERIX*! They have been extinct since before there was music! Emil! EMIL! Write that down! Write EVERYTHING down!
        @emote skim ?
        linden:happy| It's looking at you. You were the first thing it heard. I believe it has just made up its mind. And I believe it's hungry.
    """)
    yield from s.gift("Skimmerix", int(s.level()) + 1)
    s.remove("skim")
    s.rep("scholars", 15)


@Q.step("Tell Samir in Canticle what was asleep in the stone.", at="canticle:21,18", on="talk samir")
def fossil_end(s):
    yield from s.talk("""
        samir:wow| It FLIES? My stone FLIES?
        | You show him. The Skimmerix takes a turn round his head and sits down on his hat.
        @emote samir heart
        samir:happy| Ten thousand years. And it lands on *my hat*. ... I'll never take it off again.
        samir| There is a second thing that I dug out in the same place. It is no use to a scholar, it is just beautiful. Here.
    """)
    yield from s.give("Sun Crystal")
    yield from s.furnish("fossil:0")


Q = Quest("S_tomb", "Manners", "side", "A1|B1|C1", giver="idris", reward="A *Dune Charm*, a Sun Disc, and a Sphinkit with good manners.", level=18,
          blurb="In the desert there is a tomb whose guardians have never fought anybody. They only want to be greeted properly.")


@Q.step("Talk to Idris in Canticle.", at="canticle:20,13", on="talk idris")
def tomb_ask(s):
    i = yield from s.talk("""
        idris| East of here there is a *tomb* in the dunes. Treasure hunters go in with shovels and come out without trousers. Nobody has fought them. They were just badly brought up.
        idris| Three guardians sit in it. One has to greet them. The *eldest* first, the youngest last. That is all.
        | You ask how one can tell who is the eldest.
        idris:smirk| Not by the size! The big ones are only big. The young ones hop about. The old ones sit. And the very old ones no longer bother to open their eyes.
        ? I have good manners / Without trousers?
    """)
    if i:
        return "stay"
    yield from s.say("idris", "Take off your hat. If you have none, take it off all the same.", mood="happy")


@Q.step("Greet the three guardians in the Buried Tomb in the far east of the desert: the eldest first.", at="@wild/grotto_tomb", on="talk sph", base="grotto_tomb",
        cast=["sph#1 17,8 down mon=Sphynxar", "sph#2 13,9 down mon=Sphinkit sleep", "sph#3 20,12 left mon=Sphinkit wander"])
def tomb_greet(s):
    st = s.st
    k = nearest(s, "sph#")
    n = st.counters.get("greet", 0)
    if k != ("sph#2", "sph#1", "sph#3")[n]:
        st.counters["greet"] = 0
        s.sfx("no")
        yield from s.talk("""
            | You bow. It does not bow back. All three of them look at one another. Somebody sighs.
            @dark 0.9
            @sfx wind
        """)
        yield from s.warp("grotto_tomb:16,13", "up")
        s.ow.dark_goal = 0.0
        yield from s.tell("A gust of wind, sand, darkness - and you are standing at the entrance again. Your trousers are still there. That was a warning.")
        return "stay"
    st.counters["greet"] = n + 1
    s.pose("player", "bow", 0.8)
    s.sfx(("note_up", "note_right", "harp")[n])
    a = s.actor(k)
    a.asleep = False
    s.emote(k, "note")
    yield from s.wait(0.8)
    if n < 2:
        yield from s.tell(("You bow to the sleeping one. It does not open its eyes. But it *smiles*, just a little, like stone when the sun reaches it.",
                           "You bow to the big one. It lowers its head until its beard touches the ground.")[n])
        return "stay"
    st.counters.pop("greet", None)
    yield from s.talk("""
        | You bow to the little one. It is so surprised that it falls over. Then it bows back. Four times, to be on the safe side.
        @shake 0.8
        @sfx door
        | Behind the pillars a slab slides aside. Behind it: gold, dust, and a very old visitors' book. The last entry is from the year 611. *"Lovely people."*
    """)
    yield from s.give("Dune Charm")
    yield from s.give("Sun Disc")
    yield from s.tell("You sign the book. When you turn round, the little Sphinkit is sitting on your shoes. The two old ones nod.")
    yield from s.gift("Sphinkit", int(s.level()))


# ================================================================ Cadenza
Q = Quest("S_snowman", "The Agent Will Be in Touch", "side", giver="nils", reward="First place: a *Frost Fang*, a Frost Crystal and a snowman that never melts.",
          blurb="Tonight is the great snowman contest of Cadenza. Nils has everything except a snowman.")


@Q.step("Talk to Nils in Cadenza.", at="cadenza:15,14", on="talk nils")
def snow_ask(s):
    i = yield from s.talk("""
        nils| The snowman contest is *today*! And Britta has one made of lemon ice! And Lumi's can SKATE! And mine is just a heap with ambitions!
        nils| He needs a nose, two eyes and hair. A *Snow Radish*, two *Smooth Stones* and *Soft Fluff*. If you get that, we'll be a team! Fifty-fifty! You get the fifty!
        ? Deal! / I have cold hands
    """)
    if i:
        return "stay"


@Q.step("Bring Nils a Snow Radish, 2 Smooth Stones and Soft Fluff for the snowman.", at="cadenza:15,14", on="talk nils", cast=["rupert 18,14 left", "eleonore 19,15 left"], props=["sm1 snowman:0 12,13", "sm2 snowman:1 17,12"])
def snow_end(s):
    from ..scenes.echo import Timing
    st = s.st
    if not st.has("snow_parts"):
        if not (yield from bring(s, "nils", {"Snow Radish": 1, "Smooth Stone": 2, "Soft Fluff": 1}, "He can't see anything yet! And he can't smell anything!")):
            return "stay"
        s.flag("snow_parts")
        yield from s.say("nils", "He can SEE! Quick, the hair! The jury is already here! They are Lord Rupert and Lady Eleonore, and they have never laughed at anything!", mood="happy")
    n = yield from s.scene(Timing(s.game, "The finishing touches", 4, 1.1, ("The nose!", "Left eye!", "Right eye!", "The hair!"), "snow", "Snow Radish"))
    if (n or 0) < 6:
        yield from s.talk("""
            | The nose is on the back of the head. One eye is looking at Meadowsong, the other one at Port Chorus.
            rupert| *Modern.* ... No.
            nils:sad| We'll do it again. Nobody has seen that. Except for everybody.
        """)
        return "stay"
    yield from s.talk("""
        | You step back. He is *magnificent*. He looks like somebody who knows the weather personally.
        eleonore| Britta's snowman has been eaten by its maker. Lumi's snowman has skated off down the hill. And this one here...
        @wait 0.8
        rupert:happy| ... looks like my *grandfather*! Ha! Exactly like that! Every morning! Hahaha!
        nils:wow| He's LAUGHING! Lord Rupert is LAUGHING!
        @sfx achieve
        eleonore:happy| First place. Without discussion. My husband has not laughed since the business with the soup.
    """)
    st.flags.discard("snow_parts")
    yield from s.give("Frost Fang")
    yield from s.give("Frost Crystal")
    yield from s.furnish("snowman:0")
    yield from s.say("nils", "He is going to be famous. He'll need an agent! Do you know anybody? With a hat?", mood="happy")


Q = Quest("S_halt", "Halt!", "side", giver="quentin", reward="A *Lucky Clover* and a suit of armour.", level=21,
          blurb="For thirty-one years Sir Quentin has been saying \"halt\". Not once has anybody been worth halting.")


@Q.step("Talk to Sir Quentin in front of Castle Cadenza.", at="cadenza:26,17", on="talk quentin")
def halt_ask(s):
    i = yield from s.talk("""
        quentin| Halt! ... Yes, yes. You may pass. *Everybody* may pass. The postman, the soup, the cat.
        quentin:sad| Thirty-one years. Do you know how many intruders I have caught? *None!* There has never been one! My father caught four! My grandfather caught a bear!
        | He looks to the left and to the right. His visor squeaks.
        quentin| You don't happen to have plans for tonight? You could... well... *break in*. A little. As a favour.
        ? I will break in tonight / That is illegal
    """)
    if i:
        yield from s.say("quentin", "I know. That's what would make it so *nice*.", mood="sad")
        return "stay"
    yield from s.say("quentin", "Splendid! After dark! To the castle gate, as quietly as you can! And don't tell me when!", mood="happy")


@Q.step("After dark: sneak past Sir Quentin to the gate of Castle Cadenza.", at="cadenza:25,11", on="step 25,11,2", night=True, cast=["quentin 26,16 down"])
def halt_night(s):
    quiet = s.ow.player.time > 0.3
    if quiet:
        yield from s.talk("""
            | You have crept past him like a cat. He has noticed nothing. He is standing there and looking bravely in the wrong direction.
            | You wait. You clear your throat. You clear your throat again. In the end you ring the bell on the gate.
        """)
        s.sfx("harp")
    yield from s.talk("""
        @emote quentin !
        @face quentin player
        quentin:wow| *HALT!*
        @walk quentin 25,13 run
        quentin:happy| Halt! HALT! An INTRUDER! On MY watch! Stay where you are! Oh, this is wonderful! Stay exactly like that!
        quentin| In the name of the castle! I challenge you! I have been practising the sentence since I was *nineteen*!
    """)
    yield from s.walk("player", "25,11")
    s.face("player", "down")
    r = yield from s.battle([s.team("quentin", ["Runeguard", "Gargoling", "Maskling", ("Ferrox", 1)][:3 + bool(ally(s))], 1, ai=2)], ally(s), backdrop="cityw", music="duel")
    if r != "win":
        yield from s.walk("player", "22,16")
        yield from s.say("quentin", "CAUGHT! In the cell with you! We don't have a cell. ... Would you come and break in again tomorrow?", mood="happy")
        return "stay"
    yield from s.talk("""
        quentin:happy| Defeated! In an honest duel, in the snow, at midnight! My father only caught people who were asleep!
        quentin| {player}, you are the best criminal I have ever met. This grew in the crack where I have been standing for thirty-one years. I watered it. It has four leaves.
    """)
    yield from s.give("Lucky Clover")
    yield from s.say("quentin", "And my old armour. It squeaks at every quarter to, but it is *loyal*. Now off with you! And if anybody asks: you escaped.", mood="happy")
    yield from s.furnish("armor:0")


# ================================================================ after the story of the Chimes
Q = Quest("S_isle", "The White Spot", "side", "A8", giver="quill", reward="Three treasure maps, a Shining Star, and an island that has the name you gave it.",
          blurb="On Ottilie Quill's last map there is one white spot, far out in the eastern sea. She did not forget it. She left it free.")


@Q.step("Talk to Mr. Quill in the map house of Prelude.", at="@prelude/map_house", on="talk quill")
def isle_ask(s):
    i = yield from s.talk("""
        quill| Sit down, {player}. I would like to show you something. This is my mother's *last* map. She drew it when she was already on the run.
        | All of Lirien, in fine brown ink. Every brook, every stone. Only far out in the east, in the middle of the sea, there is an island without a name.
        quill| My mother *never* forgot a name. So why this one? I have been thinking about it for twenty years. I cannot go there myself. I get seasick in the bathtub.
        ? I will sail there / The sea is so big
    """)
    if i:
        return "stay"
    yield from s.say("quill", "East of the delta, further than the ferries go. You need a boat of your own. *Captain Brine* in Port Chorus knows about boats." if not s.st.count("Skiff") else "East of the delta, further than the ferries go. Your skiff will make it.")


@Q.step("Sail to the nameless island in the far east and look into its cave.", at="@wild/grotto_drift", on="enter grotto_drift", base="grotto_drift", props=["ea easel:1 24,7", "cr crates:0 28,7", "la lamp:0 23,8"])
def isle_cave(s):
    from ..scenes.entry import TextEntry
    yield from s.walk("player", "17,10")
    yield from s.talk("""
        | Somebody has lived here. A folding table, a lamp, an easel. Everything in its place, as if she had only gone out to look at the weather.
        @walk player 24,8
        @face player up
        | On the easel lies a sheet of paper, weighed down with a green pebble.
    """)
    yield from s.note("If you are reading this, you have come further than anybody I know. Except Alda.", "I have given names to eight hundred and twelve places. All of them because I had to: roads, borders, orders.",
                      "This one I leave free. A place where one was happy should get its name from somebody who isn't running away.", "The pencil lies next to it. - O. Q.")
    n = None
    while not n:
        n = yield from s.scene(TextEntry(s.game, "What is the island called?", "", 14, False, ["Ottilie's Rest", "Far Enough", "Fermata", "Here"]))
        n = (n or "").strip()
    s.st.memory["isle"] = n
    places.name_isle(n)
    s.sfx("page")
    yield from s.tell("You write: *%s*. It looks as if it had always stood there." % n, "In the crates there are three rolled-up maps with crosses on them. She did not only draw roads, it seems.")
    yield from s.give("Treasure Map", 3)


@Q.step("Tell Mr. Quill the name of the island.", at="@prelude/map_house", on="talk quill", base="prelude/map_house", cast=["quill 6,4 down"])
def isle_end(s):
    yield from s.talk("""
        | You tell him about the table, the lamp and the note. He takes off his glasses and polishes them for a very long time.
        quill| Happy. She was *happy* there. For twenty years I have imagined her in the rain.
        quill| What is it called?
        | You tell him: *%s*.
        @wait 0.8
        quill:happy| %s. ... Yes. That is right. I would never have thought of it.
        | He dips the pen in the ink and writes it on the wall map, with his left hand, without shaking.
    """ % (s.st.memory.get("isle", "Here"), s.st.memory.get("isle", "Here")))
    yield from s.give("Shining Star")
    yield from s.furnish("globe:0")
    yield from s.say("quill", "Now the map is finished. ... What a dreadful thought. Is there nothing further out?", mood="happy")

