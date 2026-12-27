// 動物雕塑核心：距離場求值、表面網格（surface nets）、帶權重的二次誤差減面。由 sculpt.py 編譯並呼叫
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define PN 40 // 每個形體的參數個數
#define SN 16 // 骨幹每個取樣點的參數個數
typedef float f32;

static inline f32 dot3(const f32 *a, const f32 *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

// 橢球：p[10..12] 中心、[13..21] 三個軸、[22..24] 半徑
static f32 d_ell(const f32 *p, const f32 *q) {
  f32 v[3] = {q[0] - p[10], q[1] - p[11], q[2] - p[12]}, k0 = 0, k1 = 0;
  for (int i = 0; i < 3; i++) {
    f32 c = dot3(v, p + 13 + i * 3), r = p[22 + i], a = c / r, b = a / r;
    k0 += a * a;
    k1 += b * b;
  }
  k0 = sqrtf(k0);
  k1 = sqrtf(k1);
  if (k1 < 1e-6f) return -fminf(p[22], fminf(p[23], p[24]));
  return k0 * (k0 - 1.f) / k1;
}

// 骨幹：沿曲線放樣的橢圓截面。取樣點：[0]中心 [3]切線 [6]側向 [9]上向 [12]側半徑 [13]上半徑 [14]下半徑 [15]截面指數
// out（可為空）：t, x, y, 縱向超出量
static f32 d_tube(const f32 *p, const f32 *S, const f32 *q, f32 *out) {
  int off = (int)p[3], n = (int)p[4], bi = 0;
  const f32 *s = S + off * SN;
  f32 bd = 1e30f;
#define NEAR(i) { const f32 *c = s + (i) * SN; f32 x = q[0] - c[0], y = q[1] - c[1], z = q[2] - c[2], d = x * x + y * y + z * z; if (d < bd) bd = d, bi = i; }
  for (int i = 0; i < n; i += 5) NEAR(i) // 先粗找，再在附近細找
  for (int i = bi - 4 > 0 ? bi - 4 : 0, e = bi + 4 < n - 1 ? bi + 4 : n - 1; i <= e; i++) NEAR(i)
  const f32 *a = s + bi * SN;
  f32 v[3] = {q[0] - a[0], q[1] - a[1], q[2] - a[2]}, along = dot3(v, a + 3), t = 0;
  int j = bi + (along > 0 ? 1 : -1), end = 0;
  f32 m[SN], dl = 1e-6f;
  if (j < 0 || j >= n) {
    end = 1;
    memcpy(m, a, sizeof m);
    j = bi;
  } else {
    const f32 *b = s + j * SN;
    f32 e[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]}, l2 = dot3(e, e) + 1e-12f;
    dl = sqrtf(l2);
    t = dot3(v, e) / l2;
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    for (int i = 0; i < SN; i++) m[i] = a[i] + (b[i] - a[i]) * t;
  }
  f32 w[3] = {q[0] - m[0], q[1] - m[1], q[2] - m[2]}, x = dot3(w, m + 6), y = dot3(w, m + 9), l = dot3(w, m + 3), rx = m[12], ry = y > 0 ? m[13] : m[14], e = m[15],
      ax = fabsf(x) / rx, ay = fabsf(y) / ry, r = e < 2.01f && e > 1.99f ? sqrtf(ax * ax + ay * ay) : powf(powf(ax, e) + powf(ay, e), 1.f / e), R = sqrtf(x * x + y * y), d;
  if (out) {
    out[0] = (bi + (j - bi) * t) / (f32)(n - 1);
    out[1] = x;
    out[2] = y;
    out[3] = end ? l : 0;
  }
  if (end) {
    f32 cl = bi == 0 ? p[10] : p[11], z = l / cl, r3 = sqrtf(r * r + z * z), L = sqrtf(R * R + l * l);
    if (r3 < 1e-5f) return -fminf(rx, ry);
    return L * (1.f - 1.f / r3);
  }
  if (r < 1e-5f) d = -fminf(rx, ry);
  else d = R * (1.f - 1.f / r);
  if (R > 1e-6f && j != bi) { // 半徑沿軸變化時，把距離修成垂直於表面
    const f32 *b = s + j * SN;
    f32 cx = x * x / (R * R), dr = (cx * (b[12] - a[12]) + (1 - cx) * (y > 0 ? b[13] - a[13] : b[14] - a[14])) / dl;
    d /= sqrtf(1.f + dr * dr);
  }
  return d;
}

static inline f32 smin(f32 a, f32 b, f32 k) {
  f32 h = k - fabsf(a - b);
  if (h <= 0) return a < b ? a : b;
  h /= k;
  return (a < b ? a : b) - h * h * k * .25f;
}

