"""Animation library: Rocketbox clips (native skeleton) and CMU BVH retargeting. All in game space (Y up, facing +Z)."""
import numpy as np, os
from scipy.spatial.transform import Rotation as R, Slerp
CACHE = os.environ.get('CHAR_CACHE', '/home/claude/scratch/characters/cache')
CMU = os.environ.get('CMU', '/home/claude/third/cmu-mocap/data')
F = {'0':'Thumb','1':'Index','2':'Middle','3':'Ring','4':'Pinky'}
NAMES = {'Pelvis':'Hips','Spine':'Spine','Spine1':'Spine1','Spine2':'Spine2','Neck':'Neck','Head':'Head','REye':'RightEye','LEye':'LeftEye'}
for s,S in (('L','Left'),('R','Right')):
    for a,b in (('Clavicle','Shoulder'),('UpperArm','Arm'),('Forearm','ForeArm'),('Hand','Hand'),('Thigh','UpLeg'),('Calf','Leg'),('Foot','Foot'),('Toe0','ToeBase')): NAMES[f'{s} {a}'] = S+b
    for f,n in F.items():
        for j,k in (('','1'),('1','2'),('2','3')): NAMES[f'{s} Finger{f}{j}'] = S+'Hand'+n+k
class Skel:
    """54-bone reduced skeleton taken from an avatar's rest pose."""
    def __init__(s, av):
        z = np.load(f'{CACHE}/av_{av}.npz'); src = [b[6:] for b in z['bones']]
        s.src = [i for i,b in enumerate(src) if b in NAMES]; s.names = [NAMES[src[i]] for i in s.src]; s.i = {n:k for k,n in enumerate(s.names)}
        m = {b:k for k,b in enumerate(s.src)}; s.par = [m.get(int(z['par'][i]), -1) for i in s.src]
        s.rest = z['rest'][s.src]; s.local = np.array([np.linalg.inv(s.rest[p])@r if p >= 0 else r for p,r in zip(s.par, s.rest)])
        # map every original bone to the kept bone that inherits its weights
        s.fold = [m[k] if k in m else None for k in range(len(src))]
        for k in range(len(src)):
            q = k
            while q not in m: q = int(z['par'][q])
            s.fold[k] = m[q]
    def fk(s, q, hips):
        T = len(q); W = np.empty((T,len(s.names),4,4)); r = R.from_quat(q.reshape(-1,4)).as_matrix().reshape(T,-1,3,3)
        for j,p in enumerate(s.par):
            L = np.zeros((T,4,4)); L[:,3,3] = 1; L[:,:3,:3] = r[:,j]; L[:,:3,3] = hips if p < 0 else s.local[j,:3,3]
            W[:,j] = L if p < 0 else W[:,p]@L
        return W
class Clip:
    def __init__(s, sk, q, hips, **kw): s.sk, s.q, s.hips = sk, fix(q), hips; s.__dict__.update(kw)
def fix(q):
    q = q.copy()
    for t in range(1,len(q)): q[t] *= np.where((q[t]*q[t-1]).sum(-1,keepdims=True) < 0, -1, 1)
    return q
def from_world(sk, W):
    q = np.empty((len(W),len(sk.names),4))
    for j,p in enumerate(sk.par): q[:,j] = R.from_matrix(W[:,j,:3,:3] if p < 0 else W[:,p,:3,:3].transpose(0,2,1)@W[:,j,:3,:3]).as_quat()
    return q
def rocketbox(sk, name):
    z = np.load(f'{CACHE}/cl_{name}.npz'); b = [NAMES.get(x[6:]) for x in z['bones']]
    M = z['M'][:, [b.index(n) for n in sk.names]]; return Clip(sk, from_world(sk, M), M[:,0,:3,3].copy())
def slerp(a, b, w):   # a,b (...,4), w broadcast (...,1)
    b = np.where((a*b).sum(-1,keepdims=True) < 0, -b, b); d = np.clip((a*b).sum(-1,keepdims=True),-1,1); th = np.arccos(d); s = np.sin(th)
    ok = s > 1e-4; s = np.where(ok, s, 1); r = np.where(ok, np.sin((1-w)*th)/s*a + np.sin(w*th)/s*b, (1-w)*a+w*b); return r/np.linalg.norm(r,axis=-1,keepdims=True)
def loop(c, a, b, k=12):
    """Cut [a,b] into a seamless loop: the k frames before a are blended over the end."""
    q = c.q[a:b+1].copy(); h = c.hips[a:b+1].copy(); k = min(k, a)
    for i in range(k+1):
        w = i/max(k,1); w = w*w*(3-2*w); t = b-a-k+i
        q[t] = slerp(c.q[b-k+i], c.q[a-k+i], w); h[t] = (1-w)*c.hips[b-k+i]+w*c.hips[a-k+i]
    return Clip(c.sk, q, h)
def close(c):
    """Loop fix for clips that are already cyclic: spread the first/last mismatch over the clip."""
    T = len(c.q); w = np.linspace(-.5,.5,T)
    dq = R.from_quat(c.q[0])*R.from_quat(c.q[-1]).inv(); rv = dq.as_rotvec(); q = c.q.copy()
    for t in range(T): q[t] = (R.from_rotvec(rv*(w[t]))*R.from_quat(c.q[t])).as_quat()
    h = c.hips + (c.hips[0]-c.hips[-1])*w[:,None]; h[:,1] = np.where(True, h[:,1], 0); return Clip(c.sk, q, h)
