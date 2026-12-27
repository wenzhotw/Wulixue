# 帽子與頭巾：笠、瓜皮帽、纏頭、包頭巾、只包後腦的黑布、鬆鬆繞一圈的布、額帶
import numpy as np, math
from form import *
from paint import *
from hairs import Cap, lock
def hatpaint(p, c, seed):
    kind = c['hat']; col = p.get('hat', h2('#d9b873'))
    def li(w, h, ctx):
        U, V = grid(w, h); r = np.clip(V, 0, 1); na, nr = 60, 15; i = np.floor(U * na); j = np.floor(r * nr); q = ((i + 2 * j) % 4 < 2); fa = np.abs((U * na) % 1 - .5) * 2; fj = np.abs((r * nr) % 1 - .5) * 2; n = pnoise(h, w, 12, 12, seed); im = np.tile(col, (h, w, 1)) * np.where(q, 1.045, .93)[..., None] * (1 - .15 * fa ** 6 * (r > .25) - .17 * fj ** 8)[..., None] * (1 + .055 * n + .02 * pnoise(h, w, 1, 3, seed + 1))[..., None]; im = mix(im, im * A([.72, .60, .48]), ss(.90, 1., r) * .50 + ss(.16, .0, r) * .45); b = p.get('hatband', h2('#a5402f')); im = mix(im, im * 0 + b, (np.abs(r - .50) < .026) * .92); im = mix(im, im * 0 + b * .6, (np.abs(np.abs(r - .50) - .028) < .005) * .6); age = p.get('hatage', .4); return mix(im, im * A([.80, .76, .70]), np.clip(ss(.2, 1.4, n) * age + ss(.3, 1.8, pnoise(h, w, 5, 9, seed + 3)) * age * .7, 0, .8))
    def cap(w, h, ctx):
        U, V = grid(w, h); im = cloth(col, w, h, seed, 'silk'); d = np.abs(((U * 6 + .0) % 1) - .5) * 2; im = mix(im, im * 0 + shift(col, 0, .9, 1.7) + .03, np.exp(-((d - .45) / .20) ** 2) * .32 * ss(.02, .4, V)); im = im * (1 - .45 * np.exp(-((1 - d) / .05) ** 2))[..., None]; b = p.get('hatband', col * .7); im = mix(im, im * 0 + b, ss(.665, .675, V)); return mix(im, im * 0 + shift(b, 0, .8, 1.5) + .05, (np.abs(V - .675) < .008) * .9)
    def wrapc(w, h, ctx):
        U, V = grid(w, h); im = cloth(col, w, h, seed, p.get('hatkind', 'cotton')); f = np.cos(V * 2 * np.pi * 3 + np.sin(U * 2 * np.pi * 3) * 1.3 + U * 2 * np.pi); f2 = np.cos(U * 2 * np.pi * 9 + V * 8 + 1.5 * np.sin(U * 2 * np.pi * 2)); im = im * (1 + .26 * np.clip(f, -1, 1) ** 3 + .10 * f2)[..., None] + .016 * ss(.55, 1., f)[..., None]; return worn(im, np.clip(ss(.7, 1.3, f + .3 * f2) * .8, 0, 1), p.get('hatwear', .15))
    def scarf(w, h, ctx):
        U, V = grid(w, h); im = cloth(col, w, h, seed); ext = (0, 0, 1, 1)
        if p.get('hatpat') is not None: fc, fg = p['hatpat']; im = over(im, layer(w, h, ext, lambda x: [(x.save(), x.translate((i + .5 * (j % 2)) / 11, (j + .6) * .125), x.scale(.62, 1.), motif(x, 'flower' if (i + j) % 3 else 'dot', 0, 0, .030 if (i + j) % 3 else .011, fc, .9, fg), x.restore()) for j in range(8) for i in range(12)]))
        t = np.cos(U * 2 * np.pi * 7 + V * 6); return worn(im * (1 - .22 * np.clip(t - .35, 0, 1) * ss(.1, .5, V))[..., None], np.clip(-t - .55, 0, 1), .25)
    return dict(li=li, cap=cap, turban=wrapc, scarf=scarf, wrapback=wrapc, loose=wrapc, band=wrapc, strawback=li)[kind]
