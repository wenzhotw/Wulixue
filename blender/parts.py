# 民居構件：開洞的牆、灰泥剝落、疊層茅草頂、仰合瓦、門窗、簷下吊掛的東西。
# 依據：深坑炮子崙林家草厝（清末茶農的家，石砌牆腳、土埆牆、白茅十層以上、桂竹交錯綁縛、颱風時壓麻竹、灶不設煙囪）
import math,random,numpy as np
from mathutils import Vector,Matrix,noise
from mathutils.geometry import delaunay_2d_cdt
import arch as A
from arch import ADOBE,TUBI,BRICK,DOUZI,RUBBLE,STONE,PLANK,BEAM,TILE,THATCH,LIME,DOOR,WIN,BAM,WEAVE,PLAIN,SIZE,MEAN,lin,pi,WD,WD2,WD3,RED,PL,RT
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
mix=lambda a,b,t:tuple(x+(y-x)*t for x,y in zip(a,b))
nz=lambda x,y=0.,z=0.:noise.noise(Vector((x,y,z)))
C_=lambda h:np.array(lin(h))
def shade(L,f):
    """貼圖原色乘上倍率 f(p)（純量或三色）"""
    M=MEAN[L]; return lambda p:tuple(M*np.array(f(p)))
def paint(f):
    """直接給目標平均色（線性）"""
    return lambda p:tuple(f(p))
def block(b=0.,h=.35,k=.80,moss=.4,col='#a19c8c'):
    """一整塊鑿出來的石頭，配 LIME 貼圖用：STONE 貼圖有灰縫，貼在小東西上會像拼起來的。越近地面越潮、長苔"""
    c=C_(col)
    def f(p): w=ss(b,b+h,p.z); g=moss*(1-.75*w)*ss(-.05,.4,nz(p.x*2.3,p.y*2.3,p.z*2.3+5)); v=(k+(1.03-k)*w)*(1+.16*nz(p.x*3.1,p.y*3.1,p.z*3.1+2)); return np.array(mix((1,1,1),(.68,.84,.50),g))*c*v
    return paint(f)
# ---- 牆
def inside(p,poly):
    x,y=p; r=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a: r=not r
    return r
def fine(L,g):
    o=[]
    for (a,b),(c,d) in zip(L,L[1:]+L[:1]):
        n=max(1,int(math.hypot(c-a,d-b)/g+.4)); o+=[(a+(c-a)*i/n,b+(d-b)*i/n) for i in range(n)]
    return o
def wallp(m,O,U,outline,holes=(),lay=ADOBE,col=None,grid=.8,deep=0.,dlay=None,dcol=None,open_=()):
    """一片牆。O 原點、U 向右（面朝 U×上）；outline 與 holes 是 (右,上) 的折線。deep>0 時洞口往內做出側壁；open_ 指定哪些洞要側壁"""
    O,U=Vector(O),Vector(U).normalized(); W=Vector((0,0,1)); n=U.cross(W); P=[];E=[]
    def loop(L): b=len(P); P.extend(L); E.extend((b+i,b+(i+1)%len(L)) for i in range(len(L)))
    ol=fine(list(outline),grid); loop(ol); [loop(list(h)) for h in holes]
    if grid<50:
        us=[p[0] for p in outline]; ws=[p[1] for p in outline]; nu=max(1,int((max(us)-min(us))/grid+.5)); nw=max(1,int((max(ws)-min(ws))/grid+.5))
        for i in range(1,nu):
            for j in range(1,nw):
                q=(min(us)+(max(us)-min(us))*i/nu,min(ws)+(max(ws)-min(ws))*j/nw)
                if inside(q,ol) and not any(inside(q,h) for h in holes) and all(math.hypot(q[0]-a,q[1]-b)>grid*.33 for a,b in P[:len(ol)+sum(len(h) for h in holes)]): P.append(q)
    vs,_,fs,*_r=delaunay_2d_cdt([Vector(p) for p in P],E,[],0,1e-5); F=[]
    for f in fs:
        c=sum((vs[a] for a in f),Vector((0,0)))/3
        if inside(c,ol) and not any(inside(c,h) for h in holes): F.append(list(f))
    S=SIZE[lay]; V=[O+U*v.x+W*v.y for v in vs]; F=[f if (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).dot(n)>0 else f[::-1] for f in F]
    m.add([v[:] for v in V],F,col,lay=lay,smooth=True,jit=0,vuv=[(v.dot(U)/S,-v.z/S) for v in V],vn=[n[:]]*len(V))
    if deep:
        for k,h in enumerate(holes):
            if open_ and k not in open_: continue
            h=list(h); ar=sum(a*d-c*b for (a,b),(c,d) in zip(h,h[1:]+h[:1])); h=h if ar>0 else h[::-1]; dl=dlay if dlay is not None else lay; S2=SIZE[dl]
            for (a,b),(c,d) in zip(h,h[1:]+h[:1]):
                p,q=O+U*a+W*b,O+U*c+W*d; L=(q-p).length; m.add([p[:],q[:],(q-n*deep)[:],(p-n*deep)[:]],[[0,1,2,3]],dcol if dcol is not None else col,lay=dl,jit=0,uvs=[[(0,0),(L/S2,0),(L/S2,deep/S2),(0,deep/S2)]])
