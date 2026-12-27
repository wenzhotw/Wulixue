# 葉片貼圖集 2x2：闊葉、江某、竹、蕨
import cairocffi as cairo, numpy as np, math, random, sys
from PIL import Image
S=1024; H=256; pi=math.pi; random.seed(3)
sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,S,S); c=cairo.Context(sf); c.scale(S/512,S/512)
def leaf(x,y,a,L,w,sh,curve=0):
    c.save(); c.translate(x,y); c.rotate(a); c.move_to(0,0)
    c.curve_to(L*.3,-w+curve,L*.7,-w+curve,L,curve*1.4); c.curve_to(L*.7,w+curve,L*.3,w+curve,0,0); c.set_source_rgba(sh,sh,sh,1); c.fill()
    c.move_to(L*.1,0); c.line_to(L*.85,curve); c.set_source_rgba(sh*.86,sh*.86,sh*.86,1); c.set_line_width(1.3); c.stroke(); c.restore()
def cell(i,j,f):
    c.save(); c.rectangle(i*H,j*H,H,H); c.clip(); c.translate(i*H+H/2,j*H+H/2); f(); c.restore()
def twig(P,w=1.6,g=.46):
    c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.set_source_rgba(g,g,g*.92,1); c.set_line_width(w); c.stroke()
def spray(x,y,a,n,L,w,g,step=8.5,bend=0.,spread=1.05):
    """一枝：葉子左右互生，越靠枝梢越小、越往前伸；回傳要畫的葉，畫的順序另外排"""
    P=[(x,y)]; out=[]
    for i in range(n):
        a+=bend; x+=math.cos(a)*step; y+=math.sin(a)*step; P.append((x,y)); t=i/max(1,n-1); s=1 if i%2 else -1; l=L*(1.05-.35*t)*random.uniform(.86,1.12)
        out.append((x,y,a+s*(spread-.55*t)+random.uniform(-.22,.22),l,w*l/L,g*random.uniform(.88,1.10)))
    out.append((x,y,a+random.uniform(-.15,.15),L*.80,w*.72,min(1,g*1.08))); return P,out
def broad():      # 樟、榕一類：葉長 7 到 10 公分，一枝一枝往外長，邊緣參差、中間透得到光
    T=[]
    for k in range(58):      # 後面一層暗的，補滿枝間
        r=86*math.sqrt(random.random()); t=random.uniform(0,2*pi); x,y=math.cos(t)*r,math.sin(t)*r*.86+8; leaf(x,y,math.atan2(y-60,x)+random.uniform(-.8,.8),random.uniform(19,26),random.uniform(6.5,8.5),random.uniform(.50,.62))
    B=[(-pi/2+q,n,g) for q,n,g in((-1.75,7,.62),(1.72,7,.62),(-1.38,8,.68),(1.34,8,.69),(-1.02,9,.75),(1.0,9,.77),(-.66,9,.83),(.68,9,.85),(-.32,10,.90),(.36,10,.92),(.02,10,.98))]
    for i,(a,n,g) in enumerate(B):
        x0,y0=random.uniform(-10,10),58+random.uniform(-14,18); P,L=spray(x0,y0,a+random.uniform(-.08,.08),n,random.uniform(21,25),random.uniform(6.6,8.0),g,step=random.uniform(11,13.5),bend=random.uniform(-.05,.05)); twig([(0,104),(x0*.5,80)]+P); T+=[(q[5]+random.uniform(-.07,.07),q) for q in L]
        for j in(3,6):      # 側枝
            if j<n-1: x,y=P[j]; _,L2=spray(x,y,a+(1 if j%2 else -1)*random.uniform(.7,1.0),4,19,6.2,g*.96,step=10); T+=[(q[5]+random.uniform(-.07,.07),q) for q in L2]
    for _,(x,y,a,l,w,g) in sorted(T,key=lambda q:q[0]):
        e=math.hypot(x+math.cos(a)*l,y+math.sin(a)*l); leaf(x,y,a,l*(1 if e<118 else .6),w,min(1,g),curve=random.uniform(-2,2))
