"""Weapon and pickup props: outside shapes only, invented designs, no brands. Barrel towards -Y here (= +Z in glTF), origin at the grip."""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *; from soup import *; from parts import *
from PIL import Image,ImageDraw
reset(); A=materials()
M=dict(steel=pbr('26282c',.85,.38),steel2=pbr('3c3f45',.9,.30),polymer=pbr('17181a',0,.62),grip=pbr('101112',0,.82),tan=pbr('8b7453',0,.6),wood=pbr('6a3b1a',0,.42),bright=pbr('a8acb2',1,.25),dot=pbr('e8e4d0',0,.5,emit=[.25,.24,.18]),accent=pbr('b5471c',0,.5),bore=pbr('020202',0,.9))
def pr(p,w,mat,bev=.0022): return poly_prism([(-f,z) for f,z in p],'x',-w/2,w/2,mat,bev,35)      # side profile in (forward,up)
def bar(f0,f1,z,r,mat,n=14,x=0): return tube([(x,-f0,z),(x,-f1,z)],r,mat,n,angle=50)
def muzzle(f,z,r,rb): 
    c=circle(0,z,rb,12); return Soup([[(c[0][0],-f-.0006,c[0][1]),(c[i][0],-f-.0006,c[i][1]),(c[i+1][0],-f-.0006,c[i+1][1])] for i in range(1,11)],None,'bore').smooth()
def guard(f0,f1,z0,z1,mat='polymer',r=.0032):
    g=[(f0,z1),(f0,z0+.010),(f0+.010,z0),(f1-.012,z0),(f1,z0+.012),(f1,z1)]; return tube([(0,-f,z) for f,z in g],r,mat,7)+pr([((f0+f1)/2-.002,z1),((f0+f1)/2+.008,z1),((f0+f1)/2+.004,z0+.012),((f0+f1)/2-.001,z0+.012)],.007,'steel2',.001)
def handle(l,back,w=.030,d=.044,mat='grip',top=.0): # raked pistol grip under the origin
    s=pr([(d/2,top+.02),(d/2-.002-back*.35,-l*.45),(d/2+.002-back,-l),(-d/2-back,-l),(-d/2-.006-back*.4,-l*.35),(-d/2-.004,top+.005),(-d/2+.004,top+.02)],w,mat,.006)
    for i in range(4): t=-.022-i*(l-.040)/4; s+=pr([(d/2-.006+back*t/l,t),(d/2-.006+back*t/l,t-.006),(-d/2+.004+back*t/l,t-.006),(-d/2+.004+back*t/l,t)],w+.0022,'polymer',.0008)
    return s
def ribs(f0,f1,n,z0,z1,w,mat,t=.003): 
    s=Soup()
    for i in range(n): f=f0+(f1-f0)*(i+.5)/n; s+=box(0,-f,(z0+z1)/2,w,t,z1-z0,mat)
    return s
def rail(f0,f1,z,mat='steel'): n=int((f1-f0)/.011); return box(0,-(f0+f1)/2,z,.018,f1-f0,.005,mat,.001)+ribs(f0,f1,n,z+.002,z+.007,.021,mat,.0055)
def pistol():
    s=handle(.098,.018,.029,.046); s+=pr([(-.032,.018),(.128,.018),(.132,.026),(.132,.038),(-.034,.038),(-.040,.030)],.026,'polymer')
    s+=pr([(-.040,.038),(.142,.038),(.146,.044),(.146,.060),(.140,.067),(-.034,.067),(-.040,.060)],.027,'steel',.003)
    s+=ribs(-.034,-.006,6,.042,.063,.0285,'steel2',.0022)+ribs(.108,.130,4,.042,.063,.0285,'steel2',.0022); s+=box(.0128,-.052,.057,.003,.040,.012,'bright',.001)
    s+=bar(.140,.150,.053,.0072,'bright')+muzzle(.150,.053,.007,.0048); s+=guard(.022,.080,-.022,.020)
    s+=box(0,-.136,.0695,.004,.008,.006,'steel')+box(0,-.1318,.070,.0022,.0008,.0024,'dot')+box(-.007,.031,.070,.007,.008,.007,'steel')+box(.007,.031,.070,.007,.008,.007,'steel'); s+=box(0,-.103,.014,.018,.040,.010,'polymer',.002)
    return s,(0,-.150,.053),(0,-.055,-.030)
