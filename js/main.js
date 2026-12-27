// 遊戲主體：輸入、鏡頭、描繪、任務、存檔、主迴圈
import {H, T, U, V3, WORLD, angd, clamp, lerp, sm} from './core.js';
import {env, envReady} from './env.js';
import {CFGV, bootDone, conf, stat} from './loader.js';
import {coverReady, lowReady} from './skins.js';
import * as stream from './stream.js';
import * as warm from './warm.js';
import {breath, glowMat, loadTextures, makeMats, mats, setArchTex, setClouds, setNear, tex} from './mat.js';
import * as W from './world.js';
import * as A from './actors.js';
import * as AU from './audio.js';
import {
  $,
  el,
  press,
  setTouch,
  touch,
  toast,
  dialog,
  talking,
  advance,
  portraits,
  card,
  book,
  map,
  pageOK,
  fullDone,
  pickKey,
  setHold,
  endT
} from './ui.js';
import {gpuTimer, perfToggle, perfTick, perfOn} from './perf.js';
import {LADDER, Pace} from './pace.js';
import {castMesh, initShadow, readyShadow, shadow, warmShadow} from './shadow.js';
import {setBatch} from './batch.js';
import {initOut, out, present} from './upscale.js';
import {F, site} from './layout.js';
import {buildLife, tickLife, tickSmoke} from './life.js';
import {SPIRITS, ELDERS, STELES, NPCS, CHAT, QUESTS, SCENES, HEARD, SKIP, TIPS, MEADOW} from './data.js';
import {TALES, heard, runTale, talePic, talesView, tickTales} from './tales.js';
import {DRAFT, MORE} from './gate.js';
import {store, tabStore} from './keep.js';
const {scene} = W,
  P = A.P,
  PI = Math.PI,
  TAU = PI * 2,
  sfx = AU.sfx;
// ---- 設定與存檔
// 測速要換畫質再測時，先記在分頁裡（tabStore）再重新載入；那一次的畫質只是借用，不寫進設定
const KEY = 'wulixue-v2';
const cfg = Object.assign({m: 60, s: 80, l: 100, h: 'hero'}, store.get(KEY + '-cfg'), {v: CFGV});
// 沒選過畫質就依裝置挑；qa 表示是系統挑的，之後還可以替玩家調整，玩家自己按過就不再動
// （loader.js 要先知道畫質才能抓對大小的貼圖，所以在那裡挑）
if (conf.fresh) {
  cfg.q = conf.own;
  cfg.qa = 1;
  cfg.qd = Date.now(); // 一個星期後再重新量（見 loader.js）
}
const fresh = () => ({
  q: 0,
  rec: {},
  st: [],
  bait: 3,
  pos: null,
  t: 7.2,
  dr: 0,
  done: false,
  got: [],
  tips: [],
  intro: false,
  full: false,
  old: {},
  os: {}
});
let G = Object.assign(fresh(), store.get(KEY) || (o => o && {...o, pos: null})(store.get('wulixue-v1'))); // 地圖改成真實地形，舊存檔保留進度、位置重設
// 任務會增減，存檔記的是任務代號；更早的存檔只有序號，當時的代號就是 q 加序號
{
  const id = G.qid || (G.q ? 'q' + G.q : 'q0'),
    i = QUESTS.findIndex(q => q.id === id);
  if (i >= 0) G.q = i;
  else {
    // 做到一半的段落這一版看不到，接著下一個看得到的；主線已經做完的停在最後
    let k = SKIP[id];
    while (k && !QUESTS.some(q => q.id === k)) k = SKIP[k];
    G.q = k ? QUESTS.findIndex(q => q.id === k) : QUESTS.length;
  }
}
$('#rev').hidden = !DRAFT;
const save = () => {
  if (lab.on) return; // 測速中的位置和時間都是假的
  G.pos = [+P.pos.x.toFixed(1), +P.pos.y.toFixed(1), +P.pos.z.toFixed(1)];
  G.qid = QUESTS[G.q]?.id || 'end';
  store.set(KEY, G);
};
const lend = tabStore.get(KEY + '-bench-q'),
  own = {q: cfg.q, qa: cfg.qa, qd: cfg.qd};
tabStore.set(KEY + '-bench-q', null);
if (lend) cfg.q = lend;
const saveCfg = () => store.set(KEY + '-cfg', lend ? {...cfg, ...own} : cfg);
if (cfg.qa) saveCfg(); // 挑好就記著，免得每次進來量到不一樣的，兩套貼圖都下載
// pr 場景的像素倍率、out 畫布的像素倍率（場景比畫布小的部分用放大補上，見 upscale.js）
const TIER = {
    low: {pr: 1, out: 1.5, shadow: 0, lod1: 90, blades: 3, grassN: 70, grassR: 24, t0: 24, t1: 75, t2: 300, low: 55, scatter: 2600},
    mid: {pr: 1.25, out: 1.75, shadow: 1024, lod1: 130, blades: 4, grassN: 104, grassR: 30, t0: 36, t1: 120, t2: 420, low: 75, scatter: 4600},
    high: {pr: 1.75, out: 2.25, shadow: 2048, lod1: 190, blades: 5, grassN: 160, grassR: 42, t0: 60, t1: 190, t2: 650, low: 115, scatter: 7000}
  },
  Q = {...(TIER[cfg.q] || TIER.mid)};
// 遠樹替身的圖集與地面遠層的大小分三檔。手機的螢幕小，同一個畫質低一檔就夠清楚，顯示卡記憶體少兩三成
Q.atlas = Math.max(0, ({low: 0, mid: 1, high: 2}[cfg.q] ?? 1) - touch);
// ---- 啟動
const cv = $('#c');
let rn;
try {
  rn = new T.WebGLRenderer({canvas: cv, antialias: cfg.q !== 'low', powerPreference: 'high-performance'});
} catch (e) {
  $('#tip').textContent = '這個瀏覽器無法開啟 3D 畫面，請改用較新的瀏覽器。';
  e.shown = true;
  throw e;
}
rn.outputColorSpace = T.SRGBColorSpace;
rn.info.autoReset = true;
const cam = new T.PerspectiveCamera(58, 1, 0.15, 3600);
const past = store.get(KEY + '-pace'), // 上次玩到最後的退讓程度，這次從附近開始，不必再卡一次
  pace = new Pace({start: past?.q === cfg.q ? clamp(past.i - 1, 0, 6) : 0});
let baseK = 1,
  sized = '';
const size = () => {
  // 以畫布實際占的大小為準：手機瀏覽器的工具列收合、加到主畫面後旋轉，innerHeight 不一定跟得上
  const w = cv.clientWidth || innerWidth,
    h = cv.clientHeight || innerHeight,
    pr = Math.min(devicePixelRatio || 1, Q.out);
  if (sized === (sized = [w, h, pr].join())) return;
  baseK = Math.min(1, Q.pr / pr);
  out.k = baseK * pace.k;
  rn.setPixelRatio(pr);
  rn.setSize(w, h, false);
  cam.aspect = w / h;
  cam.updateProjectionMatrix();
};
addEventListener('resize', size);
addEventListener('orientationchange', () => setTimeout(size, 300));
if (window.ResizeObserver) new ResizeObserver(size).observe(cv);
size();
// 有些著色器用 flat 變數。蘋果的 Metal 取第一個頂點的值，WebGL 取最後一個，不先講好，瀏覽器每次繪製都要改寫索引；
// 我們每一株、每一筆的值在所有頂點都一樣，用哪一個都行
const provoke = () => {
  const x = rn.getContext().getExtension('WEBGL_provoking_vertex');
  x?.provokingVertexWEBGL(x.FIRST_VERTEX_CONVENTION_WEBGL);
};
provoke();
cv.addEventListener('webglcontextrestored', provoke);
initShadow(rn, scene, W.sun, cfg.q);
initOut(rn);
/** 建場景的進度；每一步之間讓出主執行緒，下載與畫面都不會停 */
const step = (k, t) => {
  stat.build = k;
  stat.text = t;
  stat.onchange?.();
  return breath();
};
// 畫質檔位也決定貼圖大小（人物貼圖見 loader.js 的 conf）與房舍換簡模的距離
setArchTex(cfg.q === 'low' || (touch && cfg.q !== 'high') ? 0.5 : 1);
setClouds(cfg.q !== 'low');
if (cfg.q === 'low') setNear(0);
const PROPK = {low: 36, mid: 50, high: 68}[cfg.q] || 60,
  LODK = {low: 0.6, mid: 0.8, high: 1.25}[cfg.q] || 1;
// 一邊下載一邊建：地表色與遮罩先到就先堆地形，植物與簡模到了再種；其餘的檔這時還在路上
stream.start(rn);
await loadTextures(Math.min(4, rn.capabilities.getMaxAnisotropy()), rn);
makeMats();
await step(0.05, '堆起山形');
W.buildTerrain(Q);
await breath();
W.buildSky(Q);
W.buildWater(Q);
await envReady;
await step(0.15, '種下樟樹與菁葉');
W.buildProps();
W.finishProps();
await step(0.2, '鋪上泥土與草皮');
W.fillForest(); // 先決定補種的樹在哪裡，地面快取才會連它們的樹腳一起畫
W.dressTerrain(Q, rn); // 遮罩定稿後才畫地面快取
await step(0.25, '蓋起木柵庄');
await tex.leaf.ready; // 葉片圖集要拿原圖來畫
W.buildPlants(Q, rn);
tex.leaf.image.close?.(); // 圖集排好了，原圖不用再佔記憶體
await breath();
await W.groundReady(); // 草要照畫好的地面長
const grass = W.buildGrass(Q);
await breath();
A.buildHero(cfg.h);
for (const g of MORE.has) await import(`./draft/${g}_pose.js`).catch(() => {});
A.buildNPC();
await breath();
A.buildSpirits();
A.buildCritters();
await breath();
A.buildDragon();
A.buildBlobs();
buildLife({low: 14, mid: 26, high: 42}[cfg.q] || 26);
await step(0.4, '喚醒物靈');
// ---- 光點：燈籠、螢火、墨花
const GL = 600,
  gp = new Float32Array(GL * 3),
  gc = new Float32Array(GL * 4);
