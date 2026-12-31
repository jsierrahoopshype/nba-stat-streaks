"""
h2h_compare.py - Ball Don't Lie's past seasons against Head to Head's history, line by line.

Head to Head's data/history is a copy of aderoa/nba-boxscores at one commit, so this reads that
public copy. No Ball Don't Lie call, no key. Prints a report; writes and commits nothing.

  python data/bdl-history/h2h_compare.py <nba-boxscores checkout> [first end year] [last end year]

Games are matched by date and by who played (no team codes needed); lines by NBA.com player id.
For every season it prints one TABLE line, then for seasons with 98% or more identical lines
every difference as a tab-separated DIFF line, missing games and lines, and lines only BDL has.
"""
import collections
import datetime
import gzip
import json
import os
import sys
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw-h2h")
PMAP = os.path.join(HERE, "player-map.json")
CHECK = os.path.join(HERE, "lines-to-check.tsv")   # season, game, player, teammate: did BDL have them play?
# ours -> BDL column in the pulled rows ([stat id, game id, player id, team id, min, ...])
BDL = ["min", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "oreb", "dreb", "reb", "ast", "stl", "blk", "tov", "pf", "pts", "pm"]
LIST_FROM = 98      # print every difference from this share of identical lines up
PM_FROM = 1997        # Head to Head shows plus-minus from 1996-97


