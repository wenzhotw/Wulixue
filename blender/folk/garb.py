# 把模擬好的衣片變成部件，並在版型上畫貼圖
import numpy as np, math
from scipy.ndimage import maximum_filter
from form import *
from mesh import gridT, vnormals, one
from paint import *
import rig
LIN = 'lining'
def rim(ch, E, inn, N, tile, W, t=.0030, d=.014, closed=False, imp=1., tag='cloth', box=(0, 0, 1, 1), grp=None):
    """布邊：往內翻的厚度。E 邊緣點、inn 往布內的方向、N 布面法線"""
    if closed: E, inn, N = [np.concatenate([q, q[:1]]) for q in (E, inn, N)]
    R = np.stack([E, E - inn * .0012 - N * t * .5, E + inn * .002 - N * t, E + inn * d - N * (t + .001)], 1); n = len(E); T = gridT(n, 4); P = R.reshape(-1, 3); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); m = P[T].mean(1); c = np.repeat(E + inn * d * .5, 4, 0)[T].mean(1)
    s = (f * (m - c)).sum(); k = (f * np.repeat(-N, 4, 0)[T].mean(1)).sum(); T = T if k > 0 else T[:, ::-1]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; U = np.repeat((L / max(L[-1], 1e-6) * box[2] + (1 - L / max(L[-1], 1e-6)) * box[0])[:, None], 4, 1); V = np.tile(np.linspace(box[1], box[3], 4), (n, 1)); w = W if not callable(W) else W; return ch.add(P, T, np.stack([U, V], -1), tile, w, imp=imp, tag=tag, grp=grp)
