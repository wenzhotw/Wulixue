// 全部以 Web Audio 即時合成：箏、簫、環境音、音效
let A, M, mus, amb, sfxg, nb;
export const vol = {m: 0.6, s: 0.8};
const N2F = n => 440 * 2 ** ((n - 69) / 12),
  r = Math.random;
export function start() {
  if (A) {
    A.resume();
    return;
  }
  try {
    A = new (window.AudioContext || window.webkitAudioContext)();
  } catch (e) {
    return;
  }
  M = A.createDynamicsCompressor();
  M.connect(A.destination);
  mus = A.createGain();
  amb = A.createGain();
  sfxg = A.createGain();
  const d = A.createDelay(1),
    f = A.createGain(),
    lp = A.createBiquadFilter();
  d.delayTime.value = 0.38;
  f.gain.value = 0.34;
  lp.type = 'lowpass';
  lp.frequency.value = 2300;
  mus.connect(M);
  mus.connect(d);
  d.connect(lp);
  lp.connect(f);
  f.connect(d);
  lp.connect(M);
  amb.connect(M);
  sfxg.connect(M);
  nb = A.createBuffer(1, A.sampleRate * 2, A.sampleRate);
  const c = nb.getChannelData(0);
  let l = 0;
  for (let i = 0; i < c.length; i++) {
    l = (l + 0.05 * (r() * 2 - 1)) / 1.05;
    c[i] = l * 6 + (r() * 2 - 1) * 0.12;
  }
  const mk = (type, fr, q) => {
    const s = A.createBufferSource(),
      b = A.createBiquadFilter(),
      g = A.createGain();
    s.buffer = nb;
    s.loop = true;
    b.type = type;
    b.frequency.value = fr;
    b.Q.value = q;
    g.gain.value = 0;
    s.connect(b);
    b.connect(g);
    g.connect(amb);
    s.start(0, r() * 2);
    return g;
  };
  river = mk('bandpass', 620, 0.5);
  wind = mk('lowpass', 330, 0.4);
  rush = mk('highpass', 1700, 0.3);
  rainG = mk('highpass', 2300, 0.2);
  rainL = mk('bandpass', 900, 0.35);
  setVol();
  next = A.currentTime + 1.2;
}
let river,
  wind,
  rush,
  rainG,
  rainL,
  next = 0,
  phrase = 0,
  crick = 0,
  bird = 0;
export function setVol() {
  if (!A) return;
  mus.gain.value = vol.m * 0.5;
  amb.gain.value = vol.s * 0.55;
  sfxg.gain.value = vol.s * 0.7;
}
export const pause = p => A && (p ? A.suspend() : A.resume());
// 接完電話、切換 App 回來，有的手機不會自己恢復聲音，要等玩家碰一下螢幕
addEventListener('pointerup', () => A && A.state !== 'running' && !document.hidden && A.resume().catch(() => {}), true);
function pluck(f, t, v, out = mus, len = 2.6) {
  const o = A.createOscillator(),
    o2 = A.createOscillator(),
    g = A.createGain(),
    b = A.createBiquadFilter();
  o.type = 'triangle';
  o2.type = 'sawtooth';
  o.frequency.setValueAtTime(f * 1.006, t);
  o.frequency.exponentialRampToValueAtTime(f, t + 0.08);
  o2.frequency.value = f * 2.001;
  const g2 = A.createGain();
  g2.gain.setValueAtTime(0.16, t);
  g2.gain.exponentialRampToValueAtTime(0.002, t + 0.5);
  b.type = 'lowpass';
  b.frequency.setValueAtTime(f * 7 + 500, t);
  b.frequency.exponentialRampToValueAtTime(f * 1.6 + 150, t + 0.9);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(v, t + 0.006);
  g.gain.exponentialRampToValueAtTime(0.0008, t + len);
  o.connect(b);
  o2.connect(g2);
  g2.connect(b);
  b.connect(g);
  g.connect(out);
  o.start(t);
  o2.start(t);
  o.stop(t + len);
  o2.stop(t + len);
}
function flute(f, t, d, v) {
  const o = A.createOscillator(),
    g = A.createGain(),
    l = A.createOscillator(),
    lg = A.createGain(),
    n = A.createBufferSource(),
    nf = A.createBiquadFilter(),
    ng = A.createGain();
  o.type = 'sine';
  o.frequency.setValueAtTime(f * 0.97, t);
  o.frequency.linearRampToValueAtTime(f, t + 0.12);
  l.frequency.value = 5;
  lg.gain.setValueAtTime(0, t);
  lg.gain.linearRampToValueAtTime(f * 0.008, t + d * 0.6);
  l.connect(lg);
  lg.connect(o.frequency);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(v, t + 0.16);
  g.gain.linearRampToValueAtTime(v * 0.75, t + d * 0.7);
  g.gain.linearRampToValueAtTime(0, t + d);
  n.buffer = nb;
  n.loop = true;
  nf.type = 'bandpass';
  nf.frequency.value = f * 2;
  nf.Q.value = 3;
  ng.gain.value = 0.05;
  n.connect(nf);
  nf.connect(ng);
  ng.connect(g);
  o.connect(g);
  g.connect(mus);
  for (const q of [o, l, n]) {
    q.start(t);
    q.stop(t + d + 0.05);
  }
}
function pad(f, t, d, v) {
  for (const k of [1, 1.003, 0.5]) {
    const o = A.createOscillator(),
      g = A.createGain();
    o.type = 'sine';
    o.frequency.value = f * k;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + d * 0.35);
    g.gain.linearRampToValueAtTime(0, t + d);
    o.connect(g);
    g.connect(mus);
    o.start(t);
    o.stop(t + d);
  }
}
// 五聲音階樂句
const PH = [
    [0, 2, 4, 7, 4],
    [7, 9, 12, 9, 7],
    [4, 7, 9, 7, 4, 2],
    [12, 9, 7, 4, 2, 0],
    [0, 4, 2, -3, 0],
    [9, 7, 12, 14, 12]
  ],
  RT = [50, 50, 55, 47];
