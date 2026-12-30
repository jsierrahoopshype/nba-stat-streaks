"""
build_past_shots.py - run once: the past seasons of NBA Shot Charts as its own files, one per season.

  python build_past_shots.py 2016     (from the cache; asks Ball Don't Lie nothing)

2002-03 to 2025-26: every shot is Ball Don't Lie's (shooter, period, clock, result, spot, zones,
distance, shot type). It has no event numbers and no game ids of its own that the site could use, so
each shot takes them from today's list, paired shot by shot. Filled from the release files of
jsierrahoopshype/nba-data-archive (nba_data by Vladislav Shufinskiy, Apache 2.0): 1996-97 to 2001-02,
a game or a single shot Ball Don't Lie doesn't have, and a field it leaves empty.
Shots only Ball Don't Lie has are left out, so totals stay as they are.

Player names keep today's spelling, because page addresses are made from them.
Writes past/<season>.parquet and past/<season>.json: every value that is not today's.
"""
import collections
import json
import os
import sys

import pandas as pd

import archive_same as A
import bdl_shots_past as P

COLS = ["GAME_ID", "GAME_EVENT_ID", "PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "TEAM_NAME", "PERIOD", "MINUTES_REMAINING",
        "SECONDS_REMAINING", "ACTION_TYPE", "SHOT_TYPE", "SHOT_ZONE_BASIC", "SHOT_ZONE_AREA", "SHOT_ZONE_RANGE",
        "SHOT_DISTANCE", "LOC_X", "LOC_Y", "SHOT_MADE_FLAG", "GAME_DATE", "HTM", "VTM", "_season", "_season_type"]
OWN = COLS[2:3] + COLS[4:5] + COLS[6:18]          # what a Ball Don't Lie row brings


def pair(a, b):
    """P.pair, but two shots of one player in the same second, spot and result are told apart by shot type."""
    out, la, lb = [], set(range(len(a))), set(range(len(b)))
    ix = collections.defaultdict(list)
    for j, t in enumerate(b):
        ix[(t["p"], t["c"], t["pid"], t["m"])].append(j)
    cand = [(P.far(s, b[j]), s["act"].lower() != b[j]["act"].lower(), abs(i - j), i, j)
            for i, s in enumerate(a) for j in ix.get((s["p"], s["c"], s["pid"], s["m"]), [])]
    for *_, i, j in sorted(cand):
        if i in la and j in lb:
            la.discard(i)
            lb.discard(j)
            out.append((i, j))
    ra, rb = sorted(la), sorted(lb)
    more, la2, lb2 = P.pair([a[i] for i in ra], [b[j] for j in rb])
    return out + [(ra[i], rb[j]) for i, j, _ in more], [ra[i] for i in la2], [rb[j] for j in lb2]


def release(season, today):
    """The season's rows from the release files, in today's order, checked against today's."""
    out = []
    for kind in ("rg", "po"):
        b, _, _ = A.release(kind, season)
        out.append(b.assign(_season=season, _season_type=kind))
    # today's list has the regular season or the playoffs first; both are kept whole and in order
    out = pd.concat([out[0 if k == "rg" else 1] for k in today._season_type.drop_duplicates()], ignore_index=True)
    names = [c for c in COLS if c != "PLAYER_NAME"]
    x, y = A.plain(today, names), A.plain(out, names)
    assert len(x) == len(y) and bool((x == y).all(axis=None)), "the release files are not today's shots"
    out["PLAYER_NAME"] = today["PLAYER_NAME"].to_numpy()
    return out[COLS].astype(today[COLS].dtypes.to_dict())