def flap(ch, P, w0, w1, th, tile, bone, up=(0, 1, 0), n=12, ml=2, tag='cloth', box=(0, 0, 1, 1), wave=.0):
    """垂下來的布頭：扁片，尾端略寬、有一點翻捲"""
    return ch.surf(sweep(P, lambda t: w0 + (w1 - w0) * ss(0, .5, t), lambda t: th * (1 + 0 * t), up=up, twist=(lambda t: wave * np.sin(np.pi * t))), 10, n, tile, bone, tag=tag, ml=ml, box=box)
def knot(ch, c, r, tile, bone, tag='cloth', ml=1): ch.surf(lambda U, V: c + np.stack([np.sin(2 * np.pi * U) * np.sin(np.pi * V) * r[0] * (1 + .12 * np.cos(4 * np.pi * U)), np.cos(2 * np.pi * U) * np.sin(np.pi * V) * r[1], np.cos(np.pi * V) * r[2]], -1), 12, 8, tile, bone, tag=tag, ml=ml)
def add(ch, hd, b, p, c, cap):
    k = c.get('hat'); H, hk = hd.H, hd.k; seed = p.get('seed', 1) + 70
    if not k: return
    ch.tile('hat', *dict(li=(300, 210), cap=(230, 130), scarf=(230, 140), strawback=(260, 200)).get(k, (230, 110)), hatpaint(p, c, seed)); f0 = hd.sdf; th = c.get('hairthick', .010); sd = lambda t: (lambda q: f0(q) - t * hk); back = lambda x, y, z: H + A([x, y, z]) * hk
    if k in ('li', 'strawback'):
        Rr, Hh = c.get('hatr', .205), .110; tl = rotx(-c.get('tilt', .13)); hb = H + A([0, .020, .078]) * hk
        if k == 'strawback': tl = rotx(-1.66); hb = A([.012, .150, 1.100]); n0 = len(ch.parts)      # 掛在背後
        T_ = lambda q: hb + q @ tl.T; bn = 'head' if k == 'li' else 'torso'; wob = lambda th, V: .0030 * np.cos(th * 3 + .5) * ss(.6, 1., V) + .0022 * np.cos(th * 7) * ss(.7, 1., V)
        def li(U, V): th = 2 * np.pi * (U - .5); r = Rr * np.clip(V, 0, 1); z = Hh * (1 - np.clip(V, 0, 1) ** 1.12) - .006 * np.sin(np.pi * V) + .0014 * np.cos(V * 2 * np.pi * 9) + wob(th, V); return T_(np.stack([np.sin(th) * r, -np.cos(th) * r, z], -1))
        def liu(U, V): th = 2 * np.pi * (U - .5); q = 1 - .985 * V; r = Rr * q; z = Hh * (1 - q ** 1.12) - .009 - .004 * V + wob(th, q); return T_(np.stack([np.sin(th) * r, -np.cos(th) * r, z], -1))
        up = T_(A([[0, 0, -1.]]))[0]; ch.surf(li, 72, 30, 'hat', bn, tag='hat', ao=.5, out=up, imp=.8, grp='hat'); ch.surf(liu, 48, 8, 'inner', bn, tag='hat', ao=1., out=T_(A([[0, 0, 3.]]))[0], imp=.6, grp='hatin')
        ch.surf(lambda U, V: T_((lambda th, ph: np.stack([np.sin(th) * (Rr + .0042 * np.cos(ph)), -np.cos(th) * (Rr + .0042 * np.cos(ph)), -.004 + .0056 * np.sin(ph) + wob(th, 1.)], -1))(2 * np.pi * (U - .5), 2 * np.pi * V)), 72, 8, 'wood', bn, tag='hat', out='tube', ml=1, imp=.7); ch.surf(lambda U, V: T_((lambda th, ph: np.stack([np.sin(th) * .013 * np.sin(ph), -np.cos(th) * .013 * np.sin(ph), Hh + .002 + .012 * np.cos(ph)], -1))(2 * np.pi * U, np.pi * V)), 12, 8, 'cord', bn, tag='hat', ml=1)
        for q_ in ch.parts[n0:] if k == 'strawback' else (): q_['loose'] = True
        if k == 'li':
            lo = 1 + .085 * hd.F['long']
            for s in (1, -1):
                # 繃緊的帽繩：兩頭固定，中間像拉直的線，被臉頰和下顎頂出去
                S0, S1, E0 = back(s * .084, -.010, .054), back(s * .070, -.042, -.070 * lo), back(0, -.052, -.128 * lo); t = np.linspace(0, 1, 24)[:, None]; Q = np.where(t < .6, S0 + (S1 - S0) * t / .6, S1 + (E0 - S1) * (t - .6) / .4); E0 = E0 - np.minimum(f0(E0[None]) - .0030, 0)[0] * grad(f0, E0[None])[0]; Q[-1] = E0
                for _ in range(160):
                    Q[1:-1] = Q[1:-1] * .3 + (Q[:-2] + Q[2:]) * .35; d_ = f0(Q) - .0030; Q[1:-1] -= (np.minimum(d_, 0)[:, None] * grad(f0, Q))[1:-1]
                ch.surf(sweep(Q, lambda t: .0031 + 0 * t, lambda t: .0026 + 0 * t, up=lambda p_: nz(p_ - H)), 6, 26, 'cord', 'head', tag='cloth', ml=1, imp=.8)
            ch.surf(sweep([E0 + A([0, .001, .001]), E0 + A([0, -.007, -.020]) * hk, E0 + A([.004, -.009, -.046]) * hk], lambda t: .0050 * (1 - .3 * t), lambda t: .0042 + 0 * t), 6, 6, 'cord', 'head', tag='cloth', ml=1)
        else:
            for s in (1, -1): pts = [A([s * .046, .140, 1.215]), A([s * .056, .085, 1.236]), A([s * .064, .000, 1.246]), A([s * .058, -.055, 1.210]), A([s * .030, -.090, 1.165]), A([0, -.098, 1.150])]; ch.defer(lambda sc, pts=pts, s=s: strap(ch, sc, pts, 'cord', (.0032, .0026)))
        return dict(R=Rr, Hh=Hh, hb=hb, tl=tl)
    if k == 'cap':
        q = Cap(hd, ([0, 1.0, 2.0, np.pi], [.066, .052, .034, .026]), .0185, grooves=0, groove=0); q.extra = lambda l, v, D: .0042 * np.abs(np.cos(l * 3)) ** .7 * np.sin(np.pi * np.clip(v, 0, 1)) ** .8 + .006 * (1 - v) ** 2 + .0028 * ss(.66, .69, v); q.vol = lambda l, v, D: .0185 + 0 * l; ch.surf(q.fn, 72, 34, 'hat', 'head', vs=np.r_[np.linspace(0, .94, 30), .965, .98, 1.], tag='hat', ao=.7, out=H); zt = ray(sd(.0185 + .006), H, A([[0., 0, 1.]]))[0][2]; ch.surf(lambda U, V: A([0, H[1], zt + .012]) + np.stack([np.sin(2 * np.pi * U) * np.sin(np.pi * V), np.cos(2 * np.pi * U) * np.sin(np.pi * V), np.cos(np.pi * V) * .95], -1) * .0155, 14, 10, 'accent', 'head', tag='metal'); m = ray(sd(.0235), H, A([[0, -math.cos(.66), math.sin(.66)]]))[0]; ch.surf(lambda U, V: m + np.stack([np.cos(2 * np.pi * U) * np.sin(np.pi * V) * .0080, np.cos(np.pi * V) * .0036, np.sin(2 * np.pi * U) * np.sin(np.pi * V) * .0080], -1), 12, 8, 'metal', 'head', tag='metal', ml=1, imp=2.5)
    if k == 'scarf':
        q = Cap(hd, ([0, .8, 1.25, 1.60, 1.86, 2.2, np.pi], [.080, .066, .044, .037, .012, -.030, -.055]), .019, grooves=0, groove=0); q.vol = lambda l, v, D: .0185 + 0 * l; q.extra = lambda l, v, D: .0028 * np.cos(l * 7 + v * 6) * np.sin(np.pi * np.clip(v, 0, 1)); ch.surf(q.fn, 72, 34, 'hat', 'head', vs=np.r_[np.linspace(0, .94, 30), .965, .98, 1.], tag='hat', ao=.7, out=H); b0 = back(0, .122, -.042)
        for s in (1, -1): flap(ch, [b0, b0 + A([s * .022, .018, -.012]), b0 + A([s * .040, .020, -.050]), b0 + A([s * .046, .012, -.096])], .009, .026, .0045, 'hat', 'head', box=(.2, .1, .5, .6), wave=.5)
        knot(ch, b0, (.0155, .0125, .0135), 'hat', 'head')
    if k in ('turban', 'loose'):
        N = ((.052, .014, .0140, .0), (.070, -.004, .0150, 1.7), (.088, .010, .0135, 3.3)) if k == 'turban' else ((.054, .016, .0125, .4), (.071, -.010, .0120, 2.2))
        for z0, dz, rr, ph0 in N:
            def ring(U, V): l = 2 * np.pi * (U - .5); O = np.stack([0 * l, 0 * l + H[1] + .016 * hk, H[2] + (z0 + dz * np.cos(l + ph0 * .3)) * hk], -1); D = np.stack([np.sin(l), -np.cos(l), 0 * l], -1); C_ = ray(sd(th + .001), O, D, .2, 30); a = 2 * np.pi * V; f = 1 + .06 * np.cos(l * 5 + a * 2 + ph0) + .05 * np.cos(l * 9 - a + ph0 * 2); return C_ + D * (rr * (.80 if k == 'turban' else .55) * hk * f * np.cos(a) + .004)[..., None] + A([0, 0, 1]) * (rr * (1.05 if k == 'turban' else 1.25) * hk * f * np.sin(a))[..., None]
            ch.surf(ring, 96, 16, 'hat', 'head', ao=.8, out='tube', tag='hat', imp=.9)
        if c.get('crown'): q = Cap(hd, ([0, np.pi], [.060, .060]), th + .004, grooves=0, groove=0); q.vol = lambda l, v, D: th + .0045 + 0 * l; q.extra = lambda l, v, D: .0018 * np.cos(l * 6 + v * 5) * np.sin(np.pi * v); ch.surf(q.fn, 48, 16, 'hat', 'head', ao=.7, out=H, tag='hat', box=(0, .3, 1, .7))
        b0 = back(.032, .112, .060); flap(ch, [b0, b0 + A([.008, .014, -.026]), b0 + A([.014, .013, -.074])] if k == 'turban' else [back(-.060, .086, .064), back(-.074, .100, .036), back(-.078, .104, -.010), back(-.072, .100, -.052)], .010, .017 if k == 'turban' else .021, .004, 'hat', 'head', box=(.1, .1, .4, .6), wave=.4)
        if k == 'loose': knot(ch, back(-.058, .088, .066), (.013, .011, .012), 'hat', 'head')
    if k == 'wrapback':     # 只包後腦與後頸的髮束：額頭、頭頂的頭髮露出來
        Cb = back(0, .098, -.034)
        def sack(U, V):
            a = 2 * np.pi * U; v = V; r = pchip([0, .10, .28, .50, .72, .90, 1.], [.012, .040, .052, .050, .040, .026, .010])(v); z = pchip([0, .10, .28, .50, .72, .90, 1.], [.052, .050, .028, -.006, -.040, -.066, -.078])(v); y = pchip([0, .10, .28, .50, .72, .90, 1.], [.000, .004, .014, .020, .014, .002, -.006])(v); f = 1 + .05 * np.cos(a * 5 + v * 9) + .035 * np.cos(a * 9 - v * 13); return Cb + np.stack([np.cos(a) * r * 1.10 * f, y + np.sin(a) * r * .72 * f, z], -1) * hk
        ch.surf(sack, 48, 40, 'hat', 'head', tag='hat', ao=.8, out='u')
        def bandb(U, V):    # 從後頸往上繞到耳後的布邊
            l = np.pi + (U - .5) * 2.75; z = (-.030 + .050 * np.abs(U - .5) * 2 + (.030 - .060 * V)) * hk; O = np.stack([0 * l, 0 * l + H[1] + .012 * hk, H[2] + z], -1); D = np.stack([np.sin(l), -np.cos(l), 0 * l], -1); C_ = ray(sd(th), O, D, .2, 30); t = np.sin(np.pi * np.clip(V, 0, 1)) ** .5 * ss(0, .06, U) * ss(1, .94, U); return C_ + D * (.0010 + .0065 * t + .0012 * np.cos(V * 14 + U * 9))[..., None] * hk
        ch.surf(bandb, 60, 14, 'hat', 'head', tag='hat', ao=.8, out=H, box=(0, .1, 1, .5))
        for s, l in ((1, .115), (-1, .090)): b0 = back(s * .012, .128, -.058); flap(ch, [b0, b0 + A([s * .012, .012, -.018]), b0 + A([s * .020, .010, -.018 - l * .5]), b0 + A([s * .022, .004, -.018 - l])], .009, .019, .0038, 'hat', 'head', box=(.55, .2, .85, .8), wave=.5 * s)
        knot(ch, back(0, .130, -.055), (.014, .010, .012), 'hat', 'head')
    if k == 'band':
        def bd(U, V): l = 2 * np.pi * (U - .5); O = np.stack([0 * l, 0 * l + H[1] + .015 * hk, H[2] + (.056 + .010 * np.cos(l) + .020 * V) * hk], -1); D = np.stack([np.sin(l), -np.cos(l), 0 * l], -1); return ray(sd(th * (1 - .7 * ss(0, 1., np.cos(l).max() * 0 + np.cos(l)))), O, D, .2, 30) + D * (.0030 * np.sin(np.pi * np.clip(V, 0, 1)) ** .4 + .0005)[..., None]
        ch.surf(bd, 72, 8, 'hat', 'head', tag='hat', out=H)
