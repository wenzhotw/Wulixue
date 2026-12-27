# 體型與骨架：關節位置、身體的符號距離場（給布料碰撞與露出來的手腳用）
import numpy as np, math
from scipy.interpolate import PchipInterpolator
from form import *
AL = .42; ARM_IN = .30
# sw 肩寬、ch 胸厚、wa 腰、be 肚子、hi 臀、bu 胸部、li 手腳粗細、hk 頭的大小
PHYS = dict(sw=1.12, ch=1., wa=1., be=0., hi=1., bu=0., li=1., hk=1., neck=1.)
def joints(b):
    J = {}; sh = .114 * b['sw']
    for s, S in ((1, 'L'), (-1, 'R')):
        S0 = A([s * sh, .004, 1.172]); d1 = A([s * math.sin(AL), 0, -math.cos(AL)]); E = S0 + d1 * .205; d2 = nz(A([s * .35, -.17, -.90])); W = E + d2 * .185
        J['sh' + S], J['el' + S], J['wr' + S], J['d1' + S], J['d2' + S] = S0, E, W, d1, d2; J['hp' + S] = A([s * .074, .002, .80]); J['kn' + S] = A([s * .077, -.008, .425]); J['an' + S] = A([s * .080, .012, .075])
    J['neck'] = A([0, .004, 1.285]); J['HC'] = A([0, -.010, 1.290 + .122 * b['hk']]); return J
class Torso:
    """軀幹：沿高度的橢圓截面，前後深度不同"""
    def __init__(s, b):
        sw, ch, wa, be, hi, bu = b['sw'], b['ch'], b['wa'], b['be'], b['hi'], b['bu']; q = (sw + 1) / 2
        K = A([(1.275, .043, .043, .046), (1.250, .056, .049, .060), (1.225, .082 * q, .058 * ch, .076), (1.195, .110 * sw, .074 * ch, .090), (1.150, .124 * sw, .092 * ch + .010 * bu, .100 * ch), (1.095, .128 * q, .102 * ch + .026 * bu + .012 * be, .099 * ch),
             (1.045, .122 * q + .010 * be, .096 * ch + .012 * bu + .045 * be, .091 * ch), (.985, .110 * wa + .030 * be, .088 * wa + .075 * be, .082 * wa), (.930, .111 * wa + .038 * be, .086 * wa + .082 * be, .083 * wa + .006 * be), (.875, .127 * hi + .034 * be, .090 * hi + .066 * be, .098 * hi), (.820, .137 * hi + .020 * be, .088 * hi + .036 * be, .108 * hi), (.760, .134 * hi, .078 * hi, .098 * hi), (.70, .11, .06, .07)])
        z = K[:, 0]; s.z0, s.z1 = z[-1], z[0]; zz = np.linspace(z[-1], z[0], 200); I = [PchipInterpolator(z[::-1], K[::-1, i])(zz) for i in (1, 2, 3)]; s.zz = zz; s.t = I
    def rx(s, z): return np.interp(z, s.zz, s.t[0])
    def rf(s, z): return np.interp(z, s.zz, s.t[1])
    def rb(s, z): return np.interp(z, s.zz, s.t[2])
    def sdf(s, p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; a = s.rx(z); b = np.where(y < 0, s.rf(z), s.rb(z)); q = np.sqrt((x / a) ** 2 + (y / b) ** 2 + 1e-9); d = (q - 1) * np.minimum(a, b); return np.maximum(d, np.maximum(z - s.z1, s.z0 - z) * .8)
    def at(s, th, z, o=0.): return np.stack([np.sin(th) * (s.rx(z) + o), -np.cos(th) * (np.where(np.cos(th) > 0, s.rf(z), s.rb(z)) + o), z + 0 * th], -1)
def limbs(b, J, arms=True):
    li = b['li']; L = []
    for S in 'LR':
        s = 1 if S == 'L' else -1; h, k, a = J['hp' + S], J['kn' + S], J['an' + S]
        L += [(a + A([0, .020, -.040]), a + A([.012 * s, -.098, -.046]), .038, .031)]
        L += [(h + A([0, .002, 0]), h * .45 + k * .55 + A([0, -.004, 0]), .083 * b['hi'], .066 * li), (h * .45 + k * .55 + A([0, -.004, 0]), k, .066 * li, .050 * li), (k + A([0, .004, 0]), k * .62 + a * .38 + A([0, .016, 0]), .047 * li, .050 * li), (k * .62 + a * .38 + A([0, .016, 0]), a + A([0, .004, .02]), .050 * li, .031 * li)]
    return L
def arm_caps(b, J, t=1., flex=0.):
    """t=0 手平舉，t=1 放下；回傳錐形膠囊 (8 欄)"""
    li = b['li']; R = []
    for s, S in ((1, 'L'), (-1, 'R')):
        ph = (1 - t) * (math.pi / 2 - .03) + t * AL; d1 = A([s * math.sin(ph), 0, -math.cos(ph)]); d2 = nz(d1 * (1 - t) + J['d2' + S] * t); d2 = nz(d2 * math.cos(flex) + A([0, -1., 0]) * math.sin(flex)) if flex else d2; S0 = J['sh' + S]; E = S0 + d1 * .205; W = E + d2 * .185; H = W + d2 * .085
        R += [(*S0, *(S0 + d1 * .10), .049 * li, .044 * li), (*(S0 + d1 * .10), *E, .044 * li, .037 * li), (*E, *W, .038 * li, .026 * li), (*W, *H, .027, .030)]
    return A(R)
def body_sdf(b, J, arms=True, legs=True):
    T_ = Torso(b); L = limbs(b, J) if legs else []; C = arm_caps(b, J) if arms else []; nk = b['neck']
    def f(p):
        d = smin(T_.sdf(p), cone(p, (0, .010, 1.20), (0, .000, 1.33), .046 * nk, .042 * nk), .035); q = None
        for a, e, ra, rb in L: c = cone(p, a, e, ra, rb); q = c if q is None else smin(q, c, .02)
        if q is not None: d = smin(d, q, .05)
        q = None
        for c in C: e = cone(p, c[:3], c[3:6], c[6], c[7]); q = e if q is None else smin(q, e, .02)
        return smin(d, q, .05) if q is not None else d
    return f
