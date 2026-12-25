// Where every prop stands, and the 2D colliders. Pure data, no three.js.
import { rng } from './rng.js';
import { V, H, KERB_R, ROUNDABOUT, VILLA, PROMENADE, ALLEY, lots, spawn, bakery, sidewalks } from './layout.js';
import { RAMPS, STAIRS, PIER, BOARDWALK, RAIL, coastHeight, onPier } from './coast.js';
import { placeColliders, LIFEGUARD, BEACHED, CONTAINERS, LOWWALLS, SHED, RACKS } from './places.js';
import { groundHeight } from './heights.js';
import { doorways, roomColliders } from './interiors.js';

const PI = Math.PI;
// collider per kind: c = circle radius, b = [hx,hz], soft = breakable
const C = {
  lamp: { c: 0.17, h: 7 }, lampProm: { c: 0.2, h: 5 }, signal: { c: 0.15, h: 6 }, palm: { c: 0.28, h: 9 }, tree: { c: 0.26, h: 7 }, olive: { c: 0.3, h: 5 }, cypress: { c: 0.45, h: 9 }, umbrellaPine: { c: 0.35, h: 11 },
  bush: { c: 0.95, h: 1.3, soft: 1 }, hedge: { b: [1, 0.4], h: 1.1, soft: 1 }, bench: { b: [0.95, 0.35], h: 0.9, soft: 1 }, bin: { c: 0.3, h: 1, soft: 1 }, planter: { b: [0.9, 0.45], h: 0.9 }, pot: { c: 0.32, h: 1, soft: 1 },
  bollard: { c: 0.12, h: 0.9 }, hydrant: { c: 0.2, h: 0.8, soft: 1 }, shelter: { b: [2.1, 0.75], h: 2.6 }, stall: { b: [1.35, 0.85], h: 2.4, soft: 1 }, crates: { b: [0.6, 0.5], h: 1.1, soft: 1 },
  barrier: { b: [1.25, 0.32], h: 1.15, soft: 1 }, table: { c: 0.62, h: 0.9, soft: 1 }, parasol: { c: 0.62, h: 2.6, soft: 1 }, kiosk: { b: [1.6, 1.3], h: 3 }, kioskBeach: { b: [2.1, 1.5], h: 3.2 }, dumpster: { b: [0.95, 0.6], h: 1.4 }, concrete: { b: [1.5, 0.35], h: 0.95 },
  pump: { b: [0.55, 0.35], h: 1.9 }, tyres: { c: 0.42, h: 1, soft: 1 }, cone: { c: 0.2, h: 0.7, soft: 1 }, lounger: { b: [0.35, 0.95], h: 0.6, soft: 1 }, scooter: { b: [0.3, 0.85], h: 1.1, soft: 1 }, phone: { b: [0.45, 0.45], h: 2.3 }, transformer: { b: [0.6, 0.35], h: 1.7 },
  chair: { c: 0.27, h: 0.85, soft: 1 }, aboard: { b: [0.32, 0.26], h: 1, soft: 1 }, newsrack: { b: [0.75, 0.3], h: 1.4, soft: 1 }, postbox: { c: 0.26, h: 1.3 }, fence: { b: [1.0, 0.08], h: 0.95, soft: 1 }, barrow: { b: [0.55, 1.1], h: 1.1, soft: 1 }, drum: { c: 0.31, h: 0.9, soft: 1 }, bigcrate: { b: [0.62, 0.62], h: 1.25, soft: 1 }, pallets: { b: [0.62, 0.52], h: 0.9, soft: 1 }, forklift: { b: [0.62, 1.35], h: 2.1 }, sacks: { b: [1.15, 0.42], h: 0.95 }, spool: { c: 0.75, h: 1.4 },
  parasolBeach: { c: 0.14, h: 2.3, soft: 1 }, boards: { b: [1.0, 0.3], h: 2, soft: 1 }, netpost: { c: 0.07, h: 2.4 }, windbreak: { b: [1.4, 0.08], h: 1.1, soft: 1 }, castle: { c: 0.5, h: 0.6, soft: 1 }, mooring: { c: 0.25, h: 0.6 }, truck: { b: [1.25, 5.2], h: 3.6 }, crossSign: { c: 0.06, h: 2.7 }, clockpost: { c: 0.14, h: 4.4 }, dishBig: { c: 1.3, h: 4.6 },
  wreckSign: { c: 0.12, h: 2.5 }, post: { c: 0.09, h: 2.8, soft: 1 }, statue: { c: 1.1, h: 4 }, bougain: {}, laundry: {}, wire: {}, boat: {}, flowerbed: {}, umbrellaBig: { c: 0.1, h: 3, soft: 1 },
};

