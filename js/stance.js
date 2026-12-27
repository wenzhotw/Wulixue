// 站姿以外的動作：坐著、指遠處、抬手遮光，以及各人自己的小習慣。每個人的設定可以用 addStance() 再加
import {V3, clamp, lerp, sm} from './core.js';
import {grip, palm, reach} from './anim.js';
/** 另外加進來的站姿（npc.js 的 STANCE 找不到就看這裡） */
export const MORE = {};
export const addStance = o => Object.assign(MORE, o);
/**
 * 說話的手勢：一句話抬一次手，停一下再放回原來的地方。手肘靠著身體、前臂往外打開。
 * x 往外、y 高低、z 往前（胸腔座標，公尺）；w 幅度、v 每秒幾句、hi 一句裡手舉著的比例、
 * up 掌心朝上的程度（0 朝側面、1 朝上）、b 每句點幾下。每個人在站姿裡用 say 改自己的習慣
 */
export const SAY = {x: 0.235, y: 0.055, z: 0.225, w: 0.02, v: 0.24, hi: 0.58, up: 0.6, b: 3};
const sayT = [0, 0, 0],
  sayP = [0, -1, -0.3];
/** 回傳這隻手現在有多少在比劃（0–1），剩下的由原本的站姿接手 */
export function speak(n, s, t, q, k) {
  const S = n.say || (n.say = {...SAY, ...n.st.say}),
    p = n.p,
    m = s === 'L' ? 1 : -1,
    on = n.talk && !n.point && !n.sh,
    c = (t * S.v + n.y0 * 0.37 + 9) % 1,
    want = on ? sm(0, 0.14, c) * (1 - sm(S.hi, S.hi + 0.2, c)) : 0,
    e = (n.sayK = lerp(n.sayK || 0, want, clamp(0.08 + S.v * 0.35)));
  if (e < 0.012) {
    n.sayK = on ? e : 0;
    if (p.lv < 2) palm(p, s, 0, 0, 0.3);
    return 0;
  }
  // 句子中間的小拍子：往下點、往外帶，越後面越小
  const r = (c / S.hi) * S.b,
    beat = Math.sin(Math.min(r, S.b) * Math.PI * 2) * (1 - 0.45 * clamp(c / S.hi)),
    side = Math.sin(Math.floor(t * S.v + n.y0) * 2.4); // 每一句的位置略有不同
  sayT[0] = m * (S.x + S.w * (0.9 * side + 0.35 * beat)) + (q[2] < 0 ? m * 0.12 * Math.sin(Math.PI * e) : 0); // 手原本在背後的，從身側繞出來
  sayT[1] = S.y + S.w * (0.55 * side + beat);
  sayT[2] = S.z + S.w * 0.5 * Math.sin(t * S.v * 7.3);
  sayP[0] = m * 0.42;
  const tw = S.up * 1.25 + 0.12 * beat;
  reach(p, n.o.userData, s, sayT, sayP, k * e, true, -m * tw * 0.42);
  if (p.lv < 2) {
    palm(p, s, tw * 0.58 * e, (0.16 + 0.1 * beat) * e);
    grip(p, s, 0.1 - 0.06 * beat, -0.12, 0.2, 0.03);
  }
  return e;
}
const atV = V3();
/** 握著立在地上的東西（篙、杖、鋤）：a 是 root 座標，換成胸腔座標，身體晃動時手還在原處 */
export function holding(n, a, T_) {
  n.o.localToWorld(atV.set(a[0], a[1], a[2]));
  n.p.torso.worldToLocal(atV);
  atV.toArray(T_);
}
const lp3 = (o, a, k) => {
  for (let i = 0; i < 3; i++) o[i] = lerp(o[i], a[i], k);
};
const aim = [0, 0, 0];
/** 往遠處指：n.point 0–1，n.at 是相對身體正面的角度（正的偏左手邊） */
export function pointing(n, s, T_, k) {
  const a = clamp(n.at ?? (s === 'L' ? 0.5 : -0.5), -1.25, 1.25),
    m = s === 'L' ? 1 : -1,
    r = 0.4;
  aim[0] = m * 0.13 + Math.sin(a) * r;
  aim[1] = 0.29 + (n.up ?? 0.06);
  aim[2] = Math.cos(a) * r + 0.03;
  lp3(T_, aim, k);
}
/** 抬手遮光：n.shade 0–1 */
export function shading(s, T_, k) {
  const m = s === 'L' ? 1 : -1;
  lp3(T_, [m * 0.045, 0.572, 0.15], k);
}
/** 坐在石頭上：腰以下固定，上身跟著呼吸與說話動 */
export function seated(n, t) {
  const p = n.p,
    u = n.o.userData,
    sc = u.sc || 1,
    S = (b, x, y = 0, z = 0, k = 0.2) => {
      b.rotation.x = lerp(b.rotation.x, x, k);
      b.rotation.y = lerp(b.rotation.y, y, k);
      b.rotation.z = lerp(b.rotation.z, z, k);
    },
    br = Math.sin(t * 1.5 + n.y0),
    pt = n.point || 0,
    at = clamp(n.at ?? 0.5, -1.25, 1.25);
  p.hip.position.y = (n.st.sit + 0.082) / sc;
  S(p.hip, -0.06);
  S(p.legL, -1.24, 0.1, 0.15);
  S(p.legR, -1.3, -0.12, -0.17);
  S(p.shinL, 0.98);
  S(p.shinR, 1.3);
  S(p.torso, 0.17 + br * 0.012 + (n.talk ? 0.03 * Math.sin(t * 1.9) : 0), at * 0.3 * pt + 0.05 * Math.sin(t * 0.21 + 1), -0.03);
  S(p.head, -0.1 + (n.nod || 0), clamp((n.lookY || 0) * (1 - pt) + at * 0.6 * pt, -1, 1), 0.03 * Math.sin(t * 0.33));
  if (p.queue) S(p.queue, 0.12);
  if (p.lv > 1 || !p.skF) return;
  S(p.skF, -1.2); // 前襬蓋在大腿上面
  S(p.skB, 0.1);
  S(p.footL, 0.28);
  S(p.footR, 0.02);
  if (p.tail) S(p.tail, 0.1);
  p.chest.scale.set(1 + 0.01 * br, 1, 1 + 0.016 * br);
}
/** 每個人自己的小動作：回傳給 animHuman 的參數 */
export function habit(n, t, o) {
  const S = n.st,
    q = t + n.y0 * 7;
  if (S.kid) {
    // 靜不下來：蹲著瞄準一陣子，站起來晃一晃；講話時踮腳
    const c = q % 13,
      dn = n.talk ? 0 : sm(0, 0.7, c) * (1 - sm(7.6, 8.4, c));
    o.crouch = 0.72 * dn;
    o.lean = 0.1 * dn;
    o.toe = n.talk ? Math.max(0, Math.sin(q * 2.6)) : (1 - dn) * Math.max(0, Math.sin(q * 3.1)) * 0.6;
    o.look = (o.look || 0) * (1 - dn) + 0.06 * Math.sin(q * 1.3) * dn;
    o.cp = dn > 0.3 ? 0 : S.cp;
  }
  if (S.back && !n.talk) {
    // 走在前面的人常回頭看後面的人到齊了沒
    const c = q % 11,
      k = sm(4, 4.8, c) * (1 - sm(7, 7.9, c));
    o.look = lerp(o.look || 0, -1.05, k);
    o.twist = -0.42 * k;
  }
  if (S.gaze) {
    const c = q % 24,
      k = n.talk ? 0 : sm(9, 9.8, c) * (1 - sm(15, 16, c));
    n.sh = Math.max(n.shade || 0, k);
    o.look = lerp(o.look || 0, 0.12 * Math.sin(q * 0.5), n.sh);
    o.nod = lerp(o.nod || 0, -0.06, n.sh);
  }
  if (S.shy) o.nod = (o.nod || 0) + (n.talk ? 0.05 : 0.14) + 0.03 * Math.sin(q * 0.8);
  return o;
}
/** 手勢：指東西時食指伸直，遮光時手掌攤平 */
export function gesture(n, s, t, k = 0.2) {
  const p = n.p,
    S = n.st;
  if (S.free !== s) return false;
  const pt = n.point || 0,
    sh = n.sh || n.shade || 0;
  if (pt > 0.3) grip(p, s, 0.95, 0.75, k, -0.28);
  else if (sh > 0.3) grip(p, s, -0.18, -0.2, k);
  else return false;
  const h = p['hand' + s],
    m = s === 'L' ? 1 : -1;
  if (h && sh > 0.3) {
    h.rotation.x = lerp(h.rotation.x, -0.25, k);
    h.rotation.y = lerp(h.rotation.y, m * 0.9, k);
    h.rotation.z = lerp(h.rotation.z, m * 0.55, k);
  }
  return true;
}
