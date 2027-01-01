"""Run against the saved .blend to create USDZ and confirm both presentation models' extents."""
from pathlib import Path
import bpy
from mathutils import Vector

out = Path(bpy.data.filepath).parent
bpy.ops.object.select_all(action="DESELECT")
for obj in bpy.context.scene.objects:
    obj.select_set(obj.type == 'MESH' and obj.name != "Backdrop")

def spans(objects):
    points=[obj.matrix_world @ Vector(corner) for obj in objects if obj.type=='MESH' for corner in obj.bound_box]
    return Vector(max(values)-min(values) for values in zip(*points))
bpy.context.view_layer.update()
expected=spans(bpy.context.selected_objects)
assert bpy.ops.wm.usd_export(filepath=str(out/'Room-test.usdz'),selected_objects_only=True,
    export_animation=False,export_cameras=False,export_lights=False,generate_materialx_network=False,
    convert_orientation=True,export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y',
    export_custom_properties=False)=={'FINISHED'}
for ext,operator in (('usdz',bpy.ops.wm.usd_import), ('glb',bpy.ops.import_scene.gltf)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert operator(filepath=str(out/f'Room-test.{ext}'))=={'FINISHED'}
    bpy.context.view_layer.update()
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    actual=spans(objects)
    print(ext,len(objects),expected,actual)
    assert len(objects)>50 and (expected-actual).length < .002
