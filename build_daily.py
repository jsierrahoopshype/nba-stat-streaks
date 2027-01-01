"""
build_daily.py: Today (index.html), the record pages, the run pages and everything a reader
comes back for. Runs inside nightly_build.py, after the older builders, on the same data.

  writes  index.html, nights/<day>.html (the last 7 completed nights; older ones stay as they were)
          records.html, <category>.html, active-streaks.html, droughts.html, feats.html, teams.html
          compare.html, following.html, how-it-works.html, editors.html
          runs/<run id>.html            one page per listed run; an address, once given, stays
          data/boards/<mark>.json       top 100 in the three scopes, for the record pages
          data/follow.json              active runs and the ones that ended lately
          data/picks.json               questions asked and how they were settled
          data/run-ids.json, data/schedule.json, data/injuries.json, data/headshots.json
          players/, teams/              the "Right now" block at the top of each page

  python build_daily.py                 normal (nightly_build.py runs this)
  python build_daily.py --no-network    use the saved schedule, injuries and photo list
  python build_daily.py --today DATE    pretend it is DATE in New York (tests, previews)
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

import numpy as np

import build_site as BS
import finder_data
import slates as S
import streak_core as C
import words as W
from daily_site import game_page, BASE, INDEXED, PLAYOFF_PAGES, TOP_PAGES, P, Site, save, saved, write
from export_active_state import FLOORS
from franchises import FRANCHISES, team_slug
from look import bar, esc, js, search, section
from streak_core import ALL, MARK, PO, REG

PREVIEW = ("pts30", "pts20", "tpm1", "dd", "td", "ast10", "reb10", "u_pts10")
RULES = '''<h2>What counts as a run</h2>
<p>A run is a stretch of consecutive games a player appeared in, all meeting the same mark. Games he missed change nothing: they do not add to the run and do not end it. Any time on the floor is an appearance, so a game he left hurt after one minute counts, and can end the run.</p>
<p>“30-point games” means 30 or more. “Under 10 points” means nine or fewer: a game with exactly 10 ends the drought.</p>
<h2>Active runs</h2>
<p>A run is active when it includes the player's latest game and that game was this season. An injured player's run waits for him, however long he is out. When a player retires or leaves the league, his run closes with his last game. Runs carry over from one season to the next, and a playoff run stays open until his next playoff game.</p>
<h2>Trades and franchises</h2>
<p>A player's run goes on when he is traded, and his page shows the games with each team. Franchise records are separate: they count only games with that franchise, including its years in other cities (the Seattle SuperSonics and the Oklahoma City Thunder are one franchise).</p>
<h2>Regular season and playoffs</h2>
<p>They are counted apart, and every number says which one it is. “Both together” is a third count, where a playoff game continues a regular-season run. Play-in games and the NBA Cup final belong to neither, so they are left out. Other NBA Cup games are regular-season games.</p>
<h2>Ranks and ties</h2>
<p>All runs in NBA history are ranked by length before any list is cut. Equal runs share a rank and the next one skips ahead (1, 2, 2, 4). A player can appear several times with different runs; “One per player” keeps only his longest.</p>
<h2>Missing box scores</h2>
<p>Every NBA game since 1946-47 but one (Milwaukee and Baltimore, 1953-54) is on file, with points for everyone who played. Each season was checked line by line against a second source and the official season totals. The NBA has kept rebounds since 1950-51, steals and blocks since 1973-74 and made threes since 1979-80. Many older box scores on file lack rebounds, assists, steals or blocks. Those games are unknown, not zero: a run stops there on both sides and is marked “at least.” The real run may have been longer.</p>
<h2>Droughts on the front page</h2>
<p>A drought is featured when it is unusual for that player: he reached the mark in at least half of up to {prior} games before it (at least {minp} games), it has lasted {minl} games or more, and he still plays at least {minm}% of his earlier minutes. For threes, he also needs {att} attempts during it. Box scores before the mid-1980s often lack attempts; a drought there is never featured.</p>
<p>A box score says how many shots a player missed, not in which order, so these pages count games without a made three and never “missed shots in a row.”</p>
<h2>How stories are picked</h2>
<p>In this order: an NBA record set, tied or one game away; a move in an all-time top 10; the end of a historically long run; a franchise record; a career-long run in the all-time top 100 or a career first; the end of an unusual drought; other career-long runs. Inside each group, the rarest run of its kind goes first. One story per player.</p>
<h2>Updates</h2>
<p>Pages update every morning, after every game of the night is final. “Games through” is the last night counted. Official stat corrections from the last three nights are picked up daily, and the whole season is checked again every Monday. A correction can change a run that was already listed.</p>'''


# --------------------------------------------------------------------------- #
# Today
# --------------------------------------------------------------------------- #
def race_row(site, s, pre=""):
    """An active run against the record: bar, next target, and the runs around it."""
    p, n, m, L = s["now"], s["length"], s["mark"], site.look
    rec, nxt = max(p["record"], n), p.get("next")
    pct = lambda v: f"{100 * v / rec:.1f}%"
    if nxt:
        hold = S.holders(site.night, m, s["scope"], p["next_i"])
        who = list(dict.fromkeys(x["name"] for x in hold))
        near = f"{W.cap(W.number(p['tie_in']))} more to tie {esc(W.names(who))} at {nxt:,}, {W.number(p['pass_in'])} to pass."
        if len(who) > 2:
            near += f'</p><details><summary>Who they are</summary><p>{", ".join(L.player(x["pid"], pre) for x in {h["pid"]: h for h in hold}.values())}</p></details><p hidden>'
    else:
        near = "He holds the record." if not p["tied"] else "He shares the record: one more breaks it."
    u = site.ask_run(s)
    g = site.next_by_team.get(s["teams"][-1])
    ng = f" Next game: {W.date(g['date'], False)}." if g else ""
    return (f'<li>{L.face(s["pid"], 44)}<span class="who">{L.player(s["pid"], pre)}<span class="sub">{esc(W.cap(MARK[m].title))}, {W.ordinal(p["rank"])} all-time{" (tied)" if p["tied"] else ""}</span></span>'
            f'<span class="v num"><a href="{pre}{u}">{n:,}</a><small>of {p["record"]:,}</small></span>'
            f'<span class="track" role="img" aria-label="{n} games, {100 * n / rec:.0f}% of the record">{f"<u style=left:{pct(nxt)}></u>" if nxt and nxt < rec else ""}<i style="width:{pct(n)}"></i></span>'
            f'<p class="near">{near}{ng}</p></li>')


def drought_rows(site, limit, pre=""):
    """Active droughts that are unusual for the player, most missed first."""
    if not hasattr(site, "_dry"):
        out, log = [], site.night.log(REG)
        recent = (site.today - datetime.timedelta(days=10)).isoformat()      # a player who is out is not in a drought
        for m in C.DROUGHT_MARKS:
            r = log.runs(m.id)
            for i in site.night.active(m.id, REG):
                f, l = int(r["first"][i]), int(r["last"][i])
                if log.date[l] < recent or site.out(int(log.pid[l])):
                    continue
                b, ok = S.drought_ok(site.night, log, m.id, f, int(r["length"][i]), site.att, l)
                if ok and int(r["length"][i]) * b["hits"] / b["games"] >= 3:
                    run = S.run_facts(site.night, m.id, REG, i)
                    run.update(baseline=b, missed=run["length"] * b["hits"] / b["games"])
                    out.append(run)
        out.sort(key=lambda s: (-s["missed"], s["name"]))
        seen, site._dry = set(), []
        for s in out:
            if s["pid"] not in seen:
                seen.add(s["pid"])
                site._dry.append(s)
    return site._dry[:limit]


def drought_li(site, s, pre=""):
    b, u = s["baseline"], site.ask_run(s)
    at = f". {b['attempts']} threes tried in them" + (f", none in {b['no_attempt_games']}" if b.get("no_attempt_games") else "") if b.get("attempts") else ""
    return (f'<li>{site.look.face(s["pid"], 40)}<span class="who"><span class="nm">{site.look.player(s["pid"], pre)}</span><span class="sub">{esc(W.cap(MARK[s["mark"]].title))}. Before: {W.reach(s["mark"])} in {b["hits"]} of {b["games"]}{at}. '
            f'Minutes: {b["minutes"]} then, {b["minutes_now"]} now</span></span><span class="v num"><a href="{pre}{u}">{s["length"]}</a><small>games</small></span></li>')


def latest_feats(site, limit=10):
    """{feat: {last games, newest first}} over every regular-season game on file."""
    if not hasattr(site, "_feats"):
        d = site.logs[REG].df
        p, r, a, s, b = (d[c].to_numpy() for c in ("points", "reboundsTotal", "assists", "steals", "blocks"))
        hit = {"td": sum((x >= 10).astype(int) for x in (p, r, a, s, b)) >= 3, "f5x5": (p >= 5) & (r >= 5) & (a >= 5) & (s >= 5) & (b >= 5),
               "p40": p >= 40, "p50": p >= 50, "p60": p >= 60, "r20": r >= 20, "a20": a >= 20}
        site._feats = {}
        for k, h in hit.items():
            i = np.flatnonzero(h)
            o = i[np.lexsort((d["gameId"].to_numpy()[i], d["day"].to_numpy()[i]))][::-1][:limit]
            site._feats[k] = (len(i), list(o))
    return site._feats


def feat_line(site, log, i, pre="", size=40):
    g = S.line_of(log, i)
    pid = int(log.pid[i])
    five = f"{g['pts']} points, {g['reb']} rebounds, {g['ast']} assists" + (f", {g['stl']} steals" if g["stl"] >= 5 else "") + (f", {g['blk']} blocks" if g["blk"] >= 5 else "")
    return (f'<li>{site.look.face(pid, size)}<span class="who"><span class="nm">{site.look.player(pid, pre)}</span><span class="sub">{five} vs. {esc(site.opp(log, i))}</span></span>'
            f'<span class="v" style="font-weight:400;font-size:.94rem">{W.date(log.date[i])}<small>{site.box(log, i, pre)}</small></span></li>')


def records_table(site, marks, scope=REG, cls=""):
    rows = ""
    for mid in marks:
        b, _ = site.board(mid, scope)
        if not b:
            continue
        top = [x for x in b if x["rank"] == 1]
        who = list(dict.fromkeys(x["pid"] for x in top))
        nm = " and ".join(site.look.player(p) for p in who) if len(who) < 3 else f"{W.number(len(who))} players"
        pics = '<span class="fs sm">' + "".join(site.look.face(p, 32) for p in who[:2]) + "</span>"
        ld = site.leader(mid, scope)
        act = (f'<span class="x in">{site.look.face(ld[0]["pid"], 28)}</span>{site.look.player(ld[0]["pid"])}' if not ld[2] else f'{W.cap(W.number(len(ld[2]) + 1))} players') + f' <a class="num box" href="{site.ask_run(ld[0])}">{ld[0]["length"]:,}</a>' if ld and ld[0]["length"] > 1 else '<span class="dim">None now</span>'
        u = site.ask(top[0]["pid"], mid, scope, top[0]["gid"])
        rows += (f'<tr><td class="p"><a href="{site.cat(mid, scope)}">{esc(W.cap(MARK[mid].title))}</a><span class="s only">{nm}</span></td><td class="a num v"><a class="box" href="{u}">{top[0]["length"]:,}</a></td>'
                 f'<td class="x"><span class="pl">{pics}<span>{nm}</span></span></td><td class="x dim">{W.era_teams(top[0]["first"], top[0]["last"])}</td><td class="nw">{act}</td></tr>')
    return f'<table class="t"><thead><tr><th>Consecutive</th><th class="a">Record</th><th class="x">Held by</th><th class="x">When</th><th>Longest one now</th></tr></thead><tbody>{rows}</tbody></table>'


def active_runs(site):
    """Every active run over its floor, all scopes, longest first inside each mark."""
    if not hasattr(site, "_active"):
        site._active = []
        for sc in C.SCOPES:
            log = site.night.log(sc)
            for m in C.STREAK_MARKS:
                r = log.runs(m.id)
                for i in site.night.active(m.id, sc):
                    if r["length"][i] >= FLOORS[m.id]:
                        site._active.append(S.run_facts(site.night, m.id, sc, i))
        site._active.sort(key=lambda s: (-s["length"], s["first"], s["name"]))
    return site._active


def card_line(s):
    """The sentence under the number on a shared picture: what the run means."""
    if s["event"] == "first":
        return "The first of his career"
    if s.get("kind") in ("sets_franchise", "ties_franchise"):
        return ("The longest" if s["kind"] == "sets_franchise" else "Ties the longest") + f" in {W.nick(s['team'])} franchise history"
    if s["event"] == "drought_over":
        return "Over at last"
    return W.cap(W.rank_phrase(s["place"], s["scope"]))


def pinned(site):
    """The editor's story for today, or None (config/pins.json). A pin that is out of date, has no
    headline or names a run that does not exist is left out and reported in the build's log."""
    t = site.today.isoformat()
    for p in saved("../config/pins.json", {"pins": []}).get("pins", []):
        try:
            if not W.iso(p["from"]) <= site.today <= W.iso(p["until"]):
                continue
            rid, head = p["run"].strip(), p["headline"].strip()
        except (KeyError, ValueError, AttributeError, TypeError) as e:
            print(f"  pin left out: {type(e).__name__} {e}")
            continue
        if rid not in site.ids or not head:
            print(f"  pin left out: no run page called {rid!r}" if head else "  pin left out: no headline")
            continue
        site.ask(*site.ids[rid])
        if rid in site.want:
            return dict(p, run=rid, headline=head, text=(p.get("text") or "").strip(), pid=site.ids[rid][0])
    return None


