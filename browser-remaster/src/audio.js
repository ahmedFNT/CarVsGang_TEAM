// CarVsGang Remaster: audio. Everything here is synthesised in code: no samples, no dependencies.
//
//   dspFactory     offline synthesis of one-shots, loops and instrument notes (runs in a Worker)
//   engineFactory  sample-level cross-plane V8 model (runs in an AudioWorklet)
//   createAudio    mixer, ambience, sequencer and the public API
//
// Both factories must stay self-contained: their source text is what the Worker and the worklet load.

/* ------------------------------------------------------------------ engine */

function engineFactory() {
  const TAU = Math.PI * 2;
  // Firing order 1-8-4-3-6-5-7-2, one cylinder every 90 degrees of a 720 degree cycle.
  // Odd cylinders are the left bank, so each pipe hears uneven 90/180/270 gaps: the V8 burble.
  const BANK = [0, 1, 1, 0, 1, 0, 0, 1];
  const TRIM = [1, 0.86, 1.09, 0.93, 1.05, 0.9, 1.12, 0.96];
  const IDLE = 750, RED = 6800;

  function bandpass(sr, f, q) {
    const w = TAU * f / sr, a = Math.sin(w) / (2 * q), n = 1 + a;
    return { b: a / n, a1: -2 * Math.cos(w) / n, a2: (1 - a) / n, x1: 0, x2: 0, y1: 0, y2: 0 };
  }
  function run(f, x) {
    const y = f.b * (x - f.x2) - f.a1 * f.y1 - f.a2 * f.y2;
    f.x2 = f.x1; f.x1 = x; f.y2 = f.y1; f.y1 = y;
    return y;
  }

  return class EngineCore {
    constructor(sr, seed = 7) {
      this.sr = sr;
      this.seed = seed;
      this.target = 0; this.throttle = 0; this.on = false; this.pops = true; this.steady = false;
      this.rpm = 0; this.load = 0; this.level = 0; this.start = 0; this.heat = 0;
      this.phase = 0; this.next = 0; this.drift = 0; this.driftT = 0;
      this.cut = 0; this.fan = 0; this.whine = 0; this.tick = 0; this.hiss = 0;
      this.bp = 0; this.lpI = 0; this.count = 0; this.crank = 0;
      this.banks = [0.0079, 0.0091].map((d) => ({
        e1: 0, e2: 0, pop: 0, popK: 0.99, line: new Float32Array(2048), i: 0,
        len: Math.round(d * sr), len2: Math.round(d * 0.37 * sr), refl: 0,
        l1: 0, l2: 0, dcx: 0, dcy: 0,
        body: bandpass(sr, 92, 1.1), mid: bandpass(sr, 255, 1.3), rasp: bandpass(sr, 690, 1.2),
      }));
      this.a = 0.9; this.kLp = 0.2; this.drive = 1; this.gain = 0; this.svf = 0.1;
    }
    rnd() {
      let t = (this.seed = (this.seed + 0x6D2B79F5) | 0);
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }
    set(rpm01, throttle, on) {
      this.target = Math.min(1, Math.max(0, rpm01));
      this.throttle = Math.min(1, Math.max(0, throttle));
      if (on && !this.on) { this.start = 1; if (this.rpm < 200) this.rpm = 0; }
      this.on = on;
    }
    get silent() { return !this.on && this.level < 1e-4; }

    control(dt) {
      const sr = this.sr;
      let want = this.on ? IDLE + (RED - IDLE) * this.target : 0;
      this.crank = 0;
      if (this.on && this.start > 0) {           // starter motor, catch, flare, settle
        const t = 1 - this.start;
        this.start -= dt / 0.9;
        if (t < 0.42) { want = 210 + 60 * Math.sin(t * 90); this.crank = Math.min(1, t * 12, (0.42 - t) * 14); }
        else want = Math.max(want, 1650 - 900 * (t - 0.42) / 0.58);
      }
      this.rpm += (want - this.rpm) * (1 - Math.exp(-dt / (this.on ? 0.05 : 0.22)));
      const thr = this.on ? this.throttle : 0;
      this.load += (thr - this.load) * (1 - Math.exp(-dt / 0.045));
      const lvl = this.on ? 1 : 0;
      this.level += (lvl - this.level) * (1 - Math.exp(-dt / (this.on ? 0.03 : 0.16)));
      if (!this.on && this.level < 1e-4) this.level = 0;
      const r = Math.max(0, (this.rpm - IDLE) / (RED - IDLE)), ld = this.load;
      this.r = r;
      this.heat += ((ld * (0.3 + r)) - this.heat) * (1 - Math.exp(-dt / (ld > this.heat ? 0.4 : 1.6)));
      if ((this.driftT -= dt) < 0) { this.driftT = 0.12; this.driftTo = (this.rnd() - 0.5) * 0.045 * (1 - Math.min(1, r * 5)); }
      if (this.steady) this.driftTo = 0;
      this.drift += ((this.driftTo || 0) - this.drift) * 0.004 * dt * sr / 16;
      const tau = 0.0017 - 0.00115 * Math.sqrt(r) - 0.0002 * ld;
      this.a = Math.exp(-1 / (tau * sr));
      const fc = 520 + 1500 * r + ld * (900 + 2600 * r);
      this.kLp = 1 - Math.exp(-TAU * fc / sr);
      this.drive = 1.1 + 2.3 * ld + 0.8 * r;
      this.gain = (0.34 + 0.2 * r + 0.46 * ld) * this.level;
      this.svf = 2 * Math.sin(Math.PI * (330 + 1150 * r) / sr);
      this.amp = (0.42 + 0.58 * ld) * (1.25 - 0.55 * r);
      this.overrun = ld < 0.12 && r > 0.2 && this.on && this.start <= 0;
      this.firing = this.rpm > 330;
    }

    process(L, R, n) {
      const sr = this.sr, b0 = this.banks[0], b1 = this.banks[1];
      for (let i = 0; i < n; i++) {
        if ((this.count++ & 15) === 0) this.control(16 / sr);
        const crankHz = this.rpm * (1 + this.drift) / 60;
        const inc = crankHz * 4 / sr;                                 // cylinders per sample
        this.phase += inc;
        if (this.phase >= 1) {
          const over = (this.phase - 1) / inc;                        // sub-sample firing time
          this.phase -= 1;
          const c = this.next; this.next = (c + 1) & 7;
          const b = BANK[c] ? b1 : b0;
          const loose = this.steady ? 0.04 : this.overrun ? 0.5 : 0.22 - 0.16 * Math.min(1, this.load + this.r);
          let p = TRIM[c] * (1 + (this.rnd() - 0.5) * 2 * loose) * this.amp;
          if (!this.firing) p *= 0.25;
          if (this.overrun && this.pops && this.rnd() < 0.24 * Math.min(1, this.heat * 1.6)) {
            const s = 0.35 + this.rnd() * this.rnd();
            b.pop = Math.max(b.pop, s); b.popK = Math.exp(-1 / (sr * (0.0025 + 0.007 * this.rnd())));
            p += s * 1.2;
          }
          b.e1 += p * (1 - over); b.late = p * over;
          this.tick = 1;
        }
        const nz = this.rnd() * 2 - 1;
        let out0 = 0, out1 = 0, flow = 0;
        for (let k = 0; k < 2; k++) {
          const b = k ? b1 : b0;
          b.e1 *= this.a;
          b.e2 += (b.e1 - b.e2) * (1 - this.a);
          if (b.late) { b.e1 += b.late; b.late = 0; }
          b.pop *= b.popK;
          flow += b.e2;
          let x = b.e2 * (1 + nz * (0.22 + 0.4 * this.load)) + b.pop * nz * 0.55;
          // open-ended pipe: inverted, damped reflection
          const j = b.i, d1 = b.line[(j - b.len) & 2047], d2 = b.line[(j - b.len2) & 2047];
          b.refl += (d1 - b.refl) * 0.42;
          x += -0.56 * b.refl + 0.2 * d2;
          b.line[j] = x; b.i = (j + 1) & 2047;
          const y0 = x - b.dcx + 0.9965 * b.dcy; b.dcx = x; b.dcy = y0;
          b.l1 += (y0 - b.l1) * this.kLp; b.l2 += (b.l1 - b.l2) * this.kLp;
          let y = b.l2 * 0.75 + run(b.body, y0) * 1.0 + run(b.mid, y0) * 0.7 + run(b.rasp, b.l1) * (0.25 + 0.9 * this.load);
          y = Math.tanh(y * this.drive) / (0.55 + 0.45 * this.drive);
          if (k) out1 = y; else out0 = y;
        }
        // intake: band noise gated by valve flow, plus the order-4 honk under load
        const inN = nz * (0.35 + Math.min(1.2, flow * 1.1));
        this.lpI += this.svf * this.bp;
        this.bp += this.svf * (inN - this.lpI - 0.75 * this.bp);
        this.fan += crankHz * 4 / sr; if (this.fan > 1) this.fan -= 1;
        const intake = this.load * (this.bp * (0.07 + 0.16 * this.r) + Math.sin(TAU * this.fan) * 0.09);
        // valve train and a trace of gear whine
        this.tick *= 0.994; this.hiss += (nz - this.hiss) * 0.45;
        this.whine += crankHz * 9.37 / sr; if (this.whine > 1) this.whine -= 1;
        const mech = (nz - this.hiss) * this.tick * 0.018 * (1 - 0.6 * this.r) + Math.sin(TAU * this.whine) * 0.006 * this.r;
        const crank = this.crank ? (Math.sin(TAU * this.whine * 3) * 0.05 + (nz - this.hiss) * 0.05) * this.crank : 0;
        const side = (intake + mech) * this.level + crank * this.level;
        L[i] = (out0 * 0.72 + out1 * 0.42) * this.gain + side;
        R[i] = (out1 * 0.72 + out0 * 0.42) * this.gain + side;
      }
    }
  };
}

/* ------------------------------------------------- offline sound synthesis */

