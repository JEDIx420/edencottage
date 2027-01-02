"""Family views of the entry, garden, terrace and occupied rooms in the promoted model.

Append -- --draft for small previews, and optionally --only Living,Dining to frame a subset.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root/'output/house'
draft = '--draft' in sys.argv
selected = sys.argv[sys.argv.index('--only')+1].split(',') if '--only' in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=str(out/'Eden-Cottage.blend'),load_ui=False,use_scripts=False)
sc = bpy.context.scene
sc.cycles.device = 'CPU'
try:
    devices=bpy.context.preferences.addons['cycles'].preferences
    devices.compute_device_type='METAL'
    devices.refresh_devices()
    if '--cpu' not in sys.argv and any(d.type=='METAL' for d in devices.devices):
        for d in devices.devices: d.use=d.type=='METAL'
        sc.cycles.device='GPU'
except (ValueError,AttributeError):
    pass
sc.cycles.samples = 4 if draft else 10
sc.cycles.adaptive_threshold = .042
sc.render.resolution_x = 800 if draft else 1568
sc.render.resolution_y = 500 if draft else 980
sc.render.use_persistent_data = True
sc.render.use_stamp_filename = False

def shot(name):
    if selected and name not in selected: return
    sc.camera=bpy.data.objects['View / '+name]
    sun=sc.camera['sun_direction']
    bpy.data.objects['Sun'].rotation_euler=Vector(sun).to_track_quat('-Z','Y').to_euler()
    folder = root/'tmp/house' if draft else out
    sc.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)

shot('Entrance')
for obj in bpy.data.collections['06 / Distant context'].objects:
    x, y, z = obj.location
    if y < -29 and x < 13: obj.hide_render = True
shot('Pond-and-coop')
shot('Roof')
sc.view_settings.exposure=.43
shot('North-courtyard')
sc.view_settings.exposure=.79
shot('South-courtyard')
for obj in bpy.data.collections['06 / Distant context'].objects:
    if obj.location.y>8: obj.hide_render=False
sc.view_settings.exposure=.92
shot('Lounge')

# Preserve daylight from the opening side. Raise diffuse depth inside the rooms.
for obj in bpy.data.collections['06 / Distant context'].objects:
    if obj.location.y>-29 or obj.location.y<-36.7: obj.hide_render=False
for light in bpy.data.lights:
    if light.type=='AREA': light.color=(1.,.82,.66)
sc.cycles.samples=6 if draft else 18
sc.cycles.max_bounces=7
sc.cycles.diffuse_bounces=4
sc.view_settings.exposure=.73
shot('Living')
shot('Music')
shot('Dining')
shot('Bedroom')
shot('Office')
shot('Kitchen')
shot('Master')
