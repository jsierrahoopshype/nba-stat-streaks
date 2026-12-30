"""
bdl_shadow_fetch.py - Ball Don't Lie trial (shadow test). Read-only side experiment.

Pulls every 2026-27 regular-season player box score from Ball Don't Lie
(GET https://api.balldontlie.io/v1/stats) and writes compact JSON to
data/bdl-shadow/. It does NOT read or write anything the live Stat Streaks
pipeline uses.

Season format (docs.balldontlie.io): seasons are written as the start year,
so 2026-27 is seasons[]=2026. /v1/stats "season_type" can be preseason, regular,
ist, playin or playoffs; left out it returns every non-preseason type. We leave
it out and keep games with postseason == false, so NBA Cup group games (which
count as regular season) are not lost if BDL files them as "ist". Only games
with status "Final" are kept.

Also runs a small history probe (~10 calls, one per sample season) to see how
far back BDL player box scores go and which stats are empty in old seasons.

The key comes from env BALLDONTLIE_API_KEY, is never printed and never follows a redirect. The trial key
allows 5 requests/minute, so calls are spaced at least 13 s apart, and a 429 is
retried after a longer wait.

Usage:
  python scripts/bdl_shadow_fetch.py                 # season + history probe
  python scripts/bdl_shadow_fetch.py --skip-history
"""
import os
import sys
import json
import time
import argparse
import datetime
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.balldontlie.io/v1/stats"
SEASON = 2026                       # = 2026-27 (BDL uses the start year)
MIN_GAP = 13.0                      # seconds between calls (5/min trial cap)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "data", "bdl-shadow")
HISTORY_SEASONS = [1946, 1955, 1965, 1973, 1979, 1985, 1996, 2005, 2015, 2024]

_last_call = [0.0]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: Python would send the key along to the new address."""

    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect).open


def _key():
    k = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    if not k:
        sys.exit("BALLDONTLIE_API_KEY is not set")
    return k


def get(params, key):
    """One GET with throttling. Never logs the key or the headers."""
    qs = urllib.parse.urlencode(params, doseq=True)
    for attempt in range(6):
        wait = MIN_GAP - (time.monotonic() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.monotonic()
        req = urllib.request.Request(f"{API}?{qs}", headers={
            "Authorization": key, "User-Agent": "stat-streaks-shadow/1.0", "Accept": "application/json"})
        try:
            with OPEN(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            # Only the status code is logged: the body could in theory echo request data.
            print(f"  HTTP {e.code} on attempt {attempt + 1}", flush=True)
            if e.code in (401, 403):
                sys.exit(f"BDL refused the key (HTTP {e.code})")
            if e.code in (301, 302, 303, 307, 308):
                sys.exit(f"BDL answered with a redirect (HTTP {e.code}); not followed")
            time.sleep(65 if e.code == 429 else 20)
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  network error on attempt {attempt + 1}: {type(e).__name__}", flush=True)
            time.sleep(20)
    sys.exit("BDL request failed 6 times; giving up")


def slim(row):
    """Keep only what the comparison and the history note need."""
    g, p, t = row.get("game") or {}, row.get("player") or {}, row.get("team") or {}
    return {
        "gid": g.get("id"), "date": (g.get("date") or "")[:10], "status": g.get("status"),
        "post": g.get("postseason"), "home": g.get("home_team_id"), "vis": g.get("visitor_team_id"),
        "pid": p.get("id"), "first": p.get("first_name"), "last": p.get("last_name"),
        "tid": t.get("id"), "team": t.get("abbreviation"),
        "min": row.get("min"), "pts": row.get("pts"), "reb": row.get("reb"), "ast": row.get("ast"),
        "stl": row.get("stl"), "blk": row.get("blk"), "fg3m": row.get("fg3m"),
    }


def fetch_season(key):
    rows, cursor, calls, teams = [], None, 0, {}
    t0 = time.monotonic()
    while True:
        params = {"seasons[]": [SEASON], "per_page": 100}
        if cursor is not None:
            params["cursor"] = cursor
        js = get(params, key)
        calls += 1
        data = js.get("data") or []
        for r in data:
            t = r.get("team") or {}
            if t.get("id") is not None:
                teams[t["id"]] = t.get("abbreviation")
            rows.append(slim(r))
        cursor = (js.get("meta") or {}).get("next_cursor")
        print(f"  page {calls}: {len(data)} rows (total {len(rows)})", flush=True)
        if not cursor or not data:
            break
    secs = time.monotonic() - t0
    kept = [r for r in rows if r["post"] is False and (r["status"] or "").lower() == "final"]
    return {
        "season": SEASON, "season_label": "2026-27",
        "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "calls": calls, "fetch_seconds": round(secs, 1), "min_gap_seconds": MIN_GAP,
        "rows_returned": len(rows), "rows_kept": len(kept),
        "rows_dropped_postseason": sum(1 for r in rows if r["post"] is not False),
        "rows_dropped_not_final": sum(1 for r in rows if r["post"] is False and (r["status"] or "").lower() != "final"),
        "teams": {str(k): v for k, v in sorted(teams.items())},
        "rows": kept,
    }


def history_probe(key):
    """One call per sample season (per_page=100, first page only) to see whether
    box scores exist and which stat fields are filled."""
    out = []
    fields = ["min", "pts", "reb", "ast", "stl", "blk", "fg3m"]
    for s in HISTORY_SEASONS:
        js = get({"seasons[]": [s], "per_page": 100}, key)
        data = js.get("data") or []
        filled = {f: sum(1 for r in data if r.get(f) not in (None, "")) for f in fields}
        nonzero = {f: sum(1 for r in data if r.get(f) not in (None, "", 0, "0", "00", "0:00")) for f in fields}
        dates = sorted((r.get("game") or {}).get("date", "")[:10] for r in data if r.get("game"))
        out.append({
            "season": s, "rows": len(data), "has_more": bool((js.get("meta") or {}).get("next_cursor")),
            "first_date": dates[0] if dates else None, "last_date": dates[-1] if dates else None,
            "games_in_sample": len({(r.get("game") or {}).get("id") for r in data}),
            "filled": filled, "nonzero": nonzero,
        })
        print(f"  history {s}: {len(data)} rows", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-history", action="store_true")
    a = ap.parse_args()
    key = _key()
    os.makedirs(OUT_DIR, exist_ok=True)

    print(f"Fetching BDL /v1/stats seasons[]={SEASON} ...", flush=True)
    season = fetch_season(key)
    with open(os.path.join(OUT_DIR, "season-2026-27.json"), "w", encoding="utf-8") as f:
        json.dump(season, f, separators=(",", ":"))
    print(f"Season: {season['rows_kept']} rows kept, {season['calls']} calls, {season['fetch_seconds']} s", flush=True)

    if not a.skip_history:
        print("History probe ...", flush=True)
        hist = history_probe(key)
        with open(os.path.join(OUT_DIR, "history-probe.json"), "w", encoding="utf-8") as f:
            json.dump({"fetched_at_utc": season["fetched_at_utc"], "seasons": hist}, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