const glows = new T.Points(
  new T.BufferGeometry().setAttribute('position', new T.BufferAttribute(gp, 3)).setAttribute('gc', new T.BufferAttribute(gc, 4)),
  new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    uniforms: {h: {value: 1}},
    vertexShader:
      'attribute vec4 gc;varying vec3 c;uniform float h;void main(){c=gc.rgb;vec4 m=viewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=min(gc.a*h/max(-m.z,.3),260.);}',
    fragmentShader:
      'varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;float a=pow(max(1.-d,0.),2.4)+smoothstep(.22,.1,d)*.6;gl_FragColor=vec4(c*a,1.);}'
  })
);
glows.frustumCulled = false;
glows.renderOrder = 5;
scene.add(glows);
const forgeP = V3(-156 - 0.05 * Math.cos(2.75) + 0.45 * Math.sin(2.75), 0, -62 + 0.05 * Math.sin(2.75) + 0.45 * Math.cos(2.75));
forgeP.y = H(-156, -62) + 0.8;
let gn = 0;
const glow = (x, y, z, r, g, b, s) => {
  if (gn >= GL) return;
  gp.set([x, y, z], gn * 3);
  gc.set([r, g, b, s], gn * 4);
  gn++;
};
const lamp = new T.PointLight(0xffb566, 0, 15, 1.6);
scene.add(lamp);
const FF = [...Array(150)].map((_, i) => ({a: i * 2.4, r: 4 + ((i * 7.3) % 34), h: 0.4 + ((i * 1.7) % 2.2), s: 0.3 + (i % 7) * 0.09}));
const parts = [];
const burst = (p, n, c, v = 3) => {
  for (let i = 0; i < n; i++)
    parts.push({p: p.clone(), v: V3((Math.random() - 0.5) * v, Math.random() * v * 0.8, (Math.random() - 0.5) * v), l: 1, c});
};
// 墨花粒子（一般混合，用於描繪完成）
// ---- 野果與靈墨
const picks = [];
let bush_, berry_;
const berryG = (n, r, sp) => {
  const P = [],
    N = [],
    C = [],
    I = [],
    b = new T.IcosahedronGeometry(1, 1),
    // 二十面體的 240 個頂點其實只有 42 個不同的位置，共用之後野果的頂點少掉八成
    ky = new Map(),
    ix = [],
    q = new T.BufferAttribute(new Float32Array(126), 3),
    a = V3(),
    c = new T.Color(),
    R = i => {
      const s = Math.sin(i * 91.7 + 4.1) * 4375.85;
      return s - Math.floor(s);
    };
  for (let i = 0; i < 240; i++) {
    a.fromBufferAttribute(b.attributes.position, i);
    const k = a.toArray().map(v => Math.round(v * 99)) + '';
    if (!ky.has(k)) {
      q.setXYZ(ky.size, a.x, a.y, a.z);
      ky.set(k, ky.size);
    }
    ix.push(ky.get(k));
  }
  for (let i = 0; i < n; i++) {
    for (const v of ix) I.push(v + P.length / 3);
    const o = sp(i, R),
      s = r * (0.8 + 0.45 * R(i * 7 + 1));
    c.setHSL(0.995 + 0.02 * R(i * 5), 0.8, 0.24 + 0.12 * R(i * 3 + 2));
    for (let v = 0; v < q.count; v++) {
      a.fromBufferAttribute(q, v);
      const k = 1 + 0.1 * Math.sin(a.x * 11 + i) * Math.sin(a.y * 13) * Math.sin(a.z * 9 + 1);
      P.push(o.x + a.x * s * k, o.y + a.y * s * 1.12 * k, o.z + a.z * s * k);
      N.push(a.x, a.y, a.z);
      const u = 0.72 + 0.42 * (a.y * 0.5 + 0.5);
      C.push(c.r * u, c.g * u, c.b * u);
    }
  }
  return {
    P,
    N,
    C,
    I,
    geo() {
      const g = new T.BufferGeometry();
      g.setAttribute('position', new T.Float32BufferAttribute(P, 3));
      g.setAttribute('normal', new T.Float32BufferAttribute(N, 3));
      g.setAttribute('color', new T.Float32BufferAttribute(C, 3));
      g.setIndex(I);
      return g;
    }
  };
};
// 虎婆刺一類的懸鉤子：春天白花與紅色聚合果同在一叢（中研院標本 HAST:95325）
{
  const m = new T.MeshToonMaterial({vertexColors: true, side: T.DoubleSide, gradientMap: mats.char.gradientMap});
  env.bush.g.computeBoundingBox();
  const bb = env.bush.g.boundingBox,
    bw = (bb.max.x - bb.min.x) * 0.5 * 0.62,
    bh = bb.max.y * 0.62,
    on = (a, u, k) => V3(Math.cos(a) * Math.sqrt(1 - u * u) * bw * k, bh * (0.3 + 0.66 * u), Math.sin(a) * Math.sqrt(1 - u * u) * bw * k),
    B = berryG(26, 0.036, (i, R) => on(i * 2.4, 0.05 + 0.86 * R(i), 0.62 + 0.12 * R(i + 50)).multiply(V3(1, 0.9, 1)));
  for (let i = 0; i < 9; i++) {
    const c = on(i * 2.4 + 1.1, 0.25 + 0.7 * ((i * 0.37) % 1), 0.74),
      n = V3(c.x / bw, 0.9, c.z / bw).normalize(),
      t = V3(1, 0, 0.3).cross(n).normalize(),
      s = V3().crossVectors(n, t);
    for (let k = 0; k < 5; k++) {
      const a = (k * TAU) / 5,
        b = a + 0.52,
        d = a - 0.52,
        pt = (x, r) =>
          c
            .clone()
            .addScaledVector(t, Math.cos(x) * r)
            .addScaledVector(s, Math.sin(x) * r)
            .addScaledVector(n, 0.012);
      for (const v of [c, pt(d, 0.042), pt(a, 0.064), c, pt(a, 0.064), pt(b, 0.042)]) {
        B.I.push(B.P.length / 3);
        B.P.push(v.x, v.y, v.z);
        B.N.push(n.x, n.y, n.z);
        const w = v === c ? [0.93, 0.8, 0.35] : [0.97, 0.97, 0.93];
        B.C.push(...w);
      }
    }
  }
  let k = 0;
  const R = i => {
    const s = Math.sin(i * 127.1) * 43758.5;
    return s - Math.floor(s);
  };
  const spots = [];
  for (const s of Object.values(WORLD.sites))
    for (let i = 0; i < 5; i++) {
      const a = R(k++) * 6.28,
        r = s[3] + 4 + R(k++) * 22;
      spots.push([s[0] + Math.cos(a) * r, s[1] + Math.sin(a) * r]);
    }
  for (const p of Object.values(WORLD.paths))
    for (let i = 6; i < p.length; i += 8) spots.push([p[i][0] + (R(k++) - 0.5) * 9, p[i][1] + (R(k++) - 0.5) * 9]);
  for (let [x, z] of spots) {
    for (let k = 0; k < 6 && (W.pathDist(x, z) < 2.1 || W.blocked(x, H(x, z) + 0.3, z)); k++) {
      x += 1.7 * Math.cos(k * 2.4 + x);
      z += 1.7 * Math.sin(k * 2.4 + x);
    }
    if (W.water(x, z) > H(x, z) - 0.2 || Math.abs(x) > 430 || Math.abs(z) > 430) continue;
    const o = new T.Object3D();
    o.position.set(x, H(x, z), z);
    o.rotation.y = x * 3.7 + z;
    o.scale.setScalar(0.86 + 0.28 * Math.abs(Math.sin(x * 7.1 + z * 3.3)));
    o.updateMatrix();
    picks.push({o, on: true, t: 0, m2: o.matrix.clone().multiply(new T.Matrix4().makeScale(0.62, 0.62, 0.62))});
  }
  bush_ = new T.InstancedMesh(env.bush.g, mats.low, picks.length);
  berry_ = new T.InstancedMesh(B.geo(), m, picks.length);
  for (const q of [bush_, berry_]) {
    q.frustumCulled = false;
    q.count = 0;
    scene.add(q);
  }
  castMesh(
    env.bush.g,
    mats.low,
    picks.map(p => p.m2)
  );
}
let pickN = 0;
function drawPicks() {
  let a = 0,
    b = 0;
  for (const p of picks) {
    const q = p.o.position;
    if (!p.o.visible || !W.inView(q.x, q.y + 0.6, q.z, 1.4)) continue;
    bush_.setMatrixAt(a++, p.m2);
    if (p.on) berry_.setMatrixAt(b++, p.o.matrix);
  }
  bush_.count = a;
  berry_.count = b;
  bush_.instanceMatrix.needsUpdate = berry_.instanceMatrix.needsUpdate = true;
}
const baitG = berryG(9, 0.052, (i, R) =>
    V3(Math.cos(i * 2.4) * 0.075 * (i ? 1 : 0), (i % 3) * 0.05 - 0.05, Math.sin(i * 2.4) * 0.075 * (i ? 1 : 0))
  ).geo(),
  baitM = new T.MeshToonMaterial({vertexColors: true, gradientMap: mats.char.gradientMap}),
  baits = [];
// ---- 輸入
const keys = {},
  inp = {x: 0, y: 0, run: false, jump: false, crouch: false};
let yaw = PI,
  pitch = 0.24,
  dist = 5.6,
  distT = 5.6,
  sketch = false,
  playing = false,
  busy = false,
  paused = false,
  camKick = 0;
let joy = null,
  look = null,
  pinch = 0;
const sens = () => (0.0052 * cfg.l) / 100;
const free = () => playing && !busy && !talking() && !paused;
// ---- 留影：收起介面，鏡頭繞著畫師轉，換姿勢
let photo = false,
  phT = 0,
  phD = 0;
const phS = k => {
    P.show = k;
    document.querySelectorAll('#ph [data-s]').forEach(b => b.classList.toggle('on', b.dataset.s === k));
  },
  phWake = () => {
    phT = performance.now();
    $('#ph').classList.remove('dim');
  };
function setPhoto(v) {
  if (v === photo || (v && (!free() || ride || P.swim || P.glide || A.dragon.on))) return;
  photo = v;
  document.body.classList.toggle('photo', v);
  $('#ph').hidden = !v;
  if (v) {
    if (sketch) setSketch(false);
    if (inp.crouch) setCrouch(false);
    for (const k in keys) keys[k] = 0;
    inp.x = inp.y = 0;
    phD = distT;
    distT = 3.3;
    yaw = P.yaw + PI + 0.42;
    pitch = 0.05;
    phS('');
    phWake();
    document.exitPointerLock?.();
  } else {
    distT = phD;
    P.show = '';
    P.showLook = 0;
    yaw = P.yaw;
    pitch = 0.24;
  }
}
$('#ph').onclick = e => {
  const b = e.target.closest('button');
  if (!b) return;
  phWake();
  if (b.id === 'phx') setPhoto(false);
  else if (b.dataset.z) distT = clamp(distT * (1 + 0.18 * b.dataset.z), 1.5, 11);
  else phS(b.dataset.s);
};
for (const n of ['pointermove', 'pointerdown', 'keydown']) addEventListener(n, () => photo && phWake());
// 有鍵盤也有觸控螢幕的電腦：摸到螢幕才把按鈕拿出來
addEventListener(
  'pointerdown',
  e => {
    if (touch || e.pointerType !== 'touch') return;
    setTouch(true);
    if (playing) pads();
  },
  true
);
cv.addEventListener('pointerdown', e => {
  if (!free()) return;
  cv.setPointerCapture(e.pointerId);
  if (e.pointerType === 'touch') {
    if (!joy && !photo && e.clientX < innerWidth * 0.46 && e.clientY > innerHeight * 0.25) {
      joy = {id: e.pointerId, x: e.clientX, y: e.clientY};
      const j = $('#joy');
      j.hidden = false;
      j.style.left = e.clientX + 'px';
      j.style.top = e.clientY + 'px';
      j.firstChild.style.transform = '';
      $('#joyhint').hidden = true;
    } else if (!look) look = {id: e.pointerId, x: e.clientX, y: e.clientY};
    else pinch = Math.hypot(e.clientX - look.x, e.clientY - look.y);
  } else {
    if (e.button === 2) {
      if (!photo) setSketch(!sketch);
      return;
    }
    look = {id: e.pointerId, x: e.clientX, y: e.clientY};
    if (document.pointerLockElement !== cv && !photo)
      try {
        const r = cv.requestPointerLock?.();
        r?.catch?.(() => {});
      } catch (_) {}
  }
});
const turn = (dx, dy) => {
  const k = sens() * (sketch ? 0.62 : 1);
  yaw -= dx * k;
  pitch = clamp(pitch + dy * k * 0.82, -0.75, 1.25);
};
cv.addEventListener('pointermove', e => {
  if (joy && e.pointerId === joy.id) {
    let x = e.clientX - joy.x,
      y = e.clientY - joy.y,
      l = Math.hypot(x, y);
    const m = 50;
    if (l > m) {
      x *= m / l;
      y *= m / l;
    }
    inp.x = x / m;
    inp.y = y / m;
    $('#joy i').style.transform = `translate(${x}px,${y}px)`;
  } else if (document.pointerLockElement === cv) turn(e.movementX, e.movementY);
  else if (look && e.pointerId === look.id) {
    turn(e.clientX - look.x, e.clientY - look.y);
    look.x = e.clientX;
    look.y = e.clientY;
  }
});
const up = e => {
  if (joy && e.pointerId === joy.id) {
    joy = null;
    inp.x = inp.y = 0;
    $('#joy').hidden = true;
  }
  if (look && e.pointerId === look.id) look = null;
};
cv.addEventListener('pointerup', up);
cv.addEventListener('pointercancel', up);
cv.addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener(
  'wheel',
  e => {
    distT = clamp(distT * Math.exp(clamp(e.deltaY * (e.deltaMode ? 30 : 1), -50, 50) * 0.002), photo ? 1.5 : 3, 11); // 觸控板一次送很多小的，照幅度算
    e.preventDefault();
  },
  {passive: false}
);
document.addEventListener('gesturestart', e => e.preventDefault());
document.addEventListener(
  'touchmove',
  e => {
    if (!e.target.closest?.('.scr,input')) e.preventDefault();
  },
  {passive: false}
);
const CO = {KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r'};
addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT') return;
  const c = e.code;
  if (c === 'Tab' || (c === 'Space' && e.target === cv)) e.preventDefault();
  if (e.repeat) return;
  if (talking()) {
    if (pickKey(c)) {
      e.preventDefault();
      return;
    }
    if (e.target.tagName !== 'BUTTON' && ['Space', 'Enter', 'KeyE', 'KeyF'].includes(c)) {
      e.preventDefault();
      advance();
    }
    return;
  }
  if (c === 'Escape' && paused) {
    closeP();
    return;
  }
  if (!playing || busy) return;
  if (paused) {
    if (c === 'Tab' || c === 'KeyM') closeP();
    return;
  }
  if (c === 'KeyP') {
    setPhoto(!photo);
    return;
  }
  if (photo) {
    const k = {Digit1: '', Digit2: 'wave', Digit3: 'draw', Digit4: 'hat'}[c];
    if (k !== undefined) phS(k);
    else if (c === 'Escape') setPhoto(false);
    return;
  }
  if (CO[c]) keys[CO[c]] = 1;
  if (c.startsWith('Shift')) inp.run = true;
  if (c === 'Space') {
    inp.jump = true;
    e.preventDefault();
  }
  if (c === 'KeyX') {
    inp.roll = true;
    e.preventDefault();
  }
  if (c === 'KeyC' || c === 'ControlLeft') setCrouch(!inp.crouch);
  if (c === 'KeyQ') setSketch(!sketch);
  if (c === 'KeyR') throwBait();
  if (c === 'KeyE' || c === 'KeyF' || c === 'Enter') use();
  if (c === 'Tab') openP('bk');
  if (c === 'KeyM') openP('mp');
});
addEventListener('keyup', e => {
  const c = e.code;
  if (CO[c]) keys[CO[c]] = 0;
  if (c.startsWith('Shift')) inp.run = false;
});
addEventListener('blur', () => {
  for (const k in keys) keys[k] = 0;
  inp.run = false;
});
const tap = (s, f) =>
  $(s).addEventListener('pointerdown', e => {
    e.preventDefault();
    e.stopPropagation();
    if (free()) f();
  });
