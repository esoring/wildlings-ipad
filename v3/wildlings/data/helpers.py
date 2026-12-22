"""People with a part in the stories and with special work, in the same form as data/folk.py."""
from .folk import FOLK, people

people("prelude", """
= basil | Uncle Basil | basil | day home 2,3 / dusk home 5,5 / night home 9,6 | role=basil
= linden | Professor Linden | linden | day lab 9,4 / dusk lab 14,7 / night lab 14,7 | role=linden
= pip | Pip | pip | day map_house 8,5 / dusk 13,10 / night map_house 8,5 | role=friend
""")
people("ariamere", """
= maren | Maren | maren | day tide_hall 9,5 / night tide_hall 9,5 | role=warden
= orrin | Orrin | orrin | day conservatory 13,8 / dusk 26,15 left / night conservatory 13,8 | role=friend
""")
people("meadowsong", """
= barley | Barley | barley | day meadow_hall 8,5 / night meadow_hall 8,5 | role=warden
= rye | Rye | rye | day meadow_hall 11,5 / night meadow_hall 11,5 | role=warden
""")
people("chorus", """
= volta | Volta | volta | day spark_hall 9,5 / night spark_hall 9,5 | role=warden
= presto | Presto | presto | day 26,15 / night 26,15 | role=stand, if=B7_done
= largo | Largo | largo | day 27,15 / night 27,15 | role=stand, if=B7_done
= coda | Coda | coda | day foundation 6,8 / night foundation 6,8 | if=B8_done
  [first] I have sorted the whole library by silence. The quietest books are at the back.
  I used to think that rest was when nobody says anything. Now I sit next to the singing people and rest there.
  [finale] Sordina writes to me. The letters are short, and there are always little notes in the margins.
""")
people("embersong", """
= brasa | Brasa | brasa | day ember_hall 9,5 / night ember_hall 9,5 | role=warden
""")
people("rondo", """
= tolland | Tolland | tolland | day iron_hall 9,5 / night iron_hall 9,5 | role=warden
""")
people("canticle", """
= sefa | Sefa | sefa | day dune_hall 9,5 / night dune_hall 9,5 | role=warden
""")
people("cadenza", """
= isolde | Isolde | isolde | day frost_hall 9,5 / night frost_hall 9,5 | role=warden
= reverie | Reverie | reverie | day castle 13,6 / night champion_house 7,6 | role=reverie, if=finale
""")
people("world", """
= skip_strand | Ferryman Jory | sailor | day 35,69 / night 35,69 | role=skipper, port=strand, if=prologue_done
= skip_chorus | Ferrywoman Ama | swimmer_f | day 131,170 / night 131,170 | role=skipper, port=chorus
= skip_palmsong | Ferryman Tobbo | sailor | day 53,190 / night 53,190 | role=skipper, port=palmsong
""")
people("wild", """
= odette | Madam Odette | odette | day herbalist 4,4 / night herbalist 7,6 | role=odette
= tamsin | Tamsin | tamsin | day ranger_lodge 8,8 / night ranger_lodge 12,8 | role=friend
= juniper | Juniper | juniper_r | day ranger_lodge 3,9 / night ranger_lodge 3,9 | if=B6_done
  [first] I have a lot of birthdays to catch up on. Tamsin has kept a list. And a cake for each of them.
  They told us that the silence would help. It did help. It helped them.
  My Boltpup recognised me before I recognised myself.
  [B8] I sleep badly when it is too quiet now. Birk snores. It is perfect.
""")
people("ariamere", """
= sordina | Sordina | sordina | day conservatory 4,8 / night conservatory 4,8 | if=finale
  [first] ... Good day. You need not say anything. I have learned that I may start.
  I teach the little ones to count rests. They are terrible at it. They giggle in every single one. It is the best sound I know.
  Orrin comes by on Sundays. We play badly together, on purpose.
  Nullaby sleeps under the piano. When it dreams, it hums. Only one note so far. But what a note!
  [winter] I used to think that winter was the end of the song. It is only where the singer breathes.
""")

