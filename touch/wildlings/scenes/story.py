"""Story scripts. Each script is a generator yielding commands (see commands.py).

The rivalry arc (Wildlings 2.0):
  Willowbrook   - Rook picks the starter that beats yours and challenges you.
  Sunny Meadow  - Rook is cocky, sure he is ahead.
  Mossveil      - After losing to you twice, Rook meets Vesper, who offers him "real power".
  Brightwater   - With two Sigils each, Rook challenges you in the city and loses again.
  The lowlands  - The Eclipse Circle drains the Mire Stone (Admin Nyx), builds an Eclipse Engine in
                  Ironridge (Admin Corvin) and digs up a sliver of the Umbral Shard in the desert.
  Volcano       - Rook now carries that sliver and a shard-twisted Umbravex.
  Aurora City   - Vesper's Eclipse Tower drinks light from the sky; you stop her there.
  Shadow Ruins  - Vesper's ritual; Rook, bound by the Umbral Shard, fights you for real.
  Skyreach      - A redeemed Rook waits for one last, honest battle.
  Post-game     - Solarion at the Sun Shrine (by day) and Noctyra at the Star Dome (by night).
"""
from ..creature import Creature
from ..data.species import STARTER_LINES, RIVAL_COUNTER
from ..data.trainers import TRAINERS
from ..data.items import ITEMS
from ..settings import DIRS

PROF = "Prof. Hawthorne"
ROOK = "Rook"
MOM = "Mom"
VESPER = "Vesper"
NURSE = "Haven Nurse"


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
              "(Tap where you want to go, or use the D-pad. Tap people to talk to them. MENU opens the menu, "
              "and RUN makes you run.)", MOM)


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
                  "They say Aetherion has been seen above Skyreach Summit. And the museum's old map marks a Sun "
                  "Shrine and a Star Dome... A true bond might reach their guardians too.", PROF)
    elif len(st.sigils) >= 5:
        yield say("Five Sigils! The Ranger Gate north of Brightwater will let you through now.\n\n"
                  "Rook went that way too. Please... look out for him.", PROF)
    else:
        caught = len(st.caught)
        yield say("Your Wilddex has %d Wildlings registered! Splendid.\n\n"
                  "Eight Wardens guard Aldermere. Juno, Ivy, Marlow, Forge and Sahra live in the lowlands - "
                  "challenge them in any order you like. They grow stronger with every Sigil you earn." % caught,
                  PROF)
        yield say("Pyra, Glacia and Lyra wait beyond the Ranger Gate up north. The rangers only open it for "
                  "trainers with five Sigils.", PROF)


def starter_sequence(ow):
    st = ow.game.state
    yield ("face_each_other", "prof")
    yield say("Ah, {player}! There you are. Rook has been pacing a hole in my lawn.", PROF)
    yield say("Welcome to the world of Wildlings! These creatures live everywhere in Aldermere - "
              "in tall grass, city parks, deep caves, even inside volcanoes.\n\n"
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
    yield say("And this is a Region Map. Every place you visit is drawn onto it. Open it from the menu or "
              "press MAP.", PROF)
    yield ("give", "Region Map", 1)
    yield say("Brightwater City lies north, past the meadow and the forest. From there, roads lead to every "
              "corner of Aldermere. Earn the Wardens' Sigils and show me how far a real bond can take you.", PROF)
    yield say("See you in Brightwater, slowpoke! The first Sigil is mine!", ROOK)
    yield ("move", "rook_town", "ruuuuuu")
    yield ("flag", "got_starter")
    yield ("flag", "beat_rook1") if result == "win" else ("flag", "lost_rook1")
    yield ("respawn",)


def rook_town(ow, npc):
    yield say("Took you long enough, {player}! The Prof's got Wildlings for us. Go talk to him already!", ROOK)


def rook_meadow(ow, npc):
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
              "But I'm heading to Brightwater City. Every Warden in Aldermere is gonna know my name!", ROOK)
    yield ("move", "rook_meadow", "uu")
    yield ("flag", "beat_rook2")


