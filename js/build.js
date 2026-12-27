// 以名稱組出具關節的角色
import {MAN} from './loader.js';
import {mats} from './mat.js';
import {buildHuman} from './human.js';
import {buildFauna} from './beast.js';
// 以名稱組出具關節的角色
export function build(name, mat = mats.char, tint) {
  if (MAN.humans.meta[name]) return buildHuman(name, tint);
  return buildFauna(name, mat);
}
/** 這個人物有沒有做好模型 */
export const hasModel = name => !!MAN.humans.meta[name];
