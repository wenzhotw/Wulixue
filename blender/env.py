from kit import *
import arch, kit, random
reset(); PlainMesh=kit.Mesh; Mesh=arch.Mesh; arch.build()
W1,W2,W3='#8a6a48','#6f5238','#a5855c'; MUD,MUD2='#c9a878','#b38f62'; TILE,TILE2='#a5523c','#8d4636'; THA,THA2='#c0a05e','#9c7f45'; ST,ST2='#9b978a','#85837a'; RED='#b23a2c'; IND='#2f4f7a'
lantern,jar,basket=arch.lantern,arch.jar,arch.basket
def roof(m,w,d,z,h,kind='thatch',cx=0,cy=0,over=.45,cur=.22,ends=.25): arch.thatchroof(m,w,d/2+over,z-.12,h+.15,cx,cy,over=over,layers=4) if kind!='tile' else arch.tileroof(m,w,d/2+over,z,h,cx,cy)
def fin(m,name,dist=1.4,st=.8,rays=12): m.ao(dist,st,rays,True); return m.obj(name)
# 木柵柵欄、柵門、望樓
m=Mesh()
for i in range(9):
    x=-2+i*.5; h=2.1+R.uniform(-.2,.25); tx=R.uniform(-.05,.05); m.cyl((x,0,-.4),(x+tx,R.uniform(-.04,.04),h),.17,.15,R.choice([W1,W2,W3]),n=7,smooth=False,jit=.1); m.cyl((x+tx,0,h),(x+tx,0,h+.32),.15,.01,W3,n=7,smooth=False)
for z in(.7,1.6): m.cyl((-2.3,.18,z),(2.3,.18,z+R.uniform(-.06,.06)),.07,.07,W2,n=6)
fin(m,'stake',.8)
m=Mesh()
for s in(-1,1): m.cyl((s*2,0,-.4),(s*2,0,4.2),.24,.2,W2,n=8,smooth=False); [m.cyl((s*(2.4+i*.33),0,-.4),(s*(2.4+i*.33),0,2.5+R.uniform(-.15,.15)),.17,.15,R.choice([W1,W2,W3]),n=7,smooth=False,jit=.1) for i in range(4)]; m.cyl((s*2.2,.16,1.5),(s*3.55,.16,1.55),.07,.07,W2,n=6); m.ball((s*2,0,.05),(.42,.42,.28),ST,u=8,v=5,smooth=False)
m.cyl((-2.7,0,3.7),(2.7,0,3.7),.17,.17,W2,n=8,smooth=False); m.box((0,-.05,3.15),(1.8,.1,.62),'#3a2c22'); m.box((0,-.11,3.15),(1.62,.02,.46),'#d6c08a',bev=0); roof(m,5,1.2,4.2,.75,'thatch',0,0,.3,.1); lantern(m,-1.35,-.05,3.1); lantern(m,1.35,-.05,3.1); fin(m,'gate')
m=Mesh()
for a in(-1,1):
    for b in(-1,1): m.cyl((a*1.25,b*1.25,-.3),(a*.95,b*.95,5.2),.13,.11,W2,n=7,smooth=False)
for z in(1.5,3): 
    for s in(-1,1): m.cyl((-1.2,s*1.15,z),(1.2,s*1.15,z+.9*s),.06,.06,W1,n=5); m.cyl((s*1.15,-1.2,z),(s*1.15,1.2,z+.9),.06,.06,W1,n=5)
m.box((0,0,4.),(2.7,2.7,.14),W3,jit=.1)
for s in(-1,1): m.box((s*1.2,0,4.55),(.08,2.5,.5),W1); m.box((0,s*1.2,4.55),(2.5,.08,.5),W1)
roof(m,2.4,2.4,5.2,1.3,'thatch',0,0,.4,.1)
for i in range(9): m.box((0,-1.55-.0*i,.3+i*.42),(.6,.07,.07),W1,rot=(0,0,0),bev=0)
for s in(-1,1): m.cyl((s*.32,-1.55,0),(s*.32,-1.5,4.2),.05,.05,W2,n=5)
fin(m,'tower')
# 渡口碼頭、舢舨、竹筏、橋、攔水堰
m=Mesh()
for i in range(13): m.box((0,-i*.62,.62+R.uniform(-.02,.02)),(2.3+R.uniform(-.1,.1),.56,.1),R.choice([W1,W3]),rot=(0,0,R.uniform(-.02,.02)),jit=.1)
for i in range(4):
    for s in(-1,1): m.cyl((s*1.,-i*2.3,-2.8),(s*1.,-i*2.3,1.3 if i%2==0 else .6),.13,.12,W2,n=7,smooth=False)
m.cyl((1.,-6.9,1.2),(1,-6.9,2.6),.06,.05,W2,n=6); lantern(m,1.35,-6.9,2.2,.9); m.cyl((.95,-6.9,2.55),(1.4,-6.9,2.55),.03,.03,W2,n=5); jar(m,-.7,-.6,.8,.67); m.box((.7,-.8,.9),(.6,.5,.45),W3); fin(m,'dock',1)
m=Mesh(); L=11
for i in range(26):
    y=-L/2+L*i/25; m.box((0,y,.95+.5*math.cos(y/L*pi)),(2.0+R.uniform(-.08,.08),.4,.1),R.choice([W1,W3,W2]),rot=(-.14*math.sin(y/L*pi),0,0),jit=.1)
for s in(-1,1):
    m.tube([(s*.95,-L/2+L*i/12,1.75+.5*math.cos((-L/2+L*i/12)/L*pi)) for i in range(13)],.05,W3,n=5)
    for i in range(6): y=-L/2+.3+(L-.6)*i/5; m.cyl((s*.95,y,-1.6 if 0<i<5 else 0),(s*.95,y,1.85+.5*math.cos(y/L*pi)),.08,.07,W2,n=6)
fin(m,'bridge',.9)
m=Mesh()
for i in range(20):
    x=-9.5+i; m.cyl((x,0,-1.6),(x+R.uniform(-.1,.1),0,.75+R.uniform(-.15,.2)),.11,.1,W2,n=6,smooth=False)
