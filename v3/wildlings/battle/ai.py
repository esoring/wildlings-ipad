"""How trainers, friends and wild Wildlings decide."""
from ..data.items import ITEMS
from ..data.moves import MOVES
from . import rules as R


def choose(b, f):
    """An action (or several, for bosses that act more than once) for a fighter."""
    if f.acts > 1:
        out = []
        for _ in range(f.acts):
            a = _one(b, f, avoid=[x.get("i") for x in out if x["do"] == "move"])
            out.append(a)
        return out
    return _one(b, f)


def _one(b, f, avoid=()):
    level = f.team.ai
    rng = b.rng
    if level >= 2 and not f.boss:
        a = _items(b, f) or _switch(b, f)
        if a:
            return a
    best, act = -1e9, {"do": "move", "i": 0, "t": None}
    foes = b.fighters(1 - f.side)
    if not foes:
        return act
    moves = f.c.moves if any(m["pp"] > 0 for m in f.c.moves) else [{"name": "Last Gasp", "pp": 1}]
    full = b.gauge[f.side] >= R.GAUGE and (f.team.crescendo or f.team.human)
    noise = {0: 60, 1: 26, 2: 10, 3: 4}.get(level, 10)
    for i, m in enumerate(moves):
        if m["pp"] <= 0:
            continue
        name = m["name"]
        mv = MOVES[name]
        for g in foes if mv.get("spread") is None and (mv["power"] or "status" in mv or "foe_stat" in mv) else foes[:1]:
            v = score(b, f, g, name, level) + rng.uniform(-noise, noise)
            if i in avoid:
                v *= 0.6
            if v > best:
                best, act = v, {"do": "move", "i": i, "t": g.at}
    if full and MOVES[moves[act["i"]]["name"]]["power"] and level >= 1:
        act["cres"] = True
    return act


def score(b, f, g, name, level):
    """How good a move looks, in percent of the target's HP or something like it."""
    m = MOVES[name]
    if m["power"]:
        combo = b.combo(f, name) if level >= 1 else None
        hits = b.targets(f, name, g.at)
        if combo and combo.get("spread"):
            hits = b.fighters(1 - f.side)
        total = 0
        for h in hits:
            d, eff = b.damage(f, h, name, combo=combo, roll=0.94, spread=len(hits) > 1)
            if level == 0:
                d, eff = m["power"] / 3, 1
            v = min(100, 100 * d / max(1, h.hp))
            if d >= h.hp and level >= 1:
                v += 28 + (12 if m.get("priority", 0) > 0 else 0)
            if h.guard:
                v *= 0.2
            total += v if h.side != f.side else -1.2 * v
        acc = 1.0 if m["acc"] is None else m["acc"] / 100
        v = total * (0.35 + 0.65 * acc)
        if level >= 2:
            if m.get("drain") and f.hp < f.max_hp * 0.6:
                v += 8
            if m.get("status") and not g.c.status:
                v += m["status"][1] * 0.12
            if m.get("recoil") and f.low():
                v -= 14
            if m.get("priority", 0) > 0 and f.low():
                v += 10
        return v
    if level == 0:
        return 18
    v = 0
    hurt = 1 - f.hp / f.max_hp
    p = b.partner(f)
    if m.get("heal") and m["heal"] >= 0.3:
        v = 85 * hurt if hurt > 0.45 else -10
    if m.get("team_heal"):
        team = b.fighters(f.side)
        v = max(v, 60 * sum(1 - x.hp / x.max_hp for x in team) / len(team) * (1.6 if len(team) > 1 else 1.0) - 8)
    if m.get("team_cure"):
        v = max(v, 34 if any(x.c.status for x in b.fighters(f.side)) else -10)
    if m.get("status"):
        ok = not g.c.status and m["status"][0] not in g.ab.get("immune", ()) and not (g.boss and m["status"][0] == "sleep")
        ok = ok and not (m["status"][0] == "burn" and "FIRE" in g.types or m["status"][0] == "poison" and ("TOXIC" in g.types or "METAL" in g.types)
                         or m["status"][0] == "para" and "VOLT" in g.types or m["status"][0] == "chill" and "FROST" in g.types)
        v = {"sleep": 48, "para": 34, "burn": 32, "poison": 34, "chill": 28}[m["status"][0]] * (m["acc"] or 100) / 100 * (0.4 + 0.6 * g.hp / g.max_hp) if ok else -20
    if m.get("foe_stat"):
        n = sum(max(0, 3 + g.stages[k]) for k in m["foe_stat"]) / len(m["foe_stat"])
        v = max(v, 9 * n * (0.4 + 0.6 * g.hp / g.max_hp) - 6 * hurt)
    for key in ("self_stat", "team_stat", "partner_stat"):
        if m.get(key):
            who = p if key == "partner_stat" and p else f
            useful = [k for k in m[key] if k not in ("atk", "mag") or who.c.stat(k) >= 0.85 * max(who.c.stat("atk"), who.c.stat("mag"))]
            n = sum(max(0, 2.6 - who.stages[k]) * d for k, d in m[key].items() if k in useful)
            v = max(v, 9.5 * n * (1 - hurt) if who.hp > who.max_hp * 0.4 else 0)
    if m.get("weather"):
        same = b.weather == m["weather"]
        v = max(v, -20 if same else 30 if any(R.weather_power(m["weather"], MOVES[x["name"]]["type"]) > 1 for x in f.c.moves if MOVES[x["name"]]["power"]) else 4)
    if m.get("guard"):
        big = b.gauge[1 - f.side] >= R.GAUGE
        v = (40 if big else 6 if level >= 2 else 0) * (0.35 ** f.chain)
    if m.get("cover"):
        v = max(v, 34 if p and p.low() and not f.low() else -5)
    if m.get("reset"):
        n = sum(sum(x.stages.values()) for x in b.fighters(1 - f.side)) - sum(sum(x.stages.values()) for x in b.fighters(f.side))
        v = 12 * n - 6
    return v


def _items(b, f):
    t = f.team
    if not t.items or f.hp > f.max_hp * 0.3 or b.rng.random() < 0.25:
        return None
    for n in t.items:
        if ITEMS[n]["kind"] == "heal":
            t.items.remove(n)
            return {"do": "item", "item": n, "on": t.members.index(f.c)}
    return None


def matchup(b, f, c):
    """Rough worth of a creature against the foes that stand there."""
    v = 0
    for g in b.fighters(1 - f.side):
        give = max((R.effect(MOVES[m["name"]]["type"], g.types) for m in c.moves if MOVES[m["name"]]["power"]), default=1)
        take = max((R.effect(t, c.types) for t in g.types), default=1)
        v += give - 1.15 * take
    return v


def _switch(b, f):
    if f.team.human or b.rng.random() > (0.5 if f.team.ai >= 3 else 0.2):
        return None
    bench = b.bench(f.side, f.pos)
    if not bench or b.round - f.turn_in < 2:
        return None
    now = matchup(b, f, f.c)
    worst = min(f.stages.values())
    if now > -0.75 and worst > -3:
        return None
    i, c = max(bench, key=lambda x: matchup(b, f, x[1]) + 0.4 * x[1].hp / x[1].max_hp)
    if matchup(b, f, c) > now + 0.6:
        return {"do": "switch", "to": i}
    return None


def next_member(b, side, pos):
    """Whom the computer sends in after one has fallen."""
    bench = b.bench(side, pos)
    if not bench:
        return None
    f = next((x for x in b.place[side] if x), None)
    if b.team_of(side, pos).ai < 2 or f is None:
        return bench[0][0]
    return max(bench, key=lambda x: matchup(b, f, x[1]))[0]
