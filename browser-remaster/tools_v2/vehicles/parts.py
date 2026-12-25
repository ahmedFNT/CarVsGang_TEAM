"""Parts and materials shared by every vehicle."""
from soup import *
import tex
AO=dict(tex='ao',uv=1)
def srgb(h): 
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)]; return [round(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4,5) for x in c]
def pbr(col,metal,rough,ao=True,**k):
    d=dict(pbrMetallicRoughness=dict(baseColorFactor=[*(srgb(col) if isinstance(col,str) else col),k.pop('alpha',1)],metallicFactor=metal,roughnessFactor=rough))
    if ao: d['occlusionTexture']=AO
    coat=k.pop('coat',None)
    if coat is not None: d['extensions']=dict(KHR_materials_clearcoat=dict(clearcoatFactor=coat,clearcoatRoughnessFactor=.03))
    e=k.pop('emit',None)
    if e: d['emissiveFactor']=e
    if 'emit_s' in k: d.setdefault('extensions',{})['KHR_materials_emissive_strength']=dict(emissiveStrength=k.pop('emit_s'))
    for a in('base','mr','normal'):
        if a in k: 
            v=k.pop(a)
            if a=='base': d['pbrMetallicRoughness']['baseColorTexture']=dict(tex=v)
            if a=='mr': d['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(tex=v)
            if a=='normal': d['normalTexture']=dict(tex=v,scale=k.pop('nscale',1))
    d.update(k); return d
def materials(paint='7a0c12',metal=.55,rough=.34):
    return dict(
     paint=pbr(paint,metal,rough,coat=1.),
     paint_black=pbr('0a0a0c',.3,.25,coat=1.),
     glass=pbr('0b1114',0,.03,ao=False,alpha=.42,alphaMode='BLEND'),
     lens=pbr('dfe8ee',0,.02,ao=False,alpha=.16,alphaMode='BLEND'),
     headlight=pbr('ffffff',0,.2,ao=False,emit=[1,.95,.86],emit_s=1.6),
     taillight=pbr('7d0408',0,.18,ao=False,emit=[.42,.006,.008]),
     indicator=pbr('8a3c05',0,.2,ao=False,emit=[.06,.018,.0]),
     reverse=pbr('cfd3d6',.1,.15),
     chrome=pbr('d5d8dc',1,.12),
     reflector=pbr('b9bfc6',1,.2),
     trim=pbr('111214',0,.55),
     gap=pbr('030303',0,.9),
     rubber=pbr('0c0c0d',0,.8),
     underbody=pbr('0b0b0c',0,.9),
     interior=pbr('36383c',0,.78),
     interior2=pbr('7a2226',0,.6),
     fabric=pbr('3b3d43',0,.9),
     screen=pbr('05070a',0,.12,ao=False,emit=[.012,.05,.07]),
     rim=pbr('a9adb3',1,.28),
     rim_dark=pbr('4a4d52',.95,.34),
     brake=pbr('8a8c90',1,.42),
     caliper=pbr('b10d12',0,.3,coat=.6),
     plate=pbr('ffffff',0,.45,base='plate'),
     tyre=pbr('ffffff',0,.86,base='tyre_c',normal='tyre_n',nscale=1.),
     carbon=pbr('ffffff',1,1,base='carbon_c',normal='carbon_n',mr='carbon_mr',nscale=.55,coat=1.),
     gauges=pbr('ffffff',0,.25,ao=False,base='gauges',emissiveTexture=dict(tex='gauges'),emissiveFactor=[.55,.55,.55]),
     nav=pbr('ffffff',0,.15,ao=False,base='nav',emissiveTexture=dict(tex='nav'),emissiveFactor=[.6,.6,.6]),
     headliner=pbr('8d8a83',0,.95),
     leather=pbr('5a3a26',0,.55),
     wood=pbr('5b3417',0,.35,coat=.5),
     engine=pbr('5c6066',.8,.45),
     hose=pbr('15161a',0,.6),
     plastic_white=pbr('e8e6df',0,.4),
    )
def images(names,ao=None):
    c=tex.carbon() if any('carbon' in n for n in names) else None; t=tex.tyre() if any('tyre' in n for n in names) else None
    r={}
    if c: r.update(carbon_c=c[0],carbon_n=c[1],carbon_mr=c[2])
    if t: r.update(tyre_c=t[0],tyre_n=t[1])
    if ao: 
        from PIL import Image
        r['ao']=tex.enc(Image.open(ao).convert('L'),'JPEG',84)
    return r

def tyre(R,w,rb,n=40,blocks=9,lite=False):
    """hub-centred tyre: outer radius R, width w, bead radius rb. +X is the outer face."""
    h=w/2; s=R-rb
    prof=[(-h*.80,rb-.006),(-h*.92,rb+.02*s/.07),(-h*1.0,rb+s*.45),(-h*.97,rb+s*.75),(-h*.86,R-s*.07),(-h*.62,R-.0015),(0,R),(h*.62,R-.0015),(h*.86,R-s*.07),(h*.97,rb+s*.75),(h*1.0,rb+s*.45),(h*.92,rb+.02*s/.07),(h*.80,rb-.006)]
    uv=[0,.05,.13,.21,.29,.38,.5,.62,.71,.79,.87,.95,1]
    if lite: k=[0,2,3,4,6,8,9,10,12]; prof=[prof[i] for i in k]; uv=[uv[i] for i in k]
    s=lathe_x(prof,'tyre',n,uvs=uv,ureps=blocks,angle=80)
    # sidewall text repeats fewer times: keep a single tiling so the tread and wall share a texture
    return s
def orient_x(s,x0=0):
    return s
def brake_set(side,cal,Rd=.228):
    """static disc + caliper, hub-centred, built for +X outside"""
    d=lathe_x([(-.024,.06),(-.024,Rd),(-.016,Rd+.001),(-.008,Rd),(-.008,.125),(.045,.115),(.05,.0)],'brake',32,angle=35); s_=np.hypot(d.cen()[:,1],d.cen()[:,2])<.124; d.M[s_]='rim_dark'
    s=d
    if cal is not None: s=s+cal
    return s if side>0 else s.mirrored()
def seat(x,y,z,w=.50,col='fabric',col2='interior2',lite=False,back=20,headrest=True):
    """bucket seat; (x,y,z) is the hip point on the cushion"""
    def pad(cx,sec,mat,ny=1): return None
    def slab(width,L,thick,nu,nv,bol,mat):
        # cushion in local coords: u across, v along; thickness +z with side bolsters
        G=[];us=np.linspace(-1,1,nu);vs=np.linspace(0,1,nv)
        top=[[(u*width/2*(1-.06*(2*v-1)**2),v*L,thick*(1-.55*max(0,abs(2*v-1)-.75)/.25*1.)+bol*max(0,abs(u)-.45)/.55*(1-.35*v)) for v in vs] for u in us]
        s=quads(top,mat,angle=70)
        edge=[top[i][0] for i in range(nu)]+[top[-1][j] for j in range(1,nv)]+[top[i][-1] for i in range(nu-2,-1,-1)]+[top[0][j] for j in range(nv-2,0,-1)]
        low=[(p[0]*.94,L/2+(p[1]-L/2)*.96,0) for p in edge]
        s=s+quads([edge,low],'interior',closed_v=True,angle=50)+Soup([[low[0],low[i+1],low[i]] for i in range(1,len(low)-1)],None,'interior').smooth()
        return s
    nu,nv=(5,4) if lite else (9,7)
    c=slab(w,.50,.13,nu,nv,.05,col); c.M[(np.abs(c.cen()[:,0])<w*.27)&(c.M==col)]=col2 if col2 else col
    c.rot('x',8).move(0,-.36,-.17)       # front edge towards -y, cushion top about at z=0
    # c spans y -.36...14; front must be higher
    c=c.rot('x',-14).move(0,-.0,-.0)
    b=slab(w*.98,.64,.12,nu,nv,.06,col); b.M[(np.abs(b.cen()[:,0])<w*.27)&(b.M==col)]=col2 if col2 else col
    # stand the back up: local v -> up, thickness -> forward (-y)
    b.xf([[1,0,0],[0,0,-1],[0,1,0]]).rot('x',-back).move(0,.24,-.06)
    s=c+b
    if headrest:
        a=math.radians(back); s=s+box(0,0,0,.25,.09,.17,col,.03,60,2 if not lite else 1).rot('x',-back).move(0,.19+.70*math.tan(a),.66)
        if not lite:
            for q in(-.06,.06): s=s+tube([(q,.21+.50*math.tan(a),.48),(q,.19+.68*math.tan(a),.62)],.007,'chrome',5)
    s=s+box(0,-.06,-.22,w*.8,.42,.12,'interior',.01)
    return s.move(x,y,z)
def fix_out(s,c=None):
    c=s.cen().mean(0) if c is None else np.asarray(c)
    m=((s.cen()-c)*s.fn()).sum(1).sum()
    if m<0: s.flip()
    return s
def steering(x,y,z,r=.18,tilt=24,lite=False):
    n=14 if lite else 28;t=5 if lite else 8
    s=tube([(r*math.cos(2*math.pi*i/n),0,r*math.sin(2*math.pi*i/n)) for i in range(n)],.0145,'interior',t,closed=True)
    s=s+box(0,.0,0,.11,.035,.09,'interior',.012)
    for a in(0,180,270): 
        c,q=math.cos(math.radians(a)),math.sin(math.radians(a)); s=s+tube([(.04*c,0,.04*q),((r-.005)*c,0,(r-.005)*q)],.011,'trim' if lite else 'brake',5,cap=False)
    s=s+tube([(0,.0,0),(0,-.30,0)],.03,'interior',7)
    return s.rot('x',tilt).move(x,y,z)
def mirror(side,x,y,z,body='paint',foot=(.1,.06,-.09),lite=False,size=(.20,.12,.135)):
    """door mirror, outer housing centred at x,y,z"""
    w,d,h=size; prof=[(-.5,.62),(-.30,.94),(.15,1.0),(.42,.90),(.5,.66)]; G=[]
    n=10 if lite else 16
    for k,(yy,sc) in enumerate([(.5,.92),(.42,1.0),(.1,1.0),(-.2,.86),(-.40,.6),(-.5,.22)]):
        G.append([]); 
        for i in range(n):
            a=2*math.pi*i/n; ca,sa=math.cos(a),math.sin(a); sq=lambda c:math.copysign(abs(c)**.55,c)
            G[-1].append((w/2*sq(ca)*sc+(.02*yy),d*yy,h/2*sq(sa)*sc*(1+.10*sq(ca))))
    s=quads(G,body,closed_v=True,angle=50); s=fix_out(s); c0=np.mean(G[-1],0); q=Soup([[G[-1][i],G[-1][(i+1)%n],c0] for i in range(n)],None,body).smooth()
    s=s+(q.flip() if q.fn()[:,1].mean()>0 else q)
    R=[np.array(p)*[.93,1,.90]+[0,-.006,0] for p in G[0]]; c=np.mean(R,0); g=Soup([[R[i],R[(i+1)%n],c] for i in range(n)],None,'chrome')
    if g.fn()[:,1].mean()<0: g.flip(False)
    g.smooth(); rim=quads([G[0],R],'trim',closed_v=True); 
    if rim.fn()[:,1].mean()<0: rim.flip(False)
    s=s+g+rim.smooth(30)
    fx,fy,fz=foot; s=s+tube([(-w*.30,.01,-h*.36),(-w*.5-fx*.5,.02,-h*.45+fz*.35),(-w*.5-fx,fy,-h*.4+fz)],[.022,.018,.026],'trim',6)
    if side<0: s=s.mirrored()
    return s.move(x*side,y,z)
def plate(y,z,rear=True,w=.46,h=.115,tilt=0):
    q=[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)]; uv=[(0,0),(1,0),(1,1),(0,1)]
    s=Soup([[q[0],q[1],q[2]],[q[0],q[2],q[3]]],None,'plate',[[uv[0],uv[1],uv[2]],[uv[0],uv[2],uv[3]]]).smooth()   # faces -y
    f=box(0,.007,0,w+.02,.012,h+.02,'trim',.003); s=s.move(0,-.0005,0)+f
    if tilt: s.rot('x',tilt)
    if rear: s.rot('z',180)
    return s.move(0,y,z)

