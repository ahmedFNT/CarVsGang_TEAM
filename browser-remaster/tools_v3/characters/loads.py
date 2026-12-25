import cv2,numpy as np
from scipy import ndimage as ndi
UI='/home/user/game/browser-remaster/assets/ui/';OUT='/home/user/carvsgang_team/browser-remaster/assets/ui/'
def toon(k):
    a=cv2.imread(f'/tmp/w/cut_{k}.png',-1);m=(a[...,3]>128).astype(np.uint8);c=a[...,:3].copy();c[m==0]=0
    for _ in range(3):c=cv2.bilateralFilter(c,9,38,7)
    h=cv2.cvtColor(c,cv2.COLOR_BGR2HSV).astype(np.float32);v=h[...,2]/255;n=9;q=v*n;f=np.floor(q);t=np.clip((q-f-.5)*5+.5,0,1);v2=(f+t)/n;h[...,2]=np.clip((.35*v+.65*v2)**1.08*1.04,0,1)*255;h[...,1]=np.clip(h[...,1]*1.22,0,255);o=cv2.cvtColor(h.astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32)
    g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype(np.float32);d=cv2.GaussianBlur(g,(0,0),1.6)-cv2.GaussianBlur(g,(0,0),3.4);e=np.clip((-d-2.6)/4,0,1)*.8;o*=(1-e[...,None])
    r=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)));al=cv2.GaussianBlur(r.astype(np.float32),(0,0),1.1);inn=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))).astype(np.float32),(0,0),1)[...,None];o=o*inn+np.array([12,10,10.])*(1-inn)
    ys=np.where(m.any(1))[0][0];xs=np.where(m[ys:ys+260].any(0))[0];return o,al,ys,(xs[0]+xs[-1])/2
def put(bg,f,s,x,y,floor=None):
    o,al,ys,cx=f;M=np.float32([[s,0,x-cx*s],[0,s,y-ys*s]]);H,W=bg.shape[:2];O=cv2.warpAffine(o.astype(np.float32),M,(W,H),flags=cv2.INTER_AREA);A=cv2.warpAffine(al,M,(W,H),flags=cv2.INTER_AREA)[...,None]
    if floor:A[floor:]*=.22;A[floor-6:floor]=0
    return bg*(1-A)+O*A
N,K=toon('nader'),toon('karim');L=lambda i:cv2.imread(UI+f'load{i}.webp').astype(np.float32);r=[]
cfg=dict(a=(.87,815,36),b=(.93,850,30),c=(.70,447,170),d=(.79,797,116))
def clean(a):   # the old figure's shoulder showed on the right: rebuild that half of the panel from its left half
    q=lambda *p:np.float32(p);M=cv2.getPerspectiveTransform(q((500,119),(808,97),(817,520),(519,520)),q((1121,75),(808,97),(817,520),(1105,520)))
    w=cv2.warpPerspective(a.astype(np.uint8),M,(1600,900),flags=cv2.INTER_CUBIC);m=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32([(810,97),(1120,75),(1104,520),(817,520)])],1);b=a.copy();b[m>0]=w[m>0]
    m[:]=0;cv2.fillPoly(m,[np.int32([(1129,385),(1140,395),(1165,450),(1185,520),(1124,520)])],1);return cv2.inpaint(b.astype(np.uint8),m,5,cv2.INPAINT_TELEA).astype(np.float32)
i1=put(L(1),N,*cfg['a']);i2=put(clean(L(2)),K,*cfg['b']);i4=put(put(L(4),N,*cfg['c'],floor=802),K,*cfg['d'],floor=802)
for i,a in((1,i1),(2,i2),(4,i4)):
    a=a.clip(0,255).astype(np.uint8);r.append(a);cv2.imwrite(OUT+f'load{i}.webp',a,[cv2.IMWRITE_WEBP_QUALITY,88])
cv2.imwrite('/tmp/w/loads.png',cv2.resize(np.vstack(r),(1000,1688),interpolation=cv2.INTER_AREA))
