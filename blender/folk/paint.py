# 手繪感貼圖：在衣片的平面版型上畫布料、滾邊、針腳、補丁、磨舊；衣褶明暗由模擬結果算出來
import numpy as np, math, cairo, cv2
from scipy.ndimage import gaussian_filter, map_coordinates
from form import *
h2 = lambda h: A([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def mix(a, b, t): t = np.asarray(t); return a + (b - a) * (t[..., None] if t.ndim > 1 else t)
def pnoise(h, w, sy, sx, seed=0): r = np.random.default_rng(seed); n = gaussian_filter(r.standard_normal((h, w)), (sy, sx), mode='wrap'); return n / (n.std() + 1e-9)
def shift(c, dh=0., ds=1., dv=1.):
    c = np.asarray(c, float); x = cv2.cvtColor(np.float32(np.clip(c, 0, 1).reshape(-1, 1, 3)), cv2.COLOR_RGB2HSV); x[..., 0] = (x[..., 0] + dh) % 360; x[..., 1] = np.clip(x[..., 1] * ds, 0, 1); x[..., 2] = np.clip(x[..., 2] * dv, 0, 1); return cv2.cvtColor(x, cv2.COLOR_HSV2RGB).astype(float).reshape(c.shape)
def rgb(c, col, a=1.): c.set_source_rgba(*[float(np.clip(x, 0, 1)) for x in col], a)
def grid(w, h): return np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
def layer(w, h, ext, draw, blur=0, q=2):
    """在公尺座標上用 cairo 畫一層，回傳預乘 alpha 的 RGBA。ext=(x0,y0,x1,y1)"""
    x0, y0, x1, y1 = ext; sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w * q, h * q); c = cairo.Context(sf); c.scale(w * q / (x1 - x0), h * q / (y1 - y0)); c.translate(-x0, -y0); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); draw(c); sf.flush()
    b = np.ndarray((h * q, w * q, 4), np.uint8, sf.get_data()).astype(np.float32) / 255; b = cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA)
    if blur: b = cv2.GaussianBlur(b, (0, 0), blur)
    return b[..., [2, 1, 0, 3]].astype(float)
over = lambda im, l, k=1.: im * (1 - l[..., 3:] * k) + l[..., :3] * k
def path(c, P, close=False, smooth=True):
    P = A(P, float); Q = spline(P)(np.linspace(0, 1, len(P) * 8)) if len(P) > 2 and smooth else P; c.new_path(); c.move_to(*Q[0]); [c.line_to(*q) for q in Q[1:]]
    if close: c.close_path()