def add_coat(ch, co, J, st, wide=0., robe=False):
    """衣身前後片＋袖。st 是花色"""
    g = co.tag; L = co.L; Wm = float(np.abs(co.pat(False)[..., 0]).max()) * 1.002; co.Wm = Wm; hem = co.zs - L; Wr = min(getattr(co, 'Wr', co.W), J['shL'][0] + .097); ppm = st.get('ppm', 620.)
    for k in 'FB':
        pt = co.pat(k == 'B'); P = co.G[k]; X, Y = pt[..., 0], pt[..., 1]; T = gridT(*P.shape[:2], flip=k == 'F'); w = lambda P_, X=X, Y=Y: rig.coat(P_, X, Y, Wr, J, hem, robe, A0=co.A0)
        q = 1. if k == 'F' else st.get('backk', .86); tl = ch.tile(g + k, 2 * Wm * ppm * q, L * ppm * q, lambda w_, h_, ctx, k=k: paint_body(co, k, st, w_, h_, ctx)); ch.add(P, T, np.stack([(X + Wm) / 2 / Wm, Y / L], -1), tl, w, tag='cloth', imp=st.get('imp', 1.), grp=g)['grid'] = (g + k, P.shape[:2])
        # 布邊：下襬、開衩
        n = vnormals(P.reshape(-1, 3), T).reshape(P.shape); i0 = nz(P[:, -2] - P[:, -1]); wh = lambda P_, X=X: rig.coat(P_, np.repeat(X[:, -1], 4), L, Wr, J, hem, robe, A0=co.A0); rim(ch, P[:, -1], i0, n[:, -1], LIN, wh, grp=g)
        if co.slit:
            ys = pt[0, :, 1]; m = np.where(ys >= co.slit)[0]
            if len(m) > 3:
                for e, e2 in ((0, 1), (-1, -2)): rim(ch, P[e, m], nz(P[e2, m] - P[e, m]), n[e, m], LIN, lambda P_, e=e: rig.coat(P_, np.full(len(P_), X[e, -1]), L, Wr, J, hem, robe, A0=co.A0), d=.018, grp=g)
        if not co.sl:
            for e, e2 in ((0, 1), (-1, -2)): m = np.arange(co.nA + 1); rim(ch, P[e, m], nz(P[e2, m] - P[e, m]), n[e, m], LIN, lambda P_, e=e, m=m: rig.coat(P_, np.repeat(X[e, m], 4), np.repeat(Y[e, m], 4), Wr, J, hem, robe, A0=co.A0), d=.014, grp=g)
    if co.sl:
        pt = co.pats(); X, Y = pt[..., 0], pt[..., 1]; Am = float(Y.max()) * 1.002; co.Am = Am; SF, SB = co.G['SF'], co.G['SB']; q = st.get('slk', .9); tl = ch.tile(g + 'S', (co.X - co.W) * ppm * q, 2 * Am * ppm * q, lambda w_, h_, ctx: paint_sleeve(co, st, w_, h_, ctx))
        for sg in (1, -1):
            for P0, back in ((SF, 0), (SB, 1)):
                P = P0 * A([sg, 1, 1]); T = gridT(*P.shape[:2], flip=(back == 0) ^ (sg < 0)); w = lambda P_, X=X, Y=Y: rig.coat(P_, X, Y, Wr, J, hem, robe, wide, co.X, A0=co.A0); ch.add(P, T, np.stack([(X - co.W) / (co.X - co.W), .5 + (Y if back else -Y) / 2 / Am], -1), tl, w, tag='cloth', imp=st.get('imp', 1.), grp=g).update(grid=(g + 'S' + 'FB'[back], P.shape[:2]), limb=True)
            R = np.concatenate([SF, SB[:, -2:0:-1]], 1) * A([sg, 1, 1]); n = nz(np.cross(np.roll(R, -1, 1) - np.roll(R, 1, 1), np.gradient(R, axis=0))); c = R.mean(1, keepdims=True); n = n * np.sign((n * (R - c)).sum()); rim(ch, R[-1], nz(R[-2] - R[-1]), n[-1], LIN, lambda P_: rig.coat(P_, np.full(len(P_), co.X), 0, co.W, J, hem, robe, wide, co.X), closed=True, d=st.get('cufin', .016), grp=g)['limb'] = True
        if st.get('cuffturn'):      # 反折的袖口：翻出來的裡布
            k = max(2, int(round(st['cuffturn'] / (co.X - co.W) * (SF.shape[0] - 1)))); tl2 = ch.tile(g + 'K', 150, 40, lambda w_, h_, ctx: paint_cuff(st, w_, h_)); R0 = np.concatenate([SF[-k - 1:], SB[-k - 1:, -1::-1][:, 1:]], 1)
            for sg in (1, -1):
                R = R0 * A([sg, 1, 1]); c = R[:, :-1].mean(1, keepdims=True); n = nz(R - c); q = np.linspace(0, 1, k + 1)[:, None, None]; Q = R + n * (.0030 + .0050 * np.sin(np.pi * np.clip(q * 1.05, 0, 1)) ** .5) ; ex = np.concatenate([(R[:1] + n[:1] * .0005), Q, R[-1:] + n[-1:] * .001 + nz(R[-1:] - R[-2:-1]) * .0025, R[-1:] - n[-1:] * .003], 0); T = gridT(*ex.shape[:2]); E_ = ex.reshape(-1, 3); f = np.cross(E_[T[:, 1]] - E_[T[:, 0]], E_[T[:, 2]] - E_[T[:, 0]]); cc = np.repeat(ex[:, :-1].mean(1, keepdims=True), ex.shape[1], 1).reshape(-1, 3)[T].mean(1); T = T if (f * (E_[T].mean(1) - cc)).sum() > 0 else T[:, ::-1]; U = np.repeat(np.linspace(0, 1, ex.shape[1])[None], ex.shape[0], 0); V = np.repeat(np.linspace(0, 1, ex.shape[0])[:, None], ex.shape[1], 1); ch.add(ex, T, np.stack([U, V], -1), tl2, lambda P_: rig.coat(P_, np.full(len(P_), co.X - .01), 0, co.W, J, hem, robe, wide, co.X), tag='cloth', grp=g + 'K')['limb'] = True
    ch.tile(LIN, 40, 40, lambda w_, h_, ctx: cloth(st.get('inner', shift(st['col'], 0, .85, .80)), w_, h_, 5)) if LIN not in ch.tiles else 0
def paint_cuff(st, w, h):
    U, V = grid(w, h); im = cloth(st.get('inner', shift(st['col'], 0, .5, 1.5)), w, h, 6); n = pnoise(h, w, 9, 3, 6); im = im * (1 - .16 * ss(.3, 1.4, n) - .22 * np.exp(-(V / .12) ** 2))[..., None]; b = st.get('cuffline'); return im if b is None else mix(im, im * 0 + h2(b), (np.abs(V - .30) < .035) * .85)
