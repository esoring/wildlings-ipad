"""Story scripts. Each script is a generator yielding commands (see commands.py).

The rivalry arc:
  Willowbrook  - Rook picks the starter that beats yours and challenges you.
  Sunny Meadow - Rook is cocky, sure he is ahead.
  Mossveil     - Rook loses to Warden Ivy; the mysterious Vesper offers him "real power".
  Echo Caves   - Rook loses to you again and starts to crack.
  Volcano      - Rook now carries a shard-twisted Umbravex and treats his team harshly.
  Shadow Ruins - Vesper's ritual; Rook, bound by the Umbral Shard, fights you for real.
  Skyreach     - A redeemed Rook waits for one last, honest battle.
"""
from ..creature import Creature
from ..data.species import STARTER_LINES, RIVAL_COUNTER
from ..data.trainers import TRAINERS
from ..data.items import ITEMS

PROF = "Prof. Hawthorne"
ROOK = "Rook"
MOM = "Mom"
VESPER = "Vesper"


def say(msg, speaker=None):
    return ("say", msg, speaker)


def ask(msg, choices, speaker=None):
    return ("ask", msg, choices, speaker)


# ---------------------------------------------------------------------------
def new_game_intro(ow, npc=None):
    yield ("wait", 0.4)
    yield say("{player}! Wake up, sleepyhead! Today's the big day!", MOM)
    yield say("Professor Hawthorne is handing out Wildlings to new trainers this morning.\n\n"
              "Rook already ran over to the lab at sunrise, of course. That boy never could sit still.", MOM)
    yield say("The lab is just east of the house. Go on, go!\n\n"
              "(Arrow keys / WASD to move, Z or Space to talk, X or M for the menu, Shift to run.)", MOM)


def no_leave(ow, npc):
    yield ("face", "player", "down")
    yield say("Wait, {player}! Don't go into the tall grass without a Wildling of your own!", PROF)
    yield ("move", "player", "d")


def prof(ow, npc):
    st = ow.game.state
    if not st.has("got_starter"):
        yield from starter_sequence(ow)
        return
    if st.has("beat_rook5"):
        yield say("You saved Rook, and maybe all of Aldermere too. I couldn't be prouder.\n\n"
                  "They say Aetherion has been seen above Skyreach Summit. A true bond might reach it...", PROF)
    elif len(st.sigils) >= 4:
        yield say("Four Sigils! Rook... the Shadow Ruins... Please, bring him home.", PROF)
    else:
        caught = len(st.caught)
        yield say("Your Wilddex has %d Wildlings registered! Splendid.\n\n"
                  "Four Wardens guard Aldermere: Ivy in Mossveil Forest, Marlow at Port Saltmere, "
                  "Pyra on Cinder Volcano and Glacia at Frostpeak Pass." % caught, PROF)


def starter_sequence(ow):
    st = ow.game.state
    yield ("face_each_other", "prof")
    yield say("Ah, {player}! There you are. Rook has been pacing a hole in my lawn.", PROF)
    yield say("Welcome to the world of Wildlings! These creatures live everywhere in Aldermere - "
              "in tall grass, deep caves, even inside volcanoes.\n\n"
              "Some people battle with them, some study them. But the best trainers simply... trust them.", PROF)
    yield say("I have three Wildlings that need partners. Choose carefully - this one will be with you "
              "for the whole journey.", PROF)
    choice = yield ("starter",)
    st.starter = choice
    rival = RIVAL_COUNTER[choice]
    st.rival_starter = rival
    c = Creature(choice, 5)
    st.add_creature(c)
    yield ("sfx", "catch")
    yield say("{player} received %s!" % choice)
    yield ("face", "rook_town", "left")
    yield say("Then I'll take %s! It's got a type advantage over yours. Ha!" % rival, ROOK)
    yield say("C'mon, {player}! Let's see whose partner is better. Right here, right now!", ROOK)
    result = yield ("battle", "rook1", {"can_lose": True})
    if result == "win":
        yield say("What?! Beginner's luck, that's all! ...Okay, okay. You're not bad.", ROOK)
    else:
        yield say("Ha! Told you! I'm gonna be the greatest trainer Aldermere has ever seen!", ROOK)
    yield ("heal",)
    yield say("Splendid battle, both of you! Let me patch up your partners.", PROF)
    yield say("Take these. Bond Orbs let you befriend wild Wildlings - weaken them first, then throw!", PROF)
    yield ("give", "Bond Orb", 5)
    yield ("give", "Potion", 3)
    yield say("Your Wilddex will record every Wildling you see and catch. Earn the four Warden Sigils and "
              "show me how far a real bond can take you.", PROF)
    yield say("See you up north, slowpoke! I'm gonna get the first Sigil!", ROOK)
    yield ("move", "rook_town", "ruuuuuu")
    yield ("flag", "got_starter")
    yield ("flag", "beat_rook1") if result == "win" else ("flag", "lost_rook1")
    yield ("respawn",)


