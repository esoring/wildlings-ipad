"""The people of Lirien: who they are, where they are at what time, and what they have to say.

One block for each person:   id | name | look | where, when                                  | extras
Where and when: "day 19,14 w3 / dusk 18,18 / night baker_house 6,7 / wet home 4,5". Numbers are tiles of the town, a
word before them is a house of the town ("wild/crossroads_inn 4,4" for lone houses). Hours that are not named take
the one before. "wet" is used in rain, storms and snowfall. w3 = strolls 3 tiles, a direction = looks that way.
Extras: role=..., gift=Item (for those who come by on three different days).
Lines may start with conditions in brackets: [first] [rain] [night] [spring] [A3] (a finished chapter) [!B5] [gift] ...
"""
FOLK = {}


def people(place, txt):
    who = None
    for l in txt.strip().split("\n"):
        l = l.strip()
        if not l:
            continue
        if l.startswith("="):
            w = [s.strip() for s in l[1:].split("|")]
            who = dict(id=w[0], name=w[1], look=w[2], spots=_spots(place, w[3]), lines=[], place=place)
            for e in (w[4].split(",") if len(w) > 4 and w[4] else ()):
                k, _, v = e.strip().partition("=")
                who[k] = v or True
            FOLK[w[0]] = who
        else:
            cond = []
            while l.startswith("["):
                c, _, l = l[1:].partition("]")
                cond.append(c.strip().replace(" ", "_") if "has:" in c else c.strip())
                l = l.strip()
            who["lines"].append((" ".join(cond), l))


def _spots(place, s):
    out = {}
    for part in s.split("/ "):
        w = part.split()
        when, w = w[0], w[1:]
        house = None
        if "," not in w[0]:
            house, w = w[0], w[1:]
        x, y = (int(v) for v in w[0].split(","))
        d, wander = "down", 0
        for o in w[1:]:
            if o[0] == "w" and o[1:].isdigit():
                wander = int(o[1:])
            else:
                d = o
        m = "%s:%d,%d" % (place if house is None else house if "/" in house else "%s/%s" % (place, house), x, y)
        for k in when.split("+"):
            out[k] = (m, d, wander)
    return out


