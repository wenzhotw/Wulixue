// 樹與地被的實例化：分格剔除（距離、視錐、山脊遮蔽）→ 逐株剔除 → 依距離分派到近景、中景、遠景替身
import {H, T, U, V3} from './core.js';
import {scene} from './land.js';
import {MOVE, TURN, boxView, eye, hidden, inView, moveEye, setView} from './occlude.js';
import {CAP, far, farBuf, flushFar, grid, packC} from './impostor.js';
import {FADE} from './leaf.js';
import {castItems} from './shadow.js';
// ---- 一、登記
// 全部的種類共用同一張格網：每格 32 公尺，涵蓋地圖與外圈山坡
const CS = 32,
  GW = 48,
  HALF = (CS * GW) / 2,
  RC = CS * 0.88, // 一格的外接圓再加樹冠探出去的份
  sets = [],
  cells = []; // {id,x,z,y0,y1,yt, runs:[種類,起,訖,...]}
const cid = (x, z) => {
  const i = Math.floor((x + HALF) / CS),
    j = Math.floor((z + HALF) / CS);
  return i < 0 || j < 0 || i >= GW || j >= GW ? -1 : j * GW + i;
};
const cmap = new Map();
let caster = castItems,
  reachK = 1;
/** 吃力時讓樹提早換成簡單的模型；最遠看得到的距離不變 */
export const setReach = k => (reachK = k);
/**
 * 交給別的影子系統（shadow.js 的 castItems）：要在種樹之前呼叫。
 * f(items, [{geos: [[幾何, 材質, true]]}])。接上之後這裡就不自己做投影用的網格
 */
export const castWith = f => (caster = f);
/**
 * items：{x,y,z,r 轉角,s 縮放,sy 直向縮放,c 顏色,tilt 立起來的方向,u 頭上的樹蔭 0～1（只影響替身）}
 * levels：由近到遠 [{to 到幾公尺, from 從幾公尺, geos:[[幾何,材質,要不要投影]], imp 遠景替身編號}]
 * o.fade：相鄰兩級交接時依時間淡接（材質要用 leaf.js 的 foliage）；沒有的話就在交界直接換
 * o.cast：[幾何,材質] 另外指定投影用的簡模；o.castR：投影的半徑
 * o.top、o.rad：只有替身、沒有幾何的種類要自己給高度與半徑；o.slope：tilt 欄位放的是地面坡度
 */
