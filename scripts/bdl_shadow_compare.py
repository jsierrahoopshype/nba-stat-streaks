"""
bdl_shadow_compare.py - Ball Don't Lie trial (shadow test). Read-only side experiment.

Compares data/bdl-shadow/season-2026-27.json (from bdl_shadow_fetch.py) with the
box lines the live Stat Streaks pipeline already uses: the nba-editorial-bots
season file read by fetch_nightly.py (same URL, regular season rows only).
Writes data/bdl-shadow/COMPARE.md. Touches nothing the live pipeline uses.

Matching (the two sources use different game and player ids):
  game   = same date + same home team + same away team (team abbreviations)
  player = same game + same team + same normalised name (accents, punctuation and
           Jr/Sr/II/III removed); fallback: unique last name + first initial on that team.

Stats compared: PTS, REB, AST, STL, BLK, FG3M, MIN. The season file has whole
minutes; BDL gives "MM" or "MM:SS". When BDL has seconds, both truncation and
rounding are tried; the convention that matches more player-games overall is
used and reported.

Usage:
  python scripts/bdl_shadow_compare.py
  python scripts/bdl_shadow_compare.py --season-csv path/to/player_games_2026-27.csv
"""
import io
import os
import re
import csv
import json
import argparse
import datetime
import unicodedata
import urllib.request
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "data", "bdl-shadow")
# Same source fetch_nightly.py reads (SEASON_CSV_URL there); duplicated on purpose so
# this script never imports the live pipeline.
SEASON_CSV_URL = "https://jsierrahoopshype.github.io/nba-editorial-bots/data/player_games_2026-27.csv"
STATS = [("pts", "PTS"), ("reb", "REB"), ("ast", "AST"), ("stl", "STL"), ("blk", "BLK"), ("fg3m", "FG3M")]
STAT_LABEL = {"pts": "points", "reb": "rebounds", "ast": "assists", "stl": "steals",
              "blk": "blocks", "fg3m": "3PM", "min": "minutes"}
SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")