tap('#bJ', () => (inp.jump = true));
tap('#bD', () => (inp.roll = true));
tap('#bC', () => setCrouch(!inp.crouch));
tap('#bS', () => setSketch(!sketch));
tap('#bB', () => throwBait());
tap('#bR', () => {
  inp.run = !inp.run;
  $('#bR').classList.toggle('on', inp.run);
  if (inp.run && inp.crouch) setCrouch(false);
});
press($('#oB'), () => free() && openP('bk'));
press($('#oM'), () => free() && openP('mp'));
press($('#oS'), () => free() && openP('st'));
$('#phb').onclick = () => {
  closeP();
  setTimeout(() => setPhoto(true), 60);
};
press($('#use'), () => use());
const setCrouch = v => {
  inp.crouch = v;
  if (v && touch) {
    inp.run = false;
    $('#bR').classList.remove('on');
  }
  $('#bC').classList.toggle('on', v);
  sfx('ui');
};
let wetT = 0;
const setSketch = v => {
  if (v && (P.glide || P.swim || P.stun > 0)) {
    if (P.swim && performance.now() - wetT > 4000) {
      wetT = performance.now();
      toast('', '水裡墨會化開，先踩到岸邊或淺灘再提筆', 2600);
    }
    sfx('ui');
    return;
  }
  sketch = v;
  $('#bS').classList.remove('pulse');
  if (v && !A.dragon.on) {
    const c = A.spirits
      .filter(
        c =>
          !c.gone &&
          c.st !== 'away' &&
          !(c.cool > 0) &&
          c.d < 15.5 &&
          Math.abs(angd(yaw, Math.atan2(c.pos.x - P.pos.x, c.pos.z - P.pos.z))) < (touch ? 1.25 : 0.7)
      )
      .sort((a, b) => a.d - b.d)[0];
    if (c) snapTo = {c, t: 0.45};
  }
  $('#bS').classList.toggle('on', v);
  $('#ret').hidden = !v;
  ink = 0;
  tgt = null;
  sfx(v ? 'page' : 'ui');
};
// ---- 面板
let tab = 's';
function openP(id) {
  if (document.pointerLockElement) document.exitPointerLock();
  paused = id;
  $('#' + id).hidden = false;
  $('#hud').classList.add('off');
  sfx('page');
  if (id === 'bk') book(G, tab, t => talePic(rn, cam, t));
  if (id === 'mp') {
    const t = target();
    map(G, P.pos, P.yaw, t);
  }
  inp.x = inp.y = 0;
  for (const k in keys) keys[k] = 0;
}
function closeP() {
  $('#' + paused).hidden = true;
  paused = false;
  $('#hud').classList.remove('off');
  sfx('page');
  saveCfg();
  cv.focus();
}
document.querySelectorAll('[data-close]').forEach(b => (b.onclick = closeP));
document.querySelectorAll('[data-tab]').forEach(
  b =>
    (b.onclick = () => {
      tab = b.dataset.tab;
      book(G, tab, t => talePic(rn, cam, t));
      sfx('page');
    })
);
$('#mp canvas').onclick = async e => {
  const r = e.target.getBoundingClientRect(),
    x = ((e.clientX - r.left) / r.width - 0.5) * 900,
    z = ((e.clientY - r.top) / r.height - 0.5) * 900;
  const s = STELES.filter(s => G.st.includes(s.id))
    .map(s => [Math.hypot(s.x - x, s.z - z), s])
    .sort((a, b) => a[0] - b[0])[0];
  if (!s || s[0] > 42) return;
  closeP();
  await warp(s[1].x + 1.6, s[1].z + 2.2, PI);
  if (Math.hypot(P.pos.x - s[1].x, P.pos.z - s[1].z) < 9) toast(s[1].n);
};
$('#vM').value = cfg.m;
$('#vS').value = cfg.s;
$('#vL').value = cfg.l;
const vols = () => {
  AU.vol.m = cfg.m / 100;
  AU.vol.s = cfg.s / 100;
  AU.setVol();
};
vols();
$('#vM').oninput = e => {
  cfg.m = +e.target.value;
  vols();
};
$('#vS').oninput = e => {
  cfg.s = +e.target.value;
  vols();
};
$('#vL').oninput = e => (cfg.l = +e.target.value);
const pfB = $('#pf'),
  pfS = v => {
    perfToggle(v);
    pfB.textContent = v ? '關閉' : '顯示';
    pfB.classList.toggle('on', v);
  };
pfB.onclick = () => pfS(!perfOn());
pfS(/[?&]perf/.test(location.search));
document.querySelectorAll('[data-q]').forEach(b => {
  b.classList.toggle('on', b.dataset.q === cfg.q);
  b.onclick = () => {
    if (b.dataset.q === cfg.q) return;
    cfg.q = b.dataset.q;
    delete cfg.qa;
    saveCfg();
    save();
    location.reload();
  };
});
document.querySelectorAll('[data-h]').forEach(b => {
  const on = () => document.querySelectorAll('[data-h]').forEach(e => e.classList.toggle('on', e.dataset.h === cfg.h));
  on();
  b.onclick = async () => {
    if (b.dataset.h === cfg.h) return;
    const h = (cfg.h = b.dataset.h);
    saveCfg();
    on();
    sfx('page');
    await stream.bring(h); // 模型與貼圖到了才換，不會閃一下粗糙的
    if (cfg.h !== h) return;
    A.buildHero(h);
    greet = 3.2;
  };
});
const fade = async f => {
  busy = true;
  $('#fade').classList.add('on');
  await wait(600);
  await f();
  await wait(250);
  $('#fade').classList.remove('on');
  busy = false;
};
const wait = ms => new Promise(r => setTimeout(r, ms));
const FE = F('ferry'),
  NO = F('north'),
  EAST = x => x > -119;
/** 傳送：在淡出的黑畫面裡等那一區的資料；一直抓不到就讓玩家決定 */
async function warp(x, z, face) {
  for (let skip = false; ;) {
    let ok = skip;
    await fade(async () => {
      const t = setTimeout(() => $('#fade').classList.add('wait'), 700);
      ok ||= await stream.area(x, z);
      clearTimeout(t);
      $('#fade').classList.remove('wait');
      if (!ok) return;
      P.pos.set(x, W.ground(x, z), z);
      P.vel.set(0, 0, 0);
      P.on = true;
      if (face != null) {
        P.yaw = face;
        yaw = face;
      }
      ferryPos(EAST(x));
      W.updateSets(P.pos, V3(Math.sin(yaw), 0, Math.cos(yaw)));
    });
    if (ok) return;
    busy = true;
    const c = await dialog([{who: '', t: '那一帶的圖還沒有全部送到，可能是網路不穩。'}], ['再試一次', '先過去看看', '留在這裡']);
    busy = false;
    if (c === 2) return;
    if (c) skip = true;
    else stream.info.retry();
  }
}
// ---- 任務
const quest = () => QUESTS[G.q];
const species = () => SPIRITS.filter(s => s.id !== 'wulixue' && G.rec[s.id]).length;
let lock = null;
const live = () => {
  const ok = c => !c.gone && c.st !== 'away' && !c.s.lat && !c.s.old && !G.rec[c.s.id];
  if (!lock || !ok(lock))
    lock = A.spirits
      .filter(ok)
      .sort((a, b) => Math.hypot(a.pos.x - P.pos.x, a.pos.z - P.pos.z) - Math.hypot(b.pos.x - P.pos.x, b.pos.z - P.pos.z))[0];
  return lock ? [[lock.pos.x, lock.pos.z]] : [FE(-14, -50)];
};
// 指定的那一座還沒讀，就先少算一座
const steles = q => Math.min(G.st.length, q.need - (q.must && !G.st.includes(q.must) ? 1 : 0));
function target() {
  const q = quest();
  if (!q) return null;
  let t = q.to;
  if (typeof t === 'string') {
    if (NPCS[t]) {
      const o = A.npcs.find(n => n.id === t).o.position;
      return [o.x, o.z];
    }
    if (t === 'stele' || t === 'nearest') {
      // 指定要讀的那一座留到最後才指路，其他的先找最近的
      const left =
          G.st.length < q.need - 1 ? STELES.filter(s => s.id !== q.must) : STELES.filter(s => !q.must || G.st.includes(q.must) || s.id === q.must),
        L = t === 'stele' ? left.filter(s => !G.st.includes(s.id)).map(s => [s.x, s.z]) : live();
      return L.sort((a, b) => Math.hypot(a[0] - P.pos.x, a[1] - P.pos.z) - Math.hypot(b[0] - P.pos.x, b[1] - P.pos.z))[0];
    }
  }
  return t;
}
function qUI() {
  const q = quest(),
    b = $('#quest');
  b.hidden = !q;
  if (!q) return;
  b.children[0].textContent = q.n;
  let c = '';
  if (q.count === 'steles') c = `（${steles(q)}／${q.need}）`;
  if (q.count === 'species') c = `（${Math.min(species(), q.need)}／${q.need}）`;
  if (q.count === 'dragon') c = `（${G.dr}／${q.need}）`;
  b.children[1].textContent = q.d + c;
}
function next() {
  G.q++;
  sfx('quest');
  qUI();
  save();
  const q = quest();
  if (q?.tale && G.tales?.[q.tale]?.done) return next();
  if (q)
    setTimeout(() => {
      toast(q.n, q.d);
      setTimeout(check, 300);
    }, 900);
}
function check() {
  const q = quest();
  if (!q || (busy && q.id !== 'q4')) return q && setTimeout(check, 500);
  qUI();
  if (q.count === 'dragon' && G.dr >= 3 && !cine) return next();
  if (q.spirit && G.rec[q.spirit]) return next();
  if (q.tale && G.tales?.[q.tale]?.done) return next();
  if (q.any && q.any.some(i => G.rec[i])) return next();
  if (q.count === 'steles' && steles(q) >= q.need) return next();
  if (q.count === 'species' && species() >= q.need) return next();
}
async function talkTo(n) {
  if (busy) return;
  busy = true;
  n.talk = 1;
  tkN = n;
  tkS = 0;
  const id = n.id,
    q = quest();
  let used = false;
  setSketchOff();
  if (id === 'guide' && !G.tips.includes('naw')) {
    G.tips.push('naw');
    await dialog([{who: '', t: '娜烏是我們寫的人物，設定是秀朗社的人。秀朗社真的存在，後代今天還在。她說的這幾句話，還沒有請他們看過。'}]);
  }
  const say = (l, o) =>
    dialog(
      l.map(t => (typeof t === 'string' ? {who: n.d.n, t} : t)),
      o
    );
  try {
    const ta = TALES.find(t => t.by === id && !G.tales?.[t.id]?.done && !(QUESTS.findIndex(q => q.tale === t.id) > G.q));
    if (q && q.tale && q.to === id && ta?.id === q.tale) {
      used = true;
      await hear(ta, say);
      check();
    } else if (q && q.to === id && SCENES[q.id] && !(q.id === 'q9')) {
      used = true;
      await say(SCENES[q.id]);
      if (q.id === 'q2') {
        G.bait += 5;
        bUI();
        sfx('pick');
      }
      if (q.id === 'q10') {
        await fade(() => {
          G.t = 5.15;
          W.setTime(5.15, cam, P.pos);
        });
      }
      next();
      if (q.id === 'q0') {
        tip('crouch');
        tip('sketch');
        $('#bS').classList.add('pulse');
      }
      if (q.id === 'q2') tip('bait');
    }
    if (id === 'ferryman') {
      const south = EAST(P.pos.x);
      if (!used || G.q >= 3) {
        const c = await say(['要過溪嗎？'], [south ? '載我到木柵那頭' : '載我回渡船頭', '先不用']);
        if (c === 0) {
          await ferry(south);
          used = true;
        } else if (!used) {
          used = true;
          await say([CHAT.ferryman[(G.ci = (G.ci || 0) + 1) % CHAT.ferryman.length]]);
        }
      }
    } else if (!used && ta) {
      const c = await say([ta.ask || '有一段舊事，你要不要照我說的畫下來？'], ['我來畫', '改天再畫']);
      if (c === 0) await hear(ta, say);
    } else if (!used) {
      const L = CHAT[id];
      await say([L[(G.ci = (G.ci || 0) + 1) % L.length]]);
    }
  } finally {
    n.talk = 0;
    tkN = null;
    busy = false;
    cv.focus();
  }
}
// 聽人口述，照著說的畫
async function hear(t, say) {
  if (!G.tips.includes('fic')) {
    // 第一次聽口述之前，先說清楚哪些是我們寫的
    G.tips.push('fic');
    await dialog([{who: '', t: '接下來的人物和對話，是我們照著史料寫的，不是哪一位真人說過的話。' + (DRAFT ? '這一段還沒有請族人看過。' : '')}]);
  }
  const miss = await runTale(t, {say, sfx});
  (G.tales ||= {})[t.id] = {done: 1, miss};
  save();
  toast('聽來的圖　' + t.n, '收進圖卷「聽來的」，提筆時在原地看得最清楚', 4600);
  sfx('star');
}
const setSketchOff = () => {
  if (sketch) setSketch(false);
};
async function ferry(s) {
  const b = W.spots.boat;
  await fade(() => {});
  busy = true;
  $('#hud').classList.add('ride');
  const A0 = V3(-112.6, 0.04, -71.5),
    B0 = V3(-125.6, 0.04, -74.5),
    a = s ? A0 : B0,
    e = s ? B0 : A0;
  const T0 = performance.now();
  ride = {b, a, e, t: 0};
  toast('景美溪', '舊名霧里薛溪', 4200);
  while (ride.t < 1 && performance.now() - T0 < 15000) await wait(60);
  await fade(() => {
    ride = null;
    $('#hud').classList.remove('ride');
    const [x, z] = s ? NO(-34, -114) : FE(-14, -57);
    P.pos.set(x, W.ground(x, z), z);
    P.yaw = yaw = s ? -PI / 2 : PI / 2;
    const br = FE(-10.6, -69, 0.25);
    b.position.set(br[0], 0.04, br[1]);
    b.rotation.y = br[2];
    b.updateMatrix();
    ferryPos(!s);
  });
}
let pole_ = null;
// 渡伯站在船尾，撐篙往後推
function poleman(t) {
  const n = A.npcs.find(n => n.id === 'ferryman'),
    b = ride.b,
    r = b.rotation.y,
    sx = Math.sin(r),
    cz = Math.cos(r),
    q = b.position,
    k = (t * 0.42) % 1,
    s = k < 0.7 ? sm(0, 0.7, k) : 1 - sm(0.7, 1, k);
  if (!pole_) {
    const g = new T.CylinderGeometry(0.022, 0.028, 4.2, 6),
      c = new Float32Array(g.attributes.position.count * 3);
    for (let i = 0; i < c.length; i += 3) c.set([0.55, 0.5, 0.26], i);
    g.setAttribute('color', new T.BufferAttribute(c, 3));
    pole_ = new T.Mesh(g, mats.char);
    pole_.castShadow = true;
    scene.add(pole_);
  }
  pole_.visible = true;
  n.o.visible = true;
  n.o.position.set(q.x - sx * 2.3 - cz * 0.26, q.y + 0.74, q.z - cz * 2.3 + sx * 0.26);
  n.o.rotation.y = r;
  const p = n.p,
    S = (o, x, z = 0) => {
      o.rotation.x = x;
      o.rotation.z = z;
    };
  S(p.armR, -1.15 + s * 0.55, -0.25);
  S(p.foreR, -0.75 + s * 0.35);
  S(p.armL, -0.95 + s * 0.6, -0.3);
  S(p.foreL, -0.85 + s * 0.3, -0.35);
  S(p.torso, 0.1 + s * 0.22);
  S(p.head, -0.05);
  n.o.updateMatrixWorld(true);
  const u = n.o.userData,
    hv = p.foreR.localToWorld(V3(u.hand[0] - u.fore[0], u.hand[1] - u.fore[1], u.hand[2] - u.fore[2])),
    qa = 0.1 + s * 0.5,
    dv = V3(-sx * Math.sin(qa) - cz * 0.46, -Math.cos(qa), -cz * Math.sin(qa) + sx * 0.46).normalize();
  pole_.position.copy(hv).addScaledVector(dv, 0.95);
  pole_.quaternion.setFromUnitVectors(v1.set(0, -1, 0), dv);
}
let ride = null;
function ferryPos(south) {
  const n = A.npcs.find(n => n.id === 'ferryman'),
    [x, z] = south ? [NPCS.ferryman.x, NPCS.ferryman.z] : NO(-29.5, -116);
  n.o.position.set(x, W.ground(x, z), z);
  n.y0 = south ? PI / 2 : -PI / 2;
}
const ferryNear = () => {
  const n = A.npcs.find(n => n.id === 'ferryman'),
    s = EAST(n.o.position.x),
    ps = EAST(P.pos.x);
  if (s !== ps && n.o.position.distanceTo(P.pos) > 25) ferryPos(ps);
};
async function rest() {
  busy = true;
  if (quest()?.id === 'q11') {
    await dialog([{who: '', t: '天色停在將亮未亮的時候。該往猴山山頂走了。'}]);
    busy = false;
    return;
  }
  const c = await dialog([{who: '', t: '火堆還溫著。要歇到什麼時候？'}], ['清晨', '午後', '黃昏', '入夜', '不歇了']);
  busy = false;
  if (c === 4) return;
  await fade(() => {
    G.t = [5.9, 13, 17.7, 20.2][c];
    for (const s of A.spirits) {
      s.st = 'idle';
      s.al = 0;
      s.pos.copy(s.home);
      s.y = 0;
    }
  });
  save();
  toast(['清晨', '午後', '黃昏', '入夜'][c]);
}
/** 長的碑文照句子拆成幾段，一段大約六十字，直拿手機時才不會蓋掉大半個畫面 */
const pages = (t, n = 62) =>
  t.match(/[^。]+。?」?/g).reduce((L, s) => {
    const k = L.length - 1;
    if (k >= 0 && L[k].length + s.length <= n) L[k] += s;
    else L.push(s);
    return L;
  }, []);