def pin_html(site, p):
    u = f"runs/{p['run']}.html"
    return (f'<article class="lead pin" data-until="{p["until"]}"><div class="hd">{site.look.face(p["pid"], 72, False)}<div><h2><a href="{u}">{esc(p["headline"])}</a></h2>'
            + (f'<p>{esc(p["text"])}</p>' if p["text"] else "") + f'<p class="acts"><a class="go" href="{u}">See every game</a></p></div></div></article>')


def index(site, picks):
    L, nights = site.look, site.nights()
    pin = pinned(site)
    day = next(iter(nights))
    st, night = nights[day], site.h.as_of(day)
    lead, side = (st[0] if st else None), st[1:3]
    chase = S.chasing(site.night, REG if day[5:] < "04-20" or day[5:] > "06-30" else PO, 6) or S.chasing(site.night, REG, 6)
    now = [s for s in active_runs(site) if s["scope"] == REG]
    lead_html, used = "", set()
    if lead:
        h, t, links = site.story(lead, night)
        used.add(lead["pid"])
        rid = links[0][0]
        act = "" if lead["event"] != "extended" else f'<button type="button" data-follow="run:{rid[5:-5]}" data-name="{esc(lead["name"])}: {esc(W.noun(lead["mark"], lead["length"]))}" data-say="Follow this run">Follow this run</button>'
        bar = ""
        if lead["event"] == "extended":
            rec = max(lead["place"]["record"], lead["length"])
            nx = lead["place"].get("next")
            bar = (f'<span class="track" role="img" aria-label="{lead["length"]} games, {100 * lead["length"] / rec:.0f}% of the record">' + (f'<u style="left:{100 * nx / rec:.1f}%"></u>' if nx and nx < rec else "")
                   + f'<i style="width:{100 * lead["length"] / rec:.1f}%"></i></span><p class="of">{lead["length"]:,} of {rec:,}, the record</p>')
        lead_html = (f'<article class="lead"><div class="hd">{L.face(lead["pid"], 112, False)}<h2><a href="{rid}">{esc(h)}</a></h2></div><p>{t}</p>{bar}'
                     f'<p class="acts"><a class="go" href="{rid}">See every game</a>{act}<a href="{links[-1][0]}">All-time list</a></p><!--bar--></article>')
    elif chase:     # a quiet night: the closest run to a record leads, and says so by itself
        c = chase[0]
        used.add(c["pid"])
        u = site.ask_run(c)
        lead_html = (f'<article class="lead"><div class="hd">{L.face(c["pid"], 112, False)}<h2><a href="{u}">{esc(c["name"])} has {esc(W.noun(c["mark"], c["length"]))}</a></h2></div>'
                     f'<p>It is {W.rank_phrase(c["now"], c["scope"])}. No run of note changed on {W.weekday(day)}.</p><p class="acts"><a class="go" href="{u}">See every game</a></p></article>')
    side_html = "".join(site.story_html(s, night, 48, lazy=False) for s in side)
    if len(side) < 2:
        for c in chase:
            if c["pid"] in used or len(side) + side_html.count("data-c") >= 2:
                continue
            used.add(c["pid"])
            u = site.ask_run(c)
            side_html += (f'<article class="story" data-c>{L.face(c["pid"], 48, False)}<div><h3><a href="{u}">{esc(c["name"])} has {esc(W.noun(c["mark"], c["length"]))}</a></h3>'
                          f'<p>{W.cap(W.rank_phrase(c["now"], c["scope"]))}.</p><p class="lk"><a href="{u}">See every game</a></p></div></article>')
    ton = site.tonight()
    stake = sum(len(r) for _, r, _ in ton)
    # counts of the night, from the same logs as the stories
    log = night.log(REG)
    over = sum(1 for m in C.STREAK_MARKS for i in np.flatnonzero(log.runs(m.id)["after"] >= 0)[-4000:] if log.date[log.runs(m.id)["after"][i]] == day and log.runs(m.id)["length"][i] >= FLOORS[m.id])
    kpi = (f'<div class="kpi"><a href="active-streaks.html"><b>{len(now)}</b>active streaks</a><a href="nights/{day}.html"><b>{over}</b>ended {W.date(day, False)}</a>'
           f'<a href="{"#tonight" if stake else "active-streaks.html"}"><b>{stake}</b>at stake {"tonight" if site.next_day == site.today.isoformat() else "next"}</a>'
           f'<a href="#chasing"><b>{sum(1 for c in S.chasing(site.night, REG, 99) if c["now"]["rank"] <= 25)}</b>in an all-time top 25</a></div>')
    last = (f'<section id="night"><h2 data-slate="{day}" data-day="{W.date(day, False)}">{W.weekday(day)}, {W.date(day)}</h2>'
            + (f'<div class="side" style="border-top:0">{"".join(site.story_html(s, night) for s in st[3:6])}</div>' if st[3:6] else f'<p class="note">{"Everything that moved is at the top of the page." if st else "No run of note changed."}</p>')
            + '<p class="nightlist">' + "".join(f'<a href="nights/{d}.html">{W.date(d, False)}<small>{W.count(len(x), "story", "stories")}</small></a>' for d, x in nights.items()) + '</p></section>')
    games = [(g, r, o) for g, r, o in ton if r]
    tn = ""
    if games:
        gh = sorted(games, key=lambda x: min(S.key_of(c) for c in x[1]))
        cards = "".join(site.game_html(g, r, o, 2 if not k else 1) for k, (g, r, o) in enumerate(gh[:2]))
        rest = "".join(site.game_html(g, r, o, 2) for g, r, o in gh[2:])
        outs = "".join(site.game_html(g, [], o) for g, r, o in ton if o and not r)
        tn = (f'<section id="tonight"><h2 data-next="{site.next_day}" data-day="{W.date(site.next_day, False)}">{W.weekday(site.next_day)}, {W.date(site.next_day)}</h2>'
              f'<div class="games">{cards}</div>' + (f'<details><summary>{W.cap(W.count(len(gh) - 2, "more game"))}</summary><div class="games all">{rest}{outs}</div></details>' if rest else "")
              + f'<p class="note">What each player needs, if he plays. Injury status is the league report as of the date shown. Nothing here is settled until the game is final.</p></section>')
    elif site.next_games:
        tn = section(f"Next games: {W.weekday(site.next_day)}, {W.date(site.next_day)}", '<p class="note">No run of note is at stake on that night.</p>', sid="tonight")
    dry = drought_rows(site, 3)
    hot = saved("on-a-run.json", {}).get("players") or saved("on-a-run.json", {}).get("cards") or []
    hot = sorted(hot, key=lambda c: (not c.get("new"), -c["gap_points"]))[:3]
    hot_html = "".join(f'<li>{L.face(c["player_id"], 40)}<span class="who"><span class="nm">{L.player(c["player_id"])}</span><span class="sub">{esc(c["label"])} in {c["hit_rates"]["l10"]["hits"]} of his last 10. Before: {c["baseline"]["hits"]} of {c["baseline"]["games"]}</span></span><span class="v num">{c["streak"]}<small>straight</small></span></li>' for c in hot)
    feats = latest_feats(site)
    flog = site.logs[REG]
    fresh = sorted({(flog.date[i], k, i) for k in ("td", "p50", "p40", "f5x5", "r20", "a20") for i in feats[k][1][:3] if flog.date[i] >= (site.today - datetime.timedelta(days=7)).isoformat()}, reverse=True)
    seen, fl = set(), ""
    for d, k, i in fresh:
        if i not in seen and len(seen) < 3:
            seen.add(i)
            fl += feat_line(site, flog, i)
    cold = f'<ol class="r">{"".join(drought_li(site, s) for s in dry)}</ol>' if dry else ""
    cols = (section("On a run", f'<ol class="r">{hot_html}</ol>', ("on-a-run.html", "Everyone on a run")) if hot_html else "") + section("Unusual droughts", cold, ("droughts.html", "All droughts"))
    cols2 = (section("Rare games this week", f'<ol class="r">{fl}</ol>', ("feats.html", "Who has the most")) if fl else "") + on_this_date(site)
    body = (f'<div class="top"><div><h1>NBA Streaks &amp; Droughts</h1><p class="stamp">{site.coverage()} <a href="records.html">All-time records</a> <a href="finder.html">Streak finder</a></p></div>{search()}</div>'
            f'{pin_html(site, pin) if pin else ""}<div class="board">{lead_html}<div class="side">{side_html}</div></div>{kpi}'
            f'<section id="since" hidden><h2>Since your last visit</h2><div class="list"></div><a class="more" href="following.html">Everything you follow</a></section>'
            f'{site.picks_html(picks)}{tn}{last}'
            + section("Chasing history", f'<ol class="race">{"".join(race_row(site, c) for c in chase)}</ol>', ("active-streaks.html", f"All {len(now)} active streaks"), "chasing", "The bar is the run so far. The far end is the record, the black mark the next run to catch. Regular season only.")
            + f'<div class="cols brief">{cols}</div>' + (f'<div class="cols brief">{cols2}</div>' if cols2 else "")
            + section("All-time records", records_table(site, PREVIEW), ("records.html", "All records"), "records", cls="brief")
            + '<details class="how"><summary>How this is counted</summary><ul><li>Games a player missed change nothing. Any time on the floor is a game played.</li><li>Regular season and playoffs are counted apart.</li><li>Games whose box score lacks the stat end a run and mark it “at least.”</li></ul><p><a href="how-it-works.html">All the rules</a></p></details>')
    h0 = site.story(lead, night)[0] if lead else f"{chase[0]['name']} has {W.noun(chase[0]['mark'], chase[0]['length'])}"
    c = lead or chase[0]
    card = {"name": c["name"], "face": L.hs.get(c["pid"], ""), "big": f"{c['length']:,}", "label": "straight " + MARK[c["mark"]].title if c["event"] != "first" else MARK[c["mark"]].title[:-1],
            "line": card_line(c), "day": W.date(day)} if lead else None
    share = (f"{W.date(day)}: {h0}.", f"nights/{day}.html")
    desc = f"Which NBA streaks ended, which grew and what is at stake next, with every game behind them. {h0}. Games through {W.date(site.through)}."
    write("index.html", L.page("index.html", "NBA Streaks and Droughts Today | HoopsMatic", desc, body, "", share=share, card=card, again=False))


