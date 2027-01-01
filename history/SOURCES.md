# Sources of the files in `history/`

| File | Source | Terms |
|---|---|---|
| `games/<season>.csv.gz` | Every box score from 1946-47 to 2025-26: [aderoa/nba-boxscores](https://github.com/aderoa/nba-boxscores), checked line by line against Ball Don't Lie on Dec. 31, 2026, and corrected where official season totals prove it (copied on Jan. 1, 2027 from nba-head-to-head, `data/history/`, whose `BDL.md` has the table per season). An empty cell is a stat nobody kept | See nba-head-to-head's `SOURCE.md` |
| `names.csv.gz` | The name each player's page address was made from, so no address changes | Own |
| `Players.csv.gz` | Kaggle, eoinamoore/historical-nba-data-and-player-box-scores (`Players.csv`): personId, names, country | CC0 |
| `nationalities.csv.gz` | Alberto (HoopsMatic), own compilation | Approved for use on HoopsMatic |
| `PlayerStatistics_hist.csv.gz`, `patch_missing_games.csv.gz` | The Kaggle history used until Jan. 1, 2027, and its patch. Not read any more: it lacked about 1,770 games, nearly all before 1955. Kept for going back | CC0 / NBA.com |

To take a newer copy of the history: replace the files in `games/` and run the nightly workflow. The finder's files for the past are written again when the number of lines changes; set `STREAKS_FINDER_HISTORY=1` to force it.

The season in progress (2026-27 on) is Ball Don't Lie's, pulled nightly by `bdl_season.py`.
