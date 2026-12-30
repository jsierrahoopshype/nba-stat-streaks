"""When a game's fives are safe from BDL alone, on an invented game."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_fives_safe as S  # noqa: E402

LINEUP = [[i, 1 + i // 10, int(i % 10 < 5), "P%d" % i] for i in list(range(8)) + list(range(10, 18))]


def play(o, clock, typ, who, made=0):
    return [o, 1, clock, typ, int(typ == "Jump Shot"), made, who]


def fives(plays, shots):
    return S.game_fives({"lineup": LINEUP, "plays": plays}, shots)


class T(unittest.TestCase):
    def test_safe(self):
        got, no = fives([play(1, "11:00", "Jump Shot", [0]), play(2, "10:00", "Substitution", [5, 0]), play(3, "9:00", "Jump Shot", [5], 1)],
                        [(1, 660, 0, 0), (1, 540, 5, 1)])
        self.assertIsNone(no)
        self.assertEqual(got[0], {frozenset(range(5)), frozenset(range(10, 15))})
        self.assertEqual(got[1], {frozenset(range(1, 6)), frozenset(range(10, 15))})

    def test_shot_then_change_in_the_same_second_is_safe_but_not_the_other_way(self):
        a, b = play(1, "10:00", "Jump Shot", [1]), play(2, "10:00", "Substitution", [5, 0])
        self.assertIsNone(fives([a, b], [(1, 600, 1, 0)])[1])
        a, b = play(2, "10:00", "Jump Shot", [1]), play(1, "10:00", "Substitution", [5, 0])
        self.assertTrue(fives([a, b], [(1, 600, 1, 0)])[1].startswith("3"))

    def test_clock_a_second_off(self):
        a = play(1, "10:01", "Jump Shot", [1])
        self.assertIsNone(fives([a], [(1, 600, 1, 0)])[1])
        self.assertTrue(fives([a, play(2, "10:00", "Substitution", [5, 0])], [(1, 600, 1, 0)])[1].startswith("3"))

    def test_shot_without_a_play(self):
        self.assertTrue(fives([play(1, "10:00", "Jump Shot", [1])], [(1, 600, 1, 0), (1, 300, 2, 0)])[1].startswith("2"))
        self.assertTrue(fives([play(1, "10:01", "Jump Shot", [1]), play(2, "9:59", "Jump Shot", [1])], [(1, 600, 1, 0)])[1].startswith("2"))

    def test_bench_player(self):
        self.assertTrue(fives([play(1, "10:00", "Jump Shot", [6])], [(1, 600, 6, 0)])[1].startswith("1"))


if __name__ == "__main__":
    unittest.main()
