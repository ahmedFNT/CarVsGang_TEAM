"""Step 2 library: assemble cast members (run cast.py for all of them); original text: five cast members from the cached Rocketbox data and write GLBs + characters.json.
usage: python3 build.py [name ...]"""
import numpy as np, sys, os, glob, json
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
from anim import *
from glb import GLB
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')
MORPHS = dict(blink=['AK_09_EyeBlinkLeft','AK_10_EyeBlinkRight'], jawOpen=['AK_25_JawOpen'], mouthO=['AA_VI_13_O'], smile=['AK_44_MouthSmileLeft','AK_45_MouthSmileRight'], brow=['AK_01_BrowDownLeft','AK_02_BrowDownRight'])
RUST, PLUM = (146,60,24), (64,30,74)
SOLE = [('LeftFoot',None),('RightFoot',None),('LeftToeBase',None),('RightToeBase',None)]

# ---------------- textures ----------------
def tga(av, key, mode='RGB'):
    f = glob.glob(f"{np.load(f'{CACHE}/av_{av}.npz')['tex']}/*{key}.tga"); return Image.open(f[0]).convert(mode)
def arr(im): return np.asarray(im).astype(np.float32)/255
def img(a): return Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1'))
def lum(a): return a[...,:3]@np.array([.299,.587,.114],np.float32)
def box(shape, *rs):
    """union of rectangles in 0..1 texture coordinates (x0,y0,x1,y1), y down"""
    m = np.zeros(shape[:2], bool); h,w = m.shape
    for x0,y0,x1,y1 in rs: m[int(y0*h):int(y1*h), int(x0*w):int(x1*w)] = True
    return m
def soft(m, r=1.5): return ndi.gaussian_filter(m.astype(np.float32), r)[...,None]
def recolor(a, m, rgb, g=1., keep=0., hi=2.2, ref=None):
    """repaint masked cloth: target colour x normalised luminance, so folds and stitches stay"""
    if not m.any(): return a
    L = lum(a); L = np.clip(L/(ref or np.median(L[m])), 0, hi)**g; t = np.array(rgb,np.float32)/255
    n = np.clip(L[...,None]*t, 0, 1); w = soft(m); return a*(1-w*(1-keep)) + n*w*(1-keep)
def tone(a, m, src, dst):
    """shift skin so its median matches the cast member's tone"""
    w = soft(m, 3); return a*(1-w) + np.clip(a*(np.array(dst)/255/src),0,1)*w

# ---------------- geometry ----------------
def grab(av, part, sk):
    z = np.load(f'{CACHE}/av_{av}.npz'); mi = [i for i,m in enumerate(z['mats']) if str(m).endswith(part)]
    if not mi: return None
    t = z['tri'][z['mat'] == mi[0]]; c = t.ravel(); v = z['lv'][c]
    w = np.zeros((len(z['P']), len(sk.names)), np.float32)
    for k,f in enumerate(sk.fold): w[:,f] += z['w'][:,k]
    M = np.stack([sum(z['key_'+k] for k in ks) for ks in MORPHS.values()], 1)[v]
    uv = np.c_[z['uv'][c][:,0], 1-z['uv'][c][:,1]]
    return dict(P=z['P'][v], N=z['ln'][c].astype(float), uv=uv, W=w[v], M=M, T=np.arange(len(c)).reshape(-1,3))
def join(*ms):
    ms = [m for m in ms if m is not None]; o = 0; T = []
    for m in ms: T.append(m['T']+o); o += len(m['P'])
    r = {k:np.concatenate([m[k] for m in ms]) for k in ('P','N','uv','W','M')}; r['T'] = np.concatenate(T); return r
def drop(m, *rs):
    """remove faces whose UV centre lies in the given rectangles"""
    c = m['uv'][m['T']].mean(1); k = np.ones(len(c), bool)
    for x0,y0,x1,y1 in rs: k &= ~((c[:,0]>x0)&(c[:,0]<x1)&(c[:,1]>y0)&(c[:,1]<y1))
    m['T'] = m['T'][k]; return m
def weld(m):
    k = np.round(np.c_[m['P']*2e4, m['uv']*8192, m['N']*60]).astype(np.int64); _,i,inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    for q in ('P','N','uv','W','M'): m[q] = m[q][i]
    T = inv.ravel()[m['T']]; m['T'] = T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; u,inv = np.unique(m['T'], return_inverse=True)
    for q in ('P','N','uv','W','M'): m[q] = m[q][u]
    m['T'] = inv.reshape(-1,3); return m
