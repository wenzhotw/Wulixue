# 露出來的身體：頸、手臂、手、腿、腳。手和腳用符號距離場長出來，指頭才會自然相連
import numpy as np, math
from skimage.measure import marching_cubes
from form import *
from mesh import gridT, BI, NB, one
from paint import *
import rig
def mc(sdf, lo, hi, d):
    ax = [np.arange(l, h + d, d) for l, h in zip(lo, hi)]; g = sdf(np.stack(np.meshgrid(*ax, indexing='ij'), -1)); V, F, _, _ = marching_cubes(g, 0); return V * d + A([a[0] for a in ax]), F
def charts(P, T, N, side):
    """side(N) > 0 的面一張、其他一張；交界的點複製成兩份"""
    f = side(N)[T].mean(1) > 0; out = []
    for m in (f, ~f):
        t = T[m]
        if len(t): u, inv = np.unique(t, return_inverse=True); out.append((u, inv.reshape(-1, 3)))
        else: out.append((np.zeros(0, int), np.zeros((0, 3), int)))
    return out
# ---- 手
FG = [  # 指根 (o,f,d)、三節長度、張開角、彎曲
    ((.0030, .0218, .0660), (.0300, .0195, .0155), 6., (13, 20, 12)), ((.0052, .0072, .0700), (.0340, .0215, .0160), 1., (15, 24, 13)),
    ((.0032, -.0074, .0665), (.0310, .0200, .0155), -4., (18, 28, 14)), ((-.0010, -.0208, .0590), (.0240, .0150, .0135), -11., (22, 31, 15))]
def handframe(J, S):
    s = 1 if S == 'L' else -1; d = nz(J['d2' + S] * .8 + A([0, 0, -.35])); f = nz(A([0, -1., 0]) - d * (A([0, -1., 0]) @ d)); o = nz(np.cross(d, f)); o = o if o[0] * s > 0 else -o; return o, f, d
def chain(b, ha, r0):
    """每根指頭的關節位置（o,f,d 座標）"""
    C = []
    for (q, L, sp, cu) in FG:
        p = A(q) * ha; a = math.radians(sp); u = A([0, math.sin(a), math.cos(a)]); P = [p]; bend = 0.
        for l, c in zip(L, cu): bend += math.radians(c); P.append(P[-1] + (u * math.cos(bend) + A([-1., 0, 0]) * math.sin(bend)) * l * ha)
        C.append(P)
    a = math.radians(40); u1 = A([-.26, math.sin(a), math.cos(a)]); u2 = A([-.30, math.sin(math.radians(24)), math.cos(math.radians(24))]); u3 = A([-.34, math.sin(math.radians(12)), math.cos(math.radians(12))]); T0 = A([-.0050, .0160, .0170]) * ha; T1 = T0 + nz(u1) * .036 * ha; T2 = T1 + nz(u2) * .028 * ha; T3 = T2 + nz(u3) * .0205 * ha; return C, [T0, T1, T2, T3]
