// 畫在畫布上的字（匾額、碑文、布招、地圖）：先用手上的字型畫，設計用的字型到了再畫一次。
// 第一次來的人，字型通常比場景晚到；不重畫的話，整場看到的都是替代字型
const link = document.querySelector('link[data-font]'),
  css = new Promise(r => {
    if (!link || link.sheet) return r();
    link.addEventListener('load', r, {once: true});
    link.addEventListener('error', r, {once: true});
  }).then(() => new Promise(r => setTimeout(r, 60))); // 樣式表剛生效，等瀏覽器認得裡面的字型
/** draw 會被呼叫一到兩次，自己要從空白畫起。回傳字型到了沒有 */
export async function lettering(font, text, draw) {
  draw();
  await css;
  try {
    if (!(await document.fonts.load(font, text)).length) return false; // 沒有這個字型可以用（例如被擋住）
  } catch (e) {
    return false;
  }
  draw();
  return true;
}
