// 共用：模型解包、材質、光霧、噪聲
import * as T from 'three';
import {WORLD,HEIGHT,COLOR,MASK} from '../assets/terrain.js';
import {ENV,LEAVES,ARCH} from '../assets/models.js';
import {HUMANS} from '../assets/humans.js';
import {FAUNA} from '../assets/fauna.js';
export {T,WORLD};
export const V3=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,sm=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
export const angd=(a,b)=>{let d=(b-a)%(Math.PI*2);if(d>Math.PI)d-=Math.PI*2;if(d<-Math.PI)d+=Math.PI*2;return d};
export function rng(s){return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const b64=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer};
// 還原 blender/squeeze.py 整理過的頂點資料：n 筆、每筆 s 個、每個 w 位元組
function dec(b,o,n,s,w){const u=new Uint8Array(b,o,n*s*w),r=w===2?new Uint16Array(n*s):new Uint8Array(n*s),m=w===2?65535:255;let p=0;for(let c=0;c<s;c++){let v=0;if(w===2){for(let i=0,k=c;i<n;i++,k+=s){const z=u[p+i]<<8|u[p+n+i];v=v+((z>>>1)^-(z&1))&m;r[k]=v}p+=n*2}else{for(let i=0,k=c;i<n;i++,k+=s){const z=u[p+i];v=v+((z>>>1)^-(z&1))&m;r[k]=v}p+=n}}return r}
const I16=a=>new Int16Array(a.buffer),I8=a=>new Int8Array(a.buffer),posA=(b,o,n,k)=>{const q=I16(dec(b,o,n,3,2)),f=new Float32Array(n*3);for(let i=0;i<n*3;i++)f[i]=q[i]*k;return new T.BufferAttribute(f,3)},nrmA=(b,o,n)=>{const q=I8(dec(b,o,n,3,1)),r=new Int8Array(n*4);for(let i=0;i<n;i++){r[i*4]=q[i*3];r[i*4+1]=q[i*3+1];r[i*4+2]=q[i*3+2]}return new T.BufferAttribute(r,4,true)},idxA=(b,o,n)=>new T.BufferAttribute(dec(b,o,n,1,2),1);
// 高度
export const N=WORLD.n,S=WORLD.size;const q16=dec(b64(HEIGHT),0,N*N,1,2);
export const HT=new Float32Array(N*N);for(let i=0;i<N*N;i++)HT[i]=WORLD.hmin+q16[i]/65535*(WORLD.hmax-WORLD.hmin);
export function H(x,z){const u=clamp((x/S+.5)*(N-1),0,N-1.001),v=clamp((z/S+.5)*(N-1),0,N-1.001),i=u|0,j=v|0,a=u-i,b=v-j,p=j*N+i;return (HT[p]*(1-a)+HT[p+1]*a)*(1-b)+(HT[p+N]*(1-a)+HT[p+N+1]*a)*b}
// 山路整平：沿路每公尺取樣，縱剖面平滑後把路面與兩側緩緩帶過去，陡坡不再打滑；近水處保留原地形
export const PATHS=[];{const M=N*N,bd=new Float32Array(M).fill(99),bh=new Float32Array(M),bw=new Float32Array(M),wet=(x,z)=>{let k=1;for(const[a,q]of[[WORLD.main,2.2],[WORLD.creek,0],[WORLD.rill,0]])for(const p of a){const D=Math.hypot(p[0]-x,p[1]-z);if(q){const d=D-p[3]*q;if(d<9)k=Math.min(k,sm(1,8,d))}else if(D<p[3]*1.7+1)k=Math.min(k,sm(p[3]*1.1,p[3]*1.45+.4,D))}return k};
 for(const k in WORLD.paths){const P=WORLD.paths[k],s=[];for(let i=1;i<P.length;i++){const[a,b]=[P[i-1],P[i]],l=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.max(1,Math.round(l));for(let j=0;j<n;j++)s.push([lerp(a[0],b[0],j/n),lerp(a[1],b[1],j/n)])}s.push(P[P.length-1].slice(0,2));const h=s.map(p=>H(p[0],p[1])),n=s.length;
  s.forEach((p,i)=>{let a=0,w=0;for(let j=-20;j<=20;j++){const q=Math.exp(-j*j/98),t=clamp(i+j,0,n-1);a+=h[t]*q;w+=q}const e=sm(0,12,Math.min(i,n-1-i));p[2]=lerp(h[i],a/w,e);p[3]=wet(p[0],p[1])});
  s.forEach((p,i)=>{const a=s[Math.max(0,i-1)],b=s[Math.min(n-1,i+1)];p[4]=Math.atan2(b[0]-a[0],b[1]-a[1]);p[5]=Math.abs(b[2]-a[2])/Math.max(.1,Math.hypot(b[0]-a[0],b[1]-a[1]));const u=(p[0]/S+.5)*(N-1),v=(p[1]/S+.5)*(N-1),c=S/(N-1);for(let y=Math.max(0,Math.ceil(v-4));y<=Math.min(N-1,v+4);y++)for(let x=Math.max(0,Math.ceil(u-4));x<=Math.min(N-1,u+4);x++){const d=Math.hypot(x-u,y-v)*c,m=y*N+x;if(d<bd[m]){bd[m]=d;bh[m]=p[2];bw[m]=p[3]}}});PATHS.push({k,s})}
 for(let i=0;i<M;i++)if(bd[i]<7)HT[i]=lerp(HT[i],bh[i],(1-sm(1.7,6.8,bd[i]))*bw[i])}
