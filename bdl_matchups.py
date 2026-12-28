"""
bdl_matchups.py - who guarded whom, from Ball Don't Lie, as season totals in NBA.com ids.

For the HoopsMatic Matchups section (repo nba-matchups). Separate from the Stat Streaks
update on purpose: its own workflow (.github/workflows/matchups-bdl.yml), its own cache
(data/matchups-cache/, gitignored), and it only READS the id maps in data/bdl/.

Each run:
  1. lists the season's games (GET /v1/games) and picks the final ones that count: the
     NBA Cup Championship and play-in games are left out, postseason = PO, the rest RS;
  2. pulls GET /nba/v1/matchups for the games of the last 7 days, for every counted game
     that has no matchups yet, and for the whole season with --full (or with no cache);
     one row per offensive player, defender and game;
  3. adds the rows up per pair, RS and PO apart, and writes our own export.

The key comes from env BALLDONTLIE_API_KEY, travels only in the Authorization header, never
follows a redirect, and is never printed or written. Only status codes are logged.
"""
import argparse
import datetime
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
WINDOW_DAYS = 7
BATCH = 8                      # games per request series
WORKERS = 4
MAX_PER_MIN = 400              # the plan allows 600; the key is shared with other jobs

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
            except (OSError, ValueError) as e:       # network trouble or a cut-off answer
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
    """{game id: [rows]}; a game Ball Don't Lie has nothing for yet is left out."""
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
