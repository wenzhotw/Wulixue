// 主角、人物、物靈、霧里薛
import {T,V3,clamp,lerp,sm,angd,rng,H,nrm,build,mats,toon,U,WORLD} from './core.js';
import {scene,ground,water,collide,inHide,riverDist,creekDist,env_} from './world.js';
import {SPIRITS,NPCS} from './data.js';
const PI=Math.PI,R=rng(77);
function big(root){if(root.userData.human)return;const p=root.userData.parts;if(p.head){p.head.scale.setScalar(1.2);p.head.position.y-=.035}}
export function animHuman(p,ph,sp,o={}){ // sp 0..1 走 1..2 跑
 const w=Math.min(sp,1),r=clamp(sp-1),s=Math.sin(ph),c=Math.cos(ph),A=.55*w+.38*r,cr=o.crouch||0,air=o.air||0,k=.35;const set=(q,x,y=0,z=0)=>{q.rotation.x=lerp(q.rotation.x,x,k);q.rotation.y=lerp(q.rotation.y,y,k);q.rotation.z=lerp(q.rotation.z,z,k)};
 set(p.legL,-s*A-cr*1.15-air*.5,0,.03);set(p.legR,s*A-cr*.85+air*.25,0,-.03);set(p.shinL,(Math.max(0,c)*.95*(w*.75+r*.6))+cr*1.75+air*.9);set(p.shinR,(Math.max(0,-c)*.95*(w*.75+r*.6))+cr*1.55+air*.4);
 const br=Math.sin(U.uTime.value*1.7+(o.id||0))*.03;
 if(o.glide){set(p.armL,-2.75,0,.42);set(p.armR,-2.75,0,-.42);set(p.foreL,-.1);set(p.foreR,-.1)}
 else if(o.brush){set(p.armR,-1.25,0,.12);set(p.foreR,-.75+Math.sin(U.uTime.value*9)*.10*o.brush,0,Math.cos(U.uTime.value*7)*.12);set(p.armL,-.75,0,.05);set(p.foreL,-1.1,0,-.5)}
 else if(o.swim){set(p.armL,-1.9+s*.9,0,.5+c*.4);set(p.armR,-1.9-s*.9,0,-.5-c*.4);set(p.foreL,-.3);set(p.foreR,-.3)}
 else{const g=o.gest||0;set(p.armL,s*A*.95+br+air*-.6,0,.10+air*.7+r*.1);set(p.armR,-s*A*.95+br-air*.6-g*(.9+.25*Math.sin(U.uTime.value*3.1)),0,-.10-air*.7-r*.1);set(p.foreL,-.18-r*.95-w*.12);set(p.foreR,-.18-r*.95-w*.12-g*.7)}
 set(p.torso,.03+r*.24+cr*.55+(o.glide?.75:0)+br*.5,s*.10*(w+r),0);set(p.head,-r*.14-cr*.4-(o.glide?.55:0)+(o.nod||0),(o.look||0)-s*.06*w,0);
 if(p.queue)set(p.queue,.10+sp*.28+(o.glide?.6:0)+Math.abs(c)*.10*w+air*.4,0,s*.12*w);
 p.hip.position.y=lerp(p.hip.position.y,.80-cr*.27+Math.abs(c)*.045*w+r*.02-(o.swim?.1:0),k)}
