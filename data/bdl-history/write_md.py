"""write_md.py - COMPARE.md, player-map.json and team-map.json."""
import collections
import datetime
import json
import os

import numpy as np
import pandas as pd

import teams as T
from compare import HERE, LABEL, STATS, lab, log, norm, pct
from hand_checks import MIXED, REVIEW, SAME_NAME, SUMMARY
from report import CORE, FOLDED, KEY3, databin_totals, game_score, same, table

VERDICT = {"main": "BDL can be the main source", "gaps": "BDL with gaps filled from data.bin",
           "keep": "Keep data.bin"}


def spans(ss):
    """[1994, 1995, 1999] -> '1993-94 to 1994-95, 1998-99'"""
    out, ss = [], sorted(ss)
    while ss:
        a = b = ss.pop(0)
        while ss and ss[0] == b + 1:
            b = ss.pop(0)
        out.append(lab(a) if a == b else f"{lab(a)} to {lab(b)}")
    return ", ".join(out) or "none"


def why(r):
    w = []
    if r["g_pct"] < 99.5:
        w.append(f"games {np.floor(r['g_pct'] * 100) / 100:.2f}%")
    if r["r_pct"] < 99.5:
        w.append(f"player rows {np.floor(r['r_pct'] * 100) / 100:.2f}%")
    for k, v in r["k_pct"].items():
        if v < 99.5:
            b = r[k]["blank"] / r[k]["n"]
            w.append(f"{LABEL[k]} {np.floor(v * 100) / 100:.2f}%" + (f" ({b:.0%} blank)" if b > .005 else ""))
    return "; ".join(w) or "all five checks at 99.5% or better"


def cell(x, extra_ok=0):
    return "-" if x is None else pct(x["ok"] + extra_ok, x["n"], 1)


def fmt(v):
    return f"{v:.0f}" if v == v and float(v).is_integer() else ("blank" if v != v else f"{v:.1f}")


def team_map(c):
    """BDL team id -> franchise and its real name per season, checked against history/."""
    S, tmap = c["S"], c["tmap"]
    P = c["P"]
    pairs = set(zip(P.F, P.sy))
    ea = c["eras_all"]
    alias = {"Ft. Wayne Zollner Pistons": "Fort Wayne Pistons", "LA Clippers": "Los Angeles Clippers"}
    good, bad, folded, unnamed = 0, [], 0, []
    top = ea.sort_values("gameId").drop_duplicates(["F", "sy"], keep="last")
    h = {(r.F, r.sy): f"{r.playerteamCity} {r.playerteamName}" for r in top.itertuples()}
    for f, sy in sorted(pairs, key=lambda t: (t[1], t[0])):
        nm = T.era_name(f, sy)
        if not nm:
            unnamed.append((f, sy))
            continue
        x = h.get((f, sy))
        if x is None:
            folded += 1
        elif alias.get(x, x) == nm or (f == "NOP" and sy in (2006, 2007) and "Hornets" in x):
            good += 1
        else:
            bad.append((f, sy, nm, x))
    raw = {t["id"]: t for t in c["bdl_teams"]}
    m = {}
    for i, f in sorted(tmap.items()):
        m[str(i)] = {"franchise": f, "bdl_name": raw[i].get("full_name"),
                     "names": [{"from": lab(a), "to": (lab(b) if b != 9999 else None), "name": n}
                               for a, b, n in T.ERA_NAMES[f]]}
    # does BDL file every franchise under one id for its whole life?
    ids = P.groupby("F").tid.nunique()
    return m, dict(good=good, bad=bad, folded=folded, unnamed=unnamed, total=len(pairs),
                   many=ids[ids > 1].to_dict())


