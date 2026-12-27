# 幾何核心：所有部件都是參數曲面 fn(u,v)，所以三級精細度、UV、法線都由同一個函式取樣，不靠減面
import numpy as np, math
from scipy.interpolate import PchipInterpolator, CubicSpline
BONES=['hip','torso','head','queue','armL','armR','foreL','foreR','legL','legR','shinL','shinR']; BI={n:i for i,n in enumerate(BONES)}
A=np.array
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
nz=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def ell(p,c,r): q=(p-A(c))/A(r); return (np.linalg.norm(q,axis=-1)-1)*min(r)
def cone(p,a,b,ra,rb):
    a,b=A(a,float),A(b,float); d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1); return np.linalg.norm(p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
def rotx(a): c,s=math.cos(a),math.sin(a); return A([[1,0,0],[0,c,-s],[0,s,c]])
class Ch:
    """一個人物的一級精細度。k 是取樣密度"""
    def __init__(s,k=1.,lod=0): s.k=k; s.lod=lod; s.parts=[]
    def surf(s,fn,nu,nv,rect,W,mk=0.,closed=True,minlod=2,vs=None,us=None,mu=4,mv=2,cut=None,ao=1.,nfn=None,flip=False,tag='',tint=None,torus=False):
        if s.lod>minlod: return
        nu_=max(mu,int(round(nu*s.k))); nv_=max(mv,int(round(nv*s.k)))
        u=np.linspace(0,1,nu_+1) if us is None else us; v=np.linspace(0,1,nv_+1) if vs is None else (np.asarray(vs) if s.k>=1 or len(vs)<4 else np.interp(np.linspace(0,len(vs)-1,max(3,int(round(len(vs)*max(s.k,.5))))),range(len(vs)),vs))
        U,V=np.meshgrid(u,v,indexing='ij'); P=fn(U,V)
        if nfn is None:
            # torus：圓環的截面沿 v 走，判斷法線朝外要以每個截面自己的中心為準
            e=2e-3; du=fn(U+e,V)-fn(U-e,V); V1=np.clip(V+e,0,1);V0=np.clip(V-e,0,1); dv=fn(U,V1)-fn(U,V0); N=np.cross(du,dv); bad=np.linalg.norm(N,axis=-1)<1e-11
            c=P.mean(1 if torus else 0,keepdims=True); sg=np.sign(np.sum((N*(P-c))[:,:len(v) if torus else max(2,int(len(v)*.6))])); N=nz(N*(sg if sg else 1))
            for q in np.where((np.ptp(P,axis=0).max(-1)<4e-4)|bad.all(0))[0]: o=q+1 if q<len(v)//2 else q-1; N[:,q]=nz(P[:,q].mean(0)-P[:,o].mean(0))
        else: N=nfn(U,V,P)
        z0=np.linalg.norm(N,axis=-1)<.5      # 收尖處退化的法線改用軸向
        if z0.any():
            for q in np.where(z0.any(0))[0]: o=q+1 if q<len(v)//2 else q-1; N[z0[:,q],q]=nz(P[:,q].mean(0)-P[:,o].mean(0))
        a,b=len(u),len(v); I=np.arange(a*b).reshape(a,b); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); P=P.reshape(-1,3);N=N.reshape(-1,3)
        n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); ok=np.linalg.norm(n,axis=1)>1e-10; T,n=T[ok],n[ok]; bk=(n*N[T].sum(1)).sum(1)<0; T[bk]=T[bk][:,::-1]
        if cut is not None: c=cut(P); T=T[~c[T].all(1)]
        x0,y0,x1,y1=rect; uv=np.stack([x0+U*(x1-x0),y0+V*(y1-y0)],-1).reshape(-1,2)/1024
        w=W(P) if callable(W) else np.tile(one(W),(len(P),1)); s.parts.append(dict(P=P,N=N,UV=uv,W=w,MK=np.full(len(P),float(mk)),T=T,ao=ao,tag=tag))
def one(b):
    w=np.zeros(12)
    if isinstance(b,str): w[BI[b]]=1
    else:
        for k,v in b.items(): w[BI[k]]=v
    return w
def spline(P,n=None): P=A(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)+1e-9)]; c=CubicSpline(t/t[-1],P); return c
def sweep(path,w,h,up=None,flat=1.,twist=0.):
    """沿 path(t) 的管；w,h 是寬與厚的函式；up(p) 給出朝外方向"""
    c=spline(path)
    def fn(U,V):
        t=np.clip(V,0,1); p=c(t); d=nz(c(np.clip(t+.01,0,1))-c(np.clip(t-.01,0,1))); n=up(p) if callable(up) else np.broadcast_to(A(up if up is not None else (0,-1,0),float),p.shape); a=nz(np.cross(d,n)); b=np.cross(a,d); th=2*np.pi*U; s=np.sin(th); return p+a*(np.cos(th)*w(t))[...,None]+b*(np.where(s>0,s,s*flat)*h(t))[...,None]
    return fn
def ray(sdf,o,D,tmax=.26,n=40):
    """由 o 沿 D 找最外層表面"""
    ts=np.linspace(0,tmax,n); d=np.stack([sdf(o+D*t) for t in ts],0); ins=d<0; k=n-1-np.argmax(ins[::-1],0); lo=ts[k]; hi=ts[np.minimum(k+1,n-1)]
    for _ in range(14): m=(lo+hi)/2; i=sdf(o+D*m[...,None])<0; lo=np.where(i,m,lo); hi=np.where(i,hi,m)
    return o+D*lo[...,None]
def grad(sdf,p,e=.0015): return nz(np.stack([sdf(p+A(d)*e)-sdf(p-A(d)*e) for d in((1,0,0),(0,1,0),(0,0,1))],-1))
# 衣褶：一條條設計過的脊線，幾何位移與貼圖明暗共用
def ridges(L,s,t):
    f=np.zeros(np.broadcast(s,t).shape)
    for s0,t0,an,ln,wd,am in L:
        c,q=math.cos(an),math.sin(an); x=(s-s0)*c+(t-t0)*q; y=-(s-s0)*q+(t-t0)*c; f=f+am*np.exp(-(y/wd)**2)*ss(-ln/2,-ln*.12,x)*(1-ss(ln*.05,ln/2,x))
    return f
