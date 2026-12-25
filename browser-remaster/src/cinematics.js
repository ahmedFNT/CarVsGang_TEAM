// Camera director: plays lists of shots, each a camera move with a lens, focus and dialogue line.
import * as THREE from 'three';
import { clamp } from './physics.js';
import { LINES } from './lines.js';
const ease = (t) => t * t * (3 - 2 * t);
export function createDirector(gfx, hud, voice) {
  const pos = new THREE.Vector3(), look = new THREE.Vector3(), v = new THREE.Vector3(); let list = null, i = 0, t = 0, len = 1, done = null, fadeIn = 0; const api = { active: false };
  const get = (p, out) => { const q = typeof p === 'function' ? p() : p; return q.isVector3 ? out.copy(q) : out.set(q[0], q[1], q[2]); };
  function begin() { const s = list[i]; t = 0; gfx.cut(); s.on?.(); len = s.dur; if (s.line) { const [w, x] = LINES[s.line], me = i; hud.say(w, x); len = Math.max(len, 0.9 + x.length * 0.062); voice?.say(s.line).then((d) => { if (d && i === me && api.active) len = Math.max(s.dur, d + 0.45); }); } else hud.say(s.who, s.text); if (s.hour != null) gfx.state.hour = s.hour; }
  api.play = (shots, onDone) => { list = shots; i = 0; done = onDone; api.active = true; gfx.state.cine = 1; hud.cine(true); fadeIn = 1; begin(); };
  api.stop = () => { if (!api.active) return; api.active = false; voice?.hush(); gfx.state.cine = 0; gfx.state.dof = 0; gfx.state.fade = 0; hud.say(); hud.cine(false); gfx.cut(); const d = done; done = null; d?.(); };
  api.skip = () => { if (!api.active) return; for (let k = i + 1; k < list.length; k++) if (list[k].must) list[k].on?.(); api.stop(); };
  api.update = (dt, time) => {
    if (!api.active) return; const s = list[i]; t += dt; const k = clamp(t / len, 0, 1), e = s.linear ? k : ease(k); s.tick?.(k, dt);
    get(s.from, pos).lerp(get(s.to || s.from, v), e); const sh = s.shake ?? 0.012; pos.x += Math.sin(time * 1.3) * sh; pos.y += Math.sin(time * 1.7 + 2) * sh; get(s.look, look).lerp(get(s.look2 || s.look, v), e); look.y += Math.sin(time * 1.1) * sh * 0.8;
    const c = gfx.camera; c.position.copy(pos); c.up.set(0, 1, 0); c.lookAt(look); gfx.lens((s.fov?.[0] ?? 40) + ((s.fov?.[1] ?? s.fov?.[0] ?? 40) - (s.fov?.[0] ?? 40)) * e);
    gfx.state.dof = s.dof || 0; gfx.state.focus = s.focus ? (typeof s.focus === 'number' ? s.focus : pos.distanceTo(get(s.focus, v))) : pos.distanceTo(look); gfx.state.blur = s.blur ?? 0.35; gfx.state.shadowRange = s.shadow || 60; gfx.state.shadowCenter.copy(s.shadowAt ? get(s.shadowAt, v) : look);
    fadeIn = Math.max(0, fadeIn - dt * 1.1); const fo = s.fadeOut ? clamp((t - (len - 0.9)) / 0.8, 0, 1) : 0; gfx.state.fade = Math.max(fadeIn, fo);
    if (t >= len) { if (s.fadeOut) fadeIn = 1; i++; if (i >= list.length) api.stop(); else begin(); }
  };
  return api;
}
