# 布料模擬：把平面裁剪的衣片掛到身體上（XPBD 小步長）。
# 清代與原住民的衣服都是平裁，衣褶來自「布比身體寬」和手臂放下時多出來的布，用模擬最自然
import numpy as np, math
from numba import njit

class Grid:
    """身體的符號距離場取樣成三維格點，碰撞時三線性內插"""
    def __init__(s, sdf, lo=(-.52, -.36, -.02), hi=(.52, .40, 1.66), d=.008):
        s.o = np.array(lo, float); s.d = d; n = np.ceil((np.array(hi) - s.o) / d).astype(int) + 1; ax = [s.o[i] + np.arange(n[i]) * d for i in range(3)]
        s.g = np.empty(n, np.float32)
        for i, x in enumerate(ax[0]): s.g[i] = sdf(np.stack(np.broadcast_arrays(x, ax[1][:, None], ax[2][None, :]), -1))
        s.ax = ax
    def pts(s): return np.stack(np.meshgrid(*s.ax, indexing='ij'), -1)

@njit(cache=True, fastmath=True)
def _samp(g, o, d, x, y, z):
    n0, n1, n2 = g.shape
    u = (x - o[0]) / d; v = (y - o[1]) / d; w = (z - o[2]) / d
    u = min(max(u, 0.), n0 - 1.001); v = min(max(v, 0.), n1 - 1.001); w = min(max(w, 0.), n2 - 1.001)
    i = int(u); j = int(v); k = int(w); a = u - i; b = v - j; c = w - k
    c000 = g[i, j, k]; c100 = g[i + 1, j, k]; c010 = g[i, j + 1, k]; c110 = g[i + 1, j + 1, k]; c001 = g[i, j, k + 1]; c101 = g[i + 1, j, k + 1]; c011 = g[i, j + 1, k + 1]; c111 = g[i + 1, j + 1, k + 1]
    x00 = c000 + (c100 - c000) * a; x10 = c010 + (c110 - c010) * a; x01 = c001 + (c101 - c001) * a; x11 = c011 + (c111 - c011) * a
    y0 = x00 + (x10 - x00) * b; y1 = x01 + (x11 - x01) * b; f = y0 + (y1 - y0) * c
    gx = ((c100 - c000) * (1 - b) + (c110 - c010) * b) * (1 - c) + ((c101 - c001) * (1 - b) + (c111 - c011) * b) * c
    gy = (x10 - x00) * (1 - c) + (x11 - x01) * c; gz = y1 - y0
    l = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
    return f, gx / l, gy / l, gz / l

