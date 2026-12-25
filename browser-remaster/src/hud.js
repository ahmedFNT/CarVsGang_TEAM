// Heads-up display: minimap, speed, objective, subtitles, menus. Plain DOM.
const $ = (i) => document.getElementById(i);
export function createHUD(world) {
  const mm = $('minimap'), g = mm.getContext('2d'); const S = 2.2, b = world.bounds, PAD = 40; const base = document.createElement('canvas'); base.width = (b.maxX - b.minX + PAD * 2) * S; base.height = (b.maxZ - b.minZ + PAD * 2) * S; const c = base.getContext('2d');
  const X = (x) => (x - b.minX + PAD) * S, Z = (z) => (z - b.minZ + PAD) * S; c.fillStyle = '#29343a'; c.fillRect(0, 0, base.width, base.height);
  if (world.isWater) { const q = 4; for (let x = b.minX - PAD; x < b.maxX + PAD; x += q) for (let z = b.minZ - PAD; z < b.maxZ + PAD; z += q) { const k = world.surface?.(x, z); if (k === 'water' || world.isWater(x, z)) c.fillStyle = '#1d5a78'; else if (k === 'sand') c.fillStyle = '#a08a5e'; else if (k === 'grass') c.fillStyle = '#3d5a3a'; else continue; c.fillRect(X(x), Z(z), q * S + 1, q * S + 1); } }
  c.lineCap = c.lineJoin = 'round'; const roads = world.roads; for (const [w, col] of [[14, '#566269'], [9.5, '#c9c2b2']]) { c.strokeStyle = col; c.lineWidth = w * S; for (const [i, j] of roads.edges) { const p = roads.nodes[i], q = roads.nodes[j]; c.beginPath(); c.moveTo(X(p.x), Z(p.z)); c.lineTo(X(q.x), Z(q.z)); c.stroke(); } }
  for (const k of world.colliders) { if (k.h < 2.6) continue; if (k.type === 'box' && k.hx * k.hz > 4) { c.save(); c.translate(X(k.x), Z(k.z)); c.rotate(-(k.rot || 0)); c.fillStyle = '#404c52'; c.fillRect(-k.hx * S, -k.hz * S, k.hx * 2 * S, k.hz * 2 * S); c.restore(); } }
  let toastT = 0, hitT = 0, wsel = null, wx = 0, wy = 0, wlist = null, rT = 0;
  const api = {
    map(x, z, yaw, blips, route) {
      const w = mm.width, zoom = 0.72 * w / 190; g.save(); g.clearRect(0, 0, w, w); g.beginPath(); g.arc(w / 2, w / 2, w / 2 - 3, 0, 7); g.clip(); g.fillStyle = '#29343a'; g.fillRect(0, 0, w, w); g.translate(w / 2, w * 0.6); g.rotate(yaw + Math.PI); g.scale(zoom, zoom); g.translate(-X(x), -Z(z)); g.drawImage(base, 0, 0);
      if (route?.length) { g.strokeStyle = '#ff8a2a'; g.lineWidth = 9; g.lineJoin = 'round'; g.lineCap = 'round'; g.beginPath(); g.moveTo(X(x), Z(z)); for (const p of route) g.lineTo(X(p.x), Z(p.z)); g.stroke(); } g.restore();
      const ca = Math.cos(yaw + Math.PI), sa = Math.sin(yaw + Math.PI); for (const p of blips) { let dx = (p.x - x) * S * zoom, dz = (p.z - z) * S * zoom; let u = dx * ca - dz * sa, v = dx * sa + dz * ca + w * 0.1; const m = w / 2 - 14, l = Math.hypot(u, v); if (l > m) { if (!p.pin) continue; u *= m / l; v *= m / l; } g.fillStyle = p.c; g.strokeStyle = '#14191c'; g.lineWidth = 3; g.beginPath(); g.arc(w / 2 + u, w / 2 + v, p.r || 7, 0, 7); g.fill(); g.stroke(); }
      g.save(); g.translate(w / 2, w * 0.6); g.fillStyle = '#fff'; g.strokeStyle = '#14191c'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, -13); g.lineTo(9, 10); g.lineTo(0, 5); g.lineTo(-9, 10); g.closePath(); g.stroke(); g.fill(); g.restore();
    },
    speed(kmh, gear, rpm, nitro, show) { $('dash').hidden = !show; if (!show) return; $('kmh').textContent = Math.round(kmh); $('gear').textContent = gear < 0 ? 'R' : gear; $('rpm').style.transform = `scaleX(${rpm.toFixed(3)})`; $('rpm').classList.toggle('red', rpm > 0.9); $('nitro').style.transform = `scaleX(${nitro.toFixed(3)})`; },
    objective(t, sub = '') { $('obj').hidden = !t; $('objt').textContent = t || ''; $('objs').textContent = sub; },
    timer(s) { const e = $('timer'); e.hidden = s == null; if (s == null) return; const v = Math.max(0, Math.ceil(s)); e.textContent = `${Math.floor(v / 60)}:${String(v % 60).padStart(2, '0')}`; e.classList.toggle('low', v <= 15); },
    boss(v) { $('boss').hidden = v == null; if (v != null) $('bossbar').style.transform = `scaleX(${Math.max(0, v)})`; },
health(v) { $('hp').hidden = false; $('hpbar').style.transform = `scaleX(${Math.max(0, v)})`; $('hp').classList.toggle('low', v < 0.35); },
    hideDash() { $('dash').hidden = true; },
    weapon(n, a) { $('gun').innerHTML = ''; const b = document.createElement('b'); b.textContent = n; $('gun').append(b); if (a) $('gun').append(` ${a.mag} / ${a.res}`); },
    cross(on, tight) { $('cross').hidden = !on; $('cross').classList.toggle('tight', !!tight); }, kick() { const c = $('cross'); c.classList.remove('kick'); void c.offsetWidth; c.classList.add('kick'); },
    hit(kill) { hitT = 0.16; $('hitm').hidden = false; $('hitm').classList.toggle('kill', !!kill); },
    wheel(list, cur) { const w = $('wheel'); if (!list) { w.hidden = true; const r = wsel; wlist = null; return r; } wlist = list; wsel = cur; wx = wy = 0; w.hidden = false; w.innerHTML = ''; list.forEach((g, i) => { const a = i / list.length * 6.283 - 1.571, d = document.createElement('div'); d.className = `slot${g.has ? '' : ' none'}${g.k === cur ? ' on' : ''}`; d.dataset.k = g.k; d.style.left = `${50 + Math.cos(a) * 36}%`; d.style.top = `${50 + Math.sin(a) * 36}%`; d.textContent = g.name; const e = document.createElement('small'); e.textContent = g.has ? (g.ammo == null ? '' : g.ammo) : 'not found'; d.append(e); w.append(d); }); },
    wheelMove(x, y) { if (!wlist) return; wx += x; wy += y; const l = Math.hypot(wx, wy); if (l > 90) { wx *= 90 / l; wy *= 90 / l; } if (l < 26) return; const i = Math.round((Math.atan2(wy, wx) + 1.571 + 6.283) / 6.283 * wlist.length) % wlist.length; wsel = wlist[i].k; for (const d of $('wheel').children) d.classList.toggle('on', d.dataset.k === wsel); },
    radio(t) { $('radio').hidden = false; $('rn').textContent = t; rT = 3.5; }, radioLine(t) { $('rl').textContent = t || ''; if (t) $('radio').hidden = false; else if (rT <= 0) $('radio').hidden = true; $('radio').classList.toggle('air', !!t); },
    say(who, text) { $('subs').hidden = !text; $('who').textContent = who || ''; $('line').textContent = text || ''; },
    toast(t, d = 2.4) { $('toast').textContent = t; $('toast').classList.add('on'); toastT = d; },
    prompt(t) { $('prompt').hidden = !t; if (t && $('prompt').textContent !== t) $('prompt').textContent = t; },
    cash(n, d) { $('cash').textContent = `$${n}`; if (d) { $('cash').classList.remove('pop'); void $('cash').offsetWidth; $('cash').classList.add('pop'); } }, room(t) { $('room').hidden = !t; $('room').textContent = t || ''; },
    shop(t, items) { const e = $('shop'); e.hidden = !t; if (!t) return; e.textContent = ''; const h = document.createElement('b'); h.textContent = t; e.append(h); items.forEach(([n, p], i) => { const d = document.createElement('div'); d.textContent = `${i + 1}  ${n}`; const s = document.createElement('span'); s.textContent = `$${p}`; d.append(s); e.append(d); }); const f = document.createElement('small'); f.textContent = 'Press a number to buy, E to close'; e.append(f); },
    hero(n) { $('hero').textContent = n; },
    cine(on) { document.body.classList.toggle('cine', on); },
    play(on) { document.body.classList.toggle('playing', on); },
    banner(t, s) { $('banner').hidden = !t; $('bt').textContent = t || ''; $('bs').textContent = s || ''; },
    screen(n) { for (const e of document.querySelectorAll('.screen:not(#load)')) e.hidden = e.id !== n; },
    tick(dt) { if (rT > 0) rT -= dt; if (hitT > 0) { hitT -= dt; if (hitT <= 0) $('hitm').hidden = true; } if (toastT > 0) { toastT -= dt; if (toastT <= 0) $('toast').classList.remove('on'); } },
  }; return api;
}
