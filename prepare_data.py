"""
prepare_data.py — build the engine's input files from the box scores on file.

The engine (build_streaks.load_appearances, build_site.load_flags) reads
PlayerStatistics.csv, Players.csv and nationalities.csv from NBA_STREAKS_DATA.
This writes those three files to data/build/ (gitignored) from:

  history/games/<season>.csv.gz          every box score from 1946-47 to 2025-26, checked against
                                         Ball Don't Lie (the Head to Head section's file; see
                                         history/SOURCES.md). An empty cell is a stat nobody kept
  history/names.csv.gz                   the name each player's page address was made from
  history/Players.csv.gz                 personId, names, country (flags)
  history/nationalities.csv.gz           nationality lookup used for flags
  season files from 2026-27 on           Ball Don't Lie box scores (bdl_season.py)
  exports/nba-boxscores/data/<year>/     the same season's scores, home teams and threes tried

Regular season (game ids 002...) and playoffs (004...) only. Play-in games (005...) and the
NBA Cup final (006...) count in neither.

  python prepare_data.py            # writes data/build/, prints the data range
Then run the builders with NBA_STREAKS_DATA=data/build (nightly_build.py does this).
"""
import glob
import json
import os
import sys
import gzip
import shutil
import datetime

import pandas as pd

import franchises as FR

BASE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(BASE, "history")
OUT = os.path.join(BASE, "data", "build")
FIRST_FILE_SEASON = 2026          # 2026-27: first season read from the season file

GAME_TYPE = {"RS": "Regular Season", "PO": "Playoffs"}
STATS = {"pts": "points", "ast": "assists", "blk": "blocks", "stl": "steals", "tpm": "threePointersMade",
         "reb": "reboundsTotal", "fga": "fieldGoalsAttempted", "fta": "freeThrowsAttempted", "tpa": "threePointersAttempted"}
COLS = ["firstName", "lastName", "personId", "gameId", "gameType", "gameDate", "numMinutes", *STATS.values(),
        "playerteamId", "teamFull", "oppFull", "home", "teamScore", "oppScore", "played"]
# a box score without minutes: before this season 0 means nobody wrote them down, later a few seconds
MINUTES_KEPT = 1986


def nba_season(d):
    return d.year if d.month >= 7 else d.year - 1


def season_label(y):
    return f"{y}-{(y + 1) % 100:02d}"


def load_season_files(today):
    """All published season files from 2026-27 through the season in progress."""
    import fetch_nightly as F
    frames = []
    for y in range(FIRST_FILE_SEASON, nba_season(today) + 1):
        df, published = F.load_season(season_label(y))
        df = df[df["SEASON_TYPE"].isin(GAME_TYPE)]
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def team_columns(out, team, opp, season):
    """Names as they were that season, and one number per franchise and season pair."""
    seen = {k: FR.team_then(*k) for k in set(zip(team, season)) | set(zip(opp, season))}
    out["teamFull"] = [seen[k][0] for k in zip(team, season)]
    out["oppFull"] = [seen[k][0] for k in zip(opp, season)]
    codes = {c: i for i, c in enumerate(sorted(FR.CODES))}
    out["playerteamId"] = [codes[c] for c in team]
    return out


def split_names(pid, names):
    full = pid.map(names).fillna("").astype(str).str.split(" ", n=1, expand=True).reindex(columns=[0, 1]).fillna("")
    return full[0].to_numpy(), full[1].to_numpy()


def load_history(names):
    frames = []
    for p in sorted(glob.glob(os.path.join(HIST, "games", "*.csv.gz"))):
        d = pd.read_csv(p, dtype={"gid": str})
        d = d[d["gid"].str[:3].isin(("002", "004"))]
        frames.append(d.assign(season=int(os.path.basename(p)[:4])))
    d = pd.concat(frames, ignore_index=True)
    for pid, name in d.drop_duplicates("pid", keep="last")[["pid", "name"]].itertuples(index=False):
        names.setdefault(int(pid), name)
    first, last = split_names(d["pid"], names)
    mins = pd.to_numeric(d["min"], errors="coerce").fillna(0.0)
    out = pd.DataFrame({"firstName": first, "lastName": last, "personId": d["pid"], "gameId": d["gid"].str.lstrip("0"),
                        "gameType": d["gid"].str[2].map({"2": "Regular Season", "4": "Playoffs"}), "gameDate": d["date"],
                        "numMinutes": mins.mask((mins <= 0) & (d["season"] >= MINUTES_KEPT), 0.1),
                        **{STATS[k]: d[k] for k in STATS}, "home": d["home"], "teamScore": d["ts"], "oppScore": d["os"], "played": 1})
    return team_columns(out, d["team"], d["opp"], d["season"])[COLS]


def load_exports(y):
    """{game: (home, away, home score, away score)} and {(game, player): threes tried} for a season in the export."""
    base = os.path.join(BASE, "exports", "nba-boxscores", "data", str(y + 1))
    games, tried = {}, {}
    try:
        with open(os.path.join(base, "games.ndjson"), encoding="utf-8") as f:
            for r in map(json.loads, f):
                games[r["gameId"].lstrip("0")] = (r["home"], r["away"], r["homeScore"], r["awayScore"])
        with open(os.path.join(base, "boxscores.ndjson"), encoding="utf-8") as f:
            for r in map(json.loads, f):
                tried[(r["gameId"].lstrip("0"), r["personId"])] = r["tpa"]
    except OSError:
        pass
    return games, tried


