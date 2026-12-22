"""Names and looks of everybody who plays a part."""
CAST = {
    "player": ("{player}", "player"), "pip": ("Pip", "pip"), "rubato": ("Rubato", "rubato"), "tamsin": ("Tamsin", "tamsin"), "orrin": ("Orrin", "orrin"),
    "basil": ("Uncle Basil", "basil"), "linden": ("Professor Linden", "linden"), "odette": ("Madam Odette", "odette"), "sordina": ("Sordina", "sordina"),
    "coda": ("Coda", "coda"), "presto": ("Presto", "presto"), "largo": ("Largo", "largo"), "juniper": ("Juniper", "juniper"), "maren": ("Maren", "maren"),
    "barley": ("Barley", "barley"), "rye": ("Rye", "rye"), "volta": ("Volta", "volta"), "brasa": ("Brasa", "brasa"), "tolland": ("Tolland", "tolland"),
    "sefa": ("Sefa", "sefa"), "isolde": ("Isolde", "isolde"), "reverie": ("Reverie", "reverie"), "alda": ("Alda", "alda"), "ottilie": ("Ottilie Quill", "ottilie"),
    "captain": ("Captain Brine", "captain"), "hush1": ("Hush Agent", "hush_m"), "hush2": ("Hush Agent", "hush_f"), "keeper": ("Fennimore", "grandpa"),
    "quill": ("Mr. Quill", "man_b"), "halvard": ("Captain Halvard", "ghost"), "smutje": ("Smutje, the Cook", "ghost"), "mate": ("The First Mate", "ghost"), "voice": ("A quiet voice", None), "crowd": ("The crowd", None), "door": ("Behind the door", None), "all": ("Everybody", None),
}


def _find(who):
    if who in CAST:
        return CAST[who]
    from .folk import FOLK
    return (FOLK[who]["name"], FOLK[who]["look"]) if who in FOLK else (who, None)


def name_of(who):
    return _find(who)[0]


def look_of(who):
    return _find(who)[1]