@njit(cache=True, fastmath=True)
def _frame(x, v, im, ci, cj, cl, cs, cc, nsub, h, damp, g, o, d, cap, th, mu, pi, pt, pk, belt, side, ext, grp):
    n = len(x); m = len(ci); ih2 = 1. / (h * h); p = np.empty_like(x)
    for s in range(nsub):
        for i in range(n):
            p[i, 0] = x[i, 0]; p[i, 1] = x[i, 1]; p[i, 2] = x[i, 2]
            if im[i] > 0:
                v[i, 2] -= 9.8 * h
                for k in range(3): v[i, k] = (v[i, k] + ext[i, k] * h) * damp; x[i, k] += v[i, k] * h
        for q in range(m):
            e = q if s % 2 == 0 else m - 1 - q
            i = ci[e]; j = cj[e]; w = im[i] + im[j]
            if w <= 0: continue
            dx = x[i, 0] - x[j, 0]; dy = x[i, 1] - x[j, 1]; dz = x[i, 2] - x[j, 2]; l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12; c = l - cl[e]
            al = cs[e] if c > 0 else cc[e]
            if al < 0: continue
            f = -c / (w + al * ih2) / l
            a = f * im[i]; b = f * im[j]
            x[i, 0] += dx * a; x[i, 1] += dy * a; x[i, 2] += dz * a; x[j, 0] -= dx * b; x[j, 1] -= dy * b; x[j, 2] -= dz * b
        for q in range(len(pi)):
            i = pi[q]; k_ = pk[q]
            for k in range(3): x[i, k] += (pt[q, k] - x[i, k]) * k_
        for i in range(n):
            if im[i] <= 0: continue
            f, nx, ny, nz = _samp(g, o, d, x[i, 0], x[i, 1], x[i, 2])
            for c in range(len(cap)):   # 手臂：會動，用解析的錐形膠囊
                ax = cap[c, 0]; ay = cap[c, 1]; az = cap[c, 2]; bx = cap[c, 3] - ax; by = cap[c, 4] - ay; bz = cap[c, 5] - az
                qx = x[i, 0] - ax; qy = x[i, 1] - ay; qz = x[i, 2] - az; t = (qx * bx + qy * by + qz * bz) / (bx * bx + by * by + bz * bz); t = min(max(t, 0.), 1.)
                ex = qx - bx * t; ey = qy - by * t; ez = qz - bz * t; l = math.sqrt(ex * ex + ey * ey + ez * ez) + 1e-9; q = l - (cap[c, 6] + (cap[c, 7] - cap[c, 6]) * t)
                if q < f: f = q; nx = ex / l; ny = ey / l; nz = ez / l
            if f < th:
                a = th - f; x[i, 0] += nx * a; x[i, 1] += ny * a; x[i, 2] += nz * a
                tx = x[i, 0] - p[i, 0]; ty = x[i, 1] - p[i, 1]; tz = x[i, 2] - p[i, 2]; u = tx * nx + ty * ny + tz * nz; tx -= u * nx; ty -= u * ny; tz -= u * nz; l = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12
                r = min(1., mu * a / l); x[i, 0] -= tx * r; x[i, 1] -= ty * r; x[i, 2] -= tz * r
            for b in range(len(belt)):  # 腰帶、綁繩：把布往裡壓的環。欄位：中心xyz、軸xyz、半寬、橫半徑、前半徑、後半徑、緊度、作用的組別
                B = belt[b]
                if B[10] <= 0 or not (grp[i] & int(B[11])): continue
                qx = x[i, 0] - B[0]; qy = x[i, 1] - B[1]; qz = x[i, 2] - B[2]; t = qx * B[3] + qy * B[4] + qz * B[5]
                if abs(t) > B[6] or qx * qx + qy * qy + qz * qz > .09: continue
                ex = qx - t * B[3]; ey = qy - t * B[4]; ez = qz - t * B[5]; ry = B[8] if ey < 0 else B[9]; r = math.sqrt((ex / B[7]) ** 2 + (ey / ry) ** 2 + (ez / ry) ** 2)
                if r > 1.: k_ = (1. / r - 1.) * B[10]; x[i, 0] += ex * k_; x[i, 1] += ey * k_; x[i, 2] += ez * k_
            if side[i] != 0 and x[i, 0] * side[i] < .003: x[i, 0] = side[i] * .003    # 左右褲管不越過中線
            for k in range(3): v[i, k] = (x[i, k] - p[i, k]) / h

@njit(cache=True, fastmath=True)
def _normals(x, T):
    N = np.zeros_like(x)
    for t in range(len(T)):
        a, b, c = T[t]; ux = x[b, 0] - x[a, 0]; uy = x[b, 1] - x[a, 1]; uz = x[b, 2] - x[a, 2]; vx = x[c, 0] - x[a, 0]; vy = x[c, 1] - x[a, 1]; vz = x[c, 2] - x[a, 2]
        nx = uy * vz - uz * vy; ny = uz * vx - ux * vz; nz = ux * vy - uy * vx
        for i in (a, b, c): N[i, 0] += nx; N[i, 1] += ny; N[i, 2] += nz
    for i in range(len(N)):
        l = math.sqrt(N[i, 0] ** 2 + N[i, 1] ** 2 + N[i, 2] ** 2) + 1e-20
        N[i, 0] /= l; N[i, 1] /= l; N[i, 2] /= l
    return N

@njit(cache=True, fastmath=True)
def _selfpush(x, im, rest, comp, lay, r, cell, H, order, start):
    """自身碰撞：太近而且原本不相鄰的點互相推開"""
    n = len(x); hs = len(start) - 1
    for i in range(hs + 1): start[i] = 0
    for i in range(n):
        k = ((int(math.floor(x[i, 0] / cell)) * 73856093) ^ (int(math.floor(x[i, 1] / cell)) * 19349663) ^ (int(math.floor(x[i, 2] / cell)) * 83492791)) % hs; H[i] = k; start[k + 1] += 1
    for i in range(hs): start[i + 1] += start[i]
    fill = start[:-1].copy()
    for i in range(n): order[fill[H[i]]] = i; fill[H[i]] += 1
    for i in range(n):
        a = int(math.floor(x[i, 0] / cell)); b = int(math.floor(x[i, 1] / cell)); c = int(math.floor(x[i, 2] / cell))
        for da in range(-1, 2):
            for db in range(-1, 2):
                for dc in range(-1, 2):
                    k = (((a + da) * 73856093) ^ ((b + db) * 19349663) ^ ((c + dc) * 83492791)) % hs
                    for q in range(start[k], start[k + 1]):
                        j = order[q]
                        if j <= i: continue
                        dx = x[i, 0] - x[j, 0]; dy = x[i, 1] - x[j, 1]; dz = x[i, 2] - x[j, 2]; l2 = dx * dx + dy * dy + dz * dz
                        if l2 >= r * r or l2 < 1e-14: continue
                        if lay[i] != lay[j]: continue
                        if comp[i] == comp[j]:
                            u = rest[i, 0] - rest[j, 0]; w = rest[i, 1] - rest[j, 1]
                            if u * u + w * w < 9 * r * r: continue
                        w = im[i] + im[j]
                        if w <= 0: continue
                        l = math.sqrt(l2); f = (r - l) / l / w * .5
                        x[i, 0] += dx * f * im[i]; x[i, 1] += dy * f * im[i]; x[i, 2] += dz * f * im[i]; x[j, 0] -= dx * f * im[j]; x[j, 1] -= dy * f * im[j]; x[j, 2] -= dz * f * im[j]

