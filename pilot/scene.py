"""Presentation scene for the pilot. Run with Blender in background mode after model.py."""
from pathlib import Path
from math import cos, sin, pi, radians
import json
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
out = root / "output/pilot"
config = json.loads((root / "pilot/room.json").read_text())
geometry = json.loads((root / "tmp/mesh.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 3
scene.cycles.sample_clamp_indirect = 2
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 24
scene.render.fps = 24
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new("Daylight")
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.85,.93,1,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.77
bpy.context.preferences.filepaths.save_version = 0

def mat(name, rgb, rough=.65, alpha=1):
    c = [((int(rgb[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*c,alpha)
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*c,1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Alpha'].default_value = alpha
    return m

plaster=mat("Chalk plaster","f8f2df")
stone=mat("Stone","b1a898")
ground=mat("Studio floor","efe9db")
steel=mat("Bronze metal","303d3d",.38)
oak=mat("Oak","b37043")
ash=mat("Ash","cc905b")
dark=mat("Dark oak","6d402d")
brass=mat("Handle","deaa67",.32)
glazing=mat("Tinted glass","5796aa",.12,.34)
glass=glazing.node_tree.nodes['Principled BSDF']
glass.inputs["IOR"].default_value=1.62
clay=mat("Clay","b96744")
linen=mat("Flax","e8d5af")
sage=mat("Olive","66784e")
moss=mat("Evergreen","395f46")
model=[]
def finish(obj,name,m,bevel=0):
    obj.name=name
    obj.data.materials.append(m)
    if bevel:
        b=obj.modifiers.new("Edge radius", "BEVEL")
        b.width=bevel
        b.segments=3
        b.harden_normals=True
    model.append(obj)
    return obj

def box(name,loc,size,m,b=.005):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    obj=bpy.context.object
    for vert in obj.data.vertices:
        vert.co.x*=size[0]
        vert.co.y*=size[1]
        vert.co.z*=size[2]
    return finish(obj,name,m,b)
def cyl(name,loc,r,h,m,top=None):
    bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r if top is None else top,depth=h,location=loc)
    return finish(bpy.context.object,name,m,min(.006,r*.15,h*.12))

S=.001
w,d,h,t = [config[k]*S for k in ('width','depth','height','wall')]
z0=-config['slab']*S
r=config["roof"]
e,rt=r['overhang']*S,r['thickness']*S
for part in geometry:
    name=part['name']
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(part['verts'],[],part['faces'])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    surface={'Roof':steel,'Floor':stone,'Front door':dark}.get(name,glazing if part["type"]=="IfcWindow" else plaster)
    finish(obj,name,surface,.007)

# Details and furnishings are visual aids. They are separate from the IFC elements.
box("Fascia reveal",(w/2,d/2,h+.016),(w+2*e+.005,d+2*e+.005,.028),oak)
for spec,side in (('front_window',False),('right_window',True),('front_door',False)):
    a=config[spec]
    u=a['y' if side else 'x']*S
    isdoor=spec=='front_door'
    span=a["width"]*S
    ht=a["height"]*S
    base=a.get("sill",0)*S
    edge=.04 if isdoor else .06
    def rail(mid,z,width,height):
        return box('Frame '+spec,(w-t/2,mid,z) if side else (mid,t/2,z),
                   (.06,width,height) if side else (width,.06,height),steel,.003)
    for i in (u+edge/2,u+span-edge/2):
        rail(i,base+ht/2,edge,ht)
    rail(u+span/2,base+ht-edge/2,span,edge)
    if not isdoor:
        rail(u+span/2,base+edge/2,span,edge)
        rail(u+span/2,base+ht/2,.05,ht)
    else:
        pitch=(span-2*edge)/12
        for n in range(12):
            box("Timber door",(u+edge+pitch*(n+.5),t/2-.032,(ht-edge)/2),(pitch-.004,.016,ht-edge),oak if n%4 else ash,.002)
        box("Pull",(u+span-.1525,t/2-.095,1.15),(.025,.032,.54),brass,.008)
        for z in (.915,1.385):
            box("Bracket",(u+span-.1525,t/2-.066,z),(.02,.052,.019),brass,.003)
# Low desk, stool, books, pendant
cx,cy=w*.63,d*.45
for i in (cx-.73,cx+.73):
    box("Desk leg",(i,cy,.35),(.06,.62,.70),oak)
box("Desktop",(cx,cy,.735),(1.72,.74,.075),ash,.018)
for n,m in enumerate((sage,linen,clay)):
    box("Books",(cx+.44,cy,.80+n*.05),(.28,.20,.047),m).rotation_euler.z=n*.13
cyl("Stool foot",(cx-.29,cy+.62,.225),.15,.45,oak,.08)
cyl("Stool seat",(cx-.29,cy+.62,.469),.235,.08,linen)
cyl('Pendant wire',(cx,cy,(h+2.2)/2),.006,h-2.2,steel)
cyl("Lampshade",(cx,cy,2.16),.23,.17,clay,.08)
# Simple scale furniture to make the cutaway readable.
for n in range(18):
    pitch=(d-2*t)/18
    box("Oak plank",(w/2,t+pitch*(n+.5),.006),(w-2*t,pitch-.003,.012),ash if n%4 else oak,.001)
box("Rug",(cx,cy+.12,.021),(2.38,1.9,.018),linen)
for n in (-1,1):
    for off in (1.02,1.06):
        box("Rug weave",(cx+off*n,cy+.12,.032),(.014,1.89,.003),clay,.001)
box("Credenza",(cx,d-t-.23,.363),(2.52,.436,.70),oak,.015)
for n in range(4):
    box("Drawer",(cx+.63*(n-1.5),d-t-.46,.375),(.62,.04,.635),ash,.009)
    box("Handle",(cx+.63*(n-1.5),d-t-.49,.582),(.13,.035,.022),steel)
for n,m in enumerate((moss,clay,linen)):
    cyl("Pottery",(cx+.75+.17*n,d-t-.2,.713+.085+.04*n),.066,.17+.08*n,m,.035)
box("Seat base",(.71,1.87,.232),(.87,1.04,.44),sage,.09)
box("Seat cushion",(.8,1.87,.488),(.71,.82,.19),sage,.085)
box("Back cushion",(.435,1.87,.626),(.23,1,.67),moss,.109)
for n in (-1,1):
    box("Arm rest",(.75,1.87+n*.474,.515),(.78,.143,.40),moss,.07)
# A ceramic plant pot and a fan of curved leaves
def plant(x,y,z,scale):
    cyl("Terra cotta",(x,y,z+.215*scale),.166*scale,.43*scale,clay,.239*scale)
    cyl("Rim",(x,y,z+.412*scale),.247*scale,.044*scale,clay)
    cyl("Soil",(x,y,z+.436*scale),.213*scale,.008*scale,dark)
    for i in range(23):
        a=i*2.39996
        length=(.32+.15*sin(3*a))*scale
        height=(.38+.25*sin(4*a)+.27*(i/23))*scale
        verts=[];faces=[]
        for j in range(9):
            k=j/8
            rad=length*(.1+k*k)
            for n in (-1,0,1):
                delta=sin(pi*k)**.75*.078*n*scale
                verts.append((x+rad*cos(a)-delta*sin(a),y+rad*sin(a)+delta*cos(a),
                              z+.425*scale+height*sin(k*pi*.60)-abs(delta)*.54))
            if j:
                for l in (0,1):
                    ii=3*(j-1)+l
                    faces.append((ii,ii+1,ii+4,ii+3))
        mesh=bpy.data.meshes.new('Leaf')
        mesh.from_pydata(verts,[],faces)
        leaf=bpy.data.objects.new('Leaf',mesh)
        scene.collection.objects.link(leaf)
        finish(leaf,"Leaf",sage if i%3 else moss)
plant(w-.38,-.41,z0,1.07)
plant(w+.4,.39,z0,.68)
plant(.71,d-.69,0,1.27)
# Export the presentation model without the studio floor, camera or lighting.
bpy.ops.object.select_all(action='DESELECT')
for obj in model:
    obj.select_set(True)
if '--draft' not in sys.argv and '--video' not in sys.argv:
    bpy.ops.export_scene.gltf(filepath=str(out/'Room-test.glb'),export_format='GLB',
                             use_selection=True,export_apply=True,export_animations=False)
box("Backdrop",(w/2,d/2,z0-.055),(200,200,.105),ground,0)
bpy.ops.object.light_add(type="SUN", location=(-4,-6,9))
sun=bpy.context.object
sun.rotation_euler=Vector((.64,.85,-1.5)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=4.0
sun.data.color=(1,.913,.788)
sun.data.angle=.16
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
cam.data.type="ORTHO"
cam.data.ortho_scale=9.85
def compose(angle,up):
    a=radians(angle)
    target=Vector((w/2,d/2-.08,h*.448))
    cam.location=target+Vector((sin(a),-cos(a),up))*16
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
def reveal(k):
    for n in ('Roof','Fascia reveal'):
        obj=bpy.data.objects[n]
        obj.location.z=(h+.016 if n=='Fascia reveal' else 0)+k*12
        obj.hide_render = k >= 1
    for n in ("Pendant wire","Lampshade"):
        bpy.data.objects[n].hide_render = k>0
compose(33,.39)
scene.render.resolution_x=1680
scene.render.resolution_y=1120
if '--draft' in sys.argv:
    scene.render.resolution_percentage=50
    scene.cycles.samples=5
    if '--cut' in sys.argv:
        reveal(1)
        compose(8,3.3)
        cam.data.ortho_scale=9.55
    scene.render.filepath=str(root/'tmp/draft.png')
elif '--video' in sys.argv:
    scene.render.resolution_x=1080
    scene.render.resolution_y=720
    scene.cycles.samples=5
    scene.render.use_persistent_data=True
    frames=root/'tmp/frames'
    frames.mkdir(exist_ok=True)
    for i in range(168):
        frame=frames/f'{i:04d}.png'
        if frame.exists(): continue
        def ease(first,last):
            return .5-.5*cos(pi*min(1,max(0,(i-first)/(last-first))))
        k=ease(0,82)
        j=ease(85,166)
        reveal(ease(72,100))
        cam.data.ortho_scale=9.85-.30*j+1.65*sin(pi*j)**1.2
        compose(-12+52*k-32*j,.14+.27*k+2.89*j)
        scene.render.filepath=str(frame)
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
else:
    scene.render.filepath='//Room-test.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Room-test.blend'))
    scene.render.filepath=str(out/'Room-test.png')
    bpy.ops.render.render(write_still=True)
    reveal(1)
    compose(8,3.3)
    cam.data.ortho_scale=9.55
    scene.render.filepath=str(out/'Room-cutaway.png')
bpy.ops.render.render(write_still=True)