// what bullets pass through, and the colour of the debris when it breaks
const THIN = new Set(['lamp', 'lampProm', 'lampOld', 'signal', 'bush', 'hedge', 'bollard', 'post', 'parasol', 'umbrellaBig', 'parasolBeach', 'netpost', 'windbreak', 'fence', 'chair', 'table', 'cone', 'crossSign', 'clockpost', 'boards', 'castle', 'aboard', 'lounger']);
export const DEBRIS = { bush: '#5f7a35', hedge: '#5f7a35', bench: '#c08a58', bin: '#3f6a52', pot: '#b5613c', hydrant: '#c23a26', stall: '#c9a67c', crates: '#a88760', barrier: '#3f6f9a', table: '#d8d0c0', parasol: '#e8dcc0', tyres: '#2a2a2b', cone: '#e0591f', lounger: '#f2ece0', scooter: '#8f9a98', post: '#26292c', umbrellaBig: '#e8dcc0', chair: '#3f7f8f', aboard: '#3a2c22', newsrack: '#2f6f86', fence: '#d8c8a8', barrow: '#a88760', drum: '#2f6f86', bigcrate: '#b08a5c', pallets: '#b08a5c', parasolBeach: '#e8744a', boards: '#f0c24a', windbreak: '#4a8fa8', castle: '#d8bd8c' };
C.lampOld = { ...C.lamp };
export const props = [];
let pid = 0;
const taken = [];
function free(x, z, r) { for (const t of taken) if (Math.hypot(t[0] - x, t[1] - z) < t[2] + r) return false; return true; }
function put(kind, x, z, rot = 0, o = {}) {
  const p = { kind, x, z, rot, s: 1, seed: 5000 + pid * 13, ...o, id: 'p' + pid++ }; props.push(p);
  taken.push([x, z, o.room ?? 0.8]); return p;
}
for (const d of doorways) taken.push(d);
for (const p of spawn.parked) taken.push([p.x, p.z, 1.4]);
for (const p of [spawn.car, spawn.hero, ...spawn.lookouts, ...spawn.gang, spawn.boss]) taken.push([p.x, p.z, 1.6]);
for (const p of [...spawn.nitro, ...spawn.fuel]) taken.push([p.x, p.z, 1.2]);

