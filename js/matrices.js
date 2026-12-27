// three 每一幀都會走過場景裡全部的物件更新矩陣，看不見的也算。
// 這裡三千多個物件有八成是收起來的角色、動物與它們的骨頭，跳過；等它再出現的那一幀才補算。
import {T} from './core.js';
T.Object3D.prototype.updateMatrixWorld = function (force) {
  if (this.matrixAutoUpdate) this.updateMatrix();
  if (this.matrixWorldNeedsUpdate || force) {
    if (this.matrixWorldAutoUpdate) {
      if (this.parent === null) this.matrixWorld.copy(this.matrix);
      else this.matrixWorld.multiplyMatrices(this.parent.matrixWorld, this.matrix);
    }
    this.matrixWorldNeedsUpdate = false;
    force = true;
  }
  const L = this.children;
  for (let i = 0, n = L.length; i < n; i++) {
    const c = L[i];
    if (c.visible) c.updateMatrixWorld(force);
    else if (force) c.matrixWorldNeedsUpdate = true;
  }
};