def posid(P): return np.unique(np.round(P*2e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
def areanormals(P, T, pid):
    n = np.cross(P[T[:,1]]-P[T[:,0]], P[T[:,2]]-P[T[:,0]]); N = np.zeros((pid.max()+1,3))
    for k in range(3): np.add.at(N, pid[T[:,k]], n)
    N = N[pid]; return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def reshape(m, fn, sk):
    """apply a vertex offset field and turn the authored normals with it"""
    pid = posid(m['P']); a = areanormals(m['P'], m['T'], pid); m['P'] = m['P'] + fn(m['P'], a, lambda *b: m['W'][:,[sk.i[x] for x in b]].sum(1))
    b = areanormals(m['P'], m['T'], pid); m['N'] = m['N']+b-a; m['N'] /= np.linalg.norm(m['N'],axis=1,keepdims=True); return m
def tess(m, tol):
    """adaptive Phong tessellation: split only edges whose curved midpoint leaves the flat edge by > tol metres"""
    P,N,T = m['P'],m['N'],m['T']; pid = posid(P); S = np.zeros((pid.max()+1,3)); np.add.at(S,pid,N); S = (S/(np.linalg.norm(S,axis=1,keepdims=True)+1e-9))[pid]
    e = np.sort(np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]],1); E,inv = np.unique(e,axis=0,return_inverse=True); inv = inv.ravel().reshape(3,-1).T
    a,b = E.T; mid = (P[a]+P[b])/2; pa = mid-((mid-P[a])*S[a]).sum(1,keepdims=True)*S[a]; pb = mid-((mid-P[b])*S[b]).sum(1,keepdims=True)*S[b]
    d = .75*((pa+pb)/2-mid); L = np.linalg.norm(P[a]-P[b],axis=1); dl = np.linalg.norm(d,axis=1); d *= np.minimum(1,.12*L/(dl+1e-9))[:,None]
    crease = (S[a]*S[b]).sum(1) < .2; d[crease] = 0; go = (np.linalg.norm(d,axis=1) > tol)
    pe = np.sort(np.c_[pid[a],pid[b]],1); _,g = np.unique(pe,axis=0,return_inverse=True); g = g.ravel(); any_ = np.zeros(g.max()+1,bool); np.logical_or.at(any_,g,go); go = any_[g]
    mean = np.zeros((g.max()+1,3)); cnt = np.bincount(g); np.add.at(mean,g,d); d = (mean/cnt[:,None])[g]
    ni = np.full(len(E),-1); ni[go] = len(P)+np.arange(go.sum()); s = np.where(go)[0]; a,b = a[s],b[s]
    for q in ('N','uv','W','M'): m[q] = np.concatenate([m[q],(m[q][a]+m[q][b])/2])
    m['P'] = np.concatenate([P,(P[a]+P[b])/2+d[s]]); m['N'] /= np.linalg.norm(m['N'],axis=1,keepdims=True)+1e-12
    out = []
    for (x,y,z),i in zip(T,inv):
        p,q,r = ni[i[0]],ni[i[1]],ni[i[2]]; n = int(p>=0)+int(q>=0)+int(r>=0)
        if n == 0: out.append((x,y,z)); continue
        if n == 3: out += [(x,p,r),(p,y,q),(r,q,z),(p,q,r)]; continue
        while not (p >= 0 and (n == 1 or q >= 0)): x,y,z,p,q,r = y,z,x,q,r,p
        out += [(x,p,z),(p,y,z)] if n == 1 else [(p,y,q),(x,p,q),(x,q,z)]
    m['T'] = np.array(out); return m
def skirt(m, sk):
    """continue the cut neck down inside the collar so no gap shows"""
    T = m['T']; pid = posid(m['P']); e = np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; k = np.sort(pid[e],1); _,i,n = np.unique(k,axis=0,return_index=True,return_counts=True); e = e[i[n==1]]; y0 = sk.rest[sk.i['Neck'],1,3]
    e = e[(m['P'][e][:,:,1] < y0+.09).all(1)]; v,inv = np.unique(e,return_inverse=True); inv = inv.reshape(-1,2); base = len(m['P']); c = m['P'][v].mean(0); P = m['P'][v]; Q = c+(P-c)*[.97,1,.97]-[0,.075,0]
    for q in ('N','uv','W','M'): m[q] = np.concatenate([m[q],m[q][v]])
    m['P'] = np.concatenate([m['P'],Q]); a,b = e.T; A,B = base+inv[:,0],base+inv[:,1]; m['T'] = np.concatenate([T,np.c_[b,a,A],np.c_[b,A,B]])
def tube(pts, r, bone, sk, seg=6, closed=False, uvp=(.5,.5)):
    pts = np.array(pts,float); n = len(pts); t = np.roll(pts,-1,0)-np.roll(pts,1,0) if closed else np.gradient(pts,axis=0); t /= np.linalg.norm(t,axis=1,keepdims=True)
    u = np.cross(t,[0,1,.13]); u /= np.linalg.norm(u,axis=1,keepdims=True)+1e-9; v = np.cross(t,u); a = np.arange(seg)/seg*2*np.pi
    N = (u[:,None]*np.cos(a)[None,:,None]+v[:,None]*np.sin(a)[None,:,None]); P = pts[:,None]+N*r; T = []
    for i in range(n if closed else n-1):
        for k in range(seg): A,B,C_,D = i*seg+k, i*seg+(k+1)%seg, ((i+1)%n)*seg+k, ((i+1)%n)*seg+(k+1)%seg; T += [(A,B,C_),(B,D,C_)]
    return solid(P.reshape(-1,3), N.reshape(-1,3), T, bone, sk, uvp)
def solid(P, N, T, bone, sk, uvp=(.5,.5)):
    W = np.zeros((len(P),len(sk.names)),np.float32); W[:,sk.i[bone]] = 1; T = np.array(T); P = np.array(P); N = np.array(N)
    f = np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); bad = (f*N[T].mean(1)).sum(1) < 0; T[bad] = T[bad][:,::-1]
    return dict(P=P,N=N,uv=np.tile(uvp,(len(P),1)).astype(float),W=W,M=np.zeros((len(P),len(MORPHS),3)),T=T)
