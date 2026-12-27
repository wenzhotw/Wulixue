// 物靈與野生鳥獸：警覺、逃跑、衝撞
import {H, V3, angd, clamp, lerp, nrm} from './core.js';
import {build} from './build.js';
import {blocked, collide, ground, scene, water} from './land.js';
import {env_} from './sky.js';
import {ELDERS, SPIRITS, WILD} from './data.js';
import {pose as beast, stride} from './fauna.js';
import {PI, R, lodK} from './anim.js';
import {P} from './hero.js';
// ---- 物靈
export const spirits = [];
// 出生點移到附近較平的地方；涉水的鳥移到淺灘
const flat = (p, wade) => {
  let b = null;
  for (let k = 0; k < (wade ? 260 : 60); k++) {
    const r = k * (wade ? 0.22 : 0.33),
      x = p[0] + Math.cos(k * 2.4) * r,
      z = p[1] + Math.sin(k * 2.4) * r,
      wl = water(x, z),
      dp = wl > -50 ? wl - H(x, z) : -1;
    if (wade === 'shore') {
      if (
        wl > -50 &&
        dp < -0.04 &&
        dp > -1.5 &&
        nrm(x, z, 1.5).y > 0.72 &&
        [0, 1, 2, 3, 4, 5, 6, 7].every(q => {
          const X = x + Math.cos(q * 0.785) * 2.2,
            Z = z + Math.sin(q * 0.785) * 2.2,
            h = H(X, Z);
          return ground(X, Z) - h < 0.02 && !blocked(X, h + 0.5, Z);
        })
      ) {
        p[0] = x;
        p[1] = z;
        return;
      }
      continue;
    }
    if (wade) {
      if (dp > 0.04 && dp < 0.3) {
        p[0] = x;
        p[1] = z;
        return;
      }
      continue;
    }
    if (wl > -50) continue;
    const n = nrm(x, z, 3).y,
      q = n - r * 0.004;
    if (!b || q > b[0]) b = [q, x, z];
    if (n > 0.95) break;
  }
  if (b) {
    p[0] = b[1];
    p[1] = b[2];
  }
};
export function buildSpirits() {
  for (const s of [...SPIRITS, ...WILD])
    for (const p of s.spawn) if (!p[3]) flat(p, ['beiwa', 'hukong', 'suodu', 'zixiao'].includes(s.id) ? 'shore' : s.wade);
  for (const s of [...SPIRITS, ...WILD])
    for (const [x, z, n] of s.spawn)
      for (let i = 0; i < n; i++) {
        const wd = s.lat ? 1 : 0,
          hx = x + (i ? (R() - 0.5) * (wd ? 5 : 7) : 0),
          hz = z + (i ? (R() - 0.5) * (wd ? 5 : 7) : 0),
          o = build(s.herd ? s.herd[i % s.herd.length] : s.id),
          kk = 0.92 + R() * 0.16;
        o.scale.setScalar((o.userData.sc || s.scale) * kk);
        if (o.userData.sc) o.userData.sc *= kk;
        o.position.set(hx, H(hx, hz), hz);
        scene.add(o);
        spirits.push({
          s,
          o,
          p: o.userData.parts,
          home: V3(hx, 0, hz),
          pos: V3(hx, H(hx, hz), hz),
          yaw: R() * 6.28,
          st: 'idle',
          t: R() * 4,
          al: 0,
          ph: R() * 6,
          y: 0,
          vy: 0,
          sp: 0,
          tgt: null,
          bait: null,
          id: spirits.length
        });
      }
  for (const e of ELDERS) {
    const b = SPIRITS.find(s => s.id === e.id),
      p = [e.x, e.z, 1];
    flat(p, e.id === 'suodu' ? 'shore' : 0);
    e.x = p[0];
    e.z = p[1];
    const s = {
        ...b,
        old: 1,
        n: '老' + b.n,
        where: e.w,
        flee: 'charge',
        see: b.see * 1.15,
        r: b.r * 2.1,
        speed: Math.min(5, b.speed * 1.1),
        wary: 1.1,
        spawn: [p]
      },
      o = build(b.id);
    o.userData.sc = (e.id === 'jingqiang' ? 1.95 : 1.12) / o.userData.h;
    o.scale.setScalar(o.userData.sc);
    o.position.set(p[0], H(p[0], p[1]), p[1]);
    scene.add(o);
    spirits.push({
      s,
      o,
      p: o.userData.parts,
      home: V3(p[0], 0, p[1]),
      pos: V3(p[0], H(p[0], p[1]), p[1]),
      yaw: R() * 6.28,
      st: 'idle',
      t: R() * 4,
      al: 0,
      ph: R() * 6,
      y: 0,
      vy: 0,
      sp: 0,
      tgt: null,
      bait: null,
      id: spirits.length,
      hp: 3,
      rg: 0
    });
  }
}
const active = s => {
  const t = env_.t;
  return s.h0 == null ? true : s.h0 < s.h1 ? t > s.h0 && t < s.h1 : t > s.h0 || t < s.h1;
};
export const unseen = c => !c.dragon && c.al < 0.22 && ['idle', 'walk', 'eat', 'sleep'].includes(c.st),
  behind = c => !c.dragon && Math.abs(angd(c.yaw, Math.atan2(P.pos.x - c.pos.x, P.pos.z - c.pos.z))) > 1.95;
