// 植物共用的葉片圖集、材質與幾何工具
// 近景、中景、遠景替身（impostor.js）讀同一張圖集、用同一套樹冠明暗，切換時才對得起來
import {T, clamp, lerp, rng} from './core.js';
import {mats, tex, toon} from './mat.js';

// ---- 一、葉片圖集：左半是原本的四格（闊葉、江某、竹、蕨），右半在載入時畫上新的，不增加下載量
//   第三欄上：山棕羽葉；第三欄下：垂藤；第四欄上：闊葉灌木；第四欄下：五節芒葉與花序、小白花、純色
export let atlas;
/** 純色處的貼圖座標：只有頂點色的模型（岩石、姑婆芋）也能放進同一個材質 */
export const WHITE = [0.9375, 0.125];
export const CELL = {palm: [0.5, 0.5], vine: [0.5, 0], shrub: [0.75, 0.5]}; // 左下角，寬 .25 高 .5
export const silverUV = (u, v) => [(3 + u * 0.5) / 4, v * 0.5];
export function leafAtlas(k, aniso) {
  const R = rng(4242),
    c = document.createElement('canvas');
  c.width = 4 * k;
  c.height = 2 * k;
  const g = c.getContext('2d', {willReadFrequently: true});
  g.imageSmoothingQuality = 'high';
  g.drawImage(tex.leaf.image, 0, 0, 2 * k, 2 * k);
  const cell = (i, j, f) => {
      g.save();
      g.beginPath();
      g.rect(i * k, j * k, k, k);
      g.clip();
      g.translate((i + 0.5) * k, (j + 0.5) * k);
      g.scale(k / 256, k / 256);
      f();
      g.restore();
    },
    grey = (v, a = 1) => `rgba(${(v * 255) | 0},${(v * 255) | 0},${(v * 252) | 0},${a})`,
    leaf = (x, y, a, L, w, sh, bend = 0, rib = 0.86, fat = 0.3) => {
      g.save();
      g.translate(x, y);
      g.rotate(a);
      g.beginPath();
      g.moveTo(0, 0);
      g.bezierCurveTo(L * fat, -w + bend, L * 0.7, -w * 0.9 + bend, L, bend * 1.5);
      g.bezierCurveTo(L * 0.7, w * 0.9 + bend, L * fat, w + bend, 0, 0);
      g.fillStyle = grey(sh);
      g.fill();
      if (rib) {
        g.beginPath();
        g.moveTo(L * 0.06, 0);
        g.quadraticCurveTo(L * 0.5, bend * 0.9, L * 0.9, bend * 1.3);
        g.strokeStyle = grey(sh * rib);
        g.lineWidth = Math.max(0.8, w * 0.12);
        g.stroke();
      }
      g.restore();
    };
  g.lineCap = 'round';
  // 山棕：羽狀複葉，小葉三四十對、細長，末端截斷帶缺刻（臺大植物標本館：小葉長 35–70、寬 2–4.5 公分）
  cell(2, 0, () => {
    const n = 27;
    for (let q = 0; q < n; q++) {
      const t = q / (n - 1),
        x = -114 + 212 * t,
        L = 104 * Math.sin(Math.PI * Math.min(1, 0.24 + t * 0.72)) ** 0.55 + 6;
      for (const s of [-1, 1]) leaf(x, 0, s * (1.24 - 0.8 * t) + (R() - 0.5) * 0.12, L * (0.94 + R() * 0.1), 4.1, 0.66 + 0.3 * R(), s * 7, 0.8, 0.2);
    }
    g.strokeStyle = '#a89a62';
    g.lineWidth = 3.4;
    g.beginPath();
    g.moveTo(-128, 0);
    g.lineTo(104, 0);
    g.stroke();
  });
  // 垂藤：山葛一類的三出複葉，一條條掛下來
  cell(2, 1, () => {
    for (let s = 0; s < 7; s++) {
      const x0 = -104 + s * 34 + (R() - 0.5) * 12,
        len = 150 + R() * 96,
        w = R() * 6.28,
        X = y => x0 + Math.sin(y * 0.021 + w) * 9;
      g.strokeStyle = grey(0.5);
      g.lineWidth = 2;
      g.beginPath();
      for (let y = 0; y <= len; y += 12) g.lineTo(X(y), -128 + y);
      g.stroke();
      for (let y = 4 + R() * 12, e = s & 1 ? 1 : -1; y < len; y += 15 + R() * 6, e = -e) {
        const px = X(y) + e * 9,
          py = -128 + y + 3,
          sh = 0.58 + 0.42 * R(),
          z = 0.75 + 0.5 * R();
        for (const [a, l] of [
          [1.35, 21],
          [0.35, 18],
          [2.4, 18]
        ])
          leaf(px, py, Math.PI / 2 - e * (1.45 - a) * 0.9, l * z, 7.6 * z, sh * (0.93 + 0.1 * R()), 0, 0.85, 0.22);
      }
    }
  });
  // 闊葉灌木：葉子大、葉柄長，有幾片翻出灰白的葉背（白匏仔一類的林緣小喬木）
  cell(3, 0, () => {
    const P = [];
    for (let i = 0; i < 40; i++) {
      const a = i * 2.39996,
        r = 82 * Math.sqrt((i + 0.6) / 40);
      P.push([Math.cos(a) * r, Math.sin(a) * r, a]);
    }
    P.sort((a, b) => b[0] * b[0] + b[1] * b[1] - a[0] * a[0] - a[1] * a[1]);
    P.forEach(([x, y, a], i) => {
      const L = 38 + R() * 14,
        back = R() < 0.14,
        sh = back ? 1 : 0.5 + 0.44 * (i / 40) + 0.06 * R();
      leaf(x * 0.92, y * 0.92, a + (R() - 0.5) * 1.1, L, L * 0.34, sh, (R() - 0.5) * 5, back ? 0.92 : 0.8, 0.14);
    });
  });
  // 五節芒：左四分之一是帶白色中肋的葉片，其右是總狀花序（細軸兩側成對的小穗與絹毛）
  cell(3, 1, () => {
    g.translate(-128, -128);
    const gr = g.createLinearGradient(0, 0, 64, 0);
    [
      [0, '#a8a8a8'],
      [0.42, '#d6d6d6'],
      [0.5, '#ffffff'],
      [0.58, '#d6d6d6'],
      [1, '#a8a8a8']
    ].forEach(e => gr.addColorStop(...e));
    g.fillStyle = gr;
    g.fillRect(0, 0, 63, 256);
    g.globalAlpha = 0.1;
    g.fillStyle = '#000';
    for (let i = 0; i < 9; i++) g.fillRect(4 + i * 6.6, 0, 1.2, 256);
    g.globalAlpha = 1;
    for (let y = 250; y > 4; y -= 5.2)
      for (const s of [-1, 1]) {
        const l = 20 * Math.min(1, (256 - y) / 40 + 0.35) * Math.min(1, y / 34 + 0.25) * (0.75 + R() * 0.4);
        for (let q = 0; q < 3; q++) {
          g.strokeStyle = q ? 'rgba(255,255,255,.62)' : '#fff';
          g.lineWidth = q ? 1.1 : 2.9;
          g.beginPath();
          g.moveTo(96, y);
          g.quadraticCurveTo(96 + s * l * 0.55, y - 5, 96 + s * (l + q * 3), y - 11 - q * 4 * R() - q * 2);
          g.stroke();
        }
      }
    g.strokeStyle = '#cfcfcf';
    g.lineWidth = 2.6;
    g.beginPath();
    g.moveTo(96, 256);
    g.lineTo(96, 8);
    g.stroke();
    // 華八仙：外圈幾朵白色裝飾花（四片萼片），中間是細碎的淺黃花
    for (let i = 0; i < 60; i++) {
      const a = i * 2.4,
        r = 30 * Math.sqrt(i / 60);
      g.fillStyle = i % 3 ? '#e9e6b0' : '#f7f3cf';
      g.beginPath();
      g.arc(192 + Math.cos(a) * r, 64 + Math.sin(a) * r * 0.8, 2.6, 0, 7);
      g.fill();
    }
    for (let i = 0; i < 6; i++) {
      const a = i * 1.047 + 0.3,
        x = 192 + Math.cos(a) * 42,
        y = 64 + Math.sin(a) * 36;
      for (let p = 0; p < 4; p++) {
        g.fillStyle = p & 1 ? '#ffffff' : '#f1f2ea';
        g.save();
        g.translate(x, y);
        g.rotate(p * 1.571 + a);
        g.beginPath();
        g.ellipse(8, 0, 9, 7, 0, 0, 7);
        g.fill();
        g.restore();
      }
      g.fillStyle = '#d8d68a';
      g.beginPath();
      g.arc(x, y, 2.4, 0, 7);
      g.fill();
    }
    g.fillStyle = '#fff';
    g.fillRect(148, 148, 88, 88);
  });
  // 透明處的顏色要補成附近葉子的顏色，不然縮圖之後葉緣會有一圈黑
  const W = 4 * k,
    Hh = 2 * k,
    n = 16,
    s = document.createElement('canvas');
  s.width = W / n;
  s.height = Hh / n;
  const sg = s.getContext('2d', {willReadFrequently: true});
  sg.imageSmoothingQuality = 'high';
  sg.drawImage(c, 0, 0, s.width, s.height);
  const d = g.getImageData(0, 0, W, Hh).data,
    e = sg.getImageData(0, 0, s.width, s.height).data,
    o = new Uint8Array(W * Hh * 4);
  for (let y = 0; y < Hh; y++) {
    const yo = (Hh - 1 - y) * W * 4,
      ys = ((y / n) | 0) * s.width;
    for (let x = 0; x < W; x++) {
      const p = (y * W + x) * 4,
        t = yo + x * 4,
        a = d[p + 3];
      if (a < 96) {
        const q = (ys + ((x / n) | 0)) * 4,
          f = e[q + 3] > 6;
        o[t] = f ? e[q] : 185;
        o[t + 1] = f ? e[q + 1] : 185;
        o[t + 2] = f ? e[q + 2] : 180;
      } else {
        o[t] = d[p];
        o[t + 1] = d[p + 1];
        o[t + 2] = d[p + 2];
      }
      o[t + 3] = a;
    }
  }
  atlas = new T.DataTexture(o, W, Hh);
  atlas.colorSpace = T.SRGBColorSpace;
  atlas.magFilter = T.LinearFilter;
  atlas.minFilter = T.LinearMipmapLinearFilter;
  atlas.generateMipmaps = true;
  atlas.anisotropy = aniso;
  atlas.needsUpdate = true;
  // 大榕樹、野果叢用的舊材質也改讀這一張，原圖就不必再佔一份顯示記憶體
  mats.leaf.map = mats.low.map = atlas;
  return atlas;
}

