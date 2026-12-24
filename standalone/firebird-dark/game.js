'use strict';
/* «Перо Жар-птицы. Мёртвый бор» — dark Slavic gothic vertical slice. */
const cv = document.getElementById('game'), ctx = cv.getContext('2d');
const W = 640, H = 360, FLOOR = 306, IDOL = 1900, ARENA = 3900, END = ARENA + 760, GRAV = 900, STRIDE = 96;
ctx.imageSmoothingEnabled = false;

/* ---------- assets ---------- */
const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false; draw?.(g); return c; };
const img = {}, pivot = {}, white = {};
const load = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error(src)); i.src = src; });
const silhouette = (i, color) => canvas(i.width, i.height, g => { g.drawImage(i, 0, 0); g.globalCompositeOperation = 'source-atop'; g.fillStyle = color; g.fillRect(0, 0, i.width, i.height); });
const HERO_NAMES = ['idle', 'jump', 'windup', 'strike', 'follow', 'parry', 'dodge', 'kneel', 'upslash', 'run0', 'run1', 'run2', 'run3', 'run4', 'run5', 'run6', 'run7'];
const FOE_ART = ['leshy_idle', 'leshy_wind', 'leshy_claw', 'upyr_idle'];
let ready = false;
(async () => {
  Object.assign(pivot, await (await fetch('assets/hero.json')).json().catch(() => ({})));
  Object.assign(pivot, await (await fetch('assets/foes.json')).json());
  const names = [...HERO_NAMES.map(n => 'hero_' + n), ...FOE_ART, 'idol', 'bell', 'bell2', 'cross', 'cross2', 'ground', 'sky', 'mid', 'dummy', 'bird_up', 'bird_down', 'cut1', 'cut2', 'cut3', 'cut4'];
  await Promise.all(names.map(async n => { img[n] = await load(`assets/${n}.png`); }));
  for (const n of HERO_NAMES) white[n] = silhouette(img['hero_' + n], '#fff');
  for (const n of FOE_ART) white[n] = silhouette(img[n], '#fff');
  const k = 0.34, src = img.leshy_idle;
  img.sapling = canvas(Math.round(src.width * k), Math.round(src.height * k), g => g.drawImage(src, 0, 0, g.canvas.width, g.canvas.height));
  white.sapling = silhouette(img.sapling, '#fff'); pivot.sapling = pivot.leshy_idle.map(v => Math.round(v * k));
  ready = true;
})();

/* ---------- world ---------- */
const PITS = [[470, 545], [2420, 2495], [3120, 3215]];
const LEDGES = [[2520, 250, 110], [2660, 200, 90], [3240, 248, 100], [3370, 196, 110]];
const inPit = x => PITS.some(([a, b]) => x > a && x < b);
const TIPS = [[IDOL + 40, 'Обучение окончено. Впереди мёртвый бор — нежить не будет ждать.'], [ARENA - 120, 'Впереди ревёт Хозяин бора.']];

/* ---------- training: each lesson opens the next wall of thorns ---------- */
const SPARK_AT = [650, 112], THORNS = 1120;
const LESSONS = [
  { gate: 390, name: 'Шаг', text: 'A / D или стрелки — идти. Дойдите до шипов.', done: () => P.x > 340 },
  { gate: 740, name: 'Прыжок', text: 'Пробел — прыжок, в воздухе ещё раз. Перепрыгните яму и поймайте искру.', done: () => S.gotSpark },
  { gate: 950, name: 'Удар', text: 'J или левая кнопка мыши. Ударьте чучело тремя ударами подряд.', done: () => S.combo },
  { gate: 1210, name: 'Скольжение', text: 'Shift — проскользните сквозь шипы из корней.', done: () => S.slid },
  { gate: 1500, name: 'Парирование', text: 'Дождитесь белого блика у упыря и нажмите K (или правую кнопку) в миг удара.', done: () => S.trainee?.state === 'stagger' },
  { gate: 1500, name: 'Добивание', text: 'Упырь оглушён: подойдите и нажмите J. Если очнулся — парируйте снова.', done: () => !foes.includes(S.trainee) },
  { gate: 1640, name: 'Живая вода', text: 'Вы ранены. Q — выпить живую воду.', done: () => S.healed, enter: () => { P.hp = Math.min(P.hp, 45); P.flasks = 3; } },
  { gate: 1840, name: 'Жар-птица', text: 'Шкала рвения под здоровьем полна. I — выпустить Жар-птицу на нежить.', done: () => S.fired > 1.2, enter: () => { P.fervour = 100; } }];
function setLesson(n) {
  S.lesson = n;
  if (n === 4) { S.trainee = { x: 1420, y: FLOOR, home: 1420, range: 30, hp: 90, max: 90, dir: -1, state: 'walk', t: 1.5, flash: 0, poise: 0, kind: 'upyr', training: true }; foes.push(S.trainee); }
  if (n === 7) for (const x of [1720, 1780]) foes.push({ x, y: FLOOR, home: x, range: 20, hp: 50, max: 50, dir: -1, state: 'walk', t: 2, flash: 0, poise: 0, kind: 'sapling' });
  LESSONS[n]?.enter?.();
}
function updateTraining(dt) {
  const l = LESSONS[S.lesson];
  if (!l) return;
  if (S.lesson === 1 && !S.gotSpark && Math.abs(P.x - SPARK_AT[0]) < 26 && Math.abs(P.y - 55 - SPARK_AT[1]) < 30) { S.gotSpark = true; spray(...SPARK_AT, SPARK, 30, 0, 180); }
  if (S.lesson === 3) {
    if (P.state === 'dodge' && P.x > THORNS + 30 && P.dodgeFrom < THORNS - 20) S.slid = true;
    if (P.x > THORNS - 40 && P.x < THORNS + 40 && P.state !== 'dodge' && P.inv <= 0 && S.time % 1.6 < 1.1) hurt(8, THORNS + 1);
  }
  if (S.lesson === 7) { P.fervour = Math.max(P.fervour, S.fired ? P.fervour : 100); if (S.fired) S.fired += dt; }
  if (S.lessonWait > 0) { S.lessonWait -= dt; if (S.lessonWait <= 0) setLesson(S.lesson + 1); }
  else if (l.done()) { S.lessonWait = 0.8; Sound.heal(); announce(S.lesson === LESSONS.length - 1 ? 'Ступайте в бор' : 'Урок пройден', 1.3); }
}
function skipTraining() {
  if (S.lesson >= LESSONS.length) return;
  S.lesson = LESSONS.length; foes = foes.filter(e => e.x > IDOL); P.x = IDOL - 30; P.y = FLOOR; P.vx = P.vy = 0; P.hp = 100; P.flasks = 3; save(IDOL); S.fade = 1;
}

/* ---------- state ---------- */
let S, P, foes, boss, bits, birds, flames, rings, roots, stains, cam = 0;
const ash = Array.from({ length: 90 }, () => ({ x: Math.random() * W, y: Math.random() * H, v: 6 + Math.random() * 18, s: Math.random() < 0.15 ? 2 : 1, p: Math.random() * 7 }));
let checkpoint = 80;
try { checkpoint = Number(localStorage.getItem('firebird-dark-2')) || 80; } catch { /* storage may be blocked */ }
const save = x => { checkpoint = x; try { localStorage.setItem('firebird-dark-2', x); } catch { /* ignore */ } };

function reset() {
  P = { x: checkpoint, y: FLOOR, vx: 0, vy: 0, dir: 1, ground: true, air: 1, coyote: 0, hp: 100, fervour: 0, flasks: 3, state: 'move', t: 0, anim: 'idle', clock: 0,
    combo: 0, queued: false, struck: new Set(), inv: 1, safe: checkpoint, trail: [], stepT: 0 };
  foes = [[2150, 90, 'sapling'], [2340, 60, 'upyr'], [2600, 80, 'upyr'], [2800, 90, 'sapling'], [2980, 90, 'upyr'], [3400, 90, 'sapling'], [3560, 60, 'upyr'], [3700, 50, 'sapling']].filter(([x]) => x > checkpoint + 150)
    .map(([x, range, kind]) => { const hp = kind === 'upyr' ? 90 : 60; return { x, y: FLOOR, home: x, range, hp, max: hp, dir: -1, state: 'walk', t: 0, flash: 0, poise: 0, kind }; });
  boss = { x: ARENA + 620, y: FLOOR, hp: 900, max: 900, dir: -1, state: 'sleep', t: 0, flash: 0, poise: 0, phase: 1, last: '', kind: 'boss' };
  bits = []; birds = []; flames = []; rings = []; roots = []; stains = [];
  S.lesson = checkpoint >= IDOL ? LESSONS.length : 0;
  S.gotSpark = S.combo = S.slid = S.healed = false; S.fired = 0; S.lessonWait = 0; S.trainee = null; S.dim = 0; S.flash = 0;
  if (checkpoint < IDOL) foes.push({ x: 890, y: FLOOR, hp: 1e9, max: 1e9, dir: -1, state: 'idle', t: 0, flash: 0, poise: 0, wobble: 0, kind: 'dummy' });
  cam = Math.max(0, P.x - W / 3);
}
S = { mode: 'menu', time: 0, shake: 0, stop: 0, slow: 0, zoom: 0, banner: '', bannerT: 0, fade: 0, arena: false, deaths: 0, start: 0 };
reset();
const announce = (text, t = 2.6) => { S.banner = text; S.bannerT = t; };

