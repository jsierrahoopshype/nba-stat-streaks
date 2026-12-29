"""
bdl_switch_compare.py - before switching Stat Streaks to Ball Don't Lie: build the
section from BDL data and compare it with what is live.

  live   = the committed checkout of main: the base every build starts from, and its
           data_through date D
  A      = the nba-editorial-bots season file (the NBA.com source), cut at D
  B      = the BDL season file from bdl_season.py (NBA.com ids), cut at D
  B0     = B with every value that differs from A put back to A's value
  REF    = A built in a copy of live: the NBA.com build at D. This, not the committed
           pages, is what B0 and B are compared with. Since the switch (2026-12-16)
           main itself is built from BDL, so its pages already carry BDL's values and
           B0 (A's values) can no longer match them; comparing with REF keeps the
           control meaningful whichever source main is built from.

Steps:
  1. Data: every player-game in A and B, keyed on NBA player id + game id. Lists games
     or lines on one side only (NOT a stat correction -> to review) and every
     value that differs (stat corrections), grouped into teammate credit swaps.
  2. Build REF, B0 and B with the unchanged builders (nightly_build.py) in copies of
     the live checkout.
  3. B0 must reproduce REF byte for byte: that proves the conversion (ids, names,
     minutes, row order) adds nothing, so every B-vs-REF page difference comes from
     the listed value differences alone. B vs the committed pages is reported too
     (information only: BDL changes since main's last build).
  4. Optional ESPN cross-check of each differing value (--espn): which side ESPN
     agrees with. Only agreement is reported, never ESPN's numbers.

Writes data/bdl-cache/switch-compare.md (never committed; posted to the PR) and
exits 0 if there is nothing new to review, 3 if something other than a stat correction or the
Cup final differs, 4 if nothing new was found but an NBA.com page could not be read (tried
twice), so some values are unchecked.

A value that differs in a game that began less than 48 hours ago is listed under "Too recent to
judge" and does not count yet: both sides still correct such games. Everything else does, however
recent the game: a missing game or player line, a player without an NBA.com id, a page that could
not be read.

  python scripts/bdl_switch_compare.py --live <dir> [--espn]
"""
import os
import re
import sys
import json
import time
import shutil
import argparse
import datetime
import subprocess
import unicodedata
import urllib.request
from collections import defaultdict

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
CACHE = os.path.join(BASE, "data", "bdl-cache")
WORK = os.environ.get("RUNNER_TEMP") or os.path.join(BASE, "data", "bdl-cache", "work")
OUT_MD = os.path.join(CACHE, "switch-compare.md")
# Values where BDL differs from the official record and Jorge chose to switch anyway
# (2026-12-16; to be reported to Ball Don't Lie). Any other non-correction still blocks.
ACCEPTED = os.path.join(BASE, "data", "bdl", "accepted-differences.json")
SEASON = "2026-27"
VALS = ["MIN", "PTS", "REB", "AST", "STL", "BLK", "FG3M", "FGA", "FTA"]
SHOWN = {"MIN": "minutes", "PTS": "points", "REB": "rebounds", "AST": "assists", "STL": "steals",
         "BLK": "blocks", "FG3M": "3PM", "FGA": "FGA", "FTA": "FTA"}
SKIP = {".git", "data", "__pycache__", "history"}     # history/ is linked, not copied
OUTPUTS_EXTRA = ["data/on-a-run.json", "data/player-meta-cache.json"]
# First line of the report: the workflow finds the PR comment by it and edits that one
# comment on every run instead of posting a new one.
COMMENT_MARK = "<!-- bdl-switch-compare -->"


def load_a(through):
    import fetch_nightly as F
    F.SEASON_CSV_DIR = ""
    df, published = F.load_season(SEASON)
    df = df[(df["SEASON_TYPE"].isin(["RS", "PO"])) & (df["GAME_DATE"] <= through)].copy()
    return df, published


def load_b(through):
    df = pd.read_csv(os.path.join(CACHE, f"player_games_{SEASON}.csv"), dtype=str)
    return df[df["GAME_DATE"] <= through].copy()


