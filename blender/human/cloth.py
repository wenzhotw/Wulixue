# 用體積（SDF）做衣服、頭髮、鞋、布包：可以平滑接合、挖空袖口、加衣褶，再減面並把高模法線轉到低模
import numpy as np, bpy
from skimage.measure import marching_cubes
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.ndimage import gaussian_filter, map_coordinates
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
rng=np.random.default_rng(5); _N=[gaussian_filter(rng.standard_normal((64,64,64)).astype(np.float32),1.3,mode='wrap') for _ in range(3)]; _N=[n/n.std() for n in _N]
def noise(p,f,i=0): q=np.moveaxis(p*np.array(f),-1,0); return map_coordinates(_N[i],q.reshape(3,-1)%64,order=1,mode='grid-wrap').reshape(p.shape[:-1])
smin=lambda a,b,k:(lambda h:np.minimum(a,b)-h*h*k*.25)(np.maximum(k-np.abs(a-b),0)/k)
smax=lambda a,b,k:-smin(-a,-b,k)
def cone(p,a,b,ra,rb):
    a,b=np.array(a,float),np.array(b,float); d=b-a; t=np.clip(((p-a)@d)/(d@d),0,1); return np.linalg.norm(p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t),t
def ell(p,c,r): q=(p-np.array(c))/np.array(r); k=np.linalg.norm(q,axis=-1); return (k-1)*min(r)
def boxd(p,c,h,r,R=None):
    q=p-np.array(c); q=q@R if R is not None else q; q=np.abs(q)-(np.array(h)-r); return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
def surf(f,lo,hi,h=.005):
    lo,hi=np.array(lo),np.array(hi); n=np.ceil((hi-lo)/h).astype(int)+1; g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*h for i in range(3)],indexing='ij'),-1)
    d=f(g).astype(np.float32); d=np.pad(d,1,constant_values=1.); v,F,_,_=marching_cubes(d,0); return v[:,:]*h+lo-h,F[:,::-1]
def biggest(V,F):
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    n=len(V); g=sp.coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(n,n)); _,l=cc(g,False); k=np.bincount(l).argmax(); m=l==k; mp=np.cumsum(m)-1; return V[m],mp[F[m[F[:,0]]]]
def part(f,lo,hi,col,faces,h=.005,rel=2,keep=None):
    """傳回低模 (V,F,N,C)；col(p)->線性色"""
    V,F=surf(f,lo,hi,h)
    if keep: V,F=biggest(V,F)
    a_,b_,c_=V[F[:,0]],V[F[:,1]],V[F[:,2]]
    if (np.cross(a_,b_)*c_).sum()<0: F=F[:,::-1]   # 保證面朝外
    me=bpy.data.meshes.new('t'); me.from_pydata([tuple(x) for x in V],[],F.tolist()); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o; m=o.modifiers.new('s','SMOOTH'); m.factor=.5; m.iterations=rel; hi_=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    HV=np.array([v.co[:] for v in hi_.vertices]); HF=[p.vertices[:] for p in hi_.polygons]; HN=np.array([v.normal[:] for v in hi_.vertices])
    if len(F)>faces: m=o.modifiers.new('d','DECIMATE'); m.ratio=faces/len(F)
    lo_=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); LV=np.array([v.co[:] for v in lo_.vertices]); LF=[list(p.vertices) for p in lo_.polygons]
    if HN[0] @ (HV[0]-HV.mean(0)) <0 and False: pass
    from scipy.spatial import cKDTree
    d,i=cKDTree(HV).query(LV,k=4); w=1/(d+1e-4); N=(HN[i]*w[...,None]).sum(1); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    bpy.data.objects.remove(o); return LV,LF,N,np.asarray(col(LV))
