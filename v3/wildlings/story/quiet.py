"""The Quiet: with the ranger Tamsin against the Sordine Foundation for Rest and its Mutes."""
from .. import encounters
from ..creature import Creature
from . import Quest
from .common import homestead, mute_off, recruit, sing

WITH = ["tamsin"]

# ================================================================ B1
B1 = Quest("B1", "The Silent Hollow", "B", "prologue_done", reward="An echo is a small thing. Until it is gone.",
           blurb="Whole valleys in Murmurwood have fallen silent. The ranger Tamsin wants to know why.")


@B1.step("Visit the ranger Tamsin in the Ranger Lodge in Murmurwood, north of Prelude.", at="@wild/ranger_lodge", on="talk tamsin")
def b1_tamsin(s):
    yield from s.talk("""
        tamsin| Shut the door. Quietly. ... Thank you.
        tamsin| You are {player}. The professor wrote: "a good heart and good shoes". I can see the shoes.
        ? And the heart? / They used to be my grandma's.
        tamsin:smirk| We will see about the rest on the way.
        tamsin| I count voices. Every morning, before the sun is up. There are forty-one kinds in this forest. Last week I counted thirty-eight. This morning it was thirty-one.
        tamsin| They have not gone away. That is the strange part. They sit there. They breathe. But they are grey, and they do not make a sound.
        tamsin:sad| One gets used to a lot of things out here. Not to that.
        tamsin| It is worst in *Echo Hollow*, west of here. I was about to leave. You can talk while you walk, can't you? Good. Then please don't.
    """)
    yield from recruit(s, "tamsin", "I walk quietly and I carry the food. Shall we go together?")


@B1.step("Go to Echo Hollow, west of the Ranger Lodge.", at="@wild/echo_hollow", on="enter echo_hollow", base="echo_hollow", cast=["tamsin 23,28 up", "gm#1 20,27 down mon=Echowing grey", "gm#2 28,28 left mon=Pebblit grey", "gm#3 27,25 down mon=Squirmlet grey"])
def b1_echo(s):
    yield from s.walk("player", "24,28")
    s.face("tamsin", "player")
    yield from s.talk("""
        tamsin| Echo Hollow. Go on. Call something. Everybody does.
        ? Hello! / Tamsin is great!
        @pose player wave 1.0
        @wait 0.8
        | You shout as loudly as you can. You can hear your own voice setting off into the dark.
        @wait 0.9
        | It does not come back.
        tamsin:sad| When I was little, it used to answer for so long that one could hold a conversation with oneself. You might say it was my first friend out here.
        | An Echowing is sitting on the ground, as grey as old paper. It looks at you, and it looks through you.
        tamsin| It is not ill. It is not hurt. It has just... stopped. Come on. Deeper in. Quiet feet.
    """)


@B1.step("Find out what has silenced the hollow. Something is humming in the great cave in the north.", at="echo_hollow:24,9", on="step 24,9,3", base="echo_hollow", cast=["presto 21,8 right", "largo 27,8 left", "gm#4 17,10 down mon=Echowing grey", "gm#5 31,10 down mon=Nibbit grey", "gm#6 19,6 down mon=Pebblit grey"],
         props=["mute mute:0 24,6"], music="mystery")
def b1_duo(s):
    s.spawn("tamsin", "25,11", "up")
    yield from s.walk("player", "24,10")
    s.ow.player.dir = "up"
    yield from s.talk("""
        presto:happy| ... andthenwesetupTHREEofthesebeforelunchandthenlunchandthenthreeMORE!
        largo| ... Lunch.
        presto:surprised| Somebody'sthere! Largo! LARGO! There's somebody THERE!
        largo| ... Where?
        presto:angry| THERE!
        largo| ... Oh. Hello.
        tamsin:angry| Rangers of Murmurwood. What is that thing?
        presto:happy| That? That's a *Mute*! It takes all the noise out of the air, and then it's quiet, and then everybody's happy! And we do it all for FREE!
        largo| ... We get soup.
        presto| For free and for SOUP!
        tamsin| They are not happy. They are grey. Look at them.
        largo| ... I did look.
        presto:surprised| That's only at the beginning! The Maestra says... I'm not supposed to say what the Maestra says!
        largo| ... You are not supposed to say "Maestra", either.
        presto:angry| That's IT! Now you've made me TALK! Largo, we fight!
        largo| ... Now?
        presto| YES, NOW!
    """)
    r = yield from s.battle([s.team("presto", ["Zapling", "Whiskit"], 0, ai=2), s.team("largo", ["Mossnail", "Dillo"], 0, ai=2)], WITH, size=(2, 2), backdrop="cave",
                            before=[("Presto", "presto", "Quickquickquick!"), ("Largo", "largo", "... Slowly.")])
    if r != "win":
        return "stay"
    yield from s.talk("""
        presto:sad| We've lost! Already! And I had a speech prepared!
        largo| ... It was a long speech.
        presto| Retreat!
    """)
    yield from s.walk("presto", "18,8", run=True)
    s.sfx("bump")
    s.hop("presto")
    yield from s.say("presto", "Wrongwaywrongwaywrongway!", mood="surprised")
    yield from s.walk("presto", "31,11", run=True)
    s.remove("presto")
    yield from s.talk("""
        largo| ... Goodbye.
        largo| ... The switch is at the front. I did not say that.
    """)
    yield from s.walk("largo", "31,11")
    s.remove("largo")
    yield from s.talk("""
        tamsin:surprised| Did he just help us?
        tamsin| ... Come on. Let us take the thing apart before the other one finds the way back.
    """)


@B1.step("Switch off the Mute.", at="echo_hollow:24,7", on="use 24,6", base="echo_hollow", cast=["tamsin 26,7 left", "gm#4 17,10 down mon=Echowing grey", "gm#5 31,10 down mon=Nibbit grey", "gm#6 19,6 down mon=Pebblit grey"], props=["mute mute:0 24,6"], music="hush")
def b1_mute(s):
    if "b1_mute" not in s.st.played_scenes:
        s.st.played_scenes.append("b1_mute")
        yield from s.talk("""
            | The switch does not click. It hums, on one single, endless note. The longer you listen, the less you can remember any other.
            tamsin| It is no use just pressing it. It swallows everything. It is as if it wanted to be *talked out of it*.
            | You think of Alda's music box. Four notes. Four against one.
        """)
    if not (yield from mute_off(s, "24,6", 4)):
        return "stay"
    s.music(None)
    yield from s.awake()
    yield from s.talk("""
        @wait 0.6
        | ... lo! ... ello! ... HELLO!
        | From every corner of the cave it comes back, everything at once: your call, Tamsin's boots, forty years of children, and somewhere in between a very old "Mum, look!"
        tamsin:happy| ... It has kept everything.
        | The Echowing on the ceiling gives a chirp. Then it is startled by itself. Then it chirps again, louder.
        tamsin| Thirty-two.
        @wait 0.4
        tamsin| There is a plate on the machine. "Property of the *Sordine Foundation for Rest*, Port Chorus. If found, please do not speak to it."
        tamsin:sad| I know that name. A year ago somebody went there to ask a few questions. *Juniper*. She has not come back.
        ? Who is Juniper? / We will find her.
        tamsin| My partner. We shared a tent, a map and one good spoon.
        tamsin| ... I still have the spoon.
    """)
    s.rep("rangers", 30)
    yield from s.give("Echo Bell")
    yield from s.tell("*Mutes* swallow the sound of a whole region. The melody of the music box gets through to them. It is worth learning it by heart.")


# ================================================================ B2
B2 = Quest("B2", "The Night Watch", "B", "B1", reward="Twenty-two Fluffins say thank you. All at once. At half past two in the morning.",
           blurb="In Meadowsong the Wildlings on the pasture are falling silent, one more every night. And there are too many scarecrows.")


