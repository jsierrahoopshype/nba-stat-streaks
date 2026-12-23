"""report.py - turns compare.py's pairs into counts, verdicts, COMPARE.md and the maps."""
import collections
import json
import os

import numpy as np
import pandas as pd
from hand_checks import HAND_IDS

import teams as T
from compare import HERE, LABEL, STATS, lab, log, norm, pct

HSTAT = ("min", "pts", "reb", "ast", "stl", "blk", "tpm", "fga", "fta")     # what history/ has
KEY3 = ("pts", "reb", "ast")
CORE = ("min", "pts", "reb", "ast", "stl", "blk", "tov", "pf", "fgm", "fga", "ftm", "fta", "tpm", "tpa")
FOLDED = {c for c, e in T.ERA_NAMES.items() if e[-1][1] != 9999}


def same(stat, a, b):
    """Equal; minutes within one (each source cuts or rounds the seconds its own way)."""
    return np.abs(a - b) <= 1.0 if stat == "min" else a == b


def team_blank(X, keys, stat):
    """True on rows of a team-game whose total is 0 for a stat no team ever finishes with
    0 of: the box score did not have it, whatever the source shows."""
    tot = X[stat].fillna(0).groupby([X[k] for k in keys]).transform("sum")
    if stat in ("stl", "blk"):
        o = X["blk" if stat == "stl" else "stl"].fillna(0).groupby([X[k] for k in keys]).transform("sum")
        tot = tot + o
    if stat in ("tpm", "tpa"):
        return pd.Series(False, index=X.index)
    return tot == 0


