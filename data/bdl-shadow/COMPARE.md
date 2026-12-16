# Ball Don't Lie shadow test: 2026-27 regular season

Generated 2026-12-16 14:46 UTC. Side experiment only: the live Stat Streaks page and pipeline do not read anything in this folder.

## Sources

- **Ball Don't Lie**: `GET /v1/stats?seasons[]=2026` (2026-27 is written as its start year, 2026), fetched 2026-12-16T14:44:45Z. 12023 rows returned, 12023 kept (final, non-playoff games; dropped 0 postseason and 0 not-final rows).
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
| Player-games matched | 8371 |
| Player-games where all 7 stats match exactly | **8271 (98.81%)** |
| Player-games with at least one difference | 100 |
| Live player-games with no BDL line (played minutes) | 65 |
| BDL player-games with no live line (played minutes) | 65 |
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

Minutes: the live file has whole minutes. 8370 of 8371 matched BDL lines had seconds. Truncating BDL seconds matches 8363, rounding matches 4222; this report uses **truncation**.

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

## Players missing on one side (in matched games)

Live line with no BDL line (65):

| Game | Player | Team | MIN | PTS |
|---|---|---|---|---|
| 2026-10-20 OKC @ SAS | David Jones Garcia | SAS | 1 | 2 |
| 2026-10-21 MIN @ MIA | Bones Hyland | MIN | 3 | 3 |
| 2026-10-21 PHX @ POR | Yang Hansen | POR | 12 | 5 |
| 2026-10-21 MIL @ WAS | Bub Carrington | WAS | 18 | 10 |
| 2026-10-23 MIN @ ORL | Bones Hyland | MIN | 7 | 3 |
| 2026-10-23 TOR @ WAS | Bub Carrington | WAS | 11 | 3 |
| 2026-10-24 WAS @ CHI | Bub Carrington | WAS | 20 | 9 |
| 2026-10-25 TOR @ MIN | Bones Hyland | MIN | 15 | 3 |
| 2026-10-26 WAS @ CHA | Bub Carrington | WAS | 28 | 6 |
| 2026-10-26 MIN @ CLE | Bones Hyland | MIN | 4 | 0 |
| 2026-10-28 WAS @ CLE | Bub Carrington | WAS | 20 | 3 |
| 2026-10-28 GSW @ MIN | Bones Hyland | MIN | 16 | 13 |
| 2026-10-29 MEM @ POR | Yang Hansen | POR | 4 | 3 |
| 2026-10-30 LAC @ MIN | Bones Hyland | MIN | 20 | 19 |
| 2026-10-30 CHA @ WAS | Bub Carrington | WAS | 19 | 9 |
| 2026-10-31 MIN @ SAS | Bones Hyland | MIN | 13 | 6 |
| 2026-10-31 POR @ UTA | Yang Hansen | POR | 13 | 6 |
| 2026-11-02 MIL @ MIN | Bones Hyland | MIN | 14 | 10 |
| 2026-11-02 WAS @ ORL | Bub Carrington | WAS | 18 | 3 |
| 2026-11-04 MIN @ HOU | Bones Hyland | MIN | 15 | 19 |
| 2026-11-04 POR @ PHX | Yang Hansen | POR | 1 | 0 |
| 2026-11-04 ATL @ WAS | Bub Carrington | WAS | 19 | 0 |
| 2026-11-06 WAS @ ATL | Bub Carrington | WAS | 14 | 5 |
| 2026-11-06 POR @ LAL | Yang Hansen | POR | 3 | 2 |
| 2026-11-06 MIN @ NOP | Bones Hyland | MIN | 9 | 4 |
| 2026-11-06 SAS @ SAC | David Jones Garcia | SAS | 3 | 0 |
| 2026-11-07 WAS @ OKC | Bub Carrington | WAS | 21 | 9 |
| 2026-11-07 SAS @ POR | Yang Hansen | POR | 26 | 12 |
| 2026-11-08 UTA @ MIN | Bones Hyland | MIN | 13 | 14 |
| 2026-11-09 WAS @ DET | Bub Carrington | WAS | 19 | 4 |
| 2026-11-09 SAS @ PHX | David Jones Garcia | SAS | 7 | 2 |
| 2026-11-10 OKC @ POR | Yang Hansen | POR | 4 | 0 |
| 2026-11-11 SAS @ CHI | David Jones Garcia | SAS | 2 | 0 |
| 2026-11-11 WAS @ IND | Bub Carrington | WAS | 10 | 0 |
| 2026-11-12 DAL @ MIN | Bones Hyland | MIN | 22 | 24 |
| 2026-11-12 DET @ WAS | Bub Carrington | WAS | 15 | 2 |
| 2026-11-14 CHI @ MIN | Bones Hyland | MIN | 21 | 12 |
| 2026-11-15 HOU @ WAS | Bub Carrington | WAS | 22 | 11 |
| 2026-11-16 POR @ MIN | Bones Hyland | MIN | 12 | 5 |
| 2026-11-16 POR @ MIN | Yang Hansen | POR | 7 | 0 |
| 2026-11-16 MEM @ WAS | Bub Carrington | WAS | 2 | 0 |
| 2026-11-17 POR @ MIN | Bones Hyland | MIN | 16 | 13 |
| 2026-11-19 POR @ MIL | Yang Hansen | POR | 12 | 2 |
| 2026-11-19 NYK @ MIN | Bones Hyland | MIN | 15 | 6 |
| 2026-11-20 WAS @ CHI | Bub Carrington | WAS | 5 | 3 |
| 2026-11-21 MEM @ MIN | Bones Hyland | MIN | 15 | 7 |
| 2026-11-21 NOP @ SAS | David Jones Garcia | SAS | 3 | 0 |
| 2026-11-22 ORL @ WAS | Bub Carrington | WAS | 3 | 0 |
| 2026-11-23 BKN @ MIN | Bones Hyland | MIN | 15 | 14 |
| 2026-11-23 POR @ PHI | Yang Hansen | POR | 2 | 2 |
| 2026-11-23 SAS @ SAC | David Jones Garcia | SAS | 1 | 2 |
| 2026-11-24 BOS @ WAS | Bub Carrington | WAS | 6 | 0 |
| 2026-11-25 MIN @ OKC | Bones Hyland | MIN | 16 | 9 |
| 2026-11-25 SAS @ POR | Yang Hansen | POR | 4 | 0 |
| 2026-11-27 MEM @ MIN | Bones Hyland | MIN | 27 | 16 |
| 2026-11-28 ORL @ WAS | Bub Carrington | WAS | 13 | 0 |
| 2026-11-29 MIN @ SAC | Bones Hyland | MIN | 23 | 15 |
| 2026-12-01 MIN @ POR | Bones Hyland | MIN | 22 | 16 |
| 2026-12-02 MIN @ LAC | Bones Hyland | MIN | 25 | 32 |
| 2026-12-06 LAC @ MIN | Bones Hyland | MIN | 27 | 17 |
| 2026-12-08 SAS @ MEM | David Jones Garcia | SAS | 1 | 0 |
| 2026-12-10 MIN @ SAC | Bones Hyland | MIN | 24 | 21 |
| 2026-12-12 MIN @ PHX | Bones Hyland | MIN | 33 | 28 |
| 2026-12-14 WAS @ BOS | Bub Carrington | WAS | 16 | 5 |
| 2026-12-14 MIN @ UTA | Bones Hyland | MIN | 25 | 20 |

