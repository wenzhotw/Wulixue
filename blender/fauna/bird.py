# 鳥：身體是連續的皮，飛羽、覆羽、尾羽一片片排上去。
# 收翅與展翅各做一套：展翅那套平時縮成 1/20 藏在身體裡，起飛時由 wing 骨放大，收翅那套由 fold 骨縮掉
from mammal import *

HIDE = 0.05


def beak(s, y0, y1, z0, w, hu, hl, col, low=None, tip=None, drop=0.004, hook=0.0, curve=1.5, short=0.93, gloss=0.35, px=(24, 40), pw=(1.0, 0.80, 0.52, 0.10), pu=(1.0, 0.92, 0.66, 0.10), nostril=0.42):
    """嘴：上下兩片共用一條嘴裂線，所以合得起來。hu、hl 是上下半的高，drop 是嘴尖比嘴基低多少"""
    T4 = (0, 0.36, 0.72, 1)

    def f(top):
        L = (y1 - y0) * (1 if top else short)

        def g(U, V):
            a = 2 * np.pi * U
            sn, cs_ = np.sin(a), np.cos(a)
            zg = z0 - drop * np.abs(V * (1 if top else short)) ** curve
            x = w * np.interp(V, T4, pw) * np.sign(cs_) * np.abs(cs_) ** 0.8
            if top:
                z = zg + np.where(sn > 0, hu * np.interp(V, T4, pu) * np.abs(sn) ** 0.85, 0) - hook * ss(0.86, 1.0, V)
            else:
                x = x * 0.92
                z = zg - 0.0001 + np.where(sn < 0, -hl * np.interp(V, T4, (1.0, 0.88, 0.58, 0.08)) * np.abs(sn) ** 0.85, 0)
            return np.stack([x, y0 + L * V, z], -1)

        return g

    for k in (0, 1):
        def cl(Q, U, V, k=k):
            sn, cs_ = np.sin(2 * np.pi * U), np.cos(2 * np.pi * U)
            c = np.tile(hx(col if k == 0 or not low else low), (*U.shape, 1))
            c = c * (0.86 + 0.20 * (ss(-0.1, 0.95, sn) if k == 0 else ss(0.2, -0.9, sn) * 0.4))[..., None]
            c = mix(c, c * 0.40, ss(0.34, 0.06, np.abs(sn)) * ss(1.0, 0.75, V) * 0.75)  # 嘴裂
            if k == 0 and nostril:
                c = mix(c, c * 0.30, np.exp(-(((V - nostril) / 0.050) ** 2) - ((np.abs(sn) - 0.62) / 0.13) ** 2) * (sn > 0) * 0.9)
            return mix(c, c * 0 + hx(tip), ss(0.55, 0.95, V)) if tip else c

        s.part(f(k == 0), 12 if k == 0 else 10, 7, cl, 'head' if k == 0 else 'jaw', px=px, mir=False, gloss=gloss, mu=4, mv=3, vs=A([0, 0.22, 0.42, 0.62, 0.80, 0.93, 1.0]), tag='beak')


def shank(s, hip, ankle, foot, r, col, toe, claw='#2a2626', nail=0.26, toecol=None, back=0.62, spread=0.52, spur=None, top=None):
    """跗蹠與趾：鱗節用貼圖畫，趾尖帶爪"""
    H, K_, F_ = (A(p, float) for p in (hip, ankle, foot))
    m = (K_ + F_) / 2

    def bw(X):
        d = ss(0.012, -0.004, X[:, 2] - K_[2])
        W = np.zeros((len(X), NB))
        W[:, BI['legFL']], W[:, BI['midFL']] = 1 - d, d
        return W

    def cl(P, U, V, c0=col):
        c = np.tile(hx(c0), (*U.shape, 1))
        c = c * (0.86 + 0.18 * ss(0.25, 0.6, np.abs(((V * 15) % 1) - 0.5) * 2) + 0.06 * np.cos(2 * np.pi * U))[..., None]
        return c

    s.part(sweep([A(top, float) if top else H * 0.35 + K_ * 0.65 + [0, -0.001, 0], K_, m, F_ + [0, 0, r * 0.4]], lambda t: np.interp(t, [0, 0.3, 0.6, 1], [r * 1.5, r * 1.25, r * 0.92, r * 1.15]), lambda t: np.interp(t, [0, 0.3, 0.6, 1], [r * 1.6, r * 1.35, r, r * 1.2]), up=(0, -1, 0)), 6, 6, cl, bw, px=(18, 40), mu=4, mv=4, tag='leg', gloss=0.12)
    t0 = None
    for a, l in ((-spread, 0.88), (0.02, 1.0), (spread, 0.88), (math.pi, back)):
        d = A([math.sin(a), -math.cos(a), 0])
        p = F_ + [0, 0, r * 0.75]
        L = toe * l
        f = sweep([p, p + d * L * 0.38 + [0, 0, r * 0.22], p + d * L * 0.74 - [0, 0, r * 0.05], p + d * L * (1 + nail * 0.4) - [0, 0, 0], p + d * L * (1 + nail) - [0, 0, r * 0.62]], lambda t: r * np.interp(t, [0, 0.55, 0.70, 0.76, 1], [0.86, 0.66, 0.62, 0.36, 0.05]), lambda t: r * np.interp(t, [0, 0.55, 0.70, 0.76, 1], [0.86, 0.62, 0.60, 0.40, 0.05]), up=(0, 0, 1))
        if t0 is None:
            t0 = s.part(f, 4, 5, lambda P, U, V: mix(cl(P, U, V * 0.5, toecol or col), hx(claw) * np.ones((*U.shape, 1)), ss(0.70, 0.76, V)), 'footF', px=(12, 30), mu=3, mv=3, minlod=1, vs=A([0, 0.40, 0.70, 0.78, 1.0]), tag='toe')
        else:
            s.like(t0, f)
    if spur:
        s.like(t0, sweep([m + [0, 0.002, 0], m + [0, spur * 0.6, 0.001], m + [0, spur, spur * 0.35]], lambda t: r * 0.6 * (1 - t) + 0.0003, lambda t: r * 0.6 * (1 - t) + 0.0003, up=(0, 0, 1)), minlod=0, bone='midF')
    s.pivots(legFL=H, legFR=H * [-1, 1, 1], midFL=K_, midFR=K_ * [-1, 1, 1], footFL=F_, footFR=F_ * [-1, 1, 1])


class Plume:
    """羽毛排版：先登記每一片，再依精細度挑選、加寬、鋪面"""

    def __init__(s, S):
        s.S, s.f, s.tiles = S, [], {}
        S.extra = s.make

    def tile(s, name, col, px=(22, 56)):
        """col(u, v)：u 由 -1 到 1 橫過羽片，v 由根到尖"""

        def cl(P, U, V):
            u = U * 2 - 1
            c = col(u, V)
            b = 0.93 + 0.07 * np.sin((V * 26 - np.abs(u) * 6.5) * 2 * np.pi * 0.5) * ss(0.05, 0.3, np.abs(u))  # 羽枝
            c = c * b[..., None]
            return mix(c, c * 0.62, np.exp(-((u / 0.055) ** 2)) * ss(1.0, 0.85, V) * 0.8)  # 羽軸

        t = s.S.part(lambda U, V: np.stack([U * 0, U * 0, V * 0], -1), 1, 1, cl, 'body', px=px, mir=False, tag='feather')
        t['skip'] = True
        s.tiles[name] = t

    def add(s, grp, tile, p, d, n, L, W, bone, bend=0.0, prof=None, rows=4, camber=0.10, tone=1.0, mir=True, lod=2, xf=None, twist=0.0, path=None, side=None, lo=0):
        s.f.append(dict(lo=lo, g=grp, t=tile, p=A(p, float), d=nz(A(d, float)), n=nz(A(n, float)), L=L, W=W, bone=bone, bend=bend, prof=prof or ((0, 0.50), (0.30, 0.92), (0.72, 1.0), (1, 0.42)), rows=rows, camber=camber, tone=tone, mir=mir, lod=lod, xf=xf, twist=twist, path=path, side=side))

    def make(s, _, lod):
        V, N, UV, T, W, C = [], [], [], [], [], []
        o = 0
        gs = {}
        for f in s.f:
            gs.setdefault(f['g'], []).append(f)
        for g, L in gs.items():
            L = [f for f in L if f['lo'] <= lod <= f['lod']]
            if not L:
                continue
            k = 1.0
            if lod == 1 and len(L) > 2:
                m = max(2, (len(L) + 1) // 2)
                i = np.unique(np.linspace(0, len(L) - 1, m).round().astype(int))
                k = 1 + 0.80 * (len(L) / len(i) - 1)
                L = [L[j] for j in i]
            elif lod == 2 and len(L) > 1:
                i = np.unique(np.linspace(0, len(L) - 1, min(len(L), 2 if len(L) < 7 else 3)).round().astype(int))
                k = 1 + 0.72 * (len(L) / len(i) - 1)
                L = [L[j] for j in i]
            for f in L:
                r = max(2, f['rows'] - lod)
                v = np.linspace(0, 1, r)
                n = nz(f['n'] - f['d'] * (f['n'] @ f['d']))
                sd = np.cross(f['d'], n)
                if f['twist']:
                    n, sd = nz(n * math.cos(f['twist']) + sd * math.sin(f['twist'])), nz(sd * math.cos(f['twist']) - n * math.sin(f['twist']))
                w = np.interp(v, *zip(*f['prof'])) * f['W'] * k / 2
                if f['path'] is not None:  # 沿著身體表面彎的羽毛
                    v0 = np.linspace(0, 1, len(f['path'][0]))
                    c, n = (np.stack([np.interp(v, v0, q[:, i]) for i in range(3)], -1) for q in f['path'])
                    n = nz(n)
                    sd = nz(np.cross(np.gradient(c, axis=0), n))
                    P = np.stack([c - sd * w[:, None] - n * (f['camber'] * w)[:, None], c, c + sd * w[:, None] - n * (f['camber'] * w)[:, None]], 1)
                    nn = nz(np.stack([n - sd * 0.22, n, n + sd * 0.22], 1))
                else:
                    c = f['p'] + f['d'] * (v * f['L'])[:, None] - n * (f['bend'] * f['L'] * v * v)[:, None]
                    if f['side'] is not None:  # 在彎曲的平面裡展開羽面
                        tg = nz(np.gradient(c, axis=0))
                        n = nz(A(f['side'], float) - tg * (tg @ A(f['side'], float))[:, None])
                        sd = np.cross(tg, n)
                        P = np.stack([c - sd * w[:, None] - n * (f['camber'] * w)[:, None], c, c + sd * w[:, None] - n * (f['camber'] * w)[:, None]], 1)
                        nn = nz(np.stack([n - sd * 0.25, n, n + sd * 0.25], 1))
                    else:
                        P = np.stack([c - sd * w[:, None] - n * (f['camber'] * w)[:, None], c, c + sd * w[:, None] - n * (f['camber'] * w)[:, None]], 1)
                        nn = np.stack([n - sd * 0.28, n, n + sd * 0.28])
                        nn = nz(np.broadcast_to(nn, (r, 3, 3)) + (f['d'] * f['bend'] * 1.6)[None, None] * v[:, None, None])
                rc = s.tiles[f['t']]['rect']
                u = A([0.02, 0.5, 0.98])
                uv = rc[0] + (rc[1] - rc[0]) * u[None, :, None] + (rc[3] - rc[0]) * (0.01 + 0.98 * v)[:, None, None]
                P, nn, uv = P.reshape(-1, 3), nn.reshape(-1, 3), np.broadcast_to(uv, (r, 3, 2)).reshape(-1, 2)
                I = np.arange(r * 3).reshape(r, 3)
                q = np.concatenate([np.stack([I[:-1, j], I[:-1, j + 1], I[1:, j + 1], I[1:, j]], -1) for j in (0, 1)])
                t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
                if f['xf'] is not None:
                    P = f['xf'](P)
                b = f['bone']
                w4 = b(P) if callable(b) else one(b if b in BI else b + 'L', len(P))
                tn = f['tone'] * np.repeat(np.interp(v, [0, 0.35, 1], [0.80, 0.95, 1.0]), 3)
                for sx in (1, -1) if f['mir'] else (1,):
                    m = A([sx, 1, 1])
                    V.append(P * m)
                    N.append(nn * m)
                    UV.append(uv)
                    W.append(w4 if sx > 0 else w4[:, SWAP])
                    C.append(np.c_[np.stack([tn] * 3, -1), np.ones(len(P))])
                    T.append((t if sx > 0 else t[:, ::-1]) + o)
                    o += len(P)
        V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T).astype(np.int32)
        g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        bk = (g * N[T].sum(1)).sum(1) < 0
        T[bk] = T[bk][:, ::-1]
        return [dict(P=V, N=N, UV=np.concatenate(UV), W=np.concatenate(W), C=np.concatenate(C), T=T)]


