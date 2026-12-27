# 樹：先長枝條，葉簇只長在枝梢。每一枝是各自獨立的一塊網格（js 端會替每一塊找主軸，簡化成細管）
# 樟樹、江某、竹叢、大榕樹。形態依據見 docs/考據.md 第六節；尺寸是遊戲裡縮放前的單位模型
import math,random,numpy as np
from mathutils import Vector,noise
from kit import Mesh,lin
pi=math.pi; UP=Vector((0,0,1)); CELL=[(0,.5),(.5,.5),(0,0),(.5,0)]        # 貼圖集四格：闊葉、江某、竹、蕨
az=lambda a:Vector((math.cos(a),math.sin(a),0))
def rnd(q): return Vector((q.gauss(0,1),q.gauss(0,1),q.gauss(0,1)))
def spline(P,u):
    K=len(P)-1; x=min(max(u,0)*K,K-1e-6); i=int(x); f=x-i; a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,K)]
    return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
def bark(m,pts,rad,col,n=10,rings=8,root=0.,lobes=5,tw=.6,seed=0.,close=True):
    """沿曲線放樣的樹幹：底部外張成板根，表面有縱向溝紋"""
    P=[Vector(p) for p in pts]; K=len(P)-1; vs=[]; fs=[]
    for r in range(rings+1):
        u=(r/rings)**(1.15 if root else 1.); p=spline(P,u); x=min(u*K,K-1e-6); i=int(x); q=rad[i]+(rad[i+1]-rad[i])*(x-i); d=(spline(P,min(u+.02,1))-spline(P,max(u-.02,0))).normalized(); o=UP.rotation_difference(d); fl=root*min(1,max(0,1-(p.z+.1)/1.5))**2.4
        for a in range(n):
            t=2*pi*a/n; k=1+.055*math.sin(t*3+seed+u*tw*5)+.05*noise.noise(Vector((math.cos(t)*1.7+seed,math.sin(t)*1.7,u*5)))+fl*(.55+.9*max(0,math.cos(t*lobes/2+seed))**2)
            vs.append((p+o@Vector((q*k*math.cos(t),q*k*math.sin(t),0)))[:])
    for r in range(rings):
        for a in range(n): fs.append([r*n+a,r*n+(a+1)%n,(r+1)*n+(a+1)%n,(r+1)*n+a])
    if close: fs.append([rings*n+a for a in range(n)])
    m.add(vs,fs,col,smooth=True)
def branch(m,p,d,L,r,col,n,seg,q,up=.35,wob=.10,tip=.30):
    """一根枝：從 p 往 d 長 L，慢慢往上翹（up）或下垂（負值）；回傳中心線。
    短枝只有三圈，中間那圈固定放在七成六的地方：js 端把枝梢收尖時要在那附近找得到一圈"""
    U=[0,.76,1] if seg<3 else [i/seg for i in range(seg+1)]; p,d=Vector(p),Vector(d).normalized(); P=[p-d*r*.8]
    for a,b in zip(U,U[1:]): d=(d+UP*up*(b-a)+rnd(q)*wob).normalized(); p=p+d*L*(b-a); P.append(p)
    m.tube([x[:] for x in P],[r*(1-(1-tip)*u**.8) for u in U],col,n=n); return P
