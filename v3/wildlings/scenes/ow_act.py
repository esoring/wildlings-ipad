"""What the A button does: talking, reading, picking up, clearing the way, fishing, resting."""
import random

import pygame

from .. import clock, finds, fx, land, places, settings, ui
from ..actors import Critter, Friend, Partner, Person, Wild
from ..data.items import ITEMS
from ..data.texts import FURNITURE, PARTNER
from ..settings import DIRS, TILE
from ..ui import EDGE, GOLD, INK, Scene, text

CLEAR = {     # obstacle -> (types that can remove it, what happens, hint)
    "bramble": (("FIRE", "BUG", "GRASS"), "%s clears the brambles in no time!", "Thick brambles block the way. A Fire, Bug or Grass Wildling could clear them."),
    "boulder": (("BRAWL", "STONE", "METAL", "EARTH"), "%s smashes the boulder to pieces!", "A heavy boulder. A Brawl, Stone, Metal or Earth Wildling could deal with it."),
    "ice": (("FIRE", "BRAWL"), "%s melts the ice away!", "A block of ice. A Fire or Brawl Wildling could get rid of it."),
}
LABEL = {"sign": "Read", "signpost": "Read", "poster": "Read", "chest": "Open", "nestbox": "Nestbox", "healharp": "Lullaby harp", "bed": "Sleep", "bigbed": "Sleep", "bunk": "Sleep", "campfire": "Cook",
         "stove": "Cook", "workbench": "Craft", "bench": "Sit down", "mailbox": "Look", "statue": "Look", "fountain": "Toss a coin", "well": "Look", "berry": "Pick", "piano": "Play", "organ": "Play",
         "harp": "Play", "cello": "Play", "drums": "Play", "telescope": "Look through", "wardrobe": "Change clothes", "mirror": "Change clothes", "gramophone": "Music", "arcade": "Play", "note": "Read",
         "beehive": "Look", "obelisk": "Look", "fossil": "Look", "board": "Read", "loom": "Look", "incubator": "Look", "hearth": "Warm up", "aquarium": "Look", "musicbox": "Listen"}


class Got(Scene):
    """Something new for the bag, held up with pride."""
    opaque = False

    def __init__(self, game, item, n=1):
        super().__init__(game)
        self.item, self.n = item, n
        self.d = ITEMS[item]

    def act(self, a):
        if a in ("a", "b") and self.t > 0.35:
            self.close()

    def tap(self, pos):
        self.act("a")
        return True

    def draw(self, surf):
        from .. import icons
        k = min(1.0, self.t * 5)
        r = pygame.Rect(0, 0, 560, 128)
        r.center = (480, 170 + int((1 - k) * 30))
        ui.panel(surf, r, "gold" if self.d["kind"] == "key" else "window")
        q = pygame.Rect(r.x + 18, r.y + 18, 92, 92)
        ui.panel(surf, q, "box", False)
        icons.draw(surf, self.item, (q.x + 10, q.y + 10), 72)
        text(surf, self.item + (" x%d" % self.n if self.n > 1 else ""), (q.right + 18, r.y + 16), "l", GOLD if self.d["kind"] != "key" else INK, shadow=EDGE)
        ui.paragraph(surf, self.d["desc"], (q.right + 18, r.y + 50, r.right - q.right - 38), "s", INK)


ui.Got = Got