def add_hands(ch, J, b, p):
    ha = b.get('ha', 1.); w = b.get('fr', 1.); C, Tb = chain(b, ha, 1.); R = A([.0084, .0075, .0067, .0054]) * w * ha; RT = A([.0118, .0098, .0086, .0064]) * w * ha; h = ha
    def palm(q):
        d = None
        for f, r in ((.0165, .0112), (.0055, .0118), (-.0055, .0114), (-.0155, .0102)): e = cone(q, (.0005 * h, f * .72 * h, .004 * h), (0. * h, f * 1.12 * h, .060 * h), (r + .0045) * h, r * h); d = e if d is None else smin(d, e, .012)
        d = smin(d, ell(q, A([-.0085, .0150, .032]) * h, A([.0115, .0130, .024]) * h), .010); d = smin(d, ell(q, A([-.0075, -.0140, .030]) * h, A([.0100, .0105, .026]) * h), .010)
        wr = np.minimum(cone(q, (0, .0055, -.040), (0, .0060, .008), .0150, .0165), cone(q, (0, -.0055, -.040), (0, -.0060, .008), .0150, .0165)); return smin(d, wr, .012)
    def fing(q, P, r, k=.0022):
        d = None
        for a, e, ra, rb in zip(P[:-1], P[1:], r[:-1], r[1:]): c = cone(q, a, e, ra, rb); d = c if d is None else smin(d, c, k)
        return d
    def sdf(q):
        pm = palm(q); d = pm
        for P in C: d = np.minimum(d, smin(pm, fing(q, P, R), .0065 * h))
        return np.minimum(d, smin(pm, fing(q, Tb, RT), .0110 * h))
    V, F = mc(sdf, A([-.050, -.044, -.030]) * h, A([.030, .066, .160]) * h, .0014 * h); N = -grad(lambda q: -sdf(q), V, .0008); V = V - N * sdf(V)[:, None]
    ext = A([-.044, .066]) * h, A([-.034, .152]) * h; ppm = p.get('handppm', 1050.); tw, th = (ext[0][1] - ext[0][0]), (ext[1][1] - ext[1][0]); sm = lambda n: n[:, 0] + .10
    info = dict(C=C, T=Tb, R=R, RT=RT, ext=ext, h=h); ch.tile('hand', tw * 2 * ppm, th * ppm, lambda w_, h_, ctx: paint_hand(p, info, w_, h_)); u0 = (V[:, 1] - ext[0][0]) / tw; v0 = (V[:, 2] - ext[1][0]) / th
    # 權重：手掌、四指根節、四指末節、拇指
    fd = np.stack([fing(V, P, R) for P in C], 1); i = fd.argmin(1); pmd = palm(V); td = fing(V, Tb, RT); al = lambda P0, P1: np.stack([(V - A(a)) @ nz(A(e) - A(a)) for a, e in zip(P0, P1)], 1)[np.arange(len(V)), i]; a1 = al([P[0] for P in C], [P[1] for P in C]); a2 = al([P[1] for P in C], [P[2] for P in C]); isf = (fd.min(1) < td + .002)
    g1 = ss(-.007 * h, .008 * h, a1) * isf; g2 = ss(-.005 * h, .006 * h, a2) * g1; tb = ss(-.004 * h, .014 * h, (V - Tb[0]) @ nz(Tb[1] - Tb[0])) * ss(.010 * h, -.001, td) * (1 - g1); wr_ = ss(-.020, .014, V[:, 2])
    for s, S in ((1, 'L'), (-1, 'R')):
        o, f, d = handframe(J, S); M = np.stack([o, f, d], 1); P = J['wr' + S] + V @ M.T; Nw = N @ M.T; fl = np.linalg.det(M) < 0; T = F[:, ::-1] if fl else F; n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (n * Nw[T].sum(1)).sum() > 0 else T[:, ::-1]; W = np.zeros((len(V), NB)); W[:, BI['fore' + S]] = 1 - wr_; r = wr_ * (1 - tb); W[:, BI['thm' + S]] = wr_ * tb; W[:, BI['hand' + S]] = r * (1 - g1); ix = i == 0; W[:, BI['fgr' + S]] = r * (g1 - g2) * ~ix; W[:, BI['tip' + S]] = r * g2 * ~ix; W[:, BI['idx' + S]] = r * (g1 - g2) * ix; W[:, BI['idt' + S]] = r * g2 * ix     # 食指獨立，才能指東西、執筆
        for k, (u, t) in enumerate(charts(V, T, N, sm)):
            if len(t): q = ch.add(P[u], t, np.stack([(u0[u] + k) * .5, v0[u]], 1), 'hand', {'hip': 1.}, N=Nw[u], mk=1., tag='hand', grp='hand' + S, imp=p.get('handimp', 1.8), ao=.55); q['W'] = W[u]; q['limb'] = True
        J['kn1' + S] = J['wr' + S] + M @ np.mean([C[i][0] for i in (1, 2, 3)], 0); J['kn2' + S] = J['wr' + S] + M @ np.mean([C[i][1] for i in (1, 2, 3)], 0); J['ix1' + S] = J['wr' + S] + M @ C[0][0]; J['ix2' + S] = J['wr' + S] + M @ C[0][1]; J['tb' + S] = J['wr' + S] + M @ Tb[0]; J['ax' + S] = (o, f, d); J['palm' + S] = J['wr' + S] + M @ (A([-.018, .004, .062]) * h)