def convert(season, names):
    """Season-file rows -> the engine's columns."""
    if season.empty:
        return pd.DataFrame(columns=COLS)
    season = season.reset_index(drop=True)
    pid = season["PLAYER_ID"].astype(int)
    for p, n in zip(pid, season["PLAYER_NAME"].fillna("").astype(str)):
        names.setdefault(int(p), n)
    first, last = split_names(pid, names)
    gid = season["GAME_ID"].astype(str).str.lstrip("0")
    num = lambda c: pd.to_numeric(season[c], errors="coerce")
    years = pd.to_datetime(season["GAME_DATE"].astype(str))
    sy = years.dt.year.where(years.dt.month >= 7, years.dt.year - 1)
    games, tried = {}, {}
    for y in sorted(set(sy)):
        g, t = load_exports(int(y))
        games.update(g), tried.update(t)
    team = season["TEAM_ABBREVIATION"].astype(str)
    both = season.assign(g=gid).drop_duplicates(["g", "TEAM_ABBREVIATION"]).groupby("g")["TEAM_ABBREVIATION"].agg(list).to_dict()
    opp = [next((x for x in both[g] if x != t), t) for g, t in zip(gid, team)]
    gm = [games.get(g) for g in gid]
    # The export has the regular season only. For the playoffs the season file says who was at
    # home ("BOS vs. NYK"), and the players' points add up to the score.
    at_home = season["MATCHUP"].astype(str).str.contains(" vs. ", regex=False) if "MATCHUP" in season else [None] * len(season)
    pts = num("PTS").groupby([gid, team]).sum().to_dict()
    gm = [x or (None if h is None else (t, o, pts.get((g, t)), pts.get((g, o))) if h else (o, t, pts.get((g, o)), pts.get((g, t))))
          for x, h, g, t, o in zip(gm, at_home, gid, team, opp)]
    side = [None if not x else t == x[0] for x, t in zip(gm, team)]
    mins = num("MIN").fillna(0.0).astype(float)
    out = pd.DataFrame({
        "firstName": first, "lastName": last, "personId": pid, "gameId": gid, "gameType": season["SEASON_TYPE"].map(GAME_TYPE),
        "gameDate": season["GAME_DATE"].astype(str),
        # The season file lists only players who played. Someone on the floor for a few seconds has MIN 0 there.
        "numMinutes": mins.mask(mins <= 0, 0.1),
        "points": num("PTS"), "assists": num("AST"), "blocks": num("BLK"), "steals": num("STL"), "threePointersMade": num("FG3M"),
        "reboundsTotal": num("REB"), "fieldGoalsAttempted": num("FGA"), "freeThrowsAttempted": num("FTA"),
        "threePointersAttempted": [tried.get(k) for k in zip(gid, pid)],
        "home": [None if h is None else int(h) for h in side],
        "teamScore": [None if h is None else x[2] if h else x[3] for x, h in zip(gm, side)],
        "oppScore": [None if h is None else x[3] if h else x[2] for x, h in zip(gm, side)], "played": 1})
    return team_columns(out, team, opp, sy)[COLS]


def main(today=None):
    today = today or datetime.date.today()
    os.makedirs(OUT, exist_ok=True)
    nm = pd.read_csv(os.path.join(HIST, "names.csv.gz"))
    names = dict(zip(nm["personId"].astype(int), nm["name"].astype(str)))
    hist = load_history(names)
    print(f"history: {len(hist):,} rows, {hist['gameId'].nunique():,} games, {hist['gameDate'].min()} to {hist['gameDate'].max()}")

    season = load_season_files(today)
    new = convert(season, names)
    if len(new):
        print(f"season files: {len(new):,} rows, {new['gameDate'].min()} to {new['gameDate'].max()}, "
              f"{season['GAME_ID'].nunique()} games")
    allrows = pd.concat([hist, new], ignore_index=True)
    allrows.to_csv(os.path.join(OUT, "PlayerStatistics.csv"), index=False)

    pl = pd.read_csv(os.path.join(HIST, "Players.csv.gz"), low_memory=False)
    add = allrows[~allrows["personId"].isin(set(pl["personId"].astype(int)))].drop_duplicates("personId")
    if len(add):
        pl = pd.concat([pl, pd.DataFrame({"personId": add["personId"], "firstName": add["firstName"],
                                          "lastName": add["lastName"], "country": ""})], ignore_index=True)
        print(f"players: {len(add)} without a country on file (no flag)")
    pl.to_csv(os.path.join(OUT, "Players.csv"), index=False)

    with gzip.open(os.path.join(HIST, "nationalities.csv.gz"), "rb") as src, \
            open(os.path.join(OUT, "nationalities.csv"), "wb") as dst:
        shutil.copyfileobj(src, dst)
    print(f"wrote {OUT}/PlayerStatistics.csv ({len(allrows):,} rows), Players.csv, nationalities.csv")
    return OUT


if __name__ == "__main__":
    main()
    sys.exit(0)