for z in(-.3,.1,.45): m.cyl((-9.8,.0,z),(9.8,.0,z),.1,.1,THA2,n=6)
for i in range(16): m.ball((-9+i*1.2,.7+R.uniform(-.2,.2),-.15),(.6,.5,.4),ST2,u=7,v=5,smooth=False,jit=.08)
fin(m,'weir',.8)
m=Mesh()  # 圳頭水門
for s in(-1,1): m.box((s*1.1,0,.6),(.4,.5,2.2),ST,bev=.05); 
m.box((0,0,1.85),(2.9,.6,.3),ST); m.box((0,.02,.75),(1.8,.14,1.2),W1); m.cyl((0,0,1.4),(0,0,2.7),.07,.07,W2,n=6); m.box((0,0,2.65),(.8,.09,.09),W2); fin(m,'sluice')
# 市集攤、焙茶、菁礐、腦灶、水牛、小廟、石碑等
for nm,c_,f_ in(('stall_a','#4a6d93',['#d98a3a','#7fa34a','#c9563a']),('stall_b','#c9a552',['#e8e0c8','#a4683a','#d9b25a'])):
    m=Mesh()
    for a in(-1,1):
        for b in(-1,1): m.cyl((a*1.25,b*.8,0),(a*1.25,b*.8,2.05+(.3 if b>0 else 0)),.05,.045,W2,n=6)
    vs=[];fs=[]
    for i in range(9):
        x=-1.5+3*i/8
        for j in range(4): vs.append((x,-1.1+2.2*j/3,2.08+.1*j+.05*math.sin(i*pi)-.1*math.sin(j/3*pi)*(1+.0*i)))
    for i in range(8):
        for j in range(3): fs.append([i*4+j,(i+1)*4+j,(i+1)*4+j+1,i*4+j+1]); fs.append([i*4+j+1,(i+1)*4+j+1,(i+1)*4+j,i*4+j])
    m.add(vs,fs,c_,smooth=True,jit=.03); m.box((0,-.1,.75),(2.5,1,.08),W3); m.box((0,-.1,.4),(2.3,.8,.62),W1)
    if nm=='stall_a':   # 菜攤：番薯、芥菜、白蘿蔔、桂竹筍、柑
        for i in range(3): basket(m,-.85+i*.62,-.28,.88,None,.79)
        for i in range(9): a=i*2.4; r=.055*i**.5*1.2; m.ball((-.85+math.cos(a)*r,-.28+math.sin(a)*r,1.03+.02*(i%3)),(.10,.050,.048),'#8e4a45' if i%3 else '#9d5a4c',u=7,v=5,rot=(0,.1*(i%3-1),a*1.3),jit=.06)
        for i in range(8): a=i*2.4; r=.06*i**.5*1.2; m.ball((-.23+math.cos(a)*r,-.28+math.sin(a)*r,1.05+.02*(i%2)),.066,['#e08a2e','#d9992f','#cf7a26'][i%3],u=8,v=6,jit=.04)
        for i in range(6):
            a=i*2.4; r=.05*i**.5; x,y=.39+math.cos(a)*r,-.28+math.sin(a)*r; m.cyl((x,y,.92),(x+math.cos(a)*.10,y+math.sin(a)*.10,1.30),.034,.008,'#7d6a3e' if i%2 else '#8f7a48',n=6)      # 桂竹筍
        for i in range(5):    # 白蘿蔔帶葉，橫放
            y=-.52+i*.115; m.cyl((.78,y,.835),(1.10,y+.01,.835),.050,.018,'#eee9d8',n=8)
            for q in(-1,0,1): m.tube([(.78,y,.84),(.66,y+q*.03,.90),(.56,y+q*.07,.86)],.014,'#5f8a3c',n=4)
        for i in range(6):    # 芥菜
            x=-1.02+i*.21; y=.17
            for q in range(6): t=q*1.05+i; m.ball((x+math.cos(t)*.055,y+math.sin(t)*.05,.87+.012*q),(.075,.030,.095),['#5b8b3a','#6f9c45','#4d7a34'][(q+i)%3],u=6,v=4,rot=(.35*math.sin(t),.35*math.cos(t),t),jit=.06)
            m.ball((x,y,.82),(.05,.05,.04),'#dfe3c0',u=6,v=4)
        m.cyl((.95,.30,2.0),(.95,.30,1.55),.006,.006,'#8a7a5a',n=3); m.cyl((.62,.30,1.60),(1.32,.30,1.52),.012,.009,'#6f5238',n=5); m.cyl((.70,.30,1.58),(.70,.30,1.34),.004,.004,'#8a7a5a',n=3); m.lathe((.70,.30,1.30),[(0,0),(.12,.03),(.11,.03),(0,.012)],'#a8874a',n=10); m.lathe((1.16,.30,1.38),[(0,0),(.03,.02),(.022,.08),(0,.09)],'#4a4744',n=6); m.cyl((1.16,.30,1.54),(1.16,.30,1.46),.004,.004,'#8a7a5a',n=3)   # 桿秤
    else:               # 布與茶
        for i,(c1,dx) in enumerate((('#2f5487',0),('#24406b',.20),('#e6dcc4',.40),('#7c3b33',.60),('#4877ab',.10),('#c9b48a',.30),('#2d3c52',.50))):
            z=.86 if i<4 else 1.015; x=-1.02+dx; m.cyl((x,-.52,z),(x,.18,z),.092,.092,c1,n=12); m.cyl((x,-.525,z),(x,-.519,z),.03,.03,'#a5845c',n=8)
        m.box((-.18,-.30,.80),(.36,.55,.012),'#2f5487',bev=0,jit=0)
        for i in range(2): basket(m,.32+i*.58,-.24,1.0,None,.79); m.lathe((.32+i*.58,-.24,.79),[(.27,.20),(.20,.27),(.08,.31),(0,.32)],['#3d4a30','#5a4a34'][i],n=12,jit=.10)
        for i in range(4): m.box((.18+i*.24,.20,.86),(.15,.11,.15),'#d8c9a0' if i%2 else '#cdb98c',bev=.02,jit=.02); m.box((.18+i*.24,.143,.87),(.08,.004,.09),'#b23a28',bev=0,jit=0)    # 紙包茶
    basket(m,1.7,-.6,1.2,f_[0]); jar(m,-1.7,-.3); fin(m,nm,.9)
