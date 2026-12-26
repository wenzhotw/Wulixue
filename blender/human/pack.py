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
    LS,J=pickle.load(open(f'/tmp/c_{k}.pkl','rb')); lod=[]; s=max(float(np.abs(L['V']).max()) for L in LS)/32767; z4=lambda U:np.zeros((len(U),1),int)
    for L in LS:
        V,F,N,C,W=[L[q] for q in 'VFNCW']; P=cv(V); T=np.array([[f[0],f[i],f[i+1]] for f in F for i in range(1,len(f)-1)])
        c=np.where(C<=.0031308,C*12.92,1.055*np.maximum(C,1e-9)**(1/2.4)-.055); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); wq=np.round(w4*255).astype(int); wq[:,0]+=255-wq.sum(1)
        M=[np.round(cv(m)/s).astype(int) for m in L.get('M',[])]
        ar=np.concatenate([np.round(P/s).astype(int),np.round(cv(N)*127).astype(int),np.round(np.clip(c,0,1)*255).astype(int),i4,wq,*M],1); U,inv=np.unique(ar,axis=0,return_inverse=True); T=inv.ravel()[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; assert len(U)<65536
        e=dict(v=len(U),i=int(T.size),op=wr(np.c_[U[:,:3],z4(U)].astype('<i2')),on=wr(np.c_[U[:,3:6],z4(U)].astype('i1')),oc=wr(np.c_[U[:,6:9],z4(U)+255].astype('u1')),os=wr(U[:,9:13].astype('u1')),ow=wr(U[:,13:17].astype('u1')),oi=wr(T.astype('<u2')))
        if M:       # 表情只存有動到的頂點
            e['m']=[]
            for j in range(len(M)): D=U[:,17+j*3:20+j*3]; q=np.where(np.abs(D).max(1)*s>.0004)[0]; e['m'].append([len(q),wr(q.astype('<u2')),wr(D[q].astype('<i2'))])
        lod.append(e)
    mir=lambda a:cv(np.array(a,float)).round(4).tolist()
    pv=dict(hip=[0,0,.80],torso=[0,.005,.90],head=J['neck'],queue=J['qb'],armL=J['shl'],armR=J['shr'],foreL=J['ell'],foreR=J['elr'],legL=J['hpl'],legR=J['hpr'],shinL=J['knl'],shinR=J['knr'])
    meta[k]=dict(s=s,p=[mir(pv[b]) for b in BONES],lod=lod); print(k,[(e['v'],e['i']//3) for e in lod],[m[0] for m in lod[0]['m']])
open(sys.argv[1],'w').write(out+'export const HUMANS={bones:'+json.dumps(BONES)+',meta:'+json.dumps(meta,separators=(',',':'))+',data:"'+base64.b64encode(bytes(buf)).decode()+'"};\n'); print('MB',len(buf)*4/3/1e6)
