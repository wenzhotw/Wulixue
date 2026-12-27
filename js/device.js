// 第一次進遊戲時依裝置挑畫質；玩家自己選過就不會走到這裡。
// 先看顯示卡名稱、記憶體、核心數，再用和遊戲差不多重的著色器實際畫一小段，估計每種畫質一幀要多久。
// 遊戲開始後還有 pace.js 依真正的幀時間調整，所以這裡只要挑對檔位，不必很準
const VS = '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,0.,1.);}',
  FS = `#version 300 es
precision highp float;uniform sampler2D t;uniform float s;out vec4 o;
void main(){vec2 u=gl_FragCoord.xy*.0113+s;vec4 a=vec4(0.);for(int i=0;i<16;i++){a+=texture(t,u+a.xy*.02);u=u.yx*1.13+.37;}o=a*.0625;}`,
  TAPS = 16;
/** 每毫秒做得了幾百萬次貼圖取樣；量不出來回傳 0 */
function fill(gl) {
  const sh = (k, src) => {
      const s = gl.createShader(k);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    },
    p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, VS));
  gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return 0;
  gl.useProgram(p);
  const n = 256,
    d = new Uint8Array(n * n * 4).map((_, i) => (i * 7919) % 251);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  const px = new Uint8Array(4),
    at = gl.getUniformLocation(p, 's'),
    // 讀回一點，逼顯示卡把前面的都做完，時間才量得到
    go = k => {
      const t = performance.now();
      for (let i = 0; i < k; i++) {
        gl.uniform1f(at, i * 0.17);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      return performance.now() - t;
    },
    M = (gl.drawingBufferWidth * gl.drawingBufferHeight * TAPS) / 1e6;
  gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
  go(1); // 第一次含編譯，不算
  let k = 1,
    t = go(1);
  // 太快量不準就加倍，總共不超過四分之一秒
  while (t < 12 && k < 64) t = go((k *= 2));
  if (t < 60) t = Math.min(t, go(k));
  return (k * M) / Math.max(t, 0.05);
}
/** 每種畫質：場景的像素倍率、平均每像素大約幾次貼圖取樣（含重疊） */
const COST = {mid: [1.25, 50], high: [1.75, 72]};
export function guess(touch) {
  const nav = navigator,
    mem = nav.deviceMemory || 0,
    cores = nav.hardwareConcurrency || 0,
    why = {mem, cores, gpu: '', fill: 0, mid: 0, high: 0};
  let q = 'mid',
    gl = null;
  try {
    const c = document.createElement('canvas');
    c.width = c.height = 512;
    gl = c.getContext('webgl2', {antialias: false, depth: false, powerPreference: 'high-performance'});
    if (!gl) return {q: 'low', why};
    const e = gl.getExtension('WEBGL_debug_renderer_info');
    why.gpu = String(gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
    if (/swiftshader|llvmpipe|software|basic render/i.test(why.gpu)) return {q: 'low', why};
    why.fill = fill(gl);
  } catch (e) {
  } finally {
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  }
  if (why.fill > 0) {
    // 還沒顯示出來的頁框，寬高會是 0，改用螢幕的
    const area = innerWidth * innerHeight || screen.width * screen.height;
    // 估計一幀要幾毫秒。解析度還會自動往下調，所以估到目標的一倍半左右仍然可以用
    for (const k in COST) {
      const pr = Math.min(devicePixelRatio || 1, COST[k][0]);
      why[k] = ((area * pr * pr * COST[k][1]) / 1e6 / why.fill) * 1.3;
    }
    q = why.high < (touch ? 6 : 14) ? 'high' : why.mid < 25 ? 'mid' : 'low';
  } else q = touch ? 'mid' : 'high';
  // 名稱已知偏弱的手機顯示卡、記憶體小的裝置，往下壓一檔
  if (/Mali-(4|T|G31|G5[127])|Adreno[^0-9]*(3|4|5)\d\d|Adreno[^0-9]*6(0\d|1[0-2])|PowerVR (Rogue )?G[E6]/i.test(why.gpu) && q === 'high') q = 'mid';
  if (mem && mem <= 2) q = 'low';
  else if (((mem && mem <= 4) || (cores && cores <= 4)) && q === 'high') q = 'mid';
  return {q, why};
}
