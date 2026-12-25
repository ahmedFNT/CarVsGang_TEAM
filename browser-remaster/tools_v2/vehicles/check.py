"""Wheel and node audit of a shipped GLB (glTF space). python3 check.py car..."""
import json,struct,sys,os,numpy as np
A=os.environ.get('VEH_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets')
def load(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; T={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}
    def acc(i):
        a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; return np.frombuffer(B,T[a['componentType']],a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
    out={}
    def walk(i,o):
        nd=J['nodes'][i]; t=np.array(nd.get('translation',[0,0,0]),float)+o
        if 'mesh' in nd: out[nd['name']]=(t,[(J['materials'][p['material']]['name'],acc(p['attributes']['POSITION'])[acc(p['indices']).reshape(-1,3).astype(int)].astype(float)) for p in J['meshes'][nd['mesh']]['primitives']])
        else: out[nd['name']]=(t,[])
        for c in nd.get('children',[]): walk(c,t)
    for r in J['scenes'][0]['nodes']: walk(r,np.zeros(3))
    return out
def dense(T,h=.012):
    P=[]
    for t in T:
        n=int(min(60,max(1,np.ceil(max(np.linalg.norm(t[1]-t[0]),np.linalg.norm(t[2]-t[0]),np.linalg.norm(t[2]-t[1]))/h)))); i,j=np.meshgrid(range(n+1),range(n+1)); m=i+j<=n; a=i[m]/n;b=j[m]/n; P.append(t[0]+a[:,None]*(t[1]-t[0])+b[:,None]*(t[2]-t[0]))
    return np.concatenate(P)
def audit(car,ang=35):
    N=load(f'{A}/{car}.glb'); bad=[]
    st=[(n,m,T+t) for n,(t,ms) in N.items() if not n.startswith(('wheel','brake')) for m,T in ms]
    for w in('FL','FR','RL','RR'):
        t,ms=N['wheel_'+w]; ty=np.concatenate([T for m,T in ms if m=='tyre']).reshape(-1,3); r=np.hypot(ty[:,1],ty[:,2]); R=r.max(); q=ty[r>R-.004]
        c=np.linalg.lstsq(np.c_[2*q[:,1:],np.ones(len(q))],(q[:,1:]**2).sum(1),rcond=None)[0][:2]; allp=np.concatenate([T.reshape(-1,3) for m,T in ms]); wob=[]
        for m,T in ms:                                    # bounding radius per angular quarter
            p=T.reshape(-1,3); rr=np.hypot(p[:,1],p[:,2]); an=np.arctan2(p[:,1],p[:,2]); e=[rr[(an>=a-.7)&(an<=a+.7)].max() for a in(-2.35,-.785,.785,2.35)]; wob.append((m,max(e)-min(e)))
        hx=(ty[:,0].max()+ty[:,0].min())/2; rim=np.concatenate([T for m,T in ms if m in('rim','rim_dark','chrome')]); f=np.cross(rim[:,1]-rim[:,0],rim[:,2]-rim[:,0])[:,0]; s=1 if w[1]=='L' else -1; cen=rim.mean(1); face=np.abs(f[f*s>0]).sum()/np.abs(f).sum(); outer=max(s*rim[...,0].ravel())
        H=max(abs(ty[:,0]-hx)); clip=[]
        for a in((-ang,0,ang) if w[0]=='F' else (0,)):
            c_,s_=np.cos(np.radians(a)),np.sin(np.radians(a)); tot={}
            for n,m,T in st:
                near=(np.abs(T.mean(1)-t).max(1)<1.0); 
                if not near.any(): continue
                p=dense(T[near])-t; x=p[:,0]*c_-p[:,2]*s_; z=p[:,0]*s_+p[:,2]*c_; rr=np.hypot(z,p[:,1]); lim=np.interp(np.abs(x-hx)/H,[0,.62,.86,1],[R,R-.0015,R-.012,R*.86]); k=(np.abs(x-hx)<H)&(rr<lim-.001)&(rr>R*.6)
                if k.any(): tot[n+':'+m]=round(float((lim-rr)[k].max()),3)
            if tot: clip.append((a,tot))
        o=np.array([p for n,m,T in st if n in('body','bumper_F','bumper_R') and m=='paint' for p in T.reshape(-1,3)]); d=np.hypot(o[:,1]-t[1],o[:,2]-t[2]); k=(o[:,0]*s>.6)&(o[:,1]>t[1]+.1)&(d<R+.2)&(np.abs(o[:,2]-t[2])<.2); gap=d[k].min()-R if k.any() else 9
        print(f'{car} {w}: R {R:.4f} hubY-R {t[1]-R:+.4f} centre {c.round(4)} wobble {max(wob,key=lambda q:q[1])[0]} {max(q[1] for q in wob):.4f} tyre x-centre {hx:+.4f} rim face-out {face:.2f} rim beyond tyre {outer-s*hx-H:+.3f} arch gap {gap:.3f} CLIP {clip}')
    print(car,'nodes',{n:sum(len(T) for _,T in ms) for n,(t,ms) in N.items()})
if __name__=='__main__':
    for c in sys.argv[1:]: audit(c)
