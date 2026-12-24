'use strict';
/* «Перо Жар-птицы»: platformer MVP, first section. */
const cv = document.getElementById('game'), ctx = cv.getContext('2d');
const W = cv.width, H = cv.height, T = 16, COLS = 210, ROWS = 14, CAMY = ROWS * T - H;
const FOREST = 84 * T;

/* ---------- assets ---------- */
const img = {};
const loading = Promise.all(['sky', 'izba', 'oak', 'birch'].map(n => new Promise((res, rej) => {
  const i = new Image(); i.onload = res; i.onerror = () => rej(new Error(n)); i.src = `assets/${n}.png`; img[n] = i;
})));
const HERO = bakeHero();
const HERO_L = Object.fromEntries(Object.entries(HERO).map(([k, v]) => [k, v.map(mirrored)]));
const HERO_WHITE = new Map();
const bake = (n, w, h, fn) => Array.from({ length: n }, (_, i) => canvas(w, h, g => fn(g, i)));
const ART = { wolf: bake(6, 48, 32, drawWolf), kikimora: bake(4, 40, 40, drawKikimora) };
for (const k of Object.keys(ART)) { ART[k + 'L'] = ART[k].map(mirrored); ART[k + 'W'] = ART[k].map(whitened); ART[k + 'WL'] = ART[k + 'W'].map(mirrored); }

/* ---------- level ---------- */
const GROUND = 11;
const level = Array.from({ length: ROWS }, () => Array(COLS).fill(' '));
function box(x, y, w, h, c = '#') { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) level[j][i] = c; }
box(0, GROUND, COLS, ROWS - GROUND);
const PITS = [[36, 39], [58, 62], [100, 104], [118, 132], [150, 154], [170, 184]];
for (const [a, b] of PITS) box(a, GROUND, b - a, ROWS - GROUND, ' ');
box(50, 10, 3, 1); box(53, 9, 4, 2);
box(92, 10, 2, 1); box(94, 9, 4, 2);
box(140, 10, 3, 1); box(143, 9, 3, 2); box(160, 9, 5, 2);
for (const [x, y, w] of [[27, 8, 5], [44, 8, 4], [66, 8, 4], [71, 6, 4], [109, 8, 4], [119, 10, 3], [124, 9, 3], [128, 8, 3],
  [146, 7, 4], [171, 10, 3], [176, 8, 3], [181, 9, 3]]) box(x, y, w, 1, '=');
for (const [x, w] of [[112, 3], [156, 3]]) box(x, GROUND - 1, w, 1, '^');

const BERRIES = [[20, 9], [28, 6], [29, 6], [30, 6], [37, 8], [45, 6], [54, 7], [60, 8], [67, 6], [72, 4], [73, 4], [95, 7], [102, 8],
  [110, 6], [113, 7], [120, 8], [125, 7], [129, 6], [147, 5], [148, 5], [152, 8], [157, 7], [162, 7], [177, 6], [190, 9]];
const WOLVES = [31, 47, 74, 90, 108, 136, 138, 166, 188];
const WITCHES = [[55, 9], [115, 11], [163, 9], [194, 11]];
const FIRES = [6, 82, 135];
const SIGNS = [[11, 'A / D — идти\nПробел — прыжок, в воздухе ещё раз'], [24, 'J или левая кнопка мыши — меч\nДва удара подряд — серия'],
  [42, 'Shift или K — перекат сквозь врага'], [51, 'L или правая кнопка — щит\nКомья кикиморы отлетают обратно'],
  [86, 'Дремучий лес. Перо гаснет в темноте.\nОгоньки и победы возвращают свет.']];
const GOAL = 200 * T;
const LIGHTS = [[88, 9], [99, 8], [106, 9], [121, 7], [134, 9], [144, 6], [158, 6], [173, 8], [186, 9], [196, 9]];

/* ---------- sound: effects and a gusli-like tune ---------- */
let audio = null, muted = false, musicNext = 0, noteIndex = 0;
function ac() { audio = audio || new AudioContext(); if (audio.state === 'suspended') audio.resume(); return audio; }
function tone(f, to, dur, type = 'square', vol = 0.04, at = 0) {
  if (muted) return;
  try {
    const a = ac(), o = a.createOscillator(), g = a.createGain(), t = at || a.currentTime;
    o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    o.connect(g).connect(a.destination); o.start(t); o.stop(t + dur);
  } catch { muted = true; }
}
const TUNE = [220, 0, 330, 262, 294, 0, 262, 247, 220, 0, 330, 392, 440, 0, 392, 330, 294, 0, 349, 294, 262, 0, 247, 262, 220, 165, 220, 0, 0, 0, 0, 0];
function music() {
  if (muted || !audio || S.mode !== 'play') return;
  if (musicNext < audio.currentTime) musicNext = audio.currentTime + 0.05;
  while (musicNext < audio.currentTime + 0.3) {
    const f = TUNE[noteIndex % TUNE.length];
    if (f) { tone(f * 2, f * 2, 0.5, 'triangle', 0.028, musicNext); tone(f * 4.01, f * 4, 0.12, 'sine', 0.008, musicNext); }
    if (noteIndex % 8 === 0) tone(f / 2 || 110, f / 2 || 110, 1.6, 'sine', 0.05, musicNext);
    noteIndex++; musicNext += 0.24;
  }
}