def openpath(co, kind):
    """開襟線的版型路徑（穿的人的右邊是 -x）"""
    W, A0, L, rn, Df = co.W, co.A0, co.L, co.rn, co.Df
    if kind == 'dajin': a = [(0, Df), (-.030, Df + .006), (-W * .42, Df + .030), (-W * .66, A0 * .52), (-W * .84, A0 * .74), (-W * .93, A0 * .98)]; y = np.linspace(A0 * 1.12, L, 8); return a + [(-float(co.halfw(q)) + .010, q) for q in y]
    if kind in ('duijin', 'open'): return [(0, Df + co.vn), (0, (Df + L) / 2), (0, L)]
    return None
def shade_common(im, f, st, seed, ppm):
    z = f['z']; im = mix(im, np.clip(im * 1.05 + .045, 0, 1), ss(1.13, 1.235, z) * st.get('fade', .35)); im = folds(im, f, seed, st.get('fold', 1.), ppm=ppm)
    im = im * (1 - .10 * ss(.25, -.5, f['up']))[..., None]
    return im
def finish_cloth(im, f, st, seed, ppm, edge):
    """磨舊與泥漬；edge：離布邊的距離（公尺）"""
    h, w = im.shape[:2]; n = pnoise(h, w, 2.2, 2.2, seed + 21)
    if st.get('wear'): im = worn(im, np.clip(ss(.012, .0, edge) * (.55 + .4 * n) + ss(.45, 1.1, f['rid']) * .35, 0, 1), st['wear'])
    if st.get('mud'): im = soil(im, f['z'], st.get('mudtop', .75), st['mud'], seed=seed, ppm=ppm)
    return im
def draw_patches(im, st, side, ext, seed):
    for sd, x, y, rx, ry, col, rot in st.get('patch', ()):
        if sd != side: continue
        h, w = im.shape[:2]; pc = cloth(h2(col) if isinstance(col, str) else col, w, h, seed + 40 + int(abs(x) * 1000), 'hemp'); box = lambda c, k=1.: (c.save(), c.translate(x, y), c.rotate(rot), c.rectangle(-rx * k, -ry * k, 2 * rx * k, 2 * ry * k), c.restore())
        sh = layer(w, h, ext, lambda c: (rgb(c, A([.05, .03, .08]), .55), box(c, 1.07), c.fill()), blur=2); im = over(im, sh, .8); m = layer(w, h, ext, lambda c: (rgb(c, A([1, 1, 1.])), box(c), c.fill()))[..., 3]; im = mix(im, pc * (.80 + .2 * im.mean(-1, keepdims=True) / (im.mean() + 1e-6)), m)
        P = [(-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry), (-rx, -ry)]; R = A([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]]); Q = [tuple(R @ (A(p) * .84) + A([x, y])) for p in P]; im = over(im, layer(w, h, ext, lambda c: stitch(c, Q, shift(h2(col) if isinstance(col, str) else col, 0, .5, 1.7), .95, .0019, (.007, .0055), False)))
    return im