people("prelude", """
= ilse | Harper Ilse | healer | day haven 6,3 | role=healer
= bram | Bram | clerk | day shop 1,3 | role=clerk
= quill | Mr. Quill | man_b | day map_house 6,4 / night map_house 11,6
  [first] Mind the ink! Oh, it is you. Alda's grandchild. Pip has talked about nothing else since breakfast.
  My mother drew the first map of all Lirien. Every road, every rock. People do not like to talk about her any more. I do.
  [A2] Have you seen Pip? No? She said she had to sharpen pencils. In the middle of the night.
  [A4] Strange. My best roll of black cloth is gone, and there is candle wax on the roof.
  [A7 !A8] A mother who was no thief, and a daughter who... no. Forget it. More tea?
  [A8] They have put my mother's name back on the wall of the Conservatory. I went there twice, just to read it.
  [night] Maps are best drawn at night. Nobody walks across them.
  [rain] Rain! Quick, the window, the coastline is getting wet!
= semolina | Semolina | baker | day baker_house 3,4 / dusk 17,17 w1 / night baker_house 4,6 | gift=Honey Cake
  [first] Fresh rolls! Well, they were fresh when the sun came up. Take one, you look like a sailor.
  The secret of good bread? You have to hum to the dough. In F major.
  [autumn] Pumpkin season! Everything is orange. The rolls, the cakes, my apron.
  [winter] The Fluffins sleep on my window sill because the oven is behind it. I pretend not to notice.
  [gift] You keep coming back, so you must like my baking. This one is not for sale, it is for you.
  [dusk] The day is over when the last roll is gone. I ate the last roll.
= rudi | Rudi | farmer | day mill 4,6 / dusk 31,11 left / night mill 6,7
  [first] The mill grinds by itself when the wind is right. All I have to do is listen for the wrong noises.
  [S_whiskit] That Whiskit of mine follows your partner's tracks now. It has good taste.
  [storm] In a storm like this the sails sing a full octave higher!
  My grandfather built the mill. My grandfather was also the one who built it in the wrong direction. We turned it later.
= tilly | Tilly | kid_f | day 18,15 w3 / dusk 16,12 w2 / night baker_house 8,7 / wet baker_house 7,7 | gift=Friend Ribbon
  [first] Are you the one from the ferry? With the MASKED THIEF? Tell me everything. Slowly. I am writing it down.
  If you run around the fountain seven times, you get dizzy. That is all. I tried it.
  [rain] I am not wet. The rain is wet.
  [A3] In my book, Rubato is now a prince with a secret sorrow. I am on page forty.
  [A8] I KNEW it. I mean, I did not know it. But I would have known it by page ninety!
  [gift] I made this for your partner. It took me three days and one tablecloth. Please do not tell Mum about the tablecloth.
  [spring] Spring smells like cherry trees and wet Fluffin.
= wren | Grandma Wren | grandma | day 19,17 / dusk 20,17 left / night elder_house 6,5 / wet elder_house 6,5 | gift=Star Syrup
  [first] You have Alda's nose. And her way of standing there as if the ferry had left without you.
  Alda and Ottilie, they were always together. One drew the maps, the other one got lost with them.
  [A6] Ottilie Quill... there, I have said it. For twenty years nobody has said it in this square.
  [B8] It is so loud again in the mornings. I had forgotten how loud. How lovely!
  [gift] Alda gave me this the day she left. "For someone who has a way to go", she said. I am staying. You are not.
  [night] At my age one does not sleep. One listens with closed eyes.
= alder | Grandpa Alder | grandpa | day 6,21 left / night elder_house 3,5 / wet elder_house 3,5
  [first] Forty years I have been fishing in this pond. There are no fish in it. That is why it is so peaceful.
  [has:Fishing Rod] A rod! Good. When the float dips, wait for the second dip. The first one is a joke.
  [winter] If the pond freezes, I sit here all the same. It is about the principle.
  Croakles sing in thirds. Except the one over there. The one over there is a composer.
= anselm | Anselm | courier | day 12,14 w3 / dusk 25,15 w2 / night haven 12,7
  [first] Letters for Quill, letters for Quill, letters for Quill... half of Lirien wants a map and the other half wants a different one.
  [S_parcel] Since you took that parcel off me I have had time to look up. There is a sky! Did you know?
  I walk from Prelude to Ariamere and back in one day. With Swift Boots it would be half a day. With a boat it would be wet.
  [snow] Snow on the letters makes the ink run. Yesterday Mrs. Marga got an invitation to a "bull".
= emil | Emil | scholar | day lab 12,8 / night lab 8,9 up
  [first] I count Wildlings for the professor. Yesterday I counted 412. Then one of them moved.
  Every Wildling hums, all the time. We just need the machine to hear it. The professor does not need the machine.
  [caught>40] More than forty kinds in your Wildex! I have only counted that far. In numbers, I mean.
  [B5] Vernalope walks again! The professor cried into the measuring instruments. We had to recalibrate.
= jonna | Jonna | gardener | day 9,11 w2 / dusk 25,10 / night home 9,8 / wet mill 3,8
  [first] These tulips are planted in the shape of a treble clef. You can only see it from the mill.
  [spring] Look at that! And I did nothing. Well, I got up at five every day for eight weeks.
  [B2] I stood watch over my tulips for one night. Only a Nibbit came. It took one and left a nut.
  [autumn] I am raking the leaves into piles. A Whiskit is raking them out again. We are a good team.
""")
people("ariamere", """
= nerin | Harper Nerin | healer | day haven 6,3 | role=healer
= lotte | Lotte | clerk_f | day shop 1,3 | role=clerk
= delphine | Delphine | cook | day cafe 2,3 | role=cook
  [first] Welcome to the Second Movement! Sit wherever you like. Except there. That is where the poet sits.
  The secret of my soup is that Basil taught me and does not know I changed it.
= corvin | Corvin | worker | day luthier_house 3,5 / dusk 9,18 w1 / night luthier_house 8,6
  [first] Knock on wood and it tells you what it wants to become. This one wants to be a cello. That one wants to be left alone.
  [C1] You found three sounds at the lake? I have been looking for the fourth string of my life for thirty years.
  The best wood comes from trees that have fallen by themselves. They have already said everything they had to say.
= sybil | Sybil | noble_f | day cafe 10,6 / dusk 23,16 / night poet_house 4,6 / wet poet_house 4,6 | gift=Moonplum Pudding
  [first] "O lake, thou..." no. "O thou lake..." no. Say, does anything rhyme with "Croakle"?
  [rain] Finally! Rain! I have had a rain poem ready since April.
  [A1] "He came by night, he left a rose..." It writes itself! That thief is a gift to literature.
  [gift] My poem is finished. It has one word: "Lake." Take this to celebrate with me.
  [night] The moon on the water. Every poet has written about it, and it still shows up. That is dedication.
= aurel | Aurel | painter | day 11,8 up / dusk 8,8 up / night painter_house 8,7 / wet painter_house 4,5
  [first] Do not move! You are standing exactly where the picture needs somebody. Thank you. You may move again.
  [S_painter] Your sketches are in the picture now. The tiny dot there, that is you. You look heroic, for a dot.
  [autumn] Orange, orange, orange. I have run out of orange!
  [winter] White paint is cheap in winter. You simply leave the canvas empty.
= moss | Old Moss | fisher | day 10,7 up / dusk 4,7 up / night fisher_house 5,4
  [first] Psst. Lake Legato has a fish in it that is older than the Conservatory. It bit through my boat.
  [fished>4] You have the patience for it. I can see it in the way you stand.
  [night] At night the big ones come up to listen to the piano on the square.
  Some say the lake is so round because someone once sang one note for a hundred years.
= albin | Maestro Albin | noble | day conservatory 12,9 up / dusk conservatory 10,7 / night cafe 7,6
  [first] The Conservatory of Ariamere! Four hundred years of music, and still nobody has fixed the third step.
  [C1] Orrin was my best student. He never played from the page. He said the page was in the way.
  [A3] Stolen! In front of two hundred guests! What a dramatic pause. I mean, what a scandal.
  [B8] They want to give Sordina a room here again. I have said yes. A small one. With good acoustics.
= linnea | Linnea | girl | day conservatory 7,9 / dusk 24,16 w2 / night luthier_house 5,6
  [first] I have to practise the same bar until it is right. It has been the same bar since Tuesday.
  [C4] You have heard three verses of the Song? With your own ears? Please hum it. Just once. Please.
  My violin teacher says I play like a Croakle. I know a Croakle. It is really good!
= pia | Pia | kid_f | day 20,14 w3 / night fisher_house 7,7 / wet fisher_house 7,7
  [first] There are 212 coins in the fountain. Moss says I am not allowed to say how I know.
  [summer] Too hot for shoes. Too hot for school. Not too hot for ice cream.
  [has:Skiff] You have a BOAT? Can it be my boat too? On Sundays?
= florin | Florin | bard | day 25,14 left / dusk 25,15 left / night wild/crossroads_inn 14,5 | gift=Tuning Fork
  [first] Requests? I know eleven songs. Nine of them are about the lake.
  [C8] They say you have heard the fifth verse. They say it cannot be sung. How am I supposed to earn my living with that?
  [gift] A good listener is worth more than a full hat. Take this. It is always right, that is more than I can say of myself.
  [storm] I play louder than the thunder! The thunder has better timing.
""")
people("cadenza", """
= sorrel | Harper Sorrel | healer | day haven 6,3 | role=healer
= egon | Egon | clerk | day shop 1,3 | role=clerk
= eleonore | Lady Eleonore | noble_f | day castle 12,7 / dusk castle 4,9 / night castle 16,8
  [first] Welcome to Castle Cadenza. Please admire the ceiling. It took ninety years and three painters, and everybody looks at the floor.
  [A7] Two young people chasing each other across my roof at midnight. In my youth we at least asked first.
  Once a year the best trainers of Lirien play on our Grand Stage. The rest of the year we play cards.
= rupert | Lord Rupert | noble | day castle 22,9 / night castle 21,9
  [first] A cadenza, young friend, is the moment when the orchestra falls silent and one musician may show off. We built a castle for it.
  [A7] The Chime was in the clock. Then it was in the soup tureen. Then it was gone. I had soup down my front.
  [winter] Do you know what the best thing about a cold castle is? No? Neither do I.
= quentin | Sir Quentin | knight | day 26,17 / night 26,17
  [first] Halt! Who... ah. You may pass. Everybody may pass. I just like saying halt.
  [night] The night watch is quiet. The armour is not. I squeak at every quarter to.
  [snow] The helmet collects snow. After an hour I am a snowman with a pension.
  [A7] He ran past me. HE RAN PAST ME. On the ROOF. I was guarding the DOOR!
= marga | Marga | woman_b | day weaver_house 3,5 / dusk 12,23 w1 / night weaver_house 8,7 | gift=Gold Thread
  [first] Every stage curtain in Lirien was woven here. You have probably fallen asleep in front of one of them.
  [gift] You always wipe your boots. That deserves something golden.
  [B8] New curtains for the great hall in Canticle! After twenty years! I have not slept. Look how straight this is.
= nox | Nox | scholar_f | day observatory 9,8 / night observatory 7,6 up
  [first] By day I look at the sun through dark glass. By night I look at everything else.
  [night] There, next to the Lyre: that star was not there last week.
  [C6] The winter verse and the northern lights have the same rhythm. I have measured it. I sat down for a while afterwards.
  The land has four quarters, and the seasons walk from one to the next, like voices in a round. Only here in the north, winter holds the long note.
= nils | Nils | boy | day 15,14 w1 / dusk 13,16 w2 / night knight_house 6,7
  [first] This is a snowman. That is a snowman too. The big one over there is Sir Quentin.
  [S_snowman] First place! My snowman is famous now. It has asked for an agent.
  [caught>60] Do you have a Snowpuff? A big one? A REALLY big one?
= britta | Britta | lass | day 16,12 w1 / dusk 37,16 w2 / night weaver_house 6,7
  [first] Do not eat the yellow snow. It is lemon ice cream. It is MINE.
  [summer] In the south people are going swimming now. Here we are going to put on a THINNER scarf.
= lumi | Lumi | winter_f | day 24,18 w3 / dusk 28,18 w2 / night skater_house 7,7 | gift=Feather Anklet
  [first] I skate on anything that holds still. Yesterday it was the soup kitchen's yard. It was not entirely frozen.
  [gift] You run around all day in those boots. My grandmother tied this around her ankle when she won the silver blade.
  [B7] The Spire has stopped humming! Now one can hear the ice sing. It does that, you know. It sings when it freezes.
""")
people("rondo", """
= brannoc | Harper Brannoc | healer | day haven 6,3 | role=healer
= hedda | Hedda | clerk_f | day shop 1,3 | role=clerk
= gudrun | Gudrun | worker | day smith_house 5,5 / dusk 22,8 / night smith_house 8,7
  [first] Speak up! I have been hitting iron for thirty years. I hear only the important things.
  [B4] That drill. No craft in it. All that power and no listening. I would have been ashamed.
  A good hammer has its own note. Mine is a B flat. My sister's is an A. Family dinners are difficult.
= tonio | Tonio | man | day potter_house 4,6 / dusk 5,17 w1 / night potter_house 7,6 | gift=Date Balls
  [first] Volcano ash makes the best glaze. If only the volcano were not so attached to it.
  [gift] A pot is only finished when somebody has eaten out of it. Do me the honour.
  My pots all have a small mistake. That is so the clay knows we are friends.
= bastian | Bastian | miner | day 31,8 / dusk 13,17 / night miner_house 6,6
  [first] The mine goes deeper than the church tower is high. We do not have a church tower. That is how deep it is.
  [B4] The Ferrox are back in the lower tunnels. They greet us now. It takes the whole shift.
  [!B4 B1] They have closed the lower tunnels. "Rest", it says on the sign. Since when do stones need rest?
= hanne | Hanne | miner_f | day miner_house 5,7 / dusk 15,18 / night miner_house 8,7
  [first] I find things. Amber, crystals, once a whole boot. The boot was from the year 300. The foot was not in it.
  [S_fossil] A Skimmerix! After ten thousand years somebody has woken it up, and it was HUNGRY. I understand it well.
  [rain] Rain washes the old coins out of the slopes. After a shower I never look up.
= elke | Elke | grandma | day weaver2_house 3,5 / dusk 25,24 / night weaver2_house 6,7
  [first] Autumn colours, that is all I weave. When you live in Rondo you have the pattern in front of the window.
  [autumn] There! That tree! That red! Do not blink, tomorrow it will be on the ground.
= florian | Florian | gardener | day 31,22 w2 / dusk 24,17 w2 / night gardener_house 7,6 / wet gardener_house 7,6 | gift=Leaf Crystal
  [first] My biggest pumpkin last year was as big as a Mossnail. It turned out that it was a Mossnail.
  [autumn] Three hundred pounds, and still growing! I sing to it. Pumpkins like marches.
  [gift] This was in the middle of my best pumpkin. No idea how it got in. You will know what to do with it.
= pendel | Master Pendel | clockmaker | day clocktower 4,7 / night clocktower 7,8 | gift=Old Gear
  [first] Tick. Tock. Do you hear that? The tock is late. The tock has been late since the storm twenty years ago.
  [S_gears] Tick, tock, tick, tock. Perfect! I do not know what to do with myself any more.
  [B8] A Metronome that big... I made a wheel for it, when I was young. I did not ask what it was for. One should always ask.
  [gift] Every clock leaves one wheel over. Nobody knows why. This one is yours.
= amalia | Curator Amalia | scholar_f | day museum 9,8 / dusk museum 12,8 / night museum 5,6
  [first] Museum of Made Things! Everything here was made by somebody who said: just five more minutes.
  [A5] Even the safe that never opened has been opened. I have put it next to the door that never closed.
  [C5] A plaque from the great concert... with a name scratched out. We do not scratch out names here. I will find out who it was.
  [A8] Ottilie Quill, mapmaker. I polished the letters myself.
""")
people("meadowsong", """
= clover | Harper Clover | healer | day haven 6,3 | role=healer
= posy | Posy | clerk_f | day shop 1,3 | role=clerk
= jost | Jost | farmer | day 29,19 w2 / dusk 25,14 w1 / night farm_house 6,7 / wet farm_house 6,7 | gift=Harvest Pie
  [first] Wheat grows in four-four time. Barley in three-four. That is why you never sow them next to each other.
  [B2] They came for my scarecrows! Who puts a machine into a scarecrow? It had such a kind face.
  [autumn] Harvest! If you have hands, take a basket. If you have paws, get off the basket.
  [gift] You walked around my field and not through it. That is rarer than a rare Fluffin.
= magda | Magda | farmer_f | day 34,24 w2 / dusk 33,14 w1 / night farm_house 9,6 / wet farm_house 9,6
  [first] The left row is mine, the right row is the Nibbits'. We have an agreement. They do not know about it.
  [B2] It was so quiet on the fields that I could hear the clouds. I never want to hear the clouds again.
  [spring] Everything at once! Sowing, weeding, lambing, and Jost has lost his hat.
= oda | Oda | grandma | day weaver3_house 5,7 / dusk 8,13 / night weaver3_house 6,3
  [first] I knit with the wool of my old Hopscarf. She brings it to me herself. She has very clear ideas about the colour.
  [winter] Scarves for everybody! Even for the bronze Fawnlet.
  [homestead] So you are the new neighbour. Welcome! At seven in the morning it gets loud. That is me. I sing.
= hinnerk | Hinnerk | fisher | day 34,29 left / night fishing_hut 3,6 | role=fishing
  [first] Moin.
  [again] Moin moin. That was a lot of talking for one day.
  [fished>9] Hm. Good.
= lasse | Lasse | boy | day 18,14 w2 / dusk 14,13 w3 / night farm_house 4,7 / wet meadow_hall 9,9
  [first] I can whistle so that the Joeyjabs come! I cannot whistle so that they go away again.
  [A2] Three twins in the barn! I said from the beginning that the third one did not count right.
  [has:Whistle] That is Rudi's whistle! Everybody in the village has tried it. Nobody has washed it.
= mia | Mia | girl | day 21,17 w2 / dusk 18,17 w2 / night weaver3_house 7,7 / wet weaver3_house 7,7
  [first] This is the bronze Fawnlet. If you stroke its nose, you get a wish. Its nose is already very thin.
  [B8] My Fluffin sings again! Off-key, just like before!
= willa | Willa | ranger_f | day 8,22 / dusk 9,22 / night haven 11,8 / wet weaver3_house 8,6 | role=sanctuary
  [first] This fence is not there to keep Wildlings in. It is there so that people wipe their feet. This is the *Sanctuary of Meadowsong*.
= lark | Lark | woman | day 40,13 w1 / night farm_house 3,7 | gift=Wild Honey
  [first] The bees do not sting if you greet them in the right order. Eldest first.
  [gift] They have made too much, on purpose. They like you. They told me. By dancing.
  [rain] When it rains, bees play cards. I am convinced of it.
""")
people("chorus", """
= juno | Harper Juno | healer | day haven 6,3 | role=healer
= sanna | Sanna | clerk_f | day shop 1,3 | role=clerk
= theo | Theo | clerk | day shop 7,3 | role=sheets
= ruben | Ruben | merchant | day shop 13,3 | role=trader
= vox | Vox | referee | day arena 5,12 / night arena 5,12 | role=cup
= bruno | Bruno | cook | day cafe 2,3 | role=cook
  [first] Coffee so strong that the spoon stands up and leaves by itself. What can I do for you?
= pause | Miss Pause | hush_f | day foundation 9,4 / night foundation 9,4
  [first] Welcome to the Sordine Foundation for Rest. Please lower your voice. Lower. Lower. Thank you.
  [A3] The exhibition is closed. The display case is empty. I would prefer not to talk about it, and I prefer not to talk about anything.
  [B8] We are a library now. It turns out that I was born for this.
= brine | Captain Brine | captain | day 34,25 / dusk 31,25 / night captain_house 6,7
  [first] The Andantino is loading. She is always loading. If she ever stops loading, she sinks.
  [S_skiff] That skiff of yours sails like a dream. A wobbly dream, but a dream.
  [storm] Nobody sails in this! Except the grey ship out there. But that one has been sailing in it for eighty years.
  [A8] A masked thief on my mast, and I took him for a flag. Him. Her. Well, a fine flag!
= rosa | Rosa | woman | day 33,20 w2 / dusk 25,14 / night flat_a 4,8 / wet flat_a 4,8
  [first] Everybody in Port Chorus talks at the same time. You get used to it. You simply talk as well.
  [B3 !B8] My sister went to the Quiet House for a week, to rest. She came back and did not know what her favourite song was.
  [B8] My sister is singing in the stairwell again. At two in the morning. I have never been so glad and so tired.
= luca | Luca | kid | day 31,21 w3 / dusk 34,20 w2 / night flat_a 6,8 / wet flat_a 6,8
  [first] When I grow up I will be in the Chorus Cup! Or a crane. I have not decided yet.
  [cup_won] You WON the Cup! Will you sign my Zapling? No, not with a pen. It tickles.
= juke | Juke | rocker | day 11,14 w1 / dusk 9,14 w1 / night flat_b 3,5 / wet flat_b 3,5 | gift=Sheet: Discord
  [first] My band is called The Broken Strings. We have one song. It is loud.
  [night] Now is the best time to practise. The neighbours think so too, they are knocking along.
  [gift] You nodded to the beat. That makes you our biggest fan. Here, our greatest hit. All our hits.
= hollis | Hollis | worker | day 42,17 left / dusk warehouse 9,11 / night warehouse 9,11
  [first] Crates in, crates out. Nobody ever asks what is in the crates. Ask me what is in the crates!
  [again] Smaller crates.
  [!B4 B1] Those violet crates belong to the Foundation. They weigh nothing and they make you sleepy.
= marit | Marit | sailor | day lighthouse 5,8 / night lighthouse 6,5
  [first] From up here you see every ship. And every seagull. Mostly seagulls.
  [S_lighthouse] The lamp has never been so bright. Yesterday a ship from the other side of the sea thanked me by letter.
  [night] One long, two short, one long. That means: here is the harbour, and there is soup.
= paloma | Paloma | dancer | day 30,19 w1 / dusk 36,18 w2 / night cafe 8,7 | gift=Swift Orb
  [first] The fountain gives the beat, the cobblestones give the steps. I am only passing through between the two.
  [rain] Dancing in the rain, the oldest trick there is! It works every time.
  [gift] You walk in time, do you know that? Take this. It is for those who come in on the first beat.
= flint | Flint | photographer | day 24,16 w2 / dusk 49,23 right / night cafe 11,7 | role=photo
  [first] Light! Everything is light! And composition. And a Pupseal that finally looks into the camera.
= dodo | Dodo | acrobat | day 5,14 w2 / dusk 13,15 w2 / night flat_b 8,8
  [first] I can walk on my hands from the arena to the lighthouse. Nobody has asked me to. That is what makes it art.
  [cup_won] I saw your final! I was on a flagpole. It was not allowed.
""")
people("embersong", """
= saffi | Harper Saffi | healer | day haven 6,3 | role=healer
= kai | Kai | clerk | day shop 1,3 | role=clerk
= koi | Granny Koi | bath | day bathhouse 11,4 | role=bath
= toma | Toma | man | day lantern_house 6,4 / dusk 14,13 / night 17,14 w3 / wet lantern_house 6,4 | gift=Festival Dumplings
  [first] Every lantern in Embersong has a name. That one is Bertha. Bertha flickers when somebody lies.
  [night] Now! Look down the street. That is what I do it for.
  [gift] You came by three times and never once bumped into Bertha. This calls for dumplings.
= salvo | Chef Salvo | cook | day cook_house 2,4 / dusk 23,15 / night cook_house 8,7 | role=cook
  [first] Hot? You think THAT is hot? That is the dish for babies! For very small, very tired babies!
= suna | Grandma Suna | grandma | day old_house 5,6 / dusk 33,14 / night old_house 8,6 | gift=Shining Star
  [first] I sat in the hall in Canticle that evening. Row nine. I heard the Song break. It sounded like glass that apologises.
  [A6] So you have seen the plaque. Someone scratched out a name. Someone was afraid of a mapmaker.
  [B8] She came to me, Sordina. She stood there in the rain and did not know where to put her hands. I gave her a cup of tea.
  [gift] I have kept this since that evening. It fell from the ceiling, or from the sky. You decide which.
= nilo | Nilo | kid | day 19,14 w3 / night cook_house 8,5 / wet cook_house 8,5
  [first] I am not allowed to jump into the hot spring. I am allowed to FALL into it. Watch!
  [S_springs] The spring is warm again! I have already fallen into it four times.
  [snow] Snow outside, warm water inside. This is the best thing people have ever invented.
= gustl | Gustl | bath_m | day bathhouse 3,12 / dusk 26,6 / night bathhouse 19,12
  [first] I came for a weekend. That was in spring. Which year is it?
  [A4] The Chime was made of glass! I hung my towel on it. For two weeks!
  [again] Aaah.
= ferdi | Ferdi | hiker | day 35,14 left / night bathhouse 8,9
  [first] Behind the bridge, the road goes up to Mount Crescendo. My shoes went up too. Only the soles came down again.
  [B6] The mountain has calmed down. It only hums now. Like a cook who is satisfied.
  [ash] That is not snow. Do not put out your tongue.
""")
people("canticle", """
= omar | Harper Omar | healer | day haven 6,3 | role=healer
= yusra | Yusra | clerk_f | day shop 1,3 | role=clerk
= ibis | Dr. Ibis | scholar | day scholar_tent 5,4 / dusk 15,13 / night scholar_tent 8,5
  [first] Twenty years ago there stood the greatest concert hall in the world. We are digging it out with teaspoons.
  [C5] The lyrestone answered YOU? I sang to it for eleven years! What did you sing? No, do not tell me. Do tell me!
  [A6] The scratched-out name... Ottilie Quill. And all of us have copied from one another that she was the thief. Shame on scholarship.
  [sand] In a sandstorm we write reports. My report on sandstorms has four hundred pages.
= samir | Samir | explorer | day 21,18 left / dusk 12,12 / night haven 11,8 | gift=Old Coin
  [first] Slowly, slowly, with the brush. This bone has waited ten thousand years, it can wait until after lunch.
  [S_fossil] You woke up a stone! I have to sit down. No, not THERE, that is a rib.
  [gift] I found two of these. The museum gets one. Dr. Ibis cannot count to two today.
= zahra | Zahra | nomad_f | day 5,24 w1 / dusk 10,12 right / night 8,11 right | gift=Desert Date
  [first] The desert is called the Tacet. That means: it is silent. But that is not true. It listens.
  [night] At night the dunes hum. My mother says that they are practising.
  [sand] When the sand sings high, stay inside. When it sings low, stay further inside.
  [gift] For the road. In the desert one does not count dates, one counts friends.
= idris | Idris | nomad | day 20,13 w1 / dusk 9,12 up / night 10,11 left
  [first] My Dunefin and I, we have crossed the Tacet nine times. Eight times on purpose.
  [has:Lantern] Good lantern. In the tombs you need two things: light and manners.
  [C5] They say that the storm took a boy, twenty years ago. My father found one, in the dunes, with a lullaby in his ear. He gave him to musicians.
= dorian | Dorian | hiker | day 18,24 w2 / dusk 6,13 / night haven 3,8 | role=maps
  [first] Treasure hunter, at your service! I have found four treasures. Three of them were my own lunch box.
""")
people("wild", """
= martha | Martha | cook | day crossroads_inn 2,3 | role=inn
= birk | Birk | ranger | day ranger_lodge 9,8 / night ranger_lodge 4,6 | role=rangers
= svea | Svea | ranger_f | day ranger_lodge 5,6 / dusk ranger_lodge 8,5 / night ranger_lodge 5,8
  [first] Walk slowly, look twice, greet the big ones first. That is the whole ranger school. The rest is boots.
  [B1] Good work in Echo Hollow. Birk said "hm". From him that is a medal.
  [B5] The Vernalope left hoof prints right past the lodge. In every one of them there is a flower now.
  [has:Camera] A camera? Then do not sneak like a Whiskit. Sneak like somebody who has time.
= hilde | Hilde | farmer_f | day beekeeper 5,3 / night beekeeper 6,6 | role=honey
= thaddeus | Thaddeus | mystic | day hermit 5,6 / night hermit 6,5 | role=hermit
= fennimore | Fennimore | grandpa | day old_cantor 7,6 / night old_cantor 8,8 | role=shards
""")

