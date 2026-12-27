// 植物的造型：姑婆芋、月桃、五節芒，以及林下與林緣的山棕、闊葉灌木、華八仙、垂藤
// 全部在載入時算出來，不佔下載量；輸出成 leaf.js 的 soup，近景幾何與遠景替身共用
import {T, V3, clamp, lerp, rng} from './core.js';
import {CELL, WHITE, silverUV} from './leaf.js';
const U1 = V3(0, 1, 0),
  c1 = new T.Color(),
  c2 = new T.Color(),
  mk = () => ({V: [], C: [], Nn: [], I: [], T: []}),
  out = G => {
    const n = G.V.length / 3,
      u = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) u.set(G.T.length ? [G.T[i * 2], G.T[i * 2 + 1]] : WHITE, i * 2);
    return {p: Float32Array.from(G.V), n: Float32Array.from(G.Nn), c: Float32Array.from(G.C), u, b: new Float32Array(n), i: G.I};
  };
// ---- 一、林下的闊葉草本：姑婆芋（大心形葉）、月桃（兩列長葉，春天垂著一串白花黃唇）
// 葉片：P 起點、d 伸展方向、sd 葉面橫向、外形 [沿長度, 半寬]、fold 兩側上翹、droop 末端下垂
function blade(G, P, d, sd, L, W, sh, fold, droop, ca, cb, rib = 1.25) {
  const o = G.V.length / 3,
    up = V3().crossVectors(sd, d).normalize();
  if (up.y < 0) up.negate();
  const nm = up.clone().multiplyScalar(0.75).addScaledVector(U1, 0.45).normalize();
  c1.set(ca);
  c2.set(cb);
  sh.forEach(([u, w]) => {
    for (const e of [-1, 0, 1]) {
      const x = e * w * W,
        q = P.clone()
          .addScaledVector(d, u * L)
          .addScaledVector(sd, x)
          .addScaledVector(up, Math.abs(e) * fold * W * (w > 0 ? 1 : 0));
      q.y -= droop * L * Math.max(0, u) ** 2;
      G.V.push(q.x, q.y, q.z);
      const k = e ? 0.88 + 0.16 * u : rib,
        c = c1.clone().lerp(c2, clamp(u));
      G.C.push(c.r * k, c.g * k, c.b * k);
      const n = nm
        .clone()
        .addScaledVector(sd, -e * 0.35)
        .addScaledVector(d, u * 0.25)
        .normalize();
      G.Nn.push(n.x, n.y, n.z);
    }
  });
  for (let i = 0; i < sh.length - 1; i++)
    for (let e = 0; e < 2; e++) {
      const a = o + i * 3 + e;
      G.I.push(a, a + 3, a + 1, a + 1, a + 3, a + 4);
    }
}
// 葉脈：中肋一條、側脈數對
function vein(G, P, d, sd, L, W, sh, fold, droop, col, pairs) {
  const up = V3().crossVectors(sd, d).normalize();
  if (up.y < 0) up.negate();
  const at = (u, e) => {
    let w = 0;
    for (let i = 1; i < sh.length; i++)
      if (u <= sh[i][0]) {
        const a = sh[i - 1],
          b = sh[i];
        w = lerp(a[1], b[1], clamp((u - a[0]) / (b[0] - a[0])));
        break;
      }
    const x = e * w * W,
      q = P.clone()
        .addScaledVector(d, u * L)
        .addScaledVector(sd, x)
        .addScaledVector(up, Math.abs(e) * fold * W + 0.004);
    q.y -= droop * L * Math.max(0, u) ** 2;
    return q;
  };
  c1.set(col);
  const nm = up.clone().multiplyScalar(0.7).addScaledVector(U1, 0.6).normalize(),
    line = (p, r0, r1, ax) => {
      const o = G.V.length / 3;
      p.forEach((q, i) => {
        const r = lerp(r0, r1, i / (p.length - 1));
        for (const e of [-1, 1]) {
          G.V.push(q.x + ax.x * e * r, q.y + ax.y * e * r, q.z + ax.z * e * r);
          G.C.push(c1.r, c1.g, c1.b);
          G.Nn.push(nm.x, nm.y, nm.z);
        }
        if (i) {
          const a = o + (i - 1) * 2;
          G.I.push(a, a + 2, a + 1, a + 1, a + 2, a + 3);
        }
      });
    };
  line(
    [-0.05, 0.15, 0.4, 0.65, 0.92].map(u => at(u, 0)),
    (0.01 * W) / 0.2,
    0.003,
    sd
  );
  for (let k = 0; k < pairs; k++) {
    const u = -0.02 + (0.72 * k) / pairs;
    for (const e of [-1, 1])
      line([at(u, 0), at(Math.min(0.95, u + 0.1), e * 0.46), at(Math.min(0.97, u + 0.16), e * 0.9)], (0.0045 * W) / 0.2, 0.0015, d);
  }
}
function stem(G, pts, r0, r1, col) {
  c1.set(col);
  const o = G.V.length / 3;
  pts.forEach((p, i) => {
    const r = lerp(r0, r1, i / (pts.length - 1));
    for (let k = 0; k < 3; k++) {
      const a = k * 2.094;
      G.V.push(p.x + Math.cos(a) * r, p.y, p.z + Math.sin(a) * r);
      G.C.push(c1.r, c1.g, c1.b);
      G.Nn.push(Math.cos(a) * 0.7, 0.6, Math.sin(a) * 0.7);
    }
    if (i)
      for (let k = 0; k < 3; k++) {
        const j = (k + 1) % 3,
          a = o + (i - 1) * 3;
        G.I.push(a + k, a + 3 + k, a + j, a + j, a + 3 + k, a + 3 + j);
      }
  });
}
function bud(G, p, r, l, col) {
  c1.set(col);
  const o = G.V.length / 3;
  for (const [x, y, z] of [
    [0, l * 0.5, 0],
    [r, 0, 0],
    [0, 0, r],
    [-r, 0, 0],
    [0, 0, -r],
    [0, -l * 0.5, 0]
  ]) {
    G.V.push(p.x + x, p.y + y, p.z + z);
    const k = y < 0 ? 1.05 : 0.95;
    G.C.push(c1.r * k, c1.g * k, c1.b * k);
    G.Nn.push((x / r) * 0.6, 0.7, (z / r) * 0.6);
  }
  for (let k = 0; k < 4; k++) {
    const a = o + 1 + k,
      b = o + 1 + ((k + 1) % 4);
    G.I.push(o, b, a, o + 5, a, b);
  }
}
const heart = [
    [-0.26, 0.34],
    [-0.12, 0.86],
    [0.1, 1],
    [0.34, 0.88],
    [0.58, 0.62],
    [0.8, 0.32],
    [1, 0]
  ],
  lance = [
    [0, 0.1],
    [0.16, 0.72],
    [0.42, 1],
    [0.7, 0.74],
    [1, 0]
  ];
