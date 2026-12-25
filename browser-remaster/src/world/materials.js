// Surface library: one texture-array material covers almost every opaque surface, plus glass with
// ray-traced fake interiors, atlas signs/decals, foliage and water. All share the uniforms in `U`.
import * as THREE from 'three';
import { WATER, coastHeight } from './coast.js';

// name: [file, metres per tile]
const DEF = { asphalt: 5, asphalt_worn: 7, paving: 3.2, setts: 2.4, herringbone: 4.2, concrete: 4, plaster: 4, plaster_old: 5, ashlar: 3.4, rubble: 3, planks: 1.6, planks_blue: 1.5, timber: 1.2, roof: 2.6, brick: 2, shutter: 1.1, metal: 2.4, grass: 3, dirt_grass: 4.5, gravel: 2, travertine: 3, fabric: 1.2, palm_bark: 1, bark: 1.2, zellige: 1.2, plain: 2, hedge: 1.5, sand: 3.6 };
export const LAYER = {}, TILE = Object.values(DEF);
Object.keys(DEF).forEach((k, i) => { LAYER[k] = i; });
const NAMES = Object.keys(DEF), BASE = new URL('../../assets/world/', import.meta.url);
export const U = { uNight: { value: 0 }, uWet: { value: 0 }, uTime: { value: 0 }, uAlb: { value: null }, uDat: { value: null }, uGlow: { value: null }, uAtlas: { value: null }, uBed: { value: null } };
export const SEA_Y = WATER + .08; // drawn a little high; the shader retreats and advances the edge
const BED = { x0: -260, z0: 166, w: 600, d: 180 };
function bakeSeabed() { // water depth over the bay, for colour, transparency and surf
  const W = 480, D = 288, a = new Uint16Array(W * D); for (let j = 0; j < D; j++) for (let i = 0; i < W; i++) a[j * W + i] = THREE.DataUtils.toHalfFloat(Math.max(-2, SEA_Y - coastHeight(BED.x0 + (i + .5) / W * BED.w, BED.z0 + (j + .5) / D * BED.d, false)));
  const t = new THREE.DataTexture(a, W, D, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; U.uBed.value = t;
}
const GLOW = { x0: -236, z0: -212, s: 560 }; // square covered by the street-light map
export { GLOW };

async function bitmap(file) { const r = await fetch(new URL(file, BASE)); if (!r.ok) throw new Error('world texture missing: ' + file); return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); }

