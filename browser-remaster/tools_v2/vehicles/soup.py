"""Triangle-soup modelling kit: smooth normals that survive cutting, adaptive curved
subdivision, projected polygon cuts (shut lines, lamps, windows, arches), primitives,
AO atlas baking through Blender, and a small GLB writer.
Working space: Blender style, Z up, car nose towards -Y, car's left side = +X."""
import math, json, struct, io, os
import numpy as np

def unit(a): 
    n=np.linalg.norm(a,axis=-1,keepdims=True); return a/np.where(n<1e-12,1,n)

class Soup:
    def __init__(s,P=None,N=None,M=None,UV=None):
        s.P=np.zeros((0,3,3)) if P is None else np.asarray(P,float)
        n=len(s.P); s.N=np.zeros((n,3,3)) if N is None else np.asarray(N,float)
        s.M=np.array([],dtype=object) if M is None else (np.array([M]*n,dtype=object) if isinstance(M,str) else np.asarray(M,dtype=object))
        s.UV=np.zeros((n,3,2)) if UV is None else np.asarray(UV,float)
    def __len__(s): return len(s.P)
    def __add__(s,o): return Soup(np.concatenate([s.P,o.P]),np.concatenate([s.N,o.N]),np.concatenate([s.M,o.M]),np.concatenate([s.UV,o.UV]))
    def copy(s): return Soup(s.P.copy(),s.N.copy(),s.M.copy(),s.UV.copy())
    def sel(s,mask): return Soup(s.P[mask],s.N[mask],s.M[mask],s.UV[mask])
    def cen(s): return s.P.mean(1)
    def fn(s): return unit(np.cross(s.P[:,1]-s.P[:,0],s.P[:,2]-s.P[:,0]))
    def mat(s,m): s.M[:]=m; return s
    def move(s,x=0,y=0,z=0): s.P=s.P+np.array([x,y,z]); return s
    def xf(s,R):
        R=np.asarray(R,float); s.P=s.P@R.T; s.N=unit(s.N@np.linalg.inv(R))
        if np.linalg.det(R)<0: s.flip(False)
        return s
    def scale(s,x,y=None,z=None): return s.xf(np.diag([x,x if y is None else y,x if z is None else z]))
    def rot(s,ax,deg):
        a=math.radians(deg);c,q=math.cos(a),math.sin(a)
        return s.xf({'x':[[1,0,0],[0,c,-q],[0,q,c]],'y':[[c,0,q],[0,1,0],[-q,0,c]],'z':[[c,-q,0],[q,c,0],[0,0,1]]}[ax])
    def flip(s,normals=True):
        s.P=s.P[:,::-1].copy(); s.N=s.N[:,::-1].copy(); s.UV=s.UV[:,::-1].copy()
        if normals: s.N=-s.N
        return s
    def mirrored(s): return s.copy().xf(np.diag([-1,1,1]))
    def clean(s):
        a=np.linalg.norm(np.cross(s.P[:,1]-s.P[:,0],s.P[:,2]-s.P[:,0]),axis=1); return s.sel(a>1e-9)
    # ---- normals
    def smooth(s,angle=40,weld=1e-4):
        n=len(s); q=np.round(s.P.reshape(-1,3)/weld).astype(np.int64)
        _,inv=np.unique(q,axis=0,return_inverse=True); inv=inv.ravel()
        cr=np.cross(s.P[:,1]-s.P[:,0],s.P[:,2]-s.P[:,0]); fn=unit(cr); ar=np.linalg.norm(cr,axis=1)
        e1=unit(np.roll(s.P,-1,1)-s.P); e2=unit(np.roll(s.P,1,1)-s.P); an=np.arccos(np.clip((e1*e2).sum(-1),-1,1))
        order=np.argsort(inv,kind='stable'); b=np.flatnonzero(np.r_[True,np.diff(inv[order])>0]); b=np.r_[b,len(order)]
        out=np.zeros((n*3,3)); ca=math.cos(math.radians(angle)); w=(an*np.sqrt(ar)[:,None]).ravel()
        for i in range(len(b)-1):
            c=order[b[i]:b[i+1]]; f=c//3; F=fn[f]; K=(F@F.T)>=ca; out[c]=(K*w[c][None])@F
        s.N=unit(out).reshape(n,3,3); return s
    # ---- adaptive curved subdivision (point-normal edge midpoints)
    def curved(s,tol=.0008,maxlen=9.,weld=1e-4):
        P=s.P;N=s.N; A=P;B=np.roll(P,-1,1);na=N;nb=np.roll(N,-1,1);d=B-A
        off=-((d*na).sum(-1,keepdims=True)*na-(d*nb).sum(-1,keepdims=True)*nb)/8
        L=np.linalg.norm(d,axis=-1); mag=np.linalg.norm(off,axis=-1); off=off*np.minimum(1,.12*L/np.maximum(mag,1e-9))[...,None]
        ka=np.round(A/weld).astype(np.int64);kb=np.round(B/weld).astype(np.int64)
        acc={};keys=[]
        for i in range(len(P)):
            for j in range(3):
                k=tuple(sorted((tuple(ka[i,j]),tuple(kb[i,j])))); keys.append(k); acc.setdefault(k,[]).append(off[i,j])
        res={k:(np.mean(v,0),0) for k,v in acc.items()}
        oP=[];oN=[];oM=[];oU=[]
        for i in range(len(P)):
            mids=[None]*3
            for j in range(3):
                o=res[keys[i*3+j]][0]
                if np.linalg.norm(o)>tol or L[i,j]>maxlen:
                    k=(j+1)%3; mids[j]=((P[i,j]+P[i,k])/2+o,unit(N[i,j]+N[i,k]),(s.UV[i,j]+s.UV[i,k])/2)
            v=[(P[i,j],N[i,j],s.UV[i,j]) for j in range(3)]; c=[j for j in range(3) if mids[j] is not None]
            if not c: T=[v]
            elif len(c)==3: T=[[v[0],mids[0],mids[2]],[mids[0],v[1],mids[1]],[mids[2],mids[1],v[2]],[mids[0],mids[1],mids[2]]]
            elif len(c)==1: j=c[0]; T=[[v[j],mids[j],v[(j+2)%3]],[mids[j],v[(j+1)%3],v[(j+2)%3]]]
            else:
                j=[q for q in range(3) if mids[q] is None][0]; a,b_,c_=v[j],v[(j+1)%3],v[(j+2)%3]; m1,m2=mids[(j+1)%3],mids[(j+2)%3]
                T=[[m1,c_,m2],[a,b_,m1],[a,m1,m2]]
            for t in T: oP.append([q[0] for q in t]);oN.append([q[1] for q in t]);oU.append([q[2] for q in t]);oM.append(s.M[i])
        return Soup(oP,oN,oM,oU).clean()
    # ---- projected cut. poly: convex 2D polygon in the plane perpendicular to axis.
    def cut(s,poly,axis,mat,where=None,only=None):
        """Split along poly; triangles inside get `mat` (None = removed). where(cen,fn)->mask."""
        ij={'x':(1,2),'y':(0,2),'z':(0,1)}[axis]; poly=np.asarray(poly,float)
        area=np.sum(poly[:,0]*np.roll(poly[:,1],-1)-np.roll(poly[:,0],-1)*poly[:,1])
        if area<0: poly=poly[::-1]
        e_=np.roll(poly,-1,0)-poly; f_=np.roll(e_,-1,0); L_=np.hypot(*e_.T)*np.hypot(*f_.T)
        if len(poly)>3 and ((e_[:,0]*f_[:,1]-e_[:,1]*f_[:,0])<-1e-4*np.maximum(L_,1e-9)).any():    # concave outline: cut it piece by piece
            from mathutils.geometry import tessellate_polygon
            for t in tessellate_polygon([[(float(p[0]),float(p[1]),0.) for p in poly]]): s=s.cut([poly[i] for i in t],axis,mat,where,only)
            return s
        U=s.P[:,:,ij]; lo,hi=poly.min(0),poly.max(0)
        m=(U.max(1)>=lo).all(1)&(U.min(1)<=hi).all(1)
        if where is not None: m&=where(s.cen(),s.fn())
        if only is not None: m&=np.isin(s.M,only)
        keep=s.sel(~m); A=np.concatenate([s.P[m],s.N[m],s.UV[m]],-1); Ms=s.M[m]
        tri=[(A[i],Ms[i]) for i in range(len(A))]; done=[]
        for k in range(len(poly)):
            a=poly[k];b=poly[(k+1)%len(poly)];e=b-a;L=math.hypot(*e)
            if L<1e-9: continue
            nx,ny=-e[1]/L,e[0]/L; nxt=[]
            for t,mm in tri:
                d=(t[:,ij[0]]-a[0])*nx+(t[:,ij[1]]-a[1])*ny; d=np.where(abs(d)<2e-6,0,d)
                if (d>=0).all(): nxt.append((t,mm)); continue
                if (d<=0).all(): done.append((t,mm)); continue
                ins=[];out=[]
                for i in range(3):
                    j=(i+1)%3; p,q=t[i],t[j]
                    if d[i]>=0: ins.append(p)
                    if d[i]<=0: out.append(p)
                    if d[i]*d[j]<0:
                        # interpolate in a canonical direction so neighbours agree
                        if tuple(p[:3])>tuple(q[:3]): p,q,di,dj=q,p,d[j],d[i]
                        else: di,dj=d[i],d[j]
                        r=p+(q-p)*(di/(di-dj)); ins.append(r);out.append(r)
                for i in range(1,len(ins)-1): nxt.append((np.array([ins[0],ins[i],ins[i+1]]),mm))
                for i in range(1,len(out)-1): done.append((np.array([out[0],out[i],out[i+1]]),mm))
            tri=nxt
        ts=done+([] if mat is None else [(t,mat(q) if callable(mat) else mat) for t,q in tri])
        if not ts: return keep
        A=np.array([t for t,_ in ts]); r=keep+Soup(A[:,:,:3],unit(A[:,:,3:6]),[q for _,q in ts],A[:,:,6:])
        return r.clean()
    def line(s,pts,w,axis,mat,where=None,only=None,closed=False):
        pts=[np.asarray(p,float) for p in pts]; n=len(pts); segs=n if closed else n-1
        def nrm(i,j): e=pts[j%n]-pts[i%n]; e=e/np.hypot(*e); return np.array([-e[1],e[0]])
        off=[]
        for i in range(n):
            a=nrm(i-1,i) if (i>0 or closed) else nrm(i,i+1); b=nrm(i,i+1) if (i<n-1 or closed) else a
            m=(a+b); m/=np.hypot(*m); off.append(m*w/2/max(.4,m@a))
        for i in range(segs):
            j=(i+1)%n; s=s.cut([pts[i]-off[i],pts[j]-off[j],pts[j]+off[j],pts[i]+off[i]],axis,mat,where,only)
        return s
    def extrude_in(s,mat,depth,wallmat=None,direction=None,weld=1e-5):
        """Push faces of `mat` inwards by depth (along -normal or a fixed direction) and wall the rim."""
        m=s.M==mat; R=s.sel(m); 
        if not len(R): return s
        q=np.round(R.P/weld).astype(np.int64); d=-R.N if direction is None else np.broadcast_to(np.asarray(direction,float),R.N.shape)
        # average direction per welded vertex
        _,inv=np.unique(q.reshape(-1,3),axis=0,return_inverse=True); inv=inv.ravel(); acc=np.zeros((inv.max()+1,3)); np.add.at(acc,inv,d.reshape(-1,3)); D=unit(acc)[inv].reshape(-1,3,3)
        cnt={}
        for i in range(len(R)):
            for j in range(3):
                k=(tuple(q[i,j]),tuple(q[i,(j+1)%3])); cnt[k]=(i,j)
        W=[]
        P2=R.P+D*depth
        op=[ij for (a,b),ij in cnt.items() if (b,a) not in cnt]; EA=np.array([R.P[i,j] for i,j in op]); EB=np.array([R.P[i,(j+1)%3] for i,j in op]); ED=EB-EA; EL=np.maximum((ED**2).sum(1),1e-18)
        def seam(i,j):      # edge lies on opposite open edges: a T-junction inside the face set, not a rim
            a,b=R.P[i,j],R.P[i,(j+1)%3]
            for f in(.31,.69):
                p=a+(b-a)*f; t=((p-EA)*ED).sum(1)/EL; q_=EA+ED*np.clip(t,0,1)[:,None]; k=(((p-q_)**2).sum(1)<4e-9)&((ED@(b-a))<0)
                if not k.any(): return False
            return True
        for (a,b),(i,j) in cnt.items():
            if (b,a) in cnt or seam(i,j): continue
            k=(j+1)%3
            if abs(R.P[i,j,0])<2e-4 and abs(R.P[i,k,0])<2e-4: continue      # half models: no wall on the mirror plane
            W+= [[R.P[i,j],R.P[i,k],P2[i,k]],[R.P[i,j],P2[i,k],P2[i,j]]]
        w=Soup(np.array(W),None,wallmat or mat) if W else Soup()
        if len(w): w.N=np.repeat(w.fn()[:,None],3,1)
        R.P=P2
        return s.sel(~m)+R+w
    def box_uv(s,scale,mask=None):
        """Triplanar UV by dominant face normal, `scale` metres per tile."""
        n=np.abs(s.fn()); ax=n.argmax(1); 
        for a,(i,j) in enumerate([(1,2),(0,2),(0,1)]):
            m=ax==a
            if mask is not None: m&=mask
            s.UV[m]=s.P[m][:,:,(i,j)]/scale
        return s
    def warp(s,f): sh=s.P.shape; s.P=f(s.P.reshape(-1,3)).reshape(sh); return s

