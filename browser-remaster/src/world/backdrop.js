// The hill town and headlands that ring the playable map. Stepped houses with terraces, roofs, stairs and trees.
import { rng } from './rng.js';
import { tint, WHITE } from './geo.js';
import { smooth } from './coast.js';
import { FAR_TOWERS, drawFar, drawHamlet, drawMosque } from './landmarks.js';
const PI = Math.PI, Y = [0, 1, 0], X = [1, 0, 0], NZ = [0, 0, -1];
const AREAS = [[-160, 214, -215, 400], [-238, -140, 44, 400], [200, 326, 44, 400]];
const away = (x, z) => Math.min(...AREAS.map(([a, b, c, d]) => Math.hypot(Math.max(0, a - x, x - b), Math.max(0, c - z, z - d))));
const hill = (x, z) => { const d = away(x, z), far = smooth(30, 160, Math.max(-238 - x, x - 326)), edge = smooth(-640, -420, x) * (1 - smooth(540, 760, x)), w = x * .8 + z * .35 + 26 * Math.sin(z * .011) + 14 * Math.sin(x * .017), k = ((w / 74) % 1 + 1) % 1, crest = k < .68 ? smooth(0, .68, k) : 1 - smooth(.68, 1, k); // dune ridges: long windward slope, short slip face
  return edge * (1 - smooth(60, 172, z) * (1 - far * .55)) * (Math.max(0, d - 20) * .05 + smooth(60, 190, d) * (10 + 9 * crest * (.6 + .4 * Math.sin(z * .013 + x * .006))) + smooth(150, 330, d) * 26 * (.4 + .6 * crest)); };
const far = (G, x, z) => { G.ck = 'far' + Math.floor(x / 150) + ',' + Math.floor(z / 150); return G; }; // big chunks: few draw calls
export { hill };
export function drawBackdrop(G) {
  const r = rng(303), taken = [[-130, -240, 36]], homes = []; G.kind = 0; for (const t of FAR_TOWERS) taken.push([t[0], t[1], 24]);
  for (let i = 0; i < 1500 && homes.length < 120; i++) { const west = r.chance(.6), x = west ? -166 - r() * 120 : r.range(-300, -150), z = west ? r.range(-210, 40) : r.range(-330, -222); if (away(x, z) < 10 || taken.some((t) => Math.hypot(t[0] - x, t[1] - z) < (t[2] || 15))) continue; taken.push([x, z]); homes.push([x, z]); }
  drawHamlet(G, homes, hill); drawFar(G, hill); drawMosque(G, -130, -240, 0);
  for (let i = 0; i < 420; i++) { const x = r.range(-420, 520), z = r.range(-380, 160), a = away(x, z); if (a < 6 || taken.some((t) => Math.hypot(t[0] - x, t[1] - z) < (t[2] || 9.5))) continue; const y = hill(x, z) - .35, s = r.range(.6, 1.6); far(G, x, z).frame(x, y, z, r() * 6); G.lathe(0, 0, [[s * .8, -.2], [s, s * .4], [s * .55, s * .8], [.001, s * .9]], 6, 'hedge', tint(r.pick(['#a9a06a', '#b0a26a', '#8f9a62']), r.range(.7, 1)), { r: 1 }); }
  // terrain: fine near the streets, coarse far away; sheer rock where it meets the sea
  const nr = (a, b) => { const e = 6, p = hill(a - e, b) - hill(a + e, b), s = hill(a, b - e) - hill(a, b + e), l = Math.hypot(p, 2 * e, s); return [p / l, 2 * e / l, s / l]; };
  const patch = (x0, x1, z0, z1) => { const S = 17, nx = Math.ceil((x1 - x0) / S), nz = Math.ceil((z1 - z0) / S); for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const a = x0 + (x1 - x0) * i / nx, b = x0 + (x1 - x0) * (i + 1) / nx, c = z0 + (z1 - z0) * j / nz, d = z0 + (z1 - z0) * (j + 1) / nz; const q = [[a, d], [b, d], [b, c], [a, c]], N = q.map(([x, z]) => nr(x, z)); const steep = Math.min(...N.map((n) => n[1])) < .86; far(G, (a + b) / 2, (c + d) / 2).frame(0, 0, 0, 0); G.poly(q.map(([x, z]) => [x, hill(x, z) - .3, z]), N, X, NZ, 'sand', tint(steep ? '#e9c78e' : '#f2d8a6')); } };
  patch(-640, -150, -520, 46); patch(-640, -232, 46, 171); patch(-150, 210, -520, -204); patch(206, 760, -520, 50); patch(320, 760, 50, 171);
  for (const [a, b] of [[-640, -232], [320.3, 760]]) { const n = Math.round((b - a) / 8); for (let i = 0; i < n; i++) { const p = a + (b - a) * i / n, q = a + (b - a) * (i + 1) / n, o = (x) => 171 + 2.5 * Math.sin(x * .3) + 2 * Math.sin(x * .13), hp = hill(p, 171) - .3, hq = hill(q, 171) - .3; far(G, p, 171).frame(0, 0, 0, 0); G.poly([[p, -5, o(p) + 3], [q, -5, o(q) + 3], [q, hq * .5, o(q)], [p, hp * .5, o(p)]], [0, .3, .95], X, Y, 'rubble', tint('#b9a98a'), [.5, .5, 1, 1]); G.poly([[p, hp * .5, o(p)], [q, hq * .5, o(q)], [q, hq, 170.9], [p, hp, 170.9]], [0, .4, .9], X, Y, 'rubble', tint('#c9b995')); } }
}
