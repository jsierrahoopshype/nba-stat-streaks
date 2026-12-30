"""
bdl_fives_safe.py - TEST ONLY: a game-by-game rule, from Ball Don't Lie's data alone, for when its
play-by-play can be trusted for the ten players at every shot; then those games against Ramiro
Bentes', which the rule never sees.

  python bdl_fives_safe.py 2025            # needs plays (bdl_fives_past.py) in the cache; pulls missing shots
  python bdl_fives_safe.py 2025 --offline  # cache only; --proxy: Ramiro's shot list stands in for BDL's

A game is safe when all of this holds, otherwise all its fives come from elsewhere:
  1 five starters a team, every change is one known player on the floor for one teammate off it,
    always five a team, and nobody on the bench shoots, rebounds or loses the ball (walk)
  2 every shot in BDL's shot chart is one play in its play-by-play: same shooter, period and
    result, clocks at most 3 seconds apart, and no other play could be it
  3 no shot shares its second with a substitution listed before it, and no substitution falls
    between the two clocks: BDL sometimes lists a change ahead of the shot it followed
"""
import argparse
import collections
import json
import sys

import bdl_fives_past as F
import bdl_shots_past as P


def game_fives(raw, shots):
    """([five frozensets per shot, BDL ids], None) or (None, reason). shots: [(period, clock, shooter, made)]."""
    named, why = F.walk(raw, _Same())
    if why:
        return None, "1 " + why[0]
    rows = F.ordered(raw["plays"])
    subs = collections.defaultdict(list)
    for i, (per, c, p) in enumerate(rows):
        if p[3] == "Substitution":
            subs[per].append((int(c), i))
    plays = collections.defaultdict(list)
    for t in named:
        plays[(t[0], t[2], t[3])].append(t)
    ours = collections.defaultdict(list)
    for n, (per, c, who, made) in enumerate(shots):
        ours[(per, who, made)].append((c, n))
    out = [None] * len(shots)
    for k, want in ours.items():
        got = list(plays.get(k, []))
        # the exact second first, then what is left within 3 seconds, which must be the only one
        rest = []
        for c, n in sorted(want, reverse=True):
            hit = next((t for t in got if t[1] == c), None)
            if hit:
                got.remove(hit)
                out[n] = (hit, c)
            else:
                rest.append((c, n))
        for c, n in rest:
            near = [t for t in got if abs(t[1] - c) <= 3]
            if len(near) != 1 or sum(abs(near[0][1] - d) <= 3 for d, _ in rest) != 1:
                return None, "2 a shot without its own play"
            got.remove(near[0])
            out[n] = (near[0], c)
    for n, (t, c) in enumerate(out):
        lo, hi = sorted((t[1], c))
        for sec, i in subs[t[0]]:
            if (sec == t[1] and i < t[6]) or (lo != hi and lo <= sec <= hi):
                return None, "3 a change listed before a shot in the same second"
    if any(len(set().union(*t[4])) != 10 for t, _ in out):
        return None, "1 not ten players"
    return [frozenset(t[4]) for t, _ in out], None


class _Same(dict):
    """walk() without translating ids."""
    def get(self, k, default=None):
        return k


def main(season, offline, proxy):
    study = []
    _, pmap, _, m, c = F.run(season, True, study)
    back = {}
    for b, n in pmap.items():
        back.setdefault(n, b)
    truth, post = F.run.shots, F.run.post
    if not proxy:
        shots = P.load("shots-%d.json.gz" % season, {})
        todo = [b["id"] for b in m.values() if not shots.get(str(b["id"]))]
        if todo and not offline:
            api = P.Client()
            for i in range(0, len(todo), P.BATCH):
                shots.update({str(k): v for k, v in P.pull(api, todo[i:i + P.BATCH]).items()})
                P.save("shots-%d.json.gz" % season, shots)
            print("pulled shots of %d games, %d calls" % (len(todo), api.calls), flush=True)
    n, why, bad, safe = {k: collections.Counter() for k in ("regular", "playoffs")}, collections.Counter(), [], []
    for gid, b in m.items():
        t = truth[gid]
        if proxy:
            mine = [(s[0], s[1], back.get(s[2], -s[2]), s[3]) for s in t]
        else:
            mine = [(s["p"], s["c"], s["pid"], s["m"]) for s in map(P.theirs_shot, shots.get(str(b["id"]), []))]
        k = n["playoffs" if post[gid] else "regular"]
        k["games"] += 1
        fives, no = game_fives(c[str(b["id"])], mine) if mine else (None, "0 no shot chart")
        if no:
            why[no] += 1
            continue
        safe.append(gid)
        k["safe games"] += 1
        k["shots"] += len(mine)
        ix = collections.defaultdict(list)
        for s in t:
            ix[(s[0], s[1], s[2], s[3])].append(s)
        for s, f in zip(mine, fives):
            r = ix.get((s[0], s[1], pmap.get(s[2]), s[3]))
            if not r or not r[0][4] or not r[0][5]:
                k["not at Ramiro's"] += 1
                continue
            r = r.pop(0)
            ok = {r[4], r[5]} == {frozenset(pmap.get(x, -x) for x in v) for v in f}
            k["same" if ok else "different"] += 1
            if not ok:
                bad.append([gid, s[0], s[1]])
    print("SAFE " + json.dumps({"season": season, "proxy": proxy, "counts": {k: dict(v) for k, v in n.items()}, "not_safe": dict(why), "different": bad[:40]}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("season", type=int)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--proxy", action="store_true")
    a = ap.parse_args()
    sys.exit(main(a.season, a.offline, a.proxy))
