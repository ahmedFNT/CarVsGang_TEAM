"""Builds the shared clip file assets/anims.glb and the clip section of characters.json.   usage: python3 clips.py [--dry]
All avatars have the same skeleton; each character GLB scales it with its `rig` node, so one set of clips fits everybody."""
import sys, json, os
from build import *
import moves
LOOP = ('idle','walk','run','talk','drive','cheer','fall','aim_pistol','aim_rifle','swim','tread','scared','phone','sit','guard')
FACE_KEYS = dict(punch=('brow','jawOpen'),punch2=('brow','jawOpen'),punch3=('brow','jawOpen'),kick=('brow','jawOpen'),carjack=('brow','jawOpen'))
def arms_from(sk, c, d, bones, w=1.):   # copy bone rotations of d into c
    for b in bones:
        j = sk.i[b]; c.q[:,j] = slerp(c.q[:,j], d[:,j], np.array([w]))
def all_clips(sk):
    V = make_clips(sk,'m'); C = {n:V[n] for n in ('idle','walk','run','talk','drive','hit','cheer')}; q0,h0 = C['idle'].q[0],C['idle'].hips[0]; M = {}
    keyed = {}
    for n,(D,K,imp) in moves.strikes().items(): keyed[n] = (D,K,dict(impact=imp))
    keyed.update(moves.misc()); keyed.update(moves.guns()); keyed.update(moves.loops()); keyed.update(moves.cars())
    gb = dict(moves.GUARD); s = lambda t,a,p=0: a*np.sin(2*np.pi*t/1.2+p); gh = np.array(gb['hip']); gb['hip'] = lambda t: np.c_[s(t,.012),gh[1]+s(2*t,.010),gh[2]+s(t,.012,1)]; gl,gr = np.array(gb['lh']),np.array(gb['rh']); gb['lh'] = lambda t: gl+np.c_[s(t,.012),s(2*t,.012,-.6),s(t,.014)]; gb['rh'] = lambda t: gr+np.c_[s(t,.012),s(2*t,.012,-.6),s(t,.01)]
    keyed['guard'] = (1.2,gb,dict(loop=True))
    for n,(D,K,x) in keyed.items():
        t,P = moves.curves(D,K); c = moves.solve(sk,t,P); c.D = D; M[n] = x
        k = {'react':(3,4),'jump':(3,0),'land':(0,4),'carjack':(3,4)}.get(n)
        if k: moves.blend_ends(c,q0,h0,*k)
        bad = {a:round(b,3) for a,b in c.miss.items() if b > .012}
        if bad: print('  reach',n,bad)
        C[n] = c
    M['jump']['launch'] = .30; C['swim'] = moves.swim(sk); C['swim'].D = 1.6; M['swim'] = dict(speed=1.45); C['getin'] = g_ = moves.getin(sk,C['drive']); g_.D = 1.
    M['getin'] = dict(startOffset=[.75,0,0],endYaw=1.571,endHips=g_.end,doorPull=[.2,.36],note='start: 0.75 m outside the seat, facing the car. End: drive pose, turned +90 deg, hips 0.75 m ahead of the root.'); M['tread'].update(waterline=0)
    # frightened run: run cycle, bent forward, hands high
    r = C['run']; T = len(r.q); t = np.arange(T)/(T-1)*2*np.pi; P = {k:np.tile(np.atleast_1d(np.array(v,float)),(T,1)) for k,v in moves.DEF.items()}
    P['lh'] = np.c_[.30+.05*np.sin(t),1.83+.05*np.sin(2*t),.20+.07*np.sin(t+1)]; P['rh'] = np.c_[-.30+.05*np.sin(t),1.83+.05*np.sin(2*t+1),.20-.07*np.sin(t+1)]; P['lf'][:] = (.15,1,.15); P['rf'][:] = (-.15,1,.15); P['lt'][:] = (-1,.1,-.2); P['rt'][:] = (1,.1,-.2); P['lp'][:] = (1,-.35,.35); P['rp'][:] = (-1,-.35,.35); P['lc'][:] = P['rc'][:] = .06
    up = moves.solve(sk,t,P,'C'); c = Clip(sk,r.q.copy(),r.hips.copy()); c.D = (T-1)/30; arms_from(sk,c,up.q,[b for b in sk.names if any(k in b for k in ('Shoulder','Arm','Hand'))])
    C['scared'] = c; c.speed = r.speed
    # phone and bench: mocap base with arms placed by IK
    b = rocketbox(sk,'m_idle_neutral_05'); e,a0,b0 = best_loop(b,150,240); b = loop(b,a0,b0); b.hips[:,[0,2]] -= b.hips[:,[0,2]].mean(0); T = len(b.q); W = sk.fk(b.q,b.hips); hd = W[:,sk.i['Head']]; rh = sk.rest[sk.i['Head'],:3,:3]; Hd = hd[:,:3,:3]@rh.T
    t = np.arange(T)/30; P = {k:np.tile(np.atleast_1d(np.array(v,float)),(T,1)) for k,v in moves.DEF.items()}; loc = lambda v: hd[:,:3,3]+np.einsum('tij,j->ti',Hd,np.array(v,float)); dr = lambda v: np.einsum('tij,j->ti',Hd,np.array(v,float))
    W2 = W.copy(); S='Right'; c = Clip(sk,ik_arm(sk,b.q,b.hips,S,loc((-.135,-.015,.075)),np.array([-.55,-1,.15])),b.hips); W2 = sk.fk(c.q,c.hips); f = dr((.16,1,-.42)); th = dr((.35,.40,1)); X = W2.copy(); X[:,sk.i['RightHand'],:3,:3] = moves.frame(f,th); c.q[:,sk.i['RightHand']] = from_world(sk,X)[:,sk.i['RightHand']]
    up = moves.solve(sk,t,dict(P,rc=np.full((T,1),.42))); arms_from(sk,c,up.q,[x for x in sk.names if x.startswith('RightHand') and x != 'RightHand']); c.q = fix(c.q); C['phone'] = c
    b = rocketbox(sk,'m_sit_chair_idle_neutral_01'); e,a0,b0 = best_loop(b,120,210); C['sit'] = loop(b,a0,b0); h = C['sit'].hips; C['sit'].hipsOffset = h.mean(0)*[0,1,0]; h[:,[0,2]] -= h[:,[0,2]].mean(0)
    return C, M
