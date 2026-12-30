"""
bdl_fives_past.py - TEST ONLY: can the ten players on the court at each shot come from Ball Don't
Lie's play-by-play (2025-26 on)? Compared shot by shot with Ramiro Bentes' play-by-play.

  python bdl_fives_past.py 2025            # pull what is not cached, compare
  python bdl_fives_past.py 2025 --offline  # from the cache

Starters come from BDL's lineups feed and every substitution play moves the five. Nothing is
guessed: a game is left without fives ("rejected") when BDL's own data does not add up, that is
when a team has no five starters, a player leaves who is not on the floor or enters who is, a team
is not at five, or somebody shoots, rebounds or commits a turnover from the bench. The rates are
given for all games and for the accepted ones. Raw answers stay in data/shots-cache/.
"""
import argparse
import collections
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import bdl_shots_past as P

RAMIRO = "https://github.com/ramirobentes/nba_data/releases/download/pbp/pbp_%s_%d.parquet"
COLS = ["game_id", "game_date", "event_num", "msg_type", "period", "clock", "player1_name", "shot_result", "is_field_goal",
        "lineup_home", "lineup_away", "team_home", "team_away", "order"]
TRI = {"GS": "GSW", "NY": "NYK", "NO": "NOP", "SA": "SAS", "UTAH": "UTA", "WSH": "WAS", "PHO": "PHX", "BRK": "BKN", "CHO": "CHA"}


def ramiro(season):
    import pandas as pd
    frames = []
    for kind in ("regular", "playoffs"):
        try:
            with urllib.request.urlopen(RAMIRO % (kind, season + 1), timeout=300) as r:
                df = pd.read_parquet(io.BytesIO(r.read()), columns=COLS)
            df["post"] = kind == "playoffs"
            frames.append(df)
        except urllib.error.HTTPError as e:
            print("Ramiro %s: HTTP %d" % (kind, e.code))
    return pd.concat(frames, ignore_index=True)


def ids(s):
    """'1628369 Jayson Tatum, ...' -> frozenset of five NBA.com ids, or None."""
    parts = [p.strip().split(" ")[0] for p in s.split(",")] if isinstance(s, str) else []
    return frozenset(map(int, parts)) if len(parts) == 5 and all(p.isdigit() for p in parts) and len(set(parts)) == 5 else None


def slim(p):
    who = [x.get("id") if isinstance(x, dict) else x for x in p.get("participants") or []]
    return [p.get("order"), p.get("period"), p.get("clock"), p.get("type") or "", int(bool(p.get("shooting_play"))),
            int(bool(p.get("scoring_play"))), [int(x) for x in who if x]]


def pull(api, season, want):
    """{BDL game id: {"plays", "lineup"}}; lineup rows are [player, team, starter, name]."""
    name = "plays-%d.json.gz" % season
    c = P.load(name, {})
    todo = [g for g in want if not (c.get(str(g)) or {}).get("plays")]
    print("%d: %d games to pull, %d kept" % (season, len(todo), len(c)), flush=True)

    def plays(g):
        out, cursor = [], None
        while True:
            js = api.get("v1/plays", dict({"game_id": g}, **({"cursor": cursor} if cursor else {})))
            out += js.get("data") or []
            nxt = (js.get("meta") or {}).get("next_cursor")
            if not nxt or nxt == cursor or not js.get("data"):
                return g, [slim(p) for p in out]
            cursor = nxt

    def lineups(gs):
        out = {g: [] for g in gs}
        for r in api.pages("nba/v1/lineups", {"game_ids[]": gs}):
            p, g = r.get("player") or {}, r.get("game_id") or (r.get("game") or {}).get("id")
            if g in out:
                out[g].append([p.get("id"), (r.get("team") or {}).get("id"), int(bool(r.get("starter"))),
                               ("%s %s" % (p.get("first_name") or "", p.get("last_name") or "")).strip()])
        return out
    try:
        with ThreadPoolExecutor(P.WORKERS) as ex:
            for i in range(0, len(todo), 100):
                part = todo[i:i + 100]
                lu = {}
                for got in ex.map(lineups, [part[j:j + 4] for j in range(0, len(part), 4)]):
                    lu.update(got)
                for g, rows in ex.map(plays, part):
                    c[str(g)] = {"plays": rows, "lineup": lu.get(g) or []}
                P.save(name, c)
                print("  %d/%d games, %d calls" % (i + len(part), len(todo), api.calls), flush=True)
    finally:
        P.save(name, c)
    return c


