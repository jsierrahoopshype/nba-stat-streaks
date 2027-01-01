"""The run engine and the nightly stories, on made-up games (no network, no history file).
python -m unittest discover tests"""
import re
import datetime
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_streaks as E  # noqa: E402
import slates as S  # noqa: E402
import streak_core as C  # noqa: E402
import words as W  # noqa: E402

BOS, NYK, SEA, OKC = (1610612738, "Boston"), (1610612752, "New York"), (1610612760, "Seattle"), (1610612760, "Oklahoma City")
N = [0]


def game(day, rows, season_type="Regular Season", gid=None):
    """One game. rows: [(player, team, {stat: value})]. A filler on each side keeps the team
    totals above zero, as in any real box score."""
    N[0] += 1
    gid = gid or f"{2 if season_type == 'Regular Season' else 4}{N[0]:07d}"
    out = []
    teams = {t for _, t, _ in rows} | {BOS, NYK}
    teams = list(teams)[:2] if len(teams) > 2 else list(teams)
    full = list(rows) + [(900 + i, t, {"points": 9, "reboundsTotal": 9, "assists": 9, "steals": 2, "blocks": 1, "threePointersMade": 4}) for i, t in enumerate(sorted(teams))]
    for pid, t, v in full:
        out.append({"firstName": "P", "lastName": str(pid), "personId": pid, "gameId": gid, "gameType": season_type, "gameDate": day, "numMinutes": v.get("mins", 30.0),
                    "playerteamId": t[0], "playerteamName": "", "playerteamCity": t[1], "comment": "", "fieldGoalsAttempted": 5, "freeThrowsAttempted": 0,
                    **{c: v.get(c, 1 if c in ("reboundsTotal", "assists") else 0) for c in C.STAT_COLS}})
    return out


def frame(games):
    """Through the real loader, so the appearance rule is the one in use."""
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
        pd.DataFrame([r for g in games for r in g]).to_csv(f, index=False)
    try:
        with mock.patch.object(E, "PLAYERSTATS", f.name):
            return C.load()
    finally:
        os.unlink(f.name)


def days(n, start="2026-11-01"):
    d = datetime.date.fromisoformat(start)
    return [(d + datetime.timedelta(days=i)).isoformat() for i in range(n)]


def season(points, pid=1, team=BOS, start="2026-11-01", kind="Regular Season", stat="points"):
    return [game(d, [(pid, team, {stat: p})] if p is not None else [], kind) for d, p in zip(days(len(points), start), points)]


def runs(df, mid, scope=C.REG, pid=1, level="player"):
    log = C.Log(df, scope, level)
    r = log.runs(mid)
    return [(int(n), log.date[f], log.date[l]) for n, f, l, p in zip(r["length"], r["first"], r["last"], r["pid"]) if p == pid]


