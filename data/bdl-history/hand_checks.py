"""hand_checks.py - what was read and decided by hand, kept apart from what is computed."""

# (data.bin name or BDL id, BDL id or NBA id) pairs that must never be joined.
EXCLUDE_PAIRS = set()

# BDL id -> NBA.com id, where the names alone were not enough.
HAND_IDS = {
    46389679: 77807,   # BDL "George A." = data.bin George Pastushok; NBA.com has one "George A. Pastushok"
    46390754: 76769,   # BDL "Elmer R." = data.bin Elmer Gainer; NBA.com has one "Elmer R. Gainer"
    46389690: 76609,   # Bob Duffy of 1946-47; the only other Bob Duffy id (76610) is the 1962-65 player
}

# What the names in "One data.bin name, more than one BDL player" really are. "" = closing note.
MIXED = {
    "brandon williams": "**Two people.** data.bin puts the current guard's 2024-25 and 2025-26 games under the 1997-2003 player",
    "ed obannon": "One person. NBA.com (and BDL) gave him two ids",
    "john coker": "One person. NBA.com (and BDL) gave him two ids",
    "loy vaught": "One person. NBA.com (and BDL) gave him two ids",
    "robert werdann": "One person. NBA.com (and BDL) gave him two ids",
    "": "Also mixed up in data.bin: four of Matt Guokas Sr.'s 1947 Finals games are under his son, Matt Guokas "
        "(rookie season 1966-67). BDL has them under the father.",
}

_FS = "Father and son: two people, kept apart"
_TWO = "Two people, no family link assumed: careers do not overlap, kept apart"
_OVER = "Two people active at the same time: different teams or games, kept apart"
_DUP = "ONE person with two ids at NBA.com and BDL: join them when counting careers"

# normalized name -> result of reading the career spans, teams and ids of everyone who shares it
SAME_NAME = {
    "bill smith": _TWO, "bob duffy": _TWO, "bobby jones": _TWO, "brandon williams": "Two people, kept apart in BDL. data.bin mixes them up",
    "cedric henderson": _TWO, "charles jones": _OVER + " (a third, Charles R. Jones of 1998-2000, has his own id)",
    "charles smith": "Three people, kept apart", "charlie davis": _TWO, "chris johnson": _OVER, "chris smith": _TWO,
    "chris wright": _OVER, "david johnson": "Two people: the older one is Ralph Johnson, whom BDL calls David Johnson",
    "dee brown": _TWO, "duane washington": _TWO, "ed obannon": _DUP, "eddie johnson": _OVER, "gary payton": _FS,
    "gary trent": _FS, "george johnson": "Three people, kept apart", "george king": _TWO, "gerald henderson": _FS,
    "glen rice": _FS, "glenn robinson": _FS, "greg smith": _TWO, "jabari smith": _FS, "jack turner": _TWO,
    "jaren jackson": _FS, "jim paxson": _FS, "john coker": _DUP, "john lucas": _FS, "johnny davis": _TWO,
    "ken johnson": _TWO, "kenyon martin": _FS + " (the son is KJ Martin)", "kevin porter": _TWO,
    "kurt rambis": _DUP + " (one Suns game, 13 November 1990, sits under the second id)",
    "larry drew": _FS, "larry johnson": _TWO, "larry nance": _FS, "loy vaught": _DUP, "marcus williams": _OVER,
    "mark davis": _TWO, "mark jones": _TWO, "matt guokas": _FS + ". data.bin mixes up four games",
    "michael smith": _OVER, "mike dunleavy": _FS, "mike james": _TWO,
    "moses malone": "BDL error: the second entry is one line in a Spurs box score (15 May 1983) while Malone played for the 76ers that day. Left without an NBA id",
    "patrick ewing": _FS, "reggie williams": _TWO, "robert werdann": _DUP, "ron harper": _FS,
    "steven smith": "Two people: Steve Smith and Steven Smith, kept apart", "tim hardaway": _FS, "tony mitchell": _OVER,
    "walker russell": _FS, "willie jones": "Two people: the second is Hutch Jones, kept apart",
}

SUMMARY = ""
REVIEW = ""
