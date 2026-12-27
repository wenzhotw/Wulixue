#!/usr/bin/env python3
"""把 assets/*.js（人物、動物、模型、地形，由各自的程式產生，格式不變）重新打包成遊戲實際下載的 assets/pack/。

用法：python3 blender/bundle.py [--js] [--ext bin] [--out assets/pack] [--fast] [--no-check]
  --js       資料檔改輸出成 .js 模組（base64），給不會送出 .bin 的網站用；貼圖仍是 .webp
  --ext X    資料檔的副檔名，預設 bin
  --fast     只用 zlib，不用 zopfli（快，約大 4%）
  --no-check 不用 node 跑 js/worker-decode.js 驗算
其他組照舊跑自己的 pack 程式，最後跑一次這支就好。內容沒變的檔案檔名不變（檔名帶內容雜湊）。

還沒審過、只能在審閱版出現的模型列在 blender/told.txt，會另外打成 assets/told/（放在 pack 旁邊），公開版不要附那個目錄。
它們可以放在獨立的來源檔：assets/ 裡其他格式和 models.js、humans.js 一樣的 .js 都會自動讀進來，裡面的一律算審閱用。

資料檔＝zlib(標頭長度 u32 + JSON 標頭 + 各串流)。網格先把同位置的頂點焊起來，沿著邊界走訪，
每個新點用平行四邊形預測、法線由幾何推、頂點色只存一個通道加色盤，其餘交給 deflate。解碼在 js/worker-decode.js。"""
import sys, os, re, json, base64, zlib, hashlib, struct, subprocess, shutil, tempfile, time, multiprocessing as mp
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARG = sys.argv[1:]
opt = lambda n, d=None: ARG[ARG.index(n) + 1] if n in ARG else d
JS = '--js' in ARG
EXT = 'js' if JS else opt('--ext', 'bin')
OUT = os.path.join(ROOT, opt('--out', 'assets/pack'))
TOLD = os.path.join(os.path.dirname(OUT), 'told')
try:
    if '--fast' in ARG: raise ImportError
    import zopfli.zlib as _z
except ImportError: _z = None


def deflate(b):
    z = zlib.compress(b, 9)
    return min(z, _z.compress(b, numiterations=5), key=len) if _z else z


est = lambda b: len(zlib.compress(bytes(b), 6))
VER = 1

# 標題畫面與渡船頭附近看得到的模型：和所有 _L 簡模、植物一起放進第一批。沒列到的新模型自動成為背景載入，不會出錯
FIRST = 'dock boat redboat sign pavilion shrine smithy stele camp house_thatch hay fence teaset gate bridge stall_a stall_b'.split()

FIRST_CAST = ['ferryman']  # 新遊戲一開始就站在旁邊的人，最高精細度也放進第一批

# ---------------------------------------------------------------- 讀現有的 assets/*.js


def literal(src, name):
    """取出 export const NAME={...} 的內容；只有最外層的鍵沒加引號，補上後就是 JSON。data 字串另外回傳"""
    i = src.index('export const ' + name + '=') + len('export const ' + name + '=')
    if src[i] == '"': return src[i + 1:src.index('"', i + 1)]
    out, d, j, n, start = [], 0, i, len(src), i
    data = None
    while j < n:
        c = src[j]
        if c == '"':
            k = src.index('"', j + 1)
            while src[k - 1] == '\\': k = src.index('"', k + 1)
            j = k + 1
            continue
        if c in '{[': d += 1
        elif c in '}]':
            d -= 1
            if d == 0: break
        elif d == 1 and (c.isalpha() or c == '_') and src[j - 1] in '{,':
            k = src.index(':', j)
            key = src[j:k]
            out.append(src[start:j])
            if key == 'data':
                q = src.index('"', k + 2)
                data = base64.b64decode(src[k + 2:q])
                out.append('"data":0')
                j = start = q + 1
            else:
                out.append('"' + key + '"')
                j = start = k
            continue
        j += 1
    out.append(src[start:j + 1])
    return json.loads(''.join(out)), data


read = lambda f: open(os.path.join(ROOT, 'assets', f), encoding='utf8').read()


def held():
    """審閱版才有的模型名稱：blender/told.txt，每行是種類（env、humans、fauna）加名稱。沒有這個檔就當作沒有"""
    p, H = os.path.join(HERE, 'told.txt'), dict(env=set(), humans=set(), fauna=set())
    for l in open(p, encoding='utf8') if os.path.exists(p) else ():
        k, *n = l.split('#')[0].split() or ['']
        if k: H[k].update(n)
    return H


def extra(kind):
    """四個主要來源以外，內容是同一種資料的檔。匯出的名字不拘，看長相認：模型的 meta 是陣列，動物有 par（骨架的父子），人物沒有"""
    for f in sorted(os.listdir(os.path.join(ROOT, 'assets'))):
        if not f.endswith('.js') or f in ('terrain.js', 'models.js', 'humans.js', 'fauna.js'): continue
        t = read(f)
        for q in re.finditer(r'export const (\w+)\s*=\s*(?=\{)', t):
            h = t[q.end():t.find('data:"', q.end())]
            if 'meta:' not in h: continue
            if kind == ('env' if re.search(r'\bmeta:\s*\[', h) else 'fauna' if re.search(r'\bpar:', h.split('meta:')[0]) else 'humans'): yield f, literal(t, q[1])


uri = lambda s: base64.b64decode(s[s.index(',') + 1:])


def dec(b, o, n, s, w):
    """還原 squeeze.py 的 enc"""
    u = np.frombuffer(b, np.uint8, n * s * w, o)
    r = np.empty((n, s), np.int64)
    p, m = 0, (1 << (8 * w)) - 1
    for c in range(s):
        if w == 2: z = (u[p:p + n].astype(np.int64) << 8) | u[p + n:p + 2 * n]
        else: z = u[p:p + n].astype(np.int64)
        p += n * w
        r[:, c] = np.cumsum((z >> 1) ^ -(z & 1)) & m
    return r


i16 = lambda a: a.astype(np.uint16).view(np.int16).astype(np.int64)
i8 = lambda a: a.astype(np.uint8).view(np.int8).astype(np.int64)
SIZE = dict(op=(3, 2), on=(3, 1), ou=(2, 2), oc=(4, 1), os=(4, 1), ow=(4, 1), oi=(1, 2))

# ---------------------------------------------------------------- 網格編碼
NEW, R, L, BND, EXP, SEED = range(6)


