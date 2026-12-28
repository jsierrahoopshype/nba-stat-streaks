"""
bdl_season.py — current-season box scores from Ball Don't Lie, in NBA.com ids.

Writes data/bdl-cache/player_games_<season>.csv in the same format as the
nba-editorial-bots season file, so the unchanged builders (prepare_data.py ->
nightly_build.py) read it through NBA_STREAKS_SEASON_CSV_DIR. Only seasons from
2026-27 on come from here; history/ stays the source for everything before.

What it does, each run:
  1. Pull from BDL (GET /v1/games, /v1/stats):
       cache present -> only the last 3 nights (US Eastern), so stat corrections
                        are picked up; wider if runs were missed (up to 21 days)
       no cache / --full -> the whole season
     The cache (data/bdl-cache/, gitignored, kept between runs by actions/cache)
     holds the slimmed BDL rows. It is NEVER committed: raw BDL data stays out of git.
  2. Keep only Final games; drop the NBA Cup Championship (does not count) and
     play-in games; postseason -> PO, everything else -> RS (Cup group and
     knockout games count as regular season, as before).
  3. Zero-minute rows are did-not-play and are left out (the season file lists
     only players who played), with two exceptions that keep the pages unchanged:
       - a 0:00 row with a recorded stat (he was on the floor);
       - a 0:00 row for a player NBA.com lists as having played in that game: a few
         seconds on the floor round to 0:00 and BDL cannot tell that apart from a
         DNP (no DNP reasons). Confirmed once against the id reference, then kept
         in data/bdl/sub-minute-appearances.json (ids only) so it never flips.
  4. Ids: BDL player and game ids -> NBA.com ids through the permanent maps in
     data/bdl/ (committed: ids and names only, no stats). New players and games
     are matched automatically by name + team + game against the nba-editorial-bots
     season file (used ONLY as an id reference, never for stats), then by a unique
     name in history/Players.csv. A player who cannot be matched is left out and
     listed in data/bdl-cache/unmatched.json (the workflow posts it to an issue);
     the build carries on without him. A game with no NBA.com id yet gets a
     placeholder id ("99" + BDL id) until the reference has it.

Rate limits: the trial key allows 5 requests/minute (GOAT: 600). Calls start at
the fast pace; on HTTP 429 the run waits 61 s and drops to one call every 13 s for
the rest of the run. So the same code runs at whichever limit the key has.

The key comes from env BALLDONTLIE_API_KEY. It is sent only in the Authorization
header and never printed, written or put in a URL.

  python bdl_season.py            # nightly: last 3 nights (full season if no cache)
  python bdl_season.py --full     # re-pull the whole season
  python bdl_season.py --offline  # no BDL calls: rebuild the CSV from the cache
Exit: 0 ok, 1 failed.
"""
import os
import re
import sys
import json
import time
import argparse
import datetime
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.balldontlie.io/v1"
CACHE_DIR = os.path.join(BASE, "data", "bdl-cache")      # gitignored, never committed
MAP_DIR = os.path.join(BASE, "data", "bdl")               # committed: ids + names only
PLAYER_MAP = os.path.join(MAP_DIR, "player-map.json")
GAME_MAP = os.path.join(MAP_DIR, "game-map.json")
SUB_MINUTE = os.path.join(MAP_DIR, "sub-minute-appearances.json")
SEED_NAME_MAP = os.path.join(BASE, "data", "bdl-shadow", "name-map.json")
UNMATCHED = os.path.join(CACHE_DIR, "unmatched.json")
RUN_REPORT = os.path.join(CACHE_DIR, "run-report.md")

FIRST_SEASON = 2026            # 2026-27 is the first season read from BDL
WINDOW_NIGHTS = 3              # nightly re-pull: last 3 nights
MAX_CATCHUP_DAYS = 21          # further behind than this -> full season pull
FAST_GAP = 0.11                # s between calls at 600/min
SLOW_GAP = 13.0                # s between calls at 5/min (after the first 429)

