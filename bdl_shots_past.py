"""
bdl_shots_past.py - TEST ONLY: past seasons of shots at Ball Don't Lie against the shot archive
NBA Shot Charts uses today. Changes nothing on any site and in no committed file.

  python bdl_shots_past.py probe                 # which seasons have shots: a few games each
  python bdl_shots_past.py season 2024           # pull what is not cached, compare every game
  python bdl_shots_past.py season 2024 --offline # compare again from the cache

Raw answers stay in data/shots-cache/ (gitignored, kept in the Actions cache only). What is
printed and written to data/shots-past/ is counts, NBA.com game ids and player names.

"Identical" = same shooter, period, clock and result, 2 or 3 points, spot within 1 foot, same basic
zone and same shot type. The percentage is out of every shot either side has, so a shot missing on
one side counts against it. A season passes with no game missing and at least 99.9% identical.

Shooters: a BDL player is the NBA.com player who takes the same shots (game, period, clock, result,
spot), one for the whole archive season. The names are then checked, and any that differ are listed.

At most 180 requests a minute, none between 23:55 and 07:30 in Madrid.
"""
import argparse
import collections
import datetime as dt
import gzip
import itertools
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import bdl_matchups as M

CACHE = os.path.join(M.BASE, "data", "shots-cache")
OUT = os.path.join(M.BASE, "data", "shots-past")
ARCHIVE_URL = "https://huggingface.co/datasets/cdechoch/nba-data-archive/resolve/2cd21e4f8d11ed1d304589433eee51db204fe9c8/merged/shotdetail.parquet"
FIRST, LAST = 1996, 2025
PER_MIN = 180
BATCH, WORKERS = 20, 5
PASS_PCT = 99.9
# BDL's current-franchise ids -> NBA.com's (Seattle is Oklahoma City's, Vancouver Memphis's...)
TEAM = {i + 1: 1610612700 + n for i, n in enumerate(
    [37, 38, 51, 66, 41, 39, 42, 43, 65, 44, 45, 54, 46, 47, 63, 48, 49, 50, 40, 52, 60, 53, 55, 56, 57, 58, 59, 61, 62, 64])}
# one cached shot
SHOT = ("id", "period", "clock", "player_id", "team_id", "made", "shot_value", "coordinate_x", "coordinate_y",
        "shot_type", "shot_zone_basic", "shot_zone_area", "shot_zone_range", "shot_distance")


def quiet():
    t = dt.datetime.now(ZoneInfo("Europe/Madrid")).time()
    return t < dt.time(7, 30) or t >= dt.time(23, 55)


class Client(M.Client):
    def __init__(self):
        key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
        if not key:
            raise SystemExit("BALLDONTLIE_API_KEY is not set")
        super().__init__(key)
        self.gap = 60.0 / PER_MIN

    def get(self, path, params):
        if quiet():
            raise SystemExit("Between 23:55 and 07:30 in Madrid: stopped, the cache is kept.")
        return super().get(path, params)


