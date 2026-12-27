# 房舍：草厝、帶灶腳的草厝、石頭厝、瓦厝、頂店、茶館、布店、公館、仙公廟，以及豬稠、牛稠、古亭畚、草棚
# 考據見 docs/考據.md 第三節
import math,random
from mathutils import Matrix
import arch as A
from arch import *
from parts import *
T_=lambda x=0,y=0,z=0,r=0:Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')
def mud(b):
    """抹泥牆：牆腳返潮發暗、簷下乾淨"""
    def f(p): d=ss(.0,.75,p.z-b); n=nz(p.x*.7,p.y*.7,p.z*.9)*.5+nz(p.x*2.1,p.y*2.1,p.z*2.)*.25; k=.80+.24*d+.10*n; return (k*(1-.03*(1-d)),k*(.985+.015*d),k*(.93+.07*d))
    return shade(ADOBE,f)
def damp(L,b,h=.5,k=.72,moss=0.):
    def f(p): d=ss(0,h,p.z-b); n=nz(p.x*1.1,p.y*1.1,p.z)*.12; v=k+(1-k)*d+n; g=moss*(1-d)*ss(-.1,.3,nz(p.x*.9,p.y*.9,p.z*1.7+5)); return mix((v*(.94+.06*d),v,v*(.88+.12*d)),(.50,.62,.33),g)
    return shade(L,f)
