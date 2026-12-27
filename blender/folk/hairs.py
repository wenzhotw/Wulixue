# 頭髮：貼著頭皮的髮帽（邊緣沉進皮膚、髮根畫在頭皮上，髮際線才柔和）＋一束束的髮綹、辮子、髮髻、鬍鬚
import numpy as np, math
from form import *
from paint import *
from scipy.ndimage import gaussian_filter1d
wrapa = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
# 髮際線：經度（0 正面、pi 後腦）→ 高度
LINE = dict(full=([0, .30, .62, .92, 1.10, 1.24, 1.40, 1.56, 1.80, 2.05, 2.45, np.pi], [.0760, .0750, .0660, .0420, .0060, -.0180, -.0050, .0220, .0060, -.0400, -.0680, -.0740]),
            man=([0, .35, .68, .95, 1.12, 1.26, 1.42, 1.58, 1.80, 2.05, 2.45, np.pi], [.0800, .0770, .0620, .0420, .0120, -.0120, .0020, .0230, .0060, -.0380, -.0640, -.0690]),
            shaved=([0, .5, .9, 1.2, 1.42, 1.60, 1.82, 2.05, 2.45, np.pi], [.1320, .1290, .1210, .1020, .0660, .0260, .0040, -.0380, -.0640, -.0690]))
