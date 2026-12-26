// 遊戲主體：輸入、鏡頭、描繪、任務、存檔、主迴圈
import {T,V3,clamp,lerp,sm,angd,H,U,WORLD,loadTextures,makeMats,env,mats,glowMat} from './core.js';
import * as W from './world.js';import * as A from './actors.js';import * as AU from './audio.js';
import {$,el,touch,toast,dialog,talking,advance,portraits,card,book,map,pageOK,fullDone,pickKey,setHold,endT} from './ui.js';
import {perfToggle,perfTick,perfOn} from './perf.js';
import {SPIRITS,STELES,NPCS,CHAT,QUESTS,SCENES,TIPS,MEADOW} from './data.js';
const {scene}=W,P=A.P,PI=Math.PI,sfx=AU.sfx;
// ---- 設定與存檔
const KEY='wulixue-v1',store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const cfg=Object.assign({q:touch?'mid':'high',m:60,s:80,l:100},store.get(KEY+'-cfg'));
const fresh=()=>({q:0,rec:{},st:[],bait:3,pos:null,t:7.2,dr:0,done:false,got:[],tips:[],intro:false,full:false});
let G=Object.assign(fresh(),store.get(KEY));const save=()=>{G.pos=[+P.pos.x.toFixed(1),+P.pos.y.toFixed(1),+P.pos.z.toFixed(1)];store.set(KEY,G)};
const Q={low:{pr:1,shadow:0,shR:30,lod1:90,blades:3,grassN:70,grassR:24,t0:24,t1:75,t2:300,low:55,scatter:2600},mid:{pr:1.35,shadow:1024,shR:34,lod1:130,blades:4,grassN:104,grassR:30,t0:36,t1:120,t2:420,low:75,scatter:4600},high:{pr:1.75,shadow:2048,shR:46,lod1:190,blades:5,grassN:160,grassR:42,t0:60,t1:190,t2:650,low:115,scatter:7000}}[cfg.q]||{};
// ---- 啟動
const cv=$('#c');let rn;try{rn=new T.WebGLRenderer({canvas:cv,antialias:cfg.q!=='low',powerPreference:'high-performance'})}catch(e){$('#tip').textContent='這個瀏覽器無法開啟 3D 畫面，請改用較新的瀏覽器。';throw e}
rn.outputColorSpace=T.SRGBColorSpace;rn.shadowMap.enabled=Q.shadow>0;rn.shadowMap.type=T.PCFShadowMap;rn.info.autoReset=true;
const cam=new T.PerspectiveCamera(58,1,.15,3600);let pr=Math.min(devicePixelRatio||1,Q.pr);
const size=()=>{const w=innerWidth,h=innerHeight;rn.setPixelRatio(pr);rn.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix()};addEventListener('resize',size);size();
const step=async(p,t)=>{$('#bar i').style.width=p+'%';$('#tip').textContent=t;await new Promise(r=>setTimeout(r,20))};
await loadTextures(Math.min(4,rn.capabilities.getMaxAnisotropy()));makeMats();await step(76,'堆起山形');
W.buildTerrain(Q);W.buildSky(Q);W.buildWater();await step(83,'種下樟樹與菁葉');W.buildProps();W.finishProps();await step(89,'蓋起木柵庄');W.buildPlants(Q);const grass=W.buildGrass(Q);A.buildHero();A.buildNPC();A.buildSpirits();A.buildDragon();await step(94,'喚醒物靈');portraits(rn);
// ---- 光點：燈籠、螢火、墨花
const GL=600,gp=new Float32Array(GL*3),gc=new Float32Array(GL*4);const glows=new T.Points(new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(gp,3)).setAttribute('gc',new T.BufferAttribute(gc,4)),new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{h:{value:1}},vertexShader:'attribute vec4 gc;varying vec3 c;uniform float h;void main(){c=gc.rgb;vec4 m=viewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=min(gc.a*h/max(-m.z,.3),260.);}',fragmentShader:'varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;float a=pow(max(1.-d,0.),2.4)+smoothstep(.22,.1,d)*.6;gl_FragColor=vec4(c*a,1.);}'}));glows.frustumCulled=false;glows.renderOrder=5;scene.add(glows);
let gn=0;const glow=(x,y,z,r,g,b,s)=>{if(gn>=GL)return;gp.set([x,y,z],gn*3);gc.set([r,g,b,s],gn*4);gn++};
const lamp=new T.PointLight(0xffb566,0,15,1.6);scene.add(lamp);
const FF=[...Array(150)].map((_,i)=>({a:i*2.4,r:4+(i*7.3%34),h:.4+(i*1.7%2.2),s:.3+(i%7)*.09}));
const parts=[];const burst=(p,n,c,v=3)=>{for(let i=0;i<n;i++)parts.push({p:p.clone(),v:V3((Math.random()-.5)*v,Math.random()*v*.8,(Math.random()-.5)*v),l:1,c})};
// 墨花粒子（一般混合，用於描繪完成）
// ---- 野果與靈墨
const picks=[];{const g=new T.SphereGeometry(.16,10,8),m=new T.MeshToonMaterial({color:0xd9732e,gradientMap:mats.char.gradientMap});let k=0;const R=(i)=>{const s=Math.sin(i*127.1)*43758.5;return s-Math.floor(s)};const spots=[];for(const s of Object.values(WORLD.sites))for(let i=0;i<5;i++){const a=R(k++)*6.28,r=s[3]+4+R(k++)*22;spots.push([s[0]+Math.cos(a)*r,s[1]+Math.sin(a)*r])}for(const p of Object.values(WORLD.paths))for(let i=6;i<p.length;i+=8)spots.push([p[i][0]+(R(k++)-.5)*9,p[i][1]+(R(k++)-.5)*9]);
 for(const[x,z]of spots){if(W.water(x,z)>H(x,z)-.2||Math.abs(x)>430||Math.abs(z)>430)continue;const o=new T.Group();for(let i=0;i<3;i++){const q=new T.Mesh(g,m);q.position.set(Math.cos(i*2.1)*.15,.32+i*.07,Math.sin(i*2.1)*.15);o.add(q)}const b=new T.Mesh(env.bush.g,mats.low);b.scale.setScalar(.62);o.add(b);o.position.set(x,H(x,z),z);scene.add(o);picks.push({o,on:true,t:0})}}
