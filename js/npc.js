// 村民：站姿、器物、打鐵、喝茶
import {H, T, V3, angd, clamp, lerp, sm} from './core.js';
import {build, hasModel} from './build.js';
import {mats, toon} from './mat.js';
import {circle, ground, scene} from './land.js';
import {env_} from './sky.js';
import {NPCS} from './data.js';
import {shown} from './gate.js';
import {pose as beast} from './fauna.js';
import {F} from './layout.js';
import {PI, R, T1, T2, animHuman, big, grip, lodK, palm, reach} from './anim.js';
import {P} from './hero.js';
import {MORE, gesture, habit, holding, pointing, seated, shading, speak} from './stance.js';
import {buildWalkers, updateWalkers} from './walkers.js';
// 畫質低時提早換成簡單的模型
export const npcs = [];
// 打鐵師傅：右手小鎚、左手火鉗，慢舉快落；敲下去那一刻通知主迴圈噴火星、出聲
export const forge = {hit: 0, p: V3(), on: false};
const handTool = (o, P, side) => {
  const u = o.userData;
  const g = new T.Group();
  for (const [w, h, d, y, z, c] of P) {
    const q = new T.BoxGeometry(w, h, d),
      n = q.attributes.position.count,
      k = new T.Color(c),
      a = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) a.set([k.r, k.g, k.b], i * 3);
    q.setAttribute('color', new T.BufferAttribute(a, 3));
    const m = new T.Mesh(q, mats.char);
    m.position.set(0, y, z);
    m.castShadow = true;
    g.add(m);
  }
  const b = u.parts['fore' + side],
    f = u.hand,
    e = u.parts['foreR'].userData.at || u.fore;
  g.position.set((f[0] - u.fore[0]) * (side === 'L' ? -1 : 1), f[1] - u.fore[1], f[2] - u.fore[2] + 0.01);
  b.add(g);
  return g;
};
const BW = 0xa98a4c,
  WDc = 0x6b4b30;
