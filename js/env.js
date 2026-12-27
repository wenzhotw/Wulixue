// 建築、植物、道具的模型。名稱、包圍盒一開始就有；頂點資料由 loader 送到時才填，大模型到之前先借用自己的簡模
import * as T from 'three';
import {MAN, unit} from './loader.js';
import {announce, fill, lend, stub} from './geo.js';
export const env = {};
for (const n in MAN.env) {
  const e = MAN.env[n],
    r = (env[n] = {n, p: e.p, t: e.t});
  if (!e.v) continue;
  if (e.a) r.arch = true;
  const g = (r.g = stub(e.a && !e.f ? 'a' : e.a ? 'A' : e.l ? 'l' : 'p'));
  Object.assign(g.userData, {n, v: e.v, i: e.i}); // 頂點數與索引數先知道，合批才能先留位置
  g.boundingBox = new T.Box3(new T.Vector3(...e.lo), new T.Vector3(...e.hi));
  g.boundingSphere = g.boundingBox.getBoundingSphere(new T.Sphere());
}
const take = d => {
  for (const m of d.meshes) {
    if (!env[m.n]) continue; // 同一個檔裡也可能有人物
    if (m.uv) m.uv = Float32Array.from(m.uv, v => v / 65535);
    const g = fill(env[m.n].g, m),
      full = env[m.n.replace(/_L$/, '')]?.g;
    g.boundingSphere.set(new T.Vector3(...m.sph), m.sph[3]);
    g.boundingBox.min.fromArray(m.box, 0);
    g.boundingBox.max.fromArray(m.box, 3);
    if (full && full !== g) lend(full, g);
    announce(g);
  }
};
const got = {};
/** 某個模型所在的檔；pri 越小越先抓 */
export function needEnv(n, pri) {
  const u = MAN.env[n].u,
    p = unit(u, pri);
  return got[u] || (got[u] = p.then(take));
}
/** 這幾件到齊了沒；沒到的馬上去抓 */
export const haveEnv = names => {
  const w = names.filter(n => env[n]?.g && !env[n].g.userData.ok);
  w.forEach(n => needEnv(n, 1));
  return !w.length;
};
/** 等這幾件到齊，最多等 ms 毫秒 */
export const bringEnv = (names, ms = 8000) =>
  Promise.race([Promise.all(names.filter(n => env[n]?.g && !haveEnv([n])).map(n => needEnv(n, 1))), new Promise(r => setTimeout(r, ms))]);
/** 第一批：植物、所有簡模、渡船頭附近的模型 */
export const envReady = needEnv('bush', 2);
