// 分批載入：依玩家的位置決定先抓什麼、哪些人物用大貼圖、哪些離遠了可以放掉。main.js 每幀呼叫一次 tick()。
// 遠近是看角色的 position，所以新角色一建好就要擺到該在的地方；留在原點的話順序會排錯
import {T} from './core.js';
import {MAN, busy, conf, has, reorder, retry, stat, told, unit} from './loader.js';
import {env, needEnv} from './env.js';
import {cast, needSkin, pending, pumped, setRenderer, skinData, upload} from './skins.js';
import {scene} from './land.js';
import {props} from './places.js';
import {YARD} from './yard.js';
const v = new T.Vector3(),
  P = new T.Vector3();
let on = false, // 第一批到齊以後才開始抓背景的，不和第一批搶頻寬
  t0 = 0,
  also = null, // 等一下會到的地方（接續旅程的位置、傳送的目的地），和現在的位置一樣重要
  going = 0; // 有幾個 area() 還在等
const idleJobs = [],
  yard = Object.values(YARD).flat();
/** 沒有東西在載的時候，每隔一小段做一件（例如畫圖卷上的肖像） */
export const whenIdle = f => idleJobs.push(f);
// 看起來多大（身高／距離）決定貼圖級數：大約十九公尺內用原圖、四十公尺內用一半，再遠四分之一就夠
const NEAR = 1 / 12,
  MID = 1 / 25,
  KEEP = 0.75; // 縮小的門檻放寬四分之一，站在邊界上不會來回換