@B2.step("The Wardens of Meadowsong have asked for help. Talk to Rye in the Meadow Hall.", at="@meadowsong/meadow_hall", on="talk rye")
def b2_rye(s):
    yield from s.talk("""
        rye| You are the ones from Echo Hollow. Good. Sit down. I have made a list.
        rye| Monday: one grey Fluffin. Tuesday: three. Wednesday: eight. This morning: twenty-two.
        barley:sad| They do not come to breakfast any more. They do not even come to MY breakfast.
        rye| And something else. On Sunday we had two scarecrows. This morning I counted *five*.
        barley:surprised| They are having babies?!
        rye| Scarecrows do not have babies, Barley.
    """)
    if s.has("A2_done"):
        yield from s.talk("""
            barley| Is it that thief again?
            rye| I tickled all of them. Nobody sneezed.
        """)
    i = yield from s.ask("rye", "There is a humming at night. I can hear it when Barley is not snoring. It comes from the *pasture*. Tamsin is already lying in wait. Go there after dark.", ["Wait here until nightfall", "I will go later"], 1)
    if i == 0:
        yield from s.time_to(21.5, "Barley tells jokes until it gets dark. Rye laughs at one that he told on Friday.")


FLOCK = ["gm#1 6,27 left mon=Fluffin grey sleep", "gm#2 9,28 left mon=Fluffin grey sleep", "gm#3 7,29 left mon=Fluffin grey sleep", "gm#4 10,26 left mon=Fluffin grey sleep", "gm#5 15,28 left mon=Fluffin sleep", "gm#6 4,25 left mon=Fluffin sleep",
         "gm#7 13,26 left mon=Budlet sleep", "gm#8 5,29 left mon=Nibbit grey sleep"]
CROWS = ["crow1 scarecrow:0 3,28", "crow2 scarecrow:0 8,28", "crow3 scarecrow:0 14,25"]


@B2.step("Meet Tamsin at night on the pasture in the south-west of Meadowsong.", at="meadowsong:9,24", on="step 9,24,2", night=True, base="meadowsong", cast=["tamsin 11,25 left"] + FLOCK, props=CROWS)
def b2_wait(s):
    yield from s.walk("player", "10,25")
    s.face("player", "tamsin")
    i = yield from s.talk("""
        tamsin| Psst. Down. ... Not like that. *Flat*. Like a pancake with ears.
        | You lie in the wet grass side by side. Above you there are more stars than anybody could need.
        tamsin| Nobody at ten. Nobody at eleven. The best part of the job.
        ? Do you like being alone? / I'm hungry.
    """)
    yield from s.talk("""
        tamsin| Alone? I have a whole forest. ... It was better with two, though. One can say "look!", and somebody looks.
    """ if i == 0 else """
        tamsin:happy| Rule three.
        | She hands you half a sandwich without taking her eyes off the pasture. It tastes of smoke and of adventure.
    """)
    yield from s.talk("""
        @wait 0.6
        @music hush
        | And then it is there: a hum, so low that you feel it rather than hear it.
        tamsin| There. That does not come from the hill. That comes from the *pasture*.
        tamsin| Three scarecrows. One of them is not made of straw all the way through. *Look at the Fluffins.* They will tell you which one it is, even if they do not say anything.
    """)


@B2.step("One of the three scarecrows on the pasture is humming. Look at the Wildlings around it: where are they grey?", at=None, on="use 3,28|8,28|14,25", base="meadowsong", cast=["tamsin 11,25 left"] + FLOCK, props=CROWS, music="hush")
def b2_crow(s):
    x = s.ow.front()[0] - 46
    if x != 8:
        yield from s.talk("""
            | Straw. More straw. A mouse. It would like to be left alone.
        """ if x == 3 else """
            | This one smells of pumpkin soup. The Fluffin next to it is snoring, pink and content. It is only a scarecrow with a very good tailor.
        """)
        return "stay"
    if "b2_crow" not in s.st.played_scenes:
        s.st.played_scenes.append("b2_crow")
        yield from s.talk("""
            | Behind the straw there is something cold. Metal. The scarecrow is wearing a *Mute* under its coat.
            tamsin:angry| In a scarecrow. Who would think of such a thing? It has such a kind face.
        """)
    if not (yield from mute_off(s, "8,28", 5, "The humming scarecrow")):
        return "stay"
    s.music(None)
    yield from s.awake()
    yield from s.talk("""
        | Twenty-two Fluffins begin to talk at the same time. It is half past two in the morning.
        tamsin:happy| That is the loudest thing I have ever heard. Do not let them stop.
        @sfx step_grass
    """)
    s.spawn("hush1", "9,20", "down")
    s.spawn("hush2", "10,20", "down")
    yield from s.walk("hush1", "9,25", run=True, wait=False)
    yield from s.walk("hush2", "10,25", run=True)
    s.face("player", "hush1")
    yield from s.talk("""
        hush1:surprised| Psst! PSST! What have you done?! It took us four nights to get them all quiet!
        hush2| We have brought the next scarecrow. It has a hat this time.
        tamsin| Put down the hat. Slowly.
        hush1:angry| They will be happier like that! That is what it says in the brochure!
    """)
    r = yield from s.battle([s.team("hush1", ["Duskit", "Gloomoth"], 0, ai=2), s.team("hush2", ["Wispur", "Hootle"], 0, ai=2)], WITH, size=(2, 2))
    if r != "win":
        return "stay"
    yield from s.talk("""
        | One of the two takes off her hood. Underneath there is a tired young woman with hair that has been slept on. Or not slept on.
        hush2:sad| May I tell you something? I have not slept for three weeks. It is so quiet at the headquarters that one can hear one's own blood.
        hush1:sad| "Rest", they said. I only wanted a bit of rest.
        tamsin| Where are these headquarters?
        hush2| Under the Foundation in Port Chorus. The *Quiet House*. There are more of them there. Grey ones. Very many.
        hush2| ... There is a Fluffin sitting on my foot. Am I allowed to stroke it?
        tamsin| You had better ask *it*.
        | The young woman asks. It takes a while. Then she strokes it for a very long time.
    """)
    s.spawn("barley", "9,20", "down")
    s.spawn("rye", "10,20", "down")
    yield from s.walk("rye", "10,24", run=True, wait=False)
    yield from s.walk("barley", "9,24", run=True)
    yield from s.talk("""
        barley:happy| They are TALKING! Rye, they are talking! That one there just insulted me! Isn't that wonderful?!
        rye| I noticed. ... Thank you, you two. I will not forget this. I never forget anything.
    """)
    yield from homestead(s)
    s.rep("rangers", 30)
    s.rep("wardens", 10)
    yield from s.give("Quiet Bell")


# ================================================================ B3
B3 = Quest("B3", "The Quiet House", "B", "B2", reward="Somewhere in Port Chorus somebody is singing out of tune in a stairwell again.",
           blurb="Under the elegant Foundation in Port Chorus lies a house in which nobody makes a sound. Somebody has to go in.")


@B3.step("Meet Tamsin at the fountain in Port Chorus.", at="chorus:31,17", on="talk tamsin", base="chorus", cast=["tamsin 31,17 down"])
def b3_plan(s):
    yield from s.talk("""
        tamsin| There you are. Put this on.
        | A grey coat, a grey hood, grey gloves. They smell of nothing. Not of nothing much. Of *nothing*.
    """)
    s.sfx("swap")
    s.costume("hush_m" if s.st.look["body"] == "kit_a" else "hush_f")
    s.ow.puff(*s.ow.player.pixel(), 8)
    yield from s.wait(0.5)
    yield from s.talk("""
        tamsin:smirk| Suits you. You look like bad weather.
        tamsin| The two from the pasture do not need them any more. One of them has adopted the Fluffin.
        tamsin| The Foundation is looking for people. You go in at the front and get yourself hired. I go in at the back and get into trouble.
        ? Why not the other way round? / I'm ready.
        tamsin| Because you have an honest face. That is no use at the back door.
        tamsin| Only one rule down there: *do not run.* Nobody runs in that house. Whoever runs gets noticed.
    """)


