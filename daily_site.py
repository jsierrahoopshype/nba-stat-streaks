"""
daily_site.py: the facts and building blocks behind build_daily.py (which writes the pages).
Site holds one data version: the game logs, the schedule, the injury list and every run
that gets a page. See streak_core.py for the rules and slates.py for how stories are picked.
"""
import collections
import datetime
import json
import os
import re
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import availability as A
import build_site as BS
import slates as S
import streak_core as C
import words as W
from export_active_state import FLOORS
from franchises import FRANCHISES, team_slug

CLUBS = set(FRANCHISES)
from look import HS, TEAM, Look, esc, js, logo_file, search, section
from streak_core import ALL, MARK, PO, REG

BASE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(BASE, *a)
SCHEDULE_URL = "https://raw.githubusercontent.com/jsierrahoopshype/nba-alt-standings/main/data/schedule_{season}.json"
INJURY_URLS = ("https://aderoa.github.io/Injuries/injuries.json",
               "https://raw.githubusercontent.com/jsierrahoopshype/nba-watch-guide/main/data/injuries-raw-latest.json")
PHOTOS_URL = "https://api.github.com/repos/jsierrahoopshype/nba-headshots/git/trees/main?recursive=1"
NIGHTS, TOP_PAGES, TOP_BOARD = 7, 25, 100
FEATURES = {"picks": True}      # each can be turned off alone: config/features.json
# The pages Google is offered. The others work and can be shared, and carry noindex.
INDEXED = {"pts10", "pts20", "pts25", "pts30", "pts40", "pts50", "reb10", "reb15", "reb20", "ast5", "ast10", "tpm1", "tpm3", "tpm5", "dd", "td",
           "stl1", "stl2", "blk1", "blk2", "p10a10", "p20r10", "u_pts10", "u_tpm1", "u_ast5", "u_reb10", "u_stl1", "u_blk1"}
PLAYOFF_PAGES = ("pts10", "pts20", "pts25", "pts30", "pts40", "dd", "td", "reb10", "ast10", "tpm1")
RELATED = {"pts10": ["pts20", "u_pts10"], "pts20": ["pts10", "pts25", "pts30"], "pts25": ["pts20", "pts30"], "pts30": ["pts25", "pts40", "pts20"],
           "pts40": ["pts50", "pts30"], "pts50": ["pts40", "pts30"], "tpm1": ["tpm3", "u_tpm1"], "dd": ["td", "reb10", "p20r10"], "td": ["dd", "p10a10"]}


