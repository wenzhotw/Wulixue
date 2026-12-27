# 動物：依真實比例的縱剖面放樣，一隻一個蒙皮模型。長度單位公尺，頭朝 -y
import sys,os,math,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','folk'))
import geo
geo.BONES=['bodyG','body','neck','head','tail','tail2']+[f'{q}{s}{k}' for q in('leg','mid','foot') for s in 'FB' for k in 'LR']+['wingL','wingR']; geo.BI={n:i for i,n in enumerate(geo.BONES)}
from geo import *
import cv2
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
NB=len(geo.BONES); BI=geo.BI
def one(b):
    w=np.zeros(NB)
    for k,v in ({b:1} if isinstance(b,str) else b).items(): w[BI[k]]=v
    return w
geo.one=one
h2=lambda h:A([int(h[i:i+2],16)/255 for i in(1,3,5)])
_g=[gaussian_filter(np.random.default_rng(i).standard_normal((48,48,48)).astype(np.float32),1.2,mode='wrap') for i in range(3)]; _g=[g/g.std() for g in _g]
def n3(P,f,i=0): q=np.moveaxis(P*f,-1,0); return map_coordinates(_g[i],q.reshape(3,-1)%48,order=1,mode='grid-wrap').reshape(P.shape[:-1])
mix=lambda a,b,t:a+(b-a)*np.clip(t,0,1)[...,None]
class Beast:
    def __init__(s,k,lod): s.k=k; s.lod=lod; s.ch=Ch(k,lod); s.piv={}; s.jobs=[]; s.LG=[]; s.marks=[]; s.mouth=None; s.later=[]; s.trunk=None; s.X=0; s.Y=0; s.H=0
    def rect(s,w,h):   # 貼圖上找一塊（512 寬，逐列排）
        if s.X+w+6>512: s.X=0; s.Y+=s.H+6; s.H=0
        r=(s.X+3,s.Y+3,s.X+3+w,s.Y+3+h); s.X+=w+6; s.H=max(s.H,h); return r
    def surf(s,fn,nu,nv,W,col,wh=(96,64),ml=2,ao=1.,closed=True,vs=None,mu=5,mv=2,seam=None,tag='fur',**k):
        r=s.rect(*wh); n=len(s.ch.parts); s.jobs.append((fn,r,col)); s.ch.surf(fn,nu,nv,tuple(q*2 for q in r),W,mk=.0,minlod=ml,ao=ao,closed=closed,vs=vs,mu=mu,mv=mv,tag=tag,**k)
        return s.ch.parts[-1] if len(s.ch.parts)>n else None
    def loft(s,ST,W,col,nu=26,nv=30,wh=(250,250),e=1.,main=True,**k):
        """ST: [y,z,半寬,上半高,下半高]，由尾到頭；截面垂直於中心線"""
        ST=A(ST,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ST[:,:2],axis=0),axis=1))]; d/=d[-1]; I=[PchipInterpolator(d,ST[:,i]) for i in range(5)]
        def raw(U,V):
            v=np.clip(V,0,1); th=2*np.pi*(U-.5); y,z=I[0](v),I[1](v); ty=I[0](np.clip(v+.012,0,1))-I[0](np.clip(v-.012,0,1)); tz=I[1](np.clip(v+.012,0,1))-I[1](np.clip(v-.012,0,1)); L=np.hypot(ty,tz)+1e-9; uy,uz=tz/L,-ty/L; c=np.cos(th); sn=np.sin(th); r=np.where(c>0,I[3](v),I[4](v)); x=np.sign(sn)*np.abs(sn)**e*I[2](v); q=np.sign(c)*np.abs(c)**e*r; return np.stack([x,y+uy*q,z+uz*q],-1)
        def fn(U,V):
            p=raw(U,V)
            if not s.LG or not main: return p
            h=2e-3; v=np.clip(V,h,1-h); n=nz(np.cross(raw(U+h,v)-raw(U-h,v),raw(U,v+h)-raw(U,v-h))); c=np.stack([0*v,I[0](v),I[1](v)],-1); n=n*np.where(((p-c)*n).sum(-1)<0,-1,1)[...,None]; return s.union(p,n,lambda q:np.min([l(q) for l in s.LG],0))
        def cl(P,U,V):
            c=col(P,U,V)
            if s.mouth and main:
                y1,an,w=s.mouth; a=np.abs(2*np.pi*(U-.5)); y=P[...,1]; y0=ST[-1,0]; t=np.clip((y-y0)/(y1-y0),0,1); c=mix(c,c*0+h2('#2a1a16'),np.exp(-((a-an-.22*t*t)/(w*(1+.6*(1-t))))**2)*ss(1.,.80,(y-y0)/(y1-y0))*.8)
            for C,r,rc in s.marks: c=mix(c,c*0+rc,ss(1.50,1.16,np.linalg.norm(P-C,axis=-1)/r))
            return c
        yy=np.linspace(0,1,400); Y=I[0](yy); fn.at=lambda v:(float(I[0](v)),float(I[1](v))); fn.v=lambda y:float(yy[np.argmin(np.abs(Y-y))]); fn.raw=raw
        def nrm_(u,v): h=2e-3; g=lambda a,b_:raw(A([[a]]),A([[b_]]))[0,0]; p=g(u,v); n=nz(np.cross(g(u+h,v)-g(u-h,v),g(u,v+h)-g(u,v-h))); c=A([0,*fn.at(v)]); return p,(n if n@(p-c)>0 else -n)
        fn.pn=nrm_; s.fn=fn
        if main:
            m=np.argsort(Y); s.size=np.ptp(ST[:,0]); s.k=s.size*.055
            def tr(P): y=P[...,1]; q=[np.interp(y,Y[m],I[i](yy)[m]) for i in(1,2,3,4)]; dz=P[...,2]-q[0]; h=np.where(dz>0,q[2],q[3])+1e-5; r=np.hypot(P[...,0]/(q[1]+1e-5),dz/h)+1e-6; R=np.hypot(P[...,0],dz); return np.where(r<1e-3,-np.minimum(q[1],h),R*(1-1/r))+np.maximum(0,np.maximum(y-Y.max(),Y.min()-y))
            def ca(P): y=P[...,1]; v=np.interp(y,Y[m],yy[m]); z,w,t,q=[np.interp(y,Y[m],I[i](yy)[m]) for i in(1,2,3,4)]; dz=P[...,2]-z; return cl(P,.5+np.arctan2(P[...,0]/w,dz/np.where(dz>0,t,q))/(2*np.pi),v)
            s.trunk,s.coatAt=tr,ca
        s.later.append(lambda:s.surf(fn,nu,nv,W,cl,wh,**k)); return fn
    def union(s,p,n,sd):
        h=np.zeros(p.shape[:-1]); k=s.k
        for _ in range(7): d=sd(p+n*h[...,None]); q=np.clip(.5+.5*(d-h)/k,0,1); h=np.clip(h-(d+(h-d)*q-k*q*(1-q)),0,k*1.7)
        return p+n*h[...,None]
    def blob(s,c,r,E,k,W,col,nu,nv,wh,**kw):
        c=A(c,float); r=A(r,float); E=[(A(a,float),A(b_,float)) for a,b_ in E]
        def sd(p): return np.min([(lambda q:np.linalg.norm(p-a,axis=-1)*(1-1/(np.linalg.norm(q,axis=-1)+1e-6)))((p-a)/b_) for a,b_ in E],0)
        def fn(U,V):
            d=np.stack([np.sin(2*np.pi*U)*np.sin(np.pi*V),-np.cos(2*np.pi*U)*np.sin(np.pi*V),np.cos(np.pi*V)],-1); k0=s.__dict__.get('k',0); s.k=k; p=s.union(c+d*r,nz(d/r),sd); s.k=k0; return p
        def cl(P,U,V):
            im=col(P,U,V)
            for C,r_,rc in s.marks: im=mix(im,im*0+rc,ss(1.50,1.16,np.linalg.norm(P-C,axis=-1)/r_))
            return im
        def at(d): d=nz(A(d,float)); g=lambda u,v:fn(A([[u]]),A([[v]]))[0,0]; u=(math.atan2(d[0],-d[1])/(2*np.pi))%1; v=math.acos(d[2])/np.pi; h=2e-3; p=g(u,v); n=nz(np.cross(g(u+h,v)-g(u-h,v),g(u,v+h)-g(u,v-h))); return p,(n if n@d>0 else -n)
        fn.at=at; s.later.append(lambda:s.surf(fn,nu,nv,W,cl,wh,**kw)); return fn
    def eyeon(s,y,u,r,iris,pupil='round',sink=.42,W='head',rim='#1d1512',tilt=(0,0,0)):
        v=s.fn.v(y)
        for sx in(1,-1): p,n=s.fn.pn(.5+sx*u,v); n=nz(n+A(tilt)*[sx,1,1]); C=p-n*r*sink; s.marks.append((C,r,h2(rim))); s.eye1(C,r,n,iris,pupil,W,sx)
    def earon(s,y,u,h,w,col,inner,out=(.75,-.65,.1),up=(.6,.4,.8),**k): p,n=s.fn.pn(.5+u,s.fn.v(y)); ear(s,p-n*h*.06,out,up,h,w,col,inner,**k)
    def limb(s,P,R,W,col,nu=10,nv=14,wh=(60,110),**k):
        """P 關節點、R 每點(側向, 前後)半徑"""
        P,R=A(P,float),A(R,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; d/=d[-1]; C=[PchipInterpolator(d,P[:,i]) for i in range(3)]; Q=[PchipInterpolator(d,R[:,i]) for i in range(2)]
        def fn(U,V):
            v=np.clip(V,0,1); p=np.stack([c(v) for c in C],-1); t=nz(np.stack([c(np.clip(v+.02,0,1))-c(np.clip(v-.02,0,1)) for c in C],-1)); a=nz(np.broadcast_to(A([1.,0,0]),t.shape)-t*t[...,:1]); b=np.cross(t,a); th=2*np.pi*U; return p+a*(np.cos(th)*Q[0](v))[...,None]+b*(np.sin(th)*Q[1](v))[...,None]
        def fu(U,V):
            p=fn(U,V)
            if s.trunk is None: return p
            v=np.clip(V,0,1); c=np.stack([c_(v) for c_ in C],-1); return s.union(p,nz(p-c),s.trunk)
        s.surf(fu,nu,nv,W,col,wh,**k); return fu
    def ball(s,c,r,W,col,nu=10,nv=7,wh=(30,24),rot=None,ml=1,**k):
        c=A(c,float); r=(r,)*3 if np.ndim(r)==0 else r
        def fn(U,V): q=np.stack([np.sin(2*np.pi*U)*np.sin(np.pi*V)*r[0],-np.cos(2*np.pi*U)*np.sin(np.pi*V)*r[1],np.cos(np.pi*V)*r[2]],-1); return c+(q@rot.T if rot is not None else q)
        return s.surf(fn,nu,nv,W,col,wh,ml=ml,**k)
    def eye(s,c,r,out,iris,pupil='round',W='head'):
        for sx in(1,-1): s.eye1(A(c)*[sx,1,1],r,nz(A(out,float)*[sx,1,1]),iris,pupil,W,sx)
    def eye1(s,C,r,o,iris,pupil,W,sx):
        """黑亮的眼：虹膜、瞳孔、上方高光"""
        I=h2(iris); up=nz(A([0,0,1.])-o*o[2]); si=np.cross(o,up)
        def col(P,U,V):
            d=nz(P-C); a=np.arccos(np.clip(d@o,-1,1)); x,z=d@si,d@up; im=np.tile(h2('#1a1414'),(*a.shape,1)); im=mix(im,im*0+I,ss(1.10,1.02,a)); im=mix(im,im*0+I*.5,ss(.62,1.02,a)*(a<1.05)); im=mix(im,im*0+np.minimum(I*1.35,1),ss(.0,-.75,z)*(a<1.0)*.6); p=a if pupil=='round' else np.hypot(x*1.9,z*.62)*1.15 if pupil=='v' else np.hypot(x*.62,z*1.9)*1.15; im=mix(im,im*0+A([.05,.035,.04]),ss(.68,.60,p)); im=im*(1-.45*ss(.35,.75,z))[...,None]; h=np.hypot(x*sx*1.-.24,z-.36); return mix(im,im*0+1.,ss(.23,.16,h)+.6*ss(.12,.07,np.hypot(x*sx+.28,z+.34)))
        s.ball(C,(r,r,r),W,col,12,8,(64,48),ml=1,ao=.10,tag='eye')
    def pivots(s,**k): s.piv.update({a:A(b,float) for a,b in k.items()})
def bake(b):
    H=512; im=np.zeros((1024,1024,3)); mk=np.zeros((1024,1024),bool)
    for fn,(x0,y0,x1,y1),col in b.jobs:
        pad=3; X,Y=np.meshgrid(np.arange(x0*2-pad,x1*2+pad),np.arange(y0*2-pad,y1*2+pad)); U,V=(X+.5-x0*2)/(2*(x1-x0)),(Y+.5-y0*2)/(2*(y1-y0)); P=fn(U,np.clip(V,0,1)); c=np.clip(col(P,U,V),0,1); im[np.clip(Y,0,1023),np.clip(X,0,1023)]=c; mk[np.clip(Y,0,1023),np.clip(X,0,1023)]=True
    m=(~mk).astype(np.uint8); _,lb=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(mk); lut=np.zeros((lb.max()+1,2),int); lut[lb[ys,xs]]=np.c_[ys,xs]; q=lut[lb]; return im[q[...,0],q[...,1]]
def seams(parts,r=.03):
    """相接的部件把法線彼此混合，看不出接縫"""
    F=[p for p in parts if p['tag']=='fur']; T=[cKDTree(p['P']) for p in F]; N=[p['N'].copy() for p in F]
    for i,p in enumerate(F):
        acc=N[i].copy()
        for j in range(len(F)):
            if i==j: continue
            d,k=T[j].query(p['P'],k=3,distance_upper_bound=r); ok=np.isfinite(d[:,0]); w=np.where(np.isfinite(d),1/(d+1e-3),0); kk=np.where(np.isfinite(d),k,0); n=(N[j][kk]*w[...,None]).sum(1); n=nz(n); f=(ss(r,0,d[:,0])*.85)*ok; acc+=n*np.where(ok,f,0)[:,None]
        p['N']=nz(acc)
# ---- 毛色工具
def fur(P,U,V,base,k=1.,f=1.,sd=0): s=n3(np.stack([P[...,0]*620*f,P[...,1]*150*f,P[...,2]*420*f],-1),1.,sd); q=n3(np.stack([P[...,0]*260*f,P[...,1]*52*f,P[...,2]*170*f],-1),1.,2); m=n3(P,14*f,1); return base*(1+.080*k*s+.024*k*q+.018*k*m)[...,None]
def legs(b,front,back,rf,rb,col,phase=None,nu=10,nv=16,wh=(60,120),foot=None):
    """front/back: 5 個關節點（右側鏡射）。權重：上、中、足三節"""
    for S,sx in(('L',1),('R',-1)):
        for q,P,R_ in(('F',front,rf),('B',back,rb)):
            P=A(P,float)*[sx,1,1]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
            def W(X,P=P,q=q,S=S):
                W_=np.zeros((len(X),NB)); a,c=P[1],P[2]; n1=nz(nz(P[1]-P[0])+nz(P[2]-P[1])); n2=nz(nz(P[2]-P[1])+nz(P[3]-P[2])); t1=ss(-.018,.018,(X-a)@n1); t2=ss(-.014,.014,(X-c)@n2); tb=ss(.0,.75*np.linalg.norm(P[1]-P[0]),(X-P[0])@nz(P[1]-P[0])); W_[:,BI['body']]=(1-tb)*.75*(1-t1); W_[:,BI[f'leg{q}{S}']]=(1-(1-tb)*.75)*(1-t1); W_[:,BI[f'mid{q}{S}']]=t1*(1-t2); W_[:,BI[f'foot{q}{S}']]=t1*t2; return W_/W_.sum(1,keepdims=True)
            R=A(R_,float); r0,r1=R[0],R[1]; ax=P[1]-P[0]
            def sd(X,P=P,r0=r0,r1=r1,ax=ax): t=np.clip((X-P[0])@ax/(ax@ax),0,1); q=X-P[0]-t[...,None]*ax; rx=r0[0]+(r1[0]-r0[0])*t; ry=r0[1]+(r1[1]-r0[1])*t; return np.linalg.norm(q,axis=-1)*(1-1/(np.hypot(q[...,0]/rx,np.hypot(q[...,1],q[...,2])/ry)+1e-6))
            b.LG.append(sd); kk=getattr(b,'size',1)*.06; b.limb(P,R_,W,(lambda P,U,V:mix(b.coatAt(P),col(P,U,V),ss(-.2*kk,1.1*kk,b.trunk(P)))) if b.trunk else col,nu,nv,wh); b.pivots(**{f'leg{q}{S}':P[0],f'mid{q}{S}':P[1],f'foot{q}{S}':P[2]})
            if foot: foot(b,P[-1],sx,f'foot{q}{S}',q)
def bodyw(neck,head,k=.05):   # 沿 y 分配身、頸、頭
    def W(X): y=X[:,1]; a=ss(neck+k,neck-k,y); c=ss(head+k*.7,head-k*.7,y); W_=np.zeros((len(X),NB)); W_[:,1]=1-a; W_[:,2]=a*(1-c); W_[:,3]=a*c; return W_
    return W
def paw(size,col,claw=None,nail='#3a302a'):
    def f(b,p,sx,bone,q):
        c=p+A([0,-size*.35,size*.32]); b.ball(c,(size*.62,size*.95,size*.42),bone,col,10,7,(40,30),ml=2)
        if claw:
            for i in(-1,0,1): a=c+A([i*size*.32,-size*.80,-size*.05]); b.surf(sweep([a,a+A([0,-claw*.6,-claw*.05]),a+A([0,-claw,-claw*.45])],lambda t:claw*.16*(1-t*.8),lambda t:claw*.18*(1-t*.8)),5,3,bone,lambda P,U,V:np.tile(h2(nail),(*U.shape,1)),(10,10),ml=0,mu=4)
    return f
def ear(b,c,out,up,h,w,col,inner,bone='head',thick=.25,ml=2,tip=.0):
    for sx in(1,-1):
        C=A(c)*[sx,1,1]; o=nz(A(out,float)*[sx,1,1]); u=nz(A(up,float)*[sx,1,1]); o=nz(o-u*(o@u)); s_=np.cross(u,o)
        def fn(U,V):
            v=np.clip(V,0,1); th=2*np.pi*U; r=w*np.sin(np.pi*np.clip(.10+.90*v,0,1))**.62*(1-.25*v); cu=np.cos(th); d=np.where(cu>0,-.35*r*np.cos(np.sin(th)*1.2)*1.,-.9*r*np.cos(np.sin(th)*1.3)); return C+u*(v*h)[...,None]+s_*(np.sin(th)*r)[...,None]+o*(d*thick*2+ .0)[...,None]
        def cl(P,U,V): c_=np.cos(2*np.pi*U)>0.; t=np.tile(h2(col),(*U.shape,1)); t=fur(P,U,V,t,.6); return mix(t,np.tile(h2(inner),(*U.shape,1)),c_*ss(.98,.75,np.abs(np.sin(2*np.pi*U)))*ss(.97,.80,V)*ss(.0,.12,V))
        b.surf(fn,10,7,bone,cl,(40,40),ml=ml,mu=6,mv=3,ao=.6)
def nose(b,c,r,col='#2a2224',bone='head'): b.ball(c,r,bone,lambda P,U,V:mix(np.tile(h2(col),(*U.shape,1)),np.ones((*U.shape,3)),ss(.35,.12,np.hypot(V-.28,(U-.44)*2))*.55),10,7,(36,28),ml=1,ao=.3)
# ================= 物種
SP={}
def sp(name,**k):
    def d(f): SP[name]=(f,k); return f
    return d
def deer(b,K,coat,face,ant,sc=1.,tailc=None,rump=None,legc=None,earh=.075,earw=.034):
    ST=[[y*sc,z*sc,w*sc,t*sc,q*sc] for y,z,w,t,q in K['st']]; nk,hd=K['nk']*sc,K['hd']*sc; b.loft(ST,bodyw(nk,hd,.045*sc),coat,28,38,(250,300)); s3=lambda P:[tuple(x*sc for x in p) for p in P]; r2=lambda R:[(a*sc,c*sc) for a,c in R]
    def hoof(b_,p,sx,bone,q):
        for i in(-1,1): c=p+A([i*.0062*sc,-.007*sc,.009*sc]); b_.ball(c,(.0072*sc,.0165*sc,.0150*sc),bone,lambda P,U,V:np.tile(h2('#2c2422'),(*U.shape,1)),7,5,(16,14),ml=1)
    legs(b,s3(K['f']),s3(K['b']),r2(K['rf']),r2(K['rb']),legc or coat,foot=hoof); b.mouth=(K['mouth'],2.02,.055); b.eyeon(K['eye'][0]*sc,K['eye'][1],K['er']*sc,'#4a2c18','h',.40); b.earon(K['ear'][0]*sc,K['ear'][1],earh*sc,earw*sc,face[0],face[1],up=(.62,.42,.80)); nose(b,tuple(x*sc for x in K['nose']),tuple(x*sc for x in K['nr'])); T=K['tail']; b.surf(sweep(s3(T),lambda t:.018*sc*np.sin(np.pi*(.25+.74*t))**.6,lambda t:.012*sc*np.sin(np.pi*(.25+.74*t))**.6,up=(0,.5,1)),8,6,'tail',tailc or coat,(30,40)); b.pivots(bodyG=(0,0,0),body=(0,.02*sc,K['cz']*sc),neck=(0,nk,K['nz']*sc),head=(0,hd,K['hz']*sc),tail=tuple(x*sc for x in T[0]),tail2=tuple(x*sc for x in T[-1])); ant(b,sc)
ANT='#8a7358'
def tine(b,P,r,ml=1,n=8,bone='head',col=ANT,tipc='#d9ccb0'): b.surf(sweep(P,lambda t:r*(1-.72*t),lambda t:r*(1-.72*t)),7,n,bone,lambda Q,U,V:mix(np.tile(h2(col),(*U.shape,1))*(1+.10*np.sin(U*2*np.pi*5+V*9))[...,None],np.tile(h2(tipc),(*U.shape,1)),ss(.55,1.,V)*.8),(20,50),ml=ml,mu=4,mv=3,tag='horn')
MUNT=dict(st=[(.345,.400,.010,.012,.016),(.325,.408,.050,.060,.070),(.250,.420,.080,.095,.112),(.130,.408,.086,.092,.118),(-.010,.388,.084,.084,.116),(-.130,.376,.078,.086,.116),(-.205,.390,.060,.080,.100),(-.258,.422,.047,.062,.076),(-.300,.458,.042,.050,.058),(-.336,.488,.044,.043,.049),(-.376,.494,.043,.037,.047),(-.424,.476,.0345,.0315,.0375),(-.466,.457,.0275,.0270,.0285),(-.490,.448,.0220,.0215,.0205),(-.503,.444,.0130,.0130,.0120),(-.507,.443,.003,.003,.003)],nk=-.205,hd=-.318,cz=.38,nz=.395,hz=.470,f=[(.052,-.125,.350),(.054,-.108,.240),(.049,-.128,.128),(.047,-.126,.042),(.047,-.136,.016)],b=[(.054,.235,.395),(.066,.170,.272),(.053,.282,.162),(.050,.258,.042),(.050,.248,.016)],rf=[(.036,.060),(.023,.031),(.0130,.0150),(.0102,.0118),(.0110,.0135)],rb=[(.044,.086),(.029,.047),(.0120,.0180),(.0102,.0118),(.0110,.0135)],mouth=-.445,eye=(-.392,.205),er=.0150,ear=(-.332,.13),nose=(0,-.503,.451),nr=(.0165,.0105,.0130),tail=[(0,.332,.440),(0,.362,.415),(0,.368,.352)])
@sp('jingqiang',scale=1.25)
def muntjac(b):   # 臺灣山羌：紅褐、前額 V 形黑線、長角座、短角、獠牙、眶下腺
    base,dk,lt,wh=h2('#8a4a28'),h2('#4a2c1e'),h2('#b87846'),h2('#efe2cc')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; c=np.tile(base,(*U.shape,1)); top=np.cos(2*np.pi*(U-.5)); c=mix(c,c*0+dk,ss(.55,1.,top)*.38*(y>-.30)); c=mix(c,c*0+lt,ss(.1,-.75,top)*.6*(y>-.33)); c=mix(c,c*0+wh,ss(-.72,-.95,top)*.75*ss(.33,.24,y)*(y>-.05)); c=mix(c,c*0+wh,ss(-.55,-.9,top)*ss(-.33,-.40,y)*.85); c=mix(c,c*0+h2('#c47a3e'),ss(-.36,-.40,y)*ss(.2,.8,top)*.85)
        v=np.exp(-((np.abs(x)-(.026-(-.395-y)*.24))/.0042)**2)*ss(-.365,-.385,y)*ss(-.470,-.450,y)*(top>.2); c=mix(c,c*0+h2('#201614'),v); g=np.exp(-((np.abs(x)-.028)/.007)**2-((y+.446)/.012)**2-((z-.548)/.009)**2); c=mix(c,c*0+h2('#1d1414'),g*.95); c=mix(c,c*0+h2('#3a2620'),ss(-.475,-.515,y)*.75); ind=ss(.30,.0,z)*0; return fur(P,U,V,c)
    def lg(P,U,V): c=np.tile(h2('#6e3c24'),(*U.shape,1)); c=mix(c,c*0+base,ss(.24,.34,P[...,2])); c=mix(c,c*0+h2('#2e2a40'),ss(.13,.05,P[...,2])*.9); return fur(P,U,V,c)
    def ant(b_,sc):
        for s in(1,-1):
            tine(b_,[(s*.020,-.352,.512),(s*.028,-.318,.560),(s*.034,-.292,.598)],.0090,2,5,col='#7a4426',tipc='#7a4426'); b_.ball((s*.034,-.291,.600),(.0125,.0125,.007),'head',lambda P,U,V:np.tile(h2('#9a8468'),(*U.shape,1)),8,4,(14,10),ml=1); tine(b_,[(s*.034,-.290,.600),(s*.042,-.272,.640),(s*.044,-.246,.668),(s*.034,-.226,.672)],.0074); tine(b_,[(s*.035,-.297,.608),(s*.038,-.313,.624)],.0045,0,3); tine(b_,[(s*.0165,-.466,.440),(s*.0185,-.470,.426),(s*.019,-.464,.414)],.0030,0,4,col='#f3ead6',tipc='#ffffff')
            for k,(a,l) in enumerate(((.2,.075),(1.1,.085),(2.0,.07))):   # 大菁葉
                o=A([s*.040,-.266,.640+k*.008]); d=nz(A([s*math.cos(a)*.8,.35-math.sin(a)*.5,.55])); b_.surf(lambda U,V,o=o,d=d,l=l:o+d*(V*l)[...,None]+nz(np.cross(d,[0,0,1.]))*(np.cos(2*np.pi*U)*.017*np.sin(np.pi*np.clip(V*.94+.05,0,1))**.8)[...,None]+A([0,0,1])*(np.sin(2*np.pi*U)*.002-.03*V*V)[...,None],6,5,'head',lambda P,U,V:mix(np.tile(h2('#4f8a58'),(*U.shape,1)),np.tile(h2('#a5c98a'),(*U.shape,1)),np.exp(-((np.cos(2*np.pi*U))/.12)**2)*.7),(26,36),ml=1,mu=4,tag='leaf')
    deer(b,MUNT,coat,('#7a4426','#c9a184'),ant,legc=lg,tailc=lambda P,U,V:mix(np.tile(base*.8,(*U.shape,1)),np.tile(wh,(*U.shape,1)),ss(.0,-.4,np.sin(2*np.pi*U))),earh=.070,earw=.030)
SIKA=dict(st=[(.640,.780,.012,.016,.02),(.612,.790,.080,.085,.11),(.500,.800,.138,.135,.175),(.280,.785,.150,.130,.215),(.020,.775,.148,.130,.235),(-.220,.790,.130,.150,.235),(-.340,.845,.098,.140,.200),(-.430,.945,.074,.100,.145),(-.500,1.060,.061,.074,.100),(-.555,1.165,.062,.064,.075),(-.630,1.212,.064,.056,.070),(-.705,1.192,.053,.050,.058),(-.775,1.162,.044,.047,.045),(-.820,1.144,.039,.041,.036),(-.844,1.135,.028,.028,.024),(-.852,1.132,.004,.004,.004)],nk=-.34,hd=-.530,cz=.78,nz=.86,hz=1.13,f=[(.084,-.205,.730),(.086,-.175,.530),(.076,-.205,.290),(.073,-.203,.085),(.073,-.225,.030)],b=[(.088,.480,.780),(.106,.360,.560),(.084,.555,.345),(.077,.512,.085),(.077,.490,.030)],rf=[(.056,.105),(.036,.052),(.0215,.0250),(.0165,.0195),(.0185,.0235)],rb=[(.068,.150),(.046,.080),(.0200,.0300),(.0165,.0195),(.0185,.0235)],mouth=-.745,eye=(-.655,.205),er=.0215,ear=(-.560,.14),nose=(0,-.846,1.147),nr=(.026,.013,.019),tail=[(0,.605,.860),(0,.655,.825),(0,.662,.720)])
@sp('sika',scale=1.0)
def sika(b,stag=True):   # 臺灣梅花鹿：栗紅夏毛、成列白斑、背中黑線、白臀黑邊、四叉角
    base=h2('#a8643a'); wh=h2('#f4ead6'); 
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(base,(*U.shape,1)); c=mix(c,c*0+h2('#3a241a'),np.exp(-((U-.5)/.012)**2)*.8*(y>-.45)); c=mix(c,c*0+wh,ss(-.55,-.92,top)*.8*(y>-.20)); r=2*np.pi*(U-.5)
        sp_=0*x
        for k,(a,st,of,sz) in enumerate(((.34,.082,.0,.013),(.72,.088,.04,.017),(1.10,.092,.01,.019),(1.48,.10,.05,.018),(1.85,.11,.02,.014))): q=((y+of+.012*np.sin(k*2.+y*9))/st+.5)%1-.5; sp_=np.maximum(sp_,ss(1.,.72,np.hypot(q*st/sz,(np.abs(r)-a-.03*np.sin(y*14+k))*.13/sz)))
        c=mix(c,c*0+wh,sp_*ss(.60,.50,y)*ss(-.42,-.34,y)); c=mix(c,c*0+wh,ss(.585,.605,y)); c=mix(c,c*0+h2('#2a1b16'),np.exp(-((y-.585)/.009)**2)*(top>-.6)*.8); c=mix(c,c*0+h2('#c98d5e'),ss(-.50,-.62,y)*.5); c=mix(c,c*0+wh,ss(-.45,-.85,top)*ss(-.60,-.72,y)*.9+np.exp(-((np.abs(x)-.052)/.016)**2-((y+.648)/.034)**2)*.35); c=mix(c,c*0+h2('#4a3228'),ss(-.77,-.82,y)*ss(-.2,.3,top)*.7); c=mix(c,c*0+wh,ss(-.35,-.6,top)*ss(-.74,-.78,y)*.7); return fur(P,U,V,c,1.,.6)
    def lg(P,U,V): c=np.tile(h2('#9c6440'),(*U.shape,1)); c=mix(c,c*0+h2('#c9a47e'),ss(.0,-.9,np.cos(2*np.pi*U))*.4); return fur(P,U,V,c,1.,.6)
    def ant(b_,sc):
        for s in(1,-1) if stag else():
            M=[(s*.030,-.585,1.262),(s*.080,-.555,1.350),(s*.150,-.500,1.470),(s*.175,-.500,1.600),(s*.140,-.540,1.740)]; tine(b_,M,.0165,2,12); tine(b_,[(s*.045,-.575,1.290),(s*.060,-.650,1.330),(s*.070,-.690,1.400)],.0105,1,6); tine(b_,[(s*.150,-.502,1.470),(s*.170,-.580,1.530),(s*.165,-.620,1.590)],.0100,1,6); tine(b_,[(s*.172,-.503,1.610),(s*.200,-.440,1.680),(s*.195,-.420,1.730)],.0085,1,6)
    deer(b,SIKA,coat,('#a06a44','#ecd9c0'),ant,legc=lg,earh=.140,earw=.052,tailc=lambda P,U,V:mix(np.tile(wh,(*U.shape,1)),np.tile(h2('#3a2820'),(*U.shape,1)),np.exp(-(np.sin(2*np.pi*U)-1)**2/.02)))
@sp('sika_f',scale=.88)
def doe(b): sika(b,False)
@sp('jiali',scale=1.35)
def pangolin(b):   # 臺灣穿山甲：覆瓦狀鱗、拱背、長爪、圓錐吻、寬扁尾
    sk,sc1,sc2=h2('#b9a08a'),h2('#7d6647'),h2('#a88c5e'); ST=[(.62,.040,.006,.004,.004),(.56,.045,.030,.014,.010),(.42,.062,.052,.024,.018),(.30,.090,.064,.036,.030),(.20,.135,.080,.066,.060),(.08,.165,.094,.086,.086),(-.05,.160,.088,.080,.084),(-.15,.140,.066,.058,.062),(-.22,.118,.046,.040,.042),(-.275,.100,.036,.032,.032),(-.33,.080,.023,.020,.020),(-.375,.062,.012,.011,.011),(-.385,.058,.004,.004,.004)]
    def W(X): y=X[:,1]; t=ss(.20,.30,y); t2=ss(.38,.48,y); n=ss(-.10,-.18,y); h=ss(-.205,-.245,y); W_=np.zeros((len(X),NB)); W_[:,BI['tail']]=t*(1-t2); W_[:,BI['tail2']]=t*t2; r=1-t; W_[:,1]=r*(1-n); W_[:,2]=r*n*(1-h); W_[:,3]=r*n*h; return W_
    def col(P,U,V): top=np.cos(2*np.pi*(U-.5)); c=np.tile(h2('#4a3a2a'),(*U.shape,1)); c=mix(c,c*0+sk,np.clip(ss(-.45,-.65,top)*ss(.24,.18,P[...,1])+ss(-.318,-.330,P[...,1])+ss(-.15,-.35,top)*ss(-.24,-.27,P[...,1]),0,1)); return fur(P,U,V,c,.7)
    fn=b.loft(ST,W,col,20,30,(200,220)); vs=[]; rng=np.random.default_rng(4)
    rows=30 if b.lod==0 else(17 if b.lod==1 else 0)   # 鱗片：一片片疊上去，尾端在下
    if rows:
        V_=np.linspace(.030,.875,rows); Ps=[];Ns=[];Ts=[];Us=[];o=0; r=b.rect(150,60); n=0
        for i,v in enumerate(V_):
            y,_=fn.at(v); m=int(round(np.interp(y,[-.33,-.22,-.05,.1,.25,.45,.60],[5,9,13,13,10,8,3])*(1 if b.lod==0 else .62))); mx=np.interp(y,[-.31,-.2,.2,.3,.6],[.24,.33,.345,.42,.5]); size=np.interp(y,[-.31,-.2,0.,.3,.6],[.020,.032,.050,.046,.028])*(1 if b.lod==0 else 1.65)
            for j in range(m):
                u=.5+((j+.5*(i%2)+.25)/m*2-1)*mx; e=.004; U,Vv=A([[u]]),A([[v]]); p=fn(U,Vv)[0,0]; du=fn(U+e,Vv)[0,0]-fn(U-e,Vv)[0,0]; dv=fn(U,Vv-e)[0,0]-fn(U,Vv+e)[0,0]; dv=nz(dv); nn=nz(np.cross(du,dv)); c_=A(fn(A([[.5]]),Vv)[0,0])*[0,1,0]+A([0,0,fn.at(v)[1]]); nn=nn if nn@(p-c_)>0 else -nn; a=nz(np.cross(dv,nn)); w=size*.62; L=size*1.25; q=[p-dv*L*.35+nn*.001,p+a*w+dv*L*.05+nn*.005,p-a*w+dv*L*.05+nn*.005,p+a*w*.62+dv*L*.52+nn*.0085,p-a*w*.62+dv*L*.52+nn*.0085,p+dv*L*.80+nn*.0075,p+dv*L*.12+nn*.0125]; Ps+=q; Ns+=[nn,nz(nn+a*.45),nz(nn-a*.45),nz(nn+a*.35+dv*.25),nz(nn-a*.35+dv*.25),nz(nn+dv*.45),nn]
                cu=(rng.integers(5)+.5)/5; ro=lambda x,yy:(r[0]*2+(cu+x*.085)*(r[2]-r[0])*2,r[1]*2+(.06+.88*yy)*(r[3]-r[1])*2); Us+=[ro(0,0),ro(1,.35),ro(-1,.35),ro(.62,.75),ro(-.62,.75),ro(0,1),ro(0,.42)]; k=o
                for f in((0,1,6),(1,3,6),(3,5,6),(5,4,6),(4,2,6),(2,0,6)): Ts.append([k+z for z in f])
                o+=7
        P=A(Ps);N=A(Ns);T=A(Ts); g=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); bk=(g*N[T].sum(1)).sum(1)<0; T[bk]=T[bk][:,::-1]; b.ch.parts.append(dict(P=P,N=N,UV=A(Us)/1024,W=W(P),MK=np.zeros(len(P)),T=T,ao=.55,tag='scale'))
        def sc(P,U,V): c=np.floor(np.clip(U,0,.999)*5); x=(U*5%1-.5)*2/.85; t=A([h2(q) for q in('#75603f','#7d6645','#6e5a3c','#836c4a','#79633f')])[c.astype(int)]; g=.5+.5*np.cos(x*17); im=t*(.92+.14*g*(1-V))[...,None]; im=mix(im,im*0+h2('#b89b69'),ss(.62,.90,V)*.75); im=im*(1-.45*ss(.86,1.,np.maximum(np.abs(x)*.96,V)))[...,None]; return im*(1-.42*ss(.45,.0,V))[...,None]
        b.jobs.append((lambda U,V:np.zeros((*U.shape,3)),r,sc))
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(h2('#6b563c'),(*U.shape,1)),np.tile(sk*.85,(*U.shape,1)),ss(.07,.03,P[...,2])),.8); legs(b,[(.058,-.095,.135),(.074,-.090,.085),(.074,-.110,.040),(.074,-.118,.020),(.074,-.120,.012)],[(.062,.130,.150),(.082,.105,.090),(.076,.140,.045),(.076,.130,.020),(.076,.125,.012)],[(.034,.044),(.028,.032),(.021,.023),(.020,.022),(.019,.022)],[(.044,.058),(.034,.042),(.025,.028),(.024,.028),(.024,.030)],lg,foot=paw(.030,lg,.040,'#d6c39c')); b.eyeon(-.288,.185,.0078,'#2a1e18','round',.35); 
    for s in(1,-1): b.ball((s*.036,-.248,.106),(.005,.012,.015),'head',lambda P,U,V:np.tile(sk*.9,(*U.shape,1)),8,5,(16,14))
    nose(b,(0,-.382,.060),(.0095,.007,.0085),'#5a4238'); b.pivots(bodyG=(0,0,0),body=(0,.06,.15),neck=(0,-.13,.140),head=(0,-.225,.115),tail=(0,.24,.100),tail2=(0,.43,.062))