class Engine(unittest.TestCase):
    def test_exact_mark_counts_and_strictly_under(self):
        df = frame(season([30, 30, 29, 31]))
        self.assertEqual([x[0] for x in runs(df, "pts30")], [2, 1])
        df = frame(season([9, 10, 9, 9]))
        self.assertEqual([x[0] for x in runs(df, "u_pts10")], [1, 2])

    def test_runs_are_maximal_and_several_per_player(self):
        df = frame(season([20, 20, 5, 20, 20, 20]))
        self.assertEqual([x[0] for x in runs(df, "pts20")], [2, 3])

    def test_dnp_is_neutral_and_short_injury_game_counts(self):
        played = season([20, 20, None, None, 20])
        self.assertEqual([x[0] for x in runs(frame(played), "pts20")], [3])
        hurt = season([20, 20]) + [game("2026-11-03", [(1, BOS, {"points": 0, "mins": 1.0})])] + season([20], start="2026-11-04")
        self.assertEqual([x[0] for x in runs(frame(hurt), "pts20")], [2, 1])

    def test_zero_minute_line_without_stats_is_a_dnp(self):
        g = season([20, 20])
        d = game("2026-11-03", [(1, BOS, {"points": 0, "reboundsTotal": 0, "assists": 0, "mins": 0.0})])
        for r in d:
            if r["personId"] == 1:
                r["fieldGoalsAttempted"] = 0
        self.assertEqual([x[0] for x in runs(frame(g + [d] + season([20], start="2026-11-04")), "pts20")], [3])

    def test_trade_keeps_the_player_run_and_splits_the_franchise_run(self):
        df = frame(season([20] * 3) + season([20] * 2, team=NYK, start="2026-11-10"))
        self.assertEqual([x[0] for x in runs(df, "pts20")], [5])
        self.assertEqual(sorted(x[0] for x in runs(df, "pts20", level="team")), [2, 3])

    def test_franchise_lineage_joins_seattle_and_oklahoma_city(self):
        df = frame(season([20] * 2, team=SEA, start="2008-04-10") + season([20] * 2, team=OKC, start="2008-11-01"))
        self.assertEqual([x[0] for x in runs(df, "pts20", level="team")], [4])

    def test_runs_cross_seasons_and_scopes_stay_apart(self):
        df = frame(season([20] * 2, start="2026-04-10") + season([20] * 3, start="2026-04-20", kind="Playoffs") + season([20] * 4, start="2026-10-25"))
        self.assertEqual([x[0] for x in runs(df, "pts20")], [6])
        self.assertEqual([x[0] for x in runs(df, "pts20", C.PO)], [3])
        self.assertEqual([x[0] for x in runs(df, "pts20", C.ALL)], [9])

    def test_missing_stat_is_unknown_and_never_bridged(self):
        """A 1961 game whose whole team has no rebounds: ends the run on both sides."""
        g = [game(d, [(1, BOS, {"points": 30, "reboundsTotal": 25})]) for d in days(5, "1961-11-01")]
        for r in g[2]:
            r["reboundsTotal"] = 0
        df = frame(g)
        log = C.Log(df, C.REG)
        r = log.runs("reb20")
        self.assertEqual(r["length"].tolist(), [2, 2])
        self.assertEqual((r["cut_after"].tolist(), r["cut_before"].tolist()), ([True, False], [False, True]))
        self.assertEqual(runs(df, "u_reb10"), [], "a missing stat is not a game under 10")
        self.assertEqual([x[0] for x in runs(df, "pts30")], [5], "points are on file: nothing breaks")

    def test_steals_before_1973_are_unknown(self):
        df = frame([game(d, [(1, BOS, {"points": 10})]) for d in days(4, "1965-11-01")])
        self.assertEqual(runs(df, "u_stl1"), [])

    def test_no_threes_in_a_game_is_a_real_zero(self):
        g = [game(d, [(1, BOS, {"points": 10})]) for d in days(3, "1985-11-01")]
        for row in g[1]:
            row["threePointersMade"] = 0
        self.assertEqual([x[0] for x in runs(frame(g), "u_tpm1")], [3])

    def test_combo_with_an_unknown_part(self):
        """20 points and 15 assists is a double-double even without rebounds on file."""
        g = [game("1961-11-01", [(1, BOS, {"points": 20, "assists": 15, "reboundsTotal": 0})]), game("1961-11-02", [(1, BOS, {"points": 20, "assists": 2, "reboundsTotal": 0})])]
        for x in g:
            for r in x:
                r["reboundsTotal"] = 0
        df = frame(g)
        self.assertEqual([x[0] for x in runs(df, "dd")], [1])
        self.assertEqual(runs(df, "u_dd"), [], "the second game could have been one")

    def test_ranks_share_ties_and_skip(self):
        d = np.array([9, 7, 7, 4])
        self.assertEqual([C.rank_of(x, d) for x in (9, 7, 4, 3)], [1, 2, 4, 5])

    def test_one_to_tie_two_to_pass(self):
        self.assertEqual(C.games_to(32, 31), (1, 2))

    def test_run_id_survives_growth(self):
        a = C.run_id("p-1", "pts30", C.REG, "0021800416")
        self.assertEqual(a, "p-1-30-point-games-21800416")
        self.assertNotEqual(a, C.run_id("p-1", "pts30", C.PO, "0021800416"))


