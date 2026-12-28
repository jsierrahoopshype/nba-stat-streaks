"""
bdl_matchups.py - who guarded whom, from Ball Don't Lie, as season totals in NBA.com ids.

For the HoopsMatic Matchups section (repo nba-matchups). Separate from the Stat Streaks
update on purpose: its own workflow (.github/workflows/matchups-bdl.yml), its own cache
(data/matchups-cache/, gitignored), and it only READS the id maps in data/bdl/.

Its output, exports/matchups/<season>/, is what nba-matchups reads:

  until.csv, after.csv   regular-season totals per pair for the games up to and after CUTOFF
  po.csv                 playoff totals per pair
  players.json           NBA.com id -> [name, country, position] of everyone in them
  manifest.json          every finished game: counted, still waiting (and why) or left out;
                         row counts and checksums of the files. No timestamps, so a run
                         that finds nothing new changes nothing.

Totals only: never Ball Don't Lie's own rows or answers. A game counts only when all of it
can be used: a game with no matchups yet, with far too few of them, or with a player who has
no NBA.com id yet waits, whole, and is listed.

Each run:
  1. lists the season's games (GET /v1/games) and picks the final ones that count: the
     NBA Cup Championship and play-in games are left out, postseason = PO, the rest RS;
  2. pulls GET /nba/v1/matchups for the games of the last 7 days, for every counted game
     that has no matchups yet, and for the whole season with --full (or with no cache);
     one row per offensive player, defender and game;
  3. adds the rows up per pair and writes the export.

  python bdl_matchups.py            # last 7 days + games still without matchups
  python bdl_matchups.py --full     # the whole season again
  python bdl_matchups.py --offline  # rebuild the export from the cache, no calls

The key comes from env BALLDONTLIE_API_KEY, travels only in the Authorization header, never
follows a redirect, and is never printed or written. Only status codes are logged.
"""
import argparse
import datetime
import hashlib
import http.client
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import bdl_season as S

HOST = "https://api.balldontlie.io"
BASE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE, "data", "matchups-cache")
OUT_DIR = os.path.join(BASE, "exports", "matchups")
WINDOW_DAYS = 7
# NBA.com rewrote its 2026-27 numbers on Dec 21-22, 2026. nba-matchups keeps a frozen
# NBA.com base for the games up to this date until Ball Don't Lie has caught up, so the
# two parts are exported apart. Seasons not listed here have everything in after.csv.
CUTOFF = {2026: "2026-12-21"}
# Fewer than this is a cut-off answer, not a game. The lowest over 3,000+ games
# (2024-25 to 2026-27) is 84 rows and 404 possessions.
MIN_ROWS, MIN_POSS = 60, 300
KEEP = 0.9
HOLD_DAYS = 3                   # the same smaller answer this long is a correction
BATCH = 8                      # games per request series
WORKERS = 4
MAX_PER_MIN = 200              # the plan allows 600; Stat Streaks uses the same key

# our short name -> field in the answer's "stats"
FIELDS = (("poss", "partial_possessions"), ("pts", "player_points"),
          ("fgm", "matchup_field_goals_made"), ("fga", "matchup_field_goals_attempted"),
          ("fg3m", "matchup_three_pointers_made"), ("fg3a", "matchup_three_pointers_attempted"),
          ("ftm", "matchup_free_throws_made"), ("fta", "matchup_free_throws_attempted"),
          ("ast", "matchup_assists"), ("tov", "matchup_turnovers"))
