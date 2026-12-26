from kit import *
reset()
W1,W2,W3='#8a6a48','#6f5238','#a5855c'; MUD,MUD2='#c9a878','#b38f62'; TILE,TILE2='#a5523c','#8d4636'; THA,THA2='#c0a05e','#9c7f45'; ST,ST2='#9b978a','#85837a'; RED='#b23a2c'; IND='#2f4f7a'
def roof(m,w,d,z,h,kind='tile',cx=0,cy=0,over=.45,cur=.22,ends=.25):
    W=w/2+over; Dp=d/2+over
    def P(x,t,off=0):  # t:0 ridge→1 eave
        lift=cur*(abs(x)/W)**2.4
        return z+h*(1-t)**1.12*1.0-(over*h/(d/2))*t*.0+lift*(.35+.65*(1-t))+off
    col=TILE if kind=='tile' else THA
    for s in(-1,1):
        if kind=='tile':
            n=int(W*2/.28); nt=6
            for i in range(n):
                x0=-W+2*W*i/n; x1=-W+2*W*(i+1)/n; xm=(x0+x1)/2; vs=[];fs=[]
                for j in range(nt+1):
                    t=j/nt
                    for x,o in((x0,0),(x0+(x1-x0)*.3,.09),(x0+(x1-x0)*.7,.09),(x1,0)): vs.append((cx+x,cy+s*Dp*t,P(x,t,o)))
                for j in range(nt):
                    for q in range(3):
                        f=[j*4+q,j*4+q+1,(j+1)*4+q+1,(j+1)*4+q]; fs.append(f if s>0 else f[::-1])
                b=len(vs)-4; f=[b,b+1,b+2,b+3]; fs.append(f if s<0 else f[::-1]); m.add(vs,fs,R.choice([TILE,TILE,TILE2,'#b0604a']),jit=.10)
        else:
            nl=5
            for j in range(nl):
                t0=max(0,j/nl-.06); t1=(j+1)/nl+.03; n=int(W*2/.34)+1; vs=[];fs=[]
                for i in range(n+1):
                    x=-W+2*W*i/n; e=t1+R.uniform(-.045,.045); th=.16+R.uniform(-.02,.02)
                    vs+=[(cx+x,cy+s*Dp*t0,P(x,t0,.12)),(cx+x,cy+s*Dp*e,P(x,min(e,1.15) if e<1 else 1,.15)-(max(0,e-1)*h)),(cx+x,cy+s*Dp*(e-.01),P(x,1 if e>1 else e,.15-th)-(max(0,e-1)*h))]
                for i in range(n):
                    a=i*3;b=a+3
                    for f in([a,b,b+1,a+1],[a+1,b+1,b+2,a+2]): fs.append(f if s>0 else f[::-1])
                m.add(vs,fs,R.choice([THA,THA2,'#b3944f']),jit=.13)
        # underside
        vs=[];fs=[]
        for j in range(6):
            for i in range(7): x=-W+2*W*i/6; vs.append((cx+x*.985,cy+s*Dp*j/5*.985,P(x,j/5,-.06)))
        for j in range(5):
            for i in range(6): f=[j*7+i,j*7+i+1,j*7+i+8,j*7+i+7]; fs.append(f[::-1] if s>0 else f)
        m.add(vs,fs,W2)
    # ridge
    n=14
    pts=[(cx-W+2*W*i/n,cy,P(-W+2*W*i/n,0,.12)+(ends*max(0,abs(-1+2*i/n)-.72)*3.2)) for i in range(n+1)]
    m.tube(pts,[.13 if kind=='tile' else .19]*(n+1),'#c9b79a' if kind=='tile' and ends>.3 else (TILE2 if kind=='tile' else THA2),n=6,smooth=False)
def gable(m,w,d,z,h,col,cx=0,cy=0):
    for s in(-1,1):
        x=cx+s*w/2; f=[0,1,2]; m.add([(x,cy-d/2,z),(x,cy+d/2,z),(x,cy,z+h*.97)],[f if s>0 else f[::-1]],col)
def win(m,x,y,z,w=.7,h=.7):
    m.box((x,y,z),(w+.16,.08,h+.16),W2,bev=.01); m.box((x,y-.02,z),(w,.09,h),'#2e2a26',bev=0)
    for i in range(5): m.box((x-w/2+w*(i+.5)/5,y-.06,z),(.045,.05,h),W3,bev=0)
