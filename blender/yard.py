# 庄裡、市集、渡口的生活器物。尺寸依台灣民俗文物館館藏（農具、竹器），擺法與沒有館藏的項目為推定；出處見 docs/考據.md 第三節
import math,random,numpy as np
from mathutils import Matrix,Vector
import arch as A
from arch import *
from parts import *
from houses import T_,mud,damp,tray,teabasket,pails,yoke,winnower,dou,cup,pot,leanto
BB='#a99a55'; ST=lambda k=.8,g=.4:damp(STONE,0,.3,k,g); RB=lambda k=.76,g=.5:damp(RUBBLE,0,.5,k,g)
def simple(m,cell=.07,drop=.10,keep=None):
    """自動簡模：同一個零件裡靠近的頂點併成一點，太小的零件整個拿掉。遠看輪廓與顏色不變"""
    o=Mesh(); P={}
    for i,p in enumerate(m.pt): P.setdefault(p,[]).append(i)
    for p,fs in P.items():
        vs=sorted({a for i in fs for a in m.f[i]}); X=np.array([m.v[a][:] for a in vs]); sz=X.max(0)-X.min(0)
        if np.sort(sz)[1]<drop*.28 and sz.max()<drop*4 or sz.max()<drop: continue
        c=np.minimum(cell,np.maximum(sz*.51,1e-3)); K={}; mp={}
        for a,x in zip(vs,X): k=tuple(np.round((x-X.min(0))/c).astype(int)); K.setdefault(k,[]).append(a); mp[a]=k
        rep={k:len(o.v)+j for j,k in enumerate(K)}; o.v+=[sum((m.v[a] for a in g),Vector())/len(g) for g in K.values()]; done=set()
        for i in fs:
            f=[rep[mp[a]] for a in m.f[i]]; ix=[j for j in range(len(f)) if f[j]!=f[j-1]]; f=[f[j] for j in ix]
            if len(set(f))<3 or len(set(f))!=len(f): continue
            key=frozenset(f); 
            if key in done: continue
            done.add(key); o.f.append(f); o.c.append([m.c[i][j] for j in ix]); o.uv.append([m.uv[i][j] for j in ix]); o.sm.append(True if m.sm[i] else False); o.n.append(None); o.pt.append(len(o.f)); o.lay.append(m.lay[i])
    return o
def out(m,name,dist=.7,lod=.07,drop=.10,st=.78,lo=None):
    """近距離模型加簡模（沒有另外給就自動簡化）"""
    m.ao(dist,st,12,True); m2=lo.ao(dist,.7,8,True) if lo else simple(m,lod,drop) if lod else None; m.obj(name)
    if m2: m2.obj(name+'_L')
def hoop(m,x,y,z,r,c='#a08c4e',h=.02): m.lathe((x,y,z),[(r+.007,0),(r+.006,h)],c,n=10,lay=BAM)      # 竹箍只要外面一圈
def bask(m,x,y,z,r=.29,h=.40,k=1.6,n=11,fill=None,fz=.8):   # 籮筐：口徑 58、高 40 公分，方底圓口
    m.lathe((x,y,z),[(r*.72,0),(r*.93,h*.45),(r,h*.93),(r*1.02,h),(r*.95,h),(r*.90,h*.7)]+([] if fill else [(r*.66,.04),(0,.04)]),None,n=n,lay=WEAVE,k=k,jit=0,hard=75)
    if fill: m.lathe((x,y,z+h*fz),[(r*.93,0),(r*.55,h*.10),(0,h*.14)],fill,n=9,jit=.05,lay=PLAIN)
