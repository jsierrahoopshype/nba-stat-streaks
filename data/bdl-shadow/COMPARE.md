# Ball Don't Lie shadow test: 2026-27 regular season

Generated 2026-12-16 17:39 UTC. Side experiment only: the live Stat Streaks page and pipeline do not read anything in this folder.

## Sources

- **Ball Don't Lie**: `GET /v1/stats?seasons[]=2026` (2026-27 is written as its start year, 2026), fetched 2026-12-16T17:36:51Z. 12023 rows returned, 12023 kept (final, non-playoff games; dropped 0 postseason and 0 not-final rows).
- **Live pipeline**: `https://jsierrahoopshype.github.io/nba-editorial-bots/data/player_games_2026-27.csv` (what `fetch_nightly.py` reads), regular-season rows: 8436.
- Compared over games dated up to **2026-12-15** (live file through 2026-12-15, BDL through 2026-12-15). Games after that date are left out of the missing lists (live: 0, BDL: 0).

## Fetch time

- 121 API calls (100 rows each), **26.0 minutes** (1560.2 s), at one call every 13 s for the trial's 5 requests/minute.
- At ALL-STAR (60/min) the same pull would take about 2.0 min; a nightly update needs only 1 to 3 calls (`dates[]=` last night).

## Summary

| | Count |
|---|---|
| Games in the live file (to 2026-12-15) | 382 |
| Games in BDL (to 2026-12-15) | 383 |
| Games matched | 382 |
| Player-games in the live file (to 2026-12-15) | 8436 |
| Player-games matched | 8436 |
| Player-games where all 7 stats match exactly | **8336 (98.81%)** |
| Player-games with at least one difference | 100 |
| Live player-games with no BDL line (played minutes) | 0 |
| BDL player-games with no live line (played minutes) | 0 |
| Zero-minute lines on one side only (ignored): live / BDL | 0 / 3553 |

Differences by stat:

| Stat | Player-games that differ |
|---|---|
| points | 2 |
| rebounds | 36 |
| assists | 20 |
| steals | 29 |
| blocks | 12 |
| 3PM | 0 |
| minutes | 8 |

Minutes: the live file has whole minutes. 8435 of 8436 matched BDL lines had seconds. Truncating BDL seconds matches 8428, rounding matches 4251; this report uses **truncation**.

Of the 99 differences in counting stats, **68** are teammate credit swaps: in the same game the same stat moves by the same amount from one teammate to another (for example a steal credited to a different player). That pattern usually means one source has an official stat correction the other does not. This test cannot tell which source is the corrected one.

Players matched under different names (8), which an id map would need:

| Live name | BDL name | Team | Games |
|---|---|---|---|
| Ace Bailey | Airious Bailey | UTA | 27 |
| Alex Sarr | Alexandre Sarr | WAS | 25 |
| Bones Hyland | Nah'Shon Hyland | MIN | 27 |
| Bub Carrington | Carlton Carrington | WAS | 20 |
| Cam Johnson | Cameron Johnson | DEN | 1 |
| David Jones Garcia | David Jones | SAS | 7 |
| Nic Claxton | Nicolas Claxton | CHI | 15 |
| Yang Hansen | Hansen Yang | POR | 11 |

## Every mismatch (107)

