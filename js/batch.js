// 靜態器物合批：同一種材質的房舍與器物放進一個 BatchedMesh，一次送出。
// 有 WEBGL_multi_draw 的裝置只有一次呼叫；沒有的由 three.js 逐段畫，也省下切換幾何與材質的時間。
// 每個器物仍各自做視錐剔除、遠近換模型和 far 距離；原本的 m／L 物件留著當開關，碰撞與 spots 都不受影響
import {T} from './core.js';
import {scene} from './land.js';
import {castMesh, chunky} from './casters.js';
import {arrived, bulk, pour} from './geo.js';
import {shadowDirty} from './shadow.js';
const list = [];
// 模型是分批載入的：頂點數、索引數和包圍球一開始就知道，先在大緩衝裡留好位置，到了再抄進去。
// 不用 three 的 addGeometry：它會把留的位置逐格補零，幾十萬個頂點要卡好幾百毫秒
const size = g => [g.userData.v ?? g.attributes.position.count, g.userData.i ?? g.index.count];
function reserve(B, g) {
  const [v, i] = size(g),
    e = {
      vertexStart: B._nextVertexStart,
      vertexCount: v,
      reservedVertexCount: v,
      indexStart: B._nextIndexStart,
      indexCount: i,
      reservedIndexCount: i,
      start: B._nextIndexStart,
      count: 0, // 還沒到就畫零個
      boundingBox: null,
      boundingSphere: g.boundingSphere, // 共用同一個物件，載到之後會自己變準
      active: true
    };
  B._geometryInfo.push(e);
  B._nextVertexStart += v;
  B._nextIndexStart += i;
  arrived(g, () => {
    pour(B.geometry, g, e.vertexStart, e.indexStart);
    e.count = i;
    B._visibilityChanged = true;
    shadowDirty();
  });
  return B._geometryCount++;
}
let solo = false;
/** 測速用：關掉合批，改回每個器物各自畫 */
export function setBatch(on) {
  if (solo === !on) return;
  solo = !on;
  for (const [B, P] of list) {
    B.visible = on;
    for (const o of P) for (const m of [o.m, o.L]) if (m) on ? m.removeFromParent() : scene.add(m);
  }
}
// 合批與逐個畫共用同一個材質時，three.js 每次切換都要重算程式代號，所以各用一份
const twin = m => {
  const c = m.clone();
  c.onBeforeCompile = m.onBeforeCompile;
  c.customProgramCacheKey = m.customProgramCacheKey;
  return c;
};
export function batchProps(props) {
  const G = new Map();
  for (const o of props) {
    if (o.move) continue;
    // 座標存成整數的和存成浮點的格式不同，不能放在一起
    const m = o.m.material,
      k = m.uuid + !!o.m.geometry.attributes.qk;
    (G.get(k) || G.set(k, []).get(k)).push(o);
  }
  for (const P of G.values()) {
    const mat = P[0].m.material;
    const geo = new Map();
    let V = 0,
      I = 0;
    for (const o of P)
      for (const g of [o.m.geometry, o.L?.geometry]) {
        if (!g || geo.has(g)) continue;
        geo.set(g, -1);
        V += size(g)[0];
        I += size(g)[1];
      }
    const B = new T.BatchedMesh(P.length, V, I, twin(mat));
    B.name = 'batch';
    B.geometry = bulk(P[0].m.geometry, V, I);
    B._geometryInitialized = true;
    for (const g of geo.keys()) {
      g.boundingSphere || g.computeBoundingSphere();
      geo.set(g, reserve(B, g));
    }
    for (const o of P) {
      o.m.updateMatrix();
      o.b = B.addInstance(geo.get(o.m.geometry));
      B.setMatrixAt(o.b, o.m.matrix);
      o.g0 = geo.get(o.m.geometry);
      o.g1 = o.L ? geo.get(o.L.geometry) : -1;
      o.m.removeFromParent();
      o.L?.removeFromParent();
    }
    B.receiveShadow = true;
    B.matrixAutoUpdate = false;
    B.frustumCulled = false;
    B.renderOrder = -1; // 房舍擋住的範圍大，先畫；後面的地面和樹就不必算顏色
    // 送出前照 m／L 的開關更新；其他地方只要改 visible 就好
    const f = B.onBeforeRender;
    B.onBeforeRender = function (...a) {
      for (const o of P) {
        // 完整的模型還沒到，近看也先用簡模
        const L = !!o.L && (o.L.visible || o.m.geometry.userData.ok === false);
        B.setVisibleAt(o.b, o.m.visible || !!o.L?.visible);
        if (L !== o.l_) B.setGeometryIdAt(o.b, (o.l_ = L) ? o.g1 : o.g0);
      }
      f.apply(this, a);
    };
    scene.add(B);
    list.push([B, P]);
    // 影子用的幾何指向同一份緩衝，不另外佔記憶體
    const slim = g => {
      const r = B.getGeometryRangeAt(geo.get(g)),
        q = new T.BufferGeometry();
      q.setAttribute('position', B.geometry.attributes.position);
      q.setIndex(B.geometry.index);
      q.setDrawRange(r.indexStart, r.reservedIndexCount); // 還沒到的位置都是零，畫出來是空的
      q.boundingSphere = g.boundingSphere;
      q.userData.verts = size(g)[0];
      return q;
    };
    const by = new Map();
    for (const o of P) (by.get(o.m.geometry) || by.set(o.m.geometry, []).get(o.m.geometry)).push(o);
    for (const [g, L] of by) {
      const q = slim(g),
        low = g.boundingBox.max.y < 0.65;
      let far = L[0].L && slim(L[0].L.geometry);
      if (!far && !low && q.userData.verts > 1500) {
        // 沒有簡模的：去掉小零件，頂點仍指向同一份緩衝
        const v0 = B.getGeometryRangeAt(geo.get(g)).vertexStart,
          ix = new T.BufferAttribute(new B.geometry.index.array.constructor(size(g)[1]).fill(v0), 1);
        far = new T.BufferGeometry();
        far.setAttribute('position', B.geometry.attributes.position);
        far.setIndex(ix);
        far.userData.verts = q.userData.verts * 0.6; // 真正剩多少要等模型到了才知道，先估一個
        arrived(g, () => {
          chunky(g).X.forEach((i, k) => (ix.array[k] = i + v0));
          ix.needsUpdate = true;
        });
      }
      castMesh(
        q,
        mat,
        L.map(o => o.m.matrix),
        {L: far, low}
      );
    }
  }
}