rect=lambda x0,x1,z0,z1:[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
def blot(q,cx,cz,rx,rz,n=13,j=.24):
    """不規則的剝落邊緣"""
    o=[]
    for i in range(n): a=2*pi*i/n; r=1+q.uniform(-j,j); o.append((cx+math.cos(a)*rx*r,cz+math.sin(a)*rz*r))
    return o
def flaked(m,O,U,outline,openings,spots,q,lay=ADOBE,under=TUBI,col=None,ucol=None,t=.035,grid=.8,deep=.0,dcol=None):
    """抹面剝落：外層灰泥開洞、露出裡面的土埆或編竹。spots=(中心右,中心上,半寬,半高)"""
    B=[blot(q,*s) for s in spots]; O=Vector(O); U=Vector(U).normalized(); n=U.cross(Vector((0,0,1)))
    wallp(m,O,U,outline,list(openings)+B,lay,col,grid,0); k=len(openings)
    if openings and deep: 
        for h in openings: sidewall(m,O,U,h,deep,lay,dcol if dcol is not None else col)
    for b in B:
        sidewall(m,O,U,b,t,lay,'#b2946a'); S=SIZE[under]; c=(sum(p[0] for p in b)/len(b),sum(p[1] for p in b)/len(b)); V=[O+U*p[0]+Vector((0,0,p[1]))-n*t for p in b]+[O+U*c[0]+Vector((0,0,c[1]))-n*t*.8]; N=len(b)
        F=[[i,(i+1)%N,N] for i in range(N)]; F=[f if (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]).dot(n)>0 else f[::-1] for f in F]; m.add([v[:] for v in V],F,ucol,lay=under,smooth=True,jit=0,vuv=[(v.dot(U)/S,-v.z/S) for v in V],vn=[n[:]]*len(V))
def sidewall(m,O,U,h,deep,lay,col):
    O,U=Vector(O),Vector(U).normalized(); W=Vector((0,0,1)); n=U.cross(W); h=list(h); ar=sum(a*d-c*b for (a,b),(c,d) in zip(h,h[1:]+h[:1])); h=h if ar>0 else h[::-1]; S=SIZE[lay]
    for (a,b),(c,d) in zip(h,h[1:]+h[:1]): p,q=O+U*a+W*b,O+U*c+W*d; L=(q-p).length; m.add([p[:],q[:],(q-n*deep)[:],(p-n*deep)[:]],[[0,1,2,3]],col,lay=lay,jit=0,uvs=[[(0,0),(L/S,0),(L/S,deep/S),(0,deep/S)]])
def stones(m,L,q,col='#8f8a78'):
    """牆腳與埕邊的散石：十二個頂點一顆。L=(x,y,z,半徑)"""
    t=(1+5**.5)/2; I=[Vector(v).normalized() for v in((-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1))]; F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for x,y,z,r in L:
        a=q.uniform(0,6.28); sx,sy,sz=q.uniform(.95,1.35),q.uniform(.75,1.05),q.uniform(.5,.78); V=[]
        for v in I: v=v*q.uniform(.84,1.10); X,Y=v.x*sx,v.y*sy; V.append((x+(X*math.cos(a)-Y*math.sin(a))*r,y+(X*math.sin(a)+Y*math.cos(a))*r,z+v.z*sz*r))
        b=C_(col)*q.uniform(.82,1.14); ms=C_('#77834a'); wet=C_('#5f584a'); z0,z1=z-r*.6,z+r*.6
        m.add(V,[list(f) for f in F],paint(lambda p,b=b:mix(mix(b,wet,.55*ss(z0+r*.7,z0,p.z)),ms,.45*ss(z,z1,p.z)*(1 if nz(p.x*3,p.y*3)>-.1 else .2))),lay=PLAIN,smooth=True,jit=.02)
# ---- 茅草頂
NEW,OLD,GREY,MOSS=C_('#dcbc78'),C_('#b8996a'),C_('#988870'),C_('#7a864c')
def straw(age=.5,seed=0,moss=.5):
    """茅草的顏色：新草金黃，舊草灰褐，潮的地方長青苔。回傳 f(x,t,p)"""
    def f(x,t):
        k=nz(x*.55+seed,t*1.7,seed*.7); a=min(1,max(0,age+.45*k+.18*t)); c=mix(NEW,OLD,min(1,a*1.5)) if a<.66 else mix(OLD,GREY,(a-.66)*2.6); g=moss*ss(.12,.42,nz(x*.9+7,t*2.2,seed+3))*(.35+.65*t); s=1+.10*nz(x*5.1,seed,2)
        return tuple(v*s for v in mix(c,MOSS,g*.75))
    return f
