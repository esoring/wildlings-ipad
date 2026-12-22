"""Stolen Time: the race against Rubato for the eight Chimes."""
import random

from .. import clock, encounters
from ..creature import Creature
from . import Quest
from .common import ally, apart, appears, crowd, glides, homestead, round_over, rubato, together, warden

# ================================================================ A1
A1 = Quest("A1", "The Calling Card", "A", "prologue_done", reward="The Glider: fly to every town you know. Open the map and choose one.",
           blurb="A thief has politely announced a burglary. The Tide Warden of Ariamere ought to know about it.")


@A1.step("Show the calling card to Maren, the Tide Warden, in the Tide Hall of Ariamere.", at="@ariamere/tide_hall", on="talk maren", base="ariamere/tide_hall")
def a1_card(s):
    if "a1_card" not in s.st.played_scenes:
        s.st.played_scenes.append("a1_card")
        yield from s.talk("""
            maren| You have been standing by the door for a while. That is good. Most people start talking before they have looked.
            | You hand her the card.
            paper| To the Tide Warden of Ariamere. When the lake counts three stars, I shall borrow your Chime. Kindly do not wait up. - Rubato
            maren| Hm. Nice handwriting. A little windswept.
            maren:smirk| And you want to protect the *Tide Chime*? Or win it for yourself?
            ? Both, actually. / Whichever comes first.
        """)
        yield from s.talk("""
            maren:happy| An honest answer. Then the honest way: a duel. Whoever beats me may carry the Chime. That is the rule, and it is older than I am.
        """)
    i = yield from s.ask("maren", "Water does not hurry. Are you ready?", ["Ready!", "Not yet"], 1)
    if i:
        yield from s.say("maren", "Then practise. The lake is not going anywhere.")
        return "stay"
    ok = yield from warden(s, "maren", ["Ottide", "Padshell", "Lotlet", "Starlet"], 2, 2, "Do not fight against the water. Nobody ever has, not successfully.")
    if not ok:
        return "stay"
    yield from s.talk("""
        maren:happy| Good. You let me come, and then you were already somewhere else. That was almost water.
        maren| By rights the Chime is yours now. But if I hand it to you today, our thief will simply come to *you* tonight.
        maren:smirk| So it stays here on its stand until midnight. As bait. I fish, you see. With patience, and with bait.
    """)
    i = yield from s.ask("maren", "Come back when it is dark. Or would you like to wait here? I have tea. It tastes of lake.", ["Wait until nightfall", "I will come back later"], 1)
    if i == 0:
        yield from s.time_to(21.5, "The windows of the hall turn blue, then black. The tea does taste of lake.")


@A1.step("Come back to the Tide Hall after dark and guard the Chime.", at="@ariamere/tide_hall", on="enter ariamere/tide_hall", night=True, base="ariamere/tide_hall", cast=["maren 8,6 down"],
         props=["stand pedestal:0 10,5", "bait chime:ariamere 10,5 free"])
def a1_night(s):
    ow = s.ow
    yield from s.wait(0.3)
    yield from s.walk("player", "10,8")
    s.ow.player.dir = "up"
    yield from apart(s, "Ooh, a stakeout! I will watch from, um, outside! Somebody has to draw the lake by moonlight. It is important. For the map. Good luck!", "9,13")
    yield from s.talk("""
        maren| Every lantern on the quay is burning. There are forty-four. In the water they look like stars. Forty-four stars, not three.
        maren| So he will have to wait a long time, our Rubato.
        @wait 0.6
        @sfx poof
        | One of the lanterns outside goes out. Then the next one. Then one after another, along the whole shore.
        @dark 0.45
        maren:surprised| ... Three. There are three left.
        @music off
        @wait 0.4
        | From somewhere above comes a whistle: three notes, going up.
        @sfx note_up
        @dark 0.9
        @sfx break
        @wait 0.5
    """)
    s.unprop("bait")
    yield from appears(s, "11,6", "left")
    ow.dark_goal = 0.35
    yield from s.talk("""
        rubato:happy| The lake counts *three stars*! I love it when a sentence works out!
        maren| Forty-one lanterns. In one minute. I am almost impressed.
        rubato| Forty-one lanterns, one Magpix and a very long stick. Never let them tell you that art is easy.
        rubato:smirk| Oh, look who is here! The little sailor! I hoped you would come. It is so sad to win on one's own.
        rubato| You have beaten Maren. So this belongs to you. I have it in my hand. There is a tiny contradiction in that. Come and solve it!
    """)
    yield from s.walk("rubato", "10,13", run=True)
    s.sfx("door")
    s.remove("rubato")
    s.emote("maren", "!")
    yield from s.say("maren", "After him! Along the quay! I will light the lanterns again. I would rather run in water, anyway.", mood="angry")


def _quip(s, txt):
    s.hop("rubato")
    yield from s.wait(0.3)
    yield from s.talk(txt)


@A1.step("After Rubato! Along the quay to the west!", at="ariamere:26,10", on="step 26,10,3", base="ariamere", cast=["rubato 26,10 right run"], music="rubato")
def a1_chase1(s):
    yield from _quip(s, """
        rubato:happy| You came out by the door! How sporting. I always forget that there are doors.
        rubato| You run like somebody who still thinks about their feet. Do not think! Left, right, that is the whole secret!
    """)


@A1.step("Rubato runs on along the quay, to the west!", at="ariamere:15,9", on="step 15,9,3", base="ariamere", cast=["rubato 15,9 right run"], music="rubato")
def a1_chase2(s):
    yield from _quip(s, """
        rubato:surprised| Still there? And not even out of breath? What do they feed you?
        rubato:smirk| Magpix! The marbles, please!
        @sfx coins
        @shake 0.5
        | Forty glass marbles roll across the quay. You dance. You did not know that you could dance.
        rubato:happy| Lovely! The bit in the middle was really lovely! See you at the pier!
    """)


@A1.step("Rubato is standing at the end of the old pier in the north-west. There is only water behind.", at="ariamere:4,7", on="step 4,7,2", base="ariamere", cast=["rubato 4,5 down run"], music="rubato")
def a1_pier(s):
    s.music("rubato")
    yield from s.walk("player", "4,7")
    s.ow.player.dir = "up"
    yield from s.talk("""
        rubato| The end of the pier. Water in front of me, you behind me. A lesser thief would be nervous now.
        rubato:smirk| Here is my offer. One duel, no tricks, by the light of three lanterns. If you win, the Chime is yours, for good. If I win, it travels with me for a while. It has never been anywhere.
        ? A deal! / I never trust a mask.
    """)
    yield from s.talk("""
        rubato:happy| Very wise. But I have never broken a wager. Everything else, yes. Vases. Records. Once a cathedral window. But never a wager.
    """)
    r = yield from s.battle([rubato(s, 2)], ally(s), must=False, backdrop="coast", coins=0)
    s.music("rubato")
    if r == "win":
        yield from s.say("rubato", "Fair and square and very, very quickly. Here. Catch!", mood="surprised")
    else:
        yield from s.say("rubato", "Ha! That was close! My heart is dancing! You were so near that I could hear you thinking.", mood="happy")
    yield from round_over(s, r == "win", "ariamere")
    yield from s.talk("""
        rubato| The eight Chimes belong together. You collect them the honest way. I collect them the *beautiful* way. Let us see who gets further.
        rubato:happy| I will send you a card. I always send a card. One has manners, after all.
        | Rubato takes a run-up, straight towards the water.
    """)
    yield from s.walk("rubato", "4,4", run=True)
    s.hop("rubato")
    yield from s.wait(0.2)
    yield from s.poof("rubato")
    s.music(None)
    yield from s.talk("""
        | There is no splash. Far out, something dark sails over the three stars in the lake.
        | A second glider is leaning against the railing, neatly folded. There is a note on it.
        paper| My spare wing. I would hate it if you were always late. Please do not sit on it. - R.
    """)
    if not s.st.count("Glider"):
        yield from s.give("Glider")
    s.spawn("maren", "4,12", "up")
    yield from s.approach("maren", "player", run=True)
    yield from s.talk("""
        maren| Gone? Of course gone. I saw him fly. He waved to me. I believe I waved back.
        maren| May I see the card again? ... Look at the back. That is no ordinary paper. This was once a *map*. You can still see a bit of coast.
    """)
    s.clue("card")
    if s.st.chimes and "ariamere" not in s.st.memory.get("stolen", ()):
        yield from s.say("maren", "Take good care of the Tide Chime. It rings when somebody tells the truth. Or when the lake is in a good mood. I have never found out which.", mood="happy")
    else:
        yield from s.say("maren", "You will get it back. Water always comes back. And so, I fear, does he.")
    yield from together(s, """
        pip:happy| There you are! There you ARE! What did I miss? Was he here? Did he say anything about me? I mean: about anybody?
        | Pip's shoes are soaking wet.
        pip:surprised| That? That is dew! There is a lot of dew here! By the lake! At night!
    """)
    yield from s.tell("With the *Glider* you can fly to any town you have already visited. Open the map under the open sky and choose a town.")


