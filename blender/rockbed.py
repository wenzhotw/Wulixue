# 溪床的岩石：貓空壺穴岩盤、指南溪瀑布的岩階
# 依據：臺師大地理系《地形特徵圖說明書 木柵》（2018）——壺穴沿 N19°W 與 N39°E 兩組節理發育；瀑布由大寮層厚層砂岩控制，高約 5 公尺
import math,random
import numpy as np
from mathutils import Vector,noise
from scipy.spatial import Delaunay
import bmesh
J1,J2=math.radians(19),math.radians(-39)              # 模型 x 東、y 北：北偏西 19 度、北偏東 39 度
D1=(-math.sin(J1),math.cos(J1)); D2=(-math.sin(J2),math.cos(J2))
def nz(x,y,z=0.,f=1.): return noise.noise(Vector((x*f,y*f,z)))
def hx(c): return '#%02x%02x%02x'%tuple(int(max(0,min(1,v))*255) for v in c)
SAND=(.640,.585,.470); SHALE=(.335,.335,.315); MOSS=(.40,.47,.26)
def pothole(Mesh,k):
    R=random.Random(70+k); A,B=2.45,3.35; hs=[]
    # 壺穴排在節理線上：大的是幾個小的磨穿後連在一起
    lines=[((-.55,-2.4),D1,[(.3,.20),(.95,.40),(1.75,.15),(2.5,.31),(3.3,.12),(3.9,.21)]),((-1.5,-.9),D2,[(.2,.13),(.75,.24),(2.15,.17),(2.9,.28)])] if k==0 else [((.75,-2.5),D1,[(.4,.14),(1.05,.26),(1.95,.46),(2.95,.18),(3.7,.29)]),((-1.6,-1.3),D2,[(.3,.21),(1.05,.12),(1.6,.18),(3.0,.15)])]
    for (ox,oy),d,L in lines:
        for t,r in L:
            x,y=ox+d[0]*t+R.uniform(-.04,.04),oy+d[1]*t
            if all(math.hypot(x-a,y-b)>(r+c)*.86 for a,b,c,_,_ in hs) and (x/A)**2+(y/B)**2<.72: hs.append((x,y,r,R.uniform(.9,1.5),R.random()))
    crack=[((-.55,-2.4),D1),((.75,-2.5),D1),((-1.5,-.9),D2),((.1,-2.9),D2)]
    def edge(x,y): a=math.atan2(y/B,x/A); return math.hypot(x/A,y/B)/(1+.13*nz(math.cos(a)*1.6,math.sin(a)*1.6,k*3+.5)+.05*nz(math.cos(a)*5,math.sin(a)*5,k))
    def cd(x,y): return min(abs((x-o[0])*d[1]-(y-o[1])*d[0]) for o,d in crack)
    def top(x,y):
        e=edge(x,y); st=.13 if (x-.2)*D2[1]-(y+.4)*D2[0]>.0 else 0.; st+=.10 if (x+.9)*D1[1]-(y)*D1[0]<0 else 0.
        return .30+st*.9+.05*nz(x,y,k,1.1)+.02*nz(x,y,k+7,4.)-.75*max(0,(e-.70)/.42)**1.6-.05*max(0,1-cd(x,y)/.05)
    P=[];Z=[]
    def ad(x,y,z): P.append((x,y)); Z.append(z)
    for x,y,r,dp,_ in hs:
        z0=sum(top(x+math.cos(a)*r,y+math.sin(a)*r) for a in np.linspace(0,6.28,8))/8; n=max(9,int(12+r*14))
        for f,dz in((1.38,None),(1.08,-.012),(.97,-.06),(.90,-.45*r*dp-.05),(.62,-.80*r*dp-.08)):
            for i in range(n): a=2*math.pi*(i+.5*(f in(1.08,.90)))/n; q=1+.07*math.sin(a*2+x*9)+.04*math.sin(a*3+y*7); X,Y=x+math.cos(a)*r*f*q,y+math.sin(a)*r*f*q; ad(X,Y,top(X,Y) if dz is None else z0+dz)
        ad(x,y,z0-.86*r*dp-.1)
    def inh(x,y,m=1.42): return any(math.hypot(x-a,y-b)<r*m for a,b,r,_,_ in hs)
    for o,d in crack:
        for t in np.arange(-1.,7.5,.24):
            for s in(-.055,0,.055):
                x,y=o[0]+d[0]*t-d[1]*s,o[1]+d[1]*t+d[0]*s
                if edge(x,y)<1.05 and not inh(x,y): ad(x,y,top(x,y))
    for x in np.arange(-3.2,3.2,.30):
        for y in np.arange(-4.2,4.2,.30):
            X,Y=x+R.uniform(-.1,.1),y+R.uniform(-.1,.1)
            if edge(X,Y)<1.14 and not inh(X,Y) and cd(X,Y)>.13: ad(X,Y,top(X,Y))
    pts=np.array(P); tri=Delaunay(pts).simplices; vs=[(p[0],p[1],z) for p,z in zip(P,Z)]; fs=[]
    for a,b,c in tri:
        L=max(math.dist(P[a],P[b]),math.dist(P[b],P[c]),math.dist(P[c],P[a]))
        if L>.95: continue
        s=(P[b][0]-P[a][0])*(P[c][1]-P[a][1])-(P[b][1]-P[a][1])*(P[c][0]-P[a][0]); fs.append([int(a),int(b),int(c)] if s>0 else [int(a),int(c),int(b)])
    def col(p):
        n1=nz(p.x,p.y,3+k,.9);n2=nz(p.x,p.y,9+k,3.2); c=[v*(1+.12*n1+.08*n2) for v in SAND]; wet=max(0,min(1,(.17-p.z)/.16)); c=[v*(1-.42*wet) for v in c]
        mo=max(0,min(1,(n1*1.2+n2*.5-.12)*3))*(p.z>.16)*.55; c=[a*(1-mo)+b*mo for a,b in zip(c,MOSS)]; q=max(0,1-cd(p.x,p.y)/.07)*.30; return hx([v*(1-q) for v in c])
    m=Mesh(); m.add(vs,fs,col,smooth=True,jit=.02); m.ao(.8,.65,16,True)
    # 積水與磨石
    for x,y,r,dp,u in hs:
        z0=sum(top(x+math.cos(a)*r,y+math.sin(a)*r) for a in np.linspace(0,6.28,8))/8
        if u>.30 or r>.3:
            n=max(9,int(10+r*12)); zz=z0-.075-.03*u; q=lambda a:1+.07*math.sin(a*2+x*9)+.04*math.sin(a*3+y*7)
            ring=[(x+math.cos(2*math.pi*i/n)*r*f*q(2*math.pi*i/n),y+math.sin(2*math.pi*i/n)*r*f*q(2*math.pi*i/n),zz) for f in(.985,.60) for i in range(n)]+[(x,y,zz)]
            f_=[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,2*n] for i in range(n)]
            def wc(p,x=x,y=y,r=r): t=min(1,math.hypot(p.x-x,p.y-y)/r); g=.5+.5*((p.x-x)*.6+(p.y-y)*.8)/r; return hx([a*t+b*(1-t)+.10*g for a,b in zip((.40,.43,.36),(.22,.31,.29))])
            m.add(ring,f_,wc,smooth=True,jit=0)
        else:
            for i in range(3): a=R.uniform(0,6.28); s=r*R.uniform(.22,.36); m.ball((x+math.cos(a)*r*.38,y+math.sin(a)*r*.38,z0-.62*r*dp),(s,s*.8,s*.6),hx([v*R.uniform(.75,1.05) for v in (.56,.54,.50)]),u=6,v=4,rot=(0,0,a),smooth=True)
    return m
