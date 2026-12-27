// 影子快取。
// 不會動的東西（房舍、樹、器物）畫進一張大的深度圖存起來，玩家走遠或太陽移動夠多才重畫；
// 會動的角色每幀只畫進另一張小圖。著色時兩張圖各取幾次樣，取較暗的。
//
// 太陽一直在動，重畫時邊緣會跳一格，所以靜態圖有新舊兩張：新的照太陽「待會兒」的方向畫，
// 太陽走到那裡之前按比例從舊的混到新的，邊緣是連續移動的。只有半影裡的像素需要看第二張。
//
// 為什麼不每幀把靜態圖複製一份再疊上角色（那樣著色只要看一張）：複製 2048×2048 每幀要讀寫十幾 MB，
// 手機的分塊式顯示卡最怕這個；分開之後角色那張只清、只畫角色所在的一小塊，靜態的完全不動。
//
// 取樣用硬體比較過濾（sampler2DShadow）：一次取樣就是四個紋素的內插，四次就有平滑的邊，
// 取代原本 17 次最近點取樣再自己解碼的寫法。
import {T, U, V3, sm} from './core.js';
import {buildCasters, depthMat, kinds, near, stage, waiting, whenLate} from './casters.js';
export {castItems, castMesh, depthMat, stage} from './casters.js';

// n 靜態圖邊長、R 涵蓋半徑（公尺）、taps 取樣次數（1／4／9）、f0–f1 從哪個距離開始淡掉、
// near 幾公尺內用完整模型投影、dn／dR 角色圖（0 表示沒有）、lod 主角投影用第幾級模型、
// step 新舊兩張圖差幾個紋素、slice 一幀最多畫幾個頂點
const CFG = {
  low: {n: 1024, R: 44, taps: 1, f0: 24, f1: 34, near: 14, dn: 0, dR: 0, lod: 2, step: 0.5, slice: 5e4},
  mid: {n: 2048, R: 64, taps: 4, f0: 38, f1: 52, near: 24, dn: 1024, dR: 32, lod: 2, step: 0.5, slice: 7e4},
  high: {n: 3072, R: 70, taps: 9, f0: 44, f1: 58, near: 40, dn: 2048, dR: 46, lod: 1, step: 0.5, slice: 14e4}
};
const DZ = 130, // 光線方向前後各涵蓋多遠
  HREF = 5; // 以五公尺高的屋簷估計太陽移動時影子會跑多遠
let rn,
  gl,
  sun,
  root,
  C = null,
  front, // 新的靜態圖
  back, // 舊的靜態圖，混完之後拿來畫下一張
  dyn, // 角色圖
  cam,
  fade = 1, // 0 全看舊的，1 全看新的
  job = null,
  busy = false,
  dirty = false,
  tick = 0;
export const shadow = {
  on: true,
  cache: true, // 關掉就每幀整張重畫，給測速比較用
  every: 1, // 角色圖幾幀畫一次
  stat: {dyn: 0, dynCalls: 0, sta: 0, staCalls: 0, jobs: 0} // 這一幀畫了多少頂點、幾次；jobs 是靜態圖累計重畫次數
};
/** 不會動的東西有變動時呼叫，下一次就重畫 */
export const shadowDirty = () => (dirty = true);
whenLate(shadowDirty);