export function alocasia(v) {
  const G = mk(),
    n = 6 + v * 2;
  for (let i = 0; i < n; i++) {
    const a = i * 2.4 + v,
      h = 0.42 + 0.62 * ((i * 0.37 + 0.2) % 1) + v * 0.12,
      r = 0.2 + 0.3 * ((i * 0.61) % 1),
      d = V3(Math.cos(a), 0, Math.sin(a)),
      tip = V3(d.x * r, h, d.z * r);
    stem(G, [V3(d.x * 0.05, -0.12, d.z * 0.05), V3(d.x * r * 0.45, h * 0.62, d.z * r * 0.45), tip], 0.02, 0.011, '#7fa058');
    const dr = -0.42 - 0.25 * ((i * 0.29) % 1),
      dd = V3(d.x, dr, d.z).normalize(),
      L = 0.5 + 0.2 * ((i * 0.53 + 0.1) % 1);
    blade(G, tip, dd, V3(-d.z, 0, d.x), L, L * 0.4, heart, 0.1, 0.1, '#447b39', '#578f43', 1.12);
    vein(G, tip, dd, V3(-d.z, 0, d.x), L, L * 0.4, heart, 0.1, 0.1, '#86ad62', 5);
  }
  return out(G);
}
export function ginger(v) {
  const G = mk(),
    n = 6 + v;
  for (let s_ = 0; s_ < n; s_++) {
    const a = (s_ * 6.283) / n + v * 0.7,
      ln = 0.42 + 0.22 * ((s_ * 0.7) % 1),
      H0 = 1.35 + 0.55 * ((s_ * 0.43 + v * 0.2) % 1),
      d = V3(Math.cos(a), 0, Math.sin(a)),
      at = u => V3(d.x * (0.1 + ln * u * u), H0 * u * (1 - 0.1 * u), d.z * (0.1 + ln * u * u));
    stem(G, [at(-0.05), at(0.4), at(0.75), at(1)], 0.022, 0.01, '#8fae5a');
    for (let k = 0; k < 10; k++) {
      const u = 0.2 + (0.8 * k) / 9,
        p = at(u),
        e = k % 2 ? 1 : -1,
        sx = V3(-d.z, 0, d.x),
        dd = sx
          .clone()
          .multiplyScalar(e * 0.8)
          .addScaledVector(d, 0.38 + 0.35 * u)
          .addScaledVector(U1, 0.62 - 0.15 * u)
          .normalize(),
        sd = V3().crossVectors(dd, U1).normalize();
      blade(G, p, dd, sd, 0.54 + 0.1 * Math.sin(u * 3), 0.074, lance, 0.35, 0.42, '#477f39', '#62983f', 1.35);
    }
    if (s_ % 2 === 0) {
      const p = at(1);
      for (let k = 0; k < 11; k++) {
        const t = k / 10,
          q = V3(p.x + d.x * (0.1 * Math.sin(t * 1.9)), p.y + 0.07 - 0.34 * t * t, p.z + d.z * (0.1 * Math.sin(t * 1.9)));
        if (k) stem(G, [q.clone().add(V3(0, 0.035, 0)), q], 0.006, 0.005, '#c98a86');
        const w = k * 2.4,
          b = q.clone().add(V3(Math.cos(w) * 0.034, -0.02, Math.sin(w) * 0.034));
        if (k < 4) {
          bud(G, b, 0.026, 0.06, '#fbf3ea');
          bud(G, b.clone().add(V3(Math.cos(w) * 0.024, -0.026, Math.sin(w) * 0.024)), 0.021, 0.036, '#f0bc3a');
          bud(G, b.clone().add(V3(Math.cos(w) * 0.038, -0.03, Math.sin(w) * 0.038)), 0.009, 0.018, '#c8372c');
        } else bud(G, b, 0.017 - 0.0006 * k, 0.046, k < 7 ? '#fbeee8' : '#f0c4c0');
      }
    }
  }
  return out(G);
}
// ---- 二、五節芒叢：可以藏身。稈高 1.5–4 公尺、葉寬 1.5–4 公分、花序長 30–50 公分寬 10–20 公分（Kew GrassBase）
export function silvergrass(R) {
  const B = [],
    C = [],
    Nn = [],
    I = [],
    Uv = [],
    col = ['#567638', '#86a24e', '#a9b565', '#c9bd80'].map(c => new T.Color(c)),
    pc = ['#8c6450', '#bd957d', '#d3ae98', '#ecdac8'].map(c => new T.Color(c)),
    strip = (pts, w, cs, u0, u1, n) => {
      const k = B.length / 3;
      pts.forEach(([x, y, z, sx, sz], i) => {
        const W = w[i],
          c = cs[i],
          v = i / (pts.length - 1);
        B.push(x - sx * W, y, z - sz * W, x + sx * W, y, z + sz * W);
        C.push(c.r, c.g, c.b, c.r, c.g, c.b);
        Nn.push(...n, ...n);
        Uv.push(...silverUV(u0, clamp(v, 0.01, 0.99)), ...silverUV(u1, clamp(v, 0.01, 0.99)));
        if (i) I.push(k + i * 2 - 2, k + i * 2 - 1, k + i * 2, k + i * 2 - 1, k + i * 2 + 1, k + i * 2);
      });
    };
  for (let b = 0; b < 13; b++) {
    const a = b * 2.4 + R() * 0.8,
      l = 0.55 + R() * 0.75,
      h = 1.15 + R() * 0.75,
      cx = Math.cos(a),
      cz = Math.sin(a),
      dr = 0.12 + R() * 0.26;
    strip(
      [0, 0.28, 0.55, 0.8, 1].map(u => {
        const r = 0.07 + l * u ** 1.5;
        return [cx * r, h * Math.sin(u * Math.PI * (0.5 + dr)), cz * r, -cz, cx];
      }),
      [0.018, 0.03, 0.029, 0.018, 0.002],
      [col[0], col[1], col[1], col[2], col[3]],
      0.02,
      0.48,
      [cx * 0.3, 0.9, cz * 0.3]
    );
  }
  for (let b = 0; b < 4; b++) {
    const a = b * 1.6 + R() * 0.9,
      l = 0.12 + R() * 0.22,
      h = 1.75 + R() * 0.55,
      cx = Math.cos(a),
      cz = Math.sin(a),
      st = [col[1], col[2]],
      x = cx * (0.05 + l),
      z = cz * (0.05 + l);
    strip(
      [
        [cx * 0.05, 0, cz * 0.05, -cz, cx],
        [x, h, z, -cz, cx]
      ],
      [0.011, 0.007],
      st,
      0.2,
      0.3,
      [cx * 0.3, 0.9, cz * 0.3]
    );
    const ax = 0.24 + R() * 0.08;
    strip(
      [
        [x, h - 0.02, z, -cz, cx],
        [x + cx * 0.04, h + ax, z + cz * 0.04, -cz, cx]
      ],
      [0.007, 0.003],
      [pc[0], pc[1]],
      0.2,
      0.3,
      [cx * 0.2, 0.9, cz * 0.2]
    );
    for (let q = 0; q < 7; q++) {
      const t = q / 6,
        an = a + q * 2.4 + R() * 0.5,
        L = (0.27 - 0.07 * t) * (0.9 + R() * 0.25),
        sp = 0.085 + 0.05 * (1 - t) + R() * 0.04,
        ux = Math.cos(an),
        uz = Math.sin(an),
        y0 = h + ax * t;
      strip(
        [
          [0, 0],
          [0.42, 0.52],
          [1, 0.92]
        ].map(([u, v]) => [x + cx * 0.04 * t + ux * sp * u, y0 + L * v, z + cz * 0.04 * t + uz * sp * u, -uz, ux]),
        [0.03, 0.04, 0.026],
        [pc[0], pc[1], pc[3]],
        0.52,
        0.98,
        [ux * 0.25, 0.95, uz * 0.25]
      );
    }
  }
  return {
    p: Float32Array.from(B),
    n: Float32Array.from(Nn),
    c: Float32Array.from(C),
    u: Float32Array.from(Uv),
    b: new Float32Array(B.length / 3),
    i: I
  };
}
// ---- 三、林下與林緣的新植物
// 山棕：莖叢生、矮，奇數羽狀複葉長 2–2.5 公尺、葉柄 1–1.8 公尺（臺大植物標本館）；遊戲裡縮成三分之二，和樹的比例相稱
export function palm(R) {
  const G = mk(),
    n = 11,
    seg = 5;
  for (let i = 0; i < n; i++) {
    const a = i * 2.39996 + R() * 0.3,
      k = (i * 0.618) % 1,
      e = 0.75 + 1.05 * k,
      L = 1.75 + R() * 0.45,
      dr = 0.62 + 0.55 * (1 - k),
      d = V3(Math.cos(a), 0, Math.sin(a)),
      sd = V3(-d.z, 0, d.x),
      r0 = 0.1 + 0.14 * R(),
      B = V3(d.x * r0, 0.1 + 0.35 * k, d.z * r0),
      at = u =>
        B.clone()
          .addScaledVector(d, L * (0.92 * u - 0.16 * u * u))
          .add(V3(0, L * (e * u - dr * Math.max(0, u) ** 2.2) * 0.78, 0));
    stem(G, [at(-0.02), at(0.18), at(0.36)], 0.024, 0.014, '#8c9a4c');
    while (G.T.length < (G.V.length / 3) * 2) G.T.push(...WHITE);
    c1.set(['#4f8038', '#5c8f3f', '#487634', '#699a48'][(R() * 4) | 0]);
    const o = G.V.length / 3,
      w0 = 0.24 * L;
    for (let s = 0; s <= seg; s++) {
      const u = s / seg,
        p = at(0.3 + 0.7 * u),
        g = 0.78 + 0.34 * u;
      for (const x of [-1, 0, 1]) {
        const q = p.clone().addScaledVector(sd, x * w0);
        q.y += x ? 0.05 * L * (0.9 - 1.5 * u) : 0; // 小葉基部上揚、末梢下垂
        G.V.push(q.x, q.y, q.z);
        G.C.push(c1.r * g, c1.g * g, c1.b * g);
        const m = V3(d.x * 0.5 * u - sd.x * x * 0.3, 1, d.z * 0.5 * u - sd.z * x * 0.3).normalize();
        G.Nn.push(m.x, m.y, m.z);
        G.T.push(CELL.palm[0] + 0.003 + 0.244 * u, CELL.palm[1] + 0.25 + x * 0.238);
      }
      if (s)
        for (const x of [0, 1]) {
          const b = o + (s - 1) * 3 + x;
          G.I.push(b, b + 3, b + 1, b + 1, b + 3, b + 4);
        }
    }
  }
  return out(G);
}
// 一叢葉片卡：centers [中心, 半徑]，卡面朝外、法線往外上方鬆開，受光才柔和
function tuft(G, R, centers, cen, size, cell, wh, cols, n, up = 0.15) {
  const gs = () => (R() + R() + R() - 1.5) * 1.2;
  let y0 = 1e9,
    y1 = -1e9;
  for (const [c, r] of centers) {
    y0 = Math.min(y0, c[1] - r[1]);
    y1 = Math.max(y1, c[1] + r[1]);
  }
  for (let i = 0; i < n; i++) {
    const [c, r] = centers[i % centers.length],
      d = V3(gs(), gs() + up, gs()).normalize(),
      f = 0.7 + 0.32 * R(),
      p = V3(c[0] + d.x * r[0] * f, c[1] + d.y * r[1] * f, c[2] + d.z * r[2] * f),
      ax = d
        .clone()
        .multiplyScalar(0.7)
        .add(V3(gs() * 0.4, gs() * 0.4 + 0.15, gs() * 0.4))
        .normalize(),
      X = V3(0, 1, 0).cross(ax).normalize(),
      Y = V3().crossVectors(ax, X),
      t = R() * 6.28,
      s = size * (0.8 + 0.4 * R()),
      A = X.clone()
        .multiplyScalar(Math.cos(t) * s)
        .addScaledVector(Y, Math.sin(t) * s),
      B = X.clone()
        .multiplyScalar(-Math.sin(t) * s)
        .addScaledVector(Y, Math.cos(t) * s),
      o = G.V.length / 3,
      k = (p.y - y0) / (y1 - y0),
      g = 0.56 + 0.52 * k;
    c1.set(cols[(R() * cols.length) | 0]);
    for (const [u, v] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1]
    ]) {
      const q = p.clone().addScaledVector(A, u).addScaledVector(B, v),
        m = q
          .clone()
          .sub(cen)
          .normalize()
          .multiplyScalar(0.7)
          .addScaledVector(d, 0.3)
          .add(V3(0, 0.15, 0))
          .normalize();
      G.V.push(q.x, q.y, q.z);
      G.C.push(c1.r * g, c1.g * g, c1.b * g);
      G.Nn.push(m.x, m.y, m.z);
      G.T.push(cell[0] + wh[0] * (0.01 + 0.98 * (u * 0.5 + 0.5)), cell[1] + wh[1] * (0.01 + 0.98 * (v * 0.5 + 0.5)));
    }
    G.I.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
}
const padT = G => {
  while (G.T.length < (G.V.length / 3) * 2) G.T.push(...WHITE);
};
// 林緣的闊葉灌木與幼樹：白匏仔一類，葉大、幾片翻出灰白葉背
export function shrub(R) {
  const G = mk();
  for (const [x, z, h] of [
    [0.35, 0.1, 1.5],
    [-0.25, 0.3, 1.25],
    [0, -0.35, 1.1]
  ])
    stem(G, [V3(x * 0.15, -0.15, z * 0.15), V3(x * 0.5, h * 0.55, z * 0.5), V3(x, h, z)], 0.035, 0.014, '#7d7058');
  padT(G);
  tuft(
    G,
    R,
    [
      [
        [0.35, 1.5, 0.1],
        [0.62, 0.5, 0.6]
      ],
      [
        [-0.4, 1.2, 0.35],
        [0.58, 0.45, 0.55]
      ],
      [
        [0, 1.0, -0.45],
        [0.6, 0.45, 0.52]
      ],
      [
        [0.05, 0.62, 0.05],
        [0.85, 0.36, 0.8]
      ]
    ],
    V3(0, 0.5, 0),
    0.42,
    CELL.shrub,
    [0.25, 0.5],
    ['#6d9a42', '#7dab4d', '#5b8839', '#8cb45a'],
    26
  );
  return out(G);
}
// 華八仙：低海拔濕潤山坡的原生灌木，高 0.5–2 公尺，春夏開花，外圈白色裝飾花
export function hydrangea(R) {
  const G = mk();
  tuft(
    G,
    R,
    [
      [
        [0, 0.46, 0],
        [0.6, 0.4, 0.58]
      ],
      [
        [0.3, 0.38, 0.22],
        [0.42, 0.3, 0.42]
      ]
    ],
    V3(0, 0, 0),
    0.3,
    [0, 0.5],
    [0.25, 0.5],
    ['#6a9a48', '#79a853', '#5c8c40'],
    18
  );
  tuft(
    G,
    R,
    [
      [
        [0.02, 0.62, 0],
        [0.58, 0.34, 0.56]
      ]
    ],
    V3(0, -0.6, 0),
    0.17,
    [0.875, 0.25],
    [0.125, 0.25],
    ['#ffffff', '#f6f6ea'],
    8,
    1.4
  );
  return out(G);
}
/** 垂藤：從樹冠下緣掛下來的葉簾，接在樹的幾何後面 */
export function vines(R, list) {
  const G = mk();
  for (const [x, y, z, w, h] of list) {
    const l = Math.hypot(x, z) || 1,
      O = V3(x / l, 0, z / l),
      X = V3(-O.z, 0, O.x).applyAxisAngle(U1, (R() - 0.5) * 1.1),
      o = G.V.length / 3;
    c1.set(['#7ba54a', '#8db658', '#6a9640'][(R() * 3) | 0]);
    for (let s = 0; s < 3; s++)
      for (const e of [-1, 1]) {
        const v = s / 2,
          q = V3(x, y, z)
            .addScaledVector(X, (e * w) / 2)
            .addScaledVector(O, 0.22 * Math.sin(v * 2.6));
        q.y -= h * v;
        G.V.push(q.x, q.y, q.z);
        const g = 1 - 0.3 * v,
          m = V3(O.x + X.x * e * 0.4, 0.55, O.z + X.z * e * 0.4).normalize();
        G.C.push(c1.r * g, c1.g * g, c1.b * g);
        G.Nn.push(m.x, m.y, m.z);
        G.T.push(CELL.vine[0] + (e * 0.5 + 0.5) * 0.246 + 0.002, CELL.vine[1] + 0.496 - v * 0.49);
      }
    G.I.push(o, o + 2, o + 1, o + 1, o + 2, o + 3, o + 2, o + 4, o + 3, o + 3, o + 4, o + 5);
  }
  return out(G);
}