def thatch(m,W,D,z0,H,cx=0,cy=0,lo=False,nl=5,T=.25,sag=.07,ends=.10,seed=0,tone=(.45,.62),moss=.5,ridge=True,typhoon=0,battens=(.30,.64),cols=None,frame=True,pins=True,p=1.06):
    """茅草頂：由簷口往上一層壓一層。W、D 是含出簷的半長、半深，T 簷口厚度；tone 是兩面坡的新舊（三年只夠換一面）；typhoon 是壓在外面的麻竹根數"""
    q=random.Random(seed+17); sl=math.hypot(D,H); n=cols or (5 if lo else max(8,int(W*2/.50))); S=SIZE[THATCH]
    base=lambda t:z0+H*max(0,1-t)**p-max(0,t-1)*H; bow=lambda x:(-sag*math.sin(pi*min(1,max(0,(x+W)/(2*W))))+ends*min(1.1,abs(x)/W)**3)
    f=lambda x,t:base(t)+bow(x)*(1-.55*t)
    for s,ag in((-1,tone[0]),(1,tone[1])):
        hue=straw(ag,seed*3.1+s,moss); up=.16
        for l in range(1 if lo else nl):
            L=1 if lo else nl; t0=max(0,l/L-.05); t1=(l+1)/L; last=l==L-1; lip=T+.02 if last else .075; ex=q.uniform(-.05,.05) if not lo else 0; o=q.uniform(0,5); V=[];LV=[];UV=[];LU=[];CL={}
            xs=[-W-ex]+[-W+2*W*(i+q.uniform(-.28,.28)*(not lo))/n for i in range(1,n)]+[W+ex]
            for i,x in enumerate(xs):
                j=0 if lo else q.uniform(-.026,.024)*(1.5 if last else 1); e=t1+j; th=up+(.055 if not lo else .07)+(q.uniform(-.012,.012) if not lo else 0)
                for t,h in((t0,up-.02),((t0+e)/2,th+.012),(e,th)): V.append((cx+x,cy+s*D*t,f(x,t)+h)); UV.append((x/S+o,t*sl/S+l*.37))
                LV+=[(cx+x,cy+s*D*e,f(x,e)+th),(cx+x,cy+s*D*(e-(.035 if last else .012)),f(x,e)+th-lip)]; LU+=[(x/S+o,e*sl/S+l*.37),(x/S+o,e*sl/S+l*.37+.10+lip*.6)]
            k=len(xs); cv=paint(lambda p,s=s:hue(p.x-cx,min(1,abs(p.y-cy)/D))); dk=paint(lambda p,s=s:tuple(v*.80 for v in hue(p.x-cx,min(1,abs(p.y-cy)/D))))
            F=[[i*3+a,i*3+a+1,(i+1)*3+a+1,(i+1)*3+a] for i in range(k-1) for a in(0,1)]; G=[[i*2,i*2+1,i*2+3,i*2+2] for i in range(k-1)]
            m.add(V,[g if s<0 else g[::-1] for g in F],cv,lay=THATCH,jit=0,smooth=True,vuv=UV); m.add(LV,[g if s<0 else g[::-1] for g in G],dk,lay=THATCH,jit=0,smooth=True,vuv=LU)
            if not lo:      # 參差的草梢：貼著簷口往下探的小束
                for i in range(int(W*2*(3.4 if last else 1.1))):
                    x=q.uniform(-W,W); a=min(k-2,max(0,sum(1 for v in xs if v<x)-1)); u=(x-xs[a])/max(.05,xs[a+1]-xs[a]); P0=Vector(LV[a*2]).lerp(Vector(LV[a*2+2]),u); w=q.uniform(.035,.085); dn=q.uniform(.05,.12)*(1.25 if last else .8); dl=Vector((0,s*D,-H)).normalized(); up_=Vector((0,s*H,D)).normalized(); tip=P0+dl*dn-up_*q.uniform(.02,.06)+Vector((q.uniform(-.04,.04),0,0))
                    tri=[(P0+Vector((-w,0,0))-dl*.05+up_*.012)[:],(P0+Vector((w,0,0))-dl*.05+up_*.012)[:],tip[:]]; b=x/S+o; m.add(tri,[[0,1,2]] if s>0 else [[1,0,2]],cv,lay=THATCH,jit=.08,smooth=True,vuv=[(b,.0),(b+w*2/S,.0),(b+w/S,.15)])
            for e_ in(0,k-1):   # 山面看得到的草層厚度；下緣收到天花板底下，從外面往上看才不會漏光
                x=xs[e_]; sg=-1 if e_==0 else 1; a,b=V[e_*3],V[e_*3+2]; lo_=lambda v,t:(cx+sg*(W-.05),v[1],f(sg*W,t)-.085); P=[a,b,lo_(b,t1),lo_(a,t0)]; g=[0,1,2,3]; nn=(Vector(P[1])-Vector(P[0])).cross(Vector(P[2])-Vector(P[0])); m.add(P,[g if nn.x*sg>0 else g[::-1]],dk,lay=THATCH,jit=.06,uvs=[[(.0,t0*2),(.0,t1*2),(.16,t1*2),(.16,t0*2)] if nn.x*sg>0 else [(.16,t0*2),(.16,t1*2),(.0,t1*2),(.0,t0*2)]])
        P=[(cx-W+.02,cy,f(-W,0)-.05),(cx+W-.02,cy,f(W,0)-.05),(cx+W-.02,cy+s*D*.985,f(W,.985)-.05),(cx-W+.02,cy+s*D*.985,f(-W,.985)-.05)]; m.add(P,[[3,2,1,0] if s>0 else [0,1,2,3]],'#7c683f',lay=THATCH,jit=0,uvs=[[(0,0),(W*1.5,0),(W*1.5,2),(0,2)][::-1] if s>0 else [(0,0),(W*1.5,0),(W*1.5,2),(0,2)]])
        if lo: continue
        if frame:
            for t in(.42,.80): m.cyl((cx-W-.10,cy+s*D*t,f(-W,t)-.085),(cx+W+.10,cy+s*D*t,f(W,t)-.085),.040,.036,None,n=5,lay=BAM)       # 桁：山面露出頭
        for t in battens: m.tube([(cx-W*.985+2*W*.985*i/4,cy+s*D*t,f(-W+2*W*i/4,t)+up+.075) for i in range(5)],.026,'#a08f55',n=4,lay=BAM)   # 明竹：綁在草外面
        for i in range(typhoon): x=(-.62+1.24*(i+.5)/typhoon+q.uniform(-.05,.05))*W; m.tube([(cx+x+(.10*s),cy-s*.16,f(x,0)+.62),(cx+x+.02*s,cy+s*D*.45,f(x,.45)+up+.11),(cx+x,cy+s*(D+.16),f(x,1)+up+.05)],[.040,.044,.048],'#8f9150',n=5,lay=BAM)
    if not ridge: return f
    # 脊：最後一把草跨過去包住，兩側用長竹夾、竹針橫穿
    B=min(.50,D*.30); hue=straw(min(1,.5*(tone[0]+tone[1])+.12),seed*2.3+5,moss*.6); K=4 if lo else max(6,int(W*2/.62)); ys=[-B,-B*.55,0,B*.55,B] if lo else [-B,-B*.68,-B*.30,B*.30,B*.68,B]; V=[];UV=[]; X=W+.09
    for i in range(K+1):
        x=-X+2*X*i/K; pin=0 if lo else .022*(1 if i%2 else -1); e=abs(x)/X
        for y in ys: a=abs(y)/B; h=f(min(W,max(-W,x)),abs(y)/D)+.215+.13*(1-a*a)**.8+pin*(1-a*.5)+.05*e**4; j=0 if lo or a<.99 else q.uniform(-.035,.05); V.append((cx+x+(0 if lo else q.uniform(-.02,.02)),cy+y*(1+j),h-j*.25)); UV.append((x/S,y/S*1.3+3))
    M=len(ys); cv=paint(lambda p:hue(p.x-cx,.15+.5*abs(p.y-cy)/B)); dk=paint(lambda p:tuple(v*.78 for v in hue(p.x-cx,.4)))
    m.add(V,[[i*M+a,(i+1)*M+a,(i+1)*M+a+1,i*M+a+1] for i in range(K) for a in range(M-1)],cv,lay=THATCH,jit=0,smooth=True,vuv=UV)
    for a in(0,M-1):
        lv=[];lu=[]
        for i in range(K+1): v=V[i*M+a]; lv+=[v,(v[0],v[1]*1.0+(cy-v[1])*.06,v[2]-.10)]; lu+=[(v[0]/S,0),(v[0]/S,.12)]
        g=[[i*2,i*2+1,i*2+3,i*2+2] for i in range(K)]; m.add(lv,[x if a==0 else x[::-1] for x in g],dk,lay=THATCH,jit=0,smooth=True,vuv=lu)
    for i in(0,K):
        r=[V[i*M+a] for a in range(M)]; c=(r[0][0],cy,min(v[2] for v in r)-.12); g=[[a,a+1,M] for a in range(M-1)]; m.add(r+[c],[x if i==0 else x[::-1] for x in g],dk,lay=THATCH,jit=0,smooth=False,vuv=[(v[1]*.8,v[2]*.8) for v in r+[c]])
    if lo: return f
    for y in(-1,1): m.tube([(cx-X*1.03+2*X*1.03*i/3,cy+y*B*.70,f(-W+2*W*i/3,B*.7/D)+.335) for i in range(4)],.030,'#94834c',n=5,lay=BAM)
    if pins:
        k=max(3,int(W*2/1.05))
        for i in range(k+1):
            x=-W*.94+2*W*.94*i/k; z=f(x,0)
            for y in(-1,1): m.cyl((cx+x-.05*y,cy+y*(B*.95),z+.10),(cx+x+.05*y,cy-y*B*.34,z+.52+.03*q.random()),.021,.017,'#94834c',n=4,lay=BAM,cap=False)
    return f