class Slate(unittest.TestCase):
    def setUp(self):
        # an older record of 32 by player 5; player 1 is at 31 now
        self.g = season([30] * 32 + [10], pid=5, start="2018-12-01") + season([12] + [30] * 31, start="2026-10-25")

    def at(self, games, day=None):
        h = S.History(frame(games))
        return h.as_of(day or h.through)

    def test_31_chasing_32(self):
        n = self.at(self.g)
        i = [k for k in n.active("pts30", C.REG) if n.log(C.REG).runs("pts30")["pid"][k] == 1][0]
        run = S.run_facts(n, "pts30", C.REG, i)
        p = n.place("pts30", C.REG, 31, run["first_gid"], 1)
        self.assertEqual((p["rank"], p["next"], p["tie_in"], p["pass_in"]), (2, 32, 1, 2))
        self.assertEqual(S.assess(n, run, 32)["kind"], "ties_record")
        self.assertEqual(S.assess(n, run, 33)["kind"], "sets_record")

    def test_events_ignore_later_games(self):
        more = self.g + season([30, 30, 5], start="2026-11-26")
        early = [(s["event"], s["length"]) for s in S.events(self.at(more, "2026-11-25")) if s["pid"] == 1 and s["mark"] == "pts30"]
        self.assertEqual(early, [(s["event"], s["length"]) for s in S.events(self.at(self.g)) if s["pid"] == 1 and s["mark"] == "pts30"])

    def test_same_night_twice_is_the_same_answer(self):
        k = lambda ev: [(s["event"], s["pid"], s["mark"], s["length"], s["tier"]) for s in ev]
        self.assertEqual(k(S.events(self.at(self.g))), k(S.events(self.at(self.g))))

    def test_correction_changes_the_story(self):
        end = self.g + season([29], start="2026-11-26")
        fixed = self.g + season([30], start="2026-11-26")
        kinds = lambda g: {s["event"] for s in S.events(self.at(g)) if s["pid"] == 1 and s["mark"] == "pts30"}
        self.assertEqual((kinds(end), kinds(fixed)), ({"snapped"}, {"extended"}))

    def test_snapped_run_outside_any_top_100(self):
        """150 longer runs exist: the ending is still found, with its real rank."""
        old = []
        for p in range(150):
            old += season([20] * 12 + [1], pid=1000 + p, start="2015-11-01")
        g = old + season([20] * 9 + [3], start="2026-11-01")
        s = [x for x in S.events(self.at(g)) if x["pid"] == 1 and x["mark"] == "pts20"]
        self.assertEqual([(x["event"], x["length"], x["place"]["rank"]) for x in s], [("snapped", 9, 151)])

    def test_one_story_per_player_and_no_nested_repeats(self):
        picked = S.pick(S.events(self.at(self.g)))
        ids = [s["pid"] for s in picked]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("pts20", next(s for s in picked if s["pid"] == 1)["also"] + ["pts20"])

    def test_drought_needs_a_habit_and_his_minutes(self):
        base = [25] * 30
        n = self.at(season(base + [5] * 8, start="2026-10-25"))
        log, r = n.log(C.REG), n.log(C.REG).runs("u_pts20")
        i = [k for k in n.active("u_pts20", C.REG) if r["pid"][k] == 1][0]
        b, ok = S.drought_ok(n, log, "u_pts20", int(r["first"][i]), 8, {}, int(r["last"][i]))
        self.assertTrue(ok)
        self.assertEqual((b["hits"], b["games"]), (30, 30))
        few = self.at(season([25] * 5 + [5] * 8, start="2026-10-25"))
        log, r = few.log(C.REG), few.log(C.REG).runs("u_pts20")
        i = [k for k in few.active("u_pts20", C.REG) if r["pid"][k] == 1][0]
        self.assertFalse(S.drought_ok(few, log, "u_pts20", int(r["first"][i]), 8, {}, int(r["last"][i]))[1])

    def test_three_point_drought_without_attempts_is_not_featured(self):
        n = self.at(season([2] * 30 + [0] * 6, start="2026-10-25", stat="threePointersMade"))
        log, r = n.log(C.REG), n.log(C.REG).runs("u_tpm1")
        i = [k for k in n.active("u_tpm1", C.REG) if r["pid"][k] == 1][0]
        f, l = int(r["first"][i]), int(r["last"][i])
        self.assertFalse(S.drought_ok(n, log, "u_tpm1", f, 6, {}, l)[1])
        tried = {(str(log.gid[k]), 1): 4 for k in range(f, l + 1)}
        b, ok = S.drought_ok(n, log, "u_tpm1", f, 6, tried, l)
        self.assertTrue(ok)
        self.assertEqual(b["attempts"], 24)


