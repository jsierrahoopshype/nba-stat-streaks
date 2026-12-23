"""
fetch.py - pull Ball Don't Lie's full box-score history (1946-47 to 2025-26). TEST ONLY.

Raw answers go to data/bdl-history/raw/ (gitignored, kept between runs in the Actions
cache, never committed or uploaded). Nothing the site or any game builds from is read
or written.

  python data/bdl-history/fetch.py --probe     # 9 slow calls: what the answers look like
  python data/bdl-history/fetch.py             # full pull; continues where the last run stopped

Rules it enforces itself:
  - at most 190 requests/minute over all threads (the key is shared with live jobs)
  - the full pull only runs 08:00-23:50 Madrid, and not before START_AFTER
  - HTTP 429: every thread waits 65 s, then goes on
  - progress is saved every FLUSH_PAGES pages, so a stopped run loses almost nothing

The key comes from env BALLDONTLIE_API_KEY, is sent only in the Authorization header and
is never printed or written. Only status codes are logged, never bodies or headers.
Exit: 0 done, 3 paused (run again to continue), 1 failed.
"""
import argparse
import datetime
import gzip
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

API = "https://api.balldontlie.io/v1"
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
STATE = os.path.join(RAW, "state.json")
MADRID = ZoneInfo("Europe/Madrid")
START_AFTER = datetime.datetime(2026, 12, 23, 18, 30, tzinfo=MADRID)
FIRST, LAST = 1946, 2025              # BDL names a season by its start year
MAX_PER_MIN = 190
WORKERS = 3
FLUSH_PAGES = 20
STATS = ("min", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "reb",
         "ast", "stl", "blk", "turnover", "pf", "pts")


class Paused(Exception):
    pass


