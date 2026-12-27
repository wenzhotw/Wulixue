# 把雕好的形體做成遊戲用的模型：三級精細度、貼圖座標、手繪貼圖、毛束、骨頭權重
from sculpt import *
from unwrap import unwrap
import packer
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation


LID = 1.16  # 眼皮平時縮在眼球裡，lid 骨放大這個倍率就蓋上


# ---- 參數曲面零件（耳、角、爪、羽、眼球）：貼圖各占一塊矩形，三級精細度共用
def part(s, fn, nu, nv, col, bone, mir=True, minlod=2, px=(24, 24), gloss=0.0, closed=True, vs=None, us=None, mu=4, mv=2, k=(1, 0.62, 0.38), ao=0.0, tag='part', tint=1.0, nfn=None, flip=False):
    if s.fr is not None:
        g, fr = fn, s.fr

        def fn(U, V):
            R, o, q, c = fr
            return o + ((g(U, V) - c) * q) @ R.T

        if nfn:
            h = nfn
            nfn = lambda U, V, P: h(U, V, P) @ fr[0].T
    s.parts.append(dict(fn=fn, nu=nu, nv=nv, col=col, bone=bone, mir=mir, minlod=minlod, px=px, gloss=gloss, closed=closed, vs=vs, us=us, mu=mu, mv=mv, k=k, ao=ao, tag=tag, tint=tint, nfn=nfn, flip=flip, tile=None))
    return s.parts[-1]


def like(s, p, fn, **k):
    """和 p 共用同一塊貼圖的另一個零件（成排的爪、羽片）"""
    q = part(s, fn, k.pop('nu', p['nu']), k.pop('nv', p['nv']), p['col'], k.pop('bone', p['bone']), **{**{a: p[a] for a in ('mir', 'minlod', 'px', 'gloss', 'closed', 'vs', 'us', 'mu', 'mv', 'k', 'ao', 'tag', 'tint', 'nfn', 'flip')}, **k})
    q['tile'] = p
    return q


Sculpt.part, Sculpt.like = part, like


def eyeloc(e, P):
    """眼睛的局部座標（以眼球半徑為 1）與眼裂函數，正值在眼裂內"""
    v = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - e['C']) / e['r']
    a0, b0 = v @ e['f'], v @ e['u']
    c, s_ = math.cos(e['tilt']), math.sin(e['tilt'])
    a, b = a0 * c + b0 * s_, b0 * c - a0 * s_
    u = 1 - (a / e['wd']) ** 2
    h = np.where(u > 0, np.abs(u) ** 0.62, u * 1.2)
    return a, b, v @ e['o'], np.linalg.norm(v, axis=1), np.minimum(e['hu'] * h - b, b + e['hl'] * h)


