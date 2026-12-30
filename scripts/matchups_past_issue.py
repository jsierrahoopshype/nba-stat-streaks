"""
matchups_past_issue.py - tell the owner when a finished season of the Matchups section changed at
Ball Don't Lie (matchups-past.yml, every Wednesday).

  python scripts/matchups_past_issue.py <folder with the runs' report.json files>

One open issue per season, titled "DOWN: ..." and mentioning him: he reads those, not GitHub's "Run
failed" emails. It says what is different from the numbers on the site. Nothing is applied.

  totals not the ones last reviewed, no open issue  -> open one
  the same, with an open issue                      -> nothing; if they changed again, comment
  exports/matchups-past.json has the issue's totals -> reviewed: comment and close it
  the season is back to the reviewed totals         -> comment and close it

Uses the workflow's GITHUB_TOKEN through the gh CLI. It never sees the Ball Don't Lie key.
"""
import glob
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEWED = os.path.join(BASE, "exports", "matchups-past.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "jsierrahoopshype/nba-stat-streaks")
MARK = re.compile(r"<!-- matchups-past (\S+) RS=(\w+) PO=(\w+) -->")
SHOWN = 10
WORDS = {"games": "games", "poss": "possessions", "pts": "points", "fgm": "shots made", "fga": "shots attempted",
         "fg3m": "threes made", "fg3a": "threes attempted", "ftm": "free throws made", "fta": "free throws attempted",
         "ast": "assists", "tov": "turnovers"}


def gh(*args, payload=None):
    cmd = ["gh", "api", *args] + (["--input", "-"] if payload is not None else [])
    r = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"gh api {args[0]} failed (exit {r.returncode})")
    return json.loads(r.stdout) if r.stdout.strip() else None


def one(words):
    """'games' -> 'game', 'shots made' -> 'shot made'."""
    return re.sub(r"s\b", "", words, count=1)


def title_for(rep):
    return f"DOWN: Matchups, the {rep['season']} numbers changed at Ball Don't Lie"


def what_changed(rep):
    """Plain sentences: how many pairs, the biggest differences, games or players missing."""
    out = []
    for phase, name in (("RS", "regular season"), ("PO", "playoffs")):
        bad = rep["phases"][phase]["different"]
        if not bad:
            continue
        out += [f"**{len(bad):,} pair{'s' * (len(bad) != 1)} in the {name}** no longer match{'es' * (len(bad) == 1)} the site"
                + (f". The {SHOWN} biggest differences:" if len(bad) > SHOWN else ":"), ""]
        for (o, d), new, old in bad[:SHOWN]:
            who = [rep["names"].get(str(i), str(i)) for i in (o, d)]
            diff = [f"{x:g} {one(w) if x == 1 else w} (site: {y:g})" for w, x, y in zip(WORDS.values(), new, old) if x != y]
            out.append(f"- {who[0]} guarded by {who[1]}: {', '.join(diff)}")
        out.append("")
    if rep["games_missing"]:
        out += ["Ball Don't Lie no longer has these games: " + "; ".join(rep["games_missing"]) + ".", ""]
    if rep["unmatched"]:
        out += ["Players it could not match: " + "; ".join(rep["unmatched"][:SHOWN]) + ".", ""]
    return out or ["The totals are different from the ones last reviewed, but they are the same as on the site.", ""]


def body_for(rep):
    L = [f"@{REPO.split('/')[0]} Ball Don't Lie changed its {rep['season']} matchup numbers since you last approved them. "
         "**Nothing changed on the site**: it keeps the old numbers until you decide.", ""]
    L += what_changed(rep)
    L += ["**What to do:** tell Claude to apply the new numbers or to keep the ones on the site. "
          "This issue closes itself once that is done.", "",
          f"<!-- matchups-past {rep['season']} RS={rep['sha256']['RS']} PO={rep['sha256']['PO']} -->"]
    return "\n".join(L) + "\n"


def plan(reports, issues, reviewed):
    """[(action, issue number or None, title, text)] for the open issues and this run's reports."""
    mine, out = {}, []
    for i in issues:
        m = MARK.search(i.get("body") or "")
        if m and "pull_request" not in i and i["user"]["login"] == "github-actions[bot]":
            mine[m[1]] = (i["number"], {"RS": m[2], "PO": m[3]})
    done = {r["season"]: r for r in reports}
    for season, (n, sums) in sorted(mine.items()):
        ok = reviewed.get(season)
        now = done.get(season, {}).get("sha256")
        if sums == ok and now in (None, ok):
            out.append(("close", n, None, f"The change to {season} was reviewed. Closing."))
        elif now == ok and now:
            out.append(("close", n, None, f"Ball Don't Lie's {season} numbers are the reviewed ones again. Closing."))
        elif now and now != sums:
            out.append(("update", n, title_for(done[season]), body_for(done[season])))
    for season, rep in sorted(done.items()):
        if season not in mine and rep["sha256"] != reviewed.get(season):
            out.append(("open", None, title_for(rep), body_for(rep)))
    return out


def main(argv):
    reports = [json.load(open(p, encoding="utf-8")) for p in
               sorted(glob.glob(os.path.join(argv[0], "**", "report.json"), recursive=True))] if argv else []
    with open(REVIEWED, encoding="utf-8") as f:
        reviewed = json.load(f)
    todo = plan(reports, gh(f"repos/{REPO}/issues?state=open&per_page=100") or [], reviewed)
    for action, n, title, text in todo:
        if action == "open":
            n = gh("-X", "POST", f"repos/{REPO}/issues", payload={"title": title, "body": text})["number"]
        elif action == "update":              # the new text goes in a comment too: an edit sends no email
            gh("-X", "PATCH", f"repos/{REPO}/issues/{n}", payload={"title": title, "body": text})
            gh("-X", "POST", f"repos/{REPO}/issues/{n}/comments", payload={"body": "It changed again.\n\n" + MARK.sub("", text)})
        else:
            gh("-X", "POST", f"repos/{REPO}/issues/{n}/comments", payload={"body": text})
            gh("-X", "PATCH", f"repos/{REPO}/issues/{n}", payload={"state": "closed", "state_reason": "completed"})
        print(f"{action}: issue {n}")
    if not todo:
        print(f"{len(reports)} season(s) checked; nothing to open or close.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