// ---- 著色器：換掉 three.js 內建的取樣，所有受光材質一起生效
const UN = {
  uShS: {value: null},
  uShD: {value: null},
  uShO: {value: new T.Matrix4()},
  uShW: {value: new T.Matrix4()},
  uShA: {value: new T.Vector4()},
  uShB: {value: new T.Vector4()},
  uShF: {value: new T.Vector4(1, 2, 1, 0)}
};
Object.assign(U, UN);
// 沒有經過 patch() 的受光材質（例如野果）也要拿到這些 uniform，否則取樣器會撞在同一個貼圖單元
T.Material.prototype.onBeforeCompile = s => {
  Object.assign(s.uniforms, UN);
};
// 3×3 與 5×5 三角形濾波，分別用 4 次與 9 次雙線性取樣湊出來（Castaño, Shadow Mapping Summary, 2013）
const TAP = {
  1: `return shT(m,p,z);`,
  4: `highp vec2 u=p*n,b=floor(u+.5);vec2 s=vec2(u+.5-b);b=(b-.5)/n;vec2 w0=3.-2.*s,w1=1.+2.*s,o0=((2.-s)/w0-1.)/n,o1=(s/w1+1.)/n;
 return(w0.x*w0.y*shT(m,b+o0,z)+w1.x*w0.y*shT(m,b+vec2(o1.x,o0.y),z)+w0.x*w1.y*shT(m,b+vec2(o0.x,o1.y),z)+w1.x*w1.y*shT(m,b+o1,z))/16.;`,
  9: `highp vec2 u=p*n,b=floor(u+.5);vec2 s=vec2(u+.5-b);b=(b-.5)/n;vec2 w0=4.-3.*s,w1=vec2(7.),w2=1.+3.*s,o0=((3.-2.*s)/w0-2.)/n,o1=((3.+s)/w1)/n,o2=(s/w2+2.)/n;
 return(w0.y*(w0.x*shT(m,b+o0,z)+w1.x*shT(m,b+vec2(o1.x,o0.y),z)+w2.x*shT(m,b+vec2(o2.x,o0.y),z))+w1.y*(w0.x*shT(m,b+vec2(o0.x,o1.y),z)+w1.x*shT(m,b+o1,z)+w2.x*shT(m,b+vec2(o2.x,o1.y),z))+w2.y*(w0.x*shT(m,b+vec2(o0.x,o2.y),z)+w1.x*shT(m,b+vec2(o1.x,o2.y),z)+w2.x*shT(m,b+o2,z)))/144.;`
};
const EDGE = c => (c.taps > 1 ? '&&s>.003&&s<.997' : '');
const chunk = c => `
#ifdef USE_SHADOWMAP
#if NUM_DIR_LIGHT_SHADOWS > 0
uniform highp sampler2DShadow directionalShadowMap[NUM_DIR_LIGHT_SHADOWS];
varying vec4 vDirectionalShadowCoord[NUM_DIR_LIGHT_SHADOWS];
struct DirectionalLightShadow{float shadowIntensity;float shadowBias;float shadowNormalBias;float shadowRadius;vec2 shadowMapSize;};
uniform DirectionalLightShadow directionalLightShadows[NUM_DIR_LIGHT_SHADOWS];
#endif
uniform vec4 uShF;uniform highp mat4 uShO;uniform highp sampler2DShadow uShS;
float shT(highp sampler2DShadow m,highp vec2 p,highp float z){return textureLod(m,vec3(p,z),0.);}
float shPcf(highp sampler2DShadow m,highp vec2 p,highp float z,float n){${TAP[c.taps]}}
${c.dn ? 'uniform highp sampler2DShadow uShD;uniform highp mat4 uShW;uniform highp vec4 uShA,uShB;' : ''}
float getShadow(highp sampler2DShadow m,vec2 size,float k,float bias,float radius,vec4 c){
 // 遠處淡掉，也省下取樣
 float f=k*(1.-smoothstep(uShF.x,uShF.y,length(vViewPosition)));if(f<.004)return 1.;
 #ifdef SH_FOLK
 f*=.6;
 #endif
 highp vec4 p=vec4(c.xyz,1.);vec2 e=abs(p.xy-.5);float s=1.;
 if(max(e.x,e.y)<.497){
  // 混合時先看比重大的那張；全亮或全暗的地方兩張一樣，不必再看另一張。
  // 只取一次樣的畫質邊緣太硬，這樣判斷會漏，換主圖的那一刻看得到跳動，所以混合期間兩張都看
  if(uShF.z>=.5){s=shPcf(m,p.xy,p.z+bias,size.x);if(uShF.z<1.${EDGE(c)}){highp vec3 o=(uShO*p).xyz;s=mix(shPcf(uShS,o.xy,o.z+bias,size.x),s,uShF.z);}}
  else{highp vec3 o=(uShO*p).xyz;s=shPcf(uShS,o.xy,o.z+bias,size.x);if(true${EDGE(c)})s=mix(s,shPcf(m,p.xy,p.z+bias,size.x),uShF.z);}
 }
 #ifndef SH_FOLK
 ${c.dn ? `if(s>0.){highp vec3 d=(uShW*p).xyz;if(all(lessThan(abs(d.xy-uShA.xy),uShA.zw))||all(lessThan(abs(d.xy-uShB.xy),uShB.zw)))s=min(s,shPcf(uShD,d.xy,d.z+bias,${c.dn}.));}` : ''}
 #endif
 return 1.-f*(1.-s);}
#endif`;

