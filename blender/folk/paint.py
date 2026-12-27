# 手繪感貼圖：在 UV 上直接畫布料、滾邊、繡紋、衣褶明暗、頭髮筆觸和五官
import numpy as np, math, cairo, cv2
from scipy.ndimage import gaussian_filter
from geo import *
from folk import R,SW,VH,TH0,tfold,pfold,ray
SZ=1024
h2=lambda h:A([int(h[i:i+2],16)/255 for i in(1,3,5)])
mix=lambda a,b,t:a+(b-a)*(t[...,None] if np.ndim(t)>1 else t)
_r=np.random.default_rng(8)
def pnoise(h,w,sy,sx,seed=0): r=np.random.default_rng(seed); n=gaussian_filter(r.standard_normal((h,w)),(sy,sx),mode='wrap'); return n/n.std()
def shift(c,dh=0.,ds=1.,dv=1.): x=cv2.cvtColor(np.float32([[c]]),cv2.COLOR_RGB2HSV)[0,0]; x[0]=(x[0]+dh)%360; x[1]=np.clip(x[1]*ds,0,1); x[2]=np.clip(x[2]*dv,0,1); return cv2.cvtColor(np.float32([[x]]),cv2.COLOR_HSV2RGB)[0,0].astype(float)
class Sheet:
    def __init__(s): s.im=np.zeros((SZ,SZ,3)); s.im[:]=.5
    def grid(s,rect,pad=5): x0,y0,x1,y1=rect; X,Y=np.meshgrid(np.arange(x0-pad,x1+pad),np.arange(y0-pad,y1+pad)); return (X+.5-x0)/(x1-x0),(Y+.5-y0)/(y1-y0)
    def put(s,rect,c,pad=5): x0,y0,x1,y1=rect; a,b,p,q=max(0,y0-pad),min(SZ,y1+pad),max(0,x0-pad),min(SZ,x1+pad); s.im[a:b,p:q]=np.clip(c,0,1)[a-(y0-pad):c.shape[0]-(y1+pad-b),p-(x0-pad):c.shape[1]-(x1+pad-q)]
def layer(shape,rect,mx,my,draw,pad=5,blur=0,ss_=2):
    """在公尺座標上用 cairo 畫一層，回傳預乘 alpha 的 RGBA；左右會接起來"""
    x0,y0,x1,y1=rect; h,w=shape; sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w*ss_,h*ss_)
    for k in(-1,0,1): c=cairo.Context(sf); c.scale(ss_,ss_); c.translate(pad+k*(x1-x0),pad); c.scale((x1-x0)/mx,(y1-y0)/my); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); draw(c)
    b=np.ndarray((h*ss_,w*ss_,4),np.uint8,sf.get_data()).astype(np.float32)/255; b=cv2.resize(b,(w,h),interpolation=cv2.INTER_AREA)
    if blur: b=cv2.GaussianBlur(b,(0,0),blur)
    return b[...,[2,1,0,3]].astype(float)
over=lambda im,l,k=1.:im*(1-l[...,3:]*k)+l[...,:3]*k
def rgb(c,col,a=1.): c.set_source_rgba(*[float(x) for x in col],a)
def path(c,P,close=False):
    P=A(P,float); Q=spline(P)(np.linspace(0,1,len(P)*8)) if len(P)>2 else P; c.move_to(*Q[0]); [c.line_to(*q) for q in Q[1:]]
    if close: c.close_path()
def cloth(col,shape,seed,weave=1.,vary=1.):
    h,w=shape; n=pnoise(h,w,38,50,seed); m=pnoise(h,w,9,5,seed+1); f=pnoise(h,w,.6,2.2,seed+2)+pnoise(h,w,2.2,.6,seed+3); a,b=shift(col,-6,1.08,.93),shift(col,7,.92,1.06); return mix(a,b,np.clip(.5+.22*n*vary+.07*m,0,1))*(1+.014*weave*f+.012*m)[...,None]
def foldshade(im,f,amp=1.,sg=(9,9)):
    d=(f-gaussian_filter(f,sg,mode='wrap'))/.004; lo=np.clip(-d,0,1.6); hi=np.clip(d,0,1.4); dk=im*A([.70,.68,.80]); return mix(mix(im,dk,np.clip(lo*.62*amp,0,.85)),np.clip(im*1.16+.02,0,1),np.clip(hi*.38*amp,0,.7))