def settle(c):
    """One row per paired player-game and stat: match, blank, or who is wrong and how we know."""
    D, S, HP, M, ML = c["D"], c["S"], c["HP"].copy(), c["M"], c["ML"]
    HP["min"] = HP.sec / 60
    d, s = D.loc[M.li], S.loc[M.ri]
    hi = s.hi.values
    has_h = ~np.isnan(hi)
    n = len(M)
    base = dict(li=M.li.values, ri=M.ri.values, sy=d.sy.values)
    # points by team-game: do the player points add up to the final score?
    key = list(zip(s.gid, s.F))
    sumB = S[S.played].groupby(["gid", "F"]).pts.sum(min_count=1)
    sumD = pd.Series(d.pts.values, dtype=float).groupby([s.gid.values, s.F.values]).sum()
    extra = pd.DataFrame({"date": c["H"].date.reindex(ML.ri).values, "F": D.F.reindex(ML.li).values,
                          "pts": D.pts.reindex(ML.li).values}).groupby(["date", "F"]).pts.sum()
    score = S.drop_duplicates(["gid", "F"]).set_index(["gid", "F"])
    tg = pd.DataFrame({"score": score.score, "sy": score.sy, "date": score.date, "kind": score.kind})
    tg["B"], tg["D"] = sumB, sumD
    ex = extra.reindex(pd.MultiIndex.from_arrays([tg.date, tg.index.get_level_values(1)])).values
    tg["D"] = tg.D + np.nan_to_num(ex.astype(float))
    c["tg"] = tg
    look = tg.reindex(pd.MultiIndex.from_tuples(key))
    # A final score of 0 means BDL has no score for that game: no evidence either way.
    b_adds = ((look.B == look.score) & (look.score > 0)).values
    d_adds = ((look.D == look.score) & (look.score > 0)).values
    d_zero = ((look.D == 0) & (look.B > 0)).values      # data.bin: the whole team on 0 points
    # season totals from nba-player-data (regular season, one line per player and team)
    rs = pd.read_csv(os.path.join(c["ext"], "rs-stats.csv"), low_memory=False)
    rs = rs[rs.YEAR.notna()].copy()
    rs["sy"], rs["nn"] = rs.YEAR.astype(int), rs.PLAYER.map(norm)
    num = lambda x: pd.to_numeric(x.astype(str).str.replace(",", ""), errors="coerce")
    ren = dict(GP="gp", MIN="min", PTS="pts", REB="reb", AST="ast", STL="stl", BLK="blk", TOV="tov", PF="pf",
               FGM="fgm", FGA="fga", FTM="ftm", FTA="fta", ORB="oreb", DRB="dreb")
    ren.update({"3P": "tpm", "3PA": "tpa"})
    for a, b in ren.items():
        rs["t_" + b] = num(rs[a])
    rs = rs.drop_duplicates(["nn", "sy", "TEAM"], keep=False).set_index(["nn", "sy", "TEAM"])
    c["rs"] = rs
    # only regular-season rows count against regular-season totals
    reg = (s.kind.values == "RS")
    who = pd.MultiIndex.from_arrays([d.nn.values, d.sy.values, d.F.values])
    gid = who.factorize()[0]
    gp = np.bincount(gid, weights=reg)[gid]
    dall = D[(D.po == "RS")].groupby(["nn", "sy", "F"]).size().reindex(who).values
    tgp = rs.t_gp.reindex(who).values
    full_b = gp == tgp
    out = {}
    HS = HP.assign(gkey=HP.gameId.astype(str))
    for st in STATS:
        a = d[st].values.astype(float)
        b = s[st].values.astype(float)
        rec = d.sy.values >= STATS[st][2]
        z = team_blank(S[S.played], ["gid", "F"], st)
        zero_blank = z.reindex(M.ri).fillna(False).values.astype(bool) & ~np.isnan(b)
        blank = np.isnan(b) | zero_blank
        ok = same(st, a, b) & ~blank
        h = np.full(n, np.nan)
        if st in HSTAT:
            hb = team_blank(HS, ["gkey", "F"], st)
            hv = HP[st].where(~hb)
            h[has_h] = hv.reindex(hi[has_h].astype(int)).values
        mism = rec & ~ok & ~blank
        hb_ = same(st, h, b)
        hd_ = same(st, h, a)
        e_h = np.where(np.isnan(h), 0, np.where(hb_ & ~hd_, 1, np.where(hd_ & ~hb_, 2, 0)))    # 1 data.bin wrong, 2 BDL wrong
        e_s = np.zeros(n, int)
        if st == "pts":
            e_s = np.where(b_adds & ~d_adds, 1, np.where(d_adds & ~b_adds, 2, 0))
        # season totals: BDL's games add up exactly to the official total and data.bin's do not
        bt = np.bincount(gid, weights=np.where(reg, np.nan_to_num(b), 0))[gid]
        nb = np.bincount(gid, weights=reg & blank)[gid]
        dt = np.bincount(gid, weights=np.where(reg, np.nan_to_num(a), 0))[gid]
        tt = rs["t_" + st].reindex(who).values
        nm = np.bincount(gid, weights=mism & reg)[gid]
        if st == "min":
            e_t = np.zeros(n, int)       # data.bin's whole minutes never add up exactly
        else:
            e_t = np.where(reg & full_b & (nb == 0) & (bt == tt) & (dt != tt), 1,
                           np.where(reg & full_b & (nb == 0) & (dt == tt) & (bt != tt) & (nm == 1) & (dall == tgp), 2, 0))
        # history or the score first; season totals only when neither settles it
        if st == "pts":
            e_z = d_zero & (e_h == 0) & (e_s == 0)
            e_s = np.where(e_z, 1, e_s)
        first = np.where((e_h > 0) & (e_s > 0) & (e_h != e_s), 0, np.maximum(e_h, e_s))
        clash = (e_h > 0) & (e_s > 0) & (e_h != e_s)
        third = np.full(n, False) if st not in HSTAT else (~np.isnan(h) & ~hb_ & ~hd_)
        res = np.where(first > 0, first, np.where(clash, 0, e_t))
        how = np.where(first > 0, np.where((e_h > 0) & (e_s > 0), "history + score", np.where(e_h > 0, "history", "score")),
                       np.where(clash, "history and score disagree", np.where(e_t > 0, "season total",
                                np.where(third, "history has a third number", "nothing to check with"))))
        if st == "pts":
            how = np.where(e_z, "data.bin has the whole team on 0 points", how)
        out[st] = pd.DataFrame(dict(base, a=a, b=b, h=h, rec=rec, ok=ok & rec, blank=blank & rec, mism=mism,
                                    zero_blank=zero_blank & rec, side=np.where(mism, res, 0), how=how,
                                    h_zero=(h == 0) & ~hb_ * 0 == 0))
        out[st]["h_zero"] = h == 0
    return out