def traverse(P, T, card=None):
    """焊接位置後沿邊界走訪。card 是每個三角形所屬的葉片編號：給了就不跨片走，葉片保持原本的先後（js/sets.js 的 fewer 取前幾片當遠景）。每一步從堆疊取一條邊（閘口 a→b，對角 c），看另一側的三角形第三點是
    新點／下一條邊的終點／上一條邊的起點／別處的已知點，或沒有三角形。解碼端做同樣的事，所以只要存符號。
    分裂頂點（同位置、不同法線或貼圖座標）的歸屬記在接縫碼：0 沿用鄰面、1 新的、2 同位置鏈上第幾個"""
    n = len(P)
    U, pid = np.unique(P, axis=0, return_inverse=True)
    pl, Tl = pid.ravel().tolist(), T.tolist()
    E = {}
    for t, (a, b, c) in enumerate(Tl):
        a, b, c = pl[a], pl[b], pl[c]
        E.setdefault((a, b), []).append((t, 0))
        E.setdefault((b, c), []).append((t, 1))
        E.setdefault((c, a), []).append((t, 2))
    done = bytearray(len(Tl))
    out, sym, far, sfar = [], [], [], []
    pos, PO = [-1] * len(U), []
    vid, VO, cx, same = [-1] * n, [], [], []
    last, chain, pctx = [], [], []
    NV, VE, OP, NX, PV, DD, SA, SB, SC, ND = ([] for _ in range(10))

    def node(a, b, c, sa, sb, sc):
        NV.append(a); VE.append(b); OP.append(c); NX.append(-1); PV.append(-1); DD.append(0); SA.append(sa); SB.append(sb); SC.append(sc)
        ND[a] = len(NV) - 1
        return ND[a]

    def newpos(q, ctx):
        pos[q] = len(PO); PO.append(q); last.append(-1); ND.append(-1); pctx.append(ctx)
        return pos[q]

    def corner(v, p, cand, ctx, face):
        i = vid[v]
        if i < 0:
            i = vid[v] = len(VO)
            VO.append(v); same.append(face); cx.append((*ctx, last[p], p)); chain.append(last[p]); last[p] = i
            return 1, i
        if i == cand: return 0, i
        k, j = 0, last[p]
        while j != i: j = chain[j]; k += 1
        sfar.append(k)
        return 2, i

    for sd in range(len(Tl)):
        if done[sd]: continue
        done[sd] = 1
        f, I, W, sc = Tl[sd], [], [], 0
        for k, v in enumerate(f):
            q = pl[v]
            if pos[q] < 0: far.append(0); p = newpos(q, (-1, -1, -1))
            else: p = pos[q]; far.append(len(PO) - p)
            W.append(p)
            s, i = corner(v, p, -1, (I[0] if k else -1, I[-1] if k else -1, -1), I[-1] if k else -1)
            I.append(i); sc += s * (1, 3, 9)[k]
        sym.append(SEED + 8 * sc); out.append(I)
        (A, B, C), (a, b, c) = W, I
        n0, n1, n2 = node(A, B, C, a, b, c), node(B, C, A, b, c, a), node(C, A, B, c, a, b)
        NX[n0] = PV[n2] = n1; NX[n1] = PV[n0] = n2; NX[n2] = PV[n1] = n0
        st = [n0, n1, n2]
        while st:
            g = st.pop()
            if DD[g]: continue
            A, B = NV[g], VE[g]
            tr = None
            for t, k in E.get((PO[B], PO[A]), ()):
                if not done[t] and (card is None or card[t] == card[sd]): tr = (t, k); break
            if tr is None: sym.append(BND); continue
            t, k = tr
            done[t] = 1
            f = Tl[t]
            vb, va, vx = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
            q = pl[vx]
            X, p, m, kn = pos[q], PV[g], NX[g], -1
            if X < 0: s = NEW; X = newpos(q, (A, B, OP[g])); cand = -1
            elif X == VE[m] and not DD[m] and m != g: s = R; cand = SB[m]
            elif X == NV[p] and not DD[p] and p != g: s = L; cand = SA[p]
            else:
                s = EXP; far.append(len(PO) - X); kn = ND[X]
                if kn >= 0 and (DD[kn] or NV[kn] != X): kn = -1
                cand = SA[kn] if kn >= 0 else last[X]
            ga, gb, gc = SA[g], SB[g], SC[g]
            s1, ia = corner(va, A, ga, (gb, gc, -1), gb if vid[vb] == gb else -1)
            s2, ib = corner(vb, B, gb, (ia, ga, -1), ia)
            s3, ix = corner(vx, X, cand, (ia, ib, gc if s1 == 0 and s2 == 0 else -1), ib)
            sym.append(s + 8 * (s1 + 3 * s2 + (9 * s3 if s != NEW else 0)))
            out.append((ib, ia, ix)); DD[g] = 1
            if s == R:
                DD[m] = 1; e = node(A, X, B, ia, ix, ib); r = NX[m]
                if p == m: continue
                NX[p] = e; PV[e] = p; NX[e] = r; PV[r] = e; st.append(e)
            elif s == L:
                DD[p] = 1; e = node(X, B, A, ix, ib, ia); r = PV[p]
                NX[r] = e; PV[e] = r; NX[e] = m; PV[m] = e; st.append(e)
            else:
                w = PV[kn] if kn >= 0 else -1
                e1, e2 = node(A, X, B, ia, ix, ib), node(X, B, A, ix, ib, ia)
                NX[p] = e1; PV[e1] = p; NX[e2] = m; PV[m] = e2
                if kn >= 0: NX[e1] = kn; PV[kn] = e1; NX[w] = e2; PV[e2] = w
                else: NX[e1] = e2; PV[e2] = e1
                st.append(e1); st.append(e2)
    c = np.array(cx, np.int64).reshape(-1, 5)
    return dict(T=np.array(out, np.int64), V=np.array(VO, np.int64), Q=U[PO], sym=bytes(sym), far=far, sfar=sfar, pc=np.array(pctx, np.int64).reshape(-1, 3),
                a=c[:, 0], b=c[:, 1], c=c[:, 2], sib=c[:, 3], p=c[:, 4], same=np.array(same, np.int64))


zz = lambda d: np.where(d >= 0, d * 2, -d * 2 - 1)


def varint(a):
    o = bytearray()
    for v in a:
        while v > 127: o.append(v & 127 | 128); v >>= 7
        o.append(v)
    return bytes(o)


def planes(r):
    """每個分量一片低位元組，需要時再加一片高位元組。回傳 (哪些分量有高位, 位元組)"""
    z = zz(np.asarray(r, np.int64))
    z = z.reshape(len(z), -1)
    hi, o = 0, []
    for c in range(z.shape[1]):
        assert not len(z) or z[:, c].max() < 65536
        if len(z) and z[:, c].max() > 255: hi |= 1 << c; o.append((z[:, c] >> 8).astype(np.uint8).tobytes())
        o.append((z[:, c] & 255).astype(np.uint8).tobytes())
    return hi, b''.join(o)


