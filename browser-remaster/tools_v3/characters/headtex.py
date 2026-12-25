from headfit import *
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
LE=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246];RE_=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
def headcrop(k,i): # SR head view, returns rgb float and px mapping
    return cv2.imread(f'sr/h_{k}{i}_x4.png')[...,::-1].copy()
GL={0:[([(197,250),(226,246)],24),([(430,244),(452,250)],24),([(312,254),(322,251),(340,254)],9),([(231,252),(233,270),(240,292),(262,302),(290,301),(304,290),(310,268)],9),([(341,266),(343,285),(352,300),(385,305),(408,299),(418,280),(421,252)],9),([(309,255),(303,275)],8)],
    1:[([(266,250),(350,246),(445,242)],13)],2:[([(195,242),(280,244),(362,250)],13),([(394,277),(407,287)],16)]}
class _M(dict):
    def __missing__(s,k):s[k]=mask(k);return s[k]
MSK=_M()
def photos(k):
    out={}
    for i,v in enumerate('FRLB'):
        im=headcrop(k,i);oy={'a':30,'b':35,'c':60}[k];ox=XC[k][i]-80
        if v=='F':
            L=np.load(f'sr/h_{k}0_x4_lm.npy')[:,:2];m=np.zeros(im.shape[:2],np.uint8)
            if k=='a':
                for p,w in GL[0]:cv2.polylines(m,[np.array(p,np.int32)],False,255,w)
                im=cv2.inpaint(im,m,5,cv2.INPAINT_TELEA);m[:]=0
            for e in(LE,RE_):
                p=L[e];c=p.mean(0);cv2.fillPoly(m,[np.round(c+(p-c)*np.array([.97,.9])).astype(np.int32)],255)
            im=cv2.inpaint(im,m,4,cv2.INPAINT_TELEA)
        ok=np.ones(im.shape[:2],np.float32)
        if k=='a' and v in'RL':
            for p,w in GL[i]:cv2.polylines(m0:=np.zeros(im.shape[:2],np.uint8),[np.array(p,np.int32)],False,255,w);im=cv2.inpaint(im,m0,4,cv2.INPAINT_TELEA)
            (ok.__setitem__((slice(222,315),slice(418,640)),0) if v=='R' else ok.__setitem__((slice(222,315),slice(0,222)),0));ok=cv2.GaussianBlur(ok,(0,0),6)
        if k=='a' and v=='F':  # browline of the frame becomes brow colour; the 3-D frame sits in front of it
            m0=np.zeros(im.shape[:2],np.uint8)
            for p in([(228,238),(262,233),(300,239),(309,250)],[(343,250),(352,238),(385,232),(424,237)]):cv2.polylines(m0,[np.array(p,np.int32)],False,255,9)
            w=cv2.GaussianBlur(m0.astype(np.float32)/255,(0,0),2)[...,None]*.6;im=(im*(1-w)+np.array([84,60,46])*w).astype(np.uint8)
        # push foreground colour outward so silhouette texels never pick up the backdrop
        F=MSK[k][oy*4:oy*4+680,ox*4:ox*4+640];er=ndi.binary_erosion(F,iterations=7);ix=ndi.distance_transform_edt(~er,return_distances=False,return_indices=True);im=im[ix[0],ix[1]]
        out[v]=(im.astype(np.float32),ox,oy,ok)
    return out
def comps(f):
    T=f['T'];n=len(f['P']);pid=np.unique(np.round(f['P']*2e4).astype(np.int64),axis=0,return_inverse=True)[1].ravel();e=np.r_[T[:,[0,1]],T[:,[1,2]]];m=pid.max()+1
    return connected_components(coo_matrix((np.ones(len(e)),(pid[e[:,0]],pid[e[:,1]])),shape=(m,m)),directed=False)[1][pid]