m=Mesh() # 晒茶笳藶
for a in(-1,1):
    for b in(-1,1): m.cyl((a*1.5,b*.6,0),(a*1.5,b*.6,.8),.05,.05,W2,n=5)
for s in(-1,1): m.cyl((-1.7,s*.6,.8),(1.7,s*.6,.8),.045,.045,W2,n=5)
for x in(-1.0,1.0): m.lathe((x,0,.86),[(0,.0),(.82,.0),(.88,.1),(.82,.1),(.78,.04)],None,n=20,lay=arch.WEAVE,jit=0); m.lathe((x,0,.9),[(.76,0),(.4,.05),(0,.07)],'#56703a',n=14,jit=.15)
fin(m,'tray',.7)
m=Mesh() # 菁礐
m.lathe((0,0,0),[(1.75,-.3),(1.75,.75),(1.62,.8),(1.42,.75),(1.42,.42)],ST,n=20,smooth=False,jit=.12); m.lathe((0,0,.5),[(1.43,0),(.8,.0),(0,.0)],'#23456f',n=18,jit=.02)
m.lathe((2.75,.5,0),[(1.05,-.3),(1.05,.6),(.95,.64),(.82,.6),(.82,.35)],ST2,n=16,smooth=False,jit=.12); m.lathe((2.75,.5,.4),[(.83,0),(0,0)],'#315f93',n=14,jit=.02); m.cyl((-1.2,-.4,.55),(1.4,.6,1.35),.05,.05,W2,n=6); jar(m,-2.2,.6,1.1,0,'#3c5674'); jar(m,-2.3,-.3,.9); fin(m,'vat',.9)
m=Mesh() # 晾菁染布架
for x in(-2.6,0,2.6): m.cyl((x,0,0),(x,0,3),.07,.06,W2,n=6)
m.cyl((-2.9,0,2.9),(2.9,0,2.9),.05,.05,W1,n=6)
for i,c_ in enumerate(['#2f5487','#4877ab','#86a9cc','#24406b']):
    x=-1.95+i*1.3; A_,B_=10,9; L_=[2.18,2.02,2.24,2.10][i%4]
    P=[(x-.5+a/A_*1.0+.018*math.sin(b*1.3+a),(.03+.10*b/B_)*math.sin(a*1.15+i*2+b*.35)+.03*math.sin(a*2.6+i),2.93-L_*(b/B_)*(1+.012*math.sin(a*1.1+i))) for a in range(A_+1) for b in range(B_+1)]
    for s_ in(1,-1):
        fs=[[a*(B_+1)+b,a*(B_+1)+b+1,(a+1)*(B_+1)+b+1,(a+1)*(B_+1)+b][::s_] for a in range(A_) for b in range(B_)]; n0=len(m.c); m.add([(p[0],p[1]-.004*s_,p[2]) for p in P],fs,c_,smooth=True,jit=0)
        for q in range(n0,len(m.c)):   # 上淺下深，帶一點染缸留下的雲紋
            b=(q-n0)%B_; a=(q-n0)//B_; g=1.10-.22*b/B_+.05*math.sin(a*1.7+b*2.3+i); m.c[q]=[(*[v*g for v in c[:3]],1) for c in m.c[q]]
m.ao(.7,.5,10); m.obj('dyecloth')
m=Mesh() # 腦灶
m.box((0,0,.55),(3.,1.7,1.1),'#a7825a',bev=.12,grad=.1); m.box((-.8,-.86,.4),(.55,.1,.5),'#2b211c',bev=0); m.box((.8,-.86,.4),(.55,.1,.5),'#2b211c',bev=0); m.box((.8,-.9,.25),(.4,.1,.15),'#e07a30',bev=0)
for x in(-.8,.8): m.lathe((x,0,1.1),[(.52,0),(.56,.3),(.45,.9),(.3,1.),(0,1.)],W1,n=12,jit=.1); m.lathe((x,0,2.0),[(.32,0),(.34,.3),(0,.42)],'#8c5b3a',n=10)
for i in range(6): m.cyl((1.9+R.uniform(0,.5),-.5+i*.25,.15+.2*(i%2)),(2.9,-.4+i*.25,.15+.2*(i%2)),.12,.12,W3,n=6)
fin(m,'still')
m=Mesh() # 地名石碑
m.box((0,0,.12),(1.05,.6,.3),ST2,bev=.06); m.box((0,0,.95),(.72,.24,1.45),ST,bev=.07,taper=.88,grad=.08); m.box((0,-.125,1.),(.44,.02,1.02),'#6f6b60',bev=0); 
for i in range(3): m.box((0,-.14,1.32-i*.32),(.2,.02,.2),'#e8d9a8',bev=0,rot=(0,.0,.0))
for i in range(5): m.ball((R.uniform(-.6,.6),-.3+R.uniform(-.1,.1),.05),(.18,.14,.12),'#7f9a55',u=6,v=4)
fin(m,'stele',.6)
m=Mesh() # 柴火營火
for i in range(8): a=i*pi/4; m.ball((math.cos(a)*.55,math.sin(a)*.55,.07),(.16,.14,.12),ST2,u=6,v=4,smooth=False)
for i in range(4): a=i*pi/4; m.cyl((math.cos(a)*.42,math.sin(a)*.42,.08),(-math.cos(a)*.12,-math.sin(a)*.12,.4),.06,.05,'#4a3426',n=5)
fin(m,'camp',.5)
m=Mesh() # 茶亭
for a in(-1,1):
    for b in(-1,1): m.cyl((a*1.7,b*1.4,0),(a*1.7,b*1.4,2.5),.09,.08,W2,n=7)
    m.box((a*1.45,0,.42),(.42,2.5,.08),W3); m.box((a*1.45,-1,.2),(.3,.1,.4),W2,bev=0); m.box((a*1.45,1,.2),(.3,.1,.4),W2,bev=0)
