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

## Today, records and run pages

`build_daily.py` (step 7 of `nightly_build.py`) writes everything a reader sees first, from one reading of the box scores:

| File | What it does |
|---|---|
| `streak_core.py` | What a run is: marks, scopes, missing stats, ids, ranks. Every other file asks this one |
| `slates.py` | What a night changed and what the next one can change, as of any date; the order stories are picked in |
| `words.py` | Sentences. Templates only |
| `daily_site.py`, `build_daily.py` | The pages |
| `look.py`, `assets/` | The Market Value look, share block, scripts. No outside scripts |
| `scripts/check_site.py` | Runs before the commit: broken links, titles, canonicals, sitemap, one night on all pages. If it fails, nothing is published and the site stays as it was |

- **Schedule**: `nba-alt-standings/data/schedule_<season>.json` (official game ids and tip times). **Injuries**: the HoopsMatic injury feed, then the copy in `nba-watch-guide`. **Photos**: the list of files in `nba-headshots`. Each keeps its last good copy in `data/`.
- **Run addresses** (`runs/<player>-<id>-<mark>-<first game id>.html`) never change and are never deleted: `data/run-ids.json` remembers every one. If a stat correction moves the start of a run, the old address sends the reader to the player.
- **Nights** (`nights/<date>.html`): the last seven are rebuilt each time, so corrections reach them. Older ones stay as they were.
- **Questions** ("Will it continue?"): `data/picks.json`. Settled from final box scores and again every night for 30 days. Turn the module off with `"picks": false` in `config/features.json`.
- **Readers' picks and follows** stay in the browser (`hm-streaks-v1`).
- **Pinning a story by hand** is not supported yet.

Preview for another day: `NBA_STREAKS_DATA=data/build python build_daily.py --no-network --today 2027-01-01` after a build.

Tests: `python -m unittest discover tests`, then, with a build in place, `python scripts/check_site.py` and `python tests/e2e_streaks.py` (Playwright).

### Publish and roll back

- **Publish**: merge, then Actions > *Nightly streak update (Ball Don't Lie)* > Run workflow. Merging alone changes nothing on the site. About 10 minutes later the pages are live; hoopsmatic.com keeps each page for up to 5 more.
- **Roll back**: revert the merge commit on GitHub, then run the same workflow. New pages (`runs/`, `nights/`, record pages) stay as files nobody links to and can be deleted later.

### Addresses

| Address | Before | Now |
|---|---|---|
| `/streaks-droughts` | 10+ points table, other tables without an address | Today |
| `records.html` | none | All records; the old tables are one tap from here |
| `30-point-games.html` and 27 more | none | One page per streak mark, `?scope=playoffs` or `combined`, `?one=1`, `?all=1` |
| `30-point-games-playoffs.html` and 9 more | none | Playoff pages |
| `games-under-10-points.html` and 18 more | inside `droughts.html`, no address | One page per drought mark |
| `active-streaks.html`, `droughts.html`, `feats.html`, `on-a-run.html`, `teams.html`, `players/`, `teams/` | same | Same address, new page |
| `lastgame.html` and the old city pages in `teams/` | redirects | Same redirects |
| `runs/`, `nights/`, `compare.html`, `following.html`, `how-it-works.html`, `editors.html` | none | New. Google is offered the top-10 runs and How it works; the rest carry noindex |

## Finder, box scores, pins and follows (January 2027)

- **Finder** (`finder.html`) and **box scores** (`games/<game id>.html`, every game since 1946-47): the hoopsmatic.com Worker answers and draws them (`src/streaks-src.js` there) from files `finder_data.py` writes here. On github.io both are missing. NBA.com is not linked from this section any more.
- **Pin a story to the top of Today**: edit `config/pins.json` on GitHub and run the nightly workflow (or wait for it). Example: `{"run": "james-harden-201935-30-point-games-21800416", "headline": "...", "text": "...", "from": "2027-01-10", "until": "2027-01-12"}` inside `"pins": [ ]`. `run` is the address of a run page between `runs/` and `.html`. After `until` it goes by itself. A wrong one is left out and named in the log.
- **Follows** stay in the browser; with a HoopsMatic profile they are saved with it (hoopsmatic-accounts, `src/streaks.js`).
- **Use counts**: https://hoopsmatic.com/api/streak-stats (follows, picks, readers who came back, finder, comparisons, images). Numbers per day only.
- **Links to other sections** on player, run and compare pages: `config/section-links.json`.
- **Where to go next**: run pages end with the next runs on the list (`Site.onward`), Compare with more runs to compare and both players' pages (`onward` in `assets/streaks.js`), the finder with ready-made questions. No page may end in the share buttons alone.

## Box-score export for BoxScoreLab

Each nightly run, right after the Ball Don't Lie pull and its key guard, `scripts/export_nba_boxscores.py` writes the 2026-27 regular season in the row format of [aderoa/nba-boxscores](https://github.com/aderoa/nba-boxscores) for Alberto's BoxScoreLab games (73-9, Beat the 1992 Dream Team, Daily Dream Team). Same layout as that repo (`data/<season end year>/`), NBA.com game and person ids from the same maps Stat Streaks uses, names spelled as nba-boxscores already spells them (`data/bdl/nba-boxscores-names.json`), NBA Cup Championship, play-in and playoffs left out:

- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/2027/boxscores.ndjson
- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/2027/games.ndjson
- https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/manifest.json (counts, date covered, what was left out)

It changes nothing the Stat Streaks pages show: it only reads the cache and the id maps, and a failure there is a warning that never blocks the update. The file is rebuilt in full every night and committed behind the same allowlist and key-leak guard as the pages.

`exports/matchups/<season>/` is a separate export for hoopsmatic.com/matchups/: who guarded whom, season totals per pair, written by `bdl_matchups.py` on its own schedule (`matchups-bdl.yml`). A failure there never touches the Stat Streaks update.
