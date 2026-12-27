# 地形：以真實高程為底，加上 1891 年的河道、聚落平台、山徑與水田
import numpy as np, ctypes, json, base64, cv2, heapq, os
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from geo import *
from squeeze import enc
rng=np.random.default_rng(7)
N=513; S=900.; ax=np.linspace(-S/2,S/2,N); X,Z=np.meshgrid(ax,ax)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(n,sc,seed,shape=N):
    r=np.random.default_rng(seed); out=0;amp=1;tot=0
    for o in range(n):
        k=int(sc*2**o)+3; g=r.random((k,k)).astype(np.float32); out=out+amp*cv2.resize(g,(shape,shape),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=.5
    return out/tot
def spl(P,step=2.):
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; t=np.arange(0,d[-1],step); out=CubicSpline(d,P[:,:2])(t); ex=[np.interp(t,d,P[:,k]) for k in range(2,P.shape[1])]
    return np.c_[out,*ex] if ex else out
def dist(pts,x=None,z=None):
    x=X if x is None else x; z=Z if z is None else z; d,i=cKDTree(pts[:,:2]).query(np.c_[x.ravel(),z.ravel()],workers=2); return d.reshape(x.shape),i.reshape(x.shape)
def samp(a,x,z): r=map_coordinates(a,[(np.atleast_1d(z)+S/2)/S*(N-1),(np.atleast_1d(x)+S/2)/S*(N-1)],order=1,mode='nearest'); return r if np.ndim(x) else r[0]
E=elev(X,Z)                                   # 公尺
# ---- 景美溪：沿真實河道中心線（北端由頭廷溪一帶進來，木柵以南南流，過渡船頭後轉西）
M0=[(520,-335),(450,-386),(405,-418),(362,-446),(328,-440),(311,-400),(305,-350),(288,-316),(266,-302),(240,-311),(214,-336),(194,-362),(176,-390),(163,-416),(148,-424),(120,-420),(90,-400),(52,-380),(5,-371),(-34,-350),(-58,-326),(-68,-300),(-92,-282),(-109,-262),(-114,-230),(-118,-180),(-117,-140),(-110,-104),(-117,-76),(-121,-40),(-128,-14),(-158,4),(-198,16),(-240,9),(-266,20),(-302,35),(-346,29),(-371,48),(-378,84),(-402,100),(-430,94),(-449,60),(-462,10),(-470,-50)]
main=spl([(x,z,0,11.5) for x,z in M0]); dm,im=dist(main)
# 溪面海拔沿程約 14→8 公尺；扣掉它，讓整段溪面在遊戲裡同為 0
lv=np.array([elev(x+np.array([-9,-5,0,5,9,0,0,0,0]),z+np.array([0,0,0,0,0,-9,-5,5,9])).min() for x,z in main[:,:2]]); lv=gf(np.minimum.accumulate(lv),12,mode='nearest'); print('溪面海拔',lv[::40].round(1))
g8=slice(None,None,8); w=1/(cKDTree(main[:,:2]).query(np.c_[X[g8,g8].ravel(),Z[g8,g8].ravel()],k=24)[0]+25)**2; q=cKDTree(main[:,:2]).query(np.c_[X[g8,g8].ravel(),Z[g8,g8].ravel()],k=24)[1]; base=cv2.resize(((w*lv[q]).sum(1)/w.sum(1)).reshape(X[g8,g8].shape).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC); base=gf(base,20)
h=(E-base)*K; h0=h.copy()
# ---- 指南溪（大坑溪）與小坑溪：真實高程算出的溪線；政大校園一段恢復成截彎取直以前的彎曲河道
C0=[(352,345),(350,318),(355,285),(347,250),(341,222),(334,204),(336,192),(318,181),(300,170),(272,156),(240,149),(212,134),(190,117),(165,115),(138,109),(100,103),(74,82),(63,52),(68,24),(52,8),(37,0),(33,-24),(14,-46),(18,-68),(8,-88),(-18,-98),(-42,-88),(-62,-74),(-78,-56),(-98,-50),(-124,-52)]
R0=[(338,56),(300,30),(262,0),(238,-20),(180,-22),(152,-48),(128,-63),(100,-71),(66,-75),(34,-73),(16,-66)]
def stream(P,hw,up=0.,end=None):
    p=spl(P); y=samp(h,p[:,0],p[:,1]); r=np.array([samp(h,p[:,0]+a,p[:,1]+b) for a,b in((0,0),(3,0),(-3,0),(0,3),(0,-3))]).min(0); y=np.minimum(y,r+.4); y=np.minimum.accumulate(y); y=gf(y,5,mode='nearest'); y=np.minimum.accumulate(y)-.55
    if end is not None: t=ss(.80,1.,np.linspace(0,1,len(y))); y=y*(1-t)+end*t; y=np.maximum(np.minimum.accumulate(y),end)
    u=np.linspace(0,1,len(y)); return np.c_[p,y,np.interp(u,[0,.35,.7,1],hw)]
creek=stream(C0,[2.0,3.0,3.8,4.6],end=0.); rill=stream(R0,[1.2,1.5,1.9,2.2]); j=np.hypot(creek[:,0]-rill[-1,0],creek[:,1]-rill[-1,1]).argmin(); t=ss(.8,1,np.linspace(0,1,len(rill))); rill[:,2]=np.maximum(rill[:,2]*(1-t)+creek[j,2]*t,creek[j,2]); rill[:,2]=np.minimum.accumulate(rill[:,2]); print('大坑溪',creek[0,2].round(1),'→',creek[-1,2].round(2),' 小坑溪',rill[0,2].round(1),'→',rill[-1,2].round(1),' 壺穴處',creek[np.hypot(creek[:,0]-341,creek[:,1]-222).argmin(),2].round(1))
# 指南溪瀑布：茶展中心步道過溪處（指南路三段 40 巷橋上游），大寮層厚砂岩造成的岩階，實高約 5 公尺。高程資料在海拔 155～168 公尺間最陡，35 公尺一點的網格看不出落差，在這裡補上
FJ=int(np.hypot(creek[:,0]-306.5,creek[:,1]-174.6).argmin()); FA,FB=FJ-7,FJ+6; ya,yb=creek[FA,2],creek[FB,2]; FH=2.4; pool=yb+.18; lip=pool+FH; assert ya>lip,(ya,lip)
creek[FA:FJ+1,2]=np.linspace(ya,lip,FJ+1-FA); creek[FJ+1:FB+1,2]=np.linspace(pool,yb,FB-FJ); creek[FJ-2:FJ+1,3]*=[.9,.8,.74]; creek[FJ+1:FJ+6,3]*=[1.35,1.55,1.5,1.3,1.12]
ft=creek[FJ+1,:2]-creek[FJ,:2]; ft/=np.hypot(*ft); FP=(creek[FJ,:2]+creek[FJ+1,:2])/2; print('瀑布',FP.round(1),'水面',round(lip,2),'→',round(pool,2),'海拔約',[int(v/K+8) for v in(lip,pool)])
JM=int(np.hypot(creek[:,0]-341,creek[:,1]-222).argmin()); _i=np.arange(len(creek)); bedr=ss(16,11,np.abs(_i-JM)); creek[:,3]*=1+.55*bedr
dc,ic=dist(creek); dr,ir=dist(rill)
# ---- 地點：真實位置，[x,z,平台半徑]；高度取當地平均
def GP(la,lo): x,z=world(la,lo); return round(x,1),round(z,1)
print('GPS 指南宮',GP(24.97986,121.58645),'猴山岳前峰',GP(24.97883,121.59913),'壺穴步道',GP(24.97045,121.59705),'樟湖步道',GP(24.96733,121.57708),'貓空站',GP(24.9683,121.5882))
SP=dict(ferry=(-97,-68,12),market=(-84,-22,20),north=(-142,-72,9),village=(-184,-112,45),luenwei=(-326,-66,34),weir=(-392,62,12),mlake=(-262,-164,34),rent=(64,-97,17),temple=(152,29,19),summit=(376,53,9),zhang=(-22,282,33),maokong=(354,233,11),caonan=(368,301,17),meadow=(-52,-128,32),pavil=(-6,150,8),zoo=(62,-338,28),neiwan=(180,262,13))
sites={}
for k,(cx,cz,r) in SP.items():
    d=np.hypot(X-cx,Z-cz); lv_=float(np.median(h[d<max(r*.8,3)]))
    if k in('ferry','north','market'): lv_=max(2.2,min(lv_,3.4))
    if k=='summit': lv_=float(h[d<14].max())-.3
    if k in('village','luenwei','meadow','weir','zoo'): lv_=max(lv_,2.0)
    sites[k]=(cx,cz,round(lv_,2),r)
print({k:(v[2],round(v[2]/K+float(samp(base,v[0],v[1])))) for k,v in sites.items()})
# 35 公尺一點的資料太平滑：依坡度補上稜線與沖蝕溝的細節
gy,gx=np.gradient(gf(h,2),S/(N-1)); sl0=np.hypot(gx,gy); rid=1-np.abs(noise(5,14,11)-.5)*2; amp=ss(.10,.7,sl0)
h=h+((rid-.78)*2.9+(noise(4,34,5)-.5)*1.5)*amp+(noise(4,30,6)-.5)*.35
# 平原與溪岸
h=np.where(dm<60,np.maximum(h,1.5*ss(12,20,dm)),h)
def pads(h,k1,k2,add):
    for k,(cx,cz,lv,r) in sites.items(): d=np.hypot(X-cx,Z-cz); t=ss(r*k1,r*k2+add,d); h=lv*(1-t)+h*t
    return h
h=pads(h,.92,1.35,5)
rf=(ic>=FA)&(ic<=FJ); tb=(1-ss(9,17,dc))*ss(FA,FA+3,ic); h=np.where(rf,np.maximum(h,(creek[ic,2]+.95)*tb+h*(1-tb)),h)      # 岩階上游墊高成平台
wl=creek[ic,2]; hwc=creek[ic,3]; t=ss(hwc*1.05,hwc*1.6+9,dc); h=np.where(dc<hwc*1.6+9,np.minimum(h,(wl+.7)*(1-t)+np.maximum(h,wl+.9)*t),h)
wr=rill[ir,2]; hwr=rill[ir,3]; t=ss(hwr,hwr+8,dr); h=np.where(dr<hwr+8,np.minimum(h,(wr+.55)*(1-t)+np.maximum(h,wr+.7)*t),h)
h=h.astype(np.float32); m=np.ones_like(h)*.55; m*=ss(12,40,dm)
for k,(cx,cz,lv,r) in sites.items(): m*=ss(r*.8,r*1.4+3,np.hypot(X-cx,Z-cz)).astype(np.float32)
m=np.ascontiguousarray(m,dtype=np.float32); h=np.ascontiguousarray(h)
if not os.path.exists('/tmp/erode.so') : os.system('gcc -O3 -march=native -shared -fPIC erode.c -o /tmp/erode.so -lm')
L=ctypes.CDLL('/tmp/erode.so'); L.erode(h.ctypes.data_as(ctypes.c_void_p),m.ctypes.data_as(ctypes.c_void_p),N,55000); h=gf(h,1.05)
# ---- 山徑：在真實坡度上找最省力的路（Tobler 步行函數），古道本來就是這樣走出來的
cs=3.; n=int(S/cs)+1; gax=np.linspace(-S/2,S/2,n); GX,GZ=np.meshgrid(gax,gax); hg=samp(gf(h,1.2),GX,GZ); dmg,_=dist(main,GX,GZ); dcg,icg=dist(creek,GX,GZ); drg,_=dist(rill,GX,GZ)
wet=np.where(dmg<14,400.,0)+np.where(dcg<creek[icg,3]+1.5,14.,0)+np.where(drg<3.2,7.,0)
NB=[(a,b) for a in range(-3,4) for b in range(-3,4) if (a,b)!=(0,0) and np.gcd(abs(a),abs(b))==1]
used=np.zeros((n,n))
def way(*P):
    out=[]
    for a,b in zip(P[:-1],P[1:]):
        s=tuple(int(round((v+S/2)/cs)) for v in(a[1],a[0])); e=tuple(int(round((v+S/2)/cs)) for v in(b[1],b[0])); G={s:0.}; F={}; Q=[(0.,s)]; done=set()
        while Q:
            _,u=heapq.heappop(Q)
            if u in done: continue
            done.add(u)
            if u==e: break
            for i,j_ in NB:
                v=(u[0]+i,u[1]+j_)
                if not(2<=v[0]<n-2 and 2<=v[1]<n-2) or v in done: continue
                l=np.hypot(i,j_)*cs; g=abs(hg[v]-hg[u])/l; mi=(u[0]+i//2,u[1]+j_//2); c=G[u]+l*(np.exp(4.2*g)+wet[v]+.5*wet[mi])*(1-.35*used[v])
                if c<G.get(v,1e18): G[v]=c; F[v]=u; heapq.heappush(Q,(c+np.hypot(v[0]-e[0],v[1]-e[1])*cs*.62,v))
        p=[e]
        while p[-1]!=s: p.append(F[p[-1]])
        out+=[(q_[1]*cs-S/2,q_[0]*cs-S/2) for q_ in p[::-1]][(1 if out else 0):]
    for x,z in out: used[max(0,int((z+S/2)/cs)-1):int((z+S/2)/cs)+2,max(0,int((x+S/2)/cs)-1):int((x+S/2)/cs)+2]=1
    out=np.array(out); out[0]=P[0]; out[-1]=P[-1]; p=spl(out,1.); p=np.c_[gf(p[:,0],4,mode='nearest'),gf(p[:,1],4,mode='nearest')]; p[0]=P[0]; p[-1]=P[-1]; return spl(p[np.unique(np.r_[np.arange(0,len(p)-3,4),len(p)-1])],2.)
c2=lambda k:sites[k][:2]; gps=lambda la,lo:world(la,lo)
PP=dict(
 temple=way(c2('ferry'),(-70,-112),(-8,-112),(44,-92),c2('rent'),(100,-48),(136,29)),
 tea=way(c2('ferry'),c2('market'),c2('pavil'),(-20,215),c2('zhang')),
 summit=way((136,29),(150,46),gps(24.97893,121.58955),gps(24.97898,121.59097),gps(24.97748,121.59530),gps(24.97805,121.59745),c2('summit')),     # 指南宮後山→猴山岳，依登山紀錄座標
 mao=way(c2('rent'),(46,-20),(92,84),(196,108),(300,186),c2('maokong'),c2('caonan')),
 ridge=way(c2('caonan'),(262,262),c2('neiwan'),(86,262),c2('zhang')),
 north=way(c2('north'),c2('village'),(-252,-96),c2('luenwei'),(-314,-46),(-340,-14),(-372,18),c2('weir')),
 lake=way(c2('village'),(-200,-131),(-206,-150),(-236,-157)),
 zoo=way(c2('meadow'),(-88,-190),(-90,-250),(-46,-300),c2('zoo')))
allp=[]
for k,p in PP.items(): hh=samp(h,p[:,0],p[:,1]); allp.append(np.c_[p,gf(hh,6,mode='nearest')]); g=np.abs(np.diff(allp[-1][:,2]))/2; print('路',k,len(p)*2,'最陡',g.max().round(2))
AP=np.concatenate(allp); dp,ip=dist(AP); t=ss(1.8,8,dp); nearw=np.minimum(ss(12,20,dm),np.minimum(ss(1.0,1.35,dc/hwc),ss(1.0,1.45,dr/hwr))); t=1-(1-t)*nearw; h=AP[ip,2]*(1-t)+h*t; h=pads(h,.80,1.05,3)
# ---- 水田：溪北平原，阡陌順著平地
PF=[(-232,-52,34,22),(-268,-118,24,15),(-372,-28,22,24),(-398,-92,20,18),(-216,-178,22,12),(-20,-160,20,13),(-332,-116,0,0)]; PF=[f for f in PF if f[2]>0]
def pmask(x,z): return np.maximum.reduce([1-ss(.85,1.0,((x-cx)/rx)**4+((z-cz)/rz)**4) for cx,cz,rx,rz in PF])
pm=pmask(X,Z)*ss(5,9,dp)*ss(20,26,dm)*ss(8,13,dc)
for k,(cx,cz,lv,r) in sites.items(): pm=pm*ss(r*.95,r*1.1+2,np.hypot(X-cx,Z-cz))
for cx,cz,rx,rz in PF: d=((X-cx)/rx)**4+((Z-cz)/rz)**4; w_=pm*(d<1.3); h=h*(1-w_)+max(1.9,float(np.median(h[d<.8])))*w_
bund=lambda x,z:np.maximum(1-ss(.0,.09,np.abs(((x+z*.12)/13)%1-.5)),1-ss(.0,.09,np.abs(((z-x*.1)/10)%1-.5))); h+=pm*bund(X,Z)*.35
# 馬明潭
LK=(sites['mlake'][0],sites['mlake'][1],23.,16.,sites['mlake'][2]-.55); el=lambda x,z:np.hypot((x-LK[0])/LK[2],(z-LK[1])/LK[3]); dl=el(X,Z); lk=ss(1.12,.82,dl); h=h*(1-lk)+(LK[4]-2.0)*lk
def carve(h,d,wlv,hw,depth): bed=wlv-depth*(1-np.clip(d/hw,0,1)**2)+np.clip(d/hw-1,0,9)*.9*np.maximum(1,hw/10); t=ss(1.0,1.9,d/hw); return np.where(d<hw*1.9,np.minimum(h,bed*(1-t)+h*t),h)
bk=noise(3,58,31)-.5; bk2=noise(2,120,32)-.5                 # 岸線自然曲折；支流入匯處漸寬成喇叭口
s_=np.r_[0,np.cumsum(np.hypot(*np.diff(creek[:,:2],axis=0).T))]; mouth=ss(30,8,(s_[-1]-s_))[ic]; hwm=hwc*(1+1.25*mouth*ss(0,1,mouth))
h=carve(h,np.maximum(0,dm+bk*5.5*ss(3,10,dm)*ss(3,12,dp)),main[im,2],main[im,3],2.5); h=carve(h,np.maximum(0,dc+bk2*1.6*ss(.8,3,dc)*ss(3,10,dp)),wl,hwm,1.0-.52*bedr[ic])      # 壺穴一帶是寬而淺的岩床
h=carve(h,dr,wr,hwr,.45); h=h.astype(np.float32)
jm=np.hypot(creek[:,0]-341,creek[:,1]-222).argmin()
lz_=(X-FP[0])*ft[0]+(Z-FP[1])*ft[1]; lx_=-(X-FP[0])*ft[1]+(Z-FP[1])*ft[0]; t=ss(6.6,4.6,np.hypot(lx_*.92,lz_-1.6))*ss(-.9,.2,lz_); h=np.where(t>0,np.minimum(h,(pool-.65)*t+h*(1-t)),h)      # 岩階前面騰出來
px=creek[FJ+2]; h-=1.0*np.exp(-((X-px[0])**2+(Z-px[1])**2)/5.)      # 瀑布下的深潭
# 山徑過溪的兩岸削成緩坡，走得上去也走得下來
for k,p in PP.items():
    q=np.asarray(p,float)[:,:2]; s_=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; u=np.arange(0,s_[-1],.8); q=np.c_[np.interp(u,s_,q[:,0]),np.interp(u,s_,q[:,1])]; z0=samp(h,q[:,0],q[:,1]); z1=z0.copy()
    for i in range(1,len(z1)): z1[i]=min(z1[i],z1[i-1]+.42*.8)
    for i in range(len(z1)-2,-1,-1): z1[i]=min(z1[i],z1[i+1]+.42*.8)
    m=z0-z1>.03
    if m.any():
        dq,iq=dist(q); w_=1-ss(1.7,5.5,dq); need=(z0-z1)[iq]>.03; h=np.where(need&(dq<5.5),np.minimum(h,z1[iq]*w_+h*(1-w_)),h).astype(np.float32); print('削坡',k,int(m.sum()),'點 最多',round(float((z0-z1).max()),2))
np.save('/tmp/h.npy',h)
# ---- 地表色
M=2048; a2=np.linspace(-S/2,S/2,M); x2,z2=np.meshgrid(a2,a2); up=lambda a:cv2.resize(a.astype(np.float32),(M,M),interpolation=cv2.INTER_CUBIC)
H=up(h); gy,gx=np.gradient(H,S/M); slope=np.hypot(gx,gy); big=[noise(5,6,21,M),noise(5,18,22,M),noise(3,220,23,M),noise(4,60,24,M)]
c=lambda s:np.array([int(s[i:i+2],16) for i in (1,3,5)],float); mix=lambda A,B,t:A*(1-t[...,None])+B*t[...,None]
col=mix(c('#7f985c')[None,None],c('#8fa65c'),ss(.38,.62,big[0])); col=mix(col,c('#a4ac66'),ss(.52,.72,big[1])*.6)
dM,dC,dR=up(dm),up(dc),up(dr); HC=up(hwc); HR=up(hwr); dP=up(dist(AP,x2[::2,::2],z2[::2,::2])[0]); smk=np.zeros((M,M))
for k,(cx,cz,lv,r) in sites.items(): smk=np.maximum(smk,1-ss(r*.9,r*1.35,np.hypot(x2-cx,z2-cz)))
hill=ss(3.5,9,H-0*H); forest=hill*ss(.38,.54,big[0]*.35+big[1]*.45+.2*ss(.1,.6,slope)+.07)*(1-smk)*ss(4,11,dP)*ss(1.2,3.2,dC/HC); forest=np.maximum(forest,ss(.35,.7,slope)*hill*.85*(1-smk)*ss(4,10,dP))
col=mix(col,c('#5e7a4c'),forest*.85); col=mix(col,c('#7f8068'),ss(1.15,1.7,slope+(big[2]-.5)*.5)*.85)
col=mix(col,c('#b5a986'),1-ss(1.0,1.45,dM/11.5+(big[3]-.5)*.5)); col=mix(col,c('#a39d86'),1-ss(1.05,1.9,dC/HC+(big[3]-.5)*1.2)); col=mix(col,c('#a39d86'),1-ss(1.05,2.0,dR/HR+(big[3]-.5)*1.4))
pd=up(pm); bd=bund(x2,z2); col=mix(col,mix(c('#8caa5e')[None,None],c('#acb86c'),ss(.4,.6,big[1])),pd); col=mix(col,c('#a58f5f'),pd*ss(.3,.8,bd)*.8)
bare=np.zeros((M,M))
for k,r in dict(market=15,village=30,luenwei=16,temple=13,rent=13,ferry=8,north=8,zhang=13,caonan=9,summit=4,pavil=5,neiwan=9,zoo=8,weir=5).items(): cx,cz=sites[k][:2]; bare=np.maximum(bare,(1-ss(r*.6,r*1.15,np.hypot(x2-cx,z2-cz)+(big[3]-.5)*r*1.4))*.8)
pth=1-ss(1.1,2.4,dP+(big[2]-.5)*2.4+(big[3]-.5)*1.4); bare=np.maximum(bare,pth)*ss(.95,1.2,dM/11.5); col=mix(col,mix(c('#a9967a')[None,None],c('#c4b496'),ss(.35,.65,big[3])),bare)
fld=lambda cx,cz,rx,rz:1-ss(.8,1.05,((x2-cx)/rx)**4+((z2-cz)/rz)**4)
teaF=[(-70,262,24,20),(18,300,22,18),(-34,232,20,12),(206,284,20,14),(150,240,20,16),(330,300,15,12),(270,250,18,12)]; indF=[(24,262,16,15),(-66,302,18,12)]      # 樟湖先種菁，開港後改茶
flat=1-ss(.55,.85,cv2.GaussianBlur(slope.astype(np.float32),(0,0),5)); tea=np.maximum.reduce([fld(*f) for f in teaF])*flat; ind=np.maximum.reduce([fld(*f) for f in indF])*flat; col=mix(col,c('#a98a5d'),np.maximum(tea,ind)*.75*(1-bare)); el2=el(x2,z2)
grass=(1-bare)*(1-ss(.95,1.3,slope))*ss(1.1,1.4,dM/11.5)*ss(1.15,1.8,dC/HC)*ss(1.2,2.,dR/HR)*(1-np.maximum(tea,ind)*.85)*(1-forest*.42)*ss(1.02,1.2,el2)
br=(big[2]-.5)*26+(big[3]-.5)*24; col=cv2.blur((col+br[...,None]*np.array([1,1,.7])).astype(np.float32),(3,3)); occ=np.clip((gf(H,14)-H)*.05,-.12,.22)+np.clip((gf(H,4)-H)*.09,-.1,.2); col*=(1-occ)[...,None]
# ---- 樹
hs=lambda x,z:samp(h,x,z); mm=lambda a,x,z:a[np.clip(((np.asarray(z)+S/2)/S*(M-1)).astype(int),0,M-1),np.clip(((np.asarray(x)+S/2)/S*(M-1)).astype(int),0,M-1)]
cand=rng.uniform(-436,436,(70000,2)); kp=[];grid={}; pk=lambda a:np.array(mm(a,cand[:,0],cand[:,1])); fo,wm,pa=pk(forest),pk(dM),pk(dP); wet=pk(dC/HC); wr_=pk(dR/HR); ba=pk(np.maximum(bare,pd)); fl=pk(np.maximum(tea,ind)); sl=pk(slope); lkk=pk(el2); nz=rng.random(len(cand)); hh_=pk(H)
for i,(x,z) in enumerate(cand):
    p=fo[i]*.90+.016
    if wm[i]<15.5 or wet[i]<1.7 or wr_[i]<2 or pa[i]<3.6 or ba[i]>.12 or fl[i]>.1 or sl[i]>1.45 or nz[i]>p or lkk[i]<1.25: continue
    if any(np.hypot(x-s[0],z-s[1])<s[3]*1.0 for k,s in sites.items() if k!='meadow'): continue
    R=6.6 if fo[i]>.5 else 10; g=(int(x//11),int(z//11))
    if any(np.hypot(x-q[0],z-q[1])<R for a in(-1,0,1) for b in(-1,0,1) for q in grid.get((g[0]+a,g[1]+b),())): continue
    dz=np.hypot(x-sites['zhang'][0],z-sites['zhang'][1]); u=rng.random()
    if wet[i]<5 and u<.4 and hh_[i]<60: k=3
    elif dz<120: k=0 if u<.75 else 1            # 樟湖：樟樹密集
    elif (np.hypot(x-sites['village'][0],z-sites['village'][1])<85 or np.hypot(x-sites['luenwei'][0],z-sites['luenwei'][1])<72 or wm[i]<34) and u<.7: k=2   # 莊頭與溪邊的刺竹
    else: k=0 if u<.35 else 1 if u<.8 else 2 if u<.9 else 3
    s=rng.uniform(.8,1.3); grid.setdefault(g,[]).append((x,z)); kp.append((round(x,1),round(z,1),k,round(s,2)))
print('trees',len(kp),np.bincount([k[2] for k in kp]))
sh=np.zeros((M,M),np.float32)
for x,z,k,s in kp: cv2.circle(sh,(int((x+3+S/2)/S*M),int((z+1.5+S/2)/S*M)),int([4.6,3.6,3.2,2.6][k]*s/S*M),1.,-1)
sh=cv2.GaussianBlur(sh,(0,0),2.2); col*=(1-sh*.30)[...,None]; col+=sh[...,None]*np.array([-4,0,9]); grass*=(1-sh*.35)
cv2.imwrite('/tmp/color.webp',np.clip(col,0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,80]); mk=np.stack([grass,pd*(1-ss(.3,.7,bd)),forest],-1); mk=cv2.resize(mk.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA); cv2.imwrite('/tmp/mask.png',np.clip(mk*255,0,255).astype(np.uint8)[...,::-1])
hmin,hmax=float(h.min()),float(h.max()); q=((h-hmin)/(hmax-hmin)*65535).astype('<u2')
def rows(F,sp):
    o=[]
    for cx,cz,rx,rz in F:
        for z in np.arange(cz-rz,cz+rz,sp*1.35):
            for x in np.arange(cx-rx,cx+rx,sp*.72):
                if ((x-cx)/rx)**4+((z-cz)/rz)**4<.8 and float(mm(dP,[x],[z])[0])>3 and float(mm(bare,[x],[z])[0])<.3 and float(mm(flat,[x],[z])[0])>.55 and all(np.hypot(x-s_[0],z-s_[1])>s_[3]*.55 for s_ in sites.values()): o.append((round(float(x+rng.uniform(-.1,.1)),1),round(float(z+np.sin(x*.08)*1.5),1)))
    return o
# ---- 遠景：地圖外 15 公里內的真實山稜（二格山、筆架、南港山系），越遠越疏
seg,ring=224,34; far=[]
hb=lambda x,z:samp(h,np.clip(x,-449,449),np.clip(z,-449,449))
for j in range(ring+1):
    row=[]
    for i in range(seg+1):
        t=i/seg*4; sd=min(3,int(t)); f=(t-sd)*2-1; ex,ez=[(f,-1),(1,f),(-f,1),(-1,-f)][sd]
        if i==seg: ex,ez=-1,-1
        k=j/ring; r=450+k**1.75*2300; cr=np.hypot(ex,ez); s_=450+(r-450)/((1-k)+cr*k); row.append((ex*s_,ez*s_))
    far.append(row)
far=np.array(far); fx,fz=far[...,0],far[...,1]; fe=elev(fx,fz)*K-10*K; fd=cKDTree(main[:,:2]).query(np.c_[fx.ravel(),fz.ravel()])[0].reshape(fx.shape); bl=ss(0,.10,np.arange(ring+1)/ring)[:,None]; fh=hb(fx,fz).reshape(fx.shape)*(1-bl)+fe*bl
W=dict(size=S,n=N,hmin=hmin,hmax=hmax,scale=K,trees=[v for k in kp for v in k],sites={k:[float(q_) for q_ in v] for k,v in sites.items()},
 main=np.round(main[::3],2).tolist(),creek=np.round(creek,2).tolist(),rill=np.round(rill,2).tolist(),paths={k:np.round(np.r_[p[:-1:4],p[-1:]],1).tolist() for k,p in PP.items()},pond=[round(float(v),2) for v in LK],rockbed=[JM-15,JM+15],fall=[round(float(v),3) for v in (*FP,lip,pool,*ft,creek[FJ,3])]+[FJ],
 tea=rows(teaF,1.9),indigo=rows(indF,1.7),far=dict(ring=ring,seg=seg,h=np.round(fh,1).ravel().tolist()))
print('tea',len(W['tea']),len(W['indigo']),'高度',hmin,hmax,'far',fh.min(),fh.max())
b=lambda p:base64.b64encode(open(p,'rb').read()).decode()
open('../assets/terrain.js','w').write('// 由 terrain.py 產生：真實高程（內政部 20 公尺 DTM）為底的高度圖、地表、植被分布\nexport const WORLD='+json.dumps(W,separators=(',',':'))+';\nexport const HEIGHT="'+base64.b64encode(enc(q.ravel())).decode()+'";\nexport const COLOR="data:image/webp;base64,'+b('/tmp/color.webp')+'";\nexport const MASK="data:image/png;base64,'+b('/tmp/mask.png')+'";\n')
lz=np.clip(.62+(-gx*.6-gy*.35),.35,1.25)[...,None]; pv=np.clip(col*lz,0,255).astype(np.uint8); wt=(dM<12)|(dC<HC)|(dR<HR)|(el2<1); pv[wt]=(110,160,165); pv=cv2.resize(pv,(1400,1400),interpolation=cv2.INTER_AREA)[...,::-1].copy()
for k,s_ in sites.items(): p_=(int((s_[0]+450)/900*1400),int((s_[1]+450)/900*1400)); cv2.circle(pv,p_,4,(40,40,220),-1); cv2.putText(pv,k,(p_[0]+6,p_[1]),0,.5,(0,0,0),3); cv2.putText(pv,k,(p_[0]+6,p_[1]),0,.5,(255,255,255),1)
cv2.imwrite('/tmp/pv.jpg',pv); print('MB',round(os.path.getsize('../assets/terrain.js')/1e6,2))