m.box((0,0,.03),(3.9,3.3,.12),ST2); roof(m,3.6,3,2.5,1.3,'thatch',0,0,.5,.2); jar(m,0,.4,1.1,.08); lantern(m,0,-1.5,2.15,.8); fin(m,'pavilion',1.2)
m=Mesh() # 籬笆
for i in range(8): x=-1.4+i*.4; m.cyl((x,0,-.2),(x+R.uniform(-.05,.05),0,.95+R.uniform(-.1,.12)),.035,.03,THA2,n=5)
for z in(.35,.75): m.cyl((-1.55,.03,z),(1.55,.03,z),.028,.028,W1,n=5)
fin(m,'fence',.4)
m=Mesh() # 草垛
m.lathe((0,0,0),[(1.1,-.1),(1.25,.5),(1.05,1.3),(.55,2.1),(.12,2.6),(0,2.65)],THA,n=16,smooth=False,jit=.14); m.cyl((0,0,2.4),(0,0,3.1),.05,.04,W2,n=5); fin(m,'hay')
m=Mesh() # 渡口路標
m.cyl((0,0,-.2),(0,0,2.3),.09,.08,W2,n=7,smooth=False); m.box((.35,-.06,1.95),(1.15,.08,.34),W3); m.box((-.3,-.06,1.5),(1.05,.08,.32),W3,rot=(0,.05,0)); fin(m,'sign',.5)
Mesh=PlainMesh
# 岩石：砂岩塊，用隨機切面磨出稜面，上覆苔、下沾土，層理橫走
RR=random.Random(11)
for k in range(3):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3 if k<0 else 2,radius=1); PL=[]
    for i in range([11,9,12][k]):
        z=1-2*(i+.5)/[11,9,12][k]; a=i*2.399+RR.uniform(-.5,.5)+k; r=math.sqrt(1-z*z); PL.append((Vector((math.cos(a)*r,math.sin(a)*r,z)),RR.uniform(.62,.90)))
    for v in b.verts:
        d=v.co.normalized(); ts=[p[1]/max(.12,d.dot(p[0])) for p in PL if d.dot(p[0])>.12]; w=[math.exp(-t*9) for t in ts]; r=min(1.15,sum(a*c for a,c in zip(ts,w))/sum(w)); v.co=d*r*(1+.07*noise.noise(d*3.1+Vector((k*5,1,2)))); v.co.x*=[1.05,1.25,.9][k]; v.co.y*=[.95,.9,.85][k]; v.co.z*=[.74,.52,1.12][k]
    def rc(p,k=k):
        m_=noise.noise(p*2.3+Vector((k*9,4,1))); st=.5+.5*math.sin(p.z*17+m_*3); base=[(.60,.57,.50),(.56,.55,.51),(.62,.57,.47)][k]; mo=(.45,.53,.30); t=max(0,min(1,(p.z-.22+m_*.35)*3.2)); lo=max(0,min(1,(-.02-p.z)*3)); c=[(q*(.92+.12*st))*(1-t*.8)+m*t*.8 for q,m in zip(base,mo)]; c=[a*(1-lo*.5)+d*lo*.5 for a,d in zip(c,(.42,.35,.26))]; return '#%02x%02x%02x'%tuple(int(max(0,min(1,x))*255) for x in c)
    m=Mesh(); m.bm(b,rc,jit=.03,smooth=True); m.ao(1,.6,14,True); m.obj(f'rock{k}')
# 石板古道的踏石
AM=arch.Mesh
for k in range(2):
    m=AM(); q=[(-.70,-.26),(-.30,-.31),(.22,-.27),(.68,-.29),(.72,.18),(.35,.28),(-.15,.25),(-.66,.29)]; q=[(x+RR.uniform(-.05,.05),y+RR.uniform(-.035,.035)) for x,y in q]; n=len(q); tz=.075; vs=[(x,y,-.16) for x,y in q]+[(x,y,tz-.02) for x,y in q]+[(x*.95,y*.90,tz+RR.uniform(-.008,.008)) for x,y in q]
    m.add(vs,[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,2*n+(i+1)%n,2*n+i] for i in range(n)]+[[2*n+i for i in range(n)]],['#a39c8a','#938d7e'][k],lay=arch.PLAIN,jit=.05); m.ao(.4,.5,10,False); m.obj(f'slab{k}')
# 壺穴岩盤與瀑布岩階
import rockbed
for k in range(2): rockbed.pothole(PlainMesh,k).obj(f'pothole{k}')
rockbed.fall(PlainMesh).obj('fall')
# ---- 植物：葉片卡
def cards(m,centers,cen,size,cell,col,n,sq=1.,flat=0.):
    ux,uy=[(0,.5),(.5,.5),(0,0),(.5,0)][cell]
    for i in range(n):
        c,r=centers[i%len(centers)]; d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)*sq)).normalized(); p=Vector(c)+Vector((d.x*r[0],d.y*r[1],d.z*r[2]))*R.uniform(.72,1.02)
        nm=((p-Vector(cen)).normalized()*.65+d*.35).normalized(); q=(d*.6+Vector((R.gauss(0,.5),R.gauss(0,.5),R.gauss(0,.5)))).normalized().to_track_quat('Z','Y'); a=R.uniform(0,2*pi); s=size*R.uniform(.8,1.2)
        X_=q@Vector((math.cos(a),math.sin(a),0))*s; Y_=q@Vector((-math.sin(a),math.cos(a),0))*s; vs=[p-X_-Y_,p+X_-Y_,p+X_+Y_,p-X_+Y_]; uv=[(ux+.01,uy+.01),(ux+.49,uy+.01),(ux+.49,uy+.49),(ux+.01,uy+.49)]
        zmin=min(c_[2]-r_[2] for c_,r_ in centers); zmax=max(c_[2]+r_[2] for c_,r_ in centers); k=(p.z-zmin)/(zmax-zmin); g=.5+.62*k+.10*d.z; cl=lin(R.choice(col)); nv=[(nm*.8+((v-Vector(cen)).normalized())*.4).normalized() for v in vs]
        o=len(m.v); m.v+=vs; m.f.append([o,o+1,o+2,o+3]); m.c.append([(*[x*g for x in cl],1)]*4); m.sm.append(True); m.uv.append(uv); m.n.append(nv)
