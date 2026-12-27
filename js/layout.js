// 佈局：每個聚落的房舍以自己的設計座標擺放，再整群搬到真實地圖上的位置，必要時整群轉向。
// 真實位置與高程見 blender/terrain.py（內政部 20 公尺 DTM，1:5.56，水平與垂直同比例）
import {WORLD} from './core.js';
const Q = Math.PI / 2,
  OLD = {
    ferry: [-14, -52, Q],
    market: [-52, -14, 0],
    north: [-34, -122, Q],
    village: [-92, -182, 0],
    luenwei: [-262, -176, 0],
    rent: [168, 52, 0],
    temple: [258, 40, 0],
    summit: [352, 92, 0],
    zhang: [-104, 226, 0],
    caonan: [38, 372, 0],
    pavil: [-60, 112, 0],
    zoo: [300, -262, 0]
  };
/** 設計座標 → 世界座標 [x,z,rot] */
export const F = k => {
  const [ox, oz, r] = OLD[k],
    s = WORLD.sites[k],
    c = Math.cos(r),
    n = Math.sin(r);
  return (x, z, q = 0) => {
    const a = x - ox,
      b = z - oz;
    return [s[0] + a * c + b * n, s[1] - a * n + b * c, q + r];
  };
};
export const site = k => WORLD.sites[k];