def sample(c, n=20):
    """20 mismatches for an outside check: fixed random draw, spread over eras, stats and rulings."""
    D, S = c["D"], c["S"]
    al = []
    for st in CORE:
        v = c["V"][st]
        v = v[v.mism]
        al.append(v.assign(st=st))
    v = pd.concat(al)
    v["era"] = pd.cut(v.sy, [1946, 1970, 1985, 2000, 2015, 2024, 2026], labels=False)
    # one per (ruling, stat) family first, so rare rulings are not drowned out
    v = v.sample(frac=1, random_state=20261223).reset_index(drop=True)
    v["r1"] = v.groupby(["side", "era", "st"]).cumcount()
    v["r2"] = v[v.r1 == 0].groupby("side").cumcount()
    want = {2: 7, 1: 8, 0: 5}
    pick = pd.concat([v[(v.r1 == 0) & (v.side == s)].sort_values("r2").head(k) for s, k in want.items()])
    rows = []
    for r in pick.itertuples():
        d, s = D.loc[r.li], S.loc[r.ri]
        rows.append([len(rows) + 1, s.date, f"{s.vis}@{s.home}", d["name"], s.F, LABEL[r.st], fmt(r.a), fmt(r.b),
                     fmt(r.h) if r.h == r.h else "-", {1: "data.bin wrong", 2: "BDL wrong", 0: "can't be settled"}[r.side], r.how])
    return rows


