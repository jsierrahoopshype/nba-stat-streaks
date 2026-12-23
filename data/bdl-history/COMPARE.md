# Ball Don't Lie history vs data.bin

Generated 2026-12-23 20:07 UTC by `data/bdl-history/compare.py`. Test only: no game, page or nightly job reads this folder.

BDL = Ball Don't Lie. data.bin = the file 73-9 and the Dream Team read (BoxScoreLab commit `3786da4`). History = this repo's `history/` files.

## The short version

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

## Verdict per season

- **BDL can be the main source** (43): 1982-83 to 1983-84, 1985-86 to 2025-26
- **BDL with gaps filled from data.bin** (9): 1974-75 to 1981-82, 1984-85
- **Keep data.bin** (28): 1946-47 to 1973-74

Rule used: games, player rows, points, rebounds and assists must each reach 99.5% (main source) or 95% (gaps filled). A number counts as good when both sources agree or when data.bin is proven wrong. A blank in BDL counts against it. Rebounds are not judged before 1950-51, when the NBA did not record them. In the table, percentages are cut, not rounded up.

| Season | Games BDL has | Games % | Rows % | PTS % good | REB % good | AST % good | Verdict | What held it back |
|---|---|---|---|---|---|---|---|---|
| 1946-47 | 350/350 | 100.00 | 99.94 | 99.98 | - | 0.77 | Keep data.bin | AST 0.77% (99% blank) |
| 1947-48 | 212/212 | 100.00 | 99.92 | 99.55 | - | 5.15 | Keep data.bin | AST 5.15% (91% blank) |
| 1948-49 | 380/380 | 100.00 | 99.98 | 99.95 | - | 0.37 | Keep data.bin | AST 0.37% (99% blank) |
| 1949-50 | 591/591 | 100.00 | 100.00 | 99.96 | - | 5.17 | Keep data.bin | AST 5.17% (89% blank) |
| 1950-51 | 380/380 | 100.00 | 99.97 | 99.95 | 4.69 | 11.80 | Keep data.bin | REB 4.69% (94% blank); AST 11.80% (86% blank) |
| 1951-52 | 355/355 | 100.00 | 100.00 | 99.98 | 6.32 | 13.60 | Keep data.bin | REB 6.32% (92% blank); AST 13.60% (84% blank) |
| 1952-53 | 374/374 | 100.00 | 99.95 | 99.98 | 2.39 | 7.80 | Keep data.bin | REB 2.39% (97% blank); AST 7.80% (91% blank) |
| 1953-54 | 346/347 | 99.71 | 99.63 | 99.98 | 22.90 | 27.91 | Keep data.bin | REB 22.90% (74% blank); AST 27.91% (69% blank) |
| 1954-55 | 309/309 | 100.00 | 100.00 | 100.00 | 25.53 | 28.64 | Keep data.bin | REB 25.53% (74% blank); AST 28.64% (71% blank) |
| 1955-56 | 309/309 | 100.00 | 99.93 | 99.96 | 44.27 | 49.13 | Keep data.bin | REB 44.27% (56% blank); AST 49.13% (51% blank) |
| 1956-57 | 305/305 | 100.00 | 100.00 | 100.00 | 38.02 | 35.66 | Keep data.bin | REB 38.02% (62% blank); AST 35.66% (64% blank) |
| 1957-58 | 309/309 | 100.00 | 100.00 | 100.00 | 44.52 | 34.84 | Keep data.bin | REB 44.52% (55% blank); AST 34.84% (65% blank) |
| 1958-59 | 310/310 | 100.00 | 100.00 | 100.00 | 52.39 | 32.39 | Keep data.bin | REB 52.39% (48% blank); AST 32.39% (68% blank) |
| 1959-60 | 325/325 | 100.00 | 99.98 | 100.00 | 68.95 | 37.27 | Keep data.bin | REB 68.95% (31% blank); AST 37.27% (63% blank) |
| 1960-61 | 341/341 | 100.00 | 100.00 | 100.00 | 67.95 | 38.06 | Keep data.bin | REB 67.95% (31% blank); AST 38.06% (62% blank) |
| 1961-62 | 389/389 | 100.00 | 100.00 | 100.00 | 68.74 | 33.98 | Keep data.bin | REB 68.74% (31% blank); AST 33.98% (66% blank) |
| 1962-63 | 389/389 | 100.00 | 99.97 | 99.93 | 67.82 | 41.60 | Keep data.bin | REB 67.82% (32% blank); AST 41.60% (58% blank) |
| 1963-64 | 387/387 | 100.00 | 100.00 | 99.86 | 80.27 | 58.73 | Keep data.bin | REB 80.27% (20% blank); AST 58.73% (41% blank) |
| 1964-65 | 386/386 | 100.00 | 100.00 | 100.00 | 84.89 | 71.46 | Keep data.bin | REB 84.89% (15% blank); AST 71.46% (28% blank) |
| 1965-66 | 387/387 | 100.00 | 100.00 | 100.00 | 92.80 | 86.96 | Keep data.bin | REB 92.80% (7% blank); AST 86.96% (13% blank) |
| 1966-67 | 436/436 | 100.00 | 100.00 | 100.00 | 79.45 | 67.42 | Keep data.bin | REB 79.45% (20% blank); AST 67.42% (33% blank) |
| 1967-68 | 532/532 | 100.00 | 100.00 | 100.00 | 89.79 | 84.97 | Keep data.bin | REB 89.79% (10% blank); AST 84.97% (15% blank) |
| 1968-69 | 613/613 | 100.00 | 100.00 | 100.00 | 92.23 | 87.53 | Keep data.bin | REB 92.23% (8% blank); AST 87.53% (12% blank) |
| 1969-70 | 614/614 | 100.00 | 100.00 | 100.00 | 96.07 | 92.69 | Keep data.bin | REB 96.07% (4% blank); AST 92.69% (7% blank) |
| 1970-71 | 737/737 | 100.00 | 100.00 | 100.00 | 97.03 | 94.47 | Keep data.bin | REB 97.03% (3% blank); AST 94.47% (6% blank) |
| 1971-72 | 734/734 | 100.00 | 100.00 | 100.00 | 92.66 | 92.42 | Keep data.bin | REB 92.66% (7% blank); AST 92.42% (8% blank) |
| 1972-73 | 738/738 | 100.00 | 100.00 | 99.99 | 93.98 | 92.43 | Keep data.bin | REB 93.98% (6% blank); AST 92.43% (8% blank) |
| 1973-74 | 738/738 | 100.00 | 99.98 | 100.00 | 92.58 | 91.89 | Keep data.bin | REB 92.58% (7% blank); AST 91.89% (8% blank) |
| 1974-75 | 785/785 | 100.00 | 100.00 | 100.00 | 95.77 | 95.14 | BDL with gaps filled from data.bin | REB 95.77% (4% blank); AST 95.14% (5% blank) |
| 1975-76 | 788/788 | 100.00 | 100.00 | 99.98 | 98.81 | 98.72 | BDL with gaps filled from data.bin | REB 98.81% (1% blank); AST 98.72% (1% blank) |
| 1976-77 | 955/955 | 100.00 | 100.00 | 100.00 | 99.15 | 98.29 | BDL with gaps filled from data.bin | REB 99.15% (1% blank); AST 98.29% (2% blank) |
| 1977-78 | 953/953 | 100.00 | 100.00 | 100.00 | 99.71 | 98.44 | BDL with gaps filled from data.bin | AST 98.44% (2% blank) |
| 1978-79 | 955/955 | 100.00 | 99.98 | 99.98 | 98.82 | 98.23 | BDL with gaps filled from data.bin | REB 98.82% (1% blank); AST 98.23% (2% blank) |
| 1979-80 | 950/950 | 100.00 | 99.99 | 100.00 | 99.31 | 98.79 | BDL with gaps filled from data.bin | REB 99.31% (1% blank); AST 98.79% (1% blank) |
| 1980-81 | 996/996 | 100.00 | 99.99 | 100.00 | 99.63 | 98.62 | BDL with gaps filled from data.bin | AST 98.62% (1% blank) |
| 1981-82 | 990/990 | 100.00 | 100.00 | 100.00 | 99.10 | 99.02 | BDL with gaps filled from data.bin | REB 99.10% (1% blank); AST 99.02% (1% blank) |
| 1982-83 | 986/986 | 100.00 | 99.97 | 100.00 | 99.82 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 1983-84 | 1022/1022 | 100.00 | 99.99 | 100.00 | 99.96 | 99.96 | BDL can be the main source | all five checks at 99.5% or better |
| 1984-85 | 1011/1011 | 100.00 | 99.59 | 100.00 | 98.96 | 98.90 | BDL with gaps filled from data.bin | REB 98.96% (1% blank); AST 98.90% (1% blank) |
| 1985-86 | 1010/1011 | 99.90 | 99.76 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1986-87 | 1014/1014 | 100.00 | 99.93 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1987-88 | 1023/1023 | 100.00 | 99.98 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1988-89 | 1087/1087 | 100.00 | 99.96 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1989-90 | 1179/1179 | 100.00 | 99.99 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1990-91 | 1175/1175 | 100.00 | 99.97 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1991-92 | 1180/1180 | 100.00 | 99.87 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1992-93 | 1183/1183 | 100.00 | 99.80 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1993-94 | 1184/1184 | 100.00 | 99.93 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1994-95 | 1180/1180 | 100.00 | 99.99 | 100.00 | 100.00 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1995-96 | 1257/1257 | 100.00 | 99.99 | 100.00 | 99.79 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |
| 1996-97 | 1261/1261 | 100.00 | 99.99 | 99.99 | 99.92 | 99.98 | BDL can be the main source | all five checks at 99.5% or better |
| 1997-98 | 1260/1260 | 100.00 | 99.99 | 99.99 | 100.00 | 99.94 | BDL can be the main source | all five checks at 99.5% or better |
| 1998-99 | 791/791 | 100.00 | 100.00 | 99.98 | 99.99 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 1999-00 | 1264/1264 | 100.00 | 100.00 | 100.00 | 99.99 | 99.93 | BDL can be the main source | all five checks at 99.5% or better |
| 2000-01 | 1260/1260 | 100.00 | 99.99 | 100.00 | 100.00 | 99.92 | BDL can be the main source | all five checks at 99.5% or better |
| 2001-02 | 1260/1260 | 100.00 | 100.00 | 100.00 | 99.97 | 99.89 | BDL can be the main source | all five checks at 99.5% or better |
| 2002-03 | 1277/1277 | 100.00 | 99.99 | 100.00 | 100.00 | 99.93 | BDL can be the main source | all five checks at 99.5% or better |
| 2003-04 | 1271/1271 | 100.00 | 99.99 | 100.00 | 99.98 | 99.94 | BDL can be the main source | all five checks at 99.5% or better |
| 2004-05 | 1314/1314 | 100.00 | 99.98 | 100.00 | 100.00 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 2005-06 | 1319/1319 | 100.00 | 99.99 | 100.00 | 100.00 | 99.89 | BDL can be the main source | all five checks at 99.5% or better |
| 2006-07 | 1309/1309 | 100.00 | 99.99 | 100.00 | 100.00 | 99.94 | BDL can be the main source | all five checks at 99.5% or better |
| 2007-08 | 1316/1316 | 100.00 | 99.99 | 100.00 | 100.00 | 99.91 | BDL can be the main source | all five checks at 99.5% or better |
| 2008-09 | 1315/1315 | 100.00 | 99.99 | 100.00 | 100.00 | 99.94 | BDL can be the main source | all five checks at 99.5% or better |
| 2009-10 | 1312/1312 | 100.00 | 99.99 | 100.00 | 100.00 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 2010-11 | 1311/1311 | 100.00 | 100.00 | 100.00 | 99.99 | 99.95 | BDL can be the main source | all five checks at 99.5% or better |
| 2011-12 | 1074/1074 | 100.00 | 100.00 | 100.00 | 100.00 | 99.84 | BDL can be the main source | all five checks at 99.5% or better |
| 2012-13 | 1314/1314 | 100.00 | 100.00 | 100.00 | 100.00 | 99.92 | BDL can be the main source | all five checks at 99.5% or better |
| 2013-14 | 1319/1319 | 100.00 | 100.00 | 100.00 | 100.00 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 2014-15 | 1311/1311 | 100.00 | 100.00 | 100.00 | 100.00 | 99.92 | BDL can be the main source | all five checks at 99.5% or better |
| 2015-16 | 1316/1316 | 100.00 | 100.00 | 100.00 | 100.00 | 99.94 | BDL can be the main source | all five checks at 99.5% or better |
| 2016-17 | 1309/1309 | 100.00 | 100.00 | 100.00 | 100.00 | 99.93 | BDL can be the main source | all five checks at 99.5% or better |
| 2017-18 | 1312/1312 | 100.00 | 100.00 | 100.00 | 100.00 | 99.93 | BDL can be the main source | all five checks at 99.5% or better |
| 2018-19 | 1312/1312 | 100.00 | 99.99 | 100.00 | 99.97 | 99.90 | BDL can be the main source | all five checks at 99.5% or better |
| 2019-20 | 1142/1142 | 100.00 | 100.00 | 100.00 | 100.00 | 99.91 | BDL can be the main source | all five checks at 99.5% or better |
| 2020-21 | 1165/1165 | 100.00 | 100.00 | 100.00 | 99.99 | 99.83 | BDL can be the main source | all five checks at 99.5% or better |
| 2021-22 | 1317/1317 | 100.00 | 100.00 | 100.00 | 99.99 | 99.88 | BDL can be the main source | all five checks at 99.5% or better |
| 2022-23 | 1314/1314 | 100.00 | 100.00 | 100.00 | 99.99 | 99.86 | BDL can be the main source | all five checks at 99.5% or better |
| 2023-24 | 1312/1312 | 100.00 | 100.00 | 99.98 | 99.75 | 99.78 | BDL can be the main source | all five checks at 99.5% or better |
| 2024-25 | 1320/1320 | 100.00 | 100.00 | 100.00 | 99.98 | 99.98 | BDL can be the main source | all five checks at 99.5% or better |
| 2025-26 | 1322/1322 | 100.00 | 100.00 | 100.00 | 99.98 | 100.00 | BDL can be the main source | all five checks at 99.5% or better |

## a) Games

data.bin holds at least 73,140 games; BDL has a box score for 73,138 of them. 2 are missing (1 of those are listed by BDL with a score but no player lines). BDL has 9 regular-season or playoff games that data.bin lacks.

Not counted: 8 games (141 rows) that only data.bin has and where every player has 0 points: 1946-47 BAL-GSW; 1949-50 LAL-PHI x6; 1952-53 ATL-GSW. They are empty copies, not games BDL is missing.

data.bin has no dates or game ids, so its games are counted from how often a team's players met each opponent. Dates come from history or from BDL's own schedule. The full list is at the end.

## b) Player rows

1,480,121 of data.bin's 1,480,456 rows were found in BDL (99.97%). Only in data.bin: 335, of which 20 are appearances of a minute or less with no shot. Only in BDL: 2,522, of which 162 are in games data.bin does not have.

