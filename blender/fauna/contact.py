# 量落腳點給 js/fauna.js 的 SOLE 表用：python3 contact.py [名單]。模型的腳或尾巴改過就重跑一次，把印出來的貼回去
# 每隻腳相對於踝的四個點 [高, 前後]（公尺，前為正）：趾尖、腳跟，以及掌往前、往後整個翻過去時最低的地方；
# 最後是尾巴末端相對於第二節的 [高, 前後] 與粗細。鳥只有前兩個點
import pickle, sys
from sculpt import *

QUAD = 'jingqiang sika suodu mengli yohuan shexiang dog jiali zhangwu macaque buffalo pig'.split()
BIRD = 'lanxin zixiao pheasant egret rooster hen'.split()


def low(P, a):
    """掌往前轉 a 之後最低的那一點"""
    return P[(P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a)).argmin()]


for n in sys.argv[1].split(',') if len(sys.argv) > 1 else QUAD + BIRD:
    m = pickle.load(open(f'{CACHE}/{n}.pkl', 'rb'))
    l = m['lods'][0]
    P, W, pv = np.c_[l['P'][:, 2], -l['P'][:, 1]], l['W'], {k: A([v[2], -v[1]]) for k, v in m['piv'].items()}
    o = []
    for b in ('footFL', 'footBL') if n in QUAD else ('footFL',):
        Q = P[W[:, BI[b]] > 0.6] - pv[b]
        for a in (0.45, -0.35, 1.4, -1.4) if n in QUAD else (0.45, -0.35):
            o += [*low(Q, a)]
    s = f"  {n}: [{', '.join(f'{x:.3f}' for x in o)}"
    if n in QUAD:
        i = W[:, BI['tail2']] > 0.6
        i = i if i.any() else W[:, BI['tail']] > 0.6
        Q = l['P'][i] * [1, -1, 1]
        d = np.linalg.norm(P[i] - pv['tail2'], axis=1)
        tip = P[i][d.argmax()] - pv['tail2']
        # 粗細：尾末三成的點離尾軸多遠
        ax = tip / np.linalg.norm(tip)
        e = P[i] - pv['tail2']
        t = e @ ax
        r = np.abs(e[:, 0] * ax[1] - e[:, 1] * ax[0])
        s += f", {tip[0]:.3f}, {tip[1]:.3f}, {np.percentile(r, 90):.3f}"
    print(s + '],')
