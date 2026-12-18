"""
export_nba_boxscores.py - 2026-27 regular-season box scores for Alberto's BoxScoreLab
(73-9, Beat the 1992 Dream Team, Daily Dream Team), in the row format of
aderoa/nba-boxscores.

Reads only what bdl_season.py already pulled and mapped this run (no Ball Don't Lie
call, no key): the cache in data/bdl-cache/ and the id maps in data/bdl/. Writes

  exports/nba-boxscores/data/<end year>/boxscores.ndjson   one line per player per game
  exports/nba-boxscores/data/<end year>/games.ndjson       one line per game
  exports/nba-boxscores/manifest.json                      what is in it, what was left out

The folder layout is nba-boxscores' own (data/2027/ = 2026-27, by season END year), so
BoxScoreLab's build_databin.py reads it with the same code, from
https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/

Rows match aderoa/nba-boxscores scripts/update_boxscores.py (rows_from_player_rows,
games_from_team_rows) key for key and in the same order:
  - ids: NBA.com game ids and person ids, through the same maps Stat Streaks uses;
  - name: as nba-boxscores spells it when he is already in that archive
    (data/bdl/nba-boxscores-names.json), else the NBA.com name from the id map;
  - min: whole minutes, rounded (as stats.nba.com leaguegamelog gives them);
  - pm: plus-minus if Ball Don't Lie sends it, else null (a genuine absence, as there).
Regular season only: the NBA Cup Championship, play-in and playoffs are left out
(Cup group and knockout games stay, as in the official regular season). Did-not-play
lines are left out, as leaguegamelog leaves them out; a 0:00 line stays when he was on
the floor (a recorded stat, or NBA.com lists him as having played: same rule as Stat
Streaks). Games without an NBA.com game id yet, and players without an NBA.com id,
are left out and counted in the manifest; the next night picks them up.

  python scripts/export_nba_boxscores.py
Exit: 0 ok (also when there is nothing to export), 1 failed.
"""
import os
import sys
import json

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import bdl_season as S  # noqa: E402

OUT_DIR = os.path.join(BASE, "exports", "nba-boxscores")
NAMES = os.path.join(BASE, "data", "bdl", "nba-boxscores-names.json")
PUBLIC_URL = "https://jsierrahoopshype.github.io/nba-stat-streaks/exports/nba-boxscores/data/"


def whole_minutes(secs):
    return int(secs / 60 + 0.5)


def opt_int(v):
    """Number or null, never a guess: nba-boxscores keeps genuine absences as null."""
    if v is None or v == "":
        return None
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None