| Game | Player | Team | Stat | Live | BDL |
|---|---|---|---|---|---|
| 2026-10-21 CHA @ BKN | Day'Ron Sharpe | BKN | steals | 0 | 1 |
| 2026-10-21 CHA @ BKN | Keon Ellis | BKN | steals | 2 | 1 |
| 2026-10-21 MIN @ MIA | Anthony Edwards | MIN | minutes | 32 | 33 (raw '33:24') |
| 2026-10-21 MIN @ MIA | Joan Beringer | MIN | minutes | 13 | 14 (raw '14:13') |
| 2026-10-21 MIN @ MIA | Rudy Gobert | MIN | minutes | 33 | 32 (raw '32:48') |
| 2026-10-21 ATL @ ORL | Desmond Bane | ORL | steals | 3 | 2 |
| 2026-10-21 ATL @ ORL | Wendell Carter Jr. | ORL | steals | 1 | 2 |
| 2026-10-21 PHX @ POR | Jamaree Bouyea | PHX | rebounds | 2 | 1 |
| 2026-10-21 PHX @ POR | Ryan Dunn | PHX | rebounds | 2 | 3 |
| 2026-10-21 CHI @ TOR | Norman Powell | CHI | steals | 1 | 2 |
| 2026-10-21 CHI @ TOR | Tobe Awaka | CHI | steals | 1 | 0 |
| 2026-10-22 DEN @ OKC | Ajay Mitchell | OKC | steals | 5 | 4 |
| 2026-10-22 DEN @ OKC | Alpha Diallo | DEN | assists | 3 | 2 |
| 2026-10-22 DEN @ OKC | Bryce Hopkins | DEN | rebounds | 1 | 2 |
| 2026-10-22 DEN @ OKC | Cason Wallace | OKC | rebounds | 1 | 2 |
| 2026-10-22 DEN @ OKC | DaRon Holmes II | DEN | rebounds | 1 | 0 |
| 2026-10-22 DEN @ OKC | Jalen Williams | OKC | steals | 0 | 1 |
| 2026-10-22 DEN @ OKC | Jaylin Williams | OKC | rebounds | 7 | 6 |
| 2026-10-22 DEN @ OKC | Marvin Bagley III | DEN | assists | 1 | 2 |
| 2026-10-23 ATL @ CHA | CJ McCollum | ATL | assists | 2 | 1 |
| 2026-10-23 ATL @ CHA | Dyson Daniels | ATL | assists | 4 | 5 |
| 2026-10-23 MEM @ GSW | Draymond Green | GSW | rebounds | 4 | 5 |
| 2026-10-23 MEM @ GSW | Stephen Curry | GSW | rebounds | 3 | 2 |
| 2026-10-23 LAC @ LAL | Kris Dunn | LAC | rebounds | 4 | 5 |
| 2026-10-23 POR @ SAC | De'Andre Hunter | SAC | minutes | 26 | 24 (raw '24:46') |
| 2026-10-23 POR @ SAC | Deni Avdija | POR | minutes | 39 | 37 (raw '37:39') |
| 2026-10-23 POR @ SAC | Deni Avdija | POR | rebounds | 6 | 7 |
| 2026-10-23 POR @ SAC | Donovan Clingan | POR | blocks | 2 | 3 |
| 2026-10-23 POR @ SAC | Donovan Clingan | POR | minutes | 19 | 20 (raw '20:31') |
| 2026-10-23 POR @ SAC | Donovan Clingan | POR | rebounds | 10 | 11 |
| 2026-10-23 POR @ SAC | Jrue Holiday | POR | rebounds | 2 | 1 |
| 2026-10-23 POR @ SAC | Precious Achiuwa | SAC | minutes | 24 | 26 (raw '26:03') |
| 2026-10-23 POR @ SAC | Toumani Camara | POR | rebounds | 3 | 2 |
| 2026-10-23 HOU @ SAS | Jabari Smith Jr. | HOU | steals | 1 | 2 |
| 2026-10-23 HOU @ SAS | Kevin Durant | HOU | assists | 6 | 5 |
| 2026-10-23 HOU @ SAS | Steven Adams | HOU | steals | 1 | 0 |
| 2026-10-24 MIA @ CHA | Dennis Schröder | CHA | assists | 4 | 5 |
| 2026-10-24 MIA @ CHA | Moussa Diabaté | CHA | assists | 2 | 1 |
| 2026-10-24 WAS @ CHI | Anthony Davis | WAS | assists | 4 | 5 |
| 2026-10-24 WAS @ CHI | Kyshawn George | WAS | assists | 5 | 4 |
| 2026-10-25 DET @ PHI | Paul Reed | DET | blocks | 3 | 2 |
| 2026-10-25 MEM @ SAC | Cam Spencer | MEM | steals | 0 | 1 |
| 2026-10-25 MEM @ SAC | Cameron Boozer | MEM | points | 16 | 14 |
| 2026-10-25 MEM @ SAC | Cedric Coward | MEM | assists | 2 | 1 |
| 2026-10-25 MEM @ SAC | Cedric Coward | MEM | points | 15 | 17 |
| 2026-10-25 MEM @ SAC | De'Andre Hunter | SAC | rebounds | 6 | 5 |
| 2026-10-25 MEM @ SAC | Isaiah Stewart | MEM | steals | 1 | 0 |
| 2026-10-25 MEM @ SAC | Jaylen Wells | MEM | rebounds | 5 | 7 |
| 2026-10-25 MEM @ SAC | Jerami Grant | MEM | blocks | 2 | 3 |
| 2026-10-25 MEM @ SAC | Jerami Grant | MEM | rebounds | 5 | 6 |
| 2026-10-25 MEM @ SAC | Jerami Grant | MEM | steals | 1 | 0 |
| 2026-10-25 MEM @ SAC | Malik Monk | SAC | rebounds | 1 | 2 |
| 2026-10-25 MEM @ SAC | Scotty Pippen Jr. | MEM | rebounds | 2 | 1 |
| 2026-10-25 MEM @ SAC | Ty Jerome | MEM | assists | 6 | 7 |
| 2026-10-26 CHI @ BOS | Jaylin Sellers | CHI | steals | 0 | 1 |
| 2026-10-26 CHI @ BOS | Noa Essengue | CHI | steals | 1 | 0 |
| 2026-10-26 ATL @ HOU | Fred VanVleet | HOU | rebounds | 4 | 3 |
| 2026-10-26 ATL @ HOU | Tari Eason | HOU | rebounds | 8 | 9 |
| 2026-10-28 GSW @ MIN | Jaden McDaniels | MIN | rebounds | 7 | 6 |
| 2026-10-28 GSW @ MIN | Jonathan Kuminga | MIN | rebounds | 3 | 4 |
| 2026-11-02 UTA @ SAS | Brice Sensabaugh | UTA | assists | 1 | 2 |
| 2026-11-02 UTA @ SAS | Darryn Peterson | UTA | assists | 6 | 5 |
| 2026-11-04 MIN @ HOU | Rudy Gobert | MIN | steals | 1 | 0 |
| 2026-11-07 SAS @ POR | Victor Wembanyama | SAS | blocks | 1 | 2 |
| 2026-11-08 BOS @ MIL | Kyle Kuzma | MIL | blocks | 2 | 1 |
| 2026-11-08 BOS @ MIL | Mitchell Robinson | BOS | steals | 4 | 5 |
| 2026-11-08 BOS @ MIL | Myles Turner | MIL | rebounds | 5 | 6 |
| 2026-11-08 BOS @ MIL | Neemias Queta | BOS | rebounds | 9 | 8 |
| 2026-11-08 BOS @ MIL | Payton Pritchard | BOS | steals | 1 | 0 |
| 2026-11-08 BOS @ MIL | Ryan Rollins | MIL | rebounds | 5 | 4 |
| 2026-11-08 UTA @ MIN | Isaiah Collier | UTA | assists | 2 | 3 |
| 2026-11-08 UTA @ MIN | Kyle Filipowski | UTA | assists | 1 | 0 |
| 2026-11-09 DEN @ HOU | Alperen Sengun | HOU | rebounds | 12 | 11 |
| 2026-11-09 SAS @ PHX | Khaman Maluach | PHX | blocks | 1 | 0 |
| 2026-11-09 SAS @ PHX | Stephon Castle | SAS | rebounds | 8 | 7 |
| 2026-11-09 SAS @ PHX | Victor Wembanyama | SAS | blocks | 9 | 8 |
| 2026-11-10 BOS @ PHI | Hugo González | BOS | rebounds | 2 | 3 |
| 2026-11-10 BOS @ PHI | Sam Hauser | BOS | rebounds | 5 | 4 |
| 2026-11-16 GSW @ NOP | AJ Johnson | NOP | assists | 1 | 0 |
| 2026-11-16 GSW @ NOP | Brandin Podziemski | GSW | blocks | 1 | 2 |
| 2026-11-16 GSW @ NOP | Jaron Pierre Jr. | NOP | rebounds | 3 | 4 |
| 2026-11-16 GSW @ NOP | Jaron Pierre Jr. | NOP | steals | 1 | 0 |
| 2026-11-16 GSW @ NOP | Malik Dia | NOP | assists | 0 | 1 |
| 2026-11-20 PHX @ UTA | Brice Sensabaugh | UTA | minutes | 25 | 26 (raw '26:02') |
| 2026-11-21 NOP @ SAS | Devin Vassell | SAS | rebounds | 4 | 3 |
| 2026-11-21 NOP @ SAS | Yves Missi | NOP | rebounds | 14 | 13 |
| 2026-11-22 DET @ ATL | Ausar Thompson | DET | rebounds | 11 | 12 |
| 2026-11-22 DET @ ATL | Daniss Jenkins | DET | rebounds | 5 | 4 |
| 2026-11-22 DET @ ATL | Dyson Daniels | ATL | blocks | 3 | 2 |
| 2026-11-23 CLE @ CHI | Tre Jones | CHI | blocks | 1 | 0 |
| 2026-11-23 OKC @ IND | Braden Smith | IND | steals | 1 | 0 |
| 2026-11-23 OKC @ IND | Kelly Oubre Jr. | IND | steals | 0 | 1 |
| 2026-11-30 BOS @ DAL | Santi Aldama | DAL | blocks | 0 | 1 |
| 2026-11-30 BOS @ DAL | Walter Clayton Jr. | DAL | assists | 3 | 4 |
| 2026-11-30 SAS @ MIL | Carter Bryant | SAS | rebounds | 4 | 5 |
| 2026-12-01 UTA @ GSW | Charles Bassey | GSW | steals | 2 | 1 |
| 2026-12-01 UTA @ GSW | Draymond Green | GSW | steals | 3 | 4 |
| 2026-12-01 MEM @ PHI | Dominick Barlow | PHI | steals | 3 | 2 |
| 2026-12-01 MEM @ PHI | VJ Edgecombe | PHI | steals | 1 | 2 |
| 2026-12-10 POR @ DAL | Daniel Gafford | DAL | steals | 3 | 4 |
| 2026-12-10 POR @ DAL | P.J. Washington | DAL | steals | 2 | 1 |
| 2026-12-10 TOR @ MIL | Jakob Poeltl | TOR | steals | 1 | 2 |
| 2026-12-10 TOR @ MIL | Jamal Shead | TOR | steals | 1 | 0 |
| 2026-12-10 CHI @ ORL | Wendell Carter Jr. | ORL | blocks | 2 | 1 |
| 2026-12-10 IND @ WAS | Andrew Nembhard | IND | rebounds | 3 | 4 |
| 2026-12-10 IND @ WAS | Anthony Davis | WAS | assists | 7 | 6 |
| 2026-12-10 IND @ WAS | Kyshawn George | WAS | assists | 2 | 3 |