def on_this_date(site):
    """A top-10 run that ended on this calendar day, when there is one."""
    md, best = site.today.isoformat()[5:], None
    for m in C.STREAK_MARKS:
        log = site.logs[REG]
        r = log.runs(m.id)
        for x in site.board(m.id, REG)[0]:
            a = int(r["after"][x["i"]])
            if x["rank"] <= 10 and x["length"] >= 5 and a >= 0 and not x["cut"] and log.date[a][5:] == md and log.date[a][:4] != str(site.today.year):
                if best is None or x["rank"] < best[1]["rank"]:
                    best = (m.id, x, a)
    if not best:
        return ""
    mid, x, a = best
    log = site.logs[REG]
    u = site.ask(x["pid"], mid, REG, x["gid"])
    return section("On this date", f'<div class="side" style="border-top:0"><article class="story">{site.look.face(x["pid"], 48)}<div><h3><a href="{u}">{W.date(log.date[a])}: {esc(W.own(site.h.names[x["pid"]]))} {esc(W.noun(mid, x["length"]))} end</a></h3>'
                   f'<p>He finished with {W.value(mid, S.line_of(log, a))} against the {esc(site.opp(log, a))}. It is still {W.rank_phrase({"rank": x["rank"], "tied": sum(1 for y in site.board(mid, REG)[0] if y["length"] == x["length"]) - 1}, REG)}.</p><p class="lk"><a href="{u}">See every game</a></p></div></article></div>')


def night_pages(site):
    ns = list(site.nights().items())
    old = sorted(f[:-5] for f in os.listdir(P("nights")) if re.match(r"\d{4}-\d\d-\d\d\.html$", f)) if os.path.isdir(P("nights")) else []
    days = sorted(set(old) | {d for d, _ in ns})
    for d, st in ns:
        night, k = site.h.as_of(d), days.index(d)
        links = "".join(f'<a href="{x}.html">{t} {W.date(x)}</a>' for x, t in ((days[k - 1] if k else None, "Earlier:"), (days[k + 1] if k + 1 < len(days) else None, "Later:")) if x)
        n = int(site.got[d])
        body = (f'<h1>NBA streaks, {W.weekday(d)}, {W.date(d)}</h1><p class="stamp">{W.cap(W.count(n, "game"))}, all final. Ranks as they stood after that night.</p>'
                + (f'<div class="side" style="margin-top:16px">{"".join(site.story_html(s, night, 48, "../") for s in st)}</div>' if st else '<p class="sum">No run of note changed that night.</p>')
                + f'<p class="chips">{links}<a href="../index.html">Today</a></p>')
        h0 = site.story(st[0], night)[0] if st else ""
        write(f"nights/{d}.html", site.look.page(f"nights/{d}.html", f"NBA Streaks on {W.date(d)}: What Ended and What Grew | HoopsMatic",
              f"Every NBA streak and drought of note that changed on {W.date(d)}." + (f" {h0}." if h0 else ""), body, "", [(f"nights/{d}.html", W.date(d))], noindex=True,
              share=(f"{W.date(d)}: {h0}." if h0 else f"NBA streaks on {W.date(d)}.", f"nights/{d}.html")))