def carnivore(b,ST,nk,hd,cz,nzz,hz,coat,F,B,rf,rb,lg,pawc,ps,eye,er,out,iris,ea,nos,TL,tr,tc,claw=.012,nail='#3a302a',tw=(60,120),earc=('#6a5a4a','#c9a890')):
    b.loft(ST,bodyw(nk,hd,.030),coat,24,34,(230,250)); legs(b,F,B,rf,rb,lg,foot=paw(ps,pawc,claw,nail)); b.mouth=(ST[-1][0]+(eye[0]-ST[-1][0])*.80,2.0,.07); b.eyeon(eye[0],eye[1],er,iris,'round',.42,tilt=(0,-.30,.05)); b.earon(ea[0],ea[1],ea[2],ea[3],*earc,out=(.8,-.5,.2),up=(.55,.10,.8)); nose(b,*nos)
    T=A(TL,float); 
    def tw_(X): d=ss(T[0][1],T[len(T)//2][1]+.02,X[:,1]); W=np.zeros((len(X),NB)); W[:,BI['tail']]=1-d; W[:,BI['tail2']]=d; return W
    b.surf(sweep(TL,lambda t:np.interp(t,[0,.12,.5,.88,1],tr),lambda t:np.interp(t,[0,.12,.5,.88,1],tr),up=(0,0,1)),12,14,tw_,tc,tw); b.pivots(bodyG=(0,0,0),body=(0,.03,cz),neck=(0,nk,nzz),head=(0,hd,hz),tail=TL[0],tail2=TL[len(TL)//2])
@sp('suodu',scale=1.45)
def mongoose(b):   # 食蟹獴（棕簑貓）：灰褐粗長毛、嘴角到肩的白縱紋、短尖尾、黑褐足
    gr,dk,wh=h2('#84786a'),h2('#3c312a'),h2('#f2ebdc')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); sp_=n3(P*A([640,150,430]),1.,2); c=c*(1+.10*sp_)[...,None]; c=mix(c,c*0+h2('#c9b99e'),ss(1.1,2.4,n3(P*A([1100,170,760]),1.,1))*.6); c=mix(c,c*0+dk,ss(-.2,-.85,top)*.65*(y>-.16)); a=np.abs(2*np.pi*(U-.5)); c=mix(c,c*0+wh,ss(1.,.62,np.abs(a-(1.72-.55*ss(-.30,-.16,y)))/(.20-.05*ss(-.24,-.14,y)))*ss(-.340,-.325,y)*ss(-.085,-.135,y)); c=mix(c,c*0+h2('#8a7258'),ss(-.27,-.33,y)*ss(.1,.7,top)*.6); return mix(c,c*0+wh*.9,ss(-.80,-.95,top)*ss(-.25,-.30,y)*.8)
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(dk,(*U.shape,1)),np.tile(gr*.85,(*U.shape,1)),ss(.09,.15,P[...,2])),1.6); sg=lambda P,U,V:np.tile(h2('#2e2522'),(*U.shape,1))
    carnivore(b,[(.255,.150,.010,.012,.012),(.240,.155,.044,.044,.044),(.170,.160,.066,.062,.066),(.050,.152,.070,.060,.068),(-.070,.150,.060,.058,.062),(-.140,.165,.047,.050,.054),(-.195,.188,.040,.041,.044),(-.240,.205,.039,.038,.038),(-.285,.206,.034,.031,.031),(-.330,.196,.021,.018,.020),(-.362,.188,.012,.011,.012),(-.370,.186,.003,.003,.003)],-.140,-.205,.150,.165,.192,coat,[(.045,-.075,.135),(.050,-.060,.088),(.048,-.078,.045),(.048,-.080,.020),(.048,-.082,.012)],[(.050,.170,.145),(.060,.130,.090),(.052,.190,.050),(.050,.180,.020),(.050,.176,.012)],[(.028,.040),(.021,.025),(.015,.017),(.014,.015),(.014,.016)],[(.036,.054),(.026,.036),(.015,.019),(.014,.016),(.014,.018)],lg,sg,.022,(-.300,.175),.0088,None,'#9a5a28',(-.238,.165,.022,.0165),((0,-.366,.190),(.0095,.007,.008),'#6a4038'),[(0,.245,.158),(0,.33,.150),(0,.42,.120),(0,.50,.085)],[.026,.040,.036,.018,.002],lambda P,U,V:mix(coat(P*A([1,.4,1])+A([0,.1,0]),U*.4+.3,V),np.tile(h2('#b3a58c'),(*U.shape,1)),ss(.55,1.,V)*.6))
@sp('mengli',scale=1.35)
def civet(b):   # 白鼻心：額到鼻的白紋、眼周白斑、黑頭黑足、長尾後段黑
    gr,bk,wh=h2('#9a8a72'),h2('#2b2422'),h2('#f6f0e2')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+h2('#6d6050'),ss(.4,1.,top)*.5); c=mix(c,c*0+h2('#cdbd9e'),ss(-.3,-.9,top)*.7*(y>-.18)*ss(.050,.024,np.abs(x))); h=ss(-.205,-.245,y); c=mix(c,c*0+bk,h*.95+ss(-.12,-.20,y)*.4*(top>-.2)); c=mix(c,c*0+wh,np.exp(-(x/(.0085+.004*ss(-.30,-.25,y)))**4)*ss(-.225,-.250,y)*(top>.2)*ss(-.378,-.368,y)); g=lambda cx,cy,cz,r:np.exp(-(((np.abs(x)-cx)**2+(y-cy)**2+(z-cz)**2)/r**2)**1.5); c=mix(c,c*0+wh,g(.030,-.315,.196,.012)*.9+g(.026,-.312,.232,.009)*.8+g(.040,-.262,.200,.018)*.75); return fur(P,U,V,c,1.1)
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(bk,(*U.shape,1)),np.tile(gr,(*U.shape,1)),ss(.045,.108,P[...,2])),1.); sg=lambda P,U,V:np.tile(bk,(*U.shape,1))
    carnivore(b,[(.275,.165,.010,.012,.012),(.258,.172,.044,.044,.046),(.180,.180,.066,.060,.068),(.050,.168,.068,.056,.068),(-.080,.166,.058,.056,.062),(-.150,.180,.045,.048,.052),(-.210,.200,.041,.043,.044),(-.258,.214,.042,.041,.040),(-.305,.212,.035,.031,.032),(-.345,.201,.024,.019,.022),(-.378,.193,.014,.012,.013),(-.386,.191,.003,.003,.003)],-.150,-.222,.170,.182,.204,coat,[(.046,-.082,.150),(.052,-.065,.098),(.050,-.085,.050),(.050,-.086,.022),(.050,-.088,.012)],[(.052,.185,.165),(.064,.140,.102),(.054,.208,.056),(.052,.196,.022),(.052,.192,.012)],[(.028,.042),(.022,.027),(.016,.018),(.0145,.016),(.0145,.017)],[(.038,.058),(.028,.039),(.016,.020),(.0145,.017),(.0145,.019)],lg,sg,.024,(-.316,.165),.0115,None,'#5a3420',(-.250,.140,.032,.0195),((0,-.382,.196),(.011,.008,.009),'#3a2c2c'),[(0,.262,.178),(0,.36,.150),(0,.50,.110),(0,.66,.085),(0,.78,.100)],[.026,.031,.030,.026,.004],lambda P,U,V:fur(P,U,V,mix(np.tile(gr*.92,(*U.shape,1)),np.tile(bk,(*U.shape,1)),ss(.48,.62,V)),1.1),earc=('#2b2422','#8a7468'))