def tree(name,trunk,centers,cen,size,cell,col,n,nl,sq=1.):
    trunk.ao(1.5,.5,8); trunk.obj(name+'_trunk')
    m=Mesh(); cards(m,centers,cen,size,cell,col,n,sq); m.obj(name+'_leaf',uv=True,mat='leaf')
    m=Mesh(); cards(m,centers,cen,size*(n/nl)**.42,cell,col,nl,sq); m.obj(name+'_leafL',uv=True,mat='leaf')
BK='#7d6a52'
from mathutils import noise as _N
def bark(m,pts,rad,col,n=10,rings=8,root=0.,lobes=5,tw=.6,seed=0.):
    # 沿曲線放樣的樹幹：底部外張成板根，表面有縱向溝紋
    P=[Vector(p) for p in pts]; K=len(P)-1; vs=[]; fs=[]
    def at(u):
        x=min(u*K,K-1e-6); i=int(x); f=x-i; a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,K)]
        return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3), rad[i]+(rad[i+1]-rad[i])*f
    for r in range(rings+1):
        u=(r/rings)**(1.15 if root else 1.); p,q=at(u); p2,_=at(min(u+.02,1)); p1,_=at(max(u-.02,0)); d=(p2-p1).normalized(); o=Vector((0,0,1)).rotation_difference(d); fl=root*min(1,max(0,1-(p.z+.1)/1.5))**2.4
        for a in range(n):
            t=2*pi*a/n; k=1+.055*math.sin(t*3+seed+u*tw*5)+.05*_N.noise(Vector((math.cos(t)*1.7+seed,math.sin(t)*1.7,u*5)))+fl*(.55+.9*max(0,math.cos(t*lobes/2+seed))**2)
            vs.append((p+o@Vector((q*k*math.cos(t),q*k*math.sin(t),0)))[:])
    for r in range(rings):
        for a in range(n): fs.append([r*n+a,r*n+(a+1)%n,(r+1)*n+(a+1)%n,(r+1)*n+a])
    fs.append([rings*n+a for a in range(n)]); m.add(vs,fs,col,smooth=True)
t=Mesh(); bark(t,[(0,0,-1.5),(0,0,-.1),(.05,0,1.1),(-.1,.1,2.4),(.1,0,3.7)],[.40,.37,.33,.29,.20],BK,n=11,rings=10,root=.8,lobes=5); t.tube([(0,0,2.2),(1.0,.3,3.4),(1.9,.5,4.4)],[.2,.15,.08],BK,n=6); t.tube([(0,0,2.),(-.9,-.5,3.3),(-1.7,-.6,4.3)],[.2,.14,.08],BK,n=6); t.tube([(0,0,2.6),(.1,-1.,3.9),(.2,-1.6,4.9)],[.17,.12,.07],BK,n=6)
tree('camphor',t,[((0,0,5.6),(1.9,1.9,1.35)),((1.9,.5,4.8),(1.45,1.4,.95)),((-1.8,-.6,4.7),(1.5,1.45,.95)),((.3,-1.7,5.),(1.35,1.3,.9)),((-.4,1.6,5.1),(1.5,1.3,1.)),((.3,.2,6.7),(1.15,1.15,.8))],(0,0,4.),.62,0,['#7f9e45','#8fae4e','#6f9040','#a3b659'],230,42)
t=Mesh(); bark(t,[(0,0,-1.3),(.05,0,.1),(.15,.05,1.5),(-.1,.1,3.),(.25,0,4.8)],[.22,.20,.18,.15,.09],'#8a8170',n=8,rings=9,root=.6,lobes=4,seed=2.); t.tube([(0,0,2.4),(-.9,.2,3.9),(-1.2,.3,5.0)],[.12,.09,.05],'#8a8170',n=5); t.tube([(0,.1,2.9),(.9,-.4,4.4)],[.11,.05],'#8a8170',n=5)
tree('jiangmou',t,[((.2,0,5.7),(1.3,1.3,.9)),((-1.2,.3,5.),(1.1,1.05,.75)),((1.1,-.5,4.8),(1.1,1.05,.75)),((.1,.9,4.9),(.95,.9,.65)),((.1,-.3,6.4),(.75,.75,.5))],(0,0,4.),.6,1,['#7a9f45','#8bb052','#699040','#9dbb60'],140,30)
# 叢生竹（綠竹、刺竹一類）：基部密集、稈梢往外彎，葉簇沿稈掛著往下垂
def bamboo_clump():
    RB=random.Random(31); t=Mesh(); culm=[]
    for i in range(12):
        a=i*2.4+RB.uniform(-.25,.25); r=.10+.13*i**.5; x,y=math.cos(a)*r,math.sin(a)*r; L=RB.uniform(5.6,8.2)*(1-.018*i); ln=RB.uniform(1.2,2.3)*(.62+.05*i); dr=RB.uniform(.35,.95)
        P=[Vector((x+math.cos(a)*ln*(k/7)**2.3,y+math.sin(a)*ln*(k/7)**2.3,-.3+L*(k/7)-dr*(k/7)**5)) for k in range(8)]
        t.tube([q[:] for q in P],[.072,.072,.070,.066,.058,.046,.030,.012],RB.choice(['#8fa24c','#7d9143','#a9ad5e','#9aa653']),n=5); culm.append((a,L,P))
    t.ao(1.5,.5,8); t.obj('bamboo_trunk')
    def spray(m,q,az,w,h,lean,out):   # 上緣掛在稈上，往外斜、往下垂；法線朝外上方，整串受光才柔和
        ux,uy=0,0; X_=Vector((-math.sin(az),math.cos(az),0)); O=Vector((math.cos(az),math.sin(az),0)); D=(Vector((0,0,-1))+O*lean).normalized(); q=q+O*.02
        vs=[q-X_*w+D*h,q+X_*w+D*h,q+X_*w-D*h*.16,q-X_*w-D*h*.16]; uv=[(ux+.01,uy+.01),(ux+.49,uy+.01),(ux+.49,uy+.49),(ux+.01,uy+.49)]
        cl=lin(RB.choice(['#8fa94a','#a3b957','#7b9643','#b1bf62'])); up=Vector((0,0,1)); ce=Vector((q.x,q.y,0))*.25+Vector((0,0,2.6)); o=len(m.v); m.v+=vs; m.f.append([o,o+1,o+2,o+3]); k=min(1,max(0,(q.z-1.5)/6.)); m.c.append([(*[x*g for x in cl],1) for g in(.62+.52*k,.62+.52*k,.86+.44*k,.86+.44*k)]); m.sm.append(True); m.uv.append(uv); m.n.append([((v-ce).normalized()*.7+up*.45+out*.3).normalized() for v in vs])
    def at(P,u): f=u*7; i=min(6,int(f)); return P[i].lerp(P[i+1],f-i)
    m=Mesh()
    for a,L,P in culm:
        O=Vector((math.cos(a),math.sin(a),0))
        for j in range(12):
            q=j/11; u=.43+.57*q**.85; w=.56*math.sin(math.pi*min(1,.20+.60*q))+.17; spray(m,at(P,u)+Vector((0,0,.10*q)),a+RB.uniform(-1.9,1.9) if j%3 else a+RB.uniform(-.7,.7),w,w*RB.uniform(1.25,1.7),RB.uniform(.35,.75)+.55*q,O)
    m.obj('bamboo_leaf',uv=True,mat='leaf')
    m=Mesh(); order=[(i,u,w) for u,w in((.72,.92),(.96,.74),(.54,.78)) for i in range(12)]
    for i,u,w in order: a,L,P=culm[i]; spray(m,at(P,u),a+(0 if u>.6 else 1.5)+RB.uniform(-.5,.5),w,w*1.55,.40,Vector((math.cos(a),math.sin(a),0)))
    m.obj('bamboo_leafL',uv=True,mat='leaf')