def paint_body(co, k, st, w, h, ctx):
    U, V = grid(w, h); X = (U - .5) * 2 * co.Wm; Y = V * co.L; back = k == 'B'; i, j = co.inv(X, Y, back); P = co.G[k]; F = fields(P, vnormals(P.reshape(-1, 3), gridT(*P.shape[:2], flip=k == 'F')).reshape(P.shape), ctx.ao(co.tag + k, P.shape[:2])); f = samp(F, i, j); seed = st.get('seed', 1) + (50 if back else 0); ppm = w / 2 / co.Wm; ext = (-co.Wm, 0, co.Wm, co.L); L = co.L
    im = cloth(st['col'], w, h, st.get('seed', 1), st.get('kind', 'cotton'), ppm=ppm, XY=(X + (np.abs(X) - X) * ss(.30 * co.W, .80 * co.W, np.abs(X)), Y + 3 * back * ss(0, .1, Y)))
    if st.get('stripe'):
        for col, per, wd, al, ax in st['stripe']: q = X if ax == 'x' else Y; im = mix(im, im * 0 + h2(col), (np.abs((q / per) % 1 - .5) < wd / per / 2) * al)
    if st.get('fill'):
        kk, sx, r, cc, al = st['fill']; im = over(im, layer(w, h, ext, lambda c: [motif(c, kk, (a + .5 * (b % 2)) * sx, b * sx * .86, r, h2(cc), al, h2(st['fillc']) if st.get('fillc') else None) for b in range(int(L / sx / .86) + 1) for a in range(-int(co.Wm / sx) - 1, int(co.Wm / sx) + 2)]))
    yt = co.ytop(np.clip(X, -co.rn, co.rn), back) * (np.abs(X) < co.rn * 1.6); nk = ss(0, .060, np.hypot(np.maximum(np.abs(X) - co.rn, 0), np.maximum(Y - yt, 0))); f['rid'] = f['rid'] * nk; f['cav'] = f['cav'] * nk; f['ao'] = f['ao'] * nk ** 1.5;      # 領口邊的陰影留給頂點色，畫進貼圖會變成一塊灰斑
    pit = np.exp(-(np.maximum(np.abs(np.abs(X) - co.W) - .015, 0) / .075) ** 2) * ss(-.10, -.02, Y - co.A0) * ss(.30, .06, Y - co.A0); f['ao'] = f['ao'] * (1 - .84 * pit); f['cav'] = f['cav'] * (1 - .70 * pit); im = shade_common(im, f, st, seed, ppm); wb = st.get('w', .016); b = st.get('band'); hw = wb * st.get('hemk', 1.); hx = [(x, L - hw * .60) for x in np.linspace(-co.Wm - .02, co.Wm + .02, 9)]; op = None if back else openpath(co, st.get('open')); dark = A([.07, .05, .12]); side = [[(s * (float(co.halfw(y)) - hw * .5), y) for y in np.linspace(co.slit, L, 6)] for s in (1, -1)] if co.slit and st.get('slitband', True) else []
    im = draw_patches(im, st, k, ext, seed)
    def shadow(c):
        rgb(c, dark, .75)
        if op: path(c, [(x + .003, y + wb * .9) for x, y in op]); c.set_line_width(wb * .9); c.stroke()
        if hw: path(c, [(x, y - hw * .85) for x, y in hx]); c.set_line_width(hw * .5); c.stroke()
    im = over(im, layer(w, h, ext, shadow, blur=max(1.5, ppm * .004)), .55)
    if st.get('emb'):
        for sd, x, y, r, kk, cc in st['emb']:
            if sd == k: im = over(im, layer(w, h, ext, lambda c: roundel(c, x, y, r, kk, h2(cc))))
    def trims(c):
        if hw and b:
            band(c, hx, hw, b, False)
            for q in side: band(c, q, hw, b, False)
            if st.get('hem2'): b2, k2, g2 = st['hem2']; band(c, [(x, y - hw * .65 - g2 - hw * k2 * .5) for x, y in hx], hw * k2, b2, False)
        if op and b:
            if st.get('open2'): b2, k2, g2 = st['open2']; band(c, [(x + wb * .15, y + wb * .65 + g2 + wb * k2 * .5) for x, y in op[:6]], wb * k2, b2)
            band(c, op, wb * (1.7 if st['open'] == 'duijin' else 1.), b)
            if st['open'] == 'duijin': path(c, op); rgb(c, b['line'] * .55); c.set_line_width(.0020); c.stroke()
        elif op: path(c, op); rgb(c, st['col'] * .45); c.set_line_width(.0024); c.stroke(); stitch(c, [(x + .006, y + .010) for x, y in op], shift(st['col'], 0, .7, 1.5), .5)
        sc = shift(st['col'], 0, .7, 1.45 if st['col'].mean() < .5 else .62); stitch(c, [(x, y - hw * .95 - .004 - (hw * st['hem2'][1] + st['hem2'][2] if st.get('hem2') else 0)) for x, y in hx], sc, .55, smooth=False)
        if back: path(c, [(0, .01), (0, L)], smooth=False); rgb(c, st['col'] * .5, .35); c.set_line_width(.0016); c.stroke()   # 平裁的背中縫
    im = over(im, layer(w, h, ext, trims)); edge = np.minimum(L - Y, 9); return finish_cloth(im, f, st, seed, ppm, edge)
