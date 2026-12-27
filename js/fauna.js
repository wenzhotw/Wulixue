// 動物動作。四足先決定腳掌踩在哪裡，再反推髖、膝、踝三個關節，所以支撐期腳掌不滑，坐臥時也踩得到地。
// 慢走是側對步序（左後、左前、右後、右前），加速成對角小跑，再快就前後腿齊蹬、背脊屈伸。
//
// pose(o, s) 每幀呼叫。s 可以給：
//   v 速度（公尺／秒）、ph 步相、t 時間、id 錯開用的編號、dt
//   sl 睡、eat 低頭吃、sit 坐、lie 趴（醒著）、tilt 歪頭（-1..1）、look 轉頭（-1..1）、al 警覺 0..1
//   happy 搖尾巴、wind 蓄力、charge 衝撞、daze 暈、hide 縮殼、fly 飛（滑翔）、hop 與 air 跳起的高度與升降
//   scratch 抓癢、shake 甩水、wade 涉水（抬腳高一點）、idle:false 不要自己做小動作
import {T, clamp, lerp, sm} from './core.js';
const TAU = Math.PI * 2,
  fr = x => x - Math.floor(x),
  {sin, cos, abs, max, min, sqrt, atan2, asin, acos, hypot, sign} = Math;
const LID = 0.16, // 眼皮骨放大這麼多就閉上（blender/fauna/assemble.py 的 LID）
  HIDE = 20; // 張開的翅平時縮成二十分之一藏在身體裡

// ---------------------------------------------------------------- 各種動物的步態與姿勢
// a 走路的半步幅、ar 奔跑的半步幅、h 抬腳高（都以腿長為 1）；trot、run 換步的速度（模型比例，公尺／秒）
// air 騰空高、pit 奔跑俯仰、arch 背脊屈伸；eat 吃東西時 [頸, 頭, 前身高, 前腳一前一後的距離]；up 趴著、坐著、奔跑時身體另外墊高多少（公尺），肚子剛好碰地
// 坐臥：hf、hb 肩高與髖高的倍率，F、B 踝的位置與掌的角度 [高, 離髖多遠, 角度]
// nap 睡著時頸、頭低多少、往旁邊轉多少
const NAP = [0.42, 0.22, 0],
  low = q => ({hf: 0.5, hb: 0.5, F: null, B: null, nap: NAP, ...q}),
  DEER = low({nap: [0.24, 0.22, 0.3], hf: 0.46, hb: 0.47, F: [0.07, 0.34, 1.45], B: [0.08, -0.2, -1.5]}),
  DOG = low({hf: 0.44, hb: 0.36, F: [0.05, 0.22, -1.35], B: [0.08, -0.12, -1.45]}),
  SIT = low({hf: 0.97, hb: 0.42, B: [0.08, 0.02, -1.4]});
const K = {
  jingqiang: {
    a: 0.3,
    ar: 0.62,
    h: 0.2,
    trot: 1.6,
    run: 4.6,
    air: 0.42,
    pit: 0.26,
    arch: 0.2,
    lie: DEER,
    sit: SIT,
    up: [-0.022, 0, 0],
    eat: [1.73, -1.08, 0.88]
  },
  sika: {
    a: 0.3,
    ar: 0.62,
    h: 0.17,
    trot: 2.2,
    run: 6.4,
    air: 0.3,
    pit: 0.2,
    arch: 0.14,
    lie: DEER,
    sit: SIT,
    up: [-0.05, 0, 0],
    eat: [1.6, -0.92, 0.81, 0.4]
  },
  buffalo: {a: 0.27, ar: 0.5, h: 0.13, trot: 2.5, run: 99, lie: DEER, sit: SIT, up: [0.05, 0, 0], eat: [0.9, -0.37, 0.9]},
  pig: {
    a: 0.32,
    ar: 0.6,
    h: 0.18,
    trot: 1.6,
    run: 4,
    air: 0.12,
    pit: 0.12,
    arch: 0.1,
    lie: DOG,
    sit: SIT,
    up: [0.115, 0.045, 0],
    eat: [0.58, -0.08, 0.9]
  },
  suodu: {
    a: 0.5,
    ar: 0.95,
    h: 0.3,
    trot: 1,
    run: 2.8,
    air: 0.4,
    pit: 0.2,
    arch: 0.42,
    lie: DOG,
    sit: SIT,
    curl: 1,
    up: [0.03, 0.035, 0.035],
    eat: [0.79, -0.42, 0.86]
  },
  mengli: {
    a: 0.44,
    ar: 0.85,
    h: 0.26,
    trot: 1.1,
    run: 3,
    air: 0.3,
    pit: 0.18,
    arch: 0.34,
    lie: DOG,
    sit: SIT,
    curl: 1,
    up: [0.012, 0.018, 0.001],
    eat: [0.93, -0.59, 0.84]
  },
  yohuan: {
    a: 0.5,
    ar: 0.95,
    h: 0.3,
    trot: 0.9,
    run: 2.6,
    air: 0.3,
    pit: 0.16,
    arch: 0.32,
    lie: DOG,
    sit: SIT,
    curl: 1,
    up: [0.018, 0.018, 0.012],
    eat: [0.39, -0.08, 0.86]
  },
  shexiang: {
    a: 0.42,
    ar: 0.85,
    h: 0.25,
    trot: 1.1,
    run: 3,
    air: 0.32,
    pit: 0.18,
    arch: 0.32,
    lie: DOG,
    sit: SIT,
    curl: 1,
    eat: [1.25, -0.84, 0.84]
  },
  zhangwu: {
    a: 0.5,
    ar: 0.95,
    h: 0.3,
    trot: 0.6,
    run: 1.3,
    air: 0.5,
    pit: 0.2,
    arch: 0.35,
    lie: DOG,
    sit: SIT,
    curl: 1,
    up: [0.02, 0.042, 0.03],
    eat: [1.36, -0.89, 0.92]
  },
  jiali: {
    a: 0.38,
    ar: 0.95,
    h: 0.22,
    trot: 1.4,
    run: 3.4,
    air: 0.2,
    pit: 0.1,
    arch: 0.18,
    lie: low({hf: 0.62, hb: 0.62, F: [0.1, 0.05, 1.2], B: [0.14, -0.02, -0.7]}),
    curl: 1.5,
    up: [-0.018, 0, 0],
    eat: [0.2, -0.02, 0.94]
  },
  macaque: {
    a: 0.36,
    ar: 0.7,
    h: 0.2,
    trot: 1.6,
    run: 3.8,
    air: 0.24,
    pit: 0.18,
    arch: 0.3,
    lie: low({hf: 0.9, hb: 0.3, F: [0.1, 0.3, -1.2], B: [0.09, 0.3, -1.35]}),
    sit: low({hf: 1.0, hb: 0.3, F: [0.34, 0.4, -0.5], B: [0.07, 0.34, -1.3]}),
    up: [0.014, 0.018, 0],
    eat: [1.42, -0.87, 0.8]
  },
  dog: {
    a: 0.36,
    ar: 0.72,
    h: 0.22,
    trot: 1.5,
    run: 3.8,
    air: 0.2,
    pit: 0.14,
    arch: 0.24,
    lie: DOG,
    nap: [1.35, -1.05, 0.2],
    sit: SIT,
    curl: 0.45,
    eat: [1.61, -1.04, 0.76]
  }
};
// 每種都補齊同樣的欄位、同樣的順序：形狀一致，瀏覽器讀起來快，也不必另外裝箱
for (const n in K)
  K[n] = {
    a: 0.5,
    ar: 0.5,
    h: 0.5,
    trot: 0.5,
    run: 0.5,
    air: 0,
    pit: 0,
    arch: 0,
    curl: 0,
    lie: null,
    sit: null,
    nap: null,
    up: [0, 0, 0],
    ...K[n],
    eat: [...K[n].eat, 0].slice(0, 4)
  };
