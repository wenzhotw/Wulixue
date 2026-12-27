# 一個人從參數到三級精細度：模擬衣服 → 長出身體、頭、髮、帽、配件 → 變形（小孩、駝背）→ 減面與貼圖
import numpy as np, math, os, pickle, hashlib, sys, time
from form import *
from body import PHYS, joints, Torso, body_sdf, arm_caps
from wear import Coat, Pants, dress
from paint import h2, shift, B
import mesh, rig, garb, skin, face, hairs, hats, props
CACHE = os.environ.get('FOLK_CACHE', '/tmp/folk/sim')
def simulate(c, b, J):
    """衣服模擬很花時間，參數沒變就用存下來的結果"""
    keys = {k: c.get(k) for k in ('coat', 'over', 'pants', 'belt', 'sim')}; code = ''.join(q for f in ('drape.py', 'wear.py', 'body.py') for q in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)) if not q.startswith(('from ', 'import ', '#'))); h = hashlib.md5((repr(sorted(b.items())) + repr(keys) + code).encode()).hexdigest()[:16]; os.makedirs(CACHE, exist_ok=True); f = f'{CACHE}/{h}.pkl'
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    t = time.time(); co = Coat('c', **c['coat']) if c.get('coat') else None; ov = Coat('v', layer=1, **c['over']) if c.get('over') else None; pa = Pants('p', **c['pants']) if c.get('pants') else None; dress(b, J, [co] if co else [], pa, c.get('belt'), outer=[ov] if ov else [], **(c.get('sim') or {})); r = (co, ov, pa); pickle.dump(r, open(f, 'wb')); print(f'  模擬 {time.time() - t:.0f}s'); return r
def morph(ch, J, m, F):
    """整體變形：腿長、軀幹、胖瘦、駝背、脖子縮短（drop，公尺）。頂點與關節一起變"""
    lg, to, wd, hu = m.get('leg', 1.), m.get('torso', 1.), m.get('wide', 1.), m.get('hunch', 0.); z0 = .80; nk = 1.285
    def lin(P): P = P.copy(); z = P[..., 2]; P[..., 2] = np.where(z < z0, z * lg, z0 * lg + (np.minimum(z, nk) - z0) * to + np.maximum(z - nk, 0)); k = 1 + (wd - 1) * ss(1.30, 1.22, z); P[..., 0] *= k; P[..., 1] *= k; return P
    zz = np.linspace(.90, 1.45, 200); a = hu * ss(.95, 1.24, zz); Y = -np.r_[0, np.cumsum(np.sin(a[1:]) * np.diff(zz))]; Z = .90 + np.r_[0, np.cumsum(np.cos(a[1:]) * np.diff(zz))]; tz = lambda z: lin(np.stack([0 * z, 0 * z, z], -1))[..., 2]; yc = .004
    def bend(P, zq):
        """zq：用哪個高度的彎曲量（手臂跟著肩膀走）"""
        q = np.clip(zq, .90, 1.45); an = np.interp(q, zz, a); y0, z1 = np.interp(q, zz, Y), np.interp(q, zz, Z); dy, dz = P[..., 1] - yc, P[..., 2] - zq; c, s = np.cos(an), np.sin(an); o = np.stack([P[..., 0], yc + y0 + dy * c - dz * s, np.where(zq < .90, zq, z1) + dy * s + dz * c], -1); return o
    def warp(P, arm, hd):
        z = P[..., 2]; Q = bend(P, z) if hu else P; Qa = bend(P, 0 * z + 1.172) if hu else P; Q = Q * (1 - arm[..., None]) + Qa * arm[..., None]
        if hu:      # 頭抬回來看前方
            N0 = A([0, .004, nk]); N1 = bend(N0[None], A([nk]))[0]; R = rotx(-hu * m.get('look', .85)); H_ = N1 + (P - N0) @ (rotx(hu) @ R).T; Q = Q * (1 - hd[..., None]) + H_ * hd[..., None]
        Q = lin(Q) if (lg, to, wd) != (1., 1., 1.) else Q; return Q - A([0, 0, m.get('drop', 0.)]) * hd[..., None]
    ia = [mesh.BI[k + S] for k in ('arm', 'fore', 'hand', 'fgr', 'tip', 'thm', 'cuf', 'idx', 'idt') for S in 'LR']; ih = [mesh.BI[k] for k in ('head', 'queue', 'tail')]
    for p in ch.parts: P = p['P']; e = .002; wa, wh = p['W'][:, ia].sum(1), p['W'][:, ih].sum(1); Q = warp(P, wa, wh); t1 = nz(np.cross(p['N'], A([.3, .5, .81]))); t2 = np.cross(p['N'], t1); d1 = warp(P + t1 * e, wa, wh) - Q; d2 = warp(P + t2 * e, wa, wh) - Q; n = np.cross(d1, d2); p['P'] = Q; p['N'] = nz(n)
    for q in F: P = q['P']; o = np.zeros(len(P)); Q = warp(P, o, o + 1); q['P'] = Q; q['N'] = nz(q['N'])
    arm_ = [k for k in J if k[:-1] in ('sh', 'el', 'wr', 'kn1', 'kn2', 'ix1', 'ix2', 'tb', 'palm')]; hd_ = ['neck', 'HC', 'queue', 'tail']
    for k in list(J):
        if k in arm_: J[k] = warp(J[k][None], A([1.]), A([0.]))[0]
        elif k in hd_: J[k] = warp(np.asarray(J[k], float)[None], A([0.]), A([1.]))[0]
        elif k[:-1] in ('hp', 'kn', 'an'): J[k] = lin(J[k][None])[0]
        elif k[:-1] == 'ax' and hu: R = rotx(hu); J[k] = tuple(R @ q for q in J[k])
    ch.lin = lin; ch.warp = warp
