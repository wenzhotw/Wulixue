# 建築幾何：安溪式民居、草厝、店仔、公館、茅草廟。所有材質共用一張 16 層貼圖陣列，一棟一次繪製
import kit, math, numpy as np, random, bmesh
from kit import Mesh as KM, lin, Vector, Matrix, Euler, BVHTree, pi
MEAN=np.load('/tmp/arch_mean.npy'); R=random.Random(11)
ADOBE,TUBI,BRICK,DOUZI,RUBBLE,STONE,PLANK,BEAM,TILE,THATCH,LIME,DOOR,WIN,BAM,WEAVE,PLAIN=range(16)
SIZE=[2.2,1.6,1.35,1.30,1.6,1.9,1.5,1.7,1.,1.3,2.6,1.,1.,.9,.8,2.]
LAY={'#8a6a48':BEAM,'#6f5238':BEAM,'#a5855c':BEAM,'#c9a878':ADOBE,'#b38f62':ADOBE,'#c0a05e':THATCH,'#9c7f45':THATCH,'#b3944f':THATCH,'#9b978a':STONE,'#85837a':STONE,'#b4694c':BRICK,'#a7825a':ADOBE}
class Mesh(KM):
    def __init__(s): super().__init__(); s.lay=[]
    def add(s,vs,fs,col,smooth=False,jit=.05,grad=0.,uvs=None,nrm=None,lay=None,off=None,uvm=None,vuv=None,vn=None):
        """vuv、vn：每個頂點一筆的貼圖座標與法線（面與面共用，頂點數才省得下來）"""
        n0=len(s.f); L=lay if lay is not None else (LAY.get(col,PLAIN) if isinstance(col,str) else PLAIN); c=col if col is not None else '#ffffff'
        if vuv is not None: uvs=[[vuv[a] for a in f] for f in fs]
        if vn is not None: nrm=[[vn[a] for a in f] for f in fs]
        super().add(vs,fs,c,smooth=smooth,jit=jit,grad=grad,nrm=nrm); A=np.array([v[:] if hasattr(v,'to_tuple') else v for v in vs],float); q=A-A.mean(0); sz=SIZE[L]; k=.5/np.maximum(MEAN[L],.02) if (col is not None) else np.array([.5]*3)
        if L in(BEAM,BAM,THATCH) and not uvs:
            _,_,vt=np.linalg.svd(q if len(q)>2 else np.eye(3),full_matrices=False); ax=vt[0]; o=(R.uniform(0,7),R.uniform(0,7)) if off is None else off
        else: ax=None; o=(0,0) if off is None else off
        flat=smooth and L==PLAIN and not uvs   # 素色圓面：整片用同一個投影，接縫才不會把頂點拆開
        for i in range(n0,len(s.f)):
            f=s.f[i]; P=np.array([s.v[a][:] for a in f]); s.lay.append(L); s.c[i]=[tuple(min(1.,x*kk) for x,kk in zip(cc[:3],k))+(1,) for cc in s.c[i]]
            if uvs: s.uv[i]=[tuple(x) for x in uvs[i-n0]]; continue
            if flat: s.uv[i]=[((p[0]*.8+p[1]*.6)/sz+o[0],-p[2]/sz+o[1]) for p in P]; continue
            n=np.cross(P[1]-P[0],P[2]-P[0]); n=n/(np.linalg.norm(n)+1e-9)
            if ax is not None:
                a=ax-n*(ax@n); a=a/np.linalg.norm(a) if np.linalg.norm(a)>.25 else np.cross(n,[.3,.9,.1]); b=np.cross(n,a); u,v=P@a/sz+o[0],P@b/sz+o[1]; s.uv[i]=[(x,y) for x,y in zip(u,v)] if L==BEAM else [(y,x) for x,y in zip(u,v)]
            elif abs(n[2])>.72: s.uv[i]=[(p[0]/sz+o[0],p[1]/sz+o[1]) for p in P]
            else: h=np.cross([0,0,1.],n); h/=np.linalg.norm(h)+1e-9; s.uv[i]=[(p@h/sz+o[0],-p[2]/sz+o[1]) for p in P]
        return s
    def box(s,c,sz,col,rot=(0,0,0),bev=.02,taper=1.,lay=None,jit=.05,hide='',smooth=False,k=1.,**_):
        """倒角方塊：24 個頂點，法線取所屬的大面，倒角靠內插變圓。hide 列出看不到的面（xXyYzZ 是負正方向）；貼著地的底面自動省掉。k 放大貼圖密度"""
        L=lay if lay is not None else (LAY.get(col,PLAIN) if isinstance(col,str) else PLAIN); h=[max(q,1e-4)/2 for q in sz]; b=min(bev,min(sz)*.3); turned=any(abs(q)>1e-6 for q in rot); M=Euler(rot).to_matrix(); C=Vector(c)
        if not turned and c[2]-h[2]<=.011: hide+='z'
        V=[];N_=[];UV=[];F=[];ix={}; S=SIZE[L]/k; mx=max(range(3),key=lambda a:h[a]); o=(R.uniform(0,7),R.uniform(0,7)) if L in(BEAM,BAM,THATCH) else (0,0)
        for a in range(3):
            for sg in(-1,1):
                if 'xyz'[a] in hide and sg<0 or 'XYZ'[a] in hide and sg>0: continue
                t1,t2=[q for q in range(3) if q!=a]; quad=[]
                for u,v in((-1,-1),(1,-1),(1,1),(-1,1)):
                    p=[0,0,0]; p[a]=sg*h[a]; p[t1]=u*(h[t1]-b); p[t2]=v*(h[t2]-b)
                    if taper!=1 and p[2]>0: p[0]*=taper; p[1]*=taper
                    n=Vector((0,0,0)); n[a]=sg; w=M@Vector(p)+C; key=[0,0,0]; key[a]=sg; key[t1]=u; key[t2]=v; ix[(a,*key)]=len(V); quad.append(len(V)); V.append(w[:]); N_.append((M@n)[:]); g=p if turned else [p[i]+c[i] for i in range(3)]
                    if L in(BEAM,BAM,THATCH): m_=mx if mx!=a else t1; r_=[q for q in range(3) if q not in(a,m_)][0]; uv=(g[m_]/S+o[0],g[r_]/S+o[1]+a*.31); UV.append(uv if L==BEAM else uv[::-1])
                    elif a==2: UV.append((g[0]/S,g[1]/S))
                    else: hx=(-g[0] if sg>0 else g[0]) if a==1 else (g[1] if sg>0 else -g[1]); UV.append((hx/S,-g[2]/S))
                nn=(Vector(V[quad[1]])-Vector(V[quad[0]])).cross(Vector(V[quad[2]])-Vector(V[quad[0]])); F.append(quad if nn.dot(M@n)>0 else quad[::-1])
        if b>.0015:
            for a in range(3):      # 十二條邊
                t1,t2=[q for q in range(3) if q!=a]
                for u in(-1,1):
                    for v in(-1,1):
                        def g_(face,e): q=[0,0,0]; q[a]=e; q[t1]=u; q[t2]=v; return ix.get((face,*q))
                        f=[g_(t1,-1),g_(t1,1),g_(t2,1),g_(t2,-1)]
                        if None in f: continue
                        d=Vector((0,0,0)); d[t1]=u; d[t2]=v; nn=(Vector(V[f[1]])-Vector(V[f[0]])).cross(Vector(V[f[2]])-Vector(V[f[0]])); F.append(f if nn.dot(M@d)>0 else f[::-1])
            for u in(-1,1):         # 八個角
                for v in(-1,1):
                    for w_ in(-1,1):
                        f=[ix.get((a,u,v,w_)) for a in range(3)]
                        if None in f: continue
                        nn=(Vector(V[f[1]])-Vector(V[f[0]])).cross(Vector(V[f[2]])-Vector(V[f[0]])); F.append(f if nn.dot(M@Vector((u,v,w_)))>0 else f[::-1])
        return s.add(V,F,col,smooth=True,jit=min(jit,.099),lay=L,vuv=UV,vn=N_)
    def _ring(s,L,o,ln,ang,r,k=1.):
        """圓柱面的貼圖座標：木料沿軸向，竹子一圈正好一根，其他照實際尺寸展開"""
        S=SIZE[L]/k
        if L==BAM: return ((o[0]+ang)/8,ln/S+o[1])
        a=ang*2*pi*r/S; return (ln/S+o[0],a+o[1]) if L==BEAM else (a+o[0],-ln/S+o[1]) if L!=THATCH else (a+o[0],ln/S+o[1])
    def tube(s,pts,rad,col,n=7,snap=False,lay=None,jit=.05,cap=True,k=1.,smooth=True,**_):
        if snap: pts=[s.snap(p,.002) for p in pts]
        L=lay if lay is not None else (LAY.get(col,PLAIN) if isinstance(col,str) else PLAIN); pts=[Vector(p) for p in pts]; m=len(pts); V=[];N_=[];UV=[];F=[]; ln=0.; o=(R.randrange(8),R.uniform(0,7)) if L==BAM else (R.uniform(0,7),R.uniform(0,7)) if L in(BEAM,THATCH) else (0,0); rs=[rad[i] if hasattr(rad,'__len__') else rad for i in range(m)]; ra=max(rs)
        for i,p in enumerate(pts):
            d=(pts[min(i+1,m-1)]-pts[max(i-1,0)]).normalized(); q=d.to_track_quat('Z','Y') if i==0 else d0.rotation_difference(d)@q; d0=d; ln+=(p-pts[i-1]).length if i else 0; sl=(rs[max(i-1,0)]-rs[min(i+1,m-1)])/max(1e-5,(pts[min(i+1,m-1)]-pts[max(i-1,0)]).length)
            for a in range(n+1): t=2*pi*a/n; e=q@Vector((math.cos(t),math.sin(t),0)); V.append((p+e*rs[i])[:]); N_.append((e+d*sl).normalized()[:]); UV.append(s._ring(L,o,ln,a/n,ra,k))
        for i in range(m-1):
            for a in range(n): F.append([i*(n+1)+a,i*(n+1)+a+1,(i+1)*(n+1)+a+1,(i+1)*(n+1)+a])
        if cap:   # 端面：太細、埋在地裡的不畫
            for e_,p,d in((0,pts[0],pts[0]-pts[1]),(m-1,pts[-1],pts[-1]-pts[-2])):
                if rs[e_]<.012 or (p.z<=.02 and d.z<0) or cap in('a','b') and (cap=='a')!=(e_==0): continue
                z=len(V); d=d.normalized(); base=e_*(n+1)
                for a in range(n): V.append(V[base+a]); N_.append(d[:]); UV.append((UV[base][0]+.15*math.cos(2*pi*a/n)*rs[e_],UV[base][1]+.15*math.sin(2*pi*a/n)*rs[e_]))
                F.append([z+a for a in range(n)] if e_ else [z+a for a in range(n)][::-1])
        return s.add(V,F,col,smooth=smooth,jit=min(jit,.099),lay=L,vuv=UV,vn=N_ if smooth else None)
    def cyl(s,a,b_,r0,r1,col,n=8,cap=True,**k): return s.tube([a,b_],[r0,r1],col,n=n,cap=cap,**k)
    def lathe(s,c,prof,col,n=14,inside=False,lay=None,jit=.05,k=1.,smooth=True,hard=52,**_):
        """車削體：剖面轉角太尖的地方（hard 度以上）拆成兩圈，邊緣才俐落"""
        L=lay if lay is not None else (LAY.get(col,PLAIN) if isinstance(col,str) else PLAIN); ar=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(prof,prof[1:]+prof[:1])); fl=(ar<0)!=inside; V=[];N_=[];UV=[];F=[]; ln=0.; rm=max(r for r,_ in prof); rings=[]; o=(R.uniform(0,7),R.uniform(0,7)) if L in(BEAM,THATCH) else (0,0)
        sg=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(prof,prof[1:])]; nm=[(d[1]/(math.hypot(*d)+1e-9)*(-1 if fl else 1),-d[0]/(math.hypot(*d)+1e-9)*(-1 if fl else 1)) for d in sg]
        def ring(r,z,nn,ln):
            b=len(V)
            for i in range(n+1): t=2*pi*i/n; V.append((c[0]+r*math.cos(t),c[1]+r*math.sin(t),c[2]+z)); N_.append((nn[0]*math.cos(t),nn[0]*math.sin(t),nn[1] or 1e-6)); UV.append(s._ring(L,o,ln,i/n,rm,k))
            return b
        for j,(r,z) in enumerate(prof):
            if j: ln+=math.hypot(*sg[j-1])
            if j==0 or j==len(prof)-1: b=ring(r,z,nm[0 if j==0 else -1],ln); rings.append((b,b)); continue
            p,q=nm[j-1],nm[j]; dt=p[0]*q[0]+p[1]*q[1]
            if dt<math.cos(math.radians(hard)): rings.append((ring(r,z,p,ln),ring(r,z,q,ln)))
            else: l=math.hypot(p[0]+q[0],p[1]+q[1])+1e-9; b=ring(r,z,((p[0]+q[0])/l,(p[1]+q[1])/l),ln); rings.append((b,b))
        for j in range(len(prof)-1):
            a,b=rings[j][1],rings[j+1][0]
            for i in range(n):
                f=[a+i,a+i+1,b+i+1,b+i]
                if prof[j][0]<1e-5: f=[a+i,b+i+1,b+i]
                elif prof[j+1][0]<1e-5: f=[a+i,a+i+1,b+i]
                F.append(f[::-1] if fl else f)
        return s.add(V,F,col,smooth=smooth,jit=min(jit,.099) if smooth else jit,lay=L,vuv=UV,vn=N_ if smooth else None)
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
noise_=lambda x,y,z:kit.noise.noise(Vector((x,y,z)))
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
    a,b=np.array(a,float),np.array(b,float); d=b-a; d/=np.linalg.norm(d); x=np.cross(d,[0,0,1.]); x=x/np.linalg.norm(x) if np.linalg.norm(x)>.1 else np.array([1.,0,0]); z=np.cross(x,d); V=[p+x*i*w/2+z*j*h/2 for p in(a,b) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; m.add([tuple(v) for v in V],[[4,5,1,0],[5,6,2,1],[6,7,3,2],[7,4,0,3],[0,1,2,3],[7,6,5,4]],col,lay=lay,jit=.04)
def strip(m,P,w,h,col,lay=PLAIN,flip=False,smooth=False,bottom=False):
    """沿折線 P 的方條（屋脊、規帶）；P 為 (x,y,z)，w 為側向寬、h 為高"""
    P=np.array(P,float); n=len(P); V=[];F=[]
    for i,p in enumerate(P):
        d=P[min(i+1,n-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d)+1e-9; x=np.cross(d,[0,0,1.]); x=x/np.linalg.norm(x) if np.linalg.norm(x)>.05 else np.array([1.,0,0]); u=np.cross(x,d); V+=[tuple(p-x*w/2),tuple(p+x*w/2),tuple(p+x*w/2+u*h),tuple(p-x*w/2+u*h)]
    for i in range(n-1):
        a=i*4;b=a+4
        for k in range(0 if bottom else 1,4): F.append([a+k,a+(k+1)%4,b+(k+1)%4,b+k])
    F+=[[3,2,1,0],[n*4-4,n*4-3,n*4-2,n*4-1]]; A=np.array(V); G=[]
    for k,f in enumerate(F):
        q=A[f]; nn=np.cross(q[2]-q[0],q[3]-q[1]); i=min(f)//4 if k<len(F)-2 else (0 if k==len(F)-2 else n-2); c=A[i*4:i*4+8].mean(0); G.append(f if nn@(q.mean(0)-c)>=0 else f[::-1])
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
def base(m,w,d,h,lay=RUBBLE,cx=0,cy=0,out=.18,cap=True):
    m.box((cx,cy,h/2-.35),(w+out*2,d+out*2,h+.7),None,lay=lay,bev=.0,jit=0)
    if cap: m.box((cx,cy,h-.04),(w+out*2+.10,d+out*2+.10,.12),'#b8ab90',lay=STONE,bev=.03)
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
    m.lathe((x,y,z),[(.15*s,0),(.25*s,.15*s),(.275*s,.32*s),(.205*s,.48*s),(.165*s,.51*s),(.19*s,.56*s),(.145*s,.56*s),(.13*s,.46*s)],col,n=11,hard=70)
    if lid: m.lathe((x,y,z+.55*s),[(.20*s,0),(.19*s,.04*s),(0,.09*s)],'#a8885a',n=9,lay=PLANK)
    else: m.lathe((x,y,z+.47*s),[(.137*s,0),(0,-.02*s)],'#2b211a',n=11,lay=PLAIN,jit=0)      # 甕裡是暗的；沒有這一面，倒著的甕會看穿
def basket(m,x,y,s=1.,fill=None,z=0,n=6):
    """竹籃。fill 是裡面的東西：先墊一個淺堆，上面放幾顆看得出形狀的"""
    m.lathe((x,y,z),[(.20*s,0),(.29*s,.22*s),(.31*s,.27*s),(.28*s,.27*s),(.22*s,.13*s)]+([] if fill else [(0,.10*s)]),None,n=11,lay=WEAVE,jit=0,k=1.6,hard=80)
    if fill:
        m.lathe((x,y,z+.19*s),[(.262*s,0),(.17*s,.055*s),(0,.075*s)],fill,n=8,jit=.08)
        for i in range(n): a=i*2.4; r=.075*s*math.sqrt(i); m.ball((x+math.cos(a)*r,y+math.sin(a)*r,z+.265*s-.10*r),.070*s,fill,u=6,v=3,jit=.09)
def sack(m,x,y,s=1.,z=0): m.ball((x,y,z+.26*s),(.27*s,.20*s,.30*s),'#c9b48a',u=8,v=5); m.cyl((x,y,z+.52*s),(x,y,z+.62*s),.05*s,.10*s,'#b9a378',n=6)
def firewood(m,x,y,n=4,rows=3,L=.7,ax='x'):
    for j in range(rows):
        for i in range(n-j): o=(i+j*.5)*.19; p=(x,y+o,.12+j*.16) if ax=='x' else (x+o,y,.12+j*.16); q=(L/2,0,0) if ax=='x' else (0,L/2,0); m.cyl(tuple(a-b for a,b in zip(p,q)),tuple(a+b for a,b in zip(p,q)),.09,.085,R.choice(['#8f6b48','#7d5d40','#a27f58']),n=6,lay=BEAM)
def bench(m,x,y,w=1.1,z=0): m.box((x,y,z+.42),(w,.30,.07),WD3,lay=BEAM); [m.box((x+s*(w/2-.14),y,z+.2),(.07,.26,.4),WD2,lay=BEAM,bev=0) for s in(-1,1)]
def fin(m,name,dist=1.5,st=.80,rays=12): m.ao(dist,st,rays,True); return m.obj(name)
def shrine():
    m=Mesh(); m.box((0,0,.06),(1.75,1.6,.42),None,lay=STONE,bev=.03,jit=0); [m.box((s*.52,.18,.72),(.18,1.0,.95),None,lay=STONE,bev=.02,jit=0) for s in(-1,1)]; m.box((0,.62,.72),(1.2,.14,.95),None,lay=STONE,bev=0,jit=0); m.box((0,.18,1.22),(1.36,1.12,.12),None,lay=STONE,bev=.02,jit=0); m.wall(-.44,.44,.27,1.16,.54,PLAIN,'#7d2f24')
    m.box((0,.30,.36),(.80,.40,.18),'#8d3527',bev=.02); m.lathe((0,.34,.45),[(.0,0),(.17,0),(.18,.16),(.13,.32),(.0,.36)],'#c0402f',n=10); m.ball((0,.30,.86),(.095,.09,.105),'#eec39a',u=9,v=7); m.ball((0,.25,.80),(.07,.05,.09),'#f2efe6',u=7,v=5); m.lathe((0,.31,.92),[(.10,0),(.10,.05),(.05,.10),(0,.11)],'#2f2a36',n=8); m.box((0,-.33,1.12),(.95,.03,.16),'#c23c2d',bev=0)
    for s in(-1,1): m.deco(s*.52,.72,.15,.80,-.335,D_L if s<0 else D_R,DOOR)
    tileroof(m,1.25,.86,1.30,.46,0,.10,over=.20,ridge='swallow',curve=.08,rafter=False); m.lathe((0,-.58,.27),[(0,0),(.12,0),(.17,.14),(.14,.16),(0,.13)],'#8a8263',n=10); [m.cyl((q*.05,-.58,.38),(q*.07,-.58,.66),.008,.008,'#b8442f',n=4,cap=False) for q in(-1,0,1)]; lantern(m,-.72,-.22,.92,.42,False); lantern(m,.72,-.22,.92,.42,False); return m
# ======== 打鐵寮：四面通風的茅草寮。土造火爐、推拉木風箱、樹頭上的鐵砧、淬火水桶、木炭與打好的農具
def smithy(lo=False,roof=None):      # roof：草頂的做法，由 works.py 傳入 parts.thatch
    m=Mesh(); IR='#4a4744'; IR2='#6b6761'
    for x in(-2.2,0,2.2):
        for y,h in((-1.45,2.18),(1.45,2.18)):
            if x==0 and y<0: continue
            m.cyl((x,y,-.4),(x+.02,y,h),.085,.075,WD2,n=5 if lo else 8,lay=BEAM)
    for y in(-1.45,1.45): m.cyl((-2.55,y,2.16),(2.55,y,2.16),.07,.07,WD3,n=6,lay=BEAM)
    for x in(-2.2,2.2): m.cyl((x,-1.5,2.12),(x,1.5,2.12),.06,.06,WD3,n=6,lay=BEAM); m.cyl((x,0,2.12),(x,0,3.10),.05,.05,WD3,n=6,lay=BEAM)
    roof(m,2.75,1.95,2.16,1.05,lo=lo,nl=4,T=.22,seed=12,tone=(.55,.80),sag=.09)
    m.wall(-2.2,2.2,0,1.25,1.42,WEAVE)      # 後面編竹半牆
    m.cyl((-2.25,1.42,1.27),(2.25,1.42,1.27),.035,.035,'#a99a55',n=5,lay=BAM)
    # 火爐：土石砌、爐口朝前
    m.box((-1.15,.72,.36),(1.30,.98,.72),None,lay=RUBBLE,bev=0 if lo else .03,jit=0); m.box((-1.15,.72,.74),(1.36,1.04,.08),'#8d7a63',lay=STONE,bev=0 if lo else .03)
    for s in(-1,1): m.box((-1.15+s*.52,.80,.94),(.26,.80,.36),'#7d6a55',lay=RUBBLE,bev=0 if lo else .04)
    m.box((-1.15,1.12,1.02),(1.10,.20,.52),'#7d6a55',lay=RUBBLE,bev=0 if lo else .04)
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
            vs=[P(-1+2*i/n,k,s) for i in range(lo_,hi+1) for k in range(4)]; r=hi-lo_; fs=[[i*4+k,i*4+k+1,(i+1)*4+k+1,(i+1)*4+k] for i in range(r) for k in range(3)]; m.add(vs,fs if s>0 else [f[::-1] for f in fs],col,lay=PLANK,jit=.02,smooth=False,vuv=[((0,.27,.56,.86)[k]/1.25+.1*s,(-1+2*i/n)*L/3+k*.21) for i in range(lo_,hi+1) for k in range(4)])
        vi=[P(-1+2*i/n,k,s,-.06) for i in range(n+1) for k in range(3)]; fs=[[i*3+k,i*3+k+1,(i+1)*3+k+1,(i+1)*3+k] for i in range(n) for k in range(2)]; m.add(vi,[f[::-1] for f in fs] if s>0 else fs,'#9d7b55',lay=PLANK,jit=.02,vuv=[((.05,.33,.62)[k]/1.25,(-1+2*i/n)*L/3+.4) for i in range(n+1) for k in range(3)])
        m.tube([(p[0],p[1],p[2]+.02) for p in(P(-1+2*i/n,0,s) for i in range(n+1))],.055,'#4e3a29',n=6,lay=BEAM); m.tube([(p[0]+s*.03,p[1],p[2]) for p in(P(-1+2*i/n,1,s) for i in range(n+1))],.045,'#5f452e',n=5,lay=BEAM)
    b=[(s*P(-1+2*i/n,3,1)[0],(-1+2*i/n)*L/2,bt(-1+2*i/n)) for i in range(n+1) for s in(-1,1)]; m.add(b,[[i*2+1,i*2,i*2+2,i*2+3] for i in range(n)],HU,lay=PLANK,jit=0,vuv=[(v[0]/1.25,v[1]/1.5) for v in b])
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
            m.add(P,[[0,1,2,3],[7,6,5,4],[6,7,3,2],[7,4,0,3],[5,6,2,1],[4,5,1,0]],'#9b978a',lay=LIME,jit=.10)
    # 水面放在井欄裡、朝上：地形沒有挖洞，畫在地面下會被泥土蓋住。井筒也不往下伸，外框矮於一人高，地面快取才不會把井當成有屋簷的房子
    m.lathe((0,0,-.02),[(r0+.02,0),(r0+.02,.55)],'#6d6a60',n=n,inside=True,lay=RUBBLE); m.lathe((0,0,.17),[(r0+.02,0),(0,0)],'#2e4a48',n=n,lay=PLAIN,jit=0)
    m.add([(math.cos(2*pi*i/16)*r,math.sin(2*pi*i/16)*r,z) for r,z in((.66,.05),(1.55,.045),(1.68,-.10)) for i in range(16)],[[j*16+i,j*16+(i+1)%16,(j+1)*16+(i+1)%16,(j+1)*16+i][::-1] for j in range(2) for i in range(16)],'#9b978a',lay=RUBBLE)
    def pail(x,y,z,k=1.): m.lathe((x,y,z),[(0,.02),(.105*k,.02),(.105*k,0),(.13*k,0),(.155*k,.25*k),(.135*k,.25*k),(.115*k,.05)],None,n=11,lay=PLANK); [m.lathe((x,y,z+zz*k),[(.137*k+.08*zz*k,0),(.143*k+.08*zz*k,.018)],'#b39a58',n=11,lay=BAM) for zz in(.05,.18)]; m.tube([(x+.142*k*math.cos(t),y,z+.24*k+.20*k*math.sin(t)) for t in np.linspace(0,pi,7)],.011,'#8a6a48',n=4)
    pail(.98,-.52,.05); pail(1.12,.18,.05,.94); m.cyl((-1.35,-.55,.04),(-.30,-.02,.90),.022,.020,None,n=6,lay=BAM); m.tube([(.98,-.52,.49),(.80,-.40,.52),(.62,-.28,.58),(.50,-.16,.56),(.46,-.12,.2)],.012,'#b39a58',n=4,lay=PLAIN)
    m.box((-1.12,.55,.10),(.66,.42,.13),'#9b978a',rot=(0,.03,.5),lay=LIME,bev=.03); return m   # 洗衣石板
def mortar():
    m=Mesh(); RK=lambda c:(lambda p:tuple(x*(.86+.16*noise_(p.x*3.1,p.y*3.1,p.z*4.)+.10*noise_(p.x*11,p.y*11,p.z*12)) for x in lin(c))); m.lathe((0,0,0),[(.24,-.05),(.27,.02),(.22,.10),(.30,.30),(.33,.46),(.27,.46),(.20,.28),(.09,.20),(0,.18)],RK('#8f8b7e'),n=14,lay=PLAIN,hard=40); m.lathe((0,0,.21),[(0,.04),(.10,.045),(.165,.02)],'#e6dcc6',n=10,lay=PLAIN)
    m.cyl((.05,.02,.24),(.34,.10,1.10),.052,.050,None,n=8,lay=BEAM); m.cyl((.16,.05,.56),(.23,.07,.76),.034,.034,None,n=8,lay=BEAM); X=1.15   # 舂臼與木杵；石磨架在木桶上
    for a in(0,1,2,3): c,q=math.cos(a*pi/2+.78),math.sin(a*pi/2+.78); m.cyl((X+c*.40,q*.40,-.05),(X+c*.30,q*.30,.50),.036,.032,None,n=6,lay=BEAM)
    m.box((X,0,.42),(.62,.07,.07),WD2,rot=(0,0,.78),lay=BEAM); m.box((X,0,.42),(.62,.07,.07),WD2,rot=(0,0,-.78),lay=BEAM); m.lathe((X,0,.47),[(0,0),(.36,0),(.38,.08),(.34,.08),(.32,.03),(0,.03)],RK('#7f7c71'),n=16,lay=PLAIN,hard=40); m.lathe((X,0,.50),[(0,0),(.235,0),(.235,.12),(0,.12)],RK('#8f8b7e'),n=16,lay=PLAIN,hard=40); m.lathe((X,0,.625),[(0,0),(.235,0),(.235,.125),(.20,.14),(.17,.115),(.05,.09),(0,.09)],RK('#97937f'),n=16,lay=PLAIN,hard=40); m.cyl((X+.23,0,.69),(X+.46,.05,.69),.022,.02,None,n=6,lay=BEAM); m.cyl((X+.43,.05,.66),(X+.43,.05,.86),.018,.018,None,n=6,lay=BEAM)
    m.lathe((.42,-.72,.0),[(0,.02),(.34,.02),(.40,.09),(.38,.09),(.33,.035)],None,n=16,lay=WEAVE,jit=0); m.ball((.42,-.72,.04),(.26,.26,.05),'#d8cba6',u=10,v=4); m.lathe((-.62,-.35,.0),[(0,.02),(.20,.02),(.27,.30),(.25,.30),(.19,.05)],None,n=12,lay=WEAVE,jit=0); m.ball((-.62,-.35,.22),(.22,.22,.09),'#cbb377',u=9,v=5); return m
def vegplot():
    m=Mesh(); q=random.Random(8); MUDD='#7d6446'
    def leaf(x,y,z,a,L,w,up,col,curl=.35,slim=False):
        c,s=math.cos(a),math.sin(a); g=lambda t,o,h=0.:(x+c*L*t-s*w*o,y+s*L*t+c*w*o,z+L*(up*t-curl*t*t)+abs(o)*w*.28+h)
        if slim: P=[g(0,-.7),g(0,.7),g(.55,1),g(.55,-1),g(1.02,0)]; F=[[0,1,2,3],[3,2,4]]
        else: P=[g(0,0),g(.50,-.95),g(.55,0),g(.50,.95),g(1.02,0)]; F=[[0,1,2],[0,2,3],[1,4,2],[2,4,3]]
        k=len(P); m.add(P+P,[f[::-1] for f in F]+[[a_+k for a_ in f] for f in F],col,lay=PLAIN,jit=.09,smooth=True)
    for r in range(3):   # 三畦：芥菜、蒜、番薯葉
        x0=-1.15+r*1.15; n=9; vs=[];fs=[]
        for i in range(n):
            y=-1.75+3.5*i/(n-1); e=1 if 0<i<n-1 else .55
            for u,z in((-.46,-.08),(-.36,.13),(0,.17),(.36,.13),(.46,-.08)): vs.append((x0+u*(1 if e==1 else .85)+q.uniform(-.03,.03),y+q.uniform(-.03,.03),(z if z<0 else z*e+q.uniform(-.015,.02))))
        fs=[[i*5+j,i*5+j+1,(i+1)*5+j+1,(i+1)*5+j] for i in range(n-1) for j in range(4)]; m.add(vs,fs,MUDD,lay=PLAIN,jit=.09,smooth=True)
        if r==0:
            for i in range(8):
                for o in(-1,1): x,y=x0+o*.19+q.uniform(-.03,.03),-1.55+i*.44+q.uniform(-.05,.05); k=q.uniform(.8,1.12); [leaf(x,y,.15,j*2.4+q.uniform(-.2,.2),(.19+.014*j)*k,.078*k,1.1-.10*j,q.choice(['#6f9a42','#7fa84a','#5f8a3a'])) for j in range(5)]
        elif r==1:
            for i in range(15):
                for o in(-1,0,1): x,y=x0+o*.20+q.uniform(-.03,.03),-1.6+i*.23; [leaf(x,y,.15,q.uniform(0,6.28),.26*q.uniform(.8,1.1),.013,1.5,q.choice(['#8aa868','#7a9c5c']),.7,True) for j in range(2)]
        else:
            for i in range(46): x,y=x0+q.uniform(-.38,.38),q.uniform(-1.7,1.7); leaf(x,y,.13+q.uniform(0,.05),q.uniform(0,6.28),.13,.055,.45,q.choice(['#4f7f3a','#5d8d42','#6a8a48']),.3)
    # 竹籬：防雞鴨啄菜
    W,D=1.95,2.1
    for (ax,ay),(bx,by) in(((-W,-D),(W,-D)),((W,-D),(W,D)),((W,D),(-W,D)),((-W,D),(-W,-.55))):
        L=math.hypot(bx-ax,by-ay); k=int(L/.30)
        for i in range(k+1): x,y=ax+(bx-ax)*i/k,ay+(by-ay)*i/k; m.cyl((x,y,-.35),(x+q.uniform(-.03,.03),y+q.uniform(-.03,.03),.66+q.uniform(-.07,.08)),.017,.014,None,n=4,lay=BAM,cap=False)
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
    fin(shrine(),'shrine',.8); fin(teaset(),'teaset',.6); fin(well(),'well',.8); fin(mortar(),'mortar',.6); fin(vegplot(),'vegplot',.5); fin(laundry(),'laundry',.8); fin(redboat(),'redboat',.9); fin(redboat(False),'boat',.7)