def door(m,x,y,z=0,w=.95,h=1.75,col=W1):
    m.box((x,y,z+h/2+.04),(w+.24,.1,h+.16),W2,bev=.02); m.box((x-w/4,y-.05,z+h/2),(w/2-.02,.05,h),col,bev=.01); m.box((x+w/4,y-.05,z+h/2),(w/2-.02,.05,h),col,bev=.01)
def couplet(m,x,y,z,h=1.3): m.box((x,y,z),(.17,.03,h),'#c0402f',bev=0,jit=.02)
def lantern(m,x,y,z,s=1):
    m.cyl((x,y,z+.28*s),(x,y,z+.5*s),.012,.012,W2,n=4); m.lathe((x,y,z),[(.07*s,-.24*s),(.17*s,-.15*s),(.21*s,0),(.17*s,.15*s),(.07*s,.24*s)],'#d9472f',n=10,jit=.0); m.box((x,y,z-.3*s),(.03,.03,.12*s),'#e0b04a',bev=0)
def jar(m,x,y,s=1,z=0,col='#7a4e34'): m.lathe((x,y,z),[(.0,0),(.17*s,0),(.27*s,.2*s),(.27*s,.36*s),(.17*s,.5*s),(.19*s,.55*s),(.15*s,.55*s),(.14*s,.4*s),(0,.4*s)],col,n=10)
def basket(m,x,y,s=1,fill=None,z=0):
    m.lathe((x,y,z),[(0,.02),(.22*s,0),(.3*s,.26*s),(.27*s,.26*s),(.2*s,.1*s)],W3,n=10,jit=.1)
    if fill: m.ball((x,y,z+.17*s),(.25*s,.25*s,.13*s),fill,u=8,v=5)
def house(m,w=6,d=4,h=2.3,rh=1.5,kind='thatch',wall=MUD,cx=0,cy=0,windows=True):
    m.box((cx,cy,.12),(w+.5,d+.5,.34),ST2,bev=.05); m.box((cx,cy,.25+h/2),(w,d,h),wall,bev=.04,grad=.1); m.box((cx,cy-d/2-.01,.55),(w+.04,.06,.62),MUD2 if kind!='brick' else ST,bev=.0)
    gable(m,w,d,.25+h-.02,rh,wall,cx,cy); roof(m,w,d,.25+h,rh,'tile' if kind!='thatch' else 'thatch',cx,cy)
    door(m,cx,cy-d/2-.03,.25)
    for s in(-1,1):
        m.box((cx+s*(w/2-.02),cy-d/2,.25+h/2),(.16,.16,h),W2,bev=.02)
        if windows: win(m,cx+s*w*.31,cy-d/2-.02,1.55)
    couplet(m,cx-.72,cy-d/2-.03,1.25); couplet(m,cx+.72,cy-d/2-.03,1.25); m.box((cx,cy-d/2-.04,2.2),(1.,.03,.17),'#c0402f',bev=0)
def fin(m,name,dist=1.4,st=.8,rays=12): m.ao(dist,st,rays,True); return m.obj(name)
# 茅屋、瓦屋
m=Mesh(); house(m,6.2,4.2,2.2,1.7,'thatch'); jar(m,2.6,-2.7); jar(m,2.05,-2.85,.8); basket(m,-2.5,-2.8,1,'#d9b25a'); m.box((-1.3,-2.75,.36),(1.1,.34,.08),W3); m.box((-1.7,-2.75,.18),(.08,.3,.34),W2,bev=0); m.box((-.9,-2.75,.18),(.08,.3,.34),W2,bev=0)
for i in range(7): m.cyl((3.35,-1.4+i*.32,.32+R.uniform(0,.05)),(3.35+R.uniform(.7,.9),-1.4+i*.32,.32),.1,.1,W1,n=6,smooth=False)
fin(m,'house_thatch')
m=Mesh(); house(m,7.4,4.6,2.5,1.5,'tile'); lantern(m,-1.35,-2.75,2.25,.8); lantern(m,1.35,-2.75,2.25,.8); jar(m,-3.1,-2.9); 
fin(m,'house_tile')
# 店仔（頂店）
m=Mesh(); house(m,7.8,4.4,2.6,1.5,'tile',W3,windows=False)
for x in(-3.6,3.6): m.cyl((x,-4.3,0),(x,-4.3,2.45),.08,.07,W2,n=7)
m.box((0,-3.25,2.55),(7.7,2.5,.09),THA,rot=(.13,0,0),bev=.0,jit=.1); 
for i in range(14): m.box((-3.6+i*.55,-3.25,2.6),(.06,2.6,.05),W2,rot=(.13,0,0),bev=0)
m.box((-2.3,-3.,.72),(2.4,.75,.1),W1); m.box((-2.3,-3.,.36),(2.2,.55,.66),W3); m.box((2.3,-3.,.72),(2.4,.75,.1),W1); m.box((2.3,-3.,.36),(2.2,.55,.66),W3)
for i,c_ in enumerate(['#d98a3a','#7fa34a','#c9563a','#e2c25a']): basket(m,[-3,-1.8,1.7,2.9][i],-3,.9,c_,.77)
m.box((0,-4.42,2.25),(1.9,.07,.55),'#3a2c22'); m.box((0,-4.47,2.25),(1.7,.02,.4),'#caa24a',bev=0); lantern(m,-2.4,-4.35,2.0,1); lantern(m,2.4,-4.35,2.0,1); fin(m,'shop')
# 番仔公館：磚砌三合院
m=Mesh(); BR='#b4694c'; house(m,8.4,4.4,2.7,1.6,'brick',BR)
for s in(-1,1):
    k=Mesh(); house(k,6.,3.4,2.3,1.25,'brick',BR); m.join(k,Matrix.Translation((s*5.6,-4.6,0))@Matrix.Rotation(-s*pi/2,4,'Z'))