/** 一種角色離這幾個地點最近的分身：回傳 [距離, 看起來多大] */
function reach(K, at) {
  let d = 1e9,
    a = 0;
  K.roots = K.roots.filter(r => r.parent || r.userData.lone === undefined || performance.now() - r.userData.lone < 9000);
  for (const r of K.roots) {
    let o = r,
      vis = true;
    while (o.parent) {
      vis &&= o.visible;
      o = o.parent;
    }
    if (o === r) {
      // 剛做好還沒放進場景，或已經換掉的主角
      r.userData.lone ??= performance.now();
      continue;
    }
    // 不在遊戲場景裡的（圖卷肖像、標本照）一律給最好的
    if (o !== scene) return [0, 9];
    r.parent === scene ? v.copy(r.position) : r.getWorldPosition(v);
    for (const p of at) {
      const q = Math.hypot(v.x - p.x, v.z - p.z);
      d = Math.min(d, q);
      // 還沒到的地方，那裡的人是因為離得遠才沒畫，照樣要準備
      if (vis || p === also) a = Math.max(a, ((K.k === 'h' ? 1.7 : K.M.h) * r.scale.y) / Math.max(q, 0.5));
    }
  }
  return [d, a];
}
/** 看起來這麼大，要用哪一級貼圖 */
function level(K, a) {
  const w = K.tex.want,
    l = a > (w === 2 ? NEAR * KEEP : NEAR) ? 2 : a > (w >= 1 ? MID * KEEP : MID) ? 1 : 0;
  return Math.min(K.k === 'f' && conf.texK < 1 ? 1 : conf.tex, l);
}
function cast_(at) {
  for (const K of cast.values()) {
    const [d, a] = reach(K, at),
      pri = 10 + Math.min(80, d / 6),
      l = level(K, K.hold ? 9 : a);
    K.near = d;
    needSkin(K, 0, pri);
    for (const [x, p] of [
      [K.tex, pri + 4],
      [K.ftex, pri + 5]
    ])
      if (x) l !== x.want ? x.set(l, p) : x.rank(p);
  }
}
/** 每種建築模型離這幾個地點多遠 */
function near(at) {
  const D = {},
    see = (n, x, z) => {
      for (const p of at) D[n] = Math.min(D[n] ?? 1e9, Math.hypot(x - p.x, z - p.z));
    };
  for (const o of props) if (o.m.geometry.userData.n) see(o.m.geometry.userData.n, o.x, o.z);
  for (const [n, x, z] of yard) see(n, x, z);
  return D;
}
function models(at) {
  const D = near(at);
  for (const n in env) if (env[n].g && !env[n].g.userData.ok) needEnv(n, 10 + Math.min(80, (D[n] ?? 200) / 6));
}
function plan() {
  const at = also ? [P, also] : [P];
  reorder();
  cast_(at);
  models(at);
}
/** 每幀：送貼圖進顯示卡，三毫秒為限（至少一張）；每 0.3 秒重排一次優先順序。playing 是已經在玩（不是標題畫面） */
export function tick(p, playing) {
  P.copy(p);
  if (playing && !going) also = null; // 已經到了
  const t = performance.now();
  let now = t;
  while (upload() && (now = performance.now()) - t < 3);
  if (!on || now - t0 < 300) return;
  t0 = now;
  plan();
  if (idle() && idleJobs.length) idleJobs.shift()();
}
export const idle = () => on && !busy() && !pending();
export const start = setRenderer;
/** 第一批到齊了，開始抓背景的；p 是標題畫面的位置，next 是接續旅程等一下會到的位置 */
export function begin(p, next) {
  on = true;
  if (told) unit('told', 0).catch(() => {}); // 審閱版的那一包最先抓
  P.copy(p);
  also = next || null;
  plan();
}
/** 某個地點附近該有的東西；都到了回傳 true，逾時或抓不到回傳 false（畫面上會先用簡模頂著） */
export async function area(x, z, {ms = stat.first ? 1e9 : 9000, r = 75, near: n1 = 24} = {}) {
  const p = (also = {x, z}),
    w = [],
    D = near([p]);
  for (const n in D) if (D[n] < r && env[n].g && !env[n].g.userData.ok) w.push(needEnv(n, D[n] / 60));
  for (const K of cast.values()) {
    const [d, a] = reach(K, [p]);
    if (d < n1) w.push(needSkin(K, 0, 1 + d / 60));
    if (d < n1 * 1.6) {
      const l = level(K, a);
      for (const x of [K.tex, K.ftex]) if (x && l && x.lv < l) w.push(x.set(Math.max(l, x.want), 2 + d / 60));
    }
  }
  if (!w.length) return true;
  going++;
  let live = true;
  const ok = await pumped(
    Promise.race([
      Promise.all(w).then(() => true),
      new Promise(k => setTimeout(() => k(false), ms)),
      new Promise(k => {
        const f = () => live && (stat.bad.size && !stat.first && !busy() ? k(false) : setTimeout(f, 200)); // 都試過了還是抓不到
        setTimeout(f, 200);
      })
    ])
  );
  live = false;
  going--;
  if (!ok) also = null;
  return ok;
}
/** 換主角前先把模型與貼圖備好（最多等四秒） */
export async function bring(name) {
  const K = skinData('h', name),
    l = level(K, 9);
  K.hold = true;
  await pumped(Promise.race([Promise.all([needSkin(K, 0, 3), K.tex.set(l, 3), K.ftex.set(l, 3)]), new Promise(r => setTimeout(r, 4000))]));
  setTimeout(() => (K.hold = false), 500);
}
/** 測試與除錯用：等到目前位置該有的全部載完 */
export async function settle(ms = 60000) {
  const e = performance.now() + ms;
  for (let k = 0; k < 3 && performance.now() < e;) {
    plan();
    upload();
    k = idle() ? k + 1 : 0;
    await new Promise(r => setTimeout(r, 20));
  }
  return idle();
}
/** 目前的載入狀況（效能面板與測試用） */
export const info = {
  get idle() {
    return idle();
  },
  get bytes() {
    return stat.bytes;
  },
  get bad() {
    return [...stat.bad];
  },
  get tex() {
    return [...cast.values()].map(K => [K.name, K.tex.lv, K.ftex?.lv, K.g[0].userData.ok, Math.round(K.near)]);
  },
  /** 審閱版的另一包到了沒（公開版沒有這一包，回傳 null） */
  get told() {
    return told ? has('told') : null;
  },
  settle,
  retry,
  conf,
  ext: MAN.ext
};