def rook_town(ow, npc):
    yield say("Took you long enough, {player}! The Prof's got Wildlings for us. Go talk to him already!", ROOK)


def rook_meadow(ow, npc):
    st = ow.game.state
    n = ow.npc("rook_meadow")
    if n and n.visible:
        n.dir = "down"
    yield ("exclaim", "rook_meadow")
    yield say("There you are, {player}! I already caught a Peeplet. What've you been doing, picking flowers?", ROOK)
    yield say("Let's see how much you've grown. Don't hold back!", ROOK)
    result = yield ("battle", "rook2")
    if result != "win":
        return
    yield say("Tch. Fine. You win this round.\n\n"
              "But the Grove Warden in Mossveil Forest is MY first Sigil. Don't even think about beating me there!",
              ROOK)
    yield ("move", "rook_meadow", "uu")
    yield ("flag", "beat_rook2")


def forest_vesper(ow, npc):
    yield say("...Ivy beat you twice, didn't she? Talent like yours shouldn't be wasted on losing, boy.", VESPER)
    yield say("I... I'll beat her next time. I just need more training.", ROOK)
    yield say("Training. How quaint. The Umbral Shard sleeping in the Shadow Ruins could give you power "
              "no Warden could match. All you'd have to do is... help me wake it.", VESPER)
    yield ("face", "vesper_forest", "down")
    yield say("Oh? We have company. Your little friend, I presume?\n\n"
              "Think about my offer, Rook. I'll be watching.", VESPER)
    yield ("flash", (40, 0, 60))
    yield ("hide", "vesper_forest")
    yield ("face", "rook_forest", "down")
    yield say("...What are you staring at? It's none of your business, {player}!", ROOK)
    yield say("So what if Ivy beat me? So what if you beat her first? I'll catch up. I ALWAYS catch up.", ROOK)
    yield ("move", "rook_forest", "luu")
    yield ("hide", "rook_forest")
    yield ("flag", "vesper1")


def rook_caves(ow, npc):
    yield ("exclaim", "rook_caves")
    yield say("{player}. Of course it's you. It's ALWAYS you.", ROOK)
    yield say("I trained for days in these caves. My team's tougher than ever. This time I win!", ROOK)
    result = yield ("battle", "rook3")
    if result != "win":
        return
    yield say("Again?! ...Why? Why can't I beat you?!", ROOK)
    yield say("...That woman, Vesper. She said she could make me stronger. Maybe I should stop being stubborn "
              "and listen to her.", ROOK)
    yield say("Rook, wait-", "{player}")
    yield say("Don't follow me.", ROOK)
    yield ("move", "rook_caves", "rrrr")
    yield ("flag", "beat_rook3")


