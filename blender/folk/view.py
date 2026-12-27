# 開發用的小算圖器：不開瀏覽器就能看模型。明暗公式照 js/human.js，結果和遊戲接近
import numpy as np, math, cv2
from numba import njit

@njit(cache=True, fastmath=True)
def _raster(S, T, W, H, zb, ti, ba):
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, z0 = S[a]; x1, y1, z1 = S[b]; x2, y2, z2 = S[c]
        if z0 <= 0 or z1 <= 0 or z2 <= 0: continue
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9: continue
        X0 = max(0, int(math.floor(min(x0, x1, x2)))); X1 = min(W - 1, int(math.ceil(max(x0, x1, x2))))
        Y0 = max(0, int(math.floor(min(y0, y1, y2)))); Y1 = min(H - 1, int(math.ceil(max(y0, y1, y2))))
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                px = x + .5; py = y + .5
                w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d
                w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d
                w0 = 1 - w1 - w2
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                iz = w0 / z0 + w1 / z1 + w2 / z2
                if iz > zb[y, x]:
                    zb[y, x] = iz; ti[y, x] = t
                    ba[y, x, 0] = w0 / z0 / iz; ba[y, x, 1] = w1 / z1 / iz; ba[y, x, 2] = w2 / z2 / iz

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)

def camera(yaw, h, d, fov, W, H, py=0., x=0.):
    """和 m1_view.js 相同的取景；模型座標 x 右、y 後、z 上"""
    f = A3([math.sin(yaw), -math.cos(yaw), 0]); r = A3([math.cos(yaw), math.sin(yaw), 0])
    eye = f * d + r * x + A3([0, 0, h + py]); tgt = r * x + A3([0, 0, h])
    n = tgt - eye; n /= np.linalg.norm(n); rt = np.cross(n, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, n)
    s = H / 2 / math.tan(math.radians(fov) / 2)
    return eye, rt, up, n, s
A3 = lambda x: np.array(x, float)

def shade(col, N, V, mk, rimk=.42, back=None):
    L = A3([-3, -5, 5]); L /= np.linalg.norm(L); sun = lin(A3([255, 233, 194]) / 255) * 2.35; sky = lin(A3([194, 216, 236]) / 255) * 1.55; gr = lin(A3([143, 144, 104]) / 255) * 1.55
    dl = N @ L; sk = ss(.75, .95, mk); hr = ss(.35, .48, mk) * (1 - sk); k = ss(-.05, .17, dl); bb = k * (1 - k) * 4; sh = A3([.30, .31, .42]) * (1 - sk[:, None]) + A3([.50, .33, .31]) * sk[:, None]
    hv = L + V; hv /= np.linalg.norm(hv, axis=1, keepdims=True); sp = np.maximum((N * hv).sum(1), 0) ** 22 * hr * .35
    ir = sh * (1 - k[:, None]) + (.92 + .10 * ss(.45, .95, dl))[:, None] * k[:, None] + A3([.10, .015, -.01]) * (bb * (.35 + sk))[:, None] + sp[:, None]
    hem = (N[:, 2] * .5 + .5)[:, None]; irr = ir * sun + sky * hem + gr * (1 - hem); c = col * irr / math.pi
    rim = (1 - np.maximum((N * V).sum(1), 0)) ** 2.6 * rimk; c = c + col * rim[:, None]; c = c if back is None else np.where(back[:, None], c * .4, c)
    l = c @ A3([.3, .59, .11]); c = l[:, None] * .12 + c * .88; g = ss(.15, .7, l)[:, None]; c = np.clip(c * A3([.97, 1., 1.05]) * (1 - g) + c * A3([1.035, 1.01, .95]) * g, 0, 1)
    return c