// ---- 二、材質
/** 抖色圖樣：深淺交界與遠近切換都用它，同一點永遠同一個值 */
export const IGN = 'fract(52.98*fract(dot(floor(gl_FragCoord.xy),vec2(.0671,.00584))))';
/** 樹冠的自體遮蔭：把樹冠當橢球，算陽光穿過多厚的枝葉。q 是橢球座標（表面長度為一），s 是太陽方向 */
export const CROWN = `float crownL(vec3 q,vec3 s){float b=dot(q,s),d=b*b-dot(q,q)+1.;if(d<=0.)return 1.;d=sqrt(d);float l=max(0.,d-b)-max(0.,-d-b);return mix(.46,1.,exp(-1.15*l));}
float crownA(vec3 q){return mix(.74,1.,smoothstep(.25,.95,length(q)))*(.95+.10*clamp(q.y,-1.,1.));}`;
/** 樹皮：縱向條紋與青苔，一次取樣；投影軸依法線挑，樹幹四面都是直紋。k 小於 .9 是竹稈：光滑，約三十五公分一節，節下一圈白粉 */
export const BARK = `vec3 bark(vec3 c,vec3 w,vec3 n,float k){vec4 t=texture2D(uNoise,vec2((abs(n.x)>abs(n.z)?w.z:w.x)*.8+w.y*.05,w.y*.115));
if(k<.9){float y=w.y*2.86+.22*sin(w.y*1.3+w.x*.7)+dot(w.xz,vec2(.31,.23)),e=fwidth(y),f=fract(y),d=min(f,1.-f),s=clamp(1.2-e*3.,0.,1.);
c*=mix(.84,1.14,smoothstep(.32,.66,t.g));c=mix(c,vec3(.50,.55,.36),smoothstep(.74,.97,f)*.26*s);return c*(1.-.46*s*(1.-smoothstep(.016,.04+e,d)));}
c*=mix(.55,1.40,smoothstep(.32,.66,t.g*.7+t.b*.3));return mix(c,vec3(.30,.36,.17)*.55,smoothstep(.52,.66,t.r)*.22);}`;
/** 逆光時葉子透亮：看向太陽的那一側加一點光，顏色跟著日光走（清晨黃昏偏橘），葉肉只濾掉藍 */
export const GLOWL =
  'vec3 leafGlow(vec3 c,vec3 dir,vec3 sun,float cr){float k=pow(max(dot(dir,uSun),0.),5.)*(1.-uNight)*(1.-uRain*.85);return c*vec3(1.,1.04,.5)*sun*(k*(.2+.8*cr)*.17);}\n#if NUM_DIR_LIGHTS>0\n#define SUNC directionalLights[0].color\n#else\n#define SUNC vec3(0.)\n#endif\n';
