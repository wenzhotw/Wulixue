# 骨架與蒙皮權重：依位置與版型座標決定每個點跟哪幾根骨頭走
import numpy as np, math
from form import *
from mesh import BONES, NB, BI, one
def pivots(J):
    P = dict(hip=[0, 0, .80], torso=[0, .005, .90], chest=[0, .0, 1.06], head=J['neck'], queue=J.get('queue', [0, .10, 1.36]), tail=J.get('tail', [0, .13, 1.14]), skF=[0, -.05, .84], skB=[0, .06, .84])
    for S in 'LR': P.update({'arm' + S: J['sh' + S], 'fore' + S: J['el' + S], 'hand' + S: J['wr' + S], 'leg' + S: J['hp' + S], 'shin' + S: J['kn' + S], 'foot' + S: J['an' + S], 'cuf' + S: J['el' + S] * .35 + J['wr' + S] * .65, 'fgr' + S: J.get('kn1' + S, J['wr' + S]), 'tip' + S: J.get('kn2' + S, J['wr' + S]), 'thm' + S: J.get('tb' + S, J['wr' + S]), 'idx' + S: J.get('ix1' + S, J['wr' + S]), 'idt' + S: J.get('ix2' + S, J['wr' + S])})
    return P
def shoulder(P, J): return ss(-.040, .060, (np.abs(P[:, 0]) - J['shL'][0] + .012) * .78 + (P[:, 2] - 1.172) * .62)
def put(W, b, w): W[:, BI[b]] += w
def upper(P, J, arm):
    """arm：0..1 有多屬於手臂；其餘歸軀幹、腰"""
    n = len(P); W = np.zeros((n, NB)); x, z = P[:, 0], P[:, 2]
    for s, S in ((1, 'L'), (-1, 'R')): f = ss(-.036, .036, (P - J['el' + S]) @ nz(J['d1' + S] + J['d2' + S])); w = arm * (x * s > 0); put(W, 'arm' + S, w * (1 - f)); put(W, 'fore' + S, w * f)
    r = 1 - arm; lo = 1 - ss(.86, .97, z); up = r * (1 - lo); ch = up * ss(.98, 1.07, z) * (1 - ss(1.14, 1.23, z)) * .8; put(W, 'chest', ch); put(W, 'torso', up - ch); put(W, 'hip', r * lo); return W
def hang(W, P, J, k=1., hem=.62, robe=False):
    """腰以下的衣襬：從胯骨分給大腿與前後襬骨"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; h = W[:, BI['hip']].copy(); t = 1 - ss(max(hem - .02, .30) if robe else .715, .83 if robe else .885, z); t = t * k; q = ss(-.075, .075, x); fr = ss(.05, -.06, y); W[:, BI['hip']] = h * (1 - t); a = h * t
    sk = .62 if robe else .45; put(W, 'skF', a * sk * fr); put(W, 'skB', a * sk * (1 - fr)); r = a * (1 - sk); kn = (1 - ss(.32, .52, z)) * .5
    for S, m in (('L', q), ('R', 1 - q)): put(W, 'leg' + S, r * m * (1 - kn)); put(W, 'shin' + S, r * m * kn)
    return W
def coat(P, X, Y, W_, J, hem, robe, wide=0., Xe=None, A0=None):
    """上衣：肩頭看位置、腋下看版型，兩者合起來；寬袖口分給袖口骨。
    給了袖襱深 A0，袖襱以下的衣身就不跟手臂走（不然手一抬，衣襬會被拉起來）；袖子那一側維持連續，縫線才不會裂開"""
    P = P.reshape(-1, 3); ax = np.abs(np.ravel(X)); a = shoulder(P, J) * ss(1.02, 1.10, P[:, 2]); b = ss(W_ - .075, W_ + .065, ax)
    if A0 is not None: y = np.broadcast_to(np.ravel(Y), ax.shape); b = b * (1 - ss(A0 - .035, A0 + .055, y) * np.where(y <= A0 + 1e-6, 1 - ss(W_, W_ + .05, ax), 1.))
    arm = 1 - (1 - a) * (1 - b); W = hang(upper(P, J, arm), P, J, hem=hem, robe=robe)
    if wide and Xe:
        for s, S in ((1, 'L'), (-1, 'R')): f = W[:, BI['fore' + S]].copy(); c = ss(Xe - .15, Xe - .01, ax) * wide * f; W[:, BI['fore' + S]] = f - c; put(W, 'cuf' + S, c)
    return W
def leg(P, J, foot=True):
    P = P.reshape(-1, 3); n = len(P); W = np.zeros((n, NB)); z = P[:, 2]; up = ss(.70, .86, z); kn = 1 - ss(.385, .465, z); ft = (1 - ss(.055, .105, z)) if foot else 0 * z; mid = ss(.54, .64, z); L = np.where(P[:, 0] > 0, 1., 0.) * (1 - mid) + ss(-.045, .045, P[:, 0]) * mid; put(W, 'hip', up)
    for S, m in (('L', L), ('R', 1 - L)): put(W, 'leg' + S, (1 - up) * (1 - kn) * m); put(W, 'shin' + S, (1 - up) * kn * (1 - ft) * m); put(W, 'foot' + S, (1 - up) * kn * ft * m)
    return W
def armskin(P, J, S):
    P = P.reshape(-1, 3); n = len(P); W = np.zeros((n, NB)); d = nz(J['d1' + S] + J['d2' + S]); f = ss(-.034, .034, (P - J['el' + S]) @ d); h = ss(-.022, .016, (P - J['wr' + S]) @ J['d2' + S]); al = (P - J['sh' + S]) @ J['d1' + S]; k = np.maximum(shoulder(P, J), ss(.02, .10, al)); put(W, 'torso', 1 - k); put(W, 'arm' + S, k * (1 - f)); put(W, 'fore' + S, k * f * (1 - h)); put(W, 'hand' + S, k * f * h); return W
def necks(P): P = P.reshape(-1, 3); W = np.zeros((len(P), NB)); t = ss(1.262, 1.318, P[:, 2]); put(W, 'torso', 1 - t); put(W, 'head', t); return W
def torsoskin(J): return lambda P: hang(upper(P, J, shoulder(P, J) * ss(1.02, 1.10, P[:, 2])), P, J, k=.6)