function shape(P) {
  const V = [],
    C = [],
    I = [],
    c = new T.Color();
  const tube = (a, b, r0, r1, col, n = 7) => {
      const A = V3(...a),
        d = V3(...b).sub(A),
        L = d.length();
      d.normalize();
      const g = new T.CylinderGeometry(r1, r0, L, n, 1);
      g.applyQuaternion(new T.Quaternion().setFromUnitVectors(V3(0, 1, 0), d));
      g.translate(...A.addScaledVector(d, L / 2).toArray());
      put_(g, col);
    },
    put_ = (g, col) => {
      const o = V.length / 3,
        q = g.attributes.position,
        ix = g.index;
      c.set(col);
      for (let i = 0; i < q.count; i++) {
        V.push(q.getX(i), q.getY(i), q.getZ(i));
        C.push(c.r, c.g, c.b);
      }
      for (let i = 0; i < ix.count; i++) I.push(o + ix.getX(i));
    };
  P({
    tube,
    mesh: put_,
    box: (x, y, z, w, h, d, col, rx = 0) => {
      const g = new T.BoxGeometry(w, h, d);
      g.rotateX(rx);
      g.translate(x, y, z);
      put_(g, col);
    },
    weave: (pts, x, y, z, col, n = 14) => {
      /* 竹編：經緯相間的深淺 */ const pr = [];
      pts.forEach((q, j) => {
        if (j) {
          const a = pts[j - 1],
            L = Math.max(1, Math.round(Math.hypot(q[0] - a[0], q[1] - a[1]) / 0.022));
          for (let k = 1; k < L; k++) pr.push([lerp(a[0], q[0], k / L), lerp(a[1], q[1], k / L)]);
        }
        pr.push(q);
      });
      const o = V.length / 3;
      c.set(col);
      pr.forEach(([r, h], j) => {
        for (let i = 0; i <= n; i++) {
          const t = (i / n) * PI * 2,
            k = (i + j) & 1 ? 0.72 : 1.06;
          V.push(x + Math.cos(t) * r, y + h, z + Math.sin(t) * r);
          C.push(c.r * k, c.g * k, c.b * k);
        }
      });
      for (let j = 0; j < pr.length - 1; j++)
        for (let i = 0; i < n; i++) {
          const q = o + j * (n + 1) + i;
          I.push(q, q + n + 1, q + 1, q + 1, q + n + 1, q + n + 2);
        }
    },
    lathe: (pts, x, y, z, col, n = 12, rx = 0) => {
      const g = new T.LatheGeometry(
        pts.map(q => new T.Vector2(...q)),
        n
      );
      g.rotateX(rx);
      g.translate(x, y, z);
      put_(g, col);
    }
  });
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(V, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(C, 3));
  g.setIndex(I);
  g.computeVertexNormals();
  const m = new T.Mesh(g, toon({side: T.DoubleSide}, {brush: 1, key: 'load', live: 1}));
  m.castShadow = true;
  return m;
}
// root：立在地上的（篙、杖、鋤）；torso：拿在身前的
const STANCE = {
  ferryman: {
    cp: -1,
    hold: 'R',
    at: {R: [-0.27, 1.1, 0.17]}, // 握在篙上
    say: {v: 0.17, w: 0.014, up: 0.35, hi: 0.5, b: 2},
    R: [-0.27, 0.2, 0.17],
    rp: [-1, -0.6, -0.2],
    L: [0.205, 0.02, 0.035],
    lp: [1, 0.1, -0.5],
    root: q => {
      q.tube([-0.27, 0, 0.17], [-0.27, 3.05, 0.17], 0.021, 0.015, BW, 8);
      for (let i = 1; i < 9; i++) q.tube([-0.27, i * 0.34, 0.17], [-0.27, i * 0.34 + 0.012, 0.17], 0.0225, 0.0225, 0x86692f, 8);
    }
  },
  elder: {
    cp: 1,
    hold: 'R',
    at: {R: [-0.214, 0.878, 0.202]}, // 杖頭
    say: {v: 0.15, w: 0.012, up: 0.8, hi: 0.6, b: 2, y: 0.035}, // 慢慢講
    R: [-0.215, -0.03, 0.2],
    rp: [-1, -0.4, -0.6],
    L: [0.045, 0.02, -0.175],
    lp: [1, -0.2, -0.7],
    lean: 0.05,
    root: q => {
      q.tube([-0.215, 0, 0.215], [-0.215, 0.88, 0.2], 0.012, 0.016, WDc, 7);
      q.tube([-0.245, 0.885, 0.2], [-0.18, 0.895, 0.2], 0.017, 0.013, WDc, 7);
    }
  },
  merchant: {
    cp: -1,
    say: {x: 0.29, y: 0.1, w: 0.036, v: 0.3, up: 1, hi: 0.66, b: 4}, // 做生意的，手勢大
    exact: 'L',
    up: {L: 1.1},
    L: [0.05, 0.034, 0.205], // 從下面托著算盤，手掌貼著盤底
    lp: [1, -0.7, -0.1],
    gL: 0.1,
    gR: 0.4,
    R: [-0.055, 0.12, 0.25],
    rp: [-1, -0.6, 0],
    tap: 1,
    torso: q => {
      const y = 0.085,
        z = 0.255,
        r = -0.95;
      for (const e of [-1, 1]) {
        q.box(0, y + e * 0.04, z - e * 0.052, 0.225, 0.013, 0.013, WDc, r);
        q.box(e * 0.108, y, z, 0.013, 0.135, 0.013, WDc, r);
      }
      q.box(0, y + 0.014, z - 0.018, 0.215, 0.008, 0.01, WDc, r);
      for (let i = 0; i < 9; i++) {
        const x = -0.088 + i * 0.022;
        q.box(x, y, z, 0.004, 0.12, 0.004, 0xb8a47c, r);
        for (const t of [0.03, -0.004, -0.014, -0.024, i % 3 ? -0.034 : 0.006]) q.box(x, y + t * 0.62, z - t * 0.8, 0.017, 0.009, 0.011, 0x3a2620, r);
      }
    }
  },
  keeper: {
    cp: 0,
    say: {v: 0.16, w: 0.011, up: 0.5, x: 0.2, y: 0.065, hi: 0.5, b: 2},
    gL: 0.5,
    gR: 0.5,
    L: [0.068, 0.11, 0.205],
    lp: [1, -0.55, -0.1],
    R: [-0.068, 0.11, 0.205],
    rp: [-1, -0.55, -0.1]
  },
  farmer: {
    cp: 1,
    hold: 'LR',
    at: {R: [-0.02, 1.055, 0.243], L: [0.022, 1.02, 0.246]}, // 兩手疊在鋤柄上
    R: [-0.022, 0.155, 0.235],
    rp: [-1, -0.5, 0],
    L: [0.028, 0.125, 0.24],
    lp: [1, -0.5, 0],
    lean: 0.07,
    root: q => {
      q.tube([0, 0.02, 0.3], [0, 1.1, 0.245], 0.016, 0.014, BW, 7);
      q.box(0, 0.035, 0.235, 0.16, 0.022, 0.2, 0x4a4844, 0.1);
      q.box(0, 0.05, 0.31, 0.05, 0.07, 0.05, 0x4a4844);
    }
  },
  dyer: {
    cp: -1,
    hold: 'LR',
    R: [-0.125, 0.075, 0.235],
    rp: [-1, -0.5, -0.1],
    L: [0.125, 0.075, 0.235],
    lp: [1, -0.5, -0.1],
    wring: 1,
    torso: q => {
      for (let i = 0; i < 9; i++) {
        const a = -0.12 + i * 0.0267,
          b = a + 0.0267,
          y = x => 0.072 - 0.03 * Math.cos((x / 0.12) * 1.5);
        q.tube([a, y(a), 0.245], [b, y(b), 0.245], 0.024 + 0.004 * (i % 2), 0.024 + 0.004 * ((i + 1) % 2), i % 2 ? 0x2f5590 : 0x3f6aa8, 8);
      }
      for (const e of [-1, 1]) q.tube([e * 0.135, 0.07, 0.245], [e * 0.155, -0.12, 0.235], 0.022, 0.036, 0x3a629c, 8);
    }
  },
  teawoman: {
    cp: 1,
    say: {v: 0.34, w: 0.028, up: 0.75, hi: 0.55, b: 4, y: 0.08},
    head: q => {
      /* 鬢邊兩朵玉蘭花 */ for (const [x, y, z, a] of [
        [0.089, 0.148, 0.042, 0.3],
        [0.088, 0.126, 0.056, -0.5]
      ]) {
        for (let i = 0; i < 5; i++) {
          const t = i * 1.2566 + a,
            o = 0.013,
            cy = Math.sin(t) * o,
            cz = Math.cos(t) * o;
          q.tube([x, y, z], [x + 0.013, y + cy, z + cz], 0.004, 0.0078, 0xfaf4e2, 6);
          q.tube([x + 0.013, y + cy, z + cz], [x + 0.024, y + cy * 1.75 + 0.004, z + cz * 1.75], 0.0078, 0.0012, 0xfffbef, 6);
        }
        q.tube([x - 0.004, y, z], [x + 0.004, y, z], 0.0045, 0.004, 0x6f8f4a, 5);
      }
    },
    L: [0.15, 0.035, 0.195],
    lp: [1, -0.6, -0.2],
    R: [-0.075, 0.085, 0.245],
    rp: [-1, -0.6, 0],
    pick: 1,
    torso: q => {
      q.weave(
        [
          [0, 0],
          [0.17, 0],
          [0.195, 0.035],
          [0.185, 0.035],
          [0.165, 0.01],
          [0, 0.01]
        ],
        0,
        0.005,
        0.265,
        0xc79a55,
        22
      );
      q.lathe(
        [
          [0, 0.03],
          [0.09, 0.026],
          [0.155, 0.01]
        ],
        0,
        0.005,
        0.265,
        0x5d8a3c,
        11
      );
    }
  },
  guide: {
    cp: -1,
    say: {v: 0.36, w: 0.026, up: 0.55, hi: 0.6, b: 4}, // 嘴快
    exact: 'L',
    L: [0.251, -0.105, 0.083], // 提著魚簍的繩
    lp: [1, -0.2, -0.8],
    R: [-0.2, 0.02, 0.035],
    rp: [-1, 0.1, -0.5],
    torso: q => {
      q.tube([0.25, -0.092, 0.083], [0.258, -0.17, 0.083], 0.006, 0.006, BW, 5);
      q.weave(
        [
          [0, -0.24],
          [0.075, -0.24],
          [0.095, -0.17],
          [0.085, -0.07],
          [0.045, -0.02],
          [0.055, 0],
          [0.045, 0],
          [0.035, -0.02]
        ],
        0.268,
        -0.16,
        0.083,
        0xc49a55,
        16
      );
    }
  }
};
function stand(o, id) {
  const S = STANCE[id] || MORE[id];
  if (!S) return null;
  const u = o.userData,
    props = [];
  if (S.root) {
    const m = shape(S.root);
    o.add(m);
    props.push(m);
  }
  if (S.torso) {
    const m = shape(S.torso);
    u.parts.torso.add(m);
    props.push(m);
  }
  if (S.head) u.parts.head.add(shape(S.head));
  return {...S, props};
}
// 渡伯撐船時放下岸上那支篙，手由撐篙動作接管
export function poling(on) {
  const n = npcs.find(n => n.id === 'ferryman');
  if (n && n.pz !== on) {
    n.pz = on;
    n.st?.props.forEach(m => (m.visible = !on));
  }
}
function hold(n, t) {
  const S = n.st,
    p = n.p,
    u = n.o.userData,
    k = 0.22,
    b = Math.sin(t * 1.7 + n.y0 * 5) * 0.004,
    g = S.hold === 'LR' ? '' : S.hold === 'R' ? 'L' : 'R'; // 說話時用來比劃的那隻手
  for (const s of ['L', 'R']) {
    const q = S[s],
      T_ = s === 'L' ? T1 : T2,
      m = s === 'L' ? 1 : -1,
      e = g === s ? speak(n, s, t, q, k) : 0;
    if (e > 0.97) continue;
    T_[0] = q[0];
    T_[1] = q[1] + b;
    T_[2] = q[2];
    if (S.tap && s === 'R') {
      const c = (t * 2.2) % 6;
      T_[0] = lerp(-0.115, -0.03, (Math.floor(c) * 0.37) % 1);
      T_[1] += c < 4 ? 0.018 * Math.abs(Math.sin(c * PI)) : 0.05;
    }
    if (S.pick && s === 'R') {
      const c = (t * 0.55) % 1;
      T_[0] += 0.075 * Math.sin(c * 6.28);
      T_[1] += 0.03 * Math.max(0, Math.sin(c * 6.28 * 2));
      T_[2] += 0.03 * Math.cos(c * 6.28);
    }
    if (S.wring) {
      const c = Math.max(0, Math.sin(t * 1.5));
      T_[1] += m * 0.016 * c;
    }
    const at = S.at?.[s];
    if (at) holding(n, at, T_);
    if (S.free === s && n.point) pointing(n, s, T_, n.point);
    if (S.free === s && n.sh) shading(s, T_, n.sh);
    const up = S.up?.[s] || 0; // 掌心朝上，從下面托著東西
    reach(p, u, s, T_, s === 'L' ? S.lp : S.rp, k * (1 - e), !!at || !!S.exact?.includes(s), -m * up * 0.42);
    if (u.lv > 1 || e > 0.3 || gesture(n, s, t)) continue;
    if (up) palm(p, s, up * 0.58, S.ex || 0);
    // 拿著東西的手握緊，空著的手自然微彎
    grip(p, s, S.hold?.includes(s) ? 1 : (S['g' + s] ?? 0.3), undefined, 0.2);
  }
}
function mkHammer(o) {
  const tool = (P, s) => handTool(o, P, s);
  tool(
    [
      [0.022, 0.022, 0.36, 0, 0.1, 0x8a6a46],
      [0.055, 0.12, 0.055, 0, 0.27, 0x55524e]
    ],
    'R'
  ).rotation.x = 1.15;
  tool(
    [
      [0.014, 0.014, 0.44, 0.012, 0.18, 0x4a4744],
      [0.014, 0.014, 0.44, -0.012, 0.18, 0x4a4744],
      [0.03, 0.02, 0.1, 0, 0.44, 0xff8a35]
    ],
    'L'
  ).rotation.x = 1.22;
  return true;
}
// 坐在椅條上喝茶
function sitting(n, t) {
  const p = n.p,
    sc = n.o.userData.sc || 1,
    c = (t * 0.11 + n.y0) % 1,
    u = sm(0.1, 0.16, c) * (1 - sm(0.24, 0.31, c)),
    br = Math.sin(t * 1.6 + n.y0 * 3) * 0.02,
    S = (b, x, y = 0, z = 0) => b.rotation.set(x, y, z);
  p.hip.position.y = 0.545 / sc;
  S(p.legL, -1.42, 0, 0.1);
  S(p.legR, -1.42, 0, -0.1);
  S(p.shinL, 1.4);
  S(p.shinR, 1.4);
  S(p.torso, 0.1 + br, Math.sin(t * 0.31 + n.y0) * 0.08);
  S(p.head, 0.06 - u * 0.14, Math.sin(t * 0.23 + n.y0 * 2) * 0.45);
  S(p.armL, -0.62, 0, 0.1);
  S(p.foreL, -0.88, 0, -0.25);
  S(p.armR, -0.66 - u * 0.42, 0, -0.1);
  S(p.foreR, -0.82 - u * 1.05, 0, 0.22 + u * 0.18);
  if (p.skF) {
    S(p.skF, -1.12); // 前襬搭在大腿上
    S(p.skB, -0.12);
    S(p.footL, 0.02);
    S(p.footR, 0.02);
    grip(p, 'R', 0.8, 0.9, 1);
    grip(p, 'L', 0.35, 0.2, 1);
  }
}
function hammer(n, t, dt) {
  const p = n.p,
    day = env_.t > 6 && env_.t < 17.6;
  forge.on = day;
  const c = (t * 0.86) % 1,
    rest = (t * 0.86) % 9 > 7 || !day,
    k = 1 - Math.exp(-dt * (c > 0.62 && c < 0.8 ? 34 : 12)),
    up = rest ? 0.25 : c < 0.62 ? sm(0, 0.55, c) : c < 0.72 ? 1 - sm(0.62, 0.71, c) : 0,
    S = (b, x, y = 0, z = 0, q = k) => {
      b.rotation.x = lerp(b.rotation.x, x, q);
      b.rotation.y = lerp(b.rotation.y, y, q);
      b.rotation.z = lerp(b.rotation.z, z, q);
    };
  S(p.armR, -0.62 - up * 1.35, -0.12, 0.1);
  S(p.foreR, -0.55 - up * 1.05);
  S(p.armL, -0.62, 0.1, 0.06);
  S(p.foreL, -0.62, 0, 0.12);
  S(p.torso, 0.24 - up * 0.16, -0.1 + up * 0.22);
  S(p.head, 0.24 - up * 0.08, 0.05);
  S(p.legL, -0.16, 0, 0.1);
  S(p.legR, 0.1, 0, -0.1);
  S(p.shinL, 0.18);
  S(p.shinR, 0.12);
  if (p.footL) {
    S(p.footL, -0.02);
    S(p.footR, -0.22);
    grip(p, 'L', 1);
    grip(p, 'R', 1);
  }
  if (!rest && n.c0 < 0.7 && c >= 0.7) forge.hit = 1;
  n.c0 = c;
}
export function buildNPC() {
  for (const id in NPCS) {
    const d = NPCS[id];
    if (!shown(d)) continue;
    const o = build(hasModel(d.m || id) ? d.m || id : d.alt, undefined, d.c);
    if (d.s && !hasModel(d.m || id)) o.scale.setScalar((o.userData.sc || 1) * d.s); // 替代的模型才需要縮放
    big(o);
    o.position.set(d.x, ground(d.x, d.z), d.z);
    o.rotation.y = d.face;
    scene.add(o);
    npcs.push({id, d, o, p: o.userData.parts, talk: 0, y0: d.face, smith: id === 'smith' && mkHammer(o), st: stand(o, id)});
  }
  for (const [k, g, x, z, f, c] of [
    ['merchant', 'village', -63, -172, 2.2, '#6f7f8a'],
    ['farmer', 'village', -104, -176, 1.1, '#7d8f9a'],
    ['teawoman', 0, -66, 256, 2, '#b58f8a'],
    ['farmer', 0, -236, -62, 2.8, '#8a7a66'],
    ['dyer', 'market', -47, -31, 0.6, '#8c6f7a'],
    ['farmer', 0, -270, -116, 0.3, '#6f86a0'],
    ['elder', 'temple', 268, 54, -2, '#6d7466'],
    ['teawoman', 0, 204, 280, 0.7, '#8fa7a0']
  ]) {
    const o = build(k, undefined, c),
      p = g ? F(g)(x, z, f) : [x, z, f];
    big(o);
    o.position.set(p[0], ground(p[0], p[1]), p[1]);
    o.rotation.y = p[2];
    o.scale.setScalar((o.userData.sc || 1) * (0.95 + R() * 0.08));
    scene.add(o);
    npcs.push({
      id: null,
      o,
      p: o.userData.parts,
      talk: 0,
      y0: p[2],
      work: k === 'farmer' || k === 'teawoman',
      st: k === 'farmer' || k === 'teawoman' ? null : stand(o, k === 'merchant' ? 'keeper' : k)
    });
  }
  for (const [k, x, z, r, lx, lz, f, c] of [
    ['farmer', -94, -14.2, 0.2, -0.22, 0.84, PI, '#7f8a78'],
    ['merchant', -94, -14.2, 0.2, 0.24, -0.84, 0, '#6f7a8c'],
    ['farmer', -89.2, -14.6, 1.7, 0.1, 0.84, PI, '#9a7f66']
  ]) {
    const o = build(k, undefined, c),
      X = x + lx * Math.cos(r) + lz * Math.sin(r),
      Z = z - lx * Math.sin(r) + lz * Math.cos(r);
    big(o);
    o.position.set(X, H(x, z), Z);
    o.rotation.y = r + f;
    scene.add(o);
    handTool(o, [[0.05, 0.045, 0.05, 0.03, 0.015, 0xece7d8]], 'R');
    npcs.push({id: null, o, p: o.userData.parts, talk: 0, y0: r + f, sit: true});
  }
  for (const [x, z, f] of [
    [-250, -46, 1],
    [-224, -38, 2.6],
    [-376, -18, 0.4]
  ]) {
    const o = build('buffalo');
    circle(x, z, 0.95, 1.6);
    o.position.set(x, H(x, z), z);
    o.rotation.y = f;
    scene.add(o);
    npcs.push({id: null, o, p: o.userData.parts, buf: true, y0: f, talk: 0});
  }
  buildWalkers();
}
/** 讓某位村民走（或跑）到指定的位置再站好；v 是每秒幾公尺 */
export function walkTo(id, x, z, face, v = 1.5) {
  const n = npcs.find(n => n.id === id);
  if (!n) return;
  n.home ||= [n.o.position.x, n.o.position.z, n.y0];
  n.go = {x, z, face, v};
}
/** 不演了：玩家看不到的時候直接回原位，看得到就走回去 */
export function goHome(id, now) {
  const n = npcs.find(n => n.id === id);
  if (!n?.home) return;
  const [x, z, f] = n.home;
  if (now) {
    n.go = null;
    n.o.position.set(x, ground(x, z), z);
    n.o.rotation.y = n.y0 = f;
  } else n.go = {x, z, face: f, v: 1.4};
}
function going(n, dt) {
  const g = n.go,
    q = n.o.position,
    dx = g.x - q.x,
    dz = g.z - q.z,
    D = Math.hypot(dx, dz),
    k = Math.min(D, g.v * dt),
    run = g.v > 2.6;
  if (D < 0.06) {
    n.y0 = g.face;
    n.go = null;
    return;
  }
  q.x += (dx / D) * k;
  q.z += (dz / D) * k;
  q.y = ground(q.x, q.z);
  n.o.rotation.y += angd(n.o.rotation.y, Math.atan2(dx, dz)) * Math.min(1, dt * 9);
  n.ph = (n.ph || 0) + (k * (run ? 2.6 : 3.4)) / (n.o.scale.y || 1);
  animHuman(n.p, n.ph, run ? 1.7 : 0.8, {id: n.y0});
}
export function updateNPC(dt, t) {
  updateWalkers(dt, t);
  for (const n of npcs) {
    const dx = P.pos.x - n.o.position.x,
      dz = P.pos.z - n.o.position.z,
      d = Math.hypot(dx, dz);
    n.o.visible = d < 150;
    const U_ = n.o.userData;
    if (U_.setLod && !n.buf) U_.setLod(d < 8.5 * lodK ? 0 : d < 22 * lodK ? 1 : 2);
    if (d > 60) continue;
    if (U_.face && U_.lv === 0) U_.face(t, n.talk);
    if (n.buf) {
      U_.setLod(d < 16 * lodK ? 0 : d < 40 * lodK ? 1 : 2);
      beast(n.o, {
        v: 0,
        ph: 0,
        t,
        id: n.y0 * 5,
        sl: 0,
        eat: Math.sin(t * 0.13 + n.y0 * 4) > -0.3 ? 1 : 0,
        look: Math.sin(t * 0.35 + n.y0) * 0.4,
        al: 0,
        dt
      });
      continue;
    }
    if (n.go) {
      going(n, dt);
      continue;
    }
    if (n.sit) {
      sitting(n, t);
      continue;
    }
    if (n.smith && !n.talk) {
      n.o.rotation.y += angd(n.o.rotation.y, n.y0) * 0.08;
      hammer(n, t, dt);
      continue;
    }
    const look = d < 7 && n.id ? clamp(angd(n.o.rotation.y, Math.atan2(dx, dz)), -1.1, 1.1) : Math.sin(t * 0.4 + n.y0 * 3) * 0.3;
    if (n.talk) n.o.rotation.y += angd(n.o.rotation.y, Math.atan2(dx, dz)) * 0.1;
    else n.o.rotation.y += angd(n.o.rotation.y, n.y0) * 0.03;
    const S = n.pz ? null : n.st;
    if (S?.sit) {
      n.lookY = look;
      seated(n, t);
      hold(n, t);
      continue;
    }
    const o_ = {
      id: n.y0 * 5 + n.o.position.x,
      look,
      still: S,
      cp: S ? S.cp : n.work ? 0 : n.y0 > 0 ? 1 : -1,
      lean: S?.lean,
      nod: S && !n.talk && (S.tap || S.pick || S.wring) && !(d < 6) ? 0.22 : n.talk ? 0.045 * Math.max(0, Math.sin(t * 2.1 + n.y0)) : 0, // 說話時偶爾點頭
      crouch: n.work ? 0.45 + 0.12 * Math.sin(t * 1.6 + n.y0) : 0,
      gest: n.talk ? 1 : n.work ? 0.6 + 0.4 * Math.sin(t * 2.2) : 0,
      gripL: n.pz ? 1 : undefined, // 撐船時兩手握篙
      gripR: n.pz ? 1 : undefined
    };
    animHuman(n.p, 0, 0, S ? habit(n, t, o_) : o_);
    if (S) hold(n, t);
  }
}