export function tick(st) {
  if (!A || A.state !== 'running') return;
  const t = A.currentTime,
    k = 0.08;
  river.gain.setTargetAtTime(st.river * 0.55, t, 0.4);
  rush.gain.setTargetAtTime(st.rush * 0.16, t, 0.4);
  const rn = st.rain || 0;
  rainG.gain.setTargetAtTime(rn * 0.2, t, 0.8);
  rainL.gain.setTargetAtTime(rn * 0.42, t, 0.8);
  wind.gain.setTargetAtTime(0.1 + st.high * 0.45 + st.fast * 0.5, t, 0.5);
  if (t > next - 0.1) {
    const rt = RT[((phrase / 2) | 0) % 4] + (st.night > 0.5 ? -2 : 0),
      p = PH[(r() * PH.length) | 0];
    let q = next;
    const slow = st.night > 0.5 ? 1.5 : 1;
    pad(N2F(rt - 12), q, 8 * slow, 0.05);
    pad(N2F(rt - 5), q + 0.3, 7.5 * slow, 0.028);
    if (st.dragon) {
      for (let i = 0; i < 8; i++) pluck(N2F(rt + [0, 7, 12, 14, 16, 14, 12, 7][i]), q + i * 0.36, 0.12);
      flute(N2F(rt + 24 + [0, 2, 4, 7][phrase % 4]), q + 0.6, 2.4, 0.05);
    } else {
      if (phrase % 3 === 2) p.slice(0, 4).forEach((n, i) => flute(N2F(rt + 24 + n), q + i * 1.25 * slow, 1.35 * slow, 0.036));
      else {
        let c = q;
        p.forEach((n, i) => {
          pluck(N2F(rt + 12 + n), c, 0.13 + r() * 0.05);
          if (r() < 0.35) pluck(N2F(rt + n), c + 0.02, 0.07);
          c += (r() < 0.3 ? 0.36 : 0.72) * slow;
        });
      }
    }
    phrase++;
    next += (st.dragon ? 3.1 : 5.6 + r() * 2.6) * slow;
  }
  if (st.night > 0.4 && t > crick) {
    crick = t + 0.5 + r() * 0.9;
    for (let i = 0; i < 4; i++) chirp(4300 + r() * 180, t + i * 0.055, 0.03, 0.01 * st.night);
  }
  if (st.night < 0.3 && !(st.rain > 0.4) && t > bird) {
    bird = t + 2 + r() * 5;
    const f = 2100 + r() * 1500;
    for (let i = 0; i < 2 + r() * 3; i++) chirp(f * (1 + 0.25 * r()), t + i * 0.13, 0.09, 0.018, 1.3);
  }
}
function chirp(f, t, d, v, sl = 1) {
  const o = A.createOscillator(),
    g = A.createGain();
  o.type = 'sine';
  o.frequency.setValueAtTime(f, t);
  o.frequency.linearRampToValueAtTime(f * sl, t + d);
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(v, t + d * 0.2);
  g.gain.linearRampToValueAtTime(0, t + d);
  o.connect(g);
  g.connect(amb);
  o.start(t);
  o.stop(t + d + 0.01);
}
function nz(fr, q, d, v, type = 'bandpass', to) {
  const t = A.currentTime,
    s = A.createBufferSource(),
    b = A.createBiquadFilter(),
    g = A.createGain();
  s.buffer = nb;
  b.type = type;
  b.frequency.setValueAtTime(fr, t);
  if (to) b.frequency.exponentialRampToValueAtTime(to, t + d);
  b.Q.value = q;
  g.gain.setValueAtTime(v, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + d);
  s.connect(b);
  b.connect(g);
  g.connect(sfxg);
  s.start(t, r());
  s.stop(t + d);
}
export function sfx(n, v = 1) {
  if (!A || A.state !== 'running') return;
  const t = A.currentTime,
    P = (a, s, g = 0.16) => a.forEach((k, i) => pluck(N2F(k), t + i * s, g, sfxg, 1.2));
  ({
    step: () => nz(900 + r() * 500, 0.8, 0.09, 0.22 * v),
    splash: () => nz(1300, 0.6, 0.22, 0.4 * v, 'bandpass', 500),
    jump: () => nz(500, 0.7, 0.16, 0.25, 'bandpass', 1200),
    land: () => nz(260, 0.8, 0.2, 0.9),
    roll: () => nz(420, 0.6, 0.34, 0.7, 'bandpass', 900),
    dodge: () => {
      nz(1400, 0.8, 0.3, 0.5, 'bandpass', 3200);
      P([83, 88], 0.05, 0.1);
    },
    glide: () => {
      nz(500, 0.6, 0.7, 0.5, 'bandpass', 1500);
      P([74, 79], 0.07, 0.08);
    },
    // 紫嘯鶇警戒聲：主頻約 5.5 kHz、長 0.8 秒（師大樣區錄音的平均值）
    thrush: () => {
      for (const [k, g] of [
        [1, 0.05],
        [1.012, 0.026],
        [0.5, 0.008]
      ]) {
        const o = A.createOscillator(),
          q = A.createGain();
        o.frequency.setValueAtTime(5150 * k, t);
        o.frequency.linearRampToValueAtTime(5700 * k, t + 0.1);
        o.frequency.linearRampToValueAtTime(5450 * k, t + 0.8);
        q.gain.setValueAtTime(0, t);
        q.gain.linearRampToValueAtTime(g * v, t + 0.05);
        q.gain.setValueAtTime(g * v, t + 0.62);
        q.gain.linearRampToValueAtTime(0, t + 0.8);
        o.connect(q);
        q.connect(sfxg);
        o.start(t);
        o.stop(t + 0.82);
      }
    },
    elder: () => {
      nz(140, 0.7, 0.9, 1.1);
      for (const f of [73, 110]) flute(f, t, 1.6, 0.1);
    },
    clang: () => {
      for (const [f, g, d] of [
        [1240, 0.1, 0.35],
        [2860, 0.07, 0.22],
        [4310, 0.045, 0.13]
      ])
        ring(f * (0.99 + r() * 0.02), t, d, g * v);
    },
    ui: () => P([81], 0, 0.07),
    page: () => nz(2600, 0.7, 0.25, 0.25, 'bandpass', 900),
    brush: () => nz(3000, 1.2, 0.12, 0.1 * v),
    ink: () => P([69, 74, 76, 81], 0.075),
    star: () => P([74, 78, 81, 86, 90], 0.09, 0.14),
    alert: () => P([76, 70], 0.06, 0.16),
    watch: () => P([72], 0, 0.08),
    pick: () => P([79, 84], 0.05, 0.1),
    throw: () => nz(800, 0.8, 0.2, 0.25, 'bandpass', 1800),
    hit: () => nz(180, 0.6, 0.35, 1.6),
    talk: () => chirpS(300 + r() * 90),
    quest: () => P([62, 69, 74, 78, 81], 0.11, 0.15),
    dragon: () => {
      for (const f of [98, 147, 196]) flute(f, t, 3.4, 0.12);
    }
  })[n]?.();
}
function ring(f, t, d, g0) {
  const o = A.createOscillator(),
    g = A.createGain();
  o.frequency.value = f;
  g.gain.setValueAtTime(g0, t);
  g.gain.exponentialRampToValueAtTime(0.0005, t + d);
  o.connect(g);
  g.connect(sfxg);
  o.start(t);
  o.stop(t + d + 0.02);
}
function chirpS(f) {
  const t = A.currentTime,
    o = A.createOscillator(),
    g = A.createGain();
  o.type = 'triangle';
  o.frequency.setValueAtTime(f, t);
  o.frequency.linearRampToValueAtTime(f * 0.9, t + 0.06);
  g.gain.setValueAtTime(0.05, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + 0.07);
  o.connect(g);
  g.connect(sfxg);
  o.start(t);
  o.stop(t + 0.08);
}
