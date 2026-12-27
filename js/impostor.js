// 遠景替身：載入時用遊戲自己的植物模型，從各個方位、幾個仰角畫進一張圖集（顏色＋輪廓、法線＋明暗），
// 遠處每一株只用八個頂點的「貼身多邊形」來畫；所有種類共用一個材質，一次繪製就畫完整座山。
// 和一般看板樹不同的地方：
//   1. 橢球視差：把樹冠當成鼓起來的曲面，逐像素算出這一點在樹冠表面的哪裡，再到最近的方位圖上取樣，
//      所以繞著樹走時葉叢會跟著轉，十二個方位就夠，換圖時也對得上。
//   2. 用哪一張方位圖由 sets.js 逐株決定（有遲滯、依時間淡接），平常每株只讀一張，沒有網點。
//   3. 光影即時算：圖集存的是固有色與法線，日照、時辰、雨、霧、雲影和近處的真模型走同一套。
import {T, U} from './core.js';
import {toon} from './mat.js';
import {scene} from './land.js';
import {BARK, CROWN, FADE, FADEV, GLOWL, IGN, LITE, WHITE, atlas} from './leaf.js';

const KN = [],
  KW = 16, // 每一種在資料貼圖裡佔幾格
  PAD = 6,
  SINK = 0.4, // 埋在地面下的樹根只留這麼多
  TAU = Math.PI * 2;
/**
 * 登記一種植物，回傳編號。
 * g：pack() 的幾何；s：同一份 soup；cr：crownOf 的結果
 * o：{ppm 每公尺幾個貼圖點, az 方位數, el:[起, 間隔, 列數]（弧度）, wind, w0, pz 視差強度, bias 往鏡頭挪多少,
 *    slope 為 1 時，傾斜欄位改當地面坡度用：整片樹叢沿著坡面斜放，不會一邊懸空，
 *    dim 直射光打幾折：用來和近景對齊亮度}
 */
