# 臉：皮膚上色、眼球、眉毛、睫毛
import numpy as np, body as B
from rend import lin
SOFT={'nose/nose-scale-horiz-decr':.75,'nose/nose-scale-depth-decr':.35,'nose/nose-scale-vert-decr':.35,'nose/nose-point-width-decr':.3,'nose/nose-hump-decr':.4,'nose/nose-volume-decr':.5,'nose/nose-nostrils-width-decr':.4,'nose/nose-point-up':.25,
 'mouth/mouth-scale-horiz-decr':.55,'mouth/mouth-scale-vert-decr':.55,'mouth/mouth-angles-up':.95,'mouth/mouth-upperlip-volume-decr':.8,'mouth/mouth-lowerlip-volume-decr':.7,'mouth/mouth-lowerlip-height-decr':.4,'mouth/mouth-scale-depth-decr':.3,'head/head-oval':.35,'head/head-round':.35,'head/head-age-decr':.6,'chin/chin-width-decr':.35,'chin/chin-height-decr':.35,'chin/chin-bones-decr':.4,
 'cheek/cheek-bones-decr':.5,'cheek/cheek-volume-incr':.35,'eyes/eye-scale-incr':1.25,'eyes/eye-height2-incr':1.15,'eyes/eye-height1-incr':.4,'eyes/eye-height3-incr':.35,'eyes/eye-bag-decr':.8,'eyes/eye-trans-down':.35,'eyes/eye-trans-out':.2,'ears/ear-scale-decr':.3}
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mask(t,lo=.15,hi=.6): d=np.linalg.norm(B.target(t),axis=1); d/=d.max(); return smooth(lo,hi,d)
def skin(b,col='#efc09c',lip='#c9705e',blush='#e58a70'):
    V=b['V']; n=len(V); C=np.tile(lin(col),(n,1))
    m=np.maximum(mask('mouth/mouth-lowerlip-volume-incr',.12,.45),mask('mouth/mouth-upperlip-volume-incr',.12,.45))[:,None]*.5; C=C*(1-m)+lin(lip)*m
    for s in 'lr':
        e=b['J']['ey'+s]; sx=1 if s=='l' else -1; c=e+np.array([sx*.022,-.005,-.040]); d=np.linalg.norm((V-c)*[1,.6,1.35],axis=1); m=(np.exp(-(d/.024)**2)*.42)[:,None]; C=C*(1-m)+lin(blush)*m
    return C
def ball(c,r,look,iris,nu=28,nv=16,ir=.62,pr=.30):
    # 眼白、深色外圈、漸層虹膜、瞳孔、兩顆高光；look 是視線方向
    V=[];C=[];F=[]; z=np.array(look,float);z/=np.linalg.norm(z); x=np.cross([0,0,1],z);x/=np.linalg.norm(x); y=np.cross(z,x)
    A=np.r_[0,.10,.2,.27,.31,.40,.50,.58,.63,.67,.72,.85,1.05,1.3,1.6,2.0]
    for a in A:
        for i in range(nu):
            t=2*np.pi*i/nu; d=z*np.cos(a)+(x*np.cos(t)+y*np.sin(t))*np.sin(a); V.append(c+r*d); up=np.sin(t)
            if a<pr: q=lin('#140d0c')
            elif a<ir: k=(a-pr)/(ir-pr); q=lin(iris)*(1.75-.95*up*.5-.2)*(1.0+.5*k); q=q*(1-.55*smooth(.80,1,k))
            elif a<ir+.06: q=lin('#1c1210')
            else: q=lin('#f3eee8')*(1-.25*smooth(.2,1,up))
            C.append(q)
    for j in range(len(A)-1):
        for i in range(nu): F.append([j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i])
    V=np.array(V);C=np.array(C)
    def spec(ax,ay,sr):
        o=len(V2); cdir=z+x*ax+y*ay; cdir/=np.linalg.norm(cdir); u=np.cross([0,0,1],cdir);u/=np.linalg.norm(u);v=np.cross(cdir,u); V2.append(c+cdir*r*1.035); C2.append([1,1,1])
        for i in range(10): t=2*np.pi*i/10; V2.append(c+cdir*r*1.02+(u*np.cos(t)+v*np.sin(t))*sr*r); C2.append([1,1,1])
        for i in range(10): F.append([o,o+1+i,o+1+(i+1)%10])
    V2=V.tolist();C2=C.tolist(); spec(-.24,.30,.16); spec(.20,-.22,.07); return np.array(V2),np.array(C2),F
def tube(P,R,n=6):
    P=np.array(P,float);V=[];F=[]
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,[0,-1,0]);a/=np.linalg.norm(a)+1e-9;b=np.cross(d,a); r=R[i] if np.ndim(R[i]) else (R[i],R[i])
        for k in range(n): t=2*np.pi*k/n; V.append(p+a*np.cos(t)*r[0]+b*np.sin(t)*r[1])
    for i in range(len(P)-1):
        for k in range(n): F.append([i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k])
    F+= [list(range(n))[::-1],[(len(P)-1)*n+k for k in range(n)]]; return np.array(V),F