| Season | data.bin rows | Found in BDL | On both sides, of all rows | Only in data.bin | ...of a minute or less | Only in BDL | BDL team-games where player points add up to the score | Team-games with no score in BDL |
|---|---|---|---|---|---|---|---|---|
| 1946-47 | 6,828 | 6,824 | 99.31% | 4 | 0 | 43 | 88.9% | 366 |
| 1947-48 | 3,866 | 3,863 | 98.32% | 3 | 0 | 63 | 95.3% | 259 |
| 1948-49 | 7,496 | 7,495 | 99.72% | 1 | 0 | 20 | 79.4% | 614 |
| 1949-50 | 11,523 | 11,523 | 99.07% | 0 | 0 | 107 | 87.1% | 1046 |
| 1950-51 | 7,033 | 7,031 | 98.33% | 2 | 0 | 117 | 93.0% | 56 |
| 1951-52 | 6,528 | 6,528 | 99.95% | 0 | 0 | 3 | 97.2% | 8 |
| 1952-53 | 6,780 | 6,777 | 99.50% | 3 | 0 | 31 | 96.9% | 2 |
| 1953-54 | 6,367 | 6,344 | 99.15% | 23 | 0 | 31 | 99.5% | 1 |
| 1954-55 | 5,644 | 5,644 | 98.48% | 0 | 0 | 87 | 98.5% | 0 |
| 1955-56 | 5,983 | 5,979 | 99.20% | 4 | 0 | 44 | 97.8% | 10 |
| 1956-57 | 5,815 | 5,815 | 98.86% | 0 | 0 | 67 | 99.0% | 10 |
| 1957-58 | 5,878 | 5,878 | 99.77% | 0 | 0 | 13 | 99.6% | 0 |
| 1958-59 | 5,940 | 5,940 | 99.64% | 0 | 0 | 21 | 96.7% | 4 |
| 1959-60 | 6,179 | 6,178 | 99.82% | 1 | 0 | 10 | 97.9% | 5 |
| 1960-61 | 6,465 | 6,465 | 99.61% | 0 | 0 | 25 | 96.3% | 6 |
| 1961-62 | 7,235 | 7,235 | 98.98% | 0 | 0 | 74 | 98.4% | 9 |
| 1962-63 | 7,437 | 7,435 | 99.47% | 2 | 0 | 37 | 95.6% | 4 |
| 1963-64 | 7,330 | 7,330 | 99.64% | 0 | 0 | 26 | 95.6% | 0 |
| 1964-65 | 7,322 | 7,322 | 99.24% | 0 | 0 | 56 | 99.4% | 2 |
| 1965-66 | 7,279 | 7,279 | 99.23% | 0 | 0 | 56 | 99.4% | 0 |
| 1966-67 | 8,274 | 8,274 | 99.33% | 0 | 0 | 55 | 100.0% | 0 |
| 1967-68 | 10,085 | 10,085 | 99.43% | 0 | 0 | 57 | 99.5% | 0 |
| 1968-69 | 11,235 | 11,235 | 99.44% | 0 | 0 | 63 | 99.9% | 24 |
| 1969-70 | 11,614 | 11,614 | 99.66% | 0 | 0 | 39 | 99.6% | 14 |
| 1970-71 | 13,985 | 13,985 | 99.20% | 0 | 0 | 112 | 99.7% | 16 |
| 1971-72 | 13,873 | 13,873 | 99.20% | 0 | 0 | 111 | 99.7% | 12 |
| 1972-73 | 13,957 | 13,957 | 99.14% | 0 | 0 | 120 | 99.3% | 2 |
| 1973-74 | 14,041 | 14,039 | 98.87% | 2 | 0 | 158 | 94.2% | 6 |
| 1974-75 | 15,378 | 15,378 | 99.46% | 0 | 0 | 83 | 99.4% | 0 |
| 1975-76 | 15,733 | 15,733 | 99.76% | 0 | 0 | 37 | 99.1% | 0 |
| 1976-77 | 19,305 | 19,305 | 99.76% | 0 | 0 | 45 | 99.4% | 0 |
| 1977-78 | 18,697 | 18,697 | 99.73% | 0 | 0 | 50 | 98.7% | 96 |
| 1978-79 | 18,770 | 18,767 | 99.57% | 3 | 0 | 78 | 98.6% | 14 |
| 1979-80 | 18,555 | 18,554 | 99.25% | 1 | 0 | 138 | 95.6% | 24 |
| 1980-81 | 19,587 | 19,586 | 99.58% | 1 | 0 | 80 | 97.8% | 8 |
| 1981-82 | 20,201 | 20,201 | 99.74% | 0 | 0 | 51 | 98.3% | 0 |
| 1982-83 | 20,086 | 20,081 | 99.19% | 5 | 0 | 157 | 96.0% | 10 |
| 1983-84 | 21,099 | 21,097 | 99.70% | 2 | 0 | 60 | 99.2% | 0 |
| 1984-85 | 20,634 | 20,551 | 99.35% | 83 | 0 | 50 | 98.3% | 0 |
| 1985-86 | 20,760 | 20,712 | 99.73% | 48 | 3 | 7 | 99.4% | 0 |
| 1986-87 | 20,706 | 20,693 | 99.90% | 13 | 2 | 6 | 99.7% | 40 |
| 1987-88 | 20,808 | 20,804 | 99.97% | 4 | 1 | 1 | 99.9% | 2 |
| 1988-89 | 22,248 | 22,241 | 99.96% | 7 | 0 | 1 | 99.8% | 0 |
| 1989-90 | 23,892 | 23,891 | 99.99% | 1 | 1 | 0 | 99.9% | 10 |
| 1990-91 | 23,903 | 23,897 | 99.95% | 6 | 1 | 4 | 99.9% | 30 |
| 1991-92 | 23,848 | 23,817 | 99.86% | 31 | 3 | 1 | 99.1% | 20 |
| 1992-93 | 24,032 | 23,985 | 99.80% | 47 | 4 | 0 | 98.6% | 40 |
| 1993-94 | 24,066 | 24,050 | 99.92% | 16 | 0 | 1 | 99.4% | 24 |
| 1994-95 | 23,879 | 23,877 | 99.98% | 2 | 0 | 2 | 100.0% | 24 |
| 1995-96 | 25,272 | 25,271 | 99.99% | 1 | 0 | 0 | 100.0% | 0 |
| 1996-97 | 25,168 | 25,167 | 99.99% | 1 | 0 | 1 | 99.9% | 0 |
| 1997-98 | 25,426 | 25,425 | 99.99% | 1 | 0 | 0 | 99.9% | 0 |
| 1998-99 | 16,259 | 16,259 | 99.99% | 0 | 0 | 1 | 99.9% | 0 |
| 1999-00 | 25,773 | 25,773 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2000-01 | 25,367 | 25,365 | 99.99% | 2 | 1 | 0 | 100.0% | 0 |
| 2001-02 | 25,278 | 25,278 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2002-03 | 25,694 | 25,693 | 99.98% | 1 | 1 | 4 | 100.0% | 0 |
| 2003-04 | 25,546 | 25,544 | 99.98% | 2 | 0 | 1 | 100.0% | 0 |
| 2004-05 | 26,605 | 26,601 | 99.97% | 4 | 0 | 2 | 100.0% | 0 |
| 2005-06 | 26,626 | 26,625 | 99.98% | 1 | 0 | 4 | 100.0% | 0 |
| 2006-07 | 26,647 | 26,646 | 99.99% | 1 | 1 | 1 | 100.0% | 0 |
| 2007-08 | 26,651 | 26,649 | 99.99% | 2 | 1 | 0 | 100.0% | 0 |
| 2008-09 | 26,370 | 26,369 | 99.99% | 1 | 0 | 1 | 100.0% | 0 |
| 2009-10 | 26,487 | 26,486 | 99.99% | 1 | 1 | 0 | 100.0% | 0 |
| 2010-11 | 26,769 | 26,769 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2011-12 | 22,502 | 22,502 | 100.00% | 0 | 0 | 0 | 99.9% | 0 |
| 2012-13 | 27,538 | 27,538 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2013-14 | 27,524 | 27,524 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2014-15 | 27,633 | 27,633 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2015-16 | 27,978 | 27,978 | 100.00% | 0 | 0 | 0 | 99.9% | 0 |
| 2016-17 | 27,875 | 27,875 | 100.00% | 0 | 0 | 0 | 99.9% | 0 |
| 2017-18 | 27,835 | 27,835 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2018-19 | 27,862 | 27,860 | 99.99% | 2 | 0 | 0 | 99.8% | 0 |
| 2019-20 | 24,086 | 24,086 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2020-21 | 24,918 | 24,918 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2021-22 | 27,924 | 27,924 | 99.97% | 0 | 0 | 8 | 100.0% | 0 |
| 2022-23 | 27,622 | 27,622 | 99.99% | 0 | 0 | 1 | 100.0% | 0 |
| 2023-24 | 28,086 | 28,086 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2024-25 | 28,240 | 28,240 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |
| 2025-26 | 28,716 | 28,716 | 100.00% | 0 | 0 | 0 | 100.0% | 0 |

### Lines in BDL that should not be there

389 "ghost" lines in 385 team box scores: a player with points but no minutes, in a box score that has minutes for the others, and the team only adds up to its final score without him. 367 of them are not in data.bin. They can be found with BDL's own data, so they can be dropped automatically.

| Season | Ghost lines | Points in them |
|---|---|---|
| 1959-60 | 1 | 9 |
| 1960-61 | 3 | 25 |
| 1962-63 | 2 | 18 |
| 1964-65 | 3 | 26 |
| 1965-66 | 2 | 21 |
| 1967-68 | 4 | 77 |
| 1968-69 | 1 | 4 |
| 1969-70 | 1 | 15 |
| 1970-71 | 4 | 39 |
| 1971-72 | 2 | 24 |
| 1972-73 | 8 | 56 |
| 1973-74 | 49 | 599 |
| 1974-75 | 6 | 51 |
| 1975-76 | 14 | 155 |
| 1976-77 | 11 | 164 |
| 1977-78 | 22 | 235 |
| 1978-79 | 22 | 291 |
| 1979-80 | 78 | 670 |
| 1980-81 | 42 | 368 |
| 1981-82 | 27 | 242 |
| 1982-83 | 76 | 652 |
| 1983-84 | 11 | 100 |

### Games filed under different players

Three or more games that data.bin gives to one player and BDL to a team-mate. The ruling is whose points come closer to the official season totals of both players.

| Season | Team | data.bin says | BDL says | Games | Points off: data.bin | Points off: BDL | Ruling |
|---|---|---|---|---|---|---|---|
| 1984-85 | Chicago Bulls | Caldwell Jones | Charles Jones | 4 | 12 | 31 | BDL wrong |
| 1984-85 | Portland Trail Blazers | Mychal Thompson | Bernard Thompson | 9 | 0 | 402 | BDL wrong |
| 1984-85 | San Antonio Spurs | Ozell Jones | Edgar Jones | 22 | 0 | 244 | BDL wrong |
| 1985-86 | Washington Bullets | Freeman Williams | Gus Williams | 3 | 0 | 68 | BDL wrong |

## c) Values: % of paired rows where BDL and data.bin show the same number

Blanks in BDL count as not matching. Minutes match within one minute. "-" = not recorded by the NBA that season.

| Season | MIN | PTS | REB | AST | STL | BLK | TOV | PF | FGM | FGA | FTM | FTA | 3PM | 3PA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | - | 99.9% | - | 0.7% | - | - | - | 55.9% | 99.9% | 2.0% | 99.9% | 59.4% | - | - |
| 1947-48 | - | 95.3% | - | 4.2% | - | - | - | 33.9% | 95.3% | 1.5% | 100.0% | 68.7% | - | - |
| 1948-49 | - | 98.1% | - | 0.3% | - | - | - | 6.3% | 98.1% | 0.2% | 99.9% | 98.4% | - | - |
| 1949-50 | - | 99.9% | - | 2.4% | - | - | - | 15.9% | 99.8% | 1.6% | 99.8% | 96.7% | - | - |
| 1950-51 | - | 99.9% | 0.5% | 2.7% | - | - | - | 12.2% | 99.9% | 2.0% | 99.9% | 98.0% | - | - |
| 1951-52 | 0.8% | 99.9% | 0.8% | 3.3% | - | - | - | 88.1% | 99.9% | 3.7% | 99.9% | 74.8% | - | - |
| 1952-53 | 0.6% | 99.9% | 0.3% | 1.7% | - | - | - | 84.9% | 99.1% | 2.8% | 99.0% | 78.4% | - | - |
| 1953-54 | 2.3% | 99.9% | 3.5% | 6.9% | - | - | - | 84.7% | 99.2% | 4.6% | 99.2% | 74.3% | - | - |
| 1954-55 | 2.2% | 100.0% | 2.6% | 5.3% | - | - | - | 88.5% | 99.9% | 3.8% | 99.9% | 67.2% | - | - |
| 1955-56 | 3.1% | 99.9% | 5.5% | 10.4% | - | - | - | 89.1% | 99.4% | 7.4% | 99.4% | 88.4% | - | - |
| 1956-57 | 1.6% | 100.0% | 4.1% | 8.7% | - | - | - | 88.6% | 99.7% | 5.2% | 99.7% | 72.4% | - | - |
| 1957-58 | 2.6% | 99.9% | 4.8% | 8.2% | - | - | - | 88.3% | 99.9% | 5.3% | 99.9% | 70.0% | - | - |
| 1958-59 | 2.5% | 99.9% | 5.4% | 7.9% | - | - | - | 85.9% | 99.8% | 6.5% | 99.8% | 78.5% | - | - |
| 1959-60 | 1.6% | 99.9% | 7.2% | 8.5% | - | - | - | 82.8% | 99.4% | 6.1% | 99.5% | 88.1% | - | - |
| 1960-61 | 2.8% | 100.0% | 7.4% | 8.4% | - | - | - | 80.2% | 99.8% | 7.7% | 99.5% | 89.0% | - | - |
| 1961-62 | 3.1% | 99.9% | 7.9% | 8.0% | - | - | - | 56.5% | 99.0% | 8.9% | 99.1% | 75.1% | - | - |
| 1962-63 | 4.6% | 99.8% | 8.0% | 9.1% | - | - | - | 44.8% | 99.7% | 9.5% | 99.8% | 41.4% | - | - |
| 1963-64 | 5.5% | 99.7% | 9.6% | 13.3% | - | - | - | 31.0% | 99.7% | 9.9% | 99.8% | 99.7% | - | - |
| 1964-65 | 5.1% | 100.0% | 10.6% | 16.6% | - | - | - | 18.7% | 100.0% | 10.8% | 100.0% | 99.9% | - | - |
| 1965-66 | 6.9% | 100.0% | 11.4% | 21.1% | - | - | - | 25.1% | 100.0% | 14.2% | 100.0% | 99.9% | - | - |
| 1966-67 | 5.2% | 100.0% | 9.2% | 16.2% | - | - | - | 21.6% | 100.0% | 10.2% | 100.0% | 99.8% | - | - |
| 1967-68 | 7.8% | 100.0% | 11.4% | 19.4% | - | - | - | 24.9% | 100.0% | 12.3% | 100.0% | 100.0% | - | - |
| 1968-69 | 8.2% | 100.0% | 11.5% | 20.9% | - | - | - | 24.5% | 100.0% | 12.9% | 100.0% | 99.9% | - | - |
| 1969-70 | 9.8% | 99.9% | 13.3% | 21.5% | - | - | - | 24.6% | 99.9% | 14.2% | 99.9% | 99.7% | - | - |
| 1970-71 | 10.4% | 99.9% | 13.5% | 23.1% | - | - | - | 23.7% | 99.9% | 14.0% | 99.9% | 99.6% | - | - |
| 1971-72 | 10.1% | 99.9% | 13.0% | 21.8% | - | - | - | 23.2% | 99.9% | 14.0% | 99.9% | 99.7% | - | - |
| 1972-73 | 10.0% | 99.8% | 13.5% | 21.6% | - | - | - | 23.6% | 99.8% | 14.4% | 99.9% | 99.6% | - | - |
| 1973-74 | 9.1% | 99.9% | 14.0% | 21.5% | 9.6% | 14.2% | - | 23.0% | 99.9% | 15.5% | 99.9% | 99.6% | - | - |
| 1974-75 | 9.7% | 99.9% | 13.9% | 22.5% | 18.2% | 29.0% | - | 24.1% | 99.9% | 15.3% | 99.9% | 99.6% | - | - |
| 1975-76 | 11.4% | 99.9% | 14.6% | 24.1% | 23.9% | 35.0% | - | 25.1% | 99.9% | 15.7% | 99.9% | 99.7% | - | - |
| 1976-77 | 11.0% | 99.9% | 14.9% | 23.6% | 23.7% | 36.0% | - | 25.3% | 99.9% | 15.7% | 99.9% | 99.7% | - | - |
| 1977-78 | 11.0% | 99.9% | 14.4% | 21.3% | 24.9% | 38.4% | 12.2% | 26.1% | 99.9% | 14.7% | 99.9% | 99.6% | - | - |
| 1978-79 | 11.2% | 99.9% | 15.5% | 21.8% | 27.5% | 41.5% | 15.6% | 25.9% | 99.9% | 16.1% | 99.9% | 99.5% | - | - |
| 1979-80 | 11.2% | 99.9% | 15.3% | 21.5% | 25.8% | 42.9% | 16.3% | 25.6% | 99.9% | 15.0% | 99.9% | 99.7% | 99.9% | 71.7% |
| 1980-81 | 11.1% | 99.9% | 15.7% | 21.7% | 25.0% | 43.7% | 16.5% | 25.9% | 99.9% | 15.7% | 99.9% | 99.7% | 99.9% | 76.5% |
| 1981-82 | 13.6% | 99.9% | 32.6% | 35.9% | 21.9% | 43.6% | 15.7% | 37.7% | 99.9% | 35.5% | 99.9% | 99.5% | 99.9% | 74.8% |
| 1982-83 | 13.1% | 99.9% | 32.7% | 38.3% | 32.3% | 51.6% | 21.0% | 31.9% | 99.9% | 97.0% | 99.9% | 99.9% | 99.9% | 82.3% |
| 1983-84 | 13.0% | 99.8% | 31.5% | 37.5% | 39.8% | 56.5% | 26.1% | 31.9% | 99.9% | 99.5% | 99.9% | 99.8% | 100.0% | 85.3% |
| 1984-85 | 17.2% | 100.0% | 36.3% | 41.5% | 41.4% | 56.6% | 29.2% | 34.7% | 100.0% | 99.7% | 99.9% | 99.9% | 99.9% | 82.6% |
| 1985-86 | 99.9% | 100.0% | 100.0% | 82.8% | 72.3% | 76.2% | 80.5% | 88.6% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% |
| 1986-87 | 100.0% | 100.0% | 100.0% | 82.3% | 72.4% | 76.0% | 79.7% | 87.8% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1987-88 | 99.9% | 99.9% | 99.9% | 81.8% | 72.0% | 75.8% | 79.3% | 87.6% | 99.9% | 99.9% | 99.9% | 99.9% | 100.0% | 100.0% |
| 1988-89 | 99.9% | 100.0% | 100.0% | 82.0% | 73.3% | 75.1% | 80.4% | 87.7% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1989-90 | 99.9% | 100.0% | 100.0% | 81.7% | 73.1% | 76.2% | 79.1% | 86.8% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1990-91 | 99.9% | 100.0% | 99.9% | 81.7% | 72.8% | 75.3% | 78.7% | 87.2% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1991-92 | 99.9% | 100.0% | 100.0% | 81.9% | 72.9% | 75.4% | 78.9% | 86.6% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1992-93 | 100.0% | 100.0% | 100.0% | 81.8% | 73.0% | 75.7% | 79.2% | 87.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1993-94 | 100.0% | 99.9% | 100.0% | 82.2% | 73.1% | 75.7% | 79.2% | 86.5% | 100.0% | 100.0% | 99.9% | 99.9% | 100.0% | 100.0% |
| 1994-95 | 99.9% | 100.0% | 99.9% | 81.4% | 72.2% | 75.9% | 78.6% | 87.8% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1995-96 | 100.0% | 100.0% | 99.7% | 81.5% | 72.0% | 74.7% | 79.2% | 87.0% | 100.0% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% |
| 1996-97 | 99.7% | 99.9% | 99.8% | 80.6% | 72.9% | 75.7% | 78.2% | 86.0% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.9% |
| 1997-98 | 99.8% | 99.9% | 99.9% | 80.6% | 72.1% | 75.6% | 78.2% | 86.3% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.9% |
| 1998-99 | 99.9% | 99.9% | 99.9% | 80.1% | 72.5% | 75.7% | 78.1% | 85.9% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.9% |
| 1999-00 | 99.8% | 99.9% | 99.9% | 81.0% | 71.8% | 75.7% | 78.4% | 87.1% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.9% |
| 2000-01 | 99.8% | 99.9% | 99.9% | 80.7% | 72.1% | 75.3% | 78.0% | 86.5% | 99.9% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2001-02 | 99.9% | 100.0% | 99.9% | 81.0% | 72.3% | 75.4% | 77.4% | 85.2% | 100.0% | 99.9% | 99.9% | 99.9% | 99.9% | 99.9% |
| 2002-03 | 99.9% | 100.0% | 100.0% | 80.8% | 71.8% | 75.3% | 77.5% | 86.1% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2003-04 | 98.2% | 100.0% | 99.9% | 79.7% | 72.2% | 75.6% | 77.8% | 85.7% | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 99.9% |
| 2004-05 | 97.9% | 100.0% | 100.0% | 80.1% | 71.9% | 75.9% | 77.5% | 86.6% | 99.9% | 99.9% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2005-06 | 96.4% | 100.0% | 100.0% | 80.0% | 71.5% | 75.4% | 76.7% | 86.8% | 99.9% | 99.8% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2006-07 | 97.5% | 100.0% | 100.0% | 79.4% | 72.0% | 75.5% | 77.9% | 85.7% | 99.9% | 99.8% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2007-08 | 99.8% | 100.0% | 100.0% | 80.5% | 71.8% | 75.7% | 77.1% | 85.2% | 100.0% | 99.8% | 100.0% | 99.9% | 100.0% | 99.9% |
| 2008-09 | 99.8% | 100.0% | 100.0% | 80.2% | 72.0% | 75.2% | 77.5% | 85.5% | 99.9% | 99.8% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2009-10 | 99.7% | 100.0% | 99.9% | 80.7% | 72.2% | 75.1% | 77.3% | 85.4% | 100.0% | 99.8% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2010-11 | 99.8% | 100.0% | 99.9% | 79.8% | 71.8% | 75.1% | 76.7% | 84.7% | 100.0% | 99.8% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2011-12 | 99.8% | 100.0% | 100.0% | 79.4% | 72.0% | 74.7% | 77.1% | 83.4% | 100.0% | 99.7% | 100.0% | 99.9% | 100.0% | 99.8% |
| 2012-13 | 99.8% | 99.9% | 100.0% | 79.9% | 71.9% | 74.6% | 77.1% | 83.3% | 99.9% | 99.7% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2013-14 | 99.8% | 100.0% | 99.9% | 79.8% | 71.8% | 74.9% | 77.1% | 84.6% | 99.9% | 99.8% | 99.9% | 99.9% | 100.0% | 99.9% |
| 2014-15 | 99.9% | 100.0% | 100.0% | 80.4% | 71.2% | 75.3% | 76.2% | 83.9% | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 99.9% |
| 2015-16 | 99.9% | 100.0% | 99.9% | 80.2% | 72.0% | 74.4% | 76.7% | 83.8% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2016-17 | 99.9% | 100.0% | 99.9% | 80.8% | 71.8% | 74.2% | 76.5% | 83.1% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 99.9% |
| 2017-18 | 99.8% | 100.0% | 99.9% | 81.0% | 71.5% | 74.3% | 76.8% | 83.4% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2018-19 | 99.9% | 100.0% | 99.8% | 81.0% | 71.8% | 73.8% | 76.3% | 84.1% | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 99.9% |
| 2019-20 | 99.8% | 100.0% | 99.9% | 81.5% | 72.2% | 73.7% | 77.3% | 84.1% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.9% |
| 2020-21 | 99.8% | 99.9% | 99.9% | 81.1% | 71.3% | 74.4% | 76.1% | 82.5% | 99.9% | 99.9% | 100.0% | 99.9% | 99.9% | 99.9% |
| 2021-22 | 99.8% | 99.9% | 99.9% | 81.4% | 71.4% | 74.4% | 76.3% | 82.2% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.8% |
| 2022-23 | 99.8% | 99.9% | 99.9% | 81.6% | 71.3% | 74.3% | 76.6% | 83.0% | 99.9% | 99.8% | 99.9% | 99.9% | 99.9% | 99.8% |
| 2023-24 | 99.4% | 99.9% | 99.7% | 81.7% | 71.0% | 73.5% | 76.0% | 81.4% | 99.9% | 99.7% | 99.9% | 99.9% | 99.9% | 99.8% |
| 2024-25 | 100.0% | 100.0% | 99.9% | 99.9% | 99.9% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2025-26 | 99.9% | 100.0% | 99.9% | 100.0% | 100.0% | 99.9% | 99.9% | 99.9% | 100.0% | 99.9% | 100.0% | 100.0% | 100.0% | 100.0% |

