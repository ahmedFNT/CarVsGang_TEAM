"""Version 2 cast: outfits, faces and civilians. usage: python3 cast.py [name ...]   (needs clips.py to have run once)"""

from build import *
import build as BM
from PIL import ImageDraw, ImageFont
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
# ---------------- texture helpers ----------------
def bake(m, V, S):
    """rasterise per-vertex values into UV space (nearest fill outside the islands)"""
    out = np.zeros((S,S,V.shape[1]),np.float32); cov = np.zeros((S,S),bool); uv = m['uv']*S-.5
    for t in m['T']:
        p = uv[t]; x0,y0 = np.maximum(np.floor(p.min(0)).astype(int)-1,0); x1,y1 = np.minimum(np.ceil(p.max(0)).astype(int)+2,S)
        if x1<=x0 or y1<=y0: continue
        d = (p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
        if abs(d) < 1e-9: continue
        X,Y = np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); a = ((p[1,1]-p[2,1])*(X-p[2,0])+(p[2,0]-p[1,0])*(Y-p[2,1]))/d; b = ((p[2,1]-p[0,1])*(X-p[2,0])+(p[0,0]-p[2,0])*(Y-p[2,1]))/d; c = 1-a-b
        k = (a>-.02)&(b>-.02)&(c>-.02); out[Y[k],X[k]] = a[k][:,None]*V[t[0]]+b[k][:,None]*V[t[1]]+c[k][:,None]*V[t[2]]; cov[Y[k],X[k]] = True
    i = ndi.distance_transform_edt(~cov,return_distances=False,return_indices=True); return out[i[0],i[1]], cov
def up(a, S): return ndi.zoom(a,(S/a.shape[0],S/a.shape[1])+(1,)*(a.ndim-2),order=1)
def ss(x, a, b): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def noise(S, sig, seed=0): n = ndi.gaussian_filter(np.random.default_rng(seed).standard_normal((S,S)).astype(np.float32),sig); return n/n.std()
def paint(a, w, rgb): w = w[...,None] if w.ndim == 2 else w; return a*(1-w)+np.array(rgb,np.float32)/255*w
def strands(P, seed, fx=900, fy=60):   # hair noise that runs mostly downwards, in 3-D so there are no seams
    rng = np.random.default_rng(seed); n = 0
    for k in range(5): d = rng.normal(size=3)*[1,.12,1]; n = n+np.sin(P@d*fx*(.6+.35*k)+rng.random()*6+2.2*np.sin(P@rng.normal(size=3)*fy))
    return n/2.2
def beard_mask(P, m):
    """full short beard growth, m = height of the mouth line"""
    x,y,z = np.moveaxis(P,-1,0); d = np.abs(x); top = m+.020+.036*ss(z,.018,.034)-.032*ss(z,.036,.066)-.010*ss(z,.066,.085); bot = m-.054+.036*ss(.062-z,0,.05)
    g_ = ss(top-y,-.003,.010)*ss(y,bot-.012,bot+.006)*ss(z,.002,.016); lips = np.exp(-(((y-m)/.0095)**4))*np.clip((.026-d)/.005,0,1)*(z>.06); return g_*(1-lips)*(1-.8*np.exp(-((y-m-.012)/.006)**2)*np.exp(-(d/.0035)**2)*(z>.06))
def beard(h, P, amount, m, seed=4, rgb=(26,19,16)):
    n = strands(P,seed); w = np.clip(beard_mask(P,m)*amount*(1.0+.17*n),0,.95); return h*(1-w[...,None])+np.array(rgb,np.float32)/255*(1+.28*n)[...,None]*w[...,None]
def grow(head, fn, amt):   # push hair or beard vertices out for real volume
    pid = posid(head['P']); w = fn(head['P']); d = head['N']*(w*amt)[:,None]; c = np.bincount(pid); 
    for k in range(3): d[:,k] = (np.bincount(pid,d[:,k])/c)[pid]
    head['P'] = head['P']+d; return head
def face_shape(head, nose=0, jaw=0, brow=0, cheek=0, chin=0, eyes=0):
    """original facial identity: gentle local offsets in metres on the library head"""
    P = head['P']; g_ = lambda c,s: np.exp(-(((P-np.array(c))/np.array(s))**2).sum(1)); o = np.zeros_like(P); sx = np.sign(P[:,0])
    o[:,2] += nose*g_((0,1.640,.125),(.016,.020,.03)); o[:,1] -= nose*.5*g_((0,1.635,.125),(.016,.014,.03)); o[:,0] += sx*jaw*(g_((.055,1.585,.03),(.03,.03,.05))+g_((-.055,1.585,.03),(.03,.03,.05))); o[:,2] += brow*g_((0,1.705,.10),(.05,.014,.03))
    o[:,0] += sx*cheek*(g_((.058,1.645,.06),(.02,.025,.035))+g_((-.058,1.645,.06),(.02,.025,.035))); o[:,1] -= chin*g_((0,1.555,.085),(.03,.022,.04)); o[:,2] += chin*.6*g_((0,1.560,.09),(.022,.018,.04)); head['P'] = P+o; return head
