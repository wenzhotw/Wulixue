// 地面快取：把手繪地表由上往下畫進一組以玩家為中心的分層貼圖。
// 近層細、遠層粗，各層是貼圖陣列的一層，用重複定址當成環形緩衝：玩家移動時只補新露出來的條帶，
// 主畫面的地形每像素只要取一兩次就有整套筆觸，材質再複雜也不影響每幀成本。
import {N, PATHS, S, T, WORLD, clamp, rng} from './core.js';
import {tex} from './mat.js';
import {POND} from './land.js';
import {props} from './places.js';
import {paintAtlas, paintDetail} from './groundbrush.js';
import {BASE_FS, DAB_FS, DAB_VS, PATH_FS, PATH_VS, QUAD_VS, SITE_FS, SITE_VS, STEP_VS} from './groundpaint.js';

const M = 4, // 縮圖層數；條帶寬 64 格，縮到第四層還是整數
  STRIP = 64,
  EDGE = 24; // 視窗邊緣留給過濾用的格數
const CFG = [
  {R: 512, size: [14, 52, 210], far: 1024, aniso: 2},
  {R: 1024, size: [14, 48, 190], far: 2048, aniso: 4},
  {R: 1024, size: [14, 40, 116, 330], far: 2048, aniso: 4}
];
export const tier = q => (q.grassN > 120 ? 2 : q.grassN > 80 ? 1 : 0);
let G = null;
/** 目前的地面快取；裝置不支援時是 null，地形退回原本逐像素計算的材質 */
export const ground = () => G;

const raw = (vs, fs, o = {}) =>
  new T.RawShaderMaterial({
    glslVersion: T.GLSL3,
    vertexShader: vs,
    fragmentShader: fs,
    depthTest: false,
    depthWrite: false,
    transparent: true,
    side: T.DoubleSide,
    blending: T.CustomBlending,
    // 先乘好透明度再疊；透明度頻道留給岩壁量與水田，不讓筆觸蓋掉
    blendSrc: T.OneFactor,
    blendDst: T.OneMinusSrcAlphaFactor,
    blendSrcAlpha: T.ZeroFactor,
    blendDstAlpha: T.OneFactor,
    ...o
  });
const quad = () => {
  const g = new T.InstancedBufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.instanceCount = 1;
  return g;
};
const rtTex = (n, d, o) =>
  Object.assign(new T.DataArrayTexture(null, n, n, d), {
    isRenderTargetTexture: true,
    flipY: false,
    generateMipmaps: true,
    minFilter: T.LinearMipmapLinearFilter,
    magFilter: T.LinearFilter,
    ...o
  });

// 開機自我檢查：多重輸出、畫進陣列的某一層、用 blit 做縮圖，任何一項驅動有問題就不用快取
function probe(rn) {
  const gl = rn.getContext(),
    t = [0, 1].map(() => gl.createTexture()),
    fb = [0, 1].map(() => gl.createFramebuffer());
  let ok = gl.getParameter(gl.MAX_DRAW_BUFFERS) >= 2;
  while (gl.getError() && !gl.isContextLost());
  t.forEach(x => {
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, x);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 3, gl.RGBA8, 16, 16, 2);
  });
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb[0]);
  t.forEach((x, i) => gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, x, 0, 1));
  gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
  ok = ok && gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
  if (ok) {
    gl.disable(gl.SCISSOR_TEST);
    gl.colorMask(true, true, true, true);
    gl.clearBufferfv(gl.COLOR, 0, [0.2, 0.4, 0.6, 1]);
    gl.clearBufferfv(gl.COLOR, 1, [0.8, 0.6, 0.2, 1]);
    const p = new Uint8Array(4);
    for (let i = 0; i < 2 && ok; i++) {
      for (let m = 1; m < 3; m++) {
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fb[0]);
        gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t[i], m - 1, 1);
        gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT1, null, 0, 0);
        gl.readBuffer(gl.COLOR_ATTACHMENT0);
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, fb[1]);
        gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t[i], m, 1);
        gl.drawBuffers([gl.COLOR_ATTACHMENT0]);
        gl.blitFramebuffer(0, 0, 16 >> (m - 1), 16 >> (m - 1), 0, 0, 16 >> m, 16 >> m, gl.COLOR_BUFFER_BIT, gl.LINEAR);
      }
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fb[1]);
      gl.readPixels(1, 1, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p);
      const w = i ? [204, 153, 51] : [51, 102, 153];
      ok = w.every((v, k) => Math.abs(v - p[k]) < 4);
    }
    ok = ok && !gl.getError();
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  fb.forEach(x => gl.deleteFramebuffer(x));
  t.forEach(x => gl.deleteTexture(x));
  rn.resetState();
  return ok;
}