# --------------------------------------------------------------------------- #
# The other section pages
# --------------------------------------------------------------------------- #
def records(site):
    parts = ""
    for fam in BS.FAMILIES:
        parts += section(fam, records_table(site, [m.id for m in C.STREAK_MARKS if m.family == fam]))
    parts += section("In the playoffs", records_table(site, [m.id for m in C.STREAK_MARKS if m.id in ("pts10", "pts20", "pts25", "pts30", "pts40", "dd", "td", "reb10", "ast10", "tpm1")], PO))
    body = (f'<div class="top"><div><h1>NBA streak records</h1><p class="sum">The longest runs in NBA history for every mark, and who is closest now. Regular season unless it says playoffs.</p><p class="stamp">{site.coverage()}</p></div>{search()}</div>{parts}'
            '<p class="chips"><a href="finder.html">Set your own mark</a><a href="compare.html">Compare two runs</a><a href="droughts.html">Longest droughts</a><a href="feats.html">Rare games</a><a href="how-it-works.html">How this is counted</a></p>')
    b = site.board("pts30", REG)[0][0]
    write("records.html", site.look.page("records.html", "NBA Streak Records: The Longest Runs in Every Stat | HoopsMatic",
          "The record for consecutive games with 10, 20, 30, 40 and 50 points, a made three, a double-double, a triple-double and more, with the longest active run next to each.",
          body, "records", [("records.html", "Records")], share=(f"{W.sentence(site.h.names[b['pid']], 'pts30', b['length'])}. Every NBA streak record:", "records.html")))


def active(site):
    runs, L = active_runs(site), site.look
    days = [d for d in site.slate_days if site.got[d] >= site.due.get(d, 0)]
    prev = days[-2] if len(days) > 1 else None
    plays = {g[k] for g in site.next_games for k in ("home", "away")}
    TEAM_NOW.update(site.night.log(ALL).df.drop_duplicates("personId", keep="last").set_index("personId")["franchise"].to_dict())
    by = collections.defaultdict(list)
    for s in runs:
        by[(s["scope"], s["mark"])].append(s)
    groups = ""
    for sc in C.SCOPES:
        big = ""
        for m in C.STREAK_MARKS:
            rows = by.get((sc, m.id))
            if not rows:
                continue
            tr = ""
            pos = BS.competition_positions([x["length"] for x in rows])
            for k, s in zip(pos, rows):
                team = TEAM_NOW[s["pid"]]
                g = site.next_by_team.get(team) if sc != PO else None
                opp = (g["away"] if g["home"] == team else g["home"]) if g else None
                p = site.night.place(m.id, sc, s["length"], s["first_gid"], s["pid"])
                mark = f'<span class="pill ok">+1 on {W.date(s["last"], False)}</span>' if s["last"] == site.through else ""
                mile = f'<span class="pill">{s["length"]} games</span>' if s["length"] % 50 == 0 or s["length"] in (10, 25, 75) else ""
                u = site.ask_run(s)
                rid = u[5:-5]
                sub = f"Since {W.date(s['first'])}"
                nx = f"{W.date(g['date'], False)} vs. {W.nick(opp)}" if g else "—"
                tr += (f'<tr data-run="{rid}" data-pid="{s["pid"]}" data-team="{team_slug(team)}" data-scope="{sc}" data-mark="{m.id}" data-fam="{m.family.lower()}" data-tonight="{int(team in plays and sc != PO)}">'
                       f'<td class="num dim">{k}</td><td class="p"><span class="pl">{L.face(s["pid"], 32)}<span>{L.player(s["pid"])} {mile}<span class="s only">{sub}</span></span></span></td><td class="a num v"><a class="box" href="{u}">{s["length"]:,}</a></td><td class="x">{sub} {mark}</td>'
                       f'<td class="a num">{("#" + format(p["rank"], ",")) if p["rank"] <= 1000 else "—"}</td><td class="x"><span class="cl"><span>{L.logo(opp) if g else ""}{nx}</span></span></td></tr>')
            s0 = rows[0]
            now = ("+1 on " if s0["last"] == site.through else "last played ") + W.date(s0["last"], False)
            big += (f'<details class="sub grp" data-group id="{sc}-{m.id}"><summary>{L.face(s0["pid"], 36)}<span class="gt"><b>{esc(W.cap(m.title))}</b><span class="lead1">{esc(s0["name"])}, {now}</span></span>'
                    f'<span class="gr"><span class="num">{s0["length"]:,}</span><span class="gn">{W.count(len(rows), "run")}</span></span></summary>'
                    f'<table class="t"><thead><tr><th>No.</th><th>Player</th><th class="a">Games</th><th class="x">Started</th><th class="a">All-time</th><th class="x">Next game</th></tr></thead><tbody>{tr}</tbody></table>'
                    f'<p class="links"><a href="{site.cat(m.id, sc)}">{esc(W.cap(m.title))}: the all-time list</a></p></details>')
        if big:
            groups += f'<div data-big><h3>{W.SCOPE_NAME[sc]}</h3><div class="grps">{big}</div></div>'
    teams = sorted({TEAM_NOW[s["pid"]] for s in runs})
    opt = lambda name, lab, items: f'<label>{lab}<select name="{name}"><option value="">All</option>{"".join(f"<option value={v}{s}>{esc(t)}</option>" for v, t, s in items)}</select></label>'
    sel = (opt("mark", "Stat", [(m.id, W.cap(m.title), "") for m in C.STREAK_MARKS]) + opt("team", "Team", [(team_slug(t), t, "") for t in teams])
           + opt("scope", "Games", [(s, W.SCOPE_NAME[s], " selected" if s == REG else "") for s in C.SCOPES]) + opt("fam", "Kind", [(f.lower(), f, "") for f in BS.FAMILIES]))
    n = sum(1 for s in runs if s["scope"] == REG)
    top = runs and max((s for s in runs if s["scope"] == REG), key=lambda s: s["length"])
    body = (f'<div class="top"><div><h1>Active NBA streaks</h1><p class="sum">{n} regular-season runs are still going. The longest: {L.player(top["pid"])}, {W.noun(top["mark"], top["length"])}.</p><p class="stamp">{site.coverage()}</p></div>{search()}</div>'
            + f'<section id="all"><h2>The leader in each stat</h2><p class="note">Tap a stat for every run still going.</p><div id="af" data-scope="{REG}"><div class="filters">{sel}</div><p class="tog"><button type="button" data-t="tonight" aria-pressed="false">Plays {W.date(site.next_day, False) if site.next_day else "next"}</button><button type="button" data-t="mine" aria-pressed="false">Following</button><button type="button" id="af-reset">Reset</button></p></div><p class="note" id="af-n" aria-live="polite"></p>{groups}</section>'
            + '<p class="chips"><a href="on-a-run.html">Players on a run</a><a href="droughts.html">Droughts</a><a href="finder.html?c=pts.ge.25&amp;open=1" rel="nofollow">25 points, still going</a><a href="records.html">All-time records</a></p>'
            + f'<details class="how"><summary>How long a run has to be to show here</summary><p>' + ", ".join(f"{MARK[k].title} {v}" for k, v in list(FLOORS.items())) + '. “All-time” is the rank among every run in NBA history.</p></details>')
    write("active-streaks.html", L.page("active-streaks.html", "Active NBA Streaks: Every Run Still Going | HoopsMatic",
          f"{n} active NBA streaks through {W.date(site.through)}: points, threes, double-doubles, rebounds, assists, steals and blocks, with all-time rank and next game.", body, "active",
          [("active-streaks.html", "Active streaks")], share=(f"Through {W.date(site.through)}, the longest active NBA streak: {W.sentence(top['name'], top['mark'], top['length'])}.", "active-streaks.html")))


TEAM_NOW = {}       # player -> the franchise of his latest game