### Blanks: % of paired rows where BDL has no number for a stat the NBA did record

| Season | MIN | PTS | REB | AST | STL | BLK | TOV | PF | FGM | FGA | FTM | FTA | 3PM | 3PA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | - | 0.0% | - | 98.8% | - | - | - | 32.2% | 0.0% | 90.9% | 0.0% | 28.6% | - | - |
| 1947-48 | - | 0.0% | - | 91.3% | - | - | - | 60.5% | 0.0% | 85.4% | 0.0% | 24.4% | - | - |
| 1948-49 | - | 0.0% | - | 98.5% | - | - | - | 91.5% | 0.0% | 97.8% | 0.0% | 0.0% | - | - |
| 1949-50 | - | 0.0% | - | 89.2% | - | - | - | 70.6% | 0.0% | 88.6% | 0.0% | 0.0% | - | - |
| 1950-51 | - | 0.0% | 94.4% | 86.0% | - | - | - | 60.4% | 0.0% | 83.2% | 0.0% | 0.3% | - | - |
| 1951-52 | 86.4% | 0.0% | 92.3% | 83.7% | - | - | - | 0.3% | 0.0% | 74.7% | 0.0% | 0.2% | - | - |
| 1952-53 | 88.6% | 0.0% | 96.6% | 90.9% | - | - | - | 2.5% | 0.0% | 80.5% | 0.0% | 0.2% | - | - |
| 1953-54 | 74.2% | 0.0% | 74.1% | 69.3% | - | - | - | 2.0% | 0.0% | 62.9% | 0.0% | 0.0% | - | - |
| 1954-55 | 73.1% | 0.0% | 74.4% | 71.3% | - | - | - | 0.0% | 0.0% | 66.0% | 0.0% | 0.3% | - | - |
| 1955-56 | 66.0% | 0.0% | 55.7% | 50.5% | - | - | - | 0.0% | 0.0% | 43.0% | 0.0% | 0.0% | - | - |
| 1956-57 | 76.9% | 0.0% | 61.9% | 64.2% | - | - | - | 0.0% | 0.0% | 56.9% | 0.0% | 0.0% | - | - |
| 1957-58 | 75.2% | 0.0% | 55.4% | 65.1% | - | - | - | 0.9% | 0.0% | 52.7% | 0.0% | 0.0% | - | - |
| 1958-59 | 71.9% | 0.0% | 47.5% | 67.5% | - | - | - | 1.2% | 0.0% | 45.6% | 0.0% | 0.0% | - | - |
| 1959-60 | 67.9% | 0.0% | 30.8% | 62.5% | - | - | - | 3.8% | 0.0% | 45.4% | 0.0% | 0.0% | - | - |
| 1960-61 | 52.6% | 0.0% | 31.4% | 61.7% | - | - | - | 4.8% | 0.0% | 36.0% | 0.3% | 0.4% | - | - |
| 1961-62 | 54.1% | 0.0% | 30.8% | 65.8% | - | - | - | 5.4% | 0.0% | 31.7% | 0.0% | 0.0% | - | - |
| 1962-63 | 49.3% | 0.0% | 32.1% | 58.3% | - | - | - | 0.1% | 0.0% | 30.9% | 0.0% | 0.0% | - | - |
| 1963-64 | 45.0% | 0.0% | 19.6% | 41.2% | - | - | - | 2.0% | 0.0% | 20.8% | 0.0% | 0.0% | - | - |
| 1964-65 | 41.4% | 0.0% | 15.0% | 28.4% | - | - | - | 16.8% | 0.0% | 15.8% | 0.0% | 0.0% | - | - |
| 1965-66 | 21.4% | 0.0% | 7.0% | 12.9% | - | - | - | 7.6% | 0.0% | 7.5% | 0.0% | 0.0% | - | - |
| 1966-67 | 37.8% | 0.0% | 20.4% | 32.5% | - | - | - | 21.0% | 0.0% | 21.3% | 0.0% | 0.0% | - | - |
| 1967-68 | 23.8% | 0.0% | 10.0% | 14.9% | - | - | - | 4.4% | 0.0% | 10.5% | 0.0% | 0.0% | - | - |
| 1968-69 | 19.5% | 0.0% | 7.7% | 12.4% | - | - | - | 5.1% | 0.0% | 8.7% | 0.0% | 0.0% | - | - |
| 1969-70 | 13.5% | 0.0% | 3.9% | 7.2% | - | - | - | 0.9% | 0.0% | 4.3% | 0.0% | 0.0% | - | - |
| 1970-71 | 5.4% | 0.0% | 2.9% | 5.5% | - | - | - | 6.9% | 0.0% | 3.4% | 0.0% | 0.0% | - | - |
| 1971-72 | 9.5% | 0.0% | 7.3% | 7.5% | - | - | - | 10.3% | 0.0% | 7.7% | 0.0% | 0.0% | - | - |
| 1972-73 | 8.8% | 0.0% | 5.9% | 7.5% | - | - | - | 9.9% | 0.0% | 6.2% | 0.0% | 0.0% | - | - |
| 1973-74 | 12.6% | 0.0% | 7.4% | 8.1% | 74.4% | 73.7% | - | 10.9% | 0.0% | 7.9% | 0.0% | 0.0% | - | - |
| 1974-75 | 11.8% | 0.0% | 4.2% | 4.8% | 51.4% | 49.2% | - | 5.7% | 0.0% | 4.6% | 0.0% | 0.0% | - | - |
| 1975-76 | 4.6% | 0.0% | 1.1% | 1.2% | 38.0% | 36.2% | - | 2.9% | 0.0% | 2.1% | 0.0% | 0.0% | - | - |
| 1976-77 | 1.8% | 0.0% | 0.8% | 1.7% | 36.2% | 33.6% | - | 1.9% | 0.0% | 1.5% | 0.0% | 0.0% | - | - |
| 1977-78 | 1.5% | 0.0% | 0.2% | 1.5% | 31.1% | 27.9% | 47.2% | 1.4% | 0.0% | 1.1% | 0.0% | 0.0% | - | - |
| 1978-79 | 1.2% | 0.0% | 1.1% | 1.7% | 24.8% | 21.2% | 34.7% | 1.4% | 0.0% | 1.4% | 0.0% | 0.0% | - | - |
| 1979-80 | 0.6% | 0.0% | 0.6% | 1.2% | 28.5% | 18.2% | 34.2% | 1.5% | 0.0% | 1.4% | 0.0% | 0.0% | 0.0% | 13.5% |
| 1980-81 | 0.4% | 0.0% | 0.3% | 1.3% | 31.4% | 16.5% | 32.7% | 0.4% | 0.0% | 0.5% | 0.0% | 0.0% | 0.0% | 11.6% |
| 1981-82 | 0.8% | 0.0% | 0.8% | 0.9% | 44.9% | 24.2% | 42.5% | 0.9% | 0.0% | 0.9% | 0.0% | 0.0% | 0.0% | 14.9% |
| 1982-83 | 0.0% | 0.0% | 0.1% | 0.0% | 16.2% | 7.7% | 17.8% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 5.0% |
| 1983-84 | 0.0% | 0.0% | 0.0% | 0.0% | 0.1% | 0.0% | 0.2% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 1984-85 | 0.0% | 0.0% | 1.0% | 1.0% | 1.3% | 1.1% | 1.3% | 1.1% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 1.2% |
| 1995-96 | 0.0% | 0.0% | 0.1% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

### Seasons where BDL shows 0 instead of a blank

| Stat | Case | Seasons | Zeros | Non-zero numbers | Rows in those seasons |
|---|---|---|---|---|---|
| MIN | not recorded by the NBA | 1946-47 to 1950-51 | 37,083 | 1 | 37,084 |
| MIN | recorded, but missing from that box score | 1951-52 to 1982-83 | 78,950 | 0 | 361,513 |
| REB | recorded, but missing from that box score | 1950-51 to 1954-55, 1957-58 to 1961-62, 1971-72 to 1973-74 | 247 | 0 | 105,889 |
| AST | recorded, but missing from that box score | 1946-47 to 1954-55, 1956-57 to 1965-66, 1967-68 to 1974-75, 1979-80, 1981-82 | 615 | 0 | 271,827 |
| STL | not recorded by the NBA | 1970-71 | 1 | 0 | 14,090 |
| STL | recorded, but missing from that box score | 1973-74 to 1982-83, 2003-04 | 690 | 0 | 205,885 |
| BLK | recorded, but missing from that box score | 1973-74 to 1982-83, 2003-04 | 2,292 | 0 | 205,885 |
| TOV | not recorded by the NBA | 1963-64, 1970-71, 1973-74 | 3 | 0 | 35,590 |
| TOV | recorded, but missing from that box score | 1977-78 to 1982-83 | 123 | 0 | 115,886 |
| PF | recorded, but missing from that box score | 1946-47 to 1950-51, 1952-53, 1960-61 to 1961-62, 1965-66, 1969-70 to 1970-71, 1973-74 to 1975-76 | 337 | 0 | 135,241 |
| FGA | recorded, but missing from that box score | 1946-47 to 1949-50, 1952-53 to 1954-55, 1971-72 | 79 | 0 | 62,343 |
| FTM | recorded, but missing from that box score | 1960-61, 1995-96, 2023-24 | 39 | 0 | 59,822 |
| FTA | recorded, but missing from that box score | 1946-47 to 1947-48, 1954-55, 1960-61, 2023-24 | 43 | 0 | 50,882 |
| OREB | not recorded by the NBA | 1962-63 | 1 | 0 | 7,463 |
| OREB | recorded, but missing from that box score | 1973-74 to 1983-84, 2001-02, 2017-18, 2019-20, 2022-23 to 2023-24 | 10,665 | 0 | 334,345 |
| DREB | not recorded by the NBA | 1962-63 | 1 | 0 | 7,463 |
| DREB | recorded, but missing from that box score | 1973-74 to 1983-84 | 10,172 | 0 | 201,438 |

## d) When they differ, who is right?

Checked in this order: (1) our history file for the same player and date, and for points, which version adds up to the final score; (2) if neither settles it, the official season total. A team's box score whose stat adds up to 0 in history is treated as "not in that box score", not as evidence. History and BDL may share an origin (both follow NBA.com), so where they agree against data.bin that is strong but not fully independent evidence.

| Stat | Rows compared | Different | BDL wrong | data.bin wrong | Can't be settled | Blank in BDL |
|---|---|---|---|---|---|---|
| MIN | 1,443,385 | 290,253 | 1,028 | 286,315 | 2,910 | 78,950 |
| PTS | 1,480,121 | 566 | 15 | 503 | 48 | 0 |
| REB | 1,450,416 | 283,884 | 86 | 283,213 | 585 | 62,048 |
| AST | 1,480,121 | 432,274 | 50 | 430,081 | 2,143 | 104,968 |
| STL | 1,262,213 | 370,393 | 93 | 369,926 | 374 | 65,979 |
| BLK | 1,262,213 | 320,255 | 73 | 319,869 | 313 | 52,696 |
| TOV | 1,197,758 | 305,347 | 3 | 227,879 | 77,465 | 40,647 |
| PF | 1,480,121 | 387,855 | 13 | 224,895 | 162,947 | 38,447 |
| FGM | 1,480,121 | 846 | 24 | 239 | 583 | 0 |
| FGA | 1,480,121 | 246,054 | 39 | 243,080 | 2,935 | 85,889 |
| FTM | 1,480,121 | 476 | 22 | 184 | 270 | 39 |
| FTA | 1,480,121 | 22,003 | 15 | 19,111 | 2,877 | 3,019 |
| 3PM | 1,160,294 | 53 | 0 | 50 | 3 | 1 |
| 3PA | 1,160,294 | 16,458 | 40 | 5,972 | 10,446 | 9,087 |

| Ruling | Evidence | Cases |
|---|---|---|
| data.bin wrong | history | 1,944,670 |
| data.bin wrong | season total | 466,310 |
| Can't be settled | nothing to check with | 263,813 |
| BDL wrong | history | 1,388 |
| data.bin wrong | data.bin has the whole team on 0 points | 202 |
| BDL wrong | season total | 109 |
| data.bin wrong | score | 98 |
| Can't be settled | history has a third number | 63 |
| data.bin wrong | history + score | 37 |
| Can't be settled | history and score disagree | 23 |
| BDL wrong | history + score | 2 |
| BDL wrong | score | 2 |

### Points, rebounds and assists by season

| Season | PTS BDL wrong | PTS data.bin wrong | PTS open | REB BDL wrong | REB data.bin wrong | REB open | AST BDL wrong | AST data.bin wrong | AST open |
|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | 1 | 1 | 0 | - | - | - | 0 | 0 | 25 |
| 1947-48 | 0 | 161 | 17 | - | - | - | 0 | 35 | 135 |
| 1948-49 | 0 | 135 | 3 | - | - | - | 0 | 1 | 83 |
| 1949-50 | 0 | 6 | 4 | - | - | - | 0 | 311 | 637 |
| 1950-51 | 1 | 0 | 2 | 0 | 291 | 59 | 0 | 640 | 154 |
| 1951-52 | 1 | 0 | 0 | 0 | 358 | 86 | 0 | 672 | 172 |
| 1952-53 | 0 | 3 | 1 | 0 | 139 | 66 | 0 | 408 | 87 |
| 1953-54 | 0 | 2 | 1 | 0 | 1229 | 185 | 0 | 1329 | 172 |
| 1954-55 | 0 | 0 | 0 | 0 | 1291 | 0 | 0 | 1315 | 0 |
| 1955-56 | 0 | 2 | 2 | 0 | 2316 | 0 | 5 | 2312 | 11 |
| 1956-57 | 0 | 0 | 0 | 0 | 1970 | 3 | 0 | 1566 | 2 |
| 1957-58 | 0 | 1 | 0 | 0 | 2331 | 1 | 0 | 1566 | 0 |
| 1958-59 | 0 | 3 | 0 | 0 | 2789 | 3 | 0 | 1453 | 1 |
| 1959-60 | 0 | 2 | 0 | 0 | 3815 | 15 | 0 | 1774 | 9 |
| 1960-61 | 0 | 0 | 0 | 0 | 3911 | 38 | 0 | 1913 | 13 |
| 1961-62 | 0 | 6 | 0 | 0 | 4399 | 28 | 0 | 1877 | 10 |
| 1962-63 | 0 | 6 | 5 | 0 | 4447 | 2 | 0 | 2415 | 0 |
| 1963-64 | 0 | 5 | 10 | 0 | 5174 | 3 | 0 | 3326 | 1 |
| 1964-65 | 0 | 0 | 0 | 0 | 5436 | 4 | 0 | 4011 | 3 |
| 1965-66 | 0 | 0 | 0 | 0 | 5923 | 8 | 0 | 4787 | 6 |
| 1966-67 | 0 | 0 | 0 | 0 | 5811 | 12 | 0 | 4237 | 3 |
| 1967-68 | 0 | 0 | 0 | 0 | 7906 | 15 | 0 | 6608 | 6 |
| 1968-69 | 0 | 0 | 0 | 0 | 9065 | 6 | 0 | 7483 | 4 |
| 1969-70 | 0 | 9 | 0 | 0 | 9610 | 3 | 0 | 8261 | 1 |
| 1970-71 | 0 | 4 | 0 | 0 | 11679 | 0 | 0 | 9975 | 0 |
| 1971-72 | 0 | 8 | 0 | 0 | 11042 | 3 | 0 | 9789 | 3 |
| 1972-73 | 0 | 17 | 1 | 0 | 11230 | 6 | 0 | 9885 | 8 |
| 1973-74 | 0 | 4 | 0 | 0 | 11028 | 1 | 0 | 9870 | 0 |
| 1974-75 | 0 | 2 | 0 | 0 | 12590 | 0 | 0 | 11163 | 0 |
| 1975-76 | 0 | 9 | 2 | 0 | 13241 | 2 | 0 | 11739 | 0 |
| 1976-77 | 0 | 6 | 0 | 0 | 16260 | 0 | 0 | 14407 | 0 |
| 1977-78 | 0 | 6 | 0 | 0 | 15946 | 3 | 0 | 14406 | 1 |
| 1978-79 | 2 | 8 | 0 | 1 | 15619 | 1 | 1 | 14334 | 0 |
| 1979-80 | 0 | 9 | 0 | 0 | 15585 | 0 | 0 | 14339 | 0 |
| 1980-81 | 0 | 15 | 0 | 0 | 16421 | 1 | 0 | 15056 | 0 |
| 1981-82 | 0 | 6 | 0 | 0 | 13423 | 1 | 0 | 12742 | 0 |
| 1982-83 | 0 | 7 | 0 | 0 | 13460 | 0 | 0 | 12356 | 0 |
| 1983-84 | 0 | 23 | 0 | 0 | 14442 | 0 | 0 | 13163 | 0 |
| 1984-85 | 0 | 0 | 0 | 0 | 12877 | 0 | 0 | 11777 | 0 |
| 1985-86 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3549 | 0 |
| 1986-87 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3660 | 0 |
| 1987-88 | 0 | 2 | 0 | 0 | 10 | 0 | 0 | 3783 | 0 |
| 1988-89 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3984 | 0 |
| 1989-90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4359 | 0 |
| 1990-91 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 4358 | 0 |
| 1991-92 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4307 | 0 |
| 1992-93 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4353 | 0 |
| 1993-94 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 4276 | 0 |
| 1994-95 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 4440 | 0 |
| 1995-96 | 0 | 0 | 0 | 0 | 2 | 22 | 0 | 4661 | 0 |
| 1996-97 | 2 | 4 | 0 | 0 | 10 | 0 | 0 | 4878 | 4 |
| 1997-98 | 2 | 10 | 0 | 0 | 8 | 0 | 0 | 4904 | 14 |
| 1998-99 | 2 | 2 | 0 | 1 | 3 | 0 | 0 | 3207 | 16 |
| 1999-00 | 0 | 4 | 0 | 2 | 21 | 0 | 3 | 4880 | 13 |
| 2000-01 | 0 | 8 | 0 | 0 | 13 | 0 | 0 | 4867 | 18 |
| 2001-02 | 0 | 0 | 0 | 2 | 10 | 0 | 4 | 4756 | 22 |
| 2002-03 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4910 | 17 |
| 2003-04 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5166 | 13 |
| 2004-05 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5263 | 25 |
| 2005-06 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5294 | 27 |
| 2006-07 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5471 | 15 |
| 2007-08 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5149 | 22 |
| 2008-09 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5204 | 15 |
| 2009-10 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 5077 | 26 |
| 2010-11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5369 | 13 |
| 2011-12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4598 | 35 |
| 2012-13 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 5503 | 20 |
| 2013-14 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 5517 | 26 |
| 2014-15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5379 | 20 |
| 2015-16 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 5510 | 15 |
| 2016-17 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 5324 | 19 |
| 2017-18 | 0 | 0 | 0 | 0 | 12 | 0 | 0 | 5249 | 17 |
| 2018-19 | 0 | 0 | 0 | 7 | 25 | 0 | 3 | 5245 | 23 |
| 2019-20 | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 4412 | 21 |
| 2020-21 | 0 | 1 | 0 | 0 | 4 | 2 | 1 | 4651 | 41 |
| 2021-22 | 0 | 1 | 0 | 0 | 2 | 1 | 6 | 5157 | 25 |
| 2022-23 | 0 | 1 | 0 | 0 | 2 | 1 | 1 | 5044 | 36 |
| 2023-24 | 4 | 1 | 0 | 68 | 0 | 1 | 26 | 5066 | 35 |
| 2024-25 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 3 |
| 2025-26 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |

