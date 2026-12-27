// 貼圖與材質：手繪筆觸、空氣透視、風、建築貼圖陣列
import {HT, N, NOISE, NRM, S, T, U, clamp, rng, sm} from './core.js';
import {bitmap, conf, get} from './loader.js';
/** 讓出主執行緒一下，長工作之間插一個，畫面與觸控才不會卡住 */
export const breath = () => new Promise(r => setTimeout(r));
export const tex = {};
export let grad;
let archK = 1;
export const setArchTex = k => (archK = k);
let nearK = '.45,1.15';
export const setNear = k => (nearK = k);
/** 地表色與遮罩一到就回來（建地形、撒草要讀），樹葉與建築貼圖先給空的物件，內容由 tex.late 補上 */
export async function loadTextures(aniso, rn) {
  const mk = (key, srgb) => {
    const t = new T.Texture();
    t.colorSpace = srgb ? T.SRGBColorSpace : T.NoColorSpace;
    t.anisotropy = aniso;
    t.flipY = false;
    t.ready = get(key)
      .then(b => bitmap(b))
      .then(([i]) => {
        t.image = i;
        t.needsUpdate = true;
      });
    return t;
  };
  tex.color = mk('color/' + conf.color, true);
  tex.mask = mk('mask/0', false);
  tex.leaf = mk('leaves/0', true); // 不直接貼，leaf.js 拿原圖去排新的圖集
  // 建築材質：一張圖切成 16 層貼圖陣列，各層獨立重複與縮圖，整座聚落共用一個材質。切圖在 worker 裡做，一層一層送進顯示卡
  {
    const k = archK < 1 ? 256 : 512,
      t = (tex.arch = new T.DataArrayTexture(null, k, k, 16));
    t.colorSpace = T.SRGBColorSpace;
    t.wrapS = t.wrapT = T.RepeatWrapping;
    t.magFilter = T.LinearFilter;
    t.minFilter = T.LinearMipmapLinearFilter;
    t.generateMipmaps = true;
    t.anisotropy = aniso;
    t.source.dataReady = false; // 先只配置空間
    t.needsUpdate = true;
    const send = async () => {
      const L = await bitmap(await get(archK < 1 ? 'arch/1' : 'arch/0'), {tiles: 4, w: k});
      rn.initTexture(t);
      for (let l = 0; l < 16; l++) {
        t.generateMipmaps = l === 15; // 縮圖等最後一層到了才一次產生
        rn.copyTextureToTexture(new T.Texture(L[l]), t, null, new T.Vector3(0, 0, l));
        L[l].close?.();
        if (l % 4 === 3) await breath();
      }
    };
    t.ready = send();
    rn.domElement.addEventListener('webglcontextrestored', send); // 顯示卡重啟過，內容都不見了
  }
  tex.late = Promise.all([tex.leaf.ready, tex.arch.ready]);
  // 高度貼圖（頂點內手動內插）
  tex.h = new T.DataTexture(HT, N, N, T.RedFormat, T.FloatType);
  tex.h.needsUpdate = true;
  tex.n = new T.DataTexture(NRM, N, N);
  tex.n.magFilter = T.LinearFilter;
  tex.n.minFilter = T.LinearMipmapLinearFilter;
  tex.n.generateMipmaps = true;
  tex.n.needsUpdate = true;
  // 可平鋪筆觸噪聲：R 低頻 G 中頻 B 細筆觸（js/paths.js 在 worker 裡算好）
  tex.noise = new T.DataTexture(NOISE, 256, 256);
  tex.noise.wrapS = tex.noise.wrapT = T.RepeatWrapping;
  tex.noise.magFilter = T.LinearFilter;
  tex.noise.minFilter = T.LinearMipmapLinearFilter;
  tex.noise.generateMipmaps = true;
  tex.noise.needsUpdate = true;
  tex.det = await groundDetail(aniso);
  const gd = new Uint8Array(128);
  for (let i = 0; i < 128; i++) {
    const x = i / 127;
    gd[i] = 255 * (0.1 + 0.42 * sm(0.4, 0.56, x) + 0.48 * sm(0.56, 0.86, x));
  }
  grad = new T.DataTexture(gd, 128, 1, T.RedFormat);
  grad.magFilter = grad.minFilter = T.LinearFilter;
  grad.needsUpdate = true;
  U.uNoise.value = tex.noise;
  U.uHt.value = tex.h;
  U.uCol.value = tex.color;
  U.uMask.value = tex.mask;
  await Promise.all([tex.color.ready, tex.mask.ready]);
}
// 近地細節：R 手繪草叢筆觸，G 土面碎石與踩痕；四公尺一循環，遠處由縮圖自然淡掉
async function groundDetail(aniso) {
  const n = 512,
    R = rng(21),
    mk = f => {
      const c = document.createElement('canvas');
      c.width = c.height = n;
      const g = c.getContext('2d', {willReadFrequently: true});
      g.fillStyle = '#808080';
      g.fillRect(0, 0, n, n);
      g.lineCap = 'round';
      f((x, y, h) => {
        for (const a of [-n, 0, n])
          for (const b of [-n, 0, n]) {
            if (x + a < -60 || x + a > n + 60 || y + b < -60 || y + b > n + 60) continue;
            g.setTransform(1, 0, 0, 1, x + a, y + b);
            h(g);
          }
      });
      g.setTransform(1, 0, 0, 1, 0, 0);
      return g.getImageData(0, 0, n, n).data;
    };
  const gr = mk(put => {
    for (let i = 0; i < 620; i++) {
      const x = R() * n,
        y = R() * n,
        k = (5 + R() * 5) | 0,
        v = [],
        t = R();
      for (let j = 0; j < k; j++) v.push([(R() - 0.5) * 9, (R() - 0.5) * 22, -10 - R() * 20, R()]);
      put(x, y, g => {
        for (const [a, b, l, q] of v) {
          const w = t < 0.5 ? 60 + q * 50 : 140 + q * 62;
          g.strokeStyle = `rgba(${w},${w},${w},.55)`;
          g.lineWidth = 1.6 + q * 1.6;
          g.beginPath();
          g.moveTo(a, 0);
          g.quadraticCurveTo(a + b * 0.25, l * 0.6, a + b, l);
          g.stroke();
        }
      });
    }
  });
  await breath();
  const di = mk(put => {
    for (let i = 0; i < 150; i++) {
      const x = R() * n,
        y = R() * n,
        r = 14 + R() * 34,
        a = R() * 3,
        w = R() < 0.5 ? 104 : 150;
      put(x, y, g => {
        g.rotate(a);
        g.fillStyle = `rgba(${w},${w},${w},.16)`;
        g.beginPath();
        g.ellipse(0, 0, r, r * 0.55, 0, 0, 7);
        g.fill();
      });
    }
    for (let i = 0; i < 520; i++) {
      const x = R() * n,
        y = R() * n,
        r = 1 + R() * R() * 6,
        a = R() * 3,
        q = R();
      put(x, y, g => {
        g.rotate(a);
        g.fillStyle = 'rgba(58,58,58,.45)';
        g.beginPath();
        g.ellipse(r * 0.18, r * 0.3, r * 1.1, r * 0.8, 0, 0, 7);
        g.fill();
        const w = 140 + q * 70;
        g.fillStyle = `rgba(${w},${w},${w},.8)`;
        g.beginPath();
        g.ellipse(0, 0, r, r * 0.7, 0, 0, 7);
        g.fill();
      });
    }
  });
  await breath();
  // 岩壁：厚層砂岩夾薄層灰黑色頁岩（木柵一帶的大寮層、南港層），b 是明暗，a 是砂岩或頁岩
  const rk = (() => {
    const c = document.createElement('canvas');
    c.width = c.height = n;
    const g = c.getContext('2d', {willReadFrequently: true}),
      B = [];
    let y = 0;
    for (const [t, sh] of [
      [128, 0],
      [11, 1],
      [34, 0],
      [7, 1],
      [92, 0],
      [20, 1],
      [58, 0],
      [6, 1],
      [18, 0],
      [9, 1],
      [129, 0]
    ]) {
      B.push([y, t, sh]);
      y += t;
    }
    const wob = (x, k) =>
      Math.sin((x / n) * 6.2832 * 2 + k) * 3.4 +
      Math.sin((x / n) * 6.2832 * 5 + k * 2.3) * 2.2 +
      Math.sin((x / n) * 6.2832 * 13 + k * 4.1) * 1.6 +
      Math.sin((x / n) * 6.2832 * 31 + k * 7.7) * 0.9;
    B.forEach(([y0, t, sh], i) => {
      const nx = (i + 1) % B.length;
      for (let x = 0; x < n; x++) {
        const a = y0 + (i ? wob(x, i) : 0),
          b = y0 + t + (nx ? wob(x, nx) : 0);
        const q = g.createLinearGradient(0, a, 0, b);
        if (sh) {
          q.addColorStop(0, '#460000');
          q.addColorStop(0.35, '#6c0000');
          q.addColorStop(1, '#740000');
        } else {
          q.addColorStop(0, '#c4ff00');
          q.addColorStop(Math.min(0.2, 7 / t), '#94ff00');
          q.addColorStop(0.6, '#84ff00');
          q.addColorStop(Math.max(0.75, 1 - 10 / t), '#74ff00');
          q.addColorStop(1, '#48ff00');
        }
        g.fillStyle = q;
        g.fillRect(x, a, 1.5, b - a + 1);
      }
    });
    // 節理：砂岩層裡近乎垂直的裂縫，把厚層切成大塊
    B.forEach(([y0, t, sh], i) => {
      const m = sh ? 0 : t < 40 ? 6 : 4;
      let x = R() * n;
      for (let j = 0; j < m; j++) {
        x += (n / m) * (0.6 + R() * 0.8);
        const X = x % n,
          k = (R() - 0.5) * t * 0.35;
        for (const o of [-n, 0, n]) {
          g.strokeStyle = 'rgba(38,255,0,.85)';
          g.lineWidth = 1.4 + R() * 2.2;
          g.beginPath();
          g.moveTo(X + o, y0 + 2);
          g.lineTo(X + o + k * 0.4 + (R() - 0.5) * 6, y0 + t * 0.5);
          g.lineTo(X + o + k, y0 + t - 1);
          g.stroke();
          g.strokeStyle = 'rgba(196,255,0,.35)';
          g.lineWidth = 1.6;
          g.beginPath();
          g.moveTo(X + o + 3, y0 + 3);
          g.lineTo(X + o + 3 + k, y0 + t - 3);
          g.stroke();
        }
      }
      if (sh)
        for (let j = 0; j < 4; j++) {
          const Y = y0 + (t * (j + 0.5)) / 4;
          g.strokeStyle = R() < 0.5 ? 'rgba(30,0,0,.6)' : 'rgba(120,0,0,.5)';
          g.lineWidth = 1;
          g.beginPath();
          for (let q = 0; q <= n; q += 8) g.lineTo(q, Y + wob(q, i + j * 0.3) * 0.6);
          g.stroke();
        }
    });
    for (let i = 0; i < 260; i++) {
      const X = R() * n,
        Y = R() * n,
        r = 5 + R() * R() * 34,
        h = r * (0.25 + R() * 0.4),
        up = R() < 0.5;
      for (const o of [-n, 0, n])
        for (const p of [-n, 0, n]) {
          g.fillStyle = up ? 'rgba(190,255,0,.13)' : 'rgba(60,255,0,.15)';
          g.beginPath();
          for (let k = 0; k < 7; k++) {
            const a = (k / 7) * 6.283,
              q = 0.7 + ((i * 7 + k * 13) % 10) * 0.05;
            g.lineTo(X + o + Math.cos(a) * r * q, Y + p + Math.sin(a) * h * q);
          }
          g.fill();
        }
    }
    const d = g.getImageData(0, 0, n, n).data;
    for (let i = 0; i < n * n; i++) d[i * 4] = clamp(d[i * 4] + (R() - 0.5) * 26, 0, 255);
    return d;
  })();
  await breath();
  const d = new Uint8Array(n * n * 4);
  for (let i = 0; i < n * n * 4; i += 4) {
    d[i] = gr[i];
    d[i + 1] = di[i];
    d[i + 2] = rk[i];
    d[i + 3] = rk[i + 1];
  }
  const t = new T.DataTexture(d, n, n);
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.magFilter = T.LinearFilter;
  t.minFilter = T.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = aniso;
  t.needsUpdate = true;
  return t;
}
export const HGLSL = `uniform highp sampler2D uHt;float hAt(vec2 p){vec2 u=clamp((p/${S.toFixed(1)}+.5)*${(N - 1).toFixed(1)},0.,${(N - 1.001).toFixed(3)});ivec2 i=ivec2(u);vec2 f=u-vec2(i);float a=texelFetch(uHt,i,0).r,b=texelFetch(uHt,i+ivec2(1,0),0).r,c=texelFetch(uHt,i+ivec2(0,1),0).r,d=texelFetch(uHt,i+ivec2(1,1),0).r;return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);}`;
export const FOG = `uniform vec3 uSun,uFogA,uFogB;uniform float uFogD,uMist,uWarm,uNight,uRain,uSeeK;uniform vec4 uSee;
vec3 aerial(vec3 c,vec3 rel,float wy){if(uRain>.01){float g=dot(c,vec3(.3,.59,.11));c=mix(c,mix(vec3(g),c,.80)*vec3(.80,.84,.86),uRain*.75);}float d=length(rel);vec3 dir=rel/max(d,.001);float s=pow(max(dot(dir,uSun),0.),5.);vec3 fc=mix(uFogA,uFogB,s*.85);
 float f=1.-exp(-pow(d*uFogD,1.3));f=clamp(f+uMist*exp(-max(wy,0.)*.055)*(1.-exp(-d*.009)),0.,.97);return mix(c,fc,f);}
vec3 grade0(vec3 c){float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,.88);c=mix(c*vec3(.97,1.,1.05),c*vec3(1.035,1.01,.95),smoothstep(.15,.7,l));return clamp(c,0.,1.);}
uniform float uPaper;
// 聽人口述作畫時，眼前的景色退成紙上的淡墨，只有正在畫的留在前面
vec3 grade(vec3 c){c=grade0(c);if(uPaper>.003){float l=dot(c,vec3(.3,.59,.11));vec3 p=mix(vec3(.60,.57,.50),vec3(.945,.912,.830),smoothstep(.06,.80,l));p=mix(p,p*vec3(.36,.40,.56),uNight*.85);c=mix(c,p,uPaper);}return c;}`;
// 雲影：大片陰影隨風掃過山谷，低畫質關閉
let CLOUD = '';
export const setClouds = v =>
  (CLOUD = v
    ? '{vec2 cw=(vRel.xz+cameraPosition.xz)*.0021+uTime*vec2(.0036,.0015);float cs=smoothstep(.47,.60,texture2D(uNoise,cw).r);gl_FragColor.rgb*=1.-cs*vec3(.20,.17,.12)*(1.-uNight)*(1.-uWarm);}'
    : '');