m.box((0,-5,.05),(7.6,7,.12),ST2); m.box((-3.4,-8.6,.6),(2.4,.3,1.2),BR); m.box((3.4,-8.6,.6),(2.4,.3,1.2),BR); 
for s in(-1,1): m.box((s*2.1,-8.6,.9),(.42,.42,1.8),BR); m.box((s*2.1,-8.6,1.85),(.56,.56,.12),ST)
lantern(m,-1.3,-2.6,2.35); lantern(m,1.3,-2.6,2.35); 
for i in range(3): m.ball((-2.4+i*.55,-3.2,.42),(.33,.25,.4),'#d9c79a',u=8,v=6)
fin(m,'manor',1.8)
# 指南宮：茅屋時期
m=Mesh(); RW='#c4553f'
m.box((0,0,.2),(9.4,7,.5),ST,bev=.08); m.box((0,-4.2,.1),(3.4,1.5,.3),ST2); m.box((0,-3.8,.28),(3,.8,.3),ST)
m.box((0,.7,1.75),(7.2,4,2.7),MUD,bev=.04,grad=.08); gable(m,7.2,4,3.08,2.,MUD,0,.7); roof(m,7.2,5.4,3.08,2.1,'thatch',0,.2,.6,.32,.5)
for x in(-3.3,-1.35,1.35,3.3): m.cyl((x,-2.6,.45),(x,-2.6,3.05),.13,.12,RED,n=10); m.cyl((x,-2.6,.42),(x,-2.6,.6),.2,.18,ST,n=8)
m.box((0,-2.6,3.02),(7.4,.2,.24),'#8d3527'); door(m,0,-1.32,.45,1.7,2.1,'#a83a2a'); win(m,-2.3,-1.32,1.75,1,1); win(m,2.3,-1.32,1.75,1,1)
m.box((0,-2.74,2.6),(2.5,.09,.62),'#2f2620'); m.box((0,-2.8,2.6),(2.3,.02,.48),'#b98f3e',bev=0); lantern(m,-2.3,-2.75,2.5,1.25); lantern(m,2.3,-2.75,2.5,1.25)
couplet(m,-1.35,-2.75,1.7,1.6); couplet(m,1.35,-2.75,1.7,1.6)
m.lathe((0,-5.6,0),[(0,.0),(.3,.0),(.2,.3),(.52,.55),(.6,.85),(.48,.95),(.42,.85),(0,.82)],'#6f6a4e',n=14); 
for s in(-1,1): m.tube([(s*.5,-5.6,.8),(s*.78,-5.6,1.0),(s*.72,-5.6,1.25)],.05,'#6f6a4e',n=5)
for i in range(7): m.cyl((R.uniform(-.25,.25),-5.6+R.uniform(-.2,.2),.8),(R.uniform(-.28,.28),-5.6+R.uniform(-.2,.2),1.3),.012,.012,'#b8442f',n=4)
for s in(-1,1): m.cyl((s*4.6,-4.6,0),(s*4.6,-4.6,4.6),.05,.04,W1,n=6); m.box((s*4.6+.42*s,-4.6,3.5),(.75,.03,2),'#d8b24a',bev=0,jit=0); m.box((s*4.6+.42*s,-4.62,3.5),(.45,.03,1.6),RED,bev=0,jit=0)
fin(m,'temple',1.8)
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
def boat(L=5.6,w=1.5,cab=True):
    m=Mesh(); n=14; vs=[];fs=[]; sec=[(-1,.62),(-.82,.1),(-.45,-.14),(0,-.18),(.45,-.14),(.82,.1),(1,.62)]
    for i in range(n+1):
        t=-1+2*i/n; k=(1-abs(t)**3)**.6*.5*w; up=abs(t)**2.6*.62
        for x,z in sec: vs.append((x*max(k,.08*w),t*L/2,z*.8+up))
    q=len(sec)
    for i in range(n):
        for j in range(q-1): fs.append([i*q+j,i*q+j+1,(i+1)*q+j+1,(i+1)*q+j])
    m.add(vs,[f[::-1] for f in fs],W1,jit=.08); m.add([(v[0]*.9,v[1]*.96,v[2]+.05) for v in vs],fs,W3,jit=.08)
    for s in(-1,1): m.tube([(s*max((1-abs(-1+2*i/n)**3)**.6*.5*w,.08*w),(-1+2*i/n)*L/2,.5+abs(-1+2*i/n)**2.6*.62) for i in range(n+1)],.055,W2,n=5)
    m.box((0,1.4,.36),(1.15,.35,.07),W3); m.box((0,-1.5,.36),(1.1,.35,.07),W3); m.ball((-.28,1.4,.5),0,'#fff') if 0 else None
    if cab:
        vs=[];fs=[]
        for j in range(2):
            for i in range(9): a=pi*i/8; vs.append((math.cos(a)*.74,-.85+j*1.7,.42+math.sin(a)*.95))
        for i in range(8): fs.append([i,i+1,i+10,i+9]); fs.append([i+9,i+10,i+1,i])
        m.add(vs,fs,THA2,jit=.12)
        for y in(-.85,0,.85): m.tube([(math.cos(pi*i/8)*.77,y,.42+math.sin(pi*i/8)*.98) for i in range(9)],.035,W2,n=5)
    for s in(-1,1): m.ball((s*.33,-L/2+.5,.72),(.05,.1,.1),'#f3ead8'); m.ball((s*.36,-L/2+.46,.72),(.04,.05,.055),'#222222')
    return m