KEYS = tuple(k for k, _ in FIELDS)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: Python would send the key along to the new address."""

    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect).open


class Client:
    def __init__(self, key):
        self._key = key
        self.gap = 60.0 / MAX_PER_MIN
        self.lock = threading.Lock()
        self.next_at = 0.0
        self.calls = 0

    def get(self, path, params):
        url = "%s/%s?%s" % (HOST, path, urllib.parse.urlencode(params, doseq=True))
        for attempt in range(8):
            with self.lock:
                at = max(time.monotonic(), self.next_at)
                self.next_at = at + self.gap
                self.calls += 1
            time.sleep(max(0.0, at - time.monotonic()))
            req = urllib.request.Request(url, headers={
                "Authorization": self._key, "Accept": "application/json",
                "User-Agent": "nba-matchups/1.0"})
            try:
                with OPEN(req, timeout=60) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                print("  /%s: HTTP %d (attempt %d)" % (path, e.code, attempt + 1), flush=True)
                if e.code in (301, 302, 303, 307, 308, 400, 401, 403, 404):
                    raise SystemExit("Ball Don't Lie refused /%s (HTTP %d)" % (path, e.code)) from None
                if e.code == 429:
                    with self.lock:
                        self.next_at = max(self.next_at, time.monotonic() + 65)
                else:
                    time.sleep(8 * (attempt + 1))
            except (OSError, ValueError, http.client.HTTPException) as e:  # network trouble or a cut-off answer
                print("  /%s: %s (attempt %d)" % (path, type(e).__name__, attempt + 1), flush=True)
                time.sleep(8 * (attempt + 1))
        raise SystemExit("Ball Don't Lie /%s failed 8 times; giving up" % path)

    def pages(self, path, params):
        out, cursor = [], None
        while True:
            p = dict(params, per_page=100)
            if cursor is not None:
                p["cursor"] = cursor
            js = self.get(path, p)
            data = js.get("data") or []
            out.extend(data)
            nxt = (js.get("meta") or {}).get("next_cursor")
            if not nxt or not data or nxt == cursor:
                return out
            cursor = nxt


def slim_row(r):
    """[offensive player, defender, numbers in KEYS order] in Ball Don't Lie ids."""
    st = r["stats"]
    return [r["player_id"], r["opponent_player_id"]] + [st.get(f) or 0 for _, f in FIELDS]


def pull_games(api, season):
    return {str(g["id"]): S.slim_game(g) for g in api.pages("v1/games", {"seasons[]": [season]})
            if g.get("season") in (None, season)}


def pull_matchups(api, ids):
    """{game id: [rows]}; a game Ball Don't Lie has nothing for is left out."""
    ids = sorted(ids, key=int)
    batches = [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]
    out = {}

    def one(batch):
        got = {}
        for r in api.pages("nba/v1/matchups", {"game_ids[]": batch}):
            if r.get("player_id") and r.get("opponent_player_id"):
                got.setdefault(str(r["game_id"]), {})[(r["player_id"], r["opponent_player_id"])] = slim_row(r)
        return got

    with ThreadPoolExecutor(WORKERS) as ex:
        for i, got in enumerate(ex.map(one, batches), 1):
            for gid, rows in got.items():
                out[gid] = [rows[k] for k in sorted(rows)]
            if i % 20 == 0 or i == len(batches):
                print("  matchups: %d/%d batches, %d games, %d calls so far"
                      % (i, len(batches), len(out), api.calls), flush=True)
    return out


def pull_players(api, ids):
    """{BDL player id: [country, position]}, for players nba-matchups has never seen."""
    ids, out = sorted(ids), {}
    for i in range(0, len(ids), 50):
        for p in api.pages("v1/players", {"player_ids[]": ids[i:i + 50]}):
            out[str(p["id"])] = [p.get("country") or "", p.get("position") or ""]
    return out


# --------------------------------------------------------------------------- #
# Which games count
# --------------------------------------------------------------------------- #
def is_final(g):
    return str(g.get("status") or "").lower() == "final"


def left_out(gid, g, season, playin):
    """Why a finished game does not count, or ""."""
    if (g["date"], g["home"], g["vis"]) in {tuple(x) for x in S.CUP_FINALS.get(season, [])}:
        return "NBA Cup Championship"
    return "play-in" if gid in playin else ""


def playin_ids(api, season):
    rows = api.pages("v1/stats", {"seasons[]": [season], "season_type": "playin"})
    return sorted({str((r.get("game") or {}).get("id")) for r in rows})


