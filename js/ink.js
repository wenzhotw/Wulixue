// 墨線：把任何模型變成「正在畫」的樣子。稜線用會變粗細的筆畫描出來，面上只有一層淡墨與紙色
import {T, U, V3, clamp, rng} from './core.js';
import {QPOS} from './geo.js';
import {FOG, tex} from './mat.js';
const VS = `varying vec3 vRel;varying float vWY;uniform float uInk;`;
// ---- 稜線：每一段是一個面向鏡頭的四邊形，在頂點著色器裡展開寬度
// road：中間留白、兩邊一條細線，像畫裡的山路
const lineMat = (u, px = 0, near = 0, road = 0, thin = 1) =>
  new T.ShaderMaterial({
    transparent: true,
    side: T.DoubleSide,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
    uniforms: {...U, uPx: {value: px}, uNearD: {value: near}, ...u},
    vertexShader: `uniform float uPx,uNearD;attribute vec3 a,b;attribute vec3 kd;varying vec2 vU;varying float vK,vS;${VS}
    void main(){float g=clamp((uInk*1.25-kd.x)/.25,0.,1.);vK=floor(kd.y)*.1;if(vK<=0.)vK=1.;vS=fract(kd.y);
     vec4 A=modelViewMatrix*vec4(a,1.),B=modelViewMatrix*vec4(b,1.);vec3 d=B.xyz-A.xyz;float L=length(d);d/=max(L,1e-4);
     // 起筆收筆略微出頭，像手畫的線
     A.xyz-=d*.02;B.xyz=mix(A.xyz,B.xyz+d*.03,g);float t=position.x;vec3 p=mix(A.xyz,B.xyz,t);vec3 s=normalize(cross(d,-p));
     float w=kd.z*(${road ? '1.' : '.55+.75*sin(3.1416*clamp(t*.86+.1,0.,1.))'})*${thin.toFixed(2)}*max(clamp(-p.z*.0016+.006,.007,.05),-p.z*uPx);p+=s*position.y*w+vec3(0.,0.,w*.6);
     vU=vec2(t*L*2.2+vS*9.,position.y);vec4 m=vec4(p,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=cameraPosition.y+vRel.y;gl_Position=projectionMatrix*m;
     if(uNearD>0.){float z=max(p.z,-uNearD);gl_Position.z=(projectionMatrix[2][2]*z+projectionMatrix[3][2])/-z*gl_Position.w;}if(g<=0.)gl_Position=vec4(2.,2.,2.,1.);}`,
    fragmentShader: `precision highp float;varying vec3 vRel;varying float vWY;varying vec2 vU;varying float vK,vS;uniform sampler2D uNoise;uniform float uFade;${FOG}
    void main(){float n=texture2D(uNoise,vec2(vU.x*.16,vU.y*.10+vS)).b,e=1.-smoothstep(.55+n*.35,1.,abs(vU.y));float a=e*smoothstep(.18,.42,n+.30)*uFade;if(a<.03)discard;
     vec3 k=mix(vec3(.030,.026,.030),vec3(.20,.22,.30),uNight*.8);${road ? 'float m=smoothstep(.66,.56,abs(vU.y)+(n-.5)*.10);k=mix(k,vec3(.93,.90,.80)*mix(1.,.45,uNight),m);a=mix(a,uFade*1.05,m);' : ''}
     gl_FragColor=vec4(grade0(aerial(k,vRel,vWY)),a*.92*vK);}`
  });
