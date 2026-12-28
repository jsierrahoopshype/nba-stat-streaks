"""Offline tests for bdl_season.py (no network, no key).   python -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_season as S  # noqa: E402


class StubRef:
    """Reference with fixed rows: {(date, team): [rows]} and {(date, home, vis): game id}."""
    def __init__(self, rows, games):
        self._r, self.games, self.note = rows, games, ""

    def rows(self):
        return self._r

    def game_id(self, date, home, vis):
        return self.games.get((date, home, vis))

    def history_names(self):
        return {}


def stat(pid, first, last, team, mins, **kw):
    r = {"pid": pid, "first": first, "last": last, "team": team, "min": mins}
    for k in S.STAT_KEYS:
        r[k] = kw.get(k, 0)
    return r


def ref(pid, name, team, pts=0, reb=0, ast=0):
    return {"PLAYER_ID": str(pid), "PLAYER_NAME": name, "TEAM_ABBREVIATION": team, "PTS": str(pts),
            "REB": str(reb), "AST": str(ast), "STL": "0", "BLK": "0", "FG3M": "0"}


class T(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual(S.minutes_seconds("33:24"), 2004)
        self.assertEqual(S.minutes_seconds("00:12"), 12)
        self.assertEqual(S.minutes_seconds("12"), 720)
        for z in (None, "", "0", "00", "00:00", "0:00"):
            self.assertEqual(S.minutes_seconds(z), 0)

    def test_played(self):
        self.assertFalse(S.played(stat(1, "a", "b", "BOS", "00:00")))
        self.assertFalse(S.played(stat(1, "a", "b", "BOS", None)))
        self.assertTrue(S.played(stat(1, "a", "b", "BOS", "00:07")))
        self.assertTrue(S.played(stat(1, "a", "b", "BOS", "00:00", reb=1)))

    def test_name_matching(self):
        cands = [ref(10, "Ace Bailey", "UTA", 12, 3, 1), ref(11, "Kyle Filipowski", "UTA", 4, 5, 2),
                 ref(12, "Yang Hansen", "POR")]
        m = lambda first, last, **kw: S.match_in_game(stat(9, first, last, "UTA", "20:00", **kw), cands, set())
        self.assertEqual(m("Kyle", "Filipowski")[0], 11)
        self.assertEqual(m("Airious", "Bailey", pts=12, reb=3, ast=1)[0], 10)     # nickname: last name + line
        self.assertEqual(m("Hansen", "Yang")[0], 12)                                # name order
        self.assertIsNone(m("Somebody", "Else"))

    def test_build_csv(self):
        g1 = {"id": 1, "date": "2026-12-10", "status": "Final", "post": False, "home": "BOS", "vis": "NYK"}
        cup = {"id": 2, "date": "2026-12-11", "status": "Final", "post": False, "home": "BOS", "vis": "SAS"}
        live = {"id": 3, "date": "2026-12-11", "status": "3rd Qtr", "post": False, "home": "LAL", "vis": "DEN"}
        cache = {"games": {"1": g1, "2": cup, "3": live}, "playin": [],
                 "stats": {"1": [stat(100, "Jaylen", "Brown", "BOS", "35:59", pts=30, fga=20),
                                 stat(101, "Bench", "Guy", "BOS", "00:00"),
                                 stat(102, "Mystery", "Man", "NYK", "10:00", pts=2),
                                 stat(103, "Josh", "Hart", "NYK", "00:20")],
                           "2": [stat(100, "Jaylen", "Brown", "BOS", "30:00", pts=40)],
                           "3": [stat(104, "Nikola", "Jokic", "DEN", "20:00", pts=20)]}}
        r = StubRef({("2026-12-10", "BOS"): [ref(1627759, "Jaylen Brown", "BOS", 30)],
                     ("2026-12-10", "NYK"): [ref(1628404, "Josh Hart", "NYK")]},
                    {("2026-12-10", "BOS", "NYK"): "0022600350"})
        pmap, gmap, notes = {}, {}, []
        rows, unmatched = S.build_csv(cache, 2026, r, pmap, gmap, notes)
        self.assertEqual([(x["PLAYER_ID"], x["MIN"]) for x in rows], [(1627759, 35), (1628404, 0)])
        self.assertTrue(all(x["GAME_ID"] == "0022600350" for x in rows))         # NBA game id
        self.assertEqual(rows[0]["MATCHUP"], "BOS vs. NYK")
        self.assertEqual(rows[1]["MATCHUP"], "NYK @ BOS")
        self.assertEqual(rows[0]["FGA"], 20)
        self.assertEqual([u["bdl_name"] for u in unmatched], ["Mystery Man"])     # listed, left out
        self.assertTrue(any("NBA Cup Championship" in n for n in notes))
        self.assertEqual(pmap["100"]["nba_id"], 1627759)

    def test_sub_minute_appearance(self):
        g = {"id": 5, "date": "2026-11-29", "status": "Final", "post": False, "home": "POR", "vis": "NOP"}
        cache = {"games": {"5": g}, "playin": [], "stats": {"5": [
            stat(300, "DeAndre", "Jordan", "NOP", "0:00"),          # NBA.com: played a few seconds
            stat(301, "Bench", "Guy", "NOP", "0:00"),               # real DNP
            stat(302, "Jordan", "Poole", "NOP", "24:00", pts=23)]}}
        r = StubRef({("2026-11-29", "NOP"): [ref(201599, "DeAndre Jordan", "NOP"),
                                             ref(1629673, "Jordan Poole", "NOP", 23)]},
                    {("2026-11-29", "POR", "NOP"): "0022600309"})
        submin, notes = {}, []
        rows, unmatched = S.build_csv(cache, 2026, r, {}, {}, notes, submin)
        self.assertEqual(sorted((x["PLAYER_ID"], x["MIN"]) for x in rows), [(201599, 0), (1629673, 24)])
        self.assertEqual(list(submin), ["5:300"])
        self.assertEqual(unmatched, [])
        # reference gone the next night: the confirmed appearance stays
        rows2, _ = S.build_csv(cache, 2026, StubRef({}, {}), {"300": {"nba_id": 201599, "name": "DeAndre Jordan"},
                               "302": {"nba_id": 1629673, "name": "Jordan Poole"}}, {}, [], submin)
        self.assertEqual(len(rows2), 2)

    def test_placeholder_game_id(self):
        g = {"id": 7, "date": "2026-12-12", "status": "Final", "post": False, "home": "BOS", "vis": "NYK"}
        cache = {"games": {"7": g}, "playin": [], "stats": {"7": [stat(100, "Jaylen", "Brown", "BOS", "30:00")]}}
        pmap = {"100": {"nba_id": 1627759, "name": "Jaylen Brown"}}
        rows, _ = S.build_csv(cache, 2026, StubRef({}, {}), pmap, {}, [])
        self.assertEqual(rows[0]["GAME_ID"], "9900000007")

    def test_conflict(self):
        g = {"id": 1, "date": "2026-12-10", "status": "Final", "post": False, "home": "BOS", "vis": "NYK"}
        cache = {"games": {"1": g}, "playin": [], "stats": {"1": [stat(200, "Jaylen", "Brown", "BOS", "30:00")]}}
        pmap = {"100": {"nba_id": 1627759, "name": "Jaylen Brown"}}
        r = StubRef({("2026-12-10", "BOS"): [ref(1627759, "Jaylen Brown", "BOS")]}, {})
        rows, unmatched = S.build_csv(cache, 2026, r, pmap, {}, [])
        self.assertEqual(rows, [])
        self.assertIn("already belongs", unmatched[0]["reason"])


class Redirect(unittest.TestCase):
    def test_key_is_not_sent_to_a_redirect_target(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        seen = []

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, self.headers.get("Authorization")))
                self.send_response(302 if self.path.startswith("/v1/") else 200)
                self.send_header("Location", "/elsewhere")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        api, S.API = S.API, f"http://127.0.0.1:{srv.server_port}/v1"
        try:
            with self.assertRaises(SystemExit) as e:
                S.BDL("not-a-real-key").get("games", {})
        finally:
            S.API = api
            srv.shutdown()
        self.assertEqual([p.split("?")[0] for p, _ in seen], ["/v1/games"])
        self.assertNotIn("not-a-real-key", str(e.exception))


if __name__ == "__main__":
    unittest.main()