// 型別 0 橢球、1 骨幹、2 平面（p[10] 過點、[13] 法線，法線反側為內）
static f32 dist(const f32 *p, const f32 *S, const f32 *q) {
  if (p[0] < .5f) return d_ell(p, q);
  if (p[0] < 1.5f) return d_tube(p, S, q, 0);
  f32 v[3] = {q[0] - p[10], q[1] - p[11], q[2] - p[12]};
  return dot3(v, p + 13);
}

// 眼瞼：p[10] 中心、[13] 朝外、[16] 往前眼角、[19] 往上、[22] 眼球半徑、[23] 眼瞼厚、[24] 眼裂半寬、[25] 上緣、[26] 下緣、[27] 傾角、[28] 融合
static f32 op_eye(const f32 *p, const f32 *q, f32 d) {
  f32 R = p[22], v[3] = {(q[0] - p[10]) / R, (q[1] - p[11]) / R, (q[2] - p[12]) / R}, a0 = dot3(v, p + 16), b0 = dot3(v, p + 19), c = dot3(v, p + 13), n = sqrtf(dot3(v, v)),
      ct = cosf(p[27]), st = sinf(p[27]), a = a0 * ct + b0 * st, b = b0 * ct - a0 * st, u = a / p[24], s = 1.f - u * u, hu = s > 0 ? powf(s, .62f) : s * 1.2f;
  d = smin(d, (n - 1.f - p[23]) * R, p[28] * R);
  f32 g = fminf(p[25] * hu - b, b + p[26] * hu); // 正值在眼裂之內
  g = fminf(g, c + .15f);
  g = fminf(g, 1.9f - n);
  return -smin(-d, -g * R * .8f, .07f * R) ;
}

static f32 field(const f32 *P, int np, const f32 *S, const f32 *q0) {
  f32 d = 1e3f, q[3] = {fabsf(q0[0]), q0[1], q0[2]}, m[3] = {-q[0], q[1], q[2]};
  for (int i = 0; i < np; i++) {
    const f32 *p = P + i * PN;
    f32 k = p[5], v[3] = {q[0] - p[6], q[1] - p[7], q[2] - p[8]}, b = sqrtf(dot3(v, v)) - p[9];
    int op = (int)p[1];
    if (op == 0 ? b > d + k : op == 1 ? b > k - d : b > fmaxf(d, 0) + k) continue;
    if (op == 2) {
      d = op_eye(p, q, d);
      continue;
    }
    f32 e = dist(p, S, q);
    if (p[2] > .5f) {
      f32 w[3] = {m[0] - p[6], v[1], v[2]};
      if (sqrtf(dot3(w, w)) - p[9] < fabsf(e) + k) e = smin(e, dist(p, S, m), k * .8f + 1e-6f);
    }
    if (op == 0) d = smin(d, e, k);
    else d = -smin(-d, e, k);
  }
  return d;
}

void sdf(const f32 *P, int np, const f32 *S, const f32 *Q, int n, f32 *out) {
  for (int i = 0; i < n; i++) out[i] = field(P, np, S, Q + i * 3);
}
// 個別形體的距離（權重與毛流用）
void each(const f32 *P, int np, const f32 *S, const f32 *Q, int n, f32 *out) {
  for (int i = 0; i < n; i++) {
    f32 q[3] = {fabsf(Q[i * 3]), Q[i * 3 + 1], Q[i * 3 + 2]};
    for (int j = 0; j < np; j++) out[i * np + j] = P[j * PN + 1] < .5f ? dist(P + j * PN, S, q) : 1e3f;
  }
}
void tubec(const f32 *p, const f32 *S, const f32 *Q, int n, f32 *out) {
  for (int i = 0; i < n; i++) {
    f32 q[3] = {fabsf(Q[i * 3]), Q[i * 3 + 1], Q[i * 3 + 2]};
    out[i * 5 + 4] = d_tube(p, S, q, out + i * 5);
  }
}

// 稀疏求值：離表面遠的方塊只算一次
void grid(const f32 *P, int np, const f32 *S, const f32 *X, int nx, const f32 *Y, int ny, const f32 *Z, int nz, f32 *D) {
  const int B = 6;
  for (int i0 = 1; i0 < nx; i0 += B)
    for (int j0 = 0; j0 < ny; j0 += B)
      for (int k0 = 0; k0 < nz; k0 += B) {
        int i1 = i0 + B < nx ? i0 + B : nx, j1 = j0 + B < ny ? j0 + B : ny, k1 = k0 + B < nz ? k0 + B : nz;
        f32 c[3] = {(X[i0] + X[i1 - 1]) * .5f, (Y[j0] + Y[j1 - 1]) * .5f, (Z[k0] + Z[k1 - 1]) * .5f}, a = X[i1 - 1] - X[i0], b = Y[j1 - 1] - Y[j0], e = Z[k1 - 1] - Z[k0],
            h = .5f * sqrtf(a * a + b * b + e * e), d = field(P, np, S, c);
        int far = fabsf(d) > h * 2.f + 2.f * (X[i1 - 1] - X[i1 - 2 > 0 ? i1 - 2 : 0]);
        for (int i = i0; i < i1; i++)
          for (int j = j0; j < j1; j++)
            for (int k = k0; k < k1; k++) {
              f32 q[3] = {X[i], Y[j], Z[k]};
              D[((long)i * ny + j) * nz + k] = far ? d : field(P, np, S, q);
            }
      }
  memcpy(D, D + (long)ny * nz, sizeof(f32) * ny * nz); // 左右對稱，x=0 兩側相同
}

