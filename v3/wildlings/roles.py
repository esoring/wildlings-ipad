"""People with a job: healers, shops, cooks, traders, the Cup, fishing, photos, rangers, Wardens and friends.

role_<name>(L, s, a, k): L the Living, s a Stage, a the person, k the entry in data/folk.py or data/helpers.py."""
import random

from . import clock, cooking, encounters, finds, places
from .creature import Creature
from .data.jobs import CUP, PHOTO_TASKS, RIDDLES, TRADES, WARDEN_EARLY
from .data.helpers import FRIEND_LINES, WARDEN_LINES, WARDENS
from .data.items import ITEMS, SHEETS, stock
from .data.region import PLACES, ZONES
from .data.species import LEGENDARY, SPECIES


def today(st):
    return clock.day_number(st.clock)


def once_a_day(st, key):
    """True the first time on a day."""
    if st.memory.get(key) == today(st):
        return False
    st.memory[key] = today(st)
    return True


def small(L, s, a, k):
    """The usual few words of this person."""
    st = L.st
    day = today(st)
    m = st.memory.setdefault("met:" + k["id"], [0, 0])
    first = m[0] == 0
    same = m[1] == day
    if not same:
        m[0], m[1] = m[0] + 1, day
    if k["lines"]:
        yield from s.say(a.id, L.pick_line(k["id"], k["lines"], first, same), mood="happy" if first else "neutral")


# ---------------------------------------------------------------- Haven, shop, food
def heal(L, s, who=None):
    """The lullaby harp of a Haven."""
    ow, st = L.ow, L.st
    h = who or next((p for p in ow.people.values() if (getattr(p, "data", None) or {}).get("folk", {}).get("role") == "healer"), None)
    if h:
        h.face(ow.player.x, ow.player.y)
        ow.player.face(h.x, h.y)
        h.do("hold", 2.4)
    ow.music_duck = 2.4
    ow.sfx("harp")
    for i in range(18):
        x, y = ow.player.pixel()
        ow.parts.add("p_note" if i % 3 else "p_heart", x + random.uniform(-60, 60), y - 10 + random.uniform(-30, 20), random.uniform(-14, 14), random.uniform(-70, -40), random.uniform(1.1, 1.9), 16, delay=i * 0.09)
    yield from s.wait(1.9)
    st.heal_party()
    ow.sfx("heal")
    for c in st.party:
        c.add_bond(1)
    st.bump("havens")
    if ow.area.kind == "room":
        st.respawn = [ow.area.name, ow.player.x, ow.player.y]
    ow.game.toast("Rested", "Your team is wide awake again.", "heart", "teal", None)
    ow.autosave()


def role_healer(L, s, a, k):
    st = L.st
    if not st.has("haven_known"):
        st.set("haven_known")
        yield from s.say(a.id, "Welcome to the *Haven*! Here every tired Wildling gets a lullaby, and every tired person a cup of tea.",
                         "The cabinet over there is the *nestbox*. Whoever does not fit into your team lives in it, warm and safe. You find the same nestbox in every Haven.")
    i = yield from s.say(a.id, L.pick_line(k["id"], k["lines"]) if random.random() < 0.4 else "Good to see you, {player}. Shall I play for your team?", choices=["Yes, please", "Anything new today?", "No, thank you"], cancel=2)
    if i == 0:
        yield from heal(L, s, a)
        egg = next((e for e in st.eggs), None)
        if egg and random.random() < 0.5:
            yield from s.say(a.id, "Oh, and the egg in your bag has kicked twice. That is a good sign.", mood="happy")
    elif i == 1:
        news = [t for d, t in st.news if d >= today(st) - 1]
        ow = L.ow
        z = places.area("world").climate(*places.outside(ow.area.name))
        f = clock.forecast(z, st.clock, 3, ow.season_here())
        if news:
            yield from s.say(a.id, "People tell me everything while they wait. Listen:", *news[-2:])
        yield from s.say(a.id, "And the weather in our corner: now *%s*, later *%s*." % (clock.WEATHER_NAMES[f[0][1]].lower() or "quiet", clock.WEATHER_NAMES[f[1][1]].lower() or "quiet"))


def role_clerk(L, s, a, k):
    from .scenes.shop import Shop
    st = L.st
    if once_a_day(st, "clerk:" + k["id"]):
        yield from small(L, s, a, k)
    town = k["place"] if k["place"] in PLACES else "prelude"
    off = 0.9 if st.rep.get("wardens", 0) >= 120 else 1.0
    n = yield from s.scene(Shop(L.game, stock(town, len(st.chimes)), "%s's shop" % k["name"], True, off, a.look))
    if n:
        yield from s.say(a.id, random.choice(("Thank you! Come again!", "A good choice. I would have taken the same.", "Take care of yourself out there!")), mood="happy")


def role_sheets(L, s, a, k):
    from .scenes.shop import Shop
    st = L.st
    if once_a_day(st, "clerk:" + k["id"]):
        yield from small(L, s, a, k)
        yield from s.say(a.id, "A *music sheet* teaches a Wildling a new move, and you can read it again and again. I only sell what I can whistle myself.")
    have = 8 + 3 * len(st.chimes)
    yield from s.scene(Shop(L.game, ["Sheet: " + n for n in SHEETS[:have]], "Music sheets", False, 1.0, a.look))


def menu_of_day(who, st, n=3):
    rng = random.Random("%s:%d" % (who, today(st)))
    pool = ["Traveller's Porridge", "Basil's Ferry Soup", "Pepper Stew", "Sourleaf Salad", "Sunmelon Tart", "Mushroom Skewers", "Kelp Rolls", "Pumpkin Pancakes", "Radish Broth", "Honey Cake", "Bitter Nut Bread"]
    if len(st.chimes) > 3:
        pool += ["Date Balls", "Harvest Pie", "Festival Dumplings", "Moonplum Pudding"]
    return rng.sample(pool, n)


def eat(L, s, a, dishes, off=1.0, title="What shall it be?"):
    from . import ui
    st = L.st
    rows = [("%s   %d coins" % (d, int(ITEMS[d]["price"] * off)), d, st.coins >= int(ITEMS[d]["price"] * off)) for d in dishes]
    i = yield from s.scene(ui.Menu(L.game, rows + [("Nothing, thank you", "undo", True)], title=title, w=430))
    if i is None or i >= len(dishes):
        return False
    d = dishes[i]
    st.coins -= int(ITEMS[d]["price"] * off)
    L.ow.sfx("coins")
    yield from s.wait(0.3)
    L.ow.sfx("eat")
    yield from s.tell(cooking.serve(st, d))
    return True


