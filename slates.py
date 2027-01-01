"""
slates.py: what a night changed, what the next one can change, and how much each matters.

Everything is worked out from consecutive game logs cut at a date (as_of), never from a
top-100 table, so a run outside the displayed list counts the same and a past night is
rebuilt without any later result. Re-running a night gives the same answer; a stat
correction simply gives the corrected one.

Selection is a fixed order, not a model: TIERS below, then the run's all-time rank inside
its own mark and scope. Each story keeps the reason it was picked (story["why"]).
"""
import datetime

import numpy as np

import streak_core as C
from streak_core import MARK, PO, REG

TIERS = {1: "NBA record set, tied, or within one game", 2: "moved in the all-time top 10",
         3: "historically long run ended", 4: "franchise record set or tied", 5: "career-long run in the all-time top 100, or a career first",
         6: "unusual drought ended, or the league's longest active run of its kind", 7: "career-long run"}
# Runs worth a word at all, before ranking. Marks that most regulars meet need more games.
MIN_LEN = {"pts10": 20, "pts20": 8, "pts25": 5, "pts30": 3, "pts40": 2, "pts50": 2, "reb10": 8, "reb15": 3, "reb20": 2,
           "ast5": 10, "ast10": 4, "ast15": 2, "stl1": 15, "stl2": 6, "stl3": 3, "blk1": 15, "blk2": 6, "blk3": 4,
           "tpm1": 20, "tpm3": 6, "tpm5": 3, "dd": 8, "td": 2, "p10a10": 4, "p20r10": 5, "p30r5a5": 3}
FIRSTS = ("pts50", "pts40", "td", "pts30")
# Featured droughts: how regular he was before it. Shown on the page next to every drought.
DROUGHT_PRIOR, DROUGHT_MIN_PRIOR, DROUGHT_MIN_RATE, DROUGHT_MIN_LEN = 82, 20, 0.50, 4
DROUGHT_MIN_ATTEMPTS = 15
DROUGHT_MIN_MINUTES = 0.60      # minutes a game during it, as a share of before: a benched player is not in a drought


class Runs:
    """Run lengths of one mark (sorted, longest first) with who and when."""
    __slots__ = ("length", "pid", "first", "last", "gid", "cut", "open", "down", "_by")

    def __init__(self, length, pid, first, last, gid, cut, open_):
        o = np.lexsort((first, -length))
        self.length, self.pid, self.first, self.last = length[o], pid[o], first[o], last[o]
        self.gid, self.cut, self.open = gid[o], cut[o], open_[o]
        self.down, self._by = -self.length, None

    def of_player(self, pid):
        """Positions of a player's runs, longest first."""
        if self._by is None:
            o = np.argsort(self.pid, kind="stable")
            self._by = (o, self.pid[o])
        o, p = self._by
        return o[np.searchsorted(p, pid, side="left"):np.searchsorted(p, pid, side="right")]

    def where(self, pid, gid):
        for k in self.of_player(pid):
            if self.gid[k] == gid:
                return int(k)
        return -1

    def merged(self, other):
        j = lambda a: np.concatenate([getattr(self, a), getattr(other, a)])
        return Runs(j("length"), j("pid"), j("first"), j("last"), j("gid"), j("cut"), j("open"))

    def __len__(self):
        return len(self.length)


def table(log, mid, mask=None):
    r = log.runs(mid)
    i = np.arange(len(r["first"])) if mask is None else np.flatnonzero(mask(r))
    f, l = r["first"][i], r["last"][i]
    return Runs(r["length"][i], r["pid"][i], log.date[f], log.date[l], log.gid[f],
                r["cut_before"][i] | r["cut_after"][i], r["open"][i])


class History:
    """All appearances, split once into players of this season and everybody else, so the
    league as it stood on any night of the season is quick to rebuild."""

    def __init__(self, df):
        self.df = df
        self.through = df["day"].max()
        self.season = int(df.loc[df["day"] == self.through, "season"].iloc[0])
        self.now = set(df.loc[df["season"] == self.season, "personId"].astype(int))
        self.names = df.drop_duplicates("personId", keep="last").set_index("personId")["name"].to_dict()
        mine = df["personId"].isin(self.now)
        self.cur, rest = df[mine], df[~mine]
        self._rest_df, self._rest = rest, {}
        self._base, self._asof = {}, {}

    def base(self, mid, scope, franchise=None):
        k = (mid, scope, franchise)
        if k not in self._base:
            lk = (scope, "team" if franchise else "player")
            if lk not in self._rest:
                self._rest[lk] = C.Log(self._rest_df, *lk)
            log = self._rest[lk]
            self._base[k] = table(log, mid, (lambda r: log.franchise[r["first"]] == franchise) if franchise else None)
        return self._base[k]

    def as_of(self, day):
        if day not in self._asof:
            self._asof[day] = Night(self, day)
        return self._asof[day]