def lamplit(m,x0,x1,y,z0,z1):    # 屋裡：越往上越暗的一面後牆
    m.add([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[[0,1,2,3]],paint(lambda p:mix(C_('#4a3a2b'),C_('#1d1713'),ss(z0,z1,p.z))),lay=ADOBE,jit=0)
def cao(m,q,cx=0,cy=0,w=6.2,d=4.2,b=.5,h=2.14,H=1.95,led=.16,porch=1.05,out=.86,wall='mud',win=(),dr=(0,1.05,1.86,0),spots=((),(),()),tone=(.40,.75),seed=1,lo=False,eave=.26,posts=True,ty=0,gx=.52,back=(),couplet=True,skip=''):
    """草厝的身體：亂石台基與牆腳、開了門窗的厚牆、疊層草頂。wall：mud 抹泥土埆、stone 砌石、wattle 上半編竹夾泥。回傳座標給外面擺東西"""
    yf=cy-d/2; D=d/2+out; z0=b+h-eave; W=w/2+gx; gz=lambda y:z0+H*max(0,1-abs(y-cy)/D)**1.06-.10; WL,WC,US=(ADOBE,mud(b),TUBI) if wall!='stone' else (RUBBLE,damp(RUBBLE,b,.6,.80,.4),RUBBLE)
    m.box((cx,cy-porch*.4,led/2-.2),(w+.44,d+porch,led+.4),damp(RUBBLE,-.1,.3,.72,.5),lay=RUBBLE,bev=0 if lo else .05,jit=0); m.box((cx,cy,b/2+.05),(w+.12,d+.12,b-.02),damp(RUBBLE,led,.4,.74,.5),lay=RUBBLE,bev=0 if lo else .04,jit=0)
    if lo:
        m.box((cx,cy,b+h/2),(w,d,h),None,lay=WL,bev=0,jit=0)
        for s in(-1,1): x=cx+s*w/2; m.add([(x,cy-d/2,b+h-.3),(x,cy+d/2,b+h-.3),(x,cy+d/2,gz(cy+d/2)),(x,cy,gz(cy)),(x,cy-d/2,gz(cy-d/2))],[[0,1,2,3,4] if s>0 else [4,3,2,1,0]],None,lay=WL,jit=0)
        for x,z,a,c,*k in win: m.deco(cx+x,b+z,a+.1,c+.1,yf-.02,W_BAM)
        if dr: m.deco(cx+dr[0],b+dr[2]/2,dr[1]+.1,dr[2]+.05,yf-.02,D_DOOR,DOOR)
        thatch(m,W,D,z0,H,cx,cy,lo=True,seed=seed,tone=tone); return dict(yf=yf,D=D,z0=z0,W=W,b=b,led=led,gz=gz)
    holes=[rect(cx+x-a/2,cx+x+a/2,b+z-c/2,b+z+c/2) for x,z,a,c,*k in win]+([rect(cx+dr[0]-dr[1]/2,cx+dr[0]+dr[1]/2,b-.02,b+dr[2])] if dr else [])
    def panel_(O,U,ol,op,sp,g):
        if wall=='wattle':      # 上半編竹夾泥，泥掉了露出竹編
            flaked(m,O,U,ol,op,[(a,e,r1,r2) for a,e,r1,r2 in sp],q,ADOBE,BAM,WC,'#8c6f47',grid=g,deep=.10,dcol='#a98a5e')
        elif wall=='stone': wallp(m,O,U,ol,op,RUBBLE,WC,g); [sidewall(m,O,U,h_,.22,LIME,'#8c8674') for h_ in op]
        else: flaked(m,O,U,ol,op,sp,q,col=WC,grid=g,deep=.16,dcol='#a98a5e')
    if 'f' not in skip: panel_((0,yf,0),(1,0,0),rect(cx-w/2,cx+w/2,b,b+h+.12),holes,[(cx+a,b+e,r1,r2) for a,e,r1,r2 in spots[0]],.8)
    if 'b' not in skip: wallp(m,(0,cy+d/2,0),(-1,0,0),rect(-cx-w/2,-cx+w/2,b,b+h+.12),[],WL,WC,grid=1.1)
    for s in(-1,1):
        if ('l' if s<0 else 'r') in skip: continue
        ol=[(s*cy-d/2,b),(s*cy+d/2,b)]+[(s*(cy+y),gz(cy+y)) for y in((d/2,d*.25,0,-d*.25,-d/2) if s>0 else (-d/2,-d*.25,0,d*.25,d/2))]; panel_((cx+s*w/2,0,0),(0,s,0),ol,[],[(s*cy+a,b+e,r1,r2) for a,e,r1,r2 in spots[1 if s<0 else 2]],.95)
    if wall=='stone':     # 轉角與門窗邊用整塊石條交疊
        for sx in(-1,1):
            for sy in(-1,1):
                if sy>0 and 'b' in skip: continue
                for k in range(5): L=(.46,.24) if k%2 else (.26,.44); m.box((cx+sx*(w/2-L[0]/2+.03),cy+sy*(d/2-L[1]/2+.03),b+h*(k+.5)/5),(L[0],L[1],h/5-.015),block(b,.8,.80,.6,'#a89e84'),lay=LIME,bev=.025,jit=.16,hide='zZ')
    for x,z,a,c,*k in win: bars(m,cx+x,yf,b+z,a,c,**(k[0] if k else {}))
    if dr: door(m,cx+dr[0],yf,b-.02,dr[1],dr[2],gap=dr[3],couplet=couplet); m.box((cx+dr[0],yf-.36,led+(b-led)*.40),(1.5,.44,(b-led)*.80),damp(STONE,led,.3),lay=STONE,bev=.03,jit=0)
    if posts:
        y=cy-D+.30
        for x in(posts if isinstance(posts,(list,tuple)) else (cx-w/2+.10,cx+w/2-.10)): m.cyl((x,y,led+.10),(x,y,z0+.06),.058,.050,WD2,n=7,lay=BEAM,cap=False); m.box((x,y,led+.05),(.24,.24,.14),'#98917f',lay=LIME,bev=.03)
        m.cyl((cx-W+.05,y,z0+.07),(cx+W-.05,y,z0+.07),.050,.046,None,n=6,lay=BAM)
    thatch(m,W,D,z0,H,cx,cy,seed=seed,tone=tone,typhoon=ty); return dict(yf=yf,D=D,z0=z0,W=W,b=b,led=led,gz=gz)
# ======== 草厝一：三間、泥牆剝落。簷下放農具、簑衣、蒜頭、番麥
def caocuo(lo=False):
    m=Mesh(); q=random.Random(1); w=6.2
    K=cao(m,q,w=w,win=[(-w*.32,1.17,.80,.66),(w*.32,1.17,.80,.66)],spots=([(-w/2+.62,.42,.50,.30),(w/2-.50,1.70,.34,.20),(w*.17,.30,.30,.20)],[(-.2,.36,.55,.26)],[(.7,.42,.62,.34),(-.9,1.55,.40,.26)]),lo=lo); yf,led,b,z0=K['yf'],K['led'],K['b'],K['z0']
    if lo: return m
    stones(m,[(-w/2-.22,-1.2,.03,.15),(w/2+.24,-1.65,.03,.17),(-w/2+.4,yf-1.02,.02,.13),(1.35,yf-1.03,.0,.11)],q)
    jar(m,2.55,-2.66,1.12,led,lid=True); jar(m,2.02,-2.70,.80,led); bench(m,-w*.32,yf-.52,1.2,led); basket(m,-w/2+.18,yf-.62,.92,'#8e4f45',led)
    hoe(m,-.98,yf,led,1.42); broom(m,-1.20,yf-.10,led); pole(m,1.02,yf,led,1.52); cape(m,w/2-.36,yf,b+1.62,.50,.62); hat(m,w/2-.36,yf-.17,b+1.80)
    oillamp(m,.86,yf-.05,b+1.42); bunch(m,1.18,yf-.30,z0-.10,5); bunch(m,1.42,yf-.30,z0-.10,4,'#d2a03c',kind='corn'); k=Mesh(); logs(k,0,0,0,8,5,.52,q=q); m.join(k,T_(w/2+.36,-.35,0,pi/2)); return m
# ======== 草厝二：旁邊接一間灶腳。灶不設煙囪，山牆上留氣孔；石水槽接竹管引來的山泉
def caocuo2(lo=False):
    m=Mesh(); q=random.Random(22); x1=2.72
    K=cao(m,q,cx=-1.15,w=5.4,d=4.0,h=2.16,H=1.9,win=[(-1.72,1.17,.74,.62),(1.62,1.17,.74,.62)],dr=(0,1.02,1.84,.0),spots=([(-.95,.45,.34,.26),(2.35,.40,.30,.24)],[(.6,.50,.60,.30),(-.9,1.4,.36,.24)],[]),tone=(.70,.42),seed=4,lo=lo)
    k=cao(m,q,cx=x1,cy=.40,w=2.35,d=3.2,b=.45,h=1.72,H=1.42,porch=.70,out=.66,wall='wattle',win=[],dr=(-.30,.86,1.62,1.05),spots=([(.76,.52,.24,.30)],[],[(-.75,.95,.42,.34),(.65,.60,.36,.42)]),tone=(.55,.80),seed=7,lo=lo,posts=False,gx=.40,skip='l',couplet=False)
    if lo: return m
    yf,led,b,z0=K['yf'],K['led'],K['b'],K['z0']; xr=x1+2.35/2
    m.box((xr+.02,.30,b+1.98),(.05,.46,.26),'#241d18',lay=PLAIN,bev=0,hide='x'); [m.box((xr+.05,.30+a,b+1.98),(.04,.05,.28),WD,lay=BEAM,bev=0,hide='x') for a in(-.16,0,.16)]     # 氣孔
    basin(m,3.62,-1.95,0,.92,.54,.46); m.tube([(4.35,.9,.95),(4.02,-.6,.80),(3.78,-1.72,.66)],.036,'#9aa05a',n=6,lay=BAM); m.cyl((4.10,-.35,-.1),(4.06,-.32,.80),.024,.020,None,n=5,lay=BAM); m.cyl((3.78,-1.73,.645),(3.72,-1.86,.40),.012,.007,'#b9d3d2',n=5,lay=PLAIN,cap=False)
    logs(m,2.42,-1.75,.16,4,5,.46,q=q); pails(m,2.05,-1.98,.16); jar(m,-3.55,yf-.62,1.05,led,lid=True); bench(m,-2.75,yf-.50,1.15,led); basket(m,.92,yf-.55,.95,'#6f9148',led); hoe(m,.62,yf,led,1.4); pole(m,-1.98,yf,led,1.5)
    oillamp(m,-.30,yf-.05,b+1.40); bunch(m,-2.95,yf-.30,z0-.10,5); bunch(m,.10,yf-.30,z0-.10,4,'#8e4a45',r=.05); cape(m,.78,yf,b+1.66,.46,.58); hat(m,-3.5,yf-.06,b+1.55); stones(m,[(-4.05,-1.3,.02,.15),(4.15,-1.3,.03,.16),(3.05,-2.10,.02,.12)],q); return m
def pails(m,x,y,z,k=1.):
    m.lathe((x,y,z),[(0,.02),(.115*k,.02),(.115*k,0),(.14*k,0),(.165*k,.27*k),(.145*k,.27*k),(.125*k,.05)],None,n=10,lay=PLANK); m.lathe((x,y,z+.18*k),[(.158*k,0),(.164*k,.02)],'#a08c4e',n=10,lay=BAM); m.tube([(x+.152*k*math.cos(t),y,z+.26*k+.20*k*math.sin(t)) for t in np.linspace(0,pi,6)],.011,'#8a6a48',n=4)
# ======== 石頭厝：山裡的茶農家，砂岩塊砌牆、窗小；草頂上壓麻竹防颱
def stonecuo(lo=False):
    m=Mesh(); q=random.Random(9); w=6.0
    K=cao(m,q,w=w,d=4.3,b=.42,h=2.12,H=2.05,wall='stone',win=[(-2.0,1.22,.56,.52,dict(kind='wood',n=4,frame='#8f8a78',lay=LIME)),(2.0,1.22,.56,.52,dict(kind='wood',n=4,frame='#8f8a78',lay=LIME))],dr=(0,1.0,1.82,.55),spots=((),(),()),tone=(.80,.50),seed=12,lo=lo,ty=3,out=.80); yf,led,b,z0=K['yf'],K['led'],K['b'],K['z0']
    if lo: return m
    tray(m,1.72,yf-.10,led+.02,.46,'#4e6338',lean=1); tray(m,2.55,yf-.10,led+.02,.42,None,lean=1); bench(m,-2.0,yf-.34,1.15,led); teabasket(m,-2.75,yf-.46,led); teabasket(m,1.12,yf-.48,led,.9); jar(m,2.70,yf-.72,.95,led,lid=True)
    hoe(m,-.86,yf,led,1.4); hat(m,-1.18,yf-.06,b+1.52); hat(m,-1.42,yf-.06,b+1.30,.22); oillamp(m,.78,yf-.05,b+1.38); k=Mesh(); logs(k,0,0,0,8,6,.56,q=q); m.join(k,T_(w/2+.38,-.6,0,pi/2)); stones(m,[(-w/2-.3,-1.6,-.07,.22),(w/2+.32,-1.75,-.05,.19),(-1.4,yf-1.0,-.05,.14)],q); return m      # 都蓋在坡上，石頭埋深一點
def tray(m,x,y,z,r=.46,fill=None,lean=0,h=0.):     # 笳藶：淺圓竹盤
    k=Mesh(); k.lathe((0,0,0),[(0,0),(r*.96,0),(r,.055),(r*.965,.055),(r*.93,.014),(0,.014)],None,n=16,lay=WEAVE,k=1.7,jit=0)
    if fill: k.lathe((0,0,.016),[(r*.88,0),(r*.60,.022),(0,.030)],fill,n=12,jit=.06)
    m.join(k,Matrix.Translation((x,y,z+(r*.98 if lean else 0)))@(Matrix.Rotation(1.36,4,'X') if lean else Matrix()))
def teabasket(m,x,y,z,s=1.,leaf='#5d7a3c'):         # 茶簍：高身、口略收
    m.lathe((x,y,z),[(0,0),(.17*s,0),(.21*s,.20*s),(.215*s,.40*s),(.185*s,.50*s),(.195*s,.525*s),(.165*s,.525*s),(.155*s,.44*s)],None,n=12,lay=WEAVE,k=1.6,jit=0); m.lathe((x,y,z+.44*s),[(.158*s,0),(.09*s,.05*s),(0,.065*s)],leaf,n=10)
# ======== 瓦厝：砂岩牆基、斗子砌、凹壽、火形馬背
def wacuo(lo=False,w=7.4,d=4.6,style='fire',bay=1.9,h=2.75,rec=.62,ridge='plain',H=1.45,lamp='lamp',props=True,douzi=True,age=.55,seed=3,gap=0.,skip='',nt=3,moss=.35,back=True,fine=True):      # fine=False：護龍用，斗栱、窗框與踏步不倒角，山牆少分幾段
    m=Mesh(); b=.42; D=d/2+.46; z0=b+h-.10; sb=.80; yf=-d/2; bri=shade(BRICK,lambda p:tuple(v*(.80+.22*ss(.0,1.2,p.z-b-sb)+.09*nz(p.x,p.y,p.z*1.3)) for v in(1,1,1)))
    m.box((0,0,h*0+b/2-.35),(w+.44,d+.44,b+.7),damp(RUBBLE,-.05,.4,.72,moss),lay=RUBBLE,bev=0,jit=0); m.box((0,0,b-.04),(w+.54,d+.54,.12),damp(STONE,b-.1,.1,.9,moss),lay=STONE,bev=0 if lo else .03,jit=0)
    if lo: m.box((0,rec/2,b+h/2),(w,d-rec,h),None,lay=BRICK,bev=0,jit=0); [m.box((s*(bay/2+(w-bay)/4),yf+rec/2,b+h/2),((w-bay)/2,rec,h),None,lay=BRICK,bev=0,jit=0) for s in(-1,1)]
    else:
        X0=bay/2; m.add([(x,y,z) for z in(b,b+h) for x,y in((-X0,yf),(-X0,yf+rec),(X0,yf+rec),(X0,yf))],[[0,1,5,4],[2,3,7,6]],bri,lay=BRICK,jit=0); wallp(m,(0,yf+rec,0),(1,0,0),rect(-X0,X0,b,b+h),[rect(-.56,.56,b,b+2.0)],BRICK,bri,.9)      # 凹壽三面
        for s in(-1,1): xc=s*(bay/2+(w-bay)/4); wd=(w-bay)/2; hs=[rect(xc-.46,xc+.46,b+sb+.49,b+sb+1.41)]; wallp(m,(0,yf,0),(1,0,0),rect(xc-wd/2,xc+wd/2,b,b+h),hs,BRICK,bri,.9)
        for s in(-1,1): wallp(m,(s*w/2,0,0),(0,s,0),rect(-d/2,d/2,b,b+h),[],BRICK,bri,1.)
        if back: wallp(m,(0,d/2,0),(-1,0,0),rect(-w/2,w/2,b,b+h),[],BRICK,bri,1.2)
    st=damp(STONE,b,.5,.78,moss)
    for s in(-1,1):
        x0,x1=sorted((s*bay/2,s*w/2)); xc=(x0+x1)/2; wd=x1-x0
        if not lo:
            if douzi:      # 斗子砌鏡面：比牆面高出一點，中間讓出窗洞
                for r in(rect(x0+.12,xc-.62,b+sb+.10,b+h-.24),rect(xc+.62,x1-.16,b+sb+.10,b+h-.24),rect(xc-.62,xc+.62,b+sb+1.60,b+h-.24)): wallp(m,(0,yf-.018,0),(1,0,0),r,[],DOUZI,shade(DOUZI,lambda p:tuple(v*(.90+.10*nz(p.x,p.z,3)) for v in(1,1,1))),2.)
            lattice(m,xc,yf,b+sb+.95,bev=fine); m.box((s*(w/2-.07),yf-.02,b+h/2),(.20,.14,h),st,lay=STONE,bev=.02,hide='zZY')
        else: m.deco(xc,b+sb+.95,.95,.95,yf-.02,W_BRK)
        m.box((xc,yf-.03,b+sb/2),(wd+.02,.10,sb),st,lay=STONE,bev=0 if lo else .025,jit=0,hide='zY'); m.box((s*(w/2+.03),0,b+sb/2),(.10,d+.04,sb),st,lay=STONE,bev=0,jit=0,hide='z'+('X' if s<0 else 'x'))
        
        if ('l' if s<0 else 'r') not in skip: gable(m,s*(w/2-.10),s,D,b+h-.55,z0,H,style,lo,ns=22 if fine else 12)
    if back or lo: m.box((0,d/2+.03,b+sb/2),(w+.02,.10,sb),st,lay=STONE,bev=0,jit=0,hide='zy')
    tiled(m,(w-.5)/2+.02,D,z0,H,lo=lo,ridge=ridge,curve=0 if ridge=='plain' else .10,age=age,seed=seed,nt=nt,rafter=fine)
    if lo: m.deco(0,b+1.05,1.3,2.0,yf+rec-.02,D_DOOR,DOOR); return m
    door(m,0,yf+rec,b,1.12,2.0,deep=.14,gap=gap,top=True); beam(m,(-w/2+.1,yf-.02,b+h-.10),(w/2-.1,yf-.02,b+h-.10),.20,.22,WD)
    for s in(-1,1):
        for k in range(3): m.box((s*(bay/2+.05),yf-.10-k*.10,b+h-.30+k*.10),(.12,.26,.10),[WD,'#a8483a','#4f7d8c'][k],lay=BEAM if k==0 else PLAIN,bev=.012 if fine else 0,hide='YZ')
    for k in range(2): m.box((0,yf-.38-k*.30,b-.13-k*.15),(2.1-k*.1,.34,.16),damp(STONE,-.1,.4,.85,moss),lay=STONE,bev=.025 if fine else 0)
    if lamp=='lamp': oillamp(m,bay/2+.33,yf-.08,b+1.76)
    elif lamp: [lantern(m,s*(bay/2+.02),yf-.30,b+h-.72,.85) for s in(-1,1)]
    if props:
        q=random.Random(5); jar(m,-w/2+.40,yf-.62,1.2,0,'#6f4a36',True); jar(m,-w/2+1.02,yf-.68,.9); bench(m,w*.31,yf-.64,1.3); m.lathe((w*.31-.3,yf-.64,.475),[(0,0),(.038,0),(.040,.014),(.066,.034),(.084,.070),(.076,.070),(.050,.030),(0,.022)],'#c9d6d8',n=9); broom(m,-bay/2-.30,yf-.34,b-.02,1.2); hat(m,w/2-.62,yf-.10,b+1.98,.22); pole(m,bay/2+.62,yf-.12,b-.02,1.5)
        k=Mesh(); logs(k,0,0,0,7,5,.54,q=q); m.join(k,T_(w/2+.52,-.2,0,pi/2)); stones(m,[(-w/2-.42,-1.5,.02,.15),(w/2+.42,-1.9,.02,.14),(w/2-.7,yf-.62,.0,.10)],q)
    return m
# ======== 頂店：木造店面、亭仔腳。油鹽布火柴，山裡人下來一趟要買齊
def shop(lo=False,w=7.8,d=4.4):
    m=Mesh(); b=.30; h=2.85; D=d/2+.38; z0=b+h-.10; H=1.5; yf=-d/2+.38; bri=shade(BRICK,lambda p:tuple(v*(.80+.22*ss(.0,1.2,p.z-b)+.09*nz(p.x,p.y,p.z*1.3)) for v in(1,1,1))); P=2.05; zc=b+2.42
    m.box((0,0,b/2-.35),(w+.30,d+.30,b+.7),damp(STONE,-.05,.35,.8,.3),lay=STONE,bev=0 if lo else .03,jit=0); m.box((0,-d/2-P/2,.10),(w+.3,P+.2,.22),damp(STONE,-.05,.25,.86,.2),lay=STONE,bev=0 if lo else .03,jit=0)
    if lo: m.box((0,.2,b+h/2),(w,d-.4,h),None,lay=BRICK,bev=0,jit=0)
    else:
        for s in(-1,1): wallp(m,(s*w/2,0,0),(0,s,0),rect(-d/2 if s>0 else -d/2,d/2,b,b+h),[],BRICK,bri,1.1)
        wallp(m,(0,d/2,0),(-1,0,0),rect(-w/2,w/2,b,b+h),[],BRICK,bri,1.3)
    for s in(-1,1): gable(m,s*(w/2-.10),s,D,b+h-.55,z0,H,'gold',lo)
    tiled(m,(w-.5)/2+.02,D,z0,H,lo=lo,age=.5,seed=8,rafter=False,nt=2)
    if lo:
        m.wall(-w/2+.1,w/2-.1,b,b+h,yf-.02,PLANK,'#4a3627'); m.add([(-w/2-.1,-d/2+.3,zc+.62),(w/2+.1,-d/2+.3,zc+.62),(w/2+.1,-d/2-P,zc+.06),(-w/2-.1,-d/2-P,zc+.06)],[[3,2,1,0],[0,1,2,3]],None,lay=TILE,jit=0,uvs=[[(0,3),(7.4,3),(7.4,0),(0,0)],[(0,0),(7.4,0),(7.4,3),(0,3)]]); [m.box((x,-d/2-P+.18,zc/2+.1),(.18,.18,zc),WD2,lay=BEAM,bev=0) for x in(-w/2+.2,-w*.17,w*.17,w/2-.2)]
        for s in(-1,1): m.box((s*w*.29,yf-.2,b+.45),(2.45,.6,.9),None,lay=BRICK,bev=0,jit=0)
        return m
    # 店內：後牆、貨架、罈罐
    y1=yf+1.0; lamplit(m,-w/2+.12,w/2-.12,y1,b,b+h-.2); m.box((0,yf+.5,b-.02),(w-.24,1.0,.06),'#6f5b45',lay=PLANK,bev=0,hide='z'); m.box((0,yf+.02,b+h-.26),(w-.1,.16,.44),WD2,lay=BEAM,bev=.012,hide='Y')
    tiled(m,(w+.2)/2,P+.33,zc+.02,.62,cy=-d/2+.33,ridge=None,sides=(-1,),nt=2,rafter=True,age=.35,seed=31,p=.94)
    for x in(-w/2+.2,-w*.17,w*.17,w/2-.2): m.box((x,-d/2-P+.18,zc/2+.16),(.17,.17,zc-.2),WD2,lay=BEAM,bev=.022,hide='zZ'); m.box((x,-d/2-P+.18,.28),(.30,.30,.16),'#b0a48a',lay=LIME,bev=.03,hide='z'); raft(m,(x,-d/2+.3,zc+.42),(x,-d/2-P+.1,zc+.02),.10,.13); m.box((x,yf,b+h/2),(.16,.16,h),WD2,lay=BEAM,bev=.012,hide='zZY')
    m.box((0,-d/2-P+.18,zc+.02),(w,.15,.19),WD,lay=BEAM,bev=.015)
    CC=['#7d5138','#4f7d8c','#d9cdb4','#8a4a34','#5f6f4a']; q=random.Random(6)
    for s in(-1,1):
        x=s*w*.33; m.box((x,yf-.10,b+.42),(2.30,.34,.84),bri,lay=BRICK,bev=0,jit=0,hide='zZ'); m.box((x,yf-.20,b+.88),(2.46,.72,.075),WD3,lay=BEAM,bev=.015)
        for i in range(3): m.box((x,yf+.82,b+.98+i*.42),(2.2,.30,.035),WD,lay=BEAM,bev=0,hide='Y')
        for i in range(3): m.box((x+(i-1)*1.08,yf+.90,b+1.3),(.05,.18,1.5),WD2,lay=BEAM,bev=0,hide='zZY')
        for r in range(3):
            for i in range(6):
                if q.random()<.16: continue
                X=x-.94+i*.375+q.uniform(-.03,.03); Z=b+1.0+r*.42
                if (i+r)%3==2: m.box((X,yf+.78,Z+.09),(.24,.18,.18),q.choice(['#a88a55','#b23a28','#c9b48a']),lay=PLAIN,bev=.012,hide='zY')
                else: c=q.choice(CC); k=q.uniform(.8,1.1); m.lathe((X,yf+.78,Z),[(.09*k,0),(.13*k,.11*k),(.075*k,.22*k),(0,.27*k)],c,n=6)
        for i,cc in enumerate((['#d98a3a','#7fa34a'] if s<0 else ['#e2c25a','#b98a5a'])): basket(m,x-.62+i*.86,yf-.24,.90,cc,b+.92,5)
        m.box((x,yf-.42,b+2.26),(2.30,.90,.045),WD3,lay=PLANK,rot=(-.34,0,0),bev=0); [m.cyl((x+a*1.05,yf-.02,b+1.62),(x+a*1.05,yf-.80,b+2.10),.016,.016,WD2,n=4,cap=False) for a in(-1,1)]
    # 秤、算盤、一刀草紙放在右櫃
    m.box((1.55,yf-.44,b+.945),(.34,.16,.035),WD2,lay=BEAM,bev=.006); [m.cyl((1.42+i*.065,yf-.51,b+.968),(1.42+i*.065,yf-.37,b+.968),.013,.013,'#2f2520',n=5,cap=False) for i in range(5)]
    m.cyl((3.35,yf-.40,b+1.62),(2.75,yf-.42,b+1.70),.011,.008,WD2,n=5,cap=False); m.lathe((3.22,yf-.40,b+1.28),[(0,0),(.12,.03),(.115,.036),(0,.016)],'#a8874a',n=10); [m.cyl((3.22+a,yf-.40+c,b+1.31),(3.24,yf-.40,b+1.63),.003,.003,'#8a7a5a',n=3,cap=False) for a,c in((-.1,0),(.05,.09),(.05,-.09))]
    lantern(m,-1.33,-d/2-P+.18,zc-.40,1.05); lantern(m,1.33,-d/2-P+.18,zc-.40,1.05); m.box((0,-d/2-P+.04,zc-.28),(1.95,.08,.62),'#3a2a1e',lay=BEAM,bev=.02,hide='Y')
    sack(m,w/2-.75,-d/2-.62,1.1,.2); sack(m,w/2-1.28,-d/2-.52,1.,.2); jar(m,-w/2+.60,-d/2-.62,1.25,.2,'#6f4a36',True); jar(m,-w/2+1.20,-d/2-.55,.85,.2); bench(m,0,-d/2-P+.62,1.4,.21); m.lathe((w/2-1.9,-d/2-.62,.21),[(0,0),(.27,0),(.30,.30),(.29,.52),(.26,.52),(.25,.40),(0,.40)],None,n=12,lay=PLANK); m.lathe((w/2-1.9,-d/2-.62,.60),[(.25,0),(.12,.05),(0,.06)],'#efe9d8',n=10)     # 鹽桶
    V=[(w/2+.02,-d/2-P-.18,zc-.1),(w/2+.02,-d/2-P-.62,zc-.1),(w/2+.05,-d/2-P-.60,zc-.8),(w/2+.05,-d/2-P-.20,zc-.8),(w/2+.02,-d/2-P-.62,zc-1.45),(w/2+.02,-d/2-P-.18,zc-1.45)]; m.add(V,[[0,1,2,3],[3,2,4,5],[3,2,1,0],[5,4,2,3]],'#3f5f8a',lay=PLAIN,jit=0); m.cyl((w/2-.2,-d/2-P+.1,zc-.05),(w/2+.05,-d/2-P-.7,zc-.05),.022,.02,WD2,n=5)
    return m
# ======== 茶館：草頂、整面打開的店面。大灶燒水、架上錫罐瓷罐，櫃上一排茶甌
def openshop(m,q,kind,w=6.4,d=4.3,lo=False,tone=(.5,.8),seed=5):
    """整面打開的草頂店：中間是門道，左右半截櫃台，看得到裡面的架子"""
    b=.34; K=cao(m,q,w=w,d=d,b=b,h=2.26,H=1.95,win=[],dr=None,spots=([],[(.4,.55,.55,.28)],[(-.6,.6,.5,.3),(.8,1.5,.36,.24)]),tone=tone,seed=seed,lo=True if lo else False,out=.95,porch=1.25,eave=.16) if lo else None
    if lo: m.wall(-w/2+.3,w/2-.3,b+.1,b+2.05,-d/2-.025,PLAIN,'#3a2c20'); [m.box((s*w*.30,-d/2-.12,b+.42),(2.0,.4,.84),'#8d6b48',lay=PLANK,bev=0) for s in(-1,1)]; return None
    K=cao(m,q,w=w,d=d,b=b,h=2.26,H=1.95,win=[],dr=None,spots=([],[(.4,.55,.55,.28)],[(-.6,.6,.5,.3),(.8,1.5,.36,.24)]),tone=tone,seed=seed,out=.95,porch=1.25,eave=.16,skip='f',posts=(-w/2+.10,-w*.17,w*.17,w/2-.10)); yf=K['yf']
    for s in(-1,1): m.box((s*(w/2-.17),yf+.02,b+1.13),(.34,.30,2.26),mud(b),lay=ADOBE,bev=.02,hide='zZ'); m.box((s*w*.17,yf+.03,b+1.10),(.13,.13,2.2),WD2,lay=BEAM,bev=.012,hide='zZ')
    m.box((0,yf+.02,b+2.23),(w,.26,.26),WD2,lay=BEAM,bev=.02); lamplit(m,-w/2+.05,w/2-.05,yf+1.25,b,b+2.5); m.box((0,yf+.62,b-.01),(w-.1,1.3,.05),'#7a6247',lay=ADOBE,bev=0,hide='z')
    for s in(-1,1): m.add([(s*(w/2-.02),yf,b),(s*(w/2-.02),yf+1.3,b),(s*(w/2-.02),yf+1.3,b+2.4),(s*(w/2-.02),yf,b+2.4)],[[0,1,2,3] if s<0 else [3,2,1,0]],'#5f4a35',lay=ADOBE,jit=0)
    return K
def teahouse(lo=False):
    m=Mesh(); q=random.Random(41); w=6.4; K=openshop(m,q,'tea',lo=lo,tone=(.45,.80),seed=21)
    if lo: return m
    yf,led,b,z0=K['yf'],K['led'],K['b'],K['z0']; x=-w*.335
    m.box((x,yf+.02,b+.44),(1.86,.44,.88),'#8d6b48',lay=PLANK,bev=.012,hide='z'); m.box((x,yf-.02,b+.91),(2.0,.62,.065),WD3,lay=BEAM,bev=.014)       # 櫃台
    for i in range(6): cup(m,x-.72+i*.17,yf-.16+(i%2)*.05,b+.943)
    pot(m,x+.52,yf-.02,b+.943,1.25); m.lathe((x-.2,yf+.10,b+.943),[(0,0),(.09,0),(.10,.10),(.10,.20),(.06,.23),(.06,.26),(0,.27)],'#b9bcb6',n=10); m.lathe((x+.12,yf+.12,b+.943),[(0,0),(.08,0),(.11,.09),(.09,.19),(.055,.22),(.06,.25),(0,.27)],'#e9e4d6',n=10)
    for i in range(3): m.box((x-.05,yf+1.04,b+.86+i*.46),(1.95,.30,.035),WD,lay=BEAM,bev=0,hide='Y')          # 茶罐架
    for r in range(3):
        for i in range(6):
            c=['#b9bcb6','#7d5138','#d8cdb2','#5b7a86'][(i*2+r)%4]; X=x-.88+i*.33; m.lathe((X,yf+1.02,b+.88+r*.46),[(.085,0),(.105,.03),(.105,.20),(.07,.245),(.075,.27),(0,.29)],c,n=8)
    x=w*.335; m.box((x,yf+.50,b+.40),(1.66,.86,.80),'#a4805a',lay=ADOBE,bev=.05,hide='z'); m.box((x-.35,yf+.065,b+.26),(.34,.03,.30),'#1d1612',lay=PLAIN,bev=0,hide='Y'); m.box((x-.35,yf+.055,b+.16),(.24,.03,.07),'#ff8a3a',lay=PLAIN,bev=0,hide='Y')      # 灶：不設煙囪
    for i,(dx,s) in enumerate(((-.36,1.),(.40,.86))): m.lathe((x+dx,yf+.50,b+.80),[(.17*s,0),(.235*s,.07*s),(.23*s,.18*s),(.13*s,.27*s),(.05*s,.30*s),(.035*s,.34*s),(0,.35*s)],'#8a5a34' if i==0 else '#4a4744',n=12); m.tube([(x+dx-.2*s,yf+.50,b+.92),(x+dx-.33*s,yf+.42,b+1.02),(x+dx-.38*s,yf+.40,b+1.10)],[.034*s,.022*s,.018*s],'#8a5a34' if i==0 else '#4a4744',n=6,lay=PLAIN); m.tube([(x+dx+.17*s*math.cos(t),yf+.50,b+.96+.24*s*math.sin(t)) for t in np.linspace(.1,pi-.1,6)],.012,'#4a4744',n=4,lay=PLAIN)
    k=Mesh(); logs(k,0,0,0,4,3,.40,.050,q=q); m.join(k,T_(x+.36,yf-.10,led+.02,pi/2)); jar(m,w/2-.42,yf-.78,1.25,led,'#6a4a38',True); m.lathe((w/2-.95,yf-.70,led),[(0,0),(.13,0),(.17,.06),(.15,.24),(.16,.27),(.12,.27),(.11,.20),(0,.18)],'#a8674a',n=10); [m.ball((w/2-.95+.05*math.cos(i*2.1),yf-.70+.05*math.sin(i*2.1),led+.22),.045,['#2a2422','#ff7a2c','#2a2422'][i],u=6,v=4) for i in range(3)]
    bench(m,-w*.30,yf-.80,1.3,led); tray(m,-.62,yf-.42,led+.01,.40,'#4e6338',lean=1); teabasket(m,-w/2+.35,yf-.62,led,1.05); oillamp(m,.92,yf-.06,b+1.62)
    for i in range(3): m.box((-.50+i*.50,yf-.16,b+1.92),(.26,.012,.46),'#e6d8b4',lay=PLAIN,bev=0); m.box((-.50+i*.50,yf-.168,b+1.95),(.05,.006,.30),'#3a2c22',lay=PLAIN,bev=0)      # 寫茶名的木牌
    return m
def cup(m,x,y,z,s=1.): m.lathe((x,y,z),[(.018*s,0),(.034*s,.036*s),(.028*s,.036*s),(0,.014*s)],'#e9e4d6',n=6)
def pot(m,x,y,z,s=1.,c='#7a3b26'):
    m.lathe((x,y,z),[(.05*s,0),(.082*s,.035*s),(.075*s,.075*s),(.03*s,.095*s),(.014*s,.112*s),(0,.12*s)],c,n=10); m.tube([(x+.07*s,y,z+.032*s),(x+.115*s,y,z+.057*s),(x+.135*s,y,z+.087*s)],[.015*s,.011*s,.009*s],c,n=5,lay=PLAIN); m.tube([(x-.07*s,y,z+.075*s),(x-.125*s,y,z+.075*s),(x-.125*s,y,z+.035*s),(x-.075*s,y,z+.027*s)],.008*s,c,n=4,lay=PLAIN)
# ======== 布店：一格格的布架，櫃上攤著一疋藍布，尺、剪刀、算盤
def clothshop(lo=False):
    m=Mesh(); q=random.Random(52); w=6.4; K=openshop(m,q,'cloth',lo=lo,tone=(.42,.78),seed=33)
    if lo: return m
    yf,led,b,z0=K['yf'],K['led'],K['b'],K['z0']; CL=['#2f5487','#24406b','#4877ab','#e6dcc4','#7c3b33','#c9b48a','#2d3c52','#86a9cc','#5a6a78','#a8663a']
    for s in(-1,1):
        x=s*w*.335
        for i in range(4): m.box((x,yf+1.00,b+.52+i*.46),(2.0,.42,.035),WD,lay=BEAM,bev=0,hide='Y')
        for i in range(3): m.box((x+(i-1)*.98,yf+.98,b+1.2),(.045,.40,1.75),WD2,lay=BEAM,bev=0,hide='zZY')
        for r in range(4):
            z=b+.54+r*.46; X=x-.90
            while X<x+.86:
                wd=q.uniform(.17,.26); c=q.choice(CL); n=q.choice([1,2,2,3]); th=.105
                if q.random()<.35: m.cyl((X+.08,yf+.78,z+.075),(X+.08,yf+1.1,z+.075),.072,.072,c,n=8,lay=PLAIN,cap='a'); m.cyl((X+.08,yf+.775,z+.075),(X+.08,yf+.779,z+.075),.022,.022,'#a5845c',n=6,lay=PLAIN,cap='a')
                else:
                    for j in range(n): m.box((X+wd/2,yf+.93,z+th*(j+.5)),(wd*.92,.30,th*.90),q.choice(CL),lay=PLAIN,bev=.022 if j==n-1 else 0,hide='zY')
                X+=wd+.03
        m.box((x,yf+.02,b+.42),(1.86,.50,.84),'#8d6b48',lay=PLANK,bev=.012,hide='z'); m.box((x,yf-.02,b+.875),(2.0,.70,.065),WD3,lay=BEAM,bev=.014)
    x=-w*.335      # 攤開的藍布從櫃沿垂下來
    U=[(x-.62+.36*i/3+.012*math.sin(i*2),y,z) for y,z in((yf+.18,b+.93),(yf-.30,b+.93),(yf-.385,b+.90),(yf-.40,b+.62),(yf-.39,b+.40)) for i in range(4)]; m.add(U,[[j*4+i,j*4+i+1,(j+1)*4+i+1,(j+1)*4+i][::-1] for j in range(4) for i in range(3)],'#2f5487',lay=PLAIN,smooth=True,jit=0); m.cyl((x-.64,yf+.22,b+.99),(x-.24,yf+.22,b+.99),.075,.075,'#2f5487',n=9,lay=PLAIN)
    for i,c in enumerate(('#7c3b33','#e6dcc4','#4877ab')): m.box((x+.42,yf-.02,b+.945+i*.085),(.42,.34,.078),c,lay=PLAIN,bev=.022,hide='z')
    m.box((x+.02,yf-.20,b+.914),(.34,.028,.012),'#c8a86a',lay=PLAIN,bev=0,rot=(0,0,.3)); x=w*.335; m.box((x-.35,yf-.06,b+.93),(.36,.17,.035),WD2,lay=BEAM,bev=.006); [m.cyl((x-.49+i*.07,yf-.13,b+.955),(x-.49+i*.07,yf+.01,b+.955),.013,.013,'#2f2520',n=5,cap=False) for i in range(5)]
    for i,c in enumerate(('#24406b','#c9b48a','#2f5487','#86a9cc')): m.cyl((x+.15+i*.16,yf-.28,b+.985),(x+.15+i*.16,yf+.22,b+.985),.072,.072,c,n=8,lay=PLAIN,cap='a')
    for i,c in enumerate(('#2f5487','#e6dcc4','#7c3b33')):     # 簷下掛著的樣布
        X=1.35+i*.42; m.add([(X-.17,yf-.62,b+2.0),(X+.17,yf-.62,b+2.0),(X+.18,yf-.60,b+1.5),(X-.16,yf-.64,b+1.5),(X-.17,yf-.61,b+1.12),(X+.17,yf-.63,b+1.10)],[[3,2,1,0],[4,5,2,3],[0,1,2,3],[3,2,5,4]],c,lay=PLAIN,smooth=False,jit=.02)
    m.cyl((1.05,yf-.62,b+2.02),(2.55,yf-.62,b+2.02),.020,.020,None,n=5,lay=BAM); basket(m,-w/2+.42,yf-.66,1.05,'#e6dcc4',led); jar(m,w/2-.42,yf-.78,1.0,led,'#5b5f5a'); bench(m,w*.31,yf-.80,1.3,led); oillamp(m,.92,yf-.06,b+1.62)
    return m
# ======== 番仔公館：有年紀、少人用的收租館舍。沒有燕尾、沒有燈籠，牆腳長青苔，一扇門關著；簷下留著量穀的木斗與風鼓
def winnower(m,x,y,z=0,r=0,s=1.):     # 風鼓：165×74×142 公分（台灣民俗文物館 H21/002）
    k=Mesh(); W_='#8d6b48'
    for a in(-.62,.62):
        for b_ in(-.27,.27): k.box((a,b_,.36),(.055,.055,.72),WD2,lay=BEAM,bev=0,hide='z')
    k.box((.08,0,.86),(1.10,.56,.30),W_,lay=PLANK,bev=.01); n=12; k.lathe((0,0,0),[(0,-.28),(.42,-.28),(.42,.28),(0,.28)],W_,n=14,lay=PLANK,hard=40); L=len(k.v); D=14*0
    c=k.v[-(15*6):]
    for v in c: a=Vector(v); v.x,v.y,v.z=a.x+.42,a.z,a.y+.88
    nn=len(k.n)
    for i in range(nn-14*3,nn): k.n[i]=[(q[0],q[2],q[1]) for q in k.n[i]]; k.f[i]=k.f[i][::-1]; k.c[i]=k.c[i][::-1]; k.uv[i]=k.uv[i][::-1]; k.n[i]=k.n[i][::-1]
    k.add([(-.52,-.24,1.0),(-.04,-.24,1.0),(-.04,.24,1.0),(-.52,.24,1.0),(-.70,-.34,1.40),(.10,-.34,1.40),(.10,.34,1.40),(-.70,.34,1.40)],[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,1,0][::-1],[7,6,5,4][::-1]],'#9a7850',lay=PLANK,jit=.04)
    k.add([(-.47,-.26,.98),(-.47,.26,.98),(-.80,.26,.62),(-.80,-.26,.62),(-.47,-.26,.62),(-.47,.26,.62)],[[0,1,2,3],[0,3,4],[1,5,2]],W_,lay=PLANK); k.box((-.30,-.34,.56),(.30,.22,.03),W_,rot=(.7,0,0),lay=PLANK,bev=0)
    k.cyl((.42,-.29,.88),(.42,-.40,.88),.018,.018,'#4a4744',n=5,lay=PLAIN); k.box((.42,-.41,.79),(.022,.022,.20),'#4a4744',lay=PLAIN,bev=0); k.cyl((.42,-.42,.70),(.42,-.52,.70),.018,.018,WD3,n=5); m.join(k,Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')@Matrix.Scale(s,4))
def dou(m,x,y,z=0,s=1.):    # 量穀的木斗與斗概（刮平用的木棒）
    h=.30*s; a,b=.17*s,.21*s; V=[(-a,-a,0),(a,-a,0),(a,a,0),(-a,a,0),(-b,-b,h),(b,-b,h),(b,b,h),(-b,b,h),(-b+.025,-b+.025,h),(b-.025,-b+.025,h),(b-.025,b-.025,h),(-b+.025,b-.025,h),(-a+.02,-a+.02,.05),(a-.02,-a+.02,.05),(a-.02,a-.02,.05),(-a+.02,a-.02,.05)]
    m.add([(x+v[0],y+v[1],z+v[2]) for v in V],[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,9,8],[5,6,10,9],[6,7,11,10],[7,4,8,11],[8,9,13,12],[9,10,14,13],[10,11,15,14],[11,8,12,15],[12,13,14,15]],'#a07a4e',lay=PLANK,jit=.04); m.box((x,y,z+h*.55),(b*2.02,b*2.02,.03),'#4a4038',lay=PLAIN,bev=0,hide='zZ'); m.cyl((x-b-.06,y-.05,z+h+.022),(x+b+.08,y+.06,z+h+.022),.022,.022,WD3,n=6)
