# 臉：符號距離場捏出頭骨、顴骨、下顎、鼻、唇、眼窩；底色與皺紋畫在貼圖，眼與嘴是可換格的貼片
import numpy as np, math, cairo, cv2
from form import *
from mesh import gridT
from paint import *
# 每一項 0 是中間值。w 臉寬、long 下半臉長、jaw 下顎角寬、chin 下巴寬、chinl 下巴長、chinp 下巴前突、zyg 顴骨、cheek 頰肉（負是凹陷）、
# brow 眉骨、sock 眼窩深、nb 鼻樑高、nl 鼻長、nw 鼻翼寬、nt 鼻頭大、hump 駝峰、lipu/lipl 唇厚、muz 嘴部前突、bag 眼袋、jowl 嘴邊肉、dchin 雙下巴、
# slim 下半臉往下巴收窄（女生、少年）、fore 額頭飽滿、flat 後腦扁、cran 頭頂高、ear 耳大、lobe 耳垂長、fold 法令紋深
FACE = dict(w=0., long=0., jaw=0., chin=0., chinl=0., chinp=0., zyg=0., cheek=0., brow=0., sock=0., nb=0., nl=0., nw=0., nt=0., hump=0., lipu=0., lipl=0., muz=0., bag=0., jowl=0., dchin=0., fore=0., flat=0., cran=0., ear=0., lobe=0., fold=0., child=0., slim=0., cx=.0405, ez=-.0045, mz=-.0725)
def headsdf(b, J, F, detail=True):
    H = J['HC']; k = b['hk']; f = F; ch = f['child']; nz_ = -.0385 - .0050 * f['nl'] + .0060 * ch; sx = 1 + .055 * f['w']
    def d(p):
        q = (p - H) / k; x = np.abs(q[..., 0]) / sx; y = q[..., 1]; z = q[..., 2]; lo = 1 + .085 * f['long'] - .10 * ch; z = np.where(z < 0, z / lo, z / (1 + .05 * f['cran'])); y = np.where(y > .02, .02 + (y - .02) / (1 - .06 * f['flat']), y); x = x / (1 - (.035 + .150 * f['slim']) * ss(.012, -.116, z)); m = np.stack([x, y, z], -1); c = lambda *a: ell(m, *a)
        r = c((0, .020, .038), (.0900, .1030, .0930)); r = smin(r, c((0, -.040, .052), (.066, .052 + .004 * f['fore'], .056)), .030); r = smin(r, c((0, -.014, -.030), (.0725, .0745, .0860)), .045)
        gx = .0440 + .0100 * f['jaw'] - .004 * ch - .004 * f['slim']; gm = (gx * .70 + .004, -.0300, -.0870 - .0030 * f['jaw'] - .0030 * f['chinl'] + .006 * ch); r1 = .0165 + .0020 * f['jaw']; j0 = cone(m, (gx, .010, -.0540 - .0060 * f['jaw']), gm, .0175 + .0035 * f['jaw'], r1); j1 = cone(m, gm, (.0095 + .0060 * f['chin'], -.0575 - .004 * f['chinp'], -.1030 - .0060 * f['chinl'] + .010 * ch), r1, .0160 + .0025 * f['chin']); r = smin(r, smin(j0, j1, .012), .040); r = smin(r, c((0, -.0628 - .0055 * f['chinp'], -.1025 - .0070 * f['chinl'] + .010 * ch), (.0185 + .0050 * f['chin'], .0170, .0165)), .022)
        r = smin(r, c((.0465 + .0035 * f['zyg'], -.0530 - .0025 * f['zyg'], -.0215), (.0260, .0230 + .0030 * f['zyg'], .0165)), .026)
        ck = f['cheek'] + .7 * ch
        if ck > 0: r = smin(r, c((.0380 + .002 * ck, -.0520 - .0015 * ck, -.0560), (.0270 + .004 * ck, .0270 + .004 * ck, .0270 + .003 * ck)), .026)
        if ck < 0: r = smax(r, -c((.0640, -.0620, -.0590), (.0200, .0190 - .006 * ck, .0280)), .042)
        r = smin(r, c((0, -.0635 - .0025 * f['muz'], -.0740), (.0330, .0272 + .0025 * f['muz'], .0225)), .032)
        r = smin(r, c((.0360, -.0560, -.0500), (.0240, .0215, .0270)), .034)
        if f['dchin'] > 0: r = smin(r, c((0, -.0360, -.1130), (.036, .030, .012 + .008 * f['dchin'])), .024)
        if f['jowl'] > 0: r = smin(r, c((.0440, -.0400, -.0860), (.0170, .0220, .0080 + .0070 * f['jowl'])), .030)
        if not detail: return r * k
        br = .5 + f['brow'] - .5 * ch; r = smin(r, cone(m, (.0140, -.0850 - .0022 * br, .0165), (.0540, -.0660 - .0014 * br, .0150), .0080 + .0012 * br, .0085), .018)
        so = .55 + f['sock']; r = smax(r, -c((.0400, -.1105 + .0050 * so, -.0050), (.0235, .0230, .0130)), .020); r = smin(r, c((f['cx'], -.0700, f['ez'] - .0005), (.0185, .0190, .0150)), .009)
        nb = f['nb'] - .7 * ch; bx = (0, -.0850 - .0022 * nb, .0070); tp = (0, -.1010 - .0024 * nb - .001 * f['nt'], nz_ + .0050); r = smin(r, cone(m, bx, tp, .0062 + .0006 * nb, .0078 + .0008 * f['nt']), .013)
        if f['hump']: r = smin(r, c((0, -.0935 - .002 * nb, -.0130), (.0060, .0030 + .0035 * f['hump'], .0110)), .008)
        r = smin(r, c((0, -.1030 - .0024 * nb, nz_), (.0090 + .0015 * f['nt'], .0082 + .0012 * f['nt'], .0076 + .0010 * f['nt'])), .007); wn = 1 + .16 * f['nw'] - .10 * ch; r = smin(r, c((.0100 * wn, -.0925, nz_ - .0030), (.0062 * wn, .0085, .0066)), .0055); r = smin(r, c((0, -.0950, nz_ - .0075), (.0060, .0080, .0040)), .006)
        mz = f['mz']; r = smin(r, cone(m, (0, -.0915 - .0035 * f['muz'], mz + .0042), (.0135, -.0855 - .0030 * f['muz'], mz + .0018), .0034 + .0012 * f['lipu'], .0020), .0055); r = smin(r, cone(m, (0, -.0905 - .0035 * f['muz'], mz - .0052), (.0110, -.0855 - .0030 * f['muz'], mz - .0030), .0042 + .0013 * f['lipl'], .0022), .0060); r = smax(r, -cone(m, (0, -.0985 - .0035 * f['muz'], mz - .0002), (.0170, -.0905 - .003 * f['muz'], mz + .0010), .0022, .0010), .0030)
        if f['bag'] > 0: r = smin(r, c((f['cx'] - .001, -.0830, f['ez'] - .0165), (.0155, .0044 + .0016 * f['bag'], .0052)), .010)
        if f['fold'] > 0: r = smax(r, -cone(m, (.0165, -.0960, nz_ - .001), (.0315, -.0830, mz + .002), .0005 + .0008 * f['fold'], .0004 + .0006 * f['fold']), .006)
        return r * k
    return d