class Leaf:
    """葉片卡。每張卡的下緣是枝、上緣往外長；底色依所在葉團的上下、內外分明暗，一團一團才看得出體積"""
    def __init__(s,cell,cols,cen,z0,z1,seed): s.m=Mesh(); s.u=CELL[cell]; s.cols=cols; s.cen=Vector(cen); s.z=(z0,z1); s.q=random.Random(seed)
    def card(s,p,N,Y,w,h=None,k=1.,soft=None,lift=.0):
        """p 中心、N 朝向、Y 生長方向；w、h 半寬半高；k 明暗；soft 是這一團的外向（給柔和的法線）"""
        h=h or w; N=Vector(N).normalized(); Y=Vector(Y); Y=(Y-N*Y.dot(N)); Y=Y.normalized() if Y.length>1e-3 else N.orthogonal().normalized(); X=Y.cross(N); p=Vector(p); m=s.m; ux,uy=s.u
        vs=[p-X*w-Y*h,p+X*w-Y*h,p+X*w+Y*h+N*lift,p-X*w+Y*h+N*lift]; uv=[(ux+.01,uy+.01),(ux+.49,uy+.01),(ux+.49,uy+.49),(ux+.01,uy+.49)]
        if s.q.random()<.5: uv=[uv[1],uv[0],uv[3],uv[2]]
        g=max(0,min(1,(p.z-s.z[0])/(s.z[1]-s.z[0]))); cl=lin(s.q.choice(s.cols)); f=(.60+.44*g)*k; nm=((p-s.cen).normalized()*.55+(soft or N)*.60+UP*.10).normalized(); o=len(m.v); m.v+=vs; m.f.append([o,o+1,o+2,o+3]); m.sm.append(True); m.uv.append(uv); m.pt.append(o)
        m.c.append([(*[min(1,x*f*e) for x in cl],1) for e in(.86,.86,1.08,1.08)]); m.n.append([(nm*.8+((v-s.cen).normalized())*.35).normalized() for v in vs])
    def obj(s,name): return s.m.obj(name,uv=True,mat='leaf')
def spread(C,n):
    """把葉團排成「先挑的也分得均勻」的順序：遠景只取前面幾張"""
    I=[max(range(len(C)),key=lambda i:C[i][0].z)]
    while len(I)<min(n,len(C)): I.append(max((i for i in range(len(C)) if i not in I),key=lambda i:min((C[i][0]-C[j][0]).length for j in I)))
    return I+[i for i in range(len(C)) if i not in I]
def dome(L,c,r,rz,n,size,axis,j0=0.,droop=.35):
    """一團葉：卡片像瓦片一樣貼在扁圓頂上，上面朝天、側面往外垂"""
    q=L.q; c=Vector(c); out=Vector((c.x-axis.x,c.y-axis.y,0)); out=out.normalized() if out.length>.2 else Vector((0,0,0))
    for j in range(n):
        z=.96-1.36*(j+.5)/n; a=j*2.39996+j0; s=math.sqrt(max(0,1-z*z)); d=Vector((math.cos(a)*s,math.sin(a)*s,z)); p=c+Vector((d.x*r,d.y*r,d.z*rz))*.66
        N=(d*.85+rnd(q)*.26+UP*.12).normalized(); Y=out*.55+Vector((d.x,d.y,0))*.75+UP*(.42 if z>.1 else -droop)+rnd(q)*.22; k=.80+.30*max(-.6,z)+.05*q.uniform(-1,1); L.card(p,N,Y,size*q.uniform(.86,1.14),k=k,soft=(d+out*.4).normalized())
def finish(name,t,near,far,ao=1.5):
    t.ao(ao,.5,8); t.obj(name+'_trunk'); near.obj(name+'_leaf'); far.obj(name+'_leafL')
def fork(m,at,z,d,L,r,col,n,seg,q,up=.35,wob=.06,tip=.30,sink=.55):
    """從主幹長出來的大枝：起點埋在主幹裡、先順著主幹往上再往外彎，分叉處是連續的"""
    d=Vector(d).normalized(); a,b=at(z-sink),at(z); P=[a,b+d*r*.55]; p=P[-1]; s=L/seg
    for i in range(seg): d=(d+UP*up/seg+rnd(q)*wob).normalized(); p=p+d*s; P.append(p)
    k=len(P)-1; m.tube([x[:] for x in P],[r*.95,r*1.12]+[r*(1-(1-tip)*(i/seg)**.8) for i in range(1,seg+1)],col,n=n); return P[1:]
def axis(P):
    V=[Vector(p) for p in P]; return lambda z:next((a.lerp(b,max(0,(z-a.z)/(b.z-a.z))) for a,b in zip(V,V[1:]) if b.z>=z),V[-1])