def droughts(site):
    dry = drought_rows(site, 30)
    ended = []
    for d, st in site.nights().items():
        ended += [(d, s) for s in st if s["event"] == "drought_over"]
    cold = cold_form(site)
    tbl = lambda ms: records_table(site, ms)
    uni = [m.id for m in C.DROUGHT_MARKS if m.id in ("u_pts10", "u_reb10", "u_ast5", "u_stl1", "u_blk1", "u_tpm1")]
    rest = [m.id for m in C.DROUGHT_MARKS if m.id not in uni]
    b = site.board("u_pts10", REG)[0]
    topn = [x for x in b if x["rank"] == 1]
    who = " and ".join(site.look.player(x["pid"]) for x in topn)
    now = f'<ol class="r">{"".join(drought_li(site, s) for s in dry[:10])}</ol>' + (f'<details><summary>{len(dry) - 10} more</summary><ol class="r" style="border-top:1px solid var(--line)">{"".join(drought_li(site, s) for s in dry[10:])}</ol></details>' if len(dry) > 10 else "") if dry else '<p class="note">Nobody is in an unusual drought right now.</p>'
    body = (f'<div class="top"><div><h1>NBA droughts</h1><p class="sum">Players who stopped doing what they usually do, and the longest droughts in NBA history.</p><p class="stamp">{site.coverage()}</p></div>{search()}</div>'
            '<p class="chips"><a href="#now">Unusual right now</a><a href="#over">Just ended</a><a href="#ever">Longest ever</a><a href="#cold">Gone cold</a></p>'
            + section("Unusual right now", now, sid="now", note=f"Players who reached the mark in at least half of up to {S.DROUGHT_PRIOR} games right before the drought (at least {S.DROUGHT_MIN_PRIOR}), and still play at least {S.DROUGHT_MIN_MINUTES:.0%} of those minutes. For threes: at least {S.DROUGHT_MIN_ATTEMPTS} attempts during it. Most games missed against his own rate first.")
            + section("Just ended", (f'<div class="side" style="border-top:0">{"".join(site.story_html(s, site.h.as_of(d)) for d, s in ended[:6])}</div>' if ended else '<p class="note">No unusual drought ended in the last seven nights.</p>'), sid="over")
            + section("Longest ever", f'<p class="sum">The longest stretch under 10 points is {topn[0]["length"]} regular-season games, by {who}.</p><div style="margin-top:12px">{tbl(uni)}</div><details><summary>Higher marks</summary>{tbl(rest)}</details>', sid="ever", note="Every player is listed, scorers or not, so the longest ones belong to players who rarely reached the mark.")
            + section("Gone cold", cold, sid="cold", note="The opposite of On a run: two or fewer in his last 10 games, against at least half of his earlier games this season (10 or more). The two samples share no game, and only games with 15 or more minutes count in both."))
    write("droughts.html", site.look.page("droughts.html", "NBA Droughts: Longest Ever and Active Right Now | HoopsMatic",
          f"Who has stopped scoring, shooting or rebounding like himself, and the longest droughts in NBA history: {topn[0]['length']} straight games under 10 points, games without a made three and more.", body, "droughts", [("droughts.html", "Droughts")],
          share=(f"The longest drought under 10 points in NBA history is {topn[0]['length']} straight regular-season games ({W.names([site.h.names[x['pid']] for x in topn])}).", "droughts.html")))


def cold_form(site):
    log, out = site.night.log(REG), []
    d = log.df
    mine = (d["season"] == site.h.season) & (d["mins"] >= 15)
    for pid, g in d[mine].groupby("personId", sort=False):
        if len(g) < 20 or g["day"].iloc[-1] < (site.today - datetime.timedelta(days=14)).isoformat() or site.out(pid):
            continue
        last, early, best = g.iloc[-10:], g.iloc[:-10], None
        for m in C.STREAK_MARKS:
            if not m.stat:
                continue
            a, b = int((last[m.stat] >= m.threshold).sum()), int((early[m.stat] >= m.threshold).sum())
            gap = b / len(early) - a / 10
            if a <= 2 and b / len(early) >= 0.5 and (best is None or gap > best[0]):
                best = (gap, m.id, a, b, len(early), float(last["mins"].mean()), float(early["mins"].mean()))
        if best:
            out.append((best, int(pid)))
    out.sort(key=lambda x: (-x[0][0], site.h.names[x[1]]))
    if not out:
        return '<p class="note">Nobody fits right now.</p>'
    return '<ol class="r">' + "".join(f'<li>{site.look.face(p, 40)}<span class="who"><span class="nm">{site.look.player(p)}</span><span class="sub">{esc(W.cap(MARK[b[1]].title))}. Before: {b[3]} of {b[4]} ({100 * b[3] / b[4]:.0f}%). Minutes: {b[6]:.1f} then, {b[5]:.1f} now</span></span><span class="v num">{b[2]} of 10<small>lately</small></span></li>' for b, p in out[:12]) + "</ol>"


def feats(site, feat_data, players):
    lat, log = latest_feats(site), site.logs[REG]
    tabs, panes = "", ""
    for k, f in enumerate(BS.FEATS):
        fid, (n, last) = f["id"], lat[f["id"]]
        tabs += f'<a href="?feat={fid}" data-v="{fid}"{" aria-current=true" if not k else ""} rel="nofollow">{esc(f["label"])}</a>'
        i = last[0]
        pid, ago = int(log.pid[i]), (site.today - W.iso(log.date[i])).days
        said = f'The last one: {site.look.player(pid)}, {W.date(log.date[i])}, {"today" if ago == 0 else "yesterday" if ago == 1 else f"{ago:,} days ago"}. There have been {n:,} in the regular season' + (" since steals and blocks were first kept in 1973-74." if fid == "f5x5" else ".")
        rows = "".join(f'<tr><td class="num dim">{r[0]}</td><td class="p">{site.look.who(int(r[1].rsplit("-", 1)[1]), "", f"{r[3]} to {r[4]}")}</td><td class="a num v">{r[2]}</td><td class="x">{r[3]} to {r[4]}</td></tr>' for r in ranked(feat_data[fid])[:50])
        panes += (f'<div data-tab="{fid}"{" hidden" if k else ""}><p class="sum">{said}</p><div class="cols" style="margin-top:22px">'
                  + section(f"Latest {f['label'].lower()}" if fid != "f5x5" else "Latest 5×5 games", f'<ol class="r">{"".join(feat_line(site, log, j) for j in last)}</ol>')
                  + section("Most in a career", f'<table class="t"><thead><tr><th>Rank</th><th>Player</th><th class="a">Games</th><th class="x">From</th></tr></thead><tbody>{rows}</tbody></table>') + "</div></div>")
    body = (f'<div class="top"><div><h1>Rare games in the NBA</h1><p class="stamp">{site.coverage()} Regular season.</p></div>{search()}</div><p class="chips" id="tabs" data-key="feat">{tabs}</p>{panes}'
            '<details class="how"><summary>How this is counted</summary><ul><li>A triple-double is 10 or more in three of points, rebounds, assists, steals and blocks.</li><li>A 5×5 game is five or more in all five. Steals and blocks have been kept since 1973-74, so none before that can be known.</li><li>Older games without rebounds or assists on file cannot be counted, so totals for players of the 1950s and 1960s are a minimum.</li></ul></details>')
    write("feats.html", site.look.page("feats.html", "NBA Rare Games: Triple-Doubles, 50-Point Games, 5×5s | HoopsMatic",
          "Who did it last, when, and who did it most: triple-doubles, 40, 50 and 60-point games, 5×5 games, 20-rebound and 20-assist games.", body, "feats", [("feats.html", "Rare feats")],
          share=("Who did it last and who did it most: NBA triple-doubles, 50-point games, 5×5s and more.", "feats.html")))


def ranked(rows):
    """Career counts with shared ranks for ties (the data file numbers them 1, 2, 3)."""
    pos = BS.competition_positions([r[2] for r in rows])
    return [[p] + list(r[1:]) for p, r in zip(pos, rows)]


def team_runs(site, fr):
    """This franchise now: its players' longest active runs, and franchise records in reach."""
    log, runs = site.night.log(REG, "team"), []
    for m in C.STREAK_MARKS:
        r = log.runs(m.id)
        ok = r["open"] & (log.franchise[r["first"]] == fr) & (log.col("season")[r["last"]] == site.h.season) & (r["length"] >= S.MIN_LEN[m.id])
        for i in np.flatnonzero(ok):
            pid = int(r["pid"][i])
            if TEAM_NOW[pid] != fr:
                continue
            n, gid = int(r["length"][i]), str(log.gid[r["first"][i]])
            p = site.night.place(m.id, REG, n, gid, pid, fr)
            runs.append({"mark": m.id, "pid": pid, "name": site.h.names[pid], "length": n, "first": log.date[r["first"][i]], "gid": gid, "team_place": p})
    runs.sort(key=lambda s: (s["team_place"]["rank"], -s["length"] / max(1, s["team_place"]["record"]), s["name"]))
    seen, out = set(), []
    for s in runs:
        if s["pid"] not in seen and not site.out(s["pid"]):
            seen.add(s["pid"])
            out.append(s)
    return out


