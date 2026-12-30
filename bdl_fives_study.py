"""
bdl_fives_study.py - TEST ONLY, offline: the shots of accepted games (bdl_fives_past.py) whose ten players
differ from Ramiro Bentes' or could not be paired, and every shot in the same second as a substitution
grouped by what BDL alone shows around it, to find a rule that needs no other source. Prints counts
and, for the shots that differ, the kinds of play in that second and the players who differ.

  python bdl_fives_study.py 2025
"""
import collections
import json
import sys

import bdl_fives_past as F


def main(season):
    study = []
    rep, pmap, _, m, c = F.run(season, True, study)
    name = {}
    for g in c.values():
        for b, _, _, n in g["lineup"]:
            name[pmap.get(b, -b)] = n
    classes = collections.defaultdict(collections.Counter)
    for gid, s, t, raw in study:
        rows = F.ordered(raw["plays"])
        near = [(i, p) for i, (per, k, p) in enumerate(rows) if per == s[0] and int(k) == s[1]]
        if t is None:
            other = [(p[2], pmap.get(p[6][0], 0) == s[2] if p[6] else None, p[5]) for per, k, p in rows
                     if p[4] and not p[3].lower().startswith("free throw") and per == s[0] and abs(int(k) - s[1]) <= 3]
            print("UNPAIRED " + json.dumps([gid, s[0], s[1], name.get(s[2]), s[3], [p[3] for _, p in near], other]))
            continue
        at = t[6]
        subs = [i for i, p in near if p[3] == "Substitution"]
        after, before = any(i < at for i in subs), any(i > at for i in subs)
        ft_between = any(p[3].lower().startswith("free throw") for i, p in near if subs and min(min(subs), at) < i < max(max(subs), at))
        ok = {s[4], s[5]} == set(t[4])
        cl = "%s | %s | %s" % ("after a sub" * after + " and " * (after and before) + "before a sub" * before or "no sub that second",
                               "made" if s[3] else "missed", "FT between" if ft_between else "no FT between")
        classes[cl]["same" if ok else "different"] += 1
        if not ok:
            r, b = s[4] | s[5], t[4][0] | t[4][1]
            print("DIFFERENT " + json.dumps([gid, s[0], s[1], name.get(s[2]), "made" if s[3] else "missed", cl,
                  {"ramiro": sorted(str(name.get(x, x)) for x in r - b), "bdl": sorted(str(name.get(x, x)) for x in b - r)},
                  [("> " if i == at else "") + "%s %s" % (p[2], p[3]) + (" " + "/".join(str(name.get(pmap.get(x), x)) for x in p[6]) if p[3] == "Substitution" else "")
                   for i, p in near]], ensure_ascii=False))
    for k, v in sorted(classes.items(), key=lambda kv: -sum(kv[1].values())):
        print("CLASS %s: %s" % (k, dict(v)))
    # how many accepted games have no shot in the same second as a change at all
    risky = {g for g, s, t, _ in study}
    print("GAMES accepted %d, with a shot in a change's second or unpaired %d" % (rep["counts"]["accepted"]["games"], len(risky)))


if __name__ == "__main__":
    main(int(sys.argv[1]))