def eyeball(s, e):
    """眼球：瞳孔、虹膜、上眼瞼的影子、天光與高光"""
    I, dark = hx(e['iris']), hx('#120c0b')
    wh = hx(e['white']) if e['white'] else hx('#2b1d17')
    C, o, f, u, r = e['C'], e['o'], e['f'], e['u'], e['r']

    def fn(U, V):
        th, ph = 2 * np.pi * U, V * 1.52
        d = o * np.cos(ph)[..., None] + (f * np.cos(th)[..., None] + u * np.sin(th)[..., None]) * np.sin(ph)[..., None]
        return C + d * r

    def col(sx):
        def g(P, U, V):
            x, z = np.cos(2 * np.pi * U) * V * 1.52, np.sin(2 * np.pi * U) * V * 1.52
            a = V * 1.52 / (1.02 * e['ir'])
            c = np.tile(wh, (*U.shape, 1))
            ray = 0.5 + 0.5 * np.sin(U * 2 * np.pi * 23 + 2 * np.sin(U * 2 * np.pi * 5))
            ir = I * (0.86 + 0.24 * ray * ss(0.35, 0.9, a) + 0.75 * ss(0.15, -0.75, z))[..., None]
            ir = mix(ir, ir * 0.38, ss(0.84, 1.0, a))
            c = mix(c, ir, ss(1.06, 0.98, a))
            k = e['pr']
            p = a / k if e['pupil'] == 'round' else np.hypot(x * (2.6 if e['pupil'] == 'v' else 0.72), z * (0.72 if e['pupil'] == 'v' else 1.65)) / (1.02 * e['ir'] * k)
            c = mix(c, c * 0 + dark, ss(1.10, 0.92, p))
            c = c + (hx('#8fb0cc') * 0.30) * (ss(-0.1, 0.75, z) * ss(1.25, 0.8, np.hypot(x, z)) * 0.45)[..., None]  # 天光
            c = c * (1 - 0.62 * ss(e['hu'] * 0.45, e['hu'] * 1.05, z + 0.12 * x * x))[..., None]  # 上眼瞼的影子
            h = np.hypot((x * sx - 0.24) / 1.1, (z - 0.30) / 0.92)
            c = mix(c, c * 0 + 1.0, ss(0.215, 0.150, h) * e['spec'])
            return mix(c, c * 0 + hx('#dfeaf4'), (ss(0.13, 0.05, np.hypot(x * sx + 0.30, z + 0.34)) * 0.75) * e['spec'])

        return g

    side = C[0] > 1e-6
    k = dict(mir=False, px=(44, 40), gloss=1.0, mu=6, mv=2, tag='eye', vs=A([0, 0.24, 0.48, 0.74, 1.0]))
    s.part(fn, 14, 4, col(1), 'head', **k)
    if side:
        s.part(lambda U, V: fn(U, V) * [-1, 1, 1], 14, 4, col(-1), 'head', **k)
    # 閉眼用的眼皮，平時縮在眼球裡面，由 lid 骨放大蓋上
    if e['lid'] is not False:
        lc = hx(e['lid']) if e['lid'] else None

        def lf(U, V):
            x, z = (U - 0.5) * 2 * e['wd'] * 1.12, -e['hl'] * 1.15 + V * (e['hu'] + e['hl']) * 1.18
            g = np.minimum(1, 0.95 / np.maximum(np.hypot(x, z), 1e-6))
            x, z = x * g, z * g
            w = np.sqrt(1 - x * x - z * z)
            ct, st = math.cos(-e['tilt']), math.sin(-e['tilt'])
            O = s.piv.get('lid', C * [0, 1, 1])
            return O + (C + (f * (x * ct + z * st)[..., None] + u * (z * ct - x * st)[..., None] + o * w[..., None]) * r * 1.045 - O) / LID

        def lcol(P, U, V):
            q = Pt(s, P.reshape(-1, 3), np.tile(o, (U.size, 1)))
            c = np.tile(lc, (*U.shape, 1)) if lc is not None else (lambda k: k[0] if isinstance(k, tuple) else k)(s.paint(Pt(s, np.tile(C + u * r * 1.35 + o * r * 0.55, (U.size, 1)), q.N))).reshape(*U.shape, 3)
            x = (U - 0.5) * 2
            ln = 0.20 + 0.16 * x * x
            c = c * (0.80 + 0.22 * ss(0.95, 0.4, V))[..., None]
            return mix(c, c * 0 + hx(e['rim']), ss(0.085, 0.045, np.abs(V - ln)) * ss(1.02, 0.9, np.abs(x)))

        s.part(lf, 6, 4, lcol, 'lid', mir=side, px=(30, 26), minlod=1, closed=False, mu=4, mv=3, tag='lid')


def ao(s, P, N, R):
    """往法線方向走幾步，看表面有沒有擋在旁邊"""
    a = np.zeros(len(P))
    for h, w in ((0.06, 0.30), (0.17, 0.30), (0.42, 0.24), (1.0, 0.16)):
        a += w * np.clip(1 - s.sdf(P + N * (h * R)) / (h * R), 0, 1)
    return np.clip(a, 0, 1)


