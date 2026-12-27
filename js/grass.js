// 草：近處的草叢、野花、水田秧苗，以及中距離的草叢。
// 每叢的位置、高矮、顏色都在 CPU 算好存進環形的格子，玩家走進新的一格才補那幾格；看不到的格子不送去畫。
// 明暗、影子、霧都在頂點算完，片段著色器只輸出顏色，草葉互相遮擋也不怕。
import {H, S, T, U, clamp, rng} from './core.js';
import {FOG, clouds, tex} from './mat.js';
import {scene} from './land.js';
import {ground, maskData, tier} from './groundcache.js';
import {PAL} from './groundpaint.js';
import {onView} from './terrain.js';
import {trodden} from './trodden.js';

const st = (a, b, x) => {
  x = (x - a) / (b - a);
  x = x < 0 ? 0 : x > 1 ? 1 : x;
  return x * x * (3 - 2 * x);
};
// 各畫質：格子邊長、最遠、每格最多幾叢（密度分三級：全部、遠一點、最遠）、近處葉片數
const CFG = [
  {cell: 3, reach: 24, rn: 6, rm: 13, per: 60, k1: 34, k2: 17, nb: 4, bold: 1.3, fl: 0, tus: 0, cap: [1400, 2400, 2600, 0]},
  {cell: 3, reach: 35, rn: 8.5, rm: 19, per: 80, k1: 40, k2: 17, nb: 5, bold: 1.15, fl: 7, tus: 112, cap: [2600, 3200, 3800, 2600]},
  {cell: 3, reach: 46, rn: 13, rm: 27, per: 88, k1: 48, k2: 22, nb: 7, bold: 1, fl: 10, tus: 170, cap: [5200, 7000, 7600, 7000]}
];
let gm; // 地面資訊：顏色、離路水房樹的遠近
const cut = {k: 1}; // 每格畫幾成；叢的順序是低差異序列，只畫前面幾成也還是均勻的

// ---- 一塊環形的格子場
class Field {
  constructor(o) {
    Object.assign(this, o);
    const n = (this.n = 2 * Math.ceil(o.reach / o.cell) + 4),
      m = n * n;
    this.P = new Float32Array(m * o.per * 4);
    this.B = new Uint8Array(m * o.per * 12);
    this.C = new Uint16Array(m * 3); // 三級密度各到第幾叢
    this.kx = new Int32Array(m).fill(1e9);
    this.kz = new Int32Array(m).fill(1e9);
    this.y = new Float32Array(m * 2);
    this.sph = new T.Sphere();
    this.key = new Float64Array(8).fill(NaN);
    this.made = 0;
  }
  slot(i, j) {
    const n = this.n;
    return (((j % n) + n) % n) * n + (((i % n) + n) % n);
  }
  // 補格：先補近的，超過時間就留到下一幀；一次缺太多（傳送、剛進遊戲）就全部補完
  fill(cx, cz, ms) {
    const {cell, reach} = this,
      R = Math.ceil(reach / cell) + 1,
      i0 = Math.floor(cx / cell),
      j0 = Math.floor(cz / cell),
      t0 = performance.now();
    if (this.done === i0 * 65536 + j0) return false;
    const L = [];
    for (let j = j0 - R; j <= j0 + R; j++)
      for (let i = i0 - R; i <= i0 + R; i++) {
        const k = this.slot(i, j);
        if (this.kx[k] === i && this.kz[k] === j) continue;
        const d = Math.hypot((i + 0.5) * cell - cx, (j + 0.5) * cell - cz);
        if (d < reach + cell * 1.5) L.push([d, i, j, k]);
      }
    const all = L.length > this.n * this.n * 0.3;
    L.sort((a, b) => a[0] - b[0]);
    let n = 0;
    for (const [, i, j, k] of L) {
      if (!all && n && performance.now() - t0 > ms) break;
      this.kx[k] = i;
      this.kz[k] = j;
      this.gen(this, i, j, k);
      n++;
    }
    this.made += n;
    if (n === L.length) this.done = i0 * 65536 + j0;
    return n > 0;
  }
  // 依相機挑出看得到的格子，把要畫的叢抄進各級的緩衝
  pick(cam, fr, force) {
    const {cell, reach, per, L} = this,
      p = cam.position,
      e = cam.matrixWorld.elements,
      K = this.key,
      put = (i, v) => ((v = Math.round(v)), K[i] === v ? 0 : ((K[i] = v), 1)),
      // 鏡頭挪了一點五公尺、或轉了四度，才需要重挑
      moved =
        put(0, p.x / 1.5) +
        put(1, p.y / 3) +
        put(2, p.z / 1.5) +
        put(3, e[8] * 14) +
        put(4, e[9] * 8) +
        put(5, e[10] * 14) +
        put(6, cam.fov / 4 + cam.aspect * 16) +
        put(7, cut.k * 20);
    if (!force && !moved) return;
    for (const l of L) l.n = 0;
    const R = Math.ceil(reach / cell) + 1,
      i0 = Math.floor(p.x / cell),
      j0 = Math.floor(p.z / cell),
      s = this.sph,
      hd = cell * 0.71;
    for (let j = j0 - R; j <= j0 + R; j++)
      for (let i = i0 - R; i <= i0 + R; i++) {
        const k = this.slot(i, j);
        if (this.kx[k] !== i || this.kz[k] !== j || !this.C[k * 3]) continue;
        const x = (i + 0.5) * cell,
          z = (j + 0.5) * cell,
          y0 = this.y[k * 2],
          y1 = this.y[k * 2 + 1],
          d = Math.hypot(x - p.x, z - p.z) - hd;
        if (d > reach) continue;
        s.center.set(x, (y0 + y1) / 2, z);
        s.radius = hd + (y1 - y0) / 2 + 1.2 + Math.max(0, d) * 0.07; // 多留一點，鏡頭小轉不必重抄
        if (!fr.intersectsSphere(s)) continue;
        let q = 0;
        while (q < L.length - 1 && d >= L[q].to) q++;
        const l = L[q],
          c = Math.ceil(this.C[k * 3 + l.lv] * cut.k),
          m = Math.min(c, l.cap - l.n);
        if (m <= 0) continue;
        const a = k * per;
        l.P.set(this.P.subarray(a * 4, (a + m) * 4), l.n * 4);
        l.B.set(this.B.subarray(a * 12, (a + m) * 12), l.n * 12);
        l.n += m;
      }
    for (const l of L) {
      l.mesh.geometry.instanceCount = l.n;
      l.mesh.visible = l.n > 0;
      if (!l.n) continue;
      for (const [b, w] of [
        [l.bp, 4],
        [l.bb, 12]
      ]) {
        b.clearUpdateRanges();
        b.addUpdateRange(0, l.n * w);
        b.needsUpdate = true;
      }
    }
  }
  // 掛一級模型：geo 是單叢的葉片，to 以內用它，lv 是密度級
  lod(geo, mat, to, lv, cap) {
    const g = new T.InstancedBufferGeometry(),
      P = new Float32Array(cap * 4),
      B = new Uint8Array(cap * 12),
      bp = new T.InstancedInterleavedBuffer(P, 4),
      bb = new T.InstancedInterleavedBuffer(B, 12);
    bp.setUsage(T.DynamicDrawUsage);
    bb.setUsage(T.DynamicDrawUsage);
    for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]);
    g.setIndex(geo.index);
    g.setAttribute('iP', new T.InterleavedBufferAttribute(bp, 4, 0));
    ['iA', 'iB', 'iC'].forEach((k, i) => g.setAttribute(k, new T.InterleavedBufferAttribute(bb, 4, i * 4, true)));
    g.instanceCount = 0;
    const mesh = new T.Mesh(g, mat);
    mesh.frustumCulled = false;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    this.L.push({mesh, to, lv, cap, P, B, bp, bb, n: 0});
    return mesh;
  }
  L = [];
}

