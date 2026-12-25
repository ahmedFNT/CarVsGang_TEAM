// Co-op over the page's live room. Everything travels as presence (absolute state plus a short list of
// numbered events), so it works for every signed-in person who can open the page.
// `?net=local` uses a BroadcastChannel instead, for testing with two tabs.
const ABC = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
export const makeCode = () => Array.from({ length: 4 }, () => ABC[Math.floor(Math.random() * ABC.length)]).join('');
function localRoom(name) {
  const ch = new BroadcastChannel(`cvg-${name}`), me = Math.random().toString(36).slice(2, 12), peers = new Map(), fns = new Set(); let mine = {};
  const snap = () => [{ peer: me, sameTab: true, presence: mine }, ...[...peers].map(([peer, p]) => ({ peer, sameTab: false, presence: p.v }))]; const tell = () => { for (const f of fns) f({ peers: snap() }); };
  ch.onmessage = ({ data }) => { if (data.bye) peers.delete(data.id); else peers.set(data.id, { v: JSON.parse(data.v), t: Date.now() }); if (data.hi) send(); tell(); }; const send = (hi) => { const v = JSON.stringify(mine); api.bytes = Math.max(api.bytes || 0, v.length); if (v.length > 4096) throw new Error(`presence too big: ${v.length}`); ch.postMessage({ id: me, v, hi }); };
  const api = { presence(p) { mine = { ...mine, ...p }; send(); return Promise.resolve(); }, peers: snap, onPeers(f) { fns.add(f); f({ peers: snap() }); return () => fns.delete(f); }, leave() { ch.postMessage({ id: me, bye: 1 }); ch.close(); return Promise.resolve(); } }; send(true); return api;
}
export function createNet() {
  let room = null, off = null, seq = 0, events = [], sentAt = 0, extra = {}; const seen = new Map(), N = { on: false, host: false, code: '', me: '', peers: [], onEvent() {}, onChange() {}, onLost() {} };
  let api = null, tried = null; const local = new URLSearchParams(location.search).get('net') === 'local';
  // Resolves to true when this viewer can play online.
  N.ready = () => (tried ||= (async () => { if (local) return true; try { api = await Promise.race([self.claude?.use?.('room') ?? null, new Promise((r) => setTimeout(() => r(null), 65000))]); } catch { api = null; } return !!api; })());
  N.join = async (code, host) => {
    code = String(code).toUpperCase().replace(/[^A-Z0-9]/g, ''); if (code.length !== 4) throw new Error('Codes have four letters or numbers'); if (!(await N.ready())) throw new Error('Online play needs you to be signed in to Claude and opened from the shared game link'); await N.leave();
    room = local ? localRoom(code.toLowerCase()) : await api.join(`cvg-${code.toLowerCase()}`); N.on = true; N.host = host; N.code = code; seen.clear(); events = []; seq = Math.floor(Math.random() * 1e6); extra = { t: Date.now(), host: host ? 1 : 0 }; await room.presence({ ...extra, v: 3 });
    off = room.onPeers(({ peers }) => { const others = []; for (const p of peers) { if (p.sameTab) { N.me = p.peer; continue; } const d = p.presence; if (!d || d.v !== 3) continue; others.push({ id: p.peer, d }); let last = seen.get(p.peer); const ev = Array.isArray(d.e) ? d.e : []; if (last === undefined) { last = ev.length ? ev[ev.length - 1][0] : 0; seen.set(p.peer, last); } for (const e of ev) if (Array.isArray(e) && e[0] > last) { last = e[0]; if (e[2] === '*' || e[2] === N.me) N.onEvent(p.peer, String(e[1]), e.slice(3)); } seen.set(p.peer, last); }
      const was = N.peers.map((p) => p.id).join(); N.peers = others.slice(0, 3); if (N.peers.map((p) => p.id).join() !== was) N.onChange(N.peers); }, () => { if (N.on) { N.on = false; N.onLost(); } });
  };
  N.leave = async () => { off?.(); off = null; const r = room; room = null; N.on = N.host = false; N.peers = []; try { await r?.leave?.(); } catch { /* already gone */ } };
  N.send = (type, to, ...a) => { if (!N.on) return; events.push([++seq, type, to, ...a]); if (events.length > 14) events.shift(); sentAt = 0; };
  // Called every frame; build() makes the state only when it is time to send.
  N.tick = (build) => { if (!N.on || !room) return; const t = performance.now(); if (t - sentAt < 62) return; sentAt = t; const s = build(); room.presence({ ...s, e: events }).catch?.(() => {}); }; N.bytes = () => room?.bytes || 0;
  N.hostPeer = () => N.peers.find((p) => p.d.host); return N;
}