@B3.step("Apply for a job at the Sordine Foundation.", at="@chorus/foundation", on="enter chorus/foundation", base="chorus/foundation", cast=["coda 8,4 down"], music="hush_soft")
def b3_job(s):
    yield from s.walk("player", "8,6")
    s.ow.player.dir = "up"
    i = yield from s.talk("""
        coda| Yes?
        ? (whisper) I would like to work here. / HELLO! I'M HERE FOR THE JOB!
    """)
    if i:
        yield from s.say("coda", "... Once more. Without the capital letters.")
    i = yield from s.talk("""
        coda| Three questions. *What do you do when a Wildling sings?*
        ? I listen. / I sing along. / I say "psst".
    """)
    yield from s.say("coda", ("Listening is the first step. The second step is that one has heard enough.", "Then you will be sorry to hear that you will soon be out of practice.", "... How considerate.")[i])
    i = yield from s.talk("""
        coda| *What is the most beautiful sound in the world?*
        ? The one after the last one. / Rain. / Cake.
    """)
    yield from s.say("coda", ("... The Maestra would like you.", "Rain has no opinion. That is what is restful about it.", "Cake does not make a sound. ... I see. That was clever.")[i])
    i = yield from s.talk("""
        coda| *What are you afraid of?*
        ? That nobody answers. / Nothing. / Geese.
    """)
    yield from s.say("coda", ("... Yes. Well.", "Then you have not been paying attention.", "Reasonable.")[i])
    if i == 2:
        s.flag("geese")
    yield from s.talk("""
        coda| You are hired. Nobody else has applied.
        coda| Night shift. Four rooms, one *Mute* in each. Go round and check that all four are humming. They must not stop, not for a minute.
        coda| The stairs are behind me. And do not run.
    """)
    yield from s.give("Quiet House Key")


def no_running(s):
    """Nobody runs in the Quiet House, or in the Spire."""
    ow, p = s.ow, s.ow.player
    if ow.area.name != s.base or p.time >= 0.15:
        return None
    a = next((a for k, a in ow.people.items() if k.startswith("hush") and abs(a.x - p.x) + abs(a.y - p.y) <= 6), None)
    return _caught(s, a) if a else None


def _caught(s, a):
    ow = s.ow
    a.path = []
    a.face(ow.player.x, ow.player.y)
    a.show("!", 1.0)
    s.sfx("alert")
    n = s.st.bump("caught_running")
    yield from s.wait(0.5)
    yield from s.say(None, ["\"Psst. We do not *run* here. Where would we be running to?\"", "\"Running makes wind. Wind makes noise. Please go back to the stairs and start again. Slowly.\"", "\"You again. You have a very loud way of being quiet.\""][min(n - 1, 2)])
    yield from s.warp(s.base + (":24,41" if s.base == "quiet_house" else ":12,24"), "up")


WARD = ["gm#1 11,19 left mon=Fluffin grey sleep", "gm#2 16,21 left mon=Peeplet grey sleep", "gm#3 14,24 left mon=Lotlet grey sleep", "gm#4 33,19 left mon=Joeyjab grey sleep", "gm#5 40,23 left mon=Zapling grey sleep", "gm#6 35,24 left mon=Salamini grey sleep",
        "gm#7 10,29 left mon=Trillet grey sleep", "gm#8 16,31 left mon=Whiskit grey sleep", "gm#9 13,34 left mon=Nibbit grey sleep", "gm#10 33,29 left mon=Pengwee grey sleep", "gm#11 40,32 left mon=Budlet grey sleep", "gm#12 36,34 left mon=Pupseal grey sleep"]
GUARDS = ["hush1#a 14,22 right wander", "hush2#b 34,22 left wander", "hush1#c 24,28 down wander", "hush2#d 13,32 right wander", "hush1#e 35,32 left wander"]
MUTES = ("8,20", "38,20", "8,30", "38,30")


@B3.step("Do your rounds in the Quiet House, and switch off all four Mutes. Whatever you do: do not run!", at=lambda st: next(("quiet_house:%s,%d" % (m.split(",")[0], int(m.split(",")[1]) + 1) for m in MUTES if not st.has("mute:quiet_house:" + m)), None),
         on="use 8,20|38,20|8,30|38,30", base="quiet_house", cast=WARD + GUARDS, music="hush", watch=no_running)
def b3_rounds(s):
    st = s.st
    x, y = s.ow.front()
    k = "mute:quiet_house:%d,%d" % (x, y)
    left = [m for m in MUTES if not st.has("mute:quiet_house:" + m)]
    if st.has(k):
        yield from s.tell("This one is quiet already. Quietly quiet, not loudly quiet.")
        return "stay"
    if len(left) == 4:
        yield from s.tell("Row upon row of nests. In every nest there is a Wildling, and none of them is dreaming. You take out the music box and hold it very close to the machine.")
    if not (yield from sing(s, 7 - len(left), "Psst...", start=3)):
        return "stay"
    s.flag(k)
    s.sfx("debuff")
    yield from s.wait(0.4)
    if len(left) > 1:
        yield from s.tell(("The humming dies away. Nobody moves. But three pairs of eyes have opened, and they are following you.", "This one has gone, too. An ear twitches. Only once.",
                           "Three. Somewhere in the dark somebody takes a deep breath, as if for the first time in a year.")[4 - len(left)], "*%d of 4* Mutes are off." % (5 - len(left)))
        return "stay"
    yield from s.talk("""
        | The fourth. Now you can hear something that you had not noticed before: a fifth hum, deeper than all the others. It comes from the great hall in the *north*.
        @sfx alert
        | And footsteps. Very quick, very soft footsteps.
    """)


@B3.step("The last hum comes from the great hall in the north of the Quiet House.", at="quiet_house:23,10", on="step 23,10,3", base="quiet_house", cast=WARD + ["coda 23,9 down", "hush1#a 21,9 down", "tamsin 27,12 up"], music="hush")
def b3_coda(s):
    yield from s.walk("player", "24,12")
    s.ow.player.dir = "up"
    s.face("tamsin", "coda")
    yield from s.talk("""
        coda| Four Mutes, eleven minutes. That is the fastest round anybody has ever made. I ought to give you a rise.
    """)
    if s.has("geese"):
        yield from s.say("coda", "You are not afraid of geese at all, are you?")
    yield from s.talk("""
        tamsin:angry| I came in through the coal cellar and I am in a bad mood. Where is *Juniper*?
        coda:surprised| ... You know her.
        coda| She is not a prisoner. Nobody here is a prisoner. She came to ask questions, and then she stayed. She said that it hurts less here.
        tamsin| *What* hurts less?
        coda| You will have to ask her that yourself. She is at the volcano. ... I should not have said that. I am tired. Let us get this over with.
    """)
    r = yield from s.battle([s.team("coda", ["Duskit", "Mossnail", "Wispur"], 1, ai=3), s.team("hush1", ["Gloomoth", "Hootle"], 0, ai=2)], WITH, size=(2, 2), music="boss", backdrop="hush", coins=600)
    if r != "win":
        return "stay"
    yield from s.talk("""
        coda| ... I see. You really do mean it.
        | Coda steps aside. Behind her stands the big machine, humming, and waiting.
    """)
    yield from sing(s, 6, "The great Mute", tries=9)
    s.flag("quiet:quiet_house")
    s.music(None)
    s.ow.flash = 1.0
    s.sfx("break")
    yield from s.talk("""
        @shake 0.7
        @wait 0.8
        | Silence. But a different one. The kind in which somebody is about to say something.
        @wait 0.6
        | Then, somewhere in the dark, a Nibbit sneezes.
    """)
    for i, sp in enumerate(("Fluffin", "Zapling", "Peeplet", "Nibbit", "Joeyjab", "Lotlet")):
        c = s.critter("run%d" % i, sp, "%d,%d" % (22 + i % 4, 24 - i))
        c.ghost = True
        s.scurry("run%d" % i, "24,6")
    s.sfx("harmony")
    yield from s.awake()
    yield from s.talk("""
        | And then all at once *everything* comes. Barking, chirping, croaking, a very indignant Trillet. They run past you, over you and between your legs, up the stairs, out, into the noise.
        | Coda has put her hands over her ears. After a while she takes them away, one finger at a time.
        coda:sad| ... I had forgotten that they sound like that.
        tamsin| Then listen.
        coda| I have to write a report. ... It will be a very short report.
        | When she has gone, there is a roll of paper on the floor. She does not look like somebody who loses things.
        paper| GRAND METRONOME, final assembly. Still missing: one large resonance crystal. Source: *Rondo Mine, lower tunnels*. Urgent. - S.
        tamsin| A metronome? What does one need a crystal the size of a cow for?
        tamsin| And Juniper is at the volcano. By her own choice. ... I need some fresh air.
    """)
    s.flag("quiet_open", "coda_met")
    s.costume()
    s.rep("rangers", 40)
    yield from s.give("Calm Spray", 5)
    yield from s.give("Moon Crystal")


