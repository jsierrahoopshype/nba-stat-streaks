"""Who is out: nobody belongs on a "right now" list while he is not playing.

A player is out when he has missed his team's last MISSED games in a row, or when the injury list has
him out for weeks, months or the season since his last game. He is back the day he plays again. His
streaks stay alive meanwhile (Active streaks, his own page): a run waits for an injured player.
Used by build_on_a_run.py and build_daily.py."""
import re

MISSED = 3
LONG = re.compile(r"week|month|season|year", re.I)


def missed(df, season, day="day"):
    """{player: (games his team has played since his last one this season, that day)}."""
    s = df[df["season"] == season]
    games = {t: sorted(g.drop_duplicates("gameId")[day]) for t, g in s.groupby("franchise")}
    last = s.sort_values([day, "gameId"], kind="stable").drop_duplicates("personId", keep="last")
    return {int(p): (sum(1 for d in games[t] if d > at), str(at)[:10]) for p, t, at in zip(last["personId"], last["franchise"], last[day])}


def is_out(gone, row):
    """gone: his entry from missed(), or None (no game this season). row: [status, injury, date, how long] or None."""
    if gone is None or gone[0] >= MISSED:
        return True
    return bool(row and row[0] == "Out" and row[2] >= gone[1] and len(row) > 3 and LONG.search(row[3]))
