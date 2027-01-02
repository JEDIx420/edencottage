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
from render_styling import dress_rooms, vessel, soften_pillow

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
sc.cycles.samples=5 if draft else 3 if video else 18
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
    if tag in ('metal','bronze','copper','black'):
        bs.inputs['Metallic'].default_value=.58
        bs.inputs['Roughness'].default_value=.36
    if tag in ('pearl','marble','screen','mirror','solar'):
        bs.inputs['Roughness'].default_value=.22
        bs.inputs['Coat Weight'].default_value=.32
    if tag=='mirror':
        bs.inputs['Metallic'].default_value=1.
        bs.inputs['Roughness'].default_value=.04
    if leaf:
        bs.inputs['Thin Wall'].default_value=True
        bs.inputs['Transmission Weight'].default_value=.17
        bs.inputs['Specular IOR Level'].default_value=.42
    return m

materials={name:make_mat(name,rgb) for name,rgb in content['materials'].items()}
materials['mirror']=make_mat('Mirror','EEF4F5')
materials['solar']=make_mat('PV surface','203655')

def finish(o):
    """Keep visual finish variants separate from project material specifications."""
    key=o['mat']
    if o['name']=='Mirror': return materials['mirror']
    if o['name']=='PV module': return materials['solar']
    if key in ('oak','teak','walnut') and o['kind']=='box':
        # Follow the long local axis of each door, slat and plank.
        key+='.'+'xyz'[max(range(3),key=o['size'].__getitem__)]
    elif upholstered(o):
        key+='.woven'
    if key not in materials:
        materials[key]=make_mat(key,content['materials'][o['mat']])
    return materials[key]

def upholstered(o):
    return (o['category']=='furniture'
            and o['mat'] in ('fabric','pearl','sage','linen','rust','clay','sand','blue','greige','cashmere','olive')
            and any(word in o['name'].lower() for word in
                    ('seat','sofa','chair','bench','bed','cushion','rug','pillow','throw','quilt','bolster'))
            and 'art' not in o['name'].lower())

def make_object(name,data,coll,xyz=(0,0,0)):
    ob=bpy.data.objects.new(name,data)
    coll.objects.link(ob)
    ob.location=xyz
    return ob

def build(o):
    kind=o['kind']
    name=o['name']
    if kind=='ball' and name in ('Vase','Centrepiece'):
        x,y,z=o['center']
        return make_object(name,vessel(o['size'],finish(o)),layers[o['level']],(x,-y,z))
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
            if upholstered(o): soften_pillow(bm)
            for f in bm.faces: f.smooth=True
            bevel=0
        elif kind=='cyl':
            bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=.5,radius2=.5,depth=1)
            for f in bm.faces: f.smooth=len(f.verts)==4
        else: raise ValueError(kind)
        bmesh.ops.scale(bm,vec=size,verts=bm.verts)
        if kind=='box' and upholstered(o):
            # Round soft goods in the source mesh, including the mobile exports.
            bmesh.ops.bevel(bm,geom=[*bm.edges,*bm.verts],offset=min(.088,min(size)*.37),
                            segments=5,profile=.55,affect='EDGES',clamp_overlap=True)
            for face in bm.faces: face.smooth=True
            bevel=0
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob=make_object(name,me,layers[o['level']],loc)
    ob.rotation_euler.z=-radians(o.get('angle',0))
    ob.rotation_euler.x=radians(o.get('tilt',0))
    ob.data.materials.append(finish(o))
    if bevel>.0004 and o['mat']!='glass':
        b=ob.modifiers.new('Soft arris','BEVEL')
        b.width=bevel
        b.segments=2
        b.harden_normals=True
    return ob

for record in content['objects']:
    build(record)
dress_rooms(content['objects'], make_object, layers, materials)

def populate_garden():
    place=scatter(garden,make_mat)
    for plant in content.get('plants',[]):
        x,y,z,h=plant['x'],-plant['y'],plant['z'],plant['h']
        kind=plant['kind']
        if kind=='palm':
            place("Palm",(x,y,z),h/11.7)
        elif kind=='bamboo':
            place('Bamboo',(x,y,z),h)
        elif kind=='tree':
            place("Trees",(x,y,z),h/7.2)
        else:
            place("Heliconia" if kind=='tropical' else 'Fern',(x,y,z),h)
