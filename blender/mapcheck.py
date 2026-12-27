# 對照圖：左為內政部高程算出的真實地形，右為遊戲地形；同一範圍、同一比例。輸出 docs/地形對照.jpg
import numpy as np,cv2,json,re,base64
from PIL import Image,ImageDraw,ImageFont
from geo import *
n=1000; ax=np.linspace(-450,450,n); X,Z=np.meshgrid(ax,ax); E=elev(X,Z)
t=open('../assets/terrain.js').read(); W=json.loads(re.search(r'WORLD=(\{.*?\});\n',t,re.S)[1]); z=np.frombuffer(base64.b64decode(re.search(r'HEIGHT="([^"]+)"',t)[1]),np.uint8); N_=W['n']**2; z=z[:N_].astype(np.int64)<<8|z[N_:]; q=(np.cumsum((z>>1)^-(z&1))&65535).reshape(W['n'],W['n']); h=cv2.resize((W['hmin']+q/65535*(W['hmax']-W['hmin'])).astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC)
def shade(a,s): gy,gx=np.gradient(a,900/(n-1)*s); k=np.sqrt(1+gx**2+gy**2); return np.clip((.75+gx*.55+gy*.55)/k,.25,1.35)
ramp=np.array([[150,170,120],[128,158,100],[108,146,96],[150,150,100],[178,160,120],[214,206,190]],float); f=lambda m:np.stack([np.interp(m,[0,30,120,260,420,560],ramp[:,i]) for i in range(3)],-1)
L=f(E)*shade(E,1/K)[...,None]; R=f(h/K+10)*shade(h,1)[...,None]
def riv(img,P,col,wd): pts=((np.array(P)[:,:2]+450)/900*n).round().astype(np.int32); cv2.polylines(img,[pts],False,col,wd,cv2.LINE_AA)
L=np.ascontiguousarray(np.clip(L,0,255).astype(np.uint8)); R=np.ascontiguousarray(np.clip(R,0,255).astype(np.uint8)); 
el=((X-W['pond'][0])/W['pond'][2])**2+((Z-W['pond'][1])/W['pond'][3])**2<1; R[el]=(104,150,168)
for x,z,_,w in W['main']: cv2.circle(R,(int((x+450)/900*n),int((z+450)/900*n)),int(w/900*n),(104,150,168),-1,cv2.LINE_AA)
riv(R,W['creek'],(104,150,168),4); riv(R,W['rill'],(104,150,168),3)
for k,p in W['paths'].items(): riv(R,p,(196,120,70),2)
F=lambda s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',s,index=3); im=Image.new('RGB',(2*n+60,n+150),(243,234,214)); im.paste(Image.fromarray(L),(20,90)); im.paste(Image.fromarray(R),(n+40,90)); d=ImageDraw.Draw(im)
d.text((22,22),'真實地形（內政部 20 公尺 DTM）',(38,34,29),F(34)); d.text((n+42,22),'遊戲地形（1:5.56，高度不誇大）',(38,34,29),F(34))
def pt(ox,x,z,s,c=(168,55,42),dx=9,dy=-26): px,py=ox+(x+450)/900*n,90+(z+450)/900*n; d.ellipse((px-5,py-5,px+5,py+5),fill=c,outline=(255,255,255)); d.text((px+dx,py+dy),s,(255,255,255),F(20),stroke_width=3,stroke_fill=(38,34,29))
for s,la,lo in(('指南宮 227m',24.97986,121.58645),('纜車站 267m',24.97893,121.58955),('猴山岳前峰 509m',24.97883,121.59913),('壺穴步道',24.97045,121.59705),('樟湖步道',24.96733,121.57708),('貓空站 301m',24.9683,121.5882)): x,z=world(la,lo); pt(20,x,z,s,(45,80,120),*((-165,-28) if '前峰' in s else (9,6) if '纜車' in s else (-140,-10) if '指南宮' in s else (9,-26)))
N=dict(ferry='渡船頭',market='炮仔林',village='木柵',luenwei='下崙尾',weir='霧裡薛圳',mlake='馬明潭',rent='番仔公館',temple='指南宮',summit='猴山岳',zhang='樟湖',maokong='貓空',caonan='草湳',zoo='頭廷溪',pavil='茶亭',neiwan='內彎',meadow='政大現址')
for k,v in N.items(): pt(n+40,*W['sites'][k][:2],v,dx=9,dy=-26 if k not in('market','maokong','ferry') else (4 if k!='ferry' else -4))
for ox in(20,n+40): u=1000*K/900*n; d.line((ox+24,n+70,ox+24+u,n+70),(255,255,255),6); d.text((ox+24,n+36),'1 公里',(255,255,255),F(20),stroke_width=3,stroke_fill=(38,34,29))
d.text((22,n+104),'座標為登山 GPS 紀錄與公開座標；河道以高程資料描出，政大校園一段恢復成 1970 年代截彎取直以前的彎曲河道。上北右東。',(38,34,29),F(22)); im.save('../docs/地形對照.jpg',quality=88)
