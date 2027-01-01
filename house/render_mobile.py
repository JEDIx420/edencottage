"""Optional iPhone viewing copy. Run with Blender -b --factory-startup -P house/render_mobile.py."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

base=Path(__file__).resolve().parents[1]
folder=base/'output/house'
data=json.loads((folder/'scene.json').read_text())
target=folder/'Eden-Cottage.usdz'
stage=base/'tmp/house/Eden-Cottage.usdz'
stage.parent.mkdir(parents=True,exist_ok=True)

def extents():
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bounds=[o.matrix_world @ Vector(point) for o in meshes for point in o.bound_box]
    limits=Vector(max(channel)-min(channel) for channel in zip(*bounds))
    return len(meshes), limits

bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(folder/'Eden-Cottage.glb'))=={'FINISHED'}
count,bounds=extents()
assert count>=len(data['objects'])+len(data['plants'])
assert bpy.ops.wm.usd_export(filepath=str(stage),export_animation=False,export_lights=False,
     export_cameras=False,use_instancing=True,generate_materialx_network=False,
     export_custom_properties=False,convert_orientation=True,
     export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y')=={'FINISHED'}
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.wm.usd_import(filepath=str(stage),support_scene_instancing=False)=={'FINISHED'}
actual,box=extents()
print("GLB",count,bounds,"USDZ",actual,box)
assert count==actual and (bounds-box).length<.003
stage.replace(target)
print("Verified",target)