## Games missing on one side

In the live file but not BDL (0): none

In BDL but not the live file (1): 2026-12-11 SAS @ BOS

See "Missing games, checked against the schedule" below for what the BDL-only game is.

## Players missing on one side (in matched games)

Live line with no BDL line (0):

None.

BDL line (with minutes) with no live line (0):

None.

## Missing games, checked against the schedule

Reference: **ESPN public API (cross-check, not official)**. (cdn.nba.com schedule refused (HTTP 403).)

cdn.nba.com refuses requests from GitHub's runners, so this uses ESPN's public scoreboard as a stand-in. ESPN files the NBA Cup final as a regular-season game; it is excluded here because the NBA does not count it in regular-season stats.

Final games from 2026-10-20 through 2026-12-15 that count in regular-season stats: **382**. The live file has 382.

**Counting games the live data is missing: 0**.

BDL-only game **2026-12-11 SAS @ BOS**: a real game (id 401909456, label "NBA Cup Championship", final). Counts in regular-season stats: **no**. The live data is right to leave it out. BDL's default `/v1/stats` season pull includes it (with `postseason: false`), so a pipeline built on BDL would have to drop it, for example with `season_type=regular`.

## 10 mismatches checked against a reference box score

Reference: **ESPN public API (cross-check, not official)**. Ten of the mismatched player-games (a fixed number per stat, spread evenly across the season). Minutes: the live file has whole minutes. Against the official feed (mm:ss) the live value must equal the whole minutes and BDL must match to the second; ESPN shows rounded whole minutes, so there BDL's minutes are rounded before comparing.