def load(name, default=None):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        return default
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name)
    with gzip.open(p + ".tmp", "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(data, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def archive(columns=None, season=None):
    import pandas as pd
    p = os.path.join(CACHE, "archive.parquet")
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        req = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "shots-test/1.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(p + ".tmp", "wb") as f:
            while b := r.read(1 << 20):
                f.write(b)
        os.replace(p + ".tmp", p)
    return pd.read_parquet(p, columns=columns, filters=[("_season", "==", season)] if season else None)


# ---------- games ----------

def bdl_games(api, season):
    name = "games-%d.json.gz" % season
    rows = load(name)
    if rows is None:
        rows = [{"id": g["id"], "date": (g.get("date") or "")[:10], "post": bool(g.get("postseason")),
                 "h": (g.get("home_team") or {}).get("id"), "v": (g.get("visitor_team") or {}).get("id"),
                 "hs": g.get("home_team_score"), "vs": g.get("visitor_team_score"), "status": g.get("status")}
                for g in api.pages("v1/games", {"seasons[]": [season]}) if g.get("season") in (None, season)]
        save(name, rows)
    return rows


def our_games(df):
    """[{id, date, teams, post, n}] of one archive season."""
    out = []
    for gid, g in df.groupby("GAME_ID", sort=True):
        d = str(g.GAME_DATE.iloc[0])
        out.append({"id": str(gid).zfill(10), "date": "%s-%s-%s" % (d[:4], d[4:6], d[6:8]),
                    "teams": frozenset(int(t) for t in g.TEAM_ID.unique()), "post": g._season_type.iloc[0] == "po", "n": len(g)})
    return out


def match_games(ours, theirs):
    """{NBA.com game id: BDL game}: same two teams and date, or the only one a day off."""
    by = collections.defaultdict(list)
    for b in theirs:
        by[frozenset((TEAM.get(b["h"]), TEAM.get(b["v"])))].append(b)
    out, used = {}, set()
    for slack in (0, 1):
        for g in ours:
            if g["id"] in out:
                continue
            d = dt.date.fromisoformat(g["date"])
            c = [b for b in by[g["teams"]] if b["date"] and b["id"] not in used
                 and abs((dt.date.fromisoformat(b["date"]) - d).days) == slack]
            if len(c) == 1:
                out[g["id"]] = c[0]
                used.add(c[0]["id"])
    # A postponed game can keep another day at BDL. What is left between two teams is paired in date
    # order when both sides have the same number left; the shots then show whether that was right.
    left = collections.defaultdict(list)
    for g in ours:
        if g["id"] not in out:
            left[(g["teams"], g["post"])].append(g)
    for (teams, post), gs in left.items():
        c = [b for b in by[teams] if b["id"] not in used and b.get("post") == post and str(b.get("status") or "").lower() == "final"]
        if len(c) == len(gs):
            for g, b in zip(sorted(gs, key=lambda g: g["date"]), sorted(c, key=lambda b: b["date"])):
                out[g["id"]] = b
    return out


def pull(api, ids):
    """{BDL game id: [rows]} for these games."""
    got = {i: {} for i in ids}
    for r in api.pages("nba/v1/shot_charts", {"game_ids[]": ids}):
        g = r.get("game_id") or (r.get("game") or {}).get("id")
        if g in got:
            pid = r.get("player_id") or (r.get("player") or {}).get("id")
            tid = r.get("team_id") or (r.get("team") or {}).get("id")
            row = dict(r, player_id=pid, team_id=tid)
            got[g][r["id"]] = [row.get(k) for k in SHOT]
    return {g: [v[k] for k in sorted(v)] for g, v in got.items()}


# ---------- probe ----------

def probe(api):
    df = archive(["_season", "_season_type", "GAME_ID", "GAME_DATE", "TEAM_ID"])
    have, keys = [], None
    print("season  BDL games  matched/ours  regular: shots BDL/ours per sampled game | playoffs", flush=True)
    for season, d in df.groupby("_season"):
        ours, theirs = our_games(d), bdl_games(api, int(season))
        m = match_games(ours, theirs)
        cells, total = [], 0
        for post, n in ((False, 5), (True, 3)):
            g = [x for x in ours if x["post"] == post and x["id"] in m]
            pick = [g[int((i + 0.5) * len(g) / n)] for i in range(n)] if len(g) >= n else g
            got = pull(api, [m[x["id"]]["id"] for x in pick]) if pick else {}
            total += sum(map(len, got.values()))
            cells.append(" ".join("%d/%d" % (len(got[m[x["id"]]["id"]]), x["n"]) for x in pick))
        if total:
            have.append(int(season))
        print("%d-%02d  %5d  %d/%d  %s | %s" % (season, (season + 1) % 100, len(theirs), len(m), len(ours), *cells), flush=True)
    print("SEASONS WITH SHOTS:", have, "calls:", api.calls, flush=True)


# ---------- one season ----------

def fetch_season(api, season, ours, m):
    name = "shots-%d.json.gz" % season
    c = load(name, {})
    todo = [m[g["id"]]["id"] for g in ours if g["id"] in m and str(m[g["id"]]["id"]) not in c]
    print("%d: %d games to pull, %d kept from before" % (season, len(todo), len(c)), flush=True)
    dirty = 0

    def keep(got):
        for k, v in got.items():
            c[str(k)] = v
    try:
        with ThreadPoolExecutor(WORKERS) as ex:
            for i in range(0, len(todo), BATCH * 10):
                part = todo[i:i + BATCH * 10]
                for got in ex.map(lambda b: pull(api, b), [part[j:j + BATCH] for j in range(0, len(part), BATCH)]):
                    keep(got)
                save(name, c)
                print("  %d/%d games, %d calls" % (min(i + len(part), len(todo)), len(todo), api.calls), flush=True)
        # a game whose count differs from ours is asked for again on its own, once
        redo = [m[g["id"]]["id"] for g in ours if g["id"] in m and len(c[str(m[g["id"]]["id"])]) != g["n"]]
        done = set(load("again-%d.json.gz" % season, []))
        redo = [x for x in redo if x not in done]
        if redo:
            print("  asking again for %d games with a different count" % len(redo), flush=True)
            with ThreadPoolExecutor(WORKERS) as ex:
                for got in ex.map(lambda x: pull(api, [x]), redo):
                    for k, v in got.items():
                        dirty += v != c[str(k)]
                    keep(got)
            save("again-%d.json.gz" % season, sorted(done | set(redo)))
            print("  changed on the second answer: %d" % dirty, flush=True)
    finally:
        save(name, c)
    return c


def clock(c):
    c = str(c or "0")
    if ":" in c:
        a, b = c.split(":")
        return int(a) * 60 + int(float(b))
    return int(float(c))


def theirs_shot(r):
    d = dict(zip(SHOT, r))
    x, y = d["coordinate_x"], d["coordinate_y"]
    return {"id": d["id"], "p": d["period"], "c": clock(d["clock"]), "pid": d["player_id"], "m": int(bool(d["made"])),
            "3": int(d["shot_value"] == 3), "x": None if x is None else round((x - 25) * 10),
            "y": None if y is None else round(y * 10), "act": d["shot_type"] or "", "zb": d["shot_zone_basic"] or "",
            "z3": (d["shot_zone_area"], d["shot_zone_range"]), "d": d["shot_distance"]}


def our_shots(g):
    return [{"e": e, "p": p, "c": mi * 60 + s, "pid": pid, "m": m, "3": int(str(st).startswith("3")), "x": x, "y": y,
             "act": act, "zb": zb, "z3": (za, zr), "d": d}
            for e, p, mi, s, pid, m, st, x, y, act, zb, za, zr, d in zip(
                g.GAME_EVENT_ID.tolist(), g.PERIOD.tolist(), g.MINUTES_REMAINING.tolist(), g.SECONDS_REMAINING.tolist(),
                g.PLAYER_ID.tolist(), g.SHOT_MADE_FLAG.tolist(), g.SHOT_TYPE.tolist(), g.LOC_X.tolist(), g.LOC_Y.tolist(),
                g.ACTION_TYPE.tolist(), g.SHOT_ZONE_BASIC.tolist(), g.SHOT_ZONE_AREA.tolist(), g.SHOT_ZONE_RANGE.tolist(),
                g.SHOT_DISTANCE.tolist())]


def far(s, t):
    return 999.0 if s["x"] is None or t["x"] is None or s["y"] is None or t["y"] is None else \
        math.hypot(s["x"] - t["x"], s["y"] - t["y"]) / 10


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s))