def glasses(sk, eyes, head, r=1., thick=1., bar=True, wide=1., tall=1.):
    """aviator-ish frame fitted to the eye bones: returns (frame, lenses)"""
    ex,ey,ez = eyes; cz = ez+.026; fr = []; le = []; a = np.linspace(0,2*np.pi,28,endpoint=False)
    for s in (1,-1):
        sx = np.sign(np.cos(a))*np.abs(np.cos(a))**.8*.0275*wide; sy = np.sign(np.sin(a))*np.abs(np.sin(a))**.85*.0205*tall; sy = np.where(sy<0,sy*1.12,sy)
        rim = np.c_[s*(ex+.002)+sx, ey-.003+sy, cz-.10*np.abs(s*(ex+.002)+sx)**1.35]; fr.append(tube(rim,.0011*thick,'Head',sk,closed=True))
        c = rim.mean(0)+[0,0,.0025]; P = np.r_[[c],rim]; N = P-(c-[0,0,.09]); N /= np.linalg.norm(N,axis=1,keepdims=True); le.append(solid(P,N,[(0,i+1,(i+1)%28+1) for i in range(28)],'Head',sk))
        o = rim[np.argmax(s*rim[:,0])]; w = head['w']; fr.append(tube([o,[o[0]+s*.004,o[1]+.002,o[2]-.006],[o[0]+(s*w-o[0])*.75,o[1]+.003,o[2]-.030],[s*w,o[1]+.003,o[2]-.055],[s*(w+.001),o[1]+.003,head['ear']],[s*w,o[1]-.02,head['ear']-.022]],.0013*(1+(thick-1)*.6),'Head',sk))
    fr.append(tube([[-.0105,ey+.004,cz-.0005],[0,ey+.0075,cz+.001],[.0105,ey+.004,cz-.0005]],.0012*thick,'Head',sk)); bar and fr.append(tube([[-.013,ey+.0135,cz-.0005],[0,ey+.0145,cz+.0005],[.013,ey+.0135,cz-.0005]],.001,'Head',sk))
    return join(*fr), join(*le)

def tshirt(sk, shirt, neck, uvr, nx=25, ny=25):
    """plain crew-neck panel that fills the jacket opening, following the original shirt front and clear of the neck"""
    A = lambda x,y: np.c_[np.ones_like(x),x*x,y,y*y]; k = np.linalg.lstsq(A(shirt[:,0],shirt[:,1]-1.4),shirt[:,2],rcond=None)[0]; u,v = np.meshgrid(np.linspace(-1,1,nx),np.linspace(0,1,ny)); half = .030+.036*v; x = u*half; y = 1.315+v*(1.478+.034*np.abs(u)**2-1.315); z = A(x.ravel(),y.ravel()-1.4)@k
    f = neck[neck[:,2]>0]
    for i,(a,b) in enumerate(zip(x.ravel(),y.ravel())):
        q = f[np.hypot(f[:,0]-a,f[:,1]-b)<.014]
        if len(q): z[i] = max(z[i], q[:,2].max()+.002)
    z = ndi.gaussian_filter(z.reshape(ny,nx),1.,mode='nearest'); P = np.c_[x.ravel(),y.ravel(),z.ravel()]; T = [t for j in range(ny-1) for i in range(nx-1) for a in [j*nx+i] for t in ((a,a+1,a+nx),(a+1,a+nx+1,a+nx))]
    N = areanormals(P,np.array(T),np.arange(len(P))); m = solid(P,N,T,'Spine2',sk); m['uv'] = np.c_[uvr[0]+.01+(u.ravel()+1)/2*(uvr[2]-uvr[0]-.02), uvr[3]-.01-v.ravel()*(uvr[3]-uvr[1]-.02)]
    rib = tube(P[-nx:]+[0,0,.0005],.0042,'Spine2',sk,seg=8); rib['uv'] = np.c_[uvr[0]+.02+np.repeat(np.arange(nx),8)/nx*.06, uvr[1]+.02+np.tile(np.arange(8),nx)*.003]
    return join(m,rib)
# ---------------- cast ----------------
def skin_med(a, r): b = a[box(a.shape,r)]; return np.median(b,0)
FACE = (.42,.36,.58,.40)      # cheeks/upper lip strip in every Rocketbox head texture
def head_tex(av, skin, hair=None, thr=.30):
    a = arr(tga(av,'head_color')); a = a*1.0; src = skin_med(a,(.34,.33,.42,.38)); L = lum(a); s = (a[...,0]-a[...,2])
    m = ndi.gaussian_filter(((L>thr)&(s>.08*thr/.30)).astype(np.float32),4)>.5; m &= ~box(a.shape,(0,.62,.36,1))
    e = soft(box(a.shape,(.2,.84,.35,1)),2); a = a*(1-.2*e); return tone(a,m,src,skin)
def hands(a, rects, skin, thr=.3):
    L = lum(a); m = box(a.shape,*rects)&(L>thr); src = np.median(a[m],0); return tone(a,m,src,np.array(skin)*1.0)
def slick(h, rgb, seed=3):
    """combed-back thinning hair: one continuous painted cap, strands radiate from the face centre in UV space"""
    rng = np.random.default_rng(seed); S = h.shape[0]; y,x = np.mgrid[:S,:S].astype(np.float32)/S; L = ndi.gaussian_filter(lum(h),3); dx = np.abs(x-.5)
    rad = np.hypot(x-.5,y-.42); th = np.arctan2(dx,.42-y)
    def noise(nt, nr): n = ndi.gaussian_filter1d(rng.standard_normal((nr,nt)).astype(np.float32),1.2,axis=0); n /= n.std(); return ndi.map_coordinates(n,[rad/.75*(nr-1),(th/np.pi*.5+.5)*(nt-1)],order=1,mode='nearest')
    fine,mid,big = noise(2600,14),noise(700,9),noise(120,6)
    line = .160-.050*np.exp(-((dx-.115)/.040)**2)+.16*np.clip((dx-.16)/.05,0,1)**1.5; top = np.clip((line-y+.006*mid+.005*fine)/.018,0,1)*(y<.30)*(dx<.24)
    side = np.clip((.55-L)/.22,0,1)*np.clip((.42-y)/.03,0,1)*np.clip((dx-.175)/.02,0,1); crown = np.clip((dx-.19)/.03,0,1)*np.clip((.20-y)/.05,0,1)
    cov = ndi.gaussian_filter(np.maximum.reduce([top*np.clip(.86+.07*fine,0,1),side,crown*.95]),.8)[...,None]
    v = np.clip(1+.17*fine+.13*mid+.10*big,.45,1.6)[...,None]; return h*(1-cov)+np.clip(v*np.array(rgb,np.float32)/255,0,1)*cov