def geonormal(D):
    """由幾何推法線（依夾角加權，和 Blender 的平滑法線一致）。回傳 (只算自己這側的面, 同位置全部的面)"""
    Q, T = D['Q'][D['p']].astype(np.float64), D['T']
    N = np.zeros((len(Q), 3))
    p = [Q[T[:, k]] for k in range(3)]
    for k in range(3):
        u, v = p[(k + 1) % 3] - p[k], p[(k + 2) % 3] - p[k]
        x = np.cross(u, v)
        l = np.sqrt((x * x).sum(1))
        np.add.at(N, T[:, k], x * (np.arctan2(l, (u * v).sum(1)) / np.maximum(l, 1e-9))[:, None])
    W = np.zeros((len(D['Q']), 3))
    np.add.at(W, D['p'], N)
    for q in (N, W): q[np.abs(q).sum(1) < 1e-4] = 0, 0, 1  # 正反兩面抵銷時方向只剩捨入誤差，和解碼端約定一律朝 +Z
    return N, W[D['p']]


def oct_(N, m):
    s = np.abs(N).sum(1)
    s = np.where(s == 0, 1, s)
    x, y, z = (N / s[:, None]).T
    x, y = np.where(np.abs(x) < 1e-7, 0, x), np.where(np.abs(y) < 1e-7, 0, y)  # 對稱處的正負零兩邊算出來可能不同，會折到另一面
    w = z < 0
    ax = np.where(w, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x)
    ay = np.where(w, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y)
    return np.floor(np.stack([ax, ay], 1) * m + .5 + 1e-7).astype(np.int64)  # 規則的造型常剛好落在一半，加一點點，兩端才不會一個進位一個捨去


def unoct(q, m):
    x, y = q[:, 0] / m, q[:, 1] / m
    z = 1 - np.abs(x) - np.abs(y)
    t = np.maximum(-z, 0)
    n = np.stack([x + np.where(x >= 0, -t, t), y + np.where(y >= 0, -t, t), z], 1)
    return n / np.linalg.norm(n, axis=1, keepdims=True)


UP, ALT = np.array([0, 1, 0.]), np.array([.3, .1, -.9])


def frame(n, s, ax=None, sw=0):
    """arch.py 貼材質的兩種投影：世界座標（牆、地）與沿構件軸向（木樑、竹、茅草）。回傳 u、v 的梯度向量"""
    if ax is None:
        if abs(n[1]) > .72: return np.array([s, 0, 0.]), np.array([0, 0, -s])
        l = np.hypot(n[2], n[0]) + 1e-12
        return np.array([n[2] / l * s, 0, -n[0] / l * s]), np.array([0, -s, 0.])
    q = ax - n * (ax @ n)
    l = np.sqrt(q @ q)
    q = q / l if l > .25 else np.cross(n, ALT)
    b = np.cross(n, q)
    return (b * s, q * s) if sw else (q * s, b * s)


