"""Items: orbs for catching, medicine for healing, crystals for evolving, key items."""

ITEMS = {
    # ---- orbs
    "Bond Orb": {"kind": "orb", "mult": 1.0, "price": 200, "color": (60, 200, 190),
                 "desc": "A basic orb for befriending wild Wildlings."},
    "Great Orb": {"kind": "orb", "mult": 1.5, "price": 600, "color": (70, 120, 240),
                  "desc": "A better orb with a higher catch rate."},
    "Ultra Orb": {"kind": "orb", "mult": 2.2, "price": 1200, "color": (40, 40, 50),
                  "desc": "A high-performance orb for tough catches."},
    "Swift Orb": {"kind": "orb", "mult": 1.0, "special": "swift", "price": 1000, "color": (250, 210, 70),
                  "desc": "Works wonders if thrown on the very first turn of a battle."},
    "Moonlit Orb": {"kind": "orb", "mult": 1.0, "special": "moon", "price": 1000, "color": (90, 70, 170),
                    "desc": "Much better at dusk, at night and deep in caves."},
    "Prism Orb": {"kind": "orb", "mult": 1.0, "special": "prism", "price": 1000, "color": (240, 120, 200),
                  "desc": "Shines brightest on Wildlings you have never caught before."},
    # ---- medicine
    "Potion": {"kind": "heal", "amount": 20, "price": 300, "desc": "Restores 20 HP."},
    "Super Potion": {"kind": "heal", "amount": 60, "price": 700, "desc": "Restores 60 HP."},
    "Hyper Potion": {"kind": "heal", "amount": 150, "price": 1200, "desc": "Restores 150 HP."},
    "Full Heal": {"kind": "cure", "price": 500, "desc": "Cures any status condition."},
    "Revive": {"kind": "revive", "price": 1500, "desc": "Revives a fainted Wildling with half HP."},
    "Ether": {"kind": "pp", "amount": 10, "price": 900, "desc": "Restores 10 PP to every move."},
    "Growth Tonic": {"kind": "level", "price": 4000,
                     "desc": "A rare tonic brewed from sunspire honey. Raises a Wildling's level by 1."},
    "Calm Spray": {"kind": "spray", "steps": 200, "price": 600,
                   "desc": "A soothing mist. Wild Wildlings leave you alone for 200 steps."},
    # ---- evolution crystals
    "Ember Crystal": {"kind": "crystal", "price": 2500, "color": (250, 110, 50),
                      "desc": "A crystal with a flame trapped inside. Some Wildlings evolve when touched by it."},
    "Tide Crystal": {"kind": "crystal", "price": 2500, "color": (70, 150, 240),
                     "desc": "It always feels cool and damp, like a pebble from the sea."},
    "Leaf Crystal": {"kind": "crystal", "price": 2500, "color": (90, 200, 90),
                     "desc": "A green crystal with a tiny leaf frozen inside."},
    "Spark Crystal": {"kind": "crystal", "price": 2500, "color": (250, 220, 60),
                      "desc": "It crackles quietly. Your hair stands up when you hold it."},
    "Frost Crystal": {"kind": "crystal", "price": 2500, "color": (170, 230, 255),
                      "desc": "A crystal of ice that never melts, even in the desert."},
    "Moon Crystal": {"kind": "crystal", "price": 2500, "color": (220, 220, 255),
                     "desc": "It glows softly at night, like a little piece of the moon."},
    "Sun Crystal": {"kind": "crystal", "price": 2500, "color": (255, 180, 60),
                    "desc": "It stays warm even in the dark. Found near the Sunspire."},
    "Dusk Crystal": {"kind": "crystal", "price": 2500, "color": (120, 70, 160),
                     "desc": "A dark crystal that seems to swallow light."},
    # ---- key items
    "Region Map": {"kind": "key", "price": 0,
                   "desc": "A map of the region. Areas appear on it once you have visited them. Open it with M."},
    "Skyglider": {"kind": "key", "price": 0,
                  "desc": "A folding glider. Use it from the map to fly to any town or city you have visited."},
}

ITEM_ORDER = ["Bond Orb", "Great Orb", "Ultra Orb", "Swift Orb", "Moonlit Orb", "Prism Orb",
              "Potion", "Super Potion", "Hyper Potion", "Full Heal", "Revive", "Ether", "Growth Tonic",
              "Calm Spray",
              "Ember Crystal", "Tide Crystal", "Leaf Crystal", "Spark Crystal", "Frost Crystal", "Moon Crystal",
              "Sun Crystal", "Dusk Crystal",
              "Region Map", "Skyglider"]

# what each town's shop sells on top of the basics
SHOP_SPECIALS = {
    "willowbrook": [],
    "brightwater_city": ["Swift Orb", "Calm Spray"],
    "fernhollow": ["Leaf Crystal"],
    "tidewater_coast": ["Tide Crystal"],
    "ironridge_city": ["Spark Crystal", "Prism Orb", "Calm Spray"],
    "sunspire_oasis": ["Sun Crystal", "Prism Orb"],
    "cinder_volcano": ["Ember Crystal"],
    "frostpeak_pass": ["Frost Crystal", "Moonlit Orb"],
    "aurora_city": ["Moon Crystal", "Dusk Crystal", "Moonlit Orb", "Swift Orb", "Prism Orb", "Calm Spray"],
}


def shop_stock(sigils, place=None):
    stock = ["Bond Orb", "Potion"]
    if sigils >= 1:
        stock += ["Great Orb", "Super Potion", "Full Heal"]
    if sigils >= 2:
        stock += ["Revive", "Ether"]
    if sigils >= 3:
        stock += ["Ultra Orb", "Hyper Potion"]
    for it in SHOP_SPECIALS.get(place, []):
        if it not in stock:
            stock.append(it)
    return stock