# ---- 門窗（都朝 -y；別的方向用 join 轉）
def bars(m,cx,yf,cz,w,h,deep=.16,n=6,kind='bam',sill=True,lo=False,frame=WD2,lay=BEAM):
    """真的有深度的直櫺窗：後面是暗的室內，前面一根根竹條或木條。
    後牆取窗戶貼圖裡最暗的一小塊：材質會讓那一層的暗處在晚上透出燈光（mat.js 的 wg_），竹條就成了剪影"""
    m.deco(cx,cz,w,h,yf+deep,(280,20,292,32))
    for i in range(n):
        x=cx-w/2+w*(i+.5)/n
        if kind=='bam': m.cyl((x,yf+deep*.45,cz-h/2),(x,yf+deep*.45,cz+h/2),.030,.028,'#9c9a55',n=5,lay=BAM,cap=False)
        else: m.box((x,yf+deep*.45,cz),(w/n*.42,.045,h),WD,lay=BEAM,bev=0,hide='zZY')
    for z in((-.18,) if kind=='bam' else (0,)): m.box((cx,yf+deep*.45+.02,cz+z),(w,.035,.05),frame,lay=lay,bev=0,hide='xXY')
    t=.075
    for s in(-1,1): m.box((cx+s*(w/2+t/2-.01),yf+.015,cz),(t,.12,h+.02),frame,lay=lay,bev=.012,hide='zZY')
    m.box((cx,yf+.01,cz+h/2+t/2),(w+t*2+.10,.14,t+.02),frame,lay=lay,bev=.014,hide='Y')
    if sill: m.box((cx,yf-.03,cz-h/2-t/2),(w+t*2+.14,.22,t),frame,lay=lay,bev=.016,hide='Y')