BDL line (with minutes) with no live line (65):

| Game | Player | Team | MIN | PTS |
|---|---|---|---|---|
| 2026-10-20 OKC @ SAS | David Jones | SAS | 1:14 | 2 |
| 2026-10-21 MIN @ MIA | Nah'Shon Hyland | MIN | 3:51 | 3 |
| 2026-10-21 PHX @ POR | Hansen Yang | POR | 12:00 | 5 |
| 2026-10-21 MIL @ WAS | Carlton Carrington | WAS | 18:30 | 10 |
| 2026-10-23 MIN @ ORL | Nah'Shon Hyland | MIN | 7:53 | 3 |
| 2026-10-23 TOR @ WAS | Carlton Carrington | WAS | 11:01 | 3 |
| 2026-10-24 WAS @ CHI | Carlton Carrington | WAS | 20:54 | 9 |
| 2026-10-25 TOR @ MIN | Nah'Shon Hyland | MIN | 15:05 | 3 |
| 2026-10-26 WAS @ CHA | Carlton Carrington | WAS | 28:01 | 6 |
| 2026-10-26 MIN @ CLE | Nah'Shon Hyland | MIN | 4:45 | 0 |
| 2026-10-28 WAS @ CLE | Carlton Carrington | WAS | 20:15 | 3 |
| 2026-10-28 GSW @ MIN | Nah'Shon Hyland | MIN | 16:22 | 13 |
| 2026-10-29 MEM @ POR | Hansen Yang | POR | 4:32 | 3 |
| 2026-10-30 LAC @ MIN | Nah'Shon Hyland | MIN | 20:11 | 19 |
| 2026-10-30 CHA @ WAS | Carlton Carrington | WAS | 19:40 | 9 |
| 2026-10-31 MIN @ SAS | Nah'Shon Hyland | MIN | 13:47 | 6 |
| 2026-10-31 POR @ UTA | Hansen Yang | POR | 13:14 | 6 |
| 2026-11-02 MIL @ MIN | Nah'Shon Hyland | MIN | 14:12 | 10 |
| 2026-11-02 WAS @ ORL | Carlton Carrington | WAS | 18:39 | 3 |
| 2026-11-04 MIN @ HOU | Nah'Shon Hyland | MIN | 15:42 | 19 |
| 2026-11-04 POR @ PHX | Hansen Yang | POR | 1:52 | 0 |
| 2026-11-04 ATL @ WAS | Carlton Carrington | WAS | 19:25 | 0 |
| 2026-11-06 WAS @ ATL | Carlton Carrington | WAS | 14:50 | 5 |
| 2026-11-06 POR @ LAL | Hansen Yang | POR | 3:00 | 2 |
| 2026-11-06 MIN @ NOP | Nah'Shon Hyland | MIN | 9:55 | 4 |
| 2026-11-06 SAS @ SAC | David Jones | SAS | 3:17 | 0 |
| 2026-11-07 WAS @ OKC | Carlton Carrington | WAS | 21:15 | 9 |
| 2026-11-07 SAS @ POR | Hansen Yang | POR | 26:09 | 12 |
| 2026-11-08 UTA @ MIN | Nah'Shon Hyland | MIN | 13:05 | 14 |
| 2026-11-09 WAS @ DET | Carlton Carrington | WAS | 19:13 | 4 |
| 2026-11-09 SAS @ PHX | David Jones | SAS | 7:53 | 2 |
| 2026-11-10 OKC @ POR | Hansen Yang | POR | 4:34 | 0 |
| 2026-11-11 SAS @ CHI | David Jones | SAS | 2:03 | 0 |
| 2026-11-11 WAS @ IND | Carlton Carrington | WAS | 10:04 | 0 |
| 2026-11-12 DAL @ MIN | Nah'Shon Hyland | MIN | 22:41 | 24 |
| 2026-11-12 DET @ WAS | Carlton Carrington | WAS | 15:46 | 2 |
| 2026-11-14 CHI @ MIN | Nah'Shon Hyland | MIN | 21:18 | 12 |
| 2026-11-15 HOU @ WAS | Carlton Carrington | WAS | 22:49 | 11 |
| 2026-11-16 POR @ MIN | Nah'Shon Hyland | MIN | 12:31 | 5 |
| 2026-11-16 POR @ MIN | Hansen Yang | POR | 7:28 | 0 |
| 2026-11-16 MEM @ WAS | Carlton Carrington | WAS | 2:12 | 0 |
| 2026-11-17 POR @ MIN | Nah'Shon Hyland | MIN | 16:43 | 13 |
| 2026-11-19 POR @ MIL | Hansen Yang | POR | 12:07 | 2 |
| 2026-11-19 NYK @ MIN | Nah'Shon Hyland | MIN | 15:07 | 6 |
| 2026-11-20 WAS @ CHI | Carlton Carrington | WAS | 5:46 | 3 |
| 2026-11-21 MEM @ MIN | Nah'Shon Hyland | MIN | 15:48 | 7 |
| 2026-11-21 NOP @ SAS | David Jones | SAS | 3:34 | 0 |
| 2026-11-22 ORL @ WAS | Carlton Carrington | WAS | 3:19 | 0 |
| 2026-11-23 BKN @ MIN | Nah'Shon Hyland | MIN | 15:36 | 14 |
| 2026-11-23 POR @ PHI | Hansen Yang | POR | 2:51 | 2 |
| 2026-11-23 SAS @ SAC | David Jones | SAS | 1:59 | 2 |
| 2026-11-24 BOS @ WAS | Carlton Carrington | WAS | 6:50 | 0 |
| 2026-11-25 MIN @ OKC | Nah'Shon Hyland | MIN | 16:32 | 9 |
| 2026-11-25 SAS @ POR | Hansen Yang | POR | 4:30 | 0 |
| 2026-11-27 MEM @ MIN | Nah'Shon Hyland | MIN | 27:51 | 16 |
| 2026-11-28 ORL @ WAS | Carlton Carrington | WAS | 13:57 | 0 |
| 2026-11-29 MIN @ SAC | Nah'Shon Hyland | MIN | 23:45 | 15 |
| 2026-12-01 MIN @ POR | Nah'Shon Hyland | MIN | 22:00 | 16 |
| 2026-12-02 MIN @ LAC | Nah'Shon Hyland | MIN | 25:25 | 32 |
| 2026-12-06 LAC @ MIN | Nah'Shon Hyland | MIN | 27:57 | 17 |
| 2026-12-08 SAS @ MEM | David Jones | SAS | 1:27 | 0 |
| 2026-12-10 MIN @ SAC | Nah'Shon Hyland | MIN | 24:56 | 21 |
| 2026-12-12 MIN @ PHX | Nah'Shon Hyland | MIN | 33:47 | 28 |
| 2026-12-14 WAS @ BOS | Carlton Carrington | WAS | 16:31 | 5 |
| 2026-12-14 MIN @ UTA | Nah'Shon Hyland | MIN | 25:03 | 20 |