def players_by_shots(games):
    """{BDL id: NBA.com id} and the evidence. A shot votes when it is alone in its game at that
    period, clock and result on both sides (and within 1 foot when both have a spot)."""
    votes = collections.defaultdict(collections.Counter)
    for a, b in games:
        ia, ib = collections.defaultdict(list), collections.defaultdict(list)
        for s in a:
            ia[(s["p"], s["c"], s["m"])].append(s)
        for t in b:
            ib[(t["p"], t["c"], t["m"])].append(t)
        for k, v in ib.items():
            w = ia.get(k, [])
            if len(v) == len(w) == 1 and far(w[0], v[0]) <= 1:
                votes[v[0]["pid"]][w[0]["pid"]] += 1
    return {b: v.most_common(1)[0][0] for b, v in votes.items()}, votes


def pair(a, b):
    """[(i, j, kind)], left in a, left in b. 'same' = shooter, period, clock and result."""
    out, la, lb = [], set(range(len(a))), set(range(len(b)))

    def take(kind, cand):
        for *_, i, j in sorted(cand):
            if i in la and j in lb:
                la.discard(i)
                lb.discard(j)
                out.append((i, j, kind))
    ix = collections.defaultdict(list)
    for j, t in enumerate(b):
        ix[(t["p"], t["c"], t["pid"], t["m"])].append(j)
    take("same", [(far(s, b[j]), abs(i - j), i, j) for i, s in enumerate(a) for j in ix.get((s["p"], s["c"], s["pid"], s["m"]), [])])
    for kind, ok in (("clock", lambda s, t: s["pid"] == t["pid"] and s["m"] == t["m"] and abs(s["c"] - t["c"]) <= 30),
                     ("shooter", lambda s, t: s["m"] == t["m"] and abs(s["c"] - t["c"]) <= 2),
                     ("result", lambda s, t: s["pid"] == t["pid"] and abs(s["c"] - t["c"]) <= 2)):
        take(kind, [(abs(a[i]["c"] - b[j]["c"]), far(a[i], b[j]), abs(i - j), i, j)
                    for i in la for j in lb if a[i]["p"] == b[j]["p"] and ok(a[i], b[j])])
    return out, la, lb


