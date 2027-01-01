"""Render the design JSON in Blender 5, preserving metric coordinates and named elements.

Blender -b --factory-startup --python-exit-code 1 -P house/render.py --
The default saves GLB, BLEND and Exterior.png. Append --models for models only,
--alternate for Garden.png, or --video for Flyby.mp4. Add --resume only for the
same design and framing. The --draft flag previews either main or garden view.
"""
from pathlib import Path
import json, random, sys
from math import sin, cos, radians, pi
import bpy, bmesh
from mathutils import Vector

base=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base/'house'))
from render_plants import scatter, Patch

out, tmp = base/'output/house', base/'tmp/house'
tmp.mkdir(exist_ok=True,parents=True)
draft='--draft' in sys.argv
video='--video' in sys.argv
alternate='--alternate' in sys.argv
content=json.loads((out/'scene.json').read_text())

rng=random.Random(921)
uni=rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sc=bpy.context.scene
sc.render.use_stamp_filename=False  # Do not embed the local path in public render metadata.
sc.render.engine='CYCLES'
sc.cycles.samples=5 if draft else 3 if video else 26
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
sc.cycles.transparent_max_bounces=8
sc.cycles.sample_clamp_indirect=2.3
sc.cycles.adaptive_threshold=.027
sc.render.resolution_percentage=100
sc.render.resolution_x,sc.render.resolution_y=(960,600) if draft else (2160,1350)
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=24
sc.render.fps=24
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.15
sc.render.use_persistent_data=True
try:
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="METAL"
    pref.refresh_devices()
    if "--cpu" not in sys.argv and any(d.type=="METAL" for d in pref.devices):
        for d in pref.devices: d.use=d.type=="METAL"
        sc.cycles.device='GPU'
except (ValueError,AttributeError):
    pass

def new_collection(name):
    collection=bpy.data.collections.new(name)
    sc.collection.children.link(collection)
    return collection

layers={i:new_collection(f'{i+1:02d} / {name}') for i,name in enumerate(
    ['Site','Ground floor','Upper floor','Roof terrace','Penthouse roof'],-1)}
garden=new_collection("05 / Planting")
context=new_collection("06 / Distant context")
rig=new_collection("07 / Cameras and lighting")


def srgb(value):
    value=value.lstrip('#')
    return [(max(0,(int(value[i:i+2],16)/255+.055)/1.055))**2.4 for i in (0,2,4)]+[1.]

def make_mat(name,hexval,rough=.69,leaf=False):
    m=bpy.data.materials.new(name)
    m.diffuse_color=srgb(hexval)
    m.roughness=rough
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough
    tag=name.lower()
    if tag=='glass':
        bs.inputs['Metallic'].default_value=.35
        bs.inputs['Alpha'].default_value=.34
        bs.inputs['Roughness'].default_value=.11
    if tag=='pool':
        bs.inputs['Roughness'].default_value=.11
        bs.inputs['Metallic'].default_value=.22
    if tag=='glow':
        bs.inputs['Emission Color'].default_value=(1,.55,.23,1)
        bs.inputs['Emission Strength'].default_value=6
    if leaf:
        bs.inputs['Thin Wall'].default_value=True
        bs.inputs['Transmission Weight'].default_value=.17
        bs.inputs['Specular IOR Level'].default_value=.42
    return m

materials={name:make_mat(name,rgb) for name,rgb in content['materials'].items()}

def make_object(name,data,coll,xyz=(0,0,0)):
    ob=bpy.data.objects.new(name,data)
    coll.objects.link(ob)
    ob.location=xyz
    return ob

