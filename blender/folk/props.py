# 配件：領、扣、腰帶、鞋、綁腿、背包、畫卷、茶簍、珠串、耳飾、網袋、布搭子……
import numpy as np, math
from form import *
from paint import *
from mesh import gridT, vnormals, BI, NB
from hats import strap, flap, knot
import rig, skin
# ---- 小色塊貼圖
DEF = dict(seed=('#6f9471', 'gem'), foldcloth=('#38506e', 'edge'), book=('#40506a', 'book'), band=('#a89468', 'webbing'), wrapcloth=('#55606a', 'cloth'), deed=('#d9b65a', 'paper'), dazi=('#8c8468', 'dazi'), sock=('#e6dfd0', 'cloth'), trimv=('#3f5862', 'cloth'), eartube=('#a98a55', 'wood'), sole=('#ddd2bb', 'flat'), shoe=('#3c3440', 'shoe'), belt=('#9c4334', 'sash'), knot=('#9c4334', 'cloth'), wood=('#8a5f3c', 'wood'), paper=('#efe4cb', 'paper'), leather=('#9a6236', 'leather'), metal=('#d8b056', 'metal'), collar=('#e9dfc8', 'cloth'), trim=('#e9dfc8', 'cloth'), button=('#d8b056', 'metal'), cord=('#b23c30', 'cord'), inner=('#8f6e44', 'weave'), accent=('#c9543f', 'flat'), wrap=('#ece4d2', 'wrap'), bamboo=('#b08a4c', 'wood'), basket=('#c79a58', 'basket'), towel=('#efe9da', 'cloth'), leaf=('#6f9a4a', 'leaf'), net=('#b9a27a', 'net'), agate=('#b8452c', 'gem'), wbead=('#e6dfcf', 'gem'), rbead=('#a8401f', 'gem'), lbead=('#3f6a8f', 'gem'), bead=('#e8dfcc', 'gem'), bead2=('#4f7f96', 'gem'), straw=('#c2a263', 'cord'), brass=('#c39a4c', 'metal'), silver=('#cfd2d6', 'metal'), oilpaper=('#8a5a30', 'oilpaper'), apron=('#2c4a7c', 'cloth'))
SIZE = dict(foldcloth=(80, 60), book=(60, 90), band=(24, 160), wrapcloth=(70, 60), deed=(40, 40), dazi=(90, 180), belt=(180, 44), wrap=(96, 110), basket=(200, 120), shoe=(110, 70), net=(130, 130), leather=(70, 60), towel=(60, 120), inner=(80, 60), leaf=(60, 40), wood=(40, 60), bamboo=(40, 60), collar=(120, 24), paper=(70, 70), oilpaper=(96, 60))
def swatch(ch, p, name, alias=None):
    n = alias or name
    if n in ch.tiles: return n
    col, kind = (p.get('sw', {}).get(name) or DEF[name])[:2]; col = h2(col) if isinstance(col, str) else col; seed = p.get('seed', 1) + sum(map(ord, name))
    def f(w, h, ctx):
        U, V = grid(w, h); im = np.tile(col, (h, w, 1))
        if kind == 'cloth': im = cloth(col, w, h, seed) * (1.05 - .14 * V)[..., None]
        elif kind == 'wood': im = im * (1 + .09 * pnoise(h, w, 14, .8, seed) - .10 * V)[..., None]
        elif kind == 'cord': im = im * (1 - .22 * ss(.1, .9, np.cos((V * 11 + U * 2) * 2 * np.pi)))[..., None]
        elif kind == 'leather': im = cloth(col, w, h, seed, vary=2.) * (1.10 - .22 * V)[..., None]; im = mix(im, im * 0 + shift(col, 5, .7, 1.7), ((np.abs(V - .16) < .02) | (np.abs(V - .84) < .02)) * (np.sin(U * 2 * np.pi * 18) > -.2) * .7); im = worn(im, np.clip(pnoise(h, w, 3, 3, seed) - .8, 0, 1), .3)
        elif kind == 'wrap': k = (V * 9 + U) % 1; im = cloth(col, w, h, seed) * (1 - .34 * np.exp(-((k - .02) / .06) ** 2) - .34 * np.exp(-((k - 1.02) / .06) ** 2) + .07 * np.exp(-((k - .30) / .2) ** 2))[..., None]; m = p.get('mud', 0); im = mix(im, im * .55 + h2('#8f7350') * .45, np.clip(ss(.35, 1.05, V + .10 * pnoise(h, w, 5, 5, seed)) * m, 0, .85))
        elif kind == 'shoe': im = cloth(col, w, h, seed, 'felt') * (1 + .06 * np.cos(U * 2 * np.pi))[..., None]; m = p.get('mud', 0); im = mix(im, im * .5 + h2('#8f7350') * .5, np.clip(ss(.55, 1.1, V + .12 * pnoise(h, w, 4, 4, seed)) * m, 0, .8))
        elif kind == 'sash': n = pnoise(h, w, 2, 30, seed); im = cloth(col, w, h, seed) * (1 - .34 * np.exp(-((V - .50 + .05 * np.sin(U * 14) + .02 * n) / .045) ** 2) - .24 * np.exp(-((V - .22 + .04 * np.sin(U * 9 + 1)) / .035) ** 2) - .22 * np.exp(-((V - .78 + .04 * np.sin(U * 11 + 2)) / .035) ** 2) + .09 * np.exp(-((V - .36) / .07) ** 2) + .07 * np.exp(-((V - .65) / .06) ** 2))[..., None]
        elif kind == 'metal': im = im * (1 + .35 * np.exp(-((V - .32) / .10) ** 2) - .25 * ss(.5, 1, V))[..., None]
        elif kind == 'gem': im = im * (1 - .22 * ss(.45, 1, V))[..., None]; im = mix(im, im * 0 + 1, np.exp(-((V - .30) / .10) ** 2 - ((U - .25) / .12) ** 2) * .5)
        elif kind == 'paper': im = im * (1 + .03 * pnoise(h, w, 5, 5, seed) + .02 * pnoise(h, w, .7, 4, seed))[..., None]
        elif kind in ('basket', 'weave'):
            nx, ny = (30, 16) if kind == 'basket' else (26, 8); q = ((np.floor(U * nx) + np.floor(V * ny)) % 2); a = np.abs((U * nx) % 1 - .5) * 2; b = np.abs((V * ny) % 1 - .5) * 2; im = im * (.88 + .16 * q - .20 * np.maximum(a, b) ** 5)[..., None] * (1 + .05 * pnoise(h, w, 9, 9, seed))[..., None]
        elif kind == 'webbing': im = im * (1 - .20 * (np.abs((V * 46) % 1 - .5) > .30) * (np.abs(U - .5) < .42) - .16 * (np.abs(np.abs(U - .5) - .30) < .05))[..., None] * (1 + .05 * pnoise(h, w, 1, 1, seed))[..., None]
        elif kind == 'edge': im = cloth(col, w, h, seed, 'hemp'); im = mix(im, im * .62, (np.abs(V - .20) < .035) | (np.abs(V - .42) < .02))      # 折起來的布：只有素邊
        elif kind == 'book': im = cloth(col, w, h, seed); im = mix(im, im * 0 + h2('#efe7d2'), ((np.abs(U - .30) < .055) & (V > .2) & (V < .8)) * .9); im = mix(im, im * 0 + h2('#e9e0c8'), (np.abs(U - .82) < .008) * 1. + ((U > .82) & (np.abs((V * 5) % 1 - .5) < .03)) * 1.)
        elif kind == 'dazi': im = cloth(col, w, h, seed, 'hemp'); im = mix(im, im * 0 + shift(col, 0, .8, .62), (np.abs(np.abs(U - .5) - .33) < .018) * .8); im = im * (1 - .25 * np.exp(-((V - .5) / .02) ** 2))[..., None]
        elif kind == 'oilpaper': r_ = np.abs(np.sin(U * np.pi * 12)); im = im * (1 - .30 * ss(.55, .0, r_) + .10 * ss(.6, 1., r_))[..., None] * (1 + .05 * pnoise(h, w, 3, 3, seed))[..., None]; im = mix(im, im * 0 + shift(col, 6, .8, 1.5), np.exp(-((V - .5) / .28) ** 2) * ss(.7, 1., r_) * .30)      # 傘骨之間的油紙微微透亮
        elif kind == 'leaf': im = im * (1 + .16 * pnoise(h, w, 3, 3, seed))[..., None]
        elif kind == 'net':     # 勾網：交錯的繩結，孔用深色表示
            nx = 9; a = (U + V) * nx; b = (U - V) * nx; d = np.minimum(np.abs(a % 1 - .5), np.abs(b % 1 - .5)); hole = ss(.10, .22, .5 - d) * 0 + ss(.28, .14, np.abs(.5 - d)) * 0 + ss(.16, .30, d); im = mix(im * (1 + .1 * pnoise(h, w, 1, 1, seed))[..., None], im * 0 + shift(col, -6, 1.2, .42), hole * .85)
        return im
    w, h = SIZE.get(name, (34, 30)); ch.tile(n, w, h, f); return n
