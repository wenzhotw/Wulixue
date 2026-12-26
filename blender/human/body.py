# 人體底：MakeHuman／MPFB 的 CC0 基礎模型，合成年齡性別、重塑卡通比例、把手臂放下
import numpy as np, json, gzip, os
D=os.environ.get('MPFB','/home/claude/ext/mpfb2')+'/src/mpfb/data/'
def load():
    V=[];F=[];g=''
    for l in open(D+'3dobjs/base.obj'):
        if l[:2]=='v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[:2]=='g ': g=l.split()[1]
        elif l[:2]=='f ': F.append((g,[int(t.split('/')[0])-1 for t in l.split()[1:]]))
    return np.array(V),F
V0,F0=load()
G=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
def grp(n): return np.concatenate([np.arange(a,b+1) for a,b in G[n]])
W=json.load(open(D+'rigs/standard/weights.game_engine.json')); W=W.get('weights',W)
def target(p):
    d=np.zeros_like(V0)
    for l in gzip.open(D+'targets/'+p+'.target.gz','rt'):
        t=l.split()
        if len(t)==4 and t[0][0]!='#': d[int(t[0])]=[float(x) for x in t[1:]]
    return d
def both(d,n,k): return target(f'{d}/l-{n}')*k+target(f'{d}/r-{n}')*k
ARM=.42   # 建模時手臂張開一點，遊戲裡再收回來
def rot(ax,a):
    ax=np.array(ax,float); ax/=np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def align(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);c=np.cross(a,b);s=np.linalg.norm(c); return np.eye(3) if s<1e-8 else rot(c,np.arctan2(s,a@b))
