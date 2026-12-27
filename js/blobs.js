// 角色腳下的淡影
import {H, T, V3, clamp, nrm} from './core.js';
import {ground, scene, water} from './land.js';
import {P, hero} from './hero.js';
import {npcs} from './npc.js';
import {walkers} from './walkers.js';
import {critters} from './critters.js';
import {spirits} from './spirits.js';
// ---- 貼地柔影：一次畫完所有角色腳下的淡影，最低畫質也不會像浮在空中
let blob;
const bM = new T.Matrix4(),
  bQ = new T.Quaternion(),
  bU = V3(0, 1, 0),
  bP = V3(),
  bS = V3(),
  bY = new T.Quaternion();
export function buildBlobs() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d'),
    q = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  q.addColorStop(0, '#fff');
  q.addColorStop(0.45, '#999');
  q.addColorStop(1, '#000');
  g.fillStyle = q;
  g.fillRect(0, 0, 64, 64);
  const t = new T.CanvasTexture(c),
    m = new T.MeshBasicMaterial({
      color: 0x141a16,
      alphaMap: t,
      transparent: true,
      opacity: 0.5,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -3,
      polygonOffsetUnits: -3
    }),
    p = new T.PlaneGeometry(1, 1);
  p.rotateX(-Math.PI / 2);
  blob = new T.InstancedMesh(p, m, 110);
  blob.frustumCulled = false;
  blob.renderOrder = 1;
  scene.add(blob);
}
const addB = (x, y, z, w, l, yaw, h) => {
  const n = blob.count;
  if (n >= 110) return;
  const k = clamp(1 - h / 3.5);
  if (k <= 0.02) return;
  bQ.setFromUnitVectors(bU, nrm(x, z, 0.6)).multiply(bY.setFromAxisAngle(bU, yaw));
  bM.compose(bP.set(x, y + 0.03, z), bQ, bS.set(w * k, 1, l * k));
  blob.setMatrixAt(n, bM);
  blob.count = n + 1;
};
export function updateBlobs() {
  if (!blob) return;
  blob.count = 0;
  if (hero.visible && !P.swim) {
    const g = ground(P.pos.x, P.pos.z, P.pos.y + 0.4);
    addB(P.pos.x, g, P.pos.z, 0.95, 0.95, P.yaw, P.pos.y - g);
  }
  for (const n of npcs) {
    if (!n.o.visible) continue;
    const o = n.o.position;
    if ((o.x - P.pos.x) ** 2 + (o.z - P.pos.z) ** 2 > 2500) continue;
    if (n.buf) addB(o.x, o.y, o.z, 1.5, 3.1, n.o.rotation.y, 0);
    else addB(o.x, o.y, o.z, 0.95, 0.95, 0, 0);
  }
  for (const w of walkers) {
    if (!w.o.visible) continue;
    const o = w.o.position;
    if ((o.x - P.pos.x) ** 2 + (o.z - P.pos.z) ** 2 > 2500) continue;
    addB(o.x, o.y, o.z, 0.95, 0.95, 0, 0);
    if (w.kind) {
      const s = Math.sin(w.yaw),
        c = Math.cos(w.yaw);
      for (const k of [-0.84, 0.84]) addB(o.x + s * k - c * 0.135, o.y, o.z + c * k + s * 0.135, 0.62, 0.62, 0, 0.5);
    }
  }
  for (const c of critters) {
    if (!c.o.visible || (c.pos.x - P.pos.x) ** 2 + (c.pos.z - P.pos.z) ** 2 > 1600) continue;
    const L = c.o.userData.len * c.o.scale.x;
    addB(c.pos.x, c.pos.y, c.pos.z, L * 0.5, L * 0.92, c.yaw, 0);
  }
  for (const c of spirits) {
    if (!c.o.visible || c.d > 50 || c.s.id === 'dengying') continue;
    const g = H(c.pos.x, c.pos.z);
    if (water(c.pos.x, c.pos.z) > g + 0.02) continue;
    const u = c.o.userData,
      L = u.len * c.o.scale.x;
    addB(c.pos.x, g, c.pos.z, L * 0.52, L * 0.95, c.yaw, c.pos.y + c.y + (c.hop || 0) - g);
  }
  blob.instanceMatrix.needsUpdate = true;
}
