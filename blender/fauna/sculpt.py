# 動物雕塑框架。
# 形體用距離場堆出來（骨幹、肌肉、眼窩、眼瞼），全身是一張連續的皮，沒有接縫；
# 取表面成細網格後依曲率減面，眼鼻趾保留較密；貼圖依身體部位展開（unwrap.py、packer.py），再依三維位置烘出順著毛流的手繪筆觸。
# 只雕左半邊，右半邊鏡射，左右共用貼圖，同樣大小的貼圖細緻度加倍。長度單位公尺，頭朝 -y，左側 +x。
import sys, os, copy, math, ctypes, hashlib, subprocess
from contextlib import contextmanager
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'folk'))
import geo
from geo import ss, nz, sweep

CACHE = os.environ.get('FAUNA_CACHE', '/tmp/fauna_m2')
os.makedirs(CACHE, exist_ok=True)
A = np.array
F = np.float32
BONES = (
    ['bodyG', 'body', 'neck', 'head', 'tail', 'tail2']
    + [f'{q}{s}{k}' for q in ('leg', 'mid', 'foot') for s in 'FB' for k in 'LR']
    + ['wingL', 'wingR', 'hip', 'earL', 'earR', 'jaw', 'lid', 'foldL', 'foldR', 'tipL', 'tipR']
)
PAR = {'bodyG': None, 'body': 'bodyG', 'hip': 'bodyG', 'neck': 'body', 'head': 'neck', 'tail': 'hip', 'tail2': 'tail', 'jaw': 'head', 'lid': 'head'}
for _k in 'LR':
    PAR.update({f'legF{_k}': 'body', f'legB{_k}': 'hip', f'wing{_k}': 'body', f'fold{_k}': 'body', f'ear{_k}': 'head', f'tip{_k}': f'wing{_k}'})
    for _s in 'FB':
        PAR.update({f'mid{_s}{_k}': f'leg{_s}{_k}', f'foot{_s}{_k}': f'mid{_s}{_k}'})
BI = {n: i for i, n in enumerate(BONES)}
NB = len(BONES)
SWAP = A([BI[n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]]] if n[-1] in 'LR' and n[:-1] + 'L' in BI else i for i, n in enumerate(BONES)])


def _lib():
    src = os.path.join(HERE, 'kernel.c')
    so = f'{CACHE}/kernel_{hashlib.md5(open(src, "rb").read()).hexdigest()[:10]}.so'
    if not os.path.exists(so):
        t = f'{so}.{os.getpid()}'
        subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', t, '-lm'])
        os.replace(t, so)
    return ctypes.CDLL(so)


K = _lib()
K.simplify.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_double]
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
c32 = lambda a: np.ascontiguousarray(a, F)


def hx(h):
    return A([int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)])


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


_g = [gaussian_filter(np.random.default_rng(i).standard_normal((48, 48, 48)).astype(F), 1.2, mode='wrap') for i in range(3)]
_g = [g / g.std() for g in _g]


def n3(P, f, i=0):
    """可平鋪的三維雜訊，標準差約 1"""
    q = np.moveaxis(np.asarray(P) * f, -1, 0)
    return map_coordinates(_g[i], q.reshape(3, -1) % 48, order=1, mode='grid-wrap').reshape(np.shape(P)[:-1])


def one(b, n=1):
    w = np.zeros((n, NB))
    for k, v in ({b: 1} if isinstance(b, str) else b).items():
        w[:, BI[k]] = v
    return w


def frame(d, up):
    """以 d 為第一軸、up 決定第三軸的正交座標"""
    d = nz(A(d, float))
    s = np.cross(A(up, float), d)
    if np.linalg.norm(s) < 1e-6:
        s = np.cross(A([1.0, 0, 0.1]), d)
    s = nz(s)
    return np.stack([d, s, np.cross(d, s)])


