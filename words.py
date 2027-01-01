"""words.py: how a mark, a run and a box score line read in a sentence. Templates only:
every number, name and date comes from the game logs."""
import datetime

from streak_core import MARK, PO, REG, ALL, season_label, nba_season

MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
DAY = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SCOPE_GAMES = {REG: "regular-season games", PO: "playoff games", ALL: "games, playoffs included"}
SCOPE_NAME = {REG: "Regular season", PO: "Playoffs", ALL: "Regular season and playoffs"}
_ORD = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "10th"]
_NUM = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
STAT = {"points": ("pts", "point", "points"), "reboundsTotal": ("reb", "rebound", "rebounds"), "assists": ("ast", "assist", "assists"),
        "steals": ("stl", "steal", "steals"), "blocks": ("blk", "block", "blocks"), "threePointersMade": ("tpm", "three", "threes")}


def iso(s):
    return datetime.date.fromisoformat(s)


def date(s, year=True):
    d = iso(s)
    return f"{MON[d.month - 1]} {d.day}" + (f", {d.year}" if year else "")


def weekday(s):
    return DAY[iso(s).weekday()]


def ordinal(n):
    if n <= 10:
        return _ORD[n]
    return f"{n}" + ("th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def number(n):
    return _NUM[n] if 0 <= n < 10 else f"{n:,}"


def count(n, one, many=None):
    return f"{number(n)} {one if n == 1 else many or one + 's'}"


def last_name(name):
    p = name.split(" ")
    while len(p) > 2 and p[-1] in ("Jr.", "Sr.", "II", "III", "IV", "V", "Jr", "Sr"):
        p.pop()
    return " ".join(p[1:]) if len(p) > 1 else name


def own(name):
    return name + ("'" if name.endswith("s") else "'s")


def did(mid):
    """'scored at least 30 points': what every game of the run has in common."""
    m = MARK[mid]
    if m.combo:
        return {"double_double": "had a double-double", "triple_double": "had a triple-double", "no_double_double": "went without a double-double",
                "p20r10": "had at least 20 points and 10 rebounds", "p30r5a5": "had at least 30 points, five rebounds and five assists",
                "p10a10": "had at least 10 points and 10 assists"}[m.combo]
    _, one, many = STAT[m.stat]
    verb = {"points": "scored", "threePointersMade": "made"}.get(m.stat, "had")
    t = m.threshold
    if m.kind == "drought":
        return f"went without a {one}" if t == 1 else f"{verb} fewer than {number(t)} {many}"
    return f"{verb} a {one}" if t == 1 else f"{verb} at least {number(t)} {many}"


def reach(mid):
    """'30 points': what he needs tonight."""
    m = MARK[mid]
    if m.combo:
        return {"double_double": "a double-double", "no_double_double": "a double-double", "triple_double": "a triple-double",
                "p20r10": "20 points and 10 rebounds", "p30r5a5": "30 points, five rebounds and five assists",
                "p10a10": "10 points and 10 assists"}[m.combo]
    _, one, many = STAT[m.stat]
    return f"a {one}" if m.threshold == 1 else f"{number(m.threshold)} {many}"


def noun(mid, n):
    """'32 straight 30-point games'."""
    t = MARK[mid].title
    return f"{n:,} straight {t}" if n != 1 else f"one {t[:-1] if t.endswith('s') and not t.startswith('games') else 'game' + t[5:]}"


def cap(s):
    return s[0].upper() + s[1:]


def sentence(name, mid, n, scope=REG):
    """'James Harden scored at least 30 points in 32 straight regular-season games'."""
    where = {REG: f"{n:,} straight regular-season games", PO: f"{n:,} straight playoff games",
             ALL: f"{n:,} straight games, counting the regular season and playoffs"}[scope]
    return f"{name} {did(mid)} in {where}"


def value(mid, g):
    """The stat that decided the game: '22 points', 'no threes', '14 points, 7 rebounds and 3 assists'."""
    m = MARK[mid]
    if m.stat:
        k, one, many = STAT[m.stat]
        return f"{g[k] if g[k] else 'no'} {one if g[k] == 1 else many}"
    parts = {"p20r10": ["points", "reboundsTotal"], "p10a10": ["points", "assists"],
             "triple_double": ["points", "reboundsTotal", "assists"]}.get(m.combo, ["points", "reboundsTotal", "assists"])
    bits = [f"{g[STAT[s][0]]} {STAT[s][1] if g[STAT[s][0]] == 1 else STAT[s][2]}" for s in parts]
    return ", ".join(bits[:-1]) + " and " + bits[-1]


def stat_short(mid, g):
    m = MARK[mid]
    return str(g[STAT[m.stat][0]]) if m.stat else f"{g['pts']}-{g['reb']}-{g['ast']}"


def nick(franchise):
    if franchise.endswith((" Trail Blazers", " Red Skins")):
        return " ".join(franchise.split(" ")[-2:])
    return franchise.rsplit(" ", 1)[-1] if franchise else ""


def rank_phrase(place, scope=REG, mid=None):
    """'the sixth-longest regular-season run in NBA history' / 'tied for 27th'."""
    where = {REG: "regular-season ", PO: "playoff ", ALL: ""}[scope]
    if place["rank"] == 1:
        return ("tied for " if place["tied"] else "") + f"the longest {where}run in NBA history"
    if place["tied"]:
        return f"tied for the {ordinal(place['rank'])}-longest {where}run in NBA history"
    return f"the {ordinal(place['rank'])}-longest {where}run in NBA history"


def era_teams(first, last):
    a, b = nba_season(iso(first)), nba_season(iso(last))
    return season_label(a) if a == b else f"{season_label(a)} to {season_label(b)}"


def names(people, most=2):
    """Distinct names, or the size of the group."""
    u = list(dict.fromkeys(people))
    if len(u) <= most:
        return " and ".join(u)
    return f"{number(len(u))} players"
