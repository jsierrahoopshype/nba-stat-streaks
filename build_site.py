"""
build_site.py — Phase 2 site builder for NBA Statistical Streaks.

Imports the validated engine (build_streaks.py) and emits a static site:
  index.html            family-sectioned streak leaderboards (chips picker + scope tabs)
  feats.html            rarest single-game feats ranked by career COUNT
  players/<slug>.html    one page per player (best streak per type, feat counts, ranks)
  streaks-data.js / feats-data.js / search-index.js

Design system mirrors the Media Vote Tracker / Iron Man sibling tools.
"""
import os
import re
import json
import html
import unicodedata
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

import build_streaks as E
import franchises as FR

BASE = os.path.dirname(os.path.abspath(__file__))   # repo folder (works on Windows and in CI)
# Kaggle CSVs (gitignored). NBA_STREAKS_DATA overrides, e.g. C:\nba-stat-streaks\data
DATA = os.environ.get("NBA_STREAKS_DATA") or os.path.join(BASE, "data")
PLAYERS_DIR = os.path.join(BASE, "players")
PLAYERS_CSV = os.path.join(DATA, "Players.csv")
NATIONALITIES_CSV = os.path.join(DATA, "nationalities.csv")

SCOPES = [("regular", "Regular Season"), ("playoffs", "Playoffs"),
          ("combined", "Combined Regular Season + Playoffs")]
SCOPE_LABEL = dict(SCOPES)
FAMILIES = ["Scoring", "Rebounding", "Playmaking", "Defense", "Shooting", "Combo"]
TOPN = 100

esc = lambda s: html.escape(str(s), quote=True)

# single-game feats, ranked by career count (regular season)
FEATS = [
    {"id": "td",   "label": "Triple-doubles"},
    {"id": "f5x5", "label": "5×5 games"},
    {"id": "p40",  "label": "40-point games"},
    {"id": "p50",  "label": "50-point games"},
    {"id": "p60",  "label": "60-point games"},
    {"id": "r20",  "label": "20-rebound games"},
    {"id": "a20",  "label": "20-assist games"},
]

# --------------------------------------------------------------------------- #
# Player meta + flags
# --------------------------------------------------------------------------- #
COUNTRY_ISO = {
    "USA": "us", "United States": "us", "United States of America": "us", "US": "us",
    "Canada": "ca", "France": "fr", "Serbia": "rs", "Australia": "au", "Croatia": "hr",
    "Spain": "es", "Brazil": "br", "Lithuania": "lt", "Argentina": "ar", "Germany": "de",
    "Senegal": "sn", "Turkey": "tr", "Türkiye": "tr", "Slovenia": "si", "Nigeria": "ng",
    "Greece": "gr", "Italy": "it", "Russia": "ru", "Ukraine": "ua", "Puerto Rico": "pr",
    "United Kingdom": "gb", "England": "gb", "Great Britain": "gb", "Georgia": "ge",
    "Latvia": "lv", "Montenegro": "me", "Bosnia and Herzegovina": "ba", "Bosnia": "ba",
    "Dominican Republic": "do", "Cameroon": "cm", "Switzerland": "ch", "Mexico": "mx",
    "China": "cn", "Japan": "jp", "Israel": "il", "Czech Republic": "cz", "Czechia": "cz",
    "Poland": "pl", "Netherlands": "nl", "Sweden": "se", "Finland": "fi", "Austria": "at",
    "Belgium": "be", "Angola": "ao", "Sudan": "sd", "South Sudan": "ss",
    "Democratic Republic of the Congo": "cd", "Congo": "cg", "Mali": "ml",
    "Ivory Coast": "ci", "Tunisia": "tn", "Egypt": "eg", "Morocco": "ma",
    "New Zealand": "nz", "Jamaica": "jm", "Bahamas": "bs", "Venezuela": "ve",
    "Colombia": "co", "Panama": "pa", "Haiti": "ht", "Cape Verde": "cv", "Guinea": "gn",
    "Gabon": "ga", "Ghana": "gh", "Iran": "ir", "Lebanon": "lb", "Philippines": "ph",
    "South Korea": "kr", "Korea": "kr", "India": "in", "Estonia": "ee", "Hungary": "hu",
    "Romania": "ro", "Bulgaria": "bg", "Slovakia": "sk", "Portugal": "pt", "Ireland": "ie",
    "Norway": "no", "Denmark": "dk", "Uruguay": "uy", "North Macedonia": "mk",
    "Macedonia": "mk", "Kazakhstan": "kz", "U.S. Virgin Islands": "vi",
    "Virgin Islands": "vi", "Trinidad and Tobago": "tt",
}


def normname(s):
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def slugify(name, pid):
    s = unicodedata.normalize("NFKD", str(name).lower().replace("'", "")).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return f"{s}-{pid}"


def team_slug(t):
    return re.sub(r"[^a-z0-9]+", "-", str(t).lower()).strip("-")


def team_links_html(run, prefix="../"):
    """Render a run's Team(s) cell with each city-era label linked to its franchise page."""
    links = run.get("team_links")
    if not links:
        return esc(run.get("teams") or "—")
    have = {FR.team_slug(t) for t in FR.FRANCHISES}          # a club that folded has no page
    return ", ".join(f'<a class="plink" href="{prefix}teams/{slug}.html">{esc(label)}</a>' if slug in have else esc(label)
                     for label, slug in links)