def build(o):
    kind=o['kind']
    name=o['name']
    me=bpy.data.meshes.new(name)
    bm=bmesh.new()
    if kind=='poly':
        verts=[bm.verts.new((v[0],-v[1],0)) for v in o['pts']]
        face=bm.faces.new(verts)
        bm.normal_update()
        if face.normal.z<0: face.normal_flip()
        ext=bmesh.ops.extrude_face_region(bm,geom=[face,*list(face.edges)])
        bmesh.ops.translate(bm,vec=(0,0,o['h']),verts=[v for v in ext['geom'] if isinstance(v,bmesh.types.BMVert)])
        loc=(0,0,o['z'])
        bevel=0
    else:
        x,y,z=o['center']
        loc=x,-y,z
        size=o['size']
        bevel=min(.016,min(size)*.075)
        if kind=='box':
            bmesh.ops.create_cube(bm,size=1)
            if o['category']=='furniture': bevel=min(.046,min(size)*.135)
        elif kind=='ball':
            bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=.5)
            for f in bm.faces: f.smooth=True
            bevel=0
        elif kind=='cyl':
            bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=.5,radius2=.5,depth=1)
            for f in bm.faces: f.smooth=len(f.verts)==4
        else: raise ValueError(kind)
        bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob=make_object(name,me,layers[o['level']],loc)
    ob.rotation_euler.z=-radians(o.get('angle',0))
    ob.data.materials.append(materials[o['mat']])
    if bevel>.0004 and o['mat']!='glass':
        b=ob.modifiers.new('Soft arris','BEVEL')
        b.width=bevel
        b.segments=2
        b.harden_normals=True
    return ob

for record in content['objects']:
    build(record)

def populate_garden():
    place=scatter(garden,make_mat)
    for plant in content.get('plants',[]):
        x,y,z,h=plant['x'],-plant['y'],plant['z'],plant['h']
        kind=plant['kind']
        if kind=='palm':
            place("Palm",(x,y,z),h/11.7)
        elif kind=='tree':
            place("Trees",(x,y,z),h/7.2)
        else:
            place("Heliconia" if kind=='tropical' else 'Fern',(x,y,z),h)
populate_garden()

def drapery():
    linen=make_mat("Voile","F7EFE0",.85)
    bs=linen.node_tree.nodes['Principled BSDF']
    bs.inputs['Sheen Weight'].default_value=.34
    bs.inputs['Alpha'].default_value=.82
    for level in (0,1):
        for start,end,amount in [(.63,3.85,.52),(7.93,11.08,.83)]:
            for side in (-1,1):
                patch=Patch()
                origin=start-.097 if side==1 else end+.097
                cloth=[]
                for k in range(14):
                    h=k/13
                    row=[]
                    for i in range(51):
                        t=i/50
                        phase=t*pi*10+.13*sin(t*7+2*h)+.1*(1-h)
                        x=origin+side*t*(amount+.075*(1-h))
                        y=-.296-.046*sin(phase)-.012*sin(phase*2+.41*h)
                        z=3.3*level+.09+2.66*h+.014*sin(phase+.59)*(1-h)
                        row.append((x,y,z))
                    cloth.append(row)
                patch.strips(cloth,0)
                make_object('Gathered linen',patch.build('Voile',[linen]),layers[level])
drapery()

if not (draft or video or alternate):
    bpy.ops.export_scene.gltf(filepath=str(out/'Eden-Cottage.glb'),export_format='GLB',
           export_animations=False,export_apply=False,export_cameras=False,
           export_lights=False)

def node(nt,tag,**values):
    n=nt.nodes.new('ShaderNode'+tag)
    for k,v in values.items():
        k=k.replace('_',' ')
        if isinstance(v,bpy.types.NodeSocket):
            nt.links.new(v,n.inputs[k])
        else:
            n.inputs[k].default_value=v
    return n

def mathnode(nt,op,x,y,clamp=False):
    n=node(nt,'Math')
    n.operation=op
    n.use_clamp=clamp
    for i,v in enumerate([x,y]):
        if isinstance(v,bpy.types.NodeSocket): nt.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]

def noise(nt,pos,scale,detail=3,rough=.66):
    return node(nt,'TexNoise',Vector=pos,Scale=scale,Detail=detail,Roughness=rough).outputs['Fac']

def scaled(nt,pos,vals):
    vec=node(nt,'VectorMath')
    vec.operation='MULTIPLY'
    nt.links.new(pos,vec.inputs[0])
    vec.inputs[1].default_value=vals
    return vec.outputs[0]