@sp('yohuan',scale=1.35)
def ferretbadger(b):   # 鼬獾：灰褐、頭頂到背中央白縱帶、額與頰黃白斑、豬鼻、白爪、白尾毛
    gr,wh,bk=h2('#6d6158'),h2('#f2ead6'),h2('#2f2825')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+h2('#cdbb98'),ss(-.35,-.8,top)*.9); c=mix(c,c*0+bk,ss(-.155,-.180,y)*.85); c=mix(c,c*0+wh,np.exp(-(x/(.0075+.003*ss(-.10,-.2,y)))**4)*ss(.2,.6,top)*ss(.03,-.01,y)*ss(-.215,-.205,y)); g=lambda cx,cy,cz,r:np.exp(-(((np.abs(x)-cx)**2+(y-cy)**2+(z-cz)**2)/r**2)**1.6); c=mix(c,c*0+wh,g(0,-.238,.151,.017)); c=mix(c,c*0+h2('#ead9b0'),g(.031,-.205,.112,.024)+ss(-.1,-.5,top)*ss(-.14,-.17,y)*.95); return fur(P,U,V,c,1.2)
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(gr*.7,(*U.shape,1)),np.tile(gr,(*U.shape,1)),ss(.05,.10,P[...,2])),1.2); sg=lambda P,U,V:np.tile(h2('#6a5a50'),(*U.shape,1))
    carnivore(b,[(.198,.102,.010,.012,.012),(.185,.107,.038,.038,.038),(.120,.113,.052,.050,.054),(.030,.110,.053,.048,.052),(-.060,.108,.047,.044,.048),(-.115,.116,.038,.038,.042),(-.155,.126,.033,.034,.034),(-.190,.130,.034,.032,.031),(-.225,.126,.027,.023,.024),(-.262,.116,.016,.014,.016),(-.288,.110,.0105,.0100,.0105),(-.296,.109,.003,.003,.003)],-.115,-.165,.110,.116,.126,coat,[(.036,-.055,.095),(.042,-.045,.062),(.040,-.060,.032),(.040,-.064,.015),(.040,-.066,.010)],[(.040,.135,.100),(.050,.105,.064),(.043,.150,.035),(.042,.140,.015),(.042,.136,.010)],[(.023,.033),(.018,.022),(.014,.015),(.013,.014),(.013,.015)],[(.030,.044),(.022,.030),(.014,.016),(.013,.015),(.013,.016)],lg,sg,.021,(-.218,.17),.0066,None,'#2a1c16',(-.172,.170,.018,.0125),((0,-.293,.110),(.0098,.005,.0086),'#5e423c'),[(0,.190,.108),(0,.25,.104),(0,.31,.088),(0,.36,.074)],[.018,.030,.028,.016,.003],lambda P,U,V:fur(P,U,V,mix(np.tile(gr,(*U.shape,1)),np.tile(wh,(*U.shape,1)),ss(.15,.75,V)*.9),2.),claw=.026,nail='#e4d8c0',earc=('#4a4038','#c9a890'))
