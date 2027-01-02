"""Build the current architectural coordination IFC from the shared metric scene.

The plan origin is the northwest slab corner, +X east and +Y north. The IFC
project uses millimetres. The scene uses metres and +Y south. This file models
the building, entry, carport and selected external works for coordination.
"""
from collections import Counter, defaultdict
from apertures import host_cut
import json
from math import cos, radians, sin
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.shape as shape
import ifcopenshell.validate
import numpy as np
from ifcopenshell.api import aggregate, context, feature, geometry, project, root, spatial, style, unit

OUT = Path(__file__).resolve().parents[1] / 'output/house'
TARGET = OUT / 'Eden-Cottage.ifc'
S = json.loads((OUT / 'scene.json').read_text())
revision = S['revision']
courtyard = 'courts' in S['site']
prefix = 'V-WALL-' if courtyard else 'WALL-'
F = project.create_file(version='IFC4')
F.header.file_name.name = TARGET.name
F.header.file_name.author = ('Eden Cottage',)
F.header.file_name.organization = ('Eden Cottage',)
F.header.file_name.authorization = f'{revision} concept only. Not for construction.'
counts = Counter()
bounds = {}
volumes = {}
curved = set()


def product(cls, name, typ=None, key=None):
    obj = root.create_entity(F, cls, name=name, predefined_type=typ)
    # Stable IDs for regenerated elements with the same design key.
    counts[(cls, name)] += 1
    key = key or f'{name}-{counts[(cls, name)]}'
    # Preserve the project identity. Never pair the same ordinal wall in two
    # unrelated layouts during a model diff.
    layout = 'courtyard/' if courtyard else ''
    uid = uuid5(NAMESPACE_URL, f'eden-cottage/{layout}{cls}/{key}')
    obj.GlobalId = ifcopenshell.guid.compress(uid.hex)
    return obj


project_obj = product('IfcProject', f'Eden Cottage | {revision} | Concept only')
project_obj.Description = ('Coordination model. Local datum and assumed levels. Appearance colours only. '
                           'No specified assemblies, structural sizing or reinforcement. Not for construction.')
project_obj.GlobalId = '2K0zM2up9NuvXjtLgoACp2'  # Permanent project identity across issues.
unit.assign_unit(F)
model = context.add_context(F, context_type='Model')
body = context.add_context(F, context_type='Model', context_identifier='Body',
                           target_view='MODEL_VIEW', parent=model)
axis = context.add_context(F, context_type='Model', context_identifier='Axis',
                           target_view='GRAPH_VIEW', parent=model)
site = product('IfcSite', 'Thirumala, Thiruvananthapuram')
building = product('IfcBuilding', 'Eden Cottage')
storeys = [product('IfcBuildingStorey', name) for name in ('Ground floor', 'First floor', 'Roof terrace')]
for parent, obj, z in [(project_obj, site, 0), (site, building, 0), *[
        (building, obj, S['heights'][i]) for i, obj in enumerate(storeys)]]:
    aggregate.assign_object(F, products=[obj], relating_object=parent)
    mat = np.eye(4)
    mat[2, 3] = z
    geometry.edit_object_placement(F, product=obj, matrix=mat)
    if obj.is_a('IfcBuildingStorey'):
        obj.Elevation = float(z*1000)

styles = {}
for name, hexval in S['materials'].items():
    rgb = [int(hexval[i:i+2], 16) / 255 for i in (1,3,5)]
    styles[name] = style.add_style(F, name=name)
    style.add_surface_style(F, style=styles[name], attributes={
        'SurfaceColour': dict(zip(('Red','Green','Blue'), rgb)),
        'Transparency': {'glass':.72, 'frost':.37}.get(name,0.)})


def rotation(deg):
    a = radians(deg)
    return np.array([[cos(a),-sin(a),0], [sin(a),cos(a),0], [0,0,1]], float)


def xyz(part):
    return np.array(part['center']) * (1,-1,1)


