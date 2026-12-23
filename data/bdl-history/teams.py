"""
teams.py - franchise codes and the name each franchise used in each season.

Seasons are END years (1996 = 1995-96), as in data.bin. The names are written out by
hand; compare.py checks every one against history/ (which stores era names).
"""
ERA_NAMES = {
    "ATL": [(1950, 1951, "Tri-Cities Blackhawks"), (1952, 1955, "Milwaukee Hawks"),
            (1956, 1968, "St. Louis Hawks"), (1969, 9999, "Atlanta Hawks")],
    "BOS": [(1947, 9999, "Boston Celtics")],
    "BKN": [(1977, 1977, "New York Nets"), (1978, 2012, "New Jersey Nets"), (2013, 9999, "Brooklyn Nets")],
    "CHA": [(1989, 2002, "Charlotte Hornets"), (2005, 2014, "Charlotte Bobcats"), (2015, 9999, "Charlotte Hornets")],
    "CHI": [(1967, 9999, "Chicago Bulls")],
    "CLE": [(1971, 9999, "Cleveland Cavaliers")],
    "DAL": [(1981, 9999, "Dallas Mavericks")],
    "DEN": [(1977, 9999, "Denver Nuggets")],
    "DET": [(1949, 1957, "Fort Wayne Pistons"), (1958, 9999, "Detroit Pistons")],
    "GSW": [(1947, 1962, "Philadelphia Warriors"), (1963, 1971, "San Francisco Warriors"),
            (1972, 9999, "Golden State Warriors")],
    "HOU": [(1968, 1971, "San Diego Rockets"), (1972, 9999, "Houston Rockets")],
    "IND": [(1977, 9999, "Indiana Pacers")],
    "LAC": [(1971, 1978, "Buffalo Braves"), (1979, 1984, "San Diego Clippers"), (1985, 9999, "Los Angeles Clippers")],
    "LAL": [(1949, 1960, "Minneapolis Lakers"), (1961, 9999, "Los Angeles Lakers")],
    "MEM": [(1996, 2001, "Vancouver Grizzlies"), (2002, 9999, "Memphis Grizzlies")],
    "MIA": [(1989, 9999, "Miami Heat")],
    "MIL": [(1969, 9999, "Milwaukee Bucks")],
    "MIN": [(1990, 9999, "Minnesota Timberwolves")],
    "NOP": [(2003, 2005, "New Orleans Hornets"), (2006, 2007, "New Orleans/Oklahoma City Hornets"),
            (2008, 2013, "New Orleans Hornets"), (2014, 9999, "New Orleans Pelicans")],
    "NYK": [(1947, 9999, "New York Knicks")],
    "OKC": [(1968, 2008, "Seattle SuperSonics"), (2009, 9999, "Oklahoma City Thunder")],
    "ORL": [(1990, 9999, "Orlando Magic")],
    "PHI": [(1950, 1963, "Syracuse Nationals"), (1964, 9999, "Philadelphia 76ers")],
    "PHX": [(1969, 9999, "Phoenix Suns")],
    "POR": [(1971, 9999, "Portland Trail Blazers")],
    "SAC": [(1949, 1957, "Rochester Royals"), (1958, 1972, "Cincinnati Royals"),
            (1973, 1975, "Kansas City-Omaha Kings"), (1976, 1985, "Kansas City Kings"), (1986, 9999, "Sacramento Kings")],
    "SAS": [(1977, 9999, "San Antonio Spurs")],
    "TOR": [(1996, 9999, "Toronto Raptors")],
    "UTA": [(1975, 1979, "New Orleans Jazz"), (1980, 9999, "Utah Jazz")],
    "WAS": [(1962, 1962, "Chicago Packers"), (1963, 1963, "Chicago Zephyrs"), (1964, 1973, "Baltimore Bullets"),
            (1974, 1974, "Capital Bullets"), (1975, 1997, "Washington Bullets"), (1998, 9999, "Washington Wizards")],
    # Folded teams, not part of any current franchise (codes as in nba-player-data)
    "AND": [(1950, 1950, "Anderson Packers")],
    "BAL": [(1948, 1955, "Baltimore Bullets")],
    "CHS": [(1947, 1950, "Chicago Stags")],
    "CLR": [(1947, 1947, "Cleveland Rebels")],
    "DNN": [(1950, 1950, "Denver Nuggets")],
    "DTF": [(1947, 1947, "Detroit Falcons")],
    "INJ": [(1949, 1949, "Indianapolis Jets")],
    "INO": [(1950, 1953, "Indianapolis Olympians")],
    "PIT": [(1947, 1947, "Pittsburgh Ironmen")],
    "PRO": [(1947, 1949, "Providence Steamrollers")],
    "SHE": [(1950, 1950, "Sheboygan Red Skins")],
    "STB": [(1947, 1950, "St. Louis Bombers")],
    "TOH": [(1947, 1947, "Toronto Huskies")],
    "WAT": [(1950, 1950, "Waterloo Hawks")],
    "WSC": [(1947, 1951, "Washington Capitols")],
}

NICK = {   # one meaning in every season
    "Celtics": "BOS", "Nets": "BKN", "Bulls": "CHI", "Cavaliers": "CLE", "Mavericks": "DAL", "Pistons": "DET",
    "Warriors": "GSW", "Rockets": "HOU", "Pacers": "IND", "Clippers": "LAC", "Braves": "LAC", "Lakers": "LAL",
    "Grizzlies": "MEM", "Heat": "MIA", "Bucks": "MIL", "Timberwolves": "MIN", "Pelicans": "NOP", "Knicks": "NYK",
    "Thunder": "OKC", "SuperSonics": "OKC", "Magic": "ORL", "76ers": "PHI", "Sixers": "PHI", "Nationals": "PHI",
    "Suns": "PHX", "Trail Blazers": "POR", "Kings": "SAC", "Royals": "SAC", "Spurs": "SAS", "Raptors": "TOR",
    "Jazz": "UTA", "Wizards": "WAS", "Zephyrs": "WAS", "Hawks": "ATL", "Blackhawks": "ATL", "Bobcats": "CHA",
    "Hornets (1988)": "CHA", "Bullets (BAA)": "BAL", "Nuggets (1950)": "DNN", "Stags": "CHS", "Rebels": "CLR",
    "Falcons": "DTF", "Jets": "INJ", "Olympians": "INO", "Ironmen": "PIT", "Steamrollers": "PRO",
    "Steam Rollers": "PRO", "Steamroller": "PRO", "Red Skins": "SHE", "Redskins": "SHE", "Bombers": "STB",
    "Huskies": "TOH", "Capitols": "WSC",
}


def code(nick, sy, city=""):
    """Franchise code for a nickname in a season (city only where the nickname is shared)."""
    nick, city = str(nick).strip(), str(city)
    if nick == "Hornets":
        return "NOP" if ("New Orleans" in city or "Oklahoma" in city) else "CHA"
    if nick == "Bullets":
        return "BAL" if sy <= 1955 else "WAS"
    if nick == "Nuggets":
        return "DNN" if sy <= 1950 else "DEN"
    if nick == "Packers":
        return "AND" if sy <= 1950 else "WAS"
    if nick == "Hawks" and sy == 1950:
        return "WAT"            # the other 1949-50 "Hawks" are the Tri-Cities Blackhawks
    return NICK.get(nick)


def era_name(franchise, sy):
    for a, b, name in ERA_NAMES.get(franchise, []):
        if a <= sy <= b:
            return name
    return None