/* ---------- state ---------- */
const SAVE = 'firebird-save';
const load = () => { try { return JSON.parse(localStorage.getItem(SAVE)); } catch { return null; } };
let S, P, enemies, shots, bits, cam = 0;
function newState() { return { mode: 'menu', time: 0, check: 6, berries: [], lights: [], kills: 0, shake: 0, freeze: 0, note: '', noteT: 0 }; }
function save() { try { localStorage.setItem(SAVE, JSON.stringify({ check: S.check, berries: S.berries, lights: S.lights, kills: S.kills })); } catch { /* storage may be blocked */ } }
function makeEnemies() {
  return [
    ...WOLVES.map(c => ({ type: 'wolf', x: c * T, y: GROUND * T, home: c * T, hp: 3, dir: -1, state: 'walk', t: 0, hit: 0, vy: 0, vx: 0 })),
    ...WITCHES.map(([c, row]) => ({ type: 'kikimora', x: c * T + 8, y: row * T, hp: 2, dir: -1, state: 'idle', t: 1.5, hit: 0 }))
  ].filter(e => e.x > S.check * T + 100);
}
function respawn() {
  P = { x: S.check * T, y: GROUND * T, vx: 0, vy: 0, dir: 1, ground: true, coyote: 0, buffer: 0, air: 1, anim: 'idle', t: 0, hp: 5, inv: 1,
    light: 100, attack: 0, combo: 0, queued: false, roll: 0, rollCd: 0, hurt: 0, block: false, drop: 0, safe: S.check * T, dead: 0 };
  enemies = makeEnemies(); shots = []; bits = [];
  cam = Math.max(0, P.x - W / 2);
}
function startGame(resume) {
  S = newState(); const data = resume && load();
  if (data) Object.assign(S, data);
  S.mode = 'play'; respawn(); ac();
}
S = newState(); respawn();

function burst(x, y, colors, n) {
  for (let i = 0; i < n; i++) bits.push({ x, y, vx: (Math.random() - 0.5) * 130, vy: -Math.random() * 110, t: 0.25 + Math.random() * 0.3, c: colors[i % colors.length] });
}
function toast(text) { S.note = text; S.noteT = 2.5; }

/* ---------- input ---------- */
const keys = new Set();
let pad = { x: 0, jump: false, attack: false, roll: false, block: false, start: false, down: false }, mouseBlock = false;
const held = (...codes) => codes.some(c => keys.has(c));
const press = {
  jump() { P.buffer = 0.12; },
  attack() {
    if (P.roll > 0 || P.hurt > 0 || P.dead) return;
    if (P.attack > 0) { if (P.attack < 0.2) P.queued = true; return; }
    swing(0);
  },
  roll() {
    if (P.roll > 0 || P.rollCd > 0 || !P.ground || P.hurt > 0 || P.dead) return;
    const d = (held('KeyD', 'ArrowRight') || pad.x > 0.3 ? 1 : 0) - (held('KeyA', 'ArrowLeft') || pad.x < -0.3 ? 1 : 0);
    if (d) P.dir = d;
    P.roll = 0.36; P.rollCd = 0.6; P.attack = 0; tone(180, 360, 0.16, 'sine', 0.05);
  }
};
function swing(combo) {
  P.combo = combo; P.attack = 0.3; P.queued = false; P.struck = new Set();
  tone(combo ? 700 : 900, 220, 0.1, 'triangle', 0.04);
}
function confirm() {
  if (S.mode === 'menu') startGame(!!load());
  else if (S.mode === 'pause') S.mode = 'play';
  else if (S.mode === 'win') { try { localStorage.removeItem(SAVE); } catch { /* ignore */ } S = newState(); respawn(); }
}
addEventListener('keydown', e => {
  if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
  if (e.repeat) return;
  keys.add(e.code);
  if (e.code === 'KeyM') { muted = !muted; return; }
  if (S.mode === 'menu' && e.code === 'KeyN') { startGame(false); return; }
  if (S.mode !== 'play') { if (['Space', 'Enter', 'Escape', 'KeyP'].includes(e.code)) confirm(); return; }
  if (['Space', 'KeyW', 'ArrowUp'].includes(e.code)) press.jump();
  if (e.code === 'KeyJ') press.attack();
  if (['KeyK', 'ShiftLeft', 'ShiftRight'].includes(e.code)) press.roll();
  if (['Escape', 'KeyP'].includes(e.code)) S.mode = 'pause';
});
addEventListener('keyup', e => keys.delete(e.code));
addEventListener('blur', () => { keys.clear(); mouseBlock = false; if (S.mode === 'play') S.mode = 'pause'; });
document.getElementById('stage').addEventListener('pointerdown', e => {
  e.preventDefault(); window.focus(); ac();
  if (S.mode !== 'play') { confirm(); return; }
  if (e.button === 0) press.attack();
  if (e.button === 2) mouseBlock = true;
});
addEventListener('pointerup', e => { if (e.button === 2) mouseBlock = false; });
addEventListener('contextmenu', e => e.preventDefault());
function pollPad() {
  const g = [...(navigator.getGamepads?.() || [])].find(Boolean);
  if (!g) return;
  const b = i => !!g.buttons[i]?.pressed;
  const next = { x: Math.abs(g.axes[0]) > 0.25 ? g.axes[0] : b(15) ? 1 : b(14) ? -1 : 0, jump: b(0), attack: b(2), roll: b(1), block: b(4) || b(5), start: b(9), down: g.axes[1] > 0.6 || b(13) };
  if (S.mode !== 'play') { if ((next.jump && !pad.jump) || (next.start && !pad.start)) confirm(); }
  else {
    if (next.jump && !pad.jump) press.jump();
    if (next.attack && !pad.attack) press.attack();
    if (next.roll && !pad.roll) press.roll();
    if (next.start && !pad.start) S.mode = 'pause';
  }
  pad = next;
}