def stubble(h, a, seed=5):
    """short dark growth on jaw, chin and lip"""
    S = h.shape[0]; y,x = np.mgrid[:S,:S].astype(np.float32)/S; n = ndi.gaussian_filter(np.random.default_rng(seed).standard_normal((S,S)).astype(np.float32),.9); n /= n.std(); d = np.abs(x-.5)
    jaw = np.clip((y-.395+.05*np.clip((d-.08)/.1,0,1))/.03,0,1)*np.clip((.515-y)/.04,0,1)*np.clip((.225-d)/.04,0,1); lip = np.exp(-((y-.377)/.009)**2)*np.clip((.055-d)/.012,0,1)
    m = ndi.gaussian_filter(np.maximum(jaw,lip),6)*a; return h*(1-(m*(.45+.28*np.clip(n,-1.4,1.8)))[...,None]*np.array([.85,.95,1.],np.float32))
def eyes(h, rgb):
    """re-tint the painted iris"""
    S = h.shape[0]; y,x = np.mgrid[:S,:S]/S; cx,cy = .262,.932; w = np.clip((.0195-np.hypot(x-cx,y-cy))/.004,0,1)[...,None]; return h*(1-w)+np.clip(lum(h)[...,None]*1.35*np.array(rgb,np.float32)/255,0,1)*w
def cast_boss():
    sk = Skel('Business_Male_02'); skin = (214,152,124); b = arr(tga('Business_Male_02','body_color')); L = lum(b); sh = b.shape
    hr = [(0,.815,.25,1),(.75,.815,1,1)]; shoes = box(sh,(.235,.70,.302,1),(.235,.85,.40,1),(.60,.85,.765,1),(.698,.70,.765,1))&(b[...,2]<b[...,0]+.012); white = [(.285,.12,.36,.33),(.64,.12,.715,.33)]
    wm = ndi.binary_closing(box(sh,*white,(0,0,.001,.001))&((b[...,0]-b[...,2]>.015)|(L>.27)),iterations=3); suit = ndi.binary_closing((L>.02)&~box(sh,*hr)&~shoes&~wm,iterations=2)
    b = recolor(b,suit,(60,24,64),.9,hi=2.6); b = recolor(b,wm,(232,231,228),.35,hi=1.15); b = hands(b,hr,skin)
    full = grab('Business_Male_02','body',sk); head = grab('Male_Adult_14','head',sk); tee = (.43,.895,.59,.98)
    c = full['uv'][full['T']].mean(1); sel = full['T'][(np.abs(c[:,0]-.5)<.053)&(c[:,1]>.425)&(c[:,1]<.58)&(full['P'][full['T']].mean(1)[:,2]>.03)&(L[(c[:,1]*sh[0]).astype(int),(c[:,0]*sh[1]).astype(int)]>.2)]
    cu = full['uv'][full['T']]; Lt = np.mean([L[(np.clip(p[:,1],0,.999)*sh[0]).astype(int),(np.clip(p[:,0],0,.999)*sh[1]).astype(int)] for p in [cu.mean(1)]+[cu.mean(1)*.4+cu[:,i]*.6 for i in range(3)]],0); m0 = cu.mean(1)
    full['T'] = full['T'][~((Lt>.32)&(m0[:,1]>.40)&(m0[:,1]<.63)&(((m0[:,0]>.25)&(m0[:,0]<.375))|((m0[:,0]>.625)&(m0[:,0]<.75))))]; body = drop(full,(.34,.855,.64,1)); keep = {tuple(t) for t in sel.tolist()}; body['T'] = np.array([t for t in body['T'].tolist() if tuple(t) not in keep]); body = join(body, tshirt(sk, full['P'][np.unique(sel)], head['P'], tee)); b[box(sh,tee)] = np.array([.90,.895,.88])
    h = slick(head_tex('Male_Adult_14',skin),(158,124,80))
    def shape(P,N,w):   # soft middle, heavier jowl
        g = np.exp(-((P[:,1]-1.08)/.15)**2)*np.clip((P[:,2]+.03)/.12,0,1)*w('Spine','Spine1','Spine2','Hips'); s = np.exp(-((P[:,1]-1.05)/.16)**2)*w('Spine','Spine1','Hips')
        o = np.zeros_like(P); o[:,2] += .055*g; o[:,0] += P[:,0]*.10*s; j = np.exp(-((P[:,1]-1.585)/.03)**2)*np.exp(-((P[:,2]-.055)/.05)**2); o += N*(.005*j)[:,None]; return o
    return dict(sk=sk, body=body, head=head, hair=None, btex=b, htex=h, flat=[tee], bn='Business_Male_02', hn='Male_Adult_14', shape=shape, glasses=True,
        rough=dict(base=.47,zones=[(box(sh,*hr),.55),(shoes,.3),(wm,.85)]), height=1.79, clips='m')