// ---- 面：紙色打底，依受光畫淡墨；邊緣留白
const washMat = u =>
  new T.ShaderMaterial({
    transparent: true,
    side: T.DoubleSide,
    uniforms: {...U, ...u},
    vertexShader: `${QPOS}varying vec3 vN,vP,vH;varying float vC;${VS}attribute vec4 color;void main(){vP=POSITION;vN=mat3(modelMatrix)*normal;vC=dot(color.rgb,vec3(.3,.59,.11));vH=color.rgb/max(vC,.02);vec4 m=modelViewMatrix*vec4(POSITION,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=cameraPosition.y+vRel.y;gl_Position=projectionMatrix*m;}`,
    fragmentShader: `precision highp float;varying vec3 vRel,vN,vP,vH;varying float vWY,vC;uniform sampler2D uNoise;uniform float uInk,uFade,uHue;${FOG}
    void main(){vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;vec2 q=vP.xz*.21+vP.y*vec2(.17,.23);float a=texture2D(uNoise,q).g,b=texture2D(uNoise,q*2.7+.3).b;
     float k=smoothstep(0.,.22,uInk*1.3-.08-a*.55-vP.y*.04);if(k<=.01)discard;
     float l=clamp(dot(n,uSun)*.5+.5,0.,1.),sh=smoothstep(.62,.30,l+(b-.5)*.30)*.55+smoothstep(.35,.75,1.-vC*2.2)*.18;vec3 c=mix(vec3(.90,.855,.745),vec3(.30,.30,.31),sh*(.55+.6*a));
     c*=mix(vec3(1.),clamp(vH,.55,1.5),uHue*smoothstep(.15,.7,a+.25)*.8);c*=mix(1.,.42,uNight);float al=k*uFade*(.60+.25*sh);gl_FragColor=vec4(grade0(aerial(c,vRel,vWY)),al);}`
  });
// ---- 有機形體（動物、樹）的輪廓：背面沿法線往外推一圈，粗細隨雜訊變化
const hullMat = (u, w) =>
  new T.ShaderMaterial({
    transparent: true,
    side: T.BackSide,
    depthWrite: false,
    uniforms: {...U, ...u, uW: {value: w}},
    vertexShader: `${QPOS}uniform float uW;uniform sampler2D uNoise;varying float vA;${VS}
    void main(){float n=textureLod(uNoise,POSITION.xy*.7+POSITION.zz*.4,0.).g;vec4 m=modelViewMatrix*vec4(POSITION,1.);vec3 N=normalize(normalMatrix*normal);m.xyz+=N*uW*(.35+1.5*n)*clamp(-m.z*.10,.6,3.);
     vA=clamp(uInk*1.5-n*.5,0.,1.);vRel=transpose(mat3(viewMatrix))*m.xyz;vWY=cameraPosition.y+vRel.y;gl_Position=projectionMatrix*m;}`,
    fragmentShader: `precision highp float;varying vec3 vRel;varying float vWY,vA;uniform float uFade;${FOG}
    void main(){if(vA<.02)discard;gl_FragColor=vec4(grade0(aerial(mix(vec3(.035,.03,.033),vec3(.20,.22,.30),uNight*.8),vRel,vWY)),vA*uFade*.9);}`
  });
