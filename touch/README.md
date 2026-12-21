# Wildlings 2.0 Touch: Shards of Rivalry

The touch-screen edition of **Wildlings 2.0**, for phones and tablets: the same game, played with
your fingers. Find wild **Wildlings**, catch them in orbs, train them, and earn the eight Warden
Sigils of Aldermere. Meanwhile your childhood friend **Rook** slowly falls under the influence of
the Umbral Shard, and the Eclipse Circle has plans of its own.

Play it in the browser: <https://esoring.github.io/wildlings-ipad/touch/>

The keyboard edition is at <https://esoring.github.io/wildlings-ipad/v2/> (source in `../v2/`).
Both editions share their save in the browser, so you can switch between them on the same device.

All graphics, music and sound effects are generated in code. There are no asset files.

## Touch controls

The page puts a controller around the game picture: beside it when the screen is wide (a phone
held sideways), below it when there's more room there (a tablet, or a phone held upright). The
controls never cover the picture.

| Control | Action |
|---|---|
| **Tap the map** | Walk there. Tap a person, a sign or an item to walk up to it and talk / pick it up. Tap a door to go inside, the doormat to go out. |
| **D-pad** | Walk, move through menus. Slide your thumb between the arrows; holding a direction repeats it in menus. |
| **A** | Talk, confirm, go on with the text (hold it to speed the text up) |
| **B** | Back, cancel, open the menu |
| **MENU** | The pause menu |
| **MAP** | The Region Map (once you have it) |
| **RUN** | Switches running on and off |

Taps work on every screen:

- **Text:** tap anywhere to go on; tap an answer to pick it.
- **Menus:** tap an option to pick it; tap beside a pop-up menu to close it.
- **Battles:** tap FIGHT, BAG, TEAM or RUN. Tap a move to see its type, power and PP, tap it again
  to use it.
- **Bag, shop, Storage Box, starter choice, move learning, Region Map:** tap something to look at
  it, tap it again to use, buy, open or choose it. In the shop, **-**, **+** and **BUY** set the
  amount.
- **Long lists** (Bag, Wilddex, Storage Box, Achievements): slide them up and down.
- **Your name:** an on-screen keyboard with letters, digits, DEL and OK.

A keyboard still works too, as in the keyboard edition: arrow keys / WASD, Z (confirm), X (back),
Shift (run), M (map). With a mouse, clicks act as taps.

## Playing

Open <https://esoring.github.io/wildlings-ipad/touch/>. The first load takes a little while; when
"Tap to start" appears, tap the page once (browsers only allow sound after a first touch). That tap
only starts the page, so the title screen then waits for your choice.

Tips:

- On a phone, hold it sideways for the biggest picture.
- On an iPad or iPhone, Safari's **Share > Add to Home Screen** opens the game full screen,
  without the address bar.
- Saves go into the browser's storage (key `wildlings2_save`). Save from the pause menu, then
  choose **Continue** on the title screen.

### Building the page

```bash
pip install pygbag
python tools/build_web.py          # add --docs to refresh ../docs/touch/ for GitHub Pages
```

This writes a folder of static files to `build/site/`. Everything the page needs is inside it: the
Python runtime and pygame compiled to WebAssembly (downloaded once from the public
`pygame-web/archives` repository on GitHub into `build/runtime/`), plus the game and the touch
controls (`tools/touch_ui.html`). Put the folder on any static web host and open `index.html`.

To try it from your own computer on the home Wi-Fi:

```bash
python -m http.server -d build/site 8000
```

then open `http://<your computer's IP address>:8000/` on the phone or tablet. On the computer itself
use `http://127.0.0.1:8000/`, not `localhost` (that puts the runtime into its developer mode).

On a computer the game also runs without a browser (`pip install pygame-ce`, `python main.py`);
there the mouse stands in for your finger and the keyboard works as usual.

## What's new in 2.0

Built from the play-testers' wish list for the first beta:

