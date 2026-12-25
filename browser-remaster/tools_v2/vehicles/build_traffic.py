"""Original traffic vehicles. Each body is a cubic B-spline skin over a hand-written control cage,
then lamps, glass, shut lines, grille and arches are cut into it by projection."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *; from soup import *; from parts import *
from meta import record
import parts
from split import ship
def bspline(C,su,sv):
    """C[stations][rows][3] half cage (x>=0), centre lines at both station ends and at the last row"""
    m=np.array([-1,1,1.]); C=np.asarray(C,float)
    C=np.concatenate([C[1:2]*m,C,C[-2:-1]*m],0); C=np.concatenate([2*C[:,:1]-C[:,1:2],C,C[:,-2:-1]*m],1)
    def B(n,sub):
        ts=np.concatenate([i+np.arange(sub[i])/sub[i] for i in range(n)]+[[n]]); W=np.zeros((len(ts),n+3))
        for k,t in enumerate(ts):
            i=min(int(t),n-1);f=t-i; W[k,i:i+4]=[(1-f)**3/6,(3*f**3-6*f*f+4)/6,(-3*f**3+3*f*f+3*f+1)/6,f**3/6]
        return W
    ns,nr=C.shape[0]-3,C.shape[1]-3
    return np.einsum('ai,bj,ijk->abk',B(ns,su if isinstance(su,list) else [su]*ns),B(nr,sv if isinstance(sv,list) else [sv]*nr),C)
def low(y,w,zb,mid,sh,belt,xb,yy=None):
    yy=yy or [y]*6; z=[zb,zb,zb+.15,mid,sh,belt]; x=[w-.13,w-.035,w,w+.004,w-.004,xb]
    return [(x[i],yy[i],z[i]) for i in range(6)]
def ray(s,axis,u,v,sign=1):
    """outermost surface coordinate along axis at (u,v)"""
    ij={'x':(1,2),'y':(0,2),'z':(0,1)}[axis]; k='xyz'.index(axis); A=s.P[:,0][:,ij];B=s.P[:,1][:,ij];C=s.P[:,2][:,ij]; p=np.array([u,v])
    d=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]); d=np.where(abs(d)<1e-12,1e-12,d)
    a=((B[:,1]-C[:,1])*(p[0]-C[:,0])+(C[:,0]-B[:,0])*(p[1]-C[:,1]))/d; b=((C[:,1]-A[:,1])*(p[0]-C[:,0])+(A[:,0]-C[:,0])*(p[1]-C[:,1]))/d; m=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1+1e-6)
    t=a*s.P[:,0,k]+b*s.P[:,1,k]+(1-a-b)*s.P[:,2,k]; return (t[m]*sign).max()*sign if m.any() else None
SIDE=lambda c,n:np.abs(n[:,0])>.42
TOP=lambda c,n:n[:,2]>.12
FRONT=lambda c,n:(n[:,1]<-.10)&(c[:,1]<-1.4)
REAR=lambda c,n:(n[:,1]>.10)&(c[:,1]>1.4)

def sedan_cage(kind):
    F=lambda x,dy,z5,ux:[(max(0,x-.06 if x else 0),-2.16+dy,.20),(x,-2.25+dy,.205),(x,-2.32+dy,.34),(x,-2.325+dy,.50),(x*.985,-2.30+dy,.63),(x*.95,-2.22+dy,z5)]+[(x*.95*q,-2.22+dy*q**2-.012*(1-q),z5+.012*(1-q)) for q in ux]
    q3=(.66,.33,0)
    C=[F(0,0,.715,q3),F(.40,.018,.715,q3),F(.70,.10,.72,q3)]
    C.append(low(-2.0,.865,.20,.50,.65,.745,.775,[-1.98,-2.03,-2.06,-2.06,-2.04,-1.99])+[(.56,-2.07,.768),(.30,-2.13,.782),(0,-2.16,.786)])
    C.append(low(-1.78,.895,.20,.50,.69,.795,.80)+[(.58,-1.80,.825),(.30,-1.82,.845),(0,-1.83,.85)])
    C.append(low(-1.36,.915,.20,.51,.73,.865,.815)+[(.60,-1.38,.895),(.31,-1.40,.915),(0,-1.41,.92)])
    C.append(low(-.98,.915,.19,.51,.75,.915,.825)+[(.67,-1.03,.94),(.36,-1.13,.955),(0,-1.17,.96)])
    C.append(low(-.78,.913,.19,.51,.76,.93,.828)+[(.668,-.90,.985),(.37,-1.00,1.005),(0,-1.04,1.01)])
    C.append(low(-.40,.91,.19,.51,.765,.945,.83)+[(.60,-.20,1.365),(.37,-.28,1.43),(0,-.32,1.45)])
    C.append(low(-.05,.91,.19,.51,.77,.955,.83)+[(.60,.02,1.40),(.37,-.02,1.462),(0,-.03,1.482)])
    C.append(low(.45,.912,.19,.51,.775,.965,.828)+[(.60,.45,1.412),(.37,.45,1.472),(0,.45,1.492)])
    if kind=='sedan':
        C.append(low(.95,.918,.19,.52,.785,.98,.822)+[(.59,.86,1.38),(.36,.92,1.44),(0,.95,1.46)])
        C.append(low(1.18,.92,.195,.52,.79,.985,.815)+[(.585,1.08,1.31),(.36,1.18,1.365),(0,1.21,1.385)])
        C.append(low(1.45,.918,.20,.53,.79,.99,.80)+[(.66,1.60,1.025),(.38,1.72,1.03),(0,1.76,1.035)])
        C.append(low(1.72,.90,.21,.54,.79,.985,.785)+[(.64,1.82,1.005),(.36,1.90,1.012),(0,1.93,1.015)])
        C.append(low(2.02,.87,.23,.55,.785,.975,.755,[2.02,2.05,2.08,2.09,2.09,2.06])+[(.55,2.17,.99),(.3,2.23,1.0),(0,2.26,1.003)])
        z5,yt=.975,2.31
    else:
        C.append(low(.95,.918,.19,.52,.785,.975,.826)+[(.60,.95,1.415),(.37,.95,1.475),(0,.95,1.495)])
        C.append(low(1.36,.92,.195,.52,.79,.985,.822)+[(.592,1.40,1.40),(.36,1.42,1.458),(0,1.43,1.478)])
        C.append(low(1.66,.912,.21,.53,.79,.99,.815)+[(.58,1.74,1.355),(.355,1.80,1.41),(0,1.82,1.43)])
        C.append(low(1.84,.90,.22,.54,.79,.99,.80)+[(.59,1.90,1.30),(.36,1.98,1.35),(0,2.0,1.37)])
        C.append(low(2.02,.875,.23,.55,.79,.985,.775,[2.02,2.05,2.08,2.09,2.09,2.05])+[(.645,2.13,1.02),(.36,2.20,1.02),(0,2.225,1.02)])
        z5,yt=.98,2.27
    G=lambda x,dy:[(max(0,x-.06 if x else 0),2.17-dy,.24),(x,2.25-dy,.245),(x,2.335-dy,.38),(x,2.345-dy,.54),(x*.985,2.335-dy,.76),(x*.95,yt-dy,z5)]+[(x*.95*q,yt-dy*q*q+.01*(1-q),z5+.005*(1-q)) for q in q3]
    C+= [G(.70,.11),G(.40,.02),G(0,0)]
    return C
def van_cage():
    q3=(.66,.33,0)
    F=lambda x,dy:[(max(0,x-.06 if x else 0),-2.44+dy,.24),(x,-2.54+dy,.245),(x,-2.60+dy,.40),(x,-2.605+dy,.60),(x*.985,-2.575+dy,.86),(x*.95,-2.48+dy,1.0)]+[(x*.95*q,-2.48+dy*q*q-.012*(1-q),1.0+.014*(1-q)) for q in q3]
    C=[F(0,0),F(.45,.02),F(.76,.11)]
    C.append(low(-2.25,.925,.24,.62,.90,1.04,.84,[-2.24,-2.29,-2.33,-2.33,-2.30,-2.24])+[(.60,-2.33,1.06),(.32,-2.38,1.08),(0,-2.41,1.085)])
    C.append(low(-2.02,.965,.24,.62,.92,1.10,.875)+[(.64,-2.06,1.13),(.33,-2.09,1.15),(0,-2.10,1.155)])
    C.append(low(-1.62,.99,.23,.62,.95,1.165,.90)+[(.74,-1.70,1.21),(.40,-1.80,1.23),(0,-1.83,1.235)])
    C.append(low(-1.42,.995,.22,.62,.96,1.18,.905)+[(.74,-1.56,1.29),(.41,-1.67,1.31),(0,-1.70,1.315)])
    C.append(low(-1.0,.998,.22,.62,.97,1.20,.918)+[(.755,-.98,1.97),(.45,-1.08,2.07),(0,-1.12,2.095)])
    C.append(low(-.70,1.0,.22,.62,.98,1.21,.925)+[(.775,-.70,2.06),(.46,-.75,2.15),(0,-.77,2.175)])
    for y in(-.2,.5,1.2,1.85): C.append(low(y,1.0,.22 if y<1.5 else .24,.62,.98,1.22,.94)+[(.80,y,2.11),(.48,y,2.19),(0,y,2.215)])
    C.append(low(2.30,.995,.25,.62,.98,1.22,.935)+[(.795,2.28,2.105),(.47,2.28,2.18),(0,2.28,2.205)])
    C.append(low(2.52,.965,.25,.62,.98,1.22,.905,[2.48,2.53,2.55,2.55,2.545,2.53])+[(.765,2.47,2.06),(.45,2.48,2.13),(0,2.48,2.155)])
    # rear wall: rows climb to the roof edge
    G=lambda x,dy:[(max(0,x-.05 if x else 0),2.50-dy,.25),(x,2.60-dy,.255),(x,2.64-dy,.42),(x,2.63-dy,.62),(x*.99,2.625-dy,.98),(x*.95,2.61-dy,1.22)]+[(x*.86,2.56-dy,2.03),(x*.60,2.54-dy,2.10),(0,2.535,2.125)]
    C+=[G(.84,.03),G(.45,0),G(0,0)]
    return C

def arches(s,hubs,r,flare=.014):
    def f(p):
        for hy,hz in hubs:
            d=np.hypot(p[:,1]-hy,p[:,2]-hz); p[:,0]+=np.sign(p[:,0])*flare*np.exp(-(np.maximum(0,d-r-.02)/.05)**2)*(np.abs(p[:,0])>.6)*(p[:,2]>.2)
        return p
    return s.warp(f)
def cut_arches(s,hubs,r,xi=.50,zm=.17):
    wells=Soup(); top=s.copy()
    for hy,hz in hubs:
        ring=[(hy+(r+.022)*math.cos(t),hz+(r+.022)*math.sin(t)) for t in np.linspace(0,2*math.pi,33)[:-1]]
        s=s.cut(ring,'x','trimlip',lambda c,n:np.abs(c[:,0])>.45); circ=[(hy+r*math.cos(t),hz+r*math.sin(t)) for t in np.linspace(0,2*math.pi,33)[:-1]]
        s=s.cut(circ,'x',None,lambda c,n:np.abs(c[:,0])>.45); s.M[s.M=='trimlip']='paint'
        # inner well following the opening's edge
        A=np.linspace(math.radians(-32),math.radians(212),26); rows=[]
        q=s.P.reshape(-1,3); d=np.hypot(q[:,1]-hy,q[:,2]-hz); q=q[(np.abs(d-r)<.012)&(q[:,0]>.5)]; an=np.arctan2(q[:,2]-hz,q[:,1]-hy)
        for a in A:
            e=np.abs((an-a+math.pi)%(2*math.pi)-math.pi); xo=q[e.argmin(),0] if e.min()<.35 else .86
            y,z=hy+(r+.001)*math.cos(a),max(zm,hz+(r+.001)*math.sin(a)); z2=min([z]+[q_-.02 for q_ in(ray(top,'z',xi,y),ray(top,'z',(xi+xo)/2,y)) if q_ and q_>hz]); rows.append([(xi,y,z2),(xo-.045,y,z2+(z-z2)*.5),(xo-.001,y,z)])
        w=quads(rows,'underbody',angle=60); m=((w.cen()-[0,hy,hz])*[0,1,1]*w.fn()).sum(); w=w.flip() if m>0 else w
        cap=Soup([[(xi,hy,hz),rows[i][0],rows[i+1][0]] for i in range(len(rows)-1)],None,'underbody'); 
        if cap.fn()[:,0].mean()<0: cap.flip()
        wells=wells+w+cap.smooth()
    return s,wells
def rim_wheel(R,w,rr,style,n=24):
    """returns hub-centred wheel, +X outside"""
    s=tyre(R,w,rr,n,8); xo=w/2-.012
    s+=lathe_x([(-w*.40,rr+.004),(-w*.2,rr-.02),(w*.30,rr-.022),(xo-.012,rr-.006),(xo,rr+.004)],'rim',n,angle=50).flip()
    s+=lathe_x([(xo-.012,rr+.002),(xo+.003,rr+.003),(xo+.003,rr-.008),(xo-.02,rr-.014)],'rim',n,angle=50)
    if style=='steel':
        s+=lathe_x([(xo-.05,rr-.012),(xo-.045,rr*.80),(xo-.018,rr*.66),(xo-.02,rr*.52),(xo-.055,rr*.42),(xo-.05,rr*.30),(xo-.02,rr*.27),(xo-.012,.0)],'rim',n,angle=50)
        for i in range(10): a=2*math.pi*i/10; s+=poly_prism(circle(rr*.60*0+rr*.80*math.cos(a),rr*.80*math.sin(a),rr*.075,6),'x',xo-.060,xo-.030,'gap')
        return s
    k={'five':5,'twin':10,'multi':7}[style]; hw={'five':.045,'twin':.020,'multi':.030}[style]
    for i in range(k):
        a=2*math.pi*(i+(.22 if style=='twin' and i%2 else 0))/k; G=[]
        for r,wd,x in((rr*.14,hw*1.15,xo-.026),(rr*.55,hw*.85,xo-.020),(rr*.965,hw*1.15,xo-.006)):
            G.append([(x-.04,r,-wd),(x-.006,r,-wd),(x,r,-wd+.008),(x,r,wd-.008),(x-.006,r,wd),(x-.04,r,wd)])
        q=quads(G,'rim',angle=35); 
        if q.fn()[q.cen()[:,0]>xo-.03][:,0].mean()<0: q.flip()
        s+=q.rot('x',math.degrees(a))
    s+=lathe_x([(xo-.06,rr*.24),(xo-.024,rr*.22),(xo-.016,rr*.15),(xo-.014,0)],'rim',14,angle=40)
    s+=lathe_x([(xo-.10,rr*.86),(xo-.095,rr*.80),(xo-.095,0)],'brake',20,angle=40)   # disc behind the spokes
    return s
def finish(half): return half+half.mirrored()

def body(kind):
    van=kind=='van'
    if van: C=van_cage(); hubs=[(-1.72,.36),(1.58,.36)]; R,wt,rr=.36,.225,.232; ar=.405; tx=.86
    else: C=sedan_cage(kind); hubs=[(-1.38,.338),(1.36,.338)]; R,wt,rr=.338,.220,.240; ar=.376; tx=.785
    G=bspline(C,3 if not van else 3,3); s=quads(G,'paint',angle=60)
    m=np.abs(s.fn()[:,0])>.7
    if (s.fn()[m][:,0]).mean()<0: s.flip()
    s=arches(s,hubs,ar).smooth(48); X=lambda y,z:ray(s0,'x',y,z)
    s0=s.copy(); s,W=cut_arches(s,hubs,ar)
    A=Soup(); X_=Soup(); g=.0065
    P_=['paint']
    if van:
        # lower cladding
        s=s.cut([(-3,.0),(3,.0),(3,.40),(-3,.40)],'x','trim',None,P_)
        s=s.cut([(-1.60,1.225),(-1.36,1.215),(-.34,1.245),(-.34,1.86),(-.98,1.84),(-1.10,1.74)],'x','trim',SIDE,P_)
        s=s.cut([(-1.27,1.27),(-1.12,1.262),(-1.12,1.60)],'x','glass',SIDE,['trim']); s=s.cut([(-1.085,1.262),(-.375,1.28),(-.375,1.825),(-.95,1.81),(-1.085,1.68)],'x','glass',SIDE,['trim'])
        ws=[(0,-1.79),(.42,-1.77),(.70,-1.69),(.735,-1.62),(.70,-1.12),(.40,-1.15),(0,-1.17)]; wsi=[(0,-1.755),(.42,-1.735),(.675,-1.665),(.70,-1.60),(.665,-1.145),(.40,-1.18),(0,-1.20)]
        rear=None
        s=s.cut([(0,1.24),(.045,1.24),(.045,1.25),(.70,1.25),(.70,1.86),(0,1.86)][2:5]+[(.045,1.86)],'y','trim',REAR,P_); s=s.cut([(.085,1.29),(.665,1.29),(.665,1.82),(.085,1.82)],'y','glass',REAR,['trim'])
        doors=[[(-1.32,.42),(-1.32,1.22),(-1.12,1.90),(-.98,1.95),(-.30,1.96)],[(-.30,1.96),(-.30,.42)],[(-.30,.42),(-1.32,.42)],[(.92,.42),(.92,1.98),(-.26,1.98)],[(.92,.42),(-.30,.42)]]
        if True: doors+=[[(-.22,1.32),(2.25,1.32)]]          # sliding-door rail and swage
        for d in doors: s=s.line(d,g if d[0]!=(-.22,1.32) else .016,'x','gap',SIDE,P_+['trim'] if False else P_)
        s=s.line([(.006,.40),(.006,2.05)],.010,'y','gap',REAR,['paint','trim']); s=s.line([(.76,.42),(.76,1.93),(.0,1.955)],g,'y','gap',REAR,P_)
        s=s.line([(0,-2.40),(.60,-2.33),(.80,-2.12),(.80,-1.87),(.42,-1.92),(0,-1.93)],g,'z','gap',TOP,P_)
        # tail lamps: tall stacks on the corners
        TL=[(.835,.78),(1.05,.78),(1.05,1.36),(.835,1.36)]; s=s.cut(TL,'y','taillight',REAR,P_); s=s.cut([(.835,.93),(1.05,.93),(1.05,1.02),(.835,1.02)],'y','indicator',REAR,['taillight']); s=s.cut([(.835,.83),(1.05,.83),(1.05,.92),(.835,.92)],'y','reverse',REAR,['taillight'])
        HL=[(.52,.86),(.56,.76),(.98,.80),(1.05,1.02),(.80,1.0)]
        dr=[(.60,.80,.66,.90),(.70,.81,.76,.92)]; drl=[(.55,.775),(.95,.805),(.955,.82),(.552,.79)]
        gr=[(-.50,.70),(.50,.70),(.50,.885),(-.50,.885)]; lo=[(-.62,.42),(.62,.42),(.56,.56),(-.56,.56)]; nsl=4
        fog=None
    else:
        s=s.cut([(-3,.0),(3,.0),(3,.265),(-3,.265)],'x','trim',None,P_)
        if kind=='sedan':
            O_=[(-.80,.955),(-.60,.945),(1.02,.985),(1.33,1.02),(1.08,1.235),(.84,1.33),(.35,1.375),(-.05,1.36),(-.26,1.30)]
            panes=[[(-.52,.985),(.225,1.0),(.225,1.345),(-.04,1.33),(-.235,1.275)],[(.295,1.0),(.90,1.018),(.90,1.275),(.80,1.31),(.35,1.347),(.295,1.347)],[(.935,1.02),(1.245,1.035),(1.055,1.21),(.935,1.262)]]
            pre=[(-.70,.98),(-.56,.985),(-.56,1.07)]
        else:
            O_=[(-.80,.955),(-.60,.945),(1.02,.98),(1.80,1.02),(1.70,1.20),(1.52,1.305),(1.0,1.37),(.35,1.38),(-.05,1.36),(-.26,1.30)]
            panes=[[(-.52,.985),(.225,1.0),(.225,1.347),(-.04,1.33),(-.235,1.275)],[(.295,1.0),(.98,1.013),(.98,1.34),(.35,1.35),(.295,1.35)],[(1.04,1.02),(1.72,1.045),(1.65,1.18),(1.49,1.275),(1.04,1.333)]]
            pre=[(-.70,.98),(-.56,.985),(-.56,1.07)]
        s=s.cut(O_,'x','trim',lambda c,n:SIDE(c,n)&(c[:,2]>.9),P_)
        for p in panes+[pre]: s=s.cut(p,'x','glass',SIDE,['trim'])
        s=s.line([(-.78,.948),(-.60,.938),(1.02,.978),(1.32 if kind=='sedan' else 1.80,1.012)],.012,'x','chrome',SIDE,['paint','trim'])
        ws=[(0,-1.115),(.36,-1.075),(.555,-.975),(.592,-.88),(.555,-.36),(.33,-.40),(0,-.425)]; wsi=[(0,-1.08),(.36,-1.045),(.535,-.945),(.562,-.87),(.525,-.385),(.33,-.43),(0,-.455)]
        if kind=='sedan': rear=([(0,1.04),(.33,1.02),(.53,.98),(.60,1.44),(.57,1.52),(.35,1.62),(0,1.655)],[(0,1.07),(.33,1.05),(.505,1.01),(.57,1.44),(.545,1.495),(.35,1.59),(0,1.625)])
        elif 0: rear=([(0,1.93),(.34,1.90),(.545,1.84),(.60,2.02),(.56,2.07),(.34,2.13),(0,2.155)],[(0,1.95),(.34,1.92),(.52,1.865),(.575,2.02),(.54,2.05),(.34,2.11),(0,2.135)])
        if kind!='sedan':
            rear=None; hz=lambda c,n:REAR(c,n)&(c[:,2]>1.); s=s.cut([(-.6,1.045),(.60,1.045),(.535,1.345),(.40,1.385),(-.40,1.385)],'y','trim',hz,P_); s=s.cut([(-.6,1.075),(.565,1.075),(.51,1.32),(.38,1.355),(-.38,1.355)],'y','glass',hz,['trim'])
        doors=[[(-.79,.94),(-.83,.82),(-.83,.40),(-.78,.275)],[(-.78,.285),(1.0,.285)],[(.26,.965),(.27,.285)],[(1.03,.98),(1.10,.86),(1.04,.72),(.93,.58),(.90,.42),(.92,.285)]]
        for d in doors: s=s.line(d,g,'x','gap',SIDE,P_+['chrome'])
        pass
        s=s.line([(0,-2.155),(.45,-2.12),(.70,-1.98),(.735,-1.75),(.750,-1.16),(.42,-1.20),(0,-1.23)],g,'z','gap',TOP,P_)
        if kind=='sedan': s=s.line([(.67,1.72),(.655,2.05),(.63,2.30)],g,'z','gap',TOP,P_); s=s.line([(.635,1.0),(.60,.66),(0,.64)],g,'y','gap',REAR,P_)
        else: s=s.line([(.66,1.02),(.70,.95),(.66,.62),(0,.60)],g,'y','gap',REAR,P_)
        if kind=='sedan': TL=[(.40,.80),(.42,.775),(1.0,.765),(1.0,.875),(.44,.895),(.40,.88)]
        else: TL=[(.56,.72),(.60,.70),(1.0,.70),(1.0,.965),(.66,.955)]
        s=s.cut([(1.80,.60),(3,.60),(3,1.0),(1.90,1.0)],'x','tl0',None,P_); s=s.cut(TL,'y','taillight',lambda c,n:(n[:,1]>.02),['tl0']); s.M[s.M=='tl0']='paint'
        if kind=='sedan':
            s=s.cut([(.40,.822),(.62,.818),(.62,.845),(.40,.848)],'y','reverse',REAR,['taillight']); s=s.cut([(.64,.817),(1.0,.81),(1.0,.838),(.64,.845)],'y','indicator',REAR,['taillight'])
            s=s.cut([(0,.832),(.40,.832),(.40,.842),(0,.842)],'y','chrome',REAR,P_)
        else: s=s.cut([(.5,.78),(1.0,.78),(1.0,.81),(.5,.81)],'y','reverse',REAR,['taillight']); s=s.cut([(.5,.82),(1.0,.82),(1.0,.85),(.5,.85)],'y','indicator',REAR,['taillight'])
        s=s.cut([(-1,.30),(.56,.30),(.62,.40),(-1,.40)],'y','trim',REAR,P_)
        if kind=='sedan': HL=[(.46,.60),(.50,.565),(.80,.585),(.95,.64),(.90,.70),(.50,.655)]; dr=[(.55,.585,.62,.645),(.66,.592,.73,.655)]; drl=[(.47,.640),(.78,.668),(.78,.679),(.48,.651)]; gr=[(-.44,.47),(.44,.47),(.47,.60),(.42,.655),(-.42,.655)]; nsl=5
        else: HL=[(.44,.57),(.48,.535),(.76,.54),(.95,.60),(.92,.70),(.46,.665)]; dr=[(.52,.56,.60,.64),(.65,.565,.73,.648)]; drl=[(.47,.650),(.78,.672),(.78,.683),(.47,.661)]; gr=[(-.40,.58),(.40,.58),(.40,.655),(-.40,.655)]; nsl=2
        lo=[(-.58,.29),(.58,.29),(.50,.40 if kind=='sedan' else .47),(-.50,.40 if kind=='sedan' else .47)]
        fog=[(.64,.33),(.80,.35),(.78,.43),(.62,.41)]
    # windscreen and rear screen, seen from above
    s=s.cut(ws,'z','trim',lambda c,n:(n[:,2]>.12)&(c[:,1]<0)&(c[:,2]>.9),P_+['gap']); s=s.cut(wsi,'z','glass',lambda c,n:(n[:,2]>.12)&(c[:,1]<0),['trim'])
    if rear: s=s.cut(rear[0],'z','trim',lambda c,n:(n[:,2]>.05)&(c[:,1]>.8)&(c[:,2]>.98),P_+['gap']); s=s.cut(rear[1],'z','glass',lambda c,n:(n[:,2]>.05)&(c[:,1]>.8)&(c[:,2]>.98),['trim'])
    fr=lambda c,n:(n[:,1]<-.06)&(c[:,1]<-1.6)
    # head lamps: clear cover on the original surface, black bowl behind with projector and light blade
    hx=-1.76 if not van else -2.06; L0=s.cut([(-3,.4),(hx-.10,.4),(hx+.04,1.2),(-3,1.2)],'x','hl0',None,P_).cut(HL,'y','lens',fr,['hl0']); cover=L0.sel(L0.M=='lens')
    s=s.cut([(-3,.4),(hx-.10,.4),(hx+.04,1.2),(-3,1.2)],'x','hl0',None,P_); s=s.cut(HL,'y','lampbox',fr,['hl0']); s.M[s.M=='hl0']='paint'
    for x0,z0,x1,z1 in dr: s=s.cut([(x0-.008,z0-.006),(x1+.008,z0-.006),(x1+.008,z1+.006),(x0-.008,z1+.006)],'y','reflector',fr,['lampbox']); s=s.cut([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],'y','headlight',fr,['reflector'])
    s=s.cut(drl,'y','headlight',fr,['lampbox','reflector'])
    for mm,dd in(('lampbox',.028),('reflector',.018),('headlight',.014)): s=s.extrude_in(mm,dd,'paint_black',(0,1,0))
    s.M[s.M=='lampbox']='paint_black'
    # grille and lower intake: bars stay on the surface, the rest sinks
    for poly,nb,hz in((gr,nsl,1),(lo,3,1)):
        s=s.cut(poly,'y','sink',fr,['paint','trim']); z0,z1=poly[0][1],max(p[1] for p in poly)
        for i in range(nb):
            z=z0+(z1-z0)*(i+.5)/nb; s=s.line([(-.6,z),(.6,z)],.011,'y','bar',fr,['sink'])
        s=s.extrude_in('sink',.05,'trim',(0,1,0)); s.M[s.M=='sink']='gap'; s.M[s.M=='bar']='chrome' if (poly is gr and kind=='sedan') else 'trim'
    if fog: s=s.cut(fog,'y','sink',fr,P_); s=s.extrude_in('sink',.02,'trim',(0,1,0)); s.M[s.M=='sink']='gap'
    s=s.extrude_in('glass',.005,'rubber'); s=s.extrude_in('gap',.006,'gap')
    glass=simplify(s.sel(s.M=='glass'),2)+simplify(cover,2); s=s.sel(s.M!='glass')
    # door handles, mirrors, wipers
    hs=[(.10,.845),(.80,.86)] if not van else [(-.48,1.10),(-.13,1.10)]
    for q_,(y,z) in enumerate(hs):
        x=X(y,z); H_=box(x+.008,y,z,.018,.19,.024,'paint' if not van else 'trim',.006)
        if q_==0: X_+=H_
        else: A+=H_
    if van: X_+=mirror(1,1.075,-1.36,1.33,'trim',foot=(.02,.03,-.06),lite=True,size=(.17,.12,.27))
    else: X_+=mirror(1,.985,-.60,1.015,'paint',foot=(.03,.05,-.05),lite=True,size=(.21,.13,.135))
    # floor pan with cut-outs for the wheels
    y0,y1=(-2.16,2.17) if not van else (-2.44,2.50); f=quads([[(0,y,.205),(.42,y,.205),(.80 if not van else .88,y,.205)] for y in np.linspace(y0,y1,7)],'underbody')
    if f.fn()[:,2].mean()>0: f.flip()
    for hy,hz in hubs: f=f.cut([(.50,hy-ar),(1.2,hy-ar),(1.2,hy+ar),(.50,hy+ar)],'z',None)
    n0=len(s)
    if kind=='taxi':
        s=s.cut([(-.98,.565),(.95,.565),(.95,.615),(-.98,.615)],'x','band',SIDE,['paint'])
        for i in range(5): y=-.98+i*.386; s=s.cut([(y,.565),(y+.12,.565),(y+.16,.615),(y+.04,.615)],'x','trim',SIDE,['band'])
    half=s+W+A+f; B=finish(half)+X_.mirrored(); GL=finish(glass)
    B+=tube([(-.45,1.5,.20),(-.48,y1+.07,.235)],.028,'brake',8)
    for sx in(1,-1):
        pts=[]
        for t in np.linspace(0,1,4):
            x=(.05+.52*t) if sx>0 else (-.60+.52*t); y=(-1.085 if not van else -1.765)+.055*t+ .12*abs(x)**2; z=ray(s0,'z',abs(x),y); pts.append((x,y,(z or 1)+.014))
        B+=tube(pts,.006,'trim',4)
    # plates
    fy=ray(s0,'y',.24,.44 if not van else .62,-1); ry=ray(s0,'y',.24,.50 if kind=='sedan' else .52 if not van else .78)
    pz=(.445,.52) if kind=='sedan' else (.525,.50) if not van else (.63,.78)
    B+=parts.plate(ray(s0,'y',0,pz[0],-1)-.012,pz[0],False,.44,.105); B+=parts.plate(ray(s0,'y',0,pz[1])+.012,pz[1],True,.44,.105)
    if van: B+=box(0,2.66,.44,1.7,.10,.10,'trim',.02)
    L=liner(s,(-1.62,-.02) if van else (-1.16,1.45 if kind=='sedan' else 2.1),.24,.018)
    if van:
        dk=dict(yf=-1.22,zt=1.235,hw=.86,floor=.42,seat_y=-.52,seat_z=.80); I,SW,sp=cockpit(.46,cols=('fabric','interior2'),fw=-1.30,fx=.965,mirror_at=(-1.10,1.84),tilt=36,sw=(.46,-.98,1.15),**dk)
        I+=box(0,-.05,.82,1.86,.03,.84,'interior')+box(0,-.05,1.62,1.50,.03,.78,'interior')+box(0,-.85,.40,1.8,1.6,.04,'interior'); eye=(.46,-.52,1.64)
    else:
        dk=dict(yf=-.70,zt=.985,hw=.765,floor=.25,seat_y=.12,seat_z=.44); I,SW,sp=cockpit(.37,cols=('fabric','interior2') if kind=='taxi' else ('fabric',''),rear=(1.0,.50,.96),fw=-.955,fx=.88,mirror_at=(-.27,1.315),**dk)
        I+=box(0,.25,.235,1.66,2.4,.03,'interior'); eye=(.37,.06,1.205)
        if kind=='sedan': I+=box(0,1.52,.955,1.2,.36,.02,'interior')
    WL=rim_wheel(R,wt,rr,{'sedan':'five','taxi':'multi','van':'steel'}[kind])
    if van:
        P=dict(door=dict(outline=[(-1.32,.42),(-1.32,1.22),(-1.12,1.90),(-.98,1.95),(-.30,1.96),(-.30,.42)],hinge=(-1.30,.85),sill=1.25),bonnet=dict(outline=[(0,-2.40),(.60,-2.33),(.80,-2.12),(.80,-1.87),(.42,-1.92),(0,-1.93)],zmin=.95,floor=.62,k=.5),
         bumper_F=dict(y0=1.7,side=[(-3,0),(-2.10,0),(-2.10,.60),(-3,.60)]),bumper_R=dict(y0=1.9,side=[(1.96,0),(3,0),(3,.55),(2.55,.55),(2.45,.40),(1.96,.40)],beam=.45),cab=(-1.6,0),well=.50)
    else:
        P=dict(door=dict(outline=[(-.79,.94),(-.83,.82),(-.83,.40),(-.78,.285),(.27,.285),(.26,.965),(.26,.99),(-.62,.97)],upper=[(-.80,.93),(.26,.93),(.26,1.42),(-.20,1.42),(-.80,1.02)],hinge=(-.78,.62),sill=.97),
         bonnet=dict(outline=[(0,-2.155),(.45,-2.12),(.70,-1.98),(.735,-1.75),(.750,-1.16),(.42,-1.20),(0,-1.23)],zmin=.72,floor=.45,k=.56),
         bumper_F=dict(y0=1.7,side=[(-3,0),(-1.74,0),(-1.74,.555),(-3,.555)],face=[(-.455,.5),(.455,.5),(.485,.60),(.435,.664),(-.435,.664),(-.485,.60)]),bumper_R=dict(y0=1.7,side=[(1.72,0),(3,0),(3,.60),(1.72,.60)]),cab=(-1.2,1.45 if kind=='sedan' else 2.1),well=.50)
    P.update(hubs=hubs,ar=ar,tx=tx,R=R,eye=eye,tint=kind!='taxi')
    seat_=(dk and .46 if van else .37,dk['seat_y'],dk['seat_z'])
    return B,GL,L,X_,I,SW,WL,s0,P,seat_,(*sp,.18,36 if van else 24)
def liner(half,yr,zlo,off=.018,deg=9):
    """inner skin of the cabin, light above the belt line"""
    c=half.cen(); L=half.sel((c[:,1]>yr[0])&(c[:,1]<yr[1])&(c[:,2]>zlo)&~np.isin(half.M,['underbody'])).copy(); L.M[:]='interior'; L.P-=L.N*off; L.flip(); z=L.P[:,:,2].max()-.13; L=L.smooth(60).cut([(-9,z),(9,z),(9,z+1),(-9,z+1)],'x','headliner'); return finish(simplify(L,deg))
SPEC=dict(sedan=('ffffff',.25,.36),taxi=('e9a60b',.0,.38),van=('ffffff',.0,.42))
PLATES=dict(sedan='PS 4182',taxi='TX 0316',van='PS 7705')
def build(kind,size=1024,samples=40):
    reset(); B,G,L,X_,I,SW,WL,s0,P,seat_,steer=body(kind); M=materials(*SPEC[kind]); im_extra={}
    if kind=='taxi':
        top=ray(s0,'z',0,.20); q=box(0,.05,top+.085,.62,.17,.15,'sign',.02); f=np.abs(q.fn()[:,1])>.9
        q.M[~f]='plastic_white'; sg=np.sign(q.fn()[f][:,1]); T=q.P[f]; q.UV[f]=np.stack([(T[:,:,0]*-sg[:,None])/.62+.5,(T[:,:,2]-top-.085)/.15+.5],-1); B+=q; B+=box(0,.05,top+.005,.54,.12,.025,'trim')
        from PIL import Image,ImageDraw
        a=Image.new('RGB',(512,128),(250,244,225)); d=ImageDraw.Draw(a); d.text((256,66),'TAXI',font=tex.font(104),fill=(20,22,26),anchor='mm'); im_extra['sign']=tex.enc(a)
        M['sign']=pbr('ffffff',0,.4,ao=False,base='sign'); M['sign']['emissiveTexture']=dict(tex='sign'); M['sign']['emissiveFactor']=[.35,.35,.35]
        M['band']=pbr('0f5f66',0,.4,coat=1.)      # teal wave band along the doors, an original livery
    im_extra['plate']=tex.plate(PLATES[kind]); M['rim']=pbr({'sedan':'b4b8bd','taxi':'8f9399','van':'9a9da0'}[kind],.9,.36)
    ship(kind,B,G,L,X_,I,SW,s0,P,WL,M,im_extra,seat_,steer,size,samples)
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x in SPEC] or list(SPEC); fast='--fast' in sys.argv
    for k in a: build(k,512 if fast else 1024,6 if fast else 48)
