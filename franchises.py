"""
franchises.py — single source of truth for the city-era -> modern-franchise map.

47 city-era `team_disp` labels collapse into 30 modern NBA franchises. 42 labels map
cleanly; 5 labels are shared by two franchises and are partitioned by SEASON (clean era
gaps in the data, no player spans both eras):

  Philadelphia : <=1962 Warriors  -> Golden State | >=1963 76ers        -> Philadelphia 76ers
  San Diego    : <=1971 Rockets   -> Houston      | >=1978 Clippers     -> LA Clippers
  New Orleans  : <=1979 Jazz      -> Utah         | >=2002 Hornets/Pels -> New Orleans Pelicans
  Milwaukee    : <=1955 Hawks     -> Atlanta      | >=1968 Bucks        -> Milwaukee Bucks
  Chicago      : <=1963 Packers/Zephyrs -> Washington | >=1966 Bulls    -> Chicago Bulls

All 30 franchises are current NBA teams (no defunct franchises).
"""
import re

# --- 42 cleanly-mapped city-era labels -------------------------------------- #
CLEAN_MAP = {
    "Atlanta": "Atlanta Hawks", "Tri-Cities": "Atlanta Hawks", "St. Louis": "Atlanta Hawks",
    "Boston": "Boston Celtics",
    "New Jersey": "Brooklyn Nets", "Brooklyn": "Brooklyn Nets",
    "Charlotte": "Charlotte Hornets",
    "Cleveland": "Cleveland Cavaliers",
    "Dallas": "Dallas Mavericks",
    "Denver": "Denver Nuggets",
    "Ft. Wayne Zollner": "Detroit Pistons", "Detroit": "Detroit Pistons",
    "San Francisco": "Golden State Warriors", "Golden State": "Golden State Warriors",
    "Houston": "Houston Rockets",
    "Indiana": "Indiana Pacers",
    "Buffalo": "LA Clippers", "LA Clippers": "LA Clippers",
    "Minneapolis": "Los Angeles Lakers", "LA Lakers": "Los Angeles Lakers",
    "Vancouver": "Memphis Grizzlies", "Memphis": "Memphis Grizzlies",
    "Miami": "Miami Heat",
    "Minnesota": "Minnesota Timberwolves",
    "New York": "New York Knicks",
    "Seattle": "Oklahoma City Thunder", "Oklahoma City": "Oklahoma City Thunder",
    "Orlando": "Orlando Magic",
    "Syracuse": "Philadelphia 76ers",
    "Phoenix": "Phoenix Suns",
    "Portland": "Portland Trail Blazers",
    "Rochester": "Sacramento Kings", "Cincinnati": "Sacramento Kings",
    "Kansas City-Omaha": "Sacramento Kings", "Kansas City": "Sacramento Kings",
    "Sacramento": "Sacramento Kings",
    "San Antonio": "San Antonio Spurs",
    "Toronto": "Toronto Raptors",
    "Utah": "Utah Jazz",
    "Baltimore": "Washington Wizards", "Capital": "Washington Wizards", "Washington": "Washington Wizards",
}

# --- 5 ambiguous labels: (label) -> [(season_max, franchise), ... fallthrough] #
# evaluated in order; the first whose season <= season_max wins; last entry is the tail
SPLITS = {
    "Philadelphia": [(1962, "Golden State Warriors"), (9999, "Philadelphia 76ers")],
    "San Diego":    [(1974, "Houston Rockets"),       (9999, "LA Clippers")],
    "New Orleans":  [(1990, "Utah Jazz"),             (9999, "New Orleans Pelicans")],
    "Milwaukee":    [(1960, "Atlanta Hawks"),         (9999, "Milwaukee Bucks")],
    "Chicago":      [(1964, "Washington Wizards"),    (9999, "Chicago Bulls")],
}

# old city-era URL -> franchise it should redirect to (ambiguous labels -> modern successor)
REDIRECT_MODERN = {
    "Philadelphia": "Philadelphia 76ers", "San Diego": "LA Clippers",
    "New Orleans": "New Orleans Pelicans", "Milwaukee": "Milwaukee Bucks",
    "Chicago": "Chicago Bulls",
}