def warpu(U): a = 2 * np.pi * (U - .5); return a - .50 * np.sin(a) * np.cos(a / 2) ** 2          # 正面經線加密
def warpv(V): return .02 + (np.pi - .04) * (V - .085 * np.sin(2 * np.pi * (V - .13)) * ss(0, .2, V) * ss(1, .8, V))
def dirs(U, V): l, q = warpu(U), warpv(V); return np.stack([np.sin(l) * np.sin(q), -np.cos(l) * np.sin(q), np.cos(q)], -1)
class Head:
    def __init__(s, b, J, F, nu=150, nv=130):
        s.b, s.J, s.F = b, J, F; s.k = b['hk']; s.H = J['HC']; s.sdf = headsdf(b, J, F); s.soft = headsdf(b, J, {**F, 'cheek': max(0., F['cheek']), 'zyg': F['zyg'] * .15, 'jowl': 0., 'muz': 0., 'brow': 0.}, False); u, v = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1); s.U, s.V = np.meshgrid(u, v, indexing='ij'); D = dirs(s.U, s.V); s.P = ray(s.sdf, s.H, D, .24, 40); s.P[-1] = s.P[0]; s.N = s.normal(s.P); s.nu, s.nv = nu, nv
    def normal(s, P):
        """臉部法線：細節與大塊面折衷，明暗才乾淨"""
        g = grad(s.sdf, P, .0012 * s.k); h = nz(grad(s.soft, P, .013 * s.k)); sp = nz((P - (s.H + A([0, .012, .004]))) * A([1, 1, .74])); q = (P - s.H) / s.k; m = ss(.02, -.05, q[..., 1]); ck = ss(.026, .042, np.abs(q[..., 0])) * ss(-.006, -.024, q[..., 2]); d = 1 - (.70 + .24 * ck) * m; return nz(g * d[..., None] + (h * .30 + sp * .38) * m[..., None] + (h * .10 + sp * .16) * (ck * m)[..., None])      # 頰側只留大塊面
    def q(s, P): return (P - s.H) / s.k
def add_head(ch, hd, b, p):
    P, N, U, V = hd.P, hd.N, hd.U, hd.V; T = gridT(*P.shape[:2]); n = np.cross(P.reshape(-1, 3)[T[:, 1]] - P.reshape(-1, 3)[T[:, 0]], P.reshape(-1, 3)[T[:, 2]] - P.reshape(-1, 3)[T[:, 0]]); T = T if (n * N.reshape(-1, 3)[T].sum(1)).sum() > 0 else T[:, ::-1]; q = hd.q(P); fr = ss(.04, -.05, q[..., 1]) * ss(.10, .06, q[..., 2]); ch.add(P, T, np.stack([U, V], -1), 'head', 'head', N=N, mk=1., tag='face', imp=3.6, ao=.55, grp='head').update(tile2='headfar', nw=.030); ch.tile('headfar', 84, 84, lambda w, h, ctx: paint_far(hd, b, p, w, h, getattr(hd, 'roots', None)))
    ch.tile('head', *p.get('headpx', (430, 400)), lambda w, h, ctx: paint_head(hd, b, p, w, h, getattr(hd, 'roots', None))); add_ears(ch, hd, b, p)
