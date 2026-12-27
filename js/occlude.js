// 視錐與地形遮蔽剔除：看不到的東西在 JS 這邊就先拿掉，不送進顯示卡
// 樹與地被（sets.js）用。寧可多畫也不能讓東西突然冒出來
import {HT, N, S} from './core.js';

// ---- 一、視錐
// 四個側面的平面加上兩種餘裕：鏡頭在下次重算之前最多移動 MOVE 公尺、轉 TURN 弧度
export const MOVE = 1.3,
  TURN = 0.16;
const SLK = Math.sin(TURN);
export const eye = {x: 0, y: 0, z: 0};
const P = new Float64Array(12); // 左右上下四個平面的法線（都通過眼睛）
export function setView(cam) {
  const e = cam.matrixWorld.elements,
    v = Math.tan((cam.fov * Math.PI) / 360) / cam.zoom,
    h = v * cam.aspect,
    a = 1 / Math.hypot(1, h),
    b = 1 / Math.hypot(1, v);
  eye.x = e[12];
  eye.y = e[13];
  eye.z = e[14];
  // 右 e0..2、上 e4..6、後 e8..10
  for (let i = 0; i < 3; i++) {
    const r = e[i],
      u = e[4 + i],
      f = -e[8 + i];
    P[i] = (r + f * h) * a;
    P[3 + i] = (-r + f * h) * a;
    P[6 + i] = (u + f * v) * b;
    P[9 + i] = (-u + f * v) * b;
  }
}
/** 球是否可能出現在畫面上（含轉頭與移動的餘裕）：中心、半徑 */
export function inView(x, y, z, r) {
  x -= eye.x;
  y -= eye.y;
  z -= eye.z;
  const s = -(r + MOVE + SLK * Math.sqrt(x * x + y * y + z * z));
  return (
    P[0] * x + P[1] * y + P[2] * z > s &&
    P[3] * x + P[4] * y + P[5] * z > s &&
    P[6] * x + P[7] * y + P[8] * z > s &&
    P[9] * x + P[10] * y + P[11] * z > s
  );
}
/** 方盒（中心、半邊長）對視錐：0 完全在外、1 部分、2 完全在內 */
export function boxView(x, y, z, hx, hy, hz) {
  x -= eye.x;
  y -= eye.y;
  z -= eye.z;
  const s = MOVE + SLK * Math.sqrt(x * x + y * y + z * z);
  let r = 2;
  for (let i = 0; i < 12; i += 3) {
    const a = P[i],
      b = P[i + 1],
      c = P[i + 2],
      d = a * x + b * y + c * z,
      e = Math.abs(a) * hx + Math.abs(b) * hy + Math.abs(c) * hz;
    if (d + e < -s) return 0;
    if (d - e < s) r = 1;
  }
  return r;
}

// ---- 二、地形遮蔽
// 從眼睛往 360 個方位走，記下「走到這個距離為止，山脊最高的仰角」。東西的頂端比它前面的山脊還低，就看不到。
// 保守的地方：遮蔽物用 7 公尺一格的最低高度（遠處地形網格最粗也是 7 公尺，畫出來的山不會比這個低）；
// 眼睛墊高 LIFT 公尺來算（鏡頭移動 STEP 公尺以內都成立）；左右各多看一個方位。
const G = 4,
  M = (N - 1) / G,
  CELL = S / M,
  K = 360,
  STEP = 1.5,
  LIFT = 3,
  TAU = Math.PI * 2,
  KA = K / TAU;
const low = new Float32Array(M * M);
for (let j = 0; j < M; j++)
  for (let i = 0; i < M; i++) {
    let m = 1e9;
    for (let b = 0; b <= G; b++) for (let a = 0; a <= G; a++) m = Math.min(m, HT[(j * G + b) * N + i * G + a]);
    low[j * M + i] = m;
  }
const D = [];
for (let d = 5; d < 900; d += Math.max(4, d * 0.035)) D.push(d);
const ND = D.length,
  LUT = new Uint8Array(1024), // 公尺 → 在這之前的最後一個取樣點
  hz = new Float32Array(K * ND),
  ok = new Uint8Array(K),
  SN = new Float64Array(K),
  CS = new Float64Array(K);
for (let i = 0, k = 0; i < 1024; i++) {
  while (k < ND - 1 && D[k + 1] <= i - 2) k++;
  LUT[i] = k;
}
for (let i = 0; i < K; i++) {
  SN[i] = Math.sin(i / KA);
  CS[i] = Math.cos(i / KA);
}
let ex = 1e9,
  ey = 0,
  ez = 0;
function ray(i) {
  ok[i] = 1;
  const s = SN[i],
    c = CS[i],
    o = i * ND,
    h = M / 2;
  let m = -9;
  for (let k = 0; k < ND; k++) {
    const d = D[k],
      x = (((ex + s * d) / CELL + h) * 1) | 0,
      z = (((ez + c * d) / CELL + h) * 1) | 0;
    if (x >= 0 && z >= 0 && x < M && z < M && ex + s * d > -S / 2 && ez + c * d > -S / 2) {
      const t = (low[z * M + x] - ey) / d;
      if (t > m) m = t;
    }
    hz[o + k] = m;
  }
}
/** 換一個眼睛位置；移動不到 1.5 公尺就沿用上一次的山脊線 */
export function moveEye(x, y, z) {
  const a = x - ex,
    b = y + LIFT - ey,
    c = z - ez;
  if (a * a + b * b * 4 + c * c < STEP * STEP) return false;
  ex = x;
  ey = y + LIFT;
  ez = z;
  ok.fill(0);
  return true;
}
/**
 * 一個直立圓柱（中心 cx,cz、半徑 r、頂端的絕對高度 top）是不是整個被山擋住。
 * 眼睛位置由 moveEye 決定；房舍、碑、樹都能用。看不到才回傳 true。
 */
export function hidden(cx, cz, r, top) {
  const x = cx - ex,
    z = cz - ez,
    d = Math.sqrt(x * x + z * z),
    n = d - r;
  if (n < 14) return false;
  const t = top - ey,
    sl = t > 0 ? t / n : t / (d + r),
    k = LUT[n > 1023 ? 1023 : n | 0],
    a = Math.atan2(x, z) * KA,
    w = Math.asin(r / d) * KA,
    b = Math.ceil(a + w);
  for (let i = Math.floor(a - w); i <= b; i++) {
    const q = i < 0 ? i + K : i >= K ? i - K : i;
    if (!ok[q]) ray(q);
    if (hz[q * ND + k] < sl) return false;
  }
  return true;
}
