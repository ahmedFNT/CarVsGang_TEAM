"""Shared last stage of every car: cut out door_FL, bonnet and bumpers, give them thickness, jambs and an engine bay, bake AO, write GLB + JSON."""
from common import *; from soup import *; from parts import *
from mathutils.geometry import tessellate_polygon
def ray(s,axis,u,v,sign=1,default=None):
    ij={'x':(1,2),'y':(0,2),'z':(0,1)}[axis]; k='xyz'.index(axis); A=s.P[:,0][:,ij];B=s.P[:,1][:,ij];C=s.P[:,2][:,ij]; p=np.array([u,v])
    d=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]); d=np.where(abs(d)<1e-12,1e-12,d)
    a=((B[:,1]-C[:,1])*(p[0]-C[:,0])+(C[:,0]-B[:,0])*(p[1]-C[:,1]))/d; b=((C[:,1]-A[:,1])*(p[0]-C[:,0])+(A[:,0]-C[:,0])*(p[1]-C[:,1]))/d; m=(a>=-1e-6)&(b>=-1e-6)&(a+b<=1+1e-6)
    t=a*s.P[:,0,k]+b*s.P[:,1,k]+(1-a-b)*s.P[:,2,k]; return (t[m]*sign).max()*sign if m.any() else default
def take(s,outlines,axis,where=None,mats=None):
    """(inside,rest) of s for the union of 2D outlines; materials survive"""
    s=s.copy(); mats=[m for m in set(s.M) if mats is None or m in mats]
    for o in outlines:
        for t in tessellate_polygon([[Vector((*p,0)) for p in o]]): s=s.cut([o[i] for i in t],axis,lambda m:'@'+m,where,mats)
    k=np.array([str(m).startswith('@') for m in s.M],bool); a=s.sel(k); a.M=np.array([m[1:] for m in a.M],dtype=object); return a,s.sel(~k)
def resample(pts,h=.09,closed=True):
    o=[]; n=len(pts)
    for i in range(n if closed else n-1):
        a,b=np.array(pts[i],float),np.array(pts[(i+1)%n],float); k=max(1,int(np.ceil(np.hypot(*(b-a))/h))); o+=[a+(b-a)*j/k for j in range(k)]
    if not closed: o.append(np.array(pts[-1],float))
    return o
def ribbon(pts,axis,surf,d0,d1,mat,closed=True,outward=True,h=.09):
    """wall following an outline on the surface, from depth d0 to d1 below it"""
    q=resample(pts,h,closed); t=[ray(surf,axis,*p,default=np.nan) for p in q]; t=np.array([np.nan if x is None else x for x in t],float); i=np.arange(len(t)); ok=~np.isnan(t); t=np.interp(i,i[ok],t[ok]); k='xyz'.index(axis)
    G=[[np.insert(p,k,x-d) for d in(d0,d1)] for p,x in zip(q,t)]; s=quads(G,mat,closed_u=closed,angle=35); c=np.mean(q,0); ij=[j for j in range(3) if j!=k]
    o=((s.cen()[:,ij]-c)*s.fn()[:,ij]).sum()>0
    if o!=outward: s.flip()
    return s,G
def mirror_pl(p): return p+[(-x,y) for x,y in p[::-1]]
def offs(s,d,mat,flip=False):
    s=s.copy(); s.P=s.P+s.N*d; s.M[:]=mat; return s.flip() if flip else s