async function readStele(s) {
  busy = true;
  const n = !G.st.includes(s.id);
  if (n) {
    G.st.push(s.id);
    sfx('star');
  } else sfx('page');
  await dialog(pages(s.t).map(t => ({who: s.n, t})));
  if (n) toast(s.n, `地名碑 ${G.st.length}／${STELES.length}　${s.tag}`);
  busy = false;
  save();
  check();
}
async function meadow() {
  busy = true;
  if (quest()?.id === 'q12') {
    const h = heard(G);
    await dialog(h.length ? [SCENES.end[0], ...HEARD(h), ...SCENES.end.slice(3)] : SCENES.end);
    G.done = true;
    next();
    $('#quest').hidden = true;
  } else
    await dialog([
      {who: '無名石', t: G.done ? '石頭上你刻的字還很淺：「此地有溪、有草、有人」。' : '一塊沒有刻字的石頭。四周是漲水時會淹沒的河灘，草長得很好。'}
    ]);
  busy = false;
  save();
}
// ---- 互動
let act = null;
function findUse() {
  act = null;
  let b = 3.1;
  const p = P.pos,
    t = (x, z, r, n, f, y) => {
      const d = Math.hypot(x - p.x, z - p.z);
      if (d < r && d < b && (y == null || Math.abs(y - p.y) < 3)) {
        b = d;
        act = {n, f};
      }
    };
  for (const n of A.npcs) if (n.id) t(n.o.position.x, n.o.position.z, 3.1, '和' + n.d.n + '說話', () => talkTo(n));
  for (const s of STELES) t(s.x, s.z, 2.6, (G.st.includes(s.id) ? '重讀' : '讀') + '地名碑', () => readStele(s));
  t(MEADOW.x, MEADOW.z, 2.6, quest()?.id === 'q12' ? '描下這片空地' : '看看石頭', meadow);
  for (const c of W.spots.camps) t(c[0], c[2], 2.4, '在火堆旁歇腳', rest);
  const u = $('#use');
  if (act && free() && !sketch) {
    if (u.dataset.n !== act.n) {
      u.dataset.n = act.n;
      u.replaceChildren();
      if (!touch) u.append(el('b', '', 'E'));
      u.append(act.n);
    }
    u.hidden = false;
  } else u.hidden = true;
}
function use() {
  if (act && free() && P.on && performance.now() - endT > 420) {
    sfx('ui');
    act.f();
  }
}
const bUI = () => ($('#bB em').textContent = G.bait);
function throwBait() {
  if (!G.bait) {
    toast('野果用完了', '路邊的刺波叢，發亮的就能摘');
    return;
  }
  G.bait--;
  bUI();
  sfx('throw');
  const o = new T.Mesh(baitG, baitM);
  o.castShadow = true;
  const f = V3(Math.sin(yaw), 0, Math.cos(yaw));
  o.position.copy(P.pos).addScaledVector(f, 0.5);
  o.position.y += 1.35;
  scene.add(o);
  const k = sketch ? 1 : 0.9;
  baits.push({o, v: f.multiplyScalar(8.5 * k).add(V3(0, 4.4 + clamp(-pitch, -0.2, 0.6) * 7, 0)), on: false, fly: true, t: 40});
}
function tip(k, force) {
  if (G.tips.includes(k) && !force) return;
  G.tips.push(k);
  toast('', TIPS[k][touch ? 0 : 1], 5200);
}
// ---- 描繪
let ink = 0,
  tgt = null,
  pushT = 0,
  snapTo = null;
const v1 = V3(),
  v2 = V3();
function sketching(dt) {
  if (snapTo) {
    v2.copy(A.center(snapTo.c)).sub(cam.position);
    const k = 1 - Math.exp(-13 * dt);
    yaw += angd(yaw, Math.atan2(v2.x, v2.z)) * k;
    pitch = lerp(pitch, clamp(-Math.atan2(v2.y, Math.hypot(v2.x, v2.z)), -0.7, 1), k);
    if ((snapTo.t -= dt) < 0) snapTo = null;
  }
  const L = A.dragon.on && A.dragon.seen ? [A.dragon, ...A.spirits] : A.spirits;
  let best = null,
    bs = 1;
  const R = Math.min(innerWidth, innerHeight) * 0.27;
  for (const c of L) {
    const dr = c.dragon,
      mx = dr ? 120 : 15.5;
    if (!dr && (c.gone || c.st === 'away' || c.d > mx || c.st === 'hide' || c.cool > 0)) continue;
    v1.copy(A.center(c));
    const d = v1.distanceTo(cam.position);
    if (d > mx + 6) continue;
    v2.copy(v1).project(cam);
    if (v2.z > 1) continue;
    const s = (Math.hypot((v2.x * innerWidth) / 2, (v2.y * innerHeight) / 2) / R) * (c === tgt ? 0.55 : 1);
    if (s < bs) {
      let ok = true;
      for (let i = 1; i < 7; i++) {
        const t = i / 7,
          x = lerp(cam.position.x, v1.x, t),
          y = lerp(cam.position.y, v1.y, t),
          z = lerp(cam.position.z, v1.z, t);
        if (H(x, z) > y + 0.1) {
          ok = false;
          break;
        }
      }
      if (ok) {
        bs = s;
        best = c;
        best.sd = d;
      }
    }
  }
  if (best !== tgt) {
    if (best && ink < 0.1) sfx('ui');
    if (tgt && !best && ink > 0.05);
    else ink = best && tgt ? ink * 0.3 : ink;
    if (best) tgt = best;
    else if (ink <= 0) tgt = null;
  }
  const p = $('#retp');
  if (best) {
    const k = (best.dragon ? 3.0 : lerp(1.35, 3.9, clamp((best.d - 3.5) / 12)) * (best.s.old && !best.tame ? 1.1 : 1)) / (1 + 0.06 * oldN());
    if (!best.dragon && best.st !== 'eat' && best.st !== 'sleep') best.al = Math.min(1, best.al + dt * 0.05);
    const o = ink,
      us = A.unseen(best),
      bh = us && A.behind(best);
    if (ink < 0.02 || best !== tgt) best.sn = us;
    best.sn = best.sn && us;
    best.bh = bh;
    if (bs < (best === tgt ? 0.42 : 0.75) || best.dragon)
      ink += (dt / k) * (best.st === 'flee' || best.st === 'charge' ? 0.6 : best.st === 'daze' ? 1.7 : bh ? 1.5 : us ? 1.2 : 1);
    $('#ret').classList.toggle('bk', bh);
    if (Math.floor(ink * 9) !== Math.floor(o * 9)) sfx('brush');
    // 輕微磁吸，手機較易瞄準
    v2.copy(A.center(best)).sub(cam.position);
    const ty = Math.atan2(v2.x, v2.z);
    yaw += clamp(angd(yaw, ty + (camOff || 0)), -0.5, 0.5) * dt * (touch ? 1.7 : 0.8) * (joy || look ? 0.55 : 1);
    p.textContent = best.dragon
      ? `大溪之靈（${G.dr}／3）`
      : `${best.s.old && !best.tame ? `${best.s.n}（${3 - best.hp}／3）` : G.rec[best.s.id] ? best.s.n : best.s.lat ? '山裡的動物' : '未知的物靈'}　${{eat: '進食中', sleep: '睡著了', watch: '警覺', flee: '逃跑中', charge: '衝撞', daze: '撞暈了'}[best.st] || '自在'}　${best.d.toFixed(0)} 公尺${bh ? '　從背後，下筆更快' : us ? '　還沒發現你' : ''}`;
    if (ink >= 1) {
      ink = 0;
      done(best);
    }
  } else {
    ink = Math.max(0, ink - dt * 0.7);
    p.textContent = '把物靈留在墨圈裡';
  }
  $('#ink').style.strokeDashoffset = 541 * (1 - ink);
}
let camOff = 0;
// 提筆時讓擋在中間的芒草淡掉
function seeThrough(dt) {
  const w = U.uSeeK;
  w.value = lerp(w.value, sketch ? 1 : 0, 1 - Math.exp(-7 * dt));
  if (!sketch) return;
  if (tgt?.pos) v1.copy(A.center(tgt)).sub(cam.position);
  else cam.getWorldDirection(v1).multiplyScalar(9);
  const l = v1.length();
  v1.divideScalar(l || 1);
  const u = U.uSee.value,
    k = 1 - Math.exp(-14 * dt);
  u.x = lerp(u.x, v1.x, k);
  u.y = lerp(u.y, v1.y, k);
  u.z = lerp(u.z, v1.z, k);
  u.w = lerp(u.w, l, k);
}
// 天氣：玩一陣子會下一場春雨。山頂黎明與過場時不下
let wT = 330 + Math.random() * 150,
  wR = 0;