def make(name, cast=None, budgets=(11700, 3900, 1160), S=1024, verbose=True):
    from cast import CAST, extra
    c, p = (cast or {**CAST, **extra()})[name]; t = time.time(); b = {**PHYS, **c.get('phys', {})}; b['male'] = c.get('male', 1.); F = {**face.FACE, **c.get('face', {})}; J = joints(b); co, ov, pa = simulate(c, b, J); ch = mesh.Ch(); ch.J = J; ch.strapw = lambda P: rig.upper(P, J, rig.shoulder(P, J) * ss(1.02, 1.10, P[:, 2]) * .8); hd = face.Head(b, J, F); hd.J = J; hem = min([k.zs - k.L for k in (co, ov) if k] + [9]); c['hemz'] = max(min([k.zs - k.L for k in (co,) if k] + [.7]), .1); robe = hem < .4
    lin_ = shift(p['top']['col'], 0, .85, .80) if 'top' in p else h2('#6a5a48'); ch.tile('lining', 34, 30, lambda w, h, ctx: garb.cloth(p.get('lining', lin_), w, h, 5))
    face.add_head(ch, hd, b, p); cap = hairs.style(ch, hd, b, p, c); info = hats.add(ch, hd, b, p, c, cap); hats.underhat(ch, hd, info)
    if c.get('beard'): hairs.beard(ch, hd, c['beard'], c.get('beardl', .10), c.get('beardw', 1.), F['mz'])
    for n in ('cord', 'inner', 'wood', 'accent', 'metal'): props.swatch(ch, p, n)
    skin.add_neck(ch, J, b, p); skin.add_arms(ch, J, b, p, co); skin.add_hands(ch, J, b, p); sh = c.get('shoe', 'cloth')
    if sh != 'cloth' or c.get('bareleg'): skin.add_legs(ch, J, b, p, hem=pa.hem if pa else None)
    if sh == 'bare': skin.add_feet(ch, J, b, p, c.get('splay', .4))
    else: props.add_shoes(ch, J, b, p, sh)
    if c.get('legwrap'): props.add_socks(ch, J, b, p, c.get('wrapz', .34), 'wrap', 1.)
    elif sh == 'cloth': props.add_socks(ch, J, b, p, .24, 'sock')
    ov and garb.armpit(ov); co and garb.armpit(co, 2, (2.4, 2.4)); [garb.close_slit(k) for k in (co, ov) if k]; pa and garb.crotch(pa); pa and co and garb.hidden(pa, co, J)
    if ov and co: garb.tuck(co, ov)
    [garb.neckline(k) for k in (co, ov) if k]
    if ov and co: ov.Wr = co.W      # 背心的權重和底下那件一致，手抬起來才不會互相穿過
    if co: garb.add_coat(ch, co, J, p['top'], c.get('wide', 0.), co.zs - co.L < .4)
    if ov: garb.add_coat(ch, ov, J, p['over'], c.get('widev', 0.), False)
    if pa: garb.add_pants(ch, pa, J, p['pants'])
    X = dict(c=c, p=p, J=J, b=b, co=co, ov=ov, hd=hd); top = ov or co; cl = c.get('collar', .018)
    if co and cl and not (ov and not c.get('collarin', True)): props.add_collar(ch, co, J, p, cl)
    elif co and not cl: props.add_neckband(ch, co, J, p)
    if ov and c.get('collarv'): props.add_neckband(ch, ov, J, p, 'trimv' if 'trimv' in p.get('sw', {}) else 'trim')
    if c.get('btn'): props.add_frogs(ch, top, J, p, c['btn'], ball=c.get('btnball'))
    if c.get('btnin') and ov: props.add_frogs(ch, co, J, p, c['btnin'])
    if c.get('sash'): ch.later.insert(0, lambda sc: props.add_belt(ch, sc, J, p, **c['sash']))
    props.add(ch, X)
    if c.get('extra'): c['extra'](ch, X)
    # 先做腰帶再做其他：分兩輪
    fs = ch.later; ch.later = fs[:1] if c.get('sash') else fs; ch.settle(); ch.later = fs[1:] if c.get('sash') else []; ch.later and ch.settle()
    Fd = face.decals(hd)
    morph(ch, J, {'drop': .012, **c.get('morph', {})}, Fd)
    if verbose: print(name, f'建形 {time.time() - t:.0f}s', len(ch.parts), '件')
    R, tex, rect = mesh.finish(ch, budgets, S, verbose); sheet = face.facesheet(p, F); return dict(name=name, c={k: v for k, v in c.items() if not callable(v)}, J={k: v for k, v in J.items() if k != 'belt'}, lod=R, tex=tex, face=Fd, ftex=sheet, rect=rect, F=F)