# ---- 花紋
def motif(c,k,x,y,r,col,a=1.,fg=None):
    rgb(c,col,a); c.save(); c.translate(x,y)
    if k=='flower':
        for i in range(5): t=i*2*math.pi/5-math.pi/2; c.arc(math.cos(t)*r*.55,math.sin(t)*r*.55,r*.42,0,7); c.fill()
        rgb(c,fg if fg is not None else col*.6,a); c.arc(0,0,r*.27,0,7); c.fill()
    if k=='cloud':
        c.set_line_width(r*.24)
        for s in(1,-1): c.new_path(); [c.line_to(s*r*(.50+.42*math.cos(t)*(1-.10*t)),r*(.18-.42*math.sin(t)*(1-.10*t))) for t in np.linspace(math.pi,-math.pi*.95,18)]; c.stroke()
        c.new_path(); [c.line_to(r*.46*math.cos(t),-r*.30-r*.44*math.sin(t)) for t in np.linspace(math.pi*1.02,-.06,14)]; c.stroke()
    if k=='dia': c.move_to(0,-r);c.line_to(r*.72,0);c.line_to(0,r);c.line_to(-r*.72,0);c.close_path();c.fill(); rgb(c,fg if fg is not None else col*.6,a); c.move_to(0,-r*.42);c.line_to(r*.3,0);c.line_to(0,r*.42);c.line_to(-r*.3,0);c.close_path();c.fill()
    if k=='dot': c.arc(0,0,r,0,7); c.fill()
    if k=='fret': c.set_line_width(r*.24); c.set_line_cap(cairo.LINE_CAP_SQUARE); c.set_line_join(cairo.LINE_JOIN_MITER); q=r*.86; c.move_to(-q,q);c.line_to(-q,-q);c.line_to(q,-q);c.line_to(q,q*.45);c.line_to(-q*.30,q*.45);c.line_to(-q*.30,-q*.28);c.line_to(q*.35,-q*.28); c.stroke()
    if k=='zig': c.set_line_width(r*.34); c.move_to(-r,r*.6);c.line_to(0,-r*.6);c.line_to(r,r*.6); c.stroke()
    if k=='wave':
        c.set_line_width(r*.22)
        for q in(1.,.62,.25): c.new_path(); c.arc(0,r*.55,r*q,math.pi,0); c.stroke()
    c.restore()
def along(P,step):
    Q=spline(A(P,float))(np.linspace(0,1,400)); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; n=max(1,int(s[-1]/step)); return [(A([np.interp((i+.5)/n*s[-1],s,Q[:,k]) for k in(0,1)])) for i in range(n)]
def band(c,P,w,b,col2,shadow=True):
    """滾邊：b=dict(col,line,pat,pc)"""
    c.set_line_cap(cairo.LINE_CAP_BUTT); path(c,P); rgb(c,b['line']); c.set_line_width(w*1.34); c.stroke(); path(c,P); rgb(c,b['col']); c.set_line_width(w); c.stroke()
    if b.get('pat'):
        for x,y in along(P,w*b.get('step',1.15)): motif(c,b['pat'],x,y,w*.34,b['pc'],1.,b.get('pf'))
    if b.get('hi',True): path(c,P); rgb(c,A([1,1,1.]),.10); c.set_line_width(w*.35); c.stroke()
