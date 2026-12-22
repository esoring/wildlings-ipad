# Wildlings 3.0: The Stolen Song - design notes

> **Careful: this file gives away the whole story, with all its surprises. Play first, read later.**

This is the working plan for version 3.0. The other editions in this
repository (beta, `v2/`, `touch/`) stay as they are. Nothing of the older story is reused: no friend
who turns to a dark power and is saved, no shard, no counter-pick duel in a laboratory.

## The land: Lirien
One seamless continent, 304 x 208 tiles (19 x 13 chunks of 16 x 16), laid out after the player's own
map picture. Caves and rooms are separate maps behind doors. Built offline by `tools/gen_world.py`
from `wildlings/data/region.py`, painted once per pixel with a season-aware palette, shipped in
`wildlings/assets/`.

Quarters: west = spring, south = summer, centre-east = autumn, north = winter (always snowy).
The year turns (3 game days per season). A silenced guardian freezes its quarter in one season.

Towns and Wardens: Prelude (home village, Professor Linden, Quill & Daughter's map office) | Ariamere (lake
town, Tide Warden Maren) | Castle Cadenza (snow castle, Grand Stage, Frost Warden Isolde) | Rondo Ridge
(crafts and mines, Iron Warden Tolland) | Meadowsong (farms, sanctuary, homestead, Meadow Wardens Barley & Rye,
twins, 2v2) | Port Chorus (harbour city, Chorus Cup, Spark Warden Volta) | Embersong (hot springs, Ember Warden
Brasa) | Canticle Camp (scholars' camp at the ruins, Dune Warden Sefa).
Landmarks: Old Cantor (giant tree, Murmurwood), Sunstage (amphitheatre, Lull Downs), Harvest Stones
(Russet Hills), Tremolo Summit, Canticle Ruins, Refrain Isle. Dungeons: Echo Hollow, Crescendo Depths
(volcano), Rondo Mine, Glasswind Cave, Quiet House (under Port Chorus), Canticle Underhall, Spire of Rests,
the First Vault and below it the Undersong (endless), small hidden grottos.

## Backstory
Every Wildling carries a thread of melody. Together they are the Song, which turns the seasons.
Twenty years ago the young conductor Sordina wanted to command the Song at the great concert of Canticle. Her
machine, the Grand Metronome, ran on the eight Chimes and had chained Lyrawyn, the first singer. The mapmaker
Ottilie Quill saw it and took the Chimes away in the middle of the concert. The Song broke into the Great
Dissonance, a storm that buried the town and took Sordina's little brother. Ottilie was called a thief for the
rest of her life. Only her friend Alda, the first champion, believed her. Alda left Lirien with one Chime hidden
in a music box; the other seven went to the Wardens.

## Prologue: The Night Ferry (shared)
Kit travels to Lirien with the music box of Grandma Alda. On the moonlit deck a masked thief jumps down from the
mast: Rubato. ("Rubato" is the musical word for stolen time.) Three crates of young Wildlings break open; the one
Kit calls becomes the first partner, and the first duel is fought at sea. Rubato gets the wrapping paper, Kit keeps
the box with the eighth Chime inside. 1 : 0. In the morning: Prelude, Uncle Basil's kitchen, Professor Linden, and
Pip Quill, the mapmaker's girl, who gives Kit the map. Three leads open. Play them in any order, switch any time.

## A. Stolen Time (the rival: Rubato, phantom thief)
You earn the Chimes in duels with the Wardens, Rubato steals them with tricks. The journal keeps the score, the
calling cards and the clues. A lost duel gives Rubato the point and the story goes on; points can be won back.
Rubato is never evil: charming, vain, fair, and always leaves a flower. Twist: Rubato is Pip, the friend who draws
your maps. She wants to open the First Vault and prove that her grandmother Ottilie was no traitor.
A1 The Calling Card (Ariamere): duel with Maren, lights out, chase along the quay, first round.
A2 One Twin Too Many (Meadowsong): three "twins" in the barn, find the false one, 2v2.
A3 The Gala (Port Chorus): the Foundation shows off the Spark Chime. Locked in the strongroom with Rubato: 2v2 side
   by side against Coda and Largo. Crosses B3 and C7.
A4 Steam and Mirrors (Embersong): the Chime on show is glass. Riddle race against Rubato through the bath town.
A5 The Safe That Never Opened (Rondo): Tolland's puzzle safe, a cave-in, a hand reaching down. Ink on the glove.
A6 Sand in the Hourglass (Canticle): an invitation, the scratched-out name in the Underhall, 2v2 with Rubato
   against Presto and Largo.
A7 The Rooftops of Cadenza: moonlit chase over the castle, and the question: who is Rubato? The player names a
   suspect; the clues collected so far help.
A8 The First Vault: eight Chimes, one last duel for the honour of opening it, and the recording of what truly
   happened. Pip joins with Rubato's team.

## B. The Quiet (the Hush, with ranger Tamsin)
Wildlings turn grey and silent wherever the "Sordine Foundation for Rest" sets up its Mutes.
B1 Echo Hollow, first Mute, the comic duo Presto (too fast) & Largo (too slow). B2 night watch over Meadowsong's
scarecrows. B3 under cover in the Quiet House, Coda. B4 Rondo Mine, the drill and giant Ferrox. B5 Murmurwood stuck
in winter, silenced Vernalope. B6 Crescendo Depths: Tamsin's lost partner Juniper has to be reached, not beaten.
B7 the Spire of Rests, Presto & Largo hand in their notice. B8 Sordina and Nullaby, the Wildling without a song.

## C. The Lost Song (musician Orrin)
C1 three sounds at Lake Legato. C2 Old Cantor, Spring Verse. C3 Sunstage, Summer Verse. C4 Harvest Stones, Autumn
Verse. C5 Canticle Underhall, a lullaby Orrin has always known. C6 Tremolo Summit, Winter Verse. C7 Orrin's concert
in Port Chorus. C8 Refrain Isle: the fifth verse is missing. It is the Rest: silence is part of music, if everyone
listens. Twist: Orrin is the little brother Sordina lost in the storm.

## Finale (after A8, B8, C8): The Last Refrain
Refrain Isle with all friends, Nullaby and Lyrawyn. Epilogue, credits, then the free game: Chorus Cup, Champion
Reverie on the Grand Stage, legendary hunts, the Undersong.

Scenes change with what you already know (A3/B3/C7 are one night seen from three sides, B5/C2, A6/C5, A8/B8).
Friends (Pip, Tamsin, Orrin, later others) can travel with you at any time after you meet them and fight beside
you (2v2). Strange: Pip always has to sharpen her pencils when Rubato is about to appear.

## Wildlings
151: the 143 originals plus Trillet, Maestrill, the Choir (Vernalope, Solstallion, Equinoxen, Boreowl),
Nullaby, Lyrawyn. Six stats, personalities, potential, passive abilities, held items, talents (skill tree),
bond hearts, sizes, shiny colours, eggs. High-resolution sprites (192 x 192, three times the old detail), all
animated: idle loop, blink, attack, special, hurt, sleep, happy, walk. People are drawn at native resolution too,
with walk and run cycles in every direction and portraits with expressions.

## Battles
1v1 and 2v2 (you + friend, or you with two), duo combos, Harmony gauge and Crescendo moves, weather, terrain,
bosses with phases, difficulty and speed settings.