def door(m,x,yf,z,w=1.05,h=1.86,deep=.18,frame=WD2,lay=BEAM,gap=0.,couplet=True,sill='#a99c82',top=False,leaf=A.D_DOOR):
    """雙扇板門：門框、門楣、門檻（戶碇），門扇內凹。gap>0 時右扇往裡開一條縫"""
    t=.11
    for s in(-1,1): m.box((x+s*(w/2+t/2),yf+.03,z+h/2),(t,.16,h),frame,lay=lay,bev=.014,hide='zZ')
    m.box((x,yf+.02,z+h+.07),(w+t*2+.12,.20,.15),frame,lay=lay,bev=.018,hide='Y'); m.box((x,yf+.05,z+.06),(w+t*2,.17,.13),frame,lay=lay,bev=.02,hide='Yz')
    x0,y0,x1,y1=[v/512 for v in leaf]; xm=(x0+x1)/2; e=.004; y=yf+deep*.62; Z0,Z1=z+.12,z+h
    m.add([(x-w/2,y+.10,z),(x+w/2,y+.10,z),(x+w/2,y+.10,Z1),(x-w/2,y+.10,Z1)],[[0,1,2,3]],'#1f1814',lay=PLAIN,jit=0)
    for s in(-1,1):
        a=0 if s<0 or not gap else gap; hx=x+s*w/2; ex=hx-s*w/2*math.cos(a); ey=y+w/2*math.sin(a); P=[(hx,y,Z0),(ex,ey,Z0),(ex,ey,Z1),(hx,y,Z1)]; u=[(x0+e if s<0 else x1-e),xm]; U=[(u[0],y1-e),(u[1],y1-e),(u[1],y0+e),(u[0],y0+e)]
        m.quad(P if s<0 else P[::-1],U if s<0 else U[::-1],DOOR)
    if couplet:
        for s,r in((-1,A.D_L),(1,A.D_R)): m.deco(x+s*(w/2+t/2+.005),z+h*.55,.115,h*.76,yf-.054,r,DOOR)
    if top: m.deco(x,z+h+.30,.84,.27,yf-.012,A.D_TOP,DOOR)
# ---- 掛著、靠著的東西
def hat(m,x,y,z,r=.25,tilt=1.35):   # 笠：竹篾夾箬葉
    k=A.Mesh(); k.lathe((0,0,0),[(r,0),(r*.98,.012),(r*.55,.075),(r*.20,.135),(0,.155)],'#bfa062',n=12,lay=WEAVE,k=2.2); m.join(k,Matrix.Translation((x,y,z))@Matrix.Rotation(tilt,4,'X'))
def cape(m,x,y,z,w=.62,h=.72,col='#5b4530'):   # 棕簑：棕櫚毛編的雨衣，掛在牆上
    for dz,ww,hh,d in((0,w,h*.60,.075),(-h*.34,w*1.12,h*.66,.045)):
        n=6; V=[];UV=[]
        for i in range(n+1):
            u=i/n; X=x+(u-.5)*ww; b=.035*math.sin(u*pi)
            for q,zz in((.72,0),(1,-hh*.5),(1.10,-hh+.05*((i*7)%3-1))): V.append((x+(X-x)*q,y-d-b,z+dz+zz-.05*abs(u-.5)*2*(zz==0))); UV.append((u*ww/1.3*1.6,(-zz)/1.3))
        m.add(V,[[i*3+a,i*3+a+1,(i+1)*3+a+1,(i+1)*3+a] for i in range(n) for a in(0,1)],col,lay=THATCH,smooth=True,jit=0,vuv=UV)
    m.box((x,y-.07,z+.01),(w*.5,.10,.06),'#4a3a28',lay=THATCH,bev=.02)