def runs_table(rows):
    """The list behind one mark on a player or team page. rows: {pos, n, dates, rank, and who and/or
    team (html), now}. A column nobody fills is left out. On a phone the dates go under the player,
    the team under the dates, and the all-time place after them."""
    place = lambda x, sep: f'{sep}<span class="nb">#{x["rank"]:,} all-time</span>' if x.get("rank") else ""
    who, team, rank = (any(x.get(k) for x in rows) for k in ("who", "team", "rank"))
    th = ('<th>No.</th>' + ('<th>Player</th>' if who else "") + '<th class="a">Games</th>' + (f'<th{" class=x" if who else ""}>Dates</th>')
          + ('<th class="x">Team</th>' if team else "") + ('<th class="a x">All-time</th>' if rank else ""))
    body = ""
    for x in rows:
        under = lambda t: f'<span class="s only">{t}</span>'
        body += (f'<tr{" class=me" if x.get("now") else ""}><td class="num dim">{x["pos"]}</td>'
                 + (f'<td class="p">{x["who"]}{under(x["dates"] + place(x, ", "))}</td>' if who else "")
                 + f'<td class="a num v">{x["n"]:,}</td>'
                 + (f'<td class="d{" x" if who else ""}">{x["dates"]}{under((x.get("team") or "") + place(x, ", " if x.get("team") else "")) if not who and (x.get("team") or x.get("rank")) else ""}</td>')
                 + (f'<td class="x">{x.get("team") or ""}</td>' if team else "")
                 + (f'<td class="a num x">{"#" + format(x["rank"], ",") if x.get("rank") else "—"}</td>' if rank else "") + "</tr>")
    return f'<table class="t runs"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def span_words(start, end, now=False):
    import words as W
    a, b = str(start), str(end)
    return f"{W.date(a, now or a[:4] != b[:4])} to {'now' if now else W.date(b)}"


def country_to_flag(country):
    if not country:
        return None
    c = str(country).strip()
    return COUNTRY_ISO.get(c) or COUNTRY_ISO.get(c.title())


def load_flags():
    pl = pd.read_csv(PLAYERS_CSV, usecols=["personId", "firstName", "lastName", "country"], low_memory=False)
    country_by_pid, name_by_pid = {}, {}
    for r in pl.itertuples(index=False):
        pid = int(r.personId)
        name_by_pid[pid] = f"{r.firstName} {r.lastName}"
        if isinstance(r.country, str) and r.country.strip():
            country_by_pid[pid] = r.country.strip()
    nat = {}
    try:
        nd = pd.read_csv(NATIONALITIES_CSV, low_memory=False)
        cols = {c.lower(): c for c in nd.columns}
        pcol, ncol = cols.get("player"), cols.get("nationality")
        if pcol and ncol:
            for r in nd[[pcol, ncol]].itertuples(index=False):
                if isinstance(r[0], str) and isinstance(r[1], str) and r[0].strip() and r[1].strip():
                    nat[normname(r[0])] = r[1].strip()
    except Exception:
        pass
    return country_by_pid, name_by_pid, nat


# --------------------------------------------------------------------------- #
# Single pass: global top-N runs AND per-player best run, from one run_id pass
# --------------------------------------------------------------------------- #
def competition_positions(lengths):
    """Standard competition ranking (1,2,2,2,5,…) for a length-DESC list:
    equal lengths share a position; the next distinct length skips ahead."""
    pos = []
    for i, L in enumerate(lengths):
        pos.append(pos[i - 1] if i and L == lengths[i - 1] else i + 1)
    return pos


def compute_all(sub, gkey, cond_col, topn=TOPN, topk=10):
    """Returns (top_list, topk_by_pid, length_rank):
      top_list      = the all-time top-`topn` runs (for the leaderboards)
      topk_by_pid   = {pid: [up to `topk` runs, length-desc]} (for player pages)
      length_rank   = {length: all-time rank} using STANDARD COMPETITION RANKING —
                      every run is ranked by its LENGTH (ties share a rank, the next
                      distinct length skips ahead); only lengths with rank <= topn."""
    c = sub[cond_col].to_numpy(dtype=bool)
    n = len(c)
    if n == 0:
        return [], {}
    same_prev = np.empty(n, bool); same_prev[0] = False; same_prev[1:] = gkey[1:] == gkey[:-1]
    prev_c = np.empty(n, bool); prev_c[0] = False; prev_c[1:] = c[:-1]
    run_start = c & ~(prev_c & same_prev)
    run_id = np.cumsum(run_start)
    idx = np.where(c)[0]
    rid_true = run_id[c]
    counts = np.bincount(rid_true)
    d = pd.DataFrame({"pid": gkey[idx], "len": counts[rid_true], "rid": rid_true, "pos": idx})

    # per-player TOP-K runs by length (one row per run, then nlargest per player)
    run_meta = d.drop_duplicates("rid")[["pid", "len", "rid"]]
    topk_rids = {int(pid): [int(r) for r in grp.nlargest(topk, "len")["rid"]]
                 for pid, grp in run_meta.groupby("pid", sort=False)}
    top_ids = [int(r) for r in np.argsort(-counts, kind="stable") if counts[r] > 0][:topn]   # ties: stable order (same on every machine)
    care = set(top_ids)
    for v in topk_rids.values():
        care.update(v)
    dc = d[d["rid"].isin(care)]
    g = dc.groupby("rid")
    fp = g["pos"].min(); lp = g["pos"].max()
    names = sub["name"].to_numpy(); team_arr = sub["team_disp"].to_numpy()
    pids = sub["personId"].to_numpy(); date_arr = sub["gameDate"].dt.date.to_numpy()
    fr_arr = sub["franchise"].to_numpy()

    def detail(rid):
        f, l = int(fp[rid]), int(lp[rid])
        # distinct city-era labels in run order, each paired with its franchise slug
        # (resolved per-row, so an ambiguous label like "Philadelphia" maps to the right
        #  franchise for THIS run — Warriors vs 76ers — since a run is contiguous in time)
        links, seen = [], set()
        for k in range(f, l + 1):
            t = team_arr[k]
            if t and t not in seen:
                seen.add(t)
                links.append([str(t), FR.team_slug(fr_arr[k])])
        return {"length": l - f + 1, "player": str(names[f]), "personId": int(pids[f]),
                "start": date_arr[f].isoformat(), "end": date_arr[l].isoformat(),
                "teams": ", ".join(t for t, _ in links), "team_links": links}

    cache = {rid: detail(rid) for rid in care}
    top_list = [cache[rid] for rid in top_ids]
    topk_by_pid = {pid: [cache[r] for r in rids] for pid, rids in topk_rids.items()}

    # all-time rank by LENGTH (competition ranking): rank(L) = 1 + #runs strictly longer.
    all_len = counts[counts > 0]
    uniq, cnt = np.unique(all_len, return_counts=True)   # ascending
    length_rank = {}
    cum = 0
    for L, ccount in zip(uniq[::-1], cnt[::-1]):          # longest first
        rank = cum + 1
        if rank > topn:
            break
        length_rank[int(L)] = rank
        cum += int(ccount)
    return top_list, topk_by_pid, length_rank