def build(season):
    today = P.archive(season=season).reset_index(drop=True)
    base = release(season, today)
    out, n, extra = base.copy(), collections.Counter(), []
    out["src"] = "nba_data"
    if season >= 2002:
        ours = P.our_games(today)
        m = P.match_games(ours, P.load("games-%d.json.gz" % season))
        c = P.load("shots-%d.json.gz" % season)
        by = {str(k).zfill(10): g for k, g in today.groupby("GAME_ID")}
        P.settle(ours, m, c, by)
        shots = {g["id"]: (P.our_shots(by[g["id"]]), [dict(P.theirs_shot(r), tid=P.TEAM.get(r[4])) for r in c.get(str(m[g["id"]]["id"]), [])])
                 for g in ours}
        pmap, _ = P.players_by_shots(shots.values())
        say = {str(v).lower(): v for v in today.ACTION_TYPE.unique()}
        new = {k: out[k].tolist() for k in OWN + ["src"]}
        for gid, (a, b) in shots.items():
            where = by[gid].index.tolist()
            if not b:
                n["games filled"] += 1
                n["shots of filled games"] += len(a)
                extra.append(["game filled from nba_data", gid, len(a)])
                continue
            for t in b:
                t["pid"] = pmap.get(t["pid"], "bdl%s" % t["pid"])
            pairs, la, lb = pair(a, b)
            n["left out, only at BDL"] += len(lb)
            for i in la:
                n["kept, not at BDL"] += 1
                extra.append(["shot kept from nba_data", gid, a[i]["e"]])
            for i, j in pairs:
                t, w = b[j], where[i]
                if not t["zb"] or t["x"] is None:      # half a shot: today's stays whole
                    n["kept, no zone at BDL"] += 1
                    extra.append(["shot kept from nba_data", gid, a[i]["e"]])
                    continue
                val = {"PLAYER_ID": t["pid"], "TEAM_ID": t["tid"], "PERIOD": t["p"], "MINUTES_REMAINING": t["c"] // 60,
                       "SECONDS_REMAINING": t["c"] % 60, "ACTION_TYPE": say.get(t["act"].lower(), t["act"]),
                       "SHOT_TYPE": "3PT Field Goal" if t["3"] else "2PT Field Goal", "SHOT_ZONE_BASIC": t["zb"],
                       "SHOT_ZONE_AREA": t["z3"][0], "SHOT_ZONE_RANGE": t["z3"][1], "SHOT_DISTANCE": t["d"], "LOC_X": t["x"],
                       "LOC_Y": t["y"], "SHOT_MADE_FLAG": t["m"]}
                assert isinstance(val["PLAYER_ID"], int), (gid, val["PLAYER_ID"])
                for k, v in val.items():
                    if v is None or v == "":
                        n["empty at BDL, filled: " + k] += 1
                    else:
                        new[k][w] = v
                new["src"][w] = "bdl"
                n["bdl"] += 1
        for k, v in new.items():
            out[k] = pd.Series(v, index=out.index).astype(out[k].dtype)
        # a shot whose shooter changed takes that player's name and team of the season
        name = dict(zip(today.PLAYER_ID, today.PLAYER_NAME))
        club = dict(zip(today.TEAM_ID, today.TEAM_NAME))
        moved = out.PLAYER_ID != today.PLAYER_ID
        out.loc[moved, "PLAYER_NAME"] = out.PLAYER_ID[moved].map(name)
        moved = out.TEAM_ID != today.TEAM_ID
        out.loc[moved, "TEAM_NAME"] = out.TEAM_ID[moved].map(club)
    diff, per = [], {}
    x, y = A.plain(today, COLS), A.plain(out, COLS)
    for k in COLS:
        w = x.index[x[k] != y[k]]
        per[k] = len(w)
        diff += [[str(out.GAME_ID[i]).zfill(10), int(out.GAME_EVENT_ID[i]), today.PLAYER_NAME[i], k, x[k][i], y[k][i]] for i in w[:400]]
    os.makedirs("past", exist_ok=True)
    out.to_parquet("past/%d.parquet" % season, compression="zstd", compression_level=19, index=False)
    rep = {"season": season, "rows": len(out), "rows today": len(today), "games": int(out.GAME_ID.nunique()), "counts": dict(n),
           "changed values": {k: v for k, v in per.items() if v}, "changed shots": len({tuple(d[:2]) for d in diff}), "notes": extra}
    with open("past/%d.json" % season, "w", encoding="utf-8") as f:
        json.dump(dict(rep, diff=diff), f, ensure_ascii=False)
    print("BUILT " + json.dumps(rep, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        build(int(s))
