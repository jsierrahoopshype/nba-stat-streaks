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

SUMMARY = """## The short version

**BDL is good enough to replace data.bin from 1982-83 on (one season, 1984-85, needs a few gaps filled). Before 1974-75 it is not, because BDL leaves too many rebounds and assists blank.** Confidence: high.

- **73-9 could move completely.** It only uses 1990-91 on, and every one of those seasons passes at 99.5% or better.
- **The Dream Team could move partly.** It starts in 1951-52. 1974-75 to 1981-82 and 1984-85 need gaps filled, and 1951-52 to 1973-74 stay on data.bin under the rule used here.
- **The bigger news is about data.bin.** Points are right in every era. From 1985-86 rebounds, minutes and shooting are right too. But assists, steals, blocks, turnovers and fouls are wrong in roughly 15% to 30% of rows, up to 2023-24: a player who had 0 is often shown with 1 or more. Added up over a season, that inflates assists by about 13%, steals by about 45% and blocks by about 60%. 2024-25 and 2025-26 are clean.
- **Before 1985-86, most of data.bin's rebounds, assists and minutes are estimates.** They differ from the real box score far more often than they match it.

"Keep data.bin" for 1946-47 to 1973-74 therefore means "BDL cannot replace it alone", not "data.bin is right". Where BDL has a number for those years it is almost always the real one.

### How sure is this?

- History and BDL share a source: they even share the same mistakes (see "Games filed under different players"). So history agreeing with BDL is not independent proof.
- The check that does not lean on history is the official season totals. From 1986-87 on, BDL's box scores add up to them almost exactly. data.bin's do for points and rebounds, but only for about 1 player in 8 in assists. See "The same check on data.bin".

### What BDL gets wrong

- **Ghost lines, 1959-60 to 1983-84.** Players with points in games they did not play. They can be spotted and dropped with BDL's own data.
- **Games under the wrong player, 1984-85 and 1985-86.** Four cases, for example nine Mychal Thompson games credited to Bernard Thompson. data.bin is right in all four.
- **Minutes, 2005-06 and 2006-07.** About 930 lines differ from history, most by 1 or 2 minutes.
- **2023-24.** A few dozen rebounds, assists, steals and blocks are off by one, probably because BDL missed later NBA corrections.
- **Zeros instead of blanks.** Minutes show 0, not blank, whenever they are missing. Other stats do this now and then. Treat a whole team on 0 as "not recorded".
- **A few seconds on the floor.** From 2018-19 BDL shows the same 0:00 line for someone who played two seconds and someone who never got in.
- One missing playoff box score (Milwaukee against Philadelphia, 3 May 1986) and one regular-season game (Milwaukee Hawks against Baltimore, 1953-54).

### Other data.bin mistakes found

- Two Brandon Williamses in one, as you knew. Also four Matt Guokas Sr. games filed under his son.
- The 1948 and 1949 Finals show 0 points for everyone, because the numbers sit one column over (points under field goals). The 1950 Finals are in there twice: once right, once with the same slip. George Mikan and Joe Fulks lose points per game because of it.
- Old shot attempts are not real: before the 1980s, field-goal attempts follow a formula from field goals made. Free-throw attempts are often missing before 1963-64, and three-point attempts are mostly missing from 1979-80 to 1984-85.
- Eight division tie-break games from 1948 to 1957 are missing.
- In 2024-25 and 2025-26, playoff and play-in games are not marked as such, and the 2025-26 Cup final is counted as a normal game.

## If the games switched

**Old 73-9 results stay as history but should not be compared with new ones.** Each stored result was scored with the old ratings against the old bar. After a switch the average rating drops, and so does the 2015-16 Warriors five that the bar is built from (numbers below). Use the new data for new games only, and start a new leaderboard period on the day of the switch.

**The server keeps its scoring bar.** It is calculated once and stored. Reloading the game data does not recalculate it, so that has to be done on purpose at the same moment. Otherwise new, lower ratings would face the old, higher bar.

**The Dailies.** The best possible answer for each day is worked out in advance, but tries are scored on live data. Regenerate every queued day after the switch, and switch between two days, never during one.

## Beat LeBron and Keep or Swap

**1986-87 on: yes, good enough.** At least 98% of points, rebounds and assists totals match exactly in most seasons, and points practically always. Exceptions: 2023-24 (91% of rebound and 87% of steal totals, usually off by one) and games played from 2019-20 (about 92%, the few-seconds problem).

**1983-84 to 1985-86: close, but not as good as what you have.** **Before 1983-84: no.** Too many blanks, and early point totals do not add up to the official ones either.

nba-player-data already holds the official totals for every season, so there is no reason to replace it for past seasons. BDL would make sense for keeping a current season fresh.

## Switch plan (not built)

1. **Agree with Alberto** (below) and read BDL's terms. I could not confirm whether they allow publishing its box scores in a public file.
2. **Make a corrected history file.** From 1974-75 on, take BDL. Drop ghost lines, repair the four wrong-player cases, treat whole-team zeros as blanks, and fill gaps from data.bin. Before 1974-75, use data.bin with BDL's real numbers wherever they exist. Remove the empty Finals copies, and mark playoffs in the last two seasons.
3. **Try it on copies of both games**, comparing ratings and win rates with today's.
4. **Switch between two Dailies.** Load the new data, recalculate the 73-9 bar, regenerate the queued Dailies and start a new leaderboard period.
5. **Keep the old file for a month** so the change can be undone.

A cheaper idea for the early years: both games only use season averages, never single games. Official season and playoff totals would fix 1951-52 to 1973-74 better than any box-score source. Not tested here.

**What Alberto would have to agree to**

- Replacing the frozen file behind data.bin (seasons to 2023-24), or letting our two games read a separate corrected file and leaving his alone. The second is safer.
- If his file changes: Draft Roulette and every other BoxScoreLab game that reads it change too, so he has to test them.
- Splitting Brandon Williams into two names, and any other renamed player, because names link the data to salaries and positions.
- Who builds the file each season and holds the BDL key. The key must never go into his public repo.
- Nothing about 2026-27: that is his PR 18 and stays as it is.
"""
REVIEW = """**Result of the outside check (two rounds, two reviewers who had not seen this work or these rulings).**

- Round 1, an earlier draw of 20: the seven "BDL wrong" rulings were confirmed. But three of the 20 compared the wrong two games (same opponent, same points), because old seasons were being matched on data.bin's estimated rebounds and minutes. That was fixed: games are now matched in date order on points and free throws. False field-goal differences fell from 8,174 to 846.
- Round 2, the 20 above: all 20 pairings are correct. All 15 rulings are confirmed (7 BDL wrong, 8 data.bin wrong). The five that could not be settled here (16 to 20) are all data.bin errors according to Basketball-Reference, so the "can't be settled" pile probably leans the same way.

The table picks rare cases on purpose (7 BDL errors out of 20). It does not show how often each source is wrong. Section d) does."""