# --------------------------------------------------------------------------- #
# Build all data
# --------------------------------------------------------------------------- #
def build_all():
    import build_droughts as D                      # local import avoids an import cycle
    print("Loading appearances…", flush=True)
    df = FR.add_franchise(E.load_appearances())
    D.drought_condition_columns(df)                 # add negative condition columns (additive)
    country_by_pid, name_by_pid, nat = load_flags()

    players = {}        # slug -> [name, iso, country]
    slug_by_pid = {}
    name_by_pid_app = {}

    def reg_player(pid, name):
        if pid in slug_by_pid:
            return slug_by_pid[pid]
        slug = slugify(name, pid)
        key = normname(name_by_pid.get(pid, name))
        country = nat.get(key) or country_by_pid.get(pid)
        iso = country_to_flag(country) or ""
        players[slug] = [name, iso, country if iso else ""]
        slug_by_pid[pid] = slug
        name_by_pid_app[pid] = name
        return slug

    STREAK_DATA = {s["id"]: {} for s in E.STREAKS}
    player_best = {}     # (sid, scope) -> {pid: best run}
    player_top = {}      # (sid, scope) -> {pid: [top-10 runs, length-desc]}
    rank_map = {}        # (sid, scope) -> {slug: rank}
    alltime_rank = {}    # (sid, scope) -> {length: competition rank} (all-time)

    for scope_key, _ in SCOPES:
        print(f"  streaks scope: {scope_key}", flush=True)
        sub = E.scope_df(df, scope_key).sort_values(["personId", "gameDate", "gameId"]).reset_index(drop=True)
        gkey = sub["personId"].to_numpy()
        for s in E.STREAKS:
            top, topk, lrank = compute_all(sub, gkey, s["id"], topn=TOPN)
            out, rmap = [], {}
            for r in top:               # competition rank by LENGTH (ties share a rank)
                slug = reg_player(r["personId"], r["player"])
                rank = lrank[r["length"]]
                out.append([rank, slug, r["length"], r["start"], r["end"], r["teams"], r["team_links"]])
                rmap.setdefault(slug, rank)
            STREAK_DATA[s["id"]][scope_key] = out
            rank_map[(s["id"], scope_key)] = rmap
            alltime_rank[(s["id"], scope_key)] = lrank
            player_best[(s["id"], scope_key)] = {pid: runs[0] for pid, runs in topk.items() if runs}
            player_top[(s["id"], scope_key)] = topk

    # ----- feats (regular season career counts) -----
    print("  feats (regular season)…", flush=True)
    reg = E.scope_df(df, "regular")
    pts, reb, ast = reg["points"], reg["reboundsTotal"], reg["assists"]
    stl, blk = reg["steals"], reg["blocks"]
    feat_bool = {
        "td": ((pts >= 10).astype(int) + (reb >= 10).astype(int) + (ast >= 10).astype(int)
               + (stl >= 10).astype(int) + (blk >= 10).astype(int)) >= 3,
        "f5x5": (pts >= 5) & (reb >= 5) & (ast >= 5) & (stl >= 5) & (blk >= 5),
        "p40": pts >= 40, "p50": pts >= 50, "p60": pts >= 60,
        "r20": reb >= 20, "a20": ast >= 20,
    }
    FEAT_DATA = {}
    feat_player = {}     # pid -> {feat_id: [count, firstYear, lastYear]}
    yr = reg["gameDate"].dt.year
    for f in FEATS:
        m = reg[feat_bool[f["id"]]]
        if len(m) == 0:
            FEAT_DATA[f["id"]] = []
            continue
        grp = m.groupby("personId")
        agg = grp.agg(count=("points", "size"), name=("name", "first"))
        years = m.groupby("personId")["gameDate"].agg(["min", "max"])
        agg["fy"] = years["min"].dt.year; agg["ly"] = years["max"].dt.year
        agg = agg.sort_values("count", ascending=False, kind="stable")
        out = []
        for i, (pid, row) in enumerate(agg.head(TOPN).iterrows(), 1):
            slug = reg_player(int(pid), row["name"])
            out.append([i, slug, int(row["count"]), int(row["fy"]), int(row["ly"])])
        FEAT_DATA[f["id"]] = out
        for pid, row in agg.iterrows():
            feat_player.setdefault(int(pid), {})[f["id"]] = [int(row["count"]), int(row["fy"]), int(row["ly"])]

    STREAK_META = [{"id": s["id"], "label": s["label"], "family": s["family"]} for s in E.STREAKS]

    # ----- assemble per-player page payloads -----
    page_pids = set()
    for (sid, scope), best in player_best.items():
        if sid in ("stl1", "blk1", "tpm1"):
            continue       # two straight games with a steal is no reason for a page of its own
        for pid, de in best.items():
            if de["length"] >= 2:
                page_pids.add(pid)
    page_pids |= set(feat_player.keys())

    # register every page player (some have a best streak/feat but never cracked a
    # top-100 leaderboard, so reg_player() wasn't called for them yet).
    pid2name = df.drop_duplicates("personId").set_index("personId")["name"].to_dict()
    for pid in page_pids:
        reg_player(int(pid), pid2name.get(int(pid), f"Player {pid}"))

    label_by_id = {s["id"]: s["label"] for s in E.STREAKS}
    feat_label = {f["id"]: f["label"] for f in FEATS}

    # all-time rank lookup is built per (sid,scope) above as {length: competition rank}.

    # ----- per-player franchises (for player->franchise cross-links) -----
    tc = (df.groupby(["personId", "franchise"]).size().reset_index(name="n")
            .sort_values("n", ascending=False, kind="stable"))
    player_teams = {}                     # pid -> [(franchise, franchise_slug), ...] most games first
    for r in tc.itertuples(index=False):
        if r.franchise:
            player_teams.setdefault(int(r.personId), []).append((r.franchise, FR.team_slug(r.franchise)))

    # ----- headline (for cards) + similar players (rabbit-hole hooks) -----
    headline = {}   # slug -> {"text":..., "val":...}
    for pid in page_pids:
        slug = slug_by_pid[pid]
        best = None
        for (sid, scope), pb in player_best.items():
            de = pb.get(pid)
            if de and de["length"] >= 2 and (best is None or de["length"] > best[0]):
                best = (de["length"], label_by_id[sid])
        if best:
            headline[slug] = {"text": f"{best[0]:,}-game {best[1].lower()} streak", "val": best[0]}
        else:
            fp = feat_player.get(pid, {})
            if fp:
                fid = max(fp, key=lambda k: fp[k][0])
                headline[slug] = {"text": f"{fp[fid][0]} {feat_label[fid].lower()}", "val": fp[fid][0]}
            else:
                headline[slug] = {"text": "", "val": 0}

    # which leaderboards each player sits on, and each board's slug order (by rank)
    boards_of = defaultdict(list)            # slug -> [(sid, scope, rank), ...]
    for (sid, scope), rmap in rank_map.items():
        for s, rank in rmap.items():
            boards_of[s].append((sid, scope, rank))
    board_order = {(sid, scope): [row[1] for row in rows]
                   for sid, scopes in STREAK_DATA.items() for scope, rows in scopes.items()}

    slugs_by_val = sorted(headline, key=lambda s: headline[s]["val"])
    pos = {s: i for i, s in enumerate(slugs_by_val)}

    def similar_for(slug):
        # primary heuristic: players who share the most all-time leaderboards with you,
        # nearest to your rank on each.
        counts, prox = Counter(), {}
        for (sid, scope, rank) in boards_of.get(slug, []):
            order = board_order[(sid, scope)]
            i = rank - 1
            for j in range(max(0, i - 6), min(len(order), i + 7)):
                o = order[j]
                if o == slug:
                    continue
                counts[o] += 1
                prox[o] = min(prox.get(o, 99), abs(j - i))
        cands = sorted(counts, key=lambda o: (-counts[o], prox[o]))[:6]
        # fallback: fill from nearest headline value (so every page has 6)
        if len(cands) < 6 and slug in pos:
            seen = set(cands) | {slug}
            lo, hi = pos[slug] - 1, pos[slug] + 1
            while len(cands) < 6 and (lo >= 0 or hi < len(slugs_by_val)):
                for j in ([lo] if lo >= 0 else []) + ([hi] if hi < len(slugs_by_val) else []):
                    o = slugs_by_val[j]
                    if o not in seen and len(cands) < 6:
                        cands.append(o); seen.add(o)
                lo -= 1; hi += 1
        return cands

    similar = {slug_by_pid[pid]: similar_for(slug_by_pid[pid]) for pid in page_pids}

    # ----- DROUGHTS (B2 negative pass) -----------------------------------------
    # A fully separate pass (positive structures above are untouched). Produces the
    # per-player top-10 drought runs + era-gated all-time ranks + gated-floor
    # eligibility used to render each player page's Droughts view. The player SET is
    # NOT expanded — droughts are shown only on existing pages — so streaks-data.js /
    # feats-data.js / search-index.js stay byte-identical.
    print("  droughts (negative pass)…", flush=True)
    drought_top, player_top_drought, alltime_rank_drought, drought_elig = D.build_full(df)

    # ----- PUBLIC droughts.html leaderboard data (UNGATED, era-gated) -----------
    # A second, ungated global ranking (no 100-game gate) for the public leaderboard
    # only. Player meta is resolved into a SEPARATE map (DROUGHT_PLAYERS) so the
    # positive STREAK_PLAYERS / search-index stay byte-identical; non-page non-scorers
    # carry has_page=0 and render as plain text (no dead link).
    print("  droughts (ungated public leaderboard)…", flush=True)
    ungated = D.build_leaderboard_ungated(df)

    def drought_player_entry(pid, nm):
        key = normname(name_by_pid.get(pid, nm))
        country = nat.get(key) or country_by_pid.get(pid)
        iso = country_to_flag(country) or ""
        return [nm, iso, country if iso else "", 1 if pid in page_pids else 0]

    DROUGHT_LB_META = [{"id": d["id"], "label": d["label"], "family": d["family"]} for d in D.DROUGHTS]
    DROUGHT_LB_DATA = {d["id"]: {} for d in D.DROUGHTS}
    DROUGHT_PLAYERS = {}
    for (did, scope), (top, lrank) in ungated.items():
        rows = []
        for r in top:
            pid, nm = r["personId"], r["player"]
            slug = slug_by_pid.get(pid) or slugify(nm, pid)
            if slug not in DROUGHT_PLAYERS:
                DROUGHT_PLAYERS[slug] = drought_player_entry(pid, nm)
            rows.append([lrank[r["length"]], slug, r["length"], r["start"], r["end"],
                         r["teams"], r["team_links"]])
        DROUGHT_LB_DATA[did][scope] = rows

    return dict(df=df, players=players, slug_by_pid=slug_by_pid, STREAK_DATA=STREAK_DATA,
                STREAK_META=STREAK_META, FEAT_DATA=FEAT_DATA,
                FEATS=FEATS, feat_label=feat_label, label_by_id=label_by_id,
                player_best=player_best, rank_map=rank_map, feat_player=feat_player,
                page_pids=page_pids, headline=headline, similar=similar, player_teams=player_teams,
                player_top=player_top, alltime_rank=alltime_rank,
                DROUGHT_META=D.DROUGHT_META, player_top_drought=player_top_drought,
                alltime_rank_drought=alltime_rank_drought, drought_elig=drought_elig,
                DROUGHT_LB_META=DROUGHT_LB_META, DROUGHT_LB_DATA=DROUGHT_LB_DATA,
                DROUGHT_PLAYERS=DROUGHT_PLAYERS)


