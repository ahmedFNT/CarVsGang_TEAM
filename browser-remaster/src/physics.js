// 2D (XZ) collision world and the car handling model.
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const damp = (a, b, k, dt) => b + (a - b) * Math.exp(-k * dt);
export const wrap = (a) => { a = (a + Math.PI) % (Math.PI * 2); return a < 0 ? a + Math.PI : a - Math.PI; };

export class Space {
  constructor(colliders, bounds) {
    this.cell = 12; this.map = new Map(); this.bounds = bounds; this.stamp = 0;
    this.items = colliders.map((c) => ({ rot: 0, h: 3, ...c, alive: true, seen: 0 }));
    for (const c of this.items) {
      if (c.type === 'box') { c.c = Math.cos(c.rot); c.s = Math.sin(c.rot); c.R = Math.hypot(c.hx, c.hz); } else c.R = c.r;
      const n = this.cell; for (let i = Math.floor((c.x - c.R) / n); i <= Math.floor((c.x + c.R) / n); i++) for (let j = Math.floor((c.z - c.R) / n); j <= Math.floor((c.z + c.R) / n); j++) { const k = i * 4096 + j; let a = this.map.get(k); if (!a) this.map.set(k, a = []); a.push(c); }
    }
  }
  // Calls fn(nx, nz, depth, collider) for each overlap of a circle.
  circle(x, z, r, fn) {
    const n = this.cell, s = ++this.stamp;
    for (let i = Math.floor((x - r) / n); i <= Math.floor((x + r) / n); i++) for (let j = Math.floor((z - r) / n); j <= Math.floor((z + r) / n); j++) {
      const a = this.map.get(i * 4096 + j); if (!a) continue;
      for (const c of a) {
        if (c.seen === s || !c.alive) continue; c.seen = s; const dx = x - c.x, dz = z - c.z;
        if (c.type === 'circle') { const d2 = dx * dx + dz * dz, R = r + c.r; if (d2 < R * R) { const d = Math.sqrt(d2) || 1e-4; fn(dx / d, dz / d, R - d, c); } continue; }
        const lx = dx * c.c - dz * c.s, lz = dx * c.s + dz * c.c; const qx = clamp(lx, -c.hx, c.hx), qz = clamp(lz, -c.hz, c.hz); let ex = lx - qx, ez = lz - qz; let d = Math.hypot(ex, ez), dep;
        if (d > r) continue;
        if (d > 1e-5) { ex /= d; ez /= d; dep = r - d; } else { const px = c.hx - Math.abs(lx), pz = c.hz - Math.abs(lz); if (px < pz) { ex = Math.sign(lx) || 1; ez = 0; dep = px + r; } else { ex = 0; ez = Math.sign(lz) || 1; dep = pz + r; } }
        fn(ex * c.c + ez * c.s, -ex * c.s + ez * c.c, dep, c);
      }
    }
    const b = this.bounds; if (b) { if (x < b.minX + r) fn(1, 0, b.minX + r - x, null); if (x > b.maxX - r) fn(-1, 0, x - b.maxX + r, null); if (z < b.minZ + r) fn(0, 1, b.minZ + r - z, null); if (z > b.maxZ - r) fn(0, -1, z - b.maxZ + r, null); }
  }
  // Distance along a ray until something solid taller than the ray, for camera collision.
  ray(x, y, z, dx, dy, dz, len, r = 0.25) {
    let t = 0.4; while (t < len) { let hit = false; const yy = y + dy * t; this.circle(x + dx * t, z + dz * t, r, (a, b, d, c) => { if (c && !c.soft && c.h > yy && (c.type === 'box' || c.r > 0.45)) hit = true; }); if (hit) return Math.max(0.5, t - 0.35); t += 0.3; } return len;
  }
  // Exact 3D ray against colliders (for bullets and sight). Returns distance, normal and collider.
  hitRay(ox, oy, oz, dx, dy, dz, len, sight = false) {
    const n = this.cell, st = ++this.stamp, h = Math.hypot(dx, dz) || 1e-6; let best = len, bn = null, bc = null; const steps = Math.ceil(len * h / (n * 0.5)) + 1;
    for (let k = 0; k <= steps; k++) { const t0 = k * n * 0.5 / h; if (t0 > best + n) break; const cx = Math.floor((ox + dx * t0) / n), cz = Math.floor((oz + dz * t0) / n);
      for (let i = cx - 1; i <= cx + 1; i++) for (let j = cz - 1; j <= cz + 1; j++) { const a = this.map.get(i * 4096 + j); if (!a) continue; for (const c of a) {
        if (c.seen === st || !c.alive || c.shot === false || (c.soft && sight)) continue; c.seen = st; const px = ox - c.x, pz = oz - c.z; let t, nx, nz;
        if (c.type === 'circle') { const A = dx * dx + dz * dz, B = px * dx + pz * dz, C = px * px + pz * pz - c.r * c.r, D = B * B - A * C; if (D < 0 || C < 0) continue; t = (-B - Math.sqrt(D)) / A; nx = (px + dx * t) / c.r; nz = (pz + dz * t) / c.r; }
        else { const lx = px * c.c - pz * c.s, lz = px * c.s + pz * c.c, mx = dx * c.c - dz * c.s, mz = dx * c.s + dz * c.c; const ax = (-c.hx * Math.sign(mx || 1) - lx) / (mx || 1e-9), bx = (c.hx * Math.sign(mx || 1) - lx) / (mx || 1e-9), az = (-c.hz * Math.sign(mz || 1) - lz) / (mz || 1e-9), bz = (c.hz * Math.sign(mz || 1) - lz) / (mz || 1e-9); t = Math.max(ax, az); if (t > Math.min(bx, bz) || t < 0) continue; const ex = ax > az ? -Math.sign(mx) : 0, ez = ax > az ? 0 : -Math.sign(mz); nx = ex * c.c + ez * c.s; nz = -ex * c.s + ez * c.c; }
        if (t < 0 || t >= best) continue; const y = oy + dy * t; if (y > (c.y0 || 0) + c.h || y < -4) continue; best = t; bn = [nx, nz]; bc = c; } } }
    return { t: best, n: bn, c: bc };
  }
  free(x, z, r) { let ok = true; this.circle(x, z, r, () => { ok = false; }); return ok; }
}