def scoop(m,x,y,z,r=0,s=1.,tilt=0.):       # 畚箕：61×58×25 公分
    k=Mesh(); n=9; V=[];U=[]
    for j,(q,h) in enumerate(((0,.02),(.55,.03),(.86,.12),(1.,.25))):
        for i in range(n):
            t=math.pi*(i/(n-1)); X=math.cos(t)*.29*q; Y=math.sin(t)*.40*q-.18; hh=h*math.sin(t)**.6 if q>.5 else h*.0+.015; V.append((X,Y,hh)); U.append((X/.8*1.8,(Y+hh)/.8*1.8))
    F=[[j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i] for j in range(3) for i in range(n-1)]; k.add(V,F,None,lay=WEAVE,smooth=True,jit=0,vuv=U); k.add([(v[0]*1.02,v[1]*1.02-.002,v[2]-.012) for v in V],[f[::-1] for f in F],None,lay=WEAVE,smooth=True,jit=0,vuv=U)
    k.tube([V[27+i] for i in range(n)],.014,'#a08a52',n=4,lay=BAM); [k.tube([(a*.20,-.02,.13),(a*.13,.02,.36),(a*.02,.03,.44)],.010,'#a08a52',n=4,lay=BAM) for a in(-1,1)]; m.join(k,Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')@Matrix.Rotation(tilt,4,'X')@Matrix.Scale(s,4))
def woodpile(m=None):    # 柴堆：劈柴疊成一堵，上面壓茅草擋雨
    m=Mesh(); q=random.Random(3); logs(m,-.86,0,0,15,6,.55,.062,q=q); [m.cyl((s*.98,-.02,-.1),(s*1.0,.0,.95),.030,.026,None,n=5,lay=BEAM,cap=False) for s in(-1,1)]
    for i,(dy,a) in enumerate(((-.17,-.30),(.17,.30))): m.box((0,dy,.76),(2.05,.40,.05),'#94804f',lay=THATCH,rot=(a,.015*(i*2-1),0),bev=.015)
    logs(m,1.22,-.10,0,3,2,.5,.055,q=q); m.lathe((-1.42,-.10,0),[(.20,0),(.19,.30),(0,.31)],'#7d5f42',n=9,lay=BEAM); m.box((-1.40,-.12,.40),(.05,.17,.10),'#5a5650',rot=(.5,0,.4),bev=.01,lay=PLAIN); m.cyl((-1.40,-.10,.42),(-1.10,-.34,.72),.016,.014,WD3,n=5); return m      # 劈柴的樹頭與斧
def woodpile_lo():
    m=Mesh(); m.box((0,0,.36),(1.86,.55,.72),None,lay=BEAM,bev=0,jit=0); [m.box((0,dy,.76),(2.05,.40,.05),'#94804f',lay=THATCH,rot=(a,0,0),bev=0) for dy,a in((-.17,-.30),(.17,.30))]; [m.box((s*.99,0,.45),(.05,.05,1.),WD2,lay=BEAM,bev=0,hide='zZ') for s in(-1,1)]; m.lathe((-1.42,-.10,0),[(.20,0),(.19,.30),(0,.31)],'#7d5f42',n=6,lay=BEAM); return m
def hay():        # 稻草垛：繞著一根竹竿層層往上堆，去年冬天的稻草，已經抽掉一角
    m=Mesh(); q=random.Random(5); n=15; S=SIZE[THATCH]; m.cyl((0,0,2.3),(0,0,3.0),.040,.034,None,n=5,lay=BAM)
    for j,(z0,r0,z1,r1,ag) in enumerate(((0,1.02,.62,1.16,.75),(.56,1.24,1.16,1.12,.55),(1.08,1.22,1.66,.86,.45),(1.56,.98,2.12,.48,.35),(2.0,.60,2.56,.05,.6))):
        hue=straw(ag,j*2.3,.55); V=[];U=[];G=[];GU=[]
        for i in range(n+1):
            a=2*pi*(i%n)/n; k=1+[.03,-.04,.02,-.02,.04,-.01,.0][(i%n)%7]-(.16*max(0,math.cos(a+1.1))**4 if j<2 else 0); R0,R1=r0*k,r1*k; V+=[(math.cos(a)*R0,math.sin(a)*R0,z0+(k-1)*1.2),(math.cos(a)*(R0*.42+R1*.58)*1.03,math.sin(a)*(R0*.42+R1*.58)*1.03,(z0+z1)/2),(math.cos(a)*R1,math.sin(a)*R1,z1)]; U+=[(i/n*6,0),(i/n*6,.25),(i/n*6,.5)]
            if j: G+=[V[-3],(V[-3][0]*.90,V[-3][1]*.90,V[-3][2]+.03)]; GU+=[(i/n*6,0),(i/n*6,.1)]
        cv=paint(lambda p,h=hue:h(math.atan2(p.y,p.x)*1.3,ss(2.4,0,p.z))); m.add(V,[[i*3+a,(i+1)*3+a,(i+1)*3+a+1,i*3+a+1] for i in range(n) for a in(0,1)],cv,lay=THATCH,smooth=True,jit=0,vuv=U)
        if G: m.add(G,[[i*2+1,i*2+3,i*2+2,i*2] for i in range(n)],'#6f5d38',lay=THATCH,smooth=True,jit=0,vuv=GU)
    m.lathe((.98,-.72,0),[(.62,0),(.36,.13),(0,.20)],'#b59d64',n=9,lay=THATCH,jit=.09); m.lathe((0,0,2.50),[(.13,0),(.17,.07),(.05,.20),(0,.22)],'#94804c',n=7,lay=THATCH); return m
def plowset():       # 犁（145×92 公分）、而字耙（119×82 公分、十三齒）、牛軛
    m=Mesh(); q=random.Random(7); IR='#5a554e'
    m.tube([(-.72,0,.05),(-.50,0,.20),(-.12,0,.42),(.34,0,.50),(.74,0,.44)],[.030,.036,.040,.036,.030],WD,n=6,lay=BEAM); m.tube([(-.60,0,.02),(-.72,0,.42),(-.95,0,.78),(-1.02,0,.92)],[.036,.034,.028,.024],WD3,n=6,lay=BEAM); m.cyl((-1.02,-.13,.90),(-1.02,.13,.90),.018,.018,WD3,n=5); m.box((-.50,0,.045),(.62,.075,.07),WD2,lay=BEAM,bev=.012)
    m.add([(-.18,-.09,.02),(-.18,.09,.02),(.14,0,.0),(-.22,0,.13)],[[0,2,3],[2,1,3],[1,0,3]],IR,lay=PLAIN); m.add([(-.24,-.02,.10),(-.05,-.16,.16),(-.10,-.20,.36),(-.30,-.05,.33)],[[0,1,2,3],[3,2,1,0]],IR,lay=PLAIN); m.cyl((-.16,0,.10),(-.10,0,.46),.018,.018,WD2,n=5)
    y=.95; m.box((0,y,.20),(1.19,.075,.075),WD2,lay=BEAM,bev=.012,rot=(.0,0,0)); [m.cyl((-.54+.09*i,y,.18),(-.54+.09*i,y+.03,.0),.012,.006,IR,n=4,lay=PLAIN,cap=False) for i in range(13)]; [m.cyl((s*.30,y,.22),(s*.24,y+.12,.80),.022,.020,WD3,n=5) for s in(-1,1)]; m.cyl((-.40,y+.125,.80),(.40,y+.125,.80),.024,.024,WD3,n=6); [m.cyl((s*.46,y,.20),(s*.38,y-.46,.10),.022,.020,WD3,n=5) for s in(-1,1)]
    yoke(m,.95,.40,.52,.4); m.tube([(.62,.40,.02),(.80,.62,.02),(1.06,.60,.02),(1.10,.36,.02),(.90,.24,.03),(.72,.40,.035)],.014,'#a08a5a',n=4,lay=THATCH); return m
def jars():       # 陶甕：水缸、醃菜甕、酒甕，一把葫蘆瓢
    m=Mesh(); m.lathe((-.42,.05,0),[(.24,0),(.36,.22),(.40,.48),(.385,.62),(.42,.66),(.37,.67),(.35,.58)],'#6a4a36',n=13); m.lathe((-.42,.05,.56),[(.352,0),(0,0)],'#5f7d7a',n=11,lay=PLAIN); m.lathe((-.30,-.02,.585),[(.02,0),(.085,.02),(.10,.07),(.07,.07)],'#c2a468',n=8); m.cyl((-.24,-.08,.64),(-.08,-.26,.70),.012,.010,'#c2a468',n=4,lay=PLAIN)
    jar(m,.36,.16,1.12,0,'#7d5138',True); jar(m,.02,-.52,.82,0,'#8a5a3c'); jar(m,.62,-.34,.72,0,'#5f5a4a',True); jar(m,.98,.10,.92,0,'#7a4c36'); k=Mesh(); jar(k,0,0,.66,0,'#8a5a3c'); m.join(k,Matrix.Translation((1.02,-.62,.18))@Matrix.Rotation(1.45,4,'X')@Matrix.Rotation(.5,4,'Y')); stones(m,[(.62,-.80,.0,.08)],random.Random(2)); return m
def wares():      # 竹器：籮筐擔、畚箕、米篩，一張竹椅
    m=Mesh(); bask(m,-.55,0,0); bask(m,.30,.12,0,fill='#8e4f45'); m.box((-.12,-.42,.02),(1.51,.065,.024),'#b0964f',lay=BAM,rot=(0,0,.12),bev=.006); scoop(m,.92,-.35,0,.5); scoop(m,.98,-.30,.07,.8,.96); k=Mesh(); tray(k,0,0,0,.42,None,lean=1); m.join(k,T_(-.62,.36,0,pi)); teabasket(m,-1.05,-.20,0,.95,'#5d7a3c'); return m
def coops():      # 雞籠（徑 57、高 41 公分，有門）與雞罩
    m=Mesh(); m.lathe((0,0,0),[(.27,0),(.285,.16),(.24,.33),(.10,.41),(.085,.39)],None,n=13,lay=WEAVE,k=1.15,jit=0); m.box((0,-.275,.13),(.17,.03,.22),'#2a221b',lay=PLAIN,bev=0,hide='zY'); [m.cyl((x,-.295,.02),(x,-.29,.25),.008,.008,BB,n=4,lay=BAM,cap=False) for x in(-.075,-.025,.025,.075)]
    m.lathe((.72,-.18,0),[(.31,0),(.30,.18),(.20,.36),(.085,.42),(.075,.40)],None,n=13,lay=WEAVE,k=.95,jit=0); m.lathe((-.52,-.38,0),[(.16,0),(.19,.05),(.17,.05),(0,.03)],'#8f8a7a',n=9,lay=LIME); m.lathe((-.52,-.38,.035),[(.165,0),(0,.012)],'#cdb27a',n=8); m.tube([(-.05,.05,.40),(0,.02,.52),(.05,-.02,.40)],.010,BB,n=4,lay=BAM); return m
def dryrack():    # 曬架：竹架上五個笳藶，曬桂竹筍絲、番薯籤、蒜頭、菜乾
    m=Mesh(); q=random.Random(12)
    for x in(-1.5,0,1.5): [m.cyl((x,s*.42,-.1),(x,s*.40,.86+.13*s),.028,.025,BB,n=5,lay=BAM,cap=False) for s in(-1,1)]; m.cyl((x,-.50,.70),(x,.50,1.02),.024,.024,BB,n=5,lay=BAM)
    for y,z in((-.42,.755),(.0,.89),(.42,1.025)): m.cyl((-1.85,y,z),(1.85,y,z),.026,.024,BB,n=5,lay=BAM)
    for i,c in enumerate(('#d3bd84','#d8cdb0','#7f8a4a','#c99a5a')):
        x=-1.32+i*.88; k=Mesh(); tray(k,0,0,0,.42,c)
        for j in range(16 if i!=1 else 11):
            a=q.uniform(0,6.28); r=.33*math.sqrt(q.random()); X,Y=math.cos(a)*r,math.sin(a)*r; b=q.uniform(0,3.1)
            if i==1: k.ball((X,Y,.055),(.036,.034,.032),'#ece3cd',u=5,v=3)
            else: d=Vector((math.cos(b),math.sin(b),0))*(.075 if i!=2 else .055); w=Vector((-d.y,d.x,0))*(.12 if i!=2 else .45); p=Vector((X,Y,.042+.012*(j%3))); k.add([(p-d-w)[:],(p-d+w)[:],(p+d+w+Vector((0,0,.012)))[:],(p+d-w+Vector((0,0,.012)))[:]],[[3,2,1,0]] if (d.x*w.y-d.y*w.x)<0 else [[0,3,2,1][::-1]],['#e6d29c','#ece3cd','#93a05a','#d8ad6a'][i],lay=PLAIN,jit=.12)
        m.join(k,Matrix.Translation((x,0,.915))@Matrix.Rotation(.31,4,'X'))
    bask(m,2.15,-.25,0,.24,.32,fill='#d3bd84'); return m
def mat():       # 曬簟：攤在埕上的竹蓆，番薯籤鋪開來曬，旁邊放推穀的大拖
    m=Mesh(); q=random.Random(13); nx,ny=6,4; V=[];U=[]
    for j in range(ny+1):
        for i in range(nx+1): e=1 if i in(0,nx) or j in(0,ny) else 0; V.append((-1.5+3*i/nx+q.uniform(-.02,.02)*e,-1+2*j/ny+q.uniform(-.02,.02)*e,.018+.012*e*((i+j)%2))); U.append((i/nx*3/.8*1.3,j/ny*2/.8*1.3))
    m.add(V,[[j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i] for j in range(ny) for i in range(nx)],None,lay=WEAVE,smooth=True,jit=0,vuv=U); n=14
    m.add([(.05+math.cos(2*pi*i/n)*(1.12+.12*math.sin(i*2.3)),.02+math.sin(2*pi*i/n)*(.70+.08*math.cos(i*1.7)),.026) for i in range(n)]+[(.05+math.cos(2*pi*i/n)*.80,.02+math.sin(2*pi*i/n)*.48,.052) for i in range(n)]+[(.05,.02,.048)],[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,2*n] for i in range(n)],'#d9c596',lay=THATCH,smooth=False,jit=.10)
    m.box((1.05,-.72,.09),(.88,.03,.13),WD3,lay=PLANK,rot=(.2,0,.25),bev=.006); m.cyl((1.05,-.72,.11),(1.45,-1.55,.05),.016,.014,WD3,n=5); bask(m,-1.85,.62,0,.27,.36,fill='#d9c596'); return m
def seats():      # 竹椅、矮凳、小竹桌，桌上一壺茶
    m=Mesh(); q=random.Random(14)
    def chair(x,y,r):
        k=Mesh()
        for a in(-1,1):
            k.tube([(a*.21,.20,0),(a*.20,.21,.40),(a*.19,.27,.82)],[.020,.020,.017],BB,n=5,lay=BAM); k.cyl((a*.21,-.20,0),(a*.21,-.20,.40),.020,.020,BB,n=5,lay=BAM); k.cyl((a*.21,-.20,.15),(a*.21,.20,.15),.012,.012,BB,n=4,lay=BAM,cap=False)
        k.box((0,0,.405),(.46,.46,.03),None,lay=WEAVE,bev=.01,k=1.6); [k.cyl((-.20,.215+.05*(z-.4)/.4,z),(.20,.215+.05*(z-.4)/.4,z),.013,.013,BB,n=4,lay=BAM,cap=False) for z in(.56,.79)]; [k.cyl((b,.235,.56),(b,.262,.79),.010,.010,BB,n=4,lay=BAM,cap=False) for b in(-.10,0,.10)]; m.join(k,T_(x,y,0,r))
    chair(-.72,.10,pi/2+.2); chair(.70,-.12,-pi/2+.35); m.box((0,0,.50),(.66,.52,.035),None,lay=WEAVE,bev=.01,k=1.5)
    for a in(-1,1):
        for b in(-1,1): m.cyl((a*.27,b*.20,0),(a*.27,b*.20,.49),.018,.018,BB,n=5,lay=BAM)
        m.cyl((a*.27,-.20,.17),(a*.27,.20,.17),.011,.011,BB,n=4,lay=BAM,cap=False)
    pot(m,.02,.04,.518,1.); [cup(m,x,y,.518) for x,y in((-.18,-.10),(.20,-.12),(-.12,.16))]; m.box((.05,.92,.13),(.44,.22,.04),WD3,lay=BEAM,bev=.01); [m.box((.05+a*.16,.92,.055),(.03,.18,.11),WD2,lay=BEAM,bev=0) for a in(-1,1)]; return m