def block(m,x0,x1,y0,y1,z0,z1,R,wet,bev=.07):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); sx,sy,sz=x1-x0,y1-y0,z1-z0; cx,cy,cz=(x0+x1)/2,(y0+y1)/2,(z0+z1)/2
    for v in b.verts: v.co=Vector((cx+v.co.x*sx+R.uniform(-.05,.05),cy+v.co.y*sy+R.uniform(-.07,.07),cz+v.co.z*sz+R.uniform(-.03,.03)))
    bmesh.ops.bevel(b,geom=b.edges[:],offset=min(bev,sz*.28),segments=1,affect='EDGES')
    bmesh.ops.subdivide_edges(b,edges=[e for e in b.edges if e.calc_length()>.42],cuts=2,use_grid_fill=True); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4])
    for v in b.verts: p=v.co; n=nz(p.x+3,p.z*1.4+p.y,5.,1.7)*.075+nz(p.x,p.z*2+p.y,2.,4.6)*.025; v.co=p+Vector((n*.5,-n*1.1-.05*abs(nz(p.x,p.z*3,9.,2.)),n*.4))
    tone=R.uniform(.90,1.08)
    def col(p):
        n1=nz(p.x,p.z*2.2+p.y*.4,3.,.8);n2=nz(p.x,p.z*3+p.y,8.,3.1); c=[v*1.17*tone*(1+.13*n1+.08*n2) for v in SAND]; top=max(0,min(1,(p.z-(z1-.10))/.08)); mo=top*max(0,min(1,.55+n1*1.6)); c=[a*(1-mo*.75)+b*mo*.75 for a,b in zip(c,MOSS)]
        w=wet(p); return hx([v*(1-k*w) for v,k in zip(c,(.44,.38,.31))])
    m.bm(b,col,smooth=True,jit=.02)
