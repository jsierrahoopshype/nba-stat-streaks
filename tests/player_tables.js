// A player page's tables in a real browser: on a phone 3 runs per table, one tap
// for the rest and the teams, Back to the same place; on desktop every row.
//
//   node tests/player_tables.js      (needs Playwright)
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
  const slug = "players/lebron-james-2544.html";
  const url = `http://localhost:${server.address().port}/${slug}`;
  const inFile = (fs.readFileSync(path.join(ROOT, slug), "utf8").match(/<td class="col-streak"/g) || []).length;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await page.route(/^https:/, (r) => r.abort());
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const state = () => page.evaluate(() => {
    const rows = [...document.querySelectorAll("table.board tbody tr")];
    const cards = [...document.querySelectorAll("#view-streaks .table-card.short")];
    return { rows: rows.length, most: Math.max(...cards.filter((c) => !c.classList.contains("open"))
      .map((c) => [...c.querySelectorAll("tbody tr")].filter((r) => r.offsetParent).length)),
      open: document.querySelectorAll(".table-card.open").length, y: Math.round(scrollY),
      view: document.querySelector("#player-seg .active").dataset.view, wide: document.documentElement.scrollWidth };
  });
  await page.goto(url);
  let now = await state();
  ok("every run is in the page", now.rows === inFile && inFile > 500, [now, inFile]);
  ok("3 runs show in each table", now.most === 3, now);
  ok("no sideways scrolling", now.wide === 390, now);
  await page.click('#player-seg [data-view="droughts"]');
  const btn = page.locator("#view-droughts .tk button").nth(6);
  await btn.click();
  const card = page.locator("#view-droughts .table-card").nth(6);
  ok("one tap opens the rest, with the teams", await card.locator("tr").last().isVisible() && await card.locator("td.col-team").first().isVisible());
  await card.locator("td.col-team a").first().scrollIntoViewIfNeeded();
  const before = await state();
  await card.locator("td.col-team a").first().click();
  await page.waitForURL(/teams\//);
  await page.goBack();
  await page.waitForTimeout(500);
  const after = await state();
  ok("Back: same tab, same table open, same place", after.view === "droughts" && after.open === 1 && Math.abs(after.y - before.y) < 5, [before, after]);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("about:blank");
  await page.goto(url);
  ok("desktop shows every row, as before", await page.evaluate(() => !document.querySelector(".tk") &&
    [...document.querySelectorAll("#view-streaks tbody tr")].every((r) => r.offsetParent)));
  ok("no script errors", errors.length === 0, errors);
  await browser.close();
  server.close();
  process.exit(failed ? 1 : 0);
})();