def toolrack():   # 農具架：竹叉架一根橫竹，掛簑衣、笠、繩，鋤頭竹耙靠著
    m=Mesh()
    for s in(-1,1):
        for t in(-1,1): m.cyl((s*.95+t*.02,t*.34,-.1),(s*.95-t*.02,-t*.08,1.46),.026,.022,BB,n=5,lay=BAM,cap=False)
    m.cyl((-1.2,0,1.34),(1.2,0,1.36),.026,.024,BB,n=6,lay=BAM); cape(m,-.48,.06,1.28,.60,.74); hat(m,-.48,-.12,1.44,.24); hat(m,.86,-.06,1.18,.21); hoe(m,.02,.06,0,1.42,.05); hoe(m,.26,.06,0,1.36,.02); pole(m,-.98,.08,0,1.5)
    m.cyl((.58,-.32,0),(.62,.02,1.52),.014,.012,None,n=5,lay=BAM); m.box((.575,-.33,.06),(.34,.03,.035),WD2,lay=BEAM,bev=.005); [m.cyl((.44+.055*i,-.33,.05),(.44+.055*i,-.42,.0),.007,.005,BB,n=3,lay=BAM,cap=False) for i in range(6)]
    m.tube([(.42,.0,1.33),(.36,-.03,1.12),(.44,-.05,.96),(.52,-.03,1.12),(.45,.0,1.33)],.015,'#a08a5a',n=5,lay=THATCH); pails(m,-.02,-.48,0,.95); return m
def fence():      # 竹籬：剖竹直立、橫竹夾住，下疏上密，偶有斷的
    m=Mesh(); q=random.Random(15)
    for x in(-1.5,0,1.5): m.cyl((x,.03,-.25),(x+q.uniform(-.02,.02),.03,1.16+q.uniform(-.04,.06)),.034,.030,None,n=5,lay=BAM)
    for z in(.30,.86): m.cyl((-1.56,.0,z),(1.56,.0,z+q.uniform(-.03,.03)),.022,.020,BB,n=5,lay=BAM,cap=False)
    for i in range(26):
        x=-1.46+i*.117+q.uniform(-.02,.02); h=q.uniform(.92,1.16) if q.random()>.10 else q.uniform(.45,.7); t=q.uniform(-.04,.04); w=q.uniform(.030,.044); c=q.choice(['#b5ab68','#a59a58','#93905a','#c0b27a']); y=-.022 if i%2 else .018; k=q.randrange(8)/8
        m.add([(x-w/2,y,-.12),(x+w/2,y,-.12),(x+w/2+t,y,h),(x-w/2+t,y,h+.03)],[[0,1,2,3],[3,2,1,0]],c,lay=BAM,jit=.05,uvs=[[(k,0),(k+.12,0),(k+.12,1.2),(k,1.2)],[(k,1.2),(k+.12,1.2),(k+.12,0),(k,0)]])
    return m
def drain():      # 石砌水溝：兩排塊石夾一條淺溝，把簷水帶走
    m=Mesh(); q=random.Random(16)
    for s in(-1,1):
        x=-1.5
        while x<1.46: L=min(q.uniform(.30,.55),1.5-x); m.box((x+L/2,s*(.22+q.uniform(-.015,.015)),.035+q.uniform(-.012,.012)),(L-.02,.16,.14),block(0,.1,.84,.6),lay=LIME,bev=.025,jit=.10,hide='z'); x+=L
    m.add([(-1.5,-.15,.03),(1.5,-.15,.03),(1.5,0,-.01),(-1.5,0,-.01),(1.5,.15,.03),(-1.5,.15,.03)],[[0,1,2,3],[3,2,4,5]],'#4f4a3a',lay=RUBBLE,jit=0); return m
def drywall():    # 駁坎：乾砌石牆，山邊的埕都要先砌這個
    m=Mesh(); q=random.Random(17); m.box((0,.06,.12),(3.0,.36,1.0),RB(.8,.6),lay=RUBBLE,bev=.05,jit=0)
    stones(m,[(-1.5+.33*i+q.uniform(-.06,.06),.05+q.uniform(-.05,.05),.63+q.uniform(-.02,.03),q.uniform(.17,.23)) for i in range(10)]+[(-1.2+.6*i,-.18,.12+.18*(i%2),q.uniform(.15,.2)) for i in range(5)],q,'#97907c'); return m
def offer():      # 小供桌：清茶三杯、素果、香爐、一刀金紙
    m=Mesh(); m.box((0,0,.62),(.82,.42,.04),'#8d3f2c',bev=.008); [m.box((a*.35,b*.15,.30),(.05,.05,.60),'#7a3526',bev=0,hide='zZ') for a in(-1,1) for b in(-1,1)]; m.box((0,-.17,.55),(.66,.02,.08),'#7a3526',bev=0,hide='Y')
    m.lathe((0,.06,.64),[(.05,0),(.085,.03),(.09,.09),(.075,.09),(0,.075)],'#7d766a',n=10); [m.cyl((a*.02,.06,.71),(a*.035,.06,.92),.0045,.0045,'#b8442f',n=3,cap=False) for a in(-1,0,1)]; [cup(m,-.12+.12*i,-.13,.64,1.05) for i in range(3)]
    for s,c in((-1,'#d9803a'),(1,'#c9463a')): m.lathe((s*.27,.02,.64),[(.05,0),(.10,.03),(.09,.03),(0,.015)],'#e4ded0',n=8); [m.ball((s*.27+.04*math.cos(i*2.1),.02+.04*math.sin(i*2.1),.685+.045*(i==3)),.036,c,u=6,v=4) for i in range(4)]
    m.box((.55,.02,.05),(.26,.20,.10),'#cfa64a',lay=PLAIN,bev=.006); m.lathe((-.62,-.05,0),[(.15,0),(.18,.16),(.17,.20),(.15,.20),(.14,.06),(0,.05)],'#6d675c',n=9,lay=LIME); return m
def weave_(m,x,y,z,r,h,c='#c9b58a',lid=True): m.lathe((x,y,z),[(r*.9,0),(r,h*.3),(r,h*.8),(r*.86,h)],None,n=11,lay=WEAVE,k=1.7,jit=0); lid and m.lathe((x,y,z+h),[(r*.90,-.01),(r*.62,.05),(0,.08)],c,n=9,lay=THATCH)
def cargo():      # 等上船的貨：茶簍、布袋、蓆包、木箱、靛桶
    m=Mesh(); q=random.Random(18); [weave_(m,x,y,z,.27,.56) for x,y,z in((-.95,.15,0),(-.38,.22,0),(-.68,-.32,0),(-.62,.12,.60))]; [sack(m,x,y,s,z) for x,y,s,z in((.22,.28,1.1,0),(.62,.16,1.15,0),(.40,-.22,1.05,0))]
    m.box((1.15,.10,.24),(.58,.44,.48),None,lay=PLANK,bev=.012); m.box((1.12,.12,.67),(.50,.40,.36),'#a88a5e',lay=PLANK,bev=.012); [m.box((1.15,-.125,z),(.60,.012,.05),WD2,lay=BEAM,bev=0,hide='Y') for z in(.10,.38)]
    m.lathe((1.66,-.32,0),[(.18,0),(.215,.22),(.205,.46),(.18,.46),(.17,.40),(0,.40)],'#6f5a42',n=11,lay=PLANK); [hoop(m,1.66,-.32,z,.205 if z<.2 else .213,'#4a4038') for z in(.08,.36)]; m.lathe((1.66,-.32,.402),[(.17,0),(0,0)],'#24406b',n=9,lay=PLAIN)
    m.cyl((-.1,-.72,.13),(.85,-.80,.13),.13,.13,'#c2a972',n=10,lay=WEAVE); m.cyl((.05,-.98,.04),(1.55,-.86,.05),.022,.020,BB,n=5,lay=BAM); m.tube([(-1.25,-.35,.03),(-1.05,-.52,.03),(-1.22,-.68,.03),(-1.42,-.52,.03),(-1.30,-.36,.05)],.020,'#a08a5a',n=4,lay=THATCH); return m
def fishrack():   # 曬漁網的竹架，旁邊魚簍、蝦籠、一支槳
    m=Mesh(); q=random.Random(19)
    for x in(-1.4,1.4): m.cyl((x,.0,-.2),(x*1.02,0,1.62),.032,.028,BB,n=5,lay=BAM); m.cyl((x*1.02,.42,-.1),(x,.02,1.30),.022,.020,BB,n=4,lay=BAM,cap=False)
    m.cyl((-1.7,0,1.56),(1.7,0,1.58),.028,.025,BB,n=5,lay=BAM)
    # 網：交叉的細線，不用透明
    nx,nz_=13,7; Y=lambda u,v:-.02-.10*math.sin(v*pi)*(.6+.4*math.sin(u*7)); X=lambda u,v:-1.25+2.5*u; Z=lambda u,v:1.56-(1.02+.16*math.sin(u*pi*2.2)+.10*math.sin(u*9))*v
    for d in(0,1):
        for i in range(-nz_,nx+1):
            P=[]
            for j in range(nz_+1):
                u=(i+j)/nx if d else (nx-(i+j))/nx
                if -.001<=u<=1.001: P.append((X(u,j/nz_),Y(u,j/nz_),Z(u,j/nz_)))
            if len(P)>1:
                V=[];w=.0045
                for p in P: V+=[(p[0]-w,p[1],p[2]),(p[0]+w,p[1],p[2])]
                F=[[k*2,k*2+2,k*2+3,k*2+1] for k in range(len(P)-1)]; m.add(V,F+[f[::-1] for f in F],'#7a6a4e',lay=PLAIN,jit=0,vn=None)
    k=Mesh(); k.lathe((0,0,0),[(.13,0),(.17,.10),(.14,.21),(.075,.27),(.10,.31),(.08,.31)],None,n=11,lay=WEAVE,k=1.8,jit=0); [m.join(k,T_(x,y)) for x,y in((-.85,-.52),(.25,-.62))]      # 魚簍
    for i,(x,y,r) in enumerate(((.95,-.55,.3),(1.15,-.30,-.2))): c,s=math.cos(r),math.sin(r); m.tube([(x-c*.36,y-s*.36,.10),(x-c*.10,y-s*.10,.11),(x+c*.26,y+s*.26,.09),(x+c*.40,y+s*.40,.07)],[.115,.10,.075,.03],None,n=8,lay=WEAVE,k=1.6)      # 蝦籠
    m.cyl((-1.55,-.30,.03),(.35,-.95,.05),.024,.02,WD3,n=5); m.box((-1.72,-.24,.035),(.46,.14,.025),WD3,lay=PLANK,rot=(0,0,-.33),bev=.006); return m
