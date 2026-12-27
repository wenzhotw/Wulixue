# 部件、骨頭權重、遮蔽、減面、圖集。所有部件先做高解析度，再依誤差減到三級精細度
import numpy as np, math
from form import *
BONES = ['hip', 'torso', 'head', 'queue', 'armL', 'armR', 'foreL', 'foreR', 'legL', 'legR', 'shinL', 'shinR', 'handL', 'handR', 'fgrL', 'fgrR', 'tipL', 'tipR', 'thmL', 'thmR', 'footL', 'footR', 'skF', 'skB', 'cufL', 'cufR', 'chest', 'tail', 'idxL', 'idxR', 'idtL', 'idtR']
NB = len(BONES); BI = {n: i for i, n in enumerate(BONES)}
def one(b):
    w = np.zeros(NB)
    if isinstance(b, str): w[BI[b]] = 1
    else:
        for k, v in b.items(): w[BI[k]] = v
    return w
def wts(n, **k):
    W = np.zeros((n, NB))
    for b, v in k.items(): W[:, BI[b]] += v
    return W
def gridT(a, b, flip=False):
    I = np.arange(a * b).reshape(a, b); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); return T[:, ::-1] if flip else T
def vnormals(P, T, weld=True):
    """面積加權的頂點法線；位置重合的點（接縫）共用"""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], n)
    if weld:
        _, inv = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); M = np.zeros((inv.max() + 1, 3)); np.add.at(M, inv, N); N = M[inv]
    return nz(N)
class Ch:
    def __init__(s): s.parts = []; s.tiles = {}; s.later = []; s.post = []
    def defer(s, f):
        """衣服都穿好之後才做的東西（帶子、扣子、珠串），f(場景)"""
        s.later.append(f)
    def settle(s):
        sc = Scene([p for p in s.parts if not p.get('limb') and not p.get('loose') and p['W'][:, [BI['head'], BI['queue'], BI['tail']]].sum(1).mean() < .5])      # 手臂、頭與帽子不算，帶子才會貼在衣服上
        n0 = len(s.parts); [f(sc) for f in s.later]; s.later = []
        for p in s.parts[n0:]: p['prop'] = True      # 身上的配件：不把影子畫進布料貼圖（左右袖共用一張，會多出一塊黑）
    def tile(s, name, w, h, paint): s.tiles[name] = dict(w=w, h=h, paint=paint); return name
    def add(s, P, T, uv, tile, W, N=None, mk=0., tag='', imp=1., ml=2, ao=1., tint=None, grp=None):
        P = np.asarray(P, float).reshape(-1, 3); T = np.asarray(T).reshape(-1, 3); uv = np.asarray(uv, float).reshape(-1, 2); a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); T = T[a > 1e-12]
        if N is None: N = vnormals(P, T)
        w = W(P) if callable(W) else np.tile(one(W), (len(P), 1)); p = dict(P=P, N=np.asarray(N, float).reshape(-1, 3), T=T, UV=uv, tile=tile, W=w, MK=np.broadcast_to(np.asarray(mk, float), (len(P),)).copy(), tag=tag, imp=imp, ml=ml, ao=ao, tint=tint, grp=grp); s.parts.append(p); return p
    def surf(s, fn, nu, nv, tile, W, box=(0, 0, 1, 1), us=None, vs=None, out=None, **k):
        """參數曲面。out：朝外判斷用的中心（None 用截面中心，'torus' 用管截面中心）"""
        u = np.linspace(0, 1, nu + 1) if us is None else np.asarray(us, float); v = np.linspace(0, 1, nv + 1) if vs is None else np.asarray(vs, float); U, V = np.meshgrid(u, v, indexing='ij'); P = fn(U, V); T = gridT(len(u), len(v)); n = np.cross(P.reshape(-1, 3)[T[:, 1]] - P.reshape(-1, 3)[T[:, 0]], P.reshape(-1, 3)[T[:, 2]] - P.reshape(-1, 3)[T[:, 0]]); m = P.reshape(-1, 3)[T].mean(1)
        if callable(out): c = out(m)
        elif out is None: c = np.broadcast_to(P.mean(0, keepdims=True), P.shape).reshape(-1, 3)[T].mean(1)
        elif isinstance(out, str): c = np.broadcast_to(P.mean(1, keepdims=True), P.shape).reshape(-1, 3)[T].mean(1)
        else: c = A(out)
        if (n * (m - c)).sum() < 0: T = T[:, ::-1]
        x0, y0, x1, y1 = box; return s.add(P, T, np.stack([x0 + U * (x1 - x0), y0 + V * (y1 - y0)], -1), tile, W, **k)