# --- Box score team codes: [(first season, last season, name then, franchise today)] -------- #
# A club that folded (Chicago Stags, Washington Capitols...) is its own franchise, with no page.
CODES = {
    "AND": [(1949, 1949, "Anderson Packers", "Anderson Packers")],
    "ATL": [(1968, 2100, "Atlanta Hawks", "Atlanta Hawks")],
    "BAL": [(1947, 1953, "Baltimore Bullets", "Baltimore Bullets")],
    "BKN": [(2012, 2100, "Brooklyn Nets", "Brooklyn Nets")],
    "BLT": [(1963, 1972, "Baltimore Bullets", "Washington Wizards")],
    "BOM": [(1946, 1949, "St. Louis Bombers", "St. Louis Bombers")],
    "BOS": [(1946, 2100, "Boston Celtics", "Boston Celtics")],
    "BUF": [(1970, 1977, "Buffalo Braves", "LA Clippers")],
    "CAP": [(1973, 1973, "Capital Bullets", "Washington Wizards")],
    "CHA": [(2004, 2013, "Charlotte Bobcats", "Charlotte Hornets"), (2014, 2100, "Charlotte Hornets", "Charlotte Hornets")],
    "CHH": [(1988, 2001, "Charlotte Hornets", "Charlotte Hornets")],
    "CHI": [(1966, 2100, "Chicago Bulls", "Chicago Bulls")],
    "CHP": [(1961, 1961, "Chicago Packers", "Washington Wizards")],
    "CHS": [(1946, 1949, "Chicago Stags", "Chicago Stags")],
    "CHZ": [(1962, 1962, "Chicago Zephyrs", "Washington Wizards")],
    "CIN": [(1957, 1971, "Cincinnati Royals", "Sacramento Kings")],
    "CLE": [(1970, 2100, "Cleveland Cavaliers", "Cleveland Cavaliers")],
    "CLR": [(1946, 1946, "Cleveland Rebels", "Cleveland Rebels")],
    "DAL": [(1980, 2100, "Dallas Mavericks", "Dallas Mavericks")],
    "DEF": [(1946, 1946, "Detroit Falcons", "Detroit Falcons")],
    "DEN": [(1976, 2100, "Denver Nuggets", "Denver Nuggets")],
    "DET": [(1957, 2100, "Detroit Pistons", "Detroit Pistons")],
    "DN": [(1949, 1949, "Denver Nuggets", "Denver Nuggets")],
    "FTW": [(1948, 1956, "Fort Wayne Pistons", "Detroit Pistons")],
    "GOS": [(1971, 1995, "Golden State Warriors", "Golden State Warriors")],
    "GSW": [(1996, 2100, "Golden State Warriors", "Golden State Warriors")],
    "HOU": [(1971, 2100, "Houston Rockets", "Houston Rockets")],
    "HUS": [(1946, 1946, "Toronto Huskies", "Toronto Huskies")],
    "IND": [(1976, 2100, "Indiana Pacers", "Indiana Pacers")],
    "INO": [(1949, 1952, "Indianapolis Olympians", "Indianapolis Olympians")],
    "JET": [(1948, 1948, "Indianapolis Jets", "Indianapolis Jets")],
    "KCK": [(1972, 1974, "Kansas City-Omaha Kings", "Sacramento Kings"), (1975, 1984, "Kansas City Kings", "Sacramento Kings")],
    "LAC": [(1984, 2014, "Los Angeles Clippers", "LA Clippers"), (2015, 2100, "LA Clippers", "LA Clippers")],
    "LAL": [(1960, 2100, "Los Angeles Lakers", "Los Angeles Lakers")],
    "MEM": [(2001, 2100, "Memphis Grizzlies", "Memphis Grizzlies")],
    "MIA": [(1988, 2100, "Miami Heat", "Miami Heat")],
    "MIH": [(1951, 1954, "Milwaukee Hawks", "Atlanta Hawks")],
    "MIL": [(1968, 2100, "Milwaukee Bucks", "Milwaukee Bucks")],
    "MIN": [(1989, 2100, "Minnesota Timberwolves", "Minnesota Timberwolves")],
    "MNL": [(1948, 1959, "Minneapolis Lakers", "Los Angeles Lakers")],
    "NJN": [(1977, 2011, "New Jersey Nets", "Brooklyn Nets")],
    "NOH": [(2002, 2004, "New Orleans Hornets", "New Orleans Pelicans"), (2007, 2012, "New Orleans Hornets", "New Orleans Pelicans")],
    "NOJ": [(1974, 1978, "New Orleans Jazz", "Utah Jazz")],
    "NOK": [(2005, 2006, "New Orleans/Oklahoma City Hornets", "New Orleans Pelicans")],
    "NOP": [(2013, 2100, "New Orleans Pelicans", "New Orleans Pelicans")],
    "NYK": [(1946, 2100, "New York Knicks", "New York Knicks")],
    "NYN": [(1976, 1976, "New York Nets", "Brooklyn Nets")],
    "OKC": [(2008, 2100, "Oklahoma City Thunder", "Oklahoma City Thunder")],
    "ORL": [(1989, 2100, "Orlando Magic", "Orlando Magic")],
    "PHI": [(1996, 2100, "Philadelphia 76ers", "Philadelphia 76ers")],
    "PHL": [(1963, 1995, "Philadelphia 76ers", "Philadelphia 76ers")],
    "PHW": [(1946, 1961, "Philadelphia Warriors", "Golden State Warriors")],
    "PHX": [(1968, 2100, "Phoenix Suns", "Phoenix Suns")],
    "PIT": [(1946, 1946, "Pittsburgh Ironmen", "Pittsburgh Ironmen")],
    "POR": [(1970, 2100, "Portland Trail Blazers", "Portland Trail Blazers")],
    "PRO": [(1946, 1948, "Providence Steamrollers", "Providence Steamrollers")],
    "ROC": [(1948, 1956, "Rochester Royals", "Sacramento Kings")],
    "SAC": [(1985, 2100, "Sacramento Kings", "Sacramento Kings")],
    "SAN": [(1976, 1995, "San Antonio Spurs", "San Antonio Spurs")],
    "SAS": [(1996, 2100, "San Antonio Spurs", "San Antonio Spurs")],
    "SDC": [(1978, 1983, "San Diego Clippers", "LA Clippers")],
    "SDR": [(1967, 1970, "San Diego Rockets", "Houston Rockets")],
    "SEA": [(1967, 2007, "Seattle SuperSonics", "Oklahoma City Thunder")],
    "SFW": [(1962, 1970, "San Francisco Warriors", "Golden State Warriors")],
    "SHE": [(1949, 1949, "Sheboygan Red Skins", "Sheboygan Red Skins")],
    "STL": [(1955, 1967, "St. Louis Hawks", "Atlanta Hawks")],
    "SYR": [(1949, 1962, "Syracuse Nationals", "Philadelphia 76ers")],
    "TCB": [(1949, 1950, "Tri-Cities Blackhawks", "Atlanta Hawks")],
    "TOR": [(1995, 2100, "Toronto Raptors", "Toronto Raptors")],
    "UTA": [(1996, 2100, "Utah Jazz", "Utah Jazz")],
    "UTH": [(1979, 1995, "Utah Jazz", "Utah Jazz")],
    "VAN": [(1995, 2000, "Vancouver Grizzlies", "Memphis Grizzlies")],
    "WAS": [(1946, 1950, "Washington Capitols", "Washington Capitols"), (1974, 1996, "Washington Bullets", "Washington Wizards"), (1997, 2100, "Washington Wizards", "Washington Wizards")],
    "WAT": [(1949, 1949, "Waterloo Hawks", "Waterloo Hawks")],
}