# ================================================================ B4
B4 = Quest("B4", "The Drill Without a Brake", "B", "B3", reward="The mountain creaks again. The miners sleep better for it.",
           blurb="The Foundation is digging for a crystal under Rondo Ridge, silently and much too deep.")


@B4.step("Meet Tamsin at the entrance to the Rondo Mine.", at="rondo:32,5", on="talk tamsin", base="rondo", cast=["tamsin 32,5 down", "miner1 34,5 left look=miner", "tolland 33,6 up"])
def b4_mine(s):
    s.actor("miner1") and setattr(s.actor("miner1"), "name", "Foreman Hobb")
    yield from s.talk("""
        miner1:angry| They have permits! With stamps! "Low-noise drilling", it says! And now one cannot hear anything down there! Not the drill, not the props, not even my own swearing!
        tolland| Mine has to creak.
        ? Has to? / Is that bad?
        tolland| When it creaks, it warns. When it is silent, it falls.
        tamsin| That was the longest speech he has given all year.
        miner1| They have hooked up *three motors* in the great hall. As long as those are running, nobody can get near the drill.
        tamsin| Then we will switch off three motors. Stay close to me. If I say "duck", do not ask "why".
    """)


MOTORS = {"a": ("25,8", "26,8"), "b": ("32,7", "33,7"), "c": ("40,8", "41,8")}


@B4.step("Switch off the three motors in the great hall in the north of the Rondo Mine.", at=lambda st: next(("mine:" + v[0].split(",")[0] + ",9" for k, v in MOTORS.items() if not st.has("mute:mine:" + v[0])), None),
         on="use " + "|".join(t for v in MOTORS.values() for t in v), base="mine", cast=["hush1#a 38,10 right if=!B4_guards", "hush2#b 42,10 left if=!B4_guards", "gm#1 23,12 left mon=Nuggit grey", "gm#2 36,13 left mon=Pebblit grey", "gm#3 29,10 left mon=Molekin grey"], music="hush")
def b4_motors(s):
    from ..scenes.echo import Timing
    x, y = s.ow.front()
    k = next(k for k, v in MOTORS.items() if "%d,%d" % (x, y) in v)
    at = MOTORS[k][0]
    if s.has("mute:mine:" + at):
        yield from s.tell("This motor is not running any more. It looks relieved.")
        return "stay"
    if k == "a":
        yield from s.tell("A heavy flywheel, faster than the eye can follow. There is an iron bar next to it. If one stuck it between the spokes at *exactly* the right moment...")
        r = yield from s.scene(Timing(s.game, "Stop the flywheel", 3, 1.0, ("Now!", "Again!", "And once more!"), "gear"))
        if r is None or r < 4:
            yield from s.tell("The bar flies out of your hands and lands somewhere in the dark. Fortunately, there are plenty of bars here.")
            return "stay"
    elif k == "b":
        yield from s.tell("This motor has a Mute built into it. It is humming against the mountain.")
        if not (yield from sing(s, 6, "The humming motor")):
            return "stay"
    else:
        yield from s.talk("""
            hush1:angry| Stop! That is a precision instrument!
            hush2| It is our turn to guard it. We drew matches.
        """)
        r = yield from s.battle([s.team("hush1", ["Coalump", "Gloomoth"], 0, ai=2), s.team("hush2", ["Stalkat", "Echowing"], 0, ai=2)], WITH, size=(2, 2), backdrop="cave")
        if r != "win":
            return "stay"
        s.flag("B4_guards")
        yield from s.say("hush2", "I knew it. I *always* draw the short one.", mood="sad")
        s.ow.refresh_people()
    s.flag(*("mute:mine:" + t for t in MOTORS[k]))
    s.sfx("break")
    s.shake(0.5)
    n = sum(s.has("mute:mine:" + v[0]) for v in MOTORS.values())
    if n < 3:
        yield from s.tell("The motor coughs and stands still. *%d of 3.*" % n)
        return "stay"
    yield from s.awake()
    yield from s.talk("""
        | The third motor stops. For a moment it is quiet. Then the mountain creaks, deep and long, like an old man sitting down.
        tamsin:happy| Thirty-three.
        @shake 1.0
        @sfx roar
        tamsin:surprised| ... And that was no mountain.
        | The noise came from the lower tunnels in the *south-east*.
    """)


@B4.step("Something is roaring in the lower tunnels, in the south-east of the mine.", at="mine:52,25", on="step 52,25,3", base="mine", cast=["presto 57,24 left", "largo 58,26 left", "big 55,27 left mon=Ferrox grey"], props=["drill machine:0 57,25"], music="boss")
def b4_ferrox(s):
    yield from s.walk("player", "52,25")
    s.ow.player.dir = "right"
    s.spawn("tamsin", "51,26", "right")
    yield from s.talk("""
        presto:surprised| ITWON'TSTOP! Largo! Where's the BRAKE?!
        largo| ... It has no brake.
        presto:angry| Who builds a drill without a BRAKE?!
        largo| ... We did. On Thursday.
        | The drill has eaten its way straight into a den. In front of it stands the largest *Ferrox* you have ever seen. There is a Mute stuck on its horn like a hat.
        tamsin| It cannot hear itself. Look at it. It is roaring, and to its own ears nothing comes out. It is scared to death.
        tamsin| We are not going to fight it. We are going to get that thing *off* it. Unfortunately, from its point of view that is the same thing. Duck!
        ? Why? / (Duck.)
        @shake 1.0
    """)
    big = Creature("Ferrox", int(s.level(3)), smart=True, rare=False)
    r = yield from s.battle([encounters.Team("", [big], wild=True)], WITH, size=(2, 1), music="boss", backdrop="cave", kind="boss", coins=0,
                            boss=dict(hp=2.0, acts=2, shield=3, calm=True, phases=[dict(at=0.55, text="The Mute on its horn gets a crack! For the first time Ferrox hears its own roar, and is startled by it.", shield=3, stat={"def": 1}),
                                                                                  dict(at=0.2, text="The Mute flies off! Far away, small voices are calling.", stat={"atk": -2})],
                                      end="Ferrox stands still. It listens."))
    if r != "win":
        return "stay"
    s.music(None)
    s.actor("big").grey = False
    s.critter("n1", "Nuggit", "50,28")
    s.critter("n2", "Nuggit", "49,29")
    yield from s.talk("""
        | Two small Nuggits come tumbling out of the dark and bump into the giant's legs. It lowers its head and hums. The whole tunnel hums with it.
        tamsin:happy| Thirty-four. Thirty-five. Thirty-six.
        presto:sad| Welosttheferroxandthedrillandthejob! But the crystal's already gone! It went off on Tuesday! To the *Spire*! For the Grand Metronome! I'm not supposed to say that!
        largo| ... You are not supposed to say any of that.
        presto| And in the west they've put up the really BIG Mutes! Round the old tree! So that spring can't... Largo, stop me!
        largo| ... Stop.
        | Presto runs. Largo picks up the brake, which has been lying on the ground the whole time, looks at it for a while, and takes it with him.
    """)
    s.remove("presto")
    s.remove("largo")
    s.spawn("tolland", "49,25", "right")
    yield from s.approach("tolland", "player")
    yield from s.talk("""
        tolland| Listen.
        | You listen. The props creak. Water is dripping somewhere. Far above somebody is swearing magnificently.
        tolland:happy| Good sound.
    """)
    yield from s.give("Iron Plate")
    yield from s.give("Gold Lump", 2)
    s.rep("rangers", 30)
    yield from s.talk("""
        tamsin| "The old tree in the west." That is *Old Cantor*. That is my forest.
        tamsin:sad| So that spring can't do *what*?
    """)
    s.flag("west_frozen")