def _clear_steps(ow, npc_id, *options):
    """The first step string (e.g. "luu") that keeps the NPC off the player's tile, and off the
    follower's too where one of the options allows it."""
    n = ow.npc(npc_id)
    me, pet = (ow.player.x, ow.player.y), (ow.follower.x, ow.follower.y)

    def tiles(steps):
        x, y, out = n.x, n.y, set()
        for c in steps:
            dx, dy = DIRS[{"u": "up", "d": "down", "l": "left", "r": "right"}[c]]
            x, y = x + dx, y + dy
            out.add((x, y))
        return out
    for avoid in ({me, pet}, {me}):
        for steps in options:
            if not avoid & tiles(steps):
                return steps
    return options[0]


def forest_vesper(ow, npc):
    # Runs when you step into their clearing from either side, or talk to one of them.
    yield ("face", "vesper_forest", "right")
    yield ("face", "rook_forest", "left")
    yield say("...Lost to that child again, didn't you? Talent like yours shouldn't be wasted on losing, boy.",
              VESPER)
    yield say("I'll beat {player} next time. I just need more training.", ROOK)
    yield say("Training. How quaint. The Umbral Shard sleeping in the Shadow Ruins could give you power "
              "no Warden could match. All you'd have to do is... help me wake it.", VESPER)
    yield ("face_each_other", "vesper_forest")
    yield say("Oh? We have company. Your little friend, I presume?\n\n"
              "Think about my offer, Rook. When you are ready, the Eclipse Circle will find you.", VESPER)
    yield ("flash", (40, 0, 60))
    yield ("hide", "vesper_forest")
    yield ("face_each_other", "rook_forest")
    yield say("...What are you staring at? It's none of your business, {player}!", ROOK)
    yield say("So what if you beat me twice? I'll catch up. I ALWAYS catch up.\n\n"
              "Brightwater is just north of here. See you there - if you can keep up!", ROOK)
    yield ("move", "rook_forest", _clear_steps(ow, "rook_forest", "luu", "ulu"))
    yield ("hide", "rook_forest")
    yield ("flag", "vesper1")


def gate_block(ow, npc):
    st = ow.game.state
    yield ("face", "player", "up")
    yield say("Hold it! The road north climbs Cinder Volcano. It's far too dangerous for new trainers.\n\n"
              "Come back when you have five Warden Sigils. You have %d." % len(st.sigils), "Ranger")
    yield ("move", "player", "d")


def _beside_player(ow, npc_id):
    """Put an NPC on a free tile next to the player (preferring the one in front), facing each other."""
    p = ow.player
    order = [p.dir] + [d for d in ("up", "left", "right", "down") if d != p.dir]
    for d in order:
        dx, dy = DIRS[d]
        for dist in (3, 2, 1):
            x, y = p.x + dx * dist, p.y + dy * dist
            ok = all(ow.map.walkable(p.x + dx * k, p.y + dy * k, ow.game.state.flags) and
                     not ow.occupied(p.x + dx * k, p.y + dy * k) for k in range(1, dist + 1))
            if ok and (ow.follower.x, ow.follower.y) != (x, y):
                n = ow.npc(npc_id)
                n.place(x, y)
                n.dir = {"up": "down", "down": "up", "left": "right", "right": "left"}[d]
                n.visible = True
                return n, d, dist
    n = ow.npc(npc_id)
    return n, None, 0


def rook_city(ow, npc):
    yield ("flag", "rook_city_on")
    if npc is None:
        # he runs up to you; for a rematch you talk to him, so he is already beside you
        n, d, dist = _beside_player(ow, "rook_city")
        if d:
            yield ("face", "player", d)
            if dist > 1:
                yield ("move", "rook_city", {"up": "d", "down": "u", "left": "r", "right": "l"}[d] * (dist - 1))
    yield ("exclaim", "rook_city")
    yield ("face_each_other", "rook_city")
    yield say("{player}! Two Sigils, huh? Same as me. Guess the Wardens here go easy on everybody.", ROOK)
    yield say("I've been training every single day. No more 'beginner's luck'. Let's go!", ROOK)
    result = yield ("battle", "rook3")
    if result != "win":
        return
    yield say("Again?! ...Why? Why can't I beat you?!", ROOK)
    yield say("...That woman in the forest. Vesper. She said she could make me stronger. Maybe I should stop "
              "being stubborn and listen to her.", ROOK)
    yield say("Rook, wait-", "{player}")
    yield say("Don't follow me.", ROOK)
    yield ("flag", "beat_rook3")
    yield ("flash", (40, 0, 60))
    yield ("hide", "rook_city")


