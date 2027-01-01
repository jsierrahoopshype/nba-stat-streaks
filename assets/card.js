// Copyright (c) 2026-2027 Jorge Sierra / HoopsMatic.com. All rights reserved.
// Draws the picture people post, in the HoopsMatic card style. Loaded only when someone asks for one.
const load = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });
const B = '/market-value/fonts/poppins-';
let fonts;
const loadFonts = () => fonts ||= Promise.all([['500', 'latin'], ['700', 'latin'], ['500', 'latin-ext'], ['700', 'latin-ext']].map(([w, u]) =>
  new FontFace('PoppinsCard', `url(${B}${u}-${w}-normal.woff2)`, { weight: w, unicodeRange: u === 'latin' ? 'U+0000-00FF,U+2000-206F,U+20AC,U+2212' : 'U+0100-02BA,U+1E00-1EFF' }).load().then((f) => document.fonts.add(f))));

// c: {name, face, big, label, line, day}
export async function draw(c, W, H) {
  await loadFonts().catch(() => {});
  if (c.vs) return versus(c, W, H);
  const pic = c.face ? await load('/img/nba-headshots/players/headshots/face-fill-320/' + c.face + '.webp') : null;
  const canvas = Object.assign(document.createElement('canvas'), { width: W, height: H }), x = canvas.getContext('2d');
  const font = (s, w = 700) => { x.font = `${w} ${s}px PoppinsCard, sans-serif`; };
  const glow = (cx, cy, r, col) => { const g = x.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, col); g.addColorStop(1, col + '00'); x.fillStyle = g; x.fillRect(0, 0, W, H); };
  x.fillStyle = '#14102b'; x.fillRect(0, 0, W, H); glow(0, 0, W * 0.75, '#4c1d95'); glow(W, H, W * 0.7, '#9d174d');
  const fit = (t, cx, y, max, size, w = 700, min = 24) => { font(size, w); while (size > min && x.measureText(t).width > max) font(--size, w); x.fillText(t, cx, y); return size; };
  const wrap = (t, max) => { const out = []; let l = ''; for (const w of t.split(' ')) { if (x.measureText(l + ' ' + w).width > max && l) { out.push(l); l = w; } else l = l ? l + ' ' + w : w; } return out.concat(l); };
  const M = 60, foot = H - 52, top = M, h = foot - 56 - top, wide = W > H * 1.3 && pic;
  x.fillStyle = '#fff'; x.textAlign = 'left'; font(32); x.fillText('hoopsmatic.com/streaks-droughts', M, foot);
  x.textAlign = 'right'; x.fillStyle = '#d6ccff'; font(28, 500); x.fillText(c.day, W - M, foot); x.textAlign = 'center';
  x.beginPath(); x.roundRect(M, top, W - 2 * M, h, 28); x.fillStyle = '#ffffff14'; x.fill(); x.lineWidth = 2; x.strokeStyle = '#ffffff2b'; x.stroke();
  const R = wide ? W * 0.67 : W / 2, room = wide ? W * 0.5 : W - 2 * M - 80, d = pic ? (wide ? Math.min(h * 0.72, W * 0.3) : Math.min(h * 0.32, W * 0.48)) : 0;
  font(36, 500); const lines = wrap(c.line, room).slice(0, 4), lh = 50, need = 90 + 220 + 70 + lines.length * lh + 20 + (wide ? 0 : d && d + 40);
  let y = top + Math.max(20, (h - need) / 2);
  if (d) { const cx = wide ? W * 0.24 : W / 2, cy = wide ? top + h / 2 : y + d / 2; x.save(); x.beginPath(); x.arc(cx, cy, d / 2, 0, 7); x.fillStyle = '#ececf1'; x.fill(); x.clip(); x.drawImage(pic, cx - d / 2, cy - d / 2, d, d); x.restore(); if (!wide) y += d + 40; }
  x.fillStyle = '#fff'; fit(c.name, R, y + 62, room, 68); y += 90;
  const g = x.createLinearGradient(0, y + 30, 0, y + 200); g.addColorStop(0, '#f9a8d4'); g.addColorStop(1, '#c4b5fd'); x.fillStyle = g; fit(c.big, R, y + 190, room, 220); y += 220;
  x.fillStyle = '#fff'; fit(c.label, R, y + 42, room, 46); y += 70;
  x.fillStyle = '#d6ccff'; font(36, 500); lines.forEach((l, i) => x.fillText(l, R, y + 44 + i * lh));
  return new Promise((ok, no) => canvas.toBlob((b) => b ? ok(b) : no(new Error('no image')), 'image/png'));
}