# ======== 樟樹：樹幹短、很早就分成幾根大枝，枝條往外伸再往上翹，樹冠寬而圓；樹皮深縱裂。早春換葉，新葉黃綠帶一點橙
def camphor():
    q=random.Random(41); t=Mesh(); BK='#7d6a52'; P=[(0,0,-1.5),(0,0,-.1),(.06,.02,1.1),(-.05,.07,2.2),(.02,.04,3.2),(.06,.02,3.9)]; bark(t,P,[.40,.37,.32,.27,.19,.10],BK,n=9,rings=8,root=.8,lobes=5); at=axis(P); C=[]
    for i,(z,L,r,e,a) in enumerate(((1.75,2.75,.155,.62,.3),(2.05,2.65,.15,.66,2.0),(2.35,2.60,.145,.74,3.5),(2.70,2.35,.13,.80,5.0),(3.15,2.55,.135,1.75,1.1),(3.35,2.35,.12,2.0,3.1),(3.5,2.35,.12,1.75,5.3))):
        a+=q.uniform(-.15,.15); B=fork(t,at,z,az(a)+UP*e,L,r,BK,5,3,q,up=.42 if i<4 else .10); C.append((B[-1]+UP*.10,.84,.60))
        for k,(u,s_) in enumerate(((.50,1),(.74,-1)) if i<4 else ((.58,1 if i%2 else -1),)):
            b=a+s_*q.uniform(.62,.92); D=branch(t,spline(B,u),az(b)*.95+UP*(.50 if i<4 else .75),.74,r*.50,BK,3,2,q,up=.30,wob=.06); C.append((D[-1]+(D[-1]-D[1])*1.9+UP*.08,.78,.55))      # 小枝不超過 0.9 公尺：再長的會被 js 端當成大枝處理
        if i in(0,2): C.append((spline(B,.80)+UP*.66,.70,.46))
    T=sum((c for c,_,_ in C[-6:]),Vector())/6; C.append((Vector((T.x*.5,T.y*.5,T.z+.55)),.92,.62))      # 冠頂正中央補一團，從哪一面看都是圓的
    cols=['#7f9e45','#8fae4e','#6f9040','#a3b659']; cen=(0,0,3.9); z0,z1=3.2,7.2; n=184; W=sum(r*r for _,r,_ in C); K=[int(n*r*r/W+.5) for _,r,_ in C]
    A=Leaf(0,cols,cen,z0,z1,42); [dome(A,c,r,h,K[i],.60,Vector((0,0,0)),i*1.7) for i,(c,r,h) in enumerate(C)]
    F=Leaf(0,cols,cen,z0,z1,43); I=spread(C,21)
    for p in range(2):
        for i in I[:21]: c,r,h=C[i]; d=((c-Vector(cen)).normalized()+rnd(q)*.35).normalized(); F.card(c+UP*(.10-.38*p),d if p else (d+UP*.42),UP*.4+d,1.10 if p else 1.05,k=.80 if p else 1.02,soft=d)
    finish('camphor',t,A,F); return len(A.m.f),len(F.m.f),C