def cast_gang_a():
    sk = Skel('Male_Adult_10'); skin = (206,154,114); b = arr(tga('Male_Adult_10','body_color')); L = lum(b); sh = b.shape
    red = ndi.binary_closing((b[...,0]>2.*b[...,2])&(b[...,0]>2.*b[...,1])&(L>.02)&~box(sh,(0,.83,.24,1),(.76,.83,1,1)),iterations=2); b = recolor(b,red,PLUM,.95); b = hands(b,[(0,.83,.23,1),(.77,.83,1,1)],skin)
    return dict(sk=sk, body=grab('Male_Adult_10','body',sk), head=grab('Male_Adult_10','head',sk), hair=grab('Male_Adult_10','opacity',sk), btex=b, htex=head_tex('Male_Adult_10',skin), bn='Male_Adult_10', hn='Male_Adult_10',
        rough=dict(base=.62,zones=[(box(sh,(0,.83,.24,1),(.76,.83,1,1)),.55)]), height=1.79, clips='m')
def cast_gang_b():
    sk = Skel('Male_Adult_20'); skin = (218,164,138); b = arr(tga('Male_Adult_20','body_color')); L = lum(b); sh = b.shape
    hr = [(0,.70,.215,1),(.785,.70,1,1)]; br = (box(sh,(.32,0,.69,.80),(.28,.76,.74,1),(0,.43,.32,.71),(.68,.43,1,.71)))&(L>.015)&(b[...,0]>b[...,2]*1.15)&~(box(sh,*hr)&(L>.32)); br = ndi.binary_closing(br,iterations=4); b = recolor(b,br,(76,36,88),.95); b = hands(b,hr,skin)
    def shape(P,N,w):
        o = N*(.012*w('Spine1','Spine2','LeftArm','RightArm','Spine')+.008*w('LeftForeArm','RightForeArm','LeftUpLeg','RightUpLeg','LeftShoulder','RightShoulder','Hips'))[:,None]; return o*np.clip((1.52-P[:,1])/.07,0,1)[:,None]
    return dict(sk=sk, body=grab('Male_Adult_20','body',sk), head=grab('Male_Adult_16','head',sk), hair=None, btex=b, htex=head_tex('Male_Adult_16',skin), bn='Male_Adult_20', hn='Male_Adult_16', shape=shape,
        rough=dict(base=.88,zones=[(box(sh,*hr),.55)]), height=1.76, clips='m')
CAST = dict(boss=cast_boss, gang_a=cast_gang_a, gang_b=cast_gang_b)

# ---------------- clips ----------------
def ik_arm(sk, q, hips, S, target, pole):
    """analytic two-bone IK applied to every frame"""
    W = sk.fk(q,hips); a,f,h = (sk.i[S+x] for x in('Arm','ForeArm','Hand')); sh = W[:,a,:3,3]; l1 = np.linalg.norm(sk.local[f,:3,3]); l2 = np.linalg.norm(sk.local[h,:3,3])
    d = target-sh; D = np.clip(np.linalg.norm(d,axis=1),.05,(l1+l2)*.995); u = d/np.linalg.norm(d,axis=1,keepdims=True); p = pole-(u@pole)[:,None]*u; p /= np.linalg.norm(p,axis=1,keepdims=True)
    c = (l1*l1+D*D-l2*l2)/(2*l1*D); el = sh+u*(l1*c)[:,None]+p*(l1*np.sqrt(np.maximum(0,1-c*c)))[:,None]; hw = sh+u*D[:,None]; X = W.copy()
    for t in range(len(q)):
        A = rot_between(W[t,f,:3,3]-sh[t], el[t]-sh[t]); X[t,a,:3,:3] = A@W[t,a,:3,:3]; B = rot_between(A@(W[t,h,:3,3]-W[t,f,:3,3]), hw[t]-el[t]); X[t,f,:3,:3] = B@A@W[t,f,:3,:3]; X[t,h,:3,:3] = B@A@W[t,h,:3,:3]
    q2 = from_world(sk,X); r = q.copy(); r[:,[a,f]] = q2[:,[a,f]]; return r
