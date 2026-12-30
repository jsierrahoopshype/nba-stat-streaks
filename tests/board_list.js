// The leaderboards (streaks, droughts, feats) in a real browser: two lines per row
// and two menus on a phone, every row and link there; Back to the same board and
// place; on desktop the table and its buttons.
//
//   node tests/board_list.js      (needs Playwright)
const http = require("http");
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const ROOT = path.join(__dirname, "..");
let failed = 0;
function ok(name, pass, detail) {
  console.log((pass ? "ok    " : "FAIL  ") + name + (pass ? "" : "  " + JSON.stringify(detail)));
  if (!pass) failed++;
}
(async () => {
  const server = http.createServer((req, res) => {
    const file = path.join(ROOT, decodeURIComponent(req.url.split("?")[0]));
    if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { "Content-Type": file.endsWith(".js") ? "text/javascript" : "text/html" });
    res.end(fs.readFileSync(file));
  });
  await new Promise((r) => server.listen(0, r));
  const base = `http://localhost:${server.address().port}/`;
  const browser = await chromium.launch();
  const look = (page) => page.evaluate(() => {
    const seen = (e) => !!e && e.getClientRects().length > 0;
    const rows = [...document.querySelectorAll("table.board tbody tr")];
    return { rows: rows.length, seen: rows.filter(seen).length, screens: document.documentElement.scrollHeight / innerHeight,
      wide: document.documentElement.scrollWidth, first: Math.round(rows[0].getBoundingClientRect().top), label: document.getElementById("active-label").textContent,
      menus: [...document.querySelectorAll(".bl-pick select")].filter(seen).map((s) => s.options[s.selectedIndex].textContent),
      buttons: [...document.querySelectorAll(".chip,.tab")].filter(seen).length, all: document.querySelectorAll(".chip,.tab").length,
      options: document.querySelectorAll(".bl-pick option").length, y: Math.round(scrollY),
      small: [...document.querySelectorAll(".wrap *")].filter((e) => seen(e) && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim())
        && parseFloat(getComputedStyle(e).fontSize) < 13.95).length };
  });
  for (const file of ["index.html", "droughts.html", "feats.html"]) {
    for (const width of [390, 360, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width < 800 ? 844 : 900 } });
      await page.route(/^https:/, (r) => r.abort());
      await page.route(/flagcdn/, (r) => r.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="28"/>' }));
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(base + file);
      const s = await look(page), at = file + " " + width + ": ";
      ok(at + "every row shows, nothing sideways, no script errors", s.rows === 100 && s.seen === 100 && s.wide === width && !errors.length, [s, errors]);
      if (width > 720) { ok(at + "the buttons, no menus", s.buttons === s.all && !s.menus.length, s); await page.close(); continue; }
      ok(at + "12 screens or less, the list starts on the first one", s.screens <= 12 && s.first < 420, s);
      ok(at + "one menu entry per button", !s.buttons && s.options === s.all, s);
      ok(at + "no text under 14px", !s.small, s);
      const pick = await page.evaluate(() => { const o = document.querySelectorAll(".bl-pick select")[0].options; return o[o.length - 1].textContent; });
      await page.locator(".bl-pick select").first().selectOption({ label: pick });
      const now = await look(page);
      ok(at + "a menu changes the board", now.menus[0] === pick && now.label !== s.label, [now, pick]);
      const link = page.locator("table.board tbody .col-player a").nth(Math.min(40, now.rows - 1));
      await link.scrollIntoViewIfNeeded();
      const before = await look(page), box = await link.evaluate((a) => { const b = a.closest("tr").getBoundingClientRect(); return { h: b.height, x: b.right - 40, y: b.top + 20 }; });
      ok(at + "the row is a tap of 44px or more", box.h >= 44, box);
      await page.mouse.click(box.x, box.y);
      await page.waitForURL(/players\//);
      await page.goBack();
      await page.waitForTimeout(300);
      const back = await look(page);
      ok(at + "Back returns to the same board and place", back.menus.join() === before.menus.join() && Math.abs(back.y - before.y) < 60, [before, back]);
      await page.close();
    }
  }
  await browser.close();
  server.close();
  console.log(failed ? failed + " failed" : "all passed");
  process.exit(failed ? 1 : 0);
})();