def roundel(c, x, y, r, k, col):
    rgb(c, col, .95); c.set_line_width(r * .10); c.new_path(); c.arc(x, y, r, 0, 7); c.stroke(); [motif(c, 'dot', x + math.cos(q) * r * .60, y + math.sin(q) * r * .60, r * .20, col) for q in np.arange(8) * math.pi / 4]; motif(c, 'dia', x, y, r * .40, col)
def paint_sleeve(co, st, w, h, ctx):
    U, V = grid(w, h); X = co.W + U * (co.X - co.W); s = (V - .5) * 2 * co.Am; Y = np.abs(s); i, j = co.invs(X, Y); fs = []
    for k in 'FB': P = co.G['S' + k]; fs.append(samp(fields(P, vnormals(P.reshape(-1, 3), gridT(*P.shape[:2], flip=k == 'F')).reshape(P.shape), ctx.ao(co.tag + 'S' + k, P.shape[:2])), i, j))
    f = {q: np.where(s < 0, fs[0][q], fs[1][q]) for q in fs[0]}; pit = np.exp(-(np.maximum(X - co.W - .02, 0) / .085) ** 2) * ss(.35 * co.Am, .75 * co.Am, Y); f['ao'] = f['ao'] * (1 - .84 * pit); f['cav'] = f['cav'] * (1 - .70 * pit); seed = st.get('seed', 1) + 90; ppm = w / (co.X - co.W); ext = (co.W, -co.Am, co.X, co.Am); im = cloth(st['col'], w, h, st.get('seed', 1), st.get('kind', 'cotton'), ppm=ppm, XY=(X, Y + 3 * (s > 0) * ss(0, .1, Y)))
    if st.get('stripe'):
        for col, per, wd, al, ax in st['stripe']: q = s if ax == 'y' else X; im = mix(im, im * 0 + h2(col), (np.abs((q / per) % 1 - .5) < wd / per / 2) * al)
    im = shade_common(im, f, {**st, 'fade': st.get('fade', .35) * .7}, seed, ppm); im = draw_patches(im, st, 'S', ext, seed); cw = st.get('w', .016) * st.get('cuffk', 1.); b = st.get('band')
    if cw and b:
        x = co.X - cw * .60; im = over(im, layer(w, h, ext, lambda c: (rgb(c, A([.07, .05, .12]), .7), path(c, [(x - cw * .8, -1), (x - cw * .8, 1)], smooth=False), c.set_line_width(cw * .5), c.stroke()), blur=max(1.5, ppm * .004)), .5)
        def dr(c):
            band(c, [(x, -co.Am), (x, 0), (x, co.Am)], cw, b, False)
            if st.get('hem2'): b2, k2, g2 = st['hem2']; x2 = x - cw * .65 - g2 - cw * k2 * .5; band(c, [(x2, -co.Am), (x2, 0), (x2, co.Am)], cw * k2, b2, False)
            stitch(c, [(x - cw * 1.1, -co.Am), (x - cw * 1.1, co.Am)], shift(st['col'], 0, .7, 1.45 if st['col'].mean() < .5 else .62), .5, smooth=False)
        im = over(im, layer(w, h, ext, dr))
    else: im = over(im, layer(w, h, ext, lambda c: stitch(c, [(co.X - .012, -co.Am), (co.X - .012, co.Am)], shift(st['col'], 0, .7, 1.45 if st['col'].mean() < .5 else .62), .6, smooth=False)))
    if st.get('elbow'): el = np.exp(-((X - st['elbow']) / .045) ** 2 - ((s - .02) / .05) ** 2); im = worn(im, el * (.8 + .3 * pnoise(h, w, 2, 2, seed)), .55)
    return finish_cloth(im, f, {**st, 'mud': st.get('mud', 0) * .35}, seed, ppm, co.X - X)
