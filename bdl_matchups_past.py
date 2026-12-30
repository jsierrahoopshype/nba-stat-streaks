"""
bdl_matchups_past.py - one finished season of who guarded whom, from Ball Don't Lie, compared
with the NBA.com totals the Matchups section stores.

  python bdl_matchups_past.py 2018            # 2018-19: pull what is not cached, compare
  python bdl_matchups_past.py 2018 --full     # pull the whole season again (the weekly check)
  python bdl_matchups_past.py 2018 --offline  # compare again from the cache, no calls

Writes only our own season totals per pair in NBA.com ids, never Ball Don't Lie's rows:
data/matchups-past/<season>/ rs.csv, po.csv, report.json, report.md. The raw answers stay in
data/matchups-cache/past/ (gitignored). Changes nothing on the site and in no other file.

The comparison: nba-matchups/data/totals/<season>-RS and -PO.csv.gz (--nba <folder>). A season
is fit to change over only with at least 99.9% of its pair totals identical (every number), no
player unmatched and no game missing, unless NBA.com's totals lack that game too: a whole game is at
least MIN_ROWS pairs, so they lack it when they hold fewer pair games than that beyond Ball Don't
Lie's. "Identical but for possessions" is listed apart.

Players are matched by name among those NBA.com has in that season; a name that does not match,
or matches two, by his numbers: the same points, shots, assists and turnovers as one free player.

exports/matchups-past.json keeps the checksum of every season's totals as last reviewed. With
--check a season whose totals are no longer the same ends in 3: Ball Don't Lie corrected it. Nothing
is applied: the site keeps its numbers until the change is reviewed and the checksums are updated.
scripts/matchups_past_issue.py tells the owner.
"""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
import os
import sys

import bdl_matchups as M
import bdl_season as S

CACHE = os.path.join(M.CACHE_DIR, "past")
OUT = os.path.join(M.BASE, "data", "matchups-past")
# The final of the in-season tournament counts for no totals. Teams in any order: neutral floor.
CUP_FINALS = {2023: ("2023-12-09", {"IND", "LAL"}), 2024: ("2024-12-17", {"MIL", "OKC"}),
              2025: ("2025-12-16", {"NYK", "SAS"})}
# Regular-season games actually played (2019-20 stopped in March and finished in the bubble,
# 2020-21 had 72 per team).
RS_GAMES = {2019: 1059, 2020: 1080}
PASS_PCT = 99.9
REVIEWED = os.path.join(M.BASE, "exports", "matchups-past.json")
FIELDS = ("games",) + M.KEYS


def load_nba(folder, season, phase):
    path = os.path.join(folder, "%s-%s.csv.gz" % (S.season_label(season), phase))
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {(int(r["off"]), int(r["def"])): tuple(round(float(r[k]), 1) for k in FIELDS) for r in rows}


