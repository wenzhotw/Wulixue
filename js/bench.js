// 測速：自動走九個地點各轉一圈，再把幾種設定各畫一小段來比較，最後給一張看得懂的表。
// 從設定裡按「測速」，或在網址後面加 ?bench。全程不到 90 秒，隨時可以停；不寫存檔，結束後回到原來的地方。
//
// 兩種量法：
// 一、照平常玩的方式跟著螢幕更新畫，量到的是幀率，會被螢幕的 60 Hz 擋住，所以只看得出「夠不夠」。
// 二、每畫一張就讀回一點，逼顯示卡做完才畫下一張，量到的是一張到底要幾毫秒。比較設定用這種，手機沒有計時擴充也量得到。
import {el} from './ui.js';

const NAME = {low: '順暢', mid: '標準', high: '精緻'};
// 名稱、x、z、面向、時辰
const SPOTS = [
  ['渡口望木柵', -97, -62, 4.3, 9.5],
  ['市集', -84, -20, 0.4, 9.5],
  ['木柵庄', -180, -110, 2.2, 10],
  ['公館', 58, -92, 1.2, 10],
  ['樟湖林', -20, 284, 2.8, 11],
  ['指南宮', 146, 35, -1.7, 10],
  ['貓空溪床', 350, 232, -2.2, 12],
  ['猴山頂望谷', 372, 60, -1.9, 10],
  ['草地夜', -52, -128, 2, 20.5]
];
const LAPS = 2100, // 每個地點轉一圈的時間
  EACH = 750, // 每種設定在每個比較地點畫多久
  LIMIT = 76000; // 不管多慢，到這裡就不再開始新的項目
const avg = a => a.reduce((s, x) => s + x, 0) / (a.length || 1),
  pct = (a, p) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))],
  // 最慢百分之一的平均，換算成幀率；樣本少的時候至少取一張
  low1 = a => 1000 / avg([...a].sort((x, y) => y - x).slice(0, Math.max(1, Math.ceil(a.length * 0.01)))),
  raf = () => new Promise(r => requestAnimationFrame(r)),
  f0 = x => (Number.isFinite(x) ? x.toFixed(0) : '—'),
  f1 = x => (Number.isFinite(x) ? x.toFixed(1) : '—');

const css = `body.bench #hud,body.bench #title,body.bench #toast,body.bench #perf{display:none!important}
#bn{position:fixed;left:0;right:0;margin:0 auto;width:fit-content;top:calc(var(--t) + 10px);z-index:40;background:#f3ead6f0;color:var(--ink);border-radius:5px 16px 6px 14px;padding:8px 12px 8px 18px;display:flex;gap:14px;align-items:center;max-width:94vw;box-shadow:0 2px 10px #0004;font-size:16px;line-height:1.35}
#bn i{display:block;height:4px;background:#26221d2b;border-radius:2px;margin-top:5px;overflow:hidden}#bn i::after{content:"";display:block;height:100%;width:var(--p,0%);background:var(--red)}
#bn button{min-height:44px;padding:0 16px;background:var(--ink);color:var(--paper);border-radius:4px 11px 5px 10px;white-space:nowrap}
#bp{z-index:41}#bp .in{max-width:760px;margin:0 auto;padding:12px 2px 40px}#bp .say{font-size:19px;line-height:1.6;border-left:4px solid var(--red);padding:2px 0 2px 14px;margin:6px 0 14px}#bp .say b{font-family:"Noto Serif TC","Songti TC",serif}
#bp h3{font-size:19px;margin:22px 0 4px}#bp p{margin:4px 0;font-size:15.5px;line-height:1.6}#bp table{width:100%;border-collapse:collapse;font-size:15.5px;font-variant-numeric:tabular-nums}
#bp th,#bp td{padding:6px 4px;border-bottom:1px solid #26221d26;text-align:right;white-space:nowrap}#bp th:first-child,#bp td:first-child{text-align:left;white-space:normal}#bp th{font-weight:400;color:#26221dbb;font-size:14px}
#bp td.bad{color:var(--red);font-weight:700}#bp .bar{width:26%;min-width:56px}#bp .bar i{display:block;height:10px;border-radius:2px;background:var(--blue)}#bp .bar.up i{background:var(--red)}
#bp .go{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}#bp .go button{min-height:46px;padding:4px 18px;background:var(--paper2);border-radius:4px 12px 5px 11px}#bp .go .main{background:var(--ink);color:var(--paper)}
#bp textarea{width:100%;height:150px;font:13px/1.5 monospace;user-select:text;-webkit-user-select:text;background:#fff8;border:1px solid #26221d44;padding:8px;touch-action:auto}`;

