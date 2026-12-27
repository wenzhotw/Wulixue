// 抓檔排程：一個 worker 負責下載與解碼，這裡管優先順序、進度、重試。主執行緒只收到可以直接給顯示卡的陣列
// 共用模組一律不用 top-level await 等下載：Safari 26 以前，這種模組同時被好幾個模組匯入時，後面的不會等，會讀到還沒初始化的變數。
// 要等的東西由 boot.js 先等好，再載入 main.js（這支只有 boot.js 一個人在等，所以例外）
import MAN from '../assets/pack/manifest.js';
import {guess} from './device.js';
import {store, tabStore} from './keep.js';
import {SHOW} from './gate.js';
export {MAN};
const BASE = new URL('../assets/pack/', import.meta.url),
  SELF = new URL('./worker-decode.js', import.meta.url),
  CONC = 5; // 同時下載數：太多會讓最急的檔分不到頻寬
// ---------------------------------------------------------------- worker 溝通
let wk = null,
  local = null,
  seq = 0;
const calls = new Map();
/** 開不了 Worker（太舊的瀏覽器或被擋）就在主執行緒跑同一份程式 */
async function fallback() {
  if (local) return;
  wk?.terminate();
  wk = null;
  local = import('./worker-decode.js');
  const {job} = await local;
  for (const [id, c] of [...calls]) runLocal(job, id, c);
}
function runLocal(job, id, c) {
  if (c.on) return; // ask() 和 fallback() 都會交過來，只做一次
  c.on = true;
  job(c.m, c.prog).then(
    ({r}) => {
      calls.delete(id);
      c.ok(r);
    },
    e => {
      calls.delete(id);
      c.no(e);
    }
  );
}
try {
  wk = new Worker(SELF, {type: 'module'});
  const t = setTimeout(fallback, 15000); // 這麼久還沒報到，就當作開不起來（網路慢的時候，光是抓這支程式就要好幾秒）
  wk.onerror = () => {
    clearTimeout(t);
    fallback();
  };
  wk.onmessage = ({data: d}) => {
    if (d.up) return clearTimeout(t);
    const c = calls.get(d.id);
    if (!c) return;
    if ('n' in d) return c.prog(d.n);
    calls.delete(d.id);
    d.err ? c.no(Error(d.err)) : c.ok(d.r);
  };
} catch (e) {
  fallback();
}
/** 交一件工作給 worker */
export const ask = (m, prog = () => {}) =>
  new Promise((ok, no) => {
    const id = (m.id = ++seq),
      c = {m, prog, ok, no};
    calls.set(id, c);
    if (local) local.then(w => runLocal(w.job, id, c));
    else wk.postMessage(m);
  });
// ---------------------------------------------------------------- 佇列
const res = new Map(),
  boots = new Set();
let run = 0,
  turn = 0;