populate_garden()

def drapery():
    if content.get('curtains'):
        # Use the same tracks, sill heights and open positions as the walkthrough.
        for panel in content['curtains']:
            level=panel['level']
            top=content['heights'][level]+panel['top']
            width=panel['width']
            blind=panel['blind']
            height=.185 if blind else panel['top']-panel['bottom']
            span=width if blind else min(width*.16,.345)
            folds=max(4,round(width*2.7))
            count=1 if blind else folds*9
            for side in ([0] if blind else [-1,1]):
                patch=Patch()
                rows=[]
                for i in range(9):
                    v=i/8
                    row=[]
                    for k in range(count+1):
                        u=k/count
                        a=side*(width-span)*.5+(u-.5)*span
                        d=0 if blind else .038*sin(u*folds*pi*2+(1-v)*.33)*(1.09-.25*v)
                        x,y=(a,d) if panel['horizontal'] else (-d,a)
                        row.append((x,y,-height*(1-v)))
                    rows.append(row)
                patch.strips(rows,0)
                make_object('Blackout curtain',patch.build('Fabric',[materials['drape']]),
                            layers[level],(panel['x'],-panel['y'],top))
        return
    linen=make_mat("Voile","F7EFE0",.85)
    bs=linen.node_tree.nodes['Principled BSDF']
    bs.inputs['Sheen Weight'].default_value=.34
    bs.inputs['Alpha'].default_value=.82
    for wall in content['walls']:
        level=wall['level']
        x0,y0=wall['a']
        if level not in (0,1) or y0!=wall['b'][1]: continue
        north=y0<.2
        south=level==1 and y0>11
        if not (north or south): continue
        for op in wall['openings']:
            if op['kind'] not in ('window','slider') or op['w']<2.5: continue
            start=x0+op['start']
            end=start+op['w']
            amount=min(.57,op['w']*.17)
            center=y0+(.208 if north else -.208)
            # The office has a desk and roller blind at the window.
            if any(o['name']=='Blackout blind' and o['level']==level
                   and start<o['center'][0]<end and abs(o['center'][1]-center)<.38
                   for o in content['objects']): continue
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
                        y=-center-.046*sin(phase)-.012*sin(phase*2+.41*h)
                        z=content['heights'][level]+.09+2.66*h+.014*sin(phase+.59)*(1-h)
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
    if tag in ('glow','mirror','screen'): return
    if tag=='solar':
        # Illustrative cell pattern, independent of a specific manufacturer.
        coords=node(nt,'TexCoord').outputs['Generated']
        grid=node(nt,'TexBrick',Vector=coords,Color1=srgb('#162D48'),Color2=srgb('#233E5D'),
                  Mortar=srgb('#899EAC'),Scale=1,Mortar_Size=.0011,Mortar_Smooth=.0007,
                  Brick_Width=1/12,Row_Height=1/6)
        grid.offset=0
        ln(grid.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value=.24
        return
    if tag.endswith('.woven'):
        # Slightly mottled yarn and soft grazing highlights for upholstery.
        coords=node(nt,'TexCoord').outputs['Object']
        variation=noise(nt,coords,8,3,.57)
        weave=noise(nt,scaled(nt,coords,(1.,.65,1.)),265,2,.57)
        rgb=tuple(m.diffuse_color)
        pigment=node(nt,'MixRGB',Factor=variation,Color1=mult(rgb,.73),Color2=mult(rgb,1.09))
        ln(pigment.outputs[0],bs.inputs['Base Color'])
        ln(node(nt,'Bump',Height=weave,Strength=.32,Distance=.00065).outputs[0],bs.inputs['Normal'])
        bs.inputs['Sheen Weight'].default_value=.26
        bs.inputs['Roughness'].default_value=.82
        return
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
    wood=any(k in tag for k in ['oak','teak','walnut','wood','timber','slat'])
    grass=tag in ('grass','lawn','hedge','soil','green')
    stone=any(k in tag for k in ['stone','slate','granite','laterite','concrete','rock','tile','pav','drive','road','gravel','asphalt'])
    if wood:
        rgb=mult(rgb,.85)
        scale=[5.6,5.6,5.6]
        scale['xyz'.index(tag[-1]) if tag[-1] in 'xyz' else 2]=.31
        pos=scaled(nt,node(nt,'TexCoord').outputs['Object'],tuple(scale))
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
ceiling_light(5.68,4.03,2.91,82,1.5,(1,.84,.58))
ceiling_light(5.89,4.06,9.11,90,1.2)
ceiling_light(12.72,7.22,2.735,57,1.48)
ceiling_light(11.01,7.22,2.92,64,1.0)
ceiling_light(2.4,-.83,2.94,33,1.8)
ceiling_light(2.4,-.83,6.26,33,1.8)


camera=bpy.data.cameras.new("Architecture")
cam=sc.camera=make_object("Camera",camera,rig)
camera.clip_start=.06
camera.clip_end=320
def view(eye,point,lens=32,shift=True,cam=cam):
    camera=cam.data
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
    # Persist the family viewpoints so designers can adjust and re-render them.
    family=new_collection('08 / Family viewpoints')
    def room_view(label,eye,target,focal,sun,verticals=False):
        data=camera.copy()
        data.name='View / '+label
        data.display_size=.19
        other=make_object('View / '+label,data,family,eye)
        view(eye,target,focal,verticals,other)
        other['sun_direction']=sun
    room_view('Entrance',(21.6,-7.22,1.43),(12.25,-7.22,1.63),33,(-.84,-.57,-1.16),True)
    room_view('Pond-and-coop',(9.97,-19.82,6.85),(5.9,-27.64,.21),27.2,(-.60,-.94,-1.65))
    room_view('Roof',(13.7,10.7,21.9),(5.86,-5.63,7.54),36,(-.68,1.02,-1.48))

    # Use each promoted model's own position and line of sight.
    viewpoints={v['name']:v for v in content['views']}
    def room_shot(label,name,focal,sun):
        shot=viewpoints[name]
        def point(x,y,z):return (x,-y,z)
        room_view(label,point(*shot['eye']),point(*shot['target']),focal,sun,True)
    room_shot('Lounge','Sky lounge',18.,(.38,1.1,-.83))
    room_shot('Living','Living',17.2,(-.75,-.85,-1.04))
    room_shot('Music','Music nook',16.0,(.12,-1.1,-1.14))
    room_shot('Dining','Dining',17.,(-.31,1.16,-.98))
    room_shot('Bedroom','Bedroom 3',16.8,(.47,1.1,-1.02))
    room_shot('Office','Office / theatre',17.,(-.86,.78,-1.15))
    room_shot('Kitchen','Kitchen',16.8,(.35,1.15,-1.1))
    room_shot('Master','Master bedroom',17.5,(.6,-.80,-1.1))
    room_shot('North-courtyard','North courtyard',18.4,(-.86,-1.08,-1.15))
    room_shot('South-courtyard','South courtyard',18.,(-.24,.84,-1.12))

    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory=b"//"
    sc['design_revision']=content['revision']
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
    frames=tmp/('flight-'+content['revision'])
    frames.mkdir(exist_ok=True)
    count=120
    for i in (range(count) if '--check' not in sys.argv else [0,1,60,119]):
        k=i/(count-1)
        k=k*.5+.25*(1-cos(pi*k))
        a=radians(120-35*k)
        d=23.45-2.2*k
        x,y=6.25+d*sin(a),-5.7+d*cos(a)
        view((x,y,3.2+18*(1-k)**1.5),(6.25,-5.7,3.65),28.4+.6*k,False)
        path=frames/f'{i:04d}.png'
        if '--resume' not in sys.argv or not path.exists():
            save_render(path)
    if '--check' not in sys.argv:
        subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','24',
                        '-i',str(frames/'%04d.png'),'-frames:v',str(count),'-an',
                        '-pix_fmt','yuv420p','-c:v','libx264','-crf','16','-movflags','+faststart',
                        '-metadata',f"title=Eden Cottage {content['revision']} | Terrace to east gate",str(out/'Flyby.mp4')],check=True)