class Act:
    """Interaction part of the overworld scene."""

    def front(self):
        p = self.player
        dx, dy = DIRS[p.dir]
        return p.x + dx, p.y + dy

    def who_at(self, x, y):
        a = self.taken_tiles.get((x, y)) if hasattr(self, "taken_tiles") else None
        if a is not None:
            return a
        for w in self.wilds:
            if (w.x, w.y) == (x, y):
                return w
        return None

    def thing_at(self, x, y):
        """(kind, key, tile) of the object on a tile."""
        pr = self.prop_tiles.get((x, y))
        if pr:
            return pr.key.split(":")[0], pr.key, (pr.x, pr.y)
        if getattr(self, "_things_for", None) is not self.statics:
            self._things_for = self.statics
            self._things = {}
            for rows in self.statics.values():
                for r in rows:
                    k = r[5].split(":")[0]
                    if k == "tree":
                        continue
                    w = r[7][9].get("w", 1)
                    if w > 4:
                        continue
                    for i in range(w):
                        self._things.setdefault((r[8][0] + i, r[8][1]), (k, r[5], r[8]))
        o = self._things.get((x, y))
        if o and o[2] in self.area.map.open and o[0] in CLEAR:
            return None
        return o or self.living.thing_at(x, y)

    def is_counter(self, x, y):
        o = self.thing_at(x, y)
        return bool(o and o[0].startswith(("counter", "table", "stall", "market", "desk", "showcase")))

    def behind_counter(self, x, y):
        """Whoever stands behind the counter in front of the player, also a little to the side."""
        if not self.is_counter(x, y):
            return None
        dx, dy = DIRS[self.player.dir]
        for k in (0, 1, -1, 2, -2):
            b = self.who_at(x + dx + (k if dy else 0), y + dy + (k if dx else 0))
            if isinstance(b, Person) and (k == 0 or self.is_counter(x + (k if dy else 0), y + (k if dx else 0))):
                return b
        return None

    def hint_now(self):
        """(word, x, y) for the little sign over the thing in front of the player."""
        p = self.player
        if p.moving or self.script or self.game.top is not self:
            return None
        x, y = self.front()
        a = self.who_at(x, y)
        if a is None:
            b = self.behind_counter(x, y)
            if b:
                return "Talk", b.x, b.y - 1
        if isinstance(a, Wild):
            return None
        if a is not None:
            return "Say hello" if isinstance(a, Critter) else "Talk to %s" % a.name if a.name else "Talk", x, y - 1
        for d in self.drops:
            if not d.hidden and ((d.x, d.y) == (x, y) or (d.x, d.y) == (p.x, p.y)):
                return "Pick up", d.x, d.y
        o = self.thing_at(x, y)
        if o:
            if o[0] in CLEAR:
                return ("Clear" if self.helper(CLEAR[o[0]][0]) else "Look"), x, y
            if o[0] == "chest" and self.chest_open(o[2]):
                return None
            if o[0] in LABEL:
                return LABEL[o[0]], x, y
        if (x, y) in self.area.texts:
            t = self.area.texts[(x, y)]
            return ("Read" if self.area.kind == "world" else "Look"), x, y
        if self.area.map.is_water(x, y) and self.state.count("Fishing Rod") and self.stood > 0.25 and self.area.kind != "room":
            return "Fish", x, y
        return None

    # ------------------------------------------------------------------ the button
    def interact(self):
        if self.script or not self.ready or self.player.moving:
            return
        p = self.player
        x, y = self.front()
        a = self.who_at(x, y) or self.behind_counter(x, y)
        if a is not None:
            if a.moving and isinstance(a, Person):
                a.path = []
            self.meet(a)
            return
        if self.teller.on_use(self.area.name, x, y):
            return
        if self.check_drops(True):
            return
        o = self.thing_at(x, y)
        if o and self.use_thing(o, x, y):
            return
        pr = self.prop_tiles.get((x, y))
        t = self.area.texts.get((x, y)) or pr and pr.text
        if t:
            self.read(t, o)
            return
        for f in (self.partner, self.friend):
            if f and not f.hidden and (f.x, f.y) == (x, y):
                self.meet(f)
                return
        if self.area.map.is_water(x, y) and self.area.kind != "room":
            self.at_water()

    def meet(self, a):
        p = self.player
        if isinstance(a, Wild):
            self.contact(a, True)
        elif isinstance(a, Partner):
            self.pet_partner()
        elif isinstance(a, Friend):
            a.face(p.x, p.y)
            if not self.teller.on_talk(a.id):
                self.living.talk_friend(a)
        elif isinstance(a, Critter):
            if self.teller.on_talk(a.id):
                return
            self.pet(a)
        else:
            a.face(p.x, p.y)
            self.sfx("blip")
            if not self.teller.on_talk(a.id):
                self.living.talk(a)

    def pet(self, a):
        """A friendly Wildling that belongs to somebody."""
        from .. import audio
        a.face(self.player.x, self.player.y)
        a.asleep = False
        a.happy = 1.6
        a.hop = 0.34
        audio.cry(a.species)
        a.show("heart", 1.4)
        self.state.see(a.species)
        t = getattr(a, "data", {}).get("lines")
        self.say_quick(t if t else "%s is happy to see you." % (a.name or a.species))
        self.living.petted(a)

    def pet_partner(self):
        """Attention for the Wildling at your heels."""
        from .. import audio
        st, p = self.state, self.partner
        if not p or p.hidden:
            return
        c = p.c
        self.player.face(p.x, p.y)
        p.face(self.player.x, self.player.y)
        p.flip = p.dir == "right" or p.dir in ("up", "down") and p.flip
        p.calm = 0.0
        p.happy = 1.8
        p.hop = 0.34
        audio.cry(c.species)
        st.bump("pets")
        last = st.memory.get("pet", -999)
        up = False
        if st.time - last > 90:
            st.memory["pet"] = st.time
            up = c.add_bond(4)
            p.show("heart", 1.6)
        else:
            p.show(random.choice(("note", "heart", "p_note")), 1.4)
        line = self.partner_line(c)
        if up:
            line += " (*%s* now likes you even more!)" % c.name
        self.say_quick(line)

    def partner_line(self, c):
        """What the partner thinks of this place, weather and hour."""
        st = self.state
        z = self.zone
        opts = []
        if c.hp < c.max_hp * 0.35:
            opts = PARTNER["hurt"]
        elif c.status:
            opts = PARTNER["ill"]
        else:
            for k in (z, z.split("/")[0], self.weather, st.phase, clock.SEASONS[self.season_here()].lower() if self.area.outdoor else "indoor", c.types[0], "mood_" + c.pers.lower()):
                opts = opts + PARTNER.get(k, [])
            for t in c.types:
                opts = opts + PARTNER.get("%s_%s" % (t, self.weather), []) * 3
            opts = opts + PARTNER["any"] + PARTNER["hearts%d" % min(5, c.hearts)] * 2
        return random.choice(opts) % {"n": "*%s*" % c.name}

    # ------------------------------------------------------------------ objects
    def helper(self, types):
        for c in self.state.party:
            if not c.fainted and any(t in types for t in c.types):
                return c
        return None

    def chest_open(self, at):
        return "%s:%d,%d" % (self.area.name, at[0], at[1]) in self.state.taken

    def use_thing(self, o, x, y):
        k, key, at = o
        st = self.state
        if k in CLEAR:
            self.clear_way(k, at)
            return True
        if k == "chest":
            self.open_chest(at)
            return True
        special = self.living.use(k, key, at)
        if special:
            return True
        fn = getattr(self, "use_" + k, None)
        if fn:
            fn(at)
            return True
        return False

    def read(self, t, o=None):
        """Text of a sign or a piece of furniture."""
        lines = FURNITURE.get(t)
        if lines is None and t.isidentifier() and t.islower():
            lines = FURNITURE.get(t.split("_")[-1])
        if lines is None:
            lines = [t]
        pick = lines[self.state.stat("looks") % len(lines)]
        self.state.bump("looks")
        self.sfx("page" if self.area.kind == "world" else "blip")
        self.game.push(ui.Dialogue(self.game, pick.replace("\n", " \n "), style="paper" if self.area.kind == "world" and o and o[0] in ("sign", "signpost") else "window"))

    def clear_way(self, k, at):
        types, done, hint = CLEAR[k]
        c = self.helper(types)
        if not c:
            self.say_quick(hint)
            return
        self.run_script(self._clear(k, at, c, done, hint))

    def _clear(self, k, at, c, done, hint):
        from .. import audio
        from ..script import Stage
        s = Stage(self)
        i = yield from s.tell(hint.split(".")[0] + ". *%s* steps forward and looks at you. Shall it?" % c.name, choices=["Go ahead!", "Not now"], cancel=1)
        if i:
            return
        audio.cry(c.species)
        yield from s.wait(0.35)
        t = next(t for t in c.types if t in types_of(k))
        self.sfx("fx_" + t.lower())
        gx, gy = at[0] * TILE + 16, at[1] * TILE + 16
        for _ in range(16):
            self.parts.add("p_" + t, gx + random.uniform(-14, 14), gy + random.uniform(-14, 14), random.uniform(-70, 70), random.uniform(-110, 10), 0.7, 22, grav=160, spin=5)
        self.shake = 0.25
        yield from s.wait(0.25)
        self.sfx("break")
        self.state.cleared.add("%s:%d,%d" % (self.area.name, at[0], at[1]))
        self.area.map.open.add(tuple(at))
        self.build_statics()
        self.state.bump("cleared")
        self.puff(gx, gy, 9)
        yield from s.wait(0.4)
        yield from s.tell(done % ("*%s*" % c.name))

    def open_chest(self, at):
        from ..data.caves import CHESTS
        st = self.state
        id_ = "%s:%d,%d" % (self.area.name, at[0], at[1])
        if id_ in st.taken:
            self.say_quick("The chest is empty.")
            return
        item, n = (CHESTS.get(self.area.cave_key) or {}).get(tuple(at)) or self.living.chest(at)
        st.taken.add(id_)
        st.bump("chests")
        st.add_item(item, n)
        self.sfx("chest")
        self.sfx("item_big")
        self.game.push(Got(self.game, item, n))

    def check_drops(self, key):
        """Things on the ground: visible ones with the A button, hidden ones by walking over them."""
        p = self.player
        x, y = self.front()
        for d in list(self.drops):
            here = (d.x, d.y) == (p.x, p.y)
            if key and not d.hidden and (here or (d.x, d.y) == (x, y)) or key and d.hidden and here:
                self.pick_up(d)
                return True
        return False

    def pick_up(self, d):
        st = self.state
        self.drops.remove(d)
        if d.id:
            st.taken.add(d.id)
        st.add_item(d.item, d.n)
        st.bump("found")
        kind = ITEMS[d.item]["kind"]
        if d.item == "Song Shard":
            st.shards += 1
            st.bump("shards")
        self.sfx("item")
        if kind in ("material", "ingredient"):
            self.player.show(d.item, 1.1)
            self.game.toast(d.item + (" x%d" % d.n if d.n > 1 else ""), "%d in the bag" % st.count(d.item), d.item, "window", None)
        else:
            self.game.push(Got(self.game, d.item, d.n))

    # ------------------------------------------------------------------ furniture with a use
    def use_nestbox(self, at):
        from .box import BoxScreen
        self.sfx("menu")
        self.game.push(BoxScreen(self.game), lambda r: (self.new_leader(), self.autosave()))

    def use_healharp(self, at):
        self.living.heal_here()

    def use_bed(self, at):
        if self.area.name.split("/")[1] in ("home", "homestead") or self.living.may_sleep():
            self.run_script(self._sleep())
        else:
            self.say_quick("Somebody else's bed. It looks comfortable, though.")

    use_bigbed = use_bunk = use_bed

    def _sleep(self):
        from ..script import Stage
        s = Stage(self)
        i = yield from s.tell("A soft bed. Until when would you like to sleep?", choices=["Until morning", "Until evening", "Just a nap", "Not tired"], cancel=3)
        if i == 3:
            return
        st = self.state

        def go():
            st.clock = clock.next_time(st.clock, 7) if i == 0 else clock.next_time(st.clock, 20) if i == 1 else st.clock + 60
            st.heal_party()
            self.time_jump()
        self.sfx("heal")
        yield from s.fade(go, hold=0.9)
        st.bump("slept")
        yield from s.tell("Everybody is wide awake and in the best of health.")
        self.autosave()

    def use_campfire(self, at):
        self.cook()

    use_stove = use_campfire

    def cook(self):
        if not self.state.has("cooking"):
            self.say_quick("Something could be cooked here, if only you knew how. Uncle Basil would know.")
            return
        from .kitchen import Kitchen
        self.sfx("menu")
        self.game.push(Kitchen(self.game))

    def use_workbench(self, at):
        from .kitchen import Workbench
        self.sfx("menu")
        self.game.push(Workbench(self.game))

    def use_bench(self, at):
        self.run_script(self._sit())

    def _sit(self):
        from ..script import Stage
        s = Stage(self)
        i = yield from s.tell("A bench. You could rest for a while and watch the world go by.", choices=["Until sunset", "Until morning", "For an hour", "Walk on"], cancel=3)
        if i == 3:
            return
        st = self.state

        def go():
            st.clock = clock.next_time(st.clock, 19.8) if i == 0 else clock.next_time(st.clock, 7.6) if i == 1 else st.clock + 60
            self.time_jump()
        yield from s.fade(go, hold=0.7)
        if st.leader():
            st.leader().add_bond(2)
        self.play_music()

    def use_fountain(self, at):
        self.run_script(self._coin(at))

    def _coin(self, at):
        from ..script import Stage
        s = Stage(self)
        st = self.state
        t = self.area.texts.get(tuple(at)) or "The water splashes happily."
        i = yield from s.tell(t, choices=["Toss a coin (10)", "Just listen"], cancel=1)
        if i == 0 and st.coins >= 10:
            st.coins -= 10
            st.bump("wishes")
            self.sfx("splash")
            day = clock.day_number(st.clock)
            if st.memory.get("wish") != day:
                st.memory["wish"] = day
                b = random.choice(("rare", "xp", "coins", "catch"))
                st.buffs[b] = st.time + 300
                yield from s.tell({"rare": "For a moment the water shimmers in all colours. *Rare Wildlings* may be about!", "xp": "You feel ready to learn something new. *More experience* for a while!",
                                   "coins": "The coin sings as it sinks. *More coins* for a while!", "catch": "A warm feeling. *Wildlings will like you* a little more for a while!"}[b])
            else:
                yield from s.tell("Plop. One wish a day is enough, says the fountain.")

    def use_well(self, at):
        self.say_quick(random.choice(("You call into the well. After a while it answers, in a slightly different key.", "The water is clear and very far down.", "A Croakle looks up at you. It seems to live here.")))

    def use_berry(self, at):
        self.living.pick_berry(at)

    def use_piano(self, at):
        self.living.play_tune("piano")

    use_organ = use_harp = use_cello = use_drums = use_piano

    def use_telescope(self, at):
        from .moments import Stars
        if self.state.phase in ("night", "dusk"):
            self.game.push(Stars(self.game))
        else:
            self.say_quick("The telescope points at the sky. In the daytime, the stars keep their secrets.")

    def use_wardrobe(self, at):
        from .looks import LookEditor

        def done(r):
            from .. import people_gfx
            people_gfx.set_player(**self.state.look)
        self.sfx("menu")
        self.game.push(LookEditor(self.game, self.state.look), done)

    use_mirror = use_wardrobe

    def use_gramophone(self, at):
        self.living.gramophone()

    def use_arcade(self, at):
        self.living.arcade()

    # ------------------------------------------------------------------ water, soil and key items
    def at_water(self):
        st = self.state
        if st.count("Fishing Rod"):
            from .fishing import Fishing
            self.game.push(Fishing(self.game), lambda r: r and self.hooked(r))
        elif st.count("Skiff"):
            self.say_quick("Walk into the water to set out with your *Skiff*.")
        else:
            self.say_quick("The water glitters. With a rod, one could fish here. With a boat, one could go anywhere.")

    def hooked(self, r):
        """What came up on the hook: ("mon", Creature) or ("item", name, n)."""
        if r[0] == "mon":
            self.state.bump("fished")
            self.fight_wild([r[1]], None)
        else:
            self.state.add_item(r[1], r[2])
            self.game.push(Got(self.game, r[1], r[2]))

    def dig(self):
        st, p = self.state, self.player
        if self.area.kind != "world":
            self.say_quick("Digging here would only annoy somebody.")
            return
        self.run_script(self._dig())

    def _dig(self):
        from ..script import Stage
        s = Stage(self)
        st, p = self.state, self.player
        p.do("fish", 0.8)
        for _ in range(3):
            self.sfx("dig")
            for _ in range(5):
                self.parts.add("p_EARTH", p.x * TILE + 16, p.y * TILE + 30, random.uniform(-50, 50), random.uniform(-90, -40), 0.5, 14, grav=300, spin=6)
            yield from s.wait(0.32)
        p.pose = None
        if st.tmap and max(abs(st.tmap[0] - p.x), abs(st.tmap[1] - p.y)) <= 2:
            st.tmap = None
            st.bump("treasures")
            item, n = finds.treasure(st)
            yield from s.tell("*Clonk!* The shovel hits something. A little chest, wrapped in oilcloth!")
            yield from s.give(item, n)
            yield from s.coins(400 + 150 * len(st.chimes))
        else:
            for d in self.drops:
                if d.hidden and max(abs(d.x - p.x), abs(d.y - p.y)) <= 1:
                    self.pick_up(d)
                    return
            yield from s.tell("Nothing but earth, and one offended worm.")

    def use_key(self, n):
        st = self.state
        if n == "Lirien Map":
            self.open_map()
        elif n == "Fishing Rod":
            x, y = self.front()
            if self.area.map.is_water(x, y):
                self.at_water()
            else:
                self.say_quick("You need water for that. Stand at the edge and face it.")
        elif n == "Whistle":
            self.living.call_friend()
        elif n == "Camera":
            from .photo import PhotoMode
            if self.area.kind == "room":
                self.say_quick("The light is not good in here. Outside, among the Wildlings, that is where pictures happen.")
            else:
                self.game.push(PhotoMode(self.game))
        elif n == "Shovel":
            self.dig()
        elif n == "Cooking Pot":
            o = self.thing_at(*self.front())
            if o and o[0] in ("campfire", "stove"):
                self.cook()
            else:
                self.run_script(self.living.camp())
        elif n == "Chrono Charm":
            self.run_script(self.living.turn_time())
        elif n == "Season Harp":
            self.run_script(self.living.turn_season())
        elif n == "Music Box":
            self.run_script(self.living.music_box())

    def use_field_item(self, n):
        st = self.state
        d = ITEMS[n]
        if d["kind"] == "spray":
            st.use_item(n)
            st.buffs["quiet"] = st.time + d["minutes"]
            self.sfx("buff")
            self.game.push(ui.Dialogue(self.game, "A calm scent surrounds you. Wild Wildlings will take no notice of you for a while."))
        elif d["kind"] == "incense":
            st.use_item(n)
            st.buffs["incense"] = st.time + d["minutes"]
            self.sfx("buff")
            self.game.push(ui.Dialogue(self.game, "Sweet smoke drifts across the land. Curious noses are already turning your way."))
        elif d["kind"] == "tmap":
            if st.tmap is None:
                st.use_item(n)
                st.tmap = finds.treasure_spot(st)
                st.bump("maps")
            self.game.push(ui.Dialogue(self.game, "You unfold the old map. The red cross marks a spot near *%s*. Your own map shows it now." % places.zone_name(places.area("world").zone(*st.tmap))),
                           lambda r: self.open_map("treasure"))


def types_of(k):
    return CLEAR[k][0]


__all__ = ["Act", "Got", "clock", "fx", "land", "settings"]
