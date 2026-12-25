"""Original cars on one pipeline: control cage -> B-spline skin -> projected cuts -> split -> GLB.
python3 build_cars.py [player_car super offroad classic pickup] [--fast]"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from build_traffic import *; from split import *
def st(y,w,zb,mid,sh,belt,xb,up,tuck=0,yy=None,cr=.022,dz=.13):
    """cage station: sill, lower body, waist, tight shoulder crease, belt, then the upper rows"""
    yy=yy or [y]*7; x=[w-.13,w-.03,w-.002,w-tuck,w,w-.003,xb]; z=[zb,zb,zb+dz,mid,sh-cr,sh+cr,belt]; return [(x[i],yy[i],z[i]) for i in range(7)]+list(up)
def end(prof,top,x,dy,sg,q3=(.66,.33,0),crown=.012,nar=None):
    """nose or tail wall: prof 7 (y,z) bottom to top; dy pulls the corner back"""
    n=nar or [0,0,0,0,0,.008,.045]; X_=[max(0,x-.06) if x else 0]+[x*(1-v) for v in n[1:]]
    return [(X_[i],p[0]-sg*dy,p[1]) for i,p in enumerate(prof)]+[(x*.95*q,top[0]-sg*dy*q*q,top[1]+crown*(1-q)) for q in q3]
def round_lamp(x,z,r,surf,sg=-1,out=.012,kind='headlight',ring='chrome',y=None):
    y=ray(surf,'y',x,z,sg,default=0) if y is None else y
    n=24 if r>.08 else 12
    s=lathe_x([(-.09,r*1.06),(out*.6,r*1.12),(out,r*1.05),(out*.8,r*.97),(-.01,r*.92)],ring,n,angle=50)
    if kind=='headlight': s+=lathe_x([(-.01,r*.93),(-.045,r*.6),(-.055,0)],'reflector',n,angle=60)+lathe_x([(-.05,r*.62),(-.020,r*.60),(-.012,r*.40),(-.010,0)],'headlight',n*2//3,angle=60)+lathe_x([(out*.7,r*.97),(out+r*.10,r*.6),(out+r*.16,0)],'lens',n*3//4,angle=80)
    else: s+=lathe_x([(-.01,r*.95),(out*.8,r*.80),(out,r*.5),(out*.9,0)],kind,n*3//4,angle=60)
    return s.rot('z',-90 if sg<0 else 90).move(x,y,z)
def lip(surf,zs,xs,out,th,mat,sg=-1,z=None,in_=.10):
    """thin blade following the bumper in plan"""
    P=[(x,ray(surf,'y',x,zs,sg,default=None)) for x in xs]; P=[p for p in P if p[1] is not None]; z=zs if z is None else z
    return fix_out(quads([[(x,y-sg*in_,z-th/2),(x,y+sg*out,z-th/2),(x,y+sg*(out+th*.4),z),(x,y+sg*out,z+th/2),(x,y-sg*in_,z+th/2)] for x,y in P],mat,angle=40))
def carve(s,poly,axis,depth,where,mats=('paint',),floor='gap',wall='trim',nb=0,bar='trim',d=None):
    s=s.cut(poly,axis,'sink',where,list(mats)); u0,u1=min(p[1] for p in poly),max(p[1] for p in poly); a0,a1=min(p[0] for p in poly)-.02,max(p[0] for p in poly)+.02
    for i in range(nb): z=u0+(u1-u0)*(i+.5)/nb; s=s.line([(a0,z),(a1,z)],min(.012,(u1-u0)/nb*.42),axis,'bar',where,['sink'])
    s=s.extrude_in('sink',depth,wall,d if d is not None else {'y':(0,1 if poly is not None else 1,0),'x':(-1,0,0),'z':(0,0,-1)}[axis]); s.M[s.M=='sink']=floor; s.M[s.M=='bar']=bar; return s
FR=lambda c,n:(n[:,1]<-.06)&(c[:,1]<-1.3)
RR_=lambda c,n:(n[:,1]>.06)&(c[:,1]>1.3)
def skin(q):
    """everything that is shared by all shells; q is the car's dict. Returns half shell, wells, half glass, plain skin"""
    G=bspline(q['cage'],q.get('su',3),q.get('sv',[2,2,2,2,2,2,3,3,3])); s=quads(G,'paint',angle=60); m=np.abs(s.fn()[:,0])>.7
    if s.fn()[m][:,0].mean()<0: s.flip()
    s=arches(s,q['hubs'],q['ar'],q.get('flare',.016))
    if 'warp' in q: s=s.warp(q['warp'])
    s=s.smooth(q.get('angle',46)); s0=s.copy(); s,W=cut_arches(s,q['hubs'],q['ar'],q['well'],max(.12,q['zfloor']-.09)); g=.0065; P_=['paint']
    if q.get('flares'):
        for hy,hz in q['hubs']: r=q['ar']+q['flares']; s=s.cut([(hy+r*math.cos(t),hz+r*math.sin(t)) for t in np.linspace(0,2*math.pi,25)[:-1]],'x','trim',lambda c,n:np.abs(c[:,0])>.45,P_)
    if 'clad' in q: s=s.cut([(-4,0),(4,0),(4,q['clad']),(-4,q['clad'])],'x',q.get('cladmat','trim'),None,P_)
    zb=q['beltz']; D=lambda c,n:SIDE(c,n)&(c[:,2]>zb)
    for o in q['dlo']: s=s.cut(o,'x','trim',D,P_)
    for p in q['panes']: s=s.cut(p,'x','glass',D,['trim'])
    if 'belttrim' in q: s=s.line(q['belttrim'],.012,'x','chrome',SIDE,['paint','trim'])
    wf=lambda c,n:(n[:,2]>.05)&(c[:,1]<.2)&(c[:,2]>zb-.05)
    if 'wsf' in q: wf=lambda c,n:(n[:,1]<-.2)&(c[:,1]<.2)&(c[:,2]>q['ws0']); s=s.cut(q['wsf'][0],'y','trim',wf,P_); s=s.cut(q['wsf'][1],'y','glass',wf,['trim'])
    else: s=s.cut(q['ws'][0],'z','trim',wf,P_); s=s.cut(q['ws'][1],'z','glass',wf,['trim'])
    if 'rear' in q: wr=lambda c,n:(n[:,2]>.05)&(c[:,1]>.3)&(c[:,2]>zb-.1); s=s.cut(q['rear'][0],'z','trim',wr,P_); s=s.cut(q['rear'][1],'z','glass',wr,['trim'])
    if 'rearwin' in q: wr=lambda c,n:(n[:,1]>.3)&(c[:,2]>zb-.1); s=s.cut(q['rearwin'][0],'y','trim',wr,P_); s=s.cut(q['rearwin'][1],'y','glass',wr,['trim'])
    W3=dict(x=SIDE,z=TOP,y=REAR,f=FRONT)
    for pts,ax,*w in q['lines']: s=s.line(pts,w[0] if w else g,ax[0] if ax!='f' else 'y','gap',W3[ax],P_+(['trim'] if ax=='y' else []))
    s=q['cuts'](s,s0)
    if 'HL' in q:
        fr=q.get('hlw',FR); yl=q.get('hly',-1.5); s=s.cut([(-9,-1),(yl,-1),(yl,9),(-9,9)],'x','hl0',None,P_); s=s.cut(q['HL'],'y','lampbox',fr,['hl0']); s.M[s.M=='hl0']='paint'; cover=s.sel(s.M=='lampbox').copy(); cover.M[:]='lens'
        for x0,z0,x1,z1 in q['proj']: s=s.cut([(x0-.008,z0-.007),(x1+.008,z0-.007),(x1+.008,z1+.007),(x0-.008,z1+.007)],'y','reflector',fr,['lampbox']); s=s.cut([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],'y','headlight',fr,['reflector'])
        for d in q['drl']: s=s.cut(d,'y','headlight',fr,['lampbox','reflector'])
        for mm,dd in(('lampbox',.030),('reflector',.020),('headlight',.013)): s=s.extrude_in(mm,dd,'paint_black',(0,1,0))
        s.M[s.M=='lampbox']='paint_black'
    else: cover=Soup()
    s=s.extrude_in('glass',.005,'rubber'); s=s.extrude_in('gap',.006,'gap'); gl=simplify(s.sel(s.M=='glass'),2)
    if len(cover): gl=gl+simplify(cover,3)
    return s.sel(s.M!='glass'),W,gl,s0