// ---- streets ----
function street(name, r, cfg) {
  const vert = !!V[name], rd = V[name] || H[name], cross = Object.values(vert ? H : V);
  const c = vert ? rd.x : rd.z, a0 = vert ? rd.z0 : rd.x0, a1 = vert ? rd.z1 : rd.x1;
  const stops = cross.map((q) => ({ p: vert ? q.z : q.x, h: q.w / 2 + KERB_R + 5.6 })).filter((q) => q.p >= a0 - 1 && q.p <= a1 + 1).sort((p, q) => p.p - q.p);
  for (const side of [-1, 1]) for (let i = 0; i + 1 < stops.length; i++) {
    let s0 = stops[i].p + stops[i].h + 1, s1 = stops[i + 1].p - stops[i + 1].h - 1;
    const ra = (q) => (name === 'avenue' && q === H.central.z) || (name === 'central' && q === 0);
    if (ra(stops[i].p)) s0 = stops[i].p + 37; if (ra(stops[i + 1].p)) s1 = stops[i + 1].p - 37;
    if (s1 - s0 < 3) continue;
    if (cfg.skip && cfg.skip(side, (s0 + s1) / 2)) continue;
    const kerb = c + side * rd.w / 2, at = (t, off) => vert ? [kerb + side * off, t] : [t, kerb + side * off];
    const face = vert ? (side > 0 ? -PI / 2 : PI / 2) : (side > 0 ? PI : 0); // towards the road
    const n = Math.max(1, Math.round((s1 - s0) / cfg.lampGap));
    const isAlley = (t) => vert && Math.abs(t - ALLEY.z) < 6 && ((name === 'herring' && side > 0) || (name === 'market') || (name === 'avenue' && side < 0));
    if (cfg.lamp) for (let k = 0; k < n; k++) { const t = s0 + (s1 - s0) * (k + (side > 0 ? 0.3 : 0.7)) / n; if (isAlley(t)) continue; const [x, z] = at(t, 0.8); put(cfg.lamp, x, z, face, { room: 1.6 }); }
    if (cfg.tree) { const m = Math.floor((s1 - s0) / cfg.treeGap); for (let k = 0; k < m; k++) { const t = s0 + (s1 - s0) * (k + 0.5) / m, [x, z] = at(t, 0.95); if (isAlley(t) || !free(x, z, 0.9)) continue; put(typeof cfg.tree === 'string' ? cfg.tree : r.pick(cfg.tree), x, z, r() * 6.28, { room: 1.2, s: r.range(0.85, 1.15), grate: true }); } }
    for (let t = s0 + 2; t < s1 - 2; t += cfg.bitGap * r.range(0.6, 1.4)) {
      if (isAlley(t)) continue; const k = r.pick(cfg.bits); const wall = ['pot', 'crates', 'scooter', 'planterW'].includes(k);
      const [x, z] = at(t, k === 'bench' ? 0.95 : wall ? rd.sw - 0.5 : 0.6); if (!free(x, z, 1.1)) continue;
      put(k, x, z, k === 'scooter' ? face + PI / 2 : face, { room: 1.1 });
    }
  }
}
{
  const r = rng(21);
  street('herring', r, { lampGap: 21, bitGap: 6, bits: ['pot', 'crates', 'pot', 'bench', 'bin', 'pot', 'scooter'], lamp: 'lampOld' });
  street('market', r, { lamp: 'lamp', lampGap: 27, tree: ['palm', 'palm', 'tree'], treeGap: 18, bitGap: 6.5, bits: ['bin', 'crates', 'stall', 'hydrant', 'pot', 'scooter', 'stall', 'transformer'] });
  street('avenue', r, { lamp: 'lamp', lampGap: 26, tree: 'palm', treeGap: 9, bitGap: 9, bits: ['bench', 'bin', 'planter', 'hydrant', 'planter', 'phone'] });
  street('villaRd', r, { lamp: 'lamp', lampGap: 28, tree: ['palm', 'palm', 'tree'], treeGap: 15, bitGap: 10, bits: ['bin', 'bench', 'hydrant', 'transformer'], skip: (s, t) => s > 0 && t < 50 });
  street('east', r, { lamp: 'lamp', lampGap: 28, tree: ['palm', 'palm', 'tree'], treeGap: 16, bitGap: 12, bits: ['bin', 'scooter', 'dumpster', 'hydrant'], skip: (s, t) => false });
  street('north', r, { lamp: 'lamp', lampGap: 28, tree: ['palm', 'palm', 'tree'], treeGap: 18, bitGap: 11, bits: ['bin', 'scooter', 'pot', 'crates', 'dumpster'] });
  street('central', r, { lamp: 'lamp', lampGap: 27, tree: 'palm', treeGap: 14, bitGap: 9, bits: ['bench', 'bin', 'planter', 'hydrant', 'planter'], skip: (s, t) => s < 0 && t > 80 });
  street('south', r, { lamp: 'lamp', lampGap: 27, tree: ['palm', 'palm', 'tree'], treeGap: 15, bitGap: 9, bits: ['bin', 'scooter', 'pot', 'hydrant', 'transformer'] });
  // Corniche: landward side only
  street('west', r, { lamp: 'lamp', lampGap: 26, tree: 'palm', treeGap: 15, bitGap: 10, bits: ['bench', 'bin', 'planter', 'hydrant'], skip: () => false });
  for (let i = props.length; i--;) if (props[i].kind === 'palm' && props[i].x < -160 && props[i].z > 76 && props[i].z < 114) props.splice(i, 1); // keep the station front open
  street('harbour', r, { lamp: 'lamp', lampGap: 26, bitGap: 9, bits: ['drum', 'transformer', 'bigcrate', 'pallets', 'bin', 'dumpster'], skip: () => false });
  street('corniche', r, { lamp: 'lamp', lampGap: 27, tree: 'palm', treeGap: 13, bitGap: 8, bits: ['bench', 'planter', 'bin', 'planter'], skip: (s) => s > 0 });
  // villa side of Central (long wall): lamps + trees, clear of the gate
  for (let x = 95; x < 172; x += 13.5) { if (Math.abs(x - VILLA.southGate.x) < 11) continue; put(((x / 13.5) | 0) % 2 ? 'lamp' : 'palm', x, -38.1, 0, { room: 1.2, grate: true }); }
  // Traffic lights at the four approaches
  for (const [v, h] of [['market', 'central'], ['villaRd', 'central'], ['avenue', 'south'], ['villaRd', 'south'], ['avenue', 'corniche'], ['villaRd', 'corniche']]) {
    const a = V[v], b = H[h], dx = a.w / 2, dz = b.w / 2, k = KERB_R + 4, e = 1.7; // on the straight kerb just before the curve
    put('signal', a.x - dx - e, b.z - dz - k, PI, { arm: 1 }); put('signal', a.x + dx + e, b.z + dz + k, 0, { arm: 1 });       // faces traffic coming along Z
    put('signal', a.x + dx + k, b.z - dz - (v === 'villaRd' && h === 'central' ? .9 : e), PI / 2, {}); put('signal', a.x - dx - k, b.z + dz + e, -PI / 2, {});
  }
  put('shelter', 10.95, -66, -PI / 2, { room: 3 }); put('shelter', -10.95, 24, PI / 2, { room: 3 }); put('shelter', 101, 66.2, PI, { room: 3 });
  // Bollards at the alley mouths' flanks and round the roundabout pockets
  for (const x of [-121.4, -73.7, -58.3, -10.6]) for (const s of [-1, 1]) put('bollard', x, ALLEY.z + s * 3.1);
  for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    put('lamp', sx * 19.3, ROUNDABOUT.z + sz * 19.3, Math.atan2(-sx, -sz)); put('palm', sx * 21.6, ROUNDABOUT.z + sz * 21.6, 0, { s: 1.05 }); put('planter', sx * 26, ROUNDABOUT.z + sz * 18.2);
  }
}
// ---- Herringbone Street: the original's blue barriers, in the same rows of three with gaps ----
for (const [z, open] of [[-88, 1], [-50, -1], [2, 1], [36, -1], [84, 1], [112, -1]]) { put('barrier', -130, z + 1.6, 0.06 * open, { room: 1.5 }); put('barrier', -130 - open * 5.4, z, -0.05 * open, { room: 1.5 }); }
put('stall', -121.4, -116.4, -PI / 2, { room: 1.5, bread: true }); put('table', -121.3, -128.6, 0); put('table', -121.3, -131, 0.4);
// ---- Alleys ----
{
  const r = rng(33);
  for (const [x0, x1] of [[-117, -78], [-54, -15]]) for (let x = x0 + 3; x < x1 - 2; x += r.range(4, 7)) { const s = r.chance(0.5) ? 1 : -1; const k = r.pick(['crates', 'bin', 'pot', 'dumpster', 'crates', 'scooter']); const z = ALLEY.z + s * (k === 'dumpster' ? 2.75 : 2.9); if (free(x, z, 1)) put(k, x, z, s > 0 ? PI : 0); }
  for (const [x0, x1] of [[-117, -78], [-54, -15]]) for (let x = x0 + 5; x < x1; x += r.range(5, 8)) put('laundry', x, ALLEY.z, 0, { span: ALLEY.w, y: r.range(5.2, 7.6), cloth: r.chance(0.75) });
}
// ---- Square ----
{
  const cx = 37.5, cz = 98.5, r = rng(44);
  put('fountain', cx, cz, 0, { r: 5 });
  for (const [x, z] of [[17, 74], [17, 86], [17, 111], [17, 123], [58.5, 74], [58.5, 86], [58.5, 111], [58.5, 123], [30, 72], [45, 72], [30, 125.5], [45, 125.5]]) put('palm', x, z, r() * 6, { s: r.range(0.95, 1.25), bed: true });
  for (const [x, z, h] of [[24, 79, 0], [28.2, 79, 0], [32.4, 79, 0], [44, 79, 0], [48.2, 79, 0], [52.4, 79, 0], [24, 84.5, PI], [28.2, 84.5, PI], [48.2, 84.5, PI], [52.4, 84.5, PI]]) put('stall', x, z, h, { room: 1.6 });
  put('kiosk', 55, 98, -PI / 2, { room: 2 });
  for (const [x, z] of [[50, 104], [53.5, 106], [50, 109], [54, 111], [47.5, 113]]) put('parasol', x, z, r() * 6);
  for (const a of [0.4, 1.17, 1.97, 2.74, 3.54, 4.31, 5.11, 5.88]) put('bench', cx + Math.sin(a) * 9, cz + Math.cos(a) * 9, a + PI);
  for (const [x, z] of [[23.5, 94], [51.5, 92], [37.5, 116], [37.5, 88]]) put('lampProm', x, z, 0);
  for (const [x, z] of [[22, 106], [22, 91], [31, 118], [44, 118]]) put('planter', x, z, 0);
  put('statue', 26, 117, PI, { room: 1.5 });
}
// ---- Promenade ----
{
  const r = rng(55);
  for (let x = -140; x < 200; x += 12) put('palm', x, 153, r() * 6, { s: r.range(1.0, 1.3), grate: true });
  for (let x = -134; x < 200; x += 24) put('lampProm', x, 167.6, PI);
  for (let x = -128; x < 200; x += 12) if (Math.abs(((x + 134) % 24)) > 3) put('bench', x, 167.9, PI * 0);
  for (let x = -122; x < 195; x += 36) put('bin', x + 3, 152.6);
  for (const x of [-96, -20, 62, 128]) { put('kiosk', x, 164.8, PI, { room: 2.5 }); for (let k = 0; k < 4; k++) put('parasol', x + 4 + (k % 2) * 3, 163 + (k >> 1) * 2.6, k); }
  for (let x = -60; x < 190; x += 62) put('planter', x + 6, 156.2, 0);
}
// ---- Headland (Safir FM), docks, beach ----
{
  const r = rng(515);
  // station forecourt
  for (const z of [118, 124]) put('palm', -174, z, r() * 6, { s: r.range(1, 1.2), grate: true }); for (const [x, z] of [[-174.6, 104.7], [-174.6, 81.3]]) put('aboard', x + 4.2, z + 2, PI / 2);
  for (const [x, z] of [[-214, 78], [-222, 92], [-224, 126], [-196, 70], [-184, 66], [-208, 64], [-226, 70]]) put('umbrellaPine', x, z, r() * 6, { s: r.range(.85, 1.15), room: 2 });
  for (const [x, z] of [[-186, 110], [-192, 113], [-200, 109], [-216, 100], [-190, 73], [-206, 72], [-222, 108], [-180, 72]]) put('bush', x, z, 0, { s: r.range(.8, 1.2), room: 1 });
  put('dishBig', -190, 122, 1.2, { room: 2 }); put('dishBig', -198, 125, 1.2, { room: 2 }); put('bench', -177.4, 100.6, PI / 2); put('bench', -177.4, 85.4, PI / 2); put('newsrack', -174.6, 101.6, PI / 2);
  for (let x = -222; x < -166; x += 14) { put('palm', x, 153, r() * 6, { s: r.range(1, 1.25), grate: true }); put('bench', x + 7, 167.8, 0); put('lampProm', x + 3, 167.6, PI); }
  for (const x of [-214, -200, -186]) put('planter', x, 137, 0);
  // yard: cover of every height. rows of barriers, crates, drums
  for (const [x, z, h] of [[246, 88, 0], [249.4, 88.2, .1], [259, 101.4, 1.57], [296, 101.6, 1.4], [270, 131, 0], [246, 133.6, .2], [298, 137, 1.57], [256, 151, 0], [284, 152, .15], [238, 128, 1.57], [240, 76.6, 1.57], [252, 71, 1.4]]) put('concrete', x, z, h, { room: 1.6 });
  for (const [x, z, h] of [[243, 103, 1.57], [262, 103.6, 0], [289, 118, 1.57], [268, 137, 1.2], [300, 151.6, 0], [232, 118, 1.57]]) put('sacks', x, z, h, { room: 1.4 });
  for (const [x, z] of [[230, 84], [231.4, 84.2], [230.6, 85.6], [264, 115.4], [277, 116.6], [278.4, 117], [299.6, 116.4], [246, 148.6], [262.4, 139.4], [286, 137], [313, 112], [313.6, 113.4], [240, 60], [241.4, 60.4], [246, 57], [316, 90], [314.6, 90.4]]) put('bigcrate', x, z, r.range(-.2, .2), { room: 1 });
  for (const [x, z] of [[228, 92], [228.8, 92.4], [228.4, 101], [243.8, 114.4], [279.6, 106], [280.4, 106.6], [297, 128], [297.8, 127.4], [266, 151], [266.8, 151.6], [312, 150], [312.8, 150.6], [312, 151.4], [228, 150], [228.8, 150.6], [262, 88], [262.8, 88.6], [228.4, 64], [229.2, 64.4]]) put('drum', x, z, r() * 6, { room: .5 });
  for (const [x, z] of [[258, 88.6], [250, 101.4], [270, 104.4], [301, 105], [246, 126.6], [279, 127.6], [232, 135], [298, 157], [250, 157], [314, 128], [236, 88]]) put('pallets', x, z, r.range(-.4, .4), { room: 1 });
  put('forklift', 291, 89, 1.3, { room: 2 }); put('forklift', 259.6, 126, -2.2, { room: 2 }); put('truck', 250, 62, PI / 2, { room: 5 }); put('spool', 306, 157, 0); put('spool', 308, 158.4, 0); put('spool', 232, 157, 0);
  for (let x = 232; x < 318; x += 12) put('mooring', x, 170.6, 0); for (const [x, z] of [[232, 82], [252, 114.6], [298, 90], [244, 152], [292, 152.6], [314, 134], [258, 52.6], [240, 122.4]]) put('lamp', x, z, r.pick([0, PI, PI / 2]), { room: 1 });
  // inside the warehouse
  for (const [x, z] of [[305.4, 60], [305.6, 61.4], [303.8, 58], [290, 64.4], [291.4, 64.6], [276, 73.4], [277.4, 73.8], [276.8, 72], [300.6, 76], [309, 71], [309.4, 72.4], [288, 78.4], [270, 66], [271.4, 66]]) put('bigcrate', x, z, r.range(-.15, .15), { room: .8, in: 1 });
  for (const [x, z] of [[298.6, 57.4], [299.4, 57.8], [283, 72], [283.8, 72.5], [310, 78.6], [268, 80]]) put('drum', x, z, 0, { room: .5, in: 1 }); for (const [x, z] of [[294, 72.6], [268.6, 58], [306, 80]]) put('pallets', x, z, .1, { room: .8, in: 1 }); put('sacks', 303, 70.6, 1.57, { in: 1 }); put('sacks', 289.6, 72.8, 0, { in: 1 }); put('concrete', 280, 70, 1.57, { in: 1 });
  // ---- beach: rows of parasols and loungers that part for the ramps, clubs in three colours ----
  const near = (x, z, m) => RAMPS.some((q) => Math.abs(x - q.x) < q.hw + m) || (Math.abs(x - PIER.x) < 5 + m * .4) || Math.hypot(x - LIFEGUARD.x, z - LIFEGUARD.z) < 6 || BEACHED.some((b) => Math.hypot(b[0] - x, b[1] - z) < 5);
  for (const [x0, x1, c] of [[-136, -112, 0], [-88, -72, 1], [-28, 4, 2], [12, 26, 0], [50, 80, 1], [130, 164, 2]]) for (const z of [201.5, 206]) for (let x = x0; x <= x1; x += 4.6) { if (near(x, z, 2) || r.chance(.12)) continue; const a = PI + r.range(-.1, .1) + PI; put('parasolBeach', x, z, r() * 6, { col: c, room: .6 }); if (r.chance(.9)) put('lounger', x - .85, z + .3, a, { room: .5, col: c }); if (r.chance(.75)) put('lounger', x + .85, z + .3, a, { room: .5, col: c }); }
  for (const x of [-140, -84, 8, 57, 134]) { put('boards', x, 184.6, PI, { room: 1.2 }); put('aboard', x + 2.4, 181.4, r.range(-.3, .3)); }
  for (const [x, z] of [[-20, 214], [70, 213], [-118, 214], [146, 212], [104, 212], [-80, 213]]) put('castle', x, z, r() * 6, { room: 1 });
  for (const [x, z, h] of [[-15, 208.6, .3], [72, 208.8, -.2], [150, 209.4, .1], [-124, 209, -.1]]) put('windbreak', x, z, h, { room: 1.4 });
  for (const x of [-46.5, -37.5, 106, 115]) put('netpost', x, 195, 0, { room: .6 });
  for (const [x, z, h] of [[-128, 183.6, 0], [-125.9, 183.8, .1], [-104, 186, .1], [-101.9, 185.8, .1], [-22, 182, 0], [-19.9, 182, 0], [-17.8, 182.2, .1], [60, 183.2, 0], [62.1, 183.2, 0], [126, 183.6, 0], [128.1, 183.6, 0], [130.2, 183.8, .1]]) put('fence', x, z, h, { room: .7 });
  for (const x of [-132, -34, 60, 140]) put('kioskBeach', x, 183.4 + 2.6, 0, { room: 3 });
  for (const x of [-126, -76, -14, 18, 76, 122, 170]) put('bin', x, 180.2, 0); for (const x of [-110, 0, 84, 148]) put('bench', x, 175.2, 0);
  for (const [x, z] of [[-146, 198], [-160, 182], [-172, 186], [-100, 203], [100, 199], [172, 184], [176, 188], [-50, 183], [80, 184.5], [18, 184]]) put('palm', x, z, r() * 6, { s: r.range(.9, 1.3), room: 1 });
  for (const x of [-134, -104, -78, -40, -8, 18, 56, 80, 112, 142, 172]) put('lampProm', x, 175.3, 0, { room: 1 });
  // pier furniture
  for (const [x, z, h] of [[31.6, 281, PI / 2], [43.4, 281, -PI / 2], [31.6, 285, PI / 2], [43.4, 285, -PI / 2]]) put('bench', x, z, h); for (let z = 226; z < 272; z += 14) put('lampProm', PIER.x + 2.25, z, PI / 2, { s: .8 }); put('kiosk', 37.5, 279, PI, { room: 2 }); put('crates', 40.8, 275, 0); put('bin', 34.2, 275, 0);
  // cover in the villa garden
  for (const [x, z] of [[131.4, -57.6], [118.6, -86.8], [162.6, -80.4]]) put('pot', x, z, 0, { s: 1.2 });
}
// ---- more life on the old streets: chairs, menus, barrows, racks ----
{
  const r = rng(616), wallside = (v, side, z) => [V[v].x + side * (V[v].w / 2 + V[v].sw - .55), z];
  for (const v of ['herring', 'market', 'villaRd', 'avenue']) for (const side of [-1, 1]) for (let z = -160; z < 130; z += r.range(8, 13)) { if (Object.values(H).some((h) => Math.abs(h.z - z) < h.w / 2 + KERB_R + 6.5) || Math.abs(z - ALLEY.z) < 7 || (v === 'avenue' && Math.abs(z + 28) < 36) || (v === 'villaRd' && side > 0)) continue;
    const k = r.pick(['aboard', 'newsrack', 'chairs', 'aboard', 'postbox', 'barrow', 'crates', 'pot', 'crossSign']); let [x] = wallside(v, side, z); const face = -side * PI / 2;
    if (k === 'postbox' || k === 'crossSign') x = V[v].x + side * (V[v].w / 2 + .5); if (!free(x, z, 1.2)) continue; if (k === 'chairs') { put('table', x, z, r() * 6, { room: .9 }); for (const q of [-1.15, 1.15]) put('chair', x, z + q, q > 0 ? PI : 0, { room: .3 }); } else put(k, x, z, k === 'barrow' ? 0 : face, { room: 1 }); }
  // market barrows at the kerb of the square, cones round road works on South Street
  for (const [x, z, h] of [[21, 89, .3], [54.5, 89.4, -.4], [33.5, 121.6, 1.4], [42.6, 122, 1.8]]) put('barrow', x, z, h); for (const [x, z] of [[-98, 52.6], [-95.6, 53.6], [-93, 54], [-90.4, 53.6], [-88, 52.6]]) put('cone', x, z); put('barrier', -93, 52.5, PI); put('clockpost', 17.4, 98.5, PI / 2); put('clockpost', -150, 155.4, 0);
}
// ---- Garage ----
{
  for (const z of [4, 16]) put('pump', 90.6, z, 0, { room: 1.5 });
  for (const [x, z] of [[95.2, 1.2], [95.2, 29.4], [95.2, 30.3]]) put('tyres', x, z);
  put('post', 85.6, 10, PI / 2, { sign: 'garage' });
}
// ---- Car park ----
for (const [x, z] of [[131.6, 105], [150.6, 90], [150.6, 76], [150.6, 105]]) put('tree', x, z, 0, { s: 0.9, bed: true });
put('lamp', 150.6, 82, PI / 2, { room: 1 }); put('lamp', 150.6, 98, -PI / 2, { room: 1 }); put('dumpster', 131.4, 109, PI / 2);

