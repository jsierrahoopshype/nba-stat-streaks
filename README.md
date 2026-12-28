# Stat Streaks (HoopsMatic)

Builds https://hoopsmatic.com/streaks-droughts/ : streaks, droughts, feats, player and team pages, Active Streaks, On a Run and the sitemap.

## Where the data comes from

- **Seasons through 2025-26**: `history/` (committed extract; see `history/SOURCES.md`).
- **2026-27 on**: Ball Don't Lie box scores, pulled by `bdl_season.py` and mapped to NBA.com player and game ids through `data/bdl/player-map.json` and `data/bdl/game-map.json`. Raw Ball Don't Lie data is never committed (it lives in `data/bdl-cache/`, kept between runs by the Actions cache).

## Nightly update

`.github/workflows/streaks-bdl-nightly.yml` runs daily at 09:17 UTC, with a backup at 14:47 UTC that does nothing (no Ball Don't Lie call) if that day's update already succeeded, re-pulls the whole season on Mondays at 10:43 UTC (so later Ball Don't Lie corrections reach the site), and runs by hand (Actions > *Nightly streak update (Ball Don't Lie)* > Run workflow). It re-pulls the last 3 nights from Ball Don't Lie (stat corrections included), rebuilds the whole section with `nightly_build.py`, and commits only the built pages and the id maps, behind the key-leak guard. 20 known values where Ball Don't Lie differs from the official NBA.com box score were accepted at the switch (`data/bdl/accepted-differences.json`, to report to Ball Don't Lie). Players it cannot match to an NBA.com id are left out and listed in the issue *Stat Streaks: Ball Don't Lie players without an NBA.com id*.

The previous pipeline (nba-editorial-bots season file, `.github/workflows/nightly-streaks.yml`) is still here, disabled.

**Switch back in one step:** in GitHub, Settings > Secrets and variables > Actions > Variables, add the repository variable `STREAKS_SOURCE` with the value `nba-editorial` (delete it to return to Ball Don't Lie).

The local `streaks-update-and-publish.bat` still uses the previous source.

## Box-score export for BoxScoreLab

Each nightly run, right after the Ball Don't Lie pull and its key guard, `scripts/export_nba_boxscores.py` writes the 2026-27 regular season in the row format of [aderoa/nba-boxscores](https://github.com/aderoa/nba-boxscores) for Alberto's BoxScoreLab games (73-9, Beat the 1992 Dream Team, Daily Dream Team). Same layout as that repo (`data/<season end year>/`), NBA.com game and person ids from the same maps Stat Streaks uses, names spelled as nba-boxscores already spells them (`data/bdl/nba-boxscores-names.json`), NBA Cup Championship, play-in and playoffs left out:

- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/2027/boxscores.ndjson
- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/2027/games.ndjson
- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/manifest.json (counts, date covered, what was left out)

It changes nothing the Stat Streaks pages show: it only reads the cache and the id maps, and a failure there is a warning that never blocks the update. The file is rebuilt in full every night and committed behind the same allowlist and key-leak guard as the pages.

`exports/matchups/<season>/` is a separate export for hoopsmatic.com/matchups/: who guarded whom, season totals per pair, written by `bdl_matchups.py` on its own schedule (`matchups-bdl.yml`). A failure there never touches the Stat Streaks update.
