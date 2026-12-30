"""
archive_same.py - TEST ONLY: are the shots in the release files of jsierrahoopshype/nba-data-archive
(tag "shotdetail", collected by Vladislav Shufinskiy, github.com/shufinskiy/nba_data, Apache 2.0) the
same as the ones NBA Shot Charts uses today? Every row, every column, same order, per season. Prints counts.

  python archive_same.py 1996 2001
"""
import hashlib
import io
import json
import sys
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import bdl_shots_past as P

URL = "https://github.com/jsierrahoopshype/nba-data-archive/releases/download/shotdetail/%s.tar.xz"


def release(kind, season):
    name = "shotdetail_%s%d" % ("po_" if kind == "po" else "", season)
    with urllib.request.urlopen(URL % name, timeout=120) as r:
        raw = r.read()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as t:
        csv = [m for m in t.getmembers() if m.isfile() and m.name.endswith(".csv")]
        assert len(csv) == 1, [m.name for m in t.getmembers()]
        df = pd.read_csv(io.BytesIO(t.extractfile(csv[0]).read()), low_memory=False)
    return df, hashlib.sha256(raw).hexdigest(), len(raw)


def plain(df, cols):
    """Every value as text, so 5, 5.0 and '5' are the same and a missing value is ''."""
    out = {}
    for c in cols:
        s = df[c]
        if pd.api.types.is_float_dtype(s) and (s.dropna() % 1 == 0).all():
            s = s.astype("Int64")
        out[c] = s.astype("string").fillna("").reset_index(drop=True)
    return pd.DataFrame(out)


def one(season):
    today, res = P.archive(season=season), []
    for kind in ("rg", "po"):
        a = today[today._season_type == kind]
        b, sha, size = release(kind, season)
        cols = [c for c in a.columns if not c.startswith("_season")]
        lost = [c for c in cols if c not in b.columns]
        r = {"season": season, "kind": kind, "today": len(a), "release": len(b), "games": int(a.GAME_ID.nunique()),
             "games_release": int(b.GAME_ID.nunique()), "columns": len(cols), "columns_missing": lost, "mb": round(size / 1e6, 2), "sha256": sha}
        if not lost:
            x, y = plain(a, cols), plain(b, cols)
            r["same_order"] = len(x) == len(y) and bool((x == y).all(axis=None))
            if len(x) == len(y) and not r["same_order"]:
                d = {c: (x[c] != y[c]) for c in cols}
                r["columns_that_differ"] = {c: int(v.sum()) for c, v in d.items() if v.any()}
                r["examples"] = {c: sorted({"%s > %s" % t for t in zip(x[c][v], y[c][v])})[:12] for c, v in d.items() if v.any()}
            hx, hy = pd.util.hash_pandas_object(x, index=False), pd.util.hash_pandas_object(y, index=False)
            cx, cy = hx.value_counts(), hy.value_counts()
            r["only_today"] = int(cx.sub(cy, fill_value=0).clip(lower=0).sum())
            r["only_release"] = int(cy.sub(cx, fill_value=0).clip(lower=0).sum())
        res.append(r)
    return res


if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    P.archive(["GAME_ID"], lo)                       # download once
    with ThreadPoolExecutor(3) as ex:
        for rows in ex.map(one, range(lo, hi + 1)):
            for r in rows:
                print("SAME " + json.dumps(r), flush=True)