def norm(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", " ", s.replace("'", "").replace(".", ""))
    s = SUFFIX.sub(" ", s)
    return " ".join(s.split())


def as_int(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None


def bdl_minutes(v):
    """(truncated, rounded) whole minutes from "34", "34:27" or None."""
    if v in (None, ""):
        return None, None
    s = str(v)
    if ":" in s:
        m, sec = s.split(":", 1)
        m, sec = as_int(m) or 0, as_int(sec) or 0
        return m, m + (1 if sec >= 30 else 0)
    m = as_int(s)
    return m, m


def is_dnp_bdl(r):
    t, _ = bdl_minutes(r.get("min"))
    return (t or 0) == 0 and not any((r.get(k) or 0) for k, _ in STATS)


def load_live(path):
    if path:
        with open(path, encoding="utf-8") as f:
            body = f.read()
        src = path
    else:
        url = SEASON_CSV_URL + "?t=" + datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
        req = urllib.request.Request(url, headers={"User-Agent": "stat-streaks-shadow/1.0", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8")
        src = SEASON_CSV_URL
    rows = [r for r in csv.DictReader(io.StringIO(body)) if r.get("SEASON_TYPE") == "RS"]
    return rows, src


def live_games(rows):
    """{(date, home, away): {"gid":..., "lines": [row,...]}}"""
    games = {}
    for r in rows:
        mu = r["MATCHUP"]
        if " vs. " in mu:
            home, away = mu.split(" vs. ")
        else:
            away, home = mu.split(" @ ")
        k = (r["GAME_DATE"][:10], home.strip(), away.strip())
        games.setdefault(k, {"gid": r["GAME_ID"], "lines": []})["lines"].append(r)
    return games


def bdl_games(rows, teams):
    games = {}
    for r in rows:
        k = (r["date"], teams.get(str(r["home"]), str(r["home"])), teams.get(str(r["vis"]), str(r["vis"])))
        games.setdefault(k, {"gid": r["gid"], "lines": []})["lines"].append(r)
    return games


def match_players(live_lines, bdl_lines):
    """Pairs within one game. Returns (pairs, live_only, bdl_only)."""
    pairs, used = [], set()
    by_team = defaultdict(list)
    for i, b in enumerate(bdl_lines):
        by_team[b["team"]].append((i, b))
    left = []
    for l in live_lines:
        cands = by_team.get(l["TEAM_ABBREVIATION"], [])
        n = norm(l["PLAYER_NAME"])
        hit = [(i, b) for i, b in cands if i not in used and norm(f"{b['first']} {b['last']}") == n]
        if len(hit) == 1:
            used.add(hit[0][0]); pairs.append((l, hit[0][1]))
        else:
            left.append(l)
    still = []
    for l in left:   # fallback: last name + first initial, unique on the team
        n = norm(l["PLAYER_NAME"]).split()
        cands = by_team.get(l["TEAM_ABBREVIATION"], [])
        hit = [(i, b) for i, b in cands if i not in used and n and
               norm(b["last"]).split()[-1:] == n[-1:] and norm(b["first"])[:1] == n[0][:1]]
        if len(hit) == 1:
            used.add(hit[0][0]); pairs.append((l, hit[0][1]))
        else:
            still.append(l)
    bdl_only = [b for i, b in enumerate(bdl_lines) if i not in used]
    return pairs, still, bdl_only


def history_verdict(seasons):
    """Plain-English verdict from the probe, plus what BDL cannot supply."""
    have = [h for h in seasons if h["rows"]]
    first = lambda f: next((h["season"] for h in have if h["nonzero"][f]), None)
    lab = lambda y: f"{y}-{(y + 1) % 100:02d}" if y else "not seen in the sample"
    out = []
    if have:
        out.append(f"- Player box scores came back for the earliest sample season with rows: **{lab(have[0]['season'])}** "
                   f"({len(have)} of {len(seasons)} sample seasons returned rows).")
    else:
        out.append("- No sample season returned player box scores.")
    out.append(f"- First sample season with non-zero values: minutes {lab(first('min'))}, steals {lab(first('stl'))}, "
               f"blocks {lab(first('blk'))}, 3PM {lab(first('fg3m'))}. (The NBA started recording steals and blocks "
               "in 1973-74 and the 3-point line in 1979-80, so empty values before then are expected from any source.)")
    out.append("- This is a 10-call sample (first 100 rows of each season), not a full audit: a full historical pull "
               "would be roughly 1.6 million rows (the size of the current history file), about 16,000 calls: over 2 days at the trial's 5/minute "
               "or about 4.5 hours at ALL-STAR's 60/minute.")
    out.append("")
    out.append("What would still have to come from elsewhere even if BDL covers the box scores:\n")
    out.append("- **NBA.com player and game ids.** BDL uses its own ids. Player pages, headshots and the existing "
               "`history/` files are keyed on NBA personId and gameId, so a BDL-to-NBA id map is needed (name + team + "
               "date matching, as this script does, with manual fixes for name clashes).")
    out.append("- **DNP / inactive reasons.** The docs say BDL stats \"do not include participation-status "
               "classifications such as DNP, inactive, or did not dress\". The current history file has a `comment` "
               "column for this; streak rules that care about games missed versus games played need it.")
    out.append("- **Nationality, birthplace, birthday** (`nationalities.csv.gz`, Alberto's file) and country "
               "(`Players.csv.gz`): BDL players have a `country` field but nothing like the full compilation.")
    out.append("- **Game type flags**: NBA Cup knockout games and play-in games need to be told apart from regular "
               "season; BDL has `season_type` (`ist`, `playin`) as a filter, which should work but was not tested here.")
    out.append("- **Seconds-level minutes** are not guaranteed (docs: some records have whole minutes only).")
    out.append("")
    out.append("Bottom line: BDL could plausibly replace the Kaggle box-score extract for the stat values, but the "
               "id mapping and DNP context would still need the current sources, so it is a re-platforming job, "
               "not a drop-in swap.")
    out.append("")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season-csv", default="", help="local copy of the live season file (else the URL)")
    a = ap.parse_args()

    with open(os.path.join(OUT_DIR, "season-2026-27.json"), encoding="utf-8") as f:
        bdl = json.load(f)
    hist = None
    hp = os.path.join(OUT_DIR, "history-probe.json")
    if os.path.exists(hp):
        with open(hp, encoding="utf-8") as f:
            hist = json.load(f)
    live_rows, live_src = load_live(a.season_csv)

    lg = live_games(live_rows)
    bg = bdl_games(bdl["rows"], bdl["teams"])

    live_last = max(k[0] for k in lg) if lg else ""
    bdl_last = max(k[0] for k in bg) if bg else ""
    cutoff = min(live_last, bdl_last)   # judge "missing" only over dates both sides cover
    in_range = lambda k: k[0] <= cutoff

    matched_games = sorted(k for k in lg if k in bg and in_range(k))
    live_only_games = sorted(k for k in lg if k not in bg and in_range(k))
    bdl_only_games = sorted(k for k in bg if k not in lg and in_range(k))
    after_cutoff = Counter("live" for k in lg if not in_range(k)) + Counter("bdl" for k in bg if not in_range(k))

    pairs, live_only_p, bdl_only_p = [], [], []
    for k in matched_games:
        p, lo, bo = match_players(lg[k]["lines"], bg[k]["lines"])
        pairs += [(k, l, b) for l, b in p]
        live_only_p += [(k, l) for l in lo]
        bdl_only_p += [(k, b) for b in bo]
    # Zero-minute, zero-stat lines (DNP-style) that have no partner are not real gaps:
    # one source lists the bench player, the other does not. Counted, not listed.
    live_zero = lambda l: (as_int(l["MIN"]) or 0) == 0 and not any(as_int(l[c]) for _, c in STATS)
    live_dnp = [x for x in live_only_p if live_zero(x[1])]
    bdl_dnp = [x for x in bdl_only_p if is_dnp_bdl(x[1])]
    live_only_p = [x for x in live_only_p if not live_zero(x[1])]
    bdl_only_p = [x for x in bdl_only_p if not is_dnp_bdl(x[1])]

    # Minutes convention: whichever of truncate / round agrees more often.
    trunc_ok = sum(1 for _, l, b in pairs if bdl_minutes(b["min"])[0] == as_int(l["MIN"]))
    round_ok = sum(1 for _, l, b in pairs if bdl_minutes(b["min"])[1] == as_int(l["MIN"]))
    use_round = round_ok > trunc_ok
    with_secs = sum(1 for _, _, b in pairs if ":" in str(b["min"] or ""))

    mismatches, exact, per_stat = [], 0, Counter()
    for k, l, b in pairs:
        bad = []
        for bk, lk in STATS:
            lv, bv = as_int(l[lk]), as_int(b[bk])
            if lv != bv:
                bad.append((bk, lv, bv))
        mt, mr = bdl_minutes(b["min"])
        bm = mr if use_round else mt
        if bm != as_int(l["MIN"]):
            bad.append(("min", as_int(l["MIN"]), f"{bm} (raw {b['min']!r})"))
        if bad:
            for s, lv, bv in bad:
                per_stat[s] += 1
                mismatches.append((k, l["PLAYER_NAME"], l["TEAM_ABBREVIATION"], s, lv, bv))
        else:
            exact += 1

    live_pg_in_range = sum(len(lg[k]["lines"]) for k in lg if in_range(k))
    pct = lambda n, d: f"{100.0 * n / d:.2f}%" if d else "n/a"
    gname = lambda k: f"{k[0]} {k[2]} @ {k[1]}"

    L = []
    L.append("# Ball Don't Lie shadow test: 2026-27 regular season\n")
    L.append(f"Generated {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M UTC}. "
             "Side experiment only: the live Stat Streaks page and pipeline do not read anything in this folder.\n")
    L.append("## Sources\n")
    L.append(f"- **Ball Don't Lie**: `GET /v1/stats?seasons[]=2026` (2026-27 is written as its start year, 2026), "
             f"fetched {bdl['fetched_at_utc']}. {bdl['rows_returned']} rows returned, {bdl['rows_kept']} kept "
             f"(final, non-playoff games; dropped {bdl['rows_dropped_postseason']} postseason and "
             f"{bdl['rows_dropped_not_final']} not-final rows).")
    L.append(f"- **Live pipeline**: `{live_src}` (what `fetch_nightly.py` reads), regular-season rows: {len(live_rows)}.")
    L.append(f"- Compared over games dated up to **{cutoff}** (live file through {live_last}, BDL through {bdl_last}). "
             f"Games after that date are left out of the missing lists (live: {after_cutoff['live']}, BDL: {after_cutoff['bdl']}).\n")

    L.append("## Fetch time\n")
    L.append(f"- {bdl['calls']} API calls (100 rows each), **{bdl['fetch_seconds'] / 60:.1f} minutes** "
             f"({bdl['fetch_seconds']} s), at one call every {bdl['min_gap_seconds']:.0f} s for the trial's 5 requests/minute.")
    L.append(f"- At ALL-STAR (60/min) the same pull would take about {bdl['calls'] / 60:.1f} min; "
             "a nightly update needs only 1 to 3 calls (`dates[]=` last night).\n")

    L.append("## Summary\n")
    L.append("| | Count |\n|---|---|")
    L.append(f"| Games in the live file (to {cutoff}) | {sum(1 for k in lg if in_range(k))} |")
    L.append(f"| Games in BDL (to {cutoff}) | {sum(1 for k in bg if in_range(k))} |")
    L.append(f"| Games matched | {len(matched_games)} |")
    L.append(f"| Player-games in the live file (to {cutoff}) | {live_pg_in_range} |")
    L.append(f"| Player-games matched | {len(pairs)} |")
    L.append(f"| Player-games where all 7 stats match exactly | **{exact} ({pct(exact, len(pairs))})** |")
    L.append(f"| Player-games with at least one difference | {len(pairs) - exact} |")
    L.append(f"| Live player-games with no BDL line (played minutes) | {len(live_only_p)} |")
    L.append(f"| BDL player-games with no live line (played minutes) | {len(bdl_only_p)} |")
    L.append(f"| Zero-minute lines on one side only (ignored): live / BDL | {len(live_dnp)} / {len(bdl_dnp)} |\n")

    L.append("Differences by stat:\n")
    L.append("| Stat | Player-games that differ |\n|---|---|")
    for s in ["pts", "reb", "ast", "stl", "blk", "fg3m", "min"]:
        L.append(f"| {STAT_LABEL[s]} | {per_stat[s]} |")
    L.append("")
    L.append(f"Minutes: the live file has whole minutes. {with_secs} of {len(pairs)} matched BDL lines had seconds. "
             f"Truncating BDL seconds matches {trunc_ok}, rounding matches {round_ok}; "
             f"this report uses **{'rounding' if use_round else 'truncation'}**.\n")

    L.append(f"## Every mismatch ({len(mismatches)})\n")
    if mismatches:
        L.append("| Game | Player | Team | Stat | Live | BDL |\n|---|---|---|---|---|---|")
        for k, name, team, s, lv, bv in sorted(mismatches, key=lambda x: (x[0], x[1], x[3])):
            L.append(f"| {gname(k)} | {name} | {team} | {STAT_LABEL[s]} | {lv} | {bv} |")
    else:
        L.append("None.")
    L.append("")

    L.append(f"## Games missing on one side\n")
    L.append(f"In the live file but not BDL ({len(live_only_games)}): " +
             (", ".join(gname(k) for k in live_only_games) or "none") + "\n")
    L.append(f"In BDL but not the live file ({len(bdl_only_games)}): " +
             (", ".join(gname(k) for k in bdl_only_games) or "none") + "\n")

    L.append(f"## Players missing on one side (in matched games)\n")
    L.append(f"Live line with no BDL line ({len(live_only_p)}):\n")
    if live_only_p:
        L.append("| Game | Player | Team | MIN | PTS |\n|---|---|---|---|---|")
        for k, l in sorted(live_only_p, key=lambda x: (x[0], x[1]["PLAYER_NAME"])):
            L.append(f"| {gname(k)} | {l['PLAYER_NAME']} | {l['TEAM_ABBREVIATION']} | {l['MIN']} | {l['PTS']} |")
    else:
        L.append("None.")
    L.append(f"\nBDL line (with minutes) with no live line ({len(bdl_only_p)}):\n")
    if bdl_only_p:
        L.append("| Game | Player | Team | MIN | PTS |\n|---|---|---|---|---|")
        for k, b in sorted(bdl_only_p, key=lambda x: (x[0], x[1]["last"] or "")):
            L.append(f"| {gname(k)} | {b['first']} {b['last']} | {b['team']} | {b['min']} | {b['pts']} |")
    else:
        L.append("None.")
    L.append("")

    L.append("## Could the historical streaks and droughts come from Ball Don't Lie?\n")
    if hist:
        L.append("History probe: one call (first 100 rows) per sample season, "
                 f"fetched {hist['fetched_at_utc']}. \"Filled\" = rows where the field is present; "
                 "\"non-zero\" = rows where it is above zero (a 0 in an old season usually means not recorded).\n")
        L.append("| Season | Rows | Dates in sample | MIN filled / non-zero | PTS non-zero | REB non-zero | AST non-zero | STL non-zero | BLK non-zero | 3PM non-zero |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for h in hist["seasons"]:
            f_, nz = h["filled"], h["nonzero"]
            d = f"{h['first_date']} to {h['last_date']}" if h["rows"] else "none"
            L.append(f"| {h['season']}-{(h['season'] + 1) % 100:02d} | {h['rows']} | {d} | {f_['min']} / {nz['min']} | "
                     f"{nz['pts']} | {nz['reb']} | {nz['ast']} | {nz['stl']} | {nz['blk']} | {nz['fg3m']} |")
        L.append("")
        L += history_verdict(hist["seasons"])
    else:
        L.append("History probe not run.\n")
    with open(os.path.join(OUT_DIR, "COMPARE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"COMPARE.md written: {len(matched_games)} games, {len(pairs)} player-games, {exact} exact, "
          f"{len(mismatches)} stat mismatches")


if __name__ == "__main__":
    main()
