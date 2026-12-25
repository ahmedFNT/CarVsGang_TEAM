"""Step 1 (needs bpy): dump Rocketbox avatars and mocap to plain .npz so the rest of the pipeline is numpy only.
usage: python3 extract.py avatars Name...   |  python3 extract.py clips clipname...
Everything is written in game space: metres, Y up, facing +Z."""
import bpy, sys, os, glob, io, contextlib, numpy as np
RB = os.environ.get('ROCKETBOX', '/home/claude/third/rocketbox')
OUT = os.environ.get('CHAR_CACHE', '/home/claude/scratch/characters/cache')
C = np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]], float)   # Blender (Z up, facing -Y) -> game
import addon_utils
bpy.ops.preferences.addon_enable(module='io_scene_fbx')

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False)
    return next(o for o in bpy.data.objects if o.type == 'ARMATURE')

def clean(m):   # strip the 0.01 object scale out of a world matrix
    m = np.array(m); r = m[:3,:3]; m[:3,:3] = r/np.linalg.norm(r, axis=0); return m

def avatar(name):
    d = glob.glob(f'{RB}/Assets/Avatars/*/{name}')[0]
    arm = load(f'{d}/Export/{name}_facial.fbx')
    arm.animation_data_clear()
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
    ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    me = ob.data; me.calc_loop_triangles()
    n = len(me.vertices)
    co = np.empty(n*3); me.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    W = C @ np.array(ob.matrix_world)
    P = co @ W[:3,:3].T + W[:3,3]
    tri = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('loops', tri); tri = tri.reshape(-1,3)
    mat = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('material_index', mat)
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    ln = np.empty(len(me.loops)*3); me.corner_normals.foreach_get('vector', ln); ln = ln.reshape(-1,3) @ np.linalg.inv(W[:3,:3])
    ln /= np.linalg.norm(ln, axis=1, keepdims=True)+1e-12
    uv = np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1,2)
    bones = [b.name for b in arm.data.bones]; bi = {b:i for i,b in enumerate(bones)}
    par = [bi[b.parent.name] if b.parent else -1 for b in arm.data.bones]
    AW = C @ np.array(arm.matrix_world)
    rest = np.array([clean(AW @ np.array(b.matrix_local)) for b in arm.data.bones])
    w = np.zeros((n, len(bones)), np.float32)
    g2b = [bi.get(g.name, -1) for g in ob.vertex_groups]
    for v in me.vertices:
        for g in v.groups:
            if g2b[g.group] >= 0: w[v.index, g2b[g.group]] += g.weight
    keys = {}
    if me.shape_keys:
        base = np.empty(n*3); me.shape_keys.reference_key.data.foreach_get('co', base)
        for k in me.shape_keys.key_blocks[1:]:
            a = np.empty(n*3); k.data.foreach_get('co', a)
            dlt = (a-base).reshape(-1,3) @ W[:3,:3].T
            if np.abs(dlt).max() > 1e-5: keys['key_'+k.name] = dlt.astype(np.float32)
    np.savez_compressed(f'{OUT}/av_{name}.npz', P=P, tri=tri, mat=mat, lv=lv, ln=ln, uv=uv, bones=bones, par=par, rest=rest, w=w,
        mats=[m.name for m in me.materials], tex=f'{d}/Textures', **keys)
    print(name, n, len(tri), [m.name for m in me.materials], len(keys), 'h', P[:,1].min(), P[:,1].max())

def clip(name):
    f = glob.glob(f'{RB}/Assets/Animations/*/{name}.max.fbx')[0]
    arm = load(f); sc = bpy.context.scene
    a = arm.animation_data.action; f0, f1 = (int(round(x)) for x in a.frame_range)
    bones = [b.name for b in arm.data.bones if not b.name.endswith('Nub')]
    M = np.empty((f1-f0+1, len(bones), 4, 4))
    for i, f in enumerate(range(f0, f1+1)):
        sc.frame_set(f); AW = C @ np.array(arm.matrix_world)
        for j, b in enumerate(bones): M[i,j] = clean(AW @ np.array(arm.pose.bones[b].matrix))
    np.savez_compressed(f'{OUT}/cl_{name}.npz', M=M, bones=bones)
    print(name, M.shape, 'travel', M[-1,0,:3,3]-M[0,0,:3,3])

for n in sys.argv[2:]:
    (avatar if sys.argv[1] == 'avatars' else clip)(n)