def make_clips(sk, g):
    rb = lambda n: rocketbox(sk,n); C = {}; idle = rb('f_idle_breathe_01' if g=='f' else 'm_idle_breathe_01'); C['idle'] = close(idle)
    rest0 = C['idle'].q[0]; h0 = C['idle'].hips[0]
    def inplace(c, speed=True):
        T = len(c.q); tr = c.hips[-1]-c.hips[0]; c.hips = c.hips-np.linspace(0,1,T)[:,None]*tr*[1,0,1]; c.hips[:,[0,2]] -= c.hips[:,[0,2]].mean(0); d = close(c); d.speed = tr[2]/((T-1)/30); return d
    C['walk'] = inplace(rb('f_walk_neutral_02' if g=='f' else 'm_walk_neutral_02')); C['run'] = inplace(rb('f_run_fast_01' if g=='f' else 'm_run_fast_01'))
    for out,n,lo,hi in (('talk','f_gestic_talk_neutral_01' if g=='f' else 'm_gestic_talk_neutral_01',150,240),('cheer','f_cheer_02' if g=='f' else 'm_cheer_04',70,130)):
        c = rb(n); e,a,b = best_loop(c,lo,hi)
        if out=='cheer':   # keep the part with raised hands
            W = c.sk.fk(c.q,c.hips); hy = W[:,[sk.i['LeftHand'],sk.i['RightHand']],1,3].mean(1); X = W[:,:,:3,3].reshape(len(W),-1); best=(1e9,)
            for a_ in range(8,len(X)-lo,2):
                for b_ in range(a_+lo,min(a_+hi,len(X)),2):
                    s = np.abs(X[a_]-X[b_]).mean()-.12*hy[a_:b_].mean()
                    if s < best[0]: best=(s,a_,b_)
            _,a,b = best
        C[out] = loop(c,a,b); C[out].hips[:,[0,2]] -= C[out].hips[:,[0,2]].mean(0)-h0[[0,2]]*0
    def ends(c, k_in, k_out):   # ease one-shot clips from and to the idle pose
        T = len(c.q); c.hips[:,[0,2]] = 0; H = np.r_[0,h0[1],0]
        for t in range(T):
            w = min(1, t/max(k_in,1)) if k_in else 1; w = min(w,(T-1-t)/k_out) if k_out else w; w = w*w*(3-2*w); c.q[t] = slerp(rest0,c.q[t],w); c.hips[t] = H*(1-w)+c.hips[t]*w
        return c
    C['hit'] = ends(cmu(sk,'90_18',17/30,46/30,rest0),4,0)
    sit = loop(rb('f_sit_chair_breathe_01' if g=='f' else 'm_sit_chair_breathe_01'),20,110); sit.hips[:,[0,2]] -= sit.hips[:,[0,2]].mean(0); H = sit.hips.mean(0); t = np.arange(len(sit.q))/(len(sit.q)-1)*2*np.pi; q = sit.q
    st = .10*np.sin(t)+.04*np.sin(2*t); wc = H+[0,.30,.40]; wr = .175
    for S,s in (('Left',1),('Right',-1)):
        ang = np.pi/2-s*1.25+0*t; ang = ang+st; ax = np.c_[np.cos(ang)*wr, np.sin(ang)*wr*.93, -np.sin(ang)*wr*-.36]; q = ik_arm(sk,q,sit.hips,S,wc+ax+[0,-.01,-.055],np.array([s*.55,-1.,-.1]))
        W = sk.fk(q,sit.hips); X = W.copy(); h = sk.i[S+'Hand']; m = sk.i[S+'HandMiddle1']; ix = sk.i[S+'HandIndex1']; pk = sk.i[S+'HandPinky1']
        for k in range(len(q)):   # palm onto the rim: fingers forward/up, back of hand out
            f0 = W[k,m,:3,3]-W[k,h,:3,3]; f0 /= np.linalg.norm(f0); a0 = W[k,ix,:3,3]-W[k,pk,:3,3]; a0 -= f0*(a0@f0); a0 /= np.linalg.norm(a0)
            f1 = np.array([-s*.42,.42,.80]); f1 /= np.linalg.norm(f1); a1 = np.array([-s*.25,1.,-.25]); a1 -= f1*(a1@f1); a1 /= np.linalg.norm(a1)
            X[k,h,:3,:3] = np.c_[f1,a1,np.cross(f1,a1)]@np.c_[f0,a0,np.cross(f0,a0)].T@W[k,h,:3,:3]
        q = q.copy(); q[:,h] = from_world(sk,X)[:,h]
        W = sk.fk(q[:1],sit.hips[:1])[0]
        for f in ('Index','Middle','Ring','Pinky'):   # curl round the rim
            for n,an in (('1',.55),('2',.95),('3',.6)):
                j = sk.i[S+'Hand'+f+n]; base = rest0[j]; axw = W[ix,:3,3]-W[pk,:3,3]; axw /= np.linalg.norm(axw); axl = W[j,:3,:3].T@axw
                q[:,j] = (R.from_quat(base)*R.from_rotvec(axl*an*(-s))).as_quat()
    C['drive'] = Clip(sk,fix(q),sit.hips); C['drive'].hipsOffset = H
    for n in C:
        if not hasattr(C[n],'speed'): C[n].speed = 0
    return C
def face_tracks(name, T, g):
    """morph weights per frame, columns in MORPHS order"""
    rng = np.random.default_rng(abs(hash_(name+g))); t = np.arange(T)/30; w = np.zeros((T,len(MORPHS))); k = list(MORPHS).index; D = T/30
    def blink(at): w[:,k('blink')] = np.maximum(w[:,k('blink')], np.clip(1-np.abs(t-at)/.085,0,1)**.7)
    for at in {'idle':[1.3],'walk':[.7],'talk':[.9,2.6,4.4,6.2],'cheer':[1.1,2.7],'drive':[1.6],'punch':[.75],'jump':[1.0]}.get(name,[]):
        if at < D-.12: blink(at)
    if name == 'talk':
        x = .5+.5*np.sin(2*np.pi*4.1*t+1.1*np.sin(2*np.pi*.7*t)); ph = np.clip(np.sin(2*np.pi*round(D*.45)/D*t)*2+1.2,0,1); env = np.clip(np.minimum(t,D-t)/.2,0,1)*ph; w[:,k('jawOpen')] = .34*x**1.5*env*(.7+.3*np.sin(2*np.pi*1.3*t)); w[:,k('mouthO')] = .45*np.clip(np.sin(2*np.pi*1.9*t),0,1)*env; w[:,k('smile')] = .15
    if name == 'cheer': w[:,k('smile')] = .75; w[:,k('jawOpen')] = .28+.10*np.sin(2*np.pi*round(D)/D*t)
    if name in ('punch','run'): w[:,k('brow')] = .7 if name=='punch' else .35; w[:,k('jawOpen')] = .08
    if name == 'hit': e = np.clip(t/.15,0,1); w[:,k('blink')] = np.clip((t-.35)/.25,0,1)*.92; w[:,k('jawOpen')] = .35*e*(1-.55*np.clip((t-.5)/.4,0,1)); w[:,k('brow')] = .6*e
    if name in ('punch','jump'): w *= np.clip(np.minimum(t,D-1/30-t)/.12,0,1)[:,None]
    return w
def hash_(s): return sum((i+1)*ord(c) for i,c in enumerate(s))

