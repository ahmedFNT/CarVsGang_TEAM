// Geometry writer: everything is merged into one buffer per (chunk, material, detail level).
import * as THREE from 'three';
import { LAYER, TILE } from './materials.js';
import { CELL, LEAF, ADS } from './atlas.js';
const CH = 70;
const lin = (c) => { const v = c / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const cache = new Map();
/** '#rrggbb' or [r,g,b] linear -> linear bytes */
export function tint(c, k = 1) { if (Array.isArray(c)) return c.map((v) => v * k); let t = cache.get(c); if (!t) { const n = parseInt(c.slice(1), 16); t = [lin(n >> 16) * 255, lin((n >> 8) & 255) * 255, lin(n & 255) * 255]; cache.set(c, t); } return k === 1 ? t : [t[0] * k, t[1] * k, t[2] * k]; }
export const WHITE = [255, 255, 255];

class Buf {
  constructor() { this.n = 0; this.m = 0; this.cap = 4096; this.ic = 6144; this.p = new Float32Array(this.cap * 3); this.nn = new Int8Array(this.cap * 4); this.t = new Float32Array(this.cap * 2); this.c = new Uint8Array(this.cap * 4); this.l = new Uint8Array(this.cap * 4); this.i = new Uint32Array(this.ic); }
  grow() { this.cap *= 2; const g = (a, k) => { const b = new a.constructor(this.cap * k); b.set(a); return b; }; this.p = g(this.p, 3); this.nn = g(this.nn, 4); this.t = g(this.t, 2); this.c = g(this.c, 4); this.l = g(this.l, 4); }
  v(x, y, z, nx, ny, nz, u, v, c, a, l0, l1, l2, l3) {
    if (this.n >= this.cap) this.grow(); const n = this.n++; const q = n * 4; this.p[n * 3] = x; this.p[n * 3 + 1] = y; this.p[n * 3 + 2] = z; this.nn[q] = nx * 127; this.nn[q + 1] = ny * 127; this.nn[q + 2] = nz * 127; this.t[n * 2] = u; this.t[n * 2 + 1] = v;
    this.c[q] = Math.min(255, c[0]); this.c[q + 1] = Math.min(255, c[1]); this.c[q + 2] = Math.min(255, c[2]); this.c[q + 3] = a; this.l[q] = l0; this.l[q + 1] = l1; this.l[q + 2] = l2; this.l[q + 3] = l3; return n;
  }
  tri(a, b, c) { if (this.m + 3 > this.ic) { this.ic *= 2; const b2 = new Uint32Array(this.ic); b2.set(this.i); this.i = b2; } this.i[this.m++] = a; this.i[this.m++] = b; this.i[this.m++] = c; }
}

export class Geo {
  constructor() { this.bufs = new Map(); this.ck = '0,0'; this.mode = 0; this.brk = new Map(); this.F = { x: 0, y: 0, z: 0, s: 0, c: 1 }; this.kind = 0; this.dark = 1; this.lit = 1; }
  at(x, z) { this.ck = Math.floor(x / CH) + ',' + Math.floor(z / CH); return this; }
  /** local frame: +x right along the facade seen from outside, +y up, +z outward (heading h) */
  frame(x, y, z, h = 0) { this.F = { x, y, z, s: Math.sin(h), c: Math.cos(h), h }; return this; }
  detail(on) { this.mode = on ? 1 : 0; return this; }
  buf(mat) { const k = this.ck + '|' + mat + '|' + this.mode; let b = this.bufs.get(k); if (!b) this.bufs.set(k, b = new Buf()); if (this.rec) { if (!this.rec.has(b)) this.rec.set(b, [b.m, 0]); } return b; }
  begin() { this.rec = new Map(); } end(id) { for (const [b, r] of this.rec) r[1] = b.m; this.brk.set(id, this.rec); this.rec = null; }
  vert(b, x, y, z, nx, ny, nz, u, v, c, a, l0, l1, l2, l3) { const f = this.F; return b.v(f.x + x * f.c + z * f.s, f.y + y, f.z - x * f.s + z * f.c, nx * f.c + nz * f.s, ny, -nx * f.s + nz * f.c, u, v, c, a, l0, l1, l2, l3); }
  /** planar polygon, CCW from outside; uv = metres / tile from an origin-independent basis (ux,uy vectors) */
  poly(pts, n, ux, uv, layer, c, ks = null) {
    const L = LAYER[layer], b = this.buf('solid'), T = TILE[L], ids = []; const d = this.dark;
    pts.forEach((p, i) => { const k = (ks ? ks[i] : 1) * d; const m = n[0].length ? n[i] : n; ids.push(this.vert(b, p[0], p[1], p[2], m[0], m[1], m[2], (p[0] * ux[0] + p[1] * ux[1] + p[2] * ux[2]) / T, -(p[0] * uv[0] + p[1] * uv[1] + p[2] * uv[2]) / T, k === 1 ? c : [c[0] * k, c[1] * k, c[2] * k], this.kind === 3 ? this.lit * 255 : 255, L, this.kind, 0, 0)); });
    for (let i = 2; i < ids.length; i++) b.tri(ids[0], ids[i - 1], ids[i]);
  }
  /** wall rectangle in the plane z */
  wall(x0, x1, y0, y1, z, layer, c, kb = 1, kt = 1) { if (x1 - x0 < 1e-3 || y1 - y0 < 1e-3) return; this.poly([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]], [0, 0, 1], [1, 0, 0], [0, 1, 0], layer, c, [kb, kb, kt, kt]); }
  /** axis-aligned (in frame) box. skip: string of faces to omit: l r b t n(ear, +z) f(ar) */
  box(x0, x1, y0, y1, z0, z1, layer, c, skip = 'f', o = {}) {
    const P = (a, n, u, v, kb) => this.poly(a, n, u, v, layer, c, kb);
    const v = o.grain ? 1 : 0, X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1];
    if (!skip.includes('n')) P([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], Z, v ? Y : X, v ? X : Y);
    if (!skip.includes('f')) P([[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], [0, 0, -1], v ? Y : X, v ? X : Y);
    if (!skip.includes('r')) P([[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], X, v ? Y : Z, v ? Z : Y);
    if (!skip.includes('l')) P([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0], v ? Y : Z, v ? Z : Y);
    if (!skip.includes('t')) P([[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]], Y, X, Z);
    if (!skip.includes('b')) P([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], [0, -1, 0], X, Z, [.6, .6, .6, .6]);
  }
  /** box centred at x,z with its own yaw and optional pitch-free transform */
  cube(x, y, z, sx, sy, sz, layer, c, skip = 'b') { this.box(x - sx / 2, x + sx / 2, y, y + sy, z - sz / 2, z + sz / 2, layer, c, skip); }
  /** beam between two points with square section */
  beam(a, b, w, layer, c, h = w) {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d); if (l < 1e-4) return; const D = d.map((v) => v / l); let s = Math.abs(D[1]) > 0.98 ? [1, 0, 0] : [D[2], 0, -D[0]]; const sl = Math.hypot(...s); s = s.map((v) => v / sl); const u = [D[1] * s[2] - D[2] * s[1], D[2] * s[0] - D[0] * s[2], D[0] * s[1] - D[1] * s[0]];
    const p = (e, i, j) => [e[0] + s[0] * i * w / 2 + u[0] * j * h / 2, e[1] + s[1] * i * w / 2 + u[1] * j * h / 2, e[2] + s[2] * i * w / 2 + u[2] * j * h / 2];
    for (const [i, j, k, m, n] of [[1, -1, 1, 1, s], [-1, 1, -1, -1, s.map((v) => -v)], [1, 1, -1, 1, u], [-1, -1, 1, -1, u.map((v) => -v)]]) this.poly([p(a, i, j), p(b, i, j), p(b, k, m), p(a, k, m)].reverse(), n, D, i === k ? u : s, layer, c);
    this.poly([p(b, -1, -1), p(b, 1, -1), p(b, 1, 1), p(b, -1, 1)], D, s, u, layer, c);
  }
  /** surface of revolution round local (x,z): profile [[r,y],...] from bottom to top */
  lathe(x, z, prof, seg, layer, c, o = {}) {
    const L = LAYER[layer], b = this.buf(o.mat || 'solid'), T = TILE[L] || 1; let v = 0; const rows = [];
    for (let i = 0; i < prof.length; i++) {
      const [r, y] = prof[i], a = prof[Math.max(0, i - 1)], e = prof[Math.min(prof.length - 1, i + 1)]; if (i) v += Math.hypot(r - prof[i - 1][0], y - prof[i - 1][1]); let nr = e[1] - a[1], ny = a[0] - e[0]; const l = Math.hypot(nr, ny) || 1; nr /= l; ny /= l; const row = [], per = Math.max(1, Math.round(6.283 * (o.r || prof[0][0]) / T));
      for (let k = 0; k <= seg; k++) { const an = -k / seg * 6.28318, s = Math.sin(an), q = Math.cos(an), kk = o.ks ? o.ks[i] : 1; row.push(this.vert(b, x + s * r + (o.lean ? o.lean(y)[0] : 0), y, z + q * r + (o.lean ? o.lean(y)[1] : 0), s * nr, ny, q * nr, k / seg * per, -v / T, [c[0] * kk, c[1] * kk, c[2] * kk], this.kind === 3 ? this.lit * 255 : 255, L, o.kind ?? (o.mat && this.kind === 3 ? 1 : this.kind), 0, 0)); } rows.push(row);
    }
    for (let i = 0; i + 1 < rows.length; i++) for (let k = 0; k < seg; k++) { const A = rows[i][k], B = rows[i][k + 1], C = rows[i + 1][k + 1], D = rows[i + 1][k]; b.tri(A, D, B); b.tri(B, D, C); }
  }
  cyl(x, z, y0, y1, r0, r1, seg, layer, c, cap = true, o = {}) { const p = [[r0, y0], [r1, y1]]; this.lathe(x, z, p, seg, layer, c, o); if (cap) this.lathe(x, z, [[r1, y1], [0.001, y1]], seg, layer, c, o); }
  /** glass pane (plane z): kind 0 home, 1 shop, 2 office, 3 far facade; optional arch rise */
  pane(x0, x1, y0, y1, z, kind, seed, lit, depth = 4, rise = 0, far = null) {
    const b = this.buf('glass'), w = x1 - x0, h = y1 - y0, c = far || [w / 12 * 255, h / 12 * 255, (seed * 37) & 255], a = far ? 255 : depth / 8 * 255, sd = (seed * 53) & 255, q = (x, y) => this.vert(b, x, y, z, 0, 0, 1, x - x0, y - y0, c, a, 0, kind, sd, lit * 255);
    if (!rise) { const i = [q(x0, y0), q(x1, y0), q(x1, y1), q(x0, y1)]; b.tri(i[0], i[1], i[2]); b.tri(i[0], i[2], i[3]); return; }
    const o = q((x0 + x1) / 2, y0); let pv = q(x1, y0); const n = 8; for (let k = 0; k <= n; k++) { const t = k / n * 2 - 1, xx = (x0 + x1) / 2 - t * w / 2, v = q(xx, y1 - rise + rise * Math.sqrt(Math.max(0, 1 - t * t))); b.tri(o, pv, v); pv = v; } b.tri(o, pv, q(x0, y0));
  }
  /** atlas quad: corners bl, br, tr, tl in local space */
  card(mat, cell, p, n, c = WHITE, a = 255, l1 = 0, l2 = 0, l3 = [0, 0, 0, 0], flip = false, sub = null, ns = null) {
    const leaf = mat === 'leaf', R = (leaf ? LEAF : mat === 'ads' ? ADS : CELL)[cell], W = 2048, H = leaf ? 1024 : 2048, b = this.buf(mat), e = 1.5; let x0 = (R[0] + e) / W, x1 = (R[0] + R[2] - e) / W, y0 = (R[1] + e) / H, y1 = (R[1] + R[3] - e) / H; if (sub) { const X = x0, XX = x1 - x0, Y = y0, YY = y1 - y0; x0 = X + XX * sub[0]; x1 = X + XX * sub[1]; y0 = Y + YY * sub[2]; y1 = Y + YY * sub[3]; } if (flip) [x0, x1] = [x1, x0];
    const t = [[x0, y1], [x1, y1], [x1, y0], [x0, y0]], i = p.map((q, k) => { const m = ns ? ns[k] : n; return this.vert(b, q[0], q[1], q[2], m[0], m[1], m[2], t[k][0], t[k][1], c, a, 0, l1, l2, l3[k]); }); b.tri(i[0], i[1], i[2]); b.tri(i[0], i[2], i[3]);
  }
  sheet(mat, x0, x1, z0, z1, y) { const b = this.buf(mat), i = [[x0, z1], [x1, z1], [x1, z0], [x0, z0]].map(([x, z]) => this.vert(b, x, y, z, 0, 1, 0, x, z, WHITE, 255, 0, 0, 0, 0)); b.tri(i[0], i[1], i[2]); b.tri(i[0], i[2], i[3]); }
  /** flat decal on the ground, centred, heading h (its texture's up points along the heading) */
  ground(cell, x, z, h, w, l, y = 0.012, c = WHITE, a = 255, sub = null) { const s = Math.sin(h), q = Math.cos(h), P = (u, v) => [x - u * q + v * s, y, z + u * s + v * q]; this.card('decal', cell, [P(-w / 2, -l / 2), P(w / 2, -l / 2), P(w / 2, l / 2), P(-w / 2, l / 2)], [0, 1, 0], c, a, 0, 0, undefined, false, sub); }
  /** decal or sign on a wall at plane z */
  poster(mat, cell, cx, cy, w, h, z, rot = 0, c = WHITE, a = 255, lit = 0, sub = null) { const s = Math.sin(rot), q = Math.cos(rot), P = (u, v) => [cx + u * q - v * s, cy + u * s + v * q, z]; this.card(mat, cell, [P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2)], [0, 0, 1], c, a, lit, 0, undefined, false, sub); }
  bulb(x, y, z, r, c, kind = 0) { const b = this.buf('lamp'); const f = this.F, X = this.lathe; this.lathe(x, z, [[0.001, y - r], [r * .8, y - r * .6], [r, y], [r * .8, y + r * .6], [0.001, y + r]], 8, 'plain', c, { mat: 'lamp', kind }); }
  lampBox(x0, x1, y0, y1, z0, z1, c, kind = 0) { const b = this.buf('lamp'); for (const [P, n] of [[[[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1]], [[[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], [0, 0, -1]], [[[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], [1, 0, 0]], [[[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0]], [[[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], [0, -1, 0]]]) { const i = P.map((p) => this.vert(b, p[0], p[1], p[2], n[0], n[1], n[2], 0, 0, c, 255, 0, kind, 0, 0)); b.tri(i[0], i[1], i[2]); b.tri(i[0], i[2], i[3]); } }

  build(mats, group) {
    const list = []; let tris = 0;
    for (const [k, b] of this.bufs) {
      if (!b.m) continue; const [ck, mat, mode] = k.split('|'), g = new THREE.BufferGeometry(); const A = (n, a, s, nz) => g.setAttribute(n, new THREE.BufferAttribute(a.slice(0, b.n * s), s, nz));
      A('position', b.p, 3); A('normal', b.nn, 4, true); g.attributes.normal = new THREE.BufferAttribute(b.nn.slice(0, b.n * 4), 4, true); A('uv', b.t, 2); A('aC', b.c, 4, true); A('aL', b.l, 4, true); g.setIndex(new THREE.BufferAttribute(b.n < 65536 ? new Uint16Array(b.i.subarray(0, b.m)) : b.i.slice(0, b.m), 1)); g.computeBoundingSphere();
      const m = new THREE.Mesh(g, mats[mat]); m.name = 'world:' + k; m.matrixAutoUpdate = false; m.receiveShadow = mat !== 'lamp'; m.castShadow = mat === 'solid' || mat === 'leaf'; if (mat === 'decal') { m.renderOrder = 2; } group.add(m); b.mesh = m; tris += b.m / 3;
      list.push({ mesh: m, mode: +mode, mat, c: g.boundingSphere.center, r: g.boundingSphere.radius }); b.p = b.nn = b.t = b.c = b.l = b.i = null;
    }
    this.list = list; this.tris = tris; return list;
  }
  hide(id) { const r = this.brk.get(id); if (!r) return; for (const [b, [s, e]] of r) { const ix = b.mesh.geometry.index; ix.array.fill(0, s, e); ix.addUpdateRange(s, e - s); ix.needsUpdate = true; } this.brk.delete(id); }
}