# ================================================================ A2
A2 = Quest("A2", "One Twin Too Many", "A", "A1", reward="The Wardens of Meadowsong will not forget that. Rye never forgets anything.",
           blurb="The two Wardens of Meadowsong look exactly alike. Rubato must have found that very inspiring.")


@A2.step("A new card has come. Visit Barley and Rye in the Meadow Hall of Meadowsong.", at="@meadowsong/meadow_hall", on="talk barley", base="meadowsong/meadow_hall")
def a2_twins(s):
    st = s.st
    if "a2" not in st.played_scenes:
        st.played_scenes.append("a2")
        yield from s.talk("""
            barley:happy| {player}! We have been expecting you! There was a card between the breakfast rolls. Rye has read it. I have eaten the rolls.
            rye| Listen.
            paper| Dear Wardens! There are two of you, but only one Chime. I cannot bear such injustice. I shall take it off your hands today. - Rubato
            rye| We have looked everywhere. Nobody here. Only us two.
            barley| And I am sure that I am me. I have checked.
            rye| Rules are rules. Nobody gets the *Meadow Chime* without a duel. Not him. Not you.
        """)
    i = yield from s.ask("barley", "We always fight as a pair. We tried it separately once. We kept asking each other what to do. Ready?", ["Ready!", "Not yet"], 1)
    if i:
        return "stay"
    r = yield from s.battle([s.team("barley", ["Fluffin", "Whiskit", "Sproutle"][:2 + bool(ally(s))], 1, ai=3, crescendo=True), s.team("rye", ["Budlet", "Fawnlet", "Nibbit"][:2 + bool(ally(s))], 1, ai=3, crescendo=True)],
                            ally(s), size=(2, 2), music="boss", before=[("Barley", "barley", "I distract them!"), ("Rye", "rye", "You always say that out loud.")])
    if r != "win":
        return "stay"
    s.rep("wardens", 20)
    yield from s.talk("""
        barley:surprised| They got us! Both of us! At the same time!
        rye:happy| Well fought. You two listen to each other. I will fetch the Chime. It is in a place that Barley does not know about.
        barley| In the flour tin?
        rye:surprised| ... It is in a *new* place that Barley does not know about.
    """)
    yield from apart(s, "Hay. Hay! I am allergic to hay! And to twins! I will wait outside and sharpen my pencils!", "9,12")
    yield from s.walk("rye", "4,9")
    s.remove("rye")
    s.sfx("door")
    yield from s.wait(0.7)
    s.spawn("rye", "3,9", "right", name="Left Rye")
    s.spawn("rye2", "16,9", "left", "rye", "Right Rye")
    yield from s.walk("rye", "6,9", wait=False)
    yield from s.walk("rye2", "13,9")
    s.sfx("alert")
    yield from s.talk("""
        rye| Here it is!
        rye2| Here it is!
        barley| Ah, there you are, R... One. Two. One, two. Hm.
        barley:surprised| {player}. I have one sibling too many.
        rye:angry| That one is false!
        rye2:angry| That one is false! ... I said it first!
        barley| Each of them has a Chime in their hand. One of them has a real one. Ask them something! I would do it, but I never listen.
    """)
    real, fake = random.sample(["rye", "rye2"], 2)
    asked = set()
    while True:
        ch = ["Which of you two is older?", "What is wrong with Barley's jokes?", "Please write your name in the dust.", "Show me your hands."]
        i = yield from s.tell("Two Ryes look at you. Neither of them blinks.", choices=ch + (["I know who it is!"] if asked else []))
        if i == 4:
            break
        asked.add(i)
        for who in ("rye", "rye2"):
            t = who == real
            if i == 0:
                yield from s.say(who, "I am. By eleven minutes." if t else "I am, naturally. By ten minutes.")
            elif i == 1:
                yield from s.say(who, "Nothing. They take about two days." if t else "Nothing at all! They are brilliant! All of them!")
            elif i == 2:
                yield from s.tell("%s kneels down and writes *Rye*. %s" % ("Left Rye" if who == "rye" else "Right Rye", "With the right hand, slowly, the way one signs for a sack of flour." if t else "With the left hand. The letters lean as if there were a strong wind."))
            else:
                yield from s.say(who, "There. Earth under every single nail. It is called work." if t else "They are... in gloves. White ones. For the harvest. One takes care of oneself.")
        if i == 1:
            yield from s.say("barley", "I like *%s*!" % ("Right Rye" if fake == "rye2" else "Left Rye"), mood="happy")
        elif i == 2:
            s.clue("left")
    i = yield from s.tell("Who is the false Rye?", choices=["The one on the left", "The one on the right"])
    hit = (i == 0) == (fake == "rye")
    if hit:
        yield from s.say(real, "Finally. I was beginning to doubt it myself.", mood="happy")
        yield from s.say(fake, "Was it the gloves? It is always the gloves. My hands get cold so easily!", mood="smirk")
    else:
        yield from s.say(real, "I am Rye. I have been Rye for thirty-one years. I am *very* disappointed.", mood="angry")
        yield from s.say(fake, "How embarrassing. For you, I mean. For me it was wonderful.", mood="smirk")
    at = "6,9" if fake == "rye" else "13,9"
    s.remove(fake)
    yield from appears(s, at, "down")
    if hit:
        yield from s.talk("""
            rubato:happy| *Rubato*, at your service! Eleven minutes! Who tells people such a thing! Ten would have been such a nice round number!
            rubato:surprised| I had a whole second costume ready, and now I have to leave without it. Bravo. Really. Bravo!
        """)
        st.memory["a2"] = 1
        yield from s.give("Blue Rose")
    else:
        yield from s.talk("""
            rubato:happy| *Rubato*, at your service! Do not be sad, Rye. You were a very convincing Rye. I was only a little better.
        """)
    yield from s.talk("""
        rubato:smirk| The Chime comes along with me. The fields are large, my friends, and I look *excellent* in straw!
    """)
    yield from s.walk("rubato", "9,12", run=True)
    s.sfx("door")
    s.remove("rubato")
    yield from s.talk("""
        barley:surprised| Into the fields! There is nothing there but wheat and our two scarecrows. One for each of us!
        barley| Rye, you look in the pigsty. I will look in the kitchen. He could be in the kitchen. Behind the cake.
    """)


@A2.step("Rubato is hiding in the fields south-east of the Meadow Hall. The twins have two scarecrows. Count them.", at="meadowsong:27,19", on="use 36,19", base="meadowsong", props=["crow scarecrow:0 36,19"])
def a2_crow(s):
    ow = s.ow
    i = yield from s.talk("""
        | A scarecrow with a pumpkin on its head. It is wearing a remarkably well-cut coat.
        ? Tickle it / Say: "What a lovely coat!"
    """)
    yield from s.talk("""
        | The scarecrow does not say a word. You can see that it finds this difficult.
        @wait 0.5
        | Then it sneezes.
    """ if i == 0 else """
        | The scarecrow does not say a word. But it stands up a little straighter.
        @wait 0.5
        | "It is from Port Chorus", whispers the scarecrow. Then it sneezes.
    """)
    s.unprop("crow")
    ow.occupied()
    yield from appears(s, "36,19", "left")
    yield from s.talk("""
        rubato:surprised| Hay! Why is it always hay! It gets into *everything*! There is hay in places I did not know I had!
        rubato| Good. Found. And what now? One against one, in the evening light, with wheat all around? You really do know how to flatter me.
    """)
    s.spawn("rye", "27,19", "right")
    yield from s.approach("rye", "player", run=True)
    yield from s.talk("""
        rye:angry| Thirty-one years, and *nobody* has ever been me before! {player}! May I join in?
        rubato:happy| Two against one? That is unfair! That is wonderful! Come on, all of you, out you come!
    """)
    r = yield from s.battle([rubato(s, 3 if s.st.memory.pop("a2", 0) else 4, "Budlet")], [s.team("rye", ["Fawnlet", "Budlet", "Nibbit"], 0, ai=3)], size=(2, 2), must=False, coins=0)
    s.music("rubato")
    if r == "win":
        yield from s.talk("""
            rubato:surprised| My beautiful plan. My beautiful coat. Here, the Chime. It smells of wheat now. I think that suits it.
            rye| I will tell Barley a joke about this. In two days.
        """)
    else:
        yield from s.talk("""
            rubato:happy| And bow! Thank you, thank you, you were a magnificent audience. And you hit hard, Rye. I will feel that tomorrow.
        """)
    yield from round_over(s, r == "win", "meadowsong")
    yield from glides(s, "Do say hello to Barley. He is the only one who has ever laughed at my jokes!")
    yield from s.talk("""
        rye| He wrote with his left hand. In the dust. I noticed that straight away. I notice everything.
        rye:happy| You too, by the way. I have noticed you, {player}. In a good way.
    """)
    s.clue("left")
    s.spawn("barley", "27,19", "right")
    yield from s.approach("barley", "player", run=True)
    yield from homestead(s)
    yield from together(s, """
        pip:happy| Oh, here you are! I was drawing haystacks! From very close up!
        | Pip has straw in her hair, in her collar and in one ear.
        pip| From... the inside. It is a new technique.
    """)