/** 沒有自訂法線翻面的植物：雙面都用模型給的法線，受光才柔和 */
export const SOFTN = 'vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;float faceDirection=1.;';
/** 遠處不收影子的植物：只算太陽與天光，省掉影子貼圖與夜燈 */
export const LITE = `vec3 hm_=getAmbientLightIrradiance(ambientLightColor);
#if NUM_HEMI_LIGHTS>0
hm_+=getHemisphereLightIrradiance(hemisphereLights[0],normal);
#endif
reflectedLight.indirectDiffuse+=hm_*BRDF_Lambert(diffuseColor.rgb);
#if NUM_DIR_LIGHTS>0
reflectedLight.directDiffuse+=getGradientIrradiance(normal,directionalLights[0].direction)*directionalLights[0].color*BRDF_Lambert(diffuseColor.rgb);
#endif`;
/** 遠近版本交接的秒數。每株記下開始的時刻（iFade：正的是淡入、負的是淡出、零是不變），走完就是完整的樹，站著不動不會停在網點狀態 */
export const FADE = 0.45;
export const FADEV = `vec2 lodF(float f){float k=clamp((uTime+1.-abs(f))*${(1 / FADE).toFixed(3)},0.,1.);return f==0.?vec2(1.,0.):f>0.?vec2(k,0.):vec2(1.,k);}`;
/**
 * 植物材質。lite：不收影子（中景用）；wind、w0：同 mat.js 的 patch；see：提筆時擋在墨圈前的淡掉。
 * near：貼近鏡頭時讓開的距離 [最近, 最遠]。每片葉簇各有自己的距離，鏡頭靠近時一片一片讓開，不會整棵樹變成網點。
 * hole：鏡頭到主角之間的枝葉讓開，在林子裡也看得到主角（樹幹留兩成淡影）。
 * dim：直射光打幾折。中景不收影子，要替枝葉互相遮到的份打折，換級時才一樣亮
 */