def frontz(m, X, Y):   # outermost surface height at (x,y), ignores the inside of the mouth
    P = m['P'][m['T']]; k = P[...,2].max(1)>.02; P = P[k]; o = np.full(X.shape,-1.)
    for i in np.ndindex(X.shape):
        x,y = X[i],Y[i]; q = P[(P[...,0].min(1)<=x)&(P[...,0].max(1)>=x)&(P[...,1].min(1)<=y)&(P[...,1].max(1)>=y)]
        if not len(q): continue
        A,B,C_ = q[:,0],q[:,1],q[:,2]; d = (B[:,1]-C_[:,1])*(A[:,0]-C_[:,0])+(C_[:,0]-B[:,0])*(A[:,1]-C_[:,1]); d = np.where(np.abs(d)<1e-12,1e-12,d); a = ((B[:,1]-C_[:,1])*(x-C_[:,0])+(C_[:,0]-B[:,0])*(y-C_[:,1]))/d; b = ((C_[:,1]-A[:,1])*(x-C_[:,0])+(A[:,0]-C_[:,0])*(y-C_[:,1]))/d; c = 1-a-b; ok = (a>-.01)&(b>-.01)&(c>-.01)
        if ok.any(): o[i] = (a*A[:,2]+b*B[:,2]+c*C_[:,2])[ok].max()
    return o
def wristwatch(body, sk, S='Left'):
    s = 1 if S=='Left' else -1; r = sk.rest; a,b = r[sk.i[S+'ForeArm'],:3,3],r[sk.i[S+'Hand'],:3,3]; ax = unit_(b-a); c = b-ax*.028; f = body['P'][(np.abs((body['P']-c)@ax)<.016)&(np.linalg.norm(body['P']-c,axis=1)<.06)]; out_ = r[sk.i[S+'Hand'],:3,1]*-1; e1 = unit_(out_-ax*(out_@ax)); e2 = np.cross(ax,e1); q = f-c; c = c+e1*np.median(q@e1)*0; an = np.arctan2(q@e2,q@e1); rr = np.hypot(q@e2,q@e1); th = np.arange(24)/24*2*np.pi; ra = np.array([rr[np.abs((an-t+np.pi)%(2*np.pi)-np.pi)<.5].max() for t in th]); ra = ndi.gaussian_filter1d(ra,1.5,mode='wrap')+.0012
    ring = [c+(e1*np.cos(t)+e2*np.sin(t))*k for t,k in zip(th,ra)]; V=[];N=[];T=[]
    for i,(p,t) in enumerate(zip(ring,th)):
        n = e1*np.cos(t)+e2*np.sin(t)
        for w_,d in ((-.009,0),(-.008,.0022),(.008,.0022),(.009,0)): V.append(p+ax*w_+n*d); N.append(n)
        for k in range(3): A,B,C_,D = i*4+k,i*4+k+1,((i+1)%24)*4+k,((i+1)%24)*4+k+1; T += [(A,B,C_),(B,D,C_)]
    band = solid(V,N,T,S+'ForeArm',sk); top = c+e1*(ra[0]+.001); m = 28; t = np.arange(m)/m*2*np.pi; ro = lambda R_,h: np.array([top+e1*h+(ax*np.cos(x)+e2*np.sin(x))*R_ for x in t]); rd = np.array([ax*np.cos(x)+e2*np.sin(x) for x in t])
    V = np.r_[ro(.0195,-.004),ro(.0195,.005),ro(.0165,.0072)]; N = np.r_[rd,rd+e1*.6,rd*.4+e1]; T = [q for k in (0,1) for i in range(m) for q in ((k*m+i,k*m+(i+1)%m,(k+1)*m+i),(k*m+(i+1)%m,(k+1)*m+(i+1)%m,(k+1)*m+i))]; case = solid(V,N/np.linalg.norm(N,axis=1,keepdims=True),T,S+'ForeArm',sk)
    V = np.r_[[top+e1*.0068],ro(.0166,.0068)]; dial = solid(V,np.tile(e1,(m+1,1)),[(0,i+1,(i+1)%m+1) for i in range(m)],S+'ForeArm',sk); return join(band,case), dial
def unit_(v): return v/np.linalg.norm(v)
def mat(g, name, rgb, rough=.6, metal=0, **kw): return g.mat(name=name,pbrMetallicRoughness=dict(baseColorFactor=[(c/255)**2.2 for c in rgb]+[1],metallicFactor=metal,roughnessFactor=rough),doubleSided=True,**kw)
def mirror_fix(b, r):   # replace a detail with the mirrored side of a symmetric texture
    S = b.shape[0]; x0,y0,x1,y1 = [int(v*S) for v in r]; src = b[y0:y1,S-x1:S-x0][:,::-1]; w = soft(np.pad(np.ones((y1-y0-16,x1-x0-16),bool),8),4); b[y0:y1,x0:x1] = b[y0:y1,x0:x1]*(1-w)+src*w; return b

