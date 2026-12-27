// 地形與遠山
import {HT, N, S, T, U, WORLD, clamp, sm} from './core.js';
import {clouds, tex, toon} from './mat.js';
import {scene} from './land.js';
import {SKY} from './sky.js';
import {buildGround, ground, sampler} from './groundcache.js';
import {STRATA} from './groundpaint.js';
// ---- 地形材質：平常查地面快取；裝置不支援時用逐像素計算的老材質
const legacy = q => {
  // 近地細節只在七十公尺內取樣；高畫質多疊一層旋轉過的，打散重複感
  const DET = q.shadow
    ? `   if(d<70.){vec2 u=w*.25+(a.rg-.5)*.6;vec3 t1=texture2D(uDet,u).rgb;float gd=(t1.r-.5)*.9,sd=t1.g-.5;${q.shadow > 1024 ? '{vec2 u2=mat2(.8,.6,-.6,.8)*w*.107;vec3 t2=texture2D(uDet,u2).rgb;gd+=(t2.r-.5)*.7;sd+=(t2.g-.5)*.5;}' : 'gd*=1.35;'}float gg=smoothstep(-.02,.055,diffuseColor.g-diffuseColor.r);diffuseColor.rgb*=1.+mix(sd,gd,gg)*.85*smoothstep(70.,14.,d);}`
    : '';
  return toon(
    {vertexColors: false, map: tex.color},
    {
      key: 'terrain',
      fpars: 'uniform sampler2D uNrm,uMask,uDet;uniform vec3 uTop,uHor;uniform float uLit;float vPd;vec3 wn0;',
      uniforms: {uNrm: {value: tex.n}, uDet: {value: tex.det}, uTop: SKY.uTop, uHor: SKY.uHor, uLit: SKY.uLit},
      // 網格只帶位置，貼圖座標由世界座標算
      vert: v =>
        v
          .replace('#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);')
          .replace('#include <uv_vertex>', `vMapUv=(modelMatrix*vec4(position,1.)).xz/${S.toFixed(1)}+.5;`),
      frag: f =>
        f
          .replace(
            '#include <normal_fragment_begin>',
            `vec3 wn=wn0;vec2 wxz=vRel.xz+cameraPosition.xz;float near=exp(-length(vRel)*.02);
   vec2 dn=texture2D(uNoise,wxz*.16).rg-texture2D(uNoise,wxz*.16+vec2(.02,.013)).rg;wn=normalize(wn+vec3(dn.x,0.,dn.y)*2.2*near);
   vec3 normal=normalize((viewMatrix*vec4(wn,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`
          )
          .replace(
            '#include <map_fragment>',
            `#include <map_fragment>
   {wn0=texture2D(uNrm,vMapUv).xyz*2.-1.;vec2 w=vRel.xz+cameraPosition.xz;float d=length(vRel);vec4 a=texture2D(uNoise,w*.045),b=texture2D(uNoise,w*.31),c=texture2D(uNoise,vec2(w.x*.9+w.y*.35,w.y*1.6)*.5);
   vec3 mk=texture2D(uMask,vMapUv).rgb;float g=mk.r;vPd=smoothstep(.40,.62,mk.g+(b.g-.5)*.25);diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.25,.24,.15),vec3(.36,.47,.17)*(.8+.4*b.g),smoothstep(12.,40.,d)*.85),vPd*.9);diffuseColor.rgb*=1.-.34*mk.b*smoothstep(18.,110.,d);float k=.86+.28*mix(b.g,a.g,smoothstep(10.,120.,d));diffuseColor.rgb*=k;
   diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.17,1.10,.90),smoothstep(.5,.68,a.r)*g*.8);
   diffuseColor.rgb*=1.+(c.b-.5)*.34*exp(-d*.03);
${DET}
   {float st=1.-(wn0.y),rk=smoothstep(.235,.37,st+(b.g-.5)*.16+(a.g-.5)*.10);${
     q.shadow
       ? `
    // 岩層傾向東南：同一組層面切過不同方向的崖壁，看起來就有平有斜
    float sy=vWY*1.02+.36*(w.x+w.y)+(a.r-.5)*2.6+(b.r-.5)*.30;vec2 rx=vec2(w.y+w.x*.25,sy)*.15,rz=vec2(w.x-w.y*.25,sy)*.15,dx1=dFdx(rx),dy1=dFdy(rx),dx2=dFdx(rz),dy2=dFdy(rz);
    if(rk>.004){float kx=smoothstep(.40,.60,abs(wn0.x)/(abs(wn0.x)+abs(wn0.z)+1e-4));vec2 r=mix(textureGrad(uDet,rz,dx2,dy2).ba,textureGrad(uDet,rx,dx1,dy1).ba,kx);
     r.y=max(r.y,smoothstep(.50,.62,c.b*.55+a.g*.45));vec3 rc=mix(vec3(.31,.31,.285),mix(vec3(.50,.44,.325),vec3(.60,.53,.40),a.r),smoothstep(.25,.75,r.y));rc*=.40+1.18*r.x;rc*=.88+.24*b.g;rc=mix(rc,vec3(.30,.29,.25),smoothstep(.50,.66,c.g*.5+a.b*.5)*.35);
     float mo=smoothstep(.50,.66,a.g*.62+b.r*.38);rc=mix(rc,diffuseColor.rgb*(.72+.5*r.x),mo*.62);diffuseColor.rgb=mix(diffuseColor.rgb,rc,rk*.94);}`
       : `if(rk>.004){float wy=vWY+a.r*1.3+b.g*.22,ly=textureLod(uNoise,vec2(wy*.035,.37),0.).g*.62+textureLod(uNoise,vec2(wy*.17,w.x*.004),0.).b*.38;vec3 rc=mix(vec3(.36,.325,.24),vec3(.53,.485,.375),smoothstep(.34,.64,ly));rc*=.86+.28*b.g;rc=mix(rc,diffuseColor.rgb,smoothstep(.55,.72,a.g)*.45);diffuseColor.rgb=mix(diffuseColor.rgb,rc,rk*.85);}`
   }}}`
          )
          .replace(
            '#include <opaque_fragment>',
            `if(vPd>.01){vec3 dr=normalize(vRel);vec2 w=vRel.xz+cameraPosition.xz;vec2 rp=(texture2D(uNoise,w*.22+uTime*.012).gb-.5)*.10;vec3 r=reflect(dr,normalize(vec3(rp.x,1.,rp.y)));float fr=.10+.80*pow(max(1.-max(-dr.y,0.),0.),3.);outgoingLight=mix(outgoingLight,mix(uHor,uTop,smoothstep(0.,.55,r.y)),fr*vPd*mix(1.,.16,smoothstep(10.,42.,length(vRel))));}
   #include <opaque_fragment>`
          )
    }
  );
};
// 查快取的材質：底色一次、法線與草量一次、近處加一張細節；岩壁另外從側面取樣，平地不付這筆
const cached = q => {
  const cl = clouds();
  return toon(
    {vertexColors: false},
    {
      key: 'terrain' + (cl ? 'c' : ''),
      uniforms: {...ground().u, uTop: SKY.uTop, uHor: SKY.uHor},
      vpars: 'varying vec2 vW;' + (cl ? 'varying float vCs;uniform sampler2D uNoise;uniform float uNight,uWarm;' : ''),
      vert: v =>
        v.replace('#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);').replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
   vW=position.xz+modelMatrix[3].xz;${cl ? 'vCs=smoothstep(.47,.60,textureLod(uNoise,vW*.0021+uTime*vec2(.0036,.0015),0.).r)*(1.-uNight)*(1.-uWarm);' : ''}`
        ),
      fpars: `uniform sampler2D uDet;uniform vec3 uTop,uHor;varying vec2 vW;${cl ? 'varying float vCs;' : ''}${sampler()}
   vec4 gA,gN;float gWet;`,
      frag: f =>
        [
          // 這些在地形上都沒開，拿掉讓著色器短一點
          'alphamap_pars_fragment',
          'aomap_pars_fragment',
          'emissivemap_pars_fragment',
          'bumpmap_pars_fragment',
          'normalmap_pars_fragment',
          'alphamap_fragment',
          'alphatest_fragment',
          'alphahash_fragment',
          'normal_fragment_maps',
          'emissivemap_fragment',
          'lights_fragment_maps',
          'aomap_fragment'
        ]
          .reduce((s, k) => s.replace(`#include <${k}>`, ''), f)
          // 明暗階調用算的，和 mat.js 的 grad 貼圖同一條曲線
          .replace(
            '#include <gradientmap_pars_fragment>',
            'vec3 getGradientIrradiance(vec3 normal,vec3 lightDirection){float x=dot(normal,lightDirection)*.5+.5;return vec3(.1+.42*smoothstep(.4,.56,x)+.48*smoothstep(.56,.86,x));}'
          )
          .replace(
            '#include <map_fragment>',
            `float gR=gGet(vW,gA,gN);diffuseColor.rgb=gA.rgb;
   vec2 sx=vec2(vW.y+vW.x*.25,${STRATA('vWY', 'vW')})*.15,sz=vec2(vW.x-vW.y*.25,sx.y/.15)*.15,x1=dFdx(sx),y1=dFdy(sx),x2=dFdx(sz),y2=dFdy(sz);
   if(gA.a>.02){float nx=abs(gN.x-.5),nz=abs(gN.y-.5),kx=smoothstep(.40,.60,nx/(nx+nz+1e-4));vec2 r=kx<.5?textureGrad(uDet,sz,x2,y2).ba:textureGrad(uDet,sx,x1,y1).ba;
    diffuseColor.rgb*=mix(1.,(.44+1.12*r.x)*mix(.80,1.06,smoothstep(.25,.75,r.y)),gA.a);}
   else if(gR<14.){vec2 t=texture2D(uDet,vW*.5).rg-.5;diffuseColor.rgb*=1.+mix(t.g*1.45,t.r*.95,gN.b)*smoothstep(14.,3.,gR);}
   gWet=smoothstep(.56,.70,gN.a+uRain*.36);diffuseColor.rgb*=1.-uRain*.24*(1.-gN.b*.6);`
          )
          .replace(
            '#include <normal_fragment_begin>',
            `vec3 wn=vec3(gN.x*2.-1.,0.,gN.y*2.-1.);wn.y=sqrt(max(.02,1.-dot(wn.xz,wn.xz)));vec3 normal=normalize((viewMatrix*vec4(wn,0.)).xyz);vec3 nonPerturbedNormal=normal;float faceDirection=1.;`
          )
          .replace(
            '#include <opaque_fragment>',
            `if(gWet>.01){vec3 dr=normalize(vRel);vec2 rp=(texture2D(uNoise,vW*.22+uTime*.012).gb-.5)*.10;vec3 r=reflect(dr,normalize(vec3(rp.x,1.,rp.y)));float fr=.10+.80*pow(max(1.-max(-dr.y,0.),0.),3.);outgoingLight=mix(outgoingLight,mix(uHor,uTop,smoothstep(0.,.55,r.y)),fr*gWet*mix(1.,.16,smoothstep(10.,42.,length(vRel))));}
   #include <opaque_fragment>`
          )
          .replace(
            '#include <fog_fragment>',
            `${cl ? 'gl_FragColor.rgb*=1.-vCs*vec3(.20,.17,.12);' : ''}gl_FragColor.rgb=grade(aerial(gl_FragColor.rgb,vRel,vWY));`
          )
    }
  );
};

