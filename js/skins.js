// 人物與動物的資料：三級精細度的幾何先用空殼佔位，到了再填；貼圖依遠近換大小，離遠了就放掉大張的。
// human.js、beast.js 只管造型與動作，要資料就來這裡拿
import * as T from 'three';
import {MAN, bitmap, conf, get, unit} from './loader.js';
import {fill, lend, stub} from './geo.js';
/** 名字 → 資料 {k 種類, name, M, g:[三級幾何], tex, face, roots:[場景裡的分身], near} */
export const cast = new Map();
let rn = null;
export function setRenderer(r) {
  rn = r;
  r.domElement.addEventListener('webglcontextrestored', revive);
}
/** 等著送進顯示卡的貼圖 [Tex, 影像, 級]；分到很多幀送，才不會頓 */
const ups = [];
/** 從一排裡挑最急的（pri 最小，也就是離玩家最近的）拿出來 */
const urgent = a => {
  let k = 0;
  for (let i = 1; i < a.length; i++) if (a[i][0].pri < a[k][0].pri) k = i;
  return a.splice(k, 1)[0];
};
// 解好還沒送的圖最多三張（一張一千見方就是 4 MB），其餘的排隊，近的先解
let free = 3;
const line = [],
  slot = x => (free > 0 ? void free-- : new Promise(r => line.push([x, r]))),
  leave = () => (line.length ? urgent(line)[1]() : free++);
