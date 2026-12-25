from lib import *;import pickle,sys
P_=lambda s:np.array([tuple(map(float,q.split(','))) for q in s.split()])
D={
'a':dict(arm=1.20,crotch=447,cut=dict(F=[P_('105,250 109,280 104,320 98,350 98,410 101,470'),P_('241,250 240,280 248,320 252,360 250,400 249,470')],B=[P_('1132,250 1137,280 1133,320 1130,370 1126,410 1127,470'),P_('1271,250 1270,280 1271,320 1275,370 1282,410 1280,470')]),
  armS=dict(R=[P_('470,180 461,220 464,270 470,310 478,340 483,370 495,400 512,415 515,465'),P_('518,180 520,240 520,300 522,330 530,370 541,408 553,465')],L=[P_('860,200 859,240 861,300 858,330 850,370 841,407 826,465'),P_('918,180 927,220 924,270 915,310 905,340 890,370 880,395 868,416 862,465')]),
  legS=dict(R=P_('556,470 545,500 535,540 525,580 518,620 514,650 512,680 518,705'),L=P_('860,655 866,665 862,690 862,706')),
  shoe=dict(R=(469,564,705,747),L=(804,916,703,745),F=((87,141,697,743),(209,257,695,743)),B=((1238,1285,710,743),(1122,1168,710,743))),wrist=409,tip=462,hem=700,mw=.872,mt=.715,mh=.045),
'b':dict(arm=1.25,crotch=445,cut=dict(F=[P_('106,250 108,262 105,300 100,360 95,420 95,475'),P_('247,250 246,262 250,300 258,360 260,420 258,475')],B=[P_('1131,250 1133,262 1131,300 1122,360 1118,420 1119,470'),P_('1273,250 1271,262 1276,300 1283,360 1283,420 1281,470')]),
  armS=dict(R=[P_('470,180 466,220 467,250 472,300 474,320 484,345 500,380 512,405 515,470'),P_('525,180 523,220 520,250 512,290 509,305 518,330 523,360 536,395 556,470')],L=[P_('862,180 861,220 865,250 866,280 870,300 866,325 857,350 846,390 838,400 818,470'),P_('920,180 926,210 918,245 914,270 907,310 900,335 880,370 865,395 862,405 858,470')]),
  legS=dict(R=P_('556,470 545,510 533,560 523,600 517,630 517,705'),L=P_('866,650 872,663 868,690 870,705')),
  shoe=dict(R=(473,569,703,749),L=(806,917,705,746),F=((91,145,698,747),(214,266,698,746)),B=((1238,1286,710,743),(1118,1165,710,743))),wrist=405,tip=472,hem=700,mw=.895,mt=.73,mh=.018),
'c':dict(arm=1.30,crotch=590,cut=dict(F=[P_('69,300 70,330 68,360 62,420 57,480 55,540 57,600'),P_('234,300 232,330 235,360 242,420 247,480 249,540 248,600')],B=[P_('767,300 768,320 769,360 768,420 767,480 763,540 763,600'),P_('943,300 942,320 940,360 943,420 945,480 951,540 955,600')]),
  armS=dict(R=[P_('362,215 342,250 347,280 350,310 349,340 355,370 359,395 366,430 378,460 395,490 405,515 408,600'),P_('405,215 425,250 418,290 410,310 409,350 404,370 411,395 420,430 429,480 443,520 460,600')],L=[P_('610,220 590,250 598,290 603,310 606,350 608,365 603,395 595,430 585,480 572,520 553,600'),P_('650,215 662,235 668,270 668,310 667,340 660,370 655,400 645,430 635,460 618,500 610,520 606,600')]),
  legS=dict(R=P_('414,860 418,895 424,920 416,945 412,968'),L=P_('600,860 597,890 592,920 597,945 600,968')),
  shoe=dict(R=(343,490,962,1007),L=(526,672,960,1007),F=((49,115,942,1003),(197,263,942,1003)),B=((902,961,965,1003),(754,814,965,1003))),wrist=522,tip=598,hem=952,mw=.895,mt=.73,mh=.018)}
