# 動物打包：python3 pack.py ../../assets/fauna.js [要重建的名單|all] [-d]
# 沒列到的沿用快取裡上次建好的；-d 用 512 的草稿貼圖，快很多。需要 gcc、numpy、scipy、opencv、bpy（只用它的展開貼圖）
import sys, os, json, base64, pickle, time
from build import *
import build

sys.path.insert(0, os.path.join(HERE, '..'))
from squeeze import enc, first_use

cvt = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)  # z 朝上換成 y 朝上、頭朝 +z
Q = dict(A=60, B=76, C=74)  # webp 品質：主角用 1024 的貼圖，品質低一點也看不出來


def rank(n):
    return next((k for k, v in RANK.items() if n in v.split()), 'B')


def lod(l, s):
    """一級的頂點：位置 i2、法線 i1、貼圖座標 u2、顏色（透明度存亮澤）u1、骨頭與權重 u1"""
    i4 = np.argsort(-l['W'], 1)[:, :4]
    w4 = np.take_along_axis(l['W'], i4, 1)
    w4[w4 < 0.02] = 0
    w4 = w4 / w4.sum(1, keepdims=True)
    wq = np.round(w4 * 255).astype(int)
    wq[:, 0] += 255 - wq.sum(1)
    i4 = np.where(wq > 0, i4, 0)
    c = np.c_[np.clip(l['C'][:, :3], 0, 1), 1 - np.clip(l['C'][:, 3], 0, 1)]
    ar = np.concatenate([np.round(cvt(l['P']) / s).astype(int), np.round(np.nan_to_num(cvt(l['N'])) * 127).astype(int), np.round(np.clip(l['UV'], 0, 1) * 65535).astype(int), np.round(c * 255).astype(int), i4, wq], 1)
    U, inv = np.unique(ar, axis=0, return_inverse=True)
    T = inv.ravel()[l['T']]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    t, U = first_use(T, U)
    assert len(U) < 65536
    return U, t


def main():
    out = sys.argv[1]
    a = [x for x in sys.argv[2:] if x[0] != '-']
    draft = '-d' in sys.argv
    names = list(SP)
    redo = names if a and a[0] == 'all' else a[0].split(',') if a else []
    for n in names:
        if n in redo or not os.path.exists(f'{CACHE}/{n}.pkl'):
            one_(n, draft)
    buf, seen, meta, tot = bytearray(), {}, {}, [0, 0, 0]

    def wr(x):
        b = enc(x)
        if b not in seen:  # 兩隻狗只差毛色，幾何共用一份
            seen[b] = len(buf)
            buf.extend(b)
        return seen[b]

    for n in names:
        m = pickle.load(open(f'{CACHE}/{n}.pkl', 'rb'))
        s = max(float(np.abs(l['P']).max()) for l in m['lods']) / 32767
        L = []
        for l in m['lods']:
            U, T = lod(l, s)
            L.append(dict(v=len(U), i=int(T.size), op=wr(U[:, :3].astype('<i2')), on=wr(U[:, 3:6].astype('i1')), ou=wr(U[:, 6:8].astype('<u2')), oc=wr(U[:, 8:12].astype('u1')), os=wr(U[:, 12:16].astype('u1')), ow=wr(U[:, 16:20].astype('u1')), oi=wr(T.astype('<u2'))))
        e = cv2.imencode('.webp', m['tex'][..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, Q[rank(n)]])[1].tobytes()
        meta[n] = dict(s=s, sc=m['scale'], h=round(m['h'], 3), len=round(m['len'], 3), p=[cvt(A(m['piv'][b], float)).round(4).tolist() for b in BONES], lod=L, tex='data:image/webp;base64,' + base64.b64encode(e).decode())
        tot = [x + q['i'] // 3 for x, q in zip(tot, L)]
        print(f'{n:10s}', [(q['v'], q['i'] // 3) for q in L], m['tex'].shape[0], f'{len(e) / 1024:.0f} KB')
    open(out, 'w').write('// 由 blender/fauna 產生的動物，依真實物種比例建模，不要手改\nexport const FAUNA={bones:' + json.dumps(BONES) + ',par:' + json.dumps(PAR) + ',meta:' + json.dumps(meta, separators=(',', ':')) + ',data:"' + base64.b64encode(bytes(buf)).decode() + '"};\n')
    print('三角形', tot, '檔案 %.2f MB' % (os.path.getsize(out) / 1e6))


if __name__ == '__main__':
    main()
