# 重看建好的模型：python3 look.py 名稱 輸出.jpg [欄數] 偏航,俯仰,倍率,對準[,級] …
import pickle, sys
from assemble import *

if __name__ == '__main__':
    m = pickle.load(open(f'{CACHE}/{sys.argv[1]}.pkl', 'rb'))
    v = []
    for a in sys.argv[4:]:
        q = a.split(',')
        v.append((float(q[0]), float(q[1]), float(q[2]), q[3], int(q[4]) if len(q) > 4 else 0))
    sheet(m, sys.argv[2], int(sys.argv[3]), lst=v)