def body(male=.5,old=0.,weight=0.,face={},H=1.62,headk=1.3,eyek=1.4,handk=1.08):
    V=V0.copy()
    for s,ks in(('male',male),('female',1-male)):
        for a,ka in(('young',1-old),('old',old)):
            if ks*ka<=0: continue
            V+=target(f'macrodetails/asian-{s}-{a}')*ks*ka
            wn='averageweight' if weight==0 else 'maxweight' if weight>0 else 'minweight'; u=f'macrodetails/universal-{s}-{a}-averagemuscle-'
            V+=(target(u+'averageweight')*(1-abs(weight))+(target(u+wn)*abs(weight) if weight else 0))*ks*ka
    for k,v in face.items():
        d,n=k.split('/')[0],k.split('/')[-1]; V+=both(d,n,v) if d in('eyes','cheek','ears','eyebrows','hands') else target(k)*v
    V=np.c_[V[:,0],-V[:,2],V[:,1]]*.1                         # Blender 座標：z 朝上、-y 是正面
    J=lambda n:V[grp('joint-'+n)].mean(0)
    # 骨頭與變形
    B={}; n=len(V); wt=lambda ks:sum(np.bincount([int(i) for i,_ in W.get(k,[])],[w for _,w in W.get(k,[])],n) for k in ks)
    fing={s:[k for k in W if k.endswith('_'+s) and k.split('_')[0] in('thumb','index','middle','ring','pinky')] for s in 'lr'}
    M={}  # 每塊骨頭的 4x4
    def T(R,p,par=None): A=np.eye(4);A[:3,:3]=R;A[:3,3]=p-R@p; return A if par is None else par@A
    for s,sx in(('l',1),('r',-1)):
        sh,el,ha=J(s+'-shoulder'),J(s+'-elbow'),J(s+'-hand'); f3=J(s+'-finger-3-1')
        R1=align(el-sh,np.array([sx*ARM,.02,-1])); A=T(R1,sh); e2=(A@np.r_[el,1])[:3]; d2=R1@(ha-el); R2=align(d2,np.array([sx*(ARM-.05),-.10,-1])); 
        B2=T(R2,e2,None)@A; h2=(B2@np.r_[ha,1])[:3]; d3=(B2@np.r_[f3,1])[:3]-h2; R3=rot([0,0,1],-sx*.45)@align(d3,np.array([sx*(ARM-.12),-.08,-1])); C=T(R3,h2)@B2
        M['clavicle_'+s]=np.eye(4);M['upperarm_'+s]=A;M['lowerarm_'+s]=B2;M['hand_'+s]=C
        for fi,fn in enumerate(['thumb','index','middle','ring','pinky']):
            par=C
            for j in(1,2,3):
                p0=J(f'{s}-finger-{fi+1}-{j}'); p1=J(f'{s}-finger-{fi+1}-{j+1}'); k=f'{fn}_0{j}_{s}'
                q0=(par@np.r_[p0,1])[:3]; 
                palm=(C[:3,:3]@np.cross(J(s+'-finger-2-1')-ha,J(s+'-finger-5-1')-ha)); palm/=np.linalg.norm(palm); d=par[:3,:3]@(p1-p0); ax=np.cross(d,palm*sx); a=[.24,.42,.34][j-1]*(1+.12*fi) if fi else [.10,.22,.24][j-1]
                par=T(rot(ax,a),q0)@par; M[k]=par
    for s,sx in(('l',1),('r',-1)):   # 雙腳收直，腳掌保持貼地
        hp,kn,an=J(s+'-upper-leg'),J(s+'-knee'),J(s+'-ankle'); A=T(align(kn-hp,np.array([sx*.035,-.02,-1])),hp); k2=(A@np.r_[kn,1])[:3]
        C=T(align(A[:3,:3]@(an-kn),np.array([sx*.005,.03,-1])),k2)@A; a2=(C@np.r_[an,1])[:3]; Ft=T(rot([0,0,1],-sx*.10),a2)@np.array([[1,0,0,a2[0]-an[0]],[0,1,0,a2[1]-an[1]],[0,0,1,a2[2]-an[2]],[0,0,0,1.]])
        M['thigh_'+s]=A;M['calf_'+s]=C;M['foot_'+s]=Ft;M['ball_'+s]=Ft
    Vh=np.c_[V,np.ones(n)]; out=np.zeros((n,3)); tot=np.zeros(n)
    for k in W:
        w=wt([k]); A=M.get(k,np.eye(4)); out+=(Vh@A.T)[:,:3]*w[:,None]; tot+=w
    un=tot<1e-6; out[un]=V[un]; out[~un]/=tot[~un,None]
    # 接縫多的關節方塊沒有權重：手臂的關節自己換算
    JJ={}
    for s in 'lr':
        JJ['sh'+s]=J(s+'-shoulder'); JJ['el'+s]=(M['upperarm_'+s]@np.r_[J(s+'-elbow'),1])[:3]; JJ['ha'+s]=(M['lowerarm_'+s]@np.r_[J(s+'-hand'),1])[:3]
        JJ['hp'+s]=J(s+'-upper-leg');JJ['kn'+s]=(M['thigh_'+s]@np.r_[J(s+'-knee'),1])[:3];JJ['an'+s]=(M['calf_'+s]@np.r_[J(s+'-ankle'),1])[:3];JJ['to'+s]=(M['foot_'+s]@np.r_[J(s+'-foot-1'),1])[:3];JJ['ey'+s]=J(s+'-eye')
    JJ['neck']=J('neck');JJ['head']=J('head');JJ['sp1']=J('spine-1');JJ['sp3']=J('spine-3');JJ['pel']=J('pelvis')
    wh=np.clip(wt(['head'])+.35*wt(['neck_01']),0,1); eh=np.r_[grp('helper-l-eye'),grp('helper-r-eye'),grp('helper-l-eyelashes-1'),grp('helper-l-eyelashes-2'),grp('helper-r-eyelashes-1'),grp('helper-r-eyelashes-2'),grp('helper-hair')]; wh[eh]=1
    c=JJ['neck']; out+=(out-c)*(headk-1)*wh[:,None]
    for k in('head','eyl','eyr'): JJ[k]=c+(JJ[k]-c)*headk
    for s in 'lr':     # 卡通比例：把眼睛周圍整塊放大
        e=out[grp(f'helper-{s}-eye')]; e=(e.min(0)+e.max(0))/2; q=(out-e)*[1,.7,1.15]; r=np.linalg.norm(q,axis=1)/(.052*headk*1.6/1.3*10*.1); w=np.clip(1-r**2,0,1)**2*wh
        sx=1 if s=='l' else -1; out+=(out-e)*np.array([eyek-1,(eyek-1)*.35,(eyek-1)*1.12])*w[:,None]
    for s in 'lr':
        w=wt(['hand_'+s]+fing[s]); out+=(out-JJ['ha'+s])*(handk-1)*w[:,None]
    gz=out[:13380,2].min(); top=out[:13380,2].max(); k=H/(top-gz)
    f=lambda p:np.array([p[...,0]*k,p[...,1]*k,(p[...,2]-gz)*k]).T
    out=f(out); JJ={a:f(b) for a,b in JJ.items()}
    return dict(V=out,J=JJ,wt=wt,fing=fing)
faces=lambda name:[f for g,f in F0 if g==name]
if __name__=='__main__':
    b=body(); print({k:v.round(3).tolist() for k,v in b['J'].items()}); print(b['V'][:13380].min(0),b['V'][:13380].max(0)); print({g for g,_ in F0 if not g.startswith('joint')})