// ---- 顯示卡資源：只有深度的繪製目標
function depthTarget(n, R) {
  const t = new T.DepthTexture(n, n, T.UnsignedShortType);
  t.magFilter = t.minFilter = T.LinearFilter;
  t.compareFunction = T.LessEqualCompare;
  t.needsUpdate = true;
  rn.initTexture(t);
  const f = gl.createFramebuffer(),
    rt = new T.WebGLRenderTarget(n, n, {depthBuffer: false});
  rn.state.bindFramebuffer(gl.FRAMEBUFFER, f);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, rn.properties.get(t).__webglTexture, 0);
  gl.drawBuffers([gl.NONE]);
  gl.readBuffer(gl.NONE);
  rn.state.bindFramebuffer(gl.FRAMEBUFFER, null);
  rn.setRenderTargetFramebuffer(rt, f);
  // r、u、s 是光的右、上、朝太陽；(x,y,z) 是中心在這組座標裡的位置；(cx,cz) 是一公尺高的東西影子落在多遠
  return {
    t,
    rt,
    n,
    R,
    ok: false,
    r: V3(),
    u: V3(),
    s: V3(0, 1, 0),
    p: V3(),
    x: 0,
    y: 0,
    z: 0,
    cx: 0,
    cz: 0,
    m: new T.Matrix4(),
    m01: new T.Matrix4()
  };
}
/** 接到繪圖器上：從此 three.js 內建的影子流程由這裡接手 */
export function initShadow(r, scene, light, q) {
  rn = r;
  gl = rn.getContext();
  root = scene;
  sun = light;
  C = {...(CFG[q] || CFG.mid)};
  C.n = Math.min(C.n, rn.capabilities.maxTextureSize);
  T.ShaderChunk.shadowmap_pars_fragment = chunk(C);
  UN.uShF.value.set(C.f0, C.f1, 1, 0);
  cam = new T.OrthographicCamera();
  cam.matrixAutoUpdate = cam.matrixWorldAutoUpdate = false;
  sun.castShadow = true;
  sun.shadow.mapSize.set(C.n, C.n);
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.04;
  hook();
  rn.domElement.addEventListener('webglcontextrestored', hook); // 顯示卡重啟後 three 會換掉整個 shadowMap，深度圖也都不見了
}
function hook() {
  front = depthTarget(C.n, C.R);
  back = depthTarget(C.n, C.R);
  if (C.dn) dyn = depthTarget(C.dn, C.dR);
  UN.uShS.value = back.t;
  UN.uShD.value = dyn?.t;
  sun.shadow.map = {texture: front.t, dispose() {}};
  rn.shadowMap.enabled = true;
  rn.shadowMap.render = render;
}
// 光的座標。上方固定取世界的 Z 軸：太陽由東向西走時，圖面幾乎不轉
const BIAS01 = new T.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
function aim(o, s, p) {
  const l = Math.hypot(s.x, s.y),
    t = (2 * o.R) / o.n,
    R = o.R,
    {r, u} = o;
  o.s.copy(s);
  r.set(-s.y / l, s.x / l, 0);
  u.crossVectors(s, r);
  o.p.copy(p);
  o.x = Math.round(p.dot(r) / t) * t; // 對齊紋素：只是換中心時，同一個東西畫出來的影子一模一樣
  o.y = Math.round(p.dot(u) / t) * t;
  o.z = p.dot(s);
  o.cx = s.x / s.y;
  o.cz = s.z / s.y;
  o.m.set(r.x / R, r.y / R, r.z / R, -o.x / R, u.x / R, u.y / R, u.z / R, -o.y / R, -s.x / DZ, -s.y / DZ, -s.z / DZ, o.z / DZ, 0, 0, 0, 1);
  o.m01.multiplyMatrices(BIAS01, o.m);
}

