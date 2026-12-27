// 誰會投影：不會動的東西在建場景時登記一次，之後由 shadow.js 決定什麼時候重畫。
// 每種幾何只有一個實例化網格，一次畫完所有擺放；離玩家遠的改用簡化過的幾何
import {T, V3} from './core.js';
import {mats} from './mat.js';
import {arrived} from './geo.js';

const later = [],
  CELL = 48;
/** 一組組的擺放：M 矩陣、P 世界座標的包圍球、lv 依距離用哪個幾何、move() 為真時這一組暫時不畫 */
export const sets = [];
export const kinds = new Map();
/** 只放投影用的網格，和主場景分開 */
export const stage = new T.Scene();
stage.matrixWorldAutoUpdate = false;

/** 樹、岩石這類成千上百的東西：items 是 {x,y,z,r,s,sy,tilt}，levels 與 iset 相同 */
export const castItems = (items, levels) => later.push({items, levels});
/** 同一個幾何的多個擺放：L 是遠處用的簡模；low 表示很矮，遠了就不投影 */
export const castMesh = (g, mat, M, o = {}) => later.push({g, mat, M, ...o});

// ---- 只寫深度的材質。單面的畫背面，亮面就不會被自己的影子弄髒；葉片要挖洞
const dmat = new Map(),
  sideOf = m => m.shadowSide ?? (m.side === T.DoubleSide ? T.DoubleSide : m.side === T.BackSide ? T.FrontSide : T.BackSide);
export function depthMat(m, skin = false) {
  // 有骨架和沒有骨架的分開，否則 three 每次換手都要重算一次程式參數
  const cut = m.map && m.alphaTest > 0,
    k = sideOf(m) + (skin ? '骨' : '') + (cut ? m.map.uuid + m.alphaTest : '');
  if (!dmat.has(k))
    dmat.set(
      k,
      new T.ShaderMaterial({
        side: sideOf(m),
        blending: T.NoBlending,
        uniforms: cut ? {map: {value: m.map}} : {},
        // 離光源太近的壓在近平面上，不要被裁掉
        vertexShader: `#include <common>
#include <skinning_pars_vertex>
varying vec2 vU;void main(){vU=${cut ? 'uv' : 'vec2(0.)'};
#include <skinbase_vertex>
#include <begin_vertex>
#include <skinning_vertex>
#include <project_vertex>
gl_Position.z=max(gl_Position.z,-gl_Position.w);}`,
        fragmentShader: cut
          ? `uniform sampler2D map;varying vec2 vU;void main(){if(texture2D(map,vU).a<${m.alphaTest.toFixed(3)})discard;}`
          : 'void main(){}'
      })
    );
  return dmat.get(k);
}