class Night:
    """The league after every game up to and including `day`."""

    def __init__(self, hist, day):
        self.h, self.day = hist, day
        self.df = hist.cur[hist.cur["day"] <= day]
        self._logs, self._all = {}, {}

    def log(self, scope, level="player"):
        k = (scope, level)
        if k not in self._logs:
            self._logs[k] = C.Log(self.df, scope, level)
        return self._logs[k]

    def all(self, mid, scope, franchise=None):
        k = (mid, scope, franchise)
        if k not in self._all:
            log = self.log(scope, "team" if franchise else "player")
            m = (lambda r: log.franchise[r["first"]] == franchise) if franchise else None
            self._all[k] = self.h.base(mid, scope, franchise).merged(table(log, mid, m))
        return self._all[k]

    def place(self, mid, scope, length, own_gid, pid, franchise=None):
        """Where a run of `length` stands against every OTHER run. own_gid: the run's first
        game, which identifies it among the same player's runs."""
        t = self.all(mid, scope, franchise)
        D, me = t.down, t.where(pid, own_gid)                 # D: lengths as negatives, ascending
        at = lambda v, side: int(np.searchsorted(D, -v, side=side))
        mine = int(t.length[me]) if me >= 0 else 0
        above = at(length, "left") - (mine > length)
        tied = [k for k in range(at(length, "left"), at(length, "right")) if k != me]
        n = len(t) - (me >= 0)
        out = {"rank": above + 1, "tied": len(tied), "tied_i": tied, "of": n + 1, "record": 0, "record_i": []}
        if n:
            k = 1 if me == 0 else 0
            rec = int(t.length[k])
            out["record"], out["record_i"] = rec, [q for q in range(at(rec, "left"), at(rec, "right")) if q != me]
        if above:
            k = at(length, "left") - 1
            if k == me:
                k -= 1
            nxt = int(t.length[k])
            out["next"], out["next_i"] = nxt, [q for q in range(at(nxt, "left"), at(nxt, "right")) if q != me]
            out["tie_in"], out["pass_in"] = C.games_to(nxt, length)
        return out

    def best_other(self, mid, scope, pid, own_gid):
        """His longest other run at this mark (0 when none)."""
        t = self.all(mid, scope)
        for k in t.of_player(pid):                            # longest first
            if t.gid[k] != own_gid:
                return int(t.length[k])
        return 0

    # ------------------------------------------------------------------ #
    def active(self, mid, scope):
        """Positions (into log.runs) of the active runs: see streak_core, "active"."""
        log, r = self.log(scope), self.log(scope).runs(mid)
        season = log.col("season")[r["last"]] if len(r["last"]) else np.zeros(0, int)
        s = C.nba_season(datetime.date.fromisoformat(self.day))
        playing = self.playing(s)
        ok = r["open"] & (season == s)
        if scope == PO:
            ok |= r["open"] & (season == s - 1) & np.isin(r["pid"], playing)
        return np.flatnonzero(ok)

    def playing(self, s):
        if not hasattr(self, "_playing"):
            self._playing = self.df.loc[self.df["season"] == s, "personId"].unique()
        return self._playing

    def baseline(self, log, first, hit_id):
        """How regular he was in the appearances right before position `first`: up to
        DROUGHT_PRIOR games, same scope, that do not overlap the drought."""
        lo = first
        while lo > 0 and log.group[lo - 1] == log.group[first] and first - lo < DROUGHT_PRIOR:
            lo -= 1
        hit, unk = log.evaluate_cached(hit_id)
        k = ~unk[lo:first]
        mins = log.col("mins")
        return {"games": int(k.sum()), "hits": int(hit[lo:first].sum()),
                "minutes": round(float(mins[lo:first].mean()), 1) if first > lo else 0.0,
                "since": log.date[lo]}


def _eval_cached(self, mid):
    if not hasattr(self, "_ev"):
        self._ev = {}
    if mid not in self._ev:
        self._ev[mid] = self.evaluate(mid)
    return self._ev[mid]