// 落腳點與尾尖，由 blender/fauna/contact.py 從模型量出來（公尺，高與前後）。每隻腳相對於踝的四個點：
// 趾尖、腳跟、掌往前與往後整個翻過去時最低的地方；先前腳、再後腳，最後是尾尖相對於尾巴第二節，以及尾巴的粗細。鳥只有趾尖與腳跟
const SOLE = {
  jingqiang: [
    -0.123, 0.036, -0.124, 0.009, -0.122, 0.036, -0.084, -0.022, -0.169, 0.046, -0.169, 0.017, -0.168, 0.047, -0.129, -0.014, -0.08, -0.01, 0.014
  ],
  sika: [
    -0.306, 0.072, -0.308, 0.017, -0.306, 0.072, -0.221, -0.043, -0.401, 0.088, -0.401, 0.037, -0.401, 0.088, -0.308, -0.026, -0.115, -0.004, 0.017
  ],
  suodu: [
    -0.028, 0.037, -0.028, 0.005, -0.028, 0.038, -0.006, -0.008, -0.036, 0.052, -0.037, 0.018, -0.036, 0.053, -0.012, -0.011, -0.043, -0.206, 0.034
  ],
  mengli: [
    -0.033, 0.04, -0.035, 0.006, -0.033, 0.041, -0.012, -0.01, -0.045, 0.059, -0.047, 0.024, -0.045, 0.059, -0.011, -0.014, 0.054, -0.277, 0.087
  ],
  yohuan: [
    -0.024, 0.038, -0.02, 0.004, -0.023, 0.039, -0.009, -0.006, -0.026, 0.047, -0.026, 0.016, -0.026, 0.047, -0.005, -0.011, -0.032, -0.124, 0.03
  ],
  shexiang: [
    -0.038, 0.034, -0.039, 0.005, -0.038, 0.035, -0.006, -0.009, -0.056, 0.051, -0.058, 0.024, -0.056, 0.051, -0.017, -0.009, -0.034, -0.192, 0.03
  ],
  dog: [-0.124, 0.061, -0.125, 0.009, -0.124, 0.062, -0.071, -0.017, -0.148, 0.076, -0.152, 0.028, -0.148, 0.076, -0.012, -0.02, 0.089, 0.09, 0.044],
  jiali: [
    -0.02, 0.009, -0.022, -0.039, -0.01, 0.018, -0.02, -0.041, -0.026, 0.072, -0.028, 0.011, -0.024, 0.074, -0.013, -0.015, -0.021, -0.224, 0.02
  ],
  zhangwu: [
    -0.018, 0.036, -0.017, 0.002, -0.018, 0.036, -0.009, -0.006, -0.02, 0.058, -0.018, 0.006, -0.02, 0.059, -0.009, -0.008, 0.149, -0.276, 0.053
  ],
  macaque: [
    -0.052, 0.066, -0.056, 0.012, -0.052, 0.066, -0.005, -0.012, -0.052, 0.109, -0.046, 0.017, -0.052, 0.109, -0.01, -0.02, -0.175, -0.171, 0.022
  ],
  buffalo: [
    -0.344, 0.141, -0.328, -0.014, -0.339, 0.145, -0.235, -0.106, -0.435, 0.194, -0.424, 0.051, -0.435, 0.194, -0.331, -0.064, -0.33, 0.029, 0.03
  ],
  pig: [-0.108, 0.065, -0.105, 0, -0.108, 0.065, -0.058, -0.051, -0.119, 0.087, -0.113, 0.018, -0.118, 0.088, -0.028, -0.04, 0.078, 0.054, 0.032],
  lanxin: [0, 0.034, 0, -0.021],
  zixiao: [0, 0.03, 0, -0.018],
  pheasant: [0.001, 0.063, 0.001, -0.039],
  egret: [0, 0.063, 0, -0.039],
  rooster: [0.001, 0.05, 0.001, -0.031],
  hen: [0.001, 0.05, 0.001, -0.031]
};
for (const t of [K, SOLE]) {
  t.sika_f = t.sika;
  t.dog_y = t.dog;
}
// 落腳的先後：走、小跑、齊蹬
const f3 = (...a) => Float64Array.from(a),
  OFF = {BL: f3(0, 0, 0), FL: f3(0.25, 0.5, 0.46), BR: f3(0.5, 0.5, 0.07), FR: f3(0.75, 1, 0.55)};

// pose() 每幀每隻都跑，裡面不配置新物件，免得手機常常停下來回收記憶體：
// 要回傳好幾個值的放在 G，骨名先拼好，左右用索引 0、1
const G = {tr: 0.5, bd: 0.5, duty: 0.5, S: 0.5, r: 0.5, age: 0.5, back: 0.5};
const EAR = ['earL', 'earR'],
  WING = ['wingL', 'wingR'],
  FOLD = ['foldL', 'foldR'],
  TIP = ['tipL', 'tipR'];
/** 步頻上限（每秒幾個循環），腿愈短愈快；再快就靠加大步幅、縮短著地的時間，不然腳會滑 */
const top = L => clamp(6.6 - L * 5, 4.2, 6.2);
/** 步態：G.tr 小跑程度、G.bd 奔跑程度、G.duty 支撐期比例、G.S 半步幅／腿長；v 是模型比例的速度、L 腿長 */
function gait(k, v, L) {
  const tr = sm(k.trot * 0.8, k.trot * 1.3, v),
    bd = k.air ? sm(k.run * 0.8, k.run * 1.1, v) : 0;
  G.tr = tr;
  G.bd = bd;
  G.duty = lerp(lerp(lerp(0.66, 0.5, tr), 0.34, (1 - bd) * sm(k.trot * 1.8, k.trot * 4, v)), lerp(0.28, 0.2, sm(k.run * 1.1, k.run * 2, v)), bd);
  const S = lerp(k.a * lerp(0.7, 1.25, clamp(v / (k.trot * 2.4))), k.ar, bd);
  G.S = max(S, min((v * G.duty) / (2 * L * top(L)), max(k.ar, S)));
}
/** 步頻：支撐期身體前進的距離＝兩倍半步幅，所以腳不滑 */
export function stride(o, v) {
  const u = o.userData,
    k = K[u.fauna],
    w = V[u.fauna],
    L = u.parts.legFL.userData.at[1];
  if (u.fauna === 'hukong') return min(5, (v / u.sc) * CRAWL_HZ);
  if (!k && !w) return v;
  if (k) gait(k, v / u.sc, L);
  else walk2(w, v / u.sc, L);
  if (w?.hop) return v > 0.1 ? HOP : 0;
  return min(top(L), (v * G.duty) / (2 * G.S * L * u.sc + 1e-3));
}

