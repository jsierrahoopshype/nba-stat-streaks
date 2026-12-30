"""The walk through substitutions: the five moves only on what BDL says, and a contradiction is reported."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_fives_past as F  # noqa: E402

LINEUP = [[i, 1, int(i <= 5), "A%d" % i] for i in range(1, 8)] + [[i, 2, int(i <= 15), "B%d" % i] for i in range(11, 18)]
SAME = {i: i for i in range(20)}


def play(order, clock, kind, who, shot=0, made=0):
    return [order, 1, clock, kind, shot, made, who]


class T(unittest.TestCase):
    def test_five_moves(self):
        shots, why = F.walk({"lineup": LINEUP, "plays": [play(1, "11:00", "Jump Shot", [1], 1), play(2, "10:00", "Substitution", [6, 1]),
                                                         play(3, "9:00", "Jump Shot", [6], 1, 1), play(4, "10:00", "Layup Shot", [6], 1)]}, SAME)
        self.assertEqual(why, [])
        self.assertIn(frozenset((1, 2, 3, 4, 5)), shots[0][4])
        self.assertIn(frozenset((6, 2, 3, 4, 5)), shots[2][4])
        self.assertEqual([s[5] for s in shots], [False, True, False])

    def test_contradictions(self):
        bad = lambda *p: F.walk({"lineup": LINEUP, "plays": list(p)}, SAME)[1]
        self.assertTrue(bad(play(1, "11:00", "Jump Shot", [6], 1)))
        self.assertTrue(bad(play(1, "11:00", "Substitution", [2, 1])))
        self.assertTrue(bad(play(1, "11:00", "Substitution", [6, 11])))
        self.assertTrue(F.walk({"lineup": LINEUP[1:], "plays": []}, SAME)[1])


if __name__ == "__main__":
    unittest.main()