## Could the historical streaks and droughts come from Ball Don't Lie?

History probe: one call (first 100 rows) per sample season, fetched 2026-12-16T14:44:45Z. "Filled" = rows where the field is present; "non-zero" = rows where it is above zero (a 0 in an old season usually means not recorded).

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
- First sample season with non-zero values: minutes 1955-56, steals 1973-74, blocks 1973-74, 3PM 1979-80. (The NBA started recording steals and blocks in 1973-74 and the 3-point line in 1979-80, so empty values before then are expected from any source.)
- This is a 10-call sample (first 100 rows of each season), not a full audit: a full historical pull would be roughly 1.6 million rows (the size of the current history file), about 16,000 calls: over 2 days at the trial's 5/minute or about 4.5 hours at ALL-STAR's 60/minute.

What would still have to come from elsewhere even if BDL covers the box scores:

- **NBA.com player and game ids.** BDL uses its own ids. Player pages, headshots and the existing `history/` files are keyed on NBA personId and gameId, so a BDL-to-NBA id map is needed (name + team + date matching, as this script does, with manual fixes for name clashes).
- **DNP / inactive reasons.** The docs say BDL stats "do not include participation-status classifications such as DNP, inactive, or did not dress". The current history file has a `comment` column for this; streak rules that care about games missed versus games played need it.
- **Nationality, birthplace, birthday** (`nationalities.csv.gz`, Alberto's file) and country (`Players.csv.gz`): BDL players have a `country` field but nothing like the full compilation.
- **Game type flags**: NBA Cup knockout games and play-in games need to be told apart from regular season; BDL has `season_type` (`ist`, `playin`) as a filter, which should work but was not tested here.
- **Seconds-level minutes** are not guaranteed (docs: some records have whole minutes only).

Bottom line: BDL could plausibly replace the Kaggle box-score extract for the stat values, but the id mapping and DNP context would still need the current sources, so it is a re-platforming job, not a drop-in swap.

