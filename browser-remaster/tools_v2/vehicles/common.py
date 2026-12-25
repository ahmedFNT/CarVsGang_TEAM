"""Shared helpers for the vehicle build scripts (Blender 5 as a Python module)."""
import bpy, bmesh, math, os, sys, json, numpy as np
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__))
REM=os.path.abspath(os.path.join(HERE,'..','..'))
REPO=os.path.dirname(REM)
ASSETS=os.environ.get('VEH_OUT') or os.path.join(REM,'assets')
SCR=os.environ.get('VEH_SCRATCH','/home/claude/scratch/vehicles')
os.makedirs(SCR,exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob

def mesh_obj(name,verts,faces,mats=(),fm=None,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],[tuple(int(i) for i in f) for f in faces])
    for m in mats: me.materials.append(m)
    if fm is not None: me.polygons.foreach_set('material_index',np.asarray(fm,dtype=np.int32))
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),dtype=np.int32); me.loops.foreach_get('vertex_index',vi)
        l.data.foreach_set('uv',np.asarray(uv,dtype=np.float32)[vi].ravel())
    me.update(); return link(bpy.data.objects.new(name,me))

def render(path,cam,look,res=(900,520),lens=45,samples=24,world=0.9):
    sc=bpy.context.scene
    c=bpy.data.objects.get('_cam')
    if not c:
        c=link(bpy.data.objects.new('_cam',bpy.data.cameras.new('_cam')))
        w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree
        bg=nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground')
        out=[n for n in nt.nodes if n.type=='OUTPUT_WORLD'] or [nt.nodes.new('ShaderNodeOutputWorld')]
        sky=nt.nodes.new('ShaderNodeTexGradient'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Rotation'].default_value=(0,math.pi/2,0); mp.inputs['Location'].default_value=(.5,0,0); mp.inputs['Scale'].default_value=(.5,.5,.5)
        nt.links.new(tc.outputs['Generated'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],sky.inputs['Vector']); 
        ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.12,.11,.1,1); ramp.color_ramp.elements[1].color=(.75,.85,1,1)
        e=ramp.color_ramp.elements.new(.49); e.color=(.2,.18,.16,1); e=ramp.color_ramp.elements.new(.52); e.color=(1,.95,.88,1)
        nt.links.new(sky.outputs['Color'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],bg.inputs['Color']); nt.links.new(bg.outputs[0],out[0].inputs[0])
        bg.inputs[1].default_value=world
        l=bpy.data.lights.new('_sun','SUN'); l.energy=3; l.angle=.05; lo=link(bpy.data.objects.new('_sun',l)); lo.rotation_euler=(.7,.3,.6)
        l=mesh_obj('_ground',[(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[(0,1,2,3)],[simple_mat('_g',(.25,.25,.25),0,.8)])
    c.location=cam; c.data.lens=lens; c.data.clip_start=.02
    c.rotation_euler=(Vector(look)-Vector(cam)).to_track_quat('-Z','Y').to_euler()
    sc.camera=c; r=sc.render; r.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5
    sc.view_settings.view_transform='AgX'
    r.resolution_x,r.resolution_y=res; r.filepath=path; r.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)

def simple_mat(name,col,metal=0,rough=.5,**k):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    m.diffuse_color=(*col,1)
    if 'coat' in k: b.inputs['Coat Weight'].default_value=k['coat']; b.inputs['Coat Roughness'].default_value=k.get('coat_rough',.03)
    if 'emit' in k: b.inputs['Emission Color'].default_value=(*k['emit'],1); b.inputs['Emission Strength'].default_value=k.get('emit_s',1)
    if 'alpha' in k: b.inputs['Alpha'].default_value=k['alpha']; m.surface_render_method='BLENDED'
    m.use_backface_culling=not k.get('double',False)
    return m