# ---- 領口
def neckloop(co):
    """領圈：前片與後片頂緣接成一圈，從背後中央開始"""
    F, B_ = co.G['F'], co.G['B']; i = np.where(np.abs(co.xb) <= co.rn + 1e-9)[0]; f, b = F[i, 0], B_[i, 0]; L = np.concatenate([b[len(b) // 2:], f[::-1][1:], b[1:len(b) // 2]]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.concatenate([L, L[:1]]), axis=0), axis=1))]; n = 72; q = np.linspace(0, t[-1], n, endpoint=False); C = np.concatenate([L, L[:1]]); P = np.stack([np.interp(q, t, C[:, k]) for k in range(3)], 1); return np.stack([gaussian_filter(P[:, k], 1.2, mode='wrap') for k in range(3)], 1)
def add_collar(ch, co, J, p, h=.018, tile='collar', gap=.05, lean=.10, th=.0030, o=.0):
    """立領：清末只有一兩公分高，前面留一個小缺口"""
    L = neckloop(co); n = len(L); c = L.mean(0); d = nz((L - c) * A([1, 1, 0])); ang = np.arctan2(L[:, 0], -(L[:, 1] - c[1])); i0 = np.argmin(np.abs(ang)); L, d, ang = [np.roll(q, -i0, 0) for q in (L, d, ang)]; L, d = [np.concatenate([q, q[:1]]) for q in (L, d)]; u = np.linspace(0, 1, n + 1)
    e = ss(0, gap, u) * ss(1, 1 - gap, u); H_ = h * (.35 + .65 * e); rows = [(-.0045, .0012 + o), (.0, .0022 + o), (.45, .0020 + o), (.92, .0012 + o), (1., -.0004 + o), (.92, -th + o), (.3, -th - .001 + o), (-.10, -th - .002 + o)]; P = np.stack([L + d * (q[1] - lean * np.clip(q[0], 0, 1)[None][0] * H_ if False else (q[1] - lean * np.clip(q[0], 0, 1) * H_))[:, None] + A([0, 0, 1.]) * ((q[0] if q[0] > 0 else 0) * H_ + (q[0] if q[0] < 0 else 0))[:, None] for q in rows], 1); T = gridT(n + 1, len(rows)); Q = P.reshape(-1, 3); f = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); m = Q[T].mean(1); cc = np.repeat((L + d * -.001 + A([0, 0, 1]) * (H_ * .45)[:, None])[:, None], len(rows), 1).reshape(-1, 3)[T].mean(1); T = T if (f * (m - cc)).sum() > 0 else T[:, ::-1]
    U = np.repeat(u[:, None], len(rows), 1); V = np.tile(np.linspace(0, 1, len(rows)), (n + 1, 1)); ch.add(P, T, np.stack([U, V], -1), swatch(ch, p, tile), rig.necks if False else (lambda P_: rig.upper(P_, J, 0 * P_[:, 0])), tag='cloth', grp='collar', imp=1.2)
def add_neckband(ch, co, J, p, tile='trim', r=.0036, o=.0015):
    """無領：領圈只有一道滾條"""
    L = neckloop(co); c = L.mean(0); d = nz((L - c) * A([1, 1, 0])); L = np.concatenate([L, L[:1]]); d = np.concatenate([d, d[:1]]); n = len(L); a = np.linspace(0, 2 * np.pi, 9); P = L[:, None] + d[:, None] * (o + r * 1.1 * np.cos(a))[None, :, None] + A([0, 0, 1.]) * (r * np.sin(a) + .0008)[None, :, None]; T = gridT(n, 9); Q = P.reshape(-1, 3); f = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); m = Q[T].mean(1) - np.repeat(L[:, None], 9, 1).reshape(-1, 3)[T].mean(1); T = T if (f * m).sum() > 0 else T[:, ::-1]; ch.add(P, T, np.stack([np.repeat(np.linspace(0, 1, n)[:, None], 9, 1), np.tile(np.linspace(0, 1, 9), (n, 1))], -1), swatch(ch, p, tile), lambda P_: rig.upper(P_, J, 0 * P_[:, 0]), tag='cloth', imp=1.)
def on(co, X, Y, o=.002, back=False):
    P = co.at(A([float(X)]), A([float(Y)]), back, o)[0]; e = .004; a = co.at(A([X + e, X - e]), A([Y, Y]), back, o); b = co.at(A([X, X]), A([Y + e, Y - e]), back, o); n = nz(np.cross(a[0] - a[1], b[0] - b[1])); n = n * (1 if (n[1] < 0) ^ back else -1); return P, n, nz(a[0] - a[1]), nz(b[0] - b[1])
def add_frogs(ch, co, J, p, pts, L=.026, r=.0021, tile='button', ball=None):
    """盤扣：一字布條加結成球的扣子。pts：(版型 x, y, 旋轉)"""
    t1 = swatch(ch, p, tile); t2 = swatch(ch, p, ball or tile); W = lambda P: rig.coat(P, np.full(len(P), 0.), 0, co.W, J, .6, False)
    for x, y, a in pts:
        P, n, u, v = on(co, x, y, .0022); d = u * math.cos(a) + v * math.sin(a); s = np.cross(n, d); Wx = lambda P_, x=x, y=y: rig.coat(P_, np.full(len(P_), x), y, getattr(co, 'Wr', co.W), J, .6, False, A0=co.A0)
        for sg in (1, -1): ch.surf(sweep([P + d * sg * .001 + s * .0012 + n * .0006, P + d * sg * L * .5 + s * .0014, P + d * sg * L], lambda t: r * 1.25 * (1 - .25 * t), lambda t: r + 0 * t, up=n), 6, 6, t1, Wx, tag='cloth', ml=1, imp=.8)
        ch.surf(lambda U, V: P + n * .0030 + (u * np.cos(2 * np.pi * U)[..., None] + v * np.sin(2 * np.pi * U)[..., None]) * (np.sin(np.pi * V) * .0052)[..., None] + n * (np.cos(np.pi * V) * .0040)[..., None], 10, 6, t2, Wx, tag='metal', ml=1, imp=.8)
# ---- 腰帶
def add_belt(ch, sc, J, p, z=.934, half=.024, tail=(.55, .19, .15), tile='belt', o=.0035, th=.0050, tilt=.004, knotr=(.0165, .0125, .0145)):
    n = 96; th_ = np.linspace(-np.pi, np.pi, n + 1); v = np.linspace(-1, 1, 7); D = np.stack([np.sin(th_), -np.cos(th_), 0 * th_], 1); zz = z + tilt * np.cos(th_); R = []
    for q in np.linspace(-.8, .8, 4): P0 = np.stack([0 * th_, 0 * th_ + .004, zz + q * half], 1); far = P0 + D * .5; i, t = sc.hit(far, -D); R.append(np.where(i >= 0, .5 - t, .12))
    r = np.percentile(A(R), 75, axis=0); r = np.maximum(gaussian_filter(r, 2.2, mode='wrap'), gaussian_filter(r, 6, mode='wrap')); r[-1] = r[0]; prof = np.clip(1 - np.abs(v) ** 3.5, 0, 1) ** .5; fold = .0016 * np.cos(v[None] * 7 + 1.2 * np.sin(th_[:, None] * 2)); P = np.stack([0 * th_, 0 * th_ + .004, zz], 1)[:, None] + D[:, None] * (r[:, None] + o - .004 + (th + .004) * prof[None] + fold * prof[None])[..., None] + A([0, 0, 1.]) * (v * half)[None, :, None]; T = gridT(n + 1, 7); Q = P.reshape(-1, 3); f = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); T = T if (f * np.repeat(D[:, None], 7, 1).reshape(-1, 3)[T].mean(1)).sum() > 0 else T[:, ::-1]; ch.add(P, T, np.stack([np.repeat(np.linspace(0, 1, n + 1)[:, None], 7, 1), np.tile((v[None] + 1) / 2, (n + 1, 1))], -1), swatch(ch, p, tile), {'hip': .5, 'torso': .5}, tag='cloth', imp=1.1)
    J['belt'] = (z, lambda a: np.interp((a + np.pi) % (2 * np.pi) - np.pi, th_, r) + o + th)
    if tail:
        a, l1, l2 = tail; ra = J['belt'][1](a); o_ = A([math.sin(a), -math.cos(a), 0.]); s = A([math.cos(a), math.sin(a), 0]); b0 = o_ * ra + A([0, .004, z]); knot(ch, b0 + o_ * .002, (knotr[0], knotr[1], knotr[2]), swatch(ch, p, 'knot'), 'hip', ml=2)
        for q, l, sw in ((-.010, l1, -.020), (.012, l2, .022)):
            if l <= 0: continue
            pts = [b0 + s * q * .5 + o_ * .004 - A([0, 0, .006]), b0 + s * (q + sw * .3) - A([0, 0, l * .33]), b0 + s * (q + sw * .9) - A([0, 0, l * .68]), b0 + s * (q + sw * 1.3) - A([0, 0, l])]; Q, N = sc.outer(A(pts[1:]), .0055); pts = [pts[0] + o_ * .004] + [q_ + A([0, 0, 0]) for q_ in Q]; flap(ch, pts, .0085, .0165, .0036, swatch(ch, p, tile), {'hip': .55, 'skF': .45}, up=o_, n=14, wave=.45 * (1 if sw > 0 else -1), box=(.1, .05, .5, .95))