const baitG=new T.SphereGeometry(.13,10,8),baitM=new T.MeshToonMaterial({color:0xd9732e,gradientMap:mats.char.gradientMap}),baits=[];
// ---- 輸入
const keys={},inp={x:0,y:0,run:false,jump:false,crouch:false};let yaw=PI,pitch=.24,dist=5.6,distT=5.6,sketch=false,playing=false,busy=false,paused=false,camKick=0;
let joy=null,look=null,pinch=0;const sens=()=>.0052*cfg.l/100;
const free=()=>playing&&!busy&&!talking()&&!paused;
cv.addEventListener('pointerdown',e=>{if(!free())return;cv.setPointerCapture(e.pointerId);if(e.pointerType==='touch'){if(!joy&&e.clientX<innerWidth*.46&&e.clientY>innerHeight*.25){joy={id:e.pointerId,x:e.clientX,y:e.clientY};const j=$('#joy');j.hidden=false;j.style.left=e.clientX+'px';j.style.top=e.clientY+'px';j.firstChild.style.transform='';$('#joyhint').hidden=true}else if(!look)look={id:e.pointerId,x:e.clientX,y:e.clientY};else pinch=Math.hypot(e.clientX-look.x,e.clientY-look.y)}else{if(e.button===2){setSketch(!sketch);return}look={id:e.pointerId,x:e.clientX,y:e.clientY};if(document.pointerLockElement!==cv)try{const r=cv.requestPointerLock?.();r?.catch?.(()=>{})}catch(_){}}});
const turn=(dx,dy)=>{const k=sens()*(sketch?.62:1);yaw-=dx*k;pitch=clamp(pitch+dy*k*.82,-.75,1.25)};
cv.addEventListener('pointermove',e=>{if(joy&&e.pointerId===joy.id){let x=e.clientX-joy.x,y=e.clientY-joy.y,l=Math.hypot(x,y);const m=50;if(l>m){x*=m/l;y*=m/l}inp.x=x/m;inp.y=y/m;$('#joy i').style.transform=`translate(${x}px,${y}px)`}else if(document.pointerLockElement===cv)turn(e.movementX,e.movementY);else if(look&&e.pointerId===look.id){turn(e.clientX-look.x,e.clientY-look.y);look.x=e.clientX;look.y=e.clientY}});
const up=e=>{if(joy&&e.pointerId===joy.id){joy=null;inp.x=inp.y=0;$('#joy').hidden=true}if(look&&e.pointerId===look.id)look=null};cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);cv.addEventListener('contextmenu',e=>e.preventDefault());cv.addEventListener('wheel',e=>{distT=clamp(distT*(1+Math.sign(e.deltaY)*.1),3,11);e.preventDefault()},{passive:false});
document.addEventListener('gesturestart',e=>e.preventDefault());document.addEventListener('touchmove',e=>{if(!e.target.closest?.('.scr,input'))e.preventDefault()},{passive:false});
const CO={KeyW:'f',ArrowUp:'f',KeyS:'b',ArrowDown:'b',KeyA:'l',ArrowLeft:'l',KeyD:'r',ArrowRight:'r'};
addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;const c=e.code;if(c==='Tab'||c==='Space'&&e.target===cv)e.preventDefault();if(e.repeat)return;
 if(talking()){if(pickKey(c)){e.preventDefault();return}if(e.target.tagName!=='BUTTON'&&['Space','Enter','KeyE','KeyF'].includes(c)){e.preventDefault();advance()}return}
 if(c==='Escape'&&paused){closeP();return}if(!playing||busy)return;if(paused){if(c==='Tab'||c==='KeyM')closeP();return}
 if(CO[c])keys[CO[c]]=1;if(c.startsWith('Shift'))inp.run=true;if(c==='Space'){inp.jump=true;e.preventDefault()}if(c==='KeyC'||c==='ControlLeft')setCrouch(!inp.crouch);if(c==='KeyQ')setSketch(!sketch);if(c==='KeyR')throwBait();if(c==='KeyE'||c==='KeyF'||c==='Enter')use();if(c==='Tab')openP('bk');if(c==='KeyM')openP('mp')});
