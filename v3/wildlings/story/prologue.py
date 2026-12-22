"""The Night Ferry: a letter, a thief on the mast, a first friend, and the morning in Prelude."""
from .. import encounters
from . import Quest

P = Quest("P", "The Night Ferry", "P", blurb="Grandma Alda's music box has to go home to Lirien. Somebody else would like to have it, too.")


@P.step("Talk to Captain Brine at the helm.", at="ferry:17,20", base="ferry", cast=["captain 17,20 down"])
def letter(s):
    s.ow.dark = s.ow.dark_goal = 1.0
    s.ow.player.dir = "left"
    s.st.add_item("Music Box")
    yield from s.wait(0.4)
    yield from s.note("My dear {player},", "if you are reading this, you are old enough for an adventure, and I am too old to forbid it.",
                      "The music box lay next to my bed for twenty years. It does not belong here. Please take it to Lirien, where the sea sounds the way it should. *Bring it home.*",
                      "And if you meet a thief on the way: be kind.", "Your Grandma Alda")
    s.ow.dark_goal = 0.0
    yield from s.wait(1.4)
    yield from s.talk("""
        | Night on the old ferry *Andantino*. The others are asleep. Only the ropes are talking.
        | You hold the music box under your arm, wrapped in brown paper. Lirien cannot be far now.
    """)
    s.ow.banner = ["The Night Ferry", "Somewhere at sea", 0.0, None]


@P.step("Talk to Captain Brine at the helm.", on="talk captain", at="ferry:17,20", base="ferry", cast=["captain 17,20 down"])
def helm(s):
    i = yield from s.talk("""
        captain:happy| Can't sleep, little sailor? Neither can I. Which is lucky, because I am steering.
        ? How long until Lirien? / What is in those crates?
    """)
    if i == 0:
        yield from s.talk("""
            captain| When the moon touches the water, we are halfway. When the gulls start to complain, we are there.
            captain:happy| Sailors have no clocks. We have moods.
        """)
    yield from s.talk("""
        captain| Those crates over there? Three young Wildlings for Professor Linden in Prelude. They are travelling alone for the first time. Like you.
        captain| One of them has been sneezing since we left. I hear it whenever there is a spark.
        captain:happy| Go and say good night to them. It is good for them to hear a voice. For you as well.
    """)