def rook_volcano(ow, npc):
    yield ("exclaim", "rook_volcano")
    yield say("Heh. {player}. Look at me. Do you feel it? The heat isn't coming from the volcano.", ROOK)
    yield say("Vesper gave me a sliver of the Umbral Shard. My team's never been this strong. "
              "And look at THIS one - Umbravex. It doesn't flinch. It doesn't complain. It just WINS.", ROOK)
    yield say("Let's settle this. No more luck!", ROOK)
    result = yield ("battle", "rook4")
    if result != "win":
        return
    yield say("Not enough... Still not ENOUGH!", ROOK)
    yield say("And you! Useless! Get up! I gave you everything and you still lost!", ROOK)
    yield say("(Rook's partner whimpers and turns away from him...)")
    yield say("A sliver isn't enough. I need the whole Shard. Vesper's waiting at the Shadow Ruins... "
              "Stay out of my way, {player}.", ROOK)
    yield ("move", "rook_volcano", "uuu")
    yield ("flag", "beat_rook4")


def ruins_finale(ow, npc):
    st = ow.game.state
    if not st.has("beat_vesper"):
        yield ("face", "vesper_ruins", "right")
        yield ("exclaim", "vesper_ruins")
        yield say("So the little rival came after all. Too late. The ritual is nearly complete.", VESPER)
        yield say("Rook has bonded with the Shard. When it fully awakens, its power will flow to the one who "
                  "planted it - me. Your friend was only ever a key.", VESPER)
        yield say("Let me show you what true power looks like!", VESPER)
        result = yield ("battle", "vesper", {"boss": True})
        if result != "win":
            return
        yield say("Impossible... a child with no Shard...\n\n"
                  "No matter. The Shard has chosen him. Let's see if you can survive your own friend.", VESPER)
        yield ("flash", (40, 0, 60))
        yield ("flag", "beat_vesper")
    yield ("move", "player", "llllll")
    yield ("face", "player", "up")
    yield say("{player}... you shouldn't have come.", ROOK)
    yield say("Can you hear it? The Shard. It tells me I'm finally strong. That I don't need anyone. "
              "Not the Prof... not my team... not you.", ROOK)
    yield say("Ever since we were kids, you were always one step ahead. Today that ends!", ROOK)
    result = yield ("battle", "rook5", {"boss": True})
    if result != "win":
        return
    yield ("flash", (200, 120, 255))
    yield say("(A crack of light splits the Umbral Shard. It shatters into harmless dust...)")
    yield ("flag", "beat_rook5")
    yield say("...What... what have I been doing?", ROOK)
    yield say("I yelled at my partner. I pushed my team until they couldn't stand. All for a rock that "
              "whispered what I wanted to hear.", ROOK)
    yield say("You never needed a Shard, {player}. You just... believed in your Wildlings. I forgot how to do that.",
              ROOK)
    yield say("I'm sorry. And... thanks. For not giving up on me.", ROOK)
    yield say("Hey - the seal over the northern stairs is gone. That leads to Skyreach Summit.\n\n"
              "I'm gonna heal up my team and apologize to them properly. Meet me at the top, rival. "
              "One more battle - no Shards, no tricks.", ROOK)
    yield ("music", "victory")
    yield ("credits",)
    yield ("flag", "rook_left_ruins")
    yield ("hide", "rook_ruins")
    yield ("music", "ruins")


def rook_after(ow, npc):
    yield say("...", ROOK)


def heal_npc(ow, npc):
    yield say("Welcome, traveler. Rest a moment - the old shrine still holds a little light.", "Shrine Keeper")
    yield ("heal",)
    yield ("respawn",)
    yield say("Your Wildlings are restored. May the light guide you.", "Shrine Keeper")


def aetherion(ow, npc):
    yield say("A radiant Wildling gazes down at you. The wind itself seems to hold its breath...")
    yield say("Aetherion cries out!")
    result = yield ("wild", "Aetherion", 50, {"boss": True})
    if result == "caught":
        yield ("flag", "aetherion_done")
    elif result == "win":
        yield say("Aetherion soared into the clouds... It might return if you come back.")


