// 動物：依真實比例放樣的蒙皮模型、三級精細度
import {T, V3} from './core.js';
import {MAN} from './loader.js';
import {skinData} from './skins.js';
import {grad, mats, patch} from './mat.js';
import {HTOON} from './human.js';
const FAUNA = MAN.fauna; // 骨架與中繼資料；頂點與貼圖由 skins.js 依遠近載入
// 動物：依真實比例放樣的蒙皮模型，三級精細度；明暗交界偏暖，毛尖帶逆光
export const fau = {};
// 頂點顏色的透明度存亮澤：眼睛、鼻頭、濕潤的皮膚有一點高光
const FTOON = HTOON.replace(/sk=smoothstep\([^)]*\)/, 'sk=0.')
  .replace(/hr=smoothstep\([^)]*\)\*\(1\.-sk\)/, 'hr=vColor.a')
  .replace('vec3(.30,.31,.42)', 'vec3(.36,.33,.38)');
export const fauMat = t =>
  patch(new T.MeshToonMaterial({map: t, gradientMap: grad, vertexColors: true, side: T.DoubleSide}), {
    rim: 0.5,
    key: 'fauna',
    frag: f => f.replace('#include <gradientmap_pars_fragment>', FTOON)
  });
export function faunaData(name) {
  if (fau[name]) return fau[name];
  const K = skinData('f', name),
    {M, g} = K,
    // 靈貓、鼬獾、食蟹獴這些又矮又長的，光看高度會漏掉尾巴：影子尾端被切掉，轉到畫面邊緣也會提早消失
    sp = new T.Sphere(V3(0, M.h * 0.5, 0), Math.max(M.h * 1.9, M.len * 0.9));
  for (const q of g) q.boundingSphere = sp.clone();
  return (fau[name] = {K, g, M, t: K.tex.t, mat: null});
}
export function buildFauna(name, mat) {
  const F = faunaData(name),
    {g, M} = F,
    root = new T.Group(),
    B = M.bones || FAUNA.bones,
    parts = {root},
    skin = [];
  F.mat || (F.mat = fauMat(F.t));
  B.forEach((n, i) => {
    const o = new T.Bone(),
      q = M.p[i],
      par = FAUNA.par[n],
      pi = par ? M.p[B.indexOf(par)] : [0, 0, 0];
    o.name = n;
    o.position.set(q[0] - pi[0], q[1] - pi[1], q[2] - pi[2]);
    o.userData.rest = o.position.clone();
    o.userData.at = q;
    parts[n] = o;
    skin[i] = o;
  });
  for (const n of B) (FAUNA.par[n] ? parts[FAUNA.par[n]] : root).add(parts[n]);
  root.updateMatrixWorld(true);
  const sk = new T.Skeleton(skin),
    lod = g.map((q, i) => {
      const m = new T.SkinnedMesh(q, mat === mats.char || !mat ? F.mat : mat(F.t));
      m.castShadow = true;
      m.boundingSphere = q.boundingSphere.clone();
      m.bind(sk, new T.Matrix4());
      m.visible = i === 0;
      root.add(m);
      return m;
    });
  const u = root.userData;
  u.parts = parts;
  u.fauna = name;
  u.lod = lod;
  u.lv = 0;
  u.sc = M.sc;
  u.h = M.h;
  u.len = M.len;
  root.scale.setScalar(M.sc);
  F.K.roots.push(root); // 登記給 stream.js，依遠近決定載哪些
  u.setLod = i => {
    if (i !== u.lv) {
      lod[u.lv].visible = false;
      lod[i].visible = true;
      u.lv = i;
    }
  };
  return root;
}