def lessons(L, s, a, who):
    from . import ui
    st = L.st
    if not st.has("cooking"):
        yield from s.say(a.id, "You would like to learn to cook? Then you need a *pot*. Ask your Uncle Basil, he has more of them than friends.")
        return
    todo = [(d, p) for d, p in cooking.TEACH[who] if d not in st.recipes]
    if not todo:
        yield from s.say(a.id, "You already know everything I can show you. Now you can only get better than me. Please do not.")
        return
    i = yield from s.scene(ui.Menu(L.game, [("%s   %d coins" % (d, p), d, st.coins >= p) for d, p in todo] + [("Another time", "undo", True)], title="Learn which dish?", w=430))
    if i is None or i >= len(todo):
        return
    d, p = todo[i]
    st.coins -= p
    st.recipes.append(d)
    L.ow.sfx("learn")
    need = ", ".join("%d %s" % (n, m) for m, n in cooking.RECIPES[d].items())
    yield from s.tell("You have learned a recipe: *%s*!" % d, "It takes: " + need + ".")


def role_cook(L, s, a, k):
    yield from small(L, s, a, k)
    i = yield from s.say(a.id, "What can I do for you?", choices=["Something to eat", "Teach me a recipe", "Nothing, thank you"], cancel=2)
    if i == 0:
        yield from eat(L, s, a, menu_of_day(k["id"], L.st))
    elif i == 1:
        yield from lessons(L, s, a, k["id"])


def role_inn(L, s, a, k):
    st = L.st
    yield from small(L, s, a, k)
    i = yield from s.say(a.id, "Stew, bed or stories?", choices=["A bed, please (80 coins)", "Something to eat", "Teach me a recipe", "Only a story"], cancel=3)
    if i == 0:
        if st.coins < 80:
            yield from s.say(a.id, "No coins? Then you sit by the stove. That costs nothing and is almost as warm.")
            return
        st.coins -= 80
        L.ow.sfx("coins")
        st.set("sleep:" + L.ow.area.name)
        yield from s.say(a.id, "The beds are upstairs... well, they would be if we had an upstairs. Take the one that squeaks least.")
    elif i == 1:
        yield from eat(L, s, a, menu_of_day("martha", st))
    elif i == 2:
        yield from lessons(L, s, a, "martha")
    else:
        yield from s.say(a.id, random.choice((
            "Twenty years ago all the bells of the land fell silent in one single night. The next morning people were whispering without knowing why.",
            "They say that under our feet lies a stairway that leads downwards for as long as you can sing. The *Undersong*. My grandfather got as far as the second verse.",
            "A grey ship lies off the south coast in stormy nights. Those who have seen it say: somebody on board is still conducting.",
            "On the island in the south there is a shrine without a bell. Everybody leaves it a little more quietly than they came.",
            "Four spirits carry the seasons around the land, like a round for four voices. If you catch the right moment, you can hear them pass.")))


def role_honey(L, s, a, k):
    from .scenes.shop import Shop
    yield from small(L, s, a, k)
    yield from s.scene(Shop(L.game, [("Wild Honey", 60), ("Honey Drop", 90), ("Honeycomb", 260), ("Royal Honey", 800), "Honey Cake", "Berry Pouch"], "Honey from the woods", False, 1.0, a.look))


def role_odette(L, s, a, k):
    from .scenes.shop import Shop
    st = L.st
    first = not st.has("odette")
    if first:
        st.set("odette")
        yield from s.say(a.id, "Wipe your boots. Wipe them again. Good. I am *Madam Odette*. This is a hut for herbs, not for chatter.",
                         "... You look thin. Sit down. That was not a question.")
        yield from s.give("Radish Broth", 1)
    i = yield from s.say(a.id, "Well?" if not first else "So. What do you need?", choices=["Look after my team", "Herbs and vegetables", "Teach me a recipe", "Nothing"], cancel=3)
    if i == 0:
        yield from s.say(a.id, "Hold still. All of you. Yes, you too.")
        L.st.heal_party()
        L.ow.sfx("heal")
        yield from s.say(a.id, "There. As good as new. Better, actually. The old ones had ticks.")
    elif i == 1:
        yield from s.scene(Shop(L.game, ["River Herb", "Sourleaf", "Mushroom", "Pepperroot", "Wheat", "Pumpkin", "Snow Radish", "Sea Salt", "Sunpetal Tea", "Calm Spray", "Mood Tea"], "Odette's herbs", True, 1.0, a.look))
    elif i == 2:
        yield from lessons(L, s, a, "odette")


# ---------------------------------------------------------------- traders
def role_trader(L, s, a, k):
    """A new swap every day, and a surprise swap for the brave."""
    from .scenes.box import BoxScreen
    st = L.st
    yield from small(L, s, a, k)
    rng = random.Random("trade:%d:%d" % (st.seed, today(st)))
    want, offer = rng.choice([t for t in TRADES if len(st.chimes) >= t[2]])[:2]
    done = st.memory.get("trade") == today(st)
    lab = "%s for a %s" % (want, offer)
    i = yield from s.say(a.id, "My friends across the sea send me letters: today somebody is looking for a *%s* and offers a *%s* for it." % (want, offer) if not done else "Today's swap is done. Tomorrow there is a new letter.",
                         choices=([lab] if not done else []) + ["Surprise swap", "No, thank you"], cancel=1 if done else 2)
    if done:
        i += 1
    if i == 2:
        return
    if i == 0 and not any(c.species == want for c in st.party + st.box):
        yield from s.say(a.id, "You have no %s with you. No hurry! The letter is patient until tonight." % want)
        return
    if len(st.party) + len(st.box) < 2:
        yield from s.say(a.id, "With only one friend you should not be swapping. You should be holding on to it.")
        return
    c = yield from s.scene(BoxScreen(L.game, (lambda c: c.species == want) if i == 0 else (lambda c: not c.fav and c.species not in LEGENDARY), title="Who goes on the journey?"))
    if not c:
        return
    if i == 1:
        same = [n for n, d in SPECIES.items() if n not in LEGENDARY and abs(total(n) - total(c.species)) < 45 and n != c.species]
        offer = random.choice(same)
    new = Creature(offer, max(5, c.level), luck=4.0)
    new.mark = "traveller"
    new.met = ["across the sea", new.level, today(st)]
    i2 = yield from s.say(a.id, "Shall %s really go?" % c.name, choices=["Yes. Farewell!", "No, stay here!"], cancel=1)
    if i2:
        return
    if c.item:
        st.add_item(c.item)
        c.item = None
    if c in st.party:
        st.party.remove(c)
    else:
        st.box.remove(c)
    if i == 0:
        st.memory["trade"] = today(st)
    st.bump("trades")
    L.ow.sfx("swap")
    yield from s.wait(0.6)
    yield from s.join(new)


