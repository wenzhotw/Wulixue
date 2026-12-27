// 介面：對話、圖卷、地圖、提示、墨繪肖像
import {S, T, WORLD, clamp} from './core.js';
import {build} from './build.js';
import {mats, tex} from './mat.js';
import {SPIRITS, ELDERS, WILD, STELES, TASKS, SOURCES, MEADOW} from './data.js';
import {TALES} from './tales.js';
import {DRAFT} from './gate.js';
import {sfx} from './audio.js';
import {pose as beast} from './fauna.js';
import {needSkin, pumped, skinData} from './skins.js';
import {whenIdle} from './stream.js';
import {conf} from './loader.js';
import {lettering} from './type.js';
export const $ = s => document.querySelector(s);
export const el = (t, c, x) => {
  const e = document.createElement(t);
  if (c) e.className = c;
  if (x != null) e.textContent = x;
  return e;
};
/** 用手指操作的裝置。有觸控螢幕的筆電先當成電腦，真的摸到螢幕才改（main.js 會呼叫 setTouch） */
export let touch = conf.touch;
export const setTouch = v => (touch = v);
/** 按鈕：左手按著搖桿時，第二根手指常常不會產生 click，所以聽 pointerup；鍵盤的 Enter 和空白鍵仍然走 click */
export const press = (e, f) => {
  let id = null; // 只認在這顆按鈕上按下去的那根手指
  e.addEventListener('pointerdown', v => (id = v.pointerId));
  e.addEventListener('pointerup', v => {
    if (v.pointerId !== id) return; // 另一根手指先放開，不算
    id = null;
    if (v.button === 0) f(v);
  });
  e.addEventListener('click', v => v.detail === 0 && f(v));
};
const tq = [];
let tb = false;
export let hold = () => false;
export const setHold = f => (hold = f);
export function toast(h, p = '', ms = 3200) {
  if (tq.length < 6) tq.push([h, p, ms]);
  pump();
}
async function pump() {
  if (tb) return;
  tb = true;
  const w = ms => new Promise(r => setTimeout(r, ms));
  while (tq.length) {
    while (hold() || dq) await w(150);
    const [h, p, ms] = tq.shift();
    toastNow(h, p);
    let left = tq.length ? Math.min(ms, 2900) : ms;
    while (left > 0) {
      await w(100);
      if (!hold()) left -= 100;
    }
    $('#toast').classList.remove('on');
    await w(420);
  }
  tb = false;
}
function toastNow(h, p) {
  const e = $('#toast');
  e.children[0].textContent = h;
  e.children[1].textContent = p;
  e.classList.add('on');
}
// 對話
let dq = null,
  sel = 0;
export let endT = 0;
export const talking = () => !!dq;
export function dialog(lines, opts) {
  return new Promise(res => {
    if (dq) close(0);
    if (document.pointerLockElement) document.exitPointerLock();
    dq = {lines, opts, i: 0, res};
    $('#dlg').hidden = false;
    show();
  });
}
function show() {
  const {lines, i, opts} = dq,
    l = lines[i],
    d = $('#dlg');
  d.classList.toggle('nar', !l.who || l.who[0] === '《');
  d.querySelector('.who').textContent = d.classList.contains('nar') ? '' : l.who;
  const p = d.querySelector('p');
  clearInterval(dq.iv);
  let k = 0;
  dq.full = false;
  p.textContent = '';
  const op = d.querySelector('.op');
  op.replaceChildren();
  const nx = d.querySelector('.nx');
  nx.style.visibility = 'hidden';
  const end = () => {
    clearInterval(dq.iv);
    p.textContent = l.t;
    dq.full = true;
    if (i === lines.length - 1 && opts) {
      opts.forEach((o, j) => {
        const b = el('button', '', o);
        press(b, e => {
          e.stopPropagation();
          close(j);
        });
        op.append(b);
      });
      op.firstChild?.focus({preventScroll: true});
    } else nx.style.visibility = 'visible';
  };
  dq.end = end;
  dq.iv = setInterval(() => {
    k++;
    p.textContent = l.t.slice(0, k);
    if (k % 3 === 0 && l.who) sfx('talk');
    if (k >= l.t.length) end();
  }, 26);
}
function close(v) {
  if (!dq) return;
  clearInterval(dq.iv);
  const r = dq.res;
  dq = null;
  endT = performance.now();
  $('#dlg').hidden = true;
  r(v);
}
export function pickKey(c) {
  if (!dq?.full || !dq.opts || dq.i < dq.lines.length - 1) return false;
  const b = [...document.querySelectorAll('#dlg .op button')];
  if (!b.length) return false;
  const n = /^Digit([1-9])$/.exec(c);
  if (n) {
    b[n[1] - 1]?.click();
    return true;
  }
  const k = b.indexOf(document.activeElement);
  if (/Arrow(Left|Up)|Key[AW]$/.test(c)) {
    b[(k - 1 + b.length) % b.length].focus();
    return true;
  }
  if (/Arrow(Right|Down)|Key[SD]$|Tab/.test(c)) {
    b[(k + 1) % b.length].focus();
    return true;
  }
  return false;
}
export function advance() {
  if (!dq) return false;
  if (!dq.full) {
    dq.end();
    return true;
  }
  if (dq.i < dq.lines.length - 1) {
    dq.i++;
    show();
  } else if (!dq.opts) close(0);
  return true;
}
press($('#dlg'), () => advance());
// 墨繪肖像：離屏渲染後取輪廓與濃淡。要看的時候才畫，或趁載入的空檔一張張先畫好
const port = {},
  making = {},
  line = [];