# ---------------- primitives
def quads(grid,mat,closed_u=False,closed_v=False,uv=None,angle=40,flip=False):
    """grid[u][v] of points -> smooth Soup"""
    G=np.asarray(grid,float);nu,nv=G.shape[:2];P=[];U=[]
    for i in range(nu if closed_u else nu-1):
        for j in range(nv if closed_v else nv-1):
            i2,j2=(i+1)%nu,(j+1)%nv; a,b,c,d=G[i,j],G[i2,j],G[i2,j2],G[i,j2]
            if uv is None: ua,ub,uc,ud=[(0,0)]*4
            else: ua,ub,uc,ud=uv(i,j),uv(i+1,j),uv(i+1,j+1),uv(i,j+1)
            P+=[[a,b,c],[a,c,d]];U+=[[ua,ub,uc],[ua,uc,ud]]
    s=Soup(P,None,mat,U)
    if flip: s.flip(False)
    return s.clean().smooth(angle)
def poly_prism(pts,axis,a,b,mat,bevel=0,angle=30):
    """Convex/simple star polygon prism along axis from a to b, optional bevel on both caps."""
    pts=np.asarray(pts,float); c=pts.mean(0); ar=np.sum(pts[:,0]*np.roll(pts[:,1],-1)-np.roll(pts[:,0],-1)*pts[:,1])
    if ar<0: pts=pts[::-1]
    def ring(p,t): return [{'x':(t,q[0],q[1]),'y':(q[0],t,q[1]),'z':(q[0],q[1],t)}[axis] for q in p]
    if bevel:
        e=np.roll(pts,-1,0)-pts; n=np.stack([e[:,1],-e[:,0]],1); n/=np.linalg.norm(n,axis=1,keepdims=True); m=n+np.roll(n,1,0); m/=np.linalg.norm(m,axis=1,keepdims=True)
        inn=pts-m*bevel/np.maximum(.5,(m*n).sum(1,keepdims=True)); R=[ring(inn,a),ring(pts,a+bevel),ring(pts,b-bevel),ring(inn,b)]
    else: R=[ring(pts,a),ring(pts,b)]
    s=quads(R,mat,closed_v=True,angle=angle); n=len(pts); P=[]
    for r,fl in((R[0],1),(R[-1],0)):
        for i in range(1,n-1): t=[r[0],r[i],r[i+1]]; P.append(t if fl else t[::-1])
    s=s+Soup(P,None,mat)
    # make outward
    vol=np.einsum('ij,ij->i',s.P[:,0],np.cross(s.P[:,1],s.P[:,2])).sum()
    if vol<0: s.flip(False)
    return s.clean().smooth(angle)
