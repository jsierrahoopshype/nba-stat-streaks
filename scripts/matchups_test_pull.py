"""TEST ONLY (step 1): pull seasons and write our own per-pair season totals for comparison."""
import collections, json, os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import bdl_season as S, bdl_matchups as M
out = os.path.join(BASE, "data", "matchups-cache", "test"); os.makedirs(out, exist_ok=True)
api = M.Client(os.environ["BALLDONTLIE_API_KEY"].strip())

# shape only: field names and types, no values
js = api.get("nba/v1/matchups", {"seasons[]": [2026], "per_page": 1})
print(json.dumps({k: type(v).__name__ for k, v in js["data"][0].items()}))
print(json.dumps({k: type(v).__name__ for k, v in js["data"][0]["stats"].items()}))

pm = {k: v.get("nba_id") for k, v in S.load_json(os.path.join(BASE, "data/bdl-history/player-map.json"), {}).items()}
pm.update({k: v["nba_id"] for k, v in S.load_json(S.PLAYER_MAP, {}).items()})
gm = {k: v["nba_id"] for k, v in S.load_json(S.GAME_MAP, {}).items()}

def job(season, po_only):
    games = M.pull_games(api, season)
    playin = {str((r.get("game") or {}).get("id")) for r in
              api.pages("v1/stats", {"seasons[]": [season], "season_type": "playin"})} if season < 2026 else set()
    want = {}
    for gid, g in games.items():
        if gid in playin: g["phase"] = "PLAYIN"
        elif g["post"]: g["phase"] = "PO"
        else: g["phase"] = "RS"
        if str(g["status"]).lower() == "final" and (g["phase"] == "PO" or (not po_only and g["phase"] == "RS")):
            want[gid] = g
    rows = M.pull_matchups(api, want)
    pairs, glist, unm = {}, [], collections.Counter()
    for gid, g in sorted(want.items()):
        rr = rows.get(gid, [])
        glist.append({"id": gid, "nba": gm.get(gid), "date": g["date"], "m": "%s @ %s" % (g["vis"], g["home"]),
                      "phase": g["phase"], "rows": len(rr), "pts": sum(r[3] for r in rr),
                      "score": (g["home_score"] or 0) + (g["vis_score"] or 0), "poss": round(sum(r[2] for r in rr), 1),
                      "decimals": max([len(str(float(r[2])).split(".")[1]) for r in rr] or [0])})
        cup = [g["date"], sorted([g["home"], g["vis"]])] in [
            ["2023-12-09", ["IND", "LAL"]], ["2024-12-17", ["MIL", "OKC"]], ["2025-12-16", ["NYK", "SAS"]], ["2026-12-11", ["BOS", "SAS"]]]
        ph = "CUP" if cup else g["phase"]
        for r in rr:
            a, b = (pm.get(str(x)) or "b%s" % x for x in r[:2])
            for x, y in zip(r[:2], (a, b)):
                if str(y).startswith("b"): unm[y] += 1
            c = pairs.setdefault("%s|%s|%s" % (ph, a, b), [0] * 11)
            c[0] += 1
            for i, v in enumerate(r[2:], 1): c[i] = round(c[i] + v, 4)
    json.dump({"season": season, "keys": ["games"] + list(M.KEYS), "games": glist, "unmatched": unm, "pairs": pairs},
              open(os.path.join(out, "s%d%s.json" % (season, "po" if po_only else "")), "w"), separators=(",", ":"))
    print(season, "games", len(want), "with matchups", len(rows), "pairs", len(pairs), "unmatched", dict(unm), "calls", api.calls, flush=True)

job(2026, False)
for s in (2025, 2024): job(s, False)
for s in range(2018, 2024): job(s, True)
