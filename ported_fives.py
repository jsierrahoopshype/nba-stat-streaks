"""The ten players on the court at every attempt of a new game, from Ball Don't
Lie (BDL) alone, and only when its data accounts for all of them. Standard
library only (bdl_games.py; the PC runner carries the result over).

A game is safe when all of this holds; if not, it gets no fives here and waits
for Ramiro Bentes' play-by-play. Never a guess:
  1  five starters a team; every substitution is one known player on the court
     for one known teammate off it; always five a team; nobody on the bench
     shoots, rebounds or loses the ball
  2  every attempt is one play in the play-by-play: same shooter, period and
     result, clocks at most 3 seconds apart, and no other play could be it
  3  no attempt comes after a substitution listed in the same second, and no
     substitution falls between the two clocks: BDL sometimes lists a change
     ahead of the shot it followed

Tested on 2025-26 and 2026-27 against Ramiro's: 1,455 safe games, 257,164
attempts with the same ten and 9 (in four games) without. That is why his file
has the last word once it has the game (ingest_current_season.py): one
different attempt and the whole game uses his fives.
"""

from __future__ import annotations

import collections
import re


def _left(clock) -> float | None:
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(clock or "").strip())
    return int(m.group(1) or 0) * 60 + float(m.group(2)) if m else None


def _ordered(plays: list) -> list:
    """[(period, seconds left, play)] by game clock, BDL's order within a
    second. A play without a clock takes the one before it. Changes made at
    0:00 come after the period's last plays."""
    out, last = [], {}
    for p in sorted(plays, key=lambda p: int(p.get("order") or 0)):
        per = p.get("period") or 0
        c = _left(p.get("clock"))
        if c is None:
            c = last.get(per, 720.0 if per <= 4 else 300.0)
        last[per] = c
        out.append((per, c, p))
    out.sort(key=lambda x: (x[0], -x[1], x[1] == 0 and x[2].get("type") == "Substitution"))
    return out


def game_fives(plays: list, lineups: list, shots: list, pmap: dict) -> tuple[list | None, str]:
    """([(team id, five, team id, five) per shot], "") or (None, why not).
    shots: [(period, clock, NBA.com player id, made)]; team ids are BDL's."""
    on, team = collections.defaultdict(set), {}
    for r in lineups:
        pid, t = pmap.get(str((r.get("player") or {}).get("id"))), (r.get("team") or {}).get("id")
        if pid is None:
            if r.get("starter"):
                return None, "1: a starter missing from the player map"
            continue
        team[pid] = t
        if r.get("starter"):
            on[t].add(pid)
    if len(on) != 2 or any(len(v) != 5 for v in on.values()):
        return None, "1: not five starters a team"

    rows, taken, subs = _ordered(plays), collections.defaultdict(list), collections.defaultdict(list)
    for i, (per, c, p) in enumerate(rows):
        kind = (p.get("type") or "").lower()
        who = [x.get("id") if isinstance(x, dict) else x for x in p.get("participants") or []]
        who = [pmap.get(str(x)) for x in who if x]
        if kind == "substitution":
            subs[per].append((int(c), i))
            if len(who) != 2 or team.get(who[0]) is None or team.get(who[0]) != team.get(who[1]):
                return None, "1: a substitution without two known players of a team"
            five = on[team[who[0]]]
            if who[0] in five or who[1] not in five:
                return None, "1: a player comes in who is on, or goes out who is off"
            five.discard(who[1])
            five.add(who[0])
            continue
        shot = bool(p.get("shooting_play"))
        acts = shot or "rebound" in kind or "turnover" in kind or kind == "traveling"
        if acts and who and who[0] in team and who[0] not in on[team[who[0]]]:
            return None, "1: a play by a player who is on the bench"
        if shot and who and not kind.startswith("free throw"):
            (h, a), (x, y) = zip(*((t, frozenset(v)) for t, v in sorted(on.items())))
            taken[(per, who[0], bool(p.get("scoring_play")))].append((int(c), i, (h, x, a, y)))

    want, out = collections.defaultdict(list), [None] * len(shots)
    for n, (per, c, pid, made) in enumerate(shots):
        want[(per, pid, bool(made))].append((c, n))
    for k, mine in want.items():
        got, rest = list(taken.get(k, [])), []
        for c, n in sorted(mine, reverse=True):  # the exact second first
            hit = next((t for t in got if t[0] == c), None)
            if hit:
                got.remove(hit)
                out[n] = (hit, c, k[0])
            else:
                rest.append((c, n))
        for c, n in rest:
            near = [t for t in got if abs(t[0] - c) <= 3]
            if len(near) != 1 or sum(abs(near[0][0] - d) <= 3 for d, _ in rest) != 1:
                return None, "2: an attempt without its own play"
            got.remove(near[0])
            out[n] = (near[0], c, k[0])
    for (sec, at, _), c, per in out:
        lo, hi = sorted((sec, c))
        if any((s == sec and i < at) or (lo != hi and lo <= s <= hi) for s, i in subs[per]):
            return None, "3: a substitution listed before a shot in the same second"
    return [t[2] for t, _, _ in out], ""