# ======== 江某（鵝掌柴）：樹幹直、枝少而疏，掌狀葉一把一把叢生在枝端，像撐開的傘
def jiangmou():
    q=random.Random(52); t=Mesh(); BK='#8a8170'; P=[(0,0,-1.3),(.04,0,.1),(.14,.05,1.6),(-.06,.10,3.2),(.12,.02,4.7),(.20,0,6.1)]; bark(t,P,[.22,.20,.175,.14,.09,.045],BK,n=7,rings=7,root=.6,lobes=4,seed=2.); V=[Vector(p) for p in P]; C=[(V[-1]+UP*.10,.80)]; at=axis(P)
    for i,(z,L,r) in enumerate(((2.45,2.10,.085),(2.95,1.95,.08),(3.60,1.75,.07),(4.25,1.45,.055),(4.90,1.10,.045))):
        a=1.1+i*2.39996; B=fork(t,at,z,az(a)*.80+UP*.80,L,r,BK,4,3,q,up=.45,wob=.05,tip=.5,sink=.4); C.append((B[-1]+UP*.06,.80))
        if i<4: D=branch(t,spline(B,.55),az(a+(.95 if i%2 else -.95))*.8+UP*.7,min(.74,L*.48),r*.62,BK,3,1,q,up=.3,wob=.04,tip=.6); C.append((D[-1]+UP*.06,.70))
        if i<3: C.append((spline(B,.62)+UP*.05+az(a-(.9 if i%2 else -.9))*.42,.62))
    cols=['#7a9f45','#8bb052','#699040','#9dbb60']; cen=(0,0,3.6); A=Leaf(1,cols,cen,3.0,6.8,53)
    def whorl(L_,c,r,n,s,j0):      # 一把葉：頂上兩張朝天，中間一圈斜撐，下面一圈垂著
        for j in range(n):
            if j<2: L_.card(c+UP*(.26+.05*j)+az(j0+j*3.1)*.14,UP+az(j0+j*3.1)*.45,az(j0+j*3.1),s*.95,k=1.12,soft=UP)
            else: lo=j%2; d=az(j0+(j-2)*2*pi/(n-2)+q.uniform(-.25,.25)); L_.card(c+d*r*(.62 if lo else .46)+UP*(-.20 if lo else .10),d*(1.0 if lo else .55)+UP*(.28 if lo else .80)+rnd(q)*.16,d-UP*(.55 if lo else .15),s*q.uniform(.88,1.12),k=(.80 if lo else 1.0)+.06*q.random(),soft=(d+UP*(.15 if lo else .7)).normalized())
    for i,(c,r) in enumerate(C): whorl(A,c,r,9,.54,i*1.3)
    F=Leaf(1,cols,cen,3.0,6.8,54); I=spread(C,13)
    for p in range(2):
        for i in I: c,r=C[i]; d=((c-Vector(cen)).normalized()+rnd(q)*.3).normalized(); F.card(c+UP*(.10-.25*p),(d+UP*.6) if not p else d,d+UP*.2,.92,k=1.02 if not p else .84,soft=d)
    finish('jiangmou',t,A,F); return len(A.m.f),len(F.m.f),C
# ======== 叢生竹（桂竹、綠竹一類的農家竹圍）：基部密集、稈往外彎，梢頭下垂；葉一扇一扇掛在細枝上
def bamboo():
    q=random.Random(31); t=Mesh(); S=[]; N=15; U=(0,.20,.40,.58,.73,.85,.94,1.)
    for i in range(N):      # 稈從地裡直直往上，越到末梢彎得越厲害，外圈的彎到垂下來
        a=i*2.39996+q.uniform(-.25,.25); O=az(a); p=O*(.09+.125*i**.5)-UP*.3; L=q.uniform(7.2,9.0)*(1-.013*i); th=q.uniform(.66,.96)+.017*i; P=[p]
        for u,v in zip(U,U[1:]): w=.03+.008*i+th*((u+v)/2)**2.4; p=p+(O*math.sin(w)+UP*math.cos(w))*L*(v-u); P.append(p)
        t.tube([p[:] for p in P],[.066,.066,.064,.058,.048,.036,.022,.008],q.choice(['#8fa24c','#7d9143','#a9ad5e','#9aa653']),n=4); S.append((a,L,P))
    cols=['#8fa94a','#a3b957','#7b9643','#b1bf62']; cen=(0,0,2.6); A=Leaf(2,cols,cen,1.6,7.4,32); F=Leaf(2,cols,cen,1.6,7.4,33)
    def hang(L_,p,a,w,h,lean,out,k=1.):      # 上緣掛在稈上，往下垂、微微往外；法線朝外上方，整串受光才柔和
        O=az(a); D=(UP*-1+O*lean).normalized(); X=Vector((-O.y,O.x,0)); N=X.cross(D); N=N if N.dot(O)>0 or N.z>0 else -N; L_.card(p+D*h*.62,N,-D,w,h,k=k,soft=(O*.35+out*.45+UP*.55).normalized())
    for i,(a,L,P) in enumerate(S):
        O=az(a); n=9 if i else 10
        for j in range(n):      # 一張順著稈掛、一張橫著掛，輪流來，從哪一面看都像一串垂下來的葉
            f=j/(n-1); u=.36+.62*f**.88; w=(.42*math.sin(pi*min(1,.25+.62*f))+.24); hang(A,spline(P,u),a+(pi/2 if j%2 else 0)*(1 if j%4<2 else -1)+q.uniform(-.45,.45),w*q.uniform(.85,1.1),w*q.uniform(1.15,1.55),q.uniform(.08,.42),O,k=.88+.20*q.random())
    for i,u,w in [(i,u,w) for u,w in((.80,.86),(.97,.62),(.60,.80)) for i in range(N-1)]: a,L,P=S[i]; hang(F,spline(P,u),a+(0 if i%2 else pi/2)+q.uniform(-.4,.4),w,w*1.35,.25,az(a))
    finish('bamboo',t,A,F); return len(A.m.f),len(F.m.f),[]
