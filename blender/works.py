# 路上、渡口、溪裡的公共物件：木柵、柵門、更樓、碼頭、木橋、攔水堰、水門、地名碑、茶亭、路標、火堆
# 尺寸與走道高度照原本的（places.js 的碰撞與橋面高度不變）；工法多為推定，依據見 docs/考據.md 第三節
import math,random,numpy as np
from mathutils import Matrix,Vector
import arch as A
from arch import *
from parts import *
from houses import T_,mud,damp,tray,pot,cup
from yard import out,bask,hoop,simple
WET=lambda z0,z1,k=.46,moss=.35,L=BEAM:shade(L,lambda p:tuple(v*(k+(1.04-k)*ss(z0,z1,p.z)+.10*nz(p.x*2,p.y*2,p.z*1.5)) for v in mix((1,1,1),(.62,.86,.50),moss*ss(z1+.3,z0,p.z)*ss(-.1,.4,nz(p.x*3,p.y*3,p.z*2)))))
WORN=lambda w,k=.86,L=PLANK,a=0:shade(L,lambda p:tuple(v*(k+.20*(1-ss(.0,w,abs(p[a])))+.08*nz(p.x*1.5,p.y*2.3,1.)) for v in(1,.985,.95)))      # 走久了：中間磨得比較亮
ROCK=lambda s=0.,m=.5,b=0.:paint(lambda p:mix(mix(tuple(C_('#8d887b')*(.80+.22*nz(p.x*2.1+s,p.y*2.1,p.z*2.6)+.12*nz(p.x*7+s,p.y*7,p.z*8))),C_('#5b5547'),.55*ss(b+.28,b,p.z)),C_('#74803f'),m*ss(.10,.45,nz(p.x*2.6+s,p.y*2.6+3,p.z*1.7))*(.35+.65*ss(b+1.1,b,p.z))))
def lamp_(m,x,y,z,s=1.,lo=False):      # 紅燈籠；遠看只要一顆紅
    if lo: m.lathe((x,y,z),[(.08*s,-.24*s),(.215*s,0),(.08*s,.24*s)],'#c0402f',n=5,lay=PLAIN)
    else: lantern(m,x,y,z,s)
def rope(m,x,y,z,r,n=3,h=.034,col='#a08c5c'):      # 藤或草繩：繞幾圈
    for i in range(n): m.lathe((x,y,z+(i-(n-1)/2)*h),[(r,-.016),(r+.016,0),(r,.016)],col,n=7,lay=PLAIN,jit=.08)
def slack(m,a,b,sag,r=.014,col='#a08c5c',k=6):      # 垂著的繩
    a,b=Vector(a),Vector(b); m.tube([(a.lerp(b,i/k)-Vector((0,0,sag*4*(i/k)*(1-i/k))))[:] for i in range(k+1)],r,col,n=4,lay=PLAIN)
def post(m,x,y,z0,z1,r,lean=(0,0),n=7,col=None,tip=0,cut='#b59a6c'):      # 去皮的原木樁；tip 是削尖的長度
    m.cyl((x,y,z0),(x+lean[0],y+lean[1],z1),r*1.06,r*.94,col,n=n,lay=BEAM,cap=not tip)
    if tip:
        P=[(x+lean[0]+math.cos(2*pi*i/n)*r*.94,y+lean[1]+math.sin(2*pi*i/n)*r*.94,z1) for i in range(n)]; q=(x+lean[0]*1.1+r*.15,y+lean[1]*1.1,z1+tip); m.add(P+[q],[[i,(i+1)%n,n] for i in range(n)],cut,lay=PLAIN,jit=.10)
