import * as L from '../../src/world/layout.js';
import * as P from '../../src/world/placement.js';
import * as H from '../../src/world/heights.js';
import {WATER,PIER} from '../../src/world/coast.js';
const c=P.buildColliders();const cnt={};P.gone.forEach(k=>cnt[k]=(cnt[k]||0)+1);console.log('dropped off paths',JSON.stringify(cnt),'props',P.props.length,'colliders',c.length);
const dist=(k,x,z)=>{if(k.type=='circle')return Math.hypot(x-k.x,z-k.z)-k.r;const c=Math.cos(k.rot||0),n=Math.sin(k.rot||0),dx=x-k.x,dz=z-k.z;const u=dx*c-dz*n,v=dx*n+dz*c;const a=Math.abs(u)-k.hx,b=Math.abs(v)-k.hz;return Math.hypot(Math.max(a,0),Math.max(b,0))+Math.min(Math.max(a,b),0)};
const map=new Map();for(const k of c){const R=(k.type=='circle'?k.r:Math.hypot(k.hx,k.hz))+3;for(let i=Math.floor((k.x-R)/12);i<=(k.x+R)/12;i++)for(let j=Math.floor((k.z-R)/12);j<=(k.z+R)/12;j++){const q=i+','+j;(map.get(q)||map.set(q,[]).get(q)).push(k)}}
const at=(x,z)=>map.get(Math.floor(x/12)+','+Math.floor(z/12))||[];
const solidHit=(x,z,r)=>at(x,z).find(k=>!k.soft&&dist(k,x,z)<r);
let seen=new Set();
for(const [n,G,r] of [['road',L.roads,2.2],['walk',L.sidewalks,.3]])for(const [a,b] of G.edges){const p=G.nodes[a],q=G.nodes[b],l=Math.hypot(p.x-q.x,p.z-q.z);for(let i=0;i<=l*3;i++){const t=i/(l*3),x=p.x+(q.x-p.x)*t,z=p.z+(q.z-p.z)*t,k=solidHit(x,z,r);if(k){const key=n+JSON.stringify(k);if(!seen.has(key)){seen.add(key);console.log(n,'blocked',x.toFixed(1),z.toFixed(1),JSON.stringify(k).slice(0,150))}}if(n=='walk'&&H.isWater(x,z))console.log('walk in water',x,z)}}
for(const [n,G] of [['road',L.roads],['walk',L.sidewalks]]){const adj=G.nodes.map(()=>[]);G.edges.forEach(([a,b])=>{adj[a].push(b);adj[b].push(a)});const s=new Set([0]),st=[0];while(st.length)for(const k of adj[st.pop()])if(!s.has(k)){s.add(k);st.push(k)}console.log(n,'nodes',G.nodes.length,'connected',s.size,'deg1',adj.filter(a=>a.length<2).length,'len',G.edges.reduce((s,[a,b])=>s+Math.hypot(G.nodes[a].x-G.nodes[b].x,G.nodes[a].z-G.nodes[b].z),0)|0)}
const o=(n,p,r,soft=1)=>{for(const k of at(p.x,p.z))if((soft||!k.soft)&&dist(k,p.x,p.z)<r)console.log(n,'hits',JSON.stringify(p),JSON.stringify(k).slice(0,140))};
L.spawn.parked.forEach(p=>{for(const t of[-1.4,0,1.4])o('parked',{x:p.x+Math.sin(p.h)*t,z:p.z+Math.cos(p.h)*t},.95)});
for(const k in L.spawn){if(k=='parked')continue;const v=L.spawn[k];(Array.isArray(v)?v:[v]).forEach(p=>o(k,p,['car','radio','docks'].includes(k)?2:.45))}
for(const [n,h] of Object.entries(L.shots))for(const k of at(h.pos[0],h.pos[2]))if(dist(k,h.pos[0],h.pos[2])<.4&&k.h>h.pos[1])console.log('shot',n,'in',JSON.stringify(k));
// flood: car radius
const S=.5,x0=-245,z0=-220,W=1160,HH=1140;
for(const [nm,rad] of [['car',.9],['foot',.32]]){const g=new Uint8Array(W*HH);for(const k of c)if(!k.soft){const R=(k.type=='circle'?k.r:Math.hypot(k.hx,k.hz))+rad;for(let i=Math.max(0,((k.x-R-x0)/S)|0);i<Math.min(W,(k.x+R-x0)/S+1);i++)for(let j=Math.max(0,((k.z-R-z0)/S)|0);j<Math.min(HH,(k.z+R-z0)/S+1);j++)if(dist(k,x0+i*S,z0+j*S)<rad)g[j*W+i]=1}
let leak=0,area={},edge=new Map();const st=[(((-140-z0)/S)|0)*W+(((-130-x0)/S)|0)];while(st.length){const q=st.pop(),i=q%W,j=(q/W)|0;if(g[q])continue;const x=x0+i*S,z=z0+j*S;const B=L.BOUNDS;if(x<B.minX||x>B.maxX||z<B.minZ||z>B.maxZ){if(!(z>172)){leak++;edge.set(Math.round(x/10)*10+','+Math.round(z/10)*10,1)}continue}if(nm=='car'&&H.isWater(x,z))continue;g[q]=2;const s=H.surface(x,z);area[s]=(area[s]||0)+S*S;st.push(q+1,q-1,q+W,q-W)}
const reach=(p)=>{for(let a=-2;a<3;a++)for(let b=-2;b<3;b++)if(g[((((p.z-z0)/S)|0)+a)*W+(((p.x-x0)/S)|0)+b]==2)return 1};console.log(nm,'reach',JSON.stringify(area),'leaks',leak,[...edge.keys()].slice(0,6).join(' '));for(const k in L.spawn){const v=L.spawn[k];(Array.isArray(v)?v:[v]).forEach(p=>{if(!reach(p))console.log(nm,'cannot reach',k,JSON.stringify(p))})}}
// slope where cars drive
let worst=0,wp,steps=0;for(let x=-215;x<222;x+=.5)for(let z=149.5;z<222;z+=.5){if(solidHit(x,z,.9)||(z>204&&Math.abs(x-PIER.x)<3))continue;const h=H.groundHeight(x,z);if(H.isWater(x,z))continue;for(const [a,b] of [[.25,0],[0,.25]]){if(z+b<149.5||solidHit(x+a,z+b,.9))continue;const s=Math.abs(H.groundHeight(x+a,z+b)-h)/.25;if(s>worst&&!( [-122,28,160].some(q=>Math.abs(x-q)<3))){worst=s;wp=[x,z]}}}
console.log('worst slope deg',Math.atan(worst)*57.3,wp,'seabed offshore',H.groundHeight(-40,300),H.groundHeight(37.5,250),H.groundHeight(100,262),'water',WATER);