// ---- 材質：全部在頂點算
const LIT = `
#include <common>
#include <packing>
#include <lights_pars_begin>
vec3 vViewPosition;
#include <shadowmap_pars_fragment>
#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
uniform mat4 directionalShadowMatrix[NUM_DIR_LIGHT_SHADOWS];
#endif
// 和卡通材質同一套受光：階調曲線、天光地光、燈籠；thru 是逆光時透過葉片的光
vec3 lit(vec3 p,vec3 n,vec3 view,float thru){
 vec4 mv=viewMatrix*vec4(p,1.);vViewPosition=-mv.xyz;float x=dot(n,uSun)*.5+.5,sh=1.;vec3 l=vec3(0.);
#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
 if(receiveShadow){DirectionalLightShadow s=directionalLightShadows[0];sh=getShadow(directionalShadowMap[0],s.shadowMapSize,s.shadowIntensity,s.shadowBias,s.shadowRadius,directionalShadowMatrix[0]*vec4(p+n*.04,1.));}
#endif
#if NUM_DIR_LIGHTS > 0
 l+=directionalLights[0].color*sh*(.1+.42*smoothstep(.4,.56,x)+.48*smoothstep(.56,.86,x)+thru*pow(max(dot(view,uSun),0.),3.)*.55);
#endif
#if NUM_HEMI_LIGHTS > 0
 l+=mix(hemisphereLights[0].groundColor,hemisphereLights[0].skyColor,.5*n.y+.5);
#endif
#if NUM_POINT_LIGHTS > 0
 vec3 q=pointLights[0].position-mv.xyz;float d=length(q);l+=pointLights[0].color*getDistanceAttenuation(d,pointLights[0].distance,pointLights[0].decay)*.8;
#endif
 return l*RECIPROCAL_PI;}
vec3 fin(vec3 c,vec3 rel,float wy,float cs){c=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));return grade(aerial(c*(1.-cs*vec3(.20,.17,.12)),rel,wy));}`;
const mat = (name, defs, body) =>
  Object.assign(
    new T.ShaderMaterial({
      lights: true,
      side: T.DoubleSide,
      defines: defs,
      uniforms: {...T.UniformsUtils.clone(T.UniformsLib.lights), ...U},
      vertexShader: `attribute vec4 iP,iA,iB,iC;varying vec3 vC;uniform float uTime,uWind;uniform vec3 uPlayer;uniform sampler2D uNoise;${FOG}${LIT}
float cloud(vec2 p){${clouds() ? 'return smoothstep(.47,.60,textureLod(uNoise,p*.0021+uTime*vec2(.0036,.0015),0.).r)*(1.-uNight)*(1.-uWarm);' : 'return 0.;'}}
// 提筆時擋在中間的草讓開；貼著鏡頭的草收起來
float room(vec3 rel,float d){float k=smoothstep(1.1,3.2,d);if(uSeeK>.01){vec3 r=rel+vec3(0.,.25,0.);float l=length(r);k*=1.-.70*uSeeK*smoothstep(.950,.985,dot(r/l,uSee.xyz))*smoothstep(uSee.w+1.2,uSee.w+.2,l);}return k;}
void sway(inout vec3 p,vec3 root,float t,float h,float s){
 float g=sin(uTime*1.5+root.x*.11+root.z*.07)*.5+.5,w=(g*.20+sin(uTime*3.4+s*20.+root.x)*.06)*t*t*h*uWind;p.x+=w;p.z+=w*.45;
 vec2 a=root.xz+p.xz-uPlayer.xz;float d=length(a),k=(1.-smoothstep(.25,1.05,d))*t*step(abs(root.y-uPlayer.y),1.6);p.xz+=a/max(d,.05)*k*.42;p.y*=1.-k*.5;}
${body}`,
      fragmentShader: 'varying vec3 vC;void main(){gl_FragColor=vec4(vC,1.);}'
    }),
    {customProgramCacheKey: () => name}
  );