def total(sp):
    return sum(SPECIES[sp]["base"])


def role_wandering(L, s, a, k):
    """Balthasar and his carpet: rare things, only a few of each, only today."""
    from .scenes.shop import Shop
    st = L.st
    rng = random.Random("balthasar:%d:%d" % (st.seed, today(st)))
    left = st.memory.setdefault("wander", {"day": 0, "left": {}})
    if left["day"] != today(st):
        pool = [("Star Syrup", 5200, 1), ("Moonlit Orb", 900, 3), ("Prism Orb", 1100, 3), ("Voice Drops", 4600, 1), ("Lucky Clover", 5200, 1), ("Dusk Crystal", 4200, 1), ("Leaf Crystal", 4200, 1), ("Moon Crystal", 4200, 1), ("Star Sand", 420, 4),
                ("Gold Thread", 700, 3), ("Blank Score", 2400, 1), ("Mood Tea", 1800, 2), ("Treasure Map", 900, 1), ("Shining Star", 16000, 1), ("Friend Ribbon", 3600, 1), ("Aria Orb", 48000, 1), ("Tuning Tonic", 700, 3), ("Spark Crystal", 4200, 1)]
        pick = rng.sample(pool, 7)
        left.update(day=today(st), left={n: m for n, _, m in pick}, goods=[[n, p] for n, p, _ in pick])
        yield from s.say(a.id, "Ahh, a customer with good eyes! *Balthasar* is my name, and my carpet has seen more countries than the wind.", "Only a few of everything, and only today. Tomorrow I will be somewhere else. Even I do not know where.")
    yield from s.scene(Shop(L.game, [tuple(g) for g in left["goods"]], "Balthasar's carpet", True, 1.0, a.look, left["left"]))


def role_maps(L, s, a, k):
    st = L.st
    if not st.count("Shovel"):
        yield from s.say(a.id, "Digging! There is nothing better! Except for digging and finding something!", "I have two shovels and only one back. Here, have the other one. The shovel, not the back.")
        yield from s.give("Shovel")
        yield from s.say(a.id, "When you have a *Treasure Map*, open it in your bag. The red cross then appears on your own map. Go there, dig, be amazed!")
    else:
        yield from small(L, s, a, k)
    if st.tmap:
        yield from s.say(a.id, "You still have a cross on your map! First things first.")
        return
    if st.memory.get("map_sold") == today(st):
        yield from s.say(a.id, "One map a day. Otherwise the ground gets holes.")
        return
    i = yield from s.say(a.id, "I have an old Treasure Map here. *800 coins*, and it is yours.", choices=["Buy it", "No, thank you"], cancel=1)
    if i == 0:
        if st.coins < 800:
            yield from s.say(a.id, "Coins first, treasure afterwards. I know, it ought to be the other way round.")
            return
        st.coins -= 800
        st.memory["map_sold"] = today(st)
        L.ow.sfx("coins")
        yield from s.give("Treasure Map")


# ---------------------------------------------------------------- the Chorus Cup
def role_cup(L, s, a, k):
    from .scenes.cup import Bracket
    st, ow = L.st, L.ow
    yield from small(L, s, a, k)
    if len(st.chimes) < 3:
        yield from s.say(a.id, "THE CHORUS CUP! Three rounds, one winner, a lot of noise! Bring me *three Chimes*, and your name goes on the board!")
        return
    cups = [c for c in CUP if len(st.chimes) >= c["chimes"]]
    names = [c["name"] + (" (won)" if st.has("cup_" + c["id"]) else "") for c in cups]
    i = yield from s.say(a.id, "THE CHORUS CUP! Which class do you want to compete in?", choices=names + ["Another day"], cancel=len(names))
    if i == len(names):
        return
    cup = cups[i]
    friends = L.friends_known()
    duo = 0
    if friends:
        duo = yield from s.say(a.id, "Alone or as a pair? In the *duo Cup* a friend fights beside you, and two opponents stand against you.", choices=["Alone", "As a pair", "Wait, not yet"], cancel=2)
        if duo == 2:
            return
    mate = None
    if duo == 1:
        from .data.cast import name_of
        j = yield from s.say(a.id, "And who is your partner?", choices=[name_of(f) for f in friends])
        mate = friends[j]
    if st.coins < cup["fee"]:
        yield from s.say(a.id, "The entry fee is %d coins. I do not make the rules! Well, I do. But not this one!" % cup["fee"])
        return
    go = yield from s.say(a.id, "Entry fee: *%d coins*. Three rounds. Between the rounds your team is looked after. Ready?" % cup["fee"], choices=["Ready!", "Wait a moment"], cancel=1)
    if go:
        return
    st.coins -= cup["fee"]
    ow.sfx("coins")
    rng = random.Random()
    pool = list(cup["people"])
    rng.shuffle(pool)
    if mate:
        pool = [p for p in pool if p[1] != mate]
    field = [("player", "player")] + [(p[0], p[1]) for p in pool[:7]]
    base = max(cup["level"], encounters.target_level(st) + cup["plus"])
    won = [list(range(8))]
    st.heal_party()
    for rnd in range(3):
        order = won[-1]
        foe = order[1]
        yield from s.scene(Bracket(L.game, cup["name"], field, won, rnd))
        p = pool[foe - 1]
        yield from s.say(None, "Round %d! *%s* against *%s*!" % (rnd + 1, st.name, p[0]), name="Vox", look="referee", mood="shout")
        lv = base + rnd - 2.5 * bool(mate)
        teams = [encounters.team(p[0], p[1], p[2][: 3 + (cup["chimes"] > 4)], lv, ai=2 + (cup["chimes"] > 6), crescendo=True)]
        if mate:
            q = pool[(foe + 6) % len(pool)] if len(pool) > 7 else pool[-1]
            teams = [encounters.team(p[0], p[1], p[2][:3], lv, ai=2), encounters.team(q[0], q[1], q[2][:3], lv, ai=2)]
        r = yield from s.battle(teams, [mate] if mate else (), must=False, backdrop="stage", music="boss" if rnd == 2 else "duel", coins=0)
        st.heal_party()
        if r != "win":
            yield from s.say(a.id, "What a fight! It was not enough today. But the crowd remembers your name, {player}!")
            return
        nxt = [0]
        for j in range(2, len(order), 2):
            nxt.append(rng.choice(order[j:j + 2]))
        won.append(nxt)
    yield from s.scene(Bracket(L.game, cup["name"], field, won, 3))
    ow.sfx("victory")
    yield from s.say(a.id, "AND THE WINNER OF THE %s IS... *%s*!!!" % (cup["name"].upper(), st.name), mood="shout")
    first = not st.has("cup_" + cup["id"])
    st.set("cup_" + cup["id"])
    st.bump("cups")
    st.trophies.append(cup["id"]) if cup["id"] not in st.trophies else None
    ow.add_rep("wardens", cup["rep"])
    yield from s.coins(cup["coins"])
    if first:
        for n, m in cup["prize"]:
            yield from s.give(n, m)
        if cup["id"] == "gold":
            st.set("cup_won")
    else:
        yield from s.give(rng.choice(["Star Orb", "Star Syrup", "Tuning Tonic", "Royal Honey", "Moonlit Orb"]), 2)
    if mate:
        st.friends[mate] = st.friends.get(mate, 0) + 3