def seeds(s):
    """在表面撒下筆觸的起點，密度依筆觸大小調整"""
    P, T, N = s.H
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    cen = (a + b + c) / 3
    fn = nz(N[T].sum(1))
    _, L, W = s.flow(cen, fn)
    dn = s.cover / (L * W * 0.62) * ar
    R = np.random.default_rng(11)
    n = int(dn.sum())
    if n > 60000:
        dn *= 60000 / n
        n = 60000
    f = R.choice(len(T), n, p=dn / dn.sum())
    u, v = R.random(n), R.random(n)
    m = u + v > 1
    u[m], v[m] = 1 - u[m], 1 - v[m]
    p = a[f] + (b[f] - a[f]) * u[:, None] + (c[f] - a[f]) * v[:, None]
    nn = nz(N[T[f, 0]] * (1 - u - v)[:, None] + N[T[f, 1]] * u[:, None] + N[T[f, 2]] * v[:, None])
    d, L, W = s.flow(p, nn)
    j = R.normal(0, 0.16 if s.mode == 0 else 0.05, n)
    bt = np.cross(nn, d)
    d = nz(d + bt * j[:, None])
    bt = np.cross(nn, d)
    L, W = L * R.uniform(0.72, 1.3, n), W * R.uniform(0.75, 1.3, n)
    q = Pt(s, *s.snap(p + d * (L * 0.5)[:, None], 1))
    c = s.paint(q)
    c = c[0] if isinstance(c, tuple) else c
    # 前面的毛蓋住後面的毛根
    along = np.zeros(n)
    for t in s.tubes.values():
        if t.flow:
            k = s.coords(t.name, p)
            along += np.exp(-np.maximum(k[:, 4], 0) / s.tau) * k[:, 0] * t.len * np.sign(t.flow)
    order = -along / (np.median(L) + 1e-9) + R.normal(0, 0.55 if s.mode == 0 else 0.12, n)
    G = np.zeros((n, 20), F)
    G[:, 0:3], G[:, 3:6], G[:, 6:9], G[:, 9:12] = p, d, bt, nn
    G[:, 12], G[:, 13], G[:, 14], G[:, 15] = L, W, R.normal(0, 0.05, n), order
    G[:, 16:19] = c * (1 + R.normal(0, 0.022, (n, 3)))
    G[:, 19] = 1 + R.normal(0, 0.050, n)
    if s.fleck:
        m = R.random(n) < s.fleck[0]
        G[m, 19] *= 1 + s.fleck[1] * R.uniform(0.5, 1.2, m.sum())
    for col, pr, amt, *wh in s.mixin:  # 夾雜別色的毛（麻灰、簑衣感）
        w = np.clip(wh[0](q), 0, 1) if wh else 1.0
        m = R.random(n) < pr * w
        G[m, 16:19] += (hx(col) - G[m, 16:19]) * (amt * R.uniform(0.6, 1.0, m.sum()))[:, None]
    s.G, s.GT = np.ascontiguousarray(G), cKDTree(p + d * (L * 0.42)[:, None])


def skin(s, P, N, blk=None, size=1.0):
    """毛皮上色：底色、筆觸、細毛、環境遮蔽、眼線"""
    q = Pt(s, P, N)
    b = s.paint(q)
    b, bare = b if isinstance(b, tuple) else (b, np.zeros(len(P)))
    b = np.clip(b, 0, 1.2)
    c = b
    if s.fur > 0:
        f, L, W = s.flow(P, N)
        k = 26
        if blk is None:
            _, idx = s.GT.query(P, k)
        else:
            _, first, inv = np.unique(blk, return_index=True, return_inverse=True)
            _, i0 = s.GT.query(P[first], k)
            idx = i0[inv]
        o = np.empty((len(P), 5), F)
        K.strokes(ptr(c32(P)), ptr(c32(N)), len(P), ptr(idx.astype(np.int32)), k, ptr(s.G), s.mode, ctypes.c_float(s.lic), ptr(o))
        hit = o[:, 3] >= 0
        m = s.fur * (1 - bare) * hit
        c = mix(c, o[:, :3], m * 0.88)
        if s.mode:  # 羽片：羽軸與外緣
            e = ss(0.80, 1.0, np.maximum(o[:, 4], o[:, 3]))
            if s.edge:
                ec, ew = s.edge(q)
                c = mix(c, c * 0 + ec, ss(0.55, 0.9, np.maximum(o[:, 4], o[:, 3])) * ew * m)
            c = c * (1 - s.rimk * e * m)[:, None]
            c = c * (1 + 0.10 * np.exp(-((o[:, 4] / 0.10) ** 2)) * m)[:, None]
    a = ao(s, P, N, size * 0.11) * s.aok
    c = c * (1 - np.clip(a, 0, 1)[:, None] * A([0.60, 0.68, 0.62]))
    for e in s.eyes:
        _, _, _, r, g = eyeloc(e, P)
        w = e['rimw']
        c = mix(c, c * 0 + hx(e['rim']), ss(-w, -w * 0.45, g) * ss(1.62, 1.30, r))
    return np.clip(c, 0, 1)


# 各級的三角形總數（皮、零件、羽毛、毛束全部加起來）；常在鏡頭前的主角多給一些
GOAL = dict(A=(5600, 1950, 620), B=(4600, 1700, 560), C=(3900, 1500, 500))
RANK = dict(A='jingqiang jiali suodu mengli zhangwu sika macaque lanxin dog dog_y', C='buffalo pig rooster hen dengying')


