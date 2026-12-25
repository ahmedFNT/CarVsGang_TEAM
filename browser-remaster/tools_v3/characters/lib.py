import numpy as np,cv2
from numba import njit
from scipy import ndimage as ndi
from glbio import *
@njit(cache=True)
def raster(p,z,A,T,W,H,eps=1e-4):
    """p px coords (n,2), z depth larger=closer, A attributes; returns zbuf, attr image, tri id"""
    zb=np.full((H,W),-1e9);O=np.zeros((H,W,A.shape[1]));I=np.full((H,W),-1)
    for k in range(len(T)):
        a,b,c=T[k];x0,y0,x1,y1,x2,y2=p[a,0],p[a,1],p[b,0],p[b,1],p[c,0],p[c,1];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-12: continue
        for y in range(max(0,int(np.floor(min(y0,y1,y2)-.5))),min(H-1,int(np.ceil(max(y0,y1,y2)+.5)))+1):
            for x in range(max(0,int(np.floor(min(x0,x1,x2)-.5))),min(W-1,int(np.ceil(max(x0,x1,x2)+.5)))+1):
                u=((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/d;v=((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/d;w=1-u-v
                if u<-eps or v<-eps or w<-eps: continue
                q=u*z[a]+v*z[b]+w*z[c]
                if q>zb[y,x]:
                    zb[y,x]=q;I[y,x]=k
                    for m in range(A.shape[1]):O[y,x,m]=u*A[a,m]+v*A[b,m]+w*A[c,m]
    return zb,O,I
def samp(img,x,y):  # pixel centre coords
    return np.stack([ndi.map_coordinates(img[...,k].astype(np.float32),[y,x],order=1,mode='nearest') for k in range(img.shape[2])],-1) if img.ndim==3 else ndi.map_coordinates(img.astype(np.float32),[y,x],order=1,mode='nearest')
def normals(P,T):
    pid=np.unique(np.round(P*2e4).astype(np.int64),axis=0,return_inverse=True)[1].ravel();n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);N=np.zeros((pid.max()+1,3))
    for k in range(3):np.add.at(N,pid[T[:,k]],n)
    N=N[pid];return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def prim(g,name,i=0):
    p=g.mesh(name)[i];a=p['attributes'];r=dict(P=g.acc(a['POSITION']).astype(float),N=g.acc(a['NORMAL']).astype(float),uv=g.acc(a['TEXCOORD_0']).astype(float),J=g.acc(a['JOINTS_0']).astype(int),W=g.acc(a['WEIGHTS_0']).astype(float),T=g.acc(p['indices']).reshape(-1,3).astype(np.int64),mat=p['material'])
    r['M']=[g.acc(t['POSITION']).astype(float) for t in p.get('targets',[])];return r
VIEWS={'F':(0,1,1,2,1),'L':(2,-1,1,0,1),'R':(2,1,1,0,-1),'B':(0,-1,1,2,-1)}  # axis,sign for screen x; depth axis,sign.  L=camera at +x (char left side)
def proj(P,v): ax,s,ay,dz,ds=VIEWS[v];return s*P[:,ax],P[:,1],ds*P[:,dz]
def render(ms,v,S,cx,cy,W,H,bg=207):
    """ortho textured render; ms list of (P,T,uv,tex float); S px/m; returns uint8 RGB"""
    out=np.full((H,W,3),float(bg));zz=np.full((H,W),-1e9)
    for P,T,uv,tex in ms:
        x,y,z=proj(P,v);zb,O,I=raster(np.c_[(x-cx)*S+W/2,(cy-y)*S+H/2],z,uv,T,W,H);k=(I>=0)&(zb>zz);zz[k]=zb[k];h=tex.shape[0];out[k]=samp(tex,O[k][:,0]*h-.5,O[k][:,1]*h-.5)
    return out.clip(0,255).astype(np.uint8)
# image frames: 1x pixel coords. feet y, top y, height m, centre x per view
CH={'a':dict(src='nader',feet=742,top=42,h=1.79,cx=dict(F=173.5,R=540,L=853,B=1204)),
    'b':dict(src='karim',feet=745,top=46,h=1.86,cx=dict(F=178,R=546,L=853,B=1203)),
    'c':dict(src='karim',feet=1003,top=74,h=1.86,cx=dict(F=151,R=412,L=602,B=860))}
for c in CH.values(): c['S']=(c['feet']-c['top'])/c['h']
def m2px(k,v,x,y,q=4): c=CH[k];return ((c['cx'][v]+x*c['S'])+.5)*q-.5,((c['feet']-y*c['S'])+.5)*q-.5
def multiband(layers,ws,valids,cov,s1=14,s2=30):
    """two-band blend in texture space: colour/light from broad weights, detail from sharp ones. arrays are full textures"""
    def g(a,s):
        a=a.astype(np.float32);h,w=a.shape[:2];q=4
        return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(w//q,h//q),interpolation=cv2.INTER_AREA),(0,0),s/q),(w,h),interpolation=cv2.INTER_LINEAR)
    cf=cov.astype(np.float32);num=0;den=0;hn=0;hd=0
    for c,w,v in zip(layers,ws,valids):
        v=v*cf;bv=g(v,s1);low=g(c*v[...,None],s1)/np.maximum(bv,1e-4)[...,None];lw=(g(w,s2)/np.maximum(g(cf,s2),.02)+1e-5)*np.clip(bv/np.maximum(g(cf,s1),.02)*2-.3,0,1)*np.maximum(v,.02)+1e-9*(bv>1e-3)
        num=num+low*lw[...,None];den=den+lw;hn=hn+(c-low)*(w*v+1e-9)[...,None];hd=hd+w*v+1e-9
    return num/np.maximum(den,1e-12)[...,None]+hn/hd[...,None]
def diffuse(tex,conf,cov,su=70,sv=1.6):
    """replace low-confidence texels from confident neighbours, along the body's rows first"""
    c=(conf*cov).astype(np.float32);out=tex.astype(np.float32)
    def k(a,x,y):
        q=8 if min(x,y)>30 else 1
        if q==1:return cv2.GaussianBlur(a,(0,0),sigmaX=x,sigmaY=y)
        h,w=a.shape[:2];return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(w//q,h//q),interpolation=cv2.INTER_AREA),(0,0),sigmaX=x/q,sigmaY=y/q),(w,h),interpolation=cv2.INTER_LINEAR)
    num=0;den=0
    for x,y,wt in((su*.3,sv,1),(su,sv*2,.02),(su*1.5,su*.5,.0002),(su*4,su*4,1e-6)):
        a=k(c,x,y);num=num+wt*k(out*c[...,None],x,y);den=den+wt*a
    f=num/np.maximum(den,1e-12)[...,None];n=np.random.default_rng(1).normal(0,1,tex.shape[:2]).astype(np.float32);n=cv2.GaussianBlur(n,(0,0),.8);f=f*(1+.035*n/n.std())[...,None]
    return out*conf[...,None]+f*(1-conf[...,None])
