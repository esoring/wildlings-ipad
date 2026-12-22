# Wildlings: Shards of Rivalry (browser / iPad edition)

> **Wildlings 3.0: The Stolen Song** is the newest game, with a new land, a new story and new
> pictures, for keyboard and touch: play it at <https://esoring.github.io/wildlings-ipad/v3/>. Its
> code is in the [`v3/`](v3/) folder.
>
> **Wildlings 2.0** is here: play it at <https://esoring.github.io/wildlings-ipad/v2/>. Its code is
> in the [`v2/`](v2/) folder, with its own README. This page describes the beta, which stays
> playable at <https://esoring.github.io/wildlings-ipad/>.
>
> **Wildlings 2.0 Touch**, for phones and tablets without a keyboard, is at
> <https://esoring.github.io/wildlings-ipad/touch/>; its code is in the [`touch/`](touch/) folder.

This is a copy of the desktop game adjusted to run in a web browser, for example Safari on an iPad
with a hardware keyboard. It still runs on a computer exactly like the original.

A 2D creature-collecting RPG written in Python with pygame. Find wild **Wildlings** in tall grass,
weaken them, catch them in Bond Orbs, train them and beat the four Wardens. Meanwhile your childhood
friend **Rook** slowly falls under the influence of the Umbral Shard.

All graphics, music and sound effects are generated in code. There are no asset files.

## Running

```bash
pip install pygame-ce        # or: pip install pygame
python main.py
```

Requires Python 3.9+.

## Playing in a browser / on an iPad

```bash
pip install pygbag
python tools/build_web.py
```

This writes a folder of static files to `build/site/` (about 29 MB). Everything the page needs is
inside it: the Python runtime and pygame compiled to WebAssembly (downloaded once from the public
`pygame-web/archives` repository on GitHub into `build/runtime/`), plus the game. Put the folder on
any static web host (GitHub Pages, itch.io as an HTML game, your own server) and open `index.html`.

**GitHub Pages:** this repository serves the built game from the `docs/` folder of the `main`
branch (Settings → Pages → Deploy from a branch → `main` / `/docs`). After changing the game, run
`python tools/build_web.py --docs` and commit the updated `docs/` folder.

To try it from your own computer on the home Wi-Fi:

```bash
python -m http.server -d build/site 8000
```

then open `http://<your computer's IP address>:8000/` in Safari on the iPad. On the computer itself
use `http://127.0.0.1:8000/`, not `localhost` (that puts the runtime into its developer mode).

The first load takes a little while. When "Ready to start" appears, tap the page or press a key
once; browsers only allow sound after that first interaction. Press F3 to show the frame rate.

Differences from the desktop version:

- The game loop is `async`, so the browser gets control back every frame.
- Saves go into the browser's storage (localStorage) instead of `savegame.json`. They survive
  reloads but stay in that one browser on that one device.
- Nothing needs the Esc key, which many iPad keyboards lack: X, Backspace or M open the menu, and
  Backspace on an empty name goes back from the name screen.
- The title screen has no Quit option, since a browser tab cannot close itself.
- Name typing also works where the browser sends no text-input events.

## Controls

| Key                         | Action                               |
|-----------------------------|--------------------------------------|
| Arrow keys / WASD           | Move, navigate menus                 |
| Shift (hold)                | Run                                  |
| Z / Space / Enter           | Talk, confirm, advance text          |
| X / Backspace / M / Esc     | Cancel, open the pause menu          |
| Hold Z                      | Fast-forward text                    |

Save from the pause menu (X). Choose **Continue** on the title screen to load. On a computer the
save is written to `savegame.json` next to `main.py`; in a browser it is kept in the browser's storage.

## The game

- **10 areas:** Willowbrook Village, Sunny Meadow, Mossveil Forest, Fernhollow Town, Echo Caves,
  Tidewater Coast & Port Saltmere, Cinder Volcano, Frostpeak Pass, Shadow Ruins and (post-game)
  Skyreach Summit. Wild Wildlings get stronger in each area (level 2 up to 45).