// Handling presets per vehicle: power (m/s^2), top speed (m/s), tyre grip, mass, drive bias.
export const HANDLING = {
  player_car: { power: 11.5, top: 62, grip: 1.28, mass: 1.25, rear: 1 }, super: { power: 15.5, top: 82, grip: 1.55, mass: 1.05, rear: 0.7 }, classic: { power: 9, top: 52, grip: 1.08, mass: 1.1, rear: 1 }, offroad: { power: 8.6, top: 43, grip: 1.1, mass: 1.75, rear: 0.5, soft: 1 },
  pickup: { power: 8.4, top: 45, grip: 1.04, mass: 1.6, rear: 1, soft: 0.6 }, sedan: { power: 7.6, top: 46, grip: 1.12, mass: 1, rear: 0 }, taxi: { power: 7.8, top: 46, grip: 1.1, mass: 1.05, rear: 0 }, van: { power: 6.6, top: 40, grip: 0.98, mass: 1.6, rear: 0 },
};
const G9 = 9.81;
export class CarBody {
  constructor(spec, o = {}) {
    this.L = spec.length || 4.6; this.W = spec.width || 1.9; this.wb = spec.wheelbase || 2.8; this.mass = o.mass || 1; this.power = o.power || 9.5; this.top = o.top || 54; this.mu = o.grip || 1.15; if (this.mu > 5) this.mu /= 13; this.mu *= 1.22; this.rear = o.rear ?? 1; this.softRoad = o.soft || 0;
    Object.assign(this, { x: 0, z: 0, h: 0, vx: 0, vz: 0, yaw: 0, steer: 0, rpm: 0, gear: 1, slip: 0, spin: 0, wheelspin: 0, pitch: 0, roll: 0, pv: 0, rv: 0, heave: 0, hv: 0, ax: 0, ay: 0, stun: 0, shift: 0, air: 0, sunk: 0, px: 0, pz: 0, ph: 0 });
    this.r = this.W * 0.5; const o1 = this.L / 2 - this.r; this.offs = [o1, o1 * 0.33, -o1 * 0.33, -o1]; this.input = { throttle: 0, brake: 0, steer: 0, hand: 0, nitro: false };
  }
  set(x, z, h) { Object.assign(this, { x, z, h, vx: 0, vz: 0, yaw: 0, steer: 0, slip: 0, sunk: 0, px: x, pz: z, ph: h, stun: 0 }); }
  get vf() { return this.vx * Math.sin(this.h) + this.vz * Math.cos(this.h); }
  get speed() { return Math.hypot(this.vx, this.vz); }
  // Interpolated pose between physics steps, so motion is smooth at any refresh rate.
  lerpPose(k) { return { x: this.px + (this.x - this.px) * k, z: this.pz + (this.z - this.pz) * k, h: this.ph + wrap(this.h - this.ph) * k }; }
  step(dt, space, env, onHit) {
    this.px = this.x; this.pz = this.z; this.ph = this.h;
    const i = this.input, s = Math.sin(this.h), c = Math.cos(this.h); let vf = this.vx * s + this.vz * c, vr = -this.vx * c + this.vz * s; const v0 = vf, sp = Math.abs(vf);
    const ctl = this.stun > 0 || this.dead ? 0 : 1; if (this.stun > 0) this.stun -= dt; const th = i.throttle * ctl, br = i.brake * ctl, hand = i.hand;
    // surface: grip and rolling drag
    const surf = env.surface ? env.surface(this.x, this.z) : 'road'; const bite = this.ai && !this.player ? 1 : lerp(3, 1.55, clamp((sp - 8) / 38, 0, 1)); let mu = this.mu * bite * (1 - (env.wet || 0) * 0.15), roll = 0; this.surf = surf; const sf = this.softRoad;
    if (surf === 'sand') { mu *= 0.66 + sf * 0.2; roll = 1.9 - sf * 1.3; } else if (surf === 'grass') { mu *= 0.78 + sf * 0.16; roll = 0.9 - sf * 0.6; } else if (surf === 'water') { mu *= 0.5; roll = 5 + sp * 0.5; }
    // longitudinal
    const top = this.top * (i.nitro ? 1.22 : 1); let drive = 0; if (this.shift > 0) this.shift -= dt;
    if (th > 0) drive = th * (vf < -0.5 ? 15 : this.power * (i.nitro ? 1.75 : 1) * clamp(1.1 - Math.pow(sp / top, 2), -0.3, 1) * (this.shift > 0 ? 0.35 : 1));
    if (br > 0) drive -= vf > 0.8 ? br * 15 * Math.min(1, mu) : br * 6 * clamp(1 - sp / 13, 0, 1);
    if (hand) drive -= clamp(vf * 2.2, -4.2, 4.2); drive -= Math.sign(vf) * Math.abs(i.steer) * clamp((sp - 9) / 16, 0, 1) * (this.ai && !this.player ? 0 : 8.5) * (hand ? 0 : 1); drive -= vf * 0.028 + vf * sp * 0.0009 + Math.sign(vf) * Math.min(sp * 2, 0.35 + roll + (th || br ? 0 : 1.1));
    // steering: fast but speed-sensitive, with automatic counter-steer in a slide
    const slide = sp > 4 ? Math.atan2(vr, sp) * Math.sign(vf) : 0; // + = moving toward the car's right
    const peak = 0.17 + 0.05 * clamp(1 - sp / 30, 0, 1); const maxLock = Math.min(0.62, peak + this.wb * mu * G9 / Math.max(sp * sp, 1) * 1.05);
    let want = i.steer * maxLock * ctl; if (sp > 6) want += clamp(slide * (hand ? 0.35 : 0.72), -0.42, 0.42); want = clamp(want, -0.62, 0.62);
    const rate = (Math.abs(want) < Math.abs(this.steer) || want * this.steer < 0 ? 9 : 5.6) * lerp(1.2, 0.8, clamp(sp / 45, 0, 1)); this.steer += clamp(want - this.steer, -rate * dt, rate * dt);
    // bicycle model with load transfer and saturating tyres. Right turn = negative yaw.
    const a = this.wb * 0.5, tr = clamp(this.ax * 0.035, -0.28, 0.28), Nf = 0.5 - tr * 0.5, Nr = 0.5 + tr * 0.5; const yr = -this.yaw; // yaw to the right
    if (sp > 3.2) {
      const af = Math.atan2(vr + yr * a, sp) - this.steer * Math.sign(vf), ar = Math.atan2(vr - yr * a, sp); const tyre = (al) => Math.sin(1.45 * Math.atan(11 * al));
      const push = clamp((th * this.power * (i.nitro ? 1.5 : 1) * this.rear) / (mu * G9 * 1.9), 0, 0.62) * (sp < 30 ? 1 : 0.6); const muR = mu * (hand ? 0.36 : 1.2) * Math.sqrt(1 - push * push);
      const Ff = -mu * G9 * 2 * Nf * tyre(af) * 0.5, Fr = -muR * G9 * 2 * Nr * tyre(ar) * 0.5; const k = this.L * this.L * 0.06 + 0.25;
      vr += (Ff * Math.cos(this.steer) + Fr) * dt; let yv = yr + (Ff * a - Fr * a) / k * dt; yv *= Math.exp(-(hand ? 0.5 : 1.1) * dt); if (!hand) yv *= Math.exp(-clamp(Math.abs(slide) - 0.2, 0, 0.6) * 26 * dt); const cap = mu * G9 * 1.6 / sp + 0.35; if (!hand) yv = clamp(yv, -cap, cap); this.yaw = -yv;
      const sl = Math.max(Math.abs(ar) - 0.13, Math.abs(af) - 0.2, 0); this.slip = damp(this.slip, clamp(sl * 3.6, 0, 1) + (hand && sp > 5 ? 0.35 : 0) + (br > 0.9 && sp > 16 ? 0.22 : 0), 14, dt); this.ay = (Ff + Fr);
    } else { // parking speeds: roll where the wheels point
      const y = -vf * Math.tan(this.steer) / this.wb; this.yaw = damp(this.yaw, y, 12, dt); vr = damp(vr, 0, 12, dt); this.ay = 0; this.slip = damp(this.slip, th > 0.9 && this.rear && this.power > 9 && !this.ai ? 0.7 : 0, 12, dt);
    }
    vf += (drive + (sp > 3.2 ? vr * -this.yaw * 0 : 0)) * dt; if (br && !th && v0 > 0 && vf < 0 && !this.revOk) vf = 0; this.revOk = br > 0 && Math.abs(v0) < 0.05 ? true : v0 < -0.05;
    this.vx = vf * s - vr * c; this.vz = vf * c + vr * s; this.h = wrap(this.h + this.yaw * dt); this.x += this.vx * dt; this.z += this.vz * dt; this.ax = damp(this.ax, (vf - v0) / dt, 18, dt);
    this.spin += vf * dt * (hand && sp > 4 ? 0.25 : 1); this.wheelspin = th > 0.9 && sp < 9 ? this.slip : 0;
    const s2 = Math.sin(this.h), c2 = Math.cos(this.h);
    for (const o of this.offs) { const ox = s2 * o, oz = c2 * o;
      space.circle(this.x + ox, this.z + oz, this.r, (nx, nz, d, col) => {
        if (col?.soft) { if (!col.alive) return; if (this.speed > 3 && col.id != null) { const k = col.r > 0.8 || col.hx > 0.8 ? 0.8 : 0.94; this.vx *= k; this.vz *= k; col.alive = false; onHit?.('soft', this.speed, col, this.x + ox, this.z + oz); } else { this.vx *= 0.985; this.vz *= 0.985; } return; }
        this.x += nx * d; this.z += nz * d; const rx = ox - nx * this.r, rz = oz - nz * this.r; const wy = this.yaw, pvx = this.vx + wy * rz, pvz = this.vz - wy * rx, vn = pvx * nx + pvz * nz; if (vn >= 0) return;
        // impulse at the contact point, so glancing hits scrape and corner hits spin the car
        const I = this.L * this.L * 0.11 + 0.4, rn = rz * nx - rx * nz, e = vn < -7 ? 0.16 : 0.05, j = -(1 + e) * vn / (1 + rn * rn / I); this.vx += nx * j; this.vz += nz * j; this.yaw = clamp(this.yaw + rn * j / I, -3.4, 3.4);
        const tx = -nz, tz = nx, vt = this.vx * tx + this.vz * tz, fr = clamp(vt, -j * 0.18, j * 0.18); this.vx -= tx * fr; this.vz -= tz * fr; this.hv += Math.min(j * 0.04, 0.5); this.pv += clamp(j * 0.03, 0, 0.5) * Math.sign(o || 1); if (-vn > 0.6) onHit?.('wall', -vn, col, this.x + rx, this.z + rz, nx, nz);
      }); }
    // body movement on its springs
    const kS = 78, dS = 10.5; this.pv += (-this.pitch * kS - this.pv * dS - clamp(this.ax, -16, 16) * 0.17) * dt; this.pitch += this.pv * dt; this.rv += (-this.roll * kS - this.rv * dS + clamp(this.ay, -16, 16) * 0.3) * dt; this.roll += this.rv * dt;
    if (surf !== 'road' && sp > 3) this.hv += (Math.sin(this.x * 2.3) + Math.sin(this.z * 2.9)) * Math.min(sp, 20) * 0.012 * dt * 60; this.hv += (-this.heave * 130 - this.hv * 11) * dt; this.heave = clamp(this.heave + this.hv * dt, -0.09, 0.13);
    // gearbox for sound, dial and a small pause on each shift
    const t = this.top, g = [0, t * 0.2, t * 0.36, t * 0.53, t * 0.72, t * 2]; let gr = 1; while (gr < 5 && sp > g[gr] * (gr < this.gear ? 0.92 : 1)) gr++; if (gr > this.gear && this.gear > 0 && th > 0.5) this.shift = 0.16; this.gear = vf < -0.5 ? -1 : gr; const lo = g[gr - 1] * 0.6, hi = gr === 5 ? t * 1.1 : g[gr]; const r = sp < 1.5 ? th * 0.6 : clamp(0.2 + 0.8 * (sp - lo) / (hi - lo), 0.12, 1); this.rpm = damp(this.rpm, clamp(r + this.wheelspin * 0.3 + (i.nitro ? 0.08 : 0), 0.05, 1), 10, dt);
  }
  // Car against car, both directions.
  static collide(a, b, onHit) {
    const dx0 = a.x - b.x, dz0 = a.z - b.z, R = (a.L + b.L) / 2 + 0.3; if (dx0 * dx0 + dz0 * dz0 > R * R) return;
    for (const p of a.offs) for (const q of b.offs) {
      const ax = Math.sin(a.h) * p, az = Math.cos(a.h) * p, bx = Math.sin(b.h) * q, bz = Math.cos(b.h) * q; const dx = a.x + ax - b.x - bx, dz = a.z + az - b.z - bz, d = Math.hypot(dx, dz) || 1e-4, r = a.r + b.r; if (d >= r) continue;
      const nx = dx / d, nz = dz / d, dep = r - d, ma = b.mass / (a.mass + b.mass), mb = 1 - ma; a.x += nx * dep * ma; a.z += nz * dep * ma; b.x -= nx * dep * mb; b.z -= nz * dep * mb;
      const cx = a.x + ax - nx * a.r, cz = a.z + az - nz * a.r; const ra = [cx - a.x, cz - a.z], rb = [cx - b.x, cz - b.z]; const vx = a.vx + a.yaw * ra[1] - b.vx - b.yaw * rb[1], vz = a.vz - a.yaw * ra[0] - b.vz + b.yaw * rb[0], vn = vx * nx + vz * nz; if (vn >= 0) continue;
      const Ia = a.mass * (a.L * a.L * 0.11 + 0.4), Ib = b.mass * (b.L * b.L * 0.11 + 0.4), na = ra[1] * nx - ra[0] * nz, nb = rb[1] * nx - rb[0] * nz; const j = -1.18 * vn / (1 / a.mass + 1 / b.mass + na * na / Ia + nb * nb / Ib);
      a.vx += nx * j / a.mass; a.vz += nz * j / a.mass; a.yaw = clamp(a.yaw + na * j / Ia, -3.6, 3.6); b.vx -= nx * j / b.mass; b.vz -= nz * j / b.mass; b.yaw = clamp(b.yaw - nb * j / Ib, -3.6, 3.6); a.hv += Math.min(j * 0.03, 0.4); b.hv += Math.min(j * 0.03, 0.4); if (-vn > 0.8) onHit?.(-vn, a, b, cx, cz, nx, nz);
    }
  }
}