def window_open(now=None):
    now = now or datetime.datetime.now(MADRID)
    return now >= START_AFTER and (8, 0) <= (now.hour, now.minute) < (23, 50)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: Python would send the key along to the new address."""

    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect).open


class Client:
    def __init__(self, key, gap, check_window):
        self._key, self.gap, self.check_window = key, gap, check_window
        self.lock = threading.Lock()
        self.next_at = 0.0
        self.calls = self.limited = 0

    def _slot(self):
        """Hand out call times at least `gap` apart, over all threads."""
        with self.lock:
            at = max(time.monotonic(), self.next_at)
            self.next_at = at + self.gap
        time.sleep(max(0.0, at - time.monotonic()))

    def get(self, path, params):
        url = f"{API}/{path}?{urllib.parse.urlencode(params, doseq=True)}"
        for attempt in range(10):
            if self.check_window and not window_open():
                raise Paused("outside the allowed hours (Madrid)")
            self._slot()
            self.calls += 1
            req = urllib.request.Request(url, headers={
                "Authorization": self._key, "Accept": "application/json",
                "User-Agent": "stat-history-test/1.0"})
            try:
                with OPEN(req, timeout=60) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                print(f"  /{path}: HTTP {e.code} (attempt {attempt + 1})", flush=True)
                if e.code in (301, 302, 303, 307, 308, 400, 401, 403, 404):
                    raise SystemExit(f"Ball Don't Lie refused /{path} (HTTP {e.code})")
                if e.code == 429:
                    with self.lock:
                        self.limited += 1
                        self.next_at = max(self.next_at, time.monotonic() + 65)
                else:
                    time.sleep(10 * (attempt + 1))
            except (OSError, ValueError) as e:   # network trouble or a cut-off answer
                print(f"  /{path}: {type(e).__name__} (attempt {attempt + 1})", flush=True)
                time.sleep(10 * (attempt + 1))
        raise Paused(f"/{path} failed 10 times in a row")


def write_json(name, obj):
    tmp = os.path.join(RAW, name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(tmp, os.path.join(RAW, name))


class State:
    """What is done. A page is written to its file before the state moves past it, so a
    crash can only repeat pages; readers drop repeats by stat id."""

    def __init__(self):
        self.lock = threading.Lock()
        self.d = {}
        if os.path.exists(STATE):
            with open(STATE, encoding="utf-8") as f:
                self.d = json.load(f)

    def get(self, job):
        with self.lock:
            return dict(self.d.get(job, {}))

    def put(self, job, val):
        with self.lock:
            self.d[job] = val
            write_json("state.json", self.d)


def slim_stat(r):
    p, t, g = r.get("player") or {}, r.get("team") or {}, r.get("game") or {}
    return [r.get("id"), g.get("id"), p.get("id"), t.get("id")] + [r.get(k) for k in STATS]


def slim_game(g):
    return [g.get("id"), (g.get("date") or "")[:10], g.get("season"), g.get("status"),
            bool(g.get("postseason")), (g.get("home_team") or {}).get("id"),
            (g.get("visitor_team") or {}).get("id"), g.get("home_team_score"),
            g.get("visitor_team_score")]


def pull(api, st, job, path, params, slim):
    s = st.get(job)
    if s.get("done"):
        return
    cursor, rows, pages, buf = s.get("cursor"), s.get("rows", 0), s.get("pages", 0), []
    fp = os.path.join(RAW, job + ".jsonl.gz")

    def flush(done):
        nonlocal buf
        if buf:
            with gzip.open(fp, "at", encoding="utf-8") as f:
                f.writelines(json.dumps(b, separators=(",", ":")) + "\n" for b in buf)
        buf = []
        st.put(job, {"cursor": cursor, "rows": rows, "pages": pages, "done": done})

    try:
        while True:
            p = dict(params, per_page=100)
            if cursor is not None:
                p["cursor"] = cursor
            js = api.get(path, p)
            data = js.get("data") or []
            buf.extend(slim(x) for x in data)
            rows, pages = rows + len(data), pages + 1
            cursor = (js.get("meta") or {}).get("next_cursor")
            if not cursor or not data:
                flush(True)
                print(f"  {job}: done, {rows} rows, {pages} pages", flush=True)
                return
            if pages % FLUSH_PAGES == 0:
                flush(False)
    except BaseException:
        flush(False)
        raise


def full(key):
    if not window_open():
        print("Outside the allowed hours (after 18:30 on Dec 23, then 08:00-23:50 Madrid). Nothing pulled.")
        return 3
    api, st = Client(key, 60.0 / MAX_PER_MIN, True), State()
    t0 = time.monotonic()
    jobs = [("teams", "teams", {}, lambda t: t), ("players", "players", {}, lambda p: {
        k: p.get(k) for k in ("id", "first_name", "last_name", "position", "height", "weight",
                              "jersey_number", "college", "country", "draft_year", "draft_round",
                              "draft_number")})]
    for y in range(LAST, FIRST - 1, -1):
        jobs.append((f"games-{y}", "games", {"seasons[]": [y]}, slim_game))
        jobs.append((f"stats-{y}", "stats", {"seasons[]": [y]}, slim_stat))
        if y >= 2019:                      # play-in games do not exist before 2019-20
            jobs.append((f"playin-{y}", "stats", {"seasons[]": [y], "season_type": "playin"}, slim_stat))
    paused = None
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(pull, api, st, *j) for j in jobs]
        for f in futs:
            try:
                f.result()
            except Paused as e:
                paused = str(e)
    mins = (time.monotonic() - t0) / 60
    print(f"{api.calls} calls in {mins:.1f} min ({api.calls / max(mins, .01):.0f}/min), "
          f"HTTP 429 seen {api.limited} time(s)")
    if paused:
        print(f"Paused: {paused}. Progress saved; run again to continue.")
        return 3
    print("Full pull complete.")
    return 0


def probe(key):
    """Counts and field presence only: no stat lines are printed."""
    api = Client(key, 13.0, False)
    t = api.get("teams", {"per_page": 100}).get("data") or []
    for x in t:
        print("team", x.get("id"), x.get("abbreviation"), "|", x.get("full_name"), "|", x.get("conference"))
    for y in (1946, 1952, 1975, 2007):
        g = api.get("games", {"seasons[]": [y], "per_page": 100})
        rows = g.get("data") or []
        ids = sorted({(x.get(s) or {}).get("abbreviation") or "?" for x in rows for s in ("home_team", "visitor_team")})
        print(f"games {y}: {len(rows)} on page 1, more={bool((g.get('meta') or {}).get('next_cursor'))}, teams {ids}")
        s = api.get("stats", {"seasons[]": [y], "per_page": 100})
        rows = s.get("data") or []
        null = {k: sum(r.get(k) is None for r in rows) for k in STATS}
        zero = {k: sum(r.get(k) in (0, "0", "00", "0:00", "") for r in rows) for k in STATS}
        print(f"stats {y}: {len(rows)} rows; blank {null}; zero {zero}")
        if rows:
            print("  keys:", sorted(rows[0]), "player:", sorted(rows[0].get("player") or {}),
                  "game:", sorted(rows[0].get("game") or {}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    if not key:
        print("BALLDONTLIE_API_KEY is not set")
        return 1
    os.makedirs(RAW, exist_ok=True)
    return probe(key) if a.probe else full(key)


if __name__ == "__main__":
    sys.exit(main())