# ---------------------------------------------------------------- fishing
def role_fishing(L, s, a, k):
    st = L.st
    if not st.count("Fishing Rod"):
        yield from s.say(a.id, "Shh!", mood="serious")
        i = yield from s.say(a.id, "... You want to fish? Fishing needs one thing only. Can you guess what?", choices=["Strength!", "Luck!", "..."])
        if i != 2:
            yield from s.say(a.id, "Wrong. And too loud. Come back when you have found the answer. Or rather, when you have stopped looking for it.")
            return
        yield from s.say(a.id, "... ", "... Good. *Very* good. Most people start talking after two seconds.", mood="happy")
        yield from s.give("Fishing Rod")
        yield from s.say(a.id, "Stand at the water and cast it out. When the float goes under, pull. Then reel in, but *let go* whenever it pulls. Fish do not like hurry, and neither does the line.", "Bring me the measurements of your catch. I keep a book of records. Mine are on every page. For now.")
        return
    yield from small(L, s, a, k)
    best = max(((v[1], sp) for sp, v in st.fished.items()), default=(0, ""))
    marks = [(40, "Swift Orb", 3), (70, "Tide Orb", 5), (110, "Kelp Rolls", 3), (160, "Tide Pearl", 1), (230, "Shining Star", 1)]
    got = st.counters.get("fish_prize", 0)
    if not best[0]:
        yield from s.say(a.id, "Nothing in your book yet. The water is over there. It is wet and has fish in it.")
        return
    yield from s.say(a.id, "Let me see your book... Your biggest so far: a *%s* of *%d cm*." % (best[1], best[0]))
    if got < len(marks) and best[0] >= marks[got][0]:
        need, item, n = marks[got]
        st.counters["fish_prize"] = got + 1
        yield from s.say(a.id, "More than %d cm! That calls for a prize." % need, mood="happy")
        yield from s.give(item, n)
    elif got < len(marks):
        yield from s.say(a.id, "From *%d cm* on there is something from my chest. No hurry. Fish do not like hurry." % marks[got][0])
    else:
        yield from s.say(a.id, "I have nothing left to teach you. Sit down. We will be quiet together.")


# ---------------------------------------------------------------- photos
def role_photo(L, s, a, k):
    st = L.st
    if not st.count("Camera"):
        yield from s.say(a.id, "Stop! Stay exactly like that! That light! ... Too late. You breathed.", "I am *Flint*, photographer of the wild. But my knees are not wild any more. Would you take pictures for me?")
        yield from s.give("Camera")
        yield from s.say(a.id, "Use the camera from your bag when you see a Wildling. Wait for the right moment, and *do not run*!")
        st.counters["photo_task"] = 0
    else:
        yield from small(L, s, a, k)
    n = st.counters.get("photo_task", 0)
    if n >= len(PHOTO_TASKS):
        yield from s.say(a.id, "You have filled my whole album. The next exhibition will be called: *{player}*.")
        return
    text, ok, item, m = PHOTO_TASKS[n]
    good = next((p for p in st.photos if photo_fits(p, ok)), None)
    if good:
        yield from s.say(a.id, "You have it! Let me see, let me see... *%s*, %s! Marvellous!" % (good[0], "in a rare colour" if good[4] else "wonderfully sharp" if good[3] >= 80 else "a little blurred, but alive"), mood="happy")
        st.counters["photo_task"] = n + 1
        yield from s.give(item, m)
        L.ow.add_rep("scholars", 4)
        if n + 1 < len(PHOTO_TASKS):
            yield from s.say(a.id, "The next picture I need: *%s*." % PHOTO_TASKS[n + 1][0])
    else:
        yield from s.say(a.id, "What I am still missing: *%s*." % text)


def photo_fits(p, ok):
    """p = [species, day, zone, quality 0-100, rare, phase, weather]"""
    d = SPECIES[p[0]]
    for k, v in ok.items():
        if k == "type" and v not in d["types"] or k == "phase" and p[5] != v or k == "weather" and p[6] not in v or k == "zone" and p[2] != v or k == "good" and p[3] < v or k == "rare" and not p[4] or k == "species" and p[0] not in v:
            return False
    return True


# ---------------------------------------------------------------- bath, hermit, shards
def role_bath(L, s, a, k):
    st, ow = L.st, L.ow
    yield from small(L, s, a, k)
    free = st.has("S_springs_done")
    i = yield from s.say(a.id, "The water is ready. " + ("For you it is free, for ever." if free else "*100 coins*, towels included."), choices=["Into the water!", "Another time"], cancel=1)
    if i:
        return
    if not free:
        if st.coins < 100:
            yield from s.say(a.id, "No coins, child? Then at least wash your hands.")
            return
        st.coins -= 100
    st.set("sleep:" + ow.area.name)

    def go():
        st.heal_party()
        st.clock += 90
        ow.time_jump()
    ow.sfx("splash")
    yield from s.fade(go, hold=1.0)
    if once_a_day(st, "bath"):
        for c in st.party:
            c.add_bond(8)
        yield from s.tell("Warm to the tips of your toes! Your team floats, splashes and grunts happily. Everybody has grown fonder of you.")
    else:
        yield from s.tell("Your fingers are wrinkled like Moonplums. Your team is as good as new.")