/** 建立快取。要在建築都擺好（遮罩定稿）之後呼叫；失敗回傳 null */
export function buildGround(q, rn) {
  if (/[?&]gc=0/.test(location.search)) return null;
  try {
    if (!probe(rn)) return null;
    const c = CFG[tier(q)];
    G = new Ground(rn, q.atlas ? c : {...c, far: 1024}); // 手機的標準畫質也用小張的遠層，省 16 MB
    window.__gc = G; // 測試用：看補了多少、各層的淡出半徑
  } catch (e) {
    console.warn('地面快取無法使用，改用原本的地面材質', e);
    G = null;
  }
  return G;
}

class Ground {
  constructor(rn, c) {
    this.rn = rn;
    this.gl = rn.getContext();
    this.c = c;
    const R = c.R;
    this.L = c.size.map(size => ({size, t: size / R, step: (size / R) * STRIP, x: 0, z: 0, tx: 0, tz: 0, e: 0, on: false}));
    this.pu = {
      uRect: {value: new T.Vector4()},
      uPx: {value: 1},
      uNoise: {value: tex.noise},
      uMask: {value: tex.mask},
      uNrm: {value: tex.n},
      uHt: {value: tex.h},
      uSrc: {value: tex.color},
      uSite: {value: null},
      uAtlas: {value: paintAtlas()}
    };
    // 主畫面用的 uniform：每層 1/邊長、淡出起點、淡出終點
    this.u = {
      uGA: {value: null},
      uGN: {value: null},
      uFar: {value: null},
      uFarN: {value: null},
      uGL: {value: this.L.map(l => new T.Vector4(1 / l.size, 0, 0, l.t))},
      uGP: {value: new T.Vector2()},
      uDet: {value: paintDetail(c.aniso)}
    };
    this.cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.keep(() => {
      this.bakeSite();
      this.bakeFar();
    });
    this.alloc();
    this.near = this.scene(false);
    this.painted = 0; // 累計畫了幾格，量測用
    this.map = null;
    this.ready = this.ask().catch(() => {}); // 讀不到就算了，草場會改用遮罩圖
    // 手機切到背景太久，顯示卡會重啟，畫出來的貼圖內容全部不見。接在 three 自己的還原後面重畫
    rn.domElement.addEventListener('webglcontextrestored', () => this.revive());
  }
  revive() {
    if (this.map) {
      // 場地圖用讀回來的那份還原；還沒讀過（載入到一半就重啟）才重新畫
      const {site, w} = this.map,
        t = (this.pu.uSite.value = new T.DataTexture(site, w, w));
      t.magFilter = T.LinearFilter;
      t.minFilter = T.LinearMipmapLinearFilter;
      t.generateMipmaps = true;
      t.needsUpdate = true;
    }
    this.pu.uSrc.value = tex.color;
    this.keep(() => {
      if (!this.map) this.bakeSite();
      this.bakeFar();
    });
    this.alloc();
    for (const l of this.L) l.on = false; // 下一幀整層重畫
  }
  // 近層的貼圖陣列與做縮圖用的框架緩衝
  alloc() {
    tex.color.dispose(); // 遠層畫好之後都查那一張，原圖留在記憶體給地圖用，顯示卡上的可以放掉
    const {rn, c} = this,
      R = c.R,
      NL = this.L.length,
      rt = (this.rt = new T.WebGLArrayRenderTarget(R, R, NL, {depthBuffer: false})),
      o = {wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping};
    // 底色要銳利，法線模糊一點看不出來，非等向過濾就省一半
    rt.textures = [c.aniso, Math.min(2, c.aniso)].map(a => Object.assign(rtTex(R, NL, {...o, anisotropy: a}), {renderTarget: rt}));
    rn.initRenderTarget(rt);
    rt.textures.forEach(t => (t.generateMipmaps = false)); // 縮圖自己補，只補動到的條帶
    this.u.uGA.value = rt.textures[0];
    this.u.uGN.value = rt.textures[1];
    const gl = this.gl;
    for (const t of rt.textures) {
      rn.state.bindTexture(gl.TEXTURE_2D_ARRAY, rn.properties.get(t).__webglTexture);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAX_LEVEL, M);
    }
    rn.state.unbindTexture();
    this.fb = [gl.createFramebuffer(), gl.createFramebuffer()];
  }
  // 場地圖：離山路、水面、房舍、樹幹多近。一次畫好，之後上筆時查表
  bakeSite() {
    const A = [],
      B = [],
      add = (k, x0, z0, x1, z1, r, y0 = 0, y1 = 0, w = 0) => {
        A.push(x0, z0, x1, z1);
        B.push(k, r, y0, y1);
        C.push(w);
      },
      C = [];
    for (const p of PATHS) for (let i = 1; i < p.s.length; i++) add(0, p.s[i - 1][0], p.s[i - 1][1], p.s[i][0], p.s[i][1], 5);
    for (const P of [WORLD.main, WORLD.creek, WORLD.rill])
      for (let i = 1; i < P.length; i++) add(1, P[i - 1][0], P[i - 1][1], P[i][0], P[i][1], P[i][3] * 1.25 + 8, P[i - 1][2], P[i][2], P[i][3]);
    add(1, POND.x, POND.z, POND.x + 0.1, POND.z, 32, POND.y, POND.y, 20);
    // 房舍：用模型的外框當屋簷線
    const v = new T.Vector3(),
      e = new T.Vector3();
    for (const {m} of props) {
      const g = m.geometry;
      g.boundingBox || g.computeBoundingBox();
      g.boundingBox.getSize(e).multiplyScalar(m.scale.x);
      if (Math.min(e.x, e.z) < 1.6 || e.y < 1.2) continue;
      g.boundingBox.getCenter(v).applyMatrix4(m.matrix);
      const c = Math.cos(m.rotation.y),
        s = Math.sin(m.rotation.y);
      // 長軸當線段，短軸當半寬
      const lx = e.x >= e.z,
        h = (lx ? e.x - e.z : e.z - e.x) / 2,
        ax = lx ? c : s,
        az = lx ? -s : c;
      add(2, v.x - ax * h, v.z - az * h, v.x + ax * h, v.z + az * h, 4, 0, 0, Math.min(e.x, e.z) / 2);
    }
    const tr = WORLD.trees;
    for (let i = 0; i < tr.length; i += 4) add(3, tr[i], tr[i + 1], tr[i] + 0.01, tr[i + 1], [4.4, 3.6, 3.4, 2.2][tr[i + 2]] * tr[i + 3]);
    for (const [F, r] of [
      [WORLD.tea, 1.5],
      [WORLD.indigo, 1.3]
    ])
      for (const [x, z] of F) add(3, x, z, x + 0.01, z, r);
    // 水面先畫：溪流有落差，要用深度挑最近的那一段水位；其餘三項用 MAX 混色取最近的
    const n = 1024,
      rt = new T.WebGLRenderTarget(n, n, {generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter, depthTexture: new T.DepthTexture(n, n)}),
      s = new T.Scene(),
      put = (wet, o, i) => {
        const J = C.map((_, i) => i).filter(i => (B[i * 4] === 1) === wet),
          g = quad(),
          cut = (S, w) => new T.InstancedBufferAttribute(new Float32Array(J.flatMap(i => S.slice(i * w, i * w + w))), w);
        g.setAttribute('sA', cut(A, 4));
        g.setAttribute('sB', cut(B, 4));
        g.setAttribute('sC', cut(C, 1));
        g.instanceCount = J.length;
        const m = new T.Mesh(g, raw(SITE_VS, SITE_FS, {uniforms: this.pu, ...o}));
        m.frustumCulled = false;
        m.renderOrder = i;
        s.add(m);
      };
    put(true, {blending: T.NoBlending, depthTest: true, depthWrite: true}, 0);
    put(false, {blendEquation: T.MaxEquation, blendDst: T.OneFactor, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneFactor}, 1);
    this.pass(rt, 0, [0, 0, n, n], [-S / 2, -S / 2, S, S], s, true);
    rt.depthTexture.dispose(); // 只有這一次用得到深度
    s.traverse(o => o.isMesh && (o.geometry.dispose(), o.material.dispose()));
    this.pu.uSite.value = rt.texture;
    this.site = rt;
  }
  // 最遠一層：全圖只畫一次，之後取代原本的地表貼圖
  bakeFar() {
    const n = this.c.far,
      rt = new T.WebGLRenderTarget(n, n, {
        depthBuffer: false,
        generateMipmaps: true,
        minFilter: T.LinearMipmapLinearFilter,
        anisotropy: this.c.aniso
      }),
      s = this.scene(true);
    this.pu.uPx.value = S / n;
    this.cells(s, [-S / 2, -S / 2, S, S]);
    this.pass(rt, 0, [0, 0, n, n], [-S / 2, -S / 2, S, S], s, true);
    this.far = rt;
    this.u.uFar.value = this.pu.uSrc.value = rt.texture;
    // 法線、草量、水田併成一張，遠處也只要取一次
    const nd = tex.n.image.data,
      mk = maskData(),
      d = new Uint8Array(N * N * 4),
      ny = (i, j) => nd[(clamp(j, 0, N - 1) * N + clamp(i, 0, N - 1)) * 4 + 1] / 127.5 - 1;
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const p = (j * N + i) * 4,
          k = (clamp((j / (N - 1)) * 512, 0, 511) | 0) * 2048 + (clamp((i / (N - 1)) * 512, 0, 511) | 0) * 4;
        d[p] = nd[p];
        d[p + 1] = nd[p + 2];
        d[p + 2] = mk[k];
        d[p + 3] = mk[k + 1] > 110 && ny(i - 3, j) + ny(i + 3, j) + ny(i, j - 3) + ny(i, j + 3) > 3.93 ? 255 : 0; // 坡上不是田
      }
    const t = (this.u.uFarN.value = new T.DataTexture(d, N, N));
    t.magFilter = T.LinearFilter;
    t.minFilter = T.LinearMipmapLinearFilter;
    t.generateMipmaps = true;
    t.anisotropy = this.c.aniso;
    t.needsUpdate = true;
    s.traverse(o => o.isMesh && (o.geometry.dispose(), o.material.dispose()));
  }
  // 給草場用：把遠層底色與場地圖讀回來一次，草根的顏色和疏密才會跟畫出來的地面一致。
  // 直接讀會等顯示卡把排在前面的全部做完，主執行緒整段停住；所以先請顯示卡抄到緩衝區，抄好了再拿
  async ask() {
    const {rn, gl} = this,
      w = 1024,
      f = gl.createFramebuffer(),
      B = [];
    rn.state.bindFramebuffer(gl.FRAMEBUFFER, f);
    for (const [t, m] of [
      [this.far.texture, this.c.far > w ? 1 : 0],
      [this.site.texture, 0]
    ]) {
      const b = gl.createBuffer();
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, rn.properties.get(t).__webglTexture, m);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b);
      gl.bufferData(gl.PIXEL_PACK_BUFFER, w * w * 4, gl.STREAM_READ);
      gl.readPixels(0, 0, w, w, gl.RGBA, gl.UNSIGNED_BYTE, 0);
      B.push(b);
    }
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); // 一定要解開，不然別處的同步讀取會失敗
    rn.state.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f);
    const s = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    // 只問狀態不等待；驅動一直沒回報的話，二十秒後照樣拿（那時會等，但不會卡死）
    for (const end = performance.now() + 2e4; s && gl.getSyncParameter(s, gl.SYNC_STATUS) !== gl.SIGNALED && performance.now() < end;) {
      if (gl.isContextLost()) return;
      await new Promise(r => setTimeout(r, 8));
    }
    gl.deleteSync(s);
    const [col, site] = B.map(b => {
      const d = new Uint8Array(w * w * 4);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b);
      gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, d);
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
      gl.deleteBuffer(b);
      return d;
    });
    if (!gl.isContextLost()) this.map = {col, site, w};
  }
  // 一套上筆的圖層：底色、筆觸、路面、散落物
  scene(far) {
    const s = new T.Scene(),
      def = far ? '#define FAR\n' : '',
      add = (g, m, i) => {
        const o = new T.Mesh(g, m);
        o.renderOrder = i;
        o.frustumCulled = false;
        s.add(o);
        return o;
      };
    add(quad(), raw(QUAD_VS, def + BASE_FS, {uniforms: this.pu, blending: T.NoBlending}), 0);
    // 筆觸：[圖層, 種子, 格子邊長, 每格幾筆, 半長, 順序, 至少幾格長才畫, 只在每格大於幾公尺的層畫]
    const dabs = far
      ? [
          ['WASH', 1, 9, 3, 6.5, 1, 2],
          ['WASH', 2, 4.5, 2, 2.9, 2, 2],
          ['TUFT', 7, 3.6, 2, 1.7, 3, 2]
        ]
      : [
          ['WASH', 3, 2.2, 2, 1.5, 1, 4],
          ['WASH', 4, 0.9, 2, 0.62, 2, 4],
          ['TUFT', 9, 3.2, 3, 1.3, 4, 4, 0.2],
          ['TUFT', 8, 1.3, 3, 0.5, 4, 4, 0.03],
          ['TURF', 5, 0.42, 3, 0.2, 5, 3],
          ['BITS', 6, 0.5, 5, 0.1, 7, 2.2]
        ];
    s.userData.dabs = dabs.map(([kind, seed, cell, k, half, order, tx, min = 0]) => {
      const o = add(
        quad(),
        raw(DAB_VS, def + DAB_FS, {
          defines: {[kind]: 1},
          uniforms: {...this.pu, uCell: {value: new T.Vector4(cell, k, half, seed)}, uGrid: {value: new T.Vector4()}}
        }),
        order
      );
      return {o, cell, k, half, tx, min};
    });
    if (!far) {
      s.userData.path = add(ribbon(), raw(PATH_VS, PATH_FS, {uniforms: this.pu}), 3);
      s.userData.step = add(prints(), raw(STEP_VS, DAB_FS, {uniforms: this.pu}), 6);
    }
    return s;
  }
  // 這塊範圍要撒哪些格子；比一格貼圖還小的筆觸不必畫
  cells(s, [x, z, w, h]) {
    const px = this.pu.uPx.value;
    for (const d of s.userData.dabs) {
      const m = d.half * 1.6,
        a = Math.floor((x - m) / d.cell),
        b = Math.floor((z - m) / d.cell),
        nx = Math.floor((x + w + m) / d.cell) - a + 1,
        nz = Math.floor((z + h + m) / d.cell) - b + 1;
      d.o.visible = d.half * 2 > px * d.tx && px > d.min;
      d.o.geometry.instanceCount = nx * nz * d.k;
      d.o.material.uniforms.uGrid.value.set(a, b, nx, nz);
    }
  }
  pass(rt, layer, [vx, vy, vw, vh], [x, z, w, h], s, clear) {
    const rn = this.rn,
      ac = rn.autoClear,
      cc = rn.getClearColor(col),
      ca = rn.getClearAlpha(),
      au = rn.shadowMap.enabled;
    this.pu.uRect.value.set(x, z, w, h);
    rt.viewport.set(vx, vy, vw, vh);
    rt.scissor.set(vx, vy, vw, vh);
    rt.scissorTest = !clear;
    rn.autoClear = false;
    rn.shadowMap.enabled = false;
    rn.setRenderTarget(rt, layer);
    if (clear) {
      rn.setClearColor(0, 0);
      rn.clear(true, true, false);
      rn.setClearColor(cc, ca);
    }
    rn.render(s, this.cam);
    rn.shadowMap.enabled = au;
    rn.autoClear = ac;
  }
  // 上筆會換掉繪圖目標；做完一輪再接回原本的（主畫面可能先畫到別張圖再放大）
  keep(f) {
    const rn = this.rn,
      o = [rn.getRenderTarget(), rn.getActiveCubeFace(), rn.getActiveMipmapLevel()];
    try {
      return f();
    } finally {
      rn.setRenderTarget(...o);
    }
  }
  // 畫第 l 層的一塊（以絕對格號表示），跨過環形接縫就拆開
  rect(l, i0, i1, j0, j1) {
    const R = this.c.R,
      L = this.L[l],
      cut = (a, b) => {
        const o = [];
        while (a < b) {
          const e = Math.min(b, (Math.floor(a / R) + 1) * R);
          o.push([a, e]);
          a = e;
        }
        return o;
      },
      mod = a => ((a % R) + R) % R;
    this.pu.uPx.value = L.t;
    for (const [a, b] of cut(i0, i1))
      for (const [c, d] of cut(j0, j1)) {
        const w = [a * L.t, c * L.t, (b - a) * L.t, (d - c) * L.t],
          v = [mod(a), mod(c), b - a, d - c];
        this.cells(this.near, w);
        const u = this.near.userData,
          p = pathIn(u.path.geometry, w);
        u.path.visible = p;
        u.step.visible = p && L.t < 0.045;
        this.pass(this.rt, l, v, w, this.near);
        this.mips(l, v);
        this.painted += v[2] * v[3];
      }
  }
  mips(l, [x, y, w, h]) {
    const {gl, rn, fb} = this,
      st = rn.state;
    st.bindFramebuffer(gl.READ_FRAMEBUFFER, fb[0]);
    st.bindFramebuffer(gl.DRAW_FRAMEBUFFER, fb[1]);
    st.setScissorTest(false);
    for (const t of this.rt.textures) {
      const g = rn.properties.get(t).__webglTexture;
      for (let m = 1; m <= M; m++) {
        gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, g, m - 1, l);
        gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, g, m, l);
        const a = m - 1;
        gl.blitFramebuffer(x >> a, y >> a, (x + w) >> a, (y + h) >> a, x >> m, y >> m, (x + w) >> m, (y + h) >> m, gl.COLOR_BUFFER_BIT, gl.LINEAR);
      }
    }
    st.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
    st.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null);
    st.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  /** 每幀呼叫：跟著玩家補條帶。平常一幀最多一條，落後時多補，傳送或第一次就整層重畫（遊戲裡只發生在淡出時） */
  tick(p, dt = 0.016) {
    const n = this.c.R / STRIP;
    let due = false;
    for (const l of this.L) {
      const u = p.x / l.step,
        v = p.z / l.step;
      // 超過半格多一點才換，站在交界上來回晃不會一直重補
      if (!l.on || Math.abs(u - l.x) > 0.65) l.tx = Math.round(u);
      if (!l.on || Math.abs(v - l.z) > 0.65) l.tz = Math.round(v);
      if (!l.on || l.tx !== l.x || l.tz !== l.z) due = true;
    }
    if (due) this.keep(() => this.catchUp(n));
    this.u.uGP.value.set(p.x, p.z);
    for (let i = 0; i < this.L.length; i++) {
      // 淡出半徑跟著玩家走，不跟著視窗跳；補不及時才縮小，之後慢慢放回來
      const l = this.L[i],
        off = Math.max(Math.abs(p.x - l.x * l.step), Math.abs(p.z - l.z * l.step)),
        e = l.size / 2 - EDGE * l.t - Math.max(off, l.step),
        g = this.u.uGL.value[i];
      l.e = !l.e || e < l.e ? e : Math.min(e, l.e + dt * l.size * 0.2);
      g.y = l.e * 0.7;
      g.z = l.e;
    }
  }
  catchUp(n) {
    const lag = l => Math.max(Math.abs(l.tx - l.x), Math.abs(l.tz - l.z));
    let left = 1;
    this.L.forEach((l, i) => {
      if (!l.on || lag(l) >= n / 2) {
        l.x = l.tx;
        l.z = l.tz;
        l.on = true;
        l.e = 0;
        this.strip(i, -n / 2, n / 2, -n / 2, n / 2);
      }
      while (lag(l) > 0 && (left > 0 || lag(l) > 1)) {
        left--;
        this.step(i);
      }
    });
  }
  // 視窗往目標挪一格，補上新露出來的那一條
  step(i) {
    const l = this.L[i],
      h = this.c.R / STRIP / 2,
      sx = Math.sign(l.tx - l.x),
      sz = sx ? 0 : Math.sign(l.tz - l.z);
    l.x += sx;
    l.z += sz;
    if (sx) this.strip(i, sx > 0 ? h - 1 : -h, sx > 0 ? h : 1 - h, -h, h);
    else this.strip(i, -h, h, sz > 0 ? h - 1 : -h, sz > 0 ? h : 1 - h);
  }
  // 相對視窗中心的範圍（單位是條帶寬）
  strip(i, a, b, c, d) {
    const {x, z} = this.L[i];
    this.rect(i, (x + a) * STRIP, (x + b) * STRIP, (z + c) * STRIP, (z + d) * STRIP);
  }
}
const col = new T.Color();

