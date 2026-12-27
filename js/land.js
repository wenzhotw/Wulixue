// 場景底層：河道與水位、遮罩、碰撞、可站的平台
import './matrices.js';
import {H, PATHS, S, T, WORLD, clamp} from './core.js';
import {tex} from './mat.js';
export const scene = new T.Scene();
/** 各處的火堆、燈、炊煙、船，以及打鐵寮、瀑布、香爐等位置 */
export const spots = {camps: [], lights: [], smoke: [], boats: []};
export const POND = {x: WORLD.pond[0], z: WORLD.pond[1], rx: WORLD.pond[2], rz: WORLD.pond[3], y: WORLD.pond[4]};
export const P2 = (a, x, z) => {
  let b = 1e9,
    k = 0;
  for (let i = 0; i < a.length; i++) {
    const d = (a[i][0] - x) ** 2 + (a[i][1] - z) ** 2;
    if (d < b) {
      b = d;
      k = i;
    }
  }
  return [Math.sqrt(b), k];
};
let mcv;
export function clearGrass(x, z, r) {
  if (!mcv) {
    mcv = document.createElement('canvas');
    mcv.width = mcv.height = 512;
    mcv.getContext('2d').drawImage(tex.mask.image, 0, 0);
  }
  const g = mcv.getContext('2d'),
    X = (x / S + 0.5) * 512,
    Y = (z / S + 0.5) * 512,
    q = (r / S) * 512 + 1,
    a = g.createRadialGradient(X, Y, 0, X, Y, q);
  a.addColorStop(0, '#00f');
  a.addColorStop(0.6, '#00f');
  a.addColorStop(1, '#fff');
  g.globalCompositeOperation = 'multiply';
  g.fillStyle = a;
  g.fillRect(X - q, Y - q, q * 2, q * 2);
}
export const flushMask = () => {
  if (mcv) {
    tex.mask.image = mcv;
    tex.mask.needsUpdate = true;
  }
};
export const riverDist = (x, z) => P2(WORLD.main, x, z)[0],
  creekDist = (x, z) => Math.min(P2(WORLD.creek, x, z)[0], P2(WORLD.rill, x, z)[0]);
export function water(x, z) {
  let [d, k] = P2(WORLD.main, x, z);
  if (d < WORLD.main[k][3] * 1.9) return 0;
  [d, k] = P2(WORLD.creek, x, z);
  if (d < WORLD.creek[k][3] * 1.5) return WORLD.creek[k][2];
  [d, k] = P2(WORLD.rill, x, z);
  if (d < WORLD.rill[k][3] * 1.5) return WORLD.rill[k][2];
  if (((x - POND.x) / POND.rx) ** 2 + ((z - POND.z) / POND.rz) ** 2 < 1) return POND.y;
  return -99;
}
export const mask = (() => {
  let d;
  return (x, z) => {
    if (!d) {
      const c = document.createElement('canvas');
      c.width = c.height = 512;
      const g = c.getContext('2d', {willReadFrequently: true});
      g.drawImage(tex.mask.image, 0, 0);
      d = g.getImageData(0, 0, 512, 512).data;
    }
    const i = clamp(((x / S + 0.5) * 512) | 0, 0, 511),
      j = clamp(((z / S + 0.5) * 512) | 0, 0, 511),
      p = (j * 512 + i) * 4;
    return [d[p] / 255, d[p + 1] / 255, d[p + 2] / 255];
  };
})();
// ---- 碰撞與可站平台
const pg = new Map();
for (const p of PATHS)
  for (const s of p.s) {
    const k = (s[0] >> 3) * 1000 + (s[1] >> 3);
    (pg.get(k) || pg.set(k, []).get(k)).push(s);
  }
export const pathDist = (x, z) => {
  let d = 99;
  for (let i = -1; i < 2; i++)
    for (let j = -1; j < 2; j++) for (const s of pg.get(((x >> 3) + i) * 1000 + (z >> 3) + j) || []) d = Math.min(d, Math.hypot(s[0] - x, s[1] - z));
  return d;
};
const cell = 8,
  grid = new Map();