def floorpan(q,w=.80,z=None):
    z=z or q['zfloor']; y0,y1=q['span']; f=quads([[(0,y,z),(.42,y,z),(w,y,z)] for y in np.linspace(y0+.16,y1-.18,7)],'underbody')
    if f.fn()[:,2].mean()>0: f.flip()
    for hy,_ in q['hubs']: a=q['ar']; f=f.cut([(q['well'],hy-a),(1.2,hy-a),(1.2,hy+a),(q['well'],hy+a)],'z',None)
    return f
def assemble(kind,q,A,X_,cp,extraB=None,cals='caliper',simp=4.5,**k):
    """A half extras, X_ left-door extras, cp cockpit kwargs"""
    s,W,gl,s0=q['_']; B=finish(s+W+A+floorpan(q,q.get('panw',.80)))+X_.mirrored(); 
    if extraB is not None: B+=extraB
    L=liner(s,q['cab'],q.get('linz',.24),q.get('linoff',.018),q.get('lindeg',9)); I,SW,sp=cockpit(**cp); I+=q.get('inside',Soup())
    if k.get('wheel'): WL,xd=k['wheel']; br=caliper(xd,q['rr']*.80,cals).move(0,0,0)
    B=B.clean(); m=B.M=='carbon'; B.box_uv(.085,m); q['tint']=q.get('tint',True)
    M=materials(*q.get('paint',('ffffff',.25,.32))); M.update(q.get('mats',{})); im={'plate':tex.plate(q['plate'])}
    fast='--fast' in sys.argv; ship(kind,B,finish(gl),L,X_,I,SW,s0,q,WL,M,im,(cp['sx'],cp['seat_y'],cp['seat_z']),(*sp,cp.get('wheel_r',.18),cp.get('tilt',24)),512 if fast else 1024,6 if fast else 48,brakes=br,simp=simp)