// 將所有材質接上同一套空氣透視、筆觸與風
/** o.live：口述作畫時不退成淡墨（人物用） */
export function patch(m, o = {}) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, o.uniforms || {});
    s.vertexShader = 'varying vec3 vRel;varying float vWY;uniform float uTime,uWind;uniform vec3 uPlayer;' + (o.vpars || '') + '\n' + s.vertexShader;
    if (o.wind)
      s.vertexShader = s.vertexShader.replace(
        '#include <project_vertex>',
        `
   #ifdef USE_INSTANCING
   vec3 ip=instanceMatrix[3].xyz;
   #else
   vec3 ip=vec3(0.);
   #endif
   float wk=${o.wind.toFixed(3)}*uWind*smoothstep(0.,3.,transformed.y+${(o.w0 || 0).toFixed(2)});
   transformed.x+=wk*(sin(uTime*1.1+ip.x*.21+ip.z*.13)*.5+sin(uTime*2.7+position.y*1.7+position.x*2.+ip.z)*.22);
   transformed.z+=wk*(sin(uTime*.9+ip.z*.19)*.35+sin(uTime*3.1+position.x*2.3+ip.x)*.2);
   #include <project_vertex>`
      );
    if (o.vert) s.vertexShader = o.vert(s.vertexShader);
    s.vertexShader = s.vertexShader.replace(
      '#include <project_vertex>',
      '#include <project_vertex>\n vRel=transpose(mat3(viewMatrix))*mvPosition.xyz;vWY=cameraPosition.y+vRel.y;'
    );
    s.fragmentShader =
      'varying vec3 vRel;varying float vWY;uniform float uTime;uniform sampler2D uNoise;' + FOG + (o.fpars || '') + '\n' + s.fragmentShader;
    if (o.brush)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
   {vec3 w=vRel+cameraPosition;float b=texture2D(uNoise,w.xz*.23+w.y*vec2(.19,.27)).g*.6+texture2D(uNoise,vec2(w.x+w.z,w.y*2.2)*.55).b*.4;diffuseColor.rgb*=.80+b*.42;}`
      );
    if (o.rim)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <opaque_fragment>',
        `{float r=1.-max(dot(normalize(vViewPosition),normal),0.);outgoingLight+=diffuseColor.rgb*pow(max(r,0.),2.6)*${o.rim.toFixed(2)}*(1.-uNight*.6);}\n#include <opaque_fragment>`
      );
    if (o.frag) s.fragmentShader = o.frag(s.fragmentShader);
    if (o.fade)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <map_fragment>',
        '{float dn=fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))));if(dn>smoothstep(' +
          (o.fade === 1 ? '1.6,4.2' : o.fade) +
          ',length(vRel)))discard;}\n#include <map_fragment>'
      );
    // 提筆時，鏡頭到目標之間、墨圈裡的草淡掉
    if (o.see)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <alphatest_fragment>',
        '#include <alphatest_fragment>\n {float sl=length(vRel),hs=smoothstep(.958,.988,dot(vRel/max(sl,.01),uSee.xyz))*smoothstep(uSee.w-.2,uSee.w-.9,sl)*uSeeK;if(fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))))<hs*.86)discard;}'
      );
    s.fragmentShader = s.fragmentShader.replace(
      '#include <fog_fragment>',
      CLOUD + 'gl_FragColor.rgb=grade' + (o.live ? '0' : '') + '(aerial(gl_FragColor.rgb,vRel,vWY));'
    );
  };
  m.customProgramCacheKey = () => (o.key || JSON.stringify([o.wind, o.w0, o.brush, o.rim])) + (o.live ? '!' : '');
  return m;
}
export const toon = (p = {}, o = {}) => patch(new T.MeshToonMaterial({gradientMap: grad, vertexColors: true, ...p}), o);
export const mats = {};
// 建築：頂點色存染色×環境遮蔽（除以 2），alpha 存材質層
const archMat = () =>
  patch(new T.MeshToonMaterial({gradientMap: grad, vertexColors: true}), {
    key: 'arch',
    fade: nearK && '.28,.72',
    uniforms: {uArr: {value: tex.arch}},
    vpars: 'attribute vec2 auv;varying vec2 vA;',
    vert: v => v.replace('#include <begin_vertex>', '#include <begin_vertex>\n vA=auv/1024.;'),
    fpars: 'uniform highp sampler2DArray uArr;varying vec2 vA;',
    frag: f =>
      f
        .replace(
          '#include <color_fragment>',
          `float ly_=floor(vColor.a*255.+.5);vec3 tx_=texture(uArr,vec3(vA,ly_)).rgb,wg_=vec3(0.);diffuseColor.rgb*=tx_*vColor.rgb*2.;if(uNight>.02&&abs(ly_-12.)<.5){vec2 q=fract(vA);float l=dot(tx_,vec3(.3,.59,.11));wg_=(q.x>.735&&q.y>.52?tx_*vec3(1.5,.62,.30)*1.3:vec3(1.,.52,.20)*(1.-smoothstep(.02,.16,l))*.52)*uNight;}{vec3 w=vRel+cameraPosition;float b=texture2D(uNoise,w.xz*.11+w.y*vec2(.13,.17)).r;diffuseColor.rgb*=.90+b*.20;}`
        )
        .replace('#include <opaque_fragment>', 'outgoingLight+=wg_;\n#include <opaque_fragment>')
  });