def plain(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", s))


def whole(v):
    if v is None or v == "":
        return None
    return int(round(float(v)))


def minutes(v):
    if v is None or v == "":
        return None
    s = str(v)
    m, sec = s.split(":", 1) if ":" in s else (s, 0)
    return int(float(m or 0) + float(sec or 0) / 60 + 0.5)


def read(name):
    fp = os.path.join(RAW, name + ".jsonl.gz")
    if not os.path.exists(fp):
        return []
    with gzip.open(fp, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def ndjson(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def match_games(ours, bdl):
    """{our game id: BDL game id}, one to one. Each game is (date, players, the points of each side's
    players added up: written scores can be swapped between two games). First the same date and points, then a day either side, then the same date whatever the points (a line can be missing), then any date
    (rescheduled games). Always at least half the players in common."""
    by_date = collections.defaultdict(list)
    for g, v in bdl.items():
        by_date[v[0]].append(g)
    out, used = {}, set()
    for shift, score in (((0,), True), ((-1, 1), True), ((0,), False), (None, True), ((-1, 1), False)):
        for g, (date, ps, pts) in sorted(ours.items()):
            if g in out:
                continue
            d = datetime.date.fromisoformat(date)
            near = bdl if shift is None else [b for s in shift for b in by_date[(d + datetime.timedelta(s)).isoformat()]]
            c = [(len(ps & bdl[b][1]) / max(1, min(len(ps), len(bdl[b][1]))), b) for b in near
                 if b not in used and (not score or bdl[b][2] == pts)]
            if c and max(c)[0] >= .5:
                out[g] = max(c)[1]
                used.add(max(c)[1])
    return out


def season(job):
    src, end = job
    people = json.load(open(PMAP, encoding="utf-8"))
    pmap = {int(k): v.get("nba_id") for k, v in people.items()}
    lab = f"{end - 1}-{end % 100:02d}"
    print_later = []
    stats = {r[0]: r for r in read(f"stats-{end - 1}") + read(f"playin-{end - 1}")}
    games = {g[0]: g for g in read(f"games-{end - 1}")}
    lines = ndjson(os.path.join(src, "data", str(end), "boxscores.ndjson"))
    if not stats or not games:
        return lab, None, []
    ours, tracked = collections.defaultdict(dict), collections.Counter()
    for r in lines:
        ours[r["gameId"]].setdefault(r["personId"], []).append(r)
        for k in BDL:
            tracked[k] += r[k] is not None and not (k == "min" and end <= 1971 and r[k] == 0)
    shown = [k for k in BDL if tracked[k] >= .01 * len(lines) and (k != "pm" or end >= PM_FROM)
             and (k != "min" or end >= 1952)]
    # the NBA has two ids for a few players (Loy Vaught, Ike Austin): same name, never both in our season
    here = {r["personId"]: plain(r["name"]) for r in lines}
    byname = collections.defaultdict(set)
    for p, nm in here.items():
        byname[nm].add(p)
    seen = {pmap.get(r[2]) for r in stats.values()}
    for k in {r[2] for r in stats.values()}:
        p = pmap.get(k)
        if p is not None and int(p) not in here:
            c = byname[plain(people[str(k)]["bdl_name"])]
            if len(c) == 1 and not c & seen:
                pmap[k] = next(iter(c))
                print_later.append(f"ALIAS\t{lab}\t{people[str(k)]['bdl_name']}\t{p}\t{pmap[k]}")
    theirs = collections.defaultdict(dict)
    unmapped = collections.Counter()
    for r in stats.values():
        if r[1] not in games:
            continue
        v = dict(zip(BDL, [minutes(r[4])] + [whole(x) for x in r[5:21]]))
        some = any(v[k] for k in BDL if k not in ("min", "pm"))
        if v["min"] == 0 and (some or end <= 1971):
            v["min"] = None                       # BDL writes 0 for minutes it does not have
        pid = pmap.get(r[2])
        if pid is None:
            unmapped[r[2]] += 1
            pid = -r[2]
        v["played"] = bool(some or v["min"])
        v["home"] = r[3] == games[r[1]][5]
        theirs[r[1]][int(pid)] = v
    score = {g["gameId"]: (g["homeScore"], g["awayScore"]) for g in ndjson(os.path.join(src, "data", str(end), "games.ndjson"))}

    def added(ls):
        return tuple(sorted(sum(pts or 0 for h, pts in ls if h == side) for side in (True, False)))
    m = match_games({g: (next(iter(p.values()))[0]["date"], set(p), added([(bool(r["homeGame"]), r["pts"]) for rs in p.values() for r in rs]))
                     for g, p in ours.items()},
                    {g: (games[g][1], {p for p, v in ps.items() if v["played"]}, added([(v["home"], v["pts"]) for v in ps.values()]))
                     for g, ps in theirs.items()})
    home, moved, same_nopm = set(), 0, 0
    out, by_stat, same, n, missing, min1 = print_later, collections.Counter(), 0, 0, 0, 0
    for g, ps in sorted(ours.items()):
        date = next(iter(ps.values()))[0]["date"]
        b = theirs.get(m.get(g))
        if b is None:
            out.append(f"NOGAME\t{lab}\t{g}\t{date}\t{len(ps)} lines")
        elif games[m[g]][1] != date:
            moved += 1
            out.append(f"DATE\t{lab}\t{g}\t{date}\t{games[m[g]][1]}")
        a = score.get(g)
        if b is not None and a and None not in a and sorted(a) != sorted((games[m[g]][7] or 0, games[m[g]][8] or 0)):
            pl = added([(bool(r["homeGame"]), r["pts"]) for rs in ps.values() for r in rs])
            out.append(f"SCORE\t{lab}\t{g}\t{date}\tours {a[0]}-{a[1]}\tBDL {games[m[g]][7]}-{games[m[g]][8]}\tplayers add up to {pl[1]}-{pl[0]}")
        for pid, rows in ps.items():
            for r in rows:
                n += 1
                v = (b or {}).get(pid)
                if v is None or len(rows) > 1:
                    missing += 1
                    if len(rows) > 1 and v is not None:
                        out.append(f"BOTH\t{lab}\t{g}\t{date}\t{pid}\t{r['name']}\t{r['team']}\t{'BDL has him here' if v['home'] == bool(r['homeGame']) else 'not here in BDL'}\t"
                                   + " ".join(f"{k} {r[k]}/{v[k]}" for k in BDL))
                    if b is not None:
                        out.append(f"NOLINE\t{lab}\t{g}\t{date}\t{pid}\t{r['name']}\t{r['team']}\tmin {r['min']} pts {r['pts']}"
                                   + ("\ton both teams" if len(rows) > 1 else ""))
                    continue
                bad = []
                for k in shown:
                    o, t = r[k], v[k]
                    if k == "min" and end <= 1971 and o == 0:
                        o = None
                    if o == t:
                        continue
                    if k == "min" and not o and not t:
                        continue                  # BDL writes 0 for "under a minute" and for "not recorded"
                    if k == "min" and o is not None and t is not None and abs(o - t) <= 1:
                        min1 += 1
                        continue
                    bad.append((k, o, t))
                if v["home"] != bool(r["homeGame"]):
                    home.add(g)                   # not a stat: listed, never counted against a line
                for k, o, t in bad:
                    by_stat[k + ("" if o is not None and t is not None else " (blank BDL)" if t is None else " (blank ours)")] += 1
                    out.append(f"DIFF\t{lab}\t{g}\t{date}\t{pid}\t{r['name']}\t{r['team']}\t{k}\t{o}\t{t}")
                same += not bad
                same_nopm += not [x for x in bad if x[0] != "pm" or x[2] is not None]
        for pid, v in (b or {}).items():
            if pid not in ps and v["played"]:
                out.append(f"EXTRA\t{lab}\t{g}\t{date}\t{pid}\tmin {v['min']} pts {v['pts']} reb {v['reb']} ast {v['ast']}")
    if os.path.exists(CHECK):
        for x in open(CHECK, encoding="utf-8"):
            ses, g, *who = x.rstrip("\n").split("\t")
            if ses != lab:
                continue
            b, say = theirs.get(m.get(int(g) if int(g) in ours else g)), []
            for pid in who:
                v = b.get(int(pid)) if b and pid else None
                o = (ours.get(int(g)) or ours.get(g) or {}).get(int(pid)) if pid else None
                say.append("" if not pid else "nogame" if b is None else "none" if v is None else "sat" if not v["played"]
                           else "same" if o and o[0]["pts"] == v["pts"] else "played")
            out.append("CHECK\t" + "\t".join([lab, g, *who, *say]))
    gone = set(theirs) - set(m.values())
    for b in sorted(gone, key=lambda x: games[x][1]):
        out.append(f"EXTRAGAME\t{lab}\t{b}\t{games[b][1]}\t{games[b][7]}-{games[b][8]}\tpostseason {games[b][4]}")
    t = {"season": lab, "games": len(ours), "games_bdl": sum(g in m for g in ours), "lines": n, "same": same, "same_nopm": same_nopm, "home": sorted(home), "dates": moved,
         "missing": missing, "extra": sum(x.startswith("EXTRA\t") for x in out), "extra_games": len(gone),
         "min1": min1, "unmapped": len(unmapped), "by_stat": by_stat.most_common(), "shown": len(shown)}
    return lab, t, out


def main():
    src = sys.argv[1]
    a, b = (int(x) for x in (sys.argv[2:4] or (1947, 2026)))
    sf = os.path.join(RAW, "state.json")
    state = json.load(open(sf, encoding="utf-8")) if os.path.exists(sf) else {}
    done = [y for y in range(a, b + 1) if state.get(f"stats-{y - 1}", {}).get("done") and state.get(f"games-{y - 1}", {}).get("done")]
    print("seasons fully pulled:", len(done), flush=True)
    with ProcessPoolExecutor() as ex:
        for lab, t, out in ex.map(season, [(src, y) for y in done]):
            if not t:
                print("TABLE", lab, "no data")
                continue
            p = 100 * t["same"] / t["lines"]
            t["pct"] = int(p * 1000) / 1000        # cut, never rounded up
            t["pct_nopm"] = int(100000 * t["same_nopm"] / t["lines"]) / 1000   # blank plus-minus not counted
            print("TABLE", json.dumps(t), flush=True)
            # a blank plus-minus on every line is said once, in the table, not 27,000 times
            near = 100 * t["same_nopm"] / t["lines"] >= LIST_FROM
            keep = [x for x in out if not (x.endswith("\tNone") and "\tpm\t" in x)] if near else [x for x in out if x[:5] in ("NOGAM", "EXTRA", "SCORE", "ALIAS", "CHECK")]
            print("\n".join(keep), flush=True)


if __name__ == "__main__":
    main()