def goal(s):
    r = next((k for k, v in RANK.items() if s.name in v.split()), 'B')
    return s.goal or GOAL[r]


def extras(s, lod):
    """皮以外的零件會用掉多少三角形"""
    n = 0
    for p in s.parts:
        if lod > p['minlod'] or p.get('skip'):
            continue
        k = p['k'][lod]
        a = max(p['mu'], round(p['nu'] * k)) if p['us'] is None else len(p['us']) - 1
        v = p['vs'] if lod == 0 or p['vs'] is None else p['vs'][[0, -2, -1]] if p['tag'] == 'eye' else p['vs']
        b = max(p['mv'], round(p['nv'] * k)) if v is None else len(v) - 1 if k >= 1 or len(v) < 4 else max(3, round(len(v) * max(k, 0.5))) - 1
        n += a * b * 2 * (2 if p['mir'] else 1)
    if lod < 2:
        n += sum(int(t['n'] * (1 if lod == 0 else t.get('lod1', 0.10)) / 2) * 10 for t in s.tufts)
    if s.extra:
        for p in s.parts:
            p.setdefault('rect', np.zeros((4, 2)))
        n += sum(len(q['T']) for q in s.extra(None, lod))
    return n


def assemble(s, draft=False):
    """回傳 {lods, tex, piv, …}"""
    s.high()
    size = float(np.ptp(s.H[0], axis=0).max())
    s.size = size
    for f in s.after:
        f()
    if s.fur > 0:
        seeds(s)
    for e in s.eyes:
        eyeball(s, e)
    tx = s.tex if not draft else min(512, s.tex)
    meshes, groups = [], []
    for lod, g in enumerate(goal(s)):
        n = max(g - extras(s, lod), int(g * (0.40, 0.52, 0.56)[lod]))  # 皮至少要有這麼多，不然遠看會塌
        q = s if lod < 2 else s.coarse()
        P, T, N = q.reduce(n if s.single else n // 2, reg=(0.004, 0.006, 0.01)[lod], wk=(1, 0.25, 0.05)[lod], lw=(0, 12, 60)[lod])
        cen = P[T].mean(1)
        k = np.ones(len(T)) if s.texk is None else s.texk(np.c_[np.abs(cen[:, 0]), cen[:, 1:]])
        i, f, uv, _ = unwrap(s, P, T, N, k * (1.0, 0.50, 0.30)[lod])
        meshes.append((P, T, N))
        groups.append((lod, i, f, uv))
    tiles = [p for p in s.parts if p['tile'] is None]
    charts, own = [], []
    for g, (lod, i, f, uv) in enumerate(groups):
        l = packer.islands(f, len(uv))
        for q in np.unique(l):
            m = np.where(l == q)[0]
            r = np.full(len(uv), -1)
            r[m] = np.arange(len(m))
            charts.append((uv[m], r[f[(l[f[:, 0]] == q)]]))
            own.append((g, m))
    pos, rects, _ = packer.pack(charts, [(p['px'][0] * tx / 512, p['px'][1] * tx / 512) for p in tiles], tx)
    for (g, m), q in zip(own, pos):
        groups[g][3][m] = q
    s.use = packer.pack.use
    # ---- 烘貼圖
    S2 = 2
    W = tx * S2
    im, mk = np.zeros((W * W, 3), F), np.zeros(W * W, bool)
    out = [[] for _ in meshes]
    for lod, i, T, uv in groups:
        P, N = meshes[lod][0][i], meshes[lod][2][i]
        ids = np.full(W * W, -1, np.int32)
        K.raster(ptr(c32(uv * W)), ptr(np.ascontiguousarray(T)), len(T), W, W, ptr(ids))
        px = np.where(ids >= 0)[0]
        t = T[ids[px]]
        x, y = px % W + 0.5, px // W + 0.5
        a, b, c = (uv[t[:, j]] * W for j in range(3))
        d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        u = ((b[:, 0] - x) * (c[:, 1] - y) - (b[:, 1] - y) * (c[:, 0] - x)) / d
        v = ((c[:, 0] - x) * (a[:, 1] - y) - (c[:, 1] - y) * (a[:, 0] - x)) / d
        u, v = np.nan_to_num(np.clip(u, -0.05, 1.05), nan=0.33), np.nan_to_num(np.clip(v, -0.05, 1.05), nan=0.33)
        w = 1 - u - v
        Q = P[t[:, 0]] * u[:, None] + P[t[:, 1]] * v[:, None] + P[t[:, 2]] * w[:, None]
        for j in range(0, len(px), 400000):
            z = slice(j, j + 400000)
            q, n = s.snap(Q[z], 2, s.vox * 4)
            blk = (px[z] % W) // 2 + (px[z] // W // 2) * W
            im[px[z]] = skin(s, q, n, blk, size)
        mk[px] = True
        out[lod].append(dict(P=P, N=N, UV=uv, T=T, W=None, C=np.ones((len(P), 4)), mir=True, skin=True))
    for j, p in enumerate(tiles):
        r = p['rect'] = rects[j]
        ax, ay = r[1] - r[0], r[3] - r[0]
        lo, hi = np.floor(r.min(0) * W).astype(int), np.ceil(r.max(0) * W).astype(int)
        X, Y = np.meshgrid(np.arange(max(0, lo[0] - 2), min(W, hi[0] + 2)), np.arange(max(0, lo[1] - 2), min(W, hi[1] + 2)))
        dl = np.stack([(X + 0.5) / W - r[0, 0], (Y + 0.5) / W - r[0, 1]], -1)
        U, V = dl @ ax / (ax @ ax), dl @ ay / (ay @ ay)
        Uc, Vc = np.clip(U, 0, 1), np.clip(V, 0, 1)
        P = p['fn'](Uc, Vc)
        c = p['col'](P, Uc, Vc)
        if not np.isfinite(c).all():
            raise ValueError(f'{s.name} 的 {p["tag"]} 貼圖有壞值')
        c = np.clip(c, 0, 1)
        ins = (U > -0.05) & (U < 1.05) & (V > -0.05) & (V < 1.05)
        im[(Y * W + X)[ins]] = c[ins]
        mk[(Y * W + X)[ins]] = True
    im, mk = im.reshape(W, W, 3), mk.reshape(W, W)
    # 縮小時只平均有顏色的格子，再往外補邊
    m = mk.astype(F).reshape(tx, S2, tx, S2).sum((1, 3))
    im = (im * mk[..., None]).reshape(tx, S2, tx, S2, 3).sum((1, 3)) / np.maximum(m, 1)[..., None]
    _, lb = cv2.distanceTransformWithLabels((m == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.where(m > 0)
    lut = np.zeros((lb.max() + 1, 2), int)
    lut[lb[ys, xs]] = np.c_[ys, xs]
    q = lut[lb]
    im = im[q[..., 0], q[..., 1]]
    # ---- 頂點：權重、色調、鏡射
    lods = []
    for lod, L in enumerate(out):
        L = [finish(s, p) for p in L]
        if s.tufts and lod < 2:
            L += tufts(s, L, lod)
        for p in s.parts:
            if lod > p['minlod'] or p.get('skip'):
                continue
            L.append(surf(s, p, lod))
        if s.extra:
            L += s.extra(L, lod)
        lods.append(join(L))
    piv = {n: s.piv.get(n, s.piv.get('body', A([0, 0, 0.0]))) for n in BONES}
    allP = np.concatenate([p for p in (lods[0]['P'],)])
    return dict(name=s.name, lods=lods, tex=(np.clip(im, 0, 1) * 255).round().astype(np.uint8), piv=piv, scale=s.scale, h=float(allP[:, 2].max()), len=float(np.ptp(s.H[0][:, 1])), size=size)


def tone(s, P, N):
    """頂點色：左右不同的淡淡色差，免得鏡射看起來太工整"""
    a = 0.955 + 0.030 * n3(P, 5.5 / s.size, 2) + 0.012 * n3(P, 17 / s.size, 0)
    c = np.stack([a, a, a], -1)
    if s.tint:
        c = c * s.tint(P, N)
    return np.clip(c, 0, 1)


def finish(s, p):
    P, N = p['P'], p['N']
    W = s.bones(P)
    z = np.abs(P[:, 0]) < 1e-6
    W[z] = (W[z] + W[z][:, SWAP]) / 2
    g = np.clip(s.gloss(Pt(s, P, N)), 0, 1) if s.gloss else np.zeros(len(P))
    R = P * [-1, 1, 1]
    C = np.c_[tone(s, P, N), 1 - g]
    if s.single:  # 只有單邊的零件（龍足），移回原位
        return dict(P=P - s.shift, N=N, UV=p['UV'], W=W, C=C, T=p['T'], half=(P, N, p['UV'], p['T']))
    Cr = np.c_[tone(s, R, N), 1 - g]
    Cr[z] = C[z]
    return dict(
        P=np.r_[P, R],
        N=np.r_[N, N * [-1, 1, 1]],
        UV=np.r_[p['UV'], p['UV']],
        W=np.r_[W, W[:, SWAP]],
        C=np.r_[C, Cr],
        T=np.r_[p['T'], p['T'][:, ::-1] + len(P)],
        half=(P, N, p['UV'], p['T']),
    )


def surf(s, p, lod):
    """參數曲面取樣（法線與補尖沿用 folk/geo.py）"""
    ch = geo.Ch(p['k'][lod], 0)
    U = (0, 0, 1024, 1024)
    ch.surf(p['fn'], p['nu'], p['nv'], U, lambda q: np.zeros((len(q), 1)), closed=p['closed'], vs=p['vs'] if lod == 0 or p['vs'] is None else p['vs'][[0, -2, -1]] if p['tag'] == 'eye' else p['vs'], us=p['us'], mu=p['mu'], mv=p['mv'], nfn=p['nfn'])
    q = ch.parts[0]
    P, N, T, at = q['P'], q['N'], q['T'].astype(np.int32), q['UV']
    if p['flip']:
        N, T = -N, T[:, ::-1]
    r = (p['tile'] or p)['rect']
    UV = r[0] + at[:, :1] * (r[1] - r[0]) + at[:, 1:] * (r[3] - r[0])
    b = p['bone']
    W = b(P) if callable(b) else one(b if not isinstance(b, str) or b in BI else b + 'L', len(P))
    t = p['tint'](P, at) if callable(p['tint']) else np.full(len(P), p['tint'])
    C = np.c_[np.stack([t] * 3, -1), np.full(len(P), 1 - p['gloss'])]
    if p['ao']:
        C[:, :3] *= (1 - p['ao'] * np.clip(1 - s.sdf(P + N * s.size * 0.02) / (s.size * 0.02), 0, 1))[:, None]
    o = dict(P=P if not s.single else P - s.shift, N=N, UV=UV, W=W, C=C, T=T)
    if p['mir']:
        n = len(P)
        o = dict(P=np.r_[P, P * [-1, 1, 1]], N=np.r_[N, N * [-1, 1, 1]], UV=np.r_[UV, UV], W=np.r_[W, W[:, SWAP]], C=np.r_[C, C], T=np.r_[T, T[:, ::-1] + n])
    return o


def tufts(s, L, lod):
    """蓬出輪廓的毛束：四個三角形一撮，貼圖座標借用底下的皮"""
    R = np.random.default_rng(7 + lod)
    P = np.concatenate([p['half'][0] for p in L])
    uv = np.concatenate([p['half'][2] for p in L])
    o = 0
    T = []
    for p in L:
        T.append(p['half'][3] + o)
        o += len(p['half'][0])
    T = np.concatenate(T)
    e = np.r_[T[:, [0, 1]], T[:, [1, 2]]]
    _, isl = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P),) * 2), directed=False)
    ch = isl[T[:, 0]]
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    f = R.choice(len(T), 60000, p=ar / ar.sum())
    u, v = R.random(len(f)), R.random(len(f))
    m = u + v > 1
    u[m], v[m] = 1 - u[m], 1 - v[m]
    u, v = u[:, None], v[:, None]
    Q = a[f] + (b[f] - a[f]) * u + (c[f] - a[f]) * v
    QU = uv[T[f, 0]] + (uv[T[f, 1]] - uv[T[f, 0]]) * u + (uv[T[f, 2]] - uv[T[f, 0]]) * v
    tree = cKDTree(Q)
    out = []
    for t in s.tufts:
        n = int(t['n'] * (1 if lod == 0 else t.get('lod1', 0.10)) / 2)
        if n < 1:
            continue
        i = R.choice(len(Q), 9000, replace=False)
        p, nn = s.snap(Q[i], 1)
        w = np.clip(t['where'](Pt(s, p, nn)), 0, None)
        if w.sum() <= 0:
            continue
        # 依機率挑點並保持間距
        order = np.argsort(-(w ** 0.5) * R.random(len(w)))
        d, Lh, Wh = s.flow(p, nn)
        ln = np.broadcast_to(t['L'](Pt(s, p, nn)) if callable(t['L']) else t['L'], (len(p),))
        gap = t.get('gap', 0.55)
        keep = []
        pk = np.empty((n, 3))
        for j in order:
            if w[j] <= 0 or len(keep) >= n:
                break
            k = len(keep)
            if k and (np.linalg.norm(pk[:k] - p[j], axis=1) < ln[j] * gap).any():
                continue
            pk[k] = p[j]
            keep.append(j)
        k = A(keep)
        n = len(k)
        p, nn, d, ln = p[k], nn[k], d[k], ln[k] * R.uniform(0.8, 1.2, len(k))
        W2 = ln * t['W'] / 2
        if 'dir' in t:
            d = nz(t['dir'](Pt(s, p, nn), d))
        lift = t['lift'] * R.uniform(0.75, 1.25, n)
        sd = np.cross(nn, d)
        d = nz(d + sd * R.normal(0, t.get('jit', 0.18), n)[:, None])
        sd = nz(np.cross(nn, d))
        gr = A([0, 0, -1.0]) * t.get('droop', 0.10)
        c0 = p - nn * (ln * 0.05)[:, None] - d * (ln * 0.10)[:, None]
        c1 = p + d * (ln * 0.36)[:, None] + nn * (ln * lift * 0.62)[:, None]
        c2 = p + d * (ln * 0.72)[:, None] + nn * (ln * lift * 1.0)[:, None] + gr * (ln * 0.35)[:, None]
        c3 = p + d * ln[:, None] + nn * (ln * lift * 1.12)[:, None] + gr * ln[:, None]
        e = lambda q: (sd * (W2 * q)[:, None])
        V = np.stack([c0 - e(0.8), c0 + e(0.8), c1 - e(1.0), c1 + e(1.0), c2 - e(0.52), c2 + e(0.52), c3], 1).reshape(-1, 3)
        F_ = (np.arange(n)[:, None, None] * 7 + A([[0, 3, 1], [0, 2, 3], [2, 5, 3], [2, 4, 5], [4, 6, 5]])[None]).reshape(-1, 3)
        # 貼圖：各頂點借用正下方皮膚的座標，跨到別塊就用根部的
        _, j = tree.query(V)
        cu, cr = ch[f[j]], np.repeat(ch[f[j]].reshape(-1, 7)[:, 2], 7)
        U0 = np.repeat(QU[j].reshape(-1, 7, 2)[:, 2], 7, 0)
        jump = np.linalg.norm(QU[j] - U0, axis=1) > 0.12
        U = np.where(((cu != cr) | jump)[:, None], U0, QU[j])
        Nn = np.repeat(nn, 7, 0)
        Nn = nz(Nn + np.repeat(d, 7, 0) * A([0.0, 0.0, 0.05, 0.05, 0.2, 0.2, 0.35] * n)[:, None])
        W = np.repeat(s.bones(p), 7, 0)
        g = A([0.80, 0.80, 0.90, 0.90, 0.98, 0.98, 1.0] * n) * t.get('tone', 1.0)
        C = np.c_[np.clip(tone(s, V, Nn) * g[:, None] * 1.04, 0, 1), np.ones(len(V))]
        nv = len(V)
        out.append(dict(P=np.r_[V, V * [-1, 1, 1]], N=np.r_[Nn, Nn * [-1, 1, 1]], UV=np.r_[U, U], W=np.r_[W, W[:, SWAP]], C=np.r_[C, C], T=np.r_[F_, F_[:, ::-1] + nv]))
    return out


