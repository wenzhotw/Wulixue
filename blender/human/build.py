from rend import *; import person as PP, time, sys, pickle; from cast import CAST
who=sys.argv[1].split(','); 
for k in who:
    clear(); setup(); t=time.time(); ch=PP.person(**CAST[k]); LS=PP.lods(ch,k=='hero'); pickle.dump((LS,ch.J),open(f'/tmp/c_{k}.pkl','wb')); print(k,'tris',[sum(len(f)-2 for f in L['F']) for L in LS],'verts',[len(L['V']) for L in LS],round(time.time()-t,1),flush=True); R=[LS[0][q] for q in 'VFNC']
    if len(sys.argv)>2:
        for j,(a,q) in enumerate(((0,0),(1,0),(0,1))):
            clear(); setup(); X=LS[0]['V']+LS[0]['M'][0]*a+LS[0]['M'][1]*q; e=mesh('x',X,R[1],R[3]); e.data.normals_split_custom_set_from_vertices([tuple(n) for n in R[2]]); shot(f'/tmp/e_{k}_{j}.jpg',(0,-.05,1.47),1.1,-14,-.02,360,400)
        for j in(1,2):
            clear(); setup(); q=LS[j]; e=mesh('x',q['V'],q['F'],q['C']); e.data.normals_split_custom_set_from_vertices([tuple(n) for n in q['N']]); shot(f'/tmp/e_{k}_{j+2}.jpg',(0,0,.84),3.9,20,.15,360,400)
        clear(); setup()
    o=mesh('p',R[0],R[1],R[3]); o.data.normals_split_custom_set_from_vertices([tuple(n) for n in R[2]]); shot(f'/tmp/k_{k}_0.jpg',(0,0,.84),3.7,20,.15,400,600); shot(f'/tmp/k_{k}_1.jpg',(0,-.05,1.47),1.35,-22,-.02,400,440)
    if k=='hero': shot('/tmp/k_hero_2.jpg',(0,0,1.1),2.1,165,.1,400,600); shot('/tmp/k_hero_3.jpg',(0,0,1.1),1.9,60,.1,400,600)