C.Log.evaluate_cached = _eval_cached


def opposite(mid):
    """The streak mark a drought is the absence of (u_pts20 -> pts20), or None."""
    m = MARK[mid]
    if m.combo == "no_double_double":
        return "dd"
    for s in C.STREAK_MARKS:
        if s.stat == m.stat and s.threshold == m.threshold and s.stat:
            return s.id
    return None


OPP = {m.id: opposite(m.id) for m in C.DROUGHT_MARKS}


# --------------------------------------------------------------------------- #
# One run as plain data
# --------------------------------------------------------------------------- #
def run_facts(night, mid, scope, i):
    """Everything a sentence about run i of (mark, scope) may need, as of the night."""
    log, r = night.log(scope), night.log(scope).runs(mid)
    f, l, a = int(r["first"][i]), int(r["last"][i]), int(r["after"][i])
    pid, gid = int(r["pid"][i]), log.gid[f]
    fr = list(dict.fromkeys(log.franchise[f:l + 1]))
    return {"mark": mid, "scope": scope, "pid": pid, "name": night.h.names[pid], "length": int(r["length"][i]),
            "first_gid": str(gid), "first": log.date[f], "last": log.date[l], "teams": fr,
            "team": log.franchise[a if a >= 0 else l], "pos": (f, l, a), "cut": bool(r["cut_before"][i]),
            "cut_after": bool(r["cut_after"][i])}


def line_of(log, i):
    return {"gid": str(log.gid[i]), "date": log.date[i], "opp": log.col("franchise_opp")[i], "min": float(log.col("mins")[i]),
            **{k: int(log.v[c][i]) for c, k in (("points", "pts"), ("reboundsTotal", "reb"), ("assists", "ast"),
                                         ("steals", "stl"), ("blocks", "blk"), ("threePointersMade", "tpm"))}}


def drought_ok(night, log, mid, first, length, attempts=None, last=None):
    """(baseline, True when the drought is unusual enough to feature)."""
    hit = OPP[mid]
    if not hit or length < DROUGHT_MIN_LEN:
        return None, False
    b = night.baseline(log, first, hit)
    if last is not None:
        b["minutes_now"] = round(float(log.col("mins")[first:last + 1].mean()), 1)
    ok = b["games"] >= DROUGHT_MIN_PRIOR and b["hits"] / b["games"] >= DROUGHT_MIN_RATE
    if last is not None and b["minutes"]:
        ok = ok and b["minutes_now"] >= DROUGHT_MIN_MINUTES * b["minutes"]
    if MARK[mid].stat == "threePointersMade":
        # Attempts are only on file for this season. Without them for every game of the
        # drought there is no telling a cold spell from not shooting: not featured.
        at = [attempts.get((str(log.gid[k]), int(log.pid[k]))) for k in range(first, last + 1)] if attempts else [None]
        b["attempts"] = None if None in at else sum(at)
        b["no_attempt_games"] = None if None in at else sum(1 for x in at if x == 0)
        ok = ok and b["attempts"] is not None and b["attempts"] >= DROUGHT_MIN_ATTEMPTS
    return b, ok


# --------------------------------------------------------------------------- #
# Last night
# --------------------------------------------------------------------------- #
def assess(night, run, length):
    """Tier and reason for a streak at `length` (its real one, or one more for tonight)."""
    m, sc, pid, gid = run["mark"], run["scope"], run["pid"], run["first_gid"]
    p = night.place(m, sc, length, gid, pid)
    was = night.place(m, sc, length - 1, gid, pid) if length > 1 else None
    fr = night.place(m, sc, length, gid, pid, run["team"]) if len(run["teams"]) == 1 else None
    own = night.best_other(m, sc, pid, gid)
    out = {"place": p, "team_place": fr, "own_best": own, "tier": None, "kind": None}
    t = night.all(m, sc)
    if p["rank"] == 1:
        mine = all(int(t.pid[i]) == pid for i in p["record_i"])
        out["kind"] = "ties_record" if p["tied"] else ("extends_record" if was and was["rank"] == 1 and not was["tied"] else
                                                       "own_record" if mine else "sets_record")
        out["tier"] = 1
    elif p.get("tie_in") == 1 and p["rank"] <= 1 + len(p["next_i"]) and p["next"] == p["record"]:
        out["tier"], out["kind"] = 1, "one_from_record"
    elif p["rank"] <= 10 and (was is None or was["rank"] > p["rank"] or p["tied"]):
        out["tier"], out["kind"] = 2, "top10"
    elif fr and fr["rank"] == 1 and fr["of"] > 20 and length >= max(3, MIN_LEN[m]):
        prev = night.place(m, sc, length - 1, gid, pid, run["team"])
        out["kind"] = "ties_franchise" if fr["tied"] else "extends_franchise" if prev["rank"] == 1 and not prev["tied"] else "sets_franchise"
        out["tier"] = 4 if out["kind"] != "extends_franchise" else 7
    elif length > own and own >= 3 and p["rank"] <= 1000:
        out["tier"], out["kind"] = 5 if p["rank"] <= 100 else 7, "career_long"
    return out