// ---- 主角
export let hero,wing;const mkWing=()=>{const g=new T.BufferGeometry(),p=[],c=[],ix=[],n=10,m=6;for(let i=0;i<=n;i++){const u=i/n*2-1,ch=.78*Math.pow(1-Math.pow(Math.abs(u),2.2),.55);for(let j=0;j<=m;j++){const v=j/m*2-1;p.push(u*1.75,-.42*u*u+.12*(1-v*v)-Math.abs(v)*.04,v*ch-.18*Math.abs(u));const vein=Math.abs(v)<.12||((i+j)%3==0)?1.2:1;const k=(.75+.35*(1-Math.abs(u)))*vein;c.push(.24*k,.42*k,.10*k)}}for(let i=0;i<n;i++)for(let j=0;j<m;j++){const a=i*(m+1)+j;ix.push(a,a+1,a+m+1,a+1,a+m+2,a+m+1)}g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('color',new T.Float32BufferAttribute(c,3));g.setIndex(ix);g.computeVertexNormals();const q=new T.Mesh(g,toon({side:T.DoubleSide},{rim:.5,key:'wing'}));q.position.set(0,2.02,.12);q.castShadow=true;q.visible=false;return q};
// 描繪時握在右手的毛筆
let pen;const mkPen=()=>{const o=new T.Group(),S=(r0,r1,h,y,c)=>{const g=new T.CylinderGeometry(r1,r0,h,9),n=g.attributes.position.count,k=new T.Color(c),a=new Float32Array(n*3);for(let i=0;i<n;i++)a.set([k.r,k.g,k.b],i*3);g.setAttribute('color',new T.BufferAttribute(a,3));const m=new T.Mesh(g,mats.char);m.position.y=y;m.castShadow=true;o.add(m)};S(.0075,.0085,.26,.13,0xb98a4e);S(.011,.0095,.03,-.005,0x3a2a22);S(.001,.0115,.055,-.045,0x1d1a22);o.visible=false;return o};
export function buildHero(){hero=build('hero');big(hero);scene.add(hero);wing=mkWing();hero.add(wing);pen=mkPen();const f=hero.userData.parts.foreR;pen.position.set(-.115,-.325,.045);pen.rotation.set(1.25,0,.25);f.add(pen)}
export const P={pos:V3(-14,2.2,-50),vel:V3(),yaw:PI,ph:0,on:true,crouch:0,hidden:false,glide:false,swim:false,state:'',stun:0,air:0,ab:{glide:false,water:false,dash:false},noise:0,sp:0};
export function movePlayer(dt,ix,iz,run,jump,crouch,camYaw,sfx,brush){
 const p=P.pos,v=P.vel;let m=Math.hypot(ix,iz);if(m>1){ix/=m;iz/=m;m=1}
 if(P.stun>0){P.stun-=dt;ix=iz=m=0}
 P.crouch=lerp(P.crouch,crouch&&P.on&&!P.swim?1:0,1-Math.exp(-12*dt));
 const wl=water(p.x,p.z),g0=H(p.x,p.z),depth=wl-g0;const inW=wl>-50&&depth>1.05&&p.y<wl-.55;const skate=P.ab.water&&run&&m>.5&&wl>-50&&depth>.25&&p.y>wl-1.6&&!P.glide&&v.y<1;
 P.swim=inW&&!skate;
 let mx=P.swim?2.9:brush?2.1:crouch?2.3:run?(P.ab.dash?10.4:8.2):4.3;if(skate)mx=11.5;if(!P.swim&&!skate&&depth>.35&&p.y<wl)mx*=.62;
 const s=Math.sin(camYaw),c=Math.cos(camYaw),dx=ix*c+iz*s,dz=-ix*s+iz*c; // 鏡頭方向
 if(P.glide){const f=V3(Math.sin(P.yaw),0,Math.cos(P.yaw));if(m>.15)P.yaw+=clamp(angd(P.yaw,Math.atan2(dx,dz)),-1.7*dt,1.7*dt);const sp=lerp(Math.hypot(v.x,v.z),12.5,1-Math.exp(-1.4*dt));v.x=f.x*sp;v.z=f.z*sp;v.y=lerp(v.y,-1.75,1-Math.exp(-4*dt))}
 else{const a=P.on||P.swim||skate?11:2.6,k=1-Math.exp(-a*dt);v.x=lerp(v.x,dx*mx*m,k);v.z=lerp(v.z,dz*mx*m,k);if(m>.08&&!brush)P.yaw+=angd(P.yaw,Math.atan2(dx,dz))*(1-Math.exp(-13*dt));v.y-=21*dt}
 // 坡度：陡坡不能硬爬
 const n=nrm(p.x,p.z,.9);if(P.on&&n.y<.74&&!P.swim&&Math.abs(ground(p.x,p.z,p.y+.3)-g0)<.05){const up=-(v.x*n.x+v.z*n.z)/Math.hypot(n.x,n.z);if(up>0){const f=sm(.74,.56,n.y);v.x+=n.x/Math.hypot(n.x,n.z)*up*f;v.z+=n.z/Math.hypot(n.x,n.z)*up*f}if(n.y<.6){v.x+=n.x*22*dt;v.z+=n.z*22*dt}}
 p.x=clamp(p.x+v.x*dt,-436,436);p.z=clamp(p.z+v.z*dt,-436,436);p.y+=v.y*dt;const py=p.y;collide(p,.34);
 let g=ground(p.x,p.z,p.y+.35);if(skate)g=Math.max(g,wl+.02);const was=P.on;
 if(P.swim){const f=wl-1.12;p.y=lerp(p.y,Math.max(f+Math.sin(U.uTime.value*2)*.04,g),1-Math.exp(-8*dt));v.y=0;P.on=true;P.glide=false}
 else if(p.y<=g+(was&&v.y<=0?.45:0)){if(!was&&v.y<-6)sfx('land');p.y=was?lerp(p.y,g,1-Math.exp(-24*dt)):g;if(p.y<g)p.y=g;v.y=Math.max(v.y,0)*0;P.on=true;P.glide=false}else P.on=false;
 if(jump){if(P.on){v.y=P.swim?6:7.9;P.on=false;p.y+=.08;P.swim=false;sfx('jump')}else if(P.ab.glide&&!P.glide&&v.y<5.5){P.glide=true;v.y=Math.max(v.y,1.2);sfx('glide')}else if(P.glide){P.glide=false}}
 const sp=Math.hypot(v.x,v.z);P.sp=sp;P.skate=skate;P.air=lerp(P.air,P.on||P.glide?0:1,1-Math.exp(-10*dt));
 const last=P.ph;P.ph+=dt*(P.swim?4:sp<5?sp*2.25:5.6+sp*.72);if(P.on&&sp>.6&&Math.floor(P.ph/PI)!==Math.floor(last/PI))sfx(P.swim||depth>.1&&p.y<wl+.3?'splash':'step',P.crouch>.5?.25:run?1:.55);
 if(pen)pen.visible=!!brush;P.hidden=P.crouch>.6&&inHide(p.x,p.z);P.noise=P.hidden&&sp<2.6?.05:P.crouch>.6?.30:sp>5?2.3:sp>.4?1:.7;
 hero.position.copy(p);hero.rotation.y=P.yaw;wing.visible=P.glide;if(P.glide){const w=1+Math.sin(U.uTime.value*7)*.015;wing.scale.set(w,1,1);hero.rotation.z=lerp(hero.rotation.z,clamp(-angd(P.yaw,m>.15?Math.atan2(dx,dz):P.yaw)*.45,-.4,.4),.08)}else hero.rotation.z*=.8;
 if(P.stun>0){hero.rotation.x=-Math.min(1,P.stun*3)*1.2;hero.position.y+=.1}else hero.rotation.x*=.7;
 animHuman(hero.userData.parts,P.ph,sp<5?sp/4.3:1+clamp((sp-4.3)/4.5),{crouch:P.crouch*.8,air:P.air,glide:P.glide,swim:P.swim,brush});
 if(hero.userData.face)hero.userData.face(U.uTime.value,0);U.uPlayer.value.copy(p)}