def garment(S,rect,G,c,o,seed,pl):
    """o: 顏色、開襟方式、花邊"""
    U,V=S.grid(rect); sh=U.shape; th=2*np.pi*(U-.5)+TH0; Vo=np.clip(V,0,VH); z=G.z_of_v(Vo); im=cloth(o['col'],sh,seed,o.get('weave',1.)); C=.80+.10*c['belly']; L=G.L/VH; X=lambda t:((t-TH0)/(2*np.pi)+.5)*C; Yv=lambda z:G.v_of_z(z)*L
    if o.get('fill'):   # 滿地紋
        k,st,rr,cc,al=o['fill']; 
        def dr(x):
            j=0; y=st*.5
            while y<L*VH: [motif(x,k,(i+.5*(j%2))*C/round(C/st),y,rr,cc,al,o.get('fillc')) for i in range(int(round(C/st)))]; y+=st*.86; j+=1
        im=over(im,layer(sh,rect,C,L,dr))
    if o.get('grad') is not None: im=mix(im,im*0+o['grad'],ss(.80,G.hem,z)*o.get('gradk',.7)*(z<.85))
    im=foldshade(im,tfold(c,G,th,z,pl),1.)
    # 大塊明暗：肩亮、腋下與下襬收暗
    im=im*(1+.05*ss(1.12,1.22,z)-.10*ss(.12,0,z-G.hem)-.10*np.exp(-((z-1.03)/.05)**2)*np.exp(-((np.abs(np.sin(th))-1)/.12)**2))[...,None]
    w=o.get('w',.020); b=o['band']; hy=Yv(G.hem); st=o.get('open','dajin')
    if st=='dajin': P=[(X(.02),Yv(1.256)),(X(-.16),Yv(1.240)),(X(-.42),Yv(1.205)),(X(-.76),Yv(1.158)),(X(-1.08),Yv(1.105)),(X(-1.34),Yv(1.045)),(X(-1.47),Yv(.975)),(X(-1.49),Yv(.90))]; P2=[P[-1],(X(-1.50),(P[-1][1]+hy)/2),(X(-1.50),hy)]
    elif st=='duijin': P=[(X(0),Yv(1.256)),(X(0),Yv(1.1)),(X(0),hy)]; P2=None
    else: P=P2=None
    def shd(x):
        rgb(x,A([.06,.04,.10]),.55)
        if P: path(x,[(a+.004,b_+.010) for a,b_ in P]); x.set_line_width(w*1.5); x.stroke()
        x.move_to(-.1,hy-w*o.get('hemk',1.)*1.5); x.line_to(C+.1,hy-w*o.get('hemk',1.)*1.5); x.set_line_width(w*.5); x.stroke()
    im=over(im,layer(sh,rect,C,L,shd,blur=4),.75)
    def dr(x):
        hk=o.get('hemk',1.)
        if hk:
            y=hy-w*hk*.62; Q=[(-.05,y),(C*.5,y),(C+.05,y)]; band(x,Q,w*hk,b,None)
            if o.get('hem2'): b2,k2,g2=o['hem2']; y2=y-w*hk*.5-g2-w*k2*.5; band(x,[(-.05,y2),(C*.5,y2),(C+.05,y2)],w*k2,b2,None)
        if P2: band(x,P2,w,b,None)
        if P:
            if o.get('open2'): b2,k2,g2=o['open2']; band(x,[(a-(0 if st=='duijin' else .30*(w+g2)),q+(w*.5+g2+w*k2*.5)*(1 if st=='dajin' else 0)) for a,q in P],w*k2,b2,None)
            band(x,P,w*(1.6 if st=='duijin' else 1.),b,None)
            if st=='duijin': rgb(x,b['line']*.7); x.set_line_width(.0022); path(x,P); x.stroke()
        # 縫線
        rgb(x,shift(o['col'],0,.8,1.5),.45); x.set_line_width(.0016); x.set_dash([.006,.005]); y=hy-w*max(hk,.6)*1.55-(w*o['hem2'][1]+o['hem2'][2] if o.get('hem2') and hk else 0); x.move_to(-.05,y); x.line_to(C+.05,y); x.stroke()
        if o.get('patch'):
            for t,zz,r,cc in o['patch']: x.set_dash([]); rgb(x,cc); x.rectangle(X(t)-r,Yv(zz)-r,2*r,2*r); x.fill(); rgb(x,cc*1.4,.8); x.set_dash([.006,.004]); x.set_line_width(.002); x.rectangle(X(t)-r*.86,Yv(zz)-r*.86,1.72*r,1.72*r); x.stroke()
        if o.get('emb'):   # 團花
            for t,zz,r,k,cc in o['emb']:
                x.set_dash([]); rgb(x,cc,.95); x.set_line_width(r*.10); x.new_path(); x.arc(X(t),Yv(zz),r,0,7); x.stroke(); [motif(x,'dot',X(t)+math.cos(q)*r*.60,Yv(zz)+math.sin(q)*r*.60,r*.20,cc) for q in np.arange(8)*math.pi/4]; motif(x,'dia',X(t),Yv(zz),r*.40,cc)
    im=over(im,layer(sh,rect,C,L,dr)); inn=o.get('inner',shift(o['col'],0,.8,.62)); im=mix(im,im*0+inn,ss(VH+.012,VH+.022,V)); S.put(rect,im)
def sleeves(S,rect,fn,c,o,seed):
    U,V=S.grid(rect); sh=U.shape; ph=2*np.pi*(U-.5); a=np.clip(V,0,VH)/VH*fn.len; im=cloth(o['col'],sh,seed,o.get('weave',1.)); C=.34; L=fn.len/VH
    if o.get('fill'): k,st,rr,cc,al=o['fill']; n=max(2,round(C/st)); im=over(im,layer(sh,rect,C,L,lambda x:[motif(x,k,(i+.5*(j%2))*C/n,(j+.5)*st*.86,rr,cc,al,o.get('fillc')) for j in range(int(L*VH/st/.86)) for i in range(n)]))
    im=foldshade(im,fn.fold(a,ph),1.); hy=fn.len; w=o.get('w',.02)*o.get('cuffk',1.)
    if w>0:
        im=over(im,layer(sh,rect,C,L,lambda x:(rgb(x,A([.06,.04,.10]),.5),x.set_line_width(w*.6),x.move_to(-.1,hy-w*1.35),x.line_to(C+.1,hy-w*1.35),x.stroke()),blur=3),.7)
        def dr(x):
            y=hy-w*.60; band(x,[(-.05,y),(C*.5,y),(C+.05,y)],w,o['band'],None)
            if o.get('hem2'): b2,k2,g2=o['hem2']; w0=o.get('w',.02); y2=y-w*.5-g2-w0*k2*.5; band(x,[(-.05,y2),(C*.5,y2),(C+.05,y2)],w0*k2,b2,None)
        im=over(im,layer(sh,rect,C,L,dr))
    if o.get('sgrad') is not None: im=mix(im,im*0+o['sgrad'],ss(fn.len-.12,fn.len,a)*.8)
    im=mix(im,im*0+o.get('inner',shift(o['col'],0,.8,.62)),ss(VH+.012,VH+.022,V)); S.put(rect,im)