# ================================================================ A3
A3 = Quest("A3", "The Gala", "A", "A2", reward="Two thieves in one strongroom. One of them was you.",
           blurb="Violins, masks, and the Spark Chime under glass. Rubato loves a gala.")


@A3.step("The next card comes from Port Chorus. Visit Volta in the Spark Hall.", at="@chorus/spark_hall", on="talk volta", base="chorus/spark_hall")
def a3_volta(s):
    if "a3" not in s.st.played_scenes:
        s.st.played_scenes.append("a3")
        yield from s.talk("""
            volta:happy| STOP! Do not move! Do you feel that? That tingling? That is my new door frame! It says hello to everybody! With electricity!
            volta| You want the *Spark Chime*, right? Everybody wants the Spark Chime! There was a card stuck to my generator this morning!
            paper| Dear Volta! Tonight I am going dancing. Then I shall take the Chime home with me. It should not have to sit at the edge of the floor all evening. - Rubato
            volta:surprised| Dancing? Where? Here? There is no room to dance here! Everything here is under voltage!
        """)
    i = yield from s.ask("volta", "First things first! The duel! I have been charged up since breakfast! Yes? YES?", ["YES!", "Not yet"], 1, "happy")
    if i:
        yield from s.say("volta", "No problem! I will just discharge into the coffee machine!")
        return "stay"
    ok = yield from warden(s, "volta", ["Zapling", "Plugbug", "Boltpup", "Glimmlet"], 3, 2, "Three, two, one, CONTACT!")
    if not ok:
        return "stay"
    yield from s.talk("""
        volta:happy| Everything is smoking! Isn't that beautiful? You win! You win the Chime! It is right here in the strongroom with the four... the four...
        volta:surprised| Oh. OH. Now I remember. I have *lent* it. For tonight. To the *Sordine Foundation*. They are giving a gala, with masks, and the Chime is the star guest!
        volta| They have a strongroom, too. A much better one. Very quiet people. They do not even hum. I asked them why, and they said: "Pssst."
    """)
    yield from s.give("Gala Invitation")
    yield from s.say("volta", "Here, take my invitation! I am not allowed in any more, anyway. I once improved their chandelier. Tell them the Chime is yours, and dance once around the room for me!", mood="happy")
    yield from apart(s, "A gala! With MASKS! I would love to come, but I have absolutely nothing to wear except ink. You go. Have fun! Do not dance with strangers!", "9,13")
    i = yield from s.tell("The gala begins at nightfall.", choices=["Wait until the evening", "Not yet"], cancel=1)
    if i == 0:
        yield from s.time_to(20.6, "One hour, two new door frames and three small fires later it is dark outside.")


@A3.step("Go to the gala of the Sordine Foundation in Port Chorus after nightfall.", at="@chorus/foundation", on="enter chorus/foundation", night=True, base="chorus/foundation",
         cast=["coda 8,4 down"], props=["spark chime:chorus 9,9 free"])
def a3_gala(s):
    st, ow = s.st, s.ow
    yield from apart(s, everybody=True)
    s.music("hush_soft")
    crowd(s, [("noble", "3,7", "right"), ("noble_f", "4,7", "left"), ("noble_f", "14,7", "left"), ("scholar", "13,7", "right"), ("noble", "5,10", "up"), ("dancer", "12,10", "left"), ("man_b", "3,10", "right")])
    s.spawn("presto", "2,7", "right")
    s.spawn("largo", "16,7", "left")
    yield from s.walk("player", "9,11")
    ow.player.dir = "up"
    yield from s.talk("""
        | Violins, but so soft that one has to imagine half of it. Everybody is wearing a mask. Somebody puts one on you, too.
        coda| Good evening. Welcome to the *Sordine Foundation for Rest*. Please enjoy yourself. Quietly.
        coda| The world is so loud, isn't it? All that chirping and buzzing and wanting. We are working on that.
        coda| Tonight's guest of honour is the *Spark Chime*, a loan from Warden Volta. At midnight it moves into our strongroom. There, nothing will disturb it any more. And it will not disturb anybody.
    """)
    if st.has("B3_done"):
        yield from s.tell("(She does not recognise you behind the mask. But you recognise *her*. You have been down there, below this floor.)")
    s.spawn("guest", "10,10", "left", "bard", "Masked guest")
    yield from s.talk("""
        guest| Pardon me. This is a waltz, one can almost hear it. May I have this dance?
        ? With pleasure! / I can't dance.
    """)
    yield from s.talk("""
        guest:happy| Neither can anybody else here. They are only standing around in rhythm. Come along!
        @walk player 9,10
        @face player guest
        @hop guest
        @hop player
        @hop guest
        guest| You are leading. No, I am leading. Nobody is leading. That is how accidents happen. I love accidents.
        @hop player
        @hop guest
        guest:smirk| Tell me, do you see the lady at the counter? She has not smiled once in forty minutes. I have been counting. One, two, three...
        ? Four? / I know that voice!
    """)
    yield from s.talk("""
        guest:happy| ... *four*, and lights out.
        @music off
        @dark 0.92
        @sfx break
        | A whistle in the dark: three notes, going up. Something flutters past your ear.
        coda| Nobody moves. Nobody screams. Please.
    """)
    s.unprop("spark")
    s.remove("guest")
    ow.dark_goal = 0.25
    yield from appears(s, "8,11", "up")
    s.critter("magpix", "Magpix", "7,11")
    yield from s.talk("""
        rubato:happy| Good evening, ladies, gentlemen and everybody who is pretending to be asleep! Forgive me. The party was so *very* quiet. I had to do something!
        rubato| The Chime belongs to the young person in the borrowed mask. Fairly won, straight from the Warden! I am only... carrying it for them. In another direction.
        coda| How predictable.
        | Coda does not raise her voice. She only presses a button under the counter.
        @sfx stairs
        rubato:surprised| Was that a click? {player}, was that a cli...
        @shake 1.0
    """)
    s.clue("feather")
    s.flag("quiet_open")
    s.sfx("hurt")
    yield from s.warp("quiet_house:40,9", "right", "iris")


@A3.step("Get out of the strongroom together with Rubato.", at="quiet_house:37,6", on="auto", near="quiet_house", base="quiet_house", cast=["rubato 42,9 left"],
         props=["bars1 crystalgate2:0 34,9", "bars2 crystalgate2:0 34,10", "lev1 lever:0 37,6", "lev2 lever:0 44,6"])
def a3_down(s):
    if s.ow.area.name != "quiet_house":
        yield from s.warp("quiet_house:40,9", "right")
    s.music("hush")
    yield from s.wait(0.6)
    s.ow.player.dir = "right"
    yield from s.talk("""
        | It is a soft landing. On Rubato.
        rubato:sad| Ow. Ow. My hat. My beautiful hat. ... Are you in one piece? Good. So am I. I have counted.
        rubato| So. A strongroom. No window, no keyhole, and a gate made of some kind of singing glass. Only that it does not sing.
    """)
    if s.st.has("B3_done"):
        yield from s.talk("""
            rubato:surprised| Wait. You know this place? You have *been* here before? {player}! You have hidden depths!
            | You tell the thief what the Foundation really does down here. Rubato does not make a single joke for quite a while.
        """)
    else:
        yield from s.talk("""
            rubato:sad| Do you hear that?
            ? What? / I can't hear anything.
        """)
        yield from s.talk("""
            rubato:sad| Exactly. Nothing. There are *Wildlings* behind that wall. I can see their breath. And not a single one is making a sound.
        """)
    yield from s.talk("""
        rubato| I steal things. Shiny, silly things. I give half of them back. But these people here... they steal *voices*.
        rubato:angry| I believe I have just lost all interest in dancing.
        rubato| Two levers, do you see? One here, one there, too far apart for one person. They were built by somebody who has no friends.
        rubato:smirk| You take the one on the left. On three!
    """)


@A3.step("Pull the left lever at the same time as Rubato.", on="use 37,6", at="quiet_house:37,6", base="quiet_house", cast=["rubato 44,7 up"],
         props=["bars1 crystalgate2:0 34,9", "bars2 crystalgate2:0 34,10", "lev1 lever:0 37,6", "lev2 lever:0 44,6"])
def a3_lever(s):
    s.music("hush")
    yield from s.talk("""
        rubato| One. Two. Do we pull *on* three or *after* three?
        ? On three! / After three!
    """)
    yield from s.talk("""
        rubato:happy| I would have done it exactly the other way round. Good that we talked about it. Three!
    """)
    s.prop("lev1", "lever:1", "37,6")
    s.prop("lev2", "lever:1", "44,6")
    s.sfx("clock")
    yield from s.wait(0.5)
    s.shake(0.5)
    s.sfx("shield")
    s.unprop("bars1")
    s.unprop("bars2")
    s.ow.occupied()
    yield from s.wait(0.5)
    yield from s.say("rubato", "Open! Just like that! We should do this for a living. I mean: *I* do this for a living. You should think about it!", mood="happy")


