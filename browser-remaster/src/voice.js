// Spoken lines, radio stations, gunfire and other version 2 sounds. Separate from the music engine in audio.js.
import { LINES } from './lines.js';
const rnd = (a, b) => a + Math.random() * (b - a);
export const STATIONS = ['Radio off', 'Safir FM 88.7: Zaki Live', 'Oud and Bass 94.1', 'Chase FM 101'];
export function createVoice() {
  let ctx = null, out, fxBus, vox, radio, vol = 1; const buf = {}, sfx = {}; let cur = null, st = 0, talkT = 0, order = [], radioSrc = null, pending = false, inCar = false;
  let bank = null; const bytes = (id) => (document.querySelector('meta[name=packed]') ? (bank ||= fetch('./assets/voice.json').then((r) => r.json())).then((j) => Uint8Array.from(atob(j[id]), (c) => c.charCodeAt(0)).buffer) : fetch(`./assets/voice/${id}.mp3`).then((r) => { if (!r.ok) throw new Error(id); return r.arrayBuffer(); })); const load = (id) => (buf[id] ||= bytes(id).then((b) => ctx.decodeAudioData(b)).catch(() => null));
  function synth() { // gunshots, explosion and splash built from filtered noise once
    const sr = ctx.sampleRate; const mk = (d, f) => { const b = ctx.createBuffer(1, d * sr | 0, sr), x = b.getChannelData(0); f(x, sr); let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); for (let i = 0; i < x.length; i++) x[i] = Math.tanh(x[i] / m * 2.2) * 0.92; return b; };
    const shot = (body, crack, tail, thump, d) => mk(d, (x, s) => { let l = 0, l2 = 0; for (let i = 0; i < x.length; i++) { const t = i / s, n = Math.random() * 2 - 1; l += (n - l) * 0.32; l2 += (n - l2) * 0.05; x[i] = n * Math.exp(-t * crack) * 1.1 + l * Math.exp(-t * body) * 1.5 + l2 * Math.exp(-t * tail) * 1.5 + Math.sin(6.283 * thump * t * Math.exp(-t * 9)) * Math.exp(-t * 26) * 1.1; } });
    sfx.pistol = shot(38, 190, 9, 170, 0.5); sfx.smg = shot(52, 230, 14, 190, 0.32); sfx.rifle = shot(26, 150, 6.5, 125, 0.8); sfx.shotgun = shot(15, 90, 5, 85, 1);
    sfx.boom = mk(2.4, (x, s) => { let l = 0, l2 = 0; for (let i = 0; i < x.length; i++) { const t = i / s, n = Math.random() * 2 - 1; l += (n - l) * 0.12; l2 += (n - l2) * 0.02; x[i] = l * Math.exp(-t * 5) * 2 + l2 * Math.exp(-t * 1.6) * 7 + Math.sin(6.283 * 48 * t * Math.exp(-t * 1.5)) * Math.exp(-t * 4) * 1.6; } });
    const click = (p) => mk(0.5, (x, s) => { for (const [at, f, g] of p) for (let i = 0; i < 0.06 * s; i++) { const t = i / s, k = (at * s | 0) + i; if (k < x.length) x[k] += (Math.sin(6.283 * f * t) * 0.6 + (Math.random() * 2 - 1)) * Math.exp(-t * 110) * g; } });
    sfx.reload = click([[0, 900, 0.7], [0.22, 1300, 1], [0.38, 700, 0.9]]); sfx.empty = click([[0, 1900, 1]]); sfx.swap = click([[0, 1100, 0.6], [0.07, 1500, 0.8]]); sfx.ping = click([[0, 2600, 1]]);
    sfx.splash = mk(1, (x, s) => { let l = 0; for (let i = 0; i < x.length; i++) { const t = i / s; l += ((Math.random() * 2 - 1) - l) * (0.12 + 0.2 * Math.exp(-t * 5)); x[i] = l * Math.min(1, t * 40) * Math.exp(-t * 5); } }); sfx.scrape = mk(0.5, (x, s) => { let l = 0; for (let i = 0; i < x.length; i++) { const t = i / s, n = Math.random() * 2 - 1; l += (n - l) * 0.5; x[i] = (n - l) * (0.6 + 0.4 * Math.sin(t * 260)) * Math.sin(Math.PI * t / 0.5); } });
  }
  function start() {
    if (ctx) { ctx.resume?.().catch(() => {}); return; } const AC = self.AudioContext || self.webkitAudioContext; if (!AC) return; try { ctx = new AC(); } catch { ctx = null; return; }
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -12; comp.ratio.value = 6; out = ctx.createGain(); out.gain.value = vol; out.connect(comp).connect(ctx.destination); fxBus = ctx.createGain(); fxBus.gain.value = 0.55; fxBus.connect(out); vox = ctx.createGain(); vox.gain.value = 1.15; vox.connect(out);
    radio = ctx.createGain(); radio.gain.value = 0; const hp = ctx.createBiquadFilter(), lp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 330; lp.type = 'lowpass'; lp.frequency.value = 3900; radio.connect(hp).connect(lp).connect(out); synth(); ctx.resume?.().catch(() => {});
  }
  const pan = (b, dest, o = {}) => { const s = ctx.createBufferSource(); s.buffer = b; s.playbackRate.value = o.rate || 1; const g = ctx.createGain(); g.gain.value = o.volume ?? 1; let n = s.connect(g); if (o.far) { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.max(500, 9000 * Math.exp(-o.far / 35)); n = n.connect(f); } if (ctx.createStereoPanner && o.pan) { const p = ctx.createStereoPanner(); p.pan.value = o.pan; n = n.connect(p); } n.connect(dest); s.start(); return s; };
  const api = {
    start, setMaster(v) { vol = v; if (out) out.gain.value = v; }, suspend() { ctx?.suspend?.(); }, resume() { ctx?.resume?.().catch(() => {}); },
    play(n, o = {}) { if (!ctx || !sfx[n] || (o.volume ?? 1) < 0.01) return; pan(sfx[n], fxBus, { rate: rnd(0.94, 1.06), ...o }); },
    // Important lines replace whatever is being said; barks give way to them.
    async say(id, { bark = false, volume = 1, pan: p = 0, far = 0, onAir = false } = {}) { if (!ctx) return 0; if (bark && cur) return 0; const k = (api.tok = (api.tok || 0) + 1); const b = await load(id); if (!b || k !== api.tok) return 0; if (!bark) { try { cur?.stop(); } catch { /* already ended */ } } const s = pan(b, onAir ? radio : vox, { volume, pan: p, far }); cur = s; s.onended = () => { if (cur === s) cur = null; }; return b.duration; },
    // Pain: many people can cry out at once, so these never interrupt speech.
    async grunt(who, big, o = {}) { if (!ctx || (o.volume ?? 1) < 0.06) return; const b = await load(`x_${who}_${big ? 'd' : 'abc'[Math.random() * 3 | 0]}`); if (b) pan(b, vox, { rate: rnd(0.93, 1.07), ...o }); },
    hush() { api.tok = (api.tok || 0) + 1; try { cur?.stop(); } catch { /* already ended */ } cur = null; },
    preload(ids) { if (ctx) ids.forEach(load); }, get talking() { return !!cur; }, get station() { return st; }, get radioLine() { return api.line || null; },
    next() { st = (st + 1) % STATIONS.length; talkT = 0.4; try { radioSrc?.stop(); } catch { /* ended */ } radioSrc = null; return STATIONS[st]; }, set(s) { st = s; },
    radio(dt, on) { if (!ctx) return; inCar = on; const live = on && st === 1; radio.gain.setTargetAtTime(live ? (cur ? 0.28 : 0.85) : 0, ctx.currentTime, 0.12); if (!live) { api.line = null; return; } if (radioSrc || pending) return; talkT -= dt; if (talkT > 0) return; if (!order.length) order = Object.keys(LINES).filter((k) => /^t\d/.test(k)); const id = order.shift(); pending = true; load(id).then((b) => { pending = false; if (!b || !inCar || st !== 1) { talkT = 2; return; } const s = pan(b, radio, {}); radioSrc = s; api.line = LINES[id][1]; s.onended = () => { if (radioSrc === s) { radioSrc = null; api.line = null; talkT = 1.4; } }; }); },
  };
  return api;
}