// ---------------------------------------------------------------- 小工具
/** 以 k 的速度把骨頭轉過去 */
const S1 = (b, x, y, z, k) => {
  const r = b.rotation;
  r.set(r.x + (x - r.x) * k, r.y + (y - r.y) * k, r.z + (z - r.z) * k);
};
const wrap = a => a - TAU * Math.round(a / TAU);
/** 偶爾抽動一下：每 per 秒看一次要不要動，動的話回傳衰減的來回擺 */
const twitch = (t, id, per, odds = 0.5) => {
  const q = t / per + id * 0.618,
    n = Math.floor(q),
    a = (q - n) * per;
  return fr(sin(n * 12.9898 + id * 78.233) * 43758.5453) < odds && a < 0.6 ? sin(a * 26) * Math.exp(-a * 6.5) : 0;
};
/** 閒著時自己找事做：每 per 秒排一格，G.r 這格的亂數、G.age 這格過了幾秒 */
const slot = (t, id, per) => {
  const q = t / per + fr(id * 0.377),
    n = Math.floor(q);
  G.r = fr(sin(n * 91.345 + id * 47.853) * 24634.6345);
  G.age = (q - n) * per;
};
/** 漸進漸出的時間窗 */
const win = (a, len, e = 0.35) => (a > 0 && a < len ? min(sm(0, e, a), sm(len, len - e, a)) : 0);
/** 眨眼、耳朵、下巴：所有有這些骨頭的動物共用 */
function face(p, sl, et, al, id, t, ear = 1) {
  const b = fr(t * 0.21 + id * 0.37),
    lid = max(sl, b < 0.032 ? sin((b / 0.032) * Math.PI) : 0);
  p.lid.scale.setScalar(1 + LID * lid);
  p.jaw.rotation.x = et * (0.1 + 0.1 * sin(t * 9 + id)) * (1 - sl);
  if (!ear) return;
  const bk = G.back;
  for (let i = 0; i < 2; i++) {
    const m = i ? -1 : 1,
      f = twitch(t + i * 1.7, id + m, 2.3, 0.45) * ear;
    // 警覺時往前轉，逃跑時往後貼，睡著時放鬆垂向兩側
    S1(p[EAR[i]], (bk * 0.7 - al * 0.12) * ear, m * (-0.35 * al + 0.35 * bk + f * 0.7), m * (-0.25 * sl * ear + f * 0.35), 0.35);
  }
}

// ---------------------------------------------------------------- 四足
/** 掌的幾個點與掌心 (cy, cz)，都相對於踝 */
const sole = (m, i, n) => ({pt: Float64Array.from(m.slice(i, i + n)), cy: (m[i] + m[i + 2]) / 2, cz: (m[i + 1] + m[i + 3]) / 2});
/** 掌轉了 psi 以後，踝至少要多高，趾尖和腳跟才不會插進地裡 */
const clear = (r, psi) => {
  const c = cos(psi),
    s = sin(psi),
    q = r.pt;
  let h = -1;
  for (let i = 0; i < q.length; i += 2) h = max(h, q[i + 1] * s - q[i] * c);
  return h;
};
/** 由骨頭的靜止位置量出各節的長度與方向（只看側面：y 上、z 前） */
function rig(u) {
  const p = u.parts,
    at = n => p[n].userData.at,
    m = SOLE[u.fauna],
    R = {F: at('body'), B: at('hip'), legs: [], tail: null};
  for (const q in OFF) {
    const H = at('leg' + q),
      N = at('mid' + q),
      A = at('foot' + q),
      a = [N[1] - H[1], N[2] - H[2]],
      b = [A[1] - N[1], A[2] - N[2]],
      ta = atan2(a[1], a[0]);
    R[q] = {
      front: q[0] === 'F',
      m: q[1] === 'L' ? 1 : -1,
      off: OFF[q],
      h: H[1],
      z: H[2],
      la: hypot(...a),
      lb: hypot(...b),
      ta,
      tb: atan2(b[1], b[0]),
      s: sign(wrap(ta - atan2(A[2] - H[2], A[1] - H[1]))) || 1,
      ...sole(m, q[0] === 'F' ? 0 : 8, 8),
      gz: 0,
      leg: p['leg' + q],
      mid: p['mid' + q],
      foot: p['foot' + q]
    };
    R[q].gz = A[2] + R[q].cz;
    R.legs.push(R[q]);
  }
  R.L = R.FL.h;
  R.D = R.FL.z - R.BL.z;
  R.q = hypot(R.FL.h - R.BL.h, R.D); // 肩到髖的長度與靜止時的斜度
  R.tilt = atan2(R.D, R.FL.h - R.BL.h);
  R.mh = (R.FL.h + R.BL.h) / 2;
  R.mz = (R.FL.z + R.BL.z) / 2;
  // 尾巴兩節：尾根的位置，各節往後多長、往上多少，粗細
  const a = at('tail'),
    b = at('tail2'),
    y1 = b[1] - a[1],
    z1 = b[2] - a[2];
  R.tail = {y: a[1], z: a[2], y1, z1, y2: m[16], z2: m[17], r: m[18], len: hypot(y1, z1) + hypot(m[16], m[17]) + m[18]};
  return R;
}
/** 要反推的那隻腳：髖在 (hy, hz)、踝要到 (ay, az)、掌轉 psi、身體已經轉了 beta、搆不到時髖最多滑 slack、往外張 splay */
const J = {hy: 0.5, hz: 0.5, ay: 0.5, az: 0.5, psi: 0.5, beta: 0.5, slack: 0.5, splay: 0.5};
/** 反推兩節的角度。搆不到就把肩胛（髖）往目標滑一點 */
function reach(r) {
  let dy = J.ay - J.hy,
    dz = J.az - J.hz,
    d = sqrt(dy * dy + dz * dz);
  const far = (r.la + r.lb) * 0.996;
  let oy = 0,
    oz = 0;
  if (d > far) {
    const q = min(d - far, J.slack) / d;
    oy = dy * q;
    oz = dz * q;
    dy -= oy;
    dz -= oz;
    d = min(sqrt(dy * dy + dz * dz), far);
  }
  d = max(d, abs(r.la - r.lb) * 1.03 + 1e-4);
  const a1 = atan2(dz, dy) + r.s * acos(clamp((r.la * r.la + d * d - r.lb * r.lb) / (2 * r.la * d), -1, 1)),
    a2 = atan2(dz - sin(a1) * r.la, dy - cos(a1) * r.la),
    f1 = wrap(a1 - r.ta),
    f2 = wrap(a2 - r.tb),
    c = cos(J.beta),
    s = sin(J.beta),
    at = r.leg.userData.rest;
  r.leg.position.set(at.x, at.y + oy * c + oz * s, at.z - oy * s + oz * c);
  r.leg.rotation.set(f1 - J.beta, 0, J.splay);
  r.mid.rotation.set(f2 - f1, 0, 0);
  r.foot.rotation.set(J.psi - f2, 0, 0);
}
/** 每隻四足的狀態。前六個跨幀漸變：靜了多久、睡、吃、坐、臥、抓癢；其餘是這一幀算好給腿、頭、尾用的 */
const state = () => ({
  ...{calm: 0, sl: 0, et: 0, sit: 0, lie: 0, sc: 0},
  ...{e: 0, on: 0, run: 0, tr: 0, bd: 0, duty: 0, S: 0, shk: 0, str: 0, cr: 0, br: 0, al: 0}, // 走動、跑、步態、甩身、伸懶腰、蜷曲、呼吸、警覺
  ...{air: 0, bx: 0, by: 0, bz: 0, bf: 0, bh: 0} // 身體騰空、俯仰、位移，前後半身的彎曲
});
const SCRATCH = 1,
  SHAKE = 2,
  STRETCH = 3;