# ================================================================ B5
B5 = Quest("B5", "The Winter That Would Not Leave", "B", "B4", reward="It is spring in Murmurwood. All of it, at once.",
           blurb="It is snowing in Murmurwood, and it does not stop. Somebody has silenced spring itself.")


@B5.step("The west lies under deep snow. Talk to Tamsin in the Ranger Lodge in Murmurwood.", at="@wild/ranger_lodge", on="talk tamsin", base="wild/ranger_lodge", cast=["tamsin 8,8 down"])
def b5_lodge(s):
    yield from s.talk("""
        tamsin| Come in. Wipe your boots. Yes, I know. In *this* season.
        tamsin| It has been snowing since the night we came back from the mine. The first flowers are under the ice. The eggs in the nests are getting cold.
        tamsin| There is somebody up there who wakes the west every year. *Vernalope*. It runs from the old tree to the lake, once, and wherever it treads, spring begins. I have seen it once. I was nine. I did not tell anybody for a year.
        ? Why not? / What did it look like?
        tamsin| It was mine. ... It looked as if a meadow had decided to have legs.
        tamsin| This year it has not run. And round Old Cantor there are three big Mutes.
        tamsin| The snow has covered every path. But the ones that have gone grey all stare towards the noise that is not there any more. *Look where they are looking.*
    """)


def _pointers(*rows):
    return ["gm#%d %s %s mon=%s grey" % (i + 1, at, d, sp) for i, (at, d, sp) in enumerate(rows)]


# all grey ones look towards the next Mute
SNOWY = _pointers(("86,41", "up", "Fawnlet"), ("84,36", "up", "Nibbit"), ("86,31", "right", "Sproutle"), ("86,25", "up", "Peeplet"), ("84,22", "left", "Budlet"), ("84,17", "left", "Hootle"), ("89,22", "right", "Squirmlet"), ("93,21", "up", "Fawnlet"), ("94,17", "up", "Mossnail"))
FOREST = (("90,31", 5), ("78,19", 6), ("98,12", 6))


@B5.step("Three big Mutes stand in the woods on the way to Old Cantor. The grey Wildlings are looking towards them.", at=None, on="use 90,31|78,19|98,12", base="world", cast=SNOWY, props=["m1 mute:0 90,31", "m2 mute:0 78,19", "m3 mute:0 98,12"], music="hush")
def b5_mutes(s):
    x, y = s.ow.front()
    at = "%d,%d" % (x, y)
    if s.has("mute:world:" + at):
        yield from s.tell("This one is silent. The snow on it is already melting.")
        return "stay"
    if not (yield from mute_off(s, at, dict(FOREST)[at], "The Mute in the snow")):
        return "stay"
    n = sum(s.has("mute:world:" + a) for a, _ in FOREST)
    for k, a in list(s.ow.people.items()):
        if k.startswith("gm#") and abs(a.x - x) + abs(a.y - y) < 14:
            yield from s.awake(k)
    if n < 3:
        yield from s.tell(("Something drips from a branch. Only one drop. But it is a drop.", "Under the snow it is gurgling. The brook is clearing its throat.")[n - 1], "*%d of 3* Mutes are off." % n)
        return "stay"
    yield from s.talk("""
        | The third Mute goes out. The whole forest holds its breath.
        @shake 0.8
        @sfx roar
        | Something big has woken up at the foot of *Old Cantor*. It does not sound like spring.
    """)


@B5.step("To Old Cantor, the giant tree in the heart of the woods!", at="world:89,22", on="step 89,22,3", base="world", cast=["vern 89,20 down mon=Vernalope grey", "juniper 93,21 left"], music="boss")
def b5_vern(s):
    ow = s.ow
    yield from s.walk("player", "89,23")
    ow.player.dir = "up"
    s.spawn("tamsin", "87,23", "up")
    yield from s.talk("""
        | It is grey from its hooves to its antlers, and the ground freezes wherever it stands. It must have been running in circles for days.
        tamsin:sad| Oh, no. No, no. What have they done to you?
        juniper| It fought back. The others gave up at once. This one did not.
        tamsin:surprised| ... I know that voice.
        @cam juniper
        tamsin| *Juniper.*
        | The woman in the grey uniform looks at her as one looks at a signpost in a foreign language.
        juniper| It will be quiet soon. Then it will not hurt any more.
        @cam off
        tamsin:angry| Juniper, it is *me*!
        juniper| ... I have to go to the mountain. There is still one that is loud.
    """)
    yield from s.walk("juniper", "97,15")
    yield from s.vanish("juniper")
    yield from s.talk("""
        | Tamsin takes a step after her. Then she looks at the Vernalope. Then she stays.
        tamsin:sad| ... First things first. It is the other way round every time, isn't it? Come on. *Wake it up.*
    """)
    sung = s.has("C2_done")
    if sung:
        yield from s.tell("You remember the *Spring Verse* from the heart of the tree. You hum it as well as you can. One of Vernalope's ears turns towards you.")
    c = Creature("Vernalope", int(s.level(2)), smart=True, rare=False)
    c.set_moves(["Mind Ripple", "Keen Leaf", "Quick Strike", "Frost Breath"])       # no spores: with two actions a round everybody would sleep for good
    r = yield from s.battle([encounters.Team("", [c], wild=True)], WITH, size=(2, 1), music="boss", backdrop="ice", kind="boss", coins=0,
                            boss=dict(hp=1.8 if sung else 2.0, acts=1 if sung else 2, shield=3, calm=True, phases=[dict(at=0.6, text="A bud opens between its antlers. It looks at it as if it had forgotten what that is.", shield=3, weather="snow"),
                                                                                       dict(at=0.25, text="The ice on its back cracks. Underneath it is green!", weather="sunny", help=0.3)],
                                      end="Vernalope stands still and takes a very deep breath."))
    if r != "win":
        return "stay"
    yield from s.talk("""
        @music off
        | For a moment nothing happens.
        | Then the snow under its hooves turns to water, and the water to grass, and the grass to flowers.
    """)
    s.flag("west_free")
    s.actor("vern").grey = False
    s.actor("vern").hop = 0.34
    ow.flash = 1.0
    s.sfx("harp")
    ow.season_check()
    ow.look_at_sky(True)
    s.music("prelude")
    yield from s.wait(1.2)
    yield from s.talk("""
        tamsin:happy| Look! ... *Look!*
        | You look. It smells of earth, all at once, and of honey. In the crown of the old tree somebody starts to sing, and then somebody else sings something quite different against it.
        | Vernalope touches your forehead with its nose. It is warm. Then it runs: through the wood, down to the lake, just once. You can see its path for a long time, because it is in bloom.
    """)
    s.scurry("vern", "81,22")
    yield from s.wait(1.2)
    yield from s.vanish("vern")
    s.st.see("Vernalope")
    s.rep("rangers", 50)
    yield from s.give("Leaf Brooch")
    yield from s.talk("""
        tamsin| Forty-one. All of them.
        tamsin:sad| I ought to be happy. I *am* happy. It is only that...
        ? We will get her back. / She did not recognise you.
        tamsin| She said she was going to the mountain. *Mount Crescendo*. And that there is one that is still loud.
        tamsin| You cannot silence a volcano. It does not get quiet. It only holds its breath.
    """)


