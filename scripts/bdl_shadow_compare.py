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
import time
import argparse
import datetime
import unicodedata
import urllib.error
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
    left, still = still, []
    for l in left:   # last resort: one shared name word (3+ letters), unique on the team.
        # Catches nicknames and order swaps: "Bones Hyland" / "Nah'Shon Hyland", "Yang Hansen" / "Hansen Yang".
        words = {w for w in norm(l["PLAYER_NAME"]).split() if len(w) >= 3}
        cands = by_team.get(l["TEAM_ABBREVIATION"], [])
        hit = [(i, b) for i, b in cands if i not in used and words & set(norm(f"{b['first']} {b['last']}").split())]
        if len(hit) == 1:
            used.add(hit[0][0]); pairs.append((l, hit[0][1]))
        else:
            still.append(l)
    bdl_only = [b for i, b in enumerate(bdl_lines) if i not in used]
    return pairs, still, bdl_only


def history_verdict(seasons, row_ratio):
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
    out.append(f"- First sample season with non-zero values: points {lab(first('pts'))}, rebounds {lab(first('reb'))}, "
               f"assists {lab(first('ast'))}, minutes {lab(first('min'))}, steals {lab(first('stl'))}, "
               f"blocks {lab(first('blk'))}, 3PM {lab(first('fg3m'))}. (The NBA started recording steals and blocks "
               "in 1973-74 and the 3-point line in 1979-80, so empty values before then are expected from any source.)")
    calls = round(1_600_000 * row_ratio / 100 / 1000) * 1000
    out.append("- Each sample page covered only a few days of its season, so this shows box scores exist for every "
               "sampled season, not that every game is there. Old seasons in BDL list a 0 where a stat was not "
               "recorded, so a 0 cannot be told apart from a real zero without the year rules above.")
    out.append(f"- A full historical pull is big: the current history file has about 1.6 million player lines, and BDL "
               f"returns {row_ratio:.2f}x as many rows as the live file this season (it adds zero-minute bench rows), "
               f"so roughly {calls:,} calls: about {calls / 5 / 60 / 24:.1f} days at the trial's 5/minute, "
               f"about {calls / 60 / 60:.1f} hours at ALL-STAR's 60/minute. Not doable inside this trial.")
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


# --------------------------------------------------------------------------- #
# Reference data for the missing-games and 10-mismatch checks. First choice is the
# official NBA feed on cdn.nba.com. cdn.nba.com refuses GitHub's runners (HTTP 403),
# so when it does, the checks use ESPN's public API instead and COMPARE.md says so:
# ESPN is a cross-check, NOT the official record. Any failure is reported in the
# file instead of stopping the run.
# --------------------------------------------------------------------------- #
SCHEDULE_URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2.json"
BOX_URL = "https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{gid}.json"
ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d}"
ESPN_SUM = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={eid}"
ESPN_ABBR = {"SA": "SAS", "GS": "GSW", "NY": "NYK", "NO": "NOP", "UTAH": "UTA", "WSH": "WAS"}
CUP_FINAL = "NBA Cup Championship"
# stat key -> (live column, cdn.nba.com field, ESPN box label)
REF_STATS = {"pts": ("PTS", "points", "PTS"), "reb": ("REB", "reboundsTotal", "REB"), "ast": ("AST", "assists", "AST"),
             "stl": ("STL", "steals", "STL"), "blk": ("BLK", "blocks", "BLK"), "fg3m": ("FG3M", "threePointersMade", None),
             "min": ("MIN", "minutes", "MIN")}
CHECK_QUOTA = [("pts", 2), ("min", 2), ("reb", 2), ("stl", 2), ("ast", 1), ("blk", 1)]   # = 10 player-games
OFFICIAL, ESPN = "cdn.nba.com (official NBA)", "ESPN public API (cross-check, not official)"