def role_hermit(L, s, a, k):
    from .scenes.party import PartyPicker, Remember
    st = L.st
    n = st.counters.get("riddles", 0)
    yield from small(L, s, a, k)
    ch = ["A riddle!", "Help a Wildling remember", "Forget its talents", "Nothing"]
    i = yield from s.say(a.id, "I ask riddles, I bring back old moves, and I make people forget. The last one I mostly do by myself.", choices=ch, cancel=3)
    if i == 0:
        if n >= len(RIDDLES):
            yield from s.say(a.id, "You have solved them all. Now you have to think of one yourself and bring it to me. I will wait. I am good at that.")
            return
        if st.memory.get("riddle") == today(st):
            yield from s.say(a.id, "One riddle a day. Otherwise the head gets full and the riddle stays empty.")
            return
        q, opts, right, item, m = RIDDLES[n]
        j = yield from s.say(a.id, q, choices=opts)
        if j == right:
            st.counters["riddles"] = n + 1
            st.memory["riddle"] = today(st)
            yield from s.say(a.id, "Hm! Right. Do not look so proud, the next one is harder.", mood="happy")
            yield from s.give(item, m)
            L.ow.add_rep("scholars", 5)
        else:
            st.memory["riddle"] = today(st)
            yield from s.say(a.id, "No. A beautiful answer, but not to this question. Sleep on it.")
    elif i == 1:
        c = yield from s.scene(PartyPicker(L.game, st.party, "Who shall remember?", ok=lambda c: (bool(c.reminder()), "It has forgotten nothing.")))
        if c:
            yield from s.scene(Remember(L.game, c))
    elif i == 2:
        c = yield from s.scene(PartyPicker(L.game, st.party, "Whose talents?", ok=lambda c: (any(t >= 0 for t in c.talents), "It has chosen no talents yet.")))
        if c:
            c.talents = [-1] * 5
            c.hp = min(c.hp, c.max_hp)
            L.ow.sfx("ability")
            yield from s.say(a.id, "Snap. Gone. %s can choose all its talents anew. You will find them on its page, in your team." % c.name)


SHARD_GIFTS = [(3, "Star Orb", 3), (6, "Star Syrup", 1), (10, "Moon Bead", 1), (15, "Voice Drops", 2), (20, "Shining Star", 1), (25, "Aria Orb", 1), (30, "Shining Star", 3)]


def role_shards(L, s, a, k):
    st = L.st
    yield from small(L, s, a, k)
    have, given = st.stat("shards"), st.counters.get("shard_gift", 0)
    if not st.has("shards_known"):
        st.set("shards_known")
        yield from s.say(a.id, "When the great Song broke, twenty years ago, splinters of it fell all over the land. *Song Shards*. Thirty of them, I have counted. They glitter, and they hum a little when you come near.",
                         "Bring them to me, and I will put them back in order. My tree listens. It has waited long enough.")
    if given < len(SHARD_GIFTS) and have >= SHARD_GIFTS[given][0]:
        need, item, n = SHARD_GIFTS[given]
        st.counters["shard_gift"] = given + 1
        L.ow.sfx("harp")
        yield from s.say(a.id, "*%d shards*! Listen, how it goes on now..." % have, "Take this. The tree dropped it on my head this morning, so it must be meant for you.", mood="happy")
        yield from s.give(item, n)
        if need == 30:
            yield from s.say(a.id, "That was the last one. ... Do you hear it? Now I know again how my mother used to sing me to sleep.")
    else:
        nxt = SHARD_GIFTS[given][0] if given < len(SHARD_GIFTS) else None
        yield from s.say(a.id, "You have found *%d of 30* Song Shards." % have + (" At %d I will have something for you." % nxt if nxt else " The Song is whole. Sit down with me and listen."))


# ---------------------------------------------------------------- rangers: a new task every day
def ranger_task(st):
    rng = random.Random("ranger:%d:%d" % (st.seed, today(st)))
    zs = [z for z in sorted(st.caves) if z in ZONES and z not in ("sea", "refrain", "hermit", "driftglass", "palmsong", "fermata")] or ["murmurwood"]
    z = rng.choice(zs)
    kind = rng.choice(("meet", "win", "bring", "bring", "photo") if st.count("Camera") else ("meet", "win", "bring"))
    t = {"day": today(st), "kind": kind, "zone": z}
    if kind == "meet":
        t.update(goal=2, start=st.stat("caught_" + z), text="Befriend *2 Wildlings* in %s, so that we know who lives there." % ZONES[z][0])
    elif kind == "win":
        t.update(goal=4, start=st.stat("won_" + z), text="Some wild ones in %s are pestering travellers. Win *4 battles* there." % ZONES[z][0])
    elif kind == "photo":
        t.update(goal=1, start=0, text="We need a *photo of a Wildling in %s* for the notice board." % ZONES[z][0])
    else:
        pool = finds.COMMON.get(finds.KIND.get(z, "meadow"), finds.COMMON["meadow"])
        n = rng.choice([p for p in pool if ITEMS[p]["price"] > 0])
        t.update(goal=3, item=n, text="The kitchen of the lodge needs *3 x %s*. They can often be found in %s." % (n, ZONES[z][0]))
    return t


def ranger_have(st, t):
    if t["kind"] == "meet":
        return st.stat("caught_" + t["zone"]) - t["start"]
    if t["kind"] == "win":
        return st.stat("won_" + t["zone"]) - t["start"]
    if t["kind"] == "photo":
        return sum(1 for p in st.photos if p[2] == t["zone"] and p[1] >= t["day"])
    return st.count(t["item"])


def role_rangers(L, s, a, k):
    st, ow = L.st, L.ow
    yield from small(L, s, a, k)
    t = st.memory.get("ranger_task")
    if t and t["day"] != today(st) and not t.get("on"):
        t = None
    if not t:
        t = ranger_task(st)
        i = yield from s.say(a.id, "Work for today: " + t["text"], choices=["I will do it", "Not today"], cancel=1)
        if i:
            return
        t["on"] = 1
        st.memory["ranger_task"] = t
        yield from s.say(a.id, "Good. Take your time, the woods do too.")
        return
    if t.get("done") == today(st):
        yield from s.say(a.id, "You have done enough for today. Put your feet up. Tomorrow there is a new list.")
        return
    if t.get("done"):
        st.memory.pop("ranger_task")
        yield from role_rangers(L, s, a, dict(k, lines=[]))
        return
    n = ranger_have(st, t)
    if n < t["goal"]:
        yield from s.say(a.id, "Your task: " + t["text"], "So far: *%d of %d*." % (max(0, n), t["goal"]))
        return
    if t["kind"] == "bring":
        st.use_item(t["item"], 3)
    t["done"] = today(st)
    st.bump("ranger_tasks")
    yield from s.say(a.id, "Good work. Clean work. The woods say thank you. They do it with needles down your neck, but they mean well.", mood="happy")
    ow.add_rep("rangers", 12)
    yield from s.coins(250 + 40 * encounters.progress(st))
    r = random.Random("%d%d" % (st.seed, t["day"]))
    yield from s.give(r.choice(["Star Orb", "Honeycomb", "Lullaby Orb", "Bond Treat", "Calm Spray", "Sweet Incense", "Glow Orb", "Study Beads" if r.random() < 0.1 else "Amber"]), 2)