def manor(lo=False):
    m=wacuo(lo,8.4,4.4,'earth',1.9,2.80,.62,'plain',1.40,lamp=None,props=False,age=1.0,moss=.95,seed=14,nt=2,gap=.35); q=random.Random(77)
    for s in(-1,1):
        k=wacuo(lo,6.0,3.4,'earth',1.4,2.25,.28,'plain',1.10,lamp=None,props=False,douzi=False,age=1.0,moss=.95,seed=17+s,nt=1,skip='r' if s<0 else 'l',fine=False); m.join(k,T_(s*5.6,-4.6,-.10,-s*pi/2))
    m.box((0,-5.05,-.02),(7.6,7.0,.18),damp(STONE,-.2,.1,.92,.0),lay=STONE,bev=0,jit=0,hide='xXyY')
    for s in(-1,1):      # 矮圍牆：上半抹灰剝落，壓一道瓦
        x=s*3.05; m.box((x,-8.6,.30),(3.1,.34,.62),damp(RUBBLE,0,.6,.75,.9),lay=RUBBLE,bev=0,jit=0); m.box((x,-8.6,.925),(3.1,.26,.65),shade(BRICK,lambda p:.86+.16*nz(p.x*1.3,p.z*2,s)),lay=BRICK,bev=0,jit=0,hide='zZ'); m.box((x,-8.6,1.29),(3.2,.42,.10),'#8d4a38',lay=PLAIN,bev=.02)
        m.box((s*1.38,-8.6,.95),(.42,.46,1.95),shade(BRICK,lambda p:.80+.22*ss(0,1.2,p.z)),lay=BRICK,bev=0,jit=0,hide='z'); m.box((s*1.38,-8.6,2.0),(.60,.64,.14),'#a89c84',lay=LIME,bev=.03)
    if lo: return m
    winnower(m,2.35,-2.75,.07,pi*.5,.92); dou(m,-1.45,-2.95,.07); dou(m,-1.98,-2.80,.07,.72); sack(m,-2.7,-2.78,1.,.07); m.box((-3.0,-3.6,.09),(.9,.62,.05),WD3,lay=PLANK,bev=.01,rot=(0,0,.12)); m.cyl((-3.18,-3.66,.07),(-3.87,-3.60,1.66),.017,.011,WD2,n=5,lay=BEAM); m.lathe((-3.47,-3.63,.44),[(0,0),(.17,.05),(.16,.055),(0,.02)],'#8f7a48',n=12,lay=WEAVE,k=2.); [m.cyl((-3.47+.14*math.cos(a),-3.63+.14*math.sin(a),.49),(-3.56,-3.63,.95),.004,.004,'#8a7a5a',n=3,cap=False) for a in(0,2.1,4.2)]; m.lathe((-3.36,-3.80,.07),[(.045,0),(.075,.04),(.055,.12),(0,.14)],'#4a4744',n=8,lay=PLAIN)      # 大秤靠在牆上，秤錘放在地上
    for i in range(15):       # 埕縫裡長出來的草
        x,y=q.uniform(-3.4,3.4),q.uniform(-8.1,-2.9); 
        if abs(x)<.9 and i%3: x+=1.6*(1 if x>0 else -1)
        for j in range(5): a=q.uniform(0,6.28); L=q.uniform(.10,.26); d=Vector((math.cos(a),math.sin(a),0)); e=Vector((-d.y,d.x,0))*.012; b_=Vector((x,y,.07))+d*.02; t=b_+d*L*.5+Vector((0,0,L)); m.add([(b_-e)[:],(b_+e)[:],t[:]],[[0,1,2],[2,1,0]],q.choice(['#6f8a45','#8a9a52','#5f7a3c']),lay=PLAIN,jit=.05)
    jar(m,3.25,-7.75,1.2,.07,'#5f6d6a'); jar(m,-3.3,-7.7,1.25,.07,'#6a5a48'); broom(m,3.45,-6.7,.07,1.2); stones(m,[(-4.3,-8.9,.0,.16),(4.5,-8.85,.02,.18),(1.9,-9.0,.0,.12),(-1.9,-8.95,.0,.11)],q); return m
