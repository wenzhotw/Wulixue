import numpy as np, body as B, face as FC, cloth as K, math
from scipy.ndimage import map_coordinates
from cloth import ss,noise,cone,ell,smin,smax,boxd,part,sweep,curve,blobs
from face import lin
from mathutils.bvhtree import BVHTree
BONES=['hip','torso','head','queue','armL','armR','foreL','foreR','legL','legR','shinL','shinR']; BI={n:i for i,n in enumerate(BONES)}
class Char:
    def __init__(s): s.P=[]
    def add(s,q,W,ao=1.,tag=''):
        V,F,N,C=q
        if N is not None or tag=='eye':
            VV=np.array(V); c0=VV.mean(0); M=np.array(N) if N is not None else np.array(V)-c0-[0,.03,0]; F=[list(f) for f in F]; G=[]
            for f in F:
                P=VV[f] if len(f)<5 else VV[f[:3]]; k=np.cross(P[1]-P[0],P[2]-P[0]) if len(f)!=4 else np.cross(P[2]-P[0],P[3]-P[1]); G.append(f[::-1] if k@M[f].sum(0)<0 else f)
            F=G
        s.P.append([np.array(V),[list(f) for f in F],None if N is None else np.array(N),np.array(C,float),W(np.array(V)) if callable(W) else W,ao,tag])