# ---------------------------------------------------------------- family and science
BASIL = [
    ("finale", "All verses in one evening! Alda would have pretended to have something in her eye. Both eyes. For a week."),
    ("A8_done", "So it was Pip. I taught that child how to peel an onion! ... No wonder about the light fingers."),
    ("B8_done", "It is loud again outside. I complain about it every morning. It is wonderful."),
    ("A5_done", "You smell of mine. Sit down. You are getting soup, and then more soup."),
    ("C1_done", "Your Orrin was here. He talked to my kettle for a quarter of an hour. Now it whistles in tune."),
    ("B1_done", "Mutes? In my kitchen nothing is mute. Even the bread crackles."),
    ("A1_done", "They write about you in the paper! \"Child chases thief over the quay\". I have cut it out. Three times."),
    ("prologue_done", "Your grandmother stood in this kitchen when she came home as champion. She said: \"Basil, is there soup?\" That was all she told me about it."),
]


def role_basil(L, s, a, k):
    st = L.st
    if not st.has("cooking") and st.has("prologue_done"):
        yield from s.say(a.id, "Before you run off into the world: whoever travels has to be able to *cook*. That is not a rule of the house. That is a law of nature.")
        yield from s.give("Cooking Pot")
        for d in cooking.FIRST:
            if d not in st.recipes:
                st.recipes.append(d)
        st.set("cooking")
        for n, m in (("Wheat", 4), ("Blushberry", 2), ("Mushroom", 3)):
            st.add_item(n, m)
        yield from s.say(a.id, "On my stove, or outdoors with the pot over a campfire. Berries grow on bushes, the rest lies about if you keep your eyes open.",
                         "And if you have an idea, throw it in! With *Try something* you may find new recipes. With luck they are even edible.")
        return
    l = next((t for c, t in BASIL if st.has(c)), "Sit down first. The world has been out there for so long, it will wait until you have eaten.")
    if st.memory.get("said:basil") == l:
        l = random.choice(("Have you been wearing the scarf? ... You have not been wearing the scarf.", "Do you know what the sea said this morning? Nothing. As always. It was still nice of it.", "I have moved the pots. Now nobody finds anything any more, least of all me."))
    st.memory["said:basil"] = l
    yield from s.say(a.id, l)
    if st.has("prologue_done") and once_a_day(st, "soup"):
        i = yield from s.say(a.id, "Soup?", choices=["Soup!", "Later"], cancel=1)
        if i == 0:
            L.ow.sfx("eat")
            st.heal_party()
            yield from s.tell(cooking.serve(st, "Basil's Ferry Soup"))


LINDEN = [
    "A Wildling that likes you fights better than one that has only been trained. That is not romance, that is statistics!",
    "Some Wildlings grow up when they are strong enough, some need a crystal, and some simply need *you*. Watch the hearts.",
    "Two attacks one after the other, fire and wind for example, and both sing together! In a battle of two against two that is worth gold. Write that down. No, really, write it down.",
    "Every one has a voice of its own: high, middle, low, deep. Different voices sound well together. That is the whole secret of the egg nest in Meadowsong.",
    "Do you see how the seasons walk around the land? When it is spring in the west, the south already has summer. If you are looking for a certain Wildling, do not wait for the season. Go and meet it!",
    "Rare colours are not a disease and not a trick of the light. They are a mood of nature. About one in a few hundred. With a pudding a little more often. I am still investigating the pudding.",
    "Before throwing an orb: tire it out, or put it to sleep, or choose the right orb for the right place. And *aim*! I have orbs in my attic, in my gutter and in my teapot.",
    "Talents! At levels 10, 20, 30, 40 and 50 every Wildling may choose. There is no wrong choice. There are only choices that you explain to me afterwards.",
]


def role_linden(L, s, a, k):
    from .scenes.dex import REWARDS
    st = L.st
    n, got = st.caught_count(), st.counters.get("linden", 0)
    if not st.has("prologue_done"):
        yield from s.say(a.id, "One moment, one moment, I am just counting... seven... eight... Now you have made me lose count. How nice, a visitor!")
        return
    if got < len(REWARDS) and n >= REWARDS[got][0]:
        need, item, m = REWARDS[got]
        st.counters["linden"] = got + 1
        yield from s.say(a.id, "Show me your *Wildex*! ... *%d species*! That is more than are in some books. More than in *my* first book, if I am honest." % n, mood="happy")
        yield from s.give(item, m)
        L.ow.add_rep("scholars", 8)
        if got + 1 < len(REWARDS):
            yield from s.say(a.id, "At *%d species* we will talk again!" % REWARDS[got + 1][0])
        return
    i = st.counters.get("linden_tip", 0)
    st.counters["linden_tip"] = i + 1
    yield from s.say(a.id, "You have befriended *%d species*%s." % (n, ". At %d I have a surprise for you" % REWARDS[got][0] if got < len(REWARDS) else ". Every single one! I could cry. I *am* crying. Do not look"), LINDEN[i % len(LINDEN)])


# ---------------------------------------------------------------- friends who travel with you
GIFTS = {
    "pip": [(4, "Treasure Map", 1, "I found this in a second-hand book. The bookseller did not know that a treasure was in it. You have to look inside books!"), (12, "Prism Orb", 5, "For you. Bought! With money! I have a receipt! Why are you looking at me like that?"), (25, "Shining Star", 1, "I kept this for somebody who does not run off when it gets complicated.")],
    "tamsin": [(4, "Lullaby Orb", 4, "For the shy ones. You have quiet enough hands for that now."), (12, "Leaf Brooch", 1, "Every ranger has one. Officially you are not a ranger. Do not tell Birk."), (25, "Shining Star", 1, "Found it. Under an owl. The owl wants you to have it. More or less.")],
    "orrin": [(4, "Tuning Tonic", 3, "I have put a little B flat into it. You can hardly taste it."), (12, "Moon Bead", 1, "It hums if you hold it to your ear. Do not hold it to the other ear, there it whistles."), (25, "Shining Star", 1, "I wrote you a song, and then I noticed that it was not a song, but this star.")],
}