def sweep(P,R,col,n=8,cap=True,up=(0,0,1)):
    """沿曲線的管；R 可為 (寬,厚)"""
    P=np.array(P,float); V=[];N=[]; F=[]; m=len(P); a0=None
    for i,p in enumerate(P):
        d=P[min(i+1,m-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d)+1e-9
        a=np.cross(d,up) if a0 is None else a0-d*(a0@d); a/=np.linalg.norm(a)+1e-9; a0=a; b=np.cross(d,a); r=R[i] if np.ndim(R)>0 and len(R)==m else R; r=(r,r) if np.ndim(r)==0 else r
        for k in range(n): t=2*np.pi*k/n; u=a*np.cos(t)*r[0]+b*np.sin(t)*r[1]; V.append(p+u); w=a*np.cos(t)/r[0]+b*np.sin(t)/r[1]; N.append(w/np.linalg.norm(w))
    for i in range(m-1):
        for k in range(n): F.append([i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k])
    if cap: F+=[list(range(n))[::-1],[(m-1)*n+k for k in range(n)]]
    V=np.array(V); C=np.array([col]*len(V)) if np.ndim(col)==1 else np.repeat(np.array(col),n,0); return V,F,np.array(N),C
def curve(P,k=6):
    from scipy.interpolate import CubicSpline
    P=np.array(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(t,P)(np.linspace(0,t[-1],len(P)*k))
def blobs(L,nu=10,nv=7):
    """L: (中心,半徑,旋轉矩陣,色)"""
    V=[];F=[];N=[];C=[]
    for c,r,R,col in L:
        o=len(V)
        for j in range(nv+1):
            a=np.pi*j/nv
            for i in range(nu): t=2*np.pi*i/nu; s=np.array([np.sin(a)*np.cos(t),np.sin(a)*np.sin(t),np.cos(a)]); V.append(np.array(c)+R@(s*r)); q=R@(s/np.array(r)); N.append(q/np.linalg.norm(q)); C.append(col)
        for j in range(nv):
            for i in range(nu): F.append([o+j*nu+i,o+(j+1)*nu+i,o+(j+1)*nu+(i+1)%nu,o+j*nu+(i+1)%nu])
    return np.array(V),F,np.array(N),np.array(C)

def decim(V,F,C,W,faces):
    """減面並保留顏色、權重、法線"""
    from scipy.spatial import cKDTree
    u=np.unique(np.concatenate(F)); mp=-np.ones(len(V),int); mp[u]=np.arange(len(u)); me=bpy.data.meshes.new('t'); me.from_pydata([tuple(x) for x in V[u]],[],[[int(mp[i]) for i in f] for f in F]); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o)
    HN=np.array([v.normal[:] for v in me.vertices]); n=sum(len(f)-2 for f in F); m=o.modifiers.new('d','DECIMATE'); m.ratio=min(1,faces/n); guard(o,m,V[u])
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); LV=np.array([v.co[:] for v in e.vertices]); LF=[list(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o)
    d,i=cKDTree(V[u]).query(LV,k=3); w=1/(d+1e-5); w/=w.sum(1,keepdims=True); g=lambda A:(A[i]*w[...,None]).sum(1); N=g(HN); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    return (LV,LF,N,g(C[u])),g(W[u])

KEEP=[None]
def guard(o,m,V):
    """嘴唇和眼皮不減面，表情才不會破"""
    if KEEP[0] is None: return
    k=KEEP[0](V)
    if k.max()<.5: return
    g=o.vertex_groups.new(name='g')
    for i in np.where(k<.5)[0]: g.add([int(i)],1.,'REPLACE')
    m.vertex_group='g'; m.vertex_group_factor=50.
def shrink(P,ratio,xtra=None):
    """單一部件減面：顏色、權重、變形量都只從同一個部件取，不會互相染色"""
    from scipy.spatial import cKDTree
    V,F,N,C,W=P; n=sum(len(f)-2 for f in F)
    if n<60 or ratio>=1: return (V,F,N,C,W),np.arange(len(V))
    me=bpy.data.meshes.new('t'); me.from_pydata([tuple(x) for x in V],[],[list(map(int,f)) for f in F]); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=max(ratio,min(1,24/n))
    if xtra: guard(o,m,V)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); LV=np.array([v.co[:] for v in e.vertices]).reshape(-1,3); LF=[list(p.vertices) for p in e.polygons]; bpy.data.objects.remove(o)
    if not LF: return (V[:0],[],N[:0],C[:0],W[:0]),np.zeros(0,int)
    i=cKDTree(V).query(LV)[1]; return (LV,LF,N[i],C[i],W[i]),i