/* ---------- physics ---------- */
const tile = (x, y) => (level[Math.floor(y / T)] || [])[Math.floor(x / T)] || ' ';
const wall = (x, y) => x < 0 || x >= COLS * T || tile(x, y) === '#';
const floor = (x, y) => '#='.includes(tile(x, y));

function hurtPlayer(fromX, fell) {
  if (P.dead || (!fell && (P.inv > 0 || (P.roll > 0.06 && P.roll < 0.32)))) return 'miss';
  if (!fell && P.block && Math.sign(fromX - P.x) === P.dir) {
    P.vx = -P.dir * 90; S.freeze = 0.04; burst(P.x + P.dir * 9, P.y - 16, ['#ffcf57', '#fff'], 8); tone(1300, 500, 0.09, 'square', 0.05);
    return 'blocked';
  }
  P.hp--; S.shake = 0.25; S.freeze = 0.07; tone(200, 50, 0.3, 'sawtooth', 0.08);
  burst(P.x, P.y - 14, ['#ff4d5e', '#ff9a8a'], 14);
  if (P.hp <= 0) { P.dead = 0.001; return 'hit'; }
  P.inv = 1; P.attack = 0; P.roll = 0;
  if (fell) { P.x = P.safe; P.y = GROUND * T - 40; P.vx = P.vy = 0; }
  else { P.hurt = 0.25; P.vx = -Math.sign(fromX - P.x || 1) * 130; P.vy = -150; }
  return 'hit';
}
function damage(e, dir) {
  e.hp--; e.hit = 0.14; S.shake = 0.1; S.freeze = 0.06;
  burst(e.x, e.y - 14, ['#fff', '#ffcf57', '#8dfaff'], 10); tone(500, 110, 0.1, 'square', 0.05);
  if (e.type === 'wolf') { e.state = 'stun'; e.t = 0.28; e.vx = dir * (e.hp ? 90 : 140); e.vy = -90; }
  if (e.hp <= 0) {
    S.kills++; P.light = Math.min(100, P.light + 15);
    burst(e.x, e.y - 12, e.type === 'wolf' ? ['#8d97b3', '#474c6d'] : ['#9dbb5f', '#47663a'], 24); tone(260, 60, 0.25, 'sawtooth', 0.06);
  }
}