@P.step("Say good night to the three in the crates.", at="ferry:19,20", on="step 19,20,1", base="ferry", cast=["captain 17,20 down"])
def thief(s):
    ow = s.ow
    yield from s.walk("player", "19,19")
    ow.player.dir = "right"
    yield from s.talk("""
        | Three pairs of eyes shine between the boards. Somebody sneezes. For a moment the crate is lit from inside.
        @sfx step_wood
        @wait 0.5
        | ... Something creaks. Not the crate. Above you.
        @dark 0.45
        @music off
    """)
    ow.player.dir = "up"
    s.emote("player")
    s.spawn("rubato", "17,16", "down", keep=True)
    r = s.actor("rubato")
    r.hidden = True
    yield from s.cam("17,15")
    gx, gy = r.pixel()
    ow.puff(gx, gy - 30, 16)
    r.hidden = False
    r.hop = 0.34
    s.sfx("jump")
    s.music("duel")
    ow.dark_goal = 0.0
    yield from s.wait(0.7)
    s.pose("rubato", "wave", 1.2)
    yield from s.talk("""
        rubato:happy| Good evening! No, please, do not get up. Oh. You *are* up. What a pity, I had such a nice sentence ready.
        captain:surprised| Who is up in my mast?!
        rubato| Nobody any more. Now somebody is on your deck. That is much more elegant.
        @cam off
        rubato:smirk| *Rubato*, phantom thief. Stolen time, borrowed treasure. And you must be the grandchild with the music box.
        ? What do you want with it? / Hands off!
    """)
    yield from s.talk("""
        rubato| I only want to borrow it. For approximately ever.
    """)
    s.critter("magpix", "Magpix", "18,16")
    ow.puff(*s.actor("magpix").pixel(), 8)
    s.sfx("poof")
    yield from s.wait(0.3)
    yield from s.talk("""
        rubato| Magpix, the parcel, if you please. Politely!
        @shake 0.9
        @sfx splash
        @wait 0.5
        captain:surprised| Hold tight! Big one from starboard!
        @shake 0.6
        @sfx break
    """)
    ow.puff(21 * 32 + 16, 20 * 32, 18)
    for k, (sp, at) in enumerate((("Emberkit", "20,17"), ("Puddlet", "21,18"), ("Sproutle", "20,19"))):
        s.critter("st%d" % k, sp, at)
        s.actor("st%d" % k).hop = 0.34
    ow.player.dir = "right"
    yield from s.wait(0.6)
    yield from s.talk("""
        captain:sad| The crates! The little ones are out!
        rubato:surprised| That was not me. That was the sea. The sea has no manners.
        | The three stand on the wet planks and look from the thief to you. Then they look only at you.
    """)
    from ..scenes.starter import NAMES, Choose
    name = yield from s.scene(Choose(s.game))
    k = NAMES.index(name)
    s.remove("st%d" % k)
    from ..creature import Creature
    c = Creature(name, 6, rare=False, luck=6)
    c.mark = "partner"
    c.pot = [max(p, 8) for p in c.pot]
    c.bond = max(c.bond, 60)
    s.st.starter = name
    s.st.add_creature(c, "The Night Ferry")
    ow.new_leader()
    s.sfx("caught")
    yield from s.tell("*%s* runs across the deck and stands in front of you. As if it had always stood there." % name)
    yield from s.talk("""
        rubato:happy| A duel? By moonlight? At sea? Oh yes, please! I even brought the moon.
    """)
    s.st.set("met_rubato")
    t = encounters.team("Rubato", "rubato", [("Magpix", 0)], 5, ai=1)
    r = yield from s.battle([t], must=False, backdrop="sea", coins=0)
    s.music("duel")
    if r == "win":
        yield from s.talk("""
            rubato:surprised| Ha! The first night, and already a crease in my cape!
            rubato:happy| You two are good. You do not know it yet. That is the best moment to meet somebody.
        """)
    else:
        yield from s.talk("""
            rubato:happy| You fight like somebody doing it for the very first time. Which you are! I loved every second.
        """)
    yield from s.talk("""
        rubato:smirk| And while you were looking at my charming Magpix...
        @sfx swap
        | Rubato swings a brown paper parcel through the air and jumps onto the railing.
    """)
    yield from s.walk("rubato", "17,19", run=True)
    s.hop("rubato")
    yield from s.talk("""
        rubato:happy| ... I borrowed yours! Good night, Lirien! Good night, little sailor! Good night, mu...
        @wait 0.5
        rubato:surprised| This is only the paper.
        | You are still holding the music box. It seems to have slipped out of its wrapping all by itself.
        rubato:happy| The *paper*! Hahaha! One to nil for you! I have not had so much fun since that business with the cathedral bell!
        @pose rubato wave 1.2
        rubato:smirk| We are going to see a lot of each other. Keep it safe for me. Oh, and: happy birthday, whenever it is.
    """)
    yield from s.vanish("magpix")
    s.sfx("jump")
    s.hop("rubato")
    yield from s.wait(0.2)
    yield from s.poof("rubato")
    s.sfx("splash")
    s.st.score = [1, 0]
    yield from s.wait(0.5)
    s.music(None)
    yield from s.talk("""
        captain:surprised| Overboard! Straight over my railing! ... No. That rascal has a *glider*.
        | A paper rose is lying on the deck. It smells a little of glue.
        @wait 0.3
        captain:happy| Well, look at that. The other two are back in their crate, but this one won't leave your side.
        captain| I know that look. It has chosen. Keep it. I will explain it to the professor. Or you will. Better you.
    """)
    yield from s.fade(kind="fade", time=0.8, hold=0.7)
    s.st.clock = 1440.0 + 7 * 60 + 40
    yield from s.warp("world:33,69", "right")
    ow.time_jump()