class Fold:
    """收好的翅：先擺一個扁水滴（只用來排羽毛，不成形），羽毛沿著它和身體的外表面彎過去。
    e 沿翅 0 肩 1 尖，h 上緣 1 下緣 -1；x 自動貼著身體，前緣埋進胸側，超出身體的部分才用給定的 x"""

    def __init__(s, S, pts, th, hu, hd, k=0.006, emb=(1.7, 0.75, 0.45, 0.40, 0.3)):
        s.S, s.k, s.arg = S, k, (pts, th, hu, hd, emb)
        s.t = None

    def ready(s):
        pts, th, hu, hd, emb = s.arg
        q = []
        for (x, y, z), t, m in zip(pts, th, emb):
            xs = np.linspace(0, 0.2, 400)
            d = s.S.sdf(np.c_[xs, np.full(400, y), np.full(400, z)])
            i = np.where(d < 0)[0]
            q.append((max(xs[i[-1]] - t * m, x if y > 0.03 else 0) if len(i) else x, y, z))
        s.v = Sculpt('wing')
        s.v.vox = s.S.vox
        s.t = s.v.tube('w', q, th, hu, hd, b='body', up=(0, 0, 1))
        s.v.pack()
        s.xm = max(p[0] for p in q) + max(th) * 1.5 + 0.03

    def field(s, P):
        a, b = s.S.sdf(P), s.v.sdf(P)
        h = np.maximum(s.k - np.abs(a - b), 0) / s.k
        return np.minimum(a, b) - h * h * s.k / 4

    def at(s, e, h):
        """表面點與法線"""
        if s.t is None:
            s.ready()
        i = float(np.clip(e, 0, 1)) * (len(s.t.t) - 1)
        q = np.array([np.interp(i, np.arange(len(s.t.t)), s.t.smp[:, j]) for j in range(16)])
        y, z = q[1] + q[10] * h * (q[13] if h > 0 else q[14]), q[2] + q[11] * h * (q[13] if h > 0 else q[14])
        x = np.linspace(s.xm, 0, 160)
        d = s.field(np.c_[x, np.full(160, y), np.full(160, z)])
        i = np.where(d < 0)[0]
        if not len(i):
            return A([q[0], y, z]), nz(A([1.0, 0, 0.3 * h]))
        i = max(1, i[0])
        x0 = x[i - 1] + (x[i] - x[i - 1]) * d[i - 1] / (d[i - 1] - d[i] + 1e-12)
        E, eps = np.eye(3), s.S.vox * 0.8
        P = A([x0, y, z])
        g = s.field(np.r_[P + E * eps, P - E * eps])
        n = nz(g[:3] - g[3:])
        return P, nz(n * [1, 0.35, 1] + [0.15, 0, 0])


def folded(s, pl, F_, rows, lay=0.0009, base=0.0006):
    """rows：(組名, 貼圖, [(e0, h0, e1, h1, 寬), …起片, 末片], 片數, 層, 選項)；中間的片在起末之間內插"""

    def make():
        for g, tile, ends, n, ly, *op in rows:
            op = op[0] if op else {}
            r = op.get('rows', 4)
            q = A(ends, float)
            for j in range(n):
                u = j / max(1, n - 1)
                e0, h0, e1, h1, w = [np.interp(u, np.linspace(0, 1, len(q)), q[:, i]) for i in range(5)]
                jt = ((j * 7) % 5 - 2) * op.get('jit', 0.007)
                e0, e1 = max(0, e0 + jt), min(1, e1 + jt)
                v = np.linspace(0, 1, r)
                X = [F_.at(e0 + (e1 - e0) * t, h0 + (h1 - h0) * t) for t in v]
                C, N = A([a for a, _ in X]), nz(A([b for _, b in X]))
                of = base + lay * (ly + 0.5 * (j % 2 if op.get('alt') else j / max(1, n - 1)))
                C = C + N * (np.interp(v, [0, 0.25, 0.8, 1], [-1.2 * base, of * 0.75, of, of * 1.05]))[:, None]
                for _ in range(1):  # 稍微拉直
                    C[1:-1] = C[1:-1] * 0.5 + (C[:-2] + C[2:]) * 0.25 + N[1:-1] * lay * 0.3
                pl.add(g, tile, C[0], C[-1] - C[0], N.mean(0), 0, w, 'fold', prof=op.get('prof'), rows=r, tone=op.get('tone', 1.0) * (1 - 0.045 * (j % 2)), lod=op.get('lod', 2), camber=op.get('camber', 0.06), path=(C, N))

    s.after.append(make)


def spread(s, pl, root, span, chord, tiles, np_=9, ns=8, sweepk=0.10, arm=None, slot=0.0, tipw=1.0):
    """張開的翅：上臂與前臂一段、手一段，飛羽呈扇形；整套縮小藏在身體裡"""
    R = A(root, float)
    s.pivots(wingL=R, wingR=R * [-1, 1, 1], foldL=R, foldR=R * [-1, 1, 1])
    wr = R + [span * 0.40, -span * sweepk, span * 0.02]
    s.pivots(tipL=R + (wr - R) * HIDE, tipR=(R + (wr - R) * HIDE) * [-1, 1, 1])
    xf = lambda P: R + (P - R) * HIDE

    def bone(P):
        x = (P[:, 0] - R[0]) / HIDE / span
        d = ss(0.36, 0.46, x)
        W = np.zeros((len(P), NB))
        W[:, BI['wingL']], W[:, BI['tipL']] = 1 - d, d
        return W

    n = A([0, 0, 1.0])
    rem, cov, les = tiles
    for j in range(ns):  # 次級飛羽
        u = (j + 0.3) / ns
        p = R + (wr - R) * u + [0, 0.006 * span, 0]
        pl.add('sec', rem[1], p, (0.10 + 0.24 * u, 1, -0.02), n, chord * (0.94 + 0.06 * u), span * 0.40 / ns * 2.5, bone, bend=0.05, rows=3, xf=xf, tone=0.98 - 0.05 * (j % 2))
    for j in range(np_):  # 初級飛羽
        u = j / (np_ - 1)
        a = math.radians(74 - 66 * u)
        p = wr + [span * 0.085 * u, -span * 0.010 * u, 0]
        l = span * (0.40 + 0.22 * math.sin(math.pi * (0.12 + 0.62 * u))) * (1 - 0.10 * u)
        pl.add('pri', rem[0], p, (math.cos(a), math.sin(a), 0), n, l, span * 0.40 / ns * 2.7 * tipw, bone, bend=0.05 + 0.05 * u, rows=4, xf=xf, tone=0.98 - 0.05 * (j % 2), prof=((0, 0.35), (0.30, 0.80), (0.72, 1.0 - slot), (1, 0.40)))
    for r, (t, ln, off, nn) in enumerate(((cov, 0.52, 0.0, 9), (les, 0.34, -0.012, 8))):
        for j in range(nn):
            u = j / (nn - 1)
            p = R + (wr - R) * min(1, u * 1.3) + A([max(0, u * 1.3 - 1) * span * 0.35, off * span, (0.010 + 0.008 * r) * span])
            a = math.radians(84 - 40 * max(0, u - 0.5) * 2)
            pl.add(f'cov{r}', t, p, (math.cos(a), math.sin(a), -0.04), n, chord * ln * (1 - 0.25 * u), span * 0.62 / nn * 1.7, bone, bend=0.06, rows=3, xf=xf)
    c = hx(arm or '#404040')
    P = [R + [-span * 0.05, 0.010 * span, 0], R + (wr - R) * 0.5 + [0, 0.006 * span, 0.006 * span], wr + [0, 0, 0.004 * span], wr + [span * 0.13, span * 0.01, 0]]
    s.part(lambda U, V, f=sweep(P, lambda t: chord * 0.17 * (1 - 0.62 * t), lambda t: chord * 0.10 * (1 - 0.70 * t), up=(0, 0, 1)): xf(f(U, V)), 6, 6, lambda Q, U, V: np.tile(c, (*U.shape, 1)) * (0.92 + 0.10 * np.sin(V * 60 + 3 * np.sin(U * 12)))[..., None], bone, px=(24, 36), mu=4, mv=3, tag='wingarm')