def bunch(m,x,y,z,n=6,col='#e9ddc4',r=.040,dz=.075,kind='garlic'):   # 蒜頭、番麥、番薯種，成串掛在簷下
    m.cyl((x,y,z+.12),(x,y,z-dz*n),.008,.008,'#a08a5a',n=3,cap=False)
    for i in range(n):
        for s in(-1,1): m.ball((x+s*r*.72,y+(.012 if i%2 else -.012),z-i*dz),(r,r*.9,r*1.05) if kind!='corn' else (r*.62,r*.62,r*1.55),col,u=5,v=3)
def broom(m,x,y,z,h=1.25,lean=.10):   # 竹掃帚
    m.cyl((x+lean,y+.12,z+h),(x,y-.02,z+.34),.014,.016,None,n=5,lay=BAM,cap=False); m.lathe((x-.01,y-.03,z),[(.135,0),(.10,.16),(.032,.40),(.0,.43)],'#94804c',n=8,lay=THATCH)
def hoe(m,x,y,z,h=1.45,lean=.08,col='#55504a'):   # 鋤頭：刃在下、柄靠牆
    m.cyl((x,y-.30,z+.04),(x+lean,y-.02,z+h),.017,.015,WD3,n=5,lay=BEAM); m.box((x-.01,y-.36,z+.10),(.15,.018,.24),col,rot=(.62,0,0),bev=.004,lay=PLAIN); m.box((x,y-.30,z+.06),(.05,.07,.05),col,bev=.01,lay=PLAIN)
def pole(m,x,y,z,L=1.55):    # 扁擔靠牆：兩端微翹
    m.tube([(x,y-.22,z),(x+.03,y-.13,z+L*.5),(x+.05,y-.02,z+L)],[.016,.030,.016],'#b39a5c',n=5,lay=BEAM)
def logs(m,x,y,z,n=5,rows=4,L=.62,r=.062,ax='y',q=None,cover=False):
    """劈好的柴，一層層疊在牆邊。每根只畫露出來的面"""
    q=q or random.Random(3); d=r*1.86
    for j in range(rows):
        for i in range(n-(j%2)):
            a=(i+.5*(j%2))*d; w=r*q.uniform(.82,1.06); e=q.uniform(-.04,.04); c=q.choice(['#8d6b48','#7b5b3e','#a07c55','#6f5a45']); p0=(x+a,y-L/2+e,z+r+j*d*.90) if ax=='y' else (x-L/2+e,y+a,z+r+j*d*.90); p1=(x+a,y+L/2+e,p0[2]) if ax=='y' else (x+L/2+e,y+a,p0[2]); m.cyl(p0,p1,w,w*.94,c,n=5,lay=BEAM,cap='a')
    if cover: k=n*d; m.box((x+k/2-d*.5,y,z+rows*d*.9+.07) if ax=='y' else (x,y+k/2-d*.5,z+rows*d*.9+.07),(k+.16,L+.14,.05) if ax=='y' else (L+.14,k+.16,.05),'#8f7b52',lay=THATCH,rot=(.05,.03,0),bev=.01)
def basin(m,x,y,z,w=.95,d=.55,h=.46):   # 石水槽：整塊石頭鑿的，接山泉水
    m.box((x,y,z+h/2-.03),(w,d,h),block(z,.3,.78,.5,'#8f8a7a'),lay=LIME,bev=.05,hide='Z'); i=.075
    m.add([(x-w/2+.04,y-d/2+.04,z+h-.03),(x+w/2-.04,y-d/2+.04,z+h-.03),(x+w/2-.04,y+d/2-.04,z+h-.03),(x-w/2+.04,y+d/2-.04,z+h-.03),(x-w/2+i,y-d/2+i,z+h-.03),(x+w/2-i,y-d/2+i,z+h-.03),(x+w/2-i,y+d/2-i,z+h-.03),(x-w/2+i,y+d/2-i,z+h-.03),(x-w/2+i,y-d/2+i,z+h-.16),(x+w/2-i,y-d/2+i,z+h-.16),(x+w/2-i,y+d/2-i,z+h-.16),(x-w/2+i,y+d/2-i,z+h-.16)],[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,9,8],[5,6,10,9],[6,7,11,10],[7,4,8,11]],'#98937f',lay=STONE,jit=.03)
    m.add([(x-w/2+i,y-d/2+i,z+h-.10),(x+w/2-i,y-d/2+i,z+h-.10),(x+w/2-i,y+d/2-i,z+h-.10),(x-w/2+i,y+d/2-i,z+h-.10)],[[0,1,2,3]],'#6f8f8c',lay=PLAIN,jit=0)