@P.step("Follow Uncle Basil to his house in Prelude.", at="@prelude/home", base="world", cast=["basil 36,69 left"], hide=["pip"])
def ashore(s):
    yield from s.wait(0.9)
    s.emote("basil", "!")
    yield from s.approach("basil", "player")
    yield from s.talk("""
        basil:happy| {player}! There you are! Let me look at you. Alda's nose. Alda's walk. Are you hungry? Of course you are hungry!
        basil| I am your Uncle Basil. I was a ship's cook for thirty years. Now I only cook for Prelude, and Prelude does not even get seasick.
        basil:surprised| And who is this? You were on that ferry for one night, and you come back with a {starter}?
    """.replace("{starter}", s.st.starter or "Wildling"))
    yield from s.talk("""
        basil| A masked thief, a duel, and a paper rose. Hm. Hm! In my day we got seasick and that was that.
        basil:happy| Breakfast is on the stove! My house is the one behind the big trees, up on the left. The golden arrow at the edge of your eyes shows you the way. That is what I call it, anyway.
        | *Walk* with the direction keys, *run* with the run key. The *A* button talks, looks and picks up.
    """)
    yield from s.walk("basil", "39,66", run=True)
    yield from s.vanish("basil")


@P.step("Follow Uncle Basil to his house in Prelude.", at="@prelude/home", on="enter prelude/home", base="prelude/home", cast=["basil 5,5 left"], hide=["pip"])
def breakfast(s):
    yield from s.wait(0.5)
    yield from s.approach("basil", "player")
    yield from s.talk("""
        basil:happy| In you come! Shoes off, no, shoes on, the floor is cold. Sit, eat, tell!
        | There are pancakes with honey. For your partner as well. It eats four. You eat five.
        basil| So this is the famous music box. Alda wound it up every evening. You could hear it as far as the pond. The Croakles still know the tune.
        basil:sad| She left twenty years ago, in the autumn after the great storm. She never said why. She only took that box.
        basil| If anybody knows what it means, it is *Professor Linden*. The laboratory is right across the square. And you owe her an explanation for a missing Wildling, too.
        basil| Your bed is over there. Whenever you are tired, you are at home here. That is not a phrase. That is a bed.
    """)
    yield from s.give("Honey Drop", 5)
    yield from s.coins(400)
    yield from s.talk("""
        basil:happy| Pocket money! Do not spend all of it on orbs. Spend some of it on cake.
    """)


@P.step("Talk to Professor Linden in her laboratory in Prelude.", on="talk linden", hide=["pip"])
def professor(s):
    st = s.st
    sp = st.starter or "Emberkit"
    others = [n for n in ("Emberkit", "Puddlet", "Sproutle") if n != sp]
    yield from s.talk("""
        linden| One moment, please. Four hundred and ten, four hundred and eleven... Now it has moved. Emil! Start again!
        linden:happy| You are the young person from the ferry! Captain Brine has sent me two Wildlings, one apology and three pages about a thief on the mast.
    """)
    yield from s.talk("""
        linden| The %s and the %s are asleep in the back. And your %s... ah. No. Look at that. It stands with its back to me. It is guarding *you*.
        linden:happy| Then the matter is settled. One cannot be given a Wildling. One is chosen.
    """ % (others[0], others[1], sp))
    yield from s.talk("""
        linden| Every Wildling carries a small piece of melody. All of them together are the *Song*. It turns the seasons, from quarter to quarter, like voices in a round.
        linden:sad| Twenty years ago it broke. We call that night the *Great Dissonance*. Since then it is mending. Slowly. We are missing something.
        linden| May I see the music box?
        @sfx musicbox
        @wait 1.2
        | Four notes, and then a pause, as if somebody else were to go on. The professor becomes very quiet. Then she turns the box over and presses on a small wooden flower.
        linden:surprised| A false bottom. Oh, Alda. You sly old fox.
    """)
    from ..scenes.moments import ChimeWon
    st.set("alda_chime")
    yield from s.scene(ChimeWon(s.game, "home"))
    yield from s.talk("""
        linden:surprised| There are eight *Chimes*. They are what the land is tuned to. Seven are kept by the Wardens. The eighth has been lost since that night. So everybody thought.
        linden| So your thief was not after a music box. Somebody is collecting the Chimes. And somebody knew more about this one than all of us.
        linden:happy| Your grandmother was the first champion of Lirien. She earned every Chime in an honest duel. I believe you should do the same, {player}. Before somebody else does it dishonestly.
        linden| The Wardens lend their Chime to whoever beats them. You will need friends for that. Many friends. Here.
    """)
    yield from s.give("Bond Orb", 12)
    yield from s.talk("""
        linden| Wild ones roam everywhere. Walk up to one, and it will want to know who you are. Tire it out a little, then hold out an orb. If it likes you, it will come along.
        linden| A sleeping, frozen or dizzy one is easier to win over. And if you come up *from behind*, it is surprised.
        linden:happy| I have put a *Wildex* into your menu. It writes along by itself. Please fill it. I have been counting for eleven years, and they never hold still for me!
    """)


