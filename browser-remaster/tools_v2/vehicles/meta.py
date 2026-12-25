"""Writes one car entry to assets/vehicles.json (glTF space: Y up, +Z forward, +X = car's left)."""
import json,os,numpy as np
from common import ASSETS
def record(name,parts,hub,tx,R,seat,tris,size=0,steer=None,extra=None):
    body=[p for n,p in parts.items() if n in('body','glass')]; A=np.concatenate([p.P.reshape(-1,3) for p in body]); lo,hi=A.min(0),A.max(0)
    ex=np.concatenate([p.sel(p.M=='paint').P.reshape(-1,3) for p in body]); ex=ex[ex[:,2]<.85]; f=lambda v:[round(float(v[0]),3),round(float(v[2]),3),round(float(-v[1]),3)]
    def lamps(mat,front):
        s=parts['body']; P=s.sel(s.M==mat).P.reshape(-1,3); P=P[(P[:,1]<0) if front else (P[:,1]>0)]; out=[]
        if front: P=P[P[:,2]>P[:,2].max()-.25]
        for sg in(1,-1): q=P[P[:,0]*sg>.1]; c=(q.min(0)+q.max(0))/2; c[1]=q[:,1].min() if front else q[:,1].max(); out.append(f(c))
        return out
    r=lambda x:round(float(x),3)
    d=dict(length=r(hi[1]-lo[1]),width=r(ex[:,0].max()-ex[:,0].min()),widthWithMirrors=r(hi[0]-lo[0]),height=r(hi[2]),wheelbase=r(hub[1][0]-hub[0][0]),axles=dict(front=r(-hub[0][0]),rear=r(-hub[1][0])),track=r(2*tx),wheelRadius=r(R),
      seat=f(seat),passengerSeat=f((-seat[0],seat[1],seat[2])),headlights=lamps('headlight',True),taillights=lamps('taillight',False),tris=int(tris),bytes=int(size))
    if steer: d['steeringWheel']=dict(pos=f(steer[:3]),radius=steer[3])
    if extra:
        d['cockpit']=f(extra['cockpit']); d['paintable']=bool(extra['tint']); v=extra['piv']; d['parts']=dict(door_FL=dict(pivot=f(v['door_FL']),axis='y',open=-1.1),bonnet=dict(pivot=f(v['bonnet']),axis='x',open=-.85),bumper_F=dict(pivot=f(v['bumper_F'])),bumper_R=dict(pivot=f(v['bumper_R'])))
    p=ASSETS+'/vehicles.json'; J=json.load(open(p)) if os.path.exists(p) else {}
    J[name]=d; J=dict(sorted(J.items())); open(p+'.tmp','w').write(json.dumps(J,indent=1)); os.replace(p+'.tmp',p); print(name,json.dumps(d))