// ---- 人物
let lodK=1;export const setLodScale=k=>lodK=k; // 畫質低時提早換成簡單的模型
export const npcs=[];
export function buildNPC(){for(const id in NPCS){const d=NPCS[id],o=build(id);big(o);o.position.set(d.x,ground(d.x,d.z),d.z);o.rotation.y=d.face;scene.add(o);npcs.push({id,d,o,p:o.userData.parts,talk:0,y0:d.face})}
 for(const[k,x,z,f]of[['merchant',-63,-172,2.2],['farmer',-104,-176,1.1],['teawoman',-146,246,2],['farmer',-250,-206,2.8],['dyer',-47,-31,.6],['farmer',-124,-242,.3],['elder',268,58,-2]]){const o=build(k);big(o);o.position.set(x,ground(x,z),z);o.rotation.y=f;o.scale.setScalar(.95+R()*.08);scene.add(o);npcs.push({id:null,o,p:o.userData.parts,talk:0,y0:f,work:k==='farmer'||k==='teawoman'})}
 for(const[x,z,f]of[[-198,-196,1],[-186,-204,2.6],[-288,-148,.4]]){const o=build('buffalo');o.position.set(x,H(x,z),z);o.rotation.y=f;scene.add(o);npcs.push({id:null,o,p:o.userData.parts,buf:true,y0:f,talk:0})}}
