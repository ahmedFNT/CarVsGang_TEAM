// Weapon table, hitscan shooting, tracers, impact marks.
import * as THREE from 'three';
export const GUNS = {
  fists: { name: 'Fists', melee: true },
  pistol: { name: 'Pistol', dmg: 26, rate: 0.19, mag: 12, spread: 0.012, range: 70, kick: 0.018, anim: 'pistol', give: 48, car: true, snd: 'pistol' },
  smg: { name: 'SMG', dmg: 15, rate: 0.075, mag: 30, spread: 0.03, range: 55, kick: 0.009, auto: true, anim: 'pistol', give: 120, car: true, snd: 'smg' },
  shotgun: { name: 'Shotgun', dmg: 15, pellets: 8, rate: 0.75, mag: 6, spread: 0.055, range: 28, kick: 0.05, anim: 'rifle', give: 24, snd: 'shotgun' },
  rifle: { name: 'Rifle', dmg: 32, rate: 0.115, mag: 30, spread: 0.011, range: 120, kick: 0.013, auto: true, anim: 'rifle', give: 120, snd: 'rifle' },
};
export const ORDER = ['fists', 'pistol', 'smg', 'shotgun', 'rifle'];
export function createBallistics(scene, fx) {
  const N = 40, tr = []; const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 6, 2.4), transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }); const geo = new THREE.BoxGeometry(0.018, 0.018, 1).translate(0, 0, 0.5);
  for (let i = 0; i < N; i++) { const m = new THREE.Mesh(geo, mat); m.visible = false; m.frustumCulled = false; scene.add(m); tr.push({ m, t: 0 }); } let ti = 0;
  const DN = 160, dec = new THREE.InstancedMesh(new THREE.CircleGeometry(0.045, 8), new THREE.MeshBasicMaterial({ color: 0x14110f, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }), DN); dec.frustumCulled = false; dec.count = 0; scene.add(dec); let di = 0; const o = new THREE.Object3D(), v = new THREE.Vector3();
  const flash = new THREE.PointLight('#ffc070', 0, 9, 1.8); scene.add(flash);
  return {
    tracer(a, b) { const t = tr[ti++ % N], d = a.distanceTo(b); t.m.position.copy(a); t.m.lookAt(b); t.d = d; t.s = 0; t.a = a.clone(); t.dir = v.subVectors(b, a).normalize().clone(); t.t = 1; t.m.visible = true; },
    flash(p, dir) { flash.position.copy(p); flash.intensity = 60; fx.emit({ x: p.x + dir.x * 0.08, y: p.y + dir.y * 0.08, z: p.z + dir.z * 0.08, life: 0.05, s0: 0.42, s1: 0.2, r: 16, g: 9, b: 3, a: 1, add: true, drag: 0 }); fx.emit({ x: p.x + dir.x * 0.25, y: p.y, z: p.z + dir.z * 0.25, life: 0.04, s0: 0.26, s1: 0.1, r: 14, g: 8, b: 3, a: 1, add: true, drag: 0 }); fx.smoke(p.x, p.y, p.z, dir.x * 3, dir.z * 3, 0.16, 0.8); },
    mark(p, n) { o.position.copy(p).addScaledVector(n, 0.012); o.lookAt(v.copy(o.position).add(n)); o.updateMatrix(); dec.setMatrixAt(di % DN, o.matrix); di++; dec.count = Math.min(di, DN); dec.instanceMatrix.needsUpdate = true; for (let i = 0; i < 3; i++) fx.emit({ x: p.x, y: p.y, z: p.z, vx: n.x * 2 + Math.random() - 0.5, vy: n.y * 2 + Math.random(), vz: n.z * 2 + Math.random() - 0.5, life: 0.45, s0: 0.1, s1: 0.55, r: 0.66, g: 0.6, b: 0.52, a: 0.4, drag: 3 }); fx.sparks(p.x, p.y, p.z, 3, n.x * 3, n.z * 3); },
    clear() { dec.count = di = 0; },
    update(dt) { flash.intensity *= Math.exp(-38 * dt); for (const t of tr) if (t.m.visible) { t.s += 320 * dt; const len = Math.min(9, t.d - t.s); if (len <= 0.1) { t.m.visible = false; continue; } t.m.position.copy(t.a).addScaledVector(t.dir, t.s); t.m.scale.set(1, 1, len); } },
  };
}