# ---------------- leads ----------------
def cast_nader():
    A,H = 'Business_Male_01','Business_Male_06'; sk = Skel(A); skin = (190,136,102); b = arr(tga(A,'body_color')); S = b.shape[0]; L = lum(b); sh = b.shape; hr = [(0,.825,.25,1),(.75,.825,1,1)]
    red = (b[...,0]>b[...,2]*1.6)&(b[...,0]>b[...,1]*1.6)&box(sh,(.35,.84,.62,1)); red = ndi.binary_dilation(red,iterations=6); shirt = (L>.30)&box(sh,(.27,.12,.73,.63)); shirt = ndi.binary_dilation(ndi.binary_closing(shirt,iterations=4),iterations=2); shoe = box(sh,(.23,.69,.33,1),(.67,.69,.77,1),(.2,.86,.42,1),(.58,.86,.8,1))&~red&~(box(sh,*hr)&(b[...,0]-b[...,2]>.08))
    p = int(.612*S); q = int(.508*S); r = int(.016*S); b[p-r:p+r,q-r:q+r] = b[p-r:p+r,q+2*r:q+4*r]   # two buttons, not three
    suit = ~shirt&~red&~shoe&~(box(sh,*hr)&(b[...,0]-b[...,2]>.08)); L2 = lum(b); base = np.clip(.80+1.9*(L2-ndi.gaussian_filter(L2,60))/.10*.10+ .9*(ndi.gaussian_filter(L2,60)-.09),.35,1.35); weave = 1+.035*noise(S,.7,1); g3 = (base*weave)[...,None]*np.array([112,115,120],np.float32)/255; w = soft(suit,1.2); b = b*(1-w)+np.clip(g3,0,1)*w
    for y in (.667,.7225): yy,xx = np.mgrid[:S,:S]; m = np.clip((.0052*S-np.hypot(yy-y*S,xx-.508*S))/1.5,0,1); b = paint(b,m*.85,(38,38,42))
    b = recolor(b,shirt,(240,240,238),.35,hi=1.06); b = paint(b,soft(red,1.),(0,0,0))+soft(red,1.)*(np.clip(lum(arr(tga(A,'body_color')))/.25,.5,1.5)[...,None]*np.array([24,24,27])/255); b = recolor(b,shoe,(26,24,24),.6); b = hands(b,hr,skin)
    k = S/700*.46; ox,oy = .27*S,.4*S; im = Image.fromarray(np.zeros((S,S),'u1')); d = ImageDraw.Draw(im); d.polygon([(ox+x*k,oy+y*k) for x,y in ((414,247),(420,226),(436,232),(446,214),(462,224),(476,206),(487,214),(488,219),(450,232))],fill=255); sq = arr(im); b = paint(b,sq,(244,243,240)); b = b*(1-.25*(ndi.gaussian_filter(sq,3)*(1-sq))[...,None])
    body = grab(A,'body',sk); u = body['uv']; tie = (u[:,0]>.35)&(u[:,0]<.62)&(u[:,1]>.845); body['P'][tie,0] *= .72
    h = head_tex(H,skin); head = grab(H,'head',sk); P,_ = bake(head,head['P'],512); P = up(P,h.shape[0]); x,y,z = np.moveaxis(P,-1,0); dx = np.abs(x)
    hw = np.clip((.34-ndi.gaussian_filter(lum(h),3))/.14,0,1)*((y>1.70)|(z<.03))*(y>1.56)*np.clip((.05-z+.6*(y>1.72))/.01,0,1); h = h*(1-hw[...,None]*.45)
    # light goatee: moustache line, chin patch
    n = strands(P,5); go = np.maximum(np.exp(-(dx/.015)**4)*ss(1.587-y,0,.006)*ss(y,1.538,1.550)*(z>.05), np.exp(-((y-1.6115)/.0045)**2)*np.clip((.027-dx)/.006,0,1)*(z>.06)); go = np.maximum(go,.8*np.exp(-((dx-.0275)/.0045)**2)*ss(1.610-y,0,.006)*ss(y,1.556,1.568)*(z>.05)); w = np.clip(go*(.62+.16*n),0,.85)[...,None]; h = h*(1-w)+np.array([40,29,24],np.float32)/255*w; h = eyes(h,(96,62,38))
    face_shape(head,nose=.0045,jaw=-.0035,brow=.0015,cheek=.002,chin=.004)
    hp_ = head['P']; k_ = (hp_[:,1]<1.52)&(hp_[:,2]>.0); f_ = 1-.17*ss(1.52-hp_[k_,1],0,.035); hp_[k_,0] *= f_; hp_[k_,2] *= f_   # throat stays behind the collar
    def shape(P,N,w): return N*(-.007*w('Spine','Spine1','Spine2','Hips')*ss(P[:,1],1.0,1.10)-.0045*w('LeftArm','RightArm','LeftForeArm','RightForeArm')-.004*w('LeftUpLeg','RightUpLeg','LeftLeg','RightLeg')*ss(.72-P[:,1],0,.08))[:,None]*np.clip((1.40-P[:,1])/.10,0,1)[:,None]
    return dict(sk=sk,body=body,head=head,hair=None,btex=b,htex=h,bn=A,hn=H,shape=shape,rough=dict(base=.82,zones=[(box(sh,*hr),.55),(shoe,.28),(shirt,.8),(red,.5)]),height=1.79,clips='m',size=dict(b=2048,h=1536),
        glasses=dict(shape=dict(thick=.85,bar=False,wide=.92,tall=.84),frame=dict(baseColorFactor=[.42,.42,.44,1],roughnessFactor=.28),lens=[.75,.8,.82,.13]))