def best_loop(c, lo, hi, a0=12):
    """Find the pair of frames whose pose and velocity match best, lo..hi frames apart."""
    P = c.sk.fk(c.q, c.hips)[:,:,:3,3].reshape(len(c.q),-1); V = np.gradient(P,axis=0)*6; X = np.c_[P,V]; best = (1e9,)
    for a in range(a0, len(P)-lo, 2):
        for b in range(a+lo, min(a+hi, len(P)), 2):
            e = np.abs(X[a]-X[b]).mean()
            if e < best[0]: best = (e,a,b)
    return best
# ---------- CMU ----------
def bvh(path):
    J=[]; st=[]; lines=open(path).read().split('\n'); k=0
    while not lines[k].startswith('MOTION'):
        w=lines[k].split()
        if w and w[0] in('ROOT','JOINT'): J.append(dict(n=w[1],p=st[-1] if st else -1)); cur=len(J)-1
        elif w and w[0]=='End': cur=-9
        elif w and w[0]=='{': st.append(cur if cur!=-9 else st[-1])
        elif w and w[0]=='}': st.pop()
        elif w and w[0]=='OFFSET' and cur!=-9: J[cur]['o']=np.array(w[1:],float)
        elif w and w[0]=='CHANNELS': J[cur]['c']=w[2:]
        k+=1
    n=int(lines[k+1].split()[1]); ft=float(lines[k+2].split()[2]); D=np.array([l.split() for l in lines[k+3:k+3+n]],float)
    c=0; W=np.zeros((n,len(J),3,3)); P=np.zeros((n,len(J),3))
    for i,j in enumerate(J):
        rot=[x[0] for x in j['c'] if 'rot' in x]; off=c+len(j['c'])-3; r=R.from_euler(''.join(rot),D[:,off:off+3],degrees=True).as_matrix()
        if j['p']<0: W[:,i]=r; P[:,i]=D[:,c:c+3]
        else: W[:,i]=W[:,j['p']]@r; P[:,i]=P[:,j['p']]+(W[:,j['p']]@j['o'])
        c+=len(j['c'])
    return [j['n'] for j in J], W, P, ft
MAP = dict(Hips='Hips',Spine='LowerBack',Spine1='Spine',Spine2='Spine1',Neck='Neck1',Head='Head')
for S in('Left','Right'):
    MAP.update({S+'Shoulder':S+'Shoulder',S+'Arm':S+'Arm',S+'ForeArm':S+'ForeArm',S+'Hand':S+'Hand',S+'UpLeg':S+'UpLeg',S+'Leg':S+'Leg',S+'Foot':S+'Foot',S+'ToeBase':S+'ToeBase'})
def rot_between(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);s=np.linalg.norm(v);return R.from_rotvec(v/s*np.arctan2(s,a@b)).as_matrix() if s>1e-9 else np.eye(3)
def cmu(sk, name, a=None, b=None, relaxed=None, face=None, fps=30):
    n,W,P,ft=bvh(f'{CMU}/{int(name.split("_")[0]):03d}/{name}.bvh'); ix={x:i for i,x in enumerate(n)}
    T0,P0=W[0],P[0]; W,P=W[1:],P[1:]; step=(1/fps)/ft; fr=np.arange((a or 0)/ft,(b/ft if b else len(W)-1),step); fr=np.round(fr).astype(int); fr=fr[fr<len(W)]
    W,P=W[fr],P[fr]
    f=face if face is not None else 0; fw=np.array(W[f,0]@T0[0].T@[0,0,1]); H=R.from_euler('y',-np.arctan2(fw[0],fw[2])).as_matrix(); W=H@W; P=P@H.T
    rp=sk.rest[:,:3,3]; child=dict(Arm='ForeArm',ForeArm='Hand',UpLeg='Leg',Leg='Foot'); X=np.tile(np.eye(4),(len(W),len(sk.names),1,1)); rl=relaxed if relaxed is not None else np.tile([0,0,0,1.],(len(sk.names),1))
    for j,nm in enumerate(sk.names):
        if nm not in MAP:
            X[:,j,:3,:3]=X[:,sk.par[j],:3,:3]@R.from_quat(rl[j]).as_matrix(); continue
        A=np.eye(3)
        for S in('Left','Right'):
            k=nm[len(S):] if nm.startswith(S) else None
            if k in child or k=='Hand':
                kk=k if k in child else 'ForeArm'; A=rot_between(rp[sk.i[S+child[kk]]]-rp[sk.i[S+kk]], P0[ix[S+child[kk]]]-P0[ix[S+kk]])
        X[:,j,:3,:3]=W[:,ix[MAP[nm]]]@T0[ix[MAP[nm]]].T@A@sk.rest[j,:3,:3]
    sc=rp[sk.i['Hips'],1]/P0[ix['Hips'],1]; h=P[:,0]*sc
    return Clip(sk, from_world(sk,X), h)
def ground(c, sole):
    """Lift/lower hips so the lowest foot point rests on the floor. sole = per-bone list of local contact points."""
    W=c.sk.fk(c.q,c.hips); y=np.min([ (W[:,c.sk.i[b],:3,:3]@p+W[:,c.sk.i[b],:3,3])[:,1] for b,p in sole],0); return y
