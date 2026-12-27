# 建築幾何：安溪式民居、草厝、店仔、公館、茅草廟。所有材質共用一張 16 層貼圖陣列，一棟一次繪製
import kit, math, numpy as np, random, bmesh
from kit import Mesh as KM, lin, Vector, Matrix, Euler, BVHTree, pi
MEAN=np.load('/tmp/arch_mean.npy'); R=random.Random(11)
ADOBE,TUBI,BRICK,DOUZI,RUBBLE,STONE,PLANK,BEAM,TILE,THATCH,LIME,DOOR,WIN,BAM,WEAVE,PLAIN=range(16)
SIZE=[2.2,1.6,1.35,1.30,1.6,1.9,1.5,1.7,1.,1.3,2.6,1.,1.,.9,.8,2.]
LAY={'#8a6a48':BEAM,'#6f5238':BEAM,'#a5855c':BEAM,'#c9a878':ADOBE,'#b38f62':ADOBE,'#c0a05e':THATCH,'#9c7f45':THATCH,'#b3944f':THATCH,'#9b978a':STONE,'#85837a':STONE,'#b4694c':BRICK,'#a7825a':ADOBE}
class Mesh(KM):
    def __init__(s): super().__init__(); s.lay=[]
    def add(s,vs,fs,col,smooth=False,jit=.05,grad=0.,uvs=None,nrm=None,lay=None,off=None,uvm=None):
        n0=len(s.f); L=lay if lay is not None else (LAY.get(col,PLAIN) if isinstance(col,str) else PLAIN); c=col if col is not None else '#ffffff'
        super().add(vs,fs,c,smooth=smooth,jit=jit,grad=grad,nrm=nrm); A=np.array([v[:] if hasattr(v,'to_tuple') else v for v in vs],float); q=A-A.mean(0); sz=SIZE[L]; k=.5/np.maximum(MEAN[L],.02) if (col is not None) else np.array([.5]*3)
        if L in(BEAM,BAM,THATCH):
            _,_,vt=np.linalg.svd(q if len(q)>2 else np.eye(3),full_matrices=False); ax=vt[0]; o=(R.uniform(0,7),R.uniform(0,7)) if off is None else off
        else: ax=None; o=(0,0) if off is None else off
        for i in range(n0,len(s.f)):
            f=s.f[i]; P=np.array([s.v[a][:] for a in f]); s.lay.append(L); s.c[i]=[tuple(min(1.,x*kk) for x,kk in zip(cc[:3],k))+(1,) for cc in s.c[i]]
            if uvs: s.uv[i]=[tuple(x) for x in uvs[i-n0]]; continue
            n=np.cross(P[1]-P[0],P[2]-P[0]); n=n/(np.linalg.norm(n)+1e-9)
            if ax is not None:
                a=ax-n*(ax@n); a=a/np.linalg.norm(a) if np.linalg.norm(a)>.25 else np.cross(n,[.3,.9,.1]); b=np.cross(n,a); u,v=P@a/sz+o[0],P@b/sz+o[1]; s.uv[i]=[(x,y) for x,y in zip(u,v)] if L==BEAM else [(y,x) for x,y in zip(u,v)]
            elif abs(n[2])>.72: s.uv[i]=[(p[0]/sz+o[0],p[1]/sz+o[1]) for p in P]
            else: h=np.cross([0,0,1.],n); h/=np.linalg.norm(h)+1e-9; s.uv[i]=[(p@h/sz+o[0],-p[2]/sz+o[1]) for p in P]
        return s
    def mirror(s): k=len(s.f); super().mirror(); s.lay+=s.lay[:k]; return s
    def join(s,o,M=None): super().join(o,M); s.lay+=o.lay; return s
    def obj(s,name,**k):
        for i,l in enumerate(s.lay): s.c[i]=[(c[0],c[1],c[2],l/255) for c in s.c[i]]
        k.setdefault('mat','arch'); return super().obj(name,uv=True,**k)
    # ---- 平面與貼片
    def quad(s,P,uv,lay,col=None,two=False): s.add(P,[[0,1,2,3]]+([[3,2,1,0]] if two else []),col,lay=lay,jit=0,uvs=[uv]+([uv[::-1]] if two else [])); return s
    def wall(s,x0,x1,z0,z1,y,lay,col=None,face=-1):
        sz=SIZE[lay]; P=[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)]; U=[(p[0]/sz,-p[2]/sz) for p in P]; return s.quad(P if face<0 else P[::-1],U if face<0 else U[::-1],lay,col)
    def deco(s,cx,cz,w,h,y,reg,lay=WIN,col=None):
        x0,y0,x1,y1=[q/512 for q in reg]; e=.004; return s.quad([(cx-w/2,y,cz-h/2),(cx+w/2,y,cz-h/2),(cx+w/2,y,cz+h/2),(cx-w/2,y,cz+h/2)],[(x0+e,y1-e),(x1-e,y1-e),(x1-e,y0+e),(x0+e,y0+e)],lay,col)
W_ZHI,W_BRK,W_BAM,W_YU=(0,0,252,252),(260,0,512,252),(0,260,252,512),(262,262,378,510); D_DOOR,D_L,D_R,D_TOP=(0,0,300,512),(304,0,388,416),(392,0,476,416),(304,420,512,512)
WD='#7a5a3c'; WD2='#5f452e'; WD3='#9a7850'; RED='#a83a2a'; PL='#e6dcc6'; RT='#a9503a'
def slope(z0,H,t,p=1.12): return z0+H*(1-t)**p
def tileroof(m,Lx,D,z0,H,cx=0,cy=0,over=.16,lo=False,ridge='plain',curve=.0,eave=True,rafter=True):
    """仰合瓦屋面：每壟是一條半圓瓦，端部有滴水；lo=遠景用平板"""
    W=Lx/2+over; sl=math.hypot(D,H); n=max(4,int(round(2*W/.27))); nt=5; lift=lambda x:curve*(abs(x)/W)**2.6
    for s in(-1,1):
        if lo:
            nn=4; vs=[];uv=[];fs=[]
            for i in range(nn+1):
                for j in range(4): t=j/3; x=-W+2*W*i/nn; vs.append((cx+x,cy+s*D*t,slope(z0,H,t)+lift(x)+.05)); uv.append((x/.27/4,t*sl/.24/8))
            for i in range(nn):
                for j in range(3): a=i*4+j; f=[a,a+4,a+5,a+1]; fs.append(f if s<0 else f[::-1])
            m.add(vs,[f[::-1] for f in fs],None,lay=TILE,jit=0,uvs=[[uv[a] for a in f[::-1]] for f in fs]); continue
        vs=[];uv=[];fs=[]; sec=[(0,.0),(.24,.062),(.5,.085),(.76,.062),(1,.0)]
        for i in range(n):
            b=len(vs); k=R.randrange(4)
            for q,h in sec:
                x=-W+2*W*(i+q)/n
                for j in range(nt+1): t=j/nt; vs.append((cx+x,cy+s*D*t,slope(z0,H,t)+lift(x)+h)); uv.append(((k+.03+.94*q)/4,t*sl/.24/8+k*.37))
            for q in range(4):
                for j in range(nt): a=b+q*(nt+1)+j; f=[a,a+1,a+nt+2,a+nt+1]; fs.append(f if s<0 else f[::-1])
        m.add(vs,fs,None,lay=TILE,jit=0,smooth=True,uvs=[[uv[a] for a in f] for f in fs])
        if eave:   # 瓦口與滴水
            vs=[];fs=[]
            for i in range(n):
                b=len(vs); x0,x1=-W+2*W*i/n,-W+2*W*(i+1)/n; xm=(x0+x1)/2; y=cy+s*(D+.004); z=z0+lift(xm)
                vs+=[(cx+x0,y,z),(cx+x0+.065,y,z+.062),(cx+xm,y,z+.085),(cx+x1-.065,y,z+.062),(cx+x1,y,z),(cx+xm,y,z-.03),(cx+x0-.10,y,z+.0),(cx+x0,y,z-.10),(cx+x0+.10,y,z)]
                for f in([b,b+5,b+4,b+3,b+2,b+1],[b+6,b+7,b+8]): fs.append(f if s<0 else f[::-1])
            m.add(vs,fs,'#8f4431',lay=PLAIN,jit=.08)
    # 屋面底：望板與桷木
    for s in(-1,1):
        for j in range(2 if lo else 3):
            nj=2 if lo else 3; t0,t1=j/nj,(j+1)/nj; P=[(cx-W,cy+s*D*t0,slope(z0,H,t0)-.05),(cx+W,cy+s*D*t0,slope(z0,H,t0)-.05),(cx+W,cy+s*D*t1,slope(z0,H,t1)-.05),(cx-W,cy+s*D*t1,slope(z0,H,t1)-.05)]; m.add(P,[[0,1,2,3] if s>0 else [3,2,1,0]],WD2,lay=PLANK,jit=0)
        if rafter and not lo:
            nr=int(2*W/.55)
            for i in range(nr+1): x=-W+.12+(2*W-.24)*i/nr; a=(cx+x,cy+s*D*.70,slope(z0,H,.70)-.10); b=(cx+x,cy+s*(D-.03),slope(z0,H,1)-.10+lift(x)); beam(m,a,b,.07,.09,WD)
    ridgeline(m,W,z0+H,cx,cy,ridge,lo,curve)
