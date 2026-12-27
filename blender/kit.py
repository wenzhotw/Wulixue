# Blender 建模工具：基本形、體素融合、頂點 AO、匯出
import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
R=random.Random(5); pi=math.pi
def lin(h):
    if not isinstance(h,str): return tuple(h)
    v=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)
def turn(N,M):   # 指定的法線跟著模型一起轉
    q=M.to_3x3().normalized(); return [None if n is None else [(q@Vector(x)).normalized()[:] for x in n] for n in N]
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
class Mesh:
    def __init__(s): s.v=[];s.f=[];s.c=[];s.sm=[];s.uv=[];s.n=[];s.pt=[]
    def add(s,vs,fs,col,smooth=False,jit=.05,grad=0.,uvs=None,nrm=None):
        o=len(s.v); s.v+= [Vector(v) for v in vs]; zs=[v[2] for v in vs]; z0,z1=min(zs),max(zs)+1e-6
        cl=lin(col) if isinstance(col,str) else None
        seen=set(); one=1+R.uniform(-jit,jit) if smooth and jit<.1 else None   # 平滑面整片同一個色差，相鄰的面才共用得到頂點
        for i,f in enumerate(fs):
            key=frozenset(f); g_=[o+a for a in f]
            if key in seen: g_=list(range(len(s.v),len(s.v)+len(f))); s.v+=[Vector(vs[a]) for a in f]
            seen.add(key); s.f.append(g_); j=one or 1+R.uniform(-jit,jit); cc=[]
            for a in f:
                b=cl if cl else lin(col(Vector(vs[a]))); g=j*(1+grad*((vs[a][2]-z0)/(z1-z0)-.5)*2); cc.append(tuple(max(0,x*g) for x in b)+(1,))
            s.c.append(cc); s.sm.append(smooth); s.uv.append(uvs[i] if uvs else [(0,0)]*len(f)); s.n.append(nrm[i] if nrm else None); s.pt.append(o)
        return s
    def bm(s,b,col,M=None,**k):
        if M is not None: b.transform(M)
        b.verts.ensure_lookup_table(); 
        for i,v in enumerate(b.verts): v.index=i
        s.add([v.co[:] for v in b.verts],[[v.index for v in f.verts] for f in b.faces],col,**k); b.free(); return s
    def box(s,c,sz,col,rot=(0,0,0),bev=.02,taper=1.,**k):
        b=bmesh.new(); bmesh.ops.create_cube(b,size=1)
        for v in b.verts:
            t=taper if v.co.z>0 else 1; v.co=Vector((v.co.x*sz[0]*t,v.co.y*sz[1]*t,v.co.z*sz[2]))
        if bev: bmesh.ops.bevel(b,geom=b.edges[:],offset=min(bev,min(sz)*.3),segments=1,affect='EDGES')
        return s.bm(b,col,Matrix.Translation(c)@Euler(rot).to_matrix().to_4x4(),**k)
    def cyl(s,a,b_,r0,r1,col,n=8,cap=True,**k):
        a,b_=Vector(a),Vector(b_); d=b_-a; b=bmesh.new(); bmesh.ops.create_cone(b,cap_ends=cap,segments=n,radius1=max(r0,1e-4),radius2=max(r1,1e-4),depth=d.length)
        k.setdefault('smooth',True)
        return s.bm(b,col,Matrix.Translation((a+b_)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4(),**k)
    def snap(s,p,out=0.):
        bv=BVHTree.FromPolygons([v[:] for v in s.v],s.f); r=bv.find_nearest(Vector(p)); return r[0]+r[1]*out
    def ball(s,c,r,col,u=12,v=8,rot=(0,0,0),snap=False,**k):
        if snap: c=s.snap(c)
        r=(r,)*3 if isinstance(r,(int,float)) else r; b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=u,v_segments=v,radius=1)
        k.setdefault('smooth',True); k.setdefault('jit',.0)
        return s.bm(b,col,Matrix.Translation(c)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*r,1)),**k)
    def lathe(s,c,prof,col,n=14,inside=False,**k):
        vs=[];fs=[]
        for r,z in prof:
            for i in range(n): a=2*pi*i/n; vs.append((c[0]+r*math.cos(a),c[1]+r*math.sin(a),c[2]+z))
        for j in range(len(prof)-1):
            for i in range(n): fs.append([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i])
        ar=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(prof,prof[1:]+prof[:1]))
        if (ar<0)!=inside: fs=[f[::-1] for f in fs]
        k.setdefault('smooth',True); return s.add(vs,fs,col,**k)
    def tube(s,pts,rad,col,n=7,snap=False,**k):
        if snap: pts=[s.snap(p,.002) for p in pts]
        pts=[Vector(p) for p in pts]; vs=[];fs=[]; m=len(pts); k.setdefault('smooth',True)
        for i,p in enumerate(pts):
            d=(pts[min(i+1,m-1)]-pts[max(i-1,0)]).normalized(); q=d.to_track_quat('Z','Y') if i==0 else d0.rotation_difference(d)@q; d0=d;   # 平行移動標架，截面不會忽然翻轉
            r=rad[i] if hasattr(rad,'__len__') else rad
            for a in range(n): vs.append((p+q@Vector((r*math.cos(2*pi*a/n),r*math.sin(2*pi*a/n),0)))[:])
        for i in range(m-1):
            for a in range(n): fs.append([i*n+a,i*n+(a+1)%n,(i+1)*n+(a+1)%n,(i+1)*n+a])
        fs.append(list(range(n))[::-1]); fs.append([(m-1)*n+a for a in range(n)]); return s.add(vs,fs,col,**k)
    # 體素融合：prims=[(center,(rx,ry,rz),rot,color)]
    def blob(s,prims,vox=.02,smooth=6,faces=900,fk=1.5,sharp=5.,post=None):
        b=bmesh.new()
        for c,r,rot,col in prims:
            t=bmesh.new(); bmesh.ops.create_icosphere(t,subdivisions=3,radius=1); t.transform(Matrix.Translation(c)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*r,1)))
            me=bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); b.from_mesh(me)
        me=bpy.data.meshes.new('b'); b.to_mesh(me); b.free(); o=bpy.data.objects.new('b',me); bpy.context.scene.collection.objects.link(o)
        m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox
        m=o.modifiers.new('s','SMOOTH'); m.factor=.5; m.iterations=smooth
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); nf=len(ev.data.polygons)*2
        m=o.modifiers.new('d','DECIMATE'); m.ratio=min(1,faces*fk/max(1,nf))
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.to_mesh()
        inv=[((Matrix.Translation(c)@Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*r,1))).inverted(),np.array(lin(col)),min(r)) for c,r,rot,col in prims]
        def cf(p):
            w=[math.exp(-sharp*max(0,(M@p).length-1)*min(3,mr/.08)) for M,_,mr in inv]; W=sum(w)+1e-9; x=sum(a*c for a,(_,c,_) in zip(w,inv))/W
            return tuple(x) if not post else post(p,x)
        vs=[v.co[:] for v in me.vertices]; cs=[cf(Vector(v)) for v in vs]; o_=len(s.v); s.v+=[Vector(v) for v in vs]
        for p in me.polygons:
            s.f.append([o_+a for a in p.vertices]); s.c.append([(*cs[a],1) for a in p.vertices]); s.sm.append(True); s.uv.append([(0,0)]*len(p.vertices)); s.n.append(None); s.pt.append(o_)
        bpy.data.objects.remove(o); return s
    def mirror(s):
        n=len(s.v); s.v+=[Vector((-v.x,v.y,v.z)) for v in s.v]; k=len(s.f)
        for i in range(k): s.f.append([a+n for a in s.f[i]][::-1]); s.c.append(s.c[i][::-1]); s.sm.append(s.sm[i]); s.uv.append(s.uv[i][::-1]); s.n.append([(-x[0],x[1],x[2]) for x in s.n[i]][::-1] if s.n[i] is not None else None); s.pt.append(s.pt[i]+n)
        return s
    def xf(s,M):
        s.v=[M@v for v in s.v]; s.n=turn(s.n,M); return s
    def join(s,o,M=None):
        n=len(s.v); s.v+=[(M@v if M else v.copy()) for v in o.v]; s.f+=[[a+n for a in f] for f in o.f]; s.c+=[list(c) for c in o.c]; s.sm+=o.sm; s.uv+=o.uv; s.n+=turn(o.n,M) if M else o.n; s.pt+=[p+n for p in o.pt]; return s
    def normals(s):
        """每個面每個角的法線：有指定的照用，平滑面取相鄰面的面積加權平均，其餘用面法線"""
        FN=[]; acc={}
        for i,f in enumerate(s.f):
            P=[s.v[a] for a in f]; n=(P[1]-P[0]).cross(P[2]-P[0]) if len(P)==3 else (P[2]-P[0]).cross(P[3]-P[1]); FN.append(n)
            if s.sm[i] and s.n[i] is None:
                for a in f: acc[a]=acc.get(a,Vector())+n
        out=[]
        for i,f in enumerate(s.f):
            if s.n[i] is not None: out.append([Vector(x).normalized() for x in s.n[i]])
            elif s.sm[i]: out.append([(acc[a] if acc[a].length>1e-12 else FN[i]).normalized() for a in f])
            else: out.append([FN[i].normalized()]*len(f))
        return out
    def ao(s,dist=1.,st=.75,rays=14,ground=False):
        """頂點遮蔽。平滑面以頂點為單位算一次，同一頂點各面拿到一樣的值，封包時才合得起來"""
        bv=BVHTree.FromPolygons([v[:] for v in s.v],s.f); RR=random.Random(1); D=[]; NN=s.normals()
        for i in range(rays):
            z=(i+.5)/rays; a=i*2.39996; q=math.sqrt(1-z*z); D.append(Vector((q*math.cos(a),q*math.sin(a),z)))
        def occ(p,n,cen):
            Q=n.to_track_quat('Z','Y'); t=cen-p; t-=n*t.dot(n); o=p+t*.18+n*.005*max(1,dist); h=0     # 只沿切面往內縮，圓形物件的取樣點才不會掉進表面裡
            for d in D:
                w=Q@d
                if ground and w.z<0 and o.z/-w.z<dist: h+=.8*(1-o.z/-w.z/dist); continue
                r=bv.ray_cast(o,w,dist)
                if r[0]: h+=1-r[3]/dist*.6
            return max(.15,1-st*h/rays)
        C=[sum((s.v[a] for a in f),Vector())/len(f) for f in s.f]; cen={}; K={}
        for i,f in enumerate(s.f):
            if s.sm[i] or s.n[i] is not None:
                for a in f: c=cen.setdefault(a,[Vector(),0]); c[0]+=C[i]; c[1]+=1
        for i,f in enumerate(s.f):
            sh=s.sm[i] or s.n[i] is not None
            for j,a in enumerate(f):
                n=NN[i][j]
                if n.length<1e-6: continue
                if sh:
                    if a not in K: K[a]=occ(s.v[a],n,cen[a][0]/cen[a][1])
                    k=K[a]
                else: k=occ(s.v[a],n,C[i])
                c=s.c[i][j]; s.c[i][j]=(c[0]*k,c[1]*(k**.95),c[2]*(k**.85),1)
        return s
    def obj(s,name,parent=None,at=(0,0,0),uv=False,mat='vc'):
        me=bpy.data.meshes.new(name); A=Vector(at); me.from_pydata([(v-A)[:] for v in s.v],[],s.f); me.polygons.foreach_set('use_smooth',s.sm)
        ca=me.color_attributes.new('Color','FLOAT_COLOR','CORNER'); ca.data.foreach_set('color',np.array([x for f in s.c for c in f for x in c],np.float32))
        if uv:
            u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',np.array([x for f in s.uv for c in f for x in c],np.float32))
        if any(n is not None for n in s.n): me.normals_split_custom_set([tuple(x) for f in s.normals() for x in f])
        m=bpy.data.materials.get(mat) or bpy.data.materials.new(mat); me.materials.append(m)
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=Vector(at)-(Vector(parent['at']) if parent else Vector()); o['at']=tuple(at)
        if parent: o.parent=parent
        return o