def measured(obj, **quantities):
    """Embed net geometric quantities, using project units (mm, m² and m³)."""
    name='Qto_'+obj.is_a()[3:]+'BaseQuantities'
    key=obj.GlobalId+'-'+name
    rows=[]
    for label, value in quantities.items():
        kind='Area' if label.endswith('Area') else 'Volume' if label.endswith('Volume') else 'Length'
        rows.append(F.create_entity('IfcQuantity'+kind,label,None,None,
                                    round(float(value)*(1000 if kind=='Length' else 1),8),None))
    qto=product('IfcElementQuantity',name,key=key)
    qto.MethodOfMeasurement='BaseQuantities'
    qto.Description=('Individual concept geometry. Openings deducted from net values. '
                     'Junctions between elements are not deducted. No wastage or material allowances.')
    qto.Quantities=rows
    rel=product('IfcRelDefinesByProperties',name,key=key)
    rel.RelatedObjects=[obj]
    rel.RelatingPropertyDefinition=qto
    volumes[obj.GlobalId]=quantities['NetVolume']


def create(cls, name, level, parts, typ=None, origin=None, angle=0,
           parent=None, hole_in=None, key=None):
    """Use the same world boxes as the scene, expressed in product-local space."""
    el = product(cls, name, typ, key)
    if parent is not None:
        aggregate.assign_object(F, products=[el], relating_object=parent)
    elif hole_in is None:
        spatial.assign_container(F, products=[el], relating_structure=site if level == -1 else storeys[level])
    mat = np.eye(4)
    mat[:3,:3] = R = rotation(angle)
    if origin is None:
        origin = xyz(parts[0]) - np.array((0,0,parts[0]['size'][2]/2))
    mat[:3,3] = origin
    geometry.edit_object_placement(F, product=el, matrix=mat)
    if hole_in is not None:
        feature.add_feature(F, feature=el, element=hole_in)
    if not parts:
        return el
    solids, colors, ext = [], [], []
    for o in parts:
        assert o['kind'] in ('box','cyl'), o
        width, depth, height = (float(v*1000) for v in o['size'])
        center = xyz(o)
        # Positive local X tilt lowers the southern edge of a south-facing panel.
        t=radians(o.get('tilt',0))
        basis = rotation(-o.get('angle',0)) @ np.array(
            [[1,0,0], [0,cos(t),-sin(t)], [0,sin(t),cos(t)]])
        half = np.abs(basis) @ np.array(o['size']) * .5
        ext.extend([center-half, center+half])
        pos = 1000 * (R.T @ (center-origin))
        normal = R.T @ basis[:,2]
        pos -= normal*height/2
        ref = R.T @ basis[:,0]
        location = F.createIfcAxis2Placement3D(
            F.createIfcCartesianPoint(pos.tolist()), F.createIfcDirection(normal.tolist()),
            F.createIfcDirection(ref.tolist()))
        if o['kind']=='cyl':
            curved.add(el.GlobalId)
            assert abs(width-depth)<1e-4, o
            profile = F.createIfcCircleProfileDef('AREA', None, None, width/2)
        else:
            profile = F.createIfcRectangleProfileDef('AREA', None, None, width, depth)
        solid = F.createIfcExtrudedAreaSolid(profile, location, F.createIfcDirection((0.,0.,1.)), height)
        solids.append(solid)
        colors.append(styles[o['mat']])
    rep = F.createIfcShapeRepresentation(body, 'Body', 'SweptSolid', solids)
    geometry.assign_representation(F, product=el, representation=rep)
    style.assign_representation_styles(F, shape_representation=rep, styles=colors)
    bounds[el.GlobalId] = (np.min(ext,axis=0),np.max(ext,axis=0))
    if cls=='IfcSlab' and len(parts)==1 and parts[0]['kind']=='box':
        x,y,z=parts[0]['size']
        measured(el,Width=z,GrossArea=x*y,NetArea=x*y,GrossVolume=x*y*z,NetVolume=x*y*z)
    return el


