"""
compare.py - Ball Don't Lie history vs BoxScoreLab's data.bin, season by season. TEST ONLY.

Reads   data/bdl-history/raw/ (BDL, from fetch.py), <ext>/data.bin, <ext>/salaries.json,
        <ext>/rs-stats.csv (season totals) and history/ (this repo's own files).
Writes  COMPARE.md, player-map.json and team-map.json in data/bdl-history/. Nothing else.

How rows are lined up. data.bin has no dates and no game ids, only player name, season,
team, opponent and the numbers, so:
  1. A data.bin player on a team in a season is paired with a BDL player on that same team
     and season by name, or by the points he scored against each opponent when the
     spelling differs. Never by name alone across eras.
  2. His rows against each opponent are then paired by their numbers: first exact, then
     looser, and in order only when both sides have the same number of rows left.

Seasons are END years inside this file (1996 = 1995-96), as in data.bin.
"""
import argparse
import collections
import gzip
import json
import os
import re
import sys
import unicodedata

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(HERE, "raw")
sys.path.insert(0, HERE)
import teams as T   # noqa: E402
from hand_checks import EXCLUDE_PAIRS   # noqa: E402

FIRST, LAST = 1947, 2026
# our name -> (data.bin column, BDL column, first season the NBA recorded it)
STATS = {
    "min": (3, "min", 1952), "pts": (4, "pts", 1947), "reb": (13, "reb", 1951), "ast": (14, "ast", 1947),
    "stl": (15, "stl", 1974), "blk": (16, "blk", 1974), "tov": (17, "turnover", 1978), "pf": (18, "pf", 1947),
    "fgm": (5, "fgm", 1947), "fga": (6, "fga", 1947), "ftm": (9, "ftm", 1947), "fta": (10, "fta", 1947),
    "tpm": (7, "fg3m", 1980), "tpa": (8, "fg3a", 1980), "oreb": (11, "oreb", 1974), "dreb": (12, "dreb", 1974),
}
LABEL = {"min": "MIN", "pts": "PTS", "reb": "REB", "ast": "AST", "stl": "STL", "blk": "BLK", "tov": "TOV",
         "pf": "PF", "fgm": "FGM", "fga": "FGA", "ftm": "FTM", "fta": "FTA", "tpm": "3PM", "tpa": "3PA",
         "oreb": "OREB", "dreb": "DREB"}
BDL_COLS = ["sid", "gid", "pid", "tid", "min", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb",
            "reb", "ast", "stl", "blk", "turnover", "pf", "pts"]
# In-Season Tournament finals: the NBA counts them in no statistic. (home/visitor order free)
CUP_FINALS = {("2023-12-09", "IND", "LAL"), ("2024-12-17", "MIL", "OKC"), ("2025-12-16", "NYK", "SAS")}
SUFFIX = {"jr", "sr", "ii", "iii", "iv", "v"}


def log(*a):
    print("[compare]", *a, flush=True)