def raft_():      # 竹筏：九根麻竹，兩頭燒烤上翹，藤條綁橫木
    m=Mesh(); q=random.Random(20)
    for i in range(9): x=(i-4)*.125; m.tube([(x,-1.9,.20+q.uniform(-.01,.01)),(x,-1.35,.085),(x,0,.065),(x,1.45,.075),(x,1.9,.13)],[.048,.058,.060,.058,.050],q.choice(['#a7a35c','#b5ab68','#98995a']),n=6,lay=BAM)
    for y in(-1.4,-.5,.5,1.35): m.cyl((-.60,y,.155),(.60,y,.155),.034,.034,WD2,n=5); [m.tube([(x,y-.03,.13),(x+.02,y,.20),(x,y+.04,.13)],.010,'#7a6040',n=3,lay=THATCH) for x in(-.5,-.25,0,.25,.5)]
    m.box((0,-.15,.22),(.62,.30,.10),WD3,lay=PLANK,bev=.01); m.cyl((.75,-1.7,.03),(.85,1.75,.05),.022,.018,BB,n=5,lay=BAM); return m
def jetty():      # 石階碼頭：塊石砌的階梯伸進水裡，茶從這裡挑上船
    m=Mesh(); q=random.Random(21)      # 一階高 14、深 50 公分，順著溪岸的坡度；原點在水面
    for k in range(9):
        y=-k*.50; z=.78-k*.14; x=-1.3
        while x<1.25: L=min(q.uniform(.55,.95),1.3-x); L=L if 1.3-x-L>.3 else 1.3-x; m.box((x+L/2,y+q.uniform(-.02,.02),z-.17+q.uniform(-.012,.012)),(L-.02,.56,.34),block(-.4,.9,.62,.7),lay=LIME,bev=.04,jit=.10,hide='zY'); x+=L
    for s in(-1,1): stones(m,[(s*(1.50+q.uniform(-.06,.10)),.15-.46*i,.72-.13*i,q.uniform(.17,.27)) for i in range(10)],q,'#8a8572')
    m.cyl((1.42,-.40,.1),(1.40,-.40,1.55),.075,.065,damp(BEAM,.2,.8,.6,.4),n=7,lay=BEAM); [m.lathe((1.405,-.40,1.12+.04*i),[(.076,-.018),(.094,0),(.076,.018)],'#a08c5c',n=7,lay=PLAIN,jit=.08) for i in range(3)]; m.tube([(1.34,-.45,1.14),(.9,-1.2,.62),(.4,-1.9,.32),(-.1,-2.2,.24)],.016,'#a08c5c',n=4,lay=PLAIN); return m
def court():      # 埕：夯實的泥地、一圈塊石收邊，曬東西、做事都在這裡
    m=Mesh(); q=random.Random(22); W,D=4.0,2.6; nx,ny=11,8; V=[]
    for j in range(ny+1):
        for i in range(nx+1): x=-W+2*W*i/nx; y=-D+2*D*j/ny; e=i in(0,nx) or j in(0,ny); V.append((x+(0 if e else q.uniform(-.1,.1)),y+(0 if e else q.uniform(-.1,.1)),.070+(-.012 if e else q.uniform(-.010,.012))))
    f=shade(ADOBE,lambda p:(lambda k:(k*.94,k*.92,k*.88))(.70+.16*nz(p.x*.5,p.y*.6,1)+.10*nz(p.x*1.7,p.y*1.9,2)-.12*ss(2.9,4.0,abs(p.x))-.10*ss(1.7,2.6,abs(p.y)))); S=2.6
    m.add(V,[[j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i] for j in range(ny) for i in range(nx)],f,lay=ADOBE,smooth=True,jit=0,vuv=[(v[0]/S,v[1]/S) for v in V])
    def edge(x0,y0,dx,dy,L):
        t=0
        while t<L-.05:
            l=min(q.uniform(.32,.70),L-t); l=l if L-t-l>.2 else L-t
            if q.random()>.07: cx,cy=x0+dx*(t+l/2),y0+dy*(t+l/2); w=q.uniform(.17,.25); m.box((cx-dy*q.uniform(-.02,.03),cy+dx*q.uniform(-.02,.03),.035),(l-.02 if dx else w,w if dx else l-.02,q.uniform(.11,.15)),block(0,.1,.82,.6),lay=LIME,bev=.03,jit=.11,rot=(0,0,q.uniform(-.03,.03)),hide='z')
            t+=l
    edge(-W,-D-.08,1,0,2*W); edge(-W,D+.08,1,0,2*W); edge(-W-.08,-D,0,1,2*D); edge(W+.08,-D,0,1,2*D); return m
def court_lo():
    m=Mesh(); W,D=4.1,2.7; m.box((0,0,.03),(2*W,2*D,.07),damp(STONE,0,.1,.84,.4),lay=STONE,bev=0,jit=0); m.add([(-W+.2,-D+.2,.072),(W-.2,-D+.2,.072),(W-.2,D-.2,.072),(-W+.2,D-.2,.072)],[[0,1,2,3]],shade(ADOBE,lambda p:(.66,.645,.62)),lay=ADOBE,jit=0); return m
