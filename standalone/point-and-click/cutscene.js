'use strict';
/* Intro cutscene: camera moves over frames, voice-over, music and effects. */
(() => {
  const frames = {};
  for (const name of ['museum', 'office']) { frames[name] = new Image(); frames[name].src = 'assets/' + name + '.jpg'; }
  const voices = [1, 2, 3, 4, 5, 6].map(n => { const a = new Audio(`assets/voice/${n}.mp3`); a.preload = 'auto'; return a; });
  const TOP = 0, VIEW_H = 864;

  /* ---------- scenes, all painted in 1152×864 ---------- */
  const town = () => ctx.drawImage(img.background, 0, 0, W, VIEW_H);
  function night() {
    town();
    ctx.globalCompositeOperation = 'multiply'; ctx.fillStyle = '#3a4a9c'; ctx.fillRect(0, 0, W, VIEW_H);
    ctx.globalCompositeOperation = 'lighter';
    for (const [x, y, r] of [[1012, 540, 110], [870, 250, 55], [305, 262, 30], [640, 320, 40]]) {
      const g = ctx.createRadialGradient(x, y, 4, x, y, r);
      g.addColorStop(0, 'rgba(255,170,60,.55)'); g.addColorStop(1, 'rgba(255,170,60,0)');
      ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    ctx.globalCompositeOperation = 'source-over';
  }
  /* a shadow with a glowing sack tiptoes to the tavern */
  function thief(k) {
    const x = 640 + 350 * Math.min(1, k), y = 730 - 70 * Math.min(1, k), step = Math.sin(k * 26);
    ctx.save(); ctx.translate(x, y - Math.abs(step) * 8); ctx.scale(1.25, 1.25);
    ctx.shadowColor = 'rgba(175,205,255,.95)'; ctx.shadowBlur = 14; // moonlit rim
    ctx.fillStyle = ctx.strokeStyle = '#0b0714'; ctx.lineWidth = 11; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(0, -45); ctx.lineTo(-14 + step * 16, 0); ctx.moveTo(0, -45); ctx.lineTo(14 - step * 16, 0); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(2, -68, 16, 30, 0.25, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(14, -106, 15, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.moveTo(24, -112); ctx.lineTo(42, -102); ctx.lineTo(24, -98); ctx.fill();
    ctx.shadowColor = '#ffd35a'; ctx.shadowBlur = 28;
    ctx.beginPath(); ctx.ellipse(-26, -80, 24, 27, -0.3, 0, 7); ink('#b9842c', 5);
    ctx.shadowBlur = 0;
    ctx.restore();
  }
  function door(k, t) {
    town();
    shadow(1000, 722, 80);
    actor(img.walrus, 1000, 722, 300, 0.5, 1, 'none', { lift: speaking ? Math.abs(Math.sin(t * 11)) * 5 : 0, lean: speaking ? Math.sin(t * 6) * 0.02 : 0 });
  }
  function closeup(k, t) {
    town();
    ctx.fillStyle = 'rgba(30,14,50,.45)'; ctx.fillRect(0, 0, W, VIEW_H);
    actor(img.hero, 620, 1190, 1000, 0.64, 1, 'none', { lean: speaking ? Math.sin(t * 5) * 0.012 : 0 });
  }

  // camera: [centre x, centre y, zoom] at the start and at the end of the shot
  const SHOTS = [
    { who: 'Рассказчик', text: 'Городок Солёная Бухта. Здесь пахнет рыбой, морем… и неприятностями.', cam: [[330, 300, 1.7], [576, 432, 1.0]], draw: town, sfx: 'gulls' },
    { who: 'Рассказчик', text: 'Прошлой ночью из городского музея исчезла Золотая ракушка. Сторож ничего не видел. Сторож вообще спал.', cam: [[420, 420, 1.3], [800, 540, 1.45]], draw: () => ctx.drawImage(frames.museum, 0, 0, W, VIEW_H), sfx: 'snore' },
    { who: 'Инспектор Полоскун', text: 'Инспектор Полоскун слушает! Пропала ракушка? Не волнуйтесь. Найду до обеда. Ну… или сразу после.', cam: [[576, 432, 1.02], [700, 340, 1.5]], draw: () => ctx.drawImage(frames.office, 0, 0, W, VIEW_H), sfx: 'phone', delay: 1.6 },
    { who: 'Рассказчик', text: 'Свидетели говорят, что ночью кто-то тащил блестящий мешок прямиком в таверну «Якорь».', cam: [[660, 560, 1.35], [930, 510, 1.7]], draw: night, over: thief, sfx: 'steps' },
    { who: 'Морж Борис', text: 'Стоять! Таверна закрыта на частную вечеринку. И всяким енотам в пальто тут делать нечего.', cam: [[1000, 600, 1.7], [990, 500, 2.3]], draw: door, sfx: 'thud', delay: 0.6 },
    { who: 'Инспектор Полоскун', text: 'Это мы ещё посмотрим.', cam: [[576, 432, 1.0], [640, 390, 1.35]], draw: closeup, sfx: 'sting', delay: 0.7 },
    { title: true, cam: [[576, 432, 1.0], [576, 432, 1.15]], draw: night, sfx: 'fanfare', length: 4 }
  ];

  let index = 0, t = 0, end = 0, started = false, finishing = null, speaking = false, onDone = null, musicTimer = null, musicGain = null;

  /* ---------- music: a sneaky detective bass line ---------- */
  function note(freq, at, dur, type, vol, out) {
    const o = audio.createOscillator(), g = audio.createGain();
    o.type = type; o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, at); g.gain.exponentialRampToValueAtTime(vol, at + 0.03); g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    o.connect(g).connect(out); o.start(at); o.stop(at + dur + 0.05);
  }
  function startMusic() {
    audio = audio || new AudioContext();
    audio.resume();
    musicGain = audio.createGain(); musicGain.gain.value = muted ? 0 : 1; musicGain.connect(audio.destination);
    const bass = [110, 130.8, 146.8, 155.6, 164.8, 155.6, 146.8, 130.8, 98, 123.5, 146.8, 155.6, 164.8, 196, 164.8, 130.8];
    let step = 0, at = audio.currentTime + 0.1;
    const schedule = () => {
      while (at < audio.currentTime + 0.6) {
        note(bass[step % bass.length], at, 0.32, 'triangle', 0.09, musicGain);
        if (step % 2) note(1900, at, 0.04, 'square', 0.006, musicGain); // brushed click
        if (step % 8 === 0) for (const f of [261.6, 329.6, 392]) note(f * (step % 16 ? 0.89 : 0.84), at, 2.6, 'sine', 0.02, musicGain);
        at += 0.42; step++;
      }
    };
    schedule();
    musicTimer = setInterval(schedule, 200);
  }
  function stopMusic() {
    clearInterval(musicTimer);
    if (musicGain) { musicGain.gain.setTargetAtTime(0.0001, audio.currentTime, 0.2); musicGain = null; }
  }
  const later = (ms, fn) => { const i = index; setTimeout(() => { if (onDone && index === i) fn(); }, ms); };
  const SFX = {
    gulls() { for (const d of [200, 550, 2600]) later(d, () => tone(1500, 0.28, 'sawtooth', 0.018, 850)); },
    snore() { for (const d of [300, 2300, 4300]) later(d, () => { tone(70, 0.8, 'sawtooth', 0.05, 110); later(900, () => tone(240, 0.5, 'sine', 0.02, 160)); }); },
    phone() { for (const d of [0, 700]) later(d, () => { for (let i = 0; i < 9; i++) later(i * 50, () => tone(i % 2 ? 1250 : 1000, 0.05, 'square', 0.022)); }); },
    steps() { for (let i = 0; i < 9; i++) later(400 + i * 480, () => tone(i % 2 ? 190 : 150, 0.09, 'sine', 0.07, 60)); },
    thud() { tone(120, 0.5, 'sawtooth', 0.12, 30); },
    sting() { [220, 208, 196].forEach((f, i) => later(i * 160, () => tone(f, 0.3, 'square', 0.035))); },
    fanfare() { [392, 523, 659, 784].forEach((f, i) => later(i * 170, () => tone(f, i === 3 ? 0.9 : 0.2, 'square', 0.045))); }
  };

  function stopVoice() { voices.forEach(v => { v.pause(); v.onended = null; }); speaking = false; }
  function enter(i) {
    stopVoice();
    index = i; t = 0; started = false;
    const s = SHOTS[i];
    end = s.length || 30;
    SFX[s.sfx]?.();
  }
  function speak() {
    const s = SHOTS[index], v = voices[index];
    started = true;
    if (s.title) return;
    const fallback = 1.5 + s.text.length * 0.065;
    v.currentTime = 0; v.muted = muted; speaking = true;
    v.onended = () => { speaking = false; end = t + 0.9; };
    v.play().catch(() => { speaking = false; end = t + fallback; });
    // never get stuck if the file cannot be played
    v.onerror = () => { speaking = false; end = t + fallback; };
  }
  function finish() {
    if (!onDone) return;
    stopVoice(); stopMusic();
    const done = onDone;
    onDone = null;
    done();
  }

  window.Cutscene = {
    start(done) { onDone = done; startMusic(); enter(0); },
    get index() { return index; },
    get active() { return !!onDone; },
    next() { index + 1 < SHOTS.length ? enter(index + 1) : finish(); },
    skip: finish,
    click(x, y) { if (x > W - 220 && y > H - 80) finish(); else if (t > 0.4) this.next(); },
    update(dt) {
      if (!onDone) return;
      t += dt;
      if (!started && t > (SHOTS[index].delay || 0.35)) speak();
      voices.forEach(v => (v.muted = muted));
      if (musicGain) musicGain.gain.setTargetAtTime(muted ? 0 : speaking ? 0.4 : 1, audio.currentTime, 0.15);
      if (t > end) this.next();
    },
    render() {
      const s = SHOTS[index];
      const length = voices[index]?.duration > 0 ? voices[index].duration + (s.delay || 0.35) + 0.9 : s.length || 6;
      const k = Math.min(1, t / length), e = k * k * (3 - 2 * k);
      const [a, b] = s.cam, cx = a[0] + (b[0] - a[0]) * e, cy = a[1] + (b[1] - a[1]) * e, z = a[2] + (b[2] - a[2]) * e;
      ctx.fillStyle = '#0d0809'; ctx.fillRect(0, 0, W, H);
      ctx.save();
      ctx.beginPath(); ctx.rect(0, TOP, W, VIEW_H); ctx.clip();
      // keep the camera inside the frame
      const hw = W / 2 / z, hh = VIEW_H / 2 / z;
      ctx.translate(W / 2, TOP + VIEW_H / 2); ctx.scale(z, z);
      ctx.translate(-Math.max(hw, Math.min(W - hw, cx)), -Math.max(hh, Math.min(VIEW_H - hh, cy)));
      s.draw(k, t);
      s.over?.(k, t);
      ctx.restore();
      const fade = Math.max(1 - t / 0.5, end < 30 || s.title ? 1 - (end - t) / 0.35 : 0, 0);
      if (fade > 0) { ctx.fillStyle = `rgba(13,8,9,${Math.min(1, fade)})`; ctx.fillRect(0, TOP, W, VIEW_H); }
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
      if (s.title) {
        ctx.lineWidth = 14; ctx.strokeStyle = INK;
        [['Инспектор Полоскун', 70, 330], ['и Золотая ракушка', 56, 420]].forEach(([line, size, y]) => {
          ctx.font = `bold ${size}px ${FONT}`; ctx.strokeText(line, W / 2, y); ctx.fillStyle = '#ffd35a'; ctx.fillText(line, W / 2, y);
        });
      } else {
        ctx.font = 'bold 18px ' + FONT; ctx.fillStyle = '#ffd35a'; ctx.fillText(s.who, W / 2, VIEW_H + 20);
        ctx.font = 'bold 24px ' + FONT; ctx.fillStyle = '#fff6e0';
        wrap(s.text, 860).forEach((line, i) => ctx.fillText(line, W / 2, VIEW_H + 52 + i * 30));
      }
      ctx.font = 'bold 17px ' + FONT; ctx.fillStyle = '#b59a8c'; ctx.fillText('Пропустить ▸▸', W - 90, H - 24);
    }
  };
})();