@sp('shexiang',scale=1.35)
def civet2(b):   # 麝香貓：黃褐、背有縱紋、體側斑點成列、尾有八九個環
    gr,bk,wh=h2('#b0935f'),h2('#33271f'),h2('#e8dcc0')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); a=np.abs(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+wh,ss(-.45,-.85,top)*.7+ss(-.2,-.6,top)*ss(-.13,-.19,y)*.8); ln=np.max([np.exp(-((a-k)/.050)**2) for k in(0.,.26,.52)],0)*ss(-.12,-.05,y)*(.75+.25*np.sin(y*60)); sp_=0*x
        for k,q in enumerate((.86,1.18,1.50,1.82)): t=((y+.009*k)/.032)%1-.5; sp_=np.maximum(sp_,ss(1.,.66,np.hypot(t*.032/(.0098-.003*ss(.05,-.12,y)),(a-q)*.062/.0070)))
        c=mix(c,c*0+bk,np.maximum(ln,sp_*ss(-.16,-.10,y)*(a<2.1))*.88); n=np.exp(-((a-1.25-.8*(y+.15))/.09)**2)+np.exp(-((a-1.95-.4*(y+.15))/.08)**2); c=mix(c,c*0+bk,n*ss(-.10,-.13,y)*ss(-.215,-.200,y)*.7); c=mix(c,c*0+h2('#8a7048'),ss(-.23,-.29,y)*ss(-.1,.6,top)*.5); g=np.exp(-(((np.abs(x)-.020)**2+(y+.312)**2+(z-.196)**2)/.010**2)); return fur(P,U,V,mix(c,c*0+bk,g*.7),1.)
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(bk,(*U.shape,1)),np.tile(gr*.8,(*U.shape,1)),ss(.06,.13,P[...,2])),1.); sg=lambda P,U,V:np.tile(bk,(*U.shape,1))
    carnivore(b,[(.262,.170,.010,.012,.012),(.248,.176,.038,.040,.042),(.170,.182,.056,.054,.062),(.050,.170,.058,.052,.062),(-.075,.168,.051,.052,.058),(-.145,.184,.039,.044,.048),(-.200,.206,.034,.037,.038),(-.245,.220,.035,.034,.034),(-.290,.214,.027,.024,.026),(-.338,.200,.0155,.0135,.0165),(-.372,.191,.0095,.0085,.0100),(-.380,.189,.003,.003,.003)],-.145,-.212,.170,.186,.208,coat,[(.040,-.080,.155),(.045,-.064,.104),(.044,-.084,.052),(.044,-.086,.022),(.044,-.088,.011)],[(.046,.178,.165),(.056,.134,.104),(.048,.204,.058),(.046,.192,.022),(.046,.188,.011)],[(.024,.038),(.018,.024),(.0125,.0145),(.0115,.013),(.0120,.0145)],[(.032,.052),(.024,.035),(.0125,.0165),(.0115,.0135),(.0120,.0160)],lg,sg,.019,(-.298,.17),.0092,None,'#6a4a22',(-.240,.095,.036,.0185),((0,-.377,.192),(.0085,.006,.007),'#3a2a28'),[(0,.252,.172),(0,.34,.140),(0,.45,.105),(0,.53,.095),(0,.57,.100)],[.020,.026,.024,.018,.003],lambda P,U,V:fur(P,U,V,mix(np.tile(wh*.92,(*U.shape,1)),np.tile(bk,(*U.shape,1)),ss(-.25,.25,np.sin(V*2*np.pi*8.5))),1.),earc=('#6a543a','#c9a890'))
@sp('zhangwu',scale=1.45)
def squirrel(b):   # 大赤鼯鼠：暗栗紅背、橙黃腹、大眼、長圓尾、四肢間飛膜
    rd,ye,dk=h2('#7c3822'),h2('#d99a54'),h2('#3a1e18')
    def coat(P,U,V):
        y=P[...,1]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(rd,(*U.shape,1)); c=mix(c,c*0+h2('#a45a34'),ss(.6,1.4,n3(P*A([520,130,360]),1.,2))*.5); c=mix(c,c*0+ye,ss(-.15,-.7,top)*.95); c=mix(c,c*0+h2('#8f5638'),ss(-.13,-.19,y)*ss(-.2,.5,top)*.6); return fur(P,U,V,c,1.1)
    ST=[(.200,.085,.010,.012,.012),(.185,.090,.040,.040,.040),(.120,.100,.060,.056,.058),(.020,.105,.058,.054,.056),(-.070,.112,.046,.046,.048),(-.112,.130,.037,.040,.041),(-.150,.147,.043,.041,.039),(-.185,.148,.037,.034,.034),(-.212,.140,.023,.020,.022),(-.226,.135,.013,.011,.013),(-.231,.133,.003,.003,.003)]; b.loft(ST,bodyw(-.085,-.128,.022),coat,18,24,(200,200)); lg=lambda P,U,V:fur(P,U,V,mix(np.tile(dk,(*U.shape,1)),np.tile(rd,(*U.shape,1)),ss(.02,.055,P[...,2])),1.)
    legs(b,[(.036,-.060,.095),(.052,-.045,.060),(.052,-.068,.026),(.052,-.074,.012),(.052,-.076,.008)],[(.042,.125,.095),(.062,.085,.058),(.054,.140,.028),(.054,.118,.012),(.054,.112,.008)],[(.020,.028),(.015,.018),(.011,.012),(.010,.011),(.010,.012)],[(.028,.044),(.020,.028),(.012,.014),(.011,.013),(.011,.016)],lg,foot=paw(.019,lambda P,U,V:np.tile(dk,(*U.shape,1)),.010),nv=12); b.mouth=(-.200,2.05,.08); b.eyeon(-.180,.170,.0165,'#4a2a1c','round',.40,tilt=(0,-.25,.05)); b.earon(-.138,.115,.028,.0135,'#6b3120','#c48a68',out=(.7,-.6,.2),up=(.45,.1,.9)); nose(b,(0,-.228,.137),(.008,.006,.007),'#5a332c')
    T=[(0,.190,.092),(0,.27,.085),(0,.38,.085),(0,.50,.105),(0,.58,.140)]; b.surf(sweep(T,lambda t:np.interp(t,[0,.12,.6,.9,1],[.014,.028,.036,.030,.004]),lambda t:np.interp(t,[0,.12,.6,.9,1],[.014,.028,.036,.030,.004]),up=(0,0,1)),12,14,lambda X:np.stack([np.where(k==BI['tail'],1-ss(.24,.36,X[:,1]),np.where(k==BI['tail2'],ss(.24,.36,X[:,1]),0)) for k in range(NB)],1),lambda P,U,V:fur(P,U,V,mix(np.tile(rd*1.05,(*U.shape,1)),np.tile(dk,(*U.shape,1)),ss(.62,.95,V)),1.6),(70,130))
    for S,s in(('L',1),('R',-1)):   # 飛膜
        def mem(U,V,s=s): v=np.clip(V,0,1); y=-.060+.190*U; edge=.150+.030*np.sin(np.pi*U)*-1; x=.040+(edge-.040)*v*(.80+.20*np.sin(np.pi*np.clip(U,0,1))); return np.stack([s*x,y,.098+.012*np.sin(np.pi*v)-.012*v],-1)
        c=lambda P,U,V:fur(P,U,V,mix(np.tile(rd,(*U.shape,1)),np.tile(ye,(*U.shape,1)),ss(.82,.95,V)*.8),1.); p=b.surf(mem,8,5,'wing'+S,c,(50,40),closed=False,mu=4,tag='mem')
        if p: q=dict(p); q['P']=p['P']-A([0,0,.003]); q['N']=-p['N']; q['T']=p['T'][:,::-1]; b.ch.parts.append(q)
    for k,(a,z) in enumerate(((.5,.150),(-.6,.158),(1.6,.168),(-1.5,.160),(0,.182))):   # 樟葉
        o=A([0,.55+.01*k,z-.015]); d=nz(A([math.sin(a)*.8,.5,.55])); b.surf(lambda U,V,o=o,d=d:o+d*(V*.075)[...,None]+nz(np.cross(d,[0,0,1.]))*(np.cos(2*np.pi*U)*.019*np.sin(np.pi*np.clip(V*.94+.05,0,1))**.9)[...,None]+A([0,0,1])*(np.sin(2*np.pi*U)*.002)[...,None],6,5,'tail2',lambda P,U,V:mix(np.tile(h2('#6f9e3f'),(*U.shape,1)),np.tile(h2('#cfe08a'),(*U.shape,1)),np.exp(-((np.cos(2*np.pi*U))/.12)**2)*.7),(26,36),ml=1,mu=4,tag='leaf')
    b.pivots(bodyG=(0,0,0),body=(0,.03,.10),neck=(0,-.085,.115),head=(0,-.128,.134),tail=T[0],tail2=T[2],wingL=(.040,.03,.10),wingR=(-.040,.03,.10))
@sp('macaque',scale=1.15)
def macaque(b):   # 臺灣獼猴：灰褐毛、裸臉、黑手足、粗尾
    gr,dk,sk=h2('#8a7e68'),h2('#3a322c'),h2('#d9a58c')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+h2('#6e7060'),ss(.3,1.,top)*.4); c=mix(c,c*0+h2('#c9bfa8'),ss(-.3,-.8,top)*.8*ss(.062,.030,np.abs(x))); c=fur(P,U,V,c,.65); return mix(c,np.tile(h2('#c47a68'),(*U.shape,1)),ss(.225,.24,y)*.7)
    def hc(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+h2('#c9bfa8'),ss(.395,.375,z)*.75); c=mix(c,c*0+h2('#6a6452'),ss(.45,.475,z)*.6); c=fur(P,U,V,c,.6); f=ss(-.318,-.332,y)*ss(1.08,.90,np.hypot(x/(.038+.10*np.clip(.42-z,0,.03)),(z-.404)/.040)); k=np.tile(sk,(*U.shape,1)); k=mix(k,k*0+h2('#c98a74'),np.exp(-((z-.437)/.005)**2)*.6); k=mix(k,k*0+h2('#c4806c'),np.exp(-((np.abs(x)-.026)/.010)**2-((z-.405)/.012)**2)*.5); c=mix(c,k,f); m=np.exp(-((z-.377-6*x*x)/.0016)**2)*(np.abs(x)<.021)*ss(-.345,-.352,y); c=mix(c,np.tile(h2('#6a342c'),(*U.shape,1)),m); return mix(c,np.tile(h2('#5a3028'),(*U.shape,1)),np.exp(-((np.abs(x)-.0055)/.0024)**2-((z-.399)/.0022)**2)*ss(-.35,-.36,y))
    hd_=b.blob((0,-.288,.418),(.055,.055,.056),[((0,-.334,.388),(.028,.032,.024)),((.030,-.306,.396),(.028,.024,.030)),((-.030,-.306,.396),(.028,.024,.030)),((0,-.326,.437),(.030,.013,.0075))],.012,'head',hc,22,18,(150,120),mu=10,mv=8)
    for sx in(1,-1): p_,n_=hd_.at((sx*.335,-.93,.05)); C_=p_-n_*.0042; b.marks.append((C_,.0086,h2('#7a4a3a'))); b.eye1(C_,.0086,nz(n_*.6+A([sx*.1,-1,0])),'#a8692e','round','head',sx)
    b.loft([(.245,.300,.010,.014,.014),(.230,.305,.056,.056,.056),(.150,.310,.086,.082,.088),(.030,.305,.082,.074,.090),(-.090,.312,.086,.074,.090),(-.165,.338,.066,.062,.070),(-.215,.368,.052,.050,.054),(-.255,.396,.044,.040,.042),(-.272,.406,.010,.010,.010)],bodyw(-.165,-.225,.030),coat,22,28,(230,230)); lg=lambda P,U,V:fur(P,U,V,mix(np.tile(dk,(*U.shape,1)),np.tile(gr,(*U.shape,1)),ss(.045,.13,P[...,2])),1.); sg=lambda P,U,V:np.tile(dk,(*U.shape,1))
    legs(b,[(.062,-.115,.300),(.078,-.105,.170),(.072,-.125,.040),(.072,-.140,.020),(.072,-.150,.012)],[(.060,.165,.300),(.088,.095,.180),(.074,.175,.050),(.074,.150,.020),(.074,.140,.012)],[(.036,.046),(.024,.027),(.017,.018),(.016,.018),(.015,.018)],[(.046,.066),(.032,.042),(.018,.022),(.017,.021),(.016,.021)],lg,foot=paw(.034,sg,None)); ear(b,(.054,-.280,.408),(.8,-.6,0),(.45,.35,.75),.030,.018,'#b98a74','#d9a58c'); T=[(0,.225,.340),(0,.29,.335),(0,.38,.270),(0,.46,.180),(0,.50,.130)]
    b.surf(sweep(T,lambda t:.020*(1-.35*t)*np.sqrt(np.clip(1-t**12,.02,1)),lambda t:.020*(1-.35*t)*np.sqrt(np.clip(1-t**12,.02,1)),up=(0,0,1)),8,10,lambda X:np.stack([np.where(k==BI['tail'],1-ss(.30,.38,X[:,1]),np.where(k==BI['tail2'],ss(.30,.38,X[:,1]),0)) for k in range(NB)],1),lambda P,U,V:fur(P,U,V,np.tile(gr*.8,(*U.shape,1)),1.2),(40,80)); b.pivots(bodyG=(0,0,0),body=(0,.03,.30),neck=(0,-.165,.335),head=(0,-.225,.375),tail=T[0],tail2=T[2])