def underhat(ch, hd, info, th=.017):
    """笠蓋住的頭髮往下壓，不要穿出來"""
    if not info or info['tl'][1, 1] < .5: return
    for p in ch.parts:
        if p['tag'] != 'hair' or p['grp'] == 'braid': continue
        q = (p['P'] - info['hb']) @ info['tl']; r = np.hypot(q[:, 0], q[:, 1]); zm = info['Hh'] * (1 - np.clip(r / info['R'], 0, 1) ** 1.12) - th; m = q[:, 2] > zm; q[m, 2] = zm[m]; p['P'] = q @ info['tl'].T + info['hb']
def strap(ch, sc, pts, tile, wh, W=None, n=40, o=.0035, ml=2, tag='cloth', closed=False):
    """沿衣服表面走的帶子：把粗略路徑推到最外層表面上"""
    import rig
    P = spline(pts)(np.linspace(0, 1, n)); Q, N = sc.outer(P, o + wh[1] * .6); Q = np.stack([gaussian_filter(Q[:, i], 1.6, mode='nearest') for i in range(3)], -1); N = nz(np.stack([gaussian_filter(N[:, i], 2., mode='nearest') for i in range(3)], -1)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; s /= s[-1]; up = lambda p_: nz(np.stack([np.interp(np.linspace(0, 1, p_.shape[-2])[None] + 0 * p_[..., 0], s, N[:, i]) for i in range(3)], -1)); return ch.surf(sweep(Q, lambda t: wh[0] + 0 * t, lambda t: wh[1] + 0 * t, up=up), 8, n, tile, W or ch.strapw, tag=tag, ml=ml)
