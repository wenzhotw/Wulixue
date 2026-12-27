// 聽來的圖：地方上的人口述，畫師照著說的把從前的樣子畫在原地。
// 選對了墨線就留下來；選錯了，畫出來的墨會被紙慢慢吸淡。
// 他自己看過的畫得濃，聽來的畫得淡；他不知道的暈開，他不說的留一塊乾淨的白。
import {H, PATHS, T, U, V3, clamp, rng, sm} from './core.js';
import {bringEnv, env, haveEnv} from './env.js';
import {faunaData} from './beast.js';
import {ground, scene, water} from './land.js';
import {goHome, npcs, walkTo} from './npc.js';
import {inkBlank, inkHills, inkPath, inkWoods, inked} from './ink.js';
import {TALES as ALL} from './data.js';
import {shown} from './gate.js';
/** 這一版看得到的口述 */
export const TALES = ALL.filter(shown);
const live = new Map(); // 口述圖 id → 每個部件的墨線群組
const at = p => {
  const y = p.float ? water(p.x, p.z) : ground(p.x, p.z);
  return (y < -90 ? ground(p.x, p.z) : y) + (p.y || 0);
};
// 一片樹林：在範圍裡撒點，水面和留白的地方不畫；near 是只畫在山路兩旁多寬。由遠到近排好
function woods({box: [x0, z0, x1, z1], gap, blank = [], near = 0, skip = 46, haze}, from) {
  const R = rng(77),
    L = [];
  for (let z = z0; z < z1; z += gap)
    for (let x = x0; x < x1; x += gap) {
      const X = x + (R() - 0.5) * gap * 0.95,
        Z = z + (R() - 0.5) * gap * 0.95,
        h = 7.5 + R() * 5.5,
        d = Math.hypot(X - from.x, Z - from.z),
        k = R(),
        q = R();
      if (d < skip || water(X, Z) > H(X, Z) - 0.25) continue;
      if (blank.some(b => Math.hypot(b[0] - X, b[1] - Z) < b[2] * (0.9 + 0.2 * k))) continue;
      if (near) {
        const w = routeDist(X, Z, near.k);
        if (w < 4.5 || w > near.w * (0.55 + 0.6 * q)) continue;
      }
      L.push([X, H(X, Z) - 0.25, Z, h, d]);
    }
  L.sort((a, b) => b[4] - a[4]);
  const far = L[0]?.[4] || 1;
  for (const e of L) e[4] = clamp(e[4] / far) * 0.82 + R() * 0.18;
  return inkWoods(L, haze);
}
const route = k => PATHS.find(p => p.k === k)?.s || [];
const routeDist = (x, z, k) => route(k).reduce((d, s) => Math.min(d, Math.hypot(s[0] - x, s[1] - z)), 1e9);
function part(p, t) {
  const from = V3(t.at[0] + t.cam.from[0], 0, t.at[1] + t.cam.from[2]);
  if (p.woods) return woods(p.woods, from);
  if (p.hills) {
    const e = place(t, t.cam.from, true),
      a = place(t, t.cam.aim);
    return inkHills({eye: e, dir: a.sub(e), hide: (x, z) => water(x, z) > H(x, z), ...p.hills}, H);
  }
  if (p.route) {
    let s = route(p.route).filter((_, i) => i % 4 === 0);
    if (p.back) s.reverse();
    if (p.cut) s.splice(0, Math.round(s.length * p.cut));
    // 接到眼前的那一段沒有現成的山徑，另外給幾個點，每隔幾公尺補一點
    for (const e of p.tail || []) {
      const a = s[s.length - 1],
        n = Math.ceil(Math.hypot(e[0] - a[0], e[1] - a[1]) / 4);
      for (let i = 1; i <= n; i++) s.push([a[0] + ((e[0] - a[0]) * i) / n, a[1] + ((e[1] - a[1]) * i) / n]);
    }
    const c = new T.CatmullRomCurve3(
        s.filter((_, i) => i % 3 === 0 || i === s.length - 1).map(q => V3(q[0], 0, q[1])),
        false,
        'centripetal'
      ).getSpacedPoints(Math.min(220, s.length * 2)),
      h = c.map(q => H(q.x, q.z)),
      soft = i =>
        (h[Math.max(0, i - 2)] + h[Math.max(0, i - 1)] + h[i] * 2 + h[Math.min(h.length - 1, i + 1)] + h[Math.min(h.length - 1, i + 2)]) / 6;
    // 翻到山背後的那一段看不見，不畫
    const eye = place(t, t.cam.from, true);
    return inkPath(
      c.map((q, i) => [q.x, Math.max(h[i], soft(i)) + 0.5, q.z]),
      undefined,
      ([x, y, z]) => {
        for (let k = 0.04; k < 0.97; k += 0.02) if (H(eye.x + (x - eye.x) * k, eye.z + (z - eye.z) * k) > eye.y + (y - eye.y) * k + 0.9) return false;
        return true;
      }
    );
  }
  if (p.blank) return inkBlank(p.blank, p.x, ground(p.x, p.z) + (p.y || 0), p.z, p.r, ground);
  const a = p.fauna && faunaData(p.fauna),
    g = a ? a.g[Math.min(1, a.g.length - 1)] : (env[p.m] || env[p.alt])?.g;
  if (!g || g.userData.ok === false) return null; // 沒有這個模型，或還沒載到
  const o = inked(g, {max: p.max || 700, angle: p.angle || 34, px: p.px || 0, w: p.w || 1, hull: a || p.hull ? p.hull || 0.012 : 0});
  o.position.set(p.x, at(p), p.z);
  o.rotation.y = p.ry || 0;
  o.scale.setScalar((p.s || 1) * (a ? a.M.sc : 1));
  o.updateMatrixWorld(true);
  return o;
}
/** 這張口述圖用到的模型 */
const needs = t =>
  Object.values(t.parts)
    .filter(p => p.m)
    .map(p => (env[p.m] ? p.m : p.alt));
