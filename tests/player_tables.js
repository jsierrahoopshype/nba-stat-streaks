// A player page's tables in a real browser: one line per mark, one tap for its runs
// with the teams, Back to the same place; the same on desktop.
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
    res.writeHead(200, { "Content-Type": file.endsWith(".js") ? "text/javascript" : file.endsWith(".css") ? "text/css" : "text/html" });
    res.end(fs.readFileSync(file));
  });
  await new Promise((r) => server.listen(0, r));
  const slug = "players/lebron-james-2544.html";
  const url = `http://localhost:${server.address().port}/${slug}`;
  const inFile = (fs.readFileSync(path.join(ROOT, slug), "utf8").match(/<td class="d[ "]/g) || []).length;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await page.route(/^https:/, (r) => /flagcdn|nba-headshots/.test(r.request().url()) ? r.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"/>' }) : r.abort());
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const state = () => page.evaluate(() => {
    const rows = [...document.querySelectorAll("table.runs tbody tr")];
    return { rows: rows.length, shown: [...document.querySelectorAll("#view-streaks details.sub tbody tr")].filter((r) => r.checkVisibility()).length,
      open: document.querySelectorAll("#view-droughts details.sub[open]").length, y: Math.round(scrollY),
      view: document.querySelector("#player-seg .active").dataset.view, wide: document.documentElement.scrollWidth };
  });
  await page.goto(url);
  let now = await state();
  ok("every run is in the page", now.rows === inFile && inFile > 500, [now, inFile]);
  ok("every mark starts as one line", now.shown === 0, now);
  ok("no sideways scrolling", now.wide === 390, now);
  await page.click('#player-seg [data-view="droughts"]');
  const btn = page.locator("#view-droughts details.sub summary").nth(6);
  await btn.click();
  const card = page.locator("#view-droughts table.runs").nth(6);
  ok("one tap opens the rest, with the teams", await card.locator("tr").last().isVisible() && await card.locator("td.d .only").first().isVisible());
  await card.locator("td.d .only a").first().scrollIntoViewIfNeeded();
  const before = await state();
  await card.locator("td.d .only a").first().click();
  await page.waitForURL(/teams\//);
  await page.goBack();
  await page.waitForTimeout(500);
  const after = await state();
  ok("Back: same tab, same table open, same place", after.view === "droughts" && after.open === 1 && Math.abs(after.y - before.y) < 5, [before, after]);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("about:blank");
  await page.goto(url);
  await page.locator("#view-streaks details.sub summary").first().click();
  ok("desktop: a mark opens the same way", await page.evaluate(() => [...document.querySelector("#view-streaks details.sub").querySelectorAll("tbody tr")].every((r) => r.offsetParent)));
  // Jan. 1, 2027: the front page's ".board" grid put these tables' header beside their rows
  const laid = async (u) => { await page.goto(`http://localhost:${server.address().port}/${u}`); await page.locator("details.sub summary").first().click();
    return page.evaluate(() => { const t = document.querySelector("details.sub[open] table"), h = t.tHead.getBoundingClientRect(), b = t.tBodies[0].getBoundingClientRect(), r = [...t.tBodies[0].rows].map((x) => x.getBoundingClientRect().height);
      return { under: b.top >= h.bottom - 1, full: Math.abs(b.width - t.getBoundingClientRect().width) < 3, tall: Math.max(...r), wide: t.scrollWidth <= t.parentElement.clientWidth }; }); };
  for (const u of [slug, "players/cooper-flagg-1642843.html", "teams/dallas-mavericks.html", "teams/oklahoma-city-thunder.html"]) { const d = await laid(u); ok(`desktop: ${u}: header over the rows, full width, short rows`, d.under && d.full && d.wide && d.tall < 90, d); }
  ok("no script errors", errors.length === 0, errors);
  await browser.close();
  server.close();
  process.exit(failed ? 1 : 0);
})();
