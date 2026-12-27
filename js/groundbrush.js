// 地面用的筆刷印章：開機時用 2D 畫布畫一次，乾筆、暈染、草葉、落葉、卵石、稻草、腳印
import {T, clamp, rng} from './core.js';
import {tex} from './mat.js';
const K = 128;
// 印章編號（4×4 格）：0–2 乾筆、3 暈染、4–5 草葉、6 貼地小草、7 寬葉、8 落葉、9 竹葉、10 卵石、11 碎石、12 稻草、13 腳印、14 牛蹄、15 青苔
// 顏色的 r 放深淺（128 為原色）、g 放高低（128 為平地），透明度是筆觸的濃淡
export function paintAtlas() {
  const R = rng(1891),
    c = document.createElement('canvas');
  c.width = c.height = K;
  const g = c.getContext('2d', {willReadFrequently: true}),
    out = new Uint8Array(K * K * 16 * 4),
    ink = (t, h, a) => `rgba(${t | 0},${h | 0},0,${a})`,
    mid = K / 2;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  // 一片由粗到細的葉：從根部沿曲線畫到尖端
  const blade = (x, y, a, l, w, bend, t0, t1, al = 0.95) => {
    const n = 9;
    let px = x,
      py = y;
    for (let i = 1; i <= n; i++) {
      const u = i / n,
        b = a + bend * u,
        qx = px + (Math.cos(b) * l) / n,
        qy = py + (Math.sin(b) * l) / n;
      g.strokeStyle = ink(t0 + (t1 - t0) * u, 128 + 50 * Math.sin(u * 3.1), al);
      g.lineWidth = Math.max(0.8, w * (1 - u * 0.85) * Math.min(1, 0.55 + u * 2));
      g.beginPath();
      g.moveTo(px, py);
      g.lineTo(qx, qy);
      g.stroke();
      px = qx;
      py = qy;
    }
  };
  const blob = (x, y, r, k, sq = 1, rot = 0) => {
    g.beginPath();
    const p1 = R() * 6,
      p2 = R() * 6;
    for (let i = 0; i <= 28; i++) {
      const a = (i / 28) * 6.2832,
        q = r * (1 + k * (Math.sin(a * 3 + p1) * 0.5 + Math.sin(a * 5 + p2) * 0.3 + Math.sin(a * 9 + p1 * 2) * 0.2)),
        X = Math.cos(a) * q,
        Y = Math.sin(a) * q * sq;
      g.lineTo(x + X * Math.cos(rot) - Y * Math.sin(rot), y + X * Math.sin(rot) + Y * Math.cos(rot));
    }
    g.closePath();
  };
  const stone = (x, y, r, sq, rot) => {
    // 底下一圈壓進土裡的暗邊，再疊亮面
    g.fillStyle = ink(70, 118, 0.42);
    blob(x + r * 0.08, y + r * 0.13, r * 1.1, 0.06, sq, rot);
    g.fill();
    const t = 118 + R() * 40;
    for (let i = 0; i < 6; i++) {
      const u = i / 5;
      g.fillStyle = ink(t * (0.84 + 0.3 * u), 140 + 110 * u, 1);
      blob(x - r * 0.12 * u, y - r * 0.16 * u, r * (1 - u * 0.55), 0.07, sq, rot);
      g.fill();
    }
    g.fillStyle = ink(214, 250, 0.5);
    blob(x - r * 0.24, y - r * 0.26, r * 0.26, 0.1, 0.6, rot);
    g.fill();
  };
  const draw = [
    // 乾筆三種：鬃毛一絲一絲，收筆處露白
    ...[0, 1, 2].map(v => () => {
      const n = [30, 22, 26][v],
        hw = [34, 26, 42][v],
        cv = [6, -9, 3][v];
      for (let i = 0; i < n; i++) {
        const u = (i + 0.5) / n,
          e = Math.sin(u * Math.PI),
          y = mid + (u - 0.5) * 2 * hw,
          a = 8 + (1 - e) * 26 + R() * 12,
          b = K - 6 - (1 - e) * 30 - R() * 26,
          t = 128 + (R() - 0.5) * 74;
        g.strokeStyle = ink(t, 128 + (R() - 0.5) * 60, (0.32 + 0.5 * R()) * (0.55 + 0.45 * e));
        g.lineWidth = (hw * 2) / n + 1.2 + R() * 1.6;
        g.beginPath();
        g.moveTo(a, y);
        g.quadraticCurveTo(mid, y + cv + (R() - 0.5) * 2, b, y + (R() - 0.5) * 3);
        g.stroke();
        if (R() < (v === 2 ? 0.55 : 0.3)) {
          // 飛白
          g.globalCompositeOperation = 'destination-out';
          g.lineWidth = 1 + R() * 1.6;
          g.strokeStyle = `rgba(0,0,0,${0.4 + R() * 0.5})`;
          const x = mid + (R() - 0.1) * 40;
          g.beginPath();
          g.moveTo(x, y + cv * 0.5);
          g.lineTo(x + 10 + R() * 34, y + cv * 0.3);
          g.stroke();
          g.globalCompositeOperation = 'source-over';
        }
      }
    }),
    // 暈染：中間淡、邊緣積色
    () => {
      for (let i = 0; i < 5; i++) {
        g.fillStyle = ink(134 + (R() - 0.5) * 16, 128, 0.2);
        blob(mid + (R() - 0.5) * 9, mid + (R() - 0.5) * 9, 44 - i * 4, 0.16, 0.86, R());
        g.fill();
      }
      g.strokeStyle = ink(92, 128, 0.34);
      g.lineWidth = 2.6;
      blob(mid, mid, 46, 0.16, 0.86, 0.4);
      g.stroke();
      for (let i = 0; i < 60; i++) {
        g.fillStyle = ink(R() < 0.5 ? 104 : 150, 128, 0.14);
        const a = R() * 6.28,
          r = Math.sqrt(R()) * 40;
        g.beginPath();
        g.arc(mid + Math.cos(a) * r, mid + Math.sin(a) * r * 0.86, 1 + R() * 3, 0, 7);
        g.fill();
      }
    },
    // 草叢筆觸兩種：從根部散開的草葉
    ...[0, 1].map(v => () => {
      const n = v ? 11 : 16;
      for (let i = 0; i < n; i++) {
        const s = R(),
          a = v ? (R() - 0.5) * 1.5 : (R() - 0.5) * 2.3;
        blade(20 + R() * 16, mid + (R() - 0.5) * (v ? 34 : 24), a, 52 + s * 44, v ? 9 : 6.5, (R() - 0.5) * 1.1, 74 + R() * 22, 142 + R() * 62);
      }
    }),
    // 貼地的小草心：三片一組的圓葉（酢漿草、車前這類）
    () => {
      for (let i = 0; i < 9; i++) {
        const a = R() * 6.28,
          r = Math.sqrt(R()) * 38,
          x = mid + Math.cos(a) * r,
          y = mid + Math.sin(a) * r,
          o = R() * 6;
        for (let k = 0; k < 3; k++) {
          const b = o + k * 2.094,
            q = 9 + R() * 2,
            t = 116 + R() * 58;
          for (const [e, d] of [
            [1, 0],
            [0.62, 26]
          ]) {
            g.fillStyle = ink(t + d, 150 + d * 2, 0.95);
            g.beginPath();
            g.ellipse(x + Math.cos(b) * q * 0.72, y + Math.sin(b) * q * 0.72, q * 0.78 * e, q * 0.6 * e, b, 0, 7);
            g.fill();
          }
        }
      }
    },
    // 寬葉草：竹葉草一類
    () => {
      for (let i = 0; i < 9; i++)
        blade(24 + R() * 22, mid + (R() - 0.5) * 40, (R() - 0.5) * 2.2, 40 + R() * 36, 19, (R() - 0.5) * 0.7, 88 + R() * 20, 138 + R() * 40);
    },
    // 樟、榕一類的落葉
    () => {
      const t = 128;
      g.fillStyle = ink(62, 122, 0.4);
      g.beginPath();
      g.ellipse(mid + 4, mid + 7, 47, 25, 0, 0, 7);
      g.fill();
      for (const s of [-1, 1]) {
        g.fillStyle = ink(t + s * 20, s > 0 ? 205 : 170, 1);
        g.beginPath();
        g.moveTo(14, mid);
        g.bezierCurveTo(40, mid + s * -40, 88, mid + s * -30, 118, mid);
        g.closePath();
        g.fill();
      }
      g.strokeStyle = ink(190, 220, 0.8);
      g.lineWidth = 2.4;
      g.beginPath();
      g.moveTo(4, mid + 2);
      g.quadraticCurveTo(60, mid - 3, 112, mid);
      g.stroke();
    },
    // 竹葉：細長一片
    () => {
      for (const [y, a, l] of [
        [44, 0.1, 104],
        [84, -0.16, 88]
      ]) {
        g.save();
        g.translate(12, y);
        g.rotate(a);
        g.fillStyle = ink(70, 122, 0.35);
        g.beginPath();
        g.ellipse(l / 2 + 2, 5, l / 2, 8, 0, 0, 7);
        g.fill();
        for (const s of [-1, 1]) {
          g.fillStyle = ink(128 + s * 18, 190, 1);
          g.beginPath();
          g.moveTo(0, 0);
          g.quadraticCurveTo(l * 0.35, s * -13, l, 0);
          g.closePath();
          g.fill();
        }
        g.restore();
      }
    },
    () => stone(mid, mid, 44, 0.74, 0.3),
    () => {
      for (let i = 0; i < 17; i++) {
        const a = R() * 6.28,
          r = Math.sqrt(R()) * 46;
        stone(mid + Math.cos(a) * r, mid + Math.sin(a) * r, 5 + R() * R() * 14, 0.6 + R() * 0.35, R() * 3);
      }
    },
    // 稻草屑
    () => {
      for (let i = 0; i < 22; i++) {
        const x = 16 + R() * 96,
          y = 16 + R() * 96,
          a = R() * 3.14,
          l = 14 + R() * 32;
        for (const [d, t, h, w] of [
          [2, 60, 124, 3],
          [0, 130 + R() * 70, 196, 2.2]
        ]) {
          g.strokeStyle = ink(t, h, d ? 0.35 : 0.95);
          g.lineWidth = w;
          g.beginPath();
          g.moveTo(x - Math.cos(a) * l * 0.5 + d, y - Math.sin(a) * l * 0.5 + d);
          g.lineTo(x + Math.cos(a) * l * 0.5 + d, y + Math.sin(a) * l * 0.5 + d);
          g.stroke();
        }
      }
    },
    // 草鞋或赤腳踩過的淺印
    () => {
      for (let i = 0; i < 5; i++) {
        const k = 1 - i * 0.12;
        g.fillStyle = ink(84 + i * 3, 104 - i * 10, 0.3);
        g.beginPath();
        g.ellipse(78, mid, 32 * k, 20 * k, 0, 0, 7);
        g.ellipse(34, mid + 2, 18 * k, 14 * k, 0, 0, 7);
        g.fill();
      }
      g.strokeStyle = ink(172, 160, 0.35);
      g.lineWidth = 3;
      g.beginPath();
      g.ellipse(78, mid, 36, 24, 0, -2.6, 0.3);
      g.stroke();
    },
    // 牛蹄：兩瓣
    () => {
      for (const s of [-1, 1])
        for (let i = 0; i < 5; i++) {
          const k = 1 - i * 0.13;
          g.fillStyle = ink(76, 96 - i * 12, 0.32);
          g.beginPath();
          g.ellipse(66, mid + s * 17, 34 * k, 14 * k, s * 0.14, 0, 7);
          g.fill();
        }
    },
    // 青苔與細碎的地被
    () => {
      for (let i = 0; i < 130; i++) {
        const a = R() * 6.28,
          r = Math.pow(R(), 0.7) * 50,
          q = 2 + R() * 6 * (1 - r / 60);
        g.fillStyle = ink(92 + R() * 84, 140 + R() * 50, 0.6);
        g.beginPath();
        g.arc(mid + Math.cos(a) * r, mid + Math.sin(a) * r * 0.9, q, 0, 7);
        g.fill();
      }
    }
  ];
  draw.forEach((f, i) => {
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalCompositeOperation = 'source-over';
    g.clearRect(0, 0, K, K);
    f();
    const d = g.getImageData(0, 0, K, K).data,
      ox = (i % 4) * K,
      oy = (i >> 2) * K;
    for (let y = 0; y < K; y++)
      for (let x = 0; x < K; x++) {
        const p = (y * K + x) * 4,
          q = ((oy + y) * K * 4 + ox + x) * 4,
          // 靠格子邊緣淡掉，縮圖時不會滲到隔壁
          e = Math.min(1, Math.min(x, y, K - 1 - x, K - 1 - y) / 5),
          a = d[p + 3];
        out[q] = a ? d[p] : 128;
        out[q + 1] = a ? d[p + 1] : 128;
        out[q + 2] = 0;
        out[q + 3] = a * e;
      }
  });
  const t = new T.DataTexture(out, K * 4, K * 4);
  t.magFilter = T.LinearFilter;
  t.minFilter = T.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

/** 貼近看才需要的細節，兩公尺一循環：r 草葉細筆、g 土面的刷痕與砂粒；b、a 沿用原本的岩層貼圖 */
export function paintDetail(aniso) {
  const n = 512,
    R = rng(1737),
    lay = f => {
      const c = document.createElement('canvas');
      c.width = c.height = n;
      const g = c.getContext('2d', {willReadFrequently: true});
      g.fillStyle = '#808080';
      g.fillRect(0, 0, n, n);
      g.lineCap = 'round';
      // 靠邊的筆畫在對面再畫一次，才能無縫重複
      const put = (x, y, h) => {
        for (const a of [-n, 0, n])
          for (const b of [-n, 0, n]) {
            if (x + a < -50 || x + a > n + 50 || y + b < -50 || y + b > n + 50) continue;
            g.setTransform(1, 0, 0, 1, x + a, y + b);
            h();
          }
      };
      f(g, put);
      return g.getImageData(0, 0, n, n).data;
    },
    gray = (v, a) => `rgba(${v | 0},${v | 0},${v | 0},${a})`,
    gr = lay((g, put) => {
      for (let i = 0; i < 2600; i++) {
        const a = R() * 6.28,
          l = 10 + R() * 20,
          b = (R() - 0.5) * 12,
          v = i < 1300 ? 62 + R() * 50 : 128 + R() * 84,
          w = 1.2 + R() * 1.8;
        put(R() * n, R() * n, () => {
          g.rotate(a);
          g.strokeStyle = gray(v, 0.6);
          g.lineWidth = w;
          g.beginPath();
          g.moveTo(0, 0);
          g.quadraticCurveTo(l * 0.5, b * 0.3, l, b);
          g.stroke();
        });
      }
    }),
    so = lay((g, put) => {
      // 乾筆刮過的細痕
      for (let i = 0; i < 900; i++) {
        const a = (R() - 0.5) * 1.1 + (R() < 0.3 ? 1.57 : 0),
          l = 14 + R() * 46,
          v = R() < 0.5 ? 78 + R() * 30 : 146 + R() * 44,
          w = 0.7 + R() * 1.3,
          b = (R() - 0.5) * 2,
          al = 0.16 + R() * 0.24;
        put(R() * n, R() * n, () => {
          g.rotate(a);
          g.strokeStyle = gray(v, al);
          g.lineWidth = w;
          g.beginPath();
          g.moveTo(-l / 2, 0);
          g.quadraticCurveTo(0, b, l / 2, 0);
          g.stroke();
        });
      }
      // 砂粒：一點亮、下緣一點暗
      for (let i = 0; i < 1500; i++) {
        const r = 0.6 + R() * R() * 2.6,
          v = 150 + R() * 70;
        put(R() * n, R() * n, () => {
          g.fillStyle = gray(66, 0.42);
          g.beginPath();
          g.ellipse(r * 0.25, r * 0.45, r * 1.1, r * 0.8, 0, 0, 7);
          g.fill();
          g.fillStyle = gray(v, 0.8);
          g.beginPath();
          g.ellipse(0, 0, r, r * 0.72, 0, 0, 7);
          g.fill();
        });
      }
    }),
    old = tex.det.image.data,
    d = new Uint8Array(n * n * 4);
  for (let i = 0; i < n * n * 4; i += 4) {
    d[i] = gr[i];
    d[i + 1] = clamp(so[i] + (R() - 0.5) * 22, 0, 255);
    d[i + 2] = old[i + 2];
    d[i + 3] = old[i + 3];
  }
  const t = new T.DataTexture(d, n, n);
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.magFilter = T.LinearFilter;
  t.minFilter = T.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = aniso;
  t.needsUpdate = true;
  return t;
}