/** 把一張口述圖的部件放進場景；走近或正在畫的時候才建 */
function raise(t) {
  if (live.has(t.id)) return live.get(t.id);
  const L = {};
  for (const [k, p] of Object.entries(t.parts)) {
    const o = part(p.x == null ? p : {...p, x: t.at[0] + p.x, z: t.at[1] + p.z}, t);
    if (!o) continue;
    scene.add(o);
    L[k] = {o, v: 0, to: 0, fade: 1, hue: 0, h: 0, tone: p.tone || 1, quiet: !!(p.woods || p.route || p.hills)};
  }
  live.set(t.id, L);
  return L;
}
function drop(id) {
  for (const p of Object.values(live.get(id) || {})) {
    scene.remove(p.o);
    p.o.traverse(m => m.material?.dispose());
  }
  live.delete(id);
}
// 畫對之後會留下來的部件
const kept = t => new Set(t.steps.flatMap(s => s.ink || (s.o || []).filter(o => o.ok).flatMap(o => o.ink || [])));
let now = null,
  near = 0;
const mount = v => document.querySelector('#mount')?.classList.toggle('on', v);
/** 每幀：推進筆畫。畫完的圖走近才看得見，提筆時最清楚 */
export function tickTales(dt, P, G, brush) {
  const pk = now?.on ? 0.82 : 0;
  U.uPaper.value = Math.abs(pk - U.uPaper.value) < 0.004 ? pk : U.uPaper.value + (pk - U.uPaper.value) * (1 - Math.exp(-(pk ? 1.7 : 1.1) * dt));
  if (--near < 0) {
    near = 24;
    for (const t of TALES) {
      const d = Math.hypot(t.at[0] - P.pos.x, t.at[1] - P.pos.z);
      if (G.tales?.[t.id]?.done && d < 80 && !live.has(t.id) && haveEnv(needs(t))) {
        const L = raise(t);
        for (const k of kept(t)) if (L[k]) L[k].v = L[k].to = L[k].hue = 1;
      } else if (d > 96 && live.has(t.id) && t !== now?.t) drop(t.id);
    }
  }
  for (const [id, L] of live) {
    const t = TALES.find(t => t.id === id),
      me = t === now?.t,
      d = Math.hypot(t.at[0] - P.pos.x, t.at[1] - P.pos.z),
      f = me ? 1 : (brush ? 1 : 0.42) * (1 - sm(58, 78, d)) * sm(1.2, 4.5, d + (brush ? 3 : 0));
    for (const p of Object.values(L)) {
      if (p.v !== p.to) p.v = p.to > p.v ? Math.min(p.to, p.v + dt / (p.quiet ? 3.4 : 2.4)) : Math.max(p.to, p.v - dt / 0.9);
      p.fade += ((p.quiet && !brush && !me ? 0 : f * p.tone) - p.fade) * (1 - Math.exp(-4 * dt));
      p.h += (p.hue - p.h) * (1 - Math.exp(-0.9 * dt));
      Object.assign(p.o.userData, {fade: p.fade, ink: p.v, hue: p.h * p.tone});
    }
  }
}
const place = (t, a, up) => {
  const x = t.at[0] + a[0],
    z = t.at[1] + a[2];
  return V3(x, (up ? Math.max(ground(x, z), water(x, z)) : ground(t.at[0], t.at[1])) + a[1], z);
};
/** 正在畫的時候鏡頭要站的位置與看的點 */
export const talesView = () => (now?.on ? now.view : null);
const wait = ms => new Promise(r => setTimeout(r, ms));
/**
 * 演一段口述。say(行, 選項) 顯示對話並回傳選了第幾個；sfx 是音效。
 * 開頭和結尾看著說話的人，中間鏡頭移到要畫的地方。回傳答錯的次數。
 */