def box(cx,cy,cz,sx,sy,sz,mat,bevel=0,angle=30,seg=1):
    x,y=sx/2,sy/2
    if bevel and seg>1:
        r=bevel; pts=[]
        for (qx,qy,a0) in((x-r,y-r,0),(-x+r,y-r,90),(-x+r,-y+r,180),(x-r,-y+r,270)):
            for k in range(seg+1): a=math.radians(a0+90*k/seg); pts.append((qx+r*math.cos(a),qy+r*math.sin(a)))
    elif bevel: r=bevel; pts=[(x-r,y),(-x+r,y),(-x,y-r),(-x,-y+r),(-x+r,-y),(x-r,-y),(x,-y+r),(x,y-r)]
    else: pts=[(x,y),(-x,y),(-x,-y),(x,-y)]
    return poly_prism(pts,'z',-sz/2,sz/2,mat,bevel,angle).move(cx,cy,cz)
def rounded_rect(cx,cy,w,h,r,seg=4):
    pts=[]
    for (qx,qy,a0) in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for k in range(seg+1): a=math.radians(a0+90*k/seg); pts.append((cx+qx+r*math.cos(a),cy+qy+r*math.sin(a)))
    return pts
def circle(cx,cy,r,n=24,a0=0): return [(cx+r*math.cos(a0+2*math.pi*i/n),cy+r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
def lathe_x(prof,mat,n=36,uvs=None,angle=40,ureps=1):
    """prof: [(x,r),...] spun about the X axis; outward normals when x increases with r outside"""
    G=[[(x,r*math.sin(2*math.pi*i/n),r*math.cos(2*math.pi*i/n)) for x,r in prof] for i in range(n+1)]
    L=np.r_[0,np.cumsum([math.dist(prof[i],prof[i+1]) for i in range(len(prof)-1)])]; L=L/L[-1] if uvs is None else uvs
    s=quads(G,mat,uv=lambda i,j:(i/n*ureps,L[j]),angle=angle,flip=True); return s
def tube(path,r,mat,n=8,closed=False,angle=60,cap=True):
    P=np.asarray(path,float);m=len(P);rr=np.broadcast_to(r,(m,)); G=[];up=None
    for i in range(m):
        t=unit((P[(i+1)%m]-P[i-1]) if closed or 0<i<m-1 else (P[1]-P[0] if i==0 else P[-1]-P[-2]))
        if up is None: up=np.array([0,0,1.]) if abs(t[2])<.9 else np.array([1.,0,0])
        a=unit(np.cross(t,up)); b=np.cross(a,t); up=b
        G.append([P[i]+rr[i]*(math.cos(2*math.pi*k/n)*a+math.sin(2*math.pi*k/n)*b) for k in range(n)])
    s=quads(G,mat,closed_u=closed,closed_v=True,angle=angle)
    if not closed and cap:
        T=[]
        for k in range(1,n-1): T+=[[G[0][0],G[0][k+1],G[0][k]],[G[-1][0],G[-1][k],G[-1][k+1]]]
        s=s+Soup(T,None,mat)
    mid=s.cen(); 
    # orient outward from the centre line
    d=((mid[:,None]-P[None])**2).sum(-1).argmin(1); 
    if ((mid-P[d])*s.fn()).sum(1).mean()<0: s.flip(False)
    return s.clean().smooth(angle)
def text(txt,size,depth,mat,res=2):
    """Extruded text from Blender's built-in font, in the XZ plane facing -Y, centred"""
    import bpy
    c=bpy.data.curves.new('t','FONT'); c.body=txt; c.size=size; c.extrude=depth/2; c.align_x='CENTER'; c.align_y='CENTER'; c.resolution_u=res; c.space_character=1.15
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
    V=np.array([v.co for v in me.vertices]); F=np.array([t.vertices for t in me.loop_triangles]); bpy.data.objects.remove(o)
    return Soup(V[F],None,mat).clean().smooth(30).rot('x',90)

# ---------------- decimation through Blender
def decimate(s,ratio,angle=40):
    import bpy
    q=np.round(s.P.reshape(-1,3)/1e-5).astype(np.int64);_,ix,inv=np.unique(q,axis=0,return_index=True,return_inverse=True)
    me=bpy.data.meshes.new('d');me.from_pydata([tuple(v) for v in s.P.reshape(-1,3)[ix]],[],[tuple(int(k) for k in f) for f in inv.reshape(-1,3) if len(set(f))==3]);o=bpy.data.objects.new('d',me);bpy.context.scene.collection.objects.link(o)
    m=o.modifiers.new('d','DECIMATE');m.ratio=ratio;dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();e.calc_loop_triangles()
    V=np.array([v.co for v in e.vertices]);F=np.array([t.vertices for t in e.loop_triangles]);bpy.data.objects.remove(o)
    return Soup(V[F],None,s.M[0]).clean().smooth(angle)

# ---------------- AO atlas
def bake_ao(parts,size=1024,samples=48,isolated=(),nobake=(),noocc=('glass','lens'),path='/tmp/ao.png',margin=4,ground=True,floor=.0):
    """parts: {name:Soup}. Gives each soup .UV2 and writes a single AO image. isolated parts see only themselves."""
    import bpy
    sc=bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    names=[n for n in parts if n not in nobake]; P=np.concatenate([parts[n].P for n in names]); N=np.concatenate([parts[n].N for n in names]); M=np.concatenate([parts[n].M for n in names]); T=np.concatenate([[n]*len(parts[n]) for n in names])
    def mk(P,N,name):
        q=np.round(P.reshape(-1,3)/2e-5).astype(np.int64);_,ix,inv=np.unique(q,axis=0,return_index=True,return_inverse=True); f=inv.reshape(-1,3)
        me=bpy.data.meshes.new(name); V=P.reshape(-1,3)[ix]
        # slivers whose corners weld together, and repeated faces, keep private vertices (Blender crashes on them)
        so=np.sort(f,1); _,fi=np.unique(so,axis=0,return_index=True); dup=np.ones(len(f),bool); dup[fi]=False
        bad=(f[:,0]==f[:,1])|(f[:,1]==f[:,2])|(f[:,0]==f[:,2])|dup; f=f.copy(); f[bad]=len(V)+np.arange(bad.sum()*3).reshape(-1,3); V=np.concatenate([V,P[bad].reshape(-1,3)])
        me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel())
        me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3); me.update(calc_edges=True)
        me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); me.normals_split_custom_set([tuple(v) for v in N.reshape(-1,3)])
        o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
    big=mk(P,N,'big'); 
    assert len(big.data.polygons)==len(P)
    bpy.context.view_layer.objects.active=big; big.select_set(True)
    big.data.uv_layers.new(name='ao'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.0015,area_weight=.3,correct_aspect=False); bpy.ops.object.mode_set(mode='OBJECT')
    uv=np.empty(len(P)*6,dtype=np.float32); big.data.uv_layers['ao'].data.foreach_get('uv',uv); uv=uv.reshape(-1,3,2)
    bpy.data.objects.remove(big)
    img=bpy.data.images.new('ao',size,size,float_buffer=False); img.colorspace_settings.name='Non-Color'; img.generated_color=(1,1,1,1)
    mt=bpy.data.materials.new('ao'); mt.use_nodes=True; tn=mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image=img; mt.node_tree.nodes.active=tn
    sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=False; sc.render.bake.margin=margin; sc.render.bake.use_clear=False
    if not sc.world: sc.world=bpy.data.worlds.new('w')
    sc.world.light_settings.distance=.9
    px=np.ones(size*size*4,dtype=np.float32); img.pixels.foreach_set(px)
    def run(mask,occl,gnd):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        o=mk(P[mask],N[mask],'t'); l=o.data.uv_layers.new(name='ao'); l.data.foreach_set('uv',uv[mask].ravel()); o.data.materials.append(mt)
        if occl is not None and occl.any(): mk(P[occl],N[occl],'occ').data.materials.append(bpy.data.materials.new('x'))
        if gnd:
            g=Soup([[(-6,-6,floor),(6,-6,floor),(6,6,floor)],[(-6,-6,floor),(6,6,floor),(-6,6,floor)]]).smooth(); mk(g.P,g.N,'g')
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.object.bake(type='AO')
    iso=np.isin(T,list(isolated)); gl=np.isin(M,list(noocc)); run(~iso&~gl,None,ground)
    for n in isolated: run(T==n,None,False)
    img.filepath_raw=path; img.file_format='PNG'; img.save()
    k=0
    for n in names: c=len(parts[n]); parts[n].UV2=uv[k:k+c].astype(float); k+=c
    for n in nobake: parts[n].UV2=np.zeros((len(parts[n]),3,2))
    from PIL import Image, ImageFilter
    im=Image.open(path).convert('L').filter(ImageFilter.GaussianBlur(.8)); a=np.asarray(im)/255.; a=.16+.84*np.power(a,.85)
    Image.fromarray((a*255).astype(np.uint8)).save(path); return path