export function nrm(x,z,e=1.2){return V3(H(x-e,z)-H(x+e,z),2*e,H(x,z-e)-H(x,z+e)).normalize()}
// 全域 uniform
export const U={uTime:{value:0},uSun:{value:V3(0,1,0)},uFogA:{value:new T.Color()},uFogB:{value:new T.Color()},uFogD:{value:.0016},uMist:{value:.3},uWarm:{value:0},uPlayer:{value:V3()},uSee:{value:new T.Vector4(0,0,1,0)},uSeeK:{value:0},uNoise:{value:null},uHt:{value:null},uCol:{value:null},uMask:{value:null},uNight:{value:0},uRain:{value:0},uWind:{value:1}};
const loadImg=u=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r(i);i.onerror=j;i.src=u});
export const tex={};export let grad;let archK=1;export const setArchTex=k=>archK=k;let nearK='.45,1.15';export const setNear=k=>nearK=k;
export async function loadTextures(aniso){
 const mk=async(u,srgb)=>{const t=new T.Texture(await loadImg(u));t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t};
 [tex.color,tex.mask,tex.leaf]=await Promise.all([mk(COLOR,true),mk(MASK,false),mk(LEAVES,true)]);tex.color.flipY=tex.mask.flipY=false;
 // 建築材質：一張圖切成 16 層貼圖陣列，各層獨立重複與縮圖，整座聚落共用一個材質
 {const i=await loadImg(ARCH),n=512,k=archK<1?256:n,c=document.createElement('canvas');c.width=c.height=k;const g=c.getContext('2d',{willReadFrequently:true}),d=new Uint8Array(k*k*4*16);g.imageSmoothingQuality='high';for(let l=0;l<16;l++){g.drawImage(i,l%4*n,(l>>2)*n,n,n,0,0,k,k);d.set(g.getImageData(0,0,k,k).data,k*k*4*l)}
  const t=tex.arch=new T.DataArrayTexture(d,k,k,16);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=aniso;t.needsUpdate=true}
 for(const n in FAUNA.meta)faunaData(n);await Promise.all(Object.values(fau).map(f=>f.ready));
 // 高度貼圖（頂點內手動內插）
 tex.h=new T.DataTexture(HT,N,N,T.RedFormat,T.FloatType);tex.h.needsUpdate=true;
 const nd=new Uint8Array(N*N*4),e=S/(N-1);for(let j=0;j<N;j++)for(let i=0;i<N;i++){const p=j*N+i,a=HT[j*N+Math.max(0,i-1)]-HT[j*N+Math.min(N-1,i+1)],b=HT[Math.max(0,j-1)*N+i]-HT[Math.min(N-1,j+1)*N+i],l=1/Math.hypot(a,2*e,b);nd.set([(a*l*.5+.5)*255,(2*e*l*.5+.5)*255,(b*l*.5+.5)*255,255],p*4)}
 tex.n=new T.DataTexture(nd,N,N);tex.n.magFilter=T.LinearFilter;tex.n.minFilter=T.LinearMipmapLinearFilter;tex.n.generateMipmaps=true;tex.n.needsUpdate=true;
 // 可平鋪筆觸噪聲：R 低頻 G 中頻 B 細筆觸
 const M=256,nz=new Uint8Array(M*M*4),R=rng(9),ly=(k)=>{const g=new Float32Array(k*k).map(()=>R());return(x,y)=>{x*=k;y*=k;const i=x|0,j=y|0,a=x-i,b=y-j,u=a*a*(3-2*a),v=b*b*(3-2*b),q=(m,n)=>g[(n%k)*k+m%k];return(q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v}};
 const L=[4,8,16,32,64,128].map(ly),st=ly(128);for(let j=0;j<M;j++)for(let i=0;i<M;i++){const x=i/M,y=j/M;nz.set([255*(L[0](x,y)*.5+L[1](x,y)*.27+L[2](x,y)*.15+L[3](x,y)*.08),255*(L[2](x,y)*.5+L[3](x,y)*.3+L[4](x,y)*.2),255*(L[4](x,y)*.5+L[5](x,y)*.5),255*st(x,y)],(j*M+i)*4)}
 tex.noise=new T.DataTexture(nz,M,M);tex.noise.wrapS=tex.noise.wrapT=T.RepeatWrapping;tex.noise.magFilter=T.LinearFilter;tex.noise.minFilter=T.LinearMipmapLinearFilter;tex.noise.generateMipmaps=true;tex.noise.needsUpdate=true;
 tex.det=groundDetail(aniso);
 const gd=new Uint8Array(128);for(let i=0;i<128;i++){const x=i/127;gd[i]=255*(.10+.42*sm(.40,.56,x)+.48*sm(.56,.86,x))}
 grad=new T.DataTexture(gd,128,1,T.RedFormat);grad.magFilter=grad.minFilter=T.LinearFilter;grad.needsUpdate=true;
 U.uNoise.value=tex.noise;U.uHt.value=tex.h;U.uCol.value=tex.color;U.uMask.value=tex.mask;
}
// 近地細節：R 手繪草叢筆觸，G 土面碎石與踩痕；四公尺一循環，遠處由縮圖自然淡掉
function groundDetail(aniso){const n=512,R=rng(21),mk=(f)=>{const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d',{willReadFrequently:true});g.fillStyle='#808080';g.fillRect(0,0,n,n);g.lineCap='round';f((x,y,h)=>{for(const a of[-n,0,n])for(const b of[-n,0,n]){if(x+a<-60||x+a>n+60||y+b<-60||y+b>n+60)continue;g.setTransform(1,0,0,1,x+a,y+b);h(g)}});g.setTransform(1,0,0,1,0,0);return g.getImageData(0,0,n,n).data};
 const gr=mk(put=>{for(let i=0;i<620;i++){const x=R()*n,y=R()*n,k=5+R()*5|0,v=[],t=R();for(let j=0;j<k;j++)v.push([(R()-.5)*9,(R()-.5)*22,-10-R()*20,R()]);put(x,y,g=>{for(const[a,b,l,q]of v){const w=t<.5?60+q*50:140+q*62;g.strokeStyle=`rgba(${w},${w},${w},.55)`;g.lineWidth=1.6+q*1.6;g.beginPath();g.moveTo(a,0);g.quadraticCurveTo(a+b*.25,l*.6,a+b,l);g.stroke()}})}});
 const di=mk(put=>{for(let i=0;i<150;i++){const x=R()*n,y=R()*n,r=14+R()*34,a=R()*3,w=R()<.5?104:150;put(x,y,g=>{g.rotate(a);g.fillStyle=`rgba(${w},${w},${w},.16)`;g.beginPath();g.ellipse(0,0,r,r*.55,0,0,7);g.fill()})}for(let i=0;i<520;i++){const x=R()*n,y=R()*n,r=1+R()*R()*6,a=R()*3,q=R();put(x,y,g=>{g.rotate(a);g.fillStyle='rgba(58,58,58,.45)';g.beginPath();g.ellipse(r*.18,r*.3,r*1.1,r*.8,0,0,7);g.fill();const w=140+q*70;g.fillStyle=`rgba(${w},${w},${w},.8)`;g.beginPath();g.ellipse(0,0,r,r*.7,0,0,7);g.fill()})}});
 // 岩壁：厚層砂岩夾薄層灰黑色頁岩（木柵一帶的大寮層、南港層），b 是明暗，a 是砂岩或頁岩
 const rk=(()=>{const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d',{willReadFrequently:true}),B=[];let y=0;for(const[t,sh]of[[128,0],[11,1],[34,0],[7,1],[92,0],[20,1],[58,0],[6,1],[18,0],[9,1],[129,0]]){B.push([y,t,sh]);y+=t}
  const wob=(x,k)=>Math.sin(x/n*6.2832*2+k)*3.4+Math.sin(x/n*6.2832*5+k*2.3)*2.2+Math.sin(x/n*6.2832*13+k*4.1)*1.6+Math.sin(x/n*6.2832*31+k*7.7)*.9;
  B.forEach(([y0,t,sh],i)=>{const nx=(i+1)%B.length;for(let x=0;x<n;x++){const a=y0+(i?wob(x,i):0),b=y0+t+(nx?wob(x,nx):0);const q=g.createLinearGradient(0,a,0,b);if(sh){q.addColorStop(0,'#460000');q.addColorStop(.35,'#6c0000');q.addColorStop(1,'#740000')}else{q.addColorStop(0,'#c4ff00');q.addColorStop(Math.min(.2,7/t),'#94ff00');q.addColorStop(.6,'#84ff00');q.addColorStop(Math.max(.75,1-10/t),'#74ff00');q.addColorStop(1,'#48ff00')}g.fillStyle=q;g.fillRect(x,a,1.5,b-a+1)}});
  // 節理：砂岩層裡近乎垂直的裂縫，把厚層切成大塊
  B.forEach(([y0,t,sh],i)=>{const m=sh?0:t<40?6:4;let x=R()*n;for(let j=0;j<m;j++){x+=n/m*(.6+R()*.8);const X=x%n,k=(R()-.5)*t*.35;for(const o of[-n,0,n]){g.strokeStyle='rgba(38,255,0,.85)';g.lineWidth=1.4+R()*2.2;g.beginPath();g.moveTo(X+o,y0+2);g.lineTo(X+o+k*.4+(R()-.5)*6,y0+t*.5);g.lineTo(X+o+k,y0+t-1);g.stroke();g.strokeStyle='rgba(196,255,0,.35)';g.lineWidth=1.6;g.beginPath();g.moveTo(X+o+3,y0+3);g.lineTo(X+o+3+k,y0+t-3);g.stroke()}}
   if(sh)for(let j=0;j<4;j++){const Y=y0+t*(j+.5)/4;g.strokeStyle=R()<.5?'rgba(30,0,0,.6)':'rgba(120,0,0,.5)';g.lineWidth=1;g.beginPath();for(let q=0;q<=n;q+=8)g.lineTo(q,Y+wob(q,i+j*.3)*.6);g.stroke()}});
  for(let i=0;i<260;i++){const X=R()*n,Y=R()*n,r=5+R()*R()*34,h=r*(.25+R()*.4),up=R()<.5;for(const o of[-n,0,n])for(const p of[-n,0,n]){g.fillStyle=up?'rgba(190,255,0,.13)':'rgba(60,255,0,.15)';g.beginPath();for(let k=0;k<7;k++){const a=k/7*6.283,q=.7+((i*7+k*13)%10)*.05;g.lineTo(X+o+Math.cos(a)*r*q,Y+p+Math.sin(a)*h*q)}g.fill()}}const d=g.getImageData(0,0,n,n).data;for(let i=0;i<n*n;i++)d[i*4]=clamp(d[i*4]+(R()-.5)*26,0,255);return d})();
 const d=new Uint8Array(n*n*4);for(let i=0;i<n*n*4;i+=4){d[i]=gr[i];d[i+1]=di[i];d[i+2]=rk[i];d[i+3]=rk[i+1]}const t=new T.DataTexture(d,n,n);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=aniso;t.needsUpdate=true;return t}
export const HGLSL=`uniform highp sampler2D uHt;float hAt(vec2 p){vec2 u=clamp((p/${S.toFixed(1)}+.5)*${(N-1).toFixed(1)},0.,${(N-1.001).toFixed(3)});ivec2 i=ivec2(u);vec2 f=u-vec2(i);float a=texelFetch(uHt,i,0).r,b=texelFetch(uHt,i+ivec2(1,0),0).r,c=texelFetch(uHt,i+ivec2(0,1),0).r,d=texelFetch(uHt,i+ivec2(1,1),0).r;return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);}`;
export const FOG=`uniform vec3 uSun,uFogA,uFogB;uniform float uFogD,uMist,uWarm,uNight,uRain,uSeeK;uniform vec4 uSee;
vec3 aerial(vec3 c,vec3 rel,float wy){if(uRain>.01){float g=dot(c,vec3(.3,.59,.11));c=mix(c,mix(vec3(g),c,.80)*vec3(.80,.84,.86),uRain*.75);}float d=length(rel);vec3 dir=rel/max(d,.001);float s=pow(max(dot(dir,uSun),0.),5.);vec3 fc=mix(uFogA,uFogB,s*.85);
 float f=1.-exp(-pow(d*uFogD,1.3));f=clamp(f+uMist*exp(-max(wy,0.)*.055)*(1.-exp(-d*.009)),0.,.97);return mix(c,fc,f);}
vec3 grade(vec3 c){float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,.88);c=mix(c*vec3(.97,1.,1.05),c*vec3(1.035,1.01,.95),smoothstep(.15,.7,l));return clamp(c,0.,1.);}`;
// 雲影：大片陰影隨風掃過山谷，低畫質關閉
let CLOUD='';export const setClouds=v=>CLOUD=v?'{vec2 cw=(vRel.xz+cameraPosition.xz)*.0021+uTime*vec2(.0036,.0015);float cs=smoothstep(.47,.60,texture2D(uNoise,cw).r);gl_FragColor.rgb*=1.-cs*vec3(.20,.17,.12)*(1.-uNight)*(1.-uWarm);}':'';
// 將所有材質接上同一套空氣透視、筆觸與風
export function patch(m,o={}){
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,U,o.uniforms||{});
  s.vertexShader='varying vec3 vRel;varying float vWY;uniform float uTime,uWind;uniform vec3 uPlayer;'+(o.vpars||'')+'\n'+s.vertexShader;
  if(o.wind)s.vertexShader=s.vertexShader.replace('#include <project_vertex>',`
   #ifdef USE_INSTANCING
   vec3 ip=instanceMatrix[3].xyz;
   #else
   vec3 ip=vec3(0.);
   #endif
   float wk=${o.wind.toFixed(3)}*uWind*smoothstep(0.,3.,transformed.y+${(o.w0||0).toFixed(2)});
   transformed.x+=wk*(sin(uTime*1.1+ip.x*.21+ip.z*.13)*.5+sin(uTime*2.7+position.y*1.7+position.x*2.+ip.z)*.22);
   transformed.z+=wk*(sin(uTime*.9+ip.z*.19)*.35+sin(uTime*3.1+position.x*2.3+ip.x)*.2);
   #include <project_vertex>`);
  if(o.vert)s.vertexShader=o.vert(s.vertexShader);
  s.vertexShader=s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\n vRel=transpose(mat3(viewMatrix))*mvPosition.xyz;vWY=cameraPosition.y+vRel.y;');
  s.fragmentShader='varying vec3 vRel;varying float vWY;uniform float uTime;uniform sampler2D uNoise;'+FOG+(o.fpars||'')+'\n'+s.fragmentShader;
  if(o.brush)s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   {vec3 w=vRel+cameraPosition;float b=texture2D(uNoise,w.xz*.23+w.y*vec2(.19,.27)).g*.6+texture2D(uNoise,vec2(w.x+w.z,w.y*2.2)*.55).b*.4;diffuseColor.rgb*=.80+b*.42;}`);
  if(o.rim)s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`{float r=1.-max(dot(normalize(vViewPosition),normal),0.);outgoingLight+=diffuseColor.rgb*pow(r,2.6)*${o.rim.toFixed(2)}*(1.-uNight*.6);}\n#include <opaque_fragment>`);
  if(o.frag)s.fragmentShader=o.frag(s.fragmentShader);
  if(o.fade)s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>','{float dn=fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))));if(dn>smoothstep('+(o.fade===1?'1.6,4.2':o.fade)+',length(vRel)))discard;}\n#include <map_fragment>');
  // 提筆時，鏡頭到目標之間、墨圈裡的草淡掉
  if(o.see)s.fragmentShader=s.fragmentShader.replace('#include <alphatest_fragment>','#include <alphatest_fragment>\n {float sl=length(vRel),hs=smoothstep(.958,.988,dot(vRel/max(sl,.01),uSee.xyz))*smoothstep(uSee.w-.2,uSee.w-.9,sl)*uSeeK;if(fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))))<hs*.86)discard;}');
  s.fragmentShader=s.fragmentShader.replace('#include <fog_fragment>',CLOUD+'gl_FragColor.rgb=grade(aerial(gl_FragColor.rgb,vRel,vWY));');
 };
 m.customProgramCacheKey=()=>o.key||JSON.stringify([o.wind,o.w0,o.brush,o.rim]);return m}