// 草葉：position 是 (左右, 沿葉高, 第幾片)，aB 是 (離叢心, 方向, 傾斜, 高矮)
const BLADE = `attribute vec4 aB;
void main(){vec3 root=iP.xyz,rel=root-cameraPosition;float d=length(rel),fd=iC.z*REACH,k=(1.-smoothstep(fd*.78,fd,d))*room(rel,d);
#ifdef NEARR
 if(position.z>2.5)k*=1.-smoothstep(NEARR*.62,NEARR*.96,d);
#endif
#ifdef TUS
 k*=smoothstep(TUS*.45,TUS*.95,d);
#endif
 vC=vec3(0.);if(k<.03){gl_Position=vec4(2.,2.,2.,1.);return;}
 float t=position.y,h=iA.a*1.2*aB.w*k,sp=iC.w*2.,a=aB.y+iP.w,le=aB.z*sp;vec2 dir=vec2(cos(a),sin(a));
 vec3 n=vec3(iC.x*2.-1.,0.,iC.y*2.-1.);n.y=sqrt(max(.05,1.-dot(n.xz,n.xz)));
 vec2 v=normalize(rel.xz),s1=vec2(-dir.y,dir.x),s2=vec2(-v.y,v.x);if(dot(s1,s2)<0.)s1=-s1;vec2 sd=normalize(mix(s1,s2,.6));
 float w=iB.a*.10*(1.+d*WIDEN)*(t<.01?BASE:1.)*mix(.5,1.,k);
 vec3 p=vec3(dir*(aB.x*sp+le*h*t*t),0.).xzy;p.y=h*(t-.22*le*le*t*t)-(t<.01?.05:0.);p.xz+=sd*position.x*w;p.y-=dot(p.xz,n.xz)/n.y;
 sway(p,root,t,h,iP.w);
 vec3 c0=iA.rgb*iA.rgb,c1=iB.rgb*iB.rgb;float g=sin(uTime*1.5+root.x*.11+root.z*.07)*.5+.5;
 vec3 c=mix(c0*.64,c1,t*(.40+.60*t))*(1.+position.x*.07+g*t*.10);
 vec3 q=root+p;vC=fin(c*lit(root+vec3(0.,h*.5,0.),n,rel/d,t),q-cameraPosition,q.y,cloud(root.xz));gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}`;