def teams_index(site, best_all):
    marks = ["pts10", "pts20", "pts30", "tpm1", "dd", "td", "reb10", "ast10"]
    tabs, panes, L = "", "", site.look
    story = {fr: team_runs(site, fr) for fr in FRANCHISES}
    for k, mid in enumerate(marks):
        t = W.cap(MARK[mid].title)
        tabs += f'<a href="?stat={mid}" data-v="{mid}"{" aria-current=true" if not k else ""} rel="nofollow">{esc(t)}</a>'
        rows = ""
        for fr in FRANCHISES:
            b = site.night.all(mid, REG, fr)
            top = S.holders(site.night, mid, REG, list(range(min(3, int((b.length == b.length[0]).sum())))), fr) if len(b) else []
            now = next((s for s in sorted(story[fr], key=lambda s: -s["length"]) if s["mark"] == mid), None)
            rows += (f'<tr><td class="p"><span class="pl">{L.logo(fr, 28)}<span>{L.team(fr)}<span class="s only">{esc(W.names([x["name"] for x in top])) if top else ""}</span></span></span></td><td class="a num v">{top[0]["length"] if top else "—"}</td><td class="x"><span class="pl"><span class="fs sm">{"".join(L.face(x["pid"], 32) for x in top[:2])}</span><span>{" and ".join(L.player(x["pid"]) for x in top) if len(top) < 3 else W.names([x["name"] for x in top])}</span></span></td></tr>')
        panes += f'<div data-tab="{mid}"{" hidden" if k else ""}><table class="t" style="margin-top:14px"><thead><tr><th>Franchise</th><th class="a">Record</th><th class="x">Held by</th></tr></thead><tbody>{rows}</tbody></table></div>'
    cards = ""
    for fr in FRANCHISES:
        s = story[fr][0] if story[fr] else None
        if s:
            p = s["team_place"]
            what = f"{W.ordinal(p['rank'])}-longest in franchise history" if p["rank"] > 1 else "the longest in franchise history" if not p["tied"] else "tied for the longest in franchise history"
            t = f'{L.player(s["pid"])}: {esc(W.noun(s["mark"], s["length"]))} for the team, {what}'
        else:
            t = "No player run long enough to list here right now"
        cards += f'<li>{L.logo(fr, 32)}<span class="who"><span class="nm">{L.team(fr)}</span><span class="sub">{t}</span></span><span></span></li>'
    body = (f'<div class="top"><div><h1>Player streaks by NBA team</h1><p class="sum">What is going on with each team\'s players now, and each franchise\'s records. These are runs by players, not winning streaks.</p><p class="stamp">{site.coverage()}</p></div>{search()}</div>'
            + section("Right now", f'<ol class="r two">{cards}</ol>', note="The run that ranks highest in its franchise\'s history, counting only games with the team.")
            + section("Franchise records", f'<p class="chips" id="tabs" data-key="stat">{tabs}</p>{panes}', note="Regular season. Each franchise includes its years in other cities. A dash means no run of two or more games on file."))
    write("teams.html", L.page("teams.html", "NBA Player Streaks by Team: Franchise Records | HoopsMatic",
          "Each NBA franchise's record for consecutive 10, 20 and 30-point games, games with a three, double-doubles and more, and the run to watch on every team now.", body, "teams", [("teams.html", "Teams")],
          share=("The player streak to watch on every NBA team, and each franchise's records.", "teams.html")))


def following(site):
    body = ('<h1>Following</h1><p class="sum">The players, teams, records and runs you follow, and what happened to them.</p><!--bar--><div id="mine"><p class="note">Loading...</p></div>'
            '<details class="how" open><summary>How following works</summary><ul><li><span id="where">Your list stays in this browser. Clearing the browser\'s data clears it.</span> Nobody else sees it, and there is nothing to sign up for.</li><li>With a free <a href="https://hoopsmatic.com/profile/">HoopsMatic profile</a> in this browser, the list is saved with it and follows you to your other devices.</li>'
            '<li>When a run ends, it moves to “Ended” for two weeks with the game that ended it. Its page stays for good.</li><li>If you follow the player, his next run shows up by itself once it is long enough to list.</li></ul></details>'
            '<noscript><p class="sum">Following needs JavaScript. Every run is on the <a href="active-streaks.html">active streaks</a> page.</p></noscript>')
    write("following.html", site.look.page("following.html", "The NBA Streaks You Follow | HoopsMatic", "Your followed players, teams and NBA streaks.", body, "following", [("following.html", "Following")], noindex=True,
          share=("Follow any NBA streak and see when it ends:", "following.html")))


FIND = [("pts", "Points"), ("reb", "Rebounds"), ("ast", "Assists"), ("stl", "Steals"), ("blk", "Blocks"), ("tpm", "Threes")]      # threes last, as everywhere
FIND_MORE = [("min", "Minutes or more"), ("tpa", "Threes tried")]
TRY = [("50 points", "c=pts.ge.50"), ("35 points and 10 assists", "c=pts.ge.35,ast.ge.10"), ("40 points at home", "c=pts.ge.40&where=home"), ("20 rebounds since 2000", "c=reb.ge.20&from=2000"),
       ("Five threes, still going", "c=tpm.ge.5&open=1"), ("30 points against the Celtics", "c=pts.ge.30&opp=boston-celtics"), ("30 points in the playoffs", "c=pts.ge.30&games=po")]


def finder(site):
    """Like the Salary Finder: a column beside the answer on a desktop; on a phone a panel from the left
    that a Filters button shows and hides, open on arrival unless the address brings a question. The form
    opens filled in with 30 points, so the page starts with an answer. Every change asks again."""
    opt = lambda rows: "".join(f'<option value="{v}">{esc(t)}</option>' for v, t in rows)
    box = lambda op, k, t, v="": f'<label>{t}<input name="{op}_{k}" type="number" inputmode="numeric" min="0" max="120" placeholder="Any" value="{v}"></label>'
    clubs = [(team_slug(t), t) for t in FRANCHISES]
    years = [(str(y), C.season_label(y)) for y in range(site.h.season, 1945, -1)]
    form = ('<form id="finder"><div class="fh"><h2 id="f-title">Games with at least</h2><button type="button" id="f-clear">Clear all</button><button type="button" id="f-close" aria-label="Close filters"><span aria-hidden="true">×</span></button></div>'
            f'<div class="marks">{"".join(box("ge", k, t, 30 if k == "pts" else "") for k, t in FIND)}</div>'
            '<details id="f-more" open><summary>More filters<small id="f-say">Regular season</small></summary>'
            '<div class="filters"><label class="all">Games<select name="games"><option value="rs">Regular season</option><option value="po">Playoffs</option><option value="all">Both together</option></select></label>'
            '<label class="all">Where<select name="where"><option value="">Home and away</option><option value="home">Home only</option><option value="away">Away only</option></select></label>'
            f'<label>Playing for<select name="team"><option value="">Any team</option>{opt(clubs)}</select></label><label>Against<select name="opp"><option value="">Any team</option>{opt(clubs)}</select></label>'
            f'<label>From<select name="from"><option value="">The start</option>{opt(years)}</select></label><label>To<select name="to"><option value="">Now</option>{opt(years)}</select></label>'
            f'{"".join(box("ge", k, t) for k, t in FIND_MORE)}</div>'
            f'<h3>And at most</h3><div class="marks">{"".join(box("le", k, t) for k, t in FIND)}</div></details>'
            '<p class="tog"><button type="button" data-t="one" aria-pressed="false">One per player</button><button type="button" data-t="open" aria-pressed="false">Still going</button></p><p class="fgo"><button class="go" type="submit">Show results</button></p></form><div id="f-back"></div>')
    body = (f'<h1>NBA streak finder</h1><p class="sum">Type a mark for the longest runs since 1946-47.</p><p class="stamp">{site.coverage()}</p>'
            f'<div class="finder">{form}<div class="ans"><p class="fbar"><button type="button" id="f-open" aria-expanded="false" aria-controls="finder">Filters</button></p><div id="f-head" aria-live="polite"><h2>The longest runs</h2></div><!--bar--><div id="found"></div></div></div>'
            '<noscript><p class="sum">The finder needs JavaScript. The most asked marks have their own pages: <a href="records.html">all records</a>.</p></noscript>'
            + section("Try one of these", f'<p class="chips" id="try">{"".join(f"<a href={chr(34)}?{esc(q)}{chr(34)} rel={chr(34)}nofollow{chr(34)}>{esc(t)}</a>" for t, q in TRY)}</p>')
            + section("Marks with their own page", f'<p class="chips">{"".join(f"<a href={chr(34)}{site.cat(k)}{chr(34)}>{esc(W.cap(MARK[k].title))}</a>" for k in ("pts30", "pts20", "reb10", "ast10", "tpm1", "dd") if k in MARK)}<a href="records.html">All records</a><a href="active-streaks.html">Active streaks</a></p>')
            + '<details class="how"><summary>How this is counted</summary><ul><li>Games a player missed never count against him.</li><li>Choosing home games, one opponent, one team or some seasons lines up only those games: “at home” is a run of home games in a row.</li>'
            '<li>A game whose box score lacks the stat ends the run, and the run is marked “at least.”</li><li>Play-in games and the NBA Cup final are in neither count.</li></ul><p><a href="how-it-works.html">All the rules</a></p></details>')
    write("finder.html", site.look.page("finder.html", "NBA Streak Finder: The Longest Runs at Any Mark | HoopsMatic", "Find the longest NBA streaks at any mark: points, rebounds, assists, threes, steals and blocks, alone or together, by season, team, opponent, home or away.",
          body, "finder", [("finder.html", "Streak finder")], share=("Find the longest NBA streaks at any mark:", "finder.html")))