// surface nets：第一層格子以 x=0 為中心，對稱面上的頂點剛好落在 x=0
void nets(const f32 *D, int nx, int ny, int nz, const f32 *X, const f32 *Y, const f32 *Z, f32 *V, int *F, int maxv, int maxf, int *nv, int *nf) {
  long cy = ny - 1, cz = nz - 1;
  int *id = malloc(sizeof(int) * (nx - 1) * cy * cz);
  int v = 0, f = 0;
#define DD(i, j, k) D[((long)(i)*ny + (j)) * nz + (k)]
  for (int i = 0; i < nx - 1; i++)
    for (int j = 0; j < ny - 1; j++)
      for (int k = 0; k < nz - 1; k++) {
        int m = 0;
        f32 c[8];
        for (int q = 0; q < 8; q++) {
          c[q] = DD(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2));
          if (c[q] < 0) m++;
        }
        id[((long)i * cy + j) * cz + k] = -1;
        if (m == 0 || m == 8 || v >= maxv) continue;
        f32 s[3] = {0, 0, 0};
        int n = 0;
        for (int q = 0; q < 8; q++)
          for (int a = 0; a < 3; a++) {
            int r = q | 1 << a;
            if (r == q || (c[q] < 0) == (c[r] < 0)) continue;
            f32 t = c[q] / (c[q] - c[r]), o[3] = {q & 1, q >> 1 & 1, q >> 2};
            o[a] = t;
            for (int z = 0; z < 3; z++) s[z] += o[z];
            n++;
          }
        V[v * 3] = i == 0 ? 0 : X[i] + (X[i + 1] - X[i]) * s[0] / n;
        V[v * 3 + 1] = Y[j] + (Y[j + 1] - Y[j]) * s[1] / n;
        V[v * 3 + 2] = Z[k] + (Z[k + 1] - Z[k]) * s[2] / n;
        id[((long)i * cy + j) * cz + k] = v++;
      }
#define ID(i, j, k) id[((long)(i)*cy + (j)) * cz + (k)]
  for (int i = 1; i < nx - 1; i++)
    for (int j = 1; j < ny - 1; j++)
      for (int k = 1; k < nz - 1; k++) {
        int in = DD(i, j, k) < 0;
        for (int a = 0; a < 3; a++) {
          int o = a == 0 ? DD(i + 1, j, k) < 0 : a == 1 ? DD(i, j + 1, k) < 0 : DD(i, j, k + 1) < 0;
          if (o == in || f + 2 > maxf) continue;
          int q[4];
          if (a == 0) q[0] = ID(i, j - 1, k - 1), q[1] = ID(i, j, k - 1), q[2] = ID(i, j, k), q[3] = ID(i, j - 1, k);
          else if (a == 1) q[0] = ID(i - 1, j, k - 1), q[1] = ID(i - 1, j, k), q[2] = ID(i, j, k), q[3] = ID(i, j, k - 1);
          else q[0] = ID(i - 1, j - 1, k), q[1] = ID(i, j - 1, k), q[2] = ID(i, j, k), q[3] = ID(i - 1, j, k);
          if (q[0] < 0 || q[1] < 0 || q[2] < 0 || q[3] < 0) continue;
          if (!in) { int t = q[1]; q[1] = q[3]; q[3] = t; }
          f32 d0 = 0, d1 = 0;
          for (int z = 0; z < 3; z++) {
            f32 u = V[q[0] * 3 + z] - V[q[2] * 3 + z], w = V[q[1] * 3 + z] - V[q[3] * 3 + z];
            d0 += u * u;
            d1 += w * w;
          }
          int A[6] = {q[0], q[1], q[2], q[0], q[2], q[3]}, B[6] = {q[0], q[1], q[3], q[1], q[2], q[3]};
          memcpy(F + f * 3, d0 < d1 ? A : B, sizeof A);
          f += 2;
        }
      }
  free(id);
  *nv = v;
  *nf = f;
}