export function updateNPC(dt,t){for(const n of npcs){const dx=P.pos.x-n.o.position.x,dz=P.pos.z-n.o.position.z,d=Math.hypot(dx,dz);n.o.visible=d<150;const U_=n.o.userData;if(U_.setLod)U_.setLod(d<8.5*lodK?0:d<22*lodK?1:2);if(d>60)continue;if(U_.face&&U_.lv===0)U_.face(t,n.talk);if(n.buf){n.p.head.rotation.x=.35+Math.sin(t*.8+n.y0)*.3;n.p.tail.rotation.z=Math.sin(t*2+n.y0)*.4;continue}
  const look=d<7&&n.id?clamp(angd(n.o.rotation.y,Math.atan2(dx,dz)),-1.1,1.1):Math.sin(t*.4+n.y0*3)*.3;if(n.talk)n.o.rotation.y+=angd(n.o.rotation.y,Math.atan2(dx,dz))*.1;else n.o.rotation.y+=angd(n.o.rotation.y,n.y0)*.03;
  animHuman(n.p,0,0,{id:n.y0*5+n.o.position.x,look,crouch:n.work?.45+.12*Math.sin(t*1.6+n.y0):0,gest:n.talk?1:n.work?.6+.4*Math.sin(t*2.2):0})}}
