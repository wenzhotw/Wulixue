// 載入畫面：進度條反映真實位元組；抓不到檔案時說清楚，讓玩家再試一次（已經收到的不必重抓）。
// 這支刻意沒有靜態 import：其他模組抓不到時，才還有人能顯示訊息
const $ = s => document.querySelector(s),
  bar = $('#bar i'),
  tip = $('#tip'),
  btn = $('#retry'),
  mb = n => (n / 1e6).toFixed(1);
let stat = null;
// 字型的樣式表：載好了才套用，不擋第一個畫面
const font = $('link[data-font]'),
  dress = () => (font.media = 'all');
if (font?.sheet) dress();
else font?.addEventListener('load', dress);
function show() {
  if (!stat.booting) return;
  const k = stat.need ? stat.got / stat.need : 0,
    n = stat.stuck;
  bar.style.width = 3 + 85 * k + 12 * stat.build + '%';
  btn.hidden = !n;
  tip.textContent = n
    ? stat.gone
      ? `有 ${n} 個檔案在網站上找不到，可能是剛更新過。按「再試一次」會整頁重新載入，進度都還在。`
      : `有 ${n} 個檔案沒有抓到，可能是網路不穩。已經收到的 ${mb(stat.got)} MB 會留著，不用重來。`
    : k < 1
      ? `研墨中，${mb(stat.got)}／${mb(stat.need)} MB`
      : stat.text || '鋪開山水';
}
(async () => {
  // 審閱版多一包內容，要在其他模組之前裝好（見 more.js）
  const d = document.documentElement.dataset,
    all = /[?&]draft\b/.test(location.search) || 'draft' in d;
  if (all || d.open) {
    const m = await import('./more.js');
    await m.load(all ? m.GROUPS : d.open.split(' '));
  }
  const L = await import('./loader.js');
  stat = L.stat;
  stat.onchange = show;
  btn.onclick = async () => {
    if (stat.gone) {
      // 舊的程式和清單可能還留在瀏覽器的快取裡，先全部換新再重來
      const js = performance
        .getEntriesByType('resource')
        .map(e => e.name)
        .filter(u => u.startsWith(location.origin) && /\.js$/.test(u));
      await Promise.all(js.map(u => fetch(u, {cache: 'reload'}).catch(() => {})));
      return location.reload();
    }
    L.retry();
    show();
  };
  show();
  await L.landed; // 地形到了，其他模組才有東西可以建
  await import('./main.js');
})().catch(e => {
  console.error(e);
  if (stat) stat.booting = false;
  if (!e.shown) tip.textContent = '程式沒有載完，可能是網路不穩。請再試一次；如果一直不行，換個瀏覽器試試。';
  btn.hidden = !!e.shown;
  btn.onclick = () => location.reload();
});
