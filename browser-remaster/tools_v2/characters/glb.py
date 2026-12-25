"""Tiny GLB writer: skinned mesh, morph targets, WebP textures, animation clips. numpy only."""
import json, os, struct, io, numpy as np
from PIL import Image
CT = {np.dtype('f4'):5126, np.dtype('u2'):5123, np.dtype('u1'):5121, np.dtype('u4'):5125, np.dtype('i2'):5122, np.dtype('i1'):5120}
TY = {1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}
class GLB:
    def __init__(s):
        s.bin = bytearray(); s.j = dict(asset={'version':'2.0','generator':'CarVsGang character pipeline'}, scene=0, scenes=[{'nodes':[]}],
            nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}], skins=[], animations=[], extensionsUsed=[])
    def view(s, b, **kw):
        while len(s.bin) % 4: s.bin.append(0)
        s.j['bufferViews'].append(dict(buffer=0, byteOffset=len(s.bin), byteLength=len(b), **kw)); s.bin += b
        return len(s.j['bufferViews'])-1
    def acc(s, a, norm=False, mm=False, target=None):
        a = np.ascontiguousarray(a); n = 1 if a.ndim == 1 else int(np.prod(a.shape[1:]))
        kw = {'target':target} if target else {}
        stride = a.dtype.itemsize*n; b = a
        if target == 34962 and stride % 4:   # vertex attributes must be 4-byte aligned
            pad = 4-stride % 4; b = np.concatenate([a.reshape(len(a),-1).view('u1').reshape(len(a),-1), np.zeros((len(a),pad),'u1')],1); kw['byteStride'] = stride+pad
        d = dict(bufferView=s.view(b.tobytes(), **kw), componentType=CT[a.dtype], count=len(a), type=TY[n])
        if norm: d['normalized'] = True
        if mm: q = a.reshape(len(a),-1); d['min'] = q.min(0).tolist(); d['max'] = q.max(0).tolist()
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
    def sparse(s, a, eps=2e-5):   # morph target: only the vertices that move
        i = np.where(np.abs(a).max(1) > eps)[0]
        if len(i) > .7*len(a): return s.acc(a, mm=True, target=34962)
        if not len(i): i = np.array([0])
        b = np.zeros_like(a); b[i] = a[i]; ix = i.astype('u2' if len(a) < 65536 else 'u4')
        s.j['accessors'].append(dict(componentType=5126, count=len(a), type='VEC3', min=b.min(0).tolist(), max=b.max(0).tolist(), sparse=dict(count=len(i), indices=dict(bufferView=s.view(ix.tobytes()), componentType=CT[ix.dtype]), values=dict(bufferView=s.view(a[i].tobytes())))))
        return len(s.j['accessors'])-1
    def ext(s, e):
        if e not in s.j['extensionsUsed']: s.j['extensionsUsed'].append(e)
    def tex(s, im, q=84, lossless=False):
        f = io.BytesIO(); im.save(f, 'WEBP', quality=q, method=6, lossless=lossless)
        v = s.view(f.getvalue()); s.j['images'].append(dict(bufferView=v, mimeType='image/webp'))
        s.ext('EXT_texture_webp'); s.j.setdefault('extensionsRequired', ['EXT_texture_webp'])
        s.j['textures'].append(dict(sampler=0, extensions={'EXT_texture_webp':{'source':len(s.j['images'])-1}}))
        return dict(index=len(s.j['textures'])-1)
    def mat(s, **kw): s.j['materials'].append(kw); return len(s.j['materials'])-1
    def node(s, **kw): s.j['nodes'].append(kw); return len(s.j['nodes'])-1
    def save(s, path):
        s.j['buffers'] = [{'byteLength':len(s.bin)}]
        j = {k:v for k,v in s.j.items() if v not in ([],{})}
        b = json.dumps(j, separators=(',',':')).encode(); b += b' '*(-len(b)%4); s.bin += b'\0'*(-len(s.bin)%4)
        with open(path+'.tmp','wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 28+len(b)+len(s.bin))); f.write(struct.pack('<II', len(b), 0x4E4F534A)+b); f.write(struct.pack('<II', len(s.bin), 0x004E4942)+s.bin)
        os.replace(path+'.tmp', path); return 28+len(b)+len(s.bin)