def nyx(ow, npc):
    yield ("exclaim", "nyx")
    yield ("face_each_other", "nyx")
    yield say("A kid? Out here? How did you get past my grunts?", "Nyx")
    yield say("I'm Nyx, Admin of the Eclipse Circle. This bog sits on a Mire Stone, and its essence powers our "
              "Eclipse Engines. Ivy's precious marsh can rot for all I care.", "Nyx")
    yield say("Now run home before you get your boots dirty!", "Nyx")
    result = yield ("battle", "nyx", {"boss": True})
    if result != "win":
        return
    yield say("Tch! Fine, keep your stinking swamp. The essence we already pumped is on its way to Ironridge.",
              "Nyx")
    yield say("And you'll never stop what Lady Vesper is building there!", "Nyx")
    yield ("flash", (40, 0, 60))
    yield ("flag", "beat_nyx")
    yield ("hide", "nyx")
    yield say("(The Eclipse grunts abandon their pumps and flee. Ivy in Fernhollow will want to hear about "
              "this!)")


def corvin(ow, npc):
    yield ("exclaim", "corvin")
    yield ("face_each_other", "corvin")
    yield say("Who let a child into my Ironworks? Do you have any idea what you're looking at?", "Corvin")
    yield say("The Eclipse Engine. It drinks light - from lamps, from fires, from the sky itself. "
              "We're building a bigger one in Aurora City. When they're both running, the Umbral Shard will wake.",
              "Corvin")
    yield say("I'm Corvin, Admin of the Eclipse Circle. And you're scrap metal!", "Corvin")
    result = yield ("battle", "corvin", {"boss": True})
    if result != "win":
        return
    yield say("My engine... my beautiful engine...\n\nIt doesn't matter. The plans are already in Aurora City. "
              "Lady Vesper's tower will finish the job!", "Corvin")
    yield ("flash", (40, 0, 60))
    yield ("flag", "beat_corvin")
    yield ("hide", "corvin")
    yield say("(The Eclipse grunts guarding the east road scatter. The way to the Dunesea Desert is open!)")


def digchief(ow, npc):
    yield ("exclaim", "digchief")
    yield ("face_each_other", "digchief")
    yield say("Another busybody? The name's Brask, Dig Chief of the Eclipse Circle.", "Brask")
    yield say("We dug up a sliver of the Umbral Shard right here, buried under the sand for a thousand years. "
              "Lady Vesper sent it north to a promising young trainer. Spiky hair. Real angry.", "Brask")
    result = yield ("battle", "digchief", {"boss": True})
    if result != "win":
        return
    yield say("Dig all you want, kid. The sliver's gone, and so's your friend.", "Brask")
    yield ("flash", (40, 0, 60))
    yield ("flag", "dig_done")
    yield ("hide", "digchief")


def rook_volcano(ow, npc):
    yield ("show", "rook_volcano")
    n, d, dist = _beside_player(ow, "rook_volcano")
    if d:
        yield ("face", "player", d)
    yield ("exclaim", "rook_volcano")
    yield ("face_each_other", "rook_volcano")
    yield say("Heh. {player}. Look at me. Do you feel it? The heat isn't coming from the volcano.", ROOK)
    yield say("Vesper gave me a sliver of the Umbral Shard. My team's never been this strong. "
              "And look at THIS one - Umbravex. It doesn't flinch. It doesn't complain. It just WINS.", ROOK)
    yield say("Let's settle this. No more luck!", ROOK)
    result = yield ("battle", "rook4", {"boss": True})
    if result != "win":
        return
    yield say("Not enough... Still not ENOUGH!", ROOK)
    yield say("And you! Useless! Get up! I gave you everything and you still lost!", ROOK)
    yield say("(Rook's partner whimpers and turns away from him...)")
    yield say("A sliver isn't enough. I need the whole Shard. Vesper's waiting at the Shadow Ruins... "
              "Stay out of my way, {player}.", ROOK)
    yield ("flag", "beat_rook4")
    yield ("flash", (40, 0, 60))
    yield ("hide", "rook_volcano")