// 路面：沿著每條山徑鋪一條帶子，u 是離路心幾公尺，v 是沿路走了幾公尺
const HW = 2.6;
function ribbon() {
  const P = [],
    A = [],
    I = [];
  PATHS.forEach((p, k) => {
    // 平地的兩條莊路走牛車，山路只有腳印
    const cart = p.k === 'north' || p.k === 'zoo' ? 1 : 0;
    p.s.forEach((s, i) => {
      const n = P.length / 3,
        c = Math.cos(s[4]),
        q = Math.sin(s[4]),
        e = Math.min(1, i / 4, (p.s.length - 1 - i) / 4);
      for (const o of [-1, 1]) {
        P.push(s[0] + c * o * HW, s[1] - q * o * HW, s[4]);
        A.push(o * HW, i + k * 431, cart, e * s[3]);
      }
      if (i) I.push(n - 2, n - 1, n, n - 1, n + 1, n);
    });
  });
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(P, 3));
  g.setAttribute('pA', new T.Float32BufferAttribute(A, 4));
  g.setIndex(I);
  return g;
}
function pathIn(g, [x, z, w, h]) {
  let i = 0,
    a = -1,
    b = 0;
  for (const p of PATHS)
    for (const s of p.s) {
      if (s[0] > x - 4 && s[0] < x + w + 4 && s[1] > z - 4 && s[1] < z + h + 4) {
        if (a < 0) a = i;
        b = i;
      }
      i++;
    }
  if (a < 0) return false;
  // 每一點兩個頂點，段與段六個索引；多畫頭尾幾段，畫面外的自然被裁掉
  let s0 = 0,
    s1 = 0,
    n = 0,
    k = 0;
  for (const p of PATHS) {
    if (a > n) s0 = k + Math.max(0, Math.min(p.s.length - 1, a - n - 2));
    if (b >= n) s1 = k + Math.min(p.s.length - 1, b - n + 2);
    n += p.s.length;
    k += p.s.length - 1;
  }
  g.setDrawRange(s0 * 6, Math.max(0, s1 - s0) * 6);
  return true;
}
// 腳印：沿路左右交錯，方向來回都有；莊路多了牛蹄印
function prints() {
  const R = rng(77),
    A = [];
  for (const p of PATHS) {
    const cart = p.k === 'north' || p.k === 'zoo';
    p.s.forEach((s, i) => {
      if (s[3] < 0.9) return; // 近水處沒有路面
      for (let k = 0; k < 3; k++) {
        if (R() < 0.42) continue;
        const o = (R() < 0.5 ? -1 : 1) * (0.1 + 0.42 * R() * R()),
          a = R() - 0.5,
          c = Math.cos(s[4]),
          q = Math.sin(s[4]),
          back = R() < 0.5 ? Math.PI : 0,
          hoof = cart && R() < 0.45;
        // 印章的長軸朝 +x；路的方向 s[4] 是從 +z 量起
        A.push(s[0] + c * o + q * a, s[1] - q * o + c * a, Math.PI / 2 - s[4] + back + (R() - 0.5) * 0.5, (hoof ? 1 : 0) + R() * 0.98);
      }
    });
  }
  const g = quad();
  g.setAttribute('iS', new T.InstancedBufferAttribute(new Float32Array(A), 4));
  g.instanceCount = A.length / 4;
  return g;
}
let md;
export function maskData() {
  if (md) return md;
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d', {willReadFrequently: true});
  g.drawImage(tex.mask.image, 0, 0);
  return (md = g.getImageData(0, 0, 512, 512).data);
}