# ---- 光線：遮蔽、可見度、貼合表面
class Scene:
    def __init__(s, parts):
        from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
        s.V = np.concatenate([p['P'] for p in parts]); o = np.cumsum([0] + [len(p['P']) for p in parts]); s.F = np.concatenate([p['T'] + k for p, k in zip(parts, o)]); s.N = np.concatenate([p['N'] for p in parts]); s.own = np.repeat(np.arange(len(parts)), [len(p['T']) for p in parts]); s.k = 100.; s.s = rs.EmbreeScene(); s.m = TriangleMesh(s.s, (s.V * s.k).astype(np.float32), s.F.astype(np.int32))
    def dist(s, o, d, mx=1e3): return s.s.run((o * s.k).astype(np.float32), d.astype(np.float32), np.full(len(o), mx * s.k, np.float32), query='DISTANCE') / s.k
    def hit(s, o, d): i = s.s.run((o * s.k).astype(np.float32), d.astype(np.float32)); t = s.dist(o, d); return i, t
    def outer(s, p, o=0., c=None):
        """把點推到最外層表面外 o 的位置"""
        p = np.atleast_2d(A(p, float)); q = c if c is not None else np.stack([0 * p[:, 0], 0 * p[:, 0] + .008, np.clip(p[:, 2], .3, 1.10)], 1); d = nz(p - q); far = q + d * .9; i, t = s.hit(far, -d); ok = i >= 0; h = far - d * t[:, None]; n = np.zeros_like(p); n[ok] = nz(s.N[s.F[i[ok]]].sum(1)); n = np.where((n * d).sum(1, keepdims=True) < 0, -n, n); r = np.where(ok[:, None], h + n * o, p); return r, np.where(ok[:, None], n, d)
def hemi(n, seed=0):
    g = (1 + 5 ** .5) / 2; i = np.arange(n); z = 1 - (i + .5) / n; r = np.sqrt(1 - z * z); a = 2 * np.pi * i / g + seed; return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def ao(sc, P, N, rays=32, R=.20, eps=.003, pw=.7):
    """0 是全開、1 是全遮。距離越近遮得越重"""
    D = hemi(rays); cw = D[:, 2] / D[:, 2].sum(); a = nz(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, A([[0, 0, 1.]]), A([[1., 0, 0]])))); b = np.cross(N, a); O = P + N * eps; s = np.zeros(len(P))
    for d, w in zip(D, cw): t = sc.dist(O, a * d[0] + b * d[1] + N * d[2], R); s += w * np.where(t < R * .999, np.clip(1 - t / R, 0, 1) ** pw, 0)
    return s
