// 常有人走動、坐下來歇腳的地方，草被踩得比較矮。[x, z, 半徑, 草高的倍數]
const L = [
  [25, -88, 14, 0.36], // 公館前的溪邊
  [-21, 64.5, 13, 0.5] // 渡船頭後山看得到河谷的山頭
];
export const trodden = (x, z) => {
  let k = 1;
  for (const [a, b, r, h] of L) {
    const d = Math.hypot(x - a, z - b) / r;
    if (d < 1) k = Math.min(k, d < 0.72 ? h : h + ((1 - h) * (d - 0.72)) / 0.28);
  }
  return k;
};