const key = (x, z) => (Math.floor(x / cell) + 200) * 1000 + Math.floor(z / cell) + 200;
function addC(c, r) {
  for (let i = Math.floor((c.x - r) / cell); i <= Math.floor((c.x + r) / cell); i++)
    for (let j = Math.floor((c.z - r) / cell); j <= Math.floor((c.z + r) / cell); j++) {
      const k = (i + 200) * 1000 + j + 200;
      (grid.get(k) || grid.set(k, []).get(k)).push(c);
    }
}
export const circle = (x, z, r, h = 99) => addC({x, z, r, h: H(x, z) + h}, r + 1);
export const box = (x, z, w, d, rot, h = 99) => addC({x, z, w: w / 2, d: d / 2, c: Math.cos(rot), s: Math.sin(rot), h}, Math.hypot(w, d) / 2 + 1);
export function collide(p, r) {
  for (const c of grid.get(key(p.x, p.z)) || []) {
    if (p.y > c.h) continue;
    const dx = p.x - c.x,
      dz = p.z - c.z;
    if (c.r) {
      const d = Math.hypot(dx, dz),
        m = c.r + r;
      if (d < m && d > 1e-4) {
        p.x = c.x + (dx / d) * m;
        p.z = c.z + (dz / d) * m;
      }
    } else {
      const lx = dx * c.c - dz * c.s,
        lz = dx * c.s + dz * c.c,
        ex = c.w + r,
        ez = c.d + r;
      if (Math.abs(lx) < ex && Math.abs(lz) < ez) {
        let nx = lx,
          nz = lz;
        if (ex - Math.abs(lx) < ez - Math.abs(lz)) nx = Math.sign(lx) * ex;
        else nz = Math.sign(lz) * ez;
        p.x = c.x + nx * c.c + nz * c.s;
        p.z = c.z - nx * c.s + nz * c.c;
      }
    }
  }
}
// 鏡頭用：射線上這一點是否在房屋、草垛等大型障礙裡
// 只有屋頂、四面通風的棚子：人走得進去，鏡頭不穿過屋頂
export const CAN = [];
export function roofed(x, y, z) {
  for (const c of CAN) {
    if (y < c.y0 || y > c.y1) continue;
    const dx = x - c.x,
      dz = z - c.z;
    if (dx * dx + dz * dz < c.r2 && Math.abs(dx * c.c - dz * c.s) < c.w && Math.abs(dx * c.s + dz * c.c) < c.d) return true;
  }
  return false;
}
export function blocked(x, y, z) {
  for (const c of grid.get(key(x, z)) || []) {
    if (y > c.h || c.h - H(x, z) < 1.9) continue;
    const dx = x - c.x,
      dz = z - c.z;
    if (c.r) {
      if (c.r >= 0.8 && dx * dx + dz * dz < (c.r + 0.25) ** 2) return true;
    } else if (c.w > 0.6 && c.d > 0.45) {
      const lx = dx * c.c - dz * c.s,
        lz = dx * c.s + dz * c.c;
      if (Math.abs(lx) < c.w + 0.3 && Math.abs(lz) < c.d + 0.3) return true;
    }
  }
  return false;
}
export const loc = (x, z, r) => (lx, lz) => [x + lx * Math.cos(r) + lz * Math.sin(r), z - lx * Math.sin(r) + lz * Math.cos(r)];
const decks = [];
export const deck = (x, z, w, d, rot, f) => decks.push({x, z, w: w / 2, d: d / 2, c: Math.cos(rot), s: Math.sin(rot), f});
export function ground(x, z, y = 1e9) {
  let g = H(x, z);
  for (const k of decks) {
    const dx = x - k.x,
      dz = z - k.z;
    if (dx * dx + dz * dz > 200) continue;
    const lx = dx * k.c - dz * k.s,
      lz = dx * k.s + dz * k.c;
    if (Math.abs(lx) < k.w && Math.abs(lz) < k.d) {
      const h = k.f(lx, lz);
      if (h > g && y > h - 0.75) g = h;
    }
  }
  return g;
}