// c: {vs: [{name, face, big}, {...}], label, line, day}: two runs side by side
async function versus(c, W, H) {
  const pics = await Promise.all(c.vs.map((p) => p.face ? load('/img/nba-headshots/players/headshots/face-fill-320/' + p.face + '.webp') : null));
  const canvas = Object.assign(document.createElement('canvas'), { width: W, height: H }), x = canvas.getContext('2d');
  const font = (s, w = 700) => { x.font = `${w} ${s}px PoppinsCard, sans-serif`; };
  const glow = (cx, cy, r, col) => { const g = x.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, col); g.addColorStop(1, col + '00'); x.fillStyle = g; x.fillRect(0, 0, W, H); };
  const fit = (t, cx, y, max, size, w = 700, min = 22) => { font(size, w); while (size > min && x.measureText(t).width > max) font(--size, w); x.fillText(t, cx, y); };
  x.fillStyle = '#14102b'; x.fillRect(0, 0, W, H); glow(0, 0, W * 0.75, '#4c1d95'); glow(W, H, W * 0.7, '#9d174d');
  const M = 60, foot = H - 52, h = foot - 56 - M, col = (W - 2 * M) / 2, d = Math.min(col * 0.66, h * 0.36);
  x.fillStyle = '#fff'; x.textAlign = 'left'; font(32); x.fillText('hoopsmatic.com/streaks-droughts', M, foot);
  x.textAlign = 'right'; x.fillStyle = '#d6ccff'; fit(c.day, W - M, foot, W - 2 * M - 600, 28, 500, 18); x.textAlign = 'center';
  x.beginPath(); x.roundRect(M, M, W - 2 * M, h, 28); x.fillStyle = '#ffffff14'; x.fill(); x.lineWidth = 2; x.strokeStyle = '#ffffff2b'; x.stroke();
  const big = Math.min(210, col * 0.5), need = d + 30 + 60 + big + 110, y0 = M + Math.max(24, (h - need) / 2);
  c.vs.forEach((p, i) => {
    const cx = M + col * (i + 0.5); let y = y0;
    if (pics[i]) { x.save(); x.beginPath(); x.arc(cx, y + d / 2, d / 2, 0, 7); x.fillStyle = '#ececf1'; x.fill(); x.clip(); x.drawImage(pics[i], cx - d / 2, y, d, d); x.restore(); }
    y += d + 30; x.fillStyle = '#fff'; fit(p.name, cx, y + 44, col - 50, 48); y += 60;
    const g = x.createLinearGradient(0, y, 0, y + big); g.addColorStop(0, i ? '#fdba74' : '#f9a8d4'); g.addColorStop(1, i ? '#fb7185' : '#c4b5fd'); x.fillStyle = g; fit(p.big, cx, y + big * 0.86, col - 40, big);
  });
  x.fillStyle = '#d6ccff'; font(34, 600); x.fillText('vs.', W / 2, y0 + d / 2 + 12);
  x.fillStyle = '#fff'; fit(c.label, W / 2, y0 + need - 62, W - 2 * M - 80, 42);
  x.fillStyle = '#d6ccff'; fit(c.line, W / 2, y0 + need - 12, W - 2 * M - 80, 32, 500, 20);
  return new Promise((ok, no) => canvas.toBlob((b) => b ? ok(b) : no(new Error('no image')), 'image/png'));
}