export function addKind(g, s, cr, o) {
  KN.push({g, s, cr, far: [1e5, 2e5], wind: 0.22, w0: 0, pz: 0.85, bias: 0.25, dim: 1, ...o});
  return KN.length - 1;
}
/** 最遠看得到哪裡：[開始淡掉, 完全看不到]（公尺） */
export const setFar = (k, a, b) => (KN[k].far = [a, b]);
/** 顏色三個分量（0～1.6）壓進一個浮點數 */
export const packC = c => c.reduce((a, v) => a * 256 + Math.round(Math.min(1, Math.max(0, v / 1.6)) * 255), 0);
const basis = (a, e) => {
  const sa = Math.sin(a),
    ca = Math.cos(a),
    se = Math.sin(e),
    ce = Math.cos(e);
  return [ca, 0, -sa, -se * sa, ce, -se * ca];
};
// 輪廓：葉片卡在貼圖上取幾點，不透明的才算；樹幹直接用頂點
function outline(k) {
  const {s} = k,
    P = [],
    D = atlas.image.data,
    W = atlas.image.width,
    H = atlas.image.height;
  for (let t = 0; t < s.i.length; t += 3) {
    const [a, b, c] = [s.i[t], s.i[t + 1], s.i[t + 2]],
      solid = s.b[a] || s.u[a * 2] === Math.fround(WHITE[0]);
    if (solid) {
      for (const i of [a, b, c]) P.push(s.p[i * 3], Math.max(-SINK, s.p[i * 3 + 1]), s.p[i * 3 + 2]);
      continue;
    }
    // 取樣的間隔不超過二十公分，大片的葉簇才不會少算邊緣
    const l = (i, j) => Math.hypot(s.p[i * 3] - s.p[j * 3], s.p[i * 3 + 1] - s.p[j * 3 + 1], s.p[i * 3 + 2] - s.p[j * 3 + 2]),
      n = Math.min(14, Math.max(3, Math.ceil(Math.max(l(a, b), l(b, c), l(c, a)) / 0.2)));
    for (let i = 0; i <= n; i++)
      for (let j = 0; j <= n - i; j++) {
        const x = (i + 0.25) / (n + 0.75),
          y = (j + 0.25) / (n + 0.75),
          z = 1 - x - y,
          u = s.u[a * 2] * z + s.u[b * 2] * x + s.u[c * 2] * y,
          v = s.u[a * 2 + 1] * z + s.u[b * 2 + 1] * x + s.u[c * 2 + 1] * y;
        if (D[(((v * H) | 0) * W + ((u * W) | 0)) * 4 + 3] < 90) continue;
        for (let q = 0; q < 3; q++) P.push(s.p[a * 3 + q] * z + s.p[b * 3 + q] * x + s.p[c * 3 + q] * y);
      }
  }
  return P;
}
// 四層高度、左右對稱的梯形串：在蓋住輪廓的前提下面積最小，少畫透明的角落
function hull(pr, v0, v1) {
  const n = pr.length,
    need = Array.from({length: n + 1}, (_, i) => Math.max(pr[i - 1] || 0, pr[i] || 0));
  let best = null;
  for (let a = 1; a < n - 1; a++)
    for (let b = a + 1; b < n; b++) {
      const K = [0, a, b, n],
        x = K.map(i => need[i]);
      for (let it = 0; it < 5; it++)
        for (let s = 0; s < 3; s++)
          for (let i = K[s]; i <= K[s + 1]; i++) {
            const t = (i - K[s]) / (K[s + 1] - K[s]),
              d = need[i] - (x[s] * (1 - t) + x[s + 1] * t);
            if (d > 0) {
              const q = d / ((1 - t) ** 2 + t * t);
              x[s] += q * (1 - t);
              x[s + 1] += q * t;
            }
          }
      let ar = 0;
      for (let s = 0; s < 3; s++) ar += (x[s] + x[s + 1]) * (K[s + 1] - K[s]);
      if (!best || ar < best.ar) best = {ar, K, x};
    }
  return best.K.flatMap((i, k) => [v0 + ((v1 - v0) * i) / n, best.x[k]]);
}
let mesh, ib, buf, data;
const I = [{value: null}, {value: null}]; // 圖集：顏色＋輪廓、法線
export const CAP = 16000;
/** 方位格：[方位數, 換列的仰角正切…]。格子編號＝列×16＋方位 */
export const grid = k => {
  const {az, el, cr} = KN[k],
    G = [az, ...Array.from({length: el[2] - 1}, (_, j) => Math.tan(el[0] + el[1] * (j + 0.5)))];
  G.yc = cr[0]; // 仰角從樹冠中心算起，和著色器一致
  return G;
};
/** 遠景替身的共用清單：sets.js 每次重算時從頭填 */
export const far = {n: 0};
export {buf as farBuf};
export function bakeKinds(rn, ss = 2) {
  const t0 = performance.now(),
    AZ = 12, // 只需要半圈：對面的輪廓左右對稱
    mt = rn.capabilities.maxTextureSize,
    AW = ss > 2 ? Math.min(4096, mt) : 2048; // 圖集寬
  for (const k of KN) {
    const P = outline(k),
      ne = k.el[2],
      rows = [];
    let W = 0;
    for (let j = 0; j < ne; j++) {
      const e = k.el[0] + k.el[1] * j,
        pr = new Float32Array(20);
      let v0 = 1e9,
        v1 = -1e9;
      const uv = [];
      for (let a = 0; a < AZ / 2; a++) {
        const [rx, , rz, ux, uy, uz] = basis((a / AZ) * TAU, e);
        for (let i = 0; i < P.length; i += 3) {
          const u = Math.abs(P[i] * rx + P[i + 2] * rz),
            v = P[i] * ux + P[i + 1] * uy + P[i + 2] * uz,
            w = -P[i] * ux + P[i + 1] * uy - P[i + 2] * uz;
          uv.push(u, v, w);
          if (u > W) W = u;
          if (v < v0) v0 = v;
          if (v > v1) v1 = v;
          if (w < v0) v0 = w;
          if (w > v1) v1 = w;
        }
      }
      const f = 20 / (v1 - v0);
      for (let i = 0; i < uv.length; i += 3)
        for (const v of [uv[i + 1], uv[i + 2]]) {
          const b = Math.min(19, Math.max(0, ((v - v0) * f) | 0));
          if (uv[i] > pr[b]) pr[b] = uv[i];
        }
      rows.push({v0, v1, pr});
    }
    W *= 1.03;
    k.W = W;
    k.Hm = Math.max(...rows.map(r => r.v1 - r.v0)) * 1.02;
    k.rows = rows;
    const fit = () => {
      k.w = Math.ceil(W * k.ppm) * 2;
      k.h = Math.ceil((k.Hm * k.ppm) / 2) * 2;
      k.bw = k.az * (k.w + PAD);
      k.bh = ne * (k.h + PAD);
    };
    // 所有方位要排得進一列，樹冠太寬的就畫粗一點
    for (fit(); k.bw > AW; fit()) k.ppm *= Math.min(0.98, AW / k.bw);
  }
  // 排進圖集：高的先放，一層一層往上
  const ord = KN.slice().sort((a, b) => b.bh - a.bh),
    sh = [];
  let AH = 0;
  for (const k of ord) {
    let s = sh.find(s => s.x + k.bw <= AW && k.bh <= s.h);
    if (!s) (sh.push((s = {x: 0, y: AH, h: k.bh})), (AH += k.bh));
    k.x = s.x;
    k.y = s.y;
    s.x += k.bw;
  }
  AH = Math.ceil(AH / 16) * 16;
  const bw = Math.max(...KN.map(k => k.bw)),
    bh = Math.max(...KN.map(k => k.bh));
  while (ss > 1 && (bw * ss > mt || bh * ss > mt)) ss--;
  // 顏色與輪廓一張；法線變化平緩，另一張只要一半大小
  const paint = () => {
    const RT = (w, h, o) => new T.WebGLRenderTarget(w, h, {type: T.UnsignedByteType, generateMipmaps: false, ...o}),
      tmp = RT(bw * ss, bh * ss, {count: 2, minFilter: T.NearestFilter, magFilter: T.NearestFilter}),
      mp = {depthBuffer: false, magFilter: T.LinearFilter, minFilter: T.LinearMipmapLinearFilter},
      at = [RT(AW, AH, mp), RT(AW / 2, AH / 2, mp)];
    // 第一道：同一種植物的所有方位一次畫完（實例編號就是第幾格）
    const m1 = new T.RawShaderMaterial({
        glslVersion: T.GLSL3,
        side: T.DoubleSide,
        uniforms: {
          map: {value: atlas},
          uNoise: U.uNoise,
          uN: {value: new T.Vector4()},
          uB: {value: new T.Vector4()},
          uV: {value: new T.Vector4()},
          uE: {value: new T.Vector3()}
        },
        vertexShader: `precision highp float;in vec3 position,normal;in vec4 color,aux;in vec2 uv;
uniform vec4 uN,uB,uV;uniform vec3 uE;out vec3 vN,vC,vP,vQ;out vec2 vU;out float vB;
void main(){int n=int(uN.x),i=gl_InstanceID%n,j=gl_InstanceID/n;float a=float(i)/uN.x*6.2831853,e=uE.x+uE.y*float(j),sa=sin(a),ca=cos(a),se=sin(e),ce=cos(e);
 vec3 R=vec3(ca,0.,-sa),D=vec3(sa*ce,se,ca*ce),Up=vec3(-se*sa,ce,-se*ca);vec2 p=vec2(dot(position,R)+uB.x,dot(position,Up)-uV[j]);
 vec2 c=(vec2(float(i),float(j))+p*uB.yz)/uN.xy*2.-1.;gl_Position=vec4(c,-dot(position,D)*uB.w,1.);vN=normal;vC=color.rgb;vP=position;vQ=aux.xyz*2.;vU=uv;vB=aux.w;}`,
        fragmentShader: `precision highp float;in vec3 vN,vC,vP,vQ;in vec2 vU;in float vB;uniform sampler2D map,uNoise;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
#define texture2D texture
${CROWN}${BARK}
void main(){if(vP.y<-${SINK.toFixed(2)})discard;vec3 c=vC;if(vB>.5)c=bark(c,vP,vN,vB);else{vec4 t=texture(map,vU,-1.2);if(t.a<.36)discard;c*=t.rgb;}if(vB<.5)c*=mix(1.,crownA(vQ),.6);o0=vec4(sqrt(clamp(c,0.,1.)),1.);o1=vec4(normalize(vN)*.5+.5,1.);}`
      }),
      // 第二道：縮小成圖集的大小，顏色先乘上覆蓋率，縮圖時葉緣才不會發黑
      m2 = new T.RawShaderMaterial({
        glslVersion: T.GLSL3,
        depthTest: false,
        depthWrite: false,
        uniforms: {a0: {value: tmp.textures[0]}, a1: {value: tmp.textures[1]}, uO: {value: new T.Vector3()}},
        vertexShader: 'precision highp float;in vec3 position;void main(){gl_Position=vec4(position.xy,0.,1.);}',
        fragmentShader: `precision highp float;uniform sampler2D a0,a1;uniform vec3 uO;out vec4 o;
void main(){int n=int(uO.z);ivec2 p=(ivec2(gl_FragCoord.xy)-ivec2(uO.xy))*n;vec4 a=vec4(0.);for(int y=0;y<n;y++)for(int x=0;x<n;x++){vec4 s=texelFetch(a0,p+ivec2(x,y),0);if(n!=${ss})s.rgb=texelFetch(a1,p+ivec2(x,y),0).rgb;a+=vec4(s.rgb*s.a,s.a);}o=a/float(n*n);}`
      }),
      cam = new T.Camera(),
      s1 = new T.Scene(),
      s2 = new T.Scene(),
      o1 = new T.Mesh(new T.BufferGeometry(), m1),
      tri = new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)),
      o2 = new T.Mesh(tri, m2);
    o1.frustumCulled = o2.frustumCulled = false;
    s1.add(o1);
    s2.add(o2);
    const cc = rn.getClearColor(new T.Color()),
      ca = rn.getClearAlpha(),
      ac = rn.autoClear;
    rn.setClearColor(0, 0);
    rn.autoClear = false;
    for (const t of at) {
      rn.setRenderTarget(t);
      rn.clear();
    }
    ord.forEach((k, i) => {
      const g = new T.InstancedBufferGeometry();
      for (const a in k.g.attributes) g.setAttribute(a, k.g.attributes[a]);
      g.setIndex(k.g.index);
      g.instanceCount = k.az * k.el[2];
      o1.geometry = g;
      const sx = k.ppm / (k.w + PAD),
        sy = k.ppm / (k.h + PAD);
      m1.uniforms.uN.value.set(k.az, k.el[2], 0, 0);
      m1.uniforms.uB.value.set(k.W + PAD / 2 / k.ppm, sx, sy, 0.45 / Math.max(k.W, k.Hm));
      m1.uniforms.uV.value.fromArray([0, 1, 2, 3].map(j => (k.rows[j] ? k.rows[j].v0 : 0) - PAD / 2 / k.ppm));
      m1.uniforms.uE.value.set(k.el[0], k.el[1], 0);
      tmp.viewport.set(0, 0, k.bw * ss, k.bh * ss);
      rn.setRenderTarget(tmp);
      rn.clear();
      rn.render(s1, cam);
      at.forEach((t, j) => {
        if (i === ord.length - 1) t.texture.generateMipmaps = true; // 全部畫完才做縮圖
        const q = j + 1;
        t.viewport.set(k.x / q, k.y / q, k.bw / q, k.bh / q);
        m2.uniforms.uO.value.set(k.x / q, k.y / q, ss * q);
        rn.setRenderTarget(t);
        rn.render(s2, cam);
      });
    });
    rn.setRenderTarget(null);
    rn.setClearColor(cc, ca);
    rn.autoClear = ac;
    tmp.dispose();
    m1.dispose();
    m2.dispose();
    tri.dispose();
    at.forEach((t, j) => (I[j].value = t.texture));
    return at;
  };
  const at = paint();
  rn.domElement.addEventListener('webglcontextrestored', paint); // 圖集只存在顯示卡上，重啟後重畫
  // 每一種的尺寸、輪廓、切換距離放進一張小貼圖，頂點著色器去查
  data = new T.DataTexture(new Float32Array(KW * KN.length * 4), KW, KN.length, T.RGBAFormat, T.FloatType);
  KN.forEach((k, y) => {
    const o = y * KW * 4,
      d = data.image.data,
      [yc, A, B] = k.cr,
      p = PAD / 2;
    d.set([(k.x + p) / AW, (k.y + p) / AH, (k.w + PAD) / AW, (k.h + PAD) / AH], o);
    d.set([k.ppm / AW, k.ppm / AH, k.az, k.el[2]], o + 4);
    d.set([yc, A, B, k.pz], o + 8);
    d.set([k.el[0], k.el[1], k.W, k.bias], o + 12);
    d.set(k.far, o + 16);
    d.set([k.wind, k.w0, k.Hm, k.slope || 0], o + 20);
    const n = k.rows.length,
      un = {v0: Math.min(...k.rows.map(r => r.v0)), v1: Math.max(...k.rows.map(r => r.v1)), pr: new Float32Array(20)};
    k.rows.forEach(r => {
      for (let i = 0; i < 20; i++) {
        const a = r.v0 + ((r.v1 - r.v0) * i) / 20,
          b = a + (r.v1 - r.v0) / 20,
          q = 20 / (un.v1 - un.v0);
        for (let j = Math.max(0, ((a - un.v0) * q) | 0); j <= Math.min(19, ((b - un.v0) * q) | 0); j++) un.pr[j] = Math.max(un.pr[j], r.pr[i]);
      }
    });
    // 視差會讓取樣點往外挪一點，輪廓放寬百分之四
    [...k.rows, un].forEach((r, j) => {
      const h = hull(r.pr, r.v0, r.v1);
      for (let i = 1; i < 8; i += 2) h[i] = Math.min(k.W, h[i] * 1.04 + 0.5 / k.ppm);
      d.set(h, o + 24 + j * 8);
      if (j < n) d[o + (KW - 1) * 4 + j] = r.v0; // 各仰角列的底邊高度放在最後一格（最多兩列）
    });
    d[o + (KW - 1) * 4 + 2] = k.dim;
  });
  data.needsUpdate = true;
  build(at);
  window.__imp = {ms: performance.now() - t0, w: AW, h: AH, kinds: KN.length, ppm: KN.map(k => Math.round(k.ppm)), at: at[0]};
}
function build(at) {
  const g = new T.InstancedBufferGeometry(),
    p = [],
    ix = [];
  for (let l = 0; l < 4; l++) {
    p.push(-1, l, 0, 1, l, 0);
    if (l) ix.push(l * 2 - 2, l * 2 - 1, l * 2, l * 2, l * 2 - 1, l * 2 + 1);
  }
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
  g.setIndex(ix);
  buf = new Float32Array(CAP * 12);
  ib = new T.InstancedInterleavedBuffer(buf, 12, 1);
  ib.setUsage(T.DynamicDrawUsage);
  ['iA', 'iB', 'iC'].forEach((n, i) => g.setAttribute(n, new T.InterleavedBufferAttribute(ib, 4, i * 4)));
  g.instanceCount = 0;
  const mat = toon(
    {vertexColors: false, side: T.DoubleSide},
    {
      key: 'imp',
      uniforms: {uKind: {value: data}, uI0: I[0], uI1: I[1]},
      // iA：位置與縮放；iB：轉角、直向縮放、種類＋64×新格＋4096×舊格＋262144×樹蔭（0～31）、傾斜 x；iC：顏色、傾斜 z、遠近淡接、方位淡接
      vpars: `attribute vec4 iA,iB,iC;uniform highp sampler2D uKind;uniform vec3 uSun;varying vec2 vQ;
flat varying vec4 vO,vS,vE,vV,vM,vCw,vSn,vRt;flat varying vec3 vCo;${FADEV}`,
      vert: v =>
        '#undef USE_SHADOWMAP\n' +
        v.replace('#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);').replace(
          '#include <begin_vertex>',
          `int id=int(iB.z+.5),k_=id&63,f0=(id>>6)&63,f1=(id>>12)&63,lv=int(position.y+.5);
  #define KT(x) texelFetch(uKind,ivec2(x,k_),0)
  vec4 K0=KT(0),K1=KT(1),K2=KT(2),K3=KT(3),K4=KT(4),K5=KT(5),V0=KT(${KW - 1});
  float s=iA.w,sy=iB.y,cr=cos(iB.x),sr=sin(iB.x);
  vec3 V=cameraPosition-iA.xyz-vec3(0.,K2.x*sy,0.);float dh=max(length(V.xz),.01),ld=distance(cameraPosition,iA.xyz);vec2 D=V.xz/dh;
  float e=clamp(atan(V.y,dh),-1.2,1.35),ce=cos(e),se=sin(e);
  // 相對於這棵樹自己的方位，和新舊兩格各差幾度
  float fa=atan(D.x*cr-D.y*sr,D.y*cr+D.x*sr),st=6.2831853/K1.z;int j0=f0>>4,j1=f1>>4;
  float d0=fa-float(f0&15)*st,d1=fa-float(f1&15)*st,k=clamp((uTime+1.-iC.w)*${(1 / FADE).toFixed(3)},0.,1.);
  vS=vec4(sin(d0),cos(d0),sin(d1),cos(d1));
  float e0=K3.x+K3.y*float(j0),e1=K3.x+K3.y*float(j1),ic=1./max(ce,.3);
  vE=vec4(sin(e-e0),cos(e0)*ic,sin(e-e1),cos(e1)*ic);
  vO=vec4(K0.x+float(f0&15)*K0.z,K0.x+float(f1&15)*K0.z,K0.y+float(j0)*K0.w,K0.y+float(j1)*K0.w);
  vV=vec4(V0[j0],V0[j1],k,se*ic);
  // 輪廓：正在換仰角的用聯集，其餘用貼身的那一個
  int hr=k<1.&&j0!=j1?int(K1.w):j0;vec4 H=KT(6+hr*2+(lv>>1));vec2 h=(lv&1)==0?H.xy:H.zw;
  float A=K2.y,Bp=sqrt(K2.z*K2.z*ce*ce+A*A*se*se),Ad=sqrt(A*A*ce*ce+K2.z*K2.z*se*se);
  // 仰角和烘焙的那一列不同時高度要換算：樹幹在樹軸上，只差比例；樹冠中心以上離鏡頭較遠，另外算
  float de=e-e0;h.x=h.x>K2.x*cos(e0)?(h.x-K2.x*se*sin(de))/max(cos(de),.35):h.x/max(vE.y,.2);
  vM=vec4(K1.xy,K3.z,Ad*K2.w);vCw=vec4(1./A,1./Bp,K2.x*ce,K5.z);
  vec3 R=vec3(D.y,0.,-D.x),Up=vec3(-se*D.x,ce,-se*D.y),Dv=vec3(ce*D.x,se,ce*D.y);vec2 lf=lodF(iC.z);
  vSn=vec4(normalize(vec3(dot(uSun,R),dot(uSun,Up)*A/Bp,dot(uSun,Dv)*A/Ad)),lf.x);
  vRt=vec4(cr,sr,lf.y,V0.z*(1.-.9*float((id>>18)&31)/31.));vCo=vec3(floor(iC.x/65536.),mod(floor(iC.x/256.),256.),mod(iC.x,256.))*(1.6/255.);
  vQ=vec2(position.x*h.y,h.x);
  // 到了最遠處慢慢縮進地裡，不用網點淡掉
  float gone=1.-smoothstep(K4.x,K4.y,ld);s*=gone;sy*=gone;
  vec3 transformed=iA.xyz+R*(vQ.x*s)+Up*(vQ.y*mix(s,sy,ce*ce));
  if(K5.w>.5)transformed.y+=dot(vec2(iB.w,iC.y),R.xz)*vQ.x*s;else transformed.xz+=vec2(iB.w,iC.y)*(vQ.y*sy);
  float wk=K5.x*uWind*smoothstep(0.,3.,vQ.y+K5.y);
  transformed.x+=wk*sin(uTime*1.1+iA.x*.21+iA.z*.13)*.5;transformed.z+=wk*sin(uTime*.9+iA.z*.19)*.35;
  transformed+=normalize(cameraPosition-transformed)*(K3.w*s);`
        ),
      fpars: `uniform sampler2D uI0,uI1;varying vec2 vQ;flat varying vec4 vO,vS,vE,vV,vM,vCw,vSn,vRt;flat varying vec3 vCo;${CROWN}${GLOWL}
vec3 nw_;float cl_;`,
      frag: f =>
        '#undef USE_SHADOWMAP\n' +
        f
          .replace(
            '#include <map_fragment>',
            `{float dn=${IGN};if(dn>=vSn.w||dn<vRt.z)discard;
   vec2 c=vec2(vQ.x*vCw.x,(vQ.y-vCw.z)*vCw.y);float z=max(0.,1.-dot(c,c)),dv=vQ.y-vCw.z;
   // 這一點比樹軸近多少：樹冠鼓起來的份，扣掉視線傾斜時上遠下近的份（往下漸漸收回樹軸，接到樹幹）
   float f=z*vM.w-dv*vV.w*(dv>0.?1.:min(1.,z*3.)),fh=f*inversesqrt(1.+vV.w*vV.w);
   bool o=vV.z<1.&&fract(dn*7.31+.13)>=vV.z;vec2 sc=o?vS.zw:vS.xy,ek=o?vE.zw:vE.xy;
   vec2 p=vec2(clamp(vQ.x*sc.y+fh*sc.x,-vM.z,vM.z)+vM.z,clamp(vQ.y*ek.y+f*ek.x-(o?vV.y:vV.x),0.,vCw.w));
   vec2 uv=(o?vO.yw:vO.xz)+p*vM.xy;
   vec2 gx=dFdx(vQ),gy=dFdy(vQ);float lod=max(0.,.5*log2(max(dot(gx,gx),dot(gy,gy)))+log2(vM.x*float(textureSize(uI0,0).x))-.55);
   vec4 t=textureLod(uI0,uv,lod);float al=t.a*(1.+lod*.14);
   if(al<.42)discard;
   vec4 m=textureLod(uI1,uv,max(0.,lod-1.));vec3 q=t.rgb/max(t.a,.02),nn=m.rgb/max(m.a,.02)*2.-1.;
   // 葉色只染樹冠，樹幹只跟著明暗
   diffuseColor.rgb=q*q*mix(vec3(dot(vCo,vec3(.3333))),vCo,smoothstep(-1.25,-.85,c.y));nw_=vec3(nn.x*vRt.x+nn.z*vRt.y,nn.y,-nn.x*vRt.y+nn.z*vRt.x);cl_=crownL(vec3(c,sqrt(z)),vSn.xyz);}`
          )
          .replace(
            '#include <normal_fragment_begin>',
            'vec3 normal=normalize((viewMatrix*vec4(nw_,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;'
          )
          .replace('#include <lights_fragment_begin>', LITE)
          .replace('#include <lights_fragment_maps>', '')
          .replace('#include <lights_fragment_end>', 'cl_*=vRt.w;reflectedLight.directDiffuse*=cl_;')
          .replace('#include <opaque_fragment>', 'outgoingLight+=leafGlow(diffuseColor.rgb,normalize(vRel),SUNC,cl_);\n#include <opaque_fragment>')
    }
  );
  mesh = new T.Mesh(g, mat);
  mesh.frustumCulled = false;
  mesh.name = 'far';
  scene.add(mesh);
}
/** 清單填完：送出這次用到的長度 */
export function flushFar() {
  if (!mesh) return;
  mesh.geometry.instanceCount = far.n;
  mesh.visible = far.n > 0;
  ib.clearUpdateRanges();
  ib.addUpdateRange(0, far.n * 12);
  ib.needsUpdate = true;
}
