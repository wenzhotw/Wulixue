// 共用：模型解包、材質、光霧、噪聲
import * as T from 'three';
import {WORLD,HEIGHT,COLOR,MASK} from '../assets/terrain.js';
import {ENV,CHARS,LEAVES} from '../assets/models.js';
import {HUMANS} from '../assets/humans.js';
export {T,WORLD};
export const V3=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,sm=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
export const angd=(a,b)=>{let d=(b-a)%(Math.PI*2);if(d>Math.PI)d-=Math.PI*2;if(d<-Math.PI)d+=Math.PI*2;return d};
export function rng(s){return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const b64=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer};
// 高度
export const N=WORLD.n,S=WORLD.size;const q16=new Uint16Array(b64(HEIGHT));
export const HT=new Float32Array(N*N);for(let i=0;i<N*N;i++)HT[i]=WORLD.hmin+q16[i]/65535*(WORLD.hmax-WORLD.hmin);
export function H(x,z){const u=clamp((x/S+.5)*(N-1),0,N-1.001),v=clamp((z/S+.5)*(N-1),0,N-1.001),i=u|0,j=v|0,a=u-i,b=v-j,p=j*N+i;return (HT[p]*(1-a)+HT[p+1]*a)*(1-b)+(HT[p+N]*(1-a)+HT[p+N+1]*a)*b}
export function nrm(x,z,e=1.2){return V3(H(x-e,z)-H(x+e,z),2*e,H(x,z-e)-H(x,z+e)).normalize()}
// 全域 uniform
export const U={uTime:{value:0},uSun:{value:V3(0,1,0)},uFogA:{value:new T.Color()},uFogB:{value:new T.Color()},uFogD:{value:.0016},uMist:{value:.3},uWarm:{value:0},uPlayer:{value:V3()},uNoise:{value:null},uHt:{value:null},uCol:{value:null},uMask:{value:null},uNight:{value:0},uWind:{value:1}};
const loadImg=u=>new Promise((r,j)=>{const i=new Image();i.onload=()=>r(i);i.onerror=j;i.src=u});
export const tex={};export let grad;
export async function loadTextures(aniso){
 const mk=async(u,srgb)=>{const t=new T.Texture(await loadImg(u));t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t};
 [tex.color,tex.mask,tex.leaf]=await Promise.all([mk(COLOR,true),mk(MASK,false),mk(LEAVES,true)]);tex.color.flipY=tex.mask.flipY=false;
 // 高度貼圖（頂點內手動內插）
 tex.h=new T.DataTexture(HT,N,N,T.RedFormat,T.FloatType);tex.h.needsUpdate=true;
 const nd=new Uint8Array(N*N*4),e=S/(N-1);for(let j=0;j<N;j++)for(let i=0;i<N;i++){const p=j*N+i,a=HT[j*N+Math.max(0,i-1)]-HT[j*N+Math.min(N-1,i+1)],b=HT[Math.max(0,j-1)*N+i]-HT[Math.min(N-1,j+1)*N+i],l=1/Math.hypot(a,2*e,b);nd.set([(a*l*.5+.5)*255,(2*e*l*.5+.5)*255,(b*l*.5+.5)*255,255],p*4)}
 tex.n=new T.DataTexture(nd,N,N);tex.n.magFilter=T.LinearFilter;tex.n.minFilter=T.LinearMipmapLinearFilter;tex.n.generateMipmaps=true;tex.n.needsUpdate=true;
 // 可平鋪筆觸噪聲：R 低頻 G 中頻 B 細筆觸
 const M=256,nz=new Uint8Array(M*M*4),R=rng(9),ly=(k)=>{const g=new Float32Array(k*k).map(()=>R());return(x,y)=>{x*=k;y*=k;const i=x|0,j=y|0,a=x-i,b=y-j,u=a*a*(3-2*a),v=b*b*(3-2*b),q=(m,n)=>g[(n%k)*k+m%k];return(q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v}};
 const L=[4,8,16,32,64,128].map(ly),st=ly(128);for(let j=0;j<M;j++)for(let i=0;i<M;i++){const x=i/M,y=j/M;nz.set([255*(L[0](x,y)*.5+L[1](x,y)*.27+L[2](x,y)*.15+L[3](x,y)*.08),255*(L[2](x,y)*.5+L[3](x,y)*.3+L[4](x,y)*.2),255*(L[4](x,y)*.5+L[5](x,y)*.5),255*st(x,y)],(j*M+i)*4)}
 tex.noise=new T.DataTexture(nz,M,M);tex.noise.wrapS=tex.noise.wrapT=T.RepeatWrapping;tex.noise.magFilter=T.LinearFilter;tex.noise.minFilter=T.LinearMipmapLinearFilter;tex.noise.generateMipmaps=true;tex.noise.needsUpdate=true;
 const gd=new Uint8Array(128);for(let i=0;i<128;i++){const x=i/127;gd[i]=255*(.10+.42*sm(.40,.56,x)+.48*sm(.56,.86,x))}
 grad=new T.DataTexture(gd,128,1,T.RedFormat);grad.magFilter=grad.minFilter=T.LinearFilter;grad.needsUpdate=true;
 U.uNoise.value=tex.noise;U.uHt.value=tex.h;U.uCol.value=tex.color;U.uMask.value=tex.mask;
}
export const HGLSL=`uniform highp sampler2D uHt;float hAt(vec2 p){vec2 u=clamp((p/${S.toFixed(1)}+.5)*${(N-1).toFixed(1)},0.,${(N-1.001).toFixed(3)});ivec2 i=ivec2(u);vec2 f=u-vec2(i);float a=texelFetch(uHt,i,0).r,b=texelFetch(uHt,i+ivec2(1,0),0).r,c=texelFetch(uHt,i+ivec2(0,1),0).r,d=texelFetch(uHt,i+ivec2(1,1),0).r;return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);}`;
export const FOG=`uniform vec3 uSun,uFogA,uFogB;uniform float uFogD,uMist,uWarm,uNight;
vec3 aerial(vec3 c,vec3 rel,float wy){float d=length(rel);vec3 dir=rel/max(d,.001);float s=pow(max(dot(dir,uSun),0.),5.);vec3 fc=mix(uFogA,uFogB,s*.85);
 float f=1.-exp(-pow(d*uFogD,1.3));f=clamp(f+uMist*exp(-max(wy,0.)*.055)*(1.-exp(-d*.009)),0.,.97);return mix(c,fc,f);}
vec3 grade(vec3 c){float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,.88);c=mix(c*vec3(.97,1.,1.05),c*vec3(1.035,1.01,.95),smoothstep(.15,.7,l));return clamp(c,0.,1.);}`;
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
  if(o.fade)s.fragmentShader=s.fragmentShader.replace('#include <map_fragment>','{float dn=fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))));if(dn>smoothstep(1.6,4.2,length(vRel)))discard;}\n#include <map_fragment>');
  s.fragmentShader=s.fragmentShader.replace('#include <fog_fragment>','gl_FragColor.rgb=grade(aerial(gl_FragColor.rgb,vRel,vWY));');
 };
 m.customProgramCacheKey=()=>o.key||JSON.stringify([o.wind,o.w0,o.brush,o.rim]);return m}