def get_json(url):
    """(json, None) or (None, short error text)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "stat-streaks-shadow/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read().decode("utf-8")), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except Exception as e:   # network / JSON
        return None, type(e).__name__


def official_minutes(v):
    """'PT33M24.00S' -> (33, 24); None if empty."""
    m = re.match(r"PT(\d+)M(\d+)", v or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def reference_schedule(first_date, last_date, allow_espn=False):
    """(games, source, notes); games is None when cdn.nba.com refuses and ESPN is not allowed. games = {(date, home, away): {"id", "counts", "label", "final"}}."""
    js, err = get_json(SCHEDULE_URL)
    if js:
        out = {}
        for gd in js["leagueSchedule"]["gameDates"]:
            for g in gd["games"]:
                k = ((g.get("gameDateEst") or "")[:10], g["homeTeam"]["teamTricode"], g["awayTeam"]["teamTricode"])
                # Game ids starting 002 count in regular-season stats (Cup group and knockout games
                # included); the Cup final has its own 006 id and does not count.
                out[k] = {"id": g["gameId"], "counts": str(g["gameId"]).startswith("002"),
                          "final": g.get("gameStatus") == 3,
                          "label": " / ".join(x for x in (g.get("gameLabel"), g.get("gameSubLabel")) if x)}
        return out, OFFICIAL, []
    notes = [f"cdn.nba.com schedule refused ({err})"]
    if not allow_espn:
        return None, None, notes
    out, d = {}, datetime.date.fromisoformat(first_date)
    end = datetime.date.fromisoformat(last_date)
    while d <= end:
        sb, e2 = get_json(ESPN_SB.format(d=d.strftime("%Y%m%d")))
        if sb is None:
            notes.append(f"ESPN scoreboard {d} failed ({e2})")
        for ev in (sb or {}).get("events", []):
            c = ev["competitions"][0]
            t = {x["homeAway"]: ESPN_ABBR.get(x["team"]["abbreviation"], x["team"]["abbreviation"]) for x in c["competitors"]}
            label = " / ".join(n.get("headline", "") for n in c.get("notes", []) if n.get("headline"))
            # ESPN files the Cup final as regular season (type 2); the NBA does not count it.
            out[(d.isoformat(), t["home"], t["away"])] = {
                "id": ev["id"], "final": bool(c["status"]["type"].get("completed")), "label": label,
                "counts": ev.get("season", {}).get("type") == 2 and CUP_FINAL not in label}
        d += datetime.timedelta(days=1)
        time.sleep(0.3)
    return out, ESPN, notes


def pick_checks(mismatches):
    """10 mismatched player-games: a quota per stat, spread evenly across the season, no repeats."""
    chosen, seen = [], set()
    for stat, n in CHECK_QUOTA:
        rows = sorted([m for m in mismatches if m[3] == stat and (m[0], m[1]) not in seen], key=lambda m: (m[0], m[1]))
        if not rows:
            continue
        idx = [len(rows) // 2] if n == 1 else sorted({round(i * (len(rows) - 1) / (n - 1)) for i in range(n)})
        for m in [rows[i] for i in idx]:
            seen.add((m[0], m[1])); chosen.append(m)
    return chosen


def _ref_line(k, l, sched, source, cache):
    """(stats dict, None) for one live line from the reference source, or (None, error)."""
    if source == OFFICIAL:
        gid = l["GAME_ID"]
        if gid not in cache:
            cache[gid] = get_json(BOX_URL.format(gid=gid))
        js, err = cache[gid]
        if err:
            return None, err
        g = js["game"]
        pl = next((p for t in (g["homeTeam"], g["awayTeam"]) for p in t.get("players", [])
                   if str(p.get("personId")) == str(l["PLAYER_ID"])), None)
        if pl is None:
            return None, "player not in box score"
        st = pl.get("statistics", {})
        out = {s: st.get(f) for s, (_, f, _) in REF_STATS.items() if s != "min"}
        out["min"] = official_minutes(st.get("minutes"))        # (mm, ss)
        return out, None
    g = sched.get(k)
    if not g:
        return None, "game not found on ESPN"
    if g["id"] not in cache:
        cache[g["id"]] = get_json(ESPN_SUM.format(eid=g["id"]))
    js, err = cache[g["id"]]
    if err:
        return None, err
    want = norm(l["PLAYER_NAME"]).split()
    for team in js.get("boxscore", {}).get("players", []):
        st = team["statistics"][0]
        labels = st.get("labels", [])
        for a in st.get("athletes", []):
            n = norm(a["athlete"].get("displayName", "")).split()
            if n == want or (n[-1:] == want[-1:] and n[:1] and want[:1] and n[0][0] == want[0][0]):
                if not a.get("stats"):
                    return None, "no stat line on ESPN"
                val = lambda lab: as_int(a["stats"][labels.index(lab)]) if lab in labels else None
                out = {s: val(e) for s, (_, _, e) in REF_STATS.items() if e and s != "min"}
                out["min"] = (val("MIN"), None)                   # ESPN: whole minutes, rounded
                return out, None
    return None, "player not found on ESPN"


def reference_check(chosen, pair_by_key, sched, source):
    results, cache = [], {}
    for k, name, team, stat, lv, bv in chosen:
        l, b = pair_by_key[(k, name)]
        ref, err = _ref_line(k, l, sched, source, cache)
        if err or (stat != "min" and ref.get(stat) is None):
            results.append({"k": k, "name": name, "stat": stat, "error": err or "stat not on reference"}); continue
        if stat == "min":
            om = ref["min"]
            if not om or om[0] is None:
                results.append({"k": k, "name": name, "stat": stat, "error": "no minutes"}); continue
            bt = str(b["min"] or "")
            bmm = (as_int(bt.split(":")[0]), as_int(bt.split(":")[1])) if ":" in bt else (as_int(bt), None)
            if om[1] is None:   # ESPN: whole minutes, rounded; compare BDL rounded, live as-is
                off = str(om[0])
                live_ok = as_int(l["MIN"]) == om[0]
                bdl_ok = bdl_minutes(b["min"])[1] == om[0]
            else:               # official: mm:ss; live whole minutes = truncated, BDL to the second
                off = f"{om[0]}:{om[1]:02d}"
                live_ok = as_int(l["MIN"]) == om[0]
                bdl_ok = bmm[0] == om[0] and (bmm[1] is None or bmm[1] == om[1])
            lshow, bshow = l["MIN"], b["min"]
        else:
            off = ref[stat]
            live_ok, bdl_ok = as_int(l[REF_STATS[stat][0]]) == off, as_int(b[stat]) == off
            lshow, bshow = l[REF_STATS[stat][0]], b[stat]
        verdict = "both" if live_ok and bdl_ok else "live" if live_ok else "BDL" if bdl_ok else "neither"
        results.append({"k": k, "name": name, "stat": stat, "live": lshow, "bdl": bshow, "ref": off, "match": verdict})
    return results


def official_sections(checks, sched, source, ref_notes, lg, bdl_only_games, live_first, live_last, gname):
    L = ["## Missing games, checked against the schedule\n"]
    L.append(f"Reference: **{source}**." + (f" ({'; '.join(ref_notes[:3])}.)" if ref_notes else "") + "\n")
    if source == ESPN:
        L.append("cdn.nba.com refuses requests from GitHub's runners, so this uses ESPN's public scoreboard as a "
                 "stand-in. ESPN files the NBA Cup final as a regular-season game; it is excluded here because the "
                 "NBA does not count it in regular-season stats.\n")
    rs = {k: g for k, g in sched.items() if g["counts"] and g["final"] and live_first <= k[0] <= live_last}
    miss = sorted(k for k in rs if k not in lg)
    extra = sorted(k for k in lg if k not in rs)
    L.append(f"Final games from {live_first} through {live_last} that count in regular-season stats: **{len(rs)}**. "
             f"The live file has {len(lg)}.\n")
    L.append(f"**Counting games the live data is missing: {len(miss)}**" + (":" if miss else ".") + "\n")
    if miss:
        L.append("| Date | Game | Game id | Label | In BDL? |\n|---|---|---|---|---|")
        for k in miss:
            L.append(f"| {k[0]} | {k[2]} @ {k[1]} | {rs[k]['id']} | {rs[k]['label']} | {'yes' if k in bdl_only_games else 'no'} |")
        L.append("")
    if extra:
        L.append(f"Live games not found as counting games on the reference ({len(extra)}): "
                 + ", ".join(gname(k) for k in extra) + "\n")
    for k in bdl_only_games:
        g = sched.get(k)
        if not g:
            L.append(f"BDL-only game {gname(k)}: not found on the reference schedule.\n"); continue
        L.append(f"BDL-only game **{gname(k)}**: a real game (id {g['id']}, label \"{g['label'] or 'none'}\", "
                 f"{'final' if g['final'] else 'not final'}). Counts in regular-season stats: "
                 f"**{'yes' if g['counts'] else 'no'}**.")
        if not g["counts"]:
            L[-1] += (" The live data is right to leave it out. BDL's default `/v1/stats` season pull includes it "
                     "(with `postseason: false`), so a pipeline built on BDL would have to drop it, for example "
                     "with `season_type=regular`.\n")
        else:
            L[-1] += " The live data should have it: worth checking upstream (nba-editorial-bots).\n"

    L.append("## 10 mismatches checked against a reference box score\n")
    L.append(f"Reference: **{source}**. Ten of the mismatched player-games (a fixed number per stat, spread evenly "
             "across the season). Minutes: the live file has whole minutes. Against the official feed (mm:ss) the "
             "live value must equal the whole minutes and BDL must match to the second; ESPN shows rounded whole "
             "minutes, so there BDL's minutes are rounded before comparing.\n")
    if source == ESPN:
        L.append("ESPN is not the official record and can itself lag or lead an NBA stat correction, so treat this "
                 "as a pointer, not a verdict.\n")
    if not checks:
        L.append("No mismatches to check.\n")
        return L
    L.append("| Game | Player | Stat | Live | BDL | Reference | Matches reference |\n|---|---|---|---|---|---|---|")
    tally = Counter()
    for c in checks:
        if "error" in c:
            tally["not checked"] += 1
            L.append(f"| {gname(c['k'])} | {c['name']} | {STAT_LABEL[c['stat']]} | | | not read ({c['error']}) | |")
            continue
        tally[c["match"]] += 1
        L.append(f"| {gname(c['k'])} | {c['name']} | {STAT_LABEL[c['stat']]} | {c['live']} | {c['bdl']} | "
                 f"{c['ref']} | **{c['match']}** |")
    L.append("")
    L.append("Result: " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items(), key=lambda x: (-x[1], x[0]))) + ".\n")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season-csv", default="", help="local copy of the live season file (else the URL)")
    ap.add_argument("--espn", action="store_true",
                    help="if cdn.nba.com refuses, cross-check against ESPN (manual runs only; never committed)")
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

    name_diffs = Counter((l["PLAYER_NAME"], f"{b['first']} {b['last']}", l["TEAM_ABBREVIATION"])
                         for _, l, b in pairs if norm(l["PLAYER_NAME"]) != norm(f"{b['first']} {b['last']}"))
    # A "credit swap": within one game and team, the stat's differences cancel out
    # (one player +1, a teammate -1), the usual sign of an official stat correction.
    net = defaultdict(int)
    for k, name, team, s, lv, bv in mismatches:
        if s != "min":
            net[(k, team, s)] += as_int(bv) - lv
    swaps = sum(1 for k, name, team, s, lv, bv in mismatches if s != "min" and net[(k, team, s)] == 0)
    live_dates = {k[0] for k in lg}

    # Small name map (the only data file this folder keeps besides COMPARE.md): players
    # whose names differ between the sources, with both ids, for a future id map.
    nm = {}
    for _, l, b in pairs:
        if norm(l["PLAYER_NAME"]) != norm(f"{b['first']} {b['last']}"):
            e = nm.setdefault(l["PLAYER_ID"], {"nba_id": int(l["PLAYER_ID"]), "nba_name": l["PLAYER_NAME"],
                                               "bdl_id": b["pid"], "bdl_name": f"{b['first']} {b['last']}",
                                               "team": l["TEAM_ABBREVIATION"], "games": 0})
            e["games"] += 1
    with open(os.path.join(OUT_DIR, "name-map.json"), "w", encoding="utf-8") as f:
        json.dump(sorted(nm.values(), key=lambda e: e["nba_name"]), f, indent=1, ensure_ascii=False)
        f.write("\n")

    pair_by_key = {(k, l["PLAYER_NAME"]): (l, b) for k, l, b in pairs}
    live_first = min(k[0] for k in lg) if lg else ""
    sched, ref_source, ref_notes = reference_schedule(live_first, live_last, allow_espn=a.espn)
    checks = reference_check(pick_checks(mismatches), pair_by_key, sched, ref_source) if sched is not None else []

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

    nstat = sum(1 for m in mismatches if m[3] != "min")
    L.append(f"Of the {nstat} differences in counting stats, **{swaps}** are teammate credit swaps: in the same game "
             "the same stat moves by the same amount from one teammate to another (for example a steal credited to a "
             "different player). That pattern usually means one source has an official stat correction the other "
             "does not. This test cannot tell which source is the corrected one.\n")
    if name_diffs:
        L.append(f"Players matched under different names ({len(name_diffs)}), which an id map would need:\n")
        L.append("| Live name | BDL name | Team | Games |\n|---|---|---|---|")
        for (ln, bn, t), n in sorted(name_diffs.items()):
            L.append(f"| {ln} | {bn} | {t} | {n} |")
        L.append("")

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
    if bdl_only_games:
        L.append("See \"Reference checks\" below for whether a BDL-only game counts.\n")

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

    # ESPN results are a test cross-check only: they go to espn-crosscheck.md, which the
    # workflow shows in the Actions run summary and never commits (data/bdl-shadow/ is
    # published by GitHub Pages). Official cdn.nba.com results go into COMPARE.md.
    espn_path = os.path.join(OUT_DIR, "espn-crosscheck.md")
    if os.path.exists(espn_path):
        os.remove(espn_path)
    L.append("## Reference checks (missing games, 10 mismatches)\n")
    if sched is None:
        L.append(f"Not run here: the official source refused ({'; '.join(ref_notes)}). A cross-check against ESPN "
                 "runs only when the workflow is started by hand, and its results appear in that run's summary "
                 "on GitHub Actions, never in this file.\n")
    elif ref_source == ESPN:
        L.append("This run used the ESPN cross-check (manual run). Its results are in the run summary on GitHub "
                 "Actions, not in this file.\n")
        sec = official_sections(checks, sched, ref_source, ref_notes, lg, bdl_only_games, live_first, live_last, gname)
        with open(espn_path, "w", encoding="utf-8") as f:
            f.write("# ESPN cross-check (test only, not official, not committed)\n\n" + "\n".join(sec) + "\n")
    else:
        L += official_sections(checks, sched, ref_source, ref_notes, lg, bdl_only_games, live_first, live_last, gname)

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
        L += history_verdict(hist["seasons"], bdl["rows_returned"] / max(1, len(live_rows)))
    else:
        L.append("History probe not run.\n")
    with open(os.path.join(OUT_DIR, "COMPARE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"COMPARE.md written: {len(matched_games)} games, {len(pairs)} player-games, {exact} exact, "
          f"{len(mismatches)} stat mismatches")


if __name__ == "__main__":
    main()