@A3.step("Follow the corridor to the west and find a way out.", on="step 28,9,2", at="quiet_house:28,9", base="quiet_house", cast=["rubato 30,10 left run", "gm#1 17,6 down mon=Fluffin grey sleep if=!B3_done", "gm#2 19,11 down mon=Peeplet grey sleep if=!B3_done", "gm#3 29,6 down mon=Whiskit grey sleep if=!B3_done"])
def a3_fight(s):
    s.music("hush")
    s.ow.player.dir = "left"
    s.spawn("coda", "20,9", "right")
    s.spawn("largo", "20,11", "right")
    yield from s.cam("22,9")
    yield from s.talk("""
        coda| You have opened the gate. That took you four minutes. I have waited here so that you would not have to look for me.
        largo| ... Hello.
        coda| The Chime, please. And your Wildlings. They will like it here. They will not want anything any more. It is very restful.
        rubato:angry| You know, I am a thief. There is not much that I find indecent. But *that* is indecent.
        @cam off
        rubato| Side by side, {player}? Only today. Tomorrow I will steal from you again, promise!
        ? Side by side! / Only today.
    """)
    r = yield from s.battle([s.team("coda", ["Duskit", "Gloomoth", "Wispur"], 1, ai=3), s.team("largo", ["Mossnail", "Dillo"], 0, ai=2)], ["rubato"], size=(2, 2), must=True, music="boss", backdrop="hush")
    if r != "win":
        return "stay"
    s.music("hush")
    yield from s.talk("""
        largo:surprised| ... Ow.
        coda| Interesting. You are louder together. I will make a note of that.
        coda| Largo. The back door.
        largo| ... It is open. It is stuffy in here.
        coda| *Largo.*
        rubato:happy| Largo, you are a treasure! And I know a thing or two about treasure! Run, {player}, run!
    """)
    yield from s.warp("chorus:40,15", "left", "iris")
    s.spawn("rubato", "38,15", "right")
    yield from s.wait(0.5)
    yield from s.talk("""
        | Outside. Salt air, gulls, a ship's bell. You had not noticed how much you had missed it.
        rubato:happy| Listen to that! Is that not *wonderful*? A drunk sailor, singing completely out of tune! I could kiss him!
        rubato| So. One Chime, two heroes. That is an awkward sum. I do not feel like duelling today. My hat has suffered enough.
        rubato:smirk| How about this: it is in one of my hands. Choose the right one, and it is yours.
    """)
    if "left" in s.st.clues:
        yield from s.tell("(Something occurs to you. The writing in the dust... Rubato does everything with the *left* hand.)")
    i = yield from s.tell("Rubato holds out two white gloves.", choices=["The left hand", "The right hand"])
    if i == 0:
        yield from s.say("rubato", "... How? How did you do that? I was thinking of the *right* one so hard! Take it. Go on. Before I start to cry.", mood="surprised")
    else:
        yield from s.say("rubato", "Empty! Oh, that face! I will take that face home with me and hang it over the fireplace. Next time, {player}!", mood="happy")
    yield from round_over(s, i == 0, "chorus")
    yield from s.talk("""
        rubato| And {player}? What we saw down there... somebody ought to do something about it. Somebody honest. That rules me out, I am afraid.
    """)
    yield from glides(s)
    s.flag("quiet_seen")
    if not s.has("B3_done"):
        s.st.flags.discard("quiet_open")
    yield from together(s, """
        pip:happy| There you are! How was the gala? Was there cake? Tell me everything!
        | Pip's hair is full of dust, and she is limping a little.
        pip:surprised| I fell down the stairs. At home. We have... very long stairs.
        | (Pip lives in a house without an upper floor.)
    """)


# ================================================================ A4
A4 = Quest("A4", "Steam and Mirrors", "A", "A3", reward="Embersong will be laughing about this for years.",
           blurb="The Ember Chime hangs above a hot spring. At least, that is what everybody thinks.")


@A4.step("The card says: Embersong. Visit Brasa in the Ember Hall.", at="@embersong/ember_hall", on="talk brasa", base="embersong/ember_hall")
def a4_brasa(s):
    if "a4" not in s.st.played_scenes:
        s.st.played_scenes.append("a4")
        yield from s.talk("""
            brasa:happy| Come in, come in, shoes off, sit down, are you hungry? You look hungry. You look cold! Who sends children out into the world without a scarf?
            brasa| A card? Yes, yes, I had a card. I lit the oven with it. Something with "steam" and "a very hot affair". Cheeky boy.
            brasa| The *Ember Chime* hangs in the bathhouse, above the big spring. It likes it warm. And I am sitting here right next to the only door it could go through.
        """)
    i = yield from s.ask("brasa", "You want to win it? Good! I like people who want something. Shall we warm up?", ["Let's warm up!", "Not yet"], 1)
    if i:
        yield from s.say("brasa", "Then eat something first. Nobody should fight on an empty stomach.")
        return "stay"
    ok = yield from warden(s, "brasa", ["Salamini", "Magmite", "Cinderwing", "Emberkit"], 3, 2, "Careful, it is hot. That is not a threat, it is a kitchen rule.")
    if not ok:
        return "stay"
    yield from s.talk("""
        brasa:happy| HA! Now I am warm! Now everybody is warm! That is how a duel ought to be!
        brasa| Come over to the *bathhouse*, I will take the Chime down for you myself. Bring a towel.
    """)
    yield from apart(s, "Steam?! My maps! Paper and steam, that is like cats and... wetter cats! I will wait where it is dry! Bye!", "9,13")


@A4.step("Fetch the Ember Chime from the bathhouse of Embersong.", at="@embersong/bathhouse", on="enter embersong/bathhouse", base="embersong/bathhouse", cast=["brasa 13,7 right"],
         props=["stand pedestal:0 15,6", "ember chime:embersong 15,6 free"])
def a4_glass(s):
    yield from apart(s)
    yield from s.walk("player", "14,8")
    s.ow.player.dir = "up"
    yield from s.talk("""
        brasa| There it is, the little one. Watch out, it is always a bit...
        @sfx crit
        | Brasa taps it with one finger. It goes *pling*, and breaks into a hundred pieces.
        brasa:surprised| GLASS?! That is glass! ... No. That is *sugar*!
    """)
    s.unprop("ember")
    s.clue("glue")
    yield from s.talk("""
        | It smells of pine glue. In the middle of the splinters there is a card.
        paper| Dear late risers! The real Chime is waiting at the end of *three riddles*. I am racing you, and I know the answers. Unfair? Extremely! So hurry. - R.
        paper| First: *I show everybody a stranger who copies their every move. In the steam I go blind. Be so kind and wipe my eyes.*
        brasa:happy| Riddles! In MY bathhouse! I like him. If I catch him, he will have to do the washing-up for a year. But I like him.
        brasa| Off with you! If you get stuck, ask me. I am excellent at riddles. I just always shout the answer too early.
    """)
    s.st.memory["race"] = s.st.time
    yield from s.tell("*The race is on.* The quicker you solve the riddles, the better.")


RIDDLE_HELP = {"mirror": "It hangs on the wall! In here! You look into it to see whether there is still soup on your chin!", "torch": "That is my own front door! There is one burning on each side! The *right* one, he says!",
               "stall": "Hungry, sticky fingers, no door... the market! The stalls on the square! Oh, now I have said it."}


def _late(s, key):
    """Brasa cannot keep an answer to herself."""
    yield from s.say("brasa", "Stuck? WAIT! Let me think! " + RIDDLE_HELP[key], mood="happy")


@A4.step("First riddle: \"I show everybody a stranger who copies their every move. In the steam I go blind.\"", on="use 4,1|19,1", base="embersong/bathhouse", cast=["brasa embersong/bathhouse:13,7 down"])
def a4_mirror(s):
    s.sfx("dig")
    yield from s.talk("""
        | You wipe the steam off the mirror. A stranger appears who copies your every move. And above them, written with a finger:
        paper| *We stand guard at the warmest door in town and stick out our tongues at everybody who walks by. Ask the one on the right. The other one lies.*
    """)


@A4.step("Second riddle: \"We guard the warmest door in town and stick out our tongues. Ask the one on the right.\"", on="use 9,10|4,11", base="embersong")
def a4_torch(s):
    p = s.ow.player
    if p.x < 181 + 7:
        yield from s.talk("""
            | A very small card is stuck to the torch.
            paper| The *other* right! - R.
        """)
        return "stay"
    yield from s.talk("""
        | A card is stuck to the back of the torch. It is a little singed.
        paper| *I have a roof, but no door. I am full every morning and empty every evening. People leave me with sticky fingers, and nobody arrests them.*
    """)