def add_ears(ch, hd, b, p):
    H, k, F = hd.H, hd.k, hd.F; e = 1 + .16 * F['ear'] - .08 * F['child']; lb = F['lobe']
    for s in (1, -1):
        sx = (1 + .055 * F['w']); o0 = ray(hd.sdf, H + A([0, .016, -.012]) * k, A([[s, .06, 0.]]) / 1.0018, .2)[0]; oo = nz(A([s * 1., -.28, .06])); uu = nz(A([s * .05, .15, 1.])); uu = nz(uu - oo * (uu @ oo)); fr = np.cross(uu, oo); fr = fr if fr[1] < 0 else -fr    # fr 朝前
        ol = lambda u, f: smin(np.hypot(u - .0095, f + .0030) - .0165, np.hypot(u + .0145 + .0040 * lb, f - .0015) - (.0088 + .0010 * lb), .013)      # 外形：上圓下垂的蛋形
        tt = np.linspace(0, 2 * np.pi, 121); rr = np.linspace(0, .04, 400)[:, None]; R0 = rr[np.argmax(ol(np.cos(tt)[None] * rr, np.sin(tt)[None] * rr) > 0, axis=0), 0]
        def ear(U_, V_):
            t = 2 * np.pi * U_; r = V_; R = np.interp(t, tt, R0) * e; u, f = np.cos(t) * r * R, np.sin(t) * r * R; un, fn_ = u / e, f / e; top = ss(-.016, -.004, un); z = .0088 + .0016 * np.clip(-fn_ / .016, 0, 1) - .0085 * np.exp(-((fn_ - .0015) / .0072) ** 2 - ((un + .0005) / .0092) ** 2)      # 耳甲凹下
            z = z + .0026 * np.exp(-((r - .90) / .085) ** 2) * top * ss(1.15, .70, np.sin(t) + .3 * (np.cos(t) < .2)) + .0022 * np.exp(-((r - .60) / .11) ** 2) * top * ss(.35, -.2, np.sin(t)) + .0032 * np.exp(-((fn_ - .0100) / .0030) ** 2 - ((un + .0020) / .0042) ** 2) + .0014 * np.exp(-((fn_ - .001) / .006) ** 2 - ((un + .0175) / .006) ** 2); return o0 + (uu * u[..., None] + fr * f[..., None] + oo * z[..., None]) * k
        q = ch.surf(ear, 48, 18, 'ear', 'head', mk=1., tag='ear', out=o0 - oo * .05, grp='ear%d' % s, imp=1.7, ao=.8); P, T = q['P'], q['T']; r = np.repeat(np.linspace(0, 1, 19)[None], 49, 0).ravel(); back = P - oo * ((.0034 * ss(1., .90, r) + .0100 * (1 - r) ** 1.4)[:, None]) * k; ch.add(back, T[:, ::-1], q['UV'] * [1, 0] + [0, .999], 'ear', 'head', mk=1., tag='ear', grp='ear%d' % s, imp=1.7, ao=.8)
        hd.lobe = getattr(hd, 'lobe', {}); hd.lobe[s] = (o0 + (uu * (-.0195 - .0045 * lb) * e + fr * .0015 + oo * .0104) * k, oo, uu, fr); hd.eartop = getattr(hd, 'eartop', {}); hd.eartop[s] = (o0, oo, uu, fr, e)
    ch.tile('ear', 70, 60, lambda w, h, ctx: paint_ear(p, w, h))
def paint_ear(p, w, h):
    U, V = grid(w, h); sk = p['skin']; c, s = np.cos(2 * np.pi * U), np.sin(2 * np.pi * U); red = shift(sk, -11, 1.38, .94); dk = shift(sk, -10, 1.42, .72); im = np.tile(mix(sk, red, .30), (h, w, 1)); im = mix(im, im * 0 + dk, np.exp(-((V - .16) / .20) ** 2) * .60); im = mix(im, im * 0 + dk, np.exp(-((V - .76) / .060) ** 2) * ss(-.7, .0, c) * ss(.5, -.1, s) * .40); im = mix(im, im * 0 + shift(sk, 3, .8, 1.07), np.exp(-((V - .90) / .06) ** 2) * ss(-.5, .3, c) * .40); im = mix(im, im * 0 + red, np.exp(-((V - .75) / .3) ** 2) * ss(-.6, -.95, c) * .45)
    for a, r in p.get('earholes', ()): im = mix(im, im * 0 + dk * .5, np.exp(-(((U - a + .5) % 1 - .5) / .009) ** 2 - ((V - r) / .032) ** 2) * .95)
    return im
