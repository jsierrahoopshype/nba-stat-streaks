"""
bdl_extra_shots.py - TEST ONLY, offline: shots Ball Don't Lie has and the archive doesn't. Real ones
missing today, or duplicates? Ramiro Bentes' play-by-play decides: a shot is real when he has as many
at that shooter, period, clock and result as BDL. Prints counts.

  python bdl_extra_shots.py 2016
"""
import collections
import json
import sys

import bdl_fives_past as F
import bdl_shots_past as P


def main(season):
    df = P.archive(season=season)
    ours = P.our_games(df)
    m = P.match_games(ours, P.load("games-%d.json.gz" % season))
    c = P.load("shots-%d.json.gz" % season)
    by = {str(k).zfill(10): g for k, g in df.groupby("GAME_ID")}
    P.settle(ours, m, c, by)
    ram = F.ramiro(season)
    ram = ram[ram.is_field_goal == 1]
    his = collections.Counter((str(g).zfill(10), int(p), P.clock(k), F.num(w), int(r == "Made"))
                              for g, p, k, w, r in zip(ram.game_id, ram.period, ram.clock, ram.player1_name, ram.shot_result))
    his_games = {k[0] for k in his}
    shots = {g["id"]: (P.our_shots(by[g["id"]]), [P.theirs_shot(r) for r in c.get(str(m[g["id"]]["id"]), [])]) for g in ours if g["id"] in m}
    pmap, _ = P.players_by_shots(shots.values())
    n, dist, games = collections.Counter(), collections.Counter(), set()
    for gid, (a, b) in shots.items():
        for t in b:
            t["pid"] = pmap.get(t["pid"], -t["pid"])
        _, _, lb = P.pair(a, b)
        bc = collections.Counter((t["p"], t["c"], t["pid"], t["m"]) for t in b)
        for j in lb:
            t = b[j]
            k = (t["p"], t["c"], t["pid"], t["m"])
            n["extra"] += 1
            n["at Ramiro's too" if his[(gid, *k)] >= bc[k] else "game not at Ramiro's" if gid not in his_games else "not at Ramiro's"] += 1
            n["repeats another BDL shot" if bc[k] > 1 else "single"] += 1
            n["made" if t["m"] else "missed"] += 1
            n["no spot"] += t["x"] is None
            dist[t["zb"] or "(no zone)"] += 1
            games.add(gid)
    print("EXTRA " + json.dumps({"season": season, "games": len(games), "counts": dict(n), "zones": dist.most_common(8)}))


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