@A4.step("Third riddle: \"I have a roof, but no door. Full in the morning, empty in the evening, and sticky fingers for everybody.\"", on="use 23,16|24,16|25,16", base="embersong")
def a4_stall(s):
    yield from s.talk("""
        | Between two honey cakes there is a card.
        paper| Bravo! Now only the last bit: I am sitting where the logs are piled up, in the *north-east* of town, and I am enjoying the view. If you are there before me, I was never sitting there. - R.
    """)


@A4.step("To the pile of logs in the north-east of Embersong!", on="step 28,12,2", at="embersong:28,11", base="embersong")
def a4_end(s):
    st = s.st
    t = st.time - st.memory.pop("race", st.time)
    fast = t < 300
    if fast:
        yield from s.walk("player", "28,11")
        yield from s.tell("Nobody here. Only logs, and the view. You sit down and count to ten.")
        s.spawn("rubato", "22,13", "right")
        s.music("rubato")
        yield from s.walk("rubato", "26,11", run=True)
        s.hop("rubato")
        yield from s.talk("""
            rubato:surprised| Ha! First! I am... you are... how long have you been sitting there?!
            ? For ages. / I had a nap.
        """)
        yield from s.talk("""
            rubato:sad| I stopped for one honey cake. *One!* It was still warm!
            rubato| Well then. You were faster, so you may begin. And I leave one of mine on the bench. Fair is fair.
        """)
    else:
        yield from appears(s, "28,10", "down")
        yield from s.talk("""
            rubato:happy| There you are! I have already had two honey cakes and named eleven clouds. That one over there is called Gerald.
            rubato| So I was first. But one does not simply walk off with a Chime. One *earns* it. Out you come, everybody!
        """)
    r = yield from s.battle([rubato(s, 3 if fast else 4, "Salamini")], ally(s), must=False, backdrop="city", coins=0)
    s.music("rubato")
    if r == "win":
        yield from s.say("rubato", "The real one. No sugar, I swear. ... All right, I licked it once. To make sure.", mood="surprised")
    else:
        yield from s.say("rubato", "Victory is sweet! So is the rest of the false one. Here, have a splinter. It tastes of caramel. And a bit of glue.", mood="happy")
    yield from round_over(s, r == "win", "embersong")
    yield from s.talk("""
        rubato| Do you know what I like about you, {player}? You *play along*. Most people only call the guards.
        rubato:smirk| How do you like it here? Up on a hill, seeing everything, and nobody sees you? Somebody ought to draw it.
        | For a moment the thief is quiet and looks out over the town, as if learning it by heart.
    """)
    yield from glides(s, "Next time I will pick something more difficult!")
    if t < 300:
        yield from s.give("Swift Orb", 5)
    yield from together(s, """
        pip:happy| {player}! I bought you a honey cake! It is only half a honey cake now. It was a long way.
        pip| Did you see him? What did he say about the view? ... I mean, was there a view?
    """)


# ================================================================ A5
A5 = Quest("A5", "The Safe That Never Opened", "A", "A4", reward="Tolland said four whole sentences. In one day.",
           blurb="The Iron Chime lies in a safe that opens to a melody. Unfortunately, nobody remembers it.")


@A5.step("Rondo Ridge has had a card, too. Visit Tolland in the Iron Hall.", at="@rondo/iron_hall", on="talk tolland", base="rondo/iron_hall")
def a5_tolland(s):
    if "a5" not in s.st.played_scenes:
        s.st.played_scenes.append("a5")
        yield from s.talk("""
            tolland| Hm.
            | He gives you a card. It is covered in soot.
            paper| Dear Tolland! They say that your safe has never been opened by anybody. How lonely it must be! I shall drop in on it. - Rubato
            tolland| Good safe. Grandmother built it. Opens to a song.
            tolland| Forgot the song.
            ? You forgot it? / Since when?
        """)
        yield from s.talk("""
            tolland| Nineteen years.
        """)
    i = yield from s.ask("tolland", "Duel first.", ["All right!", "Not yet"], 1)
    if i:
        yield from s.say("tolland", "Hm. Good. Iron needs time, too.")
        return "stay"
    ok = yield from warden(s, "tolland", ["Nuggit", "Cogling", "Boltpup", "Chimlet"], 3, 2, "Hm.")
    if not ok:
        return "stay"
    yield from s.talk("""
        tolland:happy| Hm! *Good.*
        tolland| Yours. If it opens.
    """)
    yield from apart(s, "Did you hear that? He said six words! In a row! I have to write that down! And... I have left my pencils in, um. Another town!", "9,13")


SAFE = ["up", "right", "down", "up", "left", "right"]


@A5.step("Open Tolland's safe. Listen to the hammers and repeat the melody.", at="rondo/iron_hall:9,4", on="use 8,4|9,4|10,4", base="rondo/iron_hall", cast=["tolland 6,6 right"], props=["safe vaultdoor:0 8,4"])
def a5_safe(s):
    from ..scenes.echo import Echo
    if "a5_safe" not in s.st.played_scenes:
        s.st.played_scenes.append("a5_safe")
        yield from s.talk("""
            | A round door as tall as a person, with four strips of metal: one gold, one red, one green, one blue.
            tolland| Grandmother sang it. While forging.
            tolland| I can't sing. I can *hammer*.
            | He takes four hammers, and the whole hall begins to ring.
        """)
    n = yield from s.scene(Echo(s.game, "Tolland's safe", "bell", SAFE, len(SAFE), 3, 2))
    if (n or 0) < len(SAFE):
        yield from s.say("tolland", "Hm. Again. The safe has time.")
        return "stay"
    s.prop("safe", "vaultdoor:1", "8,4")
    s.sfx("shield")
    s.shake(0.8)
    yield from s.wait(0.8)
    yield from s.talk("""
        tolland:surprised| That was it. That was *exactly* it.
        | For a while the big man says nothing at all. He wipes his face with his sleeve and claims that it is the soot.
        tolland| Thank you. I had missed that song.
        @wait 0.4
        | Then you both look into the safe. It has thick walls, a velvet cushion, and at the back a very neat, very large hole.
        paper| Your safe is excellent. Your *wall* is not. - R.
        | A cold draught blows out of the hole. It smells of stone and wet wood.
        tolland:angry| The old mine shaft.
        tolland| Dangerous down there. *Very.* Something big is asleep in it. Go. Quickly. Please.
    """)


@A5.step("Follow Rubato into the Rondo Mine. The old shaft is in the west.", at="mine:10,23", on="step 11,25,3", base="mine", cast=["rubato 9,21 left"], props=["ironc chime:rondo 7,22 free"])
def a5_mine(s):
    ow = s.ow
    yield from apart(s, everybody=True)
    yield from s.walk("player", "9,23")
    ow.player.dir = "up"
    yield from s.talk("""
        rubato| Pssst. Do not move. Do not sing. Do not even *think* loudly.
        rubato| The Chime is lying over there. It slipped out of my hand. And something big is lying *on the other side* of it. And I believe that I have just trodden on its foot.
        | The wall opens two eyes.
        @shake 1.2
        @sfx roar
        rubato:surprised| On its foot. Definitely its foot.
        rubato:happy| Side by side, {player}? It has become a kind of tradition!
    """)
    big = Creature("Bouldrum", int(s.level()) + 3, smart=True, rare=False)
    r = yield from s.battle([encounters.Team("", [big], wild=True)], ["rubato"], size=(2, 1), music="boss", backdrop="cave", kind="boss", coins=0,
                            boss=dict(hp=2.6, acts=2, shield=3, phases=[dict(at=0.5, text="The mountain shakes itself. Stones rain from the ceiling!", stat={"atk": 1}, shield=2)],
                                      end="The giant yawns, turns over and goes back to sleep."))
    if r != "win":
        return "stay"
    s.music(None)
    s.unprop("ironc")
    yield from s.talk("""
        rubato:happy| We did it! It is asleep! It is even *snoring*! And there is the Ch...
        @shake 1.6
        @sfx dig
        rubato:surprised| Oh. No. No no no. {player}! The *floor*!
        @dark 1
        @sfx hit_big
        @shake 1.0
        | All at once the ground is no longer where you had left it.
        @wait 0.6
        | You are hanging from an edge by four fingers. Below you there is a great deal of dark.
        | Something clinks past you. The Iron Chime. You could catch it. So could somebody else.
        @wait 0.5
        | A white glove reaches down to you.
        ? Take it / Take it very quickly
    """)
    s.clue("ink")
    yield from s.talk("""
        rubato| I have got you. I have GOT you. Do not look down. Look at me. Better? I am much prettier than an abyss.
        | There is ink on the fingertips of the glove. It is still wet.
        | Rubato pulls. For somebody so thin, the thief is astonishingly strong. Or astonishingly frightened.
        @dark off
    """)
    s.actor("rubato").put(*s.spot("8,23")[1:])
    s.face("rubato", "player")
    s.face("player", "rubato")
    yield from s.talk("""
        rubato:sad| ... Hff. Right. New rule: nobody falls down anywhere. I cannot stand it. Never do that again.
        | The Iron Chime is dangling from Rubato's belt by its ribbon. It must have caught there. By pure chance.
        rubato| Well? Now what? It is lying between us, in a manner of speaking. You could have caught it. You took my hand instead.
        rubato:smirk| And I could have run away with it ages ago.
    """)
    i = yield from s.tell("What do you say?", choices=["Let's duel for it. Properly.", "Keep it. You have earned it."])
    if i == 0:
        yield from s.say("rubato", "Properly! With bowing! I knew you would say that!", mood="happy")
        s.st.heal_party()
        r = yield from s.battle([rubato(s, 4, "Pebblit")], (), must=False, backdrop="cave", coins=0)
        s.music(None)
        yield from s.say("rubato", *(["Yours. And I do not even mind. What is the matter with me today?"] if r == "win" else ["Mine! Ha! And you are still in one piece. That makes two victories for me."]), mood="happy")
        yield from round_over(s, r == "win", "rondo")
    else:
        s.flag("gave_chime")
        yield from s.talk("""
            rubato:surprised| ... What? You are *giving* it to me? One does not do that. I am the thief here! That is not how it works!
            | Rubato looks at the Chime, then at you, then at the Chime again.
            rubato:sad| Nobody has ever... I need to sit down for a moment. No. I need to *go*. I have something in my eye. A mine.
        """)
        yield from round_over(s, False, "rondo")
        s.point(True)
    yield from glides(s)
    yield from together(s, """
        pip:surprised| {player}! Are you all right?! I heard that the mine had... are you hurt? Show me your hands! Both of them!
        | She holds on to your sleeve for quite a while. There is ink all over it afterwards.
        pip:happy| Good. Good! Everything still there. I was only... asking.
    """)