def wheel_hd(R,w,rr,style='y5',n=48,face='rim',dark='rim_dark',disc=True,cal=None,dish=.07,lite=False):
    """Hub-centred show wheel, +X outside. Everything is generated by exact rotation about X, so it cannot wobble."""
    h=w/2; xo=h-.012; s=tyre(R,w,rr,n,9,lite)
    s+=lathe_x([(-h*.8,rr+.004),(-h*.4,rr-.022),(h*.25,rr-.030),(xo-.03,rr-.016),(xo-.012,rr-.010)] if not lite else [(-h*.8,rr+.004),(h*.25,rr-.030),(xo-.012,rr-.010)],dark,n,angle=50).flip()
    s+=lathe_x([(xo-.012,rr+.004),(xo+.001,rr+.005),(xo+.005,rr),(xo+.004,rr-.010),(xo-.012,rr-.013)] if not lite else [(xo-.012,rr+.004),(xo+.003,rr+.004),(xo+.003,rr-.011),(xo-.012,rr-.013)],face,n,angle=50)
    X=lambda t:xo-.010-dish*(1-t)**1.6           # concave face line, t 0 hub .. 1 rim
    def arm(path,W,T,m=face):
        """path [(r,angle)], widths W, thicknesses T"""
        q=[(r*math.sin(a),r*math.cos(a)) for r,a in path]; G=[]
        for i,(y,z) in enumerate(q):
            a,b=q[max(0,i-1)],q[min(len(q)-1,i+1)]; d=np.array([b[0]-a[0],b[1]-a[1]]); d/=np.hypot(*d); nx=np.array([-d[1],d[0]]); t=(path[i][0]-.05)/(rr-.06); x=X(min(1,max(0,t))); w2,tk=W[i]/2,T[i]; e=min(.004,w2*.4)
            G.append([(x-tk,y-nx[0]*w2*.7,z-nx[1]*w2*.7),(x-e,y-nx[0]*w2,z-nx[1]*w2),(x,y-nx[0]*(w2-e),z-nx[1]*(w2-e)),(x,y+nx[0]*(w2-e),z+nx[1]*(w2-e)),(x-e,y+nx[0]*w2,z+nx[1]*w2),(x-tk,y+nx[0]*w2*.7,z+nx[1]*w2*.7)])
        g=quads(G,dark,closed_v=True,angle=35); c=g.cen()
        if ((g.fn()[:,0]>.7)*1).sum()<((g.fn()[:,0]<-.7)*1).sum(): g.flip()
        g.M[g.fn()[:,0]>.75]=m; return g
    r0,r1=.045,rr-.008; one=Soup(); k=5
    if style=='y5':
        for sg in(-1,1): one+=arm([(r0,0),(r1*.42,sg*.05),(r1*.72,sg*.17),(r1,sg*.27)],[.050,.034,.026,.030],[.040,.036,.032,.030])
    elif style=='blade10':
        k=10
        one+=arm([(r0,-.10),(r1*.45,.0),(r1*.75,.09),(r1,.20)],[.022,.024,.022,.034],[.040,.036,.032,.030])
    elif style=='star5': one+=arm([(r0,0),(r1*.4,0),(r1*.75,0),(r1,0)],[.075,.060,.052,.075],[.045,.04,.035,.03])
    elif style=='off6':
        k=6; one+=arm([(r0,0),(r1*.5,0),(r1,0)],[.070,.052,.070],[.05,.045,.04])
    for i in range(k): s+=one.copy().rot('x',360*i/k)
    x0=X(0); s+=lathe_x([(x0-.05,.074),(x0-.004,.070),(x0+.002,.064),(x0+.002,.036),(x0+.010,.032),(x0+.012,.0)],dark,24 if not lite else 14,angle=40)
    for i in range(5 if not lite else 0): a=2*math.pi*(i+.5)/5; s+=poly_prism(circle(.052*math.sin(a),.052*math.cos(a),.0075,6),'x',x0-.004,x0+.010,'chrome',.001)
    if disc:                                      # disc rides with the wheel, just behind the spokes
        xd=x0-.075; Rd=rr*.80; s+=lathe_x([(xd-.026,.06),(xd-.026,Rd),(xd,Rd),(xd,rr*.42),(xd+.02,rr*.38),(xd+.024,0)] if not lite else [(xd-.026,Rd),(xd,Rd),(xd+.004,rr*.42),(xd+.024,.0)],'brake',32 if not lite else 20,angle=35)
    return s.clean(),X(0)-.075