// ---- 物靈
export const spirits=[];
export function buildSpirits(){for(const s of SPIRITS)if(s.id!=='beiwa'&&s.id!=='hukong'&&s.id!=='suodu')for(const p of s.spawn){let b=null;for(let k=0;k<60;k++){const r=k*.33,x=p[0]+Math.cos(k*2.4)*r,z=p[1]+Math.sin(k*2.4)*r,n=nrm(x,z,3).y;if(water(x,z)>-50)continue;const q=n-r*.004;if(!b||q>b[0])b=[q,x,z];if(n>.95)break}if(b){p[0]=b[1];p[1]=b[2]}}for(const s of SPIRITS)for(const[x,z,n]of s.spawn)for(let i=0;i<n;i++){let hx=x+(i?(R()-.5)*7:0),hz=z+(i?(R()-.5)*7:0);const o=build(s.id);o.scale.setScalar(s.scale*(.92+R()*.16));scene.add(o);spirits.push({s,o,p:o.userData.parts,home:V3(hx,0,hz),pos:V3(hx,H(hx,hz),hz),yaw:R()*6.28,st:'idle',t:R()*4,al:0,ph:R()*6,y:0,vy:0,sp:0,tgt:null,bait:null,id:spirits.length})}}
const active=s=>{const t=env_.t;return s.h0==null?true:s.h0<s.h1?t>s.h0&&t<s.h1:t>s.h0||t<s.h1};
export const center=c=>c.dragon?c.o.position:V3(c.pos.x,c.pos.y+c.y+.38*c.o.scale.x,c.pos.z);
export function updateSpirits(dt,time,baits,ev){for(const c of spirits){const s=c.s,dx=P.pos.x-c.pos.x,dz=P.pos.z-c.pos.z,d=Math.hypot(dx,dz);c.d=d;const act=active(s);
  if(!act&&(d>24||c.gone)){c.gone=true;c.o.visible=false;c.al=0;continue}if(act&&c.gone){if(d<18&&s.id!=='dengying')continue;c.gone=false;c.pos.copy(c.home);c.st='idle'}
  c.o.visible=d<130&&!(c.st==='away');if(d>110){if(c.st!=='idle'){c.st='idle';c.pos.x=c.home.x;c.pos.z=c.home.z;c.y=0;c.al=0}continue}
  const face=Math.atan2(dx,dz),calm=c.st==='idle'||c.st==='walk'||c.st==='eat'||c.st==='sleep'||c.st==='watch';
  // 警覺
  if(calm){const fov=Math.abs(angd(c.yaw,face))<1.2?1.25:.6,see=s.see*(c.st==='sleep'?.45:c.st==='eat'?.4:1);const near=1-d/(see*(.45+.55*Math.min(1,P.noise)));if(near>0)c.al+=dt*near*P.noise*s.wary*fov*1.15*(P.glide?.6:1);else c.al-=dt*.22;if(d<1.6)c.al+=dt*2.2;c.al=clamp(c.al);
   if(c.al>=1){c.al=1;ev.spot(c);if(s.flee==='charge'&&d<13){c.st='wind';c.t=.75}else if(s.flee==='hide'){c.st='hide';c.t=5}else{c.st='flee';c.t=s.flee==='hop'?3.4:4.2;c.fa=face+PI+(R()-.5)*.8}}
   else if(c.al>.45&&c.st!=='eat'&&c.st!=='watch'){c.st='watch';c.t=1.5;if(!(c.wt>time)){c.wt=time+2.5;ev.watch(c)}}if(!['idle','walk','eat','sleep','watch'].includes(c.st)&&c.bait){c.bait.eat=false;c.bait=null}}c.cool=Math.max(0,(c.cool||0)-dt);
  // 餌
  if(calm&&c.st!=='sleep'&&c.st!=='watch'&&c.al<.8)for(const b of baits)if(b.on&&!b.eat&&b.o.position.distanceTo(c.pos)<15){c.bait=b;if(c.st!=='eat'){c.st='walk';c.tgt=b.o.position}break}
  let want=0,run=0;c.t-=dt;
  switch(c.st){
   case'idle':if(c.t<0){if(R()<(env_.night>.5&&s.h1&&s.h0<s.h1?.6:.17)){c.st='sleep';c.t=16+R()*14}else{c.st='walk';const a=R()*6.28,r=2+R()*6;c.tgt=V3(c.home.x+Math.cos(a)*r,0,c.home.z+Math.sin(a)*r);c.t=7}}break;
   case'walk':{const t=c.tgt,ax=t.x-c.pos.x,az=t.z-c.pos.z,q=Math.hypot(ax,az);if(q<.55*c.o.scale.x){if(c.bait&&c.bait.on){c.st='eat';c.bait.eat=true;c.t=9;ev.eat(c)}else{c.st='idle';c.t=2+R()*4}}else{want=s.speed*.5;c.yaw+=clamp(angd(c.yaw,Math.atan2(ax,az)),-3*dt,3*dt)}if(c.t<0&&!c.bait){c.st='idle';c.t=2}if(c.bait&&!c.bait.on){c.bait=null;c.st='idle';c.t=1}}break;
   case'eat':if(c.t<0||!c.bait){if(c.bait){c.bait.on=false;c.bait.o.visible=false}c.bait=null;c.st='idle';c.t=2}break;
   case'sleep':if(c.t<0){c.st='idle';c.t=2}break;
   case'watch':c.yaw+=angd(c.yaw,face)*Math.min(1,5*dt);if(c.t<0)c.st='idle',c.t=1.5+R()*2;break;
   case'wind':c.yaw+=angd(c.yaw,face)*Math.min(1,9*dt);if(c.t<0){c.st='charge';c.t=1.35;c.hit=false}break;
   case'charge':want=10.5;run=1;c.yaw+=clamp(angd(c.yaw,face),-.7*dt,.7*dt);if(!c.hit&&d<1.25&&Math.abs(P.pos.y-c.pos.y)<1.1){c.hit=true;ev.hit(c)}if(c.t<0){c.st='flee';c.t=2.6;c.fa=face+PI}break;
   case'hide':if(d<6&&P.noise>.5)c.t=Math.max(c.t,2.5);if(c.t<0){c.st='idle';c.t=3;c.al=.2}break;
   case'flee':run=1;want=s.flee==='fly'||s.flee==='glide'?s.speed*2.6:s.speed*(s.move==='hop'?1.7:1.75);c.yaw+=clamp(angd(c.yaw,c.fa),-6*dt,6*dt);if(c.t<0){if(d>30||s.flee==='fly'){c.st='away';c.t=7}else{c.st='idle';c.t=2;c.al=.25;c.home.set(c.pos.x,0,c.pos.z)}}break;
   case'away':if(c.t<0){if(d<16){c.t=3;break}const q=s.spawn[(R()*s.spawn.length)|0];c.home.set(q[0]+(R()-.5)*5,0,q[1]+(R()-.5)*5);if(Math.hypot(c.home.x-P.pos.x,c.home.z-P.pos.z)<16)break;c.pos.copy(c.home);c.pos.y=H(c.pos.x,c.pos.z);c.y=0;c.al=0;c.st='idle';c.t=3}break}
  c.sp=lerp(c.sp,want,1-Math.exp(-7*dt));let hop=0;
  if(s.move==='hop'){const f=run?3.0:1.6;if(c.sp>.2){c.ph+=dt*f;const q=c.ph%1;hop=Math.sin(Math.min(1,q/.62)*PI)*(run?.75:.32);if(q>.62)want=0;const mv=q<.62?c.sp*1.7:0;c.pos.x+=Math.sin(c.yaw)*mv*dt;c.pos.z+=Math.cos(c.yaw)*mv*dt}}
  else{c.ph+=dt*(2.4+c.sp*(c.sp>4?2.0:3.6)/c.o.scale.x);c.pos.x+=Math.sin(c.yaw)*c.sp*dt;c.pos.z+=Math.cos(c.yaw)*c.sp*dt}
  if(c.sp>.3&&c.y<1)collide(c.pos,s.r);c.pos.x=clamp(c.pos.x,-430,430);c.pos.z=clamp(c.pos.z,-430,430);
  let g=H(c.pos.x,c.pos.z);const wl=water(c.pos.x,c.pos.z);if(wl>g)g=s.id==='hukong'?g:Math.max(g,wl-(s.move==='hop'?.12:.25*c.o.scale.x));c.pos.y=lerp(c.pos.y,g,1-Math.exp(-18*dt));
  let ty=s.move==='hover'?.75+Math.sin(time*1.6+c.id)*.22:0;if(c.st==='flee'&&s.flee==='fly')ty=2+(4.2-c.t)*3.4;if(c.st==='flee'&&s.flee==='glide')ty=Math.max(.0,Math.sin(clamp((4.2-c.t)/3.6)*PI)*5);c.y=lerp(c.y,ty,1-Math.exp(-3.5*dt));
  pose(c,time,hop,run,face,d)}}