export async function runTale(t, {say, sfx}) {
  if (!haveEnv(needs(t))) await bringEnv(needs(t));
  const L = raise(t);
  for (const p of Object.values(L)) p.v = p.to = p.hue = p.h = 0;
  now = {
    t,
    on: false,
    view: {pos: place(t, t.cam.from, true), aim: place(t, t.cam.aim), tall: place(t, t.cam.tall || t.cam.aim), fov: t.cam.fov || 42}
  };
  let miss = 0;
  const lines = s => (Array.isArray(s.t) ? s.t : [s]);
  const put = (a, v) => (a || []).filter(k => L[k] && L[k].to !== v).map(k => (L[k].to = v)).length;
  try {
    for (const s of t.open || [])
      await say(
        lines(s),
        s.o?.map(o => o.n)
      );
    now.on = true;
    mount(true);
    for (const s of t.steps) {
      if (s.go) {
        // 人走進畫裡
        for (const [id, x, z, face, v] of s.go) walkTo(id, t.at[0] + x, t.at[1] + z, face, v);
        now.cast = s.go.map(g => g[0]);
      }
      if (!s.o) {
        if (put(s.ink, 1)) sfx('brush');
        await say(s.t);
        continue;
      }
      for (let first = true; ; first = false) {
        const o =
          s.o[
            await say(
              first ? s.t : [s.again || s.t[s.t.length - 1]],
              s.o.map(o => o.n)
            )
          ];
        if (o.ok) {
          const n = put(o.ink || s.ink, 1);
          sfx(n ? 'ink' : 'page');
          await wait(n ? 1500 : 350);
          if (o.r) await say(o.r);
          break;
        }
        miss++;
        // 畫錯的先畫出來，他看了開口，墨再淡掉
        if (put(o.ink, 1)) {
          sfx('brush');
          await wait(o.slow || 1900);
        }
        sfx('watch');
        await say(o.r);
        put(o.ink, 0);
      }
    }
    for (const k of kept(t)) if (L[k]) L[k].hue = 1; // 全部說完，才把顏色淡淡染上
    sfx('star');
    await wait(1700);
    now.on = false;
    mount(false);
    for (const s of t.close || [])
      await say(
        lines(s),
        s.o?.map(o => o.n)
      );
  } finally {
    for (const id of now.cast || []) goHome(id);
    now = null;
    mount(false);
  }
  return miss;
}
// ---- 圖卷裡的小圖：只畫墨線和站在畫裡的人，紙色打底
const pics = {};
export function talePic(rn, cam0, t) {
  if (pics[t.id]) return pics[t.id];
  const w = 480,
    h = 300;
  if (!haveEnv(needs(t))) {
    // 模型還在路上：先給一張空的，到了再補畫
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    bringEnv(needs(t), 60000).then(() => haveEnv(needs(t)) && c.getContext('2d').drawImage(talePic(rn, cam0, t), 0, 0));
    return c;
  }
  const keep = scene.children.map(o => [o, o.visible]),
    was = live.has(t.id),
    L = raise(t),
    cast = t.steps.flatMap(s => s.go || []),
    old = [];
  for (const [o] of keep) if (!o.isLight) o.visible = false;
  for (const k of kept(t)) if (L[k]) Object.assign(L[k].o.userData, {ink: 1, fade: L[k].tone, hue: L[k].tone});
  for (const id of [t.by, ...cast.map(g => g[0])]) {
    const n = npcs.find(n => n.id === id),
      g = cast.find(g => g[0] === id);
    if (!n) continue;
    old.push([n.o, n.o.position.clone(), n.o.rotation.y]);
    n.o.visible = true;
    n.o.userData.setLod?.(0);
    if (g) {
      n.o.position.set(t.at[0] + g[1], ground(t.at[0] + g[1], t.at[1] + g[2]), t.at[1] + g[2]);
      n.o.rotation.y = g[3];
    }
    n.o.updateMatrixWorld(true);
  }
  const cam = cam0.clone();
  cam.fov = (t.cam.fov || 42) * 0.94;
  cam.aspect = w / h;
  cam.position.copy(place(t, t.cam.from, true));
  cam.lookAt(place(t, t.cam.aim));
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
  const rt = new T.WebGLRenderTarget(w, h, {samples: 4}),
    px = new Uint8Array(w * h * 4),
    cc = rn.getClearColor(new T.Color()),
    ca = rn.getClearAlpha(),
    sh = rn.shadowMap.autoUpdate,
    hook = scene.onBeforeRender;
  scene.onBeforeRender = () => {}; // 地面、草、樹是在這裡自己決定要不要畫的；這張只要墨
  rn.shadowMap.autoUpdate = false;
  rn.setRenderTarget(rt);
  rn.setClearColor(0, 0);
  rn.clear();
  rn.render(scene, cam);
  rn.readRenderTargetPixels(rt, 0, 0, w, h, px);
  rn.setRenderTarget(null);
  rn.setClearColor(cc, ca);
  rn.shadowMap.autoUpdate = sh;
  scene.onBeforeRender = hook;
  rt.dispose();
  for (const [o, v] of keep) o.visible = v;
  for (const [o, p, r] of old) {
    o.position.copy(p);
    o.rotation.y = r;
  }
  if (!was) drop(t.id);
  const cv = document.createElement('canvas');
  cv.width = w;
  cv.height = h;
  const g = cv.getContext('2d'),
    im = g.createImageData(w, h);
  for (let j = 0; j < h; j++) im.data.set(px.subarray((h - 1 - j) * w * 4, (h - j) * w * 4), j * w * 4);
  g.putImageData(im, 0, 0);
  return (pics[t.id] = cv);
}
export const heard = G => TALES.filter(t => G.tales?.[t.id]?.done).map(t => t.id);