// 野花：aB 是 (哪個部位, 第幾朵, 角度, 半徑)；部位 0 莖、1 葉、2 花瓣、3 花心
const BLOOM = `attribute vec4 aB;
void main(){vec3 root=iP.xyz,rel=root-cameraPosition;float d=length(rel),fd=iC.z*REACH,k=(1.-smoothstep(fd*.7,fd,d))*room(rel,d),ty=floor(iC.w*255./16.+.1),nf=mod(iC.w*255.,16.);
 vC=vec3(0.);if(k<.03||(aB.x<.5||aB.x>1.5)&&aB.y>nf-.5){gl_Position=vec4(2.,2.,2.,1.);return;}
 float h=iA.a*k,r=iB.a*.08*k,a=iP.w+aB.y*2.399,hb=h*(1.-.17*aB.y)*(1.+.25*fract(iP.w*7.+aB.y*.37));vec2 dir=vec2(cos(a),sin(a));vec3 n=vec3(iC.x*2.-1.,0.,iC.y*2.-1.);n.y=sqrt(max(.05,1.-dot(n.xz,n.xz)));
 vec3 head=vec3(dir.x*h*.30*(.4+aB.y*.5),hb,dir.y*h*.30*(.4+aB.y*.5)),p,c,v=rel/d,lf=iA.rgb*iA.rgb,pt=iB.rgb*iB.rgb;vec2 s2=normalize(vec2(-v.z,v.x));float t=position.y;
 if(aB.x<.5){p=head*vec3(t*t,t,t*t);p.xz+=s2*position.x*.0045*(1.+d*.16);c=lf*(.55+.4*t);}
 else if(aB.x<1.5){float b=aB.z+iP.w,l=.30*(h+.06);vec2 e=vec2(cos(b),sin(b));p=vec3(e.x*l*t,(.10+.16*sin(t*2.6))*l*2.2,e.y*l*t);p.xz+=vec2(-e.y,e.x)*position.x*l*.30;c=lf*(.75+.5*t);t*=.4;}
 else{vec3 up=normalize(vec3(-v.x*.75,.85,-v.z*.75)),sx=normalize(cross(up,vec3(-s2.y,0.,s2.x)+vec3(1e-3))),sy=cross(sx,up);float ca=cos(aB.z+iP.w),sa=sin(aB.z+iP.w);
  if(ty>3.5){float e=aB.z,u=sin(e)*.5+.5;p=head+vec3(s2.x,0.,s2.y)*cos(e)*r*.36*(1.15-.75*u);p.y+=(u-.12)*r*5.2;p.xz+=dir*u*u*r*1.6;c=pt*(.70+.32*u);}
  else{p=head+(sx*ca+sy*sa)*r*aB.w+up*(1.-aB.w)*-r*.18;c=aB.x>2.5?(ty>.5&&ty<1.5||ty>2.5?vec3(.93,.88,.62):pt*vec3(1.05,.86,.55)):pt*(.82+.26*aB.w);}t=1.;}
 p.y-=dot(p.xz,n.xz)/n.y*step(aB.x,1.5);sway(p,root,t,h,iP.w);vec3 q=root+p;
 vC=fin(c*lit(root+vec3(0.,h,0.),n,v,t*.6),q-cameraPosition,q.y,cloud(root.xz));gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}`;

// ---- 單叢的葉片：nb 片，seg 3 表示每片五個頂點（彎的），1 表示三個頂點
function blades(nb, seg, seed) {
  const R = rng(seed),
    P = [],
    A = [],
    I = [];
  for (let b = 0; b < nb; b++) {
    const k = P.length / 3,
      a = b * 2.399 + R() * 0.9,
      q = [0.02 + R() * 0.11, a, 0.24 + R() * 0.52, b ? 0.55 + R() * 0.45 : 1],
      put = (x, t) => {
        P.push(x, t, b);
        A.push(...q);
      };
    put(-1, 0);
    put(1, 0);
    if (seg > 1) {
      put(-0.86, 0.5);
      put(0.86, 0.5);
      put(0, 1);
      I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4);
    } else {
      put(0, 1);
      I.push(k, k + 1, k + 2);
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(P, 3));
  g.setAttribute('aB', new T.Float32BufferAttribute(A, 4));
  g.setIndex(I);
  return g;
}
function bloom(nf, rim) {
  const P = [],
    A = [],
    I = [],
    v = (x, y, ...a) => {
      P.push(x, y, 0);
      A.push(...a);
      return P.length / 3 - 1;
    };
  for (let f = 0; f < nf; f++) {
    I.push(v(0, 0, 0, f, 0, 0), v(-1, 1, 0, f, 0, 0), v(1, 1, 0, f, 0, 0));
    const c = v(0, 0, 3, f, 0, 0),
      e = [];
    for (let i = 0; i < rim; i++) e.push(v(0, 0, 2, f, (i / rim) * 6.2832, rim > 6 && i & 1 ? 0.74 : 1));
    for (let i = 0; i < rim; i++) I.push(c, e[i], e[(i + 1) % rim]);
  }
  for (let l = 0; l < 3; l++) {
    const b = l * 2.1 + 0.4;
    I.push(v(-1, 0.12, 1, 0, b, 0), v(1, 0.12, 1, 0, b, 0), v(0, 1, 1, 0, b, 0));
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(P, 3));
  g.setAttribute('aB', new T.Float32BufferAttribute(A, 4));
  g.setIndex(I);
  return g;
}

// ---- 查表：和地面快取的底色用同一套雜訊與門檻，草一定長在畫成綠色的地方
let ND, MD, NN;
const ns = (u, v, c) => {
  u = (u - Math.floor(u)) * 256 - 0.5;
  v = (v - Math.floor(v)) * 256 - 0.5;
  const i = Math.floor(u),
    j = Math.floor(v),
    a = u - i,
    b = v - j,
    r = (j & 255) * 256,
    s = ((j + 1) & 255) * 256,
    x = i & 255,
    y = (i + 1) & 255;
  return ((ND[(r + x) * 4 + c] * (1 - a) + ND[(r + y) * 4 + c] * a) * (1 - b) + (ND[(s + x) * 4 + c] * (1 - a) + ND[(s + y) * 4 + c] * a) * b) / 255;
};
// 四個頻道的貼圖，w 見方，涵蓋全圖
const samp = (D, w, x, z, o) => {
  const u = clamp((x / S + 0.5) * w - 0.5, 0, w - 1.001),
    v = clamp((z / S + 0.5) * w - 0.5, 0, w - 1.001),
    i = u | 0,
    j = v | 0,
    a = u - i,
    b = v - j,
    p = (j * w + i) * 4,
    q = p + w * 4,
    k0 = (1 - a) * (1 - b),
    k1 = a * (1 - b),
    k2 = (1 - a) * b,
    k3 = a * b;
  for (let c = 0; c < 4; c++) o[c] = (D[p + c] * k0 + D[p + 4 + c] * k1 + D[q + c] * k2 + D[q + 4 + c] * k3) / 255;
  return o;
};
const mk = [0, 0, 0, 0],
  si = [0, 0, 0, 0],
  far = [0, 0, 0, 0],
  gc = [0, 0, 0],
  mix = (a, b, t) => a + (b - a) * t;