/** g 是 main.js 給的操作介面（見 main.js 的 lab） */
export async function runBench(g) {
  if (g.on) return;
  if (!document.querySelector('#bench-css')) {
    const s = el('style', '', css);
    s.id = 'bench-css';
    document.head.append(s);
  }
  const leave = g.enter(),
    t0 = performance.now(),
    bar = el('div'),
    say = el('div'),
    txt = el('span'),
    prog = el('i'),
    stop = el('button', '', '停止');
  let quit = '';
  bar.id = 'bn';
  say.append(txt, prog);
  bar.append(say, stop);
  document.body.append(bar);
  document.body.classList.add('bench');
  stop.onclick = () => (quit = '已停止');
  const hid = () => document.hidden && (quit = '測速中切到別的畫面，數字會不準，已經停下來。可以再測一次'),
    lost = () => (quit = '顯示卡中斷了，請重新整理頁面');
  document.addEventListener('visibilitychange', hid);
  g.rn.domElement.addEventListener('webglcontextlost', lost);
  // 測速要一分多鐘，中間都沒有人碰螢幕，請手機先不要自動鎖定
  const awake = navigator.wakeLock?.request('screen').catch(() => null);
  const over = () => performance.now() - t0 > LIMIT,
    show = (s, p) => {
      txt.textContent = `測速中：${s}`;
      prog.style.setProperty('--p', (p * 100).toFixed(0) + '%');
    },
    // 站到指定地點，先空跑幾步讓鏡頭和影子就位
    stand = s => {
      g.pose(s[1], s[2], s[3], s[4]);
      for (let i = 0; i < 8; i++) g.tick(0.03, false);
      g.pose(s[1], s[2], s[3], s[4]);
      g.tick(0.016, true);
    },
    res = {q: g.q, at: new Date(), laps: [], cmp: [], hz: 0, late: false};
  try {
    // 先量螢幕更新率：什麼都不畫
    const V = [];
    let p = await raf();
    for (let i = 0; i < 24; i++) {
      const n = await raf();
      V.push(n - p);
      p = n;
    }
    const T = pct(V, 0.4);
    res.hz = 1000 / T;
    const div = Math.max(1, Math.round(1000 / T / 60));
    res.want = 1000 / (T * div);

    // ---- 一、實際走一圈
    g.preset({});
    for (let k = 0; k < SPOTS.length && !quit && !over(); k++) {
      const s = SPOTS[k];
      show(`${s[0]}（${k + 1}／${SPOTS.length}）`, (k / SPOTS.length) * 0.45);
      stand(s);
      for (let i = 0; i < 6; i++) await raf();
      const iv = [],
        cpu = [],
        gpu = [];
      let last = await raf(),
        a = 0;
      const b = last;
      while (last - b < LAPS && !quit) {
        const n = await raf();
        if (n - last < (div - 0.5) * T) continue;
        const d = n - last;
        last = n;
        a = Math.min(1, (n - b) / LAPS);
        g.pose(s[1], s[2], s[3] + a * Math.PI * 2, s[4]);
        const c = performance.now();
        g.gpu.begin();
        g.tick(Math.min(d / 1000, 0.05), true);
        g.gpu.end();
        cpu.push(performance.now() - c);
        const m = g.gpu.read();
        if (m != null) gpu.push(m);
        iv.push(d);
      }
      if (iv.length > 2 && !quit) {
        iv.shift(); // 第一張含就位
        res.laps.push({
          n: s[0],
          fps: 1000 / avg(iv),
          low: low1(iv),
          ms: pct(iv, 0.5),
          cpu: pct(cpu, 0.5),
          gpu: gpu.length ? pct(gpu, 0.5) : NaN,
          call: g.rn.info.render.calls,
          tri: g.rn.info.render.triangles
        });
      }
    }

    // ---- 二、設定比較：同樣的三個地點、同樣轉一圈
    const px = new Uint8Array(4),
      gl = g.gl,
      base = g.baseK,
      full = g.out.k,
      // 照重要性排：裝置太慢、時間不夠時，後面的就不測了。顯示時再照 no 排回來
      C = [
        [0, '現在的設定', {}],
        [5, '場景解析度 60%', {k: base * 0.6}],
        [8, '沒有影子', {shadow: false}],
        [7, '影子不快取，每張重畫', {cache: false}],
        full < 0.98 && [2, '不放大，交給瀏覽器拉大（舊作法）', {flat: true}],
        full < 0.98 && [1, '不放大，整個畫面都畫滿', {k: 1}],
        g.q !== 'low' && [11, '大約等於「順暢」畫質', {k: g.pr('low'), ease: 3, shadow: false}],
        [4, '場景解析度 72%', {k: base * 0.72}],
        [10, '退讓第二級（草減半）', {ease: 2}],
        [9, '房舍器物不合批', {batch: false}],
        [6, '場景 60%，只用一般的拉大', {k: base * 0.6, mode: 1}],
        [3, '場景解析度 85%', {k: base * 0.85}]
      ].filter(Boolean),
      W = [SPOTS[2], SPOTS[6], SPOTS[0]];
    for (let i = 0; i < C.length && !quit; i++) {
      const [no, n, o] = C[i],
        ms = [];
      if (over()) {
        res.late = true;
        break;
      }
      for (let w = 0; w < W.length && !quit; w++) {
        show(`${n}（${i + 1}／${C.length}）`, 0.45 + ((i + w / W.length) / C.length) * 0.55);
        g.preset(o);
        stand(W[w]);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        await raf();
        const s = W[w],
          b = performance.now(),
          L = [];
        // 一次畫一小批就讓出來，畫面上的「停止」才按得到
        while (performance.now() - b < EACH && !quit) {
          const c = performance.now();
          do {
            const t = performance.now();
            g.pose(s[1], s[2], s[3] + ((t - b) / EACH) * Math.PI * 2, s[4]);
            g.tick(1 / 60, true);
            gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
            L.push(performance.now() - t);
          } while (performance.now() - c < 90 && L.length < 400);
          await raf();
        }
        if (L.length) ms.push(pct(L, 0.5));
      }
      if (ms.length === W.length) res.cmp.push({no, n, ms: avg(ms), w: g.out.w, h: g.out.h});
    }
    res.cmp.sort((a, b) => a.no - b.no);
  } catch (e) {
    console.error(e);
    quit = quit || '測速中途出了問題：' + e.message;
  }
  document.removeEventListener('visibilitychange', hid);
  g.rn.domElement.removeEventListener('webglcontextlost', lost);
  awake?.then(w => w?.release());
  bar.remove();
  document.body.classList.remove('bench');
  leave();
  if (quit && res.laps.length < SPOTS.length) {
    note(quit);
    return;
  }
  res.sec = (performance.now() - t0) / 1000;
  panel(g, res, quit);
}
function note(s) {
  const d = el('div'),
    b = el('button', '', '知道了');
  d.id = 'bn';
  d.append(el('div', '', s), b);
  b.onclick = () => d.remove();
  document.body.append(d);
  setTimeout(() => d.remove(), 9000);
}
/** 依結果建議畫質：[檔位, 一句話, 說明] */
function advise(r) {
  const fps = avg(r.laps.map(l => l.fps)),
    low = avg(r.laps.map(l => l.low)),
    I = 1000 / Math.min(62, r.want),
    c =
      r.cmp[0]?.ms ||
      pct(
        r.laps.map(l => l.ms),
        0.5
      ),
    at = k => r.cmp.find(x => x.n.includes(k))?.ms ?? 1e9,
    L = ['low', 'mid', 'high'],
    i = L.indexOf(r.q),
    ok = fps > r.want * 0.95 && low > r.want * 0.6;
  if (ok && c < I * 0.45 && i < 2)
    return [L[i + 1], `還很有餘裕，可以試試「${NAME[L[i + 1]]}」`, `現在一張只要 ${f1(c)} 毫秒，目標是 ${f1(I)} 毫秒以內。`];
  if (ok) return [r.q, `「${NAME[r.q]}」剛剛好`, `平均 ${f0(fps)} FPS，最慢的時候也有 ${f0(low)}。`];
  if (at('72%') < I * 0.95 || at('60%') < I * 0.9)
    return [
      r.q,
      `「${NAME[r.q]}」可以用，遊戲會自動把解析度調低一些`,
      `原本的解析度平均 ${f0(fps)} FPS；降到六、七成之後就跟得上了，邊緣由放大補回來。`
    ];
  if (i) return [L[i - 1], `建議改用「${NAME[L[i - 1]]}」`, `現在平均 ${f0(fps)} FPS，解析度降到六成也還跟不上 60。`];
  return ['low', '這台裝置比較吃力，遊戲會固定在 30 FPS', `平均 ${f0(fps)} FPS。關掉其他分頁、接上電源或讓手機降溫會有幫助。`];
}
function report(g, r, tip) {
  const n = navigator,
    c = r.cmp,
    // 用不同解析度的結果拆出兩部分：和解析度無關的，以及每百萬像素要花的
    P = c.filter(x => /^現在|^場景解析度|都畫滿/.test(x.n)).map(x => [(x.w * x.h) / 1e6, x.ms]),
    flat = c.find(x => x.n.includes('舊作法'));
  let fit = '';
  if (P.length > 2) {
    const mx = avg(P.map(p => p[0])),
      my = avg(P.map(p => p[1])),
      b = P.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / P.reduce((s, p) => s + (p[0] - mx) ** 2, 0);
    fit = `推算：和解析度無關 ${f1(my - b * mx)} ms，每百萬像素 ${f1(b)} ms`;
  }
  if (flat && c[0].no === 0) fit += `${fit && '，'}放大這一步 ${f1(c[0].ms - flat.ms)} ms`;
  return [
    `《霧里薛》測速　${r.at.toISOString().slice(0, 16).replace('T', ' ')} UTC　花了 ${f0(r.sec)} 秒${r.late ? '（時間到，後面幾項沒測）' : ''}`,
    `裝置 ${n.userAgent}`,
    `顯示卡 ${g.gpuName}　計時擴充 ${g.gpu.has ? '有' : '無'}　multi_draw ${g.multi ? '有' : '無'}`,
    `螢幕 ${innerWidth}×${innerHeight} @${devicePixelRatio}　${f0(r.hz)} Hz　記憶體 ${n.deviceMemory || '?'} GB　核心 ${n.hardwareConcurrency || '?'}　觸控 ${n.maxTouchPoints > 0 ? '是' : '否'}`,
    `畫質 ${r.q}　畫布 ${g.rn.domElement.width}×${g.rn.domElement.height}　場景 ${c[0] ? c[0].w + '×' + c[0].h : '?'}　版本 ${g.ver}`,
    `建議 ${tip[0]}：${tip[1]}`,
    '',
    `一、實際走一圈（目標 ${f0(r.want)} FPS）`,
    '地點,平均FPS,最慢1%,中位ms,程式ms,顯示卡ms,繪製,三角形萬',
    ...r.laps.map(l => [l.n, f1(l.fps), f1(l.low), f1(l.ms), f1(l.cpu), f1(l.gpu), l.call, (l.tri / 1e4).toFixed(0)].join(',')),
    '',
    '二、一張要幾毫秒（畫完才畫下一張，不受螢幕更新率影響）',
    '設定,ms,場景解析度',
    ...c.map(x => [x.n, f1(x.ms), x.w + '×' + x.h].join(',')),
    fit
  ].join('\n');
}
function panel(g, r, warn) {
  const tip = advise(r),
    text = report(g, r, tip),
    s = el('section', 'pan'),
    h = el('header'),
    x = el('button', 'x', '回到遊戲'),
    box = el('div', 'scr'),
    d = el('div', 'in'),
    go = el('div', 'go'),
    I = 1000 / Math.min(62, r.want);
  s.id = 'bp';
  x.onclick = () => s.remove();
  h.append(el('h2', '', '測速結果'), x);
  const top = el('div', 'say');
  top.append(el('b', '', tip[1]), el('br'), tip[2]);
  if (warn) top.append(el('br'), warn);
  d.append(top);
  // 複製：剪貼簿不能用（沙盒、舊瀏覽器）時改成可以長按選取的文字框
  const cp = el('button', 'main', '複製結果'),
    fall = () => {
      let a = s.querySelector('textarea');
      if (!a) {
        a = el('textarea');
        a.readOnly = true;
        a.value = text;
        go.after(a);
      }
      a.focus();
      a.select();
      cp.textContent = '請長按下面的文字複製';
    };
  cp.onclick = async () => {
    try {
      await navigator.clipboard.writeText(text);
      cp.textContent = '已複製，貼給我們就可以了';
    } catch (e) {
      fall();
    }
  };
  go.append(cp);
  if (tip[0] !== r.q || g.temp) {
    const b = el('button', '', `改用「${NAME[tip[0]]}」`);
    b.onclick = () => g.choose(tip[0]);
    go.append(b);
  }
  const again = el('button', '', '再測一次');
  again.onclick = () => {
    s.remove();
    runBench(g);
  };
  go.append(again);
  for (const q of ['low', 'mid', 'high'])
    if (q !== r.q) {
      const b = el('button', '', `換成「${NAME[q]}」再測（會重新載入）`);
      b.onclick = () => g.retest(q);
      go.append(b);
    }
  d.append(go);
  const table = (head, rows) => {
    const t = el('table'),
      a = el('tr');
    head.forEach(q => a.append(el('th', '', q)));
    t.append(a);
    for (const q of rows) {
      const b = el('tr');
      q.forEach(c => b.append(c instanceof Node ? c : el('td', c[1] || '', c[0])));
      t.append(b);
    }
    return t;
  };
  d.append(el('h3', '', '實際走一圈'), el('p', '', `每個地點轉一圈。目標是 ${f0(r.want)} FPS，紅字是常常跟不上的地方。`));
  const G = r.laps.some(l => Number.isFinite(l.gpu));
  d.append(
    table(
      ['地點', '平均 FPS', '最慢 1%', '程式', ...(G ? ['顯示卡'] : [])],
      r.laps.map(l => [
        [l.n],
        [f0(l.fps), l.fps < r.want * 0.9 ? 'bad' : ''],
        [f0(l.low), l.low < r.want * 0.5 ? 'bad' : ''],
        [f1(l.cpu) + ' ms'],
        ...(G ? [[f1(l.gpu) + ' ms']] : [])
      ])
    )
  );
  if (r.cmp.length) {
    const m = Math.max(...r.cmp.map(c => c.ms)),
      b0 = r.cmp[0].ms;
    d.append(
      el('h3', '', '換個設定差多少'),
      el('p', '', `一張畫面要幾毫秒，愈短愈好；${f1(I)} 毫秒以內才跟得上 ${f0(1000 / I)} FPS，紅色是超過的。`),
      table(
        ['設定', '每張', '和現在比', ''],
        r.cmp.map((c, i) => {
          const t = el('td', 'bar' + (c.ms > I ? ' up' : '')),
            q = el('i');
          q.style.width = ((c.ms / m) * 100).toFixed(0) + '%';
          t.append(q);
          const k = Math.round((c.ms / b0 - 1) * 100);
          return [[c.n], [f1(c.ms) + ' ms'], [!i ? '' : k > 0 ? `慢 ${k}%` : k < 0 ? `快 ${-k}%` : '一樣'], t];
        })
      )
    );
  }
  if (r.late) d.append(el('p', '', '這台裝置跑得比較慢，時間到了，後面幾種設定沒有測，不影響上面的結果。'));
  const prev = g.keep(r.q, {fps: avg(r.laps.map(l => l.fps)), low: avg(r.laps.map(l => l.low)), ms: r.cmp[0]?.ms});
  if (prev.length > 1)
    d.append(
      el('h3', '', '三種畫質比一比'),
      table(
        ['畫質', '平均 FPS', '最慢 1%', '每張'],
        prev.map(([q, v]) => [[NAME[q]], [f0(v.fps)], [f0(v.low)], [f1(v.ms) + ' ms']])
      )
    );
  d.append(el('p', '', `${g.gpuName || '顯示卡名稱讀不到'}，螢幕 ${f0(r.hz)} Hz，全程 ${f0(r.sec)} 秒。測速不會動到你的進度。`));
  box.append(d);
  s.append(h, box);
  document.body.append(s);
}