# ======== 仙公廟：1890 年前後的茅草殿。石砌殿基、土埆牆、紅柱，廟口一座石香爐
def temple(lo=False):
    m=Mesh(); q=random.Random(15); b=.45; st=damp(STONE,.0,.35,.84,.3); m.box((0,0,.0),(9.4,7.0,.90),damp(RUBBLE,.0,.4,.75,.5),lay=RUBBLE,bev=0,jit=0); m.box((0,0,.41),(9.55,7.15,.12),st,lay=STONE,bev=0 if lo else .03,jit=0)
    for y,dd,zz in((-3.75,.55,.30),(-4.25,.55,.15)): m.box((0,y,zz/2),(3.2,dd,zz),st,lay=STONE,bev=0 if lo else .025,jit=0)
    h=2.95; w=7.2; d=4.0; cy=.7; yf=cy-d/2; W=w/2+.62; D=3.85; z0=b+h-.40; H=2.35; ry=.2; gz=lambda y:z0+H*max(0,1-abs(y-ry)/D)**1.06-.10
    if lo:
        m.box((0,cy,b+h/2-.1),(w,d,h-.2),None,lay=ADOBE,bev=0,jit=0); m.box((0,cy,b+.45),(w+.10,d+.10,.90),None,lay=STONE,bev=0,jit=0); [m.add([(s*w/2,-1.3,b+h-.5),(s*w/2,cy+d/2,b+h-.5),(s*w/2,cy+d/2,gz(cy+d/2)),(s*w/2,ry,gz(ry)),(s*w/2,-1.3,gz(-1.3))],[[0,1,2,3,4] if s>0 else [4,3,2,1,0]],None,lay=ADOBE,jit=0) for s in(-1,1)]
        thatch(m,W,D,z0,H,0,ry,lo=True,tone=(.35,.7),seed=44); m.deco(0,b+1.15,1.9,2.2,yf-.08,D_DOOR,DOOR); [m.deco(s*2.35,b+1.55,1.1,1.1,yf-.08,W_ZHI) for s in(-1,1)]; [m.box((x,-2.6,b+1.4),(.24,.24,2.8),RED,bev=0) for x in(-3.3,-1.35,1.35,3.3)]; return m
    op=[rect(s*2.35-.5,s*2.35+.5,b+1.12,b+2.12) for s in(-1,1)]+[rect(-.875,.875,b,b+2.25)]
    flaked(m,(0,yf,0),(1,0,0),rect(-w/2,w/2,b+.9,b+h),op[:2]+[rect(-.875,.875,b+.89,b+2.25)],[(-3.15,b+2.5,.24,.18)],q,col=mud(b),deep=.16,dcol='#a98a5e',grid=.9); wallp(m,(0,cy+d/2,0),(-1,0,0),rect(-w/2,w/2,b+.9,b+h),[],ADOBE,mud(b),1.2)
    for s in(-1,1):
        flaked(m,(s*w/2,0,0),(0,s,0),[(s*yf if s>0 else -(cy+d/2),b+.9),(cy+d/2 if s>0 else -yf,b+.9)]+[(s*y,gz(y)) for y in((cy+d/2,1.5,ry,-.6,yf) if s>0 else (yf,-.6,ry,1.5,cy+d/2))],[],[(s*.9,b+1.35,.62,.34)] if s>0 else [(-.2,b+1.9,.42,.30)],q,col=mud(b),grid=1.)
        m.box((s*(w/2+.015),cy,b+.45),(.09,d+.10,.92),st,lay=STONE,bev=.02,jit=0,hide='z'+('X' if s<0 else 'x')); x=s*(.875+(w/2-.875)/2); m.box((x,yf-.02,b+.45),(w/2-.875+.02,.10,.92),st,lay=STONE,bev=.02,jit=0,hide='zY'); bars(m,s*2.35,yf,b+1.62,1.0,1.0,n=8,kind='wood',frame='#8d3527',lay=PLAIN)
    m.box((0,cy+d/2+.02,b+.45),(w+.1,.10,.92),st,lay=STONE,bev=0,jit=0,hide='zy'); door(m,0,yf,b,1.75,2.25,deep=.16,couplet=False); m.deco(0,b+2.62,1.0,.32,yf-.03,D_TOP,DOOR)
    thatch(m,W,D,z0,H,0,ry,seed=44,tone=(.35,.70),nl=6)
    for x in(-3.3,-1.35,1.35,3.3):
        m.lathe((x,-2.6,b),[(.25,0),(.27,.10),(.19,.21),(.165,.24)],'#b8ab90',n=10,lay=LIME); m.cyl((x,-2.6,b+.2),(x,-2.6,b+2.62),.145,.128,RED,n=11,lay=PLAIN,jit=0,cap=False)
        for k in range(2): m.box((x,-2.6,b+2.50+k*.13),(.34+k*.34,.24,.11),['#4f7d8c','#a8483a'][k],bev=.015)
        raft(m,(x,-2.5,b+2.72),(x,yf,b+2.72),.13,.17)
    for s in(-1,1): m.deco(s*1.35,b+1.42,.24,1.75,-2.752,D_L if s<0 else D_R,DOOR)
    m.box((0,-2.6,b+2.80),(7.2,.20,.24),'#8d3527',lay=PLAIN,bev=.02); m.box((0,-2.6,b+2.615),(7.2,.12,.09),'#c79a3c',lay=PLAIN,bev=0); m.box((0,-2.76,b+2.16),(2.44,.09,.66),'#3a241b',lay=BEAM,bev=.02,hide='Y'); [lantern(m,s*2.33,-2.72,b+2.0,1.25) for s in(-1,1)]
    # 供桌：桌裙、三碟供果、一對燭台、籤筒、筊杯；下面拜墊
    m.box((0,-1.95,b+.78),(2.0,.62,.075),'#8d3527',bev=.012); [m.box((s*.88,-1.95+c*.22,b+.38),(.08,.08,.76),'#8d3527',bev=.008,hide='zZ') for s in(-1,1) for c in(-1,1)]; m.add([(-.95,-2.272,b+.80),(.95,-2.272,b+.80),(.95,-2.272,b+.32),(-.95,-2.272,b+.32)],[[3,2,1,0]],'#c9973a',jit=0); m.add([(-.95+.38*i,-2.276,b+.32+(.0 if i%2 else -.07)) for i in range(6)]+[(-.95+.38*i,-2.276,b+.40) for i in range(6)],[[i,i+1,i+7,i+6] for i in range(5)],'#a8322a',jit=0)
    for i in range(3): m.lathe((-.42+i*.42,-1.95,b+.82),[(.075,0),(.145,.05),(.13,.05),(0,.03)],'#e9e2d0',n=9); [m.ball((-.42+i*.42+.055*math.cos(k*2.1),-1.95+.055*math.sin(k*2.1),b+.895+.05*(k==3)),.048,['#d9703a','#c9443a','#e2b84a'][i],u=6,v=4) for k in range(4)]
    for s in(-1,1): m.lathe((s*.78,-1.90,b+.82),[(0,0),(.06,0),(.022,.03),(.022,.13),(.045,.15),(.016,.155)],'#b98a3a',n=7); m.cyl((s*.78,-1.90,b+.97),(s*.78,-1.90,b+1.12),.016,.016,'#b8332a',n=6,lay=PLAIN)
    m.cyl((.62,-2.10,b+.82),(.62,-2.10,b+1.02),.045,.050,'#8d3527',n=8,lay=PLAIN); [m.cyl((.62+.02*math.cos(i*1.3),-2.10+.02*math.sin(i*1.3),b+.95),(.62+.045*math.cos(i*1.3),-2.10+.045*math.sin(i*1.3),b+1.14),.005,.005,'#c9a55a',n=3,cap=False) for i in range(6)]
    m.box((0,-3.05,b+.07),(.62,.42,.12),'#a8483a',lay=PLAIN,bev=.04)
    # 香爐
    m.lathe((0,-5.6,0),[(.34,.0),(.36,.08),(.20,.20),(.20,.34),(.50,.55),(.60,.85),(.55,.98),(.47,.98),(.46,.86),(0,.84)],block(0,.5,.74,.5,'#918a70'),n=16,lay=LIME,k=1.3); [m.tube([(s*.52,-5.6,.80),(s*.80,-5.6,.98),(s*.78,-5.6,1.28)],.048,'#8a8263',n=6,lay=PLAIN) for s in(-1,1)]
    for i in range(3): a=i*2.09; m.cyl((math.cos(a)*.24,-5.6+math.sin(a)*.24,.0),(math.cos(a)*.30,-5.6+math.sin(a)*.30,.30),.07,.05,'#8a8263',n=6,lay=PLAIN,cap=False)
    for i in range(9): x,c=q.uniform(-.28,.28),q.uniform(-.24,.24); m.cyl((x,-5.6+c,.82),(x*1.1,-5.6+c*1.1,1.36),.010,.010,'#b8442f',n=4,cap=False,lay=PLAIN)
    for s in(-1,1):       # 旗
        m.cyl((s*4.55,-4.6,-.2),(s*4.55,-4.6,5.0),.055,.035,'#a99a55',n=6,lay=BAM); m.cyl((s*4.50,-4.6,4.72),(s*5.46,-4.6,4.72),.018,.018,'#a99a55',n=5,lay=BAM); Z=[4.7-j*.42 for j in range(7)]
        for u0,u1,c,o in((4.62,5.42,'#c9973a',0),(4.74,5.30,'#a8322a',.012)):
            P=[(s*u,-4.6+.10*math.sin(j*.9)*(.2+(u-4.62)),(z if 0<j<6 or not o else z+(-.12 if j==0 else .12))) for j,z in enumerate(Z) for u in(u0,u1)]
            for e in(-1,1): m.add([(p[0],p[1]+e*o,p[2]) for p in P],[f if e*s>0 else f[::-1] for f in([k*2,k*2+2,k*2+3,k*2+1] for k in range(6))],c,lay=PLAIN,jit=0,smooth=True)
    stones(m,[(-4.95,-3.0,.02,.18),(4.9,-1.8,.02,.16),(4.98,2.2,.02,.2),(-4.9,2.6,.02,.17),(2.4,-3.9,.0,.13)],q); return m