export async function loadMaterials({ quality, maxAnisotropy, lamps }) {
  const S = quality === 'low' ? 512 : 1024, n = NAMES.length, alb = new Uint8Array(S * S * 4 * n), dat = new Uint8Array(S * S * 4 * n);
  const cv = new OffscreenCanvas(S * 2, S * 2), g = cv.getContext('2d', { willReadFrequently: true });
  let next = 0;
  const work = async () => { while (next < n) { const i = next++; const [c, d] = await Promise.all([bitmap(NAMES[i] + '_c.webp'), bitmap(NAMES[i] + '_d.webp')]);
    g.drawImage(c, 0, 0, S, S); alb.set(g.getImageData(0, 0, S, S).data, i * S * S * 4);
    g.drawImage(d, 0, 0, S * 2, S * 2); const p = new Uint32Array(g.getImageData(0, 0, S * 2, S * 2).data.buffer), o = new Uint32Array(dat.buffer, i * S * S * 4, S * S), W = S * 2, h = S * W;
    for (let y = 0, k = 0; y < S; y++) for (let x = 0, r = y * W; x < S; x++, k++, r++) o[k] = (p[r] & 255) | ((p[r + S] & 255) << 8) | ((p[r + h] & 255) << 16) | ((p[r + h + S] & 255) << 24);
    c.close(); d.close(); } };
  await Promise.all([work(), work(), work(), work()]);
  const arr = (data, srgb) => { const t = new THREE.DataArrayTexture(data, S, S, n); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = Math.min(maxAnisotropy || 1, quality === 'low' ? 2 : 8); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; return t; };
  U.uAlb.value = arr(alb, true); U.uDat.value = arr(dat, false);
  const tex = async (f) => { const t = new THREE.Texture(await bitmap(f)); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; };
  const [atlas, leaf, ads] = await Promise.all([tex('atlas.webp'), tex('leaf.webp'), tex('ads.webp')]); bakeSeabed(); U.uAtlas.value = atlas;
  { // street-light pools baked from the lamp list
    const G = 768, a = new Uint8Array(G * G), px = GLOW.s / G;
    for (const l of lamps) { const R = 15, cx = (l.x - GLOW.x0) / px, cz = (l.z - GLOW.z0) / px, k = R / px; for (let z = Math.max(0, cz - k | 0); z < Math.min(G, cz + k); z++) for (let x = Math.max(0, cx - k | 0); x < Math.min(G, cx + k); x++) { const d = Math.hypot(x - cx, z - cz) / k; if (d < 1) { const v = (1 - d * d) ** 2 / (1 + d * d * 5); a[z * G + x] = Math.min(255, a[z * G + x] + v * 210); } } }
    const t = new THREE.DataTexture(a, G, G, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; U.uGlow.value = t;
  }
  return makeMaterials(atlas, leaf, ads);
}

const VHEAD = `attribute vec4 aC; attribute vec4 aL; varying vec2 vT; varying vec4 vC; flat varying vec4 vL; varying vec3 vW; varying vec3 vWN;\n`;
const VMAIN = `vT=uv; vC=aC; vL=floor(aL*255.+.5); vW=(modelMatrix*vec4(transformed,1.)).xyz; vWN=normalize(mat3(modelMatrix)*normal);`;
const FHEAD = `precision highp sampler2DArray;
uniform sampler2DArray uAlb,uDat; uniform sampler2D uGlow; uniform float uNight,uWet,uTime;
varying vec2 vT; varying vec4 vC; flat varying vec4 vL; varying vec3 vW; varying vec3 vWN;
float h11(float p){return fract(sin(p*127.1)*43758.5453);} float h21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
vec3 streetGlow(){ vec2 g=(vW.xz-vec2(${GLOW.x0}.,${GLOW.z0}.))/${GLOW.s}.; float v=texture2D(uGlow,g).r; return vec3(1.,.62,.30)*mix(v,v*v,.6)*2.1*uNight*(1.-smoothstep(2.5,9.5,vW.y)); }
mat3 frameOf(vec3 e,vec3 N,vec2 t){ vec3 q0=dFdx(e),q1=dFdy(e); vec2 s0=dFdx(t),s1=dFdy(t); vec3 a=cross(q1,N),b=cross(N,q0); vec3 T=a*s0.x+b*s1.x,B=a*s0.y+b*s1.y; float d=max(dot(T,T),dot(B,B)); float k=d==0.?0.:inversesqrt(d); return mat3(T*k,B*k,N); }\n`;
function patch(m, frag, vert = {}, key = '') {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = VHEAD + (vert.head || '') + s.vertexShader.replace('#include <project_vertex>', (vert.pre || '') + '\n#include <project_vertex>\n' + VMAIN);
    let f = FHEAD + (frag.head || '') + s.fragmentShader; for (const [k, v] of Object.entries(frag)) if (k !== 'head') f = f.replace(k[0] === '#' ? `#include <${k.slice(1)}>` : k, v); s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'ps' + key; return m;
}

function makeMaterials(atlas, leaf, ads) {
  const M = {};
  const std = (o) => new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, ...o });
  // aL = [layer, kind, seed, -]; kind 1: flat ground (cracks blend + puddles), 2: metal
  M.solid = patch(std({}), {
    '#map_fragment': `
      float L=vL.x; vec2 uvT=vT; vec4 dt=texture(uDat,vec3(uvT,L)); vec3 al=texture(uAlb,vec3(uvT,L)).rgb;
      vec2 mp=vW.xz+vW.y*vec2(.31,.73); float m1=texture(uDat,vec3(mp*.0137,5.)).a, m2=texture(uDat,vec3(mp.yx*.0531+.37,5.)).a, macro=m1*.6+m2*.4;
      float puddle=0.;
      if(vL.y==1.){
        if(L==0.){ float k=smoothstep(.50,.60,macro+(dt.a-.5)*.12); vec3 w=vec3(vW.xz/7.,1.); al=mix(al,texture(uAlb,w).rgb,k); dt=mix(dt,texture(uDat,w),k); }
        if(L==17.){ vec3 w=vec3(vW.xz/4.5,18.); float k=smoothstep(.60,.74,macro+(dt.a-.5)*.25); al=mix(al,texture(uAlb,w).rgb,k*.9); dt=mix(dt,texture(uDat,w),k); }
        puddle=smoothstep(.62-uWet*.17,.40-uWet*.12,macro+(dt.a-.5)*.10)*uWet*(L==17.?.25:1.);
      }
      al*=(vL.y==3.?1.08:mix(.80,1.16,macro))*vC.rgb; float damp=0.;
      if(L==27.){ damp=smoothstep(-1.86,-2.12,vW.y+.06*sin(uTime*.7+vW.x*.05)+(macro-.5)*.3); al*=1.-damp*vec3(.40,.44,.48); if(vW.y<-2.2) al*=mix(vec3(1.),vec3(.45,.75,.78),smoothstep(-2.2,-4.2,vW.y)); }
      float wetF=(vL.y==3.?0.:1.)*uWet*mix(.45,1.,step(.5,vWN.y))*(vL.y==2.?.3:1.); al*=1.-wetF*.42; al*=1.-puddle*.35;
      diffuseColor.rgb=al;`,
    '#roughnessmap_fragment': `float roughnessFactor=clamp(dt.b,.04,1.); roughnessFactor=mix(roughnessFactor,roughnessFactor*.42,wetF); roughnessFactor=mix(roughnessFactor,.05,puddle); roughnessFactor=mix(roughnessFactor,.24,damp*.9);`,
    '#metalnessmap_fragment': `float metalnessFactor=vL.y==2.?.55*(1.-smoothstep(.55,.75,dt.b)):0.;`,
    '#normal_fragment_maps': `{ vec2 nn=(dt.rg*2.-1.)*(1.-puddle*.94)*1.25; float nz=sqrt(max(.05,1.-dot(nn,nn))); mat3 tb=frameOf(-vViewPosition,normal,uvT); normal=normalize(tb*vec3(nn,nz)); }`,
    '#emissivemap_fragment': `if(vL.y==3.) totalEmissiveRadiance+=al*vec3(1.,.93,.82)*vC.a*mix(1.5,.62,uNight)*(.86+.14*vWN.y); else totalEmissiveRadiance+=al*streetGlow()*(.45+.55*max(vWN.y,0.)+puddle*.5)+(vL.y==4.?al*vec3(1.,.80,.54)*uNight*(.34+.12*vWN.z):vec3(0.));`,
    '#lights_fragment_end': '#include <lights_fragment_end>\n if(vL.y==3.){ reflectedLight.indirectDiffuse*=.16; reflectedLight.indirectSpecular*=.35; }',
  }, {}, 'solid');
  // Glass: aL=[-,kind,seed,litChance], aC=[w/12,h/12,hue,depth/8], uv in metres from the pane's lower left corner.
  // kind 0 dwelling, 1 shop, 2 office, 3 distant facade
  M.glass = patch(std({ envMapIntensity: 1.25 }), {
    head: `
vec3 room(vec3 ro,vec3 rd,vec3 bx,float sd,float kind,out float lit){
  vec3 inv=1./(rd+vec3(1e-5)); vec3 t=max((vec3(0.)-ro)*inv,(bx-ro)*inv); float k=min(t.x,min(t.y,t.z)); vec3 p=ro+rd*k; vec3 q=p/bx; float a=h11(sd),b=h11(sd+7.),c=h11(sd+13.);
  vec3 wall=mix(vec3(.62,.52,.40),vec3(.45,.55,.56),a)*(.6+.4*b); vec3 col;
  if(k==t.z){ col=wall; if(kind==1.){ float sh=fract(q.y*5.); float n=h21(floor(vec2(p.x*7.,q.y*5.))+sd); vec3 g=.35+.55*cos(6.283*(n+vec3(0.,.33,.6)+b)); col=mix(wall*.35,g*.75,step(.16,sh)*step(sh,.16+.62*fract(n*7.3))*step(q.y,.82)*step(.08,fract(p.x*7.))); }
    else { vec2 f=abs(q.xy-vec2(.3+.4*b,.58)); if(f.x<.13&&f.y<.12) col=.25+.4*cos(6.283*(c+vec3(0.,.3,.6))); if(q.y<.34&&abs(q.x-c)<.28) col*=.35; } }
  else if(k==t.y){ col=rd.y>0.?vec3(.78):mix(vec3(.30,.19,.11),vec3(.36,.34,.32),step(.5,c)); if(rd.y>0.){ vec2 l=abs(q.xz-.5); if(kind>=1.?abs(fract(q.x*bx.x/2.4)-.5)<.12&&l.y<.36:length(l*bx.xz)<.22) col=vec3(kind>=1.?mix(1.8,5.,uNight):6.); } }
  else col=wall*.82;
  col*=mix(1.,.5,q.z)*(.65+.35*q.y); lit=1.; return col; }\n`,
    '#map_fragment': `
      vec3 N0=normalize(vWN), Tn=normalize(cross(vec3(0.,1.,0.),N0)); vec3 V=normalize(vW-cameraPosition); vec3 rd=vec3(dot(V,Tn),V.y,-dot(V,N0));
      vec2 sz=vC.xy*12.; vec2 pos=vT; float sd=vL.z*1.37+floor(vW.y/2.9)*3.1, kind=vL.y; vec3 emi=vec3(0.); float gloss=.07; vec3 base=vec3(.012,.016,.018); float metal=0.;
      if(kind<2.5){
        vec2 cell=vec2(0.); vec3 bx=vec3(sz,max(vC.a*8.,1.5)); if(kind==2.){ cell=floor(pos/vec2(4.2,3.4)); bx=vec3(4.2,3.4,6.); pos=mod(pos,vec2(4.2,3.4)); sd+=dot(cell,vec2(7.3,11.9)); }
        float lit; float dist=length(vW-cameraPosition); vec3 c=dist<130.?room(vec3(pos,0.),rd,bx,sd,kind,lit):mix(vec3(.5,.42,.32),vec3(.5,.55,.56),h11(sd))*.6;
        float on=step(1.-vL.w/255.,h11(sd*1.7+3.))*uNight; vec3 warm=mix(vec3(1.,.66,.34),vec3(.72,.86,1.),step(.78,h11(sd+21.))); if(kind==1.) warm=vec3(1.,.80,.56);
        if(kind==0.){ float cu=h11(sd+31.); float wv=.5+.5*sin(vT.x*46.+sin(vT.y*2.)*1.2); float cover=cu>.35?smoothstep(.0,.02,abs(vT.x/sz.x-.5)-(.5-.30*cu)):0.; cover=max(cover,step(vT.y/sz.y,1.)*step(1.-h11(sd+41.)*.45*step(.55,cu),vT.y/sz.y)); vec3 cc=mix(vec3(.80,.74,.62),vec3(.55,.36,.27),step(.6,vC.z))*(.55+.45*wv); c=mix(c,cc*.75,cover*.93); }
        c=min(c,vec3(1.5)); emi=c*(mix(.13,.025,uNight)*(kind==1.?1.8:1.)+on*warm*(kind==1.?.95:kind==2.?.5:.62)); if(kind==2.){ base=vec3(.02,.035,.042); gloss=.05; }
      } else if(kind==4.){ // tower skin: storeys 3.6 m, bays 1.5 m, style in aL.x
        float st=vL.x; vec2 g=vT/vec2(1.5,3.6), id=floor(g), f=fract(g), fw=fwidth(g); float far=clamp(max(fw.x*1.6,fw.y*1.3)-.25,0.,1.);
        float bar=1.-smoothstep(.04,.04+fw.x*1.2+.01,min(f.x,1.-f.x)), sp=1.-smoothstep(.20,.20+fw.y+.01,f.y); vec3 frame=vec3(.10,.12,.13);
        if(st==1.){ frame=vec3(.62,.62,.60); sp=1.-smoothstep(.34,.34+fw.y+.01,f.y); bar*=.35; }
        else if(st==2.){ float q=fract(g.x*.5); bar=1.-smoothstep(.09,.09+fw.x+.01,min(q,1.-q)); frame=vec3(.50,.51,.50); sp*=.55; }
        else if(st==3.){ vec2 e=vec2(vT.x/9.,vT.y/14.4); float a=abs(fract(e.x+e.y)-.5),c=abs(fract(e.x-e.y)-.5),w=fwidth(e.x+e.y); bar=max(bar*.3,1.-smoothstep(.025,.03+w*1.5,min(.5-a,.5-c))); frame=vec3(.62,.63,.62); sp*=.4; }
        float m=max(bar,sp)*(1.-far*.65); vec3 gl=vC.rgb*mix(.42,.62,h21(floor(id/vec2(4.,1.))+sd)*.35+.35); base=mix(gl,frame,m); gloss=mix(.10,.55,m); metal=mix(.88,0.,m);
        float gr=h21(floor(id/vec2(3.,1.))+sd*1.7), on=step(1.-vL.w/255.,gr); vec3 warm=mix(vec3(1.,.72,.42),vec3(.74,.88,1.),step(.6,h11(gr*91.))); emi=on*(1.-m)*warm*uNight*(.35+.5*h11(gr*37.))*mix(1.,.8,far);
        if(st==5.){ vec2 px=vT/vec2(6.,7.2); vec2 pi=floor(px); float w1=.5+.5*sin(pi.x*.55+uTime*.5+sin(pi.y*.35-uTime*.35)*1.8), w2=.5+.5*sin(pi.y*.42-uTime*.7+pi.x*.2); vec3 c=mix(vec3(.05,.32,.75),vec3(.95,.45,.16),w1)*pow(w2,2.2); vec2 pf=fract(px); emi+=c*uNight*(1.-far*.3)*step(.12,pf.y)*2.2; }
        base*=mix(1.,.5,uNight*(1.-m));
      } else if(kind==6.){ base=vec3(.02); gloss=.5; float bl=smoothstep(0.,.35,vT.y); emi=mix(mix(vec3(.50,.52,.50),vec3(.78,.86,.92),bl),mix(vec3(.10,.07,.05),vec3(.02,.03,.07),bl),uNight);
      } else { // painted-on windows for the hill town behind the map
        vec3 wall=vC.rgb; vec2 g=vT/vec2(2.7,3.1), f=fract(g), id=floor(g); float w=step(.30,f.x)*step(f.x,.68)*step(.28,f.y)*step(f.y,.76)*step(.18,h21(id+sd)); base=mix(wall,vec3(.05,.06,.07),w); gloss=mix(.9,.35,w);
        emi=w*step(1.-.42,h21(id*1.3+sd))*uNight*mix(vec3(1.,.62,.3),vec3(.7,.85,1.),step(.8,h21(id+3.)))*1.1; }
      diffuseColor.rgb=base;`,
    '#roughnessmap_fragment': 'float roughnessFactor=gloss;',
    '#metalnessmap_fragment': 'float metalnessFactor=metal;',
    '#normal_fragment_maps': 'if(kind<2.5){ normal=normalize(normal+.010*vec3(sin(vW.y*2.1+sd),sin(vW.x*1.7+vW.z*1.9+sd),0.)); }',
    '#emissivemap_fragment': 'totalEmissiveRadiance+=emi; if(kind==3.) totalEmissiveRadiance+=base*streetGlow();',
  }, {}, 'glass');
  // Atlas users. aL.y: 0 plain, 1 back-lit sign
  const sgn = { '#emissivemap_fragment': 'totalEmissiveRadiance+=diffuseColor.rgb*(streetGlow()+vC.a*0.+(vL.y==1.?uNight*.95:0.));' };
  M.sign = patch(std({ map: atlas, roughness: 0.55 }), { ...sgn, '#color_fragment': 'diffuseColor.rgb*=vC.rgb; diffuseColor.a=1.;' }, {}, 'sign');
  M.ads = patch(std({ map: ads, roughness: 0.6 }), { ...sgn, '#color_fragment': 'diffuseColor.rgb*=vC.rgb; diffuseColor.a=1.;' }, {}, 'sign');
  M.decal = patch(std({ map: atlas, transparent: true, depthWrite: false, roughness: 0.85, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), { ...sgn, '#color_fragment': 'diffuseColor.rgb*=vC.rgb*(1.-uWet*.3); diffuseColor.a*=vC.a; if(diffuseColor.a<.01) discard;', '#roughnessmap_fragment': 'float roughnessFactor=mix(.85,.3,uWet);' }, {}, 'decal');
  // Lamp heads and bulbs: aC tint, glow at night
  M.lamp = patch(std({ roughness: 0.4 }), { '#map_fragment': 'diffuseColor.rgb=vC.rgb*.9;', '#emissivemap_fragment': 'totalEmissiveRadiance+=vC.rgb*(vL.y==2.?uNight*3.2*(.72+.28*sin(uTime*.9+vW.y*.05+vW.x*.03)):mix(vL.y==1.?.6:.03,vL.y==1.?3.:7.,uNight));' }, {}, 'lamp');
  // Foliage: aL.w = sway weight, aL.z = phase
  const wind = { head: 'uniform float uTime;\n', pre: 'float sw=aL.w; if(sw>0.){ float ph=aL.z*17.+position.x*.31+position.z*.27; transformed.x+=sw*(sin(uTime*1.25+ph)*.20+sin(uTime*4.3+ph*3.1+position.y)*.045); transformed.z+=sw*(cos(uTime*1.05+ph)*.15+sin(uTime*3.7+ph*2.3)*.04); }' };
  M.leaf = patch(std({ map: leaf, alphaTest: 0.42, side: THREE.DoubleSide, roughness: 0.82, envMapIntensity: 0.7 }), {
    '#color_fragment': 'diffuseColor.rgb*=vC.rgb;',
    '#alphatest_fragment': 'diffuseColor.a*=1.+max(0.,length(fwidth(vMapUv*2048.))-1.)*.18; if(diffuseColor.a<alphaTest) discard;',
    'float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;': 'float faceDirection = 1.0;',
    '#normal_fragment_begin': THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'),
    '#emissivemap_fragment': 'totalEmissiveRadiance+=diffuseColor.rgb*streetGlow()*.8;',
    '#lights_fragment_end': `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
      { float th=pow(max(0.,dot(normalize(vViewPosition),-directionalLights[0].direction)),2.)*.55+max(0.,dot(-normal,directionalLights[0].direction))*.30; reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.05,1.1,.45)*directionalLights[0].color*th*.17; }
      #endif`,
  }, wind, 'leaf');
  M.water = patch(std({ color: 0x0c3a42, roughness: 0.08, envMapIntensity: 1.25, transparent: true }), {
    head: `uniform sampler2D uBed;
vec2 gh(vec2 p){ return fract(sin(vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3))))*43758.5)*2.-1.; }
vec3 gn(vec2 p){ vec2 i=floor(p),f=fract(p),u=f*f*f*(f*(f*6.-15.)+10.),du=30.*f*f*(f*(f-2.)+1.); vec2 a=gh(i),b=gh(i+vec2(1,0)),c=gh(i+vec2(0,1)),d=gh(i+vec2(1,1)); float va=dot(a,f),vb=dot(b,f-vec2(1,0)),vc=dot(c,f-vec2(0,1)),vd=dot(d,f-vec2(1,1)); return vec3(va+u.x*(vb-va)+u.y*(vc-va)+u.x*u.y*(va-vb-vc+vd),a+u.x*(b-a)+u.y*(c-a)+u.x*u.y*(a-b-c+d)+du*(u.yx*(va-vb-vc+vd)+vec2(vb,vc)-va)); }\n`,
    '#map_fragment': `vec2 wp=vW.xz; float dst=length(cameraPosition-vW), fade=1./(1.+dst*.010); vec3 w1=gn(wp*.16+uTime*vec2(.10,-.22)),w2=gn(wp*.47+uTime*vec2(-.25,-.38)),w3=gn(wp*1.6+uTime*vec2(.5,-.7)),w4=gn(wp*4.3+uTime*vec2(-.9,.6)); vec2 sl=w1.yz*.10+w2.yz*.11*mix(.45,1.,fade)+(w3.yz*.10+w4.yz*.06)*fade;
      bool sea=vW.y<-1.; float dep=9., foam=0., alp=1.; vec3 deep=vec3(.05,.36,.42);
      if(sea){
        dep=texture2D(uBed,(wp-vec2(${BED.x0}.,${BED.z0}.))/vec2(${BED.w}.,${BED.d}.)).r; dep+=.075*sin(uTime*.7+wp.x*.05+w1.x*2.)-.055+w3.x*.03; if(dep<.004) discard;
        float n=w2.x+w3.x*.7+w4.x*.35; float edge=smoothstep(.20,.0,dep); foam=edge*smoothstep(-.35,.25,n+edge*.55);
        float ph=dep*.95+uTime*.16+w1.x*.35+sin(wp.x*.045)*.25; float roll=fract(ph); foam=max(foam,smoothstep(.80,.97,roll)*(1.-smoothstep(.97,1.,roll))*smoothstep(1.9,.5,dep)*smoothstep(-.45,.35,n)*.95); foam=max(foam,smoothstep(.45,.0,roll)*smoothstep(1.5,.2,dep)*smoothstep(.18,.5,n)*.55);
        foam=max(foam,smoothstep(.52,.66,w1.x+w2.x*.5)*.35*fade*smoothstep(2.,5.,dep)); sl*=mix(.45,1.,smoothstep(.2,3.,dep));
        deep=mix(vec3(.10,.40,.37),vec3(.022,.20,.215),smoothstep(.3,2.6,dep)); deep=mix(deep,vec3(.008,.062,.085),smoothstep(2.2,8.5,dep+smoothstep(60.,200.,wp.y-200.)*4.)); alp=max(1.-exp(-dep*1.05)*.98,foam); if(dep>3.8) alp=1.;
      } else sl*=.45;
      diffuseColor=vec4(mix(deep,vec3(.80,.83,.80),foam),alp);`,
    '#roughnessmap_fragment': 'float roughnessFactor=mix(.05+.16*(1.-fade),.8,foam);',
    '#normal_fragment_maps': 'normal=normalize((viewMatrix*vec4(-sl.x,1.,-sl.y,0.)).xyz);',
    '#emissivemap_fragment': 'totalEmissiveRadiance+=streetGlow()*.1+deep*.10*(1.-uNight)*(1.+w1.x);',
  }, {}, 'water');
  return M;
}