export const toon=(p={},o={})=>patch(new T.MeshToonMaterial({gradientMap:grad,vertexColors:true,...p}),o);
export const mats={};
// 建築：頂點色存染色×環境遮蔽（除以 2），alpha 存材質層
const archMat=()=>patch(new T.MeshToonMaterial({gradientMap:grad,vertexColors:true}),{key:'arch',fade:nearK&&'.28,.72',uniforms:{uArr:{value:tex.arch}},vpars:'attribute vec2 auv;varying vec2 vA;',vert:v=>v.replace('#include <begin_vertex>','#include <begin_vertex>\n vA=auv/1024.;'),fpars:'uniform highp sampler2DArray uArr;varying vec2 vA;',
 frag:f=>f.replace('#include <color_fragment>',`float ly_=floor(vColor.a*255.+.5);vec3 tx_=texture(uArr,vec3(vA,ly_)).rgb,wg_=vec3(0.);diffuseColor.rgb*=tx_*vColor.rgb*2.;if(uNight>.02&&abs(ly_-12.)<.5){vec2 q=fract(vA);float l=dot(tx_,vec3(.3,.59,.11));wg_=(q.x>.735&&q.y>.52?tx_*vec3(1.5,.62,.30)*1.3:vec3(1.,.52,.20)*(1.-smoothstep(.02,.16,l))*.52)*uNight;}{vec3 w=vRel+cameraPosition;float b=texture2D(uNoise,w.xz*.11+w.y*vec2(.13,.17)).r;diffuseColor.rgb*=.90+b*.20;}`).replace('#include <opaque_fragment>','outgoingLight+=wg_;\n#include <opaque_fragment>')});