/** 四分之一大小的貼圖（身體和五官）合成一檔，一開始就全部載好 */
const thumbs = pack => unit(pack || 'thumbs', 6).then(d => d.raw);
// ---------------------------------------------------------------- 貼圖：-1 只有平均色、0 四分之一（隨時都在）、1 一半、2 原圖
/** 一個點的影像：任何貼圖都還沒到的時候，至少顏色是對的，不會出現全黑的剪影 */
const dot = ([r, g, b] = [150, 132, 108]) => new ImageData(new Uint8ClampedArray([r, g, b, 255]), 1, 1);
class Tex {
  constructor(key, M, th, scale) {
    Object.assign(this, {key, th, pack: M.pack, scale, lv: -1, want: -1, busy: false, wait: [], on: null});
    const t = (this.t = new T.Texture());
    t.colorSpace = T.SRGBColorSpace;
    t.flipY = false;
    t.anisotropy = 4;
    this.av = M.av;
    this.blank();
  }
  /** 手上什麼都沒有：先貼平均色（五官貼片這時不畫，見 human.js 的 K.ftex.on） */
  blank() {
    this.lv = -1;
    this.t.image = this.th ? dot(this.av) : null;
    this.t.needsUpdate = !!this.th;
    this.on?.(-1);
  }
  /** 換到第 l 級，回傳換好時的 Promise */
  set(l, pri = 20) {
    if (!l && !this.th) l = -1; // 沒有縮圖的，最小一級就是不畫
    this.want = l;
    this.rank(pri);
    if (!this.busy) this.next();
    return this.lv === l ? Promise.resolve() : new Promise(ok => this.wait.push(ok));
  }
  /** 只改先後：下載、解碼、上傳還在排隊的都跟著重排 */
  rank(pri) {
    this.pri = pri;
    if (this.want > 0 && this.want !== this.lv) get(this.src(this.want), pri);
  }
  /** 下一步換到哪一級：手上什麼都沒有的時候，先用最小的頂著 */
  get step() {
    return this.lv < 0 && this.want > 0 && this.th ? 0 : this.want;
  }
  src(l) {
    return `${this.key}/${2 - l}`;
  }
  async next() {
    if (this.lv === this.want) return this.wait.splice(0).forEach(f => f());
    this.busy = true;
    const l = this.step;
    if (l < 0 || (!l && !this.th)) return this.put(null, l);
    const b = l
      ? await get(this.src(l), this.pri)
      : new Blob([(await thumbs(this.pack)).subarray(this.th[0], this.th[0] + this.th[1])], {type: 'image/webp'});
    await slot(this);
    if (l !== this.step) {
      // 排隊的時候玩家走遠（或走近）了，這張不必解
      leave();
      this.busy = false;
      return this.next();
    }
    try {
      ups.push([this, (await bitmap(b, l === 2 ? {k: this.scale} : {}))[0], l]);
    } catch (e) {
      // 解不開（多半是記憶體不夠）就繼續用手上這張
      console.warn('貼圖解不開', this.key, e.message);
      leave();
      this.busy = false;
      this.want = this.lv;
      this.wait.splice(0).forEach(f => f());
    }
  }
  put(i, l) {
    const t = this.t;
    t.dispose(); // 尺寸變了，顯示卡那份要重新配置
    t.image = i;
    if (i) {
      t.needsUpdate = true;
      // 送上去之後記憶體裡這份就不用了（要再換時由壓縮檔重解）
      t.onUpdate = () => i.close?.();
      rn?.initTexture(t);
    }
    this.lv = l;
    this.on?.(l);
    this.busy = false;
    this.next();
  }
}
/** 送一張貼圖進顯示卡，回傳還剩幾張 */
export function upload() {
  if (ups.length) {
    const [x, i, l] = urgent(ups);
    x.put(i, l);
    leave();
  }
  return ups.length;
}
/** 所有角色最小的那張都送進顯示卡：在標題畫面之前做完，之後就算突然出現在眼前也有貼圖、有五官 */
export async function coverReady() {
  const w = [];
  for (const K of cast.values()) if (!K.M.pack) for (const x of [K.tex, K.ftex]) if (x && x.want < 0) w.push(x.set(0, 8));
  await pumped(Promise.all(w), 4);
}
/** 等貼圖的人自己也送：標題畫面以前主迴圈還沒開始，測試時主迴圈可能停著 */
export function pumped(p, ms = 30) {
  const t = setInterval(() => {
    const e = performance.now() + 4;
    while (upload() && performance.now() < e);
  }, ms);
  return p.finally(() => clearInterval(t));
}
/** 手機切到背景太久，顯示卡會重啟。解好的圖送上去就放掉了，所以從壓縮檔重解一次 */
function revive() {
  for (const K of cast.values())
    for (const x of [K.tex, K.ftex])
      if (x && x.lv >= 0) {
        x.blank();
        if (!x.busy) x.next();
      }
}
export const pending = () => {
  let n = ups.length;
  for (const K of cast.values()) for (const x of [K.tex, K.ftex]) if (x && x.lv !== x.want) n++;
  return n;
};
// ---------------------------------------------------------------- 幾何
export function skinData(k, name) {
  let K = cast.get(name);
  if (K) return K;
  const M = MAN[k === 'h' ? 'humans' : 'fauna'].meta[name],
    id = `${k}/${name}/`;
  K = {k, name, M, g: M.lod.map(() => stub('s')), face: null, onface: [], roots: [], near: 1e9};
  K.tex = new Tex(id + 'tex', M, M.th, conf.texK);
  if (M.ftex) K.ftex = new Tex(id + 'ftex', M, M.fth, conf.texK);
  cast.set(name, K);
  return K;
}
const got = {},
  take = k => d => {
    for (const m of d.meshes) {
      if (!m.si) continue; // 同一個檔裡也可能有建築
      const {g} = skinData(k, m.n);
      fill(g[m.l], m);
      for (let i = m.l - 1; i >= 0; i--) lend(g[i], g[m.l]); // 更精細的還沒到就先借用
    }
    for (const n in d.face || {}) {
      const K = skinData(k, n);
      K.face = d.face[n];
      K.onface.forEach(f => f());
    }
  };
/** 抓某一級精細度；pri 越小越先 */
export function needSkin(K, l, pri) {
  const u = K.M.lod[l][0],
    p = unit(u, pri);
  return got[u] || (got[u] = p.then(take(K.k)));
}
/** 進遊戲前要有的：所有人物動物的中低精細度與小貼圖 */
export function lowReady() {
  return Promise.all([
    thumbs(),
    ...['h', 'f'].map(k => {
      const n = Object.keys(MAN[k === 'h' ? 'humans' : 'fauna'].meta)[0];
      return needSkin(skinData(k, n), 1, 6);
    })
  ]);
}