def feather(P,U,V,c,k=1.): return c*(1+.06*k*np.sin(V*160+3*np.sin(U*40))+.05*k*n3(P,40,1))[...,None]
def birdleg(b,hip,knee,foot,r,col,toe=.022,ml=2):
    for S,s in(('L',1),('R',-1)):
        q=lambda p:A(p)*[s,1,1]; H,K_,F=q(hip),q(knee),q(foot); W=lambda X:np.stack([np.where(k==BI['legF'+S],1-ss(.01,-.01,(X[:,2]-K_[2])),np.where(k==BI['midF'+S],ss(.01,-.01,(X[:,2]-K_[2])),0)) for k in range(NB)],1); c=lambda P,U,V:np.tile(h2(col),(*U.shape,1))*(1+.10*np.sin(V*90))[...,None]; b.surf(sweep([H,(H+K_)/2,K_,(K_+F)/2,F],lambda t:np.interp(t,[0,.3,.5,1],[r*2.4,r*1.5,r,r*.9]),lambda t:np.interp(t,[0,.3,.5,1],[r*2.6,r*1.6,r,r*.9])),6,8,W,c,(24,40),ml=ml,mu=4,mv=4)
        for a in(-.55,0,.55,math.pi): d=A([math.sin(a),-math.cos(a),0]); l=toe*(.7 if a>3 else 1); b.surf(sweep([F+A([0,0,r]),F+d*l*.5+A([0,0,r*.9]),F+d*l+A([0,0,r*.3])],lambda t:r*.75*(1-.6*t),lambda t:r*.75*(1-.6*t)),4,3,'midF'+S,c,(10,10),ml=0,mu=4)
        b.pivots(**{'legF'+S:H,'midF'+S:K_,'footF'+S:F})
def wing(b,root,L,chord,col,fold,n=12,ml=2,thick=.007):
    """翅沿 x 展開；收翅由骨頭旋轉完成。後緣依羽片作弧形缺刻"""
    for S,s in(('L',1),('R',-1)):
        rt=A(root)*[s,1,1]
        def fn(U,V,s=s,rt=rt): v=np.clip(V,0,1); th=2*np.pi*U; c=chord*(1+.10*np.sin(np.pi*v)-.32*v**2.4)*np.sqrt(np.clip(1-np.clip((v-.86)/.15,0,1)**2,.02,1)); k=(1+np.cos(th))/2; sc=.075*np.abs(np.sin(np.pi*v*8.5))**.6; y=-.40*chord+.16*L*v**2+c*k*(1+sc*ss(.6,1.,k)); z=np.sin(th)*thick*(1-.6*v)*(1.3-k)+.05*c*np.sin(np.pi*k)+.05*L*v*(1-v); return rt+np.stack([s*v*L,y,z],-1)
        def cl(P,U,V): c=col(P,U,V); k=(1+np.cos(2*np.pi*U))/2; q=np.abs(((V*8.5)%1)-.5)*2; c=c*(1-.38*ss(.80,.99,q)*ss(.35,.55,k))[...,None]; r=np.abs((k*7+.5*(np.floor(V*17)%2))%1-.5)*2; return c*(1-.16*ss(.75,1.,r)*ss(.55,.40,k))[...,None]
        b.surf(fn,12,n,'wing'+S,cl,(110,110),ml=ml,mu=6,mv=5,tag='mem'); b.pivots(**{'wing'+S:rt})
@sp('lanxin',scale=1.75)
def magpie(b):   # 臺灣藍鵲：黑頭胸、寶藍身、紅嘴紅腳、黃眼、長尾黑白端斑
    bl,bk,wh=h2('#2f62b0'),h2('#16161c'),h2('#f5f2ea')
    def coat(P,U,V): y=P[...,1]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(bl,(*U.shape,1)); c=mix(c,c*0+h2('#5f8fcf'),ss(-.2,-.9,top)*.6); c=mix(c,c*0+bk,ss(-.035,-.055,y+.018*top)); return feather(P,U,V,c,.8)
    b.loft([(.105,.128,.008,.008,.008),(.090,.130,.024,.020,.022),(.040,.135,.038,.034,.040),(-.015,.145,.040,.038,.044),(-.060,.165,.032,.034,.036),(-.088,.190,.025,.026,.027),(-.112,.208,.026,.024,.024),(-.136,.210,.019,.017,.018),(-.148,.208,.009,.008,.009),(-.151,.207,.002,.002,.002)],bodyw(-.055,-.085,.016),coat,18,22,(160,160)); b.eyeon(-.124,.19,.0072,'#f0c62e','round',.40,rim='#0c0c10')
    bc=lambda P,U,V:np.tile(h2('#d8362a'),(*U.shape,1))*(1-.25*(np.abs(np.cos(2*np.pi*U))>.94))[...,None]; b.surf(sweep([(0,-.142,.208),(0,-.160,.207),(0,-.178,.200),(0,-.186,.192)],lambda t:.0078*(1-t)**.8+.0006,lambda t:.0098*(1-t)**.7+.0006,up=(0,-.2,1)),8,6,'head',bc,(24,30)); birdleg(b,(.018,.010,.115),(.020,.022,.062),(.020,.004,.004),.0034,'#d8362a',.024)
    def wc(P,U,V): c=np.tile(bl*.95,(*U.shape,1)); c=mix(c,c*0+h2('#23488a'),(np.sin(V*46)>.55)*.45); c=mix(c,c*0+wh,ss(.93,.96,V)*.9); return feather(P,U,V,c,.6)
    wing(b,(.030,-.045,.158),.185,.085,wc,1.3)
    for i in range(5):   # 層次尾羽
        L=(.34,.30,.24,.18,.13)[i]
        for s in((1,-1) if i else (1,)):
            a=s*i*.050; d=nz(A([math.sin(a),math.cos(a),-.16-.02*i])); o=A([s*i*.004,.085,.132-.0022*i])
            def tc(P,U,V): c=np.tile(bl,(*U.shape,1)); c=mix(c,c*0+bk,ss(.76,.79,V)); return mix(c,c*0+wh,ss(.88,.90,V))
            b.surf(lambda U,V,o=o,d=d,L=L:o+d*(V*L)[...,None]+A([1,0,0])*(np.cos(2*np.pi*U)*.0145*np.sin(np.pi*np.clip(.18+.77*V,0,1))**.5)[...,None]+A([0,0,1])*(np.sin(2*np.pi*U)*.0018-.05*L*V*V)[...,None],6,8,{'tail':1} if i>1 else {'tail2':1},tc,(20,90),ml=2 if i<2 else 1,mu=4,mv=4,tag='mem')
    b.pivots(bodyG=(0,0,0),body=(0,.02,.135),neck=(0,-.055,.160),head=(0,-.085,.192),tail=(0,.088,.130),tail2=(0,.088,.130))
@sp('zixiao',scale=1.9)
def whistler(b):   # 臺灣紫嘯鶇：全身濃紫藍、胸腹與小覆羽有金屬光澤鱗斑、暗紅眼、黑嘴黑腳；體長約 28 到 30 公分
    vi,dk,sh=h2('#262a68'),h2('#14163a'),h2('#5470d8')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(vi,(*U.shape,1)); c=mix(c,c*0+dk,ss(-.062,-.092,y)*.6+ss(.4,1.,top)*.18)
        u=U*26; v=y*118; o=np.floor(v)%2*.5; du=((u+o)%1-.5)*2; dv=(v%1-.5)*2; sp_=ss(.62,.25,np.hypot(du,dv*.9-.12)); br=ss(.35,-.35,top)*ss(-.088,-.060,y)*ss(.050,.015,y); c=mix(c,c*0+sh,sp_*br*.85); c=mix(c,c*0+h2('#3a48a8'),ss(.55,.9,n3(P,60,0))*.35)
        return feather(P,U,V,c,.7)
    b.loft([(.074,.098,.007,.006,.007),(.056,.100,.020,.018,.019),(.015,.104,.0335,.030,.033),(-.024,.115,.036,.034,.037),(-.053,.133,.029,.029,.030),(-.073,.150,.0225,.023,.023),(-.092,.160,.0212,.0195,.0195),(-.108,.160,.0155,.014,.014),(-.119,.158,.0075,.0065,.0075),(-.122,.157,.0015,.0015,.0015)],bodyw(-.048,-.074,.014),coat,18,22,(170,170)); b.eyeon(-.101,.1640,.0056,'#8e2418','round',.46,rim='#0a0a14')
    bk=lambda P,U,V:np.tile(h2('#17171d'),(*U.shape,1)); b.surf(sweep([(0,-.114,.1585),(0,-.131,.1575),(0,-.146,.1525)],lambda t:.0062*(1-t)**.8+.0006,lambda t:.0074*(1-t)**.7+.0006,up=(0,-.2,1)),8,6,'head',bk,(20,24)); birdleg(b,(.015,.012,.086),(.017,.023,.050),(.017,.004,.003),.0031,'#1a1a20',.024)
    def wc(P,U,V): c=np.tile(vi*.95,(*U.shape,1)); c=mix(c,c*0+h2('#3346b4'),ss(.34,.16,V)*.75); c=mix(c,c*0+dk,(np.sin(V*50)>.6)*.35); return feather(P,U,V,c,.6)
    wing(b,(.028,-.040,.128),.150,.072,wc,1.2)
    for i in range(5):   # 尾羽：中央略長，常突然張成扇形
        L=(.115,.113,.108,.100,.090)[i]
        for q in((1,-1) if i else (1,)):
            a=q*i*.085; d=nz(A([math.sin(a),math.cos(a),-.10-.012*i])); o=A([q*i*.0035,.060,.099-.0016*i])
            b.surf(lambda U,V,o=o,d=d,L=L:o+d*(V*L)[...,None]+A([1,0,0])*(np.cos(2*np.pi*U)*.0125*np.sin(np.pi*np.clip(.22+.66*V,0,1))**.5)[...,None]+A([0,0,1])*(np.sin(2*np.pi*U)*.0016-.03*L*V*V)[...,None],6,6,'tail' if i>1 else 'tail2',lambda P,U,V:feather(P,U,V,mix(np.tile(vi,(*U.shape,1)),np.tile(dk,(*U.shape,1)),ss(.55,1.,V)*.6),.5),(18,60),ml=2 if i<2 else 1,mu=4,mv=3,tag='mem')
    b.pivots(bodyG=(0,0,0),body=(0,.02,.105),neck=(0,-.048,.128),head=(0,-.074,.150),tail=(0,.062,.098),tail2=(0,.062,.098))
@sp('pheasant',scale=1.1)
def pheasant(b):   # 藍腹鷴雄鳥：藍黑金屬光、白冠白上背、白中央尾羽、紅肉垂、紅腳
    ink,wh,rd=h2('#1d2350'),h2('#f6f3ea'),h2('#c8281e')
    def coat(P,U,V): x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(ink,(*U.shape,1)); c=mix(c,c*0+h2('#3f63b8'),ss(.5,1.6,n3(P,34,0)+.6*top)*.6); c=mix(c,c*0+wh,ss(.72,.86,top)*ss(-.10,-.07,y)*ss(.045,.02,y)); c=mix(c,c*0+h2('#7a2a22'),ss(.55,.8,top)*ss(.03,.055,y)*ss(.13,.09,y)*.8); f=ss(1.,.75,np.hypot((y+.232)/.026,(z-.402)/.026)); c=mix(c,c*0+rd,f*(np.abs(x)>.012)); return feather(P,U,V,c,.8)
    b.loft([(.180,.220,.010,.010,.010),(.150,.225,.045,.036,.040),(.070,.225,.075,.062,.075),(-.030,.232,.078,.066,.080),(-.110,.262,.056,.058,.062),(-.155,.310,.036,.040,.040),(-.180,.355,.026,.028,.028),(-.206,.392,.027,.027,.026),(-.236,.402,.024,.021,.022),(-.256,.399,.012,.011,.012),(-.260,.398,.002,.002,.002)],bodyw(-.120,-.185,.025),coat,20,24,(180,180)); b.eyeon(-.236,.195,.0072,'#8a3a1c','round',.40); b.surf(sweep([(0,-.252,.400),(0,-.268,.398),(0,-.282,.388)],lambda t:.0085*(1-t)**.8+.0005,lambda t:.0095*(1-t)**.7+.0005,up=(0,-.2,1)),7,5,'head',lambda P,U,V:np.tile(h2('#cfc3a0'),(*U.shape,1)),(18,18)); [b.ball((s*.018,-.236,.380),(.007,.013,.018),'head',lambda P,U,V:np.tile(rd,(*U.shape,1)),8,6,(18,14)) for s in(1,-1)]
    b.surf(sweep([(0,-.222,.424),(0,-.200,.440),(0,-.165,.438)],lambda t:.008*(1-t)+.001,lambda t:.012*(1-t)+.001,up=(0,0,1)),6,5,'head',lambda P,U,V:np.tile(wh,(*U.shape,1)),(18,18)); birdleg(b,(.038,.020,.180),(.044,.050,.105),(.044,.018,.006),.0070,'#c8281e',.045); wc=lambda P,U,V:feather(P,U,V,mix(np.tile(ink,(*U.shape,1)),np.tile(h2('#2f7a6a'),(*U.shape,1)),(np.sin(V*30)>.5)*.35),.8); wing(b,(.062,-.075,.262),.190,.130,wc,1.35)
    for i in range(6):
        L=(.42,.36,.30,.25,.20,.16)[i]
        for s in((1,-1) if i else (1,)): a=s*i*.075; d=nz(A([math.sin(a),math.cos(a),.12-.10*i*.5])); o=A([s*i*.006,.160,.240-.005*i]); b.surf(lambda U,V,o=o,d=d,L=L:o+d*(V*L)[...,None]+A([1,0,0])*(np.cos(2*np.pi*U)*.0125*np.sin(np.pi*np.clip(.2+.75*V,0,1))**.5)[...,None]+A([0,0,1])*(np.sin(2*np.pi*U)*.016*np.sin(np.pi*np.clip(.2+.75*V,0,1))**.5-.28*L*V*V)[...,None],6,8,'tail',lambda P,U,V,i=i:feather(P,U,V,np.tile(wh if i==0 else ink,(*U.shape,1)),.5),(20,80),ml=2 if i<2 else 1,mu=4,mv=4,tag='mem')
    b.pivots(bodyG=(0,0,0),body=(0,.03,.23),neck=(0,-.120,.270),head=(0,-.188,.370),tail=(0,.160,.235),tail2=(0,.30,.24))