# ======== 豬稠：亂石矮牆圍一圈，後半搭茅草，石槽在欄門邊
def pigsty(lo=False):
    m=Mesh(); q=random.Random(61); w,d,h=3.4,2.6,.78; ru=damp(RUBBLE,.0,.6,.74,.5); T=.30
    for x,y,a,c in((-w/2+T/2,0,T,d),(w/2-T/2,0,T,d),(0,d/2-T/2,w,T),(-1.12,-d/2+T/2,1.16,T),(1.12,-d/2+T/2,1.16,T)): m.box((x,y,h/2-.1),(a,c,h+.2),ru,lay=RUBBLE,bev=0 if lo else .05,jit=0)
    m.box((0,0,.02),(w-.4,d-.4,.06),'#6d5a44',lay=PLAIN,bev=0,hide='xXyY'); [m.cyl((s*(w/2-.16),y,h-.1),(s*(w/2-.16),y,z),.050,.045,WD2,n=6,lay=BEAM,cap=False) for s in(-1,1) for y,z in((d/2-.16,1.95),(-.35,1.62))]
    leanto(m,w/2+.20,-.72,d/2+.30,1.55,2.02,lo,64)
    if lo: return m
    for z in(.22,.46,.68): m.cyl((-.66,-d/2+.06,z),(.66,-d/2+.06,z+q.uniform(-.02,.02)),.036,.032,None,n=6,lay=BAM)      # 欄門橫竹
    m.box((-.92,-.52,.20),(.95,.42,.30),block(0,.3,.74,.5,'#8f8a7a'),lay=LIME,bev=.05); m.box((-.92,-.52,.352),(.74,.24,.01),'#8a7a52',lay=PLAIN,bev=0,hide='z'); m.lathe((.75,.45,.04),[(.72,0),(.45,.10),(0,.15)],'#b39c62',n=11,lay=THATCH,jit=.08)
    pails(m,1.55,-1.72,0,1.05); stones(m,[(-w/2-.12,.8,.02,.17),(w/2+.12,-.6,.03,.18),(-.9,-1.42,.0,.13),(1.0,-1.45,.02,.12),(w/2+.1,1.05,.0,.15)],q); return m
