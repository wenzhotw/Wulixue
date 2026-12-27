// 還沒有請族人看過的內容放在 draft/，一組一個檔，各有一個開關。公開版不附那個目錄，也不會去載。
// 審閱用：網址加上 ?draft，或在 index.html 的 <html> 標籤加上 data-draft，有附的就全部打開。
// 審過之後：在 <html> 標籤寫 data-open="組名"，只把那一組的檔放進公開版，
// 把 blender/told.txt 裡那一組的模型拿掉、重跑 bundle.py，並在 docs/考據.md 記下誰看的、哪一天、看的是哪一版。
import {GROUPS, MORE} from './more.js';
export {MORE};
const root = document.documentElement.dataset,
  open = (root.open || '').split(' '),
  asked = /[?&]draft\b/.test(location.search) || 'draft' in root;
/** 是不是審閱版：畫面上會標「未經族人審訂」 */
export const DRAFT = asked && MORE.has.some(g => !open.includes(g));
export const SHOW = Object.fromEntries(GROUPS.map(g => [g, MORE.has.includes(g)]));
/** 沒有標記的內容一律顯示；有標記的看開關 */
export const shown = e => !e.gate || SHOW[e.gate];
