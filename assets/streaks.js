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

  var IMG = 'https://hoopsmatic.com/img/nba-headshots/';
  // The same photo, or an empty space of the same size, as look.py draws.
  function face(f, size) { return f ? el('img', { class: 'f', src: IMG + 'players/headshots/' + (size <= 64 ? 'face-fill/' : 'face-fill-320/') + f + '.webp', alt: '', width: size, height: size, style: '--s:' + size + 'px', decoding: 'async' }) : el('span', { class: 'f', style: '--s:' + size + 'px' }); }
  function logo(f, size) { return f ? el('img', { class: 'l', src: IMG + 'teams/logos/' + f, alt: '', width: size, height: size, style: '--s:' + size + 'px', decoding: 'async' }) : null; }
  // [[name, page or "", logo]]: the clubs of a run
  function clubs(t, size) { return el('span', { class: 'cl' }, t.slice(0, 9).map(function (x) { return el('span', {}, [logo(x[2], size), x[1] ? el('a', { href: PRE + 'teams/' + x[1] + '.html', text: x[0] }) : x[0]]); })); }
  function shareTo(box, text, url) {
    var e = encodeURIComponent, to = { x: 'https://twitter.com/intent/tweet?text=' + e(text) + '&url=' + e(url), bsky: 'https://bsky.app/intent/compose?text=' + e(text + ' ' + url), fb: 'https://www.facebook.com/sharer/sharer.php?u=' + e(url), wa: 'https://wa.me/?text=' + e(text + ' ' + url), reddit: 'https://www.reddit.com/submit?url=' + e(url) + '&title=' + e(text), telegram: 'https://t.me/share/url?url=' + e(url) + '&text=' + e(text) };
    $$('a.soc', box).forEach(function (a) { a.href = to[a.className.replace('soc ', '')]; }); $('button.copy', box).dataset.copy = text + ' ' + url;
  }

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
  document.addEventListener('click', function (e) { var a = e.target.closest('.socs a'); if (a) count(a.className.replace('soc ', '')); });
  // How often a part of the section is used: one more for a word and a day, nothing about the reader.
  function tally(what) { try { navigator.sendBeacon('/api/streak-count', JSON.stringify({ e: what })); } catch (e) {} }
  function said(b, t) { var s = $('span', b) || b, was = b.dataset.was || (b.dataset.was = s.textContent); s.textContent = t; setTimeout(function () { s.textContent = was; }, 2000); }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.copy) {
      count('copy');
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(b.dataset.copy).then(function () { said(b, 'Copied'); }, function () { said(b, 'Could not copy'); });
      else said(b, 'Could not copy');
    } else if (b.dataset.follow) toggleFollow(b);
    else if (b.dataset.size) {
      tally('image'); var box = b.closest('.make'), out = $('.made', box), wh = b.dataset.size.split('x').map(Number);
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
    change(function (v) { v.f = v.f || {}; if (v.f[k]) delete v.f[k]; else { v.f[k] = b.dataset.name; tally('follow'); } });
    if (!canSave) { b.disabled = true; b.textContent = 'Not saved'; b.title = 'This browser does not let the page save anything'; return; }
    paint(); if ($('#mine')) following();
    if (read().synced) send();
  }
  paint();

  // ---- the list on a HoopsMatic profile, for a reader who has one (hoopsmatic-accounts, src/streaks.js) ----
  // No profile in this browser: the answer is empty and nothing leaves it. The first time the two lists
  // are joined; from then on the profile's list is the list, and a change that could not be sent goes later.
  var API = '/profile/api/streaks';
  function send() {
    change(function (v) { v.dirty = 1; });
    return fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: marks() }) }).then(function (r) { if (r.ok) change(function (v) { delete v.dirty; }); }).catch(function () {});
  }
  function sync() {
    return fetch(API, { headers: { Accept: 'application/json' } }).then(function (r) { return r.status === 200 ? r.json() : null; }).then(function (d) {
      if (!d || !d.profile) { if (read().synced) change(function (v) { delete v.synced; }); return false; }
      var v = read(), here = v.f || {}, there = d.items || {}, all = v.dirty ? here : v.synced ? there : Object.assign({}, there, here), same = JSON.stringify(all) === JSON.stringify(there);
      change(function (v) { v.f = all; v.synced = 1; });
      paint(); return same ? true : send().then(function () { return true; });
    }).catch(function () { return false; });
  }
  if (/hoopsmatic\.com$/.test(location.hostname)) {
    if ($('#mine')) sync().then(function (on) { if (on) { $('#where').textContent = 'Your list is saved with your HoopsMatic profile, so it is the same on every device with that profile.'; following(); } });
    else if (read().synced) sync();
  }

  // ---- do people who follow or pick come back? Counted once a day, only for a browser that already keeps a list or a pick ----
  (function () {
    var v = read(), t = eastern(); if (!t || !(Object.keys(v.f || {}).length || Object.keys(v.picks || {}).length) || v.day === t) return;
    if (v.day) { var gap = Math.round((Date.parse(t) - Date.parse(v.day)) / 864e5); tally(gap === 1 ? 'back-1' : gap <= 7 ? 'back-7' : 'back-later'); }
    change(function (v) { v.day = t; });
  })();
  var pin = $('.pin'); if (pin && eastern() > pin.dataset.until) pin.remove();

  function isMine(f, r) { return f['run:' + r.id] || f['player:' + r.pid] || f['team:' + r.team] || f['mark:' + r.mark]; }
  function runRow(r, note) {
    return el('li', {}, [face(r.f, 40), el('span', { class: 'who' }, [el('a', { class: 'nm', href: PRE + r.url, text: r.name }), el('span', { class: 'sub', text: r.what + (note ? '. ' + note : '') })]), el('span', { class: 'v num', text: r.ended ? 'Over' : r.len }, r.ended ? [el('small', { text: 'at ' + r.len })] : [])]);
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
      if (!(read().picks || {})[c.dataset.id]) tally('pick');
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
      // One line per stat until the reader narrows it down; then the lists that match open by themselves.
      var narrow = !!(want.fam || want.team || want.mark || on.tonight || on.mine);
      $$('[data-group]').forEach(function (g) {
        var k = $$('tr[data-run]', g).filter(function (r) { return !r.hidden; }).length;
        g.hidden = !k; if (narrow || push) g.open = narrow; g.classList.toggle('narrow', narrow); $('.gn', g).textContent = k + (k === 1 ? ' run' : ' runs');
      });
      $$('[data-big]').forEach(function (g) { g.hidden = !$$('[data-group]', g).some(function (r) { return !r.hidden; }); });
      count.textContent = n ? n + (n === 1 ? ' run' : ' runs') : 'No active run matches. ' + (on.mine ? 'Follow a player, a team or a run first, or reset.' : 'Try fewer filters.');
      if (push) { var p = new URLSearchParams(); sel.forEach(function (s) { if (s.value && !(s.name === 'scope' && s.value === af.dataset.scope)) p.set(s.name, s.value); }); tog.forEach(function (b) { if (on[b.dataset.t]) p.set(b.dataset.t, '1'); }); history.replaceState(null, '', location.pathname + (p.size || p.toString() ? '?' + p : '')); }
    };
    sel.forEach(function (s) { s.addEventListener('change', function () { apply(true); }); });
    tog.forEach(function (b) { b.addEventListener('click', function () { b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); apply(true); }); });
    $('#af-reset').addEventListener('click', function () { sel.forEach(function (s) { s.value = s.name === 'scope' ? af.dataset.scope : ''; }); tog.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); }); apply(true); });
    apply(false);
    var one = function () { var at = location.hash && document.getElementById(location.hash.slice(1)); if (at && at.matches('details')) { at.open = true; at.scrollIntoView(); } };
    addEventListener('hashchange', one); one();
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
          // [rank, name, player page, length, dates, clubs, run page, still going, may be longer, photo]
          return el('tr', r[7] ? { class: 'me' } : {}, [el('td', { class: 'num dim', text: r[0] }), el('td', { class: 'p' }, [el('span', { class: 'pl' }, [face(r[9], 32), el('span', {}, [link(r[2], r[1]), el('span', { class: 's only', text: r[4] })])])]), el('td', { class: 'a num v' }, [link(r[6], (r[8] ? 'at least ' : '') + r[3])]), el('td', { class: 'x', text: r[4] + (r[7] ? ', still going' : '') }), el('td', { class: 'x' }, [clubs(r[5], 22)])]);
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
    var g = run.g[i];  // [game id, day, date in words, opponent, result, minutes, stat line, the stat, opponent's logo]
    return el('tr', {}, [el('td', { class: 'num dim', text: i + 1 }), el('td', {}, [el('span', { class: 'cl' }, [el('span', {}, [logo(g[8], 22), el('span', {}, [g[2], el('span', { class: 's only', text: g[3] + (g[4] ? ', ' + g[4] : '') })])])])]), el('td', { class: 'x', text: g[3] }),
      el('td', { class: 'x num' }, [g[4] ? el('span', { class: g[4][0] === 'W' ? 'up' : 'down', text: g[4] }) : '\u2014']), el('td', { class: 'a num x', text: g[5] === '' ? '\u2014' : g[5] }), el('td', { class: 'a num hit', text: g[7], style: run.unit && run.t > 1 ? '--b:' + Math.round(100 * g[7] / run.peak) + '%' : null }), el('td', { class: 'x num', text: g[6] }), el('td', {}, [el('a', { class: 'box', href: PRE + 'games/' + g[0] + '.html', text: 'Box score' })])]);
  }

  // ---- compare two runs ----
  var cmp = $('#compare');
  if (cmp) {
    var ID = /^[a-z0-9-]{5,160}$/, get = function (id) {
      return fetch(PRE + 'runs/' + id + '.html').then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) { var d = new DOMParser().parseFromString(t, 'text/html').getElementById('run-data'); return JSON.parse(d.textContent); });
    };
    var mean = function (v) { return v.reduce(function (a, b) { return a + b; }, 0) / v.length; };
    var out = $('#cmp-out'), A = $('#cmp-a'), B = $('#cmp-b');
    var side = function (r, id, c) {
      return el('div', { class: 'sd ' + c }, [face(r.face, 128), el('div', { class: 'tx' }, [el('p', { class: 'nm' }, [el('a', { href: PRE + (r.page || 'runs/' + id + '.html'), text: r.name })]), el('p', { class: 'sub', text: r.what + ', ' + r.era }), el('span', { class: 'cl' }, r.teams.slice(0, 3).map(function (t) { return el('span', {}, [logo(t[1], 22), t[0]]); }))]), el('a', { class: 'n num', href: PRE + 'runs/' + id + '.html', 'aria-label': r.v.length + ' games: see every one', text: r.v.length.toLocaleString('en-US') })]);
    };
    var run2 = function () {
      var p = new URLSearchParams(location.search), a = p.get('a'), b = p.get('b');
      if (!ID.test(a || '') || !ID.test(b || '')) { a = cmp.dataset.a; b = cmp.dataset.b; }
      [[A, a], [B, b]].forEach(function (x) { if (![].some.call(x[0].options, function (o) { return o.value === x[1]; })) x[0].append(el('option', { value: x[1], text: 'Selected run' })); x[0].value = x[1]; });
      out.replaceChildren(el('p', { class: 'note', text: 'Loading both runs...' }));
      Promise.all([get(a), get(b)]).then(function (r) {
        [A, B].forEach(function (s, i) { var o = s.options[s.selectedIndex]; if (o.textContent === 'Selected run') o.textContent = r[i].title; });
        var x = r[0], y = r[1], n = Math.min(x.v.length, y.v.length), same = x.mark === y.mark && x.v[0] != null;
        var link = 'https://hoopsmatic.com/streaks-droughts/compare.html?a=' + a + '&b=' + b;
        var text = (x.open || y.open ? 'Through ' + x.asof + ': ' : '') + x.title + '. ' + y.title + '.';
        var bar = $('#cmp-bar').content.firstElementChild.cloneNode(true); shareTo(bar, text, link);
        $('.make', bar).dataset.card = JSON.stringify({ vs: [x, y].map(function (r) { return { name: r.name, face: r.face, big: r.v.length.toLocaleString('en-US') }; }), label: x.mark === y.mark ? x.what : 'straight games', line: same ? 'First ' + n + ' games: ' + mean(x.v.slice(0, n)).toFixed(1) + ' and ' + mean(y.v.slice(0, n)).toFixed(1) + ' ' + x.unit + ' a game' : x.title + '. ' + y.title, day: x.open || y.open ? 'Through ' + x.asof : x.era + ' and ' + y.era });
        // one line of the tape: the better side is the darker bar; no bars for dates and text
        var tape = function (h, u, w, f) {
          if (typeof u !== 'number') return el('div', {}, [el('dd', { class: 'l say', text: u }), el('dt', { text: h }), el('dd', { class: 'r say', text: w })]);
          var m = Math.max(u, w) || 1, one = function (v, o, c) { return el('dd', { class: c + (v > o ? ' win' : v === o ? ' t2' : '') }, [el('b', { text: f ? v.toFixed(f) : v.toLocaleString('en-US') }), el('i', { style: '--b:' + Math.round(100 * v / m) + '%' })]); };
          return el('div', {}, [one(u, w, 'l'), el('dt', { text: h }), one(w, u, 'r')]);
        };
        var rows = [tape('Games in a row', x.v.length, y.v.length)];
        if (same) rows.push(tape('Average ' + x.unit + ', first ' + n + ' games of each', mean(x.v.slice(0, n)), mean(y.v.slice(0, n)), 1), tape('Average ' + x.unit + ', whole run', mean(x.v), mean(y.v), 1), tape('Best game', Math.max.apply(null, x.v), Math.max.apply(null, y.v)), tape('Closest call', Math.min.apply(null, x.v), Math.min.apply(null, y.v)));
        rows.push(tape('All-time', x.rank || 'Outside the top 1,000', y.rank || 'Outside the top 1,000'), tape('From', x.from, y.from), tape('To', x.open ? 'Still going' : x.to, y.open ? 'Still going' : y.to), tape('What ended it', x.end || (x.open ? 'Nothing yet' : 'His last game on file'), y.end || (y.open ? 'Nothing yet' : 'His last game on file')));
        var kids = [el('h2', { class: 'sr', text: x.name + ', ' + x.v.length + ' games, and ' + y.name + ', ' + y.v.length + ' games' }), el('div', { class: 'duel' }, [side(x, a, 'a'), el('span', { class: 'vsw', text: 'vs.' }), side(y, b, 'b')]), bar];
        if (same) kids.push(el('section', {}, [el('h2', { text: 'Game by game, from game one' }), fly(x, y)]));
        kids.push(el('section', {}, [el('h2', { text: 'Side by side' }), el('dl', { class: 'tape' }, rows)]));
        if (!same) kids.push(el('p', { class: 'note', text: 'These runs are about different stats, so the games and averages are not lined up.' }));
        var next = el('div', {}); kids.push(next); onward(next, x, y, a, b);
        out.replaceChildren.apply(out, kids); document.title = x.name + ' vs. ' + y.name + ': streaks compared | HoopsMatic';
      }).catch(function () { out.replaceChildren(el('p', { class: 'sum', text: 'One of these runs has no page, or it did not load. Pick two from the lists below.' })); });
    };
    // Where to go from here: other runs to put next to these two, then both players' pages.
    var onward = function (box, x, y, a, b) {
      var last = function (n) { var p = n.split(' '); while (p.length > 2 && /^(Jr\.?|Sr\.?|II|III|IV|V)$/.test(p[p.length - 1])) p.pop(); return p.length > 1 ? p.slice(1).join(' ') : n; };
      var own = function (n) { return n + (/s$/.test(n) ? "'" : "'s"); }, two = last(x.name) === last(y.name), sets = x.mark === y.mark && x.scope === y.scope ? [[x, [[x, a], [y, b]]]] : [[x, [[x, a]]], [y, [[y, b]]]];
      Promise.all([getJSON('data/follow.json').catch(function () { return { runs: [] }; })].concat(sets.map(function (s) { return getJSON('data/boards/' + s[0].mark + '.json').catch(function () { return {}; }); }))).then(function (d) {
        sets.forEach(function (s, k) {
          var used = {}; used[a] = used[b] = 1;
          var old = (((d[k + 1] || {})[s[0].scope || 'regular'] || {}).one || []).map(function (r) { return { id: r[6] ? r[6].slice(5, -5) : '', name: r[1], n: r[3], sub: r[4] + (r[7] ? ', still going' : ''), f: r[9] }; });
          var now = d[0].runs.filter(function (r) { return r.mark === s[0].mark && !r.ended && /playoffs/.test(r.what) === (s[0].scope === 'playoffs'); }).sort(function (p, q) { return q.len - p.len; }).map(function (r) { return { id: r.id, name: r.name, n: r.len, sub: 'Still going', f: r.f }; });
          var pick = function (list, n) { return list.filter(function (r) { if (n && r.id && !used[r.id] && r.name !== x.name && r.name !== y.name) { used[r.id] = 1; n--; return true; } return false; }); };
          var rows = pick(now, 2).concat(pick(old, sets.length > 1 ? 2 : 4)).sort(function (p, q) { return q.n - p.n; });
          if (rows.length) box.append(el('section', {}, [el('h2', { text: 'More ' + s[0].what.replace(/^straight /, '') + ' to compare' }), el('ol', { class: 'more-runs' }, rows.map(function (r) {
            return el('li', {}, [face(r.f, 44), el('span', { class: 'who' }, [el('a', { class: 'nm', href: PRE + 'runs/' + r.id + '.html', text: r.name }), el('span', { class: 'sub', text: r.sub })]), el('span', { class: 'v num', text: r.n.toLocaleString('en-US') }),
              el('span', { class: 'go3' }, s[1].map(function (o) { return el('a', { rel: 'nofollow', href: PRE + 'compare.html?a=' + o[1] + '&b=' + r.id, text: 'vs. ' + (two && s[1].length > 1 ? 'the ' + o[0].v.length : last(o[0].name)) }); }))]);
          }))]));
        });
      });
      var col = function (r, id) {
        return el('div', {}, [el('h3', { text: r.name }), el('ul', { class: 'golist' }, [['runs/' + id + '.html', 'Every game of the ' + r.v.length]].concat(r.page ? [[r.page, 'All of ' + own(last(r.name)) + ' streaks and droughts']] : [], r.more || []).map(function (l) {
          return el('li', {}, [el('a', { href: (/^https:/.test(l[0]) ? '' : PRE) + l[0], text: l[1] })]); }))]);
      };
      $('#cmp-more').replaceChildren(el('section', {}, [el('h2', { text: x.name === y.name ? 'More on ' + x.name : 'More on both players' }), el('div', { class: 'twos' }, x.name === y.name && x.page === y.page ? [col(x, a)] : [col(x, a), col(y, b)])]));
    };
    // Both runs on one line of games: the first above it, the second below, each with its line to clear.
    var fly = function (x, y) {
      var NS = 'http://www.w3.org/2000/svg', W = 1000, H = 400, mid = H / 2, big = Math.max(x.v.length, y.v.length), top = Math.max.apply(null, x.v.concat(y.v, [x.t || 0])) * 1.04 || 1, s = document.createElementNS(NS, 'svg'), w = W / big, gap = Math.min(5, w * 0.16);
      s.setAttribute('viewBox', '0 0 ' + W + ' ' + H); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('role', 'img');
      s.setAttribute('aria-label', x.name + ', ' + x.v.length + ' games, above the line and ' + y.name + ', ' + y.v.length + ' games, below it, lined up by game number. The averages are in the table below.');
      var add = function (d, at) { var p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); for (var k in at) p.setAttribute(k, at[k]); s.append(p); };
      [[x, '#2563eb', -1], [y, '#c2410c', 1]].forEach(function (z) {
        add(z[0].v.map(function (v, i) { return 'M' + (i * w + gap / 2).toFixed(1) + ' ' + mid + 'V' + (mid + z[2] * Math.max(2, v / top * mid)).toFixed(1) + 'H' + ((i + 1) * w - gap / 2).toFixed(1) + 'V' + mid + 'Z'; }).join(''), { fill: z[1] });
      });
      var t = x.t / top * mid;
      if (x.t > 1) add('M0 ' + (mid - t) + 'H' + W + 'M0 ' + (mid + t) + 'H' + W, { stroke: '#1d1d1f', 'stroke-width': 1.3, 'stroke-dasharray': '6 4', 'vector-effect': 'non-scaling-stroke', fill: 'none' });
      add('M0 ' + mid + 'H' + W, { stroke: '#fff', 'stroke-width': 3, 'vector-effect': 'non-scaling-stroke' });
      var n = Math.min(x.v.length, y.v.length), short = x.v.length < y.v.length ? x : y;
      return el('figure', { class: 'chart fly' }, [el('div', { class: 'plot' }, [s]), el('figcaption', {}, [el('span', { class: 'lg' }, [el('span', {}, [el('i', { class: 'key' }), x.name]), el('span', {}, [el('i', { class: 'key c1' }), y.name]), x.t > 1 ? el('span', { text: 'Dashed line: ' + x.t + ' ' + x.unit }) : null]), el('span', { text: x.v.length === y.v.length ? 'Both are ' + n + ' games long' : short.name + ' stops at game ' + n + (short.open ? ', still going' : '') })])]);
    };
    $('#cmp-form').addEventListener('submit', function (e) { e.preventDefault(); tally('compare'); history.pushState(null, '', location.pathname + '?a=' + A.value + '&b=' + B.value); run2(); out.scrollIntoView({ block: 'start' }); });
    addEventListener('popstate', run2); run2();
  }

  // ---- the finder: the question goes to the site, the answer comes back (hoopsmatic-worker, src/streaks-src.js) ----
  var ff = $('#finder');
  if (ff) {
    var NAMES = { pts: ['point', 'points'], reb: ['rebound', 'rebounds'], ast: ['assist', 'assists'], stl: ['steal', 'steals'], blk: ['block', 'blocks'], min: ['minute', 'minutes'], tpa: ['three tried', 'threes tried'], tpm: ['three', 'threes'] };
    var found = $('#found'), fh = $('#f-head'), tg = $$('button[data-t]', ff), last = 0, KEYS = ['games', 'where', 'team', 'opp', 'from', 'to'], SHOW = 15, FIRST = 'c=pts.ge.30';
    var nums = $$('input', ff), optText = function (k) { return ff[k].options[ff[k].selectedIndex].textContent; };
    var ask = function () {   // the form as an address
      var p = new URLSearchParams(), c = nums.filter(function (i) { return i.value !== ''; }).map(function (i) { return i.name.slice(3) + '.' + i.name.slice(0, 2) + '.' + i.value; });
      if (c.length) p.set('c', c.join(','));
      KEYS.forEach(function (k) { var v = ff[k].value; if (v && !(k === 'games' && v === 'rs')) p.set(k, v); });
      tg.forEach(function (b) { if (b.getAttribute('aria-pressed') === 'true') p.set(b.dataset.t, '1'); });
      return p;
    };
    var fill = function (p) {  // an address into the form
      nums.forEach(function (i) { i.value = ''; });
      (p.get('c') || '').split(',').forEach(function (x) { var m = /^([a-z]{3})\.(ge|le)\.(\d{1,3})$/.exec(x), i = m && ff[m[2] + '_' + m[1]]; if (i) i.value = m[3]; });
      KEYS.forEach(function (k) { var v = p.get(k) || (k === 'games' ? 'rs' : ''); if ($$('option', ff[k]).some(function (o) { return o.value === v; })) ff[k].value = v; });
      tg.forEach(function (b) { b.setAttribute('aria-pressed', p.get(b.dataset.t) === '1'); });
    };
    var mark = function (x, short) { x = x.split('.'); return (short ? '' : 'at ' + (x[1] === 'ge' ? 'least ' : 'most ')) + x[2] + (short ? (x[1] === 'ge' ? '+ ' : ' or fewer ') : ' ') + NAMES[x[0]][!short && x[2] === '1' ? 0 : 1]; };
    var words = function (p) {
      var c = p.get('c').split(',').map(function (x) { return mark(x); }), g = p.get('games');
      return (c.length > 1 ? c.slice(0, -1).join(', ') + ' and ' + c[c.length - 1] : c[0]) + (p.get('where') ? (p.get('where') === 'home' ? ' at home' : ' on the road') : '') + (p.get('team') ? ' for the ' + optText('team') : '') + (p.get('opp') ? ' against the ' + optText('opp') : '') +
        (g === 'po' ? ', playoffs' : g === 'all' ? ', playoffs included' : '') + (p.get('from') && p.get('from') === p.get('to') ? ', ' + optText('from') : (p.get('from') ? ', from ' + optText('from') : '') + (p.get('to') ? ', through ' + optText('to') : ''));
    };
    // Everything in force, each with a tap to take it away: a mark left over from the last question must not hide.
    var inForce = function (p) {
      var c = (p.get('c') || '').split(',').filter(Boolean), all = c.map(function (x) { return [mark(x, true), function (q) { var r = c.filter(function (y) { return y !== x; }); if (r.length) q.set('c', r.join(',')); else q.delete('c'); }]; });
      KEYS.forEach(function (k) { if (p.get(k)) all.push([{ team: 'For the ', opp: 'Against the ', from: 'From ', to: 'Through ' }[k] ? { team: 'For the ', opp: 'Against the ', from: 'From ', to: 'Through ' }[k] + optText(k) : optText(k), function (q) { q.delete(k); }]); });
      tg.forEach(function (b) { if (p.get(b.dataset.t)) all.push([b.textContent, function (q) { q.delete(b.dataset.t); }]); });
      if (all.length < 2) return null;
      return el('p', { class: 'force' }, all.map(function (f) { var b = el('button', { type: 'button', 'aria-label': 'Take away: ' + f[0] }, [f[0], el('span', { 'aria-hidden': 'true', text: '\u00d7' })]); b.addEventListener('click', function () { var q = new URLSearchParams(p); f[1](q); start(q); }); return b; }));
    };
    var say = function (head, sum, p) { fh.replaceChildren.apply(fh, [el('h2', { text: head }), sum ? el('p', { class: 'sum', text: sum }) : null, p ? inForce(p) : null].filter(Boolean)); };
    var go = function () {
      var p = new URLSearchParams(location.search); if (!p.get('c')) p = new URLSearchParams(FIRST);
      fill(p); run3(ask());
    };
    var run3 = function (p) {
      var n = KEYS.filter(function (k) { return p.get(k) && k !== 'games'; }).length + nums.filter(function (i) { return i.value !== '' && i.closest('details'); }).length;
      $('#f-say').textContent = optText('games') + (n ? ', ' + n + ' more' : '');
      var on = p.toString() ? (p.get('c') || '').split(',').filter(Boolean).length + KEYS.filter(function (k) { return p.get(k); }).length + tg.filter(function (b) { return p.get(b.dataset.t); }).length : 0;
      $('#f-open').textContent = on ? 'Filters (' + on + ')' : 'Filters';
      var me = ++last, c = (p.get('c') || '').split(',').filter(Boolean);
      if (!c.length || c.length > 3) { say(c.length ? 'Three marks at most' : 'Type a mark to start', c.length ? 'Take one away.' : 'For example, 50 under Points.', c.length ? p : null); found.replaceChildren(); return; }
      found.classList.add('wait');
      if (!found.childElementCount) found.replaceChildren(el('p', { class: 'note', text: 'Going through every box score since 1946-47...' }));
      fetch('/api/streak-finder?' + p).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok || !d.rows) throw new Error(d.error || ''); return d; }); }).then(function (d) {
        if (me !== last) return;
        found.classList.remove('wait');
        var what = words(p), a = function (h, t, c) { return h ? el('a', { href: PRE + h, text: t, class: c || null }) : t; };
        var rows = d.rows.map(function (r, i) {
          var dates = r.from + ' to ' + (r.open ? 'now' : r.to);
          return el('tr', { class: r.open ? 'me' : null, hidden: i >= SHOW ? '' : null }, [el('td', { class: 'num dim', text: r.rank }), el('td', { class: 'p' }, [el('span', { class: 'pl' }, [face(r.face, 32), el('span', {}, [a(r.page ? 'players/' + r.page + '.html' : '', r.name), el('span', { class: 's only', text: dates }), el('span', { class: 's only bx' }, ['Box scores: ', a('games/' + r.first + '.html', 'first', 'box'), ' ', a('games/' + r.last + '.html', 'last', 'box')])])])]),
            el('td', { class: 'a num v', text: (r.cut ? 'at least ' : '') + r.n }), el('td', { class: 'x', text: dates }), el('td', { class: 'x' }, [clubs(r.teams, 22)]), el('td', { class: 'nw x' }, [a('games/' + r.first + '.html', 'First', 'box'), ' ', a('games/' + r.last + '.html', 'Last', 'box')])]);
        });
        var top = d.rows[0], tie = top && d.rows[1] && d.rows[1].n === top.n;
        say(top ? (tie ? 'Longest: ' + top.n + ' games' : top.name + ', ' + top.n + ' in a row') : 'Nobody did it two games in a row', 'Consecutive games with ' + what + '.', p);
        var more = rows.length > SHOW ? el('button', { type: 'button', text: 'Show ' + (rows.length - SHOW) + ' more' }) : null;
        if (more) more.addEventListener('click', function () { rows.forEach(function (r) { r.hidden = false; }); more.remove(); });
        found.replaceChildren.apply(found, rows.length ? [el('table', { class: 't' }, [el('thead', {}, [el('tr', {}, [el('th', { text: 'Rank' }), el('th', { text: 'Player' }), el('th', { class: 'a', text: 'Games' }), el('th', { class: 'x', text: 'Dates' }), el('th', { class: 'x', text: 'Team' }), el('th', { class: 'x', text: 'Box scores' })])]), el('tbody', {}, rows)]), more ? el('p', { class: 'acts' }, [more]) : null,
          el('p', { class: 'note', text: (d.total > rows.length ? 'The first ' + rows.length + ' of ' + d.total.toLocaleString('en-US') + ' runs of two games or more. ' : '') + 'Blue rows are still going. Games through ' + d.through + '.' })].filter(Boolean)
          : [el('p', { class: 'note', text: $('.force', fh) ? 'Take away one of the marks above, or lower a number.' : 'Lower the number.' })]);
        var at = 'https://hoopsmatic.com/streaks-droughts/finder.html?' + p;
        if (top) shareTo($('.sh'), 'Through ' + d.through + ': ' + (tie ? 'the longest NBA run of games with ' + what + ' is ' + top.n + '.' : top.name + ' has the longest NBA run of games with ' + what + ': ' + (top.cut ? 'at least ' : '') + top.n + '.'), at);
        else shareTo($('.sh'), 'Through ' + d.through + ': no NBA player has had two games in a row with ' + what + '.', at);
      }).catch(function (e) { if (me === last) { found.classList.remove('wait'); say('No answer yet'); found.replaceChildren(el('p', { class: 'sum', text: e.message || 'The finder did not answer. Try again in a minute.' })); } });
    };
    var cur = function () { return new URLSearchParams(location.search).toString() || new URLSearchParams(FIRST).toString(); };
    var start = function (p) { var q = p.toString(); if (q === cur()) return; if (p.get('c')) tally('finder'); history.pushState(null, '', location.pathname + (q ? '?' + q : '')); fill(p); run3(ask()); };
    var show = function () { if (fh.getBoundingClientRect().top > innerHeight * 0.6) fh.scrollIntoView({ block: 'start' }); };
    tg.forEach(function (b) { b.addEventListener('click', function () { b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') !== 'true'); start(ask()); }); });
    ff.addEventListener('change', function () { if (ff.checkValidity()) start(ask()); });
    ff.addEventListener('submit', function (e) { e.preventDefault(); start(ask()); panel(false, true); show(); });
    $('#f-clear').addEventListener('click', function () { start(new URLSearchParams()); ff.ge_pts.focus(); });
    $('#try').addEventListener('click', function (e) { var a = e.target.closest('a'); if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey) { e.preventDefault(); start(new URLSearchParams(a.search)); $('.finder').scrollIntoView({ block: 'start' }); } });
    // On a phone the filters are a panel over the page, shown and hidden (same as the Salary Finder).
    var phone = matchMedia('(max-width:900px)'), fo = $('#f-open'), back = $('#f-back'), isOpen = function () { return ff.classList.contains('open'); };
    // It hangs from the section row: #hm-sh on hoopsmatic.com (the site puts it in place of ours), nav.nav anywhere else.
    var under = function () { var n = $('#hm-sh') || $('nav.nav'), h = (n ? Math.max(0, n.getBoundingClientRect().bottom) : 0) + 'px'; ff.style.setProperty('--top', h); back.style.setProperty('--top', h); };
    addEventListener('scroll', function () { if (isOpen()) under(); }, { passive: true });
    var panel = function (on, focus) {
      if (on === isOpen() || (on && !phone.matches)) return;
      if (on) { under(); ff.setAttribute('role', 'dialog'); ff.setAttribute('aria-modal', 'true'); ff.setAttribute('aria-labelledby', 'f-title'); }
      else ['role', 'aria-modal', 'aria-labelledby'].forEach(function (k) { ff.removeAttribute(k); });
      ff.classList.toggle('open', on); fo.setAttribute('aria-expanded', on);
      if (focus) (on ? $('#f-close') : fo).focus({ preventScroll: true });
    };
    fo.addEventListener('click', function () { panel(true, true); });
    $('#f-close').addEventListener('click', function () { panel(false, true); });
    back.addEventListener('click', function () { panel(false, true); });
    back.addEventListener('touchmove', function (e) { e.preventDefault(); }, { passive: false });
    phone.addEventListener('change', function () { if (!phone.matches) panel(false); });
    document.addEventListener('keydown', function (e) {
      if (!isOpen()) return;
      if (e.key === 'Escape') { e.preventDefault(); panel(false, true); return; }
      if (e.key !== 'Tab') return;
      var all = $$('button,input,select,summary', ff).filter(function (x) { return x.offsetParent; }), a = document.activeElement, end = e.shiftKey ? all[0] : all[all.length - 1];
      if (a === end || !ff.contains(a)) { e.preventDefault(); (e.shiftKey ? all[all.length - 1] : all[0]).focus(); }
    });
    addEventListener('popstate', go); go();
    if (!new URLSearchParams(location.search).get('c')) panel(true);
  }
})();
