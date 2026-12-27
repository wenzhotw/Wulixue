# 產生全部人物並打包成 assets/humans.js；另存 Blender 檔方便手動修
# 用法：python3 pack.py ../../assets/humans.js [名字,名字] [--blend out.blend]
import sys,json,base64,numpy as np,cv2,io,pickle,os,multiprocessing as mp
from geo import *
import importlib.util as _iu; _s=_iu.spec_from_file_location('squeeze',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','squeeze.py')); _m=_iu.module_from_spec(_s); _s.loader.exec_module(_m); enc_=_m.enc
def ao(ch,rays=40):
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    V=[];F=[];o=0
    for p in ch.parts: V.append(p['P']); F.append(p['T']+o); o+=len(p['P'])
    V=np.concatenate(V);F=np.concatenate(F); t=BVHTree.FromPolygons(V.tolist(),F.tolist()); g=(1+5**.5)/2; i=np.arange(rays); z=1-(i+.5)/rays; r=np.sqrt(1-z*z); D=np.stack([r*np.cos(2*np.pi*i/g),r*np.sin(2*np.pi*i/g),z],1); cw=z/z.sum(); res=[]
    for p in ch.parts:
        out=np.zeros(len(p['P']))
        for k,(q,n) in enumerate(zip(p['P'],p['N'])):
            a=np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0]); a/=np.linalg.norm(a)+1e-9; b=np.cross(n,a); W=D@np.stack([a,b,n]); O=Vector(q+n*.004); s=0.
            for w,c in zip(W,cw):
                h=t.ray_cast(O,Vector(w),.20)
                if h[0] is not None: s+=c*(1-h[3]/.20)**.7
            out[k]=s
        p['AO']=np.clip(out*p['ao'],0,1)
def make(k):
    import folk,paint; from cast import CAST
    c,p=CAST[k]; L=[]
    for lod,q in enumerate((.80,.50,.30)): ch=folk.build(c,q,lod); ao(ch,40 if lod==0 else 24); L.append(ch)
    im,f=paint.paint(L[0],p)
    for ch in L: ch.__dict__={q:v for q,v in ch.__dict__.items() if q in('parts','J','c','face')}
    return k,L,im,f