def one(b): return lambda V:np.eye(len(BONES))[BI[b]][None].repeat(len(V),0)
def person(top='#33527f',pants='#cbb891',trim='#e9dcc0',sash='#8a3a2c',skin='#efc09c',lip='#c9806e',hair='#2a2320',iris='#7a4526',brow=None,hat='li',bag=True,queue=True,beard=None,bun=False,robe=False,skirt=False,shoes='#4a3a2e',male=.6,old=0.,weight=0.,face=None,eyek=1.5,headk=1.48,budget=1.,brush=False,sleeve=1.,fringe=False):
    ch=Char(); fc=dict(FC.SOFT); fc.update(face or {}); b=B.body(male=male,old=old,weight=weight,face=fc,headk=headk,eyek=eyek); V=b['V'];J=b['J']; ch.kw=dict(male=male,old=old,weight=weight,headk=headk,eyek=eyek); ch.fc=fc; U_='expression/units/asian/'; S_=V[:14000]; MO=[B.body(**ch.kw,face={**fc,**x})['V']-V for x in ({U_+'eye-left-closure':1.,U_+'eye-right-closure':1.},{U_+'mouth-corner-puller':.75,U_+'mouth-elevation':.25})]; ch.morphsrc=(V,MO); wt=b['wt']; Z=np.zeros
    wide=max(0,weight)
    # ---- 權重
    def limb(V,arms=True,legs=True):
        """衣服的權重：依離手臂軸、腿軸的位置分配"""
        n=len(V); W=Z((n,12)); z=V[:,2]
        for s,S in(('l','L'),('r','R')):
            sx=1 if s=='l' else -1; x=V[:,0]*sx
            if arms:
                sh,el,ha=J['sh'+s],J['el'+s],J['ha'+s]; ax=el-sh; t=((V-sh)@ax)/(ax@ax); a=ss(-.10,.30,t)*ss(-.010,.030,torso(V)+ss(1.10,1.22,z)*.012)*ss(.02,.06,x)*(1-ss(.022,.050,arm(V,s,0.,.06))); fx=ha-el; f=ss(-.035,.035,((V-el)@fx)/np.linalg.norm(fx))
                W[:,BI['arm'+S]]=a*(1-f); W[:,BI['fore'+S]]=a*f
        r=1-W.sum(1); lo=1-ss(.80,.93,z); W[:,BI['torso']]+=r*(1-lo); r=r*lo
        side=ss(-.07,.07,V[:,0]); k=(1-ss(.60,.87,z))*(.92 if not robe else .75) if legs else Z(n)
        kn=1-ss(J['knl'][2]-.03,J['knl'][2]+.05,z)
        for S,q in(('L',side),('R',1-side)): W[:,BI['leg'+S]]+=r*k*q*(1-kn*.6); W[:,BI['shin'+S]]+=r*k*q*kn*.6
        W[:,BI['hip']]+=r*(1-k); return W
    def legw(V):
        n=len(V); W=Z((n,12)); z=V[:,2]; side=ss(-.018,.018,V[:,0]); up=ss(J['hpl'][2]-.09,J['hpl'][2]+.05,z); kn=1-ss(J['knl'][2]-.05,J['knl'][2]+.05,z); W[:,0]=up
        for S,q in(('L',side),('R',1-side)): W[:,BI['leg'+S]]=(1-up)*q*(1-kn); W[:,BI['shin'+S]]=(1-up)*q*kn
        return W
    def skinw(V_):
        W=Z((len(V),12)); g=lambda k:wt([k]); neck=g('neck_01'); W[:,2]=g('head')+neck*.45; W[:,1]=neck*.55+g('spine_01')+g('spine_02')+g('spine_03')+g('clavicle_l')+g('clavicle_r'); W[:,0]=g('pelvis')
        for s,S in(('l','L'),('r','R')):
            W[:,BI['arm'+S]]=g('upperarm_'+s); W[:,BI['fore'+S]]=g('lowerarm_'+s)+g('hand_'+s)+sum(g(k) for k in b['fing'][s]); W[:,BI['leg'+S]]=g('thigh_'+s); W[:,BI['shin'+S]]=g('calf_'+s)+g('foot_'+s)+g('ball_'+s)
        t=W.sum(1); W[t<1e-6,2]=1; return W/W.sum(1,keepdims=True)
    tl,tu=[np.linalg.norm(B.target(f'mouth/mouth-{q}lip-volume-incr'),axis=1)[:13380] for q in('lower','upper')]; lipL=V[:13380][tl>.6*tl.max()].mean(0); lipU=V[:13380][tu>.6*tu.max()].mean(0); lm=V[:13380][(tl>.12*tl.max())|(tu>.12*tu.max())]; cor=lm[lm[:,0].argmax()]
    ei=[V[B.grp(f'helper-{s}-eye')] for s in 'lr']; ei=[((e.min(0)+e.max(0))/2,(e.max(0)-e.min(0))[0]/2) for e in ei]; lc=(lipL+lipU)/2
    nz=(ei[0][0]+ei[1][0])/2; nc=np.array([0,V[:13380][V[:13380,2]>1.33][:,1].min(),lc[2]*.55+nz[2]*.45]); K.KEEP[0]=lambda q:np.maximum((np.linalg.norm((q-nc)/[.026,.05,.030],axis=1)<1)*1.,np.maximum((np.linalg.norm((q-lc)/[cor[0]*1.25,.03,.020],axis=1)<1)*1.,sum((np.linalg.norm(q-e,axis=1)<r*1.28)&(np.abs(q[:,2]-e[2])<r*.85) for e,r in ei)))
    # ---- 軀幹輪廓（量身體再加鬆份）
    body=V[:13380]; Wb=skinw(V)[:13380]; core=body[(Wb[:,4]+Wb[:,5]+Wb[:,6]+Wb[:,7])<.25]
    class T: pass
    zs=np.linspace(.5,1.34,43); rx=[];fr=[];bk=[]
    for z in zs:
        q=core[(np.abs(core[:,2]-z)<.02)&(core[:,2]>0)]; q=q if len(q) else core[:1]*0; rx.append(np.abs(q[:,0]).max()); fr.append(-q[:,1].min()); bk.append(q[:,1].max())
    from scipy.ndimage import gaussian_filter1d as g1
    zc=np.clip(zs,.80,None); I=lambda a:np.interp(zc,zs,a); rx,fr,bk=[g1(I(a),2) for a in(rx,fr,bk)]
    nk=body[(np.abs(body[:,2]-1.300)<.022)&(np.abs(body[:,0])<.10)&(np.abs(body[:,1])<.10)]; nx=max(.064,np.abs(nk[:,0]).max()+.007); nf,nb=-nk[:,1].min(),nk[:,1].max(); ny=max(.066,(nf+nb)/2+.008); ny0=(nb-nf)/2
    L=.17 if robe else (.60 if not skirt else .66); belt=.93
    fl=lambda z:ss(belt-.02,L,z)*0+(1-ss(L-.02,belt-.02,z))
    T.rx=lambda z:np.interp(z,zs,rx)*1.0+.022+fl(z)*(.060 if not robe else .085)-.010*np.exp(-((z-belt)/.05)**2)
    T.fr=lambda z:np.interp(z,zs,fr)+.020+fl(z)*(.055 if not robe else .10)-.008*np.exp(-((z-belt)/.05)**2)
    T.bk=lambda z:np.interp(z,zs,bk)+.020+fl(z)*(.060 if not robe else .10)-.008*np.exp(-((z-belt)/.05)**2)
    shz=J['shl'][2]; shx=J['shl'][0]
    def torso(p,e=0.):
        z=p[...,2]; y=p[...,1]; a=T.rx(z)+e; bb=np.where(y<0,T.fr(z),T.bk(z))+e; q=np.sqrt((p[...,0]/a)**2+(y/bb)**2+1e-9); d=(q-1)*np.minimum(a,bb)*.95
        # 肩線：往脖子收
        cap=z-(1.300-.50*np.maximum(np.abs(p[...,0])-.045,0)-.10*np.abs(y)-.16*np.maximum(-y-.02,0))-e; return smax(d,cap,.05)
    cu=.088*sleeve; cz={}
    AX={}
    for s in 'lr': d=J['ha'+s]-J['el'+s]; AX[s]=(d/np.linalg.norm(d),J['ha'+s]-d/np.linalg.norm(d)*.030)
    def arm(p,s,e=0.,ext=0.):
        sh,el=J['sh'+s],J['el'+s]; sx=1 if s=='l' else -1; d,end=AX[s]; end=end+d*ext; d1,_=cone(p,sh+np.array([-sx*.022,0,-.012]),el,.060+wide*.02+e,.056+wide*.01+e); d2,t=cone(p,el,end,.056+wide*.01+e,cu*.9+e); return smin(d1,np.maximum(d2,(p-end)@d),.03)
    pleat=9
    hol=[1]
    def trunk(p):
        x,y,z=p[...,0],p[...,1],p[...,2]; th=np.arctan2(x,-y); d=torso(p); g=fl(z)
        n1=noise(np.stack([th,z*.6,z*0],-1),(5.2,9,1)); d=d-(.010*np.cos(th*pleat+n1*1.2+z*3)+.006*np.cos(th*pleat*1.9+2*n1))*g*ss(0,.5,g)*(1.0 if robe else .75)
        dt=d
        q=np.stack([x+.35*np.abs(z-belt)*np.sign(x),y,z*1.0+.45*np.abs(x)],-1); u=np.exp(-((z-belt-.055)/.055)**2); d=d-.0052*u*noise(q,(34,20,75),1)-.0038*np.exp(-((z-1.13)/.07)**2)*noise(np.stack([x*np.sign(x)+.8*(z-1.2),y,z],-1),(60,16,16),2)
        d=np.where((z<L+.17)&(hol[0]>0),smax(d,-(dt+.019),.004),d); return d
    def jacket(p):
        x,y,z=p[...,0],p[...,1],p[...,2]; d=trunk(p)
        for s in 'lr':
            a=arm(p,s); el=J['el'+s]; ha=J['ha'+s]; sx=1 if s=='l' else -1; w=np.exp(-((z-el[2])/.075)**2); f=np.sin((z-el[2])*95+noise(p,(22,22,14),0)*1.5+np.arctan2(x-el[0],-(y-el[1]))*1.0)
            a=a-.0052*w*f*(1+.4*np.sign(y-el[1]))-.0042*np.exp(-((z-ha[2]-.10)/.07)**2)*noise(np.stack([x,y,z],-1),(42,42,13),1)-.004*np.exp(-((z-shz+.09)/.06)**2)*noise(np.stack([x,y,z+.9*np.abs(x)],-1),(30,30,48),2)
            ad,ae=AX[s]; cav=arm(p,s,-.015,.05); cav=np.maximum(cav,-.10-(p-ae)@ad); a=smax(a,-cav,.006) if hol[0] else a; d=smin(d,a,.030)
        d=np.maximum(d,L-z); neck=np.sqrt((x/nx)**2+((y-ny0)/ny)**2)-1; d=smax(d,-np.maximum(neck*.06,1.27-z),.01); return d
    ct,cp,cr,ch_=lin(top),lin(pants),lin(trim),lin(hair)
    def shade(c,f=(26,26,10),k=.10): return lambda V:c[None]*(1+k*noise(V,f,0)*.6+k*.5*noise(V,(90,90,90),1))[:,None]
    X=.34+wide*.05
    jk=part(jacket,(-X,-.30,L-.03),(X,.30,1.35),shade(ct),int(6200*budget),rel=2); ch.add(jk,lambda V:limb(V),tag='cloth'); hol[0]=0; js_=part(jacket,(-X,-.30,L-.03),(X,.30,1.35),shade(ct),int(3000*budget),h=.007,rel=2); hol[0]=1; ch.alt={len(ch.P)-1:(js_[0],js_[1],js_[2],None,limb(js_[0]))}
    js=BVHTree.FromPolygons([tuple(v) for v in jk[0]],[list(f) for f in jk[1]]); tv,tf=K.surf(lambda p:np.maximum(trunk(p),L-p[...,2]),(-X,-.30,L-.02),(X,.30,1.33),.007); bj=BVHTree.FromPolygons([tuple(v) for v in tv],[tuple(int(i) for i in f) for f in tf])
    def on(th,z,o=.004):   # 貼在衣服表面的點
        d=np.array([math.sin(th),-math.cos(th),0]); o_=tuple(d*.6+np.array([0,0,z])); h=bj.ray_cast(o_,tuple(-d)); g=js.ray_cast(o_,tuple(-d)); h=g if g[0] and h[0] and -.002<h[3]-g[3]<.035 else h; return (np.array(h[0]) if h[0] else d*.2+np.array([0,0,z]))+d*o
    # 滾邊：大襟、下襬、立領、袖口
    E=[on(t,z) for t,z in((-.0,1.262),(-.22,1.225),(-.55,1.175),(-.9,1.12),(-1.18,1.06),(-1.32,1.0),(-1.34,.955))]; ch.add(sweep(curve(E,5),(.0105,.0042),cr,6,up=(0,-1,0)),limb)
    if L<belt: E=[on(t,z) for t,z in((-1.30,.90),(-1.22,.82),(-1.16,.72),(-1.12,L+.012))]; ch.add(sweep(curve(E,4),(.0095,.004),cr,6,up=(0,-1,0)),limb)
    ch.add(sweep([on(2*math.pi*i/56,L+.012,.001) for i in range(57)],(.006,.012),cr,6,False),limb)
    col=[np.array([math.sin(t)*(nx+.002),-math.cos(t)*(ny+.002)+ny0,1.296-.013*math.cos(t)]) for t in np.linspace(-math.pi*.0,2*math.pi,33)]; ch.add(sweep(col,(.0065,.021),cr,8,False),one('torso'))
    for s,S in(('l','L'),('r','R')):
        ad,ae=AX[s]; c=ae-ad*.013; u1=np.cross(ad,[0,1,0]); u1/=np.linalg.norm(u1); u2=np.cross(ad,u1); r=[]
        for i in range(29):
            t=2*math.pi*i/28; d=u1*math.cos(t)+u2*math.sin(t); h=js.ray_cast(tuple(c+d*.2),tuple(-d),.2); r.append((np.array(h[0]) if h[0] and np.linalg.norm(np.array(h[0])-c)<.13 else c+d*cu*.9)+d*.0015)
        ch.add(sweep(r,(.0055,.013),cr,6,False,up=tuple(ad)),one('fore'+S))
    for t,z in((-.12,1.243),(-.62,1.163),(-1.22,1.045)):   # 盤扣
        p=on(t,z,.010); d=np.array([math.sin(t),-math.cos(t),0]); u=np.cross([0,0,1],d); g=lin('#e2b558'); ch.add(blobs([(p+d*.004,(.0075,)*3,np.eye(3),g)],8,5),limb); ch.add(sweep(curve([p-u*.026,p-u*.012+[0,0,.004],p,p+u*.012-[0,0,.004],p+u*.026],2),(.0028,.0028),cr*.8,5),limb)
    # 腰帶與垂穗
    cs=lin(sash); ch.add(sweep([on(2*math.pi*i/48,belt-.012+.004*math.sin(3*i/48*2*math.pi),.001) for i in range(49)],(.010,.024),cs,8,False),lambda V:one('hip')(V)*.5+one('torso')(V)*.5,tag='sash')
    p=on(.42,belt-.01,.012); ch.add(blobs([(p,(.021,.014,.019),np.eye(3),cs*1.1)],9,6),one('hip'))
    for dx,dz in((-.012,-.19),(.020,-.155)): q=[p+[0,-.002,-.005],p+[dx*.6,-.012,dz*.35],p+[dx*1.2,-.016,dz*.75],p+[dx*1.6,-.012,dz]]; ch.add(sweep(curve(q,3),np.linspace([.011,.004],[.019,.0045],12),cs,6,up=(0,-1,0)),lambda V:one('hip')(V)*.7+one('legL')(V)*.3)
    # ---- 褲子
    PZ=.165 if not skirt else .13
    if not robe:
        def tr(p,e=0.):
            d=None
            for s in 'lr':
                hp,kn,an=J['hp'+s],J['kn'+s],J['an'+s]; sx=1 if s=='l' else -1; a,_=cone(p,hp+np.array([-sx*.004,.004,.0]),kn,.092+wide*.02+e,.079+e); q=an+np.array([0,.004,PZ-an[2]]); c,_=cone(p,kn,q,.079+e,.086+(.02 if skirt else 0)+e); a=smin(a,c,.03); d=a if d is None else smin(d,a,.012)
            return smin(d,ell(p,(0,.006,.84),(.135+wide*.04,.094+wide*.05,.09)),.05)
        def trs(p):
            z=p[...,2]; d=tr(p); kz=J['knl'][2]
            sg=np.where(p[...,0]>0,1,-1); kx=p[...,0]*sg-J['knl'][0]; ang=np.arctan2(kx,-(p[...,1]-J['knl'][1]))
            d=d-.0062*np.exp(-((z-kz+.02)/.075)**2)*np.sin(z*82+ang*1.3+noise(p,(18,18,10),0)*1.6)-.0065*np.exp(-((z-PZ-.055)/.05)**2)*np.sin(z*105+noise(p,(20,20,9),1)*2.0+ang)-.004*noise(p,(38,38,9),2)*ss(PZ,.6,z)
            d=smax(d,-np.maximum(tr(p,-.016),z-PZ-.10),.006) if hol[0] else d; return np.maximum(d,PZ-z)
        tq=part(trs,(-.27,-.20,PZ-.02),(.27,.22,.96),shade(cp,k=.12),int(3600*budget)); zt=L+.13; tq=(tq[0],[f for f in tq[1] if tq[0][f][:,2].mean()<zt],tq[2],tq[3]); ch.add(tq,legw,tag='cloth'); hol[0]=0; t2=part(trs,(-.27,-.20,PZ-.02),(.27,.22,.96),shade(cp,k=.12),int(1700*budget),h=.007); hol[0]=1; t2f=[f for f in t2[1] if t2[0][f][:,2].mean()<zt]; ch.alt[len(ch.P)-1]=(t2[0],t2f,t2[2],None,legw(t2[0]))
    # ---- 鞋：布面、白底
    for s,S in(('l','L'),('r','R')):
        an,to=J['an'+s],J['to'+s]; d=(to-an)*[1,1,0]; d/=np.linalg.norm(d); sd=np.cross([0,0,1],d); h0=an*[1,1,0]-d*.028; R=np.stack([sd,-d,[0,0,1]],1)
        def shoe(p,h0=h0,R=R):
            q=(p-h0)@R; u=-q[...,1]; w=.036+.010*ss(0,.12,u)-.012*ss(.13,.2,u); a=np.sqrt((q[...,0]/w)**2+((u-.072)/.112)**2+1e-9)-1; base=np.maximum(a*.036,np.abs(q[...,2]-.011)-.011); up=np.sqrt((q[...,0]/(w*.93))**2+((u-.070)/.104)**2+(np.maximum(q[...,2]-.012,0)/(.075-.042*ss(.03,.13,u)))**2+1e-9)-1; up=np.maximum(up*.034,.012-q[...,2]); hole=np.sqrt((q[...,0]/.031)**2+((u-.035)/.045)**2)-1; up=np.maximum(up,-np.maximum(hole*.03,.045-q[...,2])); return smin(base,up,.004)
        csx,csw=lin(shoes),lin('#e8dfca'); lo=np.minimum(h0,h0+d*.2)-.07; hi=np.maximum(h0,h0+d*.2)+.07; lo[2]=-.008;hi[2]=.11
        ch.add(part(shoe,lo,hi,lambda V:np.where((V[:,2]<.0185)[:,None],csw,csx),int(520*budget),h=.004),one('shin'+S))
    # ---- 皮膚：只留露出來的部分
    Cs=FC.skin(b,skin,lip); im=Z(len(V)); bq=BVHTree.FromPolygons([tuple(v) for v in V[:13380]],B.faces('body'))
    for i in np.where((np.abs(V[:13380,0])<cor[0]*1.05)&(V[:13380,2]-lc[2]>-.035)&(V[:13380,2]-lc[2]<.010)&(V[:13380,1]<lc[1]+.12))[0]:   # 從正面看不到的才是口腔
        h=bq.ray_cast((V[i,0],-.6,V[i,2]),(0,1,0)); im[i]=1. if h[0] and V[i,1]>h[0][1]+.0032 else 0.
    Cs=Cs*(1-im[:,None])+lin('#5e201d')*im[:,None]; F=B.faces('body'); el=min(J['hal'][2],J['har'][2])+.10
    def vis(f): q=V[f]; m=q.mean(0); return (m[2]>1.262 and abs(m[0])<.058+(m[2]>1.32)*.2) or (abs(m[0])>.13 and m[2]<el and m[2]>.45 and abs(m[0])>abs(J['hpl'][0])+.12) or (m[2]<PZ+.12 and m[2]>.045)
    F=[f for f in F if vis(f)]; u=np.unique(np.concatenate(F)); mp=-np.ones(len(V),int); mp[u]=np.arange(len(u)); Ws=skinw(V)
    Vs=V[u]; Fs=[[mp[i] for i in f] for f in F]
    hd=lambda f:Vs[f][:,2].mean()>1.2
    for sel,keep in((lambda f:hd(f),int(5600*max(budget,.80))),(lambda f:not hd(f),int(2400*budget))):
        q,wq=K.decim(Vs,[f for f in Fs if sel(f)],Cs[u],Ws[u],keep)
        if keep==int(5600*max(budget,.80)):   # 臉的法線往球面靠攏，卡通明暗才乾淨
            hcen=np.array([0,-.03,V[B.grp('helper-l-eye')][:,2].mean()-.01]); r_=q[0]-hcen; r_/=np.linalg.norm(r_,axis=1,keepdims=True); m=(ss(.20,.10,np.abs(q[0][:,2]-hcen[2]))*ss(.02,-.05,q[0][:,1])*(.62 if old<.5 else .66))[:,None]; nn=q[2]*(1-m)+r_*m; q=(q[0],q[1],nn/np.linalg.norm(nn,axis=1,keepdims=True),q[3])
        ch.add(q,wq,ao=.30 if keep==int(5600*max(budget,.80)) else .7,tag='face' if keep==int(5600*max(budget,.80)) else 'skin')
    bs=BVHTree.FromPolygons([tuple(v) for v in V[:13380]],B.faces('body')); cb=lin(brow or hair)*.8
    ec={}
    for s in 'lr':
        e=V[B.grp(f'helper-{s}-eye')]; c=(e.min(0)+e.max(0))/2; ex=e.max(0)-e.min(0); r=ex[0]/2; sx=1 if s=='l' else -1; ec[s]=(c,r)
        a,C,Fe=FC.ball(np.zeros(3),1.,(sx*.05,-1,-.015),iris,ir=.66,pr=.31,nu=20); a=a*np.array([ex[0],ex[1],ex[2]])/2*.998+c; k=[f for f in Fe if a[f].mean(0)[1]<c[1]+.2*r]; ch.add((a,k,None,C),one('head'),ao=0,tag='eye')
        i=B.grp(f'helper-{s}-eyelashes-1'); i2=B.grp(f'helper-{s}-eyelashes-2'); z1,z2=V[i][:,2].mean(),V[i2][:,2].mean(); n_,i=('1',i) if z1>z2 else ('2',i2); q={int(j):n for n,j in enumerate(i)}; Fl=[[q[j] for j in f] for g,f in B.F0 if g==f'helper-{s}-eyelashes-{n_}']; ch.add((V[i]+[0,-.0006,0],Fl+[f[::-1] for f in Fl],None,np.tile(lin('#1d1416'),(len(i),1))),one('head'),ao=0,tag='lash')
        P=[];R=[]
        for t in np.linspace(0,1,9):
            x=c[0]+sx*r*(-1.0+2.45*t); z=c[2]+r*(1.80+.30*math.sin(math.pi*min(1,t*1.05))-.22*t); h=bs.ray_cast((x,-.6,z),(0,1,0)); P.append(np.array(h[0])+[0,-.0005,0]); q=.0050*(math.sin(math.pi*(.14+.84*t)))**.7*(1.2-.5*t)*(1.5 if old>.5 else 1); R.append((q,.0022))
        ch.add(sweep(P,np.array(R),cb,6,up=(0,1,0)),one('head'),ao=0,tag='brow')
    # ---- 頭髮
    hv=V[:13380][Ws[:13380,2]>.9]; top_=hv[:,2].max(); hc=np.array([0,(hv[:,1].min()+hv[:,1].max())/2+.004,top_-.125]); hr=np.array([hv[np.abs(hv[:,2]-hc[2])<.02][:,0].max(),(hv[:,1].max()-hv[:,1].min())/2,.125]); eyz=ec['l'][0][2]; fy=hv[:,1].min()
    skull=hv[(hv[:,2]>eyz+.01)]; hw=np.abs(skull[:,0])[(skull[:,2]>eyz+.05)].max(); by=hv[:,1].max(); qb=np.array([0,by-.008,eyz-.030]); J['qb']=qb
    if hair:
        from scipy.spatial import cKDTree
        sk=V[:13380]; Fk=[f for f in B.faces('body') if sk[f].mean(0)[2]>1.33]; bk_=BVHTree.FromPolygons([tuple(v) for v in sk],Fk)
        g0=np.array([-hw-.05,fy-.03,eyz-.13]); g1_=np.array([hw+.05,by+.05,top_+.05]); hs=.0055; nn=np.ceil((g1_-g0)/hs).astype(int)+1; D=np.zeros(nn,np.float32)
        for i in range(nn[0]):
            for j in range(nn[1]):
                for k in range(nn[2]):
                    p=g0+np.array([i,j,k])*hs; h=bk_.find_nearest(tuple(p)); v=p-np.array(h[0]); D[i,j,k]=np.linalg.norm(v)*(1 if v@np.array(h[1])>0 else -1)
        def hairf(p):
            d=map_coordinates(D,np.moveaxis((p-g0)/hs,-1,0),order=1,mode='nearest'); x,y,z=p[...,0],p[...,1],p[...,2]
            v=p-qb; ph=np.arctan2(x,(z-qb[2])+.02); lines=np.cos(ph*30+noise(p,(12,12,12),0)*.9)*.5+np.cos(ph*13)*.5
            t=.0125+.010*ss(eyz+.02,top_,z)+.0024*lines
            # 髮際線：額頭、鬢角、耳後
            ax=np.abs(x); hl=eyz+((.070 if fringe or not hat else .096) if hat in('li',None) else .125 if hat!='scarf' else .098)-z+.004*np.cos(ax*70); edge=smin(hl,fy+.088-y,.02); face=-ell(p,(0,fy+.0,eyz-.045),(hw*1.02,.092,.112)); ear=-ell(np.stack([ax,y,z],-1),(hw*1.02,hc[1]+.012,eyz-.040),(.050,.040,.056)); nape=(eyz-.082+.030*ss(.01,hw,ax))-z
            if hat: d=smax(d,z-(eyz+.085+(.045 if hat=='li' else .002))+t,.004)
            return smax(smax(smax(smax(smax(d-t,edge,.012),face,.012),ear,.010),nape,.014),-(d+.004),.003)
        hs2=lambda V:(ch_[None]*(1+.55*np.cos(np.arctan2(V[:,0],V[:,2]-qb[2]+.02)*30)*.5+.9*ss(top_-.10,top_-.02,V[:,2])*.35)[:,None])
        ch.add(part(hairf,g0+hs,g1_-hs,hs2,int(2600*budget),h=.0045,rel=2,keep=1),one('head'),ao=.8,tag='hair')
        # 額前與鬢邊的髮束
        def lock(P,r): P=curve(P,3); n=len(P); ch.add(sweep(P,np.array([(r*math.sin(math.pi*(.18+.80*i/(n-1)))**.8,r*.42*math.sin(math.pi*(.18+.80*i/(n-1)))**.8) for i in range(n)]),np.array([ch_*(1.25-.5*i/n) for i in range(n)]),7,up=(0,-1,0)),one('head'),ao=.4,tag='hair')
        def hp(x,z,o=.006): h=bs.ray_cast((x,-.6,z),(0,1,0)); return np.array(h[0])+[0,-o,0]
        if fringe:
            for x0,x1,z1,r in((-.055,-.082,.030,.017),(-.028,-.060,.040,.018),(-.004,-.028,.045,.017),(.018,.012,.047,.016),(.040,.060,.040,.018),(.062,.088,.026,.016)): k=headk/1.42; x0*=k;x1*=k; lock([hp(x0*.8,eyz+.108*k,.012),hp(x0*1.05,eyz+.085*k,.017),hp((x0+x1)/2,eyz+.062*k,.014),hp(x1,eyz+z1*k,.006)],r*k)
        for sx in(1,-1):
            e=hw*1.0; y=hc[1]-.040; lock([(sx*e*.93,y,eyz+.06),(sx*e*1.05,y-.006,eyz+.03),(sx*e*1.03,y-.012,eyz-.01),(sx*e*.95,y-.014,eyz-.048)],.014)
        if queue:
            L_=[];n=20
            for i in range(n):
                u=i/(n-1); z=qb[2]-.03-u*.50; y=qb[1]+.030+.040*math.sin(min(1,u*2)*math.pi/2)-.022*u; r=.0255*(1-.42*u)*(1.0 if i else .8)
                sg=1 if i%2 else -1; a=sg*.62; R=B.rot([0,1,0],a); L_.append(((sg*r*.42,y,z),(r*.80,r*.80,r*1.30),R,ch_*(1.15 if sg>0 else .95)))
            ch.add(blobs(L_,9,7),one('queue'),ao=.6); q=L_[-1][0]; cc=lin('#b5342a'); ch.add(blobs([((0,q[1],q[2]-.018),(.017,.017,.012),np.eye(3),cc)],9,5),one('queue')); ch.add(sweep(curve([(0,q[1],q[2]-.02),(0,q[1]-.004,q[2]-.06),(0,q[1]-.010,q[2]-.11)],3),np.linspace([.012,.012],[.004,.004],9),cc*.9,7),one('queue')); ch.add(blobs([((0,qb[1]+.018,qb[2]-.006),(.030,.026,.024),np.eye(3),ch_)],10,7),one('head'))
        if bun: ch.add(blobs([((0,by-.02,top_-.012),(.052,.048,.042),np.eye(3),ch_*1.1),((0,by-.0,top_-.045),(.060,.03,.03),np.eye(3),ch_)],14,10),one('head')); ch.add(sweep([(-.085,by-.02,top_-.01),(.085,by-.025,top_+.0)],.0045,lin('#e2b558'),7),one('head')); ch.add(blobs([((.09,by-.025,top_),(.013,)*3,np.eye(3),lin('#c0402f'))],8,6),one('head'))
    if beard:
        cbz=lin(beard); ry=lambda x,z:(lambda h:h[0][1] if h[0] else lipL[1])(bs.ray_cast((x,-.6,z),(0,1,0))); z0=lipL[2]-.011; ln=.125 if old>.5 else .085; yc=ry(0,z0-.018); cx=cor[0]; ycor=ry(cx*1.05,cor[2]); jw=cx*1.75; yj=ry(jw,z0+.004)
        def bf(p):   # 山羊鬍：從下唇底、沿下巴長出來，往下收尖
            x,y,z=p[...,0],p[...,1],p[...,2]; t=np.clip((z0-z)/ln,0,1); wv=x+.004*np.sin(t*5+1)*t; hw_=cx*1.18*(1-t)**.62*(1-.10*np.sin(t*9))+.0015; dp=.017*(1-t)**.55+.0015; yy=yc+.007-.016*np.sin(t*1.9)+.012*t*t
            d=(np.sqrt((wv/hw_)**2+((y-yy)/dp)**2+1e-9)-1)*np.minimum(hw_,dp); d=np.maximum(d,np.maximum(z-z0-.004+.9*np.maximum(np.abs(x)-cx*.55,0)*-1,z0-ln-z))
            for sx in(1,-1): q,_=cone(p,(sx*cx*.7,yc+.006,z0-.016),(sx*jw,yj+.004,z0+.012),.011,.004); d=smin(d,q,.016)
            ang=np.arctan2(wv,.03+.0*t)*1.; return d-.0017*np.cos(wv/(hw_+.004)*15+noise(np.stack([x,y,z*.25],-1),(60,20,30),0)*1.1)*ss(0,.12,t+.05)
        def mf(p):   # 八字鬍：人中兩側往嘴角垂，露出嘴唇
            d=None; e=.030 if old>.5 else .016; zt_=lipU[2]+.0085
            for sx in(1,-1):
                P=[(sx*.0035,ry(sx*.004,zt_)-.001,zt_),(sx*cx*.62,ry(sx*cx*.62,zt_-.002)-.0015,zt_-.002),(sx*cx*1.14,ycor-.002,cor[2]-.002),(sx*cx*1.24,ycor+.002,cor[2]-.004-e)]; r=(.0044,.0060,.0046,.0014)
                for i in range(3): q,_=cone(p,P[i],P[i+1],r[i],r[i+1]); d=q if d is None else smin(d,q,.004)
            return d-.0007*np.cos((np.abs(p[...,0])*.5+p[...,2])*900)
        sh_=lambda V:cbz*(1.02+.16*np.cos(V[:,0]*420)*ss(0,.3,(z0-V[:,2])/ln))[:,None]
        ch.add(part(bf,(-jw-.02,min(yc,yj)-.05,z0-ln-.006),(jw+.02,yj+.03,z0+.03),sh_,int(1500*budget),h=.0024,rel=1,keep=1),one('head'),ao=.35,tag='beard')
        ch.add(part(mf,(-cx*1.24-.01,lipU[1]-.02,cor[2]-.045),(cx*1.24+.01,ycor+.03,lipU[2]+.022),lambda V:np.tile(cbz*1.03,(len(V),1)),int(700*budget),h=.0018,rel=1),one('head'),ao=.25,tag='beard')
    # ---- 帽子
    def lathe(pr,col,n=40,c=(0,0),jit=None,inside=False):
        Vv=[];Ff=[];Cc=[];m=len(pr)
        for j,(r,z) in enumerate(pr):
            for i in range(n): t=2*math.pi*i/n; Vv.append([c[0]+math.sin(t)*r,c[1]-math.cos(t)*r,z]); Cc.append(np.array(col)*(jit(i,j,t) if jit else 1))
        for j in range(m-1):
            for i in range(n): f=[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i]; Ff.append(f[::-1] if inside else f)
        return np.array(Vv),Ff,None,np.array(Cc)
    hz=eyz+.085; cy=hc[1]+.004
    if hat=='li':
        R0=hw*2.25; H=.165; pr=[(R0*(1-u),hz-.006+H*(u**.93)+.004*math.sin(u*40)) for u in np.linspace(0,.985,15)]; st='#dcbb74'
        ch.add(lathe(pr,lin(st),48,(0,cy),lambda i,j,t:(1.10 if (i+j)%4<2 else .86)*(1.06 if (i-j)%4<2 else .94)*(.93+.07*math.cos(j))),one('head'),tag='hat'); ch.add(lathe([(r*.975,z-.013) for r,z in pr],lin('#9a7a45'),32,(0,cy),lambda i,j,t:1.05 if i%4<2 else .85,True),one('head'),tag='hat')
        rim=[(math.sin(t)*R0,cy-math.cos(t)*R0,hz-.008) for t in np.linspace(0,2*math.pi,49)]; ch.add(sweep(rim,.0062,lin('#8a6538'),6,False),one('head')); k=8; ch.add(sweep([(math.sin(t)*pr[k][0]*1.004,cy-math.cos(t)*pr[k][0]*1.004,pr[k][1]+.001) for t in np.linspace(0,2*math.pi,41)],(.0035,.0085),lin('#a03a2c'),6,False),one('head')); ch.add(blobs([((0,cy,hz+H+.002),(.014,.014,.012),np.eye(3),lin('#8a6538'))],9,6),one('head'))
        for sx in(1,-1):   # 帽帶
            Q=[(sx*hw*1.02,hc[1]-.012,hz-.0),(sx*hw*1.08,hc[1]-.016,eyz-.03),(sx*hw*.80,hc[1]-.045,eyz-.105),(sx*.012,J['neck'][1]-.085,eyz-.150)]; ch.add(sweep(curve(Q,4),.0032,lin('#a03a2c'),5),one('head'),ao=0)
    if hat=='cap':
        pr=[(hw*1.12,hz-.010),(hw*1.14,hz+.018),(hw*1.10,hz+.05),(hw*.92,hz+.082),(hw*.55,hz+.103),(.004,hz+.110)]; cc=lin('#26242e'); ch.add(lathe(pr,cc,36,(0,cy),lambda i,j,t:1.25 if i%6==0 else 1.),one('head'),tag='hat'); ch.add(sweep([(math.sin(t)*hw*1.135,cy-math.cos(t)*hw*1.135,hz+.004) for t in np.linspace(0,2*math.pi,37)],(.004,.015),lin('#3a3340'),6,False),one('head')); ch.add(blobs([((0,cy,hz+.120),(.016,.016,.014),np.eye(3),lin('#c0402f')),((0,cy-hw*1.145,hz+.012),(.011,.006,.013),np.eye(3),lin('#7fb89a'))],10,7),one('head'))
    if hat=='tao':
        pr=[(hw*1.10,hz-.012),(hw*1.13,hz+.03),(hw*1.06,hz+.075),(hw*.9,hz+.085),(.004,hz+.087)]; cc=lin('#27304e'); ch.add(lathe(pr,cc,36,(0,cy)),one('head'),tag='hat'); ch.add(sweep([(math.sin(t)*hw*1.12,cy-math.cos(t)*hw*1.12,hz) for t in np.linspace(0,2*math.pi,37)],(.004,.013),lin('#c9a24a'),6,False),one('head')); ch.add(blobs([((0,cy-hw*1.13,hz+.022),(.014,.006,.018),np.eye(3),lin('#8fd0b0'))],10,7),one('head'))
    if hat=='scarf':
        cc=lin('#c9563a')
        def sc(p):
            z=p[...,2]; d=ell(p,(0,cy+.004,hz-.0),(hw*1.16,(by-fy)/2*1.10,.108)); d=np.maximum(d,(hz-.008-.09*ss(hc[1]-.05,by,p[...,1]))-z); d=d-.0032*noise(np.stack([p[...,0],p[...,1],z+.5*p[...,1]],-1),(16,16,60),1); return smin(d,ell(p,(0,by+.012,eyz-.0),(.042,.028,.032)),.03)
        ch.add(part(sc,(-hw-.05,fy-.05,eyz-.12),(hw+.05,by+.06,top_+.05),lambda V:cc*(1+.10*noise(V,(30,30,30),0))[:,None]*np.where((np.abs(((V[:,2]*28)%1)-.5)<.10)[:,None],1.5,1.),int(1300*budget)),one('head'),tag='hat')
        for sx in(1,-1): ch.add(sweep(curve([(sx*.01,by+.03,eyz-.005),(sx*.035,by+.05,eyz-.05),(sx*.045,by+.045,eyz-.12)],3),np.linspace([.010,.005],[.024,.005],9),cc,6,up=(0,1,0)),one('head'))
    # ---- 書袋、背帶、畫卷
    if bag:
        ba=bj
        def loop(u0):   # 右肩斜到左腰的整圈背帶
            n=np.array([.83,0,.557]); n/=np.linalg.norm(n); c=np.array([.045,.0,1.07]); a=np.array([0,-1.,0]); b2=np.cross(n,a); P=[]
            for t in np.linspace(0,2*math.pi,49):
                d=a*math.cos(t)+b2*math.sin(t); h=js.ray_cast(tuple(c+d*.5),tuple(-d)); h=h if h[0] and h[0][0]<.19+wide*.05 else ba.ray_cast(tuple(c+d*.5),tuple(-d)); P.append((np.array(h[0]) if h[0] else c+d*.18)+d*.007)
            P=np.array(P[:-1]); from scipy.ndimage import gaussian_filter1d as g; P=g(P,1.0,axis=0,mode='wrap'); return np.r_[P,P[:1]]
        lp=loop(0); ch.add(sweep(lp,(.0165,.0042),lin('#8a5530'),6,False,up=(.83,0,.557)),lambda V:limb(V,arms=False,legs=False),tag='strap')
        bx=T.rx(np.array([.80]))[0]+.045; R=B.rot([0,0,1],.0); cbg,cfl=lin('#b77a42'),lin('#8f5a31')
        def bagf(p): z=p[...,2]; d=boxd(p,(bx,.005,.775),(.036,.100,.085),.022); d=d-.005*np.exp(-((z-.72)/.05)**2)*np.cos(p[...,1]*22); fp=boxd(p,(bx+.006,.005,.822),(.040,.106,.048),.014); return np.minimum(d,fp)
        ch.add(part(bagf,(bx-.07,-.14,.66),(bx+.07,.15,.90),lambda V:np.where((V[:,2]>.776)[:,None],cfl,cbg)*(1+.10*noise(V,(40,40,40),0))[:,None],int(900*budget),h=.005),lambda V:one('hip')(V)*.8+one('legL')(V)*.2)
        g=lin('#e2b558'); ch.add(blobs([((bx+.047,.005,.785),(.007,.013,.013),np.eye(3),g)],10,6),lambda V:one('hip')(V)*.8+one('legL')(V)*.2)
        # 畫卷：斜背在背後
        yb=np.interp(1.05,zs,bk)+.080; a=np.array([-.205,yb-.006,.865]); c=np.array([.185,yb+.004,1.270]); d=(c-a)/np.linalg.norm(c-a); pc=lin('#eee3c6'); ts=np.linspace(0,1,9); ch.add(sweep([a+(c-a)*t for t in ts],.0385,np.array([pc*(1 if i%8 else .85) for i in range(9)]),18,up=(0,1,0)),one('torso'))
        rd,wd=lin('#a8352a'),lin('#6d4326')
        for t in(.30,.70): q=a+(c-a)*t; ch.add(sweep([q-d*.011,q+d*.011],.0415,rd,18,up=(0,1,0)),one('torso'))
        for q,e in((a,-1),(c,1)): ch.add(sweep([q,q+d*e*.010,q+d*e*.012,q+d*e*.034,q+d*e*.040],np.array([.030,.030,.020,.020,.012]),wd,14,up=(0,1,0)),one('torso'))
    ch.J=J; ch.eyz=eyz; return ch