# ======== 大榕樹（一棵）：許多氣根落地後癒合成的主幹，外圈有落地成柱的支柱根；冠幅寬、葉小而密
def banyan():
    q=random.Random(31); t=Mesh(); B='#857562'; bark(t,[(0,0,-.6),(0,0,.2),(.05,0,1.4),(0,.05,2.6),(.06,0,3.9)],[.98,.92,.72,.66,.30],B,n=24,rings=11,root=.55,lobes=9,tw=.35,seed=1.3); C=[]
    for i in range(12):      # 癒合在主幹外的根幹，根腳張開
        a=i*2*pi/12+q.uniform(-.18,.18); r=q.uniform(1.2,1.85); w=q.uniform(.11,.25); s=q.uniform(.10,.34)*(1 if i%3 else -1); bark(t,[az(a)*r*1.25-UP*.6,az(a)*r*.92+UP*.15,az(a+s*.4)*.80+UP*1.2,az(a+s*.8)*.62+UP*2.6,az(a+s)*.70+UP*3.6],[w*1.35,w*1.25,w,w*.85,w*.65],B,n=7,rings=7,root=.35,lobes=4,seed=i*1.7,close=False)
    for i in range(9):
        a=i*2*pi/9+q.uniform(-.14,.14); L=q.uniform(3.1,4.0); z=q.uniform(2.7,3.4); w=q.uniform(.22,.33); P=[az(a)*.22+UP*(z-1.5),az(a)*.52+UP*(z-.35),az(a+.04)*1.20+UP*(z+.70),az(a+.12)*2.3+UP*(z+1.6),az(a+.18)*L+UP*(z+2.4+.4*q.random())]; bark(t,P,[w*1.5,w*1.35,w,w*.62,w*.26],B,n=7,rings=7,seed=i*.9,close=False); V=[Vector(p) for p in P]; C.append((V[-1]+UP*.25,1.05,.72))
        for k,(u,s) in enumerate(((.55,1),(.72,-1),(.40,-1))): D=branch(t,spline(V,u),az(a+s*q.uniform(.55,.85))*.95+UP*(.55+.35*(k==2)),L*(.42 if k<2 else .55),w*.42,B,4,3,q,up=.25,wob=.06); C.append((D[-1]+UP*.18,.92,.66))
        if i%2==0:      # 落地成柱的氣根：上細下粗，根腳扎進土裡
            r0=q.uniform(2.0,2.7); x=az(a+.12)*r0; bark(t,[x*1.05-UP*.4,x*1.02+UP*.25,x*1.0+Vector((.03,-.04,2.3)),x*.98+UP*(z+1.35)],[.135,.095,.065,.05],B,n=6,rings=5,root=1.0,lobes=3,seed=i,close=False)
            if i%4==0: y=x*1.04+az(a+1.7)*.16; bark(t,[y-UP*.3,y+UP*.3,x+az(a+1.7)*.05+UP*1.7,x*.985+UP*2.8],[.06,.045,.035,.03],B,n=5,rings=4,seed=i+3.,close=False)
    for i in range(48):      # 還沒碰到地的氣根：一束三五條，長短不一，末梢分成鬚
        c,_,_=C[q.randrange(len(C))]; x,y=c.x*q.uniform(.35,.92)+q.uniform(-.4,.4),c.y*q.uniform(.35,.92)+q.uniform(-.4,.4)
        if x*x+y*y<1.0: continue
        z1=q.uniform(1.6,4.2)
        for k in range(q.choice((2,3,3))): dx,dy=q.uniform(-.09,.09),q.uniform(-.09,.09); t.tube([(x+dx,y+dy,5.3),(x+dx*1.3+.04,y+dy*1.3,(5.3+z1)/2),(x+dx*.5,y+dy*.5,z1+q.uniform(-.4,.6))],[.016,.013,.004],'#7a6a55',n=3)
    C+=[(Vector((0,0,7.35)),1.20,.80)]+[(az(i*pi/2.5+.4)*1.45+UP*(6.85+.25*(i%2)),1.05,.76) for i in range(5)]+[(az(i*pi/3+.1)*2.55+UP*(6.35+.22*(i%2)),.98,.70) for i in range(6)]; cols=['#5f8a3c','#6f9a45','#547d38','#84a850']; cen=(0,0,4.6); A=Leaf(0,cols,cen,4.6,8.1,33); n=[int(420*r*r/sum(c[1]**2 for c in C)+.5) for _,r,_ in C]; n[0]+=420-sum(n)
    for i,(c,r,h) in enumerate(C): dome(A,c,r,h,n[i],.62,Vector((0,0,0)),i*1.7,droop=.5)
    F=Leaf(0,cols,cen,4.6,8.1,34); I=spread(C,30)
    for p in range(3):
        for i in I[:40]: c,r,h=C[i]; d=((c-Vector(cen)).normalized()+rnd(q)*.4).normalized(); F.card(c+d*.15*p-UP*.18*p,d+UP*(.6 if p==0 else 0),d+UP*.2,1.10,k=1.04-.14*p,soft=d)
    finish('banyan',t,A,F); return len(A.m.f),len(F.m.f),C