def games_table(c):
    """Games data.bin has, and which of them BDL has a box score for."""
    G, S, D, M, ML, H = (c[k] for k in ("G", "S", "D", "M", "ML", "H"))
    box = set(S.loc[S.has_line, "gid"])
    G = G.copy()
    G["box"] = G.gid.isin(box)
    n_in = S.loc[M.ri, "gid"].value_counts()
    seen = set(n_in.index[n_in >= 5])                    # one stray pairing is not a game
    G["in_d"] = G.gid.isin(seen)
    G["po"] = np.where(G.sy <= 2024, np.where(G.kind == "PO", "PO", "RS"), "all")
    # a game counts under data.bin's label when the two disagree (tie-break games)
    lab_d = pd.Series(D.po.loc[M.li].values, index=S.gid.loc[M.ri].values).groupby(level=0).agg(lambda x: x.value_counts().index[0])
    G["po"] = np.where(G.in_d, G.gid.map(lab_d).fillna(G.po), G.po)
    pair = lambda x, y: x + "-" + y if x < y else y + "-" + x
    dp = [pair(x, y) for x, y in zip(D.F, D.op)]
    dc = D.assign(pair=dp).groupby(["sy", "po", "pair", "name", "F"]).size().groupby(["sy", "po", "pair"]).max()
    G["p2"] = [pair(x, y) for x, y in zip(G.home, G.vis)]
    bc = G[G.box & G.in_d].groupby(["sy", "po", "p2"]).size()
    dates = collections.defaultdict(lambda: collections.Counter())
    boxed = set(zip(G[G.box].date, G[G.box].p2))
    # H and BDL can file a late game a day apart: allow one day either way
    def near(d, p):
        t = pd.Timestamp(d)
        return any(((t + pd.Timedelta(days=k)).strftime("%Y-%m-%d"), p) in boxed for k in (0, -1, 1))
    for li, ri in ML.itertuples(index=False):
        r = D.loc[li]
        p = pair(r.F, r.op)
        dates[(r.sy, r.po, p)][H.date.loc[ri]] += 1
    miss, nobox = [], G[~G.box & (G.status.astype(str).str.lower().str.startswith("final"))]
    nb = collections.defaultdict(list)
    for r in nobox.itertuples():
        nb[(r.sy, r.po, r.p2)].append((r.date, f"{r.vis}@{r.home}"))
    total = collections.Counter()
    # Games that only exist in data.bin and where every player has 0 points never happened as shown
    # (the 1950 Finals are in there twice, once with real points and once with zeros).
    left = D[~D.index.isin(M.li)].assign(pair=lambda x: [pair(a, b) for a, b in zip(x.F, x.op)])
    zero = left.groupby(["sy", "po", "pair"]).pts.agg(none=lambda x: (x == 0).sum(), some=lambda x: (x > 0).sum())
    empty, empty_rows = [], []
    for k, n in dc.items():
        have = int(bc.get(k, 0))
        dated = [d for d, m in dates.get(k, {}).items() if m >= 3 and not near(d, k[2])]
        lack = max(0, n - have, len(dated))
        if lack and not dated and k in zero.index and zero.none[k] >= 8 * lack and zero.some[k] < 5:
            empty += [(k[0], k[2])] * lack
            empty_rows += list(left.index[(left.sy == k[0]) & (left.po == k[1]) & (left.pair == k[2]) & (left.pts == 0)])
            lack = 0
        total[k[0]] += have + lack
        if not lack:
            continue
        known = [(d, k[2], "not in BDL") for d in sorted(dated)]
        kd = {x[0] for x in known}
        for d, m in sorted(nb.get(k, [])):
            if d not in kd:
                known.append((d, m, "listed by BDL, no player lines"))
            else:
                known = [(a, b, "listed by BDL, no player lines") if a == d else (a, b, w) for a, b, w in known]
        known = known[:lack] + [("date unknown", k[2], "not in BDL")] * max(0, lack - len(known))
        miss += [(k[0], k[1], *x) for x in known]
    only = G[G.box & ~G.in_d & G.kind.isin(["RS", "PO"])]
    c["G2"], c["empty"], c["empty_rows"] = G, empty, empty_rows
    return total, pd.DataFrame(miss, columns=["sy", "po", "date", "game", "why"]), only