export const stat = {
  got: 0, // 第一批已收位元組
  need: 0, // 第一批總位元組
  bytes: 0, // 全部已收
  bad: new Set(), // 抓不到的
  gone: false, // 第一批裡有伺服器上找不到的檔：多半是網站剛更新，手上的清單是舊的
  first: true, // 還在收第一批：這段期間要的資源都算進進度條，少一個都不能進遊戲
  booting: true, // 還沒進標題畫面
  build: 0, // 建場景的進度 0..1
  text: '',
  onchange: null,
  /** 第一批裡抓不到的有幾個 */
  get stuck() {
    let n = 0;
    for (const r of boots) if (r.st === 4) n++;
    return n;
  }
};
const url = f => new URL(f, BASE).href;
/** 資源表：u:名稱 是資料檔，其餘是貼圖檔 [檔名, 位元組] */
function entry(key) {
  let r = res.get(key);
  if (!r) {
    const u = key[1] === ':' && key[0] === 'u',
      e = u ? MAN.units[key.slice(2)] : MAN.tex[key.slice(0, key.lastIndexOf('/'))]?.[+key.slice(key.lastIndexOf('/') + 1)] || peekTex(key);
    if (!e) throw Error('清單裡沒有 ' + key);
    r = {key, unit: u, file: e[0], size: e[1], raw: e[2], st: 0, pri: 99, got: 0, tries: 0};
    r.p = new Promise(ok => (r.ok = ok));
    res.set(key, r);
  }
  return r;
}
// 人物、動物的貼圖：h/名字/tex/級、f/名字/tex/級
const peekTex = key => {
  const [k, n, t, l] = key.split('/');
  return MAN[k === 'h' ? 'humans' : 'fauna']?.meta[n]?.[t]?.[+l];
};
function pump() {
  while (run < CONC) {
    let b = null;
    for (const r of res.values()) if (r.st === 1 && (!b || r.pri < b.pri)) b = r;
    if (!b) return;
    b.st = 2;
    run++;
    const r = b,
      set = n => {
        stat.bytes += n - r.got;
        if (r.boot) stat.got += n - r.got;
        r.got = n;
        stat.onchange?.();
      };
    ask({op: r.unit ? 'unit' : 'file', url: url(r.file), size: r.size, raw: r.raw, js: MAN.ext === 'js' && r.unit}, set)
      .then(
        d => {
          r.st = 3;
          set(r.size);
          stat.bad.delete(r.key);
          r.ok(d);
        },
        e => {
          // 重試過仍失敗：第一批的停下來等玩家按「再試一次」，背景的過一陣子自己再試
          console.warn('載入失敗', e.message);
          r.st = 4;
          set(0);
          stat.bad.add(r.key);
          if (r.boot && /HTTP 4(04|10)$/.test(e.message)) stat.gone = true;
          if (!r.boot) setTimeout(() => again(r), Math.min(60000, 8000 * 2 ** r.tries++));
          stat.onchange?.();
        }
      )
      .finally(() => {
        run--;
        pump();
      });
  }
}
const again = r => {
  if (r.st === 4) {
    r.st = 1;
    pump();
  }
};
/** 背景的優先順序重新算：這之後第一次要的照新的排，不受上一輪影響（玩家已經走到別處了） */
export const reorder = () => turn++;
/** 要一個資源；pri 小的先抓，10 以下是有人在等的，只會提前不會延後。重複呼叫會共用同一次下載 */
export function get(key, pri = 50) {
  const r = entry(key);
  if (stat.first && !r.boot && r.st !== 3) {
    r.boot = true;
    boots.add(r);
    stat.need += r.size;
    stat.got += r.got;
  }
  if (r.st < 2) {
    r.pri = !r.st || (r.turn !== turn && r.pri >= 10) ? pri : Math.min(r.pri, pri);
    r.turn = turn;
    if (!r.st) {
      r.st = 1;
      queueMicrotask(pump);
    }
  }
  return r.p;
}
export const unit = (n, pri) => get('u:' + n, pri);
/** 某個資料檔到了沒 */
export const has = n => res.get('u:' + n)?.st === 3;
/** 等第一批全部到齊；之後再要的都算背景 */
export const bootDone = () => Promise.all([...boots].map(r => r.p)).then(() => (stat.first = false));
/** 全部重試（玩家按了按鈕，或網路恢復） */
export const retry = () => {
  stat.bad.clear();
  [...res.values()].forEach(again);
};
addEventListener('online', retry);
export const busy = () => {
  let n = 0;
  for (const r of res.values()) if (r.st === 1 || r.st === 2) n++;
  return n + calls.size;
};
// ---------------------------------------------------------------- 貼圖解碼
// Safari 17、Firefox 98 以前的 createImageBitmap 會忽略選項（上下顛倒、透明邊變黑），改走 <img>
const ua = navigator.userAgent,
  oldBmp =
    typeof createImageBitmap === 'undefined' ||
    (/AppleWebKit/.test(ua) &&
      !/Chrome|Chromium|Edg\//.test(ua) &&
      !(+(/(?:Version|OS) (\d+)|Version\/(\d+)/.exec(ua)?.slice(1).find(Boolean) || 0) >= 17)) ||
    +(/Firefox\/(\d+)/.exec(ua)?.[1] || 999) < 98;