### What data.bin's own numbers are made of

% of rows where data.bin agrees with history, only where history has the stat for that box score. The last three columns: when history AND BDL both say 0, how often data.bin shows a number above 0.

| Season | MIN | PTS | REB | AST | STL | BLK | 3PM | FGA | FTA | true 0 AST shown as more | true 0 STL | true 0 BLK |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | - | 99.7% | - | - | - | - | - | - | - | - | - | - |
| 1947-48 | - | 100.0% | - | - | - | - | - | - | 92.1% | - | - | - |
| 1948-49 | - | 100.0% | - | - | - | - | - | - | 100.0% | - | - | - |
| 1949-50 | - | 99.7% | - | 21.0% | - | - | - | 15.4% | 97.6% | 63% | - | - |
| 1950-51 | - | 99.9% | 20.9% | 18.1% | - | - | - | 14.2% | 97.3% | 39% | - | - |
| 1951-52 | 6.3% | 100.0% | 14.6% | 18.9% | - | - | - | 16.3% | 76.1% | 41% | - | - |
| 1952-53 | 5.9% | 99.9% | 13.3% | 17.5% | - | - | - | 15.8% | 79.6% | 21% | - | - |
| 1953-54 | 9.5% | 99.9% | 13.5% | 22.1% | - | - | - | 13.4% | 76.8% | 57% | - | - |
| 1954-55 | 8.5% | 100.0% | 10.7% | 17.1% | - | - | - | 12.0% | 67.3% | 40% | - | - |
| 1955-56 | 9.2% | 99.5% | 10.9% | 21.1% | - | - | - | 13.1% | 88.1% | 61% | - | - |
| 1956-57 | 7.1% | 100.0% | 8.9% | 23.6% | - | - | - | 12.0% | 72.3% | 42% | - | - |
| 1957-58 | 10.8% | 99.9% | 9.5% | 21.9% | - | - | - | 11.2% | 69.9% | 29% | - | - |
| 1958-59 | 9.0% | 99.9% | 9.8% | 22.8% | - | - | - | 11.9% | 78.5% | 24% | - | - |
| 1959-60 | 5.2% | 99.9% | 9.4% | 22.0% | - | - | - | 11.2% | 88.1% | 33% | - | - |
| 1960-61 | 6.1% | 100.0% | 9.6% | 21.4% | - | - | - | 11.6% | 89.3% | 24% | - | - |
| 1961-62 | 6.8% | 99.9% | 10.2% | 21.5% | - | - | - | 12.2% | 74.9% | 20% | - | - |
| 1962-63 | 9.2% | 99.8% | 10.4% | 20.5% | - | - | - | 13.6% | 41.3% | 32% | - | - |
| 1963-64 | 10.0% | 99.7% | 11.2% | 22.2% | - | - | - | 12.6% | 99.7% | 40% | - | - |
| 1964-65 | 8.8% | 100.0% | 11.8% | 23.0% | - | - | - | 12.7% | 99.9% | 48% | - | - |
| 1965-66 | 8.9% | 100.0% | 11.9% | 24.1% | - | - | - | 15.1% | 99.9% | 61% | - | - |
| 1966-67 | 8.5% | 100.0% | 10.8% | 23.8% | - | - | - | 12.6% | 99.8% | 37% | - | - |
| 1967-68 | 10.3% | 100.0% | 12.4% | 22.7% | - | - | - | 13.5% | 100.0% | 61% | - | - |
| 1968-69 | 10.2% | 100.0% | 12.0% | 23.8% | - | - | - | 14.0% | 99.9% | 58% | - | - |
| 1969-70 | 11.3% | 99.9% | 13.6% | 23.1% | - | - | - | 14.8% | 99.7% | 59% | - | - |
| 1970-71 | 11.0% | 99.9% | 13.7% | 24.3% | - | - | - | 14.4% | 99.6% | 62% | - | - |
| 1971-72 | 11.2% | 99.9% | 13.7% | 23.5% | - | - | - | 15.1% | 99.7% | 61% | - | - |
| 1972-73 | 11.0% | 99.8% | 14.2% | 23.2% | - | - | - | 15.3% | 99.6% | 64% | - | - |
| 1973-74 | 10.5% | 99.9% | 14.9% | 23.2% | 35.5% | 56.2% | - | 16.8% | 99.6% | 61% | 24% | 18% |
| 1974-75 | 11.0% | 99.9% | 14.3% | 23.4% | 37.3% | 58.1% | - | 16.0% | 99.6% | 64% | 42% | 27% |
| 1975-76 | 11.9% | 99.9% | 14.8% | 24.3% | 38.5% | 55.5% | - | 16.1% | 99.7% | 68% | 42% | 30% |
| 1976-77 | 11.2% | 99.9% | 15.0% | 24.0% | 37.0% | 54.8% | - | 16.0% | 99.7% | 68% | 40% | 28% |
| 1977-78 | 11.1% | 99.9% | 14.4% | 21.6% | 35.8% | 53.5% | - | 14.8% | 99.6% | 71% | 45% | 31% |
| 1978-79 | 11.4% | 99.9% | 15.7% | 22.2% | 36.5% | 53.4% | - | 16.4% | 99.5% | 68% | 43% | 31% |
| 1979-80 | 11.3% | 99.9% | 15.3% | 21.6% | 35.7% | 52.6% | 99.9% | 15.2% | 99.7% | 71% | 38% | 32% |
| 1980-81 | 11.2% | 99.9% | 15.8% | 21.9% | 35.9% | 52.6% | 99.9% | 15.7% | 99.7% | 69% | 35% | 33% |
| 1981-82 | 13.7% | 99.9% | 32.7% | 36.1% | 39.1% | 57.7% | 99.9% | 35.7% | 99.5% | 70% | 25% | 30% |
| 1982-83 | 13.1% | 99.9% | 32.8% | 38.3% | 38.3% | 56.1% | 99.9% | 97.0% | 99.9% | 70% | 42% | 33% |
| 1983-84 | 13.0% | 99.8% | 31.5% | 37.5% | 39.9% | 56.6% | 100.0% | 99.5% | 99.8% | 69% | 54% | 34% |
| 1984-85 | 17.2% | 100.0% | 36.3% | 41.7% | 42.0% | 57.1% | 99.9% | 99.7% | 99.9% | 63% | 53% | 34% |
| 1985-86 | 99.9% | 100.0% | 100.0% | 82.8% | 72.3% | 76.2% | 100.0% | 99.9% | 100.0% | 65% | 55% | 33% |
| 1986-87 | 100.0% | 100.0% | 100.0% | 82.3% | 72.4% | 76.0% | 100.0% | 99.9% | 100.0% | 65% | 54% | 35% |
| 1987-88 | 99.9% | 99.9% | 99.9% | 81.8% | 72.0% | 75.8% | 100.0% | 99.9% | 99.9% | 66% | 54% | 35% |
| 1988-89 | 99.9% | 100.0% | 100.0% | 82.0% | 73.3% | 75.1% | 100.0% | 100.0% | 100.0% | 62% | 53% | 35% |
| 1989-90 | 99.9% | 100.0% | 100.0% | 81.7% | 73.1% | 76.2% | 100.0% | 100.0% | 100.0% | 63% | 53% | 33% |
| 1990-91 | 99.9% | 100.0% | 99.9% | 81.7% | 72.8% | 75.3% | 100.0% | 99.9% | 100.0% | 61% | 53% | 35% |
| 1991-92 | 99.9% | 100.0% | 100.0% | 81.9% | 72.9% | 75.4% | 100.0% | 100.0% | 100.0% | 65% | 54% | 36% |
| 1992-93 | 100.0% | 100.0% | 100.0% | 81.8% | 73.0% | 75.7% | 100.0% | 100.0% | 100.0% | 66% | 53% | 35% |
| 1993-94 | 100.0% | 99.9% | 100.0% | 82.2% | 73.1% | 75.7% | 100.0% | 100.0% | 99.9% | 63% | 54% | 35% |
| 1994-95 | 99.9% | 100.0% | 99.9% | 81.4% | 72.2% | 75.9% | 100.0% | 99.9% | 100.0% | 63% | 54% | 34% |
| 1995-96 | 100.0% | 100.0% | 99.7% | 81.5% | 72.0% | 74.7% | 100.0% | 100.0% | 100.0% | 60% | 54% | 36% |
| 1996-97 | 99.8% | 99.9% | 99.9% | 80.9% | 73.0% | 75.7% | 99.9% | 99.8% | 99.9% | 61% | 53% | 34% |
| 1997-98 | 99.8% | 99.9% | 99.9% | 80.9% | 72.2% | 75.6% | 99.9% | 99.8% | 99.9% | 64% | 56% | 35% |
| 1998-99 | 99.9% | 99.9% | 99.9% | 80.4% | 72.6% | 75.7% | 99.9% | 99.8% | 99.9% | 59% | 53% | 34% |
| 1999-00 | 99.8% | 99.9% | 99.9% | 81.2% | 71.8% | 75.8% | 99.9% | 99.8% | 99.9% | 63% | 54% | 35% |
| 2000-01 | 99.8% | 99.9% | 99.9% | 81.0% | 72.2% | 75.3% | 100.0% | 99.9% | 99.9% | 61% | 53% | 36% |
| 2001-02 | 99.9% | 99.9% | 99.9% | 81.4% | 72.4% | 75.4% | 99.9% | 99.9% | 99.9% | 62% | 53% | 36% |
| 2002-03 | 99.9% | 99.9% | 100.0% | 81.1% | 71.8% | 75.3% | 100.0% | 99.9% | 99.9% | 63% | 54% | 35% |
| 2003-04 | 97.1% | 100.0% | 100.0% | 79.9% | 72.3% | 75.7% | 100.0% | 99.9% | 99.9% | 65% | 54% | 35% |
| 2004-05 | 96.8% | 99.9% | 99.9% | 80.4% | 72.0% | 75.9% | 100.0% | 99.9% | 99.9% | 62% | 52% | 34% |
| 2005-06 | 99.9% | 99.9% | 99.9% | 80.3% | 71.6% | 75.4% | 100.0% | 99.8% | 99.9% | 59% | 51% | 34% |
| 2006-07 | 99.8% | 100.0% | 99.9% | 79.8% | 72.1% | 75.4% | 100.0% | 99.8% | 99.9% | 61% | 51% | 34% |
| 2007-08 | 99.9% | 100.0% | 100.0% | 80.8% | 71.9% | 75.7% | 100.0% | 99.9% | 99.9% | 61% | 51% | 34% |
| 2008-09 | 99.8% | 100.0% | 100.0% | 80.4% | 72.0% | 75.2% | 100.0% | 99.8% | 99.9% | 61% | 52% | 35% |
| 2009-10 | 99.8% | 100.0% | 99.9% | 81.0% | 72.3% | 75.0% | 100.0% | 99.8% | 100.0% | 61% | 51% | 36% |
| 2010-11 | 99.9% | 100.0% | 100.0% | 80.1% | 71.8% | 75.1% | 100.0% | 99.8% | 100.0% | 63% | 52% | 36% |
| 2011-12 | 99.9% | 100.0% | 100.0% | 79.7% | 72.1% | 74.7% | 100.0% | 99.7% | 99.9% | 61% | 53% | 37% |
| 2012-13 | 99.8% | 99.9% | 100.0% | 80.2% | 72.0% | 74.6% | 100.0% | 99.8% | 99.9% | 62% | 53% | 37% |
| 2013-14 | 99.9% | 100.0% | 99.9% | 80.2% | 71.8% | 74.9% | 100.0% | 99.8% | 99.9% | 64% | 52% | 35% |
| 2014-15 | 99.9% | 100.0% | 100.0% | 80.7% | 71.2% | 75.3% | 100.0% | 99.9% | 99.9% | 65% | 54% | 35% |
| 2015-16 | 99.9% | 100.0% | 99.9% | 80.4% | 72.1% | 74.4% | 100.0% | 99.9% | 100.0% | 65% | 52% | 36% |
| 2016-17 | 99.9% | 100.0% | 99.9% | 81.1% | 71.8% | 74.2% | 100.0% | 99.9% | 100.0% | 65% | 52% | 37% |
| 2017-18 | 99.9% | 100.0% | 99.9% | 81.3% | 71.6% | 74.3% | 100.0% | 99.9% | 100.0% | 67% | 53% | 37% |
| 2018-19 | 99.9% | 100.0% | 99.9% | 81.3% | 71.8% | 73.9% | 100.0% | 99.9% | 99.9% | 71% | 52% | 38% |
| 2019-20 | 99.9% | 100.0% | 99.9% | 81.9% | 72.2% | 73.8% | 99.9% | 99.8% | 99.9% | 69% | 52% | 38% |
| 2020-21 | 99.7% | 99.7% | 99.8% | 81.3% | 71.2% | 74.2% | 99.8% | 99.7% | 99.8% | 67% | 53% | 37% |
| 2021-22 | 99.7% | 99.7% | 99.7% | 81.5% | 71.4% | 74.3% | 99.8% | 99.6% | 99.7% | 67% | 53% | 37% |
| 2022-23 | 99.7% | 99.9% | 99.9% | 81.9% | 71.4% | 74.3% | 99.9% | 99.8% | 99.9% | 69% | 52% | 37% |
| 2023-24 | 99.9% | 100.0% | 99.9% | 82.2% | 71.3% | 73.7% | 99.9% | 99.8% | 99.9% | 70% | 52% | 38% |
| 2024-25 | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 100.0% | 99.9% | 0% | 0% | 0% |
| 2025-26 | 99.9% | 99.9% | 99.9% | 100.0% | 100.0% | 99.9% | 100.0% | 99.9% | 100.0% | 0% | 0% | 0% |

## e) Players

- BDL players with at least one regular-season or playoff appearance: 5,108. Matched to an NBA.com id: **5,107 (99.98%)**, covering 99.99% of appearances.
- data.bin players: 5,102. Paired with a BDL player: **5,101 (99.98%)**; paired in every team-season: 5,087.

| How the NBA.com id was matched | Players |
|---|---|
| same games in history (name) | 4,872 |
| only NBA id with this name, not seen elsewhere | 203 |
| same games in history (similar name + his games) | 29 |
| by hand | 3 |
| not matched | 1 |

No NBA.com id (1): left blank, not guessed.

Moses Malone (SAS 1982-83)

### One data.bin name, more than one BDL player

| data.bin name | Who is in it | Checked by hand |
|---|---|---|
| Brandon Williams (1975) | BDL 1145, NBA id 1585: 1997-98 to 2002-03 (18 games); BDL 24489167, NBA id 1630314: 2024-25 to 2025-26 (101 games) | **Two people.** data.bin puts the current guard's 2024-25 and 2025-26 games under the 1997-2003 player |
| Ed O'Bannon | BDL 962, NBA id 77741: 1995-96 (64 games); BDL 1023, NBA id 709: 1996-97 (64 games) | One person. NBA.com (and BDL) gave him two ids |
| John Coker | BDL 1003, NBA id 78655: 1995-96 (5 games); BDL 1183, NBA id 715: 1998-99 to 2000-01 (20 games) | One person. NBA.com (and BDL) gave him two ids |
| Loy Vaught | BDL 1032, NBA id 919: 1996-97 to 2000-01 (231 games); BDL 2911, NBA id 78412: 1990-91 to 1995-96 (474 games) | One person. NBA.com (and BDL) gave him two ids |
| Robert Werdann | BDL 766, NBA id 78493: 1992-93 to 1995-96 (41 games); BDL 1068, NBA id 438: 1996-97 (6 games) | One person. NBA.com (and BDL) gave him two ids |

### One player split over two data.bin names

