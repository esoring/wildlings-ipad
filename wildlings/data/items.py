"""Items: orbs for catching, medicine for healing."""

ITEMS = {
    "Bond Orb": {"kind": "orb", "mult": 1.0, "price": 200, "color": (60, 200, 190),
                 "desc": "A basic orb for befriending wild Wildlings."},
    "Great Orb": {"kind": "orb", "mult": 1.5, "price": 600, "color": (70, 120, 240),
                  "desc": "A better orb with a higher catch rate."},
    "Ultra Orb": {"kind": "orb", "mult": 2.2, "price": 1200, "color": (40, 40, 50),
                  "desc": "A high-performance orb for tough catches."},
    "Potion": {"kind": "heal", "amount": 20, "price": 300, "desc": "Restores 20 HP."},
    "Super Potion": {"kind": "heal", "amount": 60, "price": 700, "desc": "Restores 60 HP."},
    "Hyper Potion": {"kind": "heal", "amount": 150, "price": 1200, "desc": "Restores 150 HP."},
    "Full Heal": {"kind": "cure", "price": 500, "desc": "Cures any status condition."},
    "Revive": {"kind": "revive", "price": 1500, "desc": "Revives a fainted Wildling with half HP."},
    "Ether": {"kind": "pp", "amount": 10, "price": 900, "desc": "Restores 10 PP to every move."},
}

ITEM_ORDER = ["Bond Orb", "Great Orb", "Ultra Orb", "Potion", "Super Potion", "Hyper Potion",
              "Full Heal", "Revive", "Ether"]


def shop_stock(sigils):
    stock = ["Bond Orb", "Potion"]
    if sigils >= 1:
        stock += ["Great Orb", "Super Potion", "Full Heal"]
    if sigils >= 2:
        stock += ["Revive", "Ether"]
    if sigils >= 3:
        stock += ["Ultra Orb", "Hyper Potion"]
    return stock