let pen_ = null,
  drawing = false;
export function portraits(rn) {
  const n = 288,
    rt = new T.WebGLRenderTarget(n, n, {samples: 4}),
    s = new T.Scene(),
    cam = new T.PerspectiveCamera(26, 1, 0.05, 200);
  s.add(new T.HemisphereLight(0xffffff, 0x909090, 2));
  const l = new T.DirectionalLight(0xffffff, 2.6);
  l.position.set(-3, 5, 4);
  s.add(l);
  const px = new Uint8Array(n * n * 4),
    mk = new Map(),
    fm = t =>
      mk.get(t) || mk.set(t, new T.MeshToonMaterial({map: t, vertexColors: true, side: T.DoubleSide, gradientMap: mats.char.gradientMap})).get(t);
  // 畫一次並把像素讀回來；讀回用非同步的，不讓主執行緒等顯示卡
  const shoot = async () => {
    const c = rn.getClearColor(new T.Color()),
      a = rn.getClearAlpha(),
      r = rn.getRenderTarget();
    rn.setRenderTarget(rt);
    rn.setClearColor(0, 0);
    rn.clear();
    rn.render(s, cam);
    rn.setRenderTarget(r);
    rn.setClearColor(c, a);
    const job = rn.readRenderTargetPixelsAsync(rt, 0, 0, n, n, px),
      gl = rn.getContext();
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); // three 會一直綁到讀完為止，這段時間別處要直接讀像素就會失敗
    await job;
  };
  pen_ = {n, s, cam, px, fm, shoot, rn};
  for (const q of [...SPIRITS, ...WILD]) whenIdle(() => portrait(q.id));
}
/** 畫一張肖像；同時只畫一張，重複要求共用同一次。now：翻開圖卷正等著看的，排到趁空檔先畫的前面 */
function portrait(id, now) {
  let j = making[id];
  if (!j) {
    j = making[id] = {id, now: 0};
    j.done = new Promise(ok => (j.ok = ok));
    line.push(j);
  }
  if (now) j.now = 1;
  line.sort((a, b) => b.now - a.now);
  if (!drawing) draw();
  return j.done;
}
async function draw() {
  drawing = true;
  for (let j; (j = line.shift()); j.ok()) await ink(j.id).catch(() => delete making[j.id]); // 沒畫成的下次再試
  drawing = false;
}
async function ink(id) {
  const {n, s, cam, px, fm, shoot, rn} = pen_,
    K = skinData('f', id === 'wulixue' ? 'longtou' : id);
  K.hold = true; // 這段時間不要把貼圖換小
  await pumped(Promise.all([needSkin(K, 0, 5), K.tex.lv > 0 ? 0 : K.tex.set(1, 6)]));
  const o = build(K.name, fm);
  if (id !== 'wulixue') for (let i = 0; i < 30; i++) beast(o, {v: 0, ph: 0, t: i * 0.05, id: 3, look: 0.3, al: 0, dt: 0.05});
  s.add(o);
  o.updateMatrixWorld(true);
  const b = new T.Box3();
  if (o.userData.fauna) {
    const h = o.userData.h;
    o.scale.setScalar(1);
    o.updateMatrixWorld(true);
    o.userData.lod[0].geometry.computeBoundingBox();
    b.copy(o.userData.lod[0].geometry.boundingBox);
    b.min.x = -h * 0.25;
    b.max.x = h * 0.25;
  }
  const c = b.getCenter(new T.Vector3()),
    z = b.getSize(new T.Vector3()).length() * (id === 'lanxin' ? 0.42 : 0.56),
    a = id === 'lanxin' ? 0.9 : 0.62;
  cam.position.set(c.x + Math.sin(a) * z * 4, c.y + z * 0.9, c.z + Math.cos(a) * z * 4);
  cam.lookAt(c);
  try {
    // 顯示卡中途重啟的話，three 不會回報編好了沒，所以最多等四秒
    await Promise.race([rn.compileAsync(s, cam), new Promise(r => setTimeout(r, 4000))]);
    await shoot();
    let a = n,
      d = 0,
      f = n,
      h = 0;
    for (let i = 3, k = 0; i < px.length; i += 4, k++)
      if (px[i] > 40) {
        const x = k % n,
          y = (k / n) | 0;
        x < a && (a = x);
        x > d && (d = x);
        y < f && (f = y);
        y > h && (h = y);
      }
    const w = Math.max(d - a, h - f) * 1.09 + 2;
    cam.setViewOffset(n, n, (a + d) / 2 - w / 2, n - (f + h) / 2 - w / 2, w, w);
    await shoot();
  } finally {
    cam.clearViewOffset();
    s.remove(o);
    o.userData.lod.forEach(m => m.skeleton.dispose());
    K.roots = K.roots.filter(r => r !== o);
    K.hold = false;
  }
  const cv = document.createElement('canvas');
  cv.width = cv.height = n;
  const g = cv.getContext('2d'),
    im = g.createImageData(n, n),
    ln = new Float32Array(n * n),
    al = new Float32Array(n * n);
  const E = Float32Array.from({length: 256}, (_, v) => Math.pow(v / 255, 1 / 2.2) * 255);
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      const i = (n - 1 - y) * n + x,
        k = i * 4;
      ln[y * n + x] = E[px[k]] * 0.3 + E[px[k + 1]] * 0.59 + E[px[k + 2]] * 0.11;
      al[y * n + x] = px[k + 3] / 255;
    }
  for (let y = 2; y < n - 2; y++)
    for (let x = 2; x < n - 2; x++) {
      const i = y * n + x,
        k = i * 4,
        j = (n - 1 - y) * n + x,
        up = ln[i] - (ln[i - 2] + ln[i + 2] + ln[i - 2 * n] + ln[i + 2 * n]) / 4; // 比四周亮多少：墨只落在暗的一側，白斑、白眉才不會被描成黑的
      const ed = Math.abs(al[i - 1] - al[i + 1]) + Math.abs(al[i - n] - al[i + n]),
        gr = (Math.abs(ln[i - 1] - ln[i + 1]) + Math.abs(ln[i - n] - ln[i + n])) / 255;
      const ink = clamp(ed * 1.1 + gr * 2.0 * clamp(1 - up / 14, 0.12, 1)),
        sh = al[i] * clamp(1 - ln[i] / 235) * 0.42,
        A = clamp(ink + sh + al[i] * 0.26);
      const mix = ink > 0.35 ? 0.12 : 0.62;
      im.data[k] = lerp(38, E[px[j * 4]], mix);
      im.data[k + 1] = lerp(34, E[px[j * 4 + 1]], mix);
      im.data[k + 2] = lerp(29, E[px[j * 4 + 2]], mix);
      im.data[k + 3] = A * 255;
    }
  g.putImageData(im, 0, 0);
  port[id] = cv;
}
const lerp = (a, b, t) => a + (b - a) * t;
export function drawPort(cv, id, known = true) {
  const N = 288,
    g = cv.getContext('2d');
  cv.width = cv.height = N;
  cv.dataset.p = id;
  if (!port[id]) {
    // 還沒畫好：畫完再補上（這段期間畫布若改畫別人就算了）
    if (pen_) portrait(id, 1).then(() => port[id] && cv.dataset.p === id && drawPort(cv, id, known));
    return;
  }
  g.drawImage(port[id], 0, 0);
  if (!known) {
    g.globalCompositeOperation = 'source-in';
    g.fillStyle = '#26221d2e';
    g.fillRect(0, 0, N, N);
  }
  g.globalCompositeOperation = 'destination-over';
  if (known)
    for (const [x, y, r, sx, a] of [
      [0.52, 0.5, 0.4, 1.15, 0.1],
      [0.4, 0.6, 0.26, 1.5, 0.07],
      [0.55, 0.9, 0.1, 4.2, 0.16]
    ]) {
      g.save();
      g.translate(x * N, y * N);
      g.scale(sx, 1);
      const q = g.createRadialGradient(0, 0, 0, 0, 0, r * N);
      q.addColorStop(0, `rgba(96,104,86,${a * 1.6})`);
      q.addColorStop(0.7, `rgba(96,104,86,${a})`);
      q.addColorStop(1, 'rgba(96,104,86,0)');
      g.fillStyle = q;
      g.fillRect(-N, -N, 2 * N, 2 * N);
      g.restore();
    }
  g.globalCompositeOperation = 'source-over';
}
export function card(id, n, stars, txt) {
  const c = $('#card');
  drawPort(c.querySelector('canvas'), id);
  c.querySelector('h3').textContent = n;
  c.querySelector('.st').textContent = '●'.repeat(stars) + '○'.repeat(3 - stars);
  c.querySelector('p').textContent = txt;
  c.classList.add('on');
  clearTimeout(c.t);
  c.t = setTimeout(() => c.classList.remove('on'), 4200);
}
// 圖卷
export const taskOK = (r, k) => r && (k === 'sketch' ? r.n > 0 : k === 'close' ? r.close : k === 'pose' ? r.pose : r.n >= 3);
export const pageOK = r => r && Object.keys(TASKS).filter(k => taskOK(r, k)).length >= 3;
export const fullDone = G => SPIRITS.every(s => pageOK(G.rec[s.id])) && G.st.length >= STELES.length;
export function book(G, tab, pic) {
  const g = $('#bk .g');
  g.replaceChildren();
  const pr = el(
    'p',
    '',
    tab === 'w'
      ? `真實鳥獸 ${WILD.filter(s => G.rec[s.id]).length}／${WILD.length}。這些不是物靈，是當年或現在住在這座河谷的動物。`
      : tab === 'h'
        ? TALES.length
          ? '這幾頁不是你看見的，是別人說、你照著畫的。他不知道的，和他不想說的，都留白。'
          : '這裡留給在地的人說、你照著畫的舊事。現在還是空的。'
        : `${tab === 's' ? '物靈是這個遊戲編的，不是哪一族的信仰。' : ''}已成頁 ${SPIRITS.filter(s => pageOK(G.rec[s.id])).length}／${SPIRITS.length}，地名碑 ${G.st.length}／${STELES.length}，老靈 ${Object.keys(G.old || {}).length}／${ELDERS.length}${fullDone(G) ? '。全卷完成。' : ''}`
  );
  pr.style.cssText = 'grid-column:1/-1;margin:0';
  g.append(pr);
  g.scrollTop = 0;
  document.querySelectorAll('#bk [data-tab]').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  if (tab === 's')
    for (const s of SPIRITS) {
      const r = G.rec[s.id],
        k = !!r,
        d = el('div', 'sp'),
        c = el('canvas');
      drawPort(c, s.id, k);
      const t = el('div');
      t.append(
        el('h3', '', k ? s.n : '未描繪'),
        el('div', 'k', k ? s.k + (pageOK(r) ? '　已成頁' : '') + (G.old?.[s.id] ? '　老靈' : '') : `${s.where}，${s.when}`)
      );
      if (k) {
        t.append(el('p', '', s.d));
      }
      d.append(c, t);
      if (k) {
        const x = el('p', '', `${s.base}。出沒於${s.where}，${s.when}。${s.ability ? '習得「' + s.ability + '」。' : ''}`);
        x.style.gridColumn = '1/-1';
        d.append(x);
      }
      if (s.id !== 'wulixue') {
        const u = el('ul');
        for (const q in TASKS) u.append(el('li', taskOK(r, q) ? 'ok' : '', TASKS[q].n + (q === 'many' ? `　${Math.min(3, r?.n || 0)}／3` : '')));
        d.append(u);
      }
      g.append(d);
    }
  else if (tab === 'w')
    for (const s of WILD) {
      const r = G.rec[s.id],
        k = !!r,
        d = el('div', 'sp'),
        c = el('canvas');
      drawPort(c, s.id, k);
      const t = el('div');
      t.append(el('h3', '', k ? s.n : '未描繪'), el('div', 'k', k ? `${s.k}　${s.lat}` : `${s.where}，${s.when}`));
      if (k) t.append(el('p', '', s.d));
      d.append(c, t);
      if (k) {
        const x = el('p', '', `出沒於${s.where}，${s.when}。出處：${s.src.map(a => SOURCES[a]).join('；')}`);
        x.style.gridColumn = '1/-1';
        d.append(x);
      }
      g.append(d);
    }
  else if (tab === 'h') {
    if (!TALES.length) g.append(el('p', 'pend', '寫好的幾段，要先請族人看過、同意了，才會放進來。'));
    for (const t of TALES) {
      const k = !!G.tales?.[t.id]?.done,
        d = el('div', 'tl');
      if (k && pic) {
        const c = pic(t);
        c.className = 'tp';
        c.setAttribute('role', 'img');
        c.setAttribute('aria-label', t.n);
        d.append(c);
      } else d.append(el('div', 'tp no'));
      const h = el('h3', '', k ? t.n : '還沒聽過');
      if (k) h.append(el('em', '', t.tag));
      d.append(h, el('p', '', k ? t.note : t.hint));
      if (k) {
        d.append(el('p', 'bl', '留白：' + t.blank), el('p', 'bl', '創作：' + t.fiction));
        d.append(el('small', '', (DRAFT ? '這一頁還沒有請族人看過。' : '') + '出處：' + t.src.map(a => SOURCES[a]).join('；')));
      }
      g.append(d);
    }
    // 最後一頁不是我們寫的
    const d = el('div', 'tl');
    d.append(el('div', 'tp own'), el('h3', '', '留給自己來說的人'), el('p', '', '這一頁先空著。哪一天有人想自己說，就放在這裡。'));
    g.append(d);
  } else
    for (const s of STELES) {
      const k = G.st.includes(s.id),
        d = el('div', 'pl'),
        h = el('h3', '', k ? s.n : '尚未尋得');
      if (k) h.append(el('em', '', s.tag));
      d.append(h);
      if (k) {
        d.append(el('p', '', s.t));
        d.append(el('small', '', '出處：' + s.src.map(a => SOURCES[a]).join('；')));
      } else d.append(el('p', '', '在河谷某處有一座地名碑，開啟地圖可看大致方位。'));
      g.append(d);
    }
}
// 地圖
let base,
  seen = null;