TK={'R':(P_('338,220 330,270 332,300 340,330 352,400 352,440 342,452'),P_('437,230 452,260 463,290 468,310 466,350 468,400 469,452')),'L':(P_('588,230 572,250 560,275 549,305 548,330 550,380 548,452'),P_('664,215 682,245 688,280 686,320 672,370 667,400 667,452'))}
PAN={'a':dict(F=(0,344),R=(344,688),L=(688,1032),B=(1032,1376)),'b':dict(F=(0,344),R=(344,688),L=(688,1032),B=(1032,1376)),'c':dict(F=(0,308),R=(322,500),L=(518,690),B=(708,1008))}
def bmask(k):
    f=f'mask_{k}.npy'
    try:return np.load(f)
    except Exception:pass
    im=cv2.imread(f'/tmp/ref/{k}4.png');h,w=im.shape[:2];b=cv2.GaussianBlur(im,(0,0),1.5).astype(np.float32);out=np.zeros((h,w),bool);ft=CH[k]['feet']
    for v,(x0,x1) in PAN[k].items():
        x0*=4;x1*=4;c=b[:,x0:x1];e=np.r_[0:24] if k!='c' else np.r_[0:8];
        L=np.median(c[:,e],1);R=np.median(c[:,-1-e],1)
        if k=='c': L=R=np.tile(np.median(c[8:120].reshape(-1,3),0),(h,1))
        L=ndi.uniform_filter1d(L,41,axis=0);R=ndi.uniform_filter1d(R,41,axis=0);t=np.linspace(0,1,x1-x0)[None,:,None];bg=L[:,None]*(1-t)+R[:,None]*t
        d=c-bg;l=d.mean(2);ch=np.abs(d-l[...,None]).max(2);m=(np.abs(l)>14)|(ch>7)
        m[int(.8*ft*4):]&=((np.abs(l)>48)|(ch>14)|((l>12)&(k=='c')))[int(.8*ft*4):]
        kz=15 if k=='c' else 9;m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(kz,kz)))
        inv,n=ndi.label(m==0);sz=ndi.sum(m==0,inv,range(1,n+1));m=m.astype(bool)|np.isin(inv,1+np.where(sz<2500)[0])
        m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8));lb,n=ndi.label(m);m=np.isin(lb,1+np.where(ndi.sum(m,lb,range(1,n+1))>9000)[0]);out[:,x0:x1]=m
    if k=='c':
        A=np.zeros((h,w),np.uint8)
        for q in('83,203 112,198 150,250 190,250 206,198 220,203 222,240 230,300 230,452 72,452 72,300 83,240','797,203 930,203 926,240 941,300 938,452 771,452 769,300 790,240'):cv2.fillPoly(A,[np.int32(P_(q)*4)],1)
        for a,b_ in (TK['R'],TK['L']):cv2.fillPoly(A,[np.int32(np.r_[a,b_[::-1]]*4)],1)
        out|=A>0
    for v in'FB':
        a,b_=D[k]['cut'][v];cx=CH[k]['cx'][v]
        for y in range(int((170 if k!='c' else 215)*4),int(CH[k]['feet']*4*.58)):
            Y=y/4;l=np.interp(Y,a[:,1],a[:,0]) if Y>a[0,1] else cx-60;r=np.interp(Y,b_[:,1],b_[:,0]) if Y>b_[0,1] else cx+60;q=np.where(out[y,int(l*4):int(r*4)])[0]
            if len(q):out[y,int(l*4)+q[0]:int(l*4)+q[-1]]=True
    np.save(f,out);return out
ARM=lambda n:('Arm' in n or 'Hand' in n) 
LEG=lambda n:('Leg' in n);FOOT=lambda n:('Foot' in n or 'Toe' in n)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def label_edges(M):  # per-row first/last true column (nan if empty)
    any_=M.any(1);l=np.where(any_,M.argmax(1),np.nan).astype(float);r=np.where(any_,M.shape[1]-1-M[:,::-1].argmax(1),np.nan).astype(float);return l,r