def team_then(code, season):
    """(name in that season, franchise today) for a box score's three-letter code."""
    for a, b, name, fr in CODES[code]:
        if a <= season <= b:
            return name, fr
    raise ValueError(f"No team {code} in {season}")


_LINEAGE = {}
for _rows in CODES.values():
    for _a, _b, _n, _f in _rows:
        _LINEAGE.setdefault(_n, []).append((_a, _b, _f))


def city_label(name):
    """'Seattle SuperSonics' -> 'Seattle': the short label active-state.json has always used."""
    if name in ("Los Angeles Lakers", "LA Clippers"):
        return "LA " + name.rsplit(" ", 1)[1]
    return name[:-len(" Trail Blazers")] if name.endswith(" Trail Blazers") else name.rsplit(" ", 1)[0]


# the 30 modern franchises: every code still in use. Not from CLEAN_MAP, which leaves out the cities
# that had two clubs (on Jan. 1, 2027 that dropped the Bulls, the Bucks and the Pelicans).
FRANCHISES = sorted({f for rows in CODES.values() for a, b, n, f in rows if b == 2100})
assert len(FRANCHISES) == 30, FRANCHISES


def team_slug(t):
    return re.sub(r"[^a-z0-9]+", "-", str(t).lower()).strip("-")


def nba_season(label, year, month):
    """season-start year for a (year, month); July+ belongs to that calendar year."""
    return year if month >= 7 else year - 1


def franchise_of(team_disp, season):
    for a, b, fr in _LINEAGE.get(team_disp, ()):          # a full name, as prepare_data.py writes them
        if a <= season <= b:
            return fr
    if team_disp in SPLITS:
        for smax, fr in SPLITS[team_disp]:
            if season <= smax:
                return fr
    return CLEAN_MAP[team_disp]


def add_franchise(df):
    """Return a copy of df with `season` and `franchise` columns (vectorized)."""
    gd = df["gameDate"]
    season = gd.dt.year.where(gd.dt.month >= 7, gd.dt.year - 1)
    fr = df["team_disp"].map(CLEAN_MAP)          # NaN for the 5 ambiguous labels and for full names
    for name in set(df.loc[fr.isna(), "team_disp"].unique()) & set(_LINEAGE):
        m = df["team_disp"].eq(name)
        for a, b, frname in _LINEAGE[name]:
            fr = fr.mask(m & season.between(a, b), frname)
    for label, rules in SPLITS.items():
        m = df["team_disp"].eq(label)
        for smax, frname in rules:
            fr = fr.mask(m & (season <= smax) & fr.isna(), frname)
    out = df.copy()
    out["season"] = season
    out["franchise"] = fr
    if out["franchise"].isna().any():
        bad = sorted(out.loc[out["franchise"].isna(), "team_disp"].unique())
        raise ValueError(f"Unmapped team_disp labels: {bad}")
    return out


def redirect_target(team_disp):
    """franchise a legacy city-era slug should redirect to."""
    return REDIRECT_MODERN.get(team_disp, CLEAN_MAP.get(team_disp))
