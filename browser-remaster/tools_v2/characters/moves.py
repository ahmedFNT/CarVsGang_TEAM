"""Hand-keyed action clips on the common skeleton: key poses -> smooth curves -> two-bone IK. Game space, Y up, facing +Z, character's left = +X.
Every pose is described by hips, chest, head, wrists (position + finger/thumb direction) and the ball of each foot, so planted feet cannot slide."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from anim import *
def ypr(a):   # yaw (about Y), pitch (forward), roll, degrees -> matrices
    return R.from_euler('YXZ', np.asarray(a,float), degrees=True).as_matrix()
def unit(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def frame(x, z):   # bone axes: X along the bone, Z the hinge
    x = unit(x); z = unit(z-(z*x).sum(-1,keepdims=True)*x); return np.stack([x,np.cross(z,x),z],-1)
DEF = dict(hip=(0,-.012,0), hr=(0,0,0), ch=(0,0,0), hd=(0,0,0),
    lh=(.27,.90,.04), rh=(-.27,.90,.04), lf=(.1,-1,.12), rf=(-.1,-1,.12), lt=(-.25,.1,1), rt=(.25,.1,1), lp=(.45,-.2,-1), rp=(-.45,-.2,-1), lc=(.25,), rc=(.25,),
    la=(.119,0,.119), ra=(-.197,0,.168), ly=(10,), ry=(-21,), lq=(0,), rq=(0,), lk=(0,), rk=(0,), to=(0,))
def curves(D, keys, fps=30, loop=False):
    n = int(round(D*fps)); t = np.linspace(0,D,n+1); P = {}
    for k,d in DEF.items():
        v = keys.get(k)
        if v is None: v = d
        if callable(v): a = np.asarray(v(t),float); P[k] = a.reshape(len(t),-1)
        elif isinstance(v,list):
            tt = np.array([x[0] for x in v],float); y = np.array([np.atleast_1d(x[1]) for x in v],float)
            if loop:
                tt = np.r_[tt-D,tt,tt+D]; y = np.r_[y,y,y]; tt,i = np.unique(tt.round(5),return_index=True); y = y[i]
            P[k] = PchipInterpolator(tt,y,axis=0)(np.clip(t,tt[0],tt[-1])) if len(tt)>1 else np.tile(y,(len(t),1))
        else: P[k] = np.tile(np.atleast_1d(np.asarray(v,float)),(len(t),1))
    return t, P
def solve(sk, t, P, space='W', relax=None):
    T = len(t); I = sk.i; rest = sk.rest[:,:3,:3]; rp = sk.rest[:,:3,3]; X = np.tile(np.eye(4),(T,len(sk.names),1,1)); up = np.array([0,1.,0])
    def put(n, rot, pos): X[:,I[n],:3,:3] = rot; X[:,I[n],:3,3] = pos
    def child(p, c): return X[:,I[p],:3,3]+(X[:,I[p],:3,:3]@rest[I[p]].T@(rp[I[c]]-rp[I[p]]))
    H = np.array([0,.895,0])+P['hip']; put('Hips', ypr(P['hr'])@rest[I['Hips']], H)
    for k,(p,n) in enumerate((('Hips','Spine'),('Spine','Spine1'),('Spine1','Spine2'))): put(n, ypr(P['hr']+P['ch']*(k+1)/3)@rest[I[n]], child(p,n))
    C = ypr(P['hr']+P['ch']); c0 = X[:,I['Spine2'],:3,3]; hd = ypr(P['hd']); nk = np.stack([(R.from_matrix(a)*R.from_rotvec((R.from_matrix(a).inv()*R.from_matrix(b)).as_rotvec()*.5)).as_matrix() for a,b in zip(C,hd)])
    put('Neck', nk@rest[I['Neck']], child('Spine2','Neck')); put('Head', hd@rest[I['Head']], child('Neck','Head'))
    for e in ('LeftEye','RightEye'): put(e, hd@rest[I[e]], child('Head',e))
    miss = {}
    for S,s,a in (('Left',1,'l'),('Right',-1,'r')):
        tgt,f,th,pole = P[a+'h'],P[a+'f'],P[a+'t'],P[a+'p']
        if space == 'C':   # authored relative to the upright chest
            q = lambda v: np.einsum('tij,tj->ti',C,v); tgt = c0+q(tgt-rp[I['Spine2']]); f,th,pole = q(f),q(th),q(pole)
        sh = S+'Shoulder'; p0 = child('Spine2',sh); a0 = p0+(C@(rp[I[S+'Arm']]-rp[I[sh]])); rots = []
        l1 = np.linalg.norm(rp[I[S+'ForeArm']]-rp[I[S+'Arm']]); l2 = np.linalg.norm(rp[I[S+'Hand']]-rp[I[S+'ForeArm']])
        for k in range(T):   # shoulder girdle follows high and long reaches
            u0 = unit(a0[k]-p0[k]); w = tgt[k]-a0[k]; far = np.linalg.norm(w)/(l1+l2); wl = unit(w); el = wl@C[k][:,1]; amt = np.clip((far-.55)/.45,0,1)*.30+np.clip(el,0,1)*.22
            rv = np.cross(u0,wl); an = np.arctan2(np.linalg.norm(rv),u0@wl); fw = np.radians(30); rots.append(R.from_rotvec(unit(rv)*min(an*amt,fw)).as_matrix()@C[k])
        put(sh, np.array(rots)@rest[I[sh]], p0); A = child(sh,S+'Arm'); d = tgt-A; D0 = np.linalg.norm(d,axis=1); D = np.clip(D0,.12,(l1+l2)*.997); miss[S+'Hand'] = float((D0-D).max())
        u = unit(d); p = unit(pole-(pole*u).sum(1,keepdims=True)*u); c = (l1*l1+D*D-l2*l2)/(2*l1*D); el = A+u*(l1*c)[:,None]+p*(l1*np.sqrt(np.maximum(0,1-c*c)))[:,None]; w = A+u*D[:,None]
        h = np.cross(u,p); put(S+'Arm', frame(el-A,h), A); F = frame(w-el,h); HR = frame(f,-s*th)   # hand: X fingers, Z towards the little finger (left) / thumb (right)
        # share the wrist roll with the forearm
        rel0 = (rest[I[S+'ForeArm']].T@rest[I[S+'Hand']]); rel = np.einsum('tji,tjk->tik',F,HR)@rel0.T; q = R.from_matrix(rel).as_quat(); tw = 2*np.arctan2(q[:,0],q[:,3]); tw = np.unwrap((tw+np.pi)%(2*np.pi)-np.pi)
        F = F@R.from_rotvec(np.c_[tw*.55,tw*0,tw*0]).as_matrix(); put(S+'ForeArm', F, el); put(S+'Hand', HR, w); cu = P[a+'c'][:,0]
        for fn in ('Thumb','Index','Middle','Ring','Pinky'):
            for j,(n,an) in enumerate((('1',1.25),('2',1.55),('3',1.0))):
                b = S+'Hand'+fn+n; par = S+'Hand' if j == 0 else S+'Hand'+fn+str(j); loc = rest[I[par]].T@rest[I[b]]
                if fn == 'Thumb': r = R.from_rotvec(cu[:,None]*np.array([(0,0,.35),(0,0,.55),(0,0,.75)][j])).as_matrix()
                else: r = R.from_rotvec(np.c_[cu*0,cu*0,cu*an]).as_matrix()
                put(b, X[:,I[par],:3,:3]@loc@r, child(par,b))
        # leg: ball-of-foot target -> ankle -> hip
        ft,tb = S+'Foot',S+'ToeBase'; v0 = rp[I[ft]]-rp[I[tb]]; y0 = np.degrees(np.arctan2(-v0[0],-v0[2])); yaw,pit = P[a+'y'][:,0],P[a+'q'][:,0]; z = yaw*0
        Rf = ypr(np.c_[yaw,pit,z])@ypr([-y0,0,0]); follow = np.clip(P[a+'a'][:,1]/.05,0,1)*.9; Rt = ypr(np.c_[yaw,pit*follow+P['to'][:,0],z])@ypr([-y0,0,0])
        ball = P[a+'a']+[0,rp[I[tb]][1],0]; an = ball+Rf@v0; A = child('Hips',S+'UpLeg'); l1 = np.linalg.norm(rp[I[S+'Leg']]-rp[I[S+'UpLeg']]); l2 = np.linalg.norm(rp[I[ft]]-rp[I[S+'Leg']])
        d = an-A; D0 = np.linalg.norm(d,axis=1); D = np.clip(D0,.2,(l1+l2)*.9985); miss[ft] = float((D0-D).max()); u = unit(d); ky = np.radians(yaw*.7+P['hr'][:,0]*.3+P[a+'k'][:,0]); kp = np.c_[np.sin(ky),z+.25,np.cos(ky)]
        # when the thigh is lifted the knee points up/forward; when lying it follows the hips
        kp = kp*np.clip(np.abs(C[:,1,1]),.0,1)[:,None]+np.einsum('tij,j->ti',ypr(P['hr']),np.array([s*.12,0,1.]))*(1-np.clip(np.abs(C[:,1,1]),0,1))[:,None]
        p = unit(kp-(kp*u).sum(1,keepdims=True)*u); c = (l1*l1+D*D-l2*l2)/(2*l1*D); kn = A+u*(l1*c)[:,None]+p*(l1*np.sqrt(np.maximum(0,1-c*c)))[:,None]; an2 = A+u*D[:,None]
        h = np.cross(u,p); put(S+'UpLeg', frame(kn-A,h), A); put(S+'Leg', frame(an2-kn,h), kn); put(ft, Rf@rest[I[ft]], an2); put(tb, Rt@rest[I[tb]], child(ft,tb))
    c = Clip(sk, from_world(sk,X), H.copy()); c.miss = miss; return c
def blend_ends(c, q0, h0, k_in, k_out):
    T = len(c.q)
    for t in range(T):
        w = 1.
        if k_in: w = min(w,t/k_in)
        if k_out: w = min(w,(T-1-t)/k_out)
        w = w*w*(3-2*w); c.q[t] = slerp(q0,c.q[t],w); c.hips[t] = h0*(1-w)+c.hips[t]*w
    c.q = fix(c.q); return c

# ------------------------------------------------------------------ key poses
FIST = dict(lc=(1.,), rc=(1.,))
GUARD = dict(hip=(0,-.075,-.02), hr=(-32,4,0), ch=(-6,10,0), hd=(-3,8,0), lh=(.10,1.40,.36), rh=(-.10,1.42,.20), lf=(-.30,.55,.8), rf=(.25,.75,.6), lt=(-.75,.35,-.5), rt=(.8,.3,-.5), lp=(.5,-1,-.1), rp=(-.6,-1,0),
    la=(.13,0,.30), ra=(-.17,0,-.02), ly=(-8,), ry=(-48,), lq=(0,), rq=(14,), **FIST)
def seq(base, D, *ks):
    """keys: (time, {param: value}); a parameter returns to the base pose at both ends"""
    out = {k:v for k,v in base.items()}; names = {n for _,d in ks for n in d}
    for n in names:
        b = base.get(n,DEF[n]); l = [(0,b)]+[(t,d[n]) for t,d in ks if n in d]
        if l[-1][0] < D: l.append((D,b))
        out[n] = l
    return out
def g(n, *off): return tuple(np.add(GUARD[n],off))
FWD, KNUCK = (0,.02,1), None
def strikes():
    J = seq(GUARD,.45,
        (.075,dict(hip=(0,-.095,-.05),hr=(-26,4,0),ch=(2,8,0),lh=(.13,1.36,.27),rh=(-.09,1.44,.21))),
        (.15, dict(hip=(.01,-.085,.055),hr=(-44,6,0),ch=(-24,10,3),hd=(2,9,3),lh=(.015,1.475,.80),lf=(-.05,0,1),lt=(-1,-.12,0),lp=(.7,-.75,0),rh=(-.075,1.45,.23),rq=26,la=GUARD['la'])),
        (.19, dict(hip=(.01,-.085,.06),hr=(-44,6,0),ch=(-25,10,3),lh=(.01,1.475,.81),lf=(-.05,0,1),lt=(-1,-.12,0),lp=(.7,-.75,0),rq=26)),
        (.31, dict(hip=(0,-.08,.0),lh=(.09,1.43,.45))))
    X = seq(GUARD,.5,
        (.10, dict(hip=(-.015,-.115,-.06),hr=(-44,5,0),ch=(-16,8,0),hd=(-6,8,0),rh=(-.17,1.38,.10),lh=(.09,1.42,.34),rq=4,ry=-50)),
        (.20, dict(hip=(.05,-.10,.09),hr=(14,8,0),ch=(28,8,-4),hd=(-2,10,-3),rh=(.0,1.475,.86),rf=(.04,0,1),rt=(1,-.12,0),rp=(-.75,-.7,0),lh=(.12,1.45,.20),rq=48,ry=-6)),
        (.245,dict(hip=(.05,-.10,.095),hr=(16,8,0),ch=(30,8,-4),rh=(.01,1.47,.87),rf=(.04,0,1),rt=(1,-.12,0),rp=(-.75,-.7,0),lh=(.12,1.45,.20),rq=48,ry=-4)),
        (.37, dict(hip=(.02,-.085,.02),hr=(-14,5,0),ch=(4,9,0),rh=(-.10,1.43,.42),rq=30,ry=-30)))
    H = seq(GUARD,.7,
        (.17, dict(hip=(.05,-.17,-.02),hr=(4,8,4),ch=(26,14,8),hd=(-2,10,2),lh=(.44,1.24,.10),lf=(.25,.35,.9),lt=(-.3,1,-.2),lp=(1,-.5,-.5),rh=(-.07,1.43,.20),ly=4,lq=2)),
        (.24, dict(hip=(.03,-.13,.02),hr=(-30,7,0),ch=(-4,10,2),lh=(.50,1.40,.40),lf=(-.35,.05,.93),lt=(-.1,1,0),lp=(1,.25,-.3))),
        (.30, dict(hip=(-.01,-.095,.05),hr=(-66,6,-3),ch=(-36,8,-5),hd=(-4,9,-3),lh=(.02,1.49,.60),lf=(-1,0,.10),lt=(.05,1,.05),lp=(.85,.30,.2),rh=(-.09,1.45,.20),ly=-52,lq=34,rq=8,ry=-52)),
        (.38, dict(hip=(-.03,-.095,.05),hr=(-76,6,-3),ch=(-44,8,-4),hd=(-8,9,-2),lh=(-.24,1.46,.46),lf=(-.85,0,-.5),lt=(0,1,0),lp=(.7,.1,.7),ly=-60,lq=36,rq=6,ry=-55)),
        (.54, dict(hip=(0,-.09,.0),hr=(-46,5,0),ch=(-16,10,0),lh=(.06,1.41,.38),lq=10,ly=-24)))
    Kk = seq(GUARD,.7,
        (.10, dict(hip=(.05,-.10,.03),hr=(-20,2,0),ch=(0,10,0),lh=(.20,1.36,.30),rh=(-.16,1.36,.22),ra=(-.14,.03,.02),rq=45)),
        (.22, dict(hip=(.10,-.045,.07),hr=(-4,-10,3),ch=(4,6,0),hd=(0,4,0),lh=(.34,1.30,.26),rh=(-.26,1.26,.12),ra=(-.06,.62,.48),ry=-6,rq=20,ly=18)),
        (.32, dict(hip=(.11,-.03,.14),hr=(8,-24,5),ch=(-2,2,0),hd=(0,0,0),lh=(.42,1.22,.30),rh=(-.44,1.12,-.10),ra=(-.02,1.12,.96),ry=0,rq=-62,ly=26)),
        (.37, dict(hip=(.11,-.03,.15),hr=(9,-25,5),ch=(-2,2,0),lh=(.42,1.22,.30),rh=(-.45,1.10,-.12),ra=(-.02,1.12,.97),ry=0,rq=-62,ly=26)),
        (.47, dict(hip=(.09,-.05,.08),hr=(-4,-8,3),ch=(2,6,0),lh=(.28,1.32,.28),rh=(-.26,1.30,.10),ra=(-.08,.52,.44),ry=-10,rq=10,ly=16)),
        (.60, dict(hip=(.02,-.09,.0),ra=(-.16,.05,.08),ry=-36,rq=24)))
    return dict(punch=(.45,J,.15),punch2=(.5,X,.20),punch3=(.7,H,.30),kick=(.7,Kk,.32))
def misc():
    M = {}
    M['react'] = (.4, seq({},.4,(.06,dict(hip=(.0,-.03,-.035),hr=(14,-6,0),ch=(24,-16,6),hd=(34,-22,10),lh=(.34,1.10,.22),rh=(-.42,1.12,.18),lf=(.2,-.2,1),rf=(-.4,0,1),lc=.45,rc=.45)),
        (.14,dict(hip=(.02,-.07,-.05),hr=(16,2,0),ch=(26,6,6),hd=(36,6,8),lh=(.24,1.20,.30),rh=(-.30,1.22,.26),lc=.6,rc=.6,rq=10)),(.27,dict(hip=(.0,-.035,-.02),hr=(6,2,0),ch=(8,4,2),hd=(10,6,2)))), {})
    low = dict(hip=(0,-.30,-.06),hr=(0,26,0),ch=(0,20,0),hd=(0,-2,0),lh=(.36,.78,-.38),rh=(-.36,.78,-.38),lf=(.1,-.5,-1),rf=(-.1,-.5,-1),lt=(-.6,-.6,.3),rt=(.6,-.6,.3),lq=4,rq=4,lc=.5,rc=.5)
    M['jump'] = (.45, seq({},.45,(.17,low),(.21,dict(low,hip=(0,-.29,-.03))),
        (.32,dict(hip=(0,.10,.03),hr=(0,4,0),ch=(0,-10,0),hd=(0,-10,0),lh=(.34,1.52,.36),rh=(-.34,1.52,.36),lf=(.2,.5,.9),rf=(-.2,.5,.9),lt=(-1,.2,0),rt=(1,.2,0),lp=(1,-.5,0),rp=(-1,-.5,0),lq=62,rq=62,la=(.119,.0,.119),ra=(-.197,.0,.168),lc=.4,rc=.4)),
        (.45,TUCK)), {})
    f = lambda t,a,p=0: a*np.sin(2*np.pi*t/.8+p); c = lambda n: np.array(TUCK.get(n,DEF[n]),float); st = lambda *a: np.stack([np.broadcast_to(x,a[-1].shape) if np.ndim(x)==0 else x for x in a],-1)
    F = dict(TUCK); F.update(lh=lambda t:c('lh')+st(f(t,.03,1),f(t,.05),f(t,.03,2)), rh=lambda t:c('rh')+st(f(t,.03,2),f(t,.05,2.2),f(t,.03,.5)), la=lambda t:c('la')+st(0,f(t,.025,.4),f(t,.05)), ra=lambda t:c('ra')+st(0,f(t,.025,2.4),f(t,-.05)), ch=lambda t:c('ch')+st(f(t,3),f(t,2,1),f(t,2)))
    M['fall'] = (.8, F, dict(loop=True))
    M['land'] = (.35, dict(seq({},.35,(.08,dict(hip=(0,-.30,-.04),hr=(0,24,0),ch=(0,22,0),hd=(0,10,0),lh=(.40,.86,.20),rh=(-.42,.84,.18),lf=(.3,-.8,.5),rf=(-.3,-.8,.5),lc=.3,rc=.3)),(.13,dict(hip=(0,-.31,-.04),hr=(0,25,0),ch=(0,20,0),hd=(0,8,0))),(.25,dict(hip=(0,-.09,-.02),hr=(0,8,0),ch=(0,8,0),hd=(0,2,0))))), {})
    M['land'][1].update({k:[(0,TUCK[k])]+M['land'][1][k][1:] for k in ('lh','rh','lf','rf','hr','ch','lc','rc')}); M['land'][1]['hip'][0] = (0,(0,-.03,0)); M['land'][1].update(lq=[(0,30),(.05,0),(.35,0)],rq=[(0,30),(.05,0),(.35,0)])
    return M
TUCK = dict(hip=(0,.02,0),hr=(0,8,0),ch=(0,6,0),hd=(0,4,0),lh=(.52,1.28,.20),rh=(-.52,1.28,.20),lf=(.8,.1,.5),rf=(-.8,.1,.5),lt=(-.4,.3,1),rt=(.4,.3,1),lp=(.5,-1,-.4),rp=(-.5,-1,-.4),la=(.14,.30,.26),ra=(-.16,.20,.06),ly=6,ry=-8,lq=34,rq=46,lc=.2,rc=.2)
# ---- guns: grip = pistol-grip origin in world, barrel +Z. wrist sits behind and below the web of the hand
STANCE = dict(hip=(.0,-.06,.015),la=(.15,0,.30),ra=(-.19,0,-.04),ly=(2,),ry=(-42,),rq=(5,))
RIFLE = np.array([-.125,1.437,.335]); PISTOL = np.array([-.075,1.485,.56]); RF, RT = (.10,-.30,1), (.12,1,.28); FORE = np.array([0,.02,.34])
RW, PW = np.array([-.022,.012,-.092]), np.array([-.022,.012,-.092])   # wrist relative to grip origin
def rot_keys(ks, D): return PchipInterpolator([k[0] for k in ks],[k[1] for k in ks],axis=0)
def gun(kind, D, keys, loop=False, left=None):
    """keys: (t, offset of the grip, (yaw,pitch-up,roll) of the gun, lean); left: None = on the fore-end, else (t, weight, position, fingers, thumb, curl) keys in gun space"""
    n = int(round(D*30)); t = np.linspace(0,D,n+1); k = lambda i: PchipInterpolator([x[0] for x in keys],np.array([np.atleast_1d(x[i]) for x in keys],float),axis=0)(t)
    off,eu,lean = k(1),k(2),k(3)[:,0]; G = ypr(eu*[1,-1,1]); ro = lambda v: np.einsum('tij,tj->ti',G,np.broadcast_to(v,(len(t),3))); rifle = kind=='rifle'; o = (RIFLE if rifle else PISTOL)+off
    B = dict(STANCE); rf,rt = np.array(RF,float),np.array(RT,float); B['rh'] = lambda _: o+ro(RW if rifle else PW); B['rf'] = lambda _: ro(rf); B['rt'] = lambda _: ro(rt); B['rc'] = (.80,)
    if rifle: lp,lf,lt,lc = np.array([.058,-.048,.262]),np.array([-.36,.16,.92]),np.array([.90,.42,.25]),.50
    else: lp,lf,lt,lc = np.array([.062,-.048,-.062]),np.array([-.42,-.14,.9]),np.array([.25,1,.25]),.72
    L = [np.tile(x,(len(t),1)) for x in (lp,lf,lt)]; cu = np.full(len(t),lc)
    if left:
        z = lambda i,d: PchipInterpolator([0]+[x[0] for x in left]+[D],np.array([np.atleast_1d(d)]+[np.atleast_1d(d if x[i] is None else x[i]) for x in left]+[np.atleast_1d(d)],float),axis=0)(t)
        L = [z(1,lp),z(2,lf),z(3,lt)]; cu = z(4,lc)[:,0]
    B['lh'] = lambda _: o+ro(L[0]); B['lf'] = lambda _: ro(L[1]); B['lt'] = lambda _: ro(L[2]); B['lc'] = lambda _: cu
    B['lp'] = (.45,-1,-.1); B['rp'] = (-.75,-1,-.1) if rifle else (-.6,-1,-.05)
    if rifle: hr,ch,hd = np.array([-34,4,0]),np.array([-10,8,0]),np.array([-7,11,-14.])
    else: hr,ch,hd = np.array([-20,3,0]),np.array([-2,6,0]),np.array([-3,3,-3.])
    B['hr'] = lambda _: np.tile(hr,(len(t),1))+lean[:,None]*[.3,-.6,0]; B['ch'] = lambda _: np.tile(ch,(len(t),1))+lean[:,None]*[-.6,-1,0]; B['hd'] = lambda _: np.tile(hd,(len(t),1))+lean[:,None]*[0,-.5,0]
    hp = np.array(STANCE['hip']); B['hip'] = lambda _: np.tile(hp,(len(t),1))+lean[:,None]*[0,0,-.003]; return D,B,dict(loop=loop)
def guns():
    G = {}; s = lambda p,a: a*np.sin(2*np.pi*p)
    br = [(x*2.4,(s(x,.0012),s(x,.004),0),(s(x*2,.12),s(x,.25),0),s(x,.5)) for x in np.linspace(0,1,13)]
    G['aim_pistol'] = gun('pistol',2.4,br,True); G['aim_rifle'] = gun('rifle',2.4,br,True); z3 = (0,0,0)
    G['fire_pistol'] = gun('pistol',.2,[(0,z3,z3,0),(.034,(0,.022,-.045),(0,11,0),4),(.09,(0,.012,-.02),(0,5,0),2.4),(.2,z3,z3,0)])
    G['fire_rifle'] = gun('rifle',.2,[(0,z3,z3,0),(.034,(0,.006,-.032),(.4,2.6,0),4),(.09,(0,.003,-.014),(.2,1.1,0),2.2),(.2,z3,z3,0)])
    tilt = [(0,z3,z3,0),(.16,(.03,-.05,-.06),(10,14,24),0),(.95,(.03,-.05,-.06),(10,14,24),0),(1.12,(.01,-.02,-.03),(4,6,-8),0),(1.24,(0,0,-.01),(0,1,0),2),(1.4,z3,z3,0)]
    # left hand: magazine (out), down to the pouch, back in, slap, charging handle
    G['reload'] = gun('rifle',1.4,tilt,False,[(.20,(.045,-.17,.02),(-.45,.55,.6),(.3,.4,-.8),.7),(.30,(.05,-.30,-.02),(-.4,.4,.7),(.3,.4,-.8),.8),(.50,(.26,-.52,-.16),(-.2,-1,.2),(-.3,.1,1),.55),(.62,(.24,-.50,-.12),(-.2,-.9,.4),(-.3,.1,1),.8),(.80,(.05,-.24,.04),(-.4,.55,.6),(.3,.4,-.8),.8),(.88,(.045,-.165,.03),(-.4,.6,.6),(.3,.4,-.8),.7),(1.02,(.075,.03,.06),(-.8,.2,.5),(.2,1,.1),.75),(1.12,(.08,.03,-.05),(-.8,.2,.5),(.2,1,.1),.8),(1.22,(.07,.0,.12),(-.6,.2,.8),(.4,.9,.1),.4)])
    G['reload_pistol'] = gun('pistol',1.4,[(a,(np.array(b)*[1,1,2.4]).tolist(),c,d) for a,b,c,d in tilt],False,[(.20,(.05,-.12,-.05),(-.3,.8,.5),(.6,.3,-.7),.4),(.30,(.05,-.24,-.07),(-.3,.7,.6),(.6,.3,-.7),.8),(.50,(.24,-.56,-.26),(-.2,-1,.2),(-.3,.1,1),.55),(.62,(.22,-.54,-.22),(-.2,-.9,.4),(-.3,.1,1),.8),(.80,(.05,-.22,-.06),(-.3,.8,.5),(.6,.3,-.7),.8),(.88,(.05,-.13,-.05),(-.3,.8,.5),(.6,.3,-.7),.6),(1.02,(.07,.05,.03),(-.8,.1,.5),(.1,1,.1),.6),(1.12,(.07,.05,-.05),(-.8,.1,.5),(.1,1,.1),.75)])
    return G
def rz(axis, a): return R.from_rotvec(np.radians(np.atleast_1d(a))[:,None]*np.eye(3)['xyz'.index(axis)])
def swim(sk):
    """front crawl, built directly in world space"""
    T = 49; ph = np.linspace(0,2*np.pi,T); roll = 32*np.sin(ph); I = sk.i; rest = sk.rest[:,:3,:3]; rp = sk.rest[:,:3,3]; X = np.tile(np.eye(4),(T,len(sk.names),1,1))
    base = rz('x',86); hipR = (rz('z',-roll*.55)*base).as_matrix(); chR = (rz('z',-roll)*rz('x',82)).as_matrix()
    br = np.clip(np.sin(ph-.2),0,1)**1.5   # breathe towards the side whose arm recovers
    hdR = (rz('z',-(br*72))*rz('x',60)).as_matrix(); mid = lambda A,B,w: np.stack([slerp(a,b,np.array([w])) for a,b in zip(R.from_matrix(A).as_quat(),R.from_matrix(B).as_quat())])
    mm = lambda A,B,w: R.from_quat(mid(A,B,w)).as_matrix()
    def put(n,r,p): X[:,I[n],:3,:3] = r; X[:,I[n],:3,3] = p
    def child(p,c): return X[:,I[p],:3,3]+(X[:,I[p],:3,:3]@rest[I[p]].T@(rp[I[c]]-rp[I[p]]))
    H = np.c_[ph*0,-.095+.012*np.sin(2*ph),ph*0-.0]; put('Hips',hipR@rest[I['Hips']],H)
    for k,(p,n) in enumerate((('Hips','Spine'),('Spine','Spine1'),('Spine1','Spine2'))): put(n,mm(hipR,chR,(k+1)/3)@rest[I[n]],child(p,n))
    put('Neck',mm(chR,hdR,.5)@rest[I['Neck']],child('Spine2','Neck')); put('Head',hdR@rest[I['Head']],child('Neck','Head'))
    for e in('LeftEye','RightEye'): put(e,hdR@rest[I[e]],child('Head',e))
    for S,s,a,p in (('Left',1,'l',0),('Right',-1,'r',np.pi)):
        an = ph+p; an = an+.30*np.sin(an)+.0; fwd,up = np.cos(an),-np.sin(an)   # 0 ahead, then down, back, over
        sh = S+'Shoulder'; ext = np.clip(fwd,0,1)[:,None]; rr = np.stack([R.from_rotvec([-.30*e,0,0]).as_matrix() for e in ext[:,0]]); put(sh,rr@chR@rest[I[sh]],child('Spine2',sh)); A = child(sh,S+'Arm')
        l1 = np.linalg.norm(rp[I[S+'ForeArm']]-rp[I[S+'Arm']]); l2 = np.linalg.norm(rp[I[S+'Hand']]-rp[I[S+'ForeArm']]); rec = np.clip(up,0,1)[:,None]; pul = np.clip(-up,0,1)[:,None]
        d = np.c_[s*(.10*rec+.02-.14*pul), np.where(up>0,up*.30,up*.44)[:,None], fwd*np.where(fwd>0,.545,.50)]; D_ = np.clip(np.linalg.norm(d,axis=1),.15,(l1+l2)*.995); u = unit(d)
        pole = np.array([s*.55,1.,0])*(rec+.15)+np.array([s*1.,.25,.25])*pul; pp = unit(pole-(pole*u).sum(1,keepdims=True)*u); c = (l1*l1+D_*D_-l2*l2)/(2*l1*D_); el = A+u*(l1*c)[:,None]+pp*(l1*np.sqrt(np.maximum(0,1-c*c)))[:,None]; w = A+u*D_[:,None]
        h = np.cross(u,pp); put(S+'Arm',frame(el-A,h),A); F = frame(w-el,h); fd = unit(unit(w-el)+np.array([0,-.25,0])*rec+np.array([0,-.15,0])*ext); HR = frame(fd,-s*(np.array([-s*1.,-.25,0])*(1-rec)+np.array([-s*.5,-.6,.6])*rec))
        rel = np.einsum('tji,tjk->tik',F,HR)@(rest[I[S+'ForeArm']].T@rest[I[S+'Hand']]).T; q = R.from_matrix(rel).as_quat(); tw = 2*np.arctan2(q[:,0],q[:,3]); tw = np.unwrap((tw+np.pi)%(2*np.pi)-np.pi); put(S+'ForeArm',F@R.from_rotvec(np.c_[tw*.55,tw*0,tw*0]).as_matrix(),el); put(S+'Hand',HR,w)
        for fn in ('Thumb','Index','Middle','Ring','Pinky'):
            for j in range(3): b = S+'Hand'+fn+str(j+1); par = S+'Hand' if j==0 else S+'Hand'+fn+str(j); put(b,X[:,I[par],:3,:3]@rest[I[par]].T@rest[I[b]],child(par,b))
        k = 3*ph+p; th = 7*np.sin(k); kn = 14+13*np.sin(k-1.1); ax = R.from_matrix(hipR)   # six-beat flutter: hip leads, knee and ankle follow
        up_ = (ax*rz('x',4+th)).as_matrix(); lo = (ax*rz('x',4+th+kn)).as_matrix(); ft = (ax*rz('x',52+th+kn*1.2)).as_matrix(); ps = np.array([0,0,0])
        put(S+'UpLeg',up_@rest[I[S+'UpLeg']],child('Hips',S+'UpLeg')); put(S+'Leg',lo@rest[I[S+'Leg']],child(S+'UpLeg',S+'Leg')); put(S+'Foot',ft@rest[I[S+'Foot']],child(S+'Leg',S+'Foot')); put(S+'ToeBase',ft@rest[I[S+'ToeBase']],child(S+'Foot',S+'ToeBase'))
    c = Clip(sk,from_world(sk,X),H); c.miss = {}; return c
def loops():
    L = {}; D = 1.8; w = lambda t,k=1,p=0: np.sin(2*np.pi*k*t/D+p); st = lambda *a: np.stack(np.broadcast_arrays(*a),-1)
    # treading water: root y=0 is the surface, chin just above it. Sculling arms, alternating egg-beater legs
    Y = -1.50
    L['tread'] = (D, dict(hip=lambda t: st(.012*w(t),Y+.02*w(t,2),0*t), hr=lambda t: st(4*w(t),8+0*t,2*w(t)), ch=lambda t: st(-5*w(t),6+0*t,-2*w(t)), hd=lambda t: st(3*w(t),-6+2*w(t,2),0*t),
        lh=lambda t: st(.44+.15*w(t,2),1.30+Y+.02*w(t,2,1.6),.34-.03*w(t,2)), rh=lambda t: st(-.44+.15*w(t,2,.4),1.30+Y+.02*w(t,2,2.2),.34+.03*w(t,2)), lf=(.35,-.1,1), rf=(-.35,-.1,1), lt=lambda t: st(-1+0*t,.45*w(t,2,1.5),0*t), rt=lambda t: st(1+0*t,.45*w(t,2,-1.5),0*t), lp=(1,-.6,-.4), rp=(-1,-.6,-.4), lc=.08, rc=.08,
        la=lambda t: st(.19+.10*w(t,1,1.57),Y+.20+.12*w(t),.10+.17*w(t,1,.8)), ra=lambda t: st(-.19+.10*w(t,1,1.57),Y+.20-.12*w(t),.10-.17*w(t,1,.8)), ly=16, ry=-16, lq=lambda t: 40+18*w(t,1,1), rq=lambda t: 40-18*w(t,1,1), lk=22, rk=-22), dict(loop=True))
    return L
def cars():
    C = {}
    # carjack: step in, reach through the door, grab with both hands, haul back with the whole body and throw to the side
    C['carjack'] = (.9, seq({},.9,
        (.16,dict(hip=(.0,-.12,.12),hr=(0,16,0),ch=(0,20,0),hd=(0,4,0),lh=(.16,1.14,.66),rh=(-.14,1.18,.66),lf=(-.1,-.15,1),rf=(.1,-.1,1),lt=(-.5,.8,0),rt=(.5,.8,0),lp=(.7,-1,0),rp=(-.7,-1,0),la=(.13,.05,.30),lq=5,rq=22,lc=.1,rc=.1)),
        (.26,dict(hip=(.0,-.14,.17),hr=(0,20,0),ch=(0,24,0),hd=(0,4,0),lh=(.13,1.10,.78),rh=(-.11,1.14,.78),la=(.13,0,.42),lq=0,rq=34,lc=.9,rc=.9)),
        (.36,dict(hip=(.0,-.17,.13),hr=(0,16,0),ch=(0,20,0),hd=(0,6,0),lh=(.12,1.10,.74),rh=(-.10,1.13,.74),la=(.13,0,.42),lc=1,rc=1,rq=28)),
        (.54,dict(hip=(-.05,-.17,-.10),hr=(-24,-8,0),ch=(-26,-4,-4),hd=(-10,10,0),lh=(.02,1.10,.38),rh=(-.36,1.14,.16),la=(.13,0,.42),rq=4,lp=(1,-.7,0),rp=(-1,-.6,-.4),lc=1,rc=1)),
        (.64,dict(hip=(-.07,-.13,-.12),hr=(-46,-2,0),ch=(-34,4,-4),hd=(-40,12,0),lh=(-.24,1.02,.32),rh=(-.56,1.02,-.06),la=(.13,.0,.42),lq=14,rq=2,lc=.5,rc=.5)),
        (.78,dict(hip=(-.02,-.05,-.03),hr=(-18,2,0),ch=(-12,4,0),hd=(-14,6,0),lh=(.10,1.0,.24),rh=(-.36,.95,.06),la=(.12,.05,.26),lq=20,lc=.3,rc=.3))), dict(impact=.36))
    return C
def getin(sk, drive):
    """starts standing 0.75 m outside the driver's door facing the car (+Z = into the car); ends in the `drive` pose, hips 0.75 m ahead, turned 90 deg left"""
    end = R.from_euler('y',90,degrees=True); W = sk.fk(drive.q[:1],drive.hips[:1])[0]; E = {}; o = np.array([-drive.hipsOffset[2],0,.75+drive.hipsOffset[0]])
    pt = lambda n: end.apply(W[sk.i[n],:3,3])+o; hp = pt('Hips')-[0,.895,0]; I = sk.i
    fl,fr = pt('LeftToeBase'),pt('RightToeBase'); fl[1] -= .002; fr[1] -= .002
    K = seq({},1.,
        (.13,dict(hip=(.02,-.03,.02),hr=(0,5,0),ch=(-6,8,0),hd=(8,14,0),rh=(-.10,1.00,.50),rf=(.1,-.1,1),rt=(.6,.7,0),rc=.2)),
        (.20,dict(hip=(.02,-.03,.02),rh=(-.10,1.00,.52),rc=.95)),
        (.36,dict(hip=(-.02,-.04,-.10),hr=(-22,2,0),ch=(-18,2,0),hd=(-6,12,0),rh=(-.42,1.02,.16),rf=(.3,-.1,1),lh=(.28,.98,.14),la=(.13,0,.10),ra=(-.20,.05,.0),rq=18)),
        (.46,dict(hip=(.0,-.06,.04),hr=(6,8,0),ch=(6,12,0),hd=(30,12,0),rh=(-.44,1.04,.30),lh=(.30,1.24,.42),lf=(-.1,.2,1),lt=(-.7,.6,0),la=(.13,0,.10),ra=(-.12,.24,.30),ry=10,rq=26,lc=.3,rc=.5)),
        (.60,dict(hip=(hp[0]*.6,-.22,.42),hr=(48,22,-6),ch=(8,24,0),hd=(74,16,0),rh=(-.16,1.16,.66),lh=(.34,1.10,.46),la=(.15,0,.10),ra=(fr[0]*.8,.16,.74),ry=62,rq=8,ly=30,lq=30)),
        (.76,dict(hip=(hp[0],hp[1]*.93,hp[2]),hr=(84,6,0),ch=(2,14,0),hd=(90,8,0),rh=(.20,1.02,.92),lh=(.34,1.00,.52),la=(.40,.24,.40),ra=(fr[0],fr[1],fr[2]),ry=80,rq=0,ly=66,lq=34)),
        (.88,dict(hip=tuple(hp),hr=(90,0,0),ch=(0,4,0),hd=(90,4,0),lh=(.36,1.06,.60),rh=(.36,1.06,.90),la=(fl[0]*.98,fl[1]+.07,fl[2]),ra=(fr[0],fr[1],fr[2]),ly=84,lq=4,ry=88,lc=.6,rc=.6)))
    fin = dict(hip=tuple(hp),hr=(90,0,0),hd=(90,0,0),la=tuple(fl),ra=tuple(fr),ly=90,ry=90)
    for k,v in K.items(): K[k] = v[:-1]+[(1.,fin.get(k,v[-2][1]))]
    t,P = curves(1.,K); c = solve(sk,t,P); q1 = drive.q[0].copy(); q1[0] = (end*R.from_quat(q1[0])).as_quat(); h1 = end.apply(drive.hips[0])+o
    for i,x in enumerate(t): w = np.clip((x-.74)/.26,0,1); w = w*w*(3-2*w); c.q[i] = slerp(c.q[i],q1,w); c.hips[i] = c.hips[i]*(1-w)+h1*w
    c.q = fix(c.q); c.end = h1; return c
