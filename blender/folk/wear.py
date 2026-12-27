# 衣服：平裁版型 → 掛上身（模擬）→ 高解析度網格。版型座標 x 向左右、y 由肩線往下（公尺）
import numpy as np, math
from scipy.ndimage import gaussian_filter
from form import *
from drape import Cloth, Grid
from body import *
from mesh import gridT, vnormals
def tmap(a, b, n): return np.linspace(a, b, n + 1)
NO = np.zeros((0, 12))
def belt_ring(T_, z, half=.022, k=0., o=.010, grp=1, sx=1., sy=1.): return (0, 0, z, 0, 0, 1, half, float(T_.rx(z)) * sx + o, float(T_.rf(z)) * sy + o, float(T_.rb(z)) * sy + o, k, grp)
class Coat:
    """平裁上衣／長衫／背心。W 半胸寬、Wh 半襬寬、L 衣長、X 通袖半長（None 是無袖）、Wc 袖襱底下的半胸寬（背心用）、A0 袖襱深、Ds 袖深、D 袖口深、rn 領圈半徑、slit 開衩起點"""
    def __init__(s, tag='c', W=.225, Wh=.27, L=.64, X=.56, A0=.215, Ds=.16, D=.15, rn=.060, Df=.058, Db=.012, slit=None, h=.0080, depth=.125, zs=1.268, layer=0, mat=None, vn=0., Wc=None):
        s.__dict__.update({k: v for k, v in locals().items() if k != 's'}); s.sl = X is not None
        n1 = max(6, int(round((W - rn) / h))); n2 = max(8, 2 * int(round(rn / h))); xb = np.r_[tmap(-W, -rn, n1)[:-1], tmap(-rn, rn, n2)[:-1], tmap(rn, W, n1)]; s.nb = len(xb); s.nA = max(8, int(round(A0 / h))); s.nL = max(4, int(round((L - A0) / h)))
        xs = tmap(W, X, max(4, int(round((X - W) / h))))[1:] if s.sl else np.zeros(0); s.ns = len(xs); s.xs = np.r_[-xs[::-1], xb, xs]; s.xb = xb; ax = np.abs(s.xs); t = np.clip((ax - W) / max(1e-6, (X or W + 1) - W), 0, 1); s.dep = np.where(ax > W + 1e-9, Ds + (D - Ds) * t + (A0 - Ds) * np.exp(-(ax - W) / .040), A0)
    def ytop(s, x, back):
        q = np.clip(1 - (x / s.rn) ** 2, 0, 1); y = (s.Db if back else s.Df) * np.sqrt(q)
        return y + (0 if back or not s.vn else s.vn * np.clip(1 - np.abs(x) / s.rn, 0, 1))
    def halfw(s, y): t = np.clip((y - s.A0) / (s.L - s.A0), 0, 1); Wb = s.Wc or s.W * .955; return Wb + (s.Wh - Wb) * t + (s.W - Wb) * np.exp(-(y - s.A0) / (.018 if s.Wc else .04))
    def yoke(s, back): x = s.xs[:, None]; yt = s.ytop(x, back) * (np.abs(x) < s.rn); t = np.linspace(0, 1, s.nA + 1)[None]; return np.stack([x + 0 * t, yt + (s.dep[:, None] - yt) * t], -1)
    def lower(s): t = np.linspace(0, 1, s.nL + 1)[None]; y = s.A0 + (s.L - s.A0) * t; return np.stack([s.xb[:, None] / s.W * s.halfw(y), y + 0 * s.xb[:, None]], -1)
    def points(s): return np.concatenate([s.G[k].reshape(-1, 3) for k in ('F', 'B')] + ([q for k in ('SF', 'SB') for q in (s.G[k].reshape(-1, 3), s.G[k].reshape(-1, 3) * A([-1, 1, 1]))] if s.sl else []))
    def at(s, X, Y, back, o=0.):
        """版型座標（可以是另一件衣服的）→ 這件衣服表面外 o 的位置，用來把外層套上去"""
        from scipy.ndimage import map_coordinates as mc
        k = 'B' if back else 'F'; ax = np.abs(X); out = np.zeros((*X.shape, 3)); sg = np.where(X < 0, -1., 1.)
        def samp(P, i, j, flip):
            N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N = nz(N) * (-1 if flip else 1); f = lambda M: np.stack([mc(M[..., q], [i, j], order=1, mode='nearest') for q in range(3)], -1); return f(P) + nz(f(N)) * o
        i, j = s.inv(X, Y, back); out = samp(s.G[k], i, j, not back)
        if s.sl: m = ax > s.W; ii, jj = s.invs(ax, Y); Q = samp(s.G['S' + k], ii, jj, not back) * np.stack([sg, 1 + 0 * sg, 1 + 0 * sg], -1); out = np.where(m[..., None], Q, out)
        return out
    def register(s, c, base=None):
        g = s.tag; dq = lambda y: np.sqrt(np.clip(1 - (1 - np.clip(y / .10, 0, 1)) ** 2, 0, 1)); W = s.W; b0 = s.ns; b1 = s.ns + s.nb
        def pos(p, sg): x, y = p[..., 0], p[..., 1]; a = np.clip((np.abs(x) - W * .55) / (W * .6), 0, 1); d = (s.depth + .010 * s.layer) * (1 - a) + (.070 + .010 * s.layer) * a; return np.stack([x, sg * d * dq(y) + .004, s.zs + .008 * s.layer - y], -1)
        for sg, k in ((-1, 'F'), (1, 'B')):
            py, pl = s.yoke(k == 'B'), s.lower(); pos_ = pos if base is None else (lambda p, sg: base.at(p[..., 0] * np.where((p[..., 1] > base.A0) & (np.abs(p[..., 0]) <= s.Wh), np.minimum(1, base.halfw(p[..., 1]) / s.halfw(p[..., 1])), 1), p[..., 1], sg > 0, .012)); Y = c.panel(g + 'Y' + k, py, pos_(py, sg), flip=k == 'B', layer=s.layer, mat=s.mat); Lw = c.panel(g + 'L' + k, pl, pos_(pl, sg), flip=k == 'B', layer=s.layer, mat=s.mat); c.weld(Y[b0:b1, -1], Lw[:, 0])
        i = np.arange(len(s.xs)); c.seam(g + 'YF', g + 'YB', np.abs(s.xs) >= s.rn - 1e-9, axis=1)
        if s.sl: c.seam(g + 'YF', g + 'YB', (i <= b0) | (i >= b1 - 1), axis=1, end=1)
        ys = s.lower()[0, :, 1]; ok = ys <= (s.slit if s.slit else 9); c.seam(g + 'LF', g + 'LB', ok); c.seam(g + 'LF', g + 'LB', ok, end=1); nk = np.abs(s.xs) <= s.rn + 1e-9; a = np.arcsin(np.clip(s.xs[nk] / s.rn, -1, 1))
        def pins(c):
            far = np.abs(s.xs) > W * .9; c.grp[c.names[g + 'YF'][far]] = 0; c.grp[c.names[g + 'YB'][far]] = 0; o = .004 * s.layer
            for k, th in (('YF', a), ('YB', np.pi - a)): z = 1.236 - .024 * np.cos(th) * (np.cos(th) > 0) - .010 * np.cos(th) * (np.cos(th) < 0) + .008 * np.abs(np.sin(th)) - s.vn * np.clip(np.cos(th), 0, 1) ** 2 * .9; c.pin(c.names[g + k][nk, 0], np.stack([np.sin(th) * (s.rn + .001 + o), .008 - np.cos(th) * (s.rn - .002 + o + s.vn * .35 * np.clip(np.cos(th), 0, 1) ** 2), z], -1), .12)
        c.pins.append(pins)
    def take(s, c):
        """模擬完把每片的位置取回來，左右袖改成對稱（共用同一塊貼圖）"""
        g = s.tag; s.G = {}
        for k in 'FB':
            Y, Lw = c.grid_of(g + 'Y' + k), c.grid_of(g + 'L' + k)
            if s.sl: M = Y[::-1] * A([-1, 1, 1]); wl = ss(s.W * .80, s.W + .02, -s.xs)[:, None, None]; Y = Y * (1 - wl) + M * wl
            b0, b1 = s.ns, s.ns + s.nb; s.G[k] = np.concatenate([Y[b0:b1], Lw[:, 1:]], 1); s.G['S' + k] = Y[b1 - 1:] if s.sl else None
        for k, P in s.G.items():
            if P is not None: s.G[k] = np.stack([gaussian_filter(P[..., q], .7, mode='nearest') for q in range(3)], -1)
        # 平滑後把接縫重新對齊
        F, B = s.G['F'], s.G['B']; n = s.nA + 1; ys = np.r_[np.zeros(n), s.lower()[0, 1:, 1]]; ok = (np.arange(F.shape[1]) >= s.nA) & (ys <= (s.slit or 9))
        for e in (0, -1): m = (F[e] + B[e]) / 2; F[e][ok] = m[ok]; B[e][ok] = m[ok]
        t = np.abs(s.xb) >= s.rn - 1e-9; m = (F[:, 0] + B[:, 0]) / 2; F[t, 0] = m[t]; B[t, 0] = m[t]
        if s.sl:
            SF, SB = s.G['SF'], s.G['SB']
            for q in (0, -1): m = (SF[:, q] + SB[:, q]) / 2; SF[:, q] = m; SB[:, q] = m
            for S_, M in ((SF, F), (SB, B)): m = (S_[0] + M[-1, :n]) / 2; S_[0] = m; M[-1, :n] = m; M[0, :n] = m * A([-1, 1, 1])
            for q in (0, n - 1): m = (F[-1, q] + B[-1, q]) / 2; F[-1, q] = B[-1, q] = SF[0, q] = SB[0, q] = m; F[0, q] = B[0, q] = m * A([-1, 1, 1])
        return s
    def pat(s, back): Y = s.yoke(back)[s.ns:s.ns + s.nb]; return np.concatenate([Y, s.lower()[:, 1:]], 1)
    def pats(s): i = s.ns + s.nb - 1; x = s.xs[i:]; t = np.linspace(0, 1, s.nA + 1)[None]; return np.stack([x[:, None] + 0 * t, s.dep[i:, None] * t], -1)
    def inv(s, X, Y, back):
        """版型座標 → 網格索引（給貼圖用）"""
        lo = Y >= s.A0; xb = np.where(lo, X * s.W / s.halfw(Y), X); i = np.interp(xb, s.xb, np.arange(s.nb)); yt = s.ytop(np.clip(X, -s.rn, s.rn), back) * (np.abs(X) < s.rn); j = np.where(lo, s.nA + (Y - s.A0) / (s.L - s.A0) * s.nL, np.clip((Y - yt) / np.maximum(s.A0 - yt, 1e-4), 0, 1) * s.nA); return i, np.clip(j, 0, s.nA + s.nL)
    def invs(s, X, Y): i0 = s.ns + s.nb - 1; x = s.xs[i0:]; i = np.interp(X, x, np.arange(len(x))); d = np.interp(X, x, s.dep[i0:]); return i, np.clip(Y / d, 0, 1) * s.nA
