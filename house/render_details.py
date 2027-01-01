"""Two close views of the pedestrian entrance and south garden, from the R02 Blender model."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root/'output/house'
bpy.ops.wm.open_mainfile(filepath=str(out/'Eden-Cottage.blend'),load_ui=False,use_scripts=False)
sc = bpy.context.scene
scene_camera = sc.camera
draft = '--draft' in sys.argv
sc.cycles.device = 'CPU'
sc.cycles.samples = 4 if draft else 14
sc.cycles.adaptive_threshold = .042
sc.render.resolution_x = 800 if draft else 1568
sc.render.resolution_y = 500 if draft else 980
sc.render.use_persistent_data = True
sc.render.use_stamp_filename = False

def shot(name, eye, target, focal, sun, verticals=False):
    scene_camera.location=eye
    direction=Vector(target)-scene_camera.location
    scene_camera.data.lens=focal
    scene_camera.data.shift_y=0
    if verticals:
        rise=direction.z
        direction.z=0
        scene_camera.data.shift_y=rise/direction.length*focal/36
    scene_camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    bpy.data.objects['Sun'].rotation_euler=Vector(sun).to_track_quat('-Z','Y').to_euler()
    folder = root/'tmp/house' if draft else out
    sc.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)

shot('Entrance',(21.6,-7.22,1.43),(12.25,-7.22,1.63),33,(-.84,-.57,-1.16),True)
for obj in bpy.data.collections['06 / Distant context'].objects:
    x, y, z = obj.location
    if y < -29 and x < 13: obj.hide_render = True
shot('Pond-and-coop',(11.9,-18.88,8.62),(6.08,-27.4,.06),30.1,(-.60,-.94,-1.65))
