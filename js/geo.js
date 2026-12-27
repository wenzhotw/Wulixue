// 解碼好的陣列 → BufferGeometry。位置直接用 int16 給顯示卡，第四個分量是縮放（單位 2^-24 公尺），頂點著色器乘回公尺；
// 所以著色器裡的 transformed、CPU 端的 getX() 都還是公尺（直接讀 .array，或在著色器裡直接用 position，才會看到整數）
//
// 改程式要注意兩件事：
// 一、自己寫的 ShaderMaterial 拿來畫模型（env、人物、動物的幾何）時，頂點著色器用 #include <begin_vertex> 就沒事；
//     沒有用的話，開頭加上這裡的 QPOS，並用 POSITION 代替 position（例子見 ink.js 的 washMat）。
// 二、模型是分批載入的。建場景的時候只有植物、船、名字結尾是 _L 的簡模、bundle.py 的 FIRST 那幾件有真的頂點，其他先是空殼，
//     晚一點才填進同一個幾何物件。直接把 env[名字].g 交給網格就會自己換上；要在建場景時讀頂點的程式，用 arrived(幾何, 函式) 包起來。
//     包圍盒、頂點數（userData.v）、索引數（userData.i）一開始就有，不用等。
import * as T from 'three';
const K = 1 / 16777216;
class QPos extends T.InterleavedBufferAttribute {
  constructor(b) {
    super(b, 3, 0, false);
    // 縮放其實只有第四個分量，但從第 0 個位元組開始讀四個：蘋果的 Metal 要求起點是 4 的倍數，否則瀏覽器得替每個模型另外轉一份
    this.scale = new T.InterleavedBufferAttribute(b, 4, 0, false);
  }
  getX(i) {
    const a = this.data.array;
    return a[i * 4] * a[i * 4 + 3] * K;
  }
  getY(i) {
    const a = this.data.array;
    return a[i * 4 + 1] * a[i * 4 + 3] * K;
  }
  getZ(i) {
    const a = this.data.array;
    return a[i * 4 + 2] * a[i * 4 + 3] * K;
  }
}
// 還原寫在 begin_vertex 這一段，three 內建的材質和有引入 skinning_pars_vertex、begin_vertex 的 ShaderMaterial 都會自動生效；
// 沒有 qk 屬性的幾何（程式產生的浮點座標）讀到的是預設值 (0,0,0,1)，照原樣使用；存成整數的縮放一定大於 1（見 blender/bundle.py）。
// 不能把 position 整個定義成巨集：燈光的 struct 裡也有叫 position 的欄位
const QK = '#ifndef QK\n#define QK\nattribute vec4 qk;\n#endif\n',
  M = '(qk.w<1.5?1.:qk.w*5.9604644775390625e-8)',
  C = T.ShaderChunk;
C.skinning_pars_vertex = QK + C.skinning_pars_vertex;
C.begin_vertex = C.begin_vertex.replace('vec3( position )', `vec3( position )\n#ifdef QK\n *${M}\n#endif\n`);
/** 自己寫的頂點著色器要畫模型時，開頭加上這一段，用 POSITION 代替 position */
export const QPOS = `${QK}#define POSITION (position*${M})\n`;
// 借用別人 position 的幾何（影子、合批、淡接…）自動一起借到縮放，不必每個地方都記得
const put = T.BufferGeometry.prototype.setAttribute;
T.BufferGeometry.prototype.setAttribute = function (n, a) {
  if (n === 'position') {
    if (a instanceof QPos) put.call(this, 'qk', a.scale);
    else if (this.attributes.qk) this.deleteAttribute('qk');
  }
  return put.call(this, n, a);
};
/** 把解碼結果填進（可能是空殼的）幾何；所有共用這個幾何的模型會一起換上 */
export function fill(g, m) {
  const A = (n, a, s, q = false) => g.setAttribute(n, new T.BufferAttribute(a, s, q));
  if (m.pos instanceof Int16Array) g.setAttribute('position', new QPos(new T.InterleavedBuffer(m.pos, 4)));
  else A('position', m.pos, 3);
  A('normal', m.nrm, 4, true);
  if (m.col) A('color', m.col, 4, true);
  if (m.auv) A('auv', m.auv, 2);
  if (m.uv) A('uv', m.uv, 2, !(m.uv instanceof Float32Array));
  if (m.si) {
    A('skinIndex', m.si, 4);
    A('skinWeight', m.sw, 4, true);
  }
  g.setIndex(new T.BufferAttribute(m.idx, 1));
  g.setDrawRange(0, Infinity);
  g.userData.ok = true;
  return g;
}
/** 幾何到了（或已經在了）就呼叫 f */
export const arrived = (g, f) => (g.userData.ok === false ? (g.userData.wait ||= []).push(f) : f(g));
/** 通知在等這個幾何的人 */
export const announce = g => (g.userData.wait || []).splice(0).forEach(f => f(g));
/** 放得下 V 個頂點、I 個索引的空緩衝，屬性格式和 g 一樣 */
export function bulk(g, V, I) {
  const r = new T.BufferGeometry();
  for (const n in g.attributes) {
    const a = g.attributes[n];
    if (n === 'qk') continue;
    if (a instanceof QPos) r.setAttribute(n, new QPos(new T.InterleavedBuffer(new Int16Array(V * 4), 4)));
    else r.setAttribute(n, new T.BufferAttribute(new a.array.constructor(V * a.itemSize), a.itemSize, a.normalized));
  }
  return r.setIndex(new T.BufferAttribute(new (V > 65535 ? Uint32Array : Uint16Array)(I), 1));
}
/** 把 g 的頂點抄進大緩衝的第 v0 個、索引從第 i0 個開始；只重送動到的那一段 */
export function pour(r, g, v0, i0) {
  for (const n in r.attributes) {
    if (n === 'qk') continue;
    const [d, s] = [r, g].map(q => (q.attributes[n].isInterleavedBufferAttribute ? q.attributes[n].data : q.attributes[n])),
      k = d.stride || d.itemSize;
    d.array.set(s.array, v0 * k);
    d.addUpdateRange(v0 * k, s.array.length);
    d.needsUpdate = true;
  }
  const a = r.index.array,
    b = g.index.array;
  for (let i = 0; i < b.length; i++) a[i0 + i] = b[i] + v0;
  r.index.addUpdateRange(i0, b.length);
  r.index.needsUpdate = true;
}
const Z = n => new Uint8Array(n);
/** 還沒載到的模型：三個點、畫零個三角形，但屬性格式和真的一樣，著色器只需要編譯一次。k 同 bundle.py 的種類，A 是用浮點座標的建築 */
export function stub(k) {
  const g = fill(new T.BufferGeometry(), {
    pos: k === 's' || k === 'a' ? new Int16Array(12) : new Float32Array(9),
    nrm: new Int8Array(12),
    col: k === 'f' ? null : Z(12),
    auv: k === 'a' || k === 'A' ? new Int16Array(6) : null,
    uv: k === 's' ? new Uint16Array(6) : k === 'l' || k === 'f' ? new Float32Array(6) : null,
    si: k === 's' ? Z(12) : null,
    sw: k === 's' ? Z(12) : null,
    idx: new Uint16Array(3)
  });
  g.setDrawRange(0, 0);
  g.userData.ok = false;
  return g;
}
/** 高精細度還沒到，先借用簡模的資料（共用同一份緩衝，不多佔記憶體） */
export function lend(g, from) {
  if (g.userData.ok || !from.userData.ok) return;
  for (const n in from.attributes) g.setAttribute(n, from.attributes[n]);
  g.setIndex(from.index);
  g.setDrawRange(0, Infinity);
}