class Cap:
    def __init__(s, hd, line='full', thick=.011, pole=(0, .98, .10), grooves=26, groove=.0011, recede=0., side=0., part=0.):
        s.part = part; s.hd = hd; s.t = thick; s.pole = nz(A(pole, float)); s.ng = grooves; s.ag = groove; H, k = hd.H, hd.k; x, y = LINE[line] if isinstance(line, str) else line; f = pchip(x, y); s.f = lambda l: f(np.abs(l)) + recede * np.exp(-((np.abs(l) - .62) / .28) ** 2) + side * np.exp(-((np.abs(l) - 1.24) / .12) ** 2)
        lo = np.linspace(-np.pi, np.pi, 181); ph = np.linspace(0, 2.85, 90); L, PH = np.meshgrid(lo, ph, indexing='ij'); Z = (ray(hd.sdf, H, s.dir(L, PH), .24, 30)[..., 2] - H[2]) / k; e = A([np.interp(-s.f(l), -np.minimum.accumulate(Z[i]), ph) for i, l in enumerate(lo)]); s.lo, s.e = lo, gaussian_filter1d(e, 1.2, mode='wrap')
    dir = staticmethod(lambda l, p: np.stack([np.sin(l) * np.sin(p), -np.cos(l) * np.sin(p), np.cos(p)], -1))
    def edge(s, l): return np.interp(wrapa(l), s.lo, s.e)
    def inside(s, Q):
        """頭皮上某點離髮際線多遠（公尺，正的在頭髮裡）"""
        r = np.linalg.norm(Q, axis=-1) + 1e-9; return (s.edge(np.arctan2(Q[..., 0], -Q[..., 1])) - np.arccos(np.clip(Q[..., 2] / r, -1, 1))) * r
    def flow(s, D):
        """以髮束匯集點為極點的角度與距離：頭髮順著它梳"""
        a = nz(np.cross(s.pole, [0, 0, 1.]) + 1e-9); b = np.cross(s.pole, a); return np.arctan2(D @ b, D @ a), np.arccos(np.clip(D @ s.pole, -1, 1))
    def vol(s, l, v, D):
        psi, rho = s.flow(D); g = np.cos(psi * s.ng + .8 * np.sin(psi * 3) + 1.3 * np.sin(rho * 3)); dv = s.seam(D); return s.t * (.25 + .75 * ss(1.0, .74, v)) * (1 - .50 * dv) + s.ag * g * ss(1., .8, v) * ss(.15, .5, rho) * (1 - dv)
    def seam(s, D, w=.040):
        """額前中分：從前額髮際往頭頂的一條縫"""
        return s.part * np.exp(-(D[..., 0] / w) ** 2) * ss(.12, -.12, D[..., 1]) if s.part else 0. * D[..., 0]
    def fn(s, U, V):
        l = 2 * np.pi * (U - .5); D = s.dir(l, np.maximum(V, 1e-3) * s.edge(l)); P = ray(s.hd.sdf, s.hd.H, D, .24, 40); return P + D * ((s.vol(l, V, D) + s.extra(l, V, D)) * s.hd.k - .0030 * ss(.955, 1., V) - s.t * .25 * ss(.94, 1., V) * s.hd.k)[..., None]
    extra = staticmethod(lambda l, v, D: 0.)
    def add(s, ch, p, nu=120, nv=54, imp=1.5):
        q = ch.surf(s.fn, nu, nv, 'cap', 'head', vs=np.r_[np.linspace(0, .9, nv - 8), np.linspace(.915, 1, 8)], mk=.5, tag='hair', out=s.hd.H, grp='cap', imp=imp, ao=.8); q['MK'][np.repeat(np.r_[np.linspace(0, .9, nv - 8), np.linspace(.915, 1, 8)][None], nu + 1, 0).ravel() > .985] = 1.; q['nw'] = .018; ch.tile('cap', *p.get('cappx', (300, 150)), lambda w, h, ctx: s.paint(p, w, h)); return q
    def paint(s, p, w, h):
        U, V = grid(w, h); l = 2 * np.pi * (U - .5); D = s.dir(l, V * s.edge(l)); psi, rho = s.flow(D); col = p['hair']; hi = p.get('hairhi', shift(col, 0, .8, 1.9) + .035); st = strands(psi, rho, p.get('seed', 1)); im = np.tile(col, (h, w, 1)) * (1 + (.20 if np.mean(col) < .45 else .075) * st)[..., None]; hz = D[..., 2]; b = np.exp(-((hz - .70 - .05 * st) / .11) ** 2) + .55 * np.exp(-((hz - .18 - .06 * st) / .10) ** 2) * ss(.5, -.4, D[..., 1]); im = mix(im, im * 0 + hi, np.clip(b * np.clip(.40 + .22 * st, .05, 1) * p.get('gloss', 1.), 0, .75)); im = im * (1 - .22 * ss(.35, .05, rho))[..., None]; sk = p['skin']; im = im * (1 - .30 * s.seam(D, .075))[..., None]; im = mix(im, im * 0 + mix(shift(sk, -6, 1.1, .80), col, .25), np.clip(s.seam(D, .017 + .004 * st) * 1.1, 0, .92)); g = ss(.962, 1.0, V + .014 * np.clip(st, -2, 1.2)) * p.get('soft', .75); return mix(im, im * 0 + mix(shift(sk, -8, 1.2, .82), col, .35), np.clip(g, 0, 1))
    def roots(s, p, reach=.0085, stubble=None):
        """回傳給 face.paint_head 用的函式：畫髮際外側的髮根、剃過的青皮"""
        col = p['hair']
        def f(im, x, y, z, Q):
            d = s.inside(Q); D = nz(Q); psi, rho = s.flow(D); st = strands(psi, rho, p.get('seed', 1) + 3, 1.6); h, w = d.shape
            if stubble:     # 剃過的頭皮：一層淡青灰、邊緣漸層，只加很細的雜訊
                nat = Cap.__new__(Cap); nat.lo, nat.e = s.lo, s.nat; k = nat.inside(Q); m = ss(-.011, .012, k + .0010 * pnoise(h, w, 4, 4, 8)) * ss(.004, -.003, d); c2 = p.get('stubcol', shift(col, 0, .7, 1.4)); t = mix(A([.47, .53, .58]), c2, .40); g = np.random.default_rng(9).standard_normal((h, w)); g = g * .6 + pnoise(h, w, .8, .8, 10) * .6; im = mix(im, im * .72 + t * .28, m * min(1., stubble) * .92) * (1 + .017 * g * m)[..., None]
            m = ss(-reach, .0005, d + .0050 * st) * ss(-reach * 1.6, -reach * .2, d); return mix(im, im * 0 + mix(col, p['skin'], .18), np.clip(m * .92, 0, 1))
        return f
    def natural(s, line='man'):
        """剃髮的人原本的髮際線，青皮畫到這裡"""
        q = Cap(s.hd, line); s.nat = q.e; return s
