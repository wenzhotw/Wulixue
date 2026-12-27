# 配件：畫卷、背包、茶簍、佛珠、圍裙、毛巾……
import numpy as np, math
from geo import *
from folk import SW,R
def ontorso(G,th,z,o=.006): return A([math.sin(th)*(float(G.frx(z))+o),-math.cos(th)*(float(G.frf(z) if math.cos(th)>0 else G.frb(z))+o),z])
def tube(ch,P,r,sw,W,nu=6,nv=10,ml=1,flat=None,up=None,**k): ch.surf(sweep(P,lambda t:(r if flat is None else flat[0])+0*t,lambda t:(r if flat is None else flat[1])+0*t,up=up),nu,nv,SW[sw],W,minlod=ml,tag='cloth',**k)
def cyl(ch,a,b,r,sw,W,nu=12,ml=2,cap=True):
    a,b=A(a,float),A(b,float); d=nz(b-a); x=nz(np.cross(d,A([.3,.2,1.]))); y=np.cross(d,x); L=np.linalg.norm(b-a)
    def fn(U,V): th=2*np.pi*U; q=np.interp(V,[0,.12,.88,1],[0,1,1,0]) if cap else 1+0*V; l=np.interp(V,[0,.12,.88,1],[0,0,L,L]) if cap else V*L; return a+d*l[...,None]+(x*np.cos(th)[...,None]+y*np.sin(th)[...,None])*(r*q)[...,None]
    ch.surf(fn,nu,6,SW[sw],W,vs=[0,.11,.12,.13,.5,.87,.88,.89,1] if cap else None,minlod=ml,tag='wood')
def rbox(ch,c,h,sw,W,rot=None,p=5.,ml=2,nu=16,nv=8,dz=None):
    """圓角方塊（超橢球）"""
    Q=np.eye(3) if rot is None else rot
    def fn(U,V):
        a=2*np.pi*U; b=np.pi*(V-.5); f=lambda x:np.sign(x)*np.abs(x)**(2/p); x=f(np.cos(b))*f(np.cos(a)); y=f(np.cos(b))*f(np.sin(a)); z=f(np.sin(b)); q=np.stack([x*h[0],y*h[1],z*h[2]],-1); return A(c)+q@Q.T
    ch.surf(fn,nu,nv,SW[sw],W,mu=8,mv=4,minlod=ml,tag='leather',us=np.linspace(0,1,nu+1) if ch.lod==0 else None)
def bodypath(G,pts,o=.007): return [ontorso(G,t,z,o) for t,z in pts]
def onskin(ch,pts,o,n=26):
    # 把一條粗略的路徑加密，再逐點推到衣服表面外 o 的位置
    P=spline(pts)(np.linspace(0,1,n)) if len(pts)>1 else A(pts,float)
    for _ in range(12): P=P-(ch.skin(P)-o)[:,None]*grad(ch.skin,P)*.9
    return P
