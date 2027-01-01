"""
finder_data.py: what the hoopsmatic.com Worker reads to answer the streak finder
(/api/streak-finder) and to draw a box score page (/streaks-droughts/games/<game id>.html).
The reader's browser never loads these files: it gets the answer.

  data/clubs.json          {code: [[first season, last, name then, team page or "", logo]]}
  data/finder/h/           1946-47 to 2025-26, written when history/games/ changes (--history)
  data/finder/s/           this season, every night
  data/finder/about.json   through, season, and rows and a fingerprint for each part: the Worker
                           asks for the files by fingerprint, so it never mixes two nights
  data/templates/game.html the box score page with {{places}} to fill

Each of h/ and s/ holds gzip files. Rows are appearances sorted by player, date and game:
  players.json.gz  [[player id, name, page or 0, photo or 0, first row, rows]]
  games.json.gz    {"gid":[...],"day":[...],"home":[...],"away":[...],"po":"0101..."}; day counts
                   from 1946-01-01, home and away are positions in "clubs": ["BOS", ...]
  game.bin.gz      uint32 per row: position in games.json * 2, + 1 when his team was at home
  playoffs.csv.gz  (s/ only) this season's playoff lines in the columns of history/games/, for the
                   box score pages: the export has the regular season only
  <stat>.bin.gz    one byte per row; 255 is unknown (streak_core.known_masks for the six main stats)
"""
import gzip
import hashlib
import json
import os

import numpy as np
import pandas as pd

import words as W
from franchises import CODES, FRANCHISES, team_slug
from look import bar, logo_file, search
from streak_core import STAT_COLS

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "data", "finder")
SHORT = {"points": "pts", "reboundsTotal": "reb", "assists": "ast", "steals": "stl", "blocks": "blk", "threePointersMade": "tpm"}
ZERO = pd.Timestamp("1946-01-01")


HASH = {}


def put(path, data):
    HASH.setdefault(os.path.basename(os.path.dirname(path)), hashlib.sha256()).update(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0, compresslevel=9) as z:
        z.write(data)


