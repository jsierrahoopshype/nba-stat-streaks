"""The built pages in a real browser, start to finish. Needs a build in place and Playwright:
  python tests/e2e_streaks.py
Flows: Today > a run > follow > next slate (simulated) > result; a pick, its lock and its
result; 30-point games > Harden's 32 > game log > compare > the same address in a new
session; filters, Back, raw HTML without scripts, phone widths, and no saving allowed."""
import datetime
import http.server
import json
import os
import re
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []


def ok(name, good, info=""):
    print(("ok    " if good else "FAIL  ") + name + ("" if good else f"  {info}"))
    if not good:
        bad.append(name)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/"
    picks = json.load(open(os.path.join(ROOT, "data", "picks.json"), encoding="utf-8"))
    feed = json.load(open(os.path.join(ROOT, "data", "follow.json"), encoding="utf-8"))
    tips = re.findall(r'data-lock="([^"]+)"', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read())
    with sync_playwright() as p:
        exe = next((x for x in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(x)), None)
        b = p.chromium.launch(executable_path=exe)

        def ctx(**k):
            c = b.new_context(viewport={"width": 390, "height": 844}, **k)
            c.route(lambda u: not u.startswith(base), lambda r: r.abort())
            return c
        c = ctx()
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        before = ((datetime.datetime.fromisoformat(min(tips).replace("Z", "+00:00")) - datetime.timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ") if tips
                  else "2027-01-01T15:00:00Z")
        pg.clock.set_fixed_time(before)

        # ---- Today, follow, next slate
        pg.goto(base + "index.html")
        ok("Today has one H1 and a lead story", pg.locator("h1").count() == 1 and pg.locator(".lead h2").count() == 1)
        ok("All-time records is on the first screen", pg.locator(".stamp a").first.bounding_box()["y"] < 400)
        run = next(r for r in feed["runs"] if not r.get("ended") and r.get("next"))
        pg.goto(base + run["url"])
        btn = pg.locator("button[data-follow^='run:']")
        btn.click()
        ok("one tap follows a run", btn.get_attribute("aria-pressed") == "true" and btn.inner_text() == "Following")
        pg.goto(base + "following.html")
        pg.wait_for_selector("#mine ol")
        ok("Following lists it", run["name"] in pg.locator("#mine").inner_text())
        pg.goto(base + "index.html")
        pg.wait_for_selector("#since:not([hidden])")
        ok("first visit says what will show here", "next time" in pg.locator("#since").inner_text())
        nxt = json.loads(json.dumps(feed))
        nxt["through"] = "2099-01-01"
        for r in nxt["runs"]:
            if r["id"] == run["id"]:
                r.update(ended="2099-01-01", when="Jan. 1", by="4 points vs. Testers")
        c.route("**/data/follow.json", lambda r: r.fulfill(json=nxt))
        pg.goto(base + "index.html")
        pg.wait_for_selector("#since li")
        t = pg.locator("#since").inner_text()
        ok("after the next slate it says the run ended, and how", run["name"] in t and "4 points vs. Testers" in t, t)
        pg.reload()
        pg.wait_for_selector("#since li")
        ok("a second look the same day shows the same", run["name"] in pg.locator("#since").inner_text())
        c.unroute("**/data/follow.json")

        # ---- picks
        if pg.locator(".pick").count():
            pg.goto(base + "index.html")
            card = pg.locator(".pick").first
            pid = card.get_attribute("data-id")
            card.locator("button[data-v=c]").click()
            card.locator("button[data-v=e]").click()
            ok("a pick can change before the tip", card.locator("button[data-v=e]").get_attribute("aria-pressed") == "true" and card.locator("button[data-v=c]").get_attribute("aria-pressed") == "false")
            pg.clock.set_fixed_time("2098-01-01T00:00:00Z")
            pg.reload()
            card = pg.locator(".pick").first
            ok("it locks at the tip", card.locator("button").first.is_disabled() and "Locked" in card.locator(".say").inner_text())
            for res, word in (("e", "Right"), ("c", "Wrong"), ("v", "No result")):
                d = json.loads(json.dumps(picks))
                for q in d["picks"]:
                    if q["id"] == pid:
                        q.update(r=res, a="He had 9 points.")
                c.route("**/data/picks.json", (lambda body: lambda r: r.fulfill(json=body))(d))
                pg.goto(base + "index.html")
                pg.wait_for_selector("#past:not([hidden])")
                t = pg.locator("#past").inner_text()
                ok(f"settled as {res}: {word}" + (", left out of the record" if res == "v" else ", counted once"), word in t and (("1 of 1" in t) if res == "e" else ("0 of 1" in t) if res == "c" else "Your record" not in t), t)
                c.unroute("**/data/picks.json")
        pg.clock.set_fixed_time(before)

        # ---- 30-point games > Harden's 32 > compare > new session
        pg.goto(base + "30-point-games.html")
        ok("title and H1 match the question", "Most consecutive 30-point games in NBA history" in pg.title() and "30-point games" in pg.locator("h1").inner_text())
        pg.locator("#board tr", has_text="James Harden").first.locator("a.box").click()
        ok("Harden's row opens that exact run", "/runs/james-harden-201935-30-point-games-21800416.html" in pg.url and "30 points in 32 straight regular-season games" in pg.locator("h1").inner_text(), pg.url)
        ok("the log has the 32 games, the one before and the one after", pg.locator("#log tbody tr").count() == 34)
        ok("every game links to its box score", pg.locator("#log a.box[href^='../games/00218']").count() == 34)
        pg.locator("a", has_text="Compare with Wilt Chamberlain").first.click()
        pg.wait_for_selector("#cmp-out .tape")
        t, url = pg.locator("#cmp-out").inner_text(), pg.url
        pg.wait_for_selector(".more-runs li")
        ok("compare leads on: other runs, both players", pg.locator(".more-runs .go3 a").count() >= 6 and pg.locator("#cmp-more a[href*='/player/']").count() == 2 and pg.locator("#cmp-more a[href*='runs/']").count() == 2)
        ok("compare: 32 and 65, first-32 averages and full averages apart", all(x in t for x in ("first 32 games of each", "whole run", "32", "65")), t[:300])
        c2 = ctx()
        q = c2.new_page()
        q.goto(url)
        q.wait_for_selector("#cmp-out .tape")
        ok("the shared address gives the same comparison in a new session", q.locator("#cmp-out .tape").inner_text() == pg.locator("#cmp-out .tape").inner_text())
        pg.go_back()
        ok("Back returns to the run", "/runs/james-harden" in pg.url)

        # ---- record page state
        pg.goto(base + "30-point-games.html")
        pg.locator("[data-scope-link=playoffs]").click()
        pg.wait_for_function("document.querySelector('#board tbody td.num').textContent==='1' && location.search==='?scope=playoffs'")
        pg.wait_for_function("document.querySelector('#board-say').textContent===''")
        po = pg.locator("#board tbody").inner_text()
        pg.locator("#b-one").click()
        pg.wait_for_function("location.search.includes('one=1')")
        names = [x.split("\n")[0] for x in pg.locator("#board tbody td.p").all_inner_texts()]
        ok("one per player lists nobody twice", len(names) == len(set(names)) > 5)
        pg.go_back()
        ok("Back undoes one step", pg.locator("#board tbody").inner_text() == po)
        pg.goto(base + "30-point-games.html?scope=%3Cscript%3E&all=9")
        ok("a made-up filter falls back to the page itself", pg.locator("#board tbody tr").count() == 25)

        # ---- finder: the form, the address and the answer
        seen = []
        answer = {"through": "Dec. 31, 2026", "total": 2, "rows": [{"rank": 1, "name": "A <b>Tester</b>", "page": "", "face": "", "n": 9, "from": "Nov. 1, 1961", "to": "Dec. 1, 1961", "first": "0026100001", "last": "0026100009", "open": False, "cut": True,
                                                                     "teams": [["Philadelphia Warriors", "golden-state-warriors", "historical/web/philadelphia-warriors.webp"]]}]}
        c.route("**/api/streak-finder*", lambda r: (seen.append(r.request.url), r.fulfill(json=answer)))
        pg.goto(base + "finder.html")
        pg.wait_for_selector("#found table")
        ok("the finder opens with an answer", "pts.ge.30" in seen[-1], seen)
        pg.locator("[name=ge_pts]").fill("25")
        pg.locator("[name=ge_ast]").fill("10")
        ok("on a phone the filters start open, on the left, and do not fill the screen", pg.locator("#finder.open").count() == 1 and pg.locator("#finder").bounding_box()["x"] <= 0 and pg.locator("#finder").bounding_box()["width"] < pg.viewport_size["width"] * 0.9)
        pg.locator("[name=where]").select_option("home")
        pg.locator("#finder button[type=submit]").click()
        pg.wait_for_selector("#found table")
        ok("the finder asks for what the form says", "c=pts.ge.25%2Cast.ge.10" in seen[-1] and "where=home" in seen[-1] and "c=pts.ge.25" in pg.url, seen)
        pg.wait_for_function("document.querySelector('#f-head').textContent.includes('at home')")
        t = pg.locator(".ans").inner_text()
        ok("the answer is in words, marked “at least”, names as text", "at least 25 points and at least 10 assists at home" in t and "at least 9" in t and "<b>Tester" in t, t)
        ok("the share links carry the question", "finder.html%3Fc%3Dpts" in pg.locator(".sh a.x").first.get_attribute("href"))
        pg.wait_for_timeout(300)
        ok("Show results hides the panel and the button counts the filters", not pg.locator("#finder").is_visible() and pg.locator("#f-open").inner_text() == "Filters (3)", pg.locator("#f-open").inner_text())
        pg.locator("#f-open").click()
        ok("the Filters button brings it back, with the focus inside", pg.locator("#f-clear").is_visible() and pg.evaluate("document.activeElement.id") == "f-close")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        ok("Escape hides it and the focus returns", not pg.locator("#f-clear").is_visible() and pg.evaluate("document.activeElement.id") == "f-open")
        # the fault of Jan. 1, 2027: a mark left over from the last question hid Chamberlain's 50-point games, and "null" was printed
        pg.locator(".force button", has_text="10+ assists").click()
        pg.wait_for_function("!document.querySelector('#f-head').textContent.includes('assists')")
        ok("one tap takes a mark away", "ast" not in seen[-1] and pg.locator("[name=ge_ast]").input_value() == "", seen[-1])
        c.route("**/api/streak-finder*", lambda r: r.fulfill(json={"through": "Dec. 31, 2026", "total": 0, "rows": []}))
        pg.goto(base + "finder.html?c=pts.ge.50,ast.ge.10")
        pg.wait_for_function("document.querySelector('#f-head').textContent.includes('Nobody')")
        ok("an empty answer shows the marks in force and no “null”", "null" not in pg.locator("main").inner_text() and pg.locator(".force button").count() == 2, pg.locator(".ans").inner_text())
        pg.wait_for_timeout(300)
        ok("a link with a question shows the answer, not the panel", not pg.locator("#finder").is_visible())
        pg.locator("#f-open").click()
        pg.locator("#f-clear").click()
        ok("Clear all empties every box", pg.evaluate("[...document.querySelectorAll('#finder input')].every(i=>i.value==='')"))
        pg.goto(base + "finder.html?c=pts.ge.50,ast.ge.10")
        c.route("**/api/streak-finder*", lambda r: r.fulfill(status=503, json={"error": "The finder is being updated. Try again in a minute."}))
        pg.reload()
        pg.wait_for_function("document.querySelector('#found').textContent.includes('being updated')")
        ok("a failure says so", True)

        # ---- share buttons on every kind of page
        no = []
        for x in ("index.html", "records.html", "30-point-games.html", "active-streaks.html", "droughts.html", "on-a-run.html", "feats.html", "teams.html", "following.html", "finder.html", "how-it-works.html", "teams/boston-celtics.html", "players/james-harden-201935.html", run["url"]):
            pg.goto(base + x)
            b0 = pg.locator(".sh .soc").first
            if pg.locator(".sh").first.locator(".soc").count() != 7 or b0.bounding_box()["y"] > 844 and x != "index.html":
                no.append(x)
        ok("every page has the share buttons, on the first phone screen", not no, no)
        ok("no second trail under the section row", pg.evaluate("1") and not [x for x in ("droughts.html", "30-point-games.html", "teams.html") if '<p class="bc">' in open(os.path.join(ROOT, x), encoding="utf-8").read()])

        # ---- active filters
        pg.goto(base + "active-streaks.html?mark=dd")
        vis = pg.locator("tr[data-run]:visible")
        ok("active streaks opens on the stat in the address", vis.count() > 0 and all(vis.nth(i).get_attribute("data-mark") == "dd" for i in range(vis.count())))
        pg.locator("#af-reset").click()
        ok("reset clears it: one closed line per stat", "mark" not in pg.url and pg.locator("details.grp:visible").count() > 8 and pg.locator("details.grp[open]").count() == 0)
        pg.locator("details.grp:visible summary").first.click()
        ok("a tap opens every run of a stat", pg.locator("tr[data-run]:visible").count() > 5)
        pg.goto(base + "active-streaks.html#regular-dd")
        ok("a link to one stat opens it", pg.locator("#regular-dd[open]").count() == 1)

        # ---- on a run: three cards, then rows that open
        pg.goto(base + "on-a-run.html")
        row = pg.locator("details.orow").first
        ok("three full cards, the rest closed", pg.locator("article.ocard").count() == 3 and pg.locator("details.orow").count() > 5 and pg.locator("details.orow[open]").count() == 0)
        row.locator("summary").click()
        row.locator(".bars").click()
        ok("a row opens into the card and its bars answer", row.locator(".onote").is_visible() and row.locator(".gdet:visible").count() == 1 and row.locator("a[href^='players/']").count() >= 1)

        # ---- search
        pg.goto(base + "index.html")
        pg.locator("#q").fill("doncic")
        pg.wait_for_selector("#hits a")
        ok("search finds a player", "Doncic" in pg.locator("#hits").inner_text())
        pg.locator("#q").fill("celtics")
        pg.wait_for_function("document.querySelector('#hits').textContent.includes('Celtics')")
        ok("search finds a team", True)
        ok("no script errors", not errs, errs)

        # ---- storage refused
        c3 = ctx()
        c3.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('no')}})")
        q = c3.new_page()
        e3 = []
        q.on("pageerror", lambda e: e3.append(str(e)))
        q.goto(base + run["url"])
        q.locator("button[data-follow^='run:']").click()
        ok("without storage the page says so and keeps working", q.locator("button[data-follow^='run:']").inner_text() == "Not saved" and not e3, e3)

        # ---- raw HTML
        c4 = ctx(java_script_enabled=False)
        q = c4.new_page()
        for path, want in (("index.html", "Games through"), ("30-point-games.html", "65 straight regular-season games"), ("records.html", "LeBron James"), ("droughts.html", "under 10 points"),
                           ("runs/james-harden-201935-30-point-games-21800416.html", "Feb. 25, 2019"), ("feats.html", "The last one")):
            q.goto(base + path)
            ok(f"{path} answers without scripts", want in q.locator("main").inner_text())

        # ---- widths, tap size, names
        pages = ["index.html", "30-point-games.html", "records.html", "finder.html", "active-streaks.html", "droughts.html", "on-a-run.html", "feats.html", "teams.html", "following.html", "compare.html", "how-it-works.html", "editors.html",
                 "teams/boston-celtics.html", "players/james-harden-201935.html", "runs/james-harden-201935-30-point-games-21800416.html"]
        q = ctx().new_page()
        for w in (360, 390, 768, 1440):
            q.set_viewport_size({"width": w, "height": 844})
            wide = []
            for x in pages:
                q.goto(base + x)
                if x == "compare.html":
                    q.wait_for_selector("#cmp-out .tape")
                if q.evaluate("document.documentElement.scrollWidth") > w:
                    wide.append(x)
            ok(f"nothing wider than the screen at {w}", not wide, wide)
        q.set_viewport_size({"width": 390, "height": 844})
        for x in pages[:6]:
            q.goto(base + x)
            small = q.evaluate("[...document.querySelectorAll('main button,main select,main input,main summary,.wrap button')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<32).map(e=>e.textContent.slice(0,30))")
            tiny = q.evaluate("[...document.querySelectorAll('main *')].filter(e=>e.offsetParent&&e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())&&parseFloat(getComputedStyle(e).fontSize)<12.9).length")
            unnamed = q.evaluate("[...document.querySelectorAll('button,a[href],select,input')].filter(e=>!(e.textContent.trim()||e.getAttribute('aria-label')||e.labels&&e.labels.length)).length")
            ok(f"{x}: controls big enough, text readable, all named", not small and not tiny and not unnamed, (small[:4], tiny, unnamed))
        b.close()
    srv.shutdown()
    print(f"{len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