/* ---------- particles ---------- */
function spray(x, y, colors, n, dir = 0, force = 160, stain = false) {
  for (let i = 0; i < n; i++) bits.push({ x, y, vx: (Math.random() - 0.5) * force + dir * force * Math.random(), vy: -Math.random() * force + 30,
    t: 0.4 + Math.random() * 0.7, c: colors[i % colors.length], s: 1 + (Math.random() * 2.4 | 0), g: 520, stain });
}
const BLOOD = ['#7a1418', '#a4201f', '#4d0b10'], SPARK = ['#fff', '#ffe39a', '#ffad42'], WOOD = ['#2b2430', '#4a3b34', '#b56a32'];

/* ---------- input ---------- */
const keys = new Set();
const held = (...c) => c.some(k => keys.has(k));
let buffer = { jump: 0, attack: 0, dodge: 0, parry: 0, heal: 0, pray: 0, fire: 0 };
const BIND = { Space: 'jump', KeyW: 'jump', ArrowUp: 'jump', KeyJ: 'attack', ShiftLeft: 'dodge', ShiftRight: 'dodge', KeyK: 'parry', KeyQ: 'heal', KeyE: 'pray', KeyI: 'fire' };
const press = a => { buffer[a] = a === 'jump' || a === 'attack' ? 0.18 : 0.12; };
const SLIDES = [
  { art: 'cut1', voice: 1, from: [1.18, 0, 0], to: [1.0, .5, .5], text: 'В царском саду горела Жар-птица. И пока сияло её перо, ночь не смела ступить на Русь.' },
  { art: 'cut2', voice: 2, from: [1.0, .5, .5], to: [1.22, .75, .2], text: 'Но Кощей Бессмертный послал свою нежить. Перо было вырвано из крыла, и Жар-птица пала.' },
  { art: 'cut3', voice: 3, from: [1.22, 0, 1], to: [1.15, 1, 0], text: 'Настали сумерки без рассвета. Мёртвые поднялись из могил, а Леший стал хозяином чёрного бора.' },
  { art: 'cut4', voice: 4, from: [1.0, .5, .5], to: [1.3, .55, .25], text: 'Из всей царской дружины уцелел один витязь. В его ладони тлела последняя искра пера.' },
  { art: 'title', voice: 5, from: [1.15, .3, .3], to: [1.0, .5, .5], text: 'Вставай, витязь. Вспомни, как держать меч, и верни Руси рассвет.' }];