def isonoise(Q, d, seed=0):
    """三維細點：在頭皮任何方向都不會被貼圖拉伸"""
    r = np.random.default_rng(seed); n = 40; a = gaussian_filter(r.standard_normal((n, n, n)), .62, mode='wrap'); a /= a.std(); return map_coordinates(a, [Q[..., i] / d for i in range(3)], order=1, mode='grid-wrap')
def strands(psi, rho, seed=1, k=1.):
    """順著髮流的細條：只沿角度變化，沿長度幾乎不變"""
    r = np.random.default_rng(seed); n = 1024; a = r.standard_normal((64, n)); f = lambda sy, sx: (lambda m: m / m.std())(gaussian_filter(a, (sy, sx), mode='wrap')); m1, m2 = f(22, 3.0 / k), f(26, 9. / k); u = (psi / (2 * np.pi) % 1) * n; v = rho / np.pi * 63; return map_coordinates(m1, [v, u], order=1, mode='grid-wrap') * .55 + map_coordinates(m2, [v, u], order=1, mode='grid-wrap') * .55
def hairtile(ch, p):
    def f(w, h, ctx): U, V = grid(w, h); seed = p.get('seed', 1) + 60; n = pnoise(h, w, 40, .8, seed); m = pnoise(h, w, 60, 2.4, seed + 1); col = p['hair']; hi = p.get('hairhi', shift(col, 0, .8, 1.9) + .035); im = np.tile(col, (h, w, 1)) * (1 + .13 * m + .08 * n)[..., None]; b = np.exp(-((V - .34 - .03 * m - .012 * n) / .085) ** 2); im = mix(im, im * 0 + hi, np.clip(b * (.52 + .25 * n) * p.get('gloss', 1.), 0, .75)); im = mix(im, im * 0 + shift(col, 6, 1.1, 1.35), ss(.62, 1., V) * .45); return im * (1 - .28 * ss(.16, 0, V))[..., None]
    if 'hair' not in ch.tiles: ch.tile('hair', 96, 200, f)
def lock(ch, hd, P, w, h=.42, n=14, bone='head', tipw=.0, ml=2, root=.5, tile='hair', imp=1.2, up=None, mk=.5):
    """一束髮：根部窄、中段寬、尖端收細，截面扁"""
    H, k = hd.H, hd.k; Q = [H + A(q) * k for q in P]; up = up or (lambda p: nz(p - (H + A([0, .015, .01])))); prof = lambda t: (root + (1 - root) * ss(0, .35, t)) * np.sqrt(np.clip(1 - np.clip((t - .30) / .705, 0, 1) ** 1.7, .0, 1)) + tipw * t; return ch.surf(sweep(Q, lambda t: w * k * np.maximum(prof(t), .015), lambda t: w * h * k * np.maximum(prof(t), .015), up=up, flat=.45), 10, n, tile, bone, mk=mk, tag='hair', ml=ml, imp=imp, ao=.8)
