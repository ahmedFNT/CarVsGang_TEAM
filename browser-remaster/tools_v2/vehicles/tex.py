"""Procedural textures (all original): carbon weave, tyre, plate, flake. Returns encoded bytes."""
import numpy as np, io
from PIL import Image, ImageDraw, ImageFont, ImageFilter
def enc(im,fmt='JPEG',q=88):
    b=io.BytesIO(); im.save(b,fmt,**(dict(quality=q,subsampling=0) if fmt=='JPEG' else dict(optimize=True))); return b.getvalue(),'image/jpeg' if fmt=='JPEG' else 'image/png'
def nrm(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k  # image rows go down, glTF +Y up
    n=np.stack([-dx,dy,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return Image.fromarray(((n*.5+.5)*255).round().astype(np.uint8))
def font(sz,bold=True):
    import glob
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']+sorted(glob.glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True)):
        try: return ImageFont.truetype(p,sz)
        except OSError: pass
    return ImageFont.load_default(sz)
def carbon(cells=8,c=32):
    """2x2 twill; returns base colour, normal, metal-rough"""
    n=cells*c; y,x=np.mgrid[0:n,0:n]; cx,cy=x//c,y//c; warp=((cx+cy)%4)<2
    u=(x%c+.5)/c-.5; v=(y%c+.5)/c-.5; across=np.where(warp,u,v); 
    pos=np.where(warp,((cy+cx)%4+(v+.5))/2,((cx+cy)%4-2+(u+.5))/2)   # along the 2-cell float
    h=np.sqrt(np.clip(1-(across*1.95)**2,0,1))*.6+np.sin(np.clip(pos,0,1)*np.pi)*.4
    fib=np.sin(across*c*2.2)*.03; rng=np.random.default_rng(1); t=rng.normal(0,.012,(cells,cells)).repeat(c,0).repeat(c,1)
    g=np.where(warp,.085,.045)*(.55+.45*h)+fib*.1+t*.4; g=np.clip(g,0,1)**(1/2.2); col=np.stack([g*.98,g,g*1.03],-1)
    mr=np.zeros((n,n,3)); mr[...,1]=.42+.12*(1-h); mr[...,2]=.35
    f=lambda a:Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
    return enc(f(col)),enc(nrm(h,2.2),q=90),enc(f(mr),q=80)
def tyre(w=512,h=512,blocks=5):
    """v: 0 inner bead..1 outer bead. tread in the middle 0.30..0.70. tiles in u."""
    H=np.zeros((h,w)); y,x=np.mgrid[0:h,0:w]; v=1-(y+.5)/h; u=(x+.5)/w
    tr=(v>.30)&(v<.70); t=(v-.30)/.40; H[:]=.5
    H[tr]=1
    for g in(.2,.4,.6,.8): H[tr&(abs(t-g)<.022)]=0
    ph=(u*blocks*2+np.where(t<.5,(t)*2.4,(1-t)*2.4))%1
    H[tr&(ph<.10)&((t<.18)|(t>.82)|((t>.42)&(t<.58)))]=.1; H[tr&(((ph+.5)%1)<.06)&(((t>.22)&(t<.38))|((t>.62)&(t<.78)))]=.2
    for c0 in(.05,.09,.24,.262,.738,.76,.91,.95): H[abs(v-c0)<.004]=.8       # moulded rings
    sh=((v>.265)&(v<.30))|((v>.70)&(v<.735)); H[sh&(((u*blocks*8)%1)<.45)]=.8
    im=Image.fromarray((H*255).astype(np.uint8))
    lay=Image.new('L',(w,h),0); d=ImageDraw.Draw(lay); f=font(38)
    for vv in(.165,.835): 
        d.text((w/2,(1-vv)*h),'MERIDIAN  GT-R4',font=font(30),fill=255,anchor='mm')
    a=np.asarray(lay)/255.*.5; H=np.asarray(im)/255.+a*(~tr); H=np.asarray(Image.fromarray(np.clip(H*170,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9)))/170.
    rng=np.random.default_rng(3); g=.016+.012*H*tr+.012*a*2+rng.normal(0,.002,H.shape); g=np.clip(g,0,1)**(1/2.2); col=np.stack([g*1.02,g,g*.98],-1)
    return enc(Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)),q=82),enc(nrm(H,3.),q=88)
def plate(txt='SAFIR 07',bg=(236,234,224),fg=(24,28,36),band=(20,74,110)):
    im=Image.new('RGB',(512,128),bg); d=ImageDraw.Draw(im); d.rounded_rectangle((5,5,506,122),14,outline=fg,width=4); d.rectangle((9,12,50,115),fill=band)
    d.ellipse((20,24,40,44),outline=(245,205,90),width=4); d.text((30,88),'PS',font=font(22),fill='white',anchor='mm'); d.text((282,66),txt,font=font(82),fill=fg,anchor='mm'); return enc(im,q=90)

def gauges(style='modern'):
    """instrument cluster, 3:1"""
    import math
    W,H=768,256; im=Image.new('RGB',(W,H),(6,7,9)); d=ImageDraw.Draw(im); old=style=='classic'; fg=(240,236,220) if old else (225,235,240); ac=(230,90,40)
    def dial(cx,cy,r,n,val,lab,step=1):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(14,16,19),outline=(150,155,160) if old else (60,120,140),width=3)
        for i in range(n*2+1):
            a=math.radians(135+270*i/(2*n)); q=.80 if i%2==0 else .88; d.line((cx+r*q*math.cos(a),cy+r*q*math.sin(a),cx+r*.95*math.cos(a),cy+r*.95*math.sin(a)),fill=ac if i>2*n-3 else fg,width=3)
            if i%2==0: d.text((cx+r*.64*math.cos(a),cy+r*.64*math.sin(a)),str(i//2*step),font=font(int(r*.17)),fill=fg,anchor='mm')
        a=math.radians(135+270*val); d.line((cx-r*.15*math.cos(a),cy-r*.15*math.sin(a),cx+r*.82*math.cos(a),cy+r*.82*math.sin(a)),fill=ac,width=6); d.ellipse((cx-9,cy-9,cx+9,cy+9),fill=(40,42,46)); d.text((cx,cy+r*.55),lab,font=font(int(r*.15)),fill=(150,160,165),anchor='mm')
    dial(150,128,112,8,.12,'x1000'); dial(618,128,112,12,.0,'km/h',20)
    if old: dial(340,128,60,4,.6,'FUEL'); dial(452,128,48,4,.45,'TEMP')
    else:
        d.rounded_rectangle((292,34,476,222),12,fill=(10,20,26)); d.text((384,96),'0',font=font(84),fill=(235,245,250),anchor='mm'); d.text((384,150),'km/h',font=font(20),fill=(120,150,160),anchor='mm'); d.text((384,192),'P  R  N  D',font=font(22),fill=(90,190,215),anchor='mm')
    return enc(im,q=88)
def nav():
    """centre screen: street map, 16:9"""
    im=Image.new('RGB',(384,216),(16,24,30)); d=ImageDraw.Draw(im); rng=np.random.default_rng(5)
    d.polygon([(0,216),(0,168),(150,182),(384,150),(384,216)],fill=(18,58,84))
    for i in range(9): x=int(rng.integers(0,384)); d.line((x,0,x+int(rng.integers(-60,60)),175),fill=(52,66,74),width=4)
    for i in range(5): y=int(rng.integers(5,150)); d.line((0,y,384,y+int(rng.integers(-24,24))),fill=(52,66,74),width=5)
    d.line([(200,170),(190,110),(262,88),(250,20)],fill=(70,190,230),width=8,joint='curve'); d.polygon([(200,150),(188,178),(200,171),(212,178)],fill=(255,255,255))
    d.rectangle((0,0,384,30),fill=(8,12,15)); d.text((10,15),'SAFIR FM 88.7',font=font(17),fill=(230,235,238),anchor='lm'); d.text((374,15),'18:42',font=font(17),fill=(230,235,238),anchor='rm')
    return enc(im,q=88)