| BDL player | data.bin names |
|---|---|
| Brandon Williams | Brandon Williams (1975), Brandon Williams |

Also mixed up in data.bin: four of Matt Guokas Sr.'s 1947 Finals games are under his son, Matt Guokas (rookie season 1966-67). BDL has them under the father.

### Fathers, sons and namesakes (56 shared names)

Every group was read by hand: career spans, teams and NBA.com ids. "Checked" is that reading, not a computed result.

| Name | People | Checked |
|---|---|---|
| Bill Smith | BDL 46399699: 1961-62 to 1961-62, NYK, 10 g, NBA id 78209, data.bin "Bill Smith"; BDL 46406458: 1971-72 to 1972-73, POR, 31 g, NBA id 78207, data.bin "William Smith" | Two people, no family link assumed: careers do not overlap, kept apart |
| Bob Duffy | BDL 46389690: 1946-47 to 1946-47, BOS/CHS, 16 g, NBA id 76609, data.bin "Bob Duffy (1922)"; BDL 46400211: 1962-63 to 1964-65, ATL/DET/NYK, 98 g, NBA id 76610, data.bin "Bob Duffy (1940)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Bobby Jones | BDL 2277: 1976-77 to 1985-86, DEN/PHI, 898 g, NBA id 77193, data.bin "Bobby Jones"; BDL 1711: 2006-07 to 2007-08, DEN/HOU/MEM/MIA/PHI/SAS, 88 g, NBA id 200784, data.bin "Bobby Jones (1984)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Brandon Williams | BDL 1145: 1997-98 to 2002-03, ATL/GSW/SAS, 17 g, NBA id 1585, data.bin "Brandon Williams (1975)"; BDL 24489167: 2021-22 to 2025-26, DAL/POR, 142 g, NBA id 1630314, data.bin "Brandon Williams (1975), Brandon Williams" | Two people, kept apart in BDL. data.bin mixes them up |
| Cedric Henderson | BDL 2761: 1986-87 to 1986-87, ATL/MIL, 10 g, NBA id 76990, data.bin "Cedric Henderson (1965)"; BDL 1110: 1997-98 to 2001-02, CLE/GSW, 264 g, NBA id 1538, data.bin "Cedric Henderson (1975)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Charles Jones | BDL 592: 1983-84 to 1997-98, CHI/DET/HOU/PHI/WAS, 774 g, NBA id 279, data.bin "Charles Jones (1957)"; BDL 2698: 1984-85 to 1988-89, PHX/POR/WAS, 203 g, NBA id 77178, data.bin "Charles Jones (1962)" | Two people active at the same time: different teams or games, kept apart (a third, Charles R. Jones of 1998-2000, has his own id) |
| Charles Smith | BDL 2906: 1988-89 to 1996-97, LAC/NYK/SAS, 630 g, NBA id 293, data.bin "Charles Smith (1965)"; BDL 3080: 1989-90 to 1995-96, BOS/MIN, 76 g, NBA id 78179, data.bin "Charles Smith (1967)"; BDL 1128: 1997-98 to 2005-06, DEN/LAC/MIA/POR/SAS, 145 g, NBA id 1520, data.bin "Charles Smith (1975)" | Three people, kept apart |
| Charlie Davis | BDL 46405956: 1971-72 to 1973-74, CLE/POR, 144 g, NBA id 76519, data.bin "Charlie Davis"; BDL 2576: 1981-82 to 1989-90, CHI/MIL/SAS/WAS, 463 g, NBA id 76518, data.bin "Charles Davis" | Two people, no family link assumed: careers do not overlap, kept apart |
| Chris Johnson | BDL 1916: 2010-11 to 2012-13, BOS/MIN/NOP/POR, 74 g, NBA id 202419, data.bin "Chris Johnson"; BDL 2024: 2012-13 to 2015-16, BOS/MEM/MIL/PHI/UTA, 147 g, NBA id 203187, data.bin "Christapher Johnson" | Two people active at the same time: different teams or games, kept apart |
| Chris Smith | BDL 739: 1992-93 to 1994-95, MIN, 224 g, NBA id 1814, data.bin "Chris Smith (1970)"; BDL 2063: 2013-14 to 2013-14, NYK, 2 g, NBA id 203147, data.bin "Chris Smith (1987)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Chris Wright | BDL 1950: 2011-12 to 2013-14, GSW/MIL, 32 g, NBA id 202874, data.bin "Chris Wright (1988)"; BDL 2028: 2012-13 to 2012-13, DAL, 3 g, NBA id 203203, data.bin "Chris Wright (1989)" | Two people active at the same time: different teams or games, kept apart |
| David Johnson | BDL 46391350: 1949-50 to 1952-53, AND/DET, 214 g, NBA id 77139, data.bin "Ralph Johnson"; BDL 17896020: 2021-22 to 2021-22, TOR, 1 g, NBA id 1630525, data.bin "David Johnson" | Two people: the older one is Ralph Johnson, whom BDL calls David Johnson |
| Dee Brown | BDL 2850: 1990-91 to 2001-02, BOS/ORL/TOR, 639 g, NBA id 244, data.bin "Dee Brown (1968)"; BDL 1709: 2006-07 to 2008-09, PHX/UTA/WAS, 74 g, NBA id 200793, data.bin "Dee Brown (1984)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Duane Washington | BDL 790: 1987-88 to 1992-93, BKN/LAC, 19 g, NBA id 78464, data.bin "Duane Washington"; BDL 17896089: 2021-22 to 2022-23, IND/PHX, 79 g, NBA id 1630613, data.bin "Duane Washington Jr" | Two people, no family link assumed: careers do not overlap, kept apart |
| Ed Obannon | BDL 962: 1995-96 to 1995-96, BKN, 64 g, NBA id 77741, data.bin "Ed O'Bannon"; BDL 1023: 1996-97 to 1996-97, BKN/DAL, 64 g, NBA id 709, data.bin "Ed O'Bannon" | ONE person with two ids at NBA.com and BDL: join them when counting careers |
| Eddie Johnson | BDL 2288: 1977-78 to 1986-87, ATL/CLE/OKC, 711 g, NBA id 77144, data.bin "Fast Eddie Johnson"; BDL 2872: 1981-82 to 1998-99, CHA/HOU/IND/OKC/PHX/SAC, 1286 g, NBA id 698, data.bin "Eddie Johnson" | Two people active at the same time: different teams or games, kept apart |
| Gary Payton | BDL 2968: 1990-91 to 2006-07, BOS/LAL/MIA/MIL/OKC, 1489 g, NBA id 56, data.bin "Gary Payton"; BDL 2189: 2016-17 to 2025-26, GSW/LAL/MIL/POR/WAS, 377 g, NBA id 1627780, data.bin "Gary Payton II" | Father and son: two people, kept apart |
| Gary Trent | BDL 950: 1995-96 to 2003-04, DAL/MIN/POR/TOR, 533 g, NBA id 718, data.bin "Gary Trent"; BDL 3089: 2018-19 to 2025-26, MIL/POR/TOR, 498 g, NBA id 1629018, data.bin "Gary Trent Jr" | Father and son: two people, kept apart |
| George Johnson | BDL 46405399: 1970-71 to 1973-74, HOU/WAS, 80 g, NBA id 77147, data.bin "George E. Johnson"; BDL 2342: 1972-73 to 1985-86, ATL/BKN/GSW/LAC/OKC/SAS, 946 g, NBA id 77149, data.bin "George Johnson (1948)"; BDL 2455: 1978-79 to 1985-86, DEN/IND/MIL/PHI/WAS, 472 g, NBA id 77148, data.bin "George Johnson (1956)" | Three people, kept apart |
| George King | BDL 46393473: 1951-52 to 1957-58, PHI/SAC, 451 g, NBA id 77268, data.bin "George King (1928)"; BDL 256: 2018-19 to 2021-22, DAL/PHX, 5 g, NBA id 1628994, data.bin "George King" | Two people, no family link assumed: careers do not overlap, kept apart |
| Gerald Henderson | BDL 3078: 1979-80 to 1991-92, BOS/DET/HOU/MIL/NYK/OKC/PHI, 959 g, NBA id 76993, data.bin "Gerald Henderson Sr"; BDL 1845: 2009-10 to 2016-17, CHA/PHI/POR, 550 g, NBA id 201945, data.bin "Gerald Henderson" | Father and son: two people, kept apart |
| Glen Rice | BDL 508: 1989-90 to 2003-04, CHA/HOU/LAC/LAL/MIA/NYK, 1055 g, NBA id 779, data.bin "Glen Rice"; BDL 2038: 2013-14 to 2014-15, WAS, 15 g, NBA id 203318, data.bin "Glen Rice Jr" | Father and son: two people, kept apart |
| Glenn Robinson | BDL 907: 1994-95 to 2004-05, ATL/MIL/PHI/SAS, 727 g, NBA id 299, data.bin "Glenn Robinson"; BDL 395: 2014-15 to 2020-21, DET/GSW/IND/MIN/PHI/SAC, 316 g, NBA id 203922, data.bin "Glenn Robinson III" | Father and son: two people, kept apart |
| Greg Smith | BDL 46404355: 1968-69 to 1975-76, HOU/MIL/POR, 621 g, NBA id 78190, data.bin "Greg Smith (1947)"; BDL 1964: 2011-12 to 2015-16, DAL/HOU/MIN, 155 g, NBA id 202962, data.bin "Greg Smith (1991)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Jabari Smith | BDL 1329: 2000-01 to 2004-05, BKN/PHI/SAC, 114 g, NBA id 2074, data.bin "Jabari Smith Sr"; BDL 38017684: 2022-23 to 2025-26, HOU, 302 g, NBA id 1631095, data.bin "Jabari Smith" | Father and son: two people, kept apart |
| Jack Turner | BDL 46395062: 1954-55 to 1954-55, NYK, 67 g, NBA id 78380, data.bin "Jack Turner (1930)"; BDL 46399203: 1961-62 to 1961-62, WAS, 40 g, NBA id 78382, data.bin "Jack Turner (1939)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Jaren Jackson | BDL 716: 1989-90 to 2001-02, BKN/GSW/HOU/LAC/ORL/PHI/POR/SAS/WAS, 469 g, NBA id 1114, data.bin "Jaren Jackson"; BDL 231: 2018-19 to 2025-26, MEM/UTA, 486 g, NBA id 1628991, data.bin "Jaren Jackson Jr" | Father and son: two people, kept apart |
| Jim Paxson | BDL 46396102: 1956-57 to 1957-58, LAL/SAC, 146 g, NBA id 77818, data.bin "Jim Paxson Sr"; BDL 2307: 1979-80 to 1989-90, BOS/POR, 837 g, NBA id 77819, data.bin "Jim Paxson" | Father and son: two people, kept apart |
| John Coker | BDL 1003: 1995-96 to 1995-96, PHX, 5 g, NBA id 78655, data.bin "John Coker"; BDL 1183: 1998-99 to 2000-01, GSW/WAS, 20 g, NBA id 715, data.bin "John Coker" | ONE person with two ids at NBA.com and BDL: join them when counting careers |
| John Lucas | BDL 2369: 1976-77 to 1989-90, GSW/HOU/MIL/OKC/SAS/WAS, 973 g, NBA id 77419, data.bin "John Lucas"; BDL 1656: 2005-06 to 2016-17, CHI/DET/HOU/MIN/TOR/UTA, 244 g, NBA id 101249, data.bin "John Lucas III" | Father and son: two people, kept apart |
| Johnny Davis | BDL 2336: 1976-77 to 1985-86, ATL/CLE/IND/LAL/POR/UTA, 810 g, NBA id 76526, data.bin "Johnny Davis (1955)"; BDL 38017687: 2022-23 to 2024-25, WAS, 112 g, NBA id 1631098, data.bin "Johnny Davis" | Two people, no family link assumed: careers do not overlap, kept apart |
| Ken Johnson | BDL 2730: 1985-86 to 1985-86, POR, 66 g, NBA id 77154, data.bin "Ken Johnson (1962)"; BDL 1454: 2002-03 to 2002-03, MIA, 16 g, NBA id 2256, data.bin "Ken Johnson (1978)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Kenyon Martin | BDL 1281: 2000-01 to 2014-15, BKN/DEN/LAC/MIL/NYK, 869 g, NBA id 2030, data.bin "Kenyon Martin"; BDL 3547294: 2020-21 to 2024-25, HOU/LAC/PHI/UTA, 309 g, NBA id 1630231, data.bin "KJ Martin" | Father and son: two people, kept apart (the son is KJ Martin) |
| Kevin Porter | BDL 2273: 1972-73 to 1982-83, BKN/DET/WAS, 703 g, NBA id 77876, data.bin "Kevin Porter (1950)"; BDL 666849: 2019-20 to 2025-26, CLE/HOU/LAC/MIL, 314 g, NBA id 1629645, data.bin "Kevin Porter" | Two people, no family link assumed: careers do not overlap, kept apart |
| Kurt Rambis | BDL 631: 1981-82 to 1994-95, CHA/LAL/PHX/SAC, 1018 g, NBA id 77905, data.bin "Kurt Rambis"; BDL 3028: 1990-91 to 1990-91, PHX, 1 g, NBA id 1272, data.bin "-" | ONE person with two ids at NBA.com and BDL: join them when counting careers (one Suns game, 13 November 1990, sits under the second id) |
| Larry Drew | BDL 2993: 1980-81 to 1990-91, DET/LAC/LAL/SAC, 744 g, NBA id 76599, data.bin "Larry Drew"; BDL 2115: 2014-15 to 2017-18, NOP/PHI, 22 g, NBA id 203580, data.bin "Larry Drew II" | Father and son: two people, kept apart |
| Larry Johnson | BDL 46411085: 1977-78 to 1977-78, LAC, 4 g, NBA id 77156, data.bin "Larry Johnson (1954)"; BDL 671: 1991-92 to 2000-01, CHA/NYK, 773 g, NBA id 913, data.bin "Larry Johnson (1969)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Larry Nance | BDL 510: 1981-82 to 1993-94, CLE/PHX, 988 g, NBA id 77685, data.bin "Larry Nance"; BDL 340: 2015-16 to 2025-26, ATL/CLE/LAL/NOP/POR, 617 g, NBA id 1626204, data.bin "Larry Nance Jr" | Father and son: two people, kept apart |
| Loy Vaught | BDL 2911: 1990-91 to 1995-96, LAC, 474 g, NBA id 78412, data.bin "Loy Vaught"; BDL 1032: 1996-97 to 2000-01, DAL/DET/LAC/WAS, 229 g, NBA id 919, data.bin "Loy Vaught" | ONE person with two ids at NBA.com and BDL: join them when counting careers |
| Marcus Williams | BDL 1701: 2006-07 to 2009-10, BKN/GSW/MEM, 214 g, NBA id 200766, data.bin "Marcus D. Williams"; BDL 1785: 2007-08 to 2008-09, LAC/SAS, 12 g, NBA id 201173, data.bin "Marcus E. Williams" | Two people active at the same time: different teams or games, kept apart |
| Mark Davis | BDL 2807: 1988-89 to 1988-89, MIL/PHX, 33 g, NBA id 76528, data.bin "Mark Davis (1963)"; BDL 972: 1995-96 to 1999-00, GSW/MIA/MIN/PHI, 230 g, NBA id 707, data.bin "Mark Davis (1973)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Mark Jones | BDL 2676: 1983-84 to 1983-84, BKN, 6 g, NBA id 90000, data.bin "Mark Jones (1961)"; BDL 1591: 2004-05 to 2004-05, ORL, 10 g, NBA id 2891, data.bin "Mark Jones (1975)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Matt Guokas | BDL 46389608: 1946-47 to 1946-47, GSW, 53 g, NBA id 76909, data.bin "Matt Guokas, Sr."; BDL 46403270: 1966-67 to 1975-76, CHI/HOU/LAC/PHI/SAC, 794 g, NBA id 76908, data.bin "Matt Guokas" | Father and son: two people, kept apart. data.bin mixes up four games |
| Michael Smith | BDL 494: 1989-90 to 1994-95, BOS/LAC, 147 g, NBA id 78197, data.bin "Michael Smith (1965)"; BDL 894: 1994-95 to 2000-01, MEM/SAC/WAS, 453 g, NBA id 63, data.bin "Michael Smith (1972)" | Two people active at the same time: different teams or games, kept apart |
| Mike Dunleavy | BDL 2264: 1976-77 to 1989-90, HOU/MIL/PHI/SAS, 505 g, NBA id 76616, data.bin "Mike Dunleavy Sr"; BDL 1429: 2002-03 to 2016-17, ATL/CHI/CLE/GSW/IND/MIL, 1017 g, NBA id 2399, data.bin "Mike Dunleavy" | Father and son: two people, kept apart |
| Mike James | BDL 1394: 2001-02 to 2013-14, BOS/CHI/DAL/DET/HOU/MIA/MIL/MIN/NOP/TOR/WAS, 626 g, NBA id 2229, data.bin "Mike James (1975)"; BDL 2196: 2017-18 to 2020-21, BKN/NOP/PHX, 58 g, NBA id 1628455, data.bin "Mike James (1990)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Moses Malone | BDL 593: 1976-77 to 1994-95, ATL/HOU/LAC/MIL/PHI/SAS/WAS, 1423 g, NBA id 77449, data.bin "Moses Malone"; BDL 2655: 1982-83 to 1982-83, SAS, 1 g, NBA id ?, data.bin "-" | BDL error: the second entry is one line in a Spurs box score (15 May 1983) while Malone played for the 76ers that day. Left without an NBA id |
| Patrick Ewing | BDL 2964: 1985-86 to 2001-02, NYK/OKC/ORL, 1321 g, NBA id 121, data.bin "Patrick Ewing"; BDL 1920: 2010-11 to 2010-11, NOP, 9 g, NBA id 201607, data.bin "Pat Ewing" | Father and son: two people, kept apart |
| Reggie Williams | BDL 2983: 1987-88 to 1996-97, BKN/CLE/DEN/IND/LAC/SAS, 623 g, NBA id 199, data.bin "Reggie Williams (1964)"; BDL 1870: 2009-10 to 2016-17, CHA/GSW/NOP/OKC/SAS, 204 g, NBA id 202130, data.bin "Reggie Williams (1986)" | Two people, no family link assumed: careers do not overlap, kept apart |
| Robert Werdann | BDL 766: 1992-93 to 1995-96, BKN/DEN, 41 g, NBA id 78493, data.bin "Robert Werdann"; BDL 1068: 1996-97 to 1996-97, BKN, 6 g, NBA id 438, data.bin "Robert Werdann" | ONE person with two ids at NBA.com and BDL: join them when counting careers |
| Ron Harper | BDL 3070: 1986-87 to 2000-01, CHI/CLE/LAC/LAL, 1121 g, NBA id 166, data.bin "Ron Harper"; BDL 38017717: 2022-23 to 2025-26, BOS/DET/TOR, 46 g, NBA id 1631199, data.bin "Ron Harper Jr" | Father and son: two people, kept apart |
| Steven Smith | BDL 675: 1991-92 to 2004-05, ATL/CHA/MIA/NOP/POR/SAS, 1030 g, NBA id 120, data.bin "Steve Smith"; BDL 1720: 2006-07 to 2006-07, PHI, 8 g, NBA id 200848, data.bin "Steven Smith" | Two people: Steve Smith and Steven Smith, kept apart |
| Tim Hardaway | BDL 576: 1989-90 to 2002-03, DAL/DEN/GSW/IND/MIA, 923 g, NBA id 896, data.bin "Tim Hardaway"; BDL 191: 2013-14 to 2025-26, ATL/DAL/DEN/DET/NYK, 947 g, NBA id 203501, data.bin "Tim Hardaway Jr" | Father and son: two people, kept apart |
| Tony Mitchell | BDL 2040: 2013-14 to 2013-14, DET, 19 g, NBA id 203502, data.bin "Tony Mitchell (1992)"; BDL 2068: 2013-14 to 2013-14, MIL, 3 g, NBA id 203183, data.bin "Tony Mitchell (1989)" | Two people active at the same time: different teams or games, kept apart |
| Walker Russell | BDL 2638: 1982-83 to 1987-88, ATL/DET/IND, 162 g, NBA id 78048, data.bin "Walker Russell Sr"; BDL 1967: 2011-12 to 2011-12, DET, 28 g, NBA id 201041, data.bin "Walker Russell" | Father and son: two people, kept apart |
| Willie Jones | BDL 46398677: 1960-61 to 1964-65, DET, 288 g, NBA id 77202, data.bin "Willie Jones"; BDL 2647: 1982-83 to 1983-84, LAC, 13 g, NBA id 77203, data.bin "Hutch Jones" | Two people: the second is Hutch Jones, kept apart |