// 地圖上的字型晚到的話，底圖重畫一次；正開著就跟著換
lettering('700 25px "Noto Serif TC"', '景　美溪指南猴山老' + STELES.map(s => s.n).join(''), () => {
  base = null;
  if (seen && !$('#mp').hidden) map(...seen);
});
/** 把地面的顏色變成舊紙。不用畫布的 filter：蘋果的瀏覽器沒有。等於 sepia(.55) saturate(.75) brightness(1.22) contrast(.92) */
function oldPaper(b) {
  const d = b.getImageData(0, 0, 1000, 1000),
    q = d.data,
    f = v => Math.min(255, v * 1.22) * 0.92 + 10.2;
  for (let i = 0; i < q.length; i += 4) {
    const [r, g, c] = [q[i], q[i + 1], q[i + 2]];
    q[i] = f(0.572 * r + 0.493 * g + 0.109 * c);
    q[i + 1] = f(0.216 * r + 0.796 * g + 0.101 * c);
    q[i + 2] = f(0.185 * r + 0.396 * g + 0.423 * c);
  }
  b.putImageData(d, 0, 0);
}
export function map(G, p, yaw, to) {
  seen = [G, p, yaw, to];
  const c = $('#mp canvas'),
    g = c.getContext('2d'),
    Z = v => (v / S + 0.5) * 1000;
  if (!base) {
    base = document.createElement('canvas');
    base.width = base.height = 1000;
    const b = base.getContext('2d');
    b.drawImage(tex.color.image, 0, 0, 1000, 1000);
    oldPaper(b);
    b.globalAlpha = 0.28;
    b.fillStyle = '#f3ead6';
    b.fillRect(0, 0, 1000, 1000);
    b.globalAlpha = 1;
    b.lineCap = b.lineJoin = 'round';
    const line = (P, w, col) => {
      b.strokeStyle = col;
      for (let i = 1; i < P.length; i++) {
        b.lineWidth = (P[i][3] || 1) * w;
        b.beginPath();
        b.moveTo(Z(P[i - 1][0]), Z(P[i - 1][1]));
        b.lineTo(Z(P[i][0]), Z(P[i][1]));
        b.stroke();
      }
    };
    line(WORLD.main, 2.6, '#2d5078');
    line(WORLD.main, 2.2, '#8fb3bd');
    line(WORLD.creek, 2.6, '#6f9aa8');
    line(WORLD.rill, 2.4, '#6f9aa8');
    b.setLineDash([7, 6]);
    b.lineWidth = 3;
    b.strokeStyle = '#7a4a2c';
    for (const k in WORLD.paths) {
      b.beginPath();
      WORLD.paths[k].forEach((q, i) => b[i ? 'lineTo' : 'moveTo'](Z(q[0]), Z(q[1])));
      b.stroke();
    }
    b.setLineDash([]);
    b.fillStyle = '#8fb3bd';
    b.strokeStyle = '#2d5078';
    b.lineWidth = 2;
    b.beginPath();
    b.ellipse(Z(WORLD.pond[0]), Z(WORLD.pond[1]), (WORLD.pond[2] / S) * 1000, (WORLD.pond[3] / S) * 1000, 0, 0, 7);
    b.fill();
    b.stroke();
    b.fillStyle = '#24425e';
    b.font = '700 30px "Noto Serif TC",serif';
    b.textAlign = 'center';
    b.save();
    b.translate(Z(205), Z(-222));
    b.rotate(-0.42);
    b.fillText('景　美　溪', 0, -26);
    b.restore();
    b.font = '700 21px "Noto Serif TC",serif';
    b.fillText('指南溪', Z(128), Z(150));
    b.fillStyle = '#4a3a24';
    b.fillText('猴山', Z(372), Z(82));
    b.strokeStyle = '#26221d';
    b.lineWidth = 5;
    b.strokeRect(5, 5, 990, 990);
  }
  g.clearRect(0, 0, 1000, 1000);
  g.drawImage(base, 0, 0);
  g.textAlign = 'center';
  for (const s of STELES) {
    const k = G.st.includes(s.id),
      x = Z(s.x),
      y = Z(s.z);
    g.fillStyle = k ? '#a8372a' : '#26221d55';
    g.fillRect(x - 9, y - 9, 18, 18);
    if (k) {
      g.font = '700 25px "Noto Serif TC",serif';
      g.lineWidth = 6;
      g.strokeStyle = '#f3ead6';
      const up = s.id === 'market' ? 34 : -16;
      g.strokeText(s.n, x, y + up);
      g.fillStyle = '#26221d';
      g.fillText(s.n, x, y + up);
    } else {
      g.font = '700 18px serif';
      g.fillStyle = '#fff';
      g.fillText('？', x, y + 7);
    }
  }
  for (const e of ELDERS)
    if (G.os?.[e.id]) {
      const x = Z(e.x),
        y = Z(e.z);
      g.beginPath();
      g.arc(x, y, 15, 0, 7);
      g.fillStyle = G.old[e.id] ? '#5d7a4a' : '#26221d';
      g.fill();
      g.lineWidth = 3;
      g.strokeStyle = '#f3ead6';
      g.stroke();
      g.font = '700 19px "Noto Serif TC",serif';
      g.fillStyle = '#f3ead6';
      g.fillText('老', x, y + 7);
    }
  if (to) {
    g.strokeStyle = '#a8372a';
    g.lineWidth = 5;
    g.beginPath();
    g.arc(Z(to[0]), Z(to[1]), 24, 0, 7);
    g.stroke();
  }
  g.save();
  g.translate(Z(p.x), Z(p.z));
  g.rotate(Math.PI - yaw);
  g.fillStyle = '#26221d';
  g.strokeStyle = '#fff';
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(0, -19);
  g.lineTo(13, 14);
  g.lineTo(0, 7);
  g.lineTo(-13, 14);
  g.closePath();
  g.stroke();
  g.fill();
  g.restore();
}