def visible(sc, P, N, rays=48, eps=.0015):
    """有沒有任何一條光線能逃到外面"""
    D = np.vstack([hemi(rays), hemi(rays // 2, 1.) * [1, 1, -.35]]); a = nz(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, A([[0, 0, 1.]]), A([[1., 0, 0]])))); b = np.cross(N, a); O = P + N * eps; v = np.zeros(len(P), bool)
    for d in nz(D):
        m = ~v
        if not m.any(): break
        t = sc.dist(O[m], a[m] * d[0] + b[m] * d[1] + N[m] * d[2], 3.); v[np.where(m)[0][t > 2.9]] = 1
    return v
def grow(T, v, k=1):
    """可見的點往外多留 k 圈"""
    for _ in range(k): f = v[T].any(1); v = v.copy(); v[T[f].ravel()] = 1
    return v
# ---- 減面
def _mo():
    """meshoptimizer 的 Python 包沒有宣告這個函式的參數型別，自己補上"""
    import ctypes as C; from meshoptimizer import simplifier as m
    f = m.lib.meshopt_simplifyWithAttributes; u, z, fl = C.POINTER(C.c_uint), C.c_size_t, C.POINTER(C.c_float); f.argtypes = [u, u, z, fl, z, z, fl, z, fl, z, C.POINTER(C.c_ubyte), z, C.c_float, C.c_uint, fl]; f.restype = z; return m
def simplify(p, err, nw=.010, tw=.45, prune=False):
    """p：P,N,T 與圖集座標 UV；位置重合、UV 不同的點視為接縫，兩側一起收"""
    import meshoptimizer as mo
    m = _mo(); nw = p.get('nw', nw); P = p['P'].astype(np.float32); T = p['T'].astype(np.uint32)
    if len(T) < 16: return p['T']
    at = np.ascontiguousarray(np.concatenate([p['N'], p['UV']], 1).astype(np.float32)); out = np.zeros(T.size, np.uint32)
    n = m.simplify_with_attributes(out, np.ascontiguousarray(T).ravel(), np.ascontiguousarray(P), at, np.array([nw] * 3 + [tw] * 2, np.float32), index_count=T.size, target_index_count=0, target_error=float(err) / p['imp'], options=mo.SIMPLIFY_ERROR_ABSOLUTE | (mo.SIMPLIFY_PRUNE if prune else 0))
    return out[:n].reshape(-1, 3).astype(np.int64)
def groups(parts, far=False):
    """同一組的部件併成一個網格（衣身、袖、布邊要一起減面才不會裂開）。far：有遠級專用的位置、面、圖集座標就用"""
    q_ = lambda p, a: p.get(a + '2', p[a]) if far else p[a]
    G = {}
    for i, p in enumerate(parts): G.setdefault(p['grp'] or i, []).append(p)
    R = []
    for ps in G.values():
        o = np.cumsum([0] + [len(p['P']) for p in ps]); C = lambda k: np.concatenate([p[k] for p in ps]); n = [len(p['P']) for p in ps]
        R.append(dict(P=np.round(np.concatenate([q_(p, 'P') for p in ps]), 6) + 0., N=C('N'), UV=np.concatenate([q_(p, 'UA') for p in ps]), T=np.concatenate([q_(p, 'T') + k for p, k in zip(ps, o)]), W=C('W'), MK=C('MK'), AO=np.concatenate([np.broadcast_to(np.asarray(p['ao'](p['P0'] if 'P0' in p else p['P']) if callable(p['ao']) else p['ao'], float), (m,)) for p, m in zip(ps, n)]), TI=np.concatenate([np.ones((m, 3)) if p['tint'] is None else (p['tint'](p['P']) if callable(p['tint']) else np.broadcast_to(p['tint'], (m, 3))) for p, m in zip(ps, n)]), imp=max(p['imp'] for p in ps), nw=max(p.get('nw', .010) for p in ps), tag=ps[0]['tag']))
    return R
FAR = dict(ear=.4, hair=.7, metal=.4, hand=.75)      # 遠級看不清楚的東西少分一點面，留給衣服的輪廓
def sink(ch, sc, near=.06, gap=.045):
    """遠級的減面誤差有兩三公分：被外層蓋住的褲子、內衣和手腳先往裡收（P2），蓋得深的手腳整段不畫（T2），才不會穿出來變成雜色"""
    from scipy.ndimage import gaussian_filter
    ids = {}; g = A([ids.setdefault(p['grp'] or i, len(ids)) for i, p in enumerate(ch.parts)]); cl = A([p['tag'] == 'cloth' and not p.get('prop') for p in ch.parts]); V, F = sc.V, sc.F; FN = nz(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
    for i, p in enumerate(ch.parts):
        if p['ml'] < 2 or p['tag'] not in ('cloth', 'skin') or p.get('prop'): continue
        P, N, T = p['P0'], p['N0'], p['T0']
        if p.get('grid'): G = P.reshape(*p['grid'][1], 3); N = vnormals(np.stack([gaussian_filter(G[..., q], 3, mode='nearest') for q in range(3)], -1).reshape(-1, 3), T)
        # 只算同方向的外層：布邊的背面朝裡，會打到底下那件，不能當成被蓋住
        j, t = sc.hit(P + N * .002, N); j0 = np.maximum(j, 0); k = sc.own[j0]; cov = (j >= 0) & (t < near) & cl[k] & (g[k] != g[i]) & ((FN[j0] * N).sum(1) > .2)
        if not cov.any(): continue
        c = np.bincount(T.ravel(), minlength=len(P)) * 2 + 1e-9; avg = lambda d: .4 * d + .6 * sum(np.bincount(T[:, a], d[T[:, b]], len(P)) for a in range(3) for b in range(3) if a != b) / c
        d = np.where(cov, np.clip(gap - t, 0, .035 if p['tag'] == 'cloth' else .020), 0.)
        for _ in range(4): d = avg(d)
        p['P2'] = P - N * d[:, None]
        if p['tag'] == 'skin':
            m = cov * 1.
            for _ in range(6): m = avg(m)
            p['T2'] = p['T'][~(m[p['T']] > 1 - 1e-6).all(1)]
def lod(parts, budget, lv, lo=1e-5, hi=.06, it=13, **k):
    """二分搜尋誤差門檻，讓總面數落在預算內"""
    ps = groups([p for p in parts if p['ml'] >= lv], lv == 2); best = None
    if lv == 2: [q.update(imp=q['imp'] * FAR.get(q['tag'], 1.)) for q in ps]
    for _ in range(it):
        e = math.sqrt(lo * hi); Ts = [simplify(p, e, **k) for p in ps]; n = sum(len(t) for t in Ts)
        if n > budget: lo = e
        else: hi = e; best = (Ts, e, n)
    return ps, best or (Ts, e, n)
# ---- 圖集：貨架式排列
def pack_tiles(tiles, S=1024, pad=3):
    it = sorted(tiles.items(), key=lambda t: -t[1]['h'])
    def tryk(k):
        x = y = sh = 0; R = {}
        for n, t in it:
            w, h = max(8, int(round(t['w'] * k))) + pad * 2, max(8, int(round(t['h'] * k))) + pad * 2
            if w > S: return None
            if x + w > S: x = 0; y += sh; sh = 0
            if y + h > S: return None
            R[n] = (x + pad, y + pad, x + w - pad, y + h - pad); x += w; sh = max(sh, h)
        return R
    lo, hi = .1, 4.
    for _ in range(24):
        m = (lo + hi) / 2
        if tryk(m): lo = m
        else: hi = m
    return tryk(lo), lo
class Ctx:
    """畫貼圖時需要的整體資訊：每片衣服的細部遮蔽"""
    def __init__(s, ch, sc): s.ch = ch; s.sc = sc; s.c = {}
    def ao(s, name, shape, R=.075, rays=24):
        if name not in s.c:
            p = next((p for p in s.ch.parts if p.get('grid', (0,))[0] == name), None); s.c[name] = np.zeros(shape) if p is None else ao(s.sc, p['P0'], p['N0'], rays, R).reshape(shape)
        return s.c[name]
def pit(ch, P, mk):
    """腋下布料的遮蔽減輕：那是張開手臂時算的，手放下來會變成一大塊紫黑"""
    if not hasattr(ch, 'J'): return 1.
    d = np.min([np.linalg.norm((P - ch.J['sh' + s] + A([0, 0, .095])) * A([1.1, .75, .85]), axis=1) for s in 'LR'], 0); return 1 - .78 * np.exp(-(d / .105) ** 2) * (mk < .1)
def finish(ch, budgets=(11600, 3850, 1150), S=1024, verbose=True, rays=48, cull=True, aok=1.):
    """高解析度部件 → 三級精細度＋圖集。回傳 [dict(P,N,UV,T,W,MK,C)]*3, 貼圖"""
    import time; t0 = time.time(); sc = Scene(ch.parts); ch.sc = sc
    for p in ch.parts: p['P0'], p['N0'], p['T0'] = p['P'], p['N'], p['T']
    if cull:
        for p in ch.parts:
            v = visible(sc, p['P'], p['N'], rays)
            if p['tag'] == 'cloth' and not v.all(): m = ~v; v[m] = visible(sc, p['P'][m], -p['N'][m], 24)
            if p['tag'] == 'cloth' and hasattr(ch, 'J'):
                for sd in 'LR': v |= np.linalg.norm((p['P'] - ch.J['sh' + sd] + A([0, 0, .055])) * A([1, .8, 1]), axis=1) < .150      # 腋下的皺褶平時藏著，手一動就會露出來
            v = grow(p['T'], v, 2); p['T'] = p['T'][v[p['T']].all(1)]
    sink(ch, sc); t1 = time.time(); R = []; ctx = Ctx(ch, Scene([p for p in ch.parts if not p.get('prop') and not p.get('loose')])); rect, k = pack_tiles(ch.tiles, S)
    for p in ch.parts: x0, y0, x1, y1 = rect[p['tile']]; p['UA'] = (np.clip(p['UV'], 0, 1) * [x1 - x0, y1 - y0] + [x0, y0]) / S
    for p in ch.parts:
        if p.get('tile2'): x0, y0, x1, y1 = rect[p['tile2']]; p['UA2'] = (np.clip(p['UV'], 0, 1) * [x1 - x0, y1 - y0] + [x0, y0]) / S      # 遠級換用畫好五官的小圖
    for lv, bud in enumerate(budgets):
        ps, (Ts, e, n) = lod(ch.parts, bud, lv, prune=lv == 2); out = {q: [] for q in ('P', 'N', 'UV', 'W', 'MK', 'T', 'AO', 'TI')}; o = 0; cnt = {}
        for p, T in zip(ps, Ts):
            if not len(T): continue
            u, inv = np.unique(T, return_inverse=True); [out[q].append(p[q][u]) for q in ('P', 'N', 'UV', 'W', 'MK', 'AO', 'TI')]; out['T'].append(inv.reshape(-1, 3) + o); o += len(u); g = p['tag']; cnt[g] = cnt.get(g, 0) + len(T)
        L = {q: np.concatenate(v) for q, v in out.items()}; a = np.clip(ao(sc, L['P'], L['N'], 32 if lv == 0 else 20, .20) * L['AO'] * aok, 0, 1); a = a * pit(ch, L['P'], L['MK']); mk = L['MK'][:, None]
        # 遮蔽染色：皮膚偏暖、布偏冷，頭髮居中
        c = np.stack([1 - a * .62, 1 - a * .70, 1 - a * .54], 1); cs = np.stack([1 - a * .40, 1 - a * .66, 1 - a * .66], 1); L['C'] = np.clip(np.where(mk > .9, cs, c) * L['TI'], 0, 1); R.append(L)
        if verbose: print(f'  LOD{lv} {len(L["T"])}三角 {len(L["P"])}點 誤差{e * 1000:.2f}mm', cnt)
    t2 = time.time(); tex = np.full((S, S, 3), .5)
    for n, t in ch.tiles.items():
        x0, y0, x1, y1 = rect[n]; im = np.clip(t['paint'](x1 - x0, y1 - y0, ctx), 0, 1); im = np.pad(im, ((3, 3), (3, 3), (0, 0)), 'edge'); tex[y0 - 3:y1 + 3, x0 - 3:x1 + 3] = im
    if verbose: print(f'  裁切{t1 - t0:.1f}s 減面{t2 - t1:.1f}s 貼圖{time.time() - t2:.1f}s 圖集倍率{k:.2f} 高解析點數{len(sc.V)}')
    return R, tex, rect