def rook_summit(ow, npc):
    st = ow.game.state
    if st.has("beat_rook6"):
        yield say("Next time I'll win. Fair and square. That's a promise, rival!", ROOK)
        return
    yield say("Took you long enough! My team and I talked it out. Well... I talked. They mostly nibbled my hair.",
              ROOK)
    yield say("One more battle, {player}. No Shards. No tricks. Just us, like when we were kids.", ROOK)
    result = yield ("battle", "rook6", {"boss": True})
    if result != "win":
        return
    yield say("Ha... I lost. And it feels a hundred times better than winning with that Shard ever did.", ROOK)
    yield say("Hey. Thanks for being my rival. Let's keep pushing each other, okay?", ROOK)
    yield ("flag", "beat_rook6")


def blackout(ow):
    st = ow.game.state
    lost = st.money // 2
    yield say("{player} is out of usable Wildlings!")
    yield say("{player} dropped %d coins and hurried back to safety..." % lost)
    st.money -= lost
    mp, x, y = st.respawn
    yield ("warp", mp, x, y, "down")
    st.heal_party()
    yield say("Your Wildlings have been fully healed. Don't give up!")


def pickup(ow, item, n, flag):
    yield ("flag", flag)
    yield ("give", item, n)


# ---------------------------------------------------------------------------
def trainer_script(ow, npc, spotted):
    st = ow.game.state
    s = npc.spec
    tid = s["trainer"]
    t = TRAINERS[tid]
    speaker = "%s %s" % (t["cls"], t["name"]) if not s.get("leader") else t["name"]
    if spotted:
        yield ("exclaim", npc.id)
        yield ("approach", npc.id)
    yield ("face_each_other", npc.id)
    yield say(s.get("intro", "Let's battle!"), speaker)
    result = yield ("battle", tid, {"boss": bool(s.get("leader"))})
    if result != "win":
        return
    yield ("flag", "beat_" + tid)
    if s.get("leader"):
        yield ("sigil", s["sigil"])
        for item, n in s.get("reward", []):
            yield ("give", item, n)
        yield say(s.get("after", ""), speaker)
        yield ("call", ow.refresh_npcs)


def door_script(ow, kind, extra):
    st = ow.game.state
    if kind == "heal":
        yield say("Welcome to the Haven! We'll restore your Wildlings to full health.", "Haven Nurse")
        yield ("heal",)
        yield ("respawn",)
        yield say("Your Wildlings are fighting fit! We hope to see you again.", "Haven Nurse")
        choice = yield ask("Would you like to access your Storage Box?", ["Yes", "No"], "Haven Nurse")
        if choice == 0:
            yield ("box",)
    elif kind == "shop":
        yield say("Welcome! What can I get for you?", "Clerk")
        yield ("shop",)
        yield say("Thanks for shopping! Come again!", "Clerk")
    elif kind == "house" and extra == "home":
        yield say("Welcome home, {player}! You look exhausted. Have a little rest.", MOM)
        yield ("heal",)
        yield ("respawn",)
        if st.has("beat_rook5"):
            yield say("The whole village is talking about you and Rook. I'm so proud of you both.", MOM)
        else:
            yield say("All better! Don't forget to call your mother once in a while!", MOM)
    elif kind == "house":
        from .overworld import HOUSE_TEXT
        yield say(HOUSE_TEXT.get(extra, "Nobody's home."))
    elif kind == "lab":
        yield say("The lab door is locked. A note reads:\n\"Out front! - Prof. Hawthorne\"")


SCRIPTS = {
    "prof": prof, "rook_town": rook_town, "no_leave": no_leave, "rook_meadow": rook_meadow,
    "forest_vesper": forest_vesper, "rook_caves": rook_caves, "rook_volcano": rook_volcano,
    "ruins_finale": ruins_finale, "rook_after": rook_after, "heal_npc": heal_npc, "aetherion": aetherion,
    "rook_summit": rook_summit,
}