function pose(c,t,hop,run,face,d){const{s,p,o}=c,sp=c.sp,k=.25,L=(q,a,v)=>q&&(q.rotation[a]=lerp(q.rotation[a],v,k));o.position.set(c.pos.x,c.pos.y+c.y+hop,c.pos.z);o.rotation.y=c.yaw;
  const sl=c.st==='sleep'?1:0,eat=c.st==='eat'?1:0,B=p.bodyG,rest=B.userData.rest.y;const w=clamp(sp/2),a=.55*w+.25*run,ph=c.ph;
  if(s.move==='walk'&&p.legFL){L(p.legFL,'x',-Math.sin(ph)*a-sl*1.3);L(p.legBR,'x',-Math.sin(ph+.4)*a+sl*1.2);L(p.legFR,'x',Math.sin(ph)*a-sl*1.3);L(p.legBL,'x',Math.sin(ph+.4)*a+sl*1.2)}
  const low=s.id==='jingqiang'?.30:s.id==='lanxin'?.16:s.id==='hukong'?.05:s.move==='hop'?.0:.14;B.position.y=lerp(B.position.y,rest-sl*low+Math.abs(Math.sin(ph))*.035*w*(s.id==='hukong'?.6:1),.15);const br=1+Math.sin(t*(sl?1.4:2.6)+c.id)*.018;p.body.scale.set(1/br**.5,br,1/br**.5);
  if(p.head){const look=c.al>.3&&c.st!=='flee'?clamp(angd(c.yaw,face),-1,1):Math.sin(t*.6+c.id*2)*.35*(1-sl);L(p.head,'y',look);L(p.head,'x',eat?.75+Math.sin(t*9)*.12:sl?.55:c.st==='charge'?.5:Math.sin(t*.9+c.id)*.07)}
  if(p.tail){L(p.tail,'y',Math.sin(t*(run?9:2.2)+c.id)*.28);if(s.id==='zhangwu')L(p.tail,'x',c.y>.4?-.9:0)}
  if(s.id==='lanxin'){const f=c.y>.15;L(p.wingL,'y',f?0:1.35);L(p.wingR,'y',f?0:-1.35);const q=f?Math.sin(t*17+c.id)*.8:0;p.wingL.rotation.z=q;p.wingR.rotation.z=-q;L(p.legFL,'x',f?1.2:-Math.sin(ph*1.4)*a);L(p.legFR,'x',f?1.2:Math.sin(ph*1.4)*a)}
  if(s.id==='zhangwu'){const f=c.y>.35;for(const q of[p.wingL,p.wingR])q.scale.x=lerp(q.scale.x,f?1.15:.06,.2);if(f)o.rotation.x=.12;else o.rotation.x*=.8}
  if(s.id==='dengying'){const q=Math.sin(t*38+c.id);p.wingL.rotation.z=.4+q*.5;p.wingR.rotation.z=-.4-q*.5;o.rotation.x=.12*w}
  if(s.move==='hop'){const st=1+hop*.18;p.body.scale.y*=st;L(p.legBL,'x',hop>.05?1.0:0);L(p.legBR,'x',hop>.05?1.0:0)}
  if(s.id==='hukong'){const h=c.st==='hide'?1:0;c.hd=lerp(c.hd||0,h,.12);B.position.y=rest-c.hd*.14;p.body.rotation.x=c.hd*1.15;for(const n of['legFL','legFR','legBL','legBR'])p[n].scale.setScalar(1-c.hd*.95)}
  if(s.id==='jiali'){const q=c.st==='wind'?Math.sin(t*40)*.05:0;B.position.x=q;L(p.body,'x',c.st==='charge'?.18:0)}}