<details><summary>Spelled differently in BDL and data.bin (273)</summary>

| BDL | data.bin | Matched by |
|---|---|---|
| J.J. Barea | Jose Juan Barea | similar name + his games |
| Maurice Harkless | Moe Harkless | similar name + his games |
| Juancho Hernangomez | Juan Hernangomez | similar name + his games |
| Wes Iwundu | Wesley Iwundu | similar name + his games |
| Timothe Luwawu-Cabarrot | Timothe Luwawu | similar name + his games |
| Patty Mills | Patrick Mills | similar name + his games |
| Naz Mitrou-Long | Naz Long | similar name + his games |
| Svi Mykhailiuk | Sviatoslav Mykhailiuk | similar name + his games |
| Nene Hilario | Nenê | similar name + his games |
| Dennis Schroder | Dennis Schroeder | similar name + his games |
| Ish Smith | Ishmael Smith | similar name + his games |
| Ray Spalding | Raymond Spalding | similar name + his games |
| Lou Williams | Louis Williams | similar name + his games |
| Dan Schayes | Danny Schayes | similar name + his games |
| Lafayette Lever | Fat Lever | similar name + his games |
| Steven Smith | Steve Smith | similar name + his games |
| Stephen Thompson | Stevie Thompson | similar name + his games |
| Ronnie Grandison | Ron Grandison | similar name + his games |
| Stephen Bardo | Steve Bardo | similar name + his games |
| Cliff T. Robinson | Cliff Robinson | similar name + his games |
| Clar. Weatherspoon | Clarence Weatherspoon | similar name + his games |
| Jojo English | Jo Jo English | similar name + his games |
| Sergei Bazarevich | Serguei Bazarevitch | his games only |
| Log Vander Velden | Logan Vander Velden | similar name + his games |
| Richard Manning | Rich Manning | similar name + his games |
| Ike Austin | Isaac Austin | similar name + his games |
| Aleksandar Djordjevic | Sasa Djordjevic | similar name + his games |
| Horacio Llamas | Horacio Llamas Grey | similar name + his games |
| Peja Stojakovic | Predrag Stojakovic | similar name + his games |
| Cory Carr | Corry Carr | similar name + his games |
| Charles R. Jones | Charles Jones (1975) | similar name + his games |
| Rasho Nesterovic | Radoslav Nesterovic | similar name + his games |
| Hedo Turkoglu | Hidayet Turkoglu | similar name + his games |
| Jake Tsakalidis | Iakovos Tsakalidis | similar name + his games |
| Slava Medvedenko | Stanislav Medvedenko | similar name + his games |
| Wang Zhi-zhi | Wang Zhizhi | similar name + his games |
| Will Solomon | Willie Solomon | similar name + his games |
| Norman Richardson | Norm Richardson | similar name + his games |
| Ike Fontaine | Isaac Fontaine | similar name + his games |
| Flip Murray | Ronald Murray | similar name + his games |
| Sasha Pavlovic | Aleksandar Pavlovic | similar name + his games |
| Mo Williams | Maurice Williams | similar name + his games |
| Michael Sweetney | Mike Sweetney | similar name + his games |
| DJ Mbenga | Didier Ilunga-Mbenga | similar name + his games |
| Ibrahim Kutluay | Ibo Kutluay | similar name + his games |
| Ha Ha | Ha Seung-Jin | similar name + his games |
| Sergei Monia | Sergey Monya | his games only |
| Mouhamed Sene | Saer Sene | similar name + his games |
| Marcus Williams | Marcus D. Williams | similar name + his games |
| Lou Amundson | Louis Amundson | similar name + his games |
| Marcus Williams | Marcus E. Williams | similar name + his games |
| Sun Sun | Sun Yue | similar name + his games |
| Byron Mullens | BJ Mullens | similar name + his games |
| Patrick Ewing | Pat Ewing | similar name + his games |
| Viacheslav Kravtsov | Vyacheslav Kravtsov | similar name + his games |
| Chris Johnson | Christapher Johnson | similar name + his games |
| Joe Young | Joseph Young | similar name + his games |
| Edy Tavares | Walter Tavares | similar name + his games |
| Vincent Hunter | Vince Hunter | similar name + his games |
| World Free | World B. Free | similar name + his games |
| Nate Archibald | Tiny Archibald | similar name + his games |
| Eddie Johnson | Fast Eddie Johnson | similar name + his games |
| Don Williams | Duck Williams | similar name + his games |
| Roylee Hamilton | Roy Hamilton | similar name + his games |
| Garfield Heard | Gar Heard | similar name + his games |
| Jojo White | Jo Jo White | similar name + his games |
| Thomas Wilson | Bubba Wilson | similar name + his games |
| Del Beshore | Delmer Beshore | similar name + his games |
| Sammy Smith | Sam Smith | similar name + his games |
| Joey Hassett | Joe Hassett | similar name + his games |
| Ollie Mack | Oliver Mack | similar name + his games |
| Billyray Bates | Billy Ray Bates | similar name + his games |
| Lynbert Johnson | Cheese Johnson | similar name + his games |
| Charles Whitney | Hawkeye Whitney | similar name + his games |
| Jamesearl Ray | James Ray | similar name + his games |
| Ron Valentine | Ronnie Valentine | similar name + his games |
| David Britton | Dave Britton | similar name + his games |
| Jeffrey Crompton | Geff Crompton | similar name + his games |
| Peter Verhoeven | Pete Verhoeven | similar name + his games |
| Charlie Davis | Charles Davis | similar name + his games |
| Samuel Williams | Sam Williams | similar name + his games |
| Edmund Sherod | Ed Sherod | similar name + his games |
| Mitchell Anderson | J.J. Anderson | similar name + his games |
| Willie Jones | Hutch Jones | similar name + his games |
| John Cox | Chubby Cox | similar name + his games |
| Charlie Pittman | Charles Pittman | similar name + his games |
| Michael Davis | Mike Davis (1956) | similar name + his games |
| Mike Wilson | Michael Wilson | similar name + his games |
| Michael Holton | Mike Holton | similar name + his games |
| Kent Edelin | Kenton Edelin | similar name + his games |
| Mike Phelps | Michael Phelps | similar name + his games |
| Mo Martin | Maurice Martin | similar name + his games |
| Dwayne Washington | Pearl Washington | similar name + his games |
| Robert Lock | Rob Lock | similar name + his games |
| Robert Rose | Rob Rose | similar name + his games |
| Eddielee Wilkins | Eddie Lee Wilkins | similar name + his games |
| David Greenwood | Dave Greenwood | similar name + his games |
| Mitchell Creek | Mitch Creek | similar name + his games |
| Cameron Reynolds | Cam Reynolds | similar name + his games |
| Charles Brown | Charlie Brown | similar name + his games |
| Cameron Reddish | Cam Reddish | similar name + his games |
| Kenyon Martin Jr. | KJ Martin | similar name + his games |
| Aleksandar Vezenkov | Sasha Vezenkov | similar name + his games |
| Marcos Louzada Silva | Didi Louzada | similar name + his games |
| Brandon Boston Jr. | BJ Boston | similar name + his games |
| Herbert Jones | Herb Jones | similar name + his games |
| Nah'Shon Hyland | Bones Hyland | similar name + his games |
| Matt Hurt | Matthew Hurt | similar name + his games |
| Joshua Primo | Josh Primo | similar name + his games |
| Santi Aldama | Santiago Aldama | similar name + his games |
| Ish Wainright | Ishmail Wainright | similar name + his games |
| Trevon Scott | Tre Scott | similar name + his games |
| Cat Barber | Anthony Barber | similar name + his games |
| Chuck Halbert | Chick Halbert | similar name + his games |
| Audley Brindley | Aud Brindley | similar name + his games |
| Sidney Hertzberg | Sonny Hertzberg | similar name + his games |
| Adolph Hoefer | Charlie Hoefer | similar name + his games |
| Gerard Kelly | Jerry Kelly | similar name + his games |
| Butch Van | Butch Van Breda Kolff | similar name + his games |
| John Palmer | Bud Palmer | similar name + his games |
| Marion Cluggish | Bob Cluggish | similar name + his games |
| Alexander Rosenberg | Petey Rosenberg | similar name + his games |
| Freddie Scolari | Fred Scolari | similar name + his games |
| Horace McKinney | Bones McKinney | similar name + his games |
| George Grimshaw | Woody Grimshaw | similar name + his games |
| Michael Wallace | Red Wallace | similar name + his games |
| Donald Martin | Dino Martin | similar name + his games |
| Elmo Morgenthaler | Elmore Morgenthaler | similar name + his games |
| Wilfred Goodwin | Pop Goodwin | similar name + his games |
| Hank Zeller | Harry Zeller | similar name + his games |
| Francis O'Grady | Buddy O'Grady | similar name + his games |
| Mike Bytzura | Michael Bytzura | similar name + his games |
| Forest Weber | Jake Weber | similar name + his games |
| George A. | George Pastushok | similar name + his games |
| Peter Maravich | Press Maravich | similar name + his games |
| Clarence Hermsen | Kleggie Hermsen | similar name + his games |
| Bill Fenley | Warren Fenley | similar name + his games |
| Wallace Sydnor | Buck Sydnor | similar name + his games |
| Winfred Jacobs | Fred Jacobs | similar name + his games |
| Rob Rensberger | Bob Rensberger | similar name + his games |
| Zigmund Mihalik | Red Mihalik | similar name + his games |
| Bear, The | Paul Hoffman | his games only |
| Joseph Reiser | Chick Reiser | similar name + his games |
| Sid Tannenbaum | Sid Tanenbaum | similar name + his games |
| Francis Crossin | Chink Crossin | similar name + his games |
| Eddie Ehlers | Bulbs Ehlers | similar name + his games |
| Matthew Hickey | Nat Hickey | similar name + his games |
| Elmer R. | Elmer Gainer | similar name + his games |
| Paul Armstrong | Curly Armstrong | similar name + his games |
| Estes Parham | Easy Parham | similar name + his games |
| Gale Bishop | Robert Bishop | similar name + his games |
| John Niemiera | Richie Niemiera | similar name + his games |
| Edwin Kachan | Whitey Kachan | similar name + his games |
| Walter Budko | Walt Budko | similar name + his games |
| Fred Lewis | Freddie Lewis (1921) | similar name + his games |
| Howard Tidrick | Hal Tidrick | similar name + his games |
| Goebel Ritter | Tex Ritter | similar name + his games |
| William Towery | Blackie Towery | similar name + his games |
| Fred Nagy | Fritz Nagy | similar name + his games |
| Donald Smith | Don Smith (1920) | similar name + his games |
| John W. | John Hazen | similar name + his games |
| Frank Saul | Pep Saul | similar name + his games |
| David Johnson | Ralph Johnson | similar name + his games |
| Johnny Oldham | John Oldham | similar name + his games |
| James Owens | Red Owens | similar name + his games |
| Billy Gabor | Bill Gabor | similar name + his games |
| Whitey Von | Whitey Von Nieda | similar name + his games |
| Thomas Eddleman | Dike Eddleman | similar name + his games |
| Frank Brian | Frankie Brian | similar name + his games |
| Marko Todorovich | Mike Todorovich | similar name + his games |
| Mal McMullan | Mal McMullen | similar name + his games |
| Wallace Jones | Wah Wah Jones | similar name + his games |
| George Sobek | Chips Sobek | similar name + his games |
| John Dillon | Hook Dillon | similar name + his games |
| Ward Gibson | Hoot Gibson | similar name + his games |
| Charlie Shipp | Charley Shipp | similar name + his games |
| Bob Hahn | Robert Hahn | similar name + his games |
| Norman Glick | Normie Glick | similar name + his games |
| Costic Borsavage | Ike Borsavage | similar name + his games |
| Buckshot O'Brien | Ralph O'Brien | similar name + his games |
| Paul McConnell | Bucky McConnell | similar name + his games |
| Robert Zawoluk | Zeke Zawoluk | similar name + his games |
| Don Meineke | Monk Meineke | similar name + his games |
| Francis Mahoney | Mo Mahoney | similar name + his games |
| Henry Darcey | Pete Darcey | similar name + his games |
| Bill Kenville | Billy Kenville | similar name + his games |
| Donald Ackerman | Don Ackerman | similar name + his games |
| Jim Phelan | James Phelan | similar name + his games |
| Rabbit Walthour | Isaac Walthour | similar name + his games |
| Bert Cook | Bertram Cook | similar name + his games |
| Johnny Kerr | Red Kerr | similar name + his games |
| Dwight Morrison | Red Morrison | similar name + his games |
| Michael Kearns | Mike Kearns | similar name + his games |
| Lucian Whitaker | Skippy Whitaker | similar name + his games |
| Bob Knight | Bobby Knight | similar name + his games |
| Medford Park | Med Park | similar name + his games |
| Ken Sears | Kenny Sears | similar name + his games |
| Walter Devlin | Corky Devlin | similar name + his games |
| Richard Atha | Dick Atha | similar name + his games |
| James Davis | Red Davis | similar name + his games |
| Bob Leonard | Slick Leonard | similar name + his games |
| Ron Sobie | Ron Sobiezczyk | similar name + his games |
| Tom Heinsohn | Tommy Heinsohn | similar name + his games |
| Ron Shavlik | Ronnie Shavlik | similar name + his games |
| Rod Hundley | Hot Rod Hundley | similar name + his games |
| Joel Ingram | McCoy Ingram | similar name + his games |
| Alexander Ellis | Boo Ellis | similar name + his games |
| Arlen Bockhorn | Bucky Bockhorn | similar name + his games |
| Bennie Swain | Ben Swain | similar name + his games |
| William Bell | Whitey Bell | similar name + his games |
| Harvey Halbrook | Swede Halbrook | similar name + his games |
| Thomas Sanders | Satch Sanders | similar name + his games |
| Alvin Attles | Al Attles | similar name + his games |
| William Kennedy | Pickles Kennedy | similar name + his games |
| Ronald Martin | Whitey Martin | similar name + his games |
| Robert Nordmann | Bevo Nordmann | similar name + his games |
| George H. | George Bon Salle | similar name + his games |
| Enoch Olsen | Bud Olsen | similar name + his games |
| Charles Vaughn | Chico Vaughn | similar name + his games |
| Charles Nash | Cotton Nash | similar name + his games |
| Dick Van | Dick Van Arsdale | similar name + his games |
| John Clemens | Barry Clemens | similar name + his games |
| Tom Van | Tom Van Arsdale | similar name + his games |
| Ron Watts | Ronnie Watts | similar name + his games |
| John Austin | Johnny Austin | similar name + his games |
| Tom Kron | Tommy Kron | similar name + his games |
| Arthur Williams | Art Williams | similar name + his games |
| Charles Acton | Bud Acton | similar name + his games |
| Lloyd Dove | Sonny Dove | similar name + his games |
| Eldo Garrett | Dick Garrett | similar name + his games |
| Wilmer Hosket | Bill Hosket | similar name + his games |
| Johnny Warren | John Warren | similar name + his games |
| John Trapp | John Q. Trapp | similar name + his games |
| Sam Williams | Samuel Williams | similar name + his games |
| Carlos Ogden | Bud Ogden | similar name + his games |
| Norm Van | Norm Van Lier | similar name + his games |
| Luke Rackley | Luther Rackley | similar name + his games |
| Ed Biedenbach | Eddie Biedenbach | similar name + his games |
| Rod Knowles | Rodney Knowles | similar name + his games |
| George Johnson | George E. Johnson | similar name + his games |
| Ernie Killum | Earnie Killum | similar name + his games |
| Thomas Barr | Moe Barr | similar name + his games |
| Dennis Layton | Mo Layton | similar name + his games |
| Bill Smith | William Smith | similar name + his games |
| Alvin Holt | A.W. Holt | similar name + his games |
| Edward Davis | Mickey Davis | similar name + his games |
| Fred Boyd | Freddie Boyd | similar name + his games |
| Russell Lee | Russ Lee | similar name + his games |
| Isaac Stallworth | Bud Stallworth | similar name + his games |
| Charlie Johnson | Charles Johnson | similar name + his games |
| Double D | Dwight Davis | his games only |
| Harthorne Wingo | Hawthorne Wingo | similar name + his games |
| Emanuel Leaks | Manny Leaks | similar name + his games |
| Ken Charles | Kenny Charles | similar name + his games |
| Tommy Patterson | Tom Patterson | similar name + his games |
| Sam Sibert | Sam Siebert | similar name + his games |
| Talvin Skinner | Tal Skinner | similar name + his games |
| Daniel Anderson | Dan Anderson | similar name + his games |
| Steve Jones | Snapper Jones | similar name + his games |
| Charles Kupec | C.J. Kupec | similar name + his games |
| Roland Taylor | Fatty Taylor | similar name + his games |
| Ted, Hound | Ted McClain | similar name + his games |
| William Averitt | Bird Averitt | similar name + his games |
| Luther Burden | Ticky Burden | similar name + his games |
| Lou Dampier | Louie Dampier | similar name + his games |
| Eugene Kennedy | Goo Kennedy | similar name + his games |
| Eric Marsh | Ricky Marsh | similar name + his games |
| Tommy Green | Tommie Green | similar name + his games |
| Ronald Holland II | Ron Holland | similar name + his games |
| Alexandre Sarr | Alex Sarr | similar name + his games |
| Cui Yongxi | Yongxi Cui | similar name + his games |
| Airious Bailey | Ace Bailey | similar name + his games |
| Hansen Yang | Yang Hansen | similar name + his games |