def planar_uv(D, P, F, L, A, tol=1.6):
    """建築的材質座標：每個平面塊挑一種投影，只有推不出來的才存差值。
    模式 0 世界投影無偏移、1 世界投影沿用偏移、2 沿軸向（沿用軸與偏移）、3 換新軸、4 推不出來（平行四邊形）"""
    same, n = D['same'].tolist(), len(P)
    root = [0] * n
    for i, j in enumerate(same): root[i] = i if j < 0 else root[j]
    groups = {}
    for i, r in enumerate(root): groups.setdefault(r, []).append(i)
    # 每種材質的縮放：由面積夠大的平面塊量出來
    G, sc = {}, {}
    for r, g in groups.items():
        p, uv = P[g], A[g] / 1024
        if len(g) < 3 or np.abs(F[g] - F[r]).max() > .02: continue
        q = p - p.mean(0)
        X, _, rk, sv = np.linalg.lstsq(q, uv - uv.mean(0), rcond=1e-2)
        if rk == 2 and np.abs(q @ X - (uv - uv.mean(0))).max() < .003:
            G[r] = X
            m = np.linalg.norm(X, axis=0)
            if m.min() > 0 and abs(m[0] / m[1] - 1) < .06: sc.setdefault(int(L[r]), []).append((np.ptp(p, axis=0).max(), m.mean()))
    sc = {l: float(np.median([m for _, m in sorted(v)[-max(3, len(v) // 3):]])) for l, v in sc.items()}
    for l in sc:  # 用合乎世界投影的平面塊做最小平方，把縮放修到夠準（差千分之一，五公尺外就偏掉）
        for w in (12, 4, 2):
            num = den = 0
            for r, g in groups.items():
                if L[r] != l: continue
                gu, gv = frame(F[r], sc[l])
                f = np.stack([P[g] @ gu, P[g] @ gv], 1)
                d, y = f - f.mean(0), A[g] / 1024
                y = y - y.mean(0)
                if np.abs(d - y).max() * 1024 < w: num += (d * y).sum(); den += (d * d).sum()
            if den > 0: sc[l] *= num / den
        if not sc[l] > 1e-4: continue  # 貼圖拉得極大，量不出縮放（下面整個略過）
        v = round(1 / sc[l], 2)
        if v and abs(1 / sc[l] - v) < 1.5e-3 / sc[l]: sc[l] = 1 / v  # 模型沒縮放時就是整齊的數字
        sc[l] = round(sc[l], 6)
    sc = {l: v for l, v in sc.items() if v > 1e-4}  # 貼圖拉得極大的材質量不出縮放，照原樣存
    R, mode, axes = np.zeros((n, 2), np.int64), bytearray(), []
    off, axis, U = {}, {}, A.copy()
    flo = lambda x: np.floor(x * 1024 + .5).astype(np.int64)
    order = sorted(groups)
    for r in order:
        g, l = groups[r], int(L[r])
        p, uv, best = P[g], A[g], None
        if l in sc:
            s = sc[l]
            for m in (0, 1, 2):
                if m == 2 and l not in axis: continue
                gu, gv = frame(F[r], s, *(axis[l] if m == 2 else ()))
                f = np.stack([p @ gu, p @ gv], 1)
                o = np.zeros(2) if m == 0 else off.get((l, m), np.zeros(2))
                d = uv[0] - flo(f[0] + o)
                if np.abs(d).max() <= tol: d = d * 0
                elif m == 0: continue
                o2 = o + d / 1024
                if np.abs(uv - flo(f + o2)).max() <= tol + .5:
                    c = np.abs(d).sum()
                    if best is None or c < best[0]: best = (c, m, d, o2, f)
                    if c == 0: break
            if best is None and r in G:
                for sw in (0, 1):
                    ax = G[r][:, sw]
                    k = np.linalg.norm(ax)
                    if not .5 < k / s < 2: continue
                    ax = np.round(ax / k * 32767) / 32767
                    gu, gv = frame(F[r], s, ax, sw)
                    f = np.stack([p @ gu, p @ gv], 1)
                    o = off.get((l, 2), np.zeros(2))
                    d = uv[0] - flo(f[0] + o)
                    o2 = o + d / 1024
                    if np.abs(uv - flo(f + o2)).max() <= tol + .5:
                        best = (0, 3, d, o2, f); axis[l] = (ax, sw); axes.append([*np.round(ax * 32767).astype(int).tolist(), sw]); break
        if best is None: mode.append(4); continue
        _, m, d, o, f = best
        mode.append(m)
        R[r] = d
        if m: off[l, min(m, 2)] = o
        U[g] = flo(f + o)
    return R, mode, axes, sc, U


unit = lambda N: N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
ERR = {}


def note(k, v): ERR[k] = max(ERR.get(k, 0), float(v))


class Unit:
    """一個資料檔：幾個網格共用標頭，同類串流排在一起讓 deflate 吃得到跨網格的重複"""
    KIND = 'yfgpnclkmubwx'  # 符號、遠點、鏈、位置、法線、色、材質層或遮罩、色盤、UV 模式、UV、骨頭組、權重、原樣

    def __init__(s, name): s.name, s.m, s.s, s.head = name, [], {k: bytearray() for k in Unit.KIND}, {}

    def raw(s, b):
        o = len(s.s['x'])
        s.s['x'] += b
        return [o, len(b)]

    def mesh(s, info, P, T, N, C, UV=None, SI=None, SW=None, step=1., nm=127, thr=1., cs=2, tol=3, anchor=255, ubit=0, smooth=True, W=127, wn=''):
        """info 寫進標頭；P 是整數座標（乘 step 為公尺）。nm 法線精度、thr 與幾何法線差幾度以內就不存、cs 頂點色量化、tol 色盤容許誤差"""
        X = [P, N, C] + [q for q in (UV, SI, SW) if q is not None]
        U, inv = np.unique(np.concatenate([x.reshape(len(P), -1) for x in X], 1), axis=0, return_inverse=True)
        inv = inv.ravel()
        _, w = np.unique(U[:, :3], axis=0, return_inverse=True)
        w = w.ravel()
        T = inv[T]
        t = w[T]
        ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        card = (np.arange(len(T)) // 2)[ok].tolist() if info['k'] == 'l' else None
        T = T[ok]
        k = np.cumsum([0] + [x.reshape(len(P), -1).shape[1] for x in X])
        X = [U[:, k[i]:k[i + 1]] for i in range(len(X))]
        D = traverse(X[0], T, card)
        V, a, b, c, sib = D['V'], D['a'], D['b'], D['c'], D['sib']
        X = [x[V] for x in X]
        n = len(V)
        prev = np.maximum(np.arange(n) - 1, 0)
        col = lambda m: m[:, None]
        e = dict(info, v=n, q=len(D['Q']), t=len(D['T']), s=step)
        s.s['y'] += D['sym']; s.s['f'] += varint(D['far']); s.s['g'] += varint(D['sfar'])
        e['y'] = len(D['sym'])
        # 位置：平行四邊形
        Q, pc = D['Q'], D['pc']
        pr = np.where(col(pc[:, 0] >= 0), Q[pc[:, 0]] + Q[pc[:, 1]] - Q[pc[:, 2]], np.r_[np.zeros((1, 3), np.int64), Q[:-1]])
        e['hp'], z = planes(Q - pr); s.s['p'] += z
        # 法線：和推出來的差不多就記 0（自己這側的幾何法線；平滑網格先照抄同位置的兄弟）、記 255 用另一種推法，否則存八面體座標差
        o = unit(X[1].astype(float))
        own, weld = map(unit, geonormal(D))
        cos = np.cos(np.radians(thr)); M = 2 * nm + 1; oq = oct_(o, nm)
        fin = np.zeros((n, 3)); q = np.zeros((n, 2), np.int64); r = np.zeros((n, 2), np.uint8)
        g1, g2 = (weld, own) if smooth else (own, weld)
        p1, sl, ol = oct_(g1, nm), sib.tolist(), oct_(g2, nm)
        for i in range(n):
            j = sl[i] if smooth else -1
            f, pq = (fin[j], q[j]) if j >= 0 else (g1[i], p1[i])
            if f @ o[i] >= cos: fin[i] = f; q[i] = pq; continue
            h, k = (g1[i], p1[i]) if j >= 0 else (g2[i], ol[i])
            if h @ o[i] >= cos: fin[i] = h; q[i] = k; r[i, 0] = 255; continue
            q[i] = oq[i]; r[i] = zz((oq[i] - pq + nm) % M - nm); fin[i] = unoct(oq[i:i + 1], nm)[0]
        e['nm'] = nm; s.s['n'] += r.T.tobytes()
        note(wn + '法線（度）', np.degrees(np.arccos(np.clip((fin * o).sum(1), -1, 1))).max())
        # 頂點色：只存變化最大的通道，其餘兩個由它推（同一種材質共用一組係數，做成色盤）
        K = X[2][:, :3]; ch = int(np.argmax(np.ptp(K, axis=0))) if n > 1 else 0; ot = [i for i in range(3) if i != ch]
        cm = int(np.ceil(255 / cs)); mq = np.minimum(np.round(K[:, ch] / cs).astype(np.int64), cm); mv = np.minimum(mq * cs, 255)
        sm = D['same']; src = np.where(sm >= 0, sm, np.where(b >= 0, b, prev))
        cand = {4: np.where(sm >= 0, mq[sm], np.where(b >= 0, mq[b], np.r_[0, mq[:-1]])), 0: np.where(b >= 0, mq[b], np.r_[0, mq[:-1]]), 1: np.where(b >= 0, (mq[a] + mq[b]) >> 1, np.r_[0, mq[:-1]])}
        cand.update({k + 2: np.where(sib >= 0, mq[sib], cand[k]) for k in (0, 1)})
        wrap = lambda r: zz((r + (cm + 1) // 2) % (cm + 1) - (cm + 1) // 2).astype(np.uint8).tobytes()
        k = min(cand, key=lambda k: est(wrap(mq - cand[k]))); s.s['c'] += wrap(mq - cand[k])
        best = None
        for model in (0, 1) if anchor < 0 else (0,):
            pal, code, err = s.palette(K, ch, ot, mv, src, anchor, tol, model)
            z = est(code) + len(pal) * 9
            if best is None or z < best[0]: best = (z, model, pal, code, err)
        _, model, e['pal'], code, err = best
        s.s['k'] += code; e['c'] = [ch, cs, k, anchor, model]; note(wn + '頂點色（/255）', max(err, np.abs(mv - K[:, ch]).max()))
        if X[2].shape[1] > 3: al = X[2][:, 3]; z = ((al - np.where(b >= 0, al[b], np.r_[0, al[:-1]])) & 255).astype(np.uint8).tobytes(); s.s['l'] += z; e['al'] = 1
        k = 3
        if UV is not None:
            u = X[3]; k = 4
            if info['k'] == 'a':
                R, mode, axes, e['us'], u = planar_uv(D, Q[D['p']] * step, own, X[2][:, 3], u)
                note(wn + 'UV（/1024）', np.abs(u - X[3]).max()); s.s['m'] += mode; e['um'] = len(mode)
                s.s['x'] += np.array(axes, '<i2').tobytes(); e['ua'] = len(axes)
                root, md = D['same'], np.zeros(n, np.int64); it = iter(mode)
                for i in range(n): md[i] = next(it) if root[i] < 0 else md[root[i]]
                pr = np.where(col((c >= 0) & (md == 4)), u[a] + u[b] - u[c], np.where(col(D['same'] >= 0), u[D['same']], np.r_[np.zeros((1, 2), np.int64), u[:-1]]))
                R = np.where(col(md == 4), u - pr, R)
            else:
                R = u - np.where(col(c >= 0), u[a] + u[b] - u[c], np.where(col(b >= 0), u[b], np.r_[np.zeros((1, 2), np.int64), u[:-1]]))
            e['hu'], z = planes(R); s.s['u'] += z; e['ub'] = ubit
        if SI is not None:
            # 骨頭：先指出用哪一組骨頭，再記前 n-1 個權重（最後一個由總和推得）
            I, w8 = X[k], X[k + 1]; sets, key, gid = [], {}, []; dn = np.zeros((n, int(I.max()) + 1), np.int64)
            wq = np.round(w8 * W / 255).astype(np.int64); wq[:, 0] += W - wq.sum(1); np.add.at(dn, (np.arange(n)[:, None], I), wq)
            for i in range(n):
                g = tuple(np.flatnonzero(dn[i]).tolist())
                if g not in key: key[g] = len(sets); sets.append(list(g))
                gid.append(key[g])
            assert max(map(len, sets)) <= 4; g = np.array(gid); assert len(sets) < 65000
            gs = np.where(np.arange(n) > 0, g[src], -1); z = np.where(g == gs, 0, g + 1); e['hb'] = int(z.max() > 255)
            s.s['b'] += ((z >> 8).astype(np.uint8).tobytes() if e['hb'] else b'') + (z & 255).astype(np.uint8).tobytes()
            r = []
            pr = np.where(col(c >= 0), np.clip(dn[a] + dn[b] - dn[c], 0, W), np.where(col(b >= 0), dn[b], 0))
            for i in np.flatnonzero(np.array([len(sets[q]) for q in gid]) > 1): r += [int(dn[i, q] - pr[i, q]) for q in sets[gid[i]][:-1]]
            r = zz(np.array(r, np.int64)); assert not len(r) or r.max() < 256; s.s['w'] += r.astype(np.uint8).tobytes(); e['bs'], e['W'], e['wl'] = sets, W, len(r)
        s.m.append(e)
        return e

    def palette(s, K, ch, ot, mv, src, anchor, tol, model):
        """其餘通道＝主通道的函式。model 0 直線（過 anchor）；1 環境遮蔽的指數曲線：線性色裡 g∝r^.95、b∝r^.85（kit.py 的 ao）"""
        E = (1, .95, .85); lin = lambda v: np.where(v <= 10.31475, v / 3294.6, ((v / 255 + .055) / 1.055)**2.4)
        rgb = lambda x: 255 * np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9)**(1 / 2.4) - .055)
        n = len(K); pal, fits, left = [], [], np.ones(n, bool); x = lin(np.maximum(mv, 1).astype(float))
        fn = lambda p: np.stack([anchor + p[i] * (mv - anchor) if model == 0 else rgb(p[i] * x**(E[ot[i]] / E[ch])) for i in (0, 1)], 1)
        for i in np.argsort(-np.abs(K[:, ch] - anchor), kind='stable').tolist():
            if not left[i] or len(pal) >= 250: continue
            if model: p = [float('%.4g' % (lin(max(K[i, k], .5)) / x[i]**(E[k] / E[ch]))) for k in ot]
            else: d = mv[i] - anchor; p = [round(float((K[i, k] - anchor) / d), 4) if d else 1. for k in ot]
            f = np.abs(np.clip(fn(p), 0, 255) - K[:, ot]).max(1); pal.append(p); fits.append(f); left &= f > tol
        F = np.stack(fits, 1); ok, bi, L_ = (F <= tol + 2).tolist(), F.argmin(1).tolist(), src.tolist(); code, id_ = bytearray(n), [0] * n
        for i in range(n):
            j = id_[L_[i]] if i else 0
            if ok[i][j]: id_[i] = j
            else: id_[i] = bi[i]; code[i] = bi[i] + 1
        return pal, code, F[np.arange(n), id_].max()

    def data(s):
        h = json.dumps(dict(s.head, m=s.m, s=[len(s.s[k]) for k in Unit.KIND]), separators=(',', ':'), ensure_ascii=False).encode()
        return struct.pack('<I', len(h)) + h + b''.join(bytes(s.s[k]) for k in Unit.KIND)


# ---------------------------------------------------------------- 輸出檔
class Pack:
    """一包輸出：檔名 → 內容。公開的一包、審閱用的另一包"""

    def __init__(s): s.files, s.sizes = {}, {}

    def write(s, name, ext, b, raw=0):
        f = f'{name}-{hashlib.sha1(b).hexdigest()[:8]}.{ext}'
        s.files[f] = b
        s.sizes[name] = (len(b), raw)
        return [f, len(b), raw]

    def save(s, out, man):
        """寫檔並清掉舊的；一個檔都沒有的話整個目錄拿掉"""
        if not s.files:
            if os.path.isdir(out): shutil.rmtree(out)
            return 0, ''
        os.makedirs(out, exist_ok=True)
        for f in os.listdir(out):
            if f not in s.files and f != 'manifest.js': os.remove(os.path.join(out, f))
        new = [f for f in s.files if not os.path.exists(os.path.join(out, f))]
        for f in new: open(os.path.join(out, f), 'wb').write(s.files[f])
        t = '// 由 blender/bundle.py 產生，不要手改。資料檔清單與不必等下載就要知道的資訊\nexport default ' + json.dumps(man, separators=(',', ':'), ensure_ascii=False) + ';\n'
        open(os.path.join(out, 'manifest.js'), 'w', encoding='utf8').write(t)
        return len(new), t


PUB, REV = Pack(), Pack()
SIZES, write = PUB.sizes, PUB.write


def squeeze(raw):
    """壓縮，結果以內容雜湊快取在暫存目錄（zopfli 慢，沒變的不必重壓）"""
    c = os.path.join(tempfile.gettempdir(), 'wulixue-bundle', hashlib.sha1(raw).hexdigest() + ('z' if _z else 'g'))
    if os.path.exists(c): return open(c, 'rb').read()
    b = deflate(raw)
    os.makedirs(os.path.dirname(c), exist_ok=True)
    open(c, 'wb').write(b)
    return b


QUEUE = []


def write_unit(u, to=PUB):
    """先排隊，最後平行壓縮再填進清單"""
    e = [None, 0, 0]
    QUEUE.append((e, *((u.name, u.data()) if isinstance(u, Unit) else u), to))
    return e


def flush():
    with mp.Pool(min(4, mp.cpu_count())) as pool: Z = pool.map(squeeze, [q[2] for q in QUEUE], chunksize=1)
    for (e, name, raw, to), b in zip(QUEUE, Z):
        if JS: b = b'// ' + name.encode() + b'\nexport default"' + base64.b64encode(b) + b'";\n'
        e[:] = to.write(name, EXT, b, len(raw))


def leak(man, names):
    """公開的一包不能出現審閱版才有的名稱：索引、檔名、資料檔標頭都查一遍"""
    bad = [f'檔名 {f}' for n in names for f in PUB.files if re.search(rf'(^|-){re.escape(n)}(_L)?([-.]|$)', f)]
    for w, b in [('索引', json.dumps(man, ensure_ascii=False).encode())] + [(q[1], q[2]) for q in QUEUE if q[3] is PUB]:
        bad += [f'{w} 裡有 {n}' for n in names if re.search(b'["\'\\s]' + re.escape(n).encode() + b'(_L)?["\'\\s]', b)]
    if bad: sys.exit('公開包裡出現了還沒審過的名稱，沒有寫檔：\n  ' + '\n  '.join(bad))


def img(b): return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_UNCHANGED)


def shrink(a, w, h):
    if a.ndim == 3 and a.shape[2] == 4:  # 透明邊緣先乘 alpha 再縮，和瀏覽器的縮圖一致
        k = a[..., 3:].astype(np.float32) / 255
        p = cv2.resize(np.concatenate([a[..., :3] * k, a[..., 3:].astype(np.float32)], 2), (w, h), interpolation=cv2.INTER_AREA)
        c = p[..., :3] / np.maximum(p[..., 3:] / 255, 1 / 255)
        return np.clip(np.concatenate([c, p[..., 3:]], 2) + .5, 0, 255).astype(np.uint8)
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


webp = lambda a, q: cv2.imencode('.webp', a, [cv2.IMWRITE_WEBP_QUALITY, q])[1].tobytes()


def nums(v):
    """巢狀數字陣列 → (形狀, 小數位, 整數)。深度 1 或 2、每列等長才處理"""
    if not isinstance(v, list) or not v: return None
    if isinstance(v[0], list):
        k = len(v[0])
        if any(not isinstance(q, list) or len(q) != k or any(isinstance(x, (list, dict, str)) for x in q) for q in v): return None
        f = [x for q in v for x in q]
    else:
        k = 0
        if any(isinstance(x, (list, dict, str)) for x in v): return None
        f = v
    if len(f) < 60: return None
    for d in range(4):
        q = [round(x * 10**d) for x in f]
        if all(i / 10**d == x for i, x in zip(q, f)): return k, d, np.array(q, np.int64)
    return None


def pack_world(W):
    """大串數字改成整數欄位（逐欄相鄰相減），小數位數記在標頭，解出來和原本逐位相同"""
    W = json.loads(json.dumps(W))
    cols, buf = [], bytearray()

    def walk(o, path, width):
        for k, v in list(o.items()):
            if isinstance(v, dict): walk(v, path + [k], width); continue
            q = nums(v)
            if not q: continue
            n, d, a = q
            m = n or width.get('.'.join(path + [k]), 1)
            wide = m if m > 24 else 0  # 很寬的整片存，和上一列相減；其餘逐欄
            a = a.reshape(-1, 1 if wide else m)
            w = wide or 1
            r = a - np.r_[np.zeros((w, a.shape[1]), np.int64), a[:-w]]
            if zz(r).max() > 65535: continue
            hi, b = planes(r)
            cols.append([path + [k], n, m, d, len(a), hi, wide])
            buf.extend(b)
            o[k] = 0

    walk(W, [], {'trees': 4, 'far.h': W['far']['seg'] + 1 if 'far' in W else 1})
    return W, cols, bytes(buf)


def preload():
    """index.html 的模組預載清單：從 js/boot.js 順著 import 找一遍，省掉一層一層下載的來回"""
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf8').read()
    a, b = '<!-- 預載清單：由 blender/bundle.py 產生 -->\n', '<!-- 預載清單結束 -->'
    if a not in s or b not in s: return
    seen, st = [], ['js/boot.js', 'js/worker-decode.js']
    while st:
        f = st.pop(0)
        if f in seen or not os.path.exists(os.path.join(ROOT, f)): continue
        seen.append(f)
        t = open(os.path.join(ROOT, f), encoding='utf8').read()
        # 動態載入的只跟 boot.js 那一個；其他的是審閱版才有的檔，公開版不能去抓
        for m in re.findall(r'''(?:from|import)\s*%s['"](\.{1,2}/[^'"]+\.js)['"]''' % (r'\(?\s*' if f == 'js/boot.js' else ''), t):
            q = os.path.normpath(os.path.join(os.path.dirname(f), m))
            if not re.match(r'assets/[^/]+\.js$', q): st.append(q)  # 原始資料檔不下載
    v = re.search(r'https://cdn\.jsdelivr\.net/npm/three@[^/]+/build/', s)[0]
    L = ''.join(f'<link rel="modulepreload" href="{v}{n}" crossorigin>\n' for n in ('three.module.min.js', 'three.core.min.js')) + ''.join(f'<link rel="modulepreload" href="{f}">\n' for f in seen)
    i, j = s.index(a) + len(a), s.index(b)
    if s[i:j] != L: open(p, 'w', encoding='utf8').write(s[:i] + L + s[j:]); print(f'index.html 預載清單更新：{len(seen)} 個模組')


def main():
    t0 = time.time()
    src = {f: read(f + '.js') for f in ('terrain', 'models', 'humans', 'fauna')}
    man = dict(v=VER, ext=EXT, first=FIRST_CAST, units={}, tex={})
    U = man['units']
    # 審閱用的一包：所有網格與最小的貼圖合成一個檔，一次抓完
    hold, rev, ru = held(), dict(v=VER, ext=EXT, units={}, env={}, humans=dict(meta={}), fauna=dict(meta={})), Unit('told')

    # ---- 地形：高度（二維梯度預測，無損）與世界資料
    W, _ = literal(src['terrain'], 'WORLD')
    N = W['n']
    h = dec(base64.b64decode(literal(src['terrain'], 'HEIGHT')), 0, N * N, 1, 2).reshape(N, N)
    Z = np.pad(h, ((1, 0), (1, 0)))
    r = (h - (Z[1:, :-1] + Z[:-1, 1:] - Z[:-1, :-1]) + 32768) % 65536 - 32768
    r[0, 0] = h[0, 0] if h[0, 0] < 32768 else h[0, 0] - 65536
    z = zz(r).astype(np.uint16)
    small, cols, nb = pack_world(W)
    hd = json.dumps(dict(world=small, cols=cols, n=N, s=[N * N * 2, len(nb)]), separators=(',', ':')).encode()
    U['terrain'] = write_unit(('terrain', struct.pack('<I', len(hd)) + hd + (z >> 8).astype(np.uint8).tobytes() + (z & 255).astype(np.uint8).tobytes() + nb))
    color = uri(literal(src['terrain'], 'COLOR'))
    mask = img(uri(literal(src['terrain'], 'MASK')))  # 撒草、放石頭都讀它的門檻值，差一點整片植物的位置就會變，所以一定要無損
    man['tex']['color'] = [write('color', 'webp', color), write('color-s', 'webp', webp(shrink(img(color), 1024, 1024), 86))]
    man['tex']['mask'] = [write('mask', 'webp', webp(mask, 101))]

    # ---- 建築、植物、器物
    ENV, b = literal(src['models'], 'ENV')
    items = {e['n']: (e, b, e['n'].removesuffix('_L') in hold['env']) for e in ENV['meta']}
    for f, (E, eb) in extra('env'):  # 和主檔重名時以它為準
        items.update({e['n']: (e, eb, True) for e in E['meta']})
        print(f'另外的來源檔 {f}：{len(E["meta"])} 個模型')
    for k in ('LEAVES', 'ARCH'):
        q = uri(literal(src['models'], k))
        a = img(q)
        man['tex'][k.lower()] = [write(k.lower(), 'webp', q)] + ([write('arch-s', 'webp', webp(shrink(a, a.shape[1] // 2, a.shape[0] // 2), 88))] if k == 'ARCH' else [])
    man['env'] = {}
    first, rest = Unit('env'), []
    for e, b, told in items.values():
        n, nm = e.get('v', 0), e['n']
        m = (rev if told else man)['env'][nm] = dict(p=e['p'], t=e['t'])
        if not n: continue
        bad = set(e) - set('n p t s v i op on oc oa ou oi'.split())
        assert not bad, f'模型 {nm} 有不認得的欄位 {bad}，請先教 bundle.py 怎麼打包'
        arc, leaf, low = 'oa' in e, 'ou' in e, nm.endswith('_L')
        P, T = i16(dec(b, e['op'], n, 3, 2)), dec(b, e['oi'], e['i'], 1, 2).reshape(-1, 3)
        C = dec(b, e['oc'], n, 4 if arc else 3, 1)
        uv = i16(dec(b, e['oa'], n, 2, 2)) if arc else dec(b, e['ou'], n, 2, 1) if leaf else None
        st = e['s']
        if low: P, st = np.round(P / 2).astype(np.int64), st * 2
        while st * 2**24 > 32767 and np.abs(P).max() < 16383: P, st = P * 2, st / 2
        fl = {} if st * 2**24 <= 32767 else dict(f=1)  # 大到放不下（超過 60 公尺）的改用浮點座標
        k = nm in FIRST or low or leaf or nm.endswith('boat') or not arc and n < 3000  # 種樹、停船在建場景時就要用到頂點
        u = ru if told else first if k else Unit('m-' + nm)
        q = u.mesh(dict(n=nm, k='a' if arc else 'l' if leaf else 'p', **fl), P, T, i8(dec(b, e['on'], n, 3, 1)), C, uv, step=st, nm=63, thr=3., cs=6 if low else 4, tol=5 if low else 4, anchor=-14, ubit=0, smooth=False, wn='建築')
        X = P * st
        lo, hi = X.min(0), X.max(0)
        m.update(u=u.name, a=int(arc), l=int(leaf), v=q['v'], i=q['t'] * 3, lo=[round(float(x), 4) for x in lo], hi=[round(float(x), 4) for x in hi], **(fl if arc else {}))
        if not k and not told: rest.append(u)
    # 小的合成一檔，大的各自一檔：哪一棟先看到就先抓哪一棟
    tiny = Unit('m-small')
    for u in sorted(rest, key=lambda u: -len(u.s['p'])):
        if len(u.s['p']) < 5000:
            tiny.m += u.m
            for k in Unit.KIND: tiny.s[k] += u.s[k]
            for e in u.m: man['env'][e['n']]['u'] = 'm-small'
        else: U[u.name] = write_unit(u)
    U['env'] = write_unit(first)
    if tiny.m: U['m-small'] = write_unit(tiny)

    # ---- 人物與動物：第二、三級精細度全部先載，最高級各自一檔（拓樸相同的動物放同一檔）
    thumbs = Unit('thumbs')
    for kind, name, low in (('humans', 'HUMANS', 'h-low'), ('fauna', 'FAUNA', 'f-low')):
        H, b = literal(src[kind], name)
        pubu, same = Unit(low), {}
        out = man[kind] = {k: v for k, v in H.items() if k not in ('meta', 'data')}
        out['meta'] = {}
        items = {n: (M, b, n in hold[kind], H['bones']) for n, M in H['meta'].items()}
        for f, (E, eb) in extra(kind):
            items.update({n: (M, eb, True, E['bones']) for n, M in E['meta'].items()})
            print(f'另外的來源檔 {f}：{len(E["meta"])} 個角色')
        for nm, (M, b, told, bones) in items.items():
            m = (rev[kind] if told else out)['meta'][nm] = {k: v for k, v in M.items() if k not in ('lod', 'face', 'tex', 'ftex', 's')}
            lowu, to = (ru, REV) if told else (pubu, PUB)
            if bones != H['bones']: m['bones'] = bones  # 兩份來源不是同一次產生的，骨頭表可能不同
            m['lod'] = []
            for li, e in enumerate(M['lod']):
                bad = set(e) - {'v', 'i', *SIZE}
                assert not bad, f'{nm} 有不認得的串流 {bad}，請先教 bundle.py 怎麼打包'
                n = e['v']
                A = {k: dec(b, e[k], n, *SIZE[k]) for k in SIZE if k != 'oi'}
                P, T = i16(A['op']), dec(b, e['oi'], e['i'], 1, 2).reshape(-1, 3)
                bits = (13, 12, 11)[min(li, 2)]
                mx = max(np.abs(P).max(), 1) * M['s']
                st = np.ceil(mx / ((1 << bits) - 1) * 2**24) / 2**24  # 每單位是 2^-24 公尺的整數倍，顯示卡端直接用整數座標
                P = np.round(P * M['s'] / st).astype(np.int64)
                note(f'{kind} LOD{li} 位置（公釐）', st * 500 * M['sc'])
                if li or told: u = lowu
                else:
                    g = hashlib.sha1(T.tobytes()).hexdigest()
                    u = same.setdefault(g, Unit(('h-' if kind == 'humans' else 'f-') + nm))
                ub = (12, 11, 10)[min(li, 2)]
                q = u.mesh(dict(n=nm, l=li, k='s'), P, T, i8(A['on']), A['oc'], np.round(A['ou'] * ((1 << ub) - 1) / 65535).astype(np.int64), A['os'], A['ow'], step=float(st),
                           nm=(127, 63, 63)[min(li, 2)], thr=(1., 2.5, 4.)[min(li, 2)], cs=(2, 3, 4)[min(li, 2)], tol=(3, 4, 6)[min(li, 2)], ubit=ub, W=(127, 63, 63)[min(li, 2)], wn=f'{kind} LOD{li} ')
                m['lod'].append([u.name, q['v'], q['t'] * 3])
            if 'face' in M:  # 五官貼片很小，原樣搬
                f = M['face']
                bad = set(f) - {'v', 'e', 'i', 'op', 'on', 'ou', 'oi'}
                assert not bad, f'{nm} 臉部有不認得的欄位 {bad}'
                k = {q: lowu.raw(b[f[q]:f[q] + f['v'] * s * w]) for q, (s, w) in SIZE.items() if q in f and q != 'oi'}
                k['oi'] = lowu.raw(b[f['oi']:f['oi'] + f['i'] * 2])
                lowu.head.setdefault('face', {})[nm] = dict(v=f['v'], e=f['e'], i=f['i'], s=M['s'], **k)
            # 平均色：連最小的貼圖都還沒到時先頂著。只算模型真的有貼到的地方
            e = M['lod'][0]
            uv, T = dec(b, e['ou'], e['v'], 2, 2) / 65535, dec(b, e['oi'], e['i'], 1, 2).reshape(-1, 3)
            mk = np.zeros((128, 128), np.uint8)
            for t in np.round(uv[T] * 127).astype(np.int32): cv2.fillConvexPoly(mk, t, 1)
            av = [int(round(float(v))) for v in cv2.mean(shrink(img(uri(M['tex'])), 128, 128)[..., :3], mk)[2::-1]]
            # 貼圖三級：原圖、一半、四分之一（最小的全部合成一檔先載）
            for t in ('tex', 'ftex'):
                if t not in M: continue
                q = uri(M[t])
                a = img(q)
                hh, ww = a.shape[:2]
                fn = ('h-' if kind == 'humans' else 'f-') + nm + ('-face' if t == 'ftex' else '')
                m[t] = [to.write(fn, 'webp', q), to.write(fn + '-s', 'webp', webp(shrink(a, ww // 2, hh // 2), 88 if kind == 'humans' else 74))]  # 毛皮的筆觸很碎，品質高只會變大
                m['th' if t == 'tex' else 'fth'] = (ru if told else thumbs).raw(webp(shrink(a, ww // 4, hh // 4), 84))
            m['av'] = av
        for u in same.values(): U[u.name] = write_unit(u)
        U[low] = write_unit(pubu)
    U['thumbs'] = write_unit(thumbs)
    ru.head['raw'] = 1  # 最小的貼圖也在裡面，解碼時要留著（建築用的串流要排在前面，所以模型一定先打包）
    if ru.m: rev['units']['told'] = write_unit(ru, REV)
    leak(man, sorted(set().union(*hold.values(), rev['env'], rev['humans']['meta'], rev['fauna']['meta'])))
    flush()

    # ---- 寫檔
    new, s = PUB.save(OUT, man)
    if OUT == os.path.join(ROOT, 'assets/pack'): preload()
    tot = sum(map(len, PUB.files.values()))
    print(f'{len(PUB.files)} 個檔（{new} 個有變），共 {tot / 1e6:.2f} MB，清單 {len(s) / 1e3:.0f} KB（gzip {len(zlib.compress(s.encode(), 9)) / 1e3:.0f} KB），{time.time() - t0:.0f} 秒')
    new, t = REV.save(TOLD, rev)
    tx = [sum(m[k][i][1] for q in ('humans', 'fauna') for m in rev[q]['meta'].values() for k in ('tex', 'ftex') if k in m) for i in (1, 0)]
    print(f'審閱用的另一包 {os.path.relpath(TOLD, ROOT)}：模型 {len([n for n in rev["env"] if not n.endswith("_L")])} 件、角色 {len(rev["humans"]["meta"]) + len(rev["fauna"]["meta"])} 位，資料 {rev["units"]["told"][1] / 1e3:.0f} KB，貼圖手機 {tx[0] / 1e3:.0f} KB／桌機 {tx[1] / 1e3:.0f} KB。公開版不要附這個目錄' if t else '沒有審閱用的模型，不產生 assets/told')
    miss = [n for k in hold for n in sorted(hold[k]) if n not in (rev['env'] if k == 'env' else rev[k]['meta'])]
    if miss: print('  told.txt 列了但還沒有來源的：' + '、'.join(miss))
    g = lambda n: SIZES[n][0] / 1e6
    un = sum(v[1] for v in U.values()) / 1e6
    tx = [[k + t for k in [f'{a}-{n}' for a, H in (('h', 'humans'), ('f', 'fauna')) for n, m in man[H]['meta'].items()] + [f'h-{n}-face' for n, m in man['humans']['meta'].items() if 'ftex' in m]] for t in ('', '-s')]
    com = un + g('mask') + g('leaves') + len(zlib.compress(s.encode(), 9)) / 1e6
    boot = lambda t, a, c: sum(U[k][1] for k in ('terrain', 'env', 'h-low', 'f-low', 'thumbs', 'h-hero', 'h-' + FIRST_CAST[0])) / 1e6 + g(c) + g('mask') + g('leaves') + g(a) + sum(g(k + t) for k in ('h-hero', 'h-hero-face', 'h-' + FIRST_CAST[0], 'h-' + FIRST_CAST[0] + '-face'))
    tex = lambda i: sum((man['humans' if q[0] == 'h' else 'fauna']['meta'][q[2:].removesuffix('-s').removesuffix('-face')]['ftex' if '-face' in q else 'tex'][i][1]) for q in tx[i]) / 1e6
    print(f'手機：進遊戲前 {boot("-s", "arch-s", "color-s"):.2f} MB，全部 {com + g("color-s") + g("arch-s") + tex(1):.2f} MB；桌機精緻：進遊戲前 {boot("", "arch", "color"):.2f} MB，全部 {com + g("color") + g("arch") + tex(0):.2f} MB（只算資料檔，程式另計約 0.5 MB）')
    for k, v in sorted(SIZES.items(), key=lambda q: -q[1][0])[:int(opt('--top', 14))]: print(f'  {v[0] / 1e3:7.1f} KB  {k}')
    print('量化誤差上限：' + '，'.join(f'{k} {v:.2f}' for k, v in ERR.items()))
    chk = os.path.join(HERE, 'bundle_check.mjs')
    if '--no-check' not in ARG and shutil.which('node') and os.path.exists(chk): sys.exit(subprocess.call(['node', chk, OUT]))


if __name__ == '__main__': main()