# --------------------------------------------------------------------------- #
# Shared HTML scaffolding
# --------------------------------------------------------------------------- #
# Production home of the site; every page declares an absolute canonical under it.
SITE_URL = "https://hoopsmatic.com/streaks-droughts/"


def head(title, desc, prefix="", path=""):
    """path = page location relative to SITE_URL ("" = homepage)."""
    from look import version             # local: look.py reads SITE_URL from here
    og = "https://hoopsmatic.com/og-images/sections/streaks-droughts.jpg"
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{esc(title)}</title>\n"
        f"<meta name=\"description\" content=\"{esc(desc)}\">\n"
        f"<meta property=\"og:title\" content=\"{esc(title)}\">\n"
        f"<meta property=\"og:description\" content=\"{esc(desc)}\">\n"
        + (f"<meta property=\"og:image\" content=\"{og}\">\n" if not path.startswith("players/") else "") +
        f"<link rel=\"canonical\" href=\"{SITE_URL}{path}\">\n"
        "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">\n"
        "<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>\n"
        "<link href=\"https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap\" rel=\"stylesheet\">\n"
        f"<link rel=\"stylesheet\" href=\"{prefix}assets/streaks.css?v={version()}\">\n</head>\n<body data-pre=\"{prefix}\">\n"
    )