# ======== 木柵：一段四公尺。原木打進土裡，頭削尖，背後兩道橫木用藤綁；有的新換、有的歪了
def stake(lo=False):
    m=Mesh(); q=random.Random(61); C=WET(-.1,.9,.55,.6); N=shade(BEAM,lambda p:tuple(v*(.75+.45*ss(-.1,.7,p.z)) for v in(1.16,1.08,.92)))
    for i in range(9):
        x=-2+i*.5; h=1.98+q.uniform(-.22,.24); r=.155+q.uniform(-.022,.020); lx,ly=q.uniform(-.06,.06),q.uniform(-.05,.05); post(m,x,0,-.4,h,r,(lx,ly),4 if lo else 6,N if i in(2,7) else C,.30)
        if not lo and i%2==0: [m.cyl((x+lx*k,ly*k,z-.028),(x+lx*k,ly*k,z+.028),r+.012,r+.010,'#8f7c50',n=6,cap=False,lay=PLAIN) for z,k in((.68,.45),(1.56,.82))]
    for z in(.68,1.56):
        a,b=(-2.26,.20,z+q.uniform(-.04,.04)),(2.26,.20,z+q.uniform(-.04,.04)); m.cyl(a,b,.070,.060,C,n=3 if lo else 5,lay=BEAM)
    if not lo: stones(m,[(q.uniform(-2,2),q.choice((-.26,.30)),.01,q.uniform(.06,.11)) for _ in range(5)],q)
    return m
# ======== 柵門：兩根大柱、一道橫梁，頂上一小片草遮雨；門扇白天敞開靠著
def gate(lo=False):
    m=Mesh(); q=random.Random(62); C=WET(-.1,.9,.55,.6)
    for s in(-1,1):
        post(m,s*2,0,-.4,4.2,.20,n=5 if lo else 8,col=C); lo or m.lathe((s*2,0,-.05),[(.36,0),(.34,.14),(.24,.26)],block(-.05,.3,.72,.6),n=9,lay=LIME); lo or post(m,s*1.72,.42,-.3,1.55,.075,(s*.16,-.30),5,C)      # 斜撐
        for i in range(4): post(m,s*(2.42+i*.33),q.uniform(-.02,.02),-.4,2.2+q.uniform(-.2,.16),.15,(q.uniform(-.04,.04),0),4 if lo else 6,C,.28)
        m.cyl((s*2.1,.18,1.5),(s*3.6,.18,1.55),.065,.06,C,n=3 if lo else 5,lay=BEAM); [rope(m,s*2,0,z,.205,2) for z in(() if lo else (3.52,3.86))]
        k=Mesh()      # 門扇：四片厚板、兩道橫檔
        for i in range(1 if lo else 4): k.box((.89 if lo else .23+.44*i,0,1.28),(1.74 if lo else .42,.055,2.30+q.uniform(-.05,.05)),damp(PLANK,.1,.8,.6,.3),lay=PLANK,bev=0 if lo else .01)
        for z in(() if lo else (.55,2.0)): k.box((.90,.05,z),(1.76,.05,.15),None,lay=BEAM,bev=0)
        m.join(k,T_(s*1.80,.16,.02,pi/2))
    m.cyl((-2.62,0,3.70),(2.62,0,3.72),.165,.155,None,n=5 if lo else 8,lay=BEAM)
    m.box((0,-.05,3.15),(1.80,.10,.62),'#3a2c22',lay=PLANK,bev=0); m.box((0,-.108,3.15),(1.62,.02,.46),'#d6c08a',lay=PLAIN,bev=0)      # 匾：字由 places.js 的 plaque 貼上去，位置要對
    if not lo:
        for x in(-.62,.62): m.cyl((x,-.04,3.44),(x,-.04,3.60),.022,.022,WD2,n=4,cap=False)
        for s in(-1,1): m.cyl((s*1.90,0,3.02),(s*1.34,0,3.62),.055,.05,None,n=5,lay=BEAM); m.box((s*.86,-.055,3.15),(.09,.13,.66),None,lay=BEAM,bev=.01)      # 斜撐、匾框
        for x in(-2,2): m.cyl((x,-.62,4.02),(x,.62,4.02),.07,.07,None,n=6,lay=BEAM)
    thatch(m,2.75,.86,4.08,.62,lo=lo,nl=4,T=.20,seed=6,tone=(.6,.75),battens=(.45,)); [lamp_(m,s*1.36,-.16,2.98,1.,lo) for s in(-1,1)]; lo or [m.cyl((s*1.36,-.16,3.46),(s*1.36,-.10,3.62),.012,.012,WD2,n=3,cap=False) for s in(-1,1)]; return m