def left(clock):
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(clock or "").strip())
    return int(m.group(1) or 0) * 60 + float(m.group(2)) if m else None


def ordered(plays):
    """Plays by game clock; BDL's own order within the same second. A play without a clock takes the
    time of the one before it. Changes made at 0:00 come after the period's last plays."""
    out, last = [], {}
    for p in sorted(plays, key=lambda p: int(p[0] or 0)):
        per = p[1] or 0
        c = left(p[2])
        c = last.get(per, 720.0 if per <= 4 else 300.0) if c is None else c
        last[per] = c
        out.append((per, c, p))
    out.sort(key=lambda x: (x[0], -x[1], x[1] == 0 and x[2][3] == "Substitution"))
    return out


def walk(game, pmap):
    """(shots [(period, clock, shooter, made, {team: five}, change that second)], [why it does not add up])."""
    five, team, why = collections.defaultdict(set), {}, []
    for b, t, starter, _ in game["lineup"]:
        team[b] = t
        if starter:
            five[t].add(b)
    if len(five) != 2 or any(len(v) != 5 for v in five.values()):
        return [], ["not five starters a team"]
    rows = ordered(game["plays"])
    changes = {(per, int(c)) for per, c, p in rows if p[3] == "Substitution"}
    out = []
    for i, (per, c, p) in enumerate(rows):
        kind, who = p[3].lower(), p[6]
        if kind == "substitution":
            if len(who) != 2 or team.get(who[0]) is None or team.get(who[0]) != team.get(who[1]):
                why.append("a substitution without two known players")
                continue
            a, b = who
            f = five[team[a]]
            if a in f or b not in f:
                why.append("a player enters who is on, or leaves who is off")
            f.discard(b)
            f.add(a)
            continue
        if any(len(v) != 5 for v in five.values()):
            why.append("not five on the floor")
        acts = p[4] or "rebound" in kind or "turnover" in kind or kind == "traveling"
        if acts and who and who[0] in team and who[0] not in five[team[who[0]]]:
            why.append("a play by a player who is on the bench")
        if p[4] and who and not kind.startswith("free throw"):
            out.append((per, int(c), who[0], p[5], {t: frozenset(v) for t, v in five.items()}, (per, int(c)) in changes, i))
    named = [(per, c, pmap.get(w), m, [frozenset(pmap.get(x, -x) for x in v) for v in f.values()], ch, i) for per, c, w, m, f, ch, i in out]
    return named, sorted(set(why))


def num(v):
    s = str(v).split(" ")[0]
    return int(s) if s.isdigit() else None