SKIN=['paint','paint_black','trim','gap','carbon','chrome','rubber','band','bar','plastic_white']
def split(B,G,L,X,surf,sp,simp=4.5):
    """B body, G glass, L cabin liner, X extras of the left front door, surf = plain skin for projections"""
    out={}; hub=sp['hubs']; ar=sp['ar']
    # door
    D=sp['door']; wd=lambda c,n:(c[:,0]>.45)&(np.abs(n[:,0])>.12); K=[m for m in set(B.M) if m!='underbody']
    d,B=take(B,[D['outline']],'x',wd,K)
    if 'upper' in D: e,B=take(B,[D['upper']],'x',wd,D.get('upmats',['trim','rubber','glass','chrome'])); d=d+e
    g,G=take(G,[D['outline']]+([D['upper']] if 'upper' in D else []),'x',lambda c,n:c[:,0]>.45)
    l,L=take(L,[D['outline']],'x',lambda c,n:(c[:,0]>.45)&(np.abs(n[:,0])>.3)); 
    if 'upper' in D: e,L=take(L,[D['upper']],'x',lambda c,n:(c[:,0]>.45)&(np.abs(n[:,0])>.3)&(c[:,2]<D['sill']+.02)); l=l+e
    l.P[:,:,0]-=.035*np.clip((D['sill']-l.P[:,:,2])/.03,0,1); l=simplify(l,8) if len(l) else l
    skin=simplify(d,simp); r,_=ribbon(D['outline'],'x',surf,.001,.056,'trim'); j,_=ribbon(D['outline'],'x',surf,.0,.115,'gap',outward=False)
    y0=min(p[0] for p in D['outline']); y1=max(p[0] for p in D['outline']); ys=(y0+y1)/2; zs=D['sill']
    xi=min((ray(surf,'x',y,zs-.22,default=.9)) for y in(y0+.12,ys,y1-.12))-.062
    trimd=box(xi-.030,ys+.10,zs-.225,.062,(y1-y0)*.55,.050,'interior',.012,60)+box(xi-.004,ys,zs-.36,.02,(y1-y0)*.62,.10,sp.get('card','interior2'),.006)+box(xi-.010,ys-.22,zs-.11,.018,.11,.022,'chrome',.004)+poly_prism(circle(y0+.20,zs-.46,.075,14),'x',xi-.012,xi+.004,'trim',.004)
    B+=j; out['door_FL']=(skin+r+l+trimd+g+X).clean(); hy,hz=D['hinge']; hx=ray(surf,'x',hy,hz,default=.85)-.02
    piv={'door_FL':(hx,hy,hz)}
    # bonnet
    H=sp['bonnet']; full=mirror_pl(H['outline']); wh=lambda c,n:(n[:,2]>.10)&(c[:,2]>H['zmin']); d,B=take(B,[full],'z',wh,[m for m in SKIN if m in set(B.M)]); d=simplify(d,simp); S2=surf if (surf.P[:,:,0].min()<-.2) else surf+surf.mirrored()
    r,_=ribbon(full,'z',S2,.001,.030,'trim'); u=simplify(offs(d.sel(d.fn()[:,2]>.2),-.026,'underbody',True),20)
    k=u.fn()[:,2]>0; u=u.sel(~k)+u.sel(k).flip(False); u.N=np.where((u.N@np.array([0,0,1.]))[...,None]>0,-u.N,u.N)
    j,g=ribbon(full,'z',S2,.0,.10,'underbody',outward=False); B+=j
    # engine bay: funnel from the opening to a floor
    zf=H['floor']; c=np.mean([q[1] for q in g],0); ring=[q[1] for q in g]; q=[[p,(p[0]*H.get('k',.56),c[1]+(p[1]-c[1])*.86,p[2]-.02),(p[0]*H.get('k',.56),c[1]+(p[1]-c[1])*.84,zf)] for p in ring]; f=quads(q,'underbody',closed_u=True,angle=40); B+=f if (f.cen()-c)[:,:2].ravel()@f.fn()[:,:2].ravel()<0 else f.flip()
    fl=[p[2] for p in q]; t=Soup([[(0,c[1],zf),fl[i],fl[(i+1)%len(fl)]] for i in range(len(fl))],None,'underbody'); B+=(t if t.fn()[:,2].mean()>0 else t.flip(False)).smooth()
    B+=sp['bay'] if 'bay' in sp else engine(c[1]+H.get('ey',0),zf,min(ray(S2,'z',.18,c[1]+H.get('ey',0)-.25,default=.8),ray(S2,'z',.18,c[1]+H.get('ey',0)+.3,default=.8))-.05,min(p[1] for p in full)+.10)
    out['bonnet']=(d+r+u).clean(); hy=max(p[1] for p in full); piv['bonnet']=(0,hy,ray(S2,'z',.02,hy-.03,default=.9)-.01)
    # bumpers
    for nm,front in(('bumper_F',True),('bumper_R',False)):
        b=sp[nm]; sg=-1 if front else 1
        if 'mesh' in b: P=b['mesh'].P.reshape(-1,3); lo,hi=P.min(0),P.max(0); out[nm]=b['mesh'].clean(); piv[nm]=(0,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2); continue
        w=lambda c,n:(c[:,1]*sg>b['y0'])
        K=[m for m in set(B.M) if m not in('underbody','brake','engine','hose')]; d,B=take(B,[b['side']],'x',w,K)
        if 'face' in b: e,B=take(B,[b['face']],'y',w,K); d=d+e
        d=simplify(d,simp); core=d.sel(np.isin(d.M,['paint','trim','carbon','paint_black','gap'])&(np.abs(d.fn()@np.array([0,0,1.]))<.93)); core=simplify(core,28)
        out[nm]=(d+offs(core,-.008,'trim',True)).clean(); c=core.copy(); c.P=c.P*[.955,1,1]; c.P[:,:,1]-=sg*.05; lim=abs(hub[0 if front else 1][0])+ar+.004; c.P[:,:,1]=sg*np.maximum(sg*c.P[:,:,1],lim); c.M[:]='underbody'; B+=c.clean()
        P=d.P.reshape(-1,3); lo,hi=P.min(0),P.max(0); ym=hi[1] if sg>0 else lo[1]; B+=box(0,ym-sg*.16,b.get('beam',(lo[2]+hi[2])/2),hi[0]*1.1,.06,.11,'brake',.01); piv[nm]=(0,ym-sg*.2,(lo[2]+hi[2])/2)
    k=B.M=='underbody'; B=simplify(B.sel(~k),simp)+B.sel(k)
    # cabin faces inside the wheel space become proper humps
    for hy,hz in hub:
        for sg in(-1,1):
            L=L.cut(circle(hy,hz,ar+.010,20),'x',None,lambda c,n,sg=sg:c[:,0]*sg>sp.get('well',.50)-.02)
    out.update(body=B.clean(),glass=G.clean(),liner=L.clean()); return out,piv
