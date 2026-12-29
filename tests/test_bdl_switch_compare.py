"""Offline tests for scripts/bdl_switch_compare.py (no network, no key, no builds).
python -m unittest discover tests"""
import datetime
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import bdl_switch_compare as C  # noqa: E402


def line(pid, gid, **v):
    r = {"PLAYER_ID": pid, "GAME_ID": gid, "GAME_DATE": "2026-11-01", "TEAM_ABBREVIATION": "HOU",
         "MATCHUP": "HOU vs. DAL", "PLAYER_NAME": f"P{pid}", "SEASON_TYPE": "RS"}
    for c in C.VALS:
        r[c] = str(v.get(c, 1))
    return r


class Marker(unittest.TestCase):
    def test_workflow_looks_for_the_marker_the_report_starts_with(self):
        # the workflow edits the one comment that starts with this line
        with open(os.path.join(BASE, ".github", "workflows", "bdl-switch-compare.yml"), encoding="utf-8") as f:
            wf = f.read()
        self.assertIn(f"mark='{C.COMMENT_MARK}'", wf)
        self.assertIn("-X PATCH", wf)


class B0(unittest.TestCase):
    def test_b0_takes_every_differing_value_from_a(self):
        a = pd.DataFrame([line("1", "0022600001", PTS=10), line("2", "0022600001", REB=4)])
        b = pd.DataFrame([line("1", "0022600001", PTS=12), line("2", "0022600001", REB=5, AST=3)])
        dd = C.data_diff(a, b)
        self.assertEqual(len(dd["diffs"]), 3)
        b0 = C.make_b0(a, b, dd["diffs"])
        self.assertEqual(C.data_diff(a, b0)["diffs"], [])


class Verdict(unittest.TestCase):
    NEW = {"date": "2026-12-28", "game": "1", "matchup": "DET @ BOS", "name": "P1", "team": "DET", "stat": "MIN", "bdl": 27,
           "live": 29, "official": "= live (BDL differs from the official record)", "official_raw": "29:51"}

    def test_new_differences_are_listed(self):
        text = "\n".join(C.verdict(["1 of 5 differing values"], [self.NEW], 23))
        self.assertIn("New differences to review", text)
        self.assertIn("2026-12-28 DET @ BOS, P1 (DET), minutes: BDL 27, live 29", text)
        self.assertNotIn("switch", text.lower())

    def test_nothing_new(self):
        text = "\n".join(C.verdict([], [], 23))
        self.assertIn("Nothing new to review", text)
        self.assertIn("23 accepted values", text)


def page(**players):
    """An NBA.com game page: {player id: statistics} for the home team, one player away."""
    game = {"gameTimeUTC": "2026-12-29T00:30:00Z", "homeTeam": {"players": [{"personId": int(k[1:]), "statistics": v} for k, v in players.items()]},
            "awayTeam": {"players": [{"personId": 9, "statistics": {}}]}}
    return ('<script id="__NEXT_DATA__" type="application/json">%s</script>'
            % json.dumps({"props": {"pageProps": {"game": game}}})).encode()


