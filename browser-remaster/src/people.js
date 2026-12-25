// Skinned characters: loading, layered animation (legs move while arms aim), aiming, swimming and movement.
import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { damp, wrap, clamp } from './physics.js';

const LOWER = /hip|leg|foot|toe|thigh|calf|knee|ankle|root|armature/i;
export function createCast(gltfs, info, props = {}, propInfo = {}) {
  const src = gltfs[info.clipsFrom] ? info.clipsFrom : null; const all = {}, B = info.bones || {}, meta = info.clips || {}; const cache = new Map();
  const base = Object.fromEntries((src ? gltfs[src].animations : gltfs.nader.animations).map((c) => [c.name, c]));
  for (const [k, g] of Object.entries(gltfs)) if (k !== src || g.scene) all[k] = { ...base, ...Object.fromEntries((g.animations || []).map((c) => [c.name, c])) };
  // Half-body versions of a clip.
  const half = (clip, up) => { const key = clip.uuid + up; if (!cache.has(key)) cache.set(key, new THREE.AnimationClip(`${clip.name}|${up ? 'up' : 'lo'}`, clip.duration, clip.tracks.filter((t) => LOWER.test(t.name.split('.')[0]) !== up))); return cache.get(key); };
  const ONCE = new Set(['punch', 'punch2', 'punch3', 'kick', 'react', 'jump', 'land', 'fire_pistol', 'fire_rifle', 'reload', 'getin', 'carjack', 'hit']); const q0 = new THREE.Quaternion();
  class Person {
    constructor(kind, name) {
      this.kind = kind; this.name = name || kind; this.root = new THREE.Group(); this.model = clone(gltfs[kind].scene); this.root.add(this.model); this.mixer = new THREE.AnimationMixer(this.model); this.act = {}; this.clips = all[kind];
      this.model.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; } if (o.isBone) { if (o.name === B.head) this.head = o; if (o.name === B.hips) this.hips = o; if (o.name === B.handR) this.handR = o; if (o.name === B.spine) this.spine = o; } });
      if (!this.spine && this.head) { let b = this.head.parent; while (b?.parent?.isBone && !/spine/i.test(b.name)) b = b.parent; this.spine = b; }
      this.root.updateMatrixWorld(true); this.h0 = info.characters?.[kind]?.height || 1.75; this.guns = {};
      Object.assign(this, { x: 0, y: 0, z: 0, h: 0, vx: 0, vy: 0, vz: 0, speed: 0, cur: null, hp: 3, down: 0, busy: 0, onGround: true, lookAt: null, hidden: false, upper: null, aimPitch: 0, pitchNow: 0, swim: false }); this.play('idle', 0); if (this.act.idle) this.act.idle.time = Math.random() * 2;
    }
    action(n) { // lazily built; 'walk|lo' and 'aim_rifle|up' are half-body variants
      if (this.act[n] !== undefined) return this.act[n]; const [b, h] = n.split('|'); let c = this.clips[b]; if (!c) return (this.act[n] = null); if (h) c = half(c, h === 'up'); const a = this.mixer.clipAction(c); if (ONCE.has(b)) { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; } return (this.act[n] = a);
    }
    has(n) { return !!this.clips[n]; }
    place(x, z, h = this.h) { this.x = x; this.z = z; this.h = h; this.vx = this.vz = this.speed = 0; this.y = 0; this.vy = 0; this.gy = undefined; return this; }
    play(n, fade = 0.2, rate = 1) {
      if (!this.has(n)) n = 'idle'; this.want = n; const v = this.upper ? `${n}|lo` : n; const a = this.action(v); if (!a) return; if (this.cur === v) { a.timeScale = rate; return; } const p = this.cur && this.act[this.cur]; a.reset(); a.timeScale = rate; a.enabled = true; a.setEffectiveWeight(1); if (p && fade > 0) { a.fadeIn(fade); p.fadeOut(fade); } else if (p) p.stop(); a.play(); this.cur = v;
    }
    setUpper(n, fade = 0.14) { // null releases the arms back to the full-body clip
      if (n && !this.has(n)) n = null; if (n === this.upper) return; const p = this.upper && this.action(`${this.upper}|up`); const had = !!this.upper; this.upper = n; if (n) { const a = this.action(`${n}|up`); a.reset(); a.setEffectiveWeight(1); a.enabled = true; if (p || fade) a.fadeIn(fade); a.play(); } if (p) p.fadeOut(fade); if (n) this.fix = null; if (had !== !!n && this.want) { const w = this.want; const t = this.cur && this.act[this.cur]?.time; this.play(w, fade); const a = this.act[this.cur]; if (a && t) a.time = t % a.getClip().duration; }
    }
    pulse(n, rate = 1) { const a = this.action(`${n}|up`); if (!a) return; a.reset(); a.timeScale = rate; a.setEffectiveWeight(3); a.fadeOut(a.getClip().duration / rate); a.play(); }
    once(n, dur, rate = 1) { if (this.busy > 0) return false; this.busy = dur; const v = this.upper ? `${n}|lo` : n; if (this.cur === v) { this.act[v]?.stop(); this.cur = null; } this.play(n, 0.07, rate); return true; }
    hold(kind) { // show a weapon in the right hand
      if (this.gunKind === kind) return; if (this.gun) this.gun.visible = false; this.gunKind = kind; this.gun = null; this.fix = null; if (!kind || !props[kind] || !this.handR) return; let g = this.guns[kind];
      if (!g) { g = this.guns[kind] = new THREE.Group(); const m = props[kind].clone(true); m.traverse((o) => { if (o.isMesh) o.castShadow = true; }); g.add(m); const gr = info.grips?.[['pistol', 'smg'].includes(kind) ? 'aim_pistol' : 'aim_rifle'] || info.grip || {}; g.position.fromArray(gr.pos || [0, 0.09, 0.02]); if (gr.rot) g.quaternion.fromArray(gr.rot.length === 4 ? gr.rot : [0, 0, 0, 1]); this.handR.updateWorldMatrix(true, false); const s = new THREE.Vector3().setFromMatrixScale(this.handR.matrixWorld).x || 1; g.scale.setScalar(1 / s); if (s < 0.5 || s > 2) g.position.multiplyScalar(1 / s); this.handR.add(g); const mz = propInfo[kind]?.muzzle || [0, 0.06, 0.3]; g.userData.muzzle = new THREE.Vector3().fromArray(mz); }
      g.visible = true; this.gun = g;
    }
    muzzle(out) { if (!this.gun) return out.set(this.x, (this.gy || 0) + 1.4, this.z); this.root.updateWorldMatrix(true, true); return this.gun.localToWorld(out.copy(this.gun.userData.muzzle)); }
    move(dt, mx, mz, space, o = {}) {
      const sp = Math.hypot(mx, mz); const k = !this.onGround ? 2.2 : sp < 0.1 ? 13 : 9; this.vx = damp(this.vx, mx, k, dt); this.vz = damp(this.vz, mz, k, dt);
      if (o.face != null) this.h = wrap(this.h + clamp(wrap(o.face - this.h), -16 * dt, 16 * dt)); else if (sp > 0.2) this.h = wrap(this.h + wrap(Math.atan2(mx, mz) - this.h) * (1 - Math.exp(-11 * dt))); this.x += this.vx * dt; this.z += this.vz * dt;
      space.circle(this.x, this.z, 0.34, (nx, nz, d, c) => { if (c && this.y > 0.2 && c.h < this.y + (this.gy || 0) + 0.05) return; if (c?.soft) { this.vx *= 0.97; this.vz *= 0.97; return; } this.x += nx * d; this.z += nz * d; });
      const was = this.vy; this.vy -= 17 * dt; this.y += this.vy * dt; if (this.y <= 0) { if (!this.onGround && was < -2.5 && this.busy <= 0.05) { this.landed = -was; this.busy = 0; if (sp < 1) this.once('land', 0.28, 1.2); } this.y = 0; this.vy = 0; this.onGround = true; } this.speed = Math.hypot(this.vx, this.vz);
    }
    jump() { if (!this.onGround || this.busy > 0 || this.swim || this.jumping) return false; this.jumping = 0.11; this.play('jump', 0.05, 1.25); this.busy = 0.36; return true; }
    gait(n, d) { return info.characters?.[this.kind]?.clips?.[n]?.speed || meta[n]?.speed || d; }
    locomote(dt = 0) {
      if (this.jumping) { this.jumping -= dt; if (this.jumping <= 0) { this.jumping = 0; this.vy = 5.6; this.onGround = false; this.y = 0.01; } return; }
      if (this.down > 0) return; if (this.swim) { this.busy = 0; if (this.speed > 0.5) this.play('swim', 0.3, clamp(this.speed / 1.8, 0.7, 1.6)); else this.play('tread', 0.3); return; }
      if (this.busy > 0) return; if (!this.onGround) { if (this.y > 0.15) this.play('fall', 0.22); return; }
      const s = this.speed, w = this.gait('walk', 1.35), r = this.gait('run', 5.7); const run = this.panic && this.has('scared') ? 'scared' : 'run'; if (s < 0.25) this.play(this.idle || 'idle', 0.22); else if (s < (w + r) * 0.45) this.play('walk', 0.18, clamp(s / w, 0.6, 1.8) * (this.back ? -1 : 1)); else { const sp = this.gait('sprint', 8.5); if (run === 'run' && !this.back && !this.upper && this.has('sprint') && s > (r + sp) * 0.5) this.play('sprint', 0.18, clamp(s / sp, 0.8, 1.3)); else this.play(run, 0.16, clamp(s / r, 0.62, 1.5) * (this.back ? -1 : 1)); }
    }
    knock(vx, vz, up = 3) { this.setUpper(null, 0.05); this.down = 0.001; this.busy = 0; this.jumping = 0; this.vx = vx; this.vz = vz; this.vy = up; this.y = 0.02; this.onGround = false; this.play('hit', 0.06, 1.35); if (this.gun) this.gun.visible = false; const s = Math.hypot(vx, vz); if (s > 0.5) this.h = Math.atan2(-vx, -vz); }
    rise() { this.down = 0; this.vx = this.vz = 0; this.y = 0; this.play('idle', 0.5); if (this.gun) this.gun.visible = true; }
    update(dt, ground = 0) {
      if (this.busy > 0) this.busy -= dt; if (this.down > 0) { this.down += dt; this.vy -= 15 * dt; this.y += this.vy * dt; if (this.y < 0) { this.y = 0; this.vy = 0; } const k = Math.exp(-(this.y > 0.05 ? 0.4 : 4.5) * dt); this.vx *= k; this.vz *= k; }
      this.root.visible = !this.hidden; if (this.hidden) return; if (this.far && (this.skip = !this.skip)) { this.owed = (this.owed || 0) + dt; } else { this.animate(dt + (this.owed || 0)); this.owed = 0; } this.gy = damp(this.gy ?? ground, ground, 14, dt); this.root.position.set(this.x, this.y + this.gy, this.z); this.root.rotation.set(0, this.h, 0);
      this.pitchNow = damp(this.pitchNow, this.upper ? this.aimPitch : 0, 18, dt); if (this.upper?.startsWith('aim') && this.gun && this.spine && !this.far) this.square(dt, this.h, this.pitchNow); else if (Math.abs(this.pitchNow) > 0.01 && this.spine) this.bend(this.spine, -this.pitchNow, 0); if (this.lookAt && this.head && this.down === 0 && !this.upper) this.aim();
    }
    // Turns the chest until the barrel really points along (yaw, pitch), whatever the legs are doing.
    square(dt, yaw, pitch) { const f = (this.fix ||= { y: 0, p: 0, t: 0 }); f.t += dt; const y0 = wrap(yaw - this.h); this.bend(this.spine, -(pitch + f.p), y0 + f.y); if (f.t < 0.16) return; this.root.updateWorldMatrix(true, true); const d = Person.v.set(0, 0, 1).transformDirection(this.gun.matrixWorld), flat = Math.hypot(d.x, d.z), k = 1 - Math.exp(-11 * dt); if (flat > 0.35) f.y = clamp(f.y - clamp(wrap(Math.atan2(d.x, d.z) - yaw), -0.6, 0.6) * k, -1.1, 1.1); f.p = clamp(f.p + clamp(pitch - Math.asin(clamp(d.y, -1, 1)), -0.5, 0.5) * k, -0.45, 0.45); }
    // Runs the clips. The mixer skips bones whose value did not change, so undo last frame's bends on those first.
    animate(dt) { this.mixer.update(dt); for (const b of [this.spine, this.head]) { if (!b) continue; const m = (b.userData.m ||= { a: b.quaternion.clone(), z: null }); if (m.z && b.quaternion.equals(m.z)) b.quaternion.copy(m.a); m.a.copy(b.quaternion); m.z = null; } }
    // Rotates a bone by pitch and yaw in the character's own frame, on top of the clip.
    bend(bone, pitch, yaw) { bone.parent.updateWorldMatrix(true, false); const pq = bone.parent.getWorldQuaternion(Person.q), w = Person.q2.setFromEuler(Person.e.set(pitch, yaw, 0, 'YXZ')), b = Person.q3.setFromAxisAngle(Person.u, this.h); const rot = b.clone().multiply(w).multiply(b.clone().invert()); bone.quaternion.premultiply(q0.copy(pq).invert().multiply(rot).multiply(pq)); const m = bone.userData.m; if (m) (m.z ||= new THREE.Quaternion()).copy(bone.quaternion); }
    aim() { const p = Person.v.copy(this.lookAt); const dy = p.y - ((this.gy || 0) + this.y + this.h0 * 0.93), dx = p.x - this.x, dz = p.z - this.z; this.bend(this.head, -clamp(Math.atan2(dy, Math.hypot(dx, dz)), -0.4, 0.4) * 0.8, clamp(wrap(Math.atan2(dx, dz) - this.h), -1.05, 1.05) * 0.75); }
    headPos(out = new THREE.Vector3()) { if (!this.head) return out.set(this.x, this.y + this.h0 * 0.92, this.z); this.root.updateMatrixWorld(true); return this.head.getWorldPosition(out); }
    showHead(on) { if (this.head && this.headOn !== on) { this.headOn = on; } if (this.head) this.head.scale.setScalar(on ? 1 : 0.001); }
    sit(parent, seat, clip = 'drive') { this.setUpper(null, 0); this.down = 0; this.busy = 0; this.jumping = 0; this.cur = null; this.mixer.stopAllAction(); this.play(clip, 0); parent.add(this.root); this.root.position.set(0, 0, 0); this.root.rotation.set(0, 0, 0); this.mixer.update(0.05); this.root.updateMatrixWorld(true); parent.updateWorldMatrix(true, false); const inv = parent.matrixWorld.clone().invert(); const hp = this.hips ? this.hips.getWorldPosition(new THREE.Vector3()).applyMatrix4(inv) : new THREE.Vector3(0, 0.6, 0); this.root.position.set(seat[0] - hp.x, seat[1] - hp.y, seat[2] - hp.z); this.root.visible = true; this.seated = true; }
    unsit(scene) { this.seated = false; scene.add(this.root); this.cur = null; this.mixer.stopAllAction(); this.upper = null; this.play('idle', 0); }
  }
  Person.v = new THREE.Vector3(); Person.q = new THREE.Quaternion(); Person.q2 = new THREE.Quaternion(); Person.q3 = new THREE.Quaternion(); Person.e = new THREE.Euler(); Person.u = new THREE.Vector3(0, 1, 0);
  return { Person, kinds: Object.keys(all), clips: meta };
}