# ================================================================ B6
B6 = Quest("B6", "Somebody I Knew", "B", "B5", reward="There is a second spoon in Tamsin's rucksack again.",
           blurb="Juniper wants to silence the volcano. One cannot win her back by winning.")

CALL = ["up", "up", "down", "right", "up", "left"]


@B6.step("Meet Tamsin at the foot of Mount Crescendo, in front of the Crescendo Depths.", at="world:251,152", on="talk tamsin", base="world", cast=["tamsin 251,152 down"], props=["fire campfire:0 252,153"])
def b6_camp(s):
    yield from s.walk("player", "251,153")
    s.face("player", "tamsin")
    yield from s.talk("""
        | A small fire between black rocks. Two cups are standing next to it. She has made tea for two, out of habit or out of hope.
        tamsin| Sit down for a minute. I have to tell you something, and I would rather do it now than in there.
        tamsin| We were a good team. Juniper heard everything. She heard a Gullip hatching two valleys away. That was her gift.
        tamsin:sad| Then came the big storm two winters ago. A whole colony on the cliffs. Four hundred nests. We were too late. I *saw* it. She *heard* it. To the last one.
        tamsin| Afterwards she said: "It won't stop, Tam. It is still so loud." And I said: "You will get used to it."
        tamsin:sad| That was the wrong sentence. I have had a year to think about what the right one would have been.
        ? And what is it? / You could not have known.
        tamsin| ... "Then let me listen with you for a while." I believe that is it.
        @wait 0.5
        tamsin| When the fog was thick, we used to whistle so as to find each other. Our own call, nobody else has it. I will teach you. Just in case I... in case my mouth is dry.
    """)
    yield from sing(s, 6, "The rangers' call", tries=9, start=3, song=CALL)
    yield from s.talk("""
        tamsin:happy| Not bad. A bit high at the end. She always used to do that, too.
        tamsin| *Remember it.* And now let us go in.
    """)


@B6.step("Look for Juniper in the Crescendo Depths. She will be where the mountain is loudest: in the great hall in the north.", at="crescendo:38,12", on="step 38,12,4", base="crescendo", cast=["juniper 39,9 up", "bolt 37,9 left mon=Boltpup grey", "gm#1 17,31 left mon=Salamini grey", "gm#2 33,43 left mon=Coalump grey", "gm#3 14,16 left mon=Magmite grey", "gm#4 48,14 left mon=Cinderwing grey"],
         props=["mute mute:0 36,7"], music="hush")
def b6_duel(s):
    yield from s.walk("player", "39,12")
    s.ow.player.dir = "up"
    s.spawn("tamsin", "37,12", "up")
    if "b6_duel" not in s.st.played_scenes:
        s.st.played_scenes.append("b6_duel")
        yield from s.talk("""
            | It is much too quiet in here. The lava moves without a sound. The rock trembles as if it wanted to cough and were not allowed to.
            tamsin| Juniper.
            juniper| You should not be here. It will be quiet in a moment.
            tamsin| That is a *volcano*, Juni. If you gag it, it will not go to sleep. It will burst.
            juniper| Everything becomes quiet in the end.
            | Next to her sits a Boltpup, grey as ash. It is looking at Tamsin. The tip of its tail moves, a finger's breadth. Then it stops.
            tamsin:sad| ... Hello, Sparks.
            juniper| Please go. Or I will have to make you.
        """)
    s.face("juniper", "player")
    r = yield from s.battle([s.team("juniper", ["Hootle", "Gullip", "Fawnlet", "Boltpup"], 2, ai=3)], WITH, size=(2, 2), music="boss", backdrop="volcano", before=[("Juniper", "juniper", "...")])
    if r != "win":
        return "stay"
    yield from s.talk("""
        juniper| Again.
        tamsin| Juni. It is over.
        juniper| *Again.* I can still hear it. I have to... it has to stop...
        tamsin:sad| We can beat her a hundred times. She will simply get up again.
        @shake 0.8
        | The rock groans without a sound. A crack runs across the floor.
        tamsin| My mouth is dry. ... {player}. *You* do it. Please. The call.
    """)


@B6.step("Whistle the rangers' call for Juniper. There is no second chance to listen to it.", at="crescendo:39,10", on="talk juniper", base="crescendo", cast=["juniper 39,9 down", "bolt 37,9 left mon=Boltpup grey", "tamsin 37,12 up"], props=["mute mute:0 36,7"], music="hush")
def b6_call(s):
    from ..scenes.echo import Echo
    i = yield from s.tell("Juniper is standing with her back to the wall. She is looking past you, at something that only she can hear.", choices=["Shout at her", "Tell her that it is not her fault", "Whistle the rangers' call"])
    if i == 0:
        yield from s.talk("""
            | She flinches and puts her hands over her ears. That was the wrong way round.
        """)
        return "stay"
    if i == 1:
        yield from s.talk("""
            juniper| That is what everybody says.
            | It is true, and it does not help. She needs something else first.
        """)
        return "stay"
    r = yield from s.scene(Echo(s.game, "The rangers' call", "box", CALL, len(CALL), 1, len(CALL)))
    if (r or 0) < len(CALL):
        yield from s.talk("""
            | One note is wrong. But Juniper has raised her head.
            tamsin| Again. From the beginning. *Up, up, down, right, up, left.* I have time. I have had a whole year.
        """)
        return "stay"
    s.music(None)
    yield from s.talk("""
        @wait 0.8
        | The last note hangs in the hot air. A bit too high at the end.
        @wait 0.6
        | The tip of a tail moves. Then the whole tail. Then the whole Boltpup.
    """)
    yield from s.awake("bolt")
    s.scurry("bolt", "38,10")
    yield from s.talk("""
        juniper:surprised| ... Sparks?
        juniper| That is... that is *ours*. The end was too high. I always did the end too high.
        tamsin| Yes.
        juniper:sad| Tam. It is so loud.
        | Tamsin does not say that she will get used to it. She sits down on the floor next to her, shoulder to shoulder.
        tamsin| I know. Then let me listen with you for a while.
        @wait 1.0
        | They sit there for a long time. The Boltpup lies across both their feet. Nobody says anything, and it is not quiet at all.
        @shake 1.4
        @sfx rain
        juniper:surprised| The mountain! I have put a Mute on the *mountain*! Quick, before it bursts!
    """)