class Pants:
    """一條褲管（左），右邊鏡射。C0 腿根圍、C1 褲口圍、zt 上緣、hem 褲口高度、slack 多出來的長度、tie 綁口高度"""
    def __init__(s, tag='p', C0=.46, C1=.46, zt=.84, hem=.12, slack=.05, h=.0085, mat=None, tie=None, Ck=None):
        s.__dict__.update({k: v for k, v in locals().items() if k != 's'}); s.L = (zt - (tie or hem)) * (1 + slack); hem = s.hem = tie or hem; s.nu = int(round(max(C0, C1) / h)); s.nv = int(round(s.L / h))
    def circ(s, y): t = np.clip(y / s.L, 0, 1); return s.C0 + (s.C1 - s.C0) * t if s.Ck is None else np.interp(t, [0, .5, 1], [s.C0, s.Ck, s.C1])
    def pat(s): u = np.linspace(-.5, .5, s.nu + 1)[:, None]; y = np.linspace(0, s.L, s.nv + 1)[None]; return np.stack([u * s.circ(y), y + 0 * u], -1)
    def register(s, c, J):
        p = s.pat(); y = p[..., 1]; z = s.zt - y * (s.zt - s.hem) / s.L; th = 2 * np.pi * np.linspace(-.5, .5, s.nu + 1)[:, None] + np.pi / 2; hp, kn, an = J['hpL'], J['knL'], J['anL']; cx = np.interp(z, [an[2], kn[2], hp[2]], [an[0], kn[0], hp[0]]); cy = np.interp(z, [an[2], kn[2], hp[2]], [an[1], kn[1], hp[1]]); r = s.circ(y) / 2 / np.pi * .98
        P = np.stack([cx + np.sin(th) * r, cy - np.cos(th) * r, z], -1); I = c.panel(s.tag, p, P, side=1, mat=s.mat); c.weld(I[0], I[-1])
        for k in (1, 2, 4): c.br.append((I[k], I[-1 - k], 2 * k * s.circ(p[0, :, 1]) / s.nu, c.M[s.tag]['bend']))
        def pins(c):
            c.pin(c.names[s.tag][:, 0], P[:, 0], .3); c.grp[c.names[s.tag]] = 2
            if s.tie: a = th[:, 0]; ck = np.interp(s.tie, [an[2], kn[2]], [an[0], kn[0]]); cq = np.interp(s.tie, [an[2], kn[2]], [an[1], kn[1]]) + .004; c.pin(c.names[s.tag][:, -1], np.stack([ck + np.sin(a) * .0455, cq - np.cos(a) * .050, 0 * a + s.tie], -1), .25)      # 褲口收進綁腿
        c.pins.append(pins)
    def take(s, c): P = c.grid_of(s.tag)[:-1]; Q = np.stack([gaussian_filter(P[..., k], .7, mode=('wrap', 'nearest')) for k in range(3)], -1); s.G = np.concatenate([Q, Q[:1]]); z = s.G[..., 2]; x = s.G[..., 0]; s.G[..., 0] = x * (1 - ss(.63, .71, z) * ss(.040, .012, x)); return s     # 褲襠：兩條褲管在中線接合
    def inv(s, X, Y): return (X / s.circ(Y) + .5) * s.nu, Y / s.L * s.nv