# ---- 仰合瓦屋面：一壟三個面加平滑法線，近看是圓的，面數是舊版的一半
def raft(m,a,b,w,h,col=WD):   # 桷木：只畫底面與兩側
    a,b=Vector(a),Vector(b); d=(b-a).normalized(); x=d.cross(Vector((0,0,1))).normalized(); z=x.cross(d); V=[(p+x*i*w/2+z*j*h/2)[:] for p in(a,b) for i,j in((-1,1),(-1,-1),(1,-1),(1,1))]; F=[[0,1,5,4],[1,2,6,5],[2,3,7,6]]; c=(a+b)/2
    m.add(V,[f if (Vector(V[f[1]])-Vector(V[f[0]])).cross(Vector(V[f[2]])-Vector(V[f[0]])).dot(sum((Vector(V[k]) for k in f),Vector())/4-c)>0 else f[::-1] for f in F],col,lay=BEAM,jit=.05)
def tiled(m,W,D,z0,H,cx=0,cy=0,lo=False,curve=0.,ridge='plain',sides=(-1,1),nt=3,under=True,rafter=True,age=.5,seed=0,p=1.16,pitch=.27,eave=True):
    q=random.Random(seed+5); sl=math.hypot(D,H); n=max(4,int(round(2*W/pitch))); lift=lambda x:curve*(abs(x)/W)**2.6; z=lambda t:z0+H*max(0,1-t)**p
    def tone(x,t): a=nz(x*.45+seed,t*1.3,3.); b=.5+.5*nz(x*3.1,seed,1.); g=.55*age*ss(.05,.45,nz(x*.8+3,t*2.3,seed+1.))*(.3+.7*t); k=1.06-.26*age*(.5+a)-.10*b; return tuple(v*k for v in mix((1,1,1),(.62,.86,.56),g))
    for s in sides:
        if lo:
            nn=4; V=[];UV=[]
            for i in range(nn+1):
                for j in range(3): t=j/2; x=-W+2*W*i/nn; V.append((cx+x,cy+s*D*t,z(t)+lift(x)+.055)); UV.append((x/pitch/4,t*sl/.24/8))
            F=[[i*3+j,i*3+j+1,(i+1)*3+j+1,(i+1)*3+j] for i in range(nn) for j in range(2)]; m.add(V,[f if s<0 else f[::-1] for f in F],shade(TILE,lambda p:tuple(.90*v for v in tone(p.x-cx,min(1,abs(p.y-cy)/D)))),lay=TILE,jit=0,smooth=True,vuv=UV); continue
        V=[];UV=[];F=[];E=[];EF=[]
        for i in range(n):
            b=len(V); k=q.randrange(4); dz=q.uniform(-.007,.007); de=q.uniform(-.018,.018); x0=-W+2*W*i/n; w=2*W/n
            for u,h in((0,.0),(.25,.074),(.75,.074),(1,.0)):
                for j in range(nt+1): t=j/nt+(de/D if j==nt else 0); V.append((cx+x0+w*u,cy+s*D*t,z(min(t,1))+lift(x0+w*u)+h+dz-(max(0,t-1)*H))); UV.append(((k+.03+.94*u)/4,t*sl/.24/8+k*.37))
            F+=[[b+a*(nt+1)+j,b+a*(nt+1)+j+1,b+(a+1)*(nt+1)+j+1,b+(a+1)*(nt+1)+j] for a in range(3) for j in range(nt)]
            if eave:      # 瓦口與滴水
                e=len(E); r=[V[b+a*(nt+1)+nt] for a in range(4)]; y=r[0][1]+s*.004; xm=(r[0][0]+r[3][0])/2; zz=r[0][2]; E+=[(r[0][0],y,zz),(r[1][0],y,r[1][2]),(r[2][0],y,r[2][2]),(r[3][0],y,zz),(r[0][0]-w*.36,y,zz+.004),(r[0][0],y,zz-.095),(r[0][0]+w*.36,y,zz+.004)]; EF+=[[e,e+3,e+2,e+1],[e+4,e+5,e+6]]
        m.add(V,[f if s<0 else f[::-1] for f in F],shade(TILE,lambda p:tone(p.x-cx,min(1,abs(p.y-cy)/D))),lay=TILE,jit=0,smooth=True,vuv=UV)
        if E: m.add(E,[f if s<0 else f[::-1] for f in EF],'#8f4a36',lay=PLAIN,jit=.10)
    if under:
        for s in sides:
            P=[(cx-W,cy,z(0)-.06),(cx+W,cy,z(0)-.06),(cx+W,cy+s*D*.55,z(.55)-.055),(cx-W,cy+s*D*.55,z(.55)-.055),(cx+W,cy+s*D*.99,z(.99)-.05),(cx-W,cy+s*D*.99,z(.99)-.05)]; m.add(P,[f if s>0 else f[::-1] for f in([0,1,2,3],[3,2,4,5])],WD2,lay=PLANK,jit=0)
            if rafter and not lo and s<0:
                k=int(2*W/.60)
                for i in range(k+1): x=-W+.14+(2*W-.28)*i/k; raft(m,(cx+x,cy+s*D*.66,z(.66)-.10),(cx+x,cy+s*(D-.03),z(1)-.095+lift(x)),.065,.085)
    if ridge=='swallow': A.ridgeline(m,W,z0+H,cx,cy,'swallow',lo,curve)
    elif ridge:
        P=lambda dz:[(cx+x,cy,z0+H+dz+lift(x)) for x in((-W+.02,W-.02) if not curve else np.linspace(-W+.02,W-.02,5))]; A.strip(m,P(-.03),.22,.19,damp0(LIME),LIME); A.strip(m,P(.155),.33,.065,RT)
