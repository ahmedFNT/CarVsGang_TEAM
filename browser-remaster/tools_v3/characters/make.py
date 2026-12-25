import sys,io,pickle,struct,json,base64
from bodyfit import *
def push(k,v):
    x0,x1=PAN[k][v];im=cv2.imread(f'/tmp/ref/{k}4.png')[:,x0*4:x1*4,::-1].copy();m=s_mask[k][:,x0*4:x1*4].copy()
    e=ndi.binary_erosion(m,iterations=8);sh=int((D[k]['shoe']['F'][0][2]+4)*4)
    if k=='c':e[sh:]=True
    ix=ndi.distance_transform_edt(~e,return_distances=False,return_indices=True);return im[ix[0],ix[1]].astype(np.float32),x0
s_mask={}
def bodytex(B,S=2048):
    k=B.k;b=B.b;T=b['T'];Q=B.Q;N=normals(Q,T);s_mask[k]=B.m;orig=np.asarray(B.g.img(0).convert('RGB').resize((S,S))).astype(np.float32);d=B.d
    zb,A,I=raster(b['uv']*S-.5,np.zeros(len(Q)),np.c_[B.P,N,B.wa,B.wl,B.wf,B.wh,B.side],T,S,S,.02);cov=I>=0;p=A[cov];P=p[:,:3];n=p[:,3:6]/(np.linalg.norm(p[:,3:6],axis=1,keepdims=True)+1e-9);wa,wl,wf,wh=p[:,6:10].T;sd=np.where(p[:,10]>0,1,-1);uu=(np.nonzero(cov)[1]+.5)/S;vv=(np.nonzero(cov)[0]+.5)/S;wf=np.where((np.abs(uu-.5)>.2)&(vv<.468),0,wf);tot=np.zeros(len(P))+1e-9;col=np.zeros((len(P),3));limb=np.clip(wa+wl*(P[:,1]<.75)+wf,0,1)
    B.inset=True;CF=np.zeros(len(P));LY=[];WS=[];VS=[]
    for v in'FBRL':
        im,x0=push(k,v);X,Y=B.uv(v,P,wa,wl,wf,sd);ax,sg,_,dz,ds=VIEWS[v];nv=n[:,dz]*ds;w=np.clip((nv-.25)/.55,0,1)**2+.01*np.clip(nv+.05,0,1)
        if v in'RL':
            a_,b_=d['armS'][v];mg=5+np.where(Y>d['wrist']-12,13,0);under=(Y<d['tip']+6)&(X>np.interp(Y,a_[:,1],a_[:,0])-mg)&(X<np.interp(Y,b_[:,1],b_[:,0])+mg);w=w*np.where(under,np.clip(wa*2-.8,0,1),1);tor=(wa<.5)&(P[:,1]>.80);w=np.where(tor,np.clip((nv-.72)/.25,0,1)*np.where(under,0,1)*smooth((d['arm']-P[:,1])/.05)+.0005,w);w*=np.where((wa>=.5)&(P[:,1]>1.36),np.clip((nv-.3)/.4,0,1)*3,1)
        else: w*=1.0
        w*=np.where(wf>.5,(1.0 if v in'RL' else .8 if v=='F' else .8),1)
        c_=samp(im,(X-x0+.5)*4-.5,(Y+.5)*4-.5);
        if v in'FB' and k=='a':w+=.7*(wa<.4)*(P[:,1]>1.1)*(np.abs(P[:,0])<.15)*(smooth((P[:,2]-.04)/.03) if v=='F' else smooth((-.07-P[:,2])/.03))
        CF+=np.clip(w-.012,0,1);tot+=w;col+=w[:,None]*c_;LY.append(c_);WS.append(w);VS.append(np.clip(np.clip((nv-.05)/.3,0,1)*np.clip(w*200,0,1),0,1))
    full=lambda a:(lambda o:(o.__setitem__(cov,a),o)[1])(np.zeros((S,S)+a.shape[1:],np.float32));mb=multiband([full(a) for a in LY],[full(a/tot) for a in WS],[full(a) for a in VS],cov,16,34)[cov]
    okv=np.clip(sum(w_*v_ for w_,v_ in zip(WS,VS))/tot*3,0,1)[:,None]*(1-smooth((wf-.3)/.4))[:,None];col=col/tot[:,None]*(1-okv)+mb*okv
    u,v_=np.nonzero(cov)[1]/S,np.nonzero(cov)[0]/S;torso=(wa<.4)&(wl<.4)&(wf<.2);skinc=(col[:,0]-col[:,2]>26)&(col[:,0]>70);cfd=np.clip(CF/.10,0,1)*(wf<.3)+(wf>=.3)
    if k=='a':
        bad=torso&(P[:,1]>1.25)&(col[:,0]-col[:,2]>16);col[bad]=(222,221,222)
    if k=='b':
        tee=((u>.32)&(u<.68)&(v_<.9))|((v_>.42)&(v_<.575)&((u<.32)|(u>.68)));lum_=col.mean(1);col[tee&((skinc&~((np.abs(P[:,0])<.09)&(P[:,1]<1.42)))|((lum_>60)&((np.abs(P[:,0])>.125)|(P[:,2]<0))))]=(29,31,34)
    if k!='a':
        zc=-.005;inn=torso&(P[:,1]>1.46)&(n[:,0]*P[:,0]+n[:,2]*(P[:,2]-zc)<0)&(np.hypot(P[:,0],P[:,2]-zc)<.12);col[inn]=(29,31,34) if k=='b' else (112,72,52)
    ct=np.zeros((S,S,3),np.float32);ct[cov]=col;cm=np.zeros((S,S),np.float32);cm[cov]=cfd;cm=cv2.GaussianBlur(cv2.erode(cm,np.ones((5,5))),(0,0),3);col=diffuse(ct,cm,cov)[cov]
    if k=='a':
        shirt=((u>.27)&(u<.375)&(v_>.11)&(v_<.64))|((u>.625)&(u<.735)&(v_>.11)&(v_<.64))|((u>.43)&(u<.57)&(v_>.42)&(v_<.59))|((u>.34)&(u<.66)&(v_>.84));hi=~shirt&(P[:,1]>1.36)&(wh<.1);q=(1-np.clip(cm[cov]*1.6,0,1))[:,None]*hi[:,None];gm=np.median(col[torso&~shirt&(P[:,1]>1.1)&(P[:,1]<1.4)],0);nz=1+.03*np.random.default_rng(2).normal(size=(len(P),1));col=col*(1-q)+gm*nz*q
        ol=orig[cov].mean(1);oc=np.ptp(orig[cov],1);F_=(wh<.05)&(wf<.35)
        isl=((u<.29)|(u>.71));vee=smooth((.115-np.abs(u-.5))/.02)*smooth((v_-.41)/.012)*smooth((.70-v_)/.03)*smooth((-.004+.09*np.clip((.69-v_)/.2,0,1)-np.abs(u-.5))/.012+.5)
        square=(np.abs(u-.581)<.017)&(np.abs(v_-.543)<.016);cuff=isl&(v_>.785)&(v_<.86)&((col.mean(1)>132)|(np.ptp(col,1)>24));white=(ol>165)&(oc<40)&~((u>.52)&(u<.6)&(v_>.52)&(v_<.58));black=(v_>.84)&(ol<50)|((v_>.69)&(ol<30))
        suit=F_&~white&~black&~cuff&~square&((vee<.5)|((np.abs(P[:,0])>.095)&(P[:,1]>1.40)))&(oc<45);lum=col.mean(1);gm=np.array([97.,97.5,100.]);gl=gm.mean()
        fl=np.zeros((S,S),np.float32);fl[cov]=np.clip(lum,25,170)*suit;m2=np.zeros((S,S),np.float32);m2[cov]=suit
        def nb(a,s_):return cv2.resize(cv2.GaussianBlur(cv2.resize(a,(S//2,S//2),interpolation=cv2.INTER_AREA),(0,0),s_/2),(S,S))
        lo_=(nb(fl,11)/(nb(m2,11)+1e-3))[cov];wide=(nb(fl,70)/(nb(m2,70)+1e-3))[cov];nl=gl*np.clip(np.clip(lum,25,170)/np.maximum(lo_,20),.55,1.3)*np.clip(wide/gl,.85,1.12)
        col=np.where(suit[:,None],gm*(nl/gl)[:,None],col)
        good=(col.mean(1)>195)&(np.ptp(col,1)<16);wm=np.zeros((S,S),np.float32);wm[cov]=white&~good;wm=cv2.GaussianBlur(cv2.dilate(wm,np.ones((5,5))),(0,0),2)[cov][:,None]*white[:,None];sh=np.clip(ol/245,.8,1)[:,None]*np.array([224.,224,226]);col=col*(1-wm)+sh*wm
        tie=(v_>.84)&(u>.35)&(u<.62)&(ol<60);col[tie]=np.clip(col[tie].mean(1,keepdims=True),18,60)*np.array([.98,.98,1.02])
        bad=(vee>=.5)&(np.ptp(col,1)>10);col[bad]=col[bad].mean(1)[:,None]*np.where(col[bad].mean(1)>140,1.08,1)[:,None]
    if k=='c':   # the armhole on his left is hidden in the photographs by the arm: mirror the clean side
        from scipy.spatial import cKDTree
        src=np.where((P[:,0]<0)&(P[:,1]>1.08))[0][::3];dst=np.where((P[:,0]>-.0)&(P[:,1]>1.12)&(wh<.05))[0];sc=np.r_[1,1,1,.006,.006,.006];F6=np.c_[P,n]*sc;F6=np.c_[F6,(wa>.5)*.12]
        t_=cKDTree(F6[src]);q6=F6[dst].copy();q6[:,0]*=-1;q6[:,3]*=-1;dd_,ii=t_.query(q6,k=10,workers=-1);w3=1/(dd_+1.2e-3)**2;w3/=w3.sum(1,keepdims=True);mc=(col[src][ii]*w3[...,None]).sum(1);fd=(smooth((P[dst,0]-.045)/.03)*smooth((P[dst,1]-1.12)/.08))[:,None];col[dst]=col[dst]*(1-fd)+mc*fd
    if k=='c':
        sk=(col[:,0]-col[:,2]>22)&(col.mean(1)<170)&(wh<.05)&(P[:,1]>1.05);top=smooth((n[:,1]-.45)/.3)*smooth((P[:,1]-1.42)/.03)*sk;ms=np.zeros((S,S),np.float32);ms[cov]=sk;im_=np.zeros((S,S,3),np.float32);im_[cov]=col*sk[:,None];ax_=np.abs(P[:,0]);tz=smooth((n[:,1]-.80)/.1)*smooth((P[:,1]-1.475)/.02);strap=smooth((ax_-.084)/.004+.5)*smooth((.134-ax_)/.004+.5);q=(cv2.GaussianBlur(im_,(0,0),18)/(cv2.GaussianBlur(ms,(0,0),18)[...,None]+1e-3))[cov];top=np.maximum(top,tz);top=np.maximum(top,smooth((ax_-.136)/.008)*(P[:,1]>1.44)*(col.mean(1)>120)*smooth((n[:,1]-.72)/.12));col=col*(1-top[:,None])+q*top[:,None];w_=(tz*strap)[:,None];col=col*(1-w_)+np.array([214.,214,214])*w_
    # hands keep the library's finger detail, in the photographed skin tone
    h=wh>.5;src=orig[cov];hd=np.median(src[h],0);f=B.c['feet'];y1,y2=d['wrist']+8,d['tip']-12;im=cv2.imread(f'/tmp/ref/{k}4.png')[...,::-1];a,_=d['armS']['R'][0],0;cx=int((a[-1,0]+d['armS']['R'][1][-1,0])/2);pa=im[int(y1*4):int(y2*4),(cx-12)*4:(cx+8)*4].reshape(-1,3);tone=np.median(pa,0);print(k,'hand',hd,tone);g=(src/hd)**.9*tone;t=smooth((wh-.35)/.5)
    if k=='a':
        yc=(f-d['wrist'])/B.c['S'];t=np.maximum(t*0,(wh>.05)*1.)*((src[:,0]-src[:,2])>18)
    col=col*(1-t[:,None])+g*t[:,None]
    out=orig.copy();out[cov]=col.clip(0,255);o=ndi.distance_transform_edt(~cov,return_distances=False,return_indices=True);dd=ndi.distance_transform_edt(~cov);pad=~cov&(dd<20);out[pad]=out[o[0][pad],o[1][pad]];out[~cov&~pad]=np.median(col,0)
    B.tex=out;B.cov=cov;B.A=B.A;return out
def bindback(B):
    M=np.linalg.inv(B.A);return np.einsum('nij,nj->ni',M[:,:3,:3],B.Q)+M[:,:3,3]
def tube(pts,r,seg=8,flat=1.):
    pts=np.array(pts,float);t=np.gradient(pts,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9;up=np.tile([0,1.,0],(len(pts),1));up[np.abs(t[:,1])>.9]=[0,0,1.]
    u=np.cross(t,up);u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9;v=np.cross(u,t);a=np.arange(seg)/seg*2*np.pi;r=np.broadcast_to(r,(len(pts),));N=u[:,None]*np.cos(a)[None,:,None]+v[:,None]*np.sin(a)[None,:,None];off=u[:,None]*np.cos(a)[None,:,None]*flat+v[:,None]*np.sin(a)[None,:,None];P=pts[:,None]+off*r[:,None,None];T=[]
    for i in range(len(pts)-1):
        for k in range(seg):A,B_,C,E=i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+k,(i+1)*seg+(k+1)%seg;T+=[(A,B_,C),(B_,E,C)]
    return P.reshape(-1,3),N.reshape(-1,3),np.array(T)
def cat(ms):
    o=0;P=[];N=[];T=[]
    for p,n,t in ms:P.append(p);N.append(n);T.append(t+o);o+=len(p)
    return np.concatenate(P),np.concatenate(N),np.concatenate(T)
def spl(p,n=24):
    p=np.array(p,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];from scipy.interpolate import PchipInterpolator as PC;return PC(s,p)(np.linspace(0,s[-1],n))
def glasses(f,c):
    XCa=173;m=lambda q:(np.array([((XCa-80+(a+.5)/4-.5)-c['cx']['F'])/c['S'] for a,_ in q]),np.array([(c['feet']-(30+(b+.5)/4-.5))/c['S'] for _,b in q]))
    Q=f['Q'];top=[[(206,243),(214,241),(226,239),(240,236),(262,234),(285,235),(300,239),(309,250)],[(446,243),(436,241),(426,238),(410,235),(385,233),(365,234),(351,239),(341,250)]];low=[[(226,242),(230,262),(235,283),(247,297),(266,302),(287,300),(301,290),(308,272),(309,250)],[(424,241),(421,262),(416,283),(405,298),(385,304),(364,302),(350,292),(343,272),(341,250)]]
    kx=1.9;ys=m([(0,232),(0,305)])[1];r=(Q[:,1]<ys[0])&(Q[:,1]>ys[1])&(np.abs(Q[:,0])<.058)&(np.abs(Q[:,0])>.013);zc=(Q[r,2]+kx*Q[r,0]**2).max()+.0015;z=lambda x:zc-kx*x**2;print('glasses z',zc,Q[:,2].max())
    blk=[];met=[];lens=[]
    def pt(q,n):x,y=m(q);p=spl(np.c_[x,y],n);return np.c_[p,z(p[:,0])]
    for i in(0,1):
        t=pt(top[i],26);l=pt(low[i],34);blk.append(tube(t,np.interp(np.linspace(0,1,26),[0,.15,.75,1],[.0021,.0021,.0016,.0008]),8,.7));met.append(tube(l,.00065,6))
        o=t[2:];ring=np.r_[o,l[::-1]];ce=ring.mean(0)+[0,0,.001];lens.append((np.r_[[ce],ring],np.tile([0,0,1.],(len(ring)+1,1)),np.array([(0,j+1,(j+1)%len(ring)+1) for j in range(len(ring))])))
        s=np.sign(t[0,0]);ye=t[0,1];zear=.018;P=[t[0]]
        for zz in np.linspace(t[0,2]-.006,zear,12):
            yy=ye+(zz-t[0,2])*-.01;kk=(np.abs(Q[:,1]-yy)<.008)&(np.abs(Q[:,2]-zz)<.012)&(Q[:,0]*s>.03);hw=np.abs(Q[kk,0]).max() if kk.any() else .07;P.append([s*max(min(hw,.082)+.0012,0),yy,zz])
        P=np.array(P);P[1:,0]=s*ndi.maximum_filter1d(np.abs(P[1:,0]),1);P[1:,0]=ndi.gaussian_filter1d(P[1:,0],1.5,mode='nearest');P[1:,0]=np.where(np.abs(P[1:,0])<abs(t[0,0]),s*abs(t[0,0]),P[1:,0]);P=np.r_[P,[[P[-1,0]*.985,ye-.012,zear-.014],[P[-1,0]*.97,ye-.026,zear-.022]]]
        blk.append(tube(spl(P,30),.0013,6,.7))
    b=pt([(309,252),(316,250),(324,249),(333,250),(341,252)],10);b[:,2]=z(.012)+.001;met.append(tube(b,.0010,6));return cat(blk),cat(met),cat(lens)
def webp(a,q=88,size=None):
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)) if isinstance(a,np.ndarray) else a
    if size:im=im.resize((size,size),Image.LANCZOS)
    o=io.BytesIO();im.save(o,'WEBP',quality=q,method=5);return o.getvalue()
class Out:
    def __init__(s,g):s.g=g;s.j=json.loads(json.dumps(g.j));s.v=[g.vb(i)[0] for i in range(len(s.j['bufferViews']))]
    def setacc(s,i,a):
        ac=s.j['accessors'][i];bv=ac['bufferView'];st=s.j['bufferViews'][bv].get('byteStride');raw=np.ascontiguousarray(a);b=raw.reshape(len(raw),-1).view('u1').reshape(len(raw),-1)
        if st and st!=b.shape[1]:b=np.c_[b,np.zeros((len(b),st-b.shape[1]),'u1')]
        s.v[bv]=b.tobytes()
        if 'min' in ac:ac['min']=a.min(0).tolist();ac['max']=a.max(0).tolist()
    def add(s,a,typ,norm=False,mm=False,target=None):
        raw=np.ascontiguousarray(a);n=len(raw);b=raw.reshape(n,-1).view('u1').reshape(n,-1);v=dict(buffer=0)
        if target:v['target']=target
        if target==34962 and b.shape[1]%4:p=4-b.shape[1]%4;b=np.c_[b,np.zeros((n,p),'u1')];v['byteStride']=b.shape[1]
        s.v.append(b.tobytes());s.j['bufferViews'].append(v);ct={'float32':5126,'uint16':5123,'uint8':5121,'int8':5120}[str(raw.dtype)];ac=dict(bufferView=len(s.v)-1,componentType=ct,count=n,type=typ)
        if norm:ac['normalized']=True
        if mm:ac['min']=a.min(0).tolist();ac['max']=a.max(0).tolist()
        s.j['accessors'].append(ac);return len(s.j['accessors'])-1
    def solid(s,m,joint,mat):
        P,N,T=m;n=len(P);J=np.zeros((n,4),'u1');J[:,0]=joint;W=np.zeros((n,4),'u1');W[:,0]=255
        return dict(attributes=dict(POSITION=s.add(P.astype('f4'),'VEC3',mm=True,target=34962),NORMAL=s.add(np.round(N*127).astype('i1'),'VEC3',norm=True,target=34962),TEXCOORD_0=s.add(np.full((n,2),.5,'f4'),'VEC2',target=34962),JOINTS_0=s.add(J,'VEC4',target=34962),WEIGHTS_0=s.add(W,'VEC4',norm=True,target=34962)),indices=s.add(T.ravel().astype('u2'),'SCALAR',target=34963),material=mat)
    def image(s,i,b):s.v[s.j['images'][i]['bufferView']]=b
    def save(s,path):
        used=set()   # drop buffer views nothing refers to
        A=s.j['accessors'];ref=set()
        for m in s.j['meshes']:
            for p in m['primitives']:
                ref|=set(p['attributes'].values())|{p['indices']}
                for t in p.get('targets',[]):ref|=set(t.values())
        for k in s.j['skins']:ref.add(k['inverseBindMatrices'])
        amap={};NA=[]
        for i in sorted(ref):amap[i]=len(NA);NA.append(A[i])
        for m in s.j['meshes']:
            for p in m['primitives']:
                p['attributes']={k:amap[v] for k,v in p['attributes'].items()};p['indices']=amap[p['indices']]
                for t in p.get('targets',[]):
                    for k in t:t[k]=amap[t[k]]
        for k in s.j['skins']:k['inverseBindMatrices']=amap[k['inverseBindMatrices']]
        s.j['accessors']=NA;vr=[]
        def rv(i):
            if i not in vr:vr.append(i)
            return vr.index(i)
        for a in NA:
            if 'bufferView' in a:a['bufferView']=rv(a['bufferView'])
            if 'sparse' in a:
                for q in('indices','values'):a['sparse'][q]['bufferView']=rv(a['sparse'][q]['bufferView'])
        for im in s.j['images']:im['bufferView']=rv(im['bufferView'])
        B=bytearray();BV=[]
        for i in vr:
            while len(B)%4:B.append(0)
            v=dict(s.j['bufferViews'][i]);v['byteOffset']=len(B);v['byteLength']=len(s.v[i]);BV.append(v);B+=s.v[i]
        while len(B)%4:B.append(0)
        s.j['bufferViews']=BV;s.j['buffers']=[dict(byteLength=len(B))];J=json.dumps(s.j,separators=(',',':')).encode();J+=b' '*(-len(J)%4);b=struct.pack('<III',0x46546C67,2,28+len(J)+len(B))+struct.pack('<II',len(J),0x4E4F534A)+J+struct.pack('<II',len(B),0x004E4942)+bytes(B);json.dump(dict(glb=base64.b64encode(b).decode()),open(path,'w'));return len(b)
def newN(old,P0,P1,T):n=old+normals(P1,T)-normals(P0,T);return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
def make(k,name):
    f,ch=pickle.load(open(f'head_{k}.pkl','rb'));B=Body(k);B.reshape();k=='c' and taper(B);bodytex(B);g=B.g;o=Out(g);b=B.b;P1=bindback(B);pb=g.mesh('body')[0]['attributes'];pf=g.mesh('face')[0]['attributes']
    B.P1=P1;post(B,f)
    if k!='a':
        tx=f['tex'].astype(np.float32);h_=tx.shape[0];_,A_,I_=raster(f['uv']*h_-.5,np.zeros(len(f['Q'])),f['Q'],f['T'],h_,h_,.02);cv_=I_>=0;y_=A_[...,1];w=cv_*smooth((1.625-y_)/.02)*(y_<1.63);ms=(cv_&(y_<1.63)&(np.hypot(A_[...,0],A_[...,2])<.2)).astype(np.float32);q=cv2.GaussianBlur(tx*ms[...,None],(0,0),22)/(cv2.GaussianBlur(ms,(0,0),22)[...,None]+1e-3);w=w*smooth((.075-A_[...,2]+(1.60-y_)*2)/.03);nz=1+.02*np.random.default_rng(1).normal(size=(h_,h_,1));f['tex']=tx*(1-w[...,None])+q*nz*w[...,None]
    if k=='c':Q_=f['Q'];Q_[:,0]*=1+.08*smooth((1.605-Q_[:,1])/.05)
    o.setacc(pb['POSITION'],B.P1.astype('f4'));NB=newN(b['N'],b['P'],B.P1,b['T'])
    if k=='c':
        from scipy.spatial import cKDTree
        for a_ in(0,2):
            hh=np.r_[B.hem[a_],B.hem[a_+1]];d_,ii=cKDTree(B.Q[hh]).query(B.Q[hh],k=24);w_=np.exp(-(d_/.018)**2);m_=(NB[hh][ii]*w_[...,None]).sum(1);NB[hh]=m_/np.linalg.norm(m_,axis=1,keepdims=True)
    o.setacc(pb['NORMAL'],np.round(NB*127).astype('i1'));o.setacc(pf['POSITION'],f['Q'].astype('f4'));o.setacc(pf['NORMAL'],np.round(newN(f['N'],f['P'],f['Q'],f['T'])*127).astype('i1'))
    o.image(0,webp(B.tex,88));o.image(3,webp(f['tex'],90))
    M=o.j['materials'];M[0]['normalTexture']['scale']={'a':.6,'b':.7,'c':.35}[k];M[1]['normalTexture']['scale']=.35
    if k in'ab':
        rm=np.asarray(g.img(1).convert('RGB').resize((1024,1024))).astype(np.float32);U,V=np.meshgrid(np.arange(1024)/1024,np.arange(1024)/1024);w=((U>.40)&(U<.60)&(V>.40)&(V<.70)) if k=='a' else (((U>.24)&(U<.42)|(U>.58)&(U<.76))&(V>.69));w=cv2.GaussianBlur(w.astype(np.float32),(0,0),4)[...,None];o.image(1,webp(rm*(1-w)+np.array([255,205 if k=='a' else 178,0])*w,84))
    if k=='a':
        nm=np.asarray(g.img(2).convert('RGB')).astype(np.float32);S_=nm.shape[0];w=np.zeros((S_,S_),np.float32);w[int(.42*S_):int(.70*S_),int(.40*S_):int(.60*S_)]=1;w=cv2.GaussianBlur(w,(0,0),8)[...,None];o.image(2,webp(nm*(1-w)+np.array([128,128,255])*w,86))
    if k=='c':
        M[0]['doubleSided']=True;nm=np.asarray(g.img(2).convert('RGB')).astype(np.float32);S_=nm.shape[0];U,V=np.meshgrid(np.arange(S_)/S_,np.arange(S_)/S_);w=cv2.GaussianBlur((((np.abs(U-.5)>.17)&(V>.46)&(V<.63))|((np.abs(U-.5)<.1)&(V>.36)&(V<.52))).astype(np.float32),(0,0),6)[...,None];o.image(2,webp(nm*(1-w)+np.array([128,128,255])*w,86))
        t=B.tex;skin=(t[...,0]-t[...,2]>28)&(t[...,0]<210)&(t[...,0]>50);r=np.where(skin,.5,.88);r=ndi.gaussian_filter(r,2);o.image(1,webp(np.dstack([np.full_like(r,255),r*255,r*0]),82,1024))
    Hd=[i for i,j in enumerate(g.j['skins'][0]['joints']) if g.j['nodes'][j]['name']=='Head'][0]
    if k=='a':
        blk,met,lens=glasses(f,ch);gm=next(m for m in o.j['meshes'] if m['name']=='glasses');M[2]['pbrMetallicRoughness']=dict(baseColorFactor=[.012,.011,.011,1],metallicFactor=0,roughnessFactor=.32);M[3]['pbrMetallicRoughness']=dict(baseColorFactor=[.9,.95,.96,.07],metallicFactor=0,roughnessFactor=.05);M.append(dict(name='glasses_rim',pbrMetallicRoughness=dict(baseColorFactor=[.10,.085,.075,1],metallicFactor=.7,roughnessFactor=.35)))
        gm['primitives']=[o.solid(blk,Hd,2),o.solid(met,Hd,4),o.solid(lens,Hd,3)]
    if k=='b':  # the watch follows the reshaped wrist
        from scipy.spatial import cKDTree;t=cKDTree(b['P'])
        for i in(0,1):
            e=prim(g,'extras',i);_,ix=t.query(e['P'],k=12);mv=(B.P1-b['P'])[ix].mean(1).mean(0);o.setacc(g.mesh('extras')[i]['attributes']['POSITION'],(e['P']+mv).astype('f4'))
    if k=='c':
        i=next(i for i,m in enumerate(o.j['meshes']) if m['name']=='extras');n=next(h for h,q in enumerate(o.j['nodes']) if q.get('mesh')==i);root=o.j['nodes'][0];root['name']='boss'
        for q in o.j['nodes']:
            if n in q.get('children',[]):q['children'].remove(n)
        del o.j['nodes'][n]['mesh'];o.j['nodes'][n].pop('skin',None);o.j['meshes'].pop(i);[q.__setitem__('mesh',q['mesh']-1) for q in o.j['nodes'] if q.get('mesh',-1)>i]
    print(k,name,'bytes',o.save(f'{OUT}/{name}.json'));Image.fromarray(B.tex.clip(0,255).astype(np.uint8)).save(f'body_{k}.png')
def taper(B):
    """villain: the tee's sleeve and hem edges close onto the arm and the jeans, since he wears a tucked tank"""
    P,uv,s=B.Q,B.b['uv'],B;u,v=uv.T;y=B.P[:,1]
    for sg in(1,-1):
        side=B.side==sg;sl=np.where(side&(y>1.1)&(v>.42)&(v<.578)&((u<.32)|(u>.68)))[0];ar=np.where(side&(y>.95)&(B.wa>.6)&(v>.58)&((u<.32)|(u>.68)))[0]
        lo,hi=P[ar][P[ar,1]<1.12].mean(0),P[ar][P[ar,1]>P[ar,1].max()-.04].mean(0);ax=(hi-lo)/np.linalg.norm(hi-lo);e1=np.cross(ax,[0,0,1.]);e1/=np.linalg.norm(e1);e2=np.cross(ax,e1)
        def cyl(i):q=P[i]-hi;s_=q@ax;a,b=q@e1,q@e2;return s_,np.hypot(a,b),np.arctan2(a,b)
        ss,rs,ts=cyl(sl);sa,ra,ta=cyl(ar);h=np.percentile(ss,2);ad=lambda a,b:np.abs((a-b+np.pi)%(2*np.pi)-np.pi);th=np.linspace(-np.pi,np.pi,49)
        ring=lambda s_,r,t,lo_,hi_:np.array([np.median(r[(s_>lo_)&(s_<hi_)&(ad(t,q)<.45)]) if ((s_>lo_)&(s_<hi_)&(ad(t,q)<.45)).any() else np.nan for q in th])
        fill=lambda a:np.interp(th,th[~np.isnan(a)],a[~np.isnan(a)]);S_=fill(ring(ss,rs,ts,h-.01,h+.03));A_=fill(ring(sa,ra,ta,h-.05,h+.012));M_=.45*S_+.55*A_;print('join',sg,h,S_.mean(),A_.mean(),len(sl),len(ar),sa.max())
        B.hem=getattr(B,'hem',[])+[sl[np.abs(ss-h)<.05],ar[np.abs(sa-h)<.05]]
        for i,s_,r,t,own,wd,ex in((sl,ss,rs,ts,S_,.10,.0002),(ar,sa,ra,ta,A_,.09,-.0002)):
            d_=np.interp(t,th,M_-own)+ex;f=1-smooth(np.abs(s_-h)/wd)
            if own is A_:f=np.where(s_>h,1,f);d_=d_-np.where(s_>h+.004,.004,0)
            nr=r+d_*f;q=P[i]-hi;P[i]=hi+s_[:,None]*ax+(q-s_[:,None]*ax)*(nr/np.maximum(r,1e-4))[:,None]
    te=(u>.32)&(u<.68)&(v<.9)&(B.wa<.3)&(y>.8);h=y[te].min();lg=((u<.32)|(u>.68))&(v<.46)&(B.wa<.3)&(y>h-.06)&(y<h);R=te&(y<h+.02);k=[]
    for a in(0,2):k.append(np.clip((P[lg][:,a].max()-P[lg][:,a].min()+.002)/(P[R][:,a].max()-P[R][:,a].min()),.85,1))
    t=1-smooth((y[te]-h)/.12);print('hem',h,k)
    for a,q in zip((0,2),k):c=(P[R][:,a].max()+P[R][:,a].min())/2;P[np.where(te)[0],a]=c+(P[te][:,a]-c)*(1+(q-1)*t)
def post(B,f):
    if B.k=='a':   # the neck stays inside the shirt collar
        Q=f['Q'];t=smooth((1.528-Q[:,1])/.03)*.13;Q[:,0]*=1-t;Q[:,2]=Q[:,2]*(1-t)-.014*smooth((1.505-Q[:,1])/.02);return
    Q=f['Q'];P=B.P1.copy();lo=Q[:,1].min()+.02;sel=(P[:,1]>1.44)&(np.abs(P[:,0])<.16);nk=Q[(Q[:,1]<1.60)&(Q[:,2]<.12)];zc=np.median(nk[:,2]);an=lambda q:np.arctan2(q[:,0],q[:,2]-zc);an_,rn=an(nk),np.hypot(nk[:,0],nk[:,2]-zc)
    i=np.where(sel)[0];r=np.hypot(P[i,0],P[i,2]-zc);th=an(P[i]);R=np.array([np.percentile(rn[(np.abs((an_-t+np.pi)%(2*np.pi)-np.pi)<.3)&(np.abs(nk[:,1]-max(y,lo+.02))<.03)],85) if ((np.abs((an_-t+np.pi)%(2*np.pi)-np.pi)<.3)&(np.abs(nk[:,1]-max(y,lo+.02))<.03)).any() else np.nan for t,y in zip(th,P[i,1])])
    G=.05 if B.k=='b' else .09;g=r-R;ok=(g<G)&(g>-.02)&~np.isnan(g);gn=np.where(g>0,np.maximum(g*np.clip(g/G,0,1)**.8,.0025),.0025);w=smooth((P[i,1]-1.45)/.04);k=np.where(ok,1+(gn-g)/np.maximum(r,.01)*w,1);P[i,0]*=k;P[i,2]=zc+(P[i,2]-zc)*k;B.P1=P
OUT='/tmp/w/out'
if __name__=='__main__':
    import os;os.makedirs(OUT,exist_ok=True);NM=dict(a='nader',b='karim',c='boss')
    for k in sys.argv[1]:make(k,NM[k])