def braid(ch, hd, q0, L=.44, w=.0205, n=12, taper=.42, cen=None, tile='hair', cord='cord', tip='cord'):
    """三股辮：左右交疊的飽滿髮股；上半截跟 queue、下半截跟 tail"""
    J = hd.J; root = hd.nape if hasattr(hd, 'nape') else q0; dy = root[1] - q0[1]; cen = cen or (lambda t: q0 + np.stack([0 * t, dy * (1 - ss(0, .20, t)) + .018 * np.sin(np.minimum(t * 3, np.pi / 2)) + .010 * np.sin(t * 2.6) - .004 * t, -L * t], -1)); J['queue'] = q0; J['tail'] = cen(A(.48)); wd = lambda t: w * (1 - taper * t); from mesh import BI, NB
    def W(P): t = np.clip((q0[2] - P[:, 2]) / L, 0, 1); f = ss(.36, .60, t); o = np.zeros((len(P), NB)); o[:, BI['queue']] = 1 - f; o[:, BI['tail']] = f; return o
    for i in range(n):
        t = (i + .5) / n; m = cen(A(t)); r = wd(t); sg = 1 if i % 2 else -1
        for g in (sg, -sg): P = [m + A([g * r * .72, .0, L / n * .88]), m + A([g * r * .46, .30 * r, L / n * .12]), m + A([-g * r * .34, .20 * r, -L / n * .78])]; ch.surf(sweep(P, lambda t_, r=r: r * .64 * np.sin(np.pi * np.clip(t_, .03, .97)) ** .55, lambda t_, r=r: r * .82 * np.sin(np.pi * np.clip(t_, .03, .97)) ** .55, up=(0, 1, 0)), 8, 8, tile, W, mk=.5, tag='hair', ao=.7, grp='braid', imp=1.)
    top = cen(A(0.)); ch.surf(sweep([top + A([0, -.022, .040]), top + A([0, -.010, .018]), top + A([0, .001, -.004]), cen(A(.06))], lambda t: w * (1.20 - .55 * ss(.1, .95, t)), lambda t: w * (.95 - .30 * ss(.1, .95, t)), up=(0, 1, 0)), 12, 10, tile, W, mk=.5, tag='hair', ao=.7, grp='braid', imp=1.)      # 從後頸收攏的髮根
    e = cen(A(1.)); ch.surf(sweep([e + A([0, 0, .013]), e, e - A([0, 0, .013])], lambda t: w * .60 + 0 * t, lambda t: w * .60 + 0 * t, up=(0, 1, 0)), 10, 4, cord, 'tail', tag='cloth', ml=1); ch.surf(sweep([e, e - A([0, .002, .03]), e - A([0, .004, .080])], lambda t: w * .62 * np.sin(np.pi * (.25 + .74 * t)) ** .7, lambda t: w * .56 * np.sin(np.pi * (.25 + .74 * t)) ** .7, up=(0, 1, 0)), 8, 8, 'hair' if tip == 'hair' else tip, 'tail', mk=.5 if tip == 'hair' else 0., tag='hair', ml=1)
def snake_bun(ch, hd, p, C=(0, .112, .030), turns=2.15, R0=.052, thick=.0185):
    """盤蛇髻：髮股一圈圈盤在腦後，橫插一支簪"""
    H, k = hd.H, hd.k; Cb = H + A(C) * k; bx = nz(A([0, .94, .34])); bz = nz(A([0, -.34, .94]))
    def coil(U, V): a = 2 * np.pi * turns * V + 1.1; R_ = (R0 * (1 - V) ** .9 + .006) * k; r = (thick - .004 * V) * k * np.minimum(1, np.minimum(V * 9 + .25, (1 - V) * 16 + .12)); O = Cb + (np.cos(a) * R_)[..., None] * A([1, 0, 0]) + (np.sin(a) * R_)[..., None] * bz + (.004 + .026 * V ** .8)[..., None] * bx * k; D = np.cos(a)[..., None] * A([1, 0, 0]) + np.sin(a)[..., None] * bz; t = 2 * np.pi * U; q = 1 + .08 * np.cos(a * 9 + t); return O + D * (r * q * np.cos(t))[..., None] + bx * (r * q * np.sin(t) * 1.05)[..., None]
    ch.surf(coil, 12, 84, 'hair', 'head', mk=.5, ao=.75, tag='hair', out='tube', imp=1.1); ch.surf(lambda U, V: Cb + ((np.cos(2 * np.pi * U) * np.sin(np.pi * V) * .056)[..., None] * A([1, 0, 0]) + (np.sin(2 * np.pi * U) * np.sin(np.pi * V) * .054)[..., None] * bz + (np.cos(np.pi * V) * .024)[..., None] * bx) * k, 20, 10, 'hair', 'head', mk=.5, ao=.6, tag='hair'); return Cb, bx, bz
def ropecoil(ch, hd, zc=.052, turns=1.35, a0=2.6, r=.0175, rise=.030, tilt=.014, thick=.0125):
    """做工時把辮子盤在頭上"""
    H, k = hd.H, hd.k; f0 = hd.sdf; sd = lambda q: f0(q) - thick * k
    def rope(U, V): a = 2 * np.pi * turns * V + a0; O = np.stack([0 * a, 0 * a + H[1] + .018 * k, H[2] + (zc + rise * V) * k + tilt * k * np.cos(a)], -1); D = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); C_ = ray(sd, O, D, .2, 30); t = 2 * np.pi * U; rr = r * k * (1 - .35 * V) * np.minimum(1, np.minimum(V, 1 - V) * 14 + .05); q = 1 + .20 * np.abs(np.cos(a * 7.5 + t * .5)); return C_ + D * (rr * q * np.cos(t) + .005)[..., None] + A([0, 0, 1]) * (rr * q * 1.05 * np.sin(t))[..., None]
    ch.surf(rope, 12, 96, 'hair', 'head', mk=.5, ao=.7, tag='hair', out='tube', imp=1.1)