const cache = new Map();
/** 取出模型的稜線，太密的模型只留長而明顯的，最多 max 段 */
function edges(g, max, ang) {
  const key = g.uuid + max;
  if (cache.has(key)) return cache.get(key);
  const e = new T.EdgesGeometry(g, ang).attributes.position,
    n = e.count / 2,
    L = [];
  for (let i = 0; i < n; i++) {
    const a = V3().fromBufferAttribute(e, i * 2),
      b = V3().fromBufferAttribute(e, i * 2 + 1),
      l = a.distanceTo(b);
    if (l > 0.03) L.push([a, b, l]);
  }
  L.sort((p, q) => q[2] - p[2]);
  L.length = Math.min(L.length, max);
  let lo = 1e9,
    hi = -1e9;
  for (const [a, b] of L) {
    lo = Math.min(lo, a.y, b.y);
    hi = Math.max(hi, a.y, b.y);
  }
  const R = rng(L.length + 7),
    A = new Float32Array(L.length * 3),
    B = new Float32Array(L.length * 3),
    K = new Float32Array(L.length * 3);
  L.forEach(([a, b, l], i) => {
    const s = R() < 0.5;
    (s ? a : b).toArray(A, i * 3);
    (s ? b : a).toArray(B, i * 3);
    // 先畫下面、先畫長的
    K.set(
      [
        clamp(((Math.min(a.y, b.y) - lo) / (hi - lo + 0.01)) * 0.62 + (1 - Math.min(1, l / 1.6)) * 0.25 + R() * 0.12),
        R(),
        0.8 + 0.5 * R() + Math.min(0.7, l * 0.2)
      ],
      i * 3
    );
  });
  const o = new T.InstancedBufferGeometry();
  o.setAttribute('position', new T.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3));
  o.setIndex([0, 1, 2, 0, 2, 3]);
  o.setAttribute('a', new T.InstancedBufferAttribute(A, 3));
  o.setAttribute('b', new T.InstancedBufferAttribute(B, 3));
  o.setAttribute('kd', new T.InstancedBufferAttribute(K, 3));
  o.instanceCount = L.length;
  g.boundingSphere || g.computeBoundingSphere();
  o.boundingSphere = g.boundingSphere.clone();
  cache.set(key, o);
  return o;
}
/** 回傳一個可以放進場景的群組；ink 從 0 到 1 是畫的進度，fade 是整體濃淡，hue 是畫完之後染上的淡彩 */
export function inked(g, {max = 900, angle = 32, hull = 0, px = 0, w = 1} = {}) {
  const u = {uInk: {value: 0}, uFade: {value: 1}, uHue: {value: 0}},
    o = new T.Group(),
    m = new T.Mesh(g, washMat(u)),
    l = hull ? new T.Mesh(g, hullMat(u, hull)) : new T.Mesh(edges(g, max, angle), lineMat(u, px, 0, 0, w));
  m.renderOrder = 2.2;
  l.renderOrder = hull ? 2.1 : 2.3;
  o.add(m, l);
  o.userData = {
    u,
    set ink(v) {
      u.uInk.value = v;
      o.visible = v > 0;
    },
    get ink() {
      return u.uInk.value;
    },
    set fade(v) {
      u.uFade.value = v;
    },
    set hue(v) {
      u.uHue.value = v;
    }
  };
  o.visible = false;
  return o;
}
// ---- 墨林：一大片用筆點出來的樹，立牌朝向鏡頭，由近到遠一棵棵長出來
let atlas;
function woodsAtlas() {
  if (atlas) return atlas;
  const n = 256,
    c = document.createElement('canvas');
  c.width = n * 4;
  c.height = n;
  const g = c.getContext('2d'),
    R = rng(1891);
  // 一筆：沿著折線放很多小圓，粗細與濃淡都在變
  const stroke = (P, w0, w1, a) => {
    for (let i = 1; i < P.length; i++) {
      const [ax, ay] = P[i - 1],
        [bx, by] = P[i],
        m = Math.ceil(Math.hypot(bx - ax, by - ay) / 1.1);
      for (let k = 0; k < m; k++) {
        const t = (i - 1 + k / m) / (P.length - 1),
          r = (w0 + (w1 - w0) * t) * (0.78 + 0.44 * R());
        g.fillStyle = `rgba(30,27,26,${a * (0.55 + 0.45 * R())})`;
        g.beginPath();
        g.arc(ax + ((bx - ax) * k) / m + (R() - 0.5) * 0.9, ay + ((by - ay) * k) / m, r, 0, 7);
        g.fill();
      }
    }
  };
  // 一團葉：先鋪淡墨，再用短筆在下緣加深
  const dab = (x, y, r, hue) => {
    const q = g.createRadialGradient(x, y - r * 0.2, r * 0.1, x, y, r);
    q.addColorStop(0, `rgba(${hue},.34)`);
    q.addColorStop(0.72, `rgba(${hue},.30)`);
    q.addColorStop(1, `rgba(${hue},0)`);
    g.fillStyle = q;
    g.beginPath();
    for (let i = 0; i <= 18; i++) {
      const t = (i / 18) * 6.283,
        k = r * (0.82 + 0.28 * R());
      g[i ? 'lineTo' : 'moveTo'](x + Math.cos(t) * k * 1.18, y + Math.sin(t) * k * 0.86);
    }
    g.fill();
    for (let i = 0; i < 9; i++) {
      const t = 0.25 + R() * 2.7,
        k = r * (0.45 + 0.55 * R()),
        X = x + Math.cos(t) * k * 1.12,
        Y = y + Math.sin(t) * k * 0.8;
      stroke(
        [
          [X, Y],
          [X + (R() - 0.5) * 9, Y - 2 - R() * 4]
        ],
        1.5 + R() * 1.5,
        0.7,
        0.5
      );
    }
  };
  for (let v = 0; v < 4; v++) {
    g.save();
    g.beginPath();
    g.rect(v * n + 1, 0, n - 2, n);
    g.clip();
    g.translate(v * n + n / 2, n - 6);
    const h = [150, 168, 134, 186][v],
      lean = (R() - 0.5) * 26,
      top = [lean, -h],
      br = [];
    stroke([[-2, 0], [lean * 0.25, -h * 0.35], [lean * 0.7, -h * 0.7], top], 6.4, 2.2, 0.75);
    for (let i = 0; i < 6; i++) {
      const t = 0.42 + i * 0.09,
        s = i & 1 ? 1 : -1,
        L = (30 + R() * 30) * (1.15 - t * 0.5),
        e = [lean * t + s * L, -h * t - L * 0.55];
      stroke([[lean * t, -h * t], [lean * t + s * L * 0.55, -h * t - L * 0.2], e], 2.8, 1, 0.7);
      br.push(e);
    }
    br.push(top, [lean * 0.6, -h * 0.86]);
    const hues = ['52,62,50', '64,74,54', '46,54,52'];
    for (const [x, y] of br) for (let k = 0; k < 2; k++) dab(x + (R() - 0.5) * 26, y - 10 + (R() - 0.5) * 20, 20 + R() * 15, hues[(R() * 3) | 0]);
    for (let i = 0; i < 7; i++) dab(lean * 0.8 + (R() - 0.5) * 92, -h * 0.92 + (R() - 0.5) * 46, 18 + R() * 16, hues[(R() * 3) | 0]);
    g.restore();
  }
  atlas = new T.CanvasTexture(c);
  atlas.colorSpace = T.NoColorSpace; // 直接當成螢幕上的顏色用
  atlas.anisotropy = 2;
  atlas.premultiplyAlpha = true;
  return atlas;
}
/** items：[x, y, z, 高度, 出現順序 0–1] */
export function inkWoods(items, haze = 0.0052) {
  const u = {uInk: {value: 0}, uFade: {value: 1}, uT: {value: woodsAtlas()}},
    R = rng(items.length),
    q = new Float32Array(items.length * 4),
    k = new Float32Array(items.length * 2),
    g = new T.InstancedBufferGeometry();
  // 由遠到近排好，半透明的樹才會正確疊在一起
  items.forEach(([x, y, z, h, d], i) => {
    q.set([x, y, z, h], i * 4);
    k.set([d, ((R() * 4) | 0) + (R() < 0.5 ? 0 : 10)], i * 2);
  });
  g.setAttribute('position', new T.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, 0.5, 1, 0, -0.5, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('q', new T.InstancedBufferAttribute(q, 4));
  g.setAttribute('k', new T.InstancedBufferAttribute(k, 2));
  g.instanceCount = items.length;
  const o = new T.Mesh(
    g,
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      premultipliedAlpha: true,
      blending: T.CustomBlending,
      blendSrc: T.OneFactor,
      blendDst: T.OneMinusSrcAlphaFactor,
      uniforms: {...U, ...u},
      vertexShader: `attribute vec4 q;attribute vec2 k;varying vec2 vU;varying float vG;${VS}
      void main(){float fl=step(9.,k.y),v=k.y-10.*fl;vG=clamp((uInk*1.35-k.x)/.35,0.,1.);vec2 c=normalize(cameraPosition.xz-q.xz);vec3 s=vec3(c.y,0.,-c.x),p=q.xyz+s*position.x*q.w*.98+vec3(0.,position.y*q.w,0.);
       vU=vec2((v+mix(position.x+.5,.5-position.x,fl))/4.,position.y);vRel=p-cameraPosition;vWY=p.y;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);if(vG<=0.)gl_Position=vec4(2.,2.,2.,1.);}`,
      fragmentShader: `precision highp float;varying vec3 vRel;varying float vWY,vG;varying vec2 vU;uniform sampler2D uT,uNoise;uniform float uFade;${FOG}
      void main(){vec4 t=texture2D(uT,vU);float n=texture2D(uNoise,vU*vec2(3.,1.)+vG*.02).g,r=smoothstep(0.,.18,vG*1.25-vU.y*.9-n*.18)*uFade;if(t.a*r<.02)discard;
       vec3 c=mix(t.rgb/max(t.a,.01),vec3(.80,.78,.71),1.-exp(-length(vRel)*${haze.toFixed(4)}));gl_FragColor=vec4(mix(c,c*vec3(.55,.62,.85),uNight*.8),1.)*t.a*r;}`
    })
  );
  o.frustumCulled = false;
  o.renderOrder = 2.05;
  o.visible = false;
  const w = new T.Group();
  w.add(o);
  w.userData = {
    set ink(v) {
      u.uInk.value = v;
      o.visible = v > 0;
    },
    set fade(v) {
      u.uFade.value = v;
    },
    set hue(v) {}
  };
  return w;
}
/** 很多線段一次畫。L 的每一項是 [起點, 終點, 出現順序 0–1, 粗細, 濃淡 0.1–1]；near 之外的東西都不會擋住線 */
function strokes(L, px, near, road) {
  const u = {uInk: {value: 0}, uFade: {value: 1}},
    n = L.length,
    R = rng(n),
    A = new Float32Array(n * 3),
    B = new Float32Array(n * 3),
    K = new Float32Array(n * 3);
  L.forEach(([a, b, t, w, ton = 1], i) => {
    A.set(a, i * 3);
    B.set(b, i * 3);
    K.set([t * 0.96, Math.round(ton * 10) + R() * 0.98, road ? w : w * (0.8 + 0.45 * R())], i * 3);
  });
  const g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('a', new T.InstancedBufferAttribute(A, 3));
  g.setAttribute('b', new T.InstancedBufferAttribute(B, 3));
  g.setAttribute('kd', new T.InstancedBufferAttribute(K, 3));
  g.instanceCount = n;
  const o = new T.Mesh(g, lineMat(u, px, near, road));
  o.frustumCulled = false;
  o.renderOrder = 2.4;
  return wrap(o, u);
}
/** 沿著一串點 [x,y,z] 畫一條路，從第一點畫到最後一點；px 是每公尺距離的最小寬度 */
export const inkPath = (P, px = 0.0062, show = () => true) =>
  strokes(
    P.slice(1)
      .map((p, i) => [P[i], p, i / P.length, 1])
      .filter(([a, b]) => show(a) || show(b)),
    px,
    30,
    1
  );