// ---- 重畫靜態圖
function start(s, p) {
  aim(back, s, p);
  back.ok = false;
  job = {first: true};
  const {r, u, x, y, z, cx, cz} = back,
    lim = C.R,
    ch = Math.hypot(cx, cz),
    hx = ch ? -cx / ch : 0,
    hz = ch ? -cz / ch : 0;
  near(p.x, p.z, Math.min(110, lim + ch * 14), (S, i) => {
    const o = i * 4,
      X = S.P[o],
      Y = S.P[o + 1],
      Z = S.P[o + 2],
      R = S.P[o + 3];
    if (Math.abs(X * r.x + Y * r.y - x) > lim + R || Math.abs(X * u.x + Y * u.y + Z * u.z - y) > lim + R) return;
    const w = X * s.x + Y * s.y + Z * s.z - z;
    if (w < -DZ - R || w > DZ + R) return;
    // 影子從底部往背光的方向延伸；整條都離玩家太遠、已經淡掉的就不必畫
    const dx = X - p.x,
      dz = Z - p.z,
      d = Math.hypot(dx, dz),
      t = Math.min(ch * (2 * R + 6), Math.max(0, -(dx * hx + dz * hz)));
    if (Math.hypot(dx + hx * t, dz + hz * t) > C.f1 + 20 + R || S.move?.()) return;
    for (const e of S.lv) if (d >= e.a && d < e.b) for (const k of e.k) k.q.push(S, i);
  });
}
// 一次送出 C.slice 個頂點左右，沒畫完的下一幀繼續；all 表示當場畫完。畫完回傳 true
function slice(all) {
  const st = shadow.stat;
  let left = all ? 1e9 : C.slice,
    more = true;
  while (more && left > 0) {
    more = false;
    for (const L of kinds.values())
      for (const k of L) {
        k.im.visible = false;
        const rest = k.q.length / 2 - k.at;
        if (rest <= 0) continue;
        if (left <= 0) {
          more = true;
          continue;
        }
        const n = Math.min(rest, k.cap, Math.max(1, Math.floor(left / k.v))),
          a = k.im.instanceMatrix,
          A = a.array;
        for (let i = 0; i < n; i++) {
          const S = k.q[(k.at + i) * 2],
            j = k.q[(k.at + i) * 2 + 1] * 16;
          for (let c = 0; c < 16; c++) A[i * 16 + c] = S.M[j + c];
        }
        a.clearUpdateRanges();
        a.addUpdateRange(0, n * 16);
        a.needsUpdate = true;
        k.im.count = n;
        k.im.visible = true;
        k.at += n;
        left -= n * k.v;
        st.sta += n * k.v;
        st.staCalls++;
        if (n < rest) more = true;
        else k.q.length = k.at = 0;
      }
    cam.projectionMatrix.copy(back.m);
    rn.setRenderTarget(back.rt);
    if (job.first) rn.clear(false, true, false);
    job.first = false;
    rn.render(stage, cam);
  }
  if (more) return false;
  [front, back] = [back, front];
  front.ok = true;
  sun.shadow.map.texture = front.t;
  sun.shadow.matrix.copy(front.m01);
  UN.uShS.value = back.t;
  job = null;
  st.jobs++;
  return true;
}
const want = V3(),
  at = V3(),
  vel = {x: 0, z: 0, cx: 0, cz: 0};