bamboo_clump()
# 筆筒樹：單幹、橢圓形葉痕螺旋排列、基部一圈黑褐色氣根；葉三回羽狀，長三、四公尺，頂端有金褐色的捲葉
TH=3.7
def fernbole(m,n=10,rings=11):
    vs=[];fs=[];cs=[]; dk,md,lt,rt=[lin(c) for c in('#4c3b2c','#5b4a38','#b3a283','#2c211a')]; cx=lambda z:.10*math.sin(z*.9)-.02*z; rd=lambda z:.120+.17*(max(0,1-(z+.1)/1.15) if z>-.1 else 1)**1.6+.03*max(0,(z-TH+.35)/.35)
    for r in range(rings+1):
        z=-1.2+(TH+1.2)*r/rings; base=max(0,1-(z+.1)/1.15) if z>-.1 else 1; q=rd(z)
        for a in range(n): t=2*pi*a/n; k=1+.10*base*math.sin(a*2.6+r*1.9); vs.append((cx(z)+q*k*math.cos(t),q*k*math.sin(t),z))
    for r in range(rings):
        for a in range(n):
            fs.append([r*n+a,r*n+(a+1)%n,(r+1)*n+(a+1)%n,(r+1)*n+a]); z=-1.2+(TH+1.2)*(r+.5)/rings; k=min(1,max(0,(z-.25)/.7)); cs.append([rt[i]*(1-k)+md[i]*k for i in range(3)])
    o=len(m.v); m.v+=[Vector(v) for v in vs]
    for f,c in zip(fs,cs): m.f.append([o+x for x in f]); m.c.append([(*c,1)]*4); m.sm.append(True); m.uv.append([(0,0)]*4); m.n.append(None)
    # 葉痕：直立的橢圓，淺色外圈、深色芯，隔行錯開
    z=.62; row=0
    while z<TH-.16:
        q=rd(z)+.006; m_=6; hh=.088; ww=q*math.sin(pi/m_)*.80; fd=min(1,(z-.45)/.5)
        for i in range(m_):
            t=2*pi*(i+.5*(row%2))/m_+z*.10; O=Vector((math.cos(t),math.sin(t),0)); X_=Vector((-O.y,O.x,0)); c=Vector((cx(z),0,z))+O*q
            for sc,off,cl in((1.,0,[lt[k]*(.62+.38*fd) for k in range(3)]),(.52,.005,dk)):
                P=[c+O*(off-.20*ww*sc*abs(math.cos(b_))*.9)+X_*(ww*sc*math.cos(b_))+Vector((0,0,hh*sc*math.sin(b_))) for b_ in[2*pi*j/(8 if sc>.9 else 6) for j in range(8 if sc>.9 else 6)]]; o=len(m.v); m.v+=P; m.f.append(list(range(o,o+len(P)))); m.c.append([(*[x*R.uniform(.94,1.06) for x in cl],1)]*len(P)); m.sm.append(False); m.uv.append([(0,0)]*len(P)); m.n.append(None)
        z+=hh*1.72; row+=1
def crozier(m,a,h=.75):   # 捲葉
    d=Vector((math.cos(a),math.sin(a),0)); P=[]; b=Vector((.10*math.sin(TH*.9)-.02*TH,0,TH-.08))
    for k in range(5): P.append(b+d*(.10+.16*(k/4)**2)+Vector((0,0,h*k/4)))
    c0=P[-1]+d*.13
    for k in range(1,11): r=.13*(1-k/13); t=pi-k*.72; P.append(c0+d*(r*math.cos(t))+Vector((0,0,r*math.sin(t))))
    m.tube([tuple(p) for p in P],[.030]*3+[.028,.026]+[.024-.0012*k for k in range(10)],'#8f7644',n=5)
