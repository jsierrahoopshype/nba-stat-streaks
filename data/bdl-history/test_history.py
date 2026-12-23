"""Small checks of the comparison code on made-up rows. No network, no real data.
  python data/bdl-history/test_history.py"""
import datetime
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare as C   # noqa: E402
import fetch as F     # noqa: E402
import report as R    # noqa: E402
import teams as T     # noqa: E402


def rows(who, sy, f, op, lines):
    return [dict(id=who[0], nn=C.norm(who[1]), sy=sy, F=f, op=op, po="RS", who=who[0], pts=p, reb=r, ftm=0, m=m)
            for p, r, m in lines]


def test_names():
    assert C.norm("Luka Dončić") == "luka doncic"
    assert C.norm("Gary Trent Jr.") == C.norm("Gary Trent")
    assert C.norm("Brandon Williams (1975)") == "brandon williams"


def test_team_names():
    assert T.era_name(T.code("SuperSonics", 1996), 1996) == "Seattle SuperSonics"
    assert T.era_name(T.code("Thunder", 2012), 2012) == "Oklahoma City Thunder"
    assert T.code("Hawks", 1950) == "WAT" and T.code("Blackhawks", 1950) == "ATL"
    assert T.code("Hornets", 2008, "New Orleans") == "NOP" and T.code("Hornets", 2015) == "CHA"
    assert T.code("Bullets", 1950, "Baltimore") == "BAL" and T.code("Bullets", 1970, "Baltimore") == "WAS"
    for f, eras in T.ERA_NAMES.items():
        for (_, b, _), (a2, _, _) in zip(eras, eras[1:]):
            assert b < a2, f


def test_assign_same_name_other_team_is_not_joined():
    L = pd.DataFrame(rows(("X", "Sam Jones"), 1990, "BOS", "NYK", [(10, 1, 20)] * 3))
    R_ = pd.DataFrame(rows((7, "Sam Jones"), 1990, "LAL", "NYK", [(10, 1, 20)] * 3))
    assert C.assign(L, R_, "op") == {}


def test_assign_nickname_by_games():
    L = pd.DataFrame(rows(("X", "Tiny Archibald"), 1975, "SAC", "NYK", [(34, 1, 20), (28, 2, 30), (31, 2, 30)]))
    R_ = pd.DataFrame(rows((7, "Nate Archibald"), 1975, "SAC", "NYK", [(28, 1, 1), (31, 1, 1), (34, 1, 1)]) +
                      rows((8, "Nate Williams"), 1975, "SAC", "NYK", [(8, 1, 1), (10, 1, 1), (12, 1, 1)]))
    assert C.assign(L, R_, "op")[(1975, "SAC", "X")][0] == 7


def test_pair_rows():
    base = ["sy", "F", "op", "po", "who"]
    L = pd.DataFrame(rows((7, "A"), 1996, "BOS", "NYK", [(10, 1, 20), (12, 5, 30), (0, 0, 1)]))
    R_ = pd.DataFrame(rows((7, "A"), 1996, "BOS", "NYK", [(12, 5, 30), (11, 1, 20), (0, 0, 1)]))
    m = dict(C.pair_rows(L, R_, base).itertuples(index=False))
    assert m == {0: 1, 1: 0, 2: 2}                      # 10 vs 11 points is a mismatch, not two orphans
    m = dict(C.pair_rows(L, R_.iloc[:1], base).itertuples(index=False))
    assert m == {1: 0}                                  # missing games stay unpaired


def test_pair_rows_ignores_old_estimates():
    base = ["sy", "F", "op", "po", "who"]
    # same points twice against one team; the estimated rebounds would cross them over
    L = pd.DataFrame(rows((7, "A"), 1964, "BOS", "NYK", [(6, 9, 20), (6, 3, 30)]))
    R_ = pd.DataFrame(rows((7, "A"), 1964, "BOS", "NYK", [(6, 3, 30), (6, 9, 20)]))
    assert dict(C.pair_rows(L, R_, base).itertuples(index=False)) == {0: 0, 1: 1}


def test_blank_box_score():
    X = pd.DataFrame(dict(gid=[1, 1, 2, 2], F=["A"] * 4, reb=[0, 0, 0, 7], stl=[0, 0, 0, 0], blk=[0, 0, 0, 1]))
    assert list(R.team_blank(X, ["gid", "F"], "reb")) == [True, True, False, False]
    assert list(R.team_blank(X, ["gid", "F"], "stl")) == [True, True, False, False]


def test_minutes_and_percent():
    assert R.same("min", np.array([38.0]), np.array([37.4]))[0]
    assert not R.same("pts", np.array([38.0]), np.array([37.0]))[0]
    assert C.pct(9999999, 10000000) == "99.99%"         # never rounded up to 100
    assert C.seconds("33:24") == 2004 and C.seconds("33") == 1980 and np.isnan(C.seconds(None))


def test_window():
    z = F.MADRID
    at = lambda *a: datetime.datetime(*a, tzinfo=z)
    assert not F.window_open(at(2026, 12, 23, 18, 29))
    assert F.window_open(at(2026, 12, 23, 18, 30))
    assert not F.window_open(at(2026, 12, 23, 23, 50))
    assert not F.window_open(at(2026, 12, 24, 0, 30)) and not F.window_open(at(2026, 12, 24, 7, 59))
    assert F.window_open(at(2026, 12, 24, 8, 0))
    assert 60.0 / F.MAX_PER_MIN >= 0.3                  # never above 200 a minute


def test_redirect_is_not_followed():
    import http.server
    import threading
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            ok = self.path.startswith("/ok")
            self.send_response(200 if ok else 302)
            if not ok:
                self.send_header("Location", "/stolen")
            self.end_headers()
            if ok:
                self.wfile.write(b'{"data": []}')

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old, F.API = F.API, f"http://127.0.0.1:{srv.server_port}"
    try:
        assert F.Client("k", 0, False).get("ok", {}) == {"data": []}
        try:
            F.Client("k", 0, False).get("x", {})
            raise AssertionError("should have stopped")
        except SystemExit:
            pass
    finally:
        F.API = old
        srv.shutdown()
    assert not any("stolen" in p for p in seen)


def test_state_resumes(tmp=None):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        F.RAW, F.STATE = d, os.path.join(d, "state.json")
        C.RAW = d

        class Api:
            def __init__(self, stop):
                self.stop, self.seen = stop, []

            def get(self, path, p):
                n = p.get("cursor", 0)
                if n == self.stop:
                    raise F.Paused("test")
                self.seen.append(n)
                return {"data": [{"id": n}], "meta": {"next_cursor": n + 1 if n < 4 else None}}
        one = Api(3)
        try:
            F.pull(one, F.State(), "stats-1", "stats", {}, lambda r: [r["id"]])
            raise AssertionError("should have paused")
        except F.Paused:
            pass
        two = Api(None)
        F.pull(two, F.State(), "stats-1", "stats", {}, lambda r: [r["id"]])
        assert one.seen == [0, 1, 2] and two.seen == [3, 4]
        assert C.read_jsonl("stats-1") == [[0], [1], [2], [3], [4]]
        F.pull(Api(0), F.State(), "stats-1", "stats", {}, lambda r: [r["id"]])     # done: no call


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} checks passed")
