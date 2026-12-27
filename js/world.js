// 世界：地形、溪流、天空、草木、聚落、碰撞
import {T,WORLD,PATHS,V3,clamp,lerp,sm,rng,N,S,HT,H,nrm,U,tex,HGLSL,FOG,patch,toon,mats,env} from './core.js';
import {STELES,MEADOW} from './data.js';
import {F,site} from './layout.js';
export const scene=new T.Scene();
export const POND={x:WORLD.pond[0],z:WORLD.pond[1],rx:WORLD.pond[2],rz:WORLD.pond[3],y:WORLD.pond[4]};
const P2=(a,x,z)=>{let b=1e9,k=0;for(let i=0;i<a.length;i++){const d=(a[i][0]-x)**2+(a[i][1]-z)**2;if(d<b){b=d;k=i}}return[Math.sqrt(b),k]};
let mcv;export function clearGrass(x,z,r){if(!mcv){mcv=document.createElement('canvas');mcv.width=mcv.height=512;mcv.getContext('2d').drawImage(tex.mask.image,0,0)}const g=mcv.getContext('2d'),X=(x/S+.5)*512,Y=(z/S+.5)*512,q=r/S*512+1,a=g.createRadialGradient(X,Y,0,X,Y,q);a.addColorStop(0,'#00f');a.addColorStop(.6,'#00f');a.addColorStop(1,'#fff');g.globalCompositeOperation='multiply';g.fillStyle=a;g.fillRect(X-q,Y-q,q*2,q*2)}
const flushMask=()=>{if(mcv){tex.mask.image=mcv;tex.mask.needsUpdate=true}};
export const riverDist=(x,z)=>P2(WORLD.main,x,z)[0],creekDist=(x,z)=>Math.min(P2(WORLD.creek,x,z)[0],P2(WORLD.rill,x,z)[0]);
export function water(x,z){let[d,k]=P2(WORLD.main,x,z);if(d<WORLD.main[k][3]*1.9)return 0;[d,k]=P2(WORLD.creek,x,z);if(d<WORLD.creek[k][3]*1.5)return WORLD.creek[k][2];[d,k]=P2(WORLD.rill,x,z);if(d<WORLD.rill[k][3]*1.5)return WORLD.rill[k][2];if(((x-POND.x)/POND.rx)**2+((z-POND.z)/POND.rz)**2<1)return POND.y;return -99}
export const mask=(()=>{let d;return(x,z)=>{if(!d){const c=document.createElement('canvas');c.width=c.height=512;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(tex.mask.image,0,0);d=g.getImageData(0,0,512,512).data}const i=clamp((x/S+.5)*512|0,0,511),j=clamp((z/S+.5)*512|0,0,511),p=(j*512+i)*4;return[d[p]/255,d[p+1]/255,d[p+2]/255]}})();
// ---- 碰撞與可站平台
const pg=new Map();for(const p of PATHS)for(const s of p.s){const k=(s[0]>>3)*1000+(s[1]>>3);(pg.get(k)||pg.set(k,[]).get(k)).push(s)}
export const pathDist=(x,z)=>{let d=99;for(let i=-1;i<2;i++)for(let j=-1;j<2;j++)for(const s of pg.get(((x>>3)+i)*1000+(z>>3)+j)||[])d=Math.min(d,Math.hypot(s[0]-x,s[1]-z));return d};
const cell=8,grid=new Map();const key=(x,z)=>(Math.floor(x/cell)+200)*1000+Math.floor(z/cell)+200;
function addC(c,r){for(let i=Math.floor((c.x-r)/cell);i<=Math.floor((c.x+r)/cell);i++)for(let j=Math.floor((c.z-r)/cell);j<=Math.floor((c.z+r)/cell);j++){const k=(i+200)*1000+j+200;(grid.get(k)||grid.set(k,[]).get(k)).push(c)}}
export const circle=(x,z,r,h=99)=>addC({x,z,r,h:H(x,z)+h},r+1);
export const box=(x,z,w,d,rot,h=99)=>addC({x,z,w:w/2,d:d/2,c:Math.cos(rot),s:Math.sin(rot),h},Math.hypot(w,d)/2+1);
export function collide(p,r){for(const c of grid.get(key(p.x,p.z))||[]){if(p.y>c.h)continue;const dx=p.x-c.x,dz=p.z-c.z;if(c.r){const d=Math.hypot(dx,dz),m=c.r+r;if(d<m&&d>1e-4){p.x=c.x+dx/d*m;p.z=c.z+dz/d*m}}else{const lx=dx*c.c-dz*c.s,lz=dx*c.s+dz*c.c,ex=c.w+r,ez=c.d+r;if(Math.abs(lx)<ex&&Math.abs(lz)<ez){let nx=lx,nz=lz;if(ex-Math.abs(lx)<ez-Math.abs(lz))nx=Math.sign(lx)*ex;else nz=Math.sign(lz)*ez;p.x=c.x+nx*c.c+nz*c.s;p.z=c.z-nx*c.s+nz*c.c}}}}
// 鏡頭用：射線上這一點是否在房屋、草垛等大型障礙裡
// 只有屋頂、四面通風的棚子：人走得進去，鏡頭不穿過屋頂
const CAN=[];export function roofed(x,y,z){for(const c of CAN){if(y<c.y0||y>c.y1)continue;const dx=x-c.x,dz=z-c.z;if(dx*dx+dz*dz<c.r2&&Math.abs(dx*c.c-dz*c.s)<c.w&&Math.abs(dx*c.s+dz*c.c)<c.d)return true}return false}
export function blocked(x,y,z){for(const c of grid.get(key(x,z))||[]){if(y>c.h||c.h-H(x,z)<1.9)continue;const dx=x-c.x,dz=z-c.z;if(c.r){if(c.r>=.8&&dx*dx+dz*dz<(c.r+.25)**2)return true}else if(c.w>.6&&c.d>.45){const lx=dx*c.c-dz*c.s,lz=dx*c.s+dz*c.c;if(Math.abs(lx)<c.w+.3&&Math.abs(lz)<c.d+.3)return true}}return false}
const loc=(x,z,r)=>(lx,lz)=>[x+lx*Math.cos(r)+lz*Math.sin(r),z-lx*Math.sin(r)+lz*Math.cos(r)];
const decks=[];const deck=(x,z,w,d,rot,f)=>decks.push({x,z,w:w/2,d:d/2,c:Math.cos(rot),s:Math.sin(rot),f});
export function ground(x,z,y=1e9){let g=H(x,z);for(const k of decks){const dx=x-k.x,dz=z-k.z;if(dx*dx+dz*dz>200)continue;const lx=dx*k.c-dz*k.s,lz=dx*k.s+dz*k.c;if(Math.abs(lx)<k.w&&Math.abs(lz)<k.d){const h=k.f(lx,lz);if(h>g&&y>h-.75)g=h}}return g}
// ---- 地形
const LOD=[];
export function buildTerrain(q){
 // 近地細節只在七十公尺內取樣；高畫質多疊一層旋轉過的，打散重複感
 const DET=q.shadow?`   if(d<70.){vec2 u=w*.25+(a.rg-.5)*.6;vec3 t1=texture2D(uDet,u).rgb;float gd=(t1.r-.5)*.9,sd=t1.g-.5;${q.shadow>1024?'{vec2 u2=mat2(.8,.6,-.6,.8)*w*.107;vec3 t2=texture2D(uDet,u2).rgb;gd+=(t2.r-.5)*.7;sd+=(t2.g-.5)*.5;}':'gd*=1.35;'}float gg=smoothstep(-.02,.055,diffuseColor.g-diffuseColor.r);diffuseColor.rgb*=1.+mix(sd,gd,gg)*.85*smoothstep(70.,14.,d);}`:'';
 const mat=toon({vertexColors:false,map:tex.color},{key:'terrain',fpars:'uniform sampler2D uNrm,uMask,uDet;uniform vec3 uTop,uHor;uniform float uLit;float vPd;vec3 wn0;',uniforms:{uNrm:{value:tex.n},uDet:{value:tex.det},uTop:SKY.uTop,uHor:SKY.uHor,uLit:SKY.uLit},frag:f=>f.replace('#include <normal_fragment_begin>',`vec3 wn=wn0;vec2 wxz=vRel.xz+cameraPosition.xz;float near=exp(-length(vRel)*.02);
   vec2 dn=texture2D(uNoise,wxz*.16).rg-texture2D(uNoise,wxz*.16+vec2(.02,.013)).rg;wn=normalize(wn+vec3(dn.x,0.,dn.y)*2.2*near);
   vec3 normal=normalize((viewMatrix*vec4(wn,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`)
  .replace('#include <map_fragment>',`#include <map_fragment>
   {wn0=texture2D(uNrm,vMapUv).xyz*2.-1.;vec2 w=vRel.xz+cameraPosition.xz;float d=length(vRel);vec4 a=texture2D(uNoise,w*.045),b=texture2D(uNoise,w*.31),c=texture2D(uNoise,vec2(w.x*.9+w.y*.35,w.y*1.6)*.5);
   vec3 mk=texture2D(uMask,vMapUv).rgb;float g=mk.r;vPd=smoothstep(.40,.62,mk.g+(b.g-.5)*.25);diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.25,.24,.15),vec3(.36,.47,.17)*(.8+.4*b.g),smoothstep(12.,40.,d)*.85),vPd*.9);diffuseColor.rgb*=1.-.34*mk.b*smoothstep(18.,110.,d);float k=.86+.28*mix(b.g,a.g,smoothstep(10.,120.,d));diffuseColor.rgb*=k;
   diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.17,1.10,.90),smoothstep(.5,.68,a.r)*g*.8);
   diffuseColor.rgb*=1.+(c.b-.5)*.34*exp(-d*.03);
${DET}
   {float st=1.-(wn0.y),rk=smoothstep(.235,.37,st+(b.g-.5)*.16+(a.g-.5)*.10);${q.shadow?`
    // 岩層傾向東南：同一組層面切過不同方向的崖壁，看起來就有平有斜
    float sy=vWY*1.02+.36*(w.x+w.y)+(a.r-.5)*2.6+(b.r-.5)*.30;vec2 rx=vec2(w.y+w.x*.25,sy)*.15,rz=vec2(w.x-w.y*.25,sy)*.15,dx1=dFdx(rx),dy1=dFdy(rx),dx2=dFdx(rz),dy2=dFdy(rz);
    if(rk>.004){float kx=smoothstep(.40,.60,abs(wn0.x)/(abs(wn0.x)+abs(wn0.z)+1e-4));vec2 r=mix(textureGrad(uDet,rz,dx2,dy2).ba,textureGrad(uDet,rx,dx1,dy1).ba,kx);
     r.y=max(r.y,smoothstep(.50,.62,c.b*.55+a.g*.45));vec3 rc=mix(vec3(.31,.31,.285),mix(vec3(.50,.44,.325),vec3(.60,.53,.40),a.r),smoothstep(.25,.75,r.y));rc*=.40+1.18*r.x;rc*=.88+.24*b.g;rc=mix(rc,vec3(.30,.29,.25),smoothstep(.50,.66,c.g*.5+a.b*.5)*.35);
     float mo=smoothstep(.50,.66,a.g*.62+b.r*.38);rc=mix(rc,diffuseColor.rgb*(.72+.5*r.x),mo*.62);diffuseColor.rgb=mix(diffuseColor.rgb,rc,rk*.94);}`:`if(rk>.004){float wy=vWY+a.r*1.3+b.g*.22,ly=textureLod(uNoise,vec2(wy*.035,.37),0.).g*.62+textureLod(uNoise,vec2(wy*.17,w.x*.004),0.).b*.38;vec3 rc=mix(vec3(.36,.325,.24),vec3(.53,.485,.375),smoothstep(.34,.64,ly));rc*=.86+.28*b.g;rc=mix(rc,diffuseColor.rgb,smoothstep(.55,.72,a.g)*.45);diffuseColor.rgb=mix(diffuseColor.rgb,rc,rk*.85);}`}}}`)
  .replace('#include <opaque_fragment>',`if(vPd>.01){vec3 dr=normalize(vRel);vec2 w=vRel.xz+cameraPosition.xz;vec2 rp=(texture2D(uNoise,w*.22+uTime*.012).gb-.5)*.10;vec3 r=reflect(dr,normalize(vec3(rp.x,1.,rp.y)));float fr=.10+.80*pow(1.-max(-dr.y,0.),3.);outgoingLight=mix(outgoingLight,mix(uHor,uTop,smoothstep(0.,.55,r.y)),fr*vPd*mix(1.,.16,smoothstep(10.,42.,length(vRel))));}
   #include <opaque_fragment>`)});
 const C=8,Q=(N-1)/C,step=S/(N-1);const idx=[1,2,4].map(s=>{const n=Q/s,I=[],w=n+1;for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*w+i;I.push(a,a+w,a+1,a+1,a+w,a+w+1)}
   // 裙邊
   const base=w*w,edge=[];for(let i=0;i<n;i++)edge.push([i,i+1]);for(let i=0;i<n;i++)edge.push([i*w+n,(i+1)*w+n]);for(let i=n;i>0;i--)edge.push([n*w+i,n*w+i-1]);for(let i=n;i>0;i--)edge.push([i*w,(i-1)*w]);edge.forEach(([a,b],k)=>{const p=base+k*2;I.push(a,b,p,b,p+1,p)});return{I,edge,n,w}});
 for(let cj=0;cj<C;cj++)for(let ci=0;ci<C;ci++){const L=new T.LOD(),x0=-S/2+ci*Q*step,z0=-S/2+cj*Q*step,cx=x0+Q*step/2,cz=z0+Q*step/2;
  [1,2,4].forEach((s,l)=>{const{I,edge,n,w}=idx[l],nv=w*w+edge.length*2,p=new Float32Array(nv*3),nn=new Float32Array(nv*3),uv=new Float32Array(nv*2);const put=(k,i,j,dy)=>{const gi=ci*Q+i*s,gj=cj*Q+j*s,X=-S/2+gi*step,Z=-S/2+gj*step;p.set([X-cx,HT[gj*N+gi]-dy,Z-cz],k*3);nn.set([0,1,0],k*3);uv.set([X/S+.5,Z/S+.5],k*2)};
   for(let j=0;j<w;j++)for(let i=0;i<w;i++)put(j*w+i,i,j,0);edge.forEach(([a,b],k)=>{put(w*w+k*2,a%w,a/w|0,3+l*2);put(w*w+k*2+1,b%w,b/w|0,3+l*2)});
   const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('normal',new T.BufferAttribute(nn,3));g.setAttribute('uv',new T.BufferAttribute(uv,2));g.setIndex(I);const m=new T.Mesh(g,mat);m.receiveShadow=true;L.addLevel(m,[0,q.lod1,q.lod1*2.4][l])});
  L.position.set(cx,0,cz);scene.add(L);LOD.push(L)}
 // 地圖外十五公里內的真實山稜：二格山、筆架、南港山系；西北是臺北盆地
 const ns=(x,z)=>{const g=tex.noise.image,u=((x*.00042%1)+1)%1*255|0,v=((z*.00042%1)+1)%1*255|0;return g.data[(v*256+u)*4]/255};const{ring,seg,h:fh}=WORLD.far,pos=[],col=[],ix=[];
 for(let j=0;j<=ring;j++)for(let i=0;i<=seg;i++){const t=i/seg*4,sd=Math.min(3,t|0),f=(t-sd)*2-1;let[ex,ez]=[[f,-1],[1,f],[-f,1],[-1,-f]][sd];if(i===seg){ex=-1;ez=-1}const k=j/ring,r=450+Math.pow(k,1.75)*2300,cr=Math.hypot(ex,ez),q=450+(r-450)/((1-k)+cr*k),x=ex*q,z=ez*q,y=fh[j*(seg+1)+i];pos.push(x,j?y-.25:y,z);const lo=1-sm(3,14,y),c=new T.Color().setHSL(.255+ns(x*3,z*3)*.05-lo*.05,.27+lo*.05,.25+ns(x*5,z*4)*.10+lo*.10);col.push(c.r,c.g,c.b)}
 for(let j=0;j<ring;j++)for(let i=0;i<seg;i++){const a=j*(seg+1)+i,b=a+seg+1;ix.push(a,a+1,b,a+1,b+1,b)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(col,3));g.setIndex(ix);g.computeVertexNormals();const m=new T.Mesh(g,toon({side:T.DoubleSide},{brush:1,key:'far'}));m.frustumCulled=false;scene.add(m);
}
// ---- 溪水
export function buildWater(q){
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:true,depthFunc:T.LessDepth,uniforms:{...U,uTop:SKY.uTop,uHor:SKY.uHor,uLit:SKY.uLit},vertexShader:`attribute vec3 flow;varying vec3 vRel,vW,vF;varying float vWY;void main(){vec4 m=viewMatrix*vec4(position,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=position.y;vW=position;vF=flow;gl_Position=projectionMatrix*m;}`,
 fragmentShader:`precision highp float;varying vec3 vRel,vW,vF;varying float vWY;uniform float uTime;uniform sampler2D uNoise;uniform vec3 uTop,uHor;uniform float uLit;${HGLSL}${FOG}
 // 沿著流向把雜訊拉成絲：相位交錯的兩層往下游推，彎道與匯流處都不會斷紋
 vec3 swirl(vec2 p,vec2 f){vec2 g=f*2.6;float a=(texture2D(uNoise,p*.040).g+texture2D(uNoise,(p+g*2.)*.040).g+texture2D(uNoise,(p-g*2.)*.040).g)*.333,b=(texture2D(uNoise,p*.105+.37).g+texture2D(uNoise,(p+g)*.105+.37).g)*.5,c=texture2D(uNoise,p*.24).b;return vec3((a-.5)*1.5+.5,(b-.5)*1.25+.5,c);}
 void main(){float d=length(vRel);vec3 dir=vRel/d;float dep=vWY-hAt(vW.xz);if(dep<-.02)discard;
  float sp=vF.z;vec2 fd=vF.xy;float t0=fract(uTime*.16),t1=fract(uTime*.16+.5),k0=1.-abs(1.-2.*t0);vec2 wv=fd*sp*7.;vec3 s0=swirl(vW.xz-wv*(t0-.5),fd),s1=swirl(vW.xz-wv*(t1-.5)+vec2(37.,91.),fd);vec3 s=mix(s1,s0,k0);float a=s.x,b=s.y,c=s.z;
  float w=a*.55+b*.45;float amp=mix(1.,.30,smoothstep(8.,70.,d))*(.55+.45*min(sp-1.,1.5));vec3 n=normalize(vec3((a-b)*.30*amp,1.,(b-c)*.26*amp));
  if(uRain>.02&&d<48.){vec2 g=vW.xz*1.35,id=floor(g);vec4 rn=textureLod(uNoise,(id+.5)/256.,0.);vec2 o=fract(g)-.5-(fract(rn.xy*37.)-.5)*.5;float ph=fract(uTime*.95+fract(rn.z*53.)),l=length(o),w_=sin((l-ph*.42)*58.)*smoothstep(.10,.0,abs(l-ph*.42))*(1.-ph)*step(fract(rn.w*71.),uRain*.85);n=normalize(n+vec3(o.x,0.,o.y)/max(l,.03)*w_*.55*smoothstep(48.,20.,d));}
  float fr=pow(1.-max(dot(-dir,n),0.),3.2);vec3 r=reflect(dir,n);vec3 sky=mix(uHor,uTop,smoothstep(0.,.62,max(r.y,0.)));sky=mix(sky,vec3(dot(sky,vec3(.3,.59,.11))),.22);
  ${q.shadow?`if(d<230.){float rl=max(length(r.xz),1e-3);vec2 rx=r.xz/rl;float ry=r.y/rl,oc=0.;for(int i=0;i<${q.shadow>1024?3:2};i++){float L=i==0?${q.shadow>1024?'9.:i==1?24.:58.':'14.:44.'};vec2 q=vW.xz+rx*L+(vec2(b,c)-.5)*(3.+L*.12);float h=texelFetch(uHt,ivec2(clamp((q/${S.toFixed(1)}+.5)*${(N-1).toFixed(1)}+.5,0.,${(N-1).toFixed(1)})),0).r-vWY;h+=smoothstep(.5,1.4,h)*(1.2+5.5*smoothstep(.42,.66,textureLod(uNoise,q*.013,0.).g))*(.6+.8*c);oc=max(oc,smoothstep(-1.1-L*.075,.9+L*.075,h-ry*L+(c-.5)*L*.10));}sky=mix(sky,mix(vec3(.15,.22,.12),vec3(.24,.31,.19),b)*uLit,oc*.74*smoothstep(230.,170.,d));}`:''}
  vec3 shal=vec3(.43,.57,.46),deep=vec3(.13,.33,.32);vec3 col=mix(shal,deep,smoothstep(.1,1.9,dep))*uLit;
  col+=smoothstep(.52,.62,w)*.035*uLit;col-=smoothstep(.50,.40,w)*.022*uLit;
  col=mix(col,sky,clamp(fr*.80+.08,0.,.84));
  float gl=pow(max(dot(r,uSun),0.),200.)*smoothstep(.49,.68,c)*1.25;col+=vec3(1.,.93,.75)*gl*1.3*(1.-uNight*.7);
  float ed=1.-smoothstep(.0,.30+.16*sin(uTime*.9+vW.x*.4+vW.z*.3),dep);float fo=max(ed*smoothstep(.38,.56,c*.6+b*.5),smoothstep(1.5,3.6,sp)*smoothstep(.56,.66,b*.6+c*.4));
  col=mix(col,vec3(.95,.97,.93)*mix(.35,1.,uLit),clamp(fo,0.,1.)*.8*mix(1.,.25,smoothstep(50.,140.,d)));
  float al=smoothstep(-.02,.22,dep)*mix(.66,.94,smoothstep(.1,1.5,dep));al=max(al,fo*.8);
  gl_FragColor=vec4(grade(aerial(col,vRel,vWY)),al);}`});
 const FL=[];for(const P of[WORLD.main,WORLD.creek,WORLD.rill])P.forEach((a,i)=>{const b=P[Math.min(i+1,P.length-1)],c=P[Math.max(i-1,0)],l=Math.hypot(b[0]-c[0],b[1]-c[1])||1;FL.push([a[0],a[1],(b[0]-c[0])/l,(b[1]-c[1])/l,a[3]*a[3]])});
 const fl=(x,z)=>{let X=0,Z=0,s=1e-9;for(const q of FL){const d=(q[0]-x)**2+(q[1]-z)**2;if(d<1600){const w=q[4]/(d+9)**2;X+=q[2]*w;Z+=q[3]*w;s+=w}}return[X/s,Z/s]};
 const rib=(P,wide,lift,boil=0)=>{const p=[],f=[],ix=[],K=8;P.forEach((a,i)=>{const b=P[Math.min(i+1,P.length-1)],c=P[Math.max(i-1,0)];let tx=b[0]-c[0],tz=b[1]-c[1];const l=Math.hypot(tx,tz);tx/=l;tz/=l;const drop=Math.max((c[2]-b[2])/l,i<boil?.42-.10*i:0);for(let k=0;k<=K;k++){const o=(k/K*2-1)*a[3]*wide;const X=a[0]-tz*o,Z=a[1]+tx*o;p.push(X,a[2]+lift,Z);f.push(...fl(X,Z),1+clamp(drop*7,0,2.6))}if(i)for(let k=0;k<K;k++){const q=(i-1)*(K+1)+k;ix.push(q,q+1,q+K+1,q+1,q+K+2,q+K+1)}});const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('flow',new T.Float32BufferAttribute(f,3));g.setIndex(ix);const m=new T.Mesh(g,mat);m.renderOrder=2;mat.side=T.DoubleSide;scene.add(m)};
 {const[fx,fz,lip,pool,,,fw,fj]=WORLD.fall,C=WORLD.creek;rib(WORLD.main,1.9,0);rib(C.slice(0,fj+1),1.42,0);rib([[fx,fz,pool,fw*1.45],...C.slice(fj+1)],1.42,0,4);rib(WORLD.rill,1.5,0);waterfall()}
 const p=[POND.x,POND.y,POND.z],f=[1,.3,.35],ix=[];for(let i=0;i<=48;i++){const a=i/48*Math.PI*2;p.push(POND.x+Math.cos(a)*POND.rx*1.12,POND.y,POND.z+Math.sin(a)*POND.rz*1.12);f.push(1,.3,.35);if(i)ix.push(0,i,i+1)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('flow',new T.Float32BufferAttribute(f,3));g.setIndex(ix);const m=new T.Mesh(g,mat);m.renderOrder=2;scene.add(m);
}
// 指南溪瀑布：砂岩岩階、落水、潭面水花
function waterfall(){const[x,z,lip,pool,tx,tz,hw]=WORLD.fall,r=Math.atan2(tx,tz),L=loc(x,z,r),h=lip-pool;
 const pf=[[-1.5,.015],[-.7,.012],[-.1,0],[.24,-.05],[.46,-.22],[.60,-.55],[.71,-1.0],[.80,-1.6],[.87,-h+.02],[1.02,-h-.12]],K=18,p=[],a=[],ix=[];let sl=0;pf.forEach(([d,y],i)=>{if(i)sl+=Math.hypot(d-pf[i-1][0],y-pf[i-1][1]);for(let k=0;k<=K;k++){const u=k/K*2-1,j=Math.sin(k*2.3)*.5+Math.sin(k*5.1+1)*.5,f=clamp((d+.1)/.5),[X,Z]=L(u*hw*(1.02-.05*f),d+f*(j*.13-u*u*.18));p.push(X,lip+y+(i<3?0:j*.02),Z);a.push(u*hw,sl,u);if(i&&k<K){const q=(i-1)*(K+1)+k;ix.push(q,q+K+1,q+1,q+1,q+K+1,q+K+2)}}});
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('st',new T.Float32BufferAttribute(a,3));g.setIndex(ix);
 const m=new T.Mesh(g,new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{...U,uLit:SKY.uLit,uHor:SKY.uHor},vertexShader:'attribute vec3 st;varying vec3 vRel,vS;varying float vWY;void main(){vec4 m=viewMatrix*vec4(position,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=position.y;vS=st;gl_Position=projectionMatrix*m;}',
  fragmentShader:`precision highp float;varying vec3 vRel,vS;varying float vWY;uniform float uTime;uniform sampler2D uNoise;uniform vec3 uHor;uniform float uLit;${FOG}
  void main(){float s=vS.y,f=smoothstep(1.1,1.9,s),v=mix(s*.10-uTime*.16,pow(max(s-1.2,0.),.62)*.30-uTime*.62,f);
   float a=texture2D(uNoise,vec2(vS.x*.19+.3,v*.36)).g,b=texture2D(uNoise,vec2(vS.x*.55+.1,v*.62)).b,c=texture2D(uNoise,vec2(vS.x*1.3,v*1.1)).g,t=a*.5+b*.32+c*.18;
   float strand=texture2D(uNoise,vec2(vS.x*.11+.71,.13)).r;float w=smoothstep(.40,.60,t+.10*f);
   vec3 col=mix(vec3(.27,.43,.38),vec3(.90,.95,.94),mix(w*.35,.30+.70*w,f));col=mix(col,uHor,.12);
   float al=mix(.80,mix(.30,.96,w)*smoothstep(.36,.47,strand+.16*t+.02),f);al*=smoothstep(1.,.86,abs(vS.z)+(b-.5)*.25)*smoothstep(0.,.55,s);
   if(al<.01)discard;gl_FragColor=vec4(grade(aerial(col*uLit,vRel,vWY)),al);}`}));m.renderOrder=3;scene.add(m);
 for(const[u,d]of[[-.7,1.1],[0,1.25],[.7,1.1]]){const[X,Z]=L(u*hw,d);spots.smoke.push([X,pool+.05,Z,2])}
 spots.fall=[x,z,r,lip,pool]}
