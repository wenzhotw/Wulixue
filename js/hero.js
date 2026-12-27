// 主角：移動、手部動作、滑翔翼、毛筆
import {H, T, U, V3, angd, clamp, lerp, nrm, sm} from './core.js';
import {build} from './build.js';
import {mats, toon} from './mat.js';
import {collide, ground, scene, water} from './land.js';
import {inHide} from './plants.js';
import {env_} from './sky.js';
import {F} from './layout.js';
import {PI, T1, T2, animHuman, big, grip, reach, rollPose} from './anim.js';
// ---- 主角的手：提筆時左手托紙、右手運筆；站久了會扶一扶斗笠、四下看看
let paper,
  idleT = 0;
const RL = [0.25, -0.145, 0.05],
  RR = [-0.25, -0.145, 0.05],
  PL = [1, -0.3, -0.6],
  PR = [-1, -0.3, -0.6];
const mkPaper = () => {
  const V = [],
    C = [],
    I = [],
    n = 8,
    c = new T.Color();
  for (let i = 0; i <= n; i++)
    for (const e of [0, 1]) {
      const u = (i / n) * 2 - 1;
      V.push(u * 0.15, 0.022 * u * u, e * 0.2 - 0.1);
      c.set(0xf1e8d2).multiplyScalar(0.93 + 0.07 * Math.abs(u));
      C.push(c.r, c.g, c.b);
    }
  for (let i = 0; i < n; i++) {
    const a = i * 2;
    I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3);
  }
  const stroke = (P, w) => {
    for (let i = 1; i < P.length; i++) {
      const [a, b] = P[i - 1],
        [d, e] = P[i],
        l = Math.hypot(d - a, e - b),
        nx = (-(e - b) / l) * w,
        nz = ((d - a) / l) * w,
        o = V.length / 3,
        y = x => 0.022 * (x / 0.15) ** 2 + 0.0015;
      V.push(a - nx, y(a), b - nz, a + nx, y(a), b + nz, d - nx, y(d), e - nz, d + nx, y(d), e + nz);
      for (let k = 0; k < 4; k++) C.push(0.13, 0.12, 0.15);
      I.push(o, o + 2, o + 1, o + 1, o + 2, o + 3);
    }
  };
  stroke(
    [
      [-0.085, 0.045],
      [-0.06, 0.005],
      [-0.02, -0.02],
      [0.03, -0.018],
      [0.065, 0.01],
      [0.085, 0.05]
    ],
    0.0035
  );
  stroke(
    [
      [-0.02, -0.02],
      [-0.012, -0.05],
      [0.004, -0.062]
    ],
    0.0028
  );
  stroke(
    [
      [-0.045, 0.03],
      [-0.01, 0.045],
      [0.04, 0.04]
    ],
    0.0022
  );
  for (const e of [-1, 1]) {
    const g = new T.CylinderGeometry(0.011, 0.011, 0.235, 8),
      q = g.attributes.position;
    g.rotateX(PI / 2);
    g.translate(e * 0.157, 0.026, 0);
    const o = V.length / 3;
    for (let i = 0; i < q.count; i++) {
      V.push(q.getX(i), q.getY(i), q.getZ(i));
      C.push(0.42, 0.27, 0.17);
    }
    for (let i = 0; i < g.index.count; i++) I.push(o + g.index.getX(i));
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(V, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(C, 3));
  g.setIndex(I);
  g.computeVertexNormals();
  const m = new T.Mesh(g, toon({side: T.DoubleSide}, {brush: 1, key: 'load'}));
  m.position.set(0.035, 0.075, 0.3);
  m.rotation.set(-0.62, 0, 0);
  m.castShadow = true;
  m.visible = false;
  return m;
};
export function wave(p, u, t) {
  const k = 0.2;
  reach(p, u, 'L', RL, PL, k);
  T2[0] = -0.245 + 0.05 * Math.sin(t * 9);
  T2[1] = 0.5;
  T2[2] = 0.1;
  reach(p, u, 'R', T2, [-1, -0.5, -0.3], k);
  grip(p, 'L', 0.15);
  grip(p, 'R', -0.12, -0.25);
}
function heroPose(dt, sp, brush) {
  const u = hero.userData,
    p = u.parts,
    t = U.uTime.value,
    free = P.on && !P.swim && !P.glide && !P.air,
    still = sp < 0.12 && free && P.crouch < 0.2 && !brush;
  idleT = still ? idleT + dt : 0;
  const c = idleT % 19,
    sh = still ? P.show : '',
    hat = sh ? sh === 'hat' : still && !P.showLook && c > 6.4 && c < 8.7,
    lk = still && !P.showLook && c > 12.5 && c < 16.2;
  P.cp = lerp(P.cp || 0, still && idleT > 0.5 ? -1 : 0, 1 - Math.exp(-4 * dt));
  const draw = (brush || sh === 'draw') && free;
  if (!paper) {
    paper = mkPaper();
    p.torso.add(paper);
  }
  paper.visible = !!draw;
  animHuman(p, P.ph, sp < 5 ? sp / 4.3 : 1 + clamp((sp - 4.3) / 4.5), {
    crouch: P.crouch * 0.8,
    air: P.air,
    glide: P.glide,
    swim: P.swim,
    brush,
    cp: P.cp,
    still: draw || hat || sh === 'wave',
    look: sh || (P.showLook && still) ? (P.showLook || 0) * (draw ? 0.55 : 0.8) : lk ? Math.sin(((c - 12.5) / 3.7) * 6.283) * 0.62 : 0,
    nod: draw ? 0.1 : hat ? 0.05 : 0
  });
  if (draw) {
    const k = 1 - Math.exp(-16 * dt),
      w = brush > 0.9 ? 1 : 0.25;
    T1[0] = 0.15;
    T1[1] = 0.035;
    T1[2] = 0.265;
    reach(p, u, 'L', T1, [1, -0.6, -0.1], k);
    T2[0] = -0.055 + (0.055 * Math.sin(t * 6.1) + 0.02 * Math.sin(t * 13)) * w;
    T2[1] = 0.15 + 0.012 * Math.sin(t * 9.7) * w;
    T2[2] = 0.285 + 0.028 * Math.cos(t * 7.3) * w;
    reach(p, u, 'R', T2, [-1, -0.45, 0], k);
    grip(p, 'L', 0.55, 0.9); // 左手托紙，右手三指執筆
    grip(p, 'R', 0.66, 1.1);
  } else if (sh === 'wave') wave(p, u, t);
  else if (hat) {
    const k = 1 - Math.exp(-9 * dt),
      e = sh === 'hat' || c < 8.1;
    reach(p, u, 'L', RL, PL, k);
    if (e) {
      T2[0] = -0.175;
      T2[1] = 0.505 + 0.012 * Math.sin((c - 7) * 9) * (c > 7 && !sh ? 1 : 0);
      T2[2] = 0.085;
    }
    reach(p, u, 'R', e ? T2 : RR, e ? [-1, -0.2, -0.5] : PR, k);
    grip(p, 'L', 0.15);
    grip(p, 'R', e ? 0.55 : 0.15, e ? 0.8 : 0.1);
  }
}
// ---- 主角
export let hero, wing;
const mkWing = () => {
  const g = new T.BufferGeometry(),
    p = [],
    c = [],
    ix = [],
    n = 10,
    m = 6;
  for (let i = 0; i <= n; i++) {
    const u = (i / n) * 2 - 1,
      ch = 0.78 * Math.pow(1 - Math.pow(Math.abs(u), 2.2), 0.55);
    for (let j = 0; j <= m; j++) {
      const v = (j / m) * 2 - 1;
      p.push(u * 1.75, -0.42 * u * u + 0.12 * (1 - v * v) - Math.abs(v) * 0.04, v * ch - 0.18 * Math.abs(u));
      const vein = Math.abs(v) < 0.12 || (i + j) % 3 == 0 ? 1.2 : 1;
      const k = (0.75 + 0.35 * (1 - Math.abs(u))) * vein;
      c.push(0.24 * k, 0.42 * k, 0.1 * k);
    }
  }
  for (let i = 0; i < n; i++)
    for (let j = 0; j < m; j++) {
      const a = i * (m + 1) + j;
      ix.push(a, a + 1, a + m + 1, a + 1, a + m + 2, a + m + 1);
    }
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(c, 3));
  g.setIndex(ix);
  g.computeVertexNormals();
  const q = new T.Mesh(g, toon({side: T.DoubleSide}, {rim: 0.5, key: 'wing'}));
  q.position.set(0, 2.02, 0.12);
  q.castShadow = true;
  q.visible = false;
  return q;
};
// 描繪時握在右手的毛筆
let pen;
const mkPen = () => {
  const o = new T.Group(),
    S = (r0, r1, h, y, c) => {
      const g = new T.CylinderGeometry(r1, r0, h, 9),
        n = g.attributes.position.count,
        k = new T.Color(c),
        a = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) a.set([k.r, k.g, k.b], i * 3);
      g.setAttribute('color', new T.BufferAttribute(a, 3));
      const m = new T.Mesh(g, mats.char);
      m.position.y = y;
      m.castShadow = true;
      o.add(m);
    };
  S(0.0075, 0.0085, 0.26, 0.13, 0xb98a4e);
  S(0.011, 0.0095, 0.03, -0.005, 0x3a2a22);
  S(0.001, 0.0115, 0.055, -0.045, 0x1d1a22);
  o.visible = false;
  return o;
};
export function buildHero(id = 'hero') {
  if (hero) {
    hero.removeFromParent();
    hero.userData.lod?.forEach(m => m.skeleton.dispose());
  }
  hero = build(id);
  big(hero);
  scene.add(hero);
  wing = mkWing();
  hero.add(wing);
  pen = mkPen();
  const u = hero.userData,
    f = u.parts.foreR,
    h = u.hand,
    e = u.fore;
  pen.position.set(h[0] - e[0] + 0.012, h[1] - e[1], h[2] - e[2] + 0.012);
  pen.rotation.set(1.35, 0, 0.2);
  f.add(pen);
}
export const P = {
  pos: V3(...[F('ferry')(-14, -50)].map(p => [p[0], 2.2, p[1]])[0]),
  vel: V3(),
  yaw: -PI / 2,
  ph: 0,
  on: true,
  crouch: 0,
  hidden: false,
  glide: false,
  swim: false,
  state: '',
  stun: 0,
  air: 0,
  ab: {glide: false, water: false, dash: false},
  noise: 0,
  sp: 0,
  roll: 0,
  inv: 0,
  rcd: 0
};
const RT = 0.52;
export const canRoll = () => P.on && !P.swim && !P.glide && P.stun <= 0 && P.roll <= 0 && P.rcd <= 0;
export function startRoll(sfx) {
  if (!canRoll()) return false;
  P.roll = RT;
  P.inv = 0.4;
  P.rcd = RT + 0.22;
  sfx('roll');
  return true;
}
export function movePlayer(dt, ix, iz, run, jump, crouch, camYaw, sfx, brush) {
  const p = P.pos,
    v = P.vel;
  let m = Math.hypot(ix, iz);
  if (m > 1) {
    ix /= m;
    iz /= m;
    m = 1;
  }
  if (P.stun > 0) {
    P.stun -= dt;
    ix = iz = m = 0;
  }
  P.inv = Math.max(0, P.inv - dt);
  P.rcd = Math.max(0, P.rcd - dt);
  P.crouch = lerp(P.crouch, crouch && P.on && !P.swim ? 1 : 0, 1 - Math.exp(-12 * dt));
  const wl = water(p.x, p.z),
    g0 = H(p.x, p.z),
    depth = wl - g0;
  const inW = wl > -50 && depth > 1.05 && p.y < wl - 0.55;
  const skate = P.ab.water && run && m > 0.5 && wl > -50 && depth > 0.25 && p.y > wl - 1.6 && !P.glide && v.y < 1;
  P.swim = inW && !skate;
  let mx = P.swim ? 2.9 : brush ? 2.1 : crouch ? 2.3 : run ? (P.ab.dash ? 10.4 : 8.2) : 4.3;
  if (skate) mx = 11.5;
  if (!P.swim && !skate && depth > 0.35 && p.y < wl) mx *= 0.62;
  const s = Math.sin(camYaw),
    c = Math.cos(camYaw),
    dx = ix * c + iz * s,
    dz = -ix * s + iz * c; // 鏡頭方向
  if (P.glide) {
    const f = V3(Math.sin(P.yaw), 0, Math.cos(P.yaw));
    if (m > 0.15) P.yaw += clamp(angd(P.yaw, Math.atan2(dx, dz)), -1.7 * dt, 1.7 * dt);
    const sp = lerp(Math.hypot(v.x, v.z), 12.5, 1 - Math.exp(-1.4 * dt));
    v.x = f.x * sp;
    v.z = f.z * sp;
    v.y = lerp(v.y, -1.75, 1 - Math.exp(-4 * dt));
  } else {
    const a = P.on || P.swim || skate ? 11 : 2.6,
      k = 1 - Math.exp(-a * dt);
    v.x = lerp(v.x, dx * mx * m, k);
    v.z = lerp(v.z, dz * mx * m, k);
    if (m > 0.08 && !brush) P.yaw += angd(P.yaw, Math.atan2(dx, dz)) * (1 - Math.exp(-13 * dt));
    v.y -= 21 * dt;
  }
  if (P.roll > 0) {
    P.roll -= dt;
    if (m > 0.15 && P.roll > RT * 0.8) P.yaw = Math.atan2(dx, dz);
    const f = P.roll / RT,
      sp = lerp(4.5, 10.8, Math.sin(clamp(f) * PI * 0.5));
    v.x = Math.sin(P.yaw) * sp;
    v.z = Math.cos(P.yaw) * sp;
    if (P.swim || (!P.on && P.roll < RT * 0.5)) P.roll = 0;
  }
  // 坡度：陡坡不能硬爬
  const n = nrm(p.x, p.z, 0.9);
  if (P.on && n.y < 0.74 && !P.swim && Math.abs(ground(p.x, p.z, p.y + 0.3) - g0) < 0.05) {
    const up = -(v.x * n.x + v.z * n.z) / Math.hypot(n.x, n.z);
    if (up > 0) {
      const f = sm(0.74, 0.56, n.y);
      v.x += (n.x / Math.hypot(n.x, n.z)) * up * f;
      v.z += (n.z / Math.hypot(n.x, n.z)) * up * f;
    }
    if (n.y < 0.6) {
      v.x += n.x * 22 * dt;
      v.z += n.z * 22 * dt;
    }
  }
  p.x = clamp(p.x + v.x * dt, -436, 436);
  p.z = clamp(p.z + v.z * dt, -436, 436);
  p.y += v.y * dt;
  const py = p.y;
  collide(p, 0.34);
  let g = ground(p.x, p.z, p.y + 0.35);
  if (skate) g = Math.max(g, wl + 0.02);
  const was = P.on;
  if (P.swim) {
    const f = wl - 1.12;
    p.y = lerp(p.y, Math.max(f + Math.sin(U.uTime.value * 2) * 0.04, g), 1 - Math.exp(-8 * dt));
    v.y = 0;
    P.on = true;
    P.glide = false;
  } else if (p.y <= g + (was && v.y <= 0 ? 0.45 : 0)) {
    if (!was && v.y < -6) sfx('land');
    p.y = was ? lerp(p.y, g, 1 - Math.exp(-24 * dt)) : g;
    if (p.y < g) p.y = g;
    v.y = Math.max(v.y, 0) * 0;
    P.on = true;
    P.glide = false;
  } else P.on = false;
  if (jump) {
    if (P.on) {
      v.y = P.swim ? 6 : 7.9;
      P.on = false;
      p.y += 0.08;
      P.swim = false;
      sfx('jump');
    } else if (P.ab.glide && !P.glide && v.y < 5.5) {
      P.glide = true;
      v.y = Math.max(v.y, 1.2);
      sfx('glide');
    } else if (P.glide) {
      P.glide = false;
    }
  }
  const sp = Math.hypot(v.x, v.z);
  P.sp = sp;
  P.skate = skate;
  P.air = lerp(P.air, P.on || P.glide ? 0 : 1, 1 - Math.exp(-10 * dt));
  const last = P.ph;
  P.ph += dt * (P.swim ? 4 : sp < 5 ? sp * 2.25 : 5.6 + sp * 0.72);
  if (P.on && sp > 0.6 && Math.floor(P.ph / PI) !== Math.floor(last / PI))
    sfx(P.swim || (depth > 0.1 && p.y < wl + 0.3) ? 'splash' : 'step', P.crouch > 0.5 ? 0.25 : run ? 1 : 0.55);
  if (pen) pen.visible = !!brush || P.show === 'draw';
  P.hidden = P.crouch > 0.6 && inHide(p.x, p.z);
  P.noise = P.roll > 0 ? 1.5 : P.hidden && sp < 2.6 ? 0.05 : P.crouch > 0.6 ? 0.3 : sp > 5 ? 2.3 : sp > 0.4 ? 1 : 0.7;
  P.noise *= 1 - 0.35 * env_.rain;
  hero.position.copy(p);
  hero.rotation.y = P.yaw;
  wing.visible = P.glide;
  if (P.glide) {
    const w = 1 + Math.sin(U.uTime.value * 7) * 0.015;
    wing.scale.set(w, 1, 1);
    hero.rotation.z = lerp(hero.rotation.z, clamp(-angd(P.yaw, m > 0.15 ? Math.atan2(dx, dz) : P.yaw) * 0.45, -0.4, 0.4), 0.08);
  } else hero.rotation.z *= 0.8;
  if (P.stun > 0) {
    hero.rotation.x = -Math.min(1, P.stun * 3) * 1.2;
    hero.position.y += 0.1;
  } else hero.rotation.x *= 0.7;
  if (P.roll > 0) {
    const q = clamp(1 - P.roll / RT),
      th = PI * 2 * (q * q * (3 - 2 * q)),
      c0 = 0.52;
    hero.rotation.order = 'YXZ';
    hero.rotation.x = th;
    hero.position.y += c0 * (1 - Math.cos(th)) * 0.94;
    const b = c0 * Math.sin(th);
    hero.position.x -= Math.sin(P.yaw) * b * 0.6;
    hero.position.z -= Math.cos(P.yaw) * b * 0.6;
  } else if (hero.rotation.order === 'YXZ' && P.stun <= 0) {
    hero.rotation.x = 0;
    hero.rotation.order = 'XYZ';
  }
  if (P.roll > 0) rollPose(hero.userData.parts, clamp(1 - P.roll / RT));
  else heroPose(dt, sp, brush);
  if (hero.userData.face) hero.userData.face(U.uTime.value, 0);
  U.uPlayer.value.copy(p);
}