def data_diff(a, b):
    a = a.copy(); b = b.copy()
    for d in (a, b):
        d["GAME_ID"] = d["GAME_ID"].astype(str).str.zfill(10)
        d["PLAYER_ID"] = d["PLAYER_ID"].astype(str)
        for c in VALS:
            d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0).astype(int)
    ga = a.groupby("GAME_ID")["GAME_DATE"].first()
    gb = b.groupby("GAME_ID")["GAME_DATE"].first()
    games_a_only = sorted(set(ga.index) - set(gb.index))
    games_b_only = sorted(set(gb.index) - set(ga.index))
    keep = ["PLAYER_ID", "GAME_ID", "GAME_DATE", "TEAM_ABBREVIATION", "MATCHUP", "PLAYER_NAME", "SEASON_TYPE"] + VALS
    m = a[keep].merge(b[keep], on=["PLAYER_ID", "GAME_ID"], how="outer", suffixes=("_a", "_b"), indicator=True)
    a_only = m[m["_merge"] == "left_only"]
    b_only = m[m["_merge"] == "right_only"]
    both = m[m["_merge"] == "both"]
    other = []     # date / team / season type / matchup mismatches on a matched line
    for c in ("GAME_DATE", "TEAM_ABBREVIATION", "SEASON_TYPE", "MATCHUP"):
        bad = both[both[f"{c}_a"] != both[f"{c}_b"]]
        for r in bad.itertuples():
            other.append(f"{getattr(r, 'GAME_DATE_a')} {getattr(r, 'PLAYER_NAME_a')}: {c} "
                         f"{getattr(r, c + '_a')!r} vs {getattr(r, c + '_b')!r}")
    diffs = []
    for r in both.to_dict("records"):
        for c in VALS:
            if r[f"{c}_a"] != r[f"{c}_b"]:
                diffs.append({"game": r["GAME_ID"], "date": r["GAME_DATE_a"], "matchup": r["MATCHUP_a"],
                              "pid": r["PLAYER_ID"], "name": r["PLAYER_NAME_a"], "team": r["TEAM_ABBREVIATION_a"],
                              "stat": c, "live": int(r[f"{c}_a"]), "bdl": int(r[f"{c}_b"])})
    # teammate credit swaps: same game, team, stat; deltas cancel out
    by = defaultdict(list)
    for d in diffs:
        by[(d["game"], d["team"], d["stat"])].append(d)
    for grp in by.values():
        tot = sum(d["bdl"] - d["live"] for d in grp)
        kind = "teammate credit swap" if len(grp) >= 2 and tot == 0 else (
            "team total changed" if d["stat"] != "MIN" else "minutes re-timed")
        for d in grp:
            d["kind"] = kind
    return {"games_a_only": [(g, ga[g]) for g in games_a_only], "games_b_only": [(g, gb[g]) for g in games_b_only],
            "a_only": a_only, "b_only": b_only, "other": other, "diffs": diffs,
            "games": len(set(ga.index) & set(gb.index)), "lines": len(both)}


def make_b0(a, b, diffs):
    """B with A's values put back where they differ (and A's names)."""
    b0 = b.copy()
    b0["_k"] = b0["PLAYER_ID"].astype(str) + "|" + b0["GAME_ID"].astype(str).str.zfill(10)
    fix = {(d["pid"] + "|" + d["game"], d["stat"]): d["live"] for d in diffs}
    for (k, c), v in fix.items():
        b0.loc[b0["_k"] == k, c] = str(v)
    return b0.drop(columns="_k")