def posed(m, pose):
    """預覽用：{骨名: (rx, ry, rz[, 放大])}，骨名寫 wing 就左右各一（右邊鏡射）"""
    q = {}
    for k, v in pose.items():
        v = (*v, 1.0)[:4]
        if k in BI:
            q[k] = v
        else:
            q[k + 'L'], q[k + 'R'] = v, (v[0], -v[1], -v[2], v[3])
    M = {}
    for b in sorted(BONES, key=lambda b: 0 if not PAR[b] else 1 if PAR[b] == 'bodyG' else 2 if PAR[PAR[b]] == 'bodyG' else 3 if PAR[PAR[PAR[b]]] == 'bodyG' else 4):
        o = m['piv'][b]
        r = q.get(b, (0, 0, 0, 1))
        R = Rotation.from_euler('xyz', r[:3]).as_matrix() * r[3]
        L = np.eye(4)
        L[:3, :3], L[:3, 3] = R, o - R @ o
        M[b] = M[PAR[b]] @ L if PAR[b] else L
    B = np.stack([M[b] for b in BONES])
    out = dict(m, lods=[])
    for l in m['lods']:
        T = np.einsum('vb,bij->vij', l['W'], B)
        P = np.einsum('vij,vj->vi', T[:, :3, :3], l['P']) + T[:, :3, 3]
        N = nz(np.einsum('vij,vj->vi', T[:, :3, :3], l['N']) + 1e-12)
        out['lods'].append(dict(l, P=P, N=N))
    return out


