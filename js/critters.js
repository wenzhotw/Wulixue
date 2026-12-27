// 庄裡的雞、狗、豬
import {H, V3, angd, clamp, lerp, nrm} from './core.js';
import {build} from './build.js';
import {blocked, collide, ground, scene, water} from './land.js';
import {env_} from './sky.js';
import {pose as beast, stride} from './fauna.js';
import {PI, R, lodK} from './anim.js';
import {MORE} from './gate.js';
import {P} from './hero.js';
// ---- 庄裡的家禽家畜：雞會啄食、被追就散開；土狗會跟著人走一段；黑豬拱地
export const critters = [];
export function buildCritters() {
  for (const [k, x, z, n, rr] of [
    ['rooster', -176, -98, 1, 7],
    ['hen', -178, -101, 4, 6],
    ['hen', -196, -120, 2, 5],
    ['dog_y', -170, -114, 1, 16],
    ['pig', -206, -112, 1, 4],
    ['pig', -338, -78, 2, 4],
    ['hen', -318, -74, 3, 5],
    ['rooster', -321, -77, 1, 6],
    ['dog_y', -88, -30, 1, 12],
    ['hen', -80, -32, 2, 4],
    ['hen', -14, 290, 3, 5],
    ['rooster', -12, 287, 1, 5],
    ['dog_y', 142, 38, 1, 9],
    ...(MORE.critters || [])
  ])
    for (let i = 0; i < n; i++) {
      let X = x,
        Z = z;
      for (let t = 0; t < 40; t++) {
        X = x + (R() - 0.5) * rr * (1 + t * 0.05);
        Z = z + (R() - 0.5) * rr * (1 + t * 0.05);
        if (!blocked(X, H(X, Z) + 0.3, Z) && !(water(X, Z) > H(X, Z) - 0.05) && nrm(X, Z, 1).y > 0.9) break;
      }
      const o = build(k),
        q = 0.92 + R() * 0.16;
      o.userData.sc *= q;
      o.scale.setScalar(o.userData.sc);
      o.position.set(X, H(X, Z), Z); // 一建好就在該在的地方，stream.js 才知道誰離得近
      scene.add(o);
      critters.push({
        k,
        o,
        home: V3(x, 0, z),
        rr,
        pos: V3(X, H(X, Z), Z),
        yaw: R() * 6.28,
        st: 'idle',
        t: R() * 4,
        sp: 0,
        ph: R() * 6,
        id: critters.length * 2.7,
        fa: 0
      });
    }
}
export function updateCritters(dt, time) {
  const night = env_.night > 0.6;
  for (const c of critters) {
    const dx = P.pos.x - c.pos.x,
      dz = P.pos.z - c.pos.z,
      d = Math.hypot(dx, dz),
      bird = c.k === 'hen' || c.k === 'rooster',
      dog = c.k.startsWith('dog'),
      face = Math.atan2(dx, dz);
    c.o.visible = d < 85;
    if (d > 85) continue;
    c.t -= dt;
    let want = 0,
      run = 0;
    const near = bird ? (P.sp > 5 ? 3.2 : 1.3) : 0;
    if (near && d < near && c.st !== 'run') {
      c.st = 'run';
      c.t = 0.8 + R() * 0.8;
      c.fa = face + PI + (R() - 0.5) * 1.4;
    }
    if (dog && c.st !== 'walk' && d < 9 && d > 2.4 && Math.hypot(P.pos.x - c.home.x, P.pos.z - c.home.z) < 34 && !night) {
      c.st = 'follow';
    }
    if (c.st === 'run') {
      run = 1;
      want = bird ? 3.4 : 4;
      c.yaw += angd(c.yaw, c.fa) * Math.min(1, 10 * dt);
      if (c.t < 0) {
        c.st = 'idle';
        c.t = 1 + R() * 2;
      }
    } else if (c.st === 'follow') {
      want = d > 5 ? Math.min(5.2, Math.max(2.2, P.sp)) : 1.5;
      c.yaw += angd(c.yaw, face) * Math.min(1, 5 * dt);
      if (d < 2.4 || d > 13 || Math.hypot(P.pos.x - c.home.x, P.pos.z - c.home.z) > 38) {
        c.st = 'idle';
        c.t = 3 + R() * 4;
        c.rest = 1; // 跟到人身邊就坐下
      }
    } else if (c.st === 'walk') {
      want = bird ? 0.55 : dog ? 1.3 : 0.45;
      c.yaw += clamp(angd(c.yaw, c.fa), -2.4 * dt, 2.4 * dt);
      if (c.t < 0) {
        c.st = R() < 0.7 && !dog ? 'eat' : 'idle';
        c.t = 2 + R() * 5;
      }
    } else if (c.t < 0) {
      if (night) {
        c.st = 'sleep';
        c.t = 9;
      } else if (R() < 0.6) {
        c.st = 'walk';
        c.t = 1.4 + R() * 3;
        c.fa = Math.hypot(c.pos.x - c.home.x, c.pos.z - c.home.z) > c.rr ? Math.atan2(c.home.x - c.pos.x, c.home.z - c.pos.z) : R() * 6.28;
      } else {
        c.st = R() < (dog ? 0.15 : 0.65) ? 'eat' : 'idle';
        c.t = 2 + R() * 5;
        // 狗歇著的時候：站著、坐著或趴下
        c.rest = dog ? [0, 1, 1, 2][(R() * 4) | 0] : 0;
        if (c.rest) c.t += 5;
      }
    }
    c.sp = lerp(c.sp, want, 1 - Math.exp(-7 * dt));
    c.ph += dt * stride(c.o, c.sp);
    if (c.sp > 0.03) {
      c.pos.x += Math.sin(c.yaw) * c.sp * dt;
      c.pos.z += Math.cos(c.yaw) * c.sp * dt;
      collide(c.pos, bird ? 0.16 : 0.32);
      if (water(c.pos.x, c.pos.z) > H(c.pos.x, c.pos.z) + 0.05) {
        c.pos.x -= Math.sin(c.yaw) * c.sp * dt * 2;
        c.pos.z -= Math.cos(c.yaw) * c.sp * dt * 2;
        c.fa = c.yaw + PI;
      }
    }
    c.pos.y = lerp(c.pos.y, ground(c.pos.x, c.pos.z, c.pos.y + 0.5), 1 - Math.exp(-16 * dt));
    const fl = run && bird ? Math.max(0, Math.sin(c.t * 9)) * 0.22 : 0;
    c.o.position.set(c.pos.x, c.pos.y + fl, c.pos.z);
    c.o.rotation.set(0, c.yaw, 0);
    const n = nrm(c.pos.x, c.pos.z, 0.5);
    if (!bird) ((c.o.rotation.x = clamp((n.x * Math.sin(c.yaw) + n.z * Math.cos(c.yaw)) * 0.9, -0.45, 0.45)), (c.o.rotation.order = 'YXZ'));
    c.o.userData.setLod(d < 9 * lodK ? 0 : d < 24 * lodK ? 1 : 2);
    if (d < 55)
      beast(c.o, {
        v: c.sp,
        ph: c.ph,
        t: time,
        id: c.id,
        sl: c.st === 'sleep' ? 1 : 0,
        eat: c.st === 'eat' ? 1 : 0,
        look: d < 6 && (dog || bird) ? clamp(angd(c.yaw, face), -1, 1) : 0,
        al: 0,
        fly: run && bird ? 1 : 0,
        happy: dog && d < 7,
        sit: c.st === 'idle' && c.rest === 1 ? 1 : 0,
        lie: c.st === 'idle' && c.rest === 2 ? 1 : 0,
        tilt: dog && d < 5 && Math.sin(time * 0.7 + c.id) > 0.5 ? 1 : 0, // 歪頭看人
        dt
      });
  }
}
