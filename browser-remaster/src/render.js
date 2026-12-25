// Renderer: physically based lighting, animated sky, volumetric light, ambient occlusion,
// wet-road reflections, bloom, depth of field, motion blur and film grading.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const C = (h) => new THREE.Color(h);
// Time-of-day keyframes: hour, zenith, horizon, sun colour, sun power, environment power, fog, exposure, night amount, cloud tint
const KEYS = [
  [0, '#02040c', '#0a1022', '#7f9cff', 0.55, 0.55, 0.0032, 1.25, 1, '#141a30'],
  [4.8, '#050918', '#1a1f3a', '#7f9cff', 0.4, 0.6, 0.004, 1.25, 1, '#20253f'],
  [5.8, '#1a2a55', '#d98a6a', '#ff8a50', 0.3, 0.8, 0.0062, 1.12, 0.6, '#c98a80'],
  [6.8, '#2d5a9c', '#f5b98a', '#ffb070', 3.2, 0.95, 0.0055, 1.0, 0.05, '#ffd8b8'],
  [9, '#2262b8', '#b4d2ea', '#ffe6c4', 5.0, 1.0, 0.0024, 0.86, 0, '#ffffff'],
  [13, '#1a58b4', '#a9cdea', '#fff3e0', 5.6, 1.0, 0.0018, 0.8, 0, '#ffffff'],
  [16.2, '#2360ac', '#d6d2c0', '#ffdca8', 5.2, 1.0, 0.0026, 0.88, 0, '#fff4e4'],
  [17.6, '#2f5f9e', '#eec796', '#ffc27e', 5.0, 0.95, 0.0042, 0.98, 0.03, '#ffd9ae'],
  [18.6, '#2b3f7a', '#eb9a70', '#ff8a4e', 2.6, 0.85, 0.0056, 1.08, 0.35, '#ff9c78'],
  [19.3, '#141f4c', '#a2506a', '#ff6a48', 0.25, 0.75, 0.005, 1.2, 0.8, '#7a4a72'],
  [20.4, '#050a20', '#1a2146', '#7f9cff', 0.5, 0.6, 0.0036, 1.25, 1, '#1c2342'],
  [24, '#02040c', '#0a1022', '#7f9cff', 0.55, 0.55, 0.0032, 1.25, 1, '#141a30'],
].map((k) => ({ h: k[0], zen: C(k[1]), hor: C(k[2]), sun: C(k[3]), sunI: k[4], env: k[5], fog: k[6], exp: k[7], night: k[8], cloud: C(k[9]) }));

const NOISE = /* glsl */`
float hash12(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float hash13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash12(i),hash12(i+vec2(1,0)),f.x),mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vnoise(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}
`;
const ATMOS = /* glsl */`
uniform vec3 uZen,uHor,uSunCol,uSunDir;uniform float uNight,uCover;
vec3 atmos(vec3 d){
  float y=max(d.y,0.);float mu=dot(d,uSunDir);
  vec3 c=mix(uHor,uZen,1.-exp(-y*4.2));
  c+=uHor*.35*exp(-y*14.);
  float g=pow(max(mu,0.),6.)*exp(-y*2.2);
  c+=uSunCol*(g*.32+pow(max(mu,0.),64.)*.55)*(1.-uNight*.85)*(1.-uCover*.75);
  c=mix(c,vec3(dot(c,vec3(.3,.5,.2)))*vec3(.82,.9,1.),uCover*.7);
  return c;
}`;

const quadVS = /* glsl */`varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`;
const mat = (frag, uniforms, defines = {}) => new THREE.ShaderMaterial({ vertexShader: quadVS, fragmentShader: frag, uniforms, defines, depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false });
const RECON = /* glsl */`
uniform sampler2D tDepth;uniform mat4 uInvProj,uInvView;uniform vec2 uNF;
float rawDepth(vec2 uv){return texture2D(tDepth,uv).x;}
float linZ(float d){float z=d*2.-1.;return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x));}
vec3 viewPos(vec2 uv,float d){vec4 p=uInvProj*vec4(vec3(uv,d)*2.-1.,1.);return p.xyz/p.w;}
`;