def grip(sk, C):
    """gun transform in the right hand's space, averaged over the aim loop"""
    o = {}
    for n,G in (('aim_pistol',moves.PISTOL),('aim_rifle',moves.RIFLE)):
        c = C[n]; H = sk.fk(c.q[:1],c.hips[:1])[0,sk.i['RightHand']]; L = np.linalg.inv(H)@np.r_[np.c_[np.eye(3),G],[[0,0,0,1]]]; o[n] = dict(pos=L[:3,3].round(4).tolist(),rot=R.from_matrix(L[:3,:3]).as_quat().round(5).tolist()); lh = sk.fk(c.q[:1],c.hips[:1])[0,sk.i['LeftHand'],:3,3]-G; o[n]['leftWrist'] = lh.round(3).tolist()
    return o
def faces(n, T, D):
    w = face_tracks(n if n in ('idle','walk','run','talk','drive','hit','cheer') else '-',T,'x'); t = np.linspace(0,D,T); k = list(MORPHS).index; e = np.clip(np.minimum(t,D-t)/.08,0,1)
    if n in FACE_KEYS: w[:,k('brow')] = .8*e; w[:,k('jawOpen')] = .22*e
    if n in ('react','land'): w[:,k('blink')] = .9*e*(t<D*.6); w[:,k('jawOpen')] = .25*e
    if n == 'scared': w[:,k('jawOpen')] = .5; w[:,k('mouthO')] = .4
    if n.startswith('aim') or n.startswith('fire'): w[:,k('brow')] = .45
    if n in ('idle','guard','aim_pistol','aim_rifle','sit','phone','tread'):
        for at in ([1.3] if D > 2 else [.6])+([4.2] if D > 5 else []): w[:,k('blink')] = np.maximum(w[:,k('blink')],np.clip(1-np.abs(t-at)/.085,0,1)**.7)
    if n == 'phone': x = np.clip(np.sin(2*np.pi*round(D*.3)/D*t)*2+.6,0,1)*np.clip(np.minimum(t,D-t)/.2,0,1); w[:,k('jawOpen')] = .28*x*np.abs(np.sin(2*np.pi*2.1*t)); w[:,k('mouthO')] = .3*x*np.abs(np.sin(2*np.pi*.9*t))
    return w
