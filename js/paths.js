// 山路整平：沿路每公尺取樣，縱剖面平滑後把路面與兩側緩緩帶過去，陡坡不再打滑；近水處保留原地形。
// 純計算、不碰 three，所以可以在 worker 裡跑（以前在主執行緒，手機上要卡三、四百毫秒）
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  lerp = (a, b, t) => a + (b - a) * t,
  sm = (a, b, x) => {
    x = clamp((x - a) / (b - a));
    return x * x * (3 - 2 * x);
  };
/** 直接改 HT（Float32Array，N×N），回傳每條路的取樣點 [x,z,高,離水,方向,坡度] */
export function flatten(WORLD, HT) {
  const N = WORLD.n,
    S = WORLD.size,
    H = (x, z) => {
      const u = clamp((x / S + 0.5) * (N - 1), 0, N - 1.001),
        v = clamp((z / S + 0.5) * (N - 1), 0, N - 1.001),
        i = u | 0,
        j = v | 0,
        a = u - i,
        b = v - j,
        p = j * N + i;
      return (HT[p] * (1 - a) + HT[p + 1] * a) * (1 - b) + (HT[p + N] * (1 - a) + HT[p + N + 1] * a) * b;
    };
  const PATHS = [];
  const M = N * N,
    bd = new Float32Array(M).fill(99),
    bh = new Float32Array(M),
    bw = new Float32Array(M),
    // 溪流點先攤平；用平方距離先篩，近的才算（結果和逐點算完全一樣）
    pts = [WORLD.main, WORLD.creek, WORLD.rill].map((a, q) =>
      Float64Array.from(a.flatMap(p => [p[0], p[1], p[3], (q ? p[3] * 1.7 + 1 : 9 + p[3] * 2.2) ** 2 * 1.0001]))
    ),
    wet = (x, z) => {
      let k = 1;
      for (let q = 0; q < 3; q++) {
        const a = pts[q];
        for (let i = 0; i < a.length; i += 4) {
          const dx = a[i] - x,
            dz = a[i + 1] - z;
          if (dx * dx + dz * dz > a[i + 3]) continue;
          const D = Math.hypot(dx, dz),
            w = a[i + 2];
          if (!q) {
            const d = D - w * 2.2;
            if (d < 9) k = Math.min(k, sm(1, 8, d));
          } else if (D < w * 1.7 + 1) k = Math.min(k, sm(w * 1.1, w * 1.45 + 0.4, D));
        }
      }
      return k;
    };
  for (const k in WORLD.paths) {
    const P = WORLD.paths[k],
      s = [];
    for (let i = 1; i < P.length; i++) {
      const [a, b] = [P[i - 1], P[i]],
        l = Math.hypot(b[0] - a[0], b[1] - a[1]),
        n = Math.max(1, Math.round(l));
      for (let j = 0; j < n; j++) s.push([lerp(a[0], b[0], j / n), lerp(a[1], b[1], j / n)]);
    }
    s.push(P[P.length - 1].slice(0, 2));
    const h = s.map(p => H(p[0], p[1])),
      n = s.length;
    s.forEach((p, i) => {
      let a = 0,
        w = 0;
      for (let j = -20; j <= 20; j++) {
        const q = Math.exp((-j * j) / 98),
          t = clamp(i + j, 0, n - 1);
        a += h[t] * q;
        w += q;
      }
      const e = sm(0, 12, Math.min(i, n - 1 - i));
      p[2] = lerp(h[i], a / w, e);
      p[3] = wet(p[0], p[1]);
    });
    s.forEach((p, i) => {
      const a = s[Math.max(0, i - 1)],
        b = s[Math.min(n - 1, i + 1)];
      p[4] = Math.atan2(b[0] - a[0], b[1] - a[1]);
      p[5] = Math.abs(b[2] - a[2]) / Math.max(0.1, Math.hypot(b[0] - a[0], b[1] - a[1]));
      const u = (p[0] / S + 0.5) * (N - 1),
        v = (p[1] / S + 0.5) * (N - 1),
        c = S / (N - 1);
      for (let y = Math.max(0, Math.ceil(v - 4)); y <= Math.min(N - 1, v + 4); y++)
        for (let x = Math.max(0, Math.ceil(u - 4)); x <= Math.min(N - 1, u + 4); x++) {
          const d = Math.hypot(x - u, y - v) * c,
            m = y * N + x;
          if (d < bd[m]) {
            bd[m] = d;
            bh[m] = p[2];
            bw[m] = p[3];
          }
        }
    });
    PATHS.push({k, s});
  }
  for (let i = 0; i < M; i++) if (bd[i] < 7) HT[i] = lerp(HT[i], bh[i], (1 - sm(1.7, 6.8, bd[i])) * bw[i]);
  return PATHS;
}
/** 地形法線貼圖（RGBA8，朝上為綠） */
export function normalMap(HT, N, S) {
  const nd = new Uint8Array(N * N * 4),
    e = S / (N - 1);
  for (let j = 0, p = 0; j < N; j++)
    for (let i = 0; i < N; i++, p += 4) {
      const a = HT[j * N + Math.max(0, i - 1)] - HT[j * N + Math.min(N - 1, i + 1)],
        b = HT[Math.max(0, j - 1) * N + i] - HT[Math.min(N - 1, j + 1) * N + i],
        l = 1 / Math.sqrt(a * a + 4 * e * e + b * b);
      nd[p] = (a * l * 0.5 + 0.5) * 255;
      nd[p + 1] = (2 * e * l * 0.5 + 0.5) * 255;
      nd[p + 2] = (b * l * 0.5 + 0.5) * 255;
      nd[p + 3] = 255;
    }
  return nd;
}
/** 可平鋪筆觸噪聲（RGBA8，256×256）：R 低頻 G 中頻 B 細筆觸 */
export function noise() {
  let s = 9;
  const R = () => {
      s = (s + 0x6d2b79f5) | 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    },
    M = 256,
    nz = new Uint8Array(M * M * 4),
    ly = k => {
      const g = new Float32Array(k * k).map(() => R());
      return (x, y) => {
        x *= k;
        y *= k;
        const i = x | 0,
          j = y | 0,
          a = x - i,
          b = y - j,
          u = a * a * (3 - 2 * a),
          v = b * b * (3 - 2 * b),
          i1 = (i + 1) % k,
          j0 = (j % k) * k,
          j1 = ((j + 1) % k) * k;
        return (g[j0 + (i % k)] * (1 - u) + g[j0 + i1] * u) * (1 - v) + (g[j1 + (i % k)] * (1 - u) + g[j1 + i1] * u) * v;
      };
    },
    L = [4, 8, 16, 32, 64, 128].map(ly),
    st = ly(128);
  for (let j = 0, p = 0; j < M; j++)
    for (let i = 0; i < M; i++, p += 4) {
      const x = i / M,
        y = j / M,
        l2 = L[2](x, y),
        l3 = L[3](x, y),
        l4 = L[4](x, y);
      nz[p] = 255 * (L[0](x, y) * 0.5 + L[1](x, y) * 0.27 + l2 * 0.15 + l3 * 0.08);
      nz[p + 1] = 255 * (l2 * 0.5 + l3 * 0.3 + l4 * 0.2);
      nz[p + 2] = 255 * (l4 * 0.5 + L[5](x, y) * 0.5);
      nz[p + 3] = 255 * st(x, y);
    }
  return nz;
}