def rect(s, pl, base, tiles, lens, W, spreadk=0.055, tilt=-0.10, bend=0.03, step=0.0016, split=1, prof=None, rows=5, x0=0.0030):
    """尾羽：中央一對在最上面，往外一片壓一片"""
    b = A(base, float)
    for i, l in enumerate(lens):
        a = spreadk * i
        d = A([math.sin(a), math.cos(a), math.tan(tilt) - 0.010 * i])
        pl.add('tail0' if i < split else 'tail1', tiles[min(i, len(tiles) - 1)], b + [x0 * (i + 0.35), 0, -step * i], d, (0.05 * i, -math.tan(tilt), 1), l, W * (1 - 0.03 * i), 'tail2' if i < split else 'tail', bend=bend, rows=rows, prof=prof or ((0, 0.55), (0.25, 0.85), (0.80, 1.0), (1, 0.45)), tone=1 - 0.05 * (i % 2), twist=0.05 * i)


def _put(s, pl, grp, tile, C, N, W, off, bone, rows, k):
    """羽毛的中線先抬到皮膚外面，再登記"""
    v = np.linspace(0, 1, rows)
    o = np.interp(v, [0, 0.25, 1], [-0.6 * off, 0.7 * off, off])
    for _ in range(4):
        C = C + N * np.maximum(o - s.sdf(C), 0)[:, None]
    pl.add(grp, tile, C[0], C[-1] - C[0], N.mean(0), 0, W, bone, path=(C, N), rows=rows, camber=k.pop('camber', 0.08), **k)


def lay(s, pl, grp, tile, a, b, W, off=0.0012, rows=4, bone='body', **k):
    """順著身體表面走的羽毛；a、b 是根與尖的（沿身體 0..1, 繞身體 0 背 π 腹）"""

    def make():
        tb = s.tubes['trunk']
        X = [tb.surf(a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x) for x in np.linspace(0, 1, rows)]
        _put(s, pl, grp, tile, A([p for p, _ in X]), nz(A([n for _, n in X])), W, off, bone, rows, dict(k))

    s.after.append(make)


def over(s, pl, grp, tile, t, a, p1, n1, d1, W, off=0.0012, rows=5, sw=0.9, **k):
    """尾覆羽：從背部表面長出來，尾端貼到尾羽上；根跟著身體、尖跟著尾巴動"""

    def make():
        tb = s.tubes['trunk']
        p0, n0 = tb.surf(t, a)
        q1, m1, e1 = A(p1, float), nz(A(n1, float)), nz(A(d1, float))
        d0 = nz(tb.c(min(1, t + 0.02)) - tb.c(t - 0.02))
        d0 = nz(d0 - n0 * (d0 @ n0))
        L = np.linalg.norm(q1 - p0)
        v = np.linspace(0, 1, rows)[:, None]
        C = (2 * v**3 - 3 * v**2 + 1) * p0 + (v**3 - 2 * v**2 + v) * L * sw * d0 + (3 * v**2 - 2 * v**3) * q1 + (v**3 - v**2) * L * sw * e1
        N = nz(n0 + (m1 - n0) * (v * v * (3 - 2 * v)))

        def bone(P):
            w = ss(0.25, 0.85, (P - p0) @ (q1 - p0) / (L * L))
            W_ = np.zeros((len(P), NB))
            W_[:, BI['body']], W_[:, BI['tail']] = 1 - w, w
            return W_

        _put(s, pl, grp, tile, C, N, W, off, bone, rows, dict(lod=1, **k))

    s.after.append(make)


def rump(s, pl, base, tilt, rows, side=0.0):
    """平的尾巴：一排排尾上覆羽。rows：(組, 貼圖, 片數, 根的 t, 蓋過尾根多長, 外緣 x, 寬)"""
    b = A(base, float)
    k = math.tan(tilt)
    for g, tile, n, t, L, xm, W in rows:
        for j in range(n):
            u = j / max(1, n - 1)
            x = 0.0016 + xm * u
            y = b[1] + L * (1 - 0.16 * u)
            z = b[2] + (y - b[1]) * k + 0.0016 - 0.0050 * u * u
            over(s, pl, g, tile, t - 0.02 * (j % 2), 0.12 + 1.15 * u, (x, y, z), (0.55 * u, -k, 1), (0.10 * u, 1, k), W, tone=1 - 0.05 * (j % 2))


def finishbird(s, kd=5.0, kt=1.0, Lh=0.05):
    c = s.aimed
    hd = lambda x: np.exp(-((np.linalg.norm((x - c) / [Lh * 0.75, Lh * 0.85, Lh * 0.75], axis=1)) ** 4))
    s.dens = lambda x: 1 + kd * hd(x)
    s.texk = lambda x: 1 + kt * hd(x)
    s.mode, s.lic, s.fleck = 1, 0.0, None


def birdhead(s, HP, pts, W, T, B, eye, er, hair, k=0.006, iris='#3a2418', pr=0.5, ring='#17120f', rimw=0.16, ir=0.92, pre=None, **ek):
    with s.place('head', *HP):
        s.tube('head', pts, W, T, B, k=k, hair=hair, b='head')
        if pre:
            pre()
        s.eye(eye, er, (0.97, -0.22, 0.10), wd=0.96, hu=0.86, hl=0.82, th=0.22, k=0.5, iris=iris, pr=pr, rim=ring, rimw=rimw, ir=ir, **ek)
        s.pivots(head=(0, pts[-1][0] * 0.5, pts[-1][1]), jaw=(0, pts[0][0] * 0.75, pts[0][1] - B[0] * 0.3), lid=(0, eye[1] + abs(pts[0][0]) * 0.18, eye[2]))
        s.aimed = s.X((0, pts[0][0] * 0.62, pts[0][1]))


def sheen(c, q, name, col, amt):
    """深色的鳥要靠羽緣的反光才看得出形體：背側提亮"""
    return mix(c, c * 0 + hx(col), ss(1.5, 0.2, q.ang(name)) * amt)