addEventListener('keyup',e=>{const c=e.code;if(CO[c])keys[CO[c]]=0;if(c.startsWith('Shift'))inp.run=false});addEventListener('blur',()=>{for(const k in keys)keys[k]=0;inp.run=false});
const tap=(s,f)=>$(s).addEventListener('pointerdown',e=>{e.preventDefault();e.stopPropagation();if(free())f()});const click=(s,f)=>$(s).addEventListener('click',e=>{if(e.detail===0||s[1]==='o'||s==='#use')f()});
tap('#bJ',()=>inp.jump=true);tap('#bC',()=>setCrouch(!inp.crouch));tap('#bS',()=>setSketch(!sketch));tap('#bB',()=>throwBait());tap('#bR',()=>{inp.run=!inp.run;$('#bR').classList.toggle('on',inp.run);if(inp.run&&inp.crouch)setCrouch(false)});
$('#oB').onclick=()=>free()&&openP('bk');$('#oM').onclick=()=>free()&&openP('mp');$('#oS').onclick=()=>free()&&openP('st');$('#use').onclick=()=>use();
const setCrouch=v=>{inp.crouch=v;if(v&&touch){inp.run=false;$('#bR').classList.remove('on')}$('#bC').classList.toggle('on',v);sfx('ui')};
const setSketch=v=>{if(v&&(P.glide||P.swim||P.stun>0))return;sketch=v;$('#bS').classList.remove('pulse');if(v&&!A.dragon.on){const c=A.spirits.filter(c=>!c.gone&&c.st!=='away'&&!(c.cool>0)&&c.d<15.5&&Math.abs(angd(yaw,Math.atan2(c.pos.x-P.pos.x,c.pos.z-P.pos.z)))<(touch?1.25:.7)).sort((a,b)=>a.d-b.d)[0];if(c)snapTo={c,t:.45}}$('#bS').classList.toggle('on',v);$('#ret').hidden=!v;ink=0;tgt=null;sfx(v?'page':'ui')};
// ---- 面板
let tab='s';function openP(id){if(document.pointerLockElement)document.exitPointerLock();paused=id;$('#'+id).hidden=false;$('#hud').classList.add('off');sfx('page');if(id==='bk')book(G,tab);if(id==='mp'){const t=target();map(G,P.pos,P.yaw,t)}inp.x=inp.y=0;for(const k in keys)keys[k]=0}
function closeP(){$('#'+paused).hidden=true;paused=false;$('#hud').classList.remove('off');sfx('page');store.set(KEY+'-cfg',cfg);cv.focus()}
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=closeP);document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;book(G,tab);sfx('page')});
$('#mp canvas').onclick=async e=>{const r=e.target.getBoundingClientRect(),x=((e.clientX-r.left)/r.width-.5)*900,z=((e.clientY-r.top)/r.height-.5)*900;const s=STELES.filter(s=>G.st.includes(s.id)).map(s=>[Math.hypot(s.x-x,s.z-z),s]).sort((a,b)=>a[0]-b[0])[0];if(!s||s[0]>42)return;closeP();await warp(s[1].x+1.6,s[1].z+2.2,PI);toast(s[1].n)};
$('#vM').value=cfg.m;$('#vS').value=cfg.s;$('#vL').value=cfg.l;const vols=()=>{AU.vol.m=cfg.m/100;AU.vol.s=cfg.s/100;AU.setVol()};vols();$('#vM').oninput=e=>{cfg.m=+e.target.value;vols()};$('#vS').oninput=e=>{cfg.s=+e.target.value;vols()};$('#vL').oninput=e=>cfg.l=+e.target.value;
A.setLodScale({low:.6,mid:.8,high:1.25}[cfg.q]||1);const pfB=$('#pf'),pfS=v=>{perfToggle(v);pfB.textContent=v?'關閉':'顯示';pfB.classList.toggle('on',v)};pfB.onclick=()=>pfS(!perfOn());pfS(/[?&]perf/.test(location.search));
document.querySelectorAll('[data-q]').forEach(b=>{b.classList.toggle('on',b.dataset.q===cfg.q);b.onclick=()=>{if(b.dataset.q===cfg.q)return;cfg.q=b.dataset.q;store.set(KEY+'-cfg',cfg);save();location.reload()}});
const fade=async(f)=>{busy=true;$('#fade').classList.add('on');await wait(600);await f();await wait(250);$('#fade').classList.remove('on');busy=false};const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function warp(x,z,face){await fade(()=>{P.pos.set(x,W.ground(x,z),z);P.vel.set(0,0,0);P.on=true;if(face!=null){P.yaw=face;yaw=face}ferryPos(z>-85);W.updateSets(P.pos,V3(Math.sin(yaw),0,Math.cos(yaw)))})}
// ---- 任務
const quest=()=>QUESTS[G.q];const species=()=>SPIRITS.filter(s=>s.id!=='wulixue'&&G.rec[s.id]).length;
let lock=null;const live=()=>{const ok=c=>!c.gone&&c.st!=='away'&&!G.rec[c.s.id];if(!lock||!ok(lock))lock=A.spirits.filter(ok).sort((a,b)=>Math.hypot(a.pos.x-P.pos.x,a.pos.z-P.pos.z)-Math.hypot(b.pos.x-P.pos.x,b.pos.z-P.pos.z))[0];return lock?[[lock.pos.x,lock.pos.z]]:[[-14,-50]]};
function target(){const q=quest();if(!q)return null;let t=q.to;if(typeof t==='string'){if(NPCS[t]){const o=A.npcs.find(n=>n.id===t).o.position;return[o.x,o.z]}if(t==='stele'||t==='nearest'){const L=t==='stele'?STELES.filter(s=>!G.st.includes(s.id)).map(s=>[s.x,s.z]):live();return L.sort((a,b)=>Math.hypot(a[0]-P.pos.x,a[1]-P.pos.z)-Math.hypot(b[0]-P.pos.x,b[1]-P.pos.z))[0]}}return t}
function qUI(){const q=quest(),b=$('#quest');b.hidden=!q;if(!q)return;b.children[0].textContent=q.n;let c='';if(q.count==='steles')c=`（${Math.min(G.st.length,q.need)}／${q.need}）`;if(q.count==='species')c=`（${Math.min(species(),q.need)}／${q.need}）`;if(q.count==='dragon')c=`（${G.dr}／${q.need}）`;b.children[1].textContent=q.d+c}
function next(){G.q++;sfx('quest');qUI();save();const q=quest();if(q)setTimeout(()=>{toast(q.n,q.d);setTimeout(check,300)},900)}
function check(){const q=quest();if(!q||busy&&q.id!=='q4')return q&&setTimeout(check,500);qUI();if(q.count==='dragon'&&G.dr>=3&&!cine)return next();if(q.spirit&&G.rec[q.spirit])return next();if(q.any&&q.any.some(i=>G.rec[i]))return next();if(q.count==='steles'&&G.st.length>=q.need)return next();if(q.count==='species'&&species()>=q.need)return next()}
async function talkTo(n){if(busy)return;busy=true;n.talk=1;const id=n.id,q=quest();let used=false;setSketchOff();const say=(l,o)=>dialog(l.map(t=>typeof t==='string'?{who:n.d.n,t}:t),o);
 try{if(q&&q.to===id&&SCENES[q.id]&&!(q.id==='q9')){used=true;await say(SCENES[q.id]);if(q.id==='q2'){G.bait+=5;bUI();sfx('pick')}if(q.id==='q10'){await fade(()=>{G.t=5.15;W.setTime(5.15,cam,P.pos)});}next();if(q.id==='q0'){tip('crouch');tip('sketch');$('#bS').classList.add('pulse')}if(q.id==='q2')tip('bait')}
  if(id==='ferryman'){const south=P.pos.z>-85;if(!used||G.q>=3){const c=await say(['要過溪嗎？'],[south?'載我到木柵那頭':'載我回渡船頭','先不用']);if(c===0){await ferry(south);used=true}else if(!used){used=true;await say([CHAT.ferryman[(G.ci=(G.ci||0)+1)%2]])}}}
  else if(!used){const L=CHAT[id];await say([L[(G.ci=(G.ci||0)+1)%L.length]])}}finally{n.talk=0;busy=false;cv.focus()}}
