import sys;from lib import *;from scipy.interpolate import RBFInterpolator as RBF
XC=dict(a=(173,532,860,1204),b=(178,545,853,1203),c=(151,412,602,860));TP=dict(a=35,b=40,c=65)
# ear: top lobe back tragus, in heads.png coords (panel-local)
E={'a':dict(R=[(200,197),(222,283),(168,228),(232,238)],L=[(292,198),(266,284),(313,225),(254,240)]),
   'b':dict(R=[(190,170),(213,255),(160,195),(222,212)],L=[(295,172),(272,257),(320,200),(264,212)]),
   'c':dict(R=[(200,212),(215,315),(160,245),(226,258)],L=[(305,212),(285,315),(338,250),(270,262)])}
ME={'nader':[(1.661,.0106),(1.599,.021),(1.6435,-.013),(1.633,.026)],'karim':[(1.742,.0128),(1.6776,.023),(1.718,-.007),(1.711,.028)]}
def mask(k):
    im=cv2.imread(f'/tmp/ref/{ {"a":"Main_charcater_1","b":"main_character_2","c":"main_character_3"}[k]}.png');im=cv2.resize(im,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC);f=im.astype(np.int16);h,w=f.shape[:2]
    pan={'a':[0,344,688,1032,1376],'b':[0,344,688,1032,1376],'c':[0,312,508,704,1008]}[k];fg=np.zeros((h,w),np.uint8);b=cv2.GaussianBlur(im,(0,0),1.5).astype(np.float32);H=int(h*.6)
    for x0,x1 in zip(pan,pan[1:]):
        x0*=4;x1*=4;bg=np.median(np.concatenate([b[8:80,x0+16:x1-16].reshape(-1,3)]),0);d=b[:H,x0:x1]-bg;lumd=np.abs(d.mean(2));chr_=np.abs(d-d.mean(2,keepdims=True)).max(2);m=((lumd>14)|(chr_>7)).astype(np.uint8)
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8));m=ndi.binary_fill_holes(m);m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7),np.uint8));l,n=ndi.label(m)
        fg[:H,x0:x1]=np.isin(l,1+np.where(ndi.sum(m,l,range(1,n+1))>6000)[0])
    return fg>0
