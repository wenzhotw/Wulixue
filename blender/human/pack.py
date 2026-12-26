# 把人物打包成遊戲用的資料：int16 座標、int8 法線、uint8 色、4 骨權重
import numpy as np, pickle, base64, json, sys
from person import BONES
from cast import CAST
out='// 由 blender/human 產生的蒙皮人物。人體基礎模型來自 MakeHuman／MPFB（CC0）。\n'; meta={}; buf=bytearray()
def wr(a):
    while len(buf)%4: buf.append(0)
    o=len(buf); buf.extend(a.tobytes()); return o
cv=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
for k in CAST:
    (V,F,N,C,W),J=pickle.load(open(f'/tmp/c_{k}.pkl','rb')); P=cv(V); s=float(np.abs(P).max())/32767; T=np.array([[f[0],f[i],f[i+1]] for f in F for i in range(1,len(f)-1)])
    c=np.where(C<=.0031308,C*12.92,1.055*np.maximum(C,1e-9)**(1/2.4)-.055); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); wq=np.round(w4*255).astype(int); wq[:,0]+=255-wq.sum(1); n=len(V)
    ar=np.concatenate([np.round(P/s).astype(int),np.round(N@np.array([[1,0,0],[0,0,-1],[0,1,0]])*127).astype(int),np.round(np.clip(c,0,1)*255).astype(int),i4,wq],1); U,inv=np.unique(ar,axis=0,return_inverse=True); T=inv.ravel()[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; n=len(U); z=np.zeros((n,1),int)
    mir=lambda a:cv(np.array(a,float)).round(4).tolist()
    pv=dict(hip=[0,0,.80],torso=[0,.005,.90],head=J['neck'],queue=J['qb'],armL=J['shl'],armR=J['shr'],foreL=J['ell'],foreR=J['elr'],legL=J['hpl'],legR=J['hpr'],shinL=J['knl'],shinR=J['knr'])
    meta[k]=dict(v=n,i=int(T.size),s=s,op=wr(np.c_[U[:,:3],z].astype('<i2')),on=wr(np.c_[U[:,3:6],z].astype('i1')),oc=wr(np.c_[U[:,6:9],z+255].astype('u1')),os=wr(U[:,9:13].astype('u1')),ow=wr(U[:,13:17].astype('u1')),oi=wr(T.astype('<u2')),p=[mir(pv[b]) for b in BONES]); assert n<65536; print(k,n,len(T))
open(sys.argv[1],'w').write(out+'export const HUMANS={bones:'+json.dumps(BONES)+',meta:'+json.dumps(meta,separators=(',',':'))+',data:"'+base64.b64encode(bytes(buf)).decode()+'"};\n'); print('MB',len(buf)*4/3/1e6)