const setSketchOff=()=>{if(sketch)setSketch(false)};
async function ferry(s){const b=W.spots.boat;await fade(()=>{});busy=true;const a=s?V3(-9,.1,-70):V3(-32,.1,-101),e=s?V3(-32,.1,-101):V3(-9,.1,-70);const T0=performance.now();ride={b,a,e,t:0};toast('景美溪','舊名霧里薛溪',4200);while(ride.t<1&&performance.now()-T0<15000)await wait(60);await fade(()=>{ride=null;const x=s?-34:-14,z=s?-114:-57;P.pos.set(x,W.ground(x,z),z);P.yaw=yaw=s?PI:0;b.position.set(-10.6,.1,-68.5);b.rotation.y=.25;b.updateMatrix();ferryPos(!s)})}
let ride=null;function ferryPos(south){const n=A.npcs.find(n=>n.id==='ferryman'),x=south?NPCS.ferryman.x:-29.5,z=south?NPCS.ferryman.z:-116;n.o.position.set(x,W.ground(x,z),z);n.y0=south?0:PI}
const ferryNear=()=>{const n=A.npcs.find(n=>n.id==='ferryman'),s=n.o.position.z>-85,ps=P.pos.z>-85;if(s!==ps&&n.o.position.distanceTo(P.pos)>25)ferryPos(ps)};
async function rest(){busy=true;if(quest()?.id==='q11'){await dialog([{who:'',t:'天色停在將亮未亮的時候。該往猴山山頂走了。'}]);busy=false;return}const c=await dialog([{who:'',t:'火堆還溫著。要歇到什麼時候？'}],['清晨','午後','黃昏','入夜','不歇了']);busy=false;if(c===4)return;await fade(()=>{G.t=[5.9,13,17.7,20.2][c];for(const s of A.spirits){s.st='idle';s.al=0;s.pos.copy(s.home);s.y=0}});save();toast(['清晨','午後','黃昏','入夜'][c])}
async function readStele(s){busy=true;const n=!G.st.includes(s.id);if(n){G.st.push(s.id);sfx('star')}else sfx('page');await dialog([{who:s.n,t:s.t}]);if(n)toast(s.n,`地名碑 ${G.st.length}／${STELES.length}　${s.tag}`);busy=false;save();check()}
async function meadow(){busy=true;if(quest()?.id==='q12'){await dialog(SCENES.end);G.done=true;next();$('#quest').hidden=true}else await dialog([{who:'無名石',t:G.done?'石頭上你刻的字還很淺：「此地有溪、有草、有人來」。':'一塊沒有刻字的石頭。四周是漲水時會淹沒的河灘，草長得很好。'}]);busy=false;save()}
// ---- 互動
let act=null;function findUse(){act=null;let b=3.1;const p=P.pos,t=(x,z,r,n,f,y)=>{const d=Math.hypot(x-p.x,z-p.z);if(d<r&&d<b&&(y==null||Math.abs(y-p.y)<3)){b=d;act={n,f}}};
 for(const n of A.npcs)if(n.id)t(n.o.position.x,n.o.position.z,3.1,'和'+n.d.n+'說話',()=>talkTo(n));for(const s of STELES)t(s.x,s.z,2.6,(G.st.includes(s.id)?'重讀':'讀')+'地名碑',()=>readStele(s));t(MEADOW.x,MEADOW.z,2.6,quest()?.id==='q12'?'描下這片空地':'看看石頭',meadow);for(const c of W.spots.camps)t(c[0],c[2],2.4,'在火堆旁歇腳',rest);
 const u=$('#use');if(act&&free()&&!sketch){if(u.dataset.n!==act.n){u.dataset.n=act.n;u.replaceChildren();if(!touch)u.append(el('b','','E'));u.append(act.n)}u.hidden=false}else u.hidden=true}