def run(season, offline, study=None):
    df = ramiro(season)
    df["gid"] = df.game_id.astype(str).str.zfill(10)
    api = None if offline else P.Client()
    theirs = P.bdl_games(api, season)
    abbr = {t: k for k, t in P.TEAM.items()}
    tri = {}
    for name, nid in {"ATL": 37, "BOS": 38, "CLE": 39, "NOP": 40, "CHI": 41, "DAL": 42, "DEN": 43, "GSW": 44, "HOU": 45, "LAC": 46,
                      "LAL": 47, "MIA": 48, "MIL": 49, "MIN": 50, "BKN": 51, "NYK": 52, "ORL": 53, "IND": 54, "PHI": 55, "PHX": 56,
                      "POR": 57, "SAC": 58, "SAS": 59, "OKC": 60, "TOR": 61, "UTA": 62, "MEM": 63, "WAS": 64, "DET": 65, "CHA": 66}.items():
        tri[name] = 1610612700 + nid
    assert len(abbr) == 30 and set(tri.values()) == set(abbr)
    ours, shots = [], {}
    for gid, g in df.groupby("gid", sort=True):
        t = [tri[TRI.get(x, x)] for x in (g.team_home.iloc[0], g.team_away.iloc[0])]
        ours.append({"id": gid, "date": str(g.game_date.iloc[0])[:10], "teams": frozenset(t), "post": bool(g.post.iloc[0])})
        f = g[g.is_field_goal == 1].sort_values("order")
        shots[gid] = [(int(p), P.clock(c), num(p1), int(r == "Made"), ids(lh), ids(la)) for p, c, p1, r, lh, la in
                      zip(f.period, f.clock, f.player1_name, f.shot_result, f.lineup_home, f.lineup_away)]
    m = P.match_games(ours, theirs)
    c = P.load("plays-%d.json.gz" % season, {}) if offline else pull(api, season, [b["id"] for b in m.values()])
    # players: by name among everyone in Ramiro's season, then by the shots they took
    byname = collections.defaultdict(set)
    for col in ("lineup_home", "lineup_away"):
        for s in df[col].dropna().unique():
            for x in s.split(","):
                a, _, b = x.strip().partition(" ")
                if a.isdigit():
                    byname[P.norm(b)].add(int(a))
    pmap, _ = P.players_by_shots([
        ([{"p": s[0], "c": s[1], "pid": s[2], "m": s[3], "x": 0, "y": 0} for s in shots[g]],
         [{"p": p[1], "c": P.clock(p[2] or 0), "pid": p[6][0], "m": p[5], "x": 0, "y": 0} for p in (c.get(str(b["id"])) or {"plays": []})["plays"]
          if p[4] and p[6] and not p[3].lower().startswith("free throw")]) for g, b in m.items()])
    unnamed, conflict = {}, []
    for g in c.values():
        for b, _, _, name in g["lineup"]:
            hit = byname.get(P.norm(name), set())
            if len(hit) == 1:
                if b in pmap and pmap[b] not in hit:
                    conflict.append(name)
                pmap[b] = next(iter(hit))
            elif b not in pmap:
                unnamed[name] = 1
    n = {k: collections.Counter() for k in ("all", "accepted", "all playoffs", "accepted playoffs")}
    whys, off, missing = collections.Counter(), collections.Counter(), []
    for g in ours:
        raw = c.get(str(m[g["id"]]["id"])) if g["id"] in m else None
        if not raw or not raw["plays"]:
            missing.append(g["id"])
            named, why = [], ["no BDL plays"]
        else:
            named, why = walk(raw, pmap)
        whys.update(why)
        ix = collections.defaultdict(list)
        for s in named:
            ix[s[:4]].append(s)
        cnt = collections.Counter(s[:4] for s in shots[g["id"]])
        seen, k = collections.Counter(), collections.Counter(games=1)
        for s in shots[g["id"]]:
            i, seen[s[:4]] = seen[s[:4]], seen[s[:4]] + 1
            if not s[4] or not s[5]:
                k["ramiro has none"] += 1
                continue
            k["shots"] += 1
            t = ix.get(s[:4], [])
            if len(t) != cnt[s[:4]]:
                k["not found"] += 1
                if study is not None and not why:
                    study.append((g["id"], s, None, raw))
                continue
            ok = {s[4], s[5]} == set(t[i][4])
            k["same" if ok else "different"] += 1
            if study is not None and not why and (t[i][5] or not ok):
                study.append((g["id"], s, t[i], raw))
            if t[i][5]:
                k["sub that second"] += 1
                k["sub that second, different"] += not ok
        if k["different"] or k["not found"]:
            off[g["id"]] = k["different"]
        for key in ("all",) + (() if why else ("accepted",)):
            n[key].update(k)
            if g["post"]:
                n[key + " playoffs"].update(k)
    rep = {"season": season, "games": len(ours), "no_bdl_plays": missing, "rejected_because": dict(whys), "counts": {k: dict(v) for k, v in n.items()},
           "pct": {k: round(100 * v["same"] / v["shots"], 4) if v["shots"] else None for k, v in n.items()},
           "games_with_a_different_five": sum(1 for v in off.values() if v), "worst": off.most_common(12),
           "name_conflicts": sorted(set(conflict))[:20], "unmatched": sorted(unnamed)[:30]}
    if study is not None:
        run.shots, run.post = shots, {g["id"]: g["post"] for g in ours}
        return rep, pmap, whys, m, c
    print("FIVES " + json.dumps(rep, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("season", type=int)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    sys.exit(run(a.season, a.offline))