# NBA Cup Championship games (do not count). BDL files the final as an ordinary
# non-postseason game; the official record gives it a 006 game id and leaves it out
# of regular-season stats. (date, home, visitor) as BDL lists them.
CUP_FINALS = {
    2026: [("2026-12-11", "BOS", "SAS")],
}

# BDL abbreviations are the NBA.com ones; NBA.com team ids.
TEAM_ID = {
    "ATL": 1610612737, "BOS": 1610612738, "CLE": 1610612739, "NOP": 1610612740, "CHI": 1610612741,
    "DAL": 1610612742, "DEN": 1610612743, "GSW": 1610612744, "HOU": 1610612745, "LAC": 1610612746,
    "LAL": 1610612747, "MIA": 1610612748, "MIL": 1610612749, "MIN": 1610612750, "BKN": 1610612751,
    "NYK": 1610612752, "ORL": 1610612753, "IND": 1610612754, "PHI": 1610612755, "PHX": 1610612756,
    "POR": 1610612757, "SAC": 1610612758, "SAS": 1610612759, "OKC": 1610612760, "TOR": 1610612761,
    "UTA": 1610612762, "MEM": 1610612763, "WAS": 1610612764, "DET": 1610612765, "CHA": 1610612766,
}

STAT_KEYS = ("pts", "reb", "ast", "stl", "blk", "fg3m", "fga", "fta", "oreb", "dreb", "pf", "turnover")
# Kept in the cache for the BoxScoreLab export only (scripts/export_nba_boxscores.py).
# Not in STAT_KEYS on purpose: played() and the Stat Streaks CSV never read them.
EXTRA_KEYS = ("fgm", "fg3a", "ftm", "plus_minus")
# Cache layout version. 2 = rows carry EXTRA_KEYS and games carry final scores. An
# older cache is re-pulled in full once, so every game has them.
CACHE_FIELDS = 2
OUT_COLS = ["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "TEAM_ABBREVIATION", "GAME_ID", "GAME_DATE",
            "MATCHUP", "MIN", "FGA", "FTA", "FG3M", "REB", "AST", "STL", "BLK", "PTS", "SEASON_TYPE"]


def season_label(y):
    return f"{y}-{(y + 1) % 100:02d}"


def nba_season(d):
    return d.year if d.month >= 7 else d.year - 1