def settle(ours, m, c, by):
    """Postponed games BDL keeps under another day can't be told apart by date when the same two
    teams have more than one. Their shots can: each takes the BDL game that shares most shots
    (period, clock, result, spot). Only games matched on another day are looked at."""
    groups = collections.defaultdict(list)
    for g in ours:
        if g["id"] in m and m[g["id"]]["date"] != g["date"]:
            groups[(g["teams"], g["post"])].append(g["id"])
    swapped = []

    def keys(shots):
        return collections.Counter((s["p"], s["c"], s["m"], s["x"], s["y"]) for s in shots)
    for ids in groups.values():
        if not 1 < len(ids) <= 5:
            continue
        cand = [m[i] for i in ids]
        a = [keys(our_shots(by[i])) for i in ids]
        b = [keys(map(theirs_shot, c.get(str(x["id"]), []))) for x in cand]
        best = max(itertools.permutations(range(len(ids))), key=lambda o: sum(sum((a[i] & b[j]).values()) for i, j in enumerate(o)))
        for i, j in enumerate(best):
            if i != j:
                m[ids[i]] = cand[j]
                swapped.append(ids[i])
    return swapped


def compare(season, df, ours, theirs, m, c):
    by = {str(k).zfill(10): g for k, g in df.groupby("GAME_ID")}
    swapped = settle(ours, m, c, by)
    shots, missing, no_shots = {}, [], []
    for g in ours:
        rows = c.get(str(m[g["id"]]["id"]), []) if g["id"] in m else []
        if not rows:
            (no_shots if g["id"] in m else missing).append(g["id"])
            rows = []
        shots[g["id"]] = (our_shots(by[g["id"]]), [theirs_shot(r) for r in rows])
    pmap, votes = players_by_shots(shots.values())
    n, by_phase, bad_games = collections.Counter(), collections.defaultdict(collections.Counter), {}
    types, zones = collections.Counter(), collections.Counter()
    for g in ours:
        a, b = shots[g["id"]]
        for t in b:
            t["pid"] = pmap.get(t["pid"], "bdl%s" % t["pid"])
        pairs, la, lb = pair(a, b)
        k = collections.Counter(ours=len(a), theirs=len(b), only_ours=len(la), only_bdl=len(lb), union=len(pairs) + len(la) + len(lb))
        for i, j, kind in pairs:
            s, t = a[i], b[j]
            core = kind == "same"
            spot, zone, act, three = far(s, t) <= 1, s["zb"] == t["zb"], s["act"].lower() == t["act"].lower(), s["3"] == t["3"]
            k["core"] += core
            k["d_" + kind] += 1
            k["spot"] += spot
            k["spot_exact"] += far(s, t) < 0.05
            k["no_spot"] += t["x"] is None
            k["zone"] += zone
            k["zone3"] += zone and s["z3"] == t["z3"]
            k["type"] += act
            k["value"] += three
            k["dist"] += s["d"] == t["d"]
            k["identical"] += core and spot and zone and act and three
            k["identical_but_type"] += core and spot and zone and three
            if not act:
                types["%s > %s" % (s["act"], t["act"])] += 1
            if not zone:
                zones["%s > %s" % (s["zb"], t["zb"])] += 1
        n.update(k)
        by_phase["playoffs" if g["post"] else "regular"].update(k)
        off = k["union"] - k["identical"]
        if off:
            bad_games[g["id"]] = {"off": off, "ours": len(a), "bdl": len(b)}
    names = {int(p): x for p, x in zip(df.PLAYER_ID, df.PLAYER_NAME)}
    split = {str(b): [[names.get(x), q] for x, q in v.most_common(3)] for b, v in votes.items()
             if v.most_common(1)[0][1] < 0.98 * sum(v.values())}
    twice = [names.get(x) for x, q in collections.Counter(pmap.values()).items() if q > 1]
    gone = len(missing) + len(no_shots)
    pct = 100 * n["identical"] / max(1, n["union"])
    known = {x["id"] for x in m.values()}
    extra = [b for b in theirs if b["id"] not in known and str(b["status"] or "").lower() == "final"]
    moved = {g["id"]: [g["date"], m[g["id"]]["date"], bad_games.get(g["id"], {}).get("off", 0)] for g in ours
             if g["id"] in m and m[g["id"]]["date"] != g["date"]}
    rep = {"season": season, "games": len(ours), "other_date": moved, "told_apart_by_shots": swapped, "missing": missing, "no_shots": no_shots, "identical_pct": round(pct, 4),
           "passes": gone == 0 and pct >= PASS_PCT, "counts": dict(n), "phases": {k: dict(v) for k, v in by_phase.items()},
           "bad_games": len(bad_games), "worst": sorted(bad_games.items(), key=lambda kv: -kv[1]["off"])[:12],
           "types": types.most_common(12), "zones": zones.most_common(8), "players": len(pmap), "split_votes": split,
           "two_bdl_ids": twice, "bdl_only_games": [[b["date"], TEAM.get(b["v"]), TEAM.get(b["h"]), b["post"]] for b in extra][:20],
           "bdl_only_n": len(extra)}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "%d.json" % season), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False)
    print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["probe", "season"])
    ap.add_argument("season", type=int, nargs="?")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    if a.what == "probe":
        return probe(Client())
    df = archive(season=a.season)
    ours, api = our_games(df), None if a.offline else Client()
    theirs = bdl_games(api, a.season)
    m = match_games(ours, theirs)
    c = load("shots-%d.json.gz" % a.season, {}) if a.offline else fetch_season(api, a.season, ours, m)
    if api:
        print("calls: %d" % api.calls)
    compare(a.season, df, ours, theirs, m, c)


if __name__ == "__main__":
    sys.exit(main())
