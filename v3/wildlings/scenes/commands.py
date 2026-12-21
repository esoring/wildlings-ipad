"""Executes script commands yielded by story scripts.

A command is a tuple (op, *args). Each op eventually calls done(result).
"""
from .. import sprites
from ..data.items import ITEMS
from ..settings import DIRS, OPPOSITE
from ..ui import Dialogue, Fade, Notice

DIR_CHARS = {"u": "up", "d": "down", "l": "left", "r": "right"}


def execute(ow, cmd, done):
    game = ow.game
    st = game.state
    op, args = cmd[0], cmd[1:]

    if op == "say":
        msg, speaker = args[0], (args[1] if len(args) > 1 else None)
        game.push(Dialogue(game, game.fmt(msg), game.fmt(speaker) if speaker else None), lambda r: done(r))
    elif op == "ask":
        msg, choices, speaker = args[0], args[1], (args[2] if len(args) > 2 else None)
        game.push(Dialogue(game, game.fmt(msg), game.fmt(speaker) if speaker else None, choices=choices),
                  lambda r: done(r))
    elif op == "move":
        who, steps = args
        a = ow.actor(who)
        if a is None or not steps:
            done()
            return
        a.path = [DIR_CHARS.get(c, c) for c in steps] if isinstance(steps, str) else list(steps)
        a.path_done = done
    elif op == "face":
        who, d = args
        a = ow.actor(who)
        if a:
            a.dir = d
        done()
    elif op == "face_each_other":
        n = ow.npc(args[0])
        p = ow.player
        if n:
            dx, dy = p.x - n.x, p.y - n.y
            if abs(dx) > abs(dy):
                n.dir = "right" if dx > 0 else "left"
            else:
                n.dir = "down" if dy > 0 else "up"
            p.dir = OPPOSITE[n.dir]
        done()
    elif op == "approach":
        n = ow.npc(args[0])
        p = ow.player
        if not n:
            done()
            return
        dx, dy = DIRS[n.dir]
        dist = abs(p.x - n.x) + abs(p.y - n.y)
        n.path = [n.dir] * max(0, dist - 1)
        n.path_done = done
    elif op == "exclaim":
        a = ow.actor(args[0])
        if a:
            a.exclaim = 0.7
        game.sfx("blip")
        ow.timers.append([0.7, done])
    elif op == "wait":
        ow.timers.append([args[0], done])
    elif op == "battle":
        trainer = args[0]
        opts = args[1] if len(args) > 1 else {}
        ow.start_battle(trainer=trainer, done=done, opts=opts)
    elif op == "wild":
        species, level = args[0], args[1]
        opts = args[2] if len(args) > 2 else {}
        ow.start_wild(species, level, done=done, opts=opts)
    elif op == "heal":
        st.heal_party()
        st.bump("heals")
        game.sfx("heal")
        game.push(Fade(game, None, 0.8, color=(255, 255, 255)), lambda r: done())
    elif op == "give":
        item, n = args[0], (args[1] if len(args) > 1 else 1)
        st.add_item(item, n)
        game.sfx("levelup")
        label = item + (" x%d" % n if n > 1 else "")
        game.push(Dialogue(game, game.fmt("{player} received %s!" % label)), lambda r: done())
    elif op == "money":
        st.money += args[0]
        done()
    elif op == "flag":
        st.flags.add(args[0])
        ow.refresh_npcs()
        done()
    elif op == "unflag":
        st.flags.discard(args[0])
        ow.refresh_npcs()
        done()
    elif op == "hide":
        n = ow.npc(args[0])
        if n:
            n.visible = False
        done()
    elif op == "show":
        n = ow.npc(args[0])
        if n:
            n.visible = True
        done()
    elif op == "npc_pos":
        n = ow.npc(args[0])
        if n:
            n.place(args[1], args[2])
        done()
    elif op == "warp":
        key, x, y, d = args

        def mid():
            ow.load_map(key, x, y, d)

        game.push(Fade(game, mid, 0.8), lambda r: done())
    elif op == "respawn":
        st.respawn = (st.map, st.x, st.y)
        done()
    elif op == "starter":
        from .menus import StarterSelect
        game.push(StarterSelect(game), lambda r: done(r))
    elif op == "shop":
        from .menus import Shop
        game.push(Shop(game, args[0] if args else None), lambda r: done())
    elif op == "worldmap":
        from .worldmap import WorldMap
        game.push(WorldMap(game, fly=bool(args and args[0])), lambda r: done(r))
    elif op == "box":
        from .menus import BoxScene
        game.push(BoxScene(game), lambda r: done())
    elif op == "credits":
        from .menus import Credits
        game.push(Credits(game), lambda r: done())
    elif op == "sigil":
        if args[0] not in st.sigils:
            st.sigils.append(args[0])
        st.sync_sigil_flags()
        ow.refresh_npcs()
        game.sfx("catch")
        game.push(Notice(game, "%s obtained!" % args[0], 2.2), lambda r: done())
    elif op == "notice":
        game.push(Notice(game, game.fmt(args[0]), args[1] if len(args) > 1 else 2.0), lambda r: done())
    elif op == "flash":
        color = args[0] if args else (255, 255, 255)
        game.sfx("super")
        game.push(Fade(game, None, 0.6, color=color), lambda r: done())
    elif op == "music":
        game.music(args[0])
        done()
    elif op == "sfx":
        game.sfx(args[0])
        done()
    elif op == "call":
        r = args[0]()
        done(r)
    else:
        raise ValueError("Unknown script command %r" % (op,))