// ---- 遠處用的簡化幾何
/** 去掉半徑不到 min 公尺的零件（攤上的東西、釘子、草束），柱子和板子留著。頂點共用，只多一份索引 */
export function chunky(g, min = 0.22) {
  const p = g.attributes.position,
    I = g.index.array,
    n = p.count,
    up = new Int32Array(n).map((_, i) => i),
    top = i => {
      while (up[i] !== i) i = up[i] = up[up[i]];
      return i;
    },
    at = new Map();
  // 硬邊的模型同一個角有好幾個頂點，先依位置焊起來
  for (let i = 0; i < n; i++) {
    const k = (Math.round(p.getX(i) * 500) + 65536) * 4294967 + (Math.round(p.getY(i) * 500) + 65536) * 131101 + Math.round(p.getZ(i) * 500);
    if (at.has(k)) up[i] = top(at.get(k));
    else at.set(k, i);
  }
  for (let i = 0; i < I.length; i += 3) {
    const a = top(I[i]);
    up[top(I[i + 1])] = a;
    up[top(I[i + 2])] = a;
  }
  const B = new Map();
  for (let i = 0; i < n; i++) {
    const r = top(i),
      b = B.get(r) || B.set(r, [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]).get(r);
    [p.getX(i), p.getY(i), p.getZ(i)].forEach((x, c) => {
      b[c] = Math.min(b[c], x);
      b[c + 3] = Math.max(b[c + 3], x);
    });
  }
  const X = [],
    u = new Set();
  for (let i = 0; i < I.length; i += 3) {
    const b = B.get(top(I[i]));
    if (Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2 < min) continue;
    for (let k = 0; k < 3; k++) {
      u.add(I[i + k]);
      X.push(I[i + k]);
    }
  }
  return {X, verts: u.size};
}
const geo = (V, X, W) => {
  const r = new T.BufferGeometry();
  r.setAttribute('position', new T.Float32BufferAttribute(V, 3));
  if (W) r.setAttribute('uv', new T.Float32BufferAttribute(W, 2));
  r.setIndex(X);
  return r;
};
// 樹冠：葉片只留 n 張、各自放大
function cards(g, n) {
  const p = g.attributes.position,
    I = g.index.array,
    N = (I.length / 6) | 0,
    st = Math.max(1, Math.floor(N / n)),
    k = Math.min(3, Math.sqrt(st)),
    V = [],
    W = [],
    X = [],
    a = V3();
  for (let q = 0; q < N; q += st) {
    const v = [...new Set(I.slice(q * 6, q * 6 + 6))],
      c = V3(),
      o = V.length / 3;
    for (const i of v) c.add(a.fromBufferAttribute(p, i));
    c.divideScalar(v.length);
    for (const i of v) {
      a.fromBufferAttribute(p, i).sub(c).multiplyScalar(k).add(c);
      V.push(a.x, a.y, a.z);
      W.push(g.attributes.uv.getX(i), g.attributes.uv.getY(i));
    }
    for (let j = 0; j < 6; j++) X.push(o + v.indexOf(I[q * 6 + j]));
  }
  return geo(V, X, W);
}
// 樹幹：沿著主幹量五個高度的中心與粗細，換成一根五角柱
function pole(g) {
  g.boundingBox || g.computeBoundingBox();
  const p = g.attributes.position,
    h = g.boundingBox.max.y,
    V = [],
    X = [];
  for (let i = 0; i < 5; i++) {
    const y = (h * 0.78 * i) / 4,
      L = [];
    let x = 0,
      z = 0,
      r = 0;
    for (let k = 0; k < p.count; k++)
      if (Math.abs(p.getY(k) - y) < h * 0.08 && Math.hypot(p.getX(k), p.getZ(k)) < 0.9) {
        L.push(k);
        x += p.getX(k);
        z += p.getZ(k);
      }
    if (!L.length) continue;
    x /= L.length;
    z /= L.length;
    for (const k of L) r += Math.hypot(p.getX(k) - x, p.getZ(k) - z) / L.length;
    r = Math.min(0.42, Math.max(0.05, r));
    const o = V.length / 3;
    for (let k = 0; k < 5; k++) V.push(x + Math.cos(k * 1.2566) * r, y, z + Math.sin(k * 1.2566) * r);
    if (o)
      for (let k = 0; k < 5; k++) {
        const a = o - 5 + k,
          c = o - 5 + ((k + 1) % 5);
        X.push(a, a + 5, c, c, a + 5, c + 5);
      }
  }
  return X.length ? geo(V, X) : g;
}

let onLate = () => {};
/** 晚到的模型接上影子之後要做的事（shadow.js：重畫靜態圖） */
export const whenLate = f => (onLate = f);
// 不剔除，包圍球只拿來排先後。不給的話 three 會自己算，而且是把整份共用的緩衝（合批的房舍器物有幾十萬個頂點）每種幾何各算一遍
const BALL = new T.Sphere();
// ---- 每種幾何一個實例化網格；頂點特別多的切成幾段，才不會集中在同一幀
function kind(g, mat) {
  const cut = mat.map && mat.alphaTest > 0,
    k = g.uuid + sideOf(mat) + (cut ? 'a' : '');
  if (kinds.has(k)) return kinds.get(k);
  // 模型可能還在路上：頂點數與索引數清單裡有，先照數字切好段，到了再接上真正的緩衝
  const late = g.userData.ok === false,
    a = late ? 0 : g.drawRange.start || 0,
    N = late ? g.userData.i : Math.min(g.index.count - a, g.drawRange.count),
    v = g.userData.verts || g.userData.v || g.attributes.position.count,
    m = Math.max(1, Math.round(v / 16000)),
    s = Math.floor(N / 3 / m) * 3,
    L = [],
    bind = q => {
      q.setAttribute('position', g.attributes.position);
      if (cut) q.setAttribute('uv', g.attributes.uv);
      q.setIndex(g.index);
    };
  for (let i = 0; i < m; i++) {
    const q = new T.BufferGeometry(),
      cap = Math.min(256, Math.max(4, Math.ceil((24000 * m) / v))),
      from = a + s * i,
      n = i === m - 1 ? N - s * i : s;
    bind(q);
    q.setDrawRange(from, late ? 0 : n);
    if (late)
      arrived(g, () => {
        bind(q);
        q.setDrawRange(from, n);
        onLate();
      });
    const im = new T.InstancedMesh(q, depthMat(mat), cap);
    im.instanceMatrix.setUsage(T.DynamicDrawUsage);
    im.frustumCulled = im.matrixAutoUpdate = im.visible = false;
    im.boundingSphere = BALL;
    stage.add(im);
    L.push({im, cap, v: Math.ceil(v / m), q: [], at: 0});
  }
  kinds.set(k, L);
  return L;
}
const ck = (a, b) => (a + 64) * 256 + b + 64,
  radius = g => (g.boundingSphere || g.computeBoundingSphere(), g.boundingSphere.radius);