function quad(o, u, p, k, s, n) {
  const R = u.rig || (u.rig = rig(u)),
    W = u.quad || (u.quad = state());
  mood(u, W, k, s, n);
  trunk(R, W, p, k, s, n);
  for (let i = 0; i < 4; i++) limb(R.legs[i], R, W, k, s, n);
  crown(W, p, k, s, n);
  brush(W, p, k, s, n);
  sweepOff(R, W, p);
  if (n === 'zhangwu') glide(u, p, R, s, W.e);
  if (n === 'jiali') ball(p, W);
}
/** 要做什麼：各種姿勢的權重，隨時間漸變 */
function mood(u, W, k, s, n) {
  const {t, id} = s,
    dt = s.dt || 0.016,
    e3 = min(1, dt * 3.2),
    v = s.v / u.sc,
    on = sm(0.02, 0.25, v),
    al = s.al || 0;
  gait(k, v, u.parts.legFL.userData.at[1]);
  slot(t, id, 11);
  const r0 = G.r,
    age = G.age;
  // 閒著的時候偶爾抓癢、伸懶腰、甩身體；有人靠近、在走動或在吃就不做
  const calm = s.idle !== false && on < 0.05 && al < 0.2 && !s.eat && !s.sl && !s.wind && !s.daze,
    act = calm && W.calm > 1 ? (r0 < 0.16 && k.sit ? SCRATCH : r0 < 0.26 ? SHAKE : r0 < 0.36 && k.air ? STRETCH : 0) : 0,
    sit = s.sl ? 0 : max(s.sit || 0, s.scratch || 0, act === SCRATCH && age < 4.6 ? 1 : 0, n === 'macaque' ? u.st || 0 : 0),
    sc = max(s.scratch || 0, act === SCRATCH ? win(age - 0.8, 3.4) : 0);
  W.calm = calm ? W.calm + dt : 0;
  W.shk = max(s.shake || 0, act === SHAKE ? win(age, 1.1, 0.18) : 0);
  W.str = act === STRETCH ? win(age, 2.6, 0.7) : 0;
  W.sl += ((s.sl || 0) - W.sl) * e3;
  W.et += ((s.eat || 0) - W.et) * min(1, dt * 5);
  W.sit += (sit - W.sit) * min(1, dt * 4.5);
  W.lie += (max(s.sl || 0, s.lie || 0) - W.lie) * e3;
  W.sc += (sc - W.sc) * min(1, dt * 8);
  W.e = min(1, dt * 9);
  W.on = on;
  W.al = al;
  W.tr = G.tr;
  W.bd = G.bd;
  W.duty = G.duty;
  W.S = G.S;
  W.run = G.bd * on;
  W.cr = k.curl * W.sl;
  W.br = sin(t * (W.sl > 0.5 ? 1.3 : 2.4) + id);
  G.back = clamp(W.run + (s.charge ? 0.8 : 0) + (s.wind ? 0.5 : 0));
}
/** 身體的高度、俯仰與背脊 */
function trunk(R, W, p, k, s, n) {
  const {on, tr, bd, run, sit, lie, str, cr, br, e} = W,
    {t, ph} = s,
    B = p.bodyG,
    rest = B.userData.rest,
    L = R.L,
    P = k.lie,
    Q = k.sit || P,
    f = fr(ph);
  // 走路略沉，小跑一步一起伏，奔跑時後腿蹬完騰空
  const c2 = cos((ph - 0.08) * TAU * 2),
    fl1 = f > 0.26 && f < 0.52 ? max(0, sin(((f - 0.26) / 0.26) * Math.PI)) : 0,
    fl2 = f > 0.8 ? sin(((f - 0.8) / 0.2) * Math.PI) : 0,
    air = k.air * run * (fl1 + fl2 * 0.45) * L,
    dip = on * lerp(lerp(0.03, 0.055, tr), 0.1, bd),
    wave = on * (1 - bd) * lerp(0.008, 0.022, tr);
  let hf = 1 - dip + wave * c2 - (s.charge ? 0.08 : 0) - (s.wind ? 0.06 : 0),
    hb = 1 - dip + wave * cos((ph - 0.33) * TAU * 2);
  hf = lerp(hf, k.eat[2], W.et) - str * 0.24;
  hf = lerp(lerp(hf, Q.hf, sit), P.hf, lie);
  hb = lerp(lerp(hb, Q.hb, sit), P.hb, lie);
  // 肩與髖要在指定的高度，解出身體的俯仰
  const C = hf * R.FL.h - hb * R.BL.h,
    bx = acos(clamp(C / R.q, -1, 1)) - R.tilt - k.pit * run * cos((ph - 0.2) * TAU),
    cb = cos(bx),
    sb = sin(bx),
    by = hf * R.FL.h - (R.FL.h * cb - R.FL.z * sb) + air + lie * k.up[0] + sit * (1 - lie) * k.up[1] + run * k.up[2],
    // 坐下時前腳不動、屁股往前收；其餘以身體中央為準
    bz = lerp(R.mz - (R.mh * sb + R.mz * cb), R.FL.z - (R.FL.h * sb + R.FL.z * cb) - L * 0.05, max(sit, lie));
  B.position.set(s.wind ? sin(t * 46) * L * 0.03 : 0, rest.y + by, rest.z + bz);
  // 奔跑時收攏、伸展；走路時左右微擺；睡覺時蜷起來
  const fx = k.arch * run * cos((ph - 0.92) * TAU) + (n === 'jiali' ? cr * 0.32 : 0) - str * 0.1,
    sway = on * (1 - bd) * 0.05 * sin(ph * TAU),
    roll = W.shk * sin(t * 40) * 0.13 + (s.daze ? sin(t * 3.5 + 0.6) * 0.07 : 0) + on * (1 - bd) * 0.02 * sin(ph * TAU),
    bf = fx * 0.55 + (s.charge ? 0.06 : 0);
  B.rotation.set(bx, 0, roll);
  p.body.rotation.set(bf, lerp(p.body.rotation.y, sway * 0.5 + cr * 0.34, e), 0);
  p.hip.rotation.set(-fx, lerp(p.hip.rotation.y, -sway - cr * 0.42, e), 0);
  p.body.scale.set(1 + br * 0.014, 1 + br * 0.002, 1); // 呼吸往兩側脹；上下脹會把前腳也帶離地面
  W.air = air;
  W.bx = bx;
  W.by = by;
  W.bz = bz;
  W.bf = bf;
  W.bh = -fx;
}
/** 一條腿：先定掌心踩在哪裡，再反推關節 */
function limb(r, R, W, k, s, n) {
  const {on, tr, bd, duty, sit, lie, sc, str, bx} = W,
    t = s.t,
    L = R.L,
    P = k.lie,
    Q = k.sit || P,
    F = r.front,
    left = r.m > 0,
    pv = F ? R.F : R.B,
    bp = F ? W.bf : W.bh,
    cp = cos(bp),
    sp = sin(bp),
    cb = cos(bx),
    sb = sin(bx),
    y0 = pv[1] + (r.h - pv[1]) * cp - (r.z - pv[2]) * sp,
    z0 = pv[2] + (r.h - pv[1]) * sp + (r.z - pv[2]) * cp,
    hy = y0 * cb - z0 * sb + W.by,
    hz = y0 * sb + z0 * cb + W.bz,
    x0 = fr(s.ph - lerp(lerp(r.off[0], r.off[1], tr), r.off[2], bd));
  // 腳掌：支撐期等速向後，擺動期畫弧往前；離地前腳跟先起
  let x,
    lift = 0,
    psi;
  if (x0 < duty) {
    x = 1 - (2 * x0) / duty;
    psi = -0.1 * max(0, x) + 0.5 * sm(-0.35, -1, x);
  } else {
    const w = (x0 - duty) / (1 - duty);
    x = -1 + 2 * w * w * (3 - 2 * w);
    lift = sin(Math.PI * w ** 0.85);
    psi = lerp(0.5, -0.1, sm(0, 1, w)) + 0.75 * sin(Math.PI * min(1, w * 1.15));
  }
  const H = F ? L : R.BL.h;
  let gy = lift * (k.h + (s.wade ? 0.16 : 0)) * H * on * (1 + bd * 0.3) + (x0 < duty ? 0 : W.air * 0.85),
    gz = r.gz + x * W.S * H * on * 0.98 - (F ? 0 : bd * on * H * -0.12);
  if (n === 'jiali' && F) psi = psi * 0.5; // 前掌本來就是反摺著走
  psi *= on;
  if (str) gz += (F ? 0.34 : -0.12) * L * str;
  if (F) gz += (left ? 0.8 : -0.5) * k.eat[3] * L * W.et; // 頸子搆不到地，前腳一前一後把肩膀放低
  const cs = cos(psi),
    sn = sin(psi);
  let ay = gy - (r.cy * cs - r.cz * sn),
    az = gz - (r.cy * sn + r.cz * cs);
  // 坐臥
  if (sit > 0.01 && Q !== P) {
    const w = F ? Q.F : Q.B;
    if (w) {
      ay = lerp(ay, w[0] * H, sit);
      az = lerp(az, hz + w[1] * H, sit);
      psi = lerp(psi, w[2], sit);
    }
  }
  if (lie > 0.01) {
    const w = F ? P.F : P.B;
    ay = lerp(ay, w[0] * H, lie);
    az = lerp(az, hz + w[1] * H, lie);
    psi = lerp(psi, w[2], lie);
  }
  const kick = sc > 0.01 && left && !F;
  if (kick) {
    // 後腳抬到脖子旁邊快速抓
    ay = lerp(ay, hy + L * (0.34 + 0.06 * sin(t * 44)), sc);
    az = lerp(az, hz + L * (0.5 + 0.05 * sin(t * 44)), sc);
    psi = lerp(psi, -1.9, sc);
  }
  if (s.wind && F) {
    // 刨地
    const w = max(0, sin(t * 13 + (left ? 0 : Math.PI)));
    az -= w * 0.22 * L;
    ay += w * 0.1 * L;
    psi += w * 0.7;
  }
  ay = max(ay, clear(r, psi));
  const z = r.leg.rotation.z;
  J.hy = hy;
  J.hz = hz;
  J.ay = ay;
  J.az = az;
  J.psi = psi;
  J.beta = bx + bp;
  J.slack = H * 0.14;
  J.splay = z + ((kick ? sc * 0.45 : lie * (F ? 0.06 : 0.14) * r.m) - z) * W.e;
  reach(r);
}
/** 頭頸：抵銷身體的俯仰，低頭吃時邊嚼邊動 */
function crown(W, p, k, s, n) {
  const {on, bd, run, sl, et, lie, sc, str, shk, cr, br, al, e} = W,
    {t, id} = s,
    nap = k.nap || k.lie.nap,
    look = (s.look || 0) * (1 - sl) * (1 - et * 0.6),
    nod = on * (1 - bd) * 0.05 * cos((s.ph - 0.1) * TAU * 2),
    chew = et * sin(t * 8.5 + id) * 0.04;
  S1(
    p.neck,
    k.eat[0] * et -
      (W.bx + W.bf) * lerp(0.82, 0.5, sl) * (1 - et) +
      nod -
      al * 0.1 * (1 - run) +
      run * 0.12 +
      sl * nap[0] -
      lie * (1 - sl) * 0.12 +
      (s.wind ? 0.35 : 0) +
      (s.charge ? 0.3 : 0) +
      str * 0.1,
    look * 0.4 + cr * 0.75 + sl * nap[2] + sc * 0.35 + (s.daze ? sin(t * 3.5) * 0.3 : 0),
    0,
    max(e, run * 0.6)
  );
  S1(
    p.head,
    k.eat[1] * et + chew - nod * 0.8 + sl * nap[1] + br * 0.012 + (s.wind ? 0.42 : 0) + (s.charge ? 0.3 : 0) - W.sit * 0.05 + sc * 0.2,
    look * 0.65 + cr * 0.6 + sc * 0.3 + shk * sin(t * 40 + 1.2) * 0.25,
    look * -0.1 + (s.tilt || 0) * 0.42 + (s.daze ? sin(t * 7) * 0.35 : 0) + shk * sin(t * 40 + 0.8) * 0.3 + sc * 0.35,
    max(e, shk)
  );
  face(p, max(sl, sc * 0.7, str * 0.6), et, al, id, t, n === 'jiali' ? 0.3 : 1);
  if (str) p.jaw.rotation.x = str * 0.5;
}
/** 尾巴 */
function brush(W, p, k, s, n) {
  const {on, run, sl, lie, cr, br, al, e} = W,
    {t, id, ph} = s;
  if (n === 'jingqiang' || k === K.sika) {
    // 警戒與逃跑時翹起尾巴，露出底下的白毛
    S1(p.tail, max(run * 1.7, al > 0.6 ? 0.9 : 0) + twitch(t, id + 5, 3.1) * 0.5, twitch(t + 1, id + 9, 2.7) * 0.6, 0, e);
    S1(p.tail2, max(run * 0.6, al > 0.6 ? 0.3 : 0), 0, 0, e);
  } else if (k === K.dog) {
    const wag = s.happy ? 1 : 0,
      w = sin(t * (wag ? 15 : 3) + id) * (wag ? 1 : 0.18) * (1 - sl),
      dn = lie * 1.7 + run * 0.35 + (al > 0.6 ? -0.15 : 0);
    S1(p.tail, -dn, w * 0.42 + cr * 0.9, w * 0.3, max(e, wag * 0.5));
    S1(p.tail2, -dn * 0.9, sin(t * (wag ? 15 : 3) + id - 0.7) * (wag ? 0.4 : 0.1) * (1 - sl) + cr * 0.7, 0, max(e, wag * 0.5));
  } else if (n === 'buffalo' || n === 'pig') {
    const f = sin(t * 2.1 + id) * (0.6 + 0.4 * sin(t * 0.37 + id));
    S1(p.tail, 0.03, 0, f * 0.34, e);
    S1(p.tail2, 0, 0, sin(t * 2.1 + id - 0.7) * 0.45, e);
  } else {
    const q = t * (run > 0.5 ? 8 : 1.6) + id,
      down = max(W.sit, lie);
    S1(
      p.tail,
      -(W.bx + W.bh) * lerp(0.75, 1, down) - run * 0.12 * cos(ph * TAU) + (s.wind ? 0.25 : 0.02 * br) - down, // 坐臥時垂到地上，sweepOff 會停在地面
      sin(q) * 0.11 * (1 + on) + cr * 0.75,
      0,
      e
    );
    S1(p.tail2, -run * 0.15 * cos((ph - 0.12) * TAU) - down * 0.9, sin(q - 0.9) * 0.2 + cr * 1.0, 0, e);
  }
}
/** A·cosφ + B·sinφ 要剛好等於 C：從 f 轉到最近的那個角度 */
function turnTo(A, B, C, f) {
  const q = asin(clamp(C / sqrt(A * A + B * B), -1, 1)),
    a = atan2(A, B),
    x = wrap(q - a - f),
    y = wrap(Math.PI - q - a - f);
  return f + (abs(x) < abs(y) ? x : y);
}
/** 尾巴不要插進地裡：由尾根的高度反推兩節各自最低能垂到哪；捲到旁邊時也算得到 */
function sweepOff(R, W, p) {
  const T = R.tail,
    v = R.B,
    c = cos(W.bh),
    s = sin(W.bh),
    y0 = v[1] + (T.y - v[1]) * c - (T.z - v[2]) * s,
    z0 = v[2] + (T.y - v[1]) * s + (T.z - v[2]) * c,
    y = y0 * cos(W.bx) - z0 * sin(W.bx) + W.by; // 尾根離地多高
  if (y > T.len) return;
  const a = W.bx + W.bh,
    r1 = p.tail.rotation,
    r2 = p.tail2.rotation,
    c1 = cos(r1.y),
    c2 = cos(r2.y);
  let f = a + r1.x;
  if (y + T.y1 * cos(f) - T.z1 * c1 * sin(f) < T.r * 1.15) {
    f = turnTo(T.y1, -T.z1 * c1, T.r * 1.15 - y, f);
    r1.x = f - a;
  }
  const cf = cos(f),
    sf = sin(f),
    A = cf * T.y2 - sf * c1 * c2 * T.z2,
    B = -cf * c2 * T.z2 - sf * c1 * T.y2,
    C = T.r - y - (T.y1 * cf - T.z1 * c1 * sf) - sf * T.z2 * sin(r2.y) * sin(r1.y);
  if (A * cos(r2.x) + B * sin(r2.x) < C) r2.x = turnTo(A, B, C, r2.x);
}
/** 穿山甲睡覺：頭尾往腹側捲成一球，側躺 */
const BALL = [
  ['body', 0.5],
  ['hip', -0.75],
  ['neck', 1.05],
  ['head', 0.85],
  ['tail', -1.25],
  ['tail2', -1.35],
  ['legFL', -0.5],
  ['legFR', -0.5],
  ['midFL', -0.9],
  ['midFR', -0.9],
  ['legBL', -0.9],
  ['legBR', -0.9],
  ['midBL', 0.9],
  ['midBR', 0.9]
];
function ball(p, W) {
  if (W.sl < 0.01) return;
  const B = p.bodyG,
    q = sm(0, 1, W.sl),
    r = 1.15 * q;
  for (let i = 0; i < BALL.length; i++) {
    const b = p[BALL[i][0]].rotation;
    b.set(b.x + (BALL[i][1] - b.x) * q, i < 6 ? b.y * (1 - q) : b.y, b.z);
  }
  // 繞著身體中心側翻，再放到地上
  B.rotation.set(B.rotation.x * (1 - q), B.rotation.y, r);
  const c = 0.15;
  B.position.x = c * sin(r);
  B.position.y = lerp(B.position.y, B.userData.rest.y + 0.17 + W.br * 0.002 - c * cos(r), q);
}
/** 大赤鼯鼠滑翔：四肢攤開，把皮膜撐平 */
function glide(u, p, R, s, e) {
  const f = (u.fl = lerp(u.fl || 0, s.fly ? 1 : 0, e));
  for (let i = 0; i < 2; i++) p[WING[i]].scale.setScalar(1 + (HIDE - 1) * f);
  if (f < 0.001) return;
  for (let i = 0; i < 4; i++) {
    const r = R.legs[i],
      b = r.leg.rotation;
    b.set(lerp(b.x, r.front ? -1.0 : 0.95, f), b.y, lerp(b.z, r.m * (r.front ? 1.0 : 0.9), f));
    r.mid.rotation.x *= 1 - f;
    r.foot.rotation.x = lerp(r.foot.rotation.x, r.front ? -0.6 : 0.9, f);
  }
  if (f > 0.02) {
    const B = p.bodyG;
    B.rotation.x = lerp(B.rotation.x, 0.02, f);
    p.neck.rotation.x = lerp(p.neck.rotation.x, -0.15, f);
    p.tail.rotation.set(lerp(p.tail.rotation.x, -0.22, f), sin(s.t * 1.7) * 0.12 * f, 0);
    p.tail2.rotation.set(lerp(p.tail2.rotation.x, -0.5, f), sin(s.t * 1.7 - 0.8) * 0.16 * f, 0); // 尾巴拉平當舵
  }
}