def key_of(s):
    """Sort key: tier, then how rare the run is among all runs of its mark and scope."""
    return (s["tier"], s.get("rarity", 1.0), -s["length"], s["name"], s["mark"])


def events(night, attempts=None):
    """Every story of the night, best first, not yet cut down to one per player."""
    day, out = night.day, []
    games = night.df[night.df["day"] == day]
    scopes = [s for s, t in ((PO, "Playoffs"), (REG, "Regular Season")) if (games["gameType"] == t).any()]
    for sc in scopes:
        log = night.log(sc)
        for m in C.STREAK_MARKS:
            r = log.runs(m.id)
            if not len(r["first"]):
                continue
            a = r["after"]
            ended = np.flatnonzero((a >= 0) & (log.date[np.maximum(a, 0)] == day) & (r["length"] >= MIN_LEN[m.id]))
            grew = np.flatnonzero((log.date[r["last"]] == day) & r["open"] & (r["length"] >= MIN_LEN[m.id]))
            for i in ended:
                run = run_facts(night, m.id, sc, i)
                if run["cut_after"]:
                    continue
                p = night.place(m.id, sc, run["length"], run["first_gid"], run["pid"])
                lead = not any(log.runs(m.id)["length"][j] > run["length"] for j in night.active(m.id, sc))
                if run["length"] < 3 or p["rank"] > (500 if lead else 250):
                    continue
                deep = p["rank"] <= (100 if run["length"] >= 5 else 25)
                run.update(event="snapped", tier=3 if deep else 6 if lead and p["rank"] <= 500 else 7, place=p, was_longest_active=lead,
                           game=line_of(log, run["pos"][2]), rarity=p["rank"] / p["of"])
                out.append(run)
            for i in grew:
                run = run_facts(night, m.id, sc, i)
                a_ = assess(night, run, run["length"])
                # A career-long run is news the night it becomes one and at round numbers, not every night.
                if a_["tier"] == 7 and a_["kind"] == "career_long" and run["length"] != a_["own_best"] + 1 and run["length"] % 10:
                    continue
                if a_["tier"]:
                    run.update(event="extended", game=line_of(log, run["pos"][1]), rarity=a_["place"]["rank"] / a_["place"]["of"], **a_)
                    out.append(run)
        for m in C.DROUGHT_MARKS:
            r = log.runs(m.id)
            a = r["after"]
            for i in np.flatnonzero((a >= 0) & (log.date[np.maximum(a, 0)] == day) & (r["length"] >= DROUGHT_MIN_LEN)):
                run = run_facts(night, m.id, sc, i)
                if run["cut_after"]:
                    continue
                b, ok = drought_ok(night, log, m.id, run["pos"][0], run["length"], attempts, run["pos"][1])
                if ok:
                    missed = run["length"] * b["hits"] / b["games"]
                    if missed >= 4:
                        run.update(event="drought_over", tier=6, baseline=b, game=line_of(log, run["pos"][2]), rarity=1 / (1 + missed))
                        out.append(run)
    log = night.log(C.ALL)
    for mid in FIRSTS:
        r = log.runs(mid)
        seen = {}
        for i in np.argsort(r["first"], kind="stable"):
            seen.setdefault(int(r["pid"][i]), int(i))
        for pid, i in seen.items():
            f = int(r["first"][i])
            if log.date[f] == day:
                before = int((log.group[:f] == log.group[f]).sum())
                run = run_facts(night, mid, C.ALL, i)
                run.update(event="first", tier=5 if mid != "pts30" else 7, career_games=before + 1, game=line_of(log, f),
                           rarity=FIRSTS.index(mid) / 10 + 1 / (before + 2))
                out.append(run)
    out.sort(key=key_of)
    return out