def add_pants(ch, pa, J, st):
    pt = pa.pat(); X, Y = pt[..., 0], pt[..., 1]; Cm = float(np.abs(X).max()) * 2.004; pa.Cm = Cm; ppm = st.get('ppm', 470.); tl = ch.tile(pa.tag, Cm * ppm, pa.L * ppm, lambda w, h, ctx: paint_pants(pa, st, w, h, ctx)); W = lambda P: rig.leg(P, J, foot=False)
    for sg in (1, -1):
        P = pa.G * A([sg, 1, 1]); T = gridT(*P.shape[:2], flip=sg > 0); ch.add(P, T, np.stack([X / Cm + .5, Y / pa.L], -1), tl, W, tag='cloth', imp=st.get('imp', 1.), grp=pa.tag)['grid'] = (pa.tag, P.shape[:2]); R = P[:-1]; c = R.mean(0, keepdims=True); n = R - c; n[..., 2] = 0; n = nz(n)
        if not st.get('noedge') and not pa.tie: rim(ch, R[:, -1], nz(R[:, -3] - R[:, -1]), n[:, -1], pa.tag + 'i', W, closed=True, d=.0065, t=.0022, grp=pa.tag)
    ch.tile(pa.tag + 'i', 24, 24, lambda w, h, ctx: cloth(shift(st['col'], 0, .9, .86), w, h, 5))
def paint_pants(pa, st, w, h, ctx):
    U, V = grid(w, h); X = (U - .5) * pa.Cm; Y = V * pa.L; i, j = pa.inv(X, Y); P = pa.G; F = fields(P, vnormals(P.reshape(-1, 3), gridT(*P.shape[:2], flip=True)).reshape(P.shape), ctx.ao(pa.tag, P.shape[:2])); f = samp(F, np.clip(i, 0, pa.nu), np.clip(j, 0, pa.nv)); seed = st.get('seed', 1) + 130; ppm = w / pa.Cm; ext = (-pa.Cm / 2, 0, pa.Cm / 2, pa.L); im = cloth(st['col'], w, h, seed, st.get('kind', 'cotton'), ppm=ppm)
    if st.get('stripe'):
        for col, per, wd, al, ax in st['stripe']: q = X if ax == 'x' else Y; im = mix(im, im * 0 + h2(col), (np.abs((q / per) % 1 - .5) < wd / per / 2) * al)
    im = shade_common(im, f, {**st, 'fade': 0}, seed, ppm); im = draw_patches(im, st, 'P', ext, seed); wb = st.get('w', 0); b = st.get('band'); y = pa.L - (wb or .02) * .6
    if wb and b: im = over(im, layer(w, h, ext, lambda c: band(c, [(-pa.Cm, y), (0, y), (pa.Cm, y)], wb, b, False)))
    im = over(im, layer(w, h, ext, lambda c: stitch(c, [(-pa.Cm, y - max(wb, .012)), (pa.Cm, y - max(wb, .012))], shift(st['col'], 0, .7, 1.45 if st['col'].mean() < .5 else .62), .55, smooth=False)))
    if st.get('knee', 1): kn = np.exp(-((f['z'] - .44) / .045) ** 2 - (np.abs(((X / pa.Cm) + .25 + .5) % 1 - .5) / .12) ** 2); im = worn(im, kn * (.7 + .3 * pnoise(h, w, 2, 2, seed)), .35 * st.get('knee', 1))
    return finish_cloth(im, f, st, seed, ppm, pa.L - Y)
def _mesh(co, sl=True):
    ps = []
    for k in 'FB': P = co.G[k]; T = gridT(*P.shape[:2], flip=k == 'F'); ps.append(dict(P=P.reshape(-1, 3), T=T, N=vnormals(P.reshape(-1, 3), T), key=(k, 1)))
    if co.sl and sl:
        for k in ('SF', 'SB'):
            for sg in (1, -1): P = co.G[k] * A([sg, 1, 1]); T = gridT(*P.shape[:2], flip=(k == 'SF') ^ (sg < 0)); ps.append(dict(P=P.reshape(-1, 3), T=T, N=vnormals(P.reshape(-1, 3), T), key=(k, sg)))
    return ps