FLY = dict(wing=(0, 0, 0, 20), fold=(0, 0, 0, 0.02), legF=(1.15, 0, 0), midF=(-0.2, 0, 0), footF=(0.9, 0, 0))


def join(L):
    o = 0
    T = []
    for p in L:
        T.append(p['T'] + o)
        o += len(p['P'])
    c = lambda k: np.concatenate([p[k] for p in L])
    return dict(P=c('P'), N=nz(c('N')), UV=c('UV'), W=c('W'), C=c('C'), T=np.concatenate(T))


# ---- 預覽
def view(m, lod, eye, at, W=560, H=420, fov=18, bg='#a9bca6', floor=True, up=(0, 0, 1)):
    L = m['lods'][lod]
    S2 = 2
    w, h = W * S2, H * S2
    f = nz(A(at, float) - A(eye, float))
    r = nz(np.cross(f, A(up, float)))
    u = np.cross(r, f)
    C = c32([*eye, *r, *u, *f, h / 2 / math.tan(math.radians(fov / 2)), w / 2, h / 2])
    img = np.tile(hx(bg), (h * w, 1)).astype(F)
    zb = np.zeros(h * w, F)
    if floor:  # 地面
        X, Y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        d = f + r * ((X - w / 2) / C[12])[..., None] + u * (-(Y - h / 2) / C[12])[..., None]
        hit = d[..., 2] < -1e-4
        img.reshape(h, w, 3)[hit] = hx('#8fa487')
    sun = nz(A([-3, -5, 5.0]))
    tex = np.ascontiguousarray(m['tex'])
    K.render(ptr(c32(L['P'])), ptr(c32(L['N'])), ptr(c32(L['UV'])), ptr(c32(L['C'])), ptr(np.ascontiguousarray(L['T'].astype(np.int32))), len(L['T']), ptr(tex), tex.shape[1], tex.shape[0], ptr(C), ptr(c32(sun)), ptr(zb), ptr(img), w, h)
    return cv2.resize(img.reshape(h, w, 3), (W, H), interpolation=cv2.INTER_AREA)