# ================================================================ A6
A6 = Quest("A6", "Sand in the Hourglass", "A", "A5", reward="A name that somebody wanted to be forgotten.",
           blurb="For the first time Rubato has sent an invitation instead of a threat.")


@A6.step("This time the card is an invitation. Visit Sefa in the Dune Hall of Canticle first.", at="@canticle/dune_hall", on="talk sefa", base="canticle/dune_hall")
def a6_sefa(s):
    if "a6" not in s.st.played_scenes:
        s.st.played_scenes.append("a6")
        yield from s.talk("""
            sefa| You walk as if you had something in your pocket that does not leave you in peace.
            | You show her the card. This time there is no joke on it.
            paper| {player}. For once I do not want to steal anything. I need a *witness*. Please come to the temple of Canticle. Without guards. I will come without tricks. - R.
            sefa| "Please." That is a new word for him.
            sefa| The *Dune Chime* is down there, below the temple, where it was taken away twenty years ago. I never had the heart to move it.
        """)
    i = yield from s.ask("sefa", "But first: the sand wants to know who you are. And so do I.", ["Here I am.", "Not yet"], 1)
    if i:
        return "stay"
    ok = yield from warden(s, "sefa", ["Dunefin", "Stinglet", "Fennik", "Sphinkit"], 3, 2, "Count your steps. You will need the number later.")
    if not ok:
        return "stay"
    yield from s.talk("""
        sefa:happy| Good. You leave deep footprints. I like that.
        sefa| The way into the *Underhall* is closed by a slab with two lyres. It only opens for two people who press at the same moment. I have been alone here for too long to know what is behind it.
        sefa| Whatever you find: bring it into the light. The desert has kept quiet for long enough.
    """)
    yield from apart(s, "The temple? Oh. I... would rather not. Sand gets into the pencil sharpener. You know how it is. {player}? ... Look closely, down there. Will you? Promise?", "9,13")


@A6.step("Meet Rubato in the temple of Canticle.", at="@canticle/temple", on="enter canticle/temple", base="canticle/temple", cast=["rubato 11,9 up"])
def a6_temple(s):
    st = s.st
    yield from apart(s, everybody=True)
    yield from s.walk("player", "12,11")
    s.face("rubato", "player")
    yield from s.talk("""
        rubato| You have come. Without guards. I counted. I always count when I am nervous. ... Forget that I said that.
        rubato| No puff of smoke today. I have only got myself with me.
    """)
    if st.has("gave_chime"):
        lost = st.memory.get("stolen", [])
        yield from s.talk("""
            rubato| First of all, this. I cannot sleep because of it.
            | Rubato presses the Iron Chime into your hand, and something else that is wrapped in old map paper.
            rubato:angry| You cannot simply *give* me things! It ruins everything! I have a reputation!
        """)
        if "rondo" in lost:
            lost.remove("rondo")
            yield from s.chime("rondo")
        yield from s.give("Shining Star")
    if st.has("underhall_open"):
        yield from s.talk("""
            rubato:surprised| The slab is already open. You have been here before me? I am impressed. And a little insulted.
        """)
    else:
        yield from s.talk("""
            | At the foot of the stairs there is a slab of stone with two lyres. There is a hollow for a hand in each of them.
            rubato| It takes two. I have been here six times on my own. I even tried it with my foot.
            @walk player 13,8
            @walk rubato 12,8
            @face player up
            @face rubato up
            rubato| At the same moment. This time really *on* three. One. Two...
            @sfx shield
            @shake 1.0
            | The stone sinks into the floor as if it had only been waiting for company.
        """)
        s.flag("underhall_open")
    yield from s.say("rubato", "After you. No, really. I... will be right behind you.")


@A6.step("Look around the Underhall below the temple. The oldest room lies in the north.", at="underhall:32,9", on="step 32,9,3", base="underhall", cast=["rubato 30,8 up"], props=["dune chime:canticle 35,6 free"])
def a6_name(s):
    st = s.st
    yield from s.walk("player", "31,8")
    s.ow.player.dir = "up"
    yield from s.talk("""
        | A wall full of names, chiselled into the sandstone. Above them it says: *THE GREAT CONCERT OF CANTICLE. With thanks to all who made it possible.*
        | Singers, carpenters, cooks. The name of the conductor has been covered with plaster. And one line has been scratched out. Not worn away. *Scratched*, by somebody who was very angry.
        rubato| "Ottilie Quill, cartographer."
        ? How can you read that? / Nobody could read that!
    """)
    s.clue("name")
    yield from s.talk("""
        rubato:sad| I have good eyes. That is all.
        rubato| They say she stole the eight Chimes, in the middle of the concert. That she is to blame for everything. The storm, the buried town, the broken Song. *The thief of Canticle.*
        rubato| She drew every path in this land. Every single one. And all that anybody remembers of her is a scratch in a wall.
        rubato:angry| I only ask myself who says so. Who was here? Who held the chisel?
    """)
    if st.has("C5_done"):
        yield from s.tell("(You think of the lullaby in the stone, and of Orrin's face when he recognised it. How many people did that night break into two?)")
    yield from s.talk("""
        @sfx step_stone
        presto:happy| There they are! There they are there they are! I told you they were here! Did I not tell you? I told you!
        largo| ... You told me it was the other door.
    """)
    s.spawn("presto", "33,14", "up")
    s.spawn("largo", "31,14", "up")
    yield from s.walk("presto", "33,10", run=True, wait=False)
    yield from s.walk("largo", "31,11")
    s.face("player", "largo")
    s.face("rubato", "presto")
    yield from s.talk("""
        presto| Hand over the Chime! The Maestra needs it! She needs all eight! For the *big silence*! I was not supposed to say that!
        largo| ... You were not supposed to say that.
        rubato:surprised| The *Maestra*?
        presto:angry| I did not say anything! Largo, did I say anything?
        largo| ... Yes.
        rubato:happy| Side by side, {player}?
        ? Side by side. / As always.
    """)
    r = yield from s.battle([s.team("presto", ["Zapling", "Whiskit", "Peeplet"], 1, ai=3), s.team("largo", ["Mossnail", "Dillo", "Padshell"], 1, ai=3)], ["rubato"], size=(2, 2), music="boss", backdrop="ruins")
    if r != "win":
        return "stay"
    s.music("ruins")
    yield from s.talk("""
        presto:sad| We always lose! Why do we always lose? We were so FAST!
        largo| ... You were fast. I was on my way.
        presto| Retreat! Quick!
        largo| ... Yes. Soon.
        | Largo turns round once more and lays something on the floor, very carefully, as if by accident.
        largo| ... Oh. My key. I must have lost it. Just now. Here.
    """)
    s.flag("largo_key")
    yield from s.walk("presto", "33,14", run=True, wait=False)
    yield from s.walk("largo", "31,14")
    s.remove("presto")
    s.remove("largo")
    yield from s.talk("""
        rubato| All eight. She wants to do it again. Whoever she is, she wants to repeat that night.
        rubato| So we have to be quicker, you and I. And still, there is a wager. One does not simply stop a wager.
        rubato| No smoke, no Magpix from behind. Only a duel, here, in front of her name. It would be... an honour.
    """)
    st.heal_party()
    r = yield from s.battle([rubato(s, 4, "Fennik")], (), must=False, backdrop="ruins", coins=0)
    s.music("ruins")
    s.unprop("dune")
    if r == "win":
        yield from s.say("rubato", "Thank you. I mean it. That was the most beautiful duel I have ever lost.")
    else:
        yield from s.say("rubato", "Thank you. I am not even going to gloat. ... Tomorrow. Tomorrow I will gloat a little.")
    yield from round_over(s, r == "win", "canticle")
    yield from s.talk("""
        rubato| If you ever hear the name again, up there, and somebody says "the thief" ... then tell them that there was a scratch in the wall, and that somebody must have been afraid of that name.
        | Rubato lays a blue rose at the foot of the wall. This time it is not for you.
    """)
    yield from s.walk("rubato", "32,15", run=False)
    s.remove("rubato")
    yield from together(s, """
        pip| ... Hello.
        pip| You were down there for a long time. Did you find something?
        ? The name Ottilie Quill. / Quill, like you.
        pip:sad| She was my grandmother.
        pip| Dad never talks about it. In school they had a rhyme about her. It had eleven verses.
        pip| Do you believe that? That she was a thief?
        ? No. / I want to find out.
        pip:happy| ... You are all right, you know that? Come on. My shoes are full of desert.
    """)