def paint_head(hd, b, p, w, h, hair):
    """底色：額黃、頰鼻耳紅、下顎偏青，再加眼窩、鼻側、唇下的柔和陰影、皺紋、斑、鬍渣"""
    U, V = grid(w, h); i, j = U * hd.nu, V * hd.nv; Q = np.stack([map_coordinates(hd.q(hd.P)[..., c], [i, j], order=1, mode='nearest') for c in range(3)], -1); x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]; F = hd.F; lo = 1 + .085 * F['long'] - .10 * F['child']; zz = np.where(z < 0, z / lo, z); ax = np.abs(x) / (1 + .055 * F['w']); sk = p['skin']; im = np.tile(sk, (h, w, 1)); fr = ss(-.015, -.060, y); S = lambda *a: im * 0 + shift(sk, *a); g = lambda cx, cz, rx, rz: np.exp(-((ax - cx) / rx) ** 2 - ((zz - cz) / rz) ** 2); n = pnoise(h, w, 9, 9, 3); m = pnoise(h, w, 2.5, 2.5, 4); nz_ = -.0385 - .0050 * F['nl'] + .0060 * F['child']; mz, ez, cx = F['mz'], F['ez'], F['cx']; old = p.get('old', 0.); bl = p.get('blush', .5); male = p.get('beardshade', 0.); tan = p.get('tan', .0)
    im = mix(im, S(4, .92, 1.03), np.clip(ss(.015, .05, zz) * .30 + .10 * n, 0, .5)); im = mix(im, S(-10, 1.42, .97), np.clip(g(.043, -.044, .030, .021) * bl * .80 * fr * (1 + .12 * m), 0, .9)); im = mix(im, S(-10, 1.40, .95), np.clip((g(0, nz_ + .001, .012, .010) * (.34 + .5 * p.get('nosered', 0)) + g(0, -.102, .016, .010) * .22) * fr, 0, .8))
    if tan: im = mix(im, S(-7, 1.30, .86), np.clip((g(.040, -.026, .034, .013) + g(0, -.018, .016, .022) + g(0, .030, .05, .02) * .6) * tan * fr, 0, .7))
    sh = lambda a: np.clip(a * fr, 0, 1); dk = S(-9, 1.32, .80); dk2 = S(-10, 1.42, .66)
    im = mix(im, dk, sh(g(cx - .016, ez + .008, .011, .012) * (.42 + .25 * F['sock']) + g(cx + .002, ez + .012, .024, .006) * (.26 + .20 * F['sock']))); im = mix(im, dk, sh(np.exp(-((ax - .0092 - .0030 * ss(-.005, nz_, zz)) / .0050) ** 2) * ss(ez + .012, ez - .002, zz) * ss(nz_ - .004, nz_ + .006, zz) * (.30 + .08 * F['nb'])))
    im = mix(im, dk2, sh(g(0, nz_ - .0098, .0100, .0036) * .62)); nw = 1 + .16 * F['nw'] - .10 * F['child']; im = mix(im, dk2, sh(np.exp(-((ax - .0056 * nw) / .0026) ** 2 - ((zz - nz_ + .0078) / .0019) ** 2) * .80)); im = mix(im, dk2, sh(np.exp(-((np.hypot((ax - .0098 * nw) / 1.0, (zz - nz_ + .0025) / 1.05) - .0074 * nw) / .0013) ** 2) * ss(.010 * nw, .0125 * nw, ax) * .30))   # 鼻孔、鼻翼
    im = mix(im, S(3, .70, 1.09), sh((np.exp(-(ax / .0036) ** 2) * ss(nz_ - .001, nz_ + .010, zz) * ss(.012, -.006, zz) * .38 + g(0, nz_ + .0025, .0050, .0042) * .40))); im = mix(im, S(3, .78, 1.06), sh(g(.036, -.028, .016, .007) * .26 + g(0, .040, .036, .018) * .22 + g(0, -.100, .010, .006) * .16)); im = mix(im, dk, sh(g(0, mz - .0128, .013, .0034) * .42 + np.exp(-((ax - .0030) / .0014) ** 2) * ss(nz_ - .009, nz_ - .012, zz) * ss(mz + .006, mz + .010, zz) * .10))
    im = mix(im, dk, ss(-.090, -.122, zz) * .40 + np.clip(ss(-.055, -.10, zz) * ss(.045, .068, ax) * .30, 0, 1))
    if male: im = mix(im, im * A([.80, .87, .93]), np.clip((ss(-.052, -.072, zz) * ss(.004, .020, np.hypot(ax, zz - mz)) * ss(.02, -.02, y) * (1 - .35 * g(.040, -.050, .016, .014)) + g(0, mz + .012, .024, .006) * .6) * male * (.9 + .12 * m), 0, .85)); from_ = __import__('hairs').isonoise(Q, .00055, 12); st = np.clip(from_ - .6, 0, 1.4); im = mix(im, im * .70, np.clip(st * male * .30 * ss(-.056, -.076, zz) * ss(.02, -.02, y), 0, .35))
    ln = lambda P_, wd: np.min([np.hypot(ax - a, zz - c) / wd for a, c in spline(P_)(np.linspace(0, 1, 46))], 0)
    def crease(P_, wd, a, both=True): nonlocal im; d = ln(P_, wd); im = mix(im, dk2, np.clip(np.exp(-d ** 2) * a * fr, 0, 1)); d2 = ln([(a_ + .0016, c_ - .0012) for a_, c_ in P_], wd * 1.6); im = mix(im, S(3, .8, 1.07), np.clip(np.exp(-d2 ** 2) * a * .35 * fr * (d > 1.2), 0, 1))
    ng = max(F['fold'], old * .8); wr = p.get('wrinkle', old)
    if ng > .02: crease([(.0150, nz_ + .001), (.0245, -.055), (.0315, mz + .003), (.0325, mz - .008)], .0019, .48 * min(1, ng))
    if wr > .02:
        crease([(cx - .016, ez - .0150), (cx - .002, ez - .0185), (cx + .015, ez - .0145)], .0014, .34 * wr); crease([(cx - .012, ez - .0220), (cx + .002, ez - .0245), (cx + .014, ez - .0215)], .0013, .16 * wr)
        for a, c, e_ in ((.004, .009, .85), (-.0025, .011, 1.), (-.009, .008, .8)): crease([(cx + .0265, ez + a), (cx + .0265 + c * .5, ez + a * 1.5), (cx + .0265 + c, ez + a * 2.1)], .0011, .32 * wr * e_)
        r_ = np.random.default_rng(p.get('seed', 1) + 17)
        for q, a, s_ in ((.043, .44, .030), (.0545, .50, .040), (.0665, .34, .027)):      # 抬頭紋：左右不完全對稱、有深淺
            for sd in (1, -1): e1, e2 = r_.uniform(.8, 1.15), r_.uniform(-.0012, .0012); d = np.min([np.hypot(x - a_, zz - c_) / (.0016 * (1.15 - .8 * u_)) for u_, (a_, c_) in zip(np.linspace(0, 1, 40), spline([(sd * s_ * .04, q + e2), (sd * s_ * .38 * e1, q + .0014 + e2), (sd * s_ * .72 * e1, q + .0006), (sd * s_ * e1, q - .0026)])(np.linspace(0, 1, 40)))], 0); im = mix(im, dk2, np.clip(np.exp(-d ** 2) * a * .60 * wr * fr * (.8 + .25 * m), 0, 1))
        crease([(.0050, .0150), (.0060, .0210), (.0050, .0270)], .0013, .34 * wr); crease([(.0230, mz + .001), (.0265, mz - .006), (.0270, mz - .014)], .0014, .28 * wr); crease([(.050, -.020), (.054, -.045), (.047, -.070)], .0036, .15 * wr * max(0, -F['cheek'] + .3))
    if p.get('spots'):
        r = np.random.default_rng(p.get('seed', 1) + 5)
        for _ in range(int(p['spots'])): a = r.uniform(-.075, .075); c = r.uniform(-.045, .075); rr = r.uniform(.0014, .0038); im = mix(im, S(-4, 1.35, .74), np.clip(ss(1.25, .7, np.hypot((x - a) / rr, (zz - c) / rr / 1.2) + .15 * m) * r.uniform(.25, .55) * fr, 0, 1))
    if p.get('freckle'): r = np.random.default_rng(p.get('seed', 1) + 6); im = mix(im, S(-6, 1.4, .80), np.clip(sum(np.exp(-(((x - r.normal(s_ * .036, .016)) ** 2 + (zz - r.normal(-.026, .008)) ** 2) / r.uniform(.0006, .0011) ** 2)) for s_ in (1, -1) for _ in range(p['freckle'])) * .55 * fr, 0, .6))
    for a, c, rr in p.get('moles', ()): im = mix(im, im * 0 + shift(sk, -6, 1.2, .36), ss(1.2, .7, np.hypot(x - a, zz - c) / rr) * .9)
    lc = p.get('lipc', shift(sk, -13, 1.35, .84)); lp = p.get('lipk', .55); mw = p.get('mw', .0135); u_ = np.clip(1 - (ax / (mw * 1.02)) ** 2, 0, 1); up = ss(0, .0012, (zz - mz)) * ss(.0046 + .0016 * F['lipu'], .0034 + .0012 * F['lipu'], (zz - mz) / np.maximum(u_ ** .6 * (1 - .20 * np.exp(-(ax / .0028) ** 2)), .05)); dn = ss(0, .0012, (mz - zz)) * ss(.0068 + .0020 * F['lipl'], .0050 + .0016 * F['lipl'], (mz - zz) / np.maximum(u_ ** .5, .05)); im = mix(im, im * 0 + lc * .94, sh(up * lp)); im = mix(im, im * 0 + lc, sh(dn * lp * .92)); im = mix(im, np.clip(im * 1.12 + .03, 0, 1), sh(g(0, mz - .0040, .0060, .0014) * lp * .8))
    if callable(hair): im = hair(im, x, y, z, Q)
    if p.get('hatshade'): im = mix(im, im * A([.82, .77, .82]), ss(.030, .064, z) * p['hatshade'])
    return im