| Players asked for | 2.0 |
|---|---|
| Inspect Wildlings in the Storage Box | The Box is a grid with a live preview (sprite, types, HP, moves). Tapping a Wildling again (or A) opens **Summary / Withdraw / Deposit**, so stored Wildlings can be checked without joining the team. |
| Compare attacks when a fifth move is learned | The move screen lists the new move and all four known moves with type, power, accuracy and PP, and compares the highlighted move side by side (description, effects, power difference). |
| Visit every house, with useful information or items | All **46 buildings** can be entered: homes, apartments, cafés, a museum, a train station, Havens, Marts, Warden Halls, a factory, an observatory and the Eclipse Tower. Residents give tips, lore and **gifts** (some only after you've caught enough Wildlings or earned Sigils). |
| A better look | Crisper creature sprites, city tile sets, furnished interiors, menu portraits, day/night battle skies and new UI pieces. |
| A much longer game with several directions | **16 areas** (was 10) around Brightwater City. Go west to the forest town and the marsh, east through the caves to the coast, the industrial city and the desert, and north past the volcano to the snow pass, Aurora City and the ruins. Trainers and Wardens on the side roads scale with your Sigils, so you choose the order. |
| More enemies true to the story | The Eclipse Circle has grunts, Admins **Nyx** and **Corvin**, a desert dig boss and its leader **Vesper**; 65 trainers in total, 6 rival battles with Rook and **8 Wardens**. |
| A map that only shows visited areas | Press **MAP** for the **Region Map**: unexplored land stays in the fog, roads to places you haven't seen are dotted. With the **Skyglider** (Brightwater Station, from two Sigils) you can fly to any town you've visited. |
| Many more Wildlings, evolutions and types | **143 Wildlings** (was 45) in **17 types** (was 10), 68 of them evolve: by level, by time of day, or with evolution **Crystals**. |
| Show a foe's types once you've met it | Types appear in battle for every species you've faced or caught; unknown ones show "???". Move effectiveness hints show for known foes. |
| Modern cities, day and night, weather | Brightwater, Ironridge and Aurora are real cities with roads, crossings, shops and parks. A clock runs (one game minute per second): dawn, day, dusk and night light the world differently, and each climate has its own **weather** (sun, rain, thunderstorms, snow, fog, sandstorms, volcanic ash). Weather and time **change move power and which Wildlings appear**. |
| Achievements with fair rewards | **45 achievements** (bronze, silver, gold) for the story, exploring, collecting, battling and the world. Rewards scale with the effort and go straight to your Bag. |

## Screenshots

On an iPad held sideways, the controls sit below the game:

![On an iPad held sideways: Brightwater City, with the D-pad, RUN, MAP, MENU and the A and B buttons below the game](screenshots/touch_1_ipad_town.png)

On a phone held sideways, they sit on both sides:

| | |
|---|---|
| ![On a phone held sideways: the on-screen name keyboard](screenshots/touch_2_phone_name.png) | ![On a phone held sideways: picking a move in the first battle](screenshots/touch_3_phone_battle.png) |

Apart from the TOUCH badge on the title, the game screens are the same as in 2.0:

| | |
|---|---|
| ![Title](screenshots/01_title.png) | ![Brightwater City by day](screenshots/02_city_day.png) |
| ![Brightwater City at night](screenshots/03_city_night.png) | ![A night battle in the rain](screenshots/07_battle_night_rain.png) |
| ![Storage Box with preview](screenshots/09_storage_box.png) | ![Comparing moves](screenshots/10_move_compare.png) |
| ![Region Map](screenshots/11_region_map.png) | ![Achievements](screenshots/12_achievements.png) |

More in the `screenshots/` folder.

## The game

- **Areas:** Willowbrook Village, Sunny Meadow, Mossveil Forest, Brightwater City, Fernhollow
  Town, Mirewood Marsh, Echo Caves, Tidewater Coast & Port Saltmere, Ironridge City, Dunesea
  Desert, Sunspire Oasis, Cinder Volcano, Frostpeak Pass, Aurora City, Shadow Ruins and (post-game)
  Skyreach Summit.
- **Battles:** type effectiveness over 17 types, same-type bonus, critical hits, accuracy, priority,
  stat stages, five status conditions, drain and recoil, moves that call the weather, and trainer
  AI that picks moves by matchup. Weather and time of day boost or weaken moves (Fire in harsh sun,
  Water in rain, Volt in storms, Shade at night...).
- **Catching:** the catch rate depends on HP, status, orb and species. Six orbs: Bond, Great,
  Ultra, Swift (best on the first turn), Moonlit (dusk, night and caves) and Prism (Wildlings you
  haven't caught yet). A full team sends new catches to the Storage Box, reached from any Haven PC.
- **Story:** the rival arc with Rook, eight Wardens, the Eclipse Circle's schemes in the marsh,
  the Ironworks and the desert, the Eclipse Tower, the finale in the Shadow Ruins, credits, and a
  post-game with three legendary Wildlings (one only appears by day, one only at night) and a
  final rematch.
- **Towns:** Havens heal you and set your respawn point; Marts stock more as you earn Sigils (and
  each town has specialities); your bed at home lets you sleep until morning or evening.
- **A living world:** your lead Wildling follows you, people walk about, grass sways and rustles,
  chimneys smoke, street lamps and windows light up at night, and every area has ambient life and
  weather effects.

## Code layout

```
main.py                    entry point
tools/
  build_web.py             builds the browser page
  touch_ui.html            the on-screen controller and page layout
wildlings/
  settings.py              constants, colours, key bindings
  touch.py                 the touch bridge: controller buttons as keys, taps and slides
  game.py                  main loop, scene stack, achievement pop-ups
  clock.py                 day/night clock and weather by climate
  state.py                 player state, save/load
  creature.py              creature stats, XP, moves, evolution
  sprites.py               people, orbs, battle backdrops (re-exports creature sprites)
  creature_art.py          layered, auto-shaded creature sprites and menu portraits
  world_art.py             painted map ground, trees, buildings and props
  city_art.py              roads, crossings, city buildings and street furniture
  interior_art.py          floors, walls and furniture for building interiors
  fx.py                    particles, weather, smoke, light and cloud shadows
  audio.py                 chiptune synth for SFX and per-area music
  ui.py                    fonts, panels, dialogue boxes, menus, medals, toasts
  items_logic.py           item effects
  data/
    types.py               type chart, weather and time modifiers
    species.py, moves.py   Wildlings and their moves
    items.py, trainers.py  items, shops, trainers and Wardens
    maps.py                the 16 outdoor areas
    interiors.py           the 46 building interiors, residents and gifts
    achievements.py        achievements, progress and rewards
  scenes/
    title.py               title and name entry
    overworld.py           walking, NPCs, doors, warps, encounters, script runner
    commands.py            script commands (say, move, battle, heal, ...)
    story.py               story and cutscene scripts
    battle.py              turn-based battle engine and animations
    menus.py               team, summary, bag, shop, box, Wilddex, move learning, credits
    worldmap.py            the Region Map and Skyglider flights
    achievements_scene.py  the achievements page
```

### Extending

- **New Wildling:** add an entry to `data/species.py`; the sprite is built from its `look` recipe.
- **New area:** write a builder in `data/maps.py` with the `Grid` helper and add it to
  `_BUILDERS`. Edge tiles with the same digit on two maps connect them. Every building listed in
  `"buildings"` gets an interior from `data/interiors.py` (add its residents and gifts to `INFO`).
- **New cutscene:** write a generator in `scenes/story.py` that yields commands such as
  `("say", text, speaker)`, `("move", npc_id, "uull")` and `("battle", trainer_id)`, then register
  it in `SCRIPTS`.
- **New achievement:** add a line to `data/achievements.py` with a progress function and a reward.