# ================================================================ A7
A7 = Quest("A7", "The Rooftops of Cadenza", "A", "A6", reward="Eight Chimes have been won. A door with eight hollows is waiting on the way between Cadenza and Rondo.",
           blurb="The last Chime hangs in the highest tower of the castle. And you have collected enough clues to ask a question.")


@A7.step("The last card: Castle Cadenza. Visit Isolde in the Frost Hall.", at="@cadenza/frost_hall", on="talk isolde", base="cadenza/frost_hall")
def a7_isolde(s):
    if "a7" not in s.st.played_scenes:
        s.st.played_scenes.append("a7")
        yield from s.talk("""
            isolde| You are dripping on my floor.
            isolde| I know why you are here. Everybody in the land is talking about the race. The bakers are selling little masks. *Out of gingerbread.*
            paper| Most honoured Isolde! The last Chime, the highest tower, the full moon. You must admit that it would be a sin not to. - Rubato
            isolde| The *Frost Chime* hangs in the bell tower of the castle, above the roofs. Nobody climbs up there in winter. Nobody with any sense.
        """)
    i = yield from s.ask("isolde", "Straighten up. Chin up. Show me what the other seven saw in you.", ["With pleasure!", "Not yet"], 1)
    if i:
        yield from s.say("isolde", "At least you know when you are not ready. Most people only notice in mid-air.")
        return "stay"
    ok = yield from warden(s, "isolde", ["Frostail", "Pengwee", "Snowpuff", "Flurrkin", "Frostling"], 4, 2, "Cold hands, clear head. Begin.")
    if not ok:
        return "stay"
    yield from s.talk("""
        isolde:happy| ... I smiled. Did you see it? Good. It will not happen again before spring.
        isolde| I have had the rope taken away. The stairs to the roof are at the back of the castle hall, on the right. Go up when it is dark.
        isolde| And {player}? He could have had my Chime a dozen times by now. I leave the window open. I believe he is only waiting for you.
    """)
    s.flag("roof_open")
    if (yield from apart(s, "The roof? The castle roof? No thank you! I am terribly afraid of heights!", "9,13")):
        yield from s.tell("(Pip, who draws her maps on the ridge of her own house.)")
    i = yield from s.tell("The sun is a pale coin behind the towers.", choices=["Wait until nightfall", "Not yet"], cancel=1)
    if i == 0:
        yield from s.time_to(21.8, "Snow, silence, and a moon like a lamp that somebody has left on for you.")


@A7.step("Climb onto the roofs of Castle Cadenza after dark. The stairs are at the back of the hall, on the right.", at="roof:9,38", on="enter roof", night=True, base="roof", cast=["rubato 30,36 left"])
def a7_roof(s):
    yield from apart(s, everybody=True)
    s.music("rubato")
    yield from s.cam("30,36")
    yield from s.talk("""
        rubato:happy| Good evening, {player}! Mind the edge! It is a long way down, and the town is asleep!
        rubato| Do you see the tower up there? First one to the top! And *no* running! ... I was joking! Run!
        @cam off
    """)


@A7.step("Across the roofs, after Rubato!", at="roof:31,36", on="step 31,36,3", base="roof", cast=["rubato 31,36 left"], music="rubato")
def a7_first(s):
    s.hop("rubato")
    yield from s.talk("""
        rubato| Not bad! The ridge back there was icy. I polished it myself.
        rubato:smirk| By the way, how did you find the way up here? That ridge is not on any map!
        | You look at your map. There it is. A thin, fresh line, straight across the roofs of the castle. The ink is hardly dry.
        rubato:surprised| ... On *hardly* any map. Come on, keep going!
    """)
    s.clue("path")


@A7.step("On, along the narrow ridge to the north!", at="roof:33,20", on="step 33,20,3", base="roof", cast=["rubato 33,19 down run"], music="rubato")
def a7_second(s):
    yield from s.talk("""
        rubato| Do you know what I like best? From up here all the houses are the same size.
        @sfx wind
        @shake 0.6
        | A gust of wind catches the mask. For the blink of an eye it slips.
        rubato:surprised| Hey!
        | Green eyes. Bright green, and laughing. You have seen them before. But where?
        rubato| That does not count! That was the wind! The wind is on *nobody's* side!
    """)
    s.clue("eyes")


@A7.step("Rubato is running west over the roofs!", at="roof:12,18", on="step 12,18,3", base="roof", cast=["rubato 11,17 right run"], music="rubato")
def a7_third(s):
    yield from s.talk("""
        rubato| Wait. Wait a moment. A stitch in my side.
        | Rubato really does sit down. You sit down next to the thief. Below you the lights go out one by one.
        rubato| If all this ends one day. The cards and the wagers. Would you... would you miss it a little?
        ? Yes. / You would steal something again, anyway.
        rubato:happy| Hah! Good answer. Last one at the tower does the washing-up for a year!
    """)


@A7.step("To the bell tower, at the very top!", at="roof:22,8", on="step 22,8,3", base="roof", cast=["rubato 23,6 down run"], props=["frost chime:cadenza 21,5 free"], music="rubato")
def a7_top(s):
    from . import CLUES, SUSPECTS
    st = s.st
    yield from s.walk("player", "22,8")
    s.ow.player.dir = "up"
    yield from s.talk("""
        | The highest point of the castle. The Frost Chime hangs in the moonlight and does not make a sound.
        rubato| There it is. The last one. After that there is nothing left to steal.
        rubato| You have been looking at me so strangely all evening. Go on, then. You have a question. I can see it on the tip of your nose.
    """)
    if st.clues:
        yield from s.tell("You think of everything you have found: " + ", ".join("*%s*" % CLUES[k][0].lower() for k in st.clues) + ".")
    i = yield from s.tell("Who is Rubato?", choices=[n for _, n in SUSPECTS])
    who = SUSPECTS[i][0]
    if who == "pip":
        st.set("pip_known")
        yield from s.talk("""
            | It is very quiet on the roof. The snow is falling in slow motion.
            rubato| ...
            rubato| Since when?
            ? Since the ink. / Since the wet shoes. / Just now.
        """)
        a = s.actor("rubato")
        x, y = a.pixel()
        s.ow.puff(x, y - 40, 8)
        a.look, a.name = "pip_r", "Pip"
        s.music("ariamere")
        yield from s.talk("""
            rubato:sad| I wanted to tell you. Every single time. In Ariamere, my shoes were so wet that they *squelched*, and you did not say anything, and I thought: they know. And then I thought: nobody can be that polite.
            rubato| My name is Pip Quill. I draw maps by day. At night I look for my grandmother.
            ? Why did you not say anything? / You are really good at this.
            rubato:happy| Because then it would have been over! And I have never had so much fun in my life!
            rubato:sad| ... Are you angry?
            ? A little. / No.
            rubato:happy| Good. I would not have believed you otherwise.
            rubato| Then let us finish it. Properly. The last round. Not against the thief. Against *me*.
        """)
    else:
        name = SUSPECTS[i][1]
        line = {"orrin": "Orrin! He would stop in the middle of every burglary to listen to the hinges!", "tamsin": "Tamsin! She would arrest herself!", "linden": "The *professor*! In a cape! Oh, I will treasure that thought for the rest of my life!",
                "coda": "CODA?! I have not been so insulted since they misspelt my name in the paper!"}[who]
        yield from s.say("rubato", line, "No, {player}. Not %s. But thank you, I have not laughed like that for weeks." % name, "Keep the question. I will give you the answer soon. I promise. But first: the last round.", mood="happy")
    r = yield from s.battle([rubato(s, 5, "Frostail", 2, crescendo=True, talks={"last": "Magpix! Everything we have got!"})], (), must=False, backdrop="cityw", coins=0)
    s.music("ariamere" if who == "pip" else "rubato")
    s.unprop("frost")
    if r == "win":
        yield from s.say("rubato", "The last one is yours. It suits you. Did you hear it? It rang when I handed it over.")
    else:
        yield from s.say("rubato", "Ha! The last one! I have never... oh. Now it is over. That feels odd.", mood="surprised")
    yield from round_over(s, r == "win", "cadenza")
    a, b = st.score
    yield from s.say("rubato", "%d to %d. %s" % (a, b, "You have beaten me. Hands down, feet up, in every town. I would not have wanted to lose to anybody else." if a > b else "A draw! A real draw! There is nothing more beautiful!" if a == b else "I am ahead! And yet it does not feel like winning. How odd."))
    yield from s.talk("""
        rubato| Listen. There is a door in the hills between Cadenza and Rondo. A round one, with eight hollows. My... *somebody* once drew it on a map, and never said what is behind it.
        rubato| Eight Chimes. You have some, I have the others. Nobody can open it alone.
        rubato| Meet me there. The *First Vault*. And bring all of them.
    """)
    s.flag("vault_open")
    if who == "pip":
        yield from s.talk("""
            rubato:happy| And, {player}? Please don't tell anybody yet. Least of all Dad. He would *worry*.
        """)
    yield from glides(s)
    if who == "pip" and st.memory.get("away") == "pip":
        del st.memory["away"]            # she has just flown off, after all
    else:
        yield from together(s, """
            pip| {player}! Up here! I... climbed up after you. With my eyes closed.
            | She is not even out of breath. And she is standing right at the edge.
            pip:happy| What a view! ... I mean: how terrible! How high!
        """)