function use(){if(act&&free()&&P.on&&performance.now()-endT>420){sfx('ui');act.f()}}
const bUI=()=>$('#bB em').textContent=G.bait;
function throwBait(){if(!G.bait){toast('野果用完了','在草叢和路邊找發亮的果子');return}G.bait--;bUI();sfx('throw');const o=new T.Mesh(baitG,baitM);o.castShadow=true;const f=V3(Math.sin(yaw),0,Math.cos(yaw));o.position.copy(P.pos).addScaledVector(f,.5);o.position.y+=1.35;scene.add(o);const k=sketch?1:.9;baits.push({o,v:f.multiplyScalar(8.5*k).add(V3(0,4.4+clamp(-pitch,-.2,.6)*7,0)),on:false,fly:true,t:40})}
function tip(k,force){if(G.tips.includes(k)&&!force)return;G.tips.push(k);toast('',TIPS[k][touch?0:1],5200)}
// ---- 描繪
let ink=0,tgt=null,pushT=0,snapTo=null;const v1=V3(),v2=V3();
function sketching(dt){if(snapTo){v2.copy(A.center(snapTo.c)).sub(cam.position);const k=1-Math.exp(-13*dt);yaw+=angd(yaw,Math.atan2(v2.x,v2.z))*k;pitch=lerp(pitch,clamp(-Math.atan2(v2.y,Math.hypot(v2.x,v2.z)),-.7,1),k);if((snapTo.t-=dt)<0)snapTo=null}const L=A.dragon.on&&A.dragon.seen?[A.dragon,...A.spirits]:A.spirits;let best=null,bs=1;const R=Math.min(innerWidth,innerHeight)*.27;for(const c of L){const dr=c.dragon,mx=dr?120:15.5;if(!dr&&(c.gone||c.st==='away'||c.d>mx||c.st==='hide'||c.cool>0))continue;v1.copy(A.center(c));const d=v1.distanceTo(cam.position);if(d>mx+6)continue;v2.copy(v1).project(cam);if(v2.z>1)continue;const s=Math.hypot(v2.x*innerWidth/2,v2.y*innerHeight/2)/R*(c===tgt?.55:1);if(s<bs){let ok=true;for(let i=1;i<7;i++){const t=i/7,x=lerp(cam.position.x,v1.x,t),y=lerp(cam.position.y,v1.y,t),z=lerp(cam.position.z,v1.z,t);if(H(x,z)>y+.1){ok=false;break}}if(ok){bs=s;best=c;best.sd=d}}}
 if(best!==tgt){if(best&&ink<.1)sfx('ui');if(tgt&&!best&&ink>.05);else ink=best&&tgt?ink*.3:ink;if(best)tgt=best;else if(ink<=0)tgt=null}
 const p=$('#retp');if(best){const k=best.dragon?3.0:lerp(1.35,3.9,clamp((best.d-3.5)/12));if(!best.dragon&&best.st!=='eat'&&best.st!=='sleep')best.al=Math.min(1,best.al+dt*.05);const o=ink;if(bs<(best===tgt?.42:.75)||best.dragon)ink+=dt/k*(best.st==='flee'||best.st==='charge'?.6:1);if(Math.floor(ink*9)!==Math.floor(o*9))sfx('brush');
  // 輕微磁吸，手機較易瞄準
  v2.copy(A.center(best)).sub(cam.position);const ty=Math.atan2(v2.x,v2.z);yaw+=clamp(angd(yaw,ty+ (camOff||0)),-.5,.5)*dt*(touch?1.7:.8)*(joy||look?.55:1);
  p.textContent=best.dragon?`霧里薛（${G.dr}／3）`:`${G.rec[best.s.id]?best.s.n:'未知的物靈'}　${{eat:'進食中',sleep:'睡著了',watch:'警覺',flee:'逃跑中',charge:'衝撞'}[best.st]||'自在'}　${best.d.toFixed(0)} 公尺`;if(ink>=1){ink=0;done(best)}}
 else{ink=Math.max(0,ink-dt*.7);p.textContent='把物靈留在墨圈裡'}
 $('#ink').style.strokeDashoffset=541*(1-ink)}
let camOff=0;
function done(c){sfx('ink');pushT=.35;c.cool=14;if(c.dragon){if(G.dr>=3)return;G.dr++;sfx('dragon');burst(c.pos,40,[.5,.8,1],14);qUI();save();c.seen=false;if(G.dr>=3)finale();else{toast('第'+['','一','二'][G.dr]+'筆','牠沒入雲霧，等牠再繞回來');setTimeout(()=>c.seen=true,3600)}return}
 const s=c.s,first=!G.rec[s.id],r=G.rec[s.id]||(G.rec[s.id]={n:0});const close=c.d<=6,ps=c.st==='eat'||c.st==='sleep',was=pageOK(r);r.n++;r.close=r.close||close;r.pose=r.pose||ps;const st=1+(close?1:0)+(ps||c.st==='idle'||c.st==='walk'?1:0);const best=Math.max(r.b||0,st);r.b=best;burst(A.center(c),16,[1,.85,.5],3);
 card(s.id,s.n,st,first?`${s.k}。收入圖卷第 ${species()} 頁`:[close?'近距離':'',ps?(c.st==='eat'?'進食的樣子':'睡著的樣子'):'',`累計 ${r.n} 次`].filter(Boolean).join('，'));
 if(first&&s.ability){grant();setTimeout(()=>{toast(s.ability.split('：')[0],s.ability.split('：')[1]+(s.id==='zhangwu'?'。'+TIPS.glide[touch?0:1]:''),5600);sfx('star')},2600)}else if(!was&&pageOK(r))setTimeout(()=>{toast(s.n+'　成頁','這一頁的觀察完成了');sfx('star')},2400);save();setTimeout(check,first&&s.ability?6200:2800);tgt=null;setTimeout(()=>{if(sketch)setSketch(false)},650);if(!G.full&&fullDone(G)){G.full=true;setTimeout(()=>{toast('全卷完成','十頁物靈，十四處地名。這座河谷，你都記得了',7000);sfx('quest')},5200)}}