def nav(active, prefix=""):
    """The section row. The hoopsmatic.com Worker swaps it for the site-wide one."""
    from look import NAV
    key = {"lb": "", "lastgame": "active"}.get(active, active)
    links = "".join(f'<a href="{prefix}{h}"{" class=active aria-current=page" if k == key else ""}>{n.replace("&", "&amp;")}</a>' for k, h, n in NAV)
    return f'<nav class="nav" aria-label="Streaks and droughts">{links}</nav>\n'


def search_box():
    """One per page (streaks.js): called again for the bottom of a page, it adds nothing."""
    return ""


def page_search(prefix=""):
    from look import search
    return search(prefix)


# player-tables.js shortens a player page's tables on a phone. build_sitemap.py leaves this
# exact line out of the content hash, so adding it moved no page's lastmod: keep both the same.
PLAYER_TABLES_TAG = '<script src="../player-tables.js"></script>\n'


def scripts_for(prefix, extra=""):
    from look import FOOT, version
    return f'{FOOT}\n{extra}<script src="{prefix}assets/streaks.js?v={version()}" defer></script>\n</body></html>\n'


# index.html, droughts.html and feats.html are written by build_daily.py.


# --------------------------------------------------------------------------- #
# player pages
# --------------------------------------------------------------------------- #
def flag_html(iso, country, big=False):
    if not iso:
        return ""
    h = "h40" if big else "h20"
    cls = "flag-img flag-lg" if big else "flag-img"
    ht = "" if big else ' height="14"'
    return (f' <img class="{cls}" src="https://flagcdn.com/{h}/{iso}.png" '
            f'srcset="https://flagcdn.com/h40/{iso}.png 2x"{ht} alt="{esc(country)}" title="{esc(country)}">')


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_iso(s):
    if not s:
        return ""
    y, m, d = s.split("-")
    return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"


_FACES = {}


def FACES():
    """{player id: photo file}, read once (look.py)."""
    if not _FACES:
        from look import faces
        _FACES.update(faces())
    return _FACES


def face_img(pid, size=112, lazy=False):
    from look import HS
    f = FACES().get(int(pid))
    if not f:
        return "" if size > 64 else f'<span class="f" style="--s:{size}px"></span>'
    return (f'<img class="f" src="{HS}players/headshots/{"face-fill" if size <= 64 else "face-fill-320"}/{esc(f)}.webp" alt="" width="{size}" height="{size}" style="--s:{size}px"'
            f'{" loading=lazy" if lazy else ""} decoding="async">')


def share_bar(text, path, card=None, pre="../"):
    from look import bar, version
    return bar(text, path, card=card, pre=pre, v=version())