def fall(Mesh,H=2.4,W=6.6,hw=1.9):
    """岩階：三層厚砂岩夾兩帶頁岩。前方是 -y（下游），z=0 是潭面，z=H 是上游水面"""
    R=random.Random(12); m=Mesh(); wet=lambda p:max(0,min(1,(hw+.9-abs(p.x))/.9))*(1 if p.y<.6 else .5)*(.75+.5*nz(p.x,p.z,1.,2.))+max(0,min(1,(.30-p.z)/.3))*.8
    beds=[(H-1.02,H+.02,-.10,1.15),(.62,H-1.32,.12,1.0),(-.9,.34,-.35,1.3)]
    for bi,(z0,z1,yf,wd) in enumerate(beds):
        x=-W
        while x<W-.2:
            w=R.uniform(.75,1.45)*wd; x1=min(W,x+w); mid=(x+x1)/2; notch=abs(mid)<hw+.25; side=max(0,abs(mid)-hw)
            f=yf+R.uniform(-.24,.20)-side*.14*(1 if bi!=1 else .8)-(.25*side if bi==2 else 0); zt=z1-(.16 if notch and bi==0 else 0)+(0 if notch else R.uniform(-.02,.10)+.05*side)
            if bi==2 and notch: f+=.55; zt=z1-.55
            block(m,x+.018,x1-.018,f,2.6,z0,zt,R,wet); x=x1
    for z0,z1,yf in((H-1.34,H-1.0,.42),(.32,.64,.34)):
        n=5; 
        for i in range(n):
            a,b=z0+(z1-z0)*i/n,z0+(z1-z0)*(i+1)/n-.008; xs=np.linspace(-W,W,27); fr=[yf+R.uniform(-.09,.09)-max(0,abs(x)-hw)*.10 for x in xs]; vs=[(x,f,a) for x,f in zip(xs,fr)]+[(x,f+.02,b) for x,f in zip(xs,fr)]+[(x,1.8,b) for x in xs]; k=len(xs)
            t=R.uniform(.82,1.12); m.add(vs,[[j,j+1,k+j+1,k+j] for j in range(k-1)]+[[k+j,k+j+1,2*k+j+1,2*k+j] for j in range(k-1)],lambda p,t=t:hx([v*t*(1-.35*max(0,min(1,wet(p)))) for v in SHALE]),jit=.08)
    # 崩落的岩塊堆在潭邊
    for i in range(17):
        s=-1 if i%2 else 1; x=s*R.uniform(hw+.4,W*.86); y=-R.uniform(.5,2.7)-(W-abs(x))*.10; q=R.uniform(.28,.74)*(1.15 if i<4 else 1); b=bmesh.new(); bmesh.ops.create_cube(b,size=1); rt=(R.uniform(-.5,.5),R.uniform(-.5,.5),R.uniform(0,3))
        for v in b.verts: v.co=Vector((v.co.x*q*1.35+R.uniform(-.1,.1)*q,v.co.y*q+R.uniform(-.1,.1)*q,v.co.z*q*.78+R.uniform(-.08,.08)*q))
        bmesh.ops.bevel(b,geom=b.edges[:],offset=.10*q,segments=1,affect='EDGES'); from_=Vector((x,y,-.08+q*.12))
        from mathutils import Euler,Matrix
        tn=R.uniform(.86,1.06)
        m.bm(b,lambda p,tn=tn:hx([v*tn*(1+.12*nz(p.x,p.y,p.z,2.))*(1-.38*max(0,min(1,(.14-p.z)/.16))) for v in SAND]),Matrix.Translation(from_)@Euler(rt).to_matrix().to_4x4(),smooth=False,jit=.05)
    m.ao(1.2,.72,18,True); return m