def pull(api, season, full):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "%s.json" % S.season_label(season))
    c = S.load_json(path, None) or {"rows": {}, "names": {}}
    c["games"] = M.pull_games(api, season)
    c["playin"] = M.playin_ids(api, season)
    ask = [g for g in counted(c, season)[0] if full or M.short(c["rows"].get(g) or [])]
    print("%s: asking for %d games" % (S.season_label(season), len(ask)), flush=True)
    for gid, rows in (M.pull_matchups(api, ask) if ask else {}).items():
        if not M.cut_off(rows, c["rows"].get(gid) or []):       # a cut-off answer never replaces a good one
            c["rows"][gid] = rows
    new = sorted({str(x) for rows in c["rows"].values() for r in rows for x in r[:2]} - set(c["names"]))
    for i in range(0, len(new), 50):
        for p in api.pages("v1/players", {"player_ids[]": new[i:i + 50]}):
            c["names"][str(p["id"])] = ("%s %s" % (p.get("first_name") or "", p.get("last_name") or "")).strip()
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(c, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    return c


def counted(c, season):
    """([game ids that count], [left out, why])."""
    keep, out = [], []
    cup = CUP_FINALS.get(season)
    for gid, g in sorted(c["games"].items(), key=lambda kv: (kv[1]["date"], int(kv[0]))):
        if not M.is_final(g):
            why = "not played (%s)" % g.get("status")
        elif cup and (g["date"], {g["home"], g["vis"]}) == cup:
            why = "NBA Cup Championship"
        else:
            why = "play-in" if gid in set(c["playin"]) else ""
        if why:
            out.append("%s %s @ %s: %s" % (g["date"], g["vis"], g["home"], why))
        else:
            keep.append(gid)
    return keep, out


def add_up(c, ids):
    """{(offense, defense): [games, numbers...]} in Ball Don't Lie ids."""
    tot = {}
    for gid in ids:
        for r in c["rows"].get(gid) or []:
            t = tot.setdefault((str(r[0]), str(r[1])), [0] * len(FIELDS))
            t[0] += 1
            for i, v in enumerate(r[2:], 1):
                t[i] += v
    return tot


def sums(tot):
    """{player: his offensive totals without games and possessions}."""
    out = collections.defaultdict(lambda: [0] * (len(FIELDS) - 2))
    for (o, _), v in tot.items():
        for i, x in enumerate(v[2:]):
            out[o][i] += x
    return {k: tuple(round(x) for x in v) for k, v in out.items()}


def match(names, bdl, nba, nba_names, known):
    """{BDL id: NBA.com id}, [who is left]. bdl and nba are the season's totals, both phases."""
    there = {x for k in nba for x in k}
    here = {x for k in bdl for x in k}
    got, how = {}, collections.Counter()
    for b in here:                                              # the ids Stat Streaks already verified
        n = (known.get(b) or {}).get("nba_id")
        if n and int(n) in there:
            got[b] = int(n)
            how["known"] += 1
    by_name = collections.defaultdict(list)
    for n in there - set(got.values()):
        by_name[S.norm((nba_names.get(str(n)) or [""])[0])].append(n)
    same = collections.Counter(S.norm(names.get(b, "")) for b in here - set(got))
    for b in sorted(here - set(got)):
        key = S.norm(names.get(b, ""))
        if key and same[key] == 1 and len(by_name[key]) == 1:
            got[b] = by_name[key][0]
            how["name"] += 1
    a, z = sums(bdl), sums(nba)
    free = collections.defaultdict(list)
    for n in there - set(got.values()):
        free[z.get(n)].append(n)
    want = collections.defaultdict(list)
    for b in here - set(got):
        want[a.get(b)].append(b)
    for sig, bs in want.items():
        if sig and any(sig) and len(bs) == 1 and len(free.get(sig, [])) == 1:
            got[bs[0]] = free[sig][0]
            how["numbers"] += 1
    if len(set(got.values())) != len(got):
        raise SystemExit("two players got the same NBA.com id")
    left = ["Ball Don't Lie %s %s" % (b, names.get(b, "?")) for b in sorted(here - set(got), key=int)]
    left += ["NBA.com %s %s" % (n, (nba_names.get(str(n)) or ["?"])[0]) for n in sorted(there - set(got.values()))]
    return got, left, dict(how)


def compare(mine, nba):
    """Numbers for one phase. mine: {(off, def): numbers} in NBA.com ids, rounded."""
    keys = mine.keys() | nba.keys()
    zero = (0.0,) * len(FIELDS)
    same = near = 0
    by_field, bad = collections.Counter(), []
    for k in keys:
        a, b = mine.get(k, zero), nba.get(k, zero)
        if a == b:
            same += 1
            continue
        diff = [f for f, x, y in zip(FIELDS, a, b) if x != y]
        if diff == ["poss"] and abs(a[1] - b[1]) <= 0.25:
            near += 1
            by_field["poss by 0.1 or 0.2"] += 1
            continue
        for f in diff:
            by_field[f] += 1
        bad.append((abs(a[1] - b[1]), k, a, b))
    bad.sort(reverse=True)
    n = len(keys) or 1
    return {"pairs": len(keys), "identical": same, "pct": round(100 * same / n, 3), "only_poss_rounding": near,
            "pct_with_rounding": round(100 * (same + near) / n, 3), "only_bdl": len(mine.keys() - nba.keys()),
            "only_nba": len(nba.keys() - mine.keys()),
            "games_only_nba": round(sum(max(0, nba.get(k, zero)[0] - mine.get(k, zero)[0]) for k in keys)), "fields": dict(by_field.most_common()),
            "totals": {f: [round(sum(v[i] for v in mine.values()), 1), round(sum(v[i] for v in nba.values()), 1)]
                       for i, f in enumerate(FIELDS)}, "different": [[k, a, b] for _, k, a, b in bad]}


def run(season, c, nba_dir, known):
    keep, out = counted(c, season)
    nba_names = S.load_json(os.path.join(nba_dir, "players.json"), {})
    lacking = {p: [g for g in keep if M.short(c["rows"].get(g) or []) and c["games"][g]["post"] == (p == "PO")]
               for p in ("RS", "PO")}
    ids = {"RS": [g for g in keep if not c["games"][g]["post"]], "PO": [g for g in keep if c["games"][g]["post"]]}
    nba = {p: load_nba(nba_dir, season, p) for p in ids}
    raw = {p: add_up(c, ids[p]) for p in ids}
    both = lambda d: {(p,) + k: v for p in d for k, v in d[p].items()}
    joined = lambda d: _merge(both(d))
    got, left, how = match(c["names"], joined(raw), joined(nba), nba_names, known)
    label, res, sums_now = S.season_label(season), {}, {}
    d = os.path.join(OUT, label)
    os.makedirs(d, exist_ok=True)
    for p in ids:
        mine = {(got[o], got[x]): v for (o, x), v in raw[p].items() if o in got and x in got}
        text = M.as_csv(mine)
        M.write(os.path.join(d, p.lower() + ".csv"), text)
        sums_now[p] = hashlib.sha256(text.encode()).hexdigest()
        res[p] = compare({k: tuple(round(float(x), 1) for x in v) for k, v in mine.items()}, nba[p])
    missing, nowhere = [], []
    for p, gs in lacking.items():
        (nowhere if res[p]["games_only_nba"] < M.MIN_ROWS else missing).extend(
            "%s %s @ %s%s" % (c["games"][g]["date"], c["games"][g]["vis"], c["games"][g]["home"],
                              " (%d rows)" % len(c["rows"][g]) if c["rows"].get(g) else "") for g in gs)
    n_rs, need = len(ids["RS"]), RS_GAMES.get(season, 1230)
    fit = not missing and not left and n_rs == need and all(r["pct"] >= PASS_PCT for r in res.values())
    rep = {"season": label, "rs_games": n_rs, "rs_games_expected": need, "po_games": len(ids["PO"]),
           "games_missing": missing, "games_nowhere": nowhere, "left_out": out, "players": how, "unmatched": left, "fit": fit, "sha256": sums_now, "reviewed": sums_now == S.load_json(REVIEWED, {}).get(label),
           "names": {str(i): (nba_names.get(str(i)) or [str(i)])[0]
                     for r in res.values() for k, _, _ in r["different"][:20] for i in k}, "phases": res}
    M.write(os.path.join(d, "report.json"), json.dumps(rep, ensure_ascii=False, indent=1) + "\n")
    text = markdown(rep, nba_names)
    M.write(os.path.join(d, "report.md"), text)
    print(text, flush=True)
    return rep


def _merge(d):
    out = {}
    for (_, o, x), v in d.items():
        t = out.setdefault((o, x), [0] * len(FIELDS))
        for i, y in enumerate(v):
            t[i] += y
    return out


def markdown(rep, nba_names):
    name = lambda i: (nba_names.get(str(i)) or [str(i)])[0]
    o = io.StringIO()
    w = lambda s="": o.write(s + "\n")
    w("## %s: %s" % (rep["season"], "fit to change over" if rep["fit"] else "stays with NBA.com for now"))
    w("- Regular-season games: %d of %d; playoff games: %d; missing only at Ball Don't Lie: %s"
      % (rep["rs_games"], rep["rs_games_expected"], rep["po_games"], "; ".join(rep["games_missing"]) or "none"))
    w("- Without matchups at NBA.com either, so they don't count against the season: %s"
      % ("; ".join(rep["games_nowhere"]) or "none"))
    w("- Left out: %s" % ("; ".join(rep["left_out"][:12]) or "none"))
    w("- Players matched: %s; unmatched: %s" % (rep["players"], "; ".join(rep["unmatched"][:20]) or "none"))
    for p, r in rep["phases"].items():
        w("- **%s**: %d of %d pairs identical (%.3f%%); %d more differ only by 0.1 or 0.2 possessions (%.3f%% with them); "
          "only at Ball Don't Lie %d, only at NBA.com %d; fields %s"
          % (p, r["identical"], r["pairs"], r["pct"], r["only_poss_rounding"], r["pct_with_rounding"], r["only_bdl"], r["only_nba"], r["fields"]))
        w("  - Sums, Ball Don't Lie / NBA.com: %s" % "; ".join("%s %s / %s" % (f, a, b) for f, (a, b) in r["totals"].items()))
        for k, a, b in r["different"][:10]:
            w("  - %s guarded by %s: %s" % (name(k[0]), name(k[1]), ", ".join(
                "%s %s / %s" % (f, x, y) for f, x, y in zip(FIELDS, a, b) if x != y)))
    return o.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description="One finished season from Ball Don't Lie, compared with NBA.com's")
    ap.add_argument("season", type=int, help="2018 for 2018-19")
    ap.add_argument("--nba", required=True, help="nba-matchups/data/totals")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--check", action="store_true", help="exit 3 when the totals are not the ones last reviewed")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    if a.offline:
        c = S.load_json(os.path.join(CACHE, "%s.json" % S.season_label(a.season)), None)
        if c is None:
            raise SystemExit("--offline: no cache")
    else:
        key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
        if not key:
            raise SystemExit("BALLDONTLIE_API_KEY is not set")
        c = pull(M.Client(key), a.season, a.full)
    rep = run(a.season, c, a.nba, S.load_json(S.PLAYER_MAP, {}))
    if a.check and not rep["reviewed"]:
        print("::error::%s changed at Ball Don't Lie since it was last reviewed. Nothing was applied; see the report."
              % rep["season"])
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