def leanto(m,W,y0,y1,z0,z1,lo=False,seed=0,nl=3,T=.15,age=.85):
    """單斜的茅草披：y0 是低的前簷，y1 是高的後緣"""
    q=random.Random(seed); hue=straw(age,seed,.8); n=4 if lo else max(5,int(W*2/.5)); S=SIZE[THATCH]; dk=paint(lambda p:tuple(v*.78 for v in hue(p.x,.6))); cv=paint(lambda p:hue(p.x,ss(y1,y0,p.y))); f=lambda t:(y1+(y0-y1)*t,z1+(z0-z1)*t)
    for l in range(1 if lo else nl):
        L=1 if lo else nl; t0,t1=max(0,l/L-.06),(l+1)/L; last=l==L-1; lip=T if last else .06; V=[];U=[];G=[];GU=[]
        for i in range(n+1):
            x=-W+2*W*i/n+(0 if i in(0,n) or lo else q.uniform(-.1,.1)); e=t1+(0 if lo else q.uniform(-.03,.03)); (a,b_),(c,d_)=f(t0),f(e); V+=[(x,a,b_+.10),(x,c,d_+.14)]; U+=[(x/S,t0*2),(x/S,e*2)]; G+=[(x,c,d_+.14),(x,c+.03,d_+.14-lip)]; GU+=[(x/S,0),(x/S,.14)]
        m.add(V,[[i*2,i*2+1,i*2+3,i*2+2] for i in range(n)],cv,lay=THATCH,smooth=True,jit=0,vuv=U); m.add(G,[[i*2,i*2+1,i*2+3,i*2+2] for i in range(n)],dk,lay=THATCH,smooth=True,jit=0,vuv=GU)
    (a,b_),(c,d_)=f(0),f(1); m.add([(-W,a,b_),(W,a,b_),(W,c,d_),(-W,c,d_)],[[0,1,2,3]],'#6f5d39',lay=THATCH,jit=0); m.add([(-W,a,b_),(W,a,b_),(W,a,b_+.12),(-W,a,b_+.12)],[[3,2,1,0]],'#8f7b4e',lay=THATCH,jit=0)
    for s in(-1,1): P=[(s*W,a,b_),(s*W,c,d_),(s*W,c,d_+.14),(s*W,a,b_+.11)]; m.add(P,[[0,1,2,3] if s<0 else [3,2,1,0]],'#8f7b4e',lay=THATCH,jit=0)
    if not lo: [m.cyl((-W-.05,f(t)[0],f(t)[1]-.04),(W+.05,f(t)[0],f(t)[1]-.04),.036,.034,None,n=5,lay=BAM) for t in(.12,.88)]; [m.cyl((-W+.02,f(t)[0],f(t)[1]+.165),(W-.02,f(t)[0],f(t)[1]+.165),.024,.022,'#a08f55',n=4,lay=BAM) for t in(.28,.70)]