@B6.step("Switch off the Mute before the volcano bursts!", at="crescendo:36,8", on="use 36,7", base="crescendo", cast=["juniper 39,9 left", "bolt 38,10 left mon=Boltpup", "tamsin 38,8 left"], props=["mute mute:0 36,7"], music="boss")
def b6_mute(s):
    ow = s.ow
    s.shake(1.0)
    if not (yield from mute_off(s, "36,7", 7, "The Mute of the mountain")):
        return "stay"
    yield from s.talk("""
        | It is silent for one heartbeat.
        @shake 2.0
        @sfx roar
        | Then the mountain clears its throat.
        tamsin| RUN!
    """)
    yield from s.warp("world:250,155", "down", "white")
    s.spawn("tamsin", "world:249,155", "up")
    s.spawn("juniper", "world:251,155", "up", "juniper_r")
    s.critter("bolt", "Boltpup", "world:252,155")
    ow.player.dir = "up"
    for i in range(3):
        s.shake(0.6)
        s.sfx("thunder")
        ow.living.firework()
        yield from s.wait(0.7)
    yield from s.talk("""
        | High above you Mount Crescendo spits a fountain of gold into the sky. Nothing comes down but a little warm ash. It sounds like somebody who has been holding back a laugh for far too long.
        juniper:happy| ... Listen to it. It is so *relieved*.
        tamsin| You are crying.
        juniper| So are you.
        tamsin| That is the ash.
        @wait 0.6
        juniper| {player}, isn't it? You whistle like a kettle. Thank you.
        juniper:sad| I have to tell you something. The Maestra... *Sordina*. She is not cruel. She found me when I could not bear it any longer. She said: "It is all right. I cannot bear it, either."
        juniper| She sits at the top of the Spire, in the far south-east. And she has a Wildling with her. *Nullaby*. It has no song. Not a grey one. It never had one. When it comes close, you forget your own.
        juniper| When the Grand Metronome is finished, it is going to set the beat for the whole land. And the beat is: *nothing*.
    """)
    s.rep("rangers", 60)
    yield from s.give("Ember Heart")
    yield from s.talk("""
        juniper| I will come home with you, Tam. But first I am going to sleep. Somewhere where somebody is snoring.
        tamsin:happy| Birk snores.
        juniper| *Perfect.*
    """)


# ================================================================ B7
B7 = Quest("B7", "The Spire of Rests", "B", "B6", reward="Presto and Largo are looking for a new job. With soup.",
           blurb="The violet spire in the south-east has no handle on its gate. And two people with suitcases are sitting in front of it.")


@B7.step("Go to the Spire of Rests at Cinder Cape, in the far south-east.", at="@wild/spire", on="step 252,194,4", base="world", cast=["presto 251,193 down", "largo 253,193 down"], props=["case crates:0 250,193"])
def b7_gate(s):
    yield from s.walk("player", "252,194")
    s.ow.player.dir = "up"
    s.spawn("tamsin", "255,194", "left")
    yield from s.talk("""
        presto:surprised| Oh! It's YOU! Don't hit us! We don't work here any more! Since twelve minutes ago!
        largo| ... Eleven.
        presto:happy| We've handed in our notice! In writing! Fourteen pages! I wrote it in four minutes!
        largo| ... I signed it.
        tamsin| Just like that?
        largo| ... In the hollow I looked at an Echowing. It looked back. ... I have been thinking about it since then.
        presto| That was MONTHS ago!
        largo| ... I am a slow thinker.
        presto:sad| And I was in the mine and couldn't hear myself talk, and that was the worst thing that has EVER happened to me!
        ? How do we get in? / Come with us!
        presto| No way! I mean: no handle! The gate only opens for people who can be *completely quiet*! In front of it! For a whole breath! I've never got in! Not ONCE! Largo always had to let me in!
        largo| ... One has to stand in front of it. And not do anything.
        largo| ... It is very nice, actually.
    """)


@B7.step("Stand in front of the gate of the Spire and keep perfectly still.", at="world:252,193", on="still 252,193,2", base="world", cast=["presto 251,193 down", "largo 253,193 down"], props=["case crates:0 250,193"])
def b7_still(s):
    s.flag("spire_open")
    s.sfx("shield")
    yield from s.talk("""
        | You stand. You breathe. You hear the sea, and then the wind, and then your own heart, and after that nothing.
        @shake 0.5
        | The gate swings open.
        presto| How did you DO that?!
        largo| ... You have to be quiet to hear the answer, Presto.
    """)


@B7.step("Climb up through the Spire. The agents have barricaded the lower hall.", at="spire_a:24,18", on="step 24,18,4", base="spire_a", cast=["hush1 22,15 down", "hush2 26,15 down", "hush1#c 24,14 down"], music="hush")
def b7_hall(s):
    yield from s.walk("player", "24,17")
    s.ow.player.dir = "up"
    s.spawn("tamsin", "25,18", "up")
    s.spawn("juniper", "23,18", "up", "juniper_r")
    yield from s.talk("""
        juniper| I thought you could do with somebody who knows where the light switches are.
        tamsin:surprised| You were supposed to be sleeping!
        juniper:smirk| I did. Birk was wonderful. Like a sawmill.
        hush1:surprised| That's Juniper! She was the quietest of us all!
        juniper| I was. Do you know what I miss least? The quiet. ... Let us through.
        hush2| We can't. If the Metronome does not start, then it was all for nothing. All that quiet.
    """)
    r = yield from s.battle([s.team("hush1", ["Gloomoth", "Dillo", "Echowing"], 0, ai=3), s.team("hush2", ["Wispur", "Mossnail", "Hootle"], 0, ai=3)], ["juniper"], size=(2, 2), music="boss", backdrop="hush")
    if r != "win":
        return "stay"
    yield from s.talk("""
        hush1:sad| ... My little sister plays the trumpet. Awfully. I came here because of her.
        hush1| I believe I will go home and listen to her play. Awfully.
        juniper| Go. All of you. Down here there are only two Mutes left, and those I will see to myself. With a *spade*.
        juniper| Go on up, you two. Upstairs there are guards on their rounds. You know the rule: *do not run*.
    """)


@B7.step("Cross the middle floor without running, and find the stairs in the north-west. Somebody is waiting there.", at="spire_b:13,11", on="step 13,11,2", base="spire_b", cast=["coda 12,10 down", "hush1#a 24,24 right wander", "hush2#b 33,21 left wander", "hush1#c 35,17 down wander", "hush2#d 27,10 left wander"], music="hush", watch=no_running)
def b7_coda(s):
    yield from s.walk("player", "13,12")
    s.face("player", "coda")
    s.face("coda", "player")
    s.spawn("tamsin", "14,13", "up")
    i = yield from s.talk("""
        coda| You did not run. ... Thank you. It is the last tidy place in the world.
        coda| I cannot let you pass. She took me in when I was fourteen. Our house was next to the shipyard. I had not slept for two years. She put a cushion under my head and closed the door, and it was *quiet*. Do you understand that?
        ? Yes. / But that was one door. Not a whole land.
    """)
    yield from s.say("coda", "Then you know what you are asking of me." if i == 0 else "... No. It was only one door.", mood="sad")
    r = yield from s.battle([s.team("coda", ["Hootle", "Mossnail", "Wispur", "Noctifox"], 2, ai=3, crescendo=True)], WITH, size=(2, 2), music="boss", backdrop="hush", before=[("Coda", "coda", "One last time. Then it is over, one way or another.")])
    if r != "win":
        return "stay"
    yield from s.talk("""
        coda| ... In the Quiet House, when they all ran past me. There was a Trillet. It was so angry. It shouted at me for a full minute.
        coda:sad| Nobody has been angry with me for eleven years. Nobody has been *anything* with me.
        coda| The Maestra has not slept since the crystal arrived. She talks to somebody who is not there. She calls him *Ori*.
        | Coda steps aside. She is still holding her handkerchief folded perfectly into a square.
        coda| Please be gentle with her. I know that this is a strange thing to ask.
    """)
    s.flag("knows_sordina", "ori_name")
    yield from s.give("Dawn Bell", 2)
    yield from s.give("Royal Honey", 2)


# ================================================================ B8
B8 = Quest("B8", "Maestra", "B", "B7", reward="The land is loud again. Gloriously, untidily loud.",
           blurb="At the top of the Spire the Grand Metronome is waiting for its first beat. And next to it sits a Wildling without a song.")