def tee_print(S):
    """original artwork: bold slogan over a small frying pan"""
    im = Image.new('L',(1400,1300)); d = ImageDraw.Draw(im); f = lambda z: ImageFont.truetype(FONT,z)
    def line(t, y, w, z=300):
        a = Image.new('L',(1800,500)); ImageDraw.Draw(a).text((40,20),t,font=f(z),fill=255); a = a.crop(a.getbbox()); a = a.resize((w,int(a.height*1.0*w/a.width*(1.35 if len(t)>5 else 1.0))),Image.LANCZOS); im.paste(a,((1400-w)//2,y)); return y+a.height
    y = line('LET THEM',20,1240); y = line('COOK',y+48,1240); y += 60; cx,cy = 560,y+150
    d.ellipse((cx-250,cy-120,cx+250,cy+120),outline=255,width=26); d.ellipse((cx-190,cy-84,cx+190,cy+84),outline=255,width=9); d.line((cx+240,cy-30,cx+620,cy-120),fill=255,width=48); d.ellipse((cx+598,cy-146,cx+650,cy-94),fill=255); d.ellipse((cx+616,cy-128,cx+632,cy-112),fill=0)
    d.ellipse((cx-110,cy-54,cx+70,cy+46),fill=255); d.ellipse((cx-10,cy-30,cx+110,cy+48),fill=255); d.ellipse((cx-44,cy-30,cx+28,cy+20),fill=0); d.ellipse((cx-34,cy-24,cx+18,cy+12),fill=255)
    return im.crop((0,0,1400,min(1300,cy+150)))
def cast_karim():
    A,H = 'Male_Adult_09','Police_Male_07'; sk = Skel(A); skin = (186,130,96); b = arr(tga(A,'body_color')); S = b.shape[0]; sh = b.shape; b = mirror_fix(b,(.085,.70,.155,.85))
    arms = [(0,.565,.30,1),(.70,.565,1,1)]; sk_m = box(sh,*arms)&(b[...,0]-b[...,2]>.10)&(lum(b)>.3); tee = box(sh,(.32,0,.68,.90),(0,.42,.32,.582),(.68,.42,1,.582))&~sk_m
    for r in ((.43,.53,.60,.70),(.53,.80,.62,.85)):   # remove the old artwork, keep only low-frequency cloth shading
        y0,y1,x0,x1 = [int(v*S) for v in (r[1],r[3],r[0],r[2])]; w = soft(np.pad(np.ones((y1-y0-40,x1-x0-40),bool),20),9); bg = np.median(b[int(.71*S):int(.79*S),int(.36*S):int(.64*S)],(0,1)); b[y0:y1,x0:x1] = b[y0:y1,x0:x1]*(1-w)+bg*(1+.05*noise(S,1.2,2)[y0:y1,x0:x1,None])*w
    b = recolor(b,tee,(27,27,29),.7,hi=1.9); b = recolor(b,box(sh,(0,0,.30,.46),(.70,0,1,.46)),(23,27,41),.35,hi=1.5); j = soft(box(sh,(0,0,.30,.46),(.70,0,1,.46)),1); lo = ndi.gaussian_filter(b,(3,3,0)); b = b*(1-j)+(lo*(1+.05*noise(S,.8,3)[...,None]))*j   # smooth tailored cloth instead of denim
    shoe = box(sh,(.24,.69,.34,.87),(.66,.69,.76,.87),(.20,.86,.42,1),(.58,.86,.80,1))&~sk_m; Ls = lum(b); sole = shoe&(Ls>.55); b = recolor(b,shoe,(30,29,30),.5,hi=2.,ref=.12); b = recolor(b,sole,(205,203,198),.5); b = hands(b,[(0,.565,.30,1),(.70,.565,1,1)],skin)
    pr = tee_print(S); w_ = int(.172*S); pr = pr.resize((w_,int(pr.height*w_/pr.width)),Image.LANCZOS); a = arr(pr); y0,x0 = int(.545*S),int(.5*S-w_/2); m = np.zeros((S,S),np.float32); m[y0:y0+a.shape[0],x0:x0+w_] = a; m = m*np.clip(.93+.05*noise(S,1.0,7),.8,1); b = paint(b,m,(232,230,224))
    head = grab(H,'head',sk); h = head_tex(H,skin); P,_ = bake(head,head['P'],512); P = up(P,h.shape[0]); h = beard(h,P,.90,1.593,rgb=(33,24,19)); h = eyes(h,(120,74,40))
    grow(head,lambda P: beard_mask(P,1.593),.0035)
    def shape(P,N,w):
        o = N*(.013*w('LeftArm','RightArm')+.008*w('LeftForeArm','RightForeArm')*np.clip((P[:,1]-1.09)/.08,0,1)+.012*w('LeftShoulder','RightShoulder','Spine2')+.004*w('Spine1','Neck')-.004*w('Spine'))[:,None]; o[:,0] += np.sign(P[:,0])*.010*w('LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand','LeftShoulder','RightShoulder')*0; return o*np.clip((1.545-P[:,1])/.07,0,1)[:,None]
    def extras(g, body, head, sk): band,dial = wristwatch(body,sk); return [(band,mat(g,'steel',(200,203,208),.25,1)),(dial,mat(g,'dial',(18,22,34),.12))]
    return dict(sk=sk,body=grab(A,'body',sk),head=head,hair=None,btex=b,htex=h,bn=A,hn=H,shape=shape,extras=extras,flat=[(.42,.52,.60,.71)],rough=dict(base=.88,zones=[(sk_m,.52),(shoe,.38)]),height=1.86,clips='m',size=dict(b=2048,h=1536))
def cast_idris():
    A,J,H = 'Male_Adult_09','Male_Adult_07','Male_Adult_12'; sk = Skel(A); skin = (106,70,49); b = arr(tga(A,'body_color')); S = b.shape[0]; sh = b.shape; b = mirror_fix(b,(.085,.70,.155,.85))
    sk_m = box(sh,(0,.565,.30,1),(.70,.565,1,1))&(b[...,0]-b[...,2]>.10)&(lum(b)>.3); tee = box(sh,(.32,0,.68,.90),(0,.42,.32,.582),(.68,.42,1,.582))&~sk_m
    y0,y1,x0,x1 = [int(v*S) for v in (.53,.70,.43,.60)]; w = soft(np.pad(np.ones((y1-y0-40,x1-x0-40),bool),20),9); b[y0:y1,x0:x1] = b[y0:y1,x0:x1]*(1-w)+np.median(b[int(.71*S):int(.79*S),int(.36*S):int(.64*S)],(0,1))*w
    body = grab(A,'body',sk); leg = box(sh,(0,0,.30,.46),(.70,0,1,.46)); b = recolor(b,tee,(25,25,27),.7,hi=1.8); b = recolor(b,leg,(160,134,96),.42,hi=1.3); lo = ndi.gaussian_filter(b,(2,2,0)); j = soft(leg,1); b = b*(1-j)+lo*(1+.035*noise(S,.8,3)[...,None])*j
    shoe = box(sh,(.24,.69,.34,.87),(.66,.69,.76,.87),(.20,.86,.42,1),(.58,.86,.80,1))&~sk_m; b = recolor(b,shoe,(92,58,34),.35,hi=1.5); b = hands(b,[(0,.565,.30,1),(.70,.565,1,1)],skin)
    # cargo pockets on the outer thighs: painted seams and flap, plus relief in the mesh
    P,_ = bake(body,np.c_[body['P'],body['N']],512); P = up(P,S); ax,y,z,nx = np.abs(P[...,0]),P[...,1],P[...,2],np.abs(P[...,3]); r = lambda m: soft(m,1.4)[...,0]; inn = leg&(P[...,3]*np.sign(P[...,0])>.35)&(y>.545)&(y<.725)&(z>-.075)&(z<.085); edge = inn&((y<.551)|(y>.719)|(z<-.070)|(z>.080)|(np.abs(y-.672)<.0035)); b = b*(1-.45*r(edge))[...,None]; b = b*(1+.07*r(inn))[...,None]; b = paint(b,np.clip((.006-np.hypot(y-.683,z-.005))/.002,0,1)*leg*(nx>.35),(70,55,38))
    # open camp-collar shirt: jacket shell of another avatar with cut sleeves, over the tee
    jt = arr(tga(J,'body_color')); js = jt.shape; jk = grab(J,'body',sk); c = jk['uv'][jk['T']].mean(1); col = jt[(c[:,1]*js[0]).astype(int).clip(0,js[0]-1),(c[:,0]*js[1]).astype(int).clip(0,js[1]-1)]; rust = col[:,0]>1.5*col[:,2]; cen = jk['P'][jk['T']].mean(1); W = jk['W'][jk['T']].mean(1); fore = W[:,[sk.i[x] for x in('LeftForeArm','RightForeArm','LeftHand','RightHand')]].sum(1); legs = W[:,[sk.i[x] for x in('LeftLeg','RightLeg','LeftFoot','RightFoot','LeftToeBase','RightToeBase')]].sum(1)
    inleg = ((c[:,0]<.30)|(c[:,0]>.70))&(c[:,1]<.44)&(cen[:,1]<1.12); collar = rust&(cen[:,1]>1.40)&(np.abs(cen[:,0])>.045); keep = (~rust|collar)&~inleg&(legs<.05)&(cen[:,1]>.80)
    for s in ('Left','Right'):
        a,e = sk.rest[sk.i[s+'Arm'],:3,3],sk.rest[sk.i[s+'ForeArm'],:3,3]; t = (cen-a)@(e-a)/((e-a)@(e-a)); keep &= ~((t>.90)&(np.abs(cen[:,0])>.24))
    jk['T'] = jk['T'][keep]; olive = np.array([78,80,48],np.float32)/255; Lj = lum(jt); rj = jt[...,0]>1.5*jt[...,2]; Lj = np.where(rj,Lj*np.median(Lj[box(js,(.32,.05,.68,.40))&(Lj>.05)&~rj])/np.median(Lj[rj]),Lj); Lj = np.clip(Lj/np.median(Lj[box(js,(.32,.05,.68,.40))&(Lj>.05)]),.45,1.7)**.75; jt2 = np.clip(Lj[...,None]*olive,0,1); jt2 = ndi.gaussian_filter(jt2,(1.2,1.2,0))*(1+.04*noise(js[0],.7,4))[...,None]
    # drop tee faces the shirt hides
    C_ = body['P'][body['T']].mean(1); u = body['uv'][body['T']].mean(1); teeF = (((u[:,0]>.32)&(u[:,0]<.68)&(u[:,1]<.9))|((u[:,1]>.42)&(u[:,1]<.56)&((u[:,0]<.32)|(u[:,0]>.68)))); hide = teeF&((np.abs(C_[:,0])>.17)|((np.abs(C_[:,0])>.095)&(C_[:,1]>1.34))|((C_[:,2]<-.03)&(C_[:,1]<1.44)&(C_[:,1]>.93))); body['T'] = body['T'][~hide]; tv = np.zeros(len(body['P']),bool); tv[np.unique(body['T'][teeF[~hide]])] = True; body['P'] = body['P']-body['N']*(.010*tv*ss(np.abs(body['P'][:,0]),.04,.09))[:,None]
    head = grab(H,'head',sk); h = head_tex(H,skin,thr=.13); hp,_ = bake(head,head['P'],512); hp = up(hp,h.shape[0]); x,yy,zz = np.moveaxis(hp,-1,0); dx = np.abs(x); n = strands(hp,8); st = ss(1.632-.03*ss(zz,.03,.085)-yy,0,.02)*ss(yy,1.53,1.555)*ss(zz,-.005,.02); mo = np.exp(-((yy-1.6165)/.0050)**2)*np.clip((.031-dx)/.007,0,1)*(zz>.06); lips = np.exp(-((yy-1.604)/.007)**2)*(dx<.026)*(zz>.06)
    w = np.clip((st*.46+0)*(1-lips)*(.9+.5*n)+mo*(.84+.16*n),0,.93)[...,None]; h = h*(1-w)+np.array([9,7,6],np.float32)/255*w; h = eyes(h,(78,48,30)); face_shape(head,nose=.003,jaw=.006,brow=.003,cheek=-.001,chin=.003)
    def shape(P,N,w):
        o = N*(.020*w('LeftArm','RightArm')+.013*w('LeftForeArm','RightForeArm')*np.clip((P[:,1]-1.08)/.08,0,1)+.017*w('LeftShoulder','RightShoulder','Spine2')+.012*w('Spine1','Neck')+.008*w('Spine','Hips')+.009*w('LeftUpLeg','RightUpLeg')+.005*w('LeftLeg','RightLeg'))[:,None]; o[:,0] += np.sign(P[:,0])*.0; return o*np.clip((1.56-P[:,1])/.07,0,1)[:,None]
    ax_,y_,z_ = np.abs(body['P'][:,0]),body['P'][:,1],body['P'][:,2]; pk = ss(np.abs(body['N'][:,0]),.3,.6)*ss(y_,.54,.56)*ss(.73-y_,0,.02)*ss(z_,-.085,-.06)*ss(.095-z_,0,.025)*body['W'][:,[sk.i['LeftUpLeg'],sk.i['RightUpLeg']]].sum(1); body['P'] = body['P']+body['N']*(.009*pk)[:,None]
    weld(jk); jshape = lambda P,N,w: shape(P,N,w)+N*.004
    reshape(jk,jshape,sk); jk = tess(jk,.0008)
    def extras(g, body, head, sk):
        nm = nrm(J,'body_normal',1024); return [(jk,g.mat(name='shirt',pbrMetallicRoughness=dict(baseColorTexture=g.tex(img(jt2).resize((1024,1024),Image.LANCZOS),82),metallicFactor=0,roughnessFactor=.85),normalTexture=g.tex(nm,82),doubleSided=True))]
    return dict(sk=sk,body=body,head=head,hair=None,btex=b,htex=h,bn=A,hn=H,shape=shape,extras=extras,flat=[(.42,.52,.60,.71)],rough=dict(base=.88,zones=[(sk_m,.48),(shoe,.55)]),height=1.90,clips='m')
def cast_zaki():
    A,H = 'Business_Male_04','Male_Adult_03'; sk = Skel(A); skin = (186,132,99); b = arr(tga(A,'body_color')); S = b.shape[0]; sh = b.shape; L = lum(b); hr = [(0,.83,.25,1),(.75,.83,1,1)]; hm = box(sh,*hr)&(b[...,0]-b[...,2]>.10)
    shoe = box(sh,(.24,.69,.33,1),(.67,.69,.76,1),(.2,.86,.36,1),(.64,.86,.8,1))&~hm; leg = box(sh,(0,0,.28,.44),(.72,0,1,.44)); cuff = box(sh,(0,.795,.28,.832),(.72,.795,1,.832))&~hm
    body0 = grab(A,'body',sk); Pb,_ = bake(body0,body0['P'],512); Pb = up(Pb,S); coll = box(sh,(.27,.40,.352,.62),(.65,.40,.73,.62))&(Pb[...,1]>1.42); vi = Image.new('L',(S,S)); ImageDraw.Draw(vi).polygon([(x*S,y*S) for x,y in ((.440,.530),(.565,.530),(.556,.560),(.5005,.689),(.452,.560))],fill=255); vee = np.asarray(vi)>127; leg &= Pb[...,1]<1.02; shoe &= Pb[...,1]<.25; b = np.where((~leg&~shoe&~hm&box(sh,(0,0,.30,.44),(.70,0,1,.44)))[...,None],np.maximum(b,.2),b); shirt = coll|vee|cuff|box(sh,(.36,.85,.64,1)); wool = ~leg&~shoe&~hm&~shirt
    yy,xx = np.mgrid[:S,:S]/S; Lw = np.clip(lum(b)/ndi.gaussian_filter(np.maximum(L,.03),45),.55,1.5); rib = 1+.075*np.sin(2*np.pi*xx*230)+.05*np.sin(2*np.pi*yy*300); w = soft(wool,1.3); b = b*(1-w)+np.clip((Lw**.8*rib)[...,None]*np.array([190,138,38],np.float32)/255,0,1)*w
    for y in (.624,.657,.692,.728,.763): m = np.clip((.0062*S-np.hypot((yy-y)*S,(xx-.5535)*S))/1.5,0,1); b = paint(b,m,(70,42,22))
    st = (np.mod(xx*62,1)<.36); Ls = np.clip(L/np.median(L[coll&(L>.1)]),.7,1.15)[...,None]; w = soft(shirt,1.); b = b*(1-w)+Ls*np.where(st[...,None],np.array([88,112,150]),np.array([236,232,222])).astype(np.float32)/255*w
    b = recolor(b,leg,(92,64,44),.6,hi=1.8); b = recolor(b,shoe,(62,38,24),.5); b = hands(b,hr,skin)
    head = grab(H,'head',sk); h = head_tex(H,skin); P,_ = bake(head,head['P'],512); P = up(P,h.shape[0]); x,y,z = np.moveaxis(P,-1,0); n = strands(P,6,fx=520); T = h.shape[0]
    line = 1.742+.010*np.sin(z*60)-.055*ss(z,.02,.06); bald = ss(y,line-.004,line+.010)*(y>1.66); bald = np.maximum(bald,ss(z,.035,.05)*(y>1.69)); src = np.median(h[int(.18*T):int(.22*T),int(.44*T):int(.56*T)],(0,1)); sp = src*(1+.02*noise(T,6,9)[...,None]+.015*noise(T,1.2,2)[...,None]); keepface = box(h.shape,(.34,.125,.66,1))&(y<1.76); wb = (bald*(1-soft(keepface,10)[...,0]))[...,None]; h = h*(1-wb)+sp*wb
    side = (1-bald)*ss(-z,-.050,-.036)*ss(y,1.585,1.605); side = side*(1-np.exp(-(((np.abs(x)-.083)/.02)**2+((y-1.665)/.033)**2+((z-.012)/.02)**2))); wh = np.clip(side*(.93+.08*n),0,1)[...,None]; h = h*(1-wh)+np.clip((.80+.10*n)[...,None]*np.array([1.,.985,.95]),0,1)*wh; bw = np.clip(np.exp(-((y-1.7085)/.006)**2)*np.exp(-((np.abs(x)-.033)/.017)**4)*(z>.06)*(.75+.2*n),0,.9)[...,None]; h = h*(1-bw)+np.array([.80,.79,.76])*bw
    grow(head,lambda P: (P[:,1]<1.745)*ss(P[:,1],1.60,1.625)*ss(-P[:,2],-.012,.015)*ss(1.75-P[:,1],0,.02)*(1-np.exp(-(((np.abs(P[:,0])-.09)/.02)**2+((P[:,1]-1.665)/.035)**2+((P[:,2]-.008)/.02)**2))),.011); face_shape(head,nose=.006,jaw=.010,cheek=.007,chin=-.001)
    def shape(P,N,w):
        t = w('Spine','Spine1','Spine2','Hips','LeftUpLeg','RightUpLeg'); g_ = np.exp(-((P[:,1]-1.06)/.17)**2); o = np.zeros_like(P); o[:,2] += .150*g_*np.clip((P[:,2]+.05)/.13,0,1)*t; o[:,0] += P[:,0]*.44*np.exp(-((P[:,1]-1.04)/.20)**2)*w('Spine','Spine1','Spine2','Hips'); o[:,2] -= .02*np.exp(-((P[:,1]-1.0)/.16)**2)*(P[:,2]<-.03)*t
        o += N*(.012*w('LeftArm','RightArm')+.008*w('LeftForeArm','RightForeArm')+.010*w('LeftUpLeg','RightUpLeg')+.007*w('LeftLeg','RightLeg'))[:,None]; f = np.exp(-((P[:,1]-1.545)/.035)**2)*np.clip((P[:,2]+.02)/.06,0,1)*w('Neck','Head'); return o+N*(.010*f)[:,None]
    def extras(g, body, head, sk):
        """big white moustache: two brushed lobes standing off the upper lip"""
        nx,ny = 41,11; u,v = np.meshgrid(np.linspace(-1,1,nx),np.linspace(0,1,ny)); a = np.abs(u); X = u*.047; mid = 1.6100-.011*a**1.7+.003*np.sin(np.pi*np.clip(a*1.4,0,1)); half = .0125*(1-a**2.6)**.7*(.72+.28*ss(a,0,.25))+.0006; Y = mid+(v*2-1)*half; Zs = frontz(head,X,Y)
        Zs = ndi.gaussian_filter(Zs,(1.5,1.5),mode='nearest'); bump = (1-(2*v-1)**2)**.55*(1-a**4)**.5; rng = np.random.default_rng(2); Z_ = Zs-.002+.0135*bump*(1+.05*rng.standard_normal(X.shape)); Q = np.c_[X.ravel(),Y.ravel(),Z_.ravel()]; T = np.array([t for j in range(ny-1) for i in range(nx-1) for q in [j*nx+i] for t in ((q,q+1,q+nx),(q+1,q+nx+1,q+nx))]); N = areanormals(Q,T,np.arange(len(Q))); N *= np.sign((N[:,2]).mean()); m = solid(Q,N,T,'Head',sk); m['uv'] = np.c_[(u.ravel()+1)/2,1-v.ravel()]
        s = 256; yy,xx = np.mgrid[:s,:s]/s; ang = (xx-.5)*2; rn = np.random.default_rng(3); st = ndi.gaussian_filter1d(ndi.gaussian_filter1d(rn.standard_normal((s,s)),6,axis=0),.6,axis=1); st = ndi.map_coordinates(st,[yy*s,((xx+np.sign(ang)*(yy-.0)*.10)*s)%(s-1)],order=1); st /= st.std(); c_ = np.clip(.83+.11*st,0,1)[...,None]*np.array([1,.985,.95]); ed = np.minimum(yy,1-yy); al = np.clip((ed*9+.28*st+.35),0,1); im = Image.merge('RGBA',[*img(c_).split(),Image.fromarray((al*255).astype('u1'))])
        return [(m,g.mat(name='moustache',pbrMetallicRoughness=dict(baseColorTexture=g.tex(im,86),metallicFactor=0,roughnessFactor=.75),alphaMode='MASK',alphaCutoff=.4,doubleSided=True))]
    return dict(sk=sk,body=grab(A,'body',sk),head=head,hair=None,btex=b,htex=eyes(h,(84,58,40)),bn=A,hn=H,shape=shape,extras=extras,rough=dict(base=.9,zones=[(hm,.55),(shoe,.4)]),height=1.64,clips='m',
        glasses=dict(shape=dict(thick=2.5,bar=False,wide=1.0,tall=.98),frame=dict(baseColorFactor=[.012,.012,.013,1],metallicFactor=0,roughnessFactor=.22),lens=[.85,.9,.9,.10]))
# ---------------- civilians ----------------
def civ(av, skin, hr, height, rec=(), slim=0., heavy=0., fix_=None, htint=(1,1,1), shoes=None):
    """one low-poly passer-by: library body and head repainted at small texture sizes. rec = (rects, colour, gamma, optional luminance range)"""
    sk = Skel(av); b = arr(tga(av,'body_color')); sh = b.shape
    if fix_: b = fix_(b)
    o = b.copy(); L = lum(o); sm = box(sh,*hr)&(o[...,0]-o[...,2]>.08)&(L>(.03 if sum(skin)<260 else .25))
    for r,rgb,ga,*rg in rec: m = box(sh,*r)&~sm; m = m&(L>rg[0][0])&(L<rg[0][1]) if rg else m&(L>.015); b = recolor(b,m,rgb,ga)
    if sm.any(): b = tone(b,sm,np.median(o[sm],0),skin)
    def shape(P,N,w): g_ = np.exp(-((P[:,1]-1.06)/.16)**2)*w('Spine','Spine1','Spine2','Hips'); o = N*((-.008*slim)*w('Spine','Spine1','Spine2','Hips','LeftArm','RightArm'))[:,None]*np.clip((1.42-P[:,1])/.08,0,1)[:,None]; o[:,2] += .075*heavy*g_*np.clip((P[:,2]+.04)/.12,0,1); o[:,0] += P[:,0]*.18*heavy*g_; return o
    return dict(sk=sk,body=grab(av,'body',sk),head=grab(av,'head',sk),hair=grab(av,'opacity',sk),htint=htint,btex=b,htex=head_tex(av,skin),bn=av,hn=av,shape=shape,rough=dict(base=.85,zones=[(sm,.55)]),height=height,clips='m',tess=None,size=dict(b=1024,h=512,n=512,q=76))
HR = [(0,.82,.25,1),(.75,.82,1,1)]; ARM = [(0,.5,.31,1),(.69,.5,1,1)]; LEG = [(0,0,.285,.44),(.715,0,1,.44)]; TOP = [(.335,0,.665,.9),(.29,0,.71,.68),(0,.43,.29,.83),(.71,.43,1,.83)]
CIVS = dict(
    civ_a=lambda: civ('Male_Adult_01',(200,148,112),ARM+[(0,.2,.3,.5),(.7,.2,1,.5)],1.74),
    civ_b=lambda: civ('Male_Adult_02',(176,124,90),HR,1.78,[(TOP,(62,92,84),.9)]),
    civ_c=lambda: civ('Male_Adult_05',(188,138,108),HR,1.76,heavy=.7),
    civ_d=lambda: civ('Male_Adult_08',(150,102,72),HR,1.83,[(LEG,(150,132,104),.6)]),
    civ_e=lambda: civ('Male_Adult_11',(206,156,126),ARM,1.80,[([(.335,0,.665,.9),(.29,0,.71,.68),(0,.42,.31,.60),(.69,.42,1,.60)],(168,72,48),.8)]),
    civ_f=lambda: civ('Male_Adult_13',(192,142,114),HR,1.72,heavy=1.),
    civ_g=lambda: civ('Male_Adult_15',(142,96,66),HR,1.77),
    civ_h=lambda: civ('Male_Adult_18',(84,56,42),HR,1.85,[(TOP,(190,150,52),.8)]))
BM.CAST.update(nader=cast_nader,karim=cast_karim,idris=cast_idris,zaki=cast_zaki,**CIVS)
for n in ('gang_a','gang_b','boss'):   # crowd-size textures for the gang
    f = BM.CAST[n]; BM.CAST[n] = lambda f=f,n=n: dict(f(),size=dict(b=1536 if n=='boss' else 1024,h=1024 if n=='boss' else 768,n=1024 if n=='boss' else 768,q=80))
if __name__ == '__main__': BM.main(sys.argv[1:])