def tuck(inner, outer, gap=.0045, reach=.022, it=2):
    """外層蓋住的地方，內層如果跑到外面就收回外層底下，衣襬和袖籠邊才不會被咬出缺口。
    只看同方向的布面：腋下的皺褶會穿過好幾層，不能算進來"""
    from mesh import Scene
    sc = Scene(_mesh(outer)); V, Fc = sc.V, sc.F; FN = nz(np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]])); e = .0005
    for _ in range(it):
        for p in _mesh(inner):
            k, sg = p['key']
            if sg < 0: continue
            P, N = p['P'], p['N']; near = lambda i, t, r: (i >= 0) & (t < r) & ((FN[np.maximum(i, 0)] * N).sum(1) > .45); i2, t2 = sc.hit(P + N * e, N); cov = near(i2, t2, .035); i1, t1 = sc.hit(P + N * e, -N); out = near(i1, t1, reach) & ~cov
            d = np.where(out, t1 + gap, 0.); d = np.maximum(d, np.where(cov & (t2 < gap), gap - t2, 0.)).reshape(inner.G[k].shape[:2]); d = gaussian_filter(maximum_filter(d, 3), 1.2, mode='nearest'); inner.G[k] = inner.G[k] - N.reshape(inner.G[k].shape) * np.minimum(d, reach)[..., None]
    # 袖籠以下的衣身一定包在外層裡面：以身體中軸為準，沿半徑收進去
    sb = Scene(_mesh(outer, False)); zl = float(max(outer.G['F'][e_, outer.nA, 2] for e_ in (0, -1)))
    for k in 'FB':
        P = inner.G[k]; O = P * A([0, 0, 1.]) + A([0, .004, 0]); D = P - O; r = np.linalg.norm(D, axis=-1); D = D / (r[..., None] + 1e-9); i, t = sb.hit(O.reshape(-1, 3), D.reshape(-1, 3)); ro = np.where(i >= 0, t, 9.).reshape(r.shape); m = ss(zl + .012, zl - .012, P[..., 2]); d = np.clip(r - ro + gap, 0, .09) * m * (ro < 1); d = gaussian_filter(maximum_filter(d, 3), 1.3, mode='nearest'); inner.G[k] = P - D * d[..., None]
    seams(inner)
def seams(co):
    """動過衣片之後，接縫兩側重新對齊"""
    F, B_ = co.G['F'], co.G['B']; n = co.nA + 1; ys = np.r_[np.zeros(n), co.lower()[0, 1:, 1]]; ok = (np.arange(F.shape[1]) >= co.nA) & (ys <= (co.slit or 9))
    for e in (0, -1): m = (F[e] + B_[e]) / 2; F[e][ok] = m[ok]; B_[e][ok] = m[ok]
    t = np.abs(co.xb) >= co.rn - 1e-9; m = (F[:, 0] + B_[:, 0]) / 2; F[t, 0] = m[t]; B_[t, 0] = m[t]
    if co.sl:
        SF, SB = co.G['SF'], co.G['SB']
        for q in (0, -1): m = (SF[:, q] + SB[:, q]) / 2; SF[:, q] = m; SB[:, q] = m
        for S_, M in ((SF, F), (SB, B_)): m = (S_[0] + (M[-1, :n] + M[0, :n] * A([-1, 1, 1])) / 2) / 2; S_[0] = m; M[-1, :n] = m; M[0, :n] = m * A([-1, 1, 1])
        for q in (0, n - 1): m = (F[-1, q] + B_[-1, q]) / 2; F[-1, q] = B_[-1, q] = SF[0, q] = SB[0, q] = m; F[0, q] = B_[0, q] = m * A([-1, 1, 1])
def close_slit(co, shut=.95, hem=.72, reach=.13):
    """站著的時候開衩是合攏的：前後片的邊往中間靠，前片略蓋住後片，越往下襬越鬆"""
    if not co.slit: return
    F, B_ = co.G['F'], co.G['B']; y = np.r_[np.zeros(co.nA + 1), co.lower()[0, 1:, 1]]; w = ss(co.slit - .012, co.slit + .035, y) * (shut + (hem - shut) * ss(co.slit + .02, co.L, y))
    for e, s in ((0, -1), (-1, 1)):
        m = (F[e] + B_[e]) / 2 + A([s * .004, 0, 0]); f = np.clip(1 - np.abs(co.xb - co.xb[e]) / reach, 0, 1) ** 1.6
        for G, o in ((F, .0022), (B_, -.0010)): G += (f[:, None] * w[None])[..., None] * (m + A([s * o, 0, 0]) - G[e])[None]