# ---------- As stored in a game file ("fives_bdl") ----------

def add(rec: dict, plays: list, lineups: list, pmap: dict, home_bdl) -> str:
    """Puts the fives in a bdl_games.py game file. "" when safe, else why not."""
    ix = {c: i for i, c in enumerate(rec["cols"])}
    got, why = game_fives(plays, lineups, [tuple(s[ix[k]] for k in ("p", "c", "pid", "m")) for s in rec["shots"]], pmap)
    if why:
        return why
    fives, rows = {}, []
    for s, (t1, x, t2, y) in zip(rec["shots"], got):
        if home_bdl not in (t1, t2):
            return "1: the lineups are of another game"
        home, away = (x, y) if t1 == home_bdl else (y, x)
        rows.append([s[ix["e"]], *(fives.setdefault(tuple(sorted(v)), len(fives)) for v in (home, away))])
    rec["fives_bdl"] = {"fives": [list(k) for k in fives], "shots": rows}
    return ""


def carry(old: dict, new: dict) -> None:
    """NBA.com's version of a game replaces the stored one: its attempts keep
    the fives when every one of them is an attempt of the stored game, with
    the same shooter, period and result. Otherwise the game has none."""
    f = old.get("fives_bdl")
    if not f:
        return
    def by_event(g):
        ix = {c: i for i, c in enumerate(g["cols"])}
        return {s[ix["e"]]: (s[ix["pid"]], s[ix["p"]], s[ix["m"]]) for s in g["shots"]}
    a, b = by_event(old), by_event(new)
    # A game still under temporary numbers goes through the list of old to new.
    to = dict(map(tuple, new.get("old_e") or [])) if old.get("src") == "bdl" else {e: e for e in a}
    rows = {to[e]: [to[e], h, v] for e, h, v in f["shots"] if e in to and b.get(to[e]) == a.get(e)}
    if set(rows) == set(b):
        new["fives_bdl"] = {"fives": f["fives"], "shots": sorted(rows.values())}


def choose(g: dict, ramiro: dict | None) -> tuple[dict | None, str]:
    """Which fives the page gets. ramiro: {event: (home five, away five)} when
    his file has the game (None in it where he has no five), else None.
    Returns ({event: (home, away)} from BDL, or None for Ramiro's; a line for the log)."""
    f = g.get("fives_bdl")
    if not f:
        return None, ""
    mine = {e: (f["fives"][h], f["fives"][a]) for e, h, a in f["shots"]}
    if ramiro is None:
        return mine, "Ball Don't Lie's fives, Ramiro's file doesn't have the game yet"
    e_at = g["cols"].index("e")
    differ = none = 0
    for s in g["shots"]:
        his, my = ramiro.get(s[e_at]), mine.get(s[e_at])
        if not his or not his[0] or not his[1] or not my:
            none += 1
        elif any(set(x) != set(y) for x, y in zip(his, my)):
            differ += 1
    if differ or none:
        return None, f"Ramiro's fives for the whole game: {differ} attempt(s) differ from Ball Don't Lie's, {none} can't be compared"
    return mine, "Ball Don't Lie's fives, the same as Ramiro's at every attempt"
