"""try_ported.py SEASON - TEST ONLY, offline: Shot Charts' own version of the fives rule on the cached games, against Ramiro's."""
import collections
import json
import sys
import urllib.request

import bdl_fives_past as F
import bdl_shots_past as P
import ported_fives as Q

y = int(sys.argv[1])
study = []
_, by_ramiro, _, m, c = F.run(y, True, study)
truth, shots = F.run.shots, P.load("shots-%d.json.gz" % y)
url = "https://raw.githubusercontent.com/jsierrahoopshype/nba-stat-streaks/main/data/bdl/player-map.json"
site = {k: int(v["nba_id"]) for k, v in json.loads(urllib.request.urlopen(url, timeout=60).read()).items()}
if y == 2025:  # the live map holds this season's players only
    site = {str(b): v for b, v in by_ramiro.items()}
n, why, bad = collections.Counter(), collections.Counter(), []
for gid, b in m.items():
    raw = c.get(str(b["id"]))
    if not raw or not shots.get(str(b["id"])):
        n["not in the cache"] += 1
        continue
    plays = [dict(zip(("order", "period", "clock", "type", "shooting_play", "scoring_play", "participants"), p)) for p in raw["plays"]]
    lu = [{"player": {"id": p}, "team": {"id": t}, "starter": s} for p, t, s, _ in raw["lineup"]]
    mine = [(s["p"], s["c"], site.get(str(s["pid"])), s["m"]) for s in map(P.theirs_shot, shots.get(str(b["id"]), []))]
    got, no = Q.game_fives(plays, lu, mine, site)
    n["games"] += 1
    if no:
        why[no] += 1
        continue
    n["safe"] += 1
    ix = collections.defaultdict(list)
    for s in truth[gid]:
        ix[s[:4]].append(s)
    for s, (_, x, _, z) in zip(mine, got):
        r = ix.get(s)
        if not r or not r[0][4] or not r[0][5]:
            n["not comparable"] += 1
            continue
        ok = {x, z} == {r[0][4], r[0][5]}
        r.pop(0)
        n["same" if ok else "different"] += 1
        if not ok:
            bad.append([gid, s[0], s[1]])
print("PORTED", y, dict(n), dict(why), bad)