@sp('egret',scale=1.1)
def egret(b):   # 小白鷺：全白、黑嘴、黑腳黃趾
    wh=h2('#f7f6f0'); coat=lambda P,U,V:feather(P,U,V,np.tile(wh,(*U.shape,1)),.5)
    b.loft([(.190,.300,.008,.008,.008),(.150,.310,.030,.024,.026),(.060,.330,.050,.044,.050),(-.040,.355,.048,.044,.050),(-.100,.385,.030,.032,.032),(-.125,.430,.016,.018,.018),(-.105,.485,.0125,.0135,.0135),(-.100,.540,.0125,.0135,.0135),(-.128,.580,.016,.017,.016),(-.158,.588,.0165,.0155,.015),(-.182,.582,.009,.008,.008),(-.186,.581,.002,.002,.002)],lambda X:(lambda a,c:np.stack([np.where(k==1,1-a,np.where(k==2,a*(1-c),np.where(k==3,a*c,0))) for k in range(NB)],1))(ss(.385,.43,X[:,2]),ss(.535,.565,X[:,2])),coat,16,28,(120,180)); b.eye((.0120,-.160,.590),.0052,(1,-.4,.1),'#f2dc4a'); b.surf(sweep([(0,-.178,.583),(0,-.225,.574),(0,-.268,.562)],lambda t:.0056*(1-t)+.0006,lambda t:.0070*(1-t)+.0006,up=(0,0,1)),6,5,'head',lambda P,U,V:np.tile(h2('#26262a'),(*U.shape,1)),(18,24)); birdleg(b,(.020,.040,.290),(.024,.062,.160),(.024,.030,.006),.0052,'#26262a',.050); wing(b,(.040,-.060,.375),.260,.140,coat,1.35)
    b.surf(sweep([(0,.140,.312),(0,.200,.290),(0,.245,.265)],lambda t:.026*(1-.6*t),lambda t:.008*(1-.6*t),up=(0,0,1)),7,5,'tail',coat,(30,30)); b.pivots(bodyG=(0,0,0),body=(0,.03,.33),neck=(0,-.105,.395),head=(0,-.110,.560),tail=(0,.150,.310),tail2=(0,.22,.28))
@sp('beiwa',scale=1.25)
def frog(b):   # 臺北樹蛙：草綠背、黃白腹、黃虹膜、趾端吸盤；放大繪製。頭上頂小笳藶
    gn,ye=h2('#6fae3c'),h2('#f3e6a0'); 
    def coat(P,U,V): z=P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gn,(*U.shape,1)); c=mix(c,c*0+h2('#93c653'),ss(.4,1.4,n3(P,20,0))*.6); c=mix(c,c*0+h2('#4f8a30'),ss(1.4,2.2,n3(P,46,1))*.6); c=mix(c,c*0+ye,ss(-.12,-.38,top)); y=P[...,1]; return mix(c,c*0+h2('#355a22'),np.exp(-((z-(.0965+.10*(y+.168)-.9*(y+.168)**2))/.0017)**2)*ss(-.088,-.100,y))
    b.loft([(.1215,.0515,.001,.001,.001),(.120,.052,.012,.010,.010),(.105,.058,.042,.024,.028),(.050,.082,.066,.046,.052),(-.020,.110,.078,.056,.066),(-.080,.122,.080,.050,.062),(-.125,.116,.068,.038,.046),(-.155,.106,.043,.024,.030),(-.1665,.1005,.020,.013,.016),(-.170,.099,.001,.001,.001)],bodyw(-.045,-.075,.025),coat,22,20,(200,150)); 
    for s in(1,-1): b.ball((s*.050,-.098,.150),(.0265,.0275,.0265),'head',lambda P,U,V:mix(np.tile(gn,(*U.shape,1)),np.tile(h2('#8fc24f'),(*U.shape,1)),ss(.4,.1,V)),12,8,(40,30),ml=2)
    b.eye((.0585,-.107,.153),.0215,(1,-.62,.16),'#e8c23a','h'); lg=lambda P,U,V:mix(np.tile(gn,(*U.shape,1)),np.tile(ye,(*U.shape,1)),ss(.2,-.5,np.sin(2*np.pi*U))*.8)
    def pad(b_,p,sx,bone,q):
        for a in(-.7,-.1,.5): d=A([math.sin(a)*sx+sx*.25,-math.cos(a),0]); l=.036; e=p+d*l+A([0,0,.004]); b_.surf(sweep([p+A([0,0,.007]),p+d*l*.5+A([0,0,.007]),e],lambda t:.0045+0*t,lambda t:.0045+0*t),5,3,bone,lambda P,U,V:np.tile(h2('#a9cf5a'),(*U.shape,1)),(12,12),ml=1,mu=4); b_.ball(e,(.0095,.0095,.0055),bone,lambda P,U,V:np.tile(h2('#cfe07a'),(*U.shape,1)),8,5,(14,10))
    legs(b,[(.058,-.050,.090),(.092,-.035,.058),(.084,-.072,.020),(.082,-.082,.010),(.082,-.085,.007)],[(.050,.075,.070),(.112,-.005,.062),(.082,.092,.022),(.094,.040,.010),(.100,.020,.007)],[(.019,.021),(.014,.015),(.010,.010),(.009,.009),(.009,.009)],[(.027,.030),(.020,.022),(.012,.013),(.010,.011),(.010,.011)],lg,foot=pad,nv=14); wv='#c9a05c'
    b.surf(lambda U,V:(lambda r,z:np.stack([np.sin(2*np.pi*U)*r,-.055+np.cos(2*np.pi*U)*r,z],-1))(np.interp(V,[0,.45,.62,.75,.88,1],[.001,.060,.074,.077,.070,.001]),np.interp(V,[0,.45,.62,.75,.88,1],[.176,.174,.180,.189,.180,.180])),18,10,'head',lambda P,U,V:np.where((V<.80)[...,None],np.tile(h2(wv),(*U.shape,1))*(1+.16*np.sin(U*2*np.pi*26)*np.sin(V*70))[...,None],np.tile(h2('#4f5c2e'),(*U.shape,1))*(1+.30*n3(P,120,0))[...,None]),(90,60),ml=2,mu=8,mv=5,vs=[0,.2,.45,.62,.75,.80,.88,1.],tag='tray'); b.pivots(bodyG=(0,0,0),body=(0,.02,.08),neck=(0,-.045,.105),head=(0,-.060,.112),tail=(0,.11,.05),tail2=(0,.11,.05))
@sp('hukong',scale=1.35)
def turtle(b):   # 柴棺龜：褐甲中稜、眼後黃綠縱帶、淡色腹甲邊；背上一口小壺穴
    sh,ye=h2('#6f6248'),h2('#d9cf6a')
    def carap(U,V): r=np.sin(np.pi/2*np.clip(V,0,1)); th=2*np.pi*U; x=np.sin(th)*r*.108*(1+.06*np.cos(th)); y=np.cos(th)*r*.140+.012; z=.052+.070*np.sqrt(np.clip(1-r**2.6,0,1))+.006*np.exp(-(x/.010)**2)*(r<.97); return np.stack([x,y,z],-1)
    def cc(P,U,V):
        x,y=P[...,0],P[...,1]; r=np.sin(np.pi/2*V); im=np.tile(sh,(*U.shape,1)); im=mix(im,im*0+h2('#8d7d5a'),ss(.3,1.4,n3(P,30,0))*.6); a=np.minimum(np.abs(((y+.01)/.052)%1-.5)*2*(np.abs(x)<.034)+(np.abs(x)>=.034),1); e=np.exp(-((1-a)/.10)**2)*(np.abs(x)<.034); e=np.maximum(e,np.exp(-((np.abs(x)-.034)/.0024)**2)*(r<.80)); e=np.maximum(e,np.exp(-((r-.82)/.016)**2)); an=np.abs(((U*4-.5)*1.)%1-.5)*2; e=np.maximum(e,np.exp(-((1-an)/.05)**2)*(r<.82)*(np.abs(x)>.034)*.9); rm=np.abs(((U*24)%1)-.5)*2; e=np.maximum(e,np.exp(-((1-rm)/.10)**2)*(r>.82)*.9); im=mix(im,im*0+h2('#3a3224'),e*.8); return mix(im,im*0+h2('#7f8f52'),ss(.9,1.9,n3(P,22,2))*.5)
    b.surf(carap,28,12,'body',cc,(200,110),mu=14,mv=5); b.surf(lambda U,V:np.stack([np.sin(2*np.pi*U)*(.108*(1+.06*np.cos(2*np.pi*U)))*(1-V*.98),np.cos(2*np.pi*U)*.140*(1-V*.98)+.012,.052-.020*np.sin(np.pi/2*np.clip(V*1.6,0,1))],-1),24,5,'body',lambda P,U,V:mix(np.tile(h2('#d8cda0'),(*U.shape,1)),np.tile(h2('#4a3f2c'),(*U.shape,1)),np.exp(-((V-.12)/.05)**2)*.7),(80,30),mu=12,mv=2)
    st=h2('#a39a86')   # 壺穴
    b.surf(lambda U,V:(lambda r,z:np.stack([np.sin(2*np.pi*U)*r,.012+np.cos(2*np.pi*U)*r,z],-1))(np.interp(V,[0,.25,.5,.75,1],[.060,.058,.048,.040,.034]),np.interp(V,[0,.25,.5,.75,1],[.108,.130,.137,.130,.112])),20,8,'body',lambda P,U,V:np.tile(st,(*U.shape,1))*(1+.10*n3(P,60,1))[...,None],(90,40),mu=10,mv=4); b.surf(lambda U,V:np.stack([np.sin(2*np.pi*U)*.040*V,.012+np.cos(2*np.pi*U)*.040*V,.1215+0*V],-1),16,2,'body',lambda P,U,V:mix(np.tile(h2('#3f8a94'),(*U.shape,1)),np.tile(h2('#a9dcd8'),(*U.shape,1)),np.exp(-((V-.8)/.10)**2)*.7+ss(.35,.2,np.hypot(P[...,0]+.012,P[...,1]-.002)/.03)*.5),(40,30),mu=8)
    def hc(P,U,V): x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(h2('#6d6a4e'),(*U.shape,1)); c=mix(c,c*0+h2('#d6cc94'),ss(-.35,-.8,top)); a=np.abs(2*np.pi*(U-.5)); return mix(c,c*0+ye,np.exp(-((a-1.35)/.20)**2)*ss(-.215,-.195,y)*.95)
    b.loft([(-.090,.060,.026,.022,.022),(-.130,.070,.024,.021,.021),(-.165,.084,.024,.022,.021),(-.195,.090,.026,.022,.020),(-.225,.086,.020,.015,.016),(-.243,.080,.009,.008,.009),(-.247,.079,.002,.002,.002)],bodyw(-.110,-.160,.02),hc,14,14,(110,90),main=False); b.eyeon(-.214,.17,.0078,'#c9b83a','h',.40); lg=lambda P,U,V:np.tile(h2('#5f5a44'),(*U.shape,1))*(1+.14*n3(P,70,1))[...,None]; legs(b,[(.066,-.070,.048),(.098,-.092,.036),(.112,-.108,.018),(.115,-.116,.010),(.116,-.120,.007)],[(.066,.088,.048),(.096,.110,.036),(.108,.128,.018),(.110,.132,.010),(.111,.134,.007)],[(.022,.022),(.018,.018),(.014,.015),(.015,.015),(.013,.014)],[(.022,.022),(.018,.019),(.014,.016),(.015,.016),(.013,.015)],lg,foot=paw(.016,lg,.012,'#cbb98a'),nv=10,wh=(40,60)); b.surf(sweep([(0,.140,.046),(0,.170,.034),(0,.195,.026)],lambda t:.010*(1-t)+.001,lambda t:.009*(1-t)+.001,up=(0,0,1)),6,4,'tail',lg,(16,20)); b.pivots(bodyG=(0,0,0),body=(0,0,.06),neck=(0,-.100,.062),head=(0,-.158,.080),tail=(0,.140,.046),tail2=(0,.170,.034))
@sp('dengying',scale=1.25)
def firefly(b):   # 黑翅螢：橙紅前胸、黑翅鞘、腹端發光器；放大繪製
    bk,og=h2('#241f22'),h2('#e0762e'); ink=lambda P,U,V:np.tile(bk,(*U.shape,1))*(1+.25*np.sin(np.cos(2*np.pi*U)*24))[...,None]
    b.loft([(.140,.090,.010,.008,.010),(.125,.090,.028,.018,.024),(.080,.092,.036,.024,.030),(.020,.095,.036,.024,.028),(-.030,.098,.030,.022,.024)],'body',lambda P,U,V:mix(np.tile(h2('#6a5038'),(*U.shape,1)),np.tile(h2('#e8f08a'),(*U.shape,1)),ss(.060,.075,P[...,1])),14,12,(90,80)); 
    for S,s in(('L',1),('R',-1)): b.surf(lambda U,V,s=s:np.stack([s*(.002+.040*np.sin(np.pi*np.clip(U,0,1))**.7*np.sin(np.pi*np.clip(.16+.80*V,0,1))**.6*1.),-.030+.185*V+0*U,.112+.018*np.sin(np.pi*np.clip(U*.5,0,1))-.020*(U)**2-.018*V**2],-1),7,8,'wing'+S,ink,(60,70),closed=False,mu=4,mv=4,tag='mem'); b.surf(lambda U,V,s=s:np.stack([s*(.002+.050*np.sin(np.pi*np.clip(U*.5,0,1))*np.sin(np.pi*np.clip(.16+.80*V,0,1))**.6),-.030+.175*V+0*U,.108-.012*U-.016*V**2],-1),5,5,'wing'+S,lambda P,U,V:np.tile(h2('#5a4a44'),(*U.shape,1)),(20,20),closed=False,mu=3,mv=3,tag='mem',ml=1); b.pivots(**{'wing'+S:(s*.006,-.025,.112)})
    b.ball((0,-.055,.102),(.040,.034,.022),'neck',lambda P,U,V:np.tile(og,(*U.shape,1))*(1-.25*np.exp(-(P[...,0]/.004)**2))[...,None],14,8,(50,36),ml=2); b.ball((0,-.092,.096),(.026,.022,.019),'head',lambda P,U,V:np.tile(bk*1.2,(*U.shape,1)),12,8,(36,28),ml=2); b.eye((.020,-.098,.098),.0145,(1,-.7,.15),'#3a302e')
    for s in(1,-1):
        b.surf(sweep([(s*.010,-.108,.108),(s*.030,-.150,.140),(s*.060,-.180,.142)],lambda t:.0030*(1-.4*t),lambda t:.0030*(1-.4*t)),5,7,'head',ink,(12,24),ml=1,mu=4)
        for k,y in enumerate((-.050,-.005,.040)): b.surf(sweep([(s*.022,y,.080),(s*.052,y-.012+k*.012,.066),(s*.066,y-.016+k*.020,.022)],lambda t:.0040*(1-.5*t),lambda t:.0040*(1-.5*t)),5,5,'body',ink,(12,16),ml=1,mu=4)
    b.pivots(bodyG=(0,0,0),body=(0,0,.09),neck=(0,-.035,.098),head=(0,-.080,.097),tail=(0,.10,.09),tail2=(0,.12,.09))
