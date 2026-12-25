// Particles, skid marks, rain and mission markers.
import * as THREE from 'three';
const N = 900;
export function createFX(scene) {
  const geo = new THREE.BufferGeometry(); const pos = new Float32Array(N * 3), col = new Float32Array(N * 4), siz = new Float32Array(N * 2); const P = Array.from({ length: N }, () => ({ life: 0 })); let head = 0;
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('aC', new THREE.BufferAttribute(col, 4).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('aS', new THREE.BufferAttribute(siz, 2).setUsage(THREE.DynamicDrawUsage)); geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
  const U = { uH: { value: 800 }, uL: { value: new THREE.Color(1, 1, 1) } };
  const mk = (add) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms: { ...U, uAdd: { value: add ? 1 : 0 } }, toneMapped: false,
    vertexShader: `attribute vec4 aC;attribute vec2 aS;varying vec4 vC;varying float vR;uniform float uH,uAdd;void main(){vC=aC;vR=abs(aS.y);bool isAdd=aS.y<0.;vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=(isAdd==(uAdd>.5))?min(aS.x*uH*projectionMatrix[1][1]*.5/-p.z,uH*.6):0.;if(gl_PointSize==0.)gl_Position=vec4(9.,9.,9.,1.);}`,
    fragmentShader: `varying vec4 vC;varying float vR;uniform vec3 uL;uniform float uAdd;float h(vec2 p){return fract(sin(dot(p,vec2(12.9,78.2)))*43758.5);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    void main(){vec2 q=gl_PointCoord-.5;float r=length(q)*2.;if(uAdd>.5){gl_FragColor=vec4(vC.rgb*pow(max(1.-r,0.),2.)*vC.a,1.);return;}float c=cos(vR*6.),s=sin(vR*6.);vec2 p=mat2(c,s,-s,c)*q;float a=smoothstep(1.,.15,r+(n(p*5.+vR*30.)-.5)*.75)*(.55+.45*n(p*9.+vR*12.));gl_FragColor=vec4(vC.rgb*uL*(1.1-q.y*.6),vC.a*a);}` });
  for (const add of [false, true]) { const m = new THREE.Points(geo, mk(add)); m.frustumCulled = false; m.renderOrder = 10; scene.add(m); }
  function emit(o) { const p = P[head]; head = (head + 1) % N; Object.assign(p, { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, life: 1, max: 1, s0: 0.3, s1: 1, r: 1, g: 1, b: 1, a: 0.5, drag: 1.5, grav: 0, add: false, rnd: Math.random() }, o); p.max = p.life; return p; }
  const R = (a, b) => a + Math.random() * (b - a);
  // ----- skid ribbon -----
  const K = 1400; const sg = new THREE.BufferGeometry(); const sp = new Float32Array(K * 12), sa = new Float32Array(K * 4); const idx = []; for (let i = 0; i < K; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3);
  sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('aA', new THREE.BufferAttribute(sa, 1)); sg.setIndex(idx); sg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
  const sm = new THREE.Mesh(sg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, side: THREE.DoubleSide, vertexShader: 'attribute float aA;varying float v;void main(){v=aA;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float v;void main(){gl_FragColor=vec4(.012,.011,.01,v*.62);}' })); sm.frustumCulled = false; sm.renderOrder = 2; scene.add(sm); let sh = 0; const last = {};
  function skid(key, x, z, y, a, w = 0.24) {
    const l = last[key]; if (a < 0.08) { last[key] = null; return; } if (!l) { last[key] = { x, z, a: 0 }; return; } const dx = x - l.x, dz = z - l.z, d = Math.hypot(dx, dz); if (d < 0.22) return; if (d > 4) { last[key] = { x, z, a: 0 }; return; }
    const nx = -dz / d * w / 2, nz = dx / d * w / 2, i = sh * 12; const e = l.e || [l.x + nx, l.z + nz, l.x - nx, l.z - nz]; sp.set([e[0], y, e[1], e[2], y, e[3], x + nx, y, z + nz, x - nx, y, z - nz], i); sa.set([l.a, l.a, a, a], sh * 4); sh = (sh + 1) % K; last[key] = { x, z, a, e: [x + nx, z + nz, x - nx, z - nz] }; sg.attributes.position.needsUpdate = true; sg.attributes.aA.needsUpdate = true;
  }
  // ----- rain -----
  const RN = 5000, rp = new Float32Array(RN * 6), re = new Float32Array(RN * 2); for (let i = 0; i < RN; i++) { const x = R(-22, 22), y = R(0, 20), z = R(-22, 22); rp.set([x, y, z, x, y, z], i * 6); re[i * 2 + 1] = 1; }
  const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(rp, 3)); rg.setAttribute('aE', new THREE.BufferAttribute(re, 1)); const rU = { uT: { value: 0 }, uC: { value: new THREE.Vector3() }, uA: { value: 0 }, uCol: { value: new THREE.Color('#9fb4cc') } };
  const rain = new THREE.LineSegments(rg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: rU, vertexShader: `attribute float aE;uniform float uT;uniform vec3 uC;varying float vA;void main(){vec3 p=position;p.y-=uT*17.;p.x-=uT*2.2;p=mod(p-uC+vec3(22.,8.,22.),vec3(44.,20.,44.))-vec3(22.,8.,22.)+uC;p.y+=aE*.62;p.x+=aE*.08;vA=(aE*.6+.1);gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`, fragmentShader: 'uniform float uA;uniform vec3 uCol;varying float vA;void main(){gl_FragColor=vec4(uCol,vA*uA*.42);}' })); rain.frustumCulled = false; rain.visible = false; scene.add(rain);
  // ----- objective marker -----
  const mkU = { uT: { value: 0 }, uCol: { value: new THREE.Color('#ff8a2a') } }; const marker = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 40, 1, true).translate(0, 0.5, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: mkU, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;uniform float uT;uniform vec3 uCol;void main(){float a=pow(1.-u.y,2.2)*(.65+.35*sin(u.y*22.-uT*5.));gl_FragColor=vec4(uCol*a*1.6,1.);}' })); marker.add(ring); marker.visible = false; scene.add(marker);
  return {
    emit, skid, marker, rainU: rU,
    smoke(x, y, z, vx, vz, k = 1, c = 0.75) { emit({ x: x + R(-0.15, 0.15), y, z: z + R(-0.15, 0.15), vx: vx * 0.25 + R(-0.5, 0.5), vy: R(0.4, 1.1), vz: vz * 0.25 + R(-0.5, 0.5), life: R(0.8, 1.7), s0: 0.45, s1: R(2.2, 3.8) * k, r: c, g: c * 0.98, b: c * 0.95, a: 0.2 * k, drag: 1.2 }); },
    dust(x, y, z, n = 10, c = [0.62, 0.52, 0.4]) { for (let i = 0; i < n; i++) emit({ x, y, z, vx: R(-3, 3), vy: R(0.5, 2.4), vz: R(-3, 3), life: R(0.6, 1.4), s0: 0.4, s1: R(1.4, 2.8), r: c[0], g: c[1], b: c[2], a: 0.32, drag: 2.4 }); },
    sparks(x, y, z, n = 14, dx = 0, dz = 0) { for (let i = 0; i < n; i++) emit({ x, y, z, vx: dx + R(-5, 5), vy: R(1, 6), vz: dz + R(-5, 5), life: R(0.2, 0.65), s0: 0.13, s1: 0.03, r: 14, g: 6.5, b: 1.6, a: 1, grav: 12, drag: 0.6, add: true }); },
    leaves(x, y, z, n = 26) { for (let i = 0; i < n; i++) emit({ x: x + R(-1, 1), y: y + R(0, 1), z: z + R(-1, 1), vx: R(-4, 4), vy: R(1, 5), vz: R(-4, 4), life: R(0.8, 1.9), s0: 0.24, s1: 0.18, r: 0.16, g: R(0.24, 0.42), b: 0.08, a: 1, grav: 6, drag: 1.6 }); },
    flame(x, y, z, dx, dz) { emit({ x, y, z, vx: dx + R(-0.6, 0.6), vy: R(-0.1, 0.4), vz: dz + R(-0.6, 0.6), life: R(0.09, 0.2), s0: 0.42, s1: 0.1, r: 2.2, g: 4.6, b: 13, a: 1, drag: 1, add: true }); },
    glow(x, y, z, c, s = 0.6, life = 0.5) { emit({ x, y, z, vx: R(-1, 1), vy: R(0.5, 2.5), vz: R(-1, 1), life, s0: s, s1: 0.05, r: c[0], g: c[1], b: c[2], a: 1, drag: 1, add: true }); },
    clearSkids() { sa.fill(0); sg.attributes.aA.needsUpdate = true; },
    update(dt, cam, time, light, height, rainAmt) {
      U.uH.value = height; U.uL.value.copy(light); let k = 0;
      for (const p of P) { if (p.life > 0) { p.life -= dt; const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy = p.vy * d - p.grav * dt; p.vz *= d; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; if (p.y < 0.03) { p.y = 0.03; p.vy *= -0.3; } const t = 1 - Math.max(p.life, 0) / p.max; pos[k * 3] = p.x; pos[k * 3 + 1] = p.y; pos[k * 3 + 2] = p.z; const f = p.add ? 1 - t : Math.min(1, t * 8) * (1 - t); col[k * 4] = p.r; col[k * 4 + 1] = p.g; col[k * 4 + 2] = p.b; col[k * 4 + 3] = p.a * f; siz[k * 2] = p.s0 + (p.s1 - p.s0) * Math.sqrt(t); siz[k * 2 + 1] = (p.rnd + 0.01) * (p.add ? -1 : 1); k++; } }
      geo.setDrawRange(0, k); for (const a of ['position', 'aC', 'aS']) geo.attributes[a].needsUpdate = true;
      rain.visible = rainAmt > 0.02; rU.uA.value = rainAmt; rU.uT.value = time % 1000; rU.uC.value.copy(cam.position); mkU.uT.value = time;
    },
  };
}