function dspFactory() {
  const SR = 44100, TAU = Math.PI * 2;
  const rng = (s) => () => {
    s = (s + 0x6D2B79F5) | 0;
    let t = Math.imul(s ^ (s >>> 15), s | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const buf = (s) => new Float32Array(Math.round(s * SR));
  const midi = (m) => 440 * Math.pow(2, (m - 69) / 12);
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

  function filt(x, type, f, q = 0.707, g = 0) {
    const w = TAU * Math.min(f, SR * 0.45) / SR, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q);
    let b0, b1, b2, a0 = 1 + al, a1 = -2 * c, a2 = 1 - al;
    if (type === 'lp') { b1 = 1 - c; b0 = b2 = b1 / 2; }
    else if (type === 'hp') { b1 = -1 - c; b0 = b2 = -b1 / 2; }
    else if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; }
    else { const A = Math.pow(10, g / 40); b0 = 1 + al * A; b1 = a1; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; }
    b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0;
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    for (let i = 0; i < x.length; i++) {
      const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
      x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y;
    }
    return x;
  }
  function noise(dur, r) { const o = buf(dur); for (let i = 0; i < o.length; i++) o[i] = r() * 2 - 1; return o; }
  function mix(out, x, g = 1, at = 0) {
    const o = Math.round(at * SR), n = Math.min(x.length, out.length - o);
    for (let i = 0; i < n; i++) out[o + i] += x[i] * g;
    return out;
  }
  function env(x, a, tau, hold = 0) {          // soft attack, exponential decay
    for (let i = 0; i < x.length; i++) {
      const t = i / SR, up = t < a ? 0.5 - 0.5 * Math.cos(Math.PI * t / a) : 1;
      x[i] *= up * (t > a + hold ? Math.exp(-(t - a - hold) / tau) : 1);
    }
    return x;
  }
  function mode(out, f, tau, g, at = 0, ph = 0) {      // one damped partial
    if (f > SR * 0.45) return;
    const o = Math.round(at * SR), n = Math.min(out.length - o, Math.round(tau * 7 * SR));
    const k = Math.exp(-1 / (tau * SR));
    let e = g;
    for (let i = 0; i < n; i++) { out[o + i] += Math.sin(TAU * f * i / SR + ph) * e * Math.min(1, i / 24); e *= k; }
  }
  function sweep(out, f0, f1, tf, tau, g, at = 0) {    // falling thump
    const o = Math.round(at * SR), n = Math.min(out.length - o, Math.round(tau * 7 * SR));
    let p = 0;
    for (let i = 0; i < n; i++) {
      const t = i / SR;
      p += (f1 + (f0 - f1) * Math.exp(-t / tf)) / SR;
      out[o + i] += Math.sin(TAU * p) * g * Math.exp(-t / tau) * Math.min(1, i / 40);
    }
  }
  function burst(out, r, type, f, q, a, tau, g, at = 0) {
    mix(out, env(filt(noise(Math.min(tau * 7 + a, 3), r), type, f, q), a, tau), g, at);
  }
  function drive(x, g) { const k = 1 / Math.tanh(g); for (let i = 0; i < x.length; i++) x[i] = Math.tanh(x[i] * g) * k; return x; }
  function finish(ch, peak = 0.9, hp = 24) {           // DC-free, faded edges, normalised as a set
    let m = 1e-9;
    for (const x of ch) {
      filt(x, 'hp', hp);
      const f = Math.min(x.length >> 2, Math.round(0.02 * SR));
      for (let i = 0; i < f; i++) x[x.length - 1 - i] *= i / f;
      for (let i = 0; i < 16; i++) x[i] *= i / 16;
      for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i]));
    }
    for (const x of ch) for (let i = 0; i < x.length; i++) x[i] *= peak / m;
    return ch;
  }
  function loopify(x, sec) {                           // equal-power: the tail continues into the head
    const n = Math.round(sec * SR), f = x.length - n, o = x.slice(0, n);
    for (let i = 0; i < f; i++) { const p = (i + 0.5) / f * Math.PI / 2; o[i] = x[i] * Math.sin(p) + x[n + i] * Math.cos(p); }
    return o;
  }
  function level(ch, rms) {                            // for loops: set RMS, no edge fades
    let e = 0, n = 0;
    for (const x of ch) { let m = 0; for (const v of x) m += v; m /= x.length; for (let i = 0; i < x.length; i++) { x[i] -= m; e += x[i] * x[i]; } n += x.length; }
    let g = rms / Math.sqrt(e / n), p = 0;
    for (const x of ch) for (const v of x) p = Math.max(p, Math.abs(v));
    g = Math.min(g, 0.95 / p);
    for (const x of ch) for (let i = 0; i < x.length; i++) x[i] *= g;
    return ch;
  }
  function pink(dur, r) {
    const o = buf(dur); let a = 0, b = 0, c = 0;
    for (let i = 0; i < o.length; i++) { const w = r() * 2 - 1; a = 0.99765 * a + w * 0.099; b = 0.963 * b + w * 0.2965; c = 0.57 * c + w * 1.0527; o[i] = (a + b + c + w * 0.1848) * 0.2; }
    return o;
  }

  /* one-shots; v = variation index */
  function shards(L, R, r, n, t0, spread, g, lo = 2300) {
    for (let k = 0; k < n; k++) {
      const at = t0 + spread * Math.pow(r(), 1.9), f = lo + 7200 * r() * r(), p = r(), a = g * (0.25 + 0.75 * r() * r());
      for (let j = 0; j < 3; j++) {
        const ff = f * (1 + j * (0.43 + 0.3 * r())), ta = 0.008 + 0.045 * r(), ph = r() * TAU;
        mode(L, ff, ta, a * (1 - p) / (j + 1), at, ph); mode(R, ff, ta, a * p / (j + 1), at, ph);
      }
    }
  }
  const sfx = {
    crash(v) {
      const r = rng(100 + v), L = buf(1.9), R = buf(1.9), mid = buf(1.9);
      sweep(mid, 150 + 40 * r(), 42 + 8 * r(), 0.035, 0.13, 1.15);
      const hits = 3 + Math.floor(r() * 4);
      for (let k = 0; k < hits; k++) {                 // panels folding one after another
        const at = k ? 0.012 + 0.16 * r() * (k / hits) : 0, g = k ? 0.3 + 0.4 * r() : 0.95;
        burst(mid, r, 'bp', 320 + 900 * r(), 0.7, 0.001, 0.025 + 0.05 * r(), g * 1.5, at);
        burst(mid, r, 'hp', 2200, 0.7, 0.0005, 0.007 + 0.012 * r(), g * 0.5, at);
      }
      drive(mid, 2.1); mix(L, mid, 0.8); mix(R, mid, 0.8);
      const base = 150 + 90 * r();
      for (let k = 0; k < 30; k++) {                   // sheet-metal ring, inharmonic
        const f = base * Math.pow(1 + k * 0.62, 1.12) * (0.95 + 0.1 * r()), g = 0.16 / (1 + k * 0.09), p = r();
        const ta = (0.05 + 0.24 * r()) / (1 + f / 3800), at = 0.03 * r();
        mode(L, f, ta, g * (1 - p), at, r() * 6); mode(R, f, ta, g * p, at, r() * 6);
      }
      shards(L, R, r, 34 + 22 * r(), 0.03, 0.95, 0.16);
      for (let k = 0; k < 9; k++) burst(r() < 0.5 ? L : R, r, 'bp', 700 + 2200 * r(), 3, 0.001, 0.012, 0.22 * r(), 0.25 + 1.0 * r());
      return finish([L, R], 0.95);
    },
    glass(v) {
      const r = rng(200 + v), L = buf(1.5), R = buf(1.5);
      for (const x of [L, R]) { burst(x, r, 'hp', 1800, 0.7, 0.0005, 0.011, 0.9); burst(x, r, 'bp', 900, 1, 0.001, 0.02, 0.5); }
      shards(L, R, r, 110, 0.004, 1.1, 0.3, 2000);
      return finish([L, R], 0.85, 200);
    },
    thud(v) {
      const r = rng(300 + v), o = buf(0.55);
      sweep(o, 145 + 30 * r(), 50 + 8 * r(), 0.025, 0.085, 1);
      burst(o, r, 'lp', 420 + 250 * r(), 0.7, 0.001, 0.03, 1.4); burst(o, r, 'bp', 1300, 0.9, 0.001, 0.009, 0.35);
      return finish([drive(o, 1.6)]);
    },
    punch(v) {
      const r = rng(400 + v), o = buf(0.4);
      sweep(o, 235 + 60 * r(), 72 + 14 * r(), 0.016, 0.05, 1);
      burst(o, r, 'bp', 1000 + 700 * r(), 0.8, 0.0008, 0.012 + 0.006 * r(), 1.5);
      burst(o, r, 'bp', 2900, 1, 0.0005, 0.005, 0.5); burst(o, r, 'lp', 500, 0.7, 0.002, 0.04, 0.8, 0.012);
      return finish([drive(o, 2.4)]);
    },
    whoosh(v) {
      const r = rng(500 + v), dur = 0.42 + 0.1 * r(), n = noise(dur, r), o = buf(dur), top = 1500 + 900 * r();
      let lo = 0, bp = 0;
      for (let i = 0; i < o.length; i++) {
        const u = i / o.length, h = Math.pow(Math.sin(Math.PI * Math.pow(u, 0.8)), 2), k = 2 * Math.sin(Math.PI * (260 + top * h) / SR);
        lo += k * bp; bp += k * (n[i] - lo - 0.7 * bp);
        o[i] = (bp + 0.35 * lo) * h * h;
      }
      return finish([o], 0.8, 60);
    },
    step(v) {
      const r = rng(600 + v), o = buf(0.24), toe = 0.055 + 0.03 * r();
      sweep(o, 185 + 60 * r(), 88, 0.012, 0.018, 0.9);
      burst(o, r, 'bp', 750 + 500 * r(), 0.8, 0.001, 0.009, 1.0);
      burst(o, r, 'bp', 1500 + 900 * r(), 0.8, 0.003, 0.013, 0.55 + 0.25 * r(), toe);
      sweep(o, 150, 95, 0.01, 0.012, 0.3, toe);
      for (let k = 0; k < 7; k++) burst(o, r, 'bp', 2600 + 3200 * r(), 2, 0.0005, 0.0025, 0.3 * r(), 0.01 + 0.1 * r());   // grit
      return finish([o], 0.8, 50);
    },
    door(v) {
      const r = rng(700 + v), o = buf(0.7);
      burst(o, r, 'bp', 2300, 1.4, 0.0008, 0.005, 0.7); mode(o, 1650 + 200 * r(), 0.012, 0.25);
      const at = 0.042 + 0.012 * r();
      sweep(o, 135, 66, 0.03, 0.075, 1.2, at); burst(o, r, 'lp', 520, 0.8, 0.0015, 0.035, 1.6, at);
      burst(o, r, 'bp', 1250, 0.9, 0.001, 0.01, 0.6, at);
      for (const f of [212, 347, 521, 868]) mode(o, f * (0.97 + 0.06 * r()), 0.045, 0.13, at, r() * 6);
      burst(o, r, 'bp', 1900, 2, 0.001, 0.007, 0.22, at + 0.05); burst(o, r, 'bp', 1700, 2, 0.001, 0.006, 0.12, at + 0.095);
      return finish([drive(o, 1.5)]);
    },
    horn(v) {
      const o = buf(0.78 + 0.12 * v);
      const n = o.length;
      for (const [f0, g] of [[388, 1], [489, 0.9]]) {
        for (let h = 1; h * f0 < 6500; h++) {
          const f = f0 * h, a = g / Math.pow(h, 0.85) * (0.5 + 1.4 * Math.exp(-Math.pow((f - 1650) / 900, 2)) + 0.7 * Math.exp(-Math.pow((f - 480) / 300, 2)));
          for (let i = 0; i < n; i++) { const t = i / SR; o[i] += a * Math.sin(TAU * f * (t - 0.0022 * Math.exp(-t / 0.018)) + h * h * 0.7); }
        }
      }
      for (let i = 0; i < n; i++) { const t = i / SR, e = (n - i) / SR; o[i] *= Math.min(1, t / 0.014) * Math.min(1, e / 0.07); }
      return finish([drive(level([o], 0.3)[0], 1.5)], 0.8);
    },
    shutter() {
      const r = rng(810), o = buf(0.32);
      burst(o, r, 'bp', 3300, 1.1, 0.0004, 0.0035, 1); burst(o, r, 'bp', 1100, 1, 0.0005, 0.007, 0.7, 0.003);
      sweep(o, 260, 150, 0.01, 0.014, 0.35, 0.002);
      burst(o, r, 'bp', 2500, 1.2, 0.0004, 0.005, 0.8, 0.071); mode(o, 2140, 0.009, 0.16, 0.072); burst(o, r, 'bp', 900, 1, 0.0005, 0.008, 0.5, 0.075);
      for (let i = 0; i < 6; i++) burst(o, r, 'bp', 4200, 2, 0.001, 0.002, 0.13, 0.1 + i * 0.013);
      return finish([o], 0.7, 80);
    },
    ui() {
      const r = rng(820), o = buf(0.14);
      mode(o, midi(86), 0.018, 0.7); mode(o, midi(93), 0.012, 0.3, 0.004); burst(o, r, 'bp', 3000, 1, 0.0005, 0.002, 0.35);
      return finish([o], 0.6, 200);
    },
    pickup() {
      const L = buf(1.1), R = buf(1.1);
      [[74, 0], [78, 0.065], [81, 0.13], [86, 0.2]].forEach(([m, at], i) => {
        const p = pluck(midi(m), 0.8, 900 + i, 0.7), pan = 0.35 + 0.1 * i;
        mix(L, p, 0.6 * (1 - pan) * 2, at); mix(R, p, 0.6 * pan * 2, at);
        mode(L, midi(m + 12), 0.09, 0.16, at); mode(R, midi(m + 12), 0.09, 0.16, at);
      });
      return finish([L, R], 0.8, 100);
    },
    nitro() {
      const r = rng(840), dur = 2.3, ch = [];
      const thump = buf(dur); sweep(thump, 170, 40, 0.06, 0.2, 1.1);
      for (let c = 0; c < 2; c++) {
        const n = noise(dur, r), o = buf(dur); let lo = 0, bp = 0;
        for (let i = 0; i < o.length; i++) {
          const t = i / SR, up = 1 - Math.exp(-t / 0.16), dn = clamp((dur - t) / 1.1, 0, 1);
          const k = 2 * Math.sin(Math.PI * (350 + 2300 * up * (0.35 + 0.65 * dn)) / SR);
          lo += k * bp; bp += k * (n[i] - lo - 0.55 * bp);
          o[i] = (bp * 0.6 + lo * 0.35) * Math.min(1, t / 0.012) * dn * dn * (1 + 0.18 * Math.sin(TAU * 31 * t + c));
        }
        mix(o, env(filt(noise(0.5, r), 'hp', 3800), 0.002, 0.07), 0.35);   // valve opening
        ch.push(mix(o, thump, 0.8));
      }
      return finish(ch, 0.9);
    },
    mission() {                                        // rising hijaz run into an open D chord
      const L = buf(4), R = buf(4), lay = (x, g, p, at) => { mix(L, x, g * Math.min(1, 2 - 2 * p), at); mix(R, x, g * Math.min(1, 2 * p), at); };
      [[62, 0], [66, 0.12], [67, 0.24], [69, 0.36], [70, 0.52], [69, 0.62], [74, 0.78]].forEach(([m, at], i) => lay(pluck(midi(m), 2, 950 + i), 0.55, 0.35 + 0.05 * i, at));
      lay(drum.dum(0)[0], 0.7, 0.5, 0); lay(drum.tek(0)[0], 0.35, 0.6, 0.36); lay(drum.tek(1)[0], 0.4, 0.4, 0.62); lay(drum.dum(1)[0], 0.8, 0.5, 0.78); lay(drum.kick(0)[0], 0.8, 0.5, 0.78);
      for (const [m, p] of [[50, 0.5], [57, 0.3], [62, 0.7], [66, 0.45]]) lay(inst.brass(m)[0], 0.3, p, 0.78);
      lay(inst.sub(38)[0], 0.5, 0.5, 0.78);
      return finish([L, R], 0.9);
    },
    fail() {
      const L = buf(4), R = buf(4), lay = (x, g, p, at) => { mix(L, x, g * Math.min(1, 2 - 2 * p), at); mix(R, x, g * Math.min(1, 2 * p), at); };
      [[70, 0], [69, 0.22], [66, 0.44], [63, 0.7], [62, 1.08]].forEach(([m, at], i) => { lay(pluck(midi(m), 2.4, 970 + i), 0.5, 0.6 - 0.05 * i, at); lay(pluck(midi(m - 12), 2.4, 980 + i), 0.35, 0.4, at + 0.012); });
      lay(drum.dum(0)[0], 0.7, 0.5, 0); lay(drum.dum(1)[0], 0.9, 0.5, 1.08);
      for (const [m, p] of [[38, 0.5], [45, 0.4], [51, 0.65]]) lay(filt(inst.brass(m)[0], 'lp', 700), 0.32, p, 1.08);
      lay(inst.sub(38)[0], 0.55, 0.5, 1.08);
      return finish([L, R], 0.88);
    },
    gull(v) {
      const r = rng(860 + v), o = buf(2.6); let at = 0.02;
      const n = 2 + Math.floor(r() * 4), base = 820 + 260 * r();
      for (let k = 0; k < n && at < 2.1; k++) {
        const d = 0.18 + 0.2 * r() * (k ? 1 : 1.7), g = (0.5 + 0.5 * r()) * (1 - 0.1 * k), s = Math.round(at * SR); let p = 0;
        for (let i = 0; i < d * SR && s + i < o.length; i++) {
          const u = i / (d * SR), f = base * (0.8 + 0.75 * Math.sin(Math.PI * Math.pow(u, 0.6)) - 0.12 * u);
          p += f / SR;
          const e = Math.pow(Math.sin(Math.PI * Math.pow(u, 0.55)), 1.5) * (1 + 0.35 * Math.sin(TAU * 62 * i / SR));
          o[s + i] += g * e * (Math.sin(TAU * p) + 0.6 * Math.sin(2 * TAU * p) + 0.35 * Math.sin(3 * TAU * p) + 0.12 * Math.sin(4 * TAU * p));
        }
        at += d + 0.05 + 0.16 * r();
      }
      return finish([filt(o, 'lp', 3600)], 0.6, 300);
    },
    pass(v) {                                          // a distant vehicle going by
      const r = rng(880 + v), d = 6.5, a = filt(noise(d, r), 'bp', 210 + 60 * v, 0.6), b = filt(noise(d, r), 'bp', 820, 0.6);
      const L = buf(d), R = buf(d);
      for (let i = 0; i < a.length; i++) {
        const u = i / a.length, h = Math.pow(Math.sin(Math.PI * u), 3), s = a[i] * h + 0.45 * b[i] * h * h;
        L[i] = s * Math.cos(u * Math.PI / 2); R[i] = s * Math.sin(u * Math.PI / 2);
      }
      return finish([L, R], 0.6, 40);
    },
  };

  /* seamless loops */
  const loops = {
    skid() {
      const n = 4, x = 0.5, r = rng(31), o = buf(n + x), nz = noise(n + x, r), ph = [0, 0.3, 0.6]; let j = 0, w = 0, tgt = 0;
      for (let i = 0; i < o.length; i++) {
        if (i % 700 === 0) tgt = r() * 2 - 1;
        j += (tgt - j) * 0.0016; w += (nz[i] - w) * 0.02;
        const f = 905 * (1 + 0.05 * j + 0.09 * w); let s = 0;
        [1, 1.487, 2.03].forEach((m, k) => { ph[k] += f * m / SR; s += Math.sin(TAU * ph[k]) * [1, 0.55, 0.4][k]; });
        o[i] = Math.tanh(s * (1.3 + 0.5 * j)) * (0.8 + 0.35 * j);
      }
      const sc = filt(filt(noise(n + x, r), 'bp', 1500, 0.5), 'hp', 300); mix(o, sc, 1.1);
      return level([loopify(filt(filt(o, 'lp', 5200), 'hp', 250), n)], 0.2);
    },
    scrub() { const r = rng(33); return level([loopify(mix(filt(noise(3.4, r), 'bp', 420, 0.6), filt(noise(3.4, r), 'bp', 1900, 0.7), 0.35), 3)], 0.2); },
    wind() {
      const n = 9, r = rng(35);
      return level([0, 1].map((c) => {
        const a = filt(filt(pink(n + 1, r), 'bp', 480, 0.5), 'hp', 90), b = filt(noise(n + 1, r), 'bp', 2100, 0.6), o = loopify(mix(a, b, 0.16), n);
        for (let i = 0; i < o.length; i++) { const t = i / SR / n * TAU; o[i] *= 1 + 0.22 * Math.sin(3 * t + c) + 0.14 * Math.sin(7 * t + 2 * c + 1); }
        return o;
      }), 0.2);
    },
    sea() {
      const n = 19, r = rng(41);
      const lay = [['lp', 170, 1.6], ['bp', 560, 0.9], ['hp', 1900, 0.3]];
      return level([0, 1].map((c) => {
        const o = buf(n);
        lay.forEach(([ty, f, g], k) => {
          const x = loopify(filt(k ? noise(n + 1, r) : pink(n + 1, r), ty, f, 0.6), n);
          if (k === 2) filt(x, 'lp', 7000);
          for (let i = 0; i < x.length; i++) {
            let e = 0;                                  // five breakers per loop: swell, break, hiss away
            for (let w = 0; w < 5; w++) {
              const t0 = [0.4, 4.6, 8.1, 12.3, 15.4][w], a = [1, 0.65, 0.9, 0.55, 0.8][w];
              const d = ((i / SR - t0 - k * 0.45 - c * 0.12) % n + n) % n, up = 1.3 - 0.3 * k, dn = 1.0 + 0.75 * k;
              e += a * (d < up ? Math.pow(Math.sin(d / up * Math.PI / 2), 3) : Math.exp(-(d - up) / dn));
            }
            o[i] += x[i] * g * (0.16 + e);
          }
        });
        return o;
      }), 0.13);
    },
    city() {
      const n = 13, r = rng(43);
      return level([0, 1].map((c) => {
        const x = mix(filt(pink(n + 1, r), 'lp', 240, 0.6), filt(pink(n + 1, r), 'bp', 520, 0.5), 0.55), o = loopify(x, n);
        for (let i = 0; i < o.length; i++) { const t = i / SR / n * TAU; o[i] *= 1 + 0.2 * Math.sin(2 * t + c) + 0.13 * Math.sin(5 * t + 1); }
        for (let i = 0; i < o.length; i++) { const t = i / SR; o[i] += 0.007 * (Math.sin(TAU * 100 * t) + 0.4 * Math.sin(TAU * 200 * t)); }
        return o;
      }), 0.13);
    },
    rain() {
      const n = 7, r = rng(47), L = loopify(filt(filt(noise(n + 1, r), 'hp', 900, 0.5), 'lp', 7500, 0.5), n), R = loopify(filt(filt(noise(n + 1, r), 'hp', 900, 0.5), 'lp', 7500, 0.5), n);
      const low = loopify(filt(pink(n + 1, r), 'bp', 330, 0.5), n);
      for (let i = 0; i < L.length; i++) { L[i] = L[i] * 0.32 + low[i] * 0.35; R[i] = R[i] * 0.32 + low[i] * 0.35; }
      for (let k = 0; k < 900; k++) {                   // individual drops, wrapped round the loop
        const s = Math.floor(r() * L.length), f = 900 + 3600 * r() * r(), ta = 0.0015 + 0.005 * r(), g = 0.5 * r() * r(), p = r();
        for (let i = 0; i < ta * 6 * SR; i++) { const y = g * Math.sin(TAU * f * (1 + i / SR * 9) * i / SR) * Math.exp(-i / SR / ta) * Math.min(1, i / 12), q = (s + i) % L.length; L[q] += y * (1 - p); R[q] += y * p; }
      }
      return level([L, R], 0.13);
    },
    crickets() {
      const n = 8.4, r = rng(53), L = buf(n), R = buf(n);
      for (let c = 0; c < 7; c++) {
        const f = 3950 + 850 * r(), per = n / Math.round(n / (0.42 + 0.35 * r())), p = r(), g = 0.25 + 0.75 * r() * r(), off = r() * per, pulses = 3 + Math.floor(r() * 2);
        for (let at = 0; at < n - 0.01; at += per) {
          if (r() < 0.1) continue;
          for (let q = 0; q < pulses; q++) {
            const s = Math.floor((off + at + q * 0.034 + 0.004 * r()) * SR), m = Math.floor(0.021 * SR);
            for (let i = 0; i < m; i++) { const y = g * Math.pow(Math.sin(Math.PI * i / m), 2) * Math.sin(TAU * f * i / SR), k = (s + i) % L.length; L[k] += y * (1 - p); R[k] += y * p; }
          }
        }
      }
      return level([L, R], 0.05);
    },
  };

  /* instruments */
  function pluck(f, dur, seed, bright = 0.62) {        // Karplus-Strong double course with a wooden body
    const out = buf(dur), r = rng(seed * 7919 + Math.round(f));
    for (let s = 0; s < 2; s++) {
      const ff = f * (s ? 1.0021 : 0.9992), damp = clamp(0.5 - 0.17 * bright - f / 9000, 0.1, 0.5);
      const per = SR / ff - damp, N = Math.floor(per - 0.3), fr = per - N, C = (1 - fr) / (1 + fr);
      const ex = new Float32Array(N); let lp = 0;
      for (let i = 0; i < N; i++) { lp += ((r() * 2 - 1) - lp) * (0.3 + 0.55 * bright); ex[i] = lp; }
      const pick = Math.max(1, Math.round(N * 0.17)), line = new Float32Array(N); let mean = 0;
      for (let i = 0; i < N; i++) { line[i] = ex[i] - ex[(i - pick + N) % N]; mean += line[i] / N; }
      for (let i = 0; i < N; i++) line[i] -= mean;
      const t60 = clamp(3.4 * Math.pow(220 / f, 0.55), 0.7, 4), g = Math.pow(10, -3 / (t60 * ff));
      let i0 = 0, prev = 0, ax = 0, ay = 0, d0 = s ? 90 : 0;
      for (let i = 0; i < out.length - d0; i++) {
        const x = line[i0], y = x * (1 - damp) + prev * damp; prev = x;
        const z = C * y + ax - C * ay; ax = y; ay = z;
        line[i0] = z * g; if (++i0 === N) i0 = 0;
        out[i + d0] += x * (s ? 0.8 : 1);
      }
    }
    burst(out, r, 'bp', 1900, 0.9, 0.0005, 0.004, 0.25);
    filt(out, 'pk', 118, 1.4, 4); filt(out, 'pk', 235, 1.6, 4); filt(out, 'pk', 420, 1.5, 3); filt(out, 'pk', 2600, 0.8, 3); filt(out, 'lp', 6800);
    return finish([out], 0.85, 60)[0];
  }
  function saw(out, f, g, ph) {                        // polyBLEP
    const d = f / SR; let p = ph;
    for (let i = 0; i < out.length; i++) {
      let y = 2 * p - 1;
      if (p < d) { const t = p / d; y -= t + t - t * t - 1; } else if (p > 1 - d) { const t = (p - 1) / d; y -= t * t + t + t + 1; }
      out[i] += y * g; p += d; if (p >= 1) p -= 1;
    }
  }
  const inst = {
    oud: (m) => [pluck(midi(m), 2.6, m)],
    pad(m) {
      const d = 5.5, r = rng(60 + m), f = midi(m);
      return finish([0, 1].map(() => {
        const o = buf(d); for (const c of [-11, -4, 3, 9]) saw(o, f * Math.pow(2, (c + 2 * r()) / 1200), 0.25, r());
        saw(o, f / 2, 0.16, r()); filt(o, 'lp', 760, 0.8); filt(o, 'lp', 1700, 0.6);
        for (let i = 0; i < o.length; i++) o[i] *= Math.min(1, i / SR / 0.5) * (1 + 0.1 * Math.sin(TAU * 0.36 * i / SR));
        return o;
      }), 0.6, 60);
    },
    keys(m) {                                          // tine piano, two-operator FM
      const o = buf(3), f = midi(m), t60 = clamp(1.5 * Math.pow(260 / f, 0.5), 0.6, 2.2);
      for (let i = 0; i < o.length; i++) {
        const t = i / SR, a = Math.exp(-t / t60) * Math.min(1, t / 0.003);
        o[i] = a * Math.sin(TAU * f * t + (0.25 + 1.5 * Math.exp(-t / 0.28)) * Math.sin(TAU * f * t)) + 0.1 * Math.exp(-t / 0.05) * Math.sin(TAU * f * 7.02 * t) * Math.min(1, t / 0.002);
      }
      return finish([filt(o, 'lp', 3000)], 0.7, 60);
    },
    ney(m) {                                           // breathy end-blown flute
      const d = 4, r = rng(90 + m), o = buf(d), f = midi(m), br = filt(filt(noise(d, r), 'bp', f * 2, 1.4), 'lp', 5000), air = filt(noise(d, r), 'bp', f, 9); let p = 0;
      for (let i = 0; i < o.length; i++) {
        const t = i / SR, vib = clamp((t - 0.45) / 0.8, 0, 1);
        p += f * (1 - 0.028 * Math.exp(-t / 0.07) + 0.0065 * vib * Math.sin(TAU * 5.1 * t)) / SR;
        const a = Math.min(1, t / 0.09) * (1 + 0.12 * vib * Math.sin(TAU * 5.1 * t + 1)), q = TAU * p;
        o[i] = a * (Math.sin(q) + 0.42 * Math.sin(2 * q + 0.4) + 0.22 * Math.sin(3 * q + 1) + 0.07 * Math.sin(4 * q)) + br[i] * (0.16 + 0.5 * Math.exp(-t / 0.06)) * Math.min(1, t / 0.02) + air[i] * 0.5 * a;
      }
      return finish([o], 0.7, 120);
    },
    brass(m) {
      const d = 1.5, r = rng(120 + m), f = midi(m), o = buf(d); for (const c of [-9, 0, 8]) saw(o, f * Math.pow(2, c / 1200), 0.33, r());
      let a = 0, b = 0;
      for (let i = 0; i < o.length; i++) { const t = i / SR, fc = 260 + 2100 * Math.min(1, t / 0.035) * Math.exp(-t / 0.3), k = 1 - Math.exp(-TAU * fc / SR); a += (o[i] - a) * k; b += (a - b) * k; o[i] = b * Math.min(1, t / 0.008) * Math.exp(-t / 0.55); }
      return finish([drive(o, 1.5)], 0.75, 45);
    },
    reese(m) {
      const o = buf(1.4), f = midi(m), r = rng(m); saw(o, f * 0.994, 0.5, r()); saw(o, f * 1.006, 0.5, r()); saw(o, f * 0.5, 0.35, r());
      let a = 0, b = 0;
      for (let i = 0; i < o.length; i++) { const t = i / SR, k = 1 - Math.exp(-TAU * (150 + 900 * Math.exp(-t / 0.09)) / SR); a += (o[i] - a) * k; b += (a - b) * k; o[i] = b * Math.min(1, t / 0.004) * Math.exp(-t / 0.7); }
      return finish([drive(o, 2.2)], 0.8, 30);
    },
    sub(m) {                                           // long saturated sine: harmonics keep it audible on small speakers
      const o = buf(3), f = midi(m); let p = 0;
      for (let i = 0; i < o.length; i++) { const t = i / SR; p += f * (1 + 1.1 * Math.exp(-t / 0.014)) / SR; const s = Math.sin(TAU * p); o[i] = (Math.tanh(1.9 * s + 0.28) - 0.27) * Math.exp(-t / 1.25) * Math.min(1, t / 0.004); }
      return finish([filt(o, 'lp', 900)], 0.85, 26);
    },
  };
  const drum = {
    kick() { const r = rng(1), o = buf(0.6); sweep(o, 210, 47, 0.028, 0.14, 1); burst(o, r, 'bp', 2400, 0.8, 0.0004, 0.004, 0.3); return finish([drive(o, 1.7)]); },
    snare(v) { const r = rng(5 + v), o = buf(0.45); mode(o, 186, 0.05, 0.6); mode(o, 331, 0.03, 0.3); burst(o, r, 'bp', 2100, 0.5, 0.001, 0.07, 1.0); burst(o, r, 'hp', 4800, 0.7, 0.001, 0.05, 0.35); return finish([drive(o, 1.5)], 0.85, 90); },
    clap(v) { const r = rng(9 + v), o = buf(0.4); for (const at of [0, 0.011, 0.021]) burst(o, r, 'bp', 1350, 1.1, 0.0008, 0.006, 0.9, at); burst(o, r, 'bp', 1500, 0.8, 0.001, 0.06, 1, 0.03); return finish([o], 0.8, 250); },
    hat(v) { const r = rng(13 + v), o = buf(0.09); burst(o, r, 'hp', 7200, 0.8, 0.0004, 0.012 + 0.004 * v, 1); return finish([o], 0.6, 2000); },
    open() { const r = rng(17), o = buf(0.5); burst(o, r, 'hp', 6500, 0.8, 0.0008, 0.11, 1); return finish([o], 0.55, 2000); },
    riq(v) { const r = rng(21 + v), o = buf(0.4); for (let k = 0; k < 14; k++) mode(o, 5200 + 5200 * r(), 0.02 + 0.05 * r(), 0.2, 0.006 * r(), 6 * r()); burst(o, r, 'hp', 6000, 0.8, 0.001, 0.03, 0.4); return finish([o], 0.5, 1500); },
    dum(v) { const r = rng(25 + v), o = buf(0.7); sweep(o, 172, 84 + v, 0.012, 0.15, 1); mode(o, 163, 0.06, 0.25); burst(o, r, 'lp', 900, 0.7, 0.0006, 0.012, 0.7); return finish([o], 0.9, 40); },
    tek(v) { const r = rng(29 + v), o = buf(0.3); [610, 1130, 1720, 2350, 3480].forEach((f, k) => mode(o, f * (0.98 + 0.03 * r()), 0.035 / (1 + 0.3 * k), 0.5 / (1 + 0.35 * k), 0, r())); burst(o, r, 'bp', 3600, 0.8, 0.0003, 0.006, 0.9); return finish([o], 0.8, 250); },
    ka(v) { const r = rng(37 + v), o = buf(0.25); [540, 980, 1560, 2900].forEach((f, k) => mode(o, f * (0.98 + 0.03 * r()), 0.02 / (1 + 0.3 * k), 0.5 / (1 + 0.3 * k), 0, r())); burst(o, r, 'bp', 2300, 0.8, 0.0005, 0.008, 0.8); return finish([o], 0.7, 250); },
    slap(v) { const r = rng(45 + v), o = buf(0.25); burst(o, r, 'bp', 1450, 0.8, 0.0003, 0.012, 1.4); mode(o, 420, 0.018, 0.5); burst(o, r, 'hp', 4000, 0.8, 0.0003, 0.005, 0.5); return finish([drive(o, 2)], 0.85, 180); },
    riser() { const r = rng(49), d = 2, n = noise(d, r), o = buf(d); let lo = 0, bp = 0; for (let i = 0; i < o.length; i++) { const u = i / o.length, k = 2 * Math.sin(Math.PI * (300 + 5200 * u * u) / SR); lo += k * bp; bp += k * (n[i] - lo - 0.6 * bp); o[i] = bp * u * u * u; } return finish([o], 0.6, 150); },
    crash(v) { const r = rng(51 + v), d = 2.4, L = buf(d), R = buf(d); for (const o of [L, R]) { burst(o, r, 'hp', 3400, 0.7, 0.002, 0.42, 1); for (let k = 0; k < 10; k++) mode(o, 2800 + 6200 * r(), 0.2 + 0.2 * r(), 0.05, 0, 6 * r()); } return finish([L, R], 0.5, 900); },
  };
  function reverb() {                                  // short stereo room, about 1.3 s
    const r = rng(71), d = 1.4;
    const ch = [0, 1].map((c) => {
      const lo = filt(noise(d, r), 'lp', 1500), hi = filt(noise(d, r), 'hp', 1500), o = buf(d);
      for (let i = 0; i < o.length; i++) { const t = i / SR, on = Math.min(1, Math.max(0, (t - 0.012) / 0.02)); o[i] = on * (lo[i] * Math.exp(-t / 0.21) * 1.2 + hi[i] * Math.exp(-t / 0.1) * 0.7); }
      [[0.013, 0.7], [0.019, 0.55], [0.027, 0.5], [0.037, 0.35]].forEach(([t, g], k) => { o[Math.round((t + 0.0017 * c * (k + 1)) * SR)] += g * (k % 2 ? -1 : 1) * 3; });
      return filt(filt(o, 'lp', 6500), 'hp', 130);
    });
    let e = 0; for (const x of ch) for (const v of x) e += v * v;
    const g = 1 / Math.sqrt(e / 2); for (const x of ch) for (let i = 0; i < x.length; i++) x[i] *= g;
    return ch;
  }

  const VARS = { ui: 1, step: 8, door: 2, thud: 3, punch: 4, whoosh: 3, crash: 4, glass: 3, pickup: 1, shutter: 1, horn: 2, nitro: 1, mission: 1, fail: 1 };
  const NOTES = { oud: [45, 48, 51, 54, 57, 60, 63, 66, 69, 72, 75, 78], keys: [48, 53, 58, 63, 68, 73], pad: [43, 48, 53, 58, 63, 68], sub: [26, 31], reese: [38], ney: [62, 66, 70, 74], brass: [38, 45, 50, 57, 62, 66, 69] };
  const DRUMS = { kick: 1, snare: 2, clap: 2, hat: 2, open: 1, riq: 2, dum: 2, tek: 3, ka: 2, slap: 2, riser: 1, crash: 1 };
  const jobs = [];
  const add = (name, fn) => jobs.push([name, fn]);
  add('reverb', reverb);
  for (const n in VARS) for (let v = 0; v < VARS[n]; v++) add(`${n}.${v}`, () => sfx[n](v));
  add('loop.skid', loops.skid); add('loop.scrub', loops.scrub); add('loop.wind', loops.wind);
  for (const n in DRUMS) for (let v = 0; v < DRUMS[n]; v++) add(`d.${n}.${v}`, () => drum[n](v));
  for (const n in NOTES) for (const m of NOTES[n]) add(`n.${n}.${m}`, () => inst[n](m));
  for (const n of ['sea', 'city', 'rain', 'crickets']) add(`loop.${n}`, loops[n]);
  for (let v = 0; v < 4; v++) add(`gull.${v}`, () => sfx.gull(v));
  for (let v = 0; v < 2; v++) add(`pass.${v}`, () => sfx.pass(v));
  return { SR, VARS, NOTES, DRUMS, jobs, loopify };
}