</details>

## f) Team names

BDL files a moved franchise under today's name for its whole history (the 1995-96 SuperSonics are "Oklahoma City Thunder"). `team-map.json` gives the right name for every team and season. Of 1,723 team-seasons in BDL, 1,687 names agree with our history file, 36 are teams or seasons history does not cover (named by hand), 0 disagree and 0 have no name.

| BDL name | Name to show |
|---|---|
| Atlanta Hawks | Tri-Cities Blackhawks (1949-50 to 1950-51); Milwaukee Hawks (1951-52 to 1954-55); St. Louis Hawks (1955-56 to 1967-68); Atlanta Hawks (1968-69 to now) |
| Brooklyn Nets | New York Nets (1976-77 to 1976-77); New Jersey Nets (1977-78 to 2011-12); Brooklyn Nets (2012-13 to now) |
| Charlotte Hornets | Charlotte Hornets (1988-89 to 2001-02); Charlotte Bobcats (2004-05 to 2013-14); Charlotte Hornets (2014-15 to now) |
| Detroit Pistons | Fort Wayne Pistons (1948-49 to 1956-57); Detroit Pistons (1957-58 to now) |
| Golden State Warriors | Philadelphia Warriors (1946-47 to 1961-62); San Francisco Warriors (1962-63 to 1970-71); Golden State Warriors (1971-72 to now) |
| Houston Rockets | San Diego Rockets (1967-68 to 1970-71); Houston Rockets (1971-72 to now) |
| LA Clippers | Buffalo Braves (1970-71 to 1977-78); San Diego Clippers (1978-79 to 1983-84); Los Angeles Clippers (1984-85 to now) |
| Los Angeles Lakers | Minneapolis Lakers (1948-49 to 1959-60); Los Angeles Lakers (1960-61 to now) |
| Memphis Grizzlies | Vancouver Grizzlies (1995-96 to 2000-01); Memphis Grizzlies (2001-02 to now) |
| New Orleans Pelicans | New Orleans Hornets (2002-03 to 2004-05); New Orleans/Oklahoma City Hornets (2005-06 to 2006-07); New Orleans Hornets (2007-08 to 2012-13); New Orleans Pelicans (2013-14 to now) |
| Oklahoma City Thunder | Seattle SuperSonics (1967-68 to 2007-08); Oklahoma City Thunder (2008-09 to now) |
| Philadelphia 76ers | Syracuse Nationals (1949-50 to 1962-63); Philadelphia 76ers (1963-64 to now) |
| Sacramento Kings | Rochester Royals (1948-49 to 1956-57); Cincinnati Royals (1957-58 to 1971-72); Kansas City-Omaha Kings (1972-73 to 1974-75); Kansas City Kings (1975-76 to 1984-85); Sacramento Kings (1985-86 to now) |
| Utah Jazz | New Orleans Jazz (1974-75 to 1978-79); Utah Jazz (1979-80 to now) |
| Washington Wizards | Chicago Packers (1961-62 to 1961-62); Chicago Zephyrs (1962-63 to 1962-63); Baltimore Bullets (1963-64 to 1972-73); Capital Bullets (1973-74 to 1973-74); Washington Bullets (1974-75 to 1996-97); Washington Wizards (1997-98 to now) |

data.bin has its own naming slips: it says Wizards for every Bullets season from 1963-64, Zephyrs for the 1961-62 Packers, and Pelicans for the New Orleans Hornets years.

## What it would mean for the games

Both games average every data.bin row of a player's season, playoffs included. Below, paired rows take BDL's numbers in the seasons where BDL is usable (52 of 80); blanks and missing rows keep data.bin's.

| Player-seasons | Total | PPG, RPG or APG changes (1 decimal) | PTS changes | REB changes | AST changes | STL changes | BLK changes | TOV changes | Rating: average change | median size | biggest |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All player-seasons in data.bin | 25,765 | 18,283 (70.9%) | 353 | 2,980 | 17,848 | 18,438 | 17,619 | 18,330 | -0.22 | 0.24 | 5.05 |
| 73-9 (has a salary entry) | 16,297 | 13,221 (81.1%) | 20 | 55 | 13,219 | 14,291 | 13,704 | 14,365 | -0.26 | 0.29 | 3.14 |
| Dream Team (20+ games, 1951-52 on) | 21,382 | 16,165 (75.6%) | 311 | 2,679 | 15,819 | 16,657 | 16,274 | 16,236 | -0.24 | 0.26 | 4.55 |

Rating = the per-game Game Score 73-9 uses to grade players, before its team-win adjustment.

| Decade | Player-seasons | PPG | RPG | APG | SPG | BPG | TOV | Rating |
|---|---|---|---|---|---|---|---|---|
| 1950s | 798 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| 1960s | 1,156 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| 1970s | 2,263 | -0.01 | -0.05 | -0.11 | -0.03 | -0.04 | -0.03 | -0.11 |
| 1980s | 2,916 | -0.00 | -0.14 | -0.29 | -0.21 | -0.19 | -0.23 | -0.29 |
| 1990s | 3,941 | -0.00 | -0.00 | -0.30 | -0.33 | -0.27 | -0.34 | -0.29 |
| 2000s | 4,369 | -0.00 | -0.00 | -0.31 | -0.32 | -0.26 | -0.34 | -0.27 |
| 2010s | 4,873 | +0.00 | -0.00 | -0.32 | -0.32 | -0.27 | -0.33 | -0.28 |
| 2020s | 3,331 | +0.00 | -0.00 | -0.21 | -0.21 | -0.18 | -0.21 | -0.19 |

Average change per decade, BDL minus data.bin.

### The 50 biggest changes