# ---- 五官貼片：1024x640；上半四格眼（睜、半、閉、笑），下半四格嘴（抿、小開、大開、圓）
EYE = dict(w=.0200, h=.0098, lo=.0062, tilt=.06, skew=.15, sq=.62, hood=.0, crease=.5, lash=1., flick=.2, ir=.0092, iris='#4a2f1e', white='#f6f0e6', look=0., bagl=0., lower=.5, shade=.35)
BROW = dict(w=.0052, len=.0215, z=.0225, arch=.0035, tilt=.0, gap=0., taper=.55, bushy=.5, a=.92)
def boxes(F): lo = 1 + .085 * F['long'] - .10 * F['child']; return dict(eye=(-.080, .080, F['ez'] + .0535, F['ez'] - .0265), mouth=(-.030, .030, (F['mz'] + .0215) * lo, (F['mz'] - .0235) * lo))
def facesheet(p, F, W=1024, Hh=640, q=2):
    e = {**EYE, 'cx': F['cx'], **p.get('eye', {})}; bw = {**BROW, **p.get('browd', {})}; sk = p['skin']; hc = p.get('brow', p['hair']); dark = shift(p['hair'] if p['hair'].mean() < .45 else h2('#4a3c36'), 0, 1., .75); lk = np.minimum(dark, .22); sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * q, Hh * q); zt, zb = .0535, -.0265; sc = 512 / .160; I = h2(e['iris']) if isinstance(e['iris'], str) else e['iris']; wh = h2(e['white']); dk = shift(sk, -10, 1.45, .58); rnd = np.random.default_rng(p.get('seed', 1))
    for fi in range(4):
        ox, oy = (fi % 2) * 512, (fi // 2) * 256
        for s in (1, -1):
            c = cairo.Context(sf); c.scale(q, q); c.rectangle(ox, oy, 512, 256); c.clip(); c.translate(ox + 256, oy); c.scale(sc, -256 / (zt - zb)); c.translate(0, -zt); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); cx = e['cx'] * s; w_ = e['w']; op = (1., .42, 0., -1.)[fi]; xs = np.linspace(-1, 1, 49); t = (xs + 1) / 2; tl = math.tan(e['tilt']); bump = lambda t, k: (np.clip(4 * t * (1 - t), 0, 1)) ** k
            hd = e['hood']; uh = e['h'] * (1 - .26 * hd); up0 = uh * bump(t, e['sq']) * (1 + e['skew'] * (t - .5) * 2 - .50 * hd * ss(.45, 1., t)); lo0 = -e['lo'] * bump(t, .80) * (1 + .25 * (t - .5) * 2); base = xs * w_ * tl; X = cx + s * xs * w_
            up = up0 * max(op, 0) + (lo0 * .55) * (1 - max(op, 0)) if op < 1 else up0; low = lo0 * (1. if op > 0 else .9); U_ = [(a, b) for a, b in zip(X, base + up)]; L_ = [(a, b) for a, b in zip(X, base + low)]; poly = lambda Q: (c.new_path(), c.move_to(*Q[0]), [c.line_to(*r) for r in Q[1:]])
            # 眼窩與眼皮的柔和暗部
            if e['shade']:
                for k_ in range(5): z0 = e['h'] * (1.05 + .20 * k_); g = [(a, b + z0 * bump(tt, .5) * .72) for a, b, tt in zip(cx + s * xs * w_ * 1.10, base, t)]; rgb(c, dk, .045 * e['shade'] / .35); poly(U_ + g[::-1]); c.close_path(); c.fill()
            if op > 0:
                c.save(); poly(U_ + L_[::-1]); c.close_path(); c.clip_preserve(); rgb(c, wh); c.fill(); ix = cx + e['look'] * w_ * .3; iz = base[24] + (uh - e['lo']) * .5 * .55; ir = e['ir']
                for a_, k_ in ((.30, 1.0), (.20, .80)): rgb(c, h2('#b89a90'), a_ * .5); c.new_path(); c.arc(cx - s * w_ * 1.02, base[0], w_ * .36 * k_, 0, 7); c.fill(); c.arc(cx + s * w_ * 1.02, base[-1], w_ * .36 * k_, 0, 7); c.fill()
                c.save(); c.translate(ix, iz); c.scale(ir, ir * 1.06); g = cairo.LinearGradient(0, 1, 0, -1); [g.add_color_stop_rgb(a_, *np.clip(k_, 0, 1)) for a_, k_ in ((0, I * .30), (.42, I * .72), (.75, shift(I, 5, 1.05, 1.35)), (1, shift(I, 8, 1.0, 1.75)))]; c.new_path(); c.arc(0, 0, 1, 0, 7); c.set_source(g); c.fill(); rgb(c, I * .18, .9); c.set_line_width(.17); c.arc(0, 0, .92, 0, 7); c.stroke(); rgb(c, I * .10); c.new_path(); c.arc(0, .02, .46, 0, 7); c.fill(); c.restore()
                rgb(c, A([.26, .18, .26]), .42); sh = uh * .34; poly(U_ + [(a, b - sh) for a, b in U_[::-1]]); c.close_path(); c.fill()     # 上眼瞼落在眼球上的影
                rgb(c, A([1, 1, 1.])); c.new_path(); c.save(); c.translate(ix - ir * .30, iz + ir * .34); c.scale(ir * .25, ir * .29); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill(); rgb(c, A([1, 1, 1.]), .62); c.new_path(); c.arc(ix + ir * .36, iz - ir * .42, ir * .12, 0, 7); c.fill(); c.restore()
                rgb(c, mix(lk, sk, .30), .80 * e['lower'] + .25); c.set_line_width(.00085); poly(L_[14:47]); c.stroke()
                th = .0021 * e['lash'] * (.30 + 1.15 * ss(0, .62, t)) * (1 - .55 * ss(.86, 1., t)); tip = (cx + s * w_ * (1.05 + .20 * e['flick']), base[-1] + up0[-1] + .0045 * e['flick'] - .0018 * hd); rgb(c, lk); poly(U_ + [tip] + [(a, b + q_) for a, b, q_ in zip(X[::-1], (base + up)[::-1], th[::-1])]); c.close_path(); c.fill()
                c.set_line_width(.0010); rgb(c, lk, .75); c.new_path(); c.move_to(*U_[2]); c.curve_to(cx - s * w_ * 1.0, base[0] + .0002, cx - s * w_ * 1.05, base[0] - .0010, cx - s * w_ * 1.10, base[0] - .0022); c.stroke()     # 內眼角的蒙古褶
                cr = e['crease']
                if cr > 0: y = .0026 + .0024 * cr - .0020 * hd; rgb(c, dk, .40 + .35 * cr); c.set_line_width(.0009); poly([(a, b + y * (.65 + .5 * tt) + .0004) for (a, b), tt in list(zip(U_, t))[int(16 - 12 * cr):46]]); c.stroke()
                if hd > .1: rgb(c, dk, .55 * hd); c.set_line_width(.0012); poly([(a, b + .0030 + .0006 * tt) for (a, b), tt in list(zip(U_, t))[10:]] + [(cx + s * w_ * 1.16, base[-1] - .0030 * hd)]); c.stroke()
            else:
                sg = -1 if fi == 2 else 1; K = [(a, b) for a, b in zip(X, base + (-e['lo'] * .35 if sg < 0 else e['h'] * .10) + sg * (e['lo'] * .62 if sg < 0 else e['h'] * .52) * bump(t, .75))]; th = .0019 * e['lash'] * (.45 + .9 * ss(0, .6, t)) * (1 - .5 * ss(.85, 1, t)); rgb(c, lk); poly(K + [(a, b + q_) for (a, b), q_ in list(zip(K, th))[::-1]]); c.close_path(); c.fill(); rgb(c, dk, .45); c.set_line_width(.0009); poly([(a, b + .0060) for a, b in K][8:42]); c.stroke()
                if fi == 3: rgb(c, dk, .40); poly([(a, base[i] - e['lo'] * .95 - .0012 * bump(t[i], .8)) for i, a in enumerate(X)][8:44]); c.stroke()
            # 眉：底形加一根根的眉毛
            dz = (0, -.0012, -.0024, .0018)[fi]; n = 30; Q = []
            for i in range(n + 1): u = i / n; Q.append((cx + s * ((-.90 + 1.95 * u) * bw['len'] + bw['gap']), F['ez'] * 0 + bw['z'] + dz + bw['arch'] * math.sin(math.pi * min(1, u * .88 + .06)) + bw['tilt'] * (u - .4), bw['w'] * (math.sin(math.pi * (.15 + .82 * u))) ** .60 * (1.15 - bw['taper'] * u)))
            rgb(c, hc, bw['a'] * .80); poly([(a, b + k_ / 2) for a, b, k_ in Q] + [(a, b - k_ / 2) for a, b, k_ in Q[::-1]]); c.close_path(); c.fill(); bu = bw['bushy']
            for i in range(int(46 * (.5 + bu))):
                u = (i * .618) % 1; j = min(n - 1, int(u * n)); a, b, k_ = Q[j]; r = rnd.uniform(-.5, .5); an = math.radians(62 - 58 * u + rnd.uniform(-8, 8)); l = k_ * (.45 + .45 * bu) * rnd.uniform(.7, 1.15); rgb(c, hc * rnd.uniform(.75, 1.05), bw['a'] * .8); c.set_line_width(.00075); c.new_path(); c.move_to(a, b + r * k_ * .8); c.line_to(a + s * math.cos(an) * l, b + r * k_ * .8 + math.sin(an) * l * (.75 if r > 0 else .35)); c.stroke()
    lip = p.get('lip', shift(sk, -13, 1.45, .50)); mw = p.get('mw', .0135); sm = p.get('smile', .0008); lc = p.get('lipc', shift(sk, -13, 1.35, .84))
    for mi in range(4):
        ox = mi * 256; c = cairo.Context(sf); c.scale(q, q); c.rectangle(ox, 512, 256, 128); c.clip(); c.translate(ox + 128, 512); c.scale(256 / .060, -128 / .045); c.translate(0, -.0215); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if mi == 0:
            K = [(-mw, sm + .0004), (-mw * .62, -.0002 + sm * .15), (-mw * .24, -.0004), (0, -.0011), (mw * .24, -.0004), (mw * .62, -.0002 + sm * .15), (mw, sm + .0004)]; S_ = spline(K)(np.linspace(0, 1, 60)); th = .0011 * (.55 + .75 * np.exp(-((np.linspace(-1, 1, 60)) / .42) ** 2)); rgb(c, lip, .92); c.new_path(); c.move_to(*S_[0]); [c.line_to(a, b + k_ / 2) for (a, b), k_ in zip(S_, th)]; [c.line_to(a, b - k_ / 2) for (a, b), k_ in list(zip(S_, th))[::-1]]; c.close_path(); c.fill()
            for s in (1, -1): rgb(c, lip, .50); c.new_path(); c.arc(s * (mw + .0004), sm + .0003, .0010, 0, 7); c.fill()
        else:
            a, b = ((.0092, .0046), (.0118, .0094), (.0064, .0072))[mi - 1]; a *= mw / .0135
            for k_ in range(7): rgb(c, sk, .30); c.new_path(); c.save(); c.translate(0, -.0012); c.scale(mw * (1.22 - .05 * k_), .0100 - .0006 * k_); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
            m = lambda ex, d_=0.: (c.new_path(), c.move_to(-a - ex, b * .30 + sm), c.curve_to(-a * .5, b * .72 + ex * .9, -a * .15, b * .60 + ex * .75, 0, b * .56 + ex * .60), c.curve_to(a * .15, b * .60 + ex * .75, a * .5, b * .72 + ex * .9, a + ex, b * .30 + sm), c.curve_to(a * .80, -b * 1.10 - ex * 1.25, -a * .80, -b * 1.10 - ex * 1.25, -a - ex, b * .30 + sm), c.close_path()); c.translate(0, -.0010)
            m(.0024); rgb(c, lc, .85); c.fill(); m(.0); c.save(); c.clip_preserve(); rgb(c, h2('#5b2422')); c.fill(); rgb(c, h2('#c46a60')); c.save(); c.translate(0, -b * .78); c.scale(a * .62, b * .42); c.new_path(); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
            if mi < 3: rgb(c, h2(p.get('teeth', '#f1ebdd'))); c.rectangle(-a * .74, b * .22, a * 1.48, b * .60); c.fill()
            c.restore(); m(.0); rgb(c, lip, .85); c.set_line_width(.0009); c.stroke()
    sf.flush(); im = np.ndarray((Hh * q, W * q, 4), np.uint8, sf.get_data()).astype(np.float32) / 255; im = cv2.resize(im, (W, Hh), interpolation=cv2.INTER_AREA)[..., [2, 1, 0, 3]]; al = im[..., 3:]; col = np.where(al > 1e-3, im[..., :3] / np.maximum(al, 1e-3), 0); bg = np.tile(lk * .5 + sk * .5, (Hh, W, 1)); g = cv2.GaussianBlur(np.dstack([col * al, al]), (0, 0), 6); g = np.where(g[..., 3:] > 1e-4, g[..., :3] / np.maximum(g[..., 3:], 1e-4), bg); col = np.where(al > .02, col, g); return np.dstack([col, al[..., 0]])
