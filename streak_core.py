"""
streak_core.py: the one source of truth for a stat, a threshold, a scope and a run.

Every page built by build_daily.py reads runs from here; build_droughts.py takes its
"unknown stat" rule from here, so the older tables and the new pages agree.

DEFINITIONS
  appearance   build_streaks.load_appearances decides (any time on the floor counts). A game
               he did not play neither adds to a run nor ends it.
  unknown      a stat that was not recorded, or whose whole team total is missing from the
               box score file (the file writes those as 0). An unknown game ENDS the run on
               both sides of it: a run is never carried across it to claim a record.
  run          a maximal stretch of appearances that all meet the mark, in one scope.
  scope        regular | playoffs | combined. Play-in games and the NBA Cup final are in
               neither: prepare_data.py leaves them out. Cup group and knockout games are
               regular-season games.
  run id       player id, mark, scope and the first qualifying game's id. It never changes
               while the run grows, and a correction that moves the first game makes a new run.
  rank         competition rank by length over ALL runs of that mark and scope, several per
               player allowed (1, 2, 2, 4), worked out before any list is cut.
  active       the run includes his latest appearance in that scope, and that game was this
               season. A playoff run stays active through the next regular season while he
               plays. No time limit for an injury: the run waits for him. Retired or out of
               the league: his last game is not this season, so the run is closed.
  franchise    a second set of runs grouped by (player, franchise lineage), so a trade ends
               the franchise run and not the player's.
"""
import numpy as np
import pandas as pd

import build_streaks as E
import franchises as FR

REG, PO, ALL = "regular", "playoffs", "combined"
SCOPES = (REG, PO, ALL)
STAT_COLS = {"points": "points", "reboundsTotal": "rebounds", "assists": "assists",
             "steals": "steals", "blocks": "blocks", "threePointersMade": "threes"}
# first season (start year) each stat is in NBA box scores
SINCE = {"points": 1946, "reboundsTotal": 1950, "assists": 1946, "steals": 1973, "blocks": 1973,
         "threePointersMade": 1979}
COMBO_STATS = {"double_double": ["points", "reboundsTotal", "assists"], "no_double_double": ["points", "reboundsTotal", "assists"],
               "triple_double": ["points", "reboundsTotal", "assists", "steals", "blocks"],
               "p20r10": ["points", "reboundsTotal"], "p30r5a5": ["points", "reboundsTotal", "assists"],
               "p10a10": ["points", "assists"]}


def nba_season(d):
    return d.year if d.month >= 7 else d.year - 1


def season_label(y):
    return f"{y}-{(y + 1) % 100:02d}"


# --------------------------------------------------------------------------- #
# Known / unknown
# --------------------------------------------------------------------------- #
def known_masks(df):
    """{stat column: bool array, True where the box score really has the stat}.

    The history file has 0 where a stat is missing, so a missing stat shows as a team (or a
    game) whose players all have 0. A real team total of 0 does not happen for rebounds or
    assists, nor a real game total of 0 for steals. Both teams without a block can happen:
    those count as missing only when the game has no steals either, before 1983-84. No made
    three in a game was normal in the 1980s, so those zeros stand. Some players of the 1970s
    and 1980s have no steal in a whole season of 500+ minutes or 41+ games (Eddie Johnson, 1984-85): that
    season's steals and blocks are missing for him, not zero."""
    season = df["gameDate"].dt.year.where(df["gameDate"].dt.month >= 7, df["gameDate"].dt.year - 1).to_numpy()
    team = [df["gameId"], df["playerteamId"]]
    tot = lambda col, by: df.groupby(by, sort=False)[col].transform("sum").to_numpy()
    out = {"points": np.ones(len(df), bool)}
    out["reboundsTotal"] = (season >= SINCE["reboundsTotal"]) & (tot("reboundsTotal", team) > 0)
    out["assists"] = tot("assists", team) > 0
    steals_game = tot("steals", df["gameId"]) > 0
    out["steals"] = (season >= SINCE["steals"]) & steals_game
    out["blocks"] = (season >= SINCE["blocks"]) & (steals_game | (tot("blocks", df["gameId"]) > 0) | (season >= 1983))
    out["threePointersMade"] = season >= SINCE["threePointersMade"]
    mins = pd.to_numeric(df["numMinutes"], errors="coerce").fillna(0.0)
    who = [df["personId"], pd.Series(season, index=df.index)]
    played = df.groupby(who, sort=False)["points"].transform("size").to_numpy()
    gap = (tot("steals", who) == 0) & ((mins.groupby(who, sort=False).transform("sum").to_numpy() >= 500) | (played >= 41)) & (season < 1990)
    out["steals"] &= ~gap
    out["blocks"] &= ~gap
    for c in STAT_COLS:                      # an empty cell in the box score
        if "na_" + c in df:
            out[c] = out[c] & ~df["na_" + c].fillna(False).to_numpy(dtype=bool)
    for c in STAT_COLS:                      # a number above 0 was clearly recorded
        out[c] = out[c] | (df[c].to_numpy() > 0)
    return out