# ======== 牛稠：四根柱、橫木欄、草頂。牛軛、犁繩掛在柱上，地上一堆稻草
def cowshed(lo=False):
    m=Mesh(); q=random.Random(71); w,d=3.6,2.9
    for s in(-1,1):
        for y in(-d/2,d/2): m.cyl((s*w/2,y,-.2),(s*w/2,y,2.10),.085,.075,WD2,n=5 if lo else 7,lay=BEAM,cap=False)
    thatch(m,w/2+.42,d/2+.55,2.02,1.30,0,0,lo=lo,nl=4,T=.20,seed=73,tone=(.85,.6),battens=(.45,),pins=not lo)
    for z in(.45,.90,1.30): m.cyl((-w/2,d/2-.02,z),(w/2,d/2-.02,z),.045,.042,None,n=4 if lo else 6,lay=BEAM,cap=False); [m.cyl((s*w/2,-d/2,z),(s*w/2,d/2,z),.045,.042,None,n=4 if lo else 6,lay=BEAM,cap=False) for s in(-1,1)]
    m.box((0,0,.01),(w-.1,d-.1,.06),'#7a6448',lay=PLAIN,bev=0,hide='xXyY')
    if lo: return m
    for z in(.50,.98): m.cyl((-w/2,-d/2+.02,z),(w/2*.1,-d/2+.02,z),.045,.042,None,n=6,lay=BEAM)
    m.cyl((w/2*.1,-d/2,-.1),(w/2*.1,-d/2,1.12),.06,.055,WD2,n=6,lay=BEAM); m.lathe((-.85,.55,.03),[(.95,0),(.74,.20),(.32,.40),(0,.46)],'#b89f62',n=12,lay=THATCH,jit=.08); m.box((.95,.95,.24),(1.25,.44,.42),'#7d5f40',lay=PLANK,bev=.02); m.box((.95,.95,.45),(1.1,.30,.02),'#8a9a52',lay=THATCH,bev=0,hide='z')
    yoke(m,w/2-.02,-d/2-.10,1.62,0); m.tube([(-w/2,-d/2-.09,1.62),(-w/2-.06,-d/2-.12,1.35),(-w/2,-d/2-.11,1.12),(-w/2+.08,-d/2-.12,1.34),(-w/2+.02,-d/2-.09,1.60)],.016,'#a08a5a',n=5,lay=THATCH); stones(m,[(-w/2-.1,-d/2-.3,.0,.14),(w/2+.15,d/2+.1,.02,.16)],q); return m