def compare(site):
    opts, seen = [], set()
    def add(mid, scope, x, name):
        rid = C.run_id(site.look.slug(x["pid"]), mid, scope, x.get("gid") or x["first_gid"])
        if rid in site.want and rid not in seen:
            seen.add(rid)
            opts.append((rid, f"{name}: {W.noun(mid, x['length'])}"))
    for m in C.STREAK_MARKS:
        for x in site.board(m.id, REG)[0][:5]:
            add(m.id, REG, x, site.h.names[x["pid"]])
    n_rec = len(opts)
    for c in S.chasing(site.night, REG, 40):
        add(c["mark"], REG, c, c["name"])
    rows = site.board("pts30", REG)[0]
    a, b = (C.run_id(site.look.slug(x["pid"]), "pts30", REG, x["gid"]) for x in (rows[1], rows[0]))
    sel = lambda i, lab, v: (f'<label>{lab}<select id="{i}"><optgroup label="Active now">{"".join(f"<option value={r}>{esc(t)}</option>" for r, t in opts[n_rec:])}</optgroup><optgroup label="Longest in history">'
                             f'{"".join(f"<option value={r}{' selected' if r == v else ''}>{esc(t)}</option>" for r, t in opts[:n_rec])}</optgroup></select></label>')
    body = (f'<h1>Compare two streaks</h1><div id="compare" data-a="{a}" data-b="{b}"><section id="cmp-out" aria-live="polite"><p class="note">Loading both runs...</p></section>'
            f'<section><h2>Pick two runs</h2><form id="cmp-form"><div class="vs">{sel("cmp-a", "First run", a)}{sel("cmp-b", "Second run", b)}</div>'
            '<p class="acts"><button class="go" type="submit">Compare</button></p></form><p class="note">Any run with a page can be compared: open it and tap Compare. Games without the stat on file are never filled in.</p></section><div id="cmp-more"></div></div>'
            f'<noscript><p class="sum">The comparison needs JavaScript. The two pages have every game: <a href="runs/{a}.html">{esc(site.h.names[rows[1]["pid"]])}</a> and <a href="runs/{b}.html">{esc(site.h.names[rows[0]["pid"]])}</a>.</p></noscript>'
            f'<template id="cmp-bar">{bar("Two NBA streaks, game by game:", "compare.html", card={"vs": []}, v=site.look.v)}</template>')
    write("compare.html", site.look.page("compare.html", "Compare Two NBA Streaks Game by Game | HoopsMatic", "Put two NBA streaks side by side: length, averages through the same number of games, best and worst nights, and what ended each one.",
          body, "", [("compare.html", "Compare")], canonical="compare.html"))


def how_page(site):
    t = RULES.format(prior=S.DROUGHT_PRIOR, minp=S.DROUGHT_MIN_PRIOR, minl=S.DROUGHT_MIN_LEN, minm=f"{100 * S.DROUGHT_MIN_MINUTES:.0f}", att=S.DROUGHT_MIN_ATTEMPTS)
    gaps = "".join(f'<tr><td class="p">{W.cap(W.STAT[MARK[k].stat][2])}</td><td class="a num">{g:,}</td><td>{C.season_label(a) + " to " + C.season_label(b) if g else "—"}</td></tr>' for k in ("pts10", "reb10", "ast5", "stl1", "blk1", "tpm1") for g, a, b in [site.gaps(k)])
    body = (f'<h1>How streaks and droughts are counted</h1><p class="stamp">{site.coverage()}</p><div class="read">{t}</div><section><h2>Games with a stat missing</h2><table class="t"><thead><tr><th>Stat</th><th class="a">Games</th><th>Seasons</th></tr></thead><tbody>{gaps}</tbody></table>'
            '<p class="note">Counted from the season the NBA began to keep each stat, regular season and playoffs.</p></section><p class="chips"><a href="records.html">Records</a><a href="active-streaks.html">Active streaks</a></p>')
    write("how-it-works.html", site.look.page("how-it-works.html", "How NBA Streaks Are Counted: Rules and Missing Data | HoopsMatic", "What counts as a game, a run and a drought, how ties and trades work, and which old box scores are incomplete.", body, "", [("how-it-works.html", "How it works")],
          share=("How NBA streaks and droughts are counted:", "how-it-works.html")))


def editors(site):
    """The week's stories in the order picked, with the reason and the games behind each."""
    out = ""
    for d, st in site.nights().items():
        night, tr = site.h.as_of(d), ""
        for k, s in enumerate(st):
            h, t, links = site.story(s, night)
            plain = re.sub(r"<[^>]+>", "", t)
            stat = f"{W.date(d)}: {h}. {plain}"
            tr += (f'<tr><td class="num dim">{"Lead" if not k else k + 1}</td><td class="p"><a href="{links[0][0]}">{esc(h)}</a><span class="s">{t}</span><span class="s">Why: {esc(s["why"])}{("; also " + ", ".join(MARK[a].title for a in s["also"])) if s["also"] else ""}</span>'
                   f'<button type="button" data-copy="{esc(stat)} https://hoopsmatic.com/streaks-droughts/{links[0][0]}" style="margin:6px 0">Copy stat</button></td><td><a class="box" href="{game_page(s["game"]["gid"])}">Box score</a></td></tr>')
        out += section(f"{W.weekday(d)}, {W.date(d)}", f'<table class="t"><thead><tr><th>Order</th><th>Story</th><th>Source</th></tr></thead><tbody>{tr}</tbody></table>' if tr else '<p class="note">Nothing of note.</p>')
    body = f'<h1>The week in streaks, for editors</h1><p class="sum">Every story picked for the last {len(site.nights())} nights, in order, with the reason. Ranks are as of each night.</p><p class="stamp">{site.coverage()}</p>{out}'
    write("editors.html", site.look.page("editors.html", "Streaks for Editors | HoopsMatic", "Verified streak facts for the last seven nights.", body, "", [("editors.html", "Editors")], noindex=True,
          share=("The week in NBA streaks, with every fact and its box score:", "editors.html")))


# --------------------------------------------------------------------------- #
# Data the browser asks for
# --------------------------------------------------------------------------- #
def follow_json(site):
    rows, team = [], TEAM_NOW
    for s in active_runs(site) + drought_rows(site, 999):
        if s["scope"] == ALL:
            continue
        t = team.get(s["pid"]) or s["teams"][-1]
        g = site.next_by_team.get(t) if s["scope"] == REG else None
        u = site.ask_run(s)
        rows.append({"id": u[5:-5], "url": u, "pid": s["pid"], "f": site.look.hs.get(s["pid"], ""), "team": team_slug(t), "mark": s["mark"], "name": s["name"], "what": W.cap(MARK[s["mark"]].title) + (" (playoffs)" if s["scope"] == PO else ""), "len": s["length"], "last": s["last"],
                     **({"next": f"{W.date(g['date'], False)} vs. {W.nick(g['away'] if g['home'] == t else g['home'])}"} if g else {})})
    since = (W.iso(site.through) - datetime.timedelta(days=14)).isoformat()
    for sc in (REG, PO):
        log = site.night.log(sc)
        for m in C.STREAK_MARKS:
            r = log.runs(m.id)
            a = r["after"]
            for i in np.flatnonzero((a >= 0) & (log.date[np.maximum(a, 0)] > since) & (r["length"] >= FLOORS[m.id])):
                s = S.run_facts(site.night, m.id, sc, i)
                ln = S.line_of(log, s["pos"][2])
                u = site.ask_run(s)
                rows.append({"id": u[5:-5], "url": u, "pid": s["pid"], "f": site.look.hs.get(s["pid"], ""), "team": team_slug(s["team"]), "mark": m.id, "name": s["name"], "what": W.cap(m.title) + (" (playoffs)" if sc == PO else ""), "len": s["length"], "last": s["last"],
                             "ended": ln["date"], "when": W.date(ln["date"], False), "by": f"{W.value(m.id, ln)} vs. {W.nick(ln['opp'])}"})
    # runs already published that ended below today's floors stay out: their pages say how they ended
    rows.sort(key=lambda x: (x.get("ended", "9999"), x["len"]), reverse=True)
    save("follow.json", {"through": site.through, "runs": rows})
    return len(rows)


NOW_A, NOW_B = "<!--hm-now-->", "<!--/hm-now-->"


def put_block(path, block, anchor):
    with open(path, encoding="utf-8") as f:
        t = f.read()
    t = re.sub(re.escape(NOW_A) + ".*?" + re.escape(NOW_B) + "\n?", "", t, flags=re.S)
    if anchor not in t:
        anchor = '<div class="seg" id="player-seg">'
        if anchor not in t:
            return False
    write(os.path.relpath(path, BASE), t.replace(anchor, f"{NOW_A}{block}{NOW_B}\n{anchor}", 1))
    return True


def best_run(site, pid):
    """A player's most significant run: the best all-time rank, in the regular season first;
    a longer but common run never beats a rarer one. None without a ranked run."""
    return site._best.get(pid)