# ======== 炮仔林市集：攤、擔、鋪在地上的貨
def awning(m,w,d,z0,z1,cols,seed=0,poles=True,patch=None):
    """布棚：前低後高、中間垂，竹竿撐著四角；cols 是直條的顏色"""
    q=random.Random(seed); nx,ny=len(cols)*2,4; V=[]
    for j in range(ny+1):
        v=j/ny
        for i in range(nx+1): u=i/nx; V.append(((u-.5)*w*(1+.03*math.sin(v*pi)),(v-.5)*d,z0+(z1-z0)*v-.13*math.sin(u*pi)*math.sin(v*pi)-.05*math.sin(v*pi)+.022*math.sin(u*pi*6)*math.sin(v*pi)+(-.03 if j==0 and i%2 else 0)))
    for k,c in enumerate(cols):
        F=[[j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i] for j in range(ny) for i in(k*2,k*2+1)]; cc=C_(c); f=paint(lambda p,cc=cc:tuple(cc*(.90+.16*nz(p.x*1.3+seed,p.y*1.7))))
        m.add(V,F,f,lay=PLAIN,smooth=True,jit=0); m.add([(v[0],v[1],v[2]-.012) for v in V],[g[::-1] for g in F],paint(lambda p,cc=cc:tuple(cc*.72)),lay=PLAIN,smooth=True,jit=0)
    for i in range(nx):    # 前緣垂邊
        a,b=V[i],V[i+1]; c=cols[min(i//2,len(cols)-1)]; h=.17+(.03 if i%2 else 0); P=[a,b,(b[0],b[1]-.01,b[2]-h),(a[0],a[1]-.01,a[2]-h+(.03 if i%2 else -.03))]; m.add(P,[[3,2,1,0],[0,1,2,3]],paint(lambda p,cc=C_(c):tuple(cc*.92)),lay=PLAIN,jit=.03)
    if patch: x,y=-.3*w,.02*d; m.add([(x-.16,y-.14,(z0+z1)/2-.075),(x+.15,y-.16,(z0+z1)/2-.085),(x+.17,y+.13,(z0+z1)/2-.03),(x-.14,y+.15,(z0+z1)/2-.02)],[[0,1,2,3]],patch,lay=PLAIN,jit=0)
    if poles:
        for a in(-1,1):
            for y,z in((-d/2+.05,z0),(d/2-.05,z1)): x=a*(w/2-.06); m.cyl((x+a*q.uniform(.02,.10),y+q.uniform(-.05,.05),-.1),(x,y,z+.14),.030,.026,BB,n=5,lay=BAM)
        for y,z in((-d/2+.05,z0),(d/2-.05,z1)): m.cyl((-w/2-.08,y,z-.02),(w/2+.08,y,z-.02),.022,.020,BB,n=5,lay=BAM)
def trestle(m,w=2.4,d=.95,h=.72,y=0):     # 木板架在條凳上的攤桌
    for i in range(3): m.box((0,y+(i-1)*d/3,h),(w+(.06 if i==1 else -.03),d/3-.014,.045),[WD3,'#8d6b48','#a07c55'][i],lay=BEAM,bev=.008)
    for s in(-1,1): m.box((s*w*.36,y,h-.055),(.09,d*.92,.065),WD2,lay=BEAM,bev=.008); [m.cyl((s*w*.36+a*.10,y+b*d*.36,0),(s*w*.36+a*.03,y+b*d*.33,h-.06),.026,.024,WD2,n=5,lay=BEAM,cap=False) for a in(-1,1) for b in(-1,1)]
def greens(m,x,y,z,n,col,s=1.,q=None):    # 一把青菜：幾片往外翻的葉
    for i in range(n):
        a=i*2.4; d=Vector((math.cos(a),math.sin(a),0)); e=Vector((-d.y,d.x,0)); L=.17*s; w=.058*s; b=Vector((x,y,z)); P=[b,b+d*L*.45+e*w+Vector((0,0,L*.65)),b+d*L*1.05+Vector((0,0,L*.72)),b+d*L*.45-e*w+Vector((0,0,L*.65))]; m.add([p[:] for p in P],[[0,1,2,3],[3,2,1,0]],col[i%len(col)],lay=PLAIN,jit=.08)
    m.lathe((x,y,z-.01),[(.035*s,0),(.045*s,.05*s),(.02*s,.10*s)],'#dfe3c4',n=6,lay=PLAIN)
def steelyard(m,x,y,z):       # 桿秤
    m.cyl((x-.36,y,z+.03),(x+.40,y,z-.03),.012,.008,'#6f5238',n=4,cap=False); m.cyl((x-.26,y,z+.02),(x-.26,y,z+.24),.004,.004,'#8a7a5a',n=3,cap=False); m.lathe((x-.33,y,z-.33),[(0,0),(.12,.03),(.115,.036),(0,.014)],'#a8874a',n=9); [m.cyl((x-.33+.11*math.cos(a),y+.11*math.sin(a),z-.30),(x-.33,y,z+.02),.003,.003,'#8a7a5a',n=3,cap=False) for a in(.4,2.5,4.6)]; m.lathe((x+.20,y,z-.17),[(.014,0),(.030,.025),(.022,.08),(0,.09)],'#4a4744',n=6); m.cyl((x+.20,y,z-.01),(x+.20,y,z-.09),.003,.003,'#8a7a5a',n=3,cap=False)
def stall_a():    # 菜攤：番薯、柑、桂竹筍、芥菜、蘿蔔、蒜
    m=Mesh(); q=random.Random(24); awning(m,3.0,2.2,2.02,2.36,['#4f7297','#cfc6ac','#4f7297','#cfc6ac','#4f7297'],1,patch='#8aa0b2'); trestle(m); z=.745
    basket(m,-.86,-.10,.92,'#8e4a45',z); basket(m,-.22,-.12,.92,'#df8c30',z); 
    for i in range(9): a=i*2.4; r=.035*i**.5; x,y=.42+math.cos(a)*r,.10+math.sin(a)*r; m.cyl((x,y,z),(x+math.cos(a)*.08,y+math.sin(a)*.08,z+.42),.036,.007,['#7d6a3e','#8f7a48','#6f5c36'][i%3],n=6,lay=THATCH,cap=False)
    for i in range(5): y=-.36+i*.085; m.cyl((.62,y,z+.045),(1.02,y+.01,z+.045),.045,.014,'#eee9d8',n=7,cap='a'); greens(m,.60,y,z+.045,3,['#5f8a3c','#6f9c45'],.8)
    for i in range(5): greens(m,-1.0+i*.24,.33,z,6,['#5b8b3a','#6f9c45','#4d7a34'],1.1)
    bunch(m,.95,.92,2.12,5,'#e9ddc4'); bunch(m,.70,.92,2.12,4,'#e9ddc4'); steelyard(m,-.45,-.72,1.72)
    basket(m,-.95,-.92,1.15,'#d9d2ae',0); basket(m,-.20,-1.0,1.10,'#7a4a55',0); bask(m,1.62,-.35,0,.27,.36,fill='#6f9c45'); [greens(m,1.62+.10*math.cos(i*2.1),-.35+.10*math.sin(i*2.1),.30,5,['#5b8b3a','#7fa84a']) for i in range(3)]; jar(m,-1.62,.25,.95); m.box((.55,-.88,.21),(.52,.28,.04),WD3,lay=BEAM,bev=.01); [m.box((.55+a*.18,-.88,.10),(.035,.22,.19),WD2,lay=BEAM,bev=0) for a in(-1,1)]; return m
def stall_b():    # 南北雜貨與茶：紙包茶、鹽、紅糖、麻油、火柴、香燭
    m=Mesh(); q=random.Random(25); awning(m,3.0,2.2,2.02,2.36,['#c0a05a','#b8954a','#c8aa66','#b8954a','#c0a05a'],2,patch='#8d7a52'); trestle(m); z=.745
    for i in range(3): m.lathe((-.95+i*.36,-.12,z),[(.13,0),(.15,.03),(.15,.17),(.13,.17),(.125,.12),(0,.12)],None,n=10,lay=PLANK); m.lathe((-.95+i*.36,-.12,z+.13),[(.125,0),(.05,.05),(0,.06)],['#f1ece0','#8a4f2e','#d9b36a'][i],n=8)
    for i in range(9): m.box((.18+(i%3)*.17,-.20+(i//3)*.15,z+.075),(.14,.115,.15),['#d8c9a0','#cdb98c','#d3c196'][i%3],lay=PLAIN,bev=.014,hide='z'); m.box((.18+(i%3)*.17,-.20+(i//3)*.15-.0585,z+.08),(.07,.002,.08),'#b23a28',bev=0,jit=0,hide='xXYzZ')
    for i in range(4): m.lathe((.80+i*.13,.22,z),[(.045,0),(.055,.05),(.05,.13),(.020,.17),(.024,.20)],['#7d5138','#56696c','#5f6f4a','#8a4a34'][i],n=7); m.cyl((.80+i*.13,.22,z+.19),(.80+i*.13,.22,z+.225),.016,.014,'#b89a62',n=5)
    for i in range(3): m.cyl((.86,-.24+i*.06,z+.03),(1.12,-.24+i*.06,z+.03),.026,.026,'#b8332a',n=6,lay=PLAIN); m.cyl((.80,-.24+i*.06,z+.03),(.86,-.24+i*.06,z+.03),.006,.006,'#c9a55a',n=3)
    for i in range(3): m.box((-.9+i*.34,.30,z+.05),(.28,.18,.10),['#7a3b2a','#5a6a78','#a8663a'][i],lay=PLAIN,bev=.008,hide='z')
    steelyard(m,.62,-.72,1.72); [m.lathe((-1.1+i*.30,.94,1.80-.05*(i%2)),[(0,0),(.09,.02),(.10,.10),(.05,.17),(0,.18)],['#c9b48a','#a88a55'][i%2],n=7,lay=WEAVE,k=2.) for i in range(3)]
    sack(m,1.66,-.30,1.05); sack(m,1.72,.22,.95); weave_(m,-1.62,-.25,0,.25,.50); jar(m,-1.60,.34,.9,0,'#6a4a38',True); jar(m,-.62,-.95,.8,0,'#5b5f5a',True); basket(m,.10,-.98,1.05,'#5a4a34',0); return m
def stall_c():    # 豬砧：樹頭大砧板、屠刀，掛著肉條與豬腳
    m=Mesh(); q=random.Random(26); awning(m,2.8,2.0,2.04,2.30,['#8d8468','#a0967a','#8d8468'],3); m.lathe((-.35,-.10,0),[(.40,0),(.36,.10),(.37,.70),(.36,.78),(0,.78)],'#9a7a55',n=13,lay=BEAM); m.box((.78,-.05,.72),(1.15,.75,.05),WD3,lay=BEAM,bev=.01); [m.cyl((.78+a*.48,-.05+b*.28,0),(.78+a*.46,-.05+b*.27,.70),.028,.026,WD2,n=5,cap=False) for a in(-1,1) for b in(-1,1)]
    def meat(x,y,z,w,h,t=.05):
        n=5; V=[];C0,C1=C_('#a8433a'),C_('#ecd9c6')
        for i in range(n): u=i/(n-1); k=w*(.62+.38*math.sin(u*2.6+.3)); V+=[(x-k/2,y-t/2,z-h*u),(x+k/2,y-t/2,z-h*u),(x+k/2,y+t/2,z-h*u),(x-k/2,y+t/2,z-h*u)]
        F=[[i*4+a,(i+1)*4+a,(i+1)*4+(a+1)%4,i*4+(a+1)%4] for i in range(n-1) for a in range(4)]+[[(n-1)*4+a for a in range(4)]]; m.add(V,F,paint(lambda p:C0 if (p.x-x)>-.1*w else C1),lay=PLAIN,smooth=False,jit=.10)
    for i,(x,w,h) in enumerate(((-.95,.16,.52),(-.62,.13,.44),(.05,.18,.60),(.36,.12,.40),(.72,.17,.55),(1.05,.13,.42))): m.cyl((x,-.62,1.98),(x,-.62,1.78),.007,.005,'#4a4744',n=4,lay=PLAIN,cap=False); meat(x,-.62,1.79,w,h)
    m.cyl((-1.3,-.62,1.98),(1.3,-.62,1.98),.026,.024,BB,n=5,lay=BAM); m.box((-.42,-.18,.80),(.30,.012,.13),'#8f8c86',rot=(1.45,0,.5),lay=PLAIN,bev=.003); m.cyl((-.28,-.10,.80),(-.16,-.03,.80),.018,.018,WD2,n=5)
    meat(.55,.02,.82,.22,.05,.30); meat(.98,-.10,.80,.26,.05,.24); m.lathe((1.05,.14,.745),[(.12,0),(.15,.05),(.13,.05),(0,.02)],'#d9cdb4',n=9); steelyard(m,.25,.70,1.75); pails(m,-1.05,.30,0,1.1); k=Mesh(); tray(k,0,0,0,.34,None); m.join(k,T_(.42,-.96,0)); return m
def stall_d():    # 陶攤：稻草上排著碗、甕、火爐
    m=Mesh(); q=random.Random(27); m.lathe((0,0,-.02),[(1.75,0),(1.55,.06),(.6,.075),(0,.07)],'#b39c62',n=15,lay=THATCH,jit=.10); z=.05
    for x,y,s,c,l in((-1.05,.42,1.25,'#7d5138',1),(-.45,.62,1.05,'#8a5a3c',0),(.20,.60,.90,'#6a4a36',1),(.78,.50,1.10,'#7a4c36',0),(1.20,.05,.75,'#8a5a3c',0),(-1.30,-.20,.72,'#5f5a4a',1)): jar(m,x,y,s,z,c,bool(l))
    for x,y,n,r,c in((-.70,-.20,5,.115,'#dcd6c6'),(-.42,-.36,4,.105,'#cfd8d6'),(-.12,-.18,6,.115,'#dcd6c6'),(.14,-.42,3,.10,'#b9886a')):
        for i in range(n): m.lathe((x,y,z+.032*i),[(r*.45,0),(r*.92,.045),(r,.075)]+([(r*.90,.075),(r*.50,.022),(0,.016)] if i==n-1 else []) if i in(0,n-1) else [(r*.80,.028),(r,.075)],c,n=9)      # 疊在中間的只看得到碗口，最上面那個看得到碗底
    for x,y in((.55,-.12),(.92,-.42)): m.lathe((x,y,z),[(.12,0),(.16,.06),(.14,.22),(.155,.26),(.12,.26),(.11,.18),(0,.17)],'#a8674a',n=9)
    for i in range(3): m.lathe((-.30+i*.22,-.72,z),[(.06,0),(.09,.05),(.07,.12),(.035,.14),(.04,.17)],['#7d5138','#5a6a68','#8a5a3c'][i],n=8)
    k=Mesh(); jar(k,0,0,.8,0,'#7d5138'); m.join(k,Matrix.Translation((1.05,-.80,.26))@Matrix.Rotation(1.45,4,'X')@Matrix.Rotation(.7,4,'Z')); m.box((-1.5,-.75,.17),(.42,.24,.035),WD3,lay=BEAM,bev=.008); [m.box((-1.5+a*.15,-.75,.075),(.03,.19,.15),WD2,lay=BEAM,bev=0) for a in(-1,1)]; return m
def stall_e():    # 竹器攤：竹架掛滿笠、籃、畚箕、掃帚
    m=Mesh(); q=random.Random(28)
    for s in(-1,1):
        for y in(-.35,.35): m.cyl((s*1.2,y,-.1),(s*1.18,y*.5,1.95),.028,.025,BB,n=5,lay=BAM)
    for z,y in((1.88,0),(1.20,-.20)): m.cyl((-1.4,y,z),(1.4,y,z),.025,.023,BB,n=5,lay=BAM)
    for i,(x,z) in enumerate(((-1.05,1.60),(-.60,1.68),(-.15,1.58),(.32,1.68),(.80,1.60))): hat(m,x,-.10,z,.22+.02*(i%2),1.25)
    for i,x in enumerate((-.95,-.45,.10)): k=Mesh(); bask(k,0,0,0,.17,.22,1.9,9); m.join(k,T_(x,-.24,.92)); m.tube([(x-.15,-.24,1.12),(x,-.22,1.30),(x+.15,-.24,1.12)],.009,BB,n=4,lay=BAM)
    scoop(m,.75,-.42,.72,.1,.9,1.25); [broom(m,1.42+.12*i,.10+.12*i,0,1.2,-.08) for i in range(2)]
    for i in range(2): m.lathe((-.95,-.55,.13*i),[(.19 if i==0 else .235,0 if i==0 else .10),(.251,.153),(.27,.316),(.257,.34)],None,n=10,lay=WEAVE,k=1.7,jit=0,hard=75)      # 疊著的只畫看得到的外側
    bask(m,-.95,-.55,.26,.27,.34,1.7,10)
    for i in range(3): r=.40-.02*i; m.lathe((-.20,-.70,.055*i),[(r*.96,0),(r,.055),(r*.90,.055)],None,n=14,lay=WEAVE,k=1.7,jit=0)
    k=Mesh(); tray(k,0,0,0,.34,None); m.join(k,T_(-.20,-.70,.165))
    m.lathe((.45,-.62,0),[(.27,0),(.285,.16),(.24,.33),(.10,.41),(.085,.39)],None,n=11,lay=WEAVE,k=1.15,jit=0); [scoop(m,1.05,-.70,.09*i,.4+.1*i,.95) for i in range(2)]; m.cyl((-1.55,-.15,.16),(-1.45,.62,.16),.16,.16,None,n=10,lay=WEAVE); m.cyl((-1.80,-.10,.10),(-1.72,.60,.10),.10,.10,None,n=9,lay=WEAVE); return m
def noodle():     # 點心擔：一頭是爐與鍋，一頭是碗櫥；旁邊兩張矮凳
    m=Mesh(); q=random.Random(29)
    m.box((-.72,0,.30),(.50,.46,.58),None,lay=PLANK,bev=.012); m.box((-.72,-.235,.16),(.24,.02,.18),'#1d1612',bev=0,hide='Y'); m.box((-.72,-.24,.11),(.17,.02,.05),'#ff8a3a',bev=0,hide='Y'); m.lathe((-.72,0,.58),[(.20,0),(.235,.03),(.245,.20),(.22,.20),(.21,.14),(0,.14)],'#5a4a3a',n=12); m.lathe((-.72,0,.725),[(.21,0),(0,.01)],'#e3d3a6',n=10); m.lathe((-.60,.10,.78),[(.13,0),(.05,.07),(0,.075)],'#a8885a',n=9,lay=WEAVE)
    m.box((.72,0,.36),(.52,.44,.70),'#8d6b48',lay=PLANK,bev=.012); m.box((.72,-.226,.50),(.40,.01,.26),'#2a211b',bev=0,hide='Y'); [m.lathe((.58+.14*i,-.16,.38+.0),[(.04,0),(.062,.04),(.055,.04)],'#dcd6c6',n=7) for i in range(3)]; [m.lathe((.62+.18*(i%2),.02,.71+.032*(i//2)),[(.045,0),(.075,.04),(.068,.04)],'#dcd6c6',n=8) for i in range(6)]
    for x in(-.72,.72): [m.tube([(x+a*.22,0,.62),(x+a*.12,0,1.02),(x,0,1.18)],.013,BB,n=4,lay=BAM) for a in(-1,1)]
    m.tube([(-.95,0,1.20),(0,0,1.27),(.95,0,1.20)],[.018,.030,.018],'#a88a55',n=5,lay=BEAM); m.box((.90,.10,.80),(.05,.03,.02),WD3,bev=0)
    for x,y in((-.30,-.72),(.42,-.80)): m.box((x,y,.25),(.36,.22,.035),WD3,lay=BEAM,bev=.008); [m.cyl((x+a*.13,y+b*.07,0),(x+a*.11,y+b*.06,.24),.016,.015,WD2,n=4,cap=False) for a in(-1,1) for b in(-1,1)]
    k=Mesh(); logs(k,0,0,0,4,2,.28,.028,q=q); m.join(k,T_(-1.22,-.10,0,.4)); pails(m,1.22,.10,0,.95); return m
def barber():     # 剃頭擔：熱的一頭是小爐銅盆與掛巾的旗杆，冷的一頭是有三個抽屜的紅凳
    m=Mesh(); RDx='#a03a2a'; m.box((.62,0,.44),(.46,.34,.045),RDx,lay=PLAIN,bev=.01); m.box((.62,0,.445),(.10,.025,.05),'#2a1c16',bev=0,hide='z'); [m.box((.62+a*.19,b*.13,.21),(.04,.04,.42),RDx,lay=PLAIN,bev=0,hide='zZ') for a in(-1,1) for b in(-1,1)]
    for i in range(3): m.box((.62,0,.345-i*.105),(.33,.27,.092),'#8d3226',lay=PLAIN,bev=.008); m.cyl((.62,-.138,.345-i*.105),(.62,-.158,.345-i*.105),.014,.014,'#c79a48',n=5,lay=PLAIN)
    m.lathe((-.62,0,.06),[(.19,0),(.21,.10),(.20,.46),(.17,.50)],RDx,n=12); [hoop(m,-.62,0,z,.21,'#5a2a20') for z in(.12,.42)]; m.lathe((-.62,0,.54),[(.13,0),(.20,.05),(.29,.085),(.285,.095),(.18,.065),(0,.055)],'#c08f3e',n=13); m.lathe((-.62,0,.60),[(.175,0),(0,.004)],'#9fb4b0',n=10)
    for a in(0,2.1,4.2): m.cyl((-.62+.21*math.cos(a),.21*math.sin(a),0),(-.62+.19*math.cos(a),.19*math.sin(a),.14),.022,.022,'#5a2a20',n=4,cap=False)
    m.cyl((-.43,.10,0),(-.43,.10,1.62),.020,.016,RDx,n=6); m.cyl((-.60,.10,1.50),(-.26,.10,1.50),.010,.010,RDx,n=4); V=[(-.59,.09,1.49),(-.38,.09,1.49),(-.37,.08,1.02),(-.60,.10,1.00)]; m.add(V,[[3,2,1,0],[0,1,2,3]],'#e6e0d0',jit=.03); m.box((-.29,.10,1.28),(.045,.008,.40),'#4a3426',bev=0)     # 手巾與磨刀皮
    m.cyl((-.55,-.42,.03),(.80,-.50,.03),.020,.018,'#a88a55',n=5,lay=BEAM); m.box((.10,.52,.23),(.40,.26,.035),WD3,lay=BEAM,bev=.01); [m.cyl((.10+a*.14,.52+b*.08,0),(.10+a*.12,.52+b*.07,.22),.016,.015,WD2,n=4,cap=False) for a in(-1,1) for b in(-1,1)]; return m
def peddler():    # 雜細擔：賣針線、梳子、髮油、花布的木箱擔，插一支鈴瓏鼓
    m=Mesh(); q=random.Random(30); cs=['#a5483a','#3c587a','#c9a052','#6d7f52','#74485c','#ddd3bc']
    for s in(-1,1):
        x=s*.62; m.box((x,0,.30),(.50,.40,.52),'#7d5538',lay=PLANK,bev=.01); [m.box((x+a*.12,-.205,.13+b*.16),(.215,.012,.135),'#936a46',lay=PLANK,bev=.004,hide='Y') for a in(-1,1) for b in range(2)]; [m.cyl((x+a*.12,-.21,.13+b*.16),(x+a*.12,-.225,.13+b*.16),.010,.010,'#c79a48',n=4) for a in(-1,1) for b in range(2)]
        m.box((x,0,.575),(.54,.44,.03),WD3,lay=BEAM,bev=.006)
        for i in range(8):
            X,Y=x-.19+(i%4)*.125,-.10+(i//4)*.17; k=(i+(i//4)*2+(s>0))%4; c=cs[(i*2+(s>0))%5]
            if k==0: [m.cyl((X+a*.024,Y+b*.024,.59),(X+a*.024,Y+b*.024,.635),.016,.016,cs[(i+a+b+3)%5],n=6,lay=PLAIN) for a,b in((-1,-1),(1,-1),(0,1))]      # 線軸
            elif k==1: [m.box((X,Y,.600+.018*j),(.088,.064,.016),['#ddd3bc','#c9b88f','#a5483a'][j],lay=PLAIN,bev=0,hide='z',rot=(0,0,.22*j-.1)) for j in range(3)]      # 紙包的針
            elif k==2: m.lathe((X,Y,.59),[(.036,0),(.037,.026),(.029,.036),(0,.038)],c,n=8,lay=PLAIN)      # 粉盒
            else: [m.box((X,Y+.030*j,.606+.008*j),(.092,.026,.012),['#8a6238','#6f4a2c'][j],lay=BEAM,bev=0,hide='z',rot=(.18,0,.10-.2*j)) for j in range(2)]      # 木梳
        [m.tube([(x+a*.24,0,.56),(x+a*.13,0,.98),(x,0,1.13)],.012,BB,n=4,lay=BAM) for a in(-1,1)]
    for i in range(5):      # 髮帶：搭在竹竿上，前長後短，微微捲
        X=.43+i*.10; L=.27+.05*((i*2)%3); V=[(X+o+a*.022,y,z) for o,y,z in((0,.02,.90),(0,-.012,1.046),(.006,-.040,1.03-L*.5),(-.008+.012*(i%2),-.024,1.03-L)) for a in(-1,1)]; m.add(V+V,[[2*j,2*j+1,2*j+3,2*j+2] for j in range(3)]+[[8+2*j+2,8+2*j+3,8+2*j+1,8+2*j] for j in range(3)],cs[i],lay=PLAIN,jit=.05,smooth=True)
    m.cyl((.36,-.01,1.03),(.92,-.01,1.03),.008,.008,BB,n=4,lay=BAM); m.tube([(-.92,0,1.13),(0,0,1.20),(.92,0,1.13)],[.017,.028,.017],'#a88a55',n=5,lay=BEAM); m.cyl((-.46,.10,.58),(-.42,.12,1.05),.009,.008,WD3,n=4); m.cyl((-.42,.075,1.06),(-.42,.165,1.06),.070,.070,'#b23a28',n=9,lay=PLAIN); [m.cyl((-.42,y,1.06),(-.42,y+d,1.06),.066,.066,'#e6dcc4',n=9,lay=PLAIN) for y,d in((.072,-.004),(.168,.004))]; return m
def sedan():      # 顯轎：上下沒有蓋的竹椅，兩根長竿（清代臺灣最常見的轎）
    m=Mesh()
    for s in(-1,1): m.cyl((s*.31,-1.75,.52),(s*.31,1.75,.52),.030,.028,'#a88a55',n=6,lay=BAM); m.tube([(s*.25,.24,.16),(s*.25,.25,.56),(s*.24,.34,1.12)],.020,BB,n=5,lay=BAM); m.cyl((s*.25,-.24,.16),(s*.25,-.24,.80),.020,.020,BB,n=5,lay=BAM); m.cyl((s*.25,-.26,.79),(s*.25,.27,.79),.018,.018,BB,n=5,lay=BAM)
    m.box((0,0,.55),(.50,.50,.035),None,lay=WEAVE,bev=.01,k=1.5); m.add([(-.24,.255,.58),(.24,.255,.58),(.235,.335,1.10),(-.235,.335,1.10)],[[0,1,2,3],[3,2,1,0]],None,lay=WEAVE,jit=0); m.box((0,-.02,.59),(.44,.42,.05),'#3f5f8a',lay=PLAIN,bev=.02); m.box((0,-.52,.20),(.46,.16,.025),WD3,lay=BEAM,bev=.006); [m.cyl((s*.21,-.52,.20),(s*.29,-.45,.52),.008,.008,'#a08a5a',n=3,lay=THATCH,cap=False) for s in(-1,1)]; [m.cyl((-.42,y,.52),(.42,y,.52),.020,.020,WD2,n=5) for y in(-1.62,1.62)]; return m
# ======== 茶與菁
def roaster():    # 焙籠：束腰的竹籠罩在炭坑上，一籠掀開看得到茶
    m=Mesh(); 
    for x,o in((-.55,0),(.35,1)):
        m.lathe((x,0,0),[(.44,-.1),(.44,.10),(.38,.13),(.30,.10),(.27,-.02),(0,-.03)],RB(.7,.1),n=13,lay=RUBBLE); m.lathe((x,0,.0),[(.26,0),(0,.05)],'#5a4a42' if not o else '#ff8a4a',n=9)
        z=.10 if not o else .0; X,Y=(x,0) if not o else (1.25,-.15); m.lathe((X,Y,z),[(.36,0),(.30,.30),(.27,.38),(.31,.48),(.37,.74),(.355,.74),(.29,.46),(0,.455)],None,n=14,lay=WEAVE,k=1.6,jit=0,hard=80); m.lathe((X,Y,z+.46),[(.28,0),(.12,.05),(0,.055)],'#3f4a30' if not o else '#4e6338',n=10)
    k=Mesh(); tray(k,0,0,0,.42,'#4a5636'); m.join(k,T_(-.10,-.95)); teabasket(m,-1.22,-.35,0,1.1,'#5d7a3c'); m.lathe((-1.15,.42,0),[(0,0),(.20,0),(.25,.22),(.235,.22),(.17,.05)],None,n=10,lay=WEAVE,k=1.7,jit=0); m.lathe((-1.15,.42,.14),[(.20,0),(.08,.06),(0,.07)],'#2a2422',n=8,jit=.1); m.cyl((.05,.50,.10),(.85,.62,.62),.012,.010,'#4a4744',n=4,lay=PLAIN); return m
def tray_():      # 晒茶笳藶：兩個大笳藶擱在竹架上，茶菁攤得薄薄的
    m=Mesh(); q=random.Random(32)
    for x in(-1.55,0,1.55): [m.cyl((x,s*.52,-.1),(x,s*.50,.72),.030,.027,BB,n=5,lay=BAM,cap=False) for s in(-1,1)]
    for s in(-1,1): m.cyl((-1.85,s*.50,.74),(1.85,s*.50,.74),.030,.027,BB,n=5,lay=BAM)
    for x in(-.86,.86):
        k=Mesh(); tray(k,0,0,0,.80,'#5d7a3a')
        for i in range(26): a=i*2.4; r=.70*math.sqrt((i+.5)/26); b=q.uniform(0,6.28); d=Vector((math.cos(b),math.sin(b),0))*.085; w=Vector((-d.y,d.x,0))*.34; p=Vector((math.cos(a)*r,math.sin(a)*r,.050+.004*(i%3))); k.add([(p-d)[:],(p+w+Vector((0,0,.015)))[:],(p+d+Vector((0,0,.008)))[:],(p-w+Vector((0,0,.012)))[:]],[[3,2,1,0]],['#6f9142','#4f6e33','#84a552'][i%3],lay=PLAIN,jit=.08)
        m.join(k,T_(x,0,.77))
    teabasket(m,2.15,-.30,0,1.05); return m
def vat():        # 菁礐：上池浸菁、下池沉澱，塊石砌、抹石灰；打菁的長桿、撈菁葉的湖梳、濾布與裝靛的桶
    m=Mesh(); q=random.Random(33); st=damp(RUBBLE,-.1,.7,.70,.7)
    def pool(x,y,R0,H_,z0,col,foam):
        n=18; m.lathe((x,y,z0),[(R0+.16,-.5),(R0+.20,H_*.4),(R0+.16,H_),(R0-.14,H_),(R0-.20,H_-.55)],st,n=n,lay=RUBBLE,hard=60); m.lathe((x,y,z0+H_-.02),[(R0+.10,.025),(R0-.13,.03),(R0-.185,-.30)],'#cfc8b4',n=n,lay=LIME,hard=70); m.lathe((x,y,z0+H_-.24),[(R0-.17,0),(R0*.4,.0),(0,.0)],col,n=n,lay=PLAIN,jit=0)
        for i in range(foam): a=i*2.4; r=(R0-.4)*math.sqrt((i+.5)/foam); m.ball((x+math.cos(a)*r,y+math.sin(a)*r,z0+H_-.245),(q.uniform(.10,.22),q.uniform(.08,.18),.035),['#7f9ec4','#5f82b4','#a9c0d8'][i%3],u=7,v=4)
        stones(m,[(x+math.cos(a)*(R0+.22),y+math.sin(a)*(R0+.22),z0+.02,q.uniform(.12,.2)) for a in(.4,1.6,2.9,4.3,5.4)],q)
    pool(0,0,1.62,.86,.0,'#2f5a4a',0); pool(2.72,.42,1.02,.52,-.02,'#23456f',9)
    q2=random.Random(34)       # 浸著的菁葉
    for i in range(34): a=i*2.4; r=1.36*math.sqrt((i+.5)/34); b=q2.uniform(0,6.28); d=Vector((math.cos(b),math.sin(b),0))*.17; w=Vector((-d.y,d.x,0))*.36; p=Vector((math.cos(a)*r,math.sin(a)*r,.635+.01*(i%3))); m.add([(p-d)[:],(p-w)[:],(p+d+Vector((0,0,.03)))[:],(p+w)[:]],[[0,1,2,3]],['#4f7f5a','#3f6a52','#6a9268'][i%3],lay=PLAIN,jit=.08)
    m.box((1.62,.22,.52),(.62,.22,.16),'#8a7a5c',lay=PLANK,rot=(0,.36,.14),bev=.01)     # 出水的木槽
    m.tube([(-3.0,1.5,1.35),(-2.2,1.05,1.12),(-1.35,.62,.98)],.045,'#9aa05a',n=6,lay=BAM); m.cyl((-2.4,1.18,-.1),(-2.38,1.16,1.12),.03,.028,None,n=5,lay=BAM); m.cyl((-1.33,.61,.97),(-1.22,.56,.66),.016,.010,'#b9d3d2',n=5,lay=PLAIN,cap=False)      # 引水竹管
    m.cyl((-.9,-1.75,.62),(1.9,.75,1.35),.024,.020,WD3,n=5); m.box((-.95,-1.80,.60),(.26,.16,.03),WD3,lay=PLANK,rot=(.3,.2,.7),bev=.005)    # 菁浪
    for x,y,s,c in((-2.05,-.55,1.,1),(-2.15,.25,.95,1),(1.75,-1.05,.9,0)): m.lathe((x,y,0),[(.20*s,0),(.24*s,.24),(.225*s,.50),(.20*s,.50),(.19*s,.42),(0,.42)],'#6f5a42',n=11,lay=PLANK); [hoop(m,x,y,z,.232*s,'#4a4038') for z in(.10,.38)]; m.lathe((x,y,.425),[(.19*s,0),(0,.02)],'#1f3a63' if c else '#e6e0d0',n=9,lay=PLAIN)
    m.add([(2.2,-1.35,.62),(3.2,-1.10,.62),(3.18,-1.02,.18),(2.22,-1.28,.16)],[[0,1,2,3],[3,2,1,0]],'#5f82b4',lay=PLAIN,jit=.03); m.cyl((2.1,-1.38,.64),(3.3,-1.08,.64),.018,.018,None,n=5,lay=BAM); [m.cyl((x,y,-.1),(x,y,.70),.022,.020,None,n=5,lay=BAM) for x,y in((2.1,-1.38),(3.3,-1.08))]; return m
def still():      # 腦灶：土角磚砌的長灶，一爐兩鍋，炊桶下寬上窄，上面倒扣陶甕讓腦砂結晶
    m=Mesh(); q=random.Random(35); m.box((0,0,.40),(4.0,1.5,.84),shade(TUBI,lambda p:.78+.24*ss(0,.7,p.z)+.12*nz(p.x,p.y,p.z*2)),lay=TUBI,bev=.10,jit=0); m.box((0,0,.84),(4.05,1.55,.08),mud(.3),lay=ADOBE,bev=.03,jit=0)
    for i in range(3):
        x=-1.3+i*1.3; m.box((x,-.755,.26),(.42,.03,.40),'#1d1612',bev=0,hide='Y'); m.box((x,-.76,.12),(.32,.03,.08),['#ff8a3a','#7a3a22','#ff7a2c'][i],bev=0,hide='Y')
        for y in(-.34,.36):
            X=x+(.12 if y>0 else -.12); m.lathe((X,y,.86),[(.30,0),(.255,.78),(.235,.80)],None,n=12,lay=PLANK); [hoop(m,X,y,.86+z,.292-.05*z,'#8a7a4a') for z in(.12,.58)]; m.lathe((X,y,1.60),[(.215,0),(.27,.24),(.19,.44),(.10,.50),(0,.51)],['#8c5b3a','#7d5138','#93613e'][(i+(y>0))%3],n=12)
    k=Mesh(); logs(k,0,0,0,7,4,.7,q=q); m.join(k,T_(2.45,-.75,0,pi/2)); m.lathe((-2.55,-.55,0),[(.62,0),(.40,.20),(.12,.34),(0,.35)],'#b98f62',n=11,lay=THATCH,jit=.10); [m.box((-2.55+q.uniform(-.5,.5),-.6+q.uniform(-.5,.4),.05+.05*(i%3)),(.20,.08,.015),['#c9a070','#b5835a'][i%2],rot=(q.uniform(-.4,.4),q.uniform(-.4,.4),q.uniform(0,3)),bev=0) for i in range(12)]      # 樟木匕
    pails(m,-2.2,.45,0,1.1); jar(m,2.35,.55,.9,0,'#8c5b3a'); m.cyl((-2.0,-1.15,.03),(-1.25,-1.05,.05),.020,.018,WD3,n=5); m.box((-2.06,-1.16,.06),(.05,.24,.12),'#5a5650',lay=PLAIN,rot=(.2,0,.1),bev=.01); return m
def taro():       # 旱芋：矮矮一叢一叢，葉柄長、大片箭形葉，邊界不規則。葉面只微微對折，墨線畫出來只有外形
    m=Mesh(); q=random.Random(107); G=['#5f8f4a','#6f9c55','#537f42','#7ba65f']; n=14; E=[(math.cos(2*pi*i/n)*(1.28+.14*math.sin(i*2.1)),math.sin(2*pi*i/n)*(1.05+.12*math.cos(i*1.7)),.0) for i in range(n)]
    m.add(E+[(x*.80,y*.78,.07+.015*math.sin(i*3)) for i,(x,y,_) in enumerate(E)]+[(0,0,.09)],[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,2*n] for i in range(n)],'#7a6549',lay=PLAIN,jit=.04)
    def leaf(c,az,L,w,droop,col):      # 箭形葉：基部兩片往後的耳、葉尖下垂
        d=Vector((math.cos(az),math.sin(az),0)); s=Vector((-d.y,d.x,0)); P=lambda a,b:c+d*(a*L*math.cos(droop))+s*(b*w)-Vector((0,0,a*L*math.sin(droop)+abs(b)*w*.24)); V=[P(0,0),P(-.34,-.52),P(.02,-.95),P(.52,-.66),P(1.,0),P(.52,.66),P(.02,.95),P(-.34,.52)]
        m.add([v[:] for v in V],[[0,1,2],[0,2,3,4],[0,6,7],[0,4,5,6]],col,lay=PLAIN,jit=.05,smooth=True); m.add([(v-Vector((0,0,.004)))[:] for v in V],[[2,1,0],[4,3,2,0],[7,6,0],[6,5,4,0]],'#8fa86a',lay=PLAIN,jit=.05,smooth=True)
    for i in range(8):
        a=i*2.4; r=.90*math.sqrt((i+.35)/8); x,y=math.cos(a)*r*1.12+q.uniform(-.06,.06),math.sin(a)*r*.86+q.uniform(-.05,.05); k=q.uniform(.80,1.12)
        for j in range(3 if i%3 else 4):
            az=a+j*1.75+q.uniform(-.25,.25); h=(.66-.12*j)*k*q.uniform(.9,1.1); o=.17+.05*j; d=Vector((math.cos(az),math.sin(az),0)); b=Vector((x,y,.06)); t=b+d*o*k+Vector((0,0,h)); mid=b+d*o*.35*k+Vector((0,0,h*.62)); m.tube([b[:],mid[:],t[:]],[.017,.013,.010],'#8ca063',n=3,lay=PLAIN); leaf(t,az,.46*k,.205*k,.62+.14*j,G[(i+j)%4])
    return m
def weeds():      # 屋角牆腳的雜草：狗尾草一類的細葉、車前草貼地的一圈闊葉、兩三枝抽穗
    m=Mesh(); q=random.Random(120); G=['#6f8a3f','#7f9a48','#8fa352','#5f7a38']
    def blade(x,y,a,L,w,lean,col):
        d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0))*w; b=Vector((x,y,-.03)); c=b+d*L*lean*.45+Vector((0,0,L*.62)); t=b+d*L*lean+Vector((0,0,L*(1.02-.28*lean))); V=[(b-s)[:],(b+s)[:],(c+s*.8)[:],(c-s*.8)[:],t[:]]; m.add(V+V,[[0,1,2,3],[3,2,4],[8,7,6,5],[9,7,8]],col,lay=PLAIN,jit=.08,smooth=True)
    for i in range(20): a=q.uniform(0,2*pi); r=q.uniform(.02,.34); blade(math.cos(a)*r*1.25,math.sin(a)*r*.7,a+q.uniform(-.7,.7),q.uniform(.18,.46)*(1.15-r),q.uniform(.008,.014),q.uniform(.25,.95),G[i%4])
    for x,y,n in((.30,-.10,6),(-.27,.06,5)):      # 車前草
        for j in range(n): a=2*pi*j/n+q.uniform(-.2,.2); L=q.uniform(.10,.15); d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); b=Vector((x,y,.012)); V=[b[:],(b+d*L*.55-s*L*.30+Vector((0,0,.045)))[:],(b+d*L*.55+s*L*.30+Vector((0,0,.045)))[:],(b+d*L*1.05+Vector((0,0,.020)))[:]]; m.add(V,[[0,1,2],[1,3,2]],'#5f8040',lay=PLAIN,jit=.08,smooth=True) if (Vector(V[1])-b).cross(Vector(V[2])-b).z>0 else m.add(V,[[0,2,1],[1,2,3]],'#5f8040',lay=PLAIN,jit=.08,smooth=True)
    for i in range(3): a=q.uniform(0,2*pi); x,y=q.uniform(-.2,.2),q.uniform(-.12,.12); t=(x+math.cos(a)*.12,y+math.sin(a)*.12,q.uniform(.44,.60)); m.cyl((x,y,0),t,.004,.003,'#9aa65a',n=3,cap=False,lay=PLAIN); m.cyl(t,(t[0]+math.cos(a)*.05,t[1]+math.sin(a)*.05,t[2]+.05),.012,.006,'#b9a86a',n=4,lay=PLAIN)
    return m
def build():
    m=weeds(); m.ao(.4,.5,8,True); m.obj('weeds')
    out(woodpile(),'woodpile',.6,lo=woodpile_lo()); out(court(),'court',.4,lo=court_lo())
    for f,n,d,l,dr in((hay,'hay',1.2,.5,.4),(plowset,'plowset',.5,.14,.14),(jars,'jars',.5,.20,.24),(wares,'wares',.5,.20,.24),(coops,'coops',.5,.17,.2),(dryrack,'dryrack',.5,.24,.3),(mat,'mat',.4,.5,.2),(seats,'seats',.5,.14,.16),(toolrack,'toolrack',.6,.16,.18),(fence,'fence',.5,.12,.3),(drain,'drain',.4,.3,.12),(drywall,'drywall',.6,.5,.44),(offer,'offer',.5,.13,.16),(cargo,'cargo',.6,.24,.26),(fishrack,'fishrack',.5,.24,.2),(raft_,'raft',.4,.3,.2),(jetty,'jetty',.8,.3,.4),(stall_a,'stall_a',.8,0.34,0.42),(stall_b,'stall_b',.8,0.3,0.36),(stall_c,'stall_c',.8,0.3,0.36),(stall_d,'stall_d',.6,.22,.24),(stall_e,'stall_e',.6,0.3,0.36),(noodle,'noodle',.5,.16,.17),(barber,'barber',.5,.14,.14),(peddler,'peddler',.5,.16,.14),(sedan,'sedan',.6,.14,.16),(roaster,'roaster',.5,.24,.24),(tray_,'tray',.6,.3,.3),(vat,'vat',.9,0.4,0.5),(still,'still',.9,0.4,0.5)): out(f(),n,d,l,dr)
    k=Mesh(); winnower(k,0,0); out(k,'winnow',.6,.2,.16); out(taro(),'taro',.6,.16,.05)