def caliper(x,Rd,mat='caliper',a0=-32,a1=32):
    """static, sits on the trailing side (towards +Y), +X outside"""
    G=[]
    for a in np.radians(np.linspace(a0,a1,7)):
        r=[(x-.050,Rd*.66),(x+.020,Rd*.66),(x+.030,Rd*.76),(x+.026,Rd*1.0),(x+.010,Rd*1.08),(x-.050,Rd*1.08)]; G.append([(u,q*math.cos(a),q*math.sin(a)) for u,q in r])
    s=quads(G,mat,closed_v=True,angle=35); s=fix_out(s)
    for g in(G[0],G[-1]): c=np.mean(g,0); t=Soup([[g[i],g[(i+1)%6],c] for i in range(6)],None,mat); s+=t if ((t.cen()-np.mean([np.mean(G[0],0),np.mean(G[-1],0)],0))*t.fn()).sum()>0 else t.flip(False)
    return s.clean().smooth(35)
def card(cx,y,z,w,h,mat,tilt=0):
    """textured rectangle facing +y (the driver), leaning back by tilt degrees"""
    q=[(w/2,0,-h/2),(-w/2,0,-h/2),(-w/2,0,h/2),(w/2,0,h/2)]; uv=[(0,0),(1,0),(1,1),(0,1)]
    s=Soup([[q[0],q[1],q[2]],[q[0],q[2],q[3]]],None,mat,[[uv[0],uv[1],uv[2]],[uv[0],uv[2],uv[3]]])
    if s.fn()[:,1].mean()<0: s.flip(False)
    return s.smooth().rot('x',tilt).move(cx,y,z)