# ======== 更樓：巡更、看火、看水的高台，掛一面銅鑼
def tower(lo=False):
    m=Mesh(); q=random.Random(63); C=WET(-.1,1.1,.55,.6)
    for a in(-1,1):
        for b in(-1,1): post(m,a*1.25,b*1.25,-.3,6.0,.125,(-a*.36,-b*.36),4 if lo else 7,C); lo or m.lathe((a*1.25,b*1.25,-.05),[(.26,0),(.22,.12)],block(-.05,.2,.72,.6),n=7,lay=LIME)
    P=lambda a,b,z:(a*(1.25-.36*(z+.3)/6.3),b*(1.25-.36*(z+.3)/6.3),z)
    for z0,z1 in((.55,2.15),(2.25,3.85)):
        for s in(-1,1): m.cyl(P(-1,s,z0),P(1,s,z1),.05,.045,None,n=3 if lo else 5,lay=BEAM); m.cyl(P(s,1,z0),P(s,-1,z1),.05,.045,None,n=3 if lo else 5,lay=BEAM)
        for s in(-1,1): m.cyl(P(-1.06,s,z1+.06),P(1.06,s,z1+.06),.06,.06,None,n=3 if lo else 5,lay=BEAM); m.cyl(P(s,-1.06,z1+.12),P(s,1.06,z1+.12),.06,.06,None,n=3 if lo else 5,lay=BEAM)
    for i in range(1 if lo else 9): x=0 if lo else -1.26+2.52*(i+.5)/9; m.box((x,q.uniform(-.03,.03),4.04),(2.5 if lo else .265,2.72+q.uniform(-.08,.08),.07),WORN(1.2),lay=PLANK,bev=0 if lo else .01)
    for z in(4.46,4.88):
        for s in(-1,1): m.cyl((-1.05,s*1.0,z),(1.05,s*1.0,z),.038,.034,None,n=3 if lo else 5,lay=BAM); m.cyl((s*1.0,-1.05,z+.04),(s*1.0,1.05,z+.04),.038,.034,None,n=3 if lo else 5,lay=BAM)
    for s in(-1,1): m.cyl((s*.30,-1.82,-.05),(s*.26,-1.12,4.55),.045,.04,None,n=3 if lo else 6,lay=BAM)
    for i in range(0 if lo else 10): t=(i+.7)/11; y=-1.82+.70*t*1.02; m.cyl((-.40,y,4.55*t),(.40,y,4.55*t),.030,.028,None,n=3 if lo else 5,lay=BAM)
    thatch(m,1.62,1.55,5.55,1.15,lo=lo,nl=4,T=.22,seed=8,tone=(.5,.7))
    if lo: return m
    k=Mesh(); k.lathe((0,0,0),[(0,.012),(.15,.0),(.21,.018),(.225,.06),(.205,.075)],'#a8813c',n=13,lay=PLAIN); m.join(k,T_(.55,-1.02,5.05)@Matrix.Rotation(pi/2,4,'X')); m.cyl((.55,-1.02,5.26),(.55,-1.0,5.56),.008,.008,'#7a6040',n=3,cap=False,lay=PLAIN); jar(m,-.55,.5,.62,4.08); return m