def shots(m, lst, W=560, H=420):
    """lst: (偏航, 俯仰, 倍率, 'body'|'head'|骨名, lod)，和 fau.js 的角度相同"""
    P = m['lods'][0]['P']
    lo, hi = P.min(0), P.max(0)
    out = []
    for yaw, up, z, who, lod in lst:
        ct = (lo + hi) / 2 if who == 'body' else A(m['piv'][who]).copy()
        sz = hi - lo
        R = max(sz[1], sz[2] * 1.35, sz[0]) * 0.60 * z
        if who != 'body' and 'aim' in m:
            ct = A(m['aim'])
        d = R / math.tan(math.radians(9))
        eye = ct + A([math.sin(yaw) * math.cos(up), -math.cos(yaw) * math.cos(up), math.sin(up)]) * d
        out.append(view(m, lod, eye, ct, W, H))
    return out


def sheet(m, path, cols=3, W=560, H=420, lst=None):
    lst = lst or [(1.57, 0.06, 1, 'body', 0), (0.62, 0.22, 0.95, 'body', 0), (2.5, 0.35, 1, 'body', 0), (0.55, 0.10, 0.30, 'head', 0), (0, 0.05, 0.30, 'head', 0), (1.57, 0.05, 0.30, 'head', 0)]
    im = shots(m, lst, W, H)
    while len(im) % cols:
        im.append(np.zeros_like(im[0]))
    im = np.vstack([np.hstack(im[i : i + cols]) for i in range(0, len(im), cols)])
    cv2.imwrite(path, (im[..., ::-1] * 255).round().astype(np.uint8), [1, 92])
