// 驗算：用遊戲實際的解碼程式還原 assets/pack/，和 assets/*.js 的原始資料逐一比對。bundle.py 最後會自動執行
// 用法：node blender/bundle_check.mjs [assets/pack] [-v]
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import {fileURLToPath, pathToFileURL} from 'url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'),
  dir = process.argv[2] && !process.argv[2].startsWith('-') ? path.resolve(process.argv[2]) : path.join(root, 'assets/pack'),
  verbose = process.argv.includes('-v');
const D = await import(pathToFileURL(path.join(root, 'js/worker-decode.js'))),
  load = f => import(pathToFileURL(f) + '?' + Date.now()),
  man = (await load(path.join(dir, 'manifest.js'))).default,
  src = f => load(path.join(root, 'assets', f)),
  // 審閱用的另一包（沒有就略過）
  told = path.join(path.dirname(dir), 'told'),
  rev = fs.existsSync(path.join(told, 'manifest.js'))
    ? (await load(path.join(told, 'manifest.js'))).default
    : {units: {}, env: {}, humans: {meta: {}}, fauna: {meta: {}}};
/** 同一種資料的所有來源檔（main 以外的看長相認）；後面的檔蓋掉前面同名的 */
async function all(kind, main) {
  const o = new Map(),
    more = fs
      .readdirSync(path.join(root, 'assets'))
      .filter(f => f.endsWith('.js') && !['terrain.js', 'models.js', 'humans.js', 'fauna.js'].includes(f));
  for (const f of [main, ...more.sort()])
    for (const S of Object.values(await src(f))) {
      if (!S.meta || !S.data || kind !== (Array.isArray(S.meta) ? 'env' : S.par ? 'fauna' : 'humans')) continue;
      const buf = Buffer.from(S.data, 'base64');
      for (const [n, e] of Array.isArray(S.meta) ? S.meta.map(e => [e.n, e]) : Object.entries(S.meta)) o.set(n, {e, buf});
    }
  return o;
}
let bad = 0,
  ms = 0,
  t0;
const fail = (...a) => {
  if (++bad < 12) console.log('  不符', ...a);
};
const open = (n, man_ = man, dir_ = dir) => {
  const [f, size, raw] = man_.units[n];
  let b = fs.readFileSync(path.join(dir_, f));
  if (b.length !== size) fail(n, '檔案大小');
  if (man_.ext === 'js') b = Buffer.from(b.toString().match(/"([^"]*)"/)[1], 'base64');
  const u = zlib.inflateSync(b);
  if (u.length !== raw) fail(n, '解壓大小');
  // 自備的 inflate 也要一致
  if (Buffer.compare(Buffer.from(D.inflateRaw(new Uint8Array(b).subarray(2), raw)), u)) fail(n, 'JS 解壓');
  t0 = performance.now();
  const r = D.decode(new Uint8Array(u));
  ms += performance.now() - t0;
  return r;
};
// 舊格式解碼
const un = z => (z >>> 1) ^ -(z & 1),
  old = (b, o, n, s, w, sg) => {
    const r = new Int32Array(n * s),
      m = w === 2 ? 65535 : 255;
    for (let c = 0; c < s; c++) {
      let v = 0;
      for (let i = 0; i < n; i++) {
        v = (v + un(w === 2 ? (b[o + i] << 8) | b[o + n + i] : b[o + i])) & m;
        r[i * s + c] = sg && v > m >> 1 ? v - m - 1 : v;
      }
      o += n * w;
    }
    return r;
  };
/** 兩個網格是不是同一批三角形：以三個角的位置（容許 tol）配對，再比各角的法線、顏色、貼圖座標。
 * 座標量化到 step 之後有兩個角變成同一點的極小三角形，打包時會拿掉，不算少 */