let nA = 0,
  nB = 0,
  nE = 0,
  nX = 0,
  nY = 1,
  nZ = 0;
/** 這裡的草有多密（0..1），順便算好底色 gc 與坡度 */
function sod(x, z) {
  if (Math.abs(x) > 446 || Math.abs(z) > 446) return 0;
  samp(MD, 512, x, z, mk);
  if (mk[0] < 0.04 && mk[1] < 0.1) return 0;
  nB = ns(x * 0.31, z * 0.31, 1);
  const c = ns((x * 0.8 - z * 0.6) * 0.93, (x * 0.6 + z * 0.8) * 0.93, 1);
  nA = ns(x * 0.045, z * 0.045, 0);
  let g = st(0.2, 0.6, mk[0] + (nB - 0.5) * 0.55 + (c - 0.5) * 0.4);
  if (gm) {
    samp(gm.site, 1024, x, z, si);
    // 踩禿的空地上留幾塊小草，和底色畫的是同一塊
    const isl = st(0.565, 0.64, nA * 0.62 + nB * 0.38);
    if (isl > 0 && g < 0.72) g = Math.max(g, isl * st(0.03, 0.09, mk[0]) * st(2, 3, (1 - si[0]) * 5) * st(0.6, 1.4, (1 - si[2]) * 4) * 0.72);
    const lit = st(0.1, 0.85, si[3] + (nB - 0.5) * 0.45 + (c - 0.5) * 0.25);
    g *= 1 - lit * 0.75;
    if (si[2] > 0.002) g *= 1 - 0.9 * st(3.4, 0.4, (1 - si[2]) * 4 + (nB - 0.5) * 1.6);
    if (si[1] > 0.004) {
      const rel = (0.75 - si[1]) * 4;
      g *= st(0.55, 1.35, rel + (nB - 0.5) * 0.5);
    }
  }
  if (g < 0.02 && mk[1] < 0.1) return 0;
  // 法線：露出岩層的陡壁不長草
  const e = 1.5,
    a = H(x - e, z) - H(x + e, z),
    b = H(x, z - e) - H(x, z + e),
    l = 1 / Math.hypot(a, 2 * e, b);
  nX = a * l;
  nY = 2 * e * l;
  nZ = b * l;
  g *= st(0.72, 0.8, nY);
  samp(gm ? gm.col : MD, gm ? gm.w : 512, x, z, far);
  const a1 = ns(x * 0.045, z * 0.045, 1),
    ex = (x * 0.6 + z * 0.8) * 0.0127 + 0.37,
    ez = (-x * 0.8 + z * 0.6) * 0.0127 + 0.37,
    e0 = ns(ex, ez, 0),
    e1 = ns(ex, ez, 1),
    un = 1 / (1 - 0.17 * mk[2]);
  nE = e0;
  const k1 = st(0.36, 0.6, nA * 0.55 + e1 * 0.45),
    k2 = st(0.54, 0.68, e0 * 0.5 + a1 * 0.5) * 0.7,
    k3 = st(0.2, 0.8, mk[2]) * 0.75;
  for (let i = 0; i < 3; i++) {
    const t = mix(mix(mix(PAL.G2[i], PAL.G1[i], k1), PAL.G3[i], k2), PAL.G4[i], k3);
    gc[i] = mix(gm ? far[i] * un : t, t, 0.55) * (0.9 + 0.2 * nB);
  }
  return g;
}
const u8 = v => (v < 0 ? 0 : v > 1 ? 255 : v * 255);
const TIP = {
  turf: [0.72, 0.8, 0.44],
  mead: [0.76, 0.83, 0.45],
  cogon: [0.84, 0.84, 0.54],
  shade: [0.52, 0.68, 0.42],
  dry: [0.86, 0.79, 0.55],
  rice: [0.72, 0.86, 0.4]
};
// 把一叢寫進格子
function put(f, q, x, y, z, rot, hgt, wid, spread, tip, tk, fade, dark = 1) {
  const p = q * 4,
    b = q * 12,
    {P, B} = f;
  P[p] = x;
  P[p + 1] = y;
  P[p + 2] = z;
  P[p + 3] = rot;
  for (let i = 0; i < 3; i++) {
    B[b + i] = u8(gc[i] * dark);
    B[b + 4 + i] = u8(mix(gc[i] * 1.14, tip[i], tk));
  }
  B[b + 3] = u8(hgt / 1.2);
  B[b + 7] = u8(wid / 0.1);
  B[b + 8] = u8(nX * 0.5 + 0.5);
  B[b + 9] = u8(nZ * 0.5 + 0.5);
  B[b + 10] = u8(fade);
  B[b + 11] = u8(spread / 2);
}
const seed = (i, j, s) => (Math.imul(i, 73856093) ^ Math.imul(j, 19349663) ^ Math.imul(s, 83492791)) | 0;
// 一格草：候選點用低差異序列排好，前面幾叢就已經均勻，遠處只畫前面的也不會缺一塊
function genGrass(c) {
  const {cell, reach, rn, rm, per, k1, k2, bold} = c;
  return (f, ci, cj, k) => {
    const R = rng(seed(ci, cj, 1)),
      ox = R(),
      oz = R(),
      x0 = ci * cell,
      z0 = cj * cell,
      base = k * per;
    let n = 0,
      ya = 1e9,
      yb = -1e9,
      c1 = 0,
      c2 = 0,
      wet = false;
    for (const [a, b] of [
      [0.5, 0.5],
      [0, 0],
      [1, 0],
      [0, 1],
      [1, 1]
    ]) {
      samp(MD, 512, x0 + a * cell, z0 + b * cell, mk);
      if (mk[1] > 0.2) wet = true;
    }
    for (let i = 0; i < per; i++) {
      if (i === k2) c2 = n;
      if (i === k1) c1 = n;
      const x = x0 + ((0.5 + i * 0.75487766 + ox) % 1) * cell,
        z = z0 + ((0.5 + i * 0.56984029 + oz) % 1) * cell,
        r = R(),
        r2 = R(),
        r3 = R(),
        g = sod(x, z);
      if (g < 0.05 || r > g * 1.1) continue;
      let bund = false;
      if (wet) {
        const u1 = Math.abs((((((x + z * 0.12) / 13) % 1) + 1) % 1) - 0.5) * 13,
          u2 = Math.abs((((((z - x * 0.1) / 10) % 1) + 1) % 1) - 0.5) * 10,
          pm = Math.max(
            mk[1],
            samp(MD, 512, x + 1.8, z, far)[1],
            samp(MD, 512, x - 1.8, z, far)[1],
            samp(MD, 512, x, z + 1.8, far)[1],
            samp(MD, 512, x, z - 1.8, far)[1]
          );
        if (pm > 0.4) {
          if (Math.min(u1, u2) > 0.42) continue; // 田裡留給秧苗
          bund = true;
        }
      }
      const y = H(x, z),
        fo = mk[2],
        fade = (i < k2 ? 0.8 + 0.2 * r3 : i < k1 ? (rm / reach) * (0.8 + 0.2 * r3) : (rn / reach) * (0.78 + 0.22 * r3)) * 1,
        edge = st(0.75, 0.35, g), // 靠近土面的草矮
        tall = st(0.5, 0.64, nE * 0.55 + nB * 0.45);
      let h, w, sp, tip, tk;
      if (bund) [h, w, sp, tip, tk] = [0.12 + 0.14 * r2, 0.022, 1, TIP.turf, 0.5];
      else if (fo > 0.4 && r3 < 0.4) [h, w, sp, tip, tk] = [0.13 + 0.2 * r2, 0.038 + 0.014 * r3, 1.45, TIP.shade, 0.6];
      else if (fo < 0.35 && tall > 0.45 && edge < 0.4)
        [h, w, sp, tip, tk] = [0.42 + 0.36 * r2 * tall, 0.024, 0.62, r3 < 0.2 ? TIP.dry : TIP.cogon, 0.55];
      else if (edge > 0.35 || nB < 0.42) [h, w, sp, tip, tk] = [0.11 + 0.12 * r2, 0.021, 1.15, TIP.turf, 0.5];
      else [h, w, sp, tip, tk] = [0.2 + 0.22 * r2, 0.025, 1, r3 < 0.08 ? TIP.dry : TIP.mead, 0.5];
      h *= (1 - 0.4 * edge) * trodden(x, z);
      w *= bold;
      put(f, base + n, x, y - 0.02, z, r * 6.28, h, w, sp, tip, tk, fade);
      n++;
      if (y < ya) ya = y;
      if (y > yb) yb = y;
    }
    // 秧苗：沿田埂的方向一行一行插，約五十公分一叢
    if (wet) {
      const sx = 0.52,
        sz = 0.44,
        L = [],
        // 秧行的座標系轉了一點角度，先把格子四角轉過去才知道要掃哪些行
        us = [],
        vs = [];
      for (const [p, q] of [
        [x0, z0],
        [x0 + cell, z0],
        [x0, z0 + cell],
        [x0 + cell, z0 + cell]
      ]) {
        us.push((0.995 * p + 0.1 * q) / sx);
        vs.push((0.995 * q - 0.1 * p) / sz);
      }
      for (let a = Math.floor(Math.min(...us)); a <= Math.max(...us) + 1; a++)
        for (let b = Math.floor(Math.min(...vs)); b <= Math.max(...vs) + 1; b++) {
          const u = a * sx,
            v = b * sz,
            x = 0.995 * u - 0.1 * v,
            z = 0.1 * u + 0.995 * v;
          if (x < x0 || z < z0 || x >= x0 + cell || z >= z0 + cell) continue;
          L.push([(a & 1) + (b & 1) * 2, x, z]);
        }
      L.sort((a, b) => a[0] - b[0]);
      let w1 = 0,
        w2 = 0;
      for (const [o, x, z] of L) {
        if (n >= per) break;
        if (o >= 1 && !w2) c2 = w2 = n;
        if (o >= 2 && !w1) c1 = w1 = n;
        samp(MD, 512, x, z, mk);
        if (mk[1] < 0.45) continue;
        const u1 = Math.abs((((((x + z * 0.12) / 13) % 1) + 1) % 1) - 0.5) * 13,
          u2 = Math.abs((((((z - x * 0.1) / 10) % 1) + 1) % 1) - 0.5) * 10;
        if (Math.min(u1, u2) < 0.95) continue;
        if (
          H(x - 4, z) + H(x + 4, z) + H(x, z - 4) + H(x, z + 4) - 4 * H(x, z) > 2 ||
          Math.hypot(H(x - 4, z) - H(x + 4, z), H(x, z - 4) - H(x, z + 4)) > 1.6
        )
          continue; // 坡上不是田
        const r = R(),
          y = H(x, z);
        sod(x, z);
        nX = nZ = 0;
        gc[0] = 0.5;
        gc[1] = 0.6;
        gc[2] = 0.3;
        put(
          f,
          base + n,
          x + (r - 0.5) * 0.06,
          y - 0.02,
          z + (R() - 0.5) * 0.06,
          r * 6.28,
          0.26 + 0.1 * r,
          0.02,
          0.5,
          TIP.rice,
          0.75,
          o < 1 ? 0.8 + 0.2 * r : o < 2 ? (rm / reach) * 0.98 : (rn / reach) * 1.3
        );
        n++;
        ya = Math.min(ya, y);
        yb = Math.max(yb, y);
      }
    }
    if (per <= k1) c1 = n;
    f.C[k * 3] = n;
    f.C[k * 3 + 1] = Math.min(n, Math.max(c1, c2));
    f.C[k * 3 + 2] = c2;
    f.y[k * 2] = ya;
    f.y[k * 2 + 1] = yb;
  };
}
// 1891 年春天、北部低海拔就有的野花。黃花酢漿草在韓爾禮 1896 年的臺灣植物名錄裡就有；佛氏通泉草是北部低地的特有種，春天開花；
// 鼠麴草清明前後開，拿來做草仔粿；小堇菜長在林緣；白茅到處都是。紫花藿香薊、大花咸豐草是後來才引進的，不放
const FLOWERS = [
  // 葉色、花色、株高、花徑、朵數、型（花徑比實物放大一倍多，遠看才認得出來）
  {leaf: [0.54, 0.7, 0.36], pet: [0.98, 0.86, 0.26], h: [0.07, 0.08], r: 0.026, n: 3, ty: 0}, // 黃花酢漿草
  {leaf: [0.52, 0.67, 0.38], pet: [0.74, 0.6, 0.88], h: [0.06, 0.05], r: 0.026, n: 3, ty: 1}, // 佛氏通泉草
  {leaf: [0.6, 0.67, 0.5], pet: [0.95, 0.87, 0.42], h: [0.16, 0.14], r: 0.024, n: 3, ty: 2}, // 鼠麴草
  {leaf: [0.44, 0.61, 0.36], pet: [0.62, 0.5, 0.84], h: [0.07, 0.05], r: 0.028, n: 2, ty: 3}, // 小堇菜
  {leaf: [0.68, 0.74, 0.46], pet: [0.9, 0.88, 0.79], h: [0.4, 0.22], r: 0.03, n: 2, ty: 4} // 白茅花穗
];
function genFlowers(c) {
  const {cell, per} = c;
  return (f, ci, cj, k) => {
    const R = rng(seed(ci, cj, 2)),
      base = k * per;
    let n = 0,
      ya = 1e9,
      yb = -1e9;
    for (let i = 0; i < per * 2 && n < per; i++) {
      const x = (ci + R()) * cell,
        z = (cj + R()) * cell,
        r = R(),
        r2 = R(),
        r3 = R(),
        // 花成片：每種花各有自己的一塊地
        p1 = ns(x * 0.031, z * 0.031, 0),
        p2 = ns(x * 0.083 + 0.3, z * 0.083, 1);
      if (st(0.5, 0.62, p2) < r) continue;
      const g = sod(x, z);
      if (g < 0.6 || mk[1] > 0.1) continue;
      const tall = st(0.5, 0.64, nE * 0.55 + nB * 0.45);
      let q = p1 < 0.44 ? 0 : p1 < 0.5 ? 1 : p1 < 0.57 ? 2 : 3;
      if (mk[2] > 0.4) q = 3;
      else if (tall > 0.5 && r2 < 0.75) q = 4;
      else if (r3 < 0.18) q = (q + 1) % 3;
      const F = FLOWERS[q],
        y = H(x, z);
      gc[0] = F.leaf[0];
      gc[1] = F.leaf[1];
      gc[2] = F.leaf[2];
      const v = 0.92 + r2 * 0.12;
      put(
        f,
        base + n,
        x,
        y - 0.01,
        z,
        r3 * 6.28,
        0,
        0,
        0,
        F.pet.map(a => a * v),
        1,
        0.75 + 0.25 * r2
      );
      const b = (base + n) * 12;
      f.B[b + 3] = u8(F.h[0] + F.h[1] * r3);
      f.B[b + 7] = u8(F.r / 0.08);
      f.B[b + 11] = F.ty * 16 + Math.max(1, F.n - ((r2 * 2.2) | 0));
      n++;
      ya = Math.min(ya, y);
      yb = Math.max(yb, y);
    }
    f.C[k * 3] = n;
    f.C[k * 3 + 1] = n >> 1;
    f.C[k * 3 + 2] = 0;
    f.y[k * 2] = ya;
    f.y[k * 2 + 1] = yb;
  };
}
// 中距離的草叢：貼身的草場只鋪幾十公尺，再遠的坡面由低面數的大草叢接手，走近就縮回去
function genTussock(c) {
  const {cell, per} = c;
  return (f, ci, cj, k) => {
    const R = rng(seed(ci, cj, 3)),
      base = k * per,
      ox = R(),
      oz = R();
    let n = 0,
      ya = 1e9,
      yb = -1e9;
    for (let i = 0; i < per; i++) {
      const x = (ci + ((0.5 + i * 0.75487766 + ox) % 1)) * cell,
        z = (cj + ((0.5 + i * 0.56984029 + oz) % 1)) * cell,
        r = R(),
        r2 = R(),
        g = sod(x, z);
      if (g < 0.4 || mk[1] > 0.1 || r > g * (0.35 + 0.9 * st(0.42, 0.62, nE * 0.5 + nA * 0.5))) continue;
      const y = H(x, z),
        fo = mk[2] > 0.45;
      put(
        f,
        base + n,
        x,
        y - 0.05,
        z,
        r * 6.28,
        0.5 + 0.45 * r2,
        0.08,
        1.35,
        fo ? TIP.shade : r2 > 0.8 ? TIP.cogon : TIP.mead,
        0.55,
        0.9 + 0.14 * r2
      );
      n++;
      ya = Math.min(ya, y);
      yb = Math.max(yb, y);
    }
    f.C[k * 3] = f.C[k * 3 + 1] = n;
    f.C[k * 3 + 2] = n >> 1;
    f.y[k * 2] = ya;
    f.y[k * 2 + 1] = yb;
  };
}