def paint_hand(p, I, w, h):
    U, V = grid(w, h); k = U >= .5; u = np.where(k, U * 2 - 1, U * 2); (f0, f1), (d0, d1) = I['ext']; f = f0 + (f1 - f0) * u; d = d0 + (d1 - d0) * V; hh = I['h']; sk = p['skin']; n = pnoise(h, w, 6, 6, 5); im = mix(np.tile(sk, (h, w, 1)), np.tile(shift(sk, -5, 1.12, .95), (h, w, 1)), np.clip(.35 + .12 * n, 0, 1)); red = shift(sk, -9, 1.35, .97); dk = shift(sk, -9, 1.35, .74); lt = shift(sk, 5, .72, 1.07); ppm = w / 2 / (f1 - f0); im = mix(im, im * 0 + shift(sk, -5, 1.2, .90), (1 - k * .8) * ss(.075, .0, d) * p.get('tan', .3) * .95); im = mix(im, im * 0 + shift(sk, 3, .95, 1.02), np.clip(.4 * n, 0, .5) * ss(.0, .03, d))
    G = lambda q, r: np.exp(-(((f - q[1]) ** 2 + (d - q[2]) ** 2) / r ** 2)); old = p.get('old', 0); work = p.get('work', 0.)
    im = mix(im, im * 0 + shift(sk, -6, .92, 1.05), k * .35)    # 掌心淡一些
    for P, r in [(P, I['R']) for P in I['C']] + [(I['T'], I['RT'])]:
        im = mix(im, im * 0 + red, np.clip(G(P[-1], r[2] * 1.7) * .45, 0, 1)); im = mix(im, im * 0 + red, np.clip(G(P[1], r[1] * 1.25) * (.42 + .2 * work) * ~k, 0, 1)); im = mix(im, im * 0 + lt, np.clip(G((P[0] + P[1]) / 2, r[1]) * .28 * ~k, 0, 1))
        for q, a in ((P[1], .34), (P[2] if len(P) > 3 else P[1], .26)): ax = nz(A(P[2])[1:] - A(P[0])[1:]); al = (f - q[1]) * ax[0] + (d - q[2]) * ax[1]; ac = -(f - q[1]) * ax[1] + (d - q[2]) * ax[0]; im = mix(im, im * 0 + dk, np.clip(np.exp(-(al / .0010) ** 2) * ss(r[1] * .95, r[1] * .4, np.abs(ac)) * a * (1 + .8 * old), 0, 1))
        # 指甲：手背那一面的指尖
        a, e = A(P[-2])[1:], A(P[-1])[1:]; ax = nz(e - a); c = e - ax * r[2] * .05; al = (f - c[0]) * ax[0] + (d - c[1]) * ax[1]; ac = -(f - c[0]) * ax[1] + (d - c[1]) * ax[0]; rn = r[3] * .80; q = (np.abs(ac) / rn) ** 2.6 + (np.abs(al) / (rn * 1.18)) ** 2.6; nail = ss(1.12, .85, q) * ~k; nc = shift(sk, -8, .72, 1.10); nc = nc * (1 - .35 * work) + A([.42, .34, .28]) * .35 * work if work else nc; im = mix(im, im * 0 + dk, np.clip(ss(1.5, 1.05, q) * ~k * .34, 0, 1)); im = mix(im, im * 0 + nc, nail * .92); im = mix(im, np.clip(im * 1.1 + .05, 0, 1), np.clip(nail * np.exp(-((ac + rn * .3) / (rn * .28)) ** 2) * .6, 0, 1))
    for i in range(4):      # 掌骨與指根：手背的筋、指縫
        P = I['C'][i][0]; im = mix(im, im * 0 + red, np.clip(G(P, .0085 * hh) * .50 * ~k, 0, 1)); im = mix(im, im * 0 + lt, np.clip(np.exp(-((f - P[1] * (.55 + .45 * np.clip(d / P[2], 0, 1))) / .0028) ** 2) * ss(.014, .030, d) * ss(P[2], P[2] - .012, d) * (.20 + .25 * old) * ~k, 0, 1))
        if i < 3: m = (A(I['C'][i][0]) + A(I['C'][i + 1][0])) / 2; im = mix(im, im * 0 + dk, np.clip(np.exp(-((f - m[1]) / .0016) ** 2) * ss(m[2] - .006, m[2] + .006, d) * ss(m[2] + .020, m[2] + .008, d) * .55, 0, 1))
    for (a, b_, c_) in (((.020, .040), (.004, .046), (-.018, .056)), ((.021, .036), (.006, .034), (-.010, .012)), ((.018, .042), (.010, .026), (.004, .006))):   # 掌紋
        Q = spline([a, b_, c_])(np.linspace(0, 1, 40)) * hh; D = np.min([np.hypot(f - x, d - y) for x, y in Q], 0); im = mix(im, im * 0 + dk, np.exp(-(D / .0011) ** 2) * .40 * k)
    if old: sp = np.clip(pnoise(h, w, 1.6, 1.6, 8) - 1.9, 0, 1) * ~k; im = mix(im, im * 0 + shift(sk, -4, 1.3, .72), np.clip(sp * .9 * old, 0, .6))
    if p.get('dyedhand') is not None: t = ss(.030, .105, d) * (.85 + .15 * n); im = mix(im, im * .25 + p['dyedhand'] * .75, np.clip(t * .78, 0, 1))
    if work: im = mix(im, im * A([.80, .72, .62]), np.clip((.35 + .3 * n) * work * ss(.0, .06, d), 0, .5))
    return im
