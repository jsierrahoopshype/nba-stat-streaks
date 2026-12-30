"""The past-shots comparison on invented shots: a perfect copy scores 100%, planted errors count."""
import collections
import contextlib
import io
import os
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_shots_past as P  # noqa: E402

INV = {v: k for k, v in P.TEAM.items()}


def season(games=6, shots=60):
    rows = []
    for g in range(games):
        for i in range(shots):
            t = 1610612737 + i % 2
            rows.append({"GAME_ID": 29600001 + g, "GAME_EVENT_ID": i, "PLAYER_ID": 10 + i % 8, "PLAYER_NAME": "P%d Jr." % (i % 8),
                         "TEAM_ID": t, "PERIOD": 1 + i * 4 // shots, "MINUTES_REMAINING": 11 - i % 12, "SECONDS_REMAINING": i % 60,
                         "ACTION_TYPE": "Jump Shot", "SHOT_TYPE": "2PT Field Goal", "SHOT_ZONE_BASIC": "Mid-Range",
                         "SHOT_ZONE_AREA": "Center(C)", "SHOT_ZONE_RANGE": "8-16 ft.", "SHOT_DISTANCE": 10, "LOC_X": i, "LOC_Y": 100,
                         "SHOT_MADE_FLAG": i % 2, "GAME_DATE": 19961101 + g, "HTM": "A", "VTM": "B", "_season": 1996, "_season_type": "rg"})
    return pd.DataFrame(rows)


def as_bdl(df):
    games, c = [], {}
    for n, (gid, g) in enumerate(df.groupby("GAME_ID")):
        d = str(g.GAME_DATE.iloc[0])
        games.append({"id": n + 1, "date": "-".join((d[:4], d[4:6], d[6:])), "post": False, "h": 1, "v": 2, "status": "Final"})
        c[str(n + 1)] = [[i, r.PERIOD, "%d:%02d" % (r.MINUTES_REMAINING, r.SECONDS_REMAINING), r.PLAYER_ID + 500, INV[r.TEAM_ID],
                          bool(r.SHOT_MADE_FLAG), 2, r.LOC_X / 10 + 25, r.LOC_Y / 10, r.ACTION_TYPE, r.SHOT_ZONE_BASIC,
                          r.SHOT_ZONE_AREA, r.SHOT_ZONE_RANGE, 10] for i, r in enumerate(g.itertuples())]
    return games, c


class T(unittest.TestCase):
    def run_it(self, df, games, c):
        ours = P.our_games(df)
        P.OUT = tempfile.mkdtemp()
        with contextlib.redirect_stdout(io.StringIO()):
            return P.compare(1996, df, ours, games, P.match_games(ours, games), c)

    def test_perfect(self):
        df = season()
        r = self.run_it(df, *as_bdl(df))
        self.assertEqual((r["identical_pct"], r["passes"], r["missing"], r["split_votes"]), (100.0, True, [], {}))

    def test_planted(self):
        df = season()
        games, c = as_bdl(df)
        c["1"][0][7] += 3                       # spot 3 feet off
        c["1"][1][9] = "Layup"                  # shot type
        c["1"][2][10] = "Backcourt"             # zone
        c["1"][3][5] = not c["1"][3][5]         # result
        c["1"][4][3] = c["1"][5][3]             # shooter
        c["1"][6][2] = "5:00"                   # clock
        del c["1"][7]                           # missing shot
        c["2"].append(list(c["2"][0][:2]) + ["3:33"] + c["2"][0][3:])   # extra shot
        r = self.run_it(df, games, c)
        n = r["counts"]
        self.assertEqual(n["union"] - n["identical"], 8)
        self.assertFalse(r["passes"])

    def test_two_postponed_games_told_apart_by_their_shots(self):
        df = season()
        df["LOC_X"] += (df["GAME_ID"] % 10) * 7
        games, c = as_bdl(df)
        games[0]["date"], games[1]["date"] = "1997-02-20", "1997-02-10"   # in date order they are crossed
        r = self.run_it(df, games, c)
        self.assertEqual(sorted(r["told_apart_by_shots"]), ["0029600001", "0029600002"])
        self.assertEqual((r["identical_pct"], r["missing"]), (100.0, []))

    def test_missing_game(self):
        df = season()
        games, c = as_bdl(df)
        r = self.run_it(df, games[1:], c)
        self.assertEqual(r["missing"], ["0029600001"])
        c["3"] = []
        self.assertEqual(self.run_it(df, games, c)["no_shots"], ["0029600003"])

    def test_a_day_off_only_when_alone(self):
        ours = [{"id": "x", "post": False, "date": "1996-11-02", "teams": frozenset((1610612737, 1610612738))}]
        b = lambda i, d: {"id": i, "date": d, "h": 1, "v": 2, "post": False, "status": "Final"}
        self.assertEqual(P.match_games(ours, [b(1, "1996-11-01")])["x"]["id"], 1)
        self.assertEqual(P.match_games(ours, [b(1, "1996-11-01"), b(2, "1996-11-03")]), {})

    def test_postponed(self):
        ours = [{"id": "x", "post": False, "date": "1996-12-20", "teams": frozenset((1610612737, 1610612738))}]
        b = {"id": 7, "date": "1996-11-02", "h": 1, "v": 2, "post": False, "status": "Final"}
        self.assertEqual(P.match_games(ours, [b])["x"]["id"], 7)
        self.assertEqual(P.match_games(ours, [dict(b, status="Postponed")]), {})


if __name__ == "__main__":
    unittest.main()
