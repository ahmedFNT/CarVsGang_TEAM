import json,base64,struct,io,numpy as np
from PIL import Image
CT={5126:'f4',5123:'u2',5121:'u1',5125:'u4',5122:'i2',5120:'i1'};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
A='/home/user/game/browser-remaster/assets/'
class Glb:
    def __init__(s,b):
        L=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+L]); s.B=b[28+L:]
    def vb(s,i): v=s.j['bufferViews'][i]; o=v.get('byteOffset',0); return s.B[o:o+v['byteLength']],v.get('byteStride')
    def acc(s,i,raw=False):
        a=s.j['accessors'][i];n=NC[a['type']];dt=np.dtype(CT[a['componentType']])
        if 'bufferView' in a:
            b,st=s.vb(a['bufferView']);b=b[a.get('byteOffset',0):];st=st or dt.itemsize*n
            r=np.stack([np.frombuffer(b[k*st:k*st+dt.itemsize*n],dt) for k in range(a['count'])]) if st!=dt.itemsize*n else np.frombuffer(b,dt,a['count']*n).reshape(-1,n)
        else: r=np.zeros((a['count'],n),dt)
        r=r.copy()
        if 'sparse' in a:
            q=a['sparse'];ib,_=s.vb(q['indices']['bufferView']);ii=np.frombuffer(ib,CT[q['indices']['componentType']],q['count']);vb,_=s.vb(q['values']['bufferView']);r[ii]=np.frombuffer(vb,dt,q['count']*n).reshape(-1,n)
        if a.get('normalized') and not raw: r=r.astype(float)/np.iinfo(dt).max
        return r
    def img(s,i): b,_=s.vb(s.j['images'][i]['bufferView']); return Image.open(io.BytesIO(b))
    def mesh(s,name):
        m=next(m for m in s.j['meshes'] if m['name']==name)
        return m['primitives']
def load(n): return Glb(base64.b64decode(json.load(open(A+n+'.json'))['glb']))
def trs(n):
    from scipy.spatial.transform import Rotation as R
    M=np.eye(4);M[:3,:3]=R.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*np.array(n.get('scale',[1,1,1]));M[:3,3]=n.get('translation',[0,0,0]);return M
def world(g,pose=None):
    N=g.j['nodes'];W={}
    def go(i,P):
        n=dict(N[i]); 
        if pose and n.get('name') in pose: n.update(pose[n['name']])
        W[i]=P@trs(n)
        for c in n.get('children',[]): go(c,W[i])
    for r in g.j['scenes'][0]['nodes']: go(r,np.eye(4))
    return W
def clip_pose(name,t):
    from scipy.spatial.transform import Rotation as R
    g=load('anims');a=next(a for a in g.j['animations'] if a['name']==name);P={}
    for c in a['channels']:
        if c['target']['path'] not in('rotation','translation'): continue
        s=a['samplers'][c['sampler']];T=g.acc(s['input'])[:,0];V=g.acc(s['output']);v=np.array([np.interp(t,T,V[:,k]) for k in range(V.shape[1])])
        if len(v)==4:v=v/np.linalg.norm(v)
        P.setdefault(g.j['nodes'][c['target']['node']]['name'],{})[c['target']['path']]=v
    return P
def skinmats(g,pose):
    W=world(g,pose);s=g.j['skins'][0];ib=g.acc(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);return np.stack([W[j]@ib[k] for k,j in enumerate(s['joints'])]),[g.j['nodes'][j]['name'] for j in s['joints']],W