const grant=()=>{P.ab.water=!!G.rec.suodu;P.ab.glide=!!G.rec.zhangwu;P.ab.dash=!!G.rec.jingqiang};
async function finale(){busy=true;$('#hud').classList.add('off');await wait(1100);setSketchOff();A.dragon.calm=1;cine={t:0};await wait(5200);$('#dlg').classList.add('sc');await dialog(SCENES.dragon);$('#dlg').classList.remove('sc');$('#hud').classList.remove('off');G.rec.wulixue={n:3,b:3,close:true,pose:true};cine=null;A.dragon.on=false;A.dragon.g.visible=false;busy=false;save();next()}
let cine=null;
// ---- 警覺標記
const mk=[...Array(8)].map(()=>{const i=el('i');i.innerHTML='<svg viewBox="0 0 28 36"><defs><clipPath id="x"></clipPath></defs><path d="M14 2C17 11 25 16 25 24a11 11 0 0 1-22 0C3 16 11 11 14 2Z" fill="#f3ead6d0" stroke="#26221d" stroke-width="2"/><path class="f" d="M14 2C17 11 25 16 25 24a11 11 0 0 1-22 0C3 16 11 11 14 2Z" fill="#26221d"/></svg>';i.hidden=true;$('#marks').append(i);return i});
function marks(){let k=0;if(free()||sketch)for(const c of A.spirits){if(k>=8)break;if(c.gone||!c.o.visible||c.d>34||(c.al<.08&&c.st!=='sleep'&&c.st!=='eat'))continue;v1.copy(A.center(c));v1.y+=.62*c.o.scale.x+.15;v1.project(cam);if(v1.z>1||Math.abs(v1.x)>1)continue;const m=mk[k++];m.hidden=false;m.style.transform=`translate(${((v1.x*.5+.5)*innerWidth).toFixed(1)}px,${((.5-v1.y*.5)*innerHeight).toFixed(1)}px)`;const f=m.querySelector('.f'),h=c.st==='flee'||c.st==='charge'||c.st==='wind'||c.st==='hide'?1:c.al;f.style.clipPath=`inset(${(1-h)*100}% 0 0 0)`;f.setAttribute('fill',h>=1?'#a8372a':'#26221d');m.style.opacity=c.st==='sleep'?.55:1}for(;k<8;k++)mk[k].hidden=true}
const ev={spot(c){sfx('alert');if(c.st!=='x'&&!G.tips.includes('crouch2')&&c.d<14){G.tips.push('crouch2');tip('crouch',true)}},watch(){sfx('watch')},eat(c){sfx('pick')},hit(c){if(P.stun>0)return;P.stun=1.1;P.vel.set(Math.sin(c.yaw)*8,5.5,Math.cos(c.yaw)*8);P.on=false;P.glide=false;sfx('hit');setSketchOff();camKick=.5;toast('被撞倒了','甲籬蓄力時會抖動，看準時機往旁邊跳',2600)}};
// ---- 羅盤
const cdir=[['南',0],['東',PI/2],['北',PI],['西',-PI/2]].map(([n,a])=>{const s=el('span','',n);$('#comp').append(s);return[s,a]}),cq=el('span','q');$('#comp').append(cq);
function compass(){const w=$('#comp').clientWidth;const f=(e,a,lim)=>{const d=angd(a,yaw);if(!lim&&Math.abs(d)>1.15){e.style.opacity=0;return}e.style.opacity=1;e.style.left=w/2+clamp(d/1.15,-.8,.8)*w/2+'px'};for(const[e,a]of cdir)f(e,a);const t=target();if(t){cq.hidden=false;f(cq,Math.atan2(t[0]-P.pos.x,t[1]-P.pos.z),1)}else cq.hidden=true;
 const h=G.t,n=['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥'][Math.floor(((h+1)%24)/2)];const td=t?Math.hypot(t[0]-P.pos.x,t[1]-P.pos.z):0;$('#clock').textContent=(t?`${td.toFixed(0)} 公尺　`:'')+n+'時'}
// ---- 鏡頭
const eye=V3(),aim=V3(),ct=V3();let fov=58,shS=0,occS=0;function camera(dt){dist=lerp(dist,distT,1-Math.exp(-8*dt));shS=lerp(shS,sketch?1:0,1-Math.exp(-9*dt));camKick*=Math.exp(-5*dt);pushT=Math.max(0,pushT-dt);
 if(cine){cine.t+=dt;const a=cine.t*.16+1;v1.set(352+Math.cos(a)*34,139+Math.sin(cine.t*.2)*3,92+Math.sin(a)*34);cam.position.lerp(v1,1-Math.exp(-1.6*dt));aim.lerp(v2.set(352,137,92),1-Math.exp(-3*dt));cam.lookAt(aim);return}
 const p=ride?ride.b.position:P.pos;const sp=clamp(P.sp/12);const D=lerp(dist*(P.glide?1.35:1)*(1+sp*.12),innerWidth<innerHeight?.62:2.35,shS)*lerp(1,.72,clamp(-pitch*1.4)),hh=lerp(lerp(1.85,1.45,P.crouch),1.78-P.crouch*.35,shS)+clamp(-pitch)*.55+(ride?1.4:0);ct.set(p.x,p.y+hh,p.z);if(eye.lengthSq()===0||eye.distanceTo(ct)>12)eye.copy(ct);eye.x=ct.x;eye.z=ct.z;eye.y=lerp(eye.y,ct.y,1-Math.exp(-14*dt));
 const cp=Math.cos(pitch),f=V3(Math.sin(yaw)*cp,-Math.sin(pitch),Math.cos(yaw)*cp),r=V3(-Math.cos(yaw),0,Math.sin(yaw));let occ=0;for(const c of A.spirits)if(!c.gone&&c.d<8&&c.st!=='away'&&Math.abs(angd(yaw,Math.atan2(c.pos.x-P.pos.x,c.pos.z-P.pos.z)))<.35)occ=1;occS=lerp(occS,occ,1-Math.exp(-4*dt));eye.y+=occS*.4*(1-shS)*.12;const o=(lerp(.85,1.15,shS)+occS*.5)*Math.min(1,innerWidth/innerHeight/1.25)*(P.glide?0:1);let d=D;for(let k=.6;k<=D;k+=.35){const x=eye.x-f.x*k+r.x*o,y=eye.y-f.y*k,z=eye.z-f.z*k+r.z*o;const g=Math.max(H(x,z),W.water(x,z));if(y<g+.28){d=Math.max(.7,k-.35);break}}
 camera.d=lerp(camera.d||d,d,d<(camera.d||d)?.5:1-Math.exp(-5*dt));cam.position.set(eye.x-f.x*camera.d+r.x*o,eye.y-f.y*camera.d,eye.z-f.z*camera.d+r.z*o);const g=Math.max(H(cam.position.x,cam.position.z),W.water(cam.position.x,cam.position.z))+.24;if(cam.position.y<g)cam.position.y=g;aim.copy(cam.position).addScaledVector(f,10);if(camKick>.02){aim.x+=Math.sin(U.uTime.value*50)*camKick*.5;aim.y+=Math.cos(U.uTime.value*43)*camKick*.5}cam.lookAt(aim);
 const F=lerp(innerWidth<innerHeight?66:56,innerWidth<innerHeight?46:38,shS)+sp*5*(1-shS)-pushT*9;if(Math.abs(F-fov)>.05){fov=lerp(fov,F,1-Math.exp(-9*dt));cam.fov=fov;cam.updateProjectionMatrix()}
 A.hero.visible=camera.d>.95&&!(shS>.6&&camera.d<1.5)}