def legs(S,rect,c,o,seed):
    U,V=S.grid(rect); sh=U.shape; ph=2*np.pi*(U-.5); top=.84 if c['hem']>.4 else min(.55,c['hem']+.25); pz=c['pants']; z=top-(top-pz)*np.clip(V,0,VH)/VH; im=cloth(o['col'],sh,seed); f=pfold(ph,z,pz); im=foldshade(im,f,.9); C=.48; L=(top-pz)/VH
    if o.get('stripe') is not None: im=mix(im,im*0+o['stripe'],(np.cos(U*2*np.pi*16)>.72)*.55)
    w=o.get('w',0)
    if w: hy=top-pz; im=over(im,layer(sh,rect,C,L,lambda x:(band(x,[(-.05,hy-w*.6),(C*.5,hy-w*.6),(C+.05,hy-w*.6)],w,o['band'],None),band(x,[(-.05,hy-w*1.6),(C*.5,hy-w*1.6),(C+.05,hy-w*1.6)],w*.25,o['band'],None))))
    if o.get('knee') is not None: im=over(im,layer(sh,rect,C,L,lambda x:(rgb(x,o['knee']),x.rectangle(C*.5-.035,top-.47,.07,.075),x.fill(),rgb(x,o['knee']*1.4),x.set_line_width(.002),x.set_dash([.006,.004]),x.rectangle(C*.5-.031,top-.466,.062,.067),x.stroke())))
    im=im*(1-.12*ss(pz+.10,pz,z))[...,None]; im=mix(im,im*0+shift(o['col'],0,.8,.6),ss(VH+.012,VH+.022,V)); S.put(rect,im)
def head(S,ch,c,p):
    rect=R['HEAD']; from folk import headsdf; hd=headsdf(c,ch.J); H=ch.J['HC']; k=c['hk']; u=np.linspace(0,1,82);v=np.linspace(0,1,64); U,V=np.meshgrid(u,v); l=2*np.pi*(U-.5); l=l-.42*np.sin(l)*np.cos(l/2)**2; q=.02+(np.pi-.04)*V; P=(ray(hd,H,np.stack([np.sin(l)*np.sin(q),-np.cos(l)*np.sin(q),np.cos(q)],-1))-H)/k; x0,y0,x1,y1=rect; h,w=y1-y0,x1-x0
    Q=cv2.resize(P.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); Q=np.pad(Q,((5,5),(5,5),(0,0)),'edge').astype(float); x,y,z=Q[...,0],Q[...,1],Q[...,2]; ax=np.abs(x); sk=p['skin']; im=np.tile(sk,(*x.shape,1)); fr=ss(-.03,-.07,y); bl=p.get('blush',.5); red=shift(sk,-9,1.45,.97); g=lambda cx,cz,rx,rz:np.exp(-((ax-cx)/rx)**2-((z-cz)/rz)**2)
    im=mix(im,im*0+red,np.clip(g(.047,-.046,.022,.014)*bl*fr+g(0,-.044,.012,.008)*.30*fr*(1+p.get('nosered',0)),0,1)); im=mix(im,im*0+shift(sk,-8,1.35,.80),np.clip(g(0,-.0555,.012,.0045)*.55*fr,0,1)); im=mix(im,im*0+shift(sk,4,.75,1.05),np.clip(np.exp(-(x/.005)**2)*ss(-.040,-.025,z)*ss(.02,-.01,z)*.35*fr+g(0,.045,.04,.02)*.25*fr,0,1))
    im=mix(im,im*0+shift(sk,-8,1.3,.80),ss(-.092,-.125,z)*.45)
    old=p.get('old',0)
    if old:
        dk=im*0+shift(sk,-10,1.35,.74); ln=lambda P_,wd:np.min([np.hypot(ax-a,z-b)/wd for a,b in spline(P_)(np.linspace(0,1,50))],0)
        for P_,wd,a_ in(([(.016,-.043),(.028,-.056),(.035,-.074)],.0016,.75),([(.022,-.030),(.040,-.036),(.058,-.029)],.0012,.45),([(.070,-.004),(.078,-.002),(.084,.002)],.0011,.5),([(.069,-.012),(.077,-.014),(.083,-.014)],.0011,.5),([(0,.062),(.022,.064),(.040,.060)],.0012,.45),([(0,.074),(.018,.076),(.034,.073)],.0011,.35)): im=mix(im,dk,np.exp(-ln(P_,wd)**2)*a_*old*fr)
    if c['hair'] in('queue','coil','shaven') and c['shave']: im=mix(im,im*0+mix(sk,A([.45,.50,.55]),.42),ss(.070,.084,z-.012*np.cos(x*30))*.8)
    if c['hat']=='li': im=mix(im,im*A([.80,.74,.78]),ss(.030,.062,z)*.7)
    S.put(rect,im)