By size of the rating change, players with 20 or more games (the Dream Team's minimum). Before -> after.

| # | Player | Season | Games | PPG | RPG | APG | SPG | BPG | TOV | Rating |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Chris Ford | 1978-79 | 81 | 15.4 -> 15.4 | 8.9 -> 3.4 | 2.4 -> 4.6 | 0.6 -> 1.3 | 0.5 -> 0.3 | 5.1 -> 2.7 | 6.2 -> 10.7 (+4.6) |
| 2 | Moses Malone | 1976-77 | 94 | 13.9 -> 13.9 | 0.5 -> 13.4 | 0.0 -> 1.0 | 0.0 -> 0.6 | 0.0 -> 1.5 | 0.0 -> 0.0 | 6.8 -> 10.7 (+4.0) |
| 3 | Brad Wanamaker | 2021-22 | 23 | 3.6 -> 3.6 | 1.7 -> 1.7 | 4.7 -> 2.4 | 2.0 -> 0.3 | 0.3 -> 0.3 | 1.0 -> 1.0 | 5.8 -> 2.7 (-3.1) |
| 4 | Kim Hughes | 1980-81 | 52 | 1.1 -> 1.0 | 7.1 -> 2.4 | 1.4 -> 0.7 | 1.5 -> 0.6 | 2.2 -> 0.7 | 1.6 -> 0.8 | 4.5 -> 1.6 (-2.8) |
| 5 | Louie Nelson | 1977-78 | 33 | 6.9 -> 6.9 | 0.8 -> 1.6 | 1.4 -> 1.0 | 0.7 -> 0.7 | 0.3 -> 0.2 | 2.2 -> 2.0 | 0.2 -> 2.7 (+2.5) |
| 6 | Mike Bantom | 1975-76 | 80 | 7.9 -> 7.9 | 5.9 -> 5.2 | 0.9 -> 1.4 | 0.6 -> 0.6 | 0.6 -> 0.5 | 0.0 -> 0.0 | 5.1 -> 7.5 (+2.3) |
| 7 | Nick Weatherspoon | 1976-77 | 62 | 11.5 -> 11.5 | 4.0 -> 6.9 | 0.3 -> 0.9 | 0.5 -> 0.5 | 0.8 -> 0.6 | 0.0 -> 0.0 | 5.7 -> 8.0 (+2.3) |
| 8 | Mark West | 1984-85 | 70 | 3.8 -> 3.8 | 2.0 -> 3.8 | 0.1 -> 0.3 | 0.0 -> 0.2 | 1.0 -> 0.7 | 1.9 -> 0.9 | 0.4 -> 2.6 (+2.1) |
| 9 | David Thirdkill | 1984-85 | 23 | 2.3 -> 2.3 | 2.4 -> 0.8 | 1.3 -> 0.3 | 0.8 -> 0.2 | 0.5 -> 0.1 | 0.8 -> 0.8 | 3.0 -> 0.9 (-2.1) |
| 10 | Howard Porter | 1977-78 | 63 | 11.8 -> 11.8 | 4.1 -> 4.4 | 0.4 -> 0.7 | 0.7 -> 0.5 | 1.2 -> 1.0 | 1.1 -> 1.1 | 5.9 -> 8.0 (+2.1) |
| 11 | Stan Pietkiewicz | 1980-81 | 41 | 3.5 -> 3.4 | 0.3 -> 1.0 | 0.6 -> 1.8 | 0.0 -> 0.2 | 0.0 -> 0.0 | 1.6 -> 0.6 | 0.5 -> 2.5 (+2.0) |
| 12 | Kenny Carr | 1979-80 | 79 | 11.8 -> 11.8 | 7.4 -> 7.4 | 0.5 -> 1.0 | 0.9 -> 0.8 | 0.4 -> 0.7 | 3.9 -> 2.3 | 5.8 -> 7.8 (+2.0) |
| 13 | Geff Crompton | 1978-79 | 20 | 1.3 -> 1.3 | 4.0 -> 1.1 | 0.0 -> 0.2 | 0.0 -> 0.0 | 0.0 -> 0.1 | 0.0 -> 0.6 | 2.2 -> 0.2 (-2.0) |
| 14 | Eric Money | 1979-80 | 61 | 10.3 -> 10.3 | 2.0 -> 1.7 | 4.6 -> 4.2 | 0.0 -> 0.2 | 0.3 -> 0.2 | 3.4 -> 3.0 | 4.0 -> 5.8 (+1.9) |
| 15 | Lorenzo Williams | 1993-94 | 38 | 2.9 -> 2.9 | 5.7 -> 5.7 | 1.4 -> 0.7 | 1.3 -> 0.5 | 2.1 -> 1.2 | 0.6 -> 0.6 | 6.0 -> 4.2 (-1.9) |
| 16 | Lionel Hollins | 1979-80 | 65 | 11.9 -> 11.9 | 0.9 -> 2.5 | 2.9 -> 4.2 | 1.7 -> 1.8 | 0.2 -> 0.2 | 3.5 -> 3.2 | 4.8 -> 6.6 (+1.8) |
| 17 | Howard Porter | 1974-75 | 60 | 8.7 -> 8.5 | 4.2 -> 4.6 | 0.3 -> 0.3 | 0.3 -> 0.4 | 0.2 -> 0.3 | 0.0 -> 0.0 | 4.9 -> 6.6 (+1.8) |
| 18 | Ron Lee | 1978-79 | 60 | 8.9 -> 8.9 | 4.3 -> 2.8 | 6.0 -> 3.4 | 2.9 -> 1.8 | 0.3 -> 0.2 | 3.6 -> 2.8 | 7.6 -> 5.9 (-1.7) |
| 19 | Fatty Taylor | 1976-77 | 80 | 3.8 -> 3.8 | 3.4 -> 2.6 | 4.6 -> 3.6 | 2.3 -> 1.7 | 0.2 -> 0.1 | 0.0 -> 0.0 | 7.7 -> 6.1 (-1.7) |
| 20 | Lewis Lloyd | 1989-90 | 21 | 3.3 -> 3.3 | 0.9 -> 0.9 | 0.5 -> 0.5 | 0.1 -> 0.1 | 0.0 -> 0.0 | 2.3 -> 1.0 | 0.1 -> 1.7 (+1.6) |
| 21 | Ennis Whatley | 1984-85 | 70 | 5.0 -> 5.0 | 1.8 -> 1.4 | 7.3 -> 5.4 | 1.3 -> 0.9 | 0.4 -> 0.1 | 2.5 -> 2.0 | 6.7 -> 5.2 (-1.6) |
| 22 | Lester Conner | 1982-83 | 72 | 5.1 -> 4.9 | 4.0 -> 2.9 | 4.7 -> 3.4 | 1.8 -> 1.5 | 0.3 -> 0.1 | 1.6 -> 1.3 | 7.3 -> 5.8 (-1.5) |
| 23 | Eric Fernsten | 1975-76 | 38 | 2.4 -> 2.4 | 0.4 -> 1.7 | 0.0 -> 0.4 | 0.0 -> 0.1 | 0.0 -> 0.2 | 0.0 -> 0.0 | 0.1 -> 1.6 (+1.4) |
| 24 | Juwan Howard | 2008-09 | 42 | 4.1 -> 4.1 | 1.8 -> 1.8 | 1.3 -> 0.6 | 0.7 -> 0.2 | 0.9 -> 0.1 | 0.6 -> 0.6 | 3.9 -> 2.5 (-1.4) |
| 25 | Norm Van Lier | 1978-79 | 38 | 2.8 -> 2.8 | 1.6 -> 1.1 | 6.1 -> 4.2 | 1.6 -> 1.1 | 0.2 -> 0.1 | 1.8 -> 1.4 | 5.1 -> 3.7 (-1.4) |
| 26 | Billy Knight | 1978-79 | 79 | 14.3 -> 14.3 | 5.0 -> 4.4 | 2.5 -> 1.9 | 0.9 -> 0.9 | 0.2 -> 0.1 | 2.7 -> 2.9 | 10.8 -> 9.4 (-1.4) |
| 27 | Larry Micheaux | 1984-85 | 62 | 3.7 -> 3.7 | 4.1 -> 2.6 | 1.0 -> 0.5 | 0.7 -> 0.3 | 0.7 -> 0.4 | 0.9 -> 0.6 | 4.6 -> 3.2 (-1.4) |
| 28 | Aleksandar Pavlovic | 2010-11 | 31 | 2.5 -> 2.5 | 1.0 -> 1.0 | 2.1 -> 0.5 | 0.3 -> 0.3 | 1.5 -> 0.2 | 0.8 -> 0.4 | 2.9 -> 1.5 (-1.4) |
| 29 | Sam Lacey | 1981-82 | 55 | 2.9 -> 2.9 | 2.0 -> 1.9 | 2.3 -> 1.5 | 0.9 -> 0.8 | 0.6 -> 0.7 | 1.1 -> 1.1 | 3.9 -> 2.5 (-1.4) |
| 30 | Rich Kelley | 1979-80 | 88 | 8.5 -> 8.5 | 6.8 -> 6.3 | 3.3 -> 2.3 | 1.8 -> 1.4 | 1.1 -> 1.1 | 2.8 -> 2.5 | 9.4 -> 8.0 (-1.4) |
| 31 | Billy Paultz | 1982-83 | 74 | 3.5 -> 3.5 | 4.8 -> 3.1 | 0.8 -> 1.0 | 0.9 -> 0.3 | 1.1 -> 0.3 | 0.9 -> 0.7 | 4.1 -> 2.7 (-1.4) |
| 32 | Bill Walton | 1976-77 | 84 | 18.5 -> 18.5 | 10.8 -> 14.5 | 3.9 -> 4.2 | 1.1 -> 1.0 | 3.4 -> 3.3 | 0.0 -> 0.0 | 20.1 -> 21.4 (+1.3) |
| 33 | Lenny Wilkens | 1974-75 | 65 | 6.5 -> 6.5 | 2.4 -> 1.8 | 4.6 -> 3.6 | 1.5 -> 1.2 | 0.2 -> 0.1 | 0.0 -> 0.0 | 9.0 -> 7.7 (-1.3) |
| 34 | Bob Carrington | 1977-78 | 72 | 8.8 -> 8.8 | 2.5 -> 2.4 | 2.3 -> 1.7 | 0.9 -> 1.0 | 0.4 -> 0.5 | 1.8 -> 1.9 | 6.3 -> 5.0 (-1.3) |
| 35 | Stu Lantz | 1974-75 | 74 | 8.8 -> 8.8 | 1.7 -> 2.6 | 2.2 -> 2.5 | 1.0 -> 1.0 | 0.3 -> 0.2 | 0.0 -> 0.0 | 6.2 -> 7.5 (+1.3) |
| 36 | John Block | 1974-75 | 57 | 7.9 -> 7.7 | 5.3 -> 4.1 | 2.1 -> 0.9 | 1.3 -> 1.2 | 0.3 -> 0.3 | 0.0 -> 0.0 | 6.3 -> 7.6 (+1.3) |
| 37 | Ronny Turiaf | 2011-12 | 29 | 2.6 -> 2.6 | 3.5 -> 3.5 | 1.7 -> 0.4 | 2.0 -> 0.5 | 1.2 -> 0.9 | 2.0 -> 0.7 | 4.1 -> 2.8 (-1.3) |
| 38 | Phil Lumpkin | 1974-75 | 48 | 4.2 -> 4.2 | 1.6 -> 1.2 | 4.9 -> 3.7 | 0.5 -> 0.4 | 0.1 -> 0.1 | 0.0 -> 0.0 | 6.2 -> 4.9 (-1.3) |
| 39 | Nate Williams | 1977-78 | 73 | 9.9 -> 9.9 | 4.1 -> 2.8 | 1.8 -> 1.0 | 1.0 -> 0.8 | 0.6 -> 0.5 | 1.2 -> 1.2 | 6.8 -> 5.5 (-1.2) |
| 40 | Jeff Cook | 1985-86 | 40 | 2.4 -> 2.4 | 2.3 -> 2.3 | 0.6 -> 0.6 | 0.3 -> 0.3 | 0.3 -> 0.3 | 1.6 -> 0.3 | 0.8 -> 2.1 (+1.2) |
| 41 | Kermit Washington | 1975-76 | 36 | 3.4 -> 3.4 | 6.7 -> 4.6 | 0.7 -> 0.6 | 0.6 -> 0.3 | 1.0 -> 0.7 | 0.0 -> 0.0 | 5.5 -> 4.2 (-1.2) |
| 42 | Geoff Huston | 1982-83 | 80 | 12.2 -> 12.2 | 2.1 -> 2.0 | 7.5 -> 6.1 | 0.8 -> 0.9 | 0.3 -> 0.1 | 2.5 -> 2.5 | 10.2 -> 8.9 (-1.2) |
| 43 | Marvin Webster | 1977-78 | 104 | 14.4 -> 14.4 | 9.8 -> 12.7 | 2.8 -> 2.5 | 0.6 -> 0.5 | 2.1 -> 2.1 | 3.3 -> 3.1 | 11.9 -> 13.1 (+1.2) |
| 44 | Eddie Jordan | 1982-83 | 34 | 2.8 -> 2.7 | 1.0 -> 0.7 | 3.5 -> 2.3 | 1.1 -> 0.9 | 0.3 -> 0.1 | 1.9 -> 1.7 | 2.2 -> 1.0 (-1.2) |
| 45 | Maurice Lucas | 1976-77 | 98 | 20.4 -> 20.4 | 9.2 -> 11.1 | 2.9 -> 3.1 | 1.1 -> 1.1 | 0.8 -> 0.8 | 0.0 -> 0.0 | 17.0 -> 18.2 (+1.2) |
| 46 | Scott Lloyd | 1978-79 | 71 | 1.6 -> 1.5 | 0.6 -> 1.3 | 0.0 -> 0.4 | 0.3 -> 0.2 | 0.0 -> 0.1 | 1.7 -> 1.4 | -1.6 -> -0.4 (+1.2) |
| 47 | Charles Dudley | 1977-78 | 76 | 5.2 -> 5.0 | 4.5 -> 3.7 | 6.3 -> 5.2 | 1.2 -> 0.9 | 0.2 -> 0.0 | 2.4 -> 2.1 | 7.4 -> 6.3 (-1.2) |
| 48 | Mickey Johnson | 1982-83 | 78 | 14.1 -> 14.1 | 5.4 -> 6.3 | 2.4 -> 3.2 | 0.3 -> 0.9 | 0.5 -> 0.6 | 2.2 -> 2.9 | 8.2 -> 9.4 (+1.2) |
| 49 | Ron Lee | 1979-80 | 61 | 4.8 -> 4.8 | 2.7 -> 2.0 | 5.4 -> 4.0 | 2.2 -> 2.0 | 0.6 -> 0.3 | 2.1 -> 2.1 | 5.9 -> 4.8 (-1.2) |
| 50 | Steve Malovic | 1979-80 | 39 | 2.1 -> 2.1 | 4.0 -> 2.2 | 0.0 -> 0.7 | 0.9 -> 0.4 | 0.0 -> 0.1 | 0.0 -> 0.4 | 3.6 -> 2.4 (-1.2) |

The 2015-16 Warriors five, the team every 73-9 squad is measured against: ratings add up to 70.9 today and 69.2 with BDL. The average 73-9 player-season moves by -0.26.

## Season totals (Beat LeBron, Keep or Swap)

BDL regular-season box scores added up, against the lines in `nba-player-data/data/stats/rs-stats.csv` (one per player, team and season). % that match exactly.

| Season | Lines | Found in BDL | GP | PTS | REB | AST | STL | BLK | 3PM | PTS within 1% (100+ points) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | 183 | 99.4% | 52.7% | 37.3% | - | 12.0% | - | - | - | 67.8% |
| 1947-48 | 119 | 100.0% | 63.0% | 46.2% | - | 12.6% | - | - | - | 56.9% |
| 1948-49 | 210 | 99.5% | 75.5% | 50.7% | - | 5.2% | - | - | - | 88.4% |
| 1949-50 | 269 | 92.1% | 50.4% | 46.3% | - | 2.4% | - | - | - | 78.4% |
| 1950-51 | 163 | 100.0% | 60.7% | 50.9% | 5.5% | 0.6% | - | - | - | 92.3% |
| 1951-52 | 126 | 100.0% | 85.7% | 49.2% | 2.3% | 2.3% | - | - | - | 92.0% |
| 1952-53 | 146 | 98.6% | 74.3% | 47.2% | 2.7% | 1.3% | - | - | - | 77.6% |
| 1953-54 | 123 | 100.0% | 72.3% | 48.7% | 6.5% | 7.3% | - | - | - | 85.3% |
| 1954-55 | 108 | 88.8% | 88.5% | 45.8% | 4.1% | 6.2% | - | - | - | 85.7% |
| 1955-56 | 99 | 98.9% | 54.0% | 25.5% | 0.0% | 2.0% | - | - | - | 63.5% |
| 1956-57 | 103 | 100.0% | 56.3% | 41.7% | 2.9% | 10.6% | - | - | - | 71.2% |
| 1957-58 | 105 | 100.0% | 89.5% | 78.0% | 4.7% | 6.6% | - | - | - | 97.6% |
| 1958-59 | 101 | 100.0% | 85.1% | 63.3% | 5.9% | 7.9% | - | - | - | 88.7% |
| 1959-60 | 111 | 100.0% | 85.5% | 63.0% | 5.4% | 7.2% | - | - | - | 88.8% |
| 1960-61 | 99 | 98.9% | 77.5% | 69.3% | 3.0% | 3.0% | - | - | - | 89.2% |
| 1961-62 | 125 | 100.0% | 76.8% | 81.6% | 15.2% | 8.0% | - | - | - | 95.0% |
| 1962-63 | 125 | 100.0% | 84.8% | 61.6% | 19.2% | 12.0% | - | - | - | 84.6% |
| 1963-64 | 124 | 100.0% | 88.7% | 77.4% | 14.5% | 12.9% | - | - | - | 96.0% |
| 1964-65 | 123 | 100.0% | 82.9% | 80.4% | 47.1% | 21.1% | - | - | - | 99.0% |
| 1965-66 | 123 | 100.0% | 91.0% | 84.5% | 35.7% | 24.3% | - | - | - | 97.1% |
| 1966-67 | 128 | 100.0% | 89.8% | 75.7% | 23.4% | 15.6% | - | - | - | 98.1% |
| 1967-68 | 164 | 100.0% | 90.2% | 71.9% | 32.3% | 28.6% | - | - | - | 96.3% |
| 1968-69 | 187 | 100.0% | 91.9% | 82.3% | 35.2% | 35.2% | - | - | - | 98.7% |
| 1969-70 | 186 | 100.0% | 93.5% | 88.1% | 42.4% | 33.8% | - | - | - | 99.3% |
| 1970-71 | 231 | 100.0% | 96.1% | 93.9% | 48.9% | 47.6% | - | - | - | 99.4% |
| 1971-72 | 241 | 100.0% | 97.5% | 92.1% | 34.4% | 36.0% | - | - | - | 98.9% |
| 1972-73 | 242 | 99.5% | 96.2% | 89.6% | 42.3% | 41.9% | - | - | - | 99.4% |
| 1973-74 | 234 | 99.5% | 93.1% | 92.7% | 51.5% | 50.6% | 12.0% | 16.3% | - | 98.9% |
| 1974-75 | 256 | 99.6% | 94.9% | 94.9% | 49.4% | 46.2% | 16.4% | 21.1% | - | 99.5% |
| 1975-76 | 256 | 99.6% | 97.2% | 92.9% | 62.7% | 64.3% | 18.0% | 26.2% | - | 99.5% |
| 1976-77 | 328 | 100.0% | 98.4% | 94.8% | 67.3% | 67.9% | 19.5% | 31.4% | - | 100.0% |
| 1977-78 | 330 | 100.0% | 98.1% | 95.7% | 83.3% | 64.5% | 21.5% | 30.3% | - | 100.0% |
| 1978-79 | 313 | 99.6% | 98.0% | 90.3% | 72.1% | 66.6% | 32.6% | 36.5% | - | 98.0% |
| 1979-80 | 323 | 100.0% | 98.4% | 93.4% | 66.5% | 66.5% | 27.8% | 38.0% | 100.0% | 98.8% |
| 1980-81 | 334 | 99.7% | 98.7% | 97.5% | 82.8% | 69.9% | 30.0% | 48.6% | 100.0% | 100.0% |
| 1981-82 | 345 | 99.7% | 97.9% | 97.9% | 72.6% | 75.8% | 20.9% | 37.7% | 100.0% | 99.6% |
| 1982-83 | 355 | 99.7% | 98.0% | 96.6% | 86.4% | 85.3% | 29.9% | 46.8% | 100.0% | 98.5% |
| 1983-84 | 328 | 99.6% | 98.7% | 95.7% | 95.1% | 96.0% | 82.5% | 94.8% | 100.0% | 100.0% |
| 1984-85 | 342 | 100.0% | 90.6% | 88.3% | 80.4% | 79.8% | 64.6% | 89.4% | 99.1% | 94.0% |
| 1985-86 | 354 | 100.0% | 92.6% | 96.0% | 96.3% | 96.3% | 98.5% | 99.7% | 99.4% | 96.7% |
| 1986-87 | 357 | 100.0% | 96.3% | 99.1% | 98.8% | 99.1% | 99.4% | 99.7% | 100.0% | 99.6% |
| 1987-88 | 380 | 100.0% | 98.9% | 99.2% | 98.4% | 99.4% | 99.2% | 98.9% | 100.0% | 100.0% |
| 1988-89 | 394 | 100.0% | 99.2% | 99.7% | 99.7% | 99.7% | 99.7% | 99.7% | 100.0% | 100.0% |
| 1989-90 | 421 | 100.0% | 99.2% | 100.0% | 100.0% | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1990-91 | 415 | 99.7% | 99.0% | 99.7% | 99.2% | 99.5% | 99.7% | 99.7% | 100.0% | 99.6% |
| 1991-92 | 425 | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1992-93 | 421 | 99.7% | 100.0% | 100.0% | 100.0% | 99.2% | 99.7% | 100.0% | 100.0% | 100.0% |
| 1993-94 | 444 | 99.7% | 99.3% | 100.0% | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1994-95 | 430 | 100.0% | 98.8% | 100.0% | 99.3% | 99.5% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1995-96 | 489 | 100.0% | 99.7% | 100.0% | 99.3% | 99.5% | 100.0% | 99.1% | 100.0% | 100.0% |
| 1996-97 | 512 | 99.8% | 99.6% | 99.6% | 100.0% | 98.6% | 98.6% | 95.1% | 100.0% | 100.0% |
| 1997-98 | 494 | 100.0% | 99.1% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1998-99 | 474 | 99.7% | 99.3% | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 1999-00 | 468 | 100.0% | 100.0% | 100.0% | 100.0% | 99.3% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2000-01 | 490 | 100.0% | 99.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2001-02 | 470 | 100.0% | 100.0% | 100.0% | 97.4% | 97.4% | 98.0% | 96.1% | 100.0% | 100.0% |
| 2002-03 | 456 | 100.0% | 97.5% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2003-04 | 517 | 100.0% | 99.6% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2004-05 | 526 | 100.0% | 98.8% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2005-06 | 512 | 100.0% | 97.4% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2006-07 | 487 | 100.0% | 99.3% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2007-08 | 527 | 100.0% | 99.8% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2008-09 | 515 | 100.0% | 99.6% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2009-10 | 512 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2010-11 | 542 | 100.0% | 100.0% | 100.0% | 100.0% | 98.5% | 99.6% | 99.6% | 100.0% | 100.0% |
| 2011-12 | 515 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2012-13 | 523 | 100.0% | 100.0% | 99.6% | 100.0% | 99.6% | 99.6% | 100.0% | 100.0% | 100.0% |
| 2013-14 | 548 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2014-15 | 575 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2015-16 | 528 | 100.0% | 100.0% | 100.0% | 98.6% | 97.1% | 98.8% | 99.8% | 100.0% | 100.0% |
| 2016-17 | 542 | 100.0% | 99.8% | 100.0% | 99.2% | 99.6% | 99.2% | 99.6% | 100.0% | 100.0% |
| 2017-18 | 605 | 100.0% | 99.8% | 100.0% | 98.0% | 99.6% | 98.5% | 99.6% | 100.0% | 100.0% |
| 2018-19 | 622 | 100.0% | 98.8% | 99.8% | 98.0% | 99.0% | 99.0% | 97.7% | 100.0% | 100.0% |
| 2019-20 | 591 | 100.0% | 91.5% | 100.0% | 98.8% | 100.0% | 99.1% | 99.4% | 100.0% | 100.0% |
| 2020-21 | 626 | 100.0% | 92.0% | 100.0% | 99.3% | 100.0% | 99.6% | 99.2% | 100.0% | 100.0% |
| 2021-22 | 715 | 100.0% | 93.4% | 100.0% | 99.7% | 100.0% | 99.4% | 99.5% | 100.0% | 100.0% |
| 2022-23 | 609 | 100.0% | 92.1% | 100.0% | 99.6% | 99.6% | 100.0% | 100.0% | 100.0% | 100.0% |
| 2023-24 | 657 | 100.0% | 92.9% | 99.3% | 91.0% | 94.9% | 87.2% | 90.7% | 100.0% | 100.0% |
| 2024-25 | 654 | 100.0% | 90.6% | 100.0% | 100.0% | 99.6% | 99.8% | 99.6% | 100.0% | 100.0% |
| 2025-26 | 582 | 99.3% | 93.7% | 100.0% | 99.8% | 100.0% | 100.0% | 99.8% | 100.0% | 100.0% |

### The same check on data.bin

How often data.bin's box scores add up exactly to a player's official season total, and how far the league-wide sum is off.

| Seasons | Lines | PTS exact | PTS sum | REB exact | REB sum | AST exact | AST sum | STL exact | STL sum | BLK exact | BLK sum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1946-47 to 1959-60 | 1,919 | 48.5% | -0% | 2.4% | +8% | 8.0% | +9% | - | - | - | - |
| 1960-61 to 1972-73 | 2,094 | 80.7% | -0% | 2.5% | +5% | 6.6% | +6% | - | - | - | - |
| 1973-74 to 1984-85 | 3,735 | 92.8% | +0% | 2.9% | +7% | 5.4% | +8% | 9.7% | +9% | 12.4% | +19% |
| 1985-86 to 1994-95 | 4,041 | 100.0% | +0% | 100.0% | +0% | 13.4% | +12% | 7.7% | +40% | 13.0% | +54% |
| 1995-96 to 2004-05 | 4,894 | 100.0% | +0% | 100.0% | +0% | 12.6% | +14% | 8.1% | +44% | 13.7% | +56% |
| 2005-06 to 2014-15 | 5,256 | 100.0% | +0% | 100.0% | +0% | 12.1% | +15% | 7.4% | +47% | 12.5% | +60% |
| 2015-16 to 2023-24 | 5,495 | 100.0% | +0% | 100.0% | +0% | 16.1% | +13% | 9.7% | +48% | 14.1% | +63% |

## 20 mismatches for an outside check

A fixed random draw, spread over eras, stats and rulings. A reviewer who had not seen this work checked them; see the result below the table.

| # | Date | Game | Player | Team | Stat | data.bin | BDL | History | Ruling | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2006-12-09 | MIL@NYK | Stephon Marbury | NYK | MIN | 23.7 | 16 | 23 | BDL wrong | history |
| 2 | 2024-01-21 | BOS@HOU | Dillon Brooks | HOU | FGA | 22 | 23 | 22 | BDL wrong | history |
| 3 | 2024-02-06 | DAL@BKN | Josh Green | DAL | MIN | 33.3 | 31 | 33 | BDL wrong | history |
| 4 | 1999-02-19 | CHI@WAS | Dickey Simpkins | CHI | FTA | 4 | 6 | 4 | BDL wrong | history |
| 5 | 2024-01-24 | MEM@MIA | Caleb Martin | MIA | 3PA | 5 | 4 | - | BDL wrong | season total |
| 6 | 2024-03-23 | CHA@ATL | Davis Bertans | CHA | BLK | 1 | 0 | 1 | BDL wrong | history |
| 7 | 2024-04-12 | ATL@MIN | Kobe Bufkin | ATL | STL | 0 | 1 | 0 | BDL wrong | history |
| 8 | 2000-11-15 | GSW@MIN | Marc Jackson | GSW | TOV | 3 | 0 | - | data.bin wrong | season total |
| 9 | 1979-01-10 | IND@OKC | Dick Snyder | OKC | MIN | 8 | 5 | 5 | data.bin wrong | history |
| 10 | 1990-12-22 | DAL@DEN | James Donaldson | DAL | AST | 1 | 0 | 0 | data.bin wrong | history |
| 11 | 1997-11-28 | CLE@CHA | David Wesley | CHA | STL | 1 | 0 | 0 | data.bin wrong | history |
| 12 | 2021-03-29 | SAC@SAS | Kyle Guy | SAC | AST | 1 | 0 | 0 | data.bin wrong | history |
| 13 | 2018-12-01 | BOS@MIN | Dario Saric | MIN | TOV | 1 | 0 | - | data.bin wrong | season total |
| 14 | 2008-01-15 | TOR@DET | Arron Afflalo | DET | AST | 1 | 0 | 0 | data.bin wrong | history |
| 15 | 1984-01-11 | SAS@DEN | Keith Edmonson | SAS | PF | 1 | 3 | - | data.bin wrong | season total |
| 16 | 1984-12-18 | UTA@IND | Thurl Bailey | UTA | TOV | 3 | 4 | - | can't be settled | nothing to check with |
| 17 | 1964-01-21 | BOS@ATL | Satch Sanders | BOS | PF | 5 | 4 | - | can't be settled | nothing to check with |
| 18 | 1980-11-15 | PHX@GSW | Alvin Scott | PHX | PF | 1 | 0 | - | can't be settled | nothing to check with |
| 19 | 1995-05-08 | LAL@SAS | Tony Smith | LAL | TOV | 1 | 0 | - | can't be settled | nothing to check with |
| 20 | 1981-02-25 | CLE@BOS | Roger Phegley | CLE | 3PA | 0 | 1 | - | can't be settled | nothing to check with |

**Result of the outside check (two rounds, two reviewers who had not seen this work or these rulings).**

- Round 1, an earlier draw of 20: the seven "BDL wrong" rulings were confirmed. But three of the 20 compared the wrong two games (same opponent, same points), because old seasons were being matched on data.bin's estimated rebounds and minutes. That was fixed: games are now matched in date order on points and free throws. False field-goal differences fell from 8,174 to 846.
- Round 2, the 20 above: all 20 pairings are correct. All 15 rulings are confirmed (7 BDL wrong, 8 data.bin wrong). The five that could not be settled here (16 to 20) are all data.bin errors according to Basketball-Reference, so the "can't be settled" pile probably leans the same way.

The table picks rare cases on purpose (7 BDL errors out of 20). It does not show how often each source is wrong. Section d) does.

## Full lists

Team codes are franchises (SAC in 1955 = Rochester Royals); see `team-map.json`. "no lines" = BDL lists the game but has no player lines for it.

<details><summary>1953-54: 1 games missing from BDL</summary>

date unknown ATL-BAL

</details>
<details><summary>1985-86: 1 games missing from BDL</summary>

1986-05-03 MIL-PHI (no lines)

</details>

<details><summary>9 games in BDL that data.bin does not have</summary>

1947-12-03 BAL@GSW; 1948-03-23 WSC@CHS; 1948-03-25 BAL@CHS; 1950-03-20 CHS@DET; 1950-03-21 LAL@SAC; 1956-03-15 NYK@PHI; 1956-03-16 LAL@ATL; 1957-03-14 DET@ATL; 1957-03-16 LAL@ATL

</details>