def smg():
    s=handle(.100,.020,.032,.048); s+=pr([(-.110,.020),(.215,.020),(.225,.030),(.225,.066),(.215,.076),(-.100,.076),(-.110,.066)],.040,'polymer',.005); s+=pr([(-.060,.060),(.20,.060),(.20,.082),(-.060,.082)],.030,'steel',.003)
    s+=rail(-.05,.19,.085); s+=bar(.220,.300,.050,.017,'steel')+bar(.296,.330,.050,.0095,'steel2')+muzzle(.330,.050,.0095,.006)
    for i in range(3): a=.236+i*.020; s+=box(0,-a,.050,.0355,.010,.012,'bore')
    s+=pr([(.090,.022),(.126,.022),(.134,-.110),(.100,-.112)],.024,'steel',.003)+pr([(.099,-.108),(.136,-.106),(.137,-.118),(.099,-.120)],.028,'accent',.002); s+=guard(.022,.078,-.022,.022)
    s+=pr([(.150,.022),(.192,.022),(.186,-.055),(.156,-.055)],.028,'grip',.006)
    s+=bar(-.110,-.235,.062,.0055,'steel2',8,.012)+bar(-.110,-.235,.062,.0055,'steel2',8,-.012)+pr([(-.232,.078),(-.250,.078),(-.246,-.030),(-.232,-.020)],.034,'grip',.005)
    s+=box(0,-.165,.100,.030,.012,.016,'steel',.002)+box(0,.030,.100,.026,.012,.016,'steel',.002)+box(.021,-.05,.050,.003,.050,.016,'bright',.001)+bar(.12,.135,.064,.005,'steel2',8,.026)
    return s,(0,-.330,.050),(0,-.171,-.015)
def rifle():
    s=handle(.105,.024,.032,.048); s+=pr([(-.055,.018),(.165,.018),(.170,.028),(.170,.072),(-.050,.072),(-.060,.060)],.036,'steel',.004); s+=pr([(.068,.020),(.132,.020),(.134,-.012),(.070,-.012)],.032,'steel',.003)
    s+=rail(-.04,.44,.078); s+=pr([(.165,.026),(.450,.030),(.455,.038),(.455,.068),(.450,.074),(.165,.074)],.046,'tan',.007)
    for i in range(6): f=.200+i*.040; s+=box(0,-f,.052,.0475,.026,.009,'bore',.002)
    s+=bar(.450,.570,.054,.0085,'steel2')+bar(.570,.622,.054,.0125,'steel')+ribs(.578,.612,3,.054,.0675,.020,'bore',.005)+muzzle(.622,.054,.0125,.006); s+=box(0,-.485,.060,.020,.026,.030,'steel',.003)
    m=[(.074,-.004),(.128,-.004),(.140,-.075),(.158,-.140),(.108,-.152),(.088,-.080)]; s+=pr(m,.025,'polymer',.003)+pr([(.106,-.148),(.160,-.136),(.162,-.146),(.107,-.160)],.029,'grip',.002); s+=guard(.022,.070,-.022,.022)
    s+=bar(-.055,-.165,.052,.0145,'steel2')+pr([(-.110,.070),(-.262,.074),(-.268,.066),(-.268,-.040),(-.250,-.044),(-.180,.012),(-.110,.026)],.036,'tan',.006)+pr([(-.264,.070),(-.276,.068),(-.276,-.040),(-.264,-.042)],.038,'grip',.003)
    s+=bar(.02,.100,.108,.017,'polymer',16)+bar(.018,.022,.108,.019,'steel',16)+bar(.098,.104,.108,.019,'steel',16)+box(0,-.060,.090,.024,.050,.018,'steel',.002)
    f=muzzle(.1045,.108,0,.0155); f.M[:]='accent'; s+=f+box(.0185,-.075,.050,.003,.060,.018,'bright',.001)+bar(-.030,-.052,.066,.006,'steel2',8)
    return s,(0,-.622,.054),(0,-.310,.026)