// ---------------------------------------------------------------- 龜：四肢往旁邊划
const CRAWL_HZ = 6.4; // 每前進一公尺划幾下，配合下面的擺幅，腳才不會滑
// 三節骨頭、步序、左右、擺幅的中心往前或往後偏多少（前腳往後、後腳往前，划的時候才是直直往後推）
const CRAWL = [
  ['legBL', 'midBL', 'footBL', 0, 1, 0.4],
  ['legFL', 'midFL', 'footFL', 0.28, 1, -0.4],
  ['legBR', 'midBR', 'footBR', 0.5, -1, 0.4],
  ['legFR', 'midFR', 'footFR', 0.78, -1, -0.4]
];
function turtle(o, u, p, s) {
  const t = s.t,
    id = s.id,
    ph = s.ph,
    dt = s.dt || 0.016,
    e = min(1, dt * 9),
    on = sm(0.02, 0.2, s.v / u.sc),
    sl = (u.sl = lerp(u.sl || 0, s.sl || 0, min(1, dt * 3))),
    et = (u.et = lerp(u.et || 0, s.eat || 0, min(1, dt * 5))),
    h = (u.hd = lerp(u.hd || 0, max(s.hide ? 1 : 0, sl * 0.45), min(1, dt * 7))),
    B = p.bodyG,
    br = sin(t * 1.4 + id);
  G.back = 0;
  for (let i = 0; i < 4; i++) {
    const c = CRAWL[i],
      g = c[4],
      leg = p[c[0]],
      x = fr(ph - c[3]),
      st = x < 0.68,
      w = st ? 0 : (x - 0.68) / 0.32,
      sw = (st ? 1 - (2 * x) / 0.68 : -1 + 2 * w * w * (3 - 2 * w)) * on,
      up = sin(Math.PI * w) * on;
    leg.rotation.set(0, -g * (sw * 0.72 + c[5] * on), g * up * 0.4);
    leg.scale.setScalar(max(0.02, 1 - h * 0.92));
    p[c[1]].rotation.set(0, -g * sw * 0.3, -g * up * 0.25);
    p[c[2]].rotation.set(up * 0.5, g * sw * 0.5, 0);
  }
  p.neck.scale.setScalar(max(0.02, 1 - h));
  p.tail.scale.setScalar(max(0.02, 1 - h));
  B.position.y = B.userData.rest.y - h * 0.026 + on * 0.004 * cos(ph * TAU * 2);
  B.rotation.z = on * 0.035 * sin(ph * TAU);
  B.rotation.x = on * 0.02 * cos(ph * TAU * 2);
  slot(t, id, 7);
  const age = G.age,
    peer = G.r < 0.4 && !on ? win(age, 3, 0.8) : 0; // 偶爾伸長脖子張望
  S1(p.neck, et * 0.32 - peer * 0.4 - (s.al || 0) * 0.12, (s.look || 0) * 0.5 + peer * sin(age * 1.6) * 0.4, 0, e);
  S1(p.head, et * 0.35 + peer * 0.28 + br * 0.015, (s.look || 0) * 0.5, 0, e);
  S1(p.tail, 0, sin(t * 1.3 + id) * 0.2, 0, e);
  face(p, sl, et, 0, id, t, 0);
}