function weather(dt) {
  const E = W.env_;
  if (playing && !paused && (wT -= dt) < 0) {
    wR = wR ? 0 : 1;
    wT = wR ? 85 + Math.random() * 50 : 360 + Math.random() * 240;
    if (wR && !['q11', 'q12'].includes(quest()?.id) && !busy) toast('春雨', '雨聲蓋過腳步聲，物靈比較不會發現你', 3800);
  }
  const g = wR && !cine && !['q11', 'q12'].includes(quest()?.id) ? 1 : 0;
  E.rain += Math.sign(g - E.rain) * Math.min(Math.abs(g - E.rain), dt / 9);
}
const oldN = () => Object.keys(G.old).length;
// 走近老靈時提醒一次，並記到地圖上
function elders() {
  for (const c of A.spirits)
    if (c.s.old && !c.gone && c.d < 30) {
      if (G.old[c.s.id]) c.tame = true;
      else if (!(c.told > performance.now())) {
        c.told = performance.now() + 150000;
        G.os[c.s.id] = 1;
        save();
        sfx('elder');
        toast(c.s.n, '活了很久的老靈，會主動衝過來。翻滾閃開，再下筆三次', 4600);
      }
    }
}
function done(c) {
  sfx('ink');
  pushT = 0.35;
  c.cool = 14;
  if (c.dragon) {
    if (G.dr >= 3) return;
    G.dr++;
    sfx('dragon');
    burst(c.pos, 40, [0.5, 0.8, 1], 14);
    qUI();
    save();
    c.seen = false;
    if (G.dr >= 3) finale();
    else {
      toast('第' + ['', '一', '二'][G.dr] + '筆', '牠沒入雲霧，等牠再繞回來');
      setTimeout(() => (c.seen = true), 3600);
    }
    return;
  }
  if (c.s.old && !c.tame) {
    c.hp--;
    burst(A.center(c), 22, [1, 0.75, 0.35], 5);
    if (c.hp > 0) {
      c.cool = 1.2;
      c.al = 1;
      c.rg = 0;
      c.st = 'wind';
      c.t = 1.25;
      c.dz = 0;
      if (c.bait) {
        c.bait.eat = false;
        c.bait = null;
      }
      tgt = null;
      sfx('elder');
      toast(`${c.s.n}　${3 - c.hp}／3`, '牠抬起頭，盯住你了。準備閃開', 1900);
      setTimeout(() => {
        if (sketch) setSketch(false);
      }, 260);
      return;
    }
    c.tame = true;
    G.old[c.s.id] = 1;
    c.st = 'idle';
    c.t = 3;
    c.al = 0;
    setTimeout(() => {
      toast(c.s.n + '　入卷', `老靈 ${oldN()}／${ELDERS.length}。往後下筆更快了`, 4200);
      sfx('quest');
    }, 3000);
  }
  const s = c.s,
    first = !G.rec[s.id],
    r = G.rec[s.id] || (G.rec[s.id] = {n: 0});
  const close = c.d <= 6,
    ps = c.st === 'eat' || c.st === 'sleep',
    was = pageOK(r);
  r.n++;
  r.close = r.close || close;
  r.pose = r.pose || ps;
  const sneak = c.sn && c.bh;
  const st = Math.min(3, 1 + (close ? 1 : 0) + (ps || c.st === 'idle' || c.st === 'walk' ? 1 : 0) + (sneak ? 1 : 0));
  const best = Math.max(r.b || 0, st);
  r.b = best;
  burst(A.center(c), 16, [1, 0.85, 0.5], 3);
  card(
    s.id,
    s.n,
    st,
    first
      ? s.lat
        ? `${s.k}，真實鳥獸。收入圖卷「鳥獸」`
        : `${s.k}。收入圖卷第 ${species()} 頁`
      : [close ? '近距離' : '', ps ? (c.st === 'eat' ? '進食的樣子' : '睡著的樣子') : '', sneak ? '從背後悄悄畫下' : '', `累計 ${r.n} 次`]
          .filter(Boolean)
          .join('，')
  );
  if (first && s.ability) {
    grant();
    setTimeout(() => {
      toast(s.ability.split('：')[0], s.ability.split('：')[1] + (s.id === 'zhangwu' ? '。' + TIPS.glide[touch ? 0 : 1] : ''), 5600);
      sfx('star');
    }, 2600);
  } else if (!s.lat && !was && pageOK(r))
    setTimeout(() => {
      toast(s.n + '　成頁', '這一頁的觀察完成了');
      sfx('star');
    }, 2400);
  save();
  setTimeout(check, first && s.ability ? 6200 : 2800);
  tgt = null;
  setTimeout(() => {
    if (sketch) setSketch(false);
  }, 650);
  if (!G.full && fullDone(G)) {
    G.full = true;
    setTimeout(() => {
      toast('全卷完成', `十頁物靈，${STELES.length} 處地名。這座河谷，你都記得了`, 7000);
      sfx('quest');
    }, 5200);
  }
}
const grant = () => {
  P.ab.water = !!G.rec.suodu;
  P.ab.glide = !!G.rec.zhangwu;
  P.ab.dash = !!G.rec.jingqiang;
};
async function finale() {
  busy = true;
  $('#hud').classList.add('off');
  await wait(1100);
  setSketchOff();
  A.dragon.calm = 1;
  cine = {t: 0};
  await wait(5200);
  $('#dlg').classList.add('sc');
  await dialog(SCENES.dragon);
  $('#dlg').classList.remove('sc');
  $('#hud').classList.remove('off');
  G.rec.wulixue = {n: 3, b: 3, close: true, pose: true};
  cine = null;
  A.dragon.on = false;
  A.dragon.g.visible = false;
  busy = false;
  save();
  next();
}
let cine = null;
const SM = site('summit');
// ---- 警覺標記
const mk = [...Array(8)].map(() => {
  const i = el('i');
  i.innerHTML =
    '<svg viewBox="0 0 28 36"><defs><clipPath id="x"></clipPath></defs><path d="M14 2C17 11 25 16 25 24a11 11 0 0 1-22 0C3 16 11 11 14 2Z" fill="#f3ead6d0" stroke="#26221d" stroke-width="2"/><path class="f" d="M14 2C17 11 25 16 25 24a11 11 0 0 1-22 0C3 16 11 11 14 2Z" fill="#26221d"/></svg>';
  i.hidden = true;
  $('#marks').append(i);
  return i;
});
function marks() {
  let k = 0;
  if (free() || sketch)
    for (const c of A.spirits) {
      if (k >= 8) break;
      if (c.gone || !c.o.visible || c.d > 34 || (c.al < 0.08 && c.st !== 'sleep' && c.st !== 'eat')) continue;
      v1.copy(A.center(c));
      v1.y += A.topOf(c) * 0.5 + 0.22;
      v1.project(cam);
      if (v1.z > 1 || Math.abs(v1.x) > 1) continue;
      const m = mk[k++];
      m.hidden = false;
      m.style.transform = `translate(${((v1.x * 0.5 + 0.5) * innerWidth).toFixed(1)}px,${((0.5 - v1.y * 0.5) * innerHeight).toFixed(1)}px)`;
      const f = m.querySelector('.f'),
        h = c.st === 'flee' || c.st === 'charge' || c.st === 'wind' || c.st === 'hide' ? 1 : c.al;
      f.style.clipPath = `inset(${(1 - h) * 100}% 0 0 0)`;
      f.setAttribute('fill', h >= 1 ? '#a8372a' : '#26221d');
      m.style.opacity = c.st === 'sleep' ? 0.55 : 1;
    }
  for (; k < 8; k++) mk[k].hidden = true;
}
const ev = {
  spot(c) {
    sfx('alert');
    if (c.s.id === 'zixiao') sfx('thrush', clamp(1.2 - c.d / 26));
    if (c.s.flee === 'charge' && c.d < 13 && !G.tips.includes('roll')) tip('roll', true);
    if (c.st !== 'x' && !G.tips.includes('crouch2') && c.d < 14) {
      G.tips.push('crouch2');
      tip('crouch', true);
    }
  },
  watch() {
    sfx('watch');
  },
  eat(c) {
    sfx('pick');
  },
  dodge(c) {
    slow = 0.42;
    camKick = 0.12;
    sfx('dodge');
    burst(A.center(c), 12, [1, 0.95, 0.7], 4);
    toast('閃過了', `${c.s.n}撞空，會暈一會兒，趁現在提筆`, 2400);
  },
  hit(c) {
    if (P.stun > 0) return;
    P.stun = 1.1;
    P.vel.set(Math.sin(c.yaw) * 8, 5.5, Math.cos(c.yaw) * 8);
    P.on = false;
    P.glide = false;
    sfx('hit');
    setSketchOff();
    camKick = 0.5;
    toast('被撞倒了', `${c.s.n}蓄力時會抖動，衝過來那一刻翻滾就能閃開`, 2600);
  }
};
// ---- 羅盤
const cdir = [
    ['南', 0],
    ['東', PI / 2],
    ['北', PI],
    ['西', -PI / 2]
  ].map(([n, a]) => {
    const s = el('span', '', n);
    $('#comp').append(s);
    return [s, a];
  }),
  cq = el('span', 'q');
$('#comp').append(cq);
const HOUR = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
let compW = 0,
  clockS = '';
addEventListener('resize', () => (compW = 0));
// 只有變了才寫進頁面：每幀去量寬度、改樣式，會讓瀏覽器重排
function compass() {
  const w = (compW ||= $('#comp').clientWidth);
  const f = (e, a, lim) => {
    const d = angd(a, yaw),
      x = !lim && Math.abs(d) > 1.15 ? null : Math.round(w + clamp(d / 1.15, -0.8, 0.8) * w) / 2;
    if (x === e._x) return;
    if (x == null || e._x == null) e.style.opacity = x == null ? 0 : 1;
    if (x != null) e.style.left = x + 'px';
    e._x = x;
  };
  for (const [e, a] of cdir) f(e, a);
  const t = target();
  if (t) {
    if (cq.hidden) cq.hidden = false;
    f(cq, Math.atan2(t[0] - P.pos.x, t[1] - P.pos.z), 1);
  } else if (!cq.hidden) cq.hidden = true;
  const n = HOUR[Math.floor(((G.t + 1) % 24) / 2)];
  const td = t ? Math.hypot(t[0] - P.pos.x, t[1] - P.pos.z) : 0;
  const s = (t ? `${td.toFixed(0)} 公尺　` : '') + n + '時';
  if (s !== clockS) $('#clock').textContent = clockS = s;
}
// ---- 鏡頭
let tkN = null,
  tkS = 0,
  tkH = 0,
  tkK = 0;
const tkP = V3(),
  tkA = V3(),
  eye = V3(),
  aim = V3(),
  ct = V3();
let fov = 58,
  shS = 0,
  occS = 0;