# ================================================================ A8
A8 = Quest("A8", "The First Vault", "A", "A7", reward="Pip travels with you, with everything she can do. And the stairs into the Undersong are open.",
           blurb="A round door with eight hollows. Behind it lies what truly happened twenty years ago.")


@A8.step("Bring the Chimes to the First Vault, in the hills between Cadenza and Rondo Ridge.", at="@wild/undersong_gate", on="enter vault", base="vault", cast=["rubato 25,20 up"])
def a8_vault(s):
    st, ow = s.st, s.ow
    known = st.has("pip_known")
    yield from apart(s, everybody=True)
    if known:
        s.actor("rubato").look, s.actor("rubato").name = "pip_r", "Pip"
    yield from s.walk("player", "23,22")
    s.face("rubato", "player")
    s.face("player", "rubato")
    yield from s.talk("""
        | Eight pedestals stand in a circle. The air tastes of dust and old music.
        rubato| You came. ... Of course you came. You always come.
        rubato| Yours on the left, mine on the right?
    """)
    yield from s.walk("rubato", "28,11", wait=False)
    yield from s.walk("player", "19,11")
    spots = ["13,9", "16,9", "19,9", "13,14", "28,9", "31,9", "34,9", "34,14"]
    for i, (t, at) in enumerate(zip(("home", "ariamere", "meadowsong", "chorus", "embersong", "rondo", "canticle", "cadenza"), spots)):
        s.prop("v%d" % i, "chime:" + t, at, False)
        s.sfx(("note_up", "note_right", "note_down", "note_left")[i % 4])
        yield from s.wait(0.32)
    s.shake(0.8)
    s.sfx("harp")
    yield from s.talk("""
        | Eight Chimes. For the first time in twenty years they hang in one room. The floor begins to hum.
        | Words appear on the great door: *One of you may ask. The other may listen.*
        rubato| One. Of course only one. ... I have been waiting for this since I was six years old, {player}.
        rubato| And still, I will not simply take it. Not here. Not from you. One last duel, for the honour of opening it. Then nobody can ever say that it was stolen.
    """)
    r = yield from s.battle([rubato(s, 5, "Trillet", 3, crescendo=True, talks={"last": "The very last one! Sing, Magpix!"})], (), must=False, backdrop="ruins", music="boss", coins=0)
    s.music("ruins")
    if r == "win":
        yield from s.talk("""
            rubato:happy| Well fought. No excuses, no hay, no icy ridge. You were simply better.
            rubato| The honour is yours. Go on. Ask.
            ? You ask. It is your question. / We ask together.
        """)
        yield from s.talk("""
            rubato:surprised| ... You mean that. You really mean that.
        """)
    else:
        yield from s.talk("""
            rubato| I have won. I may ask.
            rubato:sad| And now I do not dare. Isn't that silly? Will you stand next to me? Please?
        """)
    yield from s.walk("rubato", "25,9", wait=False)
    yield from s.walk("player", "23,9")
    ow.player.dir = "up"
    s.face("rubato", "up")
    yield from s.talk("""
        rubato| *What happened to Ottilie Quill?*
        @sfx shield
        @shake 1.4
        @flash
        @wait 0.6
        | The Chimes answer. Not with a melody. With voices, very old and very clear, as if somebody were standing right next to you.
        @music refrain
    """)
    s.spawn("ottilie", "20,10", "right")
    s.spawn("alda", "28,10", "left")
    for w in ("ottilie", "alda"):
        s.actor(w).alpha, s.actor(w).fade = 150, 0
    yield from s.talk("""
        ottilie| Is it on? Alda, is it on? ... Good. My name is Ottilie Quill. I draw maps. This is for whoever comes here one day.
        ottilie| Last night the young conductor had the *Grand Metronome* built into the concert hall. She told everybody that it would only help to keep time. But I had drawn the cellar. I knew what was in the cellar.
        ottilie:sad| There was a Wildling in chains. The first singer. *Lyrawyn.* The machine ran on the eight Chimes, and it was going to *force* the Song to obey, one beat for everything that lives.
        ottilie| So I took the Chimes. In the middle of the concert, in front of everybody. And the machine broke. And the Song with it.
        alda| It was going to break anyway. You know that. If you had not done it, there would be nothing left today that *could* sing.
        ottilie| Tell that to the ones who lost somebody in the storm.
        alda:sad| I did tell them. They do not want to hear it. They want somebody to be to blame.
        ottilie| Then let it be me. If it helps them sleep. ... Seven Chimes to the Wardens, one each, so that nobody can ever use them all again. The eighth you take with you, across the sea.
        alda| And your boy? And his children, one day? They will hear that they come from a thief.
        ottilie:happy| Then I hope that one of them is stubborn enough to find this door.
        @wait 0.5
    """)
    yield from s.vanish("ottilie")
    yield from s.vanish("alda")
    s.sfx("harp")
    a = s.actor("rubato")
    if not known:
        yield from s.talk("""
            | Rubato has not moved the whole time. Then two white gloves go up to the mask and untie the ribbon.
        """)
        x, y = a.pixel()
        ow.puff(x, y - 40, 10)
        a.look, a.name = "pip_r", "Pip"
    s.face("rubato", "player")
    s.face("player", "rubato")
    if not known:
        yield from s.talk("""
            rubato:sad| ... Hello, {player}.
            ? PIP?! / I had a feeling.
        """)
        yield from s.talk("""
            rubato| My shoes were wet, there was straw in my ear, I fell down stairs that we do not have. I kept thinking: *now*. Now they will notice. And you brought me half a cake.
        """)
    yield from s.talk("""
        rubato:sad| She was no thief. She was the only one who... and they made up a rhyme about her. Eleven verses. I know them all by heart.
        | Then Pip cries, and laughs, both at once. It sounds like a very small orchestra tuning up.
        rubato:happy| Your grandmother believed her. When nobody else did. And you came with me into a hole in the ground because I wrote "please". It runs in the family, doesn't it?
    """)
    if st.has("B8_done"):
        yield from s.talk("""
            rubato| The young conductor... that was *Sordina*. She will have to hear this. Not as a reproach. She should know that somebody was there who wanted to stop it *for her*, too.
        """)
    else:
        yield from s.talk("""
            rubato| "The young conductor." Presto called somebody "the Maestra". If that is the same person, and she is looking for the Chimes again... then it is not over.
        """)
        s.flag("knows_sordina")
    yield from s.talk("""
        rubato| The Chimes belong with you. All of them. I would only keep polishing them.
        rubato:smirk| So the race is over. No more masks, no more cards. ... Well. Perhaps now and then a card.
    """)
    for t in list(st.memory.get("stolen", ())):
        st.memory["stolen"].remove(t)
        yield from s.chime(t)
    st.trophies.append("mask")
    yield from s.give("Aria Orb")
    st.set("A8_done")
    i = yield from s.ask("rubato", "So... may I come along? As me, this time? With the good team?", ["I thought you would never ask!", "Later, all right?"], 1, "happy")
    s.remove("rubato")
    who = st.memory.pop("away", "")
    st.companion = "pip" if i == 0 else who if who != "pip" else ""
    ow.new_friend()
    s.sfx("quest_done")
    yield from s.tell("*Pip* now fights with Rubato's team. You can invite her whenever you like.|Behind the round door a staircase leads into the deep: the *Undersong*. Nobody knows how far down it goes.")
    st.letters.append([clock.day_number(st.clock), "Mr. Quill", "Dear {player}, my daughter has told me everything. I have to admit something: I knew it. She climbs out of the window at night. I oil the hinges. Thank you for looking after her. And for my mother's name. - H. Quill", "Shining Star", 1])