class Words(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(W.sentence("James Harden", "pts10", 450), "James Harden scored at least 10 points in 450 straight regular-season games")
        self.assertEqual(W.sentence("X", "u_tpm1", 4, C.PO), "X went without a three in 4 straight playoff games")
        self.assertEqual(W.rank_phrase({"rank": 12, "tied": 1}), "tied for the 12th-longest regular-season run in NBA history")
        self.assertEqual([W.ordinal(n) for n in (2, 11, 21, 103, 112)], ["second", "11th", "21st", "103rd", "112th"])
        self.assertEqual(W.date("2026-09-05"), "Sept. 5, 2026")


class Run10(unittest.TestCase):
    def test_on_a_run_samples_do_not_overlap(self):
        """9 of the last 10 and 12 of 29 in the season leave 3 of 19 before them, short games included."""
        import build_on_a_run as R
        pts = [15, 15, 15] + [5] * 8 + [4] * 8 + [16, 15, 16, 32, 17, 21, 28, 20, 8, 16]
        mins = [30] * 11 + [8] * 8 + [25] * 10
        df = pd.DataFrame({"personId": 1, "season": 2026, "mins": mins, **{c: 0 for c in C.STAT_COLS}})
        df["points"] = pts
        c = R.find_cards(df, 2026)[0]
        self.assertEqual((c["n"], c["hits10"], c["bhits"], len(c["bvals"])), (15, 9, 3, 19))
        self.assertEqual(c["hits10"] + c["bhits"], sum(p >= 15 for p in pts))
        self.assertEqual(c["streak"], 1, "the rate is 9 of 10; the streak is one game")


class Picks(unittest.TestCase):
    """Settling: final games only, DNPs and moved games void, corrections change it once."""

    def site(self, games, schedule, today, picks):
        import daily_site as D
        s = D.Site.__new__(D.Site)
        s.df = frame(games)
        s.h = S.History(s.df)
        s.today, s.schedule, s.features = datetime.date.fromisoformat(today), schedule, {"picks": False}
        s.next_games, s.through = [], s.h.through
        with tempfile.TemporaryDirectory() as t, mock.patch.object(D, "P", lambda *a: os.path.join(t, *a)):
            os.makedirs(os.path.join(t, "data"))
            D.save("picks.json", {"picks": picks})
            s.picks()
            first = D.saved("picks.json", {})["picks"]
            s.picks()
            self.assertEqual(first, D.saved("picks.json", {})["picks"], "settling twice changes nothing")
            return first[0]

    P = {"id": "x-1-pts20", "game": "0020000777", "day": "2026-11-05", "pid": 1, "name": "P 1", "mark": "pts20", "q": ""}

    def played(self, p):
        return season([20] * 3) + [game("2026-11-05", [(1, BOS, {"points": p})] if p is not None else [], gid="20000777")]

    def test_result_correction_dnp_and_pending(self):
        sch = [{"id": "0020000777", "date": "2026-11-05", "tip": "", "home": "", "away": ""}]
        self.assertEqual(self.site(self.played(22), sch, "2026-11-06", [dict(self.P)])["r"], "c")
        self.assertEqual(self.site(self.played(19), sch, "2026-11-06", [dict(self.P, r="c")])["r"], "e")
        self.assertEqual(self.site(self.played(None), sch, "2026-11-06", [dict(self.P)])["r"], "v")
        self.assertNotIn("r", self.site(season([20] * 3), sch, "2026-11-05", [dict(self.P)]))

    def test_postponed_game_voids(self):
        moved = [{"id": "0020000777", "date": "2026-12-20", "tip": "", "home": "", "away": ""}]
        self.assertEqual(self.site(season([20] * 6), moved, "2026-11-07", [dict(self.P)])["r"], "v")


class Slates(unittest.TestCase):
    """Which night is the last complete one (New York dates from the schedule)."""

    def plan(self, got, due, today):
        import daily_site as D
        s = D.Site.__new__(D.Site)
        s.df = pd.DataFrame([{"season": 2026, "gameId": f"{d}{i}", "day": d} for d, n in got.items() for i in range(n)])
        s.h = mock.Mock(season=2026)
        s.schedule = [{"id": str(i), "date": d, "tip": f"{d}T23:00:00Z", "home": "A", "away": "B"} for d, n in due.items() for i in range(n)]
        s.today = datetime.date.fromisoformat(today)
        s.plan_slates()
        return s

    def test_midnight_does_not_move_the_label(self):
        s = self.plan({"2026-12-30": 9}, {"2026-12-30": 9, "2026-12-31": 7, "2027-01-01": 6}, "2027-01-01")
        self.assertEqual((s.complete, s.next_day, s.pending), ("2026-12-30", "2027-01-01", ["2026-12-31"]))
        self.assertIn("Games through <b>Wednesday, Dec. 30, 2026</b>", s.coverage())

    def test_partial_night(self):
        s = self.plan({"2026-12-30": 9, "2026-12-31": 4}, {"2026-12-30": 9, "2026-12-31": 7}, "2027-01-01")
        self.assertEqual(s.complete, "2026-12-30")
        self.assertIn("4 of 7 games in", s.coverage())

    def test_off_day_names_the_next_games(self):
        s = self.plan({"2026-12-23": 14}, {"2026-12-23": 14, "2026-12-25": 5}, "2026-12-24")
        self.assertEqual((s.complete, s.next_day), ("2026-12-23", "2026-12-25"))


class History(unittest.TestCase):
    """prepare_data.py on made-up files: what a box score lacks is unknown, names are of the time."""

    def load(self, rows, season="1949-50"):
        import gzip
        import prepare_data as PD
        head = "gid,date,team,opp,home,pid,name,min,fgm,fga,tpm,tpa,ftm,fta,oreb,dreb,reb,ast,stl,blk,tov,pf,pts,pm,ts,os"
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "games"))
            with gzip.open(os.path.join(d, "games", season + ".csv.gz"), "wt", encoding="utf-8") as f:
                f.write(head + "\n" + "\n".join(rows) + "\n")
            with mock.patch.object(PD, "HIST", d):
                out = PD.load_history({1: "Old Name"})
            path = os.path.join(d, "P.csv")
            out.to_csv(path, index=False)
            with mock.patch.object(E, "PLAYERSTATS", path):
                return C.load()

    def test_old_game(self):
        df = self.load(["0024900001,1949-11-01,WAS,SHE,1,1,New Name,0,10,,,,1,2,,,,3,,,,2,21,,80,70", "0024900001,1949-11-01,SHE,WAS,0,2,Someone,0,0,,,,0,0,,,,0,,,,0,0,,70,80",
                        "0054900002,1949-11-02,WAS,SHE,1,1,New Name,0,1,,,,1,2,,,,3,,,,2,3,,81,70"])
        self.assertEqual(len(df), 2)                                    # play-in out; a man with an empty line played
        a = df[df["personId"] == 1].iloc[0]
        self.assertEqual((a["name"], a["team_disp"], a["franchise"], a["team_disp_opp"]), ("Old Name", "Washington Capitols", "Washington Capitols", "Sheboygan Red Skins"))
        self.assertEqual((a["own"], a["opp"], a["home"], a["tried"], a["mins"]), (80, 70, 1, -1, 0))
        self.assertTrue(a["k_points"] and not a["k_reboundsTotal"] and not a["k_steals"])

    def test_empty_cell_ends_a_run_and_zero_does_not_hide_it(self):
        row = lambda g, reb, pid=1, t="BOS", o="LAL", h=1: f"00285{g:05d},1985-11-{g:02d},{t},{o},{h},{pid},N,30,1,1,0,,0,0,,,{reb},5,1,1,,2,12,,90,80"
        rows = [x for g, reb in ((1, 12), (2, ""), (3, 11), (4, 10)) for x in (row(g, reb), row(g, 9, 2), row(g, 9, 3, "LAL", "BOS", 0))]
        df = self.load(rows, "1985-86")
        r = C.Log(df, C.REG).runs("reb10")
        self.assertEqual([(int(n), bool(b)) for n, b, p in zip(r["length"], r["cut_before"], r["pid"]) if p == 1], [(1, False), (2, True)])

    def test_names_of_the_time(self):
        import franchises as FR
        self.assertEqual(FR.team_then("SEA", 1996), ("Seattle SuperSonics", "Oklahoma City Thunder"))
        self.assertEqual(FR.team_then("WAS", 1948)[1], "Washington Capitols")
        self.assertEqual(FR.franchise_of("Baltimore Bullets", 1950), "Baltimore Bullets")
        self.assertEqual(FR.franchise_of("Baltimore Bullets", 1970), "Washington Wizards")
        self.assertEqual(FR.city_label("Portland Trail Blazers"), "Portland")