m=boat(); m.ao(.8,.7,12); m.obj('boat')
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
    for i in range(3): basket(m,-.8+i*.8,-.2,.95,f_[i],.8)
    basket(m,1.7,-.6,1.2,f_[0]); jar(m,-1.7,-.3); fin(m,nm,.9)
m=Mesh() # 晒茶笳藶
for a in(-1,1):
    for b in(-1,1): m.cyl((a*1.5,b*.6,0),(a*1.5,b*.6,.8),.05,.05,W2,n=5)
for s in(-1,1): m.cyl((-1.7,s*.6,.8),(1.7,s*.6,.8),.045,.045,W2,n=5)
for x in(-1.0,1.0): m.lathe((x,0,.86),[(0,.0),(.82,.0),(.88,.1),(.82,.1),(.78,.04)],W3,n=18); m.lathe((x,0,.9),[(.76,0),(.4,.05),(0,.07)],'#56703a',n=14,jit=.15)
fin(m,'tray',.7)
m=Mesh() # 菁礐
m.lathe((0,0,0),[(1.75,-.3),(1.75,.75),(1.62,.8),(1.42,.75),(1.42,.42)],ST,n=20,smooth=False,jit=.12); m.lathe((0,0,.5),[(1.43,0),(.8,.0),(0,.0)],'#23456f',n=18,jit=.02)
m.lathe((2.75,.5,0),[(1.05,-.3),(1.05,.6),(.95,.64),(.82,.6),(.82,.35)],ST2,n=16,smooth=False,jit=.12); m.lathe((2.75,.5,.4),[(.83,0),(0,0)],'#315f93',n=14,jit=.02); m.cyl((-1.2,-.4,.55),(1.4,.6,1.35),.05,.05,W2,n=6); jar(m,-2.2,.6,1.1,0,'#3c5674'); jar(m,-2.3,-.3,.9); fin(m,'vat',.9)
m=Mesh() # 晾菁染布架
for x in(-2.6,0,2.6): m.cyl((x,0,0),(x,0,3),.07,.06,W2,n=6)
m.cyl((-2.9,0,2.9),(2.9,0,2.9),.05,.05,W1,n=6)
for i,c_ in enumerate(['#2f5487','#4877ab','#86a9cc','#24406b']):
    x=-1.95+i*1.3; vs=[];fs=[]
    for a in range(6):
        for b in range(6): vs.append((x-.5+a*.2,.12*math.sin(a*1.9+b*.7)*b/5,2.92-b*.44))
    for a in range(5):
        for b in range(5): q=[a*6+b,a*6+b+1,(a+1)*6+b+1,(a+1)*6+b]; fs+= [q,q[::-1]]
    m.add(vs,fs,c_,smooth=False,jit=.04)