export function makeMats(){mats.arch=archMat();mats.prop=toon({},{brush:1,fade:nearK,key:'prop'});mats.char=toon({},{rim:.55});mats.leaf=toon({map:tex.leaf,alphaTest:.32,side:T.DoubleSide},{wind:.22,fade:1,key:'leaf',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});mats.trunk=toon({},{wind:.22,key:'trunk',fade:'1.1,2.9',frag:f=>f.replace('#include <color_fragment>',`#include <color_fragment>
   {vec3 w=vRel+cameraPosition;float u=dot(w.xz,vec2(1.,.62));float k=texture2D(uNoise,vec2(u*.62+w.y*.05,w.y*.10)).g*.62+texture2D(uNoise,vec2(u*1.7,w.y*.31)).b*.38;float mo=smoothstep(.56,.70,texture2D(uNoise,w.xz*.17+w.y*.21).g);diffuseColor.rgb*=mix(.52,1.42,smoothstep(.30,.68,k));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.36,.17),mo*.30);}`)});mats.low=toon({map:tex.leaf,alphaTest:.45,side:T.DoubleSide},{wind:.16,w0:1,fade:1,key:'low',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')})}
// 解包
const G22=Uint8Array.from({length:256},(_,i)=>Math.round(255*Math.pow(i/255,2.2)));
function unpack(P){const b=b64(P.data),o={};for(const e of P.meta){const r={n:e.n,p:e.p,t:e.t};if(e.v){const g=new T.BufferGeometry(),n=e.v,arc=e.oa!=null;g.setAttribute('position',posA(b,e.op,n,e.s));g.setAttribute('normal',nrmA(b,e.on,n));
  const s=arc?4:3,q=dec(b,e.oc,n,s,1),c=new Uint8Array(n*4);for(let i=0;i<n;i++){for(let k=0;k<3;k++)c[i*4+k]=G22[q[i*s+k]];c[i*4+3]=arc?q[i*4+3]:255}g.setAttribute('color',new T.BufferAttribute(c,4,true));
  if(arc){g.setAttribute('auv',new T.BufferAttribute(I16(dec(b,e.oa,n,2,2)),2));r.arch=true}
  if(e.ou!=null){const u=dec(b,e.ou,n,2,1),uu=new Float32Array(n*2);for(let i=0;i<n*2;i++)uu[i]=u[i]/255;g.setAttribute('uv',new T.BufferAttribute(uu,2))}
  g.setIndex(idxA(b,e.oi,e.i));g.computeBoundingSphere();g.computeBoundingBox();r.g=g}o[e.n]=r}return o}
export const env=unpack(ENV);
// 蒙皮人物：手繪貼圖＋三級精細度，一人一個材質。建模時手臂是張開的，由 _in 骨頭收回身側
const PAR={hip:null,torso:'hip',head:'torso',queue:'head',armL:'torso',armR:'torso',foreL:'armL',foreR:'armR',legL:'hip',legR:'hip',shinL:'legL',shinR:'legR'},hum={};
let hbuf,texK=1,texA=4;export const setHumanTex=k=>texK=k; // 低畫質時貼圖縮小
const humTex=u=>{const t=new T.Texture();t.colorSpace=T.SRGBColorSpace;t.flipY=false;t.anisotropy=texA;const i=new Image();i.onload=()=>{if(texK<1){const c=document.createElement('canvas');c.width=i.width*texK|0;c.height=i.height*texK|0;const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(i,0,0,c.width,c.height);t.image=c}else t.image=i;t.needsUpdate=true};i.src=u;return t};
// 兩段式明暗：皮膚暗部偏暖、布料暗部偏冷，交界帶一點血色。頂點色的 alpha 是材質遮罩（1 皮膚、.5 頭髮、0 布料）
const HTOON=`#ifdef USE_GRADIENTMAP
 uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance(vec3 n,vec3 l){float d=dot(n,l),sk=smoothstep(.75,.95,vColor.a),hr=smoothstep(.2,.45,vColor.a)*(1.-sk),k=smoothstep(-.05,.17,d),b=k*(1.-k)*4.;vec3 sh=mix(vec3(.30,.31,.42),vec3(.50,.33,.31),sk);
 vec3 h=normalize(l+normalize(mat3(viewMatrix)*-vRel));float s=pow(max(dot(n,h),0.),22.)*hr*.35;return mix(sh,vec3(.92+.10*smoothstep(.45,.95,d)),k)+vec3(.10,.015,-.01)*b*(.35+sk)+s;}`;
const humMat=(t,o={})=>patch(new T.MeshToonMaterial({map:t,gradientMap:grad,vertexColors:!o.face,side:o.face?T.FrontSide:T.DoubleSide,shadowSide:T.BackSide,...(o.face?{transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2}:{})}),{rim:o.face?0:.42,key:o.face?'hface':o.tint?'humanT':'human',uniforms:o.tint?{uTint:{value:new T.Color(o.tint)}}:{},vpars:o.face?'':'varying float vSl;',vert:o.face?null:v=>v.replace('#include <skinning_vertex>',`#include <skinning_vertex>\n vSl=0.;${['armL','armR','foreL','foreR'].map(n=>HUMANS.bones.indexOf(n)).map(k=>`vSl+=dot(skinWeight,vec4(equal(ivec4(skinIndex+.5),ivec4(${k}))));`).join('')}`),fpars:(o.face?'':'varying float vSl;')+(o.tint?'uniform vec3 uTint;':''),frag:f=>{f=f.replace('#include <gradientmap_pars_fragment>',o.face?HTOON.replaceAll('vColor.a','1.'):HTOON);if(!o.face)f=f.replace('#include <color_fragment>','#include <color_fragment>\n if(!gl_FrontFacing){if(vSl<.6)discard;diffuseColor.rgb*=vec3(.40,.38,.42);}');return o.tint?f.replace('#include <color_fragment>','#include <color_fragment>\n {float k=(1.-smoothstep(.05,.25,vColor.a))*(1.-smoothstep(.24,.40,diffuseColor.r-diffuseColor.b));diffuseColor.rgb=mix(diffuseColor.rgb,uTint*(dot(diffuseColor.rgb,vec3(.35,.5,.15))*1.55+.10),k*.74);}'):f}});
function humanData(name){if(hum[name])return hum[name];hbuf||(hbuf=b64(HUMANS.data));const M=HUMANS.meta[name],b=hbuf,sp=new T.Sphere(V3(0,.9,0),1.7),pos=(o,n)=>posA(b,o,n,M.s);
 const g=M.lod.map(e=>{const n=e.v,g=new T.BufferGeometry(),A=(k,a,s,q)=>g.setAttribute(k,new T.BufferAttribute(a,s,q));g.setAttribute('position',pos(e.op,n));g.setAttribute('normal',nrmA(b,e.on,n));A('uv',dec(b,e.ou,n,2,2),2,true);A('color',dec(b,e.oc,n,4,1),4,true);A('skinIndex',dec(b,e.os,n,4,1),4);A('skinWeight',dec(b,e.ow,n,4,1),4,true);g.setIndex(idxA(b,e.oi,e.i));g.boundingSphere=sp.clone();return g});
 // 五官貼片：眼 4 格 × 嘴 4 格，只換 UV，不用變形
 const f=M.face,fp=pos(f.op,f.v),fn=nrmA(b,f.on,f.v),fu=dec(b,f.ou,f.v,2,2),fi=idxA(b,f.oi,f.i),fc={};
 const face=(e,m)=>{const k=e*4+m;if(fc[k])return fc[k];const u=new Float32Array(f.v*2);for(let i=0;i<f.v;i++){const x=fu[i*2]/65535,y=fu[i*2+1]/65535;if(i<f.e){u[i*2]=((e&1)+.004+x*.992)*.5;u[i*2+1]=((e>>1)+.004+y*.992)*.4}else{u[i*2]=(m+.01+x*.98)*.25;u[i*2+1]=.8+(.01+y*.98)*.2}}const q=new T.BufferGeometry();q.setAttribute('position',fp);q.setAttribute('normal',fn);q.setAttribute('uv',new T.BufferAttribute(u,2));q.setIndex(fi);q.boundingSphere=new T.Sphere(V3(0,.1,0),.3);return fc[k]=q};
 return hum[name]={g,p:M.p,a:M.a,sc:M.sc,face,mat:humMat(humTex(M.tex)),fmat:humMat(humTex(M.ftex),{face:1}),hand:M.hand}}
const tinted=new Map();
function buildHuman(name,tint){const{g,p,a,sc,face,mat:mat0,fmat,hand}=humanData(name),mat=tint?tinted.get(name+tint)||tinted.set(name+tint,humMat(mat0.map,{tint})).get(name+tint):mat0,root=new T.Group(),B=HUMANS.bones,parts={root},skin=[],rest={};B.forEach((n,i)=>{const o=new T.Bone();o.name=n;parts[n]=o;const q=p[i],par=PAR[n],pi=par?p[B.indexOf(par)]:[0,0,0];o.position.set(q[0]-pi[0],q[1]-pi[1],q[2]-pi[2]);rest[n]=o.position.clone();skin[i]=o});
 for(const s of['L','R']){const n='arm'+s,o=new T.Bone();o.name=n+'_in';parts[o.name]=o;parts[n].add(o);skin[B.indexOf(n)]=o}
 for(const n of B){const par=PAR[n];(par?(parts[par+'_in']||parts[par]):root).add(parts[n])}
 root.updateMatrixWorld(true);const sk=new T.Skeleton(skin);
 // 三級精細度共用一副骨架，依距離切換
 const lod=g.map((q,i)=>{const m=new T.SkinnedMesh(q,mat);m.castShadow=true;m.boundingSphere=q.boundingSphere.clone();m.bind(sk,new T.Matrix4());m.visible=i===0;root.add(m);return m});const fm=new T.Mesh(face(0,0),fmat);fm.renderOrder=1;parts.head.add(fm);
 parts.armL_in.rotation.z=-a;parts.armR_in.rotation.z=a;for(const n of B)parts[n].userData.rest=rest[n];root.scale.setScalar(sc);
 const u=root.userData;u.parts=parts;u.human=true;u.lod=lod;u.lv=0;u.sc=sc;u.hand=hand;u.fore=p[B.indexOf('foreR')];u.seed=Math.random()*9;u.next=1+u.seed*.4;
 u.setLod=i=>{if(i!==u.lv){lod[u.lv].visible=false;lod[i].visible=true;u.lv=i}};
 // 眨眼：半、閉、半；說話：依節奏換嘴形；talk=2 是笑眼
 u.face=(t,talk)=>{if(t>u.next+.20)u.next=t+1.8+Math.random()*3.6;const k=t-u.next,e=k>0&&k<.20?(k>.05&&k<.14?2:1):talk===2?3:0;let m=0;if(talk===1){const w=Math.sin(t*11+u.seed)*.6+Math.sin(t*17.3)*.5;m=w>.55?2:w>.1?1:w>-.12?3:0}const q=face(e,m);if(fm.geometry!==q)fm.geometry=q};
 return root}
// 動物：依真實比例放樣的蒙皮模型，三級精細度；明暗交界偏暖，毛尖帶逆光
const fau={};let fbuf;const FTOON=HTOON.replaceAll('vColor.a','0.').replace('vec3(.30,.31,.42)','vec3(.36,.33,.38)');
export const fauMat=t=>patch(new T.MeshToonMaterial({map:t,gradientMap:grad,vertexColors:true,side:T.DoubleSide}),{rim:.5,key:'fauna',frag:f=>f.replace('#include <gradientmap_pars_fragment>',FTOON)});
function faunaData(name){if(fau[name])return fau[name];fbuf||(fbuf=b64(FAUNA.data));const M=FAUNA.meta[name],b=fbuf,sp=new T.Sphere(V3(0,M.h*.5,0),M.h*1.9),g=M.lod.map(e=>{const n=e.v,g=new T.BufferGeometry(),A=(k,a,s,q)=>g.setAttribute(k,new T.BufferAttribute(a,s,q)),co=dec(b,e.oc,n,4,1);for(let i=3;i<n*4;i+=4)co[i]=255;g.setAttribute('position',posA(b,e.op,n,M.s));g.setAttribute('normal',nrmA(b,e.on,n));A('uv',dec(b,e.ou,n,2,2),2,true);A('color',co,4,true);A('skinIndex',dec(b,e.os,n,4,1),4);A('skinWeight',dec(b,e.ow,n,4,1),4,true);g.setIndex(idxA(b,e.oi,e.i));g.boundingSphere=sp.clone();return g});
 const t=new T.Texture();t.colorSpace=T.SRGBColorSpace;t.flipY=false;t.anisotropy=4;const r=fau[name]={g,M,t,mat:null};r.ready=loadImg(M.tex).then(i=>{if(texK<1){const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(i,0,0,256,256);i=c}t.image=i;t.needsUpdate=true});return r}
function buildFauna(name,mat){const F=faunaData(name),{g,M}=F,root=new T.Group(),B=FAUNA.bones,parts={root},skin=[];F.mat||(F.mat=fauMat(F.t));B.forEach((n,i)=>{const o=new T.Bone(),q=M.p[i],par=FAUNA.par[n],pi=par?M.p[B.indexOf(par)]:[0,0,0];o.name=n;o.position.set(q[0]-pi[0],q[1]-pi[1],q[2]-pi[2]);o.userData.rest=o.position.clone();o.userData.at=q;parts[n]=o;skin[i]=o});for(const n of B)(FAUNA.par[n]?parts[FAUNA.par[n]]:root).add(parts[n]);root.updateMatrixWorld(true);
 const sk=new T.Skeleton(skin),lod=g.map((q,i)=>{const m=new T.SkinnedMesh(q,mat===mats.char||!mat?F.mat:mat(F.t));m.castShadow=true;m.boundingSphere=q.boundingSphere.clone();m.bind(sk,new T.Matrix4());m.visible=i===0;root.add(m);return m});
 const u=root.userData;u.parts=parts;u.fauna=name;u.lod=lod;u.lv=0;u.sc=M.sc;u.h=M.h;u.len=M.len;root.scale.setScalar(M.sc);u.setLod=i=>{if(i!==u.lv){lod[u.lv].visible=false;lod[i].visible=true;u.lv=i}};return root}
// 以名稱組出具關節的角色
export function build(name,mat=mats.char,tint){if(HUMANS.meta[name])return buildHuman(name,tint);return buildFauna(name,mat)}
let gm;export const glowMat=()=>gm||(gm=patch(new T.MeshBasicMaterial({color:0xffe9a8}),{key:'glow'}));