# ---- 手臂、頸、腿
def tubeskin(ch, c, ra, rb, a, b, nu, nv, tile, W, tag='skin', grp=None, v0=0., v1=1., mk=1., imp=1., box=(0, 0, 1, 1), ao=.5):
    """c(v) 中心線；a、b 截面兩個方向；ra、rb 半徑函式 (v,角度)"""
    def fn(U, V): v = v0 + (v1 - v0) * V; t = 2 * np.pi * U; P = c(v); return P + a * (np.cos(t) * ra(v, t))[..., None] + b * (np.sin(t) * rb(v, t))[..., None]
    return ch.surf(fn, nu, nv, tile, W, mk=mk, tag=tag, grp=grp, imp=imp, box=box, ao=ao)
def add_arms(ch, J, b, p, co=None):
    """袖子裡面看不到的那一段收細，手肘彎起來皮膚才不會穿出袖子"""
    li = b['li']; cut = 0.
    if co is not None and co.sl: R = np.concatenate([co.G['SF'][-1], co.G['SB'][-1]]); cut = .205 + float(((R - J['elL']) @ J['d2L']).mean())
    thin = lambda v: 1 - .50 * ss(.006, .062, cut - v * .40)
    for S in 'LR':
        o, f, d = handframe(J, S); c = spline([J['sh' + S], J['sh' + S] + J['d1' + S] * .10, J['el' + S] + (J['d1' + S] - J['d2' + S]) * .004, J['el' + S] + J['d2' + S] * .09, J['wr' + S] + d * .010]); K = [0, .25, .42, .53, .66, .82, .93, 1.]; ra = pchip(K, A([.041, .0395, .0355, .0330, .0345, .0270, .0200, .0172]) * li); rb = pchip(K, A([.043, .0410, .0360, .0335, .0360, .0290, .0238, .0222]) * li)
        tubeskin(ch, c, lambda v, t, ra=ra: thin(v) * ra(v) * (1 + .05 * np.exp(-((v - .28) / .10) ** 2) * np.cos(t)), lambda v, t, rb=rb: thin(v) * rb(v) * (1 + .10 * np.exp(-((v - .24) / .12) ** 2) * (np.sin(t) > 0) * np.sin(t)), o, f, 24, 44, 'arm', lambda P, S=S: rig.armskin(P, J, S), grp='arm' + S)['limb'] = True
    ch.tile('arm', 90, 200, lambda w, h, ctx: paint_limb(p, w, h, 'arm'))
