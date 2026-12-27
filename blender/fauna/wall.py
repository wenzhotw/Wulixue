# 多隻並排：python3 wall.py 輸出.jpg 欄數 寬x高 偏航,俯仰,倍率,對準[,級];… 名單 [fly]
from assemble import *
import pickle

if __name__ == '__main__':
    out, cols, wh, vs, names = sys.argv[1:6]
    W, H = map(int, wh.split('x'))
    im = []
    for n in names.split(','):
        m = pickle.load(open(f'{CACHE}/{n}.pkl', 'rb'))
        if 'fly' in sys.argv[6:]:
            m = posed(m, FLY)
        for v in vs.split(';'):
            q = v.split(',')
            im += shots(m, [(float(q[0]), float(q[1]), float(q[2]), q[3], int(q[4]) if len(q) > 4 else 0)], W, H)
    c = int(cols)
    while len(im) % c:
        im.append(np.ones_like(im[0]) * 0.5)
    im = np.vstack([np.hstack(im[i : i + c]) for i in range(0, len(im), c)])
    cv2.imwrite(out, (im[..., ::-1] * 255).round().astype(np.uint8), [1, 91])
