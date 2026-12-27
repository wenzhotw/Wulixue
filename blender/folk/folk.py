# 人物造型：少年感比例、大塊面的頭髮、清代台灣衣著。全部原創
import numpy as np, math
from scipy.ndimage import gaussian_filter1d
from geo import *
R=dict(TORSO=(3,3,637,437),SLEEVE=(647,3,1021,297),OVER=(3,447,637,757),OVSL=(647,307,1021,497),LEG=(647,507,1021,757),HEAD=(3,767,327,1021),HAIR=(337,767,477,1021),HAT=(487,767,741,1021))
SWN=['sole','shoe','belt','knot','wood','paper','leather','metal','skin','collar','trim','button','cord','inner','accent','misc']
SW={n:(751+(i%4)*68,767+(i//4)*64,751+(i%4)*68+62,767+(i//4)*64+58) for i,n in enumerate(SWN)}
TH0=1.75  # 衣服貼圖的接縫放在左腋下
VH=.90   # 衣襬以外的 10% 是往內翻的邊
AL=.42; ARM_IN=.30
DEF=dict(sw=1.,belly=0.,hk=1.,scale=1.,hem=.62,flare=.030,cuffr=.062,slen=1.,over=None,pants=.13,pr=.078,legwrap=False,shoe='cloth',hat=None,hair='queue',shave=True,beard=None,face={},props=(),belt=True,collar=True,cuffband=False,pleat=.010,legw=.6,sash_tail=True,nose=1.,pantroll=False)
def joints(c):
    J={}; sh=.112*c['sw']
    for s,S in((1,'L'),(-1,'R')):
        S0=A([s*sh,.004,1.172]); d1=A([s*math.sin(AL),0,-math.cos(AL)]); E=S0+d1*.205; d2=nz(A([s*.35,-.17,-.90])); W=E+d2*.185
        J['sh'+S],J['el'+S],J['wr'+S],J['d1'+S],J['d2'+S]=S0,E,W,d1,d2; J['hp'+S]=A([s*.074,.002,.80]); J['kn'+S]=A([s*.077,-.008,.425]); J['an'+S]=A([s*.080,.012,.075])
    J['neck']=A([0,.004,1.285]); J['HC']=A([0,-.010,1.290+.122*c['hk']]); return J
# ---- 軀幹外形
def body_prof(c,hem,e=0.,flare=None,inner=None):
    b=c['belly']; f=c['flare'] if flare is None else flare; sw=c['sw']
    K=[(1.262,.052,.048,.052),(1.252,.066,.055,.060),(1.238,.080,.062,.070),(1.214,.096*(sw+1)/2,.072,.082),(1.176,.106*sw,.086,.095),(1.130,.113*sw,.096,.100),(1.06,.121*(sw+1)/2,.100+.03*b,.098),(.985,.114+.030*b,.092+.060*b,.090),(.935,.106+.042*b,.085+.072*b,.085+.01*b),(.885,.122+.036*b,.095+.060*b,.099+.01*b),(.80,.140+.022*b,.108+.035*b,.118+.01*b)]
    if hem<.78:
        for z in np.linspace(.78,hem,4)[1:]: t=(.80-z)/.2; g=1-math.exp(-t*1.1); K.append((z,.140+.022*b+f*g*1.75,.108+.03*b+f*g*1.75,.118+f*g*1.75))
    K=A(K); z=K[:,0]; I=[PchipInterpolator(z[::-1],K[::-1,i]) for i in(1,2,3)]; zz=np.linspace(1.262,hem,160); rx,rf,rb=[i(zz)+e for i in I]
    if inner is not None: q=.004+.010*ss(.95,.75,zz); rx,rf,rb=np.maximum(rx,inner.frx(zz)+q),np.maximum(rf,inner.frf(zz)+q),np.maximum(rb,inner.frb(zz)+q)
    ds=np.hypot(np.diff(zz),np.diff((rx+rf)/2)); s=np.r_[0,np.cumsum(ds)]
    class G: pass
    G.zz,G.rx,G.rf,G.rb,G.s,G.hem,G.L=zz,rx,rf,rb,s/s[-1],hem,s[-1]; at=lambda a:lambda z:np.interp(-np.asarray(z),-zz,a); G.frx,G.frf,G.frb=at(rx),at(rf),at(rb); G.v_of_z=lambda z:np.interp(-np.asarray(z),-zz,G.s)*VH; G.z_of_v=lambda v:np.interp(np.asarray(v)/VH,G.s,zz); G.circ=lambda z:2*np.pi*np.sqrt((G.frx(z)**2+((G.frf(z)+G.frb(z))/2)**2)/2); return G
def dtorso(G):
    def f(p): x,y,z=p[...,0],p[...,1],p[...,2]; a=G.frx(z); b=np.where(y<0,G.frf(z),G.frb(z)); q=np.sqrt((x/a)**2+(y/b)**2+1e-9); return np.maximum((q-1)*np.minimum(a,b),(z-1.262)*.8)
    return f
def wrap(a): return (a+np.pi)%(2*np.pi)-np.pi
def tfold(c,G,th,z,pl):
    th=wrap(th); g=np.clip((.90-z)/max(.12,.90-G.hem),0,1)**1.2*(G.hem<.84); n=6 if G.hem>.4 else 8
    f=pl*g*(np.cos(th*n+.6+(.9-z)*1.5)*.7+np.cos(th*(n+3)-1.1)*.3)
    f=f+.0028*(np.exp(-((z-.985)/.040)**2)*np.cos(th*13+.5)+.8*np.exp(-((z-.885)/.035)**2)*np.cos(th*13+1.3))*(1. if c['belt'] else .3)*(1-min(1,c['belly']))
    L=[]
    for s in(1,-1): L+=[(s*.118,1.085,s*1.0,.15,.013,.0055),(s*.090,1.035,s*.8,.13,.011,.004),(s*.25,1.075,-s*1.05,.17,.014,.0055)]
    return f+ridges(L,th*.12,z)
def torso_fn(c,G,pl):
    def fn(U,V):
        th=2*np.pi*(U-.5)+TH0; Vo=np.minimum(V,VH); z=G.z_of_v(Vo); t=np.clip((V-VH)/(1-VH),0,1); d=tfold(c,G,th,z,pl)-.013*ss(0,.45,t); z2=z+.050*np.maximum(t-.25,0)/.75-.0045*np.sin(np.pi*np.clip(t*2.4,0,1)); rx=G.frx(z)+d; ry=np.where(np.cos(th)>0,G.frf(z),G.frb(z))+d
        return np.stack([np.sin(th)*rx,-np.cos(th)*ry,z2],-1)
    return fn
# ---- 袖子
def sleeve(c,J,S,e=0.,slen=1.,cuffr=.062):
    s=1 if S=='L' else -1; d1,d2=J['d1'+S],J['d2'+S]; P0=J['sh'+S]+A([-s*.066,0,.006]); L1=.262; tot=L1+.178; ln=(tot)*slen if slen<1 else tot*slen
    pts=[P0,J['sh'+S]+A([-s*.016,0,-.008]),J['sh'+S]+d1*.082,J['el'+S]-d1*.05,J['el'+S]+(d2-d1)*.012,J['el'+S]+d2*.06,J['wr'+S]-d2*.007,J['wr'+S]+d2*.05]; cp=spline(pts); q=np.linspace(0,1,200); Q=cp(q); al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; ax=lambda a:cp(np.interp(a,al,q))
    rt=PchipInterpolator([0,.05,.10,.16,.25,.36,.50],A([.036,.0465,.0515,.0525,.049,.052,.056])+e); rad=lambda a:rt(np.minimum(a,.5))+(cuffr-.054)*ss(.10,ln,a)
    def fold(a,ph):
        q=lambda c0:wrap(ph-c0)*.052; f=ridges([(0,L1-.030,.45,.12,.0095,.0062),(.004,L1,.10,.13,.0085,.0072),(0,L1+.030,-.35,.12,.0095,.0060)],q(2.35),a); f=f+ridges([(0,L1-.012,-.30,.09,.010,.0036),(0,L1+.022,.35,.08,.010,.0030)],q(-.3),a); f=f+ridges([(0,.150,1.25,.15,.013,.0045),(.03,.175,1.75,.13,.012,.0040)],q(1.2),a)+ridges([(0,.160,1.85,.15,.014,.0042)],q(-1.4),a)
        return f+ridges([(0,ln-.055,.55,.11,.011,.0050),(-.03,ln-.035,1.2,.09,.011,.0040)],q(.8),a)+ridges([(0,ln-.050,-.6,.11,.011,.0048)],q(-1.9),a)
    def fn(U,V):
        ph=2*np.pi*(U-.5); Vo=np.minimum(V,VH); t=np.clip((V-VH)/(1-VH),0,1); a=Vo/VH*ln; a2=a-.045*np.maximum(t-.25,0)/.75+.004*np.sin(np.pi*np.clip(t*2.4,0,1)); d=nz(ax(a2+.004)-ax(np.maximum(a2-.004,0))); o=nz(np.cross(d,np.broadcast_to(A([0,-1.,0])*s,d.shape))); f=np.cross(d,o)*s; r=rad(a)+fold(a,ph)-.011*ss(0,.45,t); return ax(a2)+(o*np.cos(ph)[...,None]+f*np.sin(ph)[...,None])*r[...,None]
    fn.len=ln; fn.fold=fold; fn.rad=rad; fn.elbow=L1; return fn
def pfold(ph,z,pz):
    q=lambda c0:wrap(ph-c0)*.075; f=0*z
    if pz<.34: f=ridges([(0,.450,.35,.14,.012,.0070),(0,.415,-.20,.15,.011,.0075),(0,.382,.30,.13,.012,.0060)],q(np.pi),z)+ridges([(-.01,.470,.65,.10,.013,.0045),(.02,.395,-.55,.10,.013,.0045)],q(.2),z)
    f=f+ridges([(0,.640,1.30,.24,.016,.0055),(.05,.600,1.75,.22,.015,.0050)],q(.5),z)+ridges([(0,.620,1.45,.24,.016,.0050)],q(-1.8),z)+ridges([(0,.60,1.7,.22,.016,.0050)],q(2.6),z)
    return f+ridges([(0,pz+.050,.35,.13,.012,.0065),(.02,pz+.085,-.35,.12,.012,.0050)],q(.4),z)+ridges([(0,pz+.055,-.40,.13,.012,.0060)],q(-1.7),z)+ridges([(0,pz+.060,.35,.13,.012,.0060)],q(2.5),z)
def darm(c,J,e=0.):
    def f(p): return np.minimum(*[np.minimum(cone(p,J['sh'+S]-A([s*.012,0,.0]),J['el'+S],.0515+e,.049+e),cone(p,J['el'+S],J['wr'+S],.050+e,.056+e)) for s,S in((1,'L'),(-1,'R'))])
    return f
KS=.075
def blendpost(own,other):
    """把軀幹與袖投影到同一張平滑聯集面上；越過縫線的一圈往內沉，避免兩層布互相閃爍"""
    U=lambda p:smin(own(p),other(p),KS)
    def post(P,N):
        w=np.clip(1-np.abs(other(P))/KS,0,1)**.5*ss(1.01,1.07,P[...,2]); w=np.where(other(P)<0,ss(1.01,1.07,P[...,2]),w); m=w>0
        if not m.any(): return P,N
        Q=P[m].copy(); w=w[m][:,None]; iso=np.clip(own(Q),-.006,.010)*(1-w[:,0]*.7)
        for _ in range(10): Q=Q-np.clip(U(Q)-iso,-.02,.02)[:,None]*grad(U,Q)*.75
        g=grad(U,Q); x=own(Q)-other(Q); Q=Q-g*(np.clip(x,0,.03)*.55)[:,None]; P=P.copy();N=N.copy(); P[m]=P[m]*(1-w)+Q*w; N[m]=nz(N[m]*(1-w)+g*w); return P,N
    return post
def past(own,other,t=.014): return lambda P:((own(P)-other(P))>t)&(P[:,2]>1.05)|(other(P)<-.016)
# ---- 頭
def headsdf(c,J):
    H=J['HC']; k=c['hk']; f=c['face']; jw=f.get('jaw',0.); ck=f.get('cheek',0.); ln=f.get('long',0.); no=c['nose']
    def d(p):
        q=(p-H)/k; ax=np.abs(q[...,0]); m=np.stack([ax,q[...,1],q[...,2]],-1); a=ell(q,(0,.018,.036),(.093,.106,.095)); b=ell(q,(0,-.018,-.030),(.078+.006*jw,.078,.092+.006*ln)); r=smin(a,b,.05); r=smin(r,ell(m,(.034+.012*jw,-.040,-.048-.012*jw),(.040+.006*ck,.044,.044+.004*ck)),.04); r=smin(r,ell(q,(0,-.056,-.100-.010*ln),(.024+.014*jw,.022,.022)),.050)
        r=r+.0036*np.exp(-((ax-.040)/.026)**2-((q[...,2]+.006)/.020)**2)*(q[...,1]<0); r=smin(r,cone(q,(0,-.090,-.018),(0,-.1005-.004*no,-.040-.003*no),.0035,.0066+.0035*(no-1)),.013); return r*k
    return d
def capsdf(c,J,t):
    H=J['HC'];k=c['hk']; hs=headsdf(c,J)
    return lambda p:np.minimum(ell((p-H)/k,(0,.021,.039),(.093+t,.107+t,.095+t))*k,hs(p)-t*k*.8)
def capfn(sd,H,zh,off=None,lip=.90,lipd=.012):
    """從頭頂往下長到髮際線 zh(lon) 的帽殼"""
    lo=np.linspace(-np.pi,np.pi,121); ph=np.linspace(.0,2.75,70); LO,PH=np.meshgrid(lo,ph,indexing='ij'); D=np.stack([np.sin(LO)*np.sin(PH),-np.cos(LO)*np.sin(PH),np.cos(PH)],-1); Pz=ray(sd,H,D)[...,2]-H[2]; e=A([np.interp(-zh(l),-np.minimum.accumulate(Pz[i]),ph) for i,l in enumerate(lo)])
    def fn(U,V):
        l=2*np.pi*(U-.5); l=(l+np.pi)%(2*np.pi)-np.pi if (U.min()<0 or U.max()>1) else l; t=np.clip((V-lip)/(1-lip),0,1); v=np.minimum(V,lip)/lip; p=np.maximum(v,1e-3)*np.interp(l,lo,e); D=np.stack([np.sin(l)*np.sin(p),-np.cos(l)*np.sin(p),np.cos(p)],-1); P=ray(sd,H,D); P=P+D*(off(l,v) if off else 0*l)[...,None]; return P-D*(lipd*ss(0,.8,t))[...,None]+A([0,0,1])*(.004*t)[...,None]
    return fn
def build(c,k=1.,lod=0):
    c={**DEF,**c}; ch=Ch(k,lod); J=joints(c); ch.J=J; ch.c=c; H=J['HC']; hk=c['hk']; hd=headsdf(c,J)
    # 軀幹＋袖
    G=body_prof(c,c['hem']); ch.G=G; dt=dtorso(G); da=darm(c,J); robe=c['hem']<.4
    shw=lambda P:ss(-.040,.060,(np.abs(P[:,0])-J['shL'][0]+.012)*.78+(P[:,2]-1.172)*.62)
    def bodyw(P):
        n=len(P); W=np.zeros((n,12)); x,z=P[:,0],P[:,2]; wa=shw(P)*ss(1.02,1.10,z); 
        for s,S in((1,'L'),(-1,'R')): f=ss(-.035,.035,(P-J['el'+S])@nz(J['d1'+S]+J['d2'+S])); w=wa*(x*s>0); W[:,BI['arm'+S]]=w*(1-f); W[:,BI['fore'+S]]=w*f
        r=1-W.sum(1); lo=1-ss(.86,.97,z); W[:,1]=r*(1-lo); r=r*lo; kl=(1-ss(.56,.84,z))*(c['legw'] if not robe else .72); q=ss(-.075,.075,x); kn=(1-ss(.34,.52,z))*.55
        for S,m in(('L',q),('R',1-q)): W[:,BI['leg'+S]]+=r*kl*m*(1-kn); W[:,BI['shin'+S]]+=r*kl*m*kn
        W[:,0]+=r*(1-kl); return W
    def part2(fn,nu,nv,rect,W,post,cut,**kw):
        ch.surf(fn,nu,nv,rect,W,**kw)
        if ch.parts and post: p=ch.parts[-1]; p['P'],p['N']=post(p['P'],p['N']); p['W']=W(p['P']) if callable(W) else p['W']; c_=cut(p['P']) if cut else None; p['T']=p['T'][~c_[p['T']].all(1)] if cut else p['T']
    def slw(P):
        n=len(P);W=np.zeros((n,12)); s_=np.sign(P[:,0]); wa=np.zeros(n)
        for s,S in((1,'L'),(-1,'R')):
            m=(P[:,0]*s>0); al=(P-J['sh'+S])@J['d1'+S]; k_=np.maximum(shw(P),ss(.030,.115,al)); f=ss(-.035,.035,(P-J['el'+S])@nz(J['d1'+S]+J['d2'+S])); W[:,BI['arm'+S]]=m*k_*(1-f); W[:,BI['fore'+S]]=m*k_*f
        W[:,1]=1-W.sum(1); return W
    ov=c['over']; vis0=0.
    if ov: ov={**dict(hem=.72,slen=0,cuffr=.075,e=.011,flare=.02),**ov}; vis0=float(G.v_of_z(ov['hem']+.05)) if ov['hem']>c['hem'] else 0
    hv=26 if not robe else 40
    vs=np.r_[np.linspace(vis0,VH,hv if not vis0 else max(10,int(hv*(1-vis0)))),VH+.10*A([.18,.4,1.])]
    part2(torso_fn(c,G,c['pleat']),36,len(vs),R['TORSO'],bodyw,blendpost(dt,da),past(dt,da),vs=vs,tag='cloth')
    ch.sl={}
    for S in 'LR':
        f=sleeve(c,J,S,0.,c['slen'],c['cuffr']); ch.sl[S]=f; vs=np.r_[np.linspace(0,VH,21),VH+.10*A([.18,.4,1.])]
        if ov and ov['slen']: vs=vs[(vs>=min(.86,ov['slen']/c['slen']*VH-.12))]
        part2(f,16,len(vs),R['SLEEVE'],slw,blendpost(da,dt),past(da,dt),vs=vs,tag='cloth')
        if c['cuffband']:   # 反折的袖口
            a1=f.len; g=lambda U,V,f=f:(lambda B,Cc:Cc+(B-Cc)*(1+(.09+.05*np.sin(np.pi*np.clip(V*1.02,0,1)))[...,None]))(f(U,(1-.135*np.clip(V,0,1))*VH),f(U,(1-.135*np.clip(V,0,1))*VH).mean(0,keepdims=True)); ch.surf(g,16,4,SW['trim'],slw,tag='cloth')
    if ov:
        Go=body_prof(c,ov['hem'],ov['e'],ov['flare'],G); ch.Go=Go; dto=dtorso(Go); dao=darm(c,J,ov['e']); vs=np.r_[np.linspace(0,VH,18),VH+.10*A([.18,.4,1.])]
        if ov['slen']:
            part2(torso_fn(c,Go,c['pleat']*.7),36,len(vs),R['OVER'],bodyw,blendpost(dto,dao),past(dto,dao),vs=vs,tag='cloth')
            for S in 'LR': f=sleeve(c,J,S,ov['e'],ov['slen'],ov['cuffr']); ch.osl=f; vs=np.r_[np.linspace(0,VH,14),VH+.10*A([.18,.4,1.])]; part2(f,16,len(vs),R['OVSL'],slw,blendpost(dao,dto),past(dao,dto),vs=vs,tag='cloth')
        else:               # 背心：袖籠滾邊
            part2(torso_fn(c,Go,c['pleat']*.7),36,len(vs),R['OVER'],bodyw,None,lambda P:da(P)<-.022,vs=vs,tag='cloth')
    dT=dtorso(ch.Go if ov else G); ch.skin=lambda p:np.where(p[...,2]>1.10,smin(dT(p),da(p),KS),dT(p))   # 肩以上用軀幹與袖的平滑聯集，腋下只看軀幹
    # 立領與領口滾繩，沿著衣服表面走
    Gc=ch.Go if ov else G; rc=.0605+(.004 if ov else 0); ts=np.linspace(-np.pi,np.pi,73); zq=np.linspace(1.262,1.19,60); zq=np.linspace(1.16,1.30,281); top=lambda t,r:zq[int(np.max(np.where(ch.skin(np.stack([0*zq+np.sin(t)*r,0*zq-np.cos(t)*r,zq],-1))<.0015)[0],initial=0))]; zc=gaussian_filter1d(A([max(top(t,rc+q) for q in(-.003,.001,.005)) for t in ts]),2.,mode='wrap')+.0015
    for p in ch.parts:   # 頸口內的衣身頂點壓到領座下，才不會從立領的縫裡冒出來
        P=p['P']; r_=np.hypot(P[:,0],P[:,1]); th_=np.arctan2(P[:,0],-P[:,1]); lim=np.interp(th_,ts,zc)-.0060; P[:,2]=np.where((r_<rc+.0095)&(P[:,2]>1.13),np.minimum(P[:,2],lim),P[:,2])
    if c['collar']:
        def col(U,V): th=2*np.pi*(U-.5); q=np.minimum(V,.72)/.72; t_=np.maximum(V-.80,0)/.2; z0=np.interp(wrap(th),ts,zc)-.006; z1=1.293-.017*np.cos(th); z=z0+(z1-z0)*q-.016*t_; r=rc+.0015-.0085*q-.0075*ss(.70,.92,V); return np.stack([np.sin(th)*r,-np.cos(th)*r*.98+.002*q,z],-1)
        ch.surf(col,26,8,SW['collar'],'torso',vs=[0,.35,.6,.72,.80,.9,1.],tag='cloth')
        # 立領與衣身接縫的滾條：壓住衣身網格在頸口的缺角
        ch.surf(lambda U,V:(lambda th,p:np.stack([np.sin(th)*(rc+.0030+.0042*np.cos(p)),-np.cos(th)*(rc+.0030+.0042*np.cos(p)),np.interp(wrap(th),ts,zc)-.0034+.0080*np.sin(p)],-1))(2*np.pi*U,2*np.pi*V),30,6,SW[c.get('piping','collar')],'torso',mu=14,mv=3,minlod=1,torus=True,tag='cloth')
    if not c['collar']: ch.surf(lambda U,V:(lambda th,p:np.stack([np.sin(th)*(rc+.002+.0042*np.cos(p)),-np.cos(th)*(rc+.002+.0042*np.cos(p)),np.interp(wrap(th),ts,zc)+.001+.0042*np.sin(p)],-1))(2*np.pi*U,2*np.pi*V),28,6,SW['trim'],'torso',mu=12,mv=3,minlod=1,torus=True,tag='cloth')
    # 腰帶
    bz=.934
    if c['belt']:
        Gb=G if not (ov and ov['hem']<bz) else ch.Go
        def belt(U,V,e=.0): th=2*np.pi*(U-.5); t=V; z=bz+.026-.052*np.clip(t,0,1)+.004*np.cos(th); d=.0045+.0075*np.sin(np.pi*np.clip(t,0,1))**.5+tfold(c,Gb,th,z,c['pleat'])*.4; return np.stack([np.sin(th)*(Gb.frx(z)+d),-np.cos(th)*(np.where(np.cos(th)>0,Gb.frf(z),Gb.frb(z))+d),z],-1)
        ch.surf(belt,28,6,SW['belt'],{'hip':.5,'torso':.5},tag='cloth')
        if c['sash_tail']:
            a=.55; b0=A([math.sin(a)*(Gb.frx(bz)+.014),-math.cos(a)*(Gb.frf(bz)+.014),bz]); o=nz(A([math.sin(a),-math.cos(a),0.])); side=A([math.cos(a),math.sin(a),0])
            ch.surf(sweep([b0-side*.022,b0+o*.010,b0+side*.022],lambda t:.017*np.sin(np.pi*np.clip(t,.04,.96))**.6,lambda t:.014*np.sin(np.pi*np.clip(t,.04,.96))**.6,up=o),8,6,SW['knot'],'hip',minlod=1,tag='cloth')
            for q,l,sw_ in((-.012,.20,-.02),(.014,.155,.02)):
                P=[b0+side*q*.4+o*.004,b0+side*(q+sw_*.4)+o*.016-A([0,0,l*.35]),b0+side*(q+sw_)+o*.022-A([0,0,l*.7]),b0+side*(q+sw_*1.3)+o*.018-A([0,0,l])]; ch.surf(sweep(P,lambda t:.010+.010*t,lambda t:.0045+0*t,up=o),6,6,SW['belt'],{'hip':.65,'legL':.35},minlod=1,tag='cloth')
    # 腿
    pz=c['pants']; pr=c['pr']
    for s,S in((1,'L'),(-1,'R')):
        hp,kn,an=J['hp'+S],J['kn'+S],J['an'+S]; cx=PchipInterpolator([0,.075,.425,.80,.9],[an[0],an[0],kn[0],hp[0],hp[0]]); cy=PchipInterpolator([0,.075,.425,.80,.9],[an[1],an[1],kn[1],hp[1],hp[1]])
        rz=PchipInterpolator(sorted([pz-.01,pz+.10,.43,.62,.80,.90]) if pz<.30 else [pz-.01,pz+.03,.62,.80,.90],[pr,pr*.98,.067,.071,.062,.058] if pz<.30 else [pr,pr*.99,.076,.062,.058])
        def lw(P,S=S): n=len(P);W=np.zeros((n,12));z=P[:,2];up=ss(.72,.86,z);kn_=1-ss(.385,.465,z);W[:,0]=up;W[:,BI['leg'+S]]=(1-up)*(1-kn_);W[:,BI['shin'+S]]=(1-up)*kn_;return W
        top=.84 if not robe else min(.55,c['hem']+.25)
        def pant(U,V,s=s):
            ph=2*np.pi*(U-.5); Vo=np.minimum(V,VH); t=np.clip((V-VH)/(1-VH),0,1); z=top-(top-pz)*Vo/VH; f=pfold(ph*s,z,pz); r=rz(np.maximum(z,pz-.009))+f-.012*ss(0,.45,t); z2=z+.045*np.maximum(t-.25,0)/.75-.004*np.sin(np.pi*np.clip(t*2.4,0,1)); return np.stack([cx(z)+np.sin(ph)*r,cy(z)-np.cos(ph)*r*1.02,z2],-1)
        vs=np.r_[np.linspace(0,VH,18 if not robe else 5),VH+.10*A([.18,.4,1.])]; ch.surf(pant,16,len(vs),R['LEG'],lw,vs=vs,tag='cloth')
        lk=c['legwrap']; sk=c['shoe'] in('bare','straw') and not lk; r1=.047 if lk else .040
        def calf(U,V): ph=2*np.pi*(U-.5); z=(pz+.05)-(pz+.05-.045)*V; q=ss(.05,.26,z); r=.029+(r1-.029)*q+.007*np.exp(-((z-.30)/.07)**2)*(np.cos(ph)<0)*np.abs(np.cos(ph))+(.0022*np.abs(np.sin(z*150+ph*.5)) if lk else 0); return np.stack([cx(z)+np.sin(ph)*r,cy(z)-np.cos(ph)*r+.006*q,z],-1)
        ch.surf(calf,12,(14 if lk else 6),SW['misc'] if not sk else SW['skin'],lw,mk=1. if sk else 0,vs=None,tag='skin' if sk else 'cloth')
        # 鞋
        bare_=c['shoe']=='bare'; yaw=s*.14; Ry=A([[math.cos(yaw),-math.sin(yaw),0],[math.sin(yaw),math.cos(yaw),0],[0,0,1]])
        def shoe(U,V,k_=1.,sole=False):
            v=np.clip(V,0,1); th=2*np.pi*U; y=.058-.198*v; en=np.clip(1-np.abs(2*v-1)**3.2,0,1)**.5; w=(.0345+.0055*ss(.35,.70,v))*en*k_
            if sole: up=np.sin(th); Z=.0085+.0085*np.sign(up)*np.abs(up)**.35; X=np.sign(np.cos(th))*np.abs(np.cos(th))**.6*w*1.10; y=y*1.02
            else: hh=(.066-.030*ss(.22,.80,v))*en**.8; q=np.sin(th); X=np.cos(th)*w; Z=(.004 if bare_ else .0185)+np.where(q>0,q*hh,q*.004*en)
            return A([an[0],an[1]-.0,0])+np.stack([X,y,Z],-1)@Ry.T
        bare=c['shoe'] in('bare','straw'); ch.surf(shoe,14,12,SW['skin'] if bare else SW['shoe'],'shin'+S,mk=1. if bare else 0,vs=(1-np.cos(np.linspace(0,np.pi,13)))/2,tag='skin' if bare else 'cloth')
        if c['shoe']!='bare': ch.surf(lambda U,V:shoe(U,V,1.,True),14,10,SW['sole'],'shin'+S,vs=(1-np.cos(np.linspace(0,np.pi,11)))/2,minlod=1,tag='cloth')
        if c['shoe']=='straw':
            for v0,v1 in((.34,.42),(.62,.70)): ch.surf(lambda U,V,v0=v0,v1=v1:shoe(U*.5,v0+(v1-v0)*V,1.09)+A([0,0,.002]),8,2,SW['cord'],'shin'+S,minlod=0,tag='cloth')
    # 手
    for s,S in((1,'L'),(-1,'R')):
        W_=J['wr'+S]; d=nz(J['d2'+S]*.8+A([0,0,-.35])); f=A([0,-1.,0]); f=nz(f-d*(f@d)); o=nz(np.cross(d,f))*1.; o=o if o[0]*s>0 else -o; fo='fore'+S; sc=1.06
        T3=lambda x,y,z:W_+o*x+f*y+d*z
        def palm(U,V): t=np.clip(V,0,1); th=2*np.pi*U; l=-.050+.108*t; w=np.interp(t,[0,.40,.58,.78,.94,1],[.0205,.0195,.0225,.0275,.0265,.018]); h=np.interp(t,[0,.40,.60,.85,1],[.0195,.0170,.0150,.0130,.0085]); return W_+(o*(np.sin(th)*h)[...,None]+f*(np.cos(th)*w)[...,None]+d*l[...,None])*sc
        ch.surf(palm,10,8,SW['skin'],fo,mk=1.,tag='skin')
        if c['slen']<.90 and not (ov and ov['slen']):
            E_=J['el'+S]; ax=lambda t:E_+(W_-E_)*t+J['d1'+S]*(-.05)*np.maximum(0,.15-t)/.15
            def farm(U,V): t=np.clip(V,0,1)*1.02-.02; th=2*np.pi*U; r=np.interp(t,[0,.25,.6,.9,1.],[.031,.0335,.0275,.0205,.0200]); return E_+(W_-E_)*t[...,None]+(o*np.sin(th)[...,None]+f*np.cos(th)[...,None])*r[...,None]
            ch.surf(farm,10,6,SW['skin'],slw,mk=1.,tag='skin')
        for i in range(4):
            y=.0195-.0132*i; ln=(.046,.052,.049,.039)[i]; b=T3(0,y,.052); cu=.012+.004*i; P=[b,b+(d*ln*.45-o*.002)*sc,b+(d*ln*.80-o*cu*.7)*sc,b+(d*ln*1.02-o*cu*1.5)*sc]; ch.surf(sweep(P,lambda t:.0076*np.sqrt(np.clip(1-np.clip((t-.72)/.29,0,1)**2,.02,1))*(1-.12*t),lambda t:.0072*np.sqrt(np.clip(1-np.clip((t-.72)/.29,0,1)**2,.02,1))*(1-.12*t),up=o),6,6,SW['skin'],fo,mk=1.,mu=4,minlod=1,tag='skin')
        b=T3(0,.020,.010); P=[b,b+(f*.013+d*.016-o*.003)*sc,b+(f*.018+d*.034-o*.008)*sc,b+(f*.017+d*.049-o*.012)*sc]; ch.surf(sweep(P,lambda t:.0092*np.sqrt(np.clip(1-np.clip((t-.72)/.29,0,1)**2,.02,1)),lambda t:.0085*np.sqrt(np.clip(1-np.clip((t-.72)/.29,0,1)**2,.02,1)),up=o),6,6,SW['skin'],fo,mk=1.,mu=4,minlod=1,tag='skin')
    # 頸與頭
    nw=lambda P:(lambda t:np.outer(1-t,one('torso'))+np.outer(t,one('head')))(ss(1.262,1.315,P[:,2]))
    ch.surf(lambda U,V:(lambda th,z,r:np.stack([np.sin(th)*r,-np.cos(th)*r+.006+.004*(z-1.24)/.1,z],-1))(2*np.pi*(U-.5),1.225+.115*V,.0405+.003*np.abs(V-.45)),14,5,SW['skin'],nw,mk=1.,ao=1.2,tag='skin')
    Hs=A([0,.012,H[2]+.004]); sph=lambda P:nz((P-Hs)*A([1,1,.72]))
    def headfn(U,V): l=2*np.pi*(U-.5); l=l-.42*np.sin(l)*np.cos(l/2)**2; p=.02+(np.pi-.04)*V; D=np.stack([np.sin(l)*np.sin(p),-np.cos(l)*np.sin(p),np.cos(p)],-1); return ray(hd,H,D)
    fnorm=lambda P:(lambda g,s_,m:nz(g*(1-m)+s_*m))(grad(hd,P),sph(P),(.60*ss(.03,-.05,P[...,1]))[...,None])
    lids=c['hat'] in('li',) ; ch.surf(headfn,40,30,R['HEAD'],'head',mk=1.,nfn=lambda U,V,P:fnorm(P),ao=.55,tag='face')
    for s in(1,-1):   # 耳
        eo=H+A([s*.0885,.020,-.012])*hk; oo=nz(A([s*1.,.35,.05])); uu=nz(A([0,.18,1.])); fr=np.cross(uu,oo)
        def ear(U,V): t=np.clip(V,0,1)*np.pi/2; th=2*np.pi*U; rr=np.sin(t); dent=-.006*np.exp(-((rr-.45)/.25)**2); return eo+(uu*(np.cos(th)*rr*(.027-.004*np.sin(th)))[...,None]+fr*(np.sin(th)*rr*.0165)[...,None]+oo*(np.cos(t)*.006+.009*np.sqrt(np.maximum(1-rr**2,0))+dent+.006)[...,None])*hk
        ch.surf(ear,12,7,SW['skin'],'head',mk=1.,minlod=1,ao=.8,tag='skin')
        if lod<=1:
            p=ch.parts[-1]
            if (p['N']@oo).mean()<0: p['N']=-p['N']; p['T']=p['T'][:,::-1]
            q=dict(p); q['P']=p['P']-oo*.0035*hk; q['N']=nz(p['N']-oo*1.6); q['T']=p['T'][:,::-1]; ch.parts.append(q)   # 耳背
    # ---- 頭髮
    hv_=c['hair']; full=lambda l:(lambda a:np.interp(a,[0,.45,.85,1.12,1.30,1.60,1.95,2.3,np.pi],[.072,.066,.040,-.004,-.040,.018,-.030,-.070,-.082] if c['hair']!='bun' else [.072,.066,.040,.004,-.022,.020,-.020,-.044,-.050]))(np.abs(l)); shaved=lambda l:(lambda a:np.interp(a,[0,.6,1.1,1.35,1.7,2.0,2.4,np.pi],[.1335,.130,.112,.080,.022,-.026,-.062,-.078]))(np.abs(l))
    up=lambda p:nz(p-(H+A([0,.015,.01])))
    def lock(P,w,h=.45,n=8,rect=R['HAIR'],bone='head',tipw=.0,ml=2,mk=.5,root=.55):
        P=[H+A(q)*hk for q in P]; prof=lambda t:(root+(1-root)*ss(0,.35,t))*np.sqrt(np.clip(1-np.clip((t-.30)/.705,0,1)**1.7,.0,1))+tipw*t; ch.surf(sweep(P,lambda t:w*hk*np.maximum(prof(t),.02),lambda t:w*h*hk*np.maximum(prof(t),.02),up=up,flat=.45),7,n,rect,bone,mk=mk,mu=4,mv=4,minlod=ml,ao=.8,tag='hair')
    ch.lock=lock
    if hv_!='none':
        sd=capsdf(c,J,.0125); zh=shaved if (c['shave'] and hv_ in('queue','coil','shaven')) else full; zk=lambda l:zh(l)*hk
        ch.surf(capfn(sd,H,zk,off=lambda l,v:.0022*hk*np.cos(l*22)*ss(.15,.6,v)*(1 if lod==0 else 0)*(1-.8*ss(.7,.95,v))-(.0150*hk*ss(.66,.97,v)*(1-ss(1.75,2.1,np.abs(wrap(l)))) if zh is shaved else 0)),(44 if lod==0 else 30),16,R['HAIR'],'head',mk=.5,vs=np.r_[np.linspace(0,.90,13),.94,1.],ao=.8,tag='hair',mu=12)
    if hv_ in('queue','braid'):
        q0=H+A([0,.112,-.052])*hk; J['queue']=q0; n=13 if lod==0 else(9 if lod==1 else 5); L=.44 if c.get('qlen') is None else c['qlen']
        cen=lambda t:q0+np.stack([0*t,.020*np.sin(np.minimum(t*3,np.pi/2))+.012*np.sin(t*2.6)-.004*t,-L*t],-1); wd=lambda t:.0215*(1-.40*t)
        for i in range(n):
            t=(i+.5)/n; m=cen(A(t)); r=wd(t); sg=1 if i%2 else -1
            for g in((sg,-sg) if lod<2 else (sg,)):
                ax=nz(A([g*.62,0,-1.])); P=[m+A([g*r*.70,.0,L/n*.85]),m+A([g*r*.42,.006,0]),m+A([-g*r*.30,.004,-L/n*.75])]; ch.surf(sweep(P,lambda t_,r=r:r*.62*np.sin(np.pi*np.clip(t_,.03,.97))**.55,lambda t_,r=r:r*.80*np.sin(np.pi*np.clip(t_,.03,.97))**.55,up=(0,1,0)),6 if lod==0 else 5,5 if lod==0 else 3,R['HAIR'],'queue',mk=.5,mu=4,mv=3,ao=.7,tag='hair')
        e=cen(A(1.)); ch.surf(sweep([e+A([0,0,.012]),e,e-A([0,0,.012])],lambda t:.0135+0*t,lambda t:.0135+0*t,up=(0,1,0)),8,3,SW['cord'],'queue',minlod=1,tag='cloth'); ch.surf(sweep([e,e-A([0,.002,.03]),e-A([0,.004,.075])],lambda t:.013*np.sin(np.pi*(.25+.74*t))**.7,lambda t:.012*np.sin(np.pi*(.25+.74*t))**.7,up=(0,1,0)),6,5,R['HAIR'] if c.get('qtip')=='hair' else SW['cord'],'queue',minlod=1,tag='hair')
    else: J['queue']=H+A([0,.10,-.05])*hk
    if hv_=='coil':   # 做工時把辮子盤在頭上
        sd=capsdf(c,J,.0125); n=40 if lod==0 else(24 if lod==1 else 12)
        def rope(U,V): a=2*np.pi*1.35*V+2.6; O=np.stack([0*a,0*a+H[1]+.018*hk,H[2]+(.052+.030*V)*hk+.014*hk*np.cos(a)],-1); D=np.stack([np.sin(a),-np.cos(a),0*a],-1); C_=ray(sd,O,D); t_=2*np.pi*U; r=.0175*hk*(1-.35*V)*np.minimum(1,np.minimum(V,1-V)*14+.05)*(1+.16*np.cos(a*15+t_)); return C_+D*(r*np.cos(t_)+.006)[...,None]+A([0,0,1])*(r*1.05*np.sin(t_))[...,None]
        ch.surf(rope,7,n,R['HAIR'],'head',mk=.5,mu=5,mv=10,ao=.7,tag='hair')
    fr=c.get('fringe')
    if fr=='hero':
        for P,w in(([(-.016,-.070,.098),(-.034,-.103,.078),(-.047,-.108,.046),(-.044,-.103,.018)],.022),([(.008,-.072,.100),(-.004,-.108,.082),(-.016,-.113,.050),(-.024,-.108,.026)],.021),([(.020,-.070,.100),(.030,-.106,.080),(.024,-.112,.052),(.010,-.108,.030)],.019),([(.036,-.062,.096),(.056,-.094,.074),(.064,-.096,.040),(.058,-.092,.012)],.022),([(-.044,-.056,.094),(-.068,-.082,.066),(-.078,-.078,.030),(-.074,-.074,.000)],.021)): lock(P,w)
        for s in(1,-1): lock([(s*.074,-.040,.070),(s*.097,-.040,.030),(s*.100,-.040,-.016),(s*.088,-.046,-.062)],.021); lock([(s*.082,-.006,.060),(s*.104,-.008,.020),(s*.105,-.010,-.022),(s*.095,-.016,-.050)],.017)
    if fr=='part':   # 中分、鬢邊垂下
        for s in(1,-1): lock([(s*.002,-.070,.108),(s*.030,-.100,.086),(s*.066,-.088,.046),(s*.092,-.050,.004)],.028,n=9); lock([(s*.030,-.070,.104),(s*.070,-.074,.072),(s*.099,-.036,.022),(s*.097,-.030,-.046)],.022)
    if fr=='side':
        for P,w in(([(.030,-.066,.104),(.006,-.106,.084),(-.036,-.108,.056),(-.070,-.086,.022)],.027),([(.036,-.064,.102),(.062,-.090,.072),(.080,-.076,.034),(.090,-.052,-.010)],.022),([(-.020,-.070,.106),(-.060,-.086,.072),(-.092,-.046,.026),(-.094,-.034,-.030)],.022),([(.026,-.068,.104),(.016,-.110,.076),(-.004,-.113,.050),(-.022,-.108,.034)],.016)): lock(P,w)
    if fr=='rough':
        for x,x2,z,w in((-.050,-.066,.026,.019),(-.022,-.036,.040,.019),(.006,.010,.046,.018),(.034,.032,.036,.018),(.056,.074,.020,.018)): lock([(x*.7,-.066,.102),(x*1.0,-.104 if abs(x)<.04 else -.092,.082),((x+x2)/2,-.111 if abs(x)<.04 else -.096,.060),(x2,-.108 if abs(x)<.04 else -.088,z)],w)
        for s in(1,-1): lock([(s*.078,-.036,.066),(s*.099,-.034,.026),(s*.099,-.034,-.012),(s*.090,-.038,-.036)],.018)
    if hv_=='bun':   # 盤蛇髻：髮股一圈圈盤在腦後，橫插一支銀簪（《臺灣通史》風俗志：「或為盤蛇之樣」）
        Cb=H+A([0,.112,.034])*hk; bx=nz(A([0,.94,.34])); bz_=nz(A([0,-.34,.94])); n=44 if lod==0 else(24 if lod==1 else 12)
        def coil(U,V): a=2*np.pi*2.15*V+1.1; R_=(.056*(1-V)**.9+.006)*hk; r=(.0195-.004*V)*hk*np.minimum(1,np.minimum(V*9+.25,(1-V)*16+.12)); O=Cb+(np.cos(a)*R_)[...,None]*A([1,0,0])+(np.sin(a)*R_)[...,None]*bz_+(.004+.026*V**.8)[...,None]*bx*hk; D=np.cos(a)[...,None]*A([1,0,0])+np.sin(a)[...,None]*bz_; t_=2*np.pi*U; q=1+.10*np.cos(a*9+t_); return O+D*(r*q*np.cos(t_))[...,None]+bx*(r*q*np.sin(t_)*1.05)[...,None]
        ch.surf(coil,8 if lod==0 else 6,n,R['HAIR'],'head',mk=.5,mu=5,mv=10,ao=.75,tag='hair')
        ch.surf(lambda U,V:Cb+((np.cos(2*np.pi*U)*np.sin(np.pi*V)*.060)[...,None]*A([1,0,0])+(np.sin(2*np.pi*U)*np.sin(np.pi*V)*.058)[...,None]*bz_+(np.cos(np.pi*V)*.026)[...,None]*bx)*hk,12,6,R['HAIR'],'head',mk=.5,ao=.6,tag='hair',minlod=1)
        P0=Cb+bx*.030*hk; ch.surf(sweep([P0+A([-.092,0,-.012])*hk,P0,P0+A([.092,0,.012])*hk],lambda t:.0036+0*t,lambda t:.0036+0*t),6,4,SW['metal'],'head',tag='metal'); ch.surf(lambda U,V:P0+A([.096,0,.0125])*hk+np.stack([np.cos(2*np.pi*U)*np.sin(np.pi*V),np.sin(2*np.pi*U)*np.sin(np.pi*V),np.cos(np.pi*V)],-1)*.0125,8,6,SW['accent'],'head',tag='metal')
    # ---- 鬍鬚
    bd=c['beard']
    if bd:
        lw_=c.get('beardw',1.); ln=c.get('beardl',.10)
        if bd in('long','goat'):
            for x,x2,w,l in(((0,0,.024,1.),(-.022,-.013,.017,.80),(.022,.014,.017,.84)) if bd=='long' else ((0,.002,.020,1.),(-.012,-.006,.012,.72),(.012,.008,.012,.76))): lock([(x,-.082,-.092),(x*1.05,-.096,-.112),(x2*1.1,-.098,-.112-ln*.5*l),(x2,-.086,-.112-ln*l)],w*lw_,h=.62,mk=.5,root=.75)
        for s in(1,-1): lock([(s*.003,-.108,-.064),(s*.018,-.1075,-.067),(s*.034,-.096,-.080),(s*(.040 if bd!='thin' else .046),-.088,-.105 if bd!='thin' else -.074)],.0085*lw_ if bd!='thin' else .0050,h=.7,n=7,ml=1,root=.7)
    # ---- 帽
    ht=c['hat']; tilt=rotx(-c.get('tilt',.13)); hb=H+A([0,.022,.070])*hk
    if ht=='li':
        Rr,Hh=c.get('hatr',.205),.118; T_=lambda q:hb+q@tilt.T
        def li(U,V): th=2*np.pi*(U-.5); r=Rr*np.clip(V,0,1); z=Hh*(1-np.clip(V,0,1)**1.12)-.006*np.sin(np.pi*V)+.0018*np.cos(V*Rr*2*np.pi/.0235); return T_(np.stack([np.sin(th)*r,-np.cos(th)*r,z],-1))
        def liu(U,V): th=2*np.pi*(U-.5); r=Rr*(1-.0*V)*(1-.985*V); return T_(np.stack([np.sin(th)*r,-np.cos(th)*r,Hh*(1-(r/Rr)**1.12)-.010-.004*(1-V)],-1))
        ch.surf(li,32,14,R['HAT'],'head',mu=14,mv=5,tag='hat',ao=.5); 
        ch.surf(liu,24,3,SW['inner'],'head',mu=14,tag='hat',ao=1.,vs=[0,.3,.65,1.]); p=ch.parts[-1]; p['N']=-np.abs(p['N'])*np.sign(p['N']) if False else p['N']; m=p['N'][:,2]>0; p['N'][m]*=-1; T=p['T']; n=np.cross(p['P'][T[:,1]]-p['P'][T[:,0]],p['P'][T[:,2]]-p['P'][T[:,0]]); b=(n*p['N'][T].sum(1)).sum(1)<0; T[b]=T[b][:,::-1]
        ch.surf(lambda U,V:T_((lambda th,ph:np.stack([np.sin(th)*(Rr+.0045*np.cos(ph)),-np.cos(th)*(Rr+.0045*np.cos(ph)),-.004+.0062*np.sin(ph)],-1))(2*np.pi*U,2*np.pi*V)),32,5,SW['wood'],'head',mu=14,mv=3,minlod=1,torus=True,tag='hat')
        ch.surf(lambda U,V:T_((lambda th,ph:np.stack([np.sin(th)*.013*np.sin(ph),-np.cos(th)*.013*np.sin(ph),Hh+.002+.012*np.cos(ph)],-1))(2*np.pi*U,np.pi*V)),8,5,SW['cord'],'head',minlod=1,tag='hat')
        for s in(1,-1):
            Q=[H+A([s*.086,-.008,.045])*hk,H+A([s*.0915,-.020,-.020])*hk,H+A([s*.072,-.044,-.085])*hk,H+A([s*.022,-.074,-.124])*hk,H+A([0,-.074,-.130])*hk]; Q=spline(Q)(np.linspace(0,1,14))
            for _ in range(8): Q=Q-np.minimum(hd(Q)-.0035,0)[:,None]*grad(hd,Q)
            ch.surf(sweep(Q,lambda t:.0034+0*t,lambda t:.0030+0*t,up=lambda p:nz(p-H)),5,12,SW['cord'],'head',mu=4,mv=5,minlod=1,tag='cloth')
        ch.surf(sweep([H+A([0,-.080,-.126])*hk,H+A([0,-.090,-.150])*hk,H+A([.004,-.090,-.180])*hk],lambda t:.006*(1-.3*t),lambda t:.005+0*t),6,4,SW['cord'],'head',minlod=1,tag='cloth')
    if ht=='cap':   # 瓜皮帽
        sd=capsdf(c,J,.019); ch.surf(capfn(sd,H,lambda l:(.052+.020*np.cos(l))*hk,off=lambda l,v:.0045*hk*np.abs(np.cos(l*3))**.7*np.sin(np.pi*np.clip(v,0,1))**.8+.006*hk*(1-v)**2,lipd=.016),36,14,R['HAT'],'head',vs=np.r_[np.linspace(0,.9,12),.94,1.],mu=18,ao=.7,tag='hat')
        zt=ray(sd,H,A([[0.,0,1.]]))[0][2]; ch.surf(lambda U,V:A([0,H[1],zt+.012])+np.stack([np.sin(2*np.pi*U)*np.sin(np.pi*V),np.cos(2*np.pi*U)*np.sin(np.pi*V),np.cos(np.pi*V)*.95],-1)*.0165,10,7,SW['accent'],'head',mu=6,mv=4,tag='metal')
        ch.surf(lambda U,V:ray(sd,H,A([[0,-math.cos(.62),math.sin(.62)]]))[0]+A([0,-.004,.0])+np.stack([np.cos(2*np.pi*U)*np.sin(np.pi*V)*.0085,np.cos(np.pi*V)*.004,np.sin(2*np.pi*U)*np.sin(np.pi*V)*.0085],-1),8,5,SW['metal'],'head',minlod=1,tag='metal')
    if ht=='scarf':
        sd=capsdf(c,J,.021); ch.surf(capfn(sd,H,lambda l:np.interp(np.abs(l),[0,.8,1.5,2.2,np.pi],[.070,.056,.020,-.030,-.055])*hk,off=lambda l,v:.0030*hk*np.cos(l*7+v*6)*np.sin(np.pi*np.clip(v,0,1)),lipd=.014),32,14,R['HAT'],'head',vs=np.r_[np.linspace(0,.9,12),.94,1.],mu=16,ao=.7,tag='hat')
        b0=H+A([0,.128,-.040])*hk
        for s in(1,-1): ch.surf(sweep([b0,b0+A([s*.022,.018,-.012]),b0+A([s*.040,.020,-.050]),b0+A([s*.046,.012,-.092])],lambda t:.010+.020*np.sin(np.pi*np.clip(t*.86+.02,0,1)),lambda t:.006+0*t,up=(0,1,0)),6,7,SW['accent'],'head',minlod=1,tag='cloth')
        ch.surf(lambda U,V:b0+np.stack([np.sin(2*np.pi*U)*np.sin(np.pi*V)*.016,np.cos(2*np.pi*U)*np.sin(np.pi*V)*.013,np.cos(np.pi*V)*.014],-1),8,6,SW['accent'],'head',minlod=1,tag='cloth')
    if ht=='wrap':   # 纏頭布：貼著頭的寬帶，後面打結
        sd=capsdf(c,J,.0175)
        def ring(U,V): l=2*np.pi*(U-.5); zz_=(.052+.012*np.cos(l)+.034*np.clip(V,0,1))*hk; O=np.stack([0*l,0*l+H[1]+.015*hk,H[2]+zz_],-1); D=np.stack([np.sin(l),-np.cos(l),0*l],-1); C_=ray(sd,O,D); return C_+D*((.0045*np.sin(np.pi*np.clip(V,0,1))**.5-.010*(1-ss(0,.10,V))-.010*ss(.90,1.,V)))[...,None]*hk
        ch.surf(ring,34,9,R['HAT'],'head',mu=16,mv=5,ao=.6,tag='hat'); b0=H+A([0,.132,.056])*hk
        for q in(1,-1): ch.surf(sweep([b0,b0+A([q*.016,.014,-.020]),b0+A([q*.026,.014,-.065]),b0+A([q*.030,.006,-.105])],lambda t:.008+.010*t,lambda t:.005+0*t,up=(0,1,0)),6,7,SW['accent'],'head',minlod=1,tag='cloth')
        ch.surf(lambda U,V:b0+np.stack([np.sin(2*np.pi*U)*np.sin(np.pi*V)*.015,np.cos(2*np.pi*U)*np.sin(np.pi*V)*.012,np.cos(np.pi*V)*.015],-1),8,6,SW['accent'],'head',minlod=1,tag='cloth')
        sh_=capsdf(c,J,.0150)
        for p in ch.parts:
            if p['tag']!='hair' or p['W'][0,BI['queue']]>.5: continue
            r=p['P']-H; m=(r[:,2]>.050*hk)&(r[:,1]<.02); d=sh_(p['P']); g=grad(sh_,p['P']); m&=d>0; p['P'][m]-=(g*d[:,None])[m]
    if ht=='turban':
        sd=capsdf(c,J,.012)
        for q,(z0,dz,rr,ph0) in enumerate(((.046,.016,.0150,.0),(.066,-.004,.0160,1.7),(.086,.010,.0145,3.3))):
            def ring(U,V): l=2*np.pi*(U-.5); O=np.stack([0*l,0*l+H[1]+.016*hk,H[2]+(z0+dz*np.cos(l+ph0*.3))*hk],-1); D=np.stack([np.sin(l),-np.cos(l),0*l],-1); C_=ray(sd,O,D); a=2*np.pi*V; f=1+.045*np.cos(l*5+a*2+ph0)+.03*np.cos(l*9-a+ph0*2); return C_+D*(rr*.80*hk*f*np.cos(a)+.005)[...,None]+A([0,0,1])*(rr*1.05*hk*f*np.sin(a))[...,None]
            ch.surf(ring,48,8,R['HAT'],'head',mu=16,mv=4,ao=.8,torus=True,tag='hat')
        if c.get('crown'): ch.surf(capfn(capsdf(c,J,.0165),H,lambda l:.048*hk+0*l,lipd=.010),26,8,R['HAT'],'head',mu=12,ao=.7,tag='hat')
        b0=H+A([.030,.120,.050])*hk; ch.surf(sweep([b0,b0+A([.008,.012,-.030]),b0+A([.014,.010,-.075])],lambda t:.011+.006*t,lambda t:.005+0*t,up=(0,1,0)),6,5,R['HAT'],'head',minlod=1,tag='cloth')
        sh_=capsdf(c,J,.0150)
        for p in ch.parts:
            if p['tag']!='hair' or p['W'][0,BI['queue']]>.5: continue
            r=p['P']-H; m=(r[:,2]>.040*hk); d=sh_(p['P']); g=grad(sh_,p['P']); m&=d>0; p['P'][m]-=(g*d[:,None])[m]
    if ht=='tao':    # 廟祝的方巾
        sd=capsdf(c,J,.018); ch.surf(capfn(sd,H,lambda l:(.050+.014*np.cos(l))*hk,off=lambda l,v:(.012*(1-v)+.006*np.abs(np.cos(l*2))**4)*hk*ss(.12,.45,v),lipd=.016),36,14,R['HAT'],'head',vs=np.r_[np.linspace(0,.9,12),.94,1.],mu=18,ao=.7,tag='hat')
        for s in(1,-1): b0=H+A([s*.024,.122,.018])*hk; ch.surf(sweep([b0,b0+A([s*.004,.020,-.05]),b0+A([s*.010,.022,-.13]),b0+A([s*.012,.014,-.20])],lambda t:.012+.003*t,lambda t:.0035+0*t,up=(0,1,0)),6,7,SW['collar'],'head',minlod=1,tag='cloth')
        ch.surf(lambda U,V:ray(sd,H,A([[0,-math.cos(.56),math.sin(.56)]]))[0]+A([0,-.008,.0])+np.stack([np.cos(2*np.pi*U)*np.sin(np.pi*V)*.0105,np.cos(np.pi*V)*.0045,np.sin(2*np.pi*U)*np.sin(np.pi*V)*.0125],-1),8,5,SW['metal'],'head',minlod=1,tag='metal')
    if ht=='li':
        for p in ch.parts:
            if p['tag']!='hair' or p['W'][0,BI['queue']]>.5: continue
            q=(p['P']-hb)@tilt; r=np.hypot(q[:,0],q[:,1]); zm=Hh*(1-np.clip(r/Rr,0,1)**1.12)-.017; m=q[:,2]>zm; q[m,2]=zm[m]; p['P']=q@tilt.T+hb
    import props; props.add(ch,c,J,G,dict(bodyw=bodyw,H=H,hd=hd,torso=torso_fn,VH=VH))
    # ---- 五官貼片：貼在臉上的曲面，用貼圖換格
    if lod<2:
        e=.0011
        def deco(x0,x1,z0,z1):
            def fn(U,V): x=(x0+(x1-x0)*U)*hk; z=H[2]+(z0+(z1-z0)*V)*hk; O=np.stack([x,0*x+H[1],z],-1); P=ray(hd,O,np.broadcast_to(A([0,-1.,0]),O.shape),.16); return P+grad(hd,P)*e
            return fn
        F=[]
        for nm,q,nu,nv in(('eye',(-.080,.080,.050,-.030),18,9),('mouth',(-.030,.030,-.050,-.095),8,5)):
            n0=len(ch.parts); ch.surf(deco(*q),nu,nv,(0,0,1024,1024),'head',nfn=lambda U,V,P:fnorm(P),closed=False); F.append(ch.parts.pop())
        ch.face=F
    return ch
