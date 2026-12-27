// 共用：數學、亂數、地形高度、山路、全域 uniform
import * as T from 'three';
import {land} from './loader.js';
// 地形最先到，boot.js 等它到了才載入這裡以後的模組。山路整平在 worker 裡算好（js/paths.js）
export const {WORLD, HT, PATHS, nd: NRM, nz: NOISE} = land;
export {T};
export const V3 = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  lerp = (a, b, t) => a + (b - a) * t,
  sm = (a, b, x) => {
    x = clamp((x - a) / (b - a));
    return x * x * (3 - 2 * x);
  };
export const angd = (a, b) => {
  let d = (b - a) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d < -Math.PI) d += Math.PI * 2;
  return d;
};
export function rng(s) {
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// 高度
export const N = WORLD.n,
  S = WORLD.size;
export function H(x, z) {
  const u = clamp((x / S + 0.5) * (N - 1), 0, N - 1.001),
    v = clamp((z / S + 0.5) * (N - 1), 0, N - 1.001),
    i = u | 0,
    j = v | 0,
    a = u - i,
    b = v - j,
    p = j * N + i;
  return (HT[p] * (1 - a) + HT[p + 1] * a) * (1 - b) + (HT[p + N] * (1 - a) + HT[p + N + 1] * a) * b;
}
export function nrm(x, z, e = 1.2) {
  return V3(H(x - e, z) - H(x + e, z), 2 * e, H(x, z - e) - H(x, z + e)).normalize();
}
// 全域 uniform
export const U = {
  uTime: {value: 0},
  uSun: {value: V3(0, 1, 0)},
  uFogA: {value: new T.Color()},
  uFogB: {value: new T.Color()},
  uFogD: {value: 0.0016},
  uMist: {value: 0.3},
  uWarm: {value: 0},
  uPlayer: {value: V3()},
  uSee: {value: new T.Vector4(0, 0, 1, 0)},
  uSeeK: {value: 0},
  uNoise: {value: null},
  uHt: {value: null},
  uCol: {value: null},
  uMask: {value: null},
  uNight: {value: 0},
  uRain: {value: 0},
  uWind: {value: 1},
  uPaper: {value: 0}
};