def armpit(co, it=4, sg=(3.2, 3.2)):
    """外套是從裡面那件的皺褶上長出來的，腋下容易捲到反面；把那一小塊撫平"""
    if not co.sl: return
    n = co.nA + 1; M = A([-1, 1, 1]); y = np.linspace(0, 1, n) * co.A0; xs = np.r_[co.xb, co.pats()[1:, 0, 0]]; w = np.exp(-((xs - co.W) / .062) ** 2)[:, None] * ss(.30 * co.A0, .92 * co.A0, y)[None]; sm = lambda P, s=sg: np.stack([gaussian_filter(P[..., q], s, mode='nearest') for q in range(3)], -1)
    for _ in range(it):
        for k in 'FB':
            G, S_ = co.G[k], co.G['S' + k]; L = np.concatenate([G[:, :n], S_[1:]]); L = L + (sm(L) - L) * w[..., None]; R = np.concatenate([G[::-1, :n] * M, S_[1:]]); R = R + (sm(R) - R) * w[..., None]; G[co.nb // 2:, :n] = L[co.nb // 2:co.nb]; G[:co.nb // 2, :n] = (R[:co.nb] * M)[::-1][:co.nb // 2]; co.G['S' + k] = np.concatenate([(L[co.nb - 1:co.nb] + R[co.nb - 1:co.nb]) / 2, (L[co.nb:] + R[co.nb:]) / 2])
            v = np.exp(-((np.abs(co.xb) - co.W) / .055) ** 2)[:, None] * ss(co.A0 + .085, co.A0, np.r_[y, co.lower()[0, 1:, 1]])[None]; G += (sm(G, (2., 3.)) - G) * v[..., None] * ss(.8 * co.A0, co.A0, np.r_[y, co.lower()[0, 1:, 1]])[None, :, None]
        seams(co)
def neckline(co):
    """領口邊那兩三排布格擠在一起，會自己翻過去，減面之後放大成一塊灰斑：在原地攤平。沒有翻就不動。回傳攤平了幾欄"""
    c = 0
    for k in 'FB':
        G = co.G[k]; b = G[:, 3]; d = G[:, 0] - b; t = ((G[:, :4] - b[:, None]) * d[:, None]).sum(-1) / ((d * d).sum(-1)[:, None] + 1e-9); bad = ((t[:, :-1] - t[:, 1:]).min(1) < .10) & (np.abs(co.xb) < co.rn * 1.6)
        if not bad.any(): continue
        c += int(bad.sum()); w = np.clip(gaussian_filter(maximum_filter(bad.astype(float), 5), 1.), 0, 1)[:, None]
        for r in (1, 2): G[:, r] += (b + d * (1 - r / 3) - G[:, r]) * w
    return c
def hidden(pa, co, J, k=.20):
    """被上衣蓋住的褲子往腿軸收細，坐下或跨大步時大腿才不會從衣襬穿出來"""
    G = pa.G; z = G[..., 2]; hem = co.zs - co.L; h, n = J['hpL'], J['knL']; t = np.clip((h[2] - z) / (h[2] - n[2]), -.3, 1.2)[..., None]; ax = h + (n - h) * t; w = k * ss(hem + .004, hem + .060, z) * ss(.012, .040, G[..., 0]); G[..., :2] += (ax[..., :2] - G[..., :2]) * w[..., None]
def crotch(pa, z0=.565, z1=.655):
    """大襠褲：褲襠低，兩條褲管在大腿中段才分開"""
    G = pa.G; z = G[..., 2]; x = G[..., 0]; G[..., 0] = x * (1 - ss(z0, z1, z) * ss(.050, .014, x))
    if pa.tie:      # 綁口上面擠在一起的布撫平一點，才不會捲到反面露出小洞
        for _ in range(3): Q = np.stack([gaussian_filter(G[:-1, :, q], (2.2, 2.2), mode=('wrap', 'nearest')) for q in range(3)], -1); w = ss(pa.tie + .115, pa.tie + .045, G[:-1, :, 2])[..., None] * ss(pa.tie - .002, pa.tie + .012, G[:-1, :, 2])[..., None]; G[:-1] += (Q - G[:-1]) * w; G[-1] = G[0]
