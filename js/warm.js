// 進遊戲前把著色器編好、貼圖送進顯示卡。全部切成小塊做，瀏覽器支援 KHR_parallel_shader_compile 時編譯在背景進行，主執行緒不等
import * as T from 'three';
import {depthMat, stage} from './shadow.js';
const breath = () => new Promise(r => setTimeout(r));
/** 分段執行：每 ms 毫秒讓出一次主執行緒 */
async function slices(list, f, ms = 10) {
  let t = performance.now();
  for (const x of list) {
    f(x);
    if (performance.now() - t > ms) {
      await breath();
      t = performance.now();
    }
  }
}
/** 每種「材質 × 物件型態」挑一個代表 */
function samples(scene) {
  const S = new Map(),
    n = o => o.geometry.attributes.position?.count || 1e9;
  scene.traverse(o => {
    if (!o.isMesh && !o.isPoints) return;
    for (const m of [o.material].flat()) {
      const k = [m.uuid, o.isSkinnedMesh, o.isInstancedMesh, o.isBatchedMesh, !!o.instanceColor, o.geometry.attributes.color?.itemSize].join(),
        e = S.get(k);
      // 同一種挑頂點最少的，畫起來快
      if (!e || n(o) < n(e.o)) S.set(k, {o, m});
    }
  });
  return [...S.values()];
}
/** 只有一個物件的假場景：rn.compile 只需要能走訪 */
const one = o => ({
  traverse: f => f(o),
  traverseVisible() {}
});
// 顯示卡重啟過幾次。重啟以後，之前編好的著色器都不算數，問它們好了沒也不會有答案
let born = 0,
  watching = false;
/** 編譯場景與影子用到的所有著色器。progress(0..1) */
export async function compile(rn, scene, cam, progress = () => {}) {
  if (!watching) rn.domElement.addEventListener('webglcontextrestored', () => born++);
  watching = true;
  const gen = born;
  const S = samples(scene);
  await slices(S, ({o}) => rn.compile(one(o), cam, scene));
  // 影子：不會動的在 stage 裡，會動的角色另外換上只寫深度的材質
  const done = new Set(),
    D = [
      ...stage.children.map(o => [o, o.material]),
      ...S.filter(({o}) => o.castShadow && !o.isInstancedMesh && !o.isBatchedMesh).map(({o, m}) => [o, depthMat(m, o.isSkinnedMesh)])
    ];
  await slices(D, ([o, d]) => {
    const k = [d.uuid, o.isSkinnedMesh, o.isInstancedMesh].join(),
      m = o.material;
    if (done.has(k)) return;
    done.add(k);
    o.material = d;
    rn.compile(one(o), cam, stage);
    o.material = m;
  });
  // 等背景編譯完；沒有擴充功能時 isReady 會直接是 true
  const L = [...rn.info.programs],
    n = L.length,
    t0 = performance.now();
  for (let w = L.slice(); w.length && performance.now() - t0 < 30000;) {
    if (born !== gen) return compile(rn, scene, cam, progress); // 載入到一半重啟：從頭再編一次
    w = w.filter(p => !p.isReady());
    progress(1 - w.length / n);
    if (w.length) await new Promise(r => setTimeout(r, 16));
  }
  await slices(L, p => p.getUniforms());
  return S;
}
/** 用小小的視窗把每種材質真的畫一次：驅動程式的管線狀態也在這時準備好 */
export async function draw(rn, scene, cam, S) {
  const all = scene.children,
    lights = all.filter(o => o.isLight),
    size = rn.getSize(new T.Vector2());
  cam.updateMatrixWorld();
  for (let i = 0; i < S.length; i += 5) {
    const B = S.slice(i, i + 5).map(({o}) => o),
      st = B.map(o => [o.visible, o.frustumCulled, o.count]);
    B.forEach(o => {
      o.visible = true;
      o.frustumCulled = false;
      if (o.isInstancedMesh && !o.count) o.count = 1;
    });
    scene.children = [...lights, ...B];
    rn.setViewport(0, 0, 8, 8);
    try {
      rn.render(scene, cam);
    } finally {
      scene.children = all;
      B.forEach((o, k) => ([o.visible, o.frustumCulled, o.count] = st[k]));
      rn.setViewport(0, 0, size.x, size.y);
    }
    await breath();
  }
}
/** 編好的著色器真正會讀的貼圖，一張一張送 */
export function textures(rn, S) {
  const L = new Set();
  for (const {m} of S) {
    const {currentProgram: p, uniforms: u} = rn.properties.get(m),
      on = p?.getUniforms().map;
    for (const n in on) {
      const t = u?.[n]?.value;
      if (t?.isTexture && t.version > 0 && t.image) L.add(t);
    }
  }
  return slices(L, t => rn.initTexture(t), 4);
}
