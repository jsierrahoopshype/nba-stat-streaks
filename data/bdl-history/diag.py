"""TEMPORARY: prints small counts to the log. Removed before merging."""
import pickle, sys, os, glob
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
c = pickle.load(open(sys.argv[1], "rb"))
S, G, D, HP, H, V, rs, M = (c[k] for k in ("S", "G", "D", "HP", "H", "V", "rs", "M"))
P = lambda *a: print("[diag]", *a)
P("games without score by season", G[~(G.hs > 0)].groupby("sy").size().to_dict())
for st in ("min", "pts", "reb", "ast", "stl"):
    v = V[st]; b = v[v.side == 2]
    P(st, "BDL wrong by season", b.sy.value_counts().sort_index().to_dict())
    P(st, "BDL wrong sizes", (b.b - b.a).round().value_counts().head(8).to_dict())
    g = S.gid.loc[b.ri]; P(st, "most games", [(int(k), S.loc[S.gid == k, "date"].iloc[0], S.loc[S.gid == k, "F"].unique().tolist(), int(n)) for k, n in g.value_counts().head(8).items()])
q = S[(S.has_line) & ~S.played]
P("0:00 lines with numbers", q.groupby("sy").size().to_dict())
inS = HP.index.isin(S.hi.dropna().astype(int)); P("history played rows found in BDL %", (100 * pd.Series(inS, index=HP.sy.values).groupby(level=0).mean()).round(2).to_dict())
x = S[(S.nn == "moses malone") & (S.pid == 2655)]; P(x[["date", "F", "op", "min", "pts", "reb", "has_line"]].to_string())
P(S[(S.sy == 1948) & (S.date == "1948-04-10")][["name", "F", "op", "pts", "score", "fgm", "ftm"]].to_string())
P("bdl kinds", G.groupby(["sy", "kind"]).size().loc[2020:].to_dict())
o = c["bo"]; P("only in BDL: share with all zeros", ((o.pts.fillna(0) == 0) & (o["min"].fillna(0) == 0)).groupby(o.sy).agg(["sum", "size"]).to_dict("index"))
do = D[~D.index.isin(M.li)]; P("only in data.bin", do.groupby("sy").pts.agg(["size", "sum"]).to_dict("index"))
P(do[do.sy.isin([1985, 1986, 1992, 1993])].groupby(["sy", "F", "op"]).agg(n=("pts", "size"), p=("pts", "sum")).sort_values("n").tail(20).to_string())
