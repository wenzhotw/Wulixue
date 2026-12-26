from rend import *; import person as PP, time, sys, pickle; from cast import CAST
who=sys.argv[1].split(','); 
for k in who:
    clear(); setup(); t=time.time(); ch=PP.person(**CAST[k]); R=PP.finish(ch); pickle.dump((R,ch.J),open(f'/tmp/c_{k}.pkl','wb')); print(k,'tris',sum(len(f)-2 for f in R[1]),'verts',len(R[0]),round(time.time()-t,1),flush=True)
    o=mesh('p',R[0],R[1],R[3]); o.data.normals_split_custom_set_from_vertices([tuple(n) for n in R[2]]); shot(f'/tmp/k_{k}_0.jpg',(0,0,.84),3.7,20,.15,400,600); shot(f'/tmp/k_{k}_1.jpg',(0,-.05,1.47),1.35,-22,-.02,400,440)
    if k=='hero': shot('/tmp/k_hero_2.jpg',(0,0,1.1),2.1,165,.1,400,600); shot('/tmp/k_hero_3.jpg',(0,0,1.1),1.9,60,.1,400,600)
