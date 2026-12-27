from kit import *
import arch, houses, yard, kit, random
reset(); PlainMesh=kit.Mesh; Mesh=arch.Mesh; arch.build(); houses.build(); yard.build()
W1,W2,W3='#8a6a48','#6f5238','#a5855c'
import works; works.build()
m=Mesh() # 晾菁染布架
for x in(-2.6,0,2.6): m.cyl((x,0,0),(x,0,3),.07,.06,W2,n=6)
m.cyl((-2.9,0,2.9),(2.9,0,2.9),.05,.05,W1,n=6)
for i,c_ in enumerate(['#2f5487','#4877ab','#86a9cc','#24406b']):
    x=-1.95+i*1.3; A_,B_=10,9; L_=[2.18,2.02,2.24,2.10][i%4]
    P=[(x-.5+a/A_*1.0+.018*math.sin(b*1.3+a),(.03+.10*b/B_)*math.sin(a*1.15+i*2+b*.35)+.03*math.sin(a*2.6+i),2.93-L_*(b/B_)*(1+.012*math.sin(a*1.1+i))) for a in range(A_+1) for b in range(B_+1)]
    for s_ in(1,-1):
        fs=[[a*(B_+1)+b,a*(B_+1)+b+1,(a+1)*(B_+1)+b+1,(a+1)*(B_+1)+b][::s_] for a in range(A_) for b in range(B_)]; n0=len(m.c); m.add([(p[0],p[1]-.004*s_,p[2]) for p in P],fs,c_,smooth=True,jit=0)
        for q in range(n0,len(m.c)):   # 上淺下深，帶一點染缸留下的雲紋
            b=(q-n0)%B_; a=(q-n0)//B_; g=1.10-.22*b/B_+.05*math.sin(a*1.7+b*2.3+i); m.c[q]=[(*[v*g for v in c[:3]],1) for c in m.c[q]]
m.ao(.7,.5,10); m.obj('dyecloth')
Mesh=PlainMesh
# 岩石：砂岩塊，用隨機切面磨出稜面，上覆苔、下沾土，層理橫走
RR=random.Random(11)
for k in range(3):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3 if k<0 else 2,radius=1); PL=[]
    for i in range([11,9,12][k]):
        z=1-2*(i+.5)/[11,9,12][k]; a=i*2.399+RR.uniform(-.5,.5)+k; r=math.sqrt(1-z*z); PL.append((Vector((math.cos(a)*r,math.sin(a)*r,z)),RR.uniform(.62,.90)))
    for v in b.verts:
        d=v.co.normalized(); ts=[p[1]/max(.12,d.dot(p[0])) for p in PL if d.dot(p[0])>.12]; w=[math.exp(-t*9) for t in ts]; r=min(1.15,sum(a*c for a,c in zip(ts,w))/sum(w)); v.co=d*r*(1+.07*noise.noise(d*3.1+Vector((k*5,1,2)))); v.co.x*=[1.05,1.25,.9][k]; v.co.y*=[.95,.9,.85][k]; v.co.z*=[.74,.52,1.12][k]
    def rc(p,k=k):
        m_=noise.noise(p*2.3+Vector((k*9,4,1))); st=.5+.5*math.sin(p.z*17+m_*3); base=[(.60,.57,.50),(.56,.55,.51),(.62,.57,.47)][k]; mo=(.45,.53,.30); t=max(0,min(1,(p.z-.22+m_*.35)*3.2)); lo=max(0,min(1,(-.02-p.z)*3)); c=[(q*(.92+.12*st))*(1-t*.8)+m*t*.8 for q,m in zip(base,mo)]; c=[a*(1-lo*.5)+d*lo*.5 for a,d in zip(c,(.42,.35,.26))]; return '#%02x%02x%02x'%tuple(int(max(0,min(1,x))*255) for x in c)
    sc=Vector(([1.05,1.25,.9][k],[.95,.9,.85][k],[.74,.52,1.12][k])); b.verts.ensure_lookup_table(); vs=[v.co.copy() for v in b.verts]; fs=[[v.index for v in f.verts] for f in b.faces]; own=[]
    for f in fs: c=sum((vs[a] for a in f),Vector())/3; d=Vector((c.x/sc.x,c.y/sc.y,c.z/sc.z)).normalized(); own.append(max(range(len(PL)),key=lambda i:d.dot(PL[i][0])/PL[i][1]))
    pn=[Vector((p[0].x/sc.x,p[0].y/sc.y,p[0].z/sc.z)).normalized() for p in PL]; m=Mesh(); b.free()
    for i in sorted(set(own)):
        F=[f for f,o in zip(fs,own) if o==i]; ix=sorted({a for f in F for a in f}); g=[[ix.index(a) for a in f] for f in F]; t=1+RR.uniform(-.09,.09); m.add([vs[a][:] for a in ix],g,lambda p,t=t:tuple(x*t for x in lin(rc(p))),jit=0,smooth=True,nrm=[[(pn[i]*.8+vs[a].normalized()*.2).normalized()[:] for a in f] for f in F])
    m.ao(1,.6,14,True); m.obj(f'rock{k}')