LODS=dict(hero=(18000,8000,2500),npc=(11500,4800,1600))
def lods(ch,hero):
    """三級精細度：臉和眼睛優先保留，遠的版本拿掉看不見的小零件"""
    from scipy.spatial import cKDTree
    V,F,N,C,W,pid,tags=finish(ch); out=[]; tri=lambda F:sum(len(f)-2 for f in F); parts=[]
    fo=np.array([pid[f[0]] for f in F])
    for k in range(pid.max()+1):
        i=np.where(pid==k)[0]; mp={int(a):j for j,a in enumerate(i)}; parts.append((V[i],[[mp[int(q)] for q in F[t]] for t in np.where(fo==k)[0]],N[i],C[i],W[i]))
    def alt(k,q):
        if k not in ch.alt: return q
        v,f,n,_,w=ch.alt[k]; f=[list(x) for x in f]; f=[x[::-1] if np.cross(v[x[1]]-v[x[0]],v[x[2]]-v[x[0]])@n[x].sum(0)<0 else x for x in f]; w=np.where(w<.02,0,w); w=w/w.sum(1,keepdims=True)
        t=cKDTree(np.c_[q[0],q[2]*.02]); return v,f,n,q[3][t.query(np.c_[v,n*.02])[1]],w
    for lv,T in enumerate(LODS['hero' if hero else 'npc']):
        P=[(q if lv==0 else alt(k,q),t) for k,(q,t) in enumerate(zip(parts,tags)) if not(lv==2 and t in('eye','lash','brow') and False) and not(lv==2 and tri(q[1])<170 and t=='')]
        wgt=[{'face':(2.6,1.6,1.)[lv],'eye':(1.8,1.,.5)[lv],'lash':1.6,'brow':1.6,'cloth':(1.45,1.1,1.)[lv],'sash':(1.,1.8,6.)[lv],'beard':(1.,.8,.6)[lv],'hat':(1.,1.3,2.)[lv]}.get(t,1.) for q,t in P]; n=[tri(q[1]) for q,_ in P]; k=.5
        for _ in range(30): k*=(T/max(1,sum(a*min(1,k*w) for a,w in zip(n,wgt))))**.9
        R=[q if t=='lash' and lv<2 else K.shrink(q,min(1,k*w),lv==0 and t=='face')[0] for (q,t),w in zip(P,wgt)]; o=0; G=[]
        for r in R: G+=[[int(i)+o for i in f] for f in r[1]]; o+=len(r[0])
        Vv,Nn,Cc,Ww=[np.concatenate([r[j] for r in R]) for j in(0,2,3,4)]; L=dict(V=Vv,F=G,N=Nn,C=Cc,W=Ww)
        if lv==0:   # 表情位移：皮膚與睫毛從原始人體查最近點
            src,MO=ch.morphsrc; sn=np.zeros_like(src)
            for f in B.faces('body'): sn[f]+=np.cross(src[f[2]]-src[f[0]],src[f[3]]-src[f[1]])
            sn/=np.linalg.norm(sn,axis=1,keepdims=True)+1e-12; sel=np.r_[0:13380,B.grp('helper-l-eyelashes-1'),B.grp('helper-l-eyelashes-2'),B.grp('helper-r-eyelashes-1'),B.grp('helper-r-eyelashes-2')]; o=0; ds=[np.zeros_like(Vv) for _ in MO]
            for r,(_,t) in zip(R,P):
                m=len(r[0])
                if t in('face','lash') and m:
                    s=sel[:13380] if t=='face' else sel[13380:]; fn=np.zeros_like(r[0])
                    for f in r[1]: fn[f]+=np.cross(r[0][f[1]]-r[0][f[0]],r[0][f[2]]-r[0][f[0]])
                    fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12; h=.016 if t=='face' else 0; d,i=cKDTree(np.c_[src[s],sn[s]*h]).query(np.c_[r[0],fn*h],k=2); w=1/(d**2+1e-9); w/=w.sum(1,keepdims=True)
                    for a,M in zip(ds,MO): a[o:o+m]=(M[s][i]*w[...,None]).sum(1)
                o+=m
            L['M']=ds
        out.append(L)
    return out
