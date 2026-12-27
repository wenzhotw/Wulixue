// 環境裡的小生命：掠過水田的白鷺、草間的蝴蝶、踩水的漣漪。全部在頂點著色器裡動，各一次繪製
import {H, T, U, V3, WORLD, clamp, rng} from './core.js';
import {FOG, patch} from './mat.js';
import {scene, water, env_, spots, SKY} from './world.js';
const R = rng(404),
  mats = {};
const shader = (vs, fs, o = {}) =>
  new T.ShaderMaterial({
    side: T.DoubleSide,
    uniforms: {...U, ...(o.u || {})},
    vertexShader: 'varying vec3 vRel,vC;varying float vWY;uniform float uTime,uNight;uniform vec3 uPlayer;' + vs,
    fragmentShader: 'precision highp float;varying vec3 vRel,vC;varying float vWY;' + FOG + fs,
    ...(o.m || {})
  });
const END = 'vec4 mv=viewMatrix*vec4(p,1.);vRel=transpose(mat3(viewMatrix))*mv.xyz;vWY=p.y;gl_Position=projectionMatrix*mv;';
// ---- 白鷺：頸縮成 S 形、腳往後伸，斜排成一列
const FL = [];
function birds() {
  const v = [],
    w = [],
    ix = [],
    q = (a, b, c, d, W) => {
      const o = v.length / 3;
      for (const p of [a, b, c, d]) v.push(...p);
      w.push(...W);
      ix.push(o, o + 1, o + 2, o, o + 2, o + 3);
    };
  for (const s of [-1, 1]) {
    q([0, 0, 0.1], [s * 0.3, 0.02, 0.16], [s * 0.3, 0.02, -0.1], [0, 0, -0.12], [0, 0.45, 0.45, 0]);
    q([s * 0.3, 0.02, 0.16], [s * 0.68, 0.02, 0.02], [s * 0.6, 0.02, -0.12], [s * 0.3, 0.02, -0.1], [0.45, 1, 1, 0.45]);
  }
  q([-0.055, 0.03, 0.2], [0.055, 0.03, 0.2], [0.05, 0.02, -0.22], [-0.05, 0.02, -0.22], [0, 0, 0, 0]);
  q([0, -0.06, 0.2], [0, 0.07, 0.24], [0, 0.03, -0.2], [0, -0.04, -0.18], [0, 0, 0, 0]);
  q([-0.02, 0.05, 0.42], [0.02, 0.05, 0.42], [0.03, 0.05, 0.18], [-0.03, 0.05, 0.18], [0, 0, 0, 0]);
  q([-0.012, -0.01, -0.2], [0.012, -0.01, -0.2], [0.012, -0.02, -0.52], [-0.012, -0.02, -0.52], [-2, -2, -2, -2]);
  const N = 16,
    g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(v, 3));
  g.setAttribute('wing', new T.Float32BufferAttribute(w, 1));
  g.setIndex(ix);
  const A = new Float32Array(N * 4),
    B = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) {
    const f = i < 9 ? 0 : 1,
      k = f ? i - 9 : i;
    A.set(f ? [-190, -40, 95, 0.04] : [-60, -150, 150, 0.028], i * 4);
    B.set([k * 0.03 * (k & 1 ? 1 : -1) * 0.0 + k * (f ? 0.052 : 0.034), (k & 1 ? -1 : 1) * k * 0.55, (f ? 17 : 24) + k * 0.25, R() * 6.28], i * 4);
  }
  g.setAttribute('orb', new T.InstancedBufferAttribute(A, 4));
  g.setAttribute('seat', new T.InstancedBufferAttribute(B, 4));
  g.instanceCount = N;
  const m = shader(
    `attribute float wing;attribute vec4 orb,seat;void main(){float a=uTime*orb.w-seat.x,r=orb.z+seat.y+sin(a*3.)*14.;vec2 c=orb.xy+vec2(cos(a)*r,sin(a)*r*.62);vec2 d=normalize(vec2(-sin(a)*r,cos(a)*r*.62));
  float gl=smoothstep(-.2,.5,sin(uTime*.55+seat.w)),fl=sin(uTime*7.2+seat.w)*mix(.95,.18,gl);vec3 q=position;float w=max(wing,0.);q.y+=w*w*.42*fl+w*.06;q.x*=1.-.12*abs(fl)*w;q*=1.35;vec3 p=vec3(c.x+d.y*q.x+d.x*q.z,seat.z+sin(a*2.+seat.w)*1.4+q.y,c.y-d.x*q.x+d.y*q.z);
  vC=wing<-1.?vec3(.16,.16,.15):mix(vec3(.99,.985,.96),vec3(.80,.86,.90),smoothstep(.0,.9,-fl*w+.15));vC*=1.-uNight*.6;${END}}`,
    'void main(){gl_FragColor=vec4(grade(aerial(vC,vRel,vWY)),1.);}'
  );
  const o = new T.Mesh(g, m);
  o.frustumCulled = false;
  scene.add(o);
  mats.birds = o;
}
// ---- 蝴蝶：以玩家為中心的格子循環擺放，實際位置固定在世界裡
function flies(n) {
  const g = new T.InstancedBufferGeometry();
  const fw = [
      [0, 0.02],
      [0.35, 0.075],
      [0.8, 0.1],
      [1, 0.075],
      [0.92, 0.01],
      [0.55, -0.012],
      [0, -0.01]
    ],
    hw = [
      [0, -0.005],
      [0.55, -0.012],
      [0.8, -0.035],
      [0.72, -0.085],
      [0.42, -0.105],
      [0.12, -0.07]
    ],
    v = [],
    ix = [];
  for (const s of [-1, 1])
    for (const w of [fw, hw]) {
      const o = v.length / 3;
      for (const [x, z] of w) v.push(x * s, 0, z);
      for (let k = 1; k < w.length - 1; k++) ix.push(o, o + k, o + k + 1);
    }
  g.setAttribute('position', new T.Float32BufferAttribute(v, 3));
  g.setIndex(ix);
  const A = new Float32Array(n * 4),
    C = new Float32Array(n * 3),
    P = [
      [0.98, 0.97, 0.9],
      [0.98, 0.86, 0.28],
      [0.98, 0.97, 0.9],
      [0.3, 0.46, 0.78],
      [0.95, 0.55, 0.2]
    ];
  for (let i = 0; i < n; i++) {
    A.set([R() * 60, R() * 60, R() * 6.28, R()], i * 4);
    C.set(P[i % P.length], i * 3);
  }
  g.setAttribute('ofs', new T.InstancedBufferAttribute(A, 4));
  g.setAttribute('tint', new T.InstancedBufferAttribute(C, 3));
  g.instanceCount = n;
  const m = shader(
    `attribute vec4 ofs;attribute vec3 tint;uniform sampler2D uMask;uniform highp sampler2D uHt;void main(){vec2 b=mod(ofs.xy-uPlayer.xz+30.,60.)-30.+uPlayer.xz;float t=uTime*(.5+ofs.w*.4)+ofs.z;vec2 o=vec2(sin(t)+sin(t*2.3)*.5,cos(t*.83)+cos(t*1.9+1.)*.5)*1.6,v=vec2(cos(t)+cos(t*2.3)*1.1,-sin(t*.83)*.83-sin(t*1.9+1.)*.95);vec2 c=b+o,d=normalize(v+1e-4);
  vec2 uv=c/900.+.5;float g=texture2D(uMask,uv).r,h=texture2D(uHt,uv).r;float on=step(.35,g)*(1.-smoothstep(.02,.2,uNight))*(1.-smoothstep(22.,29.,length(b-uPlayer.xz)));float f=abs(sin(uTime*(11.+ofs.w*4.)+ofs.z*3.));vec3 q=position*vec3(.085,1.,1.15);q.y=abs(q.x)*f*1.5;q.x*=1.-f*.55;q*=on*.80;
  vec3 p=vec3(c.x+d.y*q.x+d.x*q.z,h+.55+.35*sin(t*1.7)+.25*sin(t*3.1)+q.y,c.y-d.x*q.x+d.y*q.z);vC=mix(tint,vec3(.20,.16,.12),smoothstep(.80,1.,abs(position.x))*.75)*(.72+.34*f);${END}}`,
    'void main(){gl_FragColor=vec4(grade(aerial(vC,vRel,vWY)),1.);}'
  );
  const o = new T.Mesh(g, m);
  o.frustumCulled = false;
  scene.add(o);
  mats.flies = o;
}
// ---- 漣漪
const RN = 28,
  rp = [];
