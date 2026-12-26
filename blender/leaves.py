# 葉片貼圖集 2x2：闊葉、相思樹、竹、蕨
import cairocffi as cairo, numpy as np, math, random
S=512; H=S//2; random.seed(3)
sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,S,S); c=cairo.Context(sf)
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
def acacia():
    for k in range(120):
        x,y=random.gauss(0,44),random.gauss(0,44)
        if math.hypot(x,y)>88: continue
        leaf(x,y,math.atan2(y,x)+random.uniform(-.7,.7),random.uniform(32,46),4.2,.6+.4*k/120,random.uniform(-7,7))
def bamboo():
    for k in range(46):
        x,y=random.uniform(-80,80),random.uniform(-90,40)
        leaf(x,y,math.pi/2+random.uniform(-.8,.8),random.uniform(46,72),6,.6+.4*k/46)
def fern():
    c.set_line_width(4); c.set_source_rgba(.55,.5,.4,1); c.move_to(-122,0); c.line_to(120,0); c.stroke()
    for k in range(46):
        t=k/45; x=-118+232*t; L=78*math.sin(math.pi*min(1,.18+t*.82))**.8+4
        for s in(-1,1): leaf(x,0,s*(1.25-.35*t),L,4.6,.72+.28*random.random(),s*-4)
cell(0,0,broad);cell(1,0,acacia);cell(0,1,bamboo);cell(1,1,fern)
a=np.ndarray((S,S,4),np.uint8,sf.get_data()).astype(float)
al=a[...,3:]/255; rgb=np.where(al>0,a[...,:3]/np.maximum(al,1e-3),190)
# 邊緣外擴避免黑邊
import cv2
m=(al[...,0]>.5).astype(np.uint8); bl=cv2.GaussianBlur(rgb*m[...,None],(0,0),6)/np.maximum(cv2.GaussianBlur(m.astype(float),(0,0),6)[...,None],.02)
rgb=np.where(m[...,None]>0,rgb,np.clip(bl,120,235))
cv2.imwrite('leaves.png',np.dstack([rgb,a[...,3:]]).astype(np.uint8)); cv2.imwrite('leaves.webp',np.dstack([rgb,a[...,3:]]).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,88])