def export_season(cache, season, pmap, gmap, submin, names):
    """(games, rows, report) for one season, regular season only."""
    sy = season + 1
    counted, _ = S.counted_games(cache, season)
    games, rows = [], []
    rep = {"no_nba_game_id": 0, "players_without_nba_id": 0, "player_lines_left_out": 0,
           "dnp_lines_left_out": 0, "postseason_games_left_out": 0}
    unmatched = set()
    for gid, g, stype in counted:
        if stype != "RS":
            rep["postseason_games_left_out"] += 1
            continue
        nba_gid = (gmap.get(gid) or {}).get("nba_id")
        if not nba_gid:
            rep["no_nba_game_id"] += 1
            continue
        nba_gid = str(nba_gid).zfill(10)
        lines = cache["stats"].get(gid, [])
        game_rows, seen = [], set()
        for r in lines:
            if not S.played(r) and f"{gid}:{r['pid']}" not in submin:
                rep["dnp_lines_left_out"] += 1
                continue
            m = pmap.get(str(r["pid"]))
            if not m:
                unmatched.add(r["pid"])
                rep["player_lines_left_out"] += 1
                continue
            if m["nba_id"] in seen:
                continue
            seen.add(m["nba_id"])
            team = r["team"]
            home = team == g["home"]
            n = S.num
            game_rows.append({
                "gameId": nba_gid, "date": g["date"], "sy": sy,
                "team": team, "opp": g["vis"] if home else g["home"], "homeGame": 1 if home else 0,
                "personId": int(m["nba_id"]),
                "name": names.get(str(m["nba_id"])) or m["name"],
                "min": whole_minutes(S.minutes_seconds(r["min"])),
                "fgm": n(r.get("fgm")), "fga": n(r.get("fga")),
                "tpm": n(r.get("fg3m")), "tpa": n(r.get("fg3a")),
                "ftm": n(r.get("ftm")), "fta": n(r.get("fta")),
                "oreb": n(r.get("oreb")), "dreb": n(r.get("dreb")),
                "reb": n(r.get("reb")), "ast": n(r.get("ast")),
                "stl": n(r.get("stl")), "blk": n(r.get("blk")),
                "tov": n(r.get("turnover")), "pf": n(r.get("pf")),
                "pts": n(r.get("pts")), "pm": opt_int(r.get("plus_minus")),
            })
        # Final score from Ball Don't Lie; if it is missing, the team's points from
        # every line of the game (unmatched players included), which is the same number.
        def score(key, team):
            v = opt_int(g.get(key))
            return v if v is not None else sum(S.num(x.get("pts")) for x in lines if x["team"] == team)
        games.append({"gameId": nba_gid, "date": g["date"], "sy": sy, "home": g["home"], "away": g["vis"],
                      "homeScore": score("home_score", g["home"]), "awayScore": score("vis_score", g["vis"])})
        game_rows.sort(key=lambda x: (x["team"] or "", -x["min"], x["personId"]))
        rows.extend(game_rows)
    games.sort(key=lambda x: (x["date"], x["gameId"]))
    rows.sort(key=lambda x: (x["date"], x["gameId"], x["team"] or ""))   # stable: keeps the per-team order
    rep["players_without_nba_id"] = len(unmatched)
    return games, rows, rep


def write_ndjson(path, items):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, separators=(",", ":"), ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def main():
    pmap = S.load_json(S.PLAYER_MAP, {})
    gmap = S.load_json(S.GAME_MAP, {})
    submin = S.load_json(S.SUB_MINUTE, {})
    names = S.load_json(NAMES, {}).get("names", {})
    current = S.nba_season(S.eastern_yesterday())
    manifest = {
        "about": "2026-27 on: NBA regular-season box scores in the row format of aderoa/nba-boxscores "
                 "(data/<season end year>/boxscores.ndjson + games.ndjson). Source: Ball Don't Lie, "
                 "mapped to NBA.com game and person ids. Regular season only; NBA Cup Championship, "
                 "play-in and playoffs left out. Rebuilt in full every night by "
                 "jsierrahoopshype/nba-stat-streaks (streaks-bdl-nightly.yml).",
        "base_url": PUBLIC_URL,
        "seasons": {},
    }
    wrote = 0
    for season in range(S.FIRST_SEASON, current + 1):
        cache = S.load_cache(season)
        if cache is None:
            print(f"{S.season_label(season)}: no Ball Don't Lie cache this run; nothing exported", flush=True)
            continue
        games, rows, rep = export_season(cache, season, pmap, gmap, submin, names)
        sy = season + 1
        d = os.path.join(OUT_DIR, "data", str(sy))
        write_ndjson(os.path.join(d, "games.ndjson"), games)
        write_ndjson(os.path.join(d, "boxscores.ndjson"), rows)
        wrote += 1
        through = max((g["date"] for g in games), default=None)
        manifest["seasons"][str(sy)] = dict({
            "season": S.season_label(season), "games": len(games), "player_lines": len(rows),
            "players": len({r["personId"] for r in rows}), "through": through,
            "boxscores": f"{PUBLIC_URL}{sy}/boxscores.ndjson", "games_file": f"{PUBLIC_URL}{sy}/games.ndjson",
            "plus_minus": "from Ball Don't Lie" if any(r["pm"] is not None for r in rows) else "null (not sent)",
        }, left_out=rep)
        print(f"{S.season_label(season)}: exported {len(games)} games, {len(rows)} player lines, "
              f"through {through}; left out: {rep}", flush=True)
    if wrote:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