# --------------------------------------------------------------------------- #
# Marks
# --------------------------------------------------------------------------- #
class Mark:
    """One stat and threshold. kind: streak (at or above) or drought (strictly under)."""

    def __init__(self, mid, kind, slug, unit, title, family, stat=None, threshold=None, combo=None):
        self.id, self.kind, self.slug, self.unit, self.title, self.family = mid, kind, slug, unit, title, family
        self.stat, self.threshold, self.combo = stat, threshold, combo
        self.stats = [stat] if stat else COMBO_STATS[combo]
        self.since = max(SINCE[s] for s in self.stats) if combo != "triple_double" else 1950

    def evaluate(self, v, known):
        """(meets, unknown) for columns v (dict of arrays) and known masks."""
        if self.stat:
            k = known[self.stat]
            hit = v[self.stat] >= self.threshold if self.kind == "streak" else v[self.stat] < self.threshold
            return hit & k, ~k
        ge = lambda s, t: (v[s] >= t, ~known[s])
        if self.combo in ("double_double", "no_double_double", "triple_double"):
            need = 3 if self.combo == "triple_double" else 2
            yes = sum(((v[s] >= 10) & known[s]).astype(int) for s in self.stats)
            maybe = sum((~known[s]).astype(int) for s in self.stats)
            hit, possible = yes >= need, yes + maybe >= need
            if self.combo == "no_double_double":
                return ~possible, possible & ~hit
            return hit, possible & ~hit
        parts = {"p20r10": [("points", 20), ("reboundsTotal", 10)],
                 "p30r5a5": [("points", 30), ("reboundsTotal", 5), ("assists", 5)],
                 "p10a10": [("points", 10), ("assists", 10)]}[self.combo]
        hit, no = np.ones(len(v["points"]), bool), np.zeros(len(v["points"]), bool)
        for s, t in parts:
            ok, unk = ge(s, t)
            hit &= ok & ~unk
            no |= ~ok & ~unk
        return hit, ~hit & ~no


N = lambda t, one, many: one if t == 1 else many
_FAM = {"points": ("point", "points"), "reboundsTotal": ("rebound", "rebounds"), "assists": ("assist", "assists"),
        "steals": ("steal", "steals"), "blocks": ("block", "blocks"), "threePointersMade": ("made three", "made threes")}


def _slug(stat, t):
    if stat == "threePointersMade":
        return "games-with-a-three" if t == 1 else f"{t}-three-games"
    return f"{t}-{_FAM[stat][0]}-games"


