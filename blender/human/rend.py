import bpy, numpy as np, math
from mathutils import Vector
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name,V,F,C=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if C is not None:
        a=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); C=np.asarray(C,float); a.data.foreach_set('color',np.c_[C,np.ones(len(C))].ravel().astype(np.float32))
    m=bpy.data.materials.get('vc')
    if not m:
        m=bpy.data.materials.new('vc'); m.use_nodes=True; n=m.node_tree.nodes; b=n['Principled BSDF']; b.inputs['Roughness'].default_value=.75; b.inputs['Specular IOR Level'].default_value=.15; v=n.new('ShaderNodeVertexColor'); v.layer_name='Color'; m.node_tree.links.new(v.outputs[0],b.inputs[0])
    me.materials.append(m); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def setup():
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=12; s.cycles.use_denoising=False; s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.72,.85,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75
    l=bpy.data.lights.new('s','SUN'); l.energy=2.6; l.angle=.15; l.color=(1,.95,.86); o=bpy.data.objects.new('s',l); o.rotation_euler=(math.radians(48),0,math.radians(-38)); s.collection.objects.link(o)
def shot(path,at,dist,yaw,h=.0,w=460,hh=560,lens=70):
    s=bpy.context.scene; c=bpy.data.objects.get('cam')
    if not c: c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera=c
    c.data.lens=lens; a=math.radians(yaw); p=Vector(at)+Vector((math.sin(a)*dist,-math.cos(a)*dist,h)); c.location=p; c.rotation_euler=(Vector(at)-p).to_track_quat('-Z','Y').to_euler(); s.render.resolution_x=w; s.render.resolution_y=hh; s.render.image_settings.file_format='JPEG'; s.render.filepath=path; bpy.ops.render.render(write_still=True)
def sheet(fs,out,cols):
    import cv2; I=[cv2.imread(f) for f in fs]; h,w=I[0].shape[:2]; rows=-(-len(I)//cols); S=np.zeros((h*rows,w*cols,3),np.uint8)
    for i,x in enumerate(I): S[i//cols*h:i//cols*h+h,i%cols*w:i%cols*w+w]=x
    cv2.imwrite(out,S)
def lin(h): c=np.array([int(h[i:i+2],16)/255 for i in(1,3,5)]); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