/**
 * 山的輪廓與皴。從 eye 看向 dir，沿每個方位往外找被前山擋住的稜線，接成一筆一筆；
 * 看得見的坡面上再順著落水的方向補短筆。height 是地形高度，hide 是不畫的地方（例如水面）。
 */
export function inkHills({eye, dir, half = 0.86, near = 62, far = 640, hide = () => false}, height) {
  const da = 0.006,
    n = Math.ceil((half * 2) / da),
    base = Math.atan2(dir.x, dir.z),
    rows = [],
    seen = [];
  for (let i = 0; i <= n; i++) {
    const a = base - half + i * da,
      sx = Math.sin(a),
      sz = Math.cos(a),
      L = [];
    let top = -9,
      at = 0,
      last = 0;
    for (let d = near; d < far; d += 1.1 + d * 0.006) {
      const x = eye.x + sx * d,
        z = eye.z + sz * d;
      if (Math.abs(x) > 449 || Math.abs(z) > 449) break;
      const e = (height(x, z) - eye.y) / d;
      if (e > top) {
        // 前一個最高點之後有一段看不見，它就是一條稜線
        if (d - last > 5 + d * 0.035 && at) L.push(at);
        top = e;
        at = last = d;
        if (((i * 7919 + ((d * 31) | 0)) & 7) === 0) seen.push([x, z, d]);
      }
    }
    if (at) L.push(at);
    rows.push({sx, sz, L});
  }
  // 相鄰方位、距離相近的稜線點接在一起
  const open = [],
    done = [];
  rows.forEach(({sx, sz, L}, i) => {
    const free = new Set(L);
    for (const c of [...open]) {
      let b = null;
      for (const d of free) if (Math.abs(d - c.d) < 4 + c.d * 0.055 && (b == null || Math.abs(d - c.d) < Math.abs(b - c.d))) b = d;
      if (b != null) {
        c.P.push([sx, sz, b]);
        c.d = b;
        c.i = i;
        free.delete(b);
      } else if (i - c.i > 2) {
        open.splice(open.indexOf(c), 1);
        done.push(c);
      }
    }
    for (const d of free) open.push({P: [[sx, sz, d]], d, i});
  });
  done.push(...open);
  const S = [],
    R = rng(1891),
    pt = (sx, sz, d) => {
      const x = eye.x + sx * d,
        z = eye.z + sz * d;
      return [x, height(x, z) + 0.12 + d * 0.0016, z];
    };
  const ridges = done.filter(c => c.P.length > 7).sort((p, q) => p.P[p.P.length >> 1][2] - q.P[q.P.length >> 1][2]);
  ridges.forEach((c, k) => {
    const P = c.P.filter((_, i) => i % 3 === 0 || i === c.P.length - 1).map(([x, z], i, A) => {
        const m = c.P.slice(Math.max(0, i * 3 - 2), i * 3 + 3);
        return pt(x, z, m.reduce((s, q) => s + q[2], 0) / m.length);
      }),
      w = 0.95 + 0.85 * clamp(1 - c.d / 420),
      rev = R() < 0.4;
    if (rev) P.reverse();
    for (let i = 1; i < P.length; i++) {
      const t = i / P.length;
      if (hide(P[i][0], P[i][2])) continue;
      // 一筆之內起重收輕，偶爾斷開
      if (P.length > 9 && R() < 0.05) continue;
      S.push([P[i - 1], P[i], (k / ridges.length) * 0.5 + t * 0.12, w * (1.15 - 0.6 * t)]);
    }
  });
  // 皴：從稜線往下順著坡拉的短筆，另外在陡的坡面上零星補幾筆；平的地方不畫
  const e = 1.6,
    grad = (x, z) => [(height(x + e, z) - height(x - e, z)) / (2 * e), (height(x, z + e) - height(x, z - e)) / (2 * e)],
    hatch = (x, z, d, m, w, ton, t) => {
      let p = [x, height(x, z) + 0.1, z];
      const l = (1.5 + R() * 1.8) * (0.6 + d * 0.0062),
        bend = (R() - 0.5) * 0.5;
      for (let i = 0; i < m; i++) {
        const [ax, az] = grad(x, z),
          q = Math.hypot(ax, az);
        if (q < 0.1) break;
        x -= (ax / q + bend * (az / q)) * l;
        z -= (az / q - bend * (ax / q)) * l;
        if (hide(x, z)) break;
        const nx = [x, height(x, z) + 0.1, z];
        S.push([p, nx, t + 0.04 * i, w * (1 - (i / m) * 0.55), ton * (1 - (i / m) * 0.45)]);
        p = nx;
      }
    };
  ridges.forEach((c, k) => {
    for (const [sx, sz, d] of c.P) {
      if (d < 70 || R() > 0.3) continue;
      const f = d - 2.2 - R() * (3 + d * 0.02);
      hatch(eye.x + sx * f, eye.z + sz * f, d, 2 + ((R() * 3) | 0), 0.62 + 0.3 * R(), 0.5 + 0.2 * R(), 0.3 + (k / ridges.length) * 0.4 + R() * 0.2);
    }
  });
  for (const [x, z, d] of seen) {
    const [gx, gz] = grad(x, z),
      q = Math.hypot(gx, gz);
    if (d < 80 || q < 0.28 || R() > (q - 0.16) * 0.8 || hide(x, z)) continue;
    hatch(x, z, d, 1 + ((R() * 2) | 0), 0.5 + 0.25 * R(), 0.3 + 0.2 * R(), 0.5 + 0.42 * R());
  }
  return strokes(S, 0.0018, 30);
}
const wrap = (m, u) => {
  const o = new T.Group();
  o.add(m);
  o.visible = false;
  o.userData = {
    set ink(v) {
      u.uInk.value = v;
      o.visible = v > 0;
    },
    get ink() {
      return u.uInk.value;
    },
    set fade(v) {
      u.uFade.value = v;
    },
    set hue(v) {}
  };
  return o;
};
/**
 * 留白。kept：講的人不說，乾淨的白，邊上一條線收住，貼著地面。
 * lost：講的人不知道，一團被水暈開的淡墨，立著朝向鏡頭。
 */