export function iset(items, levels, o = {}) {
  if (typeof o !== 'object') o = {};
  items = items.map(v => [cid(v.x, v.z), v]).filter(v => v[0] >= 0);
  items.sort((a, b) => a[0] - b[0]);
  const n = items.length;
  if (!n) return null;
  // 幾何的高度與半徑：給逐株的球與山脊判斷用
  let gy0 = 1e9,
    gy1 = -1e9,
    gr = 0;
  for (const l of levels)
    for (const [g] of l.geos || []) {
      g.boundingBox || g.computeBoundingBox();
      const b = g.boundingBox;
      gy0 = Math.min(gy0, b.min.y);
      gy1 = Math.max(gy1, b.max.y);
      gr = Math.max(gr, Math.hypot(Math.max(-b.min.x, b.max.x), Math.max(-b.min.z, b.max.z)));
    }
  if (gy1 < gy0) [gy0, gy1, gr] = [0, o.top, o.rad];
  gy0 = Math.max(gy0, -0.5);
  const S = {
      n,
      P: new Float32Array(n * 6), // x y z 半徑 球心高 頂端
      mt: levels.some(l => l.geos) && new Float32Array(n * 16),
      cl: new Float32Array(n * 3),
      hr: gr * 1.15, // 判斷山脊遮蔽時的半徑
      rc: null,
      L: null,
      tall: gy1 > 3.4,
      fade: !!o.fade,
      st: new Uint8Array(n), // 現在用第幾級
      pv: new Uint8Array(n), // 正在淡出的是第幾級
      tf: new Float32Array(n).fill(-9), // 從什麼時候開始交接
      sn: new Uint32Array(n), // 上一次出現在第幾次重算
      sh: null, // 頭上的樹蔭，已經換成 iB.z 裡的位置
      gr: null, // 替身的方位格
      fr: null,
      fp: null,
      ft: null
    },
    m = new T.Matrix4(),
    q = new T.Quaternion(),
    up = V3(0, 1, 0),
    k = sets.length;
  const imp = levels.find(l => l.imp != null);
  if (imp) {
    S.rc = new Float32Array(n * 12);
    S.gr = grid(imp.imp);
    S.sh = new Uint32Array(n);
    S.fr = new Uint8Array(n).fill(255); // 現在用哪一格
    S.fp = new Uint8Array(n); // 正在淡出的格
    S.ft = new Float32Array(n).fill(-9);
  }
  let run = null,
    ci = -2;
  items.forEach(([id, v], i) => {
    const sy = v.sy || v.s;
    if (S.mt) {
      q.setFromAxisAngle(up, v.r);
      if (v.tilt) q.premultiply(new T.Quaternion().setFromUnitVectors(up, v.tilt));
      m.compose(V3(v.x, v.y, v.z), q, V3(v.s, sy, v.s));
      S.mt.set(m.elements, i * 16);
    }
    const c = v.c || [1, 1, 1],
      // 沿著坡面斜放的樹叢，坡上那一端比中心高
      up_ = o.slope ? gr * v.s * Math.hypot(v.tilt.x, v.tilt.z) : 0,
      yt = v.y + gy1 * sy + up_,
      hm = ((gy0 + gy1) / 2) * sy,
      rad = Math.hypot(gr * v.s, ((gy1 - gy0) / 2) * sy + up_);
    S.cl.set(c, i * 3);
    S.P.set([v.x, v.y, v.z, rad, v.y + hm, yt], i * 6);
    if (S.rc) S.rc.set([v.x, v.y, v.z, v.s, v.r, sy, imp.imp, v.tilt ? v.tilt.x : 0, packC(c), v.tilt ? v.tilt.z : 0, 0, 0], i * 12);
    if (S.sh && v.u) S.sh[i] = Math.round(v.u * 31) * 262144;
    if (id !== ci) {
      ci = id;
      let e = cmap.get(id);
      if (!e) {
        e = {x: ((id % GW) + 0.5) * CS - HALF, z: (Math.floor(id / GW) + 0.5) * CS - HALF, y0: 1e9, y1: -1e9, yl: -1e9, runs: [], v: 0, n: 0};
        cmap.set(id, e);
        cells.push(e);
      }
      run = e;
      e.runs.push(k, i, i);
    }
    run.runs[run.runs.length - 1] = i + 1;
    run.y0 = Math.min(run.y0, v.y - 0.5 - up_);
    run.y1 = Math.max(run.y1, yt);
    if (!S.tall) run.yl = Math.max(run.yl, yt);
  });
  const mk = (g, mat, sh, cap, fd) => {
    if (fd) {
      // 淡接的時刻是每株一個數，幾何要各自一份（頂點資料仍共用）
      const h = new T.BufferGeometry();
      for (const a in g.attributes) h.setAttribute(a, g.attributes[a]);
      h.setIndex(g.index);
      h.boundingBox = g.boundingBox;
      h.boundingSphere = g.boundingSphere;
      h.setAttribute('iFade', new T.InstancedBufferAttribute(new Float32Array(cap), 1).setUsage(T.DynamicDrawUsage));
      g = h;
    }
    const im = new T.InstancedMesh(g, mat, cap);
    im.instanceColor = new T.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3);
    im.instanceMatrix.setUsage(T.DynamicDrawUsage);
    im.instanceColor.setUsage(T.DynamicDrawUsage);
    im.frustumCulled = false;
    im.castShadow = !!sh && !caster;
    im.receiveShadow = true;
    im.count = 0;
    scene.add(im);
    return im;
  };
  S.L = levels.map(l => {
    const cap = Math.min(n, l.cap || 4000);
    return {lo: l.from || 0, hi: l.to, imp: l.imp, k: l.imp != null ? null : l.geos.map(([g, mat, sh]) => mk(g, mat, sh, cap, S.fade)), c: 0, cap};
  });
  S.lo = S.L[0].lo - (S.L[0].lo ? MOVE : 0);
  S.hi = S.L[S.L.length - 1].hi + MOVE;
  // 投影：樹與灌木用簡模，岩石用本來的幾何
  if (o.cast || levels[0].geos)
    caster?.(
      items.map(v => v[1]),
      o.cast ? [{geos: [[o.cast[0], o.cast[1], true]]}] : levels.slice(0, 1)
    );
  if (o.cast && !caster) {
    S.cast = mk(o.cast[0], o.cast[1], true, Math.min(n, 400), S.fade);
    S.cast.name = 'cast';
    S.cast.receiveShadow = false;
    // 只進影子那一道：讓主畫面的視錐檢查一定排除它（放在鏡頭正後方），影子鏡頭的範圍卻包得到
    S.cast.frustumCulled = true;
    S.cast.boundingSphere = behind;
    S.castR = o.castR;
    CR = Math.max(CR, S.castR);
    cs.push(S);
  }
  sets.push(S);
  RMAX = Math.max(RMAX, S.hi + CS);
  return S;
}
let RMAX = 0, // 最遠看得到哪裡
  CR = 0; // 最遠從哪裡投影