m.ao(.7,.5,10); m.obj('dyecloth')
m=Mesh() # 腦灶
m.box((0,0,.55),(3.,1.7,1.1),'#a7825a',bev=.12,grad=.1); m.box((-.8,-.86,.4),(.55,.1,.5),'#2b211c',bev=0); m.box((.8,-.86,.4),(.55,.1,.5),'#2b211c',bev=0); m.box((.8,-.9,.25),(.4,.1,.15),'#e07a30',bev=0)
for x in(-.8,.8): m.lathe((x,0,1.1),[(.52,0),(.56,.3),(.45,.9),(.3,1.),(0,1.)],W1,n=12,jit=.1); m.lathe((x,0,2.0),[(.32,0),(.34,.3),(0,.42)],'#8c5b3a',n=10)
for i in range(6): m.cyl((1.9+R.uniform(0,.5),-.5+i*.25,.15+.2*(i%2)),(2.9,-.4+i*.25,.15+.2*(i%2)),.12,.12,W3,n=6)
fin(m,'still')
m=Mesh() # 土地公小祠
m.box((0,0,.12),(1.7,1.5,.26),ST); m.box((0,.2,.75),(1.2,.9,1.),ST2,bev=.03); m.box((0,-.24,.7),(.62,.1,.7),'#2b2622',bev=0); m.ball((0,-.2,.6),(.17,.12,.25),'#c0402f'); m.ball((0,-.24,.86),(.1,.09,.1),'#e6b98c'); m.box((0,-.24,1.12),(.7,.04,.17),'#c0402f',bev=0); roof(m,1.3,1.2,1.25,.42,'tile',0,.1,.18,.12,.5); m.lathe((0,-.62,.25),[(0,0),(.12,0),(.16,.16),(0,.14)],'#6f6a4e',n=8); fin(m,'shrine',.8)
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
# 岩石
for k in range(3):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=2,radius=1)
    for v in b.verts:
        n=noise.noise(v.co*1.1+Vector((k*7,3,1)))*.55+noise.noise(v.co*2.6+Vector((k*3,0,9)))*.2; v.co*=1+n; v.co.z*=[.72,.5,1.15][k]; v.co=Vector((round(v.co.x*3.2)/3.2*.6+v.co.x*.4,v.co.y,v.co.z))
    m=Mesh(); m.bm(b,lambda p:'#8f9a63' if p.z>.42 else ('#9a9484' if p.z>-.1 else '#7b776b'),jit=.07); m.ao(1,.6,12,True); m.obj(f'rock{k}')
