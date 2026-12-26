// 世界：地形、溪流、天空、草木、聚落、碰撞
import {T,WORLD,V3,clamp,lerp,sm,rng,N,S,HT,H,nrm,U,tex,HGLSL,FOG,patch,toon,mats,env,chr} from './core.js';
import {STELES,MEADOW} from './data.js';
export const scene=new T.Scene();
export const POND={x:-352,z:-262,rx:33,rz:26,y:7.45};
const P2=(a,x,z)=>{let b=1e9,k=0;for(let i=0;i<a.length;i++){const d=(a[i][0]-x)**2+(a[i][1]-z)**2;if(d<b){b=d;k=i}}return[Math.sqrt(b),k]};
let mcv;export function clearGrass(x,z,r){if(!mcv){mcv=document.createElement('canvas');mcv.width=mcv.height=512;mcv.getContext('2d').drawImage(tex.mask.image,0,0)}const g=mcv.getContext('2d'),X=(x/S+.5)*512,Y=(z/S+.5)*512,q=r/S*512+1,a=g.createRadialGradient(X,Y,0,X,Y,q);a.addColorStop(0,'#00f');a.addColorStop(.6,'#00f');a.addColorStop(1,'#fff');g.globalCompositeOperation='multiply';g.fillStyle=a;g.fillRect(X-q,Y-q,q*2,q*2)}
const flushMask=()=>{if(mcv){tex.mask.image=mcv;tex.mask.needsUpdate=true}};
export const riverDist=(x,z)=>P2(WORLD.main,x,z)[0],creekDist=(x,z)=>Math.min(P2(WORLD.creek,x,z)[0],P2(WORLD.rill,x,z)[0]);
export function water(x,z){let[d,k]=P2(WORLD.main,x,z);if(d<WORLD.main[k][3]*1.9)return 0;[d,k]=P2(WORLD.creek,x,z);if(d<WORLD.creek[k][3]*1.5)return WORLD.creek[k][2];[d,k]=P2(WORLD.rill,x,z);if(d<WORLD.rill[k][3]*1.5)return WORLD.rill[k][2];if(((x-POND.x)/POND.rx)**2+((z-POND.z)/POND.rz)**2<1)return POND.y;return -99}
export const mask=(()=>{let d;return(x,z)=>{if(!d){const c=document.createElement('canvas');c.width=c.height=512;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(tex.mask.image,0,0);d=g.getImageData(0,0,512,512).data}const i=clamp((x/S+.5)*512|0,0,511),j=clamp((z/S+.5)*512|0,0,511),p=(j*512+i)*4;return[d[p]/255,d[p+1]/255,d[p+2]/255]}})();
// ---- 碰撞與可站平台
const cell=8,grid=new Map();const key=(x,z)=>(Math.floor(x/cell)+200)*1000+Math.floor(z/cell)+200;
function addC(c,r){for(let i=Math.floor((c.x-r)/cell);i<=Math.floor((c.x+r)/cell);i++)for(let j=Math.floor((c.z-r)/cell);j<=Math.floor((c.z+r)/cell);j++){const k=(i+200)*1000+j+200;(grid.get(k)||grid.set(k,[]).get(k)).push(c)}}
export const circle=(x,z,r,h=99)=>addC({x,z,r,h:H(x,z)+h},r+1);
export const box=(x,z,w,d,rot,h=99)=>addC({x,z,w:w/2,d:d/2,c:Math.cos(rot),s:Math.sin(rot),h},Math.hypot(w,d)/2+1);
export function collide(p,r){for(const c of grid.get(key(p.x,p.z))||[]){if(p.y>c.h)continue;const dx=p.x-c.x,dz=p.z-c.z;if(c.r){const d=Math.hypot(dx,dz),m=c.r+r;if(d<m&&d>1e-4){p.x=c.x+dx/d*m;p.z=c.z+dz/d*m}}else{const lx=dx*c.c-dz*c.s,lz=dx*c.s+dz*c.c,ex=c.w+r,ez=c.d+r;if(Math.abs(lx)<ex&&Math.abs(lz)<ez){let nx=lx,nz=lz;if(ex-Math.abs(lx)<ez-Math.abs(lz))nx=Math.sign(lx)*ex;else nz=Math.sign(lz)*ez;p.x=c.x+nx*c.c+nz*c.s;p.z=c.z-nx*c.s+nz*c.c}}}}
const decks=[];const deck=(x,z,w,d,rot,f)=>decks.push({x,z,w:w/2,d:d/2,c:Math.cos(rot),s:Math.sin(rot),f});
export function ground(x,z,y=1e9){let g=H(x,z);for(const k of decks){const dx=x-k.x,dz=z-k.z;if(dx*dx+dz*dz>200)continue;const lx=dx*k.c-dz*k.s,lz=dx*k.s+dz*k.c;if(Math.abs(lx)<k.w&&Math.abs(lz)<k.d){const h=k.f(lx,lz);if(h>g&&y>h-.75)g=h}}return g}
// ---- 地形
const LOD=[];
export function buildTerrain(q){
 const mat=toon({vertexColors:false,map:tex.color},{key:'terrain',fpars:'uniform sampler2D uNrm,uMask;',uniforms:{uNrm:{value:tex.n}},frag:f=>f.replace('#include <normal_fragment_begin>',`vec3 wn=texture2D(uNrm,vMapUv).xyz*2.-1.;vec2 wxz=vRel.xz+cameraPosition.xz;float near=exp(-length(vRel)*.02);
   vec2 dn=texture2D(uNoise,wxz*.16).rg-texture2D(uNoise,wxz*.16+vec2(.02,.013)).rg;wn=normalize(wn+vec3(dn.x,0.,dn.y)*2.2*near);
   vec3 normal=normalize((viewMatrix*vec4(wn,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`)
  .replace('#include <map_fragment>',`#include <map_fragment>
   {vec2 w=vRel.xz+cameraPosition.xz;float d=length(vRel);vec4 a=texture2D(uNoise,w*.045),b=texture2D(uNoise,w*.31),c=texture2D(uNoise,vec2(w.x*.9+w.y*.35,w.y*1.6)*.5);
   vec3 mk=texture2D(uMask,vMapUv).rgb;float g=mk.r;diffuseColor.rgb*=1.-.34*mk.b*smoothstep(18.,110.,d);float k=.86+.28*mix(b.g,a.g,smoothstep(10.,120.,d));diffuseColor.rgb*=k;
   diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.17,1.10,.90),smoothstep(.5,.68,a.r)*g*.8);
   diffuseColor.rgb*=1.+(c.b-.5)*.34*exp(-d*.03);}`)});
 const C=8,Q=(N-1)/C,step=S/(N-1);const idx=[1,2,4].map(s=>{const n=Q/s,I=[],w=n+1;for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*w+i;I.push(a,a+w,a+1,a+1,a+w,a+w+1)}
   // 裙邊
   const base=w*w,edge=[];for(let i=0;i<n;i++)edge.push([i,i+1]);for(let i=0;i<n;i++)edge.push([i*w+n,(i+1)*w+n]);for(let i=n;i>0;i--)edge.push([n*w+i,n*w+i-1]);for(let i=n;i>0;i--)edge.push([i*w,(i-1)*w]);edge.forEach(([a,b],k)=>{const p=base+k*2;I.push(a,b,p,b,p+1,p)});return{I,edge,n,w}});
 for(let cj=0;cj<C;cj++)for(let ci=0;ci<C;ci++){const L=new T.LOD(),x0=-S/2+ci*Q*step,z0=-S/2+cj*Q*step,cx=x0+Q*step/2,cz=z0+Q*step/2;
  [1,2,4].forEach((s,l)=>{const{I,edge,n,w}=idx[l],nv=w*w+edge.length*2,p=new Float32Array(nv*3),nn=new Float32Array(nv*3),uv=new Float32Array(nv*2);const put=(k,i,j,dy)=>{const gi=ci*Q+i*s,gj=cj*Q+j*s,X=-S/2+gi*step,Z=-S/2+gj*step;p.set([X-cx,HT[gj*N+gi]-dy,Z-cz],k*3);nn.set([0,1,0],k*3);uv.set([X/S+.5,Z/S+.5],k*2)};
   for(let j=0;j<w;j++)for(let i=0;i<w;i++)put(j*w+i,i,j,0);edge.forEach(([a,b],k)=>{put(w*w+k*2,a%w,a/w|0,3+l*2);put(w*w+k*2+1,b%w,b/w|0,3+l*2)});
   const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('normal',new T.BufferAttribute(nn,3));g.setAttribute('uv',new T.BufferAttribute(uv,2));g.setIndex(I);const m=new T.Mesh(g,mat);m.receiveShadow=true;L.addLevel(m,[0,q.lod1,q.lod1*2.4][l])});
  L.position.set(cx,0,cz);scene.add(L);LOD.push(L)}
 // 地圖外的遠山
 const R=rng(4),ns=(x,z)=>{const g=tex.noise.image,u=((x*.00042%1)+1)%1*255|0,v=((z*.00042%1)+1)%1*255|0;return g.data[(v*256+u)*4]/255};const ring=30,seg=224,pos=[],col=[],ix=[];
 for(let j=0;j<=ring;j++)for(let i=0;i<=seg;i++){const t=i/seg*4,sd=t|0,f=(t-sd)*2-1,e=[[f,-1],[1,f],[-f,1],[-1,-f]][Math.min(sd,3)];let ex=e[0],ez=e[1];if(i===seg){ex=-1;ez=-1}const k=j/ring,r=450+Math.pow(k,1.6)*2300,cr=Math.hypot(ex,ez),x=ex*(450+(r-450)/lerp(1,cr,k)),z=ez*(450+(r-450)/lerp(1,cr,k));
  const base=H(clamp(x,-449,449),clamp(z,-449,449)),dr=Math.abs(z-(x>0?-235-(x-450)*.12:5+(x+450)*-.1)),rv=sm(18,170,dr),hh=lerp(base,(8+Math.pow(1-Math.abs(ns(x+300,z)-.5)*2,2.2)*120+Math.pow(1-Math.abs(ns(x*2.3,z*2.3+90)-.5)*2,2)*55+ns(x*7,z*7)*20)*rv*(z<0&&x<0?.55:1)*(1-k*.15),sm(0,.55,k))-.4*(j>0)-(rv<.05&&j>0?1.5:0);pos.push(x,hh,z);const c=new T.Color().setHSL(.255+ns(x*3,z*3)*.05,.27,.27+ns(x*5,z*4)*.10);col.push(c.r,c.g,c.b)}
 for(let j=0;j<ring;j++)for(let i=0;i<seg;i++){const a=j*(seg+1)+i,b=a+seg+1;ix.push(a,a+1,b,a+1,b+1,b)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.setIndex(ix);g.computeVertexNormals();const m=new T.Mesh(g,toon({side:T.DoubleSide},{brush:1,key:'far'}));m.frustumCulled=false;scene.add(m);
}
// ---- 溪水
export function buildWater(){
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{...U,uTop:SKY.uTop,uHor:SKY.uHor,uLit:SKY.uLit},vertexShader:`attribute vec3 flow;varying vec3 vRel,vW,vF;varying float vWY;void main(){vec4 m=viewMatrix*vec4(position,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=position.y;vW=position;vF=flow;gl_Position=projectionMatrix*m;}`,
 fragmentShader:`precision highp float;varying vec3 vRel,vW,vF;varying float vWY;uniform float uTime;uniform sampler2D uNoise;uniform vec3 uTop,uHor;uniform float uLit;${HGLSL}${FOG}
 void main(){float d=length(vRel);vec3 dir=vRel/d;float dep=vWY-hAt(vW.xz);if(dep<-.02)discard;
  vec2 fd=normalize(vF.xy+1e-5);float sp=vF.z;vec2 q=vec2(dot(vW.xz,fd),dot(vW.xz,vec2(-fd.y,fd.x)));
  float a=texture2D(uNoise,vec2(q.x*.030-uTime*.03*sp,q.y*.075)).g,b=texture2D(uNoise,vec2(q.x*.071-uTime*.055*sp,q.y*.16)+.37).g,c=texture2D(uNoise,vec2(q.x*.17-uTime*.11*sp,q.y*.36)).b;
  float w=a*.55+b*.45;vec3 n=normalize(vec3((a-b)*.5,1.,(b-c)*.45));
  float fr=pow(1.-max(dot(-dir,n),0.),3.2);vec3 r=reflect(dir,n);vec3 sky=mix(uHor,uTop,smoothstep(0.,.55,max(r.y,0.)));
  vec3 shal=vec3(.42,.60,.53),deep=vec3(.13,.36,.40);vec3 col=mix(shal,deep,smoothstep(.1,1.9,dep))*uLit;
  col+=smoothstep(.52,.60,w)*.055*uLit;col-=smoothstep(.50,.42,w)*.035*uLit;
  col=mix(col,sky,clamp(fr*.78+.05,0.,.82));
  float gl=pow(max(dot(r,uSun),0.),260.)*step(.47,c);col+=vec3(1.,.93,.75)*gl*1.3*(1.-uNight*.7);
  float ed=1.-smoothstep(.0,.30+.16*sin(uTime*.9+vW.x*.4+vW.z*.3),dep);float fo=max(ed*smoothstep(.38,.56,c*.6+b*.5),smoothstep(1.5,3.6,sp)*smoothstep(.56,.66,b*.6+c*.4));
  col=mix(col,vec3(.95,.97,.93)*mix(.35,1.,uLit),clamp(fo,0.,1.)*.8);
  float al=smoothstep(-.02,.22,dep)*mix(.66,.94,smoothstep(.1,1.5,dep));al=max(al,fo*.8);
  gl_FragColor=vec4(grade(aerial(col,vRel,vWY)),al);}`});
 const rib=(P,wide,lift)=>{const p=[],f=[],ix=[],K=8;P.forEach((a,i)=>{const b=P[Math.min(i+1,P.length-1)],c=P[Math.max(i-1,0)];let tx=b[0]-c[0],tz=b[1]-c[1];const l=Math.hypot(tx,tz);tx/=l;tz/=l;const drop=(c[2]-b[2])/l;for(let k=0;k<=K;k++){const o=(k/K*2-1)*a[3]*wide;p.push(a[0]-tz*o,a[2]+lift,a[1]+tx*o);f.push(tx,tz,1+clamp(drop*7,0,2.6))}if(i)for(let k=0;k<K;k++){const q=(i-1)*(K+1)+k;ix.push(q,q+1,q+K+1,q+1,q+K+2,q+K+1)}});const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('flow',new T.Float32BufferAttribute(f,3));g.setIndex(ix);const m=new T.Mesh(g,mat);m.renderOrder=2;mat.side=T.DoubleSide;scene.add(m)};
 rib(WORLD.main,1.9,0);rib(WORLD.creek.filter(p=>p[1]<500),1.42,0);rib(WORLD.rill,1.5,0);
 const p=[POND.x,POND.y,POND.z],f=[1,.3,.35],ix=[];for(let i=0;i<=48;i++){const a=i/48*Math.PI*2;p.push(POND.x+Math.cos(a)*POND.rx*1.12,POND.y,POND.z+Math.sin(a)*POND.rz*1.12);f.push(1,.3,.35);if(i)ix.push(0,i,i+1)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('flow',new T.Float32BufferAttribute(f,3));g.setIndex(ix);const m=new T.Mesh(g,mat);m.renderOrder=2;scene.add(m);
}
// ---- 天空與時辰
export const SKY={uTop:{value:new T.Color()},uMid:{value:new T.Color()},uHor:{value:new T.Color()},uCloud:{value:new T.Color()},uCloudS:{value:new T.Color()},uLit:{value:1}};
let dome;export const sun=new T.DirectionalLight(0xffffff,2),hemi=new T.HemisphereLight(0xffffff,0x888866,1.5);
export function buildSky(q){
 dome=new T.Mesh(new T.SphereGeometry(1800,40,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{...U,...SKY},vertexShader:`varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}`,
 fragmentShader:`precision highp float;varying vec3 d;uniform vec3 uTop,uMid,uHor,uCloud,uCloudS;uniform sampler2D uNoise;uniform float uTime;${FOG}
 float cl(vec2 p){return texture2D(uNoise,p).r*.62+texture2D(uNoise,p*2.7+.2).g*.27+texture2D(uNoise,p*7.1).b*.11;}
 void main(){vec3 v=normalize(d);float h=max(v.y,0.);vec3 c=mix(uHor,uMid,smoothstep(0.,.22,h));c=mix(c,uTop,smoothstep(.16,.75,h));
  float s=max(dot(v,uSun),0.);c+=mix(vec3(.28,.20,.10),vec3(.05,.07,.10),uNight)*pow(s,7.);
  float paint=(texture2D(uNoise,v.xz/(h+.35)*.9).b-.5)*.018;c+=paint;
  if(uNight>.02){vec2 g=v.xz/(1.+v.y)*70.;vec2 id=floor(g);float r=texture2D(uNoise,(id+.5)/256.).b*7.3+texture2D(uNoise,(id.yx+.5)/256.).a*13.7;r=fract(r*17.);float st=smoothstep(.16,.02,length(fract(g)-.5))*step(.93,r)*(.6+.4*sin(uTime*2.+r*90.));c+=st*uNight*smoothstep(.03,.25,h)*vec3(.9,.95,1.);}
  float disc=smoothstep(mix(.99925,.9994,uNight),mix(.99955,.9996,uNight),s);
  // 水彩雲：兩層，邊緣留飛白
  vec2 p=v.xz/(h+.16);float m=smoothstep(.02,.16,h);
  float a=cl(p*vec2(.055,.085)+uTime*.0009),b=cl(p*vec2(.055,.085)+uTime*.0009+uSun.xz*.018);
  float e=smoothstep(.485,.585,a)*m;vec3 cc=mix(uCloud,uCloudS,smoothstep(.0,.10,b-a+.045)*.85+smoothstep(.6,.75,a)*.35);cc+=vec3(.16,.12,.05)*pow(s,5.)*(1.-uNight);
  c=mix(c,mix(c,vec3(1.,.97,.86),1.),disc*(1.-e*.9));c=mix(c,cc,e*.88);
  float a2=cl(p*vec2(.085,.06)+vec2(uTime*.0016,.4));c=mix(c,uCloud,smoothstep(.54,.74,a2)*m*.16);
  // 地平線積雲
  float az=atan(v.z,v.x)/6.2832;float t=cl(vec2(az*2.,.13))*.24+cl(vec2(az*6.,.61))*.07;t+=(texture2D(uNoise,vec2(az*9.,h*3.)).g-.5)*.10;float bank=smoothstep(t,t-.10,h+.055);c=mix(c,mix(uCloud,uHor,.35+.4*smoothstep(.12,.0,h)),bank*.75);
  c=mix(c,mix(uFogA,uFogB,pow(s,5.)*.85),smoothstep(.10,-.02,v.y)*.85);
  gl_FragColor=vec4(grade(c),1.);}`}));dome.frustumCulled=false;dome.renderOrder=-10;scene.add(dome);
 sun.castShadow=q.shadow>0;if(q.shadow){sun.shadow.mapSize.set(q.shadow,q.shadow);const c=sun.shadow.camera,r=q.shR;c.left=c.bottom=-r;c.right=c.top=r;c.near=1;c.far=260;sun.shadow.bias=-.0006;sun.shadow.normalBias=.06}scene.add(sun,sun.target,hemi);
}
const K=[ // 時，日光色，強度，天光，地光，霧A，霧B，天頂，天中，地平，雲亮，雲影，霧濃，水亮
 [0,'#8fa8e0',.75,'#4d638f','#2b3a44','#28395c','#3a4c70','#0d1a38','#182a50','#2d4268','#3c4f78','#22325a',.28,.36],
 [4.7,'#8fa8e0',.7,'#566c98','#33414a','#3b4c70','#6d6a86','#16264c','#2f4470','#6d7396','#5a6690','#33446e',.55,.42],
 [6,'#ffc08a',1.7,'#a9b8d2','#7b7a62','#c3c4c8','#f7cfa0','#5f8fc0','#a9c3d2','#f3d3ae','#fdeed8','#b9b2c0',.62,.85],
 [8.2,'#ffe9c2',2.35,'#c2d8ec','#8f9068','#bfd3da','#f0e4c4','#4a8ec6','#8fc0dc','#dfe9dd','#fffdf4','#b8c8d8',.26,1],
 [12,'#fff6e0',2.55,'#cfe2f2','#9c9c70','#b4d0dd','#e2ebdf','#3c82c2','#7db6dc','#d3e6e6','#ffffff','#b6cadc',.13,1],
 [16,'#ffe6bd',2.35,'#c6d8ea','#9b9566','#c2d1d2','#f5e0b0','#4888bf','#93bcd2','#eee3c4','#fffaea','#bcc3cf',.17,1],
 [18.1,'#ffa468',1.85,'#b3aec8','#86705a','#d9ad96','#ffc07c','#5b77ae','#c79fa2','#ffc48c','#ffdcb8','#a98ba2',.30,.82],
 [19.3,'#a592c8',.8,'#62699c','#3d4152','#56577f','#8b6a80','#1f2f5e','#4b4c80','#a07488','#7a6a90','#40446e',.34,.48],
 [21,'#8fa8e0',.75,'#4d638f','#2b3a44','#28395c','#3a4c70','#0d1a38','#182a50','#2d4268','#3c4f78','#22325a',.26,.36],
 [24,'#8fa8e0',.75,'#4d638f','#2b3a44','#28395c','#3a4c70','#0d1a38','#182a50','#2d4268','#3c4f78','#22325a',.28,.36]].map(k=>k.map((v,i)=>typeof v==='string'?new T.Color().setStyle(v,i<5&&i!==2?T.SRGBColorSpace:T.LinearSRGBColorSpace):v));