def beam(m,a,b,w,h,col=WD,lay=BEAM):
    a,b=np.array(a,float),np.array(b,float); d=b-a; d/=np.linalg.norm(d); x=np.cross(d,[0,0,1.]); x=x/np.linalg.norm(x) if np.linalg.norm(x)>.1 else np.array([1.,0,0]); z=np.cross(x,d); V=[p+x*i*w/2+z*j*h/2 for p in(a,b) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; m.add([tuple(v) for v in V],[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[3,2,1,0],[4,5,6,7]],col,lay=lay,jit=.04)
def strip(m,P,w,h,col,lay=PLAIN,flip=False,smooth=False):
    """沿折線 P 的方條（屋脊、規帶）；P 為 (x,y,z)，w 為側向寬、h 為高"""
    P=np.array(P,float); n=len(P); V=[];F=[]
    for i,p in enumerate(P):
        d=P[min(i+1,n-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d)+1e-9; x=np.cross(d,[0,0,1.]); x=x/np.linalg.norm(x) if np.linalg.norm(x)>.05 else np.array([1.,0,0]); u=np.cross(x,d); V+=[tuple(p-x*w/2),tuple(p+x*w/2),tuple(p+x*w/2+u*h),tuple(p-x*w/2+u*h)]
    for i in range(n-1):
        a=i*4;b=a+4
        for k in range(4): F.append([a+k,a+(k+1)%4,b+(k+1)%4,b+k])
    F+=[[3,2,1,0],[n*4-4,n*4-3,n*4-2,n*4-1]]; A=np.array(V); G=[]
    for k,f in enumerate(F):
        q=A[f]; nn=np.cross(q[2]-q[0],q[3]-q[1]); i=min(n-2,k//4) if k<4*(n-1) else (0 if k==4*(n-1) else n-2); c=A[i*4:i*4+8].mean(0); G.append(f if nn@(q.mean(0)-c)>=0 else f[::-1])
    m.add(V,G,col,lay=lay,jit=.03,smooth=smooth)
def ridgeline(m,W,z,cx,cy,kind,lo,curve):
    n=4 if lo else 14
    if kind=='swallow':   # 燕尾脊
        K=min(1,W/4.2); up=lambda x:.08*K+1.15*K*max(0,abs(x)/W-.25)**2.4*1.6; xs=np.linspace(-W-.05,W+.05,n+1); strip(m,[(cx+x,cy,z+up(x)-.14*K) for x in xs],.22*K+.02,.28*K,PL,LIME); strip(m,[(cx+x,cy,z+up(x)+.13*K) for x in xs],.30*K+.02,.06*K+.01,RT)
        if not lo: strip(m,[(cx+x,cy,z+up(x)-.02*K) for x in xs],.25*K+.03,.05*K,'#4f7d8c')
        for s in(-1,1):
            for q in(-1,1): P=[(cx+s*(W-.05),cy+q*.05*K,z+up(W)+.02*K),(cx+s*(W+.30*K),cy+q*.10*K,z+up(W)+.24*K),(cx+s*(W+.58*K),cy+q*.17*K,z+up(W)+.58*K),(cx+s*(W+.70*K),cy+q*.20*K,z+up(W)+.84*K)]; strip(m,P,.11*K,.12*K,RT)
    elif kind=='plain': xs=np.linspace(-W+.02,W-.02,n+1); f=lambda x:z+curve*(abs(x)/W)**2.6; strip(m,[(cx+x,cy,f(x)-.02) for x in xs],.24,.17,PL,LIME); strip(m,[(cx+x,cy,f(x)+.15) for x in xs],.32,.06,RT)
def crest(style):
    if style=='none': return lambda y:-9.
    if style=='fire': X=[0,.10,.22,.36,.50,.62,.78,.95,1.05]; Y=[.70,.42,.34,.58,.24,.12,.26,-.10,-.30]
    elif style=='gold': X=np.linspace(0,1.,9); Y=[.52*math.sqrt(max(0,1-x*x))-.18*(x>.99) for x in X]
    elif style=='earth': X=[0,.30,.55,.62,.80,.95]; Y=[.44,.44,.42,.18,.12,-.2]
    else: X=[0,.16,.30,.40,.55,.80]; Y=[.80,.74,.52,.20,.05,-.2]
    return lambda y:np.interp(abs(y),X,Y,right=-9)
def gablewall(m,x,s,D,ze,z0,H,style,lay,lo=False,th=.26,cy=0,bird=True):
    """山牆＋馬背；s=±1 朝外方向"""
    cr=crest(style); n=14 if lo else 36; ys=np.linspace(-D-.02,D+.02,n+1); zr=lambda y:slope(z0,H,min(1,abs(y)/D)); A=z0+H; top=[max(zr(y)+.13,A+cr(y)) for y in ys]; xo,xi=x+s*th/2,x-s*th/2; sz=SIZE[lay]
    for xx,o in((xo,1),(xi,-1)):
        vs=[];fs=[];uv=[]
        for y,t in zip(ys,top): vs+=[(xx,cy+y,ze),(xx,cy+y,t)]; uv+=[(y/sz,-ze/sz),(y/sz,-t/sz)]
        for i in range(n): f=[i*2,i*2+2,i*2+3,i*2+1]; fs.append(f if s*o>0 else f[::-1])
        m.add(vs,fs,None if lay!=LIME else PL,lay=lay if o>0 else LIME,jit=0,uvs=[[uv[a] for a in f] for f in fs])
    strip(m,[(x,cy+y,t-.02) for y,t in zip(ys,top)],th+.10,.075,RT)
    if not lo:
        strip(m,[(xo+s*.012,cy+y,t-.21) for y,t in zip(ys[1:-1],top[1:-1])],.07,.13,PL,LIME)
        if bird: strip(m,[(xo+s*.05,cy-D*.80,ze+.16),(xo+s*.05,cy+D*.80,ze+.16)],.14,.09,PL,LIME)
        zc=min(A-.42,ze+.95+.2*H); w,h=.34,.74; x0,y0,x1,y1=[q/512 for q in W_YU]; P=[(xo+s*.03,cy-s*-w/2,zc-h/2),(xo+s*.03,cy-s*w/2,zc-h/2),(xo+s*.03,cy-s*w/2,zc+h/2),(xo+s*.03,cy-s*-w/2,zc+h/2)]; U=[(x0,y1),(x1,y1),(x1,y0),(x0,y0)]; n_=np.cross(np.array(P[1])-P[0],np.array(P[2])-P[0])[0]*s; m.quad(P if n_>0 else P[::-1],U if n_>0 else U[::-1],WIN)
def thatchroof(m,Lx,D,z0,H,cx=0,cy=0,over=.45,lo=False,layers=5,sag=.05,poles=True):
    W=Lx/2+over; sl=math.hypot(D,H); n=6 if lo else max(8,int(W*2/.42)); nl=1 if lo else layers; f=lambda x,t:slope(z0,H,t,1.06)-sag*math.sin(pi*min(1,(x+W)/(2*W)))
    for s in(-1,1):
        for l in range(nl):
            t0,t1=max(0,l/nl-.05),(l+1)/nl+(.03 if l==nl-1 else .015); th=.17 if not lo else .20; vs=[];uv=[];fs=[]; o=R.uniform(0,5)
            for i in range(n+1):
                x=-W+2*W*i/n; j=0 if lo else R.uniform(-.030,.030); e=t1+j; z1=f(x,min(1,e))-max(0,e-1)*H; b=.075 if l<nl else 0
                P=[(t0,f(x,t0)+.10),((t0+e)/2,f(x,min(1,(t0+e)/2))+.17),(e-.012,z1+.19),(e,z1+.13),(e-.03,z1+.19-th*1.9)]
                for t,z in P: vs.append((cx+x,cy+s*D*t,z)); 
                uv+=[(x/1.3+o,t0*sl/1.3),(x/1.3+o,(t0+e)/2*sl/1.3),(x/1.3+o,e*sl/1.3),(x/1.3+o,e*sl/1.3+.05),(x/1.3+o,e*sl/1.3+.16)]
            for i in range(n):
                for k in range(4): a=i*5+k; q=[a,a+1,a+6,a+5]; fs.append(q if s<0 else q[::-1])
            cs=['#e3cd9a','#cdb27a','#d8bf88','#c4a870']; m.add(vs,fs,cs[l%4] if not lo else '#d2b880',lay=THATCH,jit=.03,smooth=True,uvs=[[uv[a] for a in q] for q in fs])
            if l==nl-1:   # 山面厚度
                for e_ in(0,n): pass
        P=[(cx-W,cy,f(-W,0)),(cx+W,cy,f(W,0)),(cx+W,cy+s*D,f(W,1)),(cx-W,cy+s*D,f(-W,1))]; P=[(p[0],p[1],p[2]-.14) for p in P]; m.add(P,[[3,2,1,0] if s>0 else [0,1,2,3]],'#8f7748',lay=THATCH,jit=0,uvs=[[(0,2),(W*1.5,2),(W*1.5,0),(0,0)] if s>0 else [(0,0),(W*1.5,0),(W*1.5,2),(0,2)]])
        for q in(-1,1): vs=[(cx+q*W,cy+s*D*t,f(q*W,t)-.14) for t in(0,.5,1)]+[(cx+q*W,cy+s*D*t,f(q*W,t)+(.22 if t<1 else .17)) for t in(0,.5,1)]; F=[[0,1,4,3],[1,2,5,4]]; F=F if q*s>0 else [g[::-1] for g in F]; m.add(vs,F,'#b99b5e',lay=THATCH,jit=0,uvs=[[(0,0),(.3,0),(.3,.2),(0,.2)]]*2)
        if poles and not lo:
            for t in(.34,.72): m.tube([(cx-W*.97+2*W*.97*i/6,cy+s*D*t,f(-W+2*W*i/6,t)+.215) for i in range(7)],.032,'#a99a55',n=5,lay=BAM)
    if lo: strip(m,[(cx-W,cy,f(-W,0)+.05),(cx+W,cy,f(W,0)+.05)],.5,.16,'#a98c50',THATCH); return
    k=10; vs=[];fs=[];uv=[]
    for i in range(k+1):   # 脊草包
        x=-W-.04+2*(W+.04)*i/k
        for a in range(7): b=pi*a/6; vs.append((cx+x,cy+math.cos(b)*.40,f(x,0)+.02+math.sin(b)*.27)); uv.append((a/6*1.0,x/1.3))
    for i in range(k):
        for a in range(6): fs.append([i*7+a,i*7+a+1,(i+1)*7+a+1,(i+1)*7+a][::-1])
    m.add(vs,fs,'#c9ae72',lay=THATCH,jit=.03,smooth=True,uvs=[[(uv[a][1],uv[a][0]) for a in g] for g in fs])
    for i in range(int(2*W/.85)+1):  # 剪刀竹
        x=-W+.3+(2*W-.6)*i/int(2*W/.85); z=f(x,0)
        for q in(-1,1): m.cyl((cx+x-.07*q,cy+q*.55,z-.02),(cx+x+.07*q,cy-q*.20,z+.52),.024,.022,'#a99a55',n=5,lay=BAM)
def base(m,w,d,h,lay=RUBBLE,cx=0,cy=0,out=.18,cap=True):
    m.box((cx,cy,h/2-.35),(w+out*2,d+out*2,h+.7),None,lay=lay,bev=.0,jit=0)
    if cap: m.box((cx,cy,h-.04),(w+out*2+.10,d+out*2+.10,.12),'#b8ab90',lay=STONE,bev=.03)
def doorset(m,x,y,z,w=1.15,h=2.0,cou=True,top=True):
    m.box((x,y+.05,z+h+.08),(w+.36,.22,.16),WD2,lay=BEAM); m.box((x,y+.05,z+.05),(w+.30,.24,.10),'#a99c82',lay=STONE)
    for s in(-1,1): m.box((x+s*(w/2+.09),y+.05,z+h/2),(.18,.20,h),WD2,lay=BEAM)
    m.deco(x,z+h/2+.05,w,h-.08,y+.02,D_DOOR,DOOR)
    if cou: m.deco(x-w/2-.36,z+h*.54,.26,h*.80,y-.012,D_L,DOOR); m.deco(x+w/2+.36,z+h*.54,.26,h*.80,y-.012,D_R,DOOR)
    if top: m.deco(x,z+h+.32,.92,.30,y-.012,D_TOP,DOOR)
def window(m,x,y,z,w=.9,h=.9,reg=W_ZHI,frame=WD2,lay=BEAM):
    m.deco(x,z,w,h,y-.03,reg)
    for s in(-1,1): m.box((x+s*(w/2+.05),y-.03,z),(.12,.14,h+.22),frame,lay=lay,bev=.012); 
    m.box((x,y-.03,z+h/2+.06),(w+.30,.16,.12),frame,lay=lay,bev=.012); m.box((x,y-.05,z-h/2-.06),(w+.36,.20,.12),frame,lay=lay,bev=.012)
def panel(m,x0,x1,z0,z1,y,lay,b=.10,col=None):   # 斗子砌鏡面牆，外框一圈順磚
    m.wall(x0,x1,z0,z1,y,BRICK); m.box(((x0+x1)/2,y-.015,(z0+z1)/2),(x1-x0-2*b,.03,z1-z0-2*b),col,lay=lay,bev=0,jit=0)
def oillamp(m,x,y,z,s=1.15):   # 清末的煤油燈（番仔油燈）：鐵座油盤、葫蘆形玻璃罩，背後有提把可掛在牆上
    I='#3c3a38'; m.box((x,y+.075*s,z+.10*s),(.055*s,.012,.40*s),I,bev=0,jit=0); m.box((x,y+.03*s,z-.085*s),(.045*s,.10*s,.014),I,bev=0,jit=0)
    m.lathe((x,y,z-.08*s),[(0,0),(.066*s,0),(.074*s,.022*s),(.070*s,.070*s),(.040*s,.092*s),(.026*s,.098*s),(.026*s,.125*s),(.034*s,.130*s)],I,n=9)
    m.lathe((x,y,z+.050*s),[(.030*s,0),(.050*s,.045*s),(.052*s,.070*s),(.034*s,.110*s),(.026*s,.135*s),(.029*s,.165*s),(.021*s,.200*s),(.019*s,.235*s)],'#f3e3b6',n=9)
def lantern(m,x,y,z,s=1.,pole=True):
    if pole: m.cyl((x,y,z+.27*s),(x,y,z+.50*s),.010,.010,WD2,n=4,cap=False)
    n=10; pr=[(.075,-.235),(.165,-.165),(.215,-.05),(.215,.05),(.165,.165),(.075,.235)]; vs=[];fs=[];uv=[]
    for j,(r,q) in enumerate(pr):
        for i in range(n+1): a=2*pi*i/n; vs.append((x+r*s*math.cos(a),y+r*s*math.sin(a),z+q*s)); uv.append(((388+124*((i/n*2)%1.0001))/512,(270+232*(1-j/5))/512))
    for j in range(5):
        for i in range(n): u=[j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i]; fs.append(u)
    U=[]
    for f in fs:
        q=[uv[a] for a in f]; 
        if q[1][0]<q[0][0]: q[1]=(q[0][0]+.024,q[1][1]); q[2]=(q[3][0]+.024,q[2][1])
        U.append(q)
    m.add(vs,fs,None,lay=WIN,jit=0,smooth=True,uvs=U)
    for q in(-1,1): m.cyl((x,y,z+q*.235*s),(x,y,z+q*.285*s),.085*s,.085*s,'#3a2a1e',n=8)
    m.cyl((x,y,z-.285*s),(x,y,z-.50*s),.022*s,.030*s,'#d6a23c',n=5)
def jar(m,x,y,s=1.,z=0,col='#7d5138',lid=False):
    m.lathe((x,y,z),[(.0,0),(.16*s,0),(.25*s,.16*s),(.275*s,.32*s),(.21*s,.47*s),(.165*s,.51*s),(.19*s,.56*s),(.15*s,.56*s),(.13*s,.44*s),(0,.42*s)],col,n=12)
    if lid: m.lathe((x,y,z+.55*s),[(.20*s,0),(.19*s,.04*s),(0,.09*s)],'#a8885a',n=10,lay=PLANK)
def basket(m,x,y,s=1.,fill=None,z=0):
    m.lathe((x,y,z),[(0,.0),(.20*s,0),(.29*s,.22*s),(.31*s,.27*s),(.285*s,.27*s),(.20*s,.09*s),(0,.09*s)],None,n=12,lay=WEAVE,jit=0)
    if fill:
        for i in range(9): a=i*2.4; r=.055*s*math.sqrt(i)*1.25; m.ball((x+math.cos(a)*r,y+math.sin(a)*r,z+.24*s+.05*s*(1-r/(.25*s))),.072*s,fill,u=6,v=4,jit=.1)
def sack(m,x,y,s=1.,z=0): m.ball((x,y,z+.26*s),(.27*s,.20*s,.30*s),'#c9b48a',u=9,v=7); m.cyl((x,y,z+.52*s),(x,y,z+.62*s),.05*s,.10*s,'#b9a378',n=7)
def firewood(m,x,y,n=4,rows=3,L=.7,ax='x'):
    for j in range(rows):
        for i in range(n-j): o=(i+j*.5)*.19; p=(x,y+o,.12+j*.16) if ax=='x' else (x+o,y,.12+j*.16); q=(L/2,0,0) if ax=='x' else (0,L/2,0); m.cyl(tuple(a-b for a,b in zip(p,q)),tuple(a+b for a,b in zip(p,q)),.09,.085,R.choice(['#8f6b48','#7d5d40','#a27f58']),n=6,lay=BEAM)
def bench(m,x,y,w=1.1,z=0): m.box((x,y,z+.42),(w,.30,.07),WD3,lay=BEAM); [m.box((x+s*(w/2-.14),y,z+.2),(.07,.26,.4),WD2,lay=BEAM,bev=0) for s in(-1,1)]
def coop(m,x,y,s=1.): m.lathe((x,y,0),[(.42*s,0),(.44*s,.22*s),(.34*s,.46*s),(.14*s,.56*s),(.12*s,.50*s)],None,n=12,lay=WEAVE,jit=0)
def tools(m,x,y):   # 鋤頭與掃帚靠牆
    m.cyl((x,y-.28,0),(x+.10,y-.02,1.7),.022,.020,WD3,n=5); m.box((x-.02,y-.33,.05),(.18,.05,.24),'#5a5650',rot=(.5,0,0),bev=.01); m.cyl((x+.35,y-.25,.35),(x+.42,y-.02,1.5),.016,.016,'#a99a55',n=5,lay=BAM); m.cyl((x+.33,y-.30,0),(x+.35,y-.25,.42),.13,.03,'#b99b5e',n=8,lay=THATCH)
def fin(m,name,dist=1.5,st=.80,rays=12): m.ao(dist,st,rays,True); return m.obj(name)
# ======== 草厝：抹泥牆、露出的土埆、竹窗、壓竹茅草頂
def caocuo(lo=False,seed=1,w=6.2,d=4.2):
    m=Mesh(); h=2.15; b=.36; base(m,w,d,b); m.box((0,0,b+h/2),(w,d,h),None,lay=ADOBE,bev=0,jit=0); D=d/2+.55; z0=b+h-.30; H=1.95
    for s in(-1,1):
        x=s*w/2; zt=z0+H-.10; ye=d/2; ze=slope(z0,H,ye/D,1.06)-.06; vs=[(x,-ye,b+h-.4),(x,ye,b+h-.4),(x,ye,ze),(x,0,zt),(x,-ye,ze)]; m.add(vs,[[0,1,2,3,4] if s>0 else [4,3,2,1,0]],None,lay=ADOBE,jit=0)
        if not lo:
            m.deco(0,0,0,0,0,W_BAM) if 0 else None
            for y in(-1,0,1): zz=slope(z0,H,abs(y)*d*.36/D,1.06)-.20; m.cyl((x-s*.05,y*d*.36,zz),(x+s*.64,y*d*.36,zz),.06,.055,'#a99a55',n=6,lay=BAM)
    if not lo:
        # 剝落露出土埆
        for (cx,cz,rx,rz,side) in((-w/2+.65,.85,.62,.42,0),(w/2-.55,1.75,.42,.34,0),(.6,1.0,.8,.45,1),(-.8,2.0,.6,.35,2)):
            n=13; P=[]; 
            for i in range(n): a=2*pi*i/n; r=1+R.uniform(-.22,.20); P.append((math.cos(a)*rx*r,math.sin(a)*rz*r))
            if side==0: vs=[(cx+p,-d/2-.012,cz+q) for p,q in P]; nrm=1
            elif side==1: vs=[(w/2+.012,cx+p,cz+q) for p,q in P]; nrm=1
            else: vs=[(-w/2-.012,cx-p,cz+q) for p,q in P]
            m.add(vs,[list(range(n))],None,lay=TUBI,jit=0)
        for s in(-1,1): m.cyl((s*w/2,-d/2,b),(s*w/2,-d/2,b+h),.085,.08,'#a99a55',n=7,lay=BAM); m.cyl((s*.95,-d/2-.02,b),(s*.95,-d/2-.02,b+h),.07,.07,'#a99a55',n=7,lay=BAM)
        m.cyl((-w/2,-d/2-.02,b+h-.12),(w/2,-d/2-.02,b+h-.12),.07,.07,'#a99a55',n=7,lay=BAM); m.box((0,-d/2-.45,b-.10),(1.7,.55,.22),'#a99c82',lay=STONE)
        window(m,-w*.32,-d/2,b+1.28,.86,.72,W_BAM); window(m,w*.32,-d/2,b+1.28,.86,.72,W_BAM)
        jar(m,w/2-.45,-d/2-.55,1.15,0,lid=True); jar(m,w/2-1.05,-d/2-.62,.85); bench(m,-w*.32,-d/2-.55,1.25); basket(m,-w/2+.25,-d/2-.62,1.,'#d9a24a'); firewood(m,w/2+.62,-.9,6,4); coop(m,-w/2-.75,.4); tools(m,-1.32,-d/2); oillamp(m,.95,-d/2-.17,b+1.28)
        for i in range(5): m.ball((1.35+.0*i,-d/2-.16,b+h-.35-i*.11),(.055,.055,.075),'#dba53c',u=6,v=4)   # 掛玉米
        for i in range(6): m.ball((1.62+.03*(i%2),-d/2-.15,b+h-.32-i*.08),.045,'#efe6d2',u=5,v=4)            # 蒜頭
    else: m.deco(-w*.32,b+1.28,.86,.72,-d/2-.02,W_BAM); m.deco(w*.32,b+1.28,.86,.72,-d/2-.02,W_BAM)
    if lo: m.deco(0,b+.95,1.1,1.85,-d/2-.02,D_DOOR,DOOR)
    else: doorset(m,0,-d/2-.06,b,1.05,1.86,True,False)
    thatchroof(m,w,D,z0,H,over=.55,lo=lo); return m
# ======== 瓦厝：砂岩牆基、斗子砌、凹壽、火形馬背
def wacuo(lo=False,w=7.4,d=4.6,style='fire',bay=1.9,h=2.75,rec=.62,ridge='plain',H=1.35,lant=True,props=True,douzi=True):
    m=Mesh(); b=.42; base(m,w,d,b,out=.22); D=d/2+.42; z0=b+h-.10; sb=.80
    m.box((0,rec/2,b+h/2),(w,d-rec,h),None,lay=BRICK,bev=0,jit=0)
    for s in(-1,1):
        x0,x1=s*bay/2,s*w/2; m.box(((x0+x1)/2,-d/2+rec/2,b+h/2),(abs(x1-x0),rec,h),None,lay=BRICK,bev=0,jit=0); a,c=min(x0,x1),max(x0,x1)
        if not lo:
            if douzi: panel(m,a+.10,c-.14,b+sb+.08,b+h-.22,-d/2-.012,DOUZI)
            window(m,(a+c)/2,-d/2-.03,b+sb+.95,.95,.95,W_BRK if douzi else W_ZHI,'#b8ab90',STONE)
            m.box((s*(w/2-.07),-d/2-.02,b+h/2),(.20,.14,h),'#b8ab90',lay=STONE,bev=.02)
        else: m.deco((a+c)/2,b+sb+.95,.95,.95,-d/2-.02,W_BRK)
    for y,dd in((-d/2,0),(d/2,1)): 
        for s in(-1,1): m.box((s*(bay/2+(w-bay)/4),y+(-.03 if not dd else .03),b+sb/2),((w-bay)/2+.02,.10,sb),None,lay=STONE,bev=.0 if lo else .02,jit=0)
    for s in(-1,1): m.box((s*(w/2+.03),0,b+sb/2),(.10,d+.04,sb),None,lay=STONE,bev=0,jit=0); gablewall(m,s*(w/2-.10),s,D,b+h-.55,z0,H,style,LIME if not lo else LIME,lo)
    if lo: m.deco(0,b+1.05,1.3,2.0,-d/2+rec-.02,D_DOOR,DOOR)
    else:
        doorset(m,0,-d/2+rec-.07,b,1.12,2.0); beam(m,(-w/2+.1,-d/2-.02,b+h-.10),(w/2-.1,-d/2-.02,b+h-.10),.22,.24,WD); 
        for s in(-1,1): 
            for k in range(3): m.box((s*(bay/2+.05),-d/2-.10-k*.10,b+h-.30+k*.10),(.12,.26,.10),[WD,'#a8483a','#4f7d8c'][k],lay=BEAM if k==0 else PLAIN,bev=.015)
        for k in range(2): m.box((0,-d/2-.38-k*.30,b-.13-k*.15),(2.1-k*.1,.34,.16),'#b0a48a',lay=STONE,bev=.02)
        if lant=='lamp': oillamp(m,bay/2+.33,-d/2-.10,b+1.76)
        elif lant: [lantern(m,s*(bay/2+.02),-d/2-.30,b+h-.72,.85) for s in(-1,1)]
        if props: jar(m,-w/2+.35,-d/2-.60,1.2,0,'#6f4a36',True); jar(m,-w/2+.98,-d/2-.66,.9); bench(m,w*.31,-d/2-.62,1.3); m.lathe((w*.31-.3,-d/2-.62,.475),[(0,0),(.038,0),(.040,.014),(.066,.034),(.084,.070),(.080,.070),(.058,.036),(0,.022)],'#c9d6d8',n=10)
    tileroof(m,w-.5,D,z0,H,lo=lo,ridge=ridge,over=.02,curve=.0 if ridge=='plain' else .10); return m
# ======== 頂店：木造店面、亭仔腳、店窗板
def shop(lo=False,w=7.8,d=4.4):
    m=Mesh(); b=.30; h=2.85; base(m,w,d+.0,b,STONE,out=.15); D=d/2+.35; z0=b+h-.10; H=1.45; m.box((0,.2,b+h/2),(w,d-.4,h),None,lay=BRICK,bev=0,jit=0)
    for s in(-1,1): gablewall(m,s*(w/2-.10),s,D,b+h-.55,z0,H,'gold',LIME,lo)
    tileroof(m,w-.5,D,z0,H,lo=lo,over=.02); y=-d/2+.38; m.wall(-w/2+.1,w/2-.1,b,b+h,y-.02,PLANK)
    P=2.05; zc=b+2.42   # 亭仔腳
    m.box((0,-d/2-P/2,.10),(w+.3,P+.2,.22),None,lay=STONE,bev=.0 if lo else .03,jit=0)
    if lo: m.add([(-w/2-.1,-d/2+.3,zc+.62),(w/2+.1,-d/2+.3,zc+.62),(w/2+.1,-d/2-P,zc+.06),(-w/2-.1,-d/2-P,zc+.06)],[[3,2,1,0],[0,1,2,3]],None,lay=TILE,jit=0,uvs=[[(0,3),(7.4,3),(7.4,0),(0,0)],[(0,0),(7.4,0),(7.4,3),(0,3)]]); [m.box((x,-d/2-P+.18,zc/2+.1),(.18,.18,zc),WD2,lay=BEAM,bev=0) for x in(-w/2+.2,w/2-.2)]
    else:
        n=int((w+.2)/.27); W=(w+.2)/2; vs=[];fs=[];uv=[]
        for i in range(n):
            q0=len(vs); k=R.randrange(4)
            for q,hh in((0,0),(.24,.062),(.5,.085),(.76,.062),(1,0)):
                x=-W+2*W*(i+q)/n
                for j in range(4): t=j/3; vs.append((x,-d/2+.3-(P+.3)*t,zc+.66-.60*t**.92+hh)); uv.append(((k+.03+.94*q)/4,t*2.4/.24/8+k*.3))
            for q in range(4):
                for j in range(3): a=q0+q*4+j; fs.append([a,a+1,a+5,a+4])
        m.add(vs,fs,None,lay=TILE,jit=0,smooth=True,uvs=[[uv[a] for a in f] for f in fs]); m.add([(-W,-d/2+.3,zc+.60),(W,-d/2+.3,zc+.60),(W,-d/2-P,zc+.0),(-W,-d/2-P,zc+.0)],[[0,1,2,3]],WD2,lay=PLANK,jit=0)
        for x in(-w/2+.2,-w*.17,w*.17,w/2-.2): m.box((x,-d/2-P+.18,zc/2+.16),(.17,.17,zc-.2),WD2,lay=BEAM,bev=.025); m.box((x,-d/2-P+.18,.28),(.30,.30,.16),'#b0a48a',lay=STONE,bev=.03); beam(m,(x,-d/2+.3,zc+.42),(x,-d/2-P+.1,zc+.02),.10,.13,WD)
        beam(m,(-w/2,-d/2-P+.18,zc+.02),(w/2,-d/2-P+.18,zc+.02),.16,.20,WD)
        for s in(-1,1):   # 店窗：下半磚堵、木櫃台、上半撐開的窗板
            x=s*w*.29; m.box((x,y-.22,b+.42),(2.35,.42,.84),None,lay=BRICK,bev=0,jit=0); m.box((x,y-.36,b+.90),(2.55,.80,.09),WD3,lay=BEAM); m.wall(x-1.1,x+1.1,b+.94,b+2.05,y-.04,PLAIN,'#2a211b'); m.box((x,y-.55,b+2.18),(2.3,.95,.05),WD3,lay=PLANK,rot=(-.32,0,0),bev=0); [m.cyl((x+q*1.05,y-.10,b+1.5),(x+q*1.05,y-.95,b+2.02),.018,.018,WD2,n=4) for q in(-1,1)]
            for i in range(3): m.box((x,y-.02,b+1.15+i*.32),(2.1,.16,.03),WD,lay=BEAM,bev=0)
            for i in range(10): jar(m,x-.92+i%5*.46,y-.06,.42,b+1.17+.32*(i//5),R.choice(['#7d5138','#4f7d8c','#d9cdb4','#8a4a34']))
            for i,cc in enumerate((['#d98a3a','#7fa34a','#c9563a'] if s<0 else ['#e2c25a','#b98a5a','#d9d2b4'])): basket(m,x-.78+i*.78,y-.42,.92,cc,b+.95)
        doorset(m,0,y-.06,b,1.3,2.1,True,False); lantern(m,-1.45,-d/2-P+.18,zc-.42,1.05); lantern(m,1.45,-d/2-P+.18,zc-.42,1.05); sack(m,w/2-.75,-d/2-.55,1.1,.2); sack(m,w/2-1.25,-d/2-.45,1.,.2); jar(m,-w/2+.55,-d/2-.55,1.25,.2,'#6f4a36',True)
        m.box((0,-d/2-P+.04,zc-.28),(1.95,.09,.62),'#3a2a1e',lay=BEAM,bev=.02)
        m.add([(w/2+.02,-d/2-P-.18,zc-.1),(w/2+.02,-d/2-P-.62,zc-.1),(w/2+.02,-d/2-P-.62,zc-1.45),(w/2+.02,-d/2-P-.18,zc-1.45)],[[0,1,2,3],[3,2,1,0]],'#3f5f8a',lay=PLAIN,jit=0); m.cyl((w/2-.2,-d/2-P+.1,zc-.05),(w/2+.05,-d/2-P-.7,zc-.05),.022,.02,WD2,n=5)
    return m
def potshrub(m,x,y,z,seed):   # 埕上的盆栽：細枝、卵形葉、幾朵白花
    Q=random.Random(seed); c=Vector((x,y,z+.42))
    for i in range(5): a=i*1.26+Q.random(); m.tube([(x,y,z-.12),(x+math.cos(a)*.10,y+math.sin(a)*.10,z+.18),(x+math.cos(a)*.24,y+math.sin(a)*.24,z+.44+.12*Q.random())],[.018,.013,.006],'#7a5b3a',n=4)
    for i in range(58):
        t=1-1.75*(i+.5)/58; a=i*2.39996; w=math.sqrt(max(0,1-t*t)); d=Vector((w*math.cos(a),w*math.sin(a),t)); p=c+Vector((d.x*.33,d.y*.33,d.z*.30))*Q.uniform(.72,1.05); o=(d+Vector((0,0,.35))+Vector((Q.gauss(0,.25),Q.gauss(0,.25),Q.gauss(0,.2)))).normalized(); sd=o.cross(Vector((Q.gauss(0,1),Q.gauss(0,1),1))).normalized(); L=Q.uniform(.13,.19); W=L*.30; tip=p+o*L-Vector((0,0,.03)); mid=p+o*L*.48+d*.012
        vs=[p[:],(mid+sd*W)[:],tip[:],(mid-sd*W)[:]]; m.add(vs,[[0,1,2,3],[3,2,1,0]],Q.choice(['#5f8f43','#74a44e','#4e7c3a','#86b45c']),jit=.06)
    for i in range(7): t=.75-.9*i/7; a=i*2.4+.6; w=math.sqrt(1-t*t); m.ball((c.x+w*math.cos(a)*.35,c.y+w*math.sin(a)*.35,c.z+t*.32),(.026,.026,.022),'#f4efdd',u=5,v=4)
# ======== 公館：三合院。正身燕尾、護龍火形馬背、磚花窗圍牆
def manor(lo=False):
    m=wacuo(lo,8.4,4.4,'none',2.1,2.95,.62,'swallow',1.55,props=False)
    for s in(-1,1):
        k=wacuo(lo,6.0,3.4,'fire',1.5,2.35,.30,'plain',1.10,lant=False,props=False,douzi=False); m.join(k,Matrix.Translation((s*5.6,-4.6,-.10))@Matrix.Rotation(-s*pi/2,4,'Z'))
    m.box((0,-5.05,-.02),(7.6,7.0,.18),None,lay=STONE,bev=0,jit=0)
    for s in(-1,1):
        x=s*3.05; m.box((x,-8.6,.30),(3.1,.34,.62),None,lay=RUBBLE,bev=0,jit=0); m.box((x,-8.6,.925),(3.1,.28,.65),None,lay=BRICK,bev=0,jit=0); m.box((x,-8.6,1.29),(3.2,.42,.10),RT,bev=.02)
        if not lo: [m.deco(x+q*.95,.93,.46,.46,-8.755,W_BRK) for q in(-1,0,1)]
        m.box((s*1.38,-8.6,.95),(.42,.46,1.95),None,lay=BRICK,bev=0,jit=0); m.box((s*1.38,-8.6,2.0),(.60,.64,.14),'#b8ab90',lay=STONE,bev=.03)
    if not lo:
        tileroof(m,2.9,.62,2.42,.42,0,-8.6,over=.18,rafter=False); m.box((0,-8.6,2.24),(3.1,.24,.26),WD,lay=BEAM); [sack(m,-2.6+i*.55,-3.35,1.05,0) for i in range(4)]; sack(m,-2.3,-3.75,1.05); m.box((2.2,-3.5,.38),(1.2,.75,.72),None,lay=PLANK,bev=.02); m.lathe((2.2,-3.5,.76),[(0,0),(.22,0),(.24,.20),(.20,.22),(.18,.06),(0,.05)],'#a27f58',n=10,lay=PLANK); jar(m,3.3,-7.7,1.3,0,'#4f7d8c'); jar(m,-3.3,-7.7,1.3,0,'#4f7d8c')
        for s in(-1,1): potshrub(m,s*3.3,-7.7,.62,3+s)
    return m
# ======== 仙公廟：1890 年前後的茅草殿
def temple(lo=False):
    m=Mesh(); m.box((0,0,.0),(9.4,7.0,.90),None,lay=RUBBLE,bev=0,jit=0); m.box((0,0,.41),(9.55,7.15,.12),'#b8ab90',lay=STONE,bev=.03); b=.45
    for k,(y,dd,zz) in enumerate(((-3.75,.55,.30),(-4.25,.55,.15))): m.box((0,y,zz/2),(3.2,dd,zz),None,lay=STONE,bev=.0 if lo else .02,jit=0)
    h=2.95; w=7.2; d=4.0; cy=.7; m.box((0,cy,b+h/2),(w,d,h),None,lay=ADOBE,bev=0,jit=0); m.box((0,cy,b+.45),(w+.10,d+.10,.90),None,lay=STONE,bev=0,jit=0)
    for s in(-1,1): m.add([(s*w/2,cy-d/2-1.2,b+h-.1),(s*w/2,cy+d/2,b+h-.1),(s*w/2,cy-.5,b+h+1.7)],[[0,1,2] if s>0 else [2,1,0]],None,lay=ADOBE,jit=0); m.add([(s*(w/2-.01),cy-d/2,b+h-.3),(s*(w/2-.01),cy+d/2,b+h-.3),(s*(w/2-.01),2.9,b+h+.15),(s*(w/2-.01),.2,b+h+1.95),(s*(w/2-.01),-2.6,b+h+.15)],[[0,1,2,3,4] if s>0 else [4,3,2,1,0]],None,lay=ADOBE,jit=0)
    thatchroof(m,w,3.75,b+h-.28,2.35,0,.2,over=.70,lo=lo,layers=6)
    y=cy-d/2
    if lo: m.deco(0,b+1.15,1.9,2.2,y-.08,D_DOOR,DOOR); [m.deco(s*2.35,b+1.55,1.1,1.1,y-.08,W_ZHI) for s in(-1,1)]; [m.box((x,-2.6,b+1.4),(.24,.24,2.8),RED,bev=0) for x in(-3.3,-1.35,1.35,3.3)]; return m
    doorset(m,0,y-.08,b,1.75,2.25,False,False); m.deco(0,b+2.62,1.0,.32,y-.04,D_TOP,DOOR); [window(m,s*2.35,y-.03,b+1.62,1.1,1.1,W_ZHI,'#8d3527',PLAIN) for s in(-1,1)]
    for x in(-3.3,-1.35,1.35,3.3):
        m.lathe((x,-2.6,b),[(.0,0),(.26,0),(.27,.10),(.20,.20),(.17,.24),(0,.24)],'#b8ab90',n=12,lay=STONE); m.cyl((x,-2.6,b+.2),(x,-2.6,b+2.72),.145,.13,RED,n=12,lay=PLAIN,jit=0)
        for k in range(2): m.box((x,-2.6,b+2.62+k*.13),(.34+k*.34,.24,.11),['#4f7d8c','#a8483a'][k],bev=.02)
    for s in(-1,1): m.deco(s*1.35,b+1.42,.24,1.75,-2.752,D_L if s<0 else D_R,DOOR)
    beam(m,(-3.6,-2.6,b+2.90),(3.6,-2.6,b+2.90),.22,.26,'#8d3527',PLAIN); beam(m,(-3.6,-2.6,b+2.68),(3.6,-2.6,b+2.68),.12,.10,'#d6a23c',PLAIN)
    for x in(-3.3,-1.35,1.35,3.3): beam(m,(x,-2.5,b+2.86),(x,y,b+2.86),.14,.18,WD)
    m.box((0,-2.76,b+2.16),(2.44,.09,.66),'#3a241b',lay=BEAM,bev=.02); [lantern(m,s*2.33,-2.72,b+2.05,1.30) for s in(-1,1)]
    m.box((0,-1.95,b+.78),(2.0,.62,.09),'#8d3527',bev=.015); [m.box((s*.88,-1.95+q*.22,b+.38),(.09,.09,.76),'#8d3527',bev=.01) for s in(-1,1) for q in(-1,1)]; m.add([(-.95,-2.272,b+.80),(.95,-2.272,b+.80),(.95,-2.272,b+.32),(-.95,-2.272,b+.32)],[[3,2,1,0]],'#d8a43c',jit=0)
    for i in range(3): m.lathe((-.5+i*.5,-1.95,b+.82),[(0,0),(.08,0),(.15,.05),(.14,.05),(0,.03)],'#e9e2d0',n=9); [m.ball((-.5+i*.5+.06*math.cos(k*2.1),-1.95+.06*math.sin(k*2.1),b+.90+.05*(k==3)),.05,['#d9703a','#c9443a','#e2b84a'][i],u=6,v=4) for k in range(4)]
    m.lathe((0,-5.6,0),[(0,.0),(.34,.0),(.36,.08),(.20,.20),(.20,.34),(.50,.55),(.60,.85),(.55,.98),(.47,.98),(.46,.86),(0,.84)],'#8a8263',n=18)
    for s in(-1,1): m.tube([(s*.52,-5.6,.80),(s*.80,-5.6,.98),(s*.78,-5.6,1.28)],.048,'#8a8263',n=6)
    for i in range(3): a=i*2.09; m.cyl((math.cos(a)*.24,-5.6+math.sin(a)*.24,.0),(math.cos(a)*.30,-5.6+math.sin(a)*.30,.30),.07,.05,'#8a8263',n=6)
    for i in range(9): x,q=R.uniform(-.28,.28),R.uniform(-.24,.24); m.cyl((x,-5.6+q,.82),(x*1.1,-5.6+q*1.1,1.36),.010,.010,'#b8442f',n=4,cap=False)
    for s in(-1,1):
        m.cyl((s*4.55,-4.6,-.2),(s*4.55,-4.6,5.0),.055,.035,'#a99a55',n=7,lay=BAM); vs=[];fs=[]
        for j in range(7): z=4.7-j*.42; sw=.10*math.sin(j*.9); vs+=[(s*4.62,-4.6+sw*.2,z),(s*(5.42),-4.6+sw,z)]
        for j in range(6): f=[j*2,j*2+1,j*2+3,j*2+2]; fs+=[f,f[::-1]]
        m.add(vs,fs,'#d8a43c',jit=0,smooth=False); m.add([(v[0]+(s*.12 if i%2==0 else -s*.12),v[1]+q*.012,v[2]-.10*(1-2*(i//2)/6)) for q in(-1,) for i,v in enumerate(vs)],[f for k,f in enumerate(fs) if k%2==(0 if s<0 else 1)],RED,jit=0)
    return m
def shrine():
    m=Mesh(); m.box((0,0,.06),(1.75,1.6,.42),None,lay=STONE,bev=.03,jit=0); [m.box((s*.52,.18,.72),(.18,1.0,.95),None,lay=STONE,bev=.02,jit=0) for s in(-1,1)]; m.box((0,.62,.72),(1.2,.14,.95),None,lay=STONE,bev=0,jit=0); m.box((0,.18,1.22),(1.36,1.12,.12),None,lay=STONE,bev=.02,jit=0); m.wall(-.44,.44,.27,1.16,.54,PLAIN,'#7d2f24')
    m.box((0,.30,.36),(.80,.40,.18),'#8d3527',bev=.02); m.lathe((0,.34,.45),[(.0,0),(.17,0),(.18,.16),(.13,.32),(.0,.36)],'#c0402f',n=10); m.ball((0,.30,.86),(.095,.09,.105),'#eec39a',u=9,v=7); m.ball((0,.25,.80),(.07,.05,.09),'#f2efe6',u=7,v=5); m.lathe((0,.31,.92),[(.10,0),(.10,.05),(.05,.10),(0,.11)],'#2f2a36',n=8); m.box((0,-.33,1.12),(.95,.03,.16),'#c23c2d',bev=0)
    for s in(-1,1): m.deco(s*.52,.72,.15,.80,-.335,D_L if s<0 else D_R,DOOR)
    tileroof(m,1.25,.86,1.30,.46,0,.10,over=.20,ridge='swallow',curve=.08,rafter=False); m.lathe((0,-.58,.27),[(0,0),(.12,0),(.17,.14),(.14,.16),(0,.13)],'#8a8263',n=10); [m.cyl((q*.05,-.58,.38),(q*.07,-.58,.66),.008,.008,'#b8442f',n=4,cap=False) for q in(-1,0,1)]; lantern(m,-.72,-.22,.92,.42,False); lantern(m,.72,-.22,.92,.42,False); return m
# ======== 打鐵寮：四面通風的茅草寮。土造火爐、推拉木風箱、樹頭上的鐵砧、淬火水桶、木炭與打好的農具
def smithy(lo=False):
    m=Mesh(); IR='#4a4744'; IR2='#6b6761'
    for x in(-2.2,0,2.2):
        for y,h in((-1.45,2.18),(1.45,2.18)):
            if x==0 and y<0: continue
            m.cyl((x,y,-.4),(x+.02,y,h),.085,.075,WD2,n=6 if lo else 8,lay=BEAM)
    for y in(-1.45,1.45): m.cyl((-2.55,y,2.16),(2.55,y,2.16),.07,.07,WD3,n=6,lay=BEAM)
    for x in(-2.2,2.2): m.cyl((x,-1.5,2.12),(x,1.5,2.12),.06,.06,WD3,n=6,lay=BEAM); m.cyl((x,0,2.12),(x,0,3.10),.05,.05,WD3,n=6,lay=BEAM)
    thatchroof(m,4.7,1.95,2.16,1.05,0,0,over=.40,lo=lo,layers=4,sag=.09)
    m.wall(-2.2,2.2,0,1.25,1.42,WEAVE)      # 後面編竹半牆
    m.cyl((-2.25,1.42,1.27),(2.25,1.42,1.27),.035,.035,'#a99a55',n=5,lay=BAM)
    # 火爐：土石砌、爐口朝前
    m.box((-1.15,.72,.36),(1.30,.98,.72),None,lay=RUBBLE,bev=.03,jit=0); m.box((-1.15,.72,.74),(1.36,1.04,.08),'#8d7a63',lay=STONE,bev=.03)
    for s in(-1,1): m.box((-1.15+s*.52,.80,.94),(.26,.80,.36),'#7d6a55',lay=RUBBLE,bev=.04)
    m.box((-1.15,1.12,1.02),(1.10,.20,.52),'#7d6a55',lay=RUBBLE,bev=.04)
    for i in range(9 if not lo else 4): a=i*2.4; r=.055*math.sqrt(i)*1.5; m.ball((-1.15+math.cos(a)*r*1.3,.72+math.sin(a)*r,.80+.03*(i%3)),.075,['#2a2422','#ff7a2c','#ffb24a'][i%3 if i<7 else 0],u=6,v=4,jit=.05)
    if lo: return m
    # 風箱（長木箱、拉桿朝外）
    m.box((.10,.92,.40),(1.00,.46,.52),'#9a7448',lay=PLANK,bev=.02); m.box((.10,.92,.68),(1.06,.52,.05),WD3,lay=BEAM,bev=.01)
    for x in(-.36,.56): m.box((x,.92,.40),(.05,.50,.56),WD2,lay=BEAM,bev=.01); m.box((x,.92,.08),(.10,.44,.16),WD2,lay=BEAM,bev=0)
    for z in(.32,.50): m.cyl((.56,.92,z),(1.02,.92,z),.016,.016,WD3,n=5)
    m.cyl((1.02,.92,.24),(1.02,.92,.60),.024,.024,WD2,n=6); m.cyl((-.36,.92,.42),(-.62,.86,.70),.045,.040,'#6d5a48',n=6)
    # 鐵砧與樹頭
    m.lathe((-.05,-.45,0),[(.33,-.2),(.30,.05),(.265,.30),(.27,.50),(0,.51)],'#84654a',n=12,lay=BEAM); m.box((-.05,-.45,.60),(.34,.22,.18),IR,bev=.02); m.box((-.05,-.45,.72),(.46,.26,.08),IR2,bev=.015); m.cyl((.17,-.45,.71),(.40,-.45,.735),.055,.012,IR2,n=7)
    m.box((-.12,-.46,.775),(.24,.05,.025),'#ff8a35',bev=0,jit=0)                         # 燒紅的鐵
    m.cyl((.42,-.62,.02),(.52,-.18,.50),.018,.018,WD3,n=5); m.box((.525,-.16,.55),(.09,.20,.10),IR,rot=(.8,0,0),bev=.01)   # 靠著樹頭的大鎚
    # 淬火水桶、木炭簍、鐵料
    m.lathe((-.95,-.42,0),[(0,0),(.22,0),(.27,.40),(.25,.40),(.235,.33),(0,.33)],'#8f6b43',n=12,lay=PLANK); m.lathe((-.95,-.42,.332),[(0,0),(.232,0)],'#4a6a6c',n=12)
    for z in(.09,.30): m.lathe((-.95,-.42,z),[(.236+z*.11,0),(.244+z*.11,.03)],'#3e3a36',n=12)
    basket(m,-1.75,-.15,1.15,'#2b2624'); basket(m,-1.86,.42,.95,'#2b2624')
    for i in range(5): m.box((1.72,.55+i*.07,.05+.035*(i%2)),(.9-.1*i,.05,.03),IR,rot=(0,0,.12*i-.2),bev=0)
    # 掛著與靠著的農具：鋤頭、柴刀、鐮刀
    for i,x in enumerate((.95,1.30,1.65,2.0)):
        m.cyl((x,1.10,.02),(x+.04,1.34,1.55),.020,.018,WD3,n=5); m.box((x,1.02,.10),(.17,.045,.24),IR2,rot=(.35,0,0),bev=.01)
    for i,x in enumerate((-1.9,-1.55,.35,.75)):
        m.cyl((x,1.36,.92),(x,1.36,1.12),.016,.016,WD3,n=5); m.box((x+.01,1.355,.78),(.085 if i%2 else .06,.012,.30),IR2,rot=(0,.05*(i-1),0),bev=.004)
    bench(m,1.35,-.95,1.15); m.cyl((1.05,-.95,.47),(1.62,-.93,.47),.016,.014,IR,n=5); m.cyl((1.05,-.90,.47),(1.62,-.95,.48),.016,.014,IR,n=5); m.box((1.48,-1.02,.49),(.20,.05,.05),IR2,rot=(0,0,.5),bev=.01); jar(m,2.05,-.98,.75)
    firewood(m,-2.0,1.75,3,2,.8); return m
# 茶館門口的八仙桌、椅條、茶壺茶甌
def teaset():
    m=Mesh(); m.box((0,0,.76),(.96,.96,.055),WD3,lay=PLANK,bev=.015); [m.box((0,s*.40,.67),(.80,.03,.10),WD2,lay=BEAM,bev=0) for s in(-1,1)]; [m.box((s*.40,0,.67),(.03,.80,.10),WD2,lay=BEAM,bev=0) for s in(-1,1)]
    for x in(-1,1):
        for y in(-1,1): m.box((x*.41,y*.41,.37),(.06,.06,.76),WD2,lay=BEAM,bev=.008)
    for s in(-1,1): bench(m,0,s*.82,1.12)
    m.lathe((.05,.04,.788),[(0,0),(.06,0),(.082,.035),(.075,.075),(.03,.095),(.012,.112),(0,.118)],'#7a3b26',n=12); m.tube([(.125,.04,.82),(.165,.04,.845),(.185,.04,.875)],.011,'#7a3b26',n=5,lay=PLAIN); m.tube([(-.03,.04,.86),(-.075,.04,.862),(-.08,.04,.83),(-.03,.04,.815)],.008,'#7a3b26',n=5,lay=PLAIN)
    for x,y in((-.25,-.20),(.26,-.24),(-.20,.28)): m.lathe((x,y,.788),[(0,0),(.018,0),(.032,.034),(.027,.034),(0,.012)],'#e9e4d6',n=9)
    m.lathe((.28,.25,.788),[(0,0),(.05,0),(.085,.018),(.078,.018),(0,.008)],'#e9e4d6',n=10); [m.ball((.28+.03*math.cos(i*2.1),.25+.03*math.sin(i*2.1),.812),.016,'#b0793f',u=5,v=3) for i in range(5)]; return m
# ======== 紅頭船：平底、沒有龍骨、單桅，船頭漆紅、兩側凸出的大眼。長 9 公尺，屬於小型的一種
def redboat(big=True):   # 小的一種是渡口的雙槳船，同一個船形縮小，沒有桅
    m=Mesh(); L,W=(9.0,2.7) if big else (8.3,2.35); RD='#b23a28'; HU='#8a6a48'
    cq=lambda t:max(0.,math.cos(max(0,abs(t)-.18)/.82*pi/2)); kw=lambda t:(W/2)*(.56+.44*cq(t)**.75) if t<0 else (W/2)*(.66+.34*cq(t)**.8)
    sh=lambda t:(.62*abs(t)**2.4 if t<0 else .82*t**2.4); bt=lambda t:-.32+(.55*max(0,-t-.55)/.45*max(0,-t-.55)/.45 if t<0 else .42*(max(0,t-.62)/.38)**2)
    sec=[(1.,.72),(1.0,.46),(.94,.16),(.80,-.0)]; n=22
    P=lambda t,k,s,o=0.:(s*(sec[k][0]*kw(t)+o),t*L/2,(bt(t)+(sec[k][1])*(.72-bt(t)+sh(t))/.72 if k<3 else bt(t)))
    for s in(-1,1):
        for lo_,hi,col in((0,5,RD),(5,n,HU)):
            vs=[P(-1+2*i/n,k,s) for i in range(lo_,hi+1) for k in range(4)]; r=hi-lo_; fs=[[i*4+k,i*4+k+1,(i+1)*4+k+1,(i+1)*4+k] for i in range(r) for k in range(3)]; m.add(vs,fs if s>0 else [f[::-1] for f in fs],col,lay=PLANK,jit=.02,smooth=False)
        vi=[P(-1+2*i/n,k,s,-.06) for i in range(n+1) for k in range(3)]; fs=[[i*3+k,i*3+k+1,(i+1)*3+k+1,(i+1)*3+k] for i in range(n) for k in range(2)]; m.add(vi,[f[::-1] for f in fs] if s>0 else fs,'#9d7b55',lay=PLANK,jit=.02)
        m.tube([(p[0],p[1],p[2]+.02) for p in(P(-1+2*i/n,0,s) for i in range(n+1))],.055,'#4e3a29',n=6,lay=BEAM); m.tube([(p[0]+s*.03,p[1],p[2]) for p in(P(-1+2*i/n,1,s) for i in range(n+1))],.045,'#5f452e',n=5,lay=BEAM)
    b=[(s*P(-1+2*i/n,3,1)[0],(-1+2*i/n)*L/2,bt(-1+2*i/n)) for i in range(n+1) for s in(-1,1)]; m.add(b,[[i*2+1,i*2,i*2+2,i*2+3] for i in range(n)],HU,lay=PLANK,jit=0)
    for t,f in((-1,1),(1,-1)):   # 船頭與船尾的平板
        v=[P(t,k,-1) for k in range(4)]+[P(t,k,1) for k in range(3,-1,-1)]; m.add(v,[list(range(8))[::-1] if f<0 else list(range(8))],RD if t<0 else HU,lay=PLANK,jit=0)
    for i in range(1,8):          # 甲板橫板
        t=-.86+i*.24; w=kw(t)*1.72; m.box((0,t*L/2,.30+.12*max(0,abs(t)-.6)),(w,.98,.05),'#a5845c' if i%2 else '#987650',lay=PLANK,bev=.0,jit=.03)
    m.box((0,-L/2+.62,.86),(kw(-.95)*1.72,.95,.06),'#a5845c',lay=PLANK,bev=.01); m.box((0,L/2-.66,1.02),(kw(.97)*1.74,1.1,.06),'#a5845c',lay=PLANK,bev=.01)
    for t in(-.62,.34,.70): m.box((0,t*L/2,.64+sh(t)*.9),(kw(t)*1.94,.16,.12),'#5f452e',lay=BEAM,bev=.01)     # 船栱
    for s in(-1,1):               # 大眼：白底、黑瞳、紅圈
        t=-.80; p=P(t,0,s); q=P(t,1,s); c=((p[0]+q[0])/2+s*.045,t*L/2,(p[2]+q[2])/2+.03); d=.16*s
        for r,o,col in((.215,.00,'#e8c25a'),(.175,.03,'#f6f1e2'),(.085,.055,'#1c1a1e')): m.ball((c[0]+s*o,c[1]-.02*o,c[2]),(.055,r*1.15,r),col,u=12,v=8,rot=(0,0,-.14*s))
    # 竹篷：編竹覆箬葉，拱在船艙上
    N=12; y0,y1=.35,2.75; H_=1.28; arc=lambda a,k:(math.cos(a)*(1.22-.01*k),0,.68+math.sin(a)*(H_-.68+.10))
    vs=[];uv=[]
    for j in range(5):
        for i in range(N+1): a=pi*i/N; x,_,z=arc(a,0); vs.append((x,y0+(y1-y0)*j/4,z+.05*math.sin(j*pi/4)*-1)); uv.append((i/N*3.6/.8,(y1-y0)*j/4/.8))
    fs=[[j*(N+1)+i,j*(N+1)+i+1,(j+1)*(N+1)+i+1,(j+1)*(N+1)+i] for j in range(4) for i in range(N)]
    m.add([(v[0]*1.02,v[1],v[2]+.02) for v in vs],[f[::-1] for f in fs],'#c4a566',lay=WEAVE,jit=0,smooth=True,uvs=[[uv[k] for k in f[::-1]] for f in fs]); m.add(vs,fs,'#8f7748',lay=WEAVE,jit=0,smooth=True,uvs=[[uv[k] for k in f] for f in fs])
    for j in range(5): y=y0+(y1-y0)*j/4; m.tube([(math.cos(pi*i/N)*1.27,y,.68+math.sin(pi*i/N)*(H_-.68+.13)-.05*math.sin(j*pi/4)) for i in range(N+1)],.026,'#a99a55',n=5,lay=BAM)
    if not big:
        for s in(-1,1): m.cyl((s*.55,-2.6,.95),(s*2.55,-3.5,.10),.035,.030,'#9a7850',n=6,lay=BEAM); m.box((s*2.75,-3.6,.03),(.62,.20,.05),'#9a7850',rot=(0,s*.38,s*.42),lay=PLANK,bev=.01)
        m.box((0,-1.9,.62),(kw(-.5)*1.74,.34,.07),'#a5845c',lay=PLANK,bev=.01); m.box((0,2.95,.80),(kw(.8)*1.7,.34,.07),'#a5845c',lay=PLANK,bev=.01); m.cyl((-.62,-1.2,.45),(-.60,3.3,.66),.03,.024,'#a99a55',n=5,lay=BAM)
        for v in range(len(m.v)): m.v[v]=m.v[v]*.68
        return m
    # 桅與帆：竹骨硬帆，薯榔染成的赭褐色
    mx,my=0,-1.05; m.cyl((mx,my,-.2),(mx,my-.35,7.2),.105,.055,'#7a5a3c',n=9,lay=BEAM); m.box((mx,my,.42),(.42,.42,.22),'#5f452e',lay=BEAM,bev=.02)
    K=7; ang=.42; ca,sa=math.cos(ang),math.sin(ang); zb,zt=1.95,6.55
    def S(u,v,off=0.):   # u 由前緣到後緣，v 由下到上
        w=2.95-.75*v**1.6; x=(u-.26)*w; bl=.30*math.sin(pi*min(1,max(0,u)))*(1-.4*v)*(.75+.25*math.cos(v*K*2*pi)); z=zb+(zt-zb)*v+(.42*v+.12)*(u-.26)*1.0; yy=my-.35*(z/7.2)
        return (mx+.10+x*sa+(bl+off)*ca,yy+x*ca-(bl+off)*sa,z)
    for two in(0,1):
        o=len(m.v); nu,nv=8,K*3; vs=[S(i/nu,j/nv,.006 if two else -.006) for j in range(nv+1) for i in range(nu+1)]; fs=[[j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i] for j in range(nv) for i in range(nu)]
        n0=len(m.f); m.add(vs,fs if two else [f[::-1] for f in fs],'#a8663a',lay=PLAIN,jit=0,smooth=True)
        for q in range(n0,len(m.f)): r=(q-n0)//nu; g=(.86+.13*(r%3)-.10*(r//3%2))*(1-.10*((q-n0)%nu==3)); m.c[q]=[tuple(min(1,x*g) for x in c[:3])+(1,) for c in m.c[q]]
    for j in range(K+1): m.tube([S(i/8,j/K,.03) for i in range(9)],.030 if 0<j<K else .045,'#a99a55' if 0<j<K else '#7a5a3c',n=5,lay=BAM if 0<j<K else BEAM)
    for j in range(1,K+1,1): p=S(1.0,j/K); m.cyl(p,(p[0]*.2,L/2-.8,1.55),.008,.008,'#b9a37c',n=3,cap=False)
    m.cyl((mx,my-.35,7.1),(0,-L/2+.25,1.25),.010,.010,'#b9a37c',n=4,cap=False)
    # 船尾的舵與櫓
    m.box((0,L/2+.12,.10),(.07,.52,1.25),'#6f5238',lay=PLANK,bev=.01); m.cyl((0,L/2-.02,.4),(0,L/2-.10,1.62),.045,.04,'#5f452e',n=7,lay=BEAM); m.cyl((0,L/2-.10,1.55),(0,L/2-1.15,1.72),.035,.028,'#7a5a3c',n=6,lay=BEAM)
    m.cyl((.95,L/2-2.4,1.25),(1.25,L/2+1.9,.55),.035,.05,'#9a7850',n=6,lay=BEAM); m.box((1.28,L/2+2.25,.48),(.05,.95,.20),'#9a7850',rot=(.16,0,0),lay=PLANK,bev=.01)
    for i in range(3): m.cyl((-1.05+.07*i,-2.9,.80+.03*i),(-1.10+.06*i,1.6,.92+.03*i),.026,.022,'#a99a55',n=5,lay=BAM)   # 竹篙
    # 艙面的貨：茶簍與布袋
    for x,y,s in((-.55,-2.45,1.25),(.10,-2.55,1.2),(.62,-2.15,1.2),(-.15,-1.85,1.15)): basket(m,x,y,s*1.25,None,.33); m.lathe((x,y,.33+.26*s*1.25),[(.29*s*1.25,0),(.24*s*1.25,.07),(.10*s,.14),(0,.15)],'#d9cda8',n=11,lay=WEAVE)
    sack(m,.55,-.35,1.1,.33); sack(m,-.45,-.30,1.15,.33); sack(m,.10,-.15,1.05,.33); jar(m,-.62,3.35,.85,.36)
    # 跳板搭到岸上
    m.box((3.05,1.55,.70),(4.0,.46,.06),'#9d7b55',rot=(0,.16,0),lay=PLANK,bev=.01); [m.box((3.05+dx,1.55,.745-dx*.161),(.05,.42,.03),'#7a5a3c',lay=BEAM,bev=0) for dx in(-1.4,-.7,0,.7,1.4)]
    m.tube([(1.0,-3.4,1.05),(2.2,-3.5,.62),(3.4,-3.6,.45),(4.7,-3.7,.62)],.018,'#b9a37c',n=5); m.cyl((4.7,-3.7,-.4),(4.7,-3.7,.85),.07,.06,'#5f452e',n=7,lay=BEAM); return m
# ======== 庄裡的日常：石砌水井、舂臼與石磨、菜圃、晾衣竹篙
def well():
    m=Mesh(); n=14; r0,r1,h=.50,.70,.56; q=random.Random(5)
    for k in range(3):   # 三皮塊石疊成的井欄
        z0,z1=h*k/3,h*(k+1)/3
        for i in range(n):
            a0,a1=2*pi*(i+.5*(k%2)+.03)/n,2*pi*(i+1+.5*(k%2)-.03)/n; o=r1+q.uniform(-.02,.035); P=[(math.cos(a)*r,math.sin(a)*r,z) for z in(z0+.008,z1-.004) for a,r in((a0,r0),(a1,r0),(a1,o),(a0,o))]
            m.add(P,[[0,1,2,3],[7,6,5,4],[6,7,3,2],[7,4,0,3],[5,6,2,1],[4,5,1,0]],'#9b978a',lay=STONE,jit=.10)
    m.lathe((0,0,-.9),[(r0,0),(r0+.01,.95)],'#6d6a60',n=n,inside=True,lay=RUBBLE); m.lathe((0,0,-.32),[(0,0),(r0,0)],'#2e4a48',n=n,lay=PLAIN,jit=0)
    m.add([(math.cos(2*pi*i/16)*r,math.sin(2*pi*i/16)*r,z) for r,z in((.66,.05),(1.55,.045),(1.68,-.10)) for i in range(16)],[[j*16+i,j*16+(i+1)%16,(j+1)*16+(i+1)%16,(j+1)*16+i][::-1] for j in range(2) for i in range(16)],'#9b978a',lay=RUBBLE)
    def pail(x,y,z,k=1.): m.lathe((x,y,z),[(0,.02),(.105*k,.02),(.105*k,0),(.13*k,0),(.155*k,.25*k),(.135*k,.25*k),(.115*k,.05)],None,n=11,lay=PLANK); [m.lathe((x,y,z+zz*k),[(.137*k+.08*zz*k,0),(.143*k+.08*zz*k,.018)],'#b39a58',n=11,lay=BAM) for zz in(.05,.18)]; m.tube([(x+.142*k*math.cos(t),y,z+.24*k+.20*k*math.sin(t)) for t in np.linspace(0,pi,7)],.011,'#8a6a48',n=4)
    pail(.98,-.52,.05); pail(1.12,.18,.05,.94); m.cyl((-.95,-.55,.05),(-.40,.36,.60),.022,.020,None,n=6,lay=BAM); m.tube([(.98,-.52,.49),(.80,-.40,.52),(.62,-.28,.58),(.50,-.16,.56),(.46,-.12,.2)],.012,'#b39a58',n=4,lay=PLAIN)
    m.box((-1.12,.55,.10),(.66,.42,.13),'#9b978a',rot=(0,.03,.5),lay=STONE,bev=.03); return m   # 洗衣石板
def mortar():
    m=Mesh(); m.lathe((0,0,0),[(.24,-.05),(.27,.02),(.22,.10),(.30,.30),(.33,.46),(.27,.46),(.20,.28),(.09,.20),(0,.18)],'#9b978a',n=14,lay=STONE); m.lathe((0,0,.21),[(0,.04),(.10,.045),(.165,.02)],'#e6dcc6',n=10,lay=PLAIN)
    m.cyl((.05,.02,.24),(.34,.10,1.10),.052,.050,None,n=8,lay=BEAM); m.cyl((.16,.05,.56),(.23,.07,.76),.034,.034,None,n=8,lay=BEAM); X=1.15   # 舂臼與木杵；石磨架在木桶上
    for a in(0,1,2,3): c,q=math.cos(a*pi/2+.78),math.sin(a*pi/2+.78); m.cyl((X+c*.40,q*.40,-.05),(X+c*.30,q*.30,.50),.036,.032,None,n=6,lay=BEAM)
    m.box((X,0,.42),(.62,.07,.07),WD2,rot=(0,0,.78),lay=BEAM); m.box((X,0,.42),(.62,.07,.07),WD2,rot=(0,0,-.78),lay=BEAM); m.lathe((X,0,.47),[(0,0),(.36,0),(.38,.08),(.34,.08),(.32,.03),(0,.03)],'#85837a',n=16,lay=STONE); m.lathe((X,0,.50),[(0,0),(.235,0),(.235,.12),(0,.12)],'#9b978a',n=16,lay=STONE); m.lathe((X,0,.625),[(0,0),(.235,0),(.235,.125),(.20,.14),(.17,.115),(.05,.09),(0,.09)],'#9b978a',n=16,lay=STONE); m.cyl((X+.23,0,.69),(X+.46,.05,.69),.022,.02,None,n=6,lay=BEAM); m.cyl((X+.43,.05,.66),(X+.43,.05,.86),.018,.018,None,n=6,lay=BEAM)
    m.lathe((.42,-.72,.0),[(0,.02),(.34,.02),(.40,.09),(.38,.09),(.33,.035)],None,n=16,lay=WEAVE,jit=0); m.ball((.42,-.72,.04),(.26,.26,.05),'#d8cba6',u=10,v=4); m.lathe((-.62,-.35,.0),[(0,.02),(.20,.02),(.27,.30),(.25,.30),(.19,.05)],None,n=12,lay=WEAVE,jit=0); m.ball((-.62,-.35,.22),(.22,.22,.09),'#cbb377',u=9,v=5); return m
def vegplot():
    m=Mesh(); q=random.Random(8); MUDD='#7d6446'
    def leaf(x,y,z,a,L,w,up,col,curl=.35):
        c,s=math.cos(a),math.sin(a); P=[(x,y,z)]+[(x+c*L*t-s*w*k*o,y+s*L*t+c*w*k*o,z+L*(up*t-curl*t*t)+abs(o)*w*.28) for t,k in((.45,.80),(.82,1.),) for o in(-1,0,1)]+[(x+c*L*1.02,y+s*L*1.02,z+L*(up*1.02-curl*1.06))]
        F=[[0,1,2],[0,2,3],[1,4,5,2],[2,5,6,3],[4,7,5],[5,7,6]]; m.add(P,F+[f[::-1] for f in F],col,lay=PLAIN,jit=.10,smooth=True)
    for r in range(3):   # 三畦：芥菜、蒜、番薯葉
        x0=-1.15+r*1.15; n=9; vs=[];fs=[]
        for i in range(n):
            y=-1.75+3.5*i/(n-1); e=1 if 0<i<n-1 else .55
            for u,z in((-.46,-.08),(-.36,.13),(0,.17),(.36,.13),(.46,-.08)): vs.append((x0+u*(1 if e==1 else .85)+q.uniform(-.03,.03),y+q.uniform(-.03,.03),(z if z<0 else z*e+q.uniform(-.015,.02))))
        fs=[[i*5+j,i*5+j+1,(i+1)*5+j+1,(i+1)*5+j] for i in range(n-1) for j in range(4)]; m.add(vs,fs,MUDD,lay=PLAIN,jit=.09,smooth=True)
        if r==0:
            for i in range(8):
                for o in(-1,1): x,y=x0+o*.19+q.uniform(-.03,.03),-1.55+i*.44+q.uniform(-.05,.05); k=q.uniform(.8,1.12); [leaf(x,y,.15,j*2.4+q.uniform(-.2,.2),(.15+.012*j)*k,.062*k,1.1-.10*j,q.choice(['#6f9a42','#7fa84a','#5f8a3a'])) for j in range(6)]
        elif r==1:
            for i in range(15):
                for o in(-1,0,1): x,y=x0+o*.20+q.uniform(-.03,.03),-1.6+i*.23; [leaf(x,y,.15,q.uniform(0,6.28),.26*q.uniform(.8,1.1),.016,1.5,q.choice(['#8aa868','#7a9c5c']),.7) for j in range(2)]
        else:
            for i in range(46): x,y=x0+q.uniform(-.38,.38),q.uniform(-1.7,1.7); leaf(x,y,.13+q.uniform(0,.05),q.uniform(0,6.28),.13,.055,.45,q.choice(['#4f7f3a','#5d8d42','#6a8a48']),.3)
    # 竹籬：防雞鴨啄菜
    W,D=1.95,2.1
    for (ax,ay),(bx,by) in(((-W,-D),(W,-D)),((W,-D),(W,D)),((W,D),(-W,D)),((-W,D),(-W,-.55))):
        L=math.hypot(bx-ax,by-ay); k=int(L/.30)
        for i in range(k+1): x,y=ax+(bx-ax)*i/k,ay+(by-ay)*i/k; m.cyl((x,y,-.15),(x+q.uniform(-.03,.03),y+q.uniform(-.03,.03),.66+q.uniform(-.07,.08)),.017,.014,None,n=4,lay=BAM,cap=False)
        for z in(.22,.48): m.cyl((ax,ay,z),(bx,by,z+q.uniform(-.02,.02)),.015,.015,None,n=4,lay=BAM,cap=False)
    return m
def laundry():
    m=Mesh(); q=random.Random(3)
    for s in(-1,1):
        for t in(-1,1): m.cyl((s*1.75+t*.03,t*.42,-.1),(s*1.75-t*.03,-t*.10,1.92),.026,.022,None,n=6,lay=BAM)
    m.cyl((-2.1,0,1.72),(2.1,0,1.74),.026,.022,None,n=7,lay=BAM)
    def cloth(pts,col,z0=1.72,n=7):   # 衣物輪廓：(x,z 下緣)；布面垂墜成波
        vs=[];fs=[]; K=len(pts)
        for j in range(n):
            t=j/(n-1)
            for i,(x,zt,zb) in enumerate(pts): vs.append((x,.035*math.sin(x*11+j*.5)*t+.03*math.sin(x*5)*t,zt+(zb-zt)*t))
        for j in range(n-1):
            for i in range(K-1): fs.append([j*K+i,j*K+i+1,(j+1)*K+i+1,(j+1)*K+i])
        m.add(vs,fs+[f[::-1] for f in fs],col,lay=PLAIN,jit=.02,smooth=True)
    X=-1.0; cloth([(X-.62,1.70,1.40),(X-.36,1.73,1.42),(X-.30,1.74,.86),(X-.10,1.74,.84),(X+.10,1.74,.85),(X+.30,1.74,.86),(X+.36,1.73,1.42),(X+.62,1.70,1.40)],'#3b5f8e')
    X=.28; cloth([(X-.24,1.73,.80),(X-.02,1.73,.82)],'#5a6a78'); cloth([(X+.02,1.73,.82),(X+.24,1.73,.80)],'#5a6a78'); cloth([(X-.24,1.73,1.36),(X,1.74,1.34),(X+.24,1.73,1.36)],'#5a6a78')
    X=1.18; cloth([(X-.34,1.73,1.12),(X-.11,1.73,1.10),(X+.11,1.73,1.11),(X+.34,1.73,1.12)],'#d8cfb8'); return m
def build(names=None):
    for n,f in(('house_thatch',caocuo),('house_tile',lambda lo=False: wacuo(lo,lant='lamp')),('shop',shop),('manor',manor),('temple',temple)):
        fin(f(False),n,1.6); fin(f(True),n+'_L',1.6,.7,8)
    fin(shrine(),'shrine',.8); fin(smithy(),'smithy',1.0); fin(smithy(True),'smithy_L',1.0,.7,8); fin(teaset(),'teaset',.6); fin(well(),'well',.8); fin(mortar(),'mortar',.6); fin(vegplot(),'vegplot',.5); fin(laundry(),'laundry',.8); fin(redboat(),'redboat',.9); fin(redboat(False),'boat',.7)