/* --------------------------------------------------------------- the music */

// Original material in D hijaz (D Eb F# G A Bb C). [step, scale degree, length, ornament], 16ths over two bars.
const HIJAZ = [0, 1, 4, 5, 7, 8, 10];
const deg = (d) => HIJAZ[((d % 7) + 7) % 7] + 12 * Math.floor(d / 7);
const PHRASES = {
  hook: [[0, 0, 3], [3, 4, 3], [6, 5, 2], [8, 4, 5], [14, 3, 2], [16, 2, 3], [19, 1, 3], [22, 2, 2], [24, 0, 7]],
  reply: [[0, 0, 3], [3, 4, 3], [6, 5, 2], [8, 6, 3], [11, 5, 1], [12, 4, 5], [18, 2, 2, 'g'], [20, 3, 2], [22, 2, 2], [24, 1, 2], [26, 0, 6]],
  climb: [[2, 2, 2], [4, 3, 2], [6, 4, 5], [12, 5, 1], [13, 4, 1], [14, 3, 2], [16, 4, 7, 't'], [24, -1, 2], [26, 0, 6]],
  high: [[0, 7, 3, 'g'], [3, 6, 3], [6, 5, 2], [8, 4, 2], [10, 5, 2], [12, 4, 6], [19, 3, 1], [20, 2, 5], [26, 1, 2], [28, 0, 4]],
  low: [[0, 0, 6, 't'], [8, 1, 2], [10, 2, 2], [12, 1, 4], [16, 0, 3], [19, -1, 3], [22, 0, 9]],
  sparse: [[6, 4, 2, 'g'], [8, 5, 2], [10, 4, 7], [24, 2, 2], [26, 1, 2], [28, 0, 4]],
  skip: [[0, 4, 2], [3, 4, 1], [4, 3, 2], [6, 2, 4], [11, 3, 1], [12, 4, 4], [16, 5, 2], [19, 5, 1], [20, 4, 2], [22, 3, 4], [27, 2, 1], [28, 1, 4]],
  long: [[0, 4, 10], [12, 5, 4], [16, 2, 8], [26, 1, 2], [28, 2, 4]],
  rest: [],
};
const RUNS = [   // one-bar chase riffs, 16ths
  [0, 0, 1, 0, 2, 0, 1, 0, 3, 2, 1, 2, 1, 0, -1, 0],
  [0, null, 0, 4, null, 4, 3, null, 2, null, 2, 3, null, 2, 1, null],
  [4, 5, 4, 3, 4, 3, 2, 3, 2, 1, 2, 1, 0, null, 0, null],
  [0, 0, null, 0, 1, null, 2, null, 0, 0, null, 0, 3, null, 2, 1],
];
const CH = { D: [0, 4, 7], Eb: [1, 5, 8], Gm: [5, 8, 12], Cm: [-2, 1, 5] };
const ROOT = { D: 0, Eb: 1, Gm: 5, Cm: -2 };
const PROG = [
  ['D', 'D', 'Eb', 'D', 'D', 'D', 'Cm', 'Eb'],
  ['Gm', 'Gm', 'D', 'D', 'Eb', 'Cm', 'D', 'D'],
  ['D', 'Eb', 'D', 'Eb', 'Gm', 'Cm', 'Eb', 'D'],
  ['D', 'D', 'Gm', 'D', 'Eb', 'Eb', 'Cm', 'D'],
];
const BPM = { menu: 84, cinematic: 72, explore: 92, chase: 132, win: 92, lose: 66 };

