// 大溪之靈（內部代號 wulixue，存檔會用到，先不改）
import {T, V3, lerp, sm} from './core.js';
import {build} from './build.js';
import {fauMat} from './beast.js';
import {scene} from './land.js';
import {SPIRITS} from './data.js';
import {site} from './layout.js';
import {TAU} from './anim.js';
// ---- 大溪之靈
export const dragon = {
  on: false,
  o: null,
  seg: [],
  t: 0,
  s: SPIRITS.find(s => s.id === 'wulixue'),
  dragon: true,
  al: 0,
  pos: V3(),
  y: 0,
  st: 'fly',
  calm: 0
};
// 身體是一條沿飛行路徑即時放樣的管子：鯉鱗、腹板畫在貼圖上，背鰭併在同一個幾何，一次繪製
const DN = 76,
  DR = 16,
  DF = 64,
  DL = 23,
  HS = 4.5,
  drad = u => HS * (lerp(0.186, 0.25, sm(0, 0.18, u)) * (1 - Math.pow(u, 1.7) * 0.86));
function scaleTex() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 256;
  const x = c.getContext('2d'),
    W = 512,
    H = 256;
  const g = x.createLinearGradient(0, 0, W, 0);
  for (const [t, h] of [
    [0, '#efeedd'],
    [0.13, '#e6ecdc'],
    [0.21, '#a9d3d2'],
    [0.3, '#4b95a3'],
    [0.41, '#276478'],
    [0.5, '#184a5e'],
    [0.59, '#276478'],
    [0.7, '#4b95a3'],
    [0.79, '#a9d3d2'],
    [0.87, '#e6ecdc'],
    [1, '#efeedd']
  ])
    g.addColorStop(t, h);
  x.fillStyle = g;
  x.fillRect(0, 0, W, H);
  const nx = 20,
    ny = 8,
    w = W / nx,
    h = H / ny;
  for (let j = ny + 1; j >= -1; j--)
    for (let i = -1; i <= nx; i++) {
      const cx = (i + 0.5 + (j & 1) * 0.5) * w,
        cy = j * h,
        q = cx / W;
      if (q < 0.185 || q > 0.815) continue;
      const e = Math.min(1, (Math.min(q, 1 - q) - 0.185) * 14);
      x.globalAlpha = e;
      const r = x.createRadialGradient(cx, cy + h * 0.1, w * 0.1, cx, cy + h * 0.1, w * 0.78);
      r.addColorStop(0, 'rgba(190,230,228,.20)');
      r.addColorStop(0.62, 'rgba(120,180,190,.10)');
      r.addColorStop(0.86, 'rgba(10,45,60,.10)');
      r.addColorStop(1, 'rgba(8,36,50,.62)');
      x.beginPath();
      x.moveTo(cx - w * 0.56, cy - h * 0.35);
      x.quadraticCurveTo(cx - w * 0.56, cy + h * 0.62, cx, cy + h * 0.98);
      x.quadraticCurveTo(cx + w * 0.56, cy + h * 0.62, cx + w * 0.56, cy - h * 0.35);
      x.closePath();
      x.fillStyle = r;
      x.fill();
      x.strokeStyle = 'rgba(8,40,54,.42)';
      x.lineWidth = 1.6;
      x.stroke();
    }
  x.globalAlpha = 1;
  for (let j = 0; j < 4; j++)
    for (const s of [0, 1]) {
      const y = j * 64 + 32,
        g = x.createLinearGradient(0, y - 16, 0, y + 16);
      g.addColorStop(0, 'rgba(70,100,100,0)');
      g.addColorStop(0.86, 'rgba(70,100,100,.42)');
      g.addColorStop(1, 'rgba(255,255,240,.25)');
      x.fillStyle = g;
      x.fillRect(s ? W * 0.82 : 0, y - 32, W * 0.18, 48);
    }
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}
export function buildDragon() {
  const g = new T.Group(),
    h = build('longtou');
  h.scale.setScalar(HS);
  g.add(h);
  dragon.o = h;
  const nv = DN * (DR + 1) + DF * 5,
    G_ = new T.BufferGeometry(),
    P_ = new Float32Array(nv * 3),
    N_ = new Float32Array(nv * 3),
    uv = new Float32Array(nv * 2),
    co = new Float32Array(nv * 4).fill(1), // 第四個是亮澤：背鱗像剛離水那樣反光，腹部和鰭是霧的
    ix = [];
  for (let i = 0; i < DN; i++)
    for (let j = 0; j <= DR; j++) {
      const k = i * (DR + 1) + j;
      uv[k * 2] = j / DR;
      uv[k * 2 + 1] = i * 0.4;
      const w = lerp(0.55, 0.8, sm(0, 7, i));
      co.set([w, w, w * 1.02, 0.75 * sm(0.2, 0.4, Math.min(j, DR - j) / DR)], k * 4);
      if (i < DN - 1 && j < DR) {
        const a = k,
          b = k + 1,
          c = k + DR + 1,
          d = c + 1;
        ix.push(a, c, b, b, c, d);
      }
    }
  for (let f = 0; f < DF; f++) {
    const o = DN * (DR + 1) + f * 5;
    for (let q = 0; q < 5; q++) {
      uv[(o + q) * 2] = 0.02;
      uv[(o + q) * 2 + 1] = 0.02;
      co.set(
        [
          [0.16, 0.4, 0.48, 0.2],
          [0.16, 0.4, 0.48, 0.2],
          [0.52, 0.84, 0.9, 0.2],
          [0.52, 0.84, 0.9, 0.2],
          [1.12, 1.14, 1.12, 0]
        ][q],
        (o + q) * 4
      );
    }
    ix.push(o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4);
  }
  const A = (n, a, s) => {
    const b = new T.BufferAttribute(a, s);
    G_.setAttribute(n, b);
    return b;
  };
  A('position', P_, 3).setUsage(T.DynamicDrawUsage);
  A('normal', N_, 3).setUsage(T.DynamicDrawUsage);
  A('uv', uv, 2);
  A('color', co, 4);
  G_.setIndex(ix);
  const m = new T.Mesh(G_, fauMat(scaleTex()));
  m.castShadow = true;
  m.frustumCulled = false;
  g.add(m);
  dragon.body = m;
  dragon.legs = [
    [0.17, 1],
    [0.17, -1],
    [0.6, 1],
    [0.6, -1]
  ].map(([u, s]) => {
    const o = build('longzhao'),
      k = u < 0.4 ? 3.5 : 3.0;
    o.scale.set(k * s, k, k);
    o.userData.at = {u, s};
    g.add(o);
    return o;
  });
  dragon.tail = build('longwei');
  dragon.tail.scale.setScalar(2.9);
  g.add(dragon.tail);
  dragon.seg = Array.from({length: 50}, () => ({position: V3()}));
  dragon.g = g;
  g.visible = false;
  scene.add(g);
}
const SM = site('summit'),
  path = (a, c) => {
    const r = lerp(40 + Math.sin(a * 2.3) * 13, 17, c),
      y = SM[2] + lerp(23 + Math.sin(a * 1.7) * 11, 17 + Math.sin(a * 2) * 2.5, c);
    return V3(SM[0] + Math.cos(a) * r, y, SM[1] + Math.sin(a) * r);
  };