export const center = c =>
    c.dragon
      ? c.o.position
      : V3(c.pos.x, c.pos.y + c.y + (c.hop || 0) + c.o.userData.h * c.o.scale.x * (c.s.id === 'jingqiang' ? 0.52 : 0.55), c.pos.z),
  topOf = c => c.o.userData.h * c.o.scale.x;
export function updateSpirits(dt, time, baits, ev) {
  for (const c of spirits) {
    const s = c.s,
      dx = P.pos.x - c.pos.x,
      dz = P.pos.z - c.pos.z,
      d = Math.hypot(dx, dz);
    c.d = d;
    const act = active(s);
    if (!act && (d > 24 || c.gone)) {
      c.gone = true;
      c.o.visible = false;
      c.al = 0;
      continue;
    }
    if (act && c.gone) {
      if (d < 18 && s.id !== 'dengying') continue;
      c.gone = false;
      c.pos.copy(c.home);
      c.st = 'idle';
    }
    c.o.visible = d < 130 && !(c.st === 'away');
    if (d > 110) {
      if (c.st !== 'idle') {
        c.st = 'idle';
        c.pos.x = c.home.x;
        c.pos.z = c.home.z;
        c.y = 0;
        c.al = 0;
      }
      continue;
    }
    const face = Math.atan2(dx, dz),
      calm = c.st === 'idle' || c.st === 'walk' || c.st === 'eat' || c.st === 'sleep' || c.st === 'watch';
    // 警覺
    if (calm) {
      const fov = Math.abs(angd(c.yaw, face)) < 1.2 ? 1.25 : 0.6,
        see = s.see * (c.st === 'sleep' ? 0.45 : c.st === 'eat' ? 0.4 : 1);
      const near = 1 - d / (see * (0.45 + 0.55 * Math.min(1, P.noise)));
      if (near > 0) c.al += dt * near * P.noise * s.wary * fov * 1.15 * (P.glide ? 0.6 : 1);
      else c.al -= dt * 0.22;
      if (d < 1.6) c.al += dt * 2.2;
      c.al = clamp(c.al);
      if (c.tame) c.al = Math.min(c.al, 0.6);
      if (c.al >= 1) {
        c.al = 1;
        c.rg = 0;
        ev.spot(c);
        if (s.flee === 'charge' && d < (s.old ? 19 : 13)) {
          c.st = 'wind';
          c.t = 0.75;
        } else if (s.flee === 'hide') {
          c.st = 'hide';
          c.t = 5;
        } else {
          c.st = 'flee';
          c.t = s.flee === 'hop' ? 3.4 : 4.2;
          c.fa = face + PI + (R() - 0.5) * 0.8;
        }
      } else if (c.al > 0.45 && c.st !== 'eat' && c.st !== 'watch') {
        c.st = 'watch';
        c.t = 1.5;
        if (!(c.wt > time)) {
          c.wt = time + 2.5;
          ev.watch(c);
        }
      }
      if (!['idle', 'walk', 'eat', 'sleep', 'watch'].includes(c.st) && c.bait) {
        c.bait.eat = false;
        c.bait = null;
      }
    }
    c.cool = Math.max(0, (c.cool || 0) - dt);
    // 餌
    if (calm && c.st !== 'sleep' && c.st !== 'watch' && c.al < 0.8)
      for (const b of baits)
        if (b.on && !b.eat && b.o.position.distanceTo(c.pos) < 15) {
          c.bait = b;
          if (c.st !== 'eat') {
            c.st = 'walk';
            c.tgt = b.o.position;
          }
          break;
        }
    if (c.st !== 'idle') c.graze = false;
    let want = 0,
      run = 0;
    c.t -= dt;
    switch (c.st) {
      case 'idle':
        if (!(c.gt > 0)) {
          c.gt = 2.5 + R() * 5;
          c.graze = R() < 0.45;
        }
        c.gt -= dt;
        if (c.t < 0) {
          c.graze = false;
          if (R() < (env_.night > 0.5 && s.h1 && s.h0 < s.h1 ? 0.6 : 0.17)) {
            c.st = 'sleep';
            c.t = 16 + R() * 14;
          } else {
            c.st = 'walk';
            const a = R() * 6.28,
              r = 2 + R() * 6;
            c.tgt = V3(c.home.x + Math.cos(a) * r, 0, c.home.z + Math.sin(a) * r);
            c.t = 7;
          }
        }
        break;
      case 'walk':
        {
          const t = c.tgt,
            ax = t.x - c.pos.x,
            az = t.z - c.pos.z,
            q = Math.hypot(ax, az);
          if (q < 0.55 * c.o.scale.x) {
            if (c.bait && c.bait.on) {
              c.st = 'eat';
              c.bait.eat = true;
              c.t = 9;
              ev.eat(c);
            } else {
              c.st = 'idle';
              c.t = 2 + R() * 4;
            }
          } else {
            want = s.speed * 0.5;
            c.yaw += clamp(angd(c.yaw, Math.atan2(ax, az)), -3 * dt, 3 * dt);
          }
          if (c.t < 0 && !c.bait) {
            c.st = 'idle';
            c.t = 2;
          }
          if (c.bait && !c.bait.on) {
            c.bait = null;
            c.st = 'idle';
            c.t = 1;
          }
        }
        break;
      case 'eat':
        if (c.t < 0 || !c.bait) {
          if (c.bait) {
            c.bait.on = false;
            c.bait.o.visible = false;
          }
          c.bait = null;
          c.st = 'idle';
          c.t = 2;
        }
        break;
      case 'sleep':
        if (c.t < 0) {
          c.st = 'idle';
          c.t = 2;
        }
        break;
      case 'watch':
        c.yaw += angd(c.yaw, face) * Math.min(1, 5 * dt);
        if (c.t < 0) ((c.st = 'idle'), (c.t = 1.5 + R() * 2));
        break;
      case 'wind':
        c.yaw += angd(c.yaw, face) * Math.min(1, 9 * dt);
        if (c.t < 0) {
          c.st = 'charge';
          c.t = 1.35;
          c.hit = false;
        }
        break;
      case 'charge':
        want = 10.5;
        run = 1;
        c.yaw += clamp(angd(c.yaw, face), -0.7 * dt, 0.7 * dt);
        const kr = s.old ? 1.6 : 1;
        if (!c.hit && P.inv > 0 && d < 2.5 * kr) {
          c.hit = true;
          c.dz = 1;
          ev.dodge(c);
        }
        if (!c.hit && d < 1.35 * kr && Math.abs(P.pos.y - c.pos.y) < 1.1) {
          c.hit = true;
          ev.hit(c);
        }
        if (c.t < 0 || (c.dz && c.t < 0.9)) {
          if (c.dz) {
            c.dz = 0;
            c.st = 'daze';
            c.t = 4.2;
            c.al = 0.4;
          } else if (s.old && !c.tame && d < 24 && (c.rg = (c.rg || 0) + 1) < 4 && P.stun <= 0) {
            c.st = 'wind';
            c.t = 1.05;
            c.dz = 0;
          } else {
            c.st = 'flee';
            c.t = s.old ? 1.6 : 2.6;
            c.fa = face + PI;
          }
        }
        break;
      case 'daze':
        if (c.t < 0) {
          c.st = 'flee';
          c.t = 2.6;
          c.fa = face + PI;
        }
        break;
      case 'hide':
        if (d < 6 && P.noise > 0.5) c.t = Math.max(c.t, 2.5);
        if (c.t < 0) {
          c.st = 'idle';
          c.t = 3;
          c.al = 0.2;
        }
        break;
      case 'flee':
        run = 1;
        want = s.flee === 'fly' || s.flee === 'glide' ? s.speed * 2.6 : s.speed * (s.move === 'hop' ? 1.7 : 1.75);
        c.yaw += clamp(angd(c.yaw, c.fa), -6 * dt, 6 * dt);
        if (s.old && c.t < 0) {
          c.st = 'idle';
          c.t = 2;
          c.al = 0.2;
        } else if (c.t < 0) {
          if (d > 30 || s.flee === 'fly') {
            c.st = 'away';
            c.t = 7;
          } else {
            c.st = 'idle';
            c.t = 2;
            c.al = 0.25;
            c.home.set(c.pos.x, 0, c.pos.z);
          }
        }
        break;
      case 'away':
        if (c.t < 0) {
          if (d < 16) {
            c.t = 3;
            break;
          }
          const q = s.spawn[(R() * s.spawn.length) | 0];
          c.home.set(q[0] + (R() - 0.5) * 5, 0, q[1] + (R() - 0.5) * 5);
          if (Math.hypot(c.home.x - P.pos.x, c.home.z - P.pos.z) < 16) break;
          c.pos.copy(c.home);
          c.pos.y = H(c.pos.x, c.pos.z);
          c.y = 0;
          c.al = 0;
          c.st = 'idle';
          c.t = 3;
        }
        break;
    }
    c.sp = lerp(c.sp, want, 1 - Math.exp(-7 * dt));
    let hop = 0;
    if (s.move === 'hop') {
      const f = run ? 3.0 : 1.6;
      if (c.sp > 0.2) {
        c.ph += dt * f;
        const q = c.ph % 1;
        hop = Math.sin(Math.min(1, q / 0.62) * PI) * (run ? 0.75 : 0.32);
        if (q > 0.62) want = 0;
        const mv = q < 0.62 ? c.sp * 1.7 : 0;
        c.pos.x += Math.sin(c.yaw) * mv * dt;
        c.pos.z += Math.cos(c.yaw) * mv * dt;
      }
    } else {
      const mv = c.st === 'hide' ? 0 : c.sp;
      c.ph += dt * stride(c.o, mv);
      c.pos.x += Math.sin(c.yaw) * c.sp * dt;
      c.pos.z += Math.cos(c.yaw) * c.sp * dt;
    }
    if (c.sp > 0.3 && c.y < 1) collide(c.pos, s.r);
    c.pos.x = clamp(c.pos.x, -430, 430);
    c.pos.z = clamp(c.pos.z, -430, 430);
    let g = c.d < 70 ? ground(c.pos.x, c.pos.z, c.pos.y - c.y + 0.5) : H(c.pos.x, c.pos.z);
    const wl = water(c.pos.x, c.pos.z);
    if (c.wet && wl <= g) c.shake = 1.4; // 一上岸先甩水
    c.wet = wl > g; // 涉水時腳抬高一點
    c.shake = Math.max(0, (c.shake || 0) - dt);
    if (wl > g) g = s.id === 'hukong' || (s.wade && wl - g < 0.42) ? g : Math.max(g, wl - (s.move === 'hop' ? 0.12 : 0.25 * c.o.scale.x));
    c.pos.y = lerp(c.pos.y, g, 1 - Math.exp(-18 * dt));
    let ty = s.move === 'hover' ? 0.75 + Math.sin(time * 1.6 + c.id) * 0.22 : 0;
    if (c.st === 'flee' && s.flee === 'fly') ty = 2 + (4.2 - c.t) * 3.4;
    if (c.st === 'flee' && s.flee === 'glide') ty = Math.max(0.0, Math.sin(clamp((4.2 - c.t) / 3.6) * PI) * 5);
    c.y = lerp(c.y, ty, 1 - Math.exp(-3.5 * dt));
    pose(c, dt, time, hop, run, face, d);
  }
}
const LOD_ = d => (d < 11 * lodK ? 0 : d < 30 * lodK ? 1 : 2);
function pose(c, dt, t, hop, run, face, d) {
  const {s, o} = c,
    u = o.userData,
    prev = c.hop || 0;
  c.hop = hop;
  o.position.set(c.pos.x, c.pos.y + c.y + hop, c.pos.z);
  o.rotation.y = c.yaw;
  u.setLod(LOD_((d * 9) / (6 + topOf(c) * 5)));
  // 順著坡面傾斜
  if (c.y < 0.2 && s.move === 'walk') {
    const n = nrm(c.pos.x, c.pos.z, 0.5),
      sy = Math.sin(c.yaw),
      cy = Math.cos(c.yaw);
    o.rotation.order = 'YXZ';
    o.rotation.x = lerp(o.rotation.x, clamp(Math.atan2(n.x * sy + n.z * cy, n.y), -0.6, 0.6) * 0.85, 0.2);
    o.rotation.z = lerp(o.rotation.z, -clamp(Math.atan2(n.x * cy - n.z * sy, n.y), -0.4, 0.4) * 0.6, 0.2);
  } else {
    o.rotation.x = lerp(o.rotation.x, s.id === 'zhangwu' && c.y > 0.35 ? 0.1 : 0, 0.15);
    o.rotation.z *= 0.85;
  }
  if (s.id === 'macaque') {
    if (!(u.sn > t)) {
      u.sn = t + 5 + R() * 9;
      u.sw = R() < 0.65;
    }
    const w = c.st === 'idle' && c.al < 0.45 && u.sw && !c.graze ? 1 : 0;
    u.st = lerp(u.st || 0, w, 1 - Math.exp(-3 * dt));
  }
  if (d > 60 && (c.fr = (c.fr || 0) + 1) % 3) return;
  const calm = c.al > 0.3 && c.st !== 'flee' && c.st !== 'charge';
  beast(o, {
    v: c.st === 'hide' ? 0 : c.sp,
    ph: c.ph,
    t,
    id: c.id * 1.7,
    sl: c.st === 'sleep' ? 1 : 0,
    daze: c.st === 'daze',
    eat: c.st === 'eat' || c.graze ? 1 : 0,
    look: calm ? clamp(angd(c.yaw, face), -1, 1) : Math.sin(t * 0.6 + c.id * 2) * 0.3,
    al: c.al,
    fly: s.id === 'lanxin' || s.id === 'egret' || s.id === 'zixiao' ? c.y > 0.15 : s.id === 'zhangwu' ? c.y > 0.35 : false,
    hop,
    air: clamp(((hop - prev) / Math.max(dt, 0.001)) * 0.6, -1, 1),
    hide: c.st === 'hide',
    wind: c.st === 'wind',
    charge: c.st === 'charge',
    wade: c.wet,
    shake: c.sp < 3 ? Math.sin((c.shake / 1.4) * PI) : 0,
    dt
  });
}