# 石板古道的踏石
AM=arch.Mesh
for k in range(2):
    m=AM(); q=[(-.70,-.26),(-.30,-.31),(.22,-.27),(.68,-.29),(.72,.18),(.35,.28),(-.15,.25),(-.66,.29)]; q=[(x+RR.uniform(-.05,.05),y+RR.uniform(-.035,.035)) for x,y in q]; n=len(q); tz=.075; vs=[(x,y,-.16) for x,y in q]+[(x,y,tz-.02) for x,y in q]+[(x*.95,y*.90,tz+RR.uniform(-.008,.008)) for x,y in q]
    m.add(vs,[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[[n+i,n+(i+1)%n,2*n+(i+1)%n,2*n+i] for i in range(n)]+[[2*n+i for i in range(n)]],['#a39c8a','#938d7e'][k],lay=arch.PLAIN,jit=.05); m.ao(.4,.5,10,False); m.obj(f'slab{k}')
# 壺穴岩盤與瀑布岩階
import rockbed
for k in range(2): rockbed.pothole(PlainMesh,k).obj(f'pothole{k}')
rockbed.fall(PlainMesh).obj('fall')
# ---- 植物：樟樹、江某、竹叢、榕樹、灌木、茶、菁在 trees.py；筆筒樹與香蕉在下面
import trees; trees.build()
# 筆筒樹：單幹、橢圓形葉痕螺旋排列、基部一圈黑褐色氣根；葉三回羽狀，長三、四公尺，頂端有金褐色的捲葉
TH=3.7
def fernbole(m,n=10,rings=11):
    vs=[];fs=[];cs=[]; dk,md,lt,rt=[lin(c) for c in('#4c3b2c','#5b4a38','#b3a283','#2c211a')]; cx=lambda z:.10*math.sin(z*.9)-.02*z; rd=lambda z:.120+.17*(max(0,1-(z+.1)/1.15) if z>-.1 else 1)**1.6+.03*max(0,(z-TH+.35)/.35)
    for r in range(rings+1):
        z=-1.2+(TH+1.2)*r/rings; base=max(0,1-(z+.1)/1.15) if z>-.1 else 1; q=rd(z)
        for a in range(n): t=2*pi*a/n; k=1+.10*base*math.sin(a*2.6+r*1.9); vs.append((cx(z)+q*k*math.cos(t),q*k*math.sin(t),z))
    for r in range(rings):
        for a in range(n):
            fs.append([r*n+a,r*n+(a+1)%n,(r+1)*n+(a+1)%n,(r+1)*n+a]); z=-1.2+(TH+1.2)*(r+.5)/rings; k=min(1,max(0,(z-.25)/.7)); cs.append([rt[i]*(1-k)+md[i]*k for i in range(3)])
    o=len(m.v); m.v+=[Vector(v) for v in vs]
    for f,c in zip(fs,cs): m.f.append([o+x for x in f]); m.c.append([(*c,1)]*4); m.sm.append(True); m.uv.append([(0,0)]*4); m.n.append(None)
    # 葉痕：直立的橢圓，淺色外圈、深色芯，隔行錯開
    z=.62; row=0
    while z<TH-.16:
        q=rd(z)+.006; m_=6; hh=.088; ww=q*math.sin(pi/m_)*.80; fd=min(1,(z-.45)/.5)
        for i in range(m_):
            t=2*pi*(i+.5*(row%2))/m_+z*.10; O=Vector((math.cos(t),math.sin(t),0)); X_=Vector((-O.y,O.x,0)); c=Vector((cx(z),0,z))+O*q
            for sc,off,cl in((1.,0,[lt[k]*(.62+.38*fd) for k in range(3)]),(.52,.005,dk)):
                P=[c+O*(off-.20*ww*sc*abs(math.cos(b_))*.9)+X_*(ww*sc*math.cos(b_))+Vector((0,0,hh*sc*math.sin(b_))) for b_ in[2*pi*j/(7 if sc>.9 else 5) for j in range(7 if sc>.9 else 5)]]; o=len(m.v); m.v+=P; m.f.append(list(range(o,o+len(P)))); m.c.append([(*[x*R.uniform(.94,1.06) for x in cl],1)]*len(P)); m.sm.append(False); m.uv.append([(0,0)]*len(P)); m.n.append(None)
        z+=hh*1.72; row+=1
def crozier(m,a,h=.75):   # 捲葉
    d=Vector((math.cos(a),math.sin(a),0)); P=[]; b=Vector((.10*math.sin(TH*.9)-.02*TH,0,TH-.08))
    for k in range(5): P.append(b+d*(.10+.16*(k/4)**2)+Vector((0,0,h*k/4)))
    c0=P[-1]+d*.13
    for k in range(1,11): r=.13*(1-k/13); t=pi-k*.72; P.append(c0+d*(r*math.cos(t))+Vector((0,0,r*math.sin(t))))
    m.tube([tuple(p) for p in P],[.030]*3+[.028,.026]+[.024-.0012*k for k in range(10)],'#8f7644',n=5)
t=Mesh(); fernbole(t); [crozier(t,a,h) for a,h in((.6,.42),(3.4,.58))]
def fronds(m,n,L,z,col,cell=3,droop=1.,e0=(.45,.85),wd=.30,seg=6,cx=0.,seed=0.):
    ux,uy=.5,0
    for i in range(n):
        a=i*2.39996+seed+R.uniform(-.10,.10); e=e0[0]+(e0[1]-e0[0])*((i*.618)%1); L_=L*R.uniform(.88,1.06); d=Vector((math.cos(a),math.sin(a),0)); tw=R.uniform(-.25,.25); sd=(Vector((-d.y,d.x,0))+Vector((0,0,tw)))*wd*L_; cl=lin(R.choice(col)); o=len(m.v); dr=droop*(.62+.42*(1-(e-e0[0])/(e0[1]-e0[0]+1e-6)))
        for k in range(seg+1):
            u=k/seg; p=Vector((cx,0,z))+d*(L_*(u*.98-.10*u*u))+Vector((0,0,L_*(e*u-dr*u**2.1))); vd=Vector((0,0,.10*L_*(.5+.9*u))); m.v+=[p-sd-vd,p,p+sd-vd]
        for k in range(seg):
            for j in(0,1):
                f=[o+k*3+j,o+(k+1)*3+j,o+(k+1)*3+j+1,o+k*3+j+1]; u0,u1=k/seg,(k+1)/seg; v0,v1=j/2,(j+1)/2
                m.f.append(f); g=.66+.46*u0+.10*(e-.5); m.c.append([(*[x*g for x in cl],1)]*4); m.sm.append(True); m.uv.append([(ux+.004+.492*u0,uy+.01+.48*v0),(ux+.004+.492*u1,uy+.01+.48*v0),(ux+.004+.492*u1,uy+.01+.48*v1),(ux+.004+.492*u0,uy+.01+.48*v1)]); sN=Vector((-d.y,d.x,0))*(-.30 if j==0 else .30); nn=(Vector((0,0,1))+d*.6*u0+sN).normalized(); m.n.append([nn]*4)
CXF=.10*math.sin(TH*.9)-.02*TH
t.ao(1,.35,8); t.obj('fern_trunk'); m=Mesh(); fronds(m,15,2.9,TH-.02,['#6f9a45','#82a94f','#5e8a3e','#76a049'],cx=CXF,e0=(.42,1.05),droop=.86); m.obj('fern_leaf',uv=True,mat='leaf'); m=Mesh(); fronds(m,8,2.9,TH-.02,['#76a049','#668f42'],cx=CXF,seg=4,wd=.34,e0=(.42,1.05),droop=.86); m.obj('fern_leafL',uv=True,mat='leaf')
m=Mesh(); fronds(m,9,1.0,.08,['#7fa24e','#6a9142','#8aae58'],droop=.85,e0=(.55,1.0),wd=.27,seg=4); m.obj('fernlow',uv=True,mat='leaf')
# 香蕉
# 北蕉：葉鞘疊成的假莖、長槳形葉先挺後垂、葉緣被風撕開；一主莖帶兩株吸芽
def banana(lo):
    RC=random.Random(77); m=Mesh(); K=6 if lo else 10
    def bleaf(P0,az,L,w0,rise,droop,col,dead=False):
        d=Vector((math.cos(az),math.sin(az),0)); s=Vector((-d.y,d.x,0)); C=[]; hx=0; hz=0
        for k in range(K):
            u=k/(K-1); th=rise-(rise+droop)*u**1.35; C.append(P0+d*hx+Vector((0,0,hz))); hx+=L/(K-1)*math.cos(th); hz+=L/(K-1)*math.sin(th)
        def wd(u): return w0*(0 if u<.10 else math.sin(math.pi*min(1,((u-.10)/.90)**.62*.93+.05)))
        m.tube([c[:] for c in C],[.034*(1-.85*k/(K-1))+.004 for k in range(K)],'#7a5a38' if dead else '#b9c878',n=3 if lo else 4)
        for sd in(1,-1):
            dj=0; e=lambda u,c,q,f: c+s*sd*wd(u)*(1-.35*f)+Vector((0,0,wd(u)*(.30-1.5*max(0,f)-.45*q)))
            def row(k,f,t=0.): u=k/(K-1); c=C[k]; o=e(u,c,0,f); return [c[:],(c.lerp(o,.55)+Vector((0,0,.02)))[:],(e(u,c,1,f)-d*t)[:]]
            def leafpart(V):      # 一段葉面：中肋、中間、葉緣三點一排
                n=len(V)//3; g=[[j*3+i,j*3+i+1,(j+1)*3+i+1,(j+1)*3+i] for j in range(n-1) for i in(0,1)]; P=[Vector(p) for p in V]; up=(P[1]-P[0]).cross(P[3]-P[0]).z<0; g=[x[::-1] for x in g] if not up else g; m.add(V+V,[x[::-1] for x in g]+[[3*n+i for i in x] for x in g],col,smooth=True,jit=.05)
            V=row(1,-.10+(.55 if dead else 0))
            for k in range(1,K-1):
                f=-.10+dj+(.55 if dead else 0)
                if RC.random()<.42 and k>1: leafpart(V); dj=RC.uniform(0,.16); f=-.10+dj+(.55 if dead else 0); V=row(k,f,-.012)     # 撕口：這一段比前一段垂得多
                V+=row(k+1,f,.012)
            leafpart(V)
    def bstem(x,y,h,r,n,L,w,seed,lean=(0,0)):
        P=[(x+lean[0]*t*t,y+lean[1]*t*t,-.25+(h+.25)*t) for t in(0,.12,.4,.75,1)]; m.tube(P,[r*1.22,r*1.08,r,r*.82,r*.55],lambda v:'#8d6f49' if v.z<.16*h else '#a3a660' if v.z<.62*h else '#a9bd68',n=5 if lo else 9); T=Vector(P[-1])
        for i in range(0 if lo else 3):   # 乾掉的葉鞘
            a=seed+i*2.1; b=Vector((math.cos(a),math.sin(a),0)); t=Vector((-b.y,b.x,0)); q=Vector((x,y,0))+b*r*1.03; z=h*(.22+.17*i); vs=[(q+t*.07+Vector((0,0,z)))[:],(q-t*.07+Vector((0,0,z)))[:],(q-t*.05+b*.04+Vector((0,0,z-.34)))[:],(q+t*.05+b*.05+Vector((0,0,z-.30)))[:]]; m.add(vs,[[0,1,2,3],[3,2,1,0]],'#94744a',jit=.1)
        for i in range(n):
            k=i/max(1,n-1); az=seed+i*2.4; bleaf(T-Vector((0,0,.10+.05*(n-i)*.2)),az,L*(.86+.22*RC.random()),w,1.42-.95*(1-k),.35+.62*(1-k),RC.choice(['#7fa846','#8fb552','#9cc05c'] if k>.4 else ['#6f983f','#7fa846']))
        return T
    T=bstem(0,0,2.05,.155,8,1.75,.30,.3,(.10,.04)); bstem(.46,.30,1.12,.095,5,1.05,.19,1.4,(.12,.08)); bstem(-.36,.38,.62,.065,4,.72,.13,2.6,(-.06,.06))
    bleaf(T-Vector((0,0,.30)),2.0,1.25,.20,-.55,1.05,'#a08552',True); bleaf(T-Vector((0,0,.34)),4.6,1.15,.18,-.75,.95,'#93784a',True)
    Q=[T+Vector((0,0,-.05)),T+Vector((-.20,-.22,.08)),T+Vector((-.36,-.40,-.12)),T+Vector((-.39,-.43,-.55)),T+Vector((-.39,-.43,-.95))]; m.tube([q[:] for q in Q],[.035,.034,.030,.022,.016],'#8fa458',n=5)
    for j in range(0 if lo else 4):
        z=-.20-.155*j; c0=T+Vector((-.375,-.415,z))
        for i in range(6): a=i*1.047+j*.5; o=Vector((math.cos(a),math.sin(a),0)); R0=.085-.008*j; m.tube([(c0+o*.02)[:],(c0+o*R0+Vector((0,0,.015)))[:],(c0+o*R0*1.25+Vector((0,0,.095)))[:]],[.016,.021,.009],RC.choice(['#9db552','#8aa848','#b3bf5a']),n=4)
    m.lathe((Q[-1]+Vector((0,0,-.20)))[:],[(0,0),(.045,.05),(.062,.11),(.040,.18),(.014,.22)],'#7a3048',n=7)
    m.ao(1,.4,8); m.obj('banana_L' if lo else 'banana')
for lo_ in(True,False): banana(lo_)

export('env.glb'); bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('env.blend'))
pack('env')
print('faces',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