function camera(dt) {
  dist = lerp(dist, distT, 1 - Math.exp(-8 * dt));
  shS = lerp(shS, sketch ? 1 : 0, 1 - Math.exp(-9 * dt));
  camKick *= Math.exp(-5 * dt);
  pushT = Math.max(0, pushT - dt);
  if (cine) {
    cine.t += dt;
    const a = cine.t * 0.16 + 1;
    v1.set(SM[0] + Math.cos(a) * 34, SM[2] + 20 + Math.sin(cine.t * 0.2) * 3, SM[1] + Math.sin(a) * 34);
    cam.position.lerp(v1, 1 - Math.exp(-1.6 * dt));
    aim.lerp(v2.set(SM[0], SM[2] + 18, SM[1]), 1 - Math.exp(-3 * dt));
    cam.lookAt(aim);
    return;
  }
  const tl = talesView();
  if (tl) {
    const k = 1 - Math.exp(-2.4 * dt),
      up = innerWidth < innerHeight,
      // 直拿手機時左右比較窄：把鏡頭放寬，並讓畫的東西落在上半部，下面留給對話
      f = up ? Math.min(78, (Math.atan(Math.tan((tl.fov * PI) / 360) / cam.aspect) * 360) / PI) : tl.fov;
    cam.position.lerp(tl.pos, k);
    aim.lerp(up ? v1.copy(tl.tall).setY(tl.tall.y - tl.tall.distanceTo(tl.pos) * 0.17) : tl.aim, k);
    cam.lookAt(aim);
    if (Math.abs(f - fov) > 0.05) {
      fov = lerp(fov, f, k);
      cam.fov = fov;
      cam.updateProjectionMatrix();
    }
    tkK = 0;
    A.hero.visible = true;
    return;
  }
  if (ride) {
    const q = ride.b.position,
      k = sm(0, 1, ride.t),
      up = innerWidth < innerHeight,
      R = up ? 9.6 : 7.6,
      a = lerp(0.55, -0.42, k);
    cam.position.set(q.x + Math.sin(a) * R, q.y + lerp(1.7, 2.5, k), q.z + Math.cos(a) * R);
    const g = Math.max(H(cam.position.x, cam.position.z), W.water(cam.position.x, cam.position.z)) + 0.5;
    if (cam.position.y < g) cam.position.y = g;
    const F = up ? 52 : 42;
    if (Math.abs(F - fov) > 0.05) {
      fov = F;
      cam.fov = fov;
      cam.updateProjectionMatrix();
    }
    aim.set(q.x + Math.sin(ride.b.rotation.y) * 0.4, q.y + 1.25, q.z);
    cam.lookAt(aim);
    A.hero.visible = true;
    eye.copy(q);
    return;
  }
  if (photo) {
    const q = P.pos,
      up = innerWidth < innerHeight,
      c_ = Math.cos(pitch),
      fx = Math.sin(yaw) * c_,
      fy = -Math.sin(pitch),
      fz = Math.cos(yaw) * c_,
      ty = q.y + lerp(1.16, 0.98, clamp((dist - 1.6) / 2)),
      D = dist * (up ? 1.45 : 1);
    let d = D;
    for (let k = 0.7; k <= D; k += 0.3) {
      const x = q.x - fx * k,
        y = ty - fy * k,
        z = q.z - fz * k;
      if (y < Math.max(H(x, z), W.water(x, z)) + 0.16 || W.blocked(x, y, z)) {
        d = Math.max(0.9, k - 0.3);
        break;
      }
    }
    camera.d = lerp(camera.d || d, d, 1 - Math.exp(-10 * dt));
    cam.position.set(q.x - fx * camera.d, ty - fy * camera.d, q.z - fz * camera.d);
    aim.set(q.x, ty, q.z);
    cam.lookAt(aim);
    if (Math.abs(fov - 40) > 0.05) {
      fov = 40;
      cam.fov = fov;
      cam.updateProjectionMatrix();
    }
    eye.copy(q);
    A.hero.visible = true;
    P.showLook = clamp(angd(P.yaw, yaw + PI), -0.85, 0.85);
    if (performance.now() - phT > 2800) $('#ph').classList.add('dim');
    return;
  }
  const p = P.pos;
  const sp = clamp(P.sp / 12);
  const D = lerp(dist * (P.glide ? 1.35 : 1) * (1 + sp * 0.12), innerWidth < innerHeight ? 0.62 : 2.35, shS) * lerp(1, 0.72, clamp(-pitch * 1.4)),
    hh = lerp(lerp(1.85, 1.45, P.crouch), 1.78 - P.crouch * 0.35, shS) + clamp(-pitch) * 0.55;
  ct.set(p.x, p.y + hh, p.z);
  if (eye.lengthSq() === 0 || eye.distanceTo(ct) > 12) eye.copy(ct);
  eye.x = ct.x;
  eye.z = ct.z;
  eye.y = lerp(eye.y, ct.y, 1 - Math.exp(-14 * dt));
  const cp = Math.cos(pitch),
    f = V3(Math.sin(yaw) * cp, -Math.sin(pitch), Math.cos(yaw) * cp),
    r = V3(-Math.cos(yaw), 0, Math.sin(yaw));
  let occ = 0;
  for (const c of A.spirits)
    if (!c.gone && c.d < 8 && c.st !== 'away' && Math.abs(angd(yaw, Math.atan2(c.pos.x - P.pos.x, c.pos.z - P.pos.z))) < 0.35) occ = 1;
  occS = lerp(occS, occ, 1 - Math.exp(-4 * dt));
  eye.y += occS * 0.4 * (1 - shS) * 0.12;
  const o = (lerp(0.85, 1.15, shS) + occS * 0.5) * Math.min(1, innerWidth / innerHeight / 1.25) * (P.glide ? 0 : 1);
  let d = D;
  for (let k = 0.6; k <= D; k += 0.35) {
    const x = eye.x - f.x * k + r.x * o,
      y = eye.y - f.y * k,
      z = eye.z - f.z * k + r.z * o;
    const g = Math.max(H(x, z), W.water(x, z));
    if (y < g + 0.28 || W.blocked(x, y, z) || W.roofed(x, y, z)) {
      d = Math.max(0.7, k - 0.35);
      break;
    }
  }
  camera.d = lerp(camera.d || d, d, d < (camera.d || d) ? 0.5 : 1 - Math.exp(-5 * dt));
  cam.position.set(eye.x - f.x * camera.d + r.x * o, eye.y - f.y * camera.d, eye.z - f.z * camera.d + r.z * o);
  const g = Math.max(H(cam.position.x, cam.position.z), W.water(cam.position.x, cam.position.z)) + 0.24;
  if (cam.position.y < g) cam.position.y = g;
  aim.copy(cam.position).addScaledVector(f, 10);
  if (camKick > 0.02) {
    aim.x += Math.sin(U.uTime.value * 50) * camKick * 0.5;
    aim.y += Math.cos(U.uTime.value * 43) * camKick * 0.5;
  }
  talkCam(dt);
  cam.lookAt(aim);
  const F =
    tkK > 0.01
      ? lerp(fov, innerWidth < innerHeight ? 44 : 34, tkK)
      : lerp(innerWidth < innerHeight ? 66 : 56, innerWidth < innerHeight ? 46 : 38, shS) + sp * 5 * (1 - shS) - pushT * 9;
  if (Math.abs(F - fov) > 0.05) {
    fov = lerp(fov, F, 1 - Math.exp(-9 * dt));
    cam.fov = fov;
    cam.updateProjectionMatrix();
  }
  A.hero.visible = camera.d > 0.95 && !(shS > 0.6 && camera.d < 1.5);
}
// 說話時鏡頭繞到人物側前方，被房子擋住就換邊
function talkCam(dt) {
  if (tkN) {
    const o = tkN.o.position,
      a0 = Math.atan2(P.pos.x - o.x, P.pos.z - o.z),
      up = innerWidth < innerHeight,
      R = up ? 2.5 : 2.15,
      // 坐著的人、孩子的臉比較低，從頭的位置量
      hy = tkS ? tkH : (tkH = tkN.p.head.getWorldPosition(v1).y + 0.1);
    if (!tkS) {
      tkS = 1;
      let best = -1;
      for (const s of [0.62, -0.62, 0.25, -0.25, 1.1, -1.1]) {
        let k = 0.5;
        for (; k < R; k += 0.25) {
          const x = o.x + Math.sin(a0 + s) * k,
            z = o.z + Math.cos(a0 + s) * k;
          if (W.blocked(x, hy, z) || H(x, z) > hy - 0.2) break;
        }
        const v = Math.min(k, R) - Math.abs(s) * 0.05;
        if (v > best + 0.15) {
          best = v;
          tkS = s;
        }
      }
      tkP.set(o.x + Math.sin(a0 + tkS) * Math.max(1.2, Math.min(best, R)), hy + 0.06, o.z + Math.cos(a0 + tkS) * Math.max(1.2, Math.min(best, R)));
      const g = Math.max(H(tkP.x, tkP.z), W.water(tkP.x, tkP.z)) + 0.5;
      if (tkP.y < g) tkP.y = g;
    }
    tkA.set(o.x + Math.sin(a0) * 0.12, hy - (up ? 0.3 : 0.2), o.z + Math.cos(a0) * 0.12);
  }
  tkK = tkN ? Math.min(1, tkK + dt * 2.4) : Math.max(0, tkK - dt * 3);
  if (tkK > 0) {
    const k = sm(0, 1, tkK);
    cam.position.lerp(tkP, k);
    aim.lerp(tkA, k);
  }
}
// ---- 主迴圈
// 解析度之外的退讓，每一級包含前一級。括號是 mid 畫質九個地點平均的主畫面頂點（kit/e4_cost.js，完整是 97 萬）
// 一（少 9%）：草少四分之一；人物、動物、房舍、樹提早換成簡單的模型。畫面：遠一點的人臉和屋瓦細節略少，站著不太看得出來
// 二（少 19%，少畫 16 次）：草剩一半；樹再近一點就換；角色的影子隔一幀才畫。畫面：草地看得出變疏，中距離的樹葉片比較大片
// 三（少 28%）：草剩三成；小器物提早消失。畫面：草地稀疏，遠處的水井、菜圃、晾衣竿走近才出現
const EASE = [
  {folk: 1, tree: 1, prop: 1, far: 1, every: 1},
  {folk: 0.8, tree: 0.8, prop: 0.8, far: 1, every: 1},
  {folk: 0.65, tree: 0.6, prop: 0.65, far: 1, every: 2},
  {folk: 0.5, tree: 0.45, prop: 0.5, far: 0.75, every: 2}
];
function easeOff(k) {
  const e = EASE[k];
  grass.ease(Math.min(2, k));
  A.setLodScale(LODK * e.folk);
  W.setReach?.(e.tree);
  W.setPropLod(PROPK * e.prop);
  W.setPropFar(e.far);
  shadow.every = e.every;
}
const tune = () => {
  out.k = baseK * pace.k;
  easeOff(pace.ease);
};
tune(); // 一開始就要照畫質設定換模型的距離，不能等到第一次退讓
let slowT = 0,
  slow = 0,
  last = 0,
  acc = 0,
  setT = 0,
  titleA = 0,
  lastYaw = 9,
  upN = 0,
  greet = 0,
  gk = 0;
const tv = V3();
const gl = rn.getContext(),
  gpu = gpuTimer(gl);
let raf = 0,
  fence = null;
let bad = 0, // 連續幾幀丟例外
  gone = false; // 顯示卡暫時把畫面收走了