let rm,
  ri = 0,
  rt = 0;
function rings() {
  const g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3));
  g.setIndex([0, 2, 1, 0, 3, 2]);
  const A = new Float32Array(RN * 4).fill(-99);
  g.setAttribute('drop', new T.InstancedBufferAttribute(A, 4));
  g.instanceCount = RN;
  const m = shader(
    `attribute vec4 drop;varying vec2 vU;varying float vK;void main(){float k=(uTime-drop.w)/1.5;vK=k;vU=position.xz;float s=k>0.&&k<1.?.22+k*1.25:0.;vec3 p=vec3(drop.x+position.x*s,drop.y+.025,drop.z+position.z*s);vC=vec3(.93,.97,.95);${END}}`,
    'varying vec2 vU;varying float vK;void main(){float r=length(vU),a=smoothstep(.70,.86,r)*smoothstep(1.,.90,r)+.45*smoothstep(.36,.48,r)*smoothstep(.62,.52,r);a*=pow(1.-clamp(vK,0.,1.),1.4)*.62;if(a<.01)discard;gl_FragColor=vec4(grade(aerial(vC*(1.-uNight*.55),vRel,vWY)),a);}',
    {m: {transparent: true, depthWrite: false}}
  );
  rm = new T.Mesh(g, m);
  rm.frustumCulled = false;
  rm.renderOrder = 3;
  scene.add(rm);
}
export function ripple(x, y, z) {
  const a = rm.geometry.attributes.drop;
  a.setXYZW(ri, x, y, z, U.uTime.value);
  ri = (ri + 1) % RN;
  a.needsUpdate = true;
}
// ---- 炊煙：早、午、晚燒柴煮飯，煙從屋頂散出來；打鐵寮白天都有煙
let sm_;
function smoke() {
  const S = spots.smoke,
    K = 9,
    n = S.length * K,
    g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const A = new Float32Array(n * 4),
    B = new Float32Array(n * 2);
  S.forEach((s, i) => {
    for (let k = 0; k < K; k++) {
      A.set([s[0], s[1], s[2], k / K + R() * 0.05], (i * K + k) * 4);
      B.set([s[3], R() * 6.28], (i * K + k) * 2);
    }
  });
  g.setAttribute('src', new T.InstancedBufferAttribute(A, 4));
  g.setAttribute('kind', new T.InstancedBufferAttribute(B, 2));
  g.instanceCount = n;
  const m = shader(
    `attribute vec4 src;attribute vec2 kind;uniform float uMeal,uWork;varying vec2 vU;varying float vA,vS;void main(){float fl=step(1.5,kind.x),a=fract(uTime*mix(.052,.21,fl)+src.w),k=fl>.5?.62:mix(uMeal,uWork,kind.x);vec3 c=src.xyz+(fl>.5?vec3(cos(kind.y)*(.2+a*1.1),a*1.15,sin(kind.y)*(.2+a*1.1)):vec3(pow(a,1.4)*5.2+sin(uTime*.5+kind.y+a*5.)*.35*a,a*7.5,pow(a,1.4)*2.2+cos(uTime*.4+kind.y+a*4.)*.35*a));float s=(.24+a*mix(1.75,1.05,fl))*step(.01,k);float r=kind.y+a*1.4,cr=cos(r),sr=sin(r);vec2 q=mat2(cr,sr,-sr,cr)*position.xy;vec3 R_=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),U_=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);vec3 p=c+(R_*q.x+U_*q.y)*s;vU=position.xy;vS=kind.y;vA=k*smoothstep(0.,.10,a)*pow(1.-a,1.2)*.62;vC=mix(mix(vec3(.50,.53,.56),vec3(.80,.83,.85),a),vec3(.90,.94,.95),fl);${END}}`,
    'uniform sampler2D uNoise;uniform float uLit;varying vec2 vU;varying float vA,vS;void main(){float r=length(vU);if(r>1.)discard;float n=texture2D(uNoise,vU*.09+vS).g*.7+texture2D(uNoise,vU*.21+vS*1.7).b*.5;float a=vA*smoothstep(1.,.15,r+(n-.6)*.7);if(a<.004)discard;gl_FragColor=vec4(grade(aerial(vC*uLit,vRel,vWY)),a);}',
    {u: {uMeal: {value: 0}, uWork: {value: 0}, uLit: SKY.uLit}, m: {transparent: true, depthWrite: false}}
  );
  sm_ = new T.Mesh(g, m);
  sm_.frustumCulled = false;
  sm_.renderOrder = 4;
  scene.add(sm_);
}
// ---- 春雨：鏡頭四周循環落下的雨絲，全部在頂點著色器裡動
let rn_;
function rain(n) {
  const g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const A = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) A.set([R() * 28, R() * 15, R() * 28, R()], i * 4);
  g.setAttribute('ofs', new T.InstancedBufferAttribute(A, 4));
  g.instanceCount = n;
  const m = shader(
    `attribute vec4 ofs;uniform highp sampler2D uHt;uniform float uRain;varying float vA;void main(){float sp=13.+ofs.w*5.;vec3 vel=vec3(-1.9,-sp,.8);vec3 c=cameraPosition;float y=mod(ofs.y-uTime*sp,15.);vec3 p0=vec3(ofs.x-uTime*1.9,0.,ofs.z+uTime*.8);p0.xz=mod(p0.xz-c.xz+14.,28.)-14.+c.xz;p0.y=c.y-5.5+y;vec3 v=normalize(vel),to=normalize(p0-c),sd=normalize(cross(v,to));float L=.42+ofs.w*.42,d=length(p0-c);vec3 p=p0+sd*position.x*(.0030+.0008*d)-v*position.y*L;float h=textureLod(uHt,p0.xz/900.+.5,0.).r;vA=step(ofs.w,uRain*1.05)*smoothstep(1.2,3.,d)*smoothstep(14.,8.,d)*step(h,p0.y);if(vA<.01)p=vec3(0.,-999.,0.);vC=vec3(.80,.86,.90);${END}}`,
    'uniform float uLit;varying float vA;void main(){gl_FragColor=vec4(grade(vC*uLit),vA*.26);}',
    {u: {uLit: SKY.uLit}, m: {transparent: true, depthWrite: false}}
  );
  rn_ = new T.Mesh(g, m);
  rn_.frustumCulled = false;
  rn_.renderOrder = 6;
  rn_.visible = false;
  scene.add(rn_);
}
const bump = (t, a, b) => clamp((t - a) / 0.5) * clamp((b - t) / 0.6);
export function buildLife(q) {
  birds();
  flies(q);
  rings();
  smoke();
  rain(q * 46);
}
export function tickSmoke() {
  rn_.visible = env_.rain > 0.01;
  const t = env_.t,
    u = sm_.material.uniforms,
    m = Math.max(bump(t, 4.8, 7.6), bump(t, 10.6, 12.6), bump(t, 16.4, 19.2)),
    w = bump(t, 6, 17.6);
  u.uMeal.value = m;
  u.uWork.value = w;
  sm_.visible = true;
}
export function tickLife(dt, P, spirits) {
  mats.birds.visible = env_.t > 5 && env_.t < 19 && env_.rain < 0.4;
  mats.flies.visible = env_.night < 0.2 && env_.rain < 0.3;
  rt -= dt;
  if (rt < 0) {
    const wl = water(P.pos.x, P.pos.z),
      d = wl > -50 ? wl - H(P.pos.x, P.pos.z) : -1;
    const wet = d > 0.05 && P.pos.y < wl + 0.1;
    if (wet) {
      const mv = P.sp > 0.5 || Math.hypot(P.vel.x, P.vel.z) > 0.5;
      rt = mv ? 0.24 : 0.95;
      ripple(P.pos.x + Math.sin(P.yaw) * 0.12, wl, P.pos.z + Math.cos(P.yaw) * 0.12);
    } else rt = 0.12;
    for (const c of spirits)
      if (c.o.visible && c.d < 34 && (c.sp > 0.2 || R() < 0.05)) {
        const w = water(c.pos.x, c.pos.z);
        if (w > -50 && w > H(c.pos.x, c.pos.z) + 0.03 && c.pos.y + c.y < w + 0.1 && R() < 0.5) ripple(c.pos.x, w, c.pos.z);
      }
  }
}