def vesper_tower(ow, npc):
    yield ("exclaim", "vesper_t")
    yield say("So you're the one who keeps breaking my toys. The marsh. The Ironworks. My dig site.", VESPER)
    yield say("Do you know what the Engines are for? They drink light, and the Umbral Shard feeds on the darkness "
              "they leave behind. When it wakes, its power will answer to the one who planted it. Me.", VESPER)
    yield say("Your friend Rook is already waiting at the Shadow Ruins. He thinks the Shard will make him strong. "
              "It will - for exactly as long as I need him.", VESPER)
    result = yield ("battle", "vesper1", {"boss": True})
    if result != "win":
        return
    yield say("Hmph. The tower was only a tool. The ritual begins at the Shadow Ruins, with or without it.",
              VESPER)
    yield say("Come if you like. You can watch your friend become my key.", VESPER)
    yield ("flash", (40, 0, 60))
    yield ("flag", "beat_vesper1")
    yield ("hide", "vesper_t")
    yield say("(The Eclipse Engine sputters and goes dark. Outside, the guards on the north road flee!)")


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
        yield say("Child, wait! Your Wildlings are spent. Here - water from the shrine spring. "
                  "Go and bring that boy back!", "Shrine Keeper")
        yield ("heal",)
        yield say("(Your Wildlings are fully restored!)")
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
    result = yield ("wild", "Aetherion", 60, {"boss": True})
    if result == "caught":
        yield ("flag", "aetherion_done")
    elif result == "win":
        yield say("Aetherion soared into the clouds... It might return if you come back.")


def solarion(ow, npc):
    st = ow.game.state
    if st.phase != "day":
        yield say("The golden statue's eyes glint faintly... The shrine seems to be waiting for the sun to stand "
                  "high in the sky.")
        return
    yield say("The noon sun blazes over the shrine. A golden Wildling descends, wreathed in light!")
    result = yield ("wild", "Solarion", 60, {"boss": True})
    if result == "caught":
        yield ("flag", "solarion_done")
    elif result == "win":
        yield say("Solarion rose back into the sun... It may return at another noon.")


def noctyra(ow, npc):
    st = ow.game.state
    if st.phase not in ("night", "dusk"):
        yield say("A faint shimmer hangs below the telescope... It seems to be waiting for the night sky.")
        return
    yield say("Starlight pours through the open dome and takes the shape of a Wildling!")
    result = yield ("wild", "Noctyra", 60, {"boss": True})
    if result == "caught":
        yield ("flag", "noctyra_done")
    elif result == "win":
        yield say("Noctyra scattered into a thousand stars... It may gather again another night.")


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


# ---------------------------------------------------------------------------
# indoors
def haven_nurse(ow, npc):
    yield say("Welcome to the Haven! We'll restore your Wildlings to full health.", NURSE)
    yield ("heal",)
    yield ("respawn",)
    yield say("Your Wildlings are fighting fit! The PC over there connects to your Storage Box.", NURSE)


def clerk(ow, npc):
    place = npc.spec.get("place") if npc else None
    yield say("Welcome! What can I get for you?", "Clerk")
    yield ("shop", place)
    yield say("Thanks for shopping! Come again!", "Clerk")


def home_mom(ow, npc):
    st = ow.game.state
    yield say("Welcome home, {player}! You look exhausted. Have a little rest.", MOM)
    yield ("heal",)
    yield ("respawn",)
    if st.has("beat_rook5"):
        yield say("The whole village is talking about you and Rook. I'm so proud of you both.", MOM)
    elif st.has("beat_rook3"):
        yield say("Rook's mother says he hasn't written in weeks... If you see him, tell him to call home.", MOM)
    else:
        yield say("All better! Don't forget to call your mother once in a while!", MOM)


def station_master(ow, npc):
    st = ow.game.state
    who = "Station Master"
    if st.bag.get("Skyglider"):
        yield say("Enjoy your Skyglider! Open the Region Map and choose FLY to travel to any town you've been to.",
                  who)
        return
    if len(st.sigils) < 2:
        yield say("Welcome to Brightwater Station! Our Skyglider rentals are for trainers with two Sigils or more. "
                  "You have %d. Come back soon!" % len(st.sigils), who)
        return
    yield say("Two Sigils! You qualify for a Skyglider. It folds up small enough to fit in your bag.", who)
    yield ("give", "Skyglider", 1)
    yield say("Open the Region Map and choose FLY to travel to any town or city you've visited before. "
              "Happy flying!", who)