def finish(ch,rays=14,dist=.22):
    """合併、補法線、烘焙環境遮蔽"""
    from mathutils import Vector
    V=[];F=[];N=[];C=[];W=[];A=[];o=0;pid=[];tags=[]
    for v,f,n,c,w,ao,tag in ch.P:
        pid.append(np.full(len(v),len(tags))); tags.append(tag)
        if n is None:
            n=np.zeros_like(v)
            for q in f:
                p=v[q]; k=np.cross(p[1]-p[0],p[-1]-p[0]) if len(q)==3 else np.cross(p[2]-p[0],p[3]-p[1]); n[q]+=k
            n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        V.append(v);N.append(n);C.append(c);W.append(w);A.append(np.full(len(v),ao));F+=[[i+o for i in q] for q in f];o+=len(v)
    V,N,C,W,A=map(np.concatenate,(V,N,C,W,A)); bv=BVHTree.FromPolygons([tuple(p) for p in V],F); r=np.random.default_rng(3); D=r.standard_normal((rays*3,3)); D/=np.linalg.norm(D,axis=1,keepdims=True); h=np.zeros(len(V))
    for i in range(len(V)):
        if A[i]==0: continue
        n=N[i]; d=D[(D@n)>.15][:rays]; s=0; o=Vector(V[i]+n*.006)
        for q in d:
            g=bv.ray_cast(o,Vector(q),dist)
            if g[0]: s+=1-g[3]/dist*.7
        h[i]=s/len(d)
    k=np.clip(1-.62*h*A,.25,1); C=C*np.stack([k,k**1.08*1,k**1.0],1); W=np.where(W<.02,0,W); W/=W.sum(1,keepdims=True); return V,F,N,np.clip(C,0,1),W,np.concatenate(pid),tags