# ======== 渡口木棧：木樁上架橫木、直木，再鋪破開的木板；泡水的地方發黑長苔
def dock(lo=False):
    m=Mesh(); q=random.Random(64); C=WET(-.9,.55,.36,.8); y=.28; i=0
    while y>-7.70:      # 板子寬窄不一，留縫，走久了中間磨亮
        w=1.0 if lo else q.uniform(.24,.36); L=2.28+q.uniform(-.10,.14); m.box((q.uniform(-.03,.03),y-w/2,.622+q.uniform(-.008,.010)),(L,w-.024,.082),WORN(.8,.98 if i in(5,14) else .80),rot=(q.uniform(-.012,.012),0,q.uniform(-.012,.012)),lay=PLANK,bev=0 if lo else .008,jit=.12,hide='z'); y-=w; i+=1
    for x in(-.86,0,.86): m.cyl((x,.35,.485),(x+q.uniform(-.03,.03),-7.62,.485),.090,.078,C,n=3 if lo else 6,lay=BEAM)
    for i in range(4):
        y=-i*2.3; m.cyl((-1.30,y+.14,.335),(1.30,y+.14,.335),.085,.080,C,n=3 if lo else 6,lay=BEAM); lo or m.cyl((-1.0,y,-1.5),(1.0,y,.25),.045,.042,C,n=4,lay=BEAM)
        for s in(-1,1): post(m,s*1.04,y,-2.8,1.30 if i%2==0 else .60,.125,(-s*.04,0),4 if lo else 7,C); lo or rope(m,s*1.0,y+.02,.36,.135,3)
    if lo: post(m,1.0,-6.9,.60,2.62,.052,(0,0),4); lamp_(m,1.38,-6.9,2.12,.9,True); m.lathe((-.72,-.42,.67),[(.12,0),(.22,.25),(.15,.45),(0,.45)],'#7d5138',n=6); return m
    for s,a in((-1,0),(1,0),(-1,2)): rope(m,s*1.0,-a*2.3,1.02,.125,3,col='#b39c66')
    slack(m,(-1.0,0,1.02),(-1.0,-4.6,1.02),.34); post(m,1.0,-6.9,.60,2.62,.052,(0,0),6); m.cyl((.92,-6.9,2.52),(1.46,-6.9,2.56),.028,.024,None,n=5,lay=BEAM); m.cyl((1.0,-6.9,2.18),(1.30,-6.9,2.52),.018,.018,None,n=4,lay=BEAM); lantern(m,1.38,-6.9,2.12,.9)
    for s in(-1,1): m.cyl((-1.28,-6.35+s*.21,.72),(-1.62,-6.35+s*.21,-1.3),.042,.040,C,n=5,lay=BEAM)      # 下水的木梯
    for j in range(5): t=.10+.17*j; m.cyl((-1.28-.34*t,-6.62,.72-2.02*t),(-1.28-.34*t,-6.08,.72-2.02*t),.028,.028,C,n=4,lay=BEAM)
    jar(m,-.72,-.42,.80,.67); jar(m,-.74,-1.0,.56,.67,'#8a5f41'); bask(m,.72,-.55,.67,.27,.36,fill='#6f8f4a'); m.cyl((.98,-3.3,.70),(1.10,-6.3,.74),.022,.018,None,n=5,lay=BAM); slack(m,(1.0,-4.6,1.0),(1.16,-5.4,.68),-.02,.012); m.lathe((.88,-5.2,.67),[(.15,0),(.17,.03),(.15,.06),(.12,.03)],'#a8925f',n=9,lay=PLAIN); return m