const cs = [], // 要投影的種類
  behind = new T.Sphere(V3(), 0.01);

// ---- 二、重算
const NB = 72, // 由近到遠的距離桶，每桶 16 公尺
  head = new Int16Array(NB),
  next = [];
let imN = 0,
  now = 0,
  turn = 1, // 第幾次重算
  pend = 0; // 有交接正在進行，走完要再算一次把舊的拿掉
function push(S, l, i, f) {
  const L = S.L[l];
  if (L.imp != null) {
    if (imN >= CAP) return;
    const s = S.rc,
      o = imN * 12;
    for (let a = o, b = i * 12, e = b + 10; b < e;) farBuf[a++] = s[b++];
    frame(S, i, s);
    farBuf[o + 6] = L.imp + S.fr[i] * 64 + S.fp[i] * 4096 + S.sh[i];
    farBuf[o + 10] = f;
    farBuf[o + 11] = S.ft[i];
    imN++;
    return;
  }
  const n = L.c;
  if (n >= L.cap) return;
  L.c = n + 1;
  for (const im of L.k) {
    copy(S, i, im, n);
    if (S.fade) im.geometry.attributes.iFade.array[n] = f;
  }
}
// 反正切的近似（誤差 0.005 弧度），一次要算幾千株
function at2(y, x) {
  const a = Math.abs(x),
    b = Math.abs(y),
    m = (a < b ? a : b) / ((a > b ? a : b) + 1e-9),
    s = m * m;
  let r = ((-0.0464964749 * s + 0.15931422) * s - 0.327622764) * s * m + m;
  if (b > a) r = 1.57079637 - r;
  if (x < 0) r = 3.14159274 - r;
  return y < 0 ? -r : r;
}
// 這一株現在該看哪一張方位圖：轉過頭六成二格才換，換的時候依時間淡接
function frame(S, i, s) {
  const b = i * 12,
    G = S.gr,
    n = G[0],
    x = eye.x - s[b],
    z = eye.z - s[b + 2],
    a = (((at2(x, z) - s[b + 4]) * n) / 6.2831853 + n * 4) % n,
    o = S.fr[i],
    fresh = S.sn[i] !== turn || S.tf[i] === now, // 剛出現，或剛從中景換過來：直接用對的那一格
    t = (eye.y - s[b + 1] - G.yc * s[b + 5]) / Math.sqrt(x * x + z * z + 1);
  let q = Math.round(a) % n,
    j = 0;
  while (j < G.length - 1 && t > G[j + 1] + (o >> 4 > j ? -0.05 : 0.05)) j++;
  if (!fresh && o !== 255) {
    let d = Math.abs(a - (o & 15));
    if (d > n / 2) d = n - d;
    if (d < 0.62) q = o & 15;
  }
  q += j * 16;
  if (fresh || o === 255) {
    S.fr[i] = S.fp[i] = q;
    S.ft[i] = -9; // 上次離開畫面時沒走完的淡接也一起作廢
  } else if (q !== o && now - S.ft[i] > FADE) {
    S.fp[i] = o;
    S.fr[i] = q;
    S.ft[i] = now;
  }
}
function copy(S, i, im, n) {
  const A = im.instanceMatrix.array,
    B = im.instanceColor.array,
    m = S.mt,
    c = S.cl;
  for (let a = n * 16, b = i * 16, e = b + 16; b < e;) A[a++] = m[b++];
  B[n * 3] = c[i * 3];
  B[n * 3 + 1] = c[i * 3 + 1];
  B[n * 3 + 2] = c[i * 3 + 2];
}
const range = (a, n) => {
  a.clearUpdateRanges();
  a.addUpdateRange(0, n);
  a.needsUpdate = true;
};
function send(im, n, f) {
  im.count = n;
  im.visible = n > 0;
  if (!n) return;
  range(im.instanceMatrix, n * 16);
  range(im.instanceColor, n * 3);
  if (f) range(im.geometry.attributes.iFade, n);
}
/** 測試用：所有種類 */
export const setList = sets;
/** 上一次重算看了幾格、畫了幾株、花多久；cull 可以個別關掉剔除，測試時用來比對畫面 */
export const stat = {cells: 0, seen: 0, hid: 0, ms: 0};
export const cull = {view: true, ridge: true};
/** 忘掉所有交接中的狀態，下一幀從頭算 */
export function resetSets() {
  turn += 3;
  lastP.x = 1e9;
  job.on = false;
}
// 一次重算分成三段：挑格子、填清單、送出，攤在幾幀裡做。
// 填的過程只動 JS 這邊的陣列，顯示卡手上仍是上一次的清單，全部填完才一起換上
const job = {on: false, c: 0, b: 0, cur: -1, p: V3(), q: new T.Quaternion(), f: 0, a: 0, need: 0};
function begin(cam) {
  job.on = true;
  job.c = job.b = 0;
  job.cur = -1;
  job.p.copy(cam.position);
  job.q.copy(cam.quaternion);
  job.f = cam.fov;
  job.a = cam.aspect;
  job.need = 0;
  setView(cam);
  moveEye(eye.x, eye.y, eye.z);
  head.fill(-1);
  stat.cells = stat.hid = 0;
  for (const S of sets) for (const L of S.L) L.c = 0;
  imN = 0;
  turn++;
  now = U.uTime.value + 1;
}
// 第一段：哪些格子看得到，依距離分桶。做完回傳 true
function scan(lim) {
  const H2 = CS / 2 + 6,
    z = Math.min(cells.length, job.c + lim);
  for (let c = job.c; c < z; c++) {
    const e = cells[c],
      dx = e.x - eye.x,
      dz = e.z - eye.z,
      d = Math.sqrt(dx * dx + dz * dz);
    if (d > RMAX) continue;
    const hy = (e.y1 - e.y0) / 2 + 1,
      v = cull.view ? boxView(e.x, e.y0 + hy - 1, e.z, H2, hy, H2) : 2;
    if (!v) continue;
    // 整格都在山後面：樹與矮的植物分開看，山稜上常常只露出樹梢
    e.n = 0;
    if (d > 44 && cull.ridge) {
      if (hidden(e.x, e.z, RC, e.y1)) {
        stat.hid++;
        continue;
      }
      if (hidden(e.x, e.z, RC, Math.max(e.yl, e.y0 + 1))) e.n = 1;
    }
    e.v = v;
    e.d = d - RC;
    const b = Math.min(NB - 1, (d / 16) | 0);
    next[c] = head[b];
    head[b] = c;
    stat.cells++;
  }
  job.c = z;
  if (z < cells.length) return false;
  job.cur = head[0];
  return true;
}
// 第二段：由近到遠一格一格填。前面的樹先寫深度，後面被擋住的像素就不必算
function fill(lim) {
  while (job.b < NB) {
    while (job.cur >= 0) {
      if (lim <= 0) return false;
      const e = cells[job.cur];
      lim -= one(e) + 12;
      job.cur = next[job.cur];
    }
    if (++job.b < NB) job.cur = head[job.b];
  }
  return true;
}
function one(e) {
  const ex = eye.x,
    ey = eye.y,
    ez = eye.z,
    R = e.runs,
    part = e.v === 1;
  let seen = 0;
  for (let r = 0; r < R.length; r += 3) {
    const S = sets[R[r]];
    if ((e.n && !S.tall) || e.d > S.hi) continue; // 整格都超出這一種看得到的距離，連看都不用看
    const P = S.P,
      hi = S.hi,
      lo = S.lo,
      h2 = hi * hi,
      nl = S.L.length;
    seen += R[r + 2] - R[r + 1];
    for (let i = R[r + 1], z = R[r + 2]; i < z; i++) {
      const o = i * 6,
        dx = P[o] - ex,
        dy = P[o + 1] - ey,
        dz = P[o + 2] - ez,
        d2 = dx * dx + dy * dy + dz * dz;
      if (d2 >= h2) continue;
      const d = Math.sqrt(d2);
      if (d < lo || (part && !inView(P[o], P[o + 4], P[o + 2], P[o + 3]))) continue;
      // 這一格跨在稜線上：樹梢還在前方山脊之下的不必畫
      if (e.n && hidden(P[o], P[o + 2], S.hr, P[o + 5])) continue;
      // 該用哪一級：往返各留一公尺半的遲滯，站在交界上不會來回跳
      const st = S.st[i],
        was = S.sn[i] === turn - 1;
      let l = 0;
      while (l < nl - 1 && d >= S.L[l].hi * reachK + (was ? (st <= l ? 1.5 : -1.5) : 0)) l++;
      if (was) S.sn[i] = turn;
      if (!S.fade) push(S, l, i, 0);
      else {
        let t = S.tf[i];
        if (!was) {
          S.st[i] = l;
          S.tf[i] = t = -9;
        } else if (l !== st && now - t > FADE) {
          S.pv[i] = st;
          S.st[i] = l;
          S.tf[i] = t = now;
        }
        if (now - t < FADE) {
          job.need = Math.max(job.need, t + FADE);
          push(S, S.st[i], i, t);
          push(S, S.pv[i], i, -t);
        } else push(S, S.st[i], i, 0);
      }
      S.sn[i] = turn;
    }
  }
  return seen;
}
// 第三段：一起換上
function publish() {
  job.on = false;
  stat.seen = far.n = imN;
  flushFar();
  for (const S of sets) for (const L of S.L) if (L.k) for (const im of L.k) send(im, L.c, S.fade);
  casters();
  lastP.copy(job.p);
  lastQ.copy(job.q);
  lastF = job.f;
  lastA = job.a;
  pend = job.need;
  age = 0;
}
// 投影的樹：以主角為中心，影子（往太陽反方向拉長）碰得到畫面的才算，不管樹本身在不在畫面裡
function casters() {
  if (!cs.length) return;
  const p = U.uPlayer.value,
    s = U.uSun.value,
    k = Math.min(3.2, 1 / Math.max(0.2, s.y));
  for (const S of cs) S.cc = 0;
  for (const e of cells) {
    const X = Math.abs(e.x - p.x) - CS / 2,
      Z = Math.abs(e.z - p.z) - CS / 2;
    if (X > CR || Z > CR) continue;
    for (let r = 0; r < e.runs.length; r += 3) {
      const S = sets[e.runs[r]];
      if (!S.cast || X > S.castR || Z > S.castR) continue;
      const P = S.P,
        R2 = S.castR * S.castR;
      for (let i = e.runs[r + 1]; i < e.runs[r + 2]; i++) {
        const o = i * 6,
          x = P[o] - p.x,
          z = P[o + 2] - p.z;
        if (x * x + z * z > R2 || S.cc >= S.cast.instanceMatrix.count) continue;
        const h = (P[o + 5] - P[o + 1]) * k * 0.6,
          rr = P[o + 3];
        if (inView(P[o], P[o + 4], P[o + 2], rr) || inView(P[o] - s.x * h, P[o + 1], P[o + 2] - s.z * h, rr + h * 0.5)) copy(S, i, S.cast, S.cc++);
      }
    }
  }
  for (const S of cs) send(S.cast, S.cc);
}
const lastP = V3(1e9, 0, 0),
  lastQ = new T.Quaternion(),
  fw = V3();
