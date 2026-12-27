# 幾何核心：曲線、曲面、符號距離場
import numpy as np, math
from scipy.interpolate import PchipInterpolator, CubicSpline
A = np.array
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
nz = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
lerp = lambda a, b, t: a + (b - a) * t
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r): q = (p - A(c)) / A(r); return (np.linalg.norm(q, axis=-1) - 1) * min(r)
def cone(p, a, b, ra, rb):
    a, b = A(a, float), A(b, float); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def rotx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def axrot(ax, a):
    ax = nz(A(ax, float)); K = A([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def spline(P): P = A(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) + 1e-9)]; return CubicSpline(t / t[-1], P)
def pchip(x, y): return PchipInterpolator(A(x, float), A(y, float))
def grad(sdf, p, e=.0015): return nz(np.stack([sdf(p + A(d) * e) - sdf(p - A(d) * e) for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1))
def ray(sdf, o, D, tmax=.26, n=48):
    """由 o 沿 D 找最外層表面"""
    ts = np.linspace(0, tmax, n); d = np.stack([sdf(o + D * t) for t in ts], 0); ins = d < 0; k = n - 1 - np.argmax(ins[::-1], 0); lo = ts[k]; hi = ts[np.minimum(k + 1, n - 1)]
    for _ in range(12): m = (lo + hi) / 2; i = sdf(o + D * m[..., None]) < 0; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    return o + D * lo[..., None]
def sweep(path, w, h, up=None, flat=1., twist=None):
    """沿 path 的管；w、h 是寬與厚的函式；up 給出朝外方向，flat 壓扁內側"""
    c = spline(path)
    def fn(U, V):
        t = np.clip(V, 0, 1); p = c(t); d = nz(c(np.clip(t + .01, 0, 1)) - c(np.clip(t - .01, 0, 1))); n = up(p) if callable(up) else np.broadcast_to(A(up if up is not None else (0, -1, 0), float), p.shape); a = nz(np.cross(d, n)); b = np.cross(a, d); th = 2 * np.pi * U
        if twist is not None: tw = twist(t)[..., None]; a, b = a * np.cos(tw) + b * np.sin(tw), b * np.cos(tw) - a * np.sin(tw)
        s = np.sin(th); return p + a * (np.cos(th) * w(t))[..., None] + b * (np.where(s > 0, s, s * flat) * h(t))[..., None]
    return fn
def ridges(L, s, t):
    f = np.zeros(np.broadcast(s, t).shape)
    for s0, t0, an, ln, wd, am in L:
        c, q = math.cos(an), math.sin(an); x = (s - s0) * c + (t - t0) * q; y = -(s - s0) * q + (t - t0) * c; f = f + am * np.exp(-(y / wd) ** 2) * ss(-ln / 2, -ln * .12, x) * (1 - ss(ln * .05, ln / 2, x))
    return f