- **45 Wildlings** across 10 types (Normal, Fire, Water, Grass, Volt, Stone, Gale, Frost, Shade,
  Mystic), with evolutions, dual types and level-up learnsets.
- **Battles:** type effectiveness, same-type bonus (STAB), critical hits, accuracy, priority moves,
  stat stages, burn/poison/paralysis/sleep, drain and recoil moves, and trainer AI that picks moves
  by type matchup.
- **Catching:** the catch rate depends on remaining HP, status, the orb type and the species.
  When your team is full (6), catches go to the Storage Box, which you can reach at any Haven.
- **XP sharing:** the active Wildling gets full XP and the rest of the team gets half, so the
  whole team keeps up.
- **Story:** 6 rival battles with Rook, 4 Wardens that block the road until you beat them, the
  Eclipse Circle and its leader Vesper, a finale in the Shadow Ruins, credits, and a post-game
  with a legendary to catch and a final rematch.
- Shops (stock grows with your Sigils), Havens (free healing and a respawn point), items on the
  ground, signs, a Wilddex, a Trainer Card, and a blackout penalty (half your money) if your whole
  team faints.
- **A living world:** your lead Wildling follows you around (face it and press Z to say hi),
  villagers stroll about, grass and flowers sway, tall grass rustles when something hides in it,
  chimneys smoke, lamps and campfires glow, and every area has its own ambient life: butterflies
  and petals, falling leaves and fireflies, gulls, cave dust, embers, snowfall, wisps and sparkles.
  Clouds drift over the land and caves are dark except around you.
- **Hand-made look, all in code:** creatures are built from layered, automatically shaded parts
  with big shiny eyes; maps get organic path edges, river banks, cliff faces, timber-framed
  houses, fences, wells, market stalls, crops and more. Battles have painted backdrops per area,
  ground shadows and idle breathing animations.

## Code layout

```
main.py                    entry point
wildlings/
  settings.py              constants, colours, key bindings
  game.py                  main loop and scene stack
  state.py                 player state, save/load
  creature.py              creature stats, XP, moves, evolution
  sprites.py               people, orbs, battle backdrops (re-exports creature sprites)
  creature_art.py          layered, auto-shaded creature sprites
  world_art.py             painted map ground, trees, buildings and props
  fx.py                    particles, weather, smoke, light and cloud shadows
  audio.py                 chiptune synth for SFX and per-area music
  ui.py                    fonts, panels, dialogue boxes, menus
  items_logic.py           item effects
  data/                    types, moves, species, items, trainers, maps
  scenes/
    title.py               title and name entry
    overworld.py           walking, NPCs, warps, encounters, script runner
    commands.py            script commands (say, move, battle, heal, ...)
    story.py               all story and cutscene scripts
    battle.py              turn-based battle engine and animations
    menus.py               team, summary, bag, shop, box, Wilddex, credits ...
```

### Extending

- **New Wildling:** add an entry to `data/species.py`. The sprite is built from the `look` recipe
  (shape: quad, biped, bird, blob, serpent, bug, fish, golem or wisp, plus feature tags such as
  `horns`, `wings`, `flame_tail` and so on).
- **New map:** write a builder function in `data/maps.py` using the `Grid` helper (paths,
  ellipses, scatter), then add it to `_BUILDERS`. Edge tiles marked with the same digit on two
  maps connect them. Dress it up with tile props (`F` fence, `h` hedge, `v` crops, `b` barrel,
  `x` crate), a `"decor"` list of larger props (well, lamp, bench, stall, clothesline, boat,
  campfire, tent, statue... see `world_art.PROPS`), and an optional roof style as the fifth item
  of a building (`red`, `blue`, `thatch`, `green`, `teal`, `slate`, `purple`).
- **New cutscene:** write a generator in `scenes/story.py` that yields commands such as
  `("say", text, speaker)`, `("move", npc_id, "uull")` and `("battle", trainer_id)`, then register
  it in `SCRIPTS`.
