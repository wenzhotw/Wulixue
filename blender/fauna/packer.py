# 貼圖排版：把展開的各塊與零件的矩形緊密塞進一張正方形。先照外形畫成格子，再用相關運算找第一個放得下的位置
import numpy as np, cv2
from scipy.fft import rfft2, irfft2


def islands(f, n):
    """依共用頂點把三角形分成一塊一塊"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e = np.r_[f[:, [0, 1]], f[:, [1, 2]]]
    _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    return l


def upright(q):
    """轉到外接矩形最小的方向"""
    (_, _), (_, _), a = cv2.minAreaRect(q.astype(np.float32) * 1000)
    c, s = np.cos(np.radians(-a)), np.sin(np.radians(-a))
    return np.array([[c, -s], [s, c]])


def pack(charts, rects, tx, cell=2, fill=0.90):
    """charts: [(座標, 三角形)]，單位任意但彼此一致；rects: [(寬, 高)]，單位是像素。
    回傳（各塊的新座標, 各矩形四角, 每單位像素數），座標 0..1"""
    G = tx // cell
    R = [upright(q) for q, _ in charts]
    Q = [q @ r.T for (q, _), r in zip(charts, R)]
    Q = [q - q.min(0) for q in Q]
    tri = lambda q, f: np.abs((q[f[:, 1], 0] - q[f[:, 0], 0]) * (q[f[:, 2], 1] - q[f[:, 0], 1]) - (q[f[:, 1], 1] - q[f[:, 0], 1]) * (q[f[:, 2], 0] - q[f[:, 0], 0])).sum() / 2
    area = sum(tri(q, f) for q, (_, f) in zip(Q, charts))
    ta = sum((w + 2) * (h + 2) for w, h in rects)
    k = np.sqrt(max(tx * tx * fill - ta, tx * tx * 0.25) / area)
    rot = [np.array(m, float) for m in ([[1, 0], [0, 1]], [[0, -1], [1, 0]], [[-1, 0], [0, -1]], [[0, 1], [-1, 0]])]
    X, Y = np.meshgrid(np.arange(G), np.arange(G))
    for _ in range(60):
        it = []
        for i, (q, (_, f)) in enumerate(zip(Q, charts)):
            for r in rot:
                p = q @ r.T * k / cell
                p = p - p.min(0) + 1
                w, h = np.ceil(p.max(0)).astype(int) + 1
                if max(w, h) >= G:
                    continue
                m = np.zeros((h + 1, w + 1), np.uint8)
                z = np.round(p[f] * 16).astype(np.int32)
                for t in z:
                    cv2.fillConvexPoly(m, t, 1, cv2.LINE_8, 4)
                cv2.polylines(m, list(z), True, 1, 1, cv2.LINE_8, 4)
                it.append((i, r, p, m))
        for i, (w, h) in enumerate(rects):
            for r in (0, 1):
                a, b = ((w, h), (h, w))[r]
                m = np.ones((int(np.ceil(b / cell)) + 1, int(np.ceil(a / cell)) + 1), np.uint8)
                it.append((len(charts) + i, r, None, m))
        by = {}
        for x in it:
            by.setdefault(x[0], []).append(x)
        if len(by) < len(charts) + len(rects):
            k *= 0.97
            continue
        occ = np.zeros((G, G), np.float32)
        out = {}
        for i in sorted(by, key=lambda i: -max(m[3].sum() for m in by[i])):
            Fo = rfft2(occ)
            best = None
            for x in by[i]:
                m = x[3].astype(np.float32)
                h, w = m.shape
                if h > G or w > G:
                    continue
                c = irfft2(Fo * np.conj(rfft2(m, (G, G))), (G, G))
                ok = (c < 0.5) & (X <= G - w) & (Y <= G - h)
                if not ok.any():
                    continue
                s = np.where(ok, np.maximum(X + w, Y + h) * 4.0 + X + Y, 1e9)
                j = int(s.argmin())
                if best is None or s.flat[j] < best[0]:
                    best = (s.flat[j], j % G, j // G, x)
            if best is None:
                break
            _, x0, y0, x = best
            h, w = x[3].shape
            occ[y0 : y0 + h, x0 : x0 + w] = np.maximum(occ[y0 : y0 + h, x0 : x0 + w], x[3])
            out[i] = (x0, y0, x)
        else:
            cv_, rc = [], []
            for i in range(len(charts)):
                x0, y0, (_, r, p, _) = out[i]
                cv_.append((p + [x0, y0]) * cell / tx)
            for i, (w, h) in enumerate(rects):
                x0, y0, (_, r, _, m) = out[len(charts) + i]
                mw, mh = m.shape[1] * cell, m.shape[0] * cell
                a, b = ((w, h), (h, w))[r]
                ox, oy = x0 * cell + (mw - a) / 2, y0 * cell + (mh - b) / 2
                c = np.array([[0, 0], [a, 0], [a, b], [0, b]], float) + [ox, oy]
                rc.append((c if r == 0 else c[[0, 3, 2, 1]]) / tx)  # 轉 90 度時長邊仍是長邊
            pack.use = float(occ.mean())
            return cv_, rc, k
        k *= 0.97
    raise ValueError('貼圖排不下')