const voices = SLIDES.map(s => { const a = new Audio(`assets/voice${s.voice}.mp3`); a.preload = 'auto'; return a; });
let muted = false;
function slide(n) {
  voices[S.slide]?.pause();
  if (n >= SLIDES.length) return begin();
  S.slide = n; S.slideT = 0; S.doneT = 0;
  const a = voices[n]; a.currentTime = 0; a.muted = muted; a.play().catch(() => {});
}
function updateCutscene(dt) {
  S.slideT += dt;
  const a = voices[S.slide];
  if (a.ended || (a.paused && S.slideT > 7) || S.slideT > 14) S.doneT += dt;
  if (S.doneT > 0.8) slide(S.slide + 1);
}
function begin() {
  reset(); S.mode = 'play'; S.arena = false; S.fade = 1; S.start = S.time; Sound.toll(); announce('Мёртвый бор');
}
function confirm() {
  if (!ready) return;
  Sound.start();
  if (S.mode === 'menu') { if (checkpoint >= IDOL) begin(); else { S.mode = 'cutscene'; S.slide = -1; slide(0); Sound.toll(); } }
  else if (S.mode === 'cutscene') slide(S.slide + 1);
  else if (S.mode === 'dead') { reset(); S.mode = 'play'; S.arena = false; S.fade = 1; }
  else if (S.mode === 'pause') S.mode = 'play';
  else if (S.mode === 'win') { save(80); S.mode = 'menu'; S.deaths = 0; reset(); }
}
addEventListener('keydown', e => {
  if (e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
  if (e.repeat) return;
  keys.add(e.code);
  if (e.code === 'KeyM') { muted = !muted; if (voices[S.slide]) voices[S.slide].muted = muted; return Sound.toggle(); }
  if (S.mode === 'cutscene') { if (e.code === 'Escape') { voices[S.slide].pause(); begin(); } else if (['Enter', 'Space'].includes(e.code)) confirm(); return; }
  if (S.mode === 'play' && e.code === 'KeyT') return skipTraining();
  if (S.mode === 'menu' && e.code === 'KeyN') { save(80); confirm(); return; }
  if (S.mode !== 'play') { if (['Enter', 'Space', 'Escape'].includes(e.code)) confirm(); return; }
  if (e.code === 'Escape' || e.code === 'KeyP') S.mode = 'pause';
  else if (BIND[e.code]) press(BIND[e.code]);
});
addEventListener('keyup', e => keys.delete(e.code));
addEventListener('blur', () => { keys.clear(); if (S.mode === 'play') S.mode = 'pause'; });
document.getElementById('stage').addEventListener('pointerdown', e => {
  e.preventDefault();
  window.focus(); // preventDefault also blocks focusing: without this an embedded game gets no keys
  if (S.mode !== 'play') return confirm();
  press(e.button === 2 ? 'parry' : 'attack');
});
addEventListener('contextmenu', e => e.preventDefault());
let pad = [], padX = 0;
function pollPad() {
  const g = [...(navigator.getGamepads?.() || [])].find(Boolean);
  if (!g) return;
  padX = Math.abs(g.axes[0]) > 0.3 ? Math.sign(g.axes[0]) : g.buttons[15]?.pressed ? 1 : g.buttons[14]?.pressed ? -1 : 0;
  const map = { 0: 'jump', 2: 'attack', 1: 'dodge', 5: 'parry', 4: 'heal', 3: 'pray', 7: 'fire' };
  g.buttons.forEach((b, i) => {
    if (b.pressed && !pad[i]) { if (S.mode !== 'play') { if (i === 0 || i === 9) confirm(); } else if (i === 9) S.mode = 'pause'; else if (map[i]) press(map[i]); }
    pad[i] = b.pressed;
  });
}

/* ---------- hero ---------- */
const SWINGS = [ // windup, active end, total, damage, lunge
  { wind: 0.13, hit: 0.24, end: 0.40, dmg: 22, lunge: 90, art: 'strike' },
  { wind: 0.10, hit: 0.21, end: 0.38, dmg: 24, lunge: 90, art: 'upslash' },
  { wind: 0.24, hit: 0.36, end: 0.62, dmg: 42, lunge: 170, art: 'strike' }];
const to = (state, anim) => { P.state = state; P.t = 0; if (anim) P.anim = anim; };
function swing(n) { to('attack', 'windup'); P.combo = n; P.queued = false; P.struck = new Set(); Sound.swing(); }
const targets = () => (boss.state !== 'sleep' && boss.hp > 0 ? [...foes, boss] : foes);
const reach = e => e.kind === 'boss' ? 62 : 16;
const tall = e => e.kind === 'boss' ? 170 : e.kind === 'upyr' || e.kind === 'dummy' ? 96 : 70;

function hurt(dmg, fromX, { parry = false, attacker = null, fell = false } = {}) {
  if (P.state === 'dead' || P.state === 'execute') return 'miss';
  if (!fell && (P.inv > 0 || (P.state === 'dodge' && P.t < 0.36))) return 'miss';
  const facing = Math.sign(fromX - P.x || 1) === P.dir;
  if (parry && facing && P.state === 'parry' && P.t < 0.24) {
    Sound.parry(); S.stop = 0.14; S.shake = 0.2; P.inv = 0.5; P.fervour = Math.min(100, P.fervour + 25);
    spray(P.x + P.dir * 22, P.y - 66, SPARK, 34, P.dir, 260);
    if (attacker) { attacker.poise += attacker.kind === 'boss' ? 1 : 3; if (attacker.poise >= (attacker.kind === 'boss' ? 3 : 2)) stagger(attacker); }
    to('parry', 'parry'); P.t = 0.3;
    return 'parried';
  }
  if (!fell && facing && P.state === 'parry' && P.t < 0.5) { dmg = Math.ceil(dmg * 0.35); Sound.block(); spray(P.x + P.dir * 20, P.y - 60, SPARK, 10, -P.dir); P.vx = -P.dir * 110; }
  else { Sound.hurt(); spray(P.x, P.y - 60, BLOOD, 26, Math.sign(P.x - fromX), 190, true); if (!fell) { to('hurt', 'parry'); P.vx = Math.sign(P.x - fromX || -1) * 150; P.vy = -150; P.ground = false; } }
  P.hp -= dmg; if (S.lesson < LESSONS.length) P.hp = Math.max(10, P.hp); S.shake = 0.25; S.stop = 0.07; P.inv = 0.9;
  if (P.hp <= 0) { P.hp = 0; to('dead', 'kneel'); S.deaths++; Sound.death(); }
  else if (fell) { P.x = P.safe; P.y = FLOOR - 30; P.vx = P.vy = 0; to('move', 'idle'); S.fade = 1; }
  return 'hit';
}
function stagger(e) {
  e.state = 'stagger'; e.t = e.kind === 'boss' ? 3.2 : 2.4; e.poise = 0; Sound.roar();
  if (e.kind === 'boss') announce('Добей!', 1.4);
}
function strike(e, dmg, dir) {
  e.hp -= dmg; e.flash = 0.09;
  if (e.training && e.state !== 'stagger') e.hp = Math.max(e.hp, 40);
  if (e.kind === 'dummy') {
    e.hp = e.max; e.wobble = 0.5 * dir; Sound.block(); S.stop = 0.06; spray(e.x, e.y - 55, ['#c9a85a', '#8a6d38', '#e3cc85'], 22, dir, 170);
    if (P.state === 'attack' && P.combo === 2) S.combo = true;
    P.fervour = Math.min(100, P.fervour + 8); return;
  }
  Sound.hit(); S.stop = Math.max(S.stop, dmg > 30 ? 0.11 : 0.06); S.shake = Math.max(S.shake, dmg > 30 ? 0.2 : 0.09);
  const y = e.y - (e.kind === 'boss' ? 90 : e.kind === 'upyr' ? 62 : 40), x = e.x - dir * (e.kind === 'boss' ? 30 : 6);
  spray(x, y, BLOOD, 10 + dmg / 3, dir, 200, true); spray(x, y, WOOD, 8, dir, 150);
  P.fervour = Math.min(100, P.fervour + 8);
  if (e.kind !== 'boss' && e.state !== 'stagger') { e.x += dir * 7; if (dmg > 30) stagger(e); else if (e.state === 'walk' || e.state === 'wind') { e.state = 'recoil'; e.t = 0.25; } }
  if (e.hp <= 0) kill(e);
}
function kill(e) {
  e.hp = 0;
  if (e.kind === 'boss') { e.state = 'dying'; e.t = 3.4; S.slow = 1.6; S.shake = 0.8; Sound.roar(); Sound.toll(); roots = []; foes = []; }
  else { e.state = 'dead'; spray(e.x, e.y - 30, WOOD, 36, 0, 190); spray(e.x, e.y - 30, BLOOD, 24, 0, 190, true); P.fervour = Math.min(100, P.fervour + 12); }
}

function updatePlayer(dt) {
  const axis = (held('KeyD', 'ArrowRight') ? 1 : 0) - (held('KeyA', 'ArrowLeft') ? 1 : 0) || padX;
  P.t += dt; P.inv = Math.max(0, P.inv - dt);
  const free = P.state === 'move';
  const take = a => { if (buffer[a] <= 0) return false; buffer[a] = 0; return true; };

  if (P.state !== 'dead' && P.state !== 'execute') {
    if (free && take('attack')) {
      const prey = targets().find(e => e.state === 'stagger' && Math.abs(e.x - P.x) < reach(e) + 66 && Math.abs(e.y - P.y) < 40);
      if (prey) { to('execute', 'windup'); P.prey = prey; P.dir = Math.sign(prey.x - P.x) || 1; P.done = false; S.zoom = 1; Sound.swing(); }
      else if (!P.ground && held('KeyS', 'ArrowDown')) { to('plunge', 'follow'); P.vx = 0; P.vy = 420; P.struck = new Set(); }
      else { if (axis) P.dir = axis; swing(0); }
    } else if (P.state === 'attack' && buffer.attack > 0 && P.t > SWINGS[P.combo].wind) { buffer.attack = 0; P.queued = true; }
    const cancel = free || (P.state === 'attack' && P.t > SWINGS[P.combo].hit);
    if (cancel && P.ground && take('dodge')) { if (axis) P.dir = axis; to('dodge', 'dodge'); P.dodgeFrom = P.x; Sound.dodge(); }
    else if (cancel && P.ground && take('parry')) { if (axis) P.dir = axis; to('parry', 'parry'); P.vx = 0; }
    else if (free && P.ground && P.flasks > 0 && P.hp < 100 && take('heal')) { to('heal', 'kneel'); P.done = false; P.vx = 0; }
    else if (free && P.ground && Math.abs(P.x - IDOL) < 40 && take('pray')) { to('pray', 'kneel'); P.vx = 0; P.hp = 100; P.flasks = 3; save(IDOL); Sound.heal(); Sound.toll(); announce('Сохранено', 2); }
    else if (free && P.ground && P.fervour >= 50 && take('fire')) { P.fervour -= 50; to('cast', 'kneel'); P.done = false; P.vx = 0; P.inv = 1.2; S.dim = 1.9; Sound.toll(); Sound.heal(); if (S.lesson === 7) S.fired = 0.01; }
    if ((free || cancel) && (P.ground || P.coyote > 0 || P.air > 0) && take('jump')) {
      if (!P.ground && P.coyote <= 0) { P.air--; spray(P.x, P.y - 4, ['#c9c4b6', '#8b8f9e'], 12, 0, 90); }
      P.vy = -340; P.ground = false; P.coyote = 0; to('move'); Sound.jump();
    }
  }

  // horizontal motion by state
  if (P.state === 'move') {
    if (axis) P.dir = axis;
    P.vx += (axis * 150 - P.vx) * Math.min(1, dt * (P.ground ? 14 : 8));
  } else if (P.state === 'attack') {
    const s = SWINGS[P.combo];
    P.vx = P.t > s.wind && P.t < s.hit ? P.dir * s.lunge : P.vx * Math.pow(0.001, dt);
    P.anim = P.t < s.wind ? (P.combo === 1 ? 'follow' : 'windup') : P.combo !== 1 && P.t > s.hit + 0.04 ? 'follow' : s.art;
    if (P.t > s.wind && P.t < s.hit) for (const e of targets()) {
      const dx = (e.x - P.x) * P.dir;
      if (!P.struck.has(e) && dx > -reach(e) && dx < 82 + reach(e) && P.y > e.y - tall(e) && P.y - 90 < e.y) { P.struck.add(e); strike(e, s.dmg, P.dir); }
    }
    if (P.queued && P.t > s.hit + 0.03 && P.combo < 2) { if (axis) P.dir = axis; swing(P.combo + 1); }
    else if (P.t > s.end) to('move');
  } else if (P.state === 'dodge') {
    P.vx = P.dir * (P.t < 0.34 ? 330 : 90);
    if (Math.random() < 0.7) spray(P.x - P.dir * 20, P.y - 2, ['#6d6a72', '#b3ada0'], 1, -P.dir, 60);
    if (P.t > 0.46) to('move');
  } else if (P.state === 'parry') { P.vx *= Math.pow(0.001, dt); if (P.t > 0.5) to('move'); }
  else if (P.state === 'cast') {
    P.vx = 0;
    if (!P.done) {                       // gather light, then loose the bird
      if (Math.random() < 0.9) { const a = Math.random() * 6.28; bits.push({ x: P.x + Math.cos(a) * 70, y: P.y - 55 + Math.sin(a) * 70, vx: -Math.cos(a) * 200, vy: -Math.sin(a) * 200, t: 0.3, c: SPARK[Math.random() * 3 | 0], s: 3, g: 0 }); }
      if (P.t > 0.42) {
        P.done = true; P.anim = 'upslash'; Sound.fire(); Sound.roar(); S.flash = 0.8; S.shake = 0.6; S.stop = 0.12;
        birds.push({ x: P.x - P.dir * 30, y: P.y - 80, dir: P.dir, t: 0, struck: new Set() });
        rings.push({ x: P.x, y: P.y - 55, t: 0 }, { x: P.x, y: P.y - 55, t: -0.12 });
      }
    } else if (P.t > 0.85) to('move');
  }
  else if (P.state === 'hurt') { P.vx *= Math.pow(0.05, dt); if (P.t > 0.35) to('move'); }
  else if (P.state === 'heal') {
    if (!P.done && P.t > 0.55) { P.done = true; S.healed = true; P.flasks--; P.hp = Math.min(100, P.hp + 45); Sound.heal(); spray(P.x, P.y - 50, ['#9be8c8', '#fff'], 20, 0, 90); }
    if (P.t > 0.9) to('move');
  } else if (P.state === 'pray') { if (P.t > 1.4) to('move'); }
  else if (P.state === 'execute') {
    const e = P.prey;
    P.vx = 0; P.x += (e.x - P.dir * (reach(e) + 44) - P.x) * Math.min(1, dt * 12);
    if (!P.done && P.t > 0.5) {
      P.done = true; P.anim = 'strike';
      strike(e, e.kind === 'boss' ? 180 : 999, P.dir);
      spray(e.x - P.dir * 10, e.y - (e.kind === 'boss' ? 110 : 40), BLOOD, 90, P.dir, 320, true);
      S.stop = 0.22; S.shake = 0.45; S.slow = 0.5;
      if (e.kind === 'boss' && e.hp > 0) { e.state = 'walk'; e.t = 1.2; }
    }
    if (P.t > 0.95) { to('move'); P.inv = 0.6; }
  } else if (P.state === 'dead') { P.vx *= Math.pow(0.01, dt); if (P.t > 1.8 && S.mode === 'play') S.mode = 'dead'; }

  // gravity and collision
  const wasGround = P.ground, holding = held('Space', 'KeyW', 'ArrowUp') || pad[0];
  if (P.state !== 'plunge') P.vy = Math.min(520, P.vy + (P.vy < 0 && !holding && P.state === 'move' ? 2200 : GRAV) * dt);
  let ny = P.y + P.vy * dt;
  const left = S.arena ? ARENA + 24 : 30, right = S.arena ? ARENA + W - 24 : S.lesson < LESSONS.length ? LESSONS[S.lesson].gate - 14 : END - 30;
  P.x = Math.max(left, Math.min(right, P.x + P.vx * dt));
  P.ground = false;
  if (P.vy >= 0) {
    for (const [x, y, w] of LEDGES) if (!held('KeyS', 'ArrowDown') && P.x > x - 8 && P.x < x + w + 8 && P.y <= y + 1 && ny >= y) { ny = y; P.ground = true; }
    if (ny >= FLOOR && !inPit(P.x) && P.y <= FLOOR + 6) { ny = FLOOR; P.ground = true; }
  }
  P.y = ny;
  if (P.ground) {
    P.vy = 0; P.air = 1; P.coyote = 0.1;
    if (!wasGround) { Sound.land(); spray(P.x, P.y, ['#6d6a72', '#b3ada0'], 8, 0, 80); }
    if (P.y === FLOOR && !inPit(P.x - 40) && !inPit(P.x + 40)) P.safe = P.x;
  } else P.coyote -= dt;
  if (P.state === 'plunge') {
    for (const e of targets()) if (!P.struck.has(e) && Math.abs(e.x - P.x) < reach(e) + 26 && P.y > e.y - tall(e) - 10) { P.struck.add(e); strike(e, 34, P.dir); }
    if (P.ground) { to('attack', 'follow'); P.combo = 2; P.t = SWINGS[2].hit; S.shake = 0.25; Sound.root(); spray(P.x, P.y, WOOD, 24, 0, 190); }
  }
  if (P.y > H + 90 && P.state !== 'dead') hurt(20, P.x, { fell: true });

  // pick a picture for the free state
  if (P.state === 'move') {
    if (!P.ground) P.anim = 'jump';
    else if (Math.abs(P.vx) > 30) {
      const before = Math.floor(P.clock / STRIDE * 2);
      P.clock += dt * Math.abs(P.vx); P.anim = 'run' + Math.floor(P.clock / STRIDE * 8) % 8;
      if (Math.floor(P.clock / STRIDE * 2) !== before) Sound.step();
    } else { P.anim = 'idle'; P.clock = 0; }
  }
  if (P.state === 'dodge' || (P.state === 'attack' && P.combo === 2 && P.t > 0.2)) P.trail.push({ x: P.x, y: P.y, anim: P.anim, dir: P.dir, t: 0.22 });
  for (const g of P.trail) g.t -= dt;
  P.trail = P.trail.filter(g => g.t > 0);
}

/* ---------- enemies ---------- */
function updateSapling(e, dt) {
  if (e.kind === 'dummy') { e.flash = Math.max(0, e.flash - dt); e.wobble *= Math.pow(0.04, dt); return; }
  const upyr = e.kind === 'upyr';
  e.t -= dt; e.flash = Math.max(0, e.flash - dt);
  const dx = P.x - e.x, dist = Math.abs(dx), sees = dist < 190 && Math.abs(P.y - e.y) < 70 && P.state !== 'dead';
  const move = v => { const nx = e.x + v * dt; if (!inPit(nx + Math.sign(v) * 22)) e.x = nx; };
  if (e.state === 'walk') {
    if (sees) { e.dir = Math.sign(dx) || 1; if (dist > (upyr ? 66 : 52)) move(e.dir * (upyr ? 34 : 48)); else if (e.t <= 0) { e.state = 'wind'; e.t = upyr ? 0.75 : 0.55; } }
    else { if (Math.abs(e.x - e.home) > e.range) e.dir = Math.sign(e.home - e.x); move(e.dir * 22); }
  } else if (e.state === 'wind' && e.t <= 0) { e.state = 'bite'; e.t = 0.28; e.hitDone = false; Sound.swing(); }
  else if (e.state === 'bite') {
    move(e.dir * (upyr ? 130 : 190));
    if (!e.hitDone && Math.abs(P.x - e.x) < (upyr ? 58 : 40) && Math.abs(P.y - e.y) < 60) {
      const r = hurt(e.training ? 6 : upyr ? 22 : 16, e.x, { parry: true, attacker: e });
      if (r !== 'miss') e.hitDone = true;
      if (r === 'parried' && e.state === 'bite') { e.state = 'recoil'; e.t = 0.9; }
    }
    if (e.state === 'bite' && e.t <= 0) { e.state = 'walk'; e.t = 0.9; }
  } else if ((e.state === 'recoil' || e.state === 'stagger') && e.t <= 0) { e.state = 'walk'; e.t = 0.5; }
}

function bossNext() {
  const dist = Math.abs(P.x - boss.x), options = dist < 150 ? ['claw', 'claw', 'roots', 'leap'] : ['roots', 'leap', 'walk'];
  let pick = options[Math.random() * options.length | 0];
  if (pick === boss.last) pick = options[(options.indexOf(pick) + 1) % options.length];
  boss.last = pick; boss.hitDone = false;
  boss.dir = Math.sign(P.x - boss.x) || boss.dir;
  const fast = boss.phase === 2 ? 0.75 : 1;
  if (pick === 'claw') { boss.state = 'clawWind'; boss.t = 0.75 * fast; Sound.roar(); }
  else if (pick === 'roots') { boss.state = 'rootWind'; boss.t = 0.8 * fast; }
  else if (pick === 'leap') { boss.state = 'leapWind'; boss.t = 0.65 * fast; }
  else { boss.state = 'walk'; boss.t = 0.9; }
}
function updateBoss(dt) {
  const b = boss;
  b.t -= dt; b.flash = Math.max(0, b.flash - dt); b.hold = Math.max(0, (b.hold || 0) - dt);
  if (b.state === 'sleep') {
    if (P.x > ARENA + 130) { S.arena = true; b.state = 'intro'; b.t = 2.4; Sound.roar(); Sound.toll(); announce('Леший', 2.4); S.shake = 0.6; }
    return;
  }
  if (b.state === 'dying') {
    if (Math.random() < 0.8) spray(b.x + (Math.random() - 0.5) * 140, b.y - Math.random() * 160, ['#ffad42', '#ffe39a', '#3a2c30'], 4, 0, 120);
    if (b.t <= 0) { b.state = 'gone'; S.mode = 'win'; S.time2 = S.time - S.start; save(80); }
    return;
  }
  if (b.state === 'gone') return;
  if (P.state === 'dead') return;
  if (b.phase === 1 && b.hp < b.max / 2 && b.state !== 'stagger') {
    b.phase = 2; b.state = 'intro'; b.t = 1.6; Sound.roar(); S.shake = 0.7; announce('Бор пробуждается', 1.6);
    foes = [ARENA + 60, ARENA + W - 60].map(x => ({ x, y: FLOOR, home: x, range: 60, hp: 30, max: 30, dir: 1, state: 'walk', t: 1.5, flash: 0, poise: 0, kind: 'sapling' }));
  }
  const speed = b.phase === 2 ? 1.3 : 1;
  const clamp = () => { b.x = Math.max(ARENA + 80, Math.min(ARENA + W - 80, b.x)); };
  const touch = (range, dmg, parry) => {
    if (b.hitDone) return;
    const dx = (P.x - b.x) * b.dir;
    if (dx > -50 && dx < range && P.y > FLOOR - 110) { if (hurt(dmg, b.x, { parry, attacker: b }) !== 'miss') b.hitDone = true; }
  };
  if (b.state === 'intro' && b.t <= 0) { b.state = 'walk'; b.t = 0.5; }
  else if (b.state === 'walk') {
    b.dir = Math.sign(P.x - b.x) || 1;
    if (Math.abs(P.x - b.x) > 110) { b.x += b.dir * 55 * speed * dt; clamp(); }
    if (b.t <= 0) bossNext();
  } else if (b.state === 'clawWind' && b.t <= 0) { b.state = 'claw'; b.t = 0.3; Sound.swing(); }
  else if (b.state === 'claw') {
    b.x += b.dir * 210 * speed * dt; clamp(); touch(170, 26, true);
    if (b.t <= 0 && b.state === 'claw') { b.state = 'rest'; b.t = b.phase === 2 ? 0.55 : 0.95; b.hold = 0.45; }
  } else if (b.state === 'rootWind' && b.t <= 0) {
    Sound.root(); S.shake = 0.35;
    const lines = b.phase === 2 ? [b.dir, -b.dir] : [b.dir];
    for (const d of lines) for (let i = 0; i < 9; i++) { const x = b.x + d * (80 + i * 58); if (x > ARENA && x < ARENA + W) roots.push({ x, delay: 0.35 + i * 0.11, t: 0, hit: false }); }
    b.state = 'rest'; b.t = 1.5;
  } else if (b.state === 'leapWind' && b.t <= 0) {
    b.state = 'leap'; b.vy = -430; b.vx = (Math.max(ARENA + 90, Math.min(ARENA + W - 90, P.x)) - b.x) / 0.96;
  } else if (b.state === 'leap') {
    b.vy += GRAV * dt; b.x += b.vx * dt; b.y += b.vy * dt; clamp();
    if (b.y >= FLOOR && b.vy > 0) {
      b.y = FLOOR; Sound.root(); S.shake = 0.6; spray(b.x, FLOOR, WOOD, 40, 0, 260);
      if (Math.abs(P.x - b.x) < 100 && P.y > FLOOR - 30) hurt(30, b.x);
      roots.push({ x: b.x - 100, delay: 0.3, t: 0, hit: false }, { x: b.x + 100, delay: 0.3, t: 0, hit: false });
      b.state = 'rest'; b.t = b.phase === 2 ? 0.7 : 1.2;
    }
  } else if ((b.state === 'rest' || b.state === 'stagger') && b.t <= 0) { b.state = 'walk'; b.t = b.phase === 2 ? 0.2 : 0.6; }
}

function burn(e, dmg) {
  if (e.kind === 'dummy') { e.wobble = 0.3; e.flash = 0.1; return; }
  e.hp -= dmg; e.flash = 0.1; spray(e.x, e.y - 40, SPARK, 8, 0, 130);
  if (e.training && e.state !== 'stagger') e.hp = Math.max(e.hp, 40);
  if (e.hp <= 0) kill(e);
}
function ember(x, y, n, spread, lift = 60) {
  for (let i = 0; i < n; i++) bits.push({ x: x + (Math.random() - 0.5) * spread, y: y + (Math.random() - 0.5) * spread, vx: (Math.random() - 0.5) * 60, vy: -Math.random() * lift,
    t: 0.3 + Math.random() * 0.8, c: ['#fff6c8', '#ffd35a', '#ff8a2a', '#d8401f'][Math.random() * 4 | 0], s: 1 + (Math.random() * 3 | 0), g: -30, glow: true });
}
function updateFire(dt) {
  for (const b of birds) {
    b.t += dt; b.x += b.dir * (180 + Math.min(1, b.t * 2) * 260) * dt; b.y += (FLOOR - 92 + Math.sin(b.t * 9) * 12 - b.y) * Math.min(1, dt * 5);
    ember(b.x - b.dir * 50, b.y + 6, 7, 40); ember(b.x, b.y, 2, 60);
    const gx = Math.round(b.x / 22);
    if (gx !== b.last && !inPit(b.x)) { b.last = gx; flames.push({ x: b.x, t: 0, tick: 0.2 + Math.random() * 0.2 }); }
    for (const e of targets()) if (!b.struck.has(e) && Math.abs(e.x - b.x) < reach(e) + 40) { b.struck.add(e); burn(e, e.kind === 'boss' ? 90 : 70); S.stop = 0.09; S.shake = 0.4; Sound.hit(); rings.push({ x: e.x, y: e.y - 60, t: 0 }); }
    if (b.t > 1.5) { ember(b.x, b.y, 80, 70, 160); rings.push({ x: b.x, y: b.y, t: 0 }); Sound.fire(); }
  }
  birds = birds.filter(b => b.t <= 1.5);
  for (const f of flames) {
    f.t += dt; f.tick -= dt;
    if (Math.random() < 0.15) ember(f.x, FLOOR - 16, 1, 14, 90);
    if (f.tick <= 0) { f.tick = 0.5; for (const e of targets()) if (Math.abs(e.x - f.x) < 12 && e.y > FLOOR - 40) burn(e, 4); }
  }
  flames = flames.filter(f => f.t < 1.4);
  for (const r of rings) r.t += dt;
  rings = rings.filter(r => r.t < 0.5);
}
function update(dt) {
  S.time += dt;
  if (S.mode === 'cutscene') return updateCutscene(dt);
  if (S.mode !== 'play') return;
  S.bannerT -= dt; S.fade = Math.max(0, S.fade - dt * 1.5); S.dim = Math.max(0, S.dim - dt); S.flash = Math.max(0, S.flash - dt * 3); S.shake = Math.max(0, S.shake - dt);
  if (S.stop > 0) { S.stop -= dt; return; }
  if (S.slow > 0) { S.slow -= dt; dt *= 0.35; }
  S.zoom = P.state === 'execute' ? 1 : Math.max(0, S.zoom - dt * 3);
  for (const k in buffer) buffer[k] = Math.max(0, buffer[k] - dt);
  updatePlayer(dt);
  updateTraining(dt);
  for (const e of foes) updateSapling(e, dt);
  foes = foes.filter(e => e.state !== 'dead');
  updateBoss(dt);
  updateFire(dt);
  for (const r of roots) {
    if (r.delay > 0) { r.delay -= dt; if (Math.random() < 0.4) spray(r.x, FLOOR, ['#4a3b34', '#8a7a68'], 1, 0, 70); if (r.delay <= 0) { Sound.root(); spray(r.x, FLOOR, WOOD, 10, 0, 150); } continue; }
    r.t += dt;
    if (!r.hit && r.t < 0.3 && Math.abs(P.x - r.x) < 20 && P.y > FLOOR - 60) r.hit = hurt(20, r.x) !== 'miss';
  }
  roots = roots.filter(r => r.t < 0.7);
  for (const p of bits) {
    p.t -= dt; p.vy += p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt;
    if (p.stain && p.y >= FLOOR && p.vy > 0 && !inPit(p.x)) { p.t = 0; if (stains.length < 260) stains.push({ x: p.x, y: FLOOR + Math.random() * 7 | 0, s: p.s + 1 }); }
  }
  bits = bits.filter(p => p.t > 0);
  const goal = S.arena ? ARENA : Math.max(0, Math.min(END - W, P.x - W / 2 + P.dir * 60));
  cam += (goal - cam) * Math.min(1, dt * 4);
}

/* ---------- drawing ---------- */
const R = (x, y, w, h, c) => { ctx.fillStyle = c; ctx.fillRect(Math.round(x), Math.round(y), w, h); };
function parallax(name, speed, y = 0) {
  const i = img[name], off = ((cam * speed) % i.width + i.width) % i.width;
  for (let x = -off; x < W; x += i.width) ctx.drawImage(i, Math.round(x), y);
}
function fog(y, speed, alpha, color) {
  for (let i = 0; i < 9; i++) {
    const x = ((i * 137 + S.time * speed - cam * 0.5) % (W + 300) + W + 300) % (W + 300) - 150;
    ctx.fillStyle = `rgba(${color},${alpha})`;
    for (let k = 0; k < 4; k++) ctx.fillRect(Math.round(x - 70 + k * 14), Math.round(y + k * 5 + Math.sin(i * 2 + S.time * 0.4) * 5), 160 - k * 20, 5);
  }
}
function place(name, x, bottom, flip = false) {
  const i = img[name], sx = Math.round(x - cam - i.width / 2);
  if (sx > W || sx + i.width < 0) return;
  ctx.save(); ctx.translate(sx + (flip ? i.width : 0), Math.round(bottom - i.height)); ctx.scale(flip ? -1 : 1, 1); ctx.drawImage(i, 0, 0); ctx.restore();
}
function scenery() {
  ctx.drawImage(img.sky, -Math.round(cam * (img.sky.width - W) / (END - W)), 0);
  fog(250, 5, 0.09, '190,196,208');
  parallax('mid', 0.3, FLOOR + 10 - img.mid.height);
  fog(268, -9, 0.11, '170,176,192');
  for (const [x, n, f] of [[140, 'cross'], [210, 'cross2'], [600, 'cross2', 1], [1030, 'cross'], [1280, 'cross2'], [1640, 'cross', 1], [2060, 'cross2'], [2110, 'cross'], [2890, 'cross2', 1], [3060, 'cross'], [3620, 'cross2'], [3820, 'cross']]) place(n, x, FLOOR + 6, f);
  place('idol', 250, FLOOR + 4); place('idol', 2720, FLOOR + 4); place('idol', IDOL, FLOOR + 4); place('idol', ARENA - 20, FLOOR + 4, true);
  for (const [x, n, drop] of [[300, 'bell', 14], [1000, 'bell2', -6], [1560, 'bell', 0], [2250, 'bell2', 20], [2960, 'bell', 0], [3480, 'bell2', 14], [4100, 'bell', -12], [4400, 'bell2', 6]]) {
    const sx = x - cam * 1.0, i = img[n];
    if (sx < -60 || sx > W + 60) continue;
    ctx.save(); ctx.translate(Math.round(sx), drop - 8); ctx.rotate(Math.sin(S.time * 1.1 + x) * 0.05); ctx.drawImage(i, -i.width / 2, 0); ctx.restore();
  }
  // the idol flame marks the checkpoint
  const fx = IDOL - cam + 26;
  R(fx - 7, FLOOR - 8, 14, 8, '#15101a'); R(fx - 6, FLOOR - 8, 12, 2, '#7d6248');
  for (let i = 0; i < 12; i++) { const k = (S.time * (1.2 + i % 3 * 0.3) + i * 0.31) % 1; R(fx + Math.sin(i * 2 + S.time * 4) * 5 * (1 - k), FLOOR - 10 - k * (checkpoint === IDOL ? 26 : 10), k < 0.5 ? 3 : 2, k < 0.5 ? 3 : 2, k < 0.3 ? '#fff0b0' : k < 0.65 ? '#e98a32' : '#8e2b22'); }
}
function ground() {
  const g = img.ground, start = Math.floor(cam / g.width) * g.width;
  for (let x = start; x < cam + W; x += g.width) ctx.drawImage(g, Math.round(x - cam), FLOOR - 9);
  R(0, FLOOR + 22, W, H - FLOOR - 22, '#0d0a10');
  for (let i = Math.floor(cam / 23); i < (cam + W) / 23 + 1; i++) { const h = (i * 7919) % 41; R(i * 23 - cam, FLOOR + 22 + h % 26, 3 + h % 7, 2, h % 3 ? '#1c171f' : '#2a2228'); }
  for (const [a, b] of PITS) {
    const x = a - cam;
    R(x, FLOOR - 10, b - a, H - FLOOR + 10, '#07050a');
    R(x - 3, FLOOR - 2, 3, 60, '#2a2026'); R(x + b - a, FLOOR - 2, 3, 60, '#2a2026');
    for (let i = 6; i < b - a - 4; i += 11) for (let k = 0; k < 24; k++) R(x + i + Math.sin(i + k * 0.3) * 2, H - 4 - k - i % 3 * 4, Math.max(1, 4 - k / 7 | 0), 1, k > 18 ? '#8a7a6a' : '#3a2c30');
  }
  for (const s of stains) R(s.x - cam, s.y, s.s + 1, 2, '#4d0b10');
  for (const [lx, y, w] of LEDGES) {
    const x = Math.round(lx - cam);
    // the same log paving as the floor, hung on chains
    for (const cx of [x + 8, x + w - 10]) for (let k = y - 6; k > 0; k -= 7) { R(cx, k, 2, 5, '#17121a'); R(cx, k, 1, 4, '#4a434c'); }
    R(x - 2, y - 2, w + 4, 17, '#0d0a10');
    ctx.drawImage(img.ground, 40, 7, w, 14, x, y - 1, w, 14);
    for (let i = 9; i < w; i += 19) R(x + i, y + 15, 2, 3 + i % 7, '#17121a');
  }
}
/** draws a hero frame with its hips on x and feet on y; idle breathes by lifting the upper body */
function hero(anim, x, y, dir, alpha = 1, tintWhite = false) {
  const i = tintWhite ? white[anim] : img['hero_' + anim], [px, py] = pivot[anim];
  ctx.save(); ctx.globalAlpha = alpha; ctx.translate(Math.round(x - cam), Math.round(y)); ctx.scale(dir, 1);
  if (anim === 'idle') {
    const lift = Math.sin(S.time * 2.4) > 0.2 ? 1 : 0, cut = 62;
    ctx.drawImage(i, 0, 0, i.width, cut, -px, -py - lift, i.width, cut);
    ctx.drawImage(i, 0, cut - 1, i.width, i.height - cut + 1, -px, -py + cut - 1, i.width, i.height - cut + 1);
  } else ctx.drawImage(i, -px, -py);
  ctx.restore();
}
function crescent(cx, cy, dir, r, from, to_, alpha) {
  for (let k = 0; k <= 90; k++) {
    const t = k / 90, a = from + (to_ - from) * t, w = 3 + 17 * Math.sin(t * Math.PI);
    for (let d = 0; d < w; d += 3) R(cx + Math.cos(a) * (r - d) * dir, cy + Math.sin(a) * (r - d) * 0.8, 3, 3, `rgba(${d < 5 ? '255,250,230' : d < 11 ? '205,200,190' : '130,135,150'},${alpha * (0.15 + t * 0.45)})`);
  }
}
function drawHero() {
  for (const g of P.trail) hero(g.anim, g.x, g.y, g.dir, g.t * 1.4, true);
  if (P.ground) R(P.x - cam - 22, P.y - 1, 44, 3, '#0007');
  let y = P.y;
  hero(P.anim, P.x, y, P.dir, P.inv > 0 && P.state === 'move' && Math.floor(P.inv * 16) % 2 ? 0.4 : 1);
  if (P.state === 'hurt' && P.t < 0.09) hero(P.anim, P.x, y, P.dir, 0.9, true);
  const cx = P.x - cam, cy = P.y - 56;
  if (P.state === 'attack') {
    const s = SWINGS[P.combo], k = (P.t - s.wind) / (s.hit - s.wind + 0.06);
    if (k > 0 && k < 1) P.combo === 1 ? crescent(cx, cy, P.dir, 82, 1.5, -1.3, 1 - k * 0.7) : crescent(cx, cy, P.dir, P.combo ? 112 : 92, -2.1, 0.7, 1 - k * 0.7);
  }
  if (P.state === 'parry' && P.t < 0.24) R(cx + P.dir * 30 - 1, P.y - 92 - 4, 2, 10, '#fff'), R(cx + P.dir * 30 - 5, P.y - 92, 10, 2, '#fff');
}
function foePicture(e) {
  if (e.kind === 'sapling') return 'sapling';
  if (e.kind === 'upyr') return 'upyr_idle';
  if (['intro', 'clawWind', 'rootWind', 'leapWind', 'leap'].includes(e.state)) return 'leshy_wind';
  if (e.state === 'claw' || e.state === 'stagger' || e.hold > 0) return 'leshy_claw';
  return 'leshy_idle';
}
function drawFoe(e) {
  if (e.kind === 'dummy') {
    const i = img.dummy;
    ctx.save(); ctx.translate(Math.round(e.x - cam), FLOOR + 2); ctx.rotate(e.wobble * Math.sin(S.time * 24) * 0.5 + e.wobble * 0.2); ctx.drawImage(i, -i.width / 2, -i.height); ctx.restore();
    return;
  }
  const isBoss = e.kind === 'boss', upyr = e.kind === 'upyr';
  if (isBoss && e.state === 'gone') return;
  const name = foePicture(e), sprite = img[name], [ax, ay] = pivot[name];
  const x = e.x - cam, h = sprite.height;
  if (x < -240 || x > W + 240) return;
  // a little puppet motion on top of the drawn poses
  let rot = 0, sx = 1, sy = 1 + Math.sin(S.time * (isBoss ? 2 : 4) + e.x * 0.01) * 0.012, dy = 0, dx = 0;
  const k = e.state;
  if (k === 'walk') { rot = Math.sin(S.time * (isBoss ? 4 : 8)) * 0.03; dy = -Math.abs(Math.sin(S.time * (isBoss ? 4 : 8))) * (isBoss ? 4 : 2); }
  if (k === 'wind') { rot = -0.16; dx = -6; sy *= 1.04; }
  if (k === 'bite') { rot = 0.26; dx = 10; sx = 1.08; sy *= 0.93; }
  if (k === 'clawWind' || k === 'intro') dx = Math.sin(S.time * 47) * 2;
  if (k === 'rootWind') { sy *= 1.06; dx = Math.sin(S.time * 60) * 2; }
  if (k === 'leapWind') { sy *= 0.86; sx = 1.08; }
  if (k === 'stagger') { sy *= 0.9; rot = 0.06 + Math.sin(S.time * 5) * 0.02; }
  if (k === 'recoil') rot = -0.2;
  const wide = isBoss ? 130 : upyr ? 34 : 40;
  if (e.y >= FLOOR) R(x - wide / 2, FLOOR - 2, wide, 4, '#0008');
  ctx.save();
  // the leshy is painted facing left, the upyr facing right
  ctx.translate(Math.round(x + dx * e.dir), Math.round(e.y + dy + (isBoss ? 5 : 2))); ctx.scale(upyr ? e.dir : -e.dir, 1); ctx.rotate(upyr ? rot : -rot); ctx.scale(sx, sy);
  if (k === 'sleep') ctx.globalAlpha = 0.6;
  if (k === 'dying') ctx.globalAlpha = Math.max(0, e.t / 3.4);
  ctx.drawImage(sprite, -ax, -ay);
  if (e.flash > 0) { ctx.globalAlpha = 0.7; ctx.drawImage(white[name], -ax, -ay); }
  ctx.restore();
  if (upyr && k === 'bite') crescent(x, e.y - 50, e.dir, 52, -1.7, 1.1, 0.7);
  if (k === 'wind' || k === 'clawWind') { // a glint: this blow can be parried
    const gx = x + e.dir * (isBoss ? 72 : upyr ? 16 : 24), gy = e.y - (isBoss ? 128 : upyr ? 84 : 52), r = 4 + Math.sin(S.time * 30) * 2;
    R(gx - 1, gy - r, 2, r * 2, '#fff'); R(gx - r, gy - 1, r * 2, 2, '#fff');
  }
  const top = isBoss ? e.y - 190 : upyr ? e.y - 108 : e.y - h - 6;
  if (k === 'stagger') for (let i = 0; i < 4; i++) R(x + Math.cos(S.time * 5 + i * 1.57) * 22, top + Math.sin(S.time * 5 + i * 1.57) * 5, 3, 3, '#ffe39a');
  else if (!isBoss && e.hp < e.max && e.hp > 0) { R(x - 17, top, 34, 4, '#000'); R(x - 16, top + 1, Math.round(32 * e.hp / e.max), 2, '#a4201f'); }
}
function effects() {
  for (const r of roots) {
    const x = r.x - cam;
    if (r.delay > 0) { R(x - 14, FLOOR - 2, 28, 2, Math.floor(S.time * 14) % 2 ? '#c2442a' : '#6e1c1a'); continue; }
    const hgt = Math.min(1, r.t / 0.08) * (r.t > 0.45 ? 1 - (r.t - 0.45) / 0.25 : 1) * 66;
    for (const [off, scale, bend] of [[-9, 0.65, -1], [0, 1, 0.5], [9, 0.55, 1]]) for (let k = 0; k < hgt * scale; k++) {
      const w = Math.max(1, Math.round(8 * (1 - k / (hgt * scale)))), px = x + off + bend * (k / 10) ** 1.5;
      R(px - w / 2 - 1, FLOOR - k, w + 2, 1, '#07050a'); R(px - w / 2, FLOOR - k, w, 1, k % 9 < 2 ? '#6a4a38' : '#2b2029');
    }
  }
  for (const p of bits) if (!p.glow) R(p.x - cam, p.y, p.s, p.s, p.c);
}
/* training props: thorn walls, the spark and the slide trap */
function thorns(x, height, width = 18) {
  for (let i = 0; i < 5; i++) {
    const bx = x + (i - 2) * width / 4, h = height * (1 - Math.abs(i - 2) * 0.16);
    for (let k = 0; k < h; k += 1) {
      const w = Math.max(1, Math.round(7 * (1 - k / h))), px = bx + Math.sin(k * 0.09 + i * 2) * 5;
      R(px - w / 2 - 1, FLOOR - k, w + 2, 1, '#07050a'); R(px - w / 2, FLOOR - k, w, 1, k % 11 < 2 ? '#7a4e38' : '#2e222c');
      if (k % 17 === 8) R(px + (i % 2 ? w / 2 : -w / 2 - 4), FLOOR - k, 4, 1, '#8a6a5a');
    }
  }
}
function training() {
  LESSONS.forEach((l, i) => {
    if (i < S.lesson - 1 || LESSONS[i + 1]?.gate === l.gate) return;
    const x = l.gate - cam, open = i < S.lesson ? 1 : i === S.lesson && S.lessonWait > 0 ? 1 - S.lessonWait / 0.8 : 0;
    if (x > -30 && x < W + 30 && open < 1) thorns(x, 190 * (1 - open), 34);
  });
  if (S.lesson <= 1 && !S.gotSpark) {
    const x = SPARK_AT[0] - cam, y = SPARK_AT[1] + Math.sin(S.time * 3) * 4;
    ctx.globalCompositeOperation = 'lighter'; glow(x, y, 26, 'rgba(255,180,60,.7)'); ctx.globalCompositeOperation = 'source-over';
    for (let k = 0; k < 12; k++) { const w = Math.round(Math.sin(k / 12 * Math.PI) * 3); R(x - w + (6 - k) * 0.6, y - 6 + k, w * 2 + 1, 1, k < 5 ? '#fff6c8' : '#ff9a30'); }
  }
  if (S.lesson === 3) thorns(THORNS - cam, S.time % 1.6 < 1.1 ? 46 + Math.sin(S.time * 40) * 2 : 8, 60);
}
function glow(x, y, r, color) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
}
/* everything that gives off light is drawn over the darkened world */
function fireLayer() {
  if (S.dim > 0) R(0, 0, W, H, `rgba(6,2,12,${Math.min(1, S.dim * 2) * 0.55})`);
  ctx.globalCompositeOperation = 'lighter';
  for (const f of flames) {
    const x = f.x - cam, life = Math.min(1, f.t * 8) * Math.max(0, 1 - f.t / 1.4);
    glow(x, FLOOR - 4, 30, `rgba(255,120,30,${0.25 * life})`);
    for (let i = 0; i < 5; i++) {
      const h = (10 + ((i * 29 + f.x | 0) % 26)) * life * (0.75 + Math.sin(S.time * 17 + i * 2 + f.x) * 0.25);
      for (let k = 0; k < h; k += 2) { const w = Math.max(1, 5 * (1 - k / h)); R(x - 10 + i * 4 + Math.sin(S.time * 11 + k * 0.2 + i) * 2 - w / 2, FLOOR - k, w, 2, k < h * 0.3 ? '#b8651a' : k < h * 0.65 ? '#9a3612' : '#5a120c'); }
    }
  }
  for (const b of birds) {
    const x = b.x - cam, y = b.y, i = Math.floor(b.t * 9) % 2 ? img.bird_down : img.bird_up;
    const size = Math.min(1.25, 0.3 + b.t * 3.5), fade = Math.min(1, (1.5 - b.t) * 4);
    glow(x, y, 150, `rgba(255,130,30,${0.4 * fade})`); glow(x, FLOOR, 90, `rgba(255,150,40,${0.3 * fade})`);
    ctx.save(); ctx.translate(x, y); ctx.scale(b.dir * size, size);
    for (let n = 3; n > 0; n--) { ctx.globalAlpha = fade * 0.16 * (4 - n); ctx.drawImage(i, -i.width * 0.6 - n * 26, -i.height / 2); }
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = fade; ctx.drawImage(i, -i.width * 0.6, -i.height / 2);
    ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = fade * (0.35 + Math.sin(S.time * 30) * 0.15); ctx.drawImage(i, -i.width * 0.6, -i.height / 2);
    ctx.restore(); ctx.globalCompositeOperation = 'lighter';
  }
  for (const p of bits) if (p.glow) { R(p.x - cam, p.y, p.s, p.s, p.c); if (p.s > 2) R(p.x - cam - 1, p.y - 1, p.s + 2, p.s + 2, 'rgba(255,110,20,.25)'); }
  for (const r of rings) {
    if (r.t < 0) continue;
    const rad = 14 + r.t * 420, a = 1 - r.t * 2;
    for (let k = 0; k < 90; k++) { const t = k / 90 * 6.283; R(r.x - cam + Math.cos(t) * rad, r.y + Math.sin(t) * rad * 0.62, 3, 3, `rgba(255,${190 + (k % 3) * 25},90,${a})`); }
  }
  if (P.state === 'cast' && !P.done) glow(P.x - cam, P.y - 55, 40 + P.t * 130, 'rgba(255,190,70,.55)');
  ctx.globalCompositeOperation = 'source-over';
  if (S.flash > 0) R(0, 0, W, H, `rgba(255,226,170,${S.flash * 0.75})`);
}
function weather() {
  for (const a of ash) {
    const x = ((a.x + Math.sin(S.time * 0.7 + a.p) * 20 - cam * 0.4) % W + W) % W, y = (a.y + S.time * a.v) % H;
    R(x, y, a.s, a.s, a.p > 6 ? '#e98a32aa' : '#cfc8ba77');
  }
  // foreground roots pass faster than the world
  for (let i = 0; i < 10; i++) {
    const x = i * 390 + 120 - cam * 1.35;
    if (x < -90 || x > W + 90) continue;
    for (let k = 0; k < 44; k++) { R(x + Math.sin(k * 0.19 + i) * 9 - 3, H - k, Math.max(1, 9 - k / 5 | 0), 1, '#040306'); R(x + 26 + k * 0.7, H - k * 0.6, Math.max(1, 6 - k / 8 | 0), 2, '#040306'); }
  }
  const v = ctx.createRadialGradient(W / 2, H * 0.55, 150, W / 2, H * 0.55, 420);
  v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${S.arena ? 0.82 : 0.7})`);
  ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  if (boss.phase === 2 && boss.hp > 0) { ctx.fillStyle = 'rgba(120,20,20,0.10)'; ctx.fillRect(0, 0, W, H); }
}
function frame(x, y, w, h) { R(x - 2, y - 2, w + 4, h + 4, '#0b080c'); R(x - 1, y - 1, w + 2, h + 2, '#8b7348'); R(x, y, w, h, '#1c1218'); }
function hud() {
  // ornate medallion, life, fervour, flasks
  for (let j = -15; j <= 15; j++) { const w = 15 - Math.abs(j); R(24 - w - 1, 24 + j, w * 2 + 2, 1, '#8b7348'); if (w > 1) R(24 - w + 1, 24 + j, w * 2 - 2, 1, '#2a1a1c'); }
  for (let k = 0; k < 16; k++) { const w = Math.round(Math.sin(k / 16 * Math.PI) * 4); R(24 - w + (8 - k) * 0.6, 16 + k, w * 2 + 1, 1, k < 6 ? '#ffe39a' : '#e98a32'); }
  frame(42, 16, 160, 7); R(42, 16, Math.round(160 * P.hp / 100), 7, '#8e1f22'); R(42, 16, Math.round(160 * P.hp / 100), 2, '#c9433c');
  frame(42, 28, 110, 4); R(42, 28, Math.round(110 * P.fervour / 100), 4, P.fervour >= 50 ? '#e0b45a' : '#7a6236');
  R(97, 27, 1, 6, '#d9cfb8');
  for (let i = 0; i < 3; i++) { const x = 44 + i * 14, on = i < P.flasks; R(x + 2, 36, 4, 3, '#8b7348'); R(x, 39, 8, 9, '#0b080c'); R(x + 1, 40, 6, 7, on ? '#4fae93' : '#2a242c'); if (on) R(x + 2, 41, 2, 3, '#c5f4e2'); }
  if (S.arena && boss.hp > 0 && boss.state !== 'sleep') {
    frame(120, 334, 400, 6); R(120, 334, Math.round(400 * boss.hp / boss.max), 6, '#8e1f22'); R(120, 334, Math.round(400 * boss.hp / boss.max), 2, '#c9433c');
    ctx.fillStyle = '#d9cfb8'; ctx.font = '12px Georgia, serif'; ctx.textAlign = 'center'; ctx.fillText('ЛЕШИЙ, ХОЗЯИН МЁРТВОГО БОРА', W / 2, 328);
    for (let i = 0; i < 3; i++) R(526 + i * 9, 334, 6, 6, i < boss.poise ? '#ffe39a' : '#3a3038');
  }
}

/* ---------- text layer ---------- */
const overlay = document.getElementById('overlay'), banner = document.getElementById('banner'), tip = document.getElementById('tip');
let shown = '';
function texts() {
  let html = '', hint = '';
  if (S.mode === 'menu') html = `<h1>Перо Жар-птицы</h1><p class="red">Мёртвый бор</p><p>${!ready ? 'Загрузка…' : checkpoint >= IDOL ? 'Enter — продолжить у идола · N — сначала' : 'Нажмите Enter или щёлкните'}</p>
    <p class="keys">A/D — идти · Пробел — прыжок · J / ЛКМ — меч · S+J в прыжке — удар вниз · Shift — скольжение<br>K / ПКМ — парирование · Q — живая вода · E — молитва · I — пламя пера · P — пауза · M — звук</p>`;
  else if (S.mode === 'pause') html = '<h1>Пауза</h1><p>Enter — продолжить</p>';
  else if (S.mode === 'dead') html = '<h1 style="color:#a8322e">Витязь пал</h1><p>Enter — восстать</p>';
  else if (S.mode === 'win') html = `<h1>Бор свободен</h1><p>Леший рассыпался углями, и в пепле тлеет след Жар-птицы.</p><p class="keys">Время: ${Math.floor(S.time2 / 60)}:${String(Math.floor(S.time2 % 60)).padStart(2, '0')} · смертей: ${S.deaths}</p><p>Enter — в меню</p>`;
  else if (S.mode === 'cutscene') html = `<p class="line">${SLIDES[S.slide].text.slice(0, Math.floor(S.slideT * 26))}</p><p class="keys">Enter — дальше · Esc — пропустить</p>`;
  else if (S.lesson < LESSONS.length) hint = `Урок ${S.lesson + 1} из ${LESSONS.length} · ${LESSONS[S.lesson].name}\n${LESSONS[S.lesson].text}\nT — пропустить обучение`;
  else if (!S.arena) { const t = TIPS.find(([x]) => Math.abs(x - P.x) < 70); hint = t ? t[1] : ''; }
  const title = S.mode === 'play' && S.bannerT > 0 ? S.banner : '';
  if (S.mode === 'play' && !document.hasFocus()) hint = 'Щёлкните по игре, чтобы включить клавиатуру';
  const key = html + hint + title;
  if (key === shown) return;
  shown = key;
  overlay.innerHTML = html; overlay.hidden = !html; overlay.className = S.mode === 'menu' ? '' : S.mode === 'cutscene' ? 'story' : 'center';
  tip.textContent = hint;
  if (title) banner.textContent = title;
  banner.style.opacity = title ? 1 : 0;
}

function render() {
  if (!ready) return;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.imageSmoothingEnabled = false;
  if (S.mode === 'menu') { ctx.drawImage(img.title || img.sky, 0, 0, W, H); texts(); return; }
  if (S.mode === 'cutscene') { cutscene(); texts(); return; }
  ctx.save();
  if (S.zoom > 0) { const z = 1 + 0.35 * S.zoom, fx = P.x - cam + P.dir * 40, fy = P.y - 70; ctx.translate(fx, fy); ctx.scale(z, z); ctx.translate(-fx, -fy); }
  if (S.shake > 0) ctx.translate(Math.round((Math.random() - 0.5) * S.shake * 16), Math.round((Math.random() - 0.5) * S.shake * 10));
  scenery(); ground();
  for (const e of foes) drawFoe(e);
  drawFoe(boss);
  training(); drawHero(); effects(); fireLayer();
  ctx.restore();
  weather(); hud();
  if (S.fade > 0) R(0, 0, W, H, `rgba(0,0,0,${S.fade})`);
  texts();
}
load('assets/title.jpg').then(i => { img.title = i; });
function cutscene() {
  const s = SLIDES[S.slide], i = img[s.art], a = voices[S.slide];
  const k = Math.min(1, S.slideT / ((a.duration || 6) + 1)), mix = j => s.from[j] + (s.to[j] - s.from[j]) * k;
  const z = mix(0), sw = i.width / z, sh = i.height / z;
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  ctx.drawImage(i, (i.width - sw) * mix(1), (i.height - sh) * mix(2), sw, sh, 0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter';
  for (const p of ash) R((p.x + Math.sin(S.time + p.p) * 24 + W) % W, H - (p.y + S.time * p.v * 1.5) % H, p.s, p.s, S.slide === 2 ? '#3a4054' : '#7a3a10');
  ctx.globalCompositeOperation = 'source-over';
  R(0, 0, W, 22, '#000'); R(0, H - 22, W, 22, '#000');
  const edge = Math.min(1, S.slideT * 1.6, Math.max(0, (0.8 - S.doneT) * 2.5));
  if (edge < 1) R(0, 0, W, H, `rgba(0,0,0,${1 - edge})`);
}

/* ---------- loop ---------- */
const stage = document.getElementById('stage');
function fit() { const k = Math.min(innerWidth / W, innerHeight / H); stage.style.width = `${W * k}px`; stage.style.height = `${H * k}px`; stage.style.fontSize = `${Math.max(9, 8.5 * k)}px`; }
addEventListener('resize', fit); fit();
let last = performance.now(), acc = 0;
function loop(now) {
  acc = Math.min(0.1, acc + (now - last) / 1000); last = now;
  pollPad();
  while (acc >= 1 / 60) { update(1 / 60); acc -= 1 / 60; }
  if (S.mode === 'play') Sound.music(S.arena && boss.hp > 0);
  if (S.mode === 'cutscene') Sound.music(false);
  render(); texts();
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
window.__fb = { get S() { return S; }, get P() { return P; }, get boss() { return boss; }, get foes() { return foes; }, get ready() { return ready; }, keys, press, update, render, confirm, save, skipTraining, SLIDES, IDOL, ARENA };
