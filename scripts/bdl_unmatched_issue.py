"""
bdl_unmatched_issue.py - keep one GitHub issue listing the Ball Don't Lie players the
nightly build could not give an NBA.com id (they are left out of the pages until
matched). Reads data/bdl-cache/unmatched.json (bdl_season.py).

  players to list, no open issue  -> open one
  players to list, open issue     -> update its body when the list changed
  nobody to list, open issue      -> comment and close it

Uses the workflow's GITHUB_TOKEN through the gh CLI. The body holds names, teams,
game counts and dates only (no stats), and is checked for the BDL key first.
"""
import os
import sys
import json
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "data", "bdl-cache", "unmatched.json")
TITLE = "Stat Streaks: Ball Don't Lie players without an NBA.com id"
REPO = os.environ.get("GITHUB_REPOSITORY", "jsierrahoopshype/nba-stat-streaks")


def gh(*args, payload=None):
    cmd = ["gh", "api", *args]
    if payload is not None:
        cmd += ["--input", "-"]
    r = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"gh api {args[0] if args else ''} failed (exit {r.returncode})")
    return json.loads(r.stdout) if r.stdout.strip() else None


def body_for(rows):
    # the mention is what makes GitHub email him: nobody watches this repo
    L = [f"@{REPO.split('/')[0]} The nightly Stat Streaks build could not match these Ball Don't Lie players to an "
         f"NBA.com player id, so their games are **left out** of the pages until they are matched. "
         f"The build itself carries on.", "",
         "| BDL player | BDL id | Team | Games | First game | Last game | Why |", "|---|---|---|---|---|---|---|"]
    for u in sorted(rows, key=lambda u: (u["team"], u["bdl_name"])):
        L.append(f"| {u['bdl_name']} | {u['bdl_id']} | {u['team']} | {u['games']} | {u['first_game']} | "
                 f"{u['last_game']} | {u['reason']} |")
    L += ["", "Most clear up on their own the next night (the match uses last night's NBA.com box score "
          "list, which can lag). To fix one by hand, add it to `data/bdl/player-map.json`:", "",
          "```json", '"<BDL id>": {"nba_id": <NBA.com personId>, "name": "<name as on NBA.com>", '
          '"bdl_name": "<BDL name>", "how": "manual", "first_seen": null}', "```", "",
          "The next run (or **Run workflow** on *Nightly streak update (Ball Don't Lie)*) adds his games "
          "and closes this issue when nobody is left.", "", "_Updated by the nightly workflow._"]
    return "\n".join(L) + "\n"


def main():
    rows = json.load(open(SRC, encoding="utf-8")) if os.path.exists(SRC) else []
    key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    body = body_for(rows) if rows else ""
    if key and key in body:
        raise SystemExit("key guard: refusing to post")
    issues = gh(f"repos/{REPO}/issues?state=open&per_page=100") or []
    mine = [i for i in issues if i.get("title") == TITLE and "pull_request" not in i]
    if rows:
        if mine:
            if (mine[0].get("body") or "") != body:
                gh("-X", "PATCH", f"repos/{REPO}/issues/{mine[0]['number']}", payload={"body": body})
                print(f"Updated issue #{mine[0]['number']} ({len(rows)} player(s)).")
            else:
                print(f"Issue #{mine[0]['number']} already lists the {len(rows)} player(s).")
        else:
            i = gh("-X", "POST", f"repos/{REPO}/issues", payload={"title": TITLE, "body": body})
            print(f"Opened issue #{i['number']} ({len(rows)} player(s)).")
    elif mine:
        n = mine[0]["number"]
        gh("-X", "POST", f"repos/{REPO}/issues/{n}/comments",
           payload={"body": "Every Ball Don't Lie player now has an NBA.com id. Closing."})
        gh("-X", "PATCH", f"repos/{REPO}/issues/{n}", payload={"state": "closed"})
        print(f"Closed issue #{n}: everyone matched.")
    else:
        print("Every Ball Don't Lie player has an NBA.com id.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
