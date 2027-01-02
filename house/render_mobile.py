"""Optional iPhone viewing copy. Run with Blender -b --factory-startup -P house/render_mobile.py."""
import json
from math import dist, radians
from itertools import product
from pathlib import Path
import bpy
from mathutils import Euler, Vector
from mathutils.kdtree import KDTree

base=Path(__file__).resolve().parents[1]
folder=base/'output/house'
data=json.loads((folder/'scene.json').read_text())
target=folder/'Eden-Cottage.usdz'
stage=base/'tmp/house/Eden-Cottage.usdz'
stage.parent.mkdir(parents=True,exist_ok=True)

def check_native_model():
    """Reject stale project files before producing the mobile review copy."""
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Eden-Cottage.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc['design_revision']==data['revision']
    assert not bpy.utils.blend_paths(absolute=False,packed=False)
    names={}
    for collection in sc.collection.children:
        if collection.name[:2] not in ('00','01','02','03','04'): continue
        for obj in collection.objects:
            if obj.type=='MESH':
                # Blender adds a numeric suffix when a label repeats.
                stem,_,suffix=obj.name.rpartition('.')
                name=stem if stem and suffix.isdecimal() else obj.name
                names.setdefault(name,[]).append(obj)
    for part in data['objects']:
        x,y,z=part.get('center',(0,0,part.get('z')))
        candidates=names.get(part['name'],[])
        item=next((obj for obj in candidates
                   if dist(obj.location,(x,-y,z))<.00005
                   and abs(obj.rotation_euler.z+radians(part.get('angle',0)))<.00001
                   and abs(obj.rotation_euler.x-radians(part.get('tilt',0)))<.00001),None)
        assert item is not None, (part['name'],x,y,z)
        candidates.remove(item)
    print('Verified Blender revision',data['revision'],'and',len(data['objects']),'source transforms.')


def check_mobile_parts(meshes):
    """Catch outdated trim, steps and slabs even when the site extents agree."""
    # Mobile export can rename objects and insert parent transforms. Match
    # world positions and measure the boxes in the source part's own axes.
    centers=KDTree(len(meshes))
    for i,obj in enumerate(meshes):
        centers.insert(obj.matrix_world.translation,i)
    centers.balance()
    used=set()
    for part in sorted(data['objects'],key=lambda p: p['kind']!='box'):
        x,y,z=part.get('center',(0,0,part.get('z')))
        origin=Vector((x,-y,z))
        for _,idx,_ in centers.find_range(origin,.0001):
            if idx in used:
                continue
            if part['kind']=='box':
                axes=Euler((radians(part.get('tilt',0)),0,-radians(part.get('angle',0))))
                local=axes.to_matrix().transposed()
                obj=meshes[idx]
                corners=[local @ (obj.matrix_world @ Vector(c)-origin) for c in obj.bound_box]
                if any(abs(abs(value)*2-size)>.0002 for c in corners for value,size in zip(c,part['size'])):
                    continue
            used.add(idx)
            break
        else:
            raise AssertionError(('Missing or changed mobile part',part['name'],x,y,z))
    print('Verified',len(used),'mobile placements including oriented box dimensions.')


def extents():
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    check_mobile_parts(meshes)
    bounds=[o.matrix_world @ Vector(point) for o in meshes for point in o.bound_box]
    limits=Vector(max(channel)-min(channel) for channel in zip(*bounds))
    # Validate placement, dimensions and slope against the shared scene in both
    # export formats. A global bounding box alone cannot catch a reversed tilt.
    panels=[o for o in data['objects'] if o['name']=='PV module']
    check=[o for o in meshes if o.name.replace('_',' ').startswith('PV module')]
    assert len(panels)==len(check), (len(panels),len(check))
    vertices=[obj.matrix_world @ v.co for obj in check for v in obj.data.vertices]
    for panel in panels:
        x,y,z=panel['center']
        rotation=Euler((radians(panel.get('tilt',0)),0,-radians(panel.get('angle',0)))).to_matrix()
        for sign in product((-.5,.5),repeat=3):
            corner=Vector([k*v for k,v in zip(sign,panel['size'])])
            world=Vector((x,-y,z))+rotation @ corner
            assert min((world-v).length for v in vertices)<.001, (panel,world)
    print('Verified',len(panels),'solar panel positions and slopes.')
    return len(meshes), limits

check_native_model()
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
