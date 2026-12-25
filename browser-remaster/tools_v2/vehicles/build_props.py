"""Pickups: jerrycan (original mesh, cleaned) and a rebuilt nitrous bottle."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *; from soup import *; from parts import *; from parse3ds import parse
from PIL import Image,ImageDraw
reset()
o=parse(REPO+'/models/fuel/jerrycan.3DS')[1][0]; P=o['v'][o['f']]; s=Soup(P,None,'can',o['uv'][o['f']]).clean()
k=.5/np.ptp(P[:,:,2]); lo,hi=P.reshape(-1,3).min(0),P.reshape(-1,3).max(0); s.P=(s.P-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])*k; s.smooth(42); n=len(s); s=s.curved(.0006) ; print('jerrycan',n,len(s))
if len(s)>1900: s=Soup(s.P[:0]); 
im=Image.open(REPO+'/models/fuel/baseGas.bmp').convert('RGB').resize((512,512),Image.LANCZOS)
M=dict(can=pbr('ffffff',.15,.45,base='can'))
def ship(name,s,M,im):
    ao=bake_ao({name:s},256,64,path=SCR+f'/ao_{name}.png',margin=2); im['ao']=tex.enc(Image.open(ao).convert('L'),q=85)
    print(name,write_glb(ASSETS+f'/{name}.glb',[dict(name=name+'_mesh',mesh=s)],M,im),np.ptp(s.P.reshape(-1,3),axis=0))
ship('jerrycan',s,M,dict(can=tex.enc(im)))
# nitrous bottle
R=.085; prof=[(0,0),(.055,0),(.075,.006),(R,.022),(R,.10),(R,.36)]+[(.022+(R-.022)*math.cos(a),.36+.075*math.sin(a)) for a in np.linspace(.2,math.pi/2,6)]+[(.022,.452)]
def lathe_z(prof,mat,n=28,uv=None,angle=40): 
    G=[[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in prof] for i in range(n+1)]
    return fix_out(quads(G,mat,uv=uv,angle=angle))
s=lathe_z(prof,'bottle')
s+=lathe_z([(R+.0008,.115),(R+.0008,.325)],'label',36,lambda i,j:(i/36*2,j))
s+=lathe_z([(.028,.445),(.030,.45),(.030,.475),(.022,.48),(.022,.515),(.026,.518),(.026,.545),(.0,.548)],'chrome',14)
s+=tube([(0,0,.50),(.062,0,.50)],.011,'chrome',8)+tube([(.055,0,.50),(.075,0,.50)],.015,'brake',6)+tube([(0,0,.50),(-.045,0,.50)],.009,'chrome',8)
s+=lathe_x([(-.010,0),(-.010,.024),(.010,.024),(.010,.0)],'chrome',14).rot('y',0).move(-.055,0,.50)
s+=lathe_z([(.0,.552),(.034,.552),(.040,.560),(.040,.590),(.034,.598),(0,.598)],'knob',10,angle=30)
for z in(.105,.335): s+=lathe_z([(R+.0005,z-.006),(R+.004,z-.004),(R+.004,z+.004),(R+.0005,z+.006)],'trim',28)
im=Image.new('RGB',(512,384),(240,242,244)); d=ImageDraw.Draw(im)
d.rectangle((0,0,512,46),fill=(16,40,92)); d.rectangle((0,338,512,384),fill=(16,40,92))
d.polygon([(0,300),(512,215),(512,338),(0,338)],fill=(238,120,24)); d.polygon([(0,290),(512,205),(512,214),(0,299)],fill=(16,40,92))
d.text((256,128),'NITRO',font=tex.font(136),fill=(16,40,92),anchor='mm'); d.text((256,282),'SAFIR SPEED CO.',font=tex.font(40),fill='white',anchor='mm'); d.text((256,23),'HIGH PRESSURE  •  OXIDISER',font=tex.font(26),fill=(255,205,60),anchor='mm'); d.text((256,361),'KEEP COOL  •  9 KG',font=tex.font(26),fill='white',anchor='mm')
A=materials(); M=dict(bottle=pbr('0b46b8',.55,.3,coat=1.),label=pbr('ffffff',0,.4,base='label'),chrome=A['chrome'],brake=A['brake'],trim=A['trim'],knob=pbr('b3160f',0,.45))
ship('nitro',s.clean(),M,dict(label=tex.enc(im)))