def neckaxis(b): return lambda v: np.stack([0 * v, .016 - .020 * v, 1.185 + .160 * v], -1), pchip([0, .16, .34, .60, 1], A([.075, .058, .0475, .0425, .0440]) * b['neck'])
def add_neck(ch, J, b, p):
    c, rr = neckaxis(b); m = b.get('male', 1.)
    def ra(v, t): return rr(v) * (1 + .05 * np.exp(-((np.abs(np.cos(t)) - .62) / .22) ** 2) * (np.sin(t) > 0))
    def rb(v, t): return rr(v) * (1.0 - .04 * (np.sin(t) < 0)) + .0045 * m * np.exp(-((v - .62) / .07) ** 2) * np.clip(np.sin(t), 0, 1) ** 24
    tubeskin(ch, c, ra, rb, A([1., 0, 0]), A([0, -1., 0]), 30, 26, 'neck', rig.necks, grp='neck'); ch.tile('neck', 130, 90, lambda w, h, ctx: paint_neck(p, w, h, m))
def paint_neck(p, w, h, m):
    U, V = grid(w, h); sk = p['skin']; im = np.tile(sk, (h, w, 1)); a = 2 * np.pi * U; fr = np.sin(a); x = np.cos(a); red = shift(sk, -8, 1.3, .88); dk = shift(sk, -9, 1.3, .74); im = mix(im, im * 0 + dk, ss(.62, 1.0, V) * .55 * ss(-.3, .5, fr)); im = mix(im, im * 0 + red, np.exp(-((np.abs(x) - (.30 + .55 * (1 - V))) / .09) ** 2) * (fr > 0) * .22); im = mix(im, im * 0 + shift(sk, 4, .8, 1.06), np.exp(-(x / .10) ** 2) * (fr > 0) * ss(.7, .3, V) * .25); o = p.get('old', 0)
    if o:
        for q in (.42, .55, .68): im = mix(im, im * 0 + dk, np.exp(-((V - q - .05 * x * x) / .016) ** 2) * ss(.15, .7, fr) * .26 * o)
    return im
def paint_limb(p, w, h, kind):
    U, V = grid(w, h); sk = p['skin']; n = pnoise(h, w, 14, 9, 3); im = mix(np.tile(sk, (h, w, 1)), np.tile(shift(sk, -5, 1.12, .95), (h, w, 1)), np.clip(.35 + .25 * n, 0, 1)); red = shift(sk, -8, 1.32, .90); o = np.cos(2 * np.pi * U); f = np.sin(2 * np.pi * U)
    if kind == 'arm': im = mix(im, im * 0 + red, np.exp(-((V - .53) / .035) ** 2) * ss(.1, .9, o) * .5); im = mix(im, im * 0 + shift(sk, 5, .8, 1.06), ss(0, 1, -o) * .22); im = mix(im, im * 0 + shift(sk, -5, 1.2, .90), np.clip(o, 0, 1) * ss(.45, .9, V) * p.get('tan', .3))
    if kind == 'leg':
        im = mix(im, im * 0 + red, np.exp(-((V - .505) / .045) ** 2) * np.clip(f, 0, 1) * .55); im = mix(im, im * 0 + shift(sk, 5, .8, 1.06), np.exp(-((np.abs(o) - .1) / .25) ** 2) * (f > 0) * ss(.58, .70, V) * ss(.95, .85, V) * .30); im = mix(im, im * 0 + shift(sk, -7, 1.2, .84), np.clip(-f, 0, 1) * ss(.55, .62, V) * ss(.86, .72, V) * .28); md = p.get('mud', 0)
        if md: k = pnoise(h, w, 4, 3, 7) * .25; t = np.clip(ss(.62, 1.0, V + .10 * k) + np.exp(-((V - .50) / .035) ** 2) * np.clip(f, 0, 1) * p.get('kneemud', 0), 0, 1); im = mix(im, im * .50 + h2('#8f7350') * .50, np.clip(t * md + np.clip(k * 2 - .3, 0, 1) * ss(.5, .8, V) * md * .5, 0, .85))
    return im
def legpath(J, S):
    h, k, a = J['hp' + S], J['kn' + S], J['an' + S]; return spline([h, h * .5 + k * .5 + A([0, -.004, 0]), k, k * .5 + a * .5 + A([0, .010, 0]), a + A([0, .006, .008])])