t=Mesh(); fernbole(t); [crozier(t,a,h) for a,h in((.6,.42),(3.4,.58))]
def fronds(m,n,L,z,col,cell=3,droop=1.,e0=(.45,.85),wd=.30,seg=6,cx=0.,seed=0.):
    ux,uy=.5,0
    for i in range(n):
        a=i*2.39996+seed+R.uniform(-.10,.10); e=e0[0]+(e0[1]-e0[0])*((i*.618)%1); L_=L*R.uniform(.88,1.06); d=Vector((math.cos(a),math.sin(a),0)); tw=R.uniform(-.25,.25); sd=(Vector((-d.y,d.x,0))+Vector((0,0,tw)))*wd*L_; cl=lin(R.choice(col)); o=len(m.v); dr=droop*(.62+.42*(1-(e-e0[0])/(e0[1]-e0[0]+1e-6)))
        for k in range(seg+1):
            u=k/seg; p=Vector((cx,0,z))+d*(L_*(u*.98-.10*u*u))+Vector((0,0,L_*(e*u-dr*u**2.1))); vd=Vector((0,0,.10*L_*(.5+.9*u))); m.v+=[p-sd-vd,p,p+sd-vd]
        for k in range(seg):
            for j in(0,1):
                f=[o+k*3+j,o+(k+1)*3+j,o+(k+1)*3+j+1,o+k*3+j+1]; u0,u1=k/seg,(k+1)/seg; v0,v1=j/2,(j+1)/2
                m.f.append(f); g=.66+.46*u0+.10*(e-.5); m.c.append([(*[x*g for x in cl],1)]*4); m.sm.append(True); m.uv.append([(ux+.004+.492*u0,uy+.01+.48*v0),(ux+.004+.492*u1,uy+.01+.48*v0),(ux+.004+.492*u1,uy+.01+.48*v1),(ux+.004+.492*u0,uy+.01+.48*v1)]); sN=Vector((-d.y,d.x,0))*(-.30 if j==0 else .30); nn=(Vector((0,0,1))+d*.6*u0+sN).normalized(); m.n.append([nn]*4)
CXF=.10*math.sin(TH*.9)-.02*TH
t.ao(1,.35,8); t.obj('fern_trunk'); m=Mesh(); fronds(m,15,2.9,TH-.02,['#6f9a45','#82a94f','#5e8a3e','#76a049'],cx=CXF,e0=(.42,1.05),droop=.86); m.obj('fern_leaf',uv=True,mat='leaf'); m=Mesh(); fronds(m,8,2.9,TH-.02,['#76a049','#668f42'],cx=CXF,seg=4,wd=.34,e0=(.42,1.05),droop=.86); m.obj('fern_leafL',uv=True,mat='leaf')
m=Mesh(); fronds(m,9,1.0,.08,['#7fa24e','#6a9142','#8aae58'],droop=.85,e0=(.55,1.0),wd=.27,seg=4); m.obj('fernlow',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.42),(.5,.42,.32))],(0,0,.0),.3,0,['#4f7f3a','#5d8d42','#447236'],16,1); m.obj('tea',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.4),(.35,.35,.38))],(0,0,-.1),.3,0,['#5f8f5c','#4f8260','#74a066'],12,1); m.obj('indigo',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.5),(.85,.8,.5)),((.7,.3,.4),(.5,.5,.35))],(0,0,-.2),.4,0,['#7a9a48','#8aa84f','#688a42'],34,1); m.obj('bush',uv=True,mat='leaf')
# 大榕樹
t=Mesh(); B2='#857562'; RB=random.Random(31)
# 主幹是許多氣根落地後癒合成的：外圈一束束的根幹，根腳張開成板根
bark(t,[(0,0,-.6),(0,0,.2),(.05,0,1.4),(0,.05,2.7),(.1,0,3.7)],[.98,.92,.72,.74,.60],B2,n=26,rings=14,root=.55,lobes=9,tw=.35,seed=1.3)
for i in range(11):
    a=i*2*pi/11+RB.uniform(-.15,.15); r=RB.uniform(1.25,1.75); q=RB.uniform(.13,.24)
    bark(t,[(math.cos(a)*r*1.25,math.sin(a)*r*1.25,-.6),(math.cos(a)*r*.92,math.sin(a)*r*.92,.15),(math.cos(a+.12)*.78,math.sin(a+.12)*.78,1.25),(math.cos(a+.22)*.62,math.sin(a+.22)*.62,2.7),(math.cos(a+.3)*.70,math.sin(a+.3)*.70,3.6)],[q*1.3,q*1.25,q,q*.9,q*.7],B2,n=8,rings=9,root=.35,lobes=4,seed=i*1.7)
for i in range(8):
    a=i*pi/4+RB.uniform(-.12,.12); L=RB.uniform(3.2,3.9); z=RB.uniform(3.0,3.5); q=RB.uniform(.27,.36)
    bark(t,[(math.cos(a)*.2,math.sin(a)*.2,z-.5),(math.cos(a)*1.0,math.sin(a)*1.0,z+.75),(math.cos(a+.1)*2.2,math.sin(a+.1)*2.2,z+1.9),(math.cos(a+.16)*L,math.sin(a+.16)*L,z+2.9)],[q*1.2,q,q*.68,q*.28],B2,n=8,rings=8,seed=i*.9)
    if i%2==0:   # 落地成柱的氣根
        R0=RB.uniform(2.0,2.6); x,y=math.cos(a+.1)*R0,math.sin(a+.1)*R0; bark(t,[(x*1.04,y*1.04,-.4),(x*1.01,y,.3),(x,y*1.02,2.4),(x*.98,y*.98,z+1.75)],[.12,.085,.07,.08],B2,n=6,rings=7,root=.9,lobes=3,seed=i)
for i in range(46):   # 垂掛的細氣根，成束
    a=RB.uniform(0,6.28); r=RB.uniform(1.3,3.7); x,y=math.cos(a)*r,math.sin(a)*r; z1=RB.uniform(1.5,3.9); 
    for k in range(3): dx,dy=RB.uniform(-.10,.10),RB.uniform(-.10,.10); t.tube([(x+dx,y+dy,5.5),(x+dx*1.2+.05,y+dy*1.2,(5.5+z1)/2),(x+dx*.6,y+dy*.6,z1+RB.uniform(-.3,.5))],[.018,.014,.005],B2,n=3)
