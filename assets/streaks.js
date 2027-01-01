// Copyright (c) 2026-2027 Jorge Sierra / HoopsMatic.com. All rights reserved.
// Streaks & Droughts: search, follow, since your last visit, picks, filters, share. Everything a reader
// saves stays in his browser (localStorage key below); without storage the page works and nothing is kept.
(function () {
  'use strict';
  var PRE = document.body.getAttribute('data-pre') || '', KEY = 'hm-streaks-v1';
  var $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) { if (attrs[k] == null) continue; if (k === 'text') e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c != null) e.append(c); });
    return e;
  }
  function getJSON(u) { return fetch(PRE + u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  var canSave = true;
  function read() { try { var v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch (e) { return {}; } }
  function write(v) { try { localStorage.setItem(KEY, JSON.stringify(v)); return true; } catch (e) { canSave = false; return false; } }
  function change(fn) { var v = read(); fn(v); return write(v); }
  var eastern = function (d) { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(d || new Date()); } catch (e) { return ''; } };
  var dayBefore = function (iso) { var d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() - 1); return d.toISOString().slice(0, 10); };

  // ---- search: the index loads when someone starts to type ----
  var q = $('#q'), hits = $('#hits'), index = null, asked = null;
  function fold(s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function loadIndex() {
    return asked = asked || new Promise(function (ok, no) { var s = el('script', { src: PRE + 'search-index.js' }); s.onload = ok; s.onerror = function () { asked = null; no(); }; document.head.append(s); }).then(function () {
      index = (window.PLAYER_INDEX || []).map(function (r) { return [fold(r[0]), r[0], 'players/' + r[1] + '.html']; });
      (window.TEAM_INDEX || []).forEach(function (r) { index.push([fold(r[0]), r[0], 'teams/' + r[1] + '.html']); });
    });
  }
  function find() {
    var t = fold(q.value.trim());
    if (t.length < 2) { hits.hidden = true; hits.replaceChildren(); return; }
    loadIndex().then(function () {
      if (fold(q.value.trim()) !== t) return;
      var a = [], b = [];
      index.forEach(function (r) { var i = r[0].indexOf(t); if (i === 0 || (i > 0 && r[0][i - 1] === ' ')) a.push(r); else if (i > 0) b.push(r); });
      var all = a.concat(b).slice(0, 8);
      hits.replaceChildren.apply(hits, all.length ? all.map(function (r) { return el('a', { href: PRE + r[2], text: r[1] }); }) : [el('p', { text: 'No player or team with that name. Try a last name.' })]);
      hits.hidden = false;
    }, function () { hits.replaceChildren(el('p', { text: 'The search did not load. Check your connection and type again.' })); hits.hidden = false; });
  }
  if (q) {
    q.addEventListener('input', find); q.addEventListener('focus', function () { loadIndex().catch(function () {}); });
    q.form.addEventListener('submit', function (e) { var f = $('a', hits); e.preventDefault(); if (f) location.href = f.href; });
  }

  // ---- copy and share pictures ----
  // The site's own share counter (a number per network and day, nothing about the reader).
  function count(net) { try { navigator.sendBeacon('/api/share-click', JSON.stringify({ page: 'streaks', net: net })); } catch (e) {} }
  $$('.socs a').forEach(function (a) { a.addEventListener('click', function () { count(a.className.replace('soc ', '')); }); });
  function said(b, t) { var was = b.dataset.was || (b.dataset.was = b.textContent); b.textContent = t; setTimeout(function () { b.textContent = was; }, 2000); }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.copy) {
      count('copy');
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(b.dataset.copy).then(function () { said(b, 'Copied'); }, function () { said(b, 'Could not copy'); });
      else said(b, 'Could not copy');
    } else if (b.dataset.follow) toggleFollow(b);
    else if (b.dataset.size) {
      var box = b.closest('.make'), out = $('.made', box), wh = b.dataset.size.split('x').map(Number);
      out.textContent = 'Making the picture...';
      import(new URL(box.dataset.js, document.baseURI).href).then(function (m) { return m.draw(JSON.parse(box.dataset.card), wh[0], wh[1]); }).then(function (blob) {
        var u = URL.createObjectURL(blob);
        out.replaceChildren(el('img', { src: u, alt: 'Picture with the stat above', width: wh[0], height: wh[1], style: 'width:auto;height:auto' }), el('a', { class: 'go', href: u, download: 'hoopsmatic-streak-' + b.dataset.size + '.png', text: 'Save the picture' }));
      }).catch(function () { out.textContent = 'The picture could not be made. Try again in a minute.'; });
    }
  });

  // ---- follow: a player, a team, a category or one run ----
  // stored as {f:{"player:201935":"James Harden"}, seen:"2026-12-30", at:{run id: length}, picks:{}}
  function marks() { return read().f || {}; }
  function paint() { var f = marks(); $$('button[data-follow]').forEach(function (b) { var on = Object.prototype.hasOwnProperty.call(f, b.dataset.follow); b.setAttribute('aria-pressed', on); b.textContent = on ? 'Following' : (b.dataset.say || 'Follow'); }); }
  function toggleFollow(b) {
    var k = b.dataset.follow;
    change(function (v) { v.f = v.f || {}; if (v.f[k]) delete v.f[k]; else v.f[k] = b.dataset.name; });
    if (!canSave) { b.disabled = true; b.textContent = 'Not saved'; b.title = 'This browser does not let the page save anything'; return; }
    paint(); if ($('#mine')) following();
  }
  paint();

  function isMine(f, r) { return f['run:' + r.id] || f['player:' + r.pid] || f['team:' + r.team] || f['mark:' + r.mark]; }
  function runRow(r, note) {
    return el('li', {}, [el('span', { class: 'f', style: '--s:0px' }), el('span', { class: 'who' }, [el('a', { class: 'nm', href: PRE + r.url, text: r.name }), el('span', { class: 'sub', text: r.what + (note ? '. ' + note : '') })]), el('span', { class: 'v num', text: r.ended ? 'Over' : r.len }, r.ended ? [el('small', { text: 'at ' + r.len })] : [])]);
  }
  var feed = null;
  function loadFeed() { return feed = feed || getJSON('data/follow.json'); }

  // Changed since the last visit. What was seen is kept as {run: length}, so a second look on the same
  // update shows the same list, and a run that ended shows even when it is off every table.
  function changes(data, v) {
    var f = v.f || {}, at = v.at || {}, out = [];
    data.runs.forEach(function (r) {
      if (!isMine(f, r)) return;
      var old = at[r.id];
      if (r.ended ? (r.ended > v.prev && (old != null || r.ended > v.prev)) : (old != null && old !== r.len)) out.push([r, old]);
      else if (!r.ended && old == null && v.prev && r.last > v.prev) out.push([r, null]);
    });
    return out;
  }
  function remember(data) {
    change(function (v) {
      if (v.seen === data.through) { data.runs.forEach(function (r) { if (isMine(v.f || {}, r) && (v.now || (v.now = {}))[r.id] == null && !r.ended) v.now[r.id] = r.len; }); return; }
      v.prev = v.seen || ''; v.seen = data.through; v.at = v.now || {}; v.now = {};
      data.runs.forEach(function (r) { if (!r.ended && isMine(v.f || {}, r)) v.now[r.id] = r.len; });
    });
  }
  var since = $('#since');
  if (since) {
    var has = Object.keys(marks()).length;
    if (has) loadFeed().then(function (d) {
      remember(d); var v = read();
      if (!v.prev) { since.hidden = false; $('.list', since).replaceChildren(el('p', { class: 'note', text: 'You follow ' + has + (has === 1 ? ' thing' : ' things') + '. The next time you come back after a night of games, what changed shows here.' })); return; }
      var c = changes(d, v); since.hidden = false;
      $('.list', since).replaceChildren(c.length ? el('ol', { class: 'r' }, c.slice(0, 6).map(function (x) { return runRow(x[0], x[0].ended ? 'Ended ' + x[0].when + ': ' + x[0].by : x[1] != null ? 'Was ' + x[1] + ' on your last visit' : 'On your list now'); })) : el('p', { class: 'note', text: 'Nothing you follow changed since your last visit.' }));
    }).catch(function () {});
  }
  function following() {
    var box = $('#mine'), f = marks(), ks = Object.keys(f);
    if (!ks.length) { box.replaceChildren(el('p', { class: 'sum', text: canSave ? 'You are not following anything yet. Tap Follow on a player, a team, a record page or a single run.' : 'This browser does not let the page save anything, so following is off.' }), el('p', { class: 'acts' }, [el('a', { class: 'go', href: PRE + 'active-streaks.html', text: 'Pick from the active streaks' })])); return; }
    box.replaceChildren(el('p', { class: 'note', text: 'Loading your runs...' }));
    loadFeed().then(function (d) {
      var on = d.runs.filter(function (r) { return !r.ended && isMine(f, r); }), off = d.runs.filter(function (r) { return r.ended && isMine(f, r); }), kids = [];
      var block = function (h, rows) { return el('section', {}, [el('h2', { text: h }), el('ol', { class: 'r' }, rows)]); };
      if (on.length) kids.push(block('Still going', on.slice(0, 60).map(function (r) { return runRow(r, r.next ? 'Next: ' + r.next : ''); })));
      if (off.length) kids.push(block('Ended in the last two weeks', off.slice(0, 40).map(function (r) { return runRow(r, r.when + ': ' + r.by); })));
      if (!on.length && !off.length) kids.push(el('p', { class: 'sum', text: 'None of what you follow has a run long enough to list right now.' }));
      kids.push(el('section', {}, [el('h2', { text: 'What you follow' }), el('ol', { class: 'r' }, ks.map(function (k) { return el('li', {}, [el('span', { class: 'f', style: '--s:0px' }), el('span', { class: 'who nm', text: f[k] }), el('button', { type: 'button', 'data-follow': k, 'data-name': f[k], 'aria-pressed': 'true', text: 'Following' })]); }))]));
      box.replaceChildren.apply(box, kids);
    }).catch(function () { box.replaceChildren(el('p', { class: 'sum', text: 'Your runs did not load. ' }, [el('a', { href: location.href, text: 'Try again' })])); });
  }
  if ($('#mine')) following();

  // ---- links inside the page: the site adds a <base> to the front page, which would reload it ----
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href^="#"]'), to = a && document.getElementById(a.getAttribute('href').slice(1));
    if (to) { e.preventDefault(); to.scrollIntoView(); }
  });

  // ---- dates: "Last night" and "Tonight" only when they are true where the games are played ----
  var today = eastern();
  $$('[data-slate]').forEach(function (e) { if (today && e.dataset.slate === dayBefore(today)) e.textContent = 'Last night, ' + e.dataset.day; });
  $$('[data-next]').forEach(function (e) { if (today && e.dataset.next === today) e.textContent = 'Tonight, ' + e.dataset.day; });
  $$('[data-tip]').forEach(function (e) {
    var t = Date.parse(e.dataset.tip), s = $('.tip', e); if (!s || !t) return;
    if (Date.now() >= t) { s.textContent = 'Started. Results after the game is final'; e.classList.add('on'); }
    else { try { s.textContent = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }).format(t); } catch (x) {} }
  });

  // ---- will it continue? ----
  // A pick is kept as {id: "c" or "e"}. Results come from data/picks.json, rebuilt from the box scores every
  // night, and the record is counted from there each time: a corrected box score changes it once, never twice.
  function score(picks, all) {
    var w = 0, n = 0, last = null;
    all.forEach(function (p) { var mine = picks[p.id]; if (!mine || (p.r !== 'c' && p.r !== 'e')) return; n++; if (p.r === mine) w++; if (!last || p.day > last) last = p.day; });
    return { w: w, n: n, last: last };
  }
  window.hmStreaks = { score: score, changes: changes };
  var pk = $('#picks');
  if (pk) {
    var draw = function () {
      var mine = read().picks || {}, any = false;
      $$('.pick', pk).forEach(function (c) {
        var id = c.dataset.id, locked = Date.now() >= Date.parse(c.dataset.lock), v = mine[id], say = $('.say', c);
        $$('button', c).forEach(function (b) { b.setAttribute('aria-pressed', v === b.dataset.v); b.disabled = locked; });
        say.textContent = locked ? (v ? 'Locked at tip-off. Come back tomorrow for the result.' : 'Picks closed at tip-off.') : v ? 'Saved in this browser. You can change it until tip-off.' : 'Open until tip-off.';
        if (v) any = true;
      });
      return any;
    };
    pk.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-v]'), c = b && b.closest('.pick'); if (!c || Date.now() >= Date.parse(c.dataset.lock)) { draw(); return; }
      change(function (v) { v.picks = v.picks || {}; v.picks[c.dataset.id] = b.dataset.v; });
      draw(); if (!canSave) $('.say', c).textContent = 'This browser does not let the page save your pick.';
    });
    draw(); setInterval(draw, 30000);
  }
  var past = $('#past');
  if (past && Object.keys(read().picks || {}).length) getJSON('data/picks.json').then(function (d) {
    var mine = read().picks || {}, s = score(mine, d.picks), last = d.picks.filter(function (p) { return mine[p.id] && p.r; }), day = last.reduce(function (a, p) { return p.day > a ? p.day : a; }, '');
    last = last.filter(function (p) { return p.day === day; }); if (!last.length) return;
    past.hidden = false;
    past.replaceChildren(el('h3', { text: 'Your last picks' }), el('ul', {}, last.map(function (p) {
      var void_ = p.r === 'v', right = p.r === mine[p.id];
      return el('li', {}, [el('span', { class: 'pill ' + (void_ ? '' : right ? 'ok' : 'bad'), text: void_ ? 'No result' : right ? 'Right' : 'Wrong' }), ' ' + p.q + ' You said ' + (mine[p.id] === 'c' ? 'it continues' : 'it ends') + '. ' + p.a]);
    })), s.n ? el('p', { class: 'note', text: 'Your record: ' + Math.round(100 * s.w / s.n) + '% right (' + s.w + ' of ' + s.n + '). Only you see it.' }) : null);
  }).catch(function () {});

  // ---- active streaks: filters ----
  var af = $('#af');
  if (af) {
    var params = new URLSearchParams(location.search), sel = $$('select', af), tog = $$('button[data-t]', af), rows = $$('tr[data-run]'), count = $('#af-n');
    var OK = { scope: /^(regular|playoffs|combined)$/, fam: /^[a-z]+$/, team: /^[a-z0-9-]+$/, mark: /^[a-z0-9]+$/ };
    sel.forEach(function (s) { var v = params.get(s.name); if (v && OK[s.name].test(v) && $$('option', s).some(function (o) { return o.value === v; })) s.value = v; });
    tog.forEach(function (b) { b.setAttribute('aria-pressed', params.get(b.dataset.t) === '1'); });
    var apply = function (push) {
      var f = marks(), want = {}, on = {}, n = 0;
      sel.forEach(function (s) { want[s.name] = s.value; }); tog.forEach(function (b) { on[b.dataset.t] = b.getAttribute('aria-pressed') === 'true'; });
      rows.forEach(function (r) {
        var d = r.dataset, ok = (!want.scope || d.scope === want.scope) && (!want.fam || d.fam === want.fam) && (!want.team || d.team === want.team) && (!want.mark || d.mark === want.mark) && (!on.tonight || d.tonight === '1') && (!on.mine || isMine(f, { id: d.run, pid: d.pid, team: d.team, mark: d.mark }));
        r.hidden = !ok; if (ok) n++;
      });
      $$('[data-group]').forEach(function (g) { g.hidden = !$$('tr[data-run]', g).some(function (r) { return !r.hidden; }); });
      $$('[data-big]').forEach(function (g) { g.hidden = !$$('[data-group]', g).some(function (r) { return !r.hidden; }); });
      count.textContent = n ? n + (n === 1 ? ' run' : ' runs') : 'No active run matches. ' + (on.mine ? 'Follow a player, a team or a run first, or reset.' : 'Try fewer filters.');
      if (push) { var p = new URLSearchParams(); sel.forEach(function (s) { if (s.value && !(s.name === 'scope' && s.value === af.dataset.scope)) p.set(s.name, s.value); }); tog.forEach(function (b) { if (on[b.dataset.t]) p.set(b.dataset.t, '1'); }); history.replaceState(null, '', location.pathname + (p.size || p.toString() ? '?' + p : '')); }
    };
    sel.forEach(function (s) { s.addEventListener('change', function () { apply(true); }); });
    tog.forEach(function (b) { b.addEventListener('click', function () { b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); apply(true); }); });
    $('#af-reset').addEventListener('click', function () { sel.forEach(function (s) { s.value = s.name === 'scope' ? af.dataset.scope : ''; }); tog.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); }); apply(true); });
    apply(false);
  }

  // ---- a record page's table: all 100, one per player, other scopes. The address always says which ----
  var bd = $('#board');
  if (bd) {
    var body = $('tbody', bd), first = body.innerHTML, sc0 = bd.dataset.scope, data = null, say = $('#board-say');
    var state = function () { var p = new URLSearchParams(location.search), s = p.get('scope'); return { scope: /^(regular|playoffs|combined)$/.test(s) ? s : sc0, one: p.get('one') === '1', all: p.get('all') === '1' }; };
    var addr = function (s) { var p = new URLSearchParams(); if (s.scope !== sc0) p.set('scope', s.scope); if (s.one) p.set('one', '1'); if (s.all) p.set('all', '1'); return location.pathname + (p.toString() ? '?' + p : ''); };
    var link = function (href, t) { return href ? el('a', { href: PRE + href, text: t }) : document.createTextNode(t); };
    var show = function () {
      var s = state();
      $$('[data-scope-link]').forEach(function (a) { if (a.dataset.scopeLink === s.scope) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); a.href = addr({ scope: a.dataset.scopeLink, one: s.one, all: s.all }); });
      $('#b-one').setAttribute('aria-pressed', s.one); $('#b-all').textContent = s.all ? 'Show the top 25' : 'Show the top 100';
      if (s.scope === sc0 && !s.one && !s.all) { body.innerHTML = first; say.textContent = ''; return; }
      say.textContent = data ? '' : 'Loading...';
      (data ? Promise.resolve(data) : getJSON(bd.dataset.src).then(function (d) { return data = d; })).then(function (d) {
        var b = d[s.scope] || { rows: [], one: [] }, list = s.one ? b.one : b.rows;
        if (!s.all) list = list.slice(0, 25);
        body.replaceChildren.apply(body, list.map(function (r) {
          // [rank, name, player page, length, dates, teams, run page, still going, may be longer]
          return el('tr', {}, [el('td', { class: 'num dim', text: r[0] }), el('td', { class: 'p' }, [link(r[2], r[1]), el('span', { class: 's only', text: r[4] })]), el('td', { class: 'a num v' }, [link(r[6], (r[8] ? 'at least ' : '') + r[3])]), el('td', { class: 'x', text: r[4] + (r[7] ? ', still going' : '') }), el('td', { class: 'x', text: r[5] })]);
        }));
        say.textContent = list.length ? '' : 'No runs on file here.';
      }).catch(function () { say.textContent = 'The table did not load. Reload the page to try again.'; });
    };
    document.addEventListener('click', function (e) {
      var a = e.target.closest('[data-scope-link]'), s = state();
      if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); s.scope = a.dataset.scopeLink; } else if (e.target.id === 'b-one') s.one = !s.one; else if (e.target.id === 'b-all') s.all = !s.all; else return;
      history.pushState(null, '', addr(s)); show();
    });
    addEventListener('popstate', show); show();
  }

  // ---- rare feats and teams: one block per category, the choice in the address ----
  var tabs = $('#tabs');
  if (tabs) {
    var key = tabs.dataset.key, links = $$('a', tabs), pick = function (push, v) {
      var ok = links.some(function (a) { return a.dataset.v === v; }); if (!ok) v = links[0].dataset.v;
      links.forEach(function (a) { if (a.dataset.v === v) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
      $$('[data-tab]').forEach(function (p) { p.hidden = p.dataset.tab !== v; });
      if (push) history.pushState(null, '', location.pathname + '?' + key + '=' + v);
    };
    tabs.addEventListener('click', function (e) { var a = e.target.closest('a'); if (a && !e.ctrlKey && !e.metaKey) { e.preventDefault(); pick(true, a.dataset.v); } });
    var now = function () { pick(false, new URLSearchParams(location.search).get(key)); }; addEventListener('popstate', now); now();
  }

  // ---- a run's page: older games, and the date someone shared it ----
  var rd = $('#run-data');
  if (rd) {
    var run = JSON.parse(rd.textContent), old = $('#older');
    if (old) old.addEventListener('click', function () {
      var tb = $('#log tbody'), from = +old.dataset.from, to = Math.max(0, from - 50), fr = document.createDocumentFragment();
      for (var i = from - 1; i >= to; i--) fr.append(gameRow(run, i));
      var start = tb.querySelector('tr.start'); tb.insertBefore(fr, start); old.dataset.from = to;
      if (!to) old.remove(); else old.textContent = 'Show ' + Math.min(50, to) + ' older games';
    });
    var on = new URLSearchParams(location.search).get('on');
    if (on && /^\d{4}-\d\d-\d\d$/.test(on)) {
      var n = run.g.filter(function (g) { return g[1] <= on; }).length;
      if (n && n < run.g.length) { var a = $('#as-shared'); a.hidden = false; a.textContent = 'When this was shared, the run stood at ' + n + ' games (through ' + on + '). It has changed since then: this page shows all ' + run.g.length + '.'; }
    }
  }
  function gameRow(run, i) {
    var g = run.g[i];  // [game id, day, date in words, opponent, result, minutes, stat line, the stat, box score?]
    return el('tr', {}, [el('td', { class: 'num dim', text: i + 1 }), el('td', {}, [g[2], el('span', { class: 's only', text: g[3] + (g[4] ? ', ' + g[4] : '') })]), el('td', { class: 'x', text: g[3] }), el('td', { class: 'x num', text: g[4] || '\u2014' }), el('td', { class: 'a num x', text: g[5] || '\u2014' }), el('td', { class: 'a num hit', text: g[7] }), el('td', { class: 'x num', text: g[6] }), el('td', {}, g[8] ? [el('a', { class: 'box', href: 'https://www.nba.com/game/' + g[0] + '/box-score', target: '_blank', rel: 'noopener', text: 'Box score' })] : [])]);
  }

  // ---- compare two runs ----
  var cmp = $('#compare');
  if (cmp) {
    var ID = /^[a-z0-9-]{5,160}$/, get = function (id) {
      return fetch(PRE + 'runs/' + id + '.html').then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) { var d = new DOMParser().parseFromString(t, 'text/html').getElementById('run-data'); return JSON.parse(d.textContent); });
    };
    var avg = function (v) { return (v.reduce(function (a, b) { return a + b; }, 0) / v.length).toFixed(1); };
    var out = $('#cmp-out'), A = $('#cmp-a'), B = $('#cmp-b');
    var run2 = function () {
      var p = new URLSearchParams(location.search), a = p.get('a'), b = p.get('b');
      if (!ID.test(a || '') || !ID.test(b || '')) { a = cmp.dataset.a; b = cmp.dataset.b; }
      [[A, a], [B, b]].forEach(function (x) { if (![].some.call(x[0].options, function (o) { return o.value === x[1]; })) x[0].append(el('option', { value: x[1], text: 'Selected run' })); x[0].value = x[1]; });
      out.replaceChildren(el('p', { class: 'note', text: 'Loading both runs...' }));
      Promise.all([get(a), get(b)]).then(function (r) {
        [A, B].forEach(function (s, i) { var o = s.options[s.selectedIndex]; if (o.textContent === 'Selected run') o.textContent = r[i].title; });
        var x = r[0], y = r[1], n = Math.min(x.v.length, y.v.length), same = x.mark === y.mark && x.v[0] != null, big = Math.max(x.v.length, y.v.length);
        var tell = function (r) { return r.name + ', ' + r.v.length + (r.open ? ' games and counting' : ' games'); }, head = tell(x) + ' vs. ' + tell(y);
        var link = 'https://hoopsmatic.com/streaks-droughts/compare.html?a=' + a + '&b=' + b, kids = [el('h2', { text: head })];
        kids.push(chart(x, y, big));
        var row = function (h, u, w) { return el('tr', {}, [el('td', { class: 'p', text: h }), el('td', { class: 'a num', text: u }), el('td', { class: 'a num', text: w })]); };
        var tb = el('tbody', {}, [row('Games in the run', x.v.length, y.v.length)]);
        if (same) tb.append(row('Average ' + x.unit + ', first ' + n + ' games of each', avg(x.v.slice(0, n)), avg(y.v.slice(0, n))), row('Average ' + x.unit + ', whole run', avg(x.v), avg(y.v)), row('Best game', Math.max.apply(null, x.v), Math.max.apply(null, y.v)), row('Lowest game in the run', Math.min.apply(null, x.v), Math.min.apply(null, y.v)));
        tb.append(row('From', x.from, y.from), row('To', x.open ? 'Still going' : x.to, y.open ? 'Still going' : y.to), row('What ended it', x.end || '\u2014', y.end || '\u2014'));
        kids.push(el('section', {}, [el('table', { class: 't cmp' }, [el('thead', {}, [el('tr', {}, [el('th', { text: '' }), el('th', { class: 'a' }, [el('a', { href: PRE + 'runs/' + a + '.html', text: x.name })]), el('th', { class: 'a' }, [el('a', { href: PRE + 'runs/' + b + '.html', text: y.name })])])]), tb])]));
        if (!same) kids.push(el('p', { class: 'note', text: 'These runs are about different stats, so averages are left out.' }));
        kids.push(el('p', { class: 'acts' }, [el('button', { type: 'button', 'data-copy': (x.open || y.open ? 'Through ' + x.asof + ': ' : '') + x.title + '. ' + y.title + '. ' + link, text: 'Copy comparison' }), el('button', { type: 'button', 'data-copy': link, text: 'Copy link' })]));
        out.replaceChildren.apply(out, kids); document.title = x.name + ' vs. ' + y.name + ': streaks compared | HoopsMatic';
      }).catch(function () { out.replaceChildren(el('p', { class: 'sum', text: 'One of these runs has no page, or it did not load. Pick two from the lists above.' })); });
    };
    var chart = function (x, y, big) {
      var NS = 'http://www.w3.org/2000/svg', W = 1000, H = 220, s = document.createElementNS(NS, 'svg'), top = Math.max.apply(null, x.v.concat(y.v, [x.t || 0])) * 1.05 || 1, same = x.mark === y.mark && x.v[0] != null;
      s.setAttribute('viewBox', '0 0 ' + W + ' ' + H); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('role', 'img');
      s.setAttribute('aria-label', x.name + ' ' + x.v.length + ' games, ' + y.name + ' ' + y.v.length + ' games, lined up by game number');
      var add = function (d, c, w) { var p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); p.setAttribute('fill', 'none'); p.setAttribute('stroke', c); p.setAttribute('stroke-width', w); p.setAttribute('vector-effect', 'non-scaling-stroke'); s.append(p); };
      [[y, '#c2410c', 0.72], [x, '#2563eb', 0.28]].forEach(function (z) {
        var v = z[0].v, px = function (i) { return (big < 2 ? 0 : i / (big - 1)) * W; };
        if (same) { add(v.map(function (k, i) { return (i ? 'L' : 'M') + px(i).toFixed(1) + ' ' + (H - k / top * H).toFixed(1); }).join(''), z[1], 2.5); add('M' + px(v.length - 1) + ' 0V' + H, z[1], 1); }
        else add('M0 ' + H * z[2] + 'H' + Math.max(2, px(v.length - 1)), z[1], 26);
      });
      if (same && x.t) add('M0 ' + (H - x.t / top * H) + 'H' + W, '#1d1d1f', 1);
      return el('figure', { class: 'chart' }, [s, el('figcaption', {}, [el('span', {}, [el('i', { class: 'key' }), x.name + ', ended after game ' + x.v.length + (x.open ? ' (still going)' : '')]), el('span', {}, [el('i', { class: 'key c1' }), y.name + ', ended after game ' + y.v.length + (y.open ? ' (still going)' : '')])])]);
    };
    $('#cmp-form').addEventListener('submit', function (e) { e.preventDefault(); history.pushState(null, '', location.pathname + '?a=' + A.value + '&b=' + B.value); run2(); });
    addEventListener('popstate', run2); run2();
  }
})();