function same(name, a, b, tol, step) {
  const cell = tol * 4,
    key = (P, i) => [0, 1, 2].map(k => Math.round(P[i * 3 + k] / cell)).join(),
    grid = new Map(),
    nt = m => m.idx.length / 3,
    cen = (m, t) => {
      const o = [0, 0, 0];
      for (let k = 0; k < 3; k++) for (let c = 0; c < 3; c++) o[c] += m.pos[m.idx[t * 3 + k] * 3 + c] / 3;
      return o;
    };
  const C = [];
  for (let t = 0; t < nt(b); t++) {
    C.push(cen(b, t));
    const k = key(C[t], 0);
    (grid.get(k) || grid.set(k, []).get(k)).push(t);
  }
  const used = new Uint8Array(nt(b)),
    er = {pos: 0, nrm: 0, col: 0, uv: 0, sw: 0};
  let lost = 0,
    tiny = 0;
  for (let t = 0; t < nt(a); t++) {
    const [x, y, z] = [0, 1, 2].map(k => [0, 1, 2].map(c => Math.round(a.pos[a.idx[t * 3 + k] * 3 + c] / step)).join());
    if (x === y || y === z || z === x) {
      tiny++;
      continue;
    }
    const c = cen(a, t),
      g = c.map(v => Math.round(v / cell));
    let best = null;
    for (let x = -1; x < 2; x++)
      for (let y = -1; y < 2; y++)
        for (let z = -1; z < 2; z++)
          for (const q of grid.get([g[0] + x, g[1] + y, g[2] + z].join()) || []) {
            if (used[q]) continue;
            for (let r = 0; r < 3; r++) {
              // 轉三個角度試
              let d = 0,
                n = 0;
              for (let k = 0; k < 3; k++) {
                const i = a.idx[t * 3 + k],
                  j = b.idx[q * 3 + ((k + r) % 3)];
                for (let c = 0; c < 3; c++) d = Math.max(d, Math.abs(a.pos[i * 3 + c] - b.pos[j * 3 + c]));
                for (let c = 0; c < 3; c++) n += Math.abs(a.nrm[i * a.ns + c] - b.nrm[j * 4 + c]);
                for (const f of ['uv', 'col', 'sw'])
                  if (a[f]) for (let c = 0; c < a[f].s; c++) n += Math.abs(a[f][i * a[f].s + c] - b[f][j * a[f].s + c]) * a[f].k;
              }
              if (d < tol && (!best || n < best.n)) best = {q, r, n, d};
            }
          }
    if (!best) {
      lost++;
      continue;
    }
    used[best.q] = 1;
    er.pos = Math.max(er.pos, best.d);
    for (let k = 0; k < 3; k++) {
      const i = a.idx[t * 3 + k],
        j = b.idx[best.q * 3 + ((k + best.r) % 3)];
      const u = [0, 1, 2].map(c => a.nrm[i * a.ns + c]),
        v = [0, 1, 2].map(c => b.nrm[j * 4 + c]),
        dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2];
      er.nrm = Math.max(er.nrm, (Math.acos(Math.min(1, dot(u, v) / Math.sqrt(dot(u, u) * dot(v, v) || 1))) * 180) / Math.PI);
      for (const f of ['uv', 'col', 'sw'])
        if (a[f]) for (let c = 0; c < a[f].s; c++) er[f] = Math.max(er[f], Math.abs(a[f][i * a[f].s + c] - b[f][j * a[f].s + c]));
    }
  }
  const extra = nt(b) - used.reduce((s, x) => s + x, 0);
  if (lost || extra) fail(name, `三角形少 ${lost} 多 ${extra}（共 ${nt(a)}）`);
  if (verbose)
    console.log(
      `  ${name} ${nt(a)} 三角 位置誤差 ${(er.pos * 1000).toFixed(2)}mm 法線 ${er.nrm.toFixed(1)}° 色 ${er.col} UV ${er.uv.toFixed(4)} 權重 ${er.sw} 去掉退化 ${tiny}`
    );
  return er;
}
const tag = (a, s, k) => Object.assign(a, {s, k});
const mtr = m => {
  // 把解出來的網格轉回公尺
  const n = m.v,
    p = new Float64Array(n * 3);
  for (let i = 0; i < n; i++)
    for (let k = 0; k < 3; k++) p[i * 3 + k] = m.pos.length === n * 4 ? (m.pos[i * 4 + k] * m.pos[i * 4 + 3]) / 16777216 : m.pos[i * 3 + k];
  return p;
};
const worst = {};
/** 記下每一類的最大誤差；超過肉眼看得出來的程度就算不符 */
const acc = (g, n, e) => {
  const w = (worst[g] ||= {pos: 0, nrm: 0, col: 0, uv: 0, sw: 0}),
    arc = g.startsWith('建'),
    max = {pos: g.endsWith('簡模') ? 0.02 : 0.004, nrm: 8, col: 24, uv: arc ? 4 : 0.002, sw: 16};
  for (const k in e) {
    w[k] = Math.max(w[k], e[k]);
    if (e[k] > max[k]) fail(n, {pos: '位置', nrm: '法線', col: '顏色', uv: '貼圖座標', sw: '權重'}[k], '誤差太大', e[k]);
  }
};
// ---- 地形
{
  const S = await src('terrain.js'),
    r = open('terrain'),
    q = old(Buffer.from(S.HEIGHT, 'base64'), 0, S.WORLD.n ** 2, 1, 2);
  if (JSON.stringify(r.WORLD) !== JSON.stringify(S.WORLD)) fail('地形資料');
  const {flatten} = await import(pathToFileURL(path.join(root, 'js/paths.js'))),
    HT = new Float32Array(q.length);
  for (let i = 0; i < q.length; i++) HT[i] = S.WORLD.hmin + (q[i] / 65535) * (S.WORLD.hmax - S.WORLD.hmin);
  flatten(S.WORLD, HT);
  if (HT.some((v, i) => v !== r.HT[i])) fail('高度');
}
// ---- 建築
const units = {};
for (const n in man.units) if (n !== 'terrain' && n !== 'thumbs') units[n] = open(n);
for (const n in rev.units) units[n] = open(n, rev, told);
{
  const G = Uint8Array.from({length: 256}, (_, i) => Math.round(255 * Math.pow(i / 255, 2.2)));
  for (const {e, buf: b} of (await all('env', 'models.js')).values()) {
    const q = man.env[e.n] || rev.env[e.n];
    if (!q) fail(e.n, '不在清單');
    if (man.env[e.n] && rev.env[e.n]) fail(e.n, '兩包都有');
    if (!e.v) continue;
    const m = units[q.u]?.meshes.find(m => m.n === e.n);
    if (!m) {
      fail(e.n, '沒有網格');
      continue;
    }
    const arc = e.oa != null,
      s = arc ? 4 : 3,
      c = old(b, e.oc, e.v, s, 1),
      col = new Uint8Array(e.v * 4);
    for (let i = 0; i < e.v; i++) {
      for (let k = 0; k < 3; k++) col[i * 4 + k] = G[c[i * s + k]];
      col[i * 4 + 3] = arc ? c[i * 4 + 3] : 255;
    }
    const uv = arc ? old(b, e.oa, e.v, 2, 2, 1).map(v => v) : e.ou != null ? old(b, e.ou, e.v, 2, 1) : null,
      a = {
        pos: Float64Array.from(old(b, e.op, e.v, 3, 2, 1), v => v * e.s),
        nrm: old(b, e.on, e.v, 3, 1, 1),
        ns: 3,
        idx: old(b, e.oi, e.i, 1, 2),
        col: tag(col, 4, 1)
      };
    if (uv) a.uv = tag(uv, 2, 1);
    // 葉片要保持原本的先後：js/sets.js 的 fewer 取前幾片當遠景
    if (e.ou != null) {
      const P = mtr(m),
        mid = (p, idx, c, k) => [0, 1, 2, 3, 4, 5].reduce((s, i) => s + p[idx[c * 6 + i] * 3 + k] / 6, 0);
      for (let c = 0; c < e.i / 6; c++)
        for (let k = 0; k < 3; k++)
          if (Math.abs(mid(a.pos, a.idx, c, k) - mid(P, m.idx, c, k)) > m.s * 2) {
            fail(e.n, `第 ${c} 片葉子的順序變了`);
            c = 1e9;
            break;
          }
    }
    acc(
      '建築' + (e.n.endsWith('_L') ? '簡模' : ''),
      e.n,
      same(
        e.n,
        a,
        {pos: mtr(m), nrm: m.nrm, idx: m.idx, col: m.col, uv: arc ? m.auv : m.uv && m.uv.map(v => v / 257)},
        Math.max(m.s, e.s) * 1.6 + 0.0005 * e.s * 8191,
        m.s
      )
    );
  }
}
// ---- 人物、動物
for (const [k, f, N] of [
  ['humans', 'humans.js', 'HUMANS'],
  ['fauna', 'fauna.js', 'FAUNA']
]) {
  for (const [n, {e: M, buf: b}] of await all(k, f)) {
    const Q = man[k].meta[n] || rev[k].meta[n];
    if (man[k].meta[n] && rev[k].meta[n]) fail(n, '兩包都有');
    if (JSON.stringify(M.p) !== JSON.stringify(Q.p)) fail(n, '骨架');
    M.lod.forEach((e, l) => {
      const m = units[Q.lod[l][0]].meshes.find(m => m.n === n && m.l === l),
        nb = Math.max(...old(b, e.os, e.v, 4, 1)) + 1,
        dense = (I, W, v) => {
          const o = new Uint8Array(v * nb);
          for (let i = 0; i < v * 4; i++) o[((i / 4) | 0) * nb + I[i]] += W[i];
          return o;
        };
      const a = {
        pos: Float64Array.from(old(b, e.op, e.v, 3, 2, 1), v => v * M.s),
        nrm: old(b, e.on, e.v, 3, 1, 1),
        ns: 3,
        idx: old(b, e.oi, e.i, 1, 2),
        col: tag(old(b, e.oc, e.v, 4, 1), 4, 0.2),
        uv: tag(old(b, e.ou, e.v, 2, 2), 2, 0.05),
        sw: tag(dense(old(b, e.os, e.v, 4, 1), old(b, e.ow, e.v, 4, 1), e.v), nb, 0.2)
      };
      for (let i = 0; i < m.v; i++) if (m.sw[i * 4] + m.sw[i * 4 + 1] + m.sw[i * 4 + 2] + m.sw[i * 4 + 3] !== 255) fail(n, l, '權重總和');
      const er = same(n + l, a, {pos: mtr(m), nrm: m.nrm, idx: m.idx, col: m.col, uv: m.uv, sw: dense(m.si, m.sw, m.v)}, m.s * 1.2 + M.s, m.s);
      er.uv /= 65535;
      acc((k === 'humans' ? '人物' : '動物') + ' LOD' + l, n + l, er);
    });
  }
}
console.log(`驗算 ${bad ? `有 ${bad} 處不符` : '全部相符'}，全部解碼 ${ms.toFixed(0)} 毫秒`);
for (const [g, e] of Object.entries(worst))
  console.log(
    `  ${g}：最大誤差 位置 ${(e.pos * 1000).toFixed(2)} 公釐、法線 ${e.nrm.toFixed(1)}°、頂點色 ${e.col}/255${g.startsWith('建') ? `、UV ${e.uv.toFixed(1)}/1024` : `、UV ${e.uv.toFixed(5)}、權重 ${e.sw}/255`}`
  );
process.exit(bad ? 1 : 0);
