// 人物動作：走跑、翻滾、反向運動學
import {T, U, V3, clamp, lerp, rng} from './core.js';
export const PI = Math.PI,
  TAU = PI * 2,
  R = rng(77);
export function big(root) {
  if (root.userData.human) return;
  const p = root.userData.parts;
  if (p.head) {
    p.head.scale.setScalar(1.2);
    p.head.position.y -= 0.035;
  }
}
// 平滑的階梯：站著時偶爾換腳，換的時候要花一點時間
const sway = (t, id) => {
  const q = Math.sin(t * 0.37 + id * 2.1) + 0.55 * Math.sin(t * 0.163 + id * 5.3);
  return clamp(q * 2.2, -1, 1);
};
// 手指彎曲：g 0 自然下垂、1 握緊；th 拇指；ix 食指（指東西時伸直）
export function grip(p, s, g, th = g, k = 0.25, ix = g) {
  const a = p['fgr' + s];
  if (!a || !a.userData.ax) return;
  for (const [n, v] of [
    ['fgr', g * 0.98],
    ['tip', g * 1.25],
    ['idx', ix * 0.98],
    ['idt', ix * 1.25],
    ['thm', th * 0.62]
  ]) {
    const q = p[n + s],
      u = q.userData;
    u.c = lerp(u.c || 0, v, k);
    q.quaternion.setFromAxisAngle(u.ax, u.c);
  }
}
export function animHuman(p, ph, sp, o = {}) {
  // sp 0..1 走 1..2 跑
  const w = Math.min(sp, 1),
    r = clamp(sp - 1),
    s = Math.sin(ph),
    c = Math.cos(ph),
    T_ = U.uTime.value,
    id = o.id || 0,
    A = 0.55 * w + 0.38 * r,
    cr = o.crouch || 0,
    air = o.air || 0,
    gl = o.glide ? 1 : 0,
    sw = o.swim ? 1 : 0,
    near = (p.lv || 0) < 2, // 遠級沒有手腳踝、衣襬這些骨頭
    k = 0.35;
  const set = (q, x, y = 0, z = 0) => {
    q.rotation.x = lerp(q.rotation.x, x, k);
    q.rotation.y = lerp(q.rotation.y, y, k);
    q.rotation.z = lerp(q.rotation.z, z, k);
  };
  // 站著的重心：cp 小於 0 重心在右腳，偶爾整個換過去
  const idle = (1 - w) * (1 - cr) * (1 - air) * (1 - gl) * (1 - sw),
    cp0 = o.cp || 0,
    sy = cp0 ? sway(T_, id) : 0,
    cp = o.still ? cp0 * (0.82 + 0.18 * sy) : cp0 * (cp0 ? 0.12 + 0.88 * sy : 0),
    cL = Math.max(0, -cp),
    cR = Math.max(0, cp),
    side = cp * idle * 0.018,
    tilt = cp * idle * 0.05 - 0.042 * c * w * (1 - 0.35 * r),
    turn = -s * (0.09 * w + 0.05 * r);
  // 骨盆：上下、左右讓位、轉動；大腿反向補回來，腳才踩得住
  const hy =
    p.hip.userData.rest.y -
    cr * 0.27 -
    0.8 * (1 - Math.cos(s * A)) * (1 - 0.62 * r) +
    Math.abs(c) * 0.05 * r -
    sw * 0.1 -
    Math.abs(cp) * idle * 0.004;
  p.hip.position.y = lerp(p.hip.position.y, hy, k);
  p.hip.position.x = lerp(p.hip.position.x, p.hip.userData.rest.x + side - 0.014 * c * w, k);
  set(p.hip, 0, turn, tilt);
  const fix = -tilt - side * 1.25,
    kn = w * 0.72 + r * 0.6,
    // 著地時膝蓋先緩衝一下，離地前先彎
    dip = (x, y) => 0.2 * w * (1 - r * 0.4) * Math.max(0, x) * Math.max(0, -y) * 2,
    lL = -s * A - cr * 1.15 - air * 0.5 - cL * 0.13 - 0.05 * r,
    lR = s * A - cr * 0.85 + air * 0.25 - cR * 0.13 - 0.05 * r,
    kL = Math.max(0, c) ** 1.15 * 1.02 * kn + dip(s, c) + cr * 1.75 + air * 0.9 + cL * 0.17 + 0.05 * w,
    kR = Math.max(0, -c) ** 1.15 * 1.02 * kn + dip(-s, -c) + cr * 1.55 + air * 0.4 + cR * 0.17 + 0.05 * w;
  set(p.legL, lL, cL * 0.22 - turn, 0.03 + cL * 0.06 + fix);
  set(p.legR, lR, -cR * 0.22 - turn, -0.03 - cR * 0.06 + fix);
  set(p.shinL, kL);
  set(p.shinR, kR);
  if (p.footL && near) {
    // 腳掌：腳跟先著地、貼平、再由腳尖推離
    const foot = (q, sn, cs, lx, kx) => {
      const st = Math.max(0, -cs), // 支撐期
        off = clamp(-sn * 1.6 - 0.35) * clamp(1 - st * 0.9),
        hit = clamp(sn * 1.7 - 0.75) * clamp(0.75 + cs),
        air_ = Math.max(0, cs),
        pt =
          w * (0.62 * off + 0.3 * air_ * (1 - hit) - 0.3 * hit) +
          r * (0.35 * off + 0.25 * air_) +
          air * 0.55 +
          gl * 0.9 +
          sw * 0.9 +
          (o.toe || 0) * 0.42;
      set(q, clamp(pt - (lx + kx) * (1 - 0.65 * Math.max(air, gl, sw)), -0.62, 0.95));
    };
    foot(p.footL, s, c, lL, kL);
    foot(p.footR, -s, -c, lR, kR);
  }
  const bs = Math.sin(T_ * (1.7 + r * 3) + id),
    br = bs * 0.03;
  let gL = 0.12 * w + 0.62 * r,
    gR = gL;
  if (o.still);
  else if (o.glide) {
    set(p.armL, -2.75, 0, 0.42);
    set(p.armR, -2.75, 0, -0.42);
    set(p.foreL, -0.1);
    set(p.foreR, -0.1);
    gL = gR = 1;
  } else if (o.brush) {
    set(p.armR, -1.25, 0, 0.12);
    set(p.foreR, -0.75 + Math.sin(T_ * 9) * 0.1 * o.brush, 0, Math.cos(T_ * 7) * 0.12);
    set(p.armL, -0.75, 0, 0.05);
    set(p.foreL, -1.1, 0, -0.5);
    gR = 0.72;
    gL = 0.35;
  } else if (o.swim) {
    set(p.armL, -1.9 + s * 0.9, 0, 0.5 + c * 0.4);
    set(p.armR, -1.9 - s * 0.9, 0, -0.5 - c * 0.4);
    set(p.foreL, -0.3);
    set(p.foreR, -0.3);
    gL = gR = 0;
  } else {
    // 手臂比腳慢一點點，往前擺時手肘多彎一些
    const g = o.gest || 0,
      sa = Math.sin(ph - 0.22);
    set(p.armL, sa * A * 0.92 + br + air * -0.6 + 0.02, -0.06 * w, 0.1 + air * 0.7 + r * 0.1 - tilt * 0.6);
    set(p.armR, -sa * A * 0.92 + br - air * 0.6 - g * (0.9 + 0.25 * Math.sin(T_ * 3.1)) + 0.02, 0.06 * w, -0.1 - air * 0.7 - r * 0.1 - tilt * 0.6);
    set(p.foreL, -0.18 - r * 0.95 - w * 0.1 - Math.max(0, -sa) * (0.3 * w + 0.25 * r) - cR * 0.05);
    set(p.foreR, -0.18 - r * 0.95 - w * 0.1 - Math.max(0, sa) * (0.3 * w + 0.25 * r) - g * 0.7 - cL * 0.05);
    gR = lerp(gR, 0.1 + 0.18 * Math.sin(T_ * 2.3 + id), g);
  }
  if (o.pole) {
    set(p.armR, -1.95 + s * 0.05, 0, -0.16);
    set(p.foreR, -1.15);
    set(p.armL, s * A * 0.7 + br, 0, 0.12);
    gR = 1;
  }
  // 上身反向轉回來，肩線和骨盆一高一低
  const lx = 0.03 + r * 0.24 + cr * 0.55 + (o.glide ? 0.75 : 0) + br * 0.5 + (o.lean || 0),
    ty = s * 0.1 * (w + r) - turn + (o.twist || 0);
  set(p.torso, lx, ty, cp * idle * 0.03 - tilt * 1.55);
  const lk = o.look || 0,
    // 視線先到、停一下再動，不要一直勻速左右晃
    ex = near && idle > 0.5 ? 0.05 * Math.sin(T_ * 0.71 + id * 3) + 0.03 * Math.sin(T_ * 1.93 + id) : 0;
  set(
    p.head,
    -r * 0.14 - cr * 0.4 - (o.glide ? 0.55 : 0) + (o.nod || 0) - 0.02 * w * Math.abs(s) + ex * 0.6 - br * 0.25,
    lk - s * 0.06 * w - turn * 0.2 + ex,
    -(cp * idle * 0.03 - tilt * 0.55) + lk * 0.05
  );
  if (p.queue)
    set(
      p.queue,
      0.1 + sp * 0.28 + (o.glide ? 0.6 : 0) + Math.abs(c) * 0.1 * w + air * 0.4 - (o.nod || 0) * 0.8,
      0,
      Math.sin(ph - 0.5) * 0.12 * w - lk * 0.1
    );
  if (!near || !p.chest) return;
  // ---- 以下只有近看才算：呼吸、手腕、手指、辮尾、衣襬、袖口
  const bz = 1 + 0.016 * bs * (1 + r);
  p.chest.scale.set(1 + (bz - 1) * 0.7, 1, bz);
  for (const q of ['L', 'R']) {
    const a = p['arm' + q];
    a.position.y = a.userData.rest.y + 0.0028 * bs;
    const f = p['fore' + q],
      h = p['hand' + q],
      m = q === 'L' ? 1 : -1,
      raise = -(a.rotation.x + f.rotation.x); // 前臂抬多高
    if (!o.still) set(h, 0.1 * w * Math.sin(ph - 0.9) * m + clamp(raise - 0.4, 0, 1) * 0.16 - 0.04 * idle, 0, m * (0.03 * idle - 0.12 * r));
    else set(h, 0, 0, 0);
    const u = p['cuf' + q];
    if (u && p.wide) {
      // 寬袖口：手抬起來時往地面垂，走路時慢半拍
      const d = 0.03 * p.wide,
        e = u.userData.rest,
        v = (u.userData.v = lerp(u.userData.v || 0, raise, 0.16));
      u.position.set(e.x, e.y + d * (1 - Math.cos(raise)), e.z + d * Math.sin(raise) - (raise - v) * 0.05 * p.wide);
    }
  }
  if (!o.still) {
    grip(p, 'L', o.gripL ?? gL);
    grip(p, 'R', o.gripR ?? gR);
  }
  if (p.tail) set(p.tail, 0.06 + sp * 0.16 + Math.abs(Math.sin(ph - 0.9)) * 0.1 * w + gl * 0.3, 0, Math.sin(ph - 1.15) * 0.16 * w - lk * 0.06);
  if (p.skF) {
    // 前襬被抬起的腿頂出去、後襬被往後的腿帶走，停下來會晃一下
    const f = Math.min(p.legL.rotation.x, p.legR.rotation.x),
      b = Math.max(p.legL.rotation.x + p.shinL.rotation.x * 0.45, p.legR.rotation.x + p.shinR.rotation.x * 0.45),
      j = p.robe ? 0.86 : 0.62,
      n = 0.02 * Math.sin(T_ * 1.3 + id) + 0.012 * Math.sin(T_ * 2.9 + id * 2);
    set(p.skF, Math.min(0.05, f * j) + n - air * 0.25, 0, -s * 0.05 * w);
    set(p.skB, Math.max(-0.04, b * j * 0.9) + n + sp * 0.05 + air * 0.4 + gl * 0.3, 0, -s * 0.05 * w);
  }
}
export const rollPose = (p, q) => {
  const k = Math.sin(clamp(q * 1.08) * Math.PI),
    S = (b, x, z = 0) => {
      b.rotation.x = lerp(b.rotation.x, x * k, 0.5);
      b.rotation.y *= 0.5;
      b.rotation.z = lerp(b.rotation.z, z * k, 0.5);
    };
  S(p.legL, -2.05, 0.05);
  S(p.legR, -1.9, -0.05);
  S(p.shinL, 2.25);
  S(p.shinR, 2.15);
  S(p.armL, -1.35, -0.15);
  S(p.armR, -1.35, 0.15);
  S(p.foreL, -1.2);
  S(p.foreR, -1.2);
  S(p.torso, 0.75);
  S(p.head, 0.65);
  if (p.queue) S(p.queue, -0.5);
  if (p.tail) {
    S(p.tail, -0.4);
    S(p.skF, -1.55);
    S(p.skB, -0.7);
    S(p.footL, 0.5);
    S(p.footR, 0.5);
    S(p.hip, 0);
    grip(p, 'L', 0.8 * k);
    grip(p, 'R', 0.8 * k);
  }
  p.hip.position.y = lerp(p.hip.position.y, p.hip.userData.rest.y - 0.24 * k, 0.5);
};
// ---- 人物
export let lodK = 1;
export const setLodScale = k => (lodK = k);
// ---- 站姿：指定手要放的位置（胸腔座標，公尺），上臂與前臂用兩段式反向運動學自己彎過去
const ikH = V3(),
  ik1 = V3(),
  ik2 = V3(),
  ik3 = V3(),
  ikE = V3(),
  ikF = V3(),
  ikA = new T.Quaternion(),
  ikB = new T.Quaternion(),
  ikC = new T.Quaternion();
