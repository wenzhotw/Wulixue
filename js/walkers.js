// 路上的人：挑茶、挑水、擔柴
import {H, PATHS, T, V3, angd, clamp, lerp} from './core.js';
import {build} from './build.js';
import {toon} from './mat.js';
import {ground, scene} from './land.js';
import {env_} from './sky.js';
import {PI, R, animHuman, lodK} from './anim.js';
import {P} from './hero.js';
// ---- 路上的人：挑茶下山、挑水擔柴、上香求藥，沿著真正的山路來回走
export const walkers = [];
function load(kind) {
  const V = [],
    C = [],
    I = [],
    col = new T.Color();
  const ring = (pr, cx, cz, y0, c, n = 9, jag = 0) => {
      col.set(c);
      const prof = [];
      pr.forEach((p, j) => {
        if (j)
          for (let q = 1; q < (jag ? 1 : 4); q++) {
            const o = pr[j - 1];
            prof.push([lerp(o[0], p[0], q / 4), lerp(o[1], p[1], q / 4)]);
          }
        prof.push(p);
      });
      const b = V.length / 3;
      prof.forEach(([r, y], j) => {
        for (let i = 0; i <= n; i++) {
          const a = (i / n) * PI * 2,
            g = 1 + jag * Math.sin(i * 5.3 + j * 2.1),
            k = jag ? g : (i + j) & 1 ? 0.74 : 1.04;
          V.push(cx + Math.cos(a) * r * g, y0 + y, cz + Math.sin(a) * r * g);
          C.push(col.r * k, col.g * k, col.b * k);
        }
      });
      for (let j = 0; j < prof.length - 1; j++)
        for (let i = 0; i < n; i++) {
          const q = b + j * (n + 1) + i;
          I.push(q, q + n + 1, q + 1, q + 1, q + n + 1, q + n + 2);
        }
    },
    rod = (a, b, r, c) => {
      col.set(c);
      const o = V.length / 3,
        d = V3(...b)
          .sub(V3(...a))
          .normalize(),
        u = Math.abs(d.y) > 0.9 ? V3(1, 0, 0) : V3(0, 1, 0),
        s = u.clone().cross(d).normalize(),
        w = d.clone().cross(s);
      for (const p of [a, b])
        for (let i = 0; i < 4; i++) {
          const q = (i / 4) * PI * 2;
          V.push(
            p[0] + (s.x * Math.cos(q) + w.x * Math.sin(q)) * r,
            p[1] + (s.y * Math.cos(q) + w.y * Math.sin(q)) * r,
            p[2] + (s.z * Math.cos(q) + w.z * Math.sin(q)) * r
          );
          C.push(col.r, col.g, col.b);
        }
      for (let i = 0; i < 4; i++) {
        const j = (i + 1) % 4;
        I.push(o + i, o + j, o + 4 + i, o + j, o + 4 + j, o + 4 + i);
      }
    };
  const X = -0.135,
    Y = 1.262,
    yb = z => Y - 0.11 * (z / 0.92) ** 2;
  for (let i = 0; i < 8; i++) {
    const a = -0.92 + i * 0.23,
      b = a + 0.23;
    rod([X, yb(a), a], [X, yb(b), b], 0.017, 0xb08a52);
  }
  for (const s of [-1, 1]) {
    const z = s * 0.84,
      top = yb(0.84),
      rim = kind === 'water' ? 0.62 : kind === 'wood' ? 0.6 : 0.66;
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * PI * 2 + 0.78;
      rod([X, top, z], [X + Math.cos(a) * 0.17, rim, z + Math.sin(a) * 0.17], 0.006, 0x8a6d44);
    }
    if (kind === 'tea') {
      ring(
        [
          [0.02, -0.44],
          [0.15, -0.44],
          [0.2, -0.26],
          [0.21, -0.1],
          [0.19, 0],
          [0.17, 0.01]
        ],
        X,
        z,
        rim,
        0xc79a55,
        10
      );
      ring(
        [
          [0.18, -0.02],
          [0.16, 0.07],
          [0.09, 0.12],
          [0, 0.13]
        ],
        X,
        z,
        rim,
        0xd9cda8,
        9,
        0.05
      );
    } else if (kind === 'veg') {
      ring(
        [
          [0.02, -0.24],
          [0.17, -0.24],
          [0.23, -0.02],
          [0.215, 0]
        ],
        X,
        z,
        rim,
        0xb98d4c,
        10
      );
      ring(
        [
          [0.2, -0.03],
          [0.17, 0.08],
          [0.08, 0.13],
          [0, 0.14]
        ],
        X,
        z,
        rim,
        0x6f9a45,
        8,
        0.16
      );
    } else if (kind === 'water') {
      ring(
        [
          [0, -0.34],
          [0.14, -0.34],
          [0.17, 0],
          [0.155, 0],
          [0.15, -0.05],
          [0, -0.05]
        ],
        X,
        z,
        rim,
        0x8f6b43,
        12
      );
    } else
      for (let i = 0; i < 7; i++) {
        const q = (i / 7) * PI * 2,
          r = i ? 0.085 : 0;
        rod(
          [X + Math.cos(q) * r, rim - 0.08 + Math.sin(q) * r, z - 0.3],
          [X + Math.cos(q) * r, rim - 0.08 + Math.sin(q) * r, z + 0.3],
          0.042,
          [0x7a5b3a, 0x8d6c48, 0x6b4f35][i % 3]
        );
      }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(V, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(C, 3));
  g.setIndex(I);
  g.computeVertexNormals();
  const m = new T.Mesh(g, toon({side: T.DoubleSide}, {brush: 1, key: 'load'}));
  m.castShadow = true;
  return m;
}
export function buildWalkers() {
  for (const [id, path, at, dir, v, kind, tint] of [
    ['farmer', 'tea', 0.75, -1, 1.25, 'tea', '#8b8f86'],
    ['farmer', 'tea', 0.32, -1, 1.2, 'tea', '#6d86a0'],
    ['teawoman', 'tea', 0.52, 1, 1.3, 0, '#c0a08c'],
    ['dyer', 'temple', 0.35, 1, 1.05, 0, '#93748a'],
    ['merchant', 'temple', 0.8, -1, 1.1, 0, '#7a8b7c'],
    ['farmer', 'north', 0.45, 1, 1.2, 'veg', '#9a8a6c'],
    ['dyer', 'north', 0.75, -1, 1.15, 'water', '#5f7f9a'],
    ['farmer', 'mao', 0.55, -1, 1.15, 'wood', '#7b6a58']
  ]) {
    const q = PATHS.find(p => p.k === path);
    if (!q) continue;
    const o = build(id, undefined, tint);
    o.scale.setScalar((o.userData.sc || 1) * (0.96 + R() * 0.07));
    if (kind) {
      const l = load(kind);
      o.add(l);
      o.userData.load = l;
    }
    scene.add(o);
    walkers.push({o, p: o.userData.parts, s: q.s, i: at * (q.s.length - 1), dir, v, kind, ph: R() * 6, yaw: 0, wait: 0, sp: 0});
    const k = Math.floor(at * (q.s.length - 1));
    o.position.set(q.s[k][0], 0, q.s[k][1]);
  }
}
export function updateWalkers(dt, t) {
  const night = env_.t > 19.3 || env_.t < 5;
  for (const w of walkers) {
    const s = w.s,
      n = s.length,
      k = clamp(Math.floor(w.i), 0, n - 2),
      f = w.i - k,
      a = s[k],
      b = s[k + 1],
      L = Math.max(0.2, Math.hypot(b[0] - a[0], b[1] - a[1])),
      tx = ((b[0] - a[0]) / L) * w.dir,
      tz = ((b[1] - a[1]) / L) * w.dir,
      x = lerp(a[0], b[0], f) - tz * 0.55,
      z = lerp(a[1], b[1], f) + tx * 0.55,
      o = w.o,
      dx = P.pos.x - x,
      dz = P.pos.z - z,
      d = Math.hypot(dx, dz);
    const near = d < 1.5 && dx * tx + dz * tz > -0.3;
    if (w.wait > 0) w.wait -= dt;
    const go = !(near || w.wait > 0);
    w.sp = lerp(w.sp, go ? 1 : 0, 1 - Math.exp(-5 * dt));
    w.i += (w.dir * w.v * w.sp * dt) / L;
    if (w.i <= 1 || w.i >= n - 2) {
      w.i = clamp(w.i, 1, n - 2);
      w.dir *= -1;
      w.wait = 14 + R() * 20;
    }
    if (night && d > 30) {
      o.visible = false;
      continue;
    }
    o.visible = d < 140;
    if (!o.visible) continue;
    w.yaw += angd(w.yaw, near ? Math.atan2(dx, dz) : Math.atan2(tx, tz)) * (1 - Math.exp(-(near ? 3 : 6) * dt));
    o.position.set(x, ground(x, z, H(x, z) + 1), z);
    o.rotation.y = w.yaw;
    const U_ = o.userData;
    U_.setLod(d < 8.5 * lodK ? 0 : d < 22 * lodK ? 1 : 2);
    if (d > 70) continue;
    if (U_.lv === 0) U_.face(t, 0);
    w.ph += w.sp * w.v * dt * (w.kind ? 4.3 : 3.7);
    animHuman(w.p, w.ph, w.sp * 0.72, {id: w.ph * 0.01, look: near ? 0 : Math.sin(t * 0.37 + w.yaw) * 0.25, pole: w.kind ? 1 : 0});
    if (U_.load) {
      U_.load.position.y = Math.abs(Math.cos(w.ph)) * 0.035 * w.sp;
      U_.load.rotation.x = Math.sin(w.ph * 2) * 0.022 * w.sp;
    }
  }
}
