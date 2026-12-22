"""Achievements: small and large deeds, each with a reward and points for a title."""
from .data.region import PLACES, ZONES

# key: (name, text, icon, goal, how far (state) -> number, reward item, amount)
A = {}


def _a(key, name, desc, icon, goal, fn, item, n=1, secret=False):
    A[key] = dict(name=name, desc=desc, icon=icon, goal=goal, fn=fn, item=item, n=n, secret=secret)


def _s(k):
    return lambda st: st.stat(k)


_a("first", "Hello, you", "Befriend a wild Wildling.", "Bond Orb", 1, _s("caught"), "Bond Orb", 5)
_a("catch25", "Popular", "Befriend 25 species.", "dex", 25, lambda st: st.caught_count(), "Glow Orb", 5)
_a("catch75", "Everybody's friend", "Befriend 75 species.", "dex", 75, lambda st: st.caught_count(), "Star Orb", 8)
_a("catch140", "A choir of friends", "Befriend 140 species.", "dex", 140, lambda st: st.caught_count(), "Aria Orb", 1)
_a("rare", "What a colour!", "Befriend a Wildling in a rare colour.", "star", 1, _s("rares"), "Moonplum Pudding", 3)
_a("rare5", "Rainbow", "Befriend five Wildlings in rare colours.", "star", 5, _s("rares"), "Shining Star", 1)
_a("wins20", "Warmed up", "Win 20 battles.", "sword", 20, _s("wins"), "Courage Candy", 5)
_a("wins150", "Unstoppable", "Win 150 battles.", "sword", 150, _s("wins"), "Grit Band", 1)
_a("combo", "In harmony", "Land a duo combo.", "combo", 1, _s("combos"), "Tuning Tonic", 3)
_a("combo40", "Perfect pitch", "Land 40 duo combos.", "combo", 40, _s("combos"), "Tuning Fork", 1)
_a("cres", "Crescendo!", "Use a Crescendo.", "music", 1, _s("cres"), "Tuning Tonic", 2)
_a("cres25", "Fortissimo", "Use 25 Crescendos.", "music", 25, _s("cres"), "Big Drum", 1)
_a("crit", "Bull's eye", "Land 30 critical hits.", "sword", 30, _s("crits"), "Lucky Clover", 1)
_a("duo", "Better together", "Fight ten battles side by side with a friend.", "team", 10, _s("duo_battles"), "Friend Ribbon", 1)
_a("train15", "Road regular", "Beat 15 trainers on the roads.", "flag", 15, _s("trainers"), "Study Beads", 1)
_a("train_all", "Everybody knows you", "Beat every trainer on the roads.", "flag", 39, lambda st: len(st.wins), "Star Syrup", 5)
_a("chime1", "The first Chime", "Win a Chime of your own.", "chime", 1, lambda st: len(st.chimes), "Honeycomb", 5)
_a("chime7", "All seven", "Win every Warden's Chime.", "chime", 7, lambda st: len(st.chimes), "Shining Star", 1)
_a("evolve", "All grown up", "Watch a Wildling evolve.", "arrow_up", 1, _s("evolved"), "Star Syrup", 1)
_a("evolve20", "They grow up so fast", "Watch 20 evolutions.", "arrow_up", 20, _s("evolved"), "Star Syrup", 4)
_a("hatch", "Careful, fresh!", "Hatch an egg.", "egg", 1, _s("hatched"), "Harvest Pie", 3)
_a("hatch15", "Nursery", "Hatch 15 eggs.", "egg", 15, _s("hatched"), "Shining Star", 1)
_a("hearts", "Best friends", "Have a Wildling with five hearts.", "heart", 5, lambda st: max((c.hearts for c in st.party + st.box), default=0), "Bond Treat", 5)
_a("lv50", "Half a hundred", "Raise a Wildling to level 50.", "trophy", 50, lambda st: max((c.level for c in st.party + st.box), default=0), "Shining Star", 1)
_a("talents", "Many talents", "Choose ten talents.", "star", 10, _s("talents"), "Blank Score", 2)
_a("towns", "Been everywhere", "Visit all eight towns.", "town", 8, lambda st: len([t for t in st.towns if t in PLACES]), "Star Orb", 5)
_a("zones", "The whole song of the land", "Discover every region of Lirien.", "map", len(ZONES) - 1, lambda st: len([z for z in st.caves if z in ZONES and z != "sea"]), "Shining Star", 1)
_a("steps", "Good shoes", "Walk 10 000 steps.", "run", 10000, _s("steps"), "Feather Anklet", 1)
_a("fog", "Mapmaker's joy", "Uncover three quarters of the map.", "map", 75, lambda st: round(100 * sum(st.fog_bits()) / 560), "Gold Lump", 1)
_a("chests", "What's in there?", "Open 12 chests.", "gift", 12, _s("chests"), "Star Orb", 3)
_a("found", "Eyes on the ground", "Pick up 100 things.", "bag", 100, _s("found"), "Lucky Clover", 1)
_a("shards", "Splinters", "Find 15 Song Shards.", "Song Shard", 15, _s("shards"), "Star Syrup", 2)
_a("shards30", "The song is whole", "Find all 30 Song Shards.", "Song Shard", 30, _s("shards"), "Aria Orb", 1)
_a("treasure", "X marks the spot", "Dig up a treasure.", "Treasure Map", 1, _s("treasures"), "Treasure Map", 1)
_a("treasure6", "Pirate queen or king", "Dig up six treasures.", "Treasure Map", 6, _s("treasures"), "Gold Lump", 2)
_a("fish", "Patience", "Land ten fish.", "fish", 10, _s("fished"), "Tide Orb", 5)
_a("fish60", "Old salt", "Land 60 fish.", "fish", 60, _s("fished"), "Tide Pearl", 1)
_a("photo", "Say cheese", "Take pictures of ten different species.", "camera", 10, lambda st: len({p[0] for p in st.photos}), "Prism Orb", 5)
_a("photo50", "Gallery", "Take pictures of 50 different species.", "camera", 50, lambda st: len({p[0] for p in st.photos}), "Shining Star", 1)
_a("cook", "Cook", "Cook 15 dishes.", "Cooking Pot", 15, _s("cooked"), "Grand Picnic", 1)
_a("recipes", "Master of the ladle", "Know every recipe.", "Cooking Pot", 16, lambda st: len(st.recipes), "Grand Picnic", 3)
_a("craft", "Handy", "Build ten things at a workbench.", "Toolbox", 10, _s("crafted"), "Gold Thread", 3)
_a("home", "Home, sweet home", "Put 15 pieces of furniture into your homestead.", "home", 15, lambda st: len(st.home.get("items", [])), "Bond Treat", 5)
_a("sanctuary", "A safe place", "Let six Wildlings live in the sanctuary.", "leaf", 6, lambda st: len(st.sanctuary), "Honey Cake", 3)
_a("pets", "Good boy, good girl", "Stroke your companion 50 times.", "heart", 50, _s("pets"), "Friend Ribbon", 1)
_a("talks", "Good listener", "Talk to people 150 times.", "talk", 150, _s("talks"), "Mood Tea", 1)
_a("rides", "All aboard", "Travel by boat, cart or glider 20 times.", "sea", 20, _s("trips"), "Star Orb", 3)
_a("quests5", "Helping hands", "Finish five side missions.", "quest", 5, _s("quests"), "Star Orb", 5)
_a("quests15", "Lirien thanks you", "Finish 15 side missions.", "quest", 15, _s("quests"), "Shining Star", 1)
_a("cup", "Champion of the Cup", "Win the Chorus Cup.", "trophy", 1, lambda st: int(st.has("cup_won")), "Gold Lump", 1)
_a("reverie", "The one who listened", "Beat Champion Reverie.", "crown", 1, lambda st: int(st.has("champion")), "Aria Orb", 1)
_a("deep10", "Down, down, down", "Reach depth 10 in the Undersong.", "cave", 10, lambda st: st.records.get("deep", 0), "Star Syrup", 3)
_a("deep25", "Bass", "Reach depth 25 in the Undersong.", "cave", 25, lambda st: st.records.get("deep", 0), "Shining Star", 2)
_a("story_a", "Thief's honour", "Finish the story of the stolen time.", "mask", 1, lambda st: int(st.has("A8_done")), "Dusk Crystal", 1)
_a("story_b", "Let there be noise", "Finish the story of the quiet.", "wing", 1, lambda st: int(st.has("B8_done")), "Leaf Crystal", 1)
_a("story_c", "All the verses", "Finish the story of the lost song.", "music", 1, lambda st: int(st.has("C8_done")), "Moon Crystal", 1)
_a("finale", "The Last Refrain", "Hear the whole Song.", "note", 1, lambda st: int(st.has("finale")), "Aria Orb", 1)
_a("echo", "Absolute pitch", "Repeat a melody of twelve notes.", "music", 12, lambda st: st.records.get("echo", 0), "Echo Bell", 1)
_a("wish", "Ten little wishes", "Toss ten coins into fountains.", "coin", 10, _s("wishes"), "Date Balls", 3)
_a("star", "Look up!", "See three shooting stars.", "star", 3, _s("shooting_stars"), "Star Sand", 3, True)
_a("worm", "Regular customer", "Sleep ten times.", "moon", 10, _s("slept"), "Moonplum Pudding", 1, True)

TITLES = [(0, "Traveller"), (6, "Pathfinder"), (14, "Friend of the Wild"), (24, "Songfinder"), (36, "Pride of Lirien"), (48, "Living Legend"), (len(A), "The Whole Song")]


def value(st, k):
    return min(A[k]["goal"], A[k]["fn"](st))


def title(st):
    n = len(st.achievements)
    return [t for need, t in TITLES if n >= need][-1]


def check(game):
    """Looks for something new; one at a time so that the messages do not pile up."""
    st = game.state
    for k, d in A.items():
        if k not in st.achievements and d["fn"](st) >= d["goal"]:
            st.achievements.add(k)
            st.add_item(d["item"], d["n"])
            game.toast("Achievement: " + d["name"], "%s x%d" % (d["item"], d["n"]) if d["n"] > 1 else d["item"], d["icon"], "gold", "achieve")
            return k
    return None