def pc(ow, npc):
    yield say("{player} switched on the PC. The Storage Box opened.")
    yield ("box",)


def tv(ow, npc):
    st = ow.game.state
    news = [("beat_rook5", "'...and the strange purple lights over the Shadow Ruins are gone. Experts are "
                           "baffled. In other news: a record number of Fluffins hatched this spring!'"),
            ("beat_vesper1", "'BREAKING: The Eclipse Tower in Aurora City has gone dark! Witnesses saw a young "
                             "trainer leave the building.'"),
            ("gate_open", "'The Ranger Gate north of Brightwater reports more trainers than ever heading for "
                          "Cinder Volcano.'"),
            ("beat_corvin", "'Ironridge workers return to the Ironworks after mysterious occupiers fled.'"),
            ("beat_nyx", "'Mirewood Marsh is recovering. Grove Warden Ivy thanks an unnamed young trainer.'"),
            ("got_starter", "'Weather report: rain on the coast, sandstorms in the Dunesea, and clear skies over "
                            "Brightwater. Remember - rain makes WATER moves stronger!'"),
            (None, "'Good morning, Aldermere! Professor Hawthorne hands out Wildlings to new trainers today!'")]
    for flag, msg in news:
        if flag is None or st.has(flag):
            yield say("The TV is on. A news anchor is speaking:\n" + msg)
            return


def bed(ow, npc):
    choice = yield ask("Your own bed! Take a nap?", ["Until morning", "Until evening", "No"])
    if choice not in (0, 1):
        return
    st = ow.game.state
    target = 7 * 60 if choice == 0 else 19 * 60
    m = st.clock % 1440
    st.clock += (target - m) % 1440 or 1440
    yield ("heal",)
    yield say("{player} slept soundly. Your Wildlings are fully rested too!" +
              (" Good morning!" if choice == 0 else " The evening sky is turning orange."))


def telescope(ow, npc):
    st = ow.game.state
    if st.phase in ("night", "dusk"):
        if st.has("beat_rook5"):
            yield say("You look through the telescope. A constellation shaped like a great bird with crescent "
                      "wings glows brighter than the rest... It almost seems to move.")
        else:
            yield say("You look through the telescope. The aurora curls around a constellation shaped like a "
                      "great bird with crescent wings.")
    else:
        yield say("You look through the telescope... It's far too bright to see any stars right now.")


def gift_script(ow, npc):
    st = ow.game.state
    s = npc.spec
    g = s["gift"]
    need = g.get("need")
    ok = True
    if need:
        kind, val = need
        if kind == "caught":
            ok = len(st.caught) >= val
        elif kind == "sigils":
            ok = len(st.sigils) >= val
        elif kind == "flag":
            ok = st.has(val)
    text = s.get("text", "...")
    if isinstance(text, list):
        text = next((m for c, m in text if c is None or st.has(c)), "...")
    if not ok:
        yield say(g.get("lack") or text)
        return
    yield say(g.get("ask") or text)
    yield ("give", g["item"], g.get("n", 1))
    yield ("flag", "gift_" + npc.id)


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
    result = yield ("battle", tid, {"boss": bool(s.get("leader") or s.get("boss"))})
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
    """Doors without a room behind them (not used by the shipped maps)."""
    yield say("The door is locked.")


SCRIPTS = {
    "prof": prof, "rook_town": rook_town, "no_leave": no_leave, "rook_meadow": rook_meadow,
    "forest_vesper": forest_vesper, "gate_block": gate_block, "rook_city": rook_city, "nyx": nyx, "corvin": corvin,
    "digchief": digchief, "rook_volcano": rook_volcano, "vesper_tower": vesper_tower, "ruins_finale": ruins_finale,
    "rook_after": rook_after, "heal_npc": heal_npc, "aetherion": aetherion, "solarion": solarion,
    "noctyra": noctyra, "rook_summit": rook_summit, "haven_nurse": haven_nurse, "clerk": clerk,
    "home_mom": home_mom, "station_master": station_master, "pc": pc, "tv": tv, "bed": bed,
    "telescope": telescope,
}
