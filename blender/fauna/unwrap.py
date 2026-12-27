# 依身體部位展開貼圖：頭、軀幹、前腿、後腿、尾各一塊，腿從內側剪開；接縫少，頂點就省，筆觸也不會被切碎
import numpy as np, heapq
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

GROUP = dict(head='h', jaw='h', lid='h', ear='h', leg='l', mid='l', foot='l', tail='t', tail2='t')


def adjacency(T):
    """相鄰的三角形（共邊）與那條邊"""
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    f = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, f = e[o], f[o]
    m = (e[1:] == e[:-1]).all(1)
    return f[:-1][m], f[1:][m], e[:-1][m]


def regions(s, P, T):
    """每個三角形屬於哪一塊"""
    from sculpt import BONES

    W = s.bones(P[T].mean(1))
    key = []
    for b in BONES:
        q = b[:-1] if b[-1] in 'LR' and b not in ('tail',) else b
        g = GROUP.get(q[:-1] if q[:-1] in ('leg', 'mid', 'foot') else q, 'b')
        key.append(g + (q[-1] if g == 'l' else ''))
    ks = sorted(set(key))
    S = np.stack([W[:, [i for i, k in enumerate(key) if k == q]].sum(1) for q in ks], 1)
    lab = S.argmax(1)
    a, b, _ = adjacency(T)
    for _ in range(8):  # 多數決，把犬牙交錯的邊界磨平
        V = np.zeros_like(S)
        np.add.at(V, (a, lab[b]), 1)
        np.add.at(V, (b, lab[a]), 1)
        V[np.arange(len(T)), lab] += 1.2
        lab = V.argmax(1)
    # 零碎的小塊併到隔壁
    ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
    for it in range(7):
        m = lab[a] == lab[b]
        _, c = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(T),) * 2), directed=False)
        if it == 6:
            break
        A = np.bincount(c, ar)
        big = np.array([np.bincount(c[lab == q], ar[lab == q], minlength=len(A)).max() if (lab == q).any() else 0 for q in range(len(ks))])
        bad = A[c] < np.maximum(big[lab] * 0.30, ar.sum() * 0.004)
        if not bad.any():
            break
        for i, j in ((a, b), (b, a)):
            k = bad[i] & ~bad[j]
            lab[i[k]] = lab[j[k]]
    return lab, ks, c


def cut(P, T, N, on, seams, tip=None):
    """從 tip（沒給就取離邊界最遠的點，例如腳尖）沿不顯眼的內側剪到這一塊的邊界，回傳剪開的邊"""
    t = T[on]
    ed = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    u, n = np.unique(ed, axis=0, return_counts=True)
    bd = set(np.unique(u[n == 1]).tolist())
    vs = set(np.unique(t).tolist())
    bd |= {i for e in seams for i in e if e[0] in vs and e[1] in vs}
    if not bd:  # 整塊封閉（沒有鏡射的單件），從一端剪到另一端
        w = np.array(sorted(vs))
        c = P[w] - P[w].mean(0)
        bd, tip = {int(w[np.linalg.norm(c, axis=1).argmax()])}, None
    L = np.linalg.norm(P[u[:, 0]] - P[u[:, 1]], axis=1)
    m = (N[u[:, 0]] + N[u[:, 1]]) / 2
    side = np.clip(m[:, 0] + 0.35, 0, 1) + 0.5 * np.clip(-m[:, 1], 0, 1)  # 朝外、朝前的面比較貴，走內側與後側
    adj = {}
    for (i, j), w, l in zip(u.tolist(), (L * (1 + 7 * side)).tolist(), L.tolist()):
        adj.setdefault(i, []).append((j, w, l))
        adj.setdefault(j, []).append((i, w, l))

    def dij(src, k):
        D, pre, h = {i: 0.0 for i in src}, {}, [(0.0, i) for i in src]
        heapq.heapify(h)
        while h:
            d, i = heapq.heappop(h)
            if d > D[i]:
                continue
            for r in adj.get(i, ()):
                n_ = d + r[k]
                if n_ < D.get(r[0], 1e9):
                    D[r[0]], pre[r[0]] = n_, i
                    heapq.heappush(h, (n_, r[0]))
        return D, pre

    if tip is None:
        D, _ = dij(bd, 2)
        tip = max(D, key=D.get)
        if D[tip] < 1.1 * np.sqrt(np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1).sum() / 2 / np.pi):
            return []
    _, pre = dij(bd, 1)
    out = []
    while tip in pre:
        out.append((min(tip, pre[tip]), max(tip, pre[tip])))
        tip = pre[tip]
    return out