// ---- 天空與時辰
export const SKY={uTop:{value:new T.Color()},uMid:{value:new T.Color()},uHor:{value:new T.Color()},uCloud:{value:new T.Color()},uCloudS:{value:new T.Color()},uLit:{value:1}};
let dome;export const sun=new T.DirectionalLight(0xffffff,2),hemi=new T.HemisphereLight(0xffffff,0x888866,1.5);
export function buildSky(q){
 dome=new T.Mesh(new T.SphereGeometry(1800,40,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{...U,...SKY},vertexShader:`varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);gl_Position.z=gl_Position.w*.999999;}`,
 fragmentShader:`precision highp float;varying vec3 d;uniform vec3 uTop,uMid,uHor,uCloud,uCloudS;uniform sampler2D uNoise;uniform float uTime;${FOG}
 float cl(vec2 p){return texture2D(uNoise,p).r*.62+texture2D(uNoise,p*2.7+.2).g*.27+texture2D(uNoise,p*7.1).b*.11;}
 void main(){vec3 v=normalize(d);float h=max(v.y,0.);vec3 c=mix(uHor,uMid,smoothstep(0.,.22,h));c=mix(c,uTop,smoothstep(.16,.75,h));
  float s=max(dot(v,uSun),0.);c+=mix(vec3(.28,.20,.10),vec3(.05,.07,.10),uNight)*pow(s,7.);
  float paint=(texture2D(uNoise,v.xz/(h+.35)*.9).b-.5)*.018;c+=paint;
  if(uNight>.02){vec2 g=v.xz/(1.+v.y)*70.;vec2 id=floor(g);float r=texture2D(uNoise,(id+.5)/256.).b*7.3+texture2D(uNoise,(id.yx+.5)/256.).a*13.7;r=fract(r*17.);float st=smoothstep(.16,.02,length(fract(g)-.5))*step(.93,r)*(.6+.4*sin(uTime*2.+r*90.));c+=st*uNight*(1.-uRain)*smoothstep(.03,.25,h)*vec3(.9,.95,1.);}
  float disc=smoothstep(mix(.99925,.9994,uNight),mix(.99955,.9996,uNight),s);
  // 水彩雲：兩層，邊緣留飛白
  vec2 p=v.xz/(h+.16);float m=smoothstep(.02,.16,h);
  float a=cl(p*vec2(.055,.085)+uTime*.0009),b=cl(p*vec2(.055,.085)+uTime*.0009+uSun.xz*.018);
  float e=smoothstep(.485-uRain*.22,.585-uRain*.12,a)*m;vec3 cc=mix(uCloud,uCloudS,smoothstep(.0,.10,b-a+.045)*.85+smoothstep(.6,.75,a)*.35);cc+=vec3(.16,.12,.05)*pow(s,5.)*(1.-uNight);
  c=mix(c,mix(c,vec3(1.,.97,.86),1.),disc*(1.-e*.9)*(1.-uRain));c=mix(c,cc,e*.88);
  float a2=cl(p*vec2(.085,.06)+vec2(uTime*.0016,.4));c=mix(c,uCloud,smoothstep(.54,.74,a2)*m*.16);
  // 地平線積雲
  float az=atan(v.z,v.x)/6.2832;float t=cl(vec2(az*2.,.13))*.24+cl(vec2(az*6.,.61))*.07;t+=(texture2D(uNoise,vec2(az*9.,h*3.)).g-.5)*.10;float bank=smoothstep(t,t-.10,h+.055);c=mix(c,mix(uCloud,uHor,.35+.4*smoothstep(.12,.0,h)),bank*.75);
  c=mix(c,mix(uFogA,uFogB,pow(s,5.)*.85),smoothstep(.10,-.02,v.y)*.85);
  gl_FragColor=vec4(grade(c),1.);}`}));dome.frustumCulled=false;dome.renderOrder=1.5; // 貼在最遠處、最後才畫：被山和樹擋住的天空不必算雲
 scene.add(dome);
 sun.castShadow=q.shadow>0;if(q.shadow){sun.shadow.mapSize.set(q.shadow,q.shadow);const c=sun.shadow.camera,r=q.shR;c.left=c.bottom=-r;c.right=c.top=r;c.near=1;c.far=260;sun.shadow.bias=-.0006;sun.shadow.normalBias=.04}scene.add(sun,sun.target,hemi);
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
export const env_={night:0,t:8,rain:0};const RG=[new T.Color(.50,.56,.60),new T.Color(.62,.66,.67),new T.Color(.40,.46,.52),new T.Color(.52,.58,.62),new T.Color(.64,.68,.69),new T.Color(.70,.73,.75),new T.Color(.46,.51,.56)],rc_=new T.Color();
export function setTime(t,cam,pp){t=(t+24)%24;env_.t=t;let i=0;while(K[i+1][0]<t)i++;const a=K[i],b=K[i+1],f=(t-a[0])/(b[0]-a[0]),C=(o,k)=>o.copy(a[k]).lerp(b[k],f);
 C(sun.color,1);sun.intensity=lerp(a[2],b[2],f);C(hemi.color,3);C(hemi.groundColor,4);hemi.intensity=1.55+.45*(t<12?1-sm(4.6,6,t):sm(18.3,19.6,t));C(U.uFogA.value,5);C(U.uFogB.value,6);C(SKY.uTop.value,7);C(SKY.uMid.value,8);C(SKY.uHor.value,9);C(SKY.uCloud.value,10);C(SKY.uCloudS.value,11);U.uMist.value=lerp(a[12],b[12],f);SKY.uLit.value=lerp(a[13],b[13],f);
 {const r=U.uRain.value=env_.rain,l=SKY.uLit.value;U.uFogD.value=.0016*(1+1.1*r);if(r>.001){sun.intensity*=1-.62*r;hemi.intensity*=1-.05*r;U.uMist.value+=.22*r;[U.uFogA,U.uFogB,SKY.uTop,SKY.uMid,SKY.uHor,SKY.uCloud,SKY.uCloudS].forEach((u,i)=>u.value.lerp(rc_.copy(RG[i]).multiplyScalar(l),r*.82));SKY.uLit.value*=1-.14*r}}
 env_.night=U.uNight.value=t<12?1-sm(4.6,6,t):sm(18.3,19.6,t);
 const day=t>5.2&&t<18.9,w=day?(t-5.2)/13.7:((t<12?t+24:t)-18.9)/10.3,e=Math.sin(w*Math.PI),az=lerp(-.25,Math.PI+.25,w);const s=U.uSun.value.set(Math.cos(az),.16+e*.95,-.42+(-.25*e)).normalize();if(s.z<0)s.z=-s.z*.0+(.42);s.normalize();
 sun.target.position.copy(pp);sun.position.copy(pp).addScaledVector(s,130);
}
// 陰影貼齊紋素避免閃爍
export function snapShadow(q){if(!q.shadow)return;const s=q.shR*2/q.shadow;for(const a of['x','z']){const d=Math.round(sun.target.position[a]/s)*s-sun.target.position[a];sun.target.position[a]+=d;sun.position[a]+=d}}
// ---- 草：貼著玩家循環的草場，頂點內取樣高度
export function buildGrass(q){
 const B=[],nr=[],ut=[],ix=[],R=rng(3),nb=q.blades;for(let b=0;b<nb;b++){const a=R()*6.28,r=R()*.17,x=Math.cos(a)*r,z=Math.sin(a)*r,h=.55+R()*.5,w=.021+R()*.013,fa=R()*6.28,dx=Math.cos(fa)*w,dz=Math.sin(fa)*w,lx=Math.cos(a)*(.10+R()*.18),lz=Math.sin(a)*(.10+R()*.18),k=B.length/3;B.push(x-dx,0,z-dz,x+dx,0,z+dz,x-dx*.72+lx*.35,h*.55,z-dz*.72+lz*.35,x+dx*.72+lx*.35,h*.55,z+dz*.72+lz*.35,x+lx,h,z+lz);ut.push(0,0,.55,.55,1);for(let i=0;i<5;i++)nr.push(0,1,0);ix.push(k,k+1,k+2,k+1,k+3,k+2,k+2,k+3,k+4)}
 const G=q.grassN,HX=q.grassR,g=new T.InstancedBufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(B,3));g.setAttribute('normal',new T.Float32BufferAttribute(nr,3));g.setAttribute('tip',new T.Float32BufferAttribute(ut,1));g.setIndex(ix);const o=new Float32Array(G*G*4);for(let i=0;i<G*G;i++)o.set([((i%G)+R()*.95)/G*2*HX,((i/G|0)+R()*.95)/G*2*HX,R(),R()],i*4);// 順序打散，吃力時只畫前半也不會缺一塊
 for(let i=G*G-1;i>0;i--){const j=R()*(i+1)|0;for(let k=0;k<4;k++){const t=o[i*4+k];o[i*4+k]=o[j*4+k];o[j*4+k]=t}}g.setAttribute('ofs',new T.InstancedBufferAttribute(o,4));g.instanceCount=G*G;
 const m=toon({vertexColors:false,side:T.DoubleSide},{key:'grass'+HX,vpars:`attribute float tip;attribute vec4 ofs;varying vec3 vC;uniform sampler2D uCol,uMask,uNoise;uniform vec4 uSee;uniform float uSeeK;${HGLSL}`,vert:v=>v.replace('#include <begin_vertex>',`
  vec3 transformed=vec3(0.);vC=vec3(0.);if(gv){
  vec2 cc=uPlayer.xz;vec2 gp=mod(ofs.xy-cc+${HX.toFixed(1)},${(HX*2).toFixed(1)})-${HX.toFixed(1)}+cc;vec2 guv=gp/${S.toFixed(1)}+.5;vec4 mk=texture2D(uMask,guv);float gd=length(gp-cc);float rice=step(.45,mk.g);if(rice>.5){vec2 r=mat2(.995,.10,-.10,.995)*gp;r=(floor(r/vec2(.74,.62))+.5)*vec2(.74,.62);gp=mat2(.995,-.10,.10,.995)*r+(ofs.zw-.5)*.10;guv=gp/${S.toFixed(1)}+.5;}
  float nn=texture2D(uNoise,gp*.021).r,n2=texture2D(uNoise,gp*.09+.3).g;float den=max(mk.r*smoothstep(.30,.62,nn*.55+n2*.5),mk.g);
  float sc=step(ofs.z*.92+.05,den)*(1.-smoothstep(${(HX*.62).toFixed(1)},${(HX*.97).toFixed(1)},gd))*mix((.55+.75*ofs.w)*(.62+.75*smoothstep(.42,.66,nn)),.80+.22*ofs.w,rice);
  sc*=smoothstep(.66,.79,objectNormal.y); // 露出岩層的陡壁不長草
  float gh=hAt(gp);if(uSeeK>.01){vec3 sr=vec3(gp.x,gh+.25,gp.y)-cameraPosition;float sl=length(sr);sc*=1.-.70*uSeeK*smoothstep(.950,.985,dot(sr/sl,uSee.xyz))*smoothstep(uSee.w+1.2,uSee.w+.2,sl);}
  float ca=cos(ofs.w*6.283),sa=sin(ofs.w*6.283);transformed=vec3(position.x*ca-position.z*sa,position.y,position.x*sa+position.z*ca)*vec3(1.15-.45*rice,sc,1.15-.45*rice)*step(.01,sc)*smoothstep(1.1,3.2,length(vec3(gp.x,gh+.5,gp.y)-cameraPosition));
  float gust=sin(uTime*1.5+gp.x*.11+gp.y*.07)*.5+.5;float wv=(gust*.16+sin(uTime*3.4+ofs.w*20.+gp.x)*.05)*tip*tip*sc*uWind;transformed.x+=wv;transformed.z+=wv*.45;
  vec2 away=gp+transformed.xz-uPlayer.xz;float pd=length(away);float ps=(1.-smoothstep(.25,1.05,pd))*tip;transformed.xz+=away/max(pd,.05)*ps*.42;transformed.y*=1.-ps*.5;
  transformed+=vec3(gp.x,gh-.03,gp.y);
  vec3 gc=texture2D(uCol,guv).rgb;gc=mix(gc,gc*vec3(1.17,1.10,.90),smoothstep(.5,.68,texture2D(uNoise,gp*.045).r)*mk.r*.8);gc=mix(gc,vec3(.36,.52,.16)*(.86+.3*n2),rice);float hp=smoothstep(.35,.65,n2);vC=gc*mix(vec3(.66,.72,.66),mix(vec3(1.12,1.13,.98),vec3(1.30,1.20,.98),step(.82,ofs.z)),tip)*mix(vec3(.90,1.0,.96),vec3(1.10,1.04,.90),hp)*(.90+.20*ofs.w)*(1.+gust*tip*.12);}`)
  .replace('#include <beginnormal_vertex>',`vec2 np=mod(ofs.xy-uPlayer.xz+${HX.toFixed(1)},${(HX*2).toFixed(1)})-${HX.toFixed(1)}+uPlayer.xz;vec2 vf=-vec2(viewMatrix[0][2],viewMatrix[2][2]),vq=np-cameraPosition.xz;float vl=length(vf);
  // 鏡頭扇形以外的草直接收掉，不取樣高度
  bool gv=vl<.5||dot(vq,vf/max(vl,.01))>.40*length(vq)-4.;vec3 objectNormal=vec3(0.,1.,0.);if(gv)objectNormal=normalize(vec3(hAt(np-vec2(1.5,0.))-hAt(np+vec2(1.5,0.)),3.,hAt(np-vec2(0.,1.5))-hAt(np+vec2(0.,1.5))));`),
  fpars:'varying vec3 vC;',frag:f=>f.replace('#include <color_fragment>','diffuseColor.rgb*=vC;').replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 const mesh=new T.Mesh(g,m);mesh.frustumCulled=false;mesh.receiveShadow=true;scene.add(mesh);return mesh}
// ---- 樹與地被的實例化 LOD
const PI2=Math.PI;
const sets=[];
function iset(items,levels,max){ // items: {x,y,z,r,s,c} levels:[{geo,mat,to,shadow}]
 // 依六十四公尺方格排好，更新時整格跳過看不到的
 const cl_=64,ck=o=>Math.floor((o.x+512)/cl_)*64+Math.floor((o.z+512)/cl_);items=items.slice().sort((a,b)=>ck(a)-ck(b));const cells=[];items.forEach((o,i)=>{const k=ck(o),e=cells[cells.length-1];if(e&&e.k===k)e.b=i+1;else cells.push({k,a:i,b:i+1,x:(Math.floor((o.x+512)/cl_)+.5)*cl_-512,z:(Math.floor((o.z+512)/cl_)+.5)*cl_-512})});const reach=Math.max(...levels.map(l=>l.to))+46;
 const n=items.length,mt=new Float32Array(n*16),cl=new Float32Array(n*3),m=new T.Matrix4(),q=new T.Quaternion(),up=V3(0,1,0);items.forEach((o,i)=>{q.setFromAxisAngle(up,o.r);if(o.tilt)q.premultiply(new T.Quaternion().setFromUnitVectors(up,o.tilt));m.compose(V3(o.x,o.y,o.z),q,V3(o.s,o.sy||o.s,o.s));mt.set(m.elements,i*16);const c=o.c||[1,1,1];cl.set(c,i*3)});
 const L=levels.map(l=>{const k=l.geos.map(([g,mat,sh])=>{const im=new T.InstancedMesh(g,mat,Math.min(n,l.cap||n));im.instanceColor=new T.InstancedBufferAttribute(new Float32Array(im.instanceMatrix.count*3).fill(1),3);im.frustumCulled=false;im.castShadow=!!sh;im.receiveShadow=true;im.count=0;scene.add(im);return im});return{...l,k,cap_:k[0].instanceMatrix.count}});const X=new Float32Array(n*2);items.forEach((o,i)=>{X[i*2]=o.x;X[i*2+1]=o.z});sets.push({X,mt,cl,L,n,cells,reach})}
export function updateSets(p,dir,force){for(const s of sets){const NL=s.L.length,cnt=new Int32Array(NL),X=s.X,mt=s.mt,cl=s.cl,far=s.reach-46,fr=s.L[0].from||0;for(const e of s.cells){const ex=e.x-p.x,ez=e.z-p.z,ed=Math.sqrt(ex*ex+ez*ez);if(ed>s.reach||ed>60&&ex*dir.x+ez*dir.z<-54-ed*.05)continue;
   for(let i=e.a;i<e.b;i++){const dx=X[i*2]-p.x,dz=X[i*2+1]-p.z,d=Math.sqrt(dx*dx+dz*dz);if(d>=far||d<fr||d>14&&dx*dir.x+dz*dir.z<d*-.05-6)continue;let l=0;while(d>=s.L[l].to)l++;const L=s.L[l],n=cnt[l];if(n>=L.cap_)continue;cnt[l]=n+1;const i16=i*16,n16=n*16;
    for(const im of L.k){const A=im.instanceMatrix.array,B=im.instanceColor.array;for(let k=0;k<16;k++)A[n16+k]=mt[i16+k];B[n*3]=cl[i*3];B[n*3+1]=cl[i*3+1];B[n*3+2]=cl[i*3+2]}}}
  s.L.forEach((L,l)=>L.k.forEach(im=>{im.count=cnt[l];im.visible=cnt[l]>0;im.instanceMatrix.clearUpdateRanges();im.instanceMatrix.addUpdateRange(0,cnt[l]*16);im.instanceMatrix.needsUpdate=true;im.instanceColor.clearUpdateRanges();im.instanceColor.addUpdateRange(0,cnt[l]*3);im.instanceColor.needsUpdate=true}))}}
function fewer(g,n,k){const p=g.attributes.position.array.slice(),src=g.index.array,I=src.slice(0,n*6);const u=new T.BufferGeometry();for(let q=0;q<n;q++){const v=[...new Set(I.slice(q*6,q*6+6))],c=[0,0,0];v.forEach(i=>{for(let a=0;a<3;a++)c[a]+=p[i*3+a]/v.length});v.forEach(i=>{for(let a=0;a<3;a++)p[i*3+a]=c[a]+(p[i*3+a]-c[a])*k})}u.setAttribute('position',new T.BufferAttribute(p,3));for(const a of['normal','color','uv'])u.setAttribute(a,g.attributes[a]);u.setIndex(new T.BufferAttribute(I,1));return u}
// ---- 中距離的草叢：貼身的草場只鋪幾十公尺，再遠的坡面撒低面數草叢接手；顏色取腳下的地面，走近就縮回去
function tussock(q){
 const R=rng(909),B=[],C=[],Nn=[],I=[];for(let b=0;b<7;b++){const a=b*.9+R()*.6,r=R()*.42,x=Math.cos(a)*r,z=Math.sin(a)*r,h=.62+R()*.5,w=.075+R()*.045,f=R()*3.14,dx=Math.cos(f)*w,dz=Math.sin(f)*w,lx=Math.cos(a)*(.12+R()*.22),lz=Math.sin(a)*(.12+R()*.22),k=B.length/3;B.push(x-dx,0,z-dz,x+dx,0,z+dz,x-dx*.8+lx*.4,h*.58,z-dz*.8+lz*.4,x+dx*.8+lx*.4,h*.58,z+dz*.8+lz*.4,x+lx,h,z+lz);for(const c of[.62,.62,.98,.98,1.26])C.push(c*.99,c,c*.93);for(let i=0;i<5;i++)Nn.push(0,1,0);I.push(k,k+1,k+2,k+1,k+3,k+2,k+2,k+3,k+4)}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(B,3));g.setAttribute('normal',new T.Float32BufferAttribute(Nn,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setIndex(I);
 const cv=document.createElement('canvas');cv.width=cv.height=512;const x2=cv.getContext('2d',{willReadFrequently:true});x2.drawImage(tex.color.image,0,0,512,512);const D=x2.getImageData(0,0,512,512).data,c=new T.Color(),it=[],a0=(q.grassR*.5).toFixed(1),a1=(q.grassR*.92).toFixed(1);
 for(let i=0,n=q.shadow>1024?150000:70000;i<n;i++){const x=(R()-.5)*860,z=(R()-.5)*860,m=mask(x,z);if(m[0]<.42||m[1]>.1||m[2]>.55)continue;const n1=.5+.5*Math.sin(x*.071+Math.sin(z*.043)*2.1)*Math.cos(z*.063+Math.sin(x*.037)*1.7);if(R()>.18+.62*n1)continue;const nn=nrm(x,z);if(nn.y<.80)continue;const p=((clamp((z/S+.5)*512|0,0,511))*512+clamp((x/S+.5)*512|0,0,511))*4,k=.90+R()*.22;c.setRGB(D[p]/255*k,D[p+1]/255*k,D[p+2]/255*k,T.SRGBColorSpace);it.push({x,z,y:H(x,z)-.06,r:R()*6.28,s:.85+R()*.75,sy:.65+R()*.75,tilt:nn,c:[c.r,c.g,c.b]})}
 const mt=toon({side:T.DoubleSide},{wind:.12,w0:.2,key:'tussock',vert:v=>v.replace('#include <begin_vertex>',`#include <begin_vertex>
  {float dd=length((instanceMatrix[3].xyz-cameraPosition).xz);transformed*=smoothstep(${a0},${a1},dd);}`),frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 iset(it,[{to:q.low*1.55,from:q.grassR*.45,geos:[[g,mt]]}]);window.__tus=it.length}
// ---- 林下的闊葉草本：姑婆芋（大心形葉）、月桃（兩列長葉，春天垂著一串白花黃唇）
function broadleaf(q){
 const R=rng(77),mk=()=>({V:[],C:[],Nn:[],I:[]}),U1=V3(0,1,0),c1=new T.Color(),c2=new T.Color();
 // 葉片：P 起點、d 伸展方向、sd 葉面橫向、外形 [沿長度, 半寬]、fold 兩側上翹、droop 末端下垂
 const blade=(G,P,d,sd,L,W,sh,fold,droop,ca,cb,rib=1.25)=>{const o=G.V.length/3,up=V3().crossVectors(sd,d).normalize();if(up.y<0)up.negate();const nm=up.clone().multiplyScalar(.75).addScaledVector(U1,.45).normalize();c1.set(ca);c2.set(cb);sh.forEach(([u,w])=>{for(const e of[-1,0,1]){const x=e*w*W,q=P.clone().addScaledVector(d,u*L).addScaledVector(sd,x).addScaledVector(up,Math.abs(e)*fold*W*(w>0?1:0));q.y-=droop*L*Math.max(0,u)**2;G.V.push(q.x,q.y,q.z);const k=e?(.88+.16*u):rib,c=c1.clone().lerp(c2,clamp(u));G.C.push(c.r*k,c.g*k,c.b*k);const n=nm.clone().addScaledVector(sd,-e*.35).addScaledVector(d,u*.25).normalize();G.Nn.push(n.x,n.y,n.z)}});for(let i=0;i<sh.length-1;i++)for(let e=0;e<2;e++){const a=o+i*3+e;G.I.push(a,a+3,a+1,a+1,a+3,a+4)}};
 // 葉脈：中肋一條、側脈數對，只在近處的模型上
 const vein=(G,P,d,sd,L,W,sh,fold,droop,col,pairs)=>{const up=V3().crossVectors(sd,d).normalize();if(up.y<0)up.negate();const at=(u,e)=>{let w=0;for(let i=1;i<sh.length;i++)if(u<=sh[i][0]){const a=sh[i-1],b=sh[i];w=lerp(a[1],b[1],clamp((u-a[0])/(b[0]-a[0])));break}const x=e*w*W,q=P.clone().addScaledVector(d,u*L).addScaledVector(sd,x).addScaledVector(up,Math.abs(e)*fold*W+.004);q.y-=droop*L*Math.max(0,u)**2;return q};c1.set(col);const nm=up.clone().multiplyScalar(.7).addScaledVector(U1,.6).normalize(),line=(p,r0,r1,ax)=>{const o=G.V.length/3;p.forEach((q,i)=>{const r=lerp(r0,r1,i/(p.length-1));for(const e of[-1,1]){G.V.push(q.x+ax.x*e*r,q.y+ax.y*e*r,q.z+ax.z*e*r);G.C.push(c1.r,c1.g,c1.b);G.Nn.push(nm.x,nm.y,nm.z)}if(i){const a=o+(i-1)*2;G.I.push(a,a+2,a+1,a+1,a+2,a+3)}})};
  line([-.05,.15,.40,.65,.92].map(u=>at(u,0)),.010*W/.2,.003,sd);for(let k=0;k<pairs;k++){const u=-.02+.72*k/pairs;for(const e of[-1,1])line([at(u,0),at(Math.min(.95,u+.10),e*.46),at(Math.min(.97,u+.16),e*.90)],.0045*W/.2,.0015,d)}};
 const stem=(G,pts,r0,r1,col)=>{c1.set(col);let o=G.V.length/3;pts.forEach((p,i)=>{const r=lerp(r0,r1,i/(pts.length-1));for(let k=0;k<3;k++){const a=k*2.094;G.V.push(p.x+Math.cos(a)*r,p.y,p.z+Math.sin(a)*r);G.C.push(c1.r,c1.g,c1.b);G.Nn.push(Math.cos(a)*.7,.6,Math.sin(a)*.7)}if(i)for(let k=0;k<3;k++){const j=(k+1)%3,a=o+(i-1)*3;G.I.push(a+k,a+3+k,a+j,a+j,a+3+k,a+3+j)}})};
 const bud=(G,p,r,l,col)=>{c1.set(col);const o=G.V.length/3;for(const[x,y,z]of[[0,l*.5,0],[r,0,0],[0,0,r],[-r,0,0],[0,0,-r],[0,-l*.5,0]]){G.V.push(p.x+x,p.y+y,p.z+z);const k=y<0?1.05:.95;G.C.push(c1.r*k,c1.g*k,c1.b*k);G.Nn.push(x/r*.6,.7,z/r*.6)}for(let k=0;k<4;k++){const a=o+1+k,b=o+1+(k+1)%4;G.I.push(o,b,a,o+5,a,b)}};
 const heart=[[-.26,.34],[-.12,.86],[.10,1],[.34,.88],[.58,.62],[.80,.32],[1,0]],lance=[[0,.10],[.16,.72],[.42,1],[.70,.74],[1,0]];
 const alo_=(v,det)=>{const G=mk(),n=6+v*2;for(let i=0;i<n;i++){const a=i*2.4+v,h=.42+.62*((i*.37+.2)%1)+v*.12,r=.20+.30*((i*.61)%1),d=V3(Math.cos(a),0,Math.sin(a)),tip=V3(d.x*r,h,d.z*r);stem(G,[V3(d.x*.05,-.12,d.z*.05),V3(d.x*r*.45,h*.62,d.z*r*.45),tip],.020,.011,'#7fa058');const dr=-.42-.25*((i*.29)%1),dd=V3(d.x,dr,d.z).normalize(),L=.50+.20*((i*.53+.1)%1);blade(G,tip,dd,V3(-d.z,0,d.x),L,L*.40,heart,.10,.10,'#447b39','#578f43',1.12);if(det)vein(G,tip,dd,V3(-d.z,0,d.x),L,L*.40,heart,.10,.10,'#86ad62',5)}return G};
 const gin=[0,1].map(v=>{const G=mk(),n=6+v;for(let s_=0;s_<n;s_++){const a=s_*6.283/n+v*.7,ln=.42+.22*((s_*.7)%1),H0=1.35+.55*((s_*.43+v*.2)%1),d=V3(Math.cos(a),0,Math.sin(a)),at=u=>V3(d.x*(.10+ln*u*u),H0*u*(1-.10*u),d.z*(.10+ln*u*u));stem(G,[at(-.05),at(.4),at(.75),at(1)],.022,.010,'#8fae5a');for(let k=0;k<10;k++){const u=.20+.80*k/9,p=at(u),e=k%2?1:-1,sx=V3(-d.z,0,d.x),dd=sx.clone().multiplyScalar(e*.80).addScaledVector(d,.38+.35*u).addScaledVector(U1,.62-.15*u).normalize(),sd=V3().crossVectors(dd,U1).normalize();blade(G,p,dd,sd,.54+.10*Math.sin(u*3),.074,lance,.35,.42,'#477f39','#62983f',1.35)}
   if(s_%2===0){const p=at(1);for(let k=0;k<11;k++){const t=k/10,q=V3(p.x+d.x*(.10*Math.sin(t*1.9)),p.y+.07-.34*t*t,p.z+d.z*(.10*Math.sin(t*1.9)));if(k)stem(G,[q.clone().add(V3(0,.035,0)),q],.006,.005,'#c98a86');const w=k*2.4,b=q.clone().add(V3(Math.cos(w)*.034,-.02,Math.sin(w)*.034));if(k<4){bud(G,b,.026,.060,'#fbf3ea');bud(G,b.clone().add(V3(Math.cos(w)*.024,-.026,Math.sin(w)*.024)),.021,.036,'#f0bc3a');bud(G,b.clone().add(V3(Math.cos(w)*.038,-.030,Math.sin(w)*.038)),.009,.018,'#c8372c')}else bud(G,b,.017-.0006*k,.046,k<7?'#fbeee8':'#f0c4c0')}}}return G});
 const geo=G=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(G.V,3));g.setAttribute('normal',new T.Float32BufferAttribute(G.Nn,3));g.setAttribute('color',new T.Float32BufferAttribute(G.C,3));g.setIndex(G.I);return g},mat=toon({side:T.DoubleSide},{wind:.10,w0:.25,key:'broad',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 const A=[[],[]],B=[[],[]],used=[];for(let i=0;i<q.scatter*2.2;i++){const x=(R()-.5)*850,z=(R()-.5)*850,m=mask(x,z);if(m[1]>.05||m[0]+m[2]<.35)continue;const n=nrm(x,z);if(n.y<.76)continue;const h=H(x,z);if(water(x,z)>h-.15||riverDist(x,z)<22)continue;const pd=pathDist(x,z),cd=creekDist(x,z);if(pd<1.7||blocked(x,h+.4,z))continue;
  const wet=cd<11,fo=m[2]>.5;if((fo&&R()<.20)||(wet&&R()<.75)){A[i&1].push({x,z,y:h-.03,r:R()*6.28,s:.85+R()*.75,tilt:n,c:[.9+R()*.2,.92+R()*.16,.9+R()*.15]})}else if(m[2]>.18&&m[2]<.62&&h>4&&R()<.5||h>4&&pd<9&&R()<.35){if(used.some(u=>(u[0]-x)**2+(u[1]-z)**2<20))continue;used.push([x,z]);B[i&1].push({x,z,y:h-.05,r:R()*6.28,s:.85+R()*.45,c:[.94+R()*.12,.95+R()*.1,.95]})}}
 A.forEach((a,i)=>iset(a,[{to:q.low*.16,geos:[[geo(alo_(i,1)),mat]]},{to:q.low*.8,geos:[[geo(alo_(i,0)),mat]]}]));B.forEach((a,i)=>iset(a,[{to:q.low,geos:[[geo(gin[i]),mat]]}]));spots.ginger=B.flat().map(o=>[o.x,o.z]);spots.alocasia=A.flat().map(o=>[o.x,o.z])}
export const HIDE=[[-27,-81,7],[29,-48,7],[40,19,6],[-92,-95,7],[55,30,6],[-153,-35,7],[124,-54,5],[-71,-138,7],[51,-111,6],[-308,-65,5],[49,-318,5],[-209,-194,7],[-307,-105,6],[81,-111,7],[312,337,7],[2,233,8],[54,281,5],[91,284,8],[207,236,8],[-40,259,5],[-8,306,6],[-43,297,5],[16,216,5],[347,204,6],[325,196,5],[340,262,5],[300,156,6],[216,152,5],[143,11,5],[97,-19,8],[-33,-124,6],[-54,-113,8],[159,23,5],[111,43,6],[192,42,6],[-386,-65,7],[313,66,5],[299,209,6],[45,291,5],[211,47,8],[-86,-114,7],[-34,-315,5],[-248,30,8],[0,269,6],[222,253,5],[-188,-187,6],[143,126,6]];
export function buildPlants(q){
 const R=rng(21),sp=[[],[],[],[]],tr=WORLD.trees;const g=n=>env[n].g;
 for(let i=0;i<tr.length;i+=4){const[x,z,k,s]=[tr[i],tr[i+1],tr[i+2],tr[i+3]],v=.86+R()*.26,w=R();const nn=nrm(x,z),gd=Math.hypot(nn.x,nn.z)/nn.y;if(gd>.98)continue;const rr=[.62,.42,.8,.3][k]*s;let y0=H(x,z);for(let a=0;a<6;a++)y0=Math.min(y0,H(x+Math.cos(a*1.047)*rr,z+Math.sin(a*1.047)*rr));sp[k].push({x,z,y:y0-.12,r:R()*6.28,s:s*[1.12,1.05,1.0,.95][k],sy:s*[1.12,1.05,1.0,.95][k]*(.88+R()*.3),c:[v*(1+.16*(w>.75?1:0)),v,v*(1-.18*(w>.75?1:0))]});if(k!==3)circle(x,z,[.5,.32,.5][k]*s);else circle(x,z,.25)}
 ['camphor','jiangmou','bamboo','fern'].forEach((n,k)=>{const lo=g(n+'_leafL'),xl=k===3?lo:k===2?fewer(lo,24,1.35):fewer(lo,15,2.6);iset(sp[k],[{to:q.t0,geos:[[g(n+'_trunk'),mats.trunk,q.shadow>0],[g(n+'_leaf'),mats.leaf,q.shadow>0]]},{to:q.t1,geos:[[g(n+'_trunk'),mats.trunk],[fewer(lo,k===3?64:lo.index.count/6,k===3?1:k===2?1.06:1.28),mats.leaf]]},{to:q.t2,geos:[[xl,mats.leaf]]}])});
 const at=(a,s)=>a.map(([x,z])=>({x,z,y:H(x,z)-.05,r:R()*6.28,s:s*(.85+R()*.3)}));
 iset(at(WORLD.tea,1.5),[{to:q.low*1.5,geos:[[g('tea'),mats.low]]}]);iset(at(WORLD.indigo,1.35),[{to:q.low*1.4,geos:[[g('indigo'),mats.low]]}]);
 const bush=[],fern=[],rock=[[],[],[]];for(let i=0;i<q.scatter;i++){const x=(R()-.5)*850,z=(R()-.5)*850,m=mask(x,z);if(m[1]>.1)continue;const n=nrm(x,z),rd=riverDist(x,z);if(rd<22&&rd>15&&R()<.55){rock[i%3].push({x,z,y:H(x,z)-.1,r:R()*6.28,s:.25+R()*.7,c:[1.1,1.08,1.05]});continue}if(rd<20)continue;if(m[2]>.45){(R()<.55?fern:bush).push({x,z,y:H(x,z)-.06,r:R()*6.28,s:.8+R()*.8,tilt:n})}else if(m[0]>.3&&R()<.10)bush.push({x,z,y:H(x,z)-.06,r:R()*6.28,s:.6+R()*.6,tilt:n});else if(n.y<.86&&R()<.3&&n.y>.76){const s=.8+R()*1.7;rock[i%3].push({x:x-n.x*s*.42,z:z-n.z*s*.42,y:H(x,z)-n.y*s*.42,r:R()*6.28,s,tilt:n,c:[1.12,1.06,.94]})}}
 for(const c of[WORLD.creek,WORLD.rill])for(const p of c){if(Math.abs(p[0])>440||Math.abs(p[1])>440)continue;for(let k=0;k<2;k++){if(R()<.35)continue;const a=R()*6.28,d=p[3]*(.55+R()*.75),x=p[0]+Math.cos(a)*d,z=p[1]+Math.sin(a)*d,s=.3+R()*.85;if(H(x,z)>p[2]+.55)continue;const y=Math.min(H(x+s*.7,z),H(x-s*.7,z),H(x,z+s*.7),H(x,z-s*.7),H(x,z));rock[(R()*3)|0].push({x,z,y:y-.10,r:R()*6.28,s});if(s>.8&&pathDist(x,z)>2.6)circle(x,z,s*.75,s*.7)}if(R()<.5){const a=R()*6.28,d=p[3]*(1.3+R()*.8);const fx=p[0]+Math.cos(a)*d,fz=p[1]+Math.sin(a)*d;if(H(fx,fz)>p[2]+.15)fern.push({x:fx,z:fz,y:H(fx,fz),r:R()*6.28,s:.9+R()*.8})}}
 iset(bush,[{to:q.low,geos:[[g('bush'),mats.low]]}]);iset(fern,[{to:q.low,geos:[[g('fernlow'),mats.low]]}]);rock.forEach((r,i)=>{r.forEach(o=>{if(o.s>1.2&&pathDist(o.x,o.z)>2.4)circle(o.x,o.z,o.s*.8,o.s)});iset(r,[{to:q.low*1.7,geos:[[g('rock'+i),mats.prop,q.shadow>0]]}])});
 broadleaf(q);if(q.shadow)tussock(q);
 // 石板古道：坡陡的山路鋪踏石，一次實例化畫完
 const sl=[[],[]];for(const p of PATHS){if(!['tea','mao'].includes(p.k))continue;let ac=0;for(let i=1;i<p.s.length;i++){const a=p.s[i-1],b=p.s[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);for(ac+=l;ac>=.56;ac-=.56){const t=1-ac/l,x=lerp(a[0],b[0],t),z=lerp(a[1],b[1],t);if(b[5]<.17+.10*R()||b[3]<.95)continue;const k=R()<.5?0:1,o=(R()-.5)*.16;sl[k].push({x:x+Math.cos(b[4])*o,z:z-Math.sin(b[4])*o,y:H(x,z)+.015,r:b[4]+(R()<.5?PI2:0)+(R()-.5)*.14,s:1+R()*.22,c:[.92+R()*.16,.92+R()*.16,.92+R()*.14]})}}}
 sl.forEach((a,k)=>a.length&&iset(a,[{to:q.low*1.25,geos:[[g('slab'+k),mats.arch,false]]}]));
 // 五節芒叢：可以藏身。稈高 1.5–4 公尺、葉寬 1.5–4 公分、花序長 30–50 公分寬 10–20 公分（Kew GrassBase）
 const B=[],C=[],Nn=[],I=[],Uv=[],col=['#567638','#86a24e','#a9b565','#c9bd80'].map(c=>new T.Color(c)),pc=['#8c6450','#bd957d','#d3ae98','#ecdac8'].map(c=>new T.Color(c));
 const strip=(pts,w,cs,u0,u1,n)=>{const k=B.length/3;pts.forEach(([x,y,z,sx,sz],i)=>{const W=w[i],c=cs[i],v=i/(pts.length-1);B.push(x-sx*W,y,z-sz*W,x+sx*W,y,z+sz*W);C.push(c.r,c.g,c.b,c.r,c.g,c.b);Nn.push(...n,...n);Uv.push(u0,v,u1,v);if(i)I.push(k+i*2-2,k+i*2-1,k+i*2,k+i*2-1,k+i*2+1,k+i*2)})};
 for(let b=0;b<13;b++){const a=b*2.4+R()*.8,l=.55+R()*.75,h=1.15+R()*.75,cx=Math.cos(a),cz=Math.sin(a),dr=.12+R()*.26;strip([0,.28,.55,.8,1].map(u=>{const r=.07+l*u**1.5;return[cx*r,h*Math.sin(u*Math.PI*(.5+dr)),cz*r,-cz,cx]}),[.018,.030,.029,.018,.002],[col[0],col[1],col[1],col[2],col[3]],.02,.48,[cx*.3,.9,cz*.3])}
 for(let b=0;b<4;b++){const a=b*1.6+R()*.9,l=.12+R()*.22,h=1.75+R()*.55,cx=Math.cos(a),cz=Math.sin(a),st=[col[1],col[2]],x=cx*(.05+l),z=cz*(.05+l);strip([[cx*.05,0,cz*.05,-cz,cx],[x,h,z,-cz,cx]],[.011,.007],st,.2,.3,[cx*.3,.9,cz*.3]);
  const ax=.24+R()*.08;strip([[x,h-.02,z,-cz,cx],[x+cx*.04,h+ax,z+cz*.04,-cz,cx]],[.007,.003],[pc[0],pc[1]],.2,.3,[cx*.2,.9,cz*.2]);
  for(let q=0;q<7;q++){const t=q/6,an=a+q*2.4+R()*.5,L=(.27-.07*t)*(.9+R()*.25),sp=.085+.05*(1-t)+R()*.04,ux=Math.cos(an),uz=Math.sin(an),y0=h+ax*t;strip([[0,0],[.42,.52],[1,.92]].map(([u,v])=>[x+cx*.04*t+ux*sp*u,y0+L*v,z+cz*.04*t+uz*sp*u,-uz,ux]),[.030,.040,.026],[pc[0],pc[1],pc[3]],.52,.98,[ux*.25,.95,uz*.25])}}
 // 貼圖左半是帶白色中肋的葉片，右半是總狀花序：細軸兩側成對的小穗與絹毛
 const sc=document.createElement('canvas');sc.width=128;sc.height=256;{const x=sc.getContext('2d');let gr=x.createLinearGradient(0,0,64,0);[[0,'#a8a8a8'],[.42,'#d6d6d6'],[.5,'#ffffff'],[.58,'#d6d6d6'],[1,'#a8a8a8']].forEach(e=>gr.addColorStop(...e));x.fillStyle=gr;x.fillRect(0,0,64,256);x.globalAlpha=.10;x.fillStyle='#000';for(let i=0;i<9;i++)x.fillRect(4+i*6.6,0,1.2,256);x.globalAlpha=1;x.lineCap='round';for(let y=250;y>4;y-=5.2)for(const s of[-1,1]){const l=20*Math.min(1,(256-y)/40+.35)*Math.min(1,y/34+.25)*(.75+R()*.4);for(let k=0;k<3;k++){x.strokeStyle=k?'rgba(255,255,255,.62)':'#fff';x.lineWidth=k?1.1:2.9;x.beginPath();x.moveTo(96,y);x.quadraticCurveTo(96+s*l*.55,y-5,96+s*(l+k*3),y-11-k*4*R()-k*2);x.stroke()}}x.strokeStyle='#cfcfcf';x.lineWidth=2.6;x.beginPath();x.moveTo(96,256);x.lineTo(96,8);x.stroke()}
 const st=new T.CanvasTexture(sc);st.colorSpace=T.SRGBColorSpace;st.anisotropy=4;
 const sg=new T.BufferGeometry();sg.setAttribute('position',new T.Float32BufferAttribute(B,3));sg.setAttribute('normal',new T.Float32BufferAttribute(Nn,3));sg.setAttribute('color',new T.Float32BufferAttribute(C,3));sg.setAttribute('uv',new T.Float32BufferAttribute(Uv,2));sg.setIndex(I);const sm_=toon({side:T.DoubleSide,map:st,alphaTest:.38},{wind:.5,w0:.3,key:'silver',fade:'.9,2.3',see:1,frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});
 const it=[];for(const[x,z,r]of HIDE)for(let i=0;i<r*r*1.15;i++){const a=R()*6.28,d=Math.sqrt(R())*r,X=x+Math.cos(a)*d,Z=z+Math.sin(a)*d;if(water(X,Z)>H(X,Z)-.1)continue;it.push({x:X,z:Z,y:H(X,Z)-.05,r:R()*6.28,s:.8+R()*.4})}iset(it,[{to:q.low*1.6,geos:[[sg,sm_]]}]);
}
export const inHide=(x,z)=>HIDE.some(h=>(h[0]-x)**2+(h[1]-z)**2<h[2]*h[2]);
// ---- 聚落與器物
export const props=[],spots={camps:[],lights:[],smoke:[],boats:[]};
export function put(n,x,z,rot=0,o={}){const m=new T.Mesh(env[n].g,env[n].arch?mats.arch:mats.prop),lo=env[n+'_L'];const y=o.y??H(x,z);m.position.set(x,y+(o.dy||0),z);m.rotation.y=rot;if(o.n)m.quaternion.premultiply(new T.Quaternion().setFromUnitVectors(V3(0,1,0),o.n));m.scale.setScalar(o.s||1);m.castShadow=true;m.receiveShadow=true;m.matrixAutoUpdate=false;m.updateMatrix();scene.add(m);let L=null;if(lo){L=new T.Mesh(lo.g,m.material);L.position.copy(m.position);L.rotation.copy(m.rotation);L.scale.copy(m.scale);L.castShadow=L.receiveShadow=true;L.matrixAutoUpdate=false;L.updateMatrix();L.visible=false;scene.add(L)}props.push({m,L,x,z,far:o.far||260});if(/^(smithy|pavilion|stall|gate|tower)/.test(n)){const g=env[n].g;g.boundingBox||g.computeBoundingBox();const b=g.boundingBox,w=Math.max(b.max.x,-b.min.x)+.2,d=Math.max(b.max.z,-b.min.z)+.2;CAN.push({x,z,w,d,r2:w*w+d*d,c:Math.cos(rot),s:Math.sin(rot),y0:y+b.max.y*(n==='tower'?.52:.58),y1:y+b.max.y+.15})}if(!['bridge','weir','boat','dock','banana','fence'].some(k=>n.startsWith(k)))clearGrass(x,z,o.b?Math.max(o.b[0],o.b[1])*.62+.6:n==='camp'?3.2:1.8);if(o.b)box(x+(o.bo||0)*Math.sin(rot),z+(o.bo||0)*Math.cos(rot),o.b[0],o.b[1],rot,y+(o.bh||6));if(o.r)circle(x,z,o.r,o.rh||4);return m}
const Lm=(x,y,z)=>spots.lights.push([x,y,z]);
// 在某一群的設計座標裡擺東西：同名函式自動換成世界座標
const at=(k,fn)=>{const f=F(k),W1=g=>(x,z,...a)=>g(...f(x,z).slice(0,2),...a);fn({put:(n,x,z,r=0,o)=>put(n,...f(x,z,r),o),house:(n,x,z,r)=>houseW(n,...f(x,z,r)),box:(x,z,w,d,r,h)=>{const p=f(x,z,r);box(p[0],p[1],w,d,p[2],h)},circle:W1(circle),deck:(x,z,w,d,r,g)=>{const p=f(x,z,r);deck(p[0],p[1],w,d,p[2],g)},Lm:(x,y,z)=>{const p=f(x,z);Lm(p[0],y,p[1])},H:(x,z)=>H(...f(x,z).slice(0,2)),plaque:(t,x,y,z,r,...a)=>{const p=f(x,z,r);plaque(t,p[0],y,p[1],p[2],...a)},f})};
let houseW;
export function buildProps(){
 const PI=Math.PI,s=WORLD.sites;houseW=(n,x,z,r)=>{const y=H(x,z),L=loc(x,z,r),shop=n==='shop',tile=n==='house_tile',[w,d,h]=shop?[8.0,4.3,4.6]:tile?[7.7,4.8,4.5]:[6.5,4.5,4.3];put(n,x,z,r,{b:[w,d],bh:h,far:420});
  if(shop){for(const s of[-1,1]){const[a,b]=L(s*2.26,2.2);box(a,b,2.6,.85,r,y+1.25)}for(const k of[-3.7,-1.33,1.33,3.7]){const[a,b]=L(k,4.07);circle(a,b,.13,2.6)}const[a,b]=L(0,3.22);deck(a,b,8.1,2.25,r,()=>y+.21)}
  else if(tile)for(const k of[-3.0,2.3]){const[a,b]=L(k,2.95);circle(a,b,.32,1.0)}else{const[a,b]=L(2.4,2.7);circle(a,b,.42,.9)}if(shop)Lm(x+Math.sin(r)*3,H(x,z)+1.7,z+Math.cos(r)*3);else{const[a,b]=tile?L(1.28,2.46):L(.95,2.33);spots.lights.push([a,y+(tile?2.24:1.72),b,.95])}if(!shop){const[a,b]=L(1.6,-.7);spots.smoke.push([a,y+(tile?4.3:3.7),b,0])}};
 // 渡口：東岸渡船頭（指南溪匯入景美溪處）與西岸木柵上岸處
 const dockAt=(k,x,z,r)=>at(k,({put,deck,Lm})=>{put('dock',x,z,r,{y:1.45,far:380});deck(x+Math.sin(r)*3.7,z+Math.cos(r)*3.7,2.3,8.2,r,()=>2.12);Lm(x+Math.sin(r)*6.9+Math.cos(r)*1.35,3.7,z+Math.cos(r)*6.9-Math.sin(r)*1.35)});
 dockAt('ferry',-14,-55.5,PI);dockAt('north',-34,-115,0);
 at('ferry',({put})=>{spots.boat=put('boat',-10.6,-69,.25,{y:.04,far:400});put('sign',-20.5,-46,.4,{r:.2});put('pavilion',-5,-45,-2.6,{b:null,far:400});put('shrine',-24,-43.5,.6,{b:[1.7,1.5],bh:2})});
 at('north',({put})=>spots.boats.push(put('boat',-40.5,-105.5,-.3,{y:.04,far:400})));spots.boats.push(put('boat',-196,17,1.7,{y:.04,far:400}),put('boat',-30,-352,.9,{y:.04,far:400}));
 // 紅頭船：平底單桅的河船，靠在渡船頭上游裝茶，順流往大稻埕。船與跳板都走得上去
 {const x=-106.4,z=-84.5;spots.boats.push(put('redboat',x,z,0,{y:.02,far:520}));deck(x,z,2.5,8.4,0,()=>.36);deck(x+3.05,z-1.55,4.1,.62,0,lx=>.75-.161*lx);circle(x,z+1.05,.2,7);for(const s of[-1,1])box(x+s*1.24,z-1.55,.14,2.5,0,1.7)}
 // 打鐵寮：渡口對岸的路邊（光緒十八年古契有「鐵寮下」）。柱子與器物各自擋路，中間走得進去
 {const x=-156,z=-62,r=2.75,y=H(x,z),L=loc(x,z,r);put('smithy',x,z,r,{far:420});clearGrass(x,z,3.6);for(const[a,b,q]of[[-2.2,1.45,.14],[2.2,1.45,.14],[-2.2,-1.45,.14],[2.2,-1.45,.14],[0,-1.45,.14],[-.05,.45,.36],[-.95,.42,.28],[-1.8,-.1,.42]]){const p=L(a,b);circle(p[0],p[1],q,2.2)}for(const[a,b,w,d]of[[-1.15,-.78,1.4,1.1],[.15,-.92,1.3,.6],[0,-1.44,4.4,.18],[1.35,.95,1.2,.36]]){const p=L(a,b);box(p[0],p[1],w,d,r,y+1.2)}const f=L(-1.15,-.62);spots.forge=[f[0],y+.92,f[1]];const s=L(-1.15,-.75);spots.smoke.push([s[0],y+2.95,s[1],1]);Lm(f[0],y+1.3,f[1])}
 // 番仔公舘旁的土地公祠（指南路三段巷內，道光年間已有）
 put('shrine',53,-85.5,PI*.98,{b:[1.7,1.5],bh:2});
 // 炮仔林市集
 at('market',({put,house,H,Lm,f})=>{ for(const[n,x,z,r]of[['stall_a',-58,-24,.5],['stall_b',-50.5,-27,0],['stall_a',-43,-24.5,-.4],['stall_b',-61,-15.5,1.2]])put(n,x,z,r,{b:[2.8,1.8],bh:2.5});
 house('house_thatch',-68,-20,1.35);put('hay',-70,-8,0,{r:1.2});put('banyan_trunk',-42,-9,0,{r:1.4,far:500});const bl=new T.Mesh(env.banyan_leaf.g,mats.leaf),bp=f(-42,-9);bl.position.set(bp[0],H(-42,-9),bp[1]);bl.castShadow=true;scene.add(bl);Lm(-50,H(-50,-25)+1.9,-25);});
 // 炮仔林山腳的店：茶館與布疋雜貨（文史工作室「內湖大字段」：茶館、酒肆、雜貨、布疋、中藥）
 for(const[n,x,z,r]of[['茶館',-91,-9.5,PI],['布疋',-66.5,-28,-PI/2]]){houseW('house_thatch',x,z,r);const L=loc(x,z,r),p=L(-3.5,3.7);banner(n[0],p[0],p[1],r+.12,n==='茶館'?'#efe6cf':'#2f4d6b',n==='茶館'?'#2a211a':'#f1ead8')}
 for(const[x,z,r]of[[-94,-14.2,.2],[-89.2,-14.6,1.7]])put('teaset',x,z,r,{b:[1.2,2.0],bh:1});
 // 木柵庄
 at('village',({put,house,H,plaque})=>{house('house_tile',-96,-206,.1);house('house_thatch',-120,-194,1.0);house('house_thatch',-68,-204,-.5);house('shop',-60,-180,-PI/2);house('house_thatch',-124,-172,1.5);house('house_tile',-88,-160,PI);plaque('頂店',-60,H(-60,-180)+2.25,-180,-PI/2,1.66,.4,4.5);
  put('tower',-116,-152,.6,{b:[2.6,2.6],bh:9,far:500});put('hay',-134,-184,0,{r:1.2});put('stall_b',-76,-190,-.9,{b:[2.8,1.8],bh:2.5});put('tray',-104,-186,.3,{b:[3.6,1.5],bh:1});put('shrine',-110,-212,.5,{b:[1.7,1.5],bh:2});});
 {const v=site('village'),st=[];for(let a=-36;a<176;a+=6.05){if(Math.abs(a-45)<5.2||a>150)continue;const t=a*PI/180,x=v[0]+Math.cos(t)*42.5,z=v[1]+Math.sin(t)*42.5;st.push([x,z,-t+PI/2])}
 const im=new T.InstancedMesh(env.stake.g,mats.arch,st.length),m4=new T.Matrix4(),q=new T.Quaternion();st.forEach(([x,z,r],i)=>{q.setFromAxisAngle(V3(0,1,0),r);m4.compose(V3(x,H(x,z)-.1,z),q,V3(1,1,1));im.setMatrixAt(i,m4);box(x,z,4.5,.5,r,H(x,z)+2.4)});im.castShadow=im.receiveShadow=true;im.frustumCulled=false;scene.add(im);
 const gx=v[0]+Math.cos(PI/4)*42.5,gz=v[1]+Math.sin(PI/4)*42.5;put('gate',gx,gz,PI/4,{far:500});for(const k of[-1,1])circle(gx+Math.cos(PI/4)*2*k,gz-Math.sin(PI/4)*2*k,.35);Lm(gx,H(gx,gz)+3,gz);plaque('木柵',gx,H(gx,gz)+3.15,gz,PI/4,1.62,.46,.135);}
 // 下崙尾
 at('luenwei',({put,house})=>{house('house_thatch',-262,-190,.2);house('house_thatch',-278,-176,1.3);put('hay',-246,-194,0,{r:1.2});put('hay',-243,-190,1,{r:1.1,s:.8});put('tray',-270,-165,.2,{b:[3.6,1.5],bh:1});put('shrine',-236,-168,-.8,{b:[1.7,1.5],bh:2});});
 // 霧裡薛圳：《淡水廳志》「鯉魚山腳築陂」，在溪流轉彎處攔水，圳頭在右岸（埤腹）
 {const M=WORLD.main;let k=0;M.forEach((p,i)=>{if(Math.hypot(p[0]+390,p[1]-92)<Math.hypot(M[k][0]+390,M[k][1]-92))k=i});const p=M[k],a=M[k-1],b=M[k+1],l=Math.hypot(b[0]-a[0],b[1]-a[1]),tx=(b[0]-a[0])/l,tz=(b[1]-a[1])/l,nx=-tz,nz=tx,r=Math.atan2(-nz,nx);for(const s of[-1,1])put('weir',p[0]+nx*7.3*s,p[1]+nz*7.3*s,r+s*.06,{y:0,far:400,s:.82});const s=nz<0?1:-1,q=[p[0]+nx*s*15.6+tx*-1.5,p[1]+nz*s*15.6+tz*-1.5];put('sluice',q[0],q[1],r,{dy:-.1,b:[2.9,.7],bh:3})}
 // 番仔公館
 at('rent',({put,box,circle,deck,Lm,H})=>{const x=170,z=39,r=0,y=H(x,52);put('manor',x,z-2,r,{y,b:[8.9,4.9],far:460});box(x-5.6,z+2.6,3.7,6.3,0,y+4.2);box(x+5.6,z+2.6,3.7,6.3,0,y+4.2);for(const s of[-1,1]){box(x+s*3.05,z+6.6,3.1,.42,0,y+1.4);circle(x+s*1.38,z+6.6,.32,2.2)}deck(x,z+3.05,7.6,7,0,()=>y+.07);box(x+2.2,z+1.5,1.3,.85,0,y+.8);Lm(x-1.3,y+2.4,z+.7);Lm(x+1.3,y+2.4,z+.7)});
 // 指南宮
 at('temple',({put,house,box,circle,deck,Lm,H,plaque,f})=>{const x=259.5,z=40,r=-PI/2,y=H(x,z);put('temple',x,z,r,{far:700});box(x+.7,z,7.3,4.2,r,y+5.4);deck(x,z,9.55,7.15,r,()=>y+.47);deck(x-3.78,z,3.2,.6,r,()=>y+.30);deck(x-4.25,z,3.2,.6,r,()=>y+.15);box(x-1.95,z,2.1,.7,r,y+1.35);for(const k of[-4.55,4.55])circle(x-4.6,z+k,.1,5);circle(x-5.6,z,.65,1.2);for(const k of[-3.3,-1.35,1.35,3.3])circle(x-2.6,z+k,.16);Lm(x-2.8,y+2.5,z-2.3);Lm(x-2.8,y+2.5,z+2.3);plaque('指南宮',x,y+2.6,z,r,2.24,.47,2.83);{const q=f(x-5.6,z);spots.incense=[q[0],y+1.2,q[1]]}house('house_thatch',261,24.5,-.9);put('pavilion',246,32,.9,{far:400})});
 // 樟湖
 at('zhang',({put,house})=>{house('house_thatch',-117,211,.5);house('house_tile',-120,226,1.1);put('vat',-86.2,238.6,.2,{b:[4,3.6],bh:1});put('dyecloth',-84,226,.9,{b:[5.6,.5],bh:3});put('dyecloth',-82,232,.7,{b:[5.6,.5],bh:3});put('tray',-116,238,.5,{b:[3.6,1.5],bh:1});put('tray',-111,241,.5,{b:[3.6,1.5],bh:1});put('still',-106,246,2.9,{b:[3.2,1.9],bh:2});put('hay',-128,218,0,{r:1.2});});
 // 茶亭、草湳、內彎、頭廷溪
 at('pavil',({put})=>put('pavilion',-60,112,-1.4,{far:400}));
 at('caonan',({put,house})=>{house('house_thatch',30,376,.8);put('hay',46,382,0,{r:1.2});put('tray',49,373,1.2,{b:[3.6,1.5],bh:1})});
 {const n=s.neiwan;houseW('house_thatch',n[0]-4,n[1]-6,.5);put('tray',n[0]+5,n[1]-3,.3,{b:[3.6,1.5],bh:1});put('hay',n[0]+7,n[1]-8,0,{r:1.2});put('banana',n[0]-9,n[1]-3,1,{r:.25,s:1.2})}
 at('zoo',({put,house})=>{house('house_thatch',306,-268,-.6);put('hay',314,-258,0,{r:1.2})});
 {const n=s.summit;put('shrine',n[0]-6,n[1]+4,2.2,{b:[1.7,1.5],bh:2})}
 // 貓空壺穴
 // 貓空壺穴：岩盤交錯排在寬淺的溪床上，節理照正北方位擺，跟著溪床的坡度傾斜
 {const C=WORLD.creek,[i0,i1]=WORLD.rockbed;for(let i=i0,k=0;i<=i1;i+=3,k++){const p=C[i],a=C[i-2],b=C[i+2],l=Math.hypot(b[0]-a[0],b[1]-a[1]),tx=(b[0]-a[0])/l,tz=(b[1]-a[1])/l,sl=(a[2]-b[2])/l,sd=k%2?1:-1,e=k%3===2?.95:.56,x=p[0]-tz*sd*p[3]*e,z=p[1]+tx*sd*p[3]*e,q=.86+(k*7%5)*.07;if(pathDist(x,z)<3.4)continue;put('pothole'+(k>>1)%2,x,z,(k%4)<2?0:Math.PI,{y:p[2]-.13,s:q,far:180,n:V3(sl*tx,1,sl*tz).normalize()});deck(x,z,4.1*q,5.6*q,0,(u,v)=>p[2]-.13+.36*q-sl*(u*tx+v*tz)-.5*Math.max(0,Math.hypot(u/2.45,v/3.35)/q-.72))}}
 // 籬笆與香蕉
 for(const[k,L]of Object.entries({market:[[-74,-14,1.35],[-73.3,-17,1.35]],luenwei:[[-256,-196,.2],[-270,-196,.2]],caonan:[[24,380,.8]],zoo:[[300,-262,-.6]]}))at(k,({put})=>L.forEach(([x,z,r])=>put('fence',x,z,r,{b:[3,.2],bh:1.2})));
 for(const[k,L]of Object.entries({market:[[-74,-24],[-73,-27]],village:[[-126,-200],[-62,-210],[-128,-168]],luenwei:[[-284,-172],[-268,-196]],zhang:[[-126,232]],caonan:[[24,370]],rent:[[186,48]],zoo:[[312,-270]]}))at(k,({put})=>L.forEach(([x,z])=>put('banana',x,z,x*1.7,{r:.25,s:1.2})));
 // 木柵庄：頂店一帶已有店鋪，屋子沿著庄埕圍起來
 houseW('house_thatch',-206.5,-91,2.25);houseW('house_thatch',-150.5,-98.5,-1.75);houseW('house_tile',-168.5,-141.5,-.35);houseW('house_thatch',-216.5,-139,.75);
 // 屋邊的日常：水井、舂臼石磨、菜圃、晾衣竹篙。[種類, 屋的位置與朝向, 相對位置, 轉角]
 for(const[k,L]of Object.entries({village:[['well',-98,-187,0,0,0,.6],['vegplot',-120,-194,1.0,-6.4,.3,0],['mortar',-120,-194,1.0,2.3,3.5,.4],['laundry',-68,-204,-.5,-1.5,5.0,.1],['vegplot',-68,-204,-.5,6.4,.2,0],['vegplot',-124,-172,1.5,-6.5,.4,0],['laundry',-124,-172,1.5,-1.2,5.0,-.1],['mortar',-88,-160,PI,-2.4,4.1,.2]],
  luenwei:[['well',-268,-182,0,0,0,0],['vegplot',-262,-190,.2,6.4,.4,0],['laundry',-262,-190,.2,-1.8,5.1,0],['mortar',-278,-176,1.3,2.3,3.6,.3],['vegplot',-278,-176,1.3,-6.4,.2,0]],
  zhang:[['vegplot',-117,211,.5,-6.6,.2,0],['laundry',-117,211,.5,1.2,5.2,.1],['mortar',-120,226,1.1,-2.4,4.0,.3]],
  caonan:[],zoo:[['vegplot',306,-268,-.6,-6.4,.3,0],['laundry',306,-268,-.6,1.4,5.1,0],['well',306,-268,-.6,6.6,2.6,0]]}))
  at(k,({put,circle,box})=>{for(const[n,x,z,r,lx,lz,dr]of L){const[X,Z]=loc(x,z,r)(lx,lz),R=r+dr,q=loc(X,Z,R);if(n==='vegplot')put(n,X,Z,R,{b:[4.0,4.3],bh:.62,far:150});else{put(n,X,Z,R,{far:130});if(n==='well')circle(X,Z,.72,.7);else if(n==='mortar'){circle(X,Z,.34,.6);const p=q(1.15,0);circle(p[0],p[1],.44,.9)}else for(const e of[-1,1]){const p=q(e*1.75,0);circle(p[0],p[1],.16,2)}}}});
 put('vegplot',372.5,287.5,.3,{b:[4,4.3],bh:.62,far:150});
 // 橋：山路跨越溪澗之處
 const cr=[];for(const k in WORLD.paths){const p=WORLD.paths[k];for(const[c,w0]of[[WORLD.creek,1],[WORLD.rill,.62]]){let best=null;for(let i=1;i<p.length-1;i++){const[d,j]=P2(c,p[i][0],p[i][1]);if(d<c[j][3]*1.05&&(!best||d<best.d))best={d,i,j};else if(best&&d>c[j][3]*2){cr.push([p,best,c,w0]);best=null}}if(best)cr.push([p,best,c,w0])}}
 const done=[];for(const[p,b,c,w0]of cr){
  // 沿路細分找出真正跨溪心的一點，再往兩邊量到岸上，決定橋的中心與長度
  let bd=1e9,x=0,z=0,tx=0,tz=1;for(let i=Math.max(1,b.i-1);i<=Math.min(p.length-1,b.i+2);i++){const a=p[i-1],e=p[i],l=Math.hypot(e[0]-a[0],e[1]-a[1])||1;for(let k=0;k<12;k++){const X=lerp(a[0],e[0],k/12),Z=lerp(a[1],e[1],k/12),d=P2(c,X,Z)[0];if(d<bd){bd=d;x=X;z=Z;tx=(e[0]-a[0])/l;tz=(e[1]-a[1])/l}}}
  if(done.some(q=>Math.hypot(q[0]-x,q[1]-z)<14))continue;done.push([x,z]);const wl=c[P2(c,x,z)[1]][2],bank=s=>{for(let d=.5;d<9;d+=.25)if(H(x+tx*d*s,z+tz*d*s)>wl+.22)return d;return 5},f=bank(1),g=bank(-1),L=(f+g)/2+.9,sc=clamp(L/5.5,.62,1.25);x+=tx*(f-g)/2;z+=tz*(f-g)/2;const r=Math.atan2(tx,tz),y0=Math.max(wl+.15,(H(x+tx*L,z+tz*L)+H(x-tx*L,z-tz*L))/2)-.98*sc;put('bridge',x,z,r,{y:y0,s:sc,far:340});deck(x,z,2.1*sc,11.4*sc,r,(lx,lz)=>y0+sc*(1.0+.5*Math.cos(clamp(lz/sc/11,-.5,.5)*PI)))}
 // 營火：休息點
 for(const[k,x,z]of[['ferry',-6,-41],['village',-79.5,-172.5],['zhang',-102,232],['temple',243.5,49.5],['caonan',42,366],['luenwei',-252,-172],['rent',160,64]]){const[a,b]=F(k)(x,z);put('camp',a,b,0,{r:.55,rh:.5});spots.camps.push([a,H(a,b),b])}
 {const[x,z,lip,pool,tx,tz,hw]=WORLD.fall,r=Math.atan2(tx,tz),L=loc(x,z,r),B=(lx,lz,w,d,y)=>{const p=L(lx,lz);box(p[0],p[1],w,d,r,y);deck(p[0],p[1],w+.3,d+.3,r,u=>y+(lx?.16+.055*Math.max(0,Math.abs(lx+u)-hw):0))};put('fall',x,z,r,{y:pool,far:240});for(const q of[-1,1])B(q*(hw+2.3),-1.2,4.4,2.5,lip+.06);B(0,-1.45,hw*2,2.6,lip-.2)}
 for(const t of STELES){const f=t.id==='ferry'?2.2:t.x>200||t.z>0?-.6:.5;put('stele',t.x,t.z,f,{b:[1,.6],bh:1.8})}put('stele',MEADOW.x,MEADOW.z,.4,{b:[1,.6],bh:1.8,s:.8});
}
// 匾額
/** 布招：竹竿挑著一塊布，寫一個字 */
export function banner(t,x,z,rot,bg,fg){const c=document.createElement('canvas');c.width=128;c.height=192;const g=c.getContext('2d');g.fillStyle=bg;g.fillRect(0,0,128,192);g.globalAlpha=.10;g.fillStyle='#3a2a18';for(let i=0;i<64;i++)g.fillRect(0,i*3+(i%2),128,1);g.globalAlpha=1;g.fillStyle=fg;g.font='900 92px "Noto Serif TC","Songti TC",serif';g.textAlign='center';g.textBaseline='middle';g.fillText(t,64,98);const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=4;
 const y=H(x,z),pg_=new T.PlaneGeometry(.56,.84,4,6),q=pg_.attributes.position;for(let i=0;i<q.count;i++)q.setZ(i,Math.sin(q.getX(i)*9+q.getY(i)*3)*.03*(.5-q.getY(i)));pg_.computeVertexNormals();const m=new T.Mesh(pg_,toon({vertexColors:false,map:tx,side:T.DoubleSide},{key:'plq'}));m.position.set(x+Math.cos(rot)*.36,y+2.28,z-Math.sin(rot)*.36);m.rotation.y=rot;m.castShadow=true;scene.add(m);
 const G=[];for(const[r,h,X,Y,k]of[[.032,3.0,0,1.4,0],[.018,.82,.34,2.74,1]]){const p=new T.CylinderGeometry(r*.85,r,h,6);if(k)p.rotateZ(PI_/2);p.translate(X,Y,0);G.push(p)}for(const p of G){const n=p.attributes.position.count,a=new Float32Array(n*3);for(let i=0;i<n;i++)a.set([.55,.50,.26],i*3);p.setAttribute('color',new T.BufferAttribute(a,3));const s=new T.Mesh(p,mats.char);s.position.set(x,y,z);s.rotation.y=rot;s.castShadow=true;scene.add(s)}circle(x,z,.10,2)}
const PI_=Math.PI;
export function plaque(txt,x,y,z,rot,w,h,off){const c=document.createElement('canvas');c.width=512;c.height=Math.round(512*h/w);const g=c.getContext('2d');g.fillStyle='#d9c28e';g.fillRect(0,0,512,c.height);g.fillStyle='#2a211a';g.font=`900 ${Math.round(c.height*.74)}px "Noto Serif TC","Songti TC",serif`;g.textAlign='center';g.textBaseline='middle';const n=txt.length;[...txt].reverse().forEach((t,i)=>g.fillText(t,512*(i+.5)/n*.86+36,c.height*.53));const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;const m=new T.Mesh(new T.PlaneGeometry(w,h),toon({vertexColors:false,map:t},{key:'plq'}));m.position.set(x+Math.sin(rot)*off,y,z+Math.cos(rot)*off);m.rotation.y=rot;scene.add(m)}
// 遠處的房子換成簡化模型（面數約 1/10）
export let lodNear=62;export const setPropLod=v=>lodNear=v;
export function cullProps(p){for(const o of props){const d=Math.hypot(o.x-p.x,o.z-p.z),v=d<o.far;if(o.L){const n=d<lodNear+(o.m.visible?4:0);o.m.visible=v&&n;o.L.visible=v&&!n}else o.m.visible=v}}
export function finishProps(){flushMask()}
export {dome};