// ---- 減面：每個頂點可給權重（眼、鼻、趾保留較密），x=0 的邊界頂點只在對稱面上移動
typedef struct { double a[10]; } Q10;
typedef struct { double c; int u, v, su, sv; double p[3]; } Edge;
typedef struct { int *f, n, cap; } List;
static double qerr(const Q10 *q, const double *p) {
  double x = p[0], y = p[1], z = p[2];
  const double *a = q->a;
  return a[0] * x * x + 2 * a[1] * x * y + 2 * a[2] * x * z + 2 * a[3] * x + a[4] * y * y + 2 * a[5] * y * z + 2 * a[6] * y + a[7] * z * z + 2 * a[8] * z + a[9];
}
static void qplane(Q10 *q, double x, double y, double z, double d, double w) {
  double v[10] = {x * x, x * y, x * z, x * d, y * y, y * z, y * d, z * z, z * d, d * d};
  for (int i = 0; i < 10; i++) q->a[i] += v[i] * w;
}
static void qpoint(Q10 *q, const double *p, double w) {
  q->a[0] += w; q->a[4] += w; q->a[7] += w;
  q->a[3] -= w * p[0]; q->a[6] -= w * p[1]; q->a[8] -= w * p[2];
  q->a[9] += w * (p[0] * p[0] + p[1] * p[1] + p[2] * p[2]);
}
static void fnrm(const double *a, const double *b, const double *c, double *n) {
  double u[3], v[3];
  for (int i = 0; i < 3; i++) u[i] = b[i] - a[i], v[i] = c[i] - a[i];
  n[0] = u[1] * v[2] - u[2] * v[1];
  n[1] = u[2] * v[0] - u[0] * v[2];
  n[2] = u[0] * v[1] - u[1] * v[0];
}
static Edge *H;
static int hn, hc;
static void hpush(Edge e) {
  if (hn == hc) H = realloc(H, sizeof(Edge) * (hc = hc ? hc * 2 : 1 << 16));
  int i = hn++;
  while (i) {
    int p = (i - 1) / 2;
    if (H[p].c <= e.c) break;
    H[i] = H[p];
    i = p;
  }
  H[i] = e;
}
static Edge hpop(void) {
  Edge r = H[0], e = H[--hn];
  int i = 0;
  for (;;) {
    int c = i * 2 + 1;
    if (c >= hn) break;
    if (c + 1 < hn && H[c + 1].c < H[c].c) c++;
    if (H[c].c >= e.c) break;
    H[i] = H[c];
    i = c;
  }
  if (hn) H[i] = e;
  return r;
}
static double *VP;
static Q10 *VQ;
static int *VS;
static char *VB;
static void mkedge(int u, int v) {
  Edge e = {0, u, v, VS[u], VS[v], {0, 0, 0}};
  Q10 q;
  for (int i = 0; i < 10; i++) q.a[i] = VQ[u].a[i] + VQ[v].a[i];
  const double *a = q.a, *A = VP + u * 3, *B = VP + v * 3;
  int sym = VB[u] || VB[v], ok = 0;
  double p[3] = {0, 0, 0};
  if (sym) {
    double det = a[4] * a[7] - a[5] * a[5];
    if (fabs(det) > 1e-14 * (a[4] + a[7]) * (a[4] + a[7])) {
      p[1] = (-a[6] * a[7] + a[8] * a[5]) / det;
      p[2] = (-a[8] * a[4] + a[6] * a[5]) / det;
      ok = 1;
    }
  } else {
    double c0 = a[4] * a[7] - a[5] * a[5], c1 = a[2] * a[5] - a[1] * a[7], c2 = a[1] * a[5] - a[2] * a[4], det = a[0] * c0 + a[1] * c1 + a[2] * c2, tr = a[0] + a[4] + a[7];
    if (fabs(det) > 1e-10 * tr * tr * tr) {
      double x = -a[3], y = -a[6], z = -a[8];
      p[0] = (c0 * x + c1 * y + c2 * z) / det;
      p[1] = (c1 * x + (a[0] * a[7] - a[2] * a[2]) * y + (a[1] * a[2] - a[0] * a[5]) * z) / det;
      p[2] = (c2 * x + (a[1] * a[2] - a[0] * a[5]) * y + (a[0] * a[4] - a[1] * a[1]) * z) / det;
      ok = 1;
    }
  }
  double l = 0, m = 0;
  for (int i = 0; i < 3; i++) {
    double d = A[i] - B[i], c = p[i] - (A[i] + B[i]) * .5;
    l += d * d;
    m += c * c;
  }
  if (!ok || m > l * 1.5) { // 解不穩時在兩端與中點挑誤差最小的
    double best = 1e300;
    for (int k = 0; k < 3; k++) {
      double t = k * .5, c[3] = {A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t, A[2] + (B[2] - A[2]) * t}, r;
      if (sym) c[0] = 0;
      r = qerr(&q, c);
      if (r < best) best = r, memcpy(p, c, sizeof c);
    }
  }
  memcpy(e.p, p, sizeof p);
  e.c = qerr(&q, p);
  if (e.c < 0) e.c = 0;
  hpush(e);
}
int simplify(int nv, double *P, int nf, int *F, const double *w, int target, double reg) {
  VP = P;
  VQ = calloc(nv, sizeof(Q10));
  VS = calloc(nv, sizeof(int));
  VB = calloc(nv, 1);
  List *L = calloc(nv, sizeof(List));
  char *dead = calloc(nf, 1);
  int *mark = calloc(nv, sizeof(int)), stamp = 0, live = nf;
  hn = 0;
  for (int i = 0; i < nv; i++) VB[i] = fabs(P[i * 3]) < 1e-9;
  for (int f = 0; f < nf; f++) {
    double n[3], l;
    int *t = F + f * 3;
    fnrm(P + t[0] * 3, P + t[1] * 3, P + t[2] * 3, n);
    l = sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) + 1e-300;
    double ar = l * .5, d = -(n[0] * P[t[0] * 3] + n[1] * P[t[0] * 3 + 1] + n[2] * P[t[0] * 3 + 2]) / l;
    for (int k = 0; k < 3; k++) {
      int v = t[k];
      qplane(VQ + v, n[0] / l, n[1] / l, n[2] / l, d, ar * w[v]);
      qpoint(VQ + v, P + v * 3, ar * w[v] * reg);
      if (L[v].n == L[v].cap) L[v].f = realloc(L[v].f, sizeof(int) * (L[v].cap = L[v].cap ? L[v].cap * 2 : 8));
      L[v].f[L[v].n++] = f;
    }
  }
  for (int f = 0; f < nf; f++)
    for (int k = 0; k < 3; k++) {
      int u = F[f * 3 + k], v = F[f * 3 + (k + 1) % 3];
      if (u < v) mkedge(u, v);
      else { // 邊界邊只屬於一個面，補上
        int other = 0;
        for (int i = 0; i < L[v].n; i++) {
          int *t = F + L[v].f[i] * 3;
          for (int z = 0; z < 3; z++)
            if (t[z] == v && t[(z + 1) % 3] == u) other = 1;
        }
        if (!other) mkedge(v, u);
      }
    }
  // 被翻面、尖細擋下的邊會用完；不夠少就放寬標準，把剩下的邊重新排一次
  static const double FL[3] = {.25, .10, .0}, SL[3] = {.045, .02, .008};
  int pass = 0;
  while (live > target) {
    if (!hn) {
      if (++pass > 2) break;
      for (int f = 0; f < nf; f++)
        if (!dead[f])
          for (int k = 0; k < 3; k++) mkedge(F[f * 3 + k], F[f * 3 + (k + 1) % 3]);
      if (!hn) break;
    }
    Edge e = hpop();
    int u = e.u, v = e.v;
    if (e.su != VS[u] || e.sv != VS[v]) continue;
    // 共用面與共同鄰點
    int nsh = 0, com = 0, bad = 0;
    stamp++;
    for (int i = 0; i < L[u].n; i++) {
      int f = L[u].f[i], *t = F + f * 3;
      if (dead[f]) continue;
      if (t[0] == v || t[1] == v || t[2] == v) nsh++;
      for (int k = 0; k < 3; k++)
        if (t[k] != u && mark[t[k]] != stamp) mark[t[k]] = stamp;
    }
    int st = stamp++;
    for (int i = 0; i < L[v].n; i++) {
      int f = L[v].f[i], *t = F + f * 3;
      if (dead[f]) continue;
      for (int k = 0; k < 3; k++)
        if (t[k] != v && t[k] != u && mark[t[k]] == st) mark[t[k]] = stamp, com++;
    }
    if (!nsh || com != nsh) continue;
    if (VB[u] && VB[v] && nsh != 1) continue;
    for (int s = 0; s < 2 && !bad; s++) {
      List *l = s ? L + v : L + u;
      int c = s ? v : u, o = s ? u : v;
      for (int i = 0; i < l->n && !bad; i++) {
        int f = l->f[i], *t = F + f * 3;
        if (dead[f] || t[0] == o || t[1] == o || t[2] == o) continue;
        double a[3], b[3];
        const double *q[3];
        fnrm(P + t[0] * 3, P + t[1] * 3, P + t[2] * 3, a);
        for (int k = 0; k < 3; k++) q[k] = t[k] == c ? e.p : P + t[k] * 3;
        fnrm(q[0], q[1], q[2], b);
        double la = sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]), lb = sqrt(b[0] * b[0] + b[1] * b[1] + b[2] * b[2]), dt = a[0] * b[0] + a[1] * b[1] + a[2] * b[2], s2 = 0;
        for (int k = 0; k < 3; k++)
          for (int z = 0; z < 3; z++) {
            double x = q[k][z] - q[(k + 1) % 3][z];
            s2 += x * x;
          }
        if (dt < FL[pass] * la * lb || lb < SL[pass] * s2) bad = 1;
      }
    }
    if (bad) continue;
    // 併入 u
    memcpy(P + u * 3, e.p, sizeof e.p);
    for (int i = 0; i < 10; i++) VQ[u].a[i] += VQ[v].a[i];
    VB[u] |= VB[v];
    List r = {malloc(sizeof(int) * (L[u].n + L[v].n + 1)), 0, L[u].n + L[v].n + 1};
    for (int s = 0; s < 2; s++) {
      List *l = s ? L + v : L + u;
      for (int i = 0; i < l->n; i++) {
        int f = l->f[i], *t = F + f * 3;
        if (dead[f]) continue;
        int hu = t[0] == u || t[1] == u || t[2] == u, hv = t[0] == v || t[1] == v || t[2] == v;
        if (hu && hv) {
          dead[f] = 1;
          live--;
          continue;
        }
        for (int k = 0; k < 3; k++)
          if (t[k] == v) t[k] = u;
        r.f[r.n++] = f;
      }
      free(l->f);
      l->f = 0;
      l->n = l->cap = 0;
    }
    L[u] = r;
    VS[u]++;
    VS[v] = -1;
    stamp++;
    for (int i = 0; i < r.n; i++) {
      int *t = F + r.f[i] * 3;
      for (int k = 0; k < 3; k++)
        if (t[k] != u && mark[t[k]] != stamp) mark[t[k]] = stamp, mkedge(u, t[k]);
    }
  }
  int n = 0;
  for (int f = 0; f < nf; f++)
    if (!dead[f]) {
      if (n != f) memcpy(F + n * 3, F + f * 3, sizeof(int) * 3);
      n++;
    }
  for (int i = 0; i < nv; i++) free(L[i].f);
  free(L); free(dead); free(mark); free(VQ); free(VS); free(VB);
  return n;
}
// 三角形編號圖：把每個三角形畫進貼圖座標（像素中心在三角形內才算）
void raster(const f32 *UV, const int *F, int nf, int W, int Hh, int *out) {
  for (int f = 0; f < nf; f++) {
    const f32 *a = UV + F[f * 3] * 2, *b = UV + F[f * 3 + 1] * 2, *c = UV + F[f * 3 + 2] * 2;
    f32 x0 = fminf(a[0], fminf(b[0], c[0])), x1 = fmaxf(a[0], fmaxf(b[0], c[0])), y0 = fminf(a[1], fminf(b[1], c[1])), y1 = fmaxf(a[1], fmaxf(b[1], c[1])),
        s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    if (fabsf(s) < 1e-9f) continue;
    int i0 = (int)floorf(x0 - 1), i1 = (int)ceilf(x1 + 1), j0 = (int)floorf(y0 - 1), j1 = (int)ceilf(y1 + 1);
    if (i0 < 0) i0 = 0;
    if (j0 < 0) j0 = 0;
    if (i1 > W) i1 = W;
    if (j1 > Hh) j1 = Hh;
    for (int j = j0; j < j1; j++)
      for (int i = i0; i < i1; i++) {
        f32 x = i + .5f, y = j + .5f, u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / s, v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / s, w = 1 - u - v;
        if (u >= -1e-4f && v >= -1e-4f && w >= -1e-4f) out[j * W + i] = f;
      }
  }
}

