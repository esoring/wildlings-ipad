# Wildlings 3.0: The Stolen Song

**Play it in the browser: <https://esoring.github.io/wildlings-ipad/v3/>**

It runs on an iPad (with or without a keyboard), on phones and on computers. Nothing has to be
installed.

![Title screen](screenshots/01_title.png)

Every Wildling carries a thread of melody. Together they are the Song, and the Song turns the seasons
of Lirien. Now parts of it are missing. A masked thief leaves calling cards in the night, people in
grey coats put strange metal boxes next to places that used to hum, and your grandmother's music box
plays four notes and stops, as if it were waiting for somebody.

This is a new game with a new land, a new story and new pictures. The earlier editions stay online:
the [beta](https://esoring.github.io/wildlings-ipad/), [2.0](https://esoring.github.io/wildlings-ipad/v2/)
and [2.0 Touch](https://esoring.github.io/wildlings-ipad/touch/).

| | |
|---|---|
| ![Choosing the first Wildling](screenshots/02_first_wildling.png) | ![Ariamere by day](screenshots/03_ariamere.png) |
| ![Castle Cadenza under northern lights](screenshots/04_castle_cadenza.png) | ![Rondo Ridge in autumn](screenshots/05_rondo_ridge.png) |
| ![Port Chorus in the evening](screenshots/06_port_chorus.png) | ![Two against two](screenshots/07_battle_2v2.png) |
| ![A duo combo](screenshots/08_duo_combo.png) | ![The map](screenshots/09_world_map.png) |
| ![The Wildex](screenshots/10_wildex.png) | ![The sanctuary](screenshots/11_sanctuary.png) |

## Controls

Keyboard and touch work side by side. The buttons on the screen appear when you play with your
fingers and step aside as soon as a key is pressed.

| Key | What it does |
|---|---|
| Arrow keys or WASD | Walk, choose |
| Space, Enter or Z | Talk, look, confirm (**A**) |
| X or Backspace | Back; hold it to sneak (**B**) |
| C or Esc | Menu |
| M | Map |
| Shift | Run |
| J, T, I | Journal, team, bag |
| F or Tab | Play with the Wildling at your heels |
| Q and E | Turn pages, zoom the map |

All keys can be changed under **Menu > Options**.

With your fingers: tap a place to walk there, tap people and things to use them, tap an answer or a
button to choose it, drag the map to move it. The D-pad, **A**, **B**, **RUN**, **MAP** and **MENU**
are there as well.

![On an iPad](screenshots/12_ipad.png)

### On an iPad or iPhone

- Open the page in Safari and choose **Share > Add to Home Screen**. The game then fills the whole
  screen, and its saved games are safer: Safari may delete what a normal web page has stored when you
  have not opened that page for a week.
- The game saves by itself once a minute and whenever something important has happened. You can also
  save from the menu. There are three places for adventures.
- On the title screen, choose an adventure and then **Keep as a file** to put a copy into the Files
  app. An empty place can fetch it back, on another device as well.

## What is in it

**Stories.** Three main stories that you can play in any order and switch between whenever you like:
*the thief*, *the Hush* and *the lost song*. They cross each other, react to each other and end in a
finale of their own. Add 23 side missions with rewards worth having and ten hunts for legendary
Wildlings: 59 quests in all. The journal keeps track, and an arrow shows the way if you want one.

**A rival and friends.** Rubato is always one step ahead and never plays the same trick twice. Three
friends can travel with you and fight at your side, two against two.

**Battles.** One against one, two against two, with a friend or alone. 151 Wildlings, 17 types, 145
moves, 62 abilities, a tree of talents for each Wildling, weather, critical hits and status effects. When
the right types attack one after the other, the second hit becomes a duo combo; there are 34 pairs to
find. Large battles against single, very strong Wildlings have several phases.

**The land.** Lirien is one large continent without loading screens: 8 towns, 23 regions, 20 caves,
dungeons and other hidden places, and more than 70 rooms. Day and night, weather, four seasons. Wild Wildlings walk around
where you can see them; some run away, some come closer. People have daily routines, remember you and
talk about what happened.

**The map.** Unknown places lie under clouds that drift away as you explore. With zoom, legend, your
own markers, quests and quick travel.

**Collecting.** Evolution by level, by crystal, by friendship and in some odder ways. Rare colours,
sizes, personalities, and eggs that take after their parents. The Wildex shows where each Wildling lives and gives
rewards.

**Things to do.** Your own house with 80 pieces of furniture and planters for berries, a sanctuary with five
habitats, fishing, a camera and an album, cooking, a workbench, treasure maps, festivals in each
season, the Chorus Cup and, for after the story, a dungeon without a last floor.

**Comfort.** Three levels of difficulty and a challenge mode with your own rules, larger text, strong
contrast, no flashes, slower or faster battles, team presets, search and filters in the bag and in
the nestbox.

**Not in it:** trading and playing together over the internet. The page is a set of plain files
without a server behind it. Some people in the towns do like to swap Wildlings, though.

## On a computer

```bash
pip install pygame-ce
python main.py
```

Python 3.11 or newer. Saved games go into the folder `saves/` next to `main.py`.

## Building the page

```bash
pip install pygbag
python tools/build_web.py          # add --docs to refresh ../docs/v3/ for GitHub Pages
```

This writes a folder of plain files to `build/site/` (about 75 MB; a visitor loads what the browser
needs once and then keeps it). Any web host can serve it. To try it on this computer:

```bash
python -m http.server -d build/site 8000
```

Then open `http://127.0.0.1:8000/` (not `localhost`, which switches the runtime to developer mode).

## How it is made

All pictures, the music and the sounds are made by the programs in `tools/`. They are stored in
`wildlings/assets/`, so that the game itself only has to show and play them.

```
main.py                start
wildlings/
  game.py, script.py   main loop and stack of screens; the stage directions of the stories
  state.py, store.py   the adventure and how it is saved
  land.py, places.py   the continent, caves and rooms
  living.py            who is where and when, events, festivals, visible wild Wildlings
  encounters.py, creature.py, cooking.py, finds.py, deep.py ...
  battle/              the rules of battle, without pictures
  scenes/              everything you see: land, battle, map, bag, team, Wildex, house ...
  story/               the three stories, the finale, side missions and hunts
  data/                Wildlings, moves, items, places, people, texts
  assets/              baked pictures, music and sounds
tools/                 programs that paint, compose, build and check
tests/                 a player that goes through the whole game, and thousands of random battles
```

- `python tools/check.py` checks the content: every quest can be reached, everybody stands somewhere
  they can stand, saved games survive a round trip.
- `python tests/play.py` plays the whole story by itself, from the ferry to the end, and then tries things that were
  broken once. It takes about a minute.
- `python tests/fuzz_battle.py` plays random battles.
- [DESIGN.md](DESIGN.md) holds the plan of the world and the stories. **It gives everything away**, so
  play first.