class Tube:
    """骨幹：沿曲線放樣的橢圓截面，W 側半徑、T 上（前）半徑、B 下（後）半徑"""

    def __init__(s, P, W, T, B=None, e=2.0, up=(0, 0, 1), caps=(1, 1), n=72):
        P = A(P, float)
        if P.shape[1] == 2:
            P = np.c_[np.zeros(len(P)), P]
        B = T if B is None else B
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s.len = d[-1]
        d = d / d[-1]
        s.ct = d
        s.c = CubicSpline(d, P) if len(P) > 2 else PchipInterpolator(d, P)
        t = np.linspace(0, 1, n)
        s.t = t
        C = s.c(t)
        h = 1e-3
        Tn = nz(s.c(np.clip(t + h, 0, 1)) - s.c(np.clip(t - h, 0, 1)))
        up = A(up, float)
        U = nz(up - Tn * (Tn @ up)[:, None])
        S = np.cross(Tn, U)
        s.r = [PchipInterpolator(d, A(np.broadcast_to(q, (len(P),)), float)) for q in (W, T, B)]
        ex = PchipInterpolator(d, A(np.broadcast_to(e, (len(P),)), float))
        s.C, s.T, s.S, s.U = C, Tn, S, U
        s.smp = c32(np.c_[C, Tn, S, U, s.r[0](t), s.r[1](t), s.r[2](t), ex(t)])
        s.caps = [c * float(max(1e-4, min(r[i, 12], r[i, 13]))) for c, i, r in ((caps[0], 0, s.smp), (caps[1], -1, s.smp))]

    def at(s, t):
        return s.c(t)

    def surf(s, t, a):
        """參數 t、角度 a（0 上、±π 下，正值往 +x）的表面點與法線"""
        i = float(np.clip(t, 0, 1)) * (len(s.t) - 1)
        j = int(min(i, len(s.t) - 2))
        q = s.smp[j] * (1 - (i - j)) + s.smp[j + 1] * (i - j)
        S = q[6:9] * (1 if q[6] >= 0 else -1)
        x, y = math.sin(a), math.cos(a)
        ry = q[13] if y > 0 else q[14]
        return q[:3] + S * x * q[12] + q[9:12] * y * ry, nz(S * x / q[12] + q[9:12] * y / ry)


class Pt:
    """上色時的取樣點：位置、法線，以及沿各骨幹的座標"""

    def __init__(s, S, P, N):
        s.S, s.P, s.N = S, P, N
        s.x, s.y, s.z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        s.k = {}
        s.n = len(P)

    def tube(s, name):
        if name not in s.k:
            s.k[name] = s.S.coords(name, s.P)
        return s.k[name]

    def loc(s, name):
        """局部座標（x 取絕對值）"""
        R, o, k, g = s.S.frames[name]
        q = ((s.P - o) @ R) / k + g
        return np.abs(q[:, 0]), q[:, 1], q[:, 2]

    def t(s, name):
        return s.tube(name)[:, 0]

    def ang(s, name):
        """0 在背、π 在腹"""
        q = s.tube(name)
        return np.arctan2(np.abs(q[:, 1]), q[:, 2])

    def d(s, name):
        return s.tube(name)[:, 4]

    def fill(s, c):
        return np.tile(hx(c) if isinstance(c, str) else c, (s.n, 1))

    def leg(s, r, zf):
        """四肢範圍：離腿骨幹 r 以內，或高度在 zf 以下（腳掌）"""
        d = np.minimum(s.d('legF'), s.d('legB'))
        return np.maximum(ss(r, 0.0, d), ss(zf, zf * 0.72, s.z))

    def near(s, c, r, p=2.0, f=None):
        """以 c 為中心、r 為半徑（可三軸不同）的柔邊斑塊；f 指定局部座標"""
        q = (np.stack(s.loc(f) if f else [s.x, s.y, s.z], -1) - A(c)) / A(r)
        return np.exp(-(((q * q).sum(-1)) ** (p / 2)))