@sp
def lanxin():
    """臺灣藍鵲（Urocissa caerulea，臺灣特有種）：黑頭黑胸、寶藍身體、三級飛羽白端、珊瑚紅的嘴腳、黃眼、中央尾羽極長而白端"""
    s = Sculpt('lanxin', scale=1.75, tex=1024)
    s.vox, s.tau = 0.0026, 0.009
    s.fine = [((0, 0.024), (-0.165, -0.085), (0.165, 0.240), 0.00066)]
    s.tube('trunk', [(-0.062, 0.166), (-0.034, 0.149), (0.004, 0.131), (0.044, 0.116), (0.082, 0.106), (0.116, 0.100)], [0.029, 0.039, 0.0435, 0.0395, 0.0270, 0.0150], [0.028, 0.034, 0.035, 0.031, 0.0195, 0.0055], [0.032, 0.043, 0.048, 0.041, 0.024, 0.0080], k=0.014, hair=(0.0200, 0.0150), b=[(0, 'neck'), (0.10, 'body'), (1, 'body')])
    s.tube('neck', [(-0.092, 0.200), (-0.080, 0.186), (-0.058, 0.166)], [0.0205, 0.0235, 0.030], [0.0200, 0.0235, 0.030], [0.0215, 0.0265, 0.035], k=0.014, hair=(0.0120, 0.0095), b=[(0, 'head'), (0.15, 'head'), (0.5, 'neck'), (1, 'body')])
    HP = ((0, -0.092, 0.204), 0.04, 1.10, (0, 0, 0))
    birdhead(s, HP, [(-0.0450, 0.0000), (-0.0380, 0.0030), (-0.0250, 0.0070), (-0.0090, 0.0065), (0.0040, 0.0000)], [0.0090, 0.0138, 0.0180, 0.0188, 0.0160], [0.0086, 0.0128, 0.0166, 0.0168, 0.0148], [0.0086, 0.0124, 0.0158, 0.0172, 0.0160], (0.0118, -0.0290, 0.0082), 0.0060, (0.0070, 0.0056), iris='#f3d84c', pr=0.50, ir=0.98, ring='#0d0c0f')
    with s.place('head', *HP):
        beak(s, -0.0385, -0.0790, -0.0004, 0.0086, 0.0098, 0.0056, '#d8472c', '#e2583a', drop=0.0062, hook=0.0016)
    s.tube('legF', [(0.0170, 0.020, 0.106), (0.0190, 0.026, 0.080), (0.0200, 0.033, 0.058)], [0.0155, 0.0110, 0.0050], [0.0170, 0.0120, 0.0050], [0.0170, 0.0120, 0.0050], k=0.008, up=(0, -1, 0), hair=(0.0100, 0.0080), b='legF')
    shank(s, (0.0170, 0.022, 0.092), (0.0200, 0.034, 0.053), (0.0200, 0.010, 0.0030), 0.0035, '#cf4632', 0.0270)
    s.pivots(bodyG=G0, body=(0, 0.018, 0.126), neck=(0, -0.054, 0.166), tail=(0, 0.090, 0.104), tail2=(0, 0.090, 0.104))
    finishbird(s, Lh=0.055)
    blk, blu, dbl, gry, wht = (hx(c) for c in ('#1c1b24', '#4a6bc2', '#33509e', '#a3acc6', '#f2f0ea'))
    pl = Plume(s)
    J = lambda c, u: hx(c) * np.ones((*u.shape, 1))
    web = lambda u, v, a, b: mix(J(a, u), J(b, u), ss(-0.3, 0.6, u))
    pl.tile('pri', lambda u, v: mix(mix(web(u, v, '#2a3560', '#4a6cc0'), J('#1c1b24', u), ss(0.45, 0.9, v) * 0.55), J('#f2f0ea', u), ss(0.945, 0.975, v)))
    pl.tile('sec', lambda u, v: mix(mix(web(u, v, '#3a559f', '#5476ca'), J('#1c1b24', u), np.exp(-(((v - 0.87) / 0.05) ** 2)) * 0.8), J('#f2f0ea', u), ss(0.915, 0.945, v)))
    pl.tile('ter', lambda u, v: mix(mix(web(u, v, '#3f5cac', '#5a7cd0'), J('#1c1b24', u), np.exp(-(((v - 0.82) / 0.07) ** 2)) * 0.85), J('#f2f0ea', u), ss(0.88, 0.92, v)))
    pl.tile('cov', lambda u, v: mix(web(u, v, '#4262b6', '#5475ca'), J('#7391da', u), ss(0.80, 0.98, np.maximum(np.abs(u), v)) * 0.40), px=(24, 30))
    pl.tile('t0', lambda u, v: mix(web(u, v, '#4a6fd0', '#5f86dc'), J('#f2f0ea', u), ss(0.905, 0.925, v)), px=(20, 100))
    pl.tile('t1', lambda u, v: mix(mix(web(u, v, '#3f60b8', '#4f74cc'), J('#1c1b24', u), ss(0.60, 0.68, v)), J('#f2f0ea', u), ss(0.80, 0.84, v)), px=(20, 70))
    W_ = Fold(s, [(0.0255, -0.050, 0.150), (0.0350, -0.012, 0.134), (0.0345, 0.034, 0.116), (0.024, 0.082, 0.102), (0.013, 0.128, 0.092)], [0.004, 0.0085, 0.0085, 0.0055, 0.0025], [0.010, 0.021, 0.022, 0.012, 0.004], [0.014, 0.029, 0.026, 0.013, 0.004])
    folded(s, pl, W_, [
        ('pri', 'pri', [(0.44, -0.70, 1.00, -0.60, 0.0085), (0.44, -0.10, 0.84, 0.05, 0.0100)], 5, 0),
        ('sec', 'sec', [(0.34, -0.60, 0.80, -0.55, 0.0120), (0.26, 0.20, 0.70, 0.35, 0.0150)], 5, 1),
        ('ter', 'ter', [(0.22, 0.40, 0.70, 0.62, 0.0190), (0.16, 0.72, 0.54, 0.95, 0.0190)], 3, 2),
        ('gc', 'cov', [(0.20, -0.82, 0.42, -0.90, 0.0130), (0.12, 0.62, 0.38, 0.70, 0.0140)], 7, 3, dict(rows=3)),
        ('mc', 'cov', [(0.10, -0.78, 0.27, -0.88, 0.0125), (0.04, 0.60, 0.24, 0.72, 0.0135)], 6, 4, dict(rows=3)),
        ('lc', 'cov', [(0.01, -0.60, 0.15, -0.74, 0.0120), (0.00, 0.55, 0.13, 0.70, 0.0130)], 5, 5, dict(rows=3, lod=1)),
    ])
    spread(s, pl, (0.026, -0.030, 0.146), 0.215, 0.098, (('pri', 'sec'), 'cov', 'cov'), arm='#4362b4')
    pl.tile('utc', lambda u, v: mix(web(u, v, '#4a6bc2', '#5476ca'), J('#1c1b24', u), ss(0.66, 0.80, v)), px=(24, 30))
    rump(s, pl, (0, 0.090, 0.1035), -0.12, [('uc1', 'utc', 5, 0.80, 0.062, 0.0170, 0.0170), ('uc2', 'cov', 5, 0.66, 0.030, 0.0190, 0.0180), ('uc3', 'cov', 4, 0.54, 0.006, 0.0200, 0.0180)])
    rect(s, pl, (0, 0.090, 0.1035), ('t0', 't1'), (0.375, 0.285, 0.235, 0.195, 0.160, 0.130), 0.0250, 0.040, -0.12, 0.035)

    def paint(q):
        y, z = q.y, q.z
        a, t = q.ang('trunk'), q.t('trunk')
        c = q.fill(blu)
        c = mix(c, c * 0 + dbl, ss(0.9, 0.1, a) * 0.35)
        c = mix(c, c * 0 + gry, ss(1.6, 2.5, a) * ss(0.20, 0.5, t) * 0.85)
        c = mix(c, c * 0 + wht, ss(2.2, 2.8, a) * ss(0.60, 0.85, t) * 0.8)
        b = q.fill(blk)
        b = mix(b, b * 0 + hx('#3a3f63'), ss(1.3, 0.2, np.where(y < -0.075, q.ang('neck'), a)) * 0.45)
        c = mix(c, b, ss(0.006, -0.010, y + 0.030 - 0.016 * ss(1.0, 2.4, a)))  # 黑色到胸口為止
        c = mix(c, c * 0 + dbl * 0.8, ss(0.012, 0, q.d('legF')) * 0.7)
        return c, q.near((0.0118, -0.0290, 0.0082), (0.0085, 0.0085, 0.0085), 6, 'head')

    s.paint = paint
    s.edge = lambda q: (hx('#8aa4e2'), 0.22 * ss(-0.02, 0.0, q.y) * ss(1.7, 1.2, q.ang('trunk')) + 0.10 * ss(-0.02, -0.04, q.y))
    return s


@sp
def zixiao():
    """臺灣紫嘯鶇（Myophonus insularis，臺灣特有種）：全身濃藍近黑，額、胸、小覆羽有金屬藍光斑，紅褐眼，黑嘴黑腳"""
    s = Sculpt('zixiao', scale=1.9, tex=512)
    s.vox, s.tau = 0.0021, 0.0075
    s.fine = [((0, 0.020), (-0.132, -0.064), (0.132, 0.196), 0.00056)]
    s.tube('trunk', [(-0.045, 0.136), (-0.022, 0.120), (0.008, 0.104), (0.037, 0.092), (0.064, 0.084), (0.088, 0.079)], [0.0225, 0.0305, 0.0345, 0.0300, 0.0205, 0.0120], [0.0215, 0.0260, 0.0275, 0.0240, 0.0145, 0.0045], [0.0245, 0.0335, 0.0370, 0.0310, 0.0180, 0.0065], k=0.011, hair=(0.0130, 0.0100), b=[(0, 'neck'), (0.10, 'body'), (1, 'body')])
    s.tube('neck', [(-0.071, 0.164), (-0.061, 0.153), (-0.043, 0.136)], [0.0165, 0.0190, 0.0235], [0.0160, 0.0188, 0.0235], [0.0172, 0.0212, 0.0270], k=0.011, hair=(0.0085, 0.0068), b=[(0, 'head'), (0.15, 'head'), (0.5, 'neck'), (1, 'body')])
    HP = ((0, -0.070, 0.168), 0.0, 1.06, (0, 0, 0))
    birdhead(s, HP, [(-0.0370, 0.0000), (-0.0315, 0.0024), (-0.0210, 0.0054), (-0.0080, 0.0050), (0.0030, 0.0000)], [0.0066, 0.0108, 0.0146, 0.0152, 0.0130], [0.0062, 0.0098, 0.0130, 0.0134, 0.0118], [0.0064, 0.0098, 0.0126, 0.0138, 0.0128], (0.0100, -0.0240, 0.0060), 0.0048, (0.0052, 0.0042), iris='#9c4326', pr=0.54, ir=0.98, ring='#0a0a12')
    with s.place('head', *HP):
        beak(s, -0.0315, -0.0640, -0.0004, 0.0054, 0.0058, 0.0036, '#25252d', '#2c2c34', drop=0.0032, hook=0.0014)
    s.tube('legF', [(0.0140, 0.016, 0.084), (0.0152, 0.021, 0.064), (0.0160, 0.026, 0.049)], [0.0120, 0.0084, 0.0038], [0.0130, 0.0090, 0.0038], [0.0130, 0.0090, 0.0038], k=0.006, up=(0, -1, 0), hair=(0.0080, 0.0064), b='legF')
    shank(s, (0.0140, 0.018, 0.074), (0.0160, 0.027, 0.045), (0.0160, 0.006, 0.0024), 0.0027, '#26262e', 0.0235)
    s.pivots(bodyG=G0, body=(0, 0.014, 0.101), neck=(0, -0.040, 0.136), tail=(0, 0.068, 0.083), tail2=(0, 0.068, 0.083))
    finishbird(s, Lh=0.044)
    ind, dk, sh = (hx(c) for c in ('#28316f', '#191b3c', '#5f82e6'))
    pl = Plume(s)
    J = lambda c, u: hx(c) * np.ones((*u.shape, 1))
    web = lambda u, v, a, b: mix(J(a, u), J(b, u), ss(-0.2, 0.7, u))
    pl.tile('pri', lambda u, v: web(u, v, '#20244e', '#2f3f86'))
    pl.tile('sec', lambda u, v: web(u, v, '#23295a', '#33458f'))
    pl.tile('cov', lambda u, v: mix(web(u, v, '#232a62', '#313f8c'), J('#5f82e6', u), np.exp(-(((np.hypot(u * 0.8, v - 0.84)) / 0.16) ** 2)) * 0.55), px=(24, 30))
    pl.tile('t0', lambda u, v: mix(web(u, v, '#20264f', '#35489a'), J('#191b3c', u), ss(0.5, 1, v) * 0.35), px=(20, 64))
    W_ = Fold(s, [(0.0205, -0.036, 0.122), (0.0278, -0.008, 0.107), (0.0270, 0.028, 0.093), (0.0185, 0.064, 0.082), (0.0105, 0.096, 0.075)], [0.003, 0.0065, 0.0065, 0.0042, 0.002], [0.008, 0.0165, 0.0175, 0.0095, 0.003], [0.011, 0.0230, 0.0205, 0.0100, 0.003], k=0.005)
    folded(s, pl, W_, [
        ('pri', 'pri', [(0.44, -0.70, 1.00, -0.60, 0.0066), (0.44, -0.10, 0.82, 0.05, 0.0080)], 5, 0),
        ('sec', 'sec', [(0.34, -0.60, 0.80, -0.55, 0.0094), (0.26, 0.20, 0.72, 0.35, 0.0120)], 5, 1),
        ('ter', 'sec', [(0.22, 0.40, 0.70, 0.62, 0.0150), (0.16, 0.72, 0.54, 0.95, 0.0150)], 3, 2),
        ('gc', 'cov', [(0.20, -0.82, 0.42, -0.90, 0.0104), (0.12, 0.62, 0.38, 0.70, 0.0112)], 7, 3, dict(rows=3)),
        ('mc', 'cov', [(0.10, -0.78, 0.27, -0.88, 0.0100), (0.04, 0.60, 0.24, 0.72, 0.0106)], 6, 4, dict(rows=3)),
        ('lc', 'cov', [(0.01, -0.60, 0.15, -0.74, 0.0096), (0.00, 0.55, 0.13, 0.70, 0.0104)], 5, 5, dict(rows=3, lod=1)),
    ], lay=0.0007, base=0.0005)
    spread(s, pl, (0.020, -0.022, 0.118), 0.165, 0.080, (('pri', 'sec'), 'cov', 'cov'), arm='#232a62')
    rump(s, pl, (0, 0.068, 0.0825), -0.14, [('uc1', 'sec', 5, 0.80, 0.048, 0.0135, 0.0140), ('uc2', 'cov', 5, 0.66, 0.024, 0.0150, 0.0140), ('uc3', 'cov', 4, 0.54, 0.004, 0.0160, 0.0140)])
    rect(s, pl, (0, 0.068, 0.0825), ('t0', 't0'), (0.112, 0.111, 0.108, 0.103, 0.096, 0.088), 0.0220, 0.030, -0.14, 0.03)

    def paint(q):
        a, t = q.ang('trunk'), q.t('trunk')
        c = q.fill(ind)
        c = mix(c, c * 0 + hx('#35428e'), ss(1.3, 0.2, a) * 0.5)
        c = mix(c, c * 0 + dk, ss(1.9, 2.8, a) * 0.6 + ss(0.6, 0.95, t) * 0.4)
        X, Y, Z = q.loc('head')
        hd = ss(0.012, -0.006, Y)
        c = mix(c, c * 0 + hx('#232a5c'), hd * 0.8)
        c = mix(c, c * 0 + hx('#0e0f22'), q.near((0.0090, -0.0345, 0.0020), (0.0075, 0.0070, 0.0045), 3, 'head') * 0.9)
        c = mix(c, c * 0 + hx('#4660c6'), q.near((0.0, -0.0310, 0.0110), (0.0085, 0.0070, 0.0050), 3, 'head') * 0.85)
        return c, q.near((0.0100, -0.0240, 0.0060), (0.0068, 0.0068, 0.0068), 6, 'head')

    s.paint = paint
    s.edge = lambda q: (sh, np.clip(0.42 * ss(1.0, 1.7, q.ang('trunk')) * ss(0.62, 0.25, q.t('trunk')) * ss(-0.055, -0.035, q.y) + 0.06, 0, 0.6))
    return s