def headtex(k,S=1536):
    g,f,c,fg=fit(k);Q,T=f['Q'],f['T'];N=normals(Q,T);C=comps(f);big=np.argmax(np.bincount(C));orig=np.asarray(g.img(3).convert('RGB').resize((S,S))).astype(np.float32)
    skin=C==big;Ts=T[skin[T[:,0]]]
    zb,A,I=raster(f['uv']*S-.5,np.zeros(len(Q)),np.c_[Q,N],T[skin[T[:,0]]],S,S,.02)
    cov=I>=0;p=A[cov];P,Nn=p[:,:3],p[:,3:];Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9;ph=photos(k);tot=np.zeros(len(P));col=np.zeros((len(P),3));W={};V_={}
    ear=np.clip((np.abs(P[:,0])-.066)/.006,0,1)*(P[:,2]<.045)*(P[:,1]>f['ly'][152]+.02)*(P[:,1]<f['ly'][168]+.03)
    for v in'FRLB':
        x,y,z=proj(P,v);nv=proj(np.c_[Nn[:,0],Nn[:,1],Nn[:,2]],v)[2];R=1800;cy=c['h']-.2;zz,_,_=raster(np.c_[proj(Q,v)[0]*R+400,(cy-Q[:,1])*R+400],proj(Q,v)[2],Q[:,:1],T,800,800);zz=ndi.maximum_filter(np.where(zz<-1e8,-9,zz),3)
        vis=np.clip(1-(ndi.map_coordinates(zz,[(cy-y)*R+400,x*R+400],order=1,mode='nearest')-z-.004)/.004,0,1)
        im,ox,oy,ok=ph[v];px=(c['cx'][v]+x*c['S']-ox+.5)*4-.5;py=(c['feet']-y*c['S']-oy+.5)*4-.5
        lo={'F':.3,'B':.5,'R':.4,'L':.4}[v];face=(v in'RL')*np.clip((P[:,2]-.055)/.03,0,1)*(P[:,1]>f['ly'][152]-.01);w=(np.clip((nv-lo-.2*face)/.45,0,1)**2+.004*np.clip(nv-.05,0,1))*vis*ndi.map_coordinates(ok,[py,px],order=1,mode='nearest')
        if v=='F': w*=4*(1-.97*ear)
        if v=='B': w*=.7*(1-.9*ear)
        smp=samp(im,px,py);w[(py>676)|(py<0)]=0
        if k!='b': w*=1-((smp.max(1)-smp.min(1)<26)&(P[:,1]<f['ly'][152]+(.012 if k=='a' else -.03))&~((v=='F')&(P[:,1]>f['ly'][152]-.02)))
        else: w*=1-((smp.max(1)<85)&(P[:,1]<f['ly'][152]-(.045 if v=='F' else .02))&(np.abs(P[:,0])<1))
        W[v]=w;V_[v]=(np.clip((nv-.12)/.3,0,1)*vis*(w>0),smp);tot+=w;col+=w[:,None]*samp(im,px,py)
    out=orig.copy();conf=np.zeros((S,S),np.float32);cc=np.zeros((S,S,3),np.float32);conf[cov]=np.minimum(tot*200,1);
    full=lambda a:(lambda o:(o.__setitem__(cov,a),o)[1])(np.zeros((S,S)+a.shape[1:],np.float32))
    cc=multiband([full(V_[v][1]) for v in'FRLB'],[full(W[v]/np.maximum(tot,1e-6)) for v in'FRLB'],[full(V_[v][0]) for v in'FRLB'],cov,S/90,S/40)
    neck=np.zeros((S,S),bool);neck[cov]=P[:,1]<f['ly'][152]-.035-(.0)  # below the collar: flat skin
    good=conf>.12;ix=ndi.distance_transform_edt(~good,return_distances=False,return_indices=True);fill=cv2.GaussianBlur(cc[ix[0],ix[1]],(0,0),22)
    # keep mouth interior and lids' inner rim from the library head
    red=(orig[...,0]>orig[...,1]*1.9)&(np.arange(S)[:,None]>.6*S);res=np.where(good[...,None],cc,fill)
    if k!='a':
        cf=np.ones((S,S),np.float32);cf[int(.585*S):int(.69*S),int(.30*S):int(.405*S)]=0;res=diffuse(res.astype(np.float32),cv2.GaussianBlur(cf,(0,0),4)*(cf>0),cov)
    out[cov]=res[cov]
    u_=np.arange(S)[None]/S;v_=np.arange(S)[:,None]/S;hid=cov&(((u_<.16)&(v_>.62))|((u_<.36)&(v_>.80)));out[hid]=orig[hid]
    o=ndi.distance_transform_edt(~cov,return_distances=False,return_indices=True);d=ndi.distance_transform_edt(~cov);other=np.zeros((S,S),bool);_,_,I2=raster(f['uv']*S-.5,np.zeros(len(Q)),Q[:,:1],T[~skin[T[:,0]]],S,S,.02);pad=(d<14)&~cov&(I2<0);out[pad]=out[o[0][pad],o[1][pad]]
    dbg=np.zeros((S,S,3),np.float32);dbg[cov]=np.stack([W['F'],W['R']+W['L'],W['B']],1)/np.maximum(tot,1e-6)[:,None]*255;f['dbg']=dbg
    f['tex']=out.clip(0,255);f['cov']=cov;return g,f,c
def show(f,c,S=1500,W=460,H=520):
    return np.hstack([render([(f['Q'],f['T'],f['uv'],f['tex'])],v,S,0,c['h']-.15,W,H) for v in'FRLB']+[render([(rot(f['Q'],a),f['T'],f['uv'],f['tex'])],'F',S,0,c['h']-.15,W,H) for a in(40,)])
def rot(P,a): a=np.radians(a);return P@np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]])
if __name__=='__main__':
    import pickle;R=[]
    for k in sys.argv[1]:
        g,f,c=headtex(k);R.append(show(f,c));pickle.dump((f,c),open(f'head_{k}.pkl','wb'));Image.fromarray(f['tex'].astype(np.uint8)).save(f'head_{k}.png')
    cv2.imwrite(f'hd_{sys.argv[1]}.png',np.vstack(R)[...,::-1])