function plan() {
  const s = U.uSun.value,
    p = sun.target.position,
    f = front,
    cx = s.x / s.y,
    cz = s.z / s.y,
    q = HREF * s.y, // 換算成影子圖上的公尺數：太陽低時影子拉長，邊緣也跟著糊，可以走多一點
    unit = (2 * C.R) / C.n,
    slack = C.R - C.f1,
    mv = f.ok ? Math.hypot(p.dot(f.r) - f.x, p.dot(f.u) - f.y) : 1e9;
  // 日月交接時光源會瞬間換邊，前後把影子淡掉
  sun.shadow.intensity = shadow.on ? sm(0.152, 0.21, s.y) : 0;
  if (!shadow.on) return;
  const dx = cx - vel.cx,
    dz = cz - vel.cz,
    l = Math.hypot(dx, dz);
  vel.cx = cx;
  vel.cz = cz;
  vel.x = l > 1e-9 && l * q < unit * 4 ? dx / l : 0;
  vel.z = l > 1e-9 && l * q < unit * 4 ? dz / l : 0;
  if (!f.ok || mv > slack + 3 || Math.hypot(cx - f.cx, cz - f.cz) * q > unit * 8 || !shadow.cache) {
    // 剛開始、瞬間移動或時間跳動：當場畫完，不混合
    if (job) for (const L of kinds.values()) for (const k of L) k.q.length = k.at = 0;
    start(want.copy(s), p);
    slice(true);
    fade = 1;
    return;
  }
  const hurry = mv > slack * 0.55 || dirty;
  if (fade < 1) {
    const a = f.cx - back.cx,
      b = f.cz - back.cz;
    fade = Math.max(fade, ((cx - back.cx) * a + (cz - back.cz) * b) / Math.max(1e-12, a * a + b * b));
    if (hurry) fade += 0.07;
    if (fade > 0.996) fade = 1;
  }
  if (!job && fade === 1 && (hurry || Math.hypot(cx - f.cx, cz - f.cz) * q > unit * 0.02)) {
    dirty = false;
    // 時間停著的時候沿用原來的方向，換上去完全看不出來
    if (vel.x || vel.z) want.set(cx + (vel.x * C.step * unit) / q, 1, cz + (vel.z * C.step * unit) / q).normalize();
    else want.copy(f.s);
    at.copy(p).sub(f.p).multiplyScalar(0.35);
    if (at.length() > slack * 0.4) at.setLength(slack * 0.4);
    start(want, at.add(p));
    return; // 挑選和繪製分在不同幀，才不會擠在一起
  }
  if (job && slice(false)) fade = front.s.equals(back.s) ? 1 : 0;
}

// ---- 會動的角色
const list = [],
  crowd = new T.Scene(),
  v = V3(),
  ball = new T.Sphere(),
  A0 = [0, 0, 0, 0], // 主角的範圍
  B0 = [0, 0, 0, 0]; // 其他人的範圍