def game_score(x):
    return (x.pts + .4 * x.fgm - .7 * x.fga - .4 * (x.fta - x.ftm) + .7 * x.oreb + .3 * x.dreb + x.stl
            + .7 * x.ast + .7 * x.blk - .4 * x.pf - x.tov)


def ghosts(c):
    """BDL lines that should not be there: points but no minutes in a team box score that has minutes,
    where the team only adds up to its final score without them. Found with BDL's own data alone."""
    S = c["S"]
    X = S[S.has_line & S.kind.isin(["RS", "PO"])]
    tsec = X.sec.fillna(0).groupby([X.gid, X.F]).transform("sum")
    tpts = X.pts.groupby([X.gid, X.F]).transform("sum")
    sus = (X.sec.fillna(0) == 0) & (tsec > 0) & (X.pts > 0)
    off = X.pts.where(sus, 0).groupby([X.gid, X.F]).transform("sum")
    return X.index[sus & (X.score > 0) & (tpts != X.score) & (tpts - off == X.score)]


def wrong_names(c):
    """Runs of games that data.bin files under one player and BDL under a team-mate."""
    D, S, M, bo, rs = c["D"], c["S"], c["M"], c["bo"], c["rs"]
    a = D[~D.index.isin(M.li) & ~D.index.isin(c["empty_rows"]) & (D.pts > 0)].reset_index()
    b = bo[bo.pts > 0].reset_index()
    m = a.merge(b, on=["sy", "F", "op", "pts"], suffixes=("_d", "_b"))
    out, rows = [], set()
    for (sy, f, dn, bn), g in m.groupby(["sy", "F", "name_d", "name_b"]):
        if len(g) < 3:
            continue
        r = dict(sy=sy, F=f, d=dn, b=bn, n=g.index_d.nunique(), rows=list(g.index_b))
        err = {}
        for src in ("data.bin", "BDL"):
            e = 0
            for who in (dn, bn):
                t = rs.t_pts.get((norm(who), sy, f), np.nan)
                if src == "data.bin":
                    have = D[(D.nn == norm(who)) & (D.sy == sy) & (D.F == f) & (D.po == "RS")].pts.sum()
                else:
                    have = S[(S.nn == norm(who)) & (S.sy == sy) & (S.F == f) & (S.kind == "RS")].pts.sum()
                e += abs(have - t)
            err[src] = e
        r["err"] = err
        r["wrong"] = "can't be settled" if any(np.isnan(v) for v in err.values()) or err["data.bin"] == err["BDL"] else \
            "BDL wrong" if err["data.bin"] < err["BDL"] else "data.bin wrong"
        out.append(r)
        rows |= set(g.index_b)
    c["swapped_rows"] = rows
    return out