# ---------------- GLB writer
def write_glb(path,nodes,materials,images,extras=None):
    """nodes: [{name,mesh:Soup|None,translation:(x,y,z) Z-up,children?:[...], share?:key}] ; materials: {name: gltf dict, texture refs by image name via {'tex':name,'uv':0|1}}
    images: {name: (bytes,mime)}"""
    J=dict(asset=dict(version='2.0',generator='CarVsGang tools/vehicles'),scene=0,scenes=[dict(nodes=[0])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],buffers=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)])
    B=bytearray(); used=set()
    def view(b,target=None):
        while len(B)%4: B.append(0)
        v=dict(buffer=0,byteOffset=len(B),byteLength=len(b)); B.extend(b)
        if target: v['target']=target
        J['bufferViews'].append(v); return len(J['bufferViews'])-1
    def acc(a,ct,typ,target,norm=False,mm=False):
        d=dict(bufferView=view(a.tobytes(),target),componentType=ct,count=len(a),type=typ)
        if norm: d['normalized']=True
        if mm: d['min']=[float(x) for x in a.min(0)]; d['max']=[float(x) for x in a.max(0)]
        J['accessors'].append(d); return len(J['accessors'])-1
    mi={};ti={};ext=set()
    def webp(b):
        from PIL import Image
        o=io.BytesIO(); Image.open(io.BytesIO(b)).save(o,'WEBP',quality=84,method=6); return o.getvalue()
    def tex(ref):
        n=ref['tex']
        if n not in ti:
            b,mime=images[n]; w=webp(b) if len(b)>9000 else b
            if len(w)<len(b): J['images'].append(dict(name=n,mimeType='image/webp',bufferView=view(w))); J['textures'].append(dict(sampler=0,extensions=dict(EXT_texture_webp=dict(source=len(J['images'])-1)))); ext.add('EXT_texture_webp')
            else: J['images'].append(dict(name=n,mimeType=mime,bufferView=view(b))); J['textures'].append(dict(sampler=0,source=len(J['images'])-1))
            ti[n]=len(J['textures'])-1
        r=dict(index=ti[n]); 
        if ref.get('uv'): r['texCoord']=ref['uv']
        for k in('scale','strength'): 
            if k in ref: r[k]=ref[k]
        return r
    def conv(o): 
        if isinstance(o,dict): return tex(o) if 'tex' in o else {k:conv(v) for k,v in o.items()}
        return o
    def usesuv(o): return isinstance(o,dict) and (('tex' in o and not o.get('uv')) or any(usesuv(v) for v in o.values()))
    shared={}
    def mat(n):
        if n not in mi:
            d=dict(name=n,**conv(materials[n])); ext.update(d.get('extensions',{}).keys()); J['materials'].append(d); mi[n]=len(J['materials'])-1
        return mi[n]
    def mesh(name,s):
        prims=[]
        s=s.clean()if not hasattr(s,'UV2') else s
        for m in sorted(set(s.M)):
            k=s.M==m; p=s.P[k].reshape(-1,3)[:,[0,2,1]]*[1,1,-1]; n=unit(s.N[k].reshape(-1,3))[:,[0,2,1]]*[1,1,-1]
            cols=[p.astype(np.float32),n.astype(np.float32)]; has0=usesuv(materials[m]); ao='occlusionTexture' in materials[m]
            if has0: u=s.UV[k].reshape(-1,2).copy(); u[:,1]=1-u[:,1]; cols.append(u.astype(np.float32))
            if ao: u=s.UV2[k].reshape(-1,2).copy(); u[:,1]=1-u[:,1]; cols.append(u.astype(np.float32))
            A=np.concatenate(cols,1); key=np.round(A/np.r_[[1e-5]*3,[4e-3]*3,[1e-4]*(A.shape[1]-6)]).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); A=A[ix]; inv=inv.ravel()
            nn=np.round(unit(A[:,3:6])*127).astype(np.int8); nn=np.c_[nn,np.zeros(len(nn),np.int8)]
            at=dict(POSITION=acc(A[:,:3].astype(np.float32),5126,'VEC3',34962,mm=True)); 
            # float normals: int8 needs KHR_mesh_quantization and bands on big reflective panels
            at['NORMAL']=acc(A[:,3:6].astype(np.float32),5126,'VEC3',34962); c=6
            if has0: at['TEXCOORD_0']=acc(A[:,c:c+2].astype(np.float32),5126,'VEC2',34962); c+=2
            if ao: 
                at['TEXCOORD_1']=acc((np.clip(A[:,c:c+2],0,1)*65535).round().astype(np.uint16),5123,'VEC2',34962,norm=True)
                if not has0: at['TEXCOORD_0']=at['TEXCOORD_1']
            idx=inv.astype(np.uint16 if len(A)<65535 else np.uint32); prims.append(dict(attributes=at,indices=acc(idx,5123 if len(A)<65535 else 5125,'SCALAR',34963),material=mat(m)))
        J['meshes'].append(dict(name=name,primitives=prims)); return len(J['meshes'])-1
    def node(d):
        i=len(J['nodes']); q=dict(name=d['name']); J['nodes'].append(q)
        if 'translation' in d: x,y,z=d['translation']; q['translation']=[x,z,-y]
        if 'rotx' in d: a=math.radians(d['rotx'])/2; q['rotation']=[math.sin(a),0,0,math.cos(a)]
        if d.get('mesh') is not None:
            k=d.get('share') or id(d['mesh'])
            if k not in shared: shared[k]=mesh(d['name'],d['mesh'])
            q['mesh']=shared[k]
        if d.get('extras'): q['extras']=d['extras']
        ch=[node(c) for c in d.get('children',[])]
        if ch: q['children']=ch
        return i
    node(dict(name=os.path.basename(path).split('.')[0],children=nodes,extras=extras))
    if ext: J['extensionsUsed']=sorted(ext)
    if 'EXT_texture_webp' in ext: J['extensionsRequired']=['EXT_texture_webp']
    J['buffers']=[dict(byteLength=len(B))]
    for k in('textures','images'): 
        if not J[k]: del J[k]
    js=json.dumps(J,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); 
    while len(B)%4: B.append(0)
    out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B)
    J2=sum(J['accessors'][p['indices']]['count']//3 for n in J['nodes'] if 'mesh' in n for p in J['meshes'][n['mesh']]['primitives'])
    tmp=path+'.tmp'; open(tmp,'wb').write(out); os.replace(tmp,path); return J2,len(out)

def simplify(s,deg=1.5,weld=2e-5,_try=0):
    """Dissolve the needless splits left by cut(), keeping material borders, vertices and shading normals."""
    import bpy,bmesh
    holes=[]
    q=np.round(s.P.reshape(-1,3)/weld).astype(np.int64);_,ix,inv=np.unique(q,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();f=inv.reshape(-1,3)
    mats=sorted(set(s.M)); mi={m:i for i,m in enumerate(mats)}; V=s.P.reshape(-1,3)[ix]; NN=s.N.reshape(-1,3); UU=s.UV.reshape(-1,2)
    bm=bmesh.new(); lay=bm.verts.layers.int.new('id'); bv=[bm.verts.new(v) for v in V]
    for i,v in enumerate(bv): v[lay]=i
    for i,t in enumerate(f):
        if len(set(t))<3: continue
        try: g=bm.faces.new([bv[k] for k in t]); g.material_index=mi[s.M[i]]
        except ValueError: pass
    bm.normal_update(); bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(deg),use_dissolve_boundaries=False,verts=bm.verts,edges=bm.edges,delimit={'MATERIAL'})
    # triangulate each polygon and check it: folded results (rings round a window) fall back to ear clipping in the polygon's own plane
    from mathutils.geometry import tessellate_polygon
    bm.normal_update(); big=[g for g in bm.faces if len(g.verts)>3]; keep=[g for g in bm.faces if len(g.verts)==3]; T=[[v[lay] for v in g.verts] for g in keep]; M=[g.material_index for g in keep]; nb=0; src=None
    def area(tr): a=V[np.array(tr)]; return np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1).sum()/2
    rec=[([v[lay] for v in g.verts],g.calc_area(),g.material_index,np.array(g.normal)) for g in big]; bmesh.ops.delete(bm,geom=keep,context='FACES_ONLY')
    for ids,A0,mm,no in rec:
        t=[[ids[i] for i in x] for x in tessellate_polygon([[V[i] for i in ids]])]
        if t:
            q_=V[np.array(t)]; c_=np.cross(q_[:,1]-q_[:,0],q_[:,2]-q_[:,0])@no
            if c_.sum()<0: t=[x[::-1] for x in t]
        if not t or abs(area(t)-A0)>A0*.02+1e-6:
            nb+=1; t0=t; po=V[ids]; u_=po[1]-po[0]; u_=u_-no*(u_@no); u_/=max(1e-12,np.linalg.norm(u_)); w_=np.cross(no,u_); P2=np.c_[po@u_,po@w_]; idx=list(range(len(ids))); t=[]
            def cr(a,b,c): return (P2[b,0]-P2[a,0])*(P2[c,1]-P2[a,1])-(P2[b,1]-P2[a,1])*(P2[c,0]-P2[a,0])
            while len(idx)>3:
                best=None
                for k in range(len(idx)):
                    a,b,c=idx[k-1],idx[k],idx[(k+1)%len(idx)]; ar_=cr(a,b,c)
                    if ar_<=1e-10: continue
                    if any(cr(a,b,p)>1e-10 and cr(b,c,p)>1e-10 and cr(c,a,p)>1e-10 for p in idx if p not in(a,b,c)): continue
                    d_=((P2[a]-P2[c])**2).sum()
                    if best is None or d_<best[0]: best=(d_,k,(a,b,c))
                if best is None:                       # only collinear corners left
                    idx.pop(min(range(len(idx)),key=lambda k:abs(cr(idx[k-1],idx[k],idx[(k+1)%len(idx)])))); continue
                t.append([ids[i] for i in best[2]]); idx.pop(best[1])
            t.append([ids[i] for i in idx])
            if t0 and abs(area(t0)-A0)<abs(area(t)-A0): t=t0
            sh=abs((P2[:,0]*np.roll(P2[:,1],-1)-np.roll(P2[:,0],-1)*P2[:,1]).sum())/2; q_=V[np.array(t)]; c_=np.cross(q_[:,1]-q_[:,0],q_[:,2]-q_[:,0])@no/2; mis=max(abs(c_.sum()-sh),-c_[c_<0].sum())
            if mis>1.5e-4: holes.append((V[ids].min(0)-2e-3,V[ids].max(0)+2e-3,str(mats[mm]).split('~')[0]))
        T+=t; M+=[mm]*len(t)
    if holes and _try<3:            # a polygon could not be refilled cleanly: keep its original triangles and run again
        s=s.copy(); c=s.cen(); base=np.array([str(m).split('~')[0] for m in s.M],dtype=object); k=np.zeros(len(s),bool)
        for lo,hi,m in holes: k|=(base==m)&(c>=lo).all(1)&(c<=hi).all(1)
        s.M[k]=np.array([f'{m}~{i}' for m,i in zip(base[k],np.flatnonzero(k))],dtype=object); bm.free(); r=simplify(s,deg,weld,_try+1); r.M=np.array([str(m).split('~')[0] for m in r.M],dtype=object); return r
    if holes: print('simplify: HOLE left',holes)
    bm.free(); T=np.array(T); P=V[T]; M=np.array(mats,dtype=object)[np.array(M)]
    order=np.argsort(inv,kind='stable'); st=np.searchsorted(inv[order],np.arange(len(V)+1)); fn=unit(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])); N=np.zeros(P.shape);U=np.zeros((len(T),3,2)); cm=np.repeat(s.M,3)
    for i in range(len(T)):
        for j in range(3):
            c=order[st[T[i,j]]:st[T[i,j]+1]]; d=NN[c]@fn[i]+.5*(cm[c]==M[i]); k=c[d.argmax()]; N[i,j]=NN[k];U[i,j]=UU[k]
    return Soup(P,N,M,U).clean()