export function inkBlank(kind, x, y, z, r, height) {
  const u = {uInk: {value: 0}, uFade: {value: 1}},
    kept = kind === 'kept';
  let g;
  if (kept) {
    const V = [],
      C = [],
      I = [],
      n = 40,
      m = 7;
    for (let j = 0; j <= m; j++)
      for (let i = 0; i <= n; i++) {
        const a = (i / n) * 6.2832,
          k = (j / m) * r * (1 + 0.1 * Math.sin(a * 3 + x) + 0.06 * Math.sin(a * 5 + z)),
          X = x + Math.cos(a) * k,
          Z = z + Math.sin(a) * k;
        V.push(X, height(X, Z) + 0.12, Z);
        C.push(j / m, i / n);
        if (j < m && i < n) {
          const q = j * (n + 1) + i;
          I.push(q, q + 1, q + n + 1, q + 1, q + n + 2, q + n + 1);
        }
      }
    g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(V, 3));
    g.setAttribute('c', new T.Float32BufferAttribute(C, 2));
    g.setIndex(I);
  } else {
    g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute([-r, -r, 0, r, -r, 0, r, r, 0, -r, r, 0], 3));
    g.setAttribute('c', new T.Float32BufferAttribute([-1, -1, 1, -1, 1, 1, -1, 1], 2));
    g.setIndex([0, 1, 2, 0, 2, 3]);
  }
  const o = new T.Mesh(
    g,
    new T.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -3,
      polygonOffsetUnits: -3,
      uniforms: {...U, ...u, uO: {value: V3(x, y, z)}},
      vertexShader: `attribute vec2 c;varying vec2 vC;uniform vec3 uO;${VS}
      void main(){vC=c;${kept ? 'vec3 p=position;' : 'vec2 d=normalize(cameraPosition.xz-uO.xz);vec3 p=uO+vec3(d.y,0.,-d.x)*position.x+vec3(0.,position.y,0.);'}vRel=p-cameraPosition;vWY=p.y;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
      fragmentShader: `precision highp float;varying vec3 vRel;varying float vWY;varying vec2 vC;uniform sampler2D uNoise;uniform float uInk,uFade;${FOG}
      void main(){${
        kept
          ? `float n=texture2D(uNoise,vec2(vC.y*3.,.3)).g,ln=smoothstep(.035+.02*n,.0,abs(vC.x-.94))*step(vC.y,uInk*1.1);float a=smoothstep(1.,.93,vC.x)*smoothstep(0.,.5,uInk)*.94;
       vec3 k=mix(vec3(.965,.940,.870),vec3(.05,.045,.05),ln);if(a+ln<.02)discard;gl_FragColor=vec4(mix(k,k*vec3(.40,.44,.60),uNight*.85),max(a,ln*.9)*uFade);`
          : `float d=length(vC),n=texture2D(uNoise,vC*.21+.37).g*.65+texture2D(uNoise,vC*.55+.1).g*.35;float e=mix(.25,1.,uInk)-n*.42,a=smoothstep(e,e-.42,d)*.62*smoothstep(0.,.35,uInk);a+=smoothstep(.05,0.,abs(d-e+.10))*.22*uInk;if(a<.015)discard;
       gl_FragColor=vec4(mix(vec3(.30,.29,.29),vec3(.16,.18,.26),uNight),a*uFade);`
      }}`
    })
  );
  o.frustumCulled = false;
  o.renderOrder = kept ? 2.02 : 2.35;
  return wrap(o, u);
}
export const inkReady = () => !!tex.noise;