def window_parts():
    # Each assembly in the scene starts with two reveals and a transom.
    batches=[]
    previous=None
    for p in S['objects']:
        # Vincy swing doors have fixed frames in the detail layer. Locksets
        # are appended after the room geometry and share the leaf hinge ID.
        if p['name'] in ('Lockset','Lock bolt','Lock shield'):
            continue
        if p['name'] not in ('Reveal','Transom') and (
                p['category'] not in ('door','window') or p['name']=='Vent rail'):
            continue
        if p['name']=='Reveal' and previous!='Reveal':
            batches.append([])
        batches[-1].append(p)
        previous=p['name']
    if courtyard:
        doors = {o['hinge']:parts for parts in batches for o in parts if o['name']=='Door leaf'}
        for o in S['objects']:
            if o['name'] in ('Lockset','Lock bolt','Lock shield'):
                doors[o['hinge']].append(o)
    return batches


def walls():
    batches=iter(window_parts())
    tags={}
    doors=0
    for i,w in enumerate(S['walls'],1):
        x,y=w['a']
        X,Y=w['b']
        level=w['level']
        z=S['heights'][level]
        vertical=X==x
        length,t,height=X-x+Y-y,w['t'],w['height']
        angle=-90 if vertical else 0
        start=np.array([x,-y,z])
        tangent=rotation(angle)[:,0]
        def part(a,b,s,h,thick):
            return dict(kind='box', center=[x if vertical else x+(a+b)/2,
                                            y+(a+b)/2 if vertical else y, z+s+h/2],
                        size=[thick,b-a,h] if vertical else [b-a,thick,h], mat=w['mat'])
        host=create('IfcWall',f'Wall {i:02d}',level,[part(0,length,0,height,t)],
                    'STANDARD',start,angle)
        host.Tag=f'{prefix}{i:02d}'
        curve=geometry.add_axis_representation(F,context=axis,axis=((0.,0.),(float(length),0.)))
        geometry.assign_representation(F,product=host,representation=curve)
        net=length*height
        for j,op in enumerate(w['openings'],1):
            a,width,s,h=(op[k] for k in ('start','w','sill','h'))
            b=a+width
            cut_h, cut_sill=host_cut(S,w,op)
            net-=width*cut_h
            void=part(a,b,cut_sill,cut_h,t+.04)
            lower=start+(0,0,s)
            cut=create('IfcOpeningElement',f'Opening {i:02d}.{j}',level,[void],'OPENING',
                       start+(0,0,cut_sill)+tangent*a,angle,hole_in=host)
            if a==0 and np.isclose(b,length) and cut_sill==0:
                # The full-width, floor-height slider leaves only a header.
                bounds[host.GlobalId][0][2]=z+cut_h
            kind=op['kind']
            if kind=='gap':
                continue
            pieces=next(batches)
            # Doors open towards local +Y. A reverse swing flips both local axes.
            reverse=kind=='door' and (op['swing']<0 if vertical else op['swing']>0)
            if kind=='door':
                doors+=1
                tag=f'D{doors:02d}'
            else:
                dims=(kind, round(width*1000),round(h*1000),round(s*1000))
                if dims not in tags:
                    tags[dims]=('S' if kind=='slider' else 'W')+str(1+sum(k[0]==kind for k in tags))
                tag=tags[dims]
            is_door=kind!='window'
            # The frame centreline moves through the thickness of the bay
            # while the cut remains in the main facade.
            shift=np.zeros(3)
            if not np.isclose(cut_sill,s):
                assert kind=='window'
                normal=int(not vertical)
                shift[normal]=xyz(pieces[0])[normal]-start[normal]
            fill=create('IfcDoor' if is_door else 'IfcWindow',f'{tag} | {kind.capitalize()}',
                        level,pieces,'DOOR' if is_door else 'WINDOW',lower+shift+tangent*(b if reverse else a),
                        angle+(180 if reverse else 0),key=f'fill-{i}-{j}')
            fill.Tag=tag
            if np.linalg.norm(shift)>0:
                fill.Description=(f'Projected bay. Frame sill {s*1000:g} mm, '
                                  f'masonry sill {cut_sill*1000:g} mm.')
            if kind=='door' and level==0 and vertical and x>S['width']/2 and (
                    not courtyard or np.isclose(y+(a+b)/2,S['site']['entryAxis'])):
                fill.Name=f'{tag} | Main entrance on east lane'
            if revision=='V04' and vertical:
                if kind=='door' and level==0 and np.isclose(x,t/2):
                    fill.Name=f'{tag} | Utility to west yard'
                    fill.Description='Inward swing to the laundry. Open steps on the yard side.'
                if kind=='slider' and level==1 and np.isclose(x,S['width']-t/2):
                    fill.Name=f'{tag} | Guarded east slider'
                    fill.Description='Fixed external guard. No balcony beyond this opening.'
            fill.OverallWidth,fill.OverallHeight=float(1000*width),float(1000*h)
            if kind=='door':
                left=(op['hinge']=='start')!=reverse
                fill.OperationType='SINGLE_SWING_LEFT' if left else 'SINGLE_SWING_RIGHT'
            elif kind=='slider':
                if any(p.get('slide') for p in pieces):
                    fill.Name=f'{tag} | Kitchen / dining telescopic partition'
                    fill.OperationType='SLIDING_TO_LEFT'
                else:
                    fill.OperationType='NOTDEFINED' if courtyard else 'SLIDING_TO_RIGHT'
            else:
                count=1+sum(p['name']=='Mullion' for p in pieces)
                fill.PartitioningType={1:'SINGLE_PANEL',2:'DOUBLE_PANEL_VERTICAL',
                                       3:'TRIPLE_PANEL_VERTICAL'}.get(count,'NOTDEFINED')
            feature.add_filling(F,opening=cut,element=fill)
            lo,hi=bounds[fill.GlobalId]
            along=int(vertical)
            assert np.allclose(hi-lo,[t if vertical else width,width if vertical else t,h],atol=.1), (tag, hi-lo, t, width, h)
            assert np.isclose(hi[along]-lo[along],width) and np.isclose(hi[2]-lo[2],h)
            expected=xyz(part(a,b,s,h,t))+shift
            # Hardware can project different distances on each side.
            assert np.allclose((lo+hi)[[along,2]]/2,expected[[along,2]],atol=.00002), (tag,lo,hi,expected)
            frame=next(p for p in pieces if p['name']=='Transom')
            assert np.isclose(xyz(frame)[1-along],expected[1-along]), (tag,frame,expected)
        measured(host,Length=length,Width=t,Height=height,GrossSideArea=length*height,
                 NetSideArea=net,GrossVolume=length*height*t,NetVolume=net*t)
    assert next(batches,None) is None