def legradius(b):
    li = b['li']; K = [0, .22, .40, .505, .56, .68, .82, .93, 1.]; return pchip(K, A([.074 * b['hi'], .063 * li, .051 * li, .0425 * li, .0405 * li, .0435 * li, .0330 * li, .0265, .0270])), li
def add_legs(ch, J, b, p, z1=1., hem=None):
    """hem：褲口高度；褲管裡看不到的那一段收細"""
    r0, li = legradius(b); zv = lambda v: J['hpL'][2] + (J['anL'][2] + .008 - J['hpL'][2]) * v; rr = r0 if hem is None else (lambda v: r0(v) * (1 - .34 * ss(.015, .10, zv(v) - hem)))
    for s, S in ((1, 'L'), (-1, 'R')):
        c = legpath(J, S); r = lambda v, t: rr(v); f = lambda v, t: rr(v) * (1 + .10 * np.exp(-((v - .505) / .030) ** 2) * np.clip(np.sin(t), 0, 1) ** 2 + .26 * li * np.exp(-((v - .665) / .085) ** 2) * np.clip(-np.sin(t), 0, 1) ** 1.3 - .05 * np.exp(-((v - .80) / .10) ** 2) * np.clip(-np.sin(t), 0, 1)); end = lambda v: 1 - .10 * ss(.93, 1., v); tubeskin(ch, c, lambda v, t: end(v) * rr(v) * (1 + .06 * np.exp(-((v - .64) / .09) ** 2)), lambda v, t: end(v) * f(v, t), A([1., 0, 0]), A([0, -1., 0]), 26, 60, 'leg', lambda P: rig.leg(P, J), grp='leg' + S, v1=z1, ao=lambda P: .5 * ss(.098, .135, P[:, 2]))
    ch.tile('leg', 90, 230, lambda w, h, ctx: paint_limb(p, w, h, 'leg'))
# ---- 腳
def footframe(J, S): s = 1 if S == 'L' else -1; return s, rotz(s * .14), A([J['an' + S][0], J['an' + S][1], 0])
def footsdf(b, splay=0., toes=True, th=0.):
    fk = b.get('fo', 1.)
    TO = [((-.0205, -.0900, .0150), (-.0200 - .006 * splay, -.1210, .0130), .0140, .0118), ((-.0020, -.0960, .0125), (-.0010 - .001 * splay, -.1195, .0098), .0098, .0086), ((.0100, -.0915, .0118), (.0125 + .002 * splay, -.1130, .0092), .0092, .0080), ((.0200, -.0840, .0110), (.0240 + .004 * splay, -.1030, .0086), .0086, .0076), ((.0285, -.0740, .0105), (.0340 + .006 * splay, -.0915, .0084), .0082, .0074)]
    def f(q):
        q = q / fk; d = ell(q, (0, .031, .027), (.0268, .0320, .0275)); d = smin(d, cone(q, (0, .018, .032), (-.0165, -.083, .0195), .0265, .0185), .020); d = smin(d, cone(q, (.002, .018, .028), (.0195, -.068, .0165), .0245, .0155), .020); d = smin(d, cone(q, (0, .006, .058), (-.004, -.058, .032), .0245, .0180), .022); d = smin(d, cone(q, (0, .004, .060), (0, .004, .140), .0284, .0225), .024)
        for sx in (1, -1): d = smin(d, ell(q, (sx * .0245, .006 + .006 * sx, .078 - .004 * sx), (.0080, .0095, .0095)), .010)
        if toes:
            e = None
            for a, c, ra, rb in TO: t = cone(q, a, c, ra, rb); e = t if e is None else np.minimum(e, t)
            d = smin(d, e, .0070)
        else: d = smin(d, cone(q, (-.008, -.088, .0190), (.004, -.112, .0165), .0225, .0190), .024); d = smin(d, cone(q, (.012, -.080, .0170), (.010, -.106, .0150), .0200, .0170), .020)
        return smax(d - th / fk, (.0015 if not th else .0085) - q[..., 2], .006) * fk
    return f