def hair(S,rect,col,seed,hi=None):
    U,V=S.grid(rect); h,w=U.shape; n=pnoise(h,w,40,1.1,seed); m=pnoise(h,w,60,3.2,seed+1); hi=hi if hi is not None else shift(col,0,.80,1.9)+.035; im=np.tile(col,(h,w,1)); im=im*(1+.10*m+.05*n)[...,None]; b=np.exp(-((V-.36-.03*m-.012*n)/.075)**2); im=mix(im,im*0+hi,np.clip(b*(.62+.25*n),0,.8)); im=mix(im,im*0+shift(col,6,1.1,1.45),ss(.62,1.,V)*.55); im=im*(1-.28*ss(.16,0,V))[...,None]; S.put(rect,im)
def swatch(S,n,col,seed=0,kind='flat',c2=None):
    r=SW[n]; U,V=S.grid(r); h,w=U.shape; im=np.tile(col,(h,w,1))
    if kind=='cloth': im=cloth(col,(h,w),seed+31)*(1.05-.16*V)[...,None]
    elif kind=='skin': pass
    elif kind=='wood': im=im*(1+.10*pnoise(h,w,14,.8,seed)-.10*V)[...,None]
    elif kind=='leather': im=cloth(col,(h,w),seed+5,2.)*(1.10-.22*V)[...,None]; im=mix(im,im*0+shift(col,5,.7,1.7),((np.abs(V-.30)<.018)|(np.abs(V-.70)<.018))*(np.sin(U*2*np.pi*22)>-.2)*.75)
    elif kind=='wrap': im=cloth(col,(h,w),seed+7)*(1-.30*np.clip(np.cos((V*9+U)*2*np.pi)-.55,0,1)*2)[...,None]
    elif kind=='two': im=mix(im,im*0+c2,(np.abs(V-.5)>.30)*1.)*(1.05-.12*V)[...,None]
    elif kind=='shoe': im=cloth(col,(h,w),seed+9)*(1+.06*np.cos(U*2*np.pi))[...,None]
    elif kind=='fold2': im=cloth(col,(h,w),seed+3)*(1-.38*np.exp(-((V-.50+.02*np.sin(U*18))/.035)**2)-.22*np.exp(-((V-.24)/.03)**2)+.08*np.exp(-((V-.38)/.08)**2))[...,None]
    elif kind=='pat': im=cloth(col,(h,w),seed+3); im=over(im,layer((h,w),r,1.,1.,lambda x:[motif(x,c2[0],(i+.5)/c2[1],.5,c2[2],c2[3]) for i in range(c2[1])]))
    S.put(r,im)
def hat(S,c,p,seed):
    rect=R['HAT']; U,V=S.grid(rect); sh=U.shape; k=c['hat']
    if k=='li':
        col=p.get('hat',h2('#d9b873')); im=np.tile(col,(*sh,1)); r=np.clip(V,0,1); na=72; nr=17; i=np.floor(U*na); j=np.floor(r*nr); q=((i+2*j)%4<2); fa=np.abs((U*na)%1-.5)*2; fj=np.abs((r*nr)%1-.5)*2; im=im*np.where(q,1.05,.90)[...,None]*(1-.20*fa**6*(r>.25)-.20*fj**8)[...,None]*(1+.05*pnoise(*sh,14,14,seed)+.03*pnoise(*sh,1,3,seed+1))[...,None]; im=mix(im,im*A([.72,.60,.48]),ss(.90,1.,r)*.55+ss(.16,.0,r)*.5); b=p.get('hatband',h2('#a5402f')); im=mix(im,im*0+b,(np.abs(r-.50)<.028)*.95); im=mix(im,im*0+b*.6,(np.abs(np.abs(r-.50)-.030)<.005)*.7)
    elif k=='cap':
        col=p.get('hat',h2('#25232f')); im=cloth(col,sh,seed,.6); d=np.abs(((U*6+.0)%1)-.5)*2; im=mix(im,im*0+shift(col,0,.9,1.7)+.03,np.exp(-((d-.45)/.20)**2)*.35*ss(.02,.4,V)); im=im*(1-.45*np.exp(-((1-d)/.05)**2))[...,None]; b=p.get('hatband',col*.7); im=mix(im,im*0+b,ss(.665,.675,V)); im=mix(im,im*0+shift(b,0,.8,1.5)+.05,(np.abs(V-.675)<.008)*.9)
        if p.get('hatpat'): kk,cc=p['hatpat']; im=over(im,layer(sh,rect,1.,1.,lambda x:[(x.save(),x.translate((i+.5)/14,.79),x.scale(.55,1.),motif(x,kk,0,0,.052,cc),x.restore()) for i in range(14)]))
    elif k=='scarf':
        col=p['hat']; im=cloth(col,sh,seed); fc,fg=p['hatpat']; g=np.random.default_rng(3)
        im=over(im,layer(sh,rect,1.,1.,lambda x:[(x.save(),x.translate((i+.5*(j%2))/9,(j+.6)*.135),x.scale(.72,1.+.0*j),motif(x,'flower' if (i+j)%3 else 'dot',0,0,.040 if (i+j)%3 else .014,fc,1.,fg),x.restore()) for j in range(7) for i in range(9)])); im=im*(1-.25*np.clip(np.cos(U*2*np.pi*7+V*6)-.4,0,1))[...,None]
    elif k=='turban': col=p['hat']; fw=np.cos(V*2*np.pi*3+np.sin(U*2*np.pi*3)*1.3+U*2*np.pi); im=cloth(shift(col,0,.9,1.25),sh,seed)*(1+.34*np.clip(fw,-1,1)**3+.12*np.cos(U*2*np.pi*11+V*9))[...,None]+.018*ss(.55,1.,fw)[...,None]
    elif k=='wrap': col=p['hat']; im=cloth(col,sh,seed); st=p.get('hatpat'); im=mix(im,im*0+st,(np.cos(U*2*np.pi*22+V*2*np.pi)>.55)*.85) if st is not None else im
    elif k=='tao': col=p['hat']; im=cloth(col,sh,seed); b=p['hatband']; im=mix(im,im*0+b,ss(.60,.61,V)); im=mix(im,im*0+shift(b,0,.7,1.4),(np.abs(V-.61)<.010)*1.)
    else: im=np.tile(A([.5,.5,.5]),(*sh,1))
    S.put(rect,im)
