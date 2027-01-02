"""Generate matching orthographic review images from the saved Blender model."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/"output/house"
bpy.ops.wm.open_mainfile(filepath=str(out/'Eden-Cottage.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
views=out/'Elevations'
views.mkdir(exist_ok=True)
for name in ['00 / Site','06 / Distant context']:
    bpy.data.collections[name].hide_render=True
for obj in bpy.data.collections['05 / Planting'].objects:
    # The southern bamboo culms belong to the hidden boundary, including
    # high sprays above grade. The north courtyard is part of the house.
    if obj.location.z<0 or obj.location.y < -20: obj.hide_render=True
for obj in bpy.data.collections['01 / Ground floor'].objects:
    if obj.name.startswith(('Carport','Parking')): obj.hide_render=True
settings=bpy.context.preferences.addons["cycles"].preferences
try:
    settings.compute_device_type='METAL'
    settings.refresh_devices()
    for device in settings.devices:device.use=device.type=='METAL'
    sc.cycles.device="GPU" if any(d.use for d in settings.devices) else "CPU"
except (ValueError,AttributeError):
    sc.cycles.device="CPU"

# A white background for the camera, preserving the sky for reflections.
nt=sc.world.node_tree
ray=nt.nodes.new('ShaderNodeLightPath')
mix=nt.nodes.new('ShaderNodeMixShader')
paper=nt.nodes.new('ShaderNodeBackground')
paper.inputs[0].default_value=(1,1,1,1)
paper.inputs[1].default_value=24
nt.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0])
nt.links.new(nt.nodes['Background'].outputs[0],mix.inputs[1])
nt.links.new(paper.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs[0])

sc.render.resolution_x,sc.render.resolution_y=1472,1040
sc.cycles.samples=14
sc.render.use_persistent_data=True
selected=sys.argv[sys.argv.index('--only')+1].split(',') if '--only' in sys.argv else []
for name in ['North','East','South','West']:
    if selected and name not in selected: continue
    sc.camera=bpy.data.objects[name+' elevation']
    sc.camera.data.ortho_scale=17.7
    light_dir=sc.camera.matrix_world.to_quaternion() @ Vector((.47,-.84,-1.1))
    bpy.data.objects['Sun'].rotation_euler=light_dir.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(views/f'{name}.png')
    bpy.ops.render.render(write_still=True)