// ---- Villa grounds ----
{
  const r = rng(66), W = VILLA, hs = W.house;
  // cypress avenue along the drive
  for (let z = -48; z > -90; z -= 6.5) for (const s of [-1, 1]) put('cypress', W.southGate.x + s * 7.6, z, 0, { s: r.range(0.85, 1.1), room: 1 });
  for (let a = 0; a < 6; a++) put('cypress', W.x0 + 6 + a * 7, -199, 0, { s: r.range(0.9, 1.2) });
  for (const [x, z] of [[124, -156], [170, -156], [124, -140], [170, -146]]) put('olive', x, z, r() * 6, { s: 1.1 });
  // hedges, a formal parterre either side of the court
  for (const s of [-1, 1]) for (let k = 0; k < 5; k++) { put('hedge', W.fountain.x + s * (17.5) , -97 - k * 2, PI / 2, { room: 0.9 }); }
  for (const s of [-1, 1]) for (let k = 0; k < 4; k++) put('hedge', hs.x + s * (8.5 + k * 2), -127.6, 0, { room: 0.9 });
  for (let k = 0; k < 11; k++) put('hedge', W.pool.x + 11.5, W.pool.z - 10 + k * 2, PI / 2, { room: 0.9 });
  for (const [x, z] of [[174.6, -134], [174.6, -130], [174.6, -124], [189.6, -132], [189.6, -128], [189.6, -121]]) put('lounger', x, z, x < 180 ? PI / 2 : -PI / 2);
  put('umbrellaBig', 174.4, -127); put('umbrellaBig', 189.8, -125);
  for (const [x, z] of [[139, -130.4], [153, -130.4], [132, -112], [148, -112]]) put('pot', x, z, 0, { s: 1.3 });
  const okLawn = (x, z, m) => { // off drive, court, house and pool
    if (Math.abs(x - W.southGate.x) < 6 + m && z > -100) return false;
    if (Math.hypot(x - W.fountain.x, z - W.fountain.z) < 15 + m) return false;
    if (Math.abs(z - W.westGate.z) < 5 + m && x < W.fountain.x) return false;
    if (Math.abs(x - hs.x) < 17 + m && Math.abs(z - hs.z) < 15 + m) return false;
    if (Math.abs(x - W.pool.x) < 12 + m && Math.abs(z - W.pool.z) < 14 + m) return false;
    return x > W.x0 + 2 + m && x < W.x1 - 4 - m && z > W.z0 + 2 + m && z < W.z1 - 2 - m;
  };
  let n = 0; for (let i = 0; i < 900 && n < 30; i++) { const x = r.range(86, 202), z = r.range(-202, -44); if (!okLawn(x, z, 1.5) || !free(x, z, 6.5)) continue; put(r.pick(['umbrellaPine', 'umbrellaPine', 'tree', 'olive', 'palm']), x, z, r() * 6, { s: r.range(0.9, 1.35), room: 1.2 }); n++; }
  n = 0; for (let i = 0; i < 900 && n < 34; i++) { const x = r.range(86, 202), z = r.range(-202, -44); if (!okLawn(x, z, 1) || !free(x, z, 3.2)) continue; put('bush', x, z, r() * 6, { s: r.range(0.8, 1.35), room: 1 }); n++; }
}