def damp0(L): return shade(L,lambda p:.86+.12*nz(p.x*1.3,p.y*1.3,p.z*2))
def gable(m,x,s,D,ze,z0,H,style,lo=False,th=.24,cy=0,p=1.16,fish=True,lay=LIME,ns=22):
    """山牆與馬背：外側整面、內側只畫露出屋面的一截"""
    cr=A.crest(style); n=6 if lo else ns; ys=sorted(set([-D-.02+(2*D+.04)*i/n for i in range(n+1)]+([] if lo else [-.12,.12]))); n=len(ys)-1; zr=lambda y:z0+H*max(0,1-min(1,abs(y)/D))**p; Az=z0+H; top=[max(zr(y)+.14,Az+cr(y)) for y in ys]; xo,xi=x+s*th/2,x-s*th/2; S=SIZE[lay]
    wet=shade(LIME,lambda p:tuple(v*(.80+.20*ss(-.5,1.1,p.z-ze)+.10*nz(p.y*1.7,p.z*.8,x)) for v in mix((1,1,1),(.72,.74,.66),.65*ss(.05,.5,nz(p.y*2.3,p.z*.45,x+4)))))
    V=[(xo,cy+y,ze) for y in ys]+[(xo,cy+y,t) for y,t in zip(ys,top)]; F=[[i,i+1,n+2+i,n+1+i] for i in range(n)]; m.add(V,[f if s>0 else f[::-1] for f in F],wet,lay=lay,jit=0,vuv=[(v[1]/S,-v[2]/S) for v in V])
    V=[(xi,cy+y,zr(y)-.05) for y in ys]+[(xi,cy+y,t) for y,t in zip(ys,top)]; lo or m.add(V,[f[::-1] if s>0 else f for f in F],wet,lay=lay,jit=0,vuv=[(v[1]/S,-v[2]/S) for v in V])
    V=[]; w=th/2+.055
    for y,t in zip(ys,top): V+=[(x-w,cy+y,t-.02),(x-w,cy+y,t+.055),(x+w,cy+y,t+.055),(x+w,cy+y,t-.02)]
    F=[[i*4+a,i*4+a+1,i*4+a+5,i*4+a+4] for i in range(n) for a in range(3)]; m.add(V,F,RT,lay=PLAIN,jit=.05)
    for i in(0,n): f=[i*4,i*4+1,i*4+2,i*4+3]; m.add([V[k] for k in f],[[0,1,2,3] if i else [3,2,1,0]],RT,lay=PLAIN)
    if lo: return
    V=[]    # 規帶：山牆外側一道白灰線
    for y,t in zip(ys[1:-1],top[1:-1]): V+=[(xo+s*.028,cy+y,t-.21),(xo+s*.028,cy+y,t-.075)]
    F=[[i*2,i*2+2,i*2+3,i*2+1] for i in range(n-2)]; m.add(V,[f if s>0 else f[::-1] for f in F],PL,lay=PLAIN,jit=0)
    if fish:
        zc=min(Az-.42,ze+.95+.2*H); w,h=.32,.70; x0,y0,x1,y1=[v/512 for v in A.W_YU]; P=[(xo+s*.03,cy+s*w/2,zc-h/2),(xo+s*.03,cy-s*w/2,zc-h/2),(xo+s*.03,cy-s*w/2,zc+h/2),(xo+s*.03,cy+s*w/2,zc+h/2)]; U=[(x0,y1),(x1,y1),(x1,y0),(x0,y0)]; nn=(Vector(P[1])-Vector(P[0])).cross(Vector(P[2])-Vector(P[0])).x*s; m.quad(P if nn>0 else P[::-1],U if nn>0 else U[::-1],WIN)
def lattice(m,cx,yf,cz,w=.92,h=.92,reg=None,frame='#b0a48c',deep=.11,lay=LIME,bev=True):
    """磚花窗：花磚往內退，外面一圈石條框"""
    m.deco(cx,cz,w,h,yf+deep,reg or A.W_BRK); sidewall(m,(0,yf,0),(1,0,0),rect(cx-w/2,cx+w/2,cz-h/2,cz+h/2),deep,lay,'#8d8270'); t=.10
    for s in(-1,1): m.box((cx+s*(w/2+t/2-.01),yf-.005,cz),(t,.07,h+.02),frame,lay=lay,bev=.012*bev,hide='zZY')
    m.box((cx,yf-.01,cz+h/2+t/2),(w+t*2+.06,.09,t+.02),frame,lay=lay,bev=.014*bev,hide='Y'); m.box((cx,yf-.03,cz-h/2-t/2),(w+t*2+.12,.14,t+.01),frame,lay=lay,bev=.016*bev,hide='Y')