export const env_={night:0,t:8};
export function setTime(t,cam,pp){t=(t+24)%24;env_.t=t;let i=0;while(K[i+1][0]<t)i++;const a=K[i],b=K[i+1],f=(t-a[0])/(b[0]-a[0]),C=(o,k)=>o.copy(a[k]).lerp(b[k],f);
 C(sun.color,1);sun.intensity=lerp(a[2],b[2],f);C(hemi.color,3);C(hemi.groundColor,4);hemi.intensity=1.55+.45*(t<12?1-sm(4.6,6,t):sm(18.3,19.6,t));C(U.uFogA.value,5);C(U.uFogB.value,6);C(SKY.uTop.value,7);C(SKY.uMid.value,8);C(SKY.uHor.value,9);C(SKY.uCloud.value,10);C(SKY.uCloudS.value,11);U.uMist.value=lerp(a[12],b[12],f);SKY.uLit.value=lerp(a[13],b[13],f);
 env_.night=U.uNight.value=t<12?1-sm(4.6,6,t):sm(18.3,19.6,t);
 const day=t>5.2&&t<18.9,w=day?(t-5.2)/13.7:((t<12?t+24:t)-18.9)/10.3,e=Math.sin(w*Math.PI),az=lerp(-.25,Math.PI+.25,w);const s=U.uSun.value.set(Math.cos(az),.16+e*.95,-.42+(-.25*e)).normalize();if(s.z<0)s.z=-s.z*.0+(.42);s.normalize();
 sun.target.position.copy(pp);sun.position.copy(pp).addScaledVector(s,130);
}
// 陰影貼齊紋素避免閃爍
export function snapShadow(q){if(!q.shadow)return;const s=q.shR*2/q.shadow;for(const a of['x','z']){const d=Math.round(sun.target.position[a]/s)*s-sun.target.position[a];sun.target.position[a]+=d;sun.position[a]+=d}}
// ---- 草：貼著玩家循環的草場，頂點內取樣高度
export function buildGrass(q){
 const B=[],nr=[],ut=[],ix=[],R=rng(3),nb=q.blades;for(let b=0;b<nb;b++){const a=R()*6.28,r=R()*.17,x=Math.cos(a)*r,z=Math.sin(a)*r,h=.55+R()*.5,w=.021+R()*.013,fa=R()*6.28,dx=Math.cos(fa)*w,dz=Math.sin(fa)*w,lx=Math.cos(a)*(.10+R()*.18),lz=Math.sin(a)*(.10+R()*.18),k=B.length/3;B.push(x-dx,0,z-dz,x+dx,0,z+dz,x-dx*.72+lx*.35,h*.55,z-dz*.72+lz*.35,x+dx*.72+lx*.35,h*.55,z+dz*.72+lz*.35,x+lx,h,z+lz);ut.push(0,0,.55,.55,1);for(let i=0;i<5;i++)nr.push(0,1,0);ix.push(k,k+1,k+2,k+1,k+3,k+2,k+2,k+3,k+4)}
 const G=q.grassN,HX=q.grassR,g=new T.InstancedBufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(B,3));g.setAttribute('normal',new T.Float32BufferAttribute(nr,3));g.setAttribute('tip',new T.Float32BufferAttribute(ut,1));g.setIndex(ix);const o=new Float32Array(G*G*4);for(let i=0;i<G*G;i++)o.set([((i%G)+R()*.95)/G*2*HX,((i/G|0)+R()*.95)/G*2*HX,R(),R()],i*4);g.setAttribute('ofs',new T.InstancedBufferAttribute(o,4));g.instanceCount=G*G;
 const m=toon({vertexColors:false,side:T.DoubleSide},{key:'grass'+HX,vpars:`attribute float tip;attribute vec4 ofs;varying vec3 vC;uniform sampler2D uCol,uMask,uNoise;${HGLSL}`,vert:v=>v.replace('#include <begin_vertex>',`
  vec2 cc=uPlayer.xz;vec2 gp=mod(ofs.xy-cc+${HX.toFixed(1)},${(HX*2).toFixed(1)})-${HX.toFixed(1)}+cc;vec2 guv=gp/${S.toFixed(1)}+.5;vec4 mk=texture2D(uMask,guv);float gd=length(gp-cc);
  float nn=texture2D(uNoise,gp*.021).r,n2=texture2D(uNoise,gp*.09+.3).g;float den=max(mk.r*smoothstep(.30,.62,nn*.55+n2*.5),mk.g);
  float sc=step(ofs.z*.92+.05,den)*(1.-smoothstep(${(HX*.62).toFixed(1)},${(HX*.97).toFixed(1)},gd))*(.55+.75*ofs.w)*mix(.62+.75*smoothstep(.42,.66,nn),1.5,mk.g);
  float ca=cos(ofs.w*6.283),sa=sin(ofs.w*6.283);vec3 transformed=vec3(position.x*ca-position.z*sa,position.y,position.x*sa+position.z*ca)*vec3(1.15,sc,1.15)*step(.01,sc)*smoothstep(1.1,3.2,length(vec3(gp.x,hAt(gp)+.5,gp.y)-cameraPosition));
  float gust=sin(uTime*1.5+gp.x*.11+gp.y*.07)*.5+.5;float wv=(gust*.16+sin(uTime*3.4+ofs.w*20.+gp.x)*.05)*tip*tip*sc*uWind;transformed.x+=wv;transformed.z+=wv*.45;
  vec2 away=gp+transformed.xz-uPlayer.xz;float pd=length(away);float ps=(1.-smoothstep(.25,1.05,pd))*tip;transformed.xz+=away/max(pd,.05)*ps*.42;transformed.y*=1.-ps*.5;
  transformed+=vec3(gp.x,hAt(gp)-.03,gp.y);
  vec3 gc=texture2D(uCol,guv).rgb;gc=mix(gc,gc*vec3(1.17,1.10,.90),smoothstep(.5,.68,texture2D(uNoise,gp*.045).r)*mk.r*.8);vC=gc*mix(vec3(.86),mix(vec3(1.14,1.12,1.02),vec3(1.24,1.16,1.0),step(.82,ofs.z)),tip)*(.93+.16*ofs.w)*(1.+gust*tip*.10);`)
  .replace('#include <beginnormal_vertex>',`vec2 np=mod(ofs.xy-uPlayer.xz+${HX.toFixed(1)},${(HX*2).toFixed(1)})-${HX.toFixed(1)}+uPlayer.xz;vec3 objectNormal=normalize(vec3(hAt(np-vec2(1.5,0.))-hAt(np+vec2(1.5,0.)),3.,hAt(np-vec2(0.,1.5))-hAt(np+vec2(0.,1.5))));`),
  fpars:'varying vec3 vC;',frag:f=>f.replace('#include <color_fragment>','diffuseColor.rgb*=vC;').replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 const mesh=new T.Mesh(g,m);mesh.frustumCulled=false;mesh.receiveShadow=true;scene.add(mesh);return mesh}
// ---- 樹與地被的實例化 LOD
const sets=[];
function iset(items,levels,max){ // items: {x,y,z,r,s,c} levels:[{geo,mat,to,shadow}]
 const n=items.length,mt=new Float32Array(n*16),cl=new Float32Array(n*3),m=new T.Matrix4(),q=new T.Quaternion(),up=V3(0,1,0);items.forEach((o,i)=>{q.setFromAxisAngle(up,o.r);if(o.tilt)q.premultiply(new T.Quaternion().setFromUnitVectors(up,o.tilt));m.compose(V3(o.x,o.y,o.z),q,V3(o.s,o.sy||o.s,o.s));mt.set(m.elements,i*16);const c=o.c||[1,1,1];cl.set(c,i*3)});
 const L=levels.map(l=>{const k=l.geos.map(([g,mat,sh])=>{const im=new T.InstancedMesh(g,mat,Math.min(n,l.cap||n));im.instanceColor=new T.InstancedBufferAttribute(new Float32Array(im.instanceMatrix.count*3).fill(1),3);im.frustumCulled=false;im.castShadow=!!sh;im.receiveShadow=true;im.count=0;scene.add(im);return im});return{...l,k}});sets.push({items,mt,cl,L,n})}
export function updateSets(p,dir,force){for(const s of sets){const cnt=s.L.map(()=>0);for(let i=0;i<s.n;i++){const o=s.items[i],dx=o.x-p.x,dz=o.z-p.z,d=Math.hypot(dx,dz);if(d>14&&dx*dir.x+dz*dir.z<d*-.05-6)continue;for(let l=0;l<s.L.length;l++)if(d<s.L[l].to){const L=s.L[l];if(cnt[l]>=L.k[0].instanceMatrix.count)break;for(const im of L.k){im.instanceMatrix.array.set(s.mt.subarray(i*16,i*16+16),cnt[l]*16);im.instanceColor.array.set(s.cl.subarray(i*3,i*3+3),cnt[l]*3)}cnt[l]++;break}}
  s.L.forEach((L,l)=>L.k.forEach(im=>{im.count=cnt[l];im.visible=cnt[l]>0;im.instanceMatrix.clearUpdateRanges();im.instanceMatrix.addUpdateRange(0,cnt[l]*16);im.instanceMatrix.needsUpdate=true;im.instanceColor.clearUpdateRanges();im.instanceColor.addUpdateRange(0,cnt[l]*3);im.instanceColor.needsUpdate=true}))}}
function fewer(g,n,k){const p=g.attributes.position.array.slice(),src=g.index.array,I=src.slice(0,n*6);const u=new T.BufferGeometry();for(let q=0;q<n;q++){const v=[...new Set(I.slice(q*6,q*6+6))],c=[0,0,0];v.forEach(i=>{for(let a=0;a<3;a++)c[a]+=p[i*3+a]/v.length});v.forEach(i=>{for(let a=0;a<3;a++)p[i*3+a]=c[a]+(p[i*3+a]-c[a])*k})}u.setAttribute('position',new T.BufferAttribute(p,3));for(const a of['normal','color','uv'])u.setAttribute(a,g.attributes[a]);u.setIndex(new T.BufferAttribute(I,1));return u}
export const HIDE=[[27,-34,7],[58,24,7],[-24,58,9],[92,72,7],[34,118,8],[-134,190,7],[-72,204,6],[-34,238,7],[-56,-222,6],[-140,-246,6],[204,94,6],[110,196,6],[146,14,7],[234,86,5],[284,30,5],[-112,-108,6],[-2,138,8],[170,182,7],[196,-178,8],[40,52,6],[-204,-138,7],[-30,310,7],[92,142,6]];
export function buildPlants(q){
 const R=rng(21),sp=[[],[],[],[]],tr=WORLD.trees;const g=n=>env[n].g;
 for(let i=0;i<tr.length;i+=4){const[x,z,k,s]=[tr[i],tr[i+1],tr[i+2],tr[i+3]],v=.86+R()*.26,w=R();sp[k].push({x,z,y:H(x,z)-.15,r:R()*6.28,s:s*[1.12,1.05,1.0,.95][k],sy:s*[1.12,1.05,1.0,.95][k]*(.88+R()*.3),c:[v*(1+.16*(w>.75?1:0)),v,v*(1-.18*(w>.75?1:0))]});if(k!==3)circle(x,z,[.5,.32,.5][k]*s);else circle(x,z,.25)}
 ['camphor','acacia','bamboo','fern'].forEach((n,k)=>{const lo=g(n+'_leafL'),xl=k===3?lo:fewer(lo,15,2.6);iset(sp[k],[{to:q.t0,geos:[[g(n+'_trunk'),mats.trunk,q.shadow>0],[g(n+'_leaf'),mats.leaf,q.shadow>0]]},{to:q.t1,geos:[[g(n+'_trunk'),mats.trunk],[fewer(lo,k===3?56:lo.index.count/6,k===3?1:1.28),mats.leaf]]},{to:q.t2,geos:[[xl,mats.leaf]]}])});
 const at=(a,s)=>a.map(([x,z])=>({x,z,y:H(x,z)-.05,r:R()*6.28,s:s*(.85+R()*.3)}));
 iset(at(WORLD.tea,1.5),[{to:q.low*1.5,geos:[[g('tea'),mats.low]]}]);iset(at(WORLD.indigo,1.35),[{to:q.low*1.4,geos:[[g('indigo'),mats.low]]}]);
 const bush=[],fern=[],rock=[[],[],[]];for(let i=0;i<q.scatter;i++){const x=(R()-.5)*850,z=(R()-.5)*850,m=mask(x,z);if(m[1]>.1)continue;const n=nrm(x,z),rd=riverDist(x,z);if(rd<22&&rd>15&&R()<.55){rock[i%3].push({x,z,y:H(x,z)-.1,r:R()*6.28,s:.25+R()*.7,c:[1.1,1.08,1.05]});continue}if(rd<20)continue;if(m[2]>.45){(R()<.55?fern:bush).push({x,z,y:H(x,z)-.06,r:R()*6.28,s:.8+R()*.8,tilt:n})}else if(m[0]>.3&&R()<.10)bush.push({x,z,y:H(x,z)-.06,r:R()*6.28,s:.6+R()*.6,tilt:n});else if(n.y<.86&&R()<.3)rock[i%3].push({x,z,y:H(x,z)-.3,r:R()*6.28,s:.8+R()*1.9})}
 for(const c of[WORLD.creek,WORLD.rill])for(const p of c){if(Math.abs(p[0])>440||Math.abs(p[1])>440)continue;for(let k=0;k<2;k++){if(R()<.35)continue;const a=R()*6.28,d=p[3]*(.55+R()*.75),x=p[0]+Math.cos(a)*d,z=p[1]+Math.sin(a)*d,s=.3+R()*.85;rock[(R()*3)|0].push({x,z,y:H(x,z)-.12,r:R()*6.28,s});if(s>.8)circle(x,z,s*.75,s*.7)}if(R()<.5){const a=R()*6.28,d=p[3]*(1.3+R()*.8);const fx=p[0]+Math.cos(a)*d,fz=p[1]+Math.sin(a)*d;if(H(fx,fz)>p[2]+.15)fern.push({x:fx,z:fz,y:H(fx,fz),r:R()*6.28,s:.9+R()*.8})}}
 iset(bush,[{to:q.low,geos:[[g('bush'),mats.low]]}]);iset(fern,[{to:q.low,geos:[[g('fernlow'),mats.low]]}]);rock.forEach((r,i)=>{r.forEach(o=>{if(o.s>1.2)circle(o.x,o.z,o.s*.8,o.s)});iset(r,[{to:q.low*1.7,geos:[[g('rock'+i),mats.prop,q.shadow>0]]}])});
 // 芒草叢：可以藏身
 const B=[],C=[],Nn=[],I=[];for(let b=0;b<11;b++){const a=R()*6.28,l=.25+R()*.55,h=1.25+R()*.75,w=.035,dx=Math.sin(a)*w,dz=-Math.cos(a)*w,cx=Math.cos(a),cz=Math.sin(a),k=B.length/3,pl=b<4;[[0,0,1],[.25,.6,1.1],[.6,.92,.8],[1,1,.1]].forEach(([u,v,ww],i)=>{const r=.06+l*u*u;B.push(cx*r-dx*ww,h*v,cz*r-dz*ww,cx*r+dx*ww,h*v,cz*r+dz*ww);const c=new T.Color().set(['#6f8a45','#9aaa55','#bdb768','#d8c98a'][i]);for(let j=0;j<2;j++){C.push(c.r,c.g,c.b);Nn.push(cx*.3,.9,cz*.3)}if(i)I.push(k+i*2-2,k+i*2-1,k+i*2,k+i*2-1,k+i*2+1,k+i*2)});
  if(pl){const k2=B.length/3,H0=h+.05,x=cx*(.06+l*.7),z=cz*(.06+l*.7);[[0,.01],[.2,.075],[.45,.06],[.7,.01]].forEach(([y,w2],i)=>{B.push(x-Math.sin(a)*w2+cx*y*.35,H0+y*.75,z+Math.cos(a)*w2+cz*y*.35,x+Math.sin(a)*w2+cx*y*.35,H0+y*.75,z-Math.cos(a)*w2+cz*y*.35);const c=new T.Color().set(['#c9b48c','#e9dcc4','#f3ead8','#fbf5ea'][i]);for(let j=0;j<2;j++){C.push(c.r,c.g,c.b);Nn.push(0,1,0)}if(i)I.push(k2+i*2-2,k2+i*2-1,k2+i*2,k2+i*2-1,k2+i*2+1,k2+i*2)})}}
 const sg=new T.BufferGeometry();sg.setAttribute('position',new T.Float32BufferAttribute(B,3));sg.setAttribute('normal',new T.Float32BufferAttribute(Nn,3));sg.setAttribute('color',new T.Float32BufferAttribute(C,3));sg.setIndex(I);const sm_=toon({side:T.DoubleSide},{wind:.5,w0:.3,key:'silver',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 const it=[];for(const[x,z,r]of HIDE)for(let i=0;i<r*r*1.15;i++){const a=R()*6.28,d=Math.sqrt(R())*r,X=x+Math.cos(a)*d,Z=z+Math.sin(a)*d;if(water(X,Z)>H(X,Z)-.1)continue;it.push({x:X,z:Z,y:H(X,Z)-.05,r:R()*6.28,s:.8+R()*.4})}iset(it,[{to:q.low*1.6,geos:[[sg,sm_]]}]);
}
export const inHide=(x,z)=>HIDE.some(h=>(h[0]-x)**2+(h[1]-z)**2<h[2]*h[2]);
// ---- 聚落與器物
export const props=[],spots={camps:[],lights:[]};
export function put(n,x,z,rot=0,o={}){const m=new T.Mesh(env[n].g,mats.prop);const y=o.y??H(x,z);m.position.set(x,y+(o.dy||0),z);m.rotation.y=rot;m.scale.setScalar(o.s||1);m.castShadow=true;m.receiveShadow=true;m.matrixAutoUpdate=false;m.updateMatrix();scene.add(m);props.push({m,x,z,far:o.far||260});if(!['bridge','weir','boat','dock','banana','fence'].some(k=>n.startsWith(k)))clearGrass(x,z,o.b?Math.max(o.b[0],o.b[1])*.62+.6:n==='camp'?3.2:1.8);if(o.b)box(x+(o.bo||0)*Math.sin(rot),z+(o.bo||0)*Math.cos(rot),o.b[0],o.b[1],rot,y+(o.bh||6));if(o.r)circle(x,z,o.r,o.rh||4);return m}
const Lm=(x,y,z)=>spots.lights.push([x,y,z]);
export function buildProps(){
 const PI=Math.PI,s=WORLD.sites;const house=(n,x,z,r)=>{put(n,x,z,r,{b:n==='shop'?[8.2,4.8]:n==='house_tile'?[7.9,5.1]:[6.7,4.7],far:420});Lm(x+Math.sin(r)*3,H(x,z)+1.7,z+Math.cos(r)*3)};
 // 渡口
 const dockAt=(x,z,r)=>{put('dock',x,z,r,{y:1.45,far:380});deck(x+Math.sin(r)*3.7,z+Math.cos(r)*3.7,2.3,8.2,r,()=>2.12);Lm(x+Math.sin(r)*6.9+Math.cos(r)*1.35,3.7,z+Math.cos(r)*6.9-Math.sin(r)*1.35)};
 dockAt(-14,-55.5,PI);dockAt(-34,-115,0);spots.boat=put('boat',-10.6,-68.5,.25,{y:.1,far:400});put('boat',-37.6,-103.5,-.3,{y:.1,far:400});put('boat',-128,-116,1.9,{y:.1,far:400});
 put('sign',-20.5,-46,.4,{r:.2});put('pavilion',-3,-46,-2.6,{b:null,far:400});put('shrine',-32,-42,.6,{b:[1.7,1.5],bh:2});
 // 炮仔林市集
 for(const[n,x,z,r]of[['stall_a',-58,-24,.5],['stall_b',-50.5,-27,0],['stall_a',-43,-24.5,-.4],['stall_b',-61,-15.5,1.2]])put(n,x,z,r,{b:[2.8,1.8],bh:2.5});
 house('house_thatch',-68,-20,1.35);put('hay',-70,-8,0,{r:1.2});put('banyan_trunk',-42,-9,0,{r:1.4,far:500});const bl=new T.Mesh(env.banyan_leaf.g,mats.leaf);bl.position.set(-42,H(-42,-9),-9);bl.castShadow=true;scene.add(bl);Lm(-50,H(-50,-25)+1.9,-25);
 // 木柵庄
 const v=[-92,-182];house('house_tile',-96,-206,.1);house('house_thatch',-120,-194,1.0);house('house_thatch',-68,-204,-.5);house('shop',-60,-180,-PI/2);house('house_thatch',-124,-172,1.5);house('house_tile',-88,-160,PI);
 put('tower',-116,-152,.6,{b:[2.6,2.6],bh:9,far:500});put('hay',-134,-184,0,{r:1.2});put('stall_b',-76,-190,-.9,{b:[2.8,1.8],bh:2.5});put('tray',-104,-186,.3,{b:[3.6,1.5],bh:1});put('shrine',-110,-212,.5,{b:[1.7,1.5],bh:2});
 const st=[];for(let a=-36;a<176;a+=6.05){if(Math.abs(a-45)<5.2)continue;const t=a*PI/180,x=v[0]+Math.cos(t)*42.5,z=v[1]+Math.sin(t)*42.5;st.push([x,z,-t+PI/2])}
 const im=new T.InstancedMesh(env.stake.g,mats.prop,st.length),m4=new T.Matrix4(),q=new T.Quaternion();st.forEach(([x,z,r],i)=>{q.setFromAxisAngle(V3(0,1,0),r);m4.compose(V3(x,H(x,z)-.1,z),q,V3(1,1,1));im.setMatrixAt(i,m4);box(x,z,4.5,.5,r,H(x,z)+2.4)});im.castShadow=im.receiveShadow=true;im.frustumCulled=false;scene.add(im);
 const gx=v[0]+Math.cos(PI/4)*42.5,gz=v[1]+Math.sin(PI/4)*42.5;put('gate',gx,gz,PI/4,{far:500});for(const k of[-1,1])circle(gx+Math.cos(PI/4)*2*k,gz-Math.sin(PI/4)*2*k,.35);Lm(gx,H(gx,gz)+3,gz);plaque('木柵',gx,H(gx,gz)+3.15,gz,PI/4,1.62,.46,.135);plaque('頂店',-60,H(-60,-180)+2.25,-180,-PI/2,1.66,.4,4.5);
 // 下崙尾、圳頭
 house('house_thatch',-262,-190,.2);house('house_thatch',-278,-176,1.3);put('hay',-246,-194,0,{r:1.2});put('hay',-243,-190,1,{r:1.1,s:.8});put('tray',-256,-179,.2,{b:[3.6,1.5],bh:1});put('shrine',-236,-168,-.8,{b:[1.7,1.5],bh:2});
 const wr=-2.05;put('weir',-326,-21,PI/2-.25,{y:.0,far:400});put('weir',-327,-39,PI/2-.0,{y:0,far:400});put('sluice',-317,-52,.3,{dy:-.1,b:[2.9,.7],bh:3});
 // 番仔公館
 {const x=170,z=39,r=0,y=H(x,52);put('manor',x,z-2,r,{y,b:[8.9,4.9],far:460});box(x-5.6,z+2.6,3.9,6.6,0,y+6);box(x+5.6,z+2.6,3.9,6.6,0,y+6);box(x-3.4,z+6.6,2.4,.4,0,y+1.3);box(x+3.4,z+6.6,2.4,.4,0,y+1.3);Lm(x-1.3,y+2.4,z+.7);Lm(x+1.3,y+2.4,z+.7)}
 // 指南宮
 {const x=259.5,z=40,r=-PI/2,y=H(x,z);put('temple',x,z,r,{far:700});box(x+.7,z,7.3,4.2,r,y+7);deck(x,z,9.4,7,r,()=>y+.45);deck(x-4.2,z,3.4,1.6,r,()=>y+.25);circle(x-5.6,z,.65,1.2);for(const k of[-3.3,-1.35,1.35,3.3])circle(x-2.6,z+k,.16);Lm(x-2.8,y+2.5,z-2.3);Lm(x-2.8,y+2.5,z+2.3);plaque('指南宮',x,y+2.6,z,r,2.24,.47,2.83);spots.incense=[x-5.6,y+1.2,z];house('house_thatch',263,55,-2.4);put('pavilion',246,32,.9,{far:400})}
 // 樟湖
 house('house_thatch',-117,211,.5);house('house_tile',-120,226,1.1);put('vat',-92,236,.2,{b:[4,3.6],bh:1});put('dyecloth',-84,226,.9,{b:[5.6,.5],bh:3});put('dyecloth',-82,232,.7,{b:[5.6,.5],bh:3});put('tray',-116,238,.5,{b:[3.6,1.5],bh:1});put('tray',-111,241,.5,{b:[3.6,1.5],bh:1});put('still',-106,246,2.9,{b:[3.2,1.9],bh:2});put('hay',-128,218,0,{r:1.2});
 // 茶亭、草湳、頭廷溪
 put('pavilion',-55,113,-1.4,{far:400});house('house_thatch',30,376,.8);put('hay',46,382,0,{r:1.2});put('tray',34,366,.3,{b:[3.6,1.5],bh:1});house('house_thatch',306,-268,-.6);put('hay',314,-258,0,{r:1.2});put('shrine',330,96,-1.2,{b:[1.7,1.5],bh:2});
 // 貓空壺穴
 for(const[i,p]of WORLD.creek.entries())if(Math.abs(WORLD.creek[Math.max(0,i-2)][2]-WORLD.creek[Math.min(WORLD.creek.length-1,i+2)][2])<1.0&&p[1]>205&&p[1]<300&&Math.floor(p[1])%7<2){const k=Math.floor(p[1])%2,sd=Math.floor(p[1]/7)%2?1:-1,x=p[0]+sd*(p[3]*1.02),z=p[1];put('pothole'+k,x,z,p[1]*1.3,{y:p[2]-.30,s:.85+(p[1]%3)*.16,far:180});deck(x,z,3.4,2.8,0,()=>p[2]+.03)}
 // 籬笆與香蕉
 for(const[x,z,r]of[[-74,-14,1.35],[-73.3,-17,1.35],[-256,-196,.2],[-270,-196,.2],[24,380,.8],[300,-262,-.6]])put('fence',x,z,r,{b:[3,.2],bh:1.2});
 for(const[x,z]of[[-74,-24],[-73,-27],[-126,-200],[-62,-210],[-284,-172],[-268,-196],[-126,232],[24,370],[186,48],[312,-270],[-128,-168]])put('banana',x,z,x*1.7,{r:.25,s:1.2});
 // 橋：山路跨越溪澗之處
 const cr=[];for(const k in WORLD.paths){const p=WORLD.paths[k];for(const[c,w0]of[[WORLD.creek,1],[WORLD.rill,.62]]){let best=null;for(let i=1;i<p.length-1;i++){const[d,j]=P2(c,p[i][0],p[i][1]);if(d<c[j][3]*1.05&&(!best||d<best.d))best={d,i,j};else if(best&&d>c[j][3]*2){cr.push([p,best,c,w0]);best=null}}if(best)cr.push([p,best,c,w0])}}
 const done=[];for(const[p,b,c,w0]of cr){const[x,z]=p[b.i];if(done.some(q=>Math.hypot(q[0]-x,q[1]-z)<14))continue;done.push([x,z]);const a=p[Math.min(b.i+2,p.length-1)],e=p[Math.max(b.i-2,0)],r=Math.atan2(a[0]-e[0],a[1]-e[1]),sc=Math.max(.75,c[b.j][3]/3.7),L=5.5*sc,y0=(H(x+Math.sin(r)*L,z+Math.cos(r)*L)+H(x-Math.sin(r)*L,z-Math.cos(r)*L))/2-.98*sc;put('bridge',x,z,r,{y:y0,s:sc,far:340});deck(x,z,2.1*sc,11.4*sc,r,(lx,lz)=>y0+sc*(1.0+.5*Math.cos(clamp(lz/sc/11,-.5,.5)*PI)))}
 // 營火：休息點
 for(const[x,z]of[[-8,-40],[-84,-176],[-102,232],[243,44],[42,366],[-252,-172],[160,64]]){put('camp',x,z,0,{r:.55,rh:.5});spots.camps.push([x,H(x,z),z])}
 for(const t of STELES)put('stele',t.x,t.z,t.x>200||t.z>0?-.6:.5,{b:[1,.6],bh:1.8});put('stele',MEADOW.x,MEADOW.z,.4,{b:[1,.6],bh:1.8,s:.8});
}
// 匾額
export function plaque(txt,x,y,z,rot,w,h,off){const c=document.createElement('canvas');c.width=512;c.height=Math.round(512*h/w);const g=c.getContext('2d');g.fillStyle='#d9c28e';g.fillRect(0,0,512,c.height);g.fillStyle='#2a211a';g.font=`900 ${Math.round(c.height*.74)}px "Noto Serif TC","Songti TC",serif`;g.textAlign='center';g.textBaseline='middle';const n=txt.length;[...txt].reverse().forEach((t,i)=>g.fillText(t,512*(i+.5)/n*.86+36,c.height*.53));const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;const m=new T.Mesh(new T.PlaneGeometry(w,h),toon({vertexColors:false,map:t},{key:'plq'}));m.position.set(x+Math.sin(rot)*off,y,z+Math.cos(rot)*off);m.rotation.y=rot;scene.add(m)}
export function cullProps(p){for(const o of props)o.m.visible=Math.hypot(o.x-p.x,o.z-p.z)<o.far}
export function finishProps(){flushMask()}
export {dome};