def unwrap(s, P, T, N, dens=None, goal=0.22, tries=3):
    """回傳（原頂點編號, 三角形, 展開座標, 塊號），座標的單位和三維一致，再乘上各塊的密度"""
    import bpy

    lab, ks, comp = regions(s, P, T)
    a, b, e = adjacency(T)
    sm = {tuple(x) for x in e[comp[a] != comp[b]].tolist()}
    for q in np.unique(comp):
        m = comp == q
        e0 = np.sort(np.concatenate([T[m][:, [0, 1]], T[m][:, [1, 2]], T[m][:, [2, 0]]]), 1)
        if ks[lab[m][0]][0] == 'l' or (np.unique(e0, axis=0, return_counts=True)[1] > 1).all():
            sm |= set(cut(P, T, N, m, sm))
    me = bpy.data.meshes.new('u')
    me.from_pydata(P.tolist(), [], T.tolist())
    me.uv_layers.new()
    ob = bpy.data.objects.new('u', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    ev = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', ev)
    ev = [(min(i, j), max(i, j)) for i, j in ev.reshape(-1, 2).tolist()]
    ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
    L3 = np.stack([np.linalg.norm(P[T[:, (j + 1) % 3]] - P[T[:, j]], axis=1) for j in range(3)], 1)
    uv, score = np.zeros((len(T), 3, 2)), {}
    todo = list(np.unique(comp))
    for it in range(tries + 1):
        me.edges.foreach_set('use_seam', np.array([x in sm for x in ev]))
        new = {}
        for how in ('MINIMUM_STRETCH', 'ANGLE_BASED'):  # 偶爾有一塊解不出來，各塊挑變形小的
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.unwrap(method=how, fill_holes=True, **(dict(no_flip=True, iterations=24) if how[0] == 'M' else {}), correct_aspect=False, margin=0.0)
            bpy.ops.object.mode_set(mode='OBJECT')
            z0 = np.empty(len(T) * 6, np.float32)
            me.uv_layers.active.data.foreach_get('uv', z0)
            z0 = z0.reshape(-1, 3, 2).astype(float)
            e1, e2 = z0[:, 1] - z0[:, 0], z0[:, 2] - z0[:, 0]
            ua = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
            for q in todo:
                m = comp == q
                k = np.sqrt(ar[m].sum() / max(np.abs(ua[m]).sum(), 1e-12))  # 縮放到和三維同樣的面積
                z = z0[m] * k
                r = np.stack([np.linalg.norm(z[:, (j + 1) % 3] - z[:, j], axis=1) for j in range(3)], 1) / np.maximum(L3[m], 1e-9)
                w = ar[m] / ar[m].sum()
                sg = np.sign(ua[m])
                bad = np.clip(np.maximum(r, 1 / np.maximum(r, 1e-3)), 1, 20).mean(1) - 1
                sc = float((w * bad).sum()) + 6 * float(w[sg * np.sign((sg * w).sum()) <= 0].sum())
                if sc < new.get(q, (1e9,))[0]:
                    new[q] = (sc, z, np.where(m)[0][np.argmax(bad * (w > 0.15 / len(w)) * (np.sqrt(np.abs(ua[m]) * k * k / ar[m]) < 0.8))])
        nxt = []
        for q in todo:
            sc, z, worst = new[q]
            if sc < score.get(q, 1e9) - 0.01:
                score[q], uv[comp == q] = sc, z
                if sc > goal and it < tries and (comp == q).sum() > 12:  # 從壓得最扁的地方剪一刀再攤一次
                    c = cut(P, T, N, comp == q, sm, int(T[worst][0]))
                    if c:
                        sm |= set(c)
                        nxt.append(q)
        todo = nxt
        if not todo:
            break
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    for q in np.unique(comp):
        m = comp == q
        if dens is not None:
            uv[m] *= np.sqrt((ar[m] * dens[m] ** 2).sum() / ar[m].sum())
        uv[m] += [q * 100.0, 0]  # 分開放，免得不同塊的座標碰巧相同
    unwrap.detail = {q: (score[q], 'x') for q in score}
    c = np.concatenate([T.reshape(-1, 1), np.round(uv.reshape(-1, 2), 7)], 1)
    q, inv = np.unique(c, axis=0, return_inverse=True)
    return q[:, 0].astype(int), inv.reshape(-1, 3).astype(np.int32), q[:, 1:], comp