def beard(ch, hd, kind, ln=.10, w=1., mz=-.0725):
    """山羊鬍、長鬚、八字鬍"""
    F = hd.F; lo = 1 + .085 * F['long']; cz = -.1000 * lo; m = mz * lo; L = lambda P, w_, **k: lock(ch, hd, P, w_, mk=.5, **k)
    if kind in ('long', 'goat'):
        S_ = ((0, 0, .0215, 1.), (-.018, -.010, .0165, .80), (.018, .011, .0165, .84), (-.0095, -.004, .0165, .92), (.0095, .005, .0165, .95)) if kind == 'long' else ((0, .001, .0145, 1.), (-.0085, -.004, .0110, .78), (.0085, .005, .0110, .82))
        for x, x2, w_, l in S_: y = -.0800 + 1.6 * abs(x) * (abs(x) > .012); L([(x, y + .012, cz + .010), (x * 1.05, y - .008, cz - .010), (x2 * 1.1, y - .010, cz - .012 - ln * .5 * l), (x2, y + .002, cz - .012 - ln * l)], w_ * w, h=.85, root=.7, n=18)
        if kind == 'long':
            for s in (1, -1): L([(s * .034, -.052, cz + .010), (s * .031, -.062, cz - .006), (s * .022, -.070, cz - .014 - ln * .35), (s * .013, -.068, cz - .014 - ln * .66)], .0130 * w, h=.7, root=.6, n=14)
    if kind in ('long', 'goat', 'thin', 'mus'):
        def face_(x, z, o=.0026):     # 鬍子貼著臉走
            O = H_ + A([x, 0, z]) * hd.k; q = ray(hd.sdf, O[None], A([[0, -1., 0]]), .17, 60)[0]; return tuple((q - H_) / hd.k - A([0, o, 0]))
        H_ = hd.H; th = .0052 if kind in ('thin', 'mus') else .0072
        for s in (1, -1):
            if kind == 'mus': P = [face_(s * .0015, m + .0095), face_(s * .0120, m + .0085), face_(s * .0230, m + .0030), face_(s * .0330, m + .0055, .0040), face_(s * .0395, m + .0125, .0050)]      # 八字鬍，尾端往上翹
            else: P = [face_(s * .0020, m + .0110), face_(s * .0130, m + .0085), face_(s * .0245, m - .0010), face_(s * (.0300 if kind != 'thin' else .036), m - .012, .0030), face_(s * .0310, m - .026, .0040)]
            L(P, th * w, h=.55, n=18, root=.6)
FR = dict(  # 額前與鬢邊的髮綹：([四個控制點], 寬)
    hero=[([(-.012, -.060, .112), (-.030, -.098, .090), (-.046, -.104, .056), (-.047, -.098, .026)], .0225), ([(.006, -.062, .114), (-.004, -.104, .092), (-.016, -.108, .056), (-.026, -.103, .029)], .0215), ([(.018, -.060, .113), (.028, -.100, .090), (.024, -.106, .058), (.012, -.103, .032)], .0195), ([(.030, -.054, .110), (.052, -.088, .084), (.062, -.090, .046), (.057, -.086, .016)], .0225), ([(-.036, -.048, .108), (-.062, -.076, .078), (-.075, -.072, .038), (-.073, -.068, .004)], .0215)],
    part=[],
    side=[([(.026, -.058, .114), (.004, -.100, .094), (-.034, -.102, .062), (-.068, -.080, .024)], .0270), ([(.032, -.056, .112), (.058, -.084, .080), (.076, -.070, .038), (.086, -.046, -.010)], .0220), ([(-.016, -.060, .114), (-.056, -.080, .080), (-.086, -.042, .030), (-.090, -.030, -.030)], .0220), ([(.022, -.060, .114), (.014, -.104, .086), (-.004, -.108, .056), (-.022, -.103, .036)], .0160)],
    bangs=[([(x * .55, -.056, .114), (x * .90, -.098 + abs(x) * .20, .090), (x * 1.02, -.105 + abs(x) * .36, .058), (x * 1.04, -.102 + abs(x) * .40, .030 - .06 * abs(x))], .0165) for x in (-.060, -.042, -.024, -.006, .012, .030, .048, .064)],
    wisp=[([(.004, -.074, .098), (.006, -.098, .078), (-.002, -.102, .060), (-.010, -.100, .044)], .0070), ([(-.022, -.070, .096), (-.032, -.092, .074), (-.042, -.091, .054), (-.048, -.086, .036)], .0060)])