cvt=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
def main():
    from cast import CAST
    out=sys.argv[1]; names=sys.argv[2].split(',') if len(sys.argv)>2 and not sys.argv[2].startswith('-') else list(CAST); cache='/tmp/folk'; os.makedirs(cache,exist_ok=True)
    with mp.Pool(2) as pool:
        for r in pool.imap(make,names): pickle.dump(r,open(f'{cache}/{r[0]}.pkl','wb'))
    buf=bytearray(); meta={}
    def wr(a):
        o=len(buf); buf.extend(enc_(a)); return o
    enc=lambda im,q:'data:image/webp;base64,'+base64.b64encode(cv2.imencode('.webp',im,[cv2.IMWRITE_WEBP_QUALITY,q])[1].tobytes()).decode()
    for k in CAST:
        if not os.path.exists(f'{cache}/{k}.pkl'): continue
        k,Ls,im,f=pickle.load(open(f'{cache}/{k}.pkl','rb')); c=Ls[0].c; J=Ls[0].J; lod=[]; s=max(float(np.abs(p['P']).max()) for ch in Ls for p in ch.parts)/32767; z4=lambda n:np.zeros((n,1),int); dy=CAST[k][1].get('dyed')
        for ch in Ls:
            cat=lambda q:np.concatenate([p[q] for p in ch.parts]); P=cvt(cat('P'));N=cvt(cat('N'));UV=cat('UV');W=cat('W');MK=cat('MK');a=cat('AO'); o=0;T=[]
            for p in ch.parts: T.append(p['T']+o); o+=len(p['P'])
            T=np.concatenate(T); t=np.stack([1-a*.72,1-a*.80,1-a*.62],1); t=np.where(MK[:,None]>.9,np.stack([1-a*.42,1-a*.72,1-a*.70],1),t)
            if dy: g=(MK>.9)&(P[:,1]<.95)&(P[:,1]>.5); q=ss(.87,.79,P[:,1])*g; t=t*(1-q[:,None])+t*A([.36,.52,.95])*q[:,None]
            i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); wq=np.round(w4*255).astype(int); wq[:,0]+=255-wq.sum(1)
            ar=np.concatenate([np.round(P/s).astype(int),np.round(N*127).astype(int),np.round(np.clip(UV,0,1)*65535).astype(int),np.round(np.clip(t,0,1)*255).astype(int),np.round(MK*255).astype(int)[:,None],i4,wq],1); U,inv=np.unique(ar,axis=0,return_inverse=True); T=inv.ravel()[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
            used=np.unique(T); m=np.zeros(len(U),int); m[used]=np.arange(len(used)); T=m[T]; U=U[used]; od={}; [od.setdefault(int(i),len(od)) for i in T.ravel()]; m=np.zeros(len(U),int); 
            for a_,b_ in od.items(): m[a_]=b_
            T=m[T]; U=U[list(od)]; assert len(U)<65536
            lod.append(dict(v=len(U),i=int(T.size),op=wr(U[:,:3].astype('<i2')),on=wr(U[:,3:6].astype('i1')),ou=wr(U[:,6:8].astype('<u2')),oc=wr(U[:,8:12].astype('u1')),os=wr(U[:,12:16].astype('u1')),ow=wr(U[:,16:20].astype('u1')),oi=wr(T.ravel().astype('<u2'))))
        F=Ls[0].face; nk=cvt(J['neck']); P=np.concatenate([q['P'] for q in F]); T=np.concatenate([F[0]['T'],F[1]['T']+len(F[0]['P'])]); Q=cvt(P)-nk
        fc=dict(v=len(P),e=len(F[0]['P']),i=int(T.size),op=wr(np.round(Q/s).astype('<i2')),on=wr(np.round(cvt(np.concatenate([q['N'] for q in F]))*127).astype('i1')),ou=wr(np.round(np.clip(np.concatenate([q['UV'] for q in F]),0,1)*65535).astype('<u2')),oi=wr(T.ravel().astype('<u2')))
        pv=dict(hip=[0,0,.80],torso=[0,.005,.90],head=J['neck'],queue=J['queue'],armL=J['shL'],armR=J['shR'],foreL=J['elL'],foreR=J['elR'],legL=J['hpL'],legR=J['hpR'],shinL=J['knL'],shinR=J['knR']); hand=cvt(J['wrR']+J['d2R']*.060)
        b8=lambda x:np.round(np.clip(x,0,1)*255).astype(np.uint8); sz=1024 if k.startswith('hero') else 768; t=cv2.resize(b8(im),(sz,sz),interpolation=cv2.INTER_AREA) if sz<1024 else b8(im); fz=(1024,640) if k.startswith('hero') else (768,480); ft=cv2.resize(b8(f),fz,interpolation=cv2.INTER_AREA)
        meta[k]=dict(s=s,sc=c['scale'],a=ARMIN,p=[cvt(A(pv[b],float)).round(4).tolist() for b in BONES],hand=hand.round(4).tolist(),lod=lod,face=fc,tex=enc(t[...,::-1],84),ftex=enc(ft[...,[2,1,0,3]],90)); cv2.imwrite(f'{cache}/{k}.png',b8(im)[...,::-1]); cv2.imwrite(f'{cache}/{k}_f.png',b8(f)[...,[2,1,0,3]])
        print(k,[(e['v'],e['i']//3) for e in lod],'貼圖KB',len(meta[k]['tex'])*3//4096,len(meta[k]['ftex'])*3//4096)
    open(out,'w').write('// 由 blender/folk 產生的蒙皮人物，不要手改。造型與貼圖皆為本專案原創。\nexport const HUMANS={bones:'+json.dumps(BONES)+',meta:'+json.dumps(meta,separators=(',',':'))+',data:"'+base64.b64encode(bytes(buf)).decode()+'"};\n'); print('MB',round(os.path.getsize(out)/1e6,2))
from folk import ARM_IN as ARMIN
if __name__=='__main__': main()