# ---- 五官：1024x640；上半四格眼（睜、半、閉、笑），下半四格嘴（抿、小開、大開、圓）
def facesheet(c,p):
    W,Hh=1024,640; e={**dict(w=.0245,h=.0205,cx=.0425,tilt=.10,iris=h2('#6b4226'),ir=.0152,lash=1.,hood=0.,white=h2('#fbf6ee')),**p.get('eye',{})}; hc=p.get('brow',p['hair']); bw={**dict(w=.0042,arch=.0045,z=.0295,len=.022,tilt=.0),**p.get('browd',{})}; sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W*2,Hh*2); lk=shift(p['hair'] if p['hair'].mean()<.45 else h2('#4a3c36'),0,1.,.72); lk=np.minimum(lk,.24); sk=p['skin']
    x0,x1,zt,zb=-.080,.080,.050,-.030; sc=512/(x1-x0)
    for fi in range(4):
        ox,oy=(fi%2)*512,(fi//2)*256
        for s in(1,-1):
            c_=cairo.Context(sf); c_.scale(2,2); c_.rectangle(ox,oy,512,256); c_.clip(); c_.translate(ox+256,oy); c_.scale(sc,-256/(zt-zb)); c_.translate(0,-zt); cx=e['cx']*s; ez=-.0035; w_,h_=e['w'],e['h']; T=lambda x,z:(cx+s*x*w_/1.,ez+z*h_+e['tilt']*x*h_*.8)
            op=(1.,.45,0.,-1)[fi]; c_.set_line_cap(cairo.LINE_CAP_ROUND); c_.set_line_join(cairo.LINE_JOIN_ROUND); hd=e['hood']
            upz=lambda x,o:(.80-.10*hd)*o*(1-np.abs(x)**2.6)**.75+(-.12+.10*x)*(1-o)*(1) if o<1 else (.80-.10*hd)*(1-np.abs(x-.02*0)**2.6)**.75; loz=lambda x:-.72*(1-np.abs(x)**2.3)**.62
            xs=np.linspace(-1,1,41); up=[T(x,(upz(x,max(op,0))) if op>0 else 0) for x in xs]; lo=[T(x,loz(x)) for x in xs]
            if op>0:
                c_.save(); c_.move_to(*up[0]); [c_.line_to(*q) for q in up]; [c_.line_to(*q) for q in lo[::-1]]; c_.close_path(); c_.clip_preserve(); rgb(c_,e['white']); c_.fill()
                ix,iz=T(-.06,.0); ir=e['ir']; irz=min(ir*1.26,h_*.98); I=e['iris']; c_.save(); c_.translate(ix,iz); c_.scale(ir,irz)
                g=cairo.LinearGradient(0,1,0,-1); g.add_color_stop_rgb(0,*np.clip(I*.26,0,1)); g.add_color_stop_rgb(.45,*np.clip(I*.66,0,1)); g.add_color_stop_rgb(1,*np.clip(shift(I,6,1.05,1.45),0,1)); c_.arc(0,0,1,0,7); c_.set_source(g); c_.fill()
                rgb(c_,shift(I,10,.95,1.9),.45); c_.save(); c_.translate(0,-.50); c_.scale(.62,.34); c_.arc(0,0,1,0,7); c_.restore(); c_.fill()
                rgb(c_,I*.16); c_.save(); c_.scale(.47,.50); c_.arc(0,.06,1,0,7); c_.restore(); c_.fill(); rgb(c_,I*.20); c_.set_line_width(.15); c_.arc(0,0,.93,0,7); c_.stroke(); c_.restore()
                # 上眼瞼投影
                rgb(c_,A([.32,.24,.34]),.34); c_.move_to(*up[0]); [c_.line_to(*q) for q in up]; [c_.line_to(q[0],q[1]-h_*.30) for q in up[::-1]]; c_.close_path(); c_.fill()
                rgb(c_,A([1,1,1.])); c_.save(); c_.translate(ix-.0042,iz+irz*.40); c_.scale(.0037,.0043); c_.arc(0,0,1,0,7); c_.restore(); c_.fill(); rgb(c_,A([1,1,1.]),.80); c_.arc(ix+.0050,iz-irz*.46,.0016,0,7); c_.fill(); c_.restore()
                # 下睫毛
                rgb(c_,mix(lk,sk,.35),.85); c_.set_line_width(.0011); [c_.line_to(*lo[i]) if j else c_.move_to(*lo[i]) for j,i in enumerate(range(15,40))]; c_.stroke()
                # 上睫毛：外粗內細，外眼角帶勾
                th=.0042*e['lash']; top=[(q[0]-s*0,q[1]+th*(.25+.95*ss(-1.,.55,x))) for q,x in zip(up,xs)]; tip=T(1.22,.42 if hd<.5 else .10); rgb(c_,lk); c_.move_to(*up[0]); [c_.line_to(*q) for q in top]; c_.line_to(*tip); [c_.line_to(q[0],q[1]-.0009) for q in up[::-1]]; c_.close_path(); c_.fill()
                rgb(c_,shift(sk,-10,1.5,.60),.70); c_.set_line_width(.0012); [c_.line_to(q[0],q[1]+th+.0040-.0022*hd) if j else c_.move_to(q[0],q[1]+th+.0040-.0022*hd) for j,q in enumerate(up[5:39])]; c_.stroke()
            else:
                sg=-1 if fi==2 else 1; rgb(c_,lk); c_.set_line_width(.0040*e['lash']**.5); K=[T(x,(-.16 if sg<0 else .02)+sg*.42*(1-x*x)) for x in xs]; c_.move_to(*K[2]); [c_.line_to(*q) for q in K[2:39]]; c_.stroke()
                if fi==2: c_.set_line_width(.0022*e['lash']); c_.move_to(*K[36]); c_.line_to(*T(1.18,-.30)); c_.stroke()
                rgb(c_,shift(sk,-10,1.5,.60),.55); c_.set_line_width(.0011); K2=[(q[0],q[1]+.0115) for q in [T(x,.10+.30*(1-x*x)) for x in xs]]; c_.move_to(*K2[8]); [c_.line_to(*q) for q in K2[8:36]]; c_.stroke()
            # 眉
            dz=(0,-.001,-.003,.002)[fi]; n=26; Q=[]; 
            for i in range(n+1): t=i/n; Q.append((cx+s*(-.95+1.95*t)*bw['len'],bw['z']+dz+bw['arch']*math.sin(math.pi*min(1,t*.92+.05))+bw['tilt']*(t-.4),bw['w']*(math.sin(math.pi*(.13+.84*t)))**.65*(1.12-.45*t)))
            rgb(c_,hc,.95); c_.move_to(Q[0][0],Q[0][1]+Q[0][2]/2); [c_.line_to(a,b+q/2) for a,b,q in Q]; [c_.line_to(a,b-q/2) for a,b,q in Q[::-1]]; c_.close_path(); c_.fill()
    lip=p.get('lip',shift(sk,-12,1.55,.70)); mw=p.get('mw',.0135)
    for mi in range(4):
        ox=mi*256; c_=cairo.Context(sf); c_.scale(2,2); c_.rectangle(ox,512,256,128); c_.clip(); c_.translate(ox+128,512); c_.scale(256/.060,-128/.045); c_.translate(0,.050); z=-.0715; c_.set_line_cap(cairo.LINE_CAP_ROUND)
        if mi==0:
            rgb(c_,lip); c_.set_line_width(.0019); c_.move_to(-mw,z+.0016+p.get('smile',.0008)); c_.curve_to(-mw*.4,z-.0012,mw*.4,z-.0012,mw,z+.0016+p.get('smile',.0008)); c_.stroke(); rgb(c_,shift(sk,-10,1.4,.78),.55); c_.set_line_width(.0016); c_.move_to(-.0042,z-.0072); c_.curve_to(-.002,z-.0082,.002,z-.0082,.0042,z-.0072); c_.stroke()
            if p.get('lipc') is not None: rgb(c_,p['lipc'],.75); c_.move_to(-mw*.62,z); c_.curve_to(-mw*.3,z+.0040,mw*.3,z+.0040,mw*.62,z); c_.curve_to(mw*.3,z-.0062,-mw*.3,z-.0062,-mw*.62,z); c_.fill(); rgb(c_,lip); c_.set_line_width(.0015); c_.move_to(-mw*.9,z+.0012); c_.curve_to(-mw*.4,z-.0010,mw*.4,z-.0010,mw*.9,z+.0012); c_.stroke()
        else:
            a,b=((.0098,.0052),(.0125,.0100),(.0072,.0088))[mi-1]; c_.save(); c_.translate(0,z-.002); c_.move_to(-a,b*.35); c_.curve_to(-a*.5,b*.72,a*.5,b*.72,a,b*.35); c_.curve_to(a*.85,-b*1.15,-a*.85,-b*1.15,-a,b*.35); c_.close_path(); c_.clip_preserve(); rgb(c_,h2('#7d2f2c')); c_.fill(); rgb(c_,h2('#d9776c')); c_.save(); c_.translate(0,-b*.72); c_.scale(a*.62,b*.42); c_.arc(0,0,1,0,7); c_.restore(); c_.fill()
            if mi<3: rgb(c_,A([.98,.96,.92])); c_.rectangle(-a*.72,b*.30,a*1.44,b*.32); c_.fill()
            c_.restore(); rgb(c_,lip*.9); c_.set_line_width(.0013); c_.save(); c_.translate(0,z-.002); c_.move_to(-a,b*.35); c_.curve_to(-a*.5,b*.72,a*.5,b*.72,a,b*.35); c_.curve_to(a*.85,-b*1.15,-a*.85,-b*1.15,-a,b*.35); c_.close_path(); c_.stroke(); c_.restore()
    b=np.ndarray((Hh*2,W*2,4),np.uint8,sf.get_data()).astype(np.float32)/255; b=cv2.resize(b,(W,Hh),interpolation=cv2.INTER_AREA)[...,[2,1,0,3]]; al=b[...,3:]; col=np.where(al>1e-3,b[...,:3]/np.maximum(al,1e-3),0)
    # 透明處補上鄰近顏色，縮小時邊緣才不會發黑
    bg=np.tile(lk*.6+sk*.4,(Hh,W,1)); g=cv2.GaussianBlur(np.dstack([col*al,al]),(0,0),6); g=np.where(g[...,3:]>1e-4,g[...,:3]/np.maximum(g[...,3:],1e-4),bg); col=np.where(al>.02,col,g); return np.dstack([col,al[...,0]])
def paint(ch,p):
    c=ch.c; S=Sheet(); G=ch.G; sk=p['skin']; seed=p.get('seed',1)
    garment(S,R['TORSO'],G,c,p['top'],seed,c['pleat']); sleeves(S,R['SLEEVE'],ch.sl['L'],c,p.get('slv',p['top']),seed+10)
    if hasattr(ch,'Go'): garment(S,R['OVER'],ch.Go,c,p['over'],seed+20,c['pleat']*.7)
    if hasattr(ch,'osl'): sleeves(S,R['OVSL'],ch.osl,c,p['over'],seed+30)
    if 'apron' in p: 
        o=p['apron']; U,V=S.grid(R['OVER']); im=cloth(o['col'],U.shape,seed+40); d=np.cos((U*2-1)*1.2*7+.4); im=foldshade(im,.005*d*V,.8); w=o['w']
        def dr(x):
            for P in([(.0,1-w*.62),(.5,1-w*.62),(1,1-w*.62)],[(w*.45,0),(w*.45,.5),(w*.45,1)],[(1-w*.45,0),(1-w*.45,.5),(1-w*.45,1)]): band(x,P,w,o['band'],None)
            [motif(x,*q) for q in o.get('mot',())]
        S.put(R['OVER'],over(im,layer(U.shape,R['OVER'],1.,1.,dr)))
    if 'basket' in p:
        U,V=S.grid(R['OVSL']); col=p['basket']; q=((np.floor(U*36)+np.floor(V*22))%2)*1.; f=np.abs((U*36)%1-.5)*2; g=np.abs((V*22)%1-.5)*2; S.put(R['OVSL'],np.tile(col,(*U.shape,1))*(.86+.20*q-.22*np.maximum(f,g)**5)[...,None]*np.where(np.abs(V-.86)<.06,.8,1.)[...,None])
    legs(S,R['LEG'],c,p['pants'],seed+50); head(S,ch,c,p); hair(S,R['HAIR'],p['hair'],seed+60,p.get('hairhi')); hat(S,c,p,seed+70)
    dft=dict(sole=(h2('#ddd2bb'),'flat'),shoe=(h2('#3c3440'),'shoe'),belt=(h2('#9c4334'),'fold2'),knot=(h2('#9c4334'),'cloth'),wood=(h2('#8a5f3c'),'wood'),paper=(h2('#efe4cb'),'flat'),leather=(h2('#9a6236'),'leather'),metal=(h2('#d8b056'),'flat'),skin=(sk,'skin'),collar=(h2('#e9dfc8'),'cloth'),trim=(h2('#e9dfc8'),'cloth'),button=(h2('#d8b056'),'flat'),cord=(h2('#b23c30'),'cloth'),inner=(h2('#8f6e44'),'wood'),accent=(h2('#c9543f'),'cloth'),misc=(h2('#ece4d2'),'cloth'))
    for i,n in enumerate(dft): v=p.get('sw',{}).get(n,dft[n]); swatch(S,n,v[0],seed+80+i,v[1],v[2] if len(v)>2 else None)
    m=(np.abs(S.im-.5).max(-1)<1e-9).astype(np.uint8); _,lb=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(m==0); lut=np.zeros((lb.max()+1,2),int); lut[lb[ys,xs]]=np.c_[ys,xs]; q=lut[lb]; S.im=S.im[q[...,0],q[...,1]]
    return S.im,facesheet(c,p)