def build_player_page(pid, ctx):
    players = ctx["players"]; slug = ctx["slug_by_pid"][pid]
    name, iso, country = players[slug]
    label_by_id = ctx["label_by_id"]; feat_label = ctx["feat_label"]

    # one table per scope: every streak type where this player has a 2+ run in that
    # scope, sorted by length desc. (Scope column dropped — it's now the table header.)
    headline = None
    # a player with no regular-season run at all keeps his other scope open
    has = {k: any(r["length"] >= 2 for s in ctx["STREAK_META"] for r in ctx["player_top"].get((s["id"], k), {}).get(pid, [])) for k in ("regular", "playoffs", "combined")}
    only = next((k for k, v in has.items() if v), "regular")
    many = len(ctx["player_teams"].get(pid, [])) > 1          # one team all his career: it is at the top of the page

    def scope_table(scope_key, scope_label):
        # Same nesting as the team pages: family (h3) -> one sub-table per threshold
        # (ascending). Each sub-table lists this player's TOP 10 longest runs for that
        # threshold, ranked 1..N on the left; the right column is the league-wide rank.
        inner = ""
        cur_fam = None
        for s in ctx["STREAK_META"]:        # E.STREAKS order = family-grouped, ascending
            sid = s["id"]
            runs = [r for r in ctx["player_top"].get((sid, scope_key), {}).get(pid, []) if r["length"] >= 2]
            if not runs:
                continue
            runs = sorted(runs, key=lambda r: -r["length"])[:10]
            if s["family"] != cur_fam:
                inner += ("</div>" if inner else "") + f'<div><h3 class="famh">{s["family"]}</h3>\n'
                cur_fam = s["family"]
            arank = ctx["alltime_rank"].get((sid, scope_key), {})
            positions = competition_positions([r["length"] for r in runs])
            # The current run (as listed on the Active Streaks page) is marked "active";
            # when it is shorter than the top 10 it is added as an extra row.
            act = ctx.get("active_runs", {}).get((pid, sid, scope_key))
            act_i = None
            if act:
                for i, r in enumerate(runs):
                    if r["length"] == act["length"] and str(r["end"]) == act["last_date"]:
                        act_i = i
                        break
            data = [dict(pos=pos, n=r["length"], dates=span_words(r["start"], r["end"], i == act_i), team=many and team_links_html(r),
                         rank=arank.get(r["length"]), now=i == act_i) for i, (pos, r) in enumerate(zip(positions, runs))]
            if act and act_i is None:
                data.append(dict(pos="—", n=act["length"], dates=span_words(act["started"], act["last_date"], True), team=many and esc(act.get("team") or "—"), rank=arank.get(act["length"]), now=True))
            inner += (f'<details class="sub"><summary>{esc(label_by_id[sid])}<small>{runs[0]["length"]:,}{f" (now {act['length']:,})" if act and act["length"] != runs[0]["length"] else " and going" if act else ""}</small></summary>'
                      f'{runs_table(data)}</details>\n')
        if not inner:
            return ""
        if scope_key == "regular" or only == scope_key:
            return f'<h2>{scope_label}</h2>\n<div class="fams">{inner}</div></div>'
        return f'<details class="scope"><summary><h2>{scope_label}</h2></summary><div class="fams">{inner}</div></div></details>'

    # headline = his historically best regular-season run (best all-time rank, then the longest);
    # playoffs only for a player without one. Its scope is always in the sentence: a run that
    # mixes both (James Harden's 523) never passes for a regular-season one (450).
    # A run too short for the Active streaks page (two 15-assist games) leads only when he has nothing
    # longer: it must not stand before 60 straight 10-point games. Nor may one under five games outside
    # the all-time top 25. Same order in build_daily.player_blocks.
    from export_active_state import FLOORS
    for scope_key in ("regular", "playoffs"):
        best = None
        for s in ctx["STREAK_META"]:
            de = ctx["player_best"].get((s["id"], scope_key), {}).get(pid)
            if de and de["length"] >= 2:
                rk = ctx["alltime_rank"].get((s["id"], scope_key), {}).get(de["length"], 10 ** 6)
                key = (de["length"] < FLOORS[s["id"]] or (de["length"] < 5 and rk > 25), rk, -de["length"])
                if best is None or key < best[0]:
                    best = (key, de["length"], s["id"])
        if best and headline is None:
            kind = {"regular": "regular-season", "playoffs": "playoff"}[scope_key]
            lab = label_by_id[best[2]]
            what = f"{kind} {lab.lower()}s" if best[2] in ("dd", "td") else f"{kind} games with {lab}"
            headline = {"len": best[1], "label": what}

    streak_tbl = (scope_table("regular", SCOPE_LABEL["regular"])
                  + scope_table("playoffs", SCOPE_LABEL["playoffs"])
                  + scope_table("combined", SCOPE_LABEL["combined"]))

    # ----- Droughts view (B2) — same structure as Streaks, negative runs --------
    # Universal floors always shown; gated floors only if this player clears the
    # 100-game positive-mark gate. Era-gating (no pre-1974 steal/block droughts,
    # no pre-1980 three droughts) is already baked into the engine's data.
    def drought_scope_table(scope_key, scope_label):
        inner = ""
        cur_fam = None
        for m in ctx["DROUGHT_META"]:               # family-grouped, ascending threshold
            did = m["id"]
            if not m["universal"] and pid not in ctx["drought_elig"].get(did, set()):
                continue                            # gated out for this player
            runs = [r for r in ctx["player_top_drought"].get((did, scope_key), {}).get(pid, [])
                    if r["length"] >= 2]
            if not runs:
                continue
            runs = sorted(runs, key=lambda r: -r["length"])[:10]
            if m["family"] != cur_fam:
                inner += ("</div>" if inner else "") + f'<div><h3 class="famh">{m["family"]}</h3>\n'
                cur_fam = m["family"]
            arank = ctx["alltime_rank_drought"].get((did, scope_key), {})
            positions = competition_positions([r["length"] for r in runs])
            inner += (f'<details class="sub"><summary>{esc(m["label"])}<small>{runs[0]["length"]:,}</small></summary>'
                      + runs_table([dict(pos=pos, n=r["length"], dates=span_words(r["start"], r["end"]), team=many and team_links_html(r), rank=arank.get(r["length"]))
                                    for pos, r in zip(positions, runs)]) + "</details>\n")
        if not inner:
            return ""
        if scope_key == "regular" or only == scope_key:
            return f'<h2>{scope_label}</h2>\n<div class="fams">{inner}</div></div>'
        return f'<details class="scope"><summary><h2>{scope_label}</h2></summary><div class="fams">{inner}</div></div></details>'

    drought_tbl = (drought_scope_table("regular", SCOPE_LABEL["regular"])
                   + drought_scope_table("playoffs", SCOPE_LABEL["playoffs"])
                   + drought_scope_table("combined", SCOPE_LABEL["combined"]))
    if not drought_tbl:
        drought_tbl = ('<p class="subtitle">No qualifying droughts on record — this player '
                       'cleared every tracked threshold often enough.</p>')

    # feats
    fp = ctx["feat_player"].get(pid, {})
    feat_tbl = ""
    if fp:
        frows = "".join(
            f'<tr><td class="p">{esc(feat_label[fid])}</td><td class="a num v">{c[0]:,}</td>'
            f'<td class="a">{c[1] if c[1] == c[2] else f"{c[1]} to {c[2]}"}</td></tr>'
            for fid, c in sorted(fp.items(), key=lambda kv: -kv[1][0]))
        feat_tbl = ('<h2>Career Feats <span class="note">(regular season)</span></h2>'
                    f'<table class="t feats"><thead><tr><th>Feat</th><th class="a">Times</th><th class="a">Years</th></tr></thead><tbody>{frows}</tbody></table>\n')

    if not streak_tbl and not feat_tbl:
        streak_tbl = '<p class="subtitle">No qualifying streaks or feats on record.</p>'

    # Similar Players — rabbit-hole hooks (players who share your all-time leaderboards).
    sim = ctx["similar"].get(slug, [])
    similar_html = ""
    if sim:
        pm, hm = ctx["players"], ctx["headline"]
        cards = "".join(
            f'<a class="simcard" href="{o}.html">{face_img(o.rsplit("-", 1)[1], 40, True)}<span>'
            f'<div class="sim-nm">{esc(pm[o][0])}{flag_html(pm[o][1], pm[o][2])}</div>'
            f'<div class="sim-hl">{esc(hm.get(o, {}).get("text", ""))}</div></span></a>'
            for o in sim)
        similar_html = ('<h2>Similar Players <span class="note">(share your all-time leaderboards)</span></h2>'
                        f'<div class="simgrid">{cards}</div>\n')

    hl = (f"longest streak of {headline['len']:,} {headline['label']} in a row"
          if headline else "career consecutive-game streaks and feats")
    yrs = ctx["years"].get(pid, "")          # only for two players with the same name
    title = f"{name}{yrs} NBA Streaks: Consecutive Games Stats and Career Feats | HoopsMatic"
    desc = (f"{name}'s NBA consecutive-game streaks and career feats — {hl}. "
            f"Regular season, playoffs and combined, with all-time ranks.")

    # player -> team cross-links (city-era teams the player compiled streaks with)
    teams = ctx["player_teams"].get(pid, [])[:9]
    teams_line = ""
    if teams:
        from look import HS, logo_file
        pic = lambda t: f'<img class="l" src="{HS}teams/logos/{logo_file(t)}" alt="" width="20" height="20" loading="lazy">' if logo_file(t) else ""
        chips = "".join(f'<a class="tmlink" href="../teams/{ts}.html">{pic(t)}{esc(t)}</a>' if t in FR.FRANCHISES else f'<span class="tmlink">{pic(t)}{esc(t)}</span>' for t, ts in teams)
        teams_line = f'<p class="teams-line">{chips}</p>'

    # Streaks | Droughts toggle (client-side). Default = Streaks: the existing positive
    # view (streak tables + feats + similar) is rendered byte-for-byte as before, just
    # wrapped in #view-streaks. Droughts content lives in #view-droughts (hidden by CSS).
    seg = ('<div class="seg" id="player-seg">'
           '<button class="tab active" data-view="streaks">Streaks</button>'
           '<button class="tab" data-view="droughts">Droughts</button></div>\n')
    card = ({"name": name, "face": FACES().get(pid, ""), "big": f"{headline['len']:,}", "label": headline["label"],
             "line": "His longest run, one game after another", "day": "All NBA seasons"} if headline else None)
    body = (
        f'<div class="wrap">\n'
        f'<header class="ph">{face_img(pid)}<div><h1>{esc(name)}{flag_html(iso, country, big=True)}</h1>'
        f'<p class="subtitle">{esc(hl[0].upper() + hl[1:])}.</p></div><div class="pf">{teams_line}'
        f'{share_bar(f"{name}: {hl}.", f"players/{slug}.html", card)}</div></header>\n<!--hm-more-->\n'
        f'{seg}'
        f'<div id="view-streaks">{streak_tbl}{feat_tbl}{similar_html}</div>\n'
        f'<div id="view-droughts">{drought_tbl}</div>\n'
        f'</div>\n'
    )
    return (head(title, desc, prefix="../", path=f"players/{slug}.html") + DROUGHT_TOGGLE_CSS + nav("lb", prefix="../")
            + body + DROUGHT_TOGGLE_JS + scripts_for("../", PLAYER_TABLES_TAG))