let lastF = 0,
  lastA = 0,
  age = 0;
// 離某個姿態多遠了：1 表示剔除時留的餘裕剛好用完
const off = (cam, p, q) => Math.max(cam.position.distanceTo(p) / MOVE, (2 * Math.acos(Math.min(1, Math.abs(cam.quaternion.dot(q))))) / TURN);
const SCAN = 900, // 一幀最多看幾格
  FILL = 2600; // 一幀最多看幾株
/**
 * 每幀呼叫一次，放在鏡頭更新之後、繪製之前。
 * 鏡頭動到餘裕的四成就開始重算，攤在接下來幾幀；轉太快、來不及的時候當場算完，畫面上不會缺東西。
 * 站著不動就完全沒有成本。回傳這一幀有沒有換上新的清單。
 */
export function tickSets(cam) {
  cam.updateMatrixWorld();
  behind.center.copy(cam.position).addScaledVector(cam.getWorldDirection(fw), -9);
  const d = off(cam, lastP, lastQ),
    lens = Math.abs(cam.fov - lastF) > 1.2 || cam.aspect !== lastA,
    must = d >= 1 || lens;
  if (!job.on && !must && d < 0.4 && ++age < 150 && !(pend && U.uTime.value + 1 > pend)) return false;
  const t = performance.now();
  if (!job.on || (must && (off(cam, job.p, job.q) >= 1 || Math.abs(cam.fov - job.f) > 1.2 || cam.aspect !== job.a))) begin(cam);
  let ok = true;
  if (job.c < cells.length) ok = scan(must ? 1e9 : SCAN) && must;
  if (ok) ok = fill(must ? 1e9 : FILL);
  if (ok) publish();
  stat.ms = performance.now() - t;
  return ok;
}
// 傳送用的舊入口：只給位置與方向，不管上次算到哪都重算
const vc = new T.PerspectiveCamera(56, 1.6, 0.1, 100);
export function updateSets(p, dir, cam) {
  if (cam) return tickSets(cam);
  vc.position.set(p.x, p.y ?? H(p.x, p.z) + 2, p.z);
  vc.lookAt(p.x + dir.x, vc.position.y, p.z + dir.z);
  vc.aspect = lastA || 1.6;
  resetSets();
  tickSets(vc);
  lastP.x = 1e9;
}
/** 舊工具：留前 n 片葉子、放大 k 倍 */
export function fewer(g, n, k) {
  const p = g.attributes.position.array.slice(),
    src = g.index.array,
    I = src.slice(0, n * 6);
  const u = new T.BufferGeometry();
  for (let q = 0; q < n; q++) {
    const v = [...new Set(I.slice(q * 6, q * 6 + 6))],
      c = [0, 0, 0];
    v.forEach(i => {
      for (let a = 0; a < 3; a++) c[a] += p[i * 3 + a] / v.length;
    });
    v.forEach(i => {
      for (let a = 0; a < 3; a++) p[i * 3 + a] = c[a] + (p[i * 3 + a] - c[a]) * k;
    });
  }
  u.setAttribute('position', new T.BufferAttribute(p, 3));
  for (const a of ['normal', 'color', 'uv']) u.setAttribute(a, g.attributes[a]);
  u.setIndex(new T.BufferAttribute(I, 1));
  return u;
}