def preview(m, o, sheet='body', W=None, H=None, lv=0):
    import view
    L = m['lod'][lv]; g = dict(P=L['P'], N=L['N'], T=L['T'], UV=L['UV'], tex=m['tex'], C=L['C'], MK=L['MK']); D = []
    for d in m['face']:
        uv = d['UV']; uv = np.stack([(.004 + uv[:, 0] * .992) * .5, (.004 + uv[:, 1] * .992) * .4], 1) if d['nm'] == 'eye' else np.stack([(.01 + uv[:, 0] * .98) * .25, .8 + (.01 + uv[:, 1] * .98) * .2], 1); D.append(dict(P=d['P'], N=d['N'], T=d['T'], UV=uv))
    hz = float(m['J']['HC'][2]); V = dict(body=[(y, dict(h=.80, d=8, f=12.6, py=q, W=W or 360, H=H or 760)) for y, q in ((0, .15), (.6, .3), (1.57, .15), (np.pi, .3), (-.75, .2))], face=[(y, dict(h=hz - .005, d=2.6, f=8.8, py=q, W=W or 440, H=H or 500)) for y, q in ((0, 0), (.55, .06), (1.57, 0), (-.8, -.1))], talk=[(.55, dict(h=hz - .17, d=2.15, f=34, py=.2, W=W or 900, H=H or 560))], bust=[(y, dict(h=hz - .14, d=2.6, f=15, py=.05, W=W or 560, H=H or 640)) for y in (.4, -.9, 2.7)])[sheet]
    ims = [view.render_dec(g, D, m['ftex'], y, **k) for y, k in V]; view.save(o, ims) if o else 0; return ims
if __name__ == '__main__':
    for n in sys.argv[1].split(','):
        m = make(n); pickle.dump(m, open(f'/tmp/m1/{n}.pkl', 'wb'))
        for s in (sys.argv[2] if len(sys.argv) > 2 else 'body,face').split(','): preview(m, f'/tmp/m1/p-{n}-{s}.jpg', s)