@P.step("Somebody is running across the square...", at="@prelude/lab", base="prelude/lab", hide=["pip"])
def pip(s):
    ow = s.ow
    st = s.st
    if ow.area.name != "prelude/lab":
        yield from s.warp("9,8", "up")
    s.spawn("pip", "8,9", "up", keep=True)
    s.sfx("door")
    yield from s.wait(0.2)
    s.emote("pip", "!")
    yield from s.approach("pip", "player", run=True)
    yield from s.talk("""
        pip:happy| Professor! Professor, is it true?! A thief! On the ferry! With a CAPE?!
        pip:surprised| Oh! You are... you are {player}! You were THERE! Hello! I am Pip! Pip Quill, from the map house next door! I draw maps! I talk fast when I am excited! I am excited!
        linden:happy| Breathe, Pip.
        pip| Right. Breathing. *Hff.* So. What did he look like? Tall? Mysterious? Would you say... dashing?
        ? Very dashing. / Like somebody in curtains. / Mostly he was loud.
    """)
    yield from s.talk("""
        pip:happy| I KNEW it. I mean, I did not know it. How should I know it. I was asleep. Here. In bed.
        pip| Listen, I have made something for you. My own map of Lirien! It is not quite finished. To be precise, it is empty. But look, it is magic paper from my grandma's time: wherever you walk, it draws itself!
    """)
    yield from s.give("Lirien Map")
    st.set("map")
    yield from s.talk("""
        pip:happy| You do the walking, I do the drawing. You get the blisters, I get the fame. Deal?
        | Open the *map* at any time with the map key, or from the menu.
    """)
    s.emote("linden", "!")
    yield from s.talk("""
        linden:surprised| {player}. This card was stuck to my window just now. On the *outside*. We are on the first floor.
        paper| To the Tide Warden of Ariamere. When the lake counts three stars, I shall borrow your Chime. Kindly do not wait up. - Rubato
        pip| "Kindly"! Did you hear? He is so *polite*!
        linden| That is not all. *Tamsin* of the Rangers has written. In the forest north of here, whole valleys have fallen silent. The Wildlings in them are turning grey. She needs somebody with a good heart and good shoes.
        linden| And in Ariamere there is a young musician called *Orrin*. He claims that the lost verses of the Song can still be found, if one only listens in the right places. Everybody thinks he is dreaming.
        linden:happy| Three roads, {player}. Take whichever you like first, and change whenever you want to. The journal keeps track of everything.
    """)
    st.set("friend_pip")
    i = yield from s.ask("pip", "Can I... could I come along? A bit? I am not a great fighter. But I find things! And two in a team are better than one, everybody says so!", ["Yes, come along!", "Maybe later"], 1, "happy")
    if i == 0:
        s.st.companion = "pip"
        yield from s.talk("""
            pip:happy| YES! I mean: good. Professional. I will just fetch my pencils. All of them.
            | Pip travels with you now and *fights by your side*. If you would like to be alone for a while, simply talk to her.
        """)
    else:
        yield from s.talk("""
            pip| No problem! I have a lot to draw anyway. If you want company, I am at the map house. Or on its roof.
        """)
    yield from s.vanish("pip")
    st.set("prologue_done")
    ow.new_friend()
    st.journal.append(["note", int(st.clock)])
    s.sfx("quest_done")
    yield from s.tell("*Three stories* are open to you now. Play them in any order you like, and leave one for another whenever you want to.|You can choose what to follow in the *journal*.")