function updatePlayer(dt) {
  if (P.dead) { P.dead += dt; if (P.dead > 1.4) respawn(); return; }
  for (const k of ['inv', 'attack', 'roll', 'rollCd', 'hurt', 'buffer', 'coyote', 'drop']) P[k] = Math.max(0, P[k] - dt);
  if (P.attack === 0 && P.queued) swing(P.combo ^ 1);
  const want = Math.max(-1, Math.min(1, (held('KeyD', 'ArrowRight') ? 1 : 0) - (held('KeyA', 'ArrowLeft') ? 1 : 0) + pad.x));
  P.block = (held('KeyL') || mouseBlock || pad.block) && P.ground && !P.attack && !P.roll && !P.hurt;
  if (P.roll > 0) P.vx = P.dir * 210;
  else if (P.hurt > 0) P.vx *= Math.pow(0.02, dt);
  else {
    if (Math.abs(want) > 0.2 && !P.attack) P.dir = Math.sign(want);
    const speed = P.block ? 0 : P.attack && P.ground ? 20 : 108;
    P.vx += (want * speed - P.vx) * Math.min(1, dt * (P.ground ? 16 : 9));
  }
  if ((held('KeyS', 'ArrowDown') || pad.down) && tile(P.x, P.y + 1) === '=') P.drop = 0.2;
  if (P.ground) { P.coyote = 0.1; P.air = 1; }
  if (P.buffer > 0 && !P.hurt && (P.coyote > 0 || P.air > 0)) {
    if (P.coyote <= 0) { P.air--; burst(P.x, P.y, ['#bfeaff', '#fff'], 8); }
    P.vy = -300; P.buffer = 0; P.coyote = 0; P.ground = false; P.roll = 0; tone(240, 480, 0.11, 'square', 0.025);
  }
  const holding = held('Space', 'KeyW', 'ArrowUp') || pad.jump;
  P.vy = Math.min(330, P.vy + (P.vy < 0 && !holding && !P.hurt ? 1900 : 900) * dt);

  const nx = P.x + P.vx * dt, edge = nx + Math.sign(P.vx) * 5;
  if (!wall(edge, P.y - 2) && !wall(edge, P.y - 18)) P.x = nx; else P.vx = 0;
  let ny = P.y + P.vy * dt;
  const was = P.ground; P.ground = false;
  if (P.vy >= 0) {
    for (const x of [P.x - 4, P.x + 4]) {
      const c = tile(x, ny), top = Math.floor(ny / T) * T;
      if (c === '#' || (c === '=' && !P.drop && P.y <= top + 0.5)) { ny = top; P.vy = 0; P.ground = true; }
    }
  } else if (wall(P.x - 4, ny - 22) || wall(P.x + 4, ny - 22)) { ny = P.y; P.vy = 0; }
  P.y = ny;
  if (P.ground && !was) burst(P.x, P.y, ['#cdbf94'], 5);
  // remember a safe spot: solid ground on both sides
  if (P.ground && tile(P.x - 14, P.y + 1) === '#' && tile(P.x + 14, P.y + 1) === '#' && tile(P.x, P.y - 2) !== '^') P.safe = P.x;
  if (tile(P.x, P.y - 3) === '^' && hurtPlayer(P.x + P.dir, false) === 'hit') P.vy = -240;
  if (P.y > ROWS * T + 30) hurtPlayer(P.x, true);

  // sword
  if (P.attack > 0.08 && P.attack < 0.19) {
    for (const e of enemies) {
      const dx = (e.x - P.x) * P.dir;
      if (!P.struck.has(e) && dx > -10 && dx < 34 && Math.abs((e.y - 14) - (P.y - 16)) < 24) { P.struck.add(e); damage(e, P.dir); }
    }
  }

  // animation
  const speed = Math.abs(P.vx);
  const anim = P.hurt ? 'hurt' : P.roll ? 'roll' : P.attack ? (P.combo ? 'attack2' : 'attack1') : !P.ground ? (P.vy < 0 ? 'jump' : 'fall') : P.block ? 'block' : speed > 15 ? 'run' : 'idle';
  if (anim !== P.anim) { P.anim = anim; P.t = 0; }
  P.t += dt;

  // pickups and places
  BERRIES.forEach(([c, r], i) => {
    if (!S.berries.includes(i) && Math.abs(c * T + 8 - P.x) < 11 && Math.abs(r * T + 8 - (P.y - 12)) < 18) { S.berries.push(i); tone(880, 1500, 0.09, 'square', 0.03); burst(c * T + 8, r * T + 8, ['#ff4d5e', '#fff'], 6); }
  });
  LIGHTS.forEach(([c, r], i) => {
    if (!S.lights.includes(i) && Math.abs(c * T + 8 - P.x) < 13 && Math.abs(r * T + 8 - (P.y - 12)) < 20) { S.lights.push(i); P.light = Math.min(100, P.light + 25); tone(520, 1040, 0.3, 'sine', 0.06); burst(c * T + 8, r * T + 8, ['#ffcf57', '#fff'], 12); }
  });
  for (const f of FIRES) if (Math.abs(f * T - P.x) < 14 && P.ground) {
    P.light = Math.min(100, P.light + 60 * dt); 
    if (S.check < f) { S.check = f; P.hp = 5; save(); toast('Костёр разгорелся. Игра сохранена.'); tone(330, 990, 0.5, 'triangle', 0.07); }
    else if (P.hp < 5) { P.hp = 5; tone(330, 660, 0.3, 'triangle', 0.05); }
  }
  if (P.x > FOREST) P.light = Math.max(0, P.light - 1.6 * dt); else P.light = Math.min(100, P.light + 20 * dt);
  if (P.x > GOAL && P.ground) { S.mode = 'win'; [523, 659, 784, 1046].forEach((f, i) => tone(f, f, 0.4, 'square', 0.04, ac().currentTime + i * 0.16)); }
}