def _marks():
    out = []
    combo = {"double_double": ("double-doubles", "double-double", "double-doubles"),
             "triple_double": ("triple-doubles", "triple-double", "triple-doubles"),
             "p20r10": ("20-point-10-rebound-games", "20 points and 10 rebounds", "20-point, 10-rebound games"),
             "p30r5a5": ("30-point-5-rebound-5-assist-games", "30 points, 5 rebounds and 5 assists", "30-point, 5-rebound, 5-assist games"),
             "p10a10": ("10-point-10-assist-games", "10 points and 10 assists", "10-point, 10-assist games")}
    for s in E.STREAKS:
        if "stat" in s:
            t, st = s["threshold"], s["stat"]
            title = ("games with a made three" if t == 1 else f"games with {t} or more threes") if st == "threePointersMade" \
                else f"{t}-{_FAM[st][0]} games" if t >= 10 else f"games with {t} or more {_FAM[st][1]}" if t > 1 else f"games with a {_FAM[st][0]}"
            out.append(Mark(s["id"], "streak", _slug(st, t), f"{t} {N(t, *_FAM[st])}", title, s["family"], st, t))
        else:
            slug, unit, title = combo[s["combo"]]
            out.append(Mark(s["id"], "streak", slug, unit, title, s["family"], combo=s["combo"]))
    from build_droughts import DROUGHTS
    for d in DROUGHTS:
        if "stat" in d:
            t, st = d["threshold"], d["stat"]
            one, many = _FAM[st]
            title = f"games without a {one}" if t == 1 else f"games under {t} {many}"
            slug = {"threePointersMade": "games-without-a-three"}.get(st, f"games-without-a-{one}") if t == 1 \
                else f"games-under-{t}-{'threes' if st == 'threePointersMade' else many}"
            out.append(Mark(d["id"], "drought", slug, f"{t} {N(t, one, many)}", title, d["family"], st, t))
        else:
            out.append(Mark(d["id"], "drought", "games-without-a-double-double", "double-double",
                            "games without a double-double", d["family"], combo=d["combo"]))
    return out


MARKS = _marks()
MARK = {m.id: m for m in MARKS}
STREAK_MARKS = [m for m in MARKS if m.kind == "streak"]
DROUGHT_MARKS = [m for m in MARKS if m.kind == "drought"]


# --------------------------------------------------------------------------- #
# Runs
# --------------------------------------------------------------------------- #
def maximal_runs(group, hit, unknown):
    """Every maximal run of True in hit, inside equal consecutive group values.
    Returns a dict of equal-length arrays, positions into the input:
      first, last, length
      before / after   the appearance right before / after the run, -1 when there is none
      open             nothing after it (he has not played since)
      cut_before/after the neighbour is an unknown game: the real run may have been longer"""
    n = len(hit)
    if n == 0:
        z = np.zeros(0, int)
        return {"first": z, "last": z, "length": z, "before": z, "after": z,
                "open": z.astype(bool), "cut_before": z.astype(bool), "cut_after": z.astype(bool)}
    new = np.r_[True, group[1:] != group[:-1]]
    end = np.r_[new[1:], True]
    first = np.flatnonzero(hit & (new | ~np.r_[False, hit[:-1]]))
    last = np.flatnonzero(hit & (end | ~np.r_[hit[1:], False]))
    before = np.where(new[first], -1, first - 1)
    after = np.where(end[last], -1, last + 1)
    return {"first": first, "last": last, "length": last - first + 1, "before": before, "after": after,
            "open": after < 0, "cut_before": (before >= 0) & unknown[before], "cut_after": (after >= 0) & unknown[after]}


def rank_of(length, desc):
    """Competition rank of a length among run lengths sorted DESCENDING."""
    lo, hi = 0, len(desc)
    while lo < hi:
        mid = (lo + hi) // 2
        if desc[mid] > length:
            lo = mid + 1
        else:
            hi = mid
    return lo + 1


def games_to(target, current):
    """(games to tie, games to pass). 31 chasing 32 -> (1, 2)."""
    return max(0, target - current), max(0, target - current) + 1


