// 人物：手繪貼圖、兩段式明暗、三級精細度、表情
import {T, V3} from './core.js';
import {MAN} from './loader.js';
import {stub} from './geo.js';
import {skinData} from './skins.js';
import {grad, patch} from './mat.js';
const HUMANS = MAN.humans; // 骨架與中繼資料；頂點與貼圖由 skins.js 依遠近載入
// 蒙皮人物：手繪貼圖＋三級精細度，一人一個材質。建模時手臂是張開的，由 _in 骨頭收回身側
const PAR = {
    hip: null,
    torso: 'hip',
    head: 'torso',
    queue: 'head',
    armL: 'torso',
    armR: 'torso',
    foreL: 'armL',
    foreR: 'armR',
    legL: 'hip',
    legR: 'hip',
    shinL: 'legL',
    shinR: 'legR',
    handL: 'foreL',
    handR: 'foreR',
    fgrL: 'handL',
    fgrR: 'handR',
    tipL: 'fgrL',
    tipR: 'fgrR',
    thmL: 'handL',
    thmR: 'handR',
    idxL: 'handL',
    idxR: 'handR',
    idtL: 'idxL',
    idtR: 'idxR',
    footL: 'shinL',
    footR: 'shinR',
    skF: 'hip',
    skB: 'hip',
    cufL: 'foreL',
    cufR: 'foreR',
    chest: 'torso',
    tail: 'queue'
  },
  hum = {};
// 兩段式明暗：皮膚暗部偏暖、布料暗部偏冷，交界帶一點血色。頂點色的 alpha 是材質遮罩（1 皮膚、.5 頭髮、0 布料）
export const HTOON = `#ifdef USE_GRADIENTMAP
 uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance(vec3 n,vec3 l){float d=dot(n,l),sk=smoothstep(.75,.95,vColor.a),hr=smoothstep(.35,.48,vColor.a)*(1.-sk),k=smoothstep(-.05,.17,d),b=k*(1.-k)*4.;vec3 sh=mix(vec3(.30,.31,.42),vec3(.50,.33,.31),sk);
 vec3 h=normalize(l+normalize(mat3(viewMatrix)*-vRel));float s=pow(max(dot(n,h),0.),22.)*hr*.35;return mix(sh,vec3(.92+.10*smoothstep(.45,.95,d)),k)+vec3(.10,.015,-.01)*b*(.35+sk)+s;}`;
const humMat = (t, o = {}) =>
  patch(
    new T.MeshToonMaterial({
      map: t,
      gradientMap: grad,
      vertexColors: !o.face,
      side: o.face ? T.FrontSide : T.DoubleSide,
      shadowSide: T.BackSide,
      ...(o.face ? {transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2} : {})
    }),
    {
      rim: o.face ? 0 : 0.42,
      live: 1,
      key: o.face ? 'hface' : o.tint ? 'humanT' : 'human',
      uniforms: o.tint ? {uTint: {value: new T.Color(o.tint)}} : {},
      fpars: o.tint ? 'uniform vec3 uTint;' : '',
      frag: f => {
        f = f.replace('#include <gradientmap_pars_fragment>', o.face ? HTOON.replaceAll('vColor.a', '1.') : HTOON);
        if (!o.face)
          f = f
            .replace(
              '#include <color_fragment>',
              // 布的背面（袖口、衣襬裡面）畫暗一點；皮膚和頭髮的背面不畫。
              // 減面時翻過去的小三角形，頂點法線還朝著鏡頭，要當成正面，不然會變成一塊灰斑或破洞
              '#include <color_fragment>\n float bk_=gl_FrontFacing?0.:1.-smoothstep(.1,.3,dot(normalize(vNormal),normalize(vViewPosition)));if(bk_>.5&&vColor.a>.4)discard;diffuseColor.rgb*=mix(vec3(1.),vec3(.58,.55,.58),bk_);'
            )
            .replace(
              '#include <normal_fragment_begin>',
              'float faceDirection=bk_>.5?-1.:1.;vec3 normal=normalize(vNormal)*faceDirection;vec3 nonPerturbedNormal=normal;'
            );
        return o.tint
          ? f.replace(
              '#include <color_fragment>',
              '#include <color_fragment>\n {float k=(1.-smoothstep(.05,.25,vColor.a))*(1.-smoothstep(.24,.40,diffuseColor.r-diffuseColor.b));diffuseColor.rgb=mix(diffuseColor.rgb,uTint*(dot(diffuseColor.rgb,vec3(.35,.5,.15))*1.55+.10),k*.74);}'
            )
          : f;
      }
    }
  );
