"""TEMPORARY: prints small counts to the log. Removed before merging."""
import pickle, sys, os
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
c = pickle.load(open(sys.argv[1], "rb"))
S, G, D, HP, H, V, rs, M = (c[k] for k in ("S", "G", "D", "HP", "H", "V", "rs", "M"))
P = lambda *a: print("[diag]", *a)
o = c["bo"].copy()
gsec = S.sec.fillna(0).groupby([S.gid, S.F]).sum()
o["gmin"] = gsec.reindex(pd.MultiIndex.from_arrays([o.gid, o.F])).values
o["zero"] = o.sec.fillna(0) == 0
o["nopts"] = o.pts.fillna(0) == 0
o["junk"] = o.zero & (o.gmin > 0)
P("only BDL: n / no minutes though the team has minutes / of those with points / team without any minutes")
P(o.groupby("sy").apply(lambda x: (len(x), int(x.junk.sum()), int((x.junk & ~x.nopts).sum()), int((x.gmin == 0).sum()))).to_dict())
tg = c["tg"]
k = pd.MultiIndex.from_arrays([o.gid, o.F])
o["B"], o["score"] = tg.B.reindex(k).values, tg.score.reindex(k).values
q = o.groupby(["gid", "F", "sy"]).agg(x=("pts", "sum"), B=("B", "first"), score=("score", "first"), n=("pts", "size")).reset_index()
q = q[q.score > 0]
q["with"], q["without"] = q.B == q.score, (q.B - q.x) == q.score
q["dec"] = (q.sy // 10) * 10
P("team-games with only-BDL lines: adds up with them / only without them / neither / same", q.groupby("dec").apply(lambda t: (len(t), int((t["with"] & ~t["without"]).sum()), int((~t["with"] & t["without"]).sum()), int((~t["with"] & ~t["without"]).sum()), int((t["with"] & t["without"]).sum()))).to_dict())
for sy, nm in ((1983, "larry smith"), (1985, "bernard thompson"), (1983, "michael cooper"), (1985, "edgar jones"), (1981, "art collins"), (1983, "clay johnson")):
    x = o[(o.sy == sy) & (o.nn == nm)]
    P(nm, sy, "only-BDL lines", x[["date", "F", "op", "min", "pts", "reb", "B", "score"]].head(6).to_string())
    a = V["pts"]; a = a[(a.sy == sy)]; d = D.loc[a.li.values]; w = (d.nn == nm).values
    P(nm, "paired", int(w.sum()), "sum data.bin", a.a[w].sum(), "sum BDL", a.b[w].sum())
P("examples 1976-82", o[(o.sy.between(1976, 1982))].sample(12, random_state=1)[["date", "name", "F", "op", "min", "pts", "gmin", "B", "score"]].to_string())
P("examples 1950-75", o[(o.sy.between(1950, 1975))].sample(12, random_state=1)[["date", "name", "F", "op", "min", "pts", "gmin", "B", "score"]].to_string())