// ---- 地形網格：四分樹。每塊都是 64×64 格，遠的一塊蓋四倍大，繪製次數比固定分塊少一半以上
const TILES = [];
const Q = 64;
export function buildTerrain(q) {
  const step = S / (N - 1),
    w = Q + 1,
    I = [],
    rim = [];
  for (let j = 0; j < Q; j++)
    for (let i = 0; i < Q; i++) {
      const a = j * w + i;
      I.push(a, a + w, a + 1, a + 1, a + w, a + w + 1);
    }
  // 裙邊：沿邊界繞一圈往下垂，遮住不同精細度接合處的縫
  for (let i = 0; i < Q; i++) rim.push(i);
  for (let i = 0; i < Q; i++) rim.push(i * w + Q);
  for (let i = Q; i > 0; i--) rim.push(Q * w + i);
  for (let i = Q; i > 0; i--) rim.push(i * w);
  rim.forEach((a, k) => {
    const b = rim[(k + 1) % rim.length],
      p = w * w + k,
      r = w * w + ((k + 1) % rim.length);
    I.push(a, b, p, b, r, p);
  });
  const index = new T.Uint16BufferAttribute(I, 1),
    at = {};
  [1, 2, 4].forEach((s, l) => {
    const n = (N - 1) / Q / s;
    for (let cj = 0; cj < n; cj++)
      for (let ci = 0; ci < n; ci++) {
        const p = new Float32Array((w * w + rim.length) * 3),
          cx = -S / 2 + (ci + 0.5) * Q * s * step,
          cz = -S / 2 + (cj + 0.5) * Q * s * step,
          box = new T.Box3();
        for (let j = 0; j < w; j++)
          for (let i = 0; i < w; i++) {
            const gi = (ci * Q + i) * s,
              gj = (cj * Q + j) * s;
            p.set([-S / 2 + gi * step - cx, HT[gj * N + gi], -S / 2 + gj * step - cz], (j * w + i) * 3);
          }
        rim.forEach((a, k) => p.set([p[a * 3], p[a * 3 + 1] - 3 - l * 2, p[a * 3 + 2]], (w * w + k) * 3));
        const g = new T.BufferGeometry();
        g.setAttribute('position', new T.BufferAttribute(p, 3));
        g.setIndex(index);
        const m = new T.Mesh(g);
        m.position.set(cx, 0, cz);
        m.receiveShadow = true;
        m.frustumCulled = false; // 自己用外框剔除，比包圍球準
        m.matrixAutoUpdate = false;
        m.updateMatrix();
        m.updateMatrixWorld(); // 要不要顯示是畫之前才決定的，那時矩陣已經更新過了（見 matrices.js）；沒先算好，第一次出現的那一幀會畫在原點
        m.visible = false;
        m.renderOrder = 1; // 地面最後畫：被草、樹、房子擋住的部分不必著色
        scene.add(m);
        g.computeBoundingBox();
        box.copy(g.boundingBox).translate(m.position);
        TILES.push((at[[l, ci, cj]] = {m, l, box, kids: []}));
        if (l)
          for (const [a, b] of [
            [0, 0],
            [1, 0],
            [0, 1],
            [1, 1]
          ])
            at[[l, ci, cj]].kids.push(at[[l - 1, ci * 2 + a, cj * 2 + b]]);
      }
  });
  // 近於這個距離就換細一級；和舊版 LOD 的換級距離相當
  const near = [q.lod1 * 0.43, q.lod1 * 1.3],
    top = TILES.filter(t => t.l === 2),
    fr = new T.Frustum(),
    pm = new T.Matrix4();
  const walk = (t, c) => {
    if (!fr.intersectsBox(t.box)) return;
    if (t.l && t.box.distanceToPoint(c) < near[t.l - 1]) t.kids.forEach(k => walk(k, c));
    else t.m.visible = true;
  };
  // 不論誰來畫（主畫面、留影、俯視工具），畫之前都先補快取、選分塊
  scene.onBeforeRender = (rn, s, cam) => {
    const t = U.uTime.value;
    // 最細一層的中心往鏡頭靠一點：貼著鏡頭的地面放得最大，最需要細節
    const p = U.uPlayer.value,
      dx = cam.position.x - p.x,
      dz = cam.position.z - p.z,
      k = Math.min(0.2, 1.3 / (Math.hypot(dx, dz) + 0.01));
    eye.x = p.x + dx * k;
    eye.z = p.z + dz * k;
    ground()?.tick(eye, clamp(t - last, 0, 0.1));
    last = t;
    fr.setFromProjectionMatrix(pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    for (const t of TILES) t.m.visible = false;
    for (const t of top) walk(t, cam.position);
    for (const f of onView) f(cam, fr);
  };
  hills();
}
let last = 0;
const eye = {x: 0, z: 0};
/** 每次畫場景之前要做的事（草場換格、剔除），收到 (相機, 視錐) */
export const onView = [];
let use = null;
/** 建築擺好、遮罩定稿之後呼叫：畫出地面快取並換上材質 */
export function dressTerrain(q, rn) {
  const gc = buildGround(q, rn) && cached(q);
  let old = null;
  use = v => {
    const m = v && gc ? gc : (old ??= legacy(q));
    for (const t of TILES) t.m.material = m;
  };
  use(true);
}
/** 地面的底色讀回來了沒；撒草之前要等它 */
export const groundReady = () => ground()?.ready;
/** 測速用：false 換回逐像素計算的老材質，比較地面快取省了多少 */
export const groundCache = v => use?.(v);
function hills() {
  // 地圖外十五公里內的真實山稜：二格山、筆架、南港山系；西北是臺北盆地
  const ns = (x, z) => {
    const g = tex.noise.image,
      u = (((((x * 0.00042) % 1) + 1) % 1) * 255) | 0,
      v = (((((z * 0.00042) % 1) + 1) % 1) * 255) | 0;
    return g.data[(v * 256 + u) * 4] / 255;
  };
  const {ring, seg, h: fh} = WORLD.far,
    pos = [],
    col = [],
    ix = [];
  for (let j = 0; j <= ring; j++)
    for (let i = 0; i <= seg; i++) {
      const t = (i / seg) * 4,
        sd = Math.min(3, t | 0),
        f = (t - sd) * 2 - 1;
      let [ex, ez] = [
        [f, -1],
        [1, f],
        [-f, 1],
        [-1, -f]
      ][sd];
      if (i === seg) {
        ex = -1;
        ez = -1;
      }
      const k = j / ring,
        r = 450 + Math.pow(k, 1.75) * 2300,
        cr = Math.hypot(ex, ez),
        q = 450 + (r - 450) / (1 - k + cr * k),
        x = ex * q,
        z = ez * q,
        y = fh[j * (seg + 1) + i];
      pos.push(x, j ? y - 0.25 : y, z);
      const lo = 1 - sm(3, 14, y),
        // 山坡是林下的暗綠，和樹叢之間的空隙接得起來；低處的田才亮
        c = new T.Color().setHSL(0.268 + ns(x * 3, z * 3) * 0.05 - lo * 0.063, 0.33 - lo * 0.01, 0.185 + ns(x * 5, z * 4) * 0.08 + lo * 0.17);
      col.push(c.r, c.g, c.b);
    }
  for (let j = 0; j < ring; j++)
    for (let i = 0; i < seg; i++) {
      const a = j * (seg + 1) + i,
        b = a + seg + 1;
      ix.push(a, a + 1, b, a + 1, b + 1, b);
    }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(col, 3));
  g.setIndex(ix);
  g.computeVertexNormals();
  const m = new T.Mesh(g, toon({side: T.DoubleSide}, {brush: 1, key: 'far'}));
  m.frustumCulled = false;
  scene.add(m);
}