def copy_tree(src, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    def ignore(d, names):
        return [n for n in names if n in SKIP and os.path.abspath(d) == os.path.abspath(src)] + \
               [n for n in names if n == "__pycache__"]
    shutil.copytree(src, dst, ignore=ignore)
    os.symlink(os.path.join(os.path.abspath(src), "history"), os.path.join(dst, "history"))
    os.makedirs(os.path.join(dst, "data"), exist_ok=True)
    for f in OUTPUTS_EXTRA:
        s = os.path.join(src, f)
        if os.path.exists(s):
            shutil.copy2(s, os.path.join(dst, f))
    if os.path.isdir(os.path.join(src, "data", "daily")):
        shutil.copytree(os.path.join(src, "data", "daily"), os.path.join(dst, "data", "daily"))


def build(live, name, csv_df):
    dst = os.path.join(WORK, name)
    copy_tree(live, dst)
    cdir = os.path.join(WORK, name + "-csv")
    os.makedirs(cdir, exist_ok=True)
    csv_df.to_csv(os.path.join(cdir, f"player_games_{SEASON}.csv"), index=False)
    env = dict(os.environ, NBA_STREAKS_SEASON_CSV_DIR=cdir, PYTHONIOENCODING="utf-8")
    env.pop("BALLDONTLIE_API_KEY", None)
    t0 = time.time()
    with open(os.path.join(WORK, name + "-build.log"), "w") as log:
        rc = subprocess.call([sys.executable, "nightly_build.py", "--no-ready-check"], cwd=dst, env=env,
                             stdout=log, stderr=subprocess.STDOUT)
    print(f"build {name}: exit {rc}, {time.time() - t0:.0f} s", flush=True)
    if rc != 0:
        raise SystemExit(f"build {name} failed (log {name}-build.log)")
    return dst


def files(root):
    """Build outputs under root: every file except sources, history/, .git and data/
    (data/daily/ and the two data/ outputs included)."""
    keep_data = {os.path.normpath(x) for x in OUTPUTS_EXTRA}
    out = {}
    for dp, dn, fn in os.walk(root):
        rel = os.path.normpath(os.path.relpath(dp, root))
        dn[:] = [d for d in dn if d not in ("__pycache__", ".git", "history", "scripts", ".github")
                 and not (rel == "data" and d != "daily")]
        for f in fn:
            p = os.path.normpath(os.path.join(rel, f))
            if p.endswith((".py", ".bat", ".md", ".gz", ".yml", ".log")) or f.startswith("."):
                continue
            if p.startswith("data" + os.sep) and p not in keep_data and not p.startswith(os.path.join("data", "daily")):
                continue
            out[p] = os.path.join(root, p)
    return out


def tree_diff(x, y):
    fx, fy = files(x), files(y)
    only_x = sorted(set(fx) - set(fy))
    only_y = sorted(set(fy) - set(fx))
    changed = []
    for p in sorted(set(fx) & set(fy)):
        with open(fx[p], "rb") as a, open(fy[p], "rb") as b:
            if a.read() != b.read():
                changed.append(p)
    return only_x, only_y, changed


TAG = re.compile(r"<[^>]+>")


def text_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        s = f.read()
    s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s) if path.endswith(".html") else s
    s = TAG.sub("\n", s)
    return [l.strip() for l in s.splitlines() if l.strip()]


def excerpt(live_p, new_p, n=6):
    import difflib
    a, b = text_lines(live_p), text_lines(new_p)
    out = []
    for l in difflib.unified_diff(a, b, lineterm="", n=0):
        if l.startswith(("---", "+++", "@@")):
            continue
        out.append(l[:160])
        if len(out) >= n:
            break
    return out


# ---------------- official check: the NBA.com game page (current box score) ---------------- #
NBA_GAME = "https://www.nba.com/game/{gid}/box-score"
NBA_FIELD = {"MIN": "minutes", "PTS": "points", "REB": "reboundsTotal", "AST": "assists", "STL": "steals",
             "BLK": "blocks", "FG3M": "threePointersMade", "FGA": "fieldGoalsAttempted", "FTA": "freeThrowsAttempted"}


UNREAD = "couldn't read NBA.com"
RETRY_WAIT = 20         # seconds before the second and last try of a page
RECENT_HOURS = 48       # from tip-off: until then a different value is too recent to judge


def read_box(gid):
    """({player id: statistics}, tip-off as the page gives it) from the game's page. Raises when
    the page does not load or comes without both teams' players."""
    req = urllib.request.Request(NBA_GAME.format(gid=gid), headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=45) as r:
        h = r.read().decode("utf-8", "replace")
    js = json.loads(re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                              h, re.S).group(1))
    g = js["props"]["pageProps"]["game"]
    if not all(g[t].get("players") for t in ("homeTeam", "awayTeam")):
        raise ValueError("no players on the page")
    return ({str(p["personId"]): p.get("statistics") or {}
             for t in ("homeTeam", "awayTeam") for p in g[t]["players"]}, g.get("gameTimeUTC"))


def too_recent(d, now):
    """Did the game begin less than RECENT_HOURS ago? Without a tip-off time, as if it had begun at
    noon in New York on its date, earlier than nearly any game: never more lenient."""
    try:
        tip = datetime.datetime.fromisoformat(str(d.get("tip")).replace("Z", "+00:00"))
        if tip.tzinfo is None or abs(tip.date() - datetime.date.fromisoformat(d["date"])) > datetime.timedelta(days=1):
            raise ValueError
    except ValueError:
        tip = datetime.datetime.fromisoformat(d["date"] + "T16:00:00+00:00")
    return now - tip < datetime.timedelta(hours=RECENT_HOURS)


