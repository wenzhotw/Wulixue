// 設定與存檔放在哪裡。平常用瀏覽器的儲存空間；被擋住的時候（沙盒、關掉 Cookie）改放 window.name：
// 重新載入還在，關掉分頁就沒有了。loader.js 和 main.js 共用
const TAG = 'wulixue:';
const bag = () => {
  try {
    return window.name.startsWith(TAG) ? JSON.parse(window.name.slice(TAG.length)) : {};
  } catch (e) {
    return {};
  }
};
const put = b => (window.name = Object.keys(b).length ? TAG + JSON.stringify(b) : '');
/** st 是取得儲存空間的函式：光是提到 localStorage 就可能丟例外，所以要用到時才取 */
const box = (st, mark) => ({
  get(k) {
    const b = bag();
    if (mark + k in b) return b[mark + k];
    try {
      return JSON.parse(st().getItem(k));
    } catch (e) {
      return null;
    }
  },
  set(k, v) {
    const b = bag();
    delete b[mark + k];
    try {
      st().setItem(k, JSON.stringify(v));
    } catch (e) {
      if (v != null) b[mark + k] = v;
    }
    try {
      if (mark + k in bag() || mark + k in b) put(b);
    } catch (e) {}
  }
});
export const store = box(() => localStorage, '');
/** 只在這個分頁裡 */
export const tabStore = box(() => sessionStorage, '~');