@njit(cache=True, fastmath=True)
def _layer(x, im, N, lay, R, thk, cell, H, order, start):
    """分層：外層的點如果落到內層表面以下，沿內層法線推回外面"""
    n = len(x); hs = len(start) - 1
    for i in range(hs + 1): start[i] = 0
    for i in range(n):
        k = ((int(math.floor(x[i, 0] / cell)) * 73856093) ^ (int(math.floor(x[i, 1] / cell)) * 19349663) ^ (int(math.floor(x[i, 2] / cell)) * 83492791)) % hs; H[i] = k; start[k + 1] += 1
    for i in range(hs): start[i + 1] += start[i]
    fill = start[:-1].copy()
    for i in range(n): order[fill[H[i]]] = i; fill[H[i]] += 1
    for i in range(n):
        if lay[i] == 0: continue
        a = int(math.floor(x[i, 0] / cell)); b = int(math.floor(x[i, 1] / cell)); c = int(math.floor(x[i, 2] / cell)); bd = R * R; bj = -1
        for da in range(-1, 2):
            for db in range(-1, 2):
                for dc in range(-1, 2):
                    k = (((a + da) * 73856093) ^ ((b + db) * 19349663) ^ ((c + dc) * 83492791)) % hs
                    for q in range(start[k], start[k + 1]):
                        j = order[q]
                        if lay[j] >= lay[i]: continue
                        dx = x[i, 0] - x[j, 0]; dy = x[i, 1] - x[j, 1]; dz = x[i, 2] - x[j, 2]; l2 = dx * dx + dy * dy + dz * dz
                        if l2 < bd: bd = l2; bj = j
        if bj < 0: continue
        d = (x[i, 0] - x[bj, 0]) * N[bj, 0] + (x[i, 1] - x[bj, 1]) * N[bj, 1] + (x[i, 2] - x[bj, 2]) * N[bj, 2]
        if d < thk:
            f = (thk - d) * .5; g = f * .7 * (im[i] > 0); h = f * .3 * (im[bj] > 0)
            for k in range(3): x[i, k] += N[bj, k] * g; x[bj, k] -= N[bj, k] * h

