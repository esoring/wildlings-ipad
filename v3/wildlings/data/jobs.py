"""Facts for the people with a job: cups, photo wishes, riddles, swaps."""

# trainers of the Cup: name, look, team
_T = [
    ("Fritz the Quick", "acrobat", ["Zapling", "Peeplet", "Whiskit", "Joeyjab"]), ("Lady Amalia", "noble_f", ["Whiskit", "Budlet", "Trillet", "Lotlet"]), ("Iron Greta", "engineer", ["Cogling", "Nuggit", "Boltpup", "Dillo"]),
    ("Captain Hauke", "captain", ["Bubblop", "Gullip", "Pinchell", "Jellop"]), ("Spore-Paul", "gardener", ["Shroomp", "Puffume", "Mossnail", "Budlet"]), ("The Great Zampano", "mystic", ["Hootle", "Maskling", "Wispur", "Chimlet"]),
    ("Little Mia", "kid_f", ["Fluffin", "Snowpuff", "Nibbit", "Fawnlet"]), ("Sandstorm-Said", "nomad", ["Dunefin", "Fennik", "Stinglet", "Gecklet"]), ("Rock'n'Rolf", "rocker", ["Pebblit", "Zapling", "Magmite", "Dillo"]),
    ("Grandpa Fuse", "grandpa", ["Coalump", "Salamini", "Cinderwing", "Plugbug"]),
]
_S = [
    ("Fritz the Quick", "acrobat", ["Voltaur", "Gustwing", "Stalkat", "Boxaroo", "Stormtalon"]), ("Lady Amalia", "noble_f", ["Stalkat", "Bloomelle", "Maestrill", "Lotusage", "Auralis"]), ("Iron Greta", "engineer", ["Cogitron", "Ferrox", "Mechanine", "Armordillo", "Drillmole"]),
    ("Captain Hauke", "captain", ["Coralisk", "Pelicrest", "Clawdron", "Medusail", "Walrumble"]), ("Spore-Paul", "gardener", ["Fungrim", "Smogre", "Shellmoss", "Bloomelle", "Elderoak"]), ("The Great Zampano", "mystic", ["Mystrix", "Masquire", "Phantorch", "Carillune", "Sphynxar"]),
    ("Little Mia", "kid_f", ["Hopscarf", "Blizzbear", "Hoardle", "Stagrove", "Constellar"]), ("Sandstorm-Said", "nomad", ["Sandrake", "Miragex", "Scorpex", "Basilisun", "Saguardo"]), ("Rock'n'Rolf", "rocker", ["Bouldrum", "Voltaur", "Volcadon", "Armordillo", "Gargrim"]),
    ("Grandpa Fuse", "grandpa", ["Coalump", "Salamagma", "Cinderwing", "Ampede", "Flarelynx"]),
]
_G = [
    ("Maren", "maren", ["Rapidotter", "Lotusage", "Lilytort", "Constellar", "Abyssurge"]), ("Barley", "barley", ["Hopscarf", "Stalkat", "Elderoak", "Boxaroo", "Stagrove"]), ("Rye", "rye", ["Bloomelle", "Stagrove", "Hoardle", "Papillume", "Fungrim"]),
    ("Volta", "volta", ["Voltaur", "Mechanine", "Ampede", "Lumenaut", "Pixelynx"]), ("Brasa", "brasa", ["Salamagma", "Volcadon", "Cinderwing", "Pyrolynx", "Coalump"]), ("Tolland", "tolland", ["Ferrox", "Cogitron", "Carillune", "Drillmole", "Bouldrum"]),
    ("Sefa", "sefa", ["Dunewyrm", "Sphynxar", "Miragex", "Scorpex", "Basilisun"]), ("Isolde", "isolde", ["Aurorfox", "Blizzbear", "Emperice", "Flurrkin", "Glacimaw"]), ("Orrin", "orrin", ["Carillune", "Lotusage", "Blizzbear", "Maestrill", "Auralis"]),
]
CUP = [
    dict(id="bronze", name="Bronze Cup", chimes=3, fee=300, level=15, plus=0, people=_T, coins=2500, rep=10, prize=[("Big Drum", 1), ("Star Orb", 5)]),
    dict(id="silver", name="Silver Cup", chimes=5, fee=600, level=24, plus=1, people=_S, coins=5000, rep=20, prize=[("Shining Star", 1), ("Star Syrup", 3)]),
    dict(id="gold", name="Golden Cup", chimes=7, fee=1000, level=34, plus=3, people=_G, coins=12000, rep=40, prize=[("Aria Orb", 1), ("Shining Star", 2)]),
]

