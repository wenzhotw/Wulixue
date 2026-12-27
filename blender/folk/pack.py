# 產生人物並打包成 assets/humans.js
# 用法：python3 pack.py 輸出檔 [名字,名字]   只重建列出的人，其他用 /tmp/folk 的快取；名字寫 - 表示全部用快取
import sys, json, base64, numpy as np, cv2, pickle, os
from form import *
import importlib.util as _iu
_s = _iu.spec_from_file_location('squeeze', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'squeeze.py')); squeeze = _iu.module_from_spec(_s); _s.loader.exec_module(squeeze)
from mesh import BONES, BI, NB
import rig
from body import ARM_IN
CACHE = '/tmp/folk'
cvt = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
# 遠級只用主要骨頭，程式就不必算手指、腳踝、袖口
FAR = {'hand': 'fore', 'fgr': 'fore', 'tip': 'fore', 'thm': 'fore', 'idx': 'fore', 'idt': 'fore', 'cuf': 'fore', 'foot': 'shin'}
def far(W):
    W = W.copy()
    for a, b in FAR.items():
        for S in 'LR': W[:, BI[b + S]] += W[:, BI[a + S]]; W[:, BI[a + S]] = 0
    for a, b in (('chest', 'torso'), ('tail', 'queue')): W[:, BI[b]] += W[:, BI[a]]; W[:, BI[a]] = 0
    return W
def build(names, out=CACHE):
    import build as B
    for n in names: m = B.make(n); pickle.dump(m, open(f'{out}/{n}.pkl', 'wb'))
def order(T, n):
    """頂點快取友善的三角形順序，再把頂點排成第一次用到的順序"""
    import meshoptimizer as mo
    I = T.astype(np.uint32).ravel(); o = np.zeros_like(I)
    try: mo.optimize_vertex_cache(o, I, I.size, n); I = o
    except Exception: pass
    _, f = np.unique(I, return_index=True); od = I[np.sort(f)]; m = np.zeros(n, np.int64); m[od] = np.arange(len(od)); return m[I].reshape(-1, 3), od
def pack(names, out, q=82, qf=88, S=1024, fsz=(768, 480), verbose=True):
    buf = bytearray(); meta = {}
    def wr(a): o = len(buf); buf.extend(squeeze.enc(a)); return o
    enc = lambda im, q: 'data:image/webp;base64,' + base64.b64encode(cv2.imencode('.webp', im, [cv2.IMWRITE_WEBP_QUALITY, q])[1].tobytes()).decode()
    b8 = lambda x: np.round(np.clip(x, 0, 1) * 255).astype(np.uint8)
    for n in names:
        m = pickle.load(open(f'{CACHE}/{n}.pkl', 'rb')); J = m['J']; c = m['c']; s = max(float(np.abs(L['P']).max()) for L in m['lod']) / 32767; lod = []; b0 = len(buf)
        for lv, L in enumerate(m['lod']):
            P, N, W = cvt(L['P']), cvt(L['N']), far(L['W']) if lv == 2 else L['W']; i4 = np.argsort(-W, 1, kind='stable')[:, :4]; w4 = np.take_along_axis(W, i4, 1); w4 = np.maximum(w4, 0); w4 /= w4.sum(1, keepdims=True); wq = np.round(w4 * 255).astype(int); wq[:, 0] += 255 - wq.sum(1); i4 = np.where(wq > 0, i4, 0)
            ar = np.concatenate([np.round(P / s).astype(int), np.round(N * 127).astype(int), np.round(np.clip(L['UV'], 0, 1) * 65535).astype(int), np.round(L['C'] * 255).astype(int), np.round(L['MK'] * 255).astype(int)[:, None], i4, wq], 1); U, inv = np.unique(ar, axis=0, return_inverse=True); T = inv.ravel()[L['T']]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; T, od = order(T, len(U)); U = U[od]; assert len(U) < 65536
            lod.append(dict(v=len(U), i=int(T.size), op=wr(U[:, :3].astype('<i2')), on=wr(U[:, 3:6].astype('i1')), ou=wr(U[:, 6:8].astype('<u2')), oc=wr(U[:, 8:12].astype('u1')), os=wr(U[:, 12:16].astype('u1')), ow=wr(U[:, 16:20].astype('u1')), oi=wr(T.ravel().astype('<u2'))))
        F = m['face']; nk = cvt(J['neck']); T = np.concatenate([F[0]['T'], F[1]['T'] + len(F[0]['P'])]); C = lambda k: np.concatenate([q[k] for q in F]); fc = dict(v=int(sum(len(q['P']) for q in F)), e=len(F[0]['P']), i=int(T.size), op=wr(np.round((cvt(C('P')) - nk) / s).astype('<i2')), on=wr(np.round(cvt(C('N')) * 127).astype('i1')), ou=wr(np.round(np.clip(C('UV'), 0, 1) * 65535).astype('<u2')), oi=wr(T.ravel().astype('<u2')))
        pv = rig.pivots(J); ax = {}
        for sd in 'LR':     # 手指彎曲軸：正的角度往掌心彎
            o, f, d = J['ax' + sd]; a = f if (np.cross(f, d) @ -o) > 0 else -f; td = nz(d * .75 + f * .6 - o * .2); ax[sd] = [cvt(np.asarray(q)).round(3).tolist() for q in (a, nz(np.cross(td, nz(-o * .85 - f * .45))), o, d)]
        t = b8(m['tex']); sz = c.get('texs', S); t = cv2.resize(t, (sz, sz), interpolation=cv2.INTER_AREA) if sz != t.shape[0] else t; ft = cv2.resize(b8(m['ftex']), fsz, interpolation=cv2.INTER_AREA); g0 = len(buf) - b0
        meta[n] = dict(s=s, sc=c['scale'], a=ARM_IN, p=[cvt(np.asarray(pv[b], float)).round(4).tolist() for b in BONES], hand=cvt(J['palmR']).round(4).tolist(), ax=ax, wide=c.get('wide', 0), robe=int(c.get('hemz', .7) < .4), lod=lod, face=fc, tex=enc(t[..., ::-1], c.get('texq', q)), ftex=enc(ft[..., [2, 1, 0, 3]], qf))
        if verbose: print(n.ljust(10), [(e['v'], e['i'] // 3) for e in lod], '幾何KB', g0 // 1024, '貼圖KB', len(meta[n]['tex']) * 3 // 4096, len(meta[n]['ftex']) * 3 // 4096)
    open(out, 'w').write('// 由 blender/folk 產生的蒙皮人物，不要手改。造型與貼圖皆為本專案原創。\nexport const HUMANS={bones:' + json.dumps(BONES) + ',meta:' + json.dumps(meta, separators=(',', ':')) + ',data:"' + base64.b64encode(bytes(buf)).decode() + '"};\n')
    import gzip
    print('檔案 MB', round(os.path.getsize(out) / 1e6, 2), 'gzip MB', round(len(gzip.compress(open(out, 'rb').read(), 6)) / 1e6, 2))
if __name__ == '__main__':
    from cast import CAST, extra
    a = sys.argv; X = extra(); al = {**CAST, **X}; ns = list(al) if len(a) < 3 else [] if a[2] == '-' else a[2].split(','); os.makedirs(CACHE, exist_ok=True); build(ns); ok = lambda D: [n for n in D if os.path.exists(f'{CACHE}/{n}.pkl')]; pack(ok(CAST), a[1])
    if ok(X): pack(ok(X), os.path.join(os.path.dirname(a[1]), 'people_told.js'))      # 另外一包，和公開的人物分開