@sp
def pheasant():
    """藍腹鷴公鳥（Lophura swinhoii，臺灣特有種）：紅臉大肉垂、白冠、白上背、栗紅肩、覆羽綠邊、腰羽藍邊、白色長中央尾羽、紅腳"""
    s = Sculpt('pheasant', scale=1.1, tex=512)
    s.vox, s.tau = 0.0050, 0.017
    s.fine = [((0, 0.036), (-0.295, -0.185), (0.335, 0.455), 0.00130)]
    s.tube('trunk', [(-0.118, 0.280), (-0.072, 0.262), (-0.005, 0.248), (0.062, 0.250), (0.118, 0.256), (0.160, 0.256)], [0.047, 0.068, 0.080, 0.076, 0.056, 0.026], [0.046, 0.060, 0.066, 0.064, 0.050, 0.026], [0.052, 0.074, 0.086, 0.080, 0.056, 0.026], k=0.028, hair=(0.034, 0.0230), b=[(0, 'neck'), (0.10, 'body'), (1, 'body')])
    s.tube('neck', [(-0.212, 0.398), (-0.200, 0.362), (-0.168, 0.316), (-0.118, 0.280)], [0.0230, 0.0260, 0.0345, 0.048], [0.0215, 0.0260, 0.0365, 0.050], [0.0250, 0.0300, 0.0430, 0.058], k=0.028, hair=(0.022, 0.0140), b=[(0, 'head'), (0.12, 'head'), (0.42, 'neck'), (0.75, 'neck'), (1, 'body')])
    HP = ((0, -0.212, 0.402), 0.0, 1.0, (0, 0, 0))
    WT = [((0.0135, -0.0325, 0.0010), (0.0200, 0.0085, 0.0165), (0.12, 1, 0)), ((0.0140, -0.0350, -0.0150), (0.0145, 0.0062, 0.0165), (0.10, 1, 0.1)), ((0.0112, -0.0370, 0.0150), (0.0120, 0.0052, 0.0082), (0.05, 1, 0.35))]

    def wat():  # 紅色的臉與肉垂
        for c_, r_, d_ in WT:
            s.ell(c_, r_, 0.006, dir=d_, b='head')

    birdhead(s, HP, [(-0.0520, -0.0020), (-0.0430, 0.0020), (-0.0280, 0.0060), (-0.0100, 0.0040), (0.0040, -0.0060)], [0.0110, 0.0165, 0.0215, 0.0220, 0.0195], [0.0100, 0.0145, 0.0180, 0.0180, 0.0160], [0.0110, 0.0150, 0.0190, 0.0210, 0.0200], (0.0162, -0.0320, 0.0050), 0.0066, (0.0110, 0.0072), iris='#a5562a', pr=0.50, ir=0.95, ring='#3a0c0a', pre=wat)
    with s.place('head', *HP):
        beak(s, -0.0450, -0.0790, -0.0010, 0.0084, 0.0090, 0.0050, '#cbbf9f', '#d8cdb0', drop=0.0062, hook=0.0030)
    s.tube('legF', [(0.0400, 0.012, 0.205), (0.0440, 0.030, 0.155), (0.0460, 0.047, 0.115)], [0.036, 0.0240, 0.0098], [0.038, 0.0260, 0.0100], [0.040, 0.0260, 0.0100], k=0.020, up=(0, -1, 0), hair=(0.020, 0.0135), b='legF')
    shank(s, (0.0400, 0.018, 0.182), (0.0460, 0.050, 0.108), (0.0460, 0.014, 0.0066), 0.0076, '#c1352c', 0.050, spur=0.016)
    s.pivots(bodyG=G0, body=(0, 0.03, 0.245), neck=(0, -0.122, 0.285), tail=(0, 0.142, 0.262), tail2=(0, 0.142, 0.262))
    finishbird(s, Lh=0.062)
    ink, wht, red, mar, blu, grn = (hx(c) for c in ('#191a2c', '#f6f3ea', '#d3241e', '#7c1f24', '#4a6cd6', '#3f9a7c'))
    pl = Plume(s)
    t1 = lambda c: (lambda u, v: np.ones((*u.shape, 1)) * hx(c))
    pl.tile('pri', lambda u, v: mix(t1('#23222a')(u, v), hx('#3a3640'), ss(0.2, 0.9, u) * 0.6))
    pl.tile('cov', lambda u, v: mix(t1('#1c2028')(u, v), grn * np.ones((*u.shape, 1)), ss(0.80, 0.93, np.maximum(np.abs(u) * 0.98, v)) * 0.75), px=(26, 34))
    pl.tile('sca', lambda u, v: mix(t1('#7e2026')(u, v), hx('#a83a3a') * np.ones((*u.shape, 1)), ss(0.5, 1.0, v) * 0.5), px=(26, 34))
    pl.tile('rmp', lambda u, v: mix(t1('#181a30')(u, v), blu * np.ones((*u.shape, 1)), ss(0.66, 0.86, np.maximum(np.abs(u) * 0.98, v)) * 0.95), px=(26, 34))
    pl.tile('wt', lambda u, v: mix(t1('#f3efe4')(u, v), hx('#cfcabc') * np.ones((*u.shape, 1)), ss(0.3, 0.0, v) * 0.5), px=(24, 100))
    pl.tile('bt', lambda u, v: mix(t1('#1b1c2c')(u, v), hx('#36417c') * np.ones((*u.shape, 1)), ss(0.5, 1.0, np.abs(u)) * 0.45), px=(24, 80))
    W_ = Fold(s, [(0.050, -0.092, 0.276), (0.070, -0.032, 0.260), (0.071, 0.040, 0.252), (0.050, 0.110, 0.252), (0.030, 0.170, 0.254)], [0.005, 0.011, 0.012, 0.009, 0.004], [0.016, 0.040, 0.046, 0.034, 0.010], [0.020, 0.046, 0.048, 0.032, 0.008], k=0.012)
    folded(s, pl, W_, [
        ('pri', 'pri', [(0.46, -0.72, 1.00, -0.60, 0.018), (0.46, -0.20, 0.90, -0.05, 0.021)], 5, 0),
        ('sec', 'pri', [(0.36, -0.66, 0.86, -0.66, 0.024), (0.30, 0.30, 0.82, 0.50, 0.030)], 6, 1),
        ('gc', 'cov', [(0.26, -0.84, 0.50, -0.92, 0.024), (0.20, 0.50, 0.50, 0.62, 0.027)], 7, 2, dict(rows=3)),
        ('mc', 'cov', [(0.15, -0.82, 0.36, -0.90, 0.024), (0.10, 0.46, 0.34, 0.56, 0.027)], 7, 3, dict(rows=3)),
        ('lc', 'cov', [(0.02, -0.66, 0.22, -0.80, 0.023), (0.02, 0.42, 0.20, 0.52, 0.026)], 6, 4, dict(rows=3)),
        ('sc', 'sca', [(0.02, 0.62, 0.24, 0.72, 0.030), (0.20, 0.86, 0.46, 0.94, 0.030)], 5, 5, dict(rows=3)),
        ('sb', 'sca', [(-0.02, 0.80, 0.16, 0.92, 0.028), (0.10, 0.98, 0.32, 1.00, 0.028)], 4, 6, dict(rows=3, lod=1)),
    ], lay=0.0011, base=0.0008)
    spread(s, pl, (0.050, -0.055, 0.290), 0.300, 0.160, (('pri', 'pri'), 'cov', 'cov'), arm='#1c2028')
    R = np.random.default_rng(2)
    for i in range(22):  # 腰羽，藍邊
        u = i / 21
        a = (-1) ** i * 0.42 * (0.35 + 0.65 * ((i * 7) % 5) / 4)
        t = 0.52 + 0.44 * u
        tb = s.tubes['trunk']
        p, n = tb.surf(t, abs(a) * 1.1)
        pl.add('rmp', 'rmp', p + n * 0.004, tb.c(min(1, t + 0.02)) - tb.c(t - 0.02) + A([0.02 * abs(a), 0, 0]), n, 0.050, 0.036, 'body', bend=0.10, rows=3, tone=0.92 + 0.08 * R.random(), lod=1)
    CP = ((0, 0.62), (0.30, 1.0), (0.80, 0.94), (1, 0.36))
    for g, t, L, n in (('uc1', 0.84, 0.075, 5), ('uc2', 0.72, 0.036, 5)):
        for j in range(n):
            u = j / (n - 1)
            over(s, pl, g, 'rmp' if g == 'uc2' or j < 2 else 'bt', t, 0.15 + 1.35 * u, (0.006 + 0.022 * u, 0.146 + L * (1 - 0.2 * u), 0.286 + 0.010 * (L > 0.05) - 0.052 * u * u), (0.2 + 1.2 * u, -0.1, 1 - 0.5 * u), (0.05, 1, 0.16 - 0.30 * u), 0.036, off=0.0022)
    pl.add('tc', 'wt', (0.0040, 0.146, 0.272), (0.02, 1, 0.24), (0.42, -0.2, 1), 0.430, 0.052, 'tail2', bend=0.42, rows=8, prof=CP, twist=-0.35)
    for i, l in enumerate((0.340, 0.300, 0.262, 0.226, 0.192, 0.160)):
        pl.add('td', 'bt', (0.0050 + 0.0034 * i, 0.140, 0.268 - 0.0065 * i), (0.03 + 0.030 * i, 1, 0.12 - 0.085 * i), (0.90, -0.05, 0.55), l, 0.062, 'tail', bend=0.30, rows=6, prof=CP, twist=-0.25)
    for i in range(5):  # 白冠
        pl.add('cr', 'wt', s.frames['head'][1] + A([0.0024 * (i % 3), -0.018 + 0.0085 * i, 0.0200 - 0.0020 * i]), (0.05 * (i % 2), 1, 0.42 - 0.12 * i), (0.4, -0.3, 1), 0.030 + 0.004 * (i % 3), 0.0130, 'head', bend=0.20, rows=3)

    def redf(q):
        L = np.stack(q.loc('head'), -1)
        r = np.min([np.linalg.norm((L - c_) @ frame(d_, (0, 0, 1)).T / A(r_), axis=1) for c_, r_, d_ in WT], 0)
        return ss(1.22, 1.05, r) * ss(0.0040, 0.0070, L[:, 0])

    def paint(q):
        x, y, z = q.x, q.y, q.z
        a, t = q.ang('trunk'), q.t('trunk')
        c = q.fill(ink)
        n = ss(0.020, -0.004, q.d('neck')) * ss(-0.10, -0.15, y)
        na = q.ang('neck')
        mt = np.where(y < -0.112, na, a)
        w = np.interp(y, [-0.165, -0.130, -0.080, -0.030, 0.000], [0.25, 0.85, 1.00, 0.72, 0.15])
        c = mix(c, c * 0 + wht, ss(w + 0.10, w - 0.10, mt) * ss(-0.172, -0.150, y) * ss(0.004, -0.016, y))
        c = mix(c, c * 0 + hx('#2a3570'), n * ss(1.4, 2.4, na) * 0.5)
        r = redf(q)
        c = mix(c, c * 0 + red, r)
        X, Y, Z = q.loc('head')
        gr = 0.5 + 0.5 * np.sin(n3(q.P, 420, 1) * 2)
        c = c * (1 - 0.18 * r * gr)[:, None]
        return c, np.clip(r + q.near((0.0162, -0.0320, 0.0050), (0.009, 0.009, 0.009), 6, 'head'), 0, 1)

    s.paint = paint
    s.edge = lambda q: (blu, np.clip(0.55 * ss(0.03, 0.08, q.y) * ss(1.6, 1.0, q.ang('trunk')) + 0.45 * ss(1.2, 1.7, q.ang('trunk')) * ss(0.02, -0.03, q.y) * ss(2.5, 2.0, q.ang('trunk')) + 0.12, 0, 0.8))
    return s


