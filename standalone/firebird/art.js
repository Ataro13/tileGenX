'use strict';
/* All characters are cut-out rigs baked into frames. See docs/PIXEL_ART_GUIDE.md */
const C = {
  o: '#110b1d', '1': '#f1f6ff', '2': '#a9b8d6', '3': '#5d678f', g: '#ffcf57', G: '#a86c2b',
  s: '#f0b98e', S: '#c27c65', h: '#c9843f', H: '#8a5228', e: '#221430',
  r: '#d8334a', R: '#86203f', q: '#ff715a', p: '#3b3563', P: '#282349',
  m: '#8d97b3', n: '#656d8f', N: '#474c6d', w: '#ffffff', x: '#ff4d5e',
  v: '#6f8f4a', V: '#47663a', u: '#9dbb5f', y: '#ffe46b', k: '#2f4a36'
};
const LIGHT = { r: 'q', '2': '1', '3': '2', p: '3', m: '1', n: 'm', v: 'u', V: 'v', g: 'y' };
const DARK = { r: 'R', q: 'r', '1': '2', '2': '3', p: 'P', m: 'n', n: 'N', v: 'V', V: 'k', g: 'G', s: 'S', h: 'H' };

function Part() { this.px = new Map(); }
Part.prototype.set = function (x, y, c) { this.px.set(Math.round(x) + ',' + Math.round(y), c); return this; };
Part.prototype.map = function (rows, x, y) {
  rows.forEach((row, j) => [...row].forEach((c, i) => { if (c !== '.') this.set(x + i, y + j, c); }));
  return this;
};
Part.prototype.rect = function (x, y, w, h, c) {
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c);
  return this;
};
Part.prototype.line = function (x0, y0, x1, y1, w, c) {
  const n = Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))) || 1;
  for (let k = 0; k <= n; k++)
    this.rect(Math.round(x0 + (x1 - x0) * k / n - (w - 1) / 2), Math.round(y0 + (y1 - y0) * k / n - (w - 1) / 2), w, w, c);
  return this;
};
Part.prototype.disc = function (cx, cy, rx, ry, c) {
  for (let y = Math.floor(cy - ry); y <= cy + ry; y++)
    for (let x = Math.floor(cx - rx); x <= cx + rx; x++)
      if (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1) this.set(x, y, c);
  return this;
};
/** draws a part with its own 1px outline; `shade` lights the top edge and darkens the bottom one */
function stamp(g, part, shade = true, outline = true) {
  const has = (x, y) => part.px.has(x + ',' + y);
  if (outline) {
    g.fillStyle = C.o;
    for (const k of part.px.keys()) {
      const [x, y] = k.split(',').map(Number);
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (!has(x + dx, y + dy)) g.fillRect(x + dx, y + dy, 1, 1);
    }
  }
  for (const [k, c] of part.px) {
    const [x, y] = k.split(',').map(Number);
    g.fillStyle = C[shade ? (!has(x, y - 1) && LIGHT[c]) || (!has(x, y + 1) && DARK[c]) || c : c];
    g.fillRect(x, y, 1, 1);
  }
}
function canvas(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  if (draw) draw(c.getContext('2d'));
  return c;
}
function mirrored(src) { return canvas(src.width, src.height, g => { g.translate(src.width, 0); g.scale(-1, 1); g.drawImage(src, 0, 0); }); }
function whitened(src) {
  return canvas(src.width, src.height, g => {
    g.drawImage(src, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = '#fff'; g.fillRect(0, 0, src.width, src.height);
  });
}

/* ================= витязь ================= */
const HERO_W = 72, HERO_H = 64, HX = 32, HY = 56; // frame and feet anchor, facing right
const HEAD = [
  '......g.....',
  '......G.....',
  '.....212....',
  '....21122...',
  '...2112222..',
  '..GgggggggG.',
  '..33sssss2..',
  '..3ssseses..',
  '..3hssss2s..',
  '..33hhhhhh..',
  '...3hhhhh...'];

function cape(g, x, y, c) {
  const p = new Part(), n = Math.hypot(c.vx, c.vy) || 1, ux = c.vx / n, uy = c.vy / n;
  const len = c.len * n;
  for (let d = 0; d <= len; d += 0.5) {
    const k = d / len, half = 2.5 + 3 * k, sway = Math.sin(c.wave - k * 4) * c.amp * k;
    const cx = x + ux * d - uy * sway, cy = y + uy * d + ux * sway;
    for (let u = -1; u <= 1.001; u += 0.5 / half) {
      if (k > 0.82 && Math.floor((u + 1) * 2.4) % 2) continue;
      const fold = Math.sin(u * 4 + c.wave - k * 3);
      p.set(cx - uy * u * half, cy + ux * u * half, fold > 0.75 ? 'q' : fold < -0.4 ? 'R' : 'r');
    }
  }
  stamp(g, p, false);
}
function shield(g, x, y) {
  stamp(g, new Part().disc(x, y, 5.5, 7, 'r'));
  stamp(g, new Part().disc(x, y, 2, 2, 'g').set(x, y - 5, 'g').set(x, y + 5, 'g').set(x - 4, y, 'g').set(x + 4, y, 'g'), true, false);
}
function sword(g, hx, hy, a) {
  const c = Math.cos(a), s = Math.sin(a);
  stamp(g, new Part().line(hx + c * 3, hy + s * 3, hx + c * 15, hy + s * 15, 2, '2').line(hx + c * 4, hy + s * 4, hx + c * 14, hy + s * 14, 1, '1').set(hx + c * 16, hy + s * 16, '1'), false);
  stamp(g, new Part().line(hx - s * 3 + c * 2, hy + c * 3 + s * 2, hx + s * 3 + c * 2, hy - c * 3 + s * 2, 1, 'g').line(hx - c * 2, hy - s * 2, hx + c, hy + s, 2, 'G'), false);
}
function smear(g, cx, cy, from, to, alpha) {
  const p = new Part();
  for (let i = 0; i <= 60; i++) {
    const k = i / 60, a = from + (to - from) * k;
    for (let r = 21 - 9 * k; r <= 22; r += 0.5) p.set(cx + Math.cos(a) * r, cy + Math.sin(a) * r, r > 20 ? 'w' : r > 16 ? '1' : '2');
  }
  g.globalAlpha = alpha; stamp(g, p, false, false); g.globalAlpha = 1;
}
function leg(g, hipX, hipY, footX, footY, far) {
  const kx = (hipX + footX) / 2 + (footY < HY - 2 ? 2 : 1), ky = (hipY + footY) / 2;
  stamp(g, new Part().line(hipX, hipY, kx, ky, 3, far ? 'P' : 'p').line(kx, ky, footX, footY - 3, 3, far ? 'P' : 'p'));
  stamp(g, new Part().rect(Math.round(footX) - 1, Math.round(footY) - 4, 3, 4, far ? 'R' : 'r').rect(Math.round(footX) + 2, Math.round(footY) - 2, 2, 2, far ? 'R' : 'r'));
}
/** pose: {bob, lean, near:[dx,dy], far:[dx,dy], hand:[dx,dy], swordA, cape, block, trail} */
function drawHero(g, p) {
  const bob = p.bob || 0, lean = p.lean || 0;
  const hipY = HY - 11 + bob, ty = hipY - 11, tx = HX + lean;
  cape(g, tx - 2, ty + 2, p.cape);
  if (!p.block) shield(g, tx - 5, ty + 6);
  leg(g, HX + 1, hipY, HX + p.far[0], HY + p.far[1], true);
  leg(g, HX - 1, hipY, HX + p.near[0], HY + p.near[1], false);
  // chainmail shirt with a red hem and a golden belt
  const torso = new Part().map(['.2222..', '222222.', '2222222', '2222222', '222222.', '222222.', 'GggggG.', 'rrrrrr.', 'rrrrrrr'], tx - 4, ty);
  for (let j = 1; j < 6; j++) for (let i = -3; i < 2; i++) if ((i + j) % 2) torso.set(tx + i, ty + j, '3');
  stamp(g, torso);
  stamp(g, new Part().map(HEAD, tx - 6, ty - 11), false);
  const sx = tx + 1, sy = ty + 2, hx = tx + p.hand[0], hy = ty + p.hand[1];
  if (p.swordA !== null) sword(g, hx, hy, p.swordA);
  stamp(g, new Part().line(sx, sy, (sx + hx) / 2, (sy + hy) / 2 + 1, 3, '2').line((sx + hx) / 2, (sy + hy) / 2 + 1, hx, hy, 2, '3'));
  stamp(g, new Part().rect(hx - 1, hy - 1, 3, 3, 'G'));
  if (p.block) shield(g, tx + 7, ty + 5);
  if (p.trail) smear(g, tx, ty + 4, p.trail[0], p.trail[1], p.trail[2]);
}
const REST = { near: [-2, 0], far: [3, 0], hand: [5, 7], swordA: 0.9 };
const rad = d => d * Math.PI / 180;
const HERO_ANIMS = {
  idle: [0, 0, 1, 1].map((b, i) => ({ ...REST, bob: b, cape: { vx: -0.45, vy: 1, len: 13, wave: i * 1.57, amp: 1 } })),
  run: Array.from({ length: 8 }, (_, i) => {
    const t = i / 8 * Math.PI * 2, c = Math.cos(t), s = Math.sin(t);
    return {
      bob: [1, 0, -1, 0, 1, 0, -1, 0][i], lean: 2,
      near: [Math.round(c * 7), -Math.round(Math.max(0, -s) * 5)], far: [Math.round(-c * 7), -Math.round(Math.max(0, s) * 5)],
      hand: [4 - Math.round(c * 3), 7], swordA: 0.55 + c * 0.25, cape: { vx: -1, vy: 0.3, len: 15, wave: t * 2, amp: 2.5 }
    };
  }),
  jump: [{ lean: 1, near: [3, -5], far: [-4, -2], hand: [6, 4], swordA: -0.3, cape: { vx: -0.7, vy: 0.8, len: 15, wave: 1, amp: 2 } }],
  fall: [0, 1].map(i => ({ near: [4, -2], far: [-3, -4], hand: [7, 3], swordA: -0.6, cape: { vx: -0.6, vy: -0.7, len: 13, wave: i * 3, amp: 2 } })),
  block: [{ bob: 1, near: [-4, 0], far: [5, 0], hand: [-1, 8], swordA: 1.9, block: true, cape: { vx: -0.5, vy: 1, len: 12, wave: 0, amp: 1 } }],
  hurt: [{ lean: -3, near: [1, -2], far: [-4, 0], hand: [-2, 3], swordA: -2.2, cape: { vx: 0.4, vy: 1, len: 12, wave: 2, amp: 2 } }]
};
// two sword swings: wind-up, strike, follow-through, recover
for (const [name, dir] of [['attack1', 1], ['attack2', -1]]) {
  const angles = dir > 0 ? [-120, -150, 25, 75, 40] : [110, 140, -35, -85, -40];
  HERO_ANIMS[name] = angles.map((deg, i) => ({
    bob: [0, 1, 1, 1, 0][i], lean: [-1, -2, 4, 3, 1][i], near: [i < 2 ? -3 : -6, 0], far: [i < 2 ? 3 : 7, 0],
    hand: [Math.round(Math.cos(rad(deg)) * 6) + 1, Math.round(Math.sin(rad(deg)) * 5) + 4], swordA: rad(deg),
    trail: i === 2 ? [rad(angles[1]), rad(angles[2] + 10 * dir), 0.95] : i === 3 ? [rad(angles[2] - 40 * dir), rad(angles[3]), 0.55] : null,
    cape: { vx: i < 2 ? -0.5 : -1, vy: i < 2 ? 0.9 : 0.3, len: 14, wave: i * 1.5, amp: 2.5 }
  }));
}
function drawRoll(g, i) {
  const a = i / 6 * Math.PI * 2, cx = HX, cy = HY - 10;
  const at = (ang, r) => [cx + Math.sin(ang) * r, cy - Math.cos(ang) * r];
  cape(g, cx - 5, cy - 2, { vx: -1.2, vy: -0.1, len: 13, wave: i * 1.9, amp: 3 });
  stamp(g, new Part().disc(cx, cy, 8, 8, '3'));
  const s = at(a - 1.9, 4); shield(g, Math.round(s[0]), Math.round(s[1]));
  const leg1 = at(a + Math.PI, 6), boot = at(a + Math.PI - 0.6, 9);
  stamp(g, new Part().line(leg1[0], leg1[1], boot[0], boot[1], 3, 'r'));
  const h = at(a + 0.5, 5);
  stamp(g, new Part().disc(h[0], h[1], 5, 5, '2').disc(h[0], h[1] + 2, 3, 2, 's'));
  const tip = at(a + 0.2, 10); stamp(g, new Part().rect(tip[0] - 1, tip[1] - 1, 2, 2, 'g'), false);
}
function bakeHero() {
  const out = {};
  for (const [name, poses] of Object.entries(HERO_ANIMS)) out[name] = poses.map(p => canvas(HERO_W, HERO_H, g => drawHero(g, p)));
  out.roll = [0, 1, 2, 3, 4, 5].map(i => canvas(HERO_W, HERO_H, g => drawRoll(g, i)));
  return out;
}

/* ================= волк (48x32, feet y=29, faces right) ================= */
function drawWolf(g, i) { // 0-3 gallop, 4 crouch, 5 leap
  const crouch = i === 4 ? 4 : i < 4 ? i % 2 : -2, y = 15 + crouch, headY = i === 4 ? y + 1 : y - 5;
  const strides = [[[6, 0], [-6, 0]], [[1, -3], [-1, 0]], [[-6, 0], [6, 0]], [[-1, 0], [1, -3]], [[3, 0], [-3, 0]], [[9, -5], [-9, -3]]][i];
  const paw = (hip, s, c) => stamp(g, new Part().line(hip, y + 3, hip + s[0] / 2 + 1, y + 8, 3, c).line(hip + s[0] / 2 + 1, y + 8, hip + s[0], 28 + s[1] + (i === 5 ? -3 : 0), 2, c));
  paw(17, strides[1], 'N'); paw(31, strides[0], 'N');
  stamp(g, new Part().line(13, y, 4, y - 4 + (i % 2) * 2, 4, 'n').line(4, y - 4 + (i % 2) * 2, 2, y - 3, 2, 'm'));
  stamp(g, new Part().disc(22, y + 1, 11, 6, 'n').disc(29, y, 8, 7, 'n').disc(27, y + 3, 6, 3, 'm'));
  paw(14, strides[0], 'n'); paw(28, strides[1], 'n');
  stamp(g, new Part().disc(36, headY, 6, 5.5, 'n').rect(39, headY, 7, 4, 'm').line(33, headY - 3, 32, headY - 9, 3, 'n').line(38, headY - 4, 39, headY - 8, 2, 'n'));
  stamp(g, new Part().rect(38, headY - 2, 2, 2, 'x').rect(45, headY, 2, 2, 'e').set(41, headY + 4, 'w').set(44, headY + 4, 'w'), false, false);
  if (i >= 4) stamp(g, new Part().rect(40, headY + 4, 5, 2, 'R').set(41, headY + 4, 'w').set(43, headY + 4, 'w'), false);
}
/* ================= кикимора (40x40, feet y=38, faces right) ================= */
function drawKikimora(g, i) { // 0-1 idle, 2 wind-up, 3 throw
  const b = i === 1 ? 1 : 0;
  stamp(g, new Part().line(16, 30, 13, 37, 2, 'V').line(22, 30, 25, 37, 2, 'V').rect(11, 36, 4, 2, 'V').rect(24, 36, 5, 2, 'V'));
  stamp(g, new Part().disc(18, 24 + b, 9, 9, 'k').line(12, 30, 9, 34, 3, 'k').line(23, 30, 27, 33, 3, 'k').line(18, 30, 18, 35, 3, 'k'));
  stamp(g, new Part().disc(21, 15 + b, 7, 6.5, 'v').line(27, 16 + b, 30, 18 + b, 2, 'v'));
  const hair = new Part().disc(19, 10 + b, 8, 5, 'V').line(13, 11 + b, 8, 25 + b, 3, 'V').line(16, 12 + b, 13, 27 + b, 2, 'V').line(23, 8 + b, 29, 12 + b, 2, 'V').line(17, 6 + b, 14, 2 + b, 1, 'V').line(22, 6 + b, 25, 3 + b, 1, 'V');
  stamp(g, hair);
  stamp(g, new Part().rect(21, 13 + b, 3, 3, 'y').rect(26, 13 + b, 2, 3, 'y').set(22, 14 + b, 'e').set(26, 14 + b, 'e').rect(23, 19 + b, 5, 1, 'e').set(24, 20 + b, 'w'), false, false);
  const hand = i === 2 ? [9, 9] : i === 3 ? [34, 19] : [29, 27 + b];
  stamp(g, new Part().line(20, 23 + b, hand[0], hand[1], 2, 'v').rect(hand[0] - 1, hand[1] - 1, 3, 3, 'u'));
  if (i === 2) stamp(g, new Part().disc(hand[0], hand[1] - 3, 3, 3, 'u'));
}