def stairs():
    st=S['stair']
    x,y=st['x'],st['y']
    for level in (0,1):
        z=S['heights'][level]
        parts=[o for o in S['objects'] if o['category']=='stair' and o['level']==level]
        stair=create('IfcStair',f'Stair {level+1}',level,[],'HALF_TURN_STAIR',
                     origin=(x,-y,z))
        landing=[p for p in parts if p['name']=='Half landing']
        create('IfcSlab',f'Half landing {level+1}',level,landing,'LANDING',parent=stair)
        # A return flight starts one landing above its first flight.
        # Sort by elevation so both plan orientations use the same logic.
        names=('South flight','North return') if st.get('alongX') else ('West flight','East return')
        half_height=(z+S['heights'][level+1])/2
        for idx,label in enumerate(names):
            items=[o for o in parts if o['name']!='Half landing'
                   and int(o['center'][2]>half_height)==idx]
            n=sum(o['name']=='Stair tread' for o in items)
            assert n==st['treads']
            name=f'Stair {level+1} / {label}'
            flight=create('IfcStairFlight',name,level,items,'STRAIGHT',parent=stair)
            flight.NumberOfRisers=n+1
            flight.NumberOfTreads=n
            flight.RiserHeight=1000*(S['heights'][level+1]-z)/(2*n+2)
            flight.TreadLength=1000*st['run']/n