def official_check(diffs):
    """d["official"] = which side the current official NBA.com box score agrees with. A value
    where it agrees with BDL is a later official stat correction; with live, a BDL error.
    UNREAD = the page did not load in two tries, so nothing is known about the value."""
    cache = {}
    for d in diffs:
        gid = d["game"]
        if gid not in cache:
            cache[gid] = None
            for attempt in (1, 2):
                try:
                    cache[gid] = read_box(gid)
                    break
                except Exception as e:
                    print(f"  NBA.com {gid}: {type(e).__name__} (try {attempt} of 2)", flush=True)
                    if attempt == 1:
                        time.sleep(RETRY_WAIT)
            time.sleep(0.5)
        if cache[gid] is None:
            d["official"] = UNREAD
            continue
        box, d["tip"] = cache[gid]
        st = box.get(d["pid"])
        if st is None:
            d["official"] = "not available"
            continue
        v = st.get(NBA_FIELD[d["stat"]])
        if d["stat"] == "MIN":
            d["official_raw"] = v
            try:
                v = int(str(v or "0:00").split(":")[0])
            except ValueError:
                v = None
        d["official"] = ("= BDL (official correction)" if v == d["bdl"] else
                         "= live (BDL differs from the official record)" if v == d["live"] else "neither")


# ---------------- ESPN cross-check (agreement only) ---------------- #
ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d}"
ESPN_SUM = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={eid}"
ESPN_ABBR = {"SA": "SAS", "GS": "GSW", "NY": "NYK", "NO": "NOP", "UTAH": "UTA", "WSH": "WAS"}
ESPN_LABEL = {"PTS": "PTS", "REB": "REB", "AST": "AST", "STL": "STL", "BLK": "BLK",
              "FG3M": ("3PT", 0), "FGA": ("FG", 1), "FTA": ("FT", 1)}