/** Blob → 可以直接交給 three 的影像。o：{w 縮到的寬 或 k 倍率, flip 上下翻, tiles 切成 n×n 張}；退回 <img> 時不翻面，由 flipY 處理 */
export async function bitmap(blob, o = {}) {
  if (!oldBmp)
    try {
      return await ask({op: 'bmp', blob, o});
    } catch (e) {}
  const u = URL.createObjectURL(blob),
    i = new Image();
  i.src = u;
  await i.decode();
  URL.revokeObjectURL(u);
  if (o.k < 1) o.w = Math.round(i.width * o.k);
  if (!o.w && !o.tiles) return [i];
  const n = o.tiles || 1,
    k = i.width / n,
    kh = i.height / n,
    w = o.w || k,
    h = Math.round((w * kh) / k),
    a = [];
  for (let l = 0; l < n * n; l++) {
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    const g = c.getContext('2d');
    g.imageSmoothingQuality = 'high';
    g.drawImage(i, (l % n) * k, ((l / n) | 0) * kh, k, kh, 0, 0, w, h);
    a.push(c);
  }
  return a;
}
/** 地形資料：boot.js 等 landed 完成才載入 main.js，其他模組直接取用 */
export const land = {};
export const landed = unit('terrain', 0).then(d => Object.assign(land, d));
// ---------------------------------------------------------------- 第一批：程式還沒載完就先開始抓
// 先抓和畫質無關的，再決定畫質（第一次玩要實測一下顯示卡），才知道其餘的要抓哪一種大小
get('mask/0', 1);
get('u:env', 2);
get('leaves/0', 3);
for (const n of ['h-low', 'f-low', 'thumbs']) get('u:' + n, 6);
/** 設定與存檔在 main.js 才正式讀，這裡先看一眼 */
const peek = k => store.get('wulixue-v2' + k) || {},
  WEEK = 7 * 864e5;
export const CFGV = 2;
export const conf = (() => {
  const c = peek('-cfg'),
    // 有滑鼠的觸控筆電不算手機
    touch = matchMedia('(pointer:coarse)').matches || (navigator.maxTouchPoints > 0 && !matchMedia('(any-pointer:fine)').matches),
    lend = tabStore.get('wulixue-v2-bench-q'); // 測速時借用的畫質，見 main.js
  // 自動挑的畫質記一個星期再重新量；玩家自己選的一直照他的
  // v 是設定檔的版本：畫面引擎改寫以前選的畫質不算數，重新量一次
  let fresh = !c.q || c.v !== CFGV || (!!c.qa && !(Date.now() - c.qd < WEEK)),
    own = fresh ? guess(touch).q : c.q;
  // 「正在玩」的記號還在：上次玩到一半被系統關掉，多半是記憶體不夠，先降一檔（見 main.js 的 alive）
  const down = {high: 'mid', mid: 'low'}[own],
    fell = !lend && !!down && peek('-live').q === own;
  if (fell) {
    own = down;
    fresh = true;
  }
  const q = lend || own;
  return {
    q,
    own,
    fresh,
    fell,
    touch,
    hero: c.h || 'hero',
    pos: peek('').pos || null,
    // 人物貼圖上限：2 原圖、1 一半。手機與低畫質用一半的檔，下載與記憶體都省；桌機標準畫質用原圖縮到四分之三
    // 地表顏色圖也一樣：手機的標準畫質用一半的（顯示卡記憶體少 16 MB）
    color: q === 'high' || (q === 'mid' && !touch) ? 0 : 1,
    tex: q === 'high' || (q === 'mid' && !touch) ? 2 : 1,
    texK: q === 'mid' && !touch ? 0.75 : 1
  };
})();
{
  const t = conf.tex === 2 ? 0 : 1,
    H = MAN.humans.meta[conf.hero] ? conf.hero : 'hero',
    near = conf.pos ? [] : MAN.first; // 接續旅程的人不一定在渡口，他附近的東西由 stream.js 補
  get('color/' + conf.color, 1);
  for (const [i, n] of [H, ...near].entries()) {
    get('u:h-' + n, 4 + i);
    get(`h/${n}/tex/${t}`, 4 + i);
    get(`h/${n}/ftex/${t}`, 4 + i);
  }
  get(conf.q === 'low' || (conf.touch && conf.q !== 'high') ? 'arch/1' : 'arch/0', 7);
}
// ---------------------------------------------------------------- 審閱版才有的另一包
// 還沒審過的模型放在自己的目錄，開關（gate.js）打開才去抓；沒有這個目錄就當作沒有這些模型，照常進遊戲
export const told =
  Object.values(SHOW).some(Boolean) &&
  (await import('../assets/told/manifest.js').then(
    m => m.default,
    () => null
  ));
if (told) {
  const at = f => ['../told/' + f[0], ...f.slice(1)]; // 檔案在 pack 旁邊
  for (const n in told.units) MAN.units[n] = at(told.units[n]);
  Object.assign(MAN.env, told.env);
  for (const k of ['humans', 'fauna'])
    for (const n in told[k].meta) {
      const M = (MAN[k].meta[n] = told[k].meta[n]);
      M.pack = 'told';
      for (const t of ['tex', 'ftex']) if (M[t]) M[t] = M[t].map(at);
    }
}