def wipers(s0,x0,y0,dy,span,curve=.12,lift=.012):
    s=Soup()
    for sx in(1,-1):
        p=[]
        for t in np.linspace(0,1,4): x=(x0+span*t) if sx>0 else (-x0-span*(1-t)*1.05); y=y0+dy*t+curve*abs(x)**2; p.append((x,y,ray(s0,'z',abs(x),y,default=1)+lift))
        s+=tube(p,.0055,'trim',4)
    return s
def handle(x,y,z,m='paint',l=.17): return box(x+.007,y,z,.016,l,.022,m,.005)
# ------------------------------------------------------------------ hero coupe
def player():
    R,wt,rr=.358,.275,.262; h=[(-1.50,R),(1.40,R)]
    N=lambda x,dy:end([(-2.27,.17),(-2.35,.175),(-2.40,.29),(-2.385,.44),(-2.425,.665),(-2.42,.705),(-2.33,.79)],(-2.32,.80),x,dy,-1)
    T=lambda x,dy:end([(2.22,.20),(2.29,.205),(2.35,.36),(2.355,.54),(2.40,.78),(2.405,.83),(2.44,.995)],(2.41,1.012),x,dy,1)
    C=[N(0,0),N(.42,.012),N(.76,.085)]+[
     st(-2.08,.905,.17,.47,.66,.825,.80,[(.58,-2.13,.85),(.30,-2.18,.86),(0,-2.20,.863)],0,[-2.06,-2.11,-2.13,-2.13,-2.13,-2.13,-2.09]),
     st(-1.85,.935,.17,.47,.69,.86,.825,[(.60,-1.87,.89),(.31,-1.89,.90),(0,-1.90,.903)]),
     st(-1.48,.96,.17,.48,.715,.90,.835,[(.61,-1.50,.925),(.31,-1.52,.94),(0,-1.53,.943)]),
     st(-1.05,.955,.17,.47,.72,.92,.845,[(.66,-1.08,.95),(.36,-1.18,.965),(0,-1.22,.97)],.012),
     st(-.80,.95,.17,.46,.72,.93,.85,[(.665,-.93,.975),(.37,-1.04,.99),(0,-1.08,.995)],.02),
     st(-.30,.945,.17,.46,.725,.945,.85,[(.585,-.10,1.225),(.37,-.18,1.285),(0,-.22,1.302)],.026),
     st(.10,.945,.17,.46,.735,.953,.85,[(.572,.14,1.262),(.36,.10,1.318),(0,.09,1.334)],.026),
     st(.48,.95,.17,.47,.75,.963,.848,[(.56,.50,1.262),(.352,.50,1.318),(0,.50,1.336)],.02),
     st(.85,.965,.17,.48,.775,.98,.845,[(.542,.92,1.225),(.34,.94,1.28),(0,.95,1.297)],.01),
     st(1.18,.985,.175,.49,.80,1.0,.84,[(.525,1.33,1.15),(.33,1.37,1.198),(0,1.39,1.212)]),
     st(1.48,.992,.18,.50,.81,1.012,.835,[(.53,1.66,1.075),(.33,1.72,1.11),(0,1.74,1.12)]),
     st(1.80,.972,.20,.50,.80,1.008,.82,[(.56,1.95,1.03),(.33,2.0,1.045),(0,2.02,1.05)]),
     st(2.08,.93,.23,.52,.79,.995,.80,[(.56,2.20,1.02),(.30,2.24,1.025),(0,2.26,1.027)],0,[2.06,2.10,2.14,2.14,2.14,2.14,2.12]),
     T(.76,.10),T(.42,.018),T(0,0)]
    def bulge(p):
        x,y=np.abs(p[:,0]),p[:,1]; k=np.exp(-(x/.25)**4)*np.clip((y+2.15)/.25,0,1)*np.clip((-1.12-y)/.12,0,1)*(p[:,2]>.8); p[:,2]+=.030*k; return p
    hood=[(0,-2.215),(.45,-2.175),(.70,-2.04),(.745,-1.75),(.765,-1.16),(.42,-1.235),(0,-1.265)]
    q=dict(cage=C,hubs=h,ar=.398,R=R,rr=rr,tx=.815,well=.44,warp=bulge,clad=.235,cladmat='carbon',beltz=.88,span=(-2.42,2.43),zfloor=.175,paint=('8e0b12',.45,.30),plate='SAFIR 07',tint=False,card='interior2',style='modern',
     dlo=[[(-.74,.950),(-.56,.948),(.80,.978),(1.03,1.03),(.84,1.150),(.46,1.225),(.05,1.236),(-.13,1.195)]],
     panes=[[(-.49,.977),(.49,.995),(.49,1.202),(.05,1.212),(-.115,1.172)],[(.555,.998),(.80,1.006),(.95,1.040),(.80,1.128),(.555,1.188)]],
     ws=[[(0,-1.150),(.36,-1.105),(.56,-1.010),(.60,-.90),(.530,-.255),(.33,-.300),(0,-.325)],[(0,-1.115),(.36,-1.072),(.54,-.980),(.572,-.89),(.503,-.285),(.33,-.330),(0,-.355)]],
     rear=[[(0,1.02),(.34,1.00),(.475,.96),(.485,1.60),(.33,1.73),(0,1.76)],[(0,1.05),(.33,1.03),(.45,.995),(.458,1.585),(.32,1.70),(0,1.73)]],
     lines=[([(-.74,.945),(-.775,.85),(-.775,.42),(-.72,.262),(.57,.265),(.655,.42),(.675,.70),(.60,.965)],'x'),(hood,'z'),([(.60,1.80),(.62,2.10),(.585,2.36)],'z'),([(0,1.84),(.35,1.81),(.60,1.80)],'z'),([(.585,1.0),(.60,.95)],'y')])
    def cuts(s,s0):
        s=s.cut([(0,-2.215),(.45,-2.175),(.70,-2.04),(.745,-1.75),(.765,-1.16),(.42,-1.235),(0,-1.265)],'z','carbon',TOP,['paint'])
        s=s.cut([(0,-.40),(.505,-.31),(.545,.10),(.53,.90),(.485,1.02),(0,1.06)],'z','paint_black',lambda c,n:(n[:,2]>.5)&(c[:,2]>1.05),['paint'])
        s=carve(s,[(.115,-1.62),(.205,-1.60),(.215,-1.36),(.125,-1.37)],'z',.03,TOP,('carbon',),nb=4)                       # bonnet vents
        for i in range(3): y=1.115+i*.075; s=carve(s,[(y,1.035),(y+.035,1.030),(y-.045,1.135),(y-.080,1.145)],'x',.018,SIDE)     # C-pillar gills
        s=carve(s,[(.755,.56),(.925,.62),(.965,.80),(.80,.755)],'x',.055,SIDE,floor='gap',nb=0)                               # haunch intake
        s=s.cut([(-.70,.235),(.98,.235),(.98,.262),(-.70,.250)],'x','carbon',SIDE,['paint'])
        lw=lambda c,n:FR(c,n)&(c[:,2]<.75); s=s.cut([(-1,.575),(.875,.585),(.895,.705),(-1,.722)],'y','mask',lw,['paint']); s=carve(s,[(-1,.590),(.40,.590),(.43,.706),(-1,.706)],'y',.05,lw,('mask',),nb=4)
        s.M[s.M=='mask']='paint'
        s=carve(s,[(-1,.235),(.55,.235),(.62,.300),(.56,.395),(-1,.395)],'y',.07,FR,('paint','carbon'),nb=3); s=carve(s,[(.665,.255),(.83,.275),(.85,.385),(.655,.375)],'y',.05,FR,('paint','carbon'),nb=2)
        s=s.cut([(-1,.765),(.86,.775),(.90,.875),(.86,.925),(-1,.930)],'y','paint_black',RR_,['paint'])
        for p in([(.26,.893),(.845,.890),(.845,.912),(.26,.915)],[(.26,.782),(.84,.790),(.84,.812),(.26,.804)],[(.815,.80),(.845,.80),(.845,.905),(.815,.905)]): s=s.cut(p,'y','taillight',RR_,['paint_black'])
        s=s.cut([(.31,.832),(.50,.832),(.50,.862),(.31,.862)],'y','reverse',RR_,['paint_black']); s=s.cut([(.53,.832),(.78,.832),(.78,.862),(.53,.862)],'y','indicator',RR_,['paint_black']); s=s.extrude_in('taillight',-.012,'taillight',(0,-1,0))
        s=s.cut([(-1,.24),(.74,.24),(.80,.40),(.60,.44),(-1,.44)],'y','carbon',RR_,['paint']); return s
    q['cuts']=cuts; q['HL']=[(.455,.592),(.86,.600),(.875,.690),(.455,.708)]; q['proj']=[(.505,.612,.595,.672),(.635,.612,.725,.672)]; q['drl']=[[(.465,.686),(.868,.674),(.872,.688),(.465,.700)],[(.835,.605),(.858,.605),(.870,.688),(.845,.688)]]
    q['_']=skin(q); s0=q['_'][3]; A=Soup(); X_=handle(ray(s0,'x',.46,.84),.46,.84)+mirror(1,1.02,-.60,1.01,'paint_black',foot=(.03,.03,-.06),size=(.20,.13,.115))
    xs=np.linspace(0,.86,12); F=lip(s0,.24,xs,.045,.018,'carbon',-1,.165,.14); A+=F
    A+=lip(s0,.985,np.linspace(0,.80,9),.055,.022,'carbon',1,1.028,.13); A+=box(.925,.05,.178,.10,2.02,.022,'carbon',.006)
    for x in(.30,.42,.54,.66): A+=box(x,2.17,.215,.012,.30,.085,'carbon',.003)
    for x in(.50,.60): A+=tube([(x,2.05,.30),(x,2.35,.305)],.040,'chrome',14,cap=False)+tube([(x,2.325,.305),(x,2.05,.30)],.034,'gap',12)
    E=parts.plate(ray(s0,'y',0,.47,-1)-.014,.475,False,.44,.105)+parts.plate(ray(s0,'y',0,.60)+.014,.605,True,.44,.105)+wipers(s0,.06,-1.14,.05,.50)
    E+=poly_prism([(0,.030),(.038,0),(0,-.030),(-.038,0)],'y',ray(s0,'y',0,.65,-1)-.004,ray(s0,'y',0,.65,-1)+.02,'chrome',.004).move(0,0,.650); t=text('SAFIR',.058,.006,'chrome',1).rot('z',180).move(0,ray(s0,'y',0,.85)+.003,.848); E+=t
    q.update(door=dict(outline=[(-.74,.94),(-.775,.85),(-.775,.42),(-.72,.262),(.57,.265),(.655,.42),(.675,.70),(.605,.96),(.60,.985),(-.55,.965)],upper=[(-.76,.935),(.522,.935),(.522,1.32),(-.76,1.32)],hinge=(-.73,.60),sill=.965),bonnet=dict(outline=hood,zmin=.78,floor=.44,k=.52),
     bumper_F=dict(y0=1.7,side=[(-3,0),(-1.89,0),(-1.89,.535),(-3,.535)]),bumper_R=dict(y0=1.7,side=[(1.79,0),(3,0),(3,.70),(1.79,.70)]),cab=(-1.12,1.55),eye=(.37,.06,1.13),
     inside=box(0,1.32,.95,1.15,.42,.02,'interior'))
    cp=dict(sx=.37,yf=-.60,zt=.945,hw=.79,floor=.20,seat_y=.16,seat_z=.37,cols=('fabric','interior2'),rear=(.93,.42,.84),mirror_at=(-.20,1.225),fw=-1.05,fx=.905,lite=False,wheel_r=.176)
    assemble('player_car',q,A,X_,cp,E,wheel=wheel_hd(R,wt,rr,'y5',48,face='rim',cal=1))
if __name__=='__main__':
    import build_cars2 as b2
    J=dict(player_car=player,super=b2.supercar,offroad=b2.offroad,classic=b2.classic,pickup=b2.pickup)
    for k in [x for x in sys.argv[1:] if x in J] or list(J): reset(); J[k]()
