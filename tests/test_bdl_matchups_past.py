"""Offline tests for bdl_matchups_past.py (no network, no key)."""
import contextlib
import gzip
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_matchups as M  # noqa: E402
import bdl_matchups_past as P  # noqa: E402


def game(date, home="BOS", vis="NYK", post=False, status="Final"):
    return {"date": date, "status": status, "post": post, "home": home, "vis": vis}


def rows(poss=5.1):
    return [[1 + i % 10, 100 + i // 10, poss, 1 + i % 10, 0, 0, 0, 0, 1, 2, 0, 0] for i in range(70)]


BDL_IDS = sorted({x for r in rows() for x in r[:2]})
NAMES = {str(k): "Player %s Jr." % chr(96 + i) for i, k in enumerate(BDL_IDS, 1)}


class Past(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for a, v in ((mock.patch.object(P, "OUT", os.path.join(self.tmp, "out")), 0), (mock.patch.dict(P.RS_GAMES, {2018: 2}), 0)):
            a.start()
            self.addCleanup(a.stop)
        self.c = {"games": {"1": game("2018-10-16"), "2": game("2018-10-17"), "3": game("2019-04-20", post=True),
                            "4": game("2019-04-12"), "5": game("2018-10-18", status="Postponed")},
                  "playin": ["4"], "names": dict(NAMES), "rows": {g: rows() for g in "123"}}

    def nba(self, games=(2, 1), change=None, names=None):
        """NBA.com's side: the same numbers under ids 1000 + the other."""
        for phase, n in zip(("RS", "PO"), games):
            tot = {(o + 1000, d + 1000): [v * n for v in [1] + r] for o, d, *r in rows()}
            if change and phase == "RS":
                change(tot)
            with gzip.open(os.path.join(self.tmp, "2018-19-%s.csv.gz" % phase), "wt") as f:
                f.write(M.as_csv(tot))
        with open(os.path.join(self.tmp, "players.json"), "w") as f:
            json.dump(names or {str(int(k) + 1000): [v.replace(" Jr.", "")] for k, v in NAMES.items()}, f)

    def run_it(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.run(2018, self.c, self.tmp, {})

    def test_the_same_season_is_fit(self):
        self.nba()
        r = self.run_it()
        self.assertTrue(r["fit"])
        self.assertEqual((r["rs_games"], r["po_games"], len(r["left_out"])), (2, 1, 2))     # play-in and postponed
        self.assertEqual([r["phases"][p]["pct"] for p in ("RS", "PO")], [100.0, 100.0])

    def test_one_different_number_is_seen(self):
        def change(t):
            t[(1001, 1100)][2] += 1
        self.nba(change=change)
        r = self.run_it()
        self.assertFalse(r["fit"])                       # 1 of 70 pairs
        self.assertEqual(r["phases"]["RS"]["fields"], {"pts": 1})

    def test_possession_rounding_is_listed_but_not_identical(self):
        def change(t):
            t[(1001, 1100)][1] += 0.1
        self.nba(change=change)
        rs = self.run_it()["phases"]["RS"]
        self.assertEqual((rs["identical"], rs["only_poss_rounding"], rs["different"]), (69, 1, []))

    def test_a_missing_game_or_player_stops_it(self):
        self.nba()
        self.c["rows"]["2"] = rows()[:10]
        self.assertEqual(self.run_it()["games_missing"], ["2018-10-17 NYK @ BOS (10 rows)"])
        self.c["rows"]["2"] = rows()
        self.c["names"]["100"] = "Somebody Else"         # a defender has no numbers of his own to match by
        r = self.run_it()
        self.assertFalse(r["fit"])
        self.assertEqual(len(r["unmatched"]), 2)

    def test_a_game_neither_has_does_not_stop_it(self):
        self.nba(games=(1, 1))
        del self.c["rows"]["2"]
        r = self.run_it()
        self.assertTrue(r["fit"])
        self.assertEqual((r["games_missing"], r["games_nowhere"]), ([], ["2018-10-17 NYK @ BOS"]))
        self.c["names"]["100"] = "Somebody Else"         # everything else still does
        self.assertFalse(self.run_it()["fit"])

    def test_two_players_with_one_name_are_told_apart_by_their_numbers(self):
        self.c["names"]["1"] = self.c["names"]["2"] = "Same Name"
        names = {str(int(k) + 1000): [v] for k, v in NAMES.items()}
        names["1001"] = names["1002"] = ["Same Name"]
        self.nba(names=names)
        r = self.run_it()
        self.assertTrue(r["fit"], r["unmatched"])
        self.assertEqual(r["players"]["numbers"], 2)

    def test_a_correction_after_the_review_is_reported(self):
        self.nba()
        sums = self.run_it()["sha256"]
        reviewed, cache = os.path.join(self.tmp, "reviewed.json"), os.path.join(self.tmp, "2018-19.json")
        with open(reviewed, "w") as f:
            json.dump({"2018-19": sums}, f)

        def check():
            with open(cache, "w") as f:
                json.dump(self.c, f)
            out = io.StringIO()
            with mock.patch.object(P, "REVIEWED", reviewed), mock.patch.object(P, "CACHE", self.tmp), \
                    mock.patch.object(P.S, "PLAYER_MAP", os.path.join(self.tmp, "none.json")), contextlib.redirect_stdout(out):
                return P.main(["2018", "--nba", self.tmp, "--offline", "--check"]), out.getvalue()
        self.assertEqual(check()[0], 0)
        self.c["rows"]["1"][0][3] += 1
        rc, out = check()
        self.assertEqual(rc, 3)
        self.assertIn("pts", out)

    def test_the_cup_final_does_not_count(self):
        c = {"games": {"9": game("2023-12-09", home="LAL", vis="IND"), "8": game("2023-12-09")}, "playin": []}
        self.assertEqual(P.counted(c, 2023)[0], ["8"])


if __name__ == "__main__":
    unittest.main()