const dp = V3(),
  dt_ = V3(),
  dr_ = V3(),
  du_ = V3(),
  dm = new T.Matrix4(),
  dw = V3();
export function updateDragon(dt) {
  if (!dragon.on) return;
  dragon.g.visible = true;
  dragon.t += dt * lerp(0.3, 0.34, dragon.calm);
  const a = dragon.t,
    c = dragon.calm,
    st = (lerp(0.052, 0.098, c) * DL) / (DN - 1);
  const wave = k => Math.sin(a * 6 - k * 0.27) * 1.15 * sm(0, 16, k),
    q = (k, o) => {
      o.copy(path(a - k * st, c));
      o.y += wave(k);
      return o;
    };
  const h = dragon.o;
  q(0, h.position);
  dw.copy(path(a + 0.1, c));
  dw.y += Math.sin(a * 4) * 0.6;
  h.lookAt(dw);
  h.rotateZ(Math.sin(a * 3) * 0.1);
  h.rotateX(Math.sin(a * 6) * 0.05);
  dragon.pos.copy(h.position);
  const P_ = dragon.body.geometry.attributes.position,
    N_ = dragon.body.geometry.attributes.normal,
    p = P_.array,
    n = N_.array,
    p0 = V3(),
    p1 = V3();
  dt_.set(0, 0, 1).applyQuaternion(h.quaternion);
  const back = V3()
    .copy(h.position)
    .addScaledVector(dt_, -0.12 * HS);
  let fi = 0;
  const F0 = DN * (DR + 1);
  for (let i = 0; i < DN; i++) {
    const u = i / (DN - 1),
      k = i + 1.4;
    q(k - 1, p0);
    q(k + 1, p1);
    q(k, dp);
    if (i < 5) {
      const w = sm(0, 5, i);
      dp.lerp(dw.copy(back).addScaledVector(dt_, 0), 1 - w);
      dp.addScaledVector(V3(0, 0, -1).applyQuaternion(h.quaternion), (1 - w) * i * 0.35);
    }
    dw.subVectors(p0, p1).normalize();
    if (i < 4) dw.lerp(V3(0, 0, 1).applyQuaternion(h.quaternion), 1 - i / 4).normalize();
    dr_.set(0, 1, 0).cross(dw).normalize();
    du_.crossVectors(dw, dr_);
    const r = drad(u),
      bk = Math.sin(a * 6 - k * 0.27 + 1.2) * 0.18;
    dr_.applyAxisAngle(dw, bk);
    du_.applyAxisAngle(dw, bk);
    for (let j = 0; j <= DR; j++) {
      const t = (j / DR - 0.5) * TAU,
        cs = Math.cos(t),
        sn = Math.sin(t),
        o = (i * (DR + 1) + j) * 3,
        ry = r * (cs > 0 ? 1.06 : 0.94),
        x = dr_.x * sn + du_.x * cs,
        y = dr_.y * sn + du_.y * cs,
        z = dr_.z * sn + du_.z * cs;
      p[o] = dp.x + dr_.x * sn * r + du_.x * cs * ry;
      p[o + 1] = dp.y + dr_.y * sn * r + du_.y * cs * ry;
      p[o + 2] = dp.z + dr_.z * sn * r + du_.z * cs * ry;
      n[o] = x;
      n[o + 1] = y;
      n[o + 2] = z;
    }
    if (i >= 4 && fi < DF) {
      const o = (F0 + fi * 5) * 3,
        hh = r * lerp(1.0, 1.5, Math.sin(fi * 1.9) * 0.5 + 0.5) * (1 - 0.25 * u),
        sw = Math.sin(a * 7 - i * 0.5) * 0.22 * hh,
        bw = 0.3 * lerp(1, 0.55, u) + 0.14,
        put = (q, f, up, side) => {
          const e = o + q * 3;
          p[e] = dp.x + dw.x * f + du_.x * up + dr_.x * side;
          p[e + 1] = dp.y + dw.y * f + du_.y * up + dr_.y * side;
          p[e + 2] = dp.z + dw.z * f + du_.z * up + dr_.z * side;
          n[e] = dr_.x * 0.7 + du_.x * 0.7;
          n[e + 1] = dr_.y * 0.7 + du_.y * 0.7;
          n[e + 2] = dr_.z * 0.7 + du_.z * 0.7;
        };
      put(0, bw, r * 0.98, 0);
      put(1, -bw, r * 0.98, 0);
      put(2, bw * 0.45, r + hh * 0.45, sw * 0.3);
      put(3, -bw * 1.7, r + hh * 0.45, sw * 0.3);
      put(4, -bw * 2.7, r + hh, sw);
      fi++;
    }
    for (const g of dragon.legs) {
      const e = g.userData.at;
      if (Math.round(e.u * (DN - 1)) !== i) continue;
      dm.makeBasis(dr_, du_, dw);
      g.quaternion.setFromRotationMatrix(dm);
      g.position
        .copy(dp)
        .addScaledVector(dr_, e.s * r * 0.62)
        .addScaledVector(du_, -r * 0.3);
      g.rotateX(0.35 + Math.sin(a * 6 + e.u * 9 + e.s * 0.9) * 0.28);
      g.rotateZ(e.s * 0.25);
    }
    const s = ((i * 50) / DN) | 0;
    dragon.seg[s].position.copy(dp);
    if (i === DN - 1) {
      dragon.tail.position.copy(dp);
      dm.makeBasis(dr_, du_, dw);
      dragon.tail.quaternion.setFromRotationMatrix(dm);
      dragon.tail.rotateY(Math.sin(a * 7 - 21) * 0.25);
    }
  }
  P_.needsUpdate = N_.needsUpdate = true;
}