# ---- 鞋襪
def add_shoes(ch, J, b, p, kind='cloth'):
    fk = b.get('fo', 1.)
    if kind == 'cloth':
        f0 = skin.footsdf(b, 0, toes=False, th=.0035); top = lambda q: .058 + .22 * np.clip(q[..., 1] / fk + .012, -.02, .05) + .10 * np.clip(-(q[..., 1] / fk + .045), 0, .05); sdf = lambda q: smax(f0(q), q[..., 2] - top(q) * fk, .003); V, F = skin.mc(sdf, A([-.052, -.148, .004]) * fk, A([.056, .078, .085]) * fk, .0024 * fk); N = -grad(lambda q: -sdf(q), V, .001); m = V[F].mean(1); keep = m[:, 2] < top(m) * fk - .0012; swatch(ch, p, 'shoe'); swatch(ch, p, 'sole')
        def shoepaint(w, h, ctx):
            U, Vv = grid(w, h); a = 2 * np.pi * U; base = ch_shoe(w, h, ctx); y = Vv; e = pnoise(h, w, 3, 3, 9); return base
        for S in 'LR':
            s, R_, o = skin.footframe(J, S); M = R_ @ np.diag([s, 1., 1.]); P = o + V @ M.T; Nw = N @ M.T; T = F[keep]; T = T if s > 0 else T[:, ::-1]; n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (n * Nw[T].sum(1)).sum() > 0 else T[:, ::-1]; uv = np.stack([(V[:, 1] / fk + .146) / .222, 1 - np.clip(V[:, 2] / fk / .075, 0, 1)], 1); ch.add(P, T, uv, 'shoe', lambda q: rig.leg(q, J), N=Nw, tag='shoe', grp='foot' + S)
            def sole(U, V_):     # 千層底：白邊
                a = 2 * np.pi * U; y0, y1 = .066, -.137; t = (np.cos(a) + 1) / 2; yy = y0 + (y1 - y0) * (1 - t); w = np.interp(1 - t, [0, .08, .25, .45, .68, .88, 1], [.0, .021, .0285, .0275, .0365, .030, .0]) * (1.03); cx = np.interp(1 - t, [0, .3, .65, 1], [0, .001, .002, -.004]); zz = np.interp(V_, [0, .02, .10, .5, .90, .98, 1], [.0005, .0005, .0015, .0060, .0112, .0122, .0122]); rr = np.interp(V_, [0, .02, .10, .5, .90, .98, 1], [0., .97, 1., 1.015, 1., .97, .85]); q = np.stack([cx + np.sign(np.sin(a)) * w * rr, -.035 + (yy + .035) * (1 - (1 - rr) * .4), zz], -1) * fk; return o + q @ M.T
            ch.surf(sole, 56, 10, 'sole', lambda q: rig.leg(q, J), us=np.linspace(0, 1, 57), tag='shoe', grp='sole' + S, imp=.9)
    if kind == 'straw':
        skin.add_feet(ch, J, b, p, splay=.2); st = swatch(ch, p, 'straw'); f0 = skin.footsdf(b, .2)
        for S in 'LR':
            s, R_, o = skin.footframe(J, S); M = R_ @ np.diag([s, 1., 1.])
            def sole(U, V_): a = 2 * np.pi * U; t = (np.cos(a) + 1) / 2; yy = .068 + (-.128 - .068) * (1 - t); w = np.interp(1 - t, [0, .08, .25, .45, .68, .88, 1], [0, .022, .031, .030, .040, .034, 0]); zz = np.interp(V_, [0, .05, .5, .95, 1], [-.0005, -.0005, .0035, .0075, .0075]); rr = np.interp(V_, [0, .05, .5, .95, 1], [.02, .96, 1.03, .96, .02]); q = np.stack([.002 + np.sign(np.sin(a)) * w * rr, -.03 + (yy + .03) * np.maximum(rr, .0), zz], -1) * fk; return o + q @ M.T
            ch.surf(sole, 48, 8, st, lambda q: rig.leg(q, J), tag='shoe', imp=.8, ml=1)
            for pts in ([(-.030, -.060, .012), (-.022, -.048, .040), (.004, -.040, .048), (.024, -.036, .036), (.034, -.030, .012)], [(-.031, .010, .014), (-.026, .000, .050), (-.006, -.030, .060), (.004, -.070, .034), (-.010, -.104, .020)], [(.032, .012, .014), (.027, .000, .050), (.008, -.030, .060), (.002, -.070, .034)], [(-.027, .010, .058), (-.022, .030, .066), (0, .040, .066), (.022, .030, .066), (.027, .010, .058), (.012, -.022, .064), (-.012, -.022, .064), (-.027, .010, .058)]):
                Q = spline(A(pts))(np.linspace(0, 1, 26)) * fk
                for _ in range(8): Q = Q - (f0(Q) - .0022)[:, None] * grad(f0, Q)
                Q = np.maximum(Q, [-9, -9, .004]); Q = o + Q @ M.T; ax = o + A([0, -.02, .03]); ch.surf(sweep(Q, lambda t: .0030 + 0 * t, lambda t: .0021 + 0 * t, up=lambda q_: nz(q_ - ax)), 6, 26, st, lambda q: rig.leg(q, J), tag='cloth', ml=1, imp=.7)