def along(P, step, smooth=True):
    Q = spline(A(P, float))(np.linspace(0, 1, 400)) if len(P) > 2 and smooth else A(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(1, int(s[-1] / step)); return [A([np.interp((i + .5) / n * s[-1], s, Q[:, k]) for k in (0, 1)]) for i in range(n)]
# ---- 花紋：自行設計的通用圖樣
def motif(c, k, x, y, r, col, a=1., fg=None):
    rgb(c, col, a); c.save(); c.translate(x, y); c.new_path()
    if k == 'flower':
        for i in range(5): t = i * 2 * math.pi / 5 - math.pi / 2; c.arc(math.cos(t) * r * .55, math.sin(t) * r * .55, r * .42, 0, 7); c.fill()
        rgb(c, fg if fg is not None else col * .6, a); c.arc(0, 0, r * .27, 0, 7); c.fill()
    elif k == 'cloud':
        c.set_line_width(r * .24)
        for s in (1, -1): c.new_path(); [c.line_to(s * r * (.50 + .42 * math.cos(t) * (1 - .10 * t)), r * (.18 - .42 * math.sin(t) * (1 - .10 * t))) for t in np.linspace(math.pi, -math.pi * .95, 18)]; c.stroke()
        c.new_path(); [c.line_to(r * .46 * math.cos(t), -r * .30 - r * .44 * math.sin(t)) for t in np.linspace(math.pi * 1.02, -.06, 14)]; c.stroke()
    elif k == 'dia':
        c.move_to(0, -r); c.line_to(r * .72, 0); c.line_to(0, r); c.line_to(-r * .72, 0); c.close_path(); c.fill(); rgb(c, fg if fg is not None else col * .6, a); c.move_to(0, -r * .42); c.line_to(r * .3, 0); c.line_to(0, r * .42); c.line_to(-r * .3, 0); c.close_path(); c.fill()
    elif k == 'dot': c.arc(0, 0, r, 0, 7); c.fill()
    elif k == 'ring': c.set_line_width(r * .3); c.arc(0, 0, r * .8, 0, 7); c.stroke()
    elif k == 'fret': c.set_line_width(r * .24); c.set_line_cap(cairo.LINE_CAP_SQUARE); c.set_line_join(cairo.LINE_JOIN_MITER); q = r * .86; c.move_to(-q, q); c.line_to(-q, -q); c.line_to(q, -q); c.line_to(q, q * .45); c.line_to(-q * .30, q * .45); c.line_to(-q * .30, -q * .28); c.line_to(q * .35, -q * .28); c.stroke()
    elif k == 'zig': c.set_line_width(r * .34); c.move_to(-r, r * .6); c.line_to(0, -r * .6); c.line_to(r, r * .6); c.stroke()
    elif k == 'wave':
        c.set_line_width(r * .22)
        for q in (1., .62, .25): c.new_path(); c.arc(0, r * .55, r * q, math.pi, 0); c.stroke()
    c.restore()
def B(col, line, pat=None, pc='#ffffff', pf=None, step=1.15): return dict(col=h2(col), line=h2(line), pat=pat, pc=h2(pc), pf=h2(pf) if pf else None, step=step)
def band(c, P, w, b, smooth=True):
    """滾邊：底色、描邊、花紋、上緣一道細光"""
    c.set_line_cap(cairo.LINE_CAP_BUTT); path(c, P, smooth=smooth); rgb(c, b['line']); c.set_line_width(w * 1.30); c.stroke(); path(c, P, smooth=smooth); rgb(c, b['col']); c.set_line_width(w); c.stroke()
    if b.get('pat'):
        for x, y in along(P, w * b.get('step', 1.15), smooth): motif(c, b['pat'], x, y, w * .34, b['pc'], 1., b.get('pf'))
    path(c, P, smooth=smooth); rgb(c, A([1, 1, 1.]), .10); c.set_line_width(w * .35); c.stroke()
def stitch(c, P, col, a=.55, w=.0013, dash=(.0055, .0045), smooth=True): path(c, P, smooth=smooth); rgb(c, col, a); c.set_line_width(w); c.set_dash(list(dash)); c.stroke(); c.set_dash([])
# ---- 布料
_N = {}
def _nz(seed, sy, sx, n=512):
    """可重複取樣的雜訊磚"""
    k = (seed, sy, sx)
    if k not in _N: _N[k] = pnoise(n, n, sy, sx, seed)
    return _N[k]
def cloth(col, w, h, seed, kind='cotton', vary=1., ppm=600., XY=None):
    """布的底色：大片冷暖起伏、筆觸、經緯。給 XY（公尺）時依版型座標取樣，相鄰的衣片接得起來"""
    k = ppm / 600.; X, Y = XY if XY is not None else [q * m / 600. for q, m in zip(grid(w, h), (w, h))]; T = lambda sd, sy, sx, d: map_coordinates(_nz(sd % 97, sy, sx), [Y / d % 512, X / d % 512], order=1, mode='grid-wrap'); n = T(seed, 14, 18, .0040); m = T(seed + 1, 7, 3.5, .0018); f1 = pnoise(h, w, .55, 2.6 * k + .4, seed + 2); f2 = pnoise(h, w, 2.6 * k + .4, .55, seed + 3); a, b = shift(col, -7, 1.10, .92), shift(col, 7, .90, 1.06); im = mix(a, b, np.clip(.5 + (.20 if kind != 'silk' else .10) * n * vary + .07 * m, 0, 1))
    g = dict(cotton=.007, hemp=.013, silk=.003, felt=.005).get(kind, .007); im = im * (1 + g * (f1 + f2) + .012 * m)[..., None]
    if kind == 'hemp': sl = np.clip(pnoise(h, w, .5, 7 * k, seed + 4) - 1.6, 0, 1) + np.clip(pnoise(h, w, 7 * k, .5, seed + 5) - 1.6, 0, 1); im = im * (1 - .07 * sl)[..., None]    # 苧麻的粗節
    return im
def fields(P, N, ao=None):
    """高解析度布面 → 給貼圖用的量：凸稜、凹褶、朝上程度、高度、遮蔽"""
    S = lambda M, s: np.stack([gaussian_filter(M[..., k], s, mode='nearest') for k in range(3)], -1); out = {}
    def curv(s):
        Q = S(P, s); di, dj = np.gradient(Q, axis=0), np.gradient(Q, axis=1); n = nz(np.cross(di, dj)); n = n * (np.sign((n * N).sum(-1).mean()) or 1.); ni, nj = np.gradient(n, axis=0), np.gradient(n, axis=1); return (ni * di).sum(-1) / ((di * di).sum(-1) + 1e-9) + (nj * dj).sum(-1) / ((dj * dj).sum(-1) + 1e-9)
    k1, k2 = curv(1.0), curv(2.6); out['cav'] = np.clip(-k1 / 95, 0, 1.4) * .55 + np.clip(-k2 / 45, 0, 1.4) * .6; out['rid'] = np.clip(k1 / 110, 0, 1.2) * .6 + np.clip(k2 / 60, 0, 1.2) * .5; out['up'] = N[..., 2]; out['z'] = P[..., 2]; out['ao'] = ao if ao is not None else 0 * P[..., 2]; return out
def samp(F, i, j): return {k: map_coordinates(v, [i, j], order=1, mode='nearest') for k, v in F.items()}
def folds(im, f, seed=0, amt=1., deep=(.62, .56, .72), ppm=600.):
    """衣褶上色：像水彩一樣分兩層暗部，邊緣用雜訊打散成筆觸"""
    h, w = im.shape[:2]; k = ppm / 600.; n = pnoise(h, w, 7 * k, 2.4 * k, seed + 9) * .5 + pnoise(h, w, 2 * k, 1.1 * k, seed + 10) * .25; s = f['cav'] * .95 + f['ao'] * .95; a = ss(.10, .42, s + .06 * n); b = ss(.42, .85, s + .08 * n); l = ss(.14, .60, f['rid'] + .08 * n) * (1 - a)
    d1 = im * (A([1., 1, 1]) - (A([1., 1, 1]) - A(deep)) * .62); d2 = im * A(deep) * A([.78, .76, .84]); im = mix(im, d1, np.clip(a * .80 * amt, 0, 1)); im = mix(im, d2, np.clip(b * .72 * amt, 0, 1)); return mix(im, np.clip(im * 1.10 + .035, 0, 1), np.clip(l * .62 * amt, 0, .8))
def soil(im, z, top, amt, col=h2('#8a6f4c'), seed=0, ppm=600.):
    """下襬的泥漬：靠近地面的地方漸濃，加幾點濺起來的泥"""
    h, w = im.shape[:2]; n = pnoise(h, w, 5, 7, seed + 3) * .30 + pnoise(h, w, 1.6, 1.6, seed + 4) * .18; t = np.clip(1 - z / top, 0, 1); im = mix(im, im * .55 + A(col) * .45, np.clip(ss(.10, .95, t + .22 * n * (t > .02)) * amt, 0, 1)); sp = np.clip(pnoise(h, w, 1.3, 1.3, seed + 5) - 2.1, 0, 1) * ss(0., .25, t); return mix(im, im * .5 + A(col) * .4, np.clip(sp * 1.6 * amt, 0, .8))
def worn(im, m, amt=.5):
    """磨白"""
    return mix(im, np.clip(im * .72 + .30, 0, 1), np.clip(m * amt, 0, 1))