def shotgun():
    s=pr([(-.065,.012),(.170,.012),(.180,.022),(.180,.060),(.165,.070),(-.040,.070),(-.065,.050)],.040,'steel',.006)
    s+=pr([(-.055,.050),(-.110,.034),(-.150,.012),(-.130,-.020),(-.060,-.016),(-.020,.014)],.034,'wood',.008)+pr([(-.125,.022),(-.350,.030),(-.356,.022),(-.356,-.095),(-.345,-.100),(-.150,-.026),(-.118,-.012)],.040,'wood',.009)+pr([(-.352,.030),(-.368,.028),(-.368,-.098),(-.352,-.100)],.042,'grip',.004)
    s+=bar(.175,.640,.054,.0125,'steel2',16)+bar(.640,.648,.054,.0140,'steel',16)+muzzle(.648,.054,.014,.0095)+bar(.175,.560,.026,.0125,'steel',14)+bar(.560,.572,.026,.0145,'steel2',14)
    s+=box(0,-.500,.040,.034,.018,.052,'steel',.003)+box(0,-.636,.0705,.005,.010,.006,'bright')
    s+=pr([(.250,.010),(.430,.010),(.438,.018),(.438,.036),(.430,.044),(.250,.044),(.242,.036),(.242,.018)],.044,'wood',.008)+ribs(.262,.420,9,.008,.046,.0455,'grip',.004)
    s+=guard(.010,.075,-.028,.014,'steel')+box(.0205,-.080,.046,.003,.066,.020,'bright',.001)
    for i in range(4): s+=bar(.02+i*.0,.075,.028-i*.0,.0,'accent',6) if False else tube([(-.028,-.03-.026*i,.016),(-.028,-.03-.026*i,.062)],.0095,'accent',8)+tube([(-.028,-.03-.026*i,.008),(-.028,-.03-.026*i,.018)],.0100,'bright',8)
    s+=box(-.0215,-.069,.036,.004,.115,.020,'grip',.001)
    return s,(0,-.648,.054),(0,-.340,.018)
P=json.load(open(ASSETS+'/props.json')) if os.path.exists(ASSETS+'/props.json') else {}
g=lambda v:[round(float(v[0]),4),round(float(v[2]),4),round(float(-v[1]),4)]
def ship(name,s,M,im,aosize=256,**k):
    s=s.clean(); ao=bake_ao({name:s},aosize,48,path=SCR+f'/ao_{name}.png',margin=2,ground=False); im={**im,'ao':tex.enc(Image.open(ao).convert('L'),q=85)}
    t=write_glb(ASSETS+f'/{name}.glb',[dict(name=name+'_mesh',mesh=s)],M,im); lo,hi=s.P.reshape(-1,3).min(0),s.P.reshape(-1,3).max(0); P[name]=dict(size=[round(float(q),3) for q in(hi-lo)[[0,2,1]]],tris=t[0],bytes=t[1],**{a:g(v) for a,v in k.items()}); print(name,P[name])