crowd.matrixWorldAutoUpdate = false;
// 第一次看到一個物件：有沒有會投影的部分。角色順便改成走進樹蔭、屋簷下會變暗
// （只看靜態圖，不看角色圖：自己的手臂影子落在自己身上容易出現髒點；也不要暗到看不清楚臉）
const casts = o => {
  let k = 0;
  o.traverse(m => {
    if (m.isMesh && m.castShadow) k = 1;
  });
  if (k && o.userData.parts)
    o.traverse(m => {
      if (!m.isMesh || !m.material.isMeshToonMaterial) return;
      m.receiveShadow = true;
      if (m.material.defines?.SH_FOLK) return;
      m.material.defines = {...m.material.defines, SH_FOLK: 1};
      m.material.needsUpdate = true;
    });
  return k;
};
// 影子沿著光線落下，所以角色在光的座標裡佔的範圍，就是影子會出現的範圍
function grow(b, m) {
  if (!m.frustumCulled) {
    b[0] = b[1] = -1e9;
    b[2] = b[3] = 1e9;
    return true;
  }
  const s = m.boundingSphere || m.geometry.boundingSphere || (m.geometry.computeBoundingSphere(), m.geometry.boundingSphere),
    {center: c, radius: r} = ball.copy(s).applyMatrix4(m.matrixWorld),
    x = c.dot(dyn.r) - dyn.x,
    y = c.dot(dyn.u) - dyn.y;
  if (Math.abs(x) > C.dR + r || Math.abs(y) > C.dR + r) return false;
  b[0] = Math.min(b[0], x - r);
  b[1] = Math.min(b[1], y - r);
  b[2] = Math.max(b[2], x + r);
  b[3] = Math.max(b[3], y + r);
  return true;
}
function walk(o, lod, b) {
  if (!o.visible) return;
  if (o.isMesh && o.castShadow && !lod?.includes(o) && grow(b, o)) list.push(o);
  for (const c of o.children) walk(c, lod, b);
}
// 範圍換成貼圖座標的中心與半寬，外加濾波的寬度
function rect(o, b) {
  const R = C.dR,
    e = (8 * R) / C.dn;
  if (b[0] > b[2]) return o.set(0, 0, 0, 0);
  const x0 = Math.max(-R, b[0] - e),
    y0 = Math.max(-R, b[1] - e),
    x1 = Math.min(R, b[2] + e),
    y1 = Math.min(R, b[3] + e);
  return o.set((x0 + x1) / 4 / R + 0.5, (y0 + y1) / 4 / R + 0.5, (x1 - x0) / 4 / R, (y1 - y0) / 4 / R);
}
function people() {
  const p = sun.target.position,
    n = C.dn,
    st = shadow.stat;
  aim(dyn, U.uSun.value, p);
  list.length = 0;
  A0[0] = A0[1] = B0[0] = B0[1] = 1e9;
  A0[2] = A0[3] = B0[2] = B0[3] = -1e9;
  for (const o of root.children) {
    const k = o._sh ?? (o._sh = casts(o));
    if (!k || !o.visible || (o._mv && !o._mv())) continue;
    const u = o.userData,
      e = o.matrixWorld.elements,
      d = Math.hypot(e[12] - p.x, e[14] - p.z),
      b = d < 2.2 && u.parts ? A0 : B0;
    if (u.parts || o.isMesh) {
      v.set(e[12], e[13], e[14]);
      if (Math.abs(v.dot(dyn.r) - dyn.x) > C.dR + 5 || Math.abs(v.dot(dyn.u) - dyn.y) > C.dR + 5) continue;
    }
    // 影子看不出細節：主角用第 C.lod 級，其他人用最簡單的
    const m = u.lod?.[Math.min(u.lod.length - 1, Math.max(b === A0 ? C.lod : 2, u.lv))];
    if (m && !m.visible) m.updateMatrixWorld(true); // 收起來的那一級，矩陣平常不更新（見 matrices.js）
    if (m && grow(b, m)) list.push(m);
    walk(o, u.lod, b);
  }
  const a = rect(UN.uShA.value, A0),
    b = rect(UN.uShB.value, B0);
  if (!list.length) return;
  // 只清、只畫有角色的那一塊。取影子時會往外多讀兩格，所以四周多清三格，免得讀到上一幀留下的東西
  const g = 3,
    X = Math.max(0, Math.floor(Math.min(a.z ? a.x - a.z : 1, b.z ? b.x - b.z : 1) * n) - g),
    Y = Math.max(0, Math.floor(Math.min(a.z ? a.y - a.w : 1, b.z ? b.y - b.w : 1) * n) - g);
  dyn.rt.scissorTest = true;
  dyn.rt.scissor.set(
    X,
    Y,
    Math.max(1, Math.min(n, Math.ceil(Math.max(a.x + a.z, b.x + b.z) * n) + g) - X),
    Math.max(1, Math.min(n, Math.ceil(Math.max(a.y + a.w, b.y + b.w) * n) + g) - Y)
  );
  for (const m of list) {
    m._m = m.material;
    m._v = m.visible;
    m.material = depthMat(m.material, m.isSkinnedMesh);
    m.visible = true;
    st.dyn += m.geometry.attributes.position.count;
    st.dynCalls++;
  }
  crowd.children = list;
  cam.projectionMatrix.copy(dyn.m);
  try {
    rn.setRenderTarget(dyn.rt);
    // 上一幀的內容用不到，也沒有人會看範圍外面：先說一聲，分塊式顯示卡就不必把整張讀回來
    gl.invalidateFramebuffer(gl.FRAMEBUFFER, [gl.DEPTH_ATTACHMENT]);
    rn.clear(false, true, false);
    rn.render(crowd, cam);
  } finally {
    for (const m of list) {
      m.material = m._m;
      m.visible = m._v;
    }
  }
}