def short(rows):
    """Too little to be a whole game."""
    return len(rows) < MIN_ROWS or sum(r[2] for r in rows) < MIN_POSS


def cut_off(new, old):
    """A new answer clearly smaller than the last one: a cut-off answer, not a correction."""
    return len(new) < KEEP * len(old) or sum(r[2] for r in new) < KEEP * sum(r[2] for r in old)


def update(api, season, full, today):
    """The season's cache: {"games", "rows", "playin", "players"}."""
    path = os.path.join(CACHE_DIR, "%s.json" % S.season_label(season))
    cache = S.load_json(path, None)
    if cache is None:
        cache = {"rows": {}, "players": {}}
    cache["games"] = pull_games(api, season)
    if not cache["games"]:
        return None
    cache["playin"] = playin_ids(api, season) if today.month in (4, 5, 6) or \
        any(g["post"] for g in cache["games"].values()) else []
    count = {k for k, g in cache["games"].items()
             if is_final(g) and not left_out(k, g, season, set(cache["playin"]))}
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    ask = {k for k in count if full or short(cache["rows"].get(k) or []) or cache["games"][k]["date"] >= since}
    print("%s: %d finished games count; asking for %d" % (S.season_label(season), len(count), len(ask)), flush=True)
    got = pull_matchups(api, ask) if ask else {}
    # An empty or cut-off answer never replaces good rows. The same smaller answer again after
    # HOLD_DAYS is a real correction; an empty one never is. The manifest lists what is held.
    held, was = cache.setdefault("held", {}), {}
    for k in sorted(ask, key=int):
        old, new = cache["rows"].get(k) or [], got.get(k) or []
        was[k] = held.pop(k, None)
        if not old or (new and not cut_off(new, old)):
            continue
        size = [len(new), round(sum(r[2] for r in new), 1)]
        since_day = was[k][0] if was[k] and was[k][1:] == size else today.isoformat()
        waited = (today - datetime.date.fromisoformat(since_day)).days
        if not short(new) and waited >= HOLD_DAYS:
            continue
        held[k] = [since_day] + size
        got.pop(k, None)
    if held:
        print("  kept the last good rows of %d game(s) with an empty or cut-off answer: %s" % (len(held), ", ".join(held)))
    cache["rows"].update(got)
    cache["held"] = {k: v for k, v in held.items() if k in count}
    cache["rows"] = {k: v for k, v in cache["rows"].items() if k in count}
    ids = {str(x) for rows in cache["rows"].values() for r in rows for x in r[:2]}
    new = {int(x) for x in ids if x not in cache["players"]}
    if new:
        cache["players"].update(pull_players(api, new))
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    return cache


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
def tidy(v):
    """One decimal at most, and 4 rather than 4.0."""
    v = round(float(v), 1)
    return int(v) if v == int(v) else v


def add_up(games_rows, pmap):
    """{(offensive id, defender id): [games, numbers...]} in NBA.com ids."""
    tot = {}
    for rows in games_rows:
        for r in rows:
            key = (pmap[str(r[0])], pmap[str(r[1])])
            c = tot.setdefault(key, [0] * (1 + len(KEYS)))
            c[0] += 1
            for i, v in enumerate(r[2:], 1):
                c[i] += v
    return tot


def as_csv(tot):
    lines = [",".join(("off", "def", "games") + KEYS)]
    for (o, d) in sorted(tot):
        lines.append(",".join(str(x) for x in [o, d] + [tidy(v) for v in tot[(o, d)]]))
    return "\n".join(lines) + "\n"