// ---------------------------------------------------------------- 蛙
const v = (x, y, z) => new T.Vector3(x, y, z).normalize(),
  I4 = new T.Quaternion(),
  qa = new T.Quaternion(),
  qb = new T.Quaternion(),
  par = new T.Quaternion(),
  t1 = new T.Vector3(),
  t2 = new T.Vector3(),
  JUMP = {
    B: [[v(0.3, -0.05, -1)], [v(0.12, -0.22, -1)], [v(0.1, -0.55, -1)]],
    F: [
      [v(0.45, -0.55, -0.7), v(0.3, -0.7, 0.5)],
      [v(0.05, -0.45, -0.9), v(0, -0.55, 0.85)],
      [v(0, -0.3, -1), v(0, -0.2, 1)]
    ]
  };
/** 蹬出去時腿骨指向目標方向（骨頭靜止時都沒有旋轉，直接由靜止方向轉過去） */
const FROG = [
  ['B', 1, 'legBL', 'midBL', 'footBL'],
  ['B', -1, 'legBR', 'midBR', 'footBR'],
  ['F', 1, 'legFL', 'midFL', 'footFL'],
  ['F', -1, 'legFR', 'midFR', 'footFR']
];
function frogLeg(R, p, q, k, up) {
  const m = q[1];
  par.identity();
  for (let i = 0; i < 3; i++) {
    const b = p[q[2 + i]],
      f = JUMP[q[0]][i];
    t1.copy(R[q[0]][i]);
    t2.copy(up < 0 && f[1] ? f[1] : f[0]);
    t1.x *= m;
    t2.x *= m;
    qa.setFromUnitVectors(t1, t2);
    qb.copy(par).invert().multiply(qa);
    b.quaternion.copy(I4).slerp(qb, k);
    par.multiply(b.quaternion);
  }
}
function frog(o, u, p, s) {
  if (!u.rig) {
    const d = (a, b) => t1.fromArray(p[b].userData.at).sub(t2.fromArray(p[a].userData.at)).normalize().clone();
    u.rig = {
      B: [d('legBL', 'midBL'), d('midBL', 'footBL'), v(0.02, -0.012, 0.075)],
      F: [d('legFL', 'midFL'), d('midFL', 'footFL'), v(0.004, -0.006, 0.03)]
    };
  }
  const t = s.t,
    id = s.id,
    dt = s.dt || 0.016,
    e = min(1, dt * 9),
    up = clamp(s.air || 0, -1, 1),
    q = clamp((s.hop || 0) / (0.13 * u.sc)), // 身體升多高，腿才伸多長，腳尖才不會戳進地裡
    sl = (u.sl = lerp(u.sl || 0, s.sl || 0, min(1, dt * 3))),
    et = (u.et = lerp(u.et || 0, s.eat || 0, min(1, dt * 5))),
    B = p.bodyG,
    gulp = sin(t * 5.2 + id) * (0.5 + 0.5 * sin(t * 0.6 + id)); // 喉囊一鼓一鼓
  G.back = 0;
  for (let i = 0; i < 4; i++) frogLeg(u.rig, p, FROG[i], q * (i < 2 ? 0.35 + 0.65 * clamp(up + 0.6) : 0.8), up);
  B.position.y = B.userData.rest.y - abs(gulp) * 0.0015 - sl * 0.003;
  B.rotation.x = lerp(B.rotation.x, -q * up * 0.45, e);
  S1(p.neck, et * 0.28 + sl * 0.1, (s.look || 0) * 0.2, 0, e);
  S1(p.head, et * 0.18 * (1 + sin(t * 9) * 0.3) + sl * 0.06, (s.look || 0) * 0.18, 0, e);
  p.body.scale.set(1 + gulp * 0.012, 1 + gulp * 0.018 + q * 0.05, 1);
  face(p, sl, 0, 0, id, t, 0);
  p.jaw.rotation.x = max(0, gulp) * 0.05;
}

