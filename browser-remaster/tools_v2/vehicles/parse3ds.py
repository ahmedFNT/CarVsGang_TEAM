import struct,sys,os,json,numpy as np
def cstr(b,p):
    e=b.index(b'\0',p); return b[p:e].decode('latin1'),e+1
def parse(path):
    b=open(path,'rb').read(); mats={}; objs=[]; kf=dict(nodes=0,anim=0,frames=None,hier=0,names=[]); S={'m':None,'o':None,'mapk':None,'col':None}; bad=[]
    CONT={0x4D4D,0x3D3D,0x4100,0xAFFF,0xB000,0xA010,0xA020,0xA200,0xA210,0xA220,0xA230,0xA204,0xA33A,0xA33C,0xB002,0xA050}
    def walk(p,end,par):
        while p+6<=end:
            i,l=struct.unpack_from('<HI',b,p)
            if l<6 or p+l>end: 
                bad.append((hex(i),p)); 
                if l<6: return
                l=end-p
            q=p+6; e=p+l
            if i==0x4000:
                n,q2=cstr(b,q); S['o']=None
                o=dict(name=n,v=None,f=None,uv=None,fm=[]); S['cur']=o
                walk(q2,e,i)
                if o['v'] is not None: objs.append(o)
            elif i==0x4120:
                n=struct.unpack_from('<H',b,q)[0]
                S['cur']['f']=np.frombuffer(b,'<u2',n*4,q+2).reshape(n,4)[:,:3].astype(int)
                walk(q+2+8*n,e,i)
            elif i==0x4110:
                n=struct.unpack_from('<H',b,q)[0]; S['cur']['v']=np.frombuffer(b,'<f4',n*3,q+2).reshape(n,3).astype(float)
            elif i==0x4140:
                n=struct.unpack_from('<H',b,q)[0]; S['cur']['uv']=np.frombuffer(b,'<f4',n*2,q+2).reshape(n,2).astype(float)
            elif i==0x4130:
                n,q2=cstr(b,q); c=struct.unpack_from('<H',b,q2)[0]
                S['cur']['fm'].append((n,np.frombuffer(b,'<u2',c,q2+2).astype(int)))
            elif i==0xA000:
                n,_=cstr(b,q); S['m']=mats.setdefault(n,dict(diff=(.8,.8,.8),maps={}))
            elif i==0xA300:
                S['m']['maps'][hex(par)]=cstr(b,q)[0]
            elif i in(0x10,0x13) and par==0xA020: S['m']['diff']=struct.unpack_from('<3f',b,q)
            elif i in(0x11,0x12) and par==0xA020: S['m']['diff']=tuple(x/255 for x in b[q:q+3])
            elif i==0xB008: kf['frames']=struct.unpack_from('<2I',b,q)
            elif i==0xB010:
                n,q2=cstr(b,q); kf['nodes']+=1; h=struct.unpack_from('<h',b,q2+4)[0]; kf['hier']+=h!=-1; kf['names'].append(n)
            elif i in(0xB020,0xB021,0xB022):
                if struct.unpack_from('<I',b,q+10)[0]>1: kf['anim']+=1
            elif i in CONT: walk(q,e,i)
            p=e
    walk(0,len(b),0)
    return mats,objs,kf,bad
def find(d,name):
    for f in os.listdir(d):
        if f.lower()==name.lower(): return os.path.join(d,f)
if __name__=='__main__':
    root=sys.argv[1]; out=[]
    for dp,dn,fn in sorted(os.walk(root)):
        if '/.git' in dp: continue
        for f in sorted(fn):
            if not f.lower().endswith('.3ds'): continue
            p=os.path.join(dp,f); mats,objs,kf,bad=parse(p)
            V=np.vstack([o['v'] for o in objs]) if objs else np.zeros((1,3))
            nt=sum(len(o['f']) for o in objs if o['f'] is not None)
            used={n for o in objs for n,_ in o['fm']}
            tex=[]
            for n,m in mats.items():
                for k,t in m['maps'].items(): tex.append(dict(mat=n,slot=k,file=t,exists=bool(find(dp,t)),used=n in used,loader_ok=t.lower().endswith(('.bmp','.tga'))))
            r=dict(file=os.path.relpath(p,root),size=os.path.getsize(p),objs=len(objs),verts=sum(len(o['v']) for o in objs),tris=nt,uv=f"{sum(o['uv'] is not None and len(o['uv'])>0 for o in objs)}/{len(objs)}",bbmin=V.min(0).round(2).tolist(),bbmax=V.max(0).round(2).tolist(),names=[o['name'] for o in objs],mats=list(mats),tex=tex,kf=kf,bad=bad[:3]); out.append(r)
            print('##',r['file'],r['size'],'objs',r['objs'],'v',r['verts'],'t',nt,'uv',r['uv'],'bb',r['bbmin'],r['bbmax'],'size',(V.max(0)-V.min(0)).round(2).tolist())
            print('  names',r['names'][:14],'| mats',r['mats'][:18]); print('  kf nodes',kf['nodes'],'parented',kf['hier'],'multi-key tracks',kf['anim'],'frames',kf['frames'],'bad',bad[:2])
            for t in tex[:16]: print('   tex',t['mat'],t['slot'],repr(t['file']),'OK' if t['exists'] else 'MISSING','' if t['used'] else '(mat unused)','' if t['loader_ok'] else 'UNSUPPORTED-EXT')
    json.dump(out,open(sys.argv[2],'w'),indent=1)