export const toon=(p={},o={})=>patch(new T.MeshToonMaterial({gradientMap:grad,vertexColors:true,...p}),o);
export const mats={};
export function makeMats(){mats.prop=toon({},{brush:1});mats.char=toon({},{rim:.55});mats.leaf=toon({map:tex.leaf,alphaTest:.32,side:T.DoubleSide},{wind:.22,fade:1,key:'leaf',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')});mats.trunk=toon({},{wind:.22,brush:1});mats.low=toon({map:tex.leaf,alphaTest:.45,side:T.DoubleSide},{wind:.16,w0:1,fade:1,key:'low',frag:f=>f.replace('#include <normal_fragment_begin>','vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')})}
// 解包
function unpack(P){const b=b64(P.data),o={};for(const e of P.meta){const r={n:e.n,p:e.p,t:e.t};if(e.v){const g=new T.BufferGeometry(),i16=new Int16Array(b,e.op,e.v*4),f=new Float32Array(e.v*3);for(let i=0;i<e.v;i++)for(let k=0;k<3;k++)f[i*3+k]=i16[i*4+k]*e.s;
  g.setAttribute('position',new T.BufferAttribute(f,3));const n8=new Int8Array(b,e.on,e.v*4),nn=new Int8Array(e.v*4);nn.set(n8);g.setAttribute('normal',new T.BufferAttribute(nn,4,true));
  const c8=new Uint8Array(b,e.oc,e.v*4),c=new Uint8Array(e.v*4);for(let i=0;i<e.v*4;i++)c[i]=i%4==3?255:Math.round(255*Math.pow(c8[i]/255,2.2));g.setAttribute('color',new T.BufferAttribute(c,4,true));
  if(e.ou!=null){const u=new Uint8Array(b,e.ou,e.v*2),uu=new Float32Array(e.v*2);for(let i=0;i<e.v*2;i++)uu[i]=u[i]/255;g.setAttribute('uv',new T.BufferAttribute(uu,2))}
  g.setIndex(new T.BufferAttribute(new Uint16Array(b,e.oi,e.i).slice(),1));g.computeBoundingSphere();g.computeBoundingBox();r.g=g}o[e.n]=r}return o}
export const env=unpack(ENV),chr=unpack(CHARS);
// 蒙皮人物：骨頭名稱和舊的分段模型一樣，動作程式不用改。建模時手臂是張開的，由 _in 骨頭收回身側
const PAR={hip:null,torso:'hip',head:'torso',queue:'head',armL:'torso',armR:'torso',foreL:'armL',foreR:'armR',legL:'hip',legR:'hip',shinL:'legL',shinR:'legR'},ARM_IN=.33,hum={};
let hbuf;function humanData(name){if(hum[name])return hum[name];hbuf||(hbuf=b64(HUMANS.data));const M=HUMANS.meta[name],b=hbuf,sp=new T.Sphere(V3(0,.9,0),1.7);
 const g=M.lod.map(e=>{const n=e.v,g=new T.BufferGeometry(),A=(k,a,s,q)=>g.setAttribute(k,new T.BufferAttribute(a,s,q));
  const i16=new Int16Array(b,e.op,n*4),f=new Float32Array(n*3);for(let i=0;i<n;i++)for(let k=0;k<3;k++)f[i*3+k]=i16[i*4+k]*M.s;A('position',f,3);A('normal',new Int8Array(b,e.on,n*4).slice(),4,true);
  const c8=new Uint8Array(b,e.oc,n*4),c=new Uint8Array(n*4);for(let i=0;i<n*4;i++)c[i]=i%4===3?255:Math.round(255*Math.pow(c8[i]/255,2.2));A('color',c,4,true);A('skinIndex',new Uint8Array(b,e.os,n*4).slice(),4);A('skinWeight',new Uint8Array(b,e.ow,n*4).slice(),4,true);
  // 表情：0 閉眼、1 說話時嘴角牽動，只存有動到的頂點
  if(e.m){g.morphTargetsRelative=true;g.morphAttributes.position=e.m.map(([k,oi,od])=>{const a=new Float32Array(n*3),ix=new Uint16Array(b,oi,k),d=new Int16Array(b,od,k*3);for(let i=0;i<k;i++)for(let q=0;q<3;q++)a[ix[i]*3+q]=d[i*3+q]*M.s;return new T.BufferAttribute(a,3)})}
  g.setIndex(new T.BufferAttribute(new Uint16Array(b,e.oi,e.i).slice(),1));g.boundingSphere=sp.clone();return g});return hum[name]={g,p:M.p}}
function buildHuman(name,mat){const{g,p}=humanData(name),root=new T.Group(),B=HUMANS.bones,parts={root},skin=[],rest={};B.forEach((n,i)=>{const o=new T.Bone();o.name=n;parts[n]=o;const q=p[i],par=PAR[n],pi=par?p[B.indexOf(par)]:[0,0,0];o.position.set(q[0]-pi[0],q[1]-pi[1],q[2]-pi[2]);rest[n]=o.position.clone();skin[i]=o});
 for(const s of['L','R']){const n='arm'+s,o=new T.Bone();o.name=n+'_in';parts[o.name]=o;parts[n].add(o);skin[B.indexOf(n)]=o}
 for(const n of B){const par=PAR[n];(par?(parts[par+'_in']||parts[par]):root).add(parts[n])}
 root.updateMatrixWorld(true);const sk=new T.Skeleton(skin);
 // 三級精細度共用一副骨架，依距離切換
 const lod=g.map((q,i)=>{const m=new T.SkinnedMesh(q,mat);m.castShadow=true;m.boundingSphere=q.boundingSphere.clone();m.bind(sk,new T.Matrix4());m.visible=i===0;root.add(m);return m});
 parts.armL_in.rotation.z=-ARM_IN;parts.armR_in.rotation.z=ARM_IN;for(const n of B)parts[n].userData.rest=rest[n];
 const u=root.userData;u.parts=parts;u.human=true;u.lod=lod;u.lv=0;u.seed=Math.random()*9;u.next=1+u.seed*.4;
 u.setLod=i=>{if(i!==u.lv){lod[u.lv].visible=false;lod[i].visible=true;u.lv=i}};
 u.face=(t,talk)=>{const f=lod[0].morphTargetInfluences;if(!f)return;if(t>u.next+.16)u.next=t+1.8+Math.random()*3.6;const k=(t-u.next)/.16;f[0]=k>0&&k<1?Math.sin(k*Math.PI)**.7:0;const m=talk?Math.max(0,Math.sin(t*11+u.seed)*.55+Math.sin(t*17.3)*.45):0;f[1]+=(m-f[1])*.35};
 return root}
// 以名稱組出具關節的角色
export function build(name,mat=mats.char){if(HUMANS.meta[name])return buildHuman(name,mat);const parts={},root=new T.Group();for(const k in chr){if(k!==name&&!k.startsWith(name+'.'))continue;const e=chr[k];let o;if(k===name)o=root;else{o=e.g?new T.Mesh(e.g,k.endsWith('.glow')?glowMat():mat):new T.Group();if(e.g)o.castShadow=true;o.position.set(...e.t);o.userData.rest=o.position.clone()}parts[k===name?'root':k.slice(name.length+1)]=o}
 for(const k in chr)if(k.startsWith(name+'.')){const e=chr[k];(e.p===name?root:parts[e.p.slice(name.length+1)]).add(parts[k.slice(name.length+1)])}
 root.userData.parts=parts;return root}
let gm;export const glowMat=()=>gm||(gm=patch(new T.MeshBasicMaterial({color:0xffe9a8}),{key:'glow'}));