def add_feet(ch, J, b, p, splay=.4):
    fk = b.get('fo', 1.); f = footsdf(b, splay); V, F = mc(f, A([-.050, -.146, -.004]) * fk, A([.056, .075, .108]) * fk, .0022 * fk); N = -grad(lambda q: -f(q), V, .001); V = V - N * f(V)[:, None]; ex = (-.052 * fk, .058 * fk, -.146 * fk, .070 * fk); u0 = (V[:, 0] - ex[0]) / (ex[1] - ex[0]); v0 = (V[:, 1] - ex[2]) / (ex[3] - ex[2]); ch.tile('foot', 180, 180, lambda w, h, ctx: paint_foot(p, ex, w, h, splay, fk))
    for S in 'LR':
        s, R_, o = footframe(J, S); M = R_ @ np.diag([s, 1., 1.]); P = o + V @ M.T; Nw = N @ M.T; T = F if s > 0 else F[:, ::-1]; n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (n * Nw[T].sum(1)).sum() > 0 else T[:, ::-1]
        for k, (u, t) in enumerate(charts(V, T, N, lambda n: n[:, 2] + .35)):
            if len(t): ch.add(P[u], t, np.stack([(u0[u] + k) * .5, v0[u]], 1), 'foot', lambda q: rig.leg(q, J), N=Nw[u], mk=1., tag='foot', grp='foot' + S, imp=1.3, ao=lambda P: .9 * ss(.100, .078, P[:, 2]))
def paint_foot(p, ex, w, h, splay, fk):
    U, V = grid(w, h); k = U >= .5; u = np.where(k, U * 2 - 1, U * 2); x = (ex[0] + (ex[1] - ex[0]) * u) / fk; y = (ex[2] + (ex[3] - ex[2]) * V) / fk; sk = p['skin']; n = pnoise(h, w, 7, 7, 4); im = mix(np.tile(sk, (h, w, 1)), np.tile(shift(sk, -6, 1.15, .93), (h, w, 1)), np.clip(.4 + .3 * n, 0, 1)); red = shift(sk, -9, 1.35, .92); dk = shift(sk, -9, 1.35, .70)
    TO = [(-.0205 - .003 * splay, -.1205, .0098), (-.0010, -.1190, .0066), (.0125 + .001 * splay, -.1125, .0060), (.0240 + .002 * splay, -.1022, .0056), (.0340 + .003 * splay, -.0908, .0052)]
    for i, (a, b, r) in enumerate(TO):
        G = np.exp(-((x - a) ** 2 + (y - b) ** 2) / (r * 1.8) ** 2); im = mix(im, im * 0 + red, G * .45); q = (np.abs(x - a) / (r * .72)) ** 2.6 + (np.abs(y - b + r * .25) / (r * .62)) ** 2.6; im = mix(im, im * 0 + dk, ss(1.7, 1.1, q) * ~k * .30); im = mix(im, im * 0 + shift(sk, -6, .75, 1.08), ss(1.1, .8, q) * ~k * .85)
        if i < 4: c = (a + TO[i + 1][0]) / 2 - (.0015 if i == 0 else 0); im = mix(im, im * 0 + dk, np.exp(-((x - c) / .0014) ** 2) * ss(-.082 - .0 * i + i * .006, -.094 + i * .006, y) * .60)
    im = mix(im, im * 0 + red, np.exp(-((x) / .02) ** 2 - ((y - .045) / .022) ** 2) * .35); im = mix(im, im * 0 + shift(sk, 4, .8, 1.06), np.exp(-((x + .004) / .010) ** 2) * ss(-.085, -.05, y) * ss(.02, -.02, y) * ~k * .30); im = np.where(k[..., None], im * A([.84, .76, .66]), im); md = p.get('mud', 0)
    if md: t = np.clip(.55 + .35 * n + .5 * ss(-.06, -.12, y) + .3 * ss(.0, .05, y), 0, 1); im = mix(im, im * .5 + h2('#8f7350') * .5, np.clip(t * md, 0, .8))
    if p.get('_barelegs', 1): an = paint_limb(p, 48, 96, 'leg')[-5:].mean((0, 1)); im = mix(im, im * 0 + an, ss(.036, .026, np.hypot(x, y - .004)) * ~k)      # 腳踝的顏色接上小腿
    return im
