// 動物動作。四足依真實足序：慢走為側對步序（左後、左前、右後、右前），加速成對角小跑，逃跑時後腿齊蹬。
// 步頻由腿長與速度推得，支撐期的腳掌相對地面不滑動。
import {T,clamp,lerp,sm} from './core.js';
const TAU=Math.PI*2,fr=x=>x-Math.floor(x),{sin,cos,abs,max,min}=Math;
// 站立時的腿：a 擺幅、f 屈曲量、trot 小跑起始速度、run 奔跑起始速度、bound 是否會齊蹬、sleep 臥姿
const K={jingqiang:{a:.42,f:1,trot:1.6,run:5,bound:1,lie:'deer',graze:[.95,.55]},sika:{a:.38,f:1,trot:2.2,run:7,bound:1,lie:'deer',graze:[1.25,.55]},buffalo:{a:.30,f:.8,trot:2.5,run:99,lie:'deer',graze:[.55,.25]},
 suodu:{a:.55,f:1,trot:1.2,run:3.4,bound:1,lie:'curl',graze:[.55,.35]},mengli:{a:.52,f:1,trot:1.2,run:3.4,bound:1,lie:'curl',graze:[.55,.35]},zhangwu:{a:.55,f:1,trot:.8,run:1.6,bound:1,lie:'curl',graze:[.45,.3]},jiali:{a:.50,f:.8,trot:1.6,run:5,bound:0,lie:'curl',graze:[.45,.30]},yohuan:{a:.55,f:1,trot:1,run:3,bound:1,lie:'curl',graze:[.6,.35]},shexiang:{a:.52,f:1,trot:1.2,run:3.4,bound:1,lie:'curl',graze:[.55,.35]},macaque:{a:.45,f:1,trot:1.6,run:4,bound:1,lie:'sit',graze:[.5,.5]},hukong:{a:.45,f:.5,trot:9,run:99,lie:'flat',graze:[.2,.3]}};
K.sika_f=K.sika;K.dog={a:.48,f:1,trot:1.5,run:3.8,bound:1,lie:'curl',graze:[.75,.35]};K.pig={a:.34,f:.8,trot:1.6,run:4,bound:1,lie:'deer',graze:[.40,.30]};
const OFF={w:{BL:0,FL:.25,BR:.5,FR:.75},t:{BL:0,FL:.5,BR:.5,FR:1},b:{BL:0,FL:.46,BR:.10,FR:.54}};
/** 四足：p 部件、k 種類參數、s 狀態 {v 速度(公尺/秒, 模型比例), ph 步相, sl 睡 0..1, eat 0..1, dt} */
function legs(p,k,s){const v=s.v,tr=sm(k.trot*.8,k.trot*1.3,v),bd=k.bound?sm(k.run*.85,k.run*1.1,v):0,on=sm(.02,.25,v),duty=lerp(lerp(.66,.52,tr),.36,bd),A=k.a*lerp(.75,1.25,clamp(v/(k.run>90?4:k.run)))*on;
 for(const q of['BL','FL','BR','FR']){const F=q[0]==='F',o=lerp(lerp(OFF.w[q],OFF.t[q],tr),OFF.b[q],bd),u=fr(s.ph-o);let x,l=0;if(u<duty)x=1-2*u/duty;else{const t=(u-duty)/(1-duty);x=-1+2*t*t*(3-2*t);l=sin(Math.PI*t)}l*=k.f*on*(1+bd*.4);
  let a=-x*A,m,f;if(F){a-=l*.18;m=-l*.55+max(0,-x)*A*.25;f=l*1.15}else{a-=l*.28;m=l*.75-max(0,-x)*A*.15;f=-l*.55}
  const z=s.sl;if(z>.01){const t=k.lie==='deer'?(F?[.89,-2.25,3.02]:[-.73,1.33,-1.89]):k.lie==='sit'?(F?[-.12,.10,0]:[-1.35,2.0,-.75]):F?[.65,-1.73,1.08]:[-.68,1.18,-1.70];a=lerp(a,t[0],z);m=lerp(m,t[1],z);f=lerp(f,t[2],z)}
  p['leg'+q].rotation.x=a;p['mid'+q].rotation.x=m;p['foot'+q].rotation.x=f}
 return{tr,bd,on,A}}