def out(p): return nz(p*A([1,1,0])+A([0,1e-6,.0]))
def add(ch,c,J,G,X):
    from folk import body_prof
    bw=X['bodyw']; Gx=getattr(ch,'Go',G); pr=c['props']
    if 'buttons' in pr:   # 盤扣
        for t,z in c.get('btn',((-.10,1.226),(-.50,1.168),(-1.02,1.075))):
            if t<-.9: continue      # 腋下那顆被袖子蓋住
            p=onskin(ch,[ontorso(Gx,t,z,.006)]*1,.0045,1)[0]; o=grad(ch.skin,p[None])[0]; s=nz(np.cross(A([0,0,1.]),o)); ch.surf(lambda U,V:p+o*.004+np.stack([np.cos(2*np.pi*U)*np.sin(np.pi*V),np.sin(2*np.pi*U)*np.sin(np.pi*V),np.cos(np.pi*V)],-1)*.0062,6,4,SW['button'],bw,minlod=0,tag='metal'); tube(ch,[p-s*.024,p-s*.010+A([0,0,.003]),p+s*.010-A([0,0,.003]),p+s*.024],.0026,'button',bw,5,6,0)
    if 'scroll' in pr:
        a=A([-.115,.135,1.165]); b=A([.130,.150,.905]); d=nz(b-a); W={'torso':1.}; cyl(ch,a,b,.027,'paper',W,14); cyl(ch,a-d*.030,a+d*.004,.0125,'wood',W,10,1); cyl(ch,b-d*.004,b+d*.030,.0125,'wood',W,10,1)
        for t in(.28,.72): m=a+(b-a)*t; cyl(ch,m-d*.008,m+d*.008,.0288,'cord',W,14,1)
        tube(ch,[a+(b-a)*.28+A([0,.027,.0]),a+(b-a)*.28+A([.018,.032,-.04]),a+(b-a)*.28+A([.022,.026,-.095])],.003,'cord',W,5,5,0,flat=(.006,.0025),up=(0,1,0))
        for t in(.30,.70): m=a+(b-a)*t; tube(ch,[m+A([0,-.010,0]),m+A([0,-.055,0])],.004,'cord',W,5,2,1)
    if 'bag' in pr:
        c0=A([.185,.020,.800]); Rz=lambda a:A([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); Q=Rz(math.pi/2-.10); W={'hip':.8,'legL':.2}; rbox(ch,c0,(.056,.026,.048),'leather',W,Q); rbox(ch,c0+A([.006,-.0,.022]),(.060,.029,.030),'leather',W,Q); ch.surf(lambda U,V:c0+A([.036,-.003,.004])+np.stack([np.cos(np.pi*V)*.005,np.cos(2*np.pi*U)*np.sin(np.pi*V)*.008,np.sin(2*np.pi*U)*np.sin(np.pi*V)*.008],-1),8,5,SW['metal'],W,minlod=1,tag='metal')
        P=bodypath(G,[(1.45,.90),(1.0,.99),(.4,1.085),(-.2,1.165),(-.75,1.215),(-1.4,1.226),(-2.0,1.205),(-2.6,1.10),(-3.3,1.0),(-4.1,.93),(-4.75,.90)],.012); P=onskin(ch,P,.0050,34); tube(ch,P[::2],.004,'leather',bw,6,32,2,flat=(.0085,.003),up=lambda q:grad(ch.skin,q))
    if 'brushes' in pr:   # 腰間筆筒
        c0=A([-.128,-.060,.880]); W={'hip':.9,'legR':.1}; cyl(ch,c0+A([0,0,-.055]),c0+A([-.006,-.004,.030]),.0165,'wood',W,10,1)
        for i,(x,y,l) in enumerate(((0,-.005,.050),(.007,.005,.040),(-.007,.004,.058))): cyl(ch,c0+A([x-.006,y-.004,.02]),c0+A([x*1.6-.008,y*1.4-.006,.030+l]),.0034,'metal' if i==1 else 'cord' if i==0 else 'misc',W,6,0)
    if 'gourd' in pr:
        c0=A([-.150,.030,.835]); W={'hip':.85,'legR':.15}; ch.surf(lambda U,V:c0+(lambda r,z:np.stack([np.cos(2*np.pi*U)*r,np.sin(2*np.pi*U)*r,z],-1))(np.interp(V,[0,.08,.25,.42,.55,.70,.85,.93,1],[0,.022,.033,.026,.015,.021,.015,.006,.0]),.050-.105*(1-V)),12,14,SW['accent'],W,minlod=1,tag='wood')
    if 'towel' in pr:
        P=[ontorso(Gx,-.62,1.075,.013),ontorso(Gx,-.70,1.15,.013),ontorso(Gx,-1.05,1.215,.013),A([-.066,.030,1.262]),A([0,.078,1.270]),A([.066,.030,1.262]),ontorso(Gx,1.05,1.215,.013),ontorso(Gx,.70,1.15,.013),ontorso(Gx,.60,1.045,.013)]; tube(ch,P,.01,'accent',lambda P_:np.tile(one('torso'),(len(P_),1)),8,22,2,flat=(.021,.008),up=lambda p:nz((p-A([0,0,1.16]))*A([1,1,.8])))
    if 'basket' in pr:    # 腰後茶簍
        up_=c.get('backbasket'); c0=A([.0,.205,1.055]) if up_ else A([.0,.190,.855]); W={'torso':1.} if up_ else {'hip':1.}
        def bk(U,V): r=np.interp(V,[0,.05,.55,.80,.88,.93,1],[.0,.060,.074,.058,.062,.057,.050]); z=np.interp(V,[0,.05,.55,.80,.88,.93,1],[-.075,-.075,-.010,.050,.062,.060,.02]); a=2*np.pi*U; return c0+np.stack([np.cos(a)*r*1.18,np.sin(a)*r*.85,z],-1)
        ch.surf(bk,18,16,R['OVSL'],W,mu=8,mv=5,ao=1.,tag='wood'); ch.surf(lambda U,V:c0+A([0,0,.040])+np.stack([np.cos(2*np.pi*U)*np.sin(np.pi*V)*.062,np.sin(2*np.pi*U)*np.sin(np.pi*V)*.044,np.cos(np.pi*V)*.030+.004*np.cos(2*np.pi*U*7)*np.sin(np.pi*V)],-1),14,8,SW['paper'],W,mu=6,mv=4,tag='leaf')
        if up_:
            for s in(1,-1): P=onskin(ch,A([(s*.050,.125,1.13),(s*.060,.085,1.20),(s*.066,.010,1.25),(s*.070,-.060,1.21),(s*.078,-.100,1.13),(s*.092,-.090,1.06),(s*.122,-.020,1.0),(s*.105,.065,.975),(s*.060,.100,.975)]),.0045); tube(ch,P[::2],.004,'leather',bw,6,26,2,flat=(.010,.003),up=lambda q:grad(ch.skin,q))
        else: tube(ch,bodypath(G,[(t,.905) for t in np.linspace(-2.5,2.5,15)],.010),.004,'leather',W,6,24,1,flat=(.009,.003),up=out)
    if 'beads' in pr:     # 掛珠
        for bot,wd,n in((c.get('beadz',1.02),1.,25 if ch.lod==0 else 13),(c.get('beadz',1.02)-.075,1.16,29 if ch.lod==0 else 15)):   # 兩圈，管狀瑪瑙，間以小圓珠
            L=[(-.050,.052,1.262),(-.069,.012,1.258),(-.070*wd,-.034,1.232),(-.056*wd,-.075,1.165),(-.030*wd,-.098,(1.165+bot)/2-.012),(0,-.104,bot)]; Q=onskin(ch,L+[(-x,y,z) for x,y,z in L[-2::-1]],.0068,240); sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; at=lambda s:np.array([np.interp(s,sl,Q[:,j]) for j in range(3)]); st=sl[-1]/n
            for i in range(n):
                s=(i+.5)*st; q0=at(s); tg=at(s+.004)-at(s-.004); tg=tg/(np.linalg.norm(tg)+1e-9); a=np.cross(tg,[0,0,1.] if abs(tg[2])<.9 else [0,1.,0]); a/=np.linalg.norm(a); b=np.cross(tg,a); rd=(i-n//2)%5==0; h=st*(.30 if rd else .47); r=.0078 if rd else .0058
                ch.surf(lambda U,V,q0=q0,tg=tg,a=a,b=b,h=h,r=r,rd=rd:q0+tg*(-np.cos(np.pi*V)*h)[...,None]+(a*np.cos(2*np.pi*U)[...,None]+b*np.sin(2*np.pi*U)[...,None])*(r*np.sin(np.pi*V)**(1. if rd else .35))[...,None],6,5,SW['accent' if rd else c.get('beadc','wood')],'torso',mu=5,mv=3,minlod=1,tag='metal')
    if 'apron' in pr:
        top,bot=.925,c.get('apronz',.50)
        def ap(U,V): t=np.clip(V,0,1); th=(U*2-1)*(1.12+.10*t); z=top-(top-bot)*t; from_=np.clip(z,G.hem,2); f=.006*np.cos(th*7+.4)*t; o=.0125+f+.010*t*(z<G.hem+.02); return np.stack([np.sin(th)*(G.frx(from_)+o),-np.cos(th)*(np.where(np.cos(th)>0,G.frf(from_),G.frb(from_))+o),z],-1)
        ch.surf(ap,20,14,R['OVER'],bw,mu=8,mv=5,closed=False,tag='cloth'); p=ch.parts[-1]; q=dict(p); q['P']=p['P']-p['N']*.003; q['N']=-p['N']; q['T']=p['T'][:,::-1]; ch.parts.append(q)
    if 'pouch' in pr: rbox(ch,A([-.150-.03*c['belly'],-.045,.862]),(.030,.018,.034),'accent',{'hip':.9,'legR':.1},rotz(-.9),3.,1,12,8)
    if 'staff' in pr: pass
    if 'towelbelt' in pr:
        a=1.05; p=ontorso(G,a,.925,.014); tube(ch,[p,p+out(p)*.012-A([0,0,.06]),p+out(p)*.014-A([0,0,.17])],.01,'accent',{'hip':.8,'legL':.2},8,7,1,flat=(.024,.006),up=out(p))
    if 'jade' in pr:
        p=ontorso(Gx,.62,.86,.012); tube(ch,[p+A([0,0,.05]),p],.0022,'cord',{'hip':1.},5,3,0); ch.surf(lambda U,V:p-A([0,0,.012])+(lambda a,b:np.stack([(.011+.0042*np.cos(b))*np.cos(a),-.0042*np.sin(b)*1.,(.011+.0042*np.cos(b))*np.sin(a)],-1))(2*np.pi*U,2*np.pi*V),12,6,SW['metal'],{'hip':1.},minlod=0,tag='metal')
def rotz(a): return A([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