function frame(now) {
  requestAnimationFrame(frame);
  if (bad++ === 30) $('#lost').hidden = false; // 這麼久都畫不出來，不會自己好了
  draw(now);
  bad = 0;
}
function draw(now) {
  if (gone || window.__hold || lab.on) return;
  const d = now - raf;
  pace.vsync(d);
  raf = now;
  if (pace.ask) {
    // 量螢幕自己的節拍：這幾次不畫（見 pace.js 的 blank）
    pace.blank(d);
    if (fence) gl.deleteSync(fence.s);
    fence = null;
    last = now;
    return;
  }
  // 在全速該畫下一張的時候，看顯示卡把上一張做完了沒
  if (fence && now - fence.t > pace.full - pace.T * 0.5) {
    // 回呼本身遲到的話，做完了也不能算有餘裕
    pace.fence(now - fence.t < pace.full + pace.T * 0.6 && gl.getSyncParameter(fence.s, gl.SYNC_STATUS) === gl.SIGNALED);
    gl.deleteSync(fence.s);
    fence = null;
  }
  if (!pace.due(now - last)) return;
  const ms = now - last,
    t = performance.now();
  last = now;
  if (paused) {
    // 圖卷、地圖、設定都整個蓋住畫面：貼圖照送，底下不畫。省電，顯示卡也能專心畫肖像
    tickAll(Math.min(ms / 1000, 0.05), ms / 1000, false);
    pace.reset(3);
    return;
  }
  gpu.begin();
  tickAll(Math.min(ms / 1000, 0.05), ms / 1000);
  gpu.end();
  if (!fence) {
    fence = {s: gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0), t: now};
    gl.flush();
  }
  if (pace.frame(ms, performance.now() - t, gpu.read())) tune();
  if (playing && !slowT && pace.m && pace.i >= LADDER.length - 1 && cfg.q !== 'low') {
    slowT = 1;
    toast('', '畫面有點吃力，可以到「設」把畫質調低，進度會保留', 5200);
  }
  perfTick(ms, rn, cfg.q, pace);
}
export function tickAll(dt, raw = dt, draw = true) {
  if (slow > 0) {
    slow -= dt;
    dt *= 0.35;
  }
  const t = (U.uTime.value += dt);
  if (!paused) {
    if (playing && !cine && !busy) G.t = (G.t + dt / 50) % 24;
    else if (!playing) G.t = G.t;
    if (quest()?.id === 'q11' && playing) {
      if (G.t > 6.6 && G.t < 22) G.t = 6.6;
      if (G.t < 4.9 || G.t > 22) G.t = 4.9;
      const up = P.pos.y > SM[2] - 22 && Math.hypot(P.pos.x - SM[0], P.pos.z - SM[1]) < 60;
      if (up && !A.dragon.on) {
        A.dragon.on = true;
        A.dragon.t = 0;
        setTimeout(() => {
          A.dragon.seen = true;
          toast('大溪之靈', '牠沒有名字。提筆，跟著牠');
          sfx('dragon');
        }, 2500);
      }
    }
    let ix = (keys.r || 0) - (keys.l || 0) + inp.x,
      iy = (keys.f || 0) - (keys.b || 0) - inp.y;
    if (!free() || photo) ix = iy = 0;
    if (playing && !ride) {
      const run = inp.run && !inp.crouch && !sketch;
      if (inp.jump && inp.crouch) setCrouch(false);
      if (inp.roll) {
        inp.roll = false;
        if (A.canRoll()) {
          if (sketch) setSketch(false);
          A.startRoll(sfx);
        }
      }
      let n = Math.max(1, Math.ceil(dt / 0.02));
      for (let i = 0; i < n; i++) A.movePlayer(dt / n, -ix, iy, run, inp.jump && i === 0, inp.crouch, yaw, sfx, sketch ? (ink > 0 ? 1 : 0.35) : 0);
      inp.jump = false;
      if (sketch) {
        P.yaw += angd(P.yaw, yaw) * Math.min(1, dt * 10);
        if (P.swim || P.glide) {
          setSketch(false);
          if (P.swim && performance.now() - wetT > 4000) {
            wetT = performance.now();
            toast('', '踩進深水，筆先收起來了', 2400);
          }
        }
      }
    }
    if (ride) {
      ride.t += dt / 7;
      const k = sm(0, 1, ride.t);
      ride.b.position.lerpVectors(ride.a, ride.e, k);
      ride.b.position.y = 0.04 + Math.sin(t * 1.6) * 0.035;
      ride.b.rotation.y = Math.atan2(ride.e.x - ride.a.x, ride.e.z - ride.a.z);
      ride.b.updateMatrix();
      {
        const r = ride.b.rotation.y,
          sx = Math.sin(r),
          cz = Math.cos(r),
          q = ride.b.position;
        P.pos.set(q.x + sx * 1.35, q.y + 0.27, q.z + cz * 1.35);
        P.sp = 0;
        A.hero.position.copy(P.pos);
        A.hero.rotation.y = P.yaw = r;
        A.animHuman(A.hero.userData.parts, 0, 0, {crouch: 0.12});
      }
    }
    A.poling(!!ride);
    A.updateNPC(dt, t);
    if (ride) poleman(t);
    else if (pole_) pole_.visible = false;
    A.updateCritters(dt, t);
    if (playing) A.updateSpirits(dt, t, baits, ev);
    A.updateDragon(dt);
    for (const b of baits) {
      if (b.fly) {
        b.v.y -= 16 * dt;
        b.o.position.addScaledVector(b.v, dt);
        const g = W.ground(b.o.position.x, b.o.position.z);
        if (b.o.position.y < g + 0.13) {
          b.o.position.y = g + 0.13;
          b.fly = false;
          b.on = true;
          sfx('step');
        }
      } else if (b.on && (b.t -= dt) < 0) {
        b.on = false;
        b.o.visible = false;
      }
    }
    for (const p of picks) {
      const d = p.o.position.distanceTo(P.pos);
      p.o.visible = d < 90;
      if (!p.on) {
        if ((p.t -= dt) < 0) p.on = true;
        continue;
      }
      if (d < 1.35 && playing) {
        p.on = false;
        p.t = 240;
        pickN = 0;
        G.bait++;
        bUI();
        sfx('pick');
        burst(p.o.position.clone().add(V3(0, 0.5, 0)), 7, [1, 0.35, 0.25], 2);
      }
    }
    if (--pickN < 0) {
      pickN = 20;
      drawPicks();
    }
  }
  if (playing && !paused) tickLife(dt, P, A.spirits);
  tickSmoke();
  if (playing) tickTales(dt, P, G, sketch);
  weather(dt);
  A.updateBlobs();
  W.setTime(playing ? G.t : 6.75, cam, playing ? P.pos : tv.set(-107, 2, -68));
  if (playing) camera(dt);
  else {
    titleA += dt; // 標題：畫師站在渡船頭，望著對岸的木柵庄
    const hp = A.hero.position,
      hx = -107,
      hz = -67.8,
      up = innerWidth < innerHeight,
      s = Math.sin(titleA * 0.16),
      c = Math.cos(titleA * 0.11);
    hp.set(hx, W.ground(hx, hz), hz);
    greet -= dt;
    gk = lerp(gk, greet > 0 ? 1 : 0, 1 - Math.exp(-4.2 * dt));
    const ry = 3.02 + PI / 2 + Math.sin(titleA * 0.23) * 0.05,
      fc = Math.atan2(cam.position.x - hx, cam.position.z - hz);
    A.hero.rotation.y = ry + angd(ry, fc) * gk * 0.86;
    A.hero.visible = true;
    A.animHuman(A.hero.userData.parts, 0, 0, {
      id: 3,
      cp: -1,
      still: gk > 0.35,
      look: lerp(Math.sin(titleA * 0.31) * 0.35, 0.12, gk),
      nod: Math.sin(titleA * 0.2) * 0.05
    });
    if (gk > 0.35) A.wave(A.hero.userData.parts, A.hero.userData, t);
    A.hero.userData.face?.(t, 0);
    const f = up ? 62 : 42;
    if (Math.abs(cam.fov - f) > 0.1) {
      cam.fov = f;
      cam.updateProjectionMatrix();
    }
    cam.position.set(hx + (up ? 5.0 : 5.3) - s * 0.25, hp.y + (up ? 1.75 : 1.65) + c * 0.12, hz - (up ? 1.1 : 2.7) - s * 0.5);
    cam.lookAt(hx - 12, hp.y + (up ? 2.3 : 1.75), hz + (up ? 0.2 : 1.5));
    U.uPlayer.value.set(hx, 0, hz);
  }
  stream.tick(playing ? P.pos : cam.position, playing);
  // LOD：樹與地被自己判斷鏡頭動了多少，超過餘裕才重算
  if (W.tickSets(cam)) drawPicks();
  setT -= dt;
  const fy = Math.atan2(cam.matrixWorld.elements[8], cam.matrixWorld.elements[10]) + PI;
  if (setT < 0 || Math.abs(angd(fy, lastYaw)) > 0.22) {
    setT = 0.6;
    lastYaw = fy;
    cam.updateMatrixWorld();
    cam.getWorldDirection(tv);
    tv.y = 0;
    tv.normalize();
    W.cullProps(cam.position);
  }
  // 光點
  gn = 0;
  const n = W.env_.night,
    cp = cam.position;
  if (n > 0.02)
    for (const [x, y, z, k] of W.spots.lights) {
      const d = Math.hypot(x - cp.x, z - cp.z);
      if (d < 260) glow(x, y, z, 0.95 * n, 0.45 * n, 0.14 * n, k || 1.7);
    }
  for (const c of A.spirits)
    if (c.s.old && c.o.visible && !c.gone && c.d < 90) {
      const h = A.topOf(c),
        hot = c.st === 'wind' || c.st === 'charge';
      for (let i = 0; i < 5; i++) {
        const a = t * (hot ? 3.2 : 0.8) + i * 1.257,
          r = h * (0.75 + 0.12 * Math.sin(t * 1.7 + i));
        glow(
          c.pos.x + Math.cos(a) * r,
          c.pos.y + h * (0.35 + 0.45 * ((t * 0.22 + i * 0.2) % 1)),
          c.pos.z + Math.sin(a) * r,
          ...(hot ? [0.85, 0.22, 0.08] : c.tame ? [0.18, 0.34, 0.24] : [0.55, 0.34, 0.1]),
          0.55
        );
      }
    }
  W.spots.boats.forEach((b, i) => {
    if (!b.visible || (b.position.x - cp.x) ** 2 + (b.position.z - cp.z) ** 2 > 22500) return;
    const k = i === 3 ? 0.45 : 1;
    b.rotation.z = Math.sin(t * 0.9 + i * 2) * 0.022 * k;
    b.rotation.x = Math.sin(t * 0.7 + i) * 0.01 * k;
    b.position.y = (i === 3 ? 0.02 : 0.04) + Math.sin(t * 1.1 + i * 1.7) * 0.025 * k;
    b.updateMatrix();
  });
  {
    const f = W.spots.forge,
      d = Math.hypot(f[0] - cp.x, f[2] - cp.z);
    if (d < 120 && A.forge.on) {
      const k = 0.7 + 0.3 * Math.sin(t * 9) * Math.sin(t * 5.3);
      glow(f[0], f[1] + 0.05, f[2], 0.95 * k, 0.36 * k, 0.08 * k, 0.95);
      if (A.forge.hit && d < 45) {
        sfx('clang', clamp(1 - d / 45) ** 1.6);
        if (d < 30) burst(forgeP, 6, [1, 0.62, 0.22], 3);
      }
    }
    A.forge.hit = 0;
  }
  for (const c of W.spots.camps) {
    if (Math.hypot(c[0] - cp.x, c[2] - cp.z) < 140) {
      const k = 0.75 + 0.25 * Math.sin(t * 11 + c[0]);
      glow(c[0], c[1] + 0.45, c[2], 0.9 * k, 0.42 * k, 0.12 * k, 1.5);
      glow(c[0] + Math.sin(t * 5) * 0.06, c[1] + 0.62 + Math.sin(t * 8) * 0.05, c[2], 0.9, 0.6, 0.2, 0.6);
    }
  }
  for (const c of A.spirits)
    if (c.s.id === 'dengying' && !c.gone && c.d < 130 && c.st !== 'away') {
      const q = A.center(c);
      glow(q.x - Math.sin(c.yaw) * 0.14, q.y + 0.01, q.z - Math.cos(c.yaw) * 0.14, 1 * n, 0.72 * n, 0.25 * n, 2.3);
    }
  if (n > 0.3 && W.env_.rain < 0.35)
    for (const f of FF) {
      const x = P.pos.x + Math.cos(f.a + t * 0.05 * f.s) * f.r,
        z = P.pos.z + Math.sin(f.a * 1.3 + t * 0.04) * f.r;
      const b = Math.max(0, Math.sin(t * (0.8 + f.s) + f.a * 3));
      if (b > 0.05 && W.riverDist(x, z) > 17)
        glow(x, H(x, z) + f.h + Math.sin(t * f.s + f.a) * 0.3, z, 0.55 * b * n, 0.85 * b * n, 0.25 * b * n, 0.34);
    }
  for (const p of picks)
    if (p.on && p.o.visible && (p.o.position.x - P.pos.x) ** 2 < 1600)
      glow(p.o.position.x, p.o.position.y + 0.45, p.o.position.z, 0.35, 0.2, 0.06, 0.9 + 0.2 * Math.sin(t * 3 + p.o.position.x));
  for (let i = parts.length - 1; i >= 0; i--) {
    const p = parts[i];
    p.l -= dt * 1.1;
    if (p.l <= 0) {
      parts.splice(i, 1);
      continue;
    }
    p.v.multiplyScalar(1 - dt * 1.6);
    p.p.addScaledVector(p.v, dt);
    glow(p.p.x, p.p.y, p.p.z, p.c[0] * p.l, p.c[1] * p.l, p.c[2] * p.l, 0.45);
  }
  if (A.dragon.on)
    for (let i = 0; i < 50; i += 5) {
      const s = A.dragon.seg[i].position;
      glow(s.x + Math.sin(t + i) * 2, s.y + Math.cos(t * 1.3 + i) * 2, s.z, 0.1, 0.16, 0.2, 6);
    }
  if (W.spots.incense) {
    const [x, y, z] = W.spots.incense;
    if (Math.hypot(x - cp.x, z - cp.z) < 60)
      for (let i = 0; i < 6; i++) {
        const k = (t * 0.16 + i / 6) % 1;
        glow(
          x + Math.sin(k * 7 + t * 0.4) * k * 0.35,
          y + k * 2.4,
          z + Math.cos(k * 5) * k * 0.3,
          0.1 * (1 - k),
          0.1 * (1 - k),
          0.09 * (1 - k),
          0.6 + k * 1.3
        );
      }
  }
  glows.geometry.setDrawRange(0, gn);
  glows.geometry.attributes.position.needsUpdate = glows.geometry.attributes.gc.needsUpdate = true;
  glows.material.uniforms.h.value = (rn.domElement.height * (out.on ? out.k : 1)) / (2 * Math.tan((cam.fov * PI) / 360)); // 光點以場景的像素計，不是畫布的
  lamp.intensity = n * 5 * (playing ? 1 : 0);
  lamp.position.set(P.pos.x + Math.sin(yaw) * 0.6, P.pos.y + 2.1, P.pos.z + Math.cos(yaw) * 0.6);
  if (photo) {
    lamp.position.set(lerp(P.pos.x, cam.position.x, 0.55), P.pos.y + 1.9, lerp(P.pos.z, cam.position.z, 0.55));
    lamp.intensity = Math.max(lamp.intensity, 1.7);
  }
  if (playing && !paused) {
    if (sketch) sketching(dt);
    seeThrough(dt);
    if (++upN % 3 === 0) {
      findUse();
      compass();
      elders();
      $('#hud').classList.toggle('hid', P.hidden);
      $('#hud').classList.toggle('sk', sketch);
      ferryNear();
      const rd = W.riverDist(P.pos.x, P.pos.z),
        cd = W.creekDist(P.pos.x, P.pos.z);
      AU.tick({
        river: clamp(1 - rd / 70),
        rush: Math.max(clamp(1 - cd / 26), 2.6 * clamp(1 - Math.hypot(P.pos.x - W.spots.fall[0], P.pos.z - W.spots.fall[1]) / 38) ** 1.6),
        high: clamp(P.pos.y / 130),
        fast: P.glide ? 0.6 : clamp((P.sp - 7) / 20),
        night: n,
        dragon: A.dragon.on,
        rain: W.env_.rain
      });
    }
    marks();
    acc += dt;
    if (acc > 20) {
      acc = 0;
      if (P.on && !P.swim) save();
    }
  } else if (!playing && upN++ % 5 === 0) AU.tick({river: 0.4, rush: 0, high: 0.2, fast: 0, night: 0});
  glowMat().color.setRGB(1, 0.86 + 0.05 * Math.sin(t * 3), 0.5);
  U.uWind.value = 0.8 + 0.5 * Math.sin(t * 0.13);
  if (draw) {
    present(scene, cam);
  }
}
// 記住這台裝置退讓到哪裡。畫質是系統挑的、而且大半時間都退到底，下次就降一檔
function keepPace() {
  if (pace.now < 30000) return;
  store.set(KEY + '-pace', {q: cfg.q, i: pace.i, m: pace.m});
  if (cfg.qa && !lend && pace.m && pace.i >= LADDER.length - 2 && pace.now > 90000 && cfg.q !== 'low') {
    cfg.q = cfg.q === 'high' ? 'mid' : 'low';
    cfg.qd = Date.now();
    saveCfg();
  }
}
/** 觸控的按鈕或鍵盤提示 */
const pads = () => {
  $('#pad').classList.toggle('touch', touch);
  $('#keys').hidden = touch;
  $('#joyhint').hidden = !touch;
};
/** 正在玩的記號。好好離開時會拿掉；還在就表示上次是被系統關掉的，下次先用低一檔的畫質（見 loader.js） */
const alive = v => lend || store.set(KEY + '-live', v && playing ? {q: cfg.q} : null);
addEventListener('pagehide', () => alive(false));
// ---- 開始
setHold(() => !!paused || busy);
function begin(isNew) {
  if (playing) return;
  $('#title').style.pointerEvents = 'none';
  $('#go').blur();
  AU.start();
  vols();
  playing = true;
  $('#title').style.opacity = 0;
  setTimeout(() => ($('#title').hidden = true), 1100);
  pads();
  alive(true);
  navigator.storage?.persist?.().catch(() => {}); // 請瀏覽器不要自己清掉存檔
  if (conf.fell) toast(`先用「${{low: '順暢', mid: '標準'}[cfg.q]}」畫質`, '上次玩到一半被關掉，多半是記憶體不夠。可以在設定裡改回來', 7000);
  grant();
  bUI();
  qUI();
  const old = G.pos && G.intro !== false;
  if (G.pos) {
    P.pos.set(...G.pos);
    const g = W.ground(P.pos.x, P.pos.z, P.pos.y + 1);
    P.pos.y = Math.max(g, W.water(P.pos.x, P.pos.z) - 1);
  }
  yaw = P.yaw = old ? -PI / 2 : 0.45 + PI / 2;
  ferryPos(EAST(P.pos.x));
  pitch = 0.16;
  cv.focus();
  (async () => {
    if (!old) {
      busy = true;
      await wait(500);
      await dialog(SCENES.intro);
      busy = false;
      G.intro = true;
      $('#hud').classList.remove('off');
      save();
      toast('景美溪，渡船頭', '光緒十七年，1891');
      tip('move');
      toast(quest().n, quest().d);
    } else {
      $('#hud').classList.remove('off');
      const q = quest();
      if (q) {
        toast(q.n, q.d);
        setTimeout(check, 1200);
      }
    }
  })();
}
$('#go').onclick = () => begin();
$('#again').onclick = () => {
  if ($('#again').dataset.sure) {
    G = fresh();
    store.set(KEY, G);
    begin(true);
  } else {
    $('#again').dataset.sure = 1;
    $('#again').textContent = '進度會清除，再按一次確認';
  }
};
document.addEventListener('visibilitychange', () => {
  AU.pause(document.hidden);
  alive(!document.hidden);
  if (!document.hidden) return;
  if (playing) save();
  keepPace();
});
// 顯示卡把畫面收走了（手機切出去太久、系統重置）：通常一兩秒內會自己還原，各模組會把內容重新送上去。
// 三秒還沒回來就給一顆重新載入的按鈕；加到主畫面的版本沒有網址列，沒有這顆就只能強制關閉
let lostT = 0;
cv.addEventListener('webglcontextlost', e => {
  e.preventDefault();
  if (playing) save();
  gone = true;
  clearTimeout(lostT);
  lostT = setTimeout(() => ($('#lost').hidden = false), 3000);
});
cv.addEventListener('webglcontextrestored', () => {
  gone = false;
  clearTimeout(lostT);
  $('#lost').hidden = true;
});
$('#lostB').onclick = () => location.reload();
// 著色器先在背景編譯（同時其餘的檔還在下載），貼圖分批送，每種材質先畫一次到角落，進遊戲後走到新地方才不會頓
tickAll(0.016, 0.016, false);
{
  readyShadow(); // 誰會投影、角色的材質都先定案，編譯好的著色器才會是最後用的那一個
  const cover = lowReady().then(coverReady), // 每個角色最小的貼圖，和編譯同時做
    w = await warm.compile(rn, scene, cam, k => step(0.4 + 0.4 * k, '磨墨'));
  await Promise.all([cover, tex.late]);
  await stream.area(cam.position.x, cam.position.z, {r: 60, near: 14});
  if (G.pos) await stream.area(G.pos[0], G.pos[2]); // 接續旅程：上次停下的地方也要有
  await bootDone();
  stream.begin(cam.position, G.pos && V3(...G.pos)); // 之後網路閒著，背景的先開始抓
  await step(0.85, '調墨');
  await warm.textures(rn, w);
  shadow.on = false; // 小批試畫時不要重算影子圖
  await warm.draw(rn, scene, cam, w);
  shadow.on = true;
  warmShadow();
}
await step(1, '展卷');
portraits(rn);
tickAll(0.016, 0.016);
stat.booting = false;
$('#title').classList.remove('load');
$('#bar').hidden = true;
$('#tip').textContent = touch ? '建議橫拿手機並開啟聲音' : '建議開啟聲音';
$('#go').hidden = $('#pick').hidden = false;
if (store.get(KEY)?.pos) {
  $('#go').textContent = '繼續旅程';
  $('#again').hidden = false;
}
setTimeout(() => (greet = 2.8), 1600);
requestAnimationFrame(t => {
  last = t;
  frame(t);
});
// ---- 測速（js/bench.js）的操作介面：借用同一個世界，結束後全部還原
const lab = {
  on: false,
  q: cfg.q,
  temp: !!lend,
  rn,
  gl,
  out,
  gpu,
  gpuName: (e => String(gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER)))(gl.getExtension('WEBGL_debug_renderer_info')),
  multi: !!gl.getExtension('WEBGL_multi_draw'),
  ver: 3,
  get baseK() {
    return baseK;
  },
  pr: q => Math.min(1, TIER[q].pr / rn.getPixelRatio()),
  enter() {
    if (paused) closeP();
    if (photo) setPhoto(false);
    setSketchOff();
    const o = {G, p: P.pos.clone(), py: P.yaw, yaw, pitch, dist, distT, playing, busy, wR, wT, r: W.env_.rain};
    lab.on = true;
    G = {...fresh(), q: 99, intro: true};
    playing = true;
    busy = false;
    wR = W.env_.rain = 0;
    wT = 1e9;
    return () => {
      ({G, yaw, pitch, dist, distT, playing, busy, wR, wT} = o);
      W.env_.rain = o.r;
      P.pos.copy(o.p);
      P.vel.set(0, 0, 0);
      P.yaw = o.py;
      lab.preset({});
      tune();
      tickAll(0.016);
      lab.on = false;
      last = raf = performance.now();
      pace.reset();
      bUI();
    };
  },
  pose(x, z, y, t) {
    G.t = t;
    P.pos.set(x, W.ground(x, z), z);
    P.vel.set(0, 0, 0);
    P.stun = P.roll = 0;
    P.on = true;
    P.glide = false;
    P.yaw = yaw = y;
    pitch = 0.16;
    dist = distT = 5.6;
  },
  tick: (dt, draw) => tickAll(dt, dt, draw),
  // 沒寫到的項目都回到這個畫質原本的樣子
  preset(o) {
    // flat：畫布本身就用場景的解析度，交給瀏覽器拉大，也就是沒有放大這一步的舊作法
    const pr = Math.min(devicePixelRatio || 1, Q.out) * (o.flat ? baseK : 1);
    if (Math.abs(rn.getPixelRatio() - pr) > 0.001) rn.setPixelRatio(pr);
    out.on = true;
    out.k = o.flat ? 1 : (o.k ?? baseK);
    out.mode = o.mode || 0;
    shadow.on = o.shadow ?? true;
    shadow.cache = o.cache ?? true;
    setBatch(o.batch ?? true);
    easeOff(o.ease || 0);
  },
  // 這個分頁裡測過的各種畫質，用來並排比較
  keep(q, v) {
    const a = {...tabStore.get(KEY + '-bench'), [q]: v};
    tabStore.set(KEY + '-bench', a);
    return ['low', 'mid', 'high'].filter(k => a[k]).map(k => [k, a[k]]);
  },
  choose(q) {
    store.set(KEY + '-cfg', {...cfg, q, qa: undefined});
    save();
    location.reload();
  },
  retest(q) {
    tabStore.set(KEY + '-bench-q', q);
    save();
    location.reload();
  }
};
const startBench = () =>
  import('./bench.js')
    .then(m => m.runBench(lab))
    .catch(e => {
      console.error(e);
      toast('', '測速沒有成功開始，請重新整理再試一次', 4000);
    });