# what the photographer still needs: text, conditions, reward, how many
PHOTO_TASKS = [
    ("any Wildling at all, just so that I see that you can do it", {}, "Glow Orb", 3), ("a sharp picture (quality 70 or better)", {"good": 70}, "Swift Orb", 4),
    ("a Wildling of the Bug type", {"type": "BUG"}, "Silk Thread", 4), ("a Wildling at night", {"phase": "night"}, "Moonlit Orb", 3), ("a Wildling in the rain", {"weather": ("rain", "storm")}, "Rain Cape", 1),
    ("something that swims", {"type": "WATER"}, "Tide Orb", 5), ("life in the desert", {"zone": "tacet"}, "Sun Crystal", 1), ("a Wildling in the snow", {"zone": "tremolo"}, "Frost Crystal", 1), ("a dragon", {"type": "DRAKE"}, "Star Syrup", 2),
    ("a perfect picture (quality 95 or better)", {"good": 95}, "Shining Star", 1), ("a Wildling in a rare colour", {"rare": True}, "Star Syrup", 5),
    ("one of the four spirits of the seasons", {"species": ("Vernalope", "Solstallion", "Equinoxen", "Boreowl")}, "Aria Orb", 1),
]

# question, answers, number of the right one, reward, how many
RIDDLES = [
    ("I have teeth, but I do not bite. I have a back, but I never carry a load. In your hair I sing.", ["A saw", "A comb", "A Nibbit"], 1, "Study Beads", 1),
    ("The more you take away from me, the bigger I get.", ["A hole", "A cake", "The night"], 0, "Star Orb", 4),
    ("I am always coming, but I never arrive.", ["The ferry", "Tomorrow", "The echo"], 1, "Moon Bead", 1),
    ("Whoever makes me says nothing of me. Whoever has me does not know me. Whoever knows me does not want me.", ["A secret", "False coins", "A soup by Uncle Basil"], 1, "Star Syrup", 2),
    ("I speak every language and have learned none.", ["The wind", "The echo", "A bard"], 1, "Voice Drops", 1),
    ("I am light as a feather, and yet the strongest cannot hold me for ten minutes.", ["A butterfly", "Their breath", "A thought"], 1, "Tuning Fork", 1),
    ("In spring I please you, in summer I cool you, in autumn I feed you, in winter I warm you.", ["A tree", "A house", "A friend"], 0, "Star Syrup", 3),
    ("I am at the beginning of the rest, in the middle of every breath, and at the end of the Song. Say my name, and I am gone.", ["The refrain", "Silence", "The musician"], 1, "Shining Star", 1),
]

# wanted, offered, Chimes needed
TRADES = [
    ("Fluffin", "Zapling", 0), ("Nibbit", "Boltpup", 0), ("Croakle", "Lotlet", 0), ("Peeplet", "Glimmlet", 0), ("Whiskit", "Duskit", 0), ("Mossnail", "Padshell", 0), ("Pebblit", "Crystite", 1), ("Rascoon", "Fennik", 1),
    ("Beetlit", "Mantling", 1), ("Bubblop", "Pupseal", 1), ("Hootle", "Echowing", 1), ("Gullip", "Zephyrling", 2), ("Joeyjab", "Maskling", 2), ("Zapling", "Glitchit", 2), ("Budlet", "Skimmerix", 2), ("Plugbug", "Cogling", 2),
    ("Dillo", "Sphinkit", 3), ("Magpix", "Chimlet", 3), ("Salamini", "Emberkit", 4), ("Ottide", "Puddlet", 4), ("Budlet", "Sproutle", 4), ("Gecklet", "Dunefin", 4), ("Snowpuff", "Frostail", 4), ("Cogling", "Runeguard", 5),
]

WARDEN_EARLY = {
    "maren": "The *Tide Chime* hangs in its case and rings when the lake is in a good mood. If you want to duel for it, first show me that you can listen.",
    "barley": "The *Meadow Chime*? Rye has it. No, I have it. No, wait...", "rye": "The *Meadow Chime* is safe. Barley just does not know where. That is how it is safe.",
    "volta": "The *Spark Chime* is in the strongroom! Three locks! FOUR! I have just invented a fourth one!", "brasa": "The *Ember Chime* is where it is warm. Come back when you have been warmed up a little, too.",
    "tolland": "Iron Chime. Safe. ... Very good safe.", "sefa": "The *Dune Chime* lies in the temple, and the temple lies in the sand, and the sand has patience. Do you?",
    "isolde": "The *Frost Chime* belongs to those who keep a cool head. At the moment your nose is redder than your head is cool.",
}