# ---------------------------------------------------------------- travellers one meets on the roads by day
TRAVELLERS = [
    ("hiker", "Hiker"), ("courier", "Courier"), ("merchant", "Pedlar"), ("bard", "Travelling Singer"), ("scholar", "Student"), ("explorer", "Wanderer"), ("lass", "Wanderer"), ("scout", "Scout"),
    ("farmer", "Farmer"), ("nomad", "Traveller"), ("winter_f", "Traveller"), ("woman_b", "Walker"), ("man", "Walker"),
]
TRAVEL_LINES = [
    ("", "Good day! Good road! Good boots! What more could one want?"),
    ("", "I count my steps. You have just made me lose count. Never mind. One."),
    ("", "The Crossroads Inn has the best stew between the seas. And the only one."),
    ("", "If a Wildling sleeps, walk around it. If it follows you, you have already lost. Give it a name."),
    ("", "Wildlings come closer when you walk slowly. Hold the back key and sneak. I do it for the sport."),
    ("", "I have heard that the Undersong has no last floor. Who counted that?"),
    ("", "My grandmother says that the seasons walk around the land like people in a round dance."),
    ("night", "A bit late for a walk, isn't it? Well. Same to me."),
    ("rain", "Rain is only a shower that has walked a long way."),
    ("rain", "Croakle weather! They are sitting in every puddle and giving concerts."),
    ("storm", "Do not stand under the tall trees! Do not stand under me either, I am carrying metal."),
    ("snow", "My beard is frozen. I do not have a beard. I am worried."),
    ("fog", "In fog I walk where it is loudest. Yesterday that was a waterfall."),
    ("sunny", "What a sun! My hat has a hat on."),
    ("spring", "Everything is in bloom, and everything is in my nose. Hatschi!"),
    ("summer", "In summer the Basilisuns nap on the warm stones. Lovely to look at. From far away."),
    ("autumn", "Listen to the leaves! Every step is applause."),
    ("winter", "In winter you see all the tracks. Two feet, four feet, and one that hops. Who hops?"),
    ("A1", "Lock your windows! They say Rubato takes only what sings."),
    ("A3", "A masked thief at the Gala! My cousin was there. He says he fainted first."),
    ("B1", "There are fewer songs in the woods than last year. Or am I getting old?"),
    ("B5", "Spring is back in Murmurwood! I have already lost my scarf. On purpose."),
    ("C3", "At night there is singing at the Sunstage. Nobody is there. It is beautiful."),
    ("finale", "Is it you? It IS you! Wait until I tell them at home. They will ask what your shoes were like."),
]