# 壺穴岩盤
for k in range(2):
    m=Mesh(); n=26; rr=[2.7*(1+.22*noise.noise(Vector((math.cos(2*pi*i/n)*1.4,math.sin(2*pi*i/n)*1.4,k*5+2)))) for i in range(n)]
    pr=[(1.12,-.6),(1.05,.05),(.98,.26),(.8,.33),(.5,.36),(0,.37)]; vs=[];fs=[]
    for f_,z in pr:
        for i in range(n): a=2*pi*i/n; x,y=math.cos(a)*rr[i]*f_,math.sin(a)*rr[i]*f_*.8; vs.append((x,y,z+.07*noise.noise(Vector((x*1.3,y*1.3,k)))))
    for j in range(len(pr)-1):
        for i in range(n): fs.append([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i])
    m.add(vs,fs,lambda p:'#a39c8a' if p.z>.2 else '#7f7a6c',jit=.06)
    for x,y,r in ([(-1.1,.3,.55),(.5,-.6,.42),(.9,.7,.62),(-.3,-.95,.28),(-.2,.95,.3)],[(0,.1,.8),(1.35,-.5,.4),(-1.4,-.3,.46),(-.7,.95,.3)])[k]:
        m.lathe((x,y,.36),[(r*1.32,-.03),(r*1.16,.05),(r,.045),(r*.92,-.03),(r*.86,-.08)],'#b3ac99',n=16,jit=.05); m.lathe((x,y,.36),[(r*.93,-.005),(r*.62,.0),(0,.0)],'#3f7f86',n=16,jit=0)
        m.lathe((x,y,.362),[(r*.95,.002),(r*.80,.004)],'#28545c',n=16,jit=0)
    m.ao(.6,.5,10); m.obj(f'pothole{k}')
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
t=Mesh(); t.tube([(0,0,-.5),(.05,0,.9),(-.1,.1,2.3),(.1,0,3.6)],[.5,.34,.3,.22],BK,n=8); t.tube([(0,0,2.2),(1.0,.3,3.4),(1.9,.5,4.4)],[.2,.15,.08],BK,n=6); t.tube([(0,0,2.),(-.9,-.5,3.3),(-1.7,-.6,4.3)],[.2,.14,.08],BK,n=6); t.tube([(0,0,2.6),(.1,-1.,3.9),(.2,-1.6,4.9)],[.17,.12,.07],BK,n=6)
tree('camphor',t,[((0,0,5.6),(1.9,1.9,1.35)),((1.9,.5,4.8),(1.45,1.4,.95)),((-1.8,-.6,4.7),(1.5,1.45,.95)),((.3,-1.7,5.),(1.35,1.3,.9)),((-.4,1.6,5.1),(1.5,1.3,1.)),((.3,.2,6.7),(1.15,1.15,.8))],(0,0,4.),.62,0,['#7f9e45','#8fae4e','#6f9040','#a3b659'],230,42)
t=Mesh(); t.tube([(0,0,-.4),(.15,.05,1.4),(-.1,.1,3.),(.25,0,4.8)],[.26,.2,.16,.1],'#8a8170',n=7); t.tube([(0,0,2.4),(-.9,.2,3.9),(-1.2,.3,5.0)],[.12,.09,.05],'#8a8170',n=5); t.tube([(0,.1,2.9),(.9,-.4,4.4)],[.11,.05],'#8a8170',n=5)
tree('acacia',t,[((.2,0,5.7),(1.3,1.3,.9)),((-1.2,.3,5.),(1.1,1.05,.75)),((1.1,-.5,4.8),(1.1,1.05,.75)),((.1,.9,4.9),(.95,.9,.65)),((.1,-.3,6.4),(.75,.75,.5))],(0,0,4.),.6,1,['#8aa04c','#9aae58','#7a9347'],140,30)
t=Mesh(); cs=[]
for i in range(9):
    a=i*2.4; r=.18+.1*i**.5; x,y=math.cos(a)*r,math.sin(a)*r; L=R.uniform(5.2,7.4); ln=R.uniform(.9,1.7); pts=[(x+math.cos(a)*ln*(k/6)**2.2,y+math.sin(a)*ln*(k/6)**2.2,-.2+L*k/6-(.5*(k/6)**5)) for k in range(7)]; t.tube(pts,[.065]*5+[.045,.02],R.choice(['#9bab55','#86994a','#b3b566']),n=5); 
    for k in(3,4,5,6): cs.append((pts[k],(.55,.55,.5)))
tree('bamboo',t,cs,(0,0,3.6),.62,2,['#93ab4d','#a6bb5b','#7f9a45'],110,30)
t=Mesh(); t.tube([(0,0,-.3),(.05,0,1.2),(0,.05,2.7)],[.2,.13,.11],'#5e4a38',n=7)
def fronds(m,n,L,z,col,cell=3,droop=1.):
    ux,uy=.5,0
    for i in range(n):
        a=i*2*pi/n+R.uniform(-.15,.15); e=R.uniform(.35,.75); d=Vector((math.cos(a),math.sin(a),0)); sd=Vector((-d.y,d.x,0))*.62*L/2.2; seg=4; cl=lin(R.choice(col)); o=len(m.v)
        for k in range(seg+1):
            u=k/seg; p=d*(L*u*.95)+Vector((0,0,z+L*(e*u-droop*.72*u*u))); m.v+=[p-sd-Vector((0,0,.12*L*.4)),p,p+sd-Vector((0,0,.12*L*.4))]
        for k in range(seg):
            for j in(0,1):
                f=[o+k*3+j,o+(k+1)*3+j,o+(k+1)*3+j+1,o+k*3+j+1]; u0,u1=k/seg,(k+1)/seg; v0,v1=j/2,(j+1)/2
                m.f.append(f); g=.72+.4*u0; m.c.append([(*[x*g for x in cl],1)]*4); m.sm.append(True); m.uv.append([(ux+.01+.48*u0,uy+.01+.48*v0),(ux+.01+.48*u1,uy+.01+.48*v0),(ux+.01+.48*u1,uy+.01+.48*v1),(ux+.01+.48*u0,uy+.01+.48*v1)]); nn=(Vector((0,0,1))+d*.5*u0).normalized(); m.n.append([nn]*4)