// ---- 手繪筆觸：每個取樣點在附近的筆觸裡挑最上面那一筆
// 筆觸 G：[0]根部位置 [3]方向 [6]橫向 [9]法線 [12]長 [13]寬 [14]彎 [15]次序 [16]顏色 [19]明度
// out：[0]顏色 [3]沿筆 0..1（沒有筆觸時 -1） [4]離筆心 0..1
void strokes(const f32 *P, const f32 *N, int n, const int *id, int k, const f32 *G, int mode, f32 hair, f32 *out) {
  for (int i = 0; i < n; i++) {
    const f32 *p = P + i * 3, *nn = N + i * 3;
    f32 o1 = -1e9f, o2 = -1e9f, s1 = -1, a1 = 0, s2 = -1, t1 = 0, t2 = 0;
    int j1 = -1, j2 = -1;
    for (int z = 0; z < k; z++) {
      int j = id[i * k + z];
      const f32 *g = G + j * 20;
      f32 q[3] = {p[0] - g[0], p[1] - g[1], p[2] - g[2]}, s = dot3(q, g + 3) / g[12];
      if (s < 0 || s > 1 || dot3(nn, g + 9) < .25f) continue;
      f32 t = (dot3(q, g + 6) - g[14] * s * s * g[12]) / (g[13] * .5f), pr;
      if (mode == 0) pr = s < .22f ? .55f + .45f * s / .22f : powf(fmaxf(0, 1.f - (s - .22f) / .78f), .72f); // 毛束：尖端收細
      else pr = s < .55f ? .80f + .20f * s / .55f : sqrtf(fmaxf(0, 1 - (s - .55f) * (s - .55f) / (.45f * .45f))); // 羽片：圓端
      f32 a = fabsf(t) / (pr + 1e-4f);
      if (a > 1) continue;
      if (g[15] > o1) o2 = o1, j2 = j1, s2 = s1, t2 = t1, o1 = g[15], j1 = j, s1 = s, a1 = a, t1 = t;
      else if (g[15] > o2) o2 = g[15], j2 = j, s2 = s, t2 = t;
    }
    f32 *o = out + i * 5;
    o[0] = o[1] = o[2] = 0;
    o[3] = -1;
    o[4] = 0;
    if (j1 < 0) continue;
    const f32 *g = G + j1 * 20;
    f32 e = (a1 - .80f) / .20f;
    e = e < 0 ? 0 : e;
    f32 al = 1 - e * e * (3 - 2 * e);
    // 筆觸裡的毛絲：沿筆的方向拉長的明暗
#define SH(s, t, g) (g[19] * (mode ? 1.f : (.90f + .16f * (s) - .10f * fmaxf(0, 1 - (s) / .25f)) * (1.f + hair * (sinf((t) * 5.3f + g[15] * 9.1f) + .7f * sinf((t) * 11.7f + g[15] * 5.7f) + .5f * sinf((t) * 21.f + g[15] * 3.3f)) * (.55f + .45f * (s)))))
    f32 v1 = SH(s1, t1, g);
    for (int z = 0; z < 3; z++) o[z] = g[16 + z] * v1;
    if (j2 >= 0) {
      const f32 *h = G + j2 * 20;
      f32 v2 = SH(s2, t2, h) * (mode ? .80f : .93f);
      for (int z = 0; z < 3; z++) o[z] = o[z] * al + h[16 + z] * v2 * (1 - al);
    }
    o[3] = s1;
    o[4] = a1;
  }
}