def averages(c, use):
    """Player-season averages as the games compute them (all rows, playoffs included),
    before and after replacing the values of paired rows with BDL's in the seasons `use`."""
    D, S, M = c["D"], c["S"], c["M"]
    st = list(STATS)
    A = D[["name", "sy"] + st].copy()
    B = A.copy()
    B[st] = B[st].astype(float)
    m = M[D.sy.loc[M.li].isin(use).values]
    for k in st:
        if k in ("min",) or True:
            v = S[k].loc[m.ri].values.astype(float)
            cur = B[k].loc[m.li].values
            bl = c["V"][k].set_index("li").blank.reindex(m.li).values.astype(bool) | np.isnan(v)
            rec = D.sy.loc[m.li].values >= STATS[k][2]
            B.loc[m.li, k] = np.where(rec & ~bl, v, cur)
    P = c["P"]
    add = P[~P.index.isin(M.ri) & P.kind.isin(["RS", "PO"]) & P.sy.isin(use)]
    # Not added: BDL's ghost lines, its games filed under a team-mate, and lines with neither minutes nor points.
    add = add[~add.index.isin(c["ghosts"]) & ~add.index.isin(c["swapped_rows"]) &
              ((add.sec.fillna(0) > 0) | (add.pts.fillna(0) > 0))]
    b2d = {}
    for (sy, f, n), v in c["d2b"].items():
        b2d.setdefault((sy, v[0]), n)
    add = add.assign(name=[b2d.get((a, b)) for a, b in zip(add.sy, add.pid)])
    add = add[add.name.notna()]
    B = pd.concat([B, add[["name", "sy"] + st].fillna(0)])
    ga, gb = A.groupby(["name", "sy"]), B.groupby(["name", "sy"])
    a, b = ga[st].mean(), gb[st].mean()
    a["gp"], b["gp"] = ga.size(), gb.size()
    a["gs"], b["gs"] = game_score(a), game_score(b)
    return a.join(b, lsuffix="_a", rsuffix="_b")


def season_totals(c):
    """BDL regular-season totals against nba-player-data's RS lines, by season."""
    S, rs = c["S"], c["rs"]
    # GP counts 0:00 lines too (a few seconds on the floor is a game played), but only up to 2017-18:
    # from 2018-19 BDL also gives 0:00 lines to players who never got in.
    X = S[S.has_line & (S.played | (S.sy <= 2018)) & (S.kind == "RS") & ~S.index.isin(c["ghosts"])]
    st = ["pts", "reb", "ast", "stl", "blk", "tpm", "fgm", "fga", "ftm", "fta", "tov", "pf"]
    g = X.groupby(["pid", "sy", "F"])
    t = g[st].sum()
    t["gp"] = g.size()
    d2 = {}
    for (sy, f, n), v in c["d2b"].items():
        d2[(v[0], sy, f)] = norm(n)
    nn = dict(zip(X.pid, X.nn))
    t["nn"] = [d2.get(k, nn[k[0]]) for k in t.index]
    t = t.reset_index().rename(columns={"F": "TEAM"}).drop_duplicates(["nn", "sy", "TEAM"], keep=False)
    r = rs.reset_index()
    r = r[r.sy.isin(c["seasons"])]
    j = r.merge(t, on=["nn", "sy", "TEAM"], how="left", indicator=True)
    # nba-player-data gives some traded players one line with the whole season under their last team
    # (all of 2025-26): compare those with the player's season over all his teams.
    one = ~j.duplicated(["nn", "sy"], keep=False)
    tot = t.groupby(["nn", "sy"])[st + ["gp"]].sum().add_prefix("w_").reset_index()
    ids = t.groupby(["nn", "sy"]).pid.nunique()
    tot = tot[tot.set_index(["nn", "sy"]).index.map(ids) == 1]
    j = j.merge(tot, on=["nn", "sy"], how="left")
    use = one & (j._merge == "both") & j.w_gp.notna() & (j.t_pts != j.pts) & (j.t_pts == j.w_pts)
    for s in st + ["gp"]:
        j[s] = np.where(use, j["w_" + s], j[s])
    out = {}
    for sy, x in j.groupby("sy"):
        o = {"lines": len(x), "found": int((x._merge == "both").sum())}
        y = x[x._merge == "both"]
        for s in ["gp", "pts", "reb", "ast", "stl", "blk", "tpm"]:
            if s in STATS and sy < STATS[s][2]:
                continue
            v = y["t_" + s]
            o[s] = (int((v == y[s]).sum()), int(v.notna().sum()))
        big = y[y.t_pts >= 100]
        o["near"] = (int(((big.t_pts - big.pts).abs() <= .01 * big.t_pts).sum()), len(big))
        out[sy] = o
    return out, j