# ======== 矮的：灌木、茶叢（修剪過的圓頂）、山藍（菁仔，對生大葉）。枝都從地裡往外長
def low(name,cell,cols,H,R,n,size,seed,tilt=.55,lob=None,foot=.30):
    q=random.Random(seed); L=Leaf(cell,cols,(0,0,-.12*H),0,H,seed+1); lob=lob or [(0,0,1.)]
    for j in range(n):
        x0,y0,s=lob[j%len(lob)]; f=(j//len(lob)+.5)/math.ceil(n/len(lob)); z=1-f*.92; a=j*2.39996; k=math.sqrt(max(0,1-z*z)); d=Vector((math.cos(a)*k,math.sin(a)*k,z)); p=Vector((x0,y0,0))+Vector((d.x*R*s*.66,d.y*R*s*.66,H*s*(foot+(.72-foot)*z))); N=(Vector((d.x,d.y,0))*(1.0-.55*z)+UP*(.25+z*tilt)+rnd(q)*.22).normalized(); L.card(p,N,Vector((d.x,d.y,0))*.6+UP*.9+rnd(q)*.12,size*s*q.uniform(.86,1.14),k=.84+.22*z,soft=(d+UP*.35).normalized())
    L.obj(name); return len(L.m.f)
def build():
    low('bush',0,['#7a9a48','#8aa84f','#688a42'],1.05,.95,34,.42,61,lob=[(0,0,1.),(.72,.30,.74),(-.52,.46,.66)],foot=.12); low('tea',0,['#4f7f3a','#5d8d42','#447236'],.72,.56,16,.31,62,tilt=.9); low('indigo',0,['#5f8f5c','#4f8260','#74a066'],.76,.46,12,.33,63)
    for f in(camphor,jiangmou,bamboo,banyan): a,b,_=f(); print(f.__name__,'近',a,'遠',b)