// ---- 預覽：和遊戲同一套兩段式明暗，方便在建模時直接看結果。C：[0]位置 [3]右 [6]上 [9]前 [12]焦距（像素） [13]cx [14]cy
void render(const f32 *V, const f32 *Nn, const f32 *UV, const f32 *Cc, const int *F, int nf, const unsigned char *tex, int tw, int th, const f32 *C, const f32 *sun, f32 *zb, f32 *img, int W, int Hh) {
  static f32 lin[256];
  static int init = 0;
  if (!init) {
    for (int i = 0; i < 256; i++) {
      f32 c = i / 255.f;
      lin[i] = c <= .04045f ? c / 12.92f : powf((c + .055f) / 1.055f, 2.4f);
    }
    init = 1;
  }
  for (int f = 0; f < nf; f++) {
    f32 s[3][3];
    int bad = 0;
    for (int k = 0; k < 3; k++) {
      const f32 *v = V + F[f * 3 + k] * 3;
      f32 q[3] = {v[0] - C[0], v[1] - C[1], v[2] - C[2]}, z = dot3(q, C + 9);
      if (z < 1e-3f) bad = 1;
      s[k][0] = C[13] + dot3(q, C + 3) * C[12] / z;
      s[k][1] = C[14] - dot3(q, C + 6) * C[12] / z;
      s[k][2] = 1.f / z;
    }
    if (bad) continue;
    f32 x0 = fminf(s[0][0], fminf(s[1][0], s[2][0])), x1 = fmaxf(s[0][0], fmaxf(s[1][0], s[2][0])), y0 = fminf(s[0][1], fminf(s[1][1], s[2][1])), y1 = fmaxf(s[0][1], fmaxf(s[1][1], s[2][1])),
        ar = (s[1][0] - s[0][0]) * (s[2][1] - s[0][1]) - (s[1][1] - s[0][1]) * (s[2][0] - s[0][0]);
    if (fabsf(ar) < 1e-9f) continue;
    int i0 = (int)fmaxf(0, floorf(x0)), i1 = (int)fminf(W, ceilf(x1)), j0 = (int)fmaxf(0, floorf(y0)), j1 = (int)fminf(Hh, ceilf(y1));
    for (int j = j0; j < j1; j++)
      for (int i = i0; i < i1; i++) {
        f32 x = i + .5f, y = j + .5f, a = ((s[1][0] - x) * (s[2][1] - y) - (s[1][1] - y) * (s[2][0] - x)) / ar, b = ((s[2][0] - x) * (s[0][1] - y) - (s[2][1] - y) * (s[0][0] - x)) / ar, c = 1 - a - b;
        if (a < 0 || b < 0 || c < 0) continue;
        f32 iz = a * s[0][2] + b * s[1][2] + c * s[2][2];
        if (iz <= zb[j * W + i]) continue;
        zb[j * W + i] = iz;
        f32 wa = a * s[0][2] / iz, wb = b * s[1][2] / iz, wc = c * s[2][2] / iz, n[3], p[3], u = 0, v = 0, vc[4];
        const int *t = F + f * 3;
        for (int k = 0; k < 3; k++) n[k] = wa * Nn[t[0] * 3 + k] + wb * Nn[t[1] * 3 + k] + wc * Nn[t[2] * 3 + k], p[k] = C[k] - (wa * V[t[0] * 3 + k] + wb * V[t[1] * 3 + k] + wc * V[t[2] * 3 + k]);
        for (int k = 0; k < 4; k++) vc[k] = wa * Cc[t[0] * 4 + k] + wb * Cc[t[1] * 4 + k] + wc * Cc[t[2] * 4 + k];
        u = wa * UV[t[0] * 2] + wb * UV[t[1] * 2] + wc * UV[t[2] * 2];
        v = wa * UV[t[0] * 2 + 1] + wb * UV[t[1] * 2 + 1] + wc * UV[t[2] * 2 + 1];
        f32 l = sqrtf(dot3(n, n)) + 1e-9f, lp = sqrtf(dot3(p, p)) + 1e-9f;
        for (int k = 0; k < 3; k++) n[k] /= l, p[k] /= lp;
        // 雙面材質：背面的法線反過來
        f32 fn[3];
        {
          const f32 *A = V + t[0] * 3, *B = V + t[1] * 3, *D = V + t[2] * 3;
          f32 e1[3] = {B[0] - A[0], B[1] - A[1], B[2] - A[2]}, e2[3] = {D[0] - A[0], D[1] - A[1], D[2] - A[2]};
          fn[0] = e1[1] * e2[2] - e1[2] * e2[1];
          fn[1] = e1[2] * e2[0] - e1[0] * e2[2];
          fn[2] = e1[0] * e2[1] - e1[1] * e2[0];
        }
        if (dot3(fn, p) < 0) n[0] = -n[0], n[1] = -n[1], n[2] = -n[2];
        f32 tx = u * tw - .5f, ty = v * th - .5f, col[3];
        int a0 = (int)floorf(tx), b0 = (int)floorf(ty);
        f32 fx = tx - a0, fy = ty - b0;
        int a1 = a0 + 1 < tw ? a0 + 1 : tw - 1, b1 = b0 + 1 < th ? b0 + 1 : th - 1;
        a0 = a0 < 0 ? 0 : a0 >= tw ? tw - 1 : a0;
        b0 = b0 < 0 ? 0 : b0 >= th ? th - 1 : b0;
        a1 = a1 < 0 ? 0 : a1;
        b1 = b1 < 0 ? 0 : b1;
        for (int k = 0; k < 3; k++)
          col[k] = ((1 - fx) * (1 - fy) * lin[tex[(b0 * tw + a0) * 3 + k]] + fx * (1 - fy) * lin[tex[(b0 * tw + a1) * 3 + k]] + (1 - fx) * fy * lin[tex[(b1 * tw + a0) * 3 + k]] + fx * fy * lin[tex[(b1 * tw + a1) * 3 + k]]) * vc[k];
        f32 d = dot3(n, sun), K = (d + .05f) / .22f, hh = n[2] * .5f + .5f, r = 1 - fmaxf(0, dot3(n, p)), q = (d - .45f) / .5f, out[3];
        K = K < 0 ? 0 : K > 1 ? 1 : K;
        K = K * K * (3 - 2 * K);
        q = q < 0 ? 0 : q > 1 ? 1 : q;
        q = q * q * (3 - 2 * q);
        f32 bb = K * (1 - K) * 4, sh[3] = {.36f, .33f, .38f}, bl[3] = {.035f, .005f, -.0035f}, sc[3] = {1.f, .815f, .539f}, sk[3] = {.539f, .686f, .838f}, gd[3] = {.275f, .279f, .138f};
        r = powf(r, 2.6f) * .5f;
        // 濕亮的眼與鼻
        f32 hv[3] = {sun[0] + p[0], sun[1] + p[1], sun[2] + p[2]}, hl = sqrtf(dot3(hv, hv)), sp = powf(fmaxf(0, dot3(n, hv) / hl), 90.f) * (1 - vc[3]) * .5f;
        for (int k = 0; k < 3; k++) {
          f32 g = sh[k] + (.92f + .10f * q - sh[k]) * K + bl[k] * bb;
          out[k] = col[k] * (.748f * g * sc[k] + .4934f * (gd[k] + (sk[k] - gd[k]) * hh)) + col[k] * r + sp * .5f;
          out[k] = out[k] <= .0031308f ? out[k] * 12.92f : 1.055f * powf(out[k], 1 / 2.4f) - .055f;
        }
        f32 L = out[0] * .3f + out[1] * .59f + out[2] * .11f, w = (L - .15f) / .55f, ca[3] = {.97f, 1, 1.05f}, cb[3] = {1.035f, 1.01f, .95f};
        w = w < 0 ? 0 : w > 1 ? 1 : w;
        w = w * w * (3 - 2 * w);
        for (int k = 0; k < 3; k++) {
          f32 o = L + (out[k] - L) * .88f;
          o = o * ca[k] * (1 - w) + o * cb[k] * w;
          img[(j * W + i) * 3 + k] = o < 0 ? 0 : o > 1 ? 1 : o;
        }
      }
  }
}
