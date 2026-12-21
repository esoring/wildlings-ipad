"""Shared item-use rules for battle and overworld."""
from .data.items import ITEMS
from .data.moves import MOVES
from .data.species import evo_by_item

# items used on the player rather than on one Wildling
FIELD_KINDS = ("spray", "key")


def can_use(item, c):
    """Returns (ok, reason)."""
    it = ITEMS[item]
    k = it["kind"]
    if k == "heal":
        if c.fainted:
            return False, "It won't work on a fainted Wildling."
        if c.hp >= c.max_hp:
            return False, "%s's HP is already full." % c.name
    elif k == "cure":
        if c.fainted or not c.status:
            return False, "It won't have any effect."
    elif k == "revive":
        if not c.fainted:
            return False, "%s hasn't fainted." % c.name
    elif k == "pp":
        if all(m["pp"] >= MOVES[m["name"]]["pp"] for m in c.moves):
            return False, "Its PP is already full."
    elif k == "crystal":
        if not evo_by_item(c.species, item):
            return False, "It won't have any effect on %s." % c.name
    elif k == "level":
        if c.fainted:
            return False, "It won't work on a fainted Wildling."
        if c.level >= 100:
            return False, "%s can't grow any further." % c.name
    elif k in ("orb", "spray", "key"):
        return False, "You can't use that here."
    return True, ""


def apply(item, c):
    """Applies an item to a creature. Returns a message."""
    it = ITEMS[item]
    k = it["kind"]
    if k == "heal":
        before = c.hp
        c.hp = min(c.max_hp, c.hp + it["amount"])
        return "%s recovered %d HP!" % (c.name, c.hp - before)
    if k == "cure":
        c.status = None
        c.sleep_turns = 0
        return "%s is cured!" % c.name
    if k == "revive":
        c.hp = max(1, c.max_hp // 2)
        c.status = None
        return "%s was revived!" % c.name
    if k == "pp":
        for m in c.moves:
            m["pp"] = min(MOVES[m["name"]]["pp"], m["pp"] + it["amount"])
        return "%s's PP was restored!" % c.name
    return ""