def jiangmou():   # 江某（鵝掌柴）：小葉六到十一片，柄上撐開像一把傘，叢生在枝端
    P=[(random.uniform(-86,86),random.uniform(-78,84)) for _ in range(400)]; Q=[]
    for p in P:
        if math.hypot(*p)<90 and all(math.hypot(p[0]-q[0],p[1]-q[1])>29 for q in Q): Q.append(p)
    Q=sorted(Q,key=lambda p:p[1]+random.uniform(-40,40)); n=len(Q)
    for k,(x,y) in enumerate(Q):
        m=random.choice((7,8,8,9)); R=random.uniform(27,33); g=.60+.40*k/n; a0=math.atan2(y-70,x)
        c.save(); twig([(x*.35,y*.35+46),(x*.8,y*.8+14),(x,y)],1.8,g*.62); c.translate(x,y); c.rotate(a0+pi/2); c.scale(1,random.uniform(.62,.95))
        for q in range(m):      # 前面的小葉短、垂得多；每片有小柄，中心留空
            t=2*pi*(q+.5)/m+random.uniform(-.08,.08); r=R*(.86+.14*math.cos(t+pi/2)); h=r*.185; dx,dy=math.cos(t),math.sin(t); twig([(0,0),(dx*7,dy*7)],1.3,g*.62); leaf(dx*6,dy*6,t+random.uniform(-.10,.10),r,h*1.15,min(1,g*random.uniform(.90,1.08)*(1.0+.08*dy)))
        c.restore()
def bamboo():      # 竹：細枝互生三到七片葉，葉長 8 到 15 公分，往下垂
    F=[(random.uniform(-96,96),random.uniform(-100,46)) for _ in range(300)]; Q=[]
    for p in F:
        if all(math.hypot(p[0]-q[0],(p[1]-q[1])*1.15)>21 for q in Q): Q.append(p)
    n=len(Q)
    for k,(x,y) in enumerate(sorted(Q,key=lambda p:p[1]+random.uniform(-45,45))):
        a0=pi/2+x/96*.60+random.uniform(-.45,.45); g=.56+.44*k/n; twig([(x*.62,min(-114,y-24)),(x*.9,y-14),(x,y)],1.0,g*.66); m=random.choice((3,4,5,5,6)); X,Y=x,y
        for q in range(m):      # 沿著細枝一左一右，末端一片
            t=0 if q==m-1 else (1 if q%2 else -1)*random.uniform(.40,.95); l=random.uniform(28,43); leaf(X,Y,a0+t,l,3.5,min(1,g*random.uniform(.88,1.12)),curve=t*3); X+=math.cos(a0)*5; Y+=math.sin(a0)*5
def fern():   # 筆筒樹：羽片成對、彼此有空隙，羽片上再分小羽片
    n=19
    for k in range(n):
        t=k/(n-1); x=-104+214*t**.94; L=94*(math.sin(math.pi*min(1,.20+t*.80))**.72)+5; w=5.6*(.55+.45*math.sin(math.pi*min(1,.25+t*.7)))
        for s in(-1,1):
            c.save(); c.translate(x,0); c.rotate(s*(1.36-.50*t)); g=.74+.24*random.random(); m=max(4,int(L/4.6))
            for q in range(m):
                u=(q+.6)/m; r=w*(1-u**2.2)**.8*1.25+.6; sh=g*(.90+.14*((q+k)%2))
                for h in(-1,1): leaf(L*u-1.5,0,h*(1.12-.35*u),r*1.12,1.75,min(1,sh))
            c.move_to(0,0); c.line_to(L*.97,0); c.set_source_rgba(g*.80,g*.80,g*.72,1); c.set_line_width(1.3); c.stroke(); c.restore()
    c.set_line_width(3.2); c.set_source_rgba(.66,.58,.42,1); c.move_to(-128,0); c.line_to(60,0); c.stroke(); c.set_line_width(1.8); c.move_to(60,0); c.line_to(114,0); c.stroke()
cell(0,0,broad);cell(1,0,jiangmou);cell(0,1,bamboo);cell(1,1,fern)
a=np.ndarray((S,S,4),np.uint8,sf.get_data()).astype(float)
al=a[...,3:]/255; rgb=np.where(al>0,a[...,:3]/np.maximum(al,1e-3),190)
# 邊緣外擴避免黑邊
import cv2
m=(al[...,0]>.5).astype(np.uint8); bl=cv2.GaussianBlur(rgb*m[...,None],(0,0),6)/np.maximum(cv2.GaussianBlur(m.astype(float),(0,0),6)[...,None],.02)
rgb=np.where(m[...,None]>0,rgb,np.clip(bl,120,235))
o=np.dstack([rgb[...,::-1],a[...,3:]]).astype(np.uint8); im=Image.fromarray(o)
# 檔案大半是透明通道：降成十二階，葉緣放大五倍也看不出差別（遊戲只拿它跟 .32 比大小），從 253 KB 變 146 KB
im.save('leaves.webp','WEBP',quality=80,alpha_quality=50,method=6)
if '--png' in sys.argv: im.save('leaves.png')      # 給人看的，程式不會讀