function humanData(name) {
  if (hum[name]) return hum[name];
  const K = skinData('h', name),
    {M, g} = K,
    sp = new T.Sphere(V3(0, 0.9, 0), 1.7);
  for (const q of g) q.boundingSphere = sp.clone();
  // 五官貼片：眼 4 格 × 嘴 4 格，只換 UV，不用變形
  const fc = {},
    plate = (q, k) => {
      const f = K.face,
        e = k >> 2,
        m = k & 3,
        u = new Float32Array(f.v * 2);
      for (let i = 0; i < f.v; i++) {
        const x = f.uv[i * 2] / 65535,
          y = f.uv[i * 2 + 1] / 65535;
        if (i < f.e) {
          u[i * 2] = ((e & 1) + 0.004 + x * 0.992) * 0.5;
          u[i * 2 + 1] = ((e >> 1) + 0.004 + y * 0.992) * 0.4;
        } else {
          u[i * 2] = (m + 0.01 + x * 0.98) * 0.25;
          u[i * 2 + 1] = 0.8 + (0.01 + y * 0.98) * 0.2;
        }
      }
      if (!K.fa) K.fa = [new T.BufferAttribute(f.pos, 3), new T.BufferAttribute(f.nrm, 4, true), new T.BufferAttribute(f.idx, 1)];
      q.setAttribute('position', K.fa[0]);
      q.setAttribute('normal', K.fa[1]);
      q.setAttribute('uv', new T.BufferAttribute(u, 2));
      q.setIndex(K.fa[2]);
      q.setDrawRange(0, Infinity);
    };
  const face = (e, m) => {
    const k = e * 4 + m;
    if (fc[k]) return fc[k];
    const q = (fc[k] = stub('f'));
    q.boundingSphere = new T.Sphere(V3(0, 0.1, 0), 0.3);
    if (K.face) plate(q, k);
    return q;
  };
  K.onface.push(() => {
    for (const k in fc) plate(fc[k], +k);
  });
  // 五官的貼圖只有近看才載，沒有的時候整片不畫
  const fmat = humMat(K.ftex.t, {face: 1});
  fmat.visible = K.ftex.lv >= 0;
  K.ftex.on = l => (fmat.visible = l >= 0);
  return (hum[name] = {K, M, g, p: M.p, a: M.a, sc: M.sc, face, mat: humMat(K.tex.t), fmat, hand: M.hand});
}
const tinted = new Map();
export function buildHuman(name, tint) {
  const {K, M, g, p, a, sc, face, mat: mat0, fmat, hand} = humanData(name),
    mat = tint ? tinted.get(name + tint) || tinted.set(name + tint, humMat(mat0.map, {tint})).get(name + tint) : mat0,
    root = new T.Group(),
    B = HUMANS.meta[name].bones || HUMANS.bones,
    parts = {root},
    skin = [],
    rest = {};
  B.forEach((n, i) => {
    const o = new T.Bone();
    o.name = n;
    parts[n] = o;
    const q = p[i],
      par = PAR[n],
      pi = par ? p[B.indexOf(par)] : [0, 0, 0];
    o.position.set(q[0] - pi[0], q[1] - pi[1], q[2] - pi[2]);
    rest[n] = o.position.clone();
    skin[i] = o;
  });
  for (const s of ['L', 'R']) {
    const n = 'arm' + s,
      o = new T.Bone();
    o.name = n + '_in';
    parts[o.name] = o;
    parts[n].add(o);
    skin[B.indexOf(n)] = o;
  }
  for (const n of B) {
    const par = PAR[n];
    (par ? parts[par + '_in'] || parts[par] : root).add(parts[n]);
  }
  root.updateMatrixWorld(true);
  const sk = new T.Skeleton(skin);
  // 三級精細度共用一副骨架，依距離切換
  const lod = g.map((q, i) => {
    const m = new T.SkinnedMesh(q, mat);
    m.castShadow = true;
    m.boundingSphere = q.boundingSphere.clone();
    m.bind(sk, new T.Matrix4());
    m.visible = i === 0;
    root.add(m);
    return m;
  });
  const fm = new T.Mesh(face(0, 0), fmat);
  fm.renderOrder = 1;
  parts.head.add(fm);
  K.roots.push(root); // 登記給 stream.js，依遠近決定載哪些
  parts.armL_in.rotation.z = -a;
  parts.armR_in.rotation.z = a;
  for (const n of B) parts[n].userData.rest = rest[n];
  // 手指往掌心彎的轉軸（左右手不同），anim.js 的 grip() 用
  if (M.ax)
    for (const s of ['L', 'R']) {
      for (const n of ['fgr', 'tip', 'idx', 'idt']) parts[n + s].userData.ax = V3(...M.ax[s][0]);
      parts['thm' + s].userData.ax = V3(...M.ax[s][1]);
    }
  parts.wide = M.wide || 0;
  parts.robe = M.robe || 0;
  parts.lv = 0;
  root.scale.setScalar(sc);
  const u = root.userData;
  u.parts = parts;
  u.human = true;
  u.lod = lod;
  u.lv = 0;
  u.sc = sc;
  u.hand = hand;
  u.fore = p[B.indexOf('foreR')];
  u.seed = Math.random() * 9;
  u.next = 1 + u.seed * 0.4;
  u.setLod = i => {
    if (i !== u.lv) {
      lod[u.lv].visible = false;
      lod[i].visible = true;
      u.lv = parts.lv = i;
      fm.visible = i < 2; // 遠級的五官直接畫在貼圖上，少一次繪製
    }
  };
  // 眨眼：半、閉、半；說話：依節奏換嘴形；talk=2 是笑眼
  u.face = (t, talk) => {
    if (t > u.next + 0.2) u.next = t + 1.8 + Math.random() * 3.6;
    const k = t - u.next,
      e = k > 0 && k < 0.2 ? (k > 0.05 && k < 0.14 ? 2 : 1) : talk === 2 ? 3 : 0;
    let m = 0;
    if (talk === 1) {
      const w = Math.sin(t * 11 + u.seed) * 0.6 + Math.sin(t * 17.3) * 0.5;
      m = w > 0.55 ? 2 : w > 0.1 ? 1 : w > -0.12 ? 3 : 0;
    }
    const q = face(e, m);
    if (fm.geometry !== q) fm.geometry = q;
  };
  return root;
}