# ======== 木橋：三根大木拱成橋身，鋪橫板，扶手是去皮的雜木，接頭用藤纏
def bridge(lo=False):
    m=Mesh(); q=random.Random(65); L=11.; z=lambda y:.95+.5*math.cos(y/L*pi); a=lambda y:math.atan(-.5*pi/L*math.sin(y/L*pi)); C=WET(-1.3,.35,.36,.8); y=-L/2-.12; i=0
    while y<L/2+.06:
        w=1.12 if lo else q.uniform(.25,.37); c=y+w/2; m.box((q.uniform(-.04,.04),c,z(c)+q.uniform(-.008,.008)),(2.06+q.uniform(-.12,.12),w-.022,.085),WORN(.75,.80 if i%9 else 1.04),rot=(a(c),0,q.uniform(-.02,.02)),lay=PLANK,bev=0 if lo else .008,jit=.12,hide='z'); y+=w; i+=1
    for x in(-.78,.78) if lo else (-.78,0,.78): N=5 if lo else 8; m.tube([(x,-L/2-.25+(L+.5)*i/N,z(-L/2-.25+(L+.5)*i/N)-.14) for i in range(N+1)],.10,C,n=4 if lo else 6,lay=BEAM)
    Y=[-L/2+.3+(L-.6)*i/5 for i in range(6)]
    for i,y in enumerate(Y):
        dp=-1.7 if 0<i<5 else -.3
        for s in(-1,1): post(m,s*(1.16 if dp<-1 else 1.0),y,dp,z(y)+.92,.080,(-s*(.17 if dp<-1 else 0),0),3 if lo else 6,C); lo or rope(m,s*.99,y,z(y)+.80,.082,2); lo or rope(m,s*1.0,y,z(y)-.20,.088,2)
        m.cyl((-1.22,y+.10,z(y)-.29),(1.22,y+.10,z(y)-.29),.072,.068,C,n=3 if lo else 6,lay=BEAM)
        if 0<i<5 and not lo: m.cyl((-1.10,y,-1.05),(1.04,y,z(y)-.42),.038,.035,C,n=4,lay=BEAM); m.cyl((1.10,y+.07,-1.05),(-1.04,y+.07,z(y)-.42),.038,.035,C,n=4,lay=BEAM)
    for s in(-1,1):      # 扶手：一段接一段，接頭疊著
        for i in range(5): m.cyl((s*.965,Y[i]-.20,z(Y[i])+.80+.02*(i%2)),(s*.965,Y[i+1]+.20,z(Y[i+1])+.80+.02*(i%2)),.046,.040,None,n=3 if lo else 6,lay=BEAM); lo or m.cyl((s*1.02,Y[i]-.08,z(Y[i])+.42),(s*1.02,Y[i+1]+.08,z(Y[i+1])+.42),.030,.027,None,n=5,lay=BAM)
    return m
# ======== 攔水堰：打樁、編竹、裝卵石的竹籠橫在溪裡，把水擋進圳頭
def weir():
    m=Mesh(); q=random.Random(66); C=WET(-.5,.6,.36,.8)
    for i in range(20): post(m,-9.5+i,q.uniform(-.05,.05),-1.6,.62+q.uniform(-.14,.20),.095,(q.uniform(-.08,.08),q.uniform(-.05,.05)),5,C)
    for z in(-.22,.10,.40): m.tube([(-9.8+19.6*i/20,.10*(1 if i%2 else -1),z+.02*math.sin(i*1.7)) for i in range(21)],.075,damp(WEAVE,-.4,.9,.5,.5),n=4,lay=WEAVE)
    for i in range(6):      # 竹籠：一條條肥短的石籠疊在下游側
        x=-8.0+i*3.2; m.tube([(x-1.55,.62,-.30),(x-1.30,.62,-.14),(x+q.uniform(-.1,.1),.66,-.10),(x+1.30,.62,-.14),(x+1.55,.62,-.30)],[.16,.40,.44,.40,.16],damp(WEAVE,-.5,.6,.55,.5),n=8,lay=WEAVE,k=.6); stones(m,[(x+q.uniform(-1.2,1.2),.62+q.uniform(-.25,.25),.17+q.uniform(-.05,.05),q.uniform(.14,.20)) for _ in range(5)],q,'#7f7b6e')
    stones(m,[(q.uniform(-9.4,9.4),q.uniform(-.75,-.35),-.22,q.uniform(.20,.34)) for _ in range(9)]+[(q.uniform(-9.4,9.4),q.uniform(1.0,1.5),-.34,q.uniform(.20,.36)) for _ in range(9)],q,'#7f7b6e'); return m