function addSet(M, n, g, lv, move) {
  const r = radius(g),
    P = new Float32Array(n * 4),
    c = V3(),
    m = new T.Matrix4(),
    cells = n > 80 ? new Map() : null;
  for (let i = 0; i < n; i++) {
    m.fromArray(M, i * 16);
    c.copy(g.boundingSphere.center).applyMatrix4(m);
    P.set([c.x, c.y, c.z, r * m.getMaxScaleOnAxis()], i * 4);
    if (cells) {
      const k = ck(Math.floor(c.x / CELL), Math.floor(c.z / CELL));
      (cells.get(k) || cells.set(k, []).get(k)).push(i);
    }
  }
  sets.push({M, P, n, lv, cells, move});
}
/** 對 (x,z) 附近 reach 公尺內的每一個擺放呼叫 f(組, 編號) */
export function near(x, z, reach, f) {
  for (const S of sets) {
    if (!S.cells) {
      for (let i = 0; i < S.n; i++) f(S, i);
      continue;
    }
    for (let a = Math.floor((x - reach) / CELL); a <= Math.floor((x + reach) / CELL); a++)
      for (let b = Math.floor((z - reach) / CELL); b <= Math.floor((z + reach) / CELL); b++) {
        const c = S.cells.get(ck(a, b));
        if (c) for (const i of c) f(S, i);
      }
  }
}
export const waiting = () => later.length > 0;
/** 把登記的東西整理成可以畫的樣子；R 是幾公尺內用完整的幾何 */
export function buildCasters(root, R) {
  // 直接掛在最外層的單一網格（布招、榕樹葉）也當成不會動
  for (const o of root.children) {
    if (!o.isMesh || !o.castShadow || o._sh !== undefined) continue;
    o._sh = 0;
    if (o.isInstancedMesh || o.isBatchedMesh || o.isSkinnedMesh) continue;
    o.updateMatrix();
    castMesh(o.geometry, o.material, [o.matrix]);
  }
  const up = V3(0, 1, 0),
    q = new T.Quaternion(),
    t = new T.Quaternion(),
    m = new T.Matrix4(),
    a = V3(),
    b = V3();
  for (const e of later.splice(0)) {
    const lv = [];
    if (!e.items) {
      const M = new Float32Array(e.M.length * 16);
      e.M.forEach((x, i) => x.toArray(M, i * 16));
      lv.push({k: kind(e.g, e.mat), a: 0, b: e.L || e.low ? R : 1e9});
      if (e.L) lv.push({k: kind(e.L, e.mat), a: R, b: 1e9});
      addSet(M, e.M.length, e.g, lv, e.move);
      continue;
    }
    // 投影的是最近一級裡的幹、葉、石頭；草和灌木沒有影子
    const L = e.levels[0].geos.filter(([, mt, sh]) => sh || mt === mats.trunk || mt === mats.leaf || mt === mats.prop),
      n = e.items.length;
    if (!L.length || !n) continue;
    const M = new Float32Array(n * 16);
    e.items.forEach((o, i) => {
      q.setFromAxisAngle(up, o.r);
      if (o.tilt) q.premultiply(t.setFromUnitVectors(up, o.tilt));
      m.compose(a.set(o.x, o.y, o.z), q, b.set(o.s, o.sy || o.s, o.s)).toArray(M, i * 16);
    });
    const many = e.levels.length > 1;
    for (const [g, mt] of L) {
      lv.push({k: kind(g, mt), a: 0, b: many ? R : 1e9});
      if (!many) continue;
      // 建築器物自己有簡模；樹才換成放大的葉片與五角柱
      const low = mt === mats.arch && e.levels[1].geos?.find(q => q[1] === mt)?.[0];
      lv.push({k: kind(low || (mt.alphaTest ? cards(g, 26) : pole(g)), mt), a: R, b: 1e9});
    }
    addSet(M, n, L.map(e => e[0]).sort((x, y) => radius(y) - radius(x))[0], lv);
  }
}