def fillnan(a):
    k=~np.isnan(a);return np.interp(np.arange(len(a)),np.where(k)[0],a[k]) if k.any() else a
class Body:
    inset=False
    def __init__(s,k):
        s.k=k;s.c=c=CH[k];s.d=D[k];g=s.g=load(c['src']);b=s.b=prim(g,'body');Mx,N,W=skinmats(g,clip_pose('idle',.5));s.N=N
        s.A=np.einsum('ni,nijk->njk',b['W'],Mx[b['J']]);s.P=np.einsum('nij,nj->ni',s.A[:,:3,:3],b['P'])+s.A[:,:3,3]
        s.P[:,0]-=.0;w=lambda f:sum(b['W'][:,i]*np.array([f(N[j]) for j in b['J'][:,i]]) for i in range(4))
        s.hc=pickle.load(open(f'head_{k}.pkl','rb'))[1];s.wa=w(ARM);s.wl=w(LEG);s.wf=w(FOOT);s.wh=w(lambda n:'Hand' in n);s.side=np.where(s.P[:,0]>0,1,-1)  # +1 = character's left
        T=b['T'];s.nrm=normals(s.P,T);s.m=bmask(k);s.build()
    def ymap(s,part,y):  # mesh metres -> image px row
        c,d=s.c,s.d;Y=lambda p:(c['feet']-p)/c['S']
        if part=='arm': xp=[d['mt'],d['mw'],d['arm']+.05,2.];fp=[Y(d['tip']),Y(d['wrist']),d['arm']+.05,2.]
        elif part=='leg': xp=[d['mh'],.45,2.];fp=[Y(d['hem']),.47,2.]
        else: xp=[0,2.];fp=[0,2.]
        return c['feet']-np.interp(y,xp,fp)*c['S']
    def build(s):
        """edge tables: mesh rows (mm) and image rows (quarter px) for every part and view"""
        T=s.b['T'];d=s.d;c=s.c;s.E={};R=1000;arm=(s.wa>.5);leg=(s.wl+s.wf>.5);foot=s.wf>.5
        cl=np.where(arm,1,0)*np.where(s.side>0,1,2)
        for v in'FRLB':
            x,y,z=proj(s.P,v);px=np.c_[x*R+600,(2-y)*R]
            def mk(sel):
                t=T[sel[T].sum(1)>=2];zb,_,I=raster(px,z*0,np.zeros((len(px),1)),t,1200,2000,.02);l,r=label_edges(I>=0);return (fillnan(l)-600)/R,(fillnan(r)-600)/R
            low=s.P[:,1]<.80 if v in'FB' else leg
            s.E[v]={'all':mk(np.ones(len(y),bool)),'torso':mk(~arm),'arm1':mk(arm&(s.side>0)),'arm-1':mk(arm&(s.side<0)),'leg1':mk((leg|low)&~arm&(s.side>0)),'leg-1':mk((leg|low)&~arm&(s.side<0))}
            s.E[v]['foot1']=x[foot&(s.side>0)].min(),x[foot&(s.side>0)].max();s.E[v]['foot-1']=x[foot&(s.side<0)].min(),x[foot&(s.side<0)].max()
        H=s.m.shape[0];yy=np.arange(H)/4;s.F={}
        for v in'FB':
            x0,x1=PAN[s.k][v];M=s.m.copy();M[:,:x0*4]=0;M[:,x1*4:]=0;xx=np.arange(M.shape[1])/4;a,b=d['cut'][v]
            l=np.interp(yy,a[:,1],a[:,0]);r=np.interp(yy,b[:,1],b[:,0]);lm=M&(xx[None]<l[:,None])&(yy[:,None]<d['tip']+2);rm=M&(xx[None]>r[:,None])&(yy[:,None]<d['tip']+2);t=M&(xx[None]>=l[:,None])&(xx[None]<=r[:,None]);t[yy>d['tip']+2]=M[yy>d['tip']+2]
            cx=np.full(H,float(c['cx'][v]));y0=int((d['crotch']+14)*4);last=c['cx'][v]
            for q in range(H-1,-1,-1):
                if yy[q]>c['feet']*.93:continue
                if q>y0-52:
                    a0=int((last-22)*4);z0=np.where(~M[q,a0:int((last+22)*4)])[0]
                    if len(z0):last=(a0+(z0[0]+z0[-1])/2)/4
                cx[q]=last
            print(s.k,v,'crotch x',last);L=t&(xx[None]<cx[:,None]);Rr=t&(xx[None]>=cx[:,None]);sg=-1 if v=='F' else 1
            f=lambda m:tuple(fillnan(q)/4 for q in label_edges(m))
            s.F[v]={'all':f(M),'torso':f(t),f'arm{sg}':f(lm),f'arm{-sg}':f(rm),f'leg{sg}':f(L),f'leg{-sg}':f(Rr)}
        for v in'RL':
            x0,x1=PAN[s.k][v];M=s.m.copy();M[:,:x0*4]=0;M[:,x1*4:]=0;l,r=[fillnan(q)/4 for q in label_edges(M)];a,b=d['armS'][v];sg=1 if v=='L' else -1;lg=d['legS'][v];fr=np.interp(yy,lg[:,1],lg[:,0]);on=yy>=lg[0,1]
            cap={('a','R'):(370,475,579),('b','R'):(355,475,585),('b','L'):(395,475,823)}.get((s.k,v))
            if cap:
                w=(yy>cap[0])&(yy<cap[1])
                if v=='R':r=np.where(w,np.minimum(r,cap[2]),r)
                else:l=np.where(w,np.maximum(l,cap[2]),l)
            ll,rr=l.copy(),r.copy()
            if v=='R':rr=np.where(on,np.minimum(fr,rr+40),rr)
            else:ll=np.where(on,fr,ll)
            s.F[v]={'all':(l,r),'torso':(l,r),f'arm{sg}':(np.interp(yy,a[:,1],a[:,0]),np.interp(yy,b[:,1],b[:,0])),f'leg{sg}':(ll,rr)}
        i0,i1=int((d['wrist']-12)*4),int((d['tip']+9)*4)
        for v in s.F:
            for q in s.F[v]:
                if q in('arm1','arm-1','all'):continue
                for h,e in enumerate(s.F[v][q]):
                    if v in'FB' and ((q=='leg1' and (h==0)==(v=='F')) or (q=='leg-1' and (h==1)==(v=='F'))):continue
                    if v in'FB' and s.k=='a' and q=='torso':continue
                    e[i0:i1]=np.linspace(np.median(e[i0-12:i0]),np.median(e[i1:i1+12]),i1-i0)
            for q in s.F[v]:s.F[v][q]=tuple(ndi.gaussian_filter1d(e,5) for e in s.F[v][q])
            for q in s.E[v]:
                if 'foot' not in q:s.E[v][q]=tuple(ndi.gaussian_filter1d(e,8) for e in s.E[v][q])
    def lin(s,v,part,x,y,ypx,part2=None):
        i=(2-y)*1000;j=ypx*4;e,f=s.E[v][part],s.F[v][part2 or part];g=lambda t,q:np.interp(q,np.arange(len(t)),t);a,b,A,B=g(e[0],i),g(e[1],i),g(f[0],j),g(f[1],j);t=(x-a)/np.maximum(b-a,.02);ins=(4.5/np.maximum(B-A,20) if s.inset and v in'FB' else 0);t=np.clip(t,ins,1-ins) if s.inset else t;return A+t*(B-A),(B-A)/np.maximum(b-a,.02)/s.c['S'],(a+b)/2
    def uv(s,v,P,wa,wl,wf,sd):
        """image px (x,y) for points P seen in view v. side views use the limb nearest to that camera"""
        x,y,_=proj(P,v);c,d=s.c,s.d;n=len(P);yt=s.ymap('torso',y);ya=s.ymap('arm',y);yl=s.ymap('leg',y);X=np.zeros(n);Yy=np.zeros(n);W=np.zeros(n)
        sv={'R':-1,'L':1}.get(v)
        up=smooth((y-d['arm']+.02)/.07);cr=(c['feet']-d['crotch'])/c['S'];lo=smooth((cr+.03-y)/.05)
        xt=s.lin(v,'torso',x,y,yt)[0];xall=s.lin(v,'all',x,y,yt)[0]
        if v in'FB': xt=xt*(1-up)+xall*up
        for g in(1,-1):
            k=sd==g;gg=g
            if not k.any():continue
            xa=s.lin(v,f'arm{g}',x[k],y[k],ya[k],f'arm{sv or g}')[0];xl=s.lin(v,f'leg{g}',x[k],y[k],yl[k],f'leg{sv or g}')[0]
            if v in'FB': xa=xa*(1-up[k])+xall[k]*up[k];wl_=lo[k];Al=wa[k]
            else: wl_=smooth((cr-.0-y[k])/.12);Al=smooth((wa[k]-.15)/.35)
            bx=(1-wl_)*xt[k]+wl_*xl;by=(1-wl_)*yt[k]+wl_*yl[k];X[k]=bx*(1-Al)+xa*Al;Yy[k]=by*(1-Al)+ya[k]*Al
            sh=d['shoe'][v];sh=sh if v in'RL' else sh[0 if (g==-1)==(v=='F') else 1]
            if v=='B':sh=d['shoe'][v][0 if g==-1 else 1]
            e=s.E[v][f'foot{g}'];fx=sh[0]+(x[k]-e[0])/(e[1]-e[0])*(sh[1]-sh[0]);top=.095 if s.k!='c' else .10;fy=sh[3]-(y[k]-0)/top*(sh[3]-sh[2]);w=wf[k];X[k]=X[k]*(1-w)+fx*w;Yy[k]=Yy[k]*(1-w)+fy*w
        Yy=np.where((wf<.5)&(wa<.5),np.minimum(Yy,{'F':933,'R':955,'L':955,'B':960}[v] if s.k=='c' else d['hem']-1.5+(6 if v in'RL' else 0)),Yy)
        ny=smooth((y-1.42)/.05)*smooth((.135-np.abs(P[:,0]))/.045)*(1-np.clip(wa*2,0,1));hc=s.hc;X=X*(1-ny)+(hc['cx'][v]+x*c['S'])*ny
        return X,Yy
    def reshape(s):
        """new idle-pose vertex positions: widths and depths taken from the photographs"""
        P=s.P;c,d=s.c,s.d;y=P[:,1];Q=P.copy();n=len(P);cr=(c['feet']-d['crotch'])/c['S'];up=smooth((y-d['arm']+.02)/.07);lo=smooth((cr+.03-y)/.05);dx=np.zeros((n,2));dz=np.zeros((n,2))
        for i,v in enumerate('FB'):
            x=proj(P,v)[0];sgn=1 if v=='F' else -1;yt=s.ymap('torso',y);m=lambda X:sgn*(X-c['cx'][v])/c['S']
            xt,_,_=s.lin(v,'torso',x,y,yt);xall,_,_=s.lin(v,'all',x,y,yt);tx=m(xt)*(1-up)+m(xall)*up
            for g in(1,-1):
                k=s.side==g;xa,sa,ca=s.lin(v,f'arm{g}',x[k],y[k],s.ymap('arm',y[k]));xl,sl,cl=s.lin(v,f'leg{g}',x[k],y[k],s.ymap('leg',y[k]))
                A=sgn*(ca+(x[k]-ca)*np.clip(sa,.7,1.45))*(1-up[k])+m(xall[k])*up[k];L=sgn*(cl+(x[k]-cl)*np.clip(sl,.7,1.3));b=tx[k]*(1-lo[k])+L*lo[k];hand=s.wh[k];t=b*(1-s.wa[k])+A*s.wa[k];dx[k,i]=(t-P[k,0])*(1-hand)
        for i,v in enumerate('RL'):
            x=proj(P,v)[0];sgn=1 if v=='R' else -1;yt=s.ymap('torso',y);xt,st,ct=s.lin(v,'torso',x,y,yt);g=-1 if v=='R' else 1;off=np.interp((2-1.0)*1000,np.arange(2000),(s.E[v]['torso'][0]+s.E[v]['torso'][1])/2)
            T=ct+(x-ct)*np.clip(st,.75,1.3);F=s.F[v]['torso'];j=yt*4;ic=(np.interp(j,np.arange(len(F[0])),F[0])+np.interp(j,np.arange(len(F[1])),F[1]))/2;mid=lambda yy:np.interp((c['feet']-yy*c['S'])*4,np.arange(len(F[0])),(F[0]+F[1])/2)
            ref=(mid(1.05)+mid(1.25))/2;mref=np.interp([950,750],np.arange(2000),(s.E[v]['torso'][0]+s.E[v]['torso'][1])/2).mean();T=T+np.clip(((ic-ref)/c['S']-(ct-mref)),-.03,.03)*smooth((y-cr)/.15)*smooth((1.5-y)/.1)
            for h in(1,-1):
                k=s.side==h;xa,sa,ca=s.lin(v,f'arm{h}',x[k],y[k],s.ymap('arm',y[k]),f'arm{g}');xl,sl,cl=s.lin(v,f'leg{h}',x[k],y[k],s.ymap('leg',y[k]),f'leg{g}')
                A=ca+(x[k]-ca)*(1+(np.clip(sa,.75,1.4)-1)*smooth((1.42-y[k])/.12));L=cl+(x[k]-cl)*np.clip(sl,.72,1.25);w=smooth((cr-y[k])/.12);b=T[k]*(1-w)+L*w;t=b*(1-s.wa[k])+A*s.wa[k];dz[k,i]=(sgn*t-P[k,2])*(1-s.wh[k])
        fade=(1-s.wf)
        Q[:,0]+=dx.mean(1)*fade*np.where(np.abs(P[:,0])<.13,smooth((1.48-y)/.08),1);Q[:,2]+=dz.mean(1)*fade*smooth((1.50-y)/.08);s.Q=s.relax(Q);return s.Q
    def relax(s,Q,it=14):
        T=s.b['T'];pid=np.unique(np.round(s.b['P']*2e4).astype(np.int64),axis=0,return_inverse=True)[1].ravel();m=pid.max()+1;from scipy.sparse import coo_matrix,diags
        e=np.unique(np.sort(np.r_[pid[T[:,[0,1]]],pid[T[:,[1,2]]],pid[T[:,[2,0]]]],1),axis=0);G=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(m,m)).tocsr();G=diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G;cn=np.bincount(pid);d=np.stack([np.bincount(pid,(Q-s.P)[:,k])/cn for k in range(3)],1)
        for _ in range(it):d=.4*d+.6*(G@d)
        return s.P+d[pid]
if __name__=='__main__':
    o=[]
    for k in sys.argv[1] if len(sys.argv)>1 else'abc':
        B=Body(k);Q=B.reshape();t=np.asarray(B.g.img(0).convert('RGB')).astype(np.float32);row=[];im=cv2.imread(f'/tmp/ref/{k}4.png');c=CH[k];z=c['S']*4/1000
        for v in'FRLB':
            r=render([(Q,B.b['T'],B.b['uv'],t)],v,400,0,.93,330,760)[...,::-1];M=np.float32([[c['S']*4/400,0,c['cx'][v]*4-165*c['S']*4/400],[0,c['S']*4/400,(c['feet']-.93*c['S'])*4-380*c['S']*4/400]]);p=cv2.warpAffine(im,M,(330,760),flags=cv2.INTER_AREA|cv2.WARP_INVERSE_MAP);s_=(r!=207).any(2).astype(np.uint8);cn,_=cv2.findContours(s_,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);cv2.drawContours(p,cn,-1,(0,255,0),1);row.append(p)
        o.append(np.hstack(row))
    cv2.imwrite('chk.png',np.hstack(o))
