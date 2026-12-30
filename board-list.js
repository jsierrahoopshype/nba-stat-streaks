/* The leaderboards (streaks, droughts, feats) on a phone: every row of the table
   in two lines (place, player and number, then dates and teams), and the board and
   season buttons as two menus on one line. All rows, buttons and
   links stay; only the layout changes. Desktop keeps its table. The board picked
   is kept in the history entry, so Back returns to the same board and place. */
(function () {
  "use strict";
  var ROW = "table.board tbody tr", TD = "table.board tbody td";
  var css = document.createElement("style");
  css.textContent = "@media(max-width:720px){" +
    ".table-card{border-top:1px solid var(--border)}" +
    ROW + "{padding:7px 0 7px 2.3rem;margin:0;background:none;border:0;border-bottom:1px solid var(--border);border-radius:0;" +
      "min-height:58px;font-size:14px;line-height:24px}" +
    ROW + ":hover{background:none}" +
    TD + "{display:inline;vertical-align:baseline;padding:0;font-size:14px;line-height:24px;min-height:0;font-family:'DM Sans',sans-serif;font-weight:400}" +
    TD + "::before{content:none}" +
    TD + ".col-rank{position:absolute;left:0;right:auto;top:7px;font-size:14px;font-variant-numeric:tabular-nums}" +
    TD + ".col-player{display:block;padding:0 4.4rem 0 0;font-size:16px}" +
    // the whole row opens the player; the team links sit above it
    TD + ".col-player,.table-card .col-streak{position:static}" +
    TD + ".col-player .plink::after{content:'';position:absolute;inset:0}" +
    TD + ".col-player .plink:focus-visible{outline:2px solid var(--accent);outline-offset:2px}" +
    TD + ".col-streak{position:absolute;right:0;top:7px;font-size:17px;pointer-events:none}" +
    TD + ".col-date+.col-date::before{content:' \\2013  ';position:static}" +
    TD + ".col-team{font-size:14px}" +
    TD + ".col-team::before{content:' \\00b7  ';position:static;font:inherit;color:var(--muted)}" +
    TD + ".col-team a{position:relative;z-index:1;display:inline-block;font-weight:500;color:var(--accent)}" +
    // the board and season buttons become two menus on one line, so the list starts on the first screen
    ".fams,.controls{display:none}" +
    ".bl-pick{display:flex;gap:8px;margin:8px 0 4px}" +
    ".bl-pick select{flex:1 1 0;min-width:0;min-height:44px;padding:0 .5rem;font:600 16px 'DM Sans',sans-serif;color:var(--text);" +
      "background:var(--surface);border:1px solid var(--border);border-radius:8px}" +
    ".bl-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}" +
    ".wrap .psearch-wrap .psearch{font-size:16px;min-height:44px}" +
    ".nav a,.foot,.subtitle{font-size:14px!important}" +
    "}";
  css.textContent += "@media(min-width:721px){.bl-pick{display:none}}";
  document.head.appendChild(css);

  // The two menus press the page's own buttons, so there is one way to change the board.
  var picks = ".tab[data-scope],.chip[data-streak],.chip[data-feat]";
  var row = document.createElement("div");
  row.className = "bl-pick";
  function option(b) {
    var o = document.createElement("option");
    o.textContent = b.textContent;
    b.blOption = o;
    o.blButton = b;
    return o;
  }
  function menu(label) {
    var m = document.createElement("select");
    m.setAttribute("aria-label", label);
    m.addEventListener("change", function () { m.options[m.selectedIndex].blButton.click(); });
    return row.appendChild(m);
  }
  var fams = document.querySelectorAll(".fams .fam"), tabs = document.querySelectorAll(".tab[data-scope]");
  var boards = menu("Leaderboard");
  [].forEach.call(fams, function (fam) {
    var g = document.createElement("optgroup"), l = fam.querySelector(".flabel");
    g.label = l ? l.textContent : "";
    [].forEach.call(fam.querySelectorAll(".chip"), function (c) { g.appendChild(option(c)); });
    boards.appendChild(g);
  });
  if (tabs.length) {
    var scope = menu("Games");
    [].forEach.call(tabs, function (t) { scope.appendChild(option(t)); });
  }
  document.querySelector(".fams").insertAdjacentElement("afterend", row);
  function sync() {
    [].forEach.call(document.querySelectorAll(picks), function (b) { if (b.classList.contains("active")) b.blOption.selected = true; });
  }

  function on() {
    return [].map.call(document.querySelectorAll(picks), function (b) { return b.classList.contains("active") ? b.textContent : ""; }).join("|");
  }
  document.addEventListener("click", function (e) {
    if (!e.target.closest || !e.target.closest(picks)) return;
    sync();
    try { history.replaceState(Object.assign({}, history.state, { board: on() }), ""); } catch (err) { /* no history */ }
  });
  var was = history.state && history.state.board;
  if (was && was !== on()) {
    var names = was.split("|"), all = document.querySelectorAll(picks);
    if (names.length === all.length) names.forEach(function (n, i) { if (n && all[i].textContent === n) all[i].click(); });
  }
  sync();
})();