def engine(y,z0,zt,yf=-9):
    """generic four-cylinder dressing, between z0 and zt"""
    h=max(.12,zt-z0); s=box(.02,y,z0+h*.38,.34,.52,h*.70,'engine',.02); s+=box(.02,y,z0+h*.82,.24,.50,h*.22,'paint_black',.02); 
    for i in range(4): s+=tube([(.13,y-.18+.12*i,z0+h*.55),(.26,y-.18+.12*i,z0+h*.60),(.30,y-.18+.12*i,z0+h*.35)],.018,'brake',6)
    s+=box(-.27,y+.10,z0+h*.42,.17,.24,h*.55,'trim',.01)+box(-.27,y+.10,z0+h*.72,.175,.245,.02,'caliper',.004); s+=tube([(-.12,y-.24,z0+h*.7),(-.22,y-.34,z0+h*.7),(-.30,y-.25,z0+h*.55)],.030,'hose',7)
    s.P[:,:,1]=np.maximum(s.P[:,:,1],yf+.06); yr=max(yf,y-.42); s+=box(0,yr,z0+h*.42,.62,.05,h*.70,'trim',.01)+box(0,yr,z0+h*.80,.64,.06,.03,'brake',.005); return s
def ship(kind,B,G,L,X,I,SW,surf,sp,WL,M,im,seat_,steer,size=1024,samples=40,brakes=None,cols=None,simp=4.5):
    from meta import record
    P,piv=split(B,G,L,X,surf,sp,simp); I=I+P.pop('liner'); hw=sp['hubs']; we=sp.get('well',.5)
    for sg in(-1,1):
        x=we-.02; far=lambda c,n:np.ones(len(c),bool); k=(I.P[:,:,0]*sg).min(1)<x; k&=(I.P[:,:,0]*sg).max(1)>x; k&=np.array([any(p[:,1].min()<hy+sp['ar'] and p[:,1].max()>hy-sp['ar'] for hy,_ in hw) for p in I.P]); I=I.sel(~k)+I.sel(k).cut([(sg*x,-9),(sg*3,-9),(sg*3,9),(sg*x,9)],'z',lambda m:m)
    for hy,hz in hw: I=I.cut(circle(hy,hz,sp['ar']+.010,24),'x',None,lambda c,n:np.abs(c[:,0])>we-.02)
    for hy,hz in hw:                                      # inner wheel humps, seen from the cabin
        if hy+sp['ar']>sp['cab'][0] and hy-sp['ar']<sp['cab'][1]:
            w=quads([[(x,hy+(sp['ar']+.012)*math.cos(a),hz+(sp['ar']+.012)*math.sin(a)) for x in(sp.get('well',.5)-.012,.84)] for a in np.linspace(-.2,math.pi+.2,13)],'interior'); c=Soup([[(sp.get('well',.5)-.012,hy,hz)]+[(sp.get('well',.5)-.012,hy+(sp['ar']+.012)*math.cos(a),hz+(sp['ar']+.012)*math.sin(a)) for a in(t,t+math.pi/9)] for t in np.linspace(0,math.pi*8/9,9)],None,'interior').smooth()
            if (w.cen()-[0,hy,hz]).ravel()@(w.fn()*[0,1,1]).ravel()<0: w.flip()
            if c.fn()[:,0].mean()>0: c.flip()
            w=w+c; y_=w.cen()[:,1]; w=w.sel((y_>sp['cab'][0]+.05)&(y_<sp['cab'][1])); I=I+w+w.mirrored()
    P['interior']=simplify(I.clean(),sp.get('isimp',5)); P['wheelL']=WL.clean(); P['wheelR']=P['wheelL'].mirrored(); P['steering_wheel']=SW.copy().rot('x',steer[4]).move(*steer[:3])
    iso=['wheelL','wheelR']
    if brakes is not None: P['brakeL']=brakes; P['brakeR']=brakes.mirrored(); iso+=['brakeL','brakeR']
    print(kind,{k:len(v) for k,v in P.items()}); P={k:v for k,v in P.items() if len(v)}
    ao=bake_ao(P,size,samples,tuple(iso),('glass',),path=SCR+f'/ao_{kind}.png'); used={m for p in P.values() for m in p.M}
    im={**images([t for t in('carbon','tyre') if t=='tyre' or 'carbon' in used],ao),'gauges':tex.gauges('classic' if sp.get('style')=='classic' else 'modern'),**({'nav':tex.nav()} if 'nav' in used else {}),**im}
    nodes=[dict(name=n,mesh=P[n]) for n in('body','interior','glass') if n in P]; world={k:v.copy() for k,v in P.items()}
    q=P['steering_wheel']; u=q.UV2; q=SW.clean().copy(); 
    st=P['steering_wheel'].copy(); st.UV2=u; st.move(*[-x for x in steer[:3]]).rot('x',-steer[4]); nodes.append(dict(name='steering_wheel',mesh=st,translation=tuple(steer[:3]),rotx=steer[4]))
    for n in('door_FL','bonnet','bumper_F','bumper_R'): P[n].move(*[-x for x in piv[n]]); nodes.append(dict(name=n,mesh=P[n],translation=piv[n]))
    fr=sp.get('txr',sp['tx'])
    for n,sx,h in(('FL',1,0),('FR',-1,0),('RL',1,1),('RR',-1,1)):
        t=(sx*(sp['tx'] if h==0 else fr),*hw[h]); nodes.append(dict(name='wheel_'+n,mesh=P['wheelL' if sx>0 else 'wheelR'],share='w%d'%sx,translation=t))
        if brakes is not None: nodes.append(dict(name='brake_'+n,mesh=P['brakeL' if sx>0 else 'brakeR'],share='b%d'%sx,translation=t))
    t=write_glb(ASSETS+f'/{kind}.glb',nodes,M,im); print('GLB',kind,t)
    allb=Soup()
    for n in('body','door_FL','bonnet','bumper_F','bumper_R','glass'):
        if n in world: allb+=Soup(world[n].P,world[n].N,world[n].M)
    record(kind,dict(body=allb),hw,sp['tx'],sp['R'],seat_,t[0],size=t[1],steer=steer[:4],extra=dict(cockpit=sp['eye'],piv=piv,tint=sp.get('tint')))