# ---------------- write ----------------
def rough_map(spec, r):
    s = lum(arr(spec)); base = np.full(s.shape, r['base'], np.float32)
    for m,v in r['zones']: base[m] = v
    base = ndi.gaussian_filter(base,1.5); d = s-ndi.gaussian_filter(s,25); return np.clip(base-1.3*d,.05,1)
def orm(r, size): z = np.zeros_like(r); return img(np.dstack([z+1,r,z])).resize((size,size),Image.LANCZOS)
def nrm(av, key, size, flat=()):
    a = arr(tga(av,key))*2-1; a[box(a.shape,*flat)] = (0,0,1); a = np.dstack([ndi.zoom(a[...,c],size/a.shape[0],order=1) for c in range(3)]) if a.shape[0] != size else a
    return img(a/(np.linalg.norm(a,axis=2,keepdims=True)+1e-6)*.5+.5)
def build(name):
    c = CAST[name](); Z = dict(dict(b=1536,h=1024,n=1024,q=82),**c.get('size',{})); sk = c['sk']; parts = [k for k in ('body','head','hair') if c.get(k) is not None]
    for k in parts:
        weld(c[k])
        if 'shape' in c: reshape(c[k],c['shape'],sk)
    c.get('glasses') or skirt(c['head'], sk); top = max(c[k]['P'][:,1].max() for k in parts); sc = c['height']/top
    tt = c.get('tess',(.0005,.00015)); body = tess(c['body'],tt[0]) if tt else c['body']; head = tess(c['head'],tt[1]) if tt else c['head']; hair = c.get('hair'); gl = None
    if c.get('glasses'):
        e = sk.rest[sk.i['LeftEye'],:3,3]; q = head['P']; near = q[(np.abs(q[:,1]-e[1])<.02)&(np.abs(q[:,2]-.02)<.03)]; gl = glasses(sk,(abs(e[0]),e[1],np.sort(q[(np.abs(np.abs(q[:,0])-abs(e[0]))<.012)&(np.abs(q[:,1]-e[1])<.012)][:,2])[-4:].mean()),dict(w=np.abs(q[(np.abs(q[:,1]-e[1])<.02)&(q[:,2]>.035)&(q[:,2]<.075)][:,0]).max()+.001,ear=.015),**(c['glasses'].get('shape',{}) if isinstance(c['glasses'],dict) else {}))
    g = GLB(); M = []
    def texd(f, size, q): return g.tex(f.resize((size,size),Image.LANCZOS) if f.size[0]!=size else f,q)
    h = c['htex']; sp = arr(tga(c['hn'],'head_specular')); L = lum(h); skinm = (L>.32); hr = np.where(skinm,.56,.62); ey = box(h.shape,(.2,.84,.35,1)); hr = np.where(ey,.12,hr); s = lum(sp); hr = np.where(ey,hr,np.clip(hr-1.1*(s-ndi.gaussian_filter(s,25)),.3,1))
    mb = g.mat(name='body',pbrMetallicRoughness=dict(baseColorTexture=texd(img(c['btex']),Z['b'],Z['q']),metallicRoughnessTexture=g.tex(orm(rough_map(tga(c['bn'],'body_specular'),c['rough']),Z['b']//2),80),metallicFactor=0),normalTexture=g.tex(nrm(c['bn'],'body_normal',Z['n'],c.get('flat',[])),84),doubleSided=True)
    mh = g.mat(name='head',pbrMetallicRoughness=dict(baseColorTexture=texd(img(h),Z['h'],Z['q']),metallicRoughnessTexture=g.tex(orm(hr,Z['h']//2),80),metallicFactor=0),normalTexture=g.tex(nrm(c['hn'],'head_normal',Z['h']//2),86))
    def prim(m, mat, morph):
        W = m['W']; o = np.argsort(-W,1)[:,:4]; w = np.take_along_axis(W,o,1); w = w/w.sum(1,keepdims=True); q = np.floor(w*255).astype(int); q[:,0] += 255-q.sum(1); o = np.where(q>0,o,0)
        a = dict(POSITION=g.acc((m['P']*sc).astype('f4'),mm=True,target=34962),NORMAL=g.acc(np.round(m['N']*127).astype('i1'),norm=True,target=34962),TEXCOORD_0=g.acc(m['uv'].astype('f4'),target=34962),JOINTS_0=g.acc(o.astype('u1'),target=34962),WEIGHTS_0=g.acc(q.astype('u1'),norm=True,target=34962)); g.ext('KHR_mesh_quantization')
        p = dict(attributes=a,indices=g.acc(m['T'].ravel().astype('u2' if len(m['P'])<65536 else 'u4'),target=34963),material=mat)
        if morph: p['targets'] = [dict(POSITION=g.sparse((m['M'][:,k]*sc).astype('f4'))) for k in range(len(MORPHS))]
        return p
    meshes = [dict(name='body',primitives=[prim(body,mb,False)])]
    face = [prim(head,mh,True)]
    if hair is not None:
        o = tga(c['hn'],'opacity_color','RGBA').resize((1024,1024),Image.LANCZOS); o = Image.merge('RGBA',[ch.point(lambda v,t=t:int(v*t)) for ch,t in zip(o.split()[:3],c.get('htint',(1,1,1)))]+[o.split()[3]]); hairp = prim(hair,g.mat(name='hair',pbrMetallicRoughness=dict(baseColorTexture=g.tex(o,88),metallicFactor=0,roughnessFactor=.6),alphaMode='MASK',alphaCutoff=.35,doubleSided=True),True)
    else: hairp = prim({k:(v[:3] if k!='T' else np.array([[0,1,2]])) for k,v in dict(head,P=head['P']*0+sk.rest[sk.i['Head'],:3,3]).items()},mh,True)   # empty stand-in so the shared face track always binds
    meshes.append(dict(name='face',primitives=face,weights=[0]*len(MORPHS),extras=dict(targetNames=list(MORPHS)))); meshes.append(dict(name='hair',primitives=[hairp],weights=[0]*len(MORPHS),extras=dict(targetNames=list(MORPHS))))
    if gl:
        G_ = c['glasses'] if isinstance(c['glasses'],dict) else {}; gm = g.mat(name='glasses_frame',pbrMetallicRoughness=dict(**dict(dict(baseColorFactor=[.75,.55,.25,1],metallicFactor=1,roughnessFactor=.25),**G_.get('frame',{})))); lm = g.mat(name='glasses_lens',pbrMetallicRoughness=dict(baseColorFactor=G_.get('lens',[.16,.05,.03,.62]),metallicFactor=0,roughnessFactor=.06),alphaMode='BLEND',doubleSided=True)
        meshes.append(dict(name='glasses',primitives=[prim(gl[0],gm,False),prim(gl[1],lm,False)]))
    ex = c['extras'](g,body,head,sk) if c.get('extras') else []
    if ex: meshes.append(dict(name='extras',primitives=[prim(m,mt,False) for m,mt in ex]))
    g.j['meshes'] = meshes; tris = int(sum(len(m['T']) for m in [body,head]+[m for m,_ in ex]+([hair] if hair is not None else [])+(list(gl) if gl else [])))
    # nodes: root > rig (scale = height, lifts the sole to the floor) > Hips...; skinned meshes beside it. Clips live in anims.glb
    root = g.node(name=name,children=[]); lift = sc*(-.0059/1.0-float(body['P'][body['W'][:,[sk.i[b] for b in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase')]].sum(1)>.6][:,1].min())); rig = g.node(name='rig',scale=[sc]*3,translation=[0,round(lift,5),0],children=[]); g.j['nodes'][root]['children'].append(rig); base = len(g.j['nodes'])
    for j,n in enumerate(sk.names): g.node(name=n,translation=sk.local[j,:3,3].tolist(),rotation=R.from_matrix(sk.local[j,:3,:3]).as_quat().tolist())
    for j,p in enumerate(sk.par): (g.j['nodes'][rig] if p < 0 else g.j['nodes'][base+p]).setdefault('children',[]).append(base+j)
    S = np.diag([sc,sc,sc,1.]); ib = np.linalg.inv(S@sk.rest).transpose(0,2,1).astype('f4'); g.j['skins'] = [dict(joints=[base+j for j in range(len(sk.names))],inverseBindMatrices=g.acc(ib),skeleton=base)]
    for i,m in enumerate(meshes): k = g.node(name=m['name'],mesh=i,skin=0); g.j['nodes'][root]['children'].append(k)
    g.j['scenes'][0]['nodes'] = [root]
    size = g.save(os.path.join(OUT,name+'.glb')); print(name,'tris',tris,'verts',len(body['P'])+len(head['P']),'MB',round(size/1e6,2),'floor',round(float(body['P'][:,1].min()),4))
    clips = json.load(open(os.path.join(OUT,'characters.json')))['clips']; ref = c['clips']
    return dict(height=c['height'],scale=round(sc,4),tris=tris,bytes=size,clips={n:dict(speed=round(clips[n]['speed']*sc,3),**({'hips':[round(x*sc,3) for x in clips[n]['hips']]} if 'hips' in clips[n] else {})) for n in ('walk','run','scared','swim','drive','sit') if n in clips})
def soles(body, sk):
    out = []
    for b in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase'):
        v = body['P'][body['W'][:,sk.i[b]]>.6]; v = v[v[:,1]<.03]; l = (np.c_[v,np.ones(len(v))]@np.linalg.inv(sk.rest[sk.i[b]]).T)[:,:3]; out += [(b,x) for x in l[::max(1,len(l)//25)]]
    return out
def slip(sk,k,sole):
    """mean horizontal error (m/s) of the foot point on the floor versus the stated speed"""
    W = sk.fk(k.q,k.hips); X = np.stack([W[:,sk.i[b],:3,:3]@p+W[:,sk.i[b],:3,3] for b,p in sole],1); v = np.gradient(X,1/30,axis=0)[1:-1]; y = X[1:-1,:,1]; i = y.argmin(1); a = np.arange(len(i)); low = y[a,i] < .012; return round(float(np.abs(v[a,i][low][:,2]+k.speed).mean()),2)
def main(names):
    p = os.path.join(OUT,'characters.json'); J = json.load(open(p)) if os.path.exists(p) else {}
    J.update(clipsFrom='anims', note='All clips are in anims.glb and fit every character. clips.* values are for a scale-1 skeleton; characters.<name>.clips has per-character speeds (m/s) and seat hips. grip is in RightHand bone space.', bones=dict(head='Head',handR='RightHand',handL='LeftHand',hips='Hips',spine='Spine2',armR='RightArm',armL='LeftArm'), morphs=dict(mesh='face',names=list(MORPHS))); J.setdefault('characters',{}); J['characters'].pop('nadia',None)
    for n in names or CAST: J['characters'][n] = build(n)
    order = ['nader','karim','idris','zaki','boss','gang_a','gang_b']+['civ_'+x for x in 'abcdefgh']; J['characters'] = {n:J['characters'][n] for n in order if n in J['characters']}; json.dump(J,open(p+'.tmp','w'),indent=1); os.replace(p+'.tmp',p)

if __name__ == '__main__': main(sys.argv[1:])