// ---- 主畫面取樣：給地形材質用
export const sampler = () => {
  const n = G.L.length,
    f = v => v.toFixed(1),
    pick = [...Array(n)].map((_, i) => `r<uGL[${i}].z?${i}:`).join('');
  return `uniform highp sampler2DArray uGA,uGN;uniform sampler2D uFar,uFarN;uniform vec4 uGL[${n}];uniform vec2 uGP;
 void gTex(int l,vec2 w,vec2 dx,vec2 dy,out vec4 a,out vec4 n){
  if(l<${n}){float s=uGL[l].x;vec3 u=vec3(w*s,float(l));a=textureGrad(uGA,u,dx*s*.85,dy*s*.85);n=textureGrad(uGN,u,dx*s,dy*s);}
  else{vec2 u=w/${f(S)}+.5;a=textureGrad(uFar,u,dx/${f(S)},dy/${f(S)});n=textureGrad(uFarN,(u*${f(N - 1)}+.5)/${f(N)},dx/${f(S)},dy/${f(S)});}}
 // 回傳：a 底色（開根號存）與岩壁量，n 法線 xz、草量、水田
 float gGet(vec2 w,out vec4 a,out vec4 n){vec2 dx=dFdx(w),dy=dFdy(w);float r=length(w-uGP);int l=${pick}${n};gTex(l,w,dx,dy,a,n);
  if(l<${n}){float k=smoothstep(uGL[l].y,uGL[l].z,r+a.g*uGL[l].z*.16);if(k>.004){vec4 b,m;gTex(l+1,w,dx,dy,b,m);a=mix(a,b,k);n=mix(n,m,k);}}
  a.rgb*=a.rgb;return r;}`;
};
