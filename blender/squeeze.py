# 頂點資料的無損整理：各分量分開、相鄰相減、zigzag、高低位元組分平面，讓 gzip 壓得更小（js/core.js 的 dec 還原）
import numpy as np
def enc(a):
    a=np.asarray(a); a=a.reshape(len(a),-1); b=a.dtype.itemsize; out=[]
    for c in range(a.shape[1]):
        x=a[:,c].astype(np.int64); d=np.diff(np.r_[0,x]); m=1<<(8*b); d=(d+m//2)%m-m//2; z=((d<<1)^(d>>63))%m
        if b==2: out+=[(z>>8).astype(np.uint8),(z&255).astype(np.uint8)]
        else: out.append(z.astype(np.uint8))
    return np.concatenate(out).tobytes() if out else b''
def first_use(T,U):
    """頂點改成三角形第一次用到的順序：GPU 快取與壓縮都受益"""
    f=np.ravel(T); _,i=np.unique(f,return_index=True); o=f[np.sort(i)]; m=np.zeros(len(U),np.int64); m[o]=np.arange(len(o)); return m[f],U[o]