class SecondTry(unittest.TestCase):
    def check(self, answers, *diffs):
        """official_check with these answers (bytes or an exception) from NBA.com, in order."""
        diffs = [dict(Verdict.NEW, game="0022600001", pid="1", stat="BLK", bdl=2, live=3, official=None, **d) for d in diffs or [{}]]
        got = [a if isinstance(a, Exception) else io.BytesIO(a) for a in answers]
        with mock.patch.object(C.urllib.request, "urlopen", side_effect=got) as op, \
                mock.patch.object(C.time, "sleep") as sl, redirect_stdout(io.StringIO()):
            C.official_check(diffs)
        return diffs, op.call_count, [c.args[0] for c in sl.call_args_list]

    def test_second_try_reads_the_page(self):
        for bad in (OSError(), TimeoutError(), b"<html>busy</html>", page()):
            d, calls, waits = self.check([bad, page(p1={"blocks": 2})])
            self.assertEqual((d[0]["official"], calls), ("= BDL (official correction)", 2))
            self.assertIn(C.RETRY_WAIT, waits)

    def test_no_second_try_when_the_first_works(self):
        d, calls, waits = self.check([page(p1={"blocks": 3})])
        self.assertTrue(d[0]["official"].startswith("= live"))
        self.assertEqual(calls, 1)
        self.assertNotIn(C.RETRY_WAIT, waits)

    def test_two_failures_are_unread_and_the_page_is_not_asked_a_third_time(self):
        d, calls, _ = self.check([OSError(), OSError()], {}, {"name": "P2"})
        self.assertEqual(({x["official"] for x in d}, calls), ({C.UNREAD}, 2))

    def test_player_missing_from_a_page_that_loaded_is_still_a_difference(self):
        d, calls, _ = self.check([page(p7={"blocks": 2})])
        self.assertEqual((d[0]["official"], calls), ("not available", 1))

    def test_unread_is_reported_apart_from_a_real_difference(self):
        un = dict(Verdict.NEW, name="P5", official=C.UNREAD)
        only = "\n".join(C.verdict([], [], 23, [un]))
        self.assertIn("Couldn't read NBA.com", only)
        self.assertIn("2026-12-28 DET @ BOS, P5 (DET), minutes", only)
        self.assertNotIn("New differences", only)
        self.assertNotIn("Nothing new", only)
        real, apart = "\n".join(C.verdict(["1 value"], [Verdict.NEW], 23, [un])).split("**Couldn't read NBA.com**")
        self.assertIn("New differences to review", real)
        self.assertNotIn("P5", real)
        self.assertIn("P5", apart)

    def run_main(self, official, hours=72, unmatched=(), **extra):
        """main()'s exit code when the one differing value, in a game that began this many hours
        ago, gets this answer."""
        tip = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
        d = dict(Verdict.NEW, pid="1", stat="PTS", bdl=2, live=3, kind="x", date=tip.date().isoformat(), tip=tip.isoformat())
        dd = {"diffs": [d], "games": 1, "lines": 1, "games_a_only": [], "games_b_only": [], "a_only": pd.DataFrame(),
              "b_only": pd.DataFrame(), "other": [], **extra}

        def answer(diffs):
            diffs[0]["official"] = official
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "active-state.json"), "w") as f:
                json.dump({"data_through": "2026-12-28"}, f)
            with open(os.path.join(tmp, "unmatched.json"), "w") as f:
                json.dump(list(unmatched), f)
            out = io.StringIO()
            with mock.patch.multiple(C, load_a=lambda t: (None, None), load_b=lambda t: None, data_diff=lambda a, b: dd,
                                     official_check=answer, CACHE=tmp, OUT_MD=os.path.join(tmp, "r.md"),
                                     ACCEPTED=os.path.join(tmp, "none.json")), \
                    mock.patch.object(sys, "argv", ["x", "--live", tmp, "--skip-builds"]), redirect_stdout(out):
                return C.main(), out.getvalue()

    def test_exit_codes_keep_the_check_red(self):
        rc, out = self.run_main(C.UNREAD)
        self.assertEqual(rc, 4)
        self.assertIn(" DET @ BOS, P1 (DET), points", out.split("::error::couldn't read NBA.com:")[1])
        for official, want in (("= BDL (official correction)", 0), ("neither", 3), ("not available", 3),
                               ("= live (BDL differs from the official record)", 3)):
            self.assertEqual(self.run_main(official)[0], want)

    def test_a_value_in_a_recent_game_is_listed_apart_and_green(self):
        for official in ("neither", "not available", "= live (BDL differs from the official record)"):
            rc, out = self.run_main(official, hours=47.9)
            self.assertEqual(rc, 0)
            self.assertIn("P1 (DET), points: BDL 2, live 3", out.split("**Too recent to judge:** 1 value(s)")[1])
            self.assertNotIn("New differences", out)

    def test_after_48_hours_it_counts_as_before(self):
        rc, out = self.run_main("neither", hours=48.1)
        self.assertEqual(rc, 3)
        self.assertIn("New differences to review", out)
        self.assertNotIn("Too recent", out)

    def test_missing_things_are_red_however_recent(self):
        row = pd.DataFrame([{k + s: "1" for s in ("_a", "_b") for k in ("GAME_DATE", "PLAYER_NAME", "TEAM_ABBREVIATION", "MIN")}])
        who = {"bdl_name": "X", "team": "DET", "games": 1, "reason": "r"}
        for extra in ({"games_a_only": [("1", "2026-12-28")]}, {"games_b_only": [("1", "2026-12-28")]}, {"a_only": row},
                      {"b_only": row}, {"other": ["x"]}, {"unmatched": [who]}):
            rc, out = self.run_main("neither", hours=1, **extra)
            self.assertEqual(rc, 3, extra)
            self.assertIn("New differences to review", out)
        self.assertEqual(self.run_main(C.UNREAD, hours=1)[0], 4)      # nor does an unread page get easier

    def test_age_is_counted_from_tip_off(self):
        now = datetime.datetime(2026, 12, 30, 20, 0, tzinfo=datetime.timezone.utc)
        d = {"date": "2026-12-28"}
        self.assertTrue(C.too_recent(dict(d, tip="2026-12-29T00:30:00Z"), now))
        self.assertFalse(C.too_recent(dict(d, tip="2026-12-28T19:00:00Z"), now))
        for tip in (None, "", "TBD", "2026-12-29T00:30:00", "2027-12-29T00:30:00Z"):      # no usable time: from noon
            self.assertFalse(C.too_recent(dict(d, tip=tip), now), tip)
        self.assertEqual(self.check([page(p1={"blocks": 2})])[0][0]["tip"], "2026-12-29T00:30:00Z")

    def test_workflow_fails_on_both_codes(self):
        with open(os.path.join(BASE, ".github", "workflows", "bdl-switch-compare.yml"), encoding="utf-8") as f:
            wf = f.read()
        for rc in "34":
            self.assertIn('if [ "${{ steps.cmp.outputs.rc }}" = "%s" ]; then' % rc, wf)


if __name__ == "__main__":
    unittest.main()