def sluice():      # 圳頭水門：石柱開槽，厚木板閘門可以往上提
    m=Mesh(); D=block(-.4,.9,.55,.8)
    for s in(-1,1): m.box((s*1.12,0,.62),(.42,.56,2.24),D,lay=LIME,bev=.04); m.box((s*1.12,-.0,1.90),(.52,.66,.34),block(1.6,.4,.85,.3),lay=LIME,bev=.05)
    m.box((0,0,2.16),(3.0,.50,.22),block(2.0,.3,.85,.4),lay=LIME,bev=.04)
    for i in range(4): m.box((0,.02,.32+i*.30),(1.84,.13,.285),damp(PLANK,-.1,1.2,.45,.6),lay=PLANK,bev=.012)
    for s in(-1,1): m.box((s*.62,-.06,.85),(.13,.06,1.35),None,lay=BEAM,bev=0); m.cyl((s*.62,-.02,1.4),(s*.62,-.02,2.72),.045,.045,None,n=6,lay=BEAM)
    m.cyl((-.95,-.02,2.72),(.95,-.02,2.72),.075,.070,None,n=7,lay=BEAM); [rope(m,s*.62,-.02,2.60,.05,3) for s in(-1,1)]; stones(m,[(s*(1.45+.2*i),-.35+.3*i,-.16,.24) for s in(-1,1) for i in range(3)],random.Random(5)); return m
# ======== 地名碑：一整塊砂岩立石，圓首、碑面磨平、四邊留一道框，字跡漫漶；腳下半埋的石座與青苔
def stele():
    m=Mesh(); q=random.Random(67); W,H,Tk=.37,1.62,.115; O=[(-W,.10),(-W*.985,.55),(-W*1.0,1.05),(-W*.97,1.36),(-W*.80,1.52),(-W*.42,1.605),(0,1.63),(W*.42,1.60),(W*.80,1.525),(W*.98,1.35),(W*1.0,1.0),(W*.98,.50),(W,.10)]; O=[(x+q.uniform(-.010,.010),z) for x,z in O]; col=ROCK(2.,.55,.05); n=len(O); I=lambda k,d:[(x*k,.10+(z-.10)*(1-(1-k)*.62)-(0 if z>.2 else -.04*(1-k)*4),d) for x,z in O]
    R=[[(x,Tk*1.05,z) for x,z in O],[(x,Tk*.72,z) for x,z in O],[(x,-Tk*.72,z) for x,z in O]]; R=[[(x,Tk,z) for x,z in O],[(x,-Tk+.02,z) for x,z in O],[(x*.955,-Tk,.10+(z-.10)*.972+.004) for x,z in O],[(x*.85,-Tk,.10+(z-.10)*.90+.035) for x,z in O],[(x*.825,-Tk+.018,.10+(z-.10)*.885+.042) for x,z in O]]
    V=[p for r in R for p in r]; m.add(V,[[j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1] for j in range(4) for i in range(n-1)],col,lay=PLAIN,jit=.03); m.add(R[0],[list(range(n))],col,lay=PLAIN,jit=.03); m.add(R[4],[list(range(n))[::-1]],'#7c7868',lay=PLAIN,jit=0)      # 碑面後面墊一片，碑首的弧和碑面之間才不會看穿
    zs=[.10+1.38*i/8 for i in range(9)]; hw=lambda z:.825*W*(1 if z<1.18 else max(.30,math.sqrt(max(0,1-((z-1.18)/.42)**2.4)))); G=[(hw(z)*(k/3-1),-Tk+.016,z) for z in zs for k in range(7)]; m.add(G,[[j*7+k,j*7+k+1,(j+1)*7+k+1,(j+1)*7+k] for j in range(8) for k in range(6)],paint(lambda p:tuple(v*1.07 for v in col(p))),lay=PLAIN,smooth=True,jit=0)
    for c in(0,2):      # 兩旁的小字風化得只剩凹痕；中間一行留給 places.js 刻地名
        for r in range(7):
            x=(c-1)*.195; s=.032; z=1.20-.135*r
            for h,u in((1,-.55),(1,.05),(1,.62),(0,-.30),(0,.34)):      # 三橫兩豎，長短不一，看得出原本有字、讀不出是什麼
                if q.random()<.22: continue
                m.box((x+(q.uniform(-.2,.2) if h else u)*s,-Tk+.0135,z+(u if h else q.uniform(-.2,.2))*s),(s*(q.uniform(.9,1.6) if h else .17),.003,s*(.15 if h else q.uniform(.7,1.4))),'#74705f',lay=PLAIN,bev=0,hide='XxZzY',jit=.08,rot=(0,q.uniform(-.08,.08),0))
    V=[]; b=ROCK(5.,.8,-.05); N=11      # 石座：不成形的塊石
    for j,(r,z) in enumerate(((1.16,-.55),(1.12,.06),(.98,.19),(.70,.235))): V+=[(math.cos(2*pi*i/N)*.55*r*(1+.09*nz(i*1.3,j*.4,2.)),math.sin(2*pi*i/N)*.36*r*(1+.09*nz(i*1.3,j*.4,7.)),z+.015*nz(i*1.,j*1.,3.)) for i in range(N)]
    m.add(V,[[j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i] for j in range(3) for i in range(N)]+[[3*N+i for i in range(N)]],b,lay=PLAIN,jit=.04); return m      # 常立在坡上：石座埋深一點，旁邊不放散石