def sidelocks(ch, hd, kind):
    for s in (1, -1):
        if kind == 'hero': lock(ch, hd, [(s * .070, -.036, .072), (s * .092, -.038, .032), (s * .0955, -.040, -.014), (s * .084, -.046, -.060)], .0210); lock(ch, hd, [(s * .078, -.004, .062), (s * .099, -.007, .020), (s * .100, -.009, -.022), (s * .091, -.016, -.050)], .0170)
        if kind == 'part': lock(ch, hd, [(s * .003, -.066, .112), (s * .030, -.092, .090), (s * .064, -.080, .050), (s * .088, -.044, .004)], .0275, h=.30); lock(ch, hd, [(s * .028, -.064, .108), (s * .066, -.066, .076), (s * .094, -.030, .026), (s * .093, -.020, -.036)], .0215, h=.34)
        if kind == 'wisp': lock(ch, hd, [(s * .066, -.046, .058), (s * .083, -.049, .026), (s * .0865, -.050, -.008), (s * .081, -.053, -.040)], .0052, root=.8)
def style(ch, hd, b, p, c):
    """依造型名稱長出整頭頭髮；回傳髮帽（帽子要用）"""
    k = c.get('hair', 'queue'); H = hd.H; hk = hd.k; th = c.get('hairthick', .010); hairtile(ch, p); q0 = H + A([0, .1005, -.050]) * hk; hd.J['queue'], hd.J['tail'] = q0, q0 - A([0, 0, .2]); hd.nape = ray(hd.sdf, H, nz(A([[0, .90, -.44]])), .2, 40)[0] + A([0, th * hk + c.get('qw', .0205) * .45, 0]); hd.nape[2] = q0[2]; qk = dict(L=c.get('qlen', .44), w=c.get('qw', .0205), n=c.get('qn', 12), tip=c.get('qtip', 'cord')); cap = None
    if k in ('queue', 'coil'):
        cap = Cap(hd, c.get('line', 'shaved'), th, (0, .93, -.30), recede=0).natural(); cap.add(ch, p); hd.roots = cap.roots(p, stubble=p.get('stubble', .8))
        if k == 'queue': braid(ch, hd, q0, **qk)
        else: ropecoil(ch, hd)
    elif k == 'bun': cap = Cap(hd, 'full', th, (0, .95, .28), recede=-.004); cap.add(ch, p); hd.roots = cap.roots(p); sidelocks(ch, hd, 'part'); snake_bun(ch, hd, p); sidelocks(ch, hd, 'wisp')
    elif k in ('hero', 'side', 'bangs'): cap = Cap(hd, 'full', th + .001, (0, .93, -.30)); cap.add(ch, p); hd.roots = cap.roots(p); [lock(ch, hd, P, w) for P, w in FR[k]]; sidelocks(ch, hd, 'hero' if k != 'side' else 'wisp'); braid(ch, hd, q0, **qk)
    elif k == 'back': cap = Cap(hd, 'full', th, (0, .96, -.18), recede=-.002, grooves=30, groove=.0005, part=1.); cap.add(ch, p); hd.roots = cap.roots(p); sidelocks(ch, hd, 'wisp')
    elif k == 'short': cap = Cap(hd, c.get('line', 'man'), th * .6, (0, .2, .98), grooves=34, groove=.0016); cap.add(ch, p); hd.roots = cap.roots(p, .010)
    return cap