def fit(k,dbg=False):
    c=CH[k];g=load(c['src']);f=prim(g,'face');P=f['P'];S=c['S'];y_im=lambda py:(c['feet']-py)/S
    fg=mask(k);anch=np.load(f"{c['src']}_anch.npy");L=np.load(f'sr/h_{k}0_x4_lm.npy');ox=XC[k][0]-80;oy={'a':30,'b':35,'c':60}[k]
    lx=(ox+(L[:,0]+.5)/4-.5-c['cx']['F'])/S;ly=y_im(oy+(L[:,1]+.5)/4-.5);ok=~np.isnan(anch).any(1);
    # face centre: use landmarks midline as x=0
    mid=np.mean([lx[1],lx[152],lx[168],(lx[33]+lx[263])/2]);c['cx']['F']+=mid*S;lx=lx-mid
    # side anchors
    q=lambda v,i,X,Y:((XC[k][i]-70+X/3.5-c['cx'][v])/S*(1 if v=='R' else -1),y_im(TP[k]+Y/3.5))
    side={v:np.array([q(v,i,*p) for p in E[k][v]]) for v,i in(('R',1),('L',2))}   # (z,y)
    def edge(v,y):  # (left,right) metres in screen x of the mask at height y
        py=int(round((c['feet']-y*S+.5)*4-.5));w=int(.17*S*4);x0=int((c['cx'][v]+.5)*4);r=np.where(fg[py,x0-w:x0+w])[0]
        return ((r[0]+x0-w+.5)/4-.5-c['cx'][v])/S,((r[-1]+x0-w+.5)/4-.5-c['cx'][v])/S
    mear=np.array(ME[c['src']]);ys=np.arange(ly[152]+.004,c['h']-.016,.006)
    prof={}
    for v in'RL':
        e=ndi.median_filter(np.array([edge(v,y) for y in ys]),(5,1));fr=e[:,1] if v=='R' else -e[:,0];bk=e[:,0] if v=='R' else -e[:,1]
        # z origin: ear + nose tip agree with the mesh after y shift
        nose=fr[(ys>ly[1]-.02)&(ys<ly[1]+.02)].max();off=np.mean([side[v][:,0].mean()-mear[:,1].mean(),nose-anch[1,2]]);side[v][:,0]-=off;prof[v]=(fr-off,bk-off);c['cx'][v]+=off*S*(1 if v=='R' else -1)
    fr=(prof['R'][0]+prof['L'][0])/2;bk=(prof['R'][1]+prof['L'][1])/2;sd=(side['R']+side['L'])/2
    if dbg:print(k,'dy eye',ly[33]-anch[33,1],'chin',ly[152]-anch[152,1],'ear dz,dy',(sd[:,0]-mear[:,1]).round(3),(sd[:,1]-mear[:,0]).round(3),'nose',(side['R'][:,0]-side['L'][:,0]).round(3))
    earv=[];xm=np.abs(P[:,0])
    for y,z in mear:
        for s in(1,-1):
            kk=np.where(P[:,0]*s>.055)[0];earv.append(kk[np.argmin((P[kk,1]-y)**2+(P[kk,2]-z)**2-.3*(P[kk,0]*s)*.01)])
    se=np.repeat(sd,2,0);se_y,se_z=se[:,1],se[:,0]
    # pass 1
    sub=np.where(ok)[0];A=anch[sub];bot=P[:,1].min();nb=P[P[:,1]<bot+.02][::6]
    low=ly[152]-anch[152,1]
    def rb(A,D,sm=1e-5,ker='linear'):
        u,i=np.unique(A.round(4),axis=0,return_index=True);return RBF(A[i],D[i],kernel=ker,smoothing=sm,degree=1 if ker!='linear' else 0)
    top=P[np.argmax(P[:,1])];ev=P[earv]
    dx=rb(np.r_[A,nb],np.r_[lx[sub]-A[:,0],nb[:,0]*0],1e-3);dy=rb(np.r_[A,ev,nb,top[None]],np.r_[ly[sub]-A[:,1],se_y-ev[:,1],nb[:,1]*0+low*.5,[c['h']-top[1]]],1e-3)
    Q=P.copy();Q[:,0]+=dx(P);Q[:,1]+=dy(P)
    # pass 2: depth from profile and ears, silhouettes in x
    skull=np.ones(len(P),bool);AA=[];DD=[]
    N=normals(Q,f['T'])
    for i,y in enumerate(ys):
        r=np.where((np.abs(Q[:,1]-y)<.005)&(np.abs(Q[:,0])<.02))[0]
        if len(r)<2: continue
        a=r[np.argmax(Q[r,2])];b=r[np.argmin(Q[r,2])];d=np.clip(fr[i]-Q[a,2],-.03,.03);AA.append(Q[a]);DD.append(d)
        wide=y>ly[168]+.012
        for xo,fa in(((.02,1.),(.04,.9),(.058,.6)) if wide else ((.014,.85),(.03,.5)) if y<ly[2] else ()):
            for sg in(1,-1):
                j=np.where((np.abs(Q[:,1]-y)<.006)&(np.abs(Q[:,0]-sg*xo)<.007)&(Q[:,2]>.02))[0]
                if len(j):j=j[np.argmax(Q[j,2])];AA.append(Q[j]);DD.append(d*fa)
        if y>ly[152]: AA.append(Q[b]);DD.append(np.clip(bk[i]-Q[b,2],-.03,.03))
        if y>ly[13]-.01: # mid-lateral skull/cheek points follow a damped version
            pass
    ev=Q[earv];AA=np.array(AA+list(ev)+list(Q[P[:,1]<bot+.02][::6]));DD=np.array(DD+list(se_z-ev[:,2])+[0]*len(Q[P[:,1]<bot+.02][::6]))
    # eyes/cheeks: move with the average of brow & nose-bridge change so sockets stay behind the bridge
    br=np.argmin(np.abs(ys-ly[168]));dzb=fr[br]-Q[np.argmin(((Q-[0,ly[168],.12])**2).sum(1)),2]
    eyes=np.array([np.r_[lx[i],ly[i],anch[i,2]] for i in(33,263,133,362,159,386,145,374)]);AA=np.r_[AA,eyes];DD=np.r_[DD,[np.clip(dzb,-.012,.012)*.8]*8]
    dzf=rb(AA,DD,6e-3)(Q)
    from scipy.sparse import coo_matrix,diags
    pid=np.unique(np.round(P*2e4).astype(np.int64),axis=0,return_inverse=True)[1].ravel();m_=pid.max()+1;T=f['T'];e=np.unique(np.sort(np.r_[pid[T[:,[0,1]]],pid[T[:,[1,2]]],pid[T[:,[2,0]]]],1),axis=0);G=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(m_,m_)).tocsr();G=diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G
    v_=np.bincount(pid,dzf)/np.bincount(pid)
    for _ in range(10):v_=.5*v_+.5*(G@v_)
    Q[:,2]+=v_[pid]
    # x silhouettes (front view), above the jaw, ears and hair included
    for it in range(2):
        XA=[];XD=[]
        for y in np.arange(ly[152]-.004,c['h']-.016,.005):
            l,r=edge('F',y)
            for s,e in((1,r),(-1,-l)):
                kk=np.where((np.abs(Q[:,1]-y)<.004)&(Q[:,0]*s>0))[0]
                if len(kk): j=kk[np.argmax(Q[kk,0]*s)];XA.append(Q[j]);XD.append(np.clip(e-Q[j,0]*s,-.02,.02)*s)
        keep=np.array([[lx[i],ly[i]] for i in sub]);cur=np.array([Q[np.argmin(((P-anch[i])**2).sum(1))] for i in sub[::3]])
        nb=Q[P[:,1]<bot+.02][::6];Q[:,0]+=rb(np.r_[np.array(XA),cur,nb],np.r_[XD,np.zeros(len(cur)),np.zeros(len(nb))],2e-3)(Q)
    f['Q']=Q;f['ly']=ly;f['lx']=lx;return g,f,c,fg
if __name__=='__main__':
    R=[]
    for k in'abc':
        g,f,c,fg=fit(k,True);im4=cv2.imread(f'sr/h_{k}0_x4.png')
        t=np.asarray(g.img(3).convert('RGB')).astype(np.float32);S=c['S']*3.6;row=[]
        full=cv2.imread('/tmp/ref/'+{"a":"Main_charcater_1","b":"main_character_2","c":"main_character_3"}[k]+'.png')
        for v in'FRLB':
            r=render([(f['Q'],f['T'],f['uv'],t)],v,S,0,c['h']-.15,480,620)[...,::-1];x,y=m2px(k,v,0,c['h']-.15,1);crop=cv2.getRectSubPix(full,(133,172),(float(x),float(y)));crop=cv2.resize(crop,(480,620),interpolation=cv2.INTER_CUBIC);e=cv2.Canny(r,60,160)
            o=crop.copy();s=(r!=207).any(2).astype(np.uint8);cn,_=cv2.findContours(s,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);cv2.drawContours(o,cn,-1,(0,255,0),1);row+=[o if v!='F' else (crop//2+r//2)]
        R.append(np.hstack(row))
    cv2.imwrite('chk.png',np.vstack(R))
