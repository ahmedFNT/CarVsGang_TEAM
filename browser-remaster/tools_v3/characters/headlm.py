from lib import *;from lm import lm
for n in('nader','karim'):
    g=load(n);f=prim(g,'face');t=np.asarray(g.img(3).convert('RGB')).astype(np.float32);S=2400;cy=f['P'][:,1].max()-.13
    im=render([(f['P'],f['T'],f['uv'],t)],'F',S,0,cy,640,740);cv2.imwrite(f'{n}_front.png',im[...,::-1]);L=lm(f'{n}_front.png');x,y,z=proj(f['P'],'F')
    zb,O,I=raster(np.c_[x*S+320,(cy-y)*S+370],z,f['P'],f['T'],640,740);A=[]
    for q in L: A.append(O[int(round(q[1])),int(round(q[0]))] if I[int(round(q[1])),int(round(q[0]))]>=0 else [np.nan]*3)
    np.save(f'{n}_anch.npy',np.array(A));print(n,np.isnan(np.array(A)).any(1).sum(),np.array(A)[[1,33,263,61,291,152]].round(3).tolist())
    for q in L:cv2.circle(im,(int(q[0]),int(q[1])),1,(0,255,0),-1)
    cv2.imwrite(f'{n}_front_lm.png',im[...,::-1])