class Sculpt:
    def __init__(s, name, scale=1.0, tex=512):
        s.name, s.scale, s.tex = name, scale, tex
        s.pr, s.sm, s.info, s.tubes, s.eyes, s.parts, s.piv = [], [], [], {}, [], [], {}
        s.fine, s.vox, s.tau = [], 0.004, 0.02
        s.thin = None
        s.goal = None  # 三級的三角形總數，不給就用 assemble.py 的分級
        s.paint = lambda q: q.fill('#a08060')
        s.dens = None  # 減面權重（越大越密）
        s.texk = None  # 貼圖密度
        s.flowfix = None
        s.hairk = None
        s.tufts = []
        s.fur = 1.0
        s.lic = 0.045
        s.fleck, s.mixin = None, []
        s.aok = 1.0
        s.cover = 3.2
        s.feather = None
        s.tint = None
        s.gloss = None
        s.mode = 0
        s.fr, s.frames = None, {}
        s.single = False  # 只做單邊、不鏡射的零件
        s.extra = None  # 另外產生的零件（鱗片、羽毛）
        s.after = []  # 雕好、上色之前要做的事（羽毛要貼著身體排，得先有距離場）
        s.edge = None  # 羽片外緣的顏色與濃度
        s.rimk = 0.20  # 羽片邊緣壓暗的程度（白鳥要很淡）

    # ---- 局部座標：頭可以照自己的座標雕，再決定位置、俯仰（正值低頭）與大小
    @contextmanager
    def place(s, name, o, pitch=0.0, k=1.0, org=(0, 0, 0)):
        s.fr = s.frames[name] = (geo.rotx(pitch), A(o, float), k, A(org, float))
        yield
        s.fr = None

    def X(s, p):
        p = A(p, float)
        if p.shape[-1] == 2:
            p = np.concatenate([np.zeros((*p.shape[:-1], 1)), p], -1)
        if s.fr is None:
            return p
        R, o, k, g = s.fr
        return o + ((p - g) * k) @ R.T

    def V(s, d):
        return A(d, float) if s.fr is None else A(d, float) @ s.fr[0].T

    @property
    def kk(s):
        return s.fr[2] if s.fr else 1.0

    # ---- 形體
    def _add(s, typ, op, side, off, n, k, bc, br, par, bone, name=None):
        p = np.zeros(40, F)
        p[:6] = typ, op, side, off, n, k
        p[6:9], p[9] = bc, br
        p[10 : 10 + len(par)] = par
        s.pr.append(p)
        s.info.append((bone, name, side))

    def ell(s, c, r, k=0.02, dir=(0, 1, 0), up=(0, 0, 1), b=None, cut=False, side=None):
        """橢球；r 依序為沿 dir、側向、向上的半徑"""
        c, r = s.X(c), A(r if np.ndim(r) else (r,) * 3, float) * s.kk
        side = abs(c[0]) > 1e-6 if side is None else side
        s._add(0, int(cut), int(side), 0, 0, k * s.kk, c, r.max(), [*c, *frame(s.V(dir), s.V(up)).ravel(), *r], b)

    def mus(s, a, b_, w, h, k=0.02, up=(1, 0, 0), b=None, ext=1.12, cut=False):
        """兩點之間的肌肉：w 是垂直 up 的寬、h 是沿 up 的厚"""
        a, b_ = A(a, float), A(b_, float)
        s.ell((a + b_) / 2, (np.linalg.norm(b_ - a) / 2 * ext, w, h), k, b_ - a, up, b, cut)

    def tube(s, name, P, W, T, B=None, k=0.02, e=2.0, up=(0, 0, 1), caps=(1, 1), n=72, b=None, flow=1.0, hair=(0.03, 0.007), cut=False, side=None):
        g = s.kk
        P, W, T, B, k, hair, up = s.X(P), A(W, float) * g, A(T, float) * g, None if B is None else A(B, float) * g, k * g, (hair[0] * g, hair[1] * g), s.V(up)
        t = Tube(P, W, T, B, e, up, caps, n)
        off = sum(len(q) for q in s.sm)
        s.sm.append(t.smp)
        rad = max(t.smp[:, 12:15].max(), 1e-4)
        lo, hi = t.C.min(0) - rad, t.C.max(0) + rad
        c = (lo + hi) / 2
        br = float((np.linalg.norm(t.C - c, axis=1) + np.max(t.smp[:, 12:15], 1)).max()) + max(t.caps)
        side = np.abs(t.C[:, 0]).max() > 1e-6 if side is None else side
        s._add(1, int(cut), int(side), off, n, k, c, br, t.caps, b, name)
        t.i, t.flow, t.hair, t.name = len(s.pr) - 1, flow, hair, name
        s.tubes[name] = t
        return t

    def eye(s, C, r, out, front=(0, -1, 0), th=0.16, wd=0.92, hu=0.66, hl=0.56, tilt=0.0, k=0.35, iris='#4a2c18', pupil='round', pr=0.5, rim='#1a1210', rimw=0.10, lid=None, ring=0.0, ir=1.0, white=None, hl_=1.0):
        """眼球與眼瞼。wd/hu/hl 是眼裂的半寬、上緣、下緣（以眼球半徑為 1）；tilt 正值外眼角上揚"""
        C, o, front, r = s.X(C), nz(s.V(out)), s.V(front), r * s.kk
        # 眼皮要比兩格厚才不會破洞，眼睛四周的格子自動加細
        h = min(th * r / 2.1, 0.13 * r)
        s.fine.append((*((c - r * 1.35, c + r * 1.35) for c in (abs(C[0]), C[1], C[2])), h))
        f = nz(front - o * (front @ o))
        u = np.cross(f, o)
        u = u if u @ s.V((0, 0, 1)) > 0 else -u
        s._add(0, 2, 1 if C[0] > 1e-6 else 0, 0, 0, k * r, C, r * (1.15 + th), [*C, *o, *f, *u, r, th, wd, hu, hl, tilt, k], None)
        s.eyes.append(dict(C=C, r=r, o=o, f=f, u=u, th=th, wd=wd, hu=hu, hl=hl, tilt=tilt, iris=iris, pupil=pupil, pr=pr, rim=rim, rimw=rimw, lid=lid, ring=ring, ir=ir, white=white, spec=hl_))

    def pivots(s, **k):
        s.piv.update({a: s.X(b) for a, b in k.items()})

    # ---- 求值
    def pack(s):
        s.PR, s.SM = c32(np.stack(s.pr)), c32(np.concatenate(s.sm) if s.sm else np.zeros((1, 16)))

    def sdf(s, P):
        P = c32(P.reshape(-1, 3))
        o = np.empty(len(P), F)
        K.sdf(ptr(s.PR), len(s.PR), ptr(s.SM), ptr(P), len(P), ptr(o))
        return o

    def each(s, P):
        P = c32(P.reshape(-1, 3))
        o = np.empty((len(P), len(s.PR)), F)
        K.each(ptr(s.PR), len(s.PR), ptr(s.SM), ptr(P), len(P), ptr(o))
        return o

    def coords(s, name, P):
        """沿骨幹的座標：t、側向、上向、縱向超出、距離"""
        P = c32(P.reshape(-1, 3))
        o = np.empty((len(P), 5), F)
        pr = c32(s.pr[s.tubes[name].i])
        K.tubec(ptr(pr), ptr(s.SM), ptr(P), len(P), ptr(o))
        return o

    def grad(s, P, e=None):
        e = e or s.vox * 0.35
        E = A([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
        D = np.stack([s.sdf(P + q * e) for q in E], -1)
        g = (D[..., None] * E).sum(1) / (4 * e)
        return g, D.mean(-1)

    def snap(s, P, it=2, lim=None):
        """投到表面，回傳位置與法線"""
        P = A(P, float)
        z = np.abs(P[:, 0]) < 1e-9
        P0 = P.copy()
        for _ in range(it):
            g, d = s.grad(P)
            l2 = (g * g).sum(-1) + 1e-9
            P = P - g * np.clip(d / l2, -s.vox * 2, s.vox * 2)[:, None]
            P[z, 0] = 0
        if lim:
            v = P - P0
            l = np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
            P = P0 + v * np.minimum(1, lim / l)
        n, _ = s.grad(P)
        n[z, 0] = 0
        return P, nz(n)

    def axes(s):
        """三軸取樣位置：一般區域用 vox，fine 列出的盒子用較細的間距"""
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for p in s.pr:
            if p[1] == 0:
                r = p[9] if p[0] != 1 else 0
                if p[0] == 1:
                    q = s.SM[int(p[3]) : int(p[3]) + int(p[4])]
                    m = q[:, 12:15].max(1, keepdims=True)
                    lo, hi = np.minimum(lo, (q[:, :3] - m).min(0)), np.maximum(hi, (q[:, :3] + m).max(0))
                else:
                    lo, hi = np.minimum(lo, p[6:9] - r), np.maximum(hi, p[6:9] + r)
        lo, hi = lo - s.vox * 3, hi + s.vox * 3
        out = []
        for a in range(3):
            st = lambda v: min([s.vox] + [h * (1 + 0.6 * max(0, max(b[a][0] - v, v - b[a][1]) / (s.vox * 8))) for *b, h in s.fine])
            if a == 0:
                h = st(0.0)
                x = [-h / 2, h / 2]
            else:
                x = [lo[a]]
            while x[-1] < hi[a]:
                x.append(x[-1] + st(x[-1]))
            out.append(c32(x))
        return out

    def high(s):
        """細網格（左半邊）"""
        s.pack()
        X, Y, Z = s.axes()
        nx, ny, nz_ = len(X), len(Y), len(Z)
        D = np.empty((nx, ny, nz_), F)
        K.grid(ptr(s.PR), len(s.PR), ptr(s.SM), ptr(X), nx, ptr(Y), ny, ptr(Z), nz_, ptr(D))
        mv = 1200000
        V, T = np.empty((mv, 3), F), np.empty((mv * 2, 3), np.int32)
        nv, nf = ctypes.c_int(), ctypes.c_int()
        K.nets(ptr(D), nx, ny, nz_, ptr(X), ptr(Y), ptr(Z), ptr(V), ptr(T), mv, mv * 2, ctypes.byref(nv), ctypes.byref(nf))
        P, T = V[: nv.value].astype(float), T[: nf.value].copy()
        P, T = big(*manifold(P, T))
        for e in s.eyes:  # 眼球後面看不到的眼窩底挖掉
            n = np.linalg.norm(np.c_[np.abs(P[:, 0]), P[:, 1:]] - e['C'], axis=1) / e['r']
            T = T[n[T].max(1) > 0.985]
        P, T = compact(P, T)
        P, N = s.snap(P, 2, s.vox)
        s.H = (P, T, N)
        return s.H

    def coarse(s):
        """遠級用的粗雕：同樣的形體，但不刻口縫、鼻孔、眼窩這些細溝，減面時才不會被小皺褶占滿"""
        c = copy.copy(s)
        on = [i for i, p in enumerate(s.pr) if p[1] == 0]
        c.pr, c.info = [s.pr[i] for i in on], [s.info[i] for i in on]
        c.eyes, c.fine, c.thin, c.dens = [], [], None, None
        c.bones = s.bones  # 骨頭權重仍照完整的形體算
        c.high()
        return c

    def weightfn(s, P):
        """減面權重：眼、鼻與指定區域較密"""
        w = np.ones(len(P))
        x = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        for e in s.eyes:
            d = np.linalg.norm(x - e['C'], axis=1) / e['r']
            w += 60 * np.exp(-((d / 1.45) ** 4))
        if s.dens:
            w *= s.dens(x)
        return w

    def reduce(s, n, reg=0.004, wk=1.0, lw=0.0):
        """減到 n 個三角形。wk 是頭臉等重點的加權強度；lw 保住腿和尾：它們細，減面時誤差小，遠看會先不見"""
        P, T, _ = s.H
        P, T = P.copy(), T.astype(np.int32).copy()
        w = s.weightfn(P) ** wk
        if lw:
            if s.thin is None:
                W = s.bones(P)
                f = lambda *a: W[:, [i for i, b in enumerate(BONES) if b.startswith(a)]].sum(1)
                s.thin = f('leg', 'mid') + 0.55 * f('foot') + 0.35 * f('tail') + 0.12 * f('head', 'jaw')
            w = w * (1 + lw * s.thin)
        w = np.ascontiguousarray(w, float)
        m = K.simplify(len(P), ptr(P), len(T), ptr(T), ptr(w), int(n), reg)
        P, T = big(*manifold(P, T[:m]))
        z = np.abs(P[:, 0]) < 1e-7
        P[z, 0] = 0
        _, N = s.snap(P, 2, s.vox * 3)
        N[z, 0] = 0
        return P, T, nz(N)

    # ---- 權重
    def bones(s, P):
        """由各形體的距離混合出骨頭權重；左側形體的骨名不帶左右，這裡補上 L"""
        P = A(P, float)
        D = s.each(P)
        W = np.zeros((len(P), NB))
        idx = [i for i, (b, _, _) in enumerate(s.info) if b is not None]
        dm = np.min(D[:, idx], 1)
        for i in idx:
            b, name, side = s.info[i]
            w = np.exp(-np.maximum(D[:, i] - dm, 0) / s.tau)
            if callable(b):
                q = b(Pt(s, P, None))
            elif isinstance(b, list):
                t = s.coords(name, P)[:, 0] if name else np.zeros(len(P))
                q = chain(t, b)
            else:
                q = {b: 1.0} if isinstance(b, str) else b
            for k, v in q.items():
                W[:, BI[k if k in BI else k + 'L']] += w * v
        return W / (W.sum(1, keepdims=True) + 1e-12)

    # ---- 毛流
    def flow(s, P, N):
        f = np.zeros_like(P)
        L = np.zeros(len(P))
        Wd = np.zeros(len(P))
        sw = np.zeros(len(P)) + 1e-9
        for n, t in s.tubes.items():
            if not t.flow:
                continue
            q = s.coords(n, P)
            w = np.exp(-np.maximum(q[:, 4], 0) / s.tau) * abs(t.flow)
            T = np.stack([np.interp(q[:, 0], t.t, t.T[:, i]) for i in range(3)], -1)
            T[:, 0] *= np.sign(P[:, 0] + 1e-12)
            f += T * w[:, None] * np.sign(t.flow)
            L += w * t.hair[0]
            Wd += w * t.hair[1]
            sw += w
        f = f / sw[:, None]
        if s.flowfix:
            f = s.flowfix(Pt(s, P, N), f)
        f = f - N * (f * N).sum(-1, keepdims=True)
        L, Wd = L / sw, Wd / sw
        if s.hairk:
            k = s.hairk(Pt(s, P, N))
            L, Wd = L * k, Wd * k
        return nz(f), L, Wd


def chain(t, pts):
    """[(t, 骨名), …] 之間平滑過渡"""
    out = {}
    tt = [p[0] for p in pts]
    for n in dict.fromkeys(p[1] for p in pts):
        v = A([1.0 if p[1] == n else 0.0 for p in pts])
        i = np.clip(np.searchsorted(tt, t, side='right') - 1, 0, len(pts) - 2)
        a, b = A(tt)[i], A(tt)[i + 1]
        u = ss(0, 1, (t - a) / np.maximum(b - a, 1e-6))
        out[n] = v[i] + (v[i + 1] - v[i]) * u
    return out


def manifold(P, T):
    """兩層皮擠在同一格時會共用頂點或邊；把每一圈相連的三角形各給一個頂點，就只剩單層的皮"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1).astype(np.int64)
    k = e[:, 0] * len(P) + e[:, 1]
    f = np.tile(np.arange(len(T)), 3)
    o = np.argsort(k, kind='stable')
    k, f, e = k[o], f[o], e[o]
    _, i, n = np.unique(k, return_index=True, return_counts=True)
    A2, B2, E2 = [], [], []
    for j in i[n == 4]:  # 四個三角形共一條邊：繞著邊依角度排，朝向 (+, -) 相鄰的兩個配成一對
        v0, v1 = e[j]
        d = nz(P[v1] - P[v0])
        x = nz(np.cross(d, [0.36, 0.48, 0.8]))
        y = np.cross(d, x)
        q = []
        for t in f[j : j + 4]:
            w = T[t].tolist()
            g = P[[z for z in w if z != v0 and z != v1][0]] - P[v0]
            q.append((math.atan2(g @ y, g @ x), 1 if w[(w.index(v0) + 1) % 3] == v1 else -1, t))
        q.sort()
        for z in range(4):
            if q[z][1] == 1 and q[(z + 1) % 4][1] == -1:
                A2.append(q[z][2]), B2.append(q[(z + 1) % 4][2]), E2.append((v0, v1))
    i = i[n == 2]
    a, b, e = f[i], f[i + 1], e[i]
    if A2:
        a, b, e = np.r_[a, A2], np.r_[b, B2], np.r_[e, np.array(E2)]
    at = lambda t, v: t * 3 + (T[t] == v[:, None]).argmax(1)
    r, c = np.r_[at(a, e[:, 0]), at(a, e[:, 1])], np.r_[at(b, e[:, 0]), at(b, e[:, 1])]
    m, l = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(T.size,) * 2), directed=False)
    Q = np.empty((m, 3))
    Q[l] = P[T.ravel()]
    return Q, l.reshape(-1, 3).astype(np.int32)


def compact(P, T):
    u, i = np.unique(T, return_inverse=True)
    return P[u], i.reshape(T.shape).astype(np.int32)


def big(P, T):
    """只留最大的一塊，去掉眼窩裡的殘片"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e = np.r_[T[:, [0, 1]], T[:, [1, 2]]]
    _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P),) * 2), directed=False)
    m = np.bincount(l).argmax()
    return compact(P, T[l[T[:, 0]] == m])