@sp('buffalo',scale=1.0)
def buffalo(b):   # 臺灣水牛：灰黑、寬後彎角、頸下白月紋
    gr=h2('#5b5653')
    def coat(P,U,V): x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(gr,(*U.shape,1)); c=mix(c,c*0+h2('#7d746c'),ss(-.1,-.9,top)*.5); c=mix(c,c*0+h2('#8a7a64'),ss(.6,1.6,n3(P,3.2,0))*.45); c=mix(c,c*0+h2('#cfc6b6'),np.exp(-((y+.70-.10*top)/.034)**2)*ss(-.35,-.75,top)*.6); return mix(c,c*0+h2('#2c2827'),ss(-1.42,-1.52,y)*.8)*(1+.05*n3(P*A([60,14,40]),1.,1))[...,None]
    b.loft([(1.02,1.02,.02,.03,.03),(.98,1.04,.20,.18,.20),(.80,1.04,.35,.26,.40),(.40,.96,.41,.27,.50),(-.10,.94,.41,.30,.49),(-.48,1.00,.32,.30,.44),(-.72,1.08,.22,.22,.32),(-.92,1.13,.17,.17,.21),(-1.08,1.13,.165,.145,.18),(-1.26,1.02,.124,.116,.142),(-1.43,.90,.110,.104,.108),(-1.53,.835,.108,.092,.082),(-1.578,.806,.082,.064,.056),(-1.592,.798,.012,.012,.012)],bodyw(-.70,-.98,.12),coat,24,30,(240,240)); lg=lambda P,U,V:np.tile(gr*.95,(*U.shape,1))*(1+.05*n3(P*A([60,30,14]),1.,1))[...,None]
    def hoof(b_,p,sx,bone,q): b_.ball(p+A([0,-.02,.035]),(.075,.095,.050),bone,lambda P,U,V:np.tile(h2('#2a2625'),(*U.shape,1)),9,5,(24,18),ml=1)
    legs(b,[(.20,-.44,.88),(.21,-.40,.58),(.18,-.43,.32),(.18,-.42,.12),(.18,-.44,.05)],[(.21,.74,.93),(.25,.60,.60),(.20,.83,.38),(.19,.77,.12),(.19,.75,.05)],[(.13,.21),(.095,.120),(.066,.072),(.058,.064),(.070,.080)],[(.16,.26),(.115,.165),(.064,.084),(.058,.066),(.070,.080)],lg,foot=hoof); b.eyeon(-1.20,.175,.032,'#3a261a','h',.40); ear(b,(.140,-1.02,1.10),(.2,-.95,.1),(1.,.20,-.12),.24,.066,'#4f4a47','#8d7a70'); nose(b,(0,-1.574,.832),(.088,.030,.050),'#2a2424'); T=[(0,1.00,1.10),(0,1.07,.98),(0,1.08,.75),(0,1.06,.52)]; b.surf(sweep(T,lambda t:np.interp(t,[0,.7,.8,1],[.034,.018,.040,.006]),lambda t:np.interp(t,[0,.7,.8,1],[.034,.018,.040,.006]),up=(0,1,0)),7,10,'tail',lg,(24,60))
    for s in(1,-1): b.surf(sweep([(s*.05,-1.02,1.215),(s*.20,-1.00,1.245),(s*.42,-.90,1.265),(s*.60,-.66,1.310),(s*.62,-.40,1.380),(s*.50,-.20,1.450)],lambda t:.066*(1-t**1.6)+.006,lambda t:.050*(1-t**1.6)+.005,up=(0,0,1)),9,15,'head',lambda Q,U,V:mix(np.tile(h2('#4a443e'),(*U.shape,1)),np.tile(h2('#7d7468'),(*U.shape,1)),ss(.5,1.,V)*.8)*(1-.22*(np.sin(V*95)>.45)*ss(.75,.2,V))[...,None],(30,90),ml=2,mu=6,mv=5,tag='horn')
    b.pivots(bodyG=(0,0,0),body=(0,.1,.97),neck=(0,-.70,1.08),head=(0,-.98,1.17),tail=T[0],tail2=T[2])
@sp('rooster',scale=1.0)
def rooster(b,cock=True):   # 土雞：公雞金紅頸羽、墨綠鐮尾、單冠；母雞麻褐
    br,gd,bk,rd=h2('#8a4424' if cock else '#8d6238'),h2('#d98f34' if cock else '#a8793f'),h2('#1d2a26'),h2('#c5301f')
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(br,(*U.shape,1)); sc=np.abs(np.sin(y*150+np.sin(U*70)*.8)); c=mix(c,c*.62,sc**6*.5) if cock else mix(c,c*0+h2('#3d2a1c'),(sc**3)*.55)
        c=mix(c,c*0+(bk if cock else h2('#c2a06a')),ss(.10,-.45,top)*ss(.12,.0,y)*(.9 if cock else .6)); c=mix(c,c*0+gd,ss(-.055,-.085,y)*ss(-.45,.05,top)); c=mix(c,c*.70,ss(.25,.9,np.sin(U*88))*ss(-.05,-.09,y)*.5); f=ss(1.,.7,np.hypot((y+.176)/.020,(z-.392)/.024)); return feather(P,U,V,mix(c,c*0+rd,f*(np.abs(x)>.008)*.95),.9)
    b.loft([(.128,.262,.008,.008,.008),(.108,.262,.034,.030,.034),(.050,.246,.060,.050,.064),(-.018,.240,.064,.054,.072),(-.076,.262,.052,.052,.062),(-.112,.300,.036,.040,.044),(-.130,.340,.027,.028,.030),(-.150,.378,.022,.023,.023),(-.174,.392,.021,.020,.021),(-.194,.390,.013,.012,.013),(-.200,.389,.003,.003,.003)],bodyw(-.088,-.140,.022),coat,18,24,(170,170)); b.eyeon(-.178,.20,.0056,'#d8791e','round',.40)
    b.surf(sweep([(0,-.192,.390),(0,-.210,.387),(0,-.222,.379)],lambda t:.0065*(1-t)**.8+.0005,lambda t:.0075*(1-t)**.7+.0005,up=(0,-.2,1)),7,5,'head',lambda P,U,V:np.tile(h2('#c9a552'),(*U.shape,1)),(16,16)); q=1. if cock else .5
    rc=lambda P,U,V:np.tile(rd,(*U.shape,1)); b.surf(lambda U,V:np.stack([np.cos(2*np.pi*U)*.0042*np.sin(np.pi*np.clip(.06+.90*V,0,1)),-.198+.062*V-.004*np.sin(2*np.pi*U),.402+np.where(np.sin(2*np.pi*U)<0,np.sin(2*np.pi*U)*.016,np.sin(2*np.pi*U))*np.where(np.sin(2*np.pi*U)<0,1.,1.)*np.where(np.sin(2*np.pi*U)<0,1.,.011+.018*q*np.abs(np.sin(V*np.pi*3.6))**.7)*np.sin(np.pi*np.clip(.10+.84*V,0,1))**.4],-1),8,14,'head',rc,(20,30),mu=6,mv=7)
    [b.ball((s*.010,-.190,.362 if cock else .369),(.0052,.0085,.017*q+.003),'head',rc,7,5,(12,12)) for s in(1,-1)]
    birdleg(b,(.030,.010,.200),(.034,.034,.105),(.034,.006,.005),.0058,'#b99a4a',.036); wc=lambda P,U,V:feather(P,U,V,mix(mix(np.tile(br,(*U.shape,1)),np.tile(gd*.8,(*U.shape,1)),ss(.35,.15,V)*.6),np.tile(bk if cock else br*.6,(*U.shape,1)),ss(.45,.62,V)*.85),.8); wing(b,(.048,-.062,.268),.150,.104,wc,1.35)
    for i in range(7 if cock else 4):
        L=(.25,.24,.21,.18,.15,.13,.12)[i] if cock else (.10,.095,.085,.075)[i]
        for s in((1,-1) if i else (1,)): a=s*i*(.060 if cock else .10); d=nz(A([math.sin(a),math.cos(a)*(.62 if cock else .80),(.95-.13*i) if cock else .62-.04*i])); o=A([s*i*.005,.108,.268-.004*i]); dr=(1.05 if cock else .10); b.surf(lambda U,V,o=o,d=d,L=L:o+d*(V*L)[...,None]+A([0,1,0])*(L*.42*V*V*(1. if cock else .1))[...,None]+A([1,0,0])*(np.cos(2*np.pi*U)*.0032)[...,None]+A([0,-.55,.83])*(np.sin(2*np.pi*U)*.0135*np.sin(np.pi*np.clip(.2+.76*V,0,1))**.5)[...,None]-A([0,0,1])*(dr*L*V**2.2)[...,None],6,9,'tail',lambda P,U,V,i=i:feather(P,U,V,np.tile(mix(bk,h2('#2d5a4a'),.35+.3*(i%2)) if cock else br*.7,(*U.shape,1)),.5),(18,60),ml=2 if i<3 else 1,mu=4,mv=4,tag='mem')
    b.pivots(bodyG=(0,0,0),body=(0,.02,.25),neck=(0,-.088,.285),head=(0,-.142,.372),tail=(0,.108,.268),tail2=(0,.20,.32))
@sp('hen',scale=.88)
def hen(b): rooster(b,False)
@sp('dog',scale=1.0)
def dog(b):   # 臺灣土狗：楔形臉、立耳、細腰、鐮刀尾
    tn,lt,dk=h2('#b07c46'),h2('#e3cba0'),h2('#3a2a20')
    def coat(P,U,V): x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(tn,(*U.shape,1)); c=mix(c,c*0+h2('#8a5a30'),ss(.45,1.,top)*.55); c=mix(c,c*0+lt,ss(-.30,-.80,top)*.85); c=mix(c,c*0+lt,ss(-.05,-.5,top)*ss(-.36,-.42,y)*.7); c=mix(c,c*0+dk,ss(-.440,-.505,y)*.78); return fur(P,U,V,c,.40)
    b.loft([(.285,.400,.010,.012,.012),(.268,.405,.050,.048,.055),(.200,.415,.078,.062,.080),(.090,.408,.076,.064,.064),(-.040,.396,.084,.074,.096),(-.150,.405,.090,.082,.112),(-.215,.442,.080,.084,.096),(-.260,.490,.069,.072,.074),(-.298,.530,.062,.061,.062),(-.338,.554,.065,.057,.059),(-.382,.555,.061,.051,.055),(-.418,.539,.047,.037,.047),(-.458,.525,.037,.027,.039),(-.498,.519,.032,.0235,.033),(-.522,.517,.023,.0175,.023),(-.531,.516,.005,.005,.005)],bodyw(-.205,-.305,.045),coat,24,34,(230,250))
    lg=lambda P,U,V:fur(P,U,V,mix(np.tile(lt*.96,(*U.shape,1)),np.tile(tn,(*U.shape,1)),ss(.05,.17,P[...,2])),.40); sg=lambda P,U,V:np.tile(lt*.9,(*U.shape,1))
    legs(b,[(.066,-.150,.360),(.074,-.124,.245),(.066,-.146,.130),(.066,-.148,.045),(.066,-.154,.015)],[(.070,.195,.380),(.084,.148,.240),(.070,.226,.135),(.068,.206,.045),(.068,.199,.015)],[(.036,.062),(.027,.033),(.0185,.0205),(.0165,.0185),(.0175,.0225)],[(.046,.082),(.032,.046),(.0185,.0245),(.0165,.0195),(.0175,.0225)],lg,foot=paw(.026,sg,.010,'#2a2320')); b.mouth=(-.515,2.0,.09); b.eyeon(-.400,.150,.0118,'#4a2a14','round',.42,tilt=(0,-.30,.05)); b.earon(-.335,.120,.074,.037,'#8a5a30','#d9b08c',out=(.62,-.74,.2),up=(.34,.02,1.)); nose(b,(0,-.529,.526),(.0150,.010,.0120),'#1d1719')
    TL=[(0,.272,.432),(0,.325,.485),(0,.345,.565),(0,.300,.630),(0,.235,.640)]; T=A(TL,float)
    def tw_(X): d=ss(.50,.60,X[:,2]); W=np.zeros((len(X),NB)); W[:,BI['tail']]=1-d; W[:,BI['tail2']]=d; return W
    b.surf(sweep(TL,lambda t:np.interp(t,[0,.12,.5,.88,1],[.022,.027,.030,.022,.004]),lambda t:np.interp(t,[0,.12,.5,.88,1],[.022,.027,.030,.022,.004]),up=(1,0,0)),12,14,tw_,lambda P,U,V:fur(P,U,V,mix(np.tile(tn,(*U.shape,1)),np.tile(lt,(*U.shape,1)),ss(.55,1.,V)*.8),1.4),(60,120)); b.pivots(bodyG=(0,0,0),body=(0,.03,.40),neck=(0,-.205,.455),head=(0,-.305,.535),tail=TL[0],tail2=TL[2])
@sp('pig',scale=.92)
def pig(b):   # 清代常見的黑豬：垂耳、皺臉、凹背大腹
    bk=h2('#3a3434')
    def coat(P,U,V): x,y,z=P[...,0],P[...,1],P[...,2]; top=np.cos(2*np.pi*(U-.5)); c=np.tile(bk,(*U.shape,1)); c=mix(c,c*0+h2('#6a5c56'),ss(-.2,-.9,top)*.5); w=np.abs(np.sin((y+z*.55+.012*n3(P,16.,0))*62))**7*ss(-.55,-.60,y)*ss(-.70,-.66,y)*ss(-.1,.5,top); c=c*(1-.30*w)[...,None]; return mix(c,c*0+h2('#8a7360'),ss(.8,1.9,n3(P,5.,0))*ss(-.1,-.7,top)*.5)*(1+.06*n3(P*A([90,20,60]),1.,1))[...,None]
    b.loft([(.500,.360,.020,.030,.030),(.472,.370,.130,.110,.130),(.360,.375,.200,.150,.200),(.100,.345,.225,.140,.240),(-.150,.345,.215,.155,.230),(-.340,.382,.182,.158,.192),(-.440,.396,.163,.147,.168),(-.520,.384,.143,.122,.148),(-.590,.348,.110,.090,.118),(-.640,.318,.083,.064,.088),(-.685,.299,.068,.051,.066),(-.715,.293,.063,.047,.058),(-.728,.292,.055,.041,.050),(-.732,.292,.005,.005,.005)],bodyw(-.335,-.455,.07),coat,24,30,(230,230))
    lg=lambda P,U,V:np.tile(bk*.95,(*U.shape,1))*(1+.06*n3(P*A([90,50,20]),1.,1))[...,None]
    def hoof(b_,p,sx,bone,q): [b_.ball(p+A([s*.013,-.012,.018]),(.016,.030,.024),bone,lambda P,U,V:np.tile(h2('#1f1b1b'),(*U.shape,1)),7,5,(14,12),ml=1) for s in(1,-1)]
    legs(b,[(.115,-.300,.300),(.122,-.282,.200),(.110,-.302,.110),(.110,-.300,.050),(.110,-.306,.022)],[(.120,.340,.320),(.142,.300,.200),(.116,.380,.120),(.112,.362,.050),(.112,.356,.022)],[(.070,.100),(.054,.064),(.038,.042),(.033,.036),(.034,.038)],[(.088,.135),(.066,.084),(.041,.048),(.034,.037),(.034,.038)],lg,foot=hoof); b.eyeon(-.592,.140,.0120,'#2a1a14','round',.46); ear(b,(.098,-.478,.488),(.40,-.62,.65),(.42,-.80,-.42),.200,.092,'#332d2d','#5e4b48'); b.ball((0,-.731,.293),(.056,.011,.045),'head',lambda P,U,V:mix(np.tile(h2('#6e5a57'),(*U.shape,1)),np.tile(h2('#1c1616'),(*U.shape,1)),ss(1.,.6,np.hypot((np.abs(P[...,0])-.020)/.0095,(P[...,2]-.295)/.0140))),14,9,(40,30),ml=1)
    TL=[(0,.490,.400),(.012,.540,.385),(-.010,.560,.340),(.008,.555,.290)]; b.surf(sweep(TL,lambda t:.014*(1-.7*t),lambda t:.014*(1-.7*t),up=(1,0,0)),6,9,'tail',lg,(20,40)); b.pivots(bodyG=(0,0,0),body=(0,.05,.35),neck=(0,-.335,.390),head=(0,-.460,.400),tail=TL[0],tail2=TL[2])