def add_socks(ch, J, b, p, z1=.26, tile='wrap', wrapk=0., r0=.0042, zlo=.050):
    """布襪或綁腿：貼著小腿，綁腿有一圈圈的疊邊"""
    rr, li = skin.legradius(b); t = swatch(ch, p, tile)
    for s, S in ((1, 'L'), (-1, 'R')):
        c = skin.legpath(J, S); vz = lambda V: V * 1.; v0 = np.interp(-z1, -c(np.linspace(0, 1, 100))[:, 2], np.linspace(0, 1, 100))
        def fn(U, V):
            v = v0 + (1.055 - v0) * V; a = 2 * np.pi * U; P = c(np.minimum(v, 1.)); k = (V * 9 + U) % 1; r = rr(np.minimum(v, 1.)) * (1 + .26 * li * np.exp(-((v - .665) / .085) ** 2) * np.clip(-np.sin(a), 0, 1) ** 1.3) + r0 + wrapk * (.0036 * (1 - k)) + .004 * np.exp(-((V - .0) / .03) ** 2) * wrapk; r = r - .003 * ss(.97, 1.05, v); return P + np.stack([np.cos(a) * r, -np.sin(a) * r, 0 * r], -1) - A([0, 0, 1.]) * (np.maximum(v - 1, 0) * .85)[..., None]
        ch.surf(fn, 28, 80 if wrapk else 24, t, lambda P: rig.leg(P, J), tag='cloth', grp='sock' + S, imp=.9)
# ---- 小型立體
def cyl(ch, a, b, r, tile, W, nu=14, ml=2, cap=.12, imp=1., tag='wood', r1=None):
    a, b = A(a, float), A(b, float); d = nz(b - a); x = nz(np.cross(d, A([.3, .2, 1.]))); y = np.cross(d, x); L = np.linalg.norm(b - a); r1 = r if r1 is None else r1; vs = [0, .02, .06, .10, .30, .5, .70, .90, .94, .98, 1]; q = [0, .8, 1, 1, 1, 1, 1, 1, 1, .8, 0]; l = [0, 0, .004, .02, .27, .5, .73, .98, .996, 1, 1]
    return ch.surf(lambda U, V: a + d * (np.interp(V, vs, l) * L)[..., None] + (x * np.cos(2 * np.pi * U)[..., None] + y * np.sin(2 * np.pi * U)[..., None]) * (np.interp(V, vs, q) * (r + (r1 - r) * np.interp(V, vs, l)))[..., None], nu, 10, tile, W, vs=vs, tag=tag, ml=ml, imp=imp)
def rbox(ch, c, h, tile, W, rot=None, p=5., ml=2, nu=28, nv=14, imp=1., tag='leather', bulge=0.):
    Q = np.eye(3) if rot is None else rot; f = lambda x: np.sign(x) * np.abs(x) ** (2 / p)
    def fn(U, V): a = 2 * np.pi * U; b = np.pi * (V - .5); x = f(np.cos(b)) * f(np.cos(a)); y = f(np.cos(b)) * f(np.sin(a)); z = f(np.sin(b)); k = 1 + bulge * (1 - z * z); return A(c) + np.stack([x * h[0] * k, y * h[1] * k, z * h[2]], -1) @ Q.T
    return ch.surf(fn, nu, nv, tile, W, tag=tag, ml=ml, imp=imp)
def ball(ch, c, r, tile, W, nu=10, nv=7, ml=1, imp=1., tag='metal', ax=None):
    r = A([r, r, r], float) if np.ndim(r) == 0 else A(r, float); return ch.surf(lambda U, V: A(c) + np.stack([np.cos(2 * np.pi * U) * np.sin(np.pi * V) * r[0], np.sin(2 * np.pi * U) * np.sin(np.pi * V) * r[1], np.cos(np.pi * V) * r[2]], -1), nu, nv, tile, W, tag=tag, ml=ml, imp=imp)
