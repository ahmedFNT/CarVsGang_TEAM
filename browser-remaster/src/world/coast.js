// The coast in numbers: beach profile, dunes, ramps, stairs, pier, quay. Pure functions, no three.js.
export const WATER = -2.2;
export const WALL = { z0: 170, z1: 171.2, x0: -232, x1: 224.5 };
export const RAMPS = [{ x: -62, hw: 5.5 }, { x: 94, hw: 5.5 }];          // car ramps through the sea wall
export const STAIRS = [{ x: -122, hw: 1.6 }, { x: 28, hw: 1.6 }, { x: 160, hw: 1.6 }];
export const PIER = { x: 37.5, hw: 2.6, z0: 206, z1: 220, z2: 288, y: 0.1, head: { hw: 8, z0: 273 } };
export const BOARDWALK = { z: 177.6, hw: 1.5, x0: -140, x1: 178 };
export const BUOYS = { x0: -222, x1: 314, z: 322 };
export const RADIO = { x0: -232, x1: -169, z0: 47, z1: 135 };
export const DOCKS = { x0: 225, x1: 320, z0: 50, z1: 172, gates: [74, 128], ghw: 4.5 };
export const DUNES = [[-128, 192, 13, 7, 1.0], [-104, 195, 10, 6, 0.8], [-92, 187, 9, 6, 0.7], [-22, 190, 12, 7, 1.0], [-3, 194, 10, 6, 0.8], [62, 191, 9, 7, 0.9], [126, 192, 13, 7, 1.05], [148, 188, 9, 6, 0.75], [-156, 189, 11, 7, 0.9], [-180, 184, 12, 6, 0.9]];
/** pontoons of the yacht basin, reached by a gangway from the promenade: main walk x+-hw, fingers reaching w metres west and e east */
export const MARINA = { x: 197, hw: 1.6, z0: 170, z1: 184, z2: 258, y: -1.3, fingers: [{ z: 214, w: 14, e: 20 }, { z: 234, w: 14, e: 20 }, { z: 254, w: 14, e: 20 }], yachts: [] };
for (const [x, z, L] of [[187, 224, 13], [204, 224, 15], [212, 224, 17], [187, 244, 14], [204, 244, 16], [212, 244, 18], [204, 204.5, 13], [212, 204.5, 12], [187, 264, 13], [205, 265, 19]]) MARINA.yachts.push([x, z, z > 260 || z < 210 ? (z < 210 ? Math.PI : 0) : 0, L]);
/** elevated monorail along the promenade */
export const RAIL = { x0: -640, x1: 206, z: 158.2, y: 9.4, station: { x0: 44, x1: 82, lift: 79 }, columns() { const o = []; for (let x = -622; x < 206; x += 24) { if (x > -232 && [...RAMPS, ...STAIRS].some((g) => Math.abs(g.x - x) < g.hw + 2.6)) o.push(x + 9); else o.push(x); } return o; } };
export const onMarina = (x, z) => { const m = MARINA; return (Math.abs(x - m.x) <= m.hw && z >= m.z0 && z <= m.z2) || m.fingers.some((f) => Math.abs(z - f.z) <= .8 && x > m.x - f.w && x < m.x + f.e); };
export const WALLGAPS = () => [...RAMPS, ...STAIRS, { x: MARINA.x, hw: MARINA.hw }];
const PROFILE = [[-10, -0.9], [0, -0.9], [30, -1.3], [46, -1.75], [53, -2.2], [60, -2.7], [85, -4.55], [120, -6.2], [600, -6.6]];
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const line = (d) => { for (let i = 1; i < PROFILE.length; i++) if (d <= PROFILE[i][0]) { const [a, y] = PROFILE[i - 1], [b, w] = PROFILE[i]; return y + (w - y) * clamp((d - a) / (b - a), 0, 1); } return -6.6; };
/** sand and seabed without ramps */
export function sandHeight(x, z) {
  const d0 = z - WALL.z1, d = d0 + (3.6 * Math.sin(x * 0.024 + 1) + 1.7 * Math.sin(x * 0.061)) * smooth(18, 44, d0);
  let h = (line(d - 5) + line(d) * 2 + line(d + 5)) / 4;
  if (d < 46) { for (const [a, b, rx, rz, k] of DUNES) { const u = (x - a) / rx, v = (z - b) / rz, q = u * u + v * v; if (q < 6) h += k * Math.exp(-q); } h += 0.035 * Math.sin(x * 0.55 + z * 0.23) * Math.sin(z * 0.47 - x * 0.12) * smooth(48, 38, d) ; }
  const e = Math.max(smooth(178, 214, x), smooth(-196, -230, x)); return mix(h, Math.min(h, -6.2), e);
}
const smoothDown = (a, b, x) => 1 - smooth(a, b, x);
export function onPier(x, z) { if (onMarina(x, z)) return true; const p = PIER, u = Math.abs(x - p.x); return (u <= p.hw && z >= p.z0 && z <= p.z2) || (u <= p.head.hw && z >= p.head.z0 && z <= p.z2); }
export function pierHeight(x, z) { const p = PIER; if (z >= p.z1) return p.y; const a = sandHeight(p.x, p.z0) + 0.02; return mix(a, p.y, (z - p.z0) / (p.z1 - p.z0)); }
/** everything south of the promenade */
export function coastHeight(x, z, deck = true) {
  if (deck && onMarina(x, z)) { const m = MARINA; return z >= m.z1 ? m.y : mix(.15, m.y, (z - m.z0) / (m.z1 - m.z0)); }
  if (deck && onPier(x, z)) return Math.max(pierHeight(x, z), sandHeight(x, z));
  let h = sandHeight(x, z);
  for (const s of STAIRS) if (Math.abs(x - s.x) <= s.hw && z < 175) return mix(0.15, sandHeight(s.x, 175), clamp((z - WALL.z0) / 5, 0, 1));
  if (z < 184) for (const r of RAMPS) { const u = Math.abs(x - r.x); if (u < 13) { const t = clamp((z - WALL.z0) / 13, 0, 1), y = mix(0.15, sandHeight(r.x, 183), t); h = mix(h, Math.max(y, h), smoothDown(r.hw + 0.4, 13, u) * smooth(184, 181, z)); } }
  return h;
}
export const inPlay = (x, z, m = 0) => (x > -160 - m && x < 214 + m && z > -215 - m) || (x > -240 - m && x < -140 + m && z > 44 - m) || (x > 200 - m && x < 326 + m && z > 44 - m);
