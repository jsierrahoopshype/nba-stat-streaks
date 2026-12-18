"""Offline tests for scripts/export_nba_boxscores.py (no network, no key).
python -m unittest discover tests"""
import os
import sys
import json
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bdl_season as S  # noqa: E402
import export_nba_boxscores as E  # noqa: E402

# Key order of aderoa/nba-boxscores rows (update_boxscores.py rows_from_player_rows /
# games_from_team_rows). Must stay exactly this.
ROW_KEYS = ["gameId", "date", "sy", "team", "opp", "homeGame", "personId", "name", "min", "fgm", "fga",
            "tpm", "tpa", "ftm", "fta", "oreb", "dreb", "reb", "ast", "stl", "blk", "tov", "pf", "pts", "pm"]
GAME_KEYS = ["gameId", "date", "sy", "home", "away", "homeScore", "awayScore"]


def stat(pid, team, mins, **kw):
    r = {"pid": pid, "first": "F", "last": "L", "team": team, "min": mins}
    for k in S.STAT_KEYS + S.EXTRA_KEYS:
        r[k] = kw.get(k, 0)
    return r


class T(unittest.TestCase):
    def setUp(self):
        g1 = {"id": 1, "date": "2026-12-10", "status": "Final", "post": False, "home": "BOS", "vis": "NYK",
              "home_score": 30, "vis_score": None}
        cup = {"id": 2, "date": "2026-12-11", "status": "Final", "post": False, "home": "BOS", "vis": "SAS"}
        nogid = {"id": 3, "date": "2026-12-12", "status": "Final", "post": False, "home": "LAL", "vis": "DEN"}
        po = {"id": 4, "date": "2027-04-20", "status": "Final", "post": True, "home": "LAL", "vis": "DEN"}
        self.cache = {"games": {"1": g1, "2": cup, "3": nogid, "4": po}, "playin": [], "stats": {
            "1": [stat(100, "BOS", "35:31", pts=30, fgm=11, fga=20, fg3m=3, fg3a=8, ftm=5, fta=6,
                       oreb=1, dreb=6, reb=7, turnover=2, plus_minus=-4),
                  stat(101, "BOS", "00:00"),                 # did not play
                  stat(103, "NYK", "00:00"),                 # NBA.com: played a few seconds
                  stat(104, "NYK", "20:10", pts=9),
                  stat(105, "NYK", "10:00", pts=2)],         # no NBA.com id
            "2": [stat(100, "BOS", "30:00", pts=40)],
            "3": [stat(100, "LAL", "30:00", pts=40)],
            "4": [stat(100, "LAL", "30:00", pts=40)]}}
        self.pmap = {"100": {"nba_id": 1627759, "name": "Jaylen Brown"},
                     "103": {"nba_id": 1628404, "name": "Josh Hart"},
                     "104": {"nba_id": 1626171, "name": "Bobby Portis Jr."}}
        self.gmap = {"1": {"nba_id": "0022600350"}, "2": {"nba_id": "0062600001"}, "4": {"nba_id": "0042600101"}}
        self.submin = {"1:103": {"nba_id": 1628404}}
        self.names = {"1626171": "Bobby Portis"}

    def run_export(self):
        return E.export_season(self.cache, 2026, self.pmap, self.gmap, self.submin, self.names)

    def test_rows_in_nba_boxscores_format(self):
        games, rows, rep = self.run_export()
        self.assertEqual([list(r) for r in rows], [ROW_KEYS] * 3)
        self.assertEqual([list(g) for g in games], [GAME_KEYS])
        b = rows[0]
        self.assertEqual((b["gameId"], b["date"], b["sy"], b["team"], b["opp"], b["homeGame"]),
                         ("0022600350", "2026-12-10", 2027, "BOS", "NYK", 1))
        self.assertEqual((b["personId"], b["name"], b["min"]), (1627759, "Jaylen Brown", 36))  # 35:31 rounds up
        self.assertEqual((b["fgm"], b["fga"], b["tpm"], b["tpa"], b["ftm"], b["fta"], b["tov"], b["pm"]),
                         (11, 20, 3, 8, 5, 6, 2, -4))
        nyk = [r for r in rows if r["team"] == "NYK"]
        self.assertEqual([(r["personId"], r["min"], r["homeGame"], r["opp"]) for r in nyk],
                         [(1626171, 20, 0, "BOS"), (1628404, 0, 0, "BOS")])

    def test_names_follow_nba_boxscores_spelling(self):
        _, rows, _ = self.run_export()
        self.assertIn("Bobby Portis", {r["name"] for r in rows})
        self.assertNotIn("Bobby Portis Jr.", {r["name"] for r in rows})

    def test_left_out(self):
        games, rows, rep = self.run_export()
        self.assertEqual([g["gameId"] for g in games], ["0022600350"])   # no Cup final, no playoffs
        self.assertEqual(rep["no_nba_game_id"], 1)
        self.assertEqual(rep["postseason_games_left_out"], 1)
        self.assertEqual(rep["players_without_nba_id"], 1)
        self.assertEqual(rep["dnp_lines_left_out"], 1)
        self.assertNotIn(101, {r["personId"] for r in rows})

    def test_scores(self):
        games, _, _ = self.run_export()
        self.assertEqual((games[0]["homeScore"], games[0]["awayScore"]), (30, 11))  # missing -> sum of lines

    def test_plus_minus_absent_is_null(self):
        for r in self.cache["stats"]["1"]:
            r.pop("plus_minus")
        _, rows, _ = self.run_export()
        self.assertTrue(all(r["pm"] is None for r in rows))

    def test_ndjson_compact(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x", "boxscores.ndjson")
            E.write_ndjson(p, [{"a": 1, "n": "Nikola Jokić"}])
            with open(p, encoding="utf-8") as f:
                self.assertEqual(f.read(), '{"a":1,"n":"Nikola Jokić"}\n')

    def test_csv_unchanged_by_extra_fields(self):
        # The Stat Streaks season CSV must not see the export-only fields.
        self.assertFalse(set(S.EXTRA_KEYS) & set(S.STAT_KEYS))
        self.assertFalse({"FGM", "FG3A", "FTM", "PLUS_MINUS"} & set(S.OUT_COLS))

    def test_streaks_csv_identical_with_or_without_new_fields(self):
        import copy
        import tempfile

        class Ref:
            note = ""
            games = {}
            def rows(self): return {}
            def game_id(self, *a): return None
            def history_names(self): return {}
        with_extra = copy.deepcopy(self.cache)
        without = copy.deepcopy(self.cache)
        for lines in without["stats"].values():
            for r in lines:
                for k in S.EXTRA_KEYS:
                    r.pop(k, None)
        for g in without["games"].values():
            g.pop("home_score", None)
            g.pop("vis_score", None)
        out = []
        for c in (with_extra, without):
            rows, _ = S.build_csv(c, 2026, Ref(), copy.deepcopy(self.pmap), copy.deepcopy(self.gmap), [],
                                  copy.deepcopy(self.submin))
            with tempfile.TemporaryDirectory() as d:
                S.write_csv(rows, os.path.join(d, "x.csv"))
                with open(os.path.join(d, "x.csv"), encoding="utf-8") as f:
                    out.append(f.read())
        self.assertEqual(out[0], out[1])
        self.assertGreater(out[0].count("\n"), 3)

    def test_old_cache_is_pulled_in_full_once(self):
        import datetime
        calls = []

        class Api:
            def pages(self, path, params, label):
                calls.append((path, "dates[]" in params))
                return []
        old = {"season": 2026, "games": {}, "stats": {}, "playin": [], "pulled_through": "2026-12-15"}
        real = S.load_cache
        try:
            S.load_cache = lambda season: json.loads(json.dumps(old))
            notes = []
            c = S.update_cache(Api(), 2026, False, datetime.date(2026, 12, 16), notes)
            self.assertEqual(c["fields"], S.CACHE_FIELDS)
            self.assertFalse(any(by_date for _, by_date in calls))            # whole season, not a window
            self.assertTrue(any("full season pull (once)" in n for n in notes))
            calls.clear()
            S.load_cache = lambda season: json.loads(json.dumps(c))
            S.update_cache(Api(), 2026, False, datetime.date(2026, 12, 17), [])
            self.assertTrue(all(by_date for _, by_date in calls))             # then back to the nightly window
            # marked cache, but older code re-pulled a night into it: rows lack the fields
            calls.clear()
            mixed = json.loads(json.dumps(c))
            mixed["games"]["9"] = {"id": 9, "date": "2026-12-14", "home_score": 100, "vis_score": 90}
            mixed["stats"]["9"] = [{"pid": 1, "min": "10:00", "pts": 2}]
            S.load_cache = lambda season: json.loads(json.dumps(mixed))
            S.update_cache(Api(), 2026, False, datetime.date(2026, 12, 17), [])
            self.assertFalse(any(by_date for _, by_date in calls))            # whole season again
        finally:
            S.load_cache = real


if __name__ == "__main__":
    unittest.main()
