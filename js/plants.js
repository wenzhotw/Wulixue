// 樹林、茶園、菁園、灌木、岩石、芒草、林下植物：擺在哪裡、近中遠各用什麼
import {H, PATHS, V3, WORLD, clamp, lerp, nrm, rng} from './core.js';
import {mats} from './mat.js';
import {env} from './env.js';
import {arrived} from './geo.js';
import {blocked, circle, creekDist, mask, pathDist, riverDist, spots, water} from './land.js';
import {iset} from './sets.js';
import {tussock} from './grass.js';
import {cards, crownOf, dapple, foliage, leafAtlas, longer, merge, pack, soup, taper, tubes, warp, weld} from './leaf.js';
import {addKind, bakeKinds, setFar} from './impostor.js';
import {alocasia, ginger, hydrangea, palm, shrub, silvergrass, vines} from './flora.js';
import {NPCS, STELES} from './data.js';
const PI2 = Math.PI;
// 刻意留空的地方：看得到河谷的山頭，不長樹和灌木
export const CLEAR = [
  [-47, -20, 7],
  [-46, -32, 11],
  [-40, -46, 13],
  [-54, -46, 11],
  [-16, 62, 9],
  [-3, 64, 12],
  [12, 62, 14],
  [28, 60, 12]
];
const kept = (x, z, m = 0) => !CLEAR.some(c => (c[0] - x) ** 2 + (c[1] - z) ** 2 < (c[2] + m) ** 2);
export const HIDE = [
  [-27, -81, 7],
  [29, -48, 7],
  [40, 19, 6],
  [-92, -95, 7],
  [55, 30, 6],
  [-153, -35, 7],
  [124, -54, 5],
  [-71, -138, 7],
  [51, -111, 6],
  [-308, -65, 5],
  [49, -318, 5],
  [-209, -194, 7],
  [-307, -105, 6],
  [81, -111, 7],
  [312, 337, 7],
  [2, 233, 8],
  [54, 281, 5],
  [91, 284, 8],
  [207, 236, 8],
  [-40, 259, 5],
  [-8, 306, 6],
  [-43, 297, 5],
  [16, 216, 5],
  [347, 204, 6],
  [325, 196, 5],
  [340, 262, 5],
  [300, 156, 6],
  [216, 152, 5],
  [143, 11, 5],
  [97, -19, 8],
  [-33, -124, 6],
  [-54, -113, 8],
  [159, 23, 5],
  [111, 43, 6],
  [192, 42, 6],
  [-386, -65, 7],
  [313, 66, 5],
  [299, 209, 6],
  [45, 291, 5],
  [211, 47, 8],
  [-86, -114, 7],
  [-34, -315, 5],
  [-248, 30, 8],
  [0, 269, 6],
  [222, 253, 5],
  [-188, -187, 6],
  [143, 126, 6]
];
// 樹冠由下往上、由內往外：下緣偏冷偏暗，頂上的新葉偏暖偏亮
const tone = (s, cr) =>
  warp(s, (p, n, c, i) => {
    if (s.b[i]) return;
    const y = clamp((p[1] - cr[0]) / cr[2] / 2 + 0.5),
      l = lerp(0.86, 1.2, y);
    c[0] *= l * lerp(0.92, 1.1, y);
    c[1] *= l * lerp(0.98, 1.03, y);
    c[2] *= l * lerp(1.12, 0.84, y);
  });
// 碑、人站的地方、聚落：旁邊不長新的樹和灌木
let keep;
function vacant(x, z) {
  keep ??= [
    ...STELES.map(s => [s.x, s.z, 6]),
    ...Object.values(NPCS).map(s => [s.x, s.z, 7]),
    ...Object.values(WORLD.sites).map(s => [s[0], s[1], s[3] * 0.8 + 3])
  ];
  return keep.every(k => (k[0] - x) ** 2 + (k[1] - z) ** 2 > k[2] * k[2]);
}
let own = 0; // WORLD.trees 裡原有的長度，後面是補種的
/**
 * 在林地的空隙補一層中小型的樹。原本每株佔八十幾平方公尺，樹冠只蓋住三成，從空中看像果園。
 * 直接接在 WORLD.trees 後面：地面快取會照這份清單畫樹腳的落葉與暗部，所以最好在 dressTerrain 之前呼叫；
 * 沒人先呼叫的話 buildPlants 會自己補。回傳原有的長度
 */