def cockpit(sx,yf,zt,hw,floor,seat_y,seat_z,style='modern',cols=('fabric',''),wheel_r=.18,tilt=24,rear=None,mirror_at=None,acc='brake',seat_w=.50,lite=True,sw=None,fw=None,fx=None):
    """Dashboard, column, console, seats, mirror. yf = driver-side dash edge, zt = dash top. Returns (fixed parts, steering wheel in its own frame, its position)."""
    I=Soup(); old=style=='classic'
    def prof(x):
        a=abs(x)/hw; f=.12*a*a; hd=.050*math.exp(-(abs(x-sx)/.185)**4)
        return [(yf-.52+f*1.6,zt-.035),(yf-.34+f,zt-.005),(yf-.14+f*.4,zt+hd*.9),(yf-.02,zt-.012+hd),(yf+.004,zt-.030+hd*.9),(yf-.030,zt-.045),(yf-.030,zt-.135),(yf+.010,zt-.150),(yf+.012,zt-.200),(yf-.03,zt-.30),(yf-.16,zt-.40)]
    d=loft(np.linspace(-hw,hw,17),prof,'interior',45)
    if d.fn()[:,2].mean()<0: d.flip()
    z=d.cen()[:,2]; y=d.cen()[:,1]
    if old: d.M[(z<zt-.045)&(z>zt-.135)&(y>yf-.06)]='wood'
    I+=d; I+=card(sx,yf-.018,zt-.045,.30,.10,'gauges',-12)
    I+=loft(np.linspace(-hw*.96,hw*.96,9),lambda x:[(yf+.010,zt-.150),(yf+.020,zt-.152),(yf+.020,zt-.160),(yf+.010,zt-.162)],'chrome' if old else acc,30)
    for x in(-hw*.88,-hw*.42,hw*.10,-.10) if not old else(): I+=box(x,yf-.026,zt-.088,.105,.014,.050,'trim',.005); I+=box(x,yf-.018,zt-.088,.094,.004,.004,'chrome'); 
    if not old: I+=box(-.0+.0,yf-.004,zt+.015,.262,.018,.150,'trim',.008).rot('x',0); I+=card(0,yf+.0065,zt+.015,.246,.134,'nav',0)
    else: I+=box(0,yf-.02,zt-.09,.17,.02,.055,'chrome',.004); I+=card(0,yf-.0085,zt-.09,.12,.03,'screen',0)
    if not old: I+=box(0,yf+.004,zt-.185,.24,.03,.045,'trim',.008); 
    for x in(-.075,0,.075): I+=poly_prism(circle(x,zt-.185,.015,10),'y',yf+.012,yf+.034,'chrome',.003) if True else 0
    I+=box(-sx,yf-.024,zt-.09 if not old else zt-.088,.32,.004,.004,'gap')
    fw=fw or yf-.40; fx=fx or hw*1.13; zm=floor+.55*(zt-floor); I+=box(0,fw,(zm+zt)/2-.04,hw*1.96,.03,zt-zm-.04,'interior')+box(0,fw,(floor+zm)/2,fx*2,.03,zm-floor+.02,'interior')
    fx=fx or hw*1.13; I+=box(0,(fw+seat_y+.6)/2,floor-.01,fx*2,seat_y+.6-fw,.03,'interior')
    for sg in(-1,1): I+=box(sg*(fx-.035),(fw+seat_y+.6)/2,floor+.045,.07,seat_y+.6-fw,.13,'interior',.008)
    # console, lever, pedals, column
    zc=seat_z-.06; I+=box(0,(yf+seat_y)/2+.10,(floor+zc)/2,.22,abs(seat_y-yf)+.55,zc-floor,'interior',.03,60)
    I+=tube([(0,yf+.24,zc),(0,yf+.21,zc+.11)],.008,'chrome',6)+box(0,yf+.205,zc+.135,.042,.042,.05,'interior',.012,60); I+=tube([(.0,seat_y-.02,zc+.02),(0,seat_y-.20,zc+.055)],.014,'trim',6)
    for x in(-.10,0,.09): I+=box(sx+x,yf-.24,floor+.15,.055,.02,.08,'brake',.004)
    for q in(sx,-sx): I+=seat(q,seat_y,seat_z,seat_w,cols[0],cols[1],lite=lite)
    I.P[:,:,2]=np.maximum(I.P[:,:,2],floor-.024)
    if rear: ry,rz,rw=rear; I+=box(0,ry,rz-.04,rw,.46,.20,cols[0],.04,60); I+=box(0,0,0,rw,.13,.58,cols[0],.04,60).rot('x',-22).move(0,ry+.27,rz+.26)
    if mirror_at:
        y,z=mirror_at; m=box(0,0,0,.235,.030,.062,'trim',.010,60)+card(0,.0165,0,.215,.046,'chrome'); I+=m.rot('z',14 if sx>0 else -14).rot('x',8).move(0,y,z); I+=tube([(0,y-.01,z+.02),(0,y-.03,z+.055)],.008,'trim',5)
    W=Soup(); r=wheel_r; n=20
    W+=tube([(r*math.cos(2*math.pi*i/n),0,r*(1 if not style=='sport' or math.sin(2*math.pi*i/n)>-.80 else .93)*math.sin(2*math.pi*i/n)) for i in range(n)],.0155 if not old else .011,'interior' if not old else 'wood',6,closed=True)
    hub=[(-.062,.030),(.062,.030),(.052,-.045),(.022,-.062),(-.022,-.062),(-.052,-.045)] if not old else circle(0,0,.045,14); W+=poly_prism(hub,'y',-.030,.010,'interior',.010)
    for a in(0,180,270) if not old else(-20,200,270):
        c,q=math.cos(math.radians(a)),math.sin(math.radians(a)); W+=box(0,0,0,r*.72,.012,.034 if not old else .022,'trim' if not old else 'chrome',.004).rot('y',-a).move(c*r*.62,-.012,q*r*.62)
    if not old: W+=poly_prism([(0,.014),(.014,0),(0,-.014),(-.014,0)],'y',.008,.014,'chrome',.002)
    sp=sw or (sx,yf+.27,zt-.075); a=math.radians(tilt)
    I+=tube([(sp[0],sp[1]-.03*math.cos(a),sp[2]-.03*math.sin(a)),(sp[0],sp[1]-.33*math.cos(a),sp[2]-.33*math.sin(a))],[.034,.045],'interior',8)
    for sg in(-1,1): I+=tube([(sp[0],sp[1]-.055,sp[2]-.02),(sp[0]+sg*.145,sp[1]-.05,sp[2]+.02)],.006,'trim',5)
    return I.clean(),W.clean(),sp
def loft(xs,prof,mat,angle=40): return quads([[(x,*p) for p in prof(x)] for x in xs],mat,angle=angle)
