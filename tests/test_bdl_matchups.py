"""Offline tests for bdl_matchups.py (no network, no key).   python -m unittest discover tests"""
import copy
import csv
import datetime
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_matchups as M  # noqa: E402


def game(i, date, home="BOS", vis="NYK", status="Final", post=False):
    return {"id": i, "date": date, "status": status, "post": post, "home": home, "vis": vis,
            "home_id": 1, "vis_id": 2, "home_score": 100, "vis_score": 90}


def rows(n=70, poss=5.1, first=1):
    """n rows between BDL players first.. and 100.., 1 point each."""
    return [[first + i % 10, 100 + i // 10, poss, 1, 0, 0, 0, 0, 1, 2, 0, 0] for i in range(n)]


PMAP = {str(k): {"nba_id": 1000 + k, "name": "P%d" % k} for k in list(range(1, 11)) + list(range(100, 110))}
GMAP = {"1": {"nba_id": "0022600001"}, "2": {"nba_id": "0022600002"}}


def cache():
    return {"playin": ["7"], "players": {"1": ["USA", "G"]},
            "games": {"1": game(1, "2026-12-21"), "2": game(2, "2026-12-22"),
                      "3": game(3, "2026-12-11", "BOS", "SAS"),               # Cup Championship
                      "4": game(4, "2026-12-23"), "5": game(5, "2026-12-23"), "6": game(6, "2026-12-24"),
                      "7": game(7, "2027-04-14", post=True), "8": game(8, "2027-04-20", post=True),
                      "9": game(9, "2027-04-21", status="7:00 pm ET")},
            "rows": {"1": rows(), "2": rows(), "3": rows(), "5": rows(10), "6": rows(first=2), "8": rows(poss=6.0)}}


class Export(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)

    def run_export(self, c=None):
        m = M.export(c or cache(), 2026, PMAP, GMAP, self.d.name)
        out = {}
        for n in ("until", "after", "po"):
            with open(os.path.join(self.d.name, "2026-27", n + ".csv"), newline="") as f:
                out[n] = {(r["off"], r["def"]): r for r in csv.DictReader(f)}
        return m, out

    def test_every_finished_game_is_listed_once(self):
        m, out = self.run_export()
        self.assertEqual({g["id"]: g["part"] for g in m["games"]}, {"1": "until", "2": "after", "8": "po"})
        self.assertEqual({w["id"]: w["why"].split(" ")[0] for w in m["waiting"]}, {"4": "no", "5": "incomplete", "6": "1"})
        self.assertEqual({w["id"]: w["why"] for w in m["left_out"]}, {"3": "NBA Cup Championship", "7": "play-in"})
        self.assertEqual(m["through"], "2027-04-20")
        self.assertEqual(out["until"][("1001", "1100")]["poss"], "5.1")
        self.assertEqual(out["po"][("1001", "1100")]["poss"], "6")

    def test_totals_and_checksums(self):
        c = cache()
        c["games"]["10"], c["rows"]["10"] = game(10, "2026-12-26"), rows(poss=5.2)
        m, out = self.run_export(c)
        r = out["after"][("1001", "1100")]
        self.assertEqual((r["games"], r["poss"], r["pts"], r["fga"]), ("2", "10.3", "2", "0"))
        for name, meta in m["files"].items():
            with open(os.path.join(self.d.name, "2026-27", name), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), meta["sha256"])

    def test_second_run_changes_nothing(self):
        def read():
            d = os.path.join(self.d.name, "2026-27")
            return {n: open(os.path.join(d, n), "rb").read() for n in sorted(os.listdir(d))}
        self.run_export()
        a = read()
        self.run_export(json.loads(json.dumps(cache())))
        self.assertEqual(a, read())

    def test_nothing_before_the_first_game(self):
        self.assertIsNone(M.export({"games": {"1": game(1, "2027-10-20", status="x")}, "rows": {}, "playin": [],
                                    "players": {}}, 2027, PMAP, GMAP, self.d.name))
        self.assertEqual(os.listdir(self.d.name), [])


class FakeApi:
    def __init__(self, games, rows_by_game):
        self.games, self.by, self.asked, self.calls = games, rows_by_game, [], 0

    def pages(self, path, params):
        if path == "v1/games":
            return [{"id": g["id"], "date": g["date"], "status": g["status"], "postseason": g["post"], "season": 2026,
                     "home_team": {"id": 1, "abbreviation": g["home"]}, "visitor_team": {"id": 2, "abbreviation": g["vis"]}}
                    for g in self.games.values()]
        if path == "v1/stats":
            return [{"game": {"id": 7}}]
        if path == "v1/players":
            return [{"id": i, "country": "USA", "position": "G"} for i in params["player_ids[]"]]
        self.asked += params["game_ids[]"]
        return [{"game_id": int(g), "player_id": r[0], "opponent_player_id": r[1],
                 "stats": dict(zip([f for _, f in M.FIELDS], r[2:]))} for g in params["game_ids[]"] for r in self.by.get(g, [])]


class Update(unittest.TestCase):
    def test_what_is_asked_for(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            api = FakeApi(c["games"], c["rows"])
            M.update(api, 2026, False, datetime.date(2026, 12, 29))
            self.assertEqual(sorted(api.asked), ["1", "2", "4", "5", "6", "8"])      # no cache: everything that counts
            api = FakeApi(c["games"], {k: v for k, v in c["rows"].items() if k != "6"})
            got = M.update(api, 2026, False, datetime.date(2026, 12, 30))
            self.assertEqual(sorted(api.asked), ["4", "5", "6", "8"])                # last 7 days + still missing
            self.assertEqual(len(got["rows"]["6"]), 70)                              # empty now: keeps the good rows
            api = FakeApi(c["games"], c["rows"])
            M.update(api, 2026, True, datetime.date(2026, 12, 30))
            self.assertIn("1", api.asked)

    def test_a_cut_off_answer_never_replaces_good_rows(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            day = datetime.date(2026, 12, 24)
            M.update(FakeApi(c["games"], c["rows"]), 2026, False, day)
            new = {"1": [], "2": rows(62), "6": rows(10)}
            got = M.update(FakeApi(c["games"], new), 2026, True, day)
            self.assertEqual([len(got["rows"][k]) for k in "126"], [70, 70, 70])
            self.assertEqual(len(got["rows"]["5"]), 10)

    def test_a_real_smaller_correction_gets_in_after_three_days(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as out, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            M.update(FakeApi(c["games"], c["rows"]), 2026, False, datetime.date(2026, 12, 24))
            size = []
            for day in (25, 26, 27, 28):
                got = M.update(FakeApi(c["games"], {"1": [], "2": rows(62)}), 2026, True, datetime.date(2026, 12, day))
                size.append(len(got["rows"]["2"]))
                if day == 26:
                    m = M.export(got, 2026, PMAP, GMAP, out)
                    self.assertEqual([(h["id"], h["newest_answer_rows"]) for h in m["held"] if h["id"] in "12"], [("1", 0), ("2", 62)])
            self.assertEqual(size, [70, 70, 70, 62])
            self.assertEqual(len(got["rows"]["1"]), 70)         # an empty answer never gets in
            self.assertNotIn("2", got["held"])

    def test_play_in_games_are_looked_up_from_april(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            games = {k: g for k, g in c["games"].items() if not g["post"]}
            self.assertEqual(M.update(FakeApi(games, c["rows"]), 2026, False, datetime.date(2027, 3, 31))["playin"], [])
            self.assertEqual(M.update(FakeApi(games, c["rows"]), 2026, False, datetime.date(2027, 4, 14))["playin"], ["7"])

    def test_an_incomplete_game_is_asked_for_again(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            M.update(FakeApi(c["games"], c["rows"]), 2026, False, datetime.date(2026, 12, 24))
            api = FakeApi(c["games"], c["rows"])
            M.update(api, 2026, False, datetime.date(2027, 3, 1))
            self.assertEqual(sorted(api.asked), ["4", "5", "8"])

    def test_a_correction_replaces_the_old_rows(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(M, "CACHE_DIR", d):
            c = cache()
            M.update(FakeApi(c["games"], c["rows"]), 2026, False, datetime.date(2026, 12, 23))
            new = copy.deepcopy(c["rows"])
            new["2"] = rows(65)
            got = M.update(FakeApi(c["games"], new), 2026, False, datetime.date(2026, 12, 23))
            self.assertEqual(len(got["rows"]["2"]), 65)


class Key(unittest.TestCase):
    def test_redirect_is_refused(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        seen = []

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                self.send_response(302 if len(seen) == 1 else 200)
                self.send_header("Location", "/elsewhere")
                self.end_headers()

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        with mock.patch.object(M, "HOST", "http://127.0.0.1:%d" % srv.server_port):
            with self.assertRaises(SystemExit) as e:
                M.Client("not-a-real-key").get("nba/v1/matchups", {})
        self.assertEqual(len(seen), 1)
        self.assertNotIn("not-a-real-key", str(e.exception))


if __name__ == "__main__":
    unittest.main()
