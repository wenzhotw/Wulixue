// 還沒請族人看過的內容放在 draft/，一組一個檔（見 gate.js），由 boot.js 在載入其他模組之前先裝進來。
// 不用 top-level await：Safari 26 以前，這種模組同時被好幾支匯入時，後面的不會等。
export const GROUPS = ['siulang', 'ataya'];
/** 各組的內容合在一起；has 是真的裝進來的那幾組 */
export const MORE = {has: []};
export async function load(groups) {
  const L = await Promise.all(groups.map(g => import(`./draft/${g}.js`).catch(() => null)));
  L.forEach((m, i) => {
    if (!m) return;
    MORE.has.push(groups[i]);
    for (const k in m) MORE[k] = Array.isArray(m[k]) ? [...(MORE[k] || []), ...m[k]] : {...MORE[k], ...m[k]};
  });
}