def render(mesh, yaw=0, h=.84, d=8., f=13.4, W=370, H=820, py=.15, x=0., aa=2, bg=(.662, .737, .651), flat=None, double=True, small=True):
    """mesh: P,N,T 必備；C 頂點色(線性乘數)、UV+tex(sRGB 0..1)、MK 遮罩可有可無"""
    W2, H2 = W * aa, H * aa; eye, rt, up, n, s = camera(yaw, h, d, f, W2, H2, py, x)
    P = np.asarray(mesh['P'], float); q = P - eye; z = q @ n; S = np.stack([W2 / 2 + s * (q @ rt) / z, H2 / 2 - s * (q @ up) / z, z], 1)
    T = np.asarray(mesh['T'], np.int64); zb = np.zeros((H2, W2)); ti = -np.ones((H2, W2), np.int64); ba = np.zeros((H2, W2, 3)); _raster(S, T, W2, H2, zb, ti, ba)
    m = ti >= 0; tt = T[ti[m]]; b = ba[m]; lerp3 = lambda a: (np.asarray(a, float)[tt] * b[..., None]).sum(1)
    N = lerp3(mesh['N']); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; pp = lerp3(P); V = eye - pp; V /= np.linalg.norm(V, axis=1, keepdims=True)
    fn = np.cross(P[tt[:, 1]] - P[tt[:, 0]], P[tt[:, 2]] - P[tt[:, 0]]); back = (fn * V).sum(1) < 0; N = np.where(back[:, None], -N, N)
    col = lin(np.tile(A3(flat if flat is not None else (.80, .74, .64)), (len(N), 1)))
    if 'tex' in mesh:
        t = mesh['tex']; uv = lerp3(mesh['UV']); hh, ww = t.shape[:2]; mx = (uv[:, 0] * ww - .5).astype(np.float32); my = (uv[:, 1] * hh - .5).astype(np.float32)
        col = np.concatenate([lin(cv2.remap(t.astype(np.float32), mx[i:i + 30000, None], my[i:i + 30000, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0].reshape(-1, 3)) for i in range(0, len(mx), 30000)])
    if 'C' in mesh: col = col * lerp3(mesh['C'])
    mk = lerp3(np.asarray(mesh['MK'], float)[:, None])[:, 0] if 'MK' in mesh else np.zeros(len(N))
    c = shade(col, N, V, mk, .42, back)
    im = np.tile(A3(bg), (H2, W2, 1)); im[m] = srgb(c)
    if not small: return im, zb
    im = cv2.resize(im.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA); return im
def render_dec(mesh, dec, sheet, yaw=0, h=.84, d=8., f=13.4, W=370, H=820, py=.15, x=0., aa=2, **k):
    """主體之上再疊五官貼片（帶透明度）"""
    base = render(mesh, yaw, h, d, f, W, H, py, x, aa, small=False, **k); W2, H2 = W * aa, H * aa; eye, rt, up, n, s = camera(yaw, h, d, f, W2, H2, py, x); zb = base[1]; im = base[0]; L = A3([-3, -5, 5]); L /= np.linalg.norm(L)
    for m in dec:
        q = m['P'] - eye; z = q @ n; S = np.stack([W2 / 2 + s * (q @ rt) / z, H2 / 2 - s * (q @ up) / z, z - .0025], 1); T = m['T'].astype(np.int64); zz = zb.copy(); ti = -np.ones((H2, W2), np.int64); ba = np.zeros((H2, W2, 3)); _raster(S, T, W2, H2, zz, ti, ba); g = ti >= 0
        if not g.any(): continue
        tt = T[ti[g]]; b = ba[g]; l3 = lambda a: (np.asarray(a, float)[tt] * b[..., None]).sum(1); N = l3(m['N']); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; uv = l3(m['UV']); hh, ww = sheet.shape[:2]; mx = (uv[:, 0] * ww - .5).astype(np.float32); my = (uv[:, 1] * hh - .5).astype(np.float32); V = eye - l3(m['P']); V /= np.linalg.norm(V, axis=1, keepdims=True); ok = (N * V).sum(1) > 0
        c4 = np.concatenate([cv2.remap(sheet.astype(np.float32), mx[i:i + 30000, None], my[i:i + 30000, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0].reshape(-1, 4) for i in range(0, len(mx), 30000)]); c = shade(lin(c4[:, :3]), N, V, np.ones(len(N)), 0.); al = (c4[:, 3] * ok)[:, None]; im[g] = im[g] * (1 - al) + srgb(c) * al
    return cv2.resize(im.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
def save(path, ims, cols=None):
    cols = cols or len(ims); rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]; w = max(r.shape[1] for r in rows); rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows]
    cv2.imwrite(path, (np.clip(np.vstack(rows), 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
def merge(ms):
    o = 0; out = {k: [] for k in ('P', 'N', 'T')}
    for m in ms: out['P'].append(m['P']); out['N'].append(m['N']); out['T'].append(np.asarray(m['T']) + o); o += len(m['P'])
    return {k: np.concatenate(v) for k, v in out.items()}
def vnormals(P, T):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P); [np.add.at(N, T[:, i], n) for i in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
