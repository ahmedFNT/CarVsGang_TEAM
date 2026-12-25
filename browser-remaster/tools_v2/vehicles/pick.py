"""which triangle is under a preview pixel: pick.py glb px py eye look fov"""
from check import *
def pick(path,px,py,e,l,fov,W=800,H=470):
    e,l=np.array(e,float),np.array(l,float); f=l-e; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,f); k=np.tan(np.radians(fov/2)); d=f+r*((px/W*2-1)*k*W/H)+u*((1-py/H*2)*k); out=[]
    for n,(t,ms) in load(path).items():
        for m,T in ms:
            A,B,C=(T[:,i]+t for i in range(3)); a,b=B-A,C-A; h=np.cross(d,b); de=(a*h).sum(1); de=np.where(abs(de)<1e-14,1e-14,de); s=e-A; v=(s*h).sum(1)/de; q=np.cross(s,a); w=(q@d)/de; z=(b*q).sum(1)/de
            for i in np.flatnonzero((v>=0)&(w>=0)&(v+w<=1)&(z>0)): out.append((round(z[i],3),n,m,'front' if de[i]>0 else 'back',(e+d*z[i]).round(3).tolist()))
    return sorted(out)[:9]
if __name__=='__main__':
    for r in pick(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),*map(eval,sys.argv[4:7])): print(*r)