export function makeMats() {
  mats.arch = archMat();
  mats.prop = toon({}, {brush: 1, fade: nearK, key: 'prop'});
  mats.char = toon({}, {rim: 0.55, live: 1});
  mats.leaf = toon(
    {map: tex.leaf, alphaTest: 0.32, side: T.DoubleSide},
    {
      wind: 0.22,
      fade: 1,
      key: 'leaf',
      frag: f =>
        f.replace('#include <normal_fragment_begin>', 'vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')
    }
  );
  mats.trunk = toon(
    {},
    {
      wind: 0.22,
      key: 'trunk',
      fade: '1.1,2.9',
      frag: f =>
        f.replace(
          '#include <color_fragment>',
          `#include <color_fragment>
   {vec3 w=vRel+cameraPosition;float u=dot(w.xz,vec2(1.,.62));float k=texture2D(uNoise,vec2(u*.62+w.y*.05,w.y*.10)).g*.62+texture2D(uNoise,vec2(u*1.7,w.y*.31)).b*.38;float mo=smoothstep(.56,.70,texture2D(uNoise,w.xz*.17+w.y*.21).g);diffuseColor.rgb*=mix(.52,1.42,smoothstep(.30,.68,k));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.36,.17),mo*.30);}`
        )
    }
  );
  mats.low = toon(
    {map: tex.leaf, alphaTest: 0.45, side: T.DoubleSide},
    {
      wind: 0.16,
      w0: 1,
      fade: 1,
      key: 'low',
      frag: f =>
        f.replace('#include <normal_fragment_begin>', 'vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;')
    }
  );
}
/** 這個畫質有沒有雲影 */
export const clouds = () => !!CLOUD;
let gm;
export const glowMat = () => gm || (gm = patch(new T.MeshBasicMaterial({color: 0xffe9a8}), {key: 'glow'}));
