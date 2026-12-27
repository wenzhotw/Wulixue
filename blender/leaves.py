# 葉片貼圖集 2x2：闊葉、江某、竹、蕨
import cairocffi as cairo, numpy as np, math, random
S=1024; H=256; random.seed(3)
sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,S,S); c=cairo.Context(sf); c.scale(S/512,S/512)
def leaf(x,y,a,L,w,sh,curve=0):
    c.save(); c.translate(x,y); c.rotate(a); c.move_to(0,0)
    c.curve_to(L*.3,-w+curve,L*.7,-w+curve,L,curve*1.4); c.curve_to(L*.7,w+curve,L*.3,w+curve,0,0); c.set_source_rgba(sh,sh,sh,1); c.fill()
    c.move_to(L*.1,0); c.line_to(L*.85,curve); c.set_source_rgba(sh*.86,sh*.86,sh*.86,1); c.set_line_width(1.3); c.stroke(); c.restore()
def cell(i,j,f):
    c.save(); c.rectangle(i*H,j*H,H,H); c.clip(); c.translate(i*H+H/2,j*H+H/2); f(); c.restore()
def broad():
    P=sorted([(random.gauss(0,46),random.gauss(0,46)) for _ in range(95)],key=lambda p:-p[1]*0+random.random())
    for k,(x,y) in enumerate(P):
        r=math.hypot(x,y)
        if r>92: continue
        leaf(x,y,math.atan2(y,x)+random.uniform(-.9,.9),random.uniform(24,34),random.uniform(8,11),.62+.38*k/len(P))
def jiangmou():   # 江某（鵝掌柴）：六到九片小葉排成手掌狀
    P=[(random.gauss(0,52),random.gauss(0,52)) for _ in range(46)]; P=[p for p in P if math.hypot(*p)<92]; n=len(P)
    for k,(x,y) in enumerate(P):
        a0=math.atan2(y,x)+random.uniform(-.6,.6); m=random.choice((6,7,7,8)); R=random.uniform(27,36); g=.58+.40*k/n
        c.save(); c.translate(x,y); c.rotate(a0); c.set_source_rgba(g*.86,g*.86,g*.70,1); c.set_line_width(1.8); c.move_to(-20,0); c.line_to(0,0); c.stroke()
        for q in range(m):
            t=(q/(m-1)-.5)*2; r=R*(1-.26*abs(t)); leaf(math.cos(t*2.25)*3,math.sin(t*2.25)*3,t*2.25+random.uniform(-.08,.08),r,r*.215,min(1,g*random.uniform(.92,1.08)))
        c.restore()
def bamboo():
    for k in range(46):
        x,y=random.uniform(-80,80),random.uniform(-90,40)
        leaf(x,y,math.pi/2+random.uniform(-.8,.8),random.uniform(46,72),6,.6+.4*k/46)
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
cv2.imwrite('leaves.png',np.dstack([rgb,a[...,3:]]).astype(np.uint8)); cv2.imwrite('leaves.webp',np.dstack([rgb,a[...,3:]]).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,88])