function updateEnemies(dt) {
  const dark = P.x > FOREST && P.light < 30;
  for (const e of enemies) {
    e.hit = Math.max(0, e.hit - dt); e.t -= dt;
    const dx = P.x - e.x, dist = Math.abs(dx), level_ = Math.abs(P.y - e.y) < 40;
    if (dist > W) continue;
    if (e.type === 'wolf') {
      const speed = dark ? 1.35 : 1;
      if (e.state === 'walk') {
        if (dist < 120 && level_) { e.dir = Math.sign(dx) || 1; if (dist < 58 && e.t <= 0) { e.state = 'crouch'; e.t = dark ? 0.35 : 0.5; tone(110, 90, 0.35, 'sawtooth', 0.04); } }
        else if (Math.abs(e.x - e.home) > 48) e.dir = Math.sign(e.home - e.x);
        const ahead = e.x + e.dir * 14;
        const v = e.dir * (dist < 120 && level_ ? 62 : 28) * speed;
        if (floor(ahead, e.y + 2) && !wall(ahead, e.y - 4) && !(dist < 40 && level_)) e.x += v * dt;
        else if (dist >= 120) e.dir *= -1;
      } else if (e.state === 'crouch' && e.t <= 0) { e.state = 'leap'; e.vx = e.dir * 165 * speed; e.vy = -170; }
      else if (e.state === 'stun' && e.t <= 0 && e.onGround) { e.state = 'walk'; e.t = 0.5; }
      if (e.state === 'leap' || e.state === 'stun') {
        e.vy += 700 * dt;
        const nx = e.x + e.vx * dt;
        if (!wall(nx + Math.sign(e.vx) * 12, e.y - 4)) e.x = nx;
        let ny = e.y + e.vy * dt; e.onGround = false;
        if (e.vy >= 0 && floor(e.x, ny) && e.y <= Math.floor(ny / T) * T + 0.5) {
          ny = Math.floor(ny / T) * T; e.vy = 0; e.vx *= 0.8; e.onGround = true;
          if (e.state === 'leap') { e.state = 'walk'; e.t = 1; }
        }
        e.y = ny;
        if (e.y > ROWS * T + 30) e.hp = 0;
      }
      if (e.hp > 0 && e.state !== 'stun' && dist < 17 && Math.abs(P.y - e.y) < 18) {
        const r = hurtPlayer(e.x, false);
        if (r === 'blocked') { e.state = 'stun'; e.t = 0.7; e.vx = -e.dir * 110; e.vy = -110; }
      }
    } else {
      e.dir = Math.sign(dx) || 1;
      if (e.state === 'idle' && e.t <= 0 && dist < 170) { e.state = 'wind'; e.t = 0.6; tone(600, 900, 0.3, 'sine', 0.03); }
      else if (e.state === 'wind' && e.t <= 0) {
        e.state = 'throw'; e.t = 0.3;
        const flight = Math.max(0.55, dist / 140);
        shots.push({ x: e.x + e.dir * 12, y: e.y - 22, vx: (P.x - e.x - e.dir * 12) / flight, vy: (P.y - 14 - (e.y - 22)) / flight - 200 * flight, mine: false, t: 3 });
      } else if (e.state === 'throw' && e.t <= 0) { e.state = 'idle'; e.t = dark ? 1.3 : 2; }
    }
  }
  enemies = enemies.filter(e => e.hp > 0);
  for (const s of shots) {
    s.t -= dt; s.vy += 400 * dt; s.x += s.vx * dt; s.y += s.vy * dt;
    if (s.mine) { for (const e of enemies) if (Math.abs(e.x - s.x) < 14 && Math.abs(e.y - 16 - s.y) < 18) { damage(e, Math.sign(s.vx)); s.t = 0; break; } }
    else if (Math.abs(s.x - P.x) < 11 && Math.abs(s.y - (P.y - 15)) < 16) {
      const r = hurtPlayer(s.x - Math.sign(s.vx) * 8, false);
      if (r === 'blocked') { s.mine = true; s.vx *= -1.3; s.vy = -110; }
      else if (r === 'hit') s.t = 0;
    }
    if (wall(s.x, s.y)) { s.t = 0; burst(s.x, s.y, ['#9dbb5f', '#47663a'], 8); }
  }
  shots = shots.filter(s => s.t > 0);
}

function update(dt) {
  if (S.mode !== 'play') { if (S.mode !== 'pause') S.time += dt; return; }
  S.time += dt; S.noteT -= dt; S.shake = Math.max(0, S.shake - dt);
  for (const b of bits) { b.x += b.vx * dt; b.y += b.vy * dt; b.vy += 320 * dt; b.t -= dt; }
  bits = bits.filter(b => b.t > 0);
  if (S.freeze > 0) { S.freeze -= dt; return; }
  updatePlayer(dt);
  updateEnemies(dt);
  const target = Math.max(0, Math.min(COLS * T - W, P.x - W / 2 + P.dir * 40));
  cam += (target - cam) * Math.min(1, dt * 5);
}

