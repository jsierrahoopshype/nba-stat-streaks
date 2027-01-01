/* Player pages on a phone: inside a mark that was opened, one line per run with its
   teams under it. Every row is in the page's HTML.
   Desktop keeps its tables. Which marks are open, the Streaks/Droughts tab and
   the scroll are kept in the history entry, so Back returns to the same place. */
(function () {
  "use strict";
  if (!window.matchMedia || !window.matchMedia("(max-width:720px)").matches) return;

  var css = document.createElement("style");
  css.textContent = "@media(max-width:720px){" +
    ".tcap.tk{margin:.35rem 0 0;padding:0;font-size:15px;font-weight:700;color:var(--text);letter-spacing:0;text-transform:none}" +
    ".tk button{display:flex;align-items:center;justify-content:space-between;gap:.8rem;width:100%;min-height:44px;padding:0;" +
      "font:inherit;color:inherit;background:none;border:0;border-top:1px solid var(--border);cursor:pointer;text-align:left}" +
    ".tk button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}" +
    ".tk .more{font-weight:500;font-size:14px;color:var(--accent);white-space:nowrap}" +
    ".tk .more::after{content:'';display:inline-block;width:.45em;height:.45em;margin:0 .15em .2em .5em;" +
      "border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg)}" +
    ".tk [aria-expanded=true] .more::after{transform:rotate(225deg);margin-bottom:-.05em}" +
    // one line per run: place, length, dates, all-time rank
    ".table-card table.board tbody tr{display:grid;grid-template-columns:1.6rem auto 1fr auto;gap:0 .5rem;align-items:center;" +
      "background:none;border:0;border-radius:0;padding:.1rem 0;margin:0;min-height:28px}" +
    ".table-card table.board tbody tr:hover{background:none}" +
    ".table-card table.board tbody td{position:static;display:block;padding:0;min-height:0;text-align:left;font-size:14px;" +
      "line-height:1.45;font-family:'DM Sans',sans-serif;font-variant-numeric:tabular-nums}" +
    ".table-card table.board tbody td::before{content:none}" +
    ".table-card table.board tbody td.col-rank{position:static;font-size:14px}" +
    ".table-card table.board tbody td.col-streak{font-size:15px;min-width:2.6rem}" +
    ".table-card table.board tbody td.col-streak span{font-size:14px!important}" +
    ".table-card table.board tbody td.col-date{text-align:right}" +
    ".table-card table.board tbody td:last-child{min-width:2.6rem;text-align:right}" +
    ".table-card table.board tbody td.col-team{display:none;grid-column:2/-1;grid-row:2;min-height:28px}" +
    ".table-card table.board tbody td.col-team a{display:inline-block;padding:3px 0}" +
    ".table-card.open table.board tbody td.col-team{display:block}" +
    ".table-card.open table.board tbody tr{padding:.2rem 0;border-top:1px solid var(--border)}" +
    ".table-card:not(.open).short tbody tr:nth-child(n+4){display:none!important}" +
    // career feats: the feat, how many, the years
    ".table-card.feats table.board tbody tr{grid-template-columns:1fr auto auto;border-top:1px solid var(--border);min-height:34px}" +
    ".table-card.feats table.board tbody td.col-player{padding:0;font-size:15px}" +
    ".famh{margin:.8rem 0 .1rem!important;font-size:16px!important}" +
    "h2 .note,.subtitle,.tl-label,.tmlink,.backtop,.sim-hl,.anum-axis,.anum-rl,.anum-rg,.anum-note,.nav a,.foot{font-size:14px!important}" +
    ".psearch{font-size:16px!important;min-height:44px}" +
    "}";
  document.head.appendChild(css);

  // Every mark is a line that opens (details.sub): its table shows all its runs with their teams.
  var cards = [].slice.call(document.querySelectorAll("details.sub,details.scope"));
  [].forEach.call(document.querySelectorAll(".table-card"), function (card) { card.classList.add(card.closest("details.sub") ? "open" : "feats"); });

  var seg = document.getElementById("player-seg");
  var place = history.state && history.state.streaks;
  if (place) {
    var tab = seg && seg.querySelector('[data-view="' + (place.view === "droughts" ? "droughts" : "streaks") + '"]');
    if (tab) tab.click();
    cards.forEach(function (c, i) { c.open = place.open.indexOf(i) !== -1; });
    requestAnimationFrame(function () { window.scrollTo(0, place.y); });
  }
  window.addEventListener("pagehide", function () {
    var on = seg && seg.querySelector(".tab.active");
    var open = [];
    cards.forEach(function (c, i) { if (c.open) open.push(i); });
    history.replaceState({ streaks: { view: on ? on.dataset.view : "streaks", open: open, y: Math.round(window.scrollY) } },
      "", location.href);
  });
})();