def dress(b, J, coats=(), pants=None, belt=None, outer=(), frames=(18, 60, 34, 50), selfr=.0085, press=25., mu=.12, grid=None, flex=.6):
    """把褲子、上衣、背心一起掛上身體。belt=[(高度, 半寬, 緊度, 放寬)]"""
    T_ = Torso(b); g = grid or Grid(body_sdf(b, J, arms=False)); c = Cloth(); NN = NO; Z8 = np.zeros((0, 8))
    if pants:
        pc = Cloth(); pants.register(pc, J); pc.build(); tb = lambda k: NN
        pc.run(g, 40, lambda t: Z8, lambda t: tb(.08 * float(t)), selfr=selfr, press=lambda t: 8 * (1 - t)); pc.run(g, 40, lambda t: Z8, lambda t: tb(.08), damp=.985, mu=.4, selfr=selfr); pants.take(pc)
        Q = pants.G.reshape(-1, 3); g = union_points(g, np.concatenate([Q, Q * A([-1, 1, 1])]), .009)
    if coats:
        for k in coats: k.register(c)
        c.build(); f0, f1, f2, f3 = frames; A1 = arm_caps(b, J, 1.); bl = lambda k: A([belt_ring(T_, z, h_, k * kk, o) for z, h_, kk, o in belt]) if belt else NN
        c.run(g, f0, lambda t: arm_caps(b, J, 0.), selfr=selfr, press=press, mu=mu); c.run(g, f1, lambda t: arm_caps(b, J, float(ss(0, 1, t))), mu=mu, selfr=selfr, press=press)
        if flex: c.run(g, 26, lambda t: arm_caps(b, J, 1., flex * math.sin(math.pi * t)), mu=.45, selfr=selfr, press=press * .5)
        c.run(g, f2, lambda t: A1, lambda t: bl(.06 * float(ss(0, 1, t))), mu=mu, selfr=selfr, press=press); c.run(g, f3, lambda t: A1, lambda t: bl(.06), damp=.985, mu=.4, selfr=selfr, press=lambda t: press * max(0, .5 - t * 2))
        for k in coats: k.take(c)
    base = coats[-1] if coats else None
    for k in outer:   # 外層：從內層表面往外偏一點開始，套上去再放鬆
        c = Cloth(); k.register(c, base); c.build(); g = union_points(g, base.points(), .0085); c.run(g, 36, lambda t: Z8, mu=.2, selfr=selfr, damp=.99); c.run(g, 40, lambda t: Z8, mu=.45, selfr=selfr, damp=.985); k.take(c); base = k
    return c
def union_points(g, Q, th):
    """把已經掛好的內層布併進碰撞場"""
    from scipy.spatial import cKDTree
    import copy
    n = copy.copy(g); n.g = g.g.copy(); lo, hi = Q.min(0) - .04, Q.max(0) + .04; i0 = np.clip(((lo - g.o) / g.d).astype(int), 0, None); i1 = np.minimum(((hi - g.o) / g.d).astype(int) + 2, g.g.shape); ax = [g.o[k] + np.arange(i0[k], i1[k]) * g.d for k in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d, _ = cKDTree(Q).query(P.reshape(-1, 3), distance_upper_bound=.05); d = np.where(np.isfinite(d), d, .05).reshape(P.shape[:3]).astype(np.float32); s = np.s_[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]; n.g[s] = np.minimum(n.g[s], d - th); return n
