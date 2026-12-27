// 效能數據：設定裡打開，或網址加 ?perf。用來在真的手機上量 FPS、繪製量，以及玩久了有沒有變慢
import {el} from './ui.js';
import {LADDER} from './pace.js';
import {shadow} from './shadow.js';
import {out as view} from './upscale.js';
let box = null,
  out = null,
  rows = [],
  cur = [],
  t0 = 0,
  hold = 0,
  info = {};
const avg = a => a.reduce((s, x) => s + x, 0) / (a.length || 1),
  fps = a => (a.length ? 1000 / avg(a) : 0),
  low = a => {
    const s = [...a].sort((x, y) => y - x).slice(0, Math.max(1, Math.ceil(a.length * 0.01)));
    return 1000 / avg(s);
  };
/** 顯示卡計時：有 EXT_disjoint_timer_query_webgl2 才量得到（桌機的 Chrome 多半有，手機幾乎沒有），沒有就什麼都不做 */
export function gpuTimer(gl) {
  const e = gl.getExtension('EXT_disjoint_timer_query_webgl2'),
    wait = [],
    pool = [];
  let now = null,
    ms;
  return {
    has: !!e,
    begin() {
      if (!e || now || wait.length > 3) return;
      now = pool.pop() || gl.createQuery();
      gl.beginQuery(e.TIME_ELAPSED_EXT, now);
    },
    end() {
      if (!now) return;
      gl.endQuery(e.TIME_ELAPSED_EXT);
      wait.push(now);
      now = null;
    },
    /** 最近一次的結果（毫秒），還沒有就是 undefined */
    read() {
      if (!e) return undefined;
      const bad = gl.getParameter(e.GPU_DISJOINT_EXT);
      while (wait.length && (bad || gl.getQueryParameter(wait[0], gl.QUERY_RESULT_AVAILABLE))) {
        if (!bad) ms = gl.getQueryParameter(wait[0], gl.QUERY_RESULT) / 1e6;
        pool.push(wait.shift());
      }
      return ms;
    }
  };
}
export const perfOn = () => !!box;
export function perfToggle(on) {
  if (!on) {
    box?.remove();
    box = null;
    return;
  }
  if (box) return;
  rows = [];
  cur = [];
  t0 = performance.now();
  box = el('div');
  box.id = 'perf';
  out = el('pre');
  const b = el('button', '', '複製數據');
  b.onclick = async () => {
    const s = report();
    try {
      await navigator.clipboard.writeText(s);
      b.textContent = '已複製';
    } catch (e) {
      const a = el('textarea');
      a.value = s;
      box.append(a);
      a.select();
      b.textContent = '請長按複製';
    }
    setTimeout(() => (b.textContent = '複製數據'), 2500);
  };
  box.append(out, b);
  document.body.append(box);
}
// 每分鐘記一筆，才看得出有沒有因為發熱而降速
export function perfTick(ms, rn, q, pace) {
  if (!box || ms > 1000 || document.hidden) return;
  cur.push(ms);
  const now = performance.now(),
    r = rn.info.render;
  const st = shadow.stat;
  info = {
    tri: r.triangles,
    call: r.calls,
    sh: st.dyn + st.sta,
    q,
    w: view.w,
    h: view.h,
    W: rn.domElement.width,
    H: rn.domElement.height,
    i: pace.i,
    hz: 1000 / pace.T,
    to: 1000 / pace.target
  };
  if (now - t0 > (rows.length + 1) * 60000) {
    rows.push({f: fps(cur), l: low(cur), ...info});
    cur = [];
  }
  if (now - hold < 500) return;
  hold = now;
  const c = cur.slice(-180),
    s = ((now - t0) / 1000) | 0,
    a = rows[0],
    z = rows.at(-1);
  out.textContent =
    `FPS ${fps(c).toFixed(0)}　最慢 1% ${low(c).toFixed(0)}\n每幀 ${avg(c).toFixed(1)} ms\n繪製 ${info.call} 次　三角形 ${(info.tri / 1e4).toFixed(1)} 萬　影子頂點 ${(info.sh / 1e3).toFixed(0)} 千\n場景 ${info.w}×${info.h} → 畫面 ${info.W}×${info.H}\n螢幕 ${info.hz.toFixed(0)} Hz，目標 ${info.to.toFixed(0)} FPS，退讓 ${info.i}／${LADDER.length - 1}\n已量 ${(s / 60) | 0} 分 ${s % 60} 秒` +
    (rows.length > 1 ? `\n第 1 分鐘 ${a.f.toFixed(0)}，最近 ${z.f.toFixed(0)} FPS` : '');
}
function report() {
  return [
    '《霧里薛》效能數據',
    navigator.userAgent,
    `畫質 ${info.q}，畫面 ${info.W}×${info.H}，螢幕 ${info.hz.toFixed(0)} Hz`,
    '分鐘,平均FPS,最慢1%FPS,繪製次數,三角形,場景解析度,目標FPS,退讓',
    ...rows.map((r, i) => [i + 1, r.f.toFixed(1), r.l.toFixed(1), r.call, r.tri, r.w + '×' + r.h, r.to.toFixed(0), r.i].join(',')),
    cur.length
      ? ['進行中', fps(cur).toFixed(1), low(cur).toFixed(1), info.call, info.tri, info.w + '×' + info.h, info.to.toFixed(0), info.i].join(',')
      : ''
  ].join('\n');
}