def write(c):
    R, seasons, V = c["R"], c["seasons"], c["V"]
    D, S, G, P, M, ML = (c[k] for k in ("D", "S", "G", "P", "M", "ML"))
    pmap, miss, only, bo, use = c["pmap"], c["miss"], c["only"], c["bo"], c["use"]
    tm, tchk = team_map(c)
    out = []
    w = out.append
    ext = out.extend
    by = {k: [s for s in seasons if R[s]["verdict"] == k] for k in VERDICT}
    done = [s for s in seasons if c["state"].get(f"stats-{s - 1}", {}).get("done")
            and c["state"].get(f"games-{s - 1}", {}).get("done")]
    w("# Ball Don't Lie history vs data.bin")
    w("")
    w(f"Generated {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC by "
      "`data/bdl-history/compare.py`. Test only: no game, page or nightly job reads this folder.")
    w("")
    w("BDL = Ball Don't Lie. data.bin = the file 73-9 and the Dream Team read "
      f"(BoxScoreLab commit `{os.environ.get('BOXSCORELAB_SHA', 'local')}`). History = this repo's `history/` files.")
    w("")
    if len(done) != len(seasons):
        w(f"**Not a full pull: {len(done)} of {len(seasons)} seasons are complete.**")
        w("")
    w("<!-- SUMMARY -->")
    w("")
    w("## Verdict per season")
    w("")
    for k in VERDICT:
        w(f"- **{VERDICT[k]}** ({len(by[k])}): {spans(by[k])}")
    w("")
    w("Rule used: games, player rows, points, rebounds and assists must each reach 99.5% (main source) or 95% "
      "(gaps filled). A number counts as good when both sources agree or when data.bin is proven wrong. A blank "
      "in BDL counts against it. Rebounds are not judged before 1950-51, when the NBA did not record them. "
      "In the table, percentages are cut, not rounded up.")
    w("")
    rows = []
    for s in seasons:
        r = R[s]
        k = r["k_pct"]
        f = lambda x: "-" if x is None else f"{np.floor(x * 100) / 100:.2f}"
        rows.append([lab(s), f"{r['games'] - r['miss']}/{r['games']}", f(r["g_pct"]), f(r["r_pct"]), f(k.get("pts")),
                     f(k.get("reb")), f(k.get("ast")), VERDICT[r["verdict"]], why(r)])
    ext(table(["Season", "Games BDL has", "Games %", "Rows %", "PTS % good", "REB % good", "AST % good", "Verdict", "What held it back"], rows))

    # ------------------------------------------------------------------ games
    w("## a) Games")
    w("")
    w(f"data.bin holds at least {sum(R[s]['games'] for s in seasons):,} games; BDL has a box score for "
      f"{sum(R[s]['games'] - R[s]['miss'] for s in seasons):,} of them. {len(miss):,} are missing "
      f"({int((miss.why == 'listed by BDL, no player lines').sum()):,} of those are listed by BDL with a score but no player lines). "
      f"BDL has {len(only):,} regular-season or playoff games that data.bin lacks.")
    if c["empty"]:
        g = collections.Counter(c["empty"])
        w("")
        w(f"Not counted: {len(c['empty'])} games ({len(c['empty_rows'])} rows) that only data.bin has and where every player has 0 points: "
          + "; ".join(f"{lab(s)} {p}" + (f" x{n}" if n > 1 else "") for (s, p), n in sorted(g.items())) + ". They are empty copies, not games BDL is missing.")
    w("")
    w("data.bin has no dates or game ids, so its games are counted from how often a team's players met each opponent. "
      "Dates come from history or from BDL's own schedule. The full list is at the end.")
    w("")

    # ------------------------------------------------------------------ rows
    w("## b) Player rows")
    w("")
    tot = lambda k: sum(R[s][k] for s in seasons)
    w(f"{tot('both'):,} of data.bin's {tot('rows'):,} rows were found in BDL ({pct(tot('both'), tot('rows'))}). "
      f"Only in data.bin: {tot('donly'):,}, of which {tot('donly_garbage'):,} are appearances of a minute or less with no shot. "
      f"Only in BDL: {tot('bonly'):,}, of which {tot('bonly_in_only'):,} are in games data.bin does not have.")
    w("")
    rows = [[lab(s), f"{R[s]['rows']:,}", f"{R[s]['both']:,}", pct(R[s]["both"], R[s]["rows"] + R[s]["bonly"]), R[s]["donly"],
             R[s]["donly_garbage"], R[s]["bonly"], pct(R[s]["tg_ok"], R[s]["tg"], 1) if R[s]["tg"] else "-", R[s]["tg_all"] - R[s]["tg"]] for s in seasons]
    ext(table(["Season", "data.bin rows", "Found in BDL", "On both sides, of all rows", "Only in data.bin", "...of a minute or less", "Only in BDL",
               "BDL team-games where player points add up to the score", "Team-games with no score in BDL"], rows))

    gh = S.loc[c["ghosts"]]
    w("### Lines in BDL that should not be there")
    w("")
    w(f"{len(gh):,} \"ghost\" lines in {gh.groupby(['gid', 'F']).ngroups:,} team box scores: a player with points but no minutes, in a box score that has minutes "
      f"for the others, and the team only adds up to its final score without him. {int((~gh.index.isin(M.ri)).sum()):,} of them are not in data.bin. "
      "They can be found with BDL's own data, so they can be dropped automatically.")
    w("")
    if len(gh):
        ext(table(["Season", "Ghost lines", "Points in them"], [[lab(s), len(x), int(x.pts.sum())] for s, x in gh.groupby("sy")]))
    w("### Games filed under different players")
    w("")
    w("Three or more games that data.bin gives to one player and BDL to a team-mate. The ruling is whose points come closer to the official season totals of both players.")
    w("")
    wn = c["wrong_names"]
    ext(table(["Season", "Team", "data.bin says", "BDL says", "Games", "Points off: data.bin", "Points off: BDL", "Ruling"],
              [[lab(r["sy"]), T.era_name(r["F"], r["sy"]) or r["F"], r["d"], r["b"], r["n"]] +
               ["?" if np.isnan(r["err"][k]) else int(r["err"][k]) for k in ("data.bin", "BDL")] + [r["wrong"]] for r in wn]) if wn else ["None.", ""])

    # ------------------------------------------------------------------ values
    w("## c) Values: % of paired rows where BDL and data.bin show the same number")
    w("")
    w("Blanks in BDL count as not matching. Minutes match within one minute. \"-\" = not recorded by the NBA that season.")
    w("")
    rows = [[lab(s)] + [cell(R[s].get(k)) for k in CORE] for s in seasons]
    ext(table(["Season"] + [LABEL[k] for k in CORE], rows))
    w("### Blanks: % of paired rows where BDL has no number for a stat the NBA did record")
    w("")
    rows = [[lab(s)] + ["-" if R[s].get(k) is None else pct(R[s][k]["blank"], R[s][k]["n"], 1) for k in CORE]
            for s in seasons if any(R[s].get(k) and R[s][k]["blank"] > .001 * R[s][k]["n"] for k in CORE)]
    ext(table(["Season"] + [LABEL[k] for k in CORE], rows))
    zs = []
    X = S[S.played]
    for k, (_, _, first) in STATS.items():
        for s in seasons:
            x = X.loc[X.sy == s, k]
            if s < first:
                n0, n1 = int((x == 0).sum()), int((x > 0).sum())
                if n0 or n1:
                    zs.append((s, k, n0, n1, len(x), "not recorded by the NBA"))
            elif R[s].get(k) and R[s][k]["zero"] > 0:
                zs.append((s, k, R[s][k]["zero"], 0, R[s][k]["n"], "recorded, but missing from that box score"))
    w("### Seasons where BDL shows 0 instead of a blank")
    w("")
    if zs:
        g = collections.defaultdict(list)
        for s, k, n0, n1, n, why_ in zs:
            g[(k, why_)].append((s, n0, n1, n))
        rows = []
        for (k, why_), v in g.items():
            rows.append([LABEL[k], why_, spans([x[0] for x in v]), f"{sum(x[1] for x in v):,}", f"{sum(x[2] for x in v):,}",
                         f"{sum(x[3] for x in v):,}"])
        ext(table(["Stat", "Case", "Seasons", "Zeros", "Non-zero numbers", "Rows in those seasons"], rows))
    else:
        w("None.")
        w("")

    # ------------------------------------------------------------------ who is right
    w("## d) When they differ, who is right?")
    w("")
    w("Checked in this order: (1) our history file for the same player and date, and for points, which version adds up "
      "to the final score; (2) if neither settles it, the official season total. A team's box score whose stat adds up to 0 "
      "in history is treated as \"not in that box score\", not as evidence. History and BDL may share an origin (both follow "
      "NBA.com), so where they agree against data.bin that is strong but not fully independent evidence.")
    w("")
    rows = []
    for k in CORE:
        v = V[k]
        mm = v[v.mism]
        n = len(mm)
        rows.append([LABEL[k], f"{int(v.rec.sum()):,}", f"{n:,}", f"{int((mm.side == 2).sum()):,}", f"{int((mm.side == 1).sum()):,}",
                     f"{int((mm.side == 0).sum()):,}", f"{int(v.blank.sum()):,}"])
    ext(table(["Stat", "Rows compared", "Different", "BDL wrong", "data.bin wrong", "Can't be settled", "Blank in BDL"], rows))
    allm = pd.concat([V[k][V[k].mism].assign(st=k) for k in CORE])
    hw = allm.groupby(["side", "how"]).size().sort_values(ascending=False)
    ext(table(["Ruling", "Evidence", "Cases"], [[{1: "data.bin wrong", 2: "BDL wrong", 0: "Can't be settled"}[a], b, f"{n:,}"]
                                                 for (a, b), n in hw.items()]))
    w("### Points, rebounds and assists by season")
    w("")
    rows = []
    for s in seasons:
        x = [lab(s)]
        for k in KEY3:
            r = R[s].get(k)
            x += ["-", "-", "-"] if r is None else [r["berr"], r["derr"], r["open"]]
        rows.append(x)
    ext(table(["Season"] + [f"{LABEL[k]} {t}" for k in KEY3 for t in ("BDL wrong", "data.bin wrong", "open")], rows))
    w("### What data.bin's own numbers are made of")
    w("")
    w("% of rows where data.bin agrees with history, only where history has the stat for that box score. "
      "The last three columns: when history AND BDL both say 0, how often data.bin shows a number above 0.")
    w("")
    rows = []
    for s in seasons:
        r = R[s]
        h = lambda k: "-" if r.get(k) is None or r[k]["hist"] < 100 else pct(r[k]["d_eq_h"], r[k]["hist"], 1)
        z = lambda k: "-" if r.get(k) is None or r[k]["h0"] < 50 else pct(r[k]["d_made_up"], r[k]["h0"], 0)
        rows.append([lab(s)] + [h(k) for k in ("min", "pts", "reb", "ast", "stl", "blk", "tpm", "fga", "fta")] + [z(k) for k in ("ast", "stl", "blk")])
    ext(table(["Season"] + [LABEL[k] for k in ("min", "pts", "reb", "ast", "stl", "blk", "tpm", "fga", "fta")] +
              ["true 0 AST shown as more", "true 0 STL", "true 0 BLK"], rows))

    # ------------------------------------------------------------------ players
    w("## e) Players")
    w("")
    n = len(pmap)
    nid = sum(e["nba_id"] is not None for e in pmap.values())
    rowsn = sum(e["games"] for e in pmap.values() if e["nba_id"] is not None)
    dn = D.groupby("name").bpid.agg(lambda x: x.notna().mean())
    w(f"- BDL players with at least one regular-season or playoff appearance: {n:,}. Matched to an NBA.com id: **{nid:,} ({pct(nid, n)})**, "
      f"covering {pct(rowsn, sum(e['games'] for e in pmap.values()))} of appearances.")
    w(f"- data.bin players: {len(dn):,}. Paired with a BDL player: **{int((dn > 0).sum()):,} ({pct(int((dn > 0).sum()), len(dn))})**; "
      f"paired in every team-season: {int((dn == 1).sum()):,}.")
    how = collections.Counter(e["nba_id_how"] for e in pmap.values())
    ext([""] + table(["How the NBA.com id was matched", "Players"], [[a, f"{b:,}"] for a, b in how.most_common()]))
    un = [(k, e) for k, e in pmap.items() if e["nba_id"] is None]
    w(f"No NBA.com id ({len(un)}): left blank, not guessed.")
    w("")
    if un:
        w("; ".join(f"{e['bdl_name']} ({e['teams']} {e['seasons'][0]}" + (f" to {e['seasons'][1]}" if e['seasons'][0] != e['seasons'][1] else "") + ")"
                    for k, e in un))
        w("")
    # one data.bin name = two people
    dd = D[D.bpid.notna()].groupby(["name", "bpid"]).sy.agg(["min", "max", "size"]).reset_index()
    two = dd[dd.duplicated("name", keep=False)]
    w("### One data.bin name, more than one BDL player")
    w("")
    rows = []
    for nm, x in two.groupby("name"):
        rows.append([nm, "; ".join(f"BDL {int(b)}, NBA id {pmap.get(int(b), {}).get('nba_id') or '?'}: {lab(a)}" + (f" to {lab(z)}" if a != z else "") + f" ({n_} games)"
                                   for b, a, z, n_ in x[["bpid", "min", "max", "size"]].itertuples(index=False)),
                     MIXED.get(norm(nm), "NOT CHECKED")])
    ext(table(["data.bin name", "Who is in it", "Checked by hand"], rows) if rows else ["None.", ""])
    rev = [(k, e) for k, e in pmap.items() if len(e["databin"]) > 1]
    w("### One player split over two data.bin names")
    w("")
    ext(table(["BDL player", "data.bin names"], [[e["bdl_name"], ", ".join(e["databin"])] for k, e in rev]) if rev else ["None.", ""])
    w(MIXED[""])
    w("")
    # same names
    grp = collections.defaultdict(list)
    for k, e in pmap.items():
        grp[norm(e["bdl_name"])].append((k, e))
    dup = {a: b for a, b in grp.items() if len(b) > 1}
    w(f"### Fathers, sons and namesakes ({len(dup)} shared names)")
    w("")
    w("Every group was read by hand: career spans, teams and NBA.com ids. \"Checked\" is that reading, not a computed result.")
    w("")
    rows = []
    for a, b in sorted(dup.items()):
        b = sorted(b, key=lambda t: t[1]["seasons"][0])
        rows.append([a.title(), "; ".join(f"BDL {k}: {e['seasons'][0]} to {e['seasons'][1]}, {e['teams']}, {e['games']} g, NBA id {e['nba_id'] or '?'}, data.bin \"{', '.join(e['databin']) or '-'}\""
                                          for k, e in b), SAME_NAME.get(a, "NOT CHECKED")])
    ext(table(["Name", "People", "Checked"], rows))
    c["dup_names"] = dup
    if c["conflicts"]:
        w(f"Lines matching more than one NBA.com id ({len(c['conflicts'])}): " +
          "; ".join(f"{b} (BDL {a}: {d})" for a, b, d in c["conflicts"]))
        w("")
    if c["dup_ids"]:
        w(f"NBA.com ids claimed by two BDL players ({len(c['dup_ids'])}): " + "; ".join(
            f"{i}: " + " and ".join(f"BDL {k} {e['bdl_name']} ({e['seasons'][0]} to {e['seasons'][1]}, {e['games']} g)" for k, e in pmap.items() if e["nba_id"] == i)
            for i in c["dup_ids"]))
        w("")
    var = [(k, e) for k, e in pmap.items() if e["databin"] and norm(e["databin"][0]) != norm(e["bdl_name"])]
    w(f"<details><summary>Spelled differently in BDL and data.bin ({len(var)})</summary>")
    w("")
    ext(table(["BDL", "data.bin", "Matched by"], [[e["bdl_name"], ", ".join(e["databin"]), e.get("databin_how", "")] for k, e in var]))
    w("</details>")
    w("")

    # ------------------------------------------------------------------ teams
    w("## f) Team names")
    w("")
    w(f"BDL files a moved franchise under today's name for its whole history (the 1995-96 SuperSonics are \"Oklahoma City Thunder\"). "
      f"`team-map.json` gives the right name for every team and season. Of {tchk['total']:,} team-seasons in BDL, {tchk['good']:,} names agree with "
      f"our history file, {tchk['folded']} are teams or seasons history does not cover (named by hand), "
      f"{len(tchk['bad'])} disagree and {len(tchk['unnamed'])} have no name.")
    w("")
    for f, s, a, b in tchk["bad"][:40]:
        w(f"- {lab(s)} {f}: map says {a}, history says {b}")
    if tchk["bad"]:
        w("")
    mv = [f for f, e in T.ERA_NAMES.items() if len(e) > 1]
    ext(table(["BDL name", "Name to show"], [[tm[k]["bdl_name"], "; ".join(f"{n} ({lab(a)} to {lab(b) if b != 9999 else 'now'})" for a, b, n in T.ERA_NAMES[f])]
                                             for k, f in ((str(i), f) for i, f in sorted(c["tmap"].items())) if f in mv]))
    w("data.bin has its own naming slips: it says Wizards for every Bullets season from 1963-64, Zephyrs for the 1961-62 Packers, and Pelicans for the New Orleans Hornets years.")
    w("")

    # ------------------------------------------------------------------ games impact
    impact(c, w, ext)

    # ------------------------------------------------------------------ season totals
    w("## Season totals (Beat LeBron, Keep or Swap)")
    w("")
    w("BDL regular-season box scores added up, against the lines in `nba-player-data/data/stats/rs-stats.csv` (one per player, team and season). % that match exactly.")
    w("")
    st = c["stot"]
    cols = ["gp", "pts", "reb", "ast", "stl", "blk", "tpm"]
    rows = []
    for s in seasons:
        if s not in st:
            continue
        o = st[s]
        rows.append([lab(s), o["lines"], pct(o["found"], o["lines"], 1)] + [pct(*o[k], 1) if k in o else "-" for k in cols] + [pct(*o["near"], 1)])
    ext(table(["Season", "Lines", "Found in BDL", "GP", "PTS", "REB", "AST", "STL", "BLK", "3PM", "PTS within 1% (100+ points)"], rows))

    w("### The same check on data.bin")
    w("")
    w("How often data.bin's box scores add up exactly to a player's official season total, and how far the league-wide sum is off.")
    w("")
    ext(table(["Seasons", "Lines"] + [f"{LABEL[k]} {t}" for k in ("pts", "reb", "ast", "stl", "blk") for t in ("exact", "sum")], databin_totals(c)))

    # ------------------------------------------------------------------ sample
    w("## 20 mismatches for an outside check")
    w("")
    w("A fixed random draw, spread over eras, stats and rulings. A reviewer who had not seen this work checked them; see the result below the table.")
    w("")
    ext(table(["#", "Date", "Game", "Player", "Team", "Stat", "data.bin", "BDL", "History", "Ruling", "Evidence"], sample(c)))
    w("<!-- REVIEW -->")
    w("")
    # ------------------------------------------------------------------ lists
    w("## Full lists")
    w("")
    w("Team codes are franchises (SAC in 1955 = Rochester Royals); see `team-map.json`. \"no lines\" = BDL lists the game but has no player lines for it.")
    w("")
    for s in seasons:
        x = miss[miss.sy == s]
        if len(x):
            w(f"<details><summary>{lab(s)}: {len(x)} games missing from BDL</summary>")
            w("")
            w("; ".join(f"{d} {g}" + (" (no lines)" if "listed" in y else "") for d, g, y in x[["date", "game", "why"]].sort_values("date").itertuples(index=False)))
            w("")
            w("</details>")
    w("")
    if len(only):
        w(f"<details><summary>{len(only)} games in BDL that data.bin does not have</summary>")
        w("")
        w("; ".join(f"{r.date} {r.vis}@{r.home}" for r in only.sort_values("date").itertuples()))
        w("")
        w("</details>")
        w("")
    text = "\n".join(out)
    text = text.replace("<!-- SUMMARY -->", SUMMARY.strip()).replace("<!-- REVIEW -->", REVIEW.strip())
    with open(os.path.join(HERE, "COMPARE.md"), "w", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n")
    with open(os.path.join(HERE, "player-map.json"), "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(str(k)) + ":" + json.dumps(e, ensure_ascii=False, separators=(",", ":")) for k, e in pmap.items()) + "\n}\n")
    with open(os.path.join(HERE, "team-map.json"), "w", encoding="utf-8") as f:
        json.dump(tm, f, ensure_ascii=False, indent=1)
        f.write("\n")
    log(f"wrote COMPARE.md ({len(text):,} characters), player-map.json ({n}), team-map.json ({len(tm)})")
    for k in VERDICT:
        log(VERDICT[k], len(by[k]), spans(by[k]))


def impact(c, w, ext):
    av, av_all, use = c["av"], c["av_all"], c["use"]
    sal = json.load(open(os.path.join(c["ext"], "salaries.json"), encoding="utf-8"))
    elig = {(e[0], e[1] + 1) for e in sal["entries"]}      # salaries use the START year
    w("## What it would mean for the games")
    w("")
    w("Both games average every data.bin row of a player's season, playoffs included. Below, paired rows take BDL's numbers in the seasons "
      f"where BDL is usable ({len(use)} of {len(c['seasons'])}); blanks and missing rows keep data.bin's.")
    w("")
    a = av[av.gp_a.notna()].copy()
    show = ["pts", "reb", "ast", "stl", "blk", "tov"]
    for k in show:
        a["d_" + k] = a[k + "_b"] - a[k + "_a"]
    a["d_gs"] = a.gs_b - a.gs_a
    a["sy"] = a.index.get_level_values(1)
    a["el"] = [x in elig for x in a.index]
    a["dt"] = (a.gp_a >= 20) & (a.sy >= 1952)
    r1 = lambda x: np.floor(x * 10 + .5 + 1e-9)
    rows = []
    for name, x in (("All player-seasons in data.bin", a), ("73-9 (has a salary entry)", a[a.el]), ("Dream Team (20+ games, 1951-52 on)", a[a.dt])):
        n = len(x)
        ch = {k: int((r1(x[k + "_a"]) != r1(x[k + "_b"])).sum()) for k in show}
        any3 = int(((r1(x.pts_a) != r1(x.pts_b)) | (r1(x.reb_a) != r1(x.reb_b)) | (r1(x.ast_a) != r1(x.ast_b))).sum())
        rows.append([name, f"{n:,}", f"{any3:,} ({pct(any3, n, 1)})"] + [f"{ch[k]:,}" for k in show] +
                    [f"{x.d_gs.mean():+.2f}", f"{x.d_gs.abs().median():.2f}", f"{x.d_gs.abs().max():.2f}"])
    ext(table(["Player-seasons", "Total", "PPG, RPG or APG changes (1 decimal)"] + [LABEL[k][:3] + " changes" for k in show] +
              ["Rating: average change", "median size", "biggest"], rows))
    w("Rating = the per-game Game Score 73-9 uses to grade players, before its team-win adjustment.")
    w("")
    b = a[a.dt | a.el].copy()
    b["dec"] = [f"{(s - 1) // 10 * 10}s" for s in b.sy]
    g = b.groupby("dec")
    ext(table(["Decade", "Player-seasons", "PPG", "RPG", "APG", "SPG", "BPG", "TOV", "Rating"],
              [[k, f"{len(x):,}"] + [f"{x['d_' + s].mean():+.2f}" for s in show] + [f"{x.d_gs.mean():+.2f}"] for k, x in g]))
    w("Average change per decade, BDL minus data.bin.")
    w("")
    w("### The 50 biggest changes")
    w("")
    w("By size of the rating change, players with 20 or more games (the Dream Team's minimum). Before -> after.")
    w("")
    x = a[a.gp_a >= 20].copy()
    x["abs"] = x.d_gs.abs()
    f = lambda u, v: f"{u:.1f} -> {v:.1f}"
    rows = [[i + 1, r.Index[0], lab(r.Index[1]), int(r.gp_a), f(r.pts_a, r.pts_b), f(r.reb_a, r.reb_b), f(r.ast_a, r.ast_b), f(r.stl_a, r.stl_b),
             f(r.blk_a, r.blk_b), f(r.tov_a, r.tov_b), f"{r.gs_a:.1f} -> {r.gs_b:.1f} ({r.d_gs:+.1f})"]
            for i, r in enumerate(x.sort_values("abs", ascending=False).head(50).itertuples())]
    ext(table(["#", "Player", "Season", "Games", "PPG", "RPG", "APG", "SPG", "BPG", "TOV", "Rating"], rows))
    war = ["Stephen Curry", "Klay Thompson", "Andre Iguodala", "Harrison Barnes", "Draymond Green"]
    y = a[(a.sy == 2016) & a.index.get_level_values(0).isin(war)]
    if len(y) == 5:
        w(f"The 2015-16 Warriors five, the team every 73-9 squad is measured against: ratings add up to {y.gs_a.sum():.1f} today and {y.gs_b.sum():.1f} with BDL. "
          f"The average 73-9 player-season moves by {a[a.el].d_gs.mean():+.2f}.")
        w("")