class Pins(unittest.TestCase):
    def pin(self, pins, today="2027-01-10"):
        import build_daily as B
        site = mock.Mock(today=datetime.date.fromisoformat(today), ids={"a-run": [1, "pts30", "regular", "2"]}, want={"a-run": 0})
        with mock.patch.object(B, "saved", return_value={"pins": pins}), mock.patch("builtins.print"):
            return B.pinned(site)

    def test_dates_and_mistakes(self):
        good = {"run": "a-run", "headline": "H", "from": "2027-01-09", "until": "2027-01-10"}
        self.assertEqual(self.pin([good])["headline"], "H")
        self.assertIsNone(self.pin([good], "2027-01-11"))
        self.assertIsNone(self.pin([good], "2027-01-08"))
        for bad in ({**good, "run": "nope"}, {**good, "headline": " "}, {**good, "until": "soon"}, {}, "x"):
            self.assertIsNone(self.pin([bad]))
            self.assertEqual(self.pin([bad, good])["headline"], "H")


class Published(unittest.TestCase):
    """The committed box scores: results shown on run pages are added up from them."""

    def test_team_points_add_up_to_the_score(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports", "nba-boxscores", "data", "2027")
        if not os.path.isdir(root):
            self.skipTest("no export")
        tot = {}
        with open(os.path.join(root, "boxscores.ndjson"), encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                tot[(r["gameId"], r["team"])] = tot.get((r["gameId"], r["team"]), 0) + r["pts"]
        with open(os.path.join(root, "games.ndjson"), encoding="utf-8") as f:
            for line in f:
                g = json.loads(line)
                self.assertEqual((tot[(g["gameId"], g["home"])], tot[(g["gameId"], g["away"])]), (g["homeScore"], g["awayScore"]), g["gameId"])


class Thirty(unittest.TestCase):
    def test_every_team_has_its_page_and_its_place_in_the_menus(self):
        import franchises as FR
        self.assertEqual(len(FR.FRANCHISES), 30)
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        read = lambda f: open(os.path.join(base, f), encoding="utf-8").read()
        teams, finder = read("teams.html"), read("finder.html")
        day = re.search(r"Games through <b>([^<]+)</b>", teams).group(1)
        for t in FR.FRANCHISES:
            s = FR.team_slug(t)
            self.assertIn(f'href="teams/{s}.html"', teams)
            self.assertEqual(finder.count(f'<option value="{s}"'), 2, t)
            self.assertIn(day, read(f"teams/{s}.html"), t)      # not left behind by the last update


class Out(unittest.TestCase):
    """Jan. 1, 2027: a center out for the season was on the "On a run" page."""
    def test_who_is_out(self):
        import pandas as pd, availability as A
        row = lambda p, t, d: {"personId": p, "franchise": t, "gameId": d + t, "day": d, "season": 2026}
        days = ["2026-12-%02d" % d for d in (10, 12, 14, 16)]
        df = pd.DataFrame([row(1, "A", d) for d in days] + [row(2, "A", days[0])] + [row(3, "A", d) for d in days[:3]] + [row(4, "A", d) for d in days[:2]])
        m = A.missed(df, 2026)
        self.assertEqual([m[p][0] for p in (1, 2, 3, 4)], [0, 3, 1, 2])
        self.assertTrue(A.is_out(m[2], None))                                                     # three missed
        self.assertFalse(A.is_out(m[4], ["Out", "Illness", "2026-12-16", ""]))                    # a cold
        self.assertTrue(A.is_out(m[3], ["Out", "Torn tendon", "2026-12-15", "7-10 months"]))      # known to be long
        self.assertTrue(A.is_out(m[1], ["Out", "Torn tendon", "2026-12-16", "2-4 weeks"]))        # hurt in his latest game
        self.assertFalse(A.is_out(m[1], ["Out", "Sprain", "2026-12-01", "2-4 weeks"]))            # back since
        self.assertTrue(A.is_out(None, None))


if __name__ == "__main__":
    unittest.main()
