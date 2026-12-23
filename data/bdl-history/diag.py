"""TEMPORARY. Removed before merging."""
import pickle, sys, os
import pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
c = pickle.load(open(sys.argv[1], "rb")); S, D, M, V, rs = (c[k] for k in ("S", "D", "M", "V", "rs"))
g = S.loc[c["ghosts"]]; print("[diag] paired ghosts", g[g.index.isin(M.ri)][["date", "name", "F", "op", "pts", "score"]].head(15).to_string())
# context for the outside check
import write_md
rows = write_md.sample(c)
v = {}
for r in rows:
    print("[diag] sample", r)
