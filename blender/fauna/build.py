# 建模總表：python3 build.py [名單|all] [-f] [-w 圖檔]；-f 用正式貼圖大小。各隻的結果放在快取目錄，pack.py 再收成一檔
import sys, time, pickle, os, subprocess
from mammal import *
import bird, herp, dragon

CHECK = [(1.57, 0.05, 0.85, 'body', 0), (0.62, 0.20, 0.85, 'body', 0), (2.6, 0.3, 0.85, 'body', 0), (0.5, 0.1, 0.17, 'head', 0), (0, 0.05, 0.19, 'head', 0), (1.57, 0.04, 0.19, 'head', 0)]


def one_(n, draft):
    t = time.time()
    s = SP[n]()
    m = assemble(s, draft)
    m['aim'] = getattr(s, 'aimed', m['piv']['head'])
    kb = [25 * len(l['P']) + 6 * len(l['T']) for l in m['lods']]
    print(f'{n:10s}', [(len(l['P']), len(l['T'])) for l in m['lods']], '高 %.3f 長 %.3f' % (m['h'], m['len']), '貼圖', m['tex'].shape[0], '用掉 %.0f%%' % (s.use * 100), '幾何 %d KB' % (sum(kb) * 4 / 3 / 1024), '%.1fs' % (time.time() - t), flush=True)
    pickle.dump(m, open(f'{CACHE}/{n}.pkl', 'wb'))
    cv2.imwrite(f'{CACHE}/{n}-tex.png', m['tex'][..., ::-1])
    k = dict(beiwa=2.6, hukong=1.5, dengying=1.7).get(n, 1)  # 頭占身體比例大的拉遠一點
    sheet(m, f'{CACHE}/z_{n}.jpg', lst=[(a, b, z * k if w == 'head' else z, w, l) for a, b, z, w, l in CHECK])


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x[0] != '-']
    for n in list(SP) if not a or a[0] == 'all' else a[0].split(','):
        one_(n, '-f' not in sys.argv)