def _get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "nba-stat-streaks/1.0"})
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def _n(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'\u2019]", "", s)
    return [t for t in re.sub(r"[^a-z ]", " ", s).split() if t not in ("jr", "sr", "ii", "iii", "iv")]


def espn_check(diffs):
    sb_cache, sum_cache = {}, {}
    for d in diffs:
        d["espn"] = "not checked"
        if d["stat"] == "MIN":
            d["espn"] = "n/a (ESPN rounds minutes)"
            continue
        if d["date"] not in sb_cache:
            sb_cache[d["date"]] = _get(ESPN_SB.format(d=d["date"].replace("-", ""))) or {}
            time.sleep(0.3)
        team = d["team"]
        eid = None
        for ev in sb_cache[d["date"]].get("events", []):
            abbrs = [ESPN_ABBR.get(c["team"]["abbreviation"], c["team"]["abbreviation"])
                     for c in ev["competitions"][0]["competitors"]]
            if team in abbrs:
                eid = ev["id"]
        if not eid:
            d["espn"] = "game not found"
            continue
        if eid not in sum_cache:
            sum_cache[eid] = _get(ESPN_SUM.format(eid=eid)) or {}
            time.sleep(0.3)
        want = _n(d["name"])
        val = None
        for tm in sum_cache[eid].get("boxscore", {}).get("players", []):
            st = tm["statistics"][0]
            labels = st.get("labels", [])
            for a in st.get("athletes", []):
                nm = _n(a["athlete"].get("displayName", ""))
                if nm == want or (nm[-1:] == want[-1:] and nm[:1] and want[:1] and nm[0][0] == want[0][0]):
                    lab = ESPN_LABEL[d["stat"]]
                    lab, part = (lab, None) if isinstance(lab, str) else lab
                    if a.get("stats") and lab in labels:
                        raw = a["stats"][labels.index(lab)]
                        try:
                            val = int(raw.split("-")[part]) if part is not None else int(raw)
                        except (ValueError, IndexError):
                            val = None
        if val is None:
            d["espn"] = "player not found"
        elif val == d["bdl"] and val != d["live"]:
            d["espn"] = "agrees with BDL"
        elif val == d["live"] and val != d["bdl"]:
            d["espn"] = "agrees with live"
        else:
            d["espn"] = "agrees with neither"


def by_game(diffs):
    return sorted(diffs, key=lambda d: (d["date"], d["game"], d["stat"], d["name"]))


def unread_line(d):
    return (f"{d['date']} {d['matchup']}, {d['name']} ({d['team']}), {SHOWN[d['stat']]}: "
            f"BDL {d['bdl']}, live {d['live']}")


def value_line(d):
    return (f"{d['date']} {d['matchup']}, {d['name']} ({d['team']}), {SHOWN[d['stat']]}: BDL {d['bdl']}, live {d['live']}, "
            f"NBA.com now: {d['official']}" + (f" ({d['official_raw']})" if d.get("official_raw") else ""))


def verdict(blockers, not_corr, n_acc, unread=(), recent=()):
    """The report's first lines. Stat Streaks runs on BDL since 2026-12-16, so this is about
    what is new, not about whether to switch. Values on a page that could not be read are listed
    apart from the differences: nobody knows yet whether they are one. So are those of games
    too recent to judge, which do not count yet."""
    out = []
    if blockers:
        out += ["**New differences to review:**"] + [f"- {x}" for x in blockers]
        if not_corr:
            out += ["", "The new values:", ""] + [f"- {value_line(d)}" for d in by_game(not_corr)]
    if unread:
        out += ([""] if out else []) + [
            f"**Couldn't read NBA.com** for {len(unread)} value(s): the page didn't load in two tries. Not known to be "
            "differences to review, only unchecked. Run the check again.", ""] + [f"- {unread_line(d)}" for d in by_game(unread)]
    if not out:
        out = ["**Nothing new to review.** Every " + ("other " if recent else "") +
               "difference is an official stat correction, the NBA Cup final (left out)"
               + (f", or one of the {n_acc} accepted values in `data/bdl/accepted-differences.json` (BDL differs "
                  "from the official record; already reviewed)" if n_acc else "") + "."]
    if recent:
        out += ["", f"**Too recent to judge:** {len(recent)} value(s) in games that began less than {RECENT_HOURS} hours ago. "
                "They count from then on if they still differ.", ""] + [f"- {value_line(d)}" for d in by_game(recent)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True, help="checkout of main (the live build)")
    ap.add_argument("--espn", action="store_true")
    ap.add_argument("--skip-builds", action="store_true", help="data comparison only")
    a = ap.parse_args()
    live = os.path.abspath(a.live)
    with open(os.path.join(live, "active-state.json"), encoding="utf-8") as f:
        through = json.load(f)["data_through"]
    A, published = load_a(through)
    B = load_b(through)
    dd = data_diff(A, B)
    bdl_report = ""
    rp = os.path.join(CACHE, "run-report.md")
    if os.path.exists(rp):
        bdl_report = open(rp, encoding="utf-8").read()
    unmatched = json.load(open(os.path.join(CACHE, "unmatched.json"))) if os.path.exists(
        os.path.join(CACHE, "unmatched.json")) else []
    official_check(dd["diffs"])
    accepted = set()
    if os.path.exists(ACCEPTED):
        for e in json.load(open(ACCEPTED, encoding="utf-8")):
            accepted.add((str(e["nba_game_id"]).zfill(10), str(e["nba_player_id"]), e["stat"], int(e["bdl"])))
    for d in dd["diffs"]:
        if not d["official"].startswith("= BDL") and (d["game"], d["pid"], d["stat"], d["bdl"]) in accepted:
            d["official"] = "accepted: " + d["official"]
    if a.espn:
        espn_check(dd["diffs"])

    blockers = []
    if dd["games_a_only"]:
        blockers.append(f"{len(dd['games_a_only'])} live game(s) missing from BDL")
    if dd["games_b_only"]:
        blockers.append(f"{len(dd['games_b_only'])} BDL game(s) not in live")
    if len(dd["a_only"]):
        blockers.append(f"{len(dd['a_only'])} live player line(s) missing from BDL")
    if len(dd["b_only"]):
        blockers.append(f"{len(dd['b_only'])} BDL player line(s) not in live")
    if dd["other"]:
        blockers.append(f"{len(dd['other'])} date/team/matchup mismatch(es)")
    unread = [d for d in dd["diffs"] if d["official"] == UNREAD]
    differ = [d for d in dd["diffs"] if d["official"] != UNREAD and not d["official"].startswith(("= BDL", "accepted"))]
    now = datetime.datetime.now(datetime.timezone.utc)
    recent = [d for d in differ if too_recent(d, now)]
    not_corr = [d for d in differ if not too_recent(d, now)]
    if unmatched:
        blockers.append(f"{len(unmatched)} BDL player(s) without an NBA.com id")
    if not_corr:
        blockers.append(f"{len(not_corr)} of {len(dd['diffs'])} differing values are NOT official stat corrections: "
                        f"the current NBA.com box score does not match BDL "
                        f"({sum(1 for d in not_corr if d['official'].startswith('= live'))} match live, "
                        f"{sum(1 for d in not_corr if d['official'] == 'neither')} match neither, "
                        f"{sum(1 for d in not_corr if d['official'] == 'not available')} not available)")

    builds = None
    if not a.skip_builds:
        os.makedirs(WORK, exist_ok=True)
        b0 = make_b0(A, B, dd["diffs"])
        d_ref = build(live, "ref", A)        # the NBA.com build at D
        d_b0 = build(live, "b0", b0)
        d_b = build(live, "b", B)
        b0_only_live, b0_only_new, b0_changed = tree_diff(d_ref, d_b0)
        only_live, only_new, changed = tree_diff(d_ref, d_b)
        main_vs_b = tree_diff(live, d_b)
        if b0_only_live or b0_only_new or b0_changed:
            blockers.append(f"B0 (BDL with NBA.com values put back) does not reproduce the NBA.com build: "
                            f"{len(b0_changed)} changed, {len(b0_only_live)} missing, {len(b0_only_new)} extra file(s)")
        if only_live or only_new:
            blockers.append(f"BDL build adds {len(only_new)} / removes {len(only_live)} file(s)")
        builds = dict(b0=(b0_only_live, b0_only_new, b0_changed), b=(only_live, only_new, changed), d_b=d_b,
                      d_ref=d_ref, main=main_vs_b)

    # ---------------- report ---------------- #
    L = [COMMENT_MARK, f"# Stat Streaks: Ball Don't Lie vs NBA.com", "",
         f"Generated {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC. "
         f"Main covers games through **{through}**; both sources are cut at that date and each is built "
         f"in a copy of main. *Live* below means the NBA.com (nba-editorial-bots) values and their build.", ""]
    L += ["## Verdict", ""]
    n_acc = sum(1 for d in dd["diffs"] if d["official"].startswith("accepted"))
    L += verdict(blockers, not_corr, n_acc, unread, recent)
    L += ["", "## Data", "",
          f"| | |", "|---|---|",
          f"| Games in both (through {through}) | {dd['games']} |",
          f"| Player-games in both | {dd['lines']} |",
          f"| Live games missing from BDL | {len(dd['games_a_only'])} |",
          f"| BDL games not in live | {len(dd['games_b_only'])} |",
          f"| Live player-games missing from BDL | {len(dd['a_only'])} |",
          f"| BDL player-games not in live | {len(dd['b_only'])} |",
          f"| Player-games with a different value | {len({(d['pid'], d['game']) for d in dd['diffs']})} |",
          f"| Values that differ | {len(dd['diffs'])} |",
          f"| BDL players with no NBA.com id (left out) | {len(unmatched)} |", ""]
    for lab, rows in (("Live games missing from BDL", dd["games_a_only"]), ("BDL games not in live", dd["games_b_only"])):
        if rows:
            L += [f"{lab}: " + ", ".join(f"{d} ({g})" for g, d in rows), ""]
    for lab, df, sfx in (("Live player-games missing from BDL", dd["a_only"], "_a"),
                         ("BDL player-games not in live", dd["b_only"], "_b")):
        if len(df):
            L += [f"{lab}:", ""] + [f"- {r['GAME_DATE' + sfx]} {r['PLAYER_NAME' + sfx]} ({r['TEAM_ABBREVIATION' + sfx]}), "
                                     f"{r['MIN' + sfx]} min" for r in df.to_dict("records")[:60]] + [""]
    if dd["other"]:
        L += ["Other mismatches:", ""] + [f"- {x}" for x in dd["other"][:60]] + [""]
    if unmatched:
        L += ["BDL players with no NBA.com id:", ""] + [f"- {u['bdl_name']} ({u['team']}), {u['games']} games: {u['reason']}"
                                                        for u in unmatched] + [""]
    kinds = defaultdict(int)
    for d in dd["diffs"]:
        kinds[d["kind"]] += 1
    ok = defaultdict(int)
    for d in dd["diffs"]:
        ok[d["official"]] += 1
    L += ["## Every value that differs", "",
          "Kinds: " + ", ".join(f"{k}: {v}" for k, v in sorted(kinds.items())) +
          ". A *teammate credit swap* is the same stat moving between teammates in one game "
          "(total unchanged), the usual shape of an official stat correction.", "",
          "**Official check** against the current box score on NBA.com (the official record, which carries "
          "later stat corrections): " + ", ".join(f"{k}: {v}" for k, v in sorted(ok.items())) + ".", ""]
    if a.espn:
        ek = defaultdict(int)
        for d in dd["diffs"]:
            ek[d["espn"]] += 1
        L += ["ESPN cross-check (independent, not official; only agreement shown): " +
              ", ".join(f"{k}: {v}" for k, v in sorted(ek.items())), ""]
    hdr = "| Game | Player | Team | Stat | Live | BDL | Kind | NBA.com now |" + (" ESPN |" if a.espn else "")
    L += [hdr, "|" + "---|" * (hdr.count("|") - 1)]
    for d in sorted(dd["diffs"], key=lambda d: (d["official"].startswith(("= BDL", "accepted")), d["official"].startswith("= BDL"), d["date"], d["game"], d["stat"], d["name"])):
        L.append(f"| {d['date']} {d['matchup']} | {d['name']} | {d['team']} | {SHOWN[d['stat']]} | {d['live']} | "
                 f"{d['bdl']} | {d['kind']} | {d['official']}" + (f" ({d['official_raw']})" if d.get("official_raw") else "")
                 + " |" + (f" {d['espn']} |" if a.espn else ""))
    L.append("")
    L += ["## Cup final", "",
          "BDL lists the NBA Cup Championship (2026-12-11, SAS vs BOS) as an ordinary game; "
          "it is dropped before the build, as the live source already does."
          if "NBA Cup Championship" in bdl_report else "No Cup final in the BDL data.", ""]
    if builds:
        b0l, b0n, b0c = builds["b0"]
        ol, on, ch = builds["b"]
        mo, mn, mc = builds["main"]
        L += ["## Pages", "",
              f"- **Control build** (BDL data with the differing values put back to live's): "
              + ("reproduces the NBA.com build **byte for byte** (" + str(len(files(builds["d_ref"]))) + " files). So ids, "
                 "names, minutes and row order from BDL add nothing; every page difference below comes "
                 "from the values listed above." if not (b0l or b0n or b0c) else
                 f"does NOT reproduce live: {len(b0c)} changed, {len(b0l)} missing, {len(b0n)} extra: "
                 + ", ".join((b0c + b0l + b0n)[:30])),
              f"- **BDL build** vs the NBA.com build: {len(ch)} file(s) changed, {len(on)} added, {len(ol)} removed.",
              f"- Information only: BDL build vs the pages committed on main: {len(mc)} changed, {len(mn)} added, "
              f"{len(mo)} removed (BDL changes since main's last build).", ""]
        pids = {d["pid"] for d in dd["diffs"]}
        players = [p for p in ch if p.startswith("players" + os.sep)]
        own = [p for p in players if re.search(r"-(\d+)\.html$", p) and re.search(r"-(\d+)\.html$", p).group(1) in pids]
        L += [f"Player pages changed: {len(players)} ({len(own)} of players with a corrected value, "
              f"{len(players) - len(own)} others: their page lists a leaderboard or a teammate's run that moved).", ""]
        top = [p for p in ch if not p.startswith(("players" + os.sep,))]
        L += ["Other changed files: " + (", ".join(top) if top else "none"), ""]
        L += ["What changed on the main pages (text excerpt, `-` live, `+` BDL):", ""]
        for p in [x for x in top if x.endswith(".html")][:12]:
            ex = excerpt(os.path.join(builds["d_ref"], p), os.path.join(builds["d_b"], p))
            if ex:
                L += [f"`{p}`", "", "```diff"] + ex + ["```", ""]
    md = "\n".join(L) + "\n"
    os.makedirs(CACHE, exist_ok=True)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    print(md[:6000])
    for d in by_game(unread):              # last, so they survive the workflow's "tail" of this output
        print(f"::error::couldn't read NBA.com: {unread_line(d)}")
    return 3 if blockers else 4 if unread else 0


if __name__ == "__main__":
    sys.exit(main())