def yoke(m,x,y,z,r=0):       # 牛軛：天然彎木，兩端綁繩
    k=Mesh(); k.tube([(-.36,0,-.20),(-.22,0,.02),(0,0,.12),(.22,0,.02),(.36,0,-.20)],[.028,.042,.050,.042,.028],'#7a5a3c',n=6,lay=BEAM); [k.tube([(s*.35,0,-.18),(s*.36,.0,-.36),(s*.32,0,-.52)],.012,'#a08a5a',n=4,lay=THATCH) for s in(-1,1)]; m.join(k,T_(x,y,z,r))
# ======== 古亭畚：竹編塗泥的圓穀倉，下窄上寬防老鼠，草頂
def ricebin(lo=False):
    m=Mesh(); q=random.Random(81); n=9 if lo else 16
    if not lo:
        for i in range(6): a=i*1.047; stones(m,[(math.cos(a)*.62,math.sin(a)*.62,.12,.20)],q)
    m.lathe((0,0,.22),[(0,0),(.74,0),(.90,.42),(.98,1.02),(.95,1.52),(.86,1.72)],mud(.1),n=n,lay=ADOBE,k=1.2)
    for (r0,z0,r1,z1,c) in((1.42,1.72,.02,2.95,.45),) if lo else((1.42,1.70,.74,2.24,.55),(.98,2.06,.42,2.56,.40),(.64,2.42,.03,3.00,.60)):
        hue=straw(c,83,.5); V=[];U=[];G=[]
        for i in range(n+1):
            a=2*pi*(i%n)/n; j=0 if lo else [.03,-.03,.01,-.02,.04][(i%n)%5]; R0=r0+j; V+=[(math.cos(a)*R0,math.sin(a)*R0,z0-j*.4),(math.cos(a)*(r0+r1)/2,math.sin(a)*(r0+r1)/2,(z0+z1)/2+.05),(math.cos(a)*r1,math.sin(a)*r1,z1)]; U+=[(i/n*5,0),(i/n*5,.4),(i/n*5,.8)]; G+=[(math.cos(a)*R0,math.sin(a)*R0,z0-j*.4),(math.cos(a)*(R0-.06),math.sin(a)*(R0-.06),z0-.13)]
        cv=paint(lambda p,h=hue:h(math.atan2(p.y,p.x),.4)); m.add(V,[[i*3+a,(i+1)*3+a,(i+1)*3+a+1,i*3+a+1] for i in range(n) for a in(0,1)],cv,lay=THATCH,smooth=True,jit=0,vuv=U); m.add(G,[[i*2+1,i*2+3,i*2+2,i*2] for i in range(n)],paint(lambda p,h=hue:tuple(v*.75 for v in h(math.atan2(p.y,p.x),.7))),lay=THATCH,smooth=True,jit=0,vuv=[(i//2/n*5,(i%2)*.12) for i in range(len(G))])
    m.lathe((0,0,1.60),[(1.40,.10),(.90,.12)],'#5f4f31',n=n,lay=THATCH,inside=True)
    if lo: return m
    m.box((0,-.955,1.28),(.46,.10,.50),WD2,lay=BEAM,bev=.015); m.box((0,-1.005,1.28),(.36,.04,.40),WD3,lay=PLANK,bev=.006); m.box((0,-1.04,1.28),(.42,.03,.045),WD,lay=BEAM,bev=0); m.lathe((0,0,2.96),[(.10,0),(.14,.10),(.05,.24),(0,.30)],'#a08f5a',n=8,lay=THATCH)
    for i in range(5): m.cyl((.62+i*.0,-1.32-.0*i,.0),(.62,-1.0,1.0),.02,.02,None,n=5,lay=BAM) if i==0 else m.box((.80,-1.31+.064*i,.06+.20*i),(.40,.05,.035),WD3,lay=BEAM,bev=0)
    m.cyl((.98,-1.32,.0),(.98,-1.0,1.0),.02,.02,None,n=5,lay=BAM); return m
# ======== 草棚：四根竹柱、一片緩坡草頂。攤子、茶桌、渡口的貨都用它遮日擋雨
def shed(lo=False):
    m=Mesh(); w,d=4.2,3.0
    for s in(-1,1):
        for y,z in((-d/2,2.22),(d/2,2.22)): m.cyl((s*w/2,y,-.45),(s*w/2,y,z),.050,.045,'#a99a55',n=5 if lo else 6,lay=BAM,cap=False)
    for y in(-d/2,d/2): m.cyl((-w/2-.3,y,2.22),(w/2+.3,y,2.22),.040,.036,'#a99a55',n=5,lay=BAM)
    thatch(m,w/2+.36,d/2+.40,2.14,.86,0,0,lo=lo,nl=4,T=.15,seed=91,tone=(.35,.55),battens=(.5,),ends=.06,sag=.09,pins=not lo)
    if not lo: [m.cyl((s*w/2,-d/2,2.20),(s*w/2,d/2,2.20),.036,.034,'#a99a55',n=5,lay=BAM,cap=False) for s in(-1,1)]; [m.tube([(s*w/2-.05,y,2.13),(s*w/2+.06,y-.05,2.17),(s*w/2+.05,y+.05,2.12)],.012,'#8a744a',n=4,lay=THATCH) for s in(-1,1) for y in(-d/2,d/2)]
    return m
def build():
    for n,f in(('house_thatch',caocuo),('house_thatch2',caocuo2),('house_stone',stonecuo),('house_tile',wacuo),('shop',shop),('teahouse',teahouse),('clothshop',clothshop),('manor',manor),('temple',temple),('pigsty',pigsty),('cowshed',cowshed),('ricebin',ricebin),('shed',shed)): fin(f(False),n,1.5); fin(f(True),n+'_L',1.6,.7,8)