# ======== 火堆：一圈石頭、交叉的柴，三根竹竿吊一把水壺
def camp():
    m=Mesh(); q=random.Random(68); stones(m,[(math.cos(i*pi/4+q.uniform(-.1,.1))*.54,math.sin(i*pi/4)*.54,.05,q.uniform(.12,.17)) for i in range(8)],q,'#7d786b'); m.add([(math.cos(i*pi/4)*.46,math.sin(i*pi/4)*.46,.015) for i in range(8)],[list(range(8))],'#4a453f',lay=PLAIN,jit=0)
    char=paint(lambda p:mix(C_('#231a15'),C_('#7a5a3c'),ss(.16,.50,math.hypot(p.x,p.y))))
    for i in range(6): a=i*pi/3+q.uniform(-.2,.2); m.cyl((math.cos(a)*q.uniform(.44,.58),math.sin(a)*.5,.05),(-math.cos(a)*.10,-math.sin(a)*.10,.20+.03*(i%2)),.045,.036,char,n=5,lay=BEAM)
    T=(0,0,1.42); [m.cyl((math.cos(a)*.62,math.sin(a)*.62,-.05),(-math.cos(a)*.06,-math.sin(a)*.06,1.50),.022,.018,None,n=5,lay=BAM) for a in(.5,2.6,4.7)]; rope(m,0,0,1.38,.040,3); m.cyl((0,0,1.36),(0,0,.86),.008,.008,'#4a4038',n=3,cap=False,lay=PLAIN); m.tube([(math.cos(a)*.15,0,.70+math.sin(a)*.17) for a in np.linspace(.0,pi,7)],.009,'#3a3633',n=4,lay=PLAIN); m.lathe((0,0,.50),[(.05,0),(.135,.03),(.165,.10),(.150,.18),(.085,.215),(.080,.235),(.02,.25),(.0,.27)],'#3c3835',n=11,lay=PLAIN); m.cyl((.13,0,.62),(.25,0,.70),.026,.015,'#3c3835',n=5,lay=PLAIN); return m