/* ---------- drawing ---------- */
const R = (x, y, w, h, c) => { ctx.fillStyle = c; ctx.fillRect(Math.round(x), Math.round(y), w, h); };
const hash = (a, b) => ((a * 374761393 + b * 668265263) ^ (a * b * 1274126177)) >>> 0;
const tiles = {};
function groundTile(forest, top, variant) {
  const key = `${forest}${top}${variant}`;
  return tiles[key] || (tiles[key] = canvas(16, 20, g => {
    const px = (x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
    const soil = forest ? ['#2a1f3a', '#362848', '#1f172c'] : ['#4b2d40', '#5d3a49', '#3a2233'];
    px(0, 4, 16, 16, soil[0]);
    for (let i = 0; i < 5; i++) { const h = hash(variant + 3, i * 7 + 1); px(h % 14, 6 + (h >> 5) % 12, 2 + (h >> 9) % 2, 2, soil[1 + (h >> 11) % 2]); }
    if (variant < 2) { const sx = 2 + variant * 6, sy = 11 + variant * 3; px(sx + 1, sy, 4, 4, '#110b1d'); px(sx, sy + 1, 6, 2, '#110b1d'); px(sx + 1, sy + 1, 4, 2, forest ? '#4a4566' : '#8a6a6e'); px(sx + 1, sy + 1, 2, 1, forest ? '#6c6890' : '#b8948a'); }
    if (!top) { px(0, 0, 16, 4, soil[0]); return; }
    const grass = forest ? ['#1f4d48', '#2f7664', '#79c7a0'] : ['#2f6b45', '#4f9a52', '#c4e872'];
    px(0, 4, 16, 4, grass[1]); px(0, 4, 16, 1, grass[2]); px(0, 7, 16, 1, grass[0]);
    for (let x = 0; x < 16; x += 2) { const h = hash(variant, x); px(x, 8, 2, h % 4, grass[0]); if (h % 3 === 0) px(x, 2 + (h >> 4) % 2, 1, 2, grass[1]); }
  }));
}
function drawTiles(forestAt) {
  const from = Math.max(0, Math.floor(cam / T) - 1), to = Math.min(COLS, from + Math.ceil(W / T) + 3);
  for (let j = 0; j < ROWS; j++) for (let i = from; i < to; i++) {
    const c = level[j][i], x = i * T - Math.round(cam), y = j * T - CAMY, forest = Math.max(0, Math.min(1, (i * T - forestAt) / (12 * T) + 0.5));
    if (c === '#') {
      const top = j === 0 || level[j - 1][i] !== '#';
      const v = hash(i, j) % 6;
      ctx.drawImage(groundTile(false, top, v), x, y - 4);
      if (forest > 0) { ctx.globalAlpha = forest; ctx.drawImage(groundTile(true, top, v), x, y - 4); ctx.globalAlpha = 1; }
      for (const [d, edge] of [[-1, x], [1, x + 14]]) if (level[j][i + d] !== undefined && level[j][i + d] !== '#') { R(edge, y, 2, 16, '#160e22'); }
    } else if (c === '=') {
      R(x, y, 16, 7, '#110b1d'); R(x, y + 1, 16, 5, forest > 0.5 ? '#5b4a5c' : '#9a5f38'); R(x, y + 1, 16, 1, forest > 0.5 ? '#8f7a8c' : '#d99a5a');
      R(x + (hash(i, j) % 10) + 2, y + 3, 4, 1, '#110b1d55');
      if (level[j][i - 1] !== '=' || level[j][i + 1] !== '=') { const ex = level[j][i - 1] !== '=' ? x : x + 12; R(ex, y + 1, 4, 5, '#110b1d'); R(ex + 1, y + 2, 2, 3, '#e3b273'); }
    } else if (c === '^') {
      for (let n = 0; n < 16; n += 4) { R(x + n, y + 11, 4, 5, '#110b1d'); R(x + n + 1, y + 7 + (n % 8 ? 2 : 0), 2, 9, '#7a5a86'); R(x + n + 1, y + 7 + (n % 8 ? 2 : 0), 1, 3, '#e6c9f0'); }
    }
  }
}
/* silhouettes of spruces, two parallax layers */
function spruces(speed, base, step, height, color) {
  const shift = cam * speed;
  for (let i = Math.floor(shift / step) - 2; i < (shift + W) / step + 2; i++) {
    const h = height * (0.65 + (hash(i, 7) % 70) / 100), x = Math.round(i * step - shift);
    ctx.fillStyle = color;
    for (let k = 0; k < h; k += 3) { const w = 2 + k * 0.32 + (k % 9 ? 0 : -3); ctx.fillRect(Math.round(x - w / 2), Math.round(base - h + k), Math.round(w), 3); }
    ctx.fillRect(x - 40, base, 80, H - base);
  }
}
function background() {
  const sw = img.sky.width, off = (cam * 0.06) % (sw * 2);
  for (let x = -off; x < W; x += sw * 2) {
    ctx.drawImage(img.sky, Math.round(x), 0);
    ctx.save(); ctx.translate(Math.round(x) + sw * 2, 0); ctx.scale(-1, 1); ctx.drawImage(img.sky, 0, 0); ctx.restore();
  }
  const deep = Math.max(0, Math.min(1, (cam + W / 2 - FOREST) / 200 + 0.5));
  if (deep > 0) R(0, 0, W, H, `rgba(10,8,34,${deep * 0.5})`);
  spruces(0.25, 172, 34, 66 + deep * 50, deep > 0.5 ? '#1a1638' : '#2b2450');
  spruces(0.5, 196, 47, 46 + deep * 60, deep > 0.5 ? '#0f0d26' : '#1d1a3a');
}
function prop(name, col, flip = false) {
  const i = img[name], x = col * T - cam - i.width / 2, y = GROUND * T - CAMY - i.height + 3;
  if (x > W || x + i.width < 0) return;
  if (!flip) { ctx.drawImage(i, Math.round(x), y); return; }
  ctx.save(); ctx.translate(Math.round(x) + i.width, y); ctx.scale(-1, 1); ctx.drawImage(i, 0, 0); ctx.restore();
}
function fence(a, b) {
  for (let x = a * T; x < b * T; x += 8) {
    const sx = x - cam, y = GROUND * T - CAMY;
    if (sx < -8 || sx > W) continue;
    R(sx, y - 17, 6, 17, '#110b1d'); R(sx + 1, y - 16, 4, 16, '#6d4634'); R(sx + 1, y - 16, 1, 16, '#9c6a48'); R(sx + 2, y - 18, 2, 2, '#9c6a48');
    R(sx, y - 12, 8, 2, '#4a2f28'); R(sx, y - 6, 8, 2, '#4a2f28');
  }
}
function fire(col) {
  const x = col * T - cam, y = GROUND * T - CAMY, lit = S.check >= col;
  if (x < -20 || x > W + 20) return;
  R(x - 8, y - 3, 16, 3, '#110b1d'); R(x - 7, y - 3, 14, 2, '#7a4a32'); R(x - 4, y - 5, 8, 2, '#5a3428');
  const n = lit ? 14 : 5;
  for (let i = 0; i < n; i++) {
    const k = (S.time * (1.4 + (i % 3) * 0.3) + i * 0.37) % 1, w = Math.max(1, Math.round((1 - k) * 4));
    R(x + Math.sin(i * 2.3 + S.time * 5) * (5 * (1 - k)) - w / 2, y - 5 - k * (lit ? 20 : 7), w, w, k < 0.3 ? '#fff0a0' : k < 0.65 ? '#ffa23c' : '#e0413c');
  }
}
function glow(x, y, r, color) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
}
function actors() {
  for (const e of enemies) {
    const x = Math.round(e.x - cam), y = Math.round(e.y - CAMY);
    if (x < -40 || x > W + 40) continue;
    R(x - 10, y - 1, 20, 2, '#0006');
    const i = e.type === 'wolf' ? (e.state === 'crouch' || e.state === 'stun' ? 4 : e.state === 'leap' ? 5 : Math.floor(S.time * 8) % 4)
      : e.state === 'wind' ? 2 : e.state === 'throw' ? 3 : Math.floor(S.time * 2) % 2;
    const set = ART[e.type + (e.hit > 0 ? 'W' : '') + (e.dir < 0 ? 'L' : '')], s = set[i];
    ctx.drawImage(s, x - s.width / 2, y - (e.type === 'wolf' ? 29 : 38));
    if (e.state === 'crouch' || e.state === 'wind') { R(x - 2, y - 46, 4, 11, '#110b1d'); R(x - 1, y - 45, 2, 6, '#ffcf57'); R(x - 1, y - 38, 2, 2, '#ffcf57'); }
  }
  for (const s of shots) { const x = s.x - cam, y = s.y - CAMY; R(x - 4, y - 4, 8, 8, '#110b1d'); R(x - 3, y - 3, 6, 6, s.mine ? '#ffcf57' : '#7fa84a'); R(x - 2, y - 2, 2, 2, '#e8ffb0'); }
  // hero
  const set = (P.dir > 0 ? HERO : HERO_L)[P.anim], n = set.length;
  let i = 0;
  if (P.anim === 'idle') i = Math.floor(P.t * 4.5) % n;
  else if (P.anim === 'run') i = Math.floor(P.t * 12) % n;
  else if (P.anim === 'fall') i = Math.floor(P.t * 8) % n;
  else if (P.anim === 'roll') i = Math.min(n - 1, Math.floor((0.36 - P.roll) / 0.36 * n));
  else if (P.anim.startsWith('attack')) i = [0.3, 0.25, 0.19, 0.13, 0.07].filter(v => P.attack <= v).length - 1;
  let s = set[Math.max(0, i)];
  const x = Math.round(P.x - cam) - (P.dir > 0 ? HX : HERO_W - HX), y = Math.round(P.y - CAMY) - HY;
  if (P.ground) R(P.x - cam - 9, P.y - CAMY - 1, 18, 2, '#0006');
  if (P.dead) {
    ctx.save(); ctx.globalAlpha = Math.max(0, 1 - P.dead); ctx.translate(P.x - cam, P.y - CAMY - 4); ctx.rotate(-P.dir * Math.min(1, P.dead * 3) * 1.5);
    ctx.drawImage(s, P.dir > 0 ? -HX : -(HERO_W - HX), -HY + 4); ctx.restore(); return;
  }
  if (P.hurt > 0.17) { if (!HERO_WHITE.has(s)) HERO_WHITE.set(s, whitened(s)); s = HERO_WHITE.get(s); }
  if (!(P.inv > 0 && !P.hurt && Math.floor(P.inv * 14) % 2)) ctx.drawImage(s, x, y);
}
function darkness() {
  const deep = Math.max(0, Math.min(1, (P.x - FOREST) / 260));
  if (!deep) return;
  const x = P.x - cam, y = P.y - CAMY - 16, r = 55 + P.light * 1.9;
  const g = ctx.createRadialGradient(x, y, r * 0.35, x, y, r);
  g.addColorStop(0, 'rgba(6,4,20,0)'); g.addColorStop(1, `rgba(6,4,20,${0.82 * deep})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}
function sparks() {
  const at = (c, r) => [c * T + 8 - cam, r * T + 8 - CAMY];
  BERRIES.forEach(([c, r], i) => {
    if (S.berries.includes(i)) return;
    const [x, y0] = at(c, r), y = y0 + Math.sin(S.time * 3 + i) * 2;
    R(x, y - 6, 1, 4, '#4f9a52'); R(x + 1, y - 6, 3, 2, '#7cc45a');
    for (const [bx, by] of [[-3, 0], [2, 1]]) { R(x + bx - 2, y + by - 3, 4, 6, '#110b1d'); R(x + bx - 3, y + by - 2, 6, 4, '#110b1d'); R(x + bx - 2, y + by - 2, 4, 4, '#d8334a'); R(x + bx - 1, y + by - 2, 1, 1, '#ffd0d0'); }
  });
  LIGHTS.forEach(([c, r], i) => {
    if (S.lights.includes(i)) return;
    const [x, y0] = at(c, r), y = y0 + Math.sin(S.time * 2 + i) * 3;
    glow(x, y, 20, 'rgba(255,200,80,.55)'); R(x - 2, y - 3, 4, 6, '#ffcf57'); R(x - 1, y - 2, 2, 3, '#fff7c8');
  });
}
function hud() {
  for (let i = 0; i < 5; i++) {
    const x = 8 + i * 12, rows = ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'];
    for (const [j, row] of rows.entries()) [...row].forEach((c, k) => c === '#' && R(x + k - 1, 7 + j, 3, 3, '#110b1d'));
    for (const [j, row] of rows.entries()) [...row].forEach((c, k) => c === '#' && R(x + k, 8 + j, 1, 1, i < P.hp ? (j === 1 && k === 1 ? '#ffd0d0' : '#ff4d5e') : '#43324f'));
  }
  // the firebird feather shows the remaining light
  R(8, 19, 64, 7, '#110b1d'); R(9, 20, 62, 5, '#2c2148');
  R(9, 20, Math.round(62 * P.light / 100), 5, P.light < 30 && Math.floor(S.time * 6) % 2 ? '#e0413c' : '#ffa23c');
  R(9, 20, Math.round(62 * P.light / 100), 1, '#fff0a0');
  R(W - 34, 8, 6, 6, '#110b1d'); R(W - 33, 9, 4, 4, '#d8334a');
}

/* ---------- text overlay (crisp at any size) ---------- */
const overlay = document.getElementById('overlay'), sign = document.getElementById('sign'), count = document.getElementById('count');
let shown = '';
function texts() {
  let html = '', tip = '';
  if (S.mode === 'menu') html = `<h1>Перо Жар-птицы</h1><p>Из царского сада украли перо, и на Руси встали сумерки.</p><p class="go">${load() ? 'Enter — продолжить с костра · N — новая игра' : 'Щёлкните или нажмите Enter'}</p>
    <p class="keys">A/D — идти · Пробел — прыжок ×2 · J / ЛКМ — меч · Shift / K — перекат · L / ПКМ — щит<br>S — спрыгнуть с настила · P — пауза · M — звук · поддерживается геймпад</p>`;
  else if (S.mode === 'pause') html = '<h1>Пауза</h1><p class="go">Enter или клик — продолжить</p>';
  else if (S.mode === 'win') html = `<h1>Околица пройдена</h1><p>За лесом свищет Соловей-разбойник…</p><p>Клюква: ${S.berries.length} из ${BERRIES.length} · побеждено врагов: ${S.kills}</p><p class="go">Enter — в меню</p>`;
  else {
    const s = SIGNS.find(([c]) => Math.abs(c * T - P.x) < 34);
    tip = S.noteT > 0 ? S.note : s ? s[1] : P.x > FOREST && P.light < 30 ? 'Перо гаснет! Ищите огоньки и костёр.' : '';
  }
  const key = html + tip + S.berries.length + S.mode;
  if (key === shown) return;
  shown = key;
  overlay.innerHTML = html; overlay.hidden = !html;
  sign.textContent = tip; sign.hidden = !tip;
  count.textContent = S.mode === 'play' ? S.berries.length : '';
}
function render() {
  ctx.save();
  if (S.shake > 0) ctx.translate(Math.round(Math.random() * 4 - 2), Math.round(Math.random() * 4 - 2));
  background();
  prop('birch', 3); prop('izba', 15); prop('birch', 21, true); prop('izba', 33, true); prop('birch', 43); prop('izba', 70); prop('birch', 78, true);
  for (const c of [88, 110, 137, 158, 186]) prop('oak', c, c % 2 === 0);
  prop('oak', 203);
  fence(8, 11); fence(20, 26); fence(40, 45); fence(63, 67); fence(75, 80);
  for (const [c] of SIGNS) { const x = c * T - cam, y = GROUND * T - CAMY; R(x - 1, y - 14, 3, 14, '#110b1d'); R(x - 8, y - 20, 17, 10, '#110b1d'); R(x - 7, y - 19, 15, 8, '#b77b46'); R(x - 5, y - 17, 11, 1, '#5a3428'); R(x - 5, y - 14, 8, 1, '#5a3428'); }
  drawTiles(FOREST);
  FIRES.forEach(fire);
  actors();
  for (const b of bits) R(b.x - cam, b.y - CAMY, 2, 2, b.c);
  darkness();
  // warm light and pickups stay visible in the dark
  for (const f of FIRES) if (S.check >= f) glow(f * T - cam, GROUND * T - CAMY - 10, 55, 'rgba(255,150,50,.28)');
  sparks();
  for (let i = 0; i < 26; i++) { // fireflies
    const x = ((i * 97 + Math.sin(S.time * 0.7 + i) * 24 - cam * 0.8) % W + W) % W, y = 80 + (i * 41) % 110 + Math.sin(S.time * 1.3 + i * 2) * 8;
    R(x, y, 1, 1, Math.sin(S.time * 2 + i * 3) > 0.2 ? '#ffe98a' : '#ffe98a44');
  }
  ctx.restore();
  if (S.mode !== 'menu') hud();
  texts();
}

function fit() {
  const stage = document.getElementById('stage');
  const k = Math.min(innerWidth / W, innerHeight / H), s = k >= 2 ? Math.floor(k) : k;
  stage.style.width = W * s + 'px'; stage.style.height = H * s + 'px';
  stage.style.fontSize = Math.max(10, H * s / 42) + 'px';
}
addEventListener('resize', fit); fit();

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.033, (now - last) / 1000); last = now;
  pollPad(); update(dt); music(); render();
  requestAnimationFrame(loop);
}
loading.then(() => requestAnimationFrame(loop)).catch(e => { overlay.hidden = false; overlay.textContent = 'Не найден файл assets/' + e.message + '.png'; });
window.__fb = { get S() { return S; }, get P() { return P; }, get enemies() { return enemies; }, keys, press, update, render, startGame, tile, HERO, ART };