// Drop anything that landed on a building, in a ramp lane or across a footpath
const inLot = (x, z, m) => lots.some((l) => x > l.x0 - m && x < l.x1 + m && z > l.z0 - m && z < l.z1 + m);
const lane = (x, z) => z > 148.5 && z < 183 && (RAMPS.some((q) => Math.abs(x - q.x) < q.hw + .5) || Math.abs(x - 197) < 2.2 || RAIL.columns().some((c) => Math.abs(c - x) < 1.5 && Math.abs(z - RAIL.z) < 1.5) || (Math.abs(x - RAIL.station.lift) < 2.4 && Math.abs(z - RAIL.z) < 2.4) || (z > 166 && STAIRS.some((q) => Math.abs(x - q.x) < q.hw + .5)));
const paths = sidewalks.edges.map(([a, b]) => [sidewalks.nodes[a], sidewalks.nodes[b]]);
const pathGap = (x, z) => { let d = 1e9; for (const [p, q] of paths) { const ux = q.x - p.x, uz = q.z - p.z, t = Math.max(0, Math.min(1, ((x - p.x) * ux + (z - p.z) * uz) / (ux * ux + uz * uz || 1))); d = Math.min(d, Math.hypot(p.x + ux * t - x, p.z + uz * t - z)); } return d; };
export const gone = [];
for (let i = props.length - 1; i >= 0; i--) {
  const p = props[i], c = C[p.kind]; if (!c || p.kind === 'laundry') continue;
  const reach = c.c ? c.c * (p.s || 1) : c.b ? Math.min(...c.b) : 0, blocks = p.kind !== 'fountain' && reach && pathGap(p.x, p.z) < reach + (c.soft ? .12 : .31);
  if (doorways.some((d) => Math.hypot(d[0] - p.x, d[1] - p.z) < d[2]) || inLot(p.x, p.z, 0.1) || lane(p.x, p.z) || blocks) { if (blocks) gone.push(p.kind); props.splice(i, 1); }
}
const TINTS = { parasolBeach: ['#e8744a', '#2f86a0', '#e0a83c'], drum: ['#2f6f86', '#b5402f', '#c9962f'] };
export const debris = (p) => (TINTS[p.kind] || [])[p.col ?? p.seed % 3] || DEBRIS[p.kind] || '#9a8f7c';