// ---- 主迴圈
let last=0,acc=0,ft=16,ftN=0,setT=0,titleA=0,lastYaw=9,upN=0;const tv=V3();
function frame(now){requestAnimationFrame(frame);if(window.__hold)return;const raw=(now-last)/1000;last=now;tickAll(Math.min(raw,.05),raw);perfTick(raw*1000,rn,cfg.q,pr)}
export function tickAll(dt,raw=dt,draw=true){const t=U.uTime.value+=dt;
 if(!paused){if(playing&&!cine&&!busy)G.t=(G.t+dt/50)%24;else if(!playing)G.t=G.t;
  if(quest()?.id==='q11'&&playing){if(G.t>6.6&&G.t<22)G.t=6.6;if(G.t<4.9||G.t>22)G.t=4.9;const up=P.pos.y>96;if(up&&!A.dragon.on){A.dragon.on=true;A.dragon.t=0;setTimeout(()=>{A.dragon.seen=true;toast('霧里薛','大溪之靈。提筆，跟著牠');sfx('dragon')},2500)}}
  let ix=(keys.r||0)-(keys.l||0)+inp.x,iy=(keys.f||0)-(keys.b||0)-inp.y;if(!free())ix=iy=0;
  if(playing&&!ride){const run=inp.run&&!inp.crouch&&!sketch;if(inp.jump&&inp.crouch)setCrouch(false);let n=Math.max(1,Math.ceil(dt/.02));for(let i=0;i<n;i++)A.movePlayer(dt/n,-ix,iy,run,inp.jump&&i===0,inp.crouch,yaw,sfx,sketch?(ink>0?1:.35):0);inp.jump=false;if(sketch){P.yaw+=angd(P.yaw,yaw)*Math.min(1,dt*10);if(P.swim||P.glide)setSketch(false)}}
  if(ride){ride.t+=dt/7;const k=sm(0,1,ride.t);ride.b.position.lerpVectors(ride.a,ride.e,k);ride.b.position.y=.1+Math.sin(t*1.6)*.04;ride.b.rotation.y=Math.atan2(ride.e.x-ride.a.x,ride.e.z-ride.a.z);ride.b.updateMatrix();P.pos.copy(ride.b.position);P.pos.y+=.38;P.sp=0;A.hero.position.copy(P.pos);A.hero.rotation.y=P.yaw=ride.b.rotation.y;A.animHuman(A.hero.userData.parts,0,0,{crouch:.35})}
  A.updateNPC(dt,t);if(playing)A.updateSpirits(dt,t,baits,ev);A.updateDragon(dt);
  for(const b of baits){if(b.fly){b.v.y-=16*dt;b.o.position.addScaledVector(b.v,dt);const g=W.ground(b.o.position.x,b.o.position.z);if(b.o.position.y<g+.13){b.o.position.y=g+.13;b.fly=false;b.on=true;sfx('step')}}else if(b.on&&(b.t-=dt)<0){b.on=false;b.o.visible=false}}
  for(const p of picks){if(!p.on){if((p.t-=dt)<0){p.on=true;p.o.visible=true}continue}const d=p.o.position.distanceTo(P.pos);p.o.visible=d<90;if(d<1.35&&playing){p.on=false;p.t=240;p.o.visible=false;G.bait++;bUI();sfx('pick');burst(p.o.position.clone().add(V3(0,.5,0)),7,[1,.6,.2],2)}}
 }
 W.setTime(playing?G.t:7.0,cam,playing?P.pos:tv.set(-14,2,-60));W.snapShadow(Q);
 if(playing)camera(dt);else{titleA+=dt*.022;const a=2.45+Math.sin(titleA)*.35;cam.position.set(28+Math.cos(a)*70,24+Math.sin(titleA*2)*2,-20+Math.sin(a)*60);cam.lookAt(110,26,30);if(cam.position.y<H(cam.position.x,cam.position.z)+3)cam.position.y=H(cam.position.x,cam.position.z)+3;U.uPlayer.value.set(cam.position.x+20,0,cam.position.z+5)}
 // LOD
 setT-=dt;const fy=Math.atan2(cam.matrixWorld.elements[8],cam.matrixWorld.elements[10])+PI;if(setT<0||Math.abs(angd(fy,lastYaw))>.22){setT=.6;lastYaw=fy;cam.updateMatrixWorld();cam.getWorldDirection(tv);tv.y=0;tv.normalize();W.updateSets(cam.position,tv);W.cullProps(cam.position)}
 // 光點
 gn=0;const n=W.env_.night,cp=cam.position;if(n>.02)for(const[x,y,z]of W.spots.lights){const d=Math.hypot(x-cp.x,z-cp.z);if(d<260)glow(x,y,z,.95*n,.45*n,.14*n,1.7)}for(const c of W.spots.camps){if(Math.hypot(c[0]-cp.x,c[2]-cp.z)<140){const k=.75+.25*Math.sin(t*11+c[0]);glow(c[0],c[1]+.45,c[2],.9*k,.42*k,.12*k,1.5);glow(c[0]+Math.sin(t*5)*.06,c[1]+.62+Math.sin(t*8)*.05,c[2],.9,.6,.2,.6)}}
 for(const c of A.spirits)if(c.s.id==='dengying'&&!c.gone&&c.d<130&&c.st!=='away'){const q=A.center(c);glow(q.x-Math.sin(c.yaw)*.2,q.y-.12,q.z-Math.cos(c.yaw)*.2,1*n,.72*n,.25*n,2.3)}
 if(n>.3)for(const f of FF){const x=P.pos.x+Math.cos(f.a+t*.05*f.s)*f.r,z=P.pos.z+Math.sin(f.a*1.3+t*.04)*f.r;const b=Math.max(0,Math.sin(t*(.8+f.s)+f.a*3));if(b>.05&&W.riverDist(x,z)>17)glow(x,H(x,z)+f.h+Math.sin(t*f.s+f.a)*.3,z,.55*b*n,.85*b*n,.25*b*n,.34)}
 for(const p of picks)if(p.on&&p.o.visible&&(p.o.position.x-P.pos.x)**2<1600)glow(p.o.position.x,p.o.position.y+.45,p.o.position.z,.35,.2,.06,.9+.2*Math.sin(t*3+p.o.position.x));
 for(let i=parts.length-1;i>=0;i--){const p=parts[i];p.l-=dt*1.1;if(p.l<=0){parts.splice(i,1);continue}p.v.multiplyScalar(1-dt*1.6);p.p.addScaledVector(p.v,dt);glow(p.p.x,p.p.y,p.p.z,p.c[0]*p.l,p.c[1]*p.l,p.c[2]*p.l,.45)}
 if(A.dragon.on)for(let i=0;i<50;i+=5){const s=A.dragon.seg[i].position;glow(s.x+Math.sin(t+i)*2,s.y+Math.cos(t*1.3+i)*2,s.z,.10,.16,.2,6)}
 if(W.spots.incense){const[x,y,z]=W.spots.incense;if(Math.hypot(x-cp.x,z-cp.z)<60)for(let i=0;i<6;i++){const k=(t*.16+i/6)%1;glow(x+Math.sin(k*7+t*.4)*k*.35,y+k*2.4,z+Math.cos(k*5)*k*.3,.10*(1-k),.10*(1-k),.09*(1-k),.6+k*1.3)}}
 glows.geometry.setDrawRange(0,gn);glows.geometry.attributes.position.needsUpdate=glows.geometry.attributes.gc.needsUpdate=true;glows.material.uniforms.h.value=rn.domElement.height/(2*Math.tan(cam.fov*PI/360));lamp.intensity=n*5*(playing?1:0);lamp.position.set(P.pos.x+Math.sin(yaw)*.6,P.pos.y+2.1,P.pos.z+Math.cos(yaw)*.6);
 if(playing&&!paused){if(sketch)sketching(dt);if(++upN%3===0){findUse();compass();$('#hud').classList.toggle('hid',P.hidden);$('#hud').classList.toggle('sk',sketch);ferryNear();const rd=W.riverDist(P.pos.x,P.pos.z),cd=W.creekDist(P.pos.x,P.pos.z);AU.tick({river:clamp(1-rd/70),rush:clamp(1-cd/26),high:clamp(P.pos.y/130),fast:P.glide?.6:clamp((P.sp-7)/20),night:n,dragon:A.dragon.on})}marks();acc+=dt;if(acc>20){acc=0;if(P.on&&!P.swim)save()}}
 else if(!playing&&upN++%5===0)AU.tick({river:.4,rush:0,high:.2,fast:0,night:0});
 glowMat().color.setRGB(1,.86+.05*Math.sin(t*3),.5);U.uWind.value=.8+.5*Math.sin(t*.13);
 if(draw)rn.render(scene,cam);
 // 動態解析度
 if(playing&&raw<.2){ft=lerp(ft,raw*1000,.05);if(++ftN>90){ftN=0;const mx=Math.min(devicePixelRatio||1,Q.pr);if(ft>25&&pr>.65){pr=Math.max(.65,pr*.86);size()}else if(ft<17.4&&pr<mx-.05){pr=Math.min(mx,pr*1.08);size()}}}}