def norm(name, keep_suffix=False):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[.'`]", "", s)
    s = re.sub(r"[^a-z ]+", " ", s)
    return " ".join(t for t in s.split() if keep_suffix or t not in SUFFIX)


def lab(sy):
    return f"{sy - 1}-{sy % 100:02d}"


def pct(a, b, nd=2):
    """Percentage cut (never rounded up), so 100% always means every single one."""
    if not b:
        return "n/a"
    q = 10 ** nd
    return f"{np.floor(100 * q * a / b) / q:.{nd}f}%"


# --------------------------------------------------------------------------- load
def read_jsonl(name):
    fp = os.path.join(RAW, name + ".jsonl.gz")
    if not os.path.exists(fp):
        return []
    with gzip.open(fp, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def seconds(v):
    if v is None or v == "":
        return np.nan
    try:
        if ":" in str(v):
            m, s = str(v).split(":", 1)
            return int(float(m or 0)) * 60 + float(s or 0)
        return float(v) * 60
    except ValueError:
        return np.nan


def load_bdl(seasons):
    tm = {}
    for t in read_jsonl("teams"):
        full = str(t.get("full_name") or "").strip()
        for c, eras in T.ERA_NAMES.items():
            if len(eras) and (full in {n for *_, n in eras}) and (t["id"] <= 30) == (eras[-1][1] == 9999):
                tm[t["id"]] = c
        if full == "LA Clippers":
            tm[t["id"]] = "LAC"
        if full == "Sheboygan Redskins":
            tm[t["id"]] = "SHE"
    players = {p["id"]: p for p in read_jsonl("players")}
    gs, ss, playin, state = [], [], set(), {}
    sf = os.path.join(RAW, "state.json")
    if os.path.exists(sf):
        with open(sf, encoding="utf-8") as f:
            state = json.load(f)
    for sy in seasons:
        y = sy - 1
        gs += [[sy] + g for g in read_jsonl(f"games-{y}")]
        s = pd.DataFrame(read_jsonl(f"stats-{y}"), columns=BDL_COLS)
        if len(s):
            s["sy"] = sy
            s["sec"] = s["min"].map(seconds)
            for c in BDL_COLS[5:]:
                s[c] = pd.to_numeric(s[c], errors="coerce").astype("float32")
            ss.append(s.drop(columns="min"))
        playin |= {r[1] for r in read_jsonl(f"playin-{y}")}
    G = pd.DataFrame(gs, columns=["sy", "gid", "date", "season", "status", "post", "hid", "vid", "hs", "vs"])
    G = G.drop_duplicates("gid", keep="last")
    G["home"], G["vis"] = G.hid.map(tm), G.vid.map(tm)
    S = pd.concat(ss, ignore_index=True).drop_duplicates("sid", keep="last")
    return G, S, players, tm, playin, state


def load_databin(path):
    b = json.loads(gzip.open(path).read())
    rows = [(n, i, b["t"][r[0]], b["t"][r[1]], r[19], r[20], *[r[c] for c, *_ in STATS.values()])
            for n, v in b["d"].items() for i, r in enumerate(v)]
    D = pd.DataFrame(rows, columns=["name", "i", "tnick", "onick", "ty", "sy", *STATS])
    f = {(n, sy): T.code(n, sy) for n, sy in set(zip(D.tnick, D.sy)) | set(zip(D.onick, D.sy))}
    D["F"] = [f[k] for k in zip(D.tnick, D.sy)]
    D["op"] = [f[k] for k in zip(D.onick, D.sy)]
    D["nn"] = D.name.map({n: norm(n) for n in D.name.unique()})
    return D


def load_history():
    p = os.path.join(ROOT, "history", "PlayerStatistics_hist.csv.gz")
    H = pd.read_csv(p, low_memory=False)
    g = H.gameId.astype(str).str.zfill(10)
    yy = g.str[3:5].astype(int)
    H["sy"] = np.where(yy >= 46, 1901, 2001) + yy
    H["kind"] = g.str[2]                              # 2 regular season, 4 playoffs, 6 Cup final
    H["date"] = H.gameDate.str[:10]
    k = list(zip(H.playerteamName, H.sy, H.playerteamCity))
    f = {x: T.code(*x) for x in set(k)}
    H["F"] = [f[x] for x in k]
    H = H.rename(columns={"points": "pts", "reboundsTotal": "reb", "assists": "ast", "steals": "stl",
                          "blocks": "blk", "threePointersMade": "tpm", "fieldGoalsAttempted": "fga",
                          "freeThrowsAttempted": "fta"})
    H["sec"] = H.numMinutes * 60
    H["name"] = (H.firstName.fillna("") + " " + H.lastName.fillna("")).str.strip()
    H["nn"] = H.name.map({n: norm(n) for n in H.name.unique()})
    H["pid"] = H.personId.astype("Int64")
    # Players who did play: minutes, or any number on the line, or an old game with no minutes at all.
    st = H[["pts", "reb", "ast", "stl", "blk", "tpm", "fga", "fta"]].fillna(0).sum(axis=1)
    game_min = H.groupby("gameId").sec.transform("sum")
    H["played"] = (H.sec.fillna(0) > 0) | (st > 0) | ((game_min == 0) & H.comment.isna())
    teams = H.groupby("gameId").F.agg(lambda x: tuple(sorted(set(x))))
    two = teams[teams.map(len) == 2]
    H = H[H.gameId.isin(two.index)].copy()
    pair = H.gameId.map(two)
    H["op"] = [b if a == x else a for (a, b), x in zip(pair, H.F)]
    # season dates of the postponed 2024-25 games the main file lacks
    pp = pd.read_csv(os.path.join(ROOT, "history", "patch_missing_games.csv.gz"))
    q = pd.DataFrame({"pid": pp.PLAYER_ID.astype("Int64"), "name": pp.PLAYER_NAME, "nn": pp.PLAYER_NAME.map(norm),
                      "gameId": pp.GAME_ID, "date": pp.GAME_DATE, "sy": 2025, "kind": "2", "F": pp.TEAM_ABBREVIATION,
                      "op": pp.MATCHUP.str[-3:], "sec": pp.MIN * 60, "pts": pp.PTS, "reb": pp.REB, "ast": pp.AST,
                      "stl": pp.STL, "blk": pp.BLK, "tpm": pp.FG3M, "fga": pp.FGA, "fta": pp.FTA, "played": True})
    have = set(zip(H.date, H.F))
    q = q[[(d, f) not in have for d, f in zip(q.date, q.F)]]
    cols = ["pid", "name", "nn", "gameId", "date", "sy", "kind", "F", "op", "sec", "played",
            "pts", "reb", "ast", "stl", "blk", "tpm", "fga", "fta"]
    log(f"history: {len(H)} rows, {H.gameId.nunique()} games, +{len(q)} patch rows")
    eras = {(a, b): f"{c} {n}" for a, b, c, n in
            H[["F", "sy", "playerteamCity", "playerteamName"]].drop_duplicates().itertuples(index=False)}
    eras_all = H.groupby(["F", "sy", "playerteamCity", "playerteamName"]).gameId.nunique().reset_index()
    return pd.concat([H[cols], q[cols]], ignore_index=True), eras, eras_all


# --------------------------------------------------------------------------- pairing
def tokens_overlap(a, b):
    a, b = set(a.split()), set(b.split())
    return bool(a & b)


def assign(L, R, key):
    """{(sy, F, left id): (right id, how, share)}: who is who, one team-season at a time.
    L and R need sy, F, id, nn, pts and `key` (opponent, or date when both have dates)."""
    c = ["sy", "F", key, "pts"]
    a = L.groupby(c + ["id"], observed=True).size().rename("na").reset_index()
    b = R.groupby(c + ["id"], observed=True).size().rename("nb").reset_index()
    m = a.merge(b, on=c, suffixes=("_l", "_r"))
    m["n"] = np.minimum(m.na, m.nb)
    m = m.groupby(["sy", "F", "id_l", "id_r"]).n.sum().reset_index()
    nl, nr = L.groupby(["sy", "F", "id"]).size(), R.groupby(["sy", "F", "id"]).size()
    ln, rn = dict(zip(L.id, L.nn)), dict(zip(R.id, R.nn))
    share = {}
    for sy, f, x, y, n in m.itertuples(index=False):
        share.setdefault((sy, f), {})[(x, y)] = n
    left, right = collections.defaultdict(list), collections.defaultdict(list)
    for (sy, f, x), n in nl.items():
        left[(sy, f)].append((x, n))
    for (sy, f, x), n in nr.items():
        right[(sy, f)].append((x, n))
    out = {}
    for k, xs in left.items():
        sh, cand = share.get(k, {}), []
        for x, nx in xs:
            for y, ny in right.get(k, []):
                n = sh.get((x, y), 0)
                s = n / max(nx, ny)
                w = n / min(nx, ny)           # one side may lack games
                if (x, y) in EXCLUDE_PAIRS:
                    continue
                if ln[x] == rn[y]:
                    cand.append((3 + s, x, y, "name", s))
                elif tokens_overlap(ln[x], rn[y]) and (s >= .5 or (w >= .8 and min(nx, ny) >= 5)):
                    cand.append((2 + s, x, y, "similar name + his games", s))
                elif s >= .85 and min(nx, ny) >= 5:
                    cand.append((1 + s, x, y, "his games only", s))
        cand.sort(key=lambda t: (-t[0], str(t[1]), str(t[2])))
        ux, uy = set(), set()
        for _, x, y, how, s in cand:
            if x in ux or y in uy:
                continue
            ux.add(x)
            uy.add(y)
            out[(*k, x)] = (y, how, s)
    # Second look: same two people already paired in 1+ other team-seasons, both present here.
    votes = collections.Counter((k[2], v[0]) for k, v in out.items())
    best = {}
    for (x, y), n in votes.items():
        if n > best.get(x, (0, None))[0]:
            best[x] = (n, y)
    for k, xs in left.items():
        taken = {out[(*k, x)][0] for x, _ in xs if (*k, x) in out}
        here = {y for y, _ in right.get(k, [])}
        for x, _ in xs:
            y = best.get(x, (0, None))[1]
            if (*k, x) not in out and y in here and y not in taken:
                out[(*k, x)] = (y, "same player in other seasons", 0.0)
                taken.add(y)
    return out


def pair_rows(L, R, base):
    """Pairs of row labels (L index, R index), one to one, inside groups of `base`."""
    L, R = L[base + ["pts", "reb", "ftm", "m"]].copy(), R[base + ["pts", "reb", "ftm", "m"]].copy()
    got = []
    for extra in (["pts", "reb", "ftm", "m"], ["pts", "reb", "m"], ["pts", "ftm", "reb"], ["pts", "reb"],
                  ["pts", "m"], ["pts", "ftm"], ["reb", "m"], ["pts"], None):
        k = base + (extra or [])
        l, r = L.dropna(subset=k), R.dropna(subset=k)
        if extra and {"reb", "m"} & set(extra):  # data.bin's rebounds and minutes are estimates before 1985-86
            l, r = l[l.sy >= 1986], r[r.sy >= 1986]
        if extra is None:                    # leftovers: in order, only if equally many on both sides
            cl, cr = l.groupby(base).size().rename("cl"), r.groupby(base).size().rename("cr")
            l, r = l.join(cl, on=base).join(cr, on=base), r.join(cl, on=base).join(cr, on=base)
            l, r = l[l.cl == l.cr], r[r.cl == r.cr]
        l = l.assign(q=l.groupby(k).cumcount(), li=l.index)
        r = r.assign(q=r.groupby(k).cumcount(), ri=r.index)
        m = l[k + ["q", "li"]].merge(r[k + ["q", "ri"]], on=k + ["q"])
        got.append(m[["li", "ri"]])
        L, R = L.drop(m.li), R.drop(m.ri)
    return pd.concat(got, ignore_index=True)


# --------------------------------------------------------------------------- main steps
def prepare_bdl(G, S):
    g = G.set_index("gid")
    S = S[S.gid.isin(g.index)].copy()
    S["home"], S["vis"] = S.gid.map(g.home), S.gid.map(g.vis)
    home = S.tid.values == S.gid.map(g.hid).values
    S["F"] = np.where(home, S.home, S.vis)
    S["op"] = np.where(home, S.vis, S.home)
    S["score"] = np.where(home, S.gid.map(g.hs), S.gid.map(g.vs)).astype(float)
    S["date"] = S.gid.map(g.date)
    S["kind"] = S.gid.map(g.kind)
    cols = ["pts", "reb", "ast", "stl", "blk", "turnover", "pf", "fgm", "fga", "ftm", "fta", "fg3m", "fg3a"]
    some = S[cols].fillna(0).sum(axis=1) > 0
    S["has_line"] = S.pts.notna()
    game_sec = S.sec.fillna(0).groupby(S.gid).transform("sum")
    # Played: time on the floor, or any number, or an old game whose minutes BDL does not have.
    S["played"] = (S.sec.fillna(0) > 0) | some | ((game_sec == 0) & S.pts.notna())
    S = S.rename(columns={"turnover": "tov", "fg3m": "tpm", "fg3a": "tpa"})
    S["min"] = S.sec / 60
    return S


def classify_games(G, playin):
    pair = [tuple(sorted((str(a), str(b)))) for a, b in zip(G.home, G.vis)]
    kind = np.where(G.post, "PO", "RS").astype(object)
    kind[G.gid.isin(playin)] = "PI"
    kind[[(d, *p) in CUP_FINALS for d, p in zip(G.date, pair)]] = "CF"
    G["kind"], G["pair"] = kind, pair
    return G


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", required=True)
    ap.add_argument("--from", dest="a", type=int, default=FIRST)
    ap.add_argument("--to", dest="b", type=int, default=LAST)
    a = ap.parse_args()
    seasons = [y for y in range(a.a, a.b + 1) if os.path.exists(os.path.join(RAW, f"stats-{y - 1}.jsonl.gz"))]

    G, S, players, tmap, playin, state = load_bdl(seasons)
    G = classify_games(G, playin)
    S = prepare_bdl(G, S)
    log(f"BDL: {len(G)} games, {len(S)} rows, {S.played.sum()} played")
    lost = G[G.home.isna() | G.vis.isna()]
    if len(lost):
        log("BDL games with a team that is not an NBA team (left out):",
            lost.groupby("sy").size().to_dict())
    G = G[G.home.notna() & G.vis.notna()].copy()
    S = S[S.gid.isin(G.gid)].copy()
    D = load_databin(os.path.join(a.ext, "data.bin"))
    D = D[D.sy.isin(seasons)].reset_index(drop=True)
    H, eras, eras_all = load_history()
    H = H[H.sy.isin(seasons)].reset_index(drop=True)

    pn = {i: f"{p.get('first_name') or ''} {p.get('last_name') or ''}".strip() for i, p in players.items()}
    S["name"] = S.pid.map(pn).fillna("(no name)")
    S["nn"] = S.name.map({n: norm(n) for n in S.name.unique()})
    D["id"], S["id"], H["id"] = D.name, S.pid, H.pid
    D["m"] = np.floor(D["min"])
    S["m"] = np.floor(S.sec / 60)
    H["m"] = np.floor(H.sec / 60)
    H["ftm"] = np.nan
    # Date order: when a player had the same points twice against a team, first goes with first
    # (data.bin lists each player's games in date order).
    S = S.sort_values(["date", "gid"], kind="stable").reset_index(drop=True)
    H = H.sort_values("date", kind="stable").reset_index(drop=True)

    # data.bin marks playoffs only through 2023-24; its last two seasons mix them in untagged.
    D["po"] = np.where(D.sy <= 2024, np.where(D.ty > 0, "PO", "RS"), "all")
    def po_of(X, k):
        return np.where(X.sy <= 2024, np.where(X[k].isin(["PO", "4"]), "PO", "RS"), "all")
    S["po"], H["po"] = po_of(S, "kind"), po_of(H, "kind")

    P = S[S.played & ~S.kind.isin(["CF"])]
    HP = H[H.played & (H.kind != "6")]

    # ---- who is who
    d2b = assign(D, P, "op")
    b2h = assign(P, HP, "date")
    d2h = assign(D, HP, "op")
    log(f"team-seasons paired: data.bin-BDL {len(d2b)}, BDL-history {len(b2h)}, data.bin-history {len(d2h)}")

    # ---- rows
    D["bpid"] = [d2b.get(k, (None,))[0] for k in zip(D.sy, D.F, D.name)]
    D["npid"] = [d2h.get(k, (None,))[0] for k in zip(D.sy, D.F, D.name)]
    S["npid"] = [b2h.get(k, (None,))[0] for k in zip(S.sy, S.F, S.pid)]
    D["bpid"] = D.bpid.astype("Float64").astype("Int64")
    D["npid"] = D.npid.astype("Float64").astype("Int64")
    S["npid"] = S.npid.astype("Float64").astype("Int64")
    base = ["sy", "F", "op", "po", "who"]
    L = D[D.bpid.notna()].assign(who=lambda x: x.bpid)
    # In the 1948-1950 Finals data.bin has the points one column over (0 points, points under FGM).
    L["pts"] = np.where((L.sy <= 1953) & (L.pts == 0) & (L.fgm > 0), L.fgm, L.pts)
    # (Cup finals stay in here: data.bin wrongly has the 2025-26 one.)
    R = S[S.has_line].assign(who=lambda x: x.pid.astype("Int64"))   # incl. 0:00 lines
    # played lines first; 0:00 lines only for what is left
    m1 = pair_rows(L, R[R.played], base)
    m2 = pair_rows(L.drop(m1.li), R[~R.played], base)
    # tie-break games: one source calls them playoffs, the other regular season
    l, r = L.drop(m1.li).drop(m2.li, errors="ignore"), R[R.played].drop(m1.ri)
    key = ["sy", "F", "op"]
    nl, nr = l[l.pts > 0].groupby(key).size().rename("nl"), r[r.pts > 0].groupby(key).size().rename("nr")
    both = pd.concat([nl, nr], axis=1)
    both = both[(both.nl >= 5) & (both.nr >= 5)].index
    l, r = (x[pd.MultiIndex.from_frame(x[key]).isin(both)] for x in (l, r))
    m3 = pair_rows(l, r, [k for k in base if k != "po"])
    M = pd.concat([m1, m2, m3], ignore_index=True)
    # BDL row -> history row (same date, team, player)
    hk = HP.dropna(subset=["pid"]).drop_duplicates(["date", "F", "pid"])
    hk = pd.Series(hk.index, index=pd.MultiIndex.from_arrays([hk.date, hk.F, hk.pid.astype(int)]))
    s2 = S[S.npid.notna()]
    S["hi"] = np.nan
    S.loc[s2.index, "hi"] = hk.reindex(pd.MultiIndex.from_arrays([s2.date, s2.F, s2.npid.astype(int)])).values
    # data.bin rows with no BDL row -> history, to put a date on them
    left = D.drop(M.li)
    left = left[left.npid.notna()].assign(who=lambda x: x.npid)
    used = set(S.loc[M.ri, "hi"].dropna().astype(int))
    HR = HP[~HP.index.isin(used) & HP.pid.notna()].assign(who=lambda x: x.pid)
    ML = pair_rows(left, HR, base)
    log(f"rows: data.bin {len(D)}, BDL played {len(P)}, paired {len(M)} ({len(m3)} in games one side calls playoffs); "
        f"data.bin-only rows dated through history {len(ML)}")

    ctx = dict(G=G, S=S, D=D, H=H, HP=HP, P=P, M=M, ML=ML, players=players, pn=pn, tmap=tmap, state=state,
               d2b=d2b, b2h=b2h, d2h=d2h, seasons=seasons, eras=eras, eras_all=eras_all, ext=a.ext,
               bdl_teams=read_jsonl("teams"))
    import report
    report.build(ctx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