export function buildGrass(q) {
  const c = CFG[tier(q)],
    grp = new T.Group(),
    F = [];
  ND = tex.noise.image.data;
  MD = maskData();
  gm = ground()?.map || null;
  const N1 = {REACH: c.reach.toFixed(1), WIDEN: '.030', BASE: '.42'},
    f = new Field({...c, gen: genGrass(c)});
  // 上限依「每格全滿、視野約四成」估，超過就少畫最遠的
  grp.add(f.lod(blades(c.nb, 2, 3), mat('grassN', {...N1, NEARR: c.rn.toFixed(1)}, BLADE), c.rn, 0, c.cap[0]));
  const m2 = mat('grassF', {...N1, WIDEN: '.045', BASE: '1.'}, BLADE);
  grp.add(f.lod(blades(3, 1, 3), m2, c.rm, 1, c.cap[1]), f.lod(blades(3, 1, 3), m2, c.reach, 2, c.cap[2]));
  F.push([f, 0.35]);
  if (c.fl) {
    const o = {cell: c.cell, reach: c.rn + 8, per: c.fl},
      w = new Field({...o, gen: genFlowers(o)});
    grp.add(w.lod(bloom(tier(q) > 1 ? 3 : 2, tier(q) > 1 ? 10 : 5), mat('flower', {REACH: o.reach.toFixed(1)}, BLOOM), 1e9, 0, 900));
    F.push([w, 0.1]);
  }
  if (c.tus) {
    const o = {cell: 16, reach: c.tus, per: tier(q) > 1 ? 56 : 34},
      t = new Field({...o, gen: genTussock(o)});
    grp.add(
      t.lod(
        blades(3, 1, 909),
        mat('tussock', {REACH: o.reach.toFixed(1), WIDEN: '.012', BASE: '1.', TUS: c.reach.toFixed(1)}, BLADE),
        1e9,
        0,
        c.cap[3]
      )
    );
    F.push([t, 0.2]);
  }
  scene.add(grp);
  onView.push((cam, fr) => {
    const p = cam.position;
    for (const [f, ms] of F) f.pick(cam, fr, f.fill(p.x, p.z, ms));
  });
  grp.fields = F.map(f => f[0]);
  /** 跑不動時少畫一點：0 全部、1 一半、2 三成 */
  grp.ease = k => (cut.k = [1, 0.55, 0.3][k]);
  // 舊介面：測試工具讀這個數字
  grp.geometry = {
    get instanceCount() {
      return grp.children.reduce((a, m) => a + (m.visible ? m.geometry.instanceCount : 0), 0);
    }
  };
  return grp;
}
/** 舊名保留給 plants.js；中距離草叢已併進 buildGrass */
export function tussock() {}