def databin_totals(c):
    """data.bin's own regular-season totals against the official ones, by decade (it stops tagging playoffs after 2023-24)."""
    D, rs = c["D"], c["rs"]
    st = ["pts", "reb", "ast", "stl", "blk"]
    g = D[(D.po == "RS") & ~D.index.isin(c["empty_rows"])].groupby(["nn", "sy", "F"])[st].sum()
    j = rs.join(g.rename_axis(rs.index.names), how="inner").reset_index()
    j["era"] = pd.cut(j.sy, [1946, 1960, 1973, 1985, 1995, 2005, 2015, 2024])
    rows = []
    for e, x in j.groupby("era", observed=True):
        r = [f"{lab(int(x.sy.min()))} to {lab(int(x.sy.max()))}", f"{len(x):,}"]
        for s in st:
            y = x[x.sy >= STATS[s][2]]
            t = y["t_" + s]
            r += ["-", "-"] if not len(y) or t.sum() == 0 else [pct(int((t == y[s]).sum()), int(t.notna().sum()), 1), f"{100 * (y[s].sum() / t.sum() - 1):+.0f}%"]
        rows.append(r)
    return rows


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + \
           ["| " + " | ".join(str(x) for x in r) + " |" for r in rows] + [""]


def players_part(c):
    """player-map.json and the numbers about player matching."""
    D, S, HP, P = c["D"], c["S"], c["HP"], c["P"]
    d2b, b2h, pn = c["d2b"], c["b2h"], c["pn"]
    yrs = P.groupby("pid").sy.agg(["min", "max"])
    ng = P.groupby("pid").size()
    tms = P.groupby("pid").F.agg(lambda x: "/".join(sorted(set(x))))
    names = collections.defaultdict(collections.Counter)
    dcnt = D.groupby(["sy", "F", "name"]).size()
    how_d = collections.defaultdict(collections.Counter)
    for k, v in d2b.items():
        names[int(v[0])][k[2]] += int(dcnt.get((k[0], k[1], k[2]), 0))
        how_d[int(v[0])][v[1]] += 1
    nba = collections.defaultdict(collections.Counter)
    how_h = collections.defaultdict(collections.Counter)
    for k, v in b2h.items():
        nba[int(k[2])][int(v[0])] += 1
        how_h[int(k[2])][v[1]] += 1
    pl = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(HERE)), "history", "Players.csv.gz"))
    pl["nm"] = (pl.firstName.fillna("") + " " + pl.lastName.fillna("")).str.strip()
    byname = pl.groupby(pl.nm.map(norm)).personId.agg(list)
    hist_span = HP.groupby("pid").sy.agg(["min", "max"])
    claimed = {x for v in nba.values() for x in v}
    out, conflicts = {}, []
    for pid in sorted(int(x) for x in yrs.index):
        nm = pn.get(pid, "")
        e = {"bdl_name": nm, "seasons": [lab(int(yrs["min"][pid])), lab(int(yrs["max"][pid]))],
             "teams": tms[pid], "games": int(ng[pid]), "nba_id": None, "nba_id_how": None,
             "databin": [n for n, _ in names[pid].most_common()]}
        v = nba.get(pid)
        if v and len(v) == 1:
            e["nba_id"] = next(iter(v))
            e["nba_id_how"] = "same games in history (" + how_h[pid].most_common(1)[0][0] + ")"
        elif v:
            conflicts.append((pid, nm, dict(v)))
            e["nba_id_how"] = "conflict: lines match more than one NBA id"
        else:
            ids = [i for i in byname.get(norm(nm), []) if i not in claimed]
            # Players who only played for folded teams or in seasons history/ does not cover:
            # a name is accepted only if exactly one NBA id has it and that id never appears
            # in history/ (so it cannot be a later namesake).
            ids = [i for i in ids if i not in hist_span.index]
            if len(ids) == 1 and len(byname.get(norm(nm), [])) == 1:
                e["nba_id"], e["nba_id_how"] = int(ids[0]), "only NBA id with this name, not seen elsewhere"
            elif pid in HAND_IDS:
                e["nba_id"], e["nba_id_how"] = HAND_IDS[pid], "by hand"
            else:
                e["nba_id_how"] = "not matched"
        if e["databin"]:
            e["databin_how"] = how_d[pid].most_common(1)[0][0]
        out[pid] = e
    c["conflicts"] = conflicts
    dup = collections.Counter(e["nba_id"] for e in out.values() if e["nba_id"])
    c["dup_ids"] = [k for k, n in dup.items() if n > 1]
    return out