def write(path, sk, C):
    g = GLB(); root = g.node(name='anims',children=[]); base = 1
    for j,n in enumerate(sk.names): g.node(name=n,translation=sk.local[j,:3,3].tolist(),rotation=R.from_matrix(sk.local[j,:3,:3]).as_quat().tolist())
    for j,p in enumerate(sk.par): (g.j['nodes'][root] if p < 0 else g.j['nodes'][base+p]).setdefault('children',[]).append(base+j)
    z = g.acc(np.zeros((3,3),'f4'),mm=True); g.j['meshes'] = [dict(primitives=[dict(attributes=dict(POSITION=z),targets=[dict(POSITION=z)]*len(MORPHS))],weights=[0]*len(MORPHS),extras=dict(targetNames=list(MORPHS)))]*2
    mn = [g.node(name=n,mesh=i) for i,n in enumerate(('face','hair'))]; g.j['nodes'][root]['children'] += mn; g.j['scenes'][0]['nodes'] = [root]
    for n,k in C.items():
        T = len(k.q); D = getattr(k,'D',(T-1)/30); tm = g.acc(np.linspace(0,D,T).astype('f4'),mm=True); t1 = g.acc(np.array([0],'f4'),mm=True); S = []; Ch = []
        def track(node, path, o, t): S.append(dict(input=t,output=o,interpolation='LINEAR')); Ch.append(dict(sampler=len(S)-1,target=dict(node=node,path=path)))
        for j,b in enumerate(sk.names):
            q = k.q[:,j]
            if 'Eye' in b: continue
            st = np.abs(q-q[0]).max() < 2.5e-3; q = q[:1] if st else q; track(base+j,'rotation',g.acc(np.round(q*32767).astype('i2'),norm=True),t1 if st else tm)
        track(base,'translation',g.acc(k.hips.astype('f4')),tm); w = g.acc(np.round(np.clip(faces(n,T,D),0,1)*255).astype('u1').ravel(),norm=True)
        for m in mn: track(m,'weights',w,tm)
        g.j['animations'].append(dict(name=n,samplers=S,channels=Ch))
    return g.save(path)
if __name__ == '__main__':
    sk = Skel('Male_Adult_04'); C,M = all_clips(sk); z = grab('Male_Adult_04','body',sk); sole = soles(z,sk); info = {}
    for n,k in C.items():
        y = ground(k,sole)
        if n in ('idle','talk','cheer','phone'): k.hips[:,1] -= ndi.gaussian_filter1d(y,2)
        elif n == 'hit':
            K = sk.fk(k.q,k.hips)@np.linalg.inv(sk.rest); p = np.c_[z['P'],np.ones(len(z['P']))][::7]; Wt = z['W'][::7]; ym = np.array([(np.einsum('vj,jab->vab',Wt,K[t])@p[...,None])[:,1,0].min() for t in range(len(K))]); k.hips[:,1] -= ndi.gaussian_filter1d(ym,1.5)
        elif n in ('walk','run','scared','sit'): k.hips[:,1] -= y.min()
        else: print(f'  {n}: lowest sole {y.min():.3f} .. {y.max():.3f}')
        T = len(k.q); info[n] = dict(speed=round(float(getattr(k,'speed',0)),3),loop=n in LOOP,duration=round(getattr(k,'D',(T-1)/30),3))
        for a,v in M.get(n,{}).items():
            if a != 'loop': info[n][a] = np.round(v,3).tolist() if isinstance(v,(np.ndarray,list)) else v
        if hasattr(k,'hipsOffset'): info[n]['hips'] = np.round(k.hipsOffset,3).tolist()
        if n in ('walk','run'): print(n,'slip m/s',slip(sk,k,sole))
        sg = np.where((k.q[0]*k.q[-1]).sum(-1,keepdims=True)<0,-1,1); v = np.abs(np.diff(k.q,axis=0)).max(); lp = np.abs(k.q[0]-sg*k.q[-1]).max() if n in LOOP else 0
        if v > .45 or lp > .02: print('  jump in curve',n,round(float(v),2),'loop gap',round(float(lp),3), sk.names[int(np.abs(np.diff(k.q,axis=0)).max((0,2)).argmax())])
    size = write(os.path.join(OUT,'anims.glb'),sk,C); p = os.path.join(OUT,'characters.json'); J = json.load(open(p)); g_ = grip(sk,C)
    J.update(clipsFrom='anims',clips=info,anims=dict(file='anims.glb',bytes=size),grip=dict(pos=g_['aim_rifle']['pos'],rot=g_['aim_rifle']['rot']),grips=g_); json.dump(J,open(p+'.tmp','w'),indent=1); os.replace(p+'.tmp',p); print('anims.glb',round(size/1e6,2),'MB',{n:v['duration'] for n,v in info.items()}); print(json.dumps(g_))
