// Port Safir. See CONTRACT.md for the interface. Everything is generated at load from a fixed seed
// and merged into one mesh per 70 m chunk and material, so culling is per chunk and draw calls stay low.
import * as THREE from 'three';
import { BOUNDS, roads, sidewalks, spawn, shots } from './world/layout.js';
import { buildColliders, buildLamps, props, debris, COLLIDER } from './world/placement.js';
import { loadMaterials, U, SEA_Y } from './world/materials.js';
import { Geo } from './world/geo.js';
import { drawBuildings } from './world/buildings.js';
import { drawGround } from './world/ground.js';
import { groundHeight, isWater, surface } from './world/heights.js';
import { WATER } from './world/coast.js';
import { drawProps, drawLawn } from './world/props.js';
import { buildTrain } from './world/landmarks.js';
import { drawRooms } from './world/rooms.js';
import { interiors, isInside, npcSpots, rides } from './world/interiors.js';

export async function createWorld({ scene, renderer, quality = 'high', maxAnisotropy = 8 }) {
  const Q = { low: 0.45, high: 0.8, ultra: 1 }[quality] ?? 0.8, group = new THREE.Group(); group.name = 'PortSafir';
  const colliders = buildColliders(), lamps = buildLamps(), mats = await loadMaterials({ quality, maxAnisotropy, lamps });
  const G = new Geo(); drawGround(G); drawBuildings(G); drawRooms(G); drawProps(G, Q); G.detail(1); drawLawn(G, Q, colliders); G.detail(0);
  const list = G.build(mats, group);
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(3200, 1500, 1, 1).rotateX(-Math.PI / 2), mats.water); sea.geometry.setAttribute('aC', new THREE.BufferAttribute(new Float32Array(16).fill(1), 4)); sea.geometry.setAttribute('aL', new THREE.BufferAttribute(new Float32Array(16), 4)); sea.position.set(28, SEA_Y, 171 + 750); sea.receiveShadow = true; sea.renderOrder = 1; sea.name = 'world:sea'; group.add(sea);
  const moveTrain = buildTrain(mats, group, THREE); moveTrain(0);
  scene.add(group);
  const FAR = { low: 45, high: 75, ultra: 95 }[quality] ?? 75, SH = { low: 90, high: 130, ultra: 160 }[quality] ?? 130, cp = new THREE.Vector3();
  const byId = new Map(props.map((p) => [p.id, p]));
  const world = {
    group, bounds: BOUNDS, colliders, roads, sidewalks, spawn, shots, lamps, groundHeight, isWater, surface, waterY: WATER, interiors, isInside, npcSpots, rides,
    materials: mats, uniforms: U, stats: { meshes: list.length, triangles: G.tris },
    breakCollider(id) { // hides the prop and says what broke, where, and in what colour
      const p = byId.get(id); G.hide(id); if (!p) return null; const h = COLLIDER[p.kind]?.h ?? 1;
      return { kind: p.kind, x: p.x, y: groundHeight(p.x, p.z) + Math.min(h, 2) * .5, z: p.z, color: debris(p) };
    },
    setNight(n) { U.uNight.value = n; }, setWetness(w) { U.uWet.value = w; },
    update(dt, camera, time) {
      U.uTime.value = time; moveTrain(time); if (!camera) return; camera.getWorldPosition(cp);
      for (const e of list) { const d = Math.hypot(e.c.x - cp.x, e.c.z - cp.z) - e.r; if (e.mode) e.mesh.visible = d < (e.mat === 'leaf' ? FAR * .55 : FAR); else if (e.mat === 'decal') e.mesh.visible = d < FAR * 1.7; else if (e.mat === 'lamp') e.mesh.visible = d < (U.uNight.value > .05 ? 420 : 130); else if (e.mat === 'sign' || e.mat === 'ads') e.mesh.visible = d < 280; if (e.mat === 'solid' || e.mat === 'leaf') e.mesh.castShadow = d < (e.mode ? 22 : SH); }
    },
  };
  return world;
}