/** 第一次畫之前先整理好誰會投影、角色的材質也定案，warm.js 編譯的著色器才會是最後真正用的 */
export function readyShadow() {
  if (waiting()) {
    buildCasters(root, C.near);
    front.ok = false;
  }
  for (const o of root.children) o._sh ??= casts(o);
}

/** 進遊戲前把每種影子材質、幾何都畫一次，之後不會因為編譯而頓一下 */
export function warmShadow() {
  const L = [],
    seen = new Set(),
    ac = rn.autoClear;
  busy = true;
  rn.autoClear = false;
  try {
    for (const K of kinds.values())
      for (const k of K) {
        k.im.count = 1;
        k.im.visible = true;
      }
    cam.projectionMatrix.copy(front.m);
    rn.setRenderTarget(back.rt);
    rn.render(stage, cam);
    root.traverse(m => {
      if (!C.dn || !m.isMesh || !m.castShadow || m.isInstancedMesh || m.isBatchedMesh) return;
      const d = depthMat(m.material, m.isSkinnedMesh),
        k = d.uuid;
      if (seen.has(k)) return;
      seen.add(k);
      L.push([m, m.material, d]);
    });
    for (const [m, , d] of L) m.material = d;
    crowd.children = L.map(e => e[0]);
    rn.render(crowd, cam);
  } finally {
    for (const [m, o] of L) m.material = o;
    for (const K of kinds.values()) for (const k of K) k.im.visible = false;
    rn.autoClear = ac;
    rn.setRenderTarget(null);
    busy = false;
  }
}

// ---- 取代 WebGLShadowMap.render：主畫面開始畫之前被呼叫，這時所有矩陣都已更新
const inv = new T.Matrix4();
function render(lights, scene) {
  if (busy || scene !== root || !lights.length) return;
  busy = true;
  const rt = rn.getRenderTarget(),
    ac = rn.autoClear,
    so = rn.sortObjects,
    st = shadow.stat;
  rn.autoClear = rn.sortObjects = false;
  st.dyn = st.dynCalls = st.sta = st.staCalls = 0;
  try {
    if (waiting()) {
      buildCasters(root, C.near);
      front.ok = false;
    }
    plan();
    if (shadow.on) {
      if (C.dn && tick++ % shadow.every === 0) people();
      inv.copy(front.m01).invert();
      UN.uShF.value.z = fade;
      if (fade < 1) UN.uShO.value.multiplyMatrices(back.m01, inv);
      if (C.dn) UN.uShW.value.multiplyMatrices(dyn.m01, inv);
    }
  } finally {
    rn.autoClear = ac;
    rn.sortObjects = so;
    rn.setRenderTarget(rt);
    busy = false;
  }
}