def role_friend(L, s, a, k):
    st, id_ = L.st, k["id"]
    who = a.id
    lines = FRIEND_LINES[id_]
    if not st.has("friend_" + id_):
        first = not st.memory.get("met:" + id_)
        yield from small(L, s, a, dict(k, lines=[l for l in lines if first or "first" not in l[0]]))
        return
    g = GIFTS[id_]
    n = st.counters.get("gift_" + id_, 0)
    if n < len(g) and st.friends.get(id_, 0) >= g[n][0]:
        st.counters["gift_" + id_] = n + 1
        yield from s.say(who, g[n][3], mood="happy")
        yield from s.give(g[n][1], g[n][2])
        return
    on = st.companion == id_
    from . import settings
    orders = settings.opt["friend_orders"]
    if on:
        ch = ["Let's talk", "A practice duel?", "I give the orders" if not orders else "Fight as you like", "Let's part for now", "Go on"]
        i = yield from s.say(who, random.choice(("What is it?", "Yes?", "I am all ears.")), choices=ch, cancel=4)
    else:
        i = yield from s.say(who, L.pick_line(id_, lines), choices=["Come with me!", "Let's talk", "See you"], cancel=2)
        i = {0: 10, 1: 0, 2: 4}[i]
    if i == 0:
        yield from s.say(who, L.pick_line(id_, lines))
    elif i == 1:
        yield from s.say(who, {"pip": "A duel? With ME? I mean... yes! But not in the face!", "tamsin": "Fine. No holding back. You will notice if I do.", "orrin": "A duet! With fists! How unusual!"}[id_])
        r = yield from s.battle([encounters.friend_team(st, id_)], (), must=False, coins=0)
        st.heal_party()
        st.friends[id_] = st.friends.get(id_, 0) + 1
        yield from s.say(who, "That was fun! " + ("You really are good." if r == "win" else "Did you let me win? Tell me the truth!"), mood="happy")
    elif i == 2:
        settings.opt["friend_orders"] = not orders
        settings.save()
        yield from s.say(who, "Aye aye! In battle I do what you say. Even if it is wrong. *Especially* then, I will remember it." if not orders else "Good. I know what I am doing. Most of the time.")
    elif i == 3:
        yield from s.say(who, {"pip": "All right. I still have... things to do. Maps! I meant maps.", "tamsin": "Understood. You know where I am.", "orrin": "Then I will go home by the longest way I can find."}[id_])
        yield from leave(L, s)
    elif i == 10:
        yield from join(L, s, id_)


def join(L, s, id_):
    st, ow = L.st, L.ow
    old = st.companion
    if old:
        yield from s.say(id_, "But then %s goes home, right? Three is a parade." % {"pip": "Pip", "tamsin": "Tamsin", "orrin": "Orrin"}[old])
    st.companion = id_
    ow.sfx("quest")
    ow.new_friend()
    ow.refresh_people()
    ow.game.toast("%s travels with you" % {"pip": "Pip", "tamsin": "Tamsin", "orrin": "Orrin"}[id_], "Battles are now two against two.", "team", "teal", None)
    yield from s.wait(0.2)


def leave(L, s):
    st, ow = L.st, L.ow
    st.companion = ""

    def go():
        ow.new_friend()
        ow.refresh_people()
    yield from s.fade(go, time=0.25)


def whistle(L, s):
    """The whistle calls a friend from wherever they are."""
    st, ow = L.st, L.ow
    f = L.friends_known()
    if not f:
        ow.sfx("whistle")
        yield from s.tell("You whistle. Somewhere far away a dog barks. Perhaps you will find friends who come when you call.")
        return
    from .data.cast import name_of
    names = [name_of(w) + (" (here)" if st.companion == w else "") for w in f]
    i = yield from s.tell("Whom do you call?", choices=names + (["Travel alone"] if st.companion else []) + ["Nobody"], cancel=len(names) + (1 if st.companion else 0))
    if i < len(f):
        if st.companion == f[i]:
            return
        ow.sfx("whistle")
        yield from s.wait(0.8)
        yield from join(L, s, f[i])
        yield from s.say(f[i], {"pip": "There I am! I was just nearby! By pure chance! Why?", "tamsin": "Heard you two valleys away. Good whistle.", "orrin": "An A! You whistled an A! I followed it."}[f[i]], mood="happy")
    elif st.companion and i == len(f):
        yield from leave(L, s)


# ---------------------------------------------------------------- Wardens
def role_warden(L, s, a, k):
    st, id_ = L.st, k["id"]
    town, title, team = WARDENS[id_]
    if town not in st.chimes:
        yield from s.say(a.id, WARDEN_EARLY.get(id_, "Come back when you are ready."))
        return
    yield from s.say(a.id, random.choice(WARDEN_LINES[id_]))
    if st.memory.get("warden:" + town) == today(st):
        return
    i = yield from s.say(a.id, "How about a rematch? I will not go easy on you this time.", choices=["Let's duel!", "Not today"], cancel=1)
    if i:
        return
    st.memory["warden:" + town] = today(st)
    who = ["barley", "rye"] if id_ in ("barley", "rye") else [id_]
    lv = max(24, encounters.target_level(st) + 3)
    teams = [encounters.team(WARDEN_NAME[w], w, WARDENS[w][2] if len(who) == 1 else WARDENS[w][2][:3], lv, ai=3, crescendo=True) for w in who]
    r = yield from s.battle(teams, [st.companion] if st.companion and len(who) == 2 else (), must=False, music="boss", backdrop="stage" if L.ow.area.kind == "room" else None)
    if r == "win":
        L.ow.add_rep("wardens", 14)
        st.bump("rematches")
        yield from s.say(a.id, "Even better than last time. Now I have to practise. And that at my age!", mood="happy")
        n = random.choice(["Star Orb", "Royal Honey", "Tuning Tonic", "Star Syrup", "Dawn Bell"])
        yield from s.give(n, 1)
    else:
        yield from s.say(a.id, "Good fight! Rest a little. I am here again tomorrow.")


WARDEN_NAME = {"maren": "Maren", "barley": "Barley", "rye": "Rye", "volta": "Volta", "brasa": "Brasa", "tolland": "Tolland", "sefa": "Sefa", "isolde": "Isolde"}