def paint_far(hd, b, p, w, h, hair):
    """遠級的臉：五官直接畫進底圖，不另外疊貼片"""
    k = 3; im = paint_head(hd, b, p, w * k, h * k, hair); U, V = grid(w * k, h * k); Q = np.stack([map_coordinates(hd.q(hd.P)[..., c], [U * hd.nu, V * hd.nv], order=1, mode='nearest') for c in range(3)], -1); sh = facesheet(p, hd.F); H_, W_ = sh.shape[:2]; bx = boxes(hd.F)
    for nm, f in (('eye', lambda u, v: ((.004 + u * .992) * .5, (.004 + v * .992) * .4)), ('mouth', lambda u, v: ((.01 + u * .98) * .25, .8 + (.01 + v * .98) * .2))):
        x0, x1, z0, z1 = bx[nm]; u, v = (Q[..., 0] - x0) / (x1 - x0), (Q[..., 2] - z0) / (z1 - z0); m = (u > 0) & (u < 1) & (v > 0) & (v < 1) & (Q[..., 1] < -.02); a, c = f(np.clip(u, 0, 1), np.clip(v, 0, 1)); s = np.stack([map_coordinates(sh[..., i], [c * H_ - .5, a * W_ - .5], order=1, mode='nearest') for i in range(4)], -1); im = mix(im, s[..., :3], s[..., 3] * m)
    return cv2.resize(im.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA).astype(float)
def decals(hd, e=.0010, n=(18, 9, 8, 5)):
    """兩塊貼在臉上的曲面：眼（含眉）、嘴"""
    k = hd.k; R = []; bx = boxes(hd.F)
    for nm, nu, nv in (('eye', n[0], n[1]), ('mouth', n[2], n[3])):
        x0, x1, z0, z1 = bx[nm]; U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); O = np.stack([(x0 + (x1 - x0) * U) * k, 0 * U + hd.H[1], hd.H[2] + (z0 + (z1 - z0) * V) * k], -1); P = ray(hd.sdf, O, np.broadcast_to(A([0, -1., 0]), O.shape), .17, 60); N = hd.normal(P); P = P + grad(hd.sdf, P) * e; T = gridT(nu + 1, nv + 1); Q = P.reshape(-1, 3); f = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); T = T if f[:, 1].sum() < 0 else T[:, ::-1]; R.append(dict(P=Q, N=N.reshape(-1, 3), UV=np.stack([U, V], -1).reshape(-1, 2), T=T, nm=nm))
    return R