def empty(name,at=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(o); o['at']=tuple(at); o.location=Vector(at)-(Vector(parent['at']) if parent else Vector()); o.parent=parent; return o
def export(path):
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_materials='EXPORT',export_yup=True,export_apply=False,export_animations=False,export_extras=False)

# 精簡封包：int16 座標、int8 法線、uint8 色（sRGB）、uint8 uv、uint16 索引
def pack(path):
    import json
    from squeeze import enc,first_use
    buf=bytearray(); meta=[]
    def wr(a):
        o=len(buf); buf.extend(enc(a)); return o
    cv=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1)
    for o in sorted(bpy.data.objects,key=lambda o:o.name.count('.')):
        l=o.location; e=dict(n=o.name,p=o.parent.name if o.parent else None,t=[round(l[0],4),round(l[2],4),round(-l[1],4)])
        if o.type=='MESH':
            me=o.data; nl=len(me.loops); me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',T)
            vi=np.empty(nl,np.int32); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); P=cv(co.reshape(-1,3)[vi])
            nn=np.empty(nl*3,np.float32); me.corner_normals.foreach_get('vector',nn); Nn=cv(nn.reshape(-1,3)); c=np.empty(nl*4,np.float32); me.color_attributes['Color'].data.foreach_get('color',c); c=np.clip(c.reshape(-1,4)[:,:3],0,1); c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
            m=float(np.abs(P).max())+1e-6; q=np.round(P/m*8191).astype(np.int32); n8=np.round(Nn*63).astype(np.int32)*2; c8=np.round(c*255/3).astype(np.int32)*3; c8=np.clip(c8,0,255); rows=[q,n8,c8]
            leaf=me.materials[0].name=='leaf'
            arc=me.materials[0].name=='arch'
            if arc: uv=np.empty(nl*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); al=np.empty(nl*4,np.float32); me.color_attributes['Color'].data.foreach_get('color',al); rows.append(np.c_[np.round(np.clip(uv.reshape(-1,2),-31.9,31.9)*1024),np.round(al.reshape(-1,4)[:,3:]*255)].astype(np.int32))
            if leaf: uv=np.empty(nl*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); rows.append(np.round(uv.reshape(-1,2)*255).astype(np.int32))
            A=np.concatenate(rows,1); U,inv=np.unique(A,axis=0,return_inverse=True); idx,U=first_use(inv.ravel()[T],U)
            assert len(U)<65536
            e.update(s=m/8191,v=len(U),i=len(idx),op=wr(U[:,:3].astype('<i2')),on=wr(U[:,3:6].astype(np.int8)),oc=wr((np.c_[U[:,6:9],U[:,11]] if arc else U[:,6:9]).astype(np.uint8)),oi=wr(idx.astype('<u2')))
            if leaf: e['ou']=wr(U[:,9:11].astype(np.uint8))
            if arc: e['oa']=wr(U[:,9:11].astype('<i2'))
        meta.append(e)
    json.dump(meta,open(path+'.json','w'),separators=(',',':')); open(path+'.bin','wb').write(buf); print(path,len(buf),len(meta))