def role_reverie(L, s, a, k):
    st = L.st
    champ = st.has("champion")
    if champ and st.memory.get("reverie", -9) > today(st) - 3:
        yield from s.say(a.id, random.choice(("You listened. That is rarer than winning.", "I slept until noon. It was a glorious defeat.", "In three days I will want my title back. Until then: nap time.")))
        return
    yield from s.say(a.id, "Ah. There you are. I dreamed that somebody would come." if not champ else "Well rested, both of us? Then let us see whose dream lasts longer.",
                     "I am *Reverie*, champion of Lirien. I have not lost for six years. It is terribly boring." if not champ else "I have been practising in my sleep.")
    i = yield from s.say(a.id, "A duel for the title?", choices=["Yes!", "Not yet"], cancel=1)
    if i:
        yield from s.say(a.id, "Good. Then I can lie down again.")
        return
    lv = max(46, encounters.target_level(st) + 3)
    t = encounters.team("Reverie", "reverie", ["Aurorfox", "Mystrix", "Carillune", "Lotusage", "Dunewyrm", "Phantorch"], lv, ai=3, crescendo=True)
    r = yield from s.battle([t], (), must=False, music="boss", backdrop="stage", coins=6000)
    st.memory["reverie"] = today(st)
    if r != "win":
        yield from s.say(a.id, "Hm. Almost. I even opened both eyes for a moment. Come back in three days.")
        return
    if not champ:
        st.set("champion")
        st.trophies.append("champion")
        yield from s.say(a.id, "... I am awake.", "I am *awake*! Do you know how long I have been waiting for this? Everybody always wanted to beat me. You have *listened* to me. To my team, to every single step.",
                         "Take the title, {player}. And the crown. It slips down over your ears a little. That is what it is for.", mood="happy")
        yield from s.give("Aria Orb", 1)
        yield from s.give("Sun Disc", 3)
        L.ow.add_rep("wardens", 60)
    else:
        yield from s.say(a.id, "Wonderful. I will sleep for three days and then try something new.")
        yield from s.give("Star Syrup", 2)


def role_stand(L, s, a, k):
    yield from s.talk(random.choice(("""
presto| Lemonade! Hot soup! Cold soup! Largo, which one is which?
largo| ... Yes.
""", """
presto| We are honest businesspeople now! Nobody has been tied up here for WEEKS!
largo| I tied up the parasol.
presto| Except for the parasol.
""", """
largo| I put a flower on every table.
presto| We have only one table.
largo| It has many flowers.
""")))
    yield from eat(L, s, a, menu_of_day("stand", L.st), 0.5, "Presto & Largo's Stand")


# ---------------------------------------------------------------- festivals
def role_festival(L, s, a, k):
    from .scenes.echo import Echo, Timing
    st, ow = L.st, L.ow
    e = st.events
    season = {"prelude": 0, "chorus": 1, "rondo": 2, "cadenza": 3}[e["town"]]
    if st.memory.get("festival") == today(st):
        yield from s.say(a.id, "Thank you for taking part! Dance, eat, look at the lights. It is only over when the last one goes home.")
        return
    yield from s.say(a.id, "Welcome to the *%s*! " % e["name"] + (
        "Whoever repeats the melody of the maypole best wins the flower crown!", "Whoever has the best catch today wins the lantern prize! What was your biggest fish?", "We are weighing the *biggest Wildling* of the day. Do you have one with you?",
        "The snowman competition! Three rolls, one hat, a lot of feeling. Will you join in?")[season])
    i = yield from s.say(a.id, "Will you take part?", choices=["Of course!", "Later"], cancel=1)
    if i:
        return
    pts = 0
    if season == 0:
        n = yield from s.scene(Echo(L.game, "Around the maypole", "bell", goal=10, tries=2))
        pts = n or 0
    elif season == 1:
        day, best = st.memory.get("fish_day", (0, 0))
        best = best if day == today(st) else 0
        pts = min(12, best // 12)
        yield from s.say(a.id, "Your biggest today: *%d cm*. Hold your arms a little further apart... yes, like that!" % best if best else "Not a single fish today? Then you get the consolation prize. It is a fish. (If you would like to try first: the sea is over there, and I am here until sunset.)")
    elif season == 2:
        c = max(st.party, key=lambda c: c.size * (1 + 0.3 * (c.level > 20)))
        pts = int((c.size - 0.8) / 0.45 * 12)
        yield from s.say(a.id, "*%s* steps onto the scales... %s! The needle trembles... %d %% of the usual size!" % (c.name, c.size_word, round(c.size * 100)))
    else:
        n = yield from s.scene(Timing(L.game, "Roll the snowballs", rounds=3, icon="snow"))
        pts = (n or 0) + 2
    st.memory["festival"] = today(st)
    st.bump("festivals")
    rank = 0 if pts >= 8 else 1 if pts >= 4 else 2
    prize = ([("Shining Star", 1), ("Star Orb", 5)], [("Star Syrup", 2), ("Star Orb", 3)], [("Festival Dumplings", 2)])[rank]
    ow.sfx("victory" if rank == 0 else "achieve")
    yield from s.say(a.id, ("*First prize!* Listen to the cheering!", "*Second prize!* A round of applause!", "Taking part is what counts! And the dumplings.")[rank], mood="happy")
    for n, m in prize:
        yield from s.give(n, m)
    if rank == 0 and "fest%d" % season not in st.trophies:
        st.trophies.append("fest%d" % season)
    for c in st.party:
        c.add_bond(4)


# ---------------------------------------------------------------- the sanctuary
def role_sanctuary(L, s, a, k):
    st = L.st
    if not st.has("sanctuary"):
        yield from small(L, s, a, k)
        return
    from .scenes.sanctuary import Sanctuary, dress
    if once_a_day(st, "clerk:willa"):
        yield from small(L, s, a, k)
    yield from s.scene(Sanctuary(L.game))
    dress(L.ow)


def role_skipper(L, s, a, k):
    """Ferries between the ports."""
    from .data.region import PORTS
    st, ow = L.st, L.ow
    here = k["port"]
    st.set("port_" + here)
    yield from small(L, s, a, k)
    to = [p for p in PORTS if p != here and (p != "palmsong" or st.has("port_chorus"))]
    i = yield from s.say(a.id, "Where to? Every trip costs *60 coins*.", choices=[PORTS[p][0] for p in to] + ["I am staying"], cancel=len(to))
    if i == len(to):
        return
    if st.coins < 60:
        yield from s.say(a.id, "Without coins you swim. That is not a threat, that is physics.")
        return
    st.coins -= 60
    p = to[i]
    ow.sfx("coins")
    yield from s.say(a.id, "All aboard! Hold on to your hat!")
    st.set("port_" + p)
    st.bump("trips")
    from .scenes.worldmap import Voyage
    yield from s.scene(Voyage(L.game, here, p))
    n, x, y = places.spot(PORTS[p][1])

    def go():
        ow.load(n, x, y, "down")
    yield from s.fade(go, kind="white")


__all__ = [n for n in dir() if n.startswith("role_")] + ["heal", "whistle"]