# ---------------------------------------------------------------- trainers by the roadside
# id: name, look, (x, y) in pixels of the design picture (they look for a free place next to the road), team, difference in level,
#     before, after the fight, later; pair = second person for a 2v2
TRAINERS = {
    "t_joss": ("Joss", "kid", (378, 352), ["Nibbit", "Zephyrling"], -2, "My mum says I have to be home by noon. That is enough time to beat you!", "Is it noon yet?", "I told my mum that I nearly won. Nearly is a big word."),
    "t_fee": ("Fee", "lass", (428, 362), ["Budlet", "Puddlet"], -1, "You looked at me! That counts as a yes!", "Next time I will look first and then talk.", "Budlet wants a rematch. I want an ice cream."),
    "t_benno": ("Benno", "scout", (486, 388), ["Whiskit", "Beetlit", "Joeyjab"], -1, "A scout is always prepared! Are you?", "I was not prepared for that.", "Rule seven: greet those who beat you. Good day!"),
    "t_ulli": ("Ulli", "swimmer", (180, 372), ["Ottide", "Pinchell"], -1, "The water is wonderful! The sand is wonderful! Let's fight, that is wonderful too!", "Wonderful!", "Have you been in the water yet? No? WONDERFUL!"),
    "t_gerd": ("Gerd", "ranger", (262, 280), ["Fennik", "Hootle"], 0, "In Murmurwood you greet with a bow or with a battle. My back hurts.", "The forest approves of you.", "If the leaves whisper, somebody is walking behind you. Mostly it is you."),
    "t_ronja": ("Ronja", "lass", (318, 306), ["Rascoon", "Trillet", "Sproutle"], 0, "Shh! ... All right, now it has seen us anyway. Then let's fight.", "Shh. I am losing quietly.", "I am waiting for a Fawnlet. It is waiting until I am gone."),
    "t_holm": ("Holm", "fisher", (468, 372), ["Puddlet", "Bubblop"], 0, "They are not biting. You will have to do.", "Hm. Slippery.", "Still nothing. But my hook is very clean now."),
    "t_vera": ("Vera & Vito", "girl", (560, 404), ["Boltpup", "Chimlet"], 0, "We are siblings, and we agree on ONE thing: we will beat you!", "It was his fault! - It was her fault!", "We have agreed. It was your fault.", dict(pair=("Vito", "boy", ["Molekin", "Glimmlet"]))),
    "t_karl": ("Karl", "hiker", (690, 440), ["Pebblit", "Mossnail"], 0, "Ha! At last somebody who is walking uphill as well!", "Downhill, then.", "At the pass, always breathe in through the nose and out through the ears."),
    "t_anni": ("Anni", "farmer_f", (600, 478), ["Fluffin", "Fluffin", "Fawnlet"], 1, "My Fluffins have not had any exercise today. Come here!", "Back to the pasture, ladies.", "They still talk about you. In Fluffin."),
    "t_piet": ("Piet", "courier", (640, 490), ["Zephyrling", "Boltpup"], 1, "Express battle! Sign here, here and here!", "Delivery refused.", "Your defeat has been delivered to me. Return to sender? No? A pity."),
    "t_moor": ("Morwen", "mystic", (350, 474), ["Hissling", "Wispur"], 1, "The fen has told me that you would come. It gurgled your name.", "The fen did not gurgle that.", "It is gurgling again. It says: wear rubber boots."),
    "t_jan": ("Jan", "scout", (398, 452), ["Croakle", "Squirmlet"], 0, "I have been standing in this swamp for two hours. My boots are full. My patience is not!", "Now my boots are full of tears as well.", "I have named the left boot Lake and the right one Pond."),
    "t_lore": ("Lore", "gardener", (440, 566), ["Budlet", "Shroomp"], 1, "Those are my wild flowers! They are called wild because they are allowed to grow wild. Defend yourself!", "All right. You may smell them.", "The blue ones smell best after rain."),
    "t_kurt": ("Kurt", "farmer", (356, 610), ["Joeyjab", "Molekin"], 1, "Fluffin, Fluffin, Fluffin, trainer! Finally some variety.", "Back to the Fluffins.", "Three hundred and eleven Fluffins. One of them is a Hopscarf. She is in charge."),
    "t_ilka": ("Ilka & Imke", "lass", (430, 700), ["Lotlet", "Fluffin"], 2, "Two against two, or are you scared of twins?", "We were in time with each other. Only you were faster.", "We are not twins, by the way. We only say that.", dict(pair=("Imke", "woman_b", ["Beetlit", "Sproutle"]))),
    "t_ole": ("Ole", "swimmer", (300, 756), ["Gullip", "Bubblop"], 2, "Off to the water! Or into battle! Or both!", "Glub.", "I can hold my breath for as long as you need to beat me. Quite short."),
    "t_wanda": ("Wanda", "swimmer_f", (470, 800), ["Pinchell", "Ottide", "Pupseal"], 2, "The tide comes in, the tide goes out, and I stay here and win!", "The tide went out.", "Look for shells when the storm is over. That is when the good ones come."),
    "t_max": ("Max", "ranger", (520, 540), ["Fennik", "Webbit", "Hootle"], 2, "Halt! Quaver Woods are full of traps. I am one of them!", "Trap sprung. By myself.", "Do you see the string? No? Good. Do not walk on."),
    "t_susi": ("Susi", "painter", (706, 560), ["Glimmlet", "Lumimote"], 2, "Your scarf clashes with my composition. This must be settled!", "Fine. The scarf stays in the picture.", "I am painting the battle. In my version it looks closer."),
    "t_leo": ("Leopold", "noble", (660, 606), ["Whiskit", "Chimlet", "Duskit"], 2, "I usually have people for this. They have the day off.", "One simply cannot get good people any more.", "I now walk by myself. It is quite interesting, this walking."),
    "t_bodo": ("Bodo", "hiker", (716, 330), ["Pebblit", "Dillo"], 2, "Up here the air is thin and the battles are short!", "Very short.", "From the pass you can see the castle. On clear days it waves."),
    "t_edda": ("Edda", "winter_f", (704, 296), ["Snowpuff", "Frostling"], 3, "First snow! First snowball! First battle!", "Last snowball.", "If your partner shivers, let it walk on your sunny side."),
    "t_hugo": ("Hugo", "explorer", (776, 480), ["Dillo", "Runeguard"], 2, "I collect old stones. Yours look good.", "They look better on you.", "The inn has a stone from the year 200 in its wall. They hang their towels on it."),
    "t_greta": ("Greta", "rocker", (872, 476), ["Zapling", "Maskling"], 3, "This song goes out to everybody who is about to lose!", "The song was about me. Deep.", "I am writing a ballad. It rhymes on 'defeat'. 'Repeat', 'sweet', 'feet'..."),
    "t_falk": ("Falk", "ranger", (872, 336), ["Cinderwing", "Fennik", "Grimstump"], 3, "The hills are burning! No, wait, that is just autumn. But NOW they are burning!", "Burnt out.", "Every leaf here falls only once. That is why I watch."),
    "t_rosalie": ("Rosalie", "noble_f", (940, 306), ["Frostail", "Mantling"], 3, "I have brushed my Frostail for an hour. If a single hair is out of place afterwards...!", "ONE hair. Is out of place.", "We have decided that the new hairdo suits her."),
    "t_igor": ("Igor", "miner", (1000, 300), ["Pebblit", "Magmite", "Nuggit"], 3, "I am coming off shift and have too much strength left!", "Now it is all gone. Good night.", "In the mountain it is always three in the afternoon."),
    "t_uwe": ("Uwe & Uta", "miner_f", (1062, 322), ["Nuggit", "Pebblit"], 3, "One digs, one shovels. Guess who loses!", "Both of us, it seems.", "He digs, I shovel, and in the evening we fill it up again.", dict(pair=("Uwe", "miner", ["Cogling", "Molekin"]))),
    "t_tarek": ("Tarek", "nomad", (1058, 520), ["Dunefin", "Stinglet"], 4, "The desert tests everyone. Today the desert is called Tarek.", "The desert nods.", "Drink before you are thirsty. Rest before you are tired. Fight before you think about it."),
    "t_leila": ("Leila", "nomad_f", (1056, 440), ["Sphinkit", "Dunefin", "Gecklet"], 4, "Three riddles or one battle? I have forgotten the riddles.", "Now I remember one. What is fast and has just beaten me?", "The answer was: you."),
    "t_konrad": ("Konrad", "scholar", (1100, 400), ["Runeguard", "Crystite"], 4, "According to my calculations you are going to lose with a probability of 71 percent.", "29 percent is quite a lot, if you think about it.", "I have corrected the formula. It now contains your name."),
    "t_vulka": ("Vulka", "engineer", (1040, 640), ["Magmite", "Cogling"], 4, "My machine runs on steam, anger and battles!", "It has stopped. All three have run out.", "It runs again! On tea."),
    "t_rolf": ("Rolf", "hiker", (980, 652), ["Cinderwing", "Coalump", "Pebblit"], 3, "Warm feet, hot head! Let's go!", "Cooled down.", "If the ground is warm, sit down. If it is hot, do not."),
    "t_smilla": ("Smilla", "bard", (780, 654), ["Chimlet", "Trillet", "Wispur"], 3, "I sing the news! Verse one: a stranger is defeated on the Lento Banks!", "I shall change verse one.", "Verse two is about you. It scans badly, but it is honest."),
    "t_bjarne": ("Bjarne", "sailor", (700, 680), ["Pupseal", "Bubblop", "Gullip"], 3, "Two weeks on dry land! My legs still sway. Do yours?", "Now everything sways.", "The sea has no roads. That is why one always arrives where one belongs."),
    "t_nadja": ("Nadja", "acrobat", (560, 700), ["Mantling", "Zephyrling", "Joeyjab"], 3, "Watch! Flip, flip, twist, battle!", "Flip, flip, flop.", "The most difficult figure is standing still."),
    "t_cara": ("Cara", "photographer", (960, 730), ["Frostail", "Lumimote"], 4, "Smile! This will be the picture of your defeat!", "Can I delete that?", "I kept the picture after all. You look good in it. I am the blurred part."),
    "t_rasmus": ("Rasmus", "explorer", (1010, 800), ["Gargoling", "Salamini"], 5, "Behind me lies the cape, before me lies you. Neither is on my map!", "I shall draw both of them in.", "If you hear humming from the tower, turn around. I did."),
}

# old champions and special people one can challenge after the finale come from the quests
SHOPS_AT_NIGHT = True