# --------------------------------------------------------------------------- #
# CSS / JS
# --------------------------------------------------------------------------- #






# --------------------------------------------------------------------------- #
# Droughts toggle — injected ONLY on player/team pages (so index.html / feats.html
# stay byte-identical). Reuses the existing .tab styling for the segment buttons.
# --------------------------------------------------------------------------- #
DROUGHT_TOGGLE_CSS = (
    '<style>'
    '.seg{display:flex;gap:.4rem;margin:1.1rem 0 .8rem;}'
    '.seg .tab{font-size:.8rem;padding:.5rem 1.1rem;}'
    '#view-droughts{display:none;}'
    '</style>\n')

DROUGHT_TOGGLE_JS = r"""
<script>
(function(){
  var seg=document.getElementById('player-seg');
  var vs=document.getElementById('view-streaks'),vd=document.getElementById('view-droughts');
  if(!seg||!vs||!vd)return;
  function show(v){
    // explicit 'block' (not '') so it overrides the default-hidden CSS on #view-droughts
    vs.style.display=(v==='droughts')?'none':'block';
    vd.style.display=(v==='droughts')?'block':'none';
    seg.querySelectorAll('.tab').forEach(function(t){t.classList.toggle('active',t.dataset.view===v);});
  }
  seg.querySelectorAll('.tab').forEach(function(t){t.addEventListener('click',function(){show(t.dataset.view);});});
  show('streaks');
})();
</script>
"""


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def load_active_runs(data_through):
    """{(personId, type, scope): streak} from active-state.json -- the same current runs
    (same floors) the Active Streaks page lists -- so player pages can mark them. Used only
    when the file is from this same data (nightly_build.py writes it just before this)."""
    path = os.path.join(BASE, "active-state.json")
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return {}
    if state.get("data_through") != data_through:
        print(f"  active-state.json is through {state.get('data_through')}, data through "
              f"{data_through}: player pages carry no active marks")
        return {}
    return {(int(r["personId"]), r["type"], r["scope"]): r for r in state.get("streaks", [])}


