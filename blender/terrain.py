import numpy as np, ctypes, json, base64, cv2
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter as gf, map_coordinates
rng=np.random.default_rng(7)
N=513; S=900.; ax=np.linspace(-S/2,S/2,N); X,Z=np.meshgrid(ax,ax)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(n,sc,seed,shape=N):
    r=np.random.default_rng(seed); out=0;amp=1;tot=0
    for o in range(n):
        k=int(sc*2**o)+3; g=r.random((k,k)).astype(np.float32)
        out=out+amp*cv2.resize(g,(shape,shape),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=.5
    return out/tot
def spl(P,step=2.):
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    t=np.arange(0,d[-1],step); 
    out=CubicSpline(d,P[:,:2])(t)
    ex=[np.interp(t,d,P[:,k]) for k in range(2,P.shape[1])]
    return np.c_[out,*ex] if ex else out
def dist(pts,x=None,z=None):
    x=X if x is None else x; z=Z if z is None else z
    d,i=cKDTree(pts[:,:2]).query(np.c_[x.ravel(),z.ravel()],workers=2); return d.reshape(x.shape),i.reshape(x.shape)
# rivers: x,z,level,halfwidth
main=spl([(500,-235,0,13),(330,-165,0,13),(225,-205,0,13),(120,-160,0,14),(30,-92,0,17),(-60,-78,0,17),(-150,-128,0,15),(-240,-92,0,15),(-330,-20,0,17),(-500,5,0,17)])
creek=spl([(40,500,66,2.6),(62,400,58,2.8),(98,325,50,3),(72,264,42,4.6),(74,238,38.5,4.6),(104,186,22,3.6),(62,108,8.5,4),(80,45,3.2,4.5),(44,-20,.8,5),(20,-90,0,6)])
rill=spl([(345,150,88,1.4),(262,128,42,1.6),(185,112,20,1.8),(120,118,11.5,2),(66,106,8.8,2.2)])
sites=dict(
 ferry=(-14,-52,2.2,15),market=(-52,-14,3.2,24),north=(-34,-122,2.4,11),village=(-92,-182,4.5,46),luenwei=(-262,-176,4.5,44),
 weir=(-306,-62,2.2,16),mlake=(-352,-262,8,40),rent=(168,52,12,17),temple=(258,40,66,19),summit=(352,92,119,11),
 zhang=(-104,226,56,34),maokong=(90,250,41,15),caonan=(38,372,62,24),meadow=(10,34,3.6,52),pavil=(-60,112,27,9),zoo=(300,-262,5,30))
hill=lambda cx,cz,rx,rz,a,p=1.:a*np.exp(-(((X-cx)/rx)**2+((Z-cz)/rz)**2)**p)
wn=noise(4,5,3)-.5; X0=X+wn*60; Z0=Z+(noise(4,5,4)-.5)*60
def G(cx,cz,rx,rz,a,p=1.): return a*np.exp(-(((X0-cx)/rx)**2+((Z0-cz)/rz)**2)**p)
h=np.maximum.reduce([G(352,92,125,120,122),G(262,60,90,75,66),G(420,260,150,150,105),G(-110,240,150,115,60),G(40,400,170,110,66),G(-330,330,170,140,88),
  G(-70,-350,150,85,62),G(150,-340,130,90,52),G(-220,-400,130,80,50),G(-420,-400,100,90,60),G(220,300,130,110,78),G(-380,140,110,110,44),G(-45,110,70,60,30)])
h=h*.72+gf(h,10)*.28
rid=1-np.abs(noise(5,7,11)-.5)*2; h+= (rid-.75)*np.clip(h,0,60)*.5+ (noise(5,12,5)-.5)*np.clip(h,4,40)*.5
edge=ss(385,450,np.maximum(np.abs(X),np.abs(Z)))
dm,_=dist(main); dc,ic=dist(creek); dr,ir=dist(rill)
h+=edge*38*ss(30,110,dm)
h=3+h*ss(24,125,dm)
wl=creek[ic,2]; h=wl+1.1+(h-wl-1.1)*ss(9,105,dc)
wr=rill[ir,2]; t=ss(3,45,dr); h=np.where(dr<45,(wr+.8)*(1-t)+h*t,h)
for k,(cx,cz,lv,r) in sites.items():
    d=np.hypot(X-cx,Z-cz); t=ss(r,r*2.1+10,d); h=lv*(1-t)+h*t
h=h.astype(np.float32); m=np.ones_like(h)*.9
for k,(cx,cz,lv,r) in sites.items(): m*=ss(r*.8,r*1.8,np.hypot(X-cx,Z-cz)).astype(np.float32)
m=np.ascontiguousarray(m,dtype=np.float32); h=np.ascontiguousarray(h)
L=ctypes.CDLL('./erode.so'); L.erode(h.ctypes.data_as(ctypes.c_void_p),m.ctypes.data_as(ctypes.c_void_p),N,150000)
h=gf(h,1.3)
samp=lambda a,x,z:map_coordinates(a,[(np.asarray(z)+S/2)/S*(N-1),(np.asarray(x)+S/2)/S*(N-1)],order=1,mode='nearest')
paths={
 'tea':[(-14,-52),(-52,-14),(-66,40),(-60,112),(-86,165),(-104,226)],
 'temple':[(-14,-52),(20,-5),(62,16),(100,38),(168,52),(205,78),(238,96),(262,78),(240,52),(258,40)],
 'summit':[(258,40),(290,58),(300,95),(318,122),(346,126),(368,108),(352,92)],
 'mao':[(168,52),(150,110),(128,170),(118,215),(92,252),(110,300),(80,345),(38,372)],
 'ridge':[(38,372),(-20,330),(-60,275),(-104,226)],
 'north':[(-34,-122),(-60,-150),(-92,-182),(-150,-190),(-205,-170),(-262,-176),(-290,-120),(-306,-62)],
 'lake':[(-262,-176),(-300,-220),(-335,-240)],
 'zoo':[(-60,-150),(20,-175),(100,-200),(170,-240),(300,-262)],
}
PP={k:spl(v,2.) for k,v in paths.items()}
allp=[]
for k,p in PP.items():
    hh=samp(h,p[:,0],p[:,1]); hh=gf(hh,9,mode='nearest')
    allp.append(np.c_[p,hh])
AP=np.concatenate(allp); dp,ip=dist(AP); t=ss(2.2,15,dp); h=gf(AP[ip,2],1.2)*(1-t)+h*t
for k,(cx,cz,lv,r) in sites.items():
    d=np.hypot(X-cx,Z-cz); t=ss(r*.75,r*1.1+3,d); h=lv*(1-t)+h*t
# paddies
def paddymask(x,z):
    P=0
    for cx,cz,rx,rz in [(-215,-222,38,24),(-318,-168,20,28),(-262,-128,26,14),(-20,-205,30,22),(-160,-228,24,18)]:
        P=np.maximum(P,1-ss(.85,1.0,((x-cx)/rx)**4+((z-cz)/rz)**4))
    return P
pm=paddymask(X,Z); plv=4.2; h=h*(1-pm)+plv*pm
bund=lambda x,z:np.maximum(1-ss(.0,.09,np.abs(((x+z*.12)/13)%1-.5)),1-ss(.0,.09,np.abs(((z-x*.1)/10)%1-.5)))
h+=pm*bund(X,Z)*.35
# lake
dl=np.hypot((X+352)/1.25,Z+262); lk=ss(30,22,dl); h=h*(1-lk)+(5.2)*lk
# carve
def carve(h,d,wlv,hw,depth):
    bed=wlv-depth*(1-np.clip(d/hw,0,1)**2)+np.clip(d/hw-1,0,9)*.9
    t=ss(1.0,2.0,d/hw); return np.where(d<hw*2,np.minimum(h,bed*(1-t)+h*t) if True else h,h)
_,im=dist(main); h=carve(h,dm,main[im,2],main[im,3],2.6); h=carve(h,dc,wl,creek[ic,3],1.1); h=carve(h,dr,wr,rill[ir,3],.5)
h=h.astype(np.float32)
# potholes at maokong
for a in range(9):
    px=creek[(np.hypot(creek[:,0]-74,creek[:,1]-248)).argmin()-6+a*2]
    h-=1.1*np.exp(-((X-px[0]-rng.uniform(-2,2))**2+(Z-px[1])**2)/3.)
np.save('h.npy',h)
# ---- colour map
M=2048; a2=np.linspace(-S/2,S/2,M); x2,z2=np.meshgrid(a2,a2)
H=cv2.resize(h,(M,M),interpolation=cv2.INTER_CUBIC); gy,gx=np.gradient(H,S/M); slope=np.hypot(gx,gy)
big=[noise(5,6,21,M),noise(5,18,22,M),noise(3,220,23,M),noise(4,60,24,M)]
c=lambda s:np.array([int(s[i:i+2],16) for i in (1,3,5)],float)
def mix(A,B,t): return A*(1-t[...,None])+B*t[...,None]
col=mix(c('#7f985c')[None,None],c('#a3ab6c'),ss(.38,.62,big[0])); col=mix(col,c('#b5aa72'),ss(.52,.72,big[1])*.6)
up=lambda a:cv2.resize(a.astype(np.float32),(M,M),interpolation=cv2.INTER_CUBIC)
D=lambda p:up(dist(p)[0])
dM,dC,dR=up(dm),up(dc),up(dr); dP=dist(AP,x2[::2,::2],z2[::2,::2])[0]; dP=up(dP)
sm=np.zeros((M,M)); 
for k,(cx,cz,lv,r) in sites.items(): sm=np.maximum(sm,1-ss(r*.9,r*1.5,np.hypot(x2-cx,z2-cz)))
forest=ss(6,20,H)*ss(.40,.56,big[0]*.35+big[1]*.45+.2*ss(.1,.6,slope)+.05)*(1-sm)*ss(5,14,dP)*ss(6,16,dC); 
forest=np.maximum(forest,ss(.35,.6,slope)*ss(12,24,H)*.8*(1-sm)*ss(5,12,dP))
col=mix(col,c('#5e7a4c'),forest*.85); 
col=mix(col,c('#7f8068'),ss(1.0,1.5,slope+(big[2]-.5)*.5)*.85); 
col=mix(col,c('#b5a986'),(1-ss(1.0,1.5,dM/17+(big[3]-.5)*.5))); col=mix(col,c('#a39d86'),(1-ss(4,8,dC+(big[3]-.5)*6))); col=mix(col,c('#a39d86'),(1-ss(2,4,dR+(big[3]-.5)*3)))
pd=up(pm); bd=bund(x2,z2); col=mix(col,mix(c('#8caa5e')[None,None],c('#acb86c'),ss(.4,.6,big[1])),pd); col=mix(col,c('#a58f5f'),pd*ss(.3,.8,bd)*.8)
# bare ground
bare=np.zeros((M,M))
for k,r in dict(market=17,village=30,luenwei=16,temple=14,rent=13,ferry=8,north=8,zhang=13,caonan=9,summit=5,pavil=5).items():
    cx,cz=sites[k][:2]; bare=np.maximum(bare,(1-ss(r*.6,r*1.15,np.hypot(x2-cx,z2-cz)+(big[3]-.5)*r*1.4))*.8)
pth=1-ss(1.1,2.5,dP+(big[2]-.5)*2.6+(big[3]-.5)*1.5); bare=np.maximum(bare,pth)
col=mix(col,mix(c('#a9967a')[None,None],c('#c4b496'),ss(.35,.65,big[3])),bare)
# tea terraces and indigo
def fld(cx,cz,rx,rz): return 1-ss(.8,1.05,((x2-cx)/rx)**4+((z2-cz)/rz)**4)
teaF=[(-150,250,30,26),(-70,268,26,20),(-160,190,24,18),(0,362,16,14),(70,392,16,12)]; indF=[(-52,205,20,18),(-120,282,18,12)]
tea=np.maximum.reduce([fld(*f) for f in teaF]); ind=np.maximum.reduce([fld(*f) for f in indF])
col=mix(col,c('#a98a5d'),np.maximum(tea,ind)*.75*(1-bare))
grass=(1-bare)*(1-ss(.8,1.1,slope))*ss(1.15,1.5,dM/17)*ss(5,8,dC)*ss(2.5,4,dR)*(1-np.maximum(tea,ind)*.85)*(1-forest*.45)*ss(23,29,np.hypot((x2+352)/1.25,z2+262))
# paint strokes: directional smear quantisation
br=(big[2]-.5)*26+(big[3]-.5)*24; col=col+br[...,None]*np.array([1,1,.7])
col=cv2.blur(col.astype(np.float32),(3,3))
# occlusion
occ=np.clip((gf(H,14)-H)*.05,-.12,.22)+np.clip((gf(H,4)-H)*.09,-.1,.2); col*= (1-occ)[...,None]
# ---- trees
hs=lambda x,z:samp(h,x,z)
mm=lambda a,x,z:a[np.clip(((np.asarray(z)+S/2)/S*(M-1)).astype(int),0,M-1),np.clip(((np.asarray(x)+S/2)/S*(M-1)).astype(int),0,M-1)]
cand=rng.uniform(-436,436,(60000,2)); kp=[];grid={}
fo=np.array(mm(forest,cand[:,0],cand[:,1])); nz=rng.random(len(cand))
wet=np.array(mm(dC,cand[:,0],cand[:,1])); wm=np.array(mm(dM,cand[:,0],cand[:,1])); pa=np.array(mm(dP,cand[:,0],cand[:,1])); ba=np.array(mm(np.maximum(bare,pd),cand[:,0],cand[:,1])); fl=np.array(mm(np.maximum(tea,ind),cand[:,0],cand[:,1])); sl=np.array(mm(slope,cand[:,0],cand[:,1]))
dRk=np.array(mm(dR,cand[:,0],cand[:,1]))
blds=[]
for i,(x,z) in enumerate(cand):
    p=fo[i]*.95+.018
    if wm[i]<21 or wet[i]<6.5 or dRk[i]<3.5 or pa[i]<4 or ba[i]>.12 or fl[i]>.1 or sl[i]>1.25 or nz[i]>p: continue
    if any(np.hypot(x-s[0],z-s[1])<s[3]*(1.0 if k not in('meadow',) else .0) for k,s in sites.items()): continue
    if np.hypot((x+352)/1.25,z+262)<31: continue
    R=6.6 if fo[i]>.5 else 10; g=(int(x//11),int(z//11))
    if any(np.hypot(x-q[0],z-q[1])<R for a in(-1,0,1) for b in(-1,0,1) for q in grid.get((g[0]+a,g[1]+b),())): continue
    y=float(hs([x],[z])[0]); dz=np.hypot(x+104,z-226)
    u=rng.random()
    if wet[i]<24 and u<.4: k=3
    elif dz<120: k=0 if u<.75 else 1
    elif (abs(x+92)<95 and abs(z+182)<80 or abs(x+262)<80 and abs(z+176)<70 or wm[i]<45) and u<.7: k=2
    else: k=0 if u<.35 else 1 if u<.8 else 2 if u<.9 else 3
    s=rng.uniform(.8,1.3); grid.setdefault(g,[]).append((x,z)); kp.append((round(x,1),round(z,1),k,round(s,2)))
print('trees',len(kp),np.bincount([k[2] for k in kp]))
sh=np.zeros((M,M),np.float32)
for x,z,k,s in kp: cv2.circle(sh,(int((x+3+S/2)/S*M),int((z+1.5+S/2)/S*M)),int([4.6,3.6,3.2,2.6][k]*s/S*M),1.,-1)
sh=cv2.GaussianBlur(sh,(0,0),2.2); col*=(1-sh*.30)[...,None]*np.array([1,1,1]); col+=sh[...,None]*np.array([-4,0,9]); grass*=(1-sh*.35)
cv2.imwrite('color.webp',np.clip(col,0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,82])
# mask: R grass, G tall(rice), B forest
mk=np.stack([grass,pd*(1-ss(.3,.7,bd)),forest],-1); mk=cv2.resize(mk.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA)
cv2.imwrite('mask.png',np.clip(mk*255,0,255).astype(np.uint8)[...,::-1])
hmin,hmax=float(h.min()),float(h.max()); q=((h-hmin)/(hmax-hmin)*65535).astype('<u2')
def rows(F,sp):
    o=[]
    for cx,cz,rx,rz in F:
        for z in np.arange(cz-rz,cz+rz,sp*1.35):
            for x in np.arange(cx-rx,cx+rx,sp*.72):
                if ((x-cx)/rx)**4+((z-cz)/rz)**4<.8 and float(mm(dP,[x],[z])[0])>3 and float(mm(bare,[x],[z])[0])<.3: o.append((round(float(x+rng.uniform(-.1,.1)),1),round(float(z+np.sin(x*.08)*1.5),1)))
    return o
W=dict(size=S,n=N,hmin=hmin,hmax=hmax,trees=[v for k in kp for v in k],sites={k:[float(q) for q in v] for k,v in sites.items()},
 main=np.round(main[::3],2).tolist(),creek=np.round(creek[::1],2).tolist(),rill=np.round(rill[::1],2).tolist(),paths={k:np.round(p[::4],1).tolist() for k,p in PP.items()},
 tea=rows(teaF,1.9),indigo=rows(indF,1.7))
print(len(W['tea']),len(W['indigo']),hmin,hmax)
b=lambda p:base64.b64encode(open(p,'rb').read()).decode()
open('../assets/terrain.js','w').write('// 由 terrain.py 產生：高度圖、地表、植被分布\nexport const WORLD='+json.dumps(W,separators=(',',':'))+';\nexport const HEIGHT="'+base64.b64encode(q.tobytes()).decode()+'";\nexport const COLOR="data:image/webp;base64,'+b('color.webp')+'";\nexport const MASK="data:image/png;base64,'+b('mask.png')+'";\n')
# preview
lz=np.clip(.62+(-gx*.6-gy*.35),.35,1.25)[...,None]; pv=np.clip(col*lz,0,255).astype(np.uint8)
wt=(dM<15)|(dC<3.4)|(np.hypot((x2+352)/1.25,z2+262)<25); pv[wt]=(110,160,165)
cv2.imwrite('pv.jpg',cv2.resize(pv,(1100,1100),interpolation=cv2.INTER_AREA)[...,::-1])