# ======== 茶亭：路邊歇腳的草亭，備一缸茶水給過路人（奉茶），兩邊長凳
def pavilion(lo=False):
    m=Mesh(); q=random.Random(69); m.box((0,0,.03),(3.9,3.3,.14),damp(RUBBLE,-.05,.2,.75,.4),lay=RUBBLE,bev=0 if lo else .04); lo or stones(m,[(q.uniform(-2.0,2.0),s*1.68,-.05,q.uniform(.10,.15)) for s in(-1,1) for _ in range(4)],q)
    for a in(-1,1):
        for b in(-1,1): post(m,a*1.7,b*1.4,.08,2.56,.092,n=4 if lo else 7); lo or m.lathe((a*1.7,b*1.4,.08),[(.17,0),(.16,.10),(.11,.14)],'#98917f',n=8,lay=LIME); lo or [m.cyl((a*1.7,b*1.4,2.02),(a*(1.7-.46*k),b*(1.4-.46*(1-k)),2.48),.030,.028,None,n=4,lay=BEAM) for k in(0,1)]
        m.cyl((a*1.7,-1.82,2.50),(a*1.7,1.82,2.50),.080,.075,None,n=4 if lo else 6,lay=BEAM); [m.box((a*1.42+k,0,.50),(.20,2.46,.06),WORN(.9,.84,BEAM,1),lay=BEAM,bev=0 if lo else .01) for k in(-.115,.115)]; [m.box((a*1.42,y,.28),(.36,.10,.40),None,lay=BEAM,bev=0) for y in(-.95,.95)]
    for b in(-1,1): m.cyl((-2.0,b*1.4,2.62),(2.0,b*1.4,2.62),.075,.070,None,n=4 if lo else 6,lay=BEAM)
    thatch(m,2.34,1.98,2.52,1.30,lo=lo,nl=5,T=.24,seed=9,tone=(.45,.65))
    if lo: m.box((0,.74,.40),(1.1,.5,.58),None,lay=PLANK,bev=0); m.lathe((-.18,.76,.69),[(.14,0),(.25,.28),(.17,.52),(0,.52)],'#7a4f36',n=6); lamp_(m,0,-1.45,2.02,.8,True); return m
    for x in(-.42,.42): m.box((x,.74,.36),(.08,.44,.54),None,lay=BEAM,bev=0)      # 茶几：一缸茶、木蓋、葫蘆瓢、倒扣的碗
    m.box((0,.74,.66),(1.16,.54,.06),None,lay=PLANK,bev=.01); jar(m,-.18,.76,.92,.69,'#7a4f36'); m.lathe((-.18,.76,1.205),[(0,0),(.20,0),(.20,.025),(.03,.03),(.03,.07),(0,.07)],None,n=9,lay=PLANK); [m.lathe((.22+.15*(i%2),.62+.15*(i//2),.69),[(.066,0),(.050,.030),(.026,.048),(.026,.056),(0,.056)],['#dcdccf','#c9d2d0'][i%2],n=8,lay=PLAIN) for i in range(5)]
    lantern(m,0,-1.45,2.02,.8); m.lathe((1.46,-1.02,.53),[(.25,0),(.24,.012),(.14,.075),(.05,.135),(0,.155)],'#bfa062',n=11,lay=WEAVE,k=2.2); return m      # 誰忘了一頂笠
def sign():      # 路標：木柱、兩塊指路的木板
    m=Mesh(); q=random.Random(70); post(m,0,0,-.2,2.30,.085,(.03,0),7,WET(-.1,.7,.55,.5)); m.box((.35,-.08,1.95),(1.15,.055,.30),damp(BEAM,1.6,.8,.85),lay=BEAM,rot=(0,.03,0),bev=.02); m.add([(.92,-.108,1.80),(1.10,-.108,1.93),(.92,-.108,2.08),(.92,-.052,1.80),(1.10,-.052,1.93),(.92,-.052,2.08)],[[0,1,2],[5,4,3],[0,3,4,1],[1,4,5,2]],damp(BEAM,1.6,.8,.85),lay=BEAM); m.box((-.30,-.08,1.52),(1.02,.055,.28),damp(BEAM,1.2,.8,.85),lay=BEAM,rot=(0,-.05,0),bev=.02); [rope(m,.01,0,z,.088,3) for z in(1.95,1.52)]; stones(m,[(.16,-.12,.0,.11),(-.15,-.08,.0,.10),(.02,.17,.0,.10)],q); return m
def build():
    out(stake(),'stake',.7,lo=stake(True)); A.smithy(roof=thatch).ao(1.,.8,12,True).obj('smithy'); A.smithy(True,thatch).ao(1.,.7,8,True).obj('smithy_L')
    for f,n,d in((gate,'gate',1.2),(tower,'tower',1.2),(dock,'dock',1.),(bridge,'bridge',.9),(pavilion,'pavilion',1.2)): out(f(),n,d,lo=f(True))
    out(stele(),'stele',.6,.12,.12)
    for f,n,d in((weir,'weir',.7),(sluice,'sluice',.7),(camp,'camp',.5),(sign,'sign',.5)): out(f(),n,d,None)