def envelope():
    special={
        'Stair pavilion roof':('IfcSlab','ROOF'), 'Carport roof':('IfcSlab','ROOF'),
        'Portal pier':('IfcColumn','PILASTER'), 'Portal head':('IfcBeam','LINTEL'),
        'Screen pier':('IfcColumn','PILASTER'), 'Screen head':('IfcBeam','LINTEL'),
        'Entrance hood':('IfcSlab','ROOF'),
        'Utility tread':('IfcSlab','LANDING'),
        'Porch downlight':('IfcLightFixture','POINTSOURCE'),
        'Step light':('IfcLightFixture','DIRECTIONSOURCE'),
        'Canopy downlight':('IfcLightFixture','POINTSOURCE'),
        'Canopy light':('IfcLightFixture','DIRECTIONSOURCE'),
        'Portal trim':('IfcCovering','CLADDING'),
        'Foyer stone':('IfcCovering','FLOORING'), 'Foyer inlay':('IfcCovering','FLOORING'),
        'Carport post':('IfcColumn','COLUMN'), 'Carport beam':('IfcBeam','BEAM'),
        'Pergola girder':('IfcBeam','BEAM'), 'Pergola post':('IfcMember','POST'),
        'South sitting step':('IfcSlab','LANDING'), 'Deck':('IfcCovering','FLOORING'),
        'Porch tread':('IfcSlab','LANDING'), 'Garden tread':('IfcSlab','LANDING'),
        'Raised plinth':('IfcBuildingElementProxy','ELEMENT'), 'Floor slab':('IfcSlab','FLOOR'),
        'Porte cochere roof':('IfcSlab','ROOF'), 'Planter':('IfcBuildingElementProxy','ELEMENT')}
    special.update({
        'Court canopy':('IfcSlab','ROOF'), 'Courtyard post':('IfcMember','POST'),
        'Court slab':('IfcCovering','FLOORING'), 'Drying slab':('IfcCovering','FLOORING'),
        'Court foundation':('IfcBuildingElementProxy','ELEMENT'),
        'Bamboo bed':('IfcBuildingElementProxy','ELEMENT'),
        'Drying post':('IfcMember','POST'),
    })
    for trim in ('Foyer infill', 'Stair infill', 'Spine infill'):
        special[trim]=('IfcBuildingElementProxy','ELEMENT')
    omitted={'Bamboo node','Pot','Light strip','Entry lamp','Glow line','Deck joint','Garden bed','Parking light'}
    groups=defaultdict(list)
    for o in S['objects']:
        cat,name=o['category'],o['name']
        if name in ('Reveal','Transom'):
            continue
        if name in ('Bay box','Bay cheek','Window backing','Recess lining','Window reveal','Head trim'):
            groups[(o['level'],'IfcCovering','CLADDING',name)].append(o)
            continue
        if name in ('Rack arm','Rack drop','Clothes line') and S['site'].get('utilitySteps'):
            groups[(o['level'],'IfcFurniture','NOTDEFINED','Utility drying rack')].append(o)
            continue
        if name in ('Vent rail','Fixed pane rail'):
            groups[(o['level'],'IfcMember','MULLION',name)].append(o)
            continue
        if name=='PV module':
            module=create('IfcSolarDevice',name,2,[o],'SOLARPANEL')
            module.Tag=f"PV-{counts[('IfcSolarDevice', name)]:02d}"
            module.Description=(f"Concept footprint at {o.get('tilt',0):g} degree tilt. "
                                f"Reference {S['solar']['reference']}, {S['solar']['ratedW']} Wp. "
                                'Verify module selection, mounting, shadows and electrical design.')
            continue
        if name in ('PV cell line','PV edge'): continue  # visual pattern only
        if cat=='solar':
            groups[(2,'IfcMember','NOTDEFINED',name)].append(o)
            continue
        if name in omitted or (cat not in ('slab','roof','rail','detail','canopy') and name not in ('Court jali','Porch downlight')):
            continue
        level=min(2,o['level'])
        if name in special:
            cls,typ=special[name]
            create(cls,name,level,[o],typ)
            continue
        if cat=='rail':
            cls='IfcRailing'
            typ='HANDRAIL' if 'grip' in name or name=='Handrail' else 'GUARDRAIL'
        elif name in ('Garden stone','Limestone step','Deck board','Balcony finish','Approach stone','Entry path'):
            cls,typ='IfcCovering','FLOORING'
        elif name in ('Roof edge','Fascia','Stone facing','Timber lining','Stair lining','Loggia lining'):
            cls,typ='IfcCovering','CLADDING'
        elif name in ('Frame','Nook back','Nook end','Court plinth','Herb trough','Office return','Office sill',
                      'Loggia return','Loggia lintel','Loggia sill','Drying rail','Clothes line','Blackout track'):
            cls,typ='IfcBuildingElementProxy','ELEMENT'
        elif 'soffit' in name.lower():
            cls,typ='IfcCovering','CEILING'
        else:
            cls,typ='IfcShadingDevice','SHUTTER' if name=='West shutter' else 'NOTDEFINED'
        groups[(level,cls,typ,name)].append(o)
    for (level,cls,typ,name),parts in groups.items():
        create(cls,name,level,parts,typ)