# --------------------------------------------------------------------------- #
# Outside files: each falls back to the last good copy in data/
# --------------------------------------------------------------------------- #
def fetch(url, token=None):
    h = {"User-Agent": "hoopsmatic-streaks/1.0"}
    if token:
        h["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=45) as r:
        return json.loads(r.read())


def saved(name, default):
    try:
        with open(P("data", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, obj, indent=None):
    os.makedirs(os.path.dirname(P("data", name)), exist_ok=True)
    with open(P("data", name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
        f.write("\n")


def load_schedule(season, network):
    if network:
        try:
            g = fetch(SCHEDULE_URL.format(season=C.season_label(season)))["games"]
            if len(g) > 400:
                save("schedule.json", {"season": season, "games": [{k: x[k] for k in ("id", "date", "tip", "home", "away")} for x in g]})
        except Exception as e:
            print(f"  schedule: not fetched ({type(e).__name__}), using the saved copy")
    s = saved("schedule.json", {"games": [], "season": None})
    games = s["games"] if s["season"] == season else []
    return [dict(x, home=TEAM[x["home"]], away=TEAM[x["away"]]) for x in games if x["home"] in TEAM and x["away"] in TEAM]


def load_injuries(network, today):
    """{normalized name: [status, injury, date, how long]}: each player's latest row of the last 45 days."""
    if network:
        for u in INJURY_URLS:
            try:
                d = fetch(u)
                rows = d["rows"] if isinstance(d, dict) else d
                since = (today - datetime.timedelta(days=45)).isoformat()
                last = {}
                for r in rows:
                    if r.get("player") and since <= (r.get("date") or "")[:10] <= (today + datetime.timedelta(days=1)).isoformat():
                        k = BS.normname(r["player"])
                        if k not in last or r["date"] >= last[k][2]:
                            was = last.get(k)
                            long = r.get("eta") or (was[3] if was and was[0] == r.get("status") == "Out" else "")      # a later line can leave it out
                            last[k] = [r.get("status") or "", r.get("injury") or "", r["date"][:10], long]
                save("injuries.json", {"players": last})
                break
            except Exception as e:
                print(f"  injuries: {u.split('/')[2]} not fetched ({type(e).__name__})")
    return {k: v for k, v in saved("injuries.json", {"players": {}})["players"].items()}


def refresh_photos(network):
    if not network:
        return
    try:
        t = [x["path"] for x in fetch(PHOTOS_URL, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))["tree"]]
        f = {d: {m.group(2): m.group(1) for p in t if (m := re.match(rf"players/headshots/{d}/((\d+)-.*)\.webp$", p))} for d in ("face-fill", "face-fill-320")}
        both = {k: v for k, v in f["face-fill"].items() if f["face-fill-320"].get(k) == v}
        if len(both) > 1000:
            save("headshots.json", dict(sorted(both.items(), key=lambda x: int(x[0]))))
    except Exception as e:
        print(f"  photo list: not fetched ({type(e).__name__}), using the saved copy")


class Attempts:
    """Threes tried in a game: get((game id, player id)), None when the box score does not say."""

    def __init__(self, df):
        d = df[df["tried"] >= 0]
        key = d["gameId"].astype("int64").to_numpy() * 10 ** 8 + d["personId"].to_numpy()
        o = np.argsort(key)
        self.key, self.val = key[o], d["tried"].to_numpy()[o]

    def get(self, k):
        x = int(k[0]) * 10 ** 8 + int(k[1])
        i = int(np.searchsorted(self.key, x))
        return int(self.val[i]) if i < len(self.key) and self.key[i] == x else None


def game_page(gid):
    """Our own box score page. The hoopsmatic.com Worker draws it from history/games/ and the
    export (streak-games-src.js there), so it exists for every game since 1946-47."""
    return f"games/{str(gid).zfill(10)}.html"


# --------------------------------------------------------------------------- #
class Site:
    def __init__(self, df, today, network=True):
        self.df, self.today = df, today
        self.h = S.History(df)
        self.season = C.nba_season(today)
        self.att = Attempts(df)
        self.schedule = load_schedule(self.h.season, network)
        self.inj = load_injuries(network, today)
        refresh_photos(network)
        self.look = Look(self.h.names)
        self.features = {**FEATURES, **saved("../config/features.json", {})}
        self.logs = {s: C.Log(df, s) for s in C.SCOPES}
        self.night = self.h.as_of(self.h.through)
        self.ids = saved("run-ids.json", {})        # run id -> [player, mark, scope, first game]
        self.want = {}                              # run id -> position in self.logs[scope].runs(mark)
        self.index = {}
        self.plan_slates()

    # ------------------------------------------------------------------ dates
    def plan_slates(self):
        """The last completed night, whether it is complete, and the next one with games."""
        played = self.df[self.df["season"] == self.h.season]
        got = played.drop_duplicates("gameId").groupby("day").size().to_dict()
        due = collections.Counter(g["date"] for g in self.schedule)
        self.slate_days = sorted(got)
        self.got, self.due = got, due
        self.through = self.slate_days[-1]
        # "Games through" names the last night with every scheduled game in. A game moved to
        # another date moves in the schedule too, so it does not hold a night open.
        full = [d for d in self.slate_days if got[d] >= due.get(d, 0)]
        self.complete = full[-1] if full else None
        t = self.today.isoformat()
        nxt = sorted(d for d in due if d >= t and d > self.through)
        self.next_day = nxt[0] if nxt else None
        self.next_games = [g for g in self.schedule if g["date"] == self.next_day] if nxt else []
        self.pending = sorted(d for d in due if self.through < d < t)
        self.next_by_team = {}
        for g in sorted((g for g in self.schedule if g["date"] >= t and g["date"] > self.through), key=lambda g: g["tip"]):
            self.next_by_team.setdefault(g["home"], g)
            self.next_by_team.setdefault(g["away"], g)

    def coverage(self):
        d, g, n = self.through, self.got[self.through], self.due.get(self.through, 0)
        s = f'Games through <b>{W.weekday(d)}, {W.date(d)}</b>' + (f" ({g} of {n} games in)" if g < n else "")
        if self.pending:
            s += f". {W.date(self.pending[-1], False)} is not in yet"
        return s + f". Updated {W.date(self.today.isoformat())}."

    # ------------------------------------------------------------------ runs
    def url(self, pid, mid, scope, gid):
        return f"runs/{C.run_id(self.look.slug(pid), mid, scope, gid)}.html"

    def find(self, pid, mid, scope, gid):
        """Position of a run in the full logs, or None when a correction moved its start."""
        k = (mid, scope)
        if k not in self.index:
            log = self.logs[scope]
            r = log.runs(mid)
            self.index[k] = {(int(p), str(log.gid[f])): i for i, (p, f) in enumerate(zip(r["pid"], r["first"]))}
        return self.index[k].get((int(pid), str(gid)))

    def ask(self, pid, mid, scope, gid):
        """Address of a run's page, making sure the page gets built."""
        rid = C.run_id(self.look.slug(pid), mid, scope, gid)
        if rid not in self.want:
            i = self.find(pid, mid, scope, gid)
            if i is None:
                return None
            self.want[rid] = i
            self.ids[rid] = [int(pid), mid, scope, str(gid)]
        return f"runs/{rid}.html"

    def ask_run(self, run):
        return self.ask(run["pid"], run["mark"], run["scope"], run["first_gid"])

    def cat(self, mid, scope=REG):
        m = MARK[mid]
        if scope == PO:
            return m.slug + "-playoffs.html" if mid in PLAYOFF_PAGES else m.slug + ".html?scope=playoffs"
        return m.slug + ".html"

    def still(self, log, r, i):
        """Is run i of the full logs active today? (streak_core, "active")"""
        if r["after"][i] >= 0:
            return False
        s = int(log.col("season")[r["last"][i]])
        return s == self.h.season or (log.scope == PO and s == self.h.season - 1 and int(r["pid"][i]) in self.h.now)

    def place_all(self, mid, scope):
        """(lengths sorted down) of every run, once per mark and scope."""
        k = ("L", mid, scope)
        if k not in self.index:
            self.index[k] = np.sort(self.logs[scope].runs(mid)["length"])[::-1]
        return self.index[k]

    def status(self, pid):
        return self.inj.get(BS.normname(self.h.names[pid]))

    def out(self, pid):
        """Not playing now (availability.py): no place on a "right now" list."""
        if not hasattr(self, "_missed"):
            self._missed = A.missed(self.night.log(ALL).df, self.h.season)
        return A.is_out(self._missed.get(int(pid)), self.status(pid))

    # ------------------------------------------------------------------ stories
    def story(self, s, night, pre=""):
        """(headline, sentence, links) for one event of a night."""
        L, n = self.look, s["name"]
        last, d = W.last_name(n), W.date(s["game"]["date"], False)
        g, m = s["game"], s["mark"]
        opp = f'the {L.team(g["opp"], pre, W.nick(g["opp"]))}'
        url = self.ask_run(s)
        who = L.player(s["pid"], pre)
        if s["event"] == "snapped":
            h = f"{W.own(n)} run of {W.noun(m, s['length'])} is over"
            t = f"{who} finished with {W.value(m, g)} against {opp} on {d}. It was {W.rank_phrase(s['place'], s['scope'])}" + (
                ", and the longest active one in the league." if s["was_longest_active"] else ".")
        elif s["event"] == "drought_over":
            b = s["baseline"]
            h = f"{n} gets {W.reach(m)} for the first time in {s['length'] + 1} games"
            t = (f"{who} had {W.value(m, g)} against {opp} on {d}, ending {W.noun(m, s['length'])}. Before those, he got there in "
                 f"{b['hits']} of {b['games']} games.")
        elif s["event"] == "first":
            h = f"{W.own(n)} first career {MARK[m].title[:-1]}"
            t = f"{who} had {g['pts']} points, {g['reb']} rebounds and {g['ast']} assists against {opp} on {d}, in career game No. {s['career_games']:,}."
        else:
            k, team = s["kind"], W.nick(s["team"])
            h = {"sets_record": f"{n} sets the NBA record: ", "own_record": f"{n} breaks his own NBA record: ", "ties_record": f"{n} ties the NBA record: ",
                 "extends_record": f"{n} extends his NBA record: ", "sets_franchise": f"{n} sets a {team} record: ", "ties_franchise": f"{n} ties the {team} record: "}.get(k, f"{n} has ") + W.noun(m, s["length"])
            t = f"{who} had {W.value(m, g)} against {opp} on {d}. " + self.stake(s, night, pre)
        return h, t, [(url, "See every game"), (self.cat(m, s["scope"]), "All-time list")] if url else [(self.cat(m), "All-time list")]

    def stake(self, s, night, pre=""):
        """What a run that grew means, in one or two sentences."""
        p, k, sc, m = s["place"], s["kind"], s["scope"], s["mark"]
        where = {REG: "regular-season ", PO: "playoff ", ALL: ""}[sc]
        ppl = lambda idx, fr=None: W.names([x["name"] for x in S.holders(night, m, sc, idx, fr)])
        nxt = ""
        if p.get("next") and p["tie_in"] <= 12:
            nxt = f" {W.cap(W.count(p['tie_in'], 'more game'))} would tie {ppl(p['next_i'])} at {p['next']:,}."
        if k == "sets_record":
            return f"That is the longest {where}run in NBA history."
        if k in ("extends_record", "own_record"):
            return "He already had the NBA record, and it keeps growing." if k == "extends_record" else "That breaks his own NBA record."
        if k == "ties_record":
            return f"That ties {ppl(p['record_i'])} for the longest {where}run in NBA history."
        t = W.cap("it is " + W.rank_phrase(p, sc)) + "."
        if k in ("ties_franchise", "sets_franchise"):
            fr = s["team_place"]
            held = f", level with {ppl(fr['tied_i'], s['team'])}" if k == "ties_franchise" else f", past {ppl(fr['record_i'], s['team'])} ({fr['record']})"
            return f"That is the longest {where}run in {W.nick(s['team'])} franchise history{held}." + nxt
        if k == "career_long":
            t = f"It is the longest {where}run of his career and {W.rank_phrase(p, sc)}."
        return t + nxt

    def story_html(self, s, night, size=44, pre="", lazy=True):
        h, t, links = self.story(s, night, pre)
        u = links[0][0]
        lk = "".join(f'<a href="{pre}{a}">{b}</a>' for a, b in links)
        return (f'<article class="story">{self.look.face(s["pid"], size, lazy)}<div><h3><a href="{pre}{u}">{esc(h)}</a></h3><p>{t}</p><p class="lk">{lk}</p></div></article>')

    def nights(self):
        """{day: stories} for the last completed nights, each worked out as of that night."""
        if not hasattr(self, "_nights"):
            days = [d for d in self.slate_days if self.got[d] >= self.due.get(d, 0)][-NIGHTS:]
            self._nights = {d: S.pick(S.events(self.h.as_of(d), self.att)) for d in reversed(days)}
        return self._nights


    # ------------------------------------------------------------------ tonight
    def tonight(self):
        """Runs at stake on the next slate: [(game, [chance], [out])]; one run per player."""
        if not self.next_games:
            return []
        if not hasattr(self, "_tonight"):
            ch = S.chances(self.night, self.next_games, self.att)
            seen, by, out = set(), collections.defaultdict(list), collections.defaultdict(list)
            for c in ch:
                if c["pid"] in seen:
                    continue
                seen.add(c["pid"])
                st = self.status(c["pid"])
                c["status"] = st
                (out if st and st[0].lower() == "out" else by)[c["game_id"]].append(c)
            self._tonight = [(g, by[g["id"]], out[g["id"]]) for g in sorted(self.next_games, key=lambda g: (g["tip"], g["id"]))]
        return self._tonight

    def need(self, c):
        """'With 30 points tonight, he would tie X for fourth at N straight games.'"""
        m, sc, when = c["mark"], c["scope"], "tonight" if self.next_day == self.today.isoformat() else f"on {W.weekday(self.next_day)}"
        ppl = lambda idx, fr=None: W.names([x["name"] for x in S.holders(self.night, m, sc, idx, fr)])
        if c["kind"] == "drought":
            b = c["baseline"]
            at = f" ({b['attempts']} attempts in them)" if b.get("attempts") else ""
            return (f"{W.cap(W.reach(m))} would end {W.noun(m, c['length'])}{at}. Before them he got there in {b['hits']} of {b['games']}. "
                    f"Minutes a game: {b['minutes']} before, {b['minutes_now']} now.")
        p, n, k = c["after"]["place"], c["length"] + 1, c["kind"]
        lead = f"With {W.reach(m)} {when}, {W.last_name(c['name'])} would "
        if k == "sets_record":
            return lead + f"set the NBA record at {n:,} straight games."
        if k == "ties_record":
            return lead + f"tie {ppl(p['record_i'])} for the NBA record at {n:,} straight games."
        if k in ("extends_record", "own_record"):
            return lead + f"extend his own NBA record to {n:,} straight games." if k == "extends_record" else lead + f"break his own NBA record with {n:,} straight games."
        if k in ("ties_franchise", "sets_franchise"):
            fr = c["after"]["team_place"]
            return lead + (f"tie {ppl(fr['tied_i'], c['team'])} for" if k == "ties_franchise" else "set") + f" the {W.nick(c['team'])} franchise record at {n:,} straight games."
        if p["tied"]:
            return lead + f"tie {ppl(p['tied_i'])} for {W.ordinal(p['rank'])} all-time at {n:,} straight games."
        t = lead + f"make it {n:,} straight games, {W.ordinal(p['rank'])} all-time."
        if p.get("next"):
            t += f" Next up: {ppl(p['next_i'])} at {p['next']:,}."
        return t

    def chance_html(self, c, pre="", size=40):
        st = c.get("status")
        pill = f' <span class="pill warn">{esc(st[0])} as of {W.date(st[2], False)}</span>' if st and st[0].lower() in ("questionable", "doubtful", "probable") else ""
        u = self.ask_run(c)
        return (f'<article class="story">{self.look.face(c["pid"], size)}<div><h3>{self.look.player(c["pid"], pre)}{pill}</h3>'
                f'<p>{esc(self.need(c))}</p><p class="lk"><a href="{pre}{u}">See every game</a><a href="{pre}{self.cat(c["mark"], c["scope"])}">All-time list</a></p></div></article>')

    def tip(self, g):
        t = datetime.datetime.fromisoformat(g["tip"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        return f"{t.hour % 12 or 12}:{t.minute:02d} {'a.m.' if t.hour < 12 else 'p.m.'} ET"

    def game_html(self, g, runs, out, most=3, pre=""):
        if not runs and not out:
            return ""
        L = self.look
        h = (f'<h3>{L.logo(g["away"])} {L.team(g["away"], pre, W.nick(g["away"]))} at {L.logo(g["home"])} {L.team(g["home"], pre, W.nick(g["home"]))}'
             f'<span class="tip">{self.tip(g)}</span></h3>')
        top = "".join(self.chance_html(c, pre) for c in runs[:most])
        rest = runs[most:]
        if rest:
            top += f'<details class="out"><summary>{W.cap(W.count(len(rest), "more run"))} in this game</summary>{"".join(self.chance_html(c, pre) for c in rest)}</details>'
        if out:
            top += '<p class="out">Out: ' + "; ".join(f'{L.player(c["pid"], pre)}, {esc(W.noun(c["mark"], c["length"]))} (listed {W.date(c["status"][2], False)}). The run waits for him' for c in out) + ".</p>"
        return f'<article class="game" data-tip="{g["tip"]}">{h}{top}</article>'

    # ------------------------------------------------------------------ picks
    def picks(self):
        """Settle every open question from the box scores, then ask up to three for the next
        slate. Settling again gives the same answer, or the corrected one."""
        data = saved("picks.json", {"picks": []})
        keep, final = [], set(self.df.loc[self.df["season"] == self.h.season, "gameId"])
        when = {g["id"].lstrip("0"): g["date"] for g in self.schedule}
        cur = self.df[self.df["season"] == self.h.season].set_index(["gameId", "personId"])
        for p in data["picks"]:
            gid = p["game"].lstrip("0")
            p.pop("r", None)
            p["a"] = ""
            last = W.last_name(self.h.names.get(p["pid"], p["name"]))
            if gid in final:
                if (gid, p["pid"]) not in cur.index:
                    p["r"], p["a"] = "v", f"{last} did not play, so it does not count."
                else:
                    row = cur.loc[(gid, p["pid"])]
                    line = {k: int(row[c]) for c, (k, _, _) in W.STAT.items()}
                    v = {c: np.array([row[c]]) for c in C.STAT_COLS}
                    hit, unk = MARK[p["mark"]].evaluate(v, {c: np.array([bool(row["k_" + c])]) for c in C.STAT_COLS})
                    p["r"] = "v" if unk[0] else "c" if hit[0] else "e"
                    p["a"] = f"{last} had {W.value(p['mark'], line)}."
            elif when.get(gid, p["day"]) != p["day"]:
                p["r"], p["a"] = "v", "The game was moved, so it does not count."
            elif p["day"] <= (self.today - datetime.timedelta(days=3)).isoformat() and self.through > p["day"]:
                p["r"], p["a"] = "v", "The game was not played, so it does not count."
            if p["day"] >= (self.today - datetime.timedelta(days=30)).isoformat():
                keep.append(p)
        known = {p["id"] for p in keep}
        new = []
        if self.next_games and self.features["picks"]:
            pool = []
            for g, runs, _ in self.tonight():
                for c in runs:
                    if c.get("status") and c["status"][0].lower() in ("out", "doubtful"):
                        continue
                    log = self.night.log(c["scope"])
                    hit, _ = log.evaluate_cached(c["mark"])
                    f, l, _a = c["pos"]
                    lo = max(l - 9, int(np.searchsorted(log.group, log.group[l])))
                    last10 = (int(hit[lo:l + 1].sum()), l + 1 - lo)
                    season = (log.group == log.group[l]) & (log.col("season") == self.h.season)
                    rate = float(hit[season].mean()) if season.sum() >= 10 else None
                    if rate is None or not 0.25 <= rate <= 0.90:      # a near-certain question is no question
                        continue
                    pool.append((c["tier"], abs(rate - 0.6), c, g, last10, (int(hit[season].sum()), int(season.sum()))))
            pool.sort(key=lambda x: (x[0], x[1], x[2]["name"]))
            games, fams = set(), set()
            for strict in (True, False):
                for t, _, c, g, l10, sea in pool:
                    pid_ = f"{g['id']}-{c['pid']}-{c['mark']}"
                    if len(new) == 3 or any(x[0]["id"] == pid_ for x in new) or any(x[0]["pid"] == c["pid"] for x in new):
                        continue
                    if strict and (g["id"] in games or MARK[c["mark"]].family in fams):
                        continue
                    games.add(g["id"]); fams.add(MARK[c["mark"]].family)
                    new.append(({"id": pid_, "game": g["id"], "day": self.next_day, "pid": c["pid"], "name": c["name"], "mark": c["mark"],
                                 "q": f"{c['name']}: {W.noun(c['mark'], c['length'])} before the game."}, c, g, l10, sea))
        for x in new:
            if x[0]["id"] not in known:
                keep.append(dict(x[0], a=""))
        # A question already asked for this slate stays, even if the order changed since.
        save("picks.json", {"through": self.through, "picks": sorted(keep, key=lambda p: (p["day"], p["id"]))})
        return new

    def picks_html(self, new):
        if not new:
            return ""
        out = []
        for p, c, g, l10, sea in new:
            m = MARK[c["mark"]]
            q = (f"{W.cap(W.reach(c['mark']))} or not?" if m.threshold != 1 else f"{W.cap(W.reach(c['mark']))}?") if m.kind == "streak" else f"Does he stay {'without' if m.threshold == 1 or m.combo else 'under'} {W.reach(c['mark'])}?"
            did = "got there" if m.kind == "streak" else "stayed short"
            out.append(f'<article class="pick" data-id="{p["id"]}" data-lock="{g["tip"]}" data-tip="{g["tip"]}"><div class="hd">{self.look.face(c["pid"], 44)}<div><h3>{self.look.player(c["pid"])}</h3>'
                       f'<span class="dim">vs. {esc(W.nick(c["opp"]))}, <span class="tip">{self.tip(g)}</span></span></div></div>'
                       f'<p><b>{esc(W.cap(W.noun(c["mark"], c["length"])))}.</b> He {did} in {l10[0]} of his last {l10[1]} and {sea[0]} of {sea[1]} this season.</p>'
                       f'<div class="two" role="group" aria-label="{esc(c["name"])}: {esc(q)}"><button type="button" data-v="c" aria-pressed="false">Continues</button><button type="button" data-v="e" aria-pressed="false">Ends</button></div>'
                       f'<p class="say" aria-live="polite">Open until tip-off.</p></article>')
        return section("Will it continue?", f'<p class="sum">Does the run survive {"tonight" if self.next_day == self.today.isoformat() else "the next game"}? Pick, then come back for the result.</p>'
                       f'<div class="picks" id="picks">{"".join(out)}</div><div class="past" id="past" hidden></div>', sid="continue")


    # ------------------------------------------------------------------ tables
    def board(self, mid, scope):
        """Top rows of a mark and scope: ranks first, over every run, then the cut."""
        k = ("B", mid, scope)
        if k in self.index:
            return self.index[k]
        log = self.logs[scope]
        r = log.runs(mid)
        L = r["length"]
        order = np.lexsort((log.date[r["first"]] if len(L) else L, -L))
        desc = self.place_all(mid, scope)
        rows, one, seen = [], [], set()
        for i in order:
            if len(rows) >= TOP_BOARD and len(one) >= TOP_BOARD:
                break
            if L[i] < 2 and len(rows) >= 10:
                break
            pid = int(r["pid"][i])
            row = {"i": int(i), "rank": C.rank_of(int(L[i]), desc), "pid": pid, "length": int(L[i]), "first": log.date[r["first"][i]],
                   "last": log.date[r["last"][i]], "gid": str(log.gid[r["first"][i]]), "open": self.still(log, r, i),
                   "cut": bool(r["cut_before"][i] or r["cut_after"][i]), "teams": self.teams_then(log, r["first"][i], r["last"][i])}
            if len(rows) < TOP_BOARD:
                rows.append(row)
            if pid not in seen:
                seen.add(pid)
                one.append(dict(row))
        pos = BS.competition_positions([x["length"] for x in one])
        for x, p in zip(one, pos):
            x["rank"] = p
        self.index[k] = (rows, one[:TOP_BOARD])
        return self.index[k]

    def teams_then(self, log, f, l):
        """Clubs during the run, named as they were then: [(name, franchise page)]."""
        t, fr = log.col("team_disp")[f:l + 1], log.franchise[f:l + 1]
        y = log.col("season")[f:l + 1]
        out = {}
        for a, b, c in zip(t, fr, y):
            out.setdefault(a, (a, team_slug(b) if b in CLUBS else "", logo_file(a, int(c))))
        return list(out.values())

    def clubs(self, teams, pre="", size=22, most=9):
        """Logos and names of a run's clubs. A club that folded has no page to link to."""
        name = lambda a, s: f'<a href="{pre}teams/{s}.html">{esc(a)}</a>' if s else esc(a)
        pic = lambda f: f'<img class="l" src="{HS}teams/logos/{f}" alt="" width="{size}" height="{size}" style="--s:{size}px" loading="lazy" decoding="async">' if f else ""
        return '<span class="cl">' + "".join(f"<span>{pic(f)}{name(a, s)}</span>" for a, s, f in teams[:most]) + "</span>"

    def dates(self, x):
        return f"{W.date(x['first'])} to {'now' if x['open'] else W.date(x['last'])}"

    def row_html(self, x, mid, scope, pre="", linked=True):
        u = self.ask(x["pid"], mid, scope, x["gid"]) if linked else None
        n = ("at least " if x["cut"] else "") + f"{x['length']:,}"
        return (f'<tr{" class=me" if x["open"] else ""}><td class="num dim">{x["rank"]}</td><td class="p">{self.look.who(x["pid"], pre, self.dates(x))}</td>'
                f'<td class="a num v">{f"<a class=box href={pre}{u}>{n}</a>" if u else n}</td><td class="x">{self.dates(x)}{", still going" if x["open"] else ""}</td><td class="x">{self.clubs(x["teams"], pre)}</td></tr>')

    def board_json(self, mid):
        out = {}
        for sc in C.SCOPES:
            rows, one = self.board(mid, sc)

            def pack(x):
                s = self.look.slug(x["pid"]) + ".html"
                rid = C.run_id(self.look.slug(x["pid"]), mid, sc, x["gid"])
                return [x["rank"], self.h.names[x["pid"]], "players/" + s if s in self.look.pages else 0, x["length"], self.dates(x),
                        x["teams"], f"runs/{rid}.html" if rid in self.want else 0, int(x["open"]), int(x["cut"]), self.look.hs.get(x["pid"], 0)]
            out[sc] = {"rows": [pack(x) for x in rows], "one": [pack(x) for x in one]}
        return out

    def leader(self, mid, scope=REG):
        """(longest active run as facts, its place, others level with it) or None. Same order
        everywhere: of equal runs, the one that began first."""
        log = self.night.log(scope)
        r, a = log.runs(mid), self.night.active(mid, scope)
        if not len(a):
            return None
        a = sorted(a, key=lambda i: (-r["length"][i], log.date[r["first"][i]], self.h.names[int(r["pid"][i])]))
        level = [i for i in a if r["length"][i] == r["length"][a[0]]]
        run = S.run_facts(self.night, mid, scope, a[0])
        return run, self.night.place(mid, scope, run["length"], run["first_gid"], run["pid"]), [int(r["pid"][i]) for i in level[1:]]

    def gaps(self, mid):
        """How many appearances since the stat was first kept have it missing, and when."""
        m, df = MARK[mid], self.df
        if not hasattr(self, "_gaps"):
            self._gaps = {}
        k = tuple(m.stats)
        if k not in self._gaps:
            un, seas = np.zeros(len(df), bool), df["season"].to_numpy()
            for s in m.stats:
                if s in ("steals", "blocks") and m.combo:
                    continue
                un |= ~df["k_" + s].to_numpy() & (seas >= max(C.SINCE[s], 1946))
            g = df.loc[un, "gameId"].nunique()
            self._gaps[k] = (g, int(seas[un].min()) if g else None, int(seas[un].max()) if g else None)
        return self._gaps[k]

    def method(self, mid, scope=REG):
        m = MARK[mid]
        kept = {"steals": "1973-74", "blocks": "1973-74", "threePointersMade": "1979-80", "reboundsTotal": "1950-51"}
        since = next((kept[s] for s in m.stats if s in kept and not m.combo), None)
        g, a, b = self.gaps(mid)
        bits = []
        if m.kind == "streak":
            bits.append(f"A run counts consecutive games he played in which he {W.did(mid)}. Exactly {W.reach(mid)} counts." if not m.combo else f"A run counts consecutive games he played in which he {W.did(mid)}.")
        else:
            bits.append(f"A drought counts consecutive games he played in which he {W.did(mid)}." + ("" if m.combo or m.threshold == 1 else f" A game with exactly {W.reach(mid)} ends it."))
        bits.append("Games he missed change nothing. A minute on the floor is a game played.")
        if m.combo == "triple_double":
            bits.append("Triple-doubles with steals or blocks count from 1973-74, when the NBA began to keep them.")
        bits.append((f"The NBA has kept {W.STAT[m.stat][2]} since {since}. " if since else "") + (
            f"{g:,} games between {C.season_label(a)} and {C.season_label(b)} have no {'complete box score' if m.combo else W.STAT[m.stat][2] + ' on file' if m.stat else 'complete line'}: a run stops there and is marked “at least.”" if g else "Every game on file has this stat."))
        bits.append("Play-in games and the NBA Cup final are in no total. Other NBA Cup games count as regular season.")
        return "".join(f"<li>{x}</li>" for x in bits)

    def sections(self, pid):
        """[address, words] of the player's pages in other sections (config/section-links.json)."""
        if not hasattr(self, "_links"):
            self._links = saved("../config/section-links.json", {"players": {}})["players"]
        r, name = self._links.get(str(pid)) or (0, 0, 0), W.last_name(self.h.names[pid])
        to = [(f"/player/{r[0]}/", f"{W.own(name)} career, all in one page"), (f"/milestones/players/{r[1]}/", f"{W.own(name)} milestones"), (f"/matchups/p/{r[2]}.html", f"Who guards {name}")]
        return [["https://hoopsmatic.com" + h, t] for (h, t), x in zip(to, r) if x]

    def onward(self, mid, scope, pid, rv, pre):
        """The end of a run's page: the next runs on the list, then the same player elsewhere. Inside
        nav.next, which build_sitemap.py leaves out, so a neighbor's change moves no date."""
        k, slug = rv.index(None), self.look.slug(pid) + ".html"
        up, down = next((x for x in reversed(rv[:k]) if x["url"]), None), next((x for x in rv[k + 1:] if x["url"]), None)
        row = lambda x, lab: f'<a class="to" href="{pre}{x["url"]}">{self.look.face(x["pid"], 44)}<span><small>{lab}</small>{esc(self.h.names[x["pid"]])}, {x["length"]:,} games</span></a>' if x else ""
        m = MARK[mid]
        own = ([[f"{pre}players/{slug}", f"All of {W.own(W.last_name(self.h.names[pid]))} streaks and droughts"]] if slug in self.look.pages else []) + self.sections(pid)
        return (f'<nav class="next" aria-label="Next runs and pages"><h2>Next on the list</h2><div class="tos">{row(up, "Next one up")}{row(down, "Next one down")}</div>'
                f'<p class="links"><a href="{pre}{self.cat(mid, scope)}">{esc(W.cap(m.title))}: the all-time list</a>{"".join(f"<a href={chr(34)}{h}{chr(34)}>{esc(t)}</a>" for h, t in own)}</p></nav>')

    def how(self, mid, pre=""):
        return f'<details class="how"><summary>How this is counted</summary><ul>{self.method(mid)}</ul><p><a href="{pre}how-it-works.html">All the rules</a></p></details>'


    # ------------------------------------------------------------------ record page
    def category(self, mid, scope=REG):
        m = MARK[mid]
        path = self.cat(mid, scope)
        rows, one = self.board(mid, scope)
        if not rows:
            return
        sc_word = {REG: "regular-season ", PO: "playoff "}[scope]
        top = [x for x in rows if x["rank"] == 1]
        x0, n = top[0], rows[0]["length"]
        name = lambda x: self.h.names[x["pid"]]
        T = m.title
        drought = m.kind == "drought"
        if scope == PO:
            tt = T.replace(" games", " playoff games", 1) if " games" in T else T.replace("games ", "playoff games ", 1) if T.startswith("games ") else T + " in the playoffs"
        else:
            tt = T
        h1 = f"Most consecutive {tt} in NBA history"
        link = lambda x, t: f'<a href="{self.ask(x["pid"], mid, scope, x["gid"])}">{t}</a>'
        if len(top) == 1:
            ans = f'{self.look.player(x0["pid"])} {W.did(mid)} in {link(x0, f"{n:,} straight {sc_word}games")}, from {W.date(x0["first"])} to {"today, and it is still going" if x0["open"] else W.date(x0["last"])}. That is the longest such run in NBA history.'
        else:
            ans = f'{W.cap(W.number(len(top)))} runs share the record at {n:,} straight {sc_word}games: ' + "; ".join(f'{self.look.player(x["pid"])} ({link(x, self.dates(x))})' for x in top[:6]) + (f" and {len(top) - 6} more" if len(top) > 6 else "") + "."
        ld = self.leader(mid, scope)
        act = ""
        if ld and ld[0]["length"] >= 2:
            run, p, level = ld
            also = f" {W.names([self.h.names[q] for q in level])} {'is' if len(level) == 1 else 'are'} level with him." if level else ""
            u = self.ask_run(run)
            if p["rank"] == 1 and not p["tied"]:
                dist = "He holds the record."
            else:
                tie, go = C.games_to(p["record"], run["length"])
                dist = f"He needs {tie:,} more to tie the record and {go:,} to break it." if tie else "He is level with the record: one more breaks it."
            act = self.holder_card("The longest one going", [run["pid"]], run["length"], f"Since {W.date(run['first'])}", self.run_clubs(run, mid, scope), u,
                                   f"{W.cap(W.rank_phrase(p, scope))}. {dist}{esc(also)}",
                                   f'<button type="button" data-follow="mark:{mid}" data-name="{esc(W.cap(T))}" data-say="Follow this record">Follow this record</button>'
                                   f'<a href="compare.html?a={C.run_id(self.look.slug(run["pid"]), mid, scope, run["first_gid"])}&amp;b={C.run_id(self.look.slug(x0["pid"]), mid, scope, x0["gid"])}" rel="nofollow">Compare with the record</a>', n)
        rec_card = self.holder_card("The record", list(dict.fromkeys(x["pid"] for x in top)), n, self.dates(x0) if len(top) == 1 else f"{W.cap(W.number(len(top)))} runs, listed below", self.clubs(x0["teams"]) if len(top) == 1 else "",
                                    self.ask(x0["pid"], mid, scope, x0["gid"]) if len(top) == 1 else "#board", "", f'<a href="active-streaks.html?mark={mid}{"" if scope == REG else "&amp;scope=" + scope}" rel="nofollow">All active runs</a>' if not drought else "", 0)
        act = f'<div class="duo">{rec_card}{act}</div>'
        body_rows = "".join(self.row_html(x, mid, scope) for x in rows[:TOP_PAGES])
        scopes = "".join(f'<a href="{path if s == scope else "?scope=" + s}" data-scope-link="{s}"{" aria-current=true" if s == scope else ""} rel="nofollow">{esc(t)}</a>' for s, t in ((REG, "Regular season"), (PO, "Playoffs"), (ALL, "Both together")))
        table = (f'<section><h2>All-time list</h2><div class="chips">{scopes}</div><p class="tog"><button type="button" id="b-one" aria-pressed="false">One per player</button>'
                 f'<button type="button" id="b-all">Show the top 100</button></p>'
                 f'<table class="t" id="board" data-scope="{scope}" data-src="data/boards/{mid}.json" style="margin-top:12px"><thead><tr><th>Rank</th><th>Player</th><th class="a">Games</th><th class="x">Dates</th><th class="x">Team</th></tr></thead><tbody>{body_rows}</tbody></table>'
                 f'<p class="note" id="board-say" aria-live="polite"></p><p class="note">Tap a number for every game of the run. A player can be listed more than once. Blue rows are still going.'
                 + (" Every player is listed, so the longest runs belong to big men and specialists who rarely tried for it." if drought else "") + '</p></section>')
        best = self.best_games(mid, scope, x0)
        news = []
        for d, st in self.nights().items():
            news += [(d, s) for s in st if s["mark"] == mid and s["scope"] == scope]
        news_html = section("Changed in the last week", "".join(f'<div class="side" style="margin-top:0;border-top:0">{self.story_html(s, self.h.as_of(d))}</div>' for d, s in news[:3])) if news else ""
        rel = [r for r in RELATED.get(mid, []) if r in MARK] or [q.id for q in C.MARKS if q.family == m.family and q.kind == m.kind and q.id != mid][:4]
        rl = "".join(f'<a href="{self.cat(r)}">{esc(W.cap(MARK[r].title))}</a>' for r in rel)
        if scope == REG and mid in PLAYOFF_PAGES:
            rl = f'<a href="{self.cat(mid, PO)}">{esc(W.cap(T))} in the playoffs</a>' + rl
        if scope == PO:
            rl = f'<a href="{self.cat(mid)}">{esc(W.cap(T))} in the regular season</a>' + rl
        body = f'<h1>{esc(h1)}</h1><p class="sum">{ans}</p><p class="stamp">{self.coverage()}</p><!--bar-->{act}{table}{best}{news_html}<section><h2>Related records</h2><p class="chips">{rl}</p></section>{self.how(mid)}'
        who = W.names([name(x) for x in top])
        title = f"{h1} | HoopsMatic"
        desc = (f"{who} {'holds' if len(top) == 1 else 'share'} the record: {n:,} straight {sc_word}games ({W.era_teams(x0['first'], x0['last'])}). The top 100, every game of each run"
                + (f", and the longest active one: {name(ld[0])}, {ld[0]['length']}." if ld and ld[0]["length"] >= 2 else "."))
        share = (f"Through {W.date(self.through)}: {W.sentence(who if len(top) == 1 else name(x0), mid, n, scope)}, the longest such run in NBA history.", path)
        card = {"name": name(x0), "face": self.look.hs.get(x0["pid"], ""), "big": f"{n:,}", "label": "straight " + T if not T.startswith("games") else "straight " + T,
                "line": f"The longest {sc_word}run in NBA history", "day": "Through " + W.date(self.through)}
        write(path, self.look.page(path, title, desc, body, "droughts" if drought else "records", [("droughts.html", "Droughts") if drought else ("records.html", "Records"), (path, W.cap(tt))],
                                   noindex=mid not in INDEXED, share=share, card=card))

    def holder_card(self, title, pids, n, dates, clubs, url, text, acts, of):
        """One half of the pair at the top of a record page: who, how many, when and for whom."""
        faces = "".join(self.look.face(p, 84 if len(pids) == 1 else 60, False) for p in pids[:3])
        who = W.names([self.h.names[p] for p in pids])
        who = self.look.player(pids[0]) if len(pids) == 1 else esc(W.cap(who))
        bar_ = f'<span class="track" role="img" aria-label="{100 * n / of:.0f}% of the record"><i style="width:{100 * n / of:.1f}%"></i></span>' if of else ""
        return (f'<article class="hold"><h2>{title}</h2><div class="hb"><span class="fs">{faces}</span><div><p class="nm">{who}</p><p class="dim">{dates}</p>{clubs}</div>'
                f'<a class="n num" href="{url}" aria-label="{n} games: see every one">{n:,}</a></div>{bar_}{f"<p>{text}</p>" if text else ""}{f"<p class=acts>{acts}</p>" if acts else ""}</article>')

    def run_clubs(self, run, mid, scope):
        log = self.logs[scope]
        i = self.find(run["pid"], mid, scope, run["first_gid"])
        r = log.runs(mid)
        return self.clubs(self.teams_then(log, r["first"][i], r["last"][i])) if i is not None else ""

    def best_games(self, mid, scope, x):
        """The record run in short: first game, best, closest call and the game that ended it."""
        log = self.logs[scope]
        r = log.runs(mid)
        f, l, a = int(r["first"][x["i"]]), int(r["last"][x["i"]]), int(r["after"][x["i"]])
        m, pick = MARK[mid], [("First game", f)]
        if m.stat and m.kind == "streak" and l > f:
            v = log.v[m.stat][f:l + 1]
            pick += [("Best game", f + int(v.argmax())), ("Closest call", f + int(v.argmin()))]
        pick.append(("Last game", l))
        if a >= 0 and not r["cut_after"][x["i"]]:
            pick.append(("The game that ended it", a))
        tr = "".join(f'<tr{" class=out" if i == a else ""}><td class="p">{t}</td><td>{W.date(log.date[i])}<span class="s only">vs. {esc(self.opp(log, i))}</span></td><td class="x">{self.opp_html(log, i)}</td><td class="a num v">{esc(W.stat_short(mid, S.line_of(log, i)))}</td><td>{self.box(log, i)}</td></tr>' for t, i in pick)
        n = W.own(self.h.names[x["pid"]])
        return (f'<section><h2>{esc(n)} {x["length"]:,}, game by game</h2><table class="t"><thead><tr><th>Game</th><th>Date</th><th class="x">Opponent</th><th class="a">{"PTS-REB-AST" if m.combo else esc(W.cap(W.STAT[m.stat][2]))}</th><th><span class="sr">Box score</span></th></tr></thead><tbody>{tr}</tbody></table>'
                f'<a class="more" href="{self.ask(x["pid"], mid, scope, x["gid"])}">See all {x["length"]:,} games</a></section>')

    def opp(self, log, i):
        """Opponent's nickname as it was then: SuperSonics, not Thunder."""
        return W.nick(log.col("team_disp_opp")[i]) or "Unknown"

    def opp_html(self, log, i, size=22):
        return f'<span class="cl"><span>{self.look.logo(log.col("team_disp_opp")[i], size, int(log.col("season")[i]))}{"vs." if log.col("home")[i] == 1 else "at" if log.col("home")[i] == 0 else "vs."} {esc(self.opp(log, i))}</span></span>'

    def box(self, log, i, pre=""):
        return f'<a class="box" href="{pre}{game_page(log.gid[i])}">Box score</a>'

    # ------------------------------------------------------------------ run page
    def run_page(self, rid, i):
        pid, mid, scope, gid = self.ids[rid]
        m, log = MARK[mid], self.logs[scope]
        r = log.runs(mid)
        f, l, a, b = (int(r[k][i]) for k in ("first", "last", "after", "before"))
        n, name, last = l - f + 1, self.h.names[pid], W.last_name(self.h.names[pid])
        open_ = self.still(log, r, i)
        desc_l = self.place_all(mid, scope)
        rank = C.rank_of(n, desc_l)
        tied = int((desc_l == n).sum()) - 1
        place = {"rank": rank, "tied": tied}
        pre = "../"
        cut = bool(r["cut_before"][i] or r["cut_after"][i])
        said = W.sentence(name, mid, n, scope)
        if cut:
            said = said.replace(" in ", " in at least ", 1) if " at least " not in said else said
        h1 = said
        vals = log.v[m.stat][f:l + 1].astype(int) if m.stat else None
        # ---- the log: [id, day, date, opponent, result, minutes, line, stat, box score?]
        gids, days, mins, own_t = log.gid[f:l + 1], log.date[f:l + 1], log.col("mins")[f:l + 1], log.col("playerteamId")[f:l + 1]
        stats = {k: log.v[c][f:l + 1].astype(int) for c, (k, _, _) in W.STAT.items()}
        known = {k: log.known[c][f:l + 1] for c, (k, _, _) in W.STAT.items()}

        def game(j):
            k = j - f
            inside = 0 <= k < n
            row = S.line_of(log, j)
            kn = {kk: (known[kk][k] if inside else bool(log.known[c][j])) for c, (kk, _, _) in W.STAT.items()}
            line = ", ".join(f"{row[q] if kn[q] else '?'} {q if q != 'tpm' else '3PM'}" for q in ("pts", "reb", "ast", "stl", "blk", "tpm") if kn[q] or q in ("reb", "ast"))
            sc = (int(log.col("own")[j]), int(log.col("opp")[j]))
            sc = sc if min(sc) > 0 and sc[0] != sc[1] else None
            where = "at " if log.col("home")[j] == 0 else "vs. "
            return [str(log.gid[j]).zfill(10), log.date[j], W.date(log.date[j]), where + self.opp(log, j), (("W " if sc[0] > sc[1] else "L ") + f"{sc[0]}-{sc[1]}") if sc else "",
                    round(float(log.col("mins")[j])) if log.col("mins")[j] >= 1 else ("under 1" if log.col("mins")[j] > 0 else ""), line, W.stat_short(mid, row),
                    logo_file(log.col("team_disp_opp")[j], int(log.col("season")[j]))]
        games = [game(j) for j in range(f, l + 1)]

        peak = max(1, int(vals.max()) if m.stat else 1)

        def tr(g, k, cls=""):
            pic = f'<img class="l" src="{HS}teams/logos/{g[8]}" alt="" width="22" height="22" style="--s:22px" loading="lazy" decoding="async">' if g[8] else ""
            res = f'<span class="{"up" if g[4][0] == "W" else "down"}">{g[4]}</span>' if g[4] else "—"
            share_ = f' style="--b:{100 * min(1, int(g[7]) / peak):.0f}%"' if m.stat and m.threshold > 1 else ""
            return (f'<tr{f" class={cls!r}" if cls else ""}><td class="num dim">{k}</td><td><span class="cl"><span>{pic}<span>{g[2]}<span class="s only">{esc(g[3])}{", " + g[4] if g[4] else ""}</span></span></span></span></td><td class="x">{esc(g[3])}</td>'
                    f'<td class="x num">{res}</td><td class="a num x">{g[5] if g[5] != "" else "—"}</td><td class="a num hit"{share_}>{esc(g[7])}</td><td class="x num">{esc(g[6])}</td><td><a class="box" href="{pre}games/{g[0]}.html">Box score</a></td></tr>')
        show = 60
        cut_row = max(0, n - show)
        older = f'<button type="button" id="older" data-from="{cut_row}">Show {min(50, cut_row)} older games</button>' if cut_row else ""
        rows = "".join(tr(games[k], k + 1) for k in range(n - 1, cut_row - 1, -1))
        after = tr(game(a), "End", "out") if a >= 0 and not r["cut_after"][i] else tr(game(a), "?", "edge") if a >= 0 else ""
        before = tr(game(b), "Before", "start edge") if b >= 0 else '<tr class="start edge"><td></td><td colspan="7">His first game on file</td></tr>'
        # ---- facts
        facts = []
        on = lambda k: f'{W.date(days[k])} {"at" if log.col("home")[f + k] == 0 else "vs."} {self.opp(log, f + k)}'
        if m.stat and m.kind == "streak":
            exact = int((vals == m.threshold).sum())
            facts = [("Average", f"{vals.mean():.1f}", W.STAT[m.stat][2]), ("Best game", vals.max(), on(int(vals.argmax()))),
                     ("Closest call", vals.min(), on(int(vals.argmin()))), (f"Exactly {m.threshold}", exact, "game" if exact == 1 else "games")]
        elif m.stat:
            facts = [("Average", f"{vals.mean():.1f}", W.STAT[m.stat][2]), ("Most in the run", vals.max(), on(int(vals.argmax())))]
            facts.append(("Minutes a game", f"{mins[mins > 0].mean():.1f}" if (mins > 0).any() else "—", "during it"))
            if m.stat == "threePointersMade":
                at = [self.att.get((str(g), pid)) for g in gids]
                if None not in at:
                    facts.append(("Threes tried", sum(at), f"{sum(1 for z in at if not z)} games with none"))
        else:
            facts = [("Points", f"{stats['pts'].mean():.1f}", "a game"), ("Rebounds", f"{stats['reb'].mean():.1f}", "a game"), ("Assists", f"{stats['ast'].mean():.1f}", "a game")]
        end_txt = ""
        if open_:
            g = self.next_by_team.get(log.col("franchise")[l] if scope != PO else None)
            facts.append(("Next game", W.date(g["date"], False) if g else "—", ("vs. " + W.nick(g["away"] if g["home"] == log.col("franchise")[l] else g["home"])) if g else "not scheduled"))
        elif a >= 0 and not r["cut_after"][i]:
            ln = S.line_of(log, a)
            end_txt = f"{W.value(mid, ln)} vs. {self.opp(log, a)}, {W.date(log.date[a])}"
            facts.append(("Ended by", W.stat_short(mid, ln), f"vs. {self.opp(log, a)}, {W.date(log.date[a])}"))
        else:
            facts.append(("Last game", "", W.date(log.date[l])))
        fx = "".join(f"<div><dt>{esc(t)}</dt><dd><b>{v}</b>{esc(s)}</dd></div>" for t, v, s in facts)
        # ---- sentence under the title
        teams = self.teams_then(log, f, l)
        parts = []
        if len(teams) > 1:
            t_arr = log.col("team_disp")[f:l + 1]
            seg = [[t_arr[0], 1]]
            for t in t_arr[1:]:
                if t == seg[-1][0]:
                    seg[-1][1] += 1
                else:
                    seg.append([t, 1])
            parts.append("By team: " + ", ".join(f"{t} {c}" for t, c in seg) + ".")
        lead = f'From {W.date(days[0])} to {"today" if open_ else W.date(days[-1])}.'
        lead += f" It is {W.rank_phrase(place, scope)}" + (" and it is still going." if open_ else ".") if rank <= 1000 else (" It is still going." if open_ else "")
        if end_txt and m.kind == "streak":
            lead += f" It ended with {esc(W.value(mid, S.line_of(log, a)))} against the {esc(self.opp(log, a))} on {W.date(log.date[a])}."
        elif end_txt:
            lead += f" It ended when he had {esc(W.value(mid, S.line_of(log, a)))} against the {esc(self.opp(log, a))} on {W.date(log.date[a])}."
        if cut:
            lead += " The box score next to this run is missing the stat, so the real run may be longer."
        # ---- rivals: nearest runs above and below
        rv = self.rivals(mid, scope, pid, gid, n)
        rec = max(int(desc_l[0]), n)
        seen_ = []
        for x in rv:
            me = x is None
            L_, pid_, rk = (n, pid, rank) if me else (x["length"], x["pid"], x["rank"])
            era = W.era_teams(days[0], days[-1]) if me else W.era_teams(x["first"], x["last"])
            num_ = f"{L_:,}" if me or not x["url"] else f'<a href="{pre}{x["url"]}">{L_:,}</a>'
            cmp_ = "" if me or not x["url"] else f'<a class="box" rel="nofollow" href="{pre}compare.html?a={rid}&amp;b={x["id"]}">Compare</a>'
            seen_.append(f'<li{" class=me" if me else ""}><span class="num dim">{rk:,}</span>{self.look.face(pid_, 36)}<span class="who"><span class="nm">{esc(name) if me else self.look.player(pid_, pre)}</span><span class="sub">{era}</span></span>'
                         f'<span class="track"><i style="width:{100 * L_ / rec:.1f}%"></i></span><span class="v num">{num_}</span><span class="go2">{cmp_}</span></li>')
        rivals = (f'<section><h2>Closest runs in history</h2><ol class="ladder">{"".join(seen_)}</ol>'
                  f'<a class="more" href="{pre}{self.cat(mid, scope)}">{esc(W.cap(m.title))}: the all-time list</a></section>')
        cmpb = next((x for x in rv if x and x["url"]), None)
        acts = (f'<p class="acts"><button type="button" data-follow="run:{rid}" data-name="{esc(name)}: {esc(W.noun(mid, n))}" data-say="Follow this run">Follow this run</button>' if open_ else '<p class="acts">') + \
               (f'<a href="{pre}compare.html?a={rid}&amp;b={cmpb["id"]}" rel="nofollow">Compare with {esc(self.h.names[cmpb["pid"]])}</a>' if cmpb else "") + '</p>'
        label = "PTS-REB-AST" if m.combo else W.cap(W.STAT[m.stat][2])
        logt = (f'<section><h2>Every game</h2><p class="note">Newest first. The red row is the game that ended the run.</p>'
                f'<table class="t" id="log" style="margin-top:10px"><thead><tr><th>No.</th><th>Date</th><th class="x">Opponent</th><th class="x">Result</th><th class="a x">Min</th><th class="a">{label}</th><th class="x">Line</th><th><span class="sr">Box score</span></th></tr></thead>'
                f'<tbody>{after}{rows}{before}</tbody></table>{f"<p class=acts>{older}</p>" if older else ""}</section>')
        data = {"id": rid, "name": name, "mark": mid, "title": f"{name}: {W.noun(mid, n)}", "unit": W.STAT[m.stat][2] if m.stat else "", "t": m.threshold or 0, "open": int(open_), "asof": W.date(self.through),
                "from": W.date(days[0]), "to": W.date(days[-1]), "end": end_txt, "what": "straight " + m.title, "page": "players/" + self.look.slug(pid) + ".html" if self.look.slug(pid) + ".html" in self.look.pages else "",
                "scope": scope, "more": self.sections(pid), "face": self.look.hs.get(pid, ""), "teams": [[t, lg] for t, _, lg in teams], "era": W.era_teams(days[0], days[-1]), "rank": W.cap(W.rank_phrase(place, scope)) if rank <= 1000 else "", "peak": peak,
                "v": [int(z) for z in vals] if m.stat else [None] * n, "g": games}
        ch = self.chart(m, vals, int(log.v[m.stat][b]) if b >= 0 and m.stat and log.known[m.stat][b] else None,
                        int(log.v[m.stat][a]) if a >= 0 and m.stat and log.known[m.stat][a] else None, name, days, [self.opp(log, k) for k in range(f, l + 1)]) if m.stat else ""
        crumbs = [("records.html", "Records") if m.kind == "streak" else ("droughts.html", "Droughts"), (self.cat(mid, scope).split("?")[0], W.cap(m.title)), (f"runs/{rid}.html", f"{name}, {n:,}")]
        rk = (f'<b>{"Tied for " if tied else ""}{W.ordinal(rank)}</b> all-time') if rank <= 1000 else ""
        hero = (f'<article class="hero"><div class="id">{self.look.face(pid, 176, False)}<p class="nm">{self.look.player(pid, pre)}</p>{self.clubs(teams, pre, 24, 4)}</div>'
                f'<div class="tx"><h1>{esc(h1)}</h1><p class="sum">{lead}{" " + esc(" ".join(parts)) if parts else ""}</p><p class="stamp">{self.coverage()}</p><!--bar--><p class="alert" id="as-shared" hidden></p>{acts}</div>'
                f'<div class="big"><p class="n num{" l" if n > 999 else ""}">{"<small>at least</small>" if cut else ""}{n:,}</p><p>straight {esc(m.title)}</p><span class="track" role="img" aria-label="{n} games, {100 * n / rec:.0f}% of the record"><i style="width:{100 * n / rec:.1f}%"></i></span>'
                f'<p class="of">{"The record" if n == rec else f"Record: {rec:,}"}{" · " + rk if rk else ""}</p></div></article>')
        body = (f'{hero}{ch}<dl class="facts">{fx}</dl>{rivals}{logt}'
                f'{self.how(mid, pre)}{self.onward(mid, scope, pid, rv, pre)}<script type="application/json" id="run-data">{js(data)}</script>')
        when = f"{W.date(days[0])} to {W.date(days[-1])}"
        stat = f"Through {W.date(self.through)}: {said}" + (f", {W.rank_phrase(place, scope)}" if rank <= 1000 else "") + ("." if not open_ else ", and counting.")
        if not open_:
            stat = f"{said} ({when})" + (f", {W.rank_phrase(place, scope)}." if rank <= 1000 else ".")
        addr = f"runs/{rid}.html" + (f"?on={self.through}" if open_ else "")
        card = {"name": name, "face": self.look.hs.get(pid, ""), "big": f"{n:,}", "label": "straight " + m.title, "line": W.cap(W.rank_phrase(place, scope)) if rank <= 1000 else W.SCOPE_NAME[scope], "day": "Through " + W.date(self.through) if open_ else W.era_teams(days[0], days[-1])}
        scw = {REG: "", PO: " in the playoffs", ALL: ", playoffs included"}[scope]
        when_t = W.era_teams(days[0], days[-1])
        twin = [j for j in np.flatnonzero((r["pid"] == pid) & (r["length"] == n)) if j != i and W.era_teams(log.date[r["first"][j]], log.date[r["last"][j]]) == when_t]
        title = f"{name}: {W.noun(mid, n)}{scw}, {'from ' + W.date(days[0]) if twin else when_t} | HoopsMatic"
        d = f"{said}, {when}. " + (f"Ended by {end_txt}. " if end_txt else "Still going. " if open_ else "") + "Every game with minutes, line and result."
        return self.look.page(f"runs/{rid}.html", title, d, body, "records" if m.kind == "streak" else "droughts", crumbs,
                              noindex=not (rank <= 10 and mid in INDEXED and m.kind == "streak" and scope != ALL), share=(stat, addr), card=card)

    def rivals(self, mid, scope, pid, gid, n):
        """Up to three runs just above, this one (None), and two just below."""
        rows, _ = self.board(mid, scope)
        me = next((k for k, x in enumerate(rows) if x["pid"] == pid and x["gid"] == str(gid)), None)
        up = rows[max(0, me - 3):me] if me is not None else rows[-3:] if rows and rows[-1]["length"] > n else [x for x in rows if x["length"] > n][-3:]
        down = rows[me + 1:me + 3] if me is not None else []
        out = []
        for x in up + [None] + down:
            if x:
                rid = C.run_id(self.look.slug(x["pid"]), mid, scope, x["gid"])
                x = dict(x, id=rid, url=f"runs/{rid}.html" if rid in self.want else None)
            out.append(x)
        return out

    def chart(self, m, v, before, after, name, days, opps):
        """Every game as a bar against the line to clear, with the best night and the closest call
        named on it. Long runs draw as thin bars: one path per color."""
        seq = ([("e", before)] if before is not None else []) + [("k", int(z)) for z in v] + ([("b", after)] if after is not None else [])
        WD, H, top = 1000, 260, max(max(z for _, z in seq), m.threshold) * 1.16 or 1
        w = WD / len(seq)
        gap = min(5.0, w * 0.16)
        off = 1 if before is not None else 0
        hi, lo = int(v.argmax()), int(v.argmin())
        named = m.threshold > 1 and len(v) > 2
        paths = collections.defaultdict(list)
        for k, (c, z) in enumerate(seq):
            hgt = max(2, z / top * H)
            c = "h" if named and c == "k" and k - off == hi else c
            paths[c].append(f"M{k * w + gap / 2:.1f} {H}V{H - hgt:.1f}H{(k + 1) * w - gap / 2:.1f}V{H}Z")
        y = H - m.threshold / top * H
        col = {"k": "#2563eb", "h": "#12307f", "b": "#c22525", "e": "#b9b9c2"}
        svg = "".join(f'<path d="{"".join(d)}" fill="{col[c]}"/>' for c, d in paths.items())
        unit = W.STAT[m.stat][1 if m.threshold == 1 else 2]

        def tag(k, cls, text):
            x = 100 * (k + off + 0.5) * w / WD
            side = "r" if x > 62 else "c" if x > 38 else "l"
            return f'<span class="tag {cls} {side}" style="left:{x:.1f}%;bottom:{100 * int(v[k]) / top:.1f}%">{text}</span>'
        tags = ""
        if named:
            tags = tag(hi, "hi", f"<b>{int(v[hi])}</b> vs. {esc(opps[hi])}, {W.date(days[hi], False)}")
        small = ("".join(f"<b>{z}</b>" if k - off == hi and named else f"<span>{z}</span>" for k, (c, z) in enumerate(seq))) if len(seq) <= 40 and m.threshold > 1 else ""
        lab = f"{W.cap(W.STAT[m.stat][2])} in each game of the run, with a line at {m.threshold}. Same numbers in the table below."
        key = lambda c, t: f'<span><i class="key{c}"></i>{t}</span>'
        legend = key("", "In the run") + (key(" e", "Game before") if before is not None else "") + (key(" b", "Game that ended it") if after is not None else "")
        return (f'<figure class="chart big-c"><div class="plot"><svg viewBox="0 0 {WD} {H}" preserveAspectRatio="none" role="img" aria-label="{esc(lab)}">{svg}'
                f'<path d="M0 {y:.1f}H{WD}" stroke="#1d1d1f" stroke-width="1.5" stroke-dasharray="6 4" vector-effect="non-scaling-stroke"/></svg>{tags}</div>'
                + (f'<div class="vals num" aria-hidden="true">{small}</div>' if small else "") +
                f'<figcaption><span>{W.date(days[0])}</span><span class="lg">{legend}<span>Dashed line: {m.threshold} {esc(unit)}</span></span><span>{W.date(days[-1])}</span></figcaption></figure>')


def write(path, text):
    full = P(path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