tree('banyan',t,[((math.cos(a)*3.3,math.sin(a)*3.3,6.4+.5*math.sin(a*3)),(2.1,2.1,1.3)) for a in [i*pi/4 for i in range(8)]]+[((0,0,7.6),(2.8,2.8,1.5))],(0,0,4.8),.72,0,['#5f8a3c','#6f9a45','#547d38','#84a850'],420,120)
# 香蕉
# 北蕉：葉鞘疊成的假莖、長槳形葉先挺後垂、葉緣被風撕開；一主莖帶兩株吸芽
def banana(lo):
    RC=random.Random(77); m=Mesh(); K=6 if lo else 11
    def bleaf(P0,az,L,w0,rise,droop,col,dead=False):
        d=Vector((math.cos(az),math.sin(az),0)); s=Vector((-d.y,d.x,0)); C=[]; hx=0; hz=0
        for k in range(K):
            u=k/(K-1); th=rise-(rise+droop)*u**1.35; C.append(P0+d*hx+Vector((0,0,hz))); hx+=L/(K-1)*math.cos(th); hz+=L/(K-1)*math.sin(th)
        def wd(u): return w0*(0 if u<.10 else math.sin(math.pi*min(1,((u-.10)/.90)**.62*.93+.05)))
        m.tube([c[:] for c in C],[.034*(1-.85*k/(K-1))+.004 for k in range(K)],'#7a5a38' if dead else '#b9c878',n=3 if lo else 4)
        for sd in(1,-1):
            vs=[];fs=[]; dj=0
            for k in range(1,K-1):
                u0,u1=k/(K-1),(k+1)/(K-1)
                if RC.random()<.42: dj=RC.uniform(0,.16)     # 撕口：這一段比前一段垂得多
                f=-.10+dj+(.55 if dead else 0); e=lambda u,c,q: c+s*sd*wd(u)*(1-.35*f)+Vector((0,0,wd(u)*(.30-1.5*max(0,f)-.45*q)))
                o=len(vs); vs+=[C[k][:],C[k+1][:],(C[k+1].lerp(e(u1,C[k+1],0),.55)+Vector((0,0,.02)))[:],(C[k].lerp(e(u0,C[k],0),.55)+Vector((0,0,.02)))[:],e(u1,C[k+1],1)[:],(e(u0,C[k],1)-d*.012)[:]]
                for q in([o,o+1,o+2,o+3],[o+3,o+2,o+4,o+5]): fs+=[q,q[::-1]]
            m.add(vs,fs,col,smooth=False,jit=.055)
    def bstem(x,y,h,r,n,L,w,seed,lean=(0,0)):
        P=[(x+lean[0]*t*t,y+lean[1]*t*t,-.25+(h+.25)*t) for t in(0,.12,.4,.75,1)]; m.tube(P,[r*1.22,r*1.08,r,r*.82,r*.55],lambda v:'#8d6f49' if v.z<.16*h else '#a3a660' if v.z<.62*h else '#a9bd68',n=5 if lo else 9); T=Vector(P[-1])
        for i in range(0 if lo else 3):   # 乾掉的葉鞘
            a=seed+i*2.1; b=Vector((math.cos(a),math.sin(a),0)); t=Vector((-b.y,b.x,0)); q=Vector((x,y,0))+b*r*1.03; z=h*(.22+.17*i); vs=[(q+t*.07+Vector((0,0,z)))[:],(q-t*.07+Vector((0,0,z)))[:],(q-t*.05+b*.04+Vector((0,0,z-.34)))[:],(q+t*.05+b*.05+Vector((0,0,z-.30)))[:]]; m.add(vs,[[0,1,2,3],[3,2,1,0]],'#94744a',jit=.1)
        for i in range(n):
            k=i/max(1,n-1); az=seed+i*2.4; bleaf(T-Vector((0,0,.10+.05*(n-i)*.2)),az,L*(.86+.22*RC.random()),w,1.42-.95*(1-k),.35+.62*(1-k),RC.choice(['#7fa846','#8fb552','#9cc05c'] if k>.4 else ['#6f983f','#7fa846']))
        return T
    T=bstem(0,0,2.05,.155,8,1.75,.30,.3,(.10,.04)); bstem(.46,.30,1.12,.095,5,1.05,.19,1.4,(.12,.08)); bstem(-.36,.38,.62,.065,4,.72,.13,2.6,(-.06,.06))
    bleaf(T-Vector((0,0,.30)),2.0,1.25,.20,-.55,1.05,'#a08552',True); bleaf(T-Vector((0,0,.34)),4.6,1.15,.18,-.75,.95,'#93784a',True)
    Q=[T+Vector((0,0,-.05)),T+Vector((-.20,-.22,.08)),T+Vector((-.36,-.40,-.12)),T+Vector((-.39,-.43,-.55)),T+Vector((-.39,-.43,-.95))]; m.tube([q[:] for q in Q],[.035,.034,.030,.022,.016],'#8fa458',n=5)
    for j in range(0 if lo else 4):
        z=-.20-.155*j; c0=T+Vector((-.375,-.415,z))
        for i in range(6): a=i*1.047+j*.5; o=Vector((math.cos(a),math.sin(a),0)); R0=.085-.008*j; m.tube([(c0+o*.02)[:],(c0+o*R0+Vector((0,0,.015)))[:],(c0+o*R0*1.25+Vector((0,0,.095)))[:]],[.016,.021,.009],RC.choice(['#9db552','#8aa848','#b3bf5a']),n=4)
    m.lathe((Q[-1]+Vector((0,0,-.20)))[:],[(0,0),(.045,.05),(.062,.11),(.040,.18),(.014,.22)],'#7a3048',n=7)
    m.ao(1,.4,8); m.obj('banana_L' if lo else 'banana')
for lo_ in(True,False): banana(lo_)

export('env.glb'); bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('env.blend'))
pack('env')
print('faces',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