/** 腿長（髖高）推步頻：支撐期走過的距離＝速度×時間 */
export function stride(o,v){const u=o.userData,k=K[u.fauna];if(!k)return v;const L=u.parts.legFL.userData.at[1]*u.sc,bd=k.bound?sm(k.run*.85,k.run*1.1,v/u.sc):0,tr=sm(k.trot*.8,k.trot*1.3,v/u.sc),duty=lerp(lerp(.66,.52,tr),.36,bd),A=k.a*lerp(.75,1.25,clamp(v/u.sc/(k.run>90?4:k.run)));return min(4.2,v*duty/(2*L*sin(A)+1e-3))}
const S1=(p,n,x,y,z,k)=>{const r=p[n].rotation;r.x=lerp(r.x,x,k);r.y=lerp(r.y,y,k);r.z=lerp(r.z,z,k)};
// 蛙跳時腿骨指向目標方向（骨頭靜止時皆無旋轉，直接由靜止方向轉到目標方向）
const v=(x,y,z)=>new T.Vector3(x,y,z).normalize(),Q=()=>new T.Quaternion(),I4=Q(),qa=Q(),qb=Q(),qc=Q(),FR_={B:[[v(.062,-.008,.080),v(.30,-.05,-1)],[v(-.030,-.040,-.097),v(.12,-.22,-1)],[v(.012,-.012,.052),v(.10,-.55,-1)]],F:[[v(.034,-.032,-.015),v(.45,-.55,-.7),v(.3,-.7,.5)],[v(-.008,-.038,.037),v(.05,-.45,-.9),v(0,-.55,.85)],[v(-.002,-.010,.010),v(0,-.3,-1),v(0,-.2,1)]]},t1=new T.Vector3(),t2=new T.Vector3();
function frogLeg(p,q,m,k,up){const f=FR_[q[0]],par=Q();for(let i=0;i<3;i++){const b=p[['leg','mid','foot'][i]+q];t1.copy(f[i][0]);t2.copy(f[i][q[0]==='F'&&up<0?2:1]);t1.x*=m;t2.x*=m;qa.setFromUnitVectors(t1,t2);qb.copy(par).invert().multiply(qa);b.quaternion.copy(I4).slerp(qb,k);par.multiply(b.quaternion)}}
/** 收翅／展翅：fold 1 收 0 展，f 拍翅角 */
function wings(p,fold,f,k,o=[1.25,1.42,.62]){for(const s of['L','R']){const g=s==='L'?1:-1,w=p['wing'+s];w.rotation.order='YXZ';const rx=fold*o[0],ry=g*fold*o[1],rz=g*f*(1-fold)-g*fold*(o[3]??.26);w.rotation.x=lerp(w.rotation.x,rx,k);w.rotation.y=lerp(w.rotation.y,ry,k);w.rotation.z=fold>.5?lerp(w.rotation.z,rz,k):rz;w.scale.x=lerp(w.scale.x,lerp(1,o[2],fold),k);w.scale.z=lerp(w.scale.z,lerp(1,.60,fold),k)}}
/** 每幀呼叫。s：{v,ph,t,id,sl,eat,look,al,run,air,hop,fly,hide,dt,wind,charge,sit} */
export function pose(o,s){const u=o.userData,p=u.parts,n=u.fauna,k=K[n],B=p.bodyG,rest=B.userData.rest,t=s.t,id=s.id,e=min(1,(s.dt||.016)*9),br=sin(t*(s.sl>.5?1.3:2.4)+id);u.sl=lerp(u.sl||0,s.sl||0,min(1,(s.dt||.016)*3));u.et=lerp(u.et||0,s.eat||0,min(1,(s.dt||.016)*5));const sl=u.sl,et=u.et,ph=s.ph,look=s.look||0;
 p.body.scale.set(1+br*.008,1+br*.012,1);
 if(k){const v=s.v/u.sc,g=legs(p,k,{v,ph,sl:n==='macaque'?max(sl,u.st||0):sl}),L=p.legFL.userData.at[1];const c2=cos(ph*TAU*2),c1=sin(ph*TAU);
  const lie=k.lie==='deer'?L*.62:k.lie==='sit'?L*.43:k.lie==='flat'?L*.5:L*.55;const zz=n==='macaque'?max(sl,u.st||0):sl;
  B.position.y=rest.y-zz*lie+L*(g.on*(1-g.bd)*.035*c2+g.bd*.16*(cos((ph-.62)*TAU)));B.rotation.x=g.bd*.17*sin((ph-.12)*TAU)+(k.lie==='sit'?-zz*.75:0);B.rotation.z=g.on*(1-g.bd)*.03*c1;B.rotation.y=g.on*(1-g.bd)*.04*c1;
  if(k.lie==='sit'){for(const q of['FL','FR'])p['leg'+q].rotation.x+=zz*.62}
  p.body.rotation.x=lerp(p.body.rotation.x,(s.charge?.12:0)-g.bd*.10*sin((ph-.3)*TAU),e);
  const cr=k.lie==='curl'?sl:0;const nk=k.graze[0]*et+(k.lie==='deer'?.28*sl:k.lie==='sit'?(.25+.45*sl)*zz:.35*sl)-(s.al>.3?.12:0)+g.on*.05*cos(ph*TAU*2+.6)-B.rotation.x*.8;
  S1(p,'neck',nk,look*.35+cr*.75,0,e);S1(p,'head',k.graze[1]*et+sl*.30+et*sin(t*8.5+id)*.05+br*.02+(s.charge?.35:0)-0,look*.6+cr*.55,(look*.10),e);
  if(s.daze){p.head.rotation.z=sin(t*7)*.35;p.neck.rotation.y=sin(t*3.5)*.3;B.rotation.z=sin(t*3.5+.6)*.07}
  const run=g.bd;if(n==='jingqiang'||k===K.sika){S1(p,'tail',run*1.9+(s.al>.6?.9:0)+sin(t*7+id)*.10*(sin(t*.7+id)>.4),0,0,e)}
  else if(n==='dog')S1(p,'tail',.05,sin(t*(s.happy?13:3)+id)*(s.happy?.55:.12),0,e),S1(p,'tail2',0,sin(t*(s.happy?13:3)+id-.6)*(s.happy?.4:.1),0,e);
  else if(n==='buffalo'||n==='pig')S1(p,'tail',.05,0,sin(t*2.1+id)*.35,e),S1(p,'tail2',0,0,sin(t*2.1+id-.7)*.45,e);
  else{const w=sin(t*(run>.5?9:1.7)+id),cu=cr*1.1;S1(p,'tail',-run*.25+(n==='jiali'?(s.wind?.25:-.02):-.05),w*.12*(1+g.on)+cu*.8,0,e);S1(p,'tail2',-.08-run*.1,sin(t*(run>.5?9:1.7)+id-.9)*.20+cu*1.1,0,e)}
  if(n==='zhangwu'){const f=s.fly?1:0;u.fl=lerp(u.fl||0,f,e);for(const q of['L','R'])p['wing'+q].scale.x=.05+u.fl*1.0;if(u.fl>.02){for(const q of['FL','FR']){p['leg'+q].rotation.x=lerp(p['leg'+q].rotation.x,-1.15,u.fl);p['leg'+q].rotation.z=(q[1]==='L'?1:-1)*u.fl*1.0;p['mid'+q].rotation.x*=1-u.fl}for(const q of['BL','BR']){p['leg'+q].rotation.x=lerp(p['leg'+q].rotation.x,.95,u.fl);p['leg'+q].rotation.z=(q[1]==='L'?1:-1)*u.fl*.9;p['mid'+q].rotation.x*=1-u.fl}p.tail.rotation.x*=1-u.fl}else for(const q of['FL','FR','BL','BR'])p['leg'+q].rotation.z=0}
  if(s.wind){B.position.x=sin(t*46)*L*.045;S1(p,'head',.42,0,0,e);p.legFL.rotation.x-=max(0,sin(t*13))*.55}else B.position.x=0;
  if(n==='hukong'){u.hd=lerp(u.hd||0,s.hide?1:0,min(1,(s.dt||.016)*7));const h=u.hd;p.neck.scale.setScalar(max(.02,1-h));for(const q of['FL','FR','BL','BR'])p['leg'+q].scale.setScalar(max(.02,1-h*.92));p.tail.scale.setScalar(max(.02,1-h));B.position.y=rest.y-h*.030+g.on*.003*c2}
  return}
 if(n==='beiwa'){const h=s.hop>.02?1:0,up=clamp(s.air||0,-1,1);u.hp=lerp(u.hp||0,h,min(1,(s.dt||.016)*16));const q=u.hp;for(const g of['L','R']){const m=g==='L'?1:-1;frogLeg(p,'B'+g,m,q*(.35+.65*clamp(up+.6)),up);frogLeg(p,'F'+g,m,q*.8,up)}
  const sq=(s.sl?.0:0)+abs(br)*.004;B.position.y=rest.y-sq-sl*.012;B.rotation.x=lerp(B.rotation.x,-q*up*.45,e);S1(p,'neck',et*.28+sl*.12,look*.2,0,e);S1(p,'head',et*.18*(1+sin(t*9)*.3)+sl*.08,look*.18,0,e);p.body.scale.set(1+br*.012,1+br*.02+q*.05,1);return}
 if(n==='dengying'){const f=sin(t*52+id);for(const g of['L','R']){const m=g==='L'?1:-1;p['wing'+g].rotation.order='YXZ';p['wing'+g].rotation.set(-.35,m*1.05,m*(.55+f*.45))}B.position.y=rest.y+sin(t*2+id)*.01;B.rotation.x=.22;S1(p,'head',.1+br*.05,look*.4,0,e);return}
 // 鳥
 const fly=s.fly?1:0;u.fl=lerp(u.fl||0,fly,min(1,(s.dt||.016)*8));const F=u.fl,big=n==='egret'?5.2:n==='pheasant'||n==='rooster'||n==='hen'?15:11;wings(p,1-F,sin(t*big+id)*(n==='egret'?.55:.75)+.12,min(1,(s.dt||.016)*(fly?14:8)),n==='egret'?[1.05,1.46,.86,.22]:n==='pheasant'?[1.05,1.46,.80,.10]:[1.0,1.46,.80,.24]);
 const w=sin(ph*TAU),on=sm(.02,.3,s.v)*(1-F),hopB=n==='lanxin'||n==='zixiao';p.legFL.rotation.x=lerp(hopB?-on*.35*w:-w*.55*on,1.25,F);p.legFR.rotation.x=lerp(hopB?-on*.35*w:w*.55*on,1.25,F);p.midFL.rotation.x=lerp(max(0,cos(ph*TAU))*.9*on*(hopB?.4:1),.25,F);p.midFR.rotation.x=lerp(max(0,(hopB?1:-1)*cos(ph*TAU))*.9*on*(hopB?.4:1),.25,F);
 B.position.y=rest.y+(hopB?abs(w)*.045*on:abs(w)*.006*on)-sl*.03+F*sin(t*big+id+2.2)*.012;B.rotation.x=lerp(B.rotation.x,et*.35*(n==='egret'?.6:1)-F*.02,e);
 const peck=et*(sin(t*3.1+id)>-.2?1:.35),bob=n==='egret'?0:sin(ph*TAU*2)*.10*on;S1(p,'neck',n==='egret'?peck*1.15-F*1.15:peck*.75+bob+F*.25,look*.45+(sl?.9:0),0,e*(et?1.4:1));S1(p,'head',n==='egret'?peck*.35+F*1.25:peck*.45-bob*1.4-F*.15+sl*.4,look*.75+(sl?1.2:0)+(on<.2&&!et?sin(Math.floor(t*.9+id)*7.3)*.45:0),0,e*1.3);
 if(n==='zixiao'){const q=max(0,sin(t*1.9+id))**14*(1-F)*(1-sl)+F*.5;p.tail.scale.x=lerp(p.tail.scale.x,1+q*1.5,e);p.tail2.scale.x=lerp(p.tail2.scale.x,1+q*.8,e);S1(p,'tail',-.10*q+F*.05,0,0,e*1.5);S1(p,'tail2',-.10*q+F*.05,0,0,e*1.5);return}
 S1(p,'tail',-.04+F*.05+sin(t*1.3+id)*.03,0,0,e);S1(p,'tail2',-.02+F*.05+sin(t*1.3+id-.5)*.04,0,0,e)}
// 標本照用的示範動作
export function demo(o,m,t){const u=o.userData;if(m==='sit')u.st=1;const k=K[u.fauna],v=m==='walk'?(k?k.trot*.6*u.sc:.6):m==='trot'?(k?k.trot*1.6*u.sc:1):m==='run'?(k?min(k.run,9)*1.3*u.sc:1.5):0;u.dp=(u.dp||0)+stride(o,v)/30;pose(o,{v,ph:u.dp,t,id:1,sl:m==='sleep'?1:0,eat:m==='eat'?1:0,look:0,al:0,fly:m==='fly',hop:m==='run'||m==='fall'?.3:0,air:m==='fall'?-.6:.6,hide:m==='hide',dt:.033})}