def more_links(site, pid):
    to = site.sections(pid)
    return '<p class="links">' + "".join(f'<a href="{h}">{esc(t)}</a>' for h, t in to) + "</p>" if to else ""


def player_blocks(site):
    """Top of every player page: runs now, his best run in history, next target, Follow and Compare."""
    site._best = {}
    for sc in (REG, PO):
        found = {}
        for m in C.STREAK_MARKS:
            r, desc = site.logs[sc].runs(m.id), site.place_all(m.id, sc)
            if not len(desc):
                continue
            L = r["length"]
            rank = np.searchsorted(-desc, -L, side="left") + 1
            rank = np.where(rank > 100, 10 ** 6, rank)
            o = np.lexsort((-L, rank, r["pid"]))
            p = r["pid"][o]
            for i in o[np.r_[True, p[1:] != p[:-1]]]:          # his best one at this mark
                pid, k = int(r["pid"][i]), (int(L[i]) < FLOORS[m.id] or (int(L[i]) < 5 and int(rank[i]) > 25), int(rank[i]), -int(L[i]))      # same order as the headline (build_site.py)
                if L[i] >= 2 and (pid not in found or k < found[pid][0]):
                    found[pid] = (k, m.id, sc, int(i), int(rank[i]), int((desc == L[i]).sum()) - 1)
        for pid, v in found.items():
            site._best.setdefault(pid, v)
    mine = collections.defaultdict(list)
    for s in active_runs(site):
        if s["scope"] != ALL:
            mine[s["pid"]].append(s)
    n = 0
    for pid in site.h.names:
        path = P("players", site.look.slug(pid) + ".html")
        if not os.path.exists(path):
            continue
        b, rows, name = best_run(site, pid), "", site.h.names[pid]
        for s in sorted(mine.get(pid, []), key=lambda s: site.night.place(s["mark"], s["scope"], s["length"], s["first_gid"], pid)["rank"] / max(1, len(site.place_all(s["mark"], s["scope"]))))[:4]:
            p = site.night.place(s["mark"], s["scope"], s["length"], s["first_gid"], pid)
            nx = f"{W.cap(W.number(p['tie_in']))} more to tie {ordinal_place(p)}" if p.get("next") else "The record"
            rows += f'<tr><td class="p"><a href="../{site.ask_run(s)}">{esc(W.cap(W.noun(s["mark"], s["length"])))}</a><span class="s">{W.SCOPE_NAME[s["scope"]]}, since {W.date(s["first"])}</span></td><td class="a num">#{p["rank"]:,}</td><td class="x">{nx}</td></tr>'
        sig, cmp_ = "", ""
        if b:
            _, mid, sc, i, rank, tied = b
            log = site.logs[sc]
            r = log.runs(mid)
            L, gid = int(r["length"][i]), str(log.gid[r["first"][i]])
            rid = C.run_id(site.look.slug(pid), mid, sc, gid)
            sig = (f'<p class="sum">{W.cap(W.rank_phrase({"rank": rank, "tied": tied}, sc))} ({W.era_teams(log.date[r["first"][i]], log.date[r["last"][i]])}).' if rank <= 100 else f'<p class="sum">It began on {W.date(log.date[r["first"][i]])} and {"is still going" if r["open"][i] else "ended after his game on " + W.date(log.date[r["last"][i]])}.') + (
                f' <a href="../runs/{rid}.html">See every game</a>' if rid in site.want else "") + "</p>"
            rec = site.board(mid, sc)[0][0]
            other = C.run_id(site.look.slug(rec["pid"]), mid, sc, rec["gid"])
            if rid in site.want and other != rid and other in site.want:
                cmp_ = f'<a href="../compare.html?a={rid}&amp;b={other}" rel="nofollow">Compare with the record</a>'
        follow = f'<button type="button" data-follow="player:{pid}" data-name="{esc(name)}" data-say="Follow {esc(W.last_name(name))}">Follow {esc(W.last_name(name))}</button>' if pid in site.h.now else ""
        acts = f'<p class="acts">{follow}{cmp_}</p>' if follow or cmp_ else ""
        now = f'<section class="rn"><h2>Right now</h2><table class="t"><thead><tr><th>Active run</th><th class="a">All-time</th><th class="x">Next step</th></tr></thead><tbody>{rows}</tbody></table></section>' if rows else ""
        n += put_block(path, sig + acts + more_links(site, pid) + now, '<!--hm-more-->')
    return n


def ordinal_place(p):
    return f"a run of {p['next']:,}"


def team_blocks(site):
    for fr in FRANCHISES:
        L, rows = site.look, ""
        for s in team_runs(site, fr)[:6]:
            p = s["team_place"]
            near = "The franchise record" if p["rank"] == 1 and not p["tied"] else "Ties the franchise record" if p["rank"] == 1 else f"{W.cap(W.number(p['tie_in']))} more to tie {esc(W.names([x['name'] for x in S.holders(site.night, s['mark'], REG, p['next_i'], fr)]))} ({p['next']})"
            rows += f'<li>{L.face(s["pid"], 40)}<span class="who"><span class="nm">{L.player(s["pid"], "../")}</span><span class="sub">{esc(W.cap(W.noun(s["mark"], s["length"])))} for the team. {near}</span></span><span class="v num">#{p["rank"]}<small>in franchise history</small></span></li>'
        g = site.next_by_team.get(fr)
        nx = f' Next game: {W.date(g["date"], False)} vs. {L.team(g["away"] if g["home"] == fr else g["home"], "../")}.' if g else ""
        s_ = team_slug(fr)
        block = (f'<p class="stamp">{site.coverage()}{nx}</p><p class="acts"><button type="button" data-follow="team:{s_}" data-name="{esc(fr)}" data-say="Follow the {esc(W.nick(fr))}">Follow the {esc(W.nick(fr))}</button></p>'
                 + section("Right now", f'<ol class="r">{rows}</ol>' if rows else '<p class="note">No player has a run long enough to list here. Shorter ones may be going.</p>', note="Runs by players, counting only regular-season games with this franchise."))
        put_block(P("teams", s_ + ".html"), block, '<div class="seg" id="player-seg">')


def run_pages(site):
    """Build every wanted run page, twice round: pages link only to runs that have one."""
    for rid, (pid, mid, sc, gid) in list(site.ids.items()):
        if rid not in site.want:
            i = site.find(pid, mid, sc, gid) if mid in MARK and pid in site.h.names else None
            if i is None:       # a stat correction moved the start of the run: send the reader to the player
                s = site.look.slug(pid) if pid in site.h.names else None
                to = f"../players/{s}.html" if s and s + ".html" in site.look.pages else "../records.html"
                write(f"runs/{rid}.html", f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={to}"><title>This run was corrected | HoopsMatic</title></head><body><p>An official stat correction changed this run. <a href="{to}">See the player\'s runs</a>.</p></body></html>\n')
                continue
            site.want[rid] = i
    for rid, i in site.want.items():
        write(f"runs/{rid}.html", site.run_page(rid, i))
    return len(site.want)


def want_boards(site):
    """Ask for the run pages of every board's top rows before anything is drawn."""
    for m in C.MARKS:
        for sc in C.SCOPES:
            # Droughts under high marks are careers of players who never tried: long and thin.
            n = TOP_PAGES if m.kind == "streak" and sc != ALL else 10 if sc == REG and m.id in INDEXED else 3 if m.kind == "streak" or sc == REG else 0
            for x in site.board(m.id, sc)[0][:n]:
                site.ask(x["pid"], m.id, sc, x["gid"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-network", action="store_true")
    ap.add_argument("--today")
    a = ap.parse_args(argv)
    from zoneinfo import ZoneInfo
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.datetime.now(ZoneInfo("America/New_York")).date()
    site = Site(C.load(), today, not a.no_network)
    print(f"  games through {site.through} (complete through {site.complete}), next slate {site.next_day}", flush=True)
    want_boards(site)
    picks = site.picks()
    with open(P("feats-data.js"), encoding="utf-8") as f:
        t = f.read()
    grab = lambda k: json.loads(re.search(rf"window\.{k}=(.*?);\n", t).group(1))
    feat_data, players = grab("FEAT_DATA"), grab("STREAK_PLAYERS")
    active(site)
    index(site, picks)
    night_pages(site)
    records(site)
    droughts(site)
    feats(site, feat_data, players)
    teams_index(site, None)
    following(site)
    editors(site)
    how_page(site)
    n_follow = follow_json(site)
    print(f"  player pages: {player_blocks(site)}", flush=True)
    team_blocks(site)
    for m in C.MARKS:
        site.category(m.id)
        if m.id in PLAYOFF_PAGES:
            site.category(m.id, PO)
    compare(site)
    finder(site)
    finder_data.write(site)
    n = run_pages(site)
    for m in C.MARKS:
        save(f"boards/{m.id}.json", site.board_json(m.id))
    save("run-ids.json", dict(sorted(site.ids.items())))
    print(f"  {n} run pages, {n_follow} runs in follow.json, {len(picks)} question(s) for {site.next_day}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