def eastern_yesterday():
    try:
        from zoneinfo import ZoneInfo
        now_et = datetime.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        now_et = datetime.datetime.utcnow() - timedelta(hours=5)
    return now_et.date() - timedelta(days=1)


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
# API client
# --------------------------------------------------------------------------- #
class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: Python would send the key along to the new address."""

    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect).open


class BDL:
    def __init__(self, key):
        self._key = key
        self.gap = float(os.environ.get("BDL_MIN_GAP", FAST_GAP))
        self.last = 0.0
        self.calls = 0
        self.limited = False

    def get(self, path, params):
        qs = urllib.parse.urlencode(params, doseq=True)
        url = f"{API}/{path}?{qs}"
        for attempt in range(8):
            wait = self.gap - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            self.calls += 1
            req = urllib.request.Request(url, headers={
                "Authorization": self._key, "Accept": "application/json",
                "User-Agent": "nba-stat-streaks/1.0"})
            try:
                with OPEN(req, timeout=60) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                # Status code only: never echo the body or the request headers.
                print(f"  {path}: HTTP {e.code} (attempt {attempt + 1})", flush=True)
                if e.code in (401, 403):
                    raise SystemExit(f"Ball Don't Lie refused the key (HTTP {e.code})")
                if e.code in (301, 302, 303, 307, 308):
                    raise SystemExit(f"Ball Don't Lie answered /{path} with a redirect (HTTP {e.code}); not followed")
                if e.code == 429:
                    if not self.limited:
                        print(f"  rate limited: one call every {SLOW_GAP:.0f} s from now on", flush=True)
                    self.limited = True
                    self.gap = max(self.gap, SLOW_GAP)
                    time.sleep(61)
                elif e.code == 400:
                    raise SystemExit(f"Ball Don't Lie rejected the request to /{path} (HTTP 400)")
                else:
                    time.sleep(15 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                print(f"  {path}: network error {type(e).__name__} (attempt {attempt + 1})", flush=True)
                time.sleep(15 * (attempt + 1))
        raise SystemExit(f"Ball Don't Lie /{path} failed 8 times; giving up")

    def pages(self, path, params, label):
        out, cursor, n = [], None, 0
        while True:
            p = dict(params, per_page=100)
            if cursor is not None:
                p["cursor"] = cursor
            js = self.get(path, p)
            data = js.get("data") or []
            out.extend(data)
            n += 1
            cursor = (js.get("meta") or {}).get("next_cursor")
            if n == 1 or n % 10 == 0 or not cursor:
                print(f"  {label}: page {n}, {len(out)} rows", flush=True)
            if not cursor or not data:
                return out


def slim_game(g):
    h, v = g.get("home_team") or {}, g.get("visitor_team") or {}
    return {
        "id": g.get("id"), "date": (g.get("date") or "")[:10], "status": g.get("status"),
        "post": bool(g.get("postseason")), "home": h.get("abbreviation"), "vis": v.get("abbreviation"),
        "home_id": h.get("id"), "vis_id": v.get("id"),
        "home_score": g.get("home_team_score"), "vis_score": g.get("visitor_team_score"),
    }


def slim_stat(r):
    p, t = r.get("player") or {}, r.get("team") or {}
    row = {"pid": p.get("id"), "first": p.get("first_name") or "", "last": p.get("last_name") or "",
           "team": t.get("abbreviation"), "min": r.get("min")}
    for k in STAT_KEYS + EXTRA_KEYS:
        row[k] = r.get(k)
    return row


def stats_game(r):
    """The game embedded in a /v1/stats row (team ids, not abbreviations)."""
    g = r.get("game") or {}
    return {"id": g.get("id"), "date": (g.get("date") or "")[:10], "status": g.get("status"),
            "post": bool(g.get("postseason")), "home_id": g.get("home_team_id"),
            "vis_id": g.get("visitor_team_id"), "home_score": g.get("home_team_score"),
            "vis_score": g.get("visitor_team_score")}


# --------------------------------------------------------------------------- #
# Cache (never committed)
# --------------------------------------------------------------------------- #
def cache_path(season):
    return os.path.join(CACHE_DIR, f"bdl-{season_label(season)}.json")


def load_cache(season):
    p = cache_path(season)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_cache(season, cache):
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = cache_path(season) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, separators=(",", ":"))
    os.replace(tmp, cache_path(season))


def pull(api, season, dates=None):
    """{game_id: game}, {game_id: [rows]} for the whole season or for the given dates."""
    if dates:
        gp = {"dates[]": [d.isoformat() for d in dates]}
        sp = dict(gp)
    else:
        gp = {"seasons[]": [season]}
        sp = dict(gp)
    games = {}
    for g in api.pages("games", gp, "games"):
        if g.get("season") not in (None, season):
            continue
        sg = slim_game(g)
        games[str(sg["id"])] = sg
    stats = {}
    abbr_by_id = {}
    for g in games.values():
        abbr_by_id[g["home_id"]] = g["home"]
        abbr_by_id[g["vis_id"]] = g["vis"]
    for r in api.pages("stats", sp, "stats"):
        g = stats_game(r)
        gid = str(g["id"])
        if gid not in games:
            # game not in the /games answer (should not happen): rebuild it from the stats row
            if (r.get("game") or {}).get("season") not in (None, season):
                continue
            g["home"] = abbr_by_id.get(g["home_id"])
            g["vis"] = abbr_by_id.get(g["vis_id"])
            games[gid] = g
        stats.setdefault(gid, []).append(slim_stat(r))
    return games, stats


def playin_ids(api, season):
    rows = api.pages("stats", {"seasons[]": [season], "season_type": "playin"}, "play-in stats")
    return sorted({str((r.get("game") or {}).get("id")) for r in rows})


def has_export_fields(cache):
    """Every row carries EXTRA_KEYS and every game its scores. Checked on the rows, not
    only on the "fields" marker: a run of older code (another branch, a rollback) can
    re-pull a few nights into a marked cache without them."""
    if cache.get("fields", 1) < CACHE_FIELDS:
        return False
    return (all("home_score" in g for g in cache["games"].values())
            and all(k in r for rows in cache["stats"].values() for r in rows for k in EXTRA_KEYS))


def update_cache(api, season, full, last_night, notes):
    cache = None if full else load_cache(season)
    if cache is not None and cache.get("season") != season:
        cache = None
    if cache is not None and not has_export_fields(cache):
        notes.append("cache predates the BoxScoreLab export fields: full season pull (once)")
        cache = None
    if cache is not None:
        covered = datetime.date.fromisoformat(cache.get("pulled_through", "1900-01-01"))
        # last 3 nights; after missed runs, from 2 nights before the first night not pulled yet
        start = min(last_night, covered + timedelta(days=1)) - timedelta(days=WINDOW_NIGHTS - 1)
        if (last_night - start).days > MAX_CATCHUP_DAYS:
            notes.append(f"cache is {(last_night - covered).days} days behind: full season pull")
            cache = None
    if cache is None:
        print(f"Full season pull {season_label(season)} ...", flush=True)
        games, stats = pull(api, season)
        cache = {"season": season, "games": games, "stats": stats, "playin": [],
                 "full_pull_at": utcnow(), "fields": CACHE_FIELDS}
        notes.append(f"full season pull: {len(games)} games, {sum(len(v) for v in stats.values())} rows")
    else:
        dates = [start + timedelta(days=i) for i in range((last_night - start).days + 1)]
        print(f"Re-pulling {dates[0]} .. {dates[-1]} ({len(dates)} nights) ...", flush=True)
        games, stats = pull(api, season, dates)
        ds = {d.isoformat() for d in dates}
        # replace everything dated in the window, and any game the answer returned
        # (a postponed game moves date but keeps its id)
        drop = {gid for gid, g in cache["games"].items() if g["date"] in ds} | set(games)
        for gid in drop:
            cache["games"].pop(gid, None)
            cache["stats"].pop(gid, None)
        cache["games"].update(games)
        cache["stats"].update(stats)
        notes.append(f"re-pulled {dates[0]} to {dates[-1]}: {len(games)} games, "
                     f"{sum(len(v) for v in stats.values())} rows")
    # play-in ids, once postseason games show up
    post = [gid for gid, g in cache["games"].items() if g["post"]]
    if post and not set(post) <= set(cache.get("playin_checked", [])):
        cache["playin"] = playin_ids(api, season)
        cache["playin_checked"] = post
    cache["pulled_through"] = max(last_night, datetime.date.fromisoformat(
        cache.get("pulled_through", "1900-01-01"))).isoformat()
    cache["updated_at"] = utcnow()
    return cache


# --------------------------------------------------------------------------- #
# Id matching
# --------------------------------------------------------------------------- #
SUFFIX = {"jr", "sr", "ii", "iii", "iv", "v"}


def norm(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'\u2019`]", "", s)
    s = re.sub(r"[^a-z ]+", " ", s)
    return " ".join(t for t in s.split() if t not in SUFFIX)


def minutes_seconds(v):
    """BDL 'min' -> seconds. '33:24' -> 2004, '33' -> 1980, None/''/'00' -> 0."""
    if v in (None, ""):
        return 0
    s = str(v).strip()
    try:
        if ":" in s:
            m, sec = s.split(":", 1)
            return int(float(m or 0)) * 60 + int(float(sec or 0))
        return int(round(float(s) * 60))
    except ValueError:
        return 0


def played(r):
    """On the floor: any time played, or a recorded stat on a 0:00 line."""
    return minutes_seconds(r["min"]) > 0 or any(num(r.get(s)) > 0 for s in STAT_KEYS)


def num(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return 0


class Reference:
    """NBA.com ids from the nba-editorial-bots season file (ids only) and history."""

    def __init__(self, season):
        self.season = season
        self._rows = None
        self._hist = None
        self.note = ""

    def rows(self):
        if self._rows is None:
            self._rows = {}
            self.games = {}
            try:
                import fetch_nightly as F
                F.SEASON_CSV_DIR = os.environ.get("BDL_REFERENCE_CSV_DIR", "")   # never our own output
                df, _ = F.load_season(season_label(self.season))
                for r in df.to_dict("records"):
                    team = r["TEAM_ABBREVIATION"]
                    self._rows.setdefault((r["GAME_DATE"], team), []).append(r)
                    m = str(r["MATCHUP"])
                    if " vs. " in m:
                        home, vis = team, m.split(" vs. ")[1].strip()
                    elif " @ " in m:
                        vis, home = team, m.split(" @ ")[1].strip()
                    else:
                        continue
                    self.games[(r["GAME_DATE"], home, vis)] = str(r["GAME_ID"]).zfill(10)
                self.note = f"id reference: nba-editorial-bots season file ({len(df)} lines)"
            except Exception as e:      # reference down: new ids wait, the build goes on
                self.note = f"id reference unavailable ({type(e).__name__}); new players/games wait"
                self.games = {}
        return self._rows

    def game_id(self, date, home, vis):
        self.rows()
        return self.games.get((date, home, vis))

    def history_names(self):
        """{normalized name: [(personId, display name)]} for players in the last two seasons."""
        if self._hist is None:
            import pandas as pd
            pl = pd.read_csv(os.path.join(BASE, "history", "Players.csv.gz"), low_memory=False)
            hs = pd.read_csv(os.path.join(BASE, "history", "PlayerStatistics_hist.csv.gz"),
                             usecols=["personId", "gameDate"], low_memory=False)
            recent = set(hs.loc[hs["gameDate"].astype(str) >= "2024-10-01", "personId"].dropna().astype(int))
            self._hist = {}
            for r in pl.itertuples():
                pid = int(r.personId)
                if pid not in recent:
                    continue
                nm = f"{r.firstName} {r.lastName}".strip()
                self._hist.setdefault(norm(nm), []).append((pid, nm))
        return self._hist


def line_key(r):
    return (num(r.get("pts", r.get("PTS"))), num(r.get("reb", r.get("REB"))), num(r.get("ast", r.get("AST"))),
            num(r.get("stl", r.get("STL"))), num(r.get("blk", r.get("BLK"))), num(r.get("fg3m", r.get("FG3M"))))


def ref_line(r):
    return (num(r["PTS"]), num(r["REB"]), num(r["AST"]), num(r["STL"]), num(r["BLK"]), num(r["FG3M"]))


def match_in_game(bdl_row, cands, taken):
    """NBA (id, name, how) for one BDL row among the reference rows of the same team and
    game, or None. Conservative: name evidence is always required."""
    full = norm(f"{bdl_row['first']} {bdl_row['last']}")
    first, last = norm(bdl_row["first"]), norm(bdl_row["last"])
    free = [c for c in cands if int(c["PLAYER_ID"]) not in taken]
    if not free:
        return None
    by = lambda f: [c for c in free if f(c)]
    for how, f in (
        ("name", lambda c: norm(c["PLAYER_NAME"]) == full),
        ("name order", lambda c: sorted(norm(c["PLAYER_NAME"]).split()) == sorted(full.split())),
    ):
        hit = by(f)
        if len(hit) == 1:
            return int(hit[0]["PLAYER_ID"]), hit[0]["PLAYER_NAME"], how
    line = line_key(bdl_row)
    last_tok = last.split()[-1] if last else ""
    same_last = by(lambda c: last_tok and last_tok in norm(c["PLAYER_NAME"]).split())
    if len(same_last) == 1:
        c = same_last[0]
        cn = norm(c["PLAYER_NAME"]).split()
        if (first and cn and cn[0][:1] == first[:1]) or ref_line(c) == line:
            return int(c["PLAYER_ID"]), c["PLAYER_NAME"], "last name + team + game"
    # name parts in common + identical stat line, unique on the team that night
    toks = set(full.split())
    hit = by(lambda c: toks & set(norm(c["PLAYER_NAME"]).split()) and ref_line(c) == line)
    if len(hit) == 1:
        return int(hit[0]["PLAYER_ID"]), hit[0]["PLAYER_NAME"], "partial name + stat line + team + game"
    return None


def load_json(p, default):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def write_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def seed_player_map(pmap):
    """First run: the eight name variants found by the shadow test."""
    for e in load_json(SEED_NAME_MAP, []):
        k = str(e["bdl_id"])
        if k not in pmap:
            pmap[k] = {"nba_id": int(e["nba_id"]), "name": e["nba_name"], "bdl_name": e["bdl_name"],
                       "how": "shadow-test name map", "first_seen": None}


# --------------------------------------------------------------------------- #
# Season CSV
# --------------------------------------------------------------------------- #
def counted_games(cache, season):
    """[(gid, game, season_type)] for games that count, plus a list of skip notes."""
    finals = {tuple(x) for x in CUP_FINALS.get(season, [])}
    playin = set(cache.get("playin", []))
    out, skipped = [], []
    for gid, g in sorted(cache["games"].items(), key=lambda kv: (kv[1]["date"], kv[0])):
        if (g["date"], g["home"], g["vis"]) in finals:
            skipped.append(f"{g['date']} {g['vis']} @ {g['home']}: NBA Cup Championship (does not count)")
            continue
        if gid in playin:
            skipped.append(f"{g['date']} {g['vis']} @ {g['home']}: play-in (does not count)")
            continue
        if str(g.get("status") or "").lower() != "final":
            continue
        out.append((gid, g, "PO" if g["post"] else "RS"))
    return out, skipped


def confirm_sub_minute(r, g, ref, pmap, claimed):
    """NBA id if the reference lists this 0:00 player as having played in the game."""
    cands = ref.rows().get((g["date"], r["team"]), [])
    if not cands:
        return None
    k = str(r["pid"])
    if k in pmap:
        nid = pmap[k]["nba_id"]
        return nid if any(int(c["PLAYER_ID"]) == nid for c in cands) else None
    hit = match_in_game(r, cands, taken=set())
    if hit and hit[0] not in claimed:
        pmap[k] = {"nba_id": hit[0], "name": hit[1], "bdl_name": f"{r['first']} {r['last']}".strip(),
                   "how": hit[2], "first_seen": g["date"]}
        claimed[hit[0]] = k
        return hit[0]
    return None


def build_csv(cache, season, ref, pmap, gmap, notes, submin=None):
    submin = {} if submin is None else submin
    games, skipped = counted_games(cache, season)
    notes.extend(skipped)
    # 1) game ids
    placeholder = 0
    for gid, g, _ in games:
        if gid in gmap:
            continue
        nid = ref.game_id(g["date"], g["home"], g["vis"])
        if nid:
            gmap[gid] = {"nba_id": nid, "date": g["date"], "matchup": f"{g['vis']} @ {g['home']}"}
    # 2) player ids: try every game of a still-unmapped player until one matches
    claimed = {v["nba_id"]: k for k, v in pmap.items()}
    unmapped = {}
    for gid, g, _ in games:
        for r in cache["stats"].get(gid, []):
            k = str(r["pid"])
            if k not in pmap and played(r):
                unmapped.setdefault(k, []).append((g, r))
    unmatched = []
    for k, appearances in sorted(unmapped.items()):
        found, conflict = None, None
        for g, r in appearances:
            cands = ref.rows().get((g["date"], r["team"]), [])
            hit = match_in_game(r, cands, taken=set())
            if hit is None:
                continue
            if found and hit[0] != found[0]:
                conflict = f"matched two NBA ids ({found[0]}, {hit[0]})"
                break
            found = found or hit
        if found and not conflict and found[0] in claimed and claimed[found[0]] != k:
            conflict = f"NBA id {found[0]} already belongs to BDL player {claimed[found[0]]}"
        if not found and not conflict:
            r0 = appearances[0][1]
            hist = ref.history_names().get(norm(f"{r0['first']} {r0['last']}"), [])
            if len(hist) == 1 and hist[0][0] not in claimed:
                found = (hist[0][0], hist[0][1], "unique name in history (last two seasons)")
        r0 = appearances[0][1]
        bdl_name = f"{r0['first']} {r0['last']}".strip()
        if found and not conflict:
            first_seen = min(g["date"] for g, _ in appearances)
            pmap[k] = {"nba_id": found[0], "name": found[1], "bdl_name": bdl_name, "how": found[2],
                       "first_seen": first_seen}
            claimed[found[0]] = k
            print(f"  new player id: {bdl_name} ({r0['team']}) -> {found[0]} [{found[2]}]", flush=True)
        else:
            unmatched.append({
                "bdl_id": int(k), "bdl_name": bdl_name, "team": r0["team"], "games": len(appearances),
                "first_game": min(g["date"] for g, _ in appearances),
                "last_game": max(g["date"] for g, _ in appearances),
                "reason": conflict or "no NBA.com match by name + team + game yet",
            })
    # 3) rows
    rows, zero_with_stats, dnp, sub_minute = [], 0, 0, 0
    for gid, g, stype in games:
        nba_gid = gmap.get(gid, {}).get("nba_id")
        if not nba_gid:
            nba_gid = "99" + gid.zfill(8)
            placeholder += 1
        seen = set()
        for r in cache["stats"].get(gid, []):
            secs = minutes_seconds(r["min"])
            if not played(r):
                key = f"{gid}:{r['pid']}"
                if key not in submin:
                    nid = confirm_sub_minute(r, g, ref, pmap, claimed)
                    if nid:
                        submin[key] = {"nba_id": nid, "date": g["date"], "team": r["team"]}
                        print(f"  sub-minute appearance: {r['first']} {r['last']} ({r['team']}) {g['date']}",
                              flush=True)
                if key not in submin:
                    dnp += 1                       # zero minutes, nothing recorded: did not play
                    continue
                sub_minute += 1
            if secs <= 0:
                zero_with_stats += 1               # 0:00 but a recorded stat: he was on the floor
            m = pmap.get(str(r["pid"]))
            if not m:
                continue                           # unmatched: listed, left out
            if m["nba_id"] in seen:
                notes.append(f"duplicate line for NBA id {m['nba_id']} in BDL game {gid}; second dropped")
                continue
            seen.add(m["nba_id"])
            team = r["team"]
            home = team == g["home"]
            opp = g["vis"] if home else g["home"]
            rows.append({
                "PLAYER_ID": m["nba_id"], "PLAYER_NAME": m["name"], "TEAM_ID": TEAM_ID.get(team, ""),
                "TEAM_ABBREVIATION": team, "GAME_ID": nba_gid, "GAME_DATE": g["date"],
                "MATCHUP": f"{team} vs. {opp}" if home else f"{team} @ {opp}",
                "MIN": secs // 60,                 # whole minutes, truncated (as the season file)
                "FGA": num(r.get("fga")), "FTA": num(r.get("fta")), "FG3M": num(r.get("fg3m")),
                "REB": num(r.get("reb")), "AST": num(r.get("ast")), "STL": num(r.get("stl")),
                "BLK": num(r.get("blk")), "PTS": num(r.get("pts")), "SEASON_TYPE": stype,
            })
    rows.sort(key=lambda x: (x["GAME_DATE"], x["GAME_ID"], x["TEAM_ID"], x["PLAYER_ID"]))
    if placeholder:
        notes.append(f"{placeholder} game(s) without an NBA.com game id yet (placeholder ids)")
    if zero_with_stats:
        notes.append(f"{zero_with_stats} zero-minute row(s) with a recorded stat kept as appearances")
    if sub_minute:
        notes.append(f"{sub_minute} 0:00 row(s) kept as appearances: NBA.com lists them as played (seconds)")
    notes.append(f"{dnp} zero-minute rows left out as did-not-play")
    return rows, unmatched


def write_csv(rows, path):
    import csv
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="re-pull the whole season")
    ap.add_argument("--offline", action="store_true", help="no BDL calls: rebuild from the cache")
    a = ap.parse_args(argv)

    last_night = eastern_yesterday()
    current = nba_season(last_night)
    pmap = load_json(PLAYER_MAP, {})
    gmap = load_json(GAME_MAP, {})
    submin = load_json(SUB_MINUTE, {})
    seed_player_map(pmap)
    api = None
    if not a.offline:
        key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
        if not key:
            raise SystemExit("BALLDONTLIE_API_KEY is not set")
        api = BDL(key)

    report = [f"# Ball Don't Lie pull, {utcnow()}", ""]
    all_unmatched = []
    for season in range(FIRST_SEASON, current + 1):
        notes = []
        if a.offline:
            cache = load_cache(season)
            if cache is None:
                raise SystemExit(f"--offline: no cache for {season_label(season)}")
        else:
            # finished seasons are pulled once (full) and then left alone
            done = load_cache(season)
            if season < current and done is not None and not a.full:
                cache = done
            else:
                cache = update_cache(api, season, a.full, min(last_night, datetime.date(season + 1, 6, 30)), notes)
                save_cache(season, cache)
        ref = Reference(season)
        rows, unmatched = build_csv(cache, season, ref, pmap, gmap, notes, submin)
        if ref.note:
            notes.append(ref.note)
        write_csv(rows, os.path.join(CACHE_DIR, f"player_games_{season_label(season)}.csv"))
        last = max((r["GAME_DATE"] for r in rows), default="none")
        print(f"{season_label(season)}: {len(rows)} player lines, "
              f"{len({r['GAME_ID'] for r in rows})} games, through {last}", flush=True)
        # games on last night that BDL has not finished yet
        if season == current:
            ln = last_night.isoformat()
            open_games = [g for g in cache["games"].values()
                          if g["date"] == ln and str(g.get("status") or "").lower() != "final"]
            if open_games:
                notes.append(f"{len(open_games)} game(s) on {ln} not Final at BDL yet; next run picks them up")
                print(f"::warning::{len(open_games)} game(s) on {ln} not Final at Ball Don't Lie yet", flush=True)
        for u in unmatched:
            u["season"] = season_label(season)
        all_unmatched.extend(unmatched)
        report += [f"## {season_label(season)}", "", f"- {len(rows)} player lines through {last}"]
        report += [f"- {n}" for n in notes] + [""]
        for n in notes:
            print(f"  {n}", flush=True)

    write_json(PLAYER_MAP, pmap)
    write_json(GAME_MAP, gmap)
    write_json(SUB_MINUTE, submin)
    write_json(UNMATCHED, all_unmatched)
    if api is not None:
        report.append(f"BDL calls this run: {api.calls}" + (" (rate limited: 5/min pace)" if api.limited else ""))
        print(f"BDL calls: {api.calls}", flush=True)
    report.append(f"Players without an NBA.com id (left out): {len(all_unmatched)}")
    with open(RUN_REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    if all_unmatched:
        print(f"::warning::{len(all_unmatched)} Ball Don't Lie player(s) without an NBA.com id were left out "
              f"(listed in the issue)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
