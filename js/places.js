// 聚落、店鋪、橋、碑與器物的擺放
import {H, T, V3, WORLD, clamp, lerp, nrm} from './core.js';
import {mats, toon} from './mat.js';
import {env} from './env.js';
import {MEADOW, STELES} from './data.js';
import {F, site} from './layout.js';
import {WEEDS, buildYard} from './yard.js';
import {CAN, P2, box, circle, clearGrass, deck, flushMask, loc, pathDist, scene, spots} from './land.js';
import {batchProps} from './batch.js';
import {castMesh} from './shadow.js';
import {lettering} from './type.js';
// ---- 聚落與器物
export const props = [];
export function put(n, x, z, rot = 0, o = {}) {
  const m = new T.Mesh(env[n].g, env[n].arch ? mats.arch : mats.prop),
    lo = env[n + '_L'];
  const y = o.y ?? H(x, z);
  m.position.set(x, y + (o.dy || 0), z);
  m.rotation.y = rot;
  if (o.n) m.quaternion.premultiply(new T.Quaternion().setFromUnitVectors(V3(0, 1, 0), o.n));
  m.scale.setScalar(o.s || 1);
  m.castShadow = true;
  m.receiveShadow = true;
  m.matrixAutoUpdate = false;
  m.updateMatrix();
  scene.add(m);
  let L = null;
  if (lo) {
    L = new T.Mesh(lo.g, m.material);
    L.position.copy(m.position);
    L.rotation.copy(m.rotation);
    L.scale.copy(m.scale);
    L.castShadow = L.receiveShadow = true;
    L.matrixAutoUpdate = false;
    L.updateMatrix();
    L.visible = false;
    scene.add(L);
  }
  // 船會動，不併進合批
  props.push({m, L, x, z, far: o.far || 260, move: n.endsWith('boat')});
  if (/^(smithy|pavilion|stall|gate|tower)/.test(n)) {
    const g = env[n].g;
    g.boundingBox || g.computeBoundingBox();
    const b = g.boundingBox,
      w = Math.max(b.max.x, -b.min.x) + 0.2,
      d = Math.max(b.max.z, -b.min.z) + 0.2;
    CAN.push({
      x,
      z,
      w,
      d,
      r2: w * w + d * d,
      c: Math.cos(rot),
      s: Math.sin(rot),
      y0: y + b.max.y * (n === 'tower' ? 0.52 : 0.58),
      y1: y + b.max.y + 0.15
    });
  }
  if (!['bridge', 'weir', 'boat', 'dock', 'banana', 'fence', 'stake'].some(k => n.startsWith(k)))
    clearGrass(x, z, o.b ? Math.max(o.b[0], o.b[1]) * 0.62 + 0.6 : n === 'camp' ? 3.2 : 1.8);
  if (o.b) box(x + (o.bo || 0) * Math.sin(rot), z + (o.bo || 0) * Math.cos(rot), o.b[0], o.b[1], rot, y + (o.bh || 6));
  if (o.r) circle(x, z, o.r, o.rh || 4);
  return m;
}
const Lm = (x, y, z) => spots.lights.push([x, y, z]);
// 在某一群的設計座標裡擺東西：同名函式自動換成世界座標
const at = (k, fn) => {
  const f = F(k),
    W1 =
      g =>
      (x, z, ...a) =>
        g(...f(x, z).slice(0, 2), ...a);
  fn({
    put: (n, x, z, r = 0, o) => put(n, ...f(x, z, r), o),
    house: (n, x, z, r) => houseW(n, ...f(x, z, r)),
    box: (x, z, w, d, r, h) => {
      const p = f(x, z, r);
      box(p[0], p[1], w, d, p[2], h);
    },
    circle: W1(circle),
    deck: (x, z, w, d, r, g) => {
      const p = f(x, z, r);
      deck(p[0], p[1], w, d, p[2], g);
    },
    Lm: (x, y, z) => {
      const p = f(x, z);
      Lm(p[0], y, p[1]);
    },
    H: (x, z) => H(...f(x, z).slice(0, 2)),
    plaque: (t, x, y, z, r, ...a) => {
      const p = f(x, z, r);
      plaque(t, p[0], y, p[1], p[2], ...a);
    },
    f
  });
};
let houseW;
export function buildProps() {
  const PI = Math.PI,
    s = WORLD.sites;
  // 各房型的碰撞 [寬,深,高,往前偏]、油燈 [x,z,高]、炊煙 [x,z,高]、簷廊 [寬,深,離中心,高]、簷下擋路的東西 [x,z,半徑,高]
  const HOUSE = {
    house_thatch: {
      b: [6.4, 4.4, 4.4, 0],
      lamp: [0.86, 2.24, 2.04],
      smoke: [1.6, -0.7, 4.0],
      porch: [6.6, 1.05, 2.55, 0.16],
      c: [
        [2.35, 2.68, 0.45, 0.9],
        [-1.98, 2.62, 0.5, 0.7],
        [-2.95, 2.7, 0.3, 0.5]
      ]
    },
    house_thatch2: {
      b: [7.9, 4.3, 4.3, 0],
      lamp: [-0.3, 2.16, 2.0],
      smoke: [3.6, -0.4, 2.9],
      porch: [5.6, 1.05, 2.5, 0.16, -1.15],
      c: [
        [3.62, 1.95, 0.55, 0.6],
        [-3.55, 2.62, 0.3, 0.7],
        [-2.75, 2.5, 0.45, 0.7],
        [2.5, 1.9, 0.4, 0.7]
      ]
    },
    house_stone: {
      b: [6.2, 4.5, 4.5, 0],
      lamp: [0.78, 2.3, 1.9],
      smoke: [1.4, -0.7, 4.1],
      porch: [6.4, 1.05, 2.6, 0.16],
      c: [
        [2.2, 2.5, 0.55, 1],
        [-2.0, 2.4, 0.3, 0.7],
        [1.12, 2.62, 0.25, 0.7]
      ]
    },
    house_tile: {
      b: [7.7, 4.8, 4.6, 0],
      lamp: [1.28, 2.46, 2.24],
      smoke: [1.6, -0.7, 4.3],
      c: [
        [-3.05, 2.95, 0.55, 1],
        [2.3, 2.95, 0.55, 0.6],
        [4.2, 0.2, 0.55, 0.8]
      ]
    },
    teahouse: {
      b: [6.7, 4.5, 4.4, 0],
      lamp: [0.92, 2.3, 1.96],
      smoke: [2.1, -0.4, 3.9],
      porch: [6.8, 1.25, 2.65, 0.16],
      c: [
        [2.8, 2.9, 0.4, 0.9],
        [-1.95, 2.95, 0.55, 0.7],
        [-2.85, 2.8, 0.28, 0.7]
      ],
      open: 1
    },
    clothshop: {
      b: [6.7, 4.5, 4.4, 0],
      lamp: [0.92, 2.3, 1.96],
      porch: [6.8, 1.25, 2.65, 0.16],
      c: [
        [2.8, 2.9, 0.4, 0.8],
        [2.0, 2.95, 0.55, 0.7],
        [-2.8, 2.85, 0.35, 0.5]
      ],
      open: 1
    },
    shop: {b: [8.0, 4.3, 4.6, 0], porch: [8.1, 2.25, 3.22, 0.21], open: 1}
  };
  houseW = (n, x, z, r) => {
    const h = HOUSE[n],
      y = H(x, z),
      L = loc(x, z, r);
    put(n, x, z, r, {b: h.b.slice(0, 2), bh: h.b[2], far: 420});
    // 牆腳掃不到的地方長草：四個屋角與屋後，每棟不一樣
    const [hw, hd] = [h.b[0] / 2 + 0.28, h.b[1] / 2 + 0.24];
    [
      [-hw, -hd],
      [hw, -hd],
      [-hw, hd - 0.9],
      [hw, hd - 1.5],
      [-hw * 0.4, -hd - 0.05],
      [hw * 0.55, -hd - 0.05],
      [-hw - 0.05, -hd * 0.3],
      [hw + 0.05, hd * 0.1]
    ].forEach(([a, b], i) => {
      const k = Math.abs(Math.sin(x * 12.9 + z * 7.1 + i * 3.7));
      if (k > 0.24) WEEDS.push([...L(a, b), k * 6.28, 0.7 + k * 0.6]);
    });
    if (n === 'shop') {
      for (const s of [-1, 1]) {
        const [a, b] = L(s * 2.57, 2.2);
        box(a, b, 2.5, 0.85, r, y + 1.25);
      }
      for (const k of [-3.7, -1.33, 1.33, 3.7]) {
        const [a, b] = L(k, 4.07);
        circle(a, b, 0.13, 2.6);
      }
      for (const [a, b, q] of [
        [-3.0, 2.8, 0.5],
        [2.9, 2.75, 0.6],
        [2.0, 2.8, 0.35]
      ])
        circle(...L(a, b), q, 1);
      for (const k of [-1.33, 1.33]) {
        const [a, b] = L(k, 4.0);
        spots.lights.push([a, y + 2.32, b, 1.2]);
      }
    }
    for (const [a, b, q, t] of h.c || []) circle(...L(a, b), q, t);
    if (h.porch) {
      const [w, d, o, t, ox] = h.porch;
      deck(...L(ox || 0, o), w, d, r, () => y + t);
    }
    if (h.lamp) {
      const [a, b] = L(h.lamp[0], h.lamp[1]);
      spots.lights.push([a, y + h.lamp[2], b, 0.95]);
    }
    if (h.smoke) {
      const [a, b] = L(h.smoke[0], h.smoke[1]);
      spots.smoke.push([a, y + h.smoke[2], b, 0]);
    }
  };
  // 渡口：東岸渡船頭（指南溪匯入景美溪處）與西岸木柵上岸處
  const dockAt = (k, x, z, r) =>
    at(k, ({put, deck, Lm}) => {
      put('dock', x, z, r, {y: 1.45, far: 380});
      deck(x + Math.sin(r) * 3.7, z + Math.cos(r) * 3.7, 2.3, 8.2, r, () => 2.12);
      Lm(x + Math.sin(r) * 6.9 + Math.cos(r) * 1.35, 3.7, z + Math.cos(r) * 6.9 - Math.sin(r) * 1.35);
    });
  dockAt('ferry', -14, -55.5, PI);
  dockAt('north', -34, -115, 0);
  at('ferry', ({put}) => {
    spots.boat = put('boat', -10.6, -69, 0.25, {y: 0.04, far: 400});
    put('sign', -20.5, -46, 0.4, {r: 0.2});
    put('pavilion', -5, -45, -2.6, {b: null, far: 400});
    put('shrine', -24, -43.5, 0.6, {b: [1.7, 1.5], bh: 2});
  });
  at('north', ({put}) => spots.boats.push(put('boat', -40.5, -105.5, -0.3, {y: 0.04, far: 400})));
  spots.boats.push(put('boat', -196, 17, 1.7, {y: 0.04, far: 400}), put('boat', -30, -352, 0.9, {y: 0.04, far: 400}));
  // 紅頭船：平底單桅的河船，靠在渡船頭上游裝茶，順流往大稻埕。船與跳板都走得上去
  {
    const x = -106.4,
      z = -84.5;
    spots.boats.push(put('redboat', x, z, 0, {y: 0.02, far: 520}));
    deck(x, z, 2.5, 8.4, 0, () => 0.36);
    deck(x + 3.05, z - 1.55, 4.1, 0.62, 0, lx => 0.75 - 0.161 * lx);
    circle(x, z + 1.05, 0.2, 7);
    for (const s of [-1, 1]) box(x + s * 1.24, z - 1.55, 0.14, 2.5, 0, 1.7);
  }
  // 打鐵寮：渡口對岸的路邊（光緒十八年古契有「鐵寮下」）。柱子與器物各自擋路，中間走得進去
  {
    const x = -156,
      z = -62,
      r = 2.75,
      y = H(x, z),
      L = loc(x, z, r);
    put('smithy', x, z, r, {far: 420});
    clearGrass(x, z, 3.6);
    for (const [a, b, q] of [
      [-2.2, 1.45, 0.14],
      [2.2, 1.45, 0.14],
      [-2.2, -1.45, 0.14],
      [2.2, -1.45, 0.14],
      [0, -1.45, 0.14],
      [-0.05, 0.45, 0.36],
      [-0.95, 0.42, 0.28],
      [-1.8, -0.1, 0.42]
    ]) {
      const p = L(a, b);
      circle(p[0], p[1], q, 2.2);
    }
    for (const [a, b, w, d] of [
      [-1.15, -0.78, 1.4, 1.1],
      [0.15, -0.92, 1.3, 0.6],
      [0, -1.44, 4.4, 0.18],
      [1.35, 0.95, 1.2, 0.36]
    ]) {
      const p = L(a, b);
      box(p[0], p[1], w, d, r, y + 1.2);
    }
    const f = L(-1.15, -0.62);
    spots.forge = [f[0], y + 0.92, f[1]];
    const s = L(-1.15, -0.75);
    spots.smoke.push([s[0], y + 2.95, s[1], 1]);
    Lm(f[0], y + 1.3, f[1]);
  }
  // 番仔公舘旁的土地公祠（指南路三段巷內，道光年間已有）
  put('shrine', 53, -85.5, PI * 0.98, {b: [1.7, 1.5], bh: 2});
  // 炮仔林市集
  at('market', ({put, house, H, Lm, f}) => {
    house('house_thatch2', -68, -20, 1.35);
    put('banyan_trunk', -42, -9, 0, {r: 1.4, far: 500});
    const bl = new T.Mesh(env.banyan_leaf.g, mats.leaf),
      bp = f(-42, -9);
    bl.position.set(bp[0], H(-42, -9), bp[1]);
    bl.castShadow = true;
    scene.add(bl);
    Lm(-50, H(-50, -25) + 1.9, -25);
  });
  // 炮仔林山腳的店：茶館與布疋雜貨（文史工作室「內湖大字段」：茶館、酒肆、雜貨、布疋、中藥）
  for (const [n, x, z, r] of [
    ['茶館', -91, -9.5, PI],
    ['布疋', -66.5, -28, -PI / 2]
  ]) {
    houseW(n === '茶館' ? 'teahouse' : 'clothshop', x, z, r);
    const L = loc(x, z, r),
      p = L(-3.5, 3.7);
    banner(n[0], p[0], p[1], r + 0.12, n === '茶館' ? '#efe6cf' : '#2f4d6b', n === '茶館' ? '#2a211a' : '#f1ead8');
  }
  for (const [x, z, r] of [
    [-94, -14.2, 0.2],
    [-89.2, -14.6, 1.7]
  ])
    put('teaset', x, z, r, {b: [1.2, 2.0], bh: 1});
  // 木柵庄
  at('village', ({put, house, H, plaque}) => {
    house('house_tile', -96, -206, 0.1);
    house('house_thatch2', -120, -194, 1.0);
    house('house_thatch', -68, -204, -0.5);
    house('shop', -60, -180, -PI / 2);
    house('house_thatch', -124, -172, 1.5);
    house('house_tile', -88, -160, PI);
    plaque('頂店', -60, H(-60, -180) + 2.25, -180, -PI / 2, 1.66, 0.4, 4.5);
    put('tower', -116, -152, 0.6, {b: [2.6, 2.6], bh: 9, far: 500});
    put('hay', -134, -184, 0, {r: 1.2});
    put('tray', -104, -186, 0.3, {b: [3.6, 1.5], bh: 1});
    put('shrine', -110, -212, 0.5, {b: [1.7, 1.5], bh: 2});
  });
  {
    const v = site('village'),
      st = [];
    for (let a = -36; a < 176; a += 6.05) {
      if (Math.abs(a - 45) < 5.2 || a > 150) continue;
      const t = (a * PI) / 180,
        x = v[0] + Math.cos(t) * 42.5,
        z = v[1] + Math.sin(t) * 42.5;
      st.push([x, z, -t + PI / 2]);
    }
    for (const [x, z, r] of st) put('stake', x, z, r, {dy: -0.1, b: [4.5, 0.5], bh: 2.4, far: 420});
    const gx = v[0] + Math.cos(PI / 4) * 42.5,
      gz = v[1] + Math.sin(PI / 4) * 42.5;
    put('gate', gx, gz, PI / 4, {far: 500});
    for (const k of [-1, 1]) circle(gx + Math.cos(PI / 4) * 2 * k, gz - Math.sin(PI / 4) * 2 * k, 0.35);
    Lm(gx, H(gx, gz) + 3, gz);
    plaque('木柵', gx, H(gx, gz) + 3.15, gz, PI / 4, 1.62, 0.46, 0.135);
  }
  // 下崙尾
  at('luenwei', ({put, house}) => {
    house('house_thatch2', -262, -190, 0.2);
    house('house_thatch', -278, -176, 1.3);
    put('shrine', -236, -168, -0.8, {b: [1.7, 1.5], bh: 2});
  });
  // 霧裡薛圳：《淡水廳志》「鯉魚山腳築陂」，在溪流轉彎處攔水，圳頭在右岸（埤腹）
  {
    const M = WORLD.main;
    let k = 0;
    M.forEach((p, i) => {
      if (Math.hypot(p[0] + 390, p[1] - 92) < Math.hypot(M[k][0] + 390, M[k][1] - 92)) k = i;
    });
    const p = M[k],
      a = M[k - 1],
      b = M[k + 1],
      l = Math.hypot(b[0] - a[0], b[1] - a[1]),
      tx = (b[0] - a[0]) / l,
      tz = (b[1] - a[1]) / l,
      nx = -tz,
      nz = tx,
      r = Math.atan2(-nz, nx);
    for (const s of [-1, 1]) put('weir', p[0] + nx * 7.3 * s, p[1] + nz * 7.3 * s, r + s * 0.06, {y: 0, far: 400, s: 0.82});
    const s = nz < 0 ? 1 : -1,
      q = [p[0] + nx * s * 15.6 + tx * -1.5, p[1] + nz * s * 15.6 + tz * -1.5];
    put('sluice', q[0], q[1], r, {dy: -0.1, b: [2.9, 0.7], bh: 3});
  }
  // 番仔公館
  at('rent', ({put, box, circle, deck, Lm, H, f}) => {
    const x = 170,
      z = 39,
      r = 0,
      y = H(x, 52);
    put('manor', x, z - 2, r, {y, b: [8.9, 4.9], far: 460});
    box(x - 5.6, z + 2.6, 3.7, 6.3, 0, y + 4.2);
    box(x + 5.6, z + 2.6, 3.7, 6.3, 0, y + 4.2);
    for (const s of [-1, 1]) {
      box(x + s * 3.05, z + 6.6, 3.1, 0.42, 0, y + 1.4);
      circle(x + s * 1.38, z + 6.6, 0.32, 2.2);
    }
    deck(x, z + 3.05, 7.6, 7, 0, () => y + 0.07);
    clearGrass(...f(x, z + 4.4).slice(0, 2), 3.7); // 石埕裡只有縫裡的短草（模型上的），不長成片的草
    box(x + 2.2, z + 1.5, 1.3, 0.85, 0, y + 0.8);
    Lm(x - 1.3, y + 2.4, z + 0.7);
    Lm(x + 1.3, y + 2.4, z + 0.7);
  });
  // 指南宮
  at('temple', ({put, house, box, circle, deck, Lm, H, plaque, f}) => {
    const x = 259.5,
      z = 40,
      r = -PI / 2,
      y = H(x, z);
    put('temple', x, z, r, {far: 700});
    box(x + 0.7, z, 7.3, 4.2, r, y + 5.4);
    deck(x, z, 9.55, 7.15, r, () => y + 0.47);
    deck(x - 3.78, z, 3.2, 0.6, r, () => y + 0.3);
    deck(x - 4.25, z, 3.2, 0.6, r, () => y + 0.15);
    box(x - 1.95, z, 2.1, 0.7, r, y + 1.35);
    for (const k of [-4.55, 4.55]) circle(x - 4.6, z + k, 0.1, 5);
    circle(x - 5.6, z, 0.65, 1.2);
    for (const k of [-3.3, -1.35, 1.35, 3.3]) circle(x - 2.6, z + k, 0.16);
    Lm(x - 2.8, y + 2.5, z - 2.3);
    Lm(x - 2.8, y + 2.5, z + 2.3);
    plaque('指南宮', x, y + 2.6, z, r, 2.24, 0.47, 2.83);
    {
      const q = f(x - 5.6, z);
      spots.incense = [q[0], y + 1.2, q[1]];
    }
    house('house_thatch', 261, 24.5, -0.9);
    put('pavilion', 246, 32, 0.9, {far: 400});
  });
  // 樟湖
  at('zhang', ({put, house, circle}) => {
    house('house_stone', -117, 211, 0.5);
    house('house_tile', -120, 226, 1.1);
    put('vat', -86.2, 238.6, 0.2, {r: 1.85, rh: 1});
    circle(-83.6, 237.6, 1.25, 0.8);
    put('dyecloth', -84, 226, 0.9, {b: [5.6, 0.5], bh: 3});
    put('dyecloth', -82, 232, 0.7, {b: [5.6, 0.5], bh: 3});
    put('still', -106, 246, 2.9, {b: [4.2, 1.8], bh: 2});
  });
  // 茶亭、草湳、內彎、頭廷溪
  at('pavil', ({put}) => put('pavilion', -60, 112, -1.4, {far: 400}));
  at('caonan', ({house}) => {
    house('house_stone', 30, 376, 0.8);
  });
  {
    const n = s.neiwan;
    houseW('house_stone', n[0] - 4, n[1] - 6, 0.5);
    put('banana', n[0] - 9, n[1] - 3, 1, {r: 0.25, s: 1.2});
  }
  at('zoo', ({house}) => house('house_thatch2', 306, -268, -0.6));
  {
    const n = s.summit;
    put('shrine', n[0] - 6, n[1] + 4, 2.2, {b: [1.7, 1.5], bh: 2});
  }
  // 貓空壺穴
  // 貓空壺穴：岩盤交錯排在寬淺的溪床上，節理照正北方位擺，跟著溪床的坡度傾斜
  {
    const C = WORLD.creek,
      [i0, i1] = WORLD.rockbed;
    for (let i = i0, k = 0; i <= i1; i += 3, k++) {
      const p = C[i],
        a = C[i - 2],
        b = C[i + 2],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]),
        tx = (b[0] - a[0]) / l,
        tz = (b[1] - a[1]) / l,
        sl = (a[2] - b[2]) / l,
        sd = k % 2 ? 1 : -1,
        e = k % 3 === 2 ? 0.95 : 0.56,
        x = p[0] - tz * sd * p[3] * e,
        z = p[1] + tx * sd * p[3] * e,
        q = 0.86 + ((k * 7) % 5) * 0.07;
      if (pathDist(x, z) < 3.4) continue;
      put('pothole' + ((k >> 1) % 2), x, z, k % 4 < 2 ? 0 : Math.PI, {y: p[2] - 0.13, s: q, far: 180, n: V3(sl * tx, 1, sl * tz).normalize()});
      deck(
        x,
        z,
        4.1 * q,
        5.6 * q,
        0,
        (u, v) => p[2] - 0.13 + 0.36 * q - sl * (u * tx + v * tz) - 0.5 * Math.max(0, Math.hypot(u / 2.45, v / 3.35) / q - 0.72)
      );
    }
  }
  // 香蕉
  for (const [k, L] of Object.entries({
    market: [
      [-74, -24],
      [-73, -27]
    ],
    village: [
      [-126, -200],
      [-62, -210],
      [-128, -168]
    ],
    luenwei: [
      [-284, -172],
      [-268, -196]
    ],
    zhang: [[-126, 232]],
    caonan: [[24, 370]],
    rent: [[186, 48]],
    zoo: [[312, -270]]
  }))
    at(k, ({put}) => L.forEach(([x, z]) => put('banana', x, z, x * 1.7, {r: 0.25, s: 1.2})));
  // 木柵庄：頂店一帶已有店鋪，屋子沿著庄埕圍起來
  houseW('house_thatch', -206.5, -91, 2.25);
  houseW('house_thatch2', -150.5, -98.5, -1.75);
  houseW('house_tile', -168.5, -141.5, -0.35);
  houseW('house_thatch', -216.5, -139, 0.75);
  // 屋邊的日常：水井、舂臼石磨、菜圃、晾衣竹篙。[種類, 屋的位置與朝向, 相對位置, 轉角]
  for (const [k, L] of Object.entries({
    village: [
      ['well', -98, -187, 0, 0, 0, 0.6],
      ['vegplot', -120, -194, 1.0, -6.4, 0.3, 0],
      ['mortar', -120, -194, 1.0, 2.3, 3.5, 0.4],
      ['laundry', -68, -204, -0.5, -1.5, 5.0, 0.1],
      ['vegplot', -68, -204, -0.5, 6.4, 0.2, 0],
      ['vegplot', -124, -172, 1.5, -6.5, 0.4, 0],
      ['laundry', -124, -172, 1.5, -1.2, 5.0, -0.1],
      ['mortar', -88, -160, PI, -2.4, 4.1, 0.2]
    ],
    luenwei: [
      ['well', -268, -182, 0, 0, 0, 0],
      ['vegplot', -262, -190, 0.2, 6.4, 0.4, 0],
      ['laundry', -262, -190, 0.2, -1.8, 5.1, 0],
      ['mortar', -278, -176, 1.3, 2.3, 3.6, 0.3],
      ['vegplot', -278, -176, 1.3, -6.4, 0.2, 0]
    ],
    zhang: [
      ['vegplot', -117, 211, 0.5, -6.6, 0.2, 0],
      ['laundry', -117, 211, 0.5, 1.2, 5.2, 0.1],
      ['mortar', -120, 226, 1.1, -2.4, 4.0, 0.3]
    ],
    caonan: [],
    zoo: [
      ['vegplot', 306, -268, -0.6, -6.4, 0.3, 0],
      ['laundry', 306, -268, -0.6, 1.4, 5.1, 0],
      ['well', 306, -268, -0.6, 6.6, 2.6, 0]
    ]
  }))
    at(k, ({put, circle, box}) => {
      for (const [n, x, z, r, lx, lz, dr] of L) {
        const [X, Z] = loc(x, z, r)(lx, lz),
          R = r + dr,
          q = loc(X, Z, R);
        if (n === 'vegplot') put(n, X, Z, R, {b: [4.0, 4.3], bh: 0.62, far: 150});
        else {
          put(n, X, Z, R, {far: 130});
          if (n === 'well') circle(X, Z, 0.72, 0.7);
          else if (n === 'mortar') {
            circle(X, Z, 0.34, 0.6);
            const p = q(1.15, 0);
            circle(p[0], p[1], 0.44, 0.9);
          } else
            for (const e of [-1, 1]) {
              const p = q(e * 1.75, 0);
              circle(p[0], p[1], 0.16, 2);
            }
        }
      }
    });
  put('vegplot', 372.5, 287.5, 0.3, {b: [4, 4.3], bh: 0.62, far: 150});
  // 埕、農具、柴堆、豬稠、市集的攤子：見 yard.js
  buildYard(props, put);
  // 橋：山路跨越溪澗之處
  const cr = [];
  for (const k in WORLD.paths) {
    const p = WORLD.paths[k];
    for (const [c, w0] of [
      [WORLD.creek, 1],
      [WORLD.rill, 0.62]
    ]) {
      let best = null;
      for (let i = 1; i < p.length - 1; i++) {
        const [d, j] = P2(c, p[i][0], p[i][1]);
        if (d < c[j][3] * 1.05 && (!best || d < best.d)) best = {d, i, j};
        else if (best && d > c[j][3] * 2) {
          cr.push([p, best, c, w0]);
          best = null;
        }
      }
      if (best) cr.push([p, best, c, w0]);
    }
  }
  const done = [];
  for (const [p, b, c, w0] of cr) {
    // 沿路細分找出真正跨溪心的一點，再往兩邊量到岸上，決定橋的中心與長度
    let bd = 1e9,
      x = 0,
      z = 0,
      tx = 0,
      tz = 1;
    for (let i = Math.max(1, b.i - 1); i <= Math.min(p.length - 1, b.i + 2); i++) {
      const a = p[i - 1],
        e = p[i],
        l = Math.hypot(e[0] - a[0], e[1] - a[1]) || 1;
      for (let k = 0; k < 12; k++) {
        const X = lerp(a[0], e[0], k / 12),
          Z = lerp(a[1], e[1], k / 12),
          d = P2(c, X, Z)[0];
        if (d < bd) {
          bd = d;
          x = X;
          z = Z;
          tx = (e[0] - a[0]) / l;
          tz = (e[1] - a[1]) / l;
        }
      }
    }
    if (done.some(q => Math.hypot(q[0] - x, q[1] - z) < 14)) continue;
    done.push([x, z]);
    const wl = c[P2(c, x, z)[1]][2],
      bank = s => {
        for (let d = 0.5; d < 9; d += 0.25) if (H(x + tx * d * s, z + tz * d * s) > wl + 0.22) return d;
        return 5;
      },
      f = bank(1),
      g = bank(-1),
      L = (f + g) / 2 + 0.9,
      sc = clamp(L / 5.5, 0.62, 1.25);
    x += (tx * (f - g)) / 2;
    z += (tz * (f - g)) / 2;
    const r = Math.atan2(tx, tz),
      y0 = Math.max(wl + 0.15, (H(x + tx * L, z + tz * L) + H(x - tx * L, z - tz * L)) / 2) - 0.98 * sc;
    put('bridge', x, z, r, {y: y0, s: sc, far: 340});
    deck(x, z, 2.1 * sc, 11.4 * sc, r, (lx, lz) => y0 + sc * (1.0 + 0.5 * Math.cos(clamp(lz / sc / 11, -0.5, 0.5) * PI)));
  }
  // 營火：休息點
  for (const [k, x, z] of [
    ['ferry', -6, -41],
    ['village', -79.5, -172.5],
    ['zhang', -102, 232],
    ['temple', 243.5, 49.5],
    ['caonan', 42, 366],
    ['luenwei', -252, -172],
    ['rent', 160, 64]
  ]) {
    const [a, b] = F(k)(x, z);
    put('camp', a, b, 0, {r: 0.55, rh: 0.5, n: nrm(a, b, 0.9)});
    spots.camps.push([a, H(a, b), b]);
  }
  {
    const [x, z, lip, pool, tx, tz, hw] = WORLD.fall,
      r = Math.atan2(tx, tz),
      L = loc(x, z, r),
      B = (lx, lz, w, d, y) => {
        const p = L(lx, lz);
        box(p[0], p[1], w, d, r, y);
        deck(p[0], p[1], w + 0.3, d + 0.3, r, u => y + (lx ? 0.16 + 0.055 * Math.max(0, Math.abs(lx + u) - hw) : 0));
      };
    put('fall', x, z, r, {y: pool, far: 240});
    for (const q of [-1, 1]) B(q * (hw + 2.3), -1.2, 4.4, 2.5, lip + 0.06);
    B(0, -1.45, hw * 2, 2.6, lip - 0.2);
  }
  for (const t of STELES) {
    put('stele', t.x, t.z, steleRot(t), {b: [1, 0.6], bh: 1.8});
  }
  put('stele', MEADOW.x, MEADOW.z, 0.4, {b: [1, 0.6], bh: 1.8, s: 0.8});
  inscribe();
}
// 收租的館舍只刻「公館」：舊地名前面那個字是當時漢人對原住民的他稱，不立在場景裡
const CARVED = {rent: '公館'};
const SERIF = '"Noto Serif TC","Songti TC",serif';
/** 寫了字的貼圖：px 是字的大小，draw(g) 從空白畫起，設計用的字型到了會再畫一次 */
function sign(w, h, px, text, draw) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d'),
    map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 4;
  lettering(`900 ${px}px "Noto Serif TC"`, text, () => {
    g.clearRect(0, 0, w, h);
    g.globalAlpha = 1;
    g.font = `900 ${px}px ${SERIF}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    draw(g);
    map.needsUpdate = true;
  });
  return map;
}
/** 把地名刻在每一座碑的正中間：全部的字畫在同一張圖上，只多一份材質 */
function inscribe() {
  const n = STELES.length,
    W_ = STELES.map(t => [...(CARVED[t.id] || t.n)]);
  const map = sign(64 * n, 320, 54, W_.flat().join(''), g =>
    W_.forEach((s, i) => {
      const d = Math.min(66, 306 / s.length);
      s.forEach((ch, k) => {
        const X = 64 * i + 32,
          Y = 160 + (k - (s.length - 1) / 2) * d;
        // 右下一道亮邊、上面一層褪色的硃砂，像刻進石頭裡
        g.fillStyle = 'rgba(214,206,186,.55)';
        g.fillText(ch, X + 1.6, Y + 1.8);
        g.fillStyle = 'rgba(84,42,34,.86)';
        g.fillText(ch, X, Y);
      });
    })
  );
  const mat = toon(
    {vertexColors: false, map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1},
    {key: 'plq'}
  );
  STELES.forEach((t, i) => {
    const q = new T.PlaneGeometry(0.2, 1),
      u = q.attributes.uv;
    for (let k = 0; k < 4; k++) u.setX(k, (i + u.getX(k)) / n);
    q.translate(0, 0.84, 0.101);
    const m = new T.Mesh(q, mat);
    m.position.set(t.x, H(t.x, t.z), t.z);
    m.rotation.y = steleRot(t);
    m.updateMatrix();
    m.matrixAutoUpdate = false;
    scene.add(m);
    props.push({m, L: null, x: t.x, z: t.z, far: 46});
  });
}
const steleRot = t => (t.id === 'ferry' ? 2.2 : t.x > 200 || t.z > 0 ? -0.6 : 0.5);
// 匾額
/** 布招：竹竿挑著一塊布，寫一個字 */
export function banner(t, x, z, rot, bg, fg) {
  const tx = sign(128, 192, 92, t, g => {
    g.fillStyle = bg;
    g.fillRect(0, 0, 128, 192);
    g.globalAlpha = 0.1;
    g.fillStyle = '#3a2a18';
    for (let i = 0; i < 64; i++) g.fillRect(0, i * 3 + (i % 2), 128, 1);
    g.globalAlpha = 1;
    g.fillStyle = fg;
    g.fillText(t, 64, 98);
  });
  const y = H(x, z),
    pg_ = new T.PlaneGeometry(0.56, 0.84, 4, 6),
    q = pg_.attributes.position;
  for (let i = 0; i < q.count; i++) q.setZ(i, Math.sin(q.getX(i) * 9 + q.getY(i) * 3) * 0.03 * (0.5 - q.getY(i)));
  pg_.computeVertexNormals();
  const m = new T.Mesh(pg_, toon({vertexColors: false, map: tx, side: T.DoubleSide}, {key: 'plq'}));
  m.position.set(x + Math.cos(rot) * 0.36, y + 2.28, z - Math.sin(rot) * 0.36);
  m.rotation.y = rot;
  m.castShadow = true;
  scene.add(m);
  const G = [];
  for (const [r, h, X, Y, k] of [
    [0.032, 3.0, 0, 1.4, 0],
    [0.018, 0.82, 0.34, 2.74, 1]
  ]) {
    const p = new T.CylinderGeometry(r * 0.85, r, h, 6);
    if (k) p.rotateZ(PI_ / 2);
    p.translate(X, Y, 0);
    G.push(p);
  }
  for (const p of G) {
    const n = p.attributes.position.count,
      a = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) a.set([0.55, 0.5, 0.26], i * 3);
    p.setAttribute('color', new T.BufferAttribute(a, 3));
    const s = new T.Mesh(p, mats.char);
    s.position.set(x, y, z);
    s.rotation.y = rot;
    s.castShadow = true;
    scene.add(s);
  }
  circle(x, z, 0.1, 2);
}
const PI_ = Math.PI;
export function plaque(txt, x, y, z, rot, w, h, off) {
  const q = Math.round((512 * h) / w),
    n = txt.length;
  const t = sign(512, q, Math.round(q * 0.74), txt, g => {
    g.fillStyle = '#d9c28e';
    g.fillRect(0, 0, 512, q);
    g.fillStyle = '#2a211a';
    [...txt].reverse().forEach((t, i) => g.fillText(t, ((512 * (i + 0.5)) / n) * 0.86 + 36, q * 0.53));
  });
  const m = new T.Mesh(new T.PlaneGeometry(w, h), toon({vertexColors: false, map: t}, {key: 'plq'}));
  m.position.set(x + Math.sin(rot) * off, y, z + Math.cos(rot) * off);
  m.rotation.y = rot;
  scene.add(m);
}
// 遠處的房子換成簡化模型（面數約 1/10）
export let lodNear = 62;
export const setPropLod = v => (lodNear = v);
let farK = 1;
/** 吃力時把器物消失的距離縮短 */
export const setPropFar = k => (farK = k);
export function cullProps(p) {
  for (const o of props) {
    // 沒有做山脊遮蔽：量過只省 1% 的三角形，跑步和滑翔時卻會慢一拍才出現
    const d = Math.hypot(o.x - p.x, o.z - p.z),
      v = d < o.far * farK;
    if (o.L) {
      const n = d < lodNear * (o.near || 1) + (o.m.visible ? 4 : 0);
      o.m.visible = v && n;
      o.L.visible = v && !n;
    } else o.m.visible = v;
  }
}
export function finishProps() {
  flushMask();
  for (const o of props) {
    if (!o.m.geometry.boundingBox) o.m.geometry.computeBoundingBox(); // batch.js 合批時要用
    if (!o.move) continue;
    // 船停著的時候影子照不動的東西處理（搖晃只有幾公分），開走了才每幀重畫
    const h = o.m.position.clone(),
      away = () => o.m.position.distanceToSquared(h) > 0.3;
    o.m._sh = 1;
    o.m._mv = away;
    castMesh(o.m.geometry, o.m.material, [o.m.matrix.clone()], {move: away});
  }
  batchProps(props);
}