// ---------------------------------------------------------------- 螢火蟲：翅鞘掀開不動，後翅快速拍
function firefly(o, u, p, s) {
  const t = s.t,
    id = s.id,
    f = sin(t * 60 + id),
    B = p.bodyG;
  for (let i = 0; i < 2; i++) {
    const m = i ? -1 : 1,
      w = p[FOLD[i]],
      h = p[WING[i]];
    w.rotation.order = 'YXZ';
    w.rotation.set(-0.5, m * 0.95, m * 0.5);
    h.rotation.order = 'YXZ';
    h.rotation.set(-0.15, m * (0.1 + f * 0.12), m * (0.18 + f * 0.62));
    h.scale.setScalar(HIDE);
  }
  B.position.y = B.userData.rest.y + sin(t * 2 + id) * 0.01;
  B.rotation.x = -0.3;
  S1(p.head, 0.16 + sin(t * 2.4 + id) * 0.05, (s.look || 0) * 0.4, 0, min(1, (s.dt || 0.016) * 9));
}

// ---------------------------------------------------------------- 鳥
// hz 拍翅次數、amp 幅度、glide 拍幾下滑一段、level 飛行時身體放平的角度、hop 雙腳跳、a 半步幅、eat [頸, 頭, 身體前傾, 蹲低多少公尺]，嘴尖剛好碰到地；fold 飛行時腿的三節各轉多少
const V = {
  lanxin: {hz: 5.2, amp: 0.72, glide: 0.45, level: 0.42, hop: 1, a: 0.3, eat: [1.05, 0.1, 0.5, 0.008], fold: [1.1, 0.7, 0.7]},
  zixiao: {hz: 6.5, amp: 0.75, glide: 0.2, level: 0.42, hop: 1, a: 0.3, eat: [1.15, 0.05, 0.5, 0.008], fold: [1.1, 0.7, 0.7]},
  pheasant: {hz: 9, amp: 0.6, glide: 0.3, level: 0.05, a: 0.5, eat: [1.2, 0, 0.6, 0.02], fold: [1.1, 0.7, 0.7]},
  egret: {hz: 2.7, amp: 0.6, glide: 0.1, level: 0.28, a: 0.45, eat: [1.2, 0.05, 1, 0.05], fold: [1.14, 0.1, 1.1]},
  rooster: {hz: 9, amp: 0.7, glide: 0, level: 0.1, a: 0.45, eat: [1.15, 0, 0.95, 0.055], fold: [0.9, -0.7, 1.1]}
};
V.hen = V.rooster;
const HOP = 2.6; // 跳著走的鳥每秒跳幾下
/** 兩隻腳的步態：和四足一樣，步頻到頂就加大步幅；跳著走的只有落地那一小段腳跟著地面往後 */
function walk2(k, v, L) {
  G.duty = k.hop ? 0.3 : lerp(0.6, 0.32, sm(1.5, 6, v));
  G.S = min(0.95, k.hop ? (v * G.duty) / (2 * L * HOP) : max(k.a * lerp(0.55, 1, clamp(v / 0.8)), (v * G.duty) / (2 * L * top(L))));
}
function bird(o, u, p, s, n) {
  const k = V[n] || V.lanxin,
    t = s.t,
    id = s.id,
    ph = s.ph,
    dt = s.dt || 0.016,
    e = min(1, dt * 9),
    B = p.bodyG,
    F = (u.fl = lerp(u.fl || 0, s.fly ? 1 : 0, min(1, dt * (s.fly ? 9 : 6)))),
    sl = (u.sl = lerp(u.sl || 0, s.sl || 0, min(1, dt * 3))),
    et = (u.et = lerp(u.et || 0, s.eat || 0, min(1, dt * 5))),
    on = sm(0.02, 0.3, s.v / u.sc) * (1 - F),
    al = s.al || 0,
    hop = k.hop ? 1 : 0;
  G.back = 0;
  // 翅：收翅那套縮掉、張開那套放大；拍幾下滑翔一段，上舉時手部微收
  const fo = sm(0.15, 0.75, F),
    cyc = t * k.hz + id,
    gl = k.glide ? sm(0.55, 0.9, sin(t * 1.15 + id * 2)) * min(1, k.glide * 2.2) * (s.v > 1 ? 1 : 0.4) : 0,
    amp = k.amp * (1 - gl * 0.92),
    wv = sin(cyc * TAU),
    lag = sin(cyc * TAU - 0.9);
  for (let i = 0; i < 2; i++) {
    const m = i ? -1 : 1,
      w = p[WING[i]],
      f = p[FOLD[i]],
      h = p[TIP[i]];
    f.scale.setScalar(max(0.02, 1 - fo));
    w.scale.setScalar(1 + (HIDE - 1) * fo);
    w.rotation.order = 'YXZ';
    w.rotation.set(-0.1 * wv * amp, -m * (0.1 + 0.16 * max(0, -cos(cyc * TAU))) * (1 - gl), m * (wv * amp + 0.1 + gl * 0.06));
    h.rotation.set(0, -m * 0.35 * max(0, cos(cyc * TAU)) * (1 - gl), m * lag * amp * 0.55);
  }
  // 身體先定位，腳再反推，低頭、蹲下時腳都還踩在原地
  const legs = u.rig || (u.rig = [leg2(u, 'L'), leg2(u, 'R')]),
    c = p.body.userData.at,
    f0 = fr(ph);
  walk2(k, s.v / u.sc, legs[0].h);
  const du = G.duty,
    S = G.S,
    step = hop ? (f0 > du ? sin(((f0 - du) / (1 - du)) * Math.PI) * 0.045 : 0) : abs(sin(ph * TAU)) * 0.006,
    lean = et * k.eat[2] * (1 - F) + F * k.level,
    w0 = max(F, et * 0.9); // 以身體中心為軸俯仰，才不會繞著腳轉
  B.rotation.x = lerp(B.rotation.x, lean, e);
  const bx = B.rotation.x,
    cb = cos(bx),
    sb = sin(bx),
    by =
      step * on -
      sl * 0.12 * c[1] -
      et * k.eat[3] * (1 - F) +
      F * (sin(cyc * TAU + 2.4) * 0.02 * k.amp * c[1] * (1 - gl)) +
      (c[1] - (c[1] * cb - c[2] * sb)) * w0,
    bz = (c[2] - (c[1] * sb + c[2] * cb)) * w0;
  B.position.y = B.userData.rest.y + by;
  B.position.z = B.userData.rest.z + bz;
  // 腳：走路的鳥一前一後，跳著走的雙腳齊跳；飛行時往後收在尾下，雞撲翅時腿垂著
  for (let i = 0; i < 2; i++) {
    const r = legs[i],
      tuck = n === 'egret' && i ? sl : 0, // 鷺鷥單腳睡
      x0 = fr(ph + (i && !hop ? 0.5 : 0)),
      w = (x0 - du) / (1 - du),
      st = x0 < du,
      x = (st ? 1 - (2 * x0) / du : -1 + 2 * w * w * (3 - 2 * w)) * on,
      up = st ? 0 : sin(Math.PI * w) * on,
      psi = up * 0.8 + tuck * 1.2 + (st && !hop ? sm(-0.3, -1, x) * 0.45 * on : 0);
    J.hy = by + r.h * cb - r.z * sb;
    J.hz = bz + r.h * sb + r.z * cb;
    J.ay = max(r.ay, clear(r, psi)) + (up * (hop ? 0.12 : s.wade ? 0.5 : 0.3) + tuck * 0.42) * r.h + (hop ? step * on : 0);
    J.az = r.az + x * S * r.h;
    J.psi = psi;
    J.beta = bx;
    J.slack = r.h * 0.1;
    J.splay = 0;
    reach(r);
    if (F > 0.01) {
      r.leg.rotation.x = lerp(r.leg.rotation.x, k.fold[0], F);
      r.mid.rotation.x = lerp(r.mid.rotation.x, k.fold[1], F);
      r.foot.rotation.x = lerp(r.foot.rotation.x, k.fold[2], F);
    }
  }
  // 頭：站著時一頓一頓地轉，走路時前後點
  const beat = Math.floor(t * 0.9 + id),
    peek = on < 0.2 && !et && !sl ? sin(beat * 7.3) * 0.5 * (1 - F) : 0,
    cock = on < 0.2 && !et && !sl ? sin(beat * 3.1) * 0.22 * (1 - F) : 0,
    peck = et * (sin(t * 3.1 + id) > -0.2 ? 1 : 0.35),
    bob = hop || n === 'egret' ? 0 : sin(ph * TAU * 2) * 0.1 * on;
  const nx = n === 'egret' ? -F * 0.95 : -F * 0.05;
  S1(p.neck, peck * k.eat[0] - bx * 0.5 + bob + nx + sl * 0.2, (s.look || 0) * 0.45 + sl * 0.95, 0, e * (et ? 1.4 : 1));
  S1(
    p.head,
    peck * k.eat[1] - bob * 1.4 - bx * 0.5 + (n === 'egret' ? F * 0.95 : 0) + sl * 0.35 - al * 0.1,
    (s.look || 0) * 0.75 + sl * 1.25 + peek,
    cock + (s.tilt || 0) * 0.4,
    e * 1.6
  );
  face(p, sl, peck, 0, id, t, 0);
  p.body.scale.set(1 + sin(t * 2.6 + id) * 0.008 + sl * 0.05, 1 + sin(t * 2.6 + id) * 0.01, 1);
  // 尾：藍鵲微微上下，紫嘯鶇不時張成扇形，雞走路時跟著點
  if (n === 'zixiao') {
    const q = max(0, sin(t * 1.9 + id)) ** 14 * (1 - F) * (1 - sl) + F * 0.6;
    p.tail.scale.x = lerp(p.tail.scale.x, 1 + q * 1.4, min(1, e * 1.6));
    p.tail2.scale.x = lerp(p.tail2.scale.x, 1 + q * 0.6, min(1, e * 1.6));
    S1(p.tail, 0.16 * q - bx * 0.3, 0, 0, min(1, e * 1.5));
    S1(p.tail2, 0.16 * q - bx * 0.3, 0, 0, min(1, e * 1.5));
    return;
  }
  p.tail.scale.x = 1 + F * (n === 'lanxin' ? 0.9 : 0.35);
  const sw = sin(t * 1.3 + id) * 0.03 + on * 0.05 * sin(ph * TAU * 2) - bx * 0.35 + F * (0.06 + wv * 0.05 * (1 - gl));
  S1(p.tail, sw, 0, 0, e);
  S1(p.tail2, sw - 0.02 + (n === 'lanxin' ? sin(t * 1.3 + id - 0.6) * 0.03 : 0), 0, 0, e);
}
/** 鳥腳的骨架：趾的長短也用量到的 */
function leg2(u, g) {
  const p = u.parts,
    at = q => p[q + g].userData.at,
    [H, N, A] = [at('legF'), at('midF'), at('footF')],
    a = [N[1] - H[1], N[2] - H[2]],
    b = [A[1] - N[1], A[2] - N[2]],
    ta = atan2(a[1], a[0]);
  return {
    ...sole(SOLE[u.fauna], 0, 4),
    h: H[1],
    z: H[2],
    ay: A[1],
    az: A[2],
    la: hypot(...a),
    lb: hypot(...b),
    ta,
    tb: atan2(b[1], b[0]),
    s: sign(wrap(ta - atan2(A[2] - H[2], A[1] - H[1]))) || 1,
    leg: p['legF' + g],
    mid: p['midF' + g],
    foot: p['footF' + g]
  };
}
/** 每幀呼叫 */
export function pose(o, s) {
  const u = o.userData,
    n = u.fauna,
    k = K[n];
  if (k) quad(o, u, u.parts, k, s, n);
  else if (n === 'hukong') turtle(o, u, u.parts, s);
  else if (n === 'beiwa') frog(o, u, u.parts, s);
  else if (n === 'dengying') firefly(o, u, u.parts, s);
  else bird(o, u, u.parts, s, n);
}

/** 標本照用的示範動作 */
export function demo(o, m, t) {
  const u = o.userData,
    k = K[u.fauna],
    v = k ? {walk: k.trot * 0.6, trot: k.trot * 1.6, run: min(k.run, 9) * 1.25}[m] || 0 : {walk: 0.35, trot: 0.6, run: 0.9, fly: 3}[m] || 0;
  u.dp = (u.dp || 0) + stride(o, v * u.sc) / 30;
  pose(o, {
    v: v * u.sc,
    ph: u.dp,
    t,
    id: 1,
    sl: +(m === 'sleep'),
    eat: +(m === 'eat'),
    sit: +(m === 'sit' || m === 'tilt'),
    lie: +(m === 'lie'),
    tilt: +(m === 'tilt'),
    scratch: +(m === 'scratch'),
    shake: +(m === 'shake'),
    happy: m === 'wag',
    look: m === 'look' ? 0.9 : 0,
    al: +(m === 'alert'),
    wind: m === 'wind',
    charge: m === 'charge',
    fly: m === 'fly',
    hop: m === 'run' || m === 'fall' ? 0.3 : 0,
    air: m === 'fall' ? -0.6 : 0.6,
    hide: m === 'hide',
    idle: false,
    dt: 0.033
  });
}