@sp
def egret():
    """小白鷺（Egretta garzetta）：全白、黑嘴、黑腳黃趾、黃眼；春天有兩根長冠羽與背上的蓑羽"""
    s = Sculpt('egret', scale=1.1, tex=512)
    s.vox, s.tau = 0.0040, 0.012
    s.fine = [((0, 0.024), (-0.190, -0.090), (0.545, 0.625), 0.00100)]
    s.tube('trunk', [(-0.074, 0.390), (-0.026, 0.369), (0.034, 0.340), (0.090, 0.316), (0.140, 0.298), (0.176, 0.286)], [0.029, 0.046, 0.053, 0.045, 0.027, 0.011], [0.027, 0.039, 0.045, 0.038, 0.024, 0.010], [0.034, 0.050, 0.055, 0.044, 0.025, 0.009], k=0.018, hair=(0.030, 0.0180), b=[(0, 'neck'), (0.12, 'body'), (1, 'body')])
    s.tube('neck', [(-0.112, 0.586), (-0.090, 0.556), (-0.088, 0.512), (-0.114, 0.466), (-0.128, 0.424), (-0.084, 0.392)], [0.0116, 0.0100, 0.0100, 0.0120, 0.0170, 0.027], [0.0118, 0.0106, 0.0104, 0.0122, 0.0170, 0.027], [0.0120, 0.0110, 0.0110, 0.0136, 0.0200, 0.032], k=0.012, up=(0, 1, 0), n=110, hair=(0.016, 0.0096), b=[(0, 'head'), (0.06, 'head'), (0.20, 'neck'), (0.80, 'neck'), (1, 'body')])
    HP = ((0, -0.112, 0.590), 0.06, 1.0, (0, 0, 0))
    birdhead(s, HP, [(-0.0600, -0.0010), (-0.0480, 0.0006), (-0.0320, 0.0034), (-0.0140, 0.0044), (0.0040, 0.0000)], [0.0064, 0.0094, 0.0124, 0.0140, 0.0128], [0.0058, 0.0080, 0.0104, 0.0120, 0.0116], [0.0060, 0.0084, 0.0110, 0.0130, 0.0124], (0.0074, -0.0390, 0.0046), 0.0047, (0.0080, 0.0050), k=0.005, iris='#f1dc4e', pr=0.44, ir=0.98, ring='#5a5a50')
    with s.place('head', *HP):
        beak(s, -0.0500, -0.1420, -0.0008, 0.0050, 0.0052, 0.0036, '#26262b', '#303036', drop=0.0030, short=0.985, nostril=0.14, px=(20, 60))
    s.tube('legF', [(0.0220, 0.042, 0.312), (0.0230, 0.052, 0.268), (0.0240, 0.062, 0.228)], [0.0210, 0.0130, 0.0056], [0.0230, 0.0140, 0.0058], [0.0230, 0.0140, 0.0058], k=0.012, up=(0, -1, 0), hair=(0.016, 0.0100), b='legF')
    shank(s, (0.0220, 0.046, 0.292), (0.0240, 0.068, 0.166), (0.0240, 0.034, 0.0052), 0.0050, '#26262b', 0.050, toecol='#d8c040', claw='#2a2a24', top=(0.0235, 0.060, 0.240))
    s.pivots(bodyG=G0, body=(0, 0.03, 0.335), neck=(0, -0.100, 0.408), head=(0, -0.106, 0.588), tail=(0, 0.156, 0.296), tail2=(0, 0.156, 0.296))
    finishbird(s, Lh=0.055)
    wht, sh_ = hx('#f8f7f2'), hx('#dfe3e4')
    pl = Plume(s)
    f1 = lambda a, b: (lambda u, v: mix(np.tile(hx(a), (*u.shape, 1)), hx(b) * np.ones((*u.shape, 1)), ss(0.35, 1.0, np.abs(u)) * 0.6 + ss(0.4, 0.0, v) * 0.5))
    pl.tile('rem', f1('#f8f7f2', '#d9dfe2'))
    pl.tile('cov', f1('#faf9f4', '#dbe0e2'), px=(24, 30))
    pl.tile('pl', lambda u, v: np.tile(hx('#fbfaf6'), (*u.shape, 1)) * (0.90 + 0.10 * np.cos(u * 14))[..., None], px=(14, 60))
    W_ = Fold(s, [(0.030, -0.052, 0.376), (0.044, -0.006, 0.358), (0.040, 0.060, 0.330), (0.028, 0.126, 0.302), (0.014, 0.196, 0.276)], [0.004, 0.0085, 0.0090, 0.0065, 0.003], [0.010, 0.026, 0.031, 0.022, 0.006], [0.014, 0.036, 0.035, 0.020, 0.005], k=0.010)
    folded(s, pl, W_, [
        ('pri', 'rem', [(0.50, -0.70, 1.00, -0.60, 0.013), (0.50, -0.10, 0.88, 0.05, 0.015)], 4, 0),
        ('sec', 'rem', [(0.36, -0.64, 0.86, -0.60, 0.017), (0.26, 0.40, 0.80, 0.55, 0.022)], 6, 1),
        ('gc', 'cov', [(0.22, -0.82, 0.48, -0.90, 0.018), (0.14, 0.60, 0.44, 0.72, 0.021)], 6, 2, dict(rows=3)),
        ('mc', 'cov', [(0.10, -0.80, 0.30, -0.88, 0.018), (0.04, 0.60, 0.26, 0.72, 0.020)], 6, 3, dict(rows=3)),
        ('lc', 'cov', [(0.01, -0.60, 0.15, -0.74, 0.016), (0.00, 0.55, 0.13, 0.70, 0.018)], 4, 4, dict(rows=3, lod=1)),
    ], lay=0.0009, base=0.0006)
    spread(s, pl, (0.032, -0.028, 0.382), 0.440, 0.165, (('rem', 'rem'), 'cov', 'cov'), np_=8, ns=9, arm='#f2f1ec')
    rump(s, pl, (0, 0.150, 0.296), -0.32, [('uc1', 'rem', 4, 0.82, 0.062, 0.0170, 0.0200), ('uc2', 'cov', 4, 0.68, 0.024, 0.0190, 0.0210)])
    rect(s, pl, (0, 0.150, 0.296), ('rem',), (0.100, 0.098, 0.094, 0.088), 0.030, 0.050, -0.32, 0.03, rows=3)
    TH = ((0, 1.0), (0.5, 0.7), (1, 0.2))
    h0 = s.frames['head'][1]
    for i, (x, l) in enumerate(((0.0022, 0.150), (0.0036, 0.128))):  # 冠羽
        pl.add('nap', 'pl', h0 + A([x, 0.004, 0.0060 - 0.003 * i]), (0.02 + 0.03 * i, 1, -0.40 - 0.1 * i), (0.1, 0.4, 1), l, 0.0040, 'head', bend=0.36, rows=6, prof=TH, lod=1)
    for i in range(9):  # 蓑羽
        u = i / 8
        tb = s.tubes['trunk']
        p, n = tb.surf(0.28 + 0.10 * (i % 3), 0.15 + 0.55 * u)
        pl.add('aig', 'pl', p + n * 0.008, (0.05 + 0.08 * u, 1, -0.44 - 0.05 * u), n, 0.150 + 0.02 * (i % 3), 0.0085, 'body', bend=-0.10, rows=4, prof=TH, lod=1)
    for i in range(5):  # 前頸飾羽
        pl.add('chest', 'pl', (0.003 + 0.0045 * i, -0.126 + 0.004 * i, 0.424), (0.05 * i, 0.10, -1), (0.2, -1, 0), 0.085 - 0.006 * i, 0.0075, 'neck', bend=0.06, rows=3, prof=TH, lod=1)

    def paint(q):
        a = q.ang('trunk')
        c = q.fill(wht)
        c = mix(c, c * 0 + sh_, ss(1.6, 2.7, a) * 0.7)
        c = mix(c, c * 0 + hx('#a9b0a0'), q.near((0.0070, -0.0520, 0.0020), (0.0060, 0.0085, 0.0040), 3, 'head') * 0.85)  # 眼先裸皮
        return c, q.near((0.0084, -0.0420, 0.0040), (0.010, 0.016, 0.0070), 6, 'head')

    s.paint, s.aok = paint, 0.75
    s.edge = lambda q: (sh_, np.full(q.n, 0.20))
    s.rimk = 0.05
    return s