class Log:
    """Appearances in one scope, sorted by group, date and game, with every mark evaluated."""

    def __init__(self, df, scope, level="player"):
        sub = df if scope == ALL else df[df["gameType"] == (E.REGULAR if scope == REG else E.PLAYOFFS)]
        keys = ["personId", "day", "gameId"] if level == "player" else ["personId", "franchise", "day", "gameId"]
        self.df = sub.sort_values(keys, kind="stable").reset_index(drop=True)
        self.scope, self.level = scope, level
        d = self.df
        self.group = d["personId"].to_numpy() if level == "player" else \
            pd.factorize(d["personId"].astype(str) + "|" + d["franchise"].astype(str))[0]
        self.v = {c: d[c].to_numpy() for c in STAT_COLS}
        self.known = {c: d["k_" + c].to_numpy() for c in STAT_COLS}
        self.pid = d["personId"].to_numpy()
        self.gid = d["gameId"].to_numpy()
        self.date = d["day"].to_numpy()
        self.franchise = d["franchise"].to_numpy()
        self._runs, self._cols = {}, {}

    def col(self, name):
        """A column as a plain array, converted once (text columns are slow to convert)."""
        if name not in self._cols:
            self._cols[name] = self.df[name].to_numpy()
        return self._cols[name]

    def runs(self, mid):
        if mid not in self._runs:
            hit, unk = MARK[mid].evaluate(self.v, self.known)
            r = maximal_runs(self.group, hit, unk)
            r["pid"] = self.pid[r["first"]] if len(r["first"]) else np.zeros(0, int)
            self._runs[mid] = r
        return self._runs[mid]

    def evaluate(self, mid):
        return MARK[mid].evaluate(self.v, self.known)


KEEP = (["personId", "name", "gameId", "day", "gameType", "season", "playerteamId", "franchise", "franchise_opp", "team_disp", "team_disp_opp", "mins", "home", "own", "opp", "tried"]
        + list(STAT_COLS) + ["k_" + c for c in STAT_COLS])


def load():
    """Appearances with franchise, season, ISO day and the known masks, ready for Log()."""
    df = FR.add_franchise(E.load_appearances())
    return prepare(df)


def prepare(df):
    df = df.reset_index(drop=True)
    for c, k in known_masks(df).items():
        df["k_" + c] = k
    df["day"] = df["gameDate"].dt.strftime("%Y-%m-%d")
    opp = df.drop_duplicates(["gameId", "playerteamId"])[["gameId", "playerteamId", "franchise", "team_disp"]]
    opp = opp.merge(opp, on="gameId", suffixes=("", "_opp"))
    opp = opp[opp["playerteamId"] != opp["playerteamId_opp"]].drop_duplicates(["gameId", "playerteamId"])
    df = df.merge(opp[["gameId", "playerteamId", "franchise_opp", "team_disp_opp"]], on=["gameId", "playerteamId"], how="left")
    df["franchise_opp"] = df["franchise_opp"].fillna("")
    df["team_disp_opp"] = df["team_disp_opp"].fillna("")
    df["mins"] = pd.to_numeric(df["numMinutes"], errors="coerce").fillna(0.0).astype("float32")
    # home: 1, 0 or -1 (not known). own, opp: the final score, 0 when it is not on file. tried: threes
    # attempted, -1 when that box score has no attempts.
    for name, col, none in (("home", "home", -1), ("own", "teamScore", 0), ("opp", "oppScore", 0), ("tried", "threePointersAttempted", -1)):
        df[name] = (pd.to_numeric(df[col], errors="coerce") if col in df else pd.Series(np.nan, index=df.index)).fillna(none).astype("int16")
    # Only what the pages use, each text stored once: the whole history has to fit in memory
    # several times over (one sorted copy per scope and per night).
    df = df[KEEP].copy()
    for c in STAT_COLS:
        df[c] = df[c].astype("int16")
    for c in ("gameId", "day", "gameType", "franchise", "franchise_opp", "team_disp", "team_disp_opp", "name"):
        codes, words = pd.factorize(df[c])
        df[c] = pd.Series(np.asarray(words, dtype=object)[codes], index=df.index, dtype=object)
    return df


def run_id(player_slug, mid, scope, first_gid):
    tail = "" if scope == REG else "-" + scope
    return f"{player_slug}-{MARK[mid].slug}{tail}-{str(first_gid).lstrip('0')}"