// ---- 開始
setHold(()=>!!paused||busy);
function begin(isNew){if(playing)return;$('#title').style.pointerEvents='none';$('#go').blur();AU.start();vols();playing=true;$('#title').style.opacity=0;setTimeout(()=>$('#title').hidden=true,1100);$('#pad').classList.toggle('touch',touch);$('#keys').hidden=touch;$('#joyhint').hidden=!touch;grant();bUI();qUI();const old=G.pos&&G.intro!==false;
 if(G.pos){P.pos.set(...G.pos);const g=W.ground(P.pos.x,P.pos.z,P.pos.y+1);P.pos.y=Math.max(g,W.water(P.pos.x,P.pos.z)-1)}yaw=P.yaw=old?PI:.45;ferryPos(P.pos.z>-85);pitch=.16;cv.focus();
 (async()=>{if(!old){busy=true;await wait(500);await dialog(SCENES.intro);busy=false;G.intro=true;$('#hud').classList.remove('off');save();toast('景美溪，渡船頭','光緒十七年，1891');tip('move');toast(quest().n,quest().d)}else{$('#hud').classList.remove('off');const q=quest();if(q){toast(q.n,q.d);setTimeout(check,1200)}}})()}
$('#go').onclick=()=>begin();$('#again').onclick=()=>{if($('#again').dataset.sure){G=fresh();store.set(KEY,G);begin(true)}else{$('#again').dataset.sure=1;$('#again').textContent='進度會清除，再按一次確認'}};
document.addEventListener('visibilitychange',()=>{AU.pause(document.hidden);if(document.hidden&&playing)save()});
cv.addEventListener('webglcontextlost',e=>{e.preventDefault();if(playing)save();toast('畫面中斷','請重新整理頁面，進度已保存',9000)});
await step(98,'調墨');tickAll(.016,.016);$('#title').classList.remove('load');$('#bar').hidden=true;$('#tip').textContent=touch?'建議橫拿手機並開啟聲音':'建議開啟聲音';$('#go').hidden=false;if(store.get(KEY)?.pos){$('#go').textContent='繼續旅程';$('#again').hidden=false}requestAnimationFrame(t=>{last=t;frame(t)});
// 測試用入口
window.__g={sm,get G(){return G},P,A,W,U,cam,rn,scene,QUESTS,tickAll,set:o=>{if('yaw'in o)yaw=o.yaw;if('pitch'in o)pitch=o.pitch;if('t'in o)G.t=o.t;if('dist'in o)dist=distT=o.dist},begin,setSketch,setCrouch,talkTo,use,openP,closeP,keys,inp,get s(){return{sketch,ink,busy,paused,talking:talking(),act:act&&act.n,quest:quest()?.id,tgt:tgt?.s?.id}},warp,done,readStele,meadow,quest,advance,finale};