@B8.step("Face Maestra Sordina at the top of the Spire.", at="spire_c:24,14", on="step 24,14,4", base="spire_c", cast=["sordina 24,11 up", "null 27,11 left mon=Nullaby"], music="hush")
def b8_sordina(s):
    st, ow = s.st, s.ow
    s.actor("null").busy = True
    s.actor("sordina").name = "Maestra Sordina"
    yield from s.walk("player", "24,14")
    ow.player.dir = "up"
    s.spawn("tamsin", "22,14", "up")
    s.spawn("juniper", "26,14", "up", "juniper_r")
    if "b8" not in st.played_scenes:
        st.played_scenes.append("b8")
        yield from s.talk("""
            | The room under the roof is as round as a bell. The *Grand Metronome* fills half of it. Its arm is as long as a ship's mast, and it is standing still. Still.
            sordina| Please close the door. There is a draught. One can hear it.
            sordina| So you are the ones who are going around waking everybody up.
            tamsin:angry| And you are the one who put spring in chains.
            sordina| Yes. I am sorry about that. It would have been over soon.
        """)
        if st.has("knows_sordina", "A8_done"):
            yield from s.talk("""
                | You tell her what you heard in the First Vault. About the cellar, about Ottilie, about Lyrawyn in chains.
                sordina:sad| ... I know what was in the cellar. I put it there.
            """)
        yield from s.talk("""
            sordina| Twenty years ago I wanted to conduct the Song. All of it. Every blade of grass. I was twenty-six, and I thought that beauty was a question of *discipline*.
            sordina:sad| Then the Song broke. You were not there. You do not know what that sounds like. A whole land, screaming. And in the middle of it one small voice that was calling *my* name. And then the storm was louder.
            sordina| I have heard that every night since then. Do you know what I thought? If nothing sounds, then nothing can stop sounding.
            ? What was his name? / That's why it all has to be silent?
        """)
        yield from s.talk("""
            sordina:sad| ... He was seven. He had a wooden whistle that he could not play.
            sordina| *Nullaby* understands me. It has never had a song. It never had to lose one. Come here, little one.
            | A small Wildling presses against her coat. Where it is standing, one cannot even hear the wind.
            sordina| The Metronome is finished. One beat, and it will be quiet. For everybody. For ever. ... Please let me.
            ? No. / I'm sorry.
            sordina| Then I shall conduct one last time.
        """)
    r = yield from s.battle([s.team("sordina", ["Hootle", "Hissling", "Chimlet", "Duskit", "Auralis"], 2, ai=3, crescendo=True, talks={"last": "This is the last movement. Then it will be quiet."})], WITH, size=(2, 2), music="boss", backdrop="hush",
                            before=[("Maestra Sordina", "sordina", "Quietly, please. From the beginning.")], coins=2000)
    if r != "win":
        return "stay"
    st.heal_party()
    yield from s.talk("""
        sordina:surprised| ... No. No, no, no. It has to... I am so *close*...
        @sfx clock
        @shake 1.2
        | She throws herself against the arm of the Metronome. It swings. *Once.*
        @dark 0.55
        @wait 0.8
        | All at once you cannot hear your own breath any more.
    """)


@B8.step("The Metronome is swinging. Nullaby is standing under it, and its silence is growing.", on="auto", near="spire_c", at="spire_c:24,14", base="spire_c", cast=["sordina 22,11 right", "null 25,12 down mon=Nullaby", "tamsin 22,14 up", "juniper 27,14 up look=juniper_r"], music="boss")
def b8_null(s):
    st, ow = s.st, s.ow
    if ow.area.name != "spire_c":
        return "stay"
    ow.dark_goal = 0.45
    yield from s.walk("player", "24,14")
    ow.player.dir = "up"
    c = Creature("Nullaby", int(s.level(3)), smart=True, rare=False)
    r = yield from s.battle([encounters.Team("", [c], wild=True)], WITH, size=(2, 1), music="boss", backdrop="hush", kind="boss", coins=0,
                            boss=dict(hp=1.25, acts=2, shield=3, calm=True, phases=[dict(at=0.66, text="The silence grows. You can see Tamsin shouting, but you cannot hear her.", shield=3, stat={"mag": 1}),
                                                                                  dict(at=0.33, text="Nullaby is trembling. It is not angry. It is *frightened*. It has no idea how to stop.", stat={"mag": -1, "def": -1}, help=0.4)],
                                      end="Nullaby sits down. It cannot go on."))
    if r != "win":
        i = yield from s.tell("The silence is too big. But it is not going anywhere.", choices=["Try again now", "Get ready first"])
        if i == 0:
            return "stay"
        yield from s.warp("spire_b:13,11", "down")
        return "stay"
    s.music("hush_soft")
    ow.dark_goal = 0.35
    yield from s.talk("""
        | It is over, and nothing is over. The arm of the Metronome keeps swinging. The small Wildling sits underneath with its eyes shut and makes everything silent, because that is the only thing it can do.
        tamsin| (You can see her lips move: What now?)
    """)
    wrong = 0
    while True:
        i = yield from s.tell("What do you do?", choices=["Play the music box for it", "Smash the Metronome", "Sit down next to it and wait"])
        if i == 2:
            break
        wrong += 1
        yield from s.tell("The four notes disappear before they have even begun. Nullaby pulls its head in. Everybody has always wanted something *from* it." if i == 0
                          else "The iron is cold and as thick as a tree. The little one winces with every blow. That is not the way.")
    s.pose("player", "sit", 9)
    yield from s.walk("player", "24,13")
    s.face("null", "player")
    yield from s.talk("""
        | You sit down on the floor. You do not play anything. You do not say anything. You do not want anything.
        @wait 1.4
        | After a while it opens one eye.
        @wait 1.4
        | It has never happened before that somebody simply *listened* to it. Most people do not notice that there is something to hear.
        @wait 1.2
        | And there is something. Very small. Between two beats, where nobody ever looks.
        @wait 1.0
        @sfx note_up
        | ...
        @wait 0.8
        | *One note.* It is a bit crooked. Nullaby is more frightened by it than anybody else in the room.
    """)
    s.actor("null").hop = 0.34
    s.flag("quiet:spire_c", "quiet:spire_b", "quiet:spire_a")
    s.sfx("break")
    ow.flash = 1.0
    ow.dark_goal = 0.0
    s.music(None)
    s.shake(1.4)
    yield from s.talk("""
        @wait 0.6
        | With a sigh the Metronome comes to a stop. A crack runs through the great crystal, then a thousand, and then it is only glitter.
        sordina:surprised| It... that was... it has *sung*. Eleven years. Not a sound in eleven years. I thought it could not...
        sordina:sad| I never asked. I thought we had understood each other.
        | Nullaby looks from one to the other. Then it jumps onto the window sill, looks back once more, and is gone, out over the sea to the *south-west*.
    """)
    a = s.actor("null")
    s.ow.puff(*a.pixel(), 14)
    s.remove("null")
    yield from s.talk("""
        juniper| Let it go. It has just heard itself for the first time. One needs a moment for that.
        sordina:sad| It is so quiet. ... That is what I wanted. Why can I not bear it?
        | Nobody answers. Then Juniper sits down next to her on the cold floor.
        juniper| It's all right. I couldn't bear it, either.
        @wait 0.8
        tamsin| We will take her with us. To the lodge. There is a bed under the window. In the mornings it is *terribly* loud there.
    """)
    if st.has("C5_done"):
        yield from s.talk("""
            sordina| He had a lullaby. I made it up for him. Nobody else in the world knows it.
            | You think of the Underhall, of a song in the stone, and of a young man who has always known it. ... *Ori*. Orrin.
            ? (Tell her.) / (He should hear it first.)
        """)
        s.flag("sibling_hint")
    st.set("B8_done")
    s.rep("rangers", 100)
    yield from s.give("Shining Star", 2)
    yield from s.give("Aria Orb")
    st.trophies.append("metronome")
    yield from s.talk("""
        tamsin:happy| Do you hear that?
        | You go to the window. Far below, all over the land, somebody seems to have turned a great key. Barking. Croaking. Bells. A trumpet, awfully.
        tamsin| I am not going to count them. Not today.
    """)
