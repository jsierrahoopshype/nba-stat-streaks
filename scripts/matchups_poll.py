"""TEST ONLY (step 1): every 10 minutes, note each recent game's status and matchup row count."""
import datetime, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bdl_season as S, bdl_matchups as M
api = M.Client(os.environ["BALLDONTLIE_API_KEY"].strip())
end = time.monotonic() + 60 * float(sys.argv[1]); last = {}
while True:
    now = datetime.datetime.now(datetime.timezone.utc)
    days = [(now.date() - datetime.timedelta(days=i)).isoformat() for i in range(3)]
    games = {str(g["id"]): S.slim_game(g) for g in api.pages("v1/games", {"dates[]": days})}
    final = [k for k, g in games.items() if str(g["status"]).lower() == "final"]
    rows = M.pull_matchups(api, final) if final else {}
    for k, g in sorted(games.items(), key=lambda x: (x[1]["date"], x[0])):
        rr = rows.get(k, [])
        s = ("FINAL" if k in final else "open", len(rr), sum(r[3] for r in rr), (g["home_score"] or 0) + (g["vis_score"] or 0) if k in final else 0)
        if last.get(k) != s:
            print("POLL %s %s %s@%s %s rows=%d pts=%d score=%d start=%s" % (now.strftime("%m-%dT%H:%M"), g["date"], g["vis"], g["home"], s[0], s[1], s[2], s[3], g["status"] if s[0] == "open" else "-"), flush=True)
            last[k] = s
    if time.monotonic() > end: break
    time.sleep(600)