def site_elements():
    """Site-level assemblies stay distinct from the three building storeys."""
    models = {
        'Compound jali': ('IfcShadingDevice','NOTDEFINED'),
        'Privacy panel': ('IfcPlate','SHEET'),
        'Gate canopy': ('IfcSlab','ROOF'),
        'Gate lining': ('IfcCovering','CEILING'),
        'Sconce': ('IfcLightFixture','DIRECTIONSOURCE'),
        'Wall light': ('IfcLightFixture','DIRECTIONSOURCE'),
        'Entry spot': ('IfcLightFixture','DIRECTIONSOURCE'),
        'Compound cap': ('IfcCovering', 'CLADDING'),
        'Compound plinth': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Compound sill': ('IfcCovering', 'CLADDING'),
        'Pier cap': ('IfcCovering', 'CLADDING'),
        'Gate cap': ('IfcCovering', 'CLADDING'),
        'Gate track': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Gate trim': ('IfcCovering', 'CLADDING'),
        'Entry call panel': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Garden path': ('IfcCovering', 'FLOORING'),
        'Garden flag': ('IfcCovering', 'FLOORING'),
        'Compound slat': ('IfcRailing', 'GUARDRAIL'),
        'Compound pier': ('IfcColumn', 'COLUMN'),
        'Gate pier': ('IfcColumn', 'COLUMN'),
        'Pedestrian gate': ('IfcDoor', 'GATE'),
        'Vehicle gate': ('IfcDoor', 'GATE'),
        'Buried tank': ('IfcTank', 'STORAGE'),
        'Tank cover': ('IfcPlate', 'SHEET'),
        'Tank collar': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Tank hatch': ('IfcPlate', 'SHEET'),
        'Tank service pad': ('IfcCovering','FLOORING'),
        'Tank vent': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Vent cover': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Access lid': ('IfcPlate','SHEET'),
        'Chicken run': ('IfcCovering', 'FLOORING'),
        'Run post': ('IfcMember', 'POST'),
        'Run rail': ('IfcMember', 'MEMBER'),
        'Run mesh': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Overhead mesh': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Coop': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Coop post': ('IfcMember', 'POST'),
        'Coop ramp': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Coop rung': ('IfcMember', 'MEMBER'),
        'Coop roof': ('IfcSlab', 'ROOF'),
        'Coop eaves': ('IfcCovering', 'CLADDING'),
        'Run door': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Run shade': ('IfcShadingDevice','AWNING'),
        'Shade support': ('IfcMember','MEMBER'),
        'Coop grille': ('IfcBuildingElementProxy','ELEMENT'),
        'Coop roof seam': ('IfcCovering','ROOFING'),
        'Coop trim': ('IfcCovering','CLADDING'),
        'Coop lintel': ('IfcBeam','LINTEL'),
        'Coop opening': ('IfcBuildingElementProxy','ELEMENT'),
        'Coop window': ('IfcBuildingElementProxy','ELEMENT'),
        'Garden bench': ('IfcFurniture','NOTDEFINED'),
        'Pond base': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Pond edge': ('IfcCovering', 'CLADDING'),
        'Pond post': ('IfcMember', 'POST'),
        'Pond frame': ('IfcRailing', 'GUARDRAIL'),
        'Pond': ('IfcBuildingElementProxy', 'ELEMENT'),
        'Pond guard': ('IfcRailing', 'GUARDRAIL'),
        'Entry path': ('IfcCovering', 'FLOORING'),
        'Entry forecourt': ('IfcCovering', 'FLOORING'),
        'Entry landing': ('IfcCovering', 'FLOORING'),
        'Side path': ('IfcCovering', 'FLOORING'),
        'Stepping stone': ('IfcCovering', 'FLOORING'),
        'Drive apron': ('IfcCovering', 'FLOORING'),
        'Patio': ('IfcCovering', 'FLOORING'),
    }
    for name in ('Gate lever','Gate pull','Gate motor','Gate sensor','Parcel panel','Parcel rib',
                 'Parcel box','Delivery hatch','Delivery flap','Drop grip','Letter slot','Collection door',
                 'Collection lock','Intercom','Call panel','Call switch'):
        models[name]=('IfcBuildingElementProxy','ELEMENT')
    groups = defaultdict(list)
    for part in S['objects']:
        if part['level'] != -1:
            continue
        name = part['name']
        if name == 'Compound wall':
            wall = create('IfcWall', name, -1, [part], 'SOLIDWALL', angle=-part.get('angle',0))
            wall.Tag = f"BOUNDARY-{counts[('IfcWall', name)]:02d}"
        elif name in models:
            groups[name].append(part)
    for name, parts in groups.items():
        cls, kind = models[name]
        if kind == 'GATE':
            walk = name == 'Pedestrian gate'
            gate = S['site']['pedestrianGate' if walk else 'vehicleGate']
            a,b=gate[1],gate[3]
            if walk and 'walkGate' in S['site']:
                a,b=S['site']['walkGate']
            # For the east entrance, local +Y is west (inward) and +X north.
            # The left jamb holds the pedestrian hinge when viewed from the road.
            origin=[parts[0]['center'][0],-b,min(p['center'][2]-p['size'][2]/2 for p in parts)]
            obj=create(cls,name,-1,parts,kind,origin=origin,angle=90)
            obj.OverallWidth = round((b-a)*1000,2)
            lo,hi = bounds[obj.GlobalId]
            obj.OverallHeight = round((hi[2]-lo[2])*1000,2)
            if walk and 'walkGate' in S['site']:
                obj.OperationType='SINGLE_SWING_LEFT'
                obj.Description='Opening width excludes the parcel panel. Verify clear passage at installation.'
            else:
                obj.OperationType='DOUBLE_DOOR_SLIDING'
            continue
        obj = create(cls,name,-1,parts,kind)
        if name == 'Buried tank':
            obj.Name = 'Underground water tank | Space allowance'
            obj.Description = 'Indicative envelope only. Capacity, installation and construction to be designed.'
            if S['site'].get('rainReserveLitres'):
                obj.Description += f" Include a separate {S['site']['rainReserveLitres']:,} L rainwater allowance within this envelope. Verify usable volume."
        elif name == 'Pond':
            obj.Description = 'Indicative pond footprint and finishes. Liner and services not designed.'
        elif name == 'Coop':
            obj.Name = 'Chicken coop'
    assert {'Pedestrian gate','Vehicle gate','Buried tank','Tank hatch','Pond','Pond guard',
            'Coop','Chicken run'}.issubset(groups), groups.keys()