def mult(c,f):
    return tuple(v*f for v in c[:3])+(1.,)

def add_texture(name,m):
    nt=m.node_tree
    ln=nt.links.new
    bs=nt.nodes['Principled BSDF']
    tag=name.lower()
    if tag=='glow': return
    if tag=='pool':
        pos=node(nt,'NewGeometry').outputs['Position']
        ripple=noise(nt,scaled(nt,pos,(1.,3.1,1.)),3.1,4,.59)
        water=node(nt,'MixRGB',Factor=ripple,Color1=(.003,.058,.077,1),Color2=(.036,.59,.46,1))
        ln(water.outputs[0],bs.inputs['Base Color'])
        ln(node(nt,'Bump',Height=ripple,Strength=.26,Distance=.028).outputs[0],bs.inputs['Normal'])
        bs.inputs['Coat Weight'].default_value=.52
        bs.inputs['Coat Roughness'].default_value=.09
        return
    if tag=='glass':
        # Thin sheet glazing, with a reflective component and transmitted daylight.
        bs.inputs['Alpha'].default_value=1
        bs.inputs['Roughness'].default_value=.065
        bs.inputs['Metallic'].default_value=.79
        bs.inputs['Base Color'].default_value=(.32,.47,.56,1)
        tr=node(nt,'BsdfTransparent',Color=(.91,.948,.95,1))
        mix=node(nt,'MixShader')
        fres=node(nt,'Fresnel',IOR=1.52)
        ln(mathnode(nt,'ADD',fres.outputs[0],.16),mix.inputs[0])
        ln(tr.outputs[0],mix.inputs[1])
        ln(bs.outputs[0],mix.inputs[2])
        ln(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
        return
    if tag in ('black','metal','steel','bronze','brass','frame','charcoal','iron'):
        bs.inputs['Metallic'].default_value=.55
        bs.inputs['Roughness'].default_value=.36
        return
    pos=node(nt,'NewGeometry').outputs['Position']
    rgb=tuple(m.diffuse_color)
    wood=any(k in tag for k in ['oak','teak','wood','timber','slat'])
    grass=tag in ('grass','lawn','hedge','soil','green')
    stone=any(k in tag for k in ['stone','slate','granite','laterite','concrete','rock','tile','pav','drive','road','gravel','asphalt'])
    if wood: rgb=mult(rgb,.79)
    if wood: pos=scaled(nt,pos,(5.6,5.6,.31))
    strength=.84 if grass or wood else .67 if stone else .22
    co=noise(nt,pos,4.6 if wood else 1.6 if stone else .78)
    micro=noise(nt,pos,72 if grass else 55 if stone else 34)
    tone=node(nt,'MixRGB',Factor=.38,Color1=co,Color2=micro).outputs[0]
    color=node(nt,'MixRGB',Factor=tone,Color1=mult(rgb,1-strength),Color2=mult(rgb,1+strength))
    if tag in ('stone','paving'):
        if tag=='stone':
            coords=node(nt,'SeparateXYZ',Vector=pos)
            x=mathnode(nt,'ADD',coords.outputs[0],coords.outputs[1])
            uv=node(nt,'CombineXYZ',X=x,Y=coords.outputs[2]).outputs[0]
        else: uv=pos
        grain=node(nt,'TexBrick',Vector=uv,Color1=(.7,.66,.65,1),Color2=(1.25,1.20,1.11,1),
                   Mortar=(.29,.29,.29,1),Scale=1,Mortar_Size=.004,Mortar_Smooth=.008,
                   Brick_Width=.87 if tag=='stone' else .64, Row_Height=.265 if tag=='stone' else .38)
        grain.offset=.34
        layered=node(nt,'MixRGB',Color1=color.outputs[0],Color2=grain.outputs['Color'],Factor=.81)
        layered.blend_type='MULTIPLY'
        color=layered
        micro=mathnode(nt,'SUBTRACT',micro,grain.outputs['Fac'])
    ln(color.outputs[0],bs.inputs['Base Color'])
    if wood: bs.inputs['Roughness'].default_value=.48
    if grass or stone or wood or tag in ('plaster','white','paint','cream'):
        ln(node(nt,'Bump',Height=micro,Strength=.67 if grass else .42,Distance=.02 if grass else .006 if stone else .0014).outputs[0],bs.inputs['Normal'])
for key,m in materials.items():
    add_texture(key,m)

def environment():
    floor_mat=make_mat('Understory','56654a')
    add_texture('grass',floor_mat)
    me=bpy.data.meshes.new('Terrain')
    me.from_pydata([(-110,-110,-.51),(110,-110,-.51),(110,110,-.51),(-110,110,-.51)],[],[(0,1,2,3)])
    me.materials.append(floor_mat)
    make_object('Neighbouring gardens',me,context)
    place=scatter(context,make_mat)
    for i in range(33):
        x=uni(-13,-6) if i<16 else uni(23,36)
        y=uni(-40,19)
        place('Trees',(x,y,-.5),uni(.73,1.55))
        if i%2==0: place('Grove',(x+uni(-2,2),y+uni(-2,2),-.5),uni(.70,1.27))
    for i in range(17):
        x=uni(-10,27)
        y=-uni(38,47)
        place('Trees',(x,y,-.5),uni(1,1.9))
        place('Grove',(x,y,-.5),uni(.85,1.6))
    for j in range(68):
        place('Heliconia',(-uni(4,7.2),uni(-31,6),-.5),uni(1.45,3.9))
    for j in range(58):
        place('Heliconia',(uni(19.7,23.8),uni(-26,6),-.5),uni(1.9,4.2))
    for j in range(9):
        place('Trees',(uni(-10,29),uni(24,33),-.5),uni(.96,1.94))
    for x,y,s in [(-4.9,-4,1.06),(-4.2,-9,1.24),(-7.,-16,1.17),(-4.3,3,.79),
                  (20.,-14.,1.02),(22.,-25.,1.34),(23.,-3.,1.28)]:
        place('Palm',(x,y,-.48),s)
    for j in range(46):
        place('Heliconia',(uni(-11,24),uni(13,16),-.5),uni(1.6,3.7))
    for j in range(33):
        place('Trees',(uni(-20,34),uni(17,24),-.5),uni(1.,1.77))
    for j in range(70):
        place('Heliconia',(uni(-6,24),uni(-37,-31),-.5),uni(2.4,4.8))
    for j in range(46):
        place('Heliconia',(uni(-3.8,-1.7),uni(-15,3),-.5),uni(1.48,3.10))
    for j in range(36):
        place('Heliconia',(uni(17.9,19.8),uni(-33,-27),-.5),uni(1.2,3.4))
    for j in range(36):
        place('Fern',(uni(2.1,8.7),uni(6.2,7.3),-.5),uni(.30,.54))
    for x,y,dx,dy,n in [(-1.98,3.48,.205,.022,80),(-.46,.63,.21,0,21),(7.5,.55,.21,0,20),(14.29,-.13,0,-.22,63)]:
        for j in range(n):
            py = y+j*dy
            if x>11.8 and -8.75<py<-5.8: continue
            place('Fern',(x+j*dx+uni(-.1,.1),py+uni(-.12,.13),-.44),uni(.16,.46))
    for x,y in [(7.9,4.37),(13,4.59),(2.7,3.67),(1.,.72),(-1.3,2.1),(10.8,4.36),(12.8,-12.5)]:
        for j in range(5):
            place('Heliconia',(x+uni(-.56,.56),y+uni(-.3,.24),-.44),uni(.34,.98))

    # Off-site planting is visual context only, separate from the site and camera sightlines.
    for i in range(90):
        x=uni(-23,-6.6)
        y=uni(-38,22)
        place('Trees',(x,y,-.5),uni(.75,1.52))
        if i%6==0: place('Grove',(x,y,-.5),uni(.8,1.29))
    for i in range(60):
        place('Heliconia',(uni(19.75,22),uni(-32,16),-.5),uni(1.06,3.6))
    for i in range(64):
        place('Heliconia',(uni(-6,4),uni(6.05,9.7),-.5),uni(1.76,3.96))
    for i in range(52):
        place('Trees',(uni(-16,33),uni(11.52,23),-.5),uni(.83,1.17))
    for i in range(20):
        place('Grove',(uni(-10,20),uni(10.8,16),-.5),uni(.82,1.31))

    for i in range(24):
        place('Trees',(uni(-14,-4),uni(-41,-30),-.5),uni(.68,1.13))
    # Reusable lawn patches for the foreground and site, omitted from the small GLB.
    shades=[make_mat('Meadow',c,.7,True) for c in ('697644','859454','879949','566637','a4ac63')]
    turf=Patch()
    for i in range(640):
        x,y=uni(0,1),uni(0,1)
        h=uni(.019,.068)
        k=uni(0,pi*2)
        wobble=Vector((cos(k),sin(k),0))*.017
        edge=Vector((-sin(k),cos(k),0))*.006
        v=Vector((x,y,0))
        top=v+wobble+Vector((0,0,h))
        turf.strips([(v-edge,v+edge),(top-edge*.05,top+edge*.05)],rng.randrange(5))
    turfmesh=turf.build('Lawn tuft',shades)
    for x in range(-3,17):
        for y in range(1,10):
            if y<=2 and x>=4: continue
            if y<=3 and 4<=x<=7: continue
            z=-.454 if x<15 and y<4 else -.509
            make_object('Meadow',turfmesh,context,(x,y,z))
    for x in range(-1,5):
        for y in range(-21,-12):
            if x<4 and -21<=y<=-15: continue
            make_object('Meadow',turfmesh,context,(x,y,-.454))
environment()

def sky():
    sc.world=bpy.data.worlds.new("Coastal sky")
    nt=sc.world.node_tree
    p=node(nt,'TexCoord').outputs["Generated"]
    z=node(nt,'SeparateXYZ',Vector=p).outputs[2]
    blend=mathnode(nt,'MULTIPLY',z,-3.1,True)
    blend=mathnode(nt,'POWER',blend,.72)
    air=node(nt,'MixRGB',Factor=blend,Color1=(1.08,1.52,2.14,1),Color2=(.09,.365,.92,1)).outputs[0]
    shape=noise(nt,scaled(nt,p,(1,1,2.3)),4,6,.7)
    cloud=mathnode(nt,'MULTIPLY',mathnode(nt,'SUBTRACT',shape,.525),6.2,True)
    skycolor=node(nt,'MixRGB',Factor=cloud,Color1=air,Color2=(2.28,2.26,2.24,1)).outputs[0]
    bg=nt.nodes["Background"]
    nt.links.new(skycolor,bg.inputs[0])
    bg.inputs[1].default_value=.62
    light=bpy.data.lights.new('Sun','SUN')
    light.energy=5.4
    light.color=(1,.83,.63)
    light.angle=.075
    sun=make_object("Sun",light,rig,(12,12,18))
    sun.rotation_euler=Vector((-1.05,-.88,-1.26)).to_track_quat('-Z','Y').to_euler()
    return light,bg
solar,skybg=sky()
def ceiling_light(x,y,z,power,size,color=(1,.621,.33)):
    data=bpy.data.lights.new("Warm light","AREA")
    data.energy=power
    data.color=color
    data.shape='DISK'
    data.size=size
    return make_object("Warm light",data,rig,(x,-y,z))

for level in [0,1]:
    for x,y in [(2.35,2.1),(9.7,2.45),(9.55,9.3),(2.7,9.2)]:
        ceiling_light(x,y,3.0+3.3*level,65,1.9)
ceiling_light(5.89,1.14,6.23,190,1.47)
ceiling_light(5.89,4.06,9.11,90,1.2)
ceiling_light(12.72,7.22,2.735,57,1.48)
ceiling_light(11.01,7.22,2.92,64,1.0)
ceiling_light(2.4,-.83,2.94,33,1.8)
ceiling_light(2.4,-.83,6.26,33,1.8)


camera=bpy.data.cameras.new("Architecture")
cam=sc.camera=make_object("Camera",camera,rig)
camera.clip_start=.06
camera.clip_end=320
def view(eye,point,lens=32,shift=True):
    cam.location=eye
    vec=Vector(point)-cam.location
    camera.lens=lens
    camera.shift_y=0
    if shift:
        dz=vec.z
        vec.z=0
        camera.shift_y=lens/36*dz/vec.length
    cam.rotation_euler=vec.to_track_quat('-Z','Y').to_euler()

def save_render(path):
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

# Keep the pedestrian gate on a clear sightline to the east front door.
view((27.2,2.65,4.97),(6.80,-6.03,3.56),29.9)
for obj in context.objects:
    x,y,z=obj.location
    # The southeast corner cuts back diagonally. Keep the background understory
    # out of the narrow southern tip, including views into the chicken enclosure.
    if y<-29 and x<13 and obj.name.startswith('Heliconia'):
        obj.hide_render=True
    if not alternate and (x>18.7 or (y>9 and x>3)):
        obj.hide_render=True
if alternate:
    view((25.8,-38.3,42.2),(6.32,-15.95,1.46),28.2,False)
    for obj in context.objects:
        x,y,z=obj.location
        if x>18 and obj.name.startswith(('Palm','Grove')): obj.hide_render=True
        if (x>18 and y<-19 and obj.name.startswith(('Palm','Grove','Trees'))) or (x>0 and y<-36.7): obj.hide_render=True
    bpy.data.objects['Sun'].rotation_euler=Vector((-.51,.94,-1.12)).to_track_quat('-Z','Y').to_euler()
if draft:
    save_render(tmp/('back.png' if alternate else 'front.png'))
elif alternate:
    save_render(out/'Garden.png')
elif not video:
    sc.render.filepath='//Exterior.png'
    # An uncluttered, free-orbiting view when opened by a designer.
    context.hide_viewport=True
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D': continue
        space=area.spaces.active
        space.region_3d.view_perspective='PERSP'
        space.region_3d.view_location=(5.91,-5.62,3.8)
        space.region_3d.view_distance=28.5
        space.region_3d.view_rotation=Vector((-21,-6,-7.2)).to_track_quat('-Z','Y')
        space.overlay.show_overlays=False
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
    for label,eye in [('North',(5.9,22,4.56)),('South',(5.9,-34,4.56)),
                      ('East',(34,-5.75,4.56)),('West',(-24,-5.75,4.56))]:
        data=bpy.data.cameras.new(label)
        data.type='ORTHO'
        data.ortho_scale=18.4
        other=make_object(label+' elevation',data,rig,eye)
        other.rotation_euler=(Vector((5.9,-5.75,4.56))-other.location).to_track_quat('-Z','Y').to_euler()
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory=b"//"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Eden-Cottage.blend'),compress=True)
    if '--models' not in sys.argv:
        save_render(out/'Exterior.png')

else:
    import subprocess
    for obj in context.objects:
        x,y,z=obj.location
        if (y>8 and x>3) or x>18.6:
            obj.hide_render=True
    sc.render.resolution_x,sc.render.resolution_y=1024,576
    sc.cycles.samples=3
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.compression=9
    frames=tmp/'flight-R02'
    frames.mkdir(exist_ok=True)
    count=120
    for i in (range(count) if '--check' not in sys.argv else [0,1,60,119]):
        k=i/(count-1)
        k=k*.5+.25*(1-cos(pi*k))
        a=radians(47+48*k)
        d=23.45-1.65*k
        x,y=6.25+d*sin(a),-5.7+d*cos(a)
        view((x,y,5.62-2.53*k),(6.25,-5.7,3.75),28.8+2.38*k)
        path=frames/f'{i:04d}.png'
        if '--resume' not in sys.argv or not path.exists():
            save_render(path)
    if '--check' not in sys.argv:
        subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','24',
                        '-i',str(frames/'%04d.png'),'-frames:v',str(count),'-an',
                        '-pix_fmt','yuv420p','-c:v','libx264','-crf','16','-movflags','+faststart',
                        '-metadata','title=Eden Cottage R02 | East entrance and lane',str(out/'Flyby.mp4')],check=True)