if __name__=='__main__':
    for n,f in(('pistol',pistol),('smg',smg),('rifle',rifle),('shotgun',shotgun)): s,m,h=f(); ship(n,s,M,{},muzzle=m,foregrip=h)
    # ---- CD: jewel case standing on its edge, cover towards +Z
    c=Image.new('RGB',(512,512),(247,178,58)); d=ImageDraw.Draw(c)
    for i in range(24):
        a,b=math.radians(i*15),math.radians(i*15+7.5); d.polygon([(256,300),(256+600*math.cos(a),300+600*math.sin(a)),(256+600*math.cos(b),300+600*math.sin(b))],fill=(240,120,48))
    d.ellipse((126,170,386,430),fill=(196,44,56)); d.rounded_rectangle((206,190,306,340),50,fill=(28,34,52)); 
    for y in range(212,330,16): d.line((212,y,300,y),fill=(120,132,150),width=4)
    d.arc((176,230,336,376),0,180,fill=(28,34,52),width=12); d.rectangle((250,372,262,424),fill=(28,34,52)); d.rounded_rectangle((206,418,306,432),6,fill=(28,34,52))
    for r in(60,92,124): d.arc((110-r,265-r,110+r,265+r),140,220,fill=(252,240,214),width=9); d.arc((402-r,265-r,402+r,265+r),-40,40,fill=(252,240,214),width=9)
    d.rectangle((0,0,512,116),fill=(28,34,52)); d.text((256,60),"ZAKI LIVE '94",font=tex.font(62),fill=(252,240,214),anchor='mm'); d.rectangle((0,452,512,512),fill=(28,34,52)); d.text((256,482),'ONE NIGHT AT SAFIR FM',font=tex.font(30),fill=(247,178,58),anchor='mm')
    b=Image.new('RGB',(512,512),(28,34,52)); d=ImageDraw.Draw(b); d.text((256,50),"ZAKI LIVE '94",font=tex.font(40),fill=(252,240,214),anchor='mm')
    for i,t in enumerate(['Good Evening, Port Safir','The Harbour Song','Traffic Report Blues','Caller on Line Three','Mustard Cardigan','Do Not Touch That Dial','Encore (Very Loud)']): d.text((50,120+i*46),f'{i+1}.  {t}',font=tex.font(25),fill=(230,222,200),anchor='lm')
    d.text((256,474),'SFM 001  -  Safir FM 88.7',font=tex.font(20),fill=(247,178,58),anchor='mm')
    W,H,T=.142,.125,.0104; s=box(.0,0,H/2,W,T,H,'case',.0012); s+=box(-.064,0,H/2,.0115,T+.0006,H-.004,'spine',.001); f=card(0,0,0,.120,.118,'cover').rot('z',180).move(.0045,-T/2-.0004,H/2); k=card(0,0,0,.136,.117,'back').move(0,T/2+.0004,H/2); s+=f+k+box(.0045,-T/2-.0009,H/2,.124,.0006,.121,'lid')
    ship('cd',s,dict(case=pbr('c9d2d8',0,.08,alpha=.35,alphaMode='BLEND'),spine=pbr('15171b',0,.3),lid=pbr('ffffff',0,.03,ao=False,alpha=.10,alphaMode='BLEND'),cover=pbr('ffffff',0,.35,ao=False,base='cover'),back=pbr('ffffff',0,.4,ao=False,base='back')),dict(cover=tex.enc(c),back=tex.enc(b.resize((256,256),Image.LANCZOS))),128)
    # ---- medkit (white cross on green, the ISO first-aid sign)
    c=Image.new('RGB',(256,256),(22,128,78)); d=ImageDraw.Draw(c); d.rectangle((98,40,158,216),fill='white'); d.rectangle((40,98,216,158),fill='white')
    s=box(0,0,.105,.30,.052,.21,'shell',.016,50,3).move(0,.027,0)+box(0,-.027,.105,.30,.052,.21,'shell',.016,50,3)+box(0,0,.105,.296,.006,.206,'seam')
    s+=card(0,-.0535,.105,.13,.13,'sign').rot('z',0) if False else card(0,0,0,.13,.13,'sign').rot('z',180).move(0,-.0536,.105); s+=card(0,.0536,.105,.13,.13,'sign')
    s+=tube([(-.05,0,.205),(-.05,0,.236),(-.036,0,.246),(.036,0,.246),(.05,0,.236),(.05,0,.205)],.008,'seam',8)
    for x in(-.10,.10): s+=box(x,0,.206,.035,.062,.016,'latch',.004)
    ship('medkit',s,dict(shell=pbr('e9ebe8',0,.38),seam=pbr('1b1d1f',0,.6),latch=pbr('b9bdc2',1,.3),sign=pbr('ffffff',0,.4,base='sign')),dict(sign=tex.enc(c)))
    # ---- ammo can
    c=Image.new('RGB',(512,256),(66,74,44)); d=ImageDraw.Draw(c); d.rectangle((0,176,512,206),fill=(214,160,40)); d.text((256,84),'AMMO',font=tex.font(120),fill=(226,214,170),anchor='mm'); d.text((256,228),'MIXED  -  200',font=tex.font(30),fill=(226,214,170),anchor='mm')
    s=box(0,0,.085,.28,.14,.17,'can',.008,40)+box(0,0,.180,.292,.152,.026,'can',.006,40); s+=card(0,0,0,.22,.11,'label').rot('z',180).move(0,-.0706,.090)+card(0,.0706,.090,.22,.11,'label')
    s+=tube([(-.06,0,.19),(-.06,0,.212),(.06,0,.212),(.06,0,.19)],.005,'metal',7)+box(.149,0,.150,.010,.060,.070,'metal',.003)+tube([(.156,-.026,.12),(.160,-.026,.170),(.160,.026,.170),(.156,.026,.12)],.004,'metal',6)
    for sg in(-1,1): s+=box(0,sg*.0705,.018,.25,.004,.006,'can',.001)
    ship('ammo',s,dict(can=pbr('424a2c',.35,.5),metal=pbr('6b6f73',1,.4),label=pbr('ffffff',.2,.5,base='label')),dict(label=tex.enc(c)))
    J=json.dumps(dict(sorted(P.items())),indent=1); open(ASSETS+'/props.json.tmp','w').write(J); os.replace(ASSETS+'/props.json.tmp',ASSETS+'/props.json')