def packed(o):
    return json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def write_clubs():
    out = {c: [[a, b, n, team_slug(f) if f in FRANCHISES else "", logo_file(n, a)] for a, b, n, f in rows] for c, rows in CODES.items()}
    with open(os.path.join(BASE, "data", "clubs.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(packed(out).decode() + "\n")


def write_part(df, look, where):
    """df: streak_core.prepare() rows of the regular season and playoffs."""
    d = df.sort_values(["personId", "day", "gameId"], kind="stable").reset_index(drop=True)
    codes = sorted(CODES)
    own = d["playerteamId"].to_numpy()                     # prepare_data.py numbers the codes the same way
    home = d["home"].to_numpy() == 1
    g = pd.DataFrame({"gid": d["gameId"].astype("int64"), "day": d["day"], "po": (d["gameType"] != "Regular Season").astype(int), "own": own, "home": home})
    a = g[g["home"]].drop_duplicates("gid").set_index("gid")["own"]
    b = g[~g["home"]].drop_duplicates("gid").set_index("gid")["own"]
    games = g.drop_duplicates("gid").sort_values(["day", "gid"]).reset_index(drop=True)
    at = pd.Series(np.arange(len(games)), index=games["gid"])
    day = (pd.to_datetime(games["day"]) - ZERO).dt.days
    put(os.path.join(OUT, where, "games.json.gz"), packed({
        "clubs": codes, "gid": games["gid"].tolist(), "day": day.tolist(), "home": games["gid"].map(a).fillna(-1).astype(int).tolist(),
        "away": games["gid"].map(b).fillna(-1).astype(int).tolist(), "po": "".join(map(str, games["po"]))}))
    pid = d["personId"].to_numpy()
    first = np.flatnonzero(np.r_[True, pid[1:] != pid[:-1]])
    size = np.diff(np.r_[first, len(pid)])
    rows = []
    for f, n in zip(first, size):
        p = int(pid[f])
        s = look.slug(p) + ".html"
        rows.append([p, look.names[p], s[:-5] if s in look.pages else 0, look.hs.get(p, 0), int(f), int(n)])
    put(os.path.join(OUT, where, "players.json.gz"), packed(rows))
    put(os.path.join(OUT, where, "game.bin.gz"), (g["gid"].map(at).to_numpy().astype("<u4") * 2 + home).astype("<u4").tobytes())
    for c in STAT_COLS:
        put(os.path.join(OUT, where, SHORT[c] + ".bin.gz"), np.where(d["k_" + c], d[c].clip(0, 254), 255).astype("u1").tobytes())
    put(os.path.join(OUT, where, "tpa.bin.gz"), np.where(d["tried"] >= 0, d["tried"], 255).astype("u1").tobytes())
    put(os.path.join(OUT, where, "min.bin.gz"), np.where(d["mins"] > 0, np.minimum(d["mins"].round(), 254), 255).astype("u1").tobytes())
    return len(d)


def write_playoffs(d, look):
    """This season's playoff box scores; the file is there from the first playoff game on."""
    p = d[(d["gameType"] != "Regular Season") & (d["home"] >= 0) & (d["own"] > 0)]
    if not len(p):
        return
    codes = sorted(CODES)
    club = dict(zip(zip(p["gameId"], p["home"]), p["playerteamId"]))
    out = pd.DataFrame({"gid": p["gameId"].str.zfill(10), "date": p["day"], "team": [codes[i] for i in p["playerteamId"]],
                        "opp": [codes[club.get((g, 1 - h), t)] for g, h, t in zip(p["gameId"], p["home"], p["playerteamId"])],
                        "home": p["home"], "pid": p["personId"], "name": p["personId"].map(look.names), "min": p["mins"].round().astype(int),
                        "tpm": p["threePointersMade"], "tpa": p["tried"].where(p["tried"] >= 0), "reb": p["reboundsTotal"], "ast": p["assists"],
                        "stl": p["steals"], "blk": p["blocks"], "pts": p["points"], "ts": p["own"], "os": p["opp"]})
    put(os.path.join(OUT, "s", "playoffs.csv.gz"), out.to_csv(index=False, float_format="%.0f", lineterminator="\n").encode("utf-8"))


def write_template(look):
    """The box score page: the same shell as every page here, with places the Worker fills."""
    body = ('<h1>{{title}}</h1><p class="stamp">{{date}}, {{kind}}</p>{{bar}}{{score}}{{teams}}'
            '<p class="note">{{note}}</p><p class="chips"><a href="../index.html">Streaks &amp; Droughts today</a><a href="../finder.html">Streak finder</a></p>')
    t = look.page("games/{{gid}}.html", "{{title}}, {{date}}: Box Score | HoopsMatic", "{{title}} on {{date}}: every player's line.", body.replace(
        "{{bar}}", bar("{{title}}, {{date}}.", "games/{{gid}}.html", pre="../", v=look.v)), "", [("games/{{gid}}.html", "Box score")], noindex=True)
    # the share links encode their text, so the braces come out encoded: put them back
    t = t.replace("%7B%7B", "{{u:").replace("%7D%7D", "}}")
    path = os.path.join(BASE, "data", "templates", "game.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)


def about():
    try:
        with open(os.path.join(OUT, "about.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write(site):
    write_clubs()
    write_template(site.look)
    now, was = site.df["season"] == site.h.season, about()
    rows = int((~now).sum())
    new = {"through": W.date(site.through), "season": site.h.season, "s": {"rows": write_part(site.df[now], site.look, "s")}, "h": was.get("h")}
    write_playoffs(site.df[now], site.look)
    new["s"]["v"] = HASH["s"].hexdigest()[:12]
    # The past is written again when it changes: a new season, a correction, or by hand.
    need = os.environ.get("STREAKS_FINDER_HISTORY") or was.get("season") != site.h.season or (was.get("h") or {}).get("rows") != rows
    if need:
        new["h"] = {"rows": write_part(site.df[~now], site.look, "h"), "v": HASH["h"].hexdigest()[:12]}
    with open(os.path.join(OUT, "about.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(new, f)
        f.write("\n")
    print(f"  finder data: {new['s']['rows']:,} rows this season" + (", history written" if need else ""))
