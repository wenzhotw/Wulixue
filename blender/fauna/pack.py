# python3 pack.py ../../assets/fauna.js — 動物打包
import sys,json,base64,os,numpy as np,cv2,multiprocessing as mp,pickle
import beast; from beast import *
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','folk'))
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from squeeze import enc
cvt=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
def ao(ch,size,rays):
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    V=[];F=[];o=0
    for p in ch.parts: V.append(p['P']); F.append(p['T']+o); o+=len(p['P'])
    t=BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(F).tolist()); g=(1+5**.5)/2; i=np.arange(rays); z=1-(i+.5)/rays; r=np.sqrt(1-z*z); D=np.stack([r*np.cos(2*np.pi*i/g),r*np.sin(2*np.pi*i/g),z],1); cw=z/z.sum(); R=size*.16
    for p in ch.parts:
        out=np.zeros(len(p['P']))
        for k,(q,n) in enumerate(zip(p['P'],p['N'])):
            a=np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0]); a/=np.linalg.norm(a)+1e-9; b=np.cross(n,a); W=D@np.stack([a,b,n]); O=Vector(q+n*size*.004); s=0.
            for w,c in zip(W,cw):
                h=t.ray_cast(O,Vector(w),R)
                if h[0] is not None: s+=c*(1-h[3]/R)**.7
            out[k]=s+.16*np.clip(-n[2],0,1)
        p['AO']=np.clip(out*p['ao'],0,1)
def make(n):
    L=[]
    for lod,k in enumerate((.95,.55,.30)): b=beast.build(n,k,lod); ao(b.ch,b.size,28 if lod==0 else 18); L.append((b.ch.parts,b.piv,b.scale)); im=beast.bake(b) if lod==0 else im
    return n,L,im
def main():
    names=list(SP); os.makedirs('/tmp/fauna',exist_ok=True); only=sys.argv[2].split(',') if len(sys.argv)>2 else names
    with mp.Pool(2) as pool:
        for r in pool.imap(make,only): pickle.dump(r,open(f'/tmp/fauna/{r[0]}.pkl','wb'))
    buf=bytearray(); meta={}
    def wr(a):
        o=len(buf); buf.extend(enc(a)); return o
    for n in names:
        _,Ls,im=pickle.load(open(f'/tmp/fauna/{n}.pkl','rb')); s=max(float(np.abs(p['P']).max()) for L in Ls for p in L[0])/32767; lod=[]; z4=lambda k:np.zeros((k,1),int)
        for parts,_,_ in Ls:
            cat=lambda q:np.concatenate([p[q] for p in parts]); P,N,UV,W,a=cvt(cat('P')),cvt(cat('N')),cat('UV'),cat('W'),cat('AO'); o=0;T=[]
            for p in parts: T.append(p['T']+o); o+=len(p['P'])
            T=np.concatenate(T); t=np.stack([1-a*.66,1-a*.74,1-a*.62],1); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); wq=np.round(w4*255).astype(int); wq[:,0]+=255-wq.sum(1); MK=np.concatenate([np.full(len(p['P']),1. if p['tag']=='mem' else 0.) for p in parts])
            ar=np.concatenate([np.round(P/s).astype(int),np.round(np.nan_to_num(N)*127).astype(int),np.round(np.clip(UV,0,1)*65535).astype(int),np.round(np.clip(t,0,1)*255).astype(int),np.round(MK*255).astype(int)[:,None],i4,wq],1); U,inv=np.unique(ar,axis=0,return_inverse=True); T=inv.ravel()[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; od={}; [od.setdefault(int(i),len(od)) for i in T.ravel()]; m=np.zeros(len(U),int); m[list(od)]=list(od.values()); T=m[T]; U=U[list(od)]; assert len(U)<65536
            k=len(U); lod.append(dict(v=k,i=int(T.size),op=wr(U[:,:3].astype('<i2')),on=wr(U[:,3:6].astype('i1')),ou=wr(U[:,6:8].astype('<u2')),oc=wr(U[:,8:12].astype('u1')),os=wr(U[:,12:16].astype('u1')),ow=wr(U[:,16:20].astype('u1')),oi=wr(T.ravel().astype('<u2'))))
        t=cv2.resize((np.clip(im,0,1)*255).round().astype(np.uint8)[...,::-1],(512,512),interpolation=cv2.INTER_AREA); cv2.imwrite(f'/tmp/fauna/{n}.png',t); e=cv2.imencode('.webp',t,[cv2.IMWRITE_WEBP_QUALITY,82])[1].tobytes(); allp=np.concatenate([p['P'] for p in Ls[0][0]]); meta[n]=dict(s=s,sc=Ls[0][2],h=round(float(allp[:,2].max()),3),len=round(float(np.ptp(np.concatenate([q['P'] for q in Ls[0][0] if q['tag'] in('fur','scale')])[:,1])),3),p=[cvt(A(Ls[0][1][b],float)).round(4).tolist() for b in geo.BONES],lod=lod,tex='data:image/webp;base64,'+base64.b64encode(e).decode()); print(n,[(q['v'],q['i']//3) for q in lod],len(e)//1024,'KB')
    par={'bodyG':None,'body':'bodyG','neck':'body','head':'neck','tail':'body','tail2':'tail','wingL':'body','wingR':'body'}; [par.update({f'leg{q}{s}':'bodyG',f'mid{q}{s}':f'leg{q}{s}',f'foot{q}{s}':f'mid{q}{s}'}) for q in 'FB' for s in 'LR']
    open(sys.argv[1],'w').write('// 由 blender/fauna 產生的動物，依真實物種比例建模，不要手改\nexport const FAUNA={bones:'+json.dumps(geo.BONES)+',par:'+json.dumps(par)+',meta:'+json.dumps(meta,separators=(',',':'))+',data:"'+base64.b64encode(bytes(buf)).decode()+'"};\n'); print('MB',round(os.path.getsize(sys.argv[1])/1e6,2))
if __name__=='__main__': main()
