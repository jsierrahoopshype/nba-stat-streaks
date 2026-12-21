"""Offline tests for scripts/bdl_switch_compare.py (no network, no key, no builds).
python -m unittest discover tests"""
import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