def tube(ch, P, r, tile, W, nu=8, nv=16, ml=1, up=None, tag='cloth', imp=1., flat=None): return ch.surf(sweep(P, lambda t: (r if flat is None else flat[0]) + 0 * t, lambda t: (r if flat is None else flat[1]) + 0 * t, up=up), nu, nv, tile, W, tag=tag, ml=ml, imp=imp)
def beads(ch, Q, W, spec, ml=1, nu=8):
    """沿曲線 Q 穿珠。spec：[(貼圖, 長, 半徑, 形狀)...]，形狀 1 是圓珠、.35 是管珠"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; at = lambda x: A([np.interp(x, s, Q[:, j]) for j in range(3)]); L = sum(q[1] for q in spec); k = s[-1] / L; x = 0
    for t, l, r, sh in spec:
        m = x + l * k / 2; x += l * k; q0 = at(m); tg = nz(at(m + .003) - at(m - .003)); a = nz(np.cross(tg, [0, 0, 1.] if abs(tg[2]) < .9 else [0, 1., 0])); b = np.cross(tg, a); h = l * k * .48; ch.surf(lambda U, V, q0=q0, tg=tg, a=a, b=b, h=h, r=r, sh=sh: q0 + tg * (-np.cos(np.pi * V) * h)[..., None] + (a * np.cos(2 * np.pi * U)[..., None] + b * np.sin(2 * np.pi * U)[..., None]) * (r * np.sin(np.pi * V) ** sh)[..., None], nu, 6, t, W, tag='metal', ml=ml, imp=1.1, grp='beads')
def ring3(ch, c, ax, R, r, tile, W, nu=18, nv=6, ml=1, imp=1.2, sq=1., tag='metal'):
    ax = nz(A(ax, float)); x = nz(np.cross(ax, A([.21, .3, 1.]))); y = np.cross(ax, x); return ch.surf(lambda U, V: A(c) + (x * np.cos(2 * np.pi * U)[..., None] + y * np.sin(2 * np.pi * U)[..., None] * sq) * (R + r * np.cos(2 * np.pi * V))[..., None] + ax * (r * np.sin(2 * np.pi * V))[..., None], nu, nv, tile, W, tag=tag, ml=ml, imp=imp, out='tube')
# ---- 每個人身上的東西
def add(ch, X):
    """X：build 傳來的所有東西"""
    c, p, J, b, co, hd = X['c'], X['p'], X['J'], X['b'], X['co'], X['hd']; pr = c.get('props', ()); S_ = lambda n, a=None: swatch(ch, p, n, a); D = ch.defer; tw = ch.strapw; ov = X['ov'] or co; o3 = lambda sc, P, o=0.: sc.outer(A(P), o)
    if 'scroll' in pr:
        def f(sc):
            a = A([-.118, .150, 1.165]); b_ = A([.128, .165, .905]); d = nz(b_ - a); W = {'torso': 1.}; S_('paper'); S_('wood'); S_('cord'); cyl(ch, a, b_, .0265, 'paper', W, 18); cyl(ch, a - d * .030, a + d * .004, .0125, 'wood', W, 12, 1); cyl(ch, b_ - d * .004, b_ + d * .030, .0125, 'wood', W, 12, 1)
            for t in (.28, .72): m = a + (b_ - a) * t; cyl(ch, m - d * .008, m + d * .008, .0284, 'cord', W, 18, 1)
            m = a + (b_ - a) * .28; tube(ch, [m + A([0, .027, .0]), m + A([.018, .032, -.04]), m + A([.022, .026, -.095])], .003, 'cord', W, 6, 8, 1, flat=(.0055, .0025), up=(0, 1, 0))
            for t in (.30, .70): m = a + (b_ - a) * t; tube(ch, [m + A([0, -.010, 0]), m + A([0, -.070, 0])], .004, 'cord', W, 6, 3, 1)
        D(f)
    if 'bag' in pr:
        def f(sc):
            S_('leather'); S_('metal'); W = {'hip': .75, 'skF': .1, 'legL': .15}; q, n = o3(sc, [[.175, .015, .800]], .028); c0 = q[0]; Q = rotz(math.pi / 2 - .10); rbox(ch, c0, (.056, .025, .046), 'leather', W, Q, bulge=.05); rbox(ch, c0 + A([.005, 0, .021]), (.060, .029, .030), 'leather', W, Q, p=4.); ball(ch, c0 + A([.034, -.003, .004]), (.005, .008, .008), 'metal', W)
            strap(ch, sc, [(.180, .010, .860), (.150, -.060, .960), (.075, -.115, 1.07), (-.020, -.110, 1.150), (-.078, -.050, 1.215), (-.092, .020, 1.228), (-.070, .085, 1.17), (0, .120, 1.08), (.090, .110, .97), (.165, .050, .880), (.180, .012, .855)], 'leather', (.0085, .0028), n=60)
        D(f)
    if 'brushes' in pr:
        def f(sc):
            S_('bamboo'); S_('wood'); S_('cord'); q, n = o3(sc, [[-.128, -.060, .885]], .020); c0 = q[0]; W = {'hip': .85, 'skF': .15}; cyl(ch, c0 + A([0, 0, -.058]), c0 + A([-.004, -.004, .030]), .0165, 'bamboo', W, 12, 1)
            for i, (x, y, l) in enumerate(((0, -.005, .050), (.007, .005, .040), (-.007, .004, .058))): cyl(ch, c0 + A([x - .004, y - .004, .02]), c0 + A([x * 1.6 - .006, y * 1.4 - .006, .030 + l]), .0034, 'wood' if i == 1 else 'cord' if i == 0 else 'bamboo', W, 6, 0)
        D(f)
    if 'towel' in pr:
        def f(sc): S_('towel'); P = [(-.066, -.118, 1.035), (-.070, -.110, 1.12), (-.074, -.070, 1.195), (-.060, .020, 1.250), (0, .062, 1.262), (.060, .020, 1.250), (.074, -.070, 1.195), (.072, -.110, 1.12), (.070, -.118, .995)]; strap(ch, sc, P, 'towel', (.0215, .0055), n=54, o=.003)
        D(f)
    if 'basket' in pr or 'backbasket' in pr:    # 背上的茶簍
        def f(sc):
            S_('basket'); S_('leaf'); S_('leather'); q, n = o3(sc, [[0, .12, 1.06]], 0.); c0 = q[0] + A([0, .074, -.020]); W = {'torso': 1.}; pv = [0, .05, .55, .80, .88, .93, 1]
            ch.surf(lambda U, V: c0 + (lambda r, z, a: np.stack([np.cos(a) * r * 1.18, np.sin(a) * r * .85, z], -1))(np.interp(V, pv, [.0, .078, .098, .080, .085, .079, .070]), np.interp(V, pv, [-.118, -.118, -.020, .074, .090, .088, .04]), 2 * np.pi * U), 32, 20, 'basket', W, tag='wood', imp=.9); ch.surf(lambda U, V: c0 + A([0, 0, .062]) + np.stack([np.cos(2 * np.pi * U) * np.sin(np.pi * V) * .086, np.sin(2 * np.pi * U) * np.sin(np.pi * V) * .061, np.cos(np.pi * V) * .036 + .006 * np.cos(2 * np.pi * U * 7) * np.sin(np.pi * V)], -1), 28, 12, 'leaf', W, tag='leaf', imp=.8)
            for s in (1, -1): strap(ch, sc, [(s * .045, .115, 1.13), (s * .060, .070, 1.215), (s * .068, .000, 1.245), (s * .072, -.060, 1.21), (s * .080, -.105, 1.13), (s * .100, -.085, 1.04), (s * .125, -.010, .985), (s * .100, .080, .975), (s * .055, .115, 1.0)], 'leather', (.0095, .0028), n=44)
        D(f)
    if 'creel' in pr:       # 竹魚簍：斜揹一條細繩，靠在右後腰
        def f(sc):
            t = S_('basket'); W = {'hip': .8, 'skB': .1, 'legR': .1}; a0 = -1.95; q, n = o3(sc, [[math.sin(a0) * .17, -math.cos(a0) * .15, .815]], 0.); o_ = nz(n[0] * A([1, 1, 0])); m = q[0] + o_ * .052; pz, pr_ = [0, .04, .30, .62, .80, .93, 1.], [.0, .042, .060, .047, .033, .036, .041]
            def cr(U, V): r = pchip(pz, pr_)(V); a = 2 * np.pi * U; return m + np.stack([np.cos(a) * r, np.sin(a) * r * .86, -.078 + .150 * V], -1)
            ch.surf(cr, 30, 20, t, W, tag='wood', imp=.9); ch.surf(lambda U, V: m + np.stack([np.cos(2 * np.pi * U) * .0385 * (1 - V), np.sin(2 * np.pi * U) * .0335 * (1 - V), .066 - .030 * V], -1), 18, 3, S_('inner'), W, tag='wood', ml=1); ring3(ch, m + A([0, 0, .072]), (0, 0, 1), .0405, .0028, S_('bamboo'), W, 28, 6, ml=1, imp=.8, sq=.86)
            strap(ch, sc, [tuple(m + A([.018, -.030, .070])), (-.135, -.070, .960), (-.040, -.112, 1.070), (.040, -.096, 1.160), (.078, -.030, 1.222), (.078, .040, 1.220), (.030, .105, 1.120), (-.060, .115, 1.010), tuple(m + A([.010, .030, .070]))], S_('cord'), (.0046, .0036), n=60)
        D(f)
    if 'necklace' in pr:     # 兩圈長珠
        def f(sc):
            a_, w_ = S_('agate'), S_('bead')
            for bot, wd in ((c.get('beadz', 1.09), 1.), (c.get('beadz', 1.09) - .07, 1.14)): L = [(-.050, .052, 1.262), (-.066, .012, 1.250), (-.068 * wd, -.034, 1.225), (-.055 * wd, -.080, 1.165), (-.030 * wd, -.110, (1.165 + bot) / 2 - .012), (0, -.115, bot)]; Q, N = o3(sc, spline(L + [(-x, y, z) for x, y, z in L[-2::-1]])(np.linspace(0, 1, 90)), .0062); beads(ch, Q, tw, [(a_, .024, .0056, .35) if i % 3 else (w_, .012, .0066, 1.) for i in range(30)])
        D(f)
    if 'agate' in pr:       # 一串六角管珠貼著脖子塞在領裡，只從領口的開口露出四顆左右
        a_, w_ = S_('agate'), S_('bead'); z0 = c.get('agatez', 1.2345); th = np.linspace(-1.25, 1.25, 60); z = z0 + .034 * (1 - np.cos(th)); cq, rq = skin.neckaxis(b); v = (z - 1.185) / .160; Q = cq(v) + np.stack([np.sin(th), -np.cos(th), 0 * th], 1) * (rq(v) + .0036)[:, None]; sp = []
        for i in range(6): sp += [(a_, .0158, .0036, .16)] + [(w_, .0036, .0019, 1.)] * (2 if i % 2 else 3)
        beads(ch, Q, {'torso': 1.}, sp[:-1], nu=6)
    if 'bracelet' in pr or 'brass' in pr:
        for S, kind in (c.get('wrist') or (('L', 'bead'),)):
            o_, f_, d_ = J['ax' + S]; W0 = J['wr' + S] - d_ * .004; W = {'hand' + S: .5, 'fore' + S: .5}
            if kind == 'bead':
                n = 22; a = np.linspace(0, 2 * np.pi, n, endpoint=False); t = [S_('wbead'), S_('rbead'), S_('lbead')]
                for i, x in enumerate(a): ball(ch, W0 + o_ * math.cos(x) * .0188 + f_ * math.sin(x) * .0232 + d_ * .002 * math.sin(x * 2), .0032, t[(0, 1, 0, 2)[i % 4]], W, 6, 4, ml=1, imp=.9)
            else:
                for i in range(3): m = W0 - d_ * (.004 + .0058 * i); R = .0190 + .0006 * i; tg = lambda U, V, m=m, R=R, i=i: m + (o_ * np.cos(2 * np.pi * U)[..., None] * (R + .0014 * np.cos(2 * np.pi * V))[..., None] + f_ * np.sin(2 * np.pi * U)[..., None] * (R * 1.22 + .0014 * np.cos(2 * np.pi * V))[..., None]) + d_ * (.0014 * np.sin(2 * np.pi * V) + .0016 * np.sin(2 * np.pi * U + i))[..., None]; ch.surf(tg, 28, 6, S_('brass'), W, tag='metal', out='tube', ml=1)
    if 'earhoops' in pr:
        for s in (1, -1):
            l, oo, uu, fr = hd.lobe[s]
            for i in range(c.get('hoops', 3)): R = .0062 - .0006 * i; ring3(ch, l - uu * (R * .75 - .0040 * i) * hd.k + fr * (.0008 - .0042 * i) * hd.k + oo * .0010 * hd.k, oo * .35 + fr, R * hd.k, .00085, S_('silver'), 'head', 16, 5, imp=1.6)
    if 'eartubes' in pr:    # 素面短竹管穿過耳垂
        L_, D_ = c.get('tube', (.045, .008))
        for s in (1, -1): l, oo, uu, fr = hd.lobe[s]; a = nz(fr * 1. + oo * .30 - uu * .08); m = l + oo * D_ * .12; cyl(ch, m - a * L_ * .48, m + a * L_ * .52, D_ / 2, S_('eartube'), 'head', 12, 1, imp=1.6)
    if 'wristcord' in pr: S = c.get('wrist', 'R'); o_, f_, d_ = J['ax' + S]; W0 = J['wr' + S] - d_ * .006; ch.surf(lambda U, V: W0 + o_ * np.cos(2 * np.pi * U)[..., None] * (.0190 + .0012 * np.cos(2 * np.pi * V))[..., None] + f_ * np.sin(2 * np.pi * U)[..., None] * (.0232 + .0012 * np.cos(2 * np.pi * V))[..., None] + d_ * (.0012 * np.sin(2 * np.pi * V) + .0014 * np.sin(2 * np.pi * U))[..., None], 28, 6, S_('cord'), {'hand' + S: .5, 'fore' + S: .5}, tag='cloth', out='tube', ml=1)
    if 'apron' in pr:
        def f(sc):
            z0, br = J['belt']; bot = c.get('apronz', .50); n, m = 60, 44; a = np.linspace(-1, 1, n + 1)[:, None]; t = np.linspace(0, 1, m + 1)[None]; th = a * (1.10 + .12 * t); z = z0 - (z0 - bot) * t + 0 * th; D_ = np.stack([np.sin(th), -np.cos(th), 0 * th], -1); q = np.stack([0 * th, 0 * th + .004, np.maximum(z, c['hemz'] + .02)], -1); far = q + D_ * .6; i, d = sc.hit(far.reshape(-1, 3), -D_.reshape(-1, 3)); r = np.where(i >= 0, .6 - d, .13).reshape(th.shape); r = gaussian_filter(np.maximum(r, gaussian_filter(r, 2.)), 1.6); lo = ss(c['hemz'] + .05, c['hemz'] - .10, z); r = r + .006 + .010 * t ** 1.5 * .5 + .0050 * np.cos(th * 7 + .4) * t + .006 * lo * np.cos(th * 5 - .6); P = np.stack([0 * th, 0 * th + .004, z], -1) + D_ * r[..., None]; T = gridT(n + 1, m + 1); Q = P.reshape(-1, 3); fn = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); T = T if (fn * D_.reshape(-1, 3)[T].mean(1)).sum() > 0 else T[:, ::-1]; uv = np.stack([(a + 1) / 2 + 0 * t, t + 0 * a], -1); X['apG'] = P; W = lambda P_: rig.hang(rig.upper(P_, J, 0 * P_[:, 0]), P_, J, hem=bot); ch.add(P, T, uv, 'apron', W, tag='cloth', grp='apron')['grid'] = ('apron', P.shape[:2]); N = vnormals(Q, T).reshape(P.shape)
            for E, I_, N_ in ((P[:, -1], P[:, -2], N[:, -1]), (P[0], P[1], N[0]), (P[-1], P[-2], N[-1])): __import__('garb').rim(ch, E, nz(I_ - E), N_, 'lining', W, d=.012, grp='apron')
            ch.tile('apron', 300, 230, lambda w, h, ctx: paint_apron(X, p['apron'], w, h, ctx))
        D(f)
    if 'pouch' in pr:
        def f(sc): S_('accent'); S_('cord'); q, n = o3(sc, [[-.160, -.045, .858]], .018); q = q[0]; a = math.atan2(n[0][0], -n[0][1]); W = {'hip': .8, 'skF': .2}; rbox(ch, q, (.030, .018, .034), 'accent', W, rotz(a), 2.8); knot(ch, q + A([0, 0, .036]), (.013, .010, .007), 'accent', W); tube(ch, [q + A([-.012, 0, .038]), q + A([0, -.004, .060]), q + A([.012, 0, .038])], .0020, 'cord', W, 6, 8)
        D(f)
    if 'towelbelt' in pr:
        def f(sc): S_('towel'); a = 1.05; P = [[math.sin(a) * .16, -math.cos(a) * .16, z] for z in (.909, .860, .800, .738)]; Q, N = o3(sc, P, .0060); Q[0] = Q[0] - N[0] * .006; flap(ch, Q, .017, .025, .0042, 'towel', {'hip': .6, 'skF': .4}, up=N[1], n=16, wave=.45); flap(ch, Q + A([.012, 0, .004]) - N * .0035, .013, .020, .0036, 'towel', {'hip': .6, 'skF': .4}, up=N[1], n=12, wave=-.3, ml=1)
        D(f)
    if 'jade' in pr:
        def f(sc): S_('jade') if 'jade' in p.get('sw', {}) else 0; q, n = o3(sc, [[.075, -.12, .855]], .007); q = q[0]; t = swatch(ch, p, 'metal'); S_('cord'); tube(ch, [q + A([0, 0, .055]), q + A([0, 0, .012])], .0022, 'cord', {'hip': 1.}, 6, 4); ring3(ch, q, (0, 1, 0), .0110, .0040, t, {'hip': 1.}, 18, 8); tube(ch, [q - A([0, 0, .013]), q - A([0, 0, .052])], .0045, 'cord', {'hip': 1.}, 6, 5)
        D(f)
    if 'netbag' in pr:      # 麻繩網袋，約 36×36 公分，兩條背帶，背在背後
        def f(sc):
            t = S_('net'); W = {'torso': .55, 'hip': .45}; w_, h_, d_ = c.get('net', (.150, .165, .050)); z0 = c.get('netz', .885); q, n = o3(sc, [[0, .12, z0 + .03]], 0.); m = q[0] + A([0, d_ * .80 + .004, -.03])
            def bag(U, V): a = 2 * np.pi * U; r = pchip([0, .06, .22, .50, .78, .93, 1], [.05, .52, .90, 1., .90, .70, .60])(V); x = np.cos(a) * w_ * r; y = np.sin(a) * d_ * pchip([0, .06, .25, .55, .85, 1], [.05, .62, 1.12, 1.0, .72, .55])(V); z = -h_ + 2 * h_ * V + .010 * np.cos(2 * a) * V - .014 * np.exp(-(np.cos(a) / .5) ** 2) * V ** 3; return m + np.stack([x, y * (1 + .05 * np.cos(a * 5 + V * 6)), z], -1)
            ch.surf(bag, 44, 26, t, W, tag='leather', imp=.9); tube(ch, bag(np.linspace(0, 1, 25), 0 * np.linspace(0, 1, 25) + .985), .0042, S_('band'), W, 6, 30, 1)
            cl, bk, pg = S_('foldcloth'), S_('book'), S_('paper'); rbox(ch, m + A([-.030, .002, h_ + .004]), (.050, .015, .036), cl, W, roty(.12), 3.2, tag='cloth'); rbox(ch, m + A([.040, -.004, h_ + .020]), (.032, .0085, .052), bk, W, roty(-.14), 9., tag='cloth'); rbox(ch, m + A([.0415, -.004, h_ + .0205]), (.0325, .0066, .0505), pg, W, roty(-.14), 9., ml=1, tag='cloth')
            for g in (1, -1): strap(ch, sc, [tuple(m + A([g * w_ * .62, -d_ * .4, h_ * .96])), (g * .078, .118, 1.135), (g * .080, .060, 1.215), (g * .084, .000, 1.232), (g * .090, -.055, 1.195), (g * .104, -.100, 1.100), (g * .128, -.082, 1.010), (g * .150, -.010, .950), (g * .140, .070, .890), tuple(m + A([g * w_ * .86, -d_ * .35, -h_ * .45]))], S_('band'), (.0115, .0024), n=64)
        D(f)
    if 'netpouch' in pr:    # 腰上的小網袋
        def f(sc):
            t = S_('net'); W = {'hip': .9, 'skF': .1}; w_, h_, d_ = .040, .048, .022; a0 = c.get('netang', -1.0); q, n = o3(sc, [[math.sin(a0) * .17, -math.cos(a0) * .15, .920]], 0.); o_ = nz(n[0] * A([1, 1, 0])); s_ = np.cross([0, 0, 1.], o_); m = q[0] + o_ * (d_ + .004) - A([0, 0, .06])
            def bag(U, V): a = 2 * np.pi * U; r = pchip([0, .12, .35, .65, .88, 1], [.05, .62, .98, 1., .84, .74])(V); x = np.cos(a) * w_ * r * (1 - .12 * V); y = np.sin(a) * d_ * r * (1 + .35 * np.exp(-((V - .35) / .25) ** 2)); z = -h_ + (2 * h_) * V + .008 * np.cos(2 * a) * V; return m + s_ * x[..., None] + o_ * y[..., None] + A([0, 0, 1.]) * z[..., None]
            ch.surf(bag, 28, 18, t, W, tag='leather', imp=.9, ml=1); tube(ch, [m + A([0, 0, h_ * .9]), m + A([0, 0, h_ + .022]) - o_ * .010, m + A([0, 0, h_ + .040]) - o_ * .016], .0030, S_('band'), W, 6, 6)
        D(f)
    if 'pipe' in pr:        # 竹煙管斜插在腰帶
        def f(sc): W = {'hip': .6, 'torso': .4}; q, n = o3(sc, [[.082, -.12, .935]], .012); q = q[0]; d = nz(A([.42, .10, .90])); cyl(ch, q - d * .115, q + d * .150, .0052, S_('bamboo'), W, 9, 1); cyl(ch, q - d * .140 + A([0, -.004, 0]), q - d * .112, .0092, S_('brass'), W, 10, 1, r1=.0062); cyl(ch, q + d * .148, q + d * .172, .0046, S_('brass'), W, 8, 1); rbox(ch, q + A([-.052, -.004, -.044]), (.020, .010, .028), S_('accent'), W, p=2.8); tube(ch, [q + A([-.052, -.004, -.016]), q + A([-.030, -.006, .002]), q], .0016, 'cord', W, 5, 6)
        D(f)
    if 'bundle' in pr:      # 摺成扁塊的布包，下緣塞在腰帶後面，露出一角黃紙
        def f(sc):
            W = {'torso': .8, 'hip': .2}; q, n = o3(sc, [[-.040, -.13, 1.000]], .0085); n_ = nz(n[0]); u = nz(np.cross([0, 0, 1.], n_)); v = np.cross(n_, u); R = np.stack([-u, -n_, v], 1) @ roty(-.13); R = R if np.linalg.det(R) > 0 else R @ np.diag([-1., 1, 1]); q = q[0] - A([0, 0, .012]); t = S_('wrapcloth'); rbox(ch, q, (.062, .0125, .050), t, W, R, 6., bulge=.05, tag='cloth')
            P = lambda x, y, z: q + R @ A([x, y, z]); flap(ch, [P(-.056, -.0135, .040), P(-.026, -.0165, .016), P(.004, -.0165, -.006)], .020, .010, .0030, t, W, up=n_, ml=1); flap(ch, [P(.056, -.0135, .040), P(.028, -.0170, .014), P(.002, -.0180, -.004)], .020, .009, .0030, t, W, up=n_, ml=1); knot(ch, P(.003, -.0185, -.005), (.0095, .0060, .0080), t, W); rbox(ch, P(.022, .001, .046), (.026, .0024, .024), S_('deed'), W, R @ roty(.20), 12., ml=1, tag='cloth')
        D(f)
    if 'dazi' in pr:        # 布搭子：前後各一個口袋，搭在右肩
        def f(sc):
            t = S_('dazi'); pts = [(-.088, .135, .985), (-.092, .128, 1.08), (-.094, .085, 1.175), (-.092, .010, 1.232), (-.090, -.062, 1.185), (-.086, -.118, 1.09), (-.080, -.128, .985)]; q = strap(ch, sc, pts, t, (.050, .0060), n=60, o=.004, W=tw)
            for y, z in ((-.13, 1.005), (.14, 1.005)): m, n = o3(sc, [[-.082, y, z]], .022); rbox(ch, m[0], (.052, .024, .062), t, {'torso': 1.}, rotz(math.atan2(n[0][0], -n[0][1]) if y < 0 else math.atan2(n[0][0], -n[0][1])), 3.4, bulge=.08, tag='cloth')
        D(f)
    if 'umbrella' in pr:    # 收攏的油紙傘夾在左腋下，柄朝前略低
        def f(sc):
            W = {'torso': 1.}; a, b_ = A(c.get('umbA', [.158, -.250, .985])), A(c.get('umbB', [.226, .235, 1.075])); d = nz(b_ - a); L_ = np.linalg.norm(b_ - a); x = nz(np.cross(d, [0, 0, 1.])); y = np.cross(x, d); S_('oilpaper')
            def can(U, V): t = 2 * np.pi * U; r = pchip([0, .02, .10, .55, .90, 1.], [.006, .0125, .0150, .0225, .0255, .0215])(V) * (1 + .085 * np.abs(np.cos(t * 6)) - .05); return a + d * (L_ * (.16 + .84 * V))[..., None] + (x * np.cos(t)[..., None] + y * np.sin(t)[..., None]) * r[..., None]
            ch.surf(can, 48, 14, 'oilpaper', W, tag='wood', out='u', imp=.9); cyl(ch, a - d * .075, a + d * L_ * .20, .0066, S_('bamboo'), W, 9, 1); ball(ch, a - d * .078, (.0085, .0085, .0085), 'bamboo', W, 10, 6); cyl(ch, b_ - d * .012, b_ + d * .016, .0225, S_('accent'), W, 14, 1, r1=.0105); cyl(ch, b_ + d * .012, b_ + d * .034, .0068, S_('wood'), W, 8, 1)
            for t, r in ((.30, .0172), (.62, .0236)): cyl(ch, a + d * (L_ * t - .0035), a + d * (L_ * t + .0035), r, S_('cord'), W, 14, 1)
        D(f)
    if 'seedbag' in pr:
        def f(sc): W = {'hip': .85, 'skF': .15}; q, n = o3(sc, [[.150, -.055, .855]], .016); q = q[0]; ball(ch, q, (.026, .020, .030), S_('accent'), W, 14, 10, ml=2, tag='cloth'); knot(ch, q + A([0, 0, .030]), (.011, .009, .008), 'accent', W); tube(ch, [q + A([0, 0, .034]), q + A([-.006, .004, .062])], .0020, 'cord', W, 5, 3); [ball(ch, q + A(o_), .0052, S_('seed'), W, 8, 6, ml=1) for o_ in ((.010, -.014, .025), (-.004, -.018, .027), (.017, -.005, .026))]      # 袋口露出幾顆青綠色的刺藤種子
        D(f)
def paint_apron(X, o, w, h, ctx):
    P = X['apG']; U, V = grid(w, h); F = fields(P, vnormals(P.reshape(-1, 3), gridT(*P.shape[:2], flip=True)).reshape(P.shape), ctx.ao('apron', P.shape[:2])); f = samp(F, U * (P.shape[0] - 1), V * (P.shape[1] - 1)); im = cloth(o['col'], w, h, 41); im = folds(im, f, 41, 1.); wb = o['w']; ext = (0, 0, 1., 1.)
    def dr(x):
        for P_ in ([(.0, 1 - wb * .62), (.5, 1 - wb * .62), (1, 1 - wb * .62)], [(wb * .45, 0), (wb * .45, .5), (wb * .45, 1)], [(1 - wb * .45, 0), (1 - wb * .45, .5), (1 - wb * .45, 1)]): band(x, P_, wb, o['band'], False)
        [motif(x, *q) for q in o.get('mot', ())]
    im = over(im, layer(w, h, ext, dr)); return worn(im, np.clip(f['rid'] - .3, 0, 1) * .5, .3)