def main():
    os.makedirs(PLAYERS_DIR, exist_ok=True)
    ctx = build_all()
    who = ctx["df"].groupby("personId").agg(name=("name", "first"), a=("season", "min"), b=("season", "max"))
    same = who[who["name"].duplicated(keep=False)]
    ctx["years"] = {int(p): f" ({r.a}-{(r.b + 1) % 100:02d})" for p, r in same.iterrows()}
    ctx["active_runs"] = load_active_runs(ctx["df"]["gameDate"].max().date().isoformat())
    print(f"  {len(ctx['active_runs'])} active streaks marked on player pages", flush=True)
    players = ctx["players"]

    # data files
    with open(os.path.join(BASE, "streaks-data.js"), "w", encoding="utf-8") as f:
        f.write("window.STREAK_DATA=" + json.dumps(ctx["STREAK_DATA"], separators=(",", ":")) + ";\n")
        f.write("window.STREAK_PLAYERS=" + json.dumps(players, separators=(",", ":"), ensure_ascii=False) + ";\n")
        f.write("window.STREAK_META=" + json.dumps(ctx["STREAK_META"], separators=(",", ":"), ensure_ascii=False) + ";\n")
    with open(os.path.join(BASE, "feats-data.js"), "w", encoding="utf-8") as f:
        f.write("window.FEAT_DATA=" + json.dumps(ctx["FEAT_DATA"], separators=(",", ":")) + ";\n")
        f.write("window.STREAK_PLAYERS=" + json.dumps(players, separators=(",", ":"), ensure_ascii=False) + ";\n")
        f.write("window.FEAT_LABELS=" + json.dumps(ctx["feat_label"], separators=(",", ":"), ensure_ascii=False) + ";\n")
    index_rows = sorted(([players[s][0], s, players[s][1], players[s][2]] for s in players),
                        key=lambda r: r[0].lower())
    with open(os.path.join(BASE, "search-index.js"), "w", encoding="utf-8") as f:
        f.write("window.PLAYER_INDEX=" + json.dumps(index_rows, separators=(",", ":"), ensure_ascii=False) + ";\n")
        f.write("window.TEAM_INDEX=" + json.dumps([[t, FR.team_slug(t)] for t in FR.FRANCHISES], separators=(",", ":")) + ";\n")

    # droughts-data.js (NEW): era-gated drought all-time rank maps, consumed by
    # build_teams to fill the Droughts "All-time rank" column. Nested {did:{scope:{len:rank}}}.
    drank = {}
    for (did, scope), lrank in ctx["alltime_rank_drought"].items():
        drank.setdefault(did, {})[scope] = {str(L): r for L, r in lrank.items()}
    with open(os.path.join(BASE, "droughts-data.js"), "w", encoding="utf-8") as f:
        f.write("window.DROUGHT_RANKS=" + json.dumps(drank, separators=(",", ":")) + ";\n")

    # droughts.html + its UNGATED leaderboard data (separate from droughts-data.js)
    with open(os.path.join(BASE, "droughts-leaderboard-data.js"), "w", encoding="utf-8") as f:
        f.write("window.DROUGHT_LB_DATA=" + json.dumps(ctx["DROUGHT_LB_DATA"], separators=(",", ":")) + ";\n")
        f.write("window.DROUGHT_PLAYERS=" + json.dumps(ctx["DROUGHT_PLAYERS"], separators=(",", ":"), ensure_ascii=False) + ";\n")
        f.write("window.DROUGHT_META=" + json.dumps(ctx["DROUGHT_LB_META"], separators=(",", ":"), ensure_ascii=False) + ";\n")

    # player pages
    print(f"Writing {len(ctx['page_pids'])} player pages…", flush=True)
    n = 0
    for pid in ctx["page_pids"]:
        slug = ctx["slug_by_pid"][pid]
        with open(os.path.join(PLAYERS_DIR, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(build_player_page(pid, ctx))
        n += 1
    print(f"\nDone. {n} player pages + data files "
          f"({len(players)} players in search index).")


if __name__ == "__main__":
    main()
