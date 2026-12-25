// What is under your feet: height, material, water. Pure functions, no three.js.
import { V, H, ROUNDABOUT as RB, VILLA, PROMENADE as PR, blocks, outer, kerbIn, KERB_R, FLOOR_Y } from './layout.js';
import { porchHeight } from './interiors.js';
import { WATER, RADIO, DOCKS, RAMPS, BOARDWALK, coastHeight, onPier } from './coast.js';
const HW = V.west, HR = V.harbour, HS = H.south, up = (d) => Math.min(1, Math.max(0, d / .22)); // metres inside the kerb -> rounded step
/** straight outer pavements [x0,x1,z0,z1]; shared with ground.js, which draws them */
const S0 = HS.z - HS.w / 2, G = DOCKS.gates, gh = DOCKS.ghw + .5, wk = HW.x - HW.w / 2, yk = HR.x + HR.w / 2, W = VILLA, vk = V.villaRd.x + V.villaRd.w / 2, ck = H.central.z - H.central.w / 2, nk = H.north.z - H.north.w / 2, ow = outer[0], oe = outer[1];
export const PAVE = [
  [RADIO.x0, ow.kx0, S0 - 4.5, S0], [oe.kx1, 224.7, S0 - 4.5, S0], [ow.kx1, W.x0, nk - 4.5, nk],
  [vk, W.x0, nk, W.westGate.z - 5.5], [vk, W.x0, W.westGate.z + 5.5, ck - KERB_R], [vk + KERB_R, W.southGate.x - 6.5, W.z1, ck], [W.southGate.x + 6.5, oe.kx0, W.z1, ck], [oe.kx0, oe.kx1, W.z1 - 2, W.z1],
  [yk, 224.7, S0, G[0] - gh], [yk, 224.7, G[0] + gh, G[1] - gh], [yk, 224.7, G[1] + gh, PR.z0], [RADIO.x0, wk, S0, PR.z0 + .02]];
/** the rounded pavement at the corner of the villa wall */
export const PAD = { cx: vk + KERB_R, cz: ck - KERB_R, pts: [...Array.from({ length: 11 }, (_, i) => { const a = i / 10 * Math.PI / 2; return [vk + KERB_R - Math.cos(a) * KERB_R, ck - KERB_R + Math.sin(a) * KERB_R]; }), [vk + KERB_R, W.z1], [W.x0 + W.cut, W.z1], [W.x0, W.z1 - W.cut], [W.x0, ck - KERB_R]] };
export function groundHeight(x, z) {
  if (z > PR.wallZ0 && !(x > DOCKS.x0 && z <= DOCKS.z1)) return coastHeight(x, z);
  const d = Math.hypot(x - RB.x, z - RB.z); if (d < RB.island) return d < RB.island - 1.6 ? .5 : .13;
  if (x > vk && x < PAD.cx && z > PAD.cz && z < ck && (x < W.x0 || z > W.z1 || x - W.x0 + W.z1 - z < W.cut)) return FLOOR_Y * up(KERB_R - Math.hypot(PAD.cx - x, z - PAD.cz));
  if (x > W.x0 && x < W.x1 + 1 && z < W.z1 + .5) return porchHeight(x, z) ?? .06; if (z > PR.z0 && x < 224.7) return FLOOR_Y * (x < wk ? 1 : up(z - PR.z0));
  for (const b of blocks) if (x > b.kx0 && x < b.kx1 && z > b.kz0 && z < b.kz1) return FLOOR_Y * up(kerbIn(b, x, z));
  for (const b of outer) if (x > b.kx0 && x < b.kx1 && z > b.kz0 && z < b.kz1) return FLOOR_Y * up(kerbIn(b, x, z));
  for (const [a, b, c, e] of PAVE) if (x > a && x < b && z > c && z < e) return FLOOR_Y; return 0;
}
export const isWater = (x, z) => z > PR.wallZ1 && !(x > DOCKS.x0 && z <= DOCKS.z1) && !onPier(x, z) && coastHeight(x, z) < WATER - .04;
export function surface(x, z) {
  if (isWater(x, z)) return 'water';
  if (z > PR.wallZ0 && !(x > DOCKS.x0 && z <= DOCKS.z1)) { if (onPier(x, z) || (Math.abs(z - BOARDWALK.z) < BOARDWALK.hw && x > BOARDWALK.x0 - 1 && x < BOARDWALK.x1 + 1)) return 'walk'; return z < 178 && RAMPS.some((r) => Math.abs(x - r.x) < r.hw) ? 'road' : 'sand'; }
  const g = W.southGate, f = W.fountain;
  if (x > W.x0 && x < W.x1 && z < W.z1) { if ((Math.abs(x - g.x) < 4.5 && z > f.z) || (x < f.x && Math.abs(z - W.westGate.z) < 4) || Math.hypot(x - f.x, z - f.z) < 14.5) return 'road'; if (Math.abs(x - W.pool.x) < 8.7 && Math.abs(z - W.pool.z) < 12.7) return 'walk'; return Math.abs(x - W.house.x) < 9 && z > W.house.z && z < f.z ? 'walk' : 'grass'; }
  if (Math.hypot(x - RB.x, z - RB.z) < RB.island - 1.6) return 'grass';
  if (x < wk - 3 && z > 60 && z < 131 && !(x > -180 && z > 74 && z < 111)) return 'grass';
  const y = groundHeight(x, z); return y > .02 ? 'walk' : 'road';
}
