"""Offline tests for scripts/matchups_past_issue.py and the redirect guard of bdl_shadow_fetch.py."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bdl_shadow_fetch as F  # noqa: E402
import matchups_past_issue as I  # noqa: E402

OLD, NEW, NEWER = ({"RS": c * 64, "PO": "f" * 64} for c in "abc")
ROW = [[1, 2], [3.0, 20.5, 10.0, 4, 9, 1, 2, 1, 1, 0, 0], [3.0, 20.5, 12.0, 5, 9, 1, 2, 1, 1, 0, 0]]


def report(sums, rows=(ROW,)):
    return {"season": "2018-19", "sha256": sums, "names": {"1": "Al One", "2": "Bo Two"}, "games_missing": [], "unmatched": [],
            "phases": {"RS": {"different": list(rows)}, "PO": {"different": []}}}


def issue(sums, n=7, login="github-actions[bot]"):
    return {"number": n, "title": "x", "body": I.body_for(report(sums)), "user": {"login": login}}


class Issue(unittest.TestCase):
    def todo(self, reports, issues, ok=OLD):
        return I.plan(reports, issues, {"2018-19": ok})

    def test_a_change_opens_one_in_plain_words(self):
        (action, n, title, body), = self.todo([report(NEW)], [])
        self.assertEqual((action, n), ("open", None))
        self.assertTrue(title.startswith("DOWN: "))
        self.assertTrue(body.startswith("@jsierrahoopshype "))
        self.assertIn("- Al One guarded by Bo Two: 10 points (site: 12), 4 shots made (site: 5)\n", body)
        self.assertIn("**1 pair in the regular season** no longer matches the site:", body)
        self.assertIn("Nothing changed on the site", body)

    def test_one_is_singular(self):
        self.assertEqual([I.one(w) for w in ("games", "possessions", "shots made", "free throws made", "assists")],
                         ["game", "possession", "shot made", "free throw made", "assist"])

    def test_a_long_list_is_cut(self):
        body = I.body_for(report(NEW, [ROW] * 1200))
        self.assertIn("**1,200 pairs in the regular season** no longer match the site. The 10 biggest", body)
        self.assertEqual(body.count("guarded by"), 10)

    def test_no_change_opens_nothing(self):
        self.assertEqual(self.todo([report(OLD, [])], []), [])

    def test_the_same_change_is_not_told_twice(self):
        self.assertEqual(self.todo([report(NEW)], [issue(NEW)]), [])
        self.assertEqual(self.todo([], [issue(NEW)]), [])             # another season's week

    def test_a_second_change_is(self):
        self.assertEqual([x[:2] for x in self.todo([report(NEWER)], [issue(NEW)])], [("update", 7)])

    def test_it_closes_once_reviewed(self):
        self.assertEqual([x[:2] for x in self.todo([], [issue(NEW)], ok=NEW)], [("close", 7)])
        self.assertEqual([x[:2] for x in self.todo([report(NEW)], [issue(NEW)], ok=NEW)], [("close", 7)])
        self.assertEqual([x[:2] for x in self.todo([report(OLD, [])], [issue(NEW)])], [("close", 7)])      # changed back

    def test_nobody_elses_issue_is_touched(self):
        self.assertEqual(self.todo([], [issue(NEW, login="someone"), {"number": 1, "body": None, "user": {"login": "x"}}], ok=NEW), [])

    def test_the_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "past-2018", "2018-19"))
            with open(os.path.join(tmp, "past-2018", "2018-19", "report.json"), "w") as f:
                json.dump(report(NEW), f)
            calls = []

            def gh(*a, payload=None):
                calls.append((a, payload))
                return [] if "state=open" in a[0] else {"number": 9}
            with mock.patch.object(I, "gh", gh), contextlib.redirect_stdout(io.StringIO()):
                I.main([tmp])
        self.assertEqual([c[0][-1] for c in calls][1:], ["repos/jsierrahoopshype/nba-stat-streaks/issues"])
        self.assertTrue(calls[1][1]["title"].startswith("DOWN: "))

    def test_the_marker_reads_back(self):
        self.assertEqual(re.search(I.MARK, I.body_for(report(NEW))).groups(), ("2018-19", NEW["RS"], NEW["PO"]))


class Redirect(unittest.TestCase):
    def test_the_key_is_not_sent_to_a_redirect_target(self):
        seen = []

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                self.send_response(302 if self.path.startswith("/v1/") else 200)
                self.send_header("Location", "/elsewhere")
                self.end_headers()

            def log_message(self, *a):
                pass
        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with mock.patch.object(F, "API", f"http://127.0.0.1:{srv.server_port}/v1/stats"), mock.patch.object(F, "MIN_GAP", 0), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as e:
                F.get({"a": 1}, "not-a-real-key")
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertIn("redirect", str(e.exception))
        self.assertEqual(len(seen), 1)


if __name__ == "__main__":
    unittest.main()