$('#bm').onclick = () => {
  closeP();
  setTimeout(startBench, 80);
};
if (lend || /[?&]bench/.test(location.search)) setTimeout(startBench, 700);
// 測試用入口
window.__g = {
  load: stream.info,
  get ease() {
    return pace.ease;
  },
  pace,
  easeOff,
  lab,
  grass,
  setPhoto,
  phS,
  sm,
  get G() {
    return G;
  },
  P,
  A,
  W,
  U,
  cam,
  rn,
  scene,
  shadow,
  out,
  QUESTS,
  tickAll,
  set: o => {
    if ('yaw' in o) yaw = o.yaw;
    if ('pitch' in o) pitch = o.pitch;
    if ('t' in o) G.t = o.t;
    if ('dist' in o) dist = distT = o.dist;
  },
  begin,
  setSketch,
  setCrouch,
  talkTo,
  use,
  openP,
  closeP,
  keys,
  inp,
  get s() {
    return {sketch, ink, busy, paused, talking: talking(), act: act && act.n, quest: quest()?.id, tgt: tgt?.s?.id};
  },
  warp,
  done,
  rainNow: v => {
    wR = v;
    wT = 99;
    W.env_.rain = v;
  },
  readStele,
  meadow,
  quest,
  advance,
  finale
};