export function fillForest() {
  const t = WORLD.trees;
  if (own) return own;
  own = t.length;
  const X = rng(1893),
    C = 8,
    G = new Map(),
    put = (x, z) => {
      const k = Math.floor(x / 4) * 4096 + Math.floor(z / 4);
      (G.get(k) || G.set(k, []).get(k)).push([x, z]);
    },
    free = (x, z) => {
      const a = Math.floor(x / 4),
        b = Math.floor(z / 4);
      for (let i = -1; i < 2; i++)
        for (let j = -1; j < 2; j++) for (const p of G.get((a + i) * 4096 + b + j) || []) if ((p[0] - x) ** 2 + (p[1] - z) ** 2 < 15.2) return false;
      return true;
    };
  for (let i = 0; i < own; i += 4) put(t[i], t[i + 1]);
  for (let i = -434; i < 426; i += C)
    for (let j = -434; j < 426; j += C)
      for (let n = 0; n < 3; n++) {
        const x = i + X() * C,
          z = j + X() * C;
        if (mask(x, z)[2] < 0.5 || !free(x, z)) continue;
        if (pathDist(x, z) < 4.4 || wet(x, z) || !kept(x, z, 4) || !vacant(x, z)) continue;
        if (HIDE.some(h => (h[0] - x) ** 2 + (h[1] - z) ** 2 < (h[2] + 2.5) ** 2)) continue;
        const e = X(),
          k = e < 0.3 && creekDist(x, z) < 15 ? 3 : e < 0.62 ? 1 : 0;
        put(x, z);
        t.push(x, z, k, 0.62 + X() * 0.32);
        break;
      }
  return own;
}
export function buildPlants(q, rn) {
  const hi = q.shadow > 1024;
  fillForest();
  leafAtlas(hi ? 512 : 256, Math.min(4, rn.capabilities.getMaxAnisotropy()));
  for (const n in env)
    // 葉片貼圖搬到新圖集的左半（晚一點才載到的模型，到了再搬）
    if (env[n].g)
      arrived(env[n].g, ({attributes: {uv: u}}) => {
        if (u) for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * 0.5);
      });
  const R = rng(21),
    sp = [[], [], [], []],
    tr = WORLD.trees,
    g = n => env[n].g,
    X = rng(1891),
    E = rng(1894); // 補種的樹另用一組，原有的樹樣子不變
  // ---- 樹：四種，每種再分幾個樹形。位置與擋路的範圍不變，新增的變化用另一組亂數
  const old = [];
  for (let i = 0; i < tr.length; i += 4) {
    const Q = i < own ? R : E,
      [x, z, k, s] = [tr[i], tr[i + 1], tr[i + 2], tr[i + 3]],
      v = 0.86 + Q() * 0.26,
      w = Q();
    const nn = nrm(x, z),
      gd = Math.hypot(nn.x, nn.z) / nn.y;
    if (gd > 0.98 || !kept(x, z)) continue;
    const rr = [0.62, 0.42, 0.8, 0.3][k] * s;
    let y0 = H(x, z);
    for (let a = 0; a < 6; a++) y0 = Math.min(y0, H(x + Math.cos(a * 1.047) * rr, z + Math.sin(a * 1.047) * rr));
    // 補種的樹擠在大樹之間爭光，長得瘦高：樹冠和大樹齊，人走在底下看得出去
    old.push({
      x,
      z,
      y: y0 - 0.12,
      r: Q() * 6.28,
      s: s * [1.25, 1.18, 1.0, 0.95][k], // 樟與江某的模型比較小，放大到樹冠蓋得住五成多的林地
      h: i < own || k === 3 ? 0.88 + Q() * 0.3 : (0.84 + Q() * 0.26) / s,
      v,
      w,
      k,
      nn
    });
    if (k !== 3) circle(x, z, [0.5, 0.32, 0.5][k] * s);
    else circle(x, z, 0.25);
  }
  for (const o of old) sp[o.k].push(tree(o, X));
  trees(q, sp, hi, X);
  // ---- 茶園、菁園、灌木、岩石
  const at = (a, s) => a.map(([x, z]) => ({x, z, y: H(x, z) - 0.05, r: R() * 6.28, s: s * (0.85 + R() * 0.3)})),
    tea = at(WORLD.tea, 1.5),
    indigo = at(WORLD.indigo, 1.35);
  const bush = [],
    fern = [],
    rock = [[], [], []];
  for (let i = 0; i < q.scatter; i++) {
    const x = (R() - 0.5) * 850,
      z = (R() - 0.5) * 850,
      m = mask(x, z);
    if (m[1] > 0.1) continue;
    const n = nrm(x, z),
      rd = riverDist(x, z);
    if (rd < 22 && rd > 15 && R() < 0.55) {
      rock[i % 3].push({x, z, y: H(x, z) - 0.1, r: R() * 6.28, s: 0.25 + R() * 0.7, c: [1.1, 1.08, 1.05]});
      continue;
    }
    if (rd < 20) continue;
    if (!kept(x, z)) continue;
    if (m[2] > 0.45) {
      (R() < 0.55 ? fern : bush).push({x, z, y: H(x, z) - 0.06, r: R() * 6.28, s: 0.8 + R() * 0.8, tilt: n});
    } else if (m[0] > 0.3 && R() < 0.1) bush.push({x, z, y: H(x, z) - 0.06, r: R() * 6.28, s: 0.6 + R() * 0.6, tilt: n});
    else if (n.y < 0.86 && R() < 0.3 && n.y > 0.76) {
      const s = 0.8 + R() * 1.7;
      rock[i % 3].push({x: x - n.x * s * 0.42, z: z - n.z * s * 0.42, y: H(x, z) - n.y * s * 0.42, r: R() * 6.28, s, tilt: n, c: [1.12, 1.06, 0.94]});
    }
  }
  for (const c of [WORLD.creek, WORLD.rill])
    for (const p of c) {
      if (Math.abs(p[0]) > 440 || Math.abs(p[1]) > 440) continue;
      for (let k = 0; k < 2; k++) {
        if (R() < 0.35) continue;
        const a = R() * 6.28,
          d = p[3] * (0.55 + R() * 0.75),
          x = p[0] + Math.cos(a) * d,
          z = p[1] + Math.sin(a) * d,
          s = 0.3 + R() * 0.85;
        if (H(x, z) > p[2] + 0.55) continue;
        const y = Math.min(H(x + s * 0.7, z), H(x - s * 0.7, z), H(x, z + s * 0.7), H(x, z - s * 0.7), H(x, z));
        rock[(R() * 3) | 0].push({x, z, y: y - 0.1, r: R() * 6.28, s});
        if (s > 0.8 && pathDist(x, z) > 2.6) circle(x, z, s * 0.75, s * 0.7);
      }
      if (R() < 0.5) {
        const a = R() * 6.28,
          d = p[3] * (1.3 + R() * 0.8);
        const fx = p[0] + Math.cos(a) * d,
          fz = p[1] + Math.sin(a) * d;
        if (H(fx, fz) > p[2] + 0.15) fern.push({x: fx, z: fz, y: H(fx, fz), r: R() * 6.28, s: 0.9 + R() * 0.8});
      }
    }
  rock.forEach(r =>
    r.forEach(o => {
      if (o.s > 1.2 && pathDist(o.x, o.z) > 2.4) circle(o.x, o.z, o.s * 0.8, o.s);
    })
  );
  // 石板古道：坡陡的山路鋪踏石，一次實例化畫完
  const sl = [[], []];
  for (const p of PATHS) {
    if (!['tea', 'mao'].includes(p.k)) continue;
    let ac = 0;
    for (let i = 1; i < p.s.length; i++) {
      const a = p.s[i - 1],
        b = p.s[i],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      for (ac += l; ac >= 0.56; ac -= 0.56) {
        const t = 1 - ac / l,
          x = lerp(a[0], b[0], t),
          z = lerp(a[1], b[1], t);
        if (b[5] < 0.17 + 0.1 * R() || b[3] < 0.95) continue;
        const k = R() < 0.5 ? 0 : 1,
          o = (R() - 0.5) * 0.16;
        sl[k].push({
          x: x + Math.cos(b[4]) * o,
          z: z - Math.sin(b[4]) * o,
          y: H(x, z) + 0.015,
          r: b[4] + (R() < 0.5 ? PI2 : 0) + (R() - 0.5) * 0.14,
          s: 1 + R() * 0.22,
          c: [0.92 + R() * 0.16, 0.92 + R() * 0.16, 0.92 + R() * 0.14]
        });
      }
    }
  }
  sl.forEach((a, k) => a.length && iset(a, [{to: q.low * 1.25, geos: [[g('slab' + k), mats.arch, false]]}]));
  under(q, {tea, indigo, bush, fern, rock, R, X, hi, cover: q.shadow ? canopy(old) : null});
  if (q.shadow) tussock(q);
  bakeKinds(rn, hi ? 3 : 2);
}
// 頭上有多少枝葉（0～1）：把附近樹冠的面積換成這一點被遮到的機率。
// 近處的林下植物真的落在樹蔭裡，替身不收影子，就用這個數減掉直射光；不然走進林子，二十公尺外的灌木會突然變亮
function canopy(L) {
  const G = new Map(),
    C = 12,
    R0 = 7;
  for (const o of L) {
    const k = Math.floor(o.x / C) * 4096 + Math.floor(o.z / C);
    (G.get(k) || G.set(k, []).get(k)).push([o.x, o.z, [3.4, 2.3, 2.9, 2.6][o.k] * o.s]);
  }
  return (x, z) => {
    const a = Math.floor(x / C),
      b = Math.floor(z / C);
    let t = 0;
    for (let i = -1; i < 2; i++)
      for (let j = -1; j < 2; j++)
        for (const [X, Z, r] of G.get((a + i) * 4096 + b + j) || [])
          t += (r / R0) ** 2 * clamp((R0 + r - Math.hypot(X - x, Z - z)) / (2 * Math.min(r, R0)));
    return 1 - Math.exp(-1.3 * t); // 陽光斜照，穿過的枝葉比正上方多
  };
}
// 一棵樹的樣子：高矮胖瘦、傾斜、葉色。c 是乘在固有色上的倍率
function tree({x, z, y, r, s, h, v, w, k, nn}, X) {
  const a = X() * 6.28,
    // 山坡上的樹往坡外傾，平地上隨意歪一點
    l = (k === 2 ? 0.03 : 0.075) * X(),
    lean = k === 3 ? 0.05 : 0.16,
    tilt = V3(Math.cos(a) * l + nn.x * lean, 1, Math.sin(a) * l + nn.z * lean).normalize(),
    // 同一片山坡的樹色相近，遠看才有一塊一塊的層次
    n = 0.5 + 0.5 * Math.sin(x * 0.021 + Math.sin(z * 0.017) * 2.3) * Math.cos(z * 0.019 + Math.sin(x * 0.013) * 1.9),
    b = v * lerp(0.9, 1.08, n),
    e = X();
  let c = [1, 1, 1],
    sx = s,
    sy = s * h,
    vr = 0;
  if (k === 0) {
    if (e < 0.24) {
      // 香楠：樹形較瘦高，春天展新葉，淡黃綠色
      sx *= 0.84;
      sy *= 1.1;
      c = [1.13, 1.14, 0.74];
    } else if (e < 0.31)
      c = [1.3, 0.94, 0.7]; // 紅楠：新芽帶紅
    else if (e < 0.5) c = [0.84, 0.92, 0.88];
    else if (e < 0.72) vr = 1;
    if (w > 0.75) c = [c[0] * 1.1, c[1], c[2] * 0.88];
  } else if (k === 1) {
    if (e < 0.34) vr = 1;
    else if (e < 0.5) c = [1.12, 1.08, 0.8];
    else if (e < 0.7) c = [0.82, 0.92, 0.9];
  } else if (k === 2) {
    if (e < 0.4) c = [1.1, 1.02, 0.8];
    sy *= 0.94 + 0.2 * X();
  } else if (e < 0.4) c = [1.08, 1.04, 0.86];
  return {x, z, y, r, s: sx, sy, tilt, vr, c: c.map(t => t * b)};
}
// 地圖外圈的山坡也有林子：照外圈地形的格子撒，走不到，只用來看，所以一個替身就是一叢四五棵。
// 回傳 {x,y,z,r,s,tilt 坡度}
function ring(X) {
  const out = [],
    {ring, seg, h: fh} = WORLD.far,
    P = (j, i) => {
      const t = (i / seg) * 4,
        sd = Math.min(3, t | 0),
        f = (t - sd) * 2 - 1,
        [ex, ez] =
          i === seg
            ? [-1, -1]
            : [
                [f, -1],
                [1, f],
                [-f, 1],
                [-1, -f]
              ][sd],
        k = j / ring,
        r = 450 + Math.pow(k, 1.75) * 2300,
        cr = Math.hypot(ex, ez),
        q = 450 + (r - 450) / (1 - k + cr * k);
      return [ex * q, ez * q, fh[j * (seg + 1) + i] - (j ? 0.25 : 0)];
    };
  for (let j = 0; j < 12; j++)
    for (let i = 0; i < seg; i++) {
      const a = P(j, i),
        b = P(j, i + 1),
        c = P(j + 1, i),
        d = P(j + 1, i + 1),
        ux = b[0] - a[0],
        uz = b[1] - a[1],
        vx = c[0] - a[0],
        vz = c[1] - a[1],
        det = ux * vz - uz * vx || 1,
        // 這一格的坡度 dy/dx、dy/dz
        gx = ((b[2] - a[2]) * vz - (c[2] - a[2]) * uz) / det,
        gz = ((c[2] - a[2]) * ux - (b[2] - a[2]) * vx) / det;
      for (let n = (Math.abs(det) / 95) * (j < 7 ? 1 : 0.7) + X(); n >= 1; n--) {
        const u = X(),
          v = X(),
          m = k => lerp(lerp(a[k], b[k], u), lerp(c[k], d[k], u), v),
          [x, z, y] = [m(0), m(1), m(2)],
          f = 0.5 + 0.5 * Math.sin(x * 0.019 + 1.3) * Math.cos(z * 0.023 + x * 0.007);
        // 盆地與溪谷平原是田，山坡越高越密
        if (Math.max(Math.abs(x), Math.abs(z)) < 454 || y < 5 || X() > f * 0.35 + Math.min(0.85, y / 32)) continue;
        out.push({x, z, y: y - 0.7, r: X() * 6.28, s: 0.8 + X() * 0.5, tilt: {x: gx, y: 1, z: gz}});
      }
    }
  return out;
}
// ---- 樹的近、中、遠三種版本
// 近：原本的樹幹與每一片葉；中：細管樹幹＋放大的葉簇；遠：把「樹幹＋放大的葉簇」烘成替身。
// 遠景用放大的葉簇而不是原葉，葉子才不會小到糊成一團，遠看仍是一筆一筆的
function trees(q, sp, hi, Y) {
  const g = n => env[n].g,
    D0 = q.t0 * 0.72,
    D1 = q.t0 * 1.5,
    FAR = q.t2 * 2,
    m0 = foliage({hole: 1}),
    far = [], // 各樹種的中景幾何，拼樹叢用
    X = rng(77031),
    // 按黃金比例跳著挑，每一團葉子都均勻地少一些
    some = f => i => (i * 0.6180339887) % 1 < f,
    // 放大的葉簇往樹冠中心收一點，外緣才和近景的樹冠一樣大
    pull = (s, cr, k) =>
      cards(
        s,
        () => true,
        1,
        c => {
          c[0] *= k;
          c[1] = cr[0] + (c[1] - cr[0]) * k;
          c[2] *= k;
        }
      ),
    mk = (
      list,
      t,
      l,
      {sides = 5, segs = 4, pz = 0.8, el = [0.09, 0.62, 2], thin = 0, n1 = 52, grow = 1.95, in: k = 0.86, wide = 1, b, extra, dim = [0.82, 0.8]} = {}
    ) => {
      if (!list.length) return;
      // 樹冠比模型再寬一點，相鄰的樹才接得起來
      if (wide > 1)
        l = warp(l, p => {
          p[0] *= wide;
          p[2] *= wide;
        });
      const cr = crownOf(l);
      // 近景抽掉三分之一的葉簇、其餘放大：頂點少，葉子也比較像畫筆點出來的
      if (thin) l = cards(l, some(0.667), thin);
      b = b || pull(cards(l, some((n1 * 6) / l.i.length), grow), cr, k);
      const near = merge(t, dapple(tone(extra ? merge(l, extra) : l, cr), X, 0.12, 0.16)),
        big = dapple(tone(extra ? merge(b, extra) : b, cr), X, 0.24, 0.4),
        G0 = pack(near, cr),
        lite = tubes(t, sides, segs),
        G1 = pack(merge(lite, big), cr),
        fs = merge(t, big),
        // 中景與替身都不收影子，直射光照枝葉互相遮到多少打折，換級時才一樣亮（沒有影子的畫質不必）
        [dm, df] = q.shadow ? dim : [1, 0.95],
        m1 = foliage({lite: true, dim: dm}),
        id = addKind(pack(fs, cr), fs, cr, {ppm: [14, 17, 22][q.atlas], az: 12, el, pz, bias: 0.22 * cr[1], dim: df});
      far.push([lite, big]);
      setFar(id, FAR * 0.86, FAR);
      iset(
        list,
        [
          {to: D0, cap: 260, geos: [[G0, m0]]},
          {to: D1, cap: 700, geos: [[G1, m1]]},
          {to: FAR, imp: id}
        ],
        {fade: 1, ...(q.shadow ? {cast: [G1, m1], castR: q.shR * 1.25} : {})}
      );
      (window.__lod ??= []).push([id, G0.attributes.position.count, G1.attributes.position.count]);
    },
    bark = (n, b = 1) => weld(soup(g(n + '_trunk'), b)),
    leaf = n => soup(g(n + '_leaf')),
    pick = (k, v) => sp[k].filter(o => o.vr === v);
  // n1、grow、in 是中景留幾片葉簇、放大幾倍、往樹冠中心收多少；dim 是中景與替身的直射光打幾折。換了樹的模型要重調：
  // 目標是中景和近景的投影面積相同、外緣齊平、差不多亮（同一個鏡頭各畫一張，疊起來比）
  // 樟樹：甲是原形；乙是林緣的老樟，樹冠低而寬、往一側伸，缺一角，掛著藤
  const ct = taper(bark('camphor')),
    cl = leaf('camphor'),
    bend = p => {
      const h = Math.max(0, p[1] - 1);
      p[0] += 0.05 * h ** 1.5;
      if (p[1] > 3) {
        const k = 1 + 0.12 * Math.min(1, (p[1] - 3) / 2);
        p[0] *= k;
        p[2] *= k;
        p[1] = 3 + (p[1] - 3) * 0.86;
      }
    },
    gap = s => cards(warp(s, bend), (i, c) => !(c[0] < -1.1 && c[1] < 5.1));
  mk(pick(0, 0), ct, cl, {thin: 1.3, wide: 1.16, n1: 56, grow: 1.3, in: 0.94});
  mk(pick(0, 1), warp(ct, bend), gap(cl), {
    thin: 1.28,
    wide: 1.08,
    grow: 1.3,
    in: 0.94,
    extra: vines(X, [
      [3.3, 4.5, 0.4, 1.3, 2.1],
      [2.6, 4.3, -1.7, 1.2, 1.7],
      [1.0, 4.2, 2.6, 1.3, 2.3],
      [-0.6, 4.5, -2.7, 1.2, 1.9],
      [2.4, 4.4, 1.9, 1.1, 1.4]
    ])
  });
  // 江某：甲單幹；乙是從基部分成兩幹的
  const jt = taper(bark('jiangmou'), 0.8, 0.5),
    jl = leaf('jiangmou'),
    twin = (s, k, a, l, ox, oz) =>
      warp(s, (p, n) => {
        const c = Math.cos(a),
          d = Math.sin(a),
          [x, y, z] = [p[0] * k, p[1] * k, p[2] * k],
          [u, v, w] = n;
        p[0] = x * c + z * d + ox + l * Math.max(0, y) * 0.9;
        p[1] = y;
        p[2] = -x * d + z * c + oz + l * Math.max(0, y) * 0.35;
        n[0] = u * c + w * d;
        n[2] = -u * d + w * c;
        n[1] = v;
      }),
    two = s => merge(twin(s, 0.92, 0, -0.13, -0.12, 0), twin(s, 0.72, 2.3, 0.24, 0.16, 0.08));
  mk(pick(1, 0), jt, jl, {thin: 1.28, wide: 1.16, n1: 42, grow: 1.25, in: 0.95, dim: [0.75, 0.74]});
  mk(pick(1, 1), two(jt), two(jl), {segs: 3, thin: 1.26, wide: 1.1, n1: 60, grow: 1.45, in: 0.94, dim: [0.78, 0.76]});
  // 竹叢與筆筒樹
  mk(sp[2], bark('bamboo', 0.8), leaf('bamboo'), {sides: 3, segs: 4, pz: 0.5, n1: 50, grow: 1.65, in: 0.93, dim: [0.62, 0.6]});
  const fl = weld(leaf('fern'));
  mk(sp[3], bark('fern'), fl, {sides: 6, segs: 3, pz: 0.4, dim: [1, 0.9], b: longer(fl) || weld(soup(g('fern_leafL')))});
  // 外圈山坡的樹叢：用上面幾種樹的中景幾何拼成一叢，烘成一張
  const put = ([t, b], x, z, a, k, h, [r, g_, b_]) => {
      const c = Math.cos(a),
        d = Math.sin(a);
      return warp(merge(t, b), (p, n, col, i) => {
        const [X_, , Z_] = p;
        p[0] = (X_ * c + Z_ * d) * k + x;
        p[1] *= k * h;
        p[2] = (-X_ * d + Z_ * c) * k + z;
        const [u, , w] = n;
        n[0] = u * c + w * d;
        n[2] = -u * d + w * c;
        col[0] *= r;
        col[1] *= g_;
        col[2] *= b_;
      });
    },
    grove = merge(
      put(far[0], -4.6, 1.4, 0.4, 1.05, 0.95, [0.95, 0.98, 0.95]),
      put(far[2], -0.6, -2.6, 2.1, 1.08, 1.02, [1.06, 1.05, 0.85]),
      put(far[0], 3.4, 1.0, 3.9, 0.92, 1.12, [1.1, 1.08, 0.8]),
      put(far[2], 0.4, 3.4, 5.2, 0.82, 0.9, [0.86, 0.94, 0.92]),
      put(far[1], 6.6, -2.4, 1.2, 0.84, 0.9, [0.9, 0.95, 0.9]),
      put(far[2], -7.4, -2.2, 0.9, 0.78, 1, [1, 1, 0.9])
    ),
    gc = crownOf(grove),
    gid = addKind(pack(grove, gc), grove, gc, {ppm: 8, az: 8, el: [0.09, 0.5, 2], pz: 0.35, bias: 0.5, slope: 1}),
    list = ring(Y);
  setFar(gid, FAR * 1.25, FAR * 1.45);
  iset(list, [{to: FAR * 1.45, imp: gid}], {top: 9.5, rad: 11, slope: 1});
  window.__ring = list.length;
}
// ---- 矮的植物與岩石：近處用模型，過了二十來公尺就換成替身，所以可以看得比以前遠
function under(q, {tea, indigo, bush, fern, rock, R, X, hi, cover}) {
  const N1 = q.low * 0.28,
    K = q.low / 75,
    low = foliage({wind: 0.14, w0: 0.5, near: [1.5, 3.7], see: 1, hole: 1}),
    mk = (
      list,
      s,
      {
        far = 180,
        mat = low,
        ppm = [24, 32, 44][q.atlas],
        az = 8,
        el = [0.12, 0.62, 2],
        wind = 0.14,
        w0 = 0.5,
        cast = 0,
        pz = 0.7,
        n1 = N1,
        bias = 0.15
      } = {}
    ) => {
      if (!list.length) return;
      if (cover) for (const v of list) v.u = cover(v.x, v.z);
      const cr = crownOf(s, false),
        G = pack(s, cr),
        id = addKind(G, s, cr, {ppm, az, el, wind, w0, pz, bias: bias * cr[1]}),
        f = far * K;
      setFar(id, f * 0.8, f);
      iset(
        list,
        [
          {to: n1, cap: 900, geos: [[G, mat]]},
          {to: f, imp: id}
        ],
        {fade: 1, ...(cast && q.shadow ? {cast: [G, mat], castR: cast} : {})}
      );
      (window.__lod ??= []).push([id, G.attributes.position.count, 0]);
    },
    m = n => {
      const s = soup(env[n].g);
      return tone(s, crownOf(s, false));
    };
  mk(tea, m('tea'), {far: 330});
  mk(indigo, m('indigo'), {far: 220});
  mk(bush, m('bush'), {far: 210});
  mk(fern, weld(m('fernlow')), {far: 130});
  // 岩石只有頂點色，近處仍用原本的材質
  rock.forEach((r, i) => {
    if (!r.length) return;
    const g = env['rock' + i].g,
      s = soup(g),
      cr = crownOf(s, false),
      b = q.low * 0.6,
      f = 300 * K,
      id = addKind(pack(s, cr), s, cr, {ppm: q.atlas > 1 ? 30 : 22, az: 8, el: [0.25, 0.6, 2], wind: 0, pz: 0.7, bias: 0});
    setFar(id, f * 0.85, f);
    iset(r, [
      {to: b, cap: 200, geos: [[g, mats.prop, q.shadow > 0]]},
      {to: f, imp: id}
    ]);
  });
  broadleaf(q, mk);
  forestFloor(X, mk);
  // 五節芒：近處是帶白色中肋的葉與花序，可以藏身；提筆時鏡頭前的會淡掉
  const it = [];
  for (const [x, z, r] of HIDE)
    for (let i = 0; i < r * r * 1.15; i++) {
      const a = R() * 6.28,
        d = Math.sqrt(R()) * r,
        X = x + Math.cos(a) * d,
        Z = z + Math.sin(a) * d;
      if (water(X, Z) > H(X, Z) - 0.1) continue;
      it.push({x: X, z: Z, y: H(X, Z) - 0.05, r: R() * 6.28, s: 0.8 + R() * 0.4});
    }
  const n1 = q.low * 0.3;
  mk(it, silvergrass(rng(456)), {
    far: 300,
    n1,
    mat: foliage({wind: 0.5, w0: 0.3, near: [0.9, 2.5], see: 1, alpha: 0.38}),
    wind: 0.5,
    w0: 0.3,
    pz: 0.5
  });
}
// 姑婆芋與月桃：位置沿用原本的亂數，物靈與任務會用到 spots
function broadleaf(q, mk) {
  const R = rng(77),
    A = [[], []],
    B = [[], []],
    used = [];
  for (let i = 0; i < q.scatter * 2.2; i++) {
    const x = (R() - 0.5) * 850,
      z = (R() - 0.5) * 850,
      m = mask(x, z);
    if (m[1] > 0.05 || m[0] + m[2] < 0.35) continue;
    const n = nrm(x, z);
    if (n.y < 0.76) continue;
    const h = H(x, z);
    if (water(x, z) > h - 0.15 || riverDist(x, z) < 22) continue;
    const pd = pathDist(x, z),
      cd = creekDist(x, z);
    if (pd < 1.7 || blocked(x, h + 0.4, z) || !kept(x, z)) continue;
    const wet = cd < 11,
      fo = m[2] > 0.5;
    if ((fo && R() < 0.2) || (wet && R() < 0.75)) {
      A[i & 1].push({x, z, y: h - 0.03, r: R() * 6.28, s: 0.85 + R() * 0.75, tilt: n, c: [0.9 + R() * 0.2, 0.92 + R() * 0.16, 0.9 + R() * 0.15]});
    } else if ((m[2] > 0.18 && m[2] < 0.62 && h > 4 && R() < 0.5) || (h > 4 && pd < 9 && R() < 0.35)) {
      if (used.some(u => (u[0] - x) ** 2 + (u[1] - z) ** 2 < 20)) continue;
      used.push([x, z]);
      B[i & 1].push({x, z, y: h - 0.05, r: R() * 6.28, s: 0.85 + R() * 0.45, c: [0.94 + R() * 0.12, 0.95 + R() * 0.1, 0.95]});
    }
  }
  const n1 = q.low * 0.2;
  A.forEach((a, i) => mk(a, alocasia(i), {far: 130, n1}));
  B.forEach((a, i) => mk(a, ginger(i), {far: 150, n1}));
  spots.ginger = B.flat().map(o => [o.x, o.z]);
  spots.alocasia = A.flat().map(o => [o.x, o.z]);
}
// 離水太近不長：河岸二十公尺內、溪圳一倍半寬以內。河溪的點先放進 16 公尺的格子，查一次只比幾個點
const wet = (() => {
  const G = new Map(),
    put = (L, f) => {
      for (const p of L) {
        const r = f(p),
          e = [p[0], p[1], r * r];
        for (let i = Math.floor((p[0] - r) / 16); i <= Math.floor((p[0] + r) / 16); i++)
          for (let j = Math.floor((p[1] - r) / 16); j <= Math.floor((p[1] + r) / 16); j++) {
            const k = i * 4096 + j;
            (G.get(k) || G.set(k, []).get(k)).push(e);
          }
      }
    };
  put(WORLD.main, p => Math.max(20, p[3] * 1.9));
  put(WORLD.creek, p => p[3] * 1.5);
  put(WORLD.rill, p => p[3] * 1.5);
  const [px, pz, rx, rz] = WORLD.pond;
  return (x, z) =>
    ((x - px) / rx) ** 2 + ((z - pz) / rz) ** 2 < 1.1 ||
    (G.get(Math.floor(x / 16) * 4096 + Math.floor(z / 16)) || []).some(e => (e[0] - x) ** 2 + (e[1] - z) ** 2 < e[2]);
})();
// 林下的山棕、林緣的闊葉灌木、潮濕處的華八仙。避開路、聚落、碑與人站的地方
function forestFloor(X, mk) {
  const P = [],
    B = [],
    Y = [],
    tall = s => ({s, sy: s * (0.9 + X() * 0.45)});
  for (let i = 0; i < 46000; i++) {
    const x = (X() - 0.5) * 868,
      z = (X() - 0.5) * 868,
      e = X(),
      m = mask(x, z);
    if (m[1] > 0.05 || m[2] < 0.12) continue;
    const pd = pathDist(x, z);
    if (pd < 2.4 || wet(x, z)) continue;
    const n = nrm(x, z),
      h = H(x, z);
    if (n.y < 0.7 || blocked(x, h + 0.4, z) || !vacant(x, z) || !kept(x, z, 7)) continue;
    const c = 0.9 + X() * 0.2,
      o = {x, z, y: h - 0.08, r: X() * 6.28};
    if (m[2] > 0.5) {
      if (e < 0.17) P.push({...o, s: 0.72 + X() * 0.5, tilt: V3(n.x * 0.5, 1, n.z * 0.5).normalize(), c: [c, c, c]});
      // 幼樹與灌木：越往林子深處越高
      else if (e < 0.5) B.push({...o, ...tall(0.8 + X() * 1.05), c: [c * 0.95, c, c * 0.92]});
      else if (e < 0.52 && (pd < 9 || creekDist(x, z) < 14)) Y.push({...o, s: 0.85 + X() * 0.55, c: [c, c, c]});
    } else {
      if (e < 0.3) B.push({...o, ...tall(0.7 + X() * 0.7), c: [c * 1.12, c * 1.06, c * 0.9]});
      else if (e < 0.33 && h > 4) Y.push({...o, s: 0.8 + X() * 0.5, c: [c, c, c]});
      else if (e < 0.37) P.push({...o, s: 0.6 + X() * 0.4, c: [c, c, c]});
    }
  }
  mk(P, palm(rng(31)), {far: 200, cast: 15, pz: 0.5});
  mk(B, dapple(shrub(rng(32)), rng(34), 0.2, 0.35), {far: 230, cast: 15});
  mk(Y, hydrangea(rng(33)), {far: 140, cast: 12});
  window.__floor = [P.length, B.length, Y.length];
}
export const inHide = (x, z) => HIDE.some(h => (h[0] - x) ** 2 + (h[1] - z) ** 2 < h[2] * h[2]);