// ---- colliders ----
export function buildColliders() {
  const out = [], box = (x0, x1, z0, z1, h, o = {}) => out.push({ type: 'box', x: (x0 + x1) / 2, z: (z0 + z1) / 2, hx: (x1 - x0) / 2, hz: (z1 - z0) / 2, rot: 0, h, ...o });
  for (const l of lots) if (!l.room) box(l.x0, l.x1, l.z0, l.z1, 4 + l.floors * 3.2);
  roomColliders((c) => out.push(c));
  const W = VILLA, g = W.southGate, w = W.westGate, t = 0.25;
  // villa boundary wall with two gates
  box(W.x0 + W.cut, g.x - g.w / 2, W.z1 - t * 2, W.z1, 3); out.push({ type: 'box', x: W.x0 + W.cut / 2 + .18, z: W.z1 - W.cut / 2 - .18, hx: W.cut * .71, hz: t, rot: -PI / 4, h: 3 }); box(g.x + g.w / 2, W.x1, W.z1 - t * 2, W.z1, 3);
  box(W.x0, W.x0 + t * 2, W.z0, w.z - w.w / 2, 3); box(W.x0, W.x0 + t * 2, w.z + w.w / 2, W.z1 - W.cut, 3);
  box(W.x1 - t * 2, W.x1, W.z0, W.z1, 3); box(W.x0, W.x1, W.z0, W.z0 + t * 2, 3);
  const s = W.house; // main block, side wing, front terrace
  box(s.x + 12, s.x + 19, s.z - 6, s.z + 5, 5);
  const p = W.pool; box(p.x - p.hx, p.x + p.hx, p.z - p.hz, p.z + p.hz, 0.4, { id: 'pool' });
  out.push({ type: 'circle', x: W.fountain.x, z: W.fountain.z, r: W.fountain.r, h: 1 });
  placeColliders(box, (x, z, r, h, o = {}) => out.push({ type: 'circle', x, z, r, h, ...o }));
  // roundabout island
  out.push({ type: 'circle', x: ROUNDABOUT.x, z: ROUNDABOUT.z, r: ROUNDABOUT.island - 1.6, h: 6 });
  // car park low walls (entry on the east side)
  box(130, 170.75, 69.25, 69.75, 0.9); box(170.25, 170.75, 69.75, 81, 0.9); box(170.25, 170.75, 92, 111.75, 0.9);
  for (const q of props) {
    if (q.kind === 'fountain') { out.push({ type: 'circle', x: q.x, z: q.z, r: q.r, h: 1 }); continue; }
    const c = C[q.kind]; if (!c || (!c.c && !c.b)) continue;
    const e = { h: c.h * (q.kind === 'stall' || q.kind === 'pot' ? q.s : 1) + groundHeight(q.x, q.z), id: q.id }; if (c.soft) e.soft = true; if (THIN.has(q.kind)) e.shot = false;
    if (c.c) out.push({ type: 'circle', x: q.x, z: q.z, r: c.c * (c.soft && q.kind !== 'bush' ? 1 : q.s), ...e });
    else out.push({ type: 'box', x: q.x, z: q.z, hx: c.b[0], hz: c.b[1], rot: q.rot, ...e });
  }
  return out;
}
export function buildLamps() {
  const out = [];
  for (const p of props) {
    if (p.kind === 'lamp') out.push({ x: p.x + Math.sin(p.rot) * 1.9, y: 7.1, z: p.z + Math.cos(p.rot) * 1.9 });
    else if (p.kind === 'lampOld') { const d = 2.0; out.push({ x: p.x - Math.sin(p.rot) * 0.9, y: 4.0, z: p.z - Math.cos(p.rot) * 0.9 }); }
    else if (p.kind === 'lampProm') out.push({ x: p.x, y: 4.4, z: p.z });
  }
  { const W = VILLA, s = W.house, y = 2.6; // villa lanterns: portico, gates, facade ends
    for (const x of [-4.5, 4.5, -10, 10]) out.push({ x: s.x + x, y, z: s.z + (Math.abs(x) < 5 ? 12.6 : 9) });
    for (const q of [-1, 1]) out.push({ x: W.southGate.x + q * (W.southGate.w / 2 + .45), y: 3, z: W.z1 + .8 }, { x: W.x0 - .8, y: 3, z: W.westGate.z + q * (W.westGate.w / 2 + .45) });
    out.push({ x: s.x - 13, y, z: s.z }, { x: W.pool.x - 7, y: 1.2, z: W.pool.z + 6 }, { x: W.fountain.x, y: 2, z: W.fountain.z }); }
  return out;
}
export { C as COLLIDER };