def build(c):
    D, S, G, H, M, ML, P = (c[k] for k in ("D", "S", "G", "H", "M", "ML", "P"))
    seasons = c["seasons"]
    V = c["V"] = settle(c)
    log("settled")
    total, miss, only = games_table(c)
    log("games counted")
    pmap = players_part(c)
    log("players mapped")
    c["ghosts"] = ghosts(c)
    stot, stj = season_totals(c)
    matched = set(M.li)
    dm = D.index.isin(M.li)
    empty_row = D.index.isin(c["empty_rows"])
    bo = c["bo"] = P[~P.index.isin(M.ri) & P.kind.isin(["RS", "PO"])]
    c["wrong_names"] = wrong_names(c)
    R = {}
    for sy in seasons:
        r = R[sy] = {}
        d = (D.sy == sy).values & ~empty_row
        r["empty_rows"] = int(((D.sy == sy).values & empty_row).sum())
        r["games"] = total[sy]
        r["miss"] = int((miss.sy == sy).sum())
        r["rows"] = int(d.sum())
        r["both"] = int((d & dm).sum())
        r["donly"] = r["rows"] - r["both"]
        x = D[d & ~dm]
        r["donly_garbage"] = int(((x["min"] <= 1) & (x.pts == 0) & (x.fga == 0)).sum())
        r["bonly"] = int((bo.sy == sy).sum())
        b = bo[bo.sy == sy]
        r["bonly_games"] = int((only.sy == sy).sum())
        r["bonly_in_only"] = int(b.gid.isin(set(only.gid)).sum())
        for st in STATS:
            v = V[st]
            v = v[v.sy.values == sy]
            if not len(v) or not v.rec.iloc[0]:
                continue
            r[st] = dict(n=len(v), ok=int(v.ok.sum()), blank=int(v.blank.sum()), mism=int(v.mism.sum()),
                         derr=int((v.side == 1).sum()), berr=int((v.side == 2).sum()),
                         zero=int(v.zero_blank.sum()),
                         open=int((v.mism & (v.side == 0)).sum()))
            hz = v[v.h.notna()]
            r[st]["hist"] = len(hz)
            r[st]["d_eq_h"] = int(same(st, hz.a.values, hz.h.values).sum())
            r[st]["b_eq_h"] = int((same(st, hz.b.values, hz.h.values)).sum())
            r[st]["h0"] = int((hz.h == 0).sum())
            r[st]["d_made_up"] = int(((hz.h == 0) & (hz.b == 0) & (hz.a > 0)).sum())
        tg = c["tg"]
        t = tg[(tg.sy == sy) & tg.B.notna() & (tg.score > 0)]
        r["tg_all"] = int(((tg.sy == sy) & tg.B.notna()).sum())
        r["tg"], r["tg_ok"] = len(t), int((t.B == t.score).sum())
        ga = 100 * (r["games"] - r["miss"]) / max(1, r["games"])
        ro = 100 * r["both"] / max(1, r["rows"])
        stp = {k: 100 * (r[k]["ok"] + r[k]["derr"]) / r[k]["n"] for k in KEY3 if k in r}
        r["g_pct"], r["r_pct"], r["k_pct"] = ga, ro, stp
        low = min([ga, ro] + list(stp.values())) if stp else 0
        r["verdict"] = "main" if low >= 99.5 else "gaps" if low >= 95 else "keep"
    c["R"] = R
    use = [s for s in seasons if R[s]["verdict"] != "keep"]
    av = averages(c, use)
    av_all = av if len(use) == len(seasons) else averages(c, seasons)
    log("averages done")
    c.update(total=total, miss=miss, only=only, bo=bo, pmap=pmap, stot=stot, av=av, av_all=av_all, use=use)
    import write_md
    write_md.write(c)