/* ------------------------------------------------------------- public API */

const clamp01 = (x, d = 0) => (Number.isFinite(+x) && x !== null ? Math.min(1, Math.max(0, +x)) : d);
const SFX = {   // gain, reverb send, random pitch spread
  door: [0.6, 0.12, 0.05], horn: [0.42, 0.18, 0], crash: [0.95, 0.22, 0.08], thud: [0.7, 0.1, 0.1], whoosh: [0.4, 0.08, 0.12],
  punch: [0.72, 0.1, 0.1], pickup: [0.42, 0.25, 0], nitro: [0.7, 0.15, 0.03], step: [0.24, 0.07, 0.1], ui: [0.3, 0.04, 0],
  mission: [0.75, 0.22, 0], fail: [0.72, 0.25, 0], glass: [0.55, 0.2, 0.08], shutter: [0.45, 0.06, 0.03],
};
const STATES = ['menu', 'cinematic', 'explore', 'chase', 'win', 'lose'];

/** opts (all optional, mainly for tests): context, worklet:false, worker:false */
export function createAudio(opts = {}) {
  const G = typeof globalThis !== 'undefined' ? globalThis : {};
  const lib = dspFactory();
  const raw = new Map(), bufs = new Map();
  let ctx = null, M = null, unlocking = null, worker = null, timer = 0, warned = 0;
  let engineNode = null, engineFall = null;
  const st = {
    master: 1, mix: { music: 1, sfx: 1, ambience: 1, engine: 1 },
    eng: { rpm01: 0, throttle: 0, on: false, speed01: null }, skid: 0,
    amb: { night: 0, rain: 0, sea: 0, city: 0 }, want: null, muted: false,
  };
  const safe = (fn, dflt) => (...a) => { try { return fn(...a); } catch (e) { if (!warned++) G.console?.warn?.('[audio]', e); return dflt; } };

  /* synthesis: in a Worker, or in small slices on this thread */
  let bankDone; const bank = new Promise((r) => { bankDone = r; });
  function sliced(from) {
    const todo = lib.jobs.filter(([n]) => !from.has(n) && !bufs.has(n));
    const step = () => {
      const t = Date.now();
      while (todo.length && Date.now() - t < 6) { const [n, fn] = todo.shift(); raw.set(n, fn()); }
      if (todo.length) setTimeout(step, 4); else bankDone();
    };
    step();
  }
  function startBank() {
    if (startBank.done) return; startBank.done = true;
    const fallback = () => { if (worker) { worker.terminate(); worker = null; } sliced(raw); };
    try {
      if (opts.worker === false || !G.Worker || !G.Blob) return fallback();
      const src = `const lib=(${dspFactory})();for(const[n,f]of lib.jobs){const c=f();postMessage([n,c],c.map(x=>x.buffer))}postMessage(0);`;
      const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' }));
      worker = new Worker(url);
      worker.onmessage = (e) => { if (e.data) raw.set(e.data[0], e.data[1]); else { worker.terminate(); worker = null; URL.revokeObjectURL(url); bankDone(); } };
      worker.onerror = (e) => { e.preventDefault?.(); fallback(); };
    } catch { fallback(); }
  }
  function buffer(name) {
    let b = bufs.get(name);
    if (!b && ctx) {
      const c = raw.get(name); if (!c) return null;
      const k = name === 'reverb' ? lib.SR / ctx.sampleRate : 1;           // a ConvolverNode only accepts the context's own rate
      b = ctx.createBuffer(c.length, k === 1 ? c[0].length : Math.floor((c[0].length - 1) / k), k === 1 ? lib.SR : ctx.sampleRate);
      c.forEach((x, i) => { const y = b.getChannelData(i); if (k === 1) y.set(x.subarray(0, y.length)); else for (let j = 0; j < y.length; j++) { const q = j * k, n = Math.floor(q); y[j] = (x[n] + (x[n + 1] - x[n]) * (q - n)) * Math.sqrt(k); } });
      bufs.set(name, b); raw.delete(name);
    }
    return b || null;
  }

  /* mixer */
  const gain = (v, to) => { const g = ctx.createGain(); g.gain.value = v; if (to) g.connect(to); return g; };
  function glide(p, v, tc = 0.05) { const t = ctx.currentTime; if (p.cancelAndHoldAtTime) p.cancelAndHoldAtTime(t); else { p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); } p.setTargetAtTime(v, t, tc); }
  function panner(v, to) {
    if (!ctx.createStereoPanner) return gain(1, to);
    const p = ctx.createStereoPanner(); p.pan.value = Math.max(-1, Math.min(1, v)); p.connect(to); return p;
  }
  function buildMixer() {
    const clip = ctx.createWaveShaper(), curve = new Float32Array(4097);   // linear to 0.78, then a knee that never passes 0.96
    for (let i = 0; i < curve.length; i++) { const x = (i / 2048 - 1) * 4, a = Math.abs(x); curve[i] = Math.sign(x) * (a < 0.78 ? a : 0.78 + 0.18 * Math.tanh((a - 0.78) / 0.18)); }
    clip.curve = curve; clip.connect(ctx.destination);
    const pre = gain(0.25, clip);
    const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -5; lim.knee.value = 3; lim.ratio.value = 20; lim.attack.value = 0.001; lim.release.value = 0.09;
    lim.connect(pre);
    const trim = gain(0.62, lim);                                         // cancels the compressors' built-in make-up gain
    const glue = ctx.createDynamicsCompressor(); glue.threshold.value = -17; glue.knee.value = 12; glue.ratio.value = 2.5; glue.attack.value = 0.012; glue.release.value = 0.22;
    glue.connect(trim);
    const master = gain(st.master, glue);
    M = { master };
    M.sfx = gain(st.mix.sfx, master); M.amb = gain(st.mix.ambience, master); M.eng = gain(st.mix.engine, master);
    M.duck = gain(1, master); M.music = gain(st.mix.music, M.duck);
    M.send = gain(1); M.ret = gain(0.55, master); M.verb = null;
    // continuous layers
    const dc = ctx.createBiquadFilter(); dc.type = 'highpass'; dc.frequency.value = 24; dc.connect(M.eng); M.engOut = gain(0.62, dc);
    M.skid = gain(0, M.sfx); M.scrub = gain(0, M.sfx); M.windF = ctx.createBiquadFilter(); M.windF.type = 'lowpass'; M.windF.frequency.value = 500; M.windF.connect(M.sfx); M.wind = gain(0, M.windF);
    M.sea = gain(0, M.amb); M.city = gain(0, M.amb); M.rain = gain(0, M.amb); M.crickets = gain(0, M.amb); M.spot = gain(1, M.amb); M.spotSend = gain(0.5, M.send);
    M.loops = {};
  }
  function loop(name, dest) {
    if (M.loops[name]) return true;
    const b = buffer('loop.' + name); if (!b) return false;
    const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(dest); s.start(ctx.currentTime, 0); M.loops[name] = s;
    return true;
  }
  function stopLoop(name) { const s = M.loops[name]; if (s) { s.stop(); s.disconnect(); delete M.loops[name]; } }

  /* engine: worklet first, looped renders of the same model otherwise */
  async function buildEngine() {
    try {
      if (opts.worklet === false || !ctx.audioWorklet || !G.AudioWorkletNode) throw 0;
      const src = `const Core=(${engineFactory})();registerProcessor('cvg-v8',class extends AudioWorkletProcessor{constructor(){super();this.c=new Core(sampleRate);this.port.onmessage=e=>this.c.set(...e.data)}process(i,o){const c=this.c;if(!c.silent)c.process(o[0][0],o[0][1],o[0][0].length);return true}});`;
      const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' }));
      await ctx.audioWorklet.addModule(url); URL.revokeObjectURL(url);
      engineNode = new G.AudioWorkletNode(ctx, 'cvg-v8', { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [2] });
      engineNode.connect(M.engOut);
    } catch {
      const Core = engineFactory(), sr = lib.SR, out = gain(0, M.engOut), pts = [0, 0.07, 0.16, 0.28, 0.43, 0.6, 0.8, 1];
      const layers = [];
      for (const r of pts) for (const load of [0, 1]) {
        const c = new Core(sr); c.steady = true; c.pops = false; c.set(r, load, true); c.start = 0; c.rpm = 750 + 6050 * r; c.load = load; c.level = 1;
        const cyc = 120 / c.rpm, n = Math.max(4, Math.round(0.7 / cyc)) * cyc, x = 0.06, w = Math.round(0.3 * sr), len = Math.round((n + x) * sr);
        const L = new Float32Array(w + len), R = new Float32Array(w + len); c.process(L, R, w + len);
        const b = ctx.createBuffer(2, Math.round(n * sr), sr); [L, R].forEach((y, i) => b.getChannelData(i).set(lib.loopify(y.subarray(w), n)));
        const s = ctx.createBufferSource(), g = gain(0, out); s.buffer = b; s.loop = true; s.connect(g); s.start();
        layers.push({ rpm: c.rpm, r, load, s, g });
        await new Promise((ok) => setTimeout(ok));
      }
      engineFall = { out, layers, pts };
    }
    applyEngine();
  }
  function applyEngine() {
    if (!M) return;
    const e = st.eng;
    if (engineNode) engineNode.port.postMessage([e.rpm01, e.throttle, e.on]);
    else if (engineFall) {
      const { out, layers, pts } = engineFall, rpm = 750 + 6050 * e.rpm01;
      let k = 0; while (k < pts.length - 2 && e.rpm01 > pts[k + 1]) k++;
      const u = (e.rpm01 - pts[k]) / (pts[k + 1] - pts[k]);
      for (const l of layers) {
        const i = pts.indexOf(l.r), w = i === k ? Math.cos(u * Math.PI / 2) : i === k + 1 ? Math.sin(u * Math.PI / 2) : 0;
        glide(l.g.gain, w * (l.load ? Math.sqrt(e.throttle) : Math.sqrt(1 - e.throttle)), 0.04); glide(l.s.playbackRate, rpm / l.rpm, 0.05);
      }
      glide(out.gain, e.on ? 1 : 0, 0.12);
    }
    // wind follows speed01 when given, otherwise a guess from the revs
    const v = e.speed01 ?? (e.on ? Math.max(0, e.rpm01 - 0.15) * 0.55 : 0);
    if (v > 0.01) loop('wind', M.wind);
    glide(M.wind.gain, v * v * 0.85, 0.25); glide(M.windF.frequency, 350 + 4200 * v, 0.25);
  }
  function applySkid() {
    if (!M) return;
    const v = st.skid;
    if (v > 0.01) { loop('skid', M.skid); loop('scrub', M.scrub); }
    const sq = Math.max(0, (v - 0.22) / 0.78);
    glide(M.skid.gain, Math.pow(sq, 1.3) * 0.5, v ? 0.05 : 0.09); glide(M.scrub.gain, Math.sqrt(v) * 0.4 * v, v ? 0.05 : 0.12);
    if (M.loops.skid) glide(M.loops.skid.playbackRate, 0.84 + 0.24 * v, 0.12);
  }
  function applyAmbience() {
    if (!M) return;
    const a = st.amb, dry = 1 - 0.7 * a.rain, tab = { sea: a.sea * 0.75, city: a.city * (0.85 - 0.3 * a.night), rain: a.rain * 0.95, crickets: a.night * dry * (1 - 0.5 * a.city) * 0.5 };
    for (const n in tab) { if (tab[n] > 0.002) loop(n, M[n]); glide(M[n].gain, tab[n], 0.6); }
  }

  /* one-shots */
  const last = {}; let live = 0;
  function play(name, { volume = 1, pan = 0, rate = 1 } = {}) {
    const d = SFX[name]; if (!d || !M || st.muted || ctx.state === 'closed') return;
    if (ctx.state !== 'running' && !opts.context) return;                 // never queue up sounds behind a locked context
    const now = ctx.currentTime, L = last[name] || (last[name] = { t: -1, v: -1 });
    if (now - L.t < 0.03 || live > 28) return;
    const n = lib.VARS[name]; let v = Math.floor(Math.random() * n); if (n > 1 && v === L.v) v = (v + 1) % n;
    const b = buffer(`${name}.${v}`); if (!b) return;
    L.t = now; L.v = v;
    const vol = Math.min(1.5, Math.max(0, Number.isFinite(+volume) ? +volume : 1)), s = ctx.createBufferSource(); s.buffer = b;
    s.playbackRate.value = Math.min(4, Math.max(0.25, +rate || 1)) * (1 + (Math.random() - 0.5) * 2 * d[2]);
    const g = gain(d[0] * vol * (n > 2 ? 0.88 + 0.24 * Math.random() : 1)), p = panner(+pan || 0, M.sfx), w = gain(d[1], M.send);
    s.connect(g); g.connect(p); g.connect(w);
    live++; s.onended = () => { live--; g.disconnect(); p.disconnect(); w.disconnect(); };
    s.start(now);
    if (name === 'mission' || name === 'fail') {
      const q = M.duck.gain; q.cancelScheduledValues(now); q.setTargetAtTime(0.28, now, 0.08); q.setTargetAtTime(1, now + 2.4, 0.5);
    } else if (name === 'crash' && vol > 0.5) {
      const q = M.duck.gain; q.cancelScheduledValues(now); q.setTargetAtTime(0.65, now, 0.02); q.setTargetAtTime(1, now + 0.3, 0.3);
    }
  }

  /* sequencer: composes one bar at a time, shortly before the bar line */
  const seq = { state: null, bus: null, t: 0, bar: 0, seed: (opts.seed ?? (Math.random() * 1e9)) | 0, bars: [] };
  const R = () => { let t = (seq.seed = (seq.seed + 0x6D2B79F5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const pick = (a) => a[Math.floor(R() * a.length)];
  function newBus(t) {
    const out = gain(0, M.music); out.gain.setValueAtTime(0, 0); out.gain.setValueAtTime(0, Math.max(0, t - 0.012)); out.gain.linearRampToValueAtTime(1, t);
    const dry = gain(1, out), wet = gain(1, out), send = gain(0.34, M.send), fade = gain(1, send), pump = gain(1, wet); wet.connect(fade);
    return { out, dry, wet, send, pump, sendFade: fade };
  }
  function retire(bus, t, tc) {
    bus.out.gain.setTargetAtTime(0, t, tc); bus.sendFade.gain.setTargetAtTime(0, t, tc);
    const kill = () => { if (!ctx || ctx.currentTime > t + tc * 9) for (const k in bus) bus[k].disconnect(); else setTimeout(kill, 1000); };
    if (!opts.context) setTimeout(kill, 1000);
  }
  function hit(bufName, t, { v = 1, pan = 0, rate = 1, dur = 0, rel = 0.08, atk = 0, to, slide }) {
    const b = buffer(bufName); if (!b || v <= 0) return;
    const s = ctx.createBufferSource(), g = gain(v), when = Math.max(t, ctx.currentTime); s.buffer = b; s.playbackRate.value = rate;
    if (slide) { s.playbackRate.setValueAtTime(rate * slide, when); s.playbackRate.exponentialRampToValueAtTime(rate, when + 0.07); }
    if (atk) { g.gain.setValueAtTime(0, when); g.gain.linearRampToValueAtTime(v, when + atk); }
    s.connect(g); let p = null;
    if (pan) { p = panner(pan, to); g.connect(p); } else g.connect(to);
    s.start(when);
    if (dur && dur < b.duration / rate) { g.gain.setValueAtTime(v, when + Math.max(dur, atk)); g.gain.setTargetAtTime(0, when + Math.max(dur, atk), rel); s.stop(when + Math.max(dur, atk) + rel * 7); }
    s.onended = () => { g.disconnect(); p?.disconnect(); };
  }
  function note(ins, m, t, o) {
    const list = lib.NOTES[ins]; let best = list[0]; for (const x of list) if (Math.abs(x - m) < Math.abs(best - m)) best = x;
    hit(`n.${ins}.${best}`, t, { ...o, rate: Math.pow(2, (m - best) / 12) });
  }
  const HUM = 0.0035;
  function drum(n, t, v, o) { hit(`d.${n}.${Math.floor(R() * lib.DRUMS[n])}`, t + (n === 'kick' ? 0 : R() * HUM), { v: v * (0.9 + 0.2 * R()), rate: 0.985 + 0.03 * R(), ...o }); }

  // one bar of context for the composers: T(step) gives a swung 16th
  function frame(t, state, bus) {
    const s16 = 15 / BPM[state], sw = { explore: 0.16, menu: 0.18, win: 0.14 }[state] || 0;
    return { t, s16, bus, T: (s) => t + (s + (Math.floor(s) % 2 ? sw : 0)) * s16 };
  }
  function kick(f, s, v) { const t = f.T(s), p = f.bus.pump.gain; drum('kick', t, v, { to: f.bus.dry }); p.setTargetAtTime(0.55, t, 0.008); p.setTargetAtTime(1, t + 0.06, 0.09); }
  const DARB = {   // D dum, T tek, k ka, S slap, r roll
    maqsum: 'D-T---T-D---T-k-', maqsum2: 'D-TkT-T-D-kkT-kk', wahda: 'D-----T---kkT-k-', saidi: 'D-T---D-D---T-kk',
    malfuf: 'D--T--T-D--T--Tk', malfuf2: 'D-kT-kT-D-kT-kTT', fill: 'DkTkT-TkTkTkrrSS', fill2: 'D--T-kTkSkTkrrT-', half: 'D-------T---k---',
  };
  function darb(f, name, v) {
    const p = DARB[name];
    for (let s = 0; s < 16; s++) {
      const c = p[s], t = f.T(s), to = f.bus.wet, a = (s % 4 ? 0.8 : 1) * v;
      if (c === 'D') drum('dum', t, a, { to, pan: -0.12 });
      else if (c === 'T') drum('tek', t, a * 0.62, { to, pan: 0.22 });
      else if (c === 'k') drum('ka', t, a * 0.42, { to, pan: -0.3 });
      else if (c === 'S') drum('slap', t, a * 0.7, { to, pan: 0.1 });
      else if (c === 'r') for (let k = 0; k < 2; k++) drum(k ? 'ka' : 'tek', t + k * f.s16 / 2, a * 0.42, { to, pan: 0.2 - 0.4 * k });
      else if (R() < 0.13 && name !== 'half') drum('ka', t, a * 0.17, { to, pan: -0.3 });       // ghost strokes
    }
  }
  function sub(f, s, root, len, v, from) {
    note('sub', 26 + root, f.T(s), { v: v * 0.72, dur: len * f.s16 * 0.92, rel: 0.04, to: f.bus.dry, slide: from });
  }
  function chord(f, ins, ch, v, s = 0, len = 16, oct = 0, spread = 0) {
    const base = 62 + (ch === 'Gm' ? -12 : 0) + oct, ns = CH[ch].map((x) => x + base);
    ns.forEach((m, i) => note(ins, m, f.T(s) + i * spread, { v, dur: len * f.s16, rel: ins === 'pad' ? 0.35 : 0.12, atk: ins === 'pad' ? 0.12 : 0, pan: (i - 1) * 0.35, to: ins === 'pad' ? f.bus.pump : f.bus.wet }));
  }
  function melody(f, ph, half, ch, { ins = 'oud', v = 0.4, oct = 0, echo = 0.25, orn = 0.25, pan = 0.12 } = {}) {
    for (const [st0, d0, len, o0] of PHRASES[ph]) {
      if ((st0 < 16 ? 0 : 1) !== half) continue;
      let m = deg(d0);
      if (len >= 4 && st0 % 4 === 0) {              // long notes lean on the harmony
        const tones = CH[ch].map((x) => ((x % 12) + 12) % 12); let best = 0;
        for (const k of [0, -1, 1, -2, 2]) { const x = deg(d0 + k); if (tones.includes(((x % 12) + 12) % 12)) { best = k; break; } }
        m = deg(d0 + best);
      }
      const s = st0 % 16, t = f.T(s) + R() * 0.006, n = 62 + m + oct, vv = v * (0.82 + 0.3 * R()) * (s % 4 ? 0.88 : 1);
      if (ins === 'ney') { note('ney', n, t, { v: vv, dur: len * f.s16 * 0.95, rel: 0.09, atk: 0.03, pan, to: f.bus.wet }); continue; }
      let o = o0; if (!o && R() < orn) o = len >= 5 ? 't' : 'g';
      if (o === 'g') note('oud', n + (HIJAZ.includes((((n + 1 - 62) % 12) + 12) % 12) ? 1 : 2), t - 0.055, { v: vv * 0.5, dur: 0.05, rel: 0.015, pan, to: f.bus.wet });
      if (o === 't') { const k = Math.min(10, Math.floor(len * 1.6)); for (let i = 0; i < k; i++) note('oud', n, t + i * f.s16 * 0.5, { v: vv * (0.5 + 0.35 * Math.sin(Math.PI * (i + 1) / (k + 1))), dur: i === k - 1 ? 0.6 : f.s16 * 0.55, rel: 0.05, pan, to: f.bus.wet }); }
      else note('oud', n, t, { v: vv, dur: Math.max(0.25, len * f.s16 * 1.1), rel: 0.16, pan, to: f.bus.wet, slide: o === 'g' ? 0.97 : 0 });
      if (echo) note('oud', n, t + f.s16 * 3, { v: vv * echo, dur: 0.3, rel: 0.1, pan: -0.55, to: f.bus.wet });
    }
  }

  /* arrangement: 8-bar sections drawn from a deck, so no section follows itself */
  const DECKS = {
    explore: [
      { drums: 1, darb: 'wahda', keys: 1, bass: 1, mel: ['hook', 'rest', 'reply', 'rest'] },
      { drums: 1, darb: 'maqsum', keys: 1, bass: 1, mel: ['rest', 'sparse', 'rest', 'low'] },
      { drums: 0.7, darb: 'maqsum2', keys: 0, bass: 1, pad: 1, mel: ['climb', 'reply', 'skip', 'rest'] },
      { drums: 0, darb: 'saidi', keys: 0, bass: 0.7, pad: 1, ney: ['long', 'rest', 'sparse', 'rest'] },
      { drums: 1, darb: 'half', keys: 1, bass: 1, pad: 0.6 },
      { drums: 1, darb: 'maqsum', bass: 1, pad: 0.8, mel: ['high', 'rest', 'hook', 'reply'] },
      { drums: 0.6, darb: 'wahda', keys: 1, bass: 0.8, ney: ['rest', 'long', 'rest', 'high'] },
    ],
    chase: [
      { riff: 1, stab: 1 }, { riff: 1, mel: 1 }, { riff: 0, stab: 1, mel: 1 }, { riff: 1, brk: 1 }, { riff: 1, stab: 1, mel: 1 },
    ],
  };
  function section(st0) {
    const k = seq.bar % 8;
    if (k === 0 || !seq.sec) {
      const deck = DECKS[st0] || [{}]; let i = Math.floor(R() * deck.length);
      if (seq.bar === 0) i = 0; else if (deck.length > 1 && deck[i] === seq.sec) i = (i + 1) % deck.length;
      seq.sec = deck[i]; seq.prog = seq.bar === 0 ? PROG[0] : pick(PROG); seq.kit = Math.floor(R() * 3); seq.riff = [pick(RUNS), pick(RUNS)];
    }
    return { S: seq.sec, k, ch: seq.prog[k], last: k === 7 };
  }
  const KICKS = ['x-----x---x-----', 'x--x------x-----', 'x-----xx--x----x'];
  const COMP = {
    explore(f) {
      const { S, k, ch, last } = section('explore'), b = f.bus;
      if (k === 0 && seq.bar) drum('crash', f.t, 0.16, { to: b.wet });
      if (S.drums) {
        const kp = KICKS[seq.kit]; for (let s = 0; s < 16; s++) if (kp[s] === 'x') kick(f, s, 0.62 * S.drums * (s ? 0.85 : 1));
        for (const s of [4, 12]) { drum('snare', f.T(s), 0.3 * S.drums, { to: b.wet }); if (k % 2) drum('clap', f.T(s) + 0.006, 0.18 * S.drums, { to: b.wet, pan: 0.15 }); }
        for (let s = 0; s < 16; s += 1) if (s % 2 === 0 || R() < 0.32) drum('hat', f.T(s), (s % 4 === 2 ? 0.17 : 0.1) * S.drums, { to: b.dry, pan: 0.28 });
        if (k % 4 === 3) drum('open', f.T(14), 0.13, { to: b.dry, pan: 0.28, dur: f.s16 * 1.6 });
      } else for (const s of [2, 6, 10, 14]) drum('riq', f.T(s), 0.16, { to: b.wet, pan: 0.35 });
      darb(f, last ? pick(['fill', 'fill2']) : S.darb, S.drums ? 0.36 : 0.5);
      const r = ROOT[ch];
      if (S.bass) { sub(f, 0, r, 5, 0.5 * S.bass); sub(f, 6, r, 3, 0.4 * S.bass); sub(f, 10, k % 2 ? r + (ch === 'D' ? 7 : 0) : r, 4, 0.42 * S.bass); if (k % 4 === 3) sub(f, 14, r + 1, 2, 0.34 * S.bass, 0.94); }
      if (S.keys) { chord(f, 'keys', ch, 0.13, 0, 5, 0, 0.012); chord(f, 'keys', ch, 0.09, R() < 0.5 ? 7 : 6, 3, 0, 0.008); if (R() < 0.5) chord(f, 'keys', ch, 0.075, 11, 4, 0, 0.01); }
      if (S.pad) chord(f, 'pad', ch, 0.11 * S.pad, 0, 15.5);
      if (S.mel) melody(f, S.mel[k >> 1], k & 1, ch, { v: 0.3 });
      if (S.ney) melody(f, S.ney[k >> 1], k & 1, ch, { ins: 'ney', v: 0.15, oct: 0, pan: -0.1 });
    },
    menu(f) {
      const { k, last } = section('menu'), b = f.bus, turn = (seq.bar >> 3) % 3, ch = seq.prog[k];
      chord(f, 'pad', ch, 0.13, 0, 15.7);
      if (seq.bar >= 2) { kick(f, 0, 0.5); if (k % 2) kick(f, 10, 0.4); drum('clap', f.T(12), 0.14, { to: b.wet }); drum('snare', f.T(4), 0.12, { to: b.wet }); for (let s = 2; s < 16; s += 4) drum('hat', f.T(s), 0.1, { to: b.dry, pan: 0.25 }); }
      sub(f, 0, ROOT[ch], 9, 0.45); if (k % 2) sub(f, 11, ROOT[ch], 4, 0.32);
      if (seq.bar >= 4) darb(f, last ? 'fill2' : turn === 1 ? 'maqsum' : 'wahda', 0.27);
      const m = [['hook', 'rest', 'sparse', 'rest'], ['rest', 'reply', 'rest', 'low'], ['climb', 'rest', 'high', 'rest']][turn][k >> 1];
      melody(f, m, k & 1, ch, { v: 0.32, echo: 0.36 });
      if (turn === 2 && k >= 2 && k < 4) melody(f, 'long', k & 1, ch, { ins: 'ney', v: 0.12 });
      if (k % 2 === 0) chord(f, 'keys', ch, 0.08, 8, 7, 12, 0.03);
    },
    cinematic(f) {
      const { k } = section('cinematic'), b = f.bus, ch = seq.prog[k], ph = (seq.bar >> 3) % 2;
      chord(f, 'pad', ch, 0.17, 0, 15.8); if (k % 2 === 0) sub(f, 0, ROOT[ch], 14, 0.4);
      if (k % 4 === 0) { drum('dum', f.t, 0.6, { to: b.wet, rate: 0.72 }); drum('kick', f.t, 0.4, { to: b.wet, rate: 0.8 }); }
      melody(f, ['long', 'rest', 'high', 'rest'][k >> 1], k & 1, ch, { ins: 'ney', v: 0.2 });
      melody(f, ['rest', ph ? 'reply' : 'sparse', 'rest', 'low'][k >> 1], k & 1, ch, { v: 0.32, echo: 0.42 });
      if (seq.bar >= 4) { for (let s = 0; s < 16; s += 2) drum('ka', f.T(s), 0.05 + 0.06 * (s === 6 || s === 12), { to: b.wet, pan: 0.3 }); darb(f, 'half', 0.32); }
      if (k === 7) hit('d.riser.0', f.T(16) - 2, { v: 0.14, to: b.wet });
    },
    chase(f) {
      const { S, k, last } = section('chase'), b = f.bus, ch = ['D', 'D', 'Eb', 'D', 'D', 'D', 'Cm', 'Eb'][k], r = ROOT[ch], calm = S.brk && k < 4;
      if (k === 0) drum('crash', f.t, 0.3, { to: b.wet });
      if (!calm) { for (const s of k % 2 ? [0, 3, 8, 10] : [0, 6, 8, 11]) kick(f, s, s ? 0.55 : 0.66); for (const s of [4, 12]) { drum('snare', f.T(s), 0.38, { to: b.wet }); drum('clap', f.T(s) + 0.004, 0.2, { to: b.wet }); } }
      else { kick(f, 0, 0.6); drum('riq', f.T(4), 0.2, { to: b.wet }); drum('riq', f.T(12), 0.2, { to: b.wet }); }
      for (let s = 0; s < 16; s++) if (!calm || s % 2 === 0) drum('hat', f.T(s), [0.15, 0.07, 0.19, 0.08][s % 4], { to: b.dry, pan: 0.3 });
      if (last) drum('open', f.T(14), 0.18, { to: b.dry, pan: 0.3 });
      darb(f, last ? pick(['fill', 'fill2']) : k % 2 ? 'malfuf2' : 'malfuf', 0.5);
      for (let s = 0; s < 16; s += 2) note('reese', 38 + r + (s === 14 && k % 2 ? 1 : 0), f.T(s), { v: calm ? 0.13 : s % 8 ? 0.23 : 0.29, dur: f.s16 * 1.45, rel: 0.02, to: b.pump });
      if (!calm) { sub(f, 0, r, 6, 0.4); sub(f, 8, r, 6, 0.36); }
      if (S.riff !== 0 && !calm) seq.riff[k % 4 === 3 ? 1 : 0].forEach((d, s) => { if (d !== null) note('oud', 50 + deg(d) + (ch === 'Eb' && d === 0 ? 1 : 0), f.T(s) + R() * 0.004, { v: (s % 4 ? 0.17 : 0.25) * (0.9 + 0.2 * R()), dur: f.s16 * 1.2, rel: 0.05, pan: -0.25, to: b.wet }); });
      if (S.stab && (k % 4 === 0 || k % 4 === 2)) for (const s of k % 4 ? [0, 3, 6] : [0]) { CH[ch].forEach((x, i) => note('brass', 50 + x, f.T(s), { v: 0.13, dur: f.s16 * (s === 0 && k % 4 === 0 ? 7 : 1.7), rel: 0.06, pan: (i - 1) * 0.4, to: b.wet })); }
      if (S.mel) melody(f, ['hook', 'skip', 'climb', 'reply'][k >> 1], k & 1, ch, { v: 0.29, oct: 12, echo: 0.2, orn: 0.35 });
      if (last) hit('d.riser.0', f.T(16) - 1.8, { v: 0.16, to: b.wet });
    },
    win(f) {
      const k = seq.bar % 8, b = f.bus, ch = ['D', 'Gm', 'D', 'Cm', 'Gm', 'Cm', 'Eb', 'D'][k];
      if (k === 0) drum('crash', f.t, 0.26, { to: b.wet });
      for (const s of [0, 6, 10]) kick(f, s, 0.55); for (const s of [4, 12]) drum('clap', f.T(s), 0.3, { to: b.wet });
      for (let s = 0; s < 16; s += 2) drum('riq', f.T(s), s % 4 ? 0.17 : 0.09, { to: b.wet, pan: 0.3 });
      darb(f, k === 7 ? 'fill' : 'saidi', 0.5); sub(f, 0, ROOT[ch], 5, 0.46); sub(f, 6, ROOT[ch], 3, 0.38); sub(f, 10, ROOT[ch], 5, 0.4);
      chord(f, 'keys', ch, 0.12, 0, 6, 0, 0.012); chord(f, 'pad', ch, 0.1, 0, 15.5);
      melody(f, ['hook', 'reply', 'high', 'reply'][k >> 1], k & 1, ch, { v: 0.36 }); if (seq.bar >= 8 && k < 4) melody(f, 'long', k & 1, ch, { ins: 'ney', v: 0.11 });
    },
    lose(f) {
      const k = seq.bar % 8, b = f.bus, ch = ['D', 'Cm', 'Eb', 'D', 'Gm', 'Cm', 'Eb', 'D'][k];
      chord(f, 'pad', ch, 0.15, 0, 15.8, k % 2 ? 0 : -12); if (k % 2 === 0) sub(f, 0, ROOT[ch], 12, 0.36);
      if (k % 2 === 0) drum('dum', f.t, 0.4, { to: b.wet, rate: 0.8 }); drum('ka', f.T(12), 0.07, { to: b.wet, pan: 0.3 });
      melody(f, ['low', 'rest', 'sparse', 'rest'][k >> 1], k & 1, ch, { v: 0.34, echo: 0.45, orn: 0.1, oct: k < 4 ? -12 : 0 });
      melody(f, ['rest', 'long', 'rest', 'sparse'][k >> 1], k & 1, ch, { ins: 'ney', v: 0.13 });
    },
  };
  const barLen = (s) => 240 / BPM[s];
  function sequence(ahead) {
    const now = ctx.currentTime;
    if (seq.state === null) {
      if (st.want === null || !bank.done) return;
      seq.t = now + 0.06;
    } else if (st.want === null) {                                       // music(null): fade straight away
      retireNow(now); return;
    } else if (seq.t < now) { seq.t = now + 0.04; }                       // a long stall: pick up again cleanly
    while (seq.t < now + ahead) {
      const T = seq.t;
      if (st.want !== seq.state) {
        if (seq.bus) {                                                   // old state holds its chord and dissolves under the new downbeat
          const beat = barLen(seq.state) / 4; chord(frame(T, seq.state, seq.bus), 'pad', 'D', 0.1, 0, 8); retire(seq.bus, T, beat * 0.55);
        }
        seq.state = st.want; seq.bus = newBus(T); seq.bar = 0; seq.sec = null;
      }
      COMP[seq.state](frame(T, seq.state, seq.bus));
      seq.bars.push([T, seq.state, seq.bar]); if (seq.bars.length > 4 && !opts.context) seq.bars.shift();
      seq.bar++; seq.t = T + barLen(seq.state);
    }
  }
  function retireNow(now) { const g = seq.bus.out.gain; if (g.cancelAndHoldAtTime) g.cancelAndHoldAtTime(now); retire(seq.bus, now, 0.35); seq.state = null; seq.bus = null; }

  /* housekeeping: loops that arrive late, idle loops, random ambience spots */
  const idle = {}; let nextGull = 0, nextPass = 0, seenBank = 0;
  function spot(kind, n, v, pan, rate) {
    const b = buffer(`${kind}.${Math.floor(Math.random() * n)}`); if (!b) return;
    const s = ctx.createBufferSource(), g = gain(v), p = panner(pan, M.spot); s.buffer = b; s.playbackRate.value = rate; s.connect(g); g.connect(p); g.connect(M.spotSend); s.start(); s.onended = () => { g.disconnect(); p.disconnect(); };
  }
  function tick() {
    if (!M || ctx.state === 'closed') return;
    if (!M.verb && buffer('reverb')) { M.verb = ctx.createConvolver(); M.verb.normalize = false; M.verb.buffer = buffer('reverb'); M.send.connect(M.verb); M.verb.connect(M.ret); }
    if (!seenBank || (seenBank === 1 && bank.done)) { applyAmbience(); applySkid(); applyEngine(); seenBank = bank.done ? 2 : 1; }
    const t = ctx.currentTime, a = st.amb;
    for (const [n, on] of [['skid', st.skid > 0.01], ['scrub', st.skid > 0.01], ['wind', st.eng.on || st.eng.speed01 > 0.01], ['sea', a.sea > 0.002], ['city', a.city > 0.002], ['rain', a.rain > 0.002], ['crickets', a.night > 0.002]]) {
      if (on || !M.loops[n]) idle[n] = t; else if (t - (idle[n] ?? t) > 6) stopLoop(n);
    }
    if (a.sea > 0.05 && a.night < 0.6 && a.rain < 0.6 && t > nextGull) { if (nextGull) spot('gull', 4, a.sea * (1 - a.night) * (0.04 + 0.1 * Math.random()), Math.random() * 1.6 - 0.8, 0.88 + 0.24 * Math.random()); nextGull = t + 3 + 9 * Math.random(); }
    if (a.city > 0.05 && t > nextPass) { if (nextPass) spot('pass', 2, a.city * (0.1 + 0.16 * Math.random()), Math.random() * 0.8 - 0.4, 0.8 + 0.4 * Math.random()); nextPass = t + 3 + 7 * Math.random() * (1 + a.night); }
    sequence(G.document?.hidden ? 1.6 : 0.35);
  }
  bank.then(() => { bank.done = true; });
  safe(startBank)();

  async function unlock() {
    if (!unlocking) {
      unlocking = (async () => {
        const AC = G.AudioContext || G.webkitAudioContext;
        if (!opts.context && !AC) return false;
        ctx = opts.context || new AC({ latencyHint: 'interactive' });
        buildMixer();
        if (!opts.context) timer = setInterval(safe(tick), 60);
        buildEngine().catch(() => {});
        return true;
      })().catch(() => { ctx = M = null; return false; });
    }
    if (!(await unlocking) || !ctx) return false;
    if (!opts.context && !st.muted && ctx.state !== 'running' && ctx.state !== 'closed') await wake();
    return opts.context ? true : ctx.state === 'running';
  }
  // Safari can leave resume() pending outside a user gesture, so never wait on it for long
  function wake() { return Promise.race([Promise.resolve(ctx.resume()).catch(() => {}), new Promise((r) => setTimeout(r, 400))]); }

  return {
    /* contract */
    unlock: () => unlock().catch(() => false),
    setEngine: safe((e) => {
      e = e || {};
      const s = st.eng;
      if (e.rpm01 !== undefined) s.rpm01 = clamp01(e.rpm01, s.rpm01);
      if (e.throttle !== undefined) s.throttle = clamp01(e.throttle, s.throttle);
      if (e.on !== undefined) s.on = !!e.on;
      if (e.speed01 !== undefined) s.speed01 = e.speed01 === null ? null : clamp01(e.speed01);
      applyEngine();
    }),
    setSkid: safe((v) => { v = clamp01(v); if (v === st.skid) return; st.skid = v; applySkid(); }),
    setAmbience: safe((a) => { a = a || {}; let ch = false; for (const k in st.amb) if (a[k] !== undefined) { const v = clamp01(a[k], st.amb[k]); if (Math.abs(v - st.amb[k]) > 0.004 || (v === 0 && st.amb[k])) { st.amb[k] = v; ch = true; } } if (ch) applyAmbience(); }),
    play: safe((name, o) => play(name, o || {})),
    music: safe((s) => {
      s = STATES.includes(s) ? s : null; if (s === st.want) return; st.want = s;
      if (M && s === 'chase' && seq.state && seq.state !== 'chase') {   // answer at once with a riser that lands on the bar line
        const left = seq.t - ctx.currentTime; if (left > 0.5) hit('d.riser.0', ctx.currentTime, { v: 0.3, rate: Math.min(3, 2 / left), to: M.music });
      }
    }),
    setMaster: safe((v) => { st.master = clamp01(v, 1); if (M) glide(M.master.gain, st.master, 0.03); }),
    suspend: safe(() => { st.muted = true; ctx?.suspend?.()?.catch?.(() => {}); }),
    resume: safe(() => { st.muted = false; if (ctx && !opts.context) wake(); }),
    /* optional extras */
    setMix: safe((m) => { m = m || {}; const node = { music: 'music', sfx: 'sfx', ambience: 'amb', engine: 'eng' }; for (const k in node) if (m[k] !== undefined) { st.mix[k] = clamp01(m[k], 1); if (M) glide(M[node[k]].gain, st.mix[k], 0.05); } }),
    duckMusic: safe((to = 0.4, tc = 0.25) => { if (M) glide(M.duck.gain, clamp01(to, 1), Math.max(0.01, +tc || 0.25)); }),
    musicInfo: safe(() => { if (!ctx || !seq.state) return null; const now = ctx.currentTime; let c = null; for (const b of seq.bars) if (b[0] <= now) c = b; return c && { state: c[1], bar: c[2], beat: (now - c[0]) / barLen(c[1]) * 4, bpm: BPM[c[1]] }; }, null),
    ready: bank,
    dispose: safe(() => { clearInterval(timer); worker?.terminate(); if (!opts.context) ctx?.close?.(); M = null; }),
    /* test hooks */
    _tick: safe(tick), _bars: seq.bars, _buffer: (n) => buffer(n), _names: lib.jobs.map((j) => j[0]), _engine: () => (engineNode ? 'worklet' : engineFall ? 'loops' : null),
  };
}