class Cloth:
    """衣片集合。panel() 加一片規則網格；weld() 把兩排點縫在一起；build() 之後 run()"""
    def __init__(s): s.P = []; s.X = []; s.n = 0; s.w = []; s.br = []; s.names = {}; s.L = {}; s.M = {}; s.pins = []
    def panel(s, name, pat, pos, side=0, flip=False, layer=0, mat=None):
        """pat、pos：形狀 (a,b,2) 的平面版型座標（公尺）與 (a,b,3) 的起始位置"""
        a, b = pat.shape[:2]; I = np.arange(a * b).reshape(a, b) + s.n; s.n += a * b; s.names[name] = I; s.P.append((name, I, pat, side, flip)); s.L[name] = layer; s.M[name] = {**dict(stretch=0., comp=6e-7, shear=2e-6, bend=2e-5, bend2=3e-5), **(mat or {})}; s.X.append(pos.reshape(-1, 3)); return I
    def weld(s, A_, B_): s.w += list(zip(np.ravel(A_).tolist(), np.ravel(B_).tolist()))
    def seam(s, a, b, ok=None, ks=(1, 2, 4), axis=0, end=0, weld=True):
        """把 a、b 兩片的邊縫起來，並在縫線兩側加上抗彎，縫線才不會折成刀口。axis/end 指定哪一邊"""
        Pa = {n: p for n, _, p, _, _ in s.P}; A_, B_ = s.names[a], s.names[b]; p = Pa[a]; q = Pa[b]; t = lambda M, k: np.take(M, k if end == 0 else M.shape[axis] - 1 - k, axis=axis); ok = np.ones(len(t(A_, 0)), bool) if ok is None else ok
        if weld: s.weld(t(A_, 0)[ok], t(B_, 0)[ok])
        for k in ks: s.br.append((t(A_, k)[ok], t(B_, k)[ok], (np.linalg.norm(t(p, k) - t(p, 0), axis=-1) + np.linalg.norm(t(q, k) - t(q, 0), axis=-1))[ok], s.M[a]['bend']))
    def build(s):
        par = np.arange(s.n)
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for a, b in s.w:
            a, b = find(a), find(b)
            if a != b: par[max(a, b)] = min(a, b)
        root = np.array([find(i) for i in range(s.n)]); u, inv = np.unique(root, return_inverse=True); s.map = inv; X = np.concatenate(s.X); s.x = np.zeros((len(u), 3)); cnt = np.zeros(len(u)); np.add.at(s.x, inv, X); np.add.at(cnt, inv, 1); s.x /= cnt[:, None]
        s.names = {k: inv[v] for k, v in s.names.items()}; C = []; s.rest = np.zeros((len(u), 2)); s.comp = np.zeros(len(u), np.int64); s.lay = np.zeros(len(u), np.int64); s.side = np.zeros(len(u))
        T = []
        for k, (name, I, pat, side, flip) in enumerate(s.P):
            J = inv[I]; s.rest[J] = pat; s.comp[J] = k; s.side[J] = side; s.lay[J] = s.L[name]; m = s.M[name]; stretch, comp, shear, bend, bend2 = [m[q] for q in ('stretch', 'comp', 'shear', 'bend', 'bend2')]
            def add(sl0, sl1, a, b): C.append((J[sl0].ravel(), J[sl1].ravel(), np.linalg.norm(pat[sl0] - pat[sl1], axis=-1).ravel(), a, b))
            S = np.s_
            add(S[:-1, :], S[1:, :], stretch, comp); add(S[:, :-1], S[:, 1:], stretch, comp); add(S[:-1, :-1], S[1:, 1:], shear, shear); add(S[1:, :-1], S[:-1, 1:], shear, shear)
            for q, b_ in ((2, bend), (4, bend2)):
                if b_ is None: continue
                if J.shape[0] > q: add(S[:-q, :], S[q:, :], -1., b_)
                if J.shape[1] > q: add(S[:, :-q], S[:, q:], -1., b_)
            q = np.stack([J[:-1, :-1], J[1:, :-1], J[1:, 1:], J[:-1, 1:]], -1).reshape(-1, 4); T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]] if flip else [q[:, [0, 2, 1]], q[:, [0, 3, 2]]]
        for a, b, l, bn in s.br: C.append((inv[a], inv[b], l, -1., bn))
        ci = np.concatenate([c[0] for c in C]); cj = np.concatenate([c[1] for c in C]); cl = np.concatenate([c[2] for c in C]); cs = np.concatenate([np.full(len(c[0]), float(c[3])) for c in C]); cc = np.concatenate([np.full(len(c[0]), float(c[4])) for c in C])
        ok = (ci != cj) & (cl > 1e-5); s.c = [a[ok] for a in (ci, cj, cl, cs, cc)]; s.T = np.concatenate(T); s.v = np.zeros_like(s.x); s.im = np.ones(len(s.x)); s.pi = np.zeros(0, np.int64); s.pt = np.zeros((0, 3)); s.pk = np.zeros(0); s.grp = np.ones(len(s.x), np.int64)
        for f in s.pins: f(s)
        return s
    def pin(s, idx, tgt, k=.2): idx = np.ravel(idx); s.pi = np.r_[s.pi, idx].astype(np.int64); s.pt = np.vstack([s.pt, np.asarray(tgt, float).reshape(-1, 3)]); s.pk = np.r_[s.pk, np.full(len(idx), float(k))]
    def run(s, grid, frames, caps, belts=lambda t: np.zeros((0, 12)), nsub=16, dt=1 / 60, damp=.995, th=.005, mu=.35, selfr=0., press=0., cb=None):
        n = len(s.x); hs = max(1024, n * 2); H = np.zeros(n, np.int64); order = np.zeros(n, np.int64); start = np.zeros(hs + 1, np.int64)
        for f in range(frames):
            t = (f + 1) / frames; h = dt / nsub; ns = max(1, nsub // 4) if selfr or s.lay.max() > 0 else nsub; pr = press(t) if callable(press) else press
            ext = _normals(s.x, s.T) * pr if pr else np.zeros_like(s.x)    # 充氣：放下手臂時撐住，衣服才不會翻面
            for q in range(nsub // ns):
                _frame(s.x, s.v, s.im, *s.c, ns, h, damp, grid.g, grid.o, grid.d, caps(t), th, mu, s.pi, s.pt, s.pk, belts(t), s.side, ext, s.grp)
                if selfr: _selfpush(s.x, s.im, s.rest, s.comp, s.lay, selfr, selfr * 1.05, H, order, start)
                if s.lay.max() > 0: _layer(s.x, s.im, _normals(s.x, s.T), s.lay, .016, .0065, .016, H, order, start)
            if cb: cb(f)
        return s
    def grid_of(s, name): return s.x[s.names[name]]
