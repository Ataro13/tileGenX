'use strict';
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const W = cv.width, SCENE_H = 864, H = cv.height;
const INK = '#1d1310';
const FONT = '"Comic Sans MS", "Comic Neue", "Trebuchet MS", sans-serif';

const img = {};
const loading = Promise.all(['background.jpg', 'hero.png', 'walk1.png', 'walk2.png', 'walrus.png', 'goat.png'].map(file => new Promise((res, rej) => {
  const i = new Image();
  i.onload = res; i.onerror = () => rej(new Error(file));
  i.src = 'assets/' + file;
  img[file.split('.')[0]] = i;
})));

/* ---------- state ---------- */
let S;
function reset() {
  S = {
    phase: 'title', busy: false, time: 0, fade: 0,
    hero: { x: 560, y: 790, face: 1, walking: false, dist: 0, target: null, done: null, hidden: false },
    walrusX: 1000, walrusY: 722, doorOpen: 0,
    inv: [], held: null, flags: {}, bubble: null, choices: null, hints: 0
  };
}
reset();
let mouse = { x: W / 2, y: H / 2 }, muted = false, audio = null;

/* ---------- sound: tiny "mumble" voices ---------- */
function tone(freq, dur, type = 'triangle', vol = 0.05, to = freq) {
  if (muted) return;
  try {
    audio = audio || new AudioContext();
    const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
    o.type = type; o.frequency.setValueAtTime(freq, t); o.frequency.exponentialRampToValueAtTime(to, t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
    o.connect(g).connect(audio.destination); o.start(t); o.stop(t + dur);
  } catch { muted = true; }
}
const VOICE = { hero: 320, goat: 520, walrus: 130 };
const jingle = () => [523, 659, 784].forEach((f, i) => setTimeout(() => tone(f, 0.18, 'square', 0.04), i * 90));

/* ---------- script helpers ---------- */
function say(who, text) {
  return new Promise(resolve => {
    S.bubble = { who, text, t: 0, len: 1.4 + text.length * 0.055, next: 0, resolve };
  });
}
function endBubble() {
  const b = S.bubble;
  if (!b) return;
  S.bubble = null;
  b.resolve();
}
const choose = options => new Promise(resolve => { S.choices = { options, resolve }; });
function walkTo(x, y) {
  const h = S.hero;
  return new Promise(resolve => {
    h.done?.();
    h.target = { x: Math.max(100, Math.min(1090, x)), y: Math.max(695, Math.min(850, y)) };
    h.done = resolve;
  });
}
const wait = s => new Promise(resolve => setTimeout(resolve, s * 1000));
const has = id => S.inv.includes(id);
function give(id) { S.inv.push(id); jingle(); }
function drop(id) { S.inv = S.inv.filter(i => i !== id); if (S.held === id) S.held = null; }

/* ---------- items, drawn with the same ink outline ---------- */
function ink(fill, lw = 4) {
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.lineWidth = lw; ctx.strokeStyle = INK; ctx.lineJoin = ctx.lineCap = 'round'; ctx.stroke();
}
function cord(path, w, color) {
  ctx.lineCap = ctx.lineJoin = 'round';
  ctx.beginPath(); path(); ctx.lineWidth = w + 5; ctx.strokeStyle = INK; ctx.stroke();
  ctx.lineWidth = w; ctx.strokeStyle = color; ctx.stroke();
}
const ICONS = {
  rope() {
    for (let i = 0; i < 3; i++) cord(() => ctx.ellipse(0, 8 - i * 8, 30 - i * 3, 13 - i, 0, 0, 7), 7, '#d9a85b');
    cord(() => { ctx.moveTo(22, 4); ctx.quadraticCurveTo(38, 14, 30, 28); }, 7, '#d9a85b');
  },
  magnet() {
    cord(() => { ctx.moveTo(-18, 22); ctx.lineTo(-18, -4); ctx.arc(0, -4, 18, Math.PI, 0); ctx.lineTo(18, 22); }, 15, '#d8423a');
    for (const x of [-18, 18]) { ctx.beginPath(); ctx.rect(x - 9, 16, 18, 13); ink('#e8eef2', 3); }
  },
  rod() {
    cord(() => { ctx.moveTo(-28, -28); ctx.bezierCurveTo(20, -34, 26, -10, 10, 2); }, 5, '#d9a85b');
    ctx.save(); ctx.translate(6, 14); ctx.scale(0.62, 0.62); ICONS.magnet(); ctx.restore();
  },
  coin() {
    ctx.beginPath(); ctx.arc(0, 0, 25, 0, 7); ink('#f3c13a');
    ctx.beginPath(); ctx.arc(0, 0, 17, 0, 7); ink('#ffda6b', 2.5);
    ctx.beginPath(); ctx.moveTo(0, -10); ctx.lineTo(0, 10); ctx.moveTo(-8, 3); ctx.quadraticCurveTo(0, 14, 8, 3); ctx.moveTo(-6, -5); ctx.lineTo(6, -5); ink(null, 3);
  },
  fish() {
    ctx.beginPath(); ctx.moveTo(18, 0); ctx.lineTo(36, -16); ctx.quadraticCurveTo(30, 0, 36, 16); ctx.closePath(); ink('#5b8fc4');
    ctx.beginPath(); ctx.moveTo(-36, 0); ctx.quadraticCurveTo(-8, -28, 24, 0); ctx.quadraticCurveTo(-8, 28, -36, 0); ink('#8fc1e3');
    ctx.beginPath(); ctx.arc(-21, -4, 4, 0, 7); ink('#fff', 2);
    ctx.beginPath(); ctx.arc(-22, -4, 1.5, 0, 7); ctx.fillStyle = INK; ctx.fill();
    ctx.beginPath(); ctx.moveTo(-10, -10); ctx.quadraticCurveTo(-4, 0, -10, 10); ink(null, 2.5);
  }
};
const ITEM_NAMES = { rope: 'Верёвка', magnet: 'Подкова-магнит', rod: 'Магнитная удочка', coin: 'Монета', fish: 'Свежая рыба' };
function icon(id, x, y, s = 1) { ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ICONS[id](); ctx.restore(); }

/* ---------- conversations ---------- */
async function talkWalrus() {
  if (S.flags.walrusFed) {
    await say('walrus', 'Ням… Проходи. Только тс-с! Я тебя не видел.');
    return;
  }
  await say('walrus', 'Стоять. Таверна закрыта на частную вечеринку.');
  for (;;) {
    const c = await choose(['Я инспектор. Пропустите!', 'А что нужно, чтобы войти?', 'Отличные бивни!', 'Ладно, я пойду.']);
    if (c === 0) {
      await say('hero', 'Инспектор Полоскун! Именем закона, откройте!');
      await say('walrus', 'А я морж Борис. Именем обеда — нет.');
    } else if (c === 1) {
      await say('hero', 'Что нужно, чтобы туда попасть?');
      await say('walrus', 'Приглашение… Или свежая рыбка. С утра крошки во рту не было.');
      S.flags.wantsFish = true;
    } else if (c === 2) {
      await say('hero', 'Какие у вас роскошные бивни!');
      await say('walrus', 'Полирую каждое утро. Но дверь всё равно закрыта.');
    } else {
      await say('hero', 'Ладно, загляну позже.');
      return;
    }
  }
}
async function talkGoat() {
  await say('goat', 'Рыбка! Свежайшая рыбка! Ещё утром плавала и ни о чём не подозревала!');
  for (;;) {
    const c = await choose(['Почём рыба?', 'Что слышно про Золотую ракушку?', 'Где тут раздобыть монетку?', 'До свидания.']);
    if (c === 0) {
      await say('hero', 'Почём ваша рыба?');
      await say('goat', 'Одна монета, милок. В долг не даю — енотам особенно.');
      S.flags.price = true;
    } else if (c === 1) {
      await say('hero', 'Слышали что-нибудь про Золотую ракушку?');
      await say('goat', 'Ночью кто-то тащил в «Якорь» мешок. Мешок блестел и пах музеем.');
    } else if (c === 2) {
      await say('hero', 'Не подскажете, где взять монету?');
      await say('goat', 'Туристы вечно бросают их в фонтан. А доставать ленятся!');
    } else {
      await say('hero', 'Всего доброго.');
      return;
    }
  }
}

/* ---------- hotspots ---------- */
const HOTSPOTS = [
  {
    id: 'walrus', name: 'Морж Борис', kind: 'talk', speaker: true,
    rect: () => [S.walrusX - 65, S.walrusY - 290, 130, 290], at: () => [S.walrusX - 140, S.walrusY + 45],
    look: 'Морж-вышибала. Размером с дверь, которую охраняет.',
    use: talkWalrus,
    items: {
      async fish() {
        await say('hero', 'Обед доставлен!');
        drop('fish');
        await say('walrus', 'Это… мне? Какая упитанная!');
        S.flags.walrusFed = true;
        tone(200, 0.5, 'sawtooth', 0.05, 70);
        await say('walrus', 'ЧАВК! Пойду переварю в сторонке. Дверь? Какая дверь?');
        for (let i = 0; i < 40; i++) { S.walrusX -= 3.5; S.walrusY += 0.3; await wait(0.02); }
        jingle();
      },
      async coin() { await say('walrus', 'Взятка? Деньги я не ем.'); }
    }
  },
  {
    id: 'goat', name: 'Тётушка Роза', kind: 'talk', speaker: true,
    rect: () => [325, 470, 120, 250], at: () => [500, 745],
    look: 'Торговка рыбой. Очки круглые, взгляд острый.',
    use: talkGoat,
    items: {
      async coin() {
        await say('hero', 'Одну самую упитанную, пожалуйста.');
        drop('coin');
        await say('goat', 'Ах, настоящая монета! Держи, красавицу выбрала.');
        give('fish');
      },
      async fish() { await say('goat', 'Возврату не подлежит!'); }
    }
  },
  {
    id: 'rope', name: 'Моток верёвки', kind: 'use', when: () => !S.flags.rope,
    rect: () => [95, 768, 90, 66], at: () => [210, 815],
    look: 'Крепкая морская верёвка. Пока ничья.',
    async use() {
      S.flags.rope = true; give('rope');
      await say('hero', 'Изымаю для нужд следствия.');
    }
  },
  {
    id: 'pot', name: 'Цветочный горшок', kind: 'use',
    rect: () => [710, 420, 170, 230], at: () => [780, 705],
    look: () => S.flags.magnet ? 'Просто цветы. Пахнут приятно.' : 'Среди листьев что-то красное поблёскивает.',
    async use() {
      if (S.flags.magnet) return say('hero', 'Больше там ничего нет. Я проверил каждый лепесток.');
      await say('hero', 'Так-так… пошарим в кустике.');
      S.flags.magnet = true; give('magnet');
      await say('hero', 'Подкова-магнит! Кто-то выращивает тут очень странные цветы.');
    }
  },
  {
    id: 'fountain', name: 'Фонтан', kind: 'use',
    rect: () => [428, 455, 302, 210], at: () => [500, 705],
    look: () => S.flags.coin ? 'Фонтан как фонтан. Монет больше нет.' : 'На дне блестит монета!',
    async use() {
      if (S.flags.coin) return say('hero', 'Второй раз мне так не повезёт.');
      await say('hero', 'Монета на самом дне. Лапой не достать, а пальто у меня одно.');
    },
    items: {
      async rod() {
        await say('hero', 'Ловись, денежка, большая и маленькая…');
        tone(600, 0.35, 'sine', 0.08, 180);
        await wait(0.6);
        S.flags.coin = true; drop('rod'); give('coin');
        await say('hero', 'Клюнула! Хорошо, что монеты тут чеканят из железа.');
      },
      async rope() { await say('hero', 'Верёвка просто плавает. К монете она не прилипнет.'); },
      async magnet() { await say('hero', 'Магнит есть, а длины лапы всё равно не хватает.'); }
    }
  },
  {
    id: 'door', name: () => S.flags.walrusFed ? 'Войти в таверну' : 'Дверь таверны', kind: 'exit',
    rect: () => [948, 408, 128, 250], at: () => [1010, 700],
    look: 'Тяжёлая дубовая дверь. За ней кто-то звенит ракушками.',
    async use() {
      if (!S.flags.walrusFed) return say('walrus', 'Лапы прочь от двери!');
      tone(90, 0.7, 'sawtooth', 0.05, 160);
      for (let i = 1; i <= 25; i++) { S.doorOpen = i / 25; await wait(0.02); }
      await say('hero', 'Ну что ж… Инспектор Полоскун выходит на сцену!');
      S.hero.hidden = true;
      for (let i = 1; i <= 40; i++) { S.fade = i / 40; await wait(0.03); }
      S.phase = 'end'; jingle();
    }
  },
  { id: 'fish', name: 'Прилавок с рыбой', kind: 'look', rect: () => [20, 500, 300, 180], at: () => [300, 760], look: 'Свежая рыба и лимончики. Бесплатно можно только смотреть.' },
  { id: 'sign', name: 'Вывеска', kind: 'look', rect: () => [968, 170, 130, 170], at: () => [950, 760], look: 'Таверна «Якорь». Сюда и ведёт след.' },
  { id: 'laundry', name: 'Бельё', kind: 'look', rect: () => [462, 335, 290, 100], at: () => [600, 730], look: 'Чьи-то рубашки. Полосатой морской нет — она на морже.' },
  { id: 'mountain', name: 'Гора', kind: 'look', rect: () => [380, 160, 200, 160], at: () => [520, 800], look: 'Гора Одинокий Клык. Туда я точно сегодня не пойду.' },
  { id: 'sea', name: 'Море', kind: 'look', rect: () => [80, 420, 190, 80], at: () => [200, 760], look: 'Море. В детстве я пытался его постирать.' }
];
const val = v => typeof v === 'function' ? v() : v;
function hotspotAt(x, y) {
  return HOTSPOTS.find(h => {
    if (h.when && !h.when()) return false;
    const [hx, hy, w, hh] = h.rect();
    return x >= hx && x <= hx + w && y >= hy && y <= hy + hh;
  });
}
async function run(fn) {
  S.busy = true;
  try { await fn(); } finally { S.busy = false; }
}
function interact(spot, mode) {
  const held = S.held;
  S.held = null;
  run(async () => {
    const [x, y] = spot.at();
    await walkTo(x, y);
    const [rx, , rw] = spot.rect();
    S.hero.face = rx + rw / 2 >= S.hero.x ? 1 : -1;
    if (held) {
      if (spot.items?.[held]) await spot.items[held]();
      else await say('hero', 'Это сюда не подходит.');
    } else if (mode === 'look' || !spot.use) await say('hero', val(spot.look));
    else await spot.use();
  });
}

/* ---------- inventory ---------- */
const SLOT = { x: 24, y: SCENE_H + 12, size: 96, gap: 14 };
const slotAt = (x, y) => S.inv[Math.floor((x - SLOT.x) / (SLOT.size + SLOT.gap))] && y > SCENE_H && (x - SLOT.x) % (SLOT.size + SLOT.gap) <= SLOT.size
  ? S.inv[Math.floor((x - SLOT.x) / (SLOT.size + SLOT.gap))] : null;
const BUTTONS = [
  { id: 'hint', x: 900, label: () => 'Подсказка' },
  { id: 'sound', x: 1030, label: () => muted ? 'Звук: нет' : 'Звук: да' }
];
function combine(a, b) {
  if ([a, b].sort().join() === 'magnet,rope') {
    drop('magnet'); drop('rope'); give('rod');
    run(() => say('hero', 'Магнит на верёвочке — высокие технологии сыска!'));
  } else run(() => say('hero', 'Эти вещи не дружат.'));
}
function hint() {
  const f = S.flags;
  if (f.walrusFed) return 'Путь свободен — открывай дверь.';
  if (has('fish')) return 'Кое-кто у двери очень голоден.';
  if (has('coin')) return 'Тётушка Роза берёт монеты.';
  if (has('rod')) return 'Пора на рыбалку… к фонтану.';
  if (!f.wantsFish) return 'Поговори с моржом: спроси, как войти.';
  if (has('rope') && has('magnet')) return 'Щёлкни по верёвке в сумке, затем по магниту.';
  if (!f.rope) return 'Слева внизу, у бочки, что-то лежит.';
  if (!f.magnet) return 'Поройся в большом цветочном горшке.';
  return 'Поговори с торговкой.';
}

/* ---------- input ---------- */
function point(e) {
  const r = cv.getBoundingClientRect();
  return { x: (e.clientX - r.left) * W / r.width, y: (e.clientY - r.top) * H / r.height };
}
const choiceAt = (x, y) => S.choices && y >= SCENE_H + 6 ? Math.floor((x > W / 2 ? 2 : 0) + (y - SCENE_H - 6) / 54) : -1;
cv.addEventListener('pointermove', e => { mouse = point(e); });
cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('pointerdown', e => {
  e.preventDefault();
  mouse = point(e);
  const { x, y } = mouse, right = e.button === 2;
  if (S.phase === 'title') {
    S.phase = 'cutscene';
    Cutscene.start(() => {
      S.phase = 'play';
      run(() => say('hero', 'Вот и «Якорь». Осталось только туда попасть.'));
    });
    return;
  }
  if (S.phase === 'cutscene') { Cutscene.click(x, y); return; }
  if (S.phase === 'end') { if (S.fade >= 1) reset(); return; }
  if (S.bubble) { endBubble(); return; }
  if (S.choices) {
    const i = choiceAt(x, y), c = S.choices;
    if (c.options[i] !== undefined) { S.choices = null; tone(500, 0.08); c.resolve(i); }
    return;
  }
  if (S.busy) return;
  if (right && S.held) { S.held = null; return; }
  if (y >= SCENE_H) {
    const b = BUTTONS.find(b => x >= b.x && x <= b.x + 112 && y > SCENE_H + 34 && y < SCENE_H + 88);
    if (b?.id === 'sound') { muted = !muted; return; }
    if (b?.id === 'hint') { run(() => say('hero', hint())); return; }
    const item = slotAt(x, y);
    if (!item) { S.held = null; return; }
    tone(400, 0.07);
    if (right) { S.held = null; run(() => say('hero', ITEM_NAMES[item] + '. Пригодится.')); }
    else if (S.held && S.held !== item) { const a = S.held; S.held = null; combine(a, item); }
    else S.held = S.held === item ? null : item;
    return;
  }
  const spot = hotspotAt(x, y);
  if (spot) interact(spot, right ? 'look' : 'use');
  else { S.held = null; walkTo(x, y); }
});
let showSpots = false;
addEventListener('keydown', e => { if (S.phase === 'cutscene') { if (e.code === 'Escape') Cutscene.skip(); else if (e.code === 'Space') { e.preventDefault(); Cutscene.next(); } return; } if (e.code === 'Space') { e.preventDefault(); showSpots = true; if (S.bubble) endBubble(); } });
addEventListener('keyup', e => { if (e.code === 'Space') showSpots = false; });

/* ---------- update ---------- */
function update(dt) {
  S.time += dt;
  if (S.phase === 'cutscene') { Cutscene.update(dt); return; }
  const h = S.hero;
  h.walking = false;
  if (h.target) {
    const dx = h.target.x - h.x, dy = h.target.y - h.y, d = Math.hypot(dx, dy), step = 270 * dt;
    if (Math.abs(dx) > 4) h.face = Math.sign(dx);
    if (d <= step) {
      h.x = h.target.x; h.y = h.target.y; h.target = null;
      const done = h.done; h.done = null; done?.();
    } else {
      h.x += dx / d * step; h.y += dy / d * step;
      h.walking = true;
      if (Math.floor((h.dist + step) / 90) > Math.floor(h.dist / 90)) tone(90, 0.06, 'sine', 0.05, 50);
      h.dist += step;
    }
  }
  const b = S.bubble;
  if (b) {
    b.t += dt;
    if (b.t < b.text.length * 0.035 && b.t > b.next) { b.next = b.t + 0.09; tone(VOICE[b.who] * (0.85 + Math.random() * 0.35), 0.06, 'triangle', 0.04); }
    if (b.t > b.len) endBubble();
  }
}

/* ---------- drawing ---------- */
const talking = who => S.bubble && S.bubble.who === who && S.bubble.t < S.bubble.text.length * 0.05;
function shadow(x, y, rx) {
  ctx.fillStyle = 'rgba(60,25,15,.3)';
  ctx.beginPath(); ctx.ellipse(x, y - 4, rx, rx * 0.2, 0, 0, 7); ctx.fill();
}
/** cut-out puppet motion: breathing, talking bob */
function actor(image, x, y, height, anchor, face, who, extra = {}) {
  const k = height / image.height, t = S.time;
  const talk = talking(who);
  const sx = 1 - (extra.squash || 0), sy = 1 + Math.sin(t * 2.2 + x) * 0.006 + (talk ? Math.abs(Math.sin(t * 13)) * 0.018 : 0) + (extra.squash || 0);
  ctx.save();
  ctx.translate(x, y - (extra.lift || 0));
  ctx.rotate((talk ? Math.sin(t * 7) * 0.012 : 0) + (extra.lean || 0));
  ctx.scale(face * sx * k, sy * k);
  ctx.drawImage(image, -image.width * anchor, -image.height);
  ctx.restore();
}
const depth = y => 260 + (y - 695) * 0.45;
function drawHero() {
  const h = S.hero;
  if (h.hidden) return;
  let frame = img.hero, anchor = 0.64, size = 1, lift = 0, lean = 0;
  if (h.walking) {
    const phase = Math.floor(h.dist / 45) % 4;
    [frame, anchor, size] = [[img.walk1, 0.53, 510 / 520], [img.hero, 0.64, 1], [img.walk2, 0.58, 1], [img.hero, 0.64, 1]][phase];
    lift = Math.abs(Math.sin(h.dist / 45 * Math.PI)) * 7;
    lean = 0.025 * h.face;
  }
  shadow(h.x, h.y, 62);
  actor(frame, h.x, h.y, depth(h.y) * size, anchor, h.face, 'hero', { lift, lean });
}
function drawDoor() {
  if (!S.doorOpen) return;
  ctx.save();
  ctx.beginPath(); ctx.moveTo(955, 640); ctx.lineTo(955, 470); ctx.arc(1012, 470, 57, Math.PI, 0); ctx.lineTo(1069, 640); ctx.closePath(); ctx.clip();
  ctx.fillStyle = '#21100c'; ctx.fillRect(955, 405, 114 * S.doorOpen, 240);
  const g = ctx.createRadialGradient(1012, 600, 10, 1012, 600, 120);
  g.addColorStop(0, 'rgba(255,190,80,.75)'); g.addColorStop(1, 'rgba(255,190,80,0)');
  ctx.fillStyle = g; ctx.fillRect(955, 405, 114 * S.doorOpen, 240);
  ctx.restore();
}
function sparkle(x, y, phase) {
  const s = Math.max(0, Math.sin(S.time * 2.4 + phase)) ** 6 * 13;
  if (s < 1) return;
  ctx.beginPath();
  for (let i = 0; i < 8; i++) { const r = i % 2 ? s * 0.3 : s, a = i * Math.PI / 4; ctx.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); }
  ctx.closePath(); ink('#fff6b0', 2);
}
function wrap(text, max) {
  const lines = [''];
  for (const word of text.split(' ')) {
    const probe = lines[lines.length - 1] ? lines[lines.length - 1] + ' ' + word : word;
    if (ctx.measureText(probe).width > max && lines[lines.length - 1]) lines.push(word);
    else lines[lines.length - 1] = probe;
  }
  return lines;
}
function drawBubble() {
  const b = S.bubble;
  if (!b) return;
  const at = { hero: [S.hero.x, S.hero.y - depth(S.hero.y) - 8], goat: [385, 460], walrus: [S.walrusX, S.walrusY - 300] }[b.who];
  ctx.font = 'bold 26px ' + FONT;
  const lines = wrap(b.text, 380);
  const w = Math.max(...lines.map(l => ctx.measureText(l).width)) + 44, hh = lines.length * 34 + 28;
  const x = Math.max(12, Math.min(W - w - 12, at[0] - w / 2)), y = Math.max(12, at[1] - hh - 28);
  const tx = Math.max(x + 30, Math.min(x + w - 30, at[0]));
  ctx.beginPath();
  ctx.moveTo(x + 22, y);
  ctx.arcTo(x + w, y, x + w, y + hh, 22); ctx.arcTo(x + w, y + hh, x, y + hh, 22);
  ctx.lineTo(tx + 18, y + hh); ctx.lineTo(tx - 2, y + hh + 26); ctx.lineTo(tx - 14, y + hh);
  ctx.arcTo(x, y + hh, x, y, 22); ctx.arcTo(x, y, x + w, y, 22);
  ctx.closePath(); ink('#fffdf2', 5);
  ctx.fillStyle = { hero: INK, goat: '#5b2580', walrus: '#14406b' }[b.who];
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  // type the text in letter by letter
  let left = Math.floor(b.t / 0.028);
  lines.forEach((l, i) => { if (left > 0) ctx.fillText(l.slice(0, left), x + 22, y + 32 + i * 34); left -= l.length + 1; });
}
function drawBar() {
  ctx.fillStyle = '#7a3f27'; ctx.fillRect(0, SCENE_H, W, H - SCENE_H);
  ctx.fillStyle = '#93502f'; for (let i = 0; i < 6; i++) ctx.fillRect(0, SCENE_H + 8 + i * 20, W, 9);
  ctx.beginPath(); ctx.moveTo(0, SCENE_H); ctx.lineTo(W, SCENE_H); ink(null, 7);
  ctx.textBaseline = 'middle';
  if (S.choices) {
    const hover = choiceAt(mouse.x, mouse.y);
    ctx.font = 'bold 22px ' + FONT; ctx.textAlign = 'left';
    S.choices.options.forEach((t, i) => {
      const x = i < 2 ? 14 : W / 2 + 7, y = SCENE_H + 9 + (i % 2) * 54;
      ctx.beginPath(); ctx.roundRect(x, y, W / 2 - 21, 46, 14); ink(hover === i ? '#ffd35a' : '#fff1cf', 4);
      ctx.fillStyle = INK; ctx.fillText(t, x + 18, y + 24);
    });
    return;
  }
  for (let i = 0; i < 5; i++) {
    const x = SLOT.x + i * (SLOT.size + SLOT.gap), id = S.inv[i];
    ctx.beginPath(); ctx.roundRect(x, SLOT.y, SLOT.size, SLOT.size, 18); ink(id && S.held === id ? '#ffd35a' : '#f3ddb0', 5);
    if (id) icon(id, x + 48, SLOT.y + 48, 1.1);
  }
  const spot = !S.busy && hotspotAt(mouse.x, mouse.y), item = !S.busy && slotAt(mouse.x, mouse.y);
  const label = item ? (S.held && S.held !== item ? ITEM_NAMES[S.held] + ' + ' : '') + ITEM_NAMES[item]
    : spot ? (S.held ? ITEM_NAMES[S.held] + ' → ' : '') + val(spot.name)
      : S.held ? ITEM_NAMES[S.held] : '';
  ctx.textAlign = 'center'; ctx.font = 'bold 26px ' + FONT;
  ctx.lineWidth = 6; ctx.strokeStyle = INK; ctx.strokeText(label, 730, SCENE_H + 60); ctx.fillStyle = '#fff1cf'; ctx.fillText(label, 730, SCENE_H + 60);
  for (const b of BUTTONS) {
    ctx.beginPath(); ctx.roundRect(b.x, SCENE_H + 34, 112, 54, 16); ink('#fff1cf', 4);
    ctx.font = 'bold 16px ' + FONT; ctx.fillStyle = INK; ctx.fillText(b.label(), b.x + 56, SCENE_H + 62);
  }
}
function drawCursor() {
  const { x, y } = mouse;
  ctx.save(); ctx.translate(x, y);
  const spot = S.phase === 'play' && !S.busy && y < SCENE_H ? hotspotAt(x, y) : null;
  if (S.held) icon(S.held, 0, 0, 0.9);
  else if (spot?.kind === 'talk') {
    ctx.beginPath(); ctx.ellipse(0, -4, 24, 18, 0, 0, 7); ink('#fff', 4);
    ctx.beginPath(); ctx.moveTo(-14, 9); ctx.lineTo(-20, 24); ctx.lineTo(-2, 14); ink('#fff', 4);
    ctx.fillStyle = INK; for (const dx of [-9, 0, 9]) ctx.fillRect(dx - 2, -6, 5, 5);
  } else if (spot?.kind === 'look') {
    cord(() => { ctx.moveTo(10, 10); ctx.lineTo(26, 26); }, 8, '#b5713b');
    ctx.beginPath(); ctx.arc(0, 0, 15, 0, 7); ink('rgba(190,235,255,.7)', 6);
  } else if (spot?.kind === 'exit' && S.flags.walrusFed) {
    ctx.translate(Math.sin(S.time * 7) * 5, 0);
    ctx.beginPath(); ctx.moveTo(26, 0); ctx.lineTo(0, -22); ctx.lineTo(0, -9); ctx.lineTo(-24, -9); ctx.lineTo(-24, 9); ctx.lineTo(0, 9); ctx.lineTo(0, 22); ctx.closePath(); ink('#ffd35a', 5);
  } else {
    // pointer: glows yellow over things to use
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 36); ctx.lineTo(10, 27); ctx.lineTo(17, 43); ctx.lineTo(26, 39); ctx.lineTo(19, 24); ctx.lineTo(31, 23); ctx.closePath();
    ink(spot ? '#ffd35a' : '#fff', 4);
  }
  ctx.restore();
}
function card(title, lines) {
  ctx.fillStyle = 'rgba(23,12,9,.72)'; ctx.fillRect(0, 0, W, H);
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
  ctx.font = 'bold 58px ' + FONT; ctx.lineWidth = 12; ctx.strokeStyle = INK; ctx.strokeText(title, W / 2, 330); ctx.fillStyle = '#ffd35a'; ctx.fillText(title, W / 2, 330);
  ctx.font = 'bold 26px ' + FONT; ctx.fillStyle = '#fff6e0';
  lines.forEach((l, i) => ctx.fillText(l, W / 2, 430 + i * 44));
}
function render() {
  if (S.phase === 'cutscene' && Cutscene.active) { Cutscene.render(); drawCursor(); return; }
  ctx.drawImage(img.background, 0, 0, W, SCENE_H);
  drawDoor();
  if (!S.flags.rope) { shadow(140, 830, 46); icon('rope', 140, 800, 1.35); }
  if (!S.flags.coin) { ctx.globalAlpha = 0.8; icon('coin', 488, 603, 0.4); ctx.globalAlpha = 1; sparkle(498, 596, 0); }
  if (!S.flags.magnet) sparkle(822, 505, 2);
  const fed = S.flags.walrusFed;
  const actors = [
    { y: 718, draw() { shadow(385, 718, 55); actor(img.goat, 385, 718, 250, 0.5, 1, 'goat'); } },
    { y: S.walrusY, draw() { shadow(S.walrusX, S.walrusY, 80); actor(img.walrus, S.walrusX, S.walrusY, 300, 0.5, 1, 'walrus', { squash: fed ? Math.sin(S.time * 9) * 0.008 : 0 }); } },
    { y: S.hero.y, draw: drawHero }
  ];
  actors.sort((a, b) => a.y - b.y).forEach(a => a.draw());
  if (showSpots) for (const h of HOTSPOTS) {
    if (h.when && !h.when()) continue;
    const [x, y, w, hh] = h.rect();
    ctx.beginPath(); ctx.arc(x + w / 2, y + hh / 2, 15 + Math.sin(S.time * 6) * 3, 0, 7); ink('#ffd35a', 4);
  }
  drawBubble();
  if (S.fade) { ctx.fillStyle = `rgba(10,5,4,${S.fade})`; ctx.fillRect(0, 0, W, SCENE_H); }
  drawBar();
  if (S.phase === 'title') card('Инспектор Полоскун', ['и Золотая ракушка · эпизод 1: «Морж на пороге»', '', 'Левый клик — идти, говорить, брать · правый — осмотреть', 'Пробел (удерживать) — показать активные места', '', 'Щёлкните, чтобы начать']);
  if (S.phase === 'end' && S.fade >= 1) card('Эпизод пройден!', ['Инспектор проник в таверну «Якорь».', 'Продолжение следует…', '', 'Щёлкните, чтобы сыграть ещё раз']);
  drawCursor();
}

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  update(dt);
  render();
  requestAnimationFrame(loop);
}
loading.then(() => requestAnimationFrame(loop)).catch(e => { ctx.fillStyle = '#fff'; ctx.font = '24px sans-serif'; ctx.fillText('Не найден файл assets/' + e.message, 40, 60); });
window.__quest = { get S() { return S; }, HOTSPOTS };
