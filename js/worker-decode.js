// 抓檔、解壓、還原網格與貼圖。平常在 Web Worker 裡跑；開不了 Worker 時，loader.js 在主執行緒直接呼叫同一份程式。
// 格式說明在 blender/bundle.py（兩邊要一起改）
import {flatten, noise, normalMap} from './paths.js';
const KIND = 'yfgpnclkmubwx',
  un = z => (z >>> 1) ^ -(z & 1),
  wait = ms => new Promise(r => setTimeout(r, ms));
// ---------------------------------------------------------------- 解壓
/** DecompressionStream 沒有或失敗時用的小型 inflate（RFC 1951），u 是去掉 zlib 標頭後的資料 */
export function inflateRaw(u, size) {
  const out = new Uint8Array(size),
    LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258],
    LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0],
    DB = [
      1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577
    ];
  let ip = 0,
    op = 0,
    bb = 0,
    bn = 0;
  const bits = n => {
    while (bn < n) {
      bb |= u[ip++] << bn;
      bn += 8;
    }
    const v = bb & ((1 << n) - 1);
    bb >>>= n;
    bn -= n;
    return v;
  };
  // 查表：九位元以內直接查，更長的逐位走
  const table = L => {
    const cnt = new Uint16Array(16),
      off = new Uint16Array(16),
      sy = new Uint16Array(L.length),
      F = new Uint16Array(512);
    for (const l of L) cnt[l]++;
    cnt[0] = 0;
    for (let i = 1; i < 15; i++) off[i + 1] = off[i] + cnt[i];
    for (let i = 0; i < L.length; i++) if (L[i]) sy[off[L[i]]++] = i;
    let code = 0,
      k = 0;
    for (let l = 1; l <= 9; l++) {
      for (let i = 0; i < cnt[l]; i++, code++, k++) {
        let r = 0;
        for (let b = 0; b < l; b++) r |= ((code >> b) & 1) << (l - 1 - b);
        for (; r < 512; r += 1 << l) F[r] = (sy[k] << 4) | l;
      }
      code <<= 1;
    }
    return {cnt, sy, F};
  };
  const sym = t => {
    while (bn < 15 && ip < u.length) {
      bb |= u[ip++] << bn;
      bn += 8;
    }
    const e = t.F[bb & 511];
    if (e) {
      const l = e & 15;
      bb >>>= l;
      bn -= l;
      return e >> 4;
    }
    let code = 0,
      first = 0,
      idx = 0;
    for (let l = 1; l < 16; l++) {
      code |= bb & 1;
      bb >>>= 1;
      bn--;
      const c = t.cnt[l];
      if (code - c < first) return t.sy[idx + code - first];
      idx += c;
      first = (first + c) << 1;
      code <<= 1;
    }
    throw Error('inflate');
  };
  let fin = 0,
    fl,
    fd;
  while (!fin) {
    fin = bits(1);
    const ty = bits(2);
    if (ty === 0) {
      ip -= bn >> 3;
      bb = bn = 0;
      const n = u[ip] | (u[ip + 1] << 8);
      ip += 4;
      out.set(u.subarray(ip, ip + n), op);
      ip += n;
      op += n;
      continue;
    }
    let tl, td;
    if (ty === 1) {
      if (!fl) {
        const L = new Uint8Array(288).fill(8, 0, 144).fill(9, 144, 256).fill(7, 256, 280).fill(8, 280);
        fl = table(L);
        fd = table(new Uint8Array(30).fill(5));
      }
      tl = fl;
      td = fd;
    } else {
      const nl = bits(5) + 257,
        nd = bits(5) + 1,
        nc = bits(4) + 4,
        C = new Uint8Array(19),
        L = new Uint8Array(320);
      for (let i = 0; i < nc; i++) C[[16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15][i]] = bits(3);
      const tc = table(C);
      for (let i = 0; i < nl + nd;) {
        const s = sym(tc);
        if (s < 16) L[i++] = s;
        else {
          const v = s === 16 ? L[i - 1] : 0;
          let r = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7);
          while (r--) L[i++] = v;
        }
      }
      tl = table(L.subarray(0, nl));
      td = table(L.subarray(nl, nl + nd));
    }
    for (;;) {
      const s = sym(tl);
      if (s < 256) out[op++] = s;
      else if (s === 256) break;
      else {
        const n = LB[s - 257] + bits(LX[s - 257]),
          q = sym(td),
          d = DB[q] + bits(q < 2 ? 0 : (q >> 1) - 1);
        for (let i = 0; i < n; i++, op++) out[op] = out[op - d];
      }
    }
  }
  return out;
}
async function inflate(u, size) {
  if (typeof DecompressionStream !== 'undefined' && !inflate.js)
    try {
      const out = new Uint8Array(size),
        rd = new Blob([u]).stream().pipeThrough(new DecompressionStream('deflate')).getReader();
      let o = 0;
      for (;;) {
        const {done, value} = await rd.read();
        if (done) break;
        out.set(value, o);
        o += value.length;
      }
      if (o === size) return out;
    } catch (e) {}
  return inflateRaw(u.subarray(2), size);
}
/** .js 版的資料檔：export default"…base64…" */
function unwrap(u) {
  const T = unwrap.t || (unwrap.t = new Uint8Array(256));
  if (!T[65 + 1]) [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'].forEach((c, i) => (T[c.charCodeAt(0)] = i));
  let a = u.indexOf(34) + 1,
    b = u.lastIndexOf(34);
  while (u[b - 1] === 61) b--;
  const n = ((b - a) * 3) >> 2,
    o = new Uint8Array(n);
  for (let i = 0; i < n; a += 4) {
    const v = (T[u[a]] << 18) | (T[u[a + 1]] << 12) | (T[u[a + 2]] << 6) | T[u[a + 3]];
    o[i++] = v >> 16;
    if (i < n) o[i++] = v >> 8;
    if (i < n) o[i++] = v;
  }
  return o;
}
// ---------------------------------------------------------------- 抓檔：進度、逾時、重試
/** 下載整個檔。每收到一段就回報累計位元組；斷線、逾時、大小不對都重試，退避 0.4、1、2、4 秒；伺服器說沒有這個檔的只再問一次 */
async function grab(url, size, prog, tries = 5) {
  for (let k = 1; ; k++) {
    const ac = new AbortController();
    let t = setTimeout(() => ac.abort(), 15000);
    try {
      const r = await fetch(url, {signal: ac.signal, ...(k > 1 ? {cache: 'reload'} : {})});
      if (!r.ok) throw Object.assign(Error('HTTP ' + r.status), {gone: r.status === 404 || r.status === 410});
      let u = new Uint8Array(size),
        o = 0;
      const rd = r.body.getReader();
      for (;;) {
        const {done, value} = await rd.read();
        if (done) break;
        clearTimeout(t);
        t = setTimeout(() => ac.abort(), 15000);
        if (o + value.length > size) throw Error('大小不符');
        u.set(value, o);
        o += value.length;
        prog(o);
      }
      if (o !== size) throw Error('沒有收完');
      return u;
    } catch (e) {
      prog(0);
      if (k >= tries || (e.gone && k > 1)) throw Error(url.split('/').pop() + '：' + e.message);
      await wait([400, 1000, 2000, 4000][k - 1] * (0.8 + Math.random() * 0.4));
    } finally {
      clearTimeout(t);
    }
  }
}
// ---------------------------------------------------------------- 網格
let scr = new Int32Array(0);
/** 連接：照符號重走一次邊界，得到三角形、每個頂點的位置編號與預測用的鄰點 */
function connect(S, e) {
  const nv = e.v,
    np = e.q,
    nt = e.t,
    T = nv < 65536 ? new Uint16Array(nt * 3) : new Uint32Array(nt * 3),
    [A, B, C, SIB, PP, SF] = [0, 1, 2, 3, 4, 5].map(() => new Int32Array(nv)),
    pa = new Int32Array(np).fill(-1),
    pb = new Int32Array(np),
    pc = new Int32Array(np),
    last = new Int32Array(np).fill(-1),
    ND = new Int32Array(np).fill(-1),
    mx = nt * 3 + 3;
  if (scr.length < mx * 10) scr = new Int32Array(mx * 10);
  const [NV, VE, OP, NX, PV, SA, SB, SC, DD, st] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(k => scr.subarray(k * mx, k * mx + mx)),
    y = S.y.b,
    f = S.f,
    gs = S.g;
  let nn = 0,
    nP = 0,
    nV = 0,
    tt = 0,
    sp = 0;
  const vi = r => {
    let v = 0,
      s = 0,
      b;
    do {
      b = r.b[r.o++];
      v |= (b & 127) << s;
      s += 7;
    } while (b > 127);
    return v;
  };
  const node = (a, b, c, sa, sb, sc) => {
    NV[nn] = a;
    VE[nn] = b;
    OP[nn] = c;
    SA[nn] = sa;
    SB[nn] = sb;
    SC[nn] = sc;
    DD[nn] = 0;
    return (ND[a] = nn++);
  };
  const corner = (s, p, cand, a, b, c, f) => {
    if (s === 0) return cand;
    if (s === 1) {
      A[nV] = a;
      B[nV] = b;
      C[nV] = c;
      SIB[nV] = last[p];
      PP[nV] = p;
      SF[nV] = f;
      return (last[p] = nV++);
    }
    let j = last[p];
    for (let k = vi(gs); k; k--) j = SIB[j];
    return j;
  };
  for (let i = S.y.o, end = i + e.y; i < end; i++) {
    const s = y[i] & 7;
    let k = y[i] >> 3;
    if (s === 5) {
      const W = [0, 0, 0],
        I = [0, 0, 0];
      for (let q = 0; q < 3; q++) {
        const d = vi(f),
          p = d ? nP - d : nP++;
        W[q] = p;
        I[q] = corner(k % 3, p, -1, q ? I[0] : -1, q ? I[q - 1] : -1, -1, q ? I[q - 1] : -1);
        k = (k / 3) | 0;
        T[tt++] = I[q];
      }
      const n0 = node(W[0], W[1], W[2], I[0], I[1], I[2]),
        n1 = node(W[1], W[2], W[0], I[1], I[2], I[0]),
        n2 = node(W[2], W[0], W[1], I[2], I[0], I[1]);
      NX[n0] = PV[n2] = n1;
      NX[n1] = PV[n0] = n2;
      NX[n2] = PV[n1] = n0;
      st[0] = n0;
      st[1] = n1;
      st[2] = n2;
      sp = 3;
      continue;
    }
    let g;
    do g = st[--sp];
    while (DD[g]);
    if (s === 3) continue;
    const a = NV[g],
      b = VE[g],
      p = PV[g],
      m = NX[g];
    let x,
      kn = -1,
      cand = -1;
    if (s === 0) {
      x = nP++;
      pa[x] = a;
      pb[x] = b;
      pc[x] = OP[g];
    } else if (s === 1) {
      x = VE[m];
      cand = SB[m];
    } else if (s === 2) {
      x = NV[p];
      cand = SA[p];
    } else {
      x = nP - vi(f);
      kn = ND[x];
      if (kn >= 0 && (DD[kn] || NV[kn] !== x)) kn = -1;
      cand = kn >= 0 ? SA[kn] : last[x];
    }
    const ga = SA[g],
      gb = SB[g],
      gc = SC[g],
      s1 = k % 3,
      s2 = ((k / 3) | 0) % 3,
      ia = corner(s1, a, ga, gb, gc, -1, s2 ? -1 : gb),
      ib = corner(s2, b, gb, ia, ga, -1, ia),
      ix = corner(s === 0 ? 1 : (k / 9) | 0, x, cand, ia, ib, s1 || s2 ? -1 : gc, ib);
    T[tt++] = ib;
    T[tt++] = ia;
    T[tt++] = ix;
    DD[g] = 1;
    if (s === 1) {
      DD[m] = 1;
      const e = node(a, x, b, ia, ix, ib),
        r = NX[m];
      if (p === m) continue;
      NX[p] = e;
      PV[e] = p;
      NX[e] = r;
      PV[r] = e;
      st[sp++] = e;
    } else if (s === 2) {
      DD[p] = 1;
      const e = node(x, b, a, ix, ib, ia),
        r = PV[p];
      NX[r] = e;
      PV[e] = r;
      NX[e] = m;
      PV[m] = e;
      st[sp++] = e;
    } else {
      const w = kn >= 0 ? PV[kn] : -1,
        e1 = node(a, x, b, ia, ix, ib),
        e2 = node(x, b, a, ix, ib, ia);
      NX[p] = e1;
      PV[e1] = p;
      NX[e2] = m;
      PV[m] = e2;
      if (kn >= 0) {
        NX[e1] = kn;
        PV[kn] = e1;
        NX[w] = e2;
        PV[e2] = w;
      } else {
        NX[e1] = e2;
        PV[e2] = e1;
      }
      st[sp++] = e1;
      st[sp++] = e2;
    }
  }
  S.y.o += e.y;
  return {T, A, B, C, SIB, PP, SF, pa, pb, pc};
}
/** 讀 k 個分量、各 n 筆的殘差（zigzag，低位元組一片、需要時多一片高位元組） */
function planes(r, n, k, hi) {
  const o = [];
  for (let c = 0; c < k; c++) {
    const a = new Int32Array(n);
    if ((hi >> c) & 1) {
      for (let i = 0; i < n; i++) a[i] = r.b[r.o + i] << 8;
      r.o += n;
    }
    for (let i = 0; i < n; i++) a[i] = un(a[i] | r.b[r.o + i]);
    r.o += n;
    o.push(a);
  }
  return o;
}
/** 三角形重排，讓相鄰三角形共用剛算過的頂點（Tipsify，快取以 16 計）：蒙皮運算量約少三分之一 */
export function tipsify(T, nv, K = 16) {
  const nt = T.length / 3,
    live = new Int32Array(nv),
    off = new Int32Array(nv + 1),
    out = new T.constructor(T.length),
    done = new Uint8Array(nt),
    ts = new Int32Array(nv),
    dead = new Int32Array(T.length);
  for (let i = 0; i < T.length; i++) live[T[i]]++;
  for (let i = 0; i < nv; i++) off[i + 1] = off[i] + live[i];
  const adj = new Int32Array(T.length),
    fil = off.slice();
  for (let i = 0; i < T.length; i++) adj[fil[T[i]]++] = (i / 3) | 0;
  let f = 0,
    s = K + 1,
    o = 0,
    nd = 0,
    cur = 0,
    cand = new Int32Array(256),
    nc;
  while (f >= 0) {
    nc = 0;
    for (let q = off[f]; q < off[f + 1]; q++) {
      const t = adj[q];
      if (done[t]) continue;
      done[t] = 1;
      for (let k = 0; k < 3; k++) {
        const v = T[t * 3 + k];
        out[o++] = v;
        dead[nd++] = v;
        if (nc < 256) cand[nc++] = v;
        live[v]--;
        if (s - ts[v] > K) ts[v] = s++;
      }
    }
    let n = -1,
      m = -1;
    for (let i = 0; i < nc; i++) {
      const v = cand[i];
      if (live[v] > 0) {
        const p = s - ts[v] + 2 * live[v] <= K ? s - ts[v] : 0;
        if (p > m) {
          m = p;
          n = v;
        }
      }
    }
    if (n < 0) {
      while (nd > 0 && n < 0) {
        const v = dead[--nd];
        if (live[v] > 0) n = v;
      }
      while (n < 0 && cur < nv) {
        if (live[cur] > 0) n = cur;
        cur++;
      }
    }
    f = n;
  }
  return out;
}
const G22 = Uint8Array.from({length: 256}, (_, i) => Math.round(255 * Math.pow(i / 255, 2.2))),
  U24 = 16777216;
// 下面各步驟刻意拆成小函式：瀏覽器很快就會把它們編成機器碼，第一次載入時差四倍
/** 平行四邊形預測還原位置 */
function undo(Q, n, pa, pb, pc) {
  for (let i = 0; i < n; i++) Q[i] += pa[i] >= 0 ? Q[pa[i]] + Q[pb[i]] - Q[pc[i]] : i ? Q[i - 1] : 0;
}
/** 顯示卡直接用整數座標；第四個分量放縮放（單位 2^-24 公尺），由頂點著色器乘回去 */
function posInt(nv, PP, X, Y, Z, s) {
  const p = new Int16Array(nv * 4),
    q = Math.round(s * U24);
  for (let i = 0, k = 0; i < nv; i++, k += 4) {
    const j = PP[i];
    p[k] = X[j];
    p[k + 1] = Y[j];
    p[k + 2] = Z[j];
    p[k + 3] = q;
  }
  return p;
}
function posFloat(nv, PP, X, Y, Z, s) {
  const p = new Float32Array(nv * 3);
  for (let i = 0, k = 0; i < nv; i++, k += 3) {
    const j = PP[i];
    p[k] = X[j] * s;
    p[k + 1] = Y[j] * s;
    p[k + 2] = Z[j] * s;
  }
  return p;
}
/** 幾何法線：依夾角加權。G 只算自己這側的面，W 是同位置全部的面 */
function geo(T, n3, nv, PP, X, Y, Z, G, W) {
  for (let k = 0; k < 3; k++) {
    const k1 = (k + 1) % 3,
      k2 = (k + 2) % 3;
    for (let t = 0; t < n3; t += 3) {
      const v = T[t + k],
        a = PP[v],
        b = PP[T[t + k1]],
        c = PP[T[t + k2]],
        ux = X[b] - X[a],
        uy = Y[b] - Y[a],
        uz = Z[b] - Z[a],
        vx = X[c] - X[a],
        vy = Y[c] - Y[a],
        vz = Z[c] - Z[a],
        x = uy * vz - uz * vy,
        y = uz * vx - ux * vz,
        z = ux * vy - uy * vx,
        l = Math.sqrt(x * x + y * y + z * z),
        w = Math.atan2(l, ux * vx + uy * vy + uz * vz) / Math.max(l, 1e-9),
        g = v * 3;
      G[g] += x * w;
      G[g + 1] += y * w;
      G[g + 2] += z * w;
    }
  }
  for (let v = 0; v < nv; v++) for (let k = 0; k < 3; k++) W[PP[v] * 3 + k] += G[v * 3 + k];
  // 正反兩面抵銷時剩下的方向只是捨入誤差，打包和解碼算出來會不同，一律當作朝 +Z
  for (const N of [G, W])
    for (let i = 0; i < N.length; i += 3)
      if (Math.abs(N[i]) + Math.abs(N[i + 1]) + Math.abs(N[i + 2]) < 1e-4) {
        N[i] = N[i + 1] = 0;
        N[i + 2] = 1;
      }
}
/** 法線：0 用第一種推法（平滑網格先照抄同位置的兄弟）、255 用第二種，否則是八面體座標差 */
function normals(nv, m, PP, G, W, SIB, r, o0, nr, F) {
  const M = 2 * m + 1,
    q0 = new Int32Array(nv),
    q1 = new Int32Array(nv),
    o1 = o0 + nv,
    smooth = !!SIB;
  for (let i = 0; i < nv; i++) {
    const za = r[o0 + i],
      zb = r[o1 + i],
      j = smooth ? SIB[i] : -1,
      two = za === 255;
    let x, y, z, pa, pb;
    if (j >= 0 && !two) {
      pa = q0[j];
      pb = q1[j];
      x = F[j * 3];
      y = F[j * 3 + 1];
      z = F[j * 3 + 2];
    } else {
      const welded = two ? !smooth || j >= 0 : smooth,
        S = welded ? W : G,
        g = (welded ? PP[i] : i) * 3;
      x = S[g];
      y = S[g + 1];
      z = S[g + 2];
      const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
      let a = x / s,
        b = y / s;
      if (Math.abs(a) < 1e-7) a = 0; // 對稱處的正負零，兩邊算出來可能不同
      if (Math.abs(b) < 1e-7) b = 0;
      pa = Math.floor((z < 0 ? (1 - Math.abs(b)) * (a >= 0 ? 1 : -1) : a) * m + 0.5000001); // 剛好一半時和打包端約定一律進位
      pb = Math.floor((z < 0 ? (1 - Math.abs(a)) * (b >= 0 ? 1 : -1) : b) * m + 0.5000001);
    }
    if (!two && (za | zb) !== 0) {
      pa = ((pa + un(za) + m + M + M) % M) - m;
      pb = ((pb + un(zb) + m + M + M) % M) - m;
      x = pa / m;
      y = pb / m;
      z = 1 - Math.abs(x) - Math.abs(y);
      const t = Math.max(-z, 0);
      x += x >= 0 ? -t : t;
      y += y >= 0 ? -t : t;
    }
    q0[i] = pa;
    q1[i] = pb;
    const l = Math.sqrt(x * x + y * y + z * z) || 1;
    F[i * 3] = x /= l;
    F[i * 3 + 1] = y /= l;
    F[i * 3 + 2] = z /= l;
    nr[i * 4] = Math.round(x * 127);
    nr[i * 4 + 1] = Math.round(y * 127);
    nr[i * 4 + 2] = Math.round(z * 127);
  }
}
/** 頂點色的主通道 */
function shade(nv, mode, M, A, B, SIB, SF, r, o, q) {
  for (let i = 0; i < nv; i++) {
    const b = mode === 4 && SF[i] >= 0 ? SF[i] : B[i],
      p = (mode === 2 || mode === 3) && SIB[i] >= 0 ? q[SIB[i]] : b >= 0 ? (mode & 1 ? (q[A[i]] + q[b]) >> 1 : q[b]) : i ? q[i - 1] : 0;
    q[i] = (p + un(r[o + i]) + M + M) % M;
  }
}
/** 其餘兩個通道由色盤的線性式算出；alpha 是材質層或遮罩 */
function paint(nv, e, B, SF, q, kb, ko, lb, lo, gam, c) {
  const [ch, cs, , an, model] = e.c,
    E = [1, 0.95, 0.85],
    lin = v => (v <= 10.31475 ? v / 3294.6 : ((v / 255 + 0.055) / 1.055) ** 2.4),
    rgb = x => 255 * (x <= 0.0031308 ? x * 12.92 : 1.055 * x ** (1 / 2.4) - 0.055),
    c1 = ch === 0 ? 1 : 0,
    c2 = ch === 2 ? 1 : 2,
    np = e.pal.length,
    L = new Uint8Array(np * 256 * 2),
    id = new Uint8Array(nv);
  for (let k = 0; k < np; k++)
    for (let v = 0; v < 256; v++)
      for (let j = 0; j < 2; j++) {
        const f = e.pal[k][j],
          x = Math.max(0, Math.min(255, Math.round(model ? rgb(f * lin(Math.max(v, 1)) ** (E[j ? c2 : c1] / E[ch])) : an + f * (v - an))));
        L[(k * 256 + v) * 2 + j] = gam ? gam[x] : x;
      }
  for (let i = 0; i < nv; i++) {
    const p = B[i] >= 0 ? B[i] : i ? i - 1 : 0,
      s = SF[i] >= 0 ? SF[i] : p,
      k = kb[ko + i],
      v = Math.min(q[i] * cs, 255);
    id[i] = k ? k - 1 : i ? id[s] : 0;
    const l = (id[i] * 256 + v) * 2,
      o = i * 4;
    c[o + ch] = gam ? gam[v] : v;
    c[o + c1] = L[l];
    c[o + c2] = L[l + 1];
    c[o + 3] = e.al ? (i ? c[p * 4 + 3] : 0) + lb[lo + i] : 255;
  }
}
function undoUV(Q, nv, A, B, C) {
  for (let i = 0; i < nv; i++) Q[i] += C[i] >= 0 ? Q[A[i]] + Q[B[i]] - Q[C[i]] : B[i] >= 0 ? Q[B[i]] : i ? Q[i - 1] : 0;
}
/** 建築的材質座標：平面塊由投影公式算出（世界座標或沿構件軸向），只有推不出來的才靠差值。和 bundle.py 的 planar_uv 成對 */
function planarUV(nv, e, mb, mo, ax, X, Y, Z, PP, G, c, SF, A, B, C, U, V, out) {
  const md = new Uint8Array(nv),
    gr = new Int32Array(nv),
    fr = new Float64Array(e.um * 8),
    off = new Float64Array(256 * 8),
    axis = new Float64Array(256 * 4),
    sc = new Float64Array(256),
    s = e.s;
  for (const l in e.us) sc[l] = e.us[l];
  let ng = 0,
    na = 0;
  for (let i = 0; i < nv; i++) {
    const j = SF[i],
      p = PP[i],
      x = X[p] * s,
      y = Y[p] * s,
      z = Z[p] * s;
    if (j < 0) {
      const m = (md[i] = mb[mo + ng]),
        g = (gr[i] = ng++) * 8,
        l = c[i * 4 + 3];
      if (m < 4) {
        if (m === 3) {
          axis[l * 4] = ax[na] / 32767;
          axis[l * 4 + 1] = ax[na + 1] / 32767;
          axis[l * 4 + 2] = ax[na + 2] / 32767;
          axis[l * 4 + 3] = ax[na + 3];
          na += 4;
        }
        frame(m, sc[l], G[i * 3], G[i * 3 + 1], G[i * 3 + 2], axis, l * 4, fr, g);
        const o = l * 8 + Math.min(m, 2) * 2;
        if (!m) off[o] = off[o + 1] = 0;
        fr[g + 6] = off[o] += U[i] / 1024;
        fr[g + 7] = off[o + 1] += V[i] / 1024;
      }
    } else {
      md[i] = md[j];
      gr[i] = gr[j];
    }
    if (md[i] < 4) {
      const g = gr[i] * 8;
      U[i] = Math.floor((x * fr[g] + y * fr[g + 1] + z * fr[g + 2] + fr[g + 6]) * 1024 + 0.5);
      V[i] = Math.floor((x * fr[g + 3] + y * fr[g + 4] + z * fr[g + 5] + fr[g + 7]) * 1024 + 0.5);
    } else if (C[i] >= 0) {
      U[i] += U[A[i]] + U[B[i]] - U[C[i]];
      V[i] += V[A[i]] + V[B[i]] - V[C[i]];
    } else if (j >= 0 || i) {
      const q = j >= 0 ? j : i - 1;
      U[i] += U[q];
      V[i] += V[q];
    }
    out[i * 2] = U[i];
    out[i * 2 + 1] = V[i];
  }
}
/** 一個平面塊的 u、v 梯度，寫進 fr[g..g+5]。n 不必是單位向量 */
function frame(m, k, nx, ny, nz, axis, q, fr, g) {
  const h = 1 / Math.max(Math.sqrt(nx * nx + ny * ny + nz * nz), 1e-12);
  nx *= h;
  ny *= h;
  nz *= h;
  if (m < 2) {
    if (Math.abs(ny) > 0.72) {
      fr[g] = k;
      fr[g + 5] = -k;
    } else {
      const l = Math.sqrt(nz * nz + nx * nx) + 1e-12;
      fr[g] = (nz / l) * k;
      fr[g + 2] = (-nx / l) * k;
      fr[g + 4] = -k;
    }
    return;
  }
  const px = axis[q],
    py = axis[q + 1],
    pz = axis[q + 2],
    d = px * nx + py * ny + pz * nz;
  let x = px - nx * d,
    y = py - ny * d,
    z = pz - nz * d;
  const l = Math.sqrt(x * x + y * y + z * z);
  if (l > 0.25) {
    x /= l;
    y /= l;
    z /= l;
  } else {
    x = ny * -0.9 - nz * 0.1;
    y = nz * 0.3 - nx * -0.9;
    z = nx * 0.1 - ny * 0.3;
  }
  const a = axis[q + 3] ? 3 : 0,
    b = 3 - a;
  fr[g + a] = x * k;
  fr[g + a + 1] = y * k;
  fr[g + a + 2] = z * k;
  fr[g + b] = (ny * z - nz * y) * k;
  fr[g + b + 1] = (nz * x - nx * z) * k;
  fr[g + b + 2] = (nx * y - ny * x) * k;
}
function weave(u, a, b, n, f) {
  for (let i = 0; i < n; i++) {
    u[i * 2] = Math.round(a[i] * f);
    u[i * 2 + 1] = Math.round(b[i] * f);
  }
  return u;
}
/** 骨頭組編號與權重。bs 攤平成每組四格，不足補 255 */
function bones(nv, e, A, B, C, SF, b, bo, r, wo, I, W8) {
  const W = e.W,
    w = new Uint8Array(nv * 4),
    g = new Int32Array(nv),
    bs = new Uint8Array(e.bs.length * 4).fill(255);
  e.bs.forEach((s, i) => bs.set(s, i * 4));
  const at = (v, q) => {
    const s = g[v];
    return bs[s] === q ? w[v * 4] : bs[s + 1] === q ? w[v * 4 + 1] : bs[s + 2] === q ? w[v * 4 + 2] : bs[s + 3] === q ? w[v * 4 + 3] : 0;
  };
  for (let i = 0; i < nv; i++) {
    const z = e.hb ? (b[bo + i] << 8) | b[bo + nv + i] : b[bo + i],
      j = B[i],
      s = (g[i] = z ? (z - 1) * 4 : g[SF[i] >= 0 ? SF[i] : j >= 0 ? j : i ? i - 1 : 0]),
      o = i * 4;
    if (bs[s + 1] === 255) {
      w[o] = W;
      I[o] = bs[s];
      W8[o] = 255;
      continue;
    }
    let left = W,
      n = 1;
    while (n < 4 && bs[s + n] !== 255) n++;
    for (let k = 0; k < n - 1; k++) {
      const q = bs[s + k],
        p = C[i] >= 0 ? Math.max(0, Math.min(W, at(A[i], q) + at(j, q) - at(C[i], q))) : j >= 0 ? at(j, q) : 0;
      left -= w[o + k] = p + un(r[wo++]);
    }
    w[o + n - 1] = left;
    // 由大到小排，總和補成 255
    let sum = 0;
    for (let k = 0; k < n; k++) {
      const x = Math.round((w[o + k] * 255) / W);
      sum += x;
      let h = k;
      for (; h > 0 && W8[o + h - 1] < x; h--) {
        W8[o + h] = W8[o + h - 1];
        I[o + h] = I[o + h - 1];
      }
      W8[o + h] = x;
      I[o + h] = bs[s + k];
    }
    W8[o] += 255 - sum;
  }
}
function bounds(n, X, Y, Z, s) {
  const lo = [X, Y, Z].map(Q => Q.reduce((a, v) => (v < a ? v : a), 1e9)),
    hi = [X, Y, Z].map(Q => Q.reduce((a, v) => (v > a ? v : a), -1e9)),
    [a, b, c] = lo.map((v, k) => (v + hi[k]) / 2);
  let r = 0;
  for (let i = 0; i < n; i++) r = Math.max(r, (X[i] - a) * (X[i] - a) + (Y[i] - b) * (Y[i] - b) + (Z[i] - c) * (Z[i] - c));
  return {sph: [a * s, b * s, c * s, Math.sqrt(r) * s], box: [...lo, ...hi].map(v => v * s)};
}
function mesh(S, e) {
  const {T, A, B, C, SIB, PP, SF, pa, pb, pc} = connect(S, e),
    nv = e.v,
    np = e.q,
    skin = e.k === 's',
    [X, Y, Z] = planes(S.p, np, 3, e.hp),
    out = {n: e.n, l: e.l || 0, k: e.k, v: nv, s: e.s};
  undo(X, np, pa, pb, pc);
  undo(Y, np, pa, pb, pc);
  undo(Z, np, pa, pb, pc);
  out.pos = (skin || e.k === 'a') && !e.f ? posInt(nv, PP, X, Y, Z, e.s) : posFloat(nv, PP, X, Y, Z, e.s);
  const G = new Float64Array(nv * 3),
    W = new Float64Array(np * 3),
    F = new Float64Array(nv * 3);
  geo(T, e.t * 3, nv, PP, X, Y, Z, G, W);
  normals(nv, e.nm, PP, G, W, skin ? SIB : null, S.n.b, S.n.o, (out.nrm = new Int8Array(nv * 4)), F);
  S.n.o += nv * 2;
  const q = new Int32Array(nv);
  shade(nv, e.c[2], Math.ceil(255 / e.c[1]) + 1, A, B, SIB, SF, S.c.b, S.c.o, q);
  paint(nv, e, B, SF, q, S.k.b, S.k.o, S.l.b, S.l.o, skin ? null : G22, (out.col = new Uint8Array(nv * 4)));
  S.c.o += nv;
  S.k.o += nv;
  if (e.al) S.l.o += nv;
  if (e.hu != null) {
    const [u, v] = planes(S.u, nv, 2, e.hu);
    if (e.k === 'a') {
      const x = S.x.b.slice(S.x.o, (S.x.o += e.ua * 8));
      planarUV(nv, e, S.m.b, S.m.o, new Int16Array(x.buffer), X, Y, Z, PP, G, out.col, SF, A, B, C, u, v, (out.auv = new Int16Array(nv * 2)));
      S.m.o += e.um;
    } else {
      undoUV(u, nv, A, B, C);
      undoUV(v, nv, A, B, C);
    }
    if (e.k !== 'a') out.uv = weave(new Uint16Array(nv * 2), u, v, nv, e.k === 'l' ? 257 : 65535 / ((1 << e.ub) - 1));
  }
  if (skin) {
    bones(nv, e, A, B, C, SF, S.b.b, S.b.o, S.w.b, S.w.o, (out.si = new Uint8Array(nv * 4)), (out.sw = new Uint8Array(nv * 4)));
    S.b.o += nv * (e.hb ? 2 : 1);
    S.w.o += e.wl;
    out.idx = tipsify(T, nv);
  } else {
    out.idx = T;
    Object.assign(out, bounds(np, X, Y, Z, e.s));
  }
  return out;
}
/** 舊格式（squeeze.py 的 enc）：臉部貼片照原樣存 */
function old(b, o, n, s, w) {
  const r = w === 2 ? new Uint16Array(n * s) : new Uint8Array(n * s),
    m = w === 2 ? 65535 : 255;
  for (let c = 0; c < s; c++) {
    let v = 0;
    for (let i = 0, k = c; i < n; i++, k += s) {
      v = (v + un(w === 2 ? (b[o + i] << 8) | b[o + n + i] : b[o + i])) & m;
      r[k] = v;
    }
    o += n * w;
  }
  return r;
}
/** 解一個資料檔（已解壓） */
export function decode(u) {
  const hl = u[0] | (u[1] << 8) | (u[2] << 16) | (u[3] << 24),
    head = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + hl)));
  let o = 4 + hl;
  if (head.world) return terrain(u, o, head);
  const S = {};
  [...KIND].forEach((k, i) => {
    S[k] = {b: u.subarray(o, o + head.s[i]), o: 0};
    o += head.s[i];
  });
  const r = {meshes: head.m.map(e => mesh(S, e))};
  if (head.face) {
    r.face = {};
    const x = S.x.b;
    for (const n in head.face) {
      const f = head.face[n],
        p = new Int16Array(old(x, f.op[0], f.v, 3, 2).buffer),
        pos = new Float32Array(f.v * 3),
        q = new Int8Array(old(x, f.on[0], f.v, 3, 1).buffer),
        nrm = new Int8Array(f.v * 4);
      for (let i = 0; i < pos.length; i++) pos[i] = p[i] * f.s;
      for (let i = 0; i < f.v; i++) for (let k = 0; k < 3; k++) nrm[i * 4 + k] = q[i * 3 + k];
      r.face[n] = {v: f.v, e: f.e, pos, nrm, uv: old(x, f.ou[0], f.v, 2, 2), idx: old(x, f.oi[0], f.i, 1, 2)};
    }
  }
  if (S.x.b.length && (head.raw || !head.face)) r.raw = S.x.b.slice();
  return r;
}
function terrain(u, o, head) {
  const {world: W, cols, n: N} = head,
    M = N * N,
    HT = new Float32Array(M),
    q = new Uint16Array(M);
  for (let j = 0, p = 0; j < N; j++)
    for (let i = 0; i < N; i++, p++)
      q[p] = (i ? q[p - 1] : 0) + (j ? q[p - N] : 0) - (i && j ? q[p - N - 1] : 0) + un((u[o + p] << 8) | u[o + M + p]);
  for (let i = 0; i < M; i++) HT[i] = W.hmin + (q[i] / 65535) * (W.hmax - W.hmin);
  const r = {b: u, o: o + M * 2};
  for (const [path, n, m, d, rows, hi, wide] of cols) {
    // 每欄一片；很寬的（遠山高度）整片存，和上一列相減
    const P = planes(r, rows, wide ? 1 : m, hi),
      k = 10 ** d,
      a = [];
    for (const c of P) for (let i = wide || 1; i < rows; i++) c[i] += c[i - (wide || 1)];
    for (let i = 0; i < rows; i++)
      if (n) a.push(P.map(c => c[i] / k));
      else for (const c of P) a.push(c[i] / k);
    let t = W;
    for (const x of path.slice(0, -1)) t = t[x];
    t[path[path.length - 1]] = a;
  }
  const PATHS = flatten(W, HT);
  return {WORLD: W, HT, PATHS, nd: normalMap(HT, N, W.size), nz: noise()};
}
// ---------------------------------------------------------------- 貼圖
/** webp → ImageBitmap。w 是要縮到的寬（0 不縮）、k 是縮放倍率，tiles 是把一張圖切成 n×n 格各自一張 */
async function bitmap(blob, {w = 0, k: scale = 1, flip = false, tiles = 0} = {}) {
  const o = {premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(flip ? {imageOrientation: 'flipY'} : {})};
  if (!tiles) {
    const i = await createImageBitmap(blob, o);
    if (scale < 1) w = Math.round(i.width * scale);
    if (!w || i.width <= w) return [i];
    const h = Math.round((i.height * w) / i.width),
      s = await createImageBitmap(i, {...o, imageOrientation: 'none', resizeWidth: w, resizeHeight: h, resizeQuality: 'high'});
    i.close();
    return [s];
  }
  const i = await createImageBitmap(blob, o),
    k = i.width / tiles,
    a = [];
  for (let l = 0; l < tiles * tiles; l++)
    a.push(
      await createImageBitmap(i, (l % tiles) * k, ((l / tiles) | 0) * k, k, k, {
        ...o,
        ...(w && w !== k ? {resizeWidth: w, resizeHeight: w, resizeQuality: 'high'} : {})
      })
    );
  i.close();
  return a;
}
// ---------------------------------------------------------------- 對外：一件工作
const bufs = o => {
  const s = new Set(),
    f = x => {
      if (!x || typeof x !== 'object') return;
      if (ArrayBuffer.isView(x)) s.add(x.buffer);
      else if (typeof ImageBitmap !== 'undefined' && x instanceof ImageBitmap) s.add(x);
      else if (x instanceof ArrayBuffer) s.add(x);
      else if (Array.isArray(x)) {
        if (typeof x[0] === 'object') x.forEach(f);
      } else if (!(x instanceof Blob)) Object.values(x).forEach(f);
    };
  f(o);
  return [...s];
};
/** op：unit 抓檔並解成網格；file 只抓檔（貼圖，回傳 Blob）；bmp 把 Blob 解成 ImageBitmap */
export async function job(m, prog) {
  if (m.op === 'unit') {
    let u = await grab(m.url, m.size, prog);
    if (m.js) u = unwrap(u);
    const r = decode(await inflate(u, m.raw));
    return {r, t: bufs(r)};
  }
  if (m.op === 'file') return {r: new Blob([await grab(m.url, m.size, prog)], {type: 'image/webp'}), t: []};
  if (m.op === 'bmp') {
    const r = await bitmap(m.blob, m.o);
    return {r, t: r};
  }
}
export const force = o => Object.assign(inflate, o);
if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
  self.onmessage = async ({data: m}) => {
    if (m.op === 'force') return force(m.o);
    try {
      let t0 = 0;
      const {r, t} = await job(m, n => {
        const t = performance.now();
        if (n === m.size || !n || t - t0 > 60) {
          t0 = t;
          self.postMessage({id: m.id, n});
        }
      });
      self.postMessage({id: m.id, r}, t);
    } catch (e) {
      self.postMessage({id: m.id, err: e.message || String(e)});
    }
  };
  self.postMessage({up: 1});
}