def fowl(name, cock):
    s = Sculpt(name, scale=1.0 if cock else 0.88, tex=512)
    s.vox, s.tau = 0.0044, 0.015
    s.fine = [((0, 0.026), (-0.240, -0.130), (0.335, 0.435), 0.00115)]
    s.tube('trunk', [(-0.088, 0.302), (-0.052, 0.276), (0.002, 0.256), (0.054, 0.258), (0.094, 0.274), (0.118, 0.290)], [0.042, 0.060, 0.070, 0.063, 0.043, 0.020], [0.040, 0.050, 0.054, 0.052, 0.040, 0.020], [0.048, 0.068, 0.080, 0.074, 0.050, 0.020], k=0.024, hair=(0.026, 0.0175), b=[(0, 'neck'), (0.10, 'body'), (1, 'body')])
    s.tube('neck', [(-0.146, 0.386), (-0.140, 0.356), (-0.122, 0.324), (-0.088, 0.298)], [0.0195, 0.0230, 0.0315, 0.044], [0.0185, 0.0235, 0.0330, 0.046], [0.0205, 0.0260, 0.0370, 0.052], k=0.022, hair=(0.026, 0.0100), b=[(0, 'head'), (0.12, 'head'), (0.42, 'neck'), (0.75, 'neck'), (1, 'body')])
    HP = ((0, -0.146, 0.389), 0.0, 1.0, (0, 0, 0))
    q_ = 1.0 if cock else 0.48
    FC = ((0.0104, -0.0280, 0.0020), (0.0160, 0.0070, 0.0135), (0.15, 1, 0))
    LB = ((0.0068, -0.0350, -0.0190 * (0.7 + 0.5 * q_)), (0.0080, 0.0036, 0.0155 * q_ + 0.0030), (0, 1, 0))

    def wat():  # 紅臉與肉垂
        s.ell(FC[0], FC[1], 0.005, dir=FC[2], b='head')
        s.ell(LB[0], LB[1], 0.004, b='jaw')

    birdhead(s, HP, [(-0.0420, -0.0010), (-0.0350, 0.0022), (-0.0225, 0.0052), (-0.0080, 0.0036), (0.0030, -0.0040)], [0.0086, 0.0128, 0.0166, 0.0172, 0.0156], [0.0078, 0.0112, 0.0138, 0.0140, 0.0126], [0.0084, 0.0118, 0.0150, 0.0165, 0.0160], (0.0122, -0.0270, 0.0050), 0.0054, (0.0100, 0.0056), iris='#d8792a', pr=0.46, ir=0.96, ring='#5a1a14', pre=wat)
    with s.place('head', *HP):
        beak(s, -0.0360, -0.0630, -0.0014, 0.0068, 0.0076, 0.0042, '#c9a552', '#d8bb74', drop=0.0054, hook=0.0022)

        def comb(U, V):
            v = np.clip(V, 0, 1)
            sn = np.sin(2 * np.pi * U)
            tp = (0.010 + 0.022 * np.abs(np.sin(v * np.pi * 3.5 + 0.5)) ** 0.75 * np.sin(np.pi * np.clip(0.12 + 0.80 * v, 0, 1))) * q_
            h = np.where(sn > 0, sn * tp, sn * 0.0060)
            return np.stack([np.cos(2 * np.pi * U) * 0.0034 * np.sin(np.pi * np.clip(0.08 + 0.86 * v, 0, 1)), -0.0480 + 0.0520 * v - 0.004 * sn * q_, 0.0135 + h * np.sin(np.pi * np.clip(0.06 + 0.90 * v, 0, 1)) ** 0.4 - 0.006 * (v - 0.4) ** 2 * 4], -1)

        s.part(comb, 6, 18, lambda P, U, V: mix(np.tile(hx('#c9281e'), (*U.shape, 1)), hx('#8f1a16') * np.ones((*U.shape, 1)), ss(0.5, -0.5, np.sin(2 * np.pi * U)) * 0.6), 'head', px=(20, 44), mir=False, mu=4, mv=8, k=(1, 0.62, 0.5), tag='comb')
    s.tube('legF', [(0.0290, 0.006, 0.222), (0.0320, 0.018, 0.172), (0.0340, 0.032, 0.124)], [0.031, 0.0210, 0.0082], [0.034, 0.0230, 0.0086], [0.035, 0.0230, 0.0086], k=0.018, up=(0, -1, 0), hair=(0.018, 0.0125), b='legF')
    shank(s, (0.0290, 0.010, 0.200), (0.0340, 0.036, 0.112), (0.0340, 0.008, 0.0060), 0.0064, '#b7984a', 0.040, spur=0.015 if cock else None)
    s.pivots(bodyG=G0, body=(0, 0.02, 0.255), neck=(0, -0.092, 0.304), tail=(0, 0.100, 0.282), tail2=(0, 0.100, 0.282))
    finishbird(s, Lh=0.050)
    s.lic = 0.0
    pl = Plume(s)
    tl = lambda a, b, k=0.6: (lambda u, v: mix(np.tile(hx(a), (*u.shape, 1)), hx(b) * np.ones((*u.shape, 1)), ss(0.35, 0.95, np.maximum(np.abs(u), v * 0.9)) * k))
    if cock:
        cols = dict(br='#8c3d1c', gd='#e09a38', gd2='#c4692a', bk='#1f2a2c', gn='#2f6a58')
        pl.tile('pri', tl('#3a2a22', '#8a5a34'))
        pl.tile('sec', tl('#7a3a1c', '#b87034'))
        pl.tile('cov', tl('#20302e', '#3a7a64'), px=(24, 30))
        pl.tile('les', tl('#8a2f18', '#b5522a'), px=(24, 30))
        pl.tile('hk', tl('#c97428', '#f0bc58', 0.8), px=(16, 44))
        pl.tile('sk', tl('#1b2a28', '#3f8a70', 0.75), px=(24, 80))
    else:
        cols = dict(br='#96703f', gd='#b58a4c', gd2='#a87c44', bk='#5a4128', gn='#7a5a34')
        sp2 = lambda u, v: mix(np.tile(hx('#9a7444'), (*u.shape, 1)), hx('#4a3420') * np.ones((*u.shape, 1)), np.exp(-(((np.maximum(np.abs(u) * 0.9, v) - 0.72) / 0.10) ** 2)) * 0.8)
        for n, p in (('pri', (22, 56)), ('sec', (22, 56)), ('cov', (24, 30)), ('les', (24, 30)), ('sk', (24, 60))):
            pl.tile(n, sp2, px=p)
        pl.tile('hk', tl('#8a6434', '#d0a45c', 0.7), px=(16, 44))
    W_ = Fold(s, [(0.040, -0.072, 0.286), (0.054, -0.026, 0.272), (0.056, 0.026, 0.268), (0.046, 0.076, 0.268), (0.030, 0.118, 0.272)], [0.004, 0.010, 0.011, 0.008, 0.004], [0.013, 0.032, 0.036, 0.026, 0.009], [0.016, 0.040, 0.041, 0.026, 0.007], k=0.010)
    folded(s, pl, W_, [
        ('pri', 'pri', [(0.48, -0.72, 1.00, -0.62, 0.015), (0.48, -0.30, 0.90, -0.15, 0.017)], 4, 0),
        ('sec', 'sec', [(0.36, -0.66, 0.84, -0.66, 0.020), (0.28, 0.30, 0.78, 0.46, 0.026)], 6, 1),
        ('gc', 'cov', [(0.24, -0.84, 0.48, -0.92, 0.021), (0.17, 0.52, 0.46, 0.64, 0.024)], 6, 2, dict(rows=3)),
        ('mc', 'les', [(0.12, -0.82, 0.32, -0.90, 0.021), (0.06, 0.50, 0.30, 0.62, 0.024)], 6, 3, dict(rows=3)),
        ('lc', 'les', [(0.01, -0.62, 0.18, -0.78, 0.020), (0.01, 0.48, 0.16, 0.60, 0.022)], 5, 4, dict(rows=3, lod=1)),
    ], lay=0.0010, base=0.0007)
    spread(s, pl, (0.044, -0.042, 0.296), 0.215, 0.120, (('pri', 'sec'), 'cov', 'les'), np_=8, ns=7, arm=cols['gd2'])
    HK = ((0, 0.75), (0.5, 1.0), (1, 0.16))
    tb = s.tubes['neck']
    R = np.random.default_rng(6)
    RW = ((0.05, 0.052), (0.15, 0.060), (0.26, 0.066), (0.38, 0.072), (0.52, 0.078), (0.68, 0.080)) if cock else ((0.08, 0.040), (0.24, 0.044), (0.42, 0.048), (0.62, 0.050))
    for r, (t, l) in enumerate(RW):  # 頸羽，公雞長而尖
        m = 7 if cock else 6
        for j in range(m):
            a = (j + 0.5 * (r % 2)) / (m - 0.5) * 2.45
            t_ = t + 0.035 * ((j * 3) % 4 - 1.5) / 1.5
            p, n = tb.surf(max(0.02, t_), a)
            d = tb.c(min(1, t_ + 0.05)) - tb.c(max(0, t_ - 0.05))
            pl.add(f'hk{r}', 'hk', p + n * 0.0008, nz(d) + n * 0.085, n, l * R.uniform(0.88, 1.12), 0.0135 + 0.006 * t, 'neck' if t < 0.6 else 'body', bend=0.10, rows=3, prof=HK, tone=0.90 + 0.12 * R.random(), lod=1 if r % 2 else 2)
    if cock:
        FN = ((0, 0.60), (0.45, 1.0), (1, 0.10))
        for r, (t0, t1) in enumerate(((0.50, 0.80), (0.60, 0.90), (0.70, 0.985))):  # 鞍羽：細長的金紅羽，從腰往兩側垂
            for i in range(9):
                a = 0.10 + (i + 0.5 * (r % 2)) * 0.165
                lay(s, pl, f'sad{r}', 'hk', (t0 + 0.012 * (i % 2), a), (t1 - 0.03 * a, a + 0.34 + 0.20 * a), 0.0105, off=0.0012 + 0.0004 * r, prof=FN, tone=0.86 + 0.14 * R.random(), lod=1 if i % 2 or r == 1 else 2)
        SK = ((0, 0.55), (0.35, 1.0), (0.80, 0.9), (1, 0.22))
        for i, (l, e, b) in enumerate(((0.290, 1.22, 1.10), (0.262, 1.06, 1.02), (0.232, 0.90, 0.94), (0.204, 0.74, 0.84), (0.176, 0.58, 0.72), (0.150, 0.42, 0.58), (0.126, 0.26, 0.42))):  # 鐮羽：側面看得到羽面
            u = A([0, -math.sin(e), math.cos(e)])
            pl.add('sk', 'sk', (0.0026 + 0.0036 * i, 0.098 - 0.002 * i, 0.292 - 0.0052 * i), (0.06 + 0.045 * i, math.cos(e), math.sin(e)), u, l, 0.040 - 0.0016 * i, 'tail2' if i < 2 else 'tail', bend=b * 0.60, rows=8 if i < 3 else 6, prof=SK, side=(1.0, 0.0, 0.10))
        for i in range(7):  # 小鐮羽：蓋住尾根，弧度和大鐮羽一致
            e = 1.30 - 0.20 * i
            d = A([0.10, math.cos(e), math.sin(e)])
            q = A([0.0075 + 0.0030 * i, 0.098, 0.290 - 0.0050 * i]) + d * (0.100 - 0.004 * i)
            over(s, pl, 'lsk', 'sk', 0.80 + 0.012 * (i % 3), 0.30 + 0.20 * i, q, (1.0, -0.1, 0.25), (0.10, math.cos(e - 0.45), math.sin(e - 0.45)), 0.030, off=0.0024, prof=SK, tone=0.92)
        for i in range(4):  # 主尾羽，直立的一扇
            e = 1.02 - 0.17 * i
            pl.add('mt', 'sk', (0.0012 + 0.0016 * i, 0.098, 0.286 - 0.0040 * i), (0.03 + 0.02 * i, math.cos(e), math.sin(e)), (1.0, 0, 0), 0.165 - 0.010 * i, 0.044, 'tail', bend=0.05, rows=4, tone=0.80)
    else:
        for i in range(6):
            e = 0.66 - 0.05 * i
            pl.add('sk', 'sk', (0.0022 + 0.0036 * i, 0.100, 0.292 - 0.0040 * i), (0.03 + 0.06 * i, math.cos(e), math.sin(e)), (0.75, -0.3, 0.6), 0.108 - 0.006 * i, 0.034, 'tail2' if i < 2 else 'tail', bend=0.05, rows=3, twist=-0.5, lod=1)
        pl.add('skf', 'sk', (0.006, 0.086, 0.276), (0.10, math.cos(0.50), math.sin(0.50)), (1.0, 0, 0.2), 0.122, 0.092, 'tail', prof=((0, 0.75), (0.5, 0.95), (1, 0.72)), rows=5, lo=2)  # 遠看用一片寬的代替整把尾扇
        for r, (t0, L) in enumerate(((0.84, 0.066), (0.72, 0.034))):  # 尾覆羽：從背順到尾扇兩側
            for i in range(5):
                e = 0.68 - 0.10 * i
                d = A([0.10 + 0.03 * i, math.cos(e), math.sin(e)])
                over(s, pl, f'uc{r}', 'sec', t0, 0.18 + 0.28 * i, A([0.0050 + 0.0042 * i, 0.100, 0.293 - 0.0050 * i]) + d * L * (1 - 0.06 * i), (0.55 + 0.15 * i, -0.35, 0.75), d, 0.026, off=0.0016)
    br, gd, gd2, bk = (hx(cols[k]) for k in ('br', 'gd', 'gd2', 'bk'))

    def paint(q):
        x, y, z = q.x, q.y, q.z
        a, t = q.ang('trunk'), q.t('trunk')
        c = q.fill(br)
        n = ss(0.016, -0.004, q.d('neck')) * ss(-0.075, -0.105, y)
        if cock:
            c = mix(c, c * 0 + bk, ss(1.0, 1.5, a) * 0.92)
            c = mix(c, c * 0 + gd2, ss(0.55, 0.8, t) * ss(1.2, 0.7, a) * 0.8)
        else:
            c = mix(c, c * 0 + hx('#c9a46c'), ss(1.5, 2.4, a) * 0.6)
        c = mix(c, c * 0 + gd, n * 0.9)
        X, Y, Z = q.loc('head')
        h = ss(0.010, -0.004, Y)
        c = mix(c, c * 0 + (gd2 if cock else hx('#9a7440')), h * 0.8)
        L = np.stack([X, Y, Z], -1)
        r = np.max([ss(1.20, 1.02, np.linalg.norm((L - c_) @ frame(d_, (0, 0, 1)).T / A(r_), axis=1)) for c_, r_, d_ in (FC, LB)], 0) * ss(0.0025, 0.0050, X)
        c = mix(c, c * 0 + hx('#c62d22'), r)
        return c, np.clip(r, 0, 1)

    s.paint = paint
    s.edge = (lambda q: (hx('#3f8a70'), 0.35 * ss(1.1, 1.6, q.ang('trunk')))) if cock else (lambda q: (hx('#4a3420'), np.full(q.n, 0.55) * ss(-0.10, -0.06, q.y)))
    return s


@sp
def rooster():
    """土雞公雞：金紅頸羽、墨綠鐮尾、單冠、黃腳有距"""
    return fowl('rooster', True)


@sp
def hen():
    """土雞母雞：麻褐、每片羽有深色圈紋、小冠"""
    return fowl('hen', False)


if __name__ == '__main__':
    import mammal

    mammal.main()