t.ao(1,.4,8); t.obj('fern_trunk'); m=Mesh(); fronds(m,11,2.5,2.65,['#7fa04a','#8fb055','#6c9143']); m.obj('fern_leaf',uv=True,mat='leaf'); m=Mesh(); fronds(m,7,2.5,2.65,['#7fa04a','#6c9143']); m.obj('fern_leafL',uv=True,mat='leaf')
m=Mesh(); fronds(m,7,.95,.1,['#86a851','#6f9545'],droop=.8); m.obj('fernlow',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.42),(.5,.42,.32))],(0,0,.0),.3,0,['#4f7f3a','#5d8d42','#447236'],16,1); m.obj('tea',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.4),(.35,.35,.38))],(0,0,-.1),.3,0,['#5f8f5c','#4f8260','#74a066'],12,1); m.obj('indigo',uv=True,mat='leaf')
m=Mesh(); cards(m,[((0,0,.5),(.85,.8,.5)),((.7,.3,.4),(.5,.5,.35))],(0,0,-.2),.4,0,['#7a9a48','#8aa84f','#688a42'],34,1); m.obj('bush',uv=True,mat='leaf')
# 大榕樹
t=Mesh(); B2='#85745f'
for i in range(9): a=i*.7; t.tube([(math.cos(a)*1.9,math.sin(a)*1.9,-.4),(math.cos(a)*.75,math.sin(a)*.75,.8),(math.cos(a+.3)*.4,math.sin(a+.3)*.4,2.8),(math.cos(a+.4)*1.2,math.sin(a+.4)*1.2,4.6),(math.cos(a+.5)*3.4,math.sin(a+.5)*3.4,6.2)],[.2,.4,.42,.28,.1],B2,n=7)
for i in range(16): a=R.uniform(0,6.28); r=R.uniform(1.8,3.9); t.tube([(math.cos(a)*r,math.sin(a)*r,5.6),(math.cos(a)*r+.1,math.sin(a)*r,R.uniform(1.2,3.4))],[.04,.015],B2,n=4)
tree('banyan',t,[((math.cos(a)*3.3,math.sin(a)*3.3,6.4+.5*math.sin(a*3)),(2.1,2.1,1.3)) for a in [i*pi/4 for i in range(8)]]+[((0,0,7.6),(2.8,2.8,1.5))],(0,0,4.8),.72,0,['#5f8a3c','#6f9a45','#547d38','#84a850'],420,120)
# 香蕉
m=Mesh(); m.tube([(0,0,-.2),(0,0,1.6)],[.16,.11],'#a9b070',n=7)
for i in range(8):
    a=i*2.4; d=Vector((math.cos(a),math.sin(a),0)); s=Vector((-d.y,d.x,0)); vs=[];fs=[]; L=R.uniform(1.7,2.3)
    for k in range(7):
        u=k/6; p=d*L*u*.8+Vector((0,0,1.55+L*(.75*u-.85*u*u))); w=.34*math.sin(pi*min(1,.12+u*.86)); vs+=[(p-s*w-Vector((0,0,.05)))[:],p[:],(p+s*w-Vector((0,0,.05)))[:]]
    for k in range(6):
        for j in(0,1): q=[k*3+j,k*3+3+j,k*3+4+j,k*3+1+j]; fs+=[q,q[::-1]]
    m.add(vs,fs,R.choice(['#86ab4c','#9cbd5b','#74993f']),smooth=False,jit=.08)
m.ao(1,.4,8); m.obj('banana')
export('env.glb'); bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('env.blend'))
pack('env')
print('faces',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