// exact：把張開手臂的模型收回身側的那根 _in 骨頭也算進去，手才會真的到 T_。
// 原本的站姿是在沒算進去的情況下用眼睛調的，所以預設維持舊算法。twist 是前臂繞著自己轉（掌心朝上）
export function reach(p, u, s, T_, pole, k, exact = false, twist = 0) {
  const a = p['arm' + s],
    f = p['fore' + s],
    m = s === 'L' ? -1 : 1,
    n = exact ? p['arm' + s + '_in'].quaternion : null,
    e0 = ikF.copy(f.position),
    h0 = ikH.set((u.hand[0] - u.fore[0]) * m, u.hand[1] - u.fore[1], u.hand[2] - u.fore[2]),
    A = e0.length(),
    B = h0.length(),
    d = ik1.set(T_[0] - a.position.x, T_[1] - a.position.y, T_[2] - a.position.z),
    D = clamp(d.length(), 0.09, (A + B) * 0.985);
  if (n) e0.applyQuaternion(n);
  d.normalize();
  const c = clamp((A * A + D * D - B * B) / (2 * A * D), -1, 1),
    q = ik2.set(pole[0], pole[1], pole[2]);
  q.addScaledVector(d, -q.dot(d)).normalize();
  ikE
    .copy(d)
    .multiplyScalar(A * c)
    .addScaledVector(q, A * Math.sqrt(1 - c * c));
  ikA.setFromUnitVectors(e0.normalize(), ik2.copy(ikE).normalize());
  const w = ik3.copy(d).multiplyScalar(D).sub(ikE).normalize().applyQuaternion(ikB.copy(ikA).invert());
  if (n) w.applyQuaternion(ikB.copy(n).invert());
  ikB.setFromUnitVectors(h0.normalize(), w);
  if (twist) ikB.multiply(ikC.setFromAxisAngle(h0, twist));
  a.quaternion.slerp(ikA, k);
  f.quaternion.slerp(ikB, k);
}
// 手掌：tw 繞著手的長軸轉（正的往掌心朝上），ex 手背往上翹。自己記住目前的角度，不受 animHuman 每幀歸零影響
export function palm(p, s, tw, ex, k = 0.2) {
  const h = p['hand' + s],
    f = p['fgr' + s];
  if (!h || !f?.userData.ax) return;
  const u = h.userData,
    m = s === 'L' ? -1 : 1;
  if (!tw && !ex && Math.abs(u.tw || 0) + Math.abs(u.ex || 0) < 0.004) return; // 已經放回去了，讓別的動作接手
  u.tw = lerp(u.tw || 0, tw, k);
  u.ex = lerp(u.ex || 0, ex, k);
  h.quaternion.setFromAxisAngle(ik1.copy(f.position).normalize(), m * u.tw).multiply(ikC.setFromAxisAngle(f.userData.ax, -u.ex));
}
export const T1 = [0, 0, 0],
  T2 = [0, 0, 0];