export function createRenderer(canvas, opts = {}) {
  const quality = opts.quality || 'high';
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, preserveDrawingBuffer: !!opts.capture });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // the final pass encodes sRGB itself
  renderer.info.autoReset = false;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1, 0.12, 1400);

  // ---------- sun / moon ----------
  const sun = new THREE.DirectionalLight(0xffffff, 4);
  sun.castShadow = true;
  const SM = quality === 'low' ? 1024 : quality === 'high' ? 3072 : 4096;
  sun.shadow.mapSize.set(SM, SM);
  sun.shadow.bias = -0.00025; sun.shadow.normalBias = 0.045; sun.shadow.radius = 1.6;
  let shadowR = 0; setShadowRange(70);
  function setShadowRange(r) {
    if (r === shadowR) return; shadowR = r; const c = sun.shadow.camera;
    c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = 1; c.far = 420; c.updateProjectionMatrix();
  }
  scene.add(sun, sun.target);
  const fill = new THREE.HemisphereLight(0xffffff, 0x8a7a66, 0.25); scene.add(fill);

  // ---------- sky ----------
  const skyU = { uZen: { value: C('#000') }, uHor: { value: C('#000') }, uSunCol: { value: C('#fff') }, uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uNight: { value: 0 }, uCover: { value: 0 }, uCloud: { value: C('#fff') }, uT: { value: 0 }, uMoonDir: { value: new THREE.Vector3(0, 1, 0) }, uFlash: { value: 0 }, uEnv: { value: 0 } };
  const skyMat = new THREE.ShaderMaterial({
    uniforms: skyU, side: THREE.BackSide, depthWrite: false, toneMapped: false, fog: false,
    vertexShader: `varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}`,
    fragmentShader: NOISE + ATMOS + /* glsl */`varying vec3 vD;uniform vec3 uCloud,uMoonDir;uniform float uT,uFlash,uEnv;
    void main(){vec3 d=normalize(vD);vec3 c=atmos(d);
      if(uEnv<.5){
        float mu=dot(d,uSunDir);c+=uSunCol*smoothstep(.99955,.99985,mu)*38.*(1.-uNight)*(1.-uCover);
        float m=dot(d,uMoonDir);float disc=smoothstep(.99985,.9999,m);float cr=.72+.28*fbm(d.xy*160.);c+=vec3(.85,.92,1.)*(disc*cr*3.2+pow(max(m,0.),900.)*.35+pow(max(m,0.),30.)*.025)*uNight*(1.-uCover);
        vec3 q=floor(d*340.);float st=hash13(q);vec3 f=fract(d*340.)-.5;c+=vec3(.9,.95,1.)*step(.9975,st)*smoothstep(.32,.0,length(f))*(.6+.4*sin(uT*3.+st*900.))*uNight*smoothstep(.02,.25,d.y)*(1.-uCover)*1.6;
      }
      if(d.y>.012){vec2 p=d.xz/(d.y+.09);
        float w=uT*.006;float n=fbm(p*.85+vec2(w,w*.4));float n2=fbm(p*2.6-vec2(w*1.7,0.)+n);
        float cov=mix(.56,.22,uCover);float a=smoothstep(cov,cov+.34,n*.72+n2*.34);
        float sh=fbm(p*.85+vec2(w,w*.4)+uSunDir.xz*.16);float lit=clamp(1.-(sh-n)*2.4-a*.25,.25,1.2);
        float rim=pow(max(dot(d,uSunDir),0.),10.);
        vec3 cc=uCloud*mix(.32,.95,lit)*mix(1.,.5,uCover)+uSunCol*rim*(1.-a*.6)*.9*(1.-uNight);cc=mix(cc,uHor,.28);cc+=vec3(.7,.8,1.)*uFlash*n2;
        c=mix(c,cc,a*smoothstep(.012,.2,d.y)*.92);}
      if(d.y<0.&&uEnv>.5)c=mix(uHor*.45,vec3(.16,.14,.12)*(.12+1.0*(1.-uNight)),smoothstep(0.,-.35,d.y));
      gl_FragColor=vec4(max(c,0.),1.);}`,
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), skyMat);
  sky.frustumCulled = false; sky.renderOrder = -1000; scene.add(sky);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene(); const envSky = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 24), skyMat); envScene.add(envSky);
  let envRT = null, envKey = -99, envWait = 0;
  function bakeEnv() { skyU.uEnv.value = 1; const rt = pmrem.fromScene(envScene, 0.02, 0.1, 100); skyU.uEnv.value = 0; scene.environment = rt.texture; envRT?.dispose(); envRT = rt; }

  // ---------- pooled night lights ----------
  const lampPool = Array.from({ length: quality === 'low' ? 3 : 7 }, () => { const l = new THREE.PointLight('#ffc27a', 0, 26, 1.7); scene.add(l); return l; });
  let lamps = [];

  // ---------- targets ----------
  const HF = THREE.HalfFloatType; const mk = (o = {}) => new THREE.WebGLRenderTarget(4, 4, { type: HF, depthBuffer: false, ...o });
  const rtScene = new THREE.WebGLRenderTarget(4, 4, { type: HF, samples: quality === 'low' ? 0 : 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
  const rtAO = mk(), rtAO2 = mk(), rtVol = mk(), rtVol2 = mk(), rtA = mk(), rtB = mk();
  const mips = Array.from({ length: 6 }, () => mk()), ups = Array.from({ length: 6 }, () => mk());
  const fsq = new FullScreenQuad(); const px = new THREE.Vector2();
  const cam = { tDepth: { value: rtScene.depthTexture }, uInvProj: { value: camera.projectionMatrixInverse }, uInvView: { value: camera.matrixWorld }, uNF: { value: new THREE.Vector2(camera.near, camera.far) } };

  const mAO = mat(NOISE + RECON + /* glsl */`varying vec2 vUv;uniform mat4 uProj;uniform vec2 uPx;uniform float uF;
  void main(){float d=rawDepth(vUv);if(d>=.99999){gl_FragColor=vec4(1.,1e4,0.,1.);return;}
    vec3 p=viewPos(vUv,d);
    vec3 r=viewPos(vUv+vec2(uPx.x,0.),rawDepth(vUv+vec2(uPx.x,0.))),l=viewPos(vUv-vec2(uPx.x,0.),rawDepth(vUv-vec2(uPx.x,0.)));
    vec3 u=viewPos(vUv+vec2(0.,uPx.y),rawDepth(vUv+vec2(0.,uPx.y))),b=viewPos(vUv-vec2(0.,uPx.y),rawDepth(vUv-vec2(0.,uPx.y)));
    vec3 dx=abs(r.z-p.z)<abs(p.z-l.z)?r-p:p-l,dy=abs(u.z-p.z)<abs(p.z-b.z)?u-p:p-b;vec3 n=normalize(cross(dx,dy));
    float rad=1.15,occ=0.;float a0=hash12(gl_FragCoord.xy+fract(uF)*61.)*6.283;float scr=clamp(rad*uProj[1][1]*.5/-p.z,.004,.16);
    for(int i=0;i<AO_N;i++){float fi=(float(i)+.5)/float(AO_N);float a=a0+fi*6.283*2.399*float(AO_N)*.38;float rr=scr*fi*fi+uPx.y*1.5;
      vec2 uv=vUv+vec2(cos(a)*uProj[0][0]/uProj[1][1],sin(a))*rr;uv=clamp(uv,uPx*1.5,1.-uPx*1.5);vec3 q=viewPos(uv,rawDepth(uv))-p;float dl=length(q);
      occ+=max(dot(n,q)/(dl+.001)-.09-.0012*-p.z,0.)*smoothstep(rad*1.8,rad*.2,dl);}
    float ao=clamp(1.-occ/float(AO_N)*3.1,0.,1.);gl_FragColor=vec4(ao,-p.z,0.,1.);}`,
  { ...cam, uProj: { value: camera.projectionMatrix }, uPx: { value: new THREE.Vector2() }, uF: { value: 0 } }, { AO_N: quality === 'ultra' ? 20 : quality === 'high' ? 14 : 8 });
  const mBlurAO = mat(/* glsl */`varying vec2 vUv;uniform sampler2D tMap;uniform vec2 uDir;void main(){vec4 c=texture2D(tMap,vUv);float s=c.x,w=1.;for(int i=-3;i<=3;i++){if(i==0)continue;vec4 t=texture2D(tMap,vUv+uDir*float(i));float k=exp(-float(i*i)*.12)*max(0.,1.-abs(t.y-c.y)/(c.y*.035+.05));s+=t.x*k;w+=k;}gl_FragColor=vec4(s/w,c.y,0.,1.);}`, { tMap: { value: null }, uDir: { value: new THREE.Vector2() } });

  const mVol = mat(NOISE + RECON + ATMOS + /* glsl */`varying vec2 vUv;uniform highp sampler2DShadow tShadow;uniform mat4 uSM;uniform vec3 uCam;uniform float uFog,uF,uSunI,uHasSh,uT;
  void main(){float d=rawDepth(vUv);vec3 wp=(uInvView*vec4(viewPos(vUv,min(d,.99999)),1.)).xyz;vec3 v=wp-uCam;float L=length(v);v/=L;if(d>=.99999)L=700.;
    // analytic height fog
    float hf=.035;float k=abs(v.y)>1e-4?(1.-exp(-hf*v.y*L))/(hf*v.y):L;float od=uFog*exp(-hf*max(uCam.y,0.))*min(k,900.);float T=exp(-od);
    vec3 fd=normalize(vec3(v.x,max(v.y,.02),v.z));vec3 fc=atmos(fd);
    // shadowed single scattering near the camera
    float mu=dot(v,uSunDir);float g=.72;float ph=.0796*(1.-g*g)/pow(1.+g*g-2.*g*mu,1.5)+.03;
    float M=min(L,110.);float st=M/float(VOL_N);float j=hash12(gl_FragCoord.xy+fract(uF*.618)*97.);float s=0.;
    for(int i=0;i<VOL_N;i++){vec3 q=uCam+v*st*(float(i)+j);vec4 sc=uSM*vec4(q,1.);sc.xyz/=sc.w;float lit=1.;
      if(uHasSh>.5&&all(greaterThan(sc.xyz,vec3(0.)))&&all(lessThan(sc.xyz,vec3(1.))))lit=texture(tShadow,vec3(sc.xy,sc.z-.0008));
      s+=lit*exp(-hf*max(q.y,0.))*(.7+.6*vnoise(q.xz*.09+uT*.12));}
    vec3 ins=uSunCol*uSunI*ph*s*st*uFog*2.1;
    gl_FragColor=vec4(fc*(1.-T)+ins,d>=.99999?mix(1.,T,.35):T);if(d>=.99999)gl_FragColor.rgb=fc*(1.-T)*.35+ins;}`,
  { ...cam, uZen: skyU.uZen, uHor: skyU.uHor, uSunCol: skyU.uSunCol, uSunDir: skyU.uSunDir, uNight: skyU.uNight, uCover: skyU.uCover, tShadow: { value: null }, uSM: { value: sun.shadow.matrix }, uCam: { value: camera.position }, uFog: { value: 0.002 }, uF: { value: 0 }, uSunI: { value: 1 }, uHasSh: { value: 0 }, uT: skyU.uT }, { VOL_N: quality === 'ultra' ? 28 : quality === 'high' ? 18 : 8 });
  const mBlur = mat(/* glsl */`varying vec2 vUv;uniform sampler2D tMap;uniform vec2 uDir;void main(){gl_FragColor=(texture2D(tMap,vUv)*.29+(texture2D(tMap,vUv+uDir*1.4)+texture2D(tMap,vUv-uDir*1.4))*.24+(texture2D(tMap,vUv+uDir*3.3)+texture2D(tMap,vUv-uDir*3.3))*.115);}`, { tMap: { value: null }, uDir: { value: new THREE.Vector2() } });

  const mComb = mat(NOISE + RECON + /* glsl */`varying vec2 vUv;uniform sampler2D tMap,tAO,tVol;uniform mat4 uProj,uView;uniform float uWet,uAO,uF,uSea;uniform vec2 uPx;
  vec3 ssr(vec3 p,vec3 n,float rough,out float hit){vec3 v=normalize(p);vec3 r=normalize(reflect(v,n)+(hash12(gl_FragCoord.xy+fract(uF)*13.)-.5)*rough*vec3(.12,.3,.12));hit=0.;float t=.25,st=.35;vec2 uv;
    for(int i=0;i<SSR_N;i++){vec3 q=p+r*t;if(q.z>-.1)break;vec4 c=uProj*vec4(q,1.);uv=c.xy/c.w*.5+.5;if(uv.x<0.||uv.x>1.||uv.y<0.||uv.y>1.)break;
      float z=linZ(rawDepth(uv));float dz=-q.z-z;if(dz>0.&&dz<st*1.6+.25){float a=t-st,b=t;for(int k=0;k<5;k++){float m=(a+b)*.5;vec3 h=p+r*m;vec4 e=uProj*vec4(h,1.);uv=e.xy/e.w*.5+.5;if(-h.z>linZ(rawDepth(uv)))b=m;else a=m;}
        vec2 e=smoothstep(vec2(0.),vec2(.12),uv)*(1.-smoothstep(vec2(.88),vec2(1.),uv));hit=e.x*e.y;return min(texture2D(tMap,uv).rgb,vec3(12.));}
      t+=st;st*=1.17;}return vec3(0.);}
  void main(){vec3 c=texture2D(tMap,vUv).rgb;float d=rawDepth(vUv);float ao=mix(1.,texture2D(tAO,vUv).x,uAO);
    if(d<.99999){float lum=dot(c,vec3(.3,.6,.1));c*=mix(vec3(ao),vec3(1.),clamp(lum*.16,0.,.6))*mix(vec3(1.),vec3(1.03,1.,.97),1.-ao);
    #if SSR_N>0
      vec3 p=viewPos(vUv,d);vec3 w=(uInvView*vec4(p,1.)).xyz;
      if(w.y<.24&&-p.z<95.&&(uWet>.03||abs(w.y-uSea)<.3)){
        vec3 px1=viewPos(vUv+vec2(uPx.x,0.),rawDepth(vUv+vec2(uPx.x,0.)))-p,py1=viewPos(vUv+vec2(0.,uPx.y),rawDepth(vUv+vec2(0.,uPx.y)))-p;vec3 wn=mat3(uInvView)*normalize(cross(px1,py1));
        if(wn.y>.93){bool sea=abs(w.y-uSea)<.3;float pud=sea?1.:smoothstep(.42,.62,fbm(w.xz*.22)+.12*vnoise(w.xz*1.7))*.75+.25;vec2 rip=(vec2(vnoise(w.xz*(sea?1.3:6.)+uF*.03),vnoise(w.zx*(sea?1.3:6.)-uF*.03))-.5)*(sea?.11:.02);
          vec3 n=normalize(mat3(uView)*vec3(rip.x,1.,rip.y));float f=pow(1.-max(dot(-normalize(p),n),0.),4.);float h;vec3 r=ssr(p,n,sea?.3:mix(.8,.15,pud),h);
          float k=(sea?.75:uWet*pud)*(.06+.94*f)*h*smoothstep(95.,60.,-p.z);c=mix(c,r,clamp(k,0.,.92));}}
    #endif
    }
    vec4 v=texture2D(tVol,vUv);c=c*v.a+v.rgb;gl_FragColor=vec4(min(c,vec3(60.)),1.);}`,
  { ...cam, tMap: { value: null }, tAO: { value: null }, tVol: { value: null }, uProj: { value: camera.projectionMatrix }, uView: { value: camera.matrixWorldInverse }, uWet: { value: 0 }, uSea: { value: -99 }, uAO: { value: 0.85 }, uF: { value: 0 }, uPx: { value: new THREE.Vector2() } }, { SSR_N: quality === 'ultra' ? 34 : quality === 'high' ? 22 : 0 });

  const mDown = mat(/* glsl */`varying vec2 vUv;uniform sampler2D tMap;uniform vec2 uPx;uniform float uFirst;vec3 s(vec2 o){vec3 c=texture2D(tMap,vUv+o*uPx).rgb;if(uFirst>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.85,2.6,l);c/=1.+l*.06;}return c;}
  void main(){vec3 c=s(vec2(0.))*.25+(s(vec2(-1.,-1.))+s(vec2(1.,-1.))+s(vec2(-1.,1.))+s(vec2(1.,1.)))*.125+(s(vec2(-2.,0.))+s(vec2(2.,0.))+s(vec2(0.,-2.))+s(vec2(0.,2.)))*.0625;gl_FragColor=vec4(c,1.);}`, { tMap: { value: null }, uPx: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
  const mUp = mat(/* glsl */`varying vec2 vUv;uniform sampler2D tMap,tAdd;uniform vec2 uPx;uniform float uK;void main(){vec3 c=texture2D(tMap,vUv).rgb*.25;vec4 o=vec4(uPx,-uPx)*1.;c+=(texture2D(tMap,vUv+o.xy).rgb+texture2D(tMap,vUv+o.zw).rgb+texture2D(tMap,vUv+o.xw).rgb+texture2D(tMap,vUv+o.zy).rgb)*.0625;c+=(texture2D(tMap,vUv+vec2(o.x,0.)).rgb+texture2D(tMap,vUv+vec2(o.z,0.)).rgb+texture2D(tMap,vUv+vec2(0.,o.y)).rgb+texture2D(tMap,vUv+vec2(0.,o.w)).rgb)*.125;gl_FragColor=vec4(texture2D(tAdd,vUv).rgb+c*uK,1.);}`, { tMap: { value: null }, tAdd: { value: null }, uPx: { value: new THREE.Vector2() }, uK: { value: 0.85 } });
  const mDof = mat(NOISE + RECON + /* glsl */`varying vec2 vUv;uniform sampler2D tMap;uniform float uFocus,uAper,uAsp;
  float coc(vec2 uv){float z=linZ(rawDepth(uv));return clamp(abs(z-uFocus)/z*uAper,0.,1.);}
  void main(){float c0=coc(vUv);float z0=linZ(rawDepth(vUv));vec3 s=texture2D(tMap,vUv).rgb;float w=1.;float R=.016;float a=hash12(gl_FragCoord.xy)*6.283;
    for(int i=1;i<44;i++){float r=sqrt(float(i)/44.);a+=2.39996;vec2 uv=vUv+vec2(cos(a)/uAsp,sin(a))*r*R;float c=coc(uv);float z=linZ(rawDepth(uv));if(z>z0)c=min(c,c0*1.5);float k=smoothstep(r-.12,r+.12,c);vec3 t=min(texture2D(tMap,uv).rgb,vec3(9.));s+=t*k;w+=k;}gl_FragColor=vec4(s/w,1.);}`,
  { ...cam, tMap: { value: null }, uFocus: { value: 5 }, uAper: { value: 1 }, uAsp: { value: 1.7 } });
  const mFinal = mat(NOISE + RECON + /* glsl */`varying vec2 vUv;uniform sampler2D tMap,tBloom;uniform mat4 uPrev;uniform float uExp,uBloom,uT,uBlur,uCine,uFade,uHurt,uSat,uFlash,uAsp;uniform vec2 uPx;
  vec3 aces(vec3 v){v=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*v;vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081;return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*(a/b),0.,1.);}
  vec3 fetch(vec2 uv){return texture2D(tMap,uv).rgb;}
  void main(){vec2 uv=vUv,q=uv-.5;vec3 c;
    float d=rawDepth(uv);vec2 vel=vec2(0.);
    if(uBlur>.01){vec4 w=uInvView*vec4(viewPos(uv,d),1.);vec4 p=uPrev*w;vec2 pu=p.xy/p.w*.5+.5;vel=(uv-pu)*uBlur;float l=length(vel);vel*=min(1.,.035/max(l,1e-5));float z=linZ(d);vel*=smoothstep(4.5,11.,z);}
    if(dot(vel,vel)>1e-7){float j=hash12(gl_FragCoord.xy+uT)-.5;c=vec3(0.);for(int i=0;i<9;i++){vec2 m=uv+vel*((float(i)+j)/8.-.5);c+=fetch(1.-abs(1.-abs(m)));}c/=9.;}
    else{float ca=.0016*dot(q,q)*4.;c=vec3(fetch(uv+q*ca).r,fetch(uv).g,fetch(uv-q*ca).b);
      // light sharpening
      vec3 nb=(fetch(uv+vec2(uPx.x,0.))+fetch(uv-vec2(uPx.x,0.))+fetch(uv+vec2(0.,uPx.y))+fetch(uv-vec2(0.,uPx.y)))*.25;c=max(c+clamp(c-nb,-.25,.25)*.32,0.);}
    c+=texture2D(tBloom,uv).rgb*uBloom;
    c*=uExp*1.12;c=aces(c*1.18);
    float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,uSat);
    c=mix(c*vec3(.965,1.,1.05),c*vec3(1.02,1.,.975),smoothstep(.12,.8,l)); // teal shadows, warm highlights
    c=mix(c,c*c*(3.-2.*c),.22);
    float v=dot(q*vec2(1.,.85),q*vec2(1.,.85));c*=1.-smoothstep(.12,.62,v)*mix(.24,.5,uCine);
    c=mix(c,vec3(.55,.03,.02)*(l+.15),uHurt*smoothstep(.06,.4,v));
    c=pow(max(c,0.),vec3(1./2.2));c+=(hash12(gl_FragCoord.xy+fract(uT)*311.)-.5)*mix(.010,.018,uCine);
    c=mix(c,vec3(1.),uFlash);c*=1.-uFade;gl_FragColor=vec4(c,1.);}`,
  { ...cam, tMap: { value: null }, tBloom: { value: null }, uPrev: { value: new THREE.Matrix4() }, uExp: { value: 1 }, uBloom: { value: 0.11 }, uT: { value: 0 }, uBlur: { value: 0 }, uCine: { value: 0 }, uFade: { value: 0 }, uHurt: { value: 0 }, uSat: { value: 1.08 }, uFlash: { value: 0 }, uAsp: { value: 1 }, uPx: { value: new THREE.Vector2() } });

  function pass(m, target) { fsq.material = m; renderer.setRenderTarget(target); fsq.render(renderer); }

  // ---------- sizing with dynamic resolution ----------
  let scale = opts.scale || 1, W = 0, H = 0; const maxPR = quality === 'low' ? 1 : quality === 'high' ? 1.35 : 1.75;
  function resize() {
    const cw = canvas.clientWidth || innerWidth, ch = canvas.clientHeight || innerHeight; const pr = Math.min(devicePixelRatio || 1, maxPR) * scale;
    const w = Math.max(16, Math.round(cw * pr)), h = Math.max(16, Math.round(ch * pr)); if (w === W && h === H) return; W = w; H = h;
    renderer.setPixelRatio(1); renderer.setSize(w, h, false); camera.aspect = cw / ch; camera.updateProjectionMatrix();
    rtScene.setSize(w, h); rtA.setSize(w, h); rtB.setSize(w, h);
    const hw = Math.ceil(w / 2), hh = Math.ceil(h / 2); for (const r of [rtAO, rtAO2, rtVol, rtVol2]) r.setSize(hw, hh);
    let a = hw, b = hh; mips.forEach((m, i) => { m.setSize(a, b); ups[i].setSize(a, b); a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); });
    mAO.uniforms.uPx.value.set(1 / w, 1 / h); mComb.uniforms.uPx.value.set(1 / w, 1 / h); mFinal.uniforms.uPx.value.set(1 / w, 1 / h); mDof.uniforms.uAsp.value = mFinal.uniforms.uAsp.value = cw / ch;
  }

  const state = { hour: 17.4, wet: 0, rain: 0, cover: 0, night: 0, exposure: 1, dof: 0, focus: 6, blur: 0, cine: 0, fade: 0, hurt: 0, flash: 0, shadowRange: 70, shadowCenter: new THREE.Vector3(), lightning: 0 };
  const sunDir = new THREE.Vector3(), tmp = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(); let frame = 0; const cur = { fog: 0.002, exp: 1, sunI: 4 };
  const prevVP = new THREE.Matrix4(), curVP = new THREE.Matrix4(); let hasPrev = false;

  function applyTime() {
    const h = ((state.hour % 24) + 24) % 24; let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1].h <= h) i++; const a = KEYS[i], b = KEYS[i + 1]; const t = (h - a.h) / (b.h - a.h); const L = (k) => a[k] + (b[k] - a[k]) * t;
    skyU.uZen.value.lerpColors(a.zen, b.zen, t); skyU.uHor.value.lerpColors(a.hor, b.hor, t); skyU.uSunCol.value.lerpColors(a.sun, b.sun, t); skyU.uCloud.value.lerpColors(a.cloud, b.cloud, t);
    state.night = L('night'); skyU.uNight.value = state.night; skyU.uCover.value = state.cover; skyU.uFlash.value = state.lightning;
    const az = -0.55 + (h - 12) / 12 * Math.PI * 0.92; const el = Math.sin((h - 6.1) / 12.8 * Math.PI) * 1.08;
    sunDir.set(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).normalize(); skyU.uSunDir.value.copy(sunDir);
    const day = el > -0.02; if (!day) sunDir.set(-0.42, 0.72, 0.5).normalize(); skyU.uMoonDir.value.set(-0.62, 0.42, 0.66).normalize();
    if (day && sunDir.y < 0.075) { sunDir.y = 0.075; sunDir.normalize(); }
    cur.sunI = L('sunI') * (1 - state.cover * 0.8); cur.fog = L('fog') * (1 + state.cover * 1.6 + state.rain * 1.4); cur.exp = L('exp');
    sun.color.copy(skyU.uSunCol.value); sun.intensity = cur.sunI + state.lightning * 6; const e = L('env') * (1 - state.cover * 0.25);
    scene.environmentIntensity = e * (1.45 + state.night * 0.9); fill.intensity = 0.42 + 0.35 * state.night + state.lightning; fill.color.copy(skyU.uHor.value).lerp(C('#ffffff'), 0.35);
    const key = h + state.cover * 3; if (Math.abs(key - envKey) > 0.09 && envWait <= 0) { envKey = key; envWait = 12; bakeEnv(); } envWait--;
  }

  function placeSun() {
    const c = state.shadowCenter; setShadowRange(state.shadowRange); const texel = shadowR * 2 / SM;
    right.crossVectors(tmp.set(0, 1, 0), sunDir).normalize(); up.crossVectors(sunDir, right); const rx = Math.round(c.dot(right) / texel) * texel, uy = Math.round(c.dot(up) / texel) * texel, dz = c.dot(sunDir);
    sun.target.position.set(0, 0, 0).addScaledVector(right, rx).addScaledVector(up, uy).addScaledVector(sunDir, dz); sun.position.copy(sun.target.position).addScaledVector(sunDir, 200); sun.target.updateMatrixWorld(); sun.updateMatrixWorld();
  }
  function placeLamps() {
    const on = Math.max(0, (state.night - 0.25) / 0.75); if (!lamps.length) return;
    if (on > 0 && frame % 6 === 0) { const fx = state.shadowCenter; for (const l of lamps) l.d = (l.x - fx.x) ** 2 + (l.z - fx.z) ** 2; lamps.sort((a, b) => a.d - b.d); }
    lampPool.forEach((p, i) => { const l = lamps[i]; if (!l || on <= 0) { p.intensity = 0; return; } p.position.set(l.x, l.y - 0.35, l.z); p.intensity = 34 * on * Math.max(0, 1 - Math.sqrt(l.d || 0) / 75); });
  }

  function render(dt, time) {
    frame++; resize(); renderer.info.reset(); applyTime(); placeSun(); placeLamps(); skyU.uT.value = time; sky.position.copy(camera.position);
    camera.updateMatrixWorld(); cam.uNF.value.set(camera.near, camera.far); curVP.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    renderer.setRenderTarget(rtScene); renderer.clear(); renderer.render(scene, camera);
    const drawn = { calls: renderer.info.render.calls, tris: renderer.info.render.triangles };
    mAO.uniforms.uF.value = 0; pass(mAO, rtAO); const pw = 1 / rtAO.width, ph = 1 / rtAO.height;
    mBlurAO.uniforms.tMap.value = rtAO.texture; mBlurAO.uniforms.uDir.value.set(pw, 0); pass(mBlurAO, rtAO2); mBlurAO.uniforms.tMap.value = rtAO2.texture; mBlurAO.uniforms.uDir.value.set(0, ph); pass(mBlurAO, rtAO);
    const v = mVol.uniforms; v.uFog.value = cur.fog; v.uSunI.value = cur.sunI; v.uF.value = 0; const st = sun.shadow.map?.depthTexture; v.tShadow.value = st || null; v.uHasSh.value = st ? 1 : 0;
    if (st) { pass(mVol, rtVol); mBlur.uniforms.tMap.value = rtVol.texture; mBlur.uniforms.uDir.value.set(pw, 0); pass(mBlur, rtVol2); mBlur.uniforms.tMap.value = rtVol2.texture; mBlur.uniforms.uDir.value.set(0, ph); pass(mBlur, rtVol); }
    const c = mComb.uniforms; c.tMap.value = rtScene.texture; c.tAO.value = rtAO.texture; c.tVol.value = rtVol.texture; c.uWet.value = state.wet; c.uF.value = time * 60; pass(mComb, rtA);
    let src = rtA; if (state.dof > 0.01) { mDof.uniforms.tMap.value = rtA.texture; mDof.uniforms.uFocus.value = state.focus; mDof.uniforms.uAper.value = state.dof; pass(mDof, rtB); src = rtB; }
    mips.forEach((m, i) => { const s = i ? mips[i - 1] : src; mDown.uniforms.tMap.value = s.texture; mDown.uniforms.uPx.value.set(1 / s.width, 1 / s.height); mDown.uniforms.uFirst.value = i ? 0 : 1; pass(mDown, m); });
    let last = mips[5]; for (let i = 4; i >= 0; i--) { mUp.uniforms.tMap.value = last.texture; mUp.uniforms.tAdd.value = mips[i].texture; mUp.uniforms.uPx.value.set(1 / last.width, 1 / last.height); pass(mUp, ups[i]); last = ups[i]; }
    const f = mFinal.uniforms; f.tMap.value = src.texture; f.tBloom.value = last.texture; f.uExp.value = cur.exp * state.exposure; f.uBloom.value = 0.1 + state.night * 0.07; f.uT.value = time % 100; f.uBlur.value = hasPrev ? state.blur : 0; f.uPrev.value.copy(prevVP);
    f.uCine.value = state.cine; f.uFade.value = state.fade; f.uHurt.value = state.hurt; f.uFlash.value = state.flash; f.uSat.value = 1.1 - state.cover * 0.18; pass(mFinal, null);
    prevVP.copy(curVP); hasPrev = true; return drawn;
  }

  // Adaptive resolution keeps the frame rate steady on slower machines.
  let acc = 0, n = 0, auto = !opts.scale;
  function adapt(dt) { if (!auto) return; acc += dt; n++; if (n < 45) return; const ms = acc / n * 1000; acc = 0; n = 0; if (ms > 21 && scale > 0.5) scale = Math.max(0.5, scale - 0.1); else if (ms < 13.5 && scale < 1) scale = Math.min(1, scale + 0.05); }
  function lens(fov) { if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); } }
  return { renderer, scene, camera, state, render, adapt, lens, sun, sunDir, setLamps(l) { lamps = l.map((p) => ({ ...p })); }, passes: { mAO, mVol, mComb }, cut() { hasPrev = false; }, setSea(y) { mComb.uniforms.uSea.value = y; }, get scale() { return scale; }, setAuto(b) { auto = b; }, size: () => [W, H], quality };
}