ESPN is not the official record and can itself lag or lead an NBA stat correction, so treat this as a pointer, not a verdict.

| Game | Player | Stat | Live | BDL | Reference | Matches reference |
|---|---|---|---|---|---|---|
| 2026-10-25 MEM @ SAC | Cameron Boozer | points | 16 | 14 | 14 | **BDL** |
| 2026-10-25 MEM @ SAC | Cedric Coward | points | 15 | 17 | 17 | **BDL** |
| 2026-10-21 MIN @ MIA | Anthony Edwards | minutes | 32 | 33:24 | 33 | **BDL** |
| 2026-11-20 PHX @ UTA | Brice Sensabaugh | minutes | 25 | 26:02 | 26 | **BDL** |
| 2026-10-21 PHX @ POR | Jamaree Bouyea | rebounds | 2 | 1 | 1 | **BDL** |
| 2026-12-10 IND @ WAS | Andrew Nembhard | rebounds | 3 | 4 | 4 | **BDL** |
| 2026-10-21 CHA @ BKN | Day'Ron Sharpe | steals | 0 | 1 | 1 | **BDL** |
| 2026-12-10 TOR @ MIL | Jamal Shead | steals | 1 | 0 | 0 | **BDL** |
| 2026-10-25 MEM @ SAC | Ty Jerome | assists | 6 | 7 | 7 | **BDL** |
| 2026-11-09 SAS @ PHX | Victor Wembanyama | blocks | 9 | 8 | 8 | **BDL** |