def export(cache, season, pmap, gmap, out_dir=OUT_DIR):
    """Write exports/matchups/<season>/; returns the manifest, or None before the first game."""
    label, cutoff = S.season_label(season), CUTOFF.get(season)
    ids = {k: int(v["nba_id"]) for k, v in pmap.items()}
    parts = {"until": {}, "after": {}, "po": {}}
    games, waiting, out, held = [], [], [], []
    for gid, g in sorted(cache["games"].items(), key=lambda kv: (kv[1]["date"], int(kv[0]))):
        if not is_final(g):
            continue
        row = {"id": gid, "nba_id": (gmap.get(gid) or {}).get("nba_id"), "date": g["date"],
               "game": "%s @ %s" % (g["vis"], g["home"]), "phase": "PO" if g["post"] else "RS"}
        why = left_out(gid, g, season, set(cache["playin"]))
        if why:
            out.append(dict(row, why=why))
            continue
        rows = cache["rows"].get(gid) or []
        unknown = sorted({str(x) for r in rows for x in r[:2]} - set(ids))
        if not rows:
            why = "no matchups at Ball Don't Lie yet"
        elif short(rows):
            why = "incomplete at Ball Don't Lie"
        elif unknown:
            why = "%d player(s) without an NBA.com id yet" % len(unknown)
        if why:
            waiting.append(dict(row, why=why))
            continue
        part = "po" if g["post"] else "until" if cutoff and g["date"] <= cutoff else "after"
        parts[part][gid] = rows
        games.append(dict(row, part=part, rows=len(rows)))
        if gid in (cache.get("held") or {}):
            held.append(dict(row, rows=len(rows), newest_answer_rows=cache["held"][gid][1]))
    if not games:
        return None
    d = os.path.join(out_dir, label)
    os.makedirs(d, exist_ok=True)
    files, seen = {}, set()
    for name, got in parts.items():
        tot = add_up(got.values(), ids)
        seen |= {x for k in tot for x in k}
        text = as_csv(tot)
        write(os.path.join(d, name + ".csv"), text)
        files[name + ".csv"] = {"pairs": len(tot), "sha256": hashlib.sha256(text.encode()).hexdigest()}
    info = {str(m["nba_id"]): [m["name"]] + (cache["players"].get(k) or ["", ""])
            for k, m in pmap.items() if int(m["nba_id"]) in seen}
    text = json.dumps(info, ensure_ascii=False, indent=0, sort_keys=True) + "\n"
    write(os.path.join(d, "players.json"), text)
    files["players.json"] = {"sha256": hashlib.sha256(text.encode()).hexdigest()}
    manifest = {
        "about": "Who guarded whom: season totals per pair (offensive player, defender) in NBA.com ids, "
                 "for hoopsmatic.com/matchups/. Added up from Ball Don't Lie by bdl_matchups.py.",
        "season": label, "cutoff": cutoff, "through": max(g["date"] for g in games),
        "games_counted": len(games), "games": games, "waiting": waiting, "left_out": out, "held": held, "files": files,
    }
    write(os.path.join(d, "manifest.json"), json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
    return manifest


def write(path, text):
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="ask for the whole season again")
    ap.add_argument("--offline", action="store_true", help="no calls: rebuild the export from the cache")
    a = ap.parse_args(argv)
    season = S.nba_season(S.eastern_yesterday())
    if a.offline:
        cache = S.load_json(os.path.join(CACHE_DIR, "%s.json" % S.season_label(season)), None)
        if cache is None:
            raise SystemExit("--offline: no cache")
    else:
        key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
        if not key:
            raise SystemExit("BALLDONTLIE_API_KEY is not set")
        cache = update(Client(key), season, a.full, S.eastern_yesterday())
    m = export(cache, season, S.load_json(S.PLAYER_MAP, {}), S.load_json(S.GAME_MAP, {})) if cache else None
    if m is None:
        print("%s: no finished game with matchups yet; the last export stays" % S.season_label(season))
        return 0
    lines = ["%s: %d games counted, through %s" % (m["season"], m["games_counted"], m["through"])]
    lines += ["waiting: %s %s (%s)" % (w["date"], w["game"], w["why"]) for w in m["waiting"]]
    lines += ["left out: %s %s (%s)" % (w["date"], w["game"], w["why"]) for w in m["left_out"]]
    lines += ["held, newest answer too small (%d rows, not %d): %s %s" % (h["newest_answer_rows"], h["rows"], h["date"], h["game"])
              for h in m["held"]]
    print("\n".join(lines), flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join("- " + x for x in lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
