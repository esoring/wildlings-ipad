"""Plays many random battles without pictures and checks that the rules hold."""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wildlings.battle.ai import choose, next_member
from wildlings.battle.core import Battle, Team
from wildlings.creature import Creature
from wildlings.data.items import ITEMS
from wildlings.data.moves import MOVES
from wildlings.data.species import SPECIES
from wildlings.data.traits import ABILITIES

HELD = [n for n, d in ITEMS.items() if d["kind"] == "held"]


def one(seed):
    r = random.Random(seed)
    lv = r.randint(3, 60)

    def team(n, **kw):
        out = []
        for _ in range(n):
            c = Creature(r.choice(list(SPECIES)), max(2, lv + r.randint(-3, 3)), smart=r.random() < 0.7, rng=r)
            c.auto_talents(r)
            if r.random() < 0.6:
                c.item = r.choice(HELD)
            if r.random() < 0.3:
                c.ability = r.choice(list(ABILITIES))
            if r.random() < 0.3:
                c.set_moves(r.sample([m for m in MOVES if m != "Last Gasp"], 4))
            c.bond = r.randint(0, 255)
            c.hp = c.max_hp
            out.append(c)
        return Team("T", out, **kw)
    size = r.choice((1, 2))
    us = [team(r.randint(1, 4), human=True, ai=r.randint(0, 3))] + ([team(r.randint(1, 2), ai=2)] if size == 2 and r.random() < 0.6 else [])
    boss = None
    if r.random() < 0.2:
        boss = dict(hp=3.0, acts=2, shield=3, **{"break": "%s's shield is broken!"},
                    phases=[dict(at=0.66, text="Phase two", weather="storm", shield=2, stat={"atk": 1}), dict(at=0.3, types=["FIRE"], help=0.3)])
        them = [team(1, ai=2, wild=True)]
        size = (size, 1)
    else:
        them = [team(r.randint(1, 4), ai=r.randint(0, 3), crescendo=r.random() < 0.5, items=["Honey Drop"])]
    b = Battle(us, them, size=size, kind=r.choice(("wild", "trainer")), weather=r.choice(("clear", "rain", "sand", "fog", "snow", "sunny", "storm", "ash")),
               phase=r.choice(("day", "night", "dawn", "dusk")), terrain=r.choice(("cave", "meadow", "sea")), rng=random.Random(seed), boss=boss, xp_target=lv,
               first=r.choice((None, None, "us", "them")), difficulty=r.choice(("story", "normal", "hard")), harmony=r.randint(0, 5))
    log = b.start()
    while not b.result and b.round < 300:
        acts = {}
        for f in b.fighters(0):
            x = r.random()
            if x < 0.03 and b.bench(0, f.pos):
                acts[f.at] = {"do": "switch", "to": b.bench(0, f.pos)[0][0]}
            elif x < 0.06 and b.can_catch:
                acts[f.at] = {"do": "orb", "item": r.choice(("Bond Orb", "Star Orb", "Swift Orb")), "t": b.fighters(1)[0].at}
            elif x < 0.08:
                acts[f.at] = {"do": "item", "item": r.choice(("Honeycomb", "Sunpetal Tea", "Courage Candy", "Tuning Tonic")), "on": f.team.members.index(f.c)}
            else:
                acts[f.at] = choose(b, f)
        log += b.turn(acts)
        while b.needed():
            s, p = b.needed()[0]
            log += b.replace(s, p, next_member(b, s, p))
        for side in (0, 1):
            for f in b.place[side]:
                if f:
                    assert 0 <= f.hp <= f.max_hp + 200, (f.hp, f.max_hp)
                    assert all(-5 <= v <= 5 for v in f.stages.values())
    assert b.result, "endless battle %d" % seed
    for e in log:
        assert "e" in e
    return b, log


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    base = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    t = time.time()
    from collections import Counter
    res, rounds, combos, kinds = Counter(), 0, 0, Counter()
    for s in range(base, base + n):
        try:
            b, log = one(s)
        except Exception:
            print("seed", s)
            raise
        res[b.result] += 1
        rounds += b.round
        combos += b.stats["combos"]
        kinds.update(e["e"] for e in log)
    print(n, "battles", dict(res), "rounds avg %.1f" % (rounds / n), "combos avg %.2f" % (combos / n), "%.1fs" % (time.time() - t))
    print(dict(kinds))