Result: BDL 10.

## Could the historical streaks and droughts come from Ball Don't Lie?

History probe: one call (first 100 rows) per sample season, fetched 2026-12-16T17:36:51Z. "Filled" = rows where the field is present; "non-zero" = rows where it is above zero (a 0 in an old season usually means not recorded).

| Season | Rows | Dates in sample | MIN filled / non-zero | PTS non-zero | REB non-zero | AST non-zero | STL non-zero | BLK non-zero | 3PM non-zero |
|---|---|---|---|---|---|---|---|---|---|
| 1946-47 | 100 | 1947-03-29 to 1947-03-31 | 100 / 0 | 93 | 0 | 0 | 0 | 0 | 0 |
| 1955-56 | 100 | 1956-03-13 to 1956-03-16 | 100 / 24 | 94 | 35 | 48 | 0 | 0 | 0 |
| 1965-66 | 100 | 1966-03-19 to 1966-03-22 | 100 / 79 | 96 | 90 | 53 | 0 | 0 | 0 |
| 1973-74 | 100 | 1974-03-27 to 1974-05-12 | 100 / 100 | 91 | 91 | 77 | 30 | 12 | 0 |
| 1979-80 | 100 | 1979-10-17 to 1979-10-18 | 100 / 100 | 92 | 89 | 77 | 18 | 11 | 5 |
| 1985-86 | 100 | 1985-10-25 to 1985-10-25 | 100 / 100 | 91 | 92 | 76 | 62 | 29 | 7 |
| 1996-97 | 100 | 1996-11-01 to 1997-03-07 | 56 / 56 | 51 | 51 | 37 | 34 | 17 | 19 |
| 2005-06 | 100 | 2005-11-01 to 2005-11-02 | 88 / 88 | 78 | 80 | 59 | 43 | 28 | 27 |
| 2015-16 | 100 | 2015-10-27 to 2015-12-26 | 68 / 68 | 60 | 59 | 49 | 35 | 21 | 29 |
| 2024-25 | 100 | 2024-10-22 to 2024-10-23 | 100 / 64 | 56 | 56 | 49 | 27 | 17 | 34 |

- Player box scores came back for the earliest sample season with rows: **1946-47** (10 of 10 sample seasons returned rows).
- First sample season with non-zero values: points 1946-47, rebounds 1955-56, assists 1955-56, minutes 1955-56, steals 1973-74, blocks 1973-74, 3PM 1979-80. (The NBA started recording steals and blocks in 1973-74 and the 3-point line in 1979-80, so empty values before then are expected from any source.)
- Each sample page covered only a few days of its season, so this shows box scores exist for every sampled season, not that every game is there. Old seasons in BDL list a 0 where a stat was not recorded, so a 0 cannot be told apart from a real zero without the year rules above.
- A full historical pull is big: the current history file has about 1.6 million player lines, and BDL returns 1.43x as many rows as the live file this season (it adds zero-minute bench rows), so roughly 23,000 calls: about 3.2 days at the trial's 5/minute, about 6.4 hours at ALL-STAR's 60/minute. Not doable inside this trial.

What would still have to come from elsewhere even if BDL covers the box scores:

- **NBA.com player and game ids.** BDL uses its own ids. Player pages, headshots and the existing `history/` files are keyed on NBA personId and gameId, so a BDL-to-NBA id map is needed (name + team + date matching, as this script does, with manual fixes for name clashes).
- **DNP / inactive reasons.** The docs say BDL stats "do not include participation-status classifications such as DNP, inactive, or did not dress". The current history file has a `comment` column for this; streak rules that care about games missed versus games played need it.
- **Nationality, birthplace, birthday** (`nationalities.csv.gz`, Alberto's file) and country (`Players.csv.gz`): BDL players have a `country` field but nothing like the full compilation.
- **Game type flags**: NBA Cup knockout games and play-in games need to be told apart from regular season; BDL has `season_type` (`ist`, `playin`) as a filter, which should work but was not tested here.
- **Seconds-level minutes** are not guaranteed (docs: some records have whole minutes only).

Bottom line: BDL could plausibly replace the Kaggle box-score extract for the stat values, but the id mapping and DNP context would still need the current sources, so it is a re-platforming job, not a drop-in swap.