def pick(stories, limit=None):
    """One story per player, nested marks dropped (a 30-point run is also a 20-point run:
    the better story stays). Each keeps why it was chosen and what it beat."""
    out, by = [], {}
    for s in stories:
        if s["pid"] in by:
            by[s["pid"]]["also"].append(s["mark"])
            continue
        s = dict(s, also=[])
        s["why"] = f"{TIERS[s['tier']]}; {s['event']}" + (f"; all-time rank {s['place']['rank']} of {s['place']['of']:,} runs" if s.get("place") else "")
        by[s["pid"]] = s
        out.append(s)
    return out[:limit] if limit else out


# --------------------------------------------------------------------------- #
# Tonight and chasing
# --------------------------------------------------------------------------- #
def chances(night, games, attempts=None):
    """What an active run can reach in its next game, for teams in `games`
    ([{id, tip, home, away}] with franchise names)."""
    plays = {}
    for g in games:
        plays[g["home"]], plays[g["away"]] = (g, g["away"]), (g, g["home"])
    sc = PO if games and str(games[0]["id"]).lstrip("0").startswith("4") else REG
    log, out = night.log(sc), []
    last_team = night.df.drop_duplicates("personId", keep="last") if len(night.df) else night.df
    team_now = night.df.sort_values(["day", "gameId"], kind="stable").drop_duplicates("personId", keep="last").set_index("personId")["franchise"].to_dict()
    for m in C.STREAK_MARKS + C.DROUGHT_MARKS:
        r = log.runs(m.id)
        for i in night.active(m.id, sc):
            pid = int(r["pid"][i])
            if team_now.get(pid) not in plays:
                continue
            L = int(r["length"][i])
            if L < 2:
                continue
            if m.kind == "streak":
                if L + 1 < MIN_LEN[m.id]:
                    continue
                run = run_facts(night, m.id, sc, i)
                run["team"] = team_now[pid]
                if run["teams"] != [run["team"]]:
                    run["teams"] = run["teams"] + [run["team"]]
                a = assess(night, run, L + 1)
                if not a["tier"] and a["place"]["rank"] > 150:
                    continue
                run.update(tier=a["tier"] or 7, kind=a["kind"] or "extend", after=a, now=night.place(m.id, sc, L, run["first_gid"], pid),
                           rarity=a["place"]["rank"] / a["place"]["of"])
            else:
                f, l = int(r["first"][i]), int(r["last"][i])
                b, ok = drought_ok(night, log, m.id, f, L, attempts, l)
                if not ok or L * b["hits"] / b["games"] < 4:
                    continue
                run = run_facts(night, m.id, sc, i)
                run["team"] = team_now[pid]
                run.update(tier=6, kind="drought", baseline=b, rarity=1 / (1 + L * b["hits"] / b["games"]))
            g, opp = plays[run["team"]]
            run.update(game_id=g["id"], tip=g["tip"], opp=opp, home=g["home"] == run["team"])
            out.append(run)
    out.sort(key=key_of)
    return out


def chasing(night, scope=REG, limit=6):
    """Active runs closest to the top of their own all-time list, one per player and mark."""
    out, seen = [], set()
    for m in C.STREAK_MARKS:
        log, r = night.log(scope), night.log(scope).runs(m.id)
        for i in night.active(m.id, scope):
            if r["length"][i] < MIN_LEN[m.id]:
                continue
            run = run_facts(night, m.id, scope, i)
            p = night.place(m.id, scope, run["length"], run["first_gid"], run["pid"])
            if p["rank"] > 100:
                continue
            run.update(now=p, rarity=p["rank"] / p["of"], tier=1 if p["rank"] <= 10 else 2 if p["rank"] <= 25 else 3)
            out.append(run)
    out.sort(key=lambda s: (s["tier"], s["now"]["rank"], s["rarity"]))
    pickd = []
    for s in out:
        if s["pid"] in seen:
            continue
        seen.add(s["pid"])
        pickd.append(s)
    return pickd[:limit]


def holders(night, mid, scope, idx, franchise=None):
    """Names and dates for positions returned by place()."""
    t = night.all(mid, scope, franchise)
    return [{"pid": int(t.pid[i]), "name": night.h.names[int(t.pid[i])], "length": int(t.length[i]), "first": t.first[i],
             "last": t.last[i], "gid": str(t.gid[i]), "open": bool(t.open[i]), "cut": bool(t.cut[i])} for i in idx]