# ---- 霧里薛：溪流之靈。頭依傳統龍形（鹿角、牛耳、鬃、鬚、鯉鱗），角是漂流木，鬃是水花
WT=dict(dp='#1f5468',md='#4b95a3',lt='#a9d3d2',cr='#eef2e2',fm='#f4faf6',wd='#94724a',ms='#7f9a55')
def fsc(a,bb):   # 覆瓦鱗：回傳鱗緣的暗度
    i=np.floor(bb); fx=np.abs(((a+.5*(i%2))%1)-.5)*2; fy=bb%1; r=np.hypot(fx*.92,1-fy*.92); return ss(.74,1.0,r)
def wlock(b,P0,D,L,w,cv=(0,0,0),bone='head',root=WT['md'],tip=WT['fm'],ml=2,n=9,up=None):
    P0,D,cv=A(P0,float),nz(A(D,float)),A(cv,float); P=[P0-D*L*.06,P0+D*L*.30+cv*L*.10,P0+D*L*.66+cv*L*.46,P0+D*L*.95+cv*L*1.0]; pr=lambda t:np.maximum(np.sin(np.pi*np.clip(.16+.83*t,0,1))**.75,.02)
    b.surf(sweep(P,lambda t:w*pr(t),lambda t:w*.34*pr(t),up=up if up is not None else tuple(nz(P0*A([1,.2,1])+A([0,0,1e-3])))),6,n,bone,lambda Q,U,V:mix(np.tile(h2(root),(*U.shape,1)),np.tile(h2(tip),(*U.shape,1)),ss(.12,.62,V+.10*np.sin(U*2*np.pi*3)))*(1-.10*(np.sin(U*2*np.pi*4+V*5)>.4))[...,None],(24,60),ml=ml,mu=4,mv=4,tag='mane')
@sp('longtou',scale=1.0)
def dragonhead(b):
    dp,md,lt,cr=[h2(WT[k]) for k in('dp','md','lt','cr')]
    def coat(P,U,V):
        x,y,z=P[...,0],P[...,1],P[...,2]; an=2*np.pi*(U-.5); top=np.cos(an); c=np.tile(md,(*U.shape,1)); c=mix(c,c*0+dp,ss(.15,.95,top)*.80); c=mix(c,c*0+lt,ss(.05,-.35,top)*.75); c=mix(c,c*0+cr,ss(-.35,-.72,top)); c=mix(c,c*0+dp,ss(-.666,-.678,y))
        s_=fsc(an*2.6,y*13.); c=mix(c,c*.62,s_*ss(-.16,.02,y)*ss(-.45,-.15,top)*.85); br=np.abs(((y*13.)%1)-.5)*2; c=mix(c,c*.80,ss(.80,1.,br)*ss(-.50,-.70,top)*ss(-.2,.0,y)); c=mix(c,c*0+dp*.75,np.exp(-((np.abs(x)-.150)**2+(y+.235)**2+(z-.150)**2)/.0050)*.55); c=mix(c,c*0+h2('#dfeee6'),np.exp(-((np.abs(x)-.09)**2+(y+.36)**2+(z-.105)**2)/.0016)*.45); return c*(1+.035*n3(P,26.,0)+.03*n3(P,70.,1))[...,None]
    E=lambda c,r:(lambda q,c=A(c,float),r=A(r,float):np.linalg.norm(q-c,axis=-1)*(1-1/(np.linalg.norm((q-c)/r,axis=-1)+1e-6)))
    for s in(1,-1): b.LG+=[E((s*.118,-.175,.182),(.066,.120,.062)),E((s*.080,-.590,.050),(.052,.062,.052)),E((s*.190,.030,-.045),(.075,.130,.110)),E((s*.090,-.400,.090),(.028,.140,.030))]
    b.LG+=[E((0,-.545,-.120),(.085,.075,.050)),E((0,-.10,.215),(.080,.20,.062)),E((0,-.640,.030),(.075,.050,.040))]; b.k=.075
    b.loft([(.520,.000,.170,.170,.170),(.400,.015,.180,.180,.180),(.230,.040,.208,.208,.190),(.080,.062,.236,.214,.200),(-.070,.064,.226,.200,.196),(-.200,.046,.190,.166,.176),(-.320,.016,.150,.120,.146),(-.440,-.004,.134,.094,.130),(-.545,-.006,.146,.098,.124),(-.615,-.016,.128,.086,.104),(-.660,-.030,.086,.056,.072),(-.682,-.036,.012,.012,.012)],'head',coat,40,42,(250,250),ao=.25); b.mouth=(-.150,1.98,.085)
    nose(b,(0,-.672,.018),(.062,.030,.034),'#163a46')
    b.eyeon(-.238,.128,.0500,'#f0b030','v',.46,rim='#14303a',tilt=(.1,-.45,.05))
    for s in(1,-1):
        for y,z,l in((-.560,-.040,.085),(-.470,-.050,.050),(-.390,-.052,.044),(-.315,-.052,.038)): b.surf(sweep([(s*(.118 if y<-.5 else .128),y,z+.012),(s*(.128 if y<-.5 else .136),y-.004,z-l*.5),(s*(.122 if y<-.5 else .132),y+.010,z-l)],lambda t,l=l:l*.20*(1-t)**.8+.0008,lambda t,l=l:l*.24*(1-t)**.8+.0008,up=(s,0,0)),6,5,'head',lambda P,U,V:np.tile(h2('#f3ead2'),(*U.shape,1)),(12,16),ml=1)
        b.ball((s*.088,-.640,.052),(.020,.016,.016),'head',lambda P,U,V:np.tile(h2('#143642'),(*U.shape,1)),8,6,(16,14),ml=1)
    wood=lambda P,U,V:mix(np.tile(h2(WT['wd']),(*U.shape,1)),np.tile(h2('#d8c39a'),(*U.shape,1)),ss(.55,1.,V)*.9)*(1-.22*(np.sin(U*2*np.pi*5+V*9)>.35)-.10*(np.sin(V*60+U*6)>.7))[...,None]
    for s in(1,-1):   # 漂流木的角
        for P,r,nv in(([(s*.100,.050,.220),(s*.150,.170,.400),(s*.250,.330,.560),(s*.330,.560,.660),(s*.330,.800,.820)],.044,18),([(s*.140,.140,.370),(s*.135,.060,.500),(s*.160,.010,.620),(s*.150,.020,.720)],.027,9),([(s*.240,.310,.545),(s*.380,.330,.640),(s*.480,.400,.740),(s*.520,.500,.860)],.027,10),([(s*.330,.560,.660),(s*.270,.590,.790),(s*.275,.650,.920)],.020,7)): b.surf(sweep(P,lambda t,r=r:r*(1-.80*t**1.3)+.003,lambda t,r=r:r*(1-.80*t**1.3)+.003,up=(0,1,0)),9,nv,'head',wood,(40,100),ml=2,mu=5,mv=5,tag='horn')
        for c,r in(((s*.148,.165,.395),(.050,.050,.034)),((s*.250,.330,.560),(.042,.042,.030)),((s*.108,.066,.246),(.060,.056,.034))): b.ball(c,r,'head',lambda P,U,V:np.tile(h2(WT['ms']),(*U.shape,1))*(1+.16*n3(P,60.,0))[...,None],9,6,(24,20),ml=1,tag='horn')
        b.surf(sweep([(s*.115,-.600,.020),(s*.200,-.720,.090),(s*.360,-.690,.060),(s*.500,-.430,-.080),(s*.560,-.050,-.060),(s*.700,.330,.090),(s*.900,.640,.080)],lambda t:.0150*(1-t)**.8+.0016,lambda t:.0150*(1-t)**.8+.0016,up=(0,0,1)),6,26,'head',lambda P,U,V:mix(np.tile(h2(WT['lt']),(*U.shape,1)),np.tile(h2(WT['fm']),(*U.shape,1)),ss(.2,.7,V)),(14,90),ml=2,mu=4,mv=9,tag='mane')
    ear(b,(.196,.075,.140),(.45,-.80,.25),(.88,.42,.20),.270,.078,WT['md'],'#e9d6c6')
    R=np.random.default_rng(5)
    for i in range(8): y=-.06+i*.075; wlock(b,(0,y,.262-.35*max(0,y-.2)),(0,.62,.80),.34+.05*(i%2),.042,(0,.9,-.55),ml=2 if i%2==0 else 1,up=(1,0,0))
    for lay,(y,r0,L,k) in enumerate(((.180,.205,.50,9),(.300,.192,.62,10),(.420,.184,.70,9))):
        for i in range(k):
            a=(-1+2*(i+.5*(lay%2)+.25)/k)*2.35; o=A([math.sin(a),0,math.cos(a)]); L_=L*(.85+.3*R.random())*(1-.25*abs(a)/2.35); wlock(b,o*r0+A([0,y,.03]),o*(.62-.08*lay)+A([0,.95,.10]),L_,.056-.006*lay,o*(-.35)+A([0,.65,.30*math.sin(i*2.1)]),ml=2 if i%2==0 else 1)
    for s in(1,-1):
        for i,(a,L) in enumerate(((.25,.42),(-.15,.46),(-.55,.38),(-.95,.30))): wlock(b,(s*.215,.020+.02*i,.02-.055*i),(s*.85,.62,a),L,.044,(s*-.35,.85,.12),ml=2 if i<2 else 1)
        wlock(b,(s*.120,-.110,.262),(s*.35,.70,.65),.22,.026,(0,.8,-.3),ml=1)
    for x,L in((0,.30),(.05,.24),(-.05,.24),(.09,.18),(-.09,.18)): wlock(b,(x,-.500+abs(x)*.9,-.150),(x*2.2,.28,-.95),L,.030,(0,.9,.15),ml=2 if x==0 else 1,up=(0,1,0))
    b.pivots(bodyG=(0,0,0),body=(0,0,0),neck=(0,0,0),head=(0,0,0))
@sp('longzhao',scale=1.0)
def dragonleg(b):   # 龍足：貼著身體往後收，四爪
    dp,md,lt,cr=[h2(WT[k]) for k in('dp','md','lt','cr')]
    def lg(P,U,V): a=np.cos(2*np.pi*U); c=mix(np.tile(md,(*U.shape,1)),np.tile(dp,(*U.shape,1)),ss(-.1,.9,a)*.6); c=mix(c,c*0+cr,ss(-.35,-.9,a)*.8); return mix(c,c*.64,fsc(U*7,V*15)*.8)
    b.surf(sweep([(-.10,-.02,.06),(.05,-.06,-.06),(.17,-.08,-.20),(.21,.10,-.33),(.215,.265,-.42),(.215,.21,-.53),(.215,.10,-.62)],lambda t:np.interp(t,[0,.25,.5,.75,1],[.150,.118,.075,.050,.046]),lambda t:np.interp(t,[0,.25,.5,.75,1],[.150,.128,.086,.054,.046]),up=(1,0,0)),12,20,'body',lg,(110,150),ml=2,mu=6,mv=8,tag='fur')
    b.ball((.215,.055,-.655),(.068,.080,.040),'body',lg,11,7,(40,30),ml=2)
    for i,(a,l) in enumerate(((-.62,.17),(-.15,.21),(.32,.19),(2.5,.13))):
        d=A([math.sin(a),-math.cos(a),0]); p=A([.215,.055,-.655])+d*.045; b.surf(sweep([p,p+d*l*.45+A([0,0,.030]),p+d*l*.85-A([0,0,.012])],lambda t:.030-.008*t,lambda t:.028-.006*t,up=(0,0,1)),8,6,'body',lg,(30,34),ml=2,mu=4,mv=3); e=p+d*l*.82-A([0,0,.006]); b.surf(sweep([e,e+d*.055+A([0,0,.012]),e+d*.105-A([0,0,.030])],lambda t:.021*(1-t)**.7+.001,lambda t:.024*(1-t)**.7+.001,up=(0,0,1)),6,5,'body',lambda P,U,V:mix(np.tile(h2('#e8dcc0'),(*U.shape,1)),np.tile(h2('#6d5a44'),(*U.shape,1)),ss(.9,.2,V)*.6),(14,18),ml=1,mu=4)
    for i in range(5): wlock(b,(.215+.02*(i-2),.245-.03*i,-.40-.03*i),(.25*(i-2)*.5,.95,.35-.16*i),.34-.03*i,.040,(0,.5,.4),bone='body',ml=2 if i<3 else 1)
    b.pivots(bodyG=(0,0,0),body=(0,0,0))
@sp('longwei',scale=1.0)
def dragontail(b):   # 尾端：散開的水花
    b.ball((0,.02,0),(.10,.16,.10),'body',lambda P,U,V:np.tile(h2(WT['md']),(*U.shape,1)),9,7,(20,20),ml=2)
    for i in range(11):
        a=-1.05+i*.21; wlock(b,(0,.05,0),(.10*math.sin(i*2.3),math.cos(a),math.sin(a)),1.25-.42*abs(a)+.10*(i%2),.085,(.25*math.sin(i*1.7),.55,-.35*math.sin(a)),bone='body',ml=2 if i%2==0 else 1,n=11,up=(1,0,0))
    for i in range(6): a=i*math.pi/3; wlock(b,(.05*math.cos(a),-.06,.05*math.sin(a)),(.55*math.cos(a),.9,.55*math.sin(a)),.55,.060,(0,.6,0),bone='body',ml=2 if i%2 else 1)
    b.pivots(bodyG=(0,0,0),body=(0,0,0))
def build(name,k,lod):
    f,o=SP[name]; b=Beast(k,lod); f(b); [q() for q in b.later]; size=max(np.ptp(np.concatenate([p['P'] for p in b.ch.parts]),axis=0)); seams(b.ch.parts,size*.035)
    for n in BI: b.piv.setdefault(n,b.piv.get('body',A([0,0,0.])))
    b.scale=o['scale']; b.size=size; return b