def validate(path):
    saved=ifcopenshell.open(str(path))
    log=ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(saved,log)
    assert not log.statements,log.statements[:2]
    n=sum(len(w['openings']) for w in S['walls'])
    assert len(saved.by_type('IfcRelVoidsElement'))==n
    assert len(saved.by_type('IfcRelFillsElement'))==len(window_parts())
    all_walls=saved.by_type('IfcWall')
    assert len([w for w in all_walls if w.Tag.startswith(prefix)])==len(S['walls'])
    assert any(w.Tag.startswith('BOUNDARY-') for w in all_walls)
    assert len([d for d in saved.by_type('IfcDoor') if d.PredefinedType=='GATE'])==2
    if revision=='V04':
        for label,count in [('Main entrance on east lane',1),('Utility to west yard',1),('Guarded east slider',2)]:
            assert sum(d.Name.endswith(label) for d in saved.by_type('IfcDoor'))==count
        assert sum(s.Name=='Utility tread' for s in saved.by_type('IfcSlab'))==len(S['site']['utilitySteps'])
        rack,=[s for s in saved.by_type('IfcFurniture') if s.Name=='Utility drying rack']
        assert len(rack.Representation.Representations[0].Items)==11
        assert not any(s.Name in ('Drying slab','Loggia return') for s in saved.by_type('IfcElement'))
    assert len(saved.by_type('IfcTank'))==1
    panels=saved.by_type('IfcSolarDevice')
    assert len(panels)==sum(o['name']=='PV module' for o in S['objects'])
    assert all(o.PredefinedType=='SOLARPANEL' for o in panels)
    assert len(saved.by_type('IfcStairFlight'))==4
    assert len(saved.by_type('IfcBuildingStorey'))==3
    settings=ifcopenshell.geom.settings()
    settings.set(settings.USE_WORLD_COORDS,True)
    settings.set(settings.MESHER_LINEAR_DEFLECTION,.0001)
    for uid,(lo,hi) in bounds.items():
        obj=saved.by_guid(uid)
        mesh=ifcopenshell.geom.create_shape(settings,obj)
        pts=shape.get_vertices(mesh.geometry)
        # Circular tessellations can fall just inside the analytical profile.
        tolerance=.00012 if uid in curved else .00002
        assert np.allclose([pts.min(axis=0),pts.max(axis=0)],[lo,hi],atol=tolerance), obj
        if uid in volumes:
            assert np.isclose(shape.get_volume(mesh.geometry),volumes[uid],atol=1e-6),obj
            qto=[v.RelatingPropertyDefinition for v in obj.IsDefinedBy
                 if v.RelatingPropertyDefinition.is_a('IfcElementQuantity')]
            assert len(qto)==1
            net,=[v.VolumeValue for v in qto[0].Quantities if v.Name=='NetVolume']
            assert np.isclose(net,volumes[uid],atol=1e-8),obj
    print('Validated IFC4 schema and world bounds for',len(bounds),'represented objects.')
    print('Verified',len(volumes),'wall and slab volumes after subtracting',n,'openings.')
    print('PV modules:',len(panels))
    print(Counter(o.is_a() for o in saved.by_type('IfcBuildingElement')))


if __name__=='__main__':
    walls()
    stairs()
    envelope()
    site_elements()
    draft = TARGET.with_suffix('.staged.ifc')
    F.write(str(draft))
    validate(draft)
    draft.replace(TARGET)