export function foliage({lite = false, wind = 0.22, w0 = 0, near = [1.3, 3.1], see = 0, hole = 0, alpha = 0.32, dim = 1} = {}) {
  const [n0, n1] = near;
  return toon(
    {map: atlas, side: T.DoubleSide, alphaTest: alpha},
    {
      wind,
      w0,
      uniforms: {uDim: {value: dim}},
      key: ['tr', lite ? 1 : 0, wind, w0, near, see + hole * 2].join('_'),
      vpars: 'attribute vec4 aux;attribute float iFade;uniform vec3 uSun;varying vec4 vTr;varying float vBk;' + CROWN + FADEV,
      vert: v =>
        (lite ? '#undef USE_SHADOWMAP\n' : '') +
        v.replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
  {vec3 q=aux.xyz*2.,s=normalize((transpose(mat3(instanceMatrix))*uSun)*vec3(1.,1.4,1.));vTr=vec4(lodF(iFade),crownL(q,s),crownA(q));vBk=aux.w>.9?1.+.3*smoothstep(-1.1,-.7,q.y):aux.w;
   #ifdef USE_SHADOWMAP
   vTr.z=mix(vTr.z,1.,.5);
   #endif
   #ifdef USE_INSTANCING_COLOR
   if(vBk>.5)vColor.rgb=color.rgb*dot(instanceColor,vec3(.3333));
   #endif
   }`
        ),
      fpars: 'varying vec4 vTr;varying float vBk;uniform vec3 uPlayer;uniform float uDim;' + BARK + GLOWL,
      frag: f =>
        (lite ? '#undef USE_SHADOWMAP\n' : '') +
        f
          .replace(
            '#include <map_fragment>',
            `{float dn=${IGN};if(dn>=vTr.x||dn<vTr.y)discard;
   float nd=length(vRel),ne=vBk>.5?${(n0 * 0.7).toFixed(2)}+max(0.,vBk-1.)*4.:mix(${n0.toFixed(2)},${(n1 - 0.3).toFixed(2)},vBk*2.3);
   if(nd<${n1.toFixed(2)}&&dn>(nd-ne)*(vBk>.5?1.6:3.3))discard;
   ${
     hole
       ? 'vec3 pp=uPlayer+vec3(0.,1.05,0.)-cameraPosition;float pl=length(pp),al=dot(vRel,pp)/pl;if(pl<9.&&al<pl-.3){vec3 o=(vRel-pp*(al/pl))*vec3(1.,.72,1.);float r=length(o)*pl/max(al,.25);if(dn>(vBk>.5?max(.2,(r-.45)*2.):(r-mix(.6,1.35,vBk*2.3))*5.))discard;}'
       : ''
   }
   ${see ? 'if(uSeeK>.01){float sl=length(vRel);if(dn<smoothstep(.958,.988,dot(vRel/max(sl,.01),uSee.xyz))*smoothstep(uSee.w-.2,uSee.w-.9,sl)*uSeeK*.86)discard;}' : ''}}
   if(vBk>.5)diffuseColor=vec4(bark(vColor.rgb,vRel+cameraPosition,inverseTransformDirection(vNormal,viewMatrix),vBk),1.);else{
   #include <map_fragment>
   diffuseColor.rgb*=vColor.rgb;}`
          )
          .replace('#include <color_fragment>', '')
          .replace('#include <normal_fragment_begin>', SOFTN)
          .replace('#include <lights_fragment_begin>', lite ? LITE : '#include <lights_fragment_begin>')
          .replace('#include <lights_fragment_maps>', lite ? '' : '#include <lights_fragment_maps>')
          .replace(
            '#include <lights_fragment_end>',
            `${lite ? '' : '#include <lights_fragment_end>'}\nreflectedLight.directDiffuse*=vTr.z*uDim;reflectedLight.indirectDiffuse*=vTr.w;`
          )
          .replace(
            '#include <opaque_fragment>',
            'if(vBk<.5)outgoingLight+=leafGlow(diffuseColor.rgb,normalize(vRel),SUNC,vTr.z);\n#include <opaque_fragment>'
          )
    }
  );
}

// ---- 三、幾何工具：先攤成陣列（soup），彎、修、合併之後再收成 BufferGeometry
/** 讀進來：bark 是樹皮（一）或竹稈（.8）；沒有貼圖座標的指到純色處 */
export function soup(g, bark = 0) {
  const A = g.attributes,
    n = A.position.count,
    s = {
      p: new Float32Array(n * 3),
      n: new Float32Array(n * 3),
      c: new Float32Array(n * 3),
      u: new Float32Array(n * 2),
      b: new Float32Array(n).fill(bark),
      i: null
    };
  for (let i = 0; i < n; i++) {
    s.p.set([A.position.getX(i), A.position.getY(i), A.position.getZ(i)], i * 3);
    s.n.set([A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i)], i * 3);
    if (A.color) s.c.set([A.color.getX(i), A.color.getY(i), A.color.getZ(i)], i * 3);
    else s.c.fill(1, i * 3, i * 3 + 3);
    s.u.set(A.uv ? [A.uv.getX(i), A.uv.getY(i)] : WHITE, i * 2);
  }
  s.i = g.index ? Array.from(g.index.array) : Array.from({length: n}, (_, i) => i);
  return s;
}
export function merge(...L) {
  L = L.filter(Boolean);
  const cat = k => {
      const o = new Float32Array(L.reduce((a, s) => a + s[k].length, 0));
      let p = 0;
      for (const s of L) {
        o.set(s[k], p);
        p += s[k].length;
      }
      return o;
    },
    i = [];
  let o = 0;
  for (const s of L) {
    for (const v of s.i) i.push(v + o);
    o += s.b.length;
  }
  return {p: cat('p'), n: cat('n'), c: cat('c'), u: cat('u'), b: cat('b'), i};
}
/** 複製一份並逐點變形；f(p,n,c,i) 直接改陣列裡的三個值 */
export function warp(s, f) {
  const o = {p: s.p.slice(), n: s.n.slice(), c: s.c.slice(), u: s.u.slice(), b: s.b.slice(), i: s.i.slice()},
    p = [0, 0, 0],
    m = [0, 0, 0],
    c = [0, 0, 0];
  for (let i = 0; i < s.b.length; i++) {
    for (let k = 0; k < 3; k++) {
      p[k] = o.p[i * 3 + k];
      m[k] = o.n[i * 3 + k];
      c[k] = o.c[i * 3 + k];
    }
    f(p, m, c, i);
    o.p.set(p, i * 3);
    o.n.set(m, i * 3);
    o.c.set(c, i * 3);
  }
  return o;
}
/** 只留用得到的頂點 */
function compact(s, I) {
  const m = new Map(),
    p = [],
    n = [],
    c = [],
    u = [],
    b = [],
    i = I.map(v => {
      let k = m.get(v);
      if (k === undefined) {
        k = b.length;
        m.set(v, k);
        for (let a = 0; a < 3; a++) {
          p.push(s.p[v * 3 + a]);
          n.push(s.n[v * 3 + a]);
          c.push(s.c[v * 3 + a]);
        }
        u.push(s.u[v * 2], s.u[v * 2 + 1]);
        b.push(s.b[v]);
      }
      return k;
    });
  return {p: Float32Array.from(p), n: Float32Array.from(n), c: Float32Array.from(c), u: Float32Array.from(u), b: Float32Array.from(b), i};
}
/** 葉片卡（每片兩個三角形）挑著留：keep(片序, 中心) 為真才留，grow 是以中心放大的倍數，move(中心) 可以挪位置 */
export function cards(s, keep, grow = 1, move) {
  const I = [],
    o = {...s, p: s.p.slice()};
  for (let q = 0; q < s.i.length / 6; q++) {
    const v = [...new Set(s.i.slice(q * 6, q * 6 + 6))],
      c = [0, 0, 0];
    for (const i of v) for (let a = 0; a < 3; a++) c[a] += s.p[i * 3 + a] / v.length;
    if (!keep(q, c)) continue;
    const e = c.slice();
    if (move) move(e);
    for (const i of v) for (let a = 0; a < 3; a++) o.p[i * 3 + a] = e[a] + (s.p[i * 3 + a] - c[a]) * grow;
    for (let k = 0; k < 6; k++) I.push(s.i[q * 6 + k]);
  }
  return compact(o, I);
}
/**
 * 帶狀的葉（左右兩半輪流、順著葉軸一段接一段，先 weld 過）：相鄰 k 段併成一段，方向、垂度、顏色都和近景一樣。
 * 模型不是這樣排的就回傳 null
 */
export function longer(s, k = 2) {
  const I = [],
    // 前兩個頂點靠葉柄，後兩個靠葉尖
    ends = q => [...new Set(s.i.slice(q * 6, q * 6 + 6))].sort((a, b) => s.u[a * 2] - s.u[b * 2]),
    side = (a, b) => s.u[a * 2 + 1] - s.u[b * 2 + 1];
  for (let q = 0; q < s.i.length / 6; q += 2 * k)
    for (let h = 0; h < 2; h++) {
      for (let j = 1; j < k; j++) {
        const tip = ends(q + h + j * 2 - 2).slice(2),
          next = ends(q + h + j * 2);
        if (next.length !== 4 || !tip.every(v => next.includes(v))) return null;
      }
      const a = ends(q + h)
          .slice(0, 2)
          .sort(side),
        b = ends(q + h + k * 2 - 2)
          .slice(2)
          .sort(side);
      I.push(a[0], b[0], b[1], a[0], b[1], a[1]);
    }
  return compact(s, I);
}
/** 每一片葉簇各自深淺、各自朝向：明暗才會一塊一塊的，像一筆一筆疊上去。k 明暗幅度、m 朝向幅度 */
export function dapple(s, R, k, m) {
  const o = {...s, n: s.n.slice(), c: s.c.slice()};
  for (let q = 0; q < s.i.length / 6; q++) {
    const v = [...new Set(s.i.slice(q * 6, q * 6 + 6))];
    if (s.b[v[0]]) continue;
    const l = 1 + (R() - 0.5) * 2 * k,
      w = 1 + (R() - 0.5) * k * 0.5,
      d = [R() - 0.5, (R() - 0.4) * 0.8, R() - 0.5];
    for (const i of v) {
      o.c[i * 3] = s.c[i * 3] * l * w;
      o.c[i * 3 + 1] = s.c[i * 3 + 1] * l;
      o.c[i * 3 + 2] = (s.c[i * 3 + 2] * l) / w;
      for (let a = 0; a < 3; a++) o.n[i * 3 + a] = s.n[i * 3 + a] + d[a] * 2 * m;
    }
  }
  return o;
}
/** 位置與貼圖座標相同的頂點合併，法線與顏色取平均 */
export function weld(s) {
  const m = new Map(),
    r = new Int32Array(s.b.length),
    P = [],
    c = [];
  for (let i = 0; i < s.b.length; i++) {
    const k =
      [s.p[i * 3], s.p[i * 3 + 1], s.p[i * 3 + 2]].map(v => Math.round(v * 500)).join() +
      ',' +
      Math.round(s.u[i * 2] * 2000) +
      ',' +
      Math.round(s.u[i * 2 + 1] * 2000);
    let j = m.get(k);
    if (j === undefined) {
      m.set(k, (j = P.length));
      P.push(i);
      c.push(0);
    }
    r[i] = j;
    c[j]++;
  }
  const o = {
    p: new Float32Array(P.length * 3),
    n: new Float32Array(P.length * 3),
    c: new Float32Array(P.length * 3),
    u: new Float32Array(P.length * 2),
    b: new Float32Array(P.length),
    i: s.i.map(v => r[v])
  };
  for (let i = 0; i < s.b.length; i++) {
    const j = r[i];
    for (let a = 0; a < 3; a++) {
      o.p[j * 3 + a] = s.p[i * 3 + a];
      o.n[j * 3 + a] += s.n[i * 3 + a] / c[j];
      o.c[j * 3 + a] += s.c[i * 3 + a] / c[j];
    }
    o.u[j * 2] = s.u[i * 2];
    o.u[j * 2 + 1] = s.u[i * 2 + 1];
    o.b[j] = s.b[i];
  }
  return o;
}
/** 把相連的面分成一塊一塊：回傳每一塊的頂點編號（位置相同的只留一個），same 是每個頂點對應到哪一個代表 */
function pieces(s) {
  const n = s.b.length,
    same = new Int32Array(n),
    m = new Map(),
    f = new Int32Array(n),
    find = a => {
      while (f[a] !== a) a = f[a] = f[f[a]];
      return a;
    };
  for (let i = 0; i < n; i++) {
    const k = [s.p[i * 3], s.p[i * 3 + 1], s.p[i * 3 + 2]].map(v => Math.round(v * 200)).join();
    if (!m.has(k)) m.set(k, i);
    same[i] = m.get(k);
    f[i] = i;
  }
  for (let t = 0; t < s.i.length; t += 3) {
    const a = find(same[s.i[t]]);
    for (const k of [1, 2]) {
      const b = find(same[s.i[t + k]]);
      if (b !== a) f[b] = a;
    }
  }
  const G = new Map();
  for (let i = 0; i < n; i++)
    if (same[i] === i) {
      const r = find(i);
      (G.get(r) || G.set(r, []).get(r)).push(i);
    }
  return {G: [...G.values()], same, of: i => G.get(find(same[i]))};
}
/** 主幹與每一根粗枝的末端收尖並往樹冠裡伸，抬頭看才不會像鋸斷的木樁；枝條的根部縮進主幹裡，分叉處看不到斷面 */
export function taper(s, from = 0.72, up = 0.9) {
  const {G, same} = pieces(s),
    at = i => [s.p[i * 3], s.p[i * 3 + 1], s.p[i * 3 + 2]],
    dot = (a, b, X) => (a[0] - b[0]) * X[0] + (a[1] - b[1]) * X[1] + (a[2] - b[2]) * X[2],
    part = new Map(),
    foot = V => Math.min(...V.map(i => s.p[i * 3 + 1])),
    main = G.reduce((a, b) => (foot(b) < foot(a) - 0.05 ? b : a));
  for (const V of G) {
    const C = [0, 0, 0],
      far = c =>
        V.map(at).reduce((a, b) => (Math.hypot(b[0] - c[0], b[1] - c[1], b[2] - c[2]) > Math.hypot(a[0] - c[0], a[1] - c[1], a[2] - c[2]) ? b : a));
    for (const i of V) at(i).forEach((v, a) => (C[a] += v / V.length));
    let A = far(C),
      B = far(A);
    if (A[1] > B[1]) [A, B] = [B, A];
    const L = Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]);
    if (L < 0.9) continue;
    const X = B.map((v, a) => (v - A[a]) / L),
      mid = (a, b) => {
        const W = V.map(at).filter(p => dot(p, A, X) / L >= a && dot(p, A, X) / L <= b);
        return [0, 1, 2].map(k => W.reduce((q, p) => q + p[k], 0) / (W.length || 1));
      },
      core = main.filter(i => Math.abs(s.p[i * 3 + 1] - A[1]) < 0.45), // 主幹在同一個高度的那一段
      q = {
        A,
        X,
        L,
        low: mid(from - 0.09, from + 0.09),
        top: mid(0.93, 1.01),
        up: up * Math.min(1, L / 5),
        base: V === main ? null : mid(-0.01, 0.07),
        pull: [0, 2].map(k => (core.length ? core.reduce((q, i) => q + s.p[i * 3 + k], 0) / core.length - A[k] : 0))
      };
    for (const i of V) part.set(i, q);
  }
  return warp(s, (p, n, c, i) => {
    const q = part.get(same[i]);
    if (!q) return;
    const h = dot(p, q.A, q.X) / q.L,
      t = (h - from) / (1 - from);
    if (q.base && h < 0.14) {
      const k = lerp(0.3, 1, clamp(h / 0.14));
      for (let a = 0; a < 3; a++) {
        const m = q.base[a] + q.X[a] * Math.max(0, h - 0.03) * q.L;
        p[a] = m + (p[a] - m) * k;
      }
      const d = 0.8 * (1 - clamp(h / 0.14));
      p[0] += q.pull[0] * d;
      p[2] += q.pull[1] * d;
    }
    if (t <= 0) return;
    const e = Math.min(1, t),
      k = 1 - 0.88 * e * e;
    for (let a = 0; a < 3; a++) {
      const m = lerp(q.low[a], q.top[a], e);
      p[a] = m + (p[a] - m) * k + q.X[a] * q.up * e * e;
    }
  });
}
/**
 * 任何樹幹都能用的簡化：一塊一塊沿主軸切段，每段取中心、粗細與平均色，重新包成細管。
 * 小於 min 公尺的零件（葉痕、捲葉）直接省略。ns、nk 是主幹幾個邊、幾段；枝條用三角柱、最多三段，中景看只有兩三個像素寬。
 */
export function tubes(s, ns, nk, min = 0.8) {
  const o = {p: [], n: [], c: [], u: [], b: [], i: []},
    {G} = pieces(s),
    // 每一塊外框的對角線，當作它的長度
    span = V => {
      const lo = [1e9, 1e9, 1e9],
        hi = [-1e9, -1e9, -1e9];
      for (const i of V)
        for (let a = 0; a < 3; a++) {
          lo[a] = Math.min(lo[a], s.p[i * 3 + a]);
          hi[a] = Math.max(hi[a], s.p[i * 3 + a]);
        }
      return Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
    },
    trunk = Math.max(...G.map(span)) * 0.72;
  for (const V of G) {
    const twig = span(V) < trunk,
      sides = twig ? 3 : ns,
      segs = twig ? Math.min(3, nk) : nk;
    // 主軸：離重心最遠的一點，再找離它最遠的一點
    const C = [0, 0, 0],
      far = (x, y, z) => {
        let b = 0,
          d = -1;
        for (const i of V) {
          const e = (s.p[i * 3] - x) ** 2 + (s.p[i * 3 + 1] - y) ** 2 + (s.p[i * 3 + 2] - z) ** 2;
          if (e > d) {
            d = e;
            b = i;
          }
        }
        return [s.p[b * 3], s.p[b * 3 + 1], s.p[b * 3 + 2]];
      };
    for (const i of V) for (let a = 0; a < 3; a++) C[a] += s.p[i * 3 + a] / V.length;
    let A = far(...C),
      B = far(...A);
    if (A[1] > B[1]) [A, B] = [B, A];
    const L = Math.hypot(B[0] - A[0], B[1] - A[1], B[2] - A[2]);
    if (L < min) continue;
    const X = [(B[0] - A[0]) / L, (B[1] - A[1]) / L, (B[2] - A[2]) / L],
      K = segs + 1,
      S = Array.from({length: K}, () => [0, 0, 0, 0, 0, 0, 0, 0]);
    const pr = i => ((s.p[i * 3] - A[0]) * X[0] + (s.p[i * 3 + 1] - A[1]) * X[1] + (s.p[i * 3 + 2] - A[2]) * X[2]) / L;
    for (const i of V) {
      const t = clamp(pr(i)) * segs;
      for (let k = 0; k < K; k++) {
        const w = Math.max(0, 1 - Math.abs(t - k) * 1.15);
        if (!w) continue;
        const q = S[k];
        for (let a = 0; a < 3; a++) {
          q[a] += s.p[i * 3 + a] * w;
          q[4 + a] += s.c[i * 3 + a] * w;
        }
        q[7] += w;
      }
    }
    const R = S.filter(q => q[7] > 0).map(q => [q[0] / q[7], q[1] / q[7], q[2] / q[7], 0, q[4] / q[7], q[5] / q[7], q[6] / q[7], 0]);
    if (R.length < 2) continue;
    for (const i of V) {
      let b = 0,
        d = 1e9;
      R.forEach((q, k) => {
        const e = Math.abs((q[0] - s.p[i * 3]) * X[0] + (q[1] - s.p[i * 3 + 1]) * X[1] + (q[2] - s.p[i * 3 + 2]) * X[2]);
        if (e < d) {
          d = e;
          b = k;
        }
      });
      const q = R[b],
        v = [s.p[i * 3] - q[0], s.p[i * 3 + 1] - q[1], s.p[i * 3 + 2] - q[2]],
        h = v[0] * X[0] + v[1] * X[1] + v[2] * X[2];
      q[3] += Math.hypot(v[0] - X[0] * h, v[1] - X[1] * h, v[2] - X[2] * h);
      q[7]++;
    }
    // 兩端取平均會縮進去，往外補回來
    const e0 = R[0],
      e1 = R[R.length - 1];
    for (let a = 0; a < 3; a++) {
      e0[a] += (A[a] - e0[a]) * 0.7;
      e1[a] += (B[a] - e1[a]) * 0.7;
    }
    const U = Math.abs(X[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0],
      E = [X[1] * U[2] - X[2] * U[1], X[2] * U[0] - X[0] * U[2], X[0] * U[1] - X[1] * U[0]],
      l = Math.hypot(...E);
    for (let a = 0; a < 3; a++) E[a] /= l;
    const F = [X[1] * E[2] - X[2] * E[1], X[2] * E[0] - X[0] * E[2], X[0] * E[1] - X[1] * E[0]],
      o0 = o.b.length;
    R.forEach((q, k) => {
      const r = (q[7] ? q[3] / q[7] : 0.03) * (sides < 5 ? 1.12 : 1.03) * (k === R.length - 1 ? 0.45 : 1);
      for (let j = 0; j < sides; j++) {
        const t = (j / sides) * 6.2832,
          x = Math.cos(t),
          y = Math.sin(t),
          v = [E[0] * x + F[0] * y, E[1] * x + F[1] * y, E[2] * x + F[2] * y];
        for (let a = 0; a < 3; a++) {
          o.p.push(q[a] + v[a] * r);
          o.n.push(v[a]);
          o.c.push(q[4 + a]);
        }
        o.u.push(...WHITE);
        o.b.push(s.b[V[0]]);
        if (k) {
          const a = o0 + (k - 1) * sides + j,
            b = o0 + (k - 1) * sides + ((j + 1) % sides);
          o.i.push(a, b, a + sides, b, b + sides, a + sides);
        }
      }
    });
  }
  return {
    p: Float32Array.from(o.p),
    n: Float32Array.from(o.n),
    c: Float32Array.from(o.c),
    u: Float32Array.from(o.u),
    b: Float32Array.from(o.b),
    i: o.i
  };
}
/** 樹冠橢球：[中心高, 水平半徑, 垂直半徑]，只看葉子 */
export function crownOf(s, only = true) {
  let y0 = 1e9,
    y1 = -1e9;
  const r = [];
  for (let i = 0; i < s.b.length; i++) {
    if (only && s.b[i]) continue;
    const y = s.p[i * 3 + 1];
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
    r.push(Math.hypot(s.p[i * 3], s.p[i * 3 + 2]));
  }
  r.sort((a, b) => a - b);
  return [(y0 + y1) / 2, r[(r.length * 0.96) | 0] || 0.5, Math.max(0.1, (y1 - y0) / 2)];
}
/** 每個頂點屬於哪一片葉（共用頂點的三角形算同一片） */
function shards(s) {
  const f = Int32Array.from({length: s.b.length}, (_, i) => i),
    top = a => {
      while (f[a] !== a) a = f[a] = f[f[a]];
      return a;
    };
  for (let t = 0; t < s.i.length; t += 3) {
    const a = top(s.i[t]);
    f[top(s.i[t + 1])] = a;
    f[top(s.i[t + 2])] = a;
  }
  return f.map((_, i) => top(i));
}
/** 收成 BufferGeometry。cr：crownOf 的結果，寫進 aux（樹冠座標；第四格是樹皮 1、竹稈 .8、葉子每片一個 0 到 .43 的亂數） */
export function pack(s, cr) {
  const n = s.b.length,
    g = new T.BufferGeometry(),
    N8 = new Int8Array(n * 4),
    C8 = new Uint8Array(n * 4),
    U16 = new Uint16Array(n * 2),
    X8 = new Int8Array(n * 4),
    own = shards(s);
  for (let i = 0; i < n; i++) {
    const l = Math.hypot(s.n[i * 3], s.n[i * 3 + 1], s.n[i * 3 + 2]) || 1;
    for (let a = 0; a < 3; a++) {
      N8[i * 4 + a] = Math.round((s.n[i * 3 + a] / l) * 127);
      C8[i * 4 + a] = Math.round(clamp(s.c[i * 3 + a]) * 255);
    }
    C8[i * 4 + 3] = 255;
    U16[i * 2] = Math.round(clamp(s.u[i * 2]) * 65535);
    U16[i * 2 + 1] = Math.round(clamp(s.u[i * 2 + 1]) * 65535);
    X8[i * 4] = Math.round(clamp(s.p[i * 3] / cr[1] / 2, -1, 1) * 127);
    X8[i * 4 + 1] = Math.round(clamp((s.p[i * 3 + 1] - cr[0]) / cr[2] / 2, -1, 1) * 127);
    X8[i * 4 + 2] = Math.round(clamp(s.p[i * 3 + 2] / cr[1] / 2, -1, 1) * 127);
    X8[i * 4 + 3] = s.b[i] ? s.b[i] * 127 : ((own[i] * 0.6180339887) % 1) * 55;
  }
  g.setAttribute('position', new T.BufferAttribute(s.p, 3));
  g.setAttribute('normal', new T.BufferAttribute(N8, 4, true));
  g.setAttribute('color', new T.BufferAttribute(C8, 4, true));
  g.setAttribute('uv', new T.BufferAttribute(U16, 2, true));
  g.setAttribute('aux', new T.BufferAttribute(X8, 4, true));
  g.setIndex(n > 65535 ? s.i : new T.BufferAttribute(Uint16Array.from(s.i), 1));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}