// ---- 霧里薛
export const dragon={on:false,o:null,seg:[],t:0,s:SPIRITS.find(s=>s.id==='wulixue'),dragon:true,al:0,pos:V3(),y:0,st:'fly',calm:0};
export function buildDragon(){const root=build('wulixue'),ps=root.userData.parts;const g=new T.Group();const h=ps.head;h.removeFromParent();h.scale.setScalar(2.35);g.add(h);dragon.o=h;for(let i=0;i<50;i++){const m=new T.Mesh(ps.seg.geometry,mats.char);const u=i/49,k=2.0*lerp(.78,1.12,sm(0,.22,u))*(1-Math.pow(u,1.5)*.80);m.scale.set(k*.95,k*1.05,k*1.25);g.add(m);dragon.seg.push(m)}const t=ps.tail;t.removeFromParent();t.scale.setScalar(1.5);g.add(t);dragon.tail=t;dragon.g=g;g.visible=false;scene.add(g)}
const path=(a,c)=>{const r=lerp(40+Math.sin(a*2.3)*13,17,c),y=lerp(142+Math.sin(a*1.7)*11,136+Math.sin(a*2)*2.5,c);return V3(352+Math.cos(a)*r,y,92+Math.sin(a)*r)};
export function updateDragon(dt){if(!dragon.on)return;dragon.g.visible=true;dragon.t+=dt*lerp(.30,.34,dragon.calm);const a=dragon.t,c=dragon.calm;const q=k=>path(a-k*lerp(.052,.098,c),c);const h=dragon.o;h.position.copy(q(0));h.lookAt(q(-1.2));dragon.pos.copy(h.position);const up=V3();for(let i=0;i<50;i++){const m=dragon.seg[i];m.position.copy(q(i*.44+.5));m.position.y+=Math.sin(a*6-i*.3)*.6*sm(0,8,i);m.lookAt(up.copy(q(i*.44)).setY(m.position.y+(q(i*.44).y-q(i*.44+.5).y)))}dragon.tail.position.copy(q(50*.44+.6));dragon.tail.lookAt(q(49*.44));dragon.tail.rotateY(PI*0)}
