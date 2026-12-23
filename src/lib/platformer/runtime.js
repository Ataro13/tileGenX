// Side-scroller core shared by the app preview and the exported demo.
export function createGame(canvas, game) {
  // game: { tile, width, height, cells, ids, columns, atlas, waterTop, water, waterFrames,
  //         props: [{ image, x, y }], background, hero }
  const T = game.tile;
  const ctx = canvas.getContext('2d');
  const keys = {};
  const GAME_KEYS = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Space', 'KeyA', 'KeyD', 'KeyW', 'KeyS'];
  const down = (e) => { if (GAME_KEYS.includes(e.code)) { keys[e.code] = true; e.preventDefault(); } };
  const up = (e) => { keys[e.code] = false; };
  addEventListener('keydown', down);
  addEventListener('keyup', up);

  const cell = (x, y) => {
    const cx = Math.floor(x / T), cy = Math.floor(y / T);
    if (cx < 0 || cx >= game.width) return 1;
    if (cy < 0 || cy >= game.height) return 0;
    return game.cells[cy][cx];
  };
  const solid = (c) => c >= 1 && c <= 4;
  const oneWay = (c) => c === 5 || c === 6;
  const half = T * 0.3, tall = T * 1.1;

  let spawnX = 1;
  const spawnY = (x) => {
    for (let y = 1; y < game.height; y++) if (solid(game.cells[y][x]) && !solid(game.cells[y - 1][x])) return y * T;
    return -1;
  };
  while (spawnX < game.width - 1 && spawnY(spawnX) < 0) spawnX++;
  const spawn = () => ({ x: (spawnX + 0.5) * T, y: Math.max(T, spawnY(spawnX)), vx: 0, vy: 0, ground: false, face: 1 });
  let p = spawn();

  function step(dt) {
    const dir = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0);
    const climb = (keys.KeyS || keys.ArrowDown ? 1 : 0) - (keys.KeyW || keys.ArrowUp ? 1 : 0);
    const onLadder = cell(p.x, p.y - T * 0.5) === 7 || cell(p.x, p.y + 1) === 7;
    const inWater = cell(p.x, p.y - T * 0.4) === 9;
    if (dir) p.face = dir;
    p.vx = dir * T * (inWater ? 3 : 5.5);
    if (onLadder && (climb || !p.ground)) p.vy = climb * T * 4;
    else p.vy = Math.min(p.vy + T * 38 * dt, T * (inWater ? 3 : 16));
    if (keys.Space && (p.ground || inWater)) { p.vy = -T * (inWater ? 6 : 13); p.ground = false; }

    const nx = p.x + p.vx * dt;
    const edge = nx + Math.sign(p.vx) * half;
    if (![2, tall / 2, tall - 2].some((h) => solid(cell(edge, p.y - h)))) p.x = nx;

    let ny = p.y + p.vy * dt;
    p.ground = false;
    if (p.vy >= 0) {
      for (const sx of [p.x - half + 1, p.x + half - 1]) {
        const c = cell(sx, ny);
        const top = Math.floor(ny / T) * T;
        const lands = solid(c) || (oneWay(c) && p.y <= top + 1 && !(climb > 0)) || (c === 7 && cell(sx, top - 1) !== 7 && p.y <= top + 1 && !(climb > 0));
        if (lands) { ny = top; p.vy = 0; p.ground = true; break; }
      }
    } else if (solid(cell(p.x - half + 1, ny - tall)) || solid(cell(p.x + half - 1, ny - tall))) {
      ny = p.y; p.vy = 0;
    }
    p.y = ny;
    if (cell(p.x, p.y - 2) === 8 || p.y > game.height * T + T * 3) p = spawn();
  }

  let last = performance.now(), raf = 0;
  function frame(now) {
    const dt = Math.min(1 / 30, (now - last) / 1000);
    last = now;
    step(dt);
    const zoom = Math.max(1, Math.round(canvas.height / (T * 12)));
    const vw = canvas.width / zoom, vh = canvas.height / zoom;
    const camX = Math.round(Math.max(0, Math.min(game.width * T - vw, p.x - vw / 2)));
    const camY = Math.round(Math.max(0, Math.min(game.height * T - vh, p.y - vh * 0.62)));
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = false;
    drawBackground(ctx, game.background, canvas.width, canvas.height, camX * zoom * 0.25);
    ctx.setTransform(zoom, 0, 0, zoom, -camX * zoom, -camY * zoom);
    for (const prop of game.props) ctx.drawImage(prop.image, prop.x, prop.y);
    const hw = game.hero.width, hh = game.hero.height;
    const bob = p.ground && p.vx ? Math.round(Math.abs(Math.sin(now / 90)) * T / 16) : 0;
    ctx.save();
    ctx.translate(Math.round(p.x), Math.round(p.y) - bob);
    ctx.scale(p.face, 1);
    ctx.drawImage(game.hero, -Math.round(hw / 2), -hh);
    ctx.restore();
    const phase = Math.floor(now / 130) % game.waterFrames;
    for (let y = 0; y < game.height; y++) {
      for (let x = 0; x < game.width; x++) {
        let id = game.ids[y][x];
        if (id < 0) continue;
        if (id === game.waterTop || id === game.water) id += phase;
        ctx.drawImage(game.atlas, (id % game.columns) * T, Math.floor(id / game.columns) * T, T, T, x * T, y * T, T, T);
      }
    }
    raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);
  return () => {
    cancelAnimationFrame(raf);
    removeEventListener('keydown', down);
    removeEventListener('keyup', up);
  };
}

// Mirrored repetition keeps the backdrop seamless.
export function drawBackground(ctx, image, width, height, scroll) {
  const scale = height / image.height;
  const w = Math.ceil(image.width * scale);
  for (let i = Math.floor(scroll / w); i * w - scroll < width; i++) {
    ctx.save();
    ctx.translate(Math.round(i * w - scroll), 0);
    if (i % 2) { ctx.translate(w, 0); ctx.scale(-1, 1); }
    ctx.drawImage(image, 0, 0, w, height);
    ctx.restore();
  }
}