WARDENS = {
    # id: town, title, team after the finale is stronger; first line, after winning, later lines
    "maren": ("ariamere", "Tide Warden", ["Ottide", "Lotlet", "Padshell", "Starlet"]),
    "barley": ("meadowsong", "Meadow Warden", ["Fluffin", "Whiskit", "Sproutle"]), "rye": ("meadowsong", "Meadow Warden", ["Budlet", "Fawnlet", "Nibbit"]),
    "volta": ("chorus", "Spark Warden", ["Zapling", "Boltpup", "Plugbug", "Glimmlet"]), "brasa": ("embersong", "Ember Warden", ["Salamini", "Cinderwing", "Magmite", "Emberkit"]),
    "tolland": ("rondo", "Iron Warden", ["Nuggit", "Cogling", "Chimlet", "Boltpup"]), "sefa": ("canticle", "Dune Warden", ["Dunefin", "Sphinkit", "Fennik", "Stinglet"]),
    "isolde": ("cadenza", "Frost Warden", ["Frostail", "Snowpuff", "Pengwee", "Flurrkin"]),
}
WARDEN_LINES = {
    "maren": ["The lake is calm today. I do not trust it. A calm lake has plans.", "Water always finds a way. If it does not, it simply waits. I like that about it.", "Practise with me again whenever you like. I am always here. The lake is as well."],
    "barley": ["Rye has the better memory. I have the better jokes.", "Rye laughs at my jokes. Two days later."], "rye": ["Barley has the better jokes, he says. That was the joke.", "I am the elder. By eleven minutes. They were wonderful."],
    "volta": ["Wait, wait, wait, say that again, louder, I have a generator running!", "New idea! No, newer idea! No, wait, that was the first one again!"],
    "brasa": ["You look cold. Everybody looks cold. Sit down by the fire.", "A fire needs three things: air, wood and somebody who tells stories next to it."],
    "tolland": ["Hm.", "Good iron. Good people. Same thing: needs warmth, needs time."],
    "sefa": ["The desert forgets nothing. It only takes its time to say it.", "Count your steps in the sand. Then look back. Somebody has always come along with you."],
    "isolde": ["Straighten up. Chin up. Smile only when it is worth it. That was worth it.", "Cold is not the opposite of warm. It is what makes you notice it."],
}
FRIEND_LINES = {
    "pip": """
[first] So you are travelling, and I am drawing where you have been. I would say that is a fair deal. You get the blisters.
The map gets better with every step you take! Seriously, take more steps.
Look at the coastline from up here! No, do not look at me, look at the coastline!
My Trillet sings when it finds something. It sings for everything. Yesterday it found a wall.
I have run out of pencils again. I do not know where they all go. Honestly. No idea. Why are you looking at me like that?
[night] Night-time is the best time. Everything looks as if somebody had drawn it with a single line.
[rain] Rain! Protect the paper! Protect ME, I am wearing the paper!
[storm] In this wind you could fly. I mean, if one could fly. Which one cannot. Of course.
[snow] White on white. That is the hardest map there is. I love it.
[A1 !A8] Did you see it? The chase along the quay? I mean, I did not. I was asleep. Somebody told me. In great detail.
[A3 !A8] Rubato is said to be quite good-looking. For a thief. People say. In general.
[A5 !A8] What? A glove? Ink? Half of Prelude has ink on their fingers! I have ink in my EAR.
[A8] No more pencils to sharpen. I can say it now: "I have to steal something, be right back." It feels wonderful.
[A8] My grandmother's name is on the wall again. I read it every time we pass. It never gets boring.
[A8] The mask? It hangs next to my bed. Sometimes it winks. That is the light. Probably.
[allegro] I have measured this road in steps. 214 for me, 311 for Dad, one for a Gustwing.
[tacet] A map of the desert is a letter with nothing in it, and yet it says something.
[refrain] There is no map of this place. I looked at the paper for a long time and then only wrote down: listen.
""",
    "tamsin": """
[first] Rule one: quiet feet. Rule two: open ears. Rule three: I carry the food.
See that? Bent grass, three toes, light step. A Joeyjab. In a hurry. Late for something.
If you sneak, they stay. If you run, they run. With people it is the same, by the way.
I count the voices every morning. That was my job even before anybody paid me for it.
Not every Wildling wants to come along. The ones that do let you know.
[night] The night shift begins. Now it is the turn of everybody with big eyes.
[rain] Good. Rain wipes away old tracks. The new ones are the honest ones.
[storm] Away from the ridge. Now. Nice view, though.
[spring] First flowers, first eggs, first ranger with hay fever. That is me.
[!B6 B1] Juniper would have liked it here. Would like it here. I say "would like". I insist on that.
[B6] Juniper laughs again. It sounds rusty. I could listen to it all day.
[B8] Listen. No, properly. Hear how many there are? I stopped counting this morning. On purpose.
[murmurwood] I know every tree here by name. That is Gerda. Do not tell her that I called her crooked.
[tacet] The desert is not empty. It is only very well tidied up.
[mirewater] Step where I step. And where I do not step, do not step.
[tremolo] Up here you can hear your own heart. Good beat you have there.
""",
    "orrin": """
[first] I wanted to say something, but there was such a beautiful rest just now. ... Go on, it is over.
Do you hear that? The gate, the wind, your boots. In three-four time. The world waltzes, and nobody dances.
I lost my way three times today. Every time the way was better than the one I had wanted.
My Chimlet does not like B minor. We have agreed that we will respect that.
I collect sounds. This one here I have named after you. It is the crunch when you walk fast.
[night] At night the melody of the day echoes once more, only softer. Then you can finally understand the words.
[rain] Rain on leaves, rain on water, rain on Orrin. Three different instruments.
[storm] Thunder! The timpani have woken up!
[autumn] Leaves fall in descending fourths. Well, most of them.
[C5 !finale] That lullaby in the stone. I have always known it. I only never knew where from.
[C8] The fifth verse. I still hear it. More precisely, I still do not hear it. You know what I mean.
[finale] My sister snores in C major. You would never have thought it of her, would you?
[legato] The lake breathes in, the lake breathes out. The first musician of Lirien.
[tacet] Here it is so quiet that you can hear yourself think. I think: hm-hm-hm-hmmm.
[chorus] So many voices at once. If you do not fight it, it becomes a choir.
""",
}


def _lines(txt):
    out = []
    for l in txt.strip().split("\n"):
        cond = []
        while l.startswith("["):
            c, _, l = l[1:].partition("]")
            cond.append(c)
            l = l.strip()
        out.append((" ".join(cond), l))
    return out


FRIEND_LINES = {k: _lines(v) for k, v in FRIEND_LINES.items()}
__all__ = ["FOLK", "WARDENS", "WARDEN_LINES", "FRIEND_LINES"]
