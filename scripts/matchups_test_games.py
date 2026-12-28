"""TEST ONLY (step 1): for each 2026-27 game, how the pairs that met only in it compare with the site."""
import collections, glob, json, os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, BASE)
import bdl_season as S, bdl_matchups as M
site = sys.argv[1]
K = ["poss", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "ast", "tov"]
cur = {}
for f in glob.glob(site + "/data/p/*.json"):
    d = json.load(open(f)); me = str(d["playerId"])
    for side in ("asOff", "asDef"):
        for r in d[side]:
            w = r["byWindow"].get("ytd") or {}
            cur[(me, r["id"]) if side == "asOff" else (r["id"], me)] = [w.get("games") or 0] + [w.get(k) or 0 for k in K]
api = M.Client(os.environ["BALLDONTLIE_API_KEY"].strip())
pm = {k: str(v["nba_id"]) for k, v in S.load_json(S.PLAYER_MAP, {}).items()}
games = {k: g for k, g in M.pull_games(api, 2026).items() if str(g["status"]).lower() == "final"}
rows = M.pull_matchups(api, games)
met = collections.defaultdict(list)
for gid, rr in rows.items():
    for r in rr:
        met[(pm.get(str(r[0])), pm.get(str(r[1])))].append((gid, r[2:]))
res = {}
order = [M.KEYS.index(k) for k in K]
for p, l in met.items():
    if len(l) != 1 or p not in cur: continue
    gid, v = l[0]; v = [v[i] for i in order]; s = cur[p]
    a = res.setdefault(gid, collections.Counter()); a["n"] += 1
    if s[0] == 0: a["absent_on_site"] += 1; continue
    if s[0] > 1: a["more_games_on_site"] += 1; continue
    bad = [k for i, k in enumerate(K) if abs(v[i] - s[i + 1]) > (0.051 if k == "poss" else 0)]
    a["same" if not bad else "diff"] += 1
    for k in bad: a["d_" + k] += 1
    for i, k in enumerate(K): a["b_" + k] += v[i]; a["s_" + k] += s[i + 1]
ast = collections.Counter(); 
for g in sorted(games, key=lambda g: games[g]["date"]):
    x = games[g]; a = res.get(g, {})
    print("GAME", json.dumps({"id": g, "date": x["date"], "m": "%s@%s" % (x["vis"], x["home"]), "rows": len(rows.get(g, [])), **{k: round(v, 1) for k, v in a.items()}}))
