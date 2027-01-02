"""Reconcile the concept schedule to IFC quantities and exact source geometry."""
import csv, json, math
from apertures import host_cut
from pathlib import Path
from collections import Counter, defaultdict
from shapely import box, Polygon, LineString, union_all
import ifcopenshell

root=Path(__file__).resolve().parents[1]
out=root/'output/house'
data=json.loads((out/'scene.json').read_text())
revision=data['revision']
courtyard='courts' in data['site']
prefix='V-WALL-' if courtyard else 'WALL-'
study=root/('docs/current' if courtyard else 'docs/studies')
study.mkdir(exist_ok=True)
model=ifcopenshell.open(str(out/'Eden-Cottage.ifc'))
assert f'| {revision} |' in model.by_type('IfcProject')[0].Name, 'Regenerate the IFC for the current design first.'
if courtyard:
    assert data==json.loads((root/'vincy/accepted/scene.json').read_text()), 'Use the approved model for the public measurement schedule.'
objects=data['objects']
levels=['Ground','First','Roof','Stair cap']
def select(name,level=None):
    return [o for o in objects if o['name']==name and (level is None or o['level']==level)]
def quantities(el):
    return {q.Name:q[3] for rel in el.IsDefinedBy if rel.is_a('IfcRelDefinesByProperties')
            and rel.RelatingPropertyDefinition.is_a('IfcElementQuantity') for q in rel.RelatingPropertyDefinition.Quantities}
def output(name,header,rows):
    with (study/(name+'-'+revision+'.csv')).open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file,lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([round(v,6) if isinstance(v,float) else v for v in row])
def area(body):
    w,d,_=body['size']
    return w*d
def rect(body):
    x,y,_=body['center']
    w,d,_=body['size']
    return box(x-w/2,y-d/2,x+w/2,y+d/2)
def near(a,b):
    assert math.isclose(a,b,abs_tol=.00001),(a,b)

wall_rows=[];opening_rows=[];items=[];slab_rows=[]
def item(group,label,unit,n,method):
    items.append((f'Q{len(items)+1:02}',group,label,unit,n,method))
walls={w.Tag:w for w in model.by_type('IfcWall') if (w.Tag or '').startswith(prefix)}
openings={w.Name:w for w in model.by_type('IfcOpeningElement')}
gross=Counter();net=Counter();volume=Counter();counts=Counter();aperture=Counter()
axes=defaultdict(list);check=[]
# The courtyard model interleaves ground and first-floor walls. Gather all
# lower-storey outlines first, independent of source order.
for w in data['walls']:
    axes[w['level']].append(LineString((w['a'],w['b'])).buffer(w['t']/2,cap_style=2))
for i,w in enumerate(data['walls'],1):
    tag=f'{prefix}{i:02d}'
    ifc=walls[tag];qto=quantities(ifc)
    l=w['level'];a,b=w['a'],w['b'];h=w['height'];t=w['t']
    length=math.dist(a,b);wallarea=length*h;deduct=0
    axis=LineString((a,b))
    shared=axis.intersection(union_all(axes[l-1])).length if l else None
    if l and length-shared>1:check.append(tag)
    for j,o in enumerate(w['openings'],1):
        apertureName=f'Opening {i:02d}.{j}'
        opening=openings[apertureName]
        assert opening.VoidsElements[0].RelatingBuildingElement==ifc
        fill=opening.HasFillings[0].RelatedBuildingElement
        near(fill.OverallWidth,o['w']*1000)
        near(fill.OverallHeight,o['h']*1000)
        kind=o['kind'];size=o['w']*o['h']
        cut_h,cut_sill=host_cut(data,w,o)
        cut_area=o['w']*cut_h
        deduct+=cut_area
        counts[l,kind]+=1;aperture[l,kind]+=size
        row=[apertureName,fill.Tag,fill.GlobalId,levels[l],tag,kind,o['start'],o['w'],o['h'],o['sill'],size]
        if courtyard:
            row+=[cut_h,cut_sill,cut_area]
        opening_rows.append(row)
    n=wallarea-deduct
    near(n,qto['NetSideArea']);near(n*t,qto['NetVolume'])
    wall_rows.append([tag,ifc.GlobalId,levels[l],*a,*b,length,h,t,wallarea,deduct,n,n*t,shared])
    gross[l]+=wallarea;net[l]+=n;volume[l]+=n*t
assert len(wall_rows)==len(walls) and len(opening_rows)==len(openings)
wall_header=['IFC tag','GlobalId','Level','Ax east m','Ay south m','Bx east m','By south m','Length m','Height m','Width m',
    'Gross one face m2','Opening deduction m2','Net one face m2','Net envelope m3','Axis over lower wall plan m']
opening_header=['Void','IFC fill tag','GlobalId','Level','Wall','Type','Offset m','Width m','Height m','Sill m','Area m2']
if courtyard:
    opening_header[8:]=['Frame height m','Frame sill m','Frame area m2','Wall cut height m','Wall cut sill m','Wall cut area m2']

# Remove wall-wall intersections in horizontal slices, independently of the IFC sum.
def wall_union(l):
    blocks=[o for o in objects if o['level']==l and o['category']=='wall']
    zvals=sorted({round(o['center'][2]+s*o['size'][2]/2,6) for o in blocks for s in (-1,1)})
    def slice_area(z):
        return union_all([rect(o) for o in blocks if abs(z-o['center'][2])<o['size'][2]/2]).area
    return sum((b-a)*slice_area((a+b)/2) for a,b in zip(zvals,zvals[1:]))
wallvol=[wall_union(l) for l in range(3)]
for l in range(3):
    assert 0<wallvol[l]<=volume[l]+1e-4
    if courtyard:
        # Each Vincy wall box and IFC host use the same material envelope.
        # Source dimensions are rounded to 10 micrometres in the shared file.
        boxes=sum(math.prod(o['size']) for o in objects if o['level']==l and o['category']=='wall')
        near(boxes,volume[l])
    item(levels[l],'Wall face','m2',net[l],'One face only, opening deductions. No returns or junction deductions. See Walls CSV.')
    item(levels[l],'Wall envelope','m3',wallvol[l],'Union of wall boxes after openings and wall junctions. Excludes columns and finishes.')
    for kind in ('window','slider','door'):
        if counts[l,kind]:
            item(levels[l],{'door':'Hinged doors','window':'Window openings','slider':'Sliding door openings'}[kind],
                'each',counts[l,kind],f'Frame envelopes total {aperture[l,kind]:.3f} m2. See Openings CSV for wall cuts and sill levels.')
slabs=[s for s in model.by_type('IfcSlab') if s.Name=='Floor slab']
shapes=[quantities(s) for s in slabs]
assert len(slabs)==len(select('Floor slab'))
for l in range(3):
    parts=select('Floor slab',l)
    a=sum(area(o) for o in parts)
    v=sum(math.prod(o['size']) for o in parts)
    placed=[q for s,q in zip(slabs,shapes) if s.ContainedInStructure[0].RelatingStructure.Elevation==data['heights'][l]*1000]
    assert len(parts)==len(placed)
    near(a,sum(q['NetArea'] for q in placed))
    near(v,sum(q['NetVolume'] for q in placed))
    slab_rows.append((levels[l],len(parts),a,v))
    item(levels[l],'Floor slab plan','m2',a,'Includes any modelled balcony slab. Subtracts voids. Excludes pavilion cap and half landings.')
    item(levels[l],'Floor slab envelope','m3',v,'Geometric 200 mm placeholder. Not an approved thickness or a concrete order.')
near(sum(r[2] for r in slab_rows),sum(q['NetArea'] for q in shapes))
near(sum(r[3] for r in slab_rows),sum(q['NetVolume'] for q in shapes))
for name,label in [('Half landing','Half landings'),('Stair pavilion roof','Pavilion top'),('Carport roof','Carport cover'),
                   ('Deck','Sky lounge deck'),('Garden bed','Roof planting surface'),('Pond','Pond surface'),
                   ('Chicken run','Wire run footprint'),('Buried tank','Tank reservation')]:
    item('Other',label,'m2',sum(area(o) for o in select(name)),'Horizontal face of '+name+' model geometry. No build-ups, waste or capacity implied.')
if courtyard:
    yard='Open west yard' if data['site'].get('utilitySteps') else 'Drying yard'
    for label,coords in zip(('North courtyard','South courtyard',yard),data['site']['courts']):
        item('Outdoor',label,'m2',box(*coords).area,'Design zone to the plan outlines. Includes any planting or walkway within the boundary.')
    canopy,=select('Court canopy')
    item('Outdoor','South court canopy','m2',area(canopy),'Full plan of the roof over the southern court. The office balcony uses part of this surface.')
    balconies={tuple(room['rect']):room['name'] for room in data['rooms'] if room['name'].endswith(' balcony')}
    assert set(balconies)==set(map(tuple,data['site']['balconies']))
    for coords in data['site']['balconies']:
        item('Outdoor',balconies[tuple(coords)],'m2',box(*coords).area,'Plan zone. Overlaps slab or canopy area, do not add.')
    if data['site'].get('utilitySteps'):
        for name,label in [('Porch tread','Entry steps'),('Utility tread','Utility steps')]:
            treads=select(name)
            parts=[s for s in model.by_type('IfcSlab') if s.Name==name]
            assert len(parts)==len(treads)
            a=sum(area(o) for o in treads)
            near(a,sum(quantities(s)['NetArea'] for s in parts))
            item('Outdoor',label,'m2',a,'Top faces including the upper landing. Excludes vertical risers and finishes.')
        rack,=[e for e in model.by_type('IfcFurniture') if e.Name=='Utility drying rack']
        arms,drops,lines=[len(select(n)) for n in ('Rack arm','Rack drop','Clothes line')]
        assert arms+drops+lines==len(rack.Representation.Representations[0].Items)
        item('Ground',rack.Name,'each',1,f'One ceiling assembly with {arms} arms, {drops} drops and {lines} lines.')
        rails=select('Handrail')
        heights={round(o['center'][2]+o['size'][2]/2-data['heights'][o['level']],3) for o in rails}
        height,=heights
        assert len(rails)==len(select('Safety glazing'))
        item('Outdoor','Glazed guard runs','each',len(rails),f'One run per top rail. Top at {height:g} m above model slab. Verify heights after finishes.')
        item('Site','Rainwater allowance','L',data['site']['rainReserveLitres'],
             'Separate compartment within the tank reservation. Confirm required volume and usable capacity before sizing.')
    for label,gate in [('Pedestrian',data['site']['walkGate']),('Vehicle',data['site']['vehicleGate'][1::2])]:
        span=gate[1]-gate[0]
        el,=[e for e in model.by_type('IfcDoor') if e.Name==label+' gate']
        near(span*1000,el.OverallWidth)
        item('Site',label+' gate','m',span,'Nominal width only. Excludes parcel panel. Verify finished clear openings.')
item('Stair','Treads','each',len(select('Stair tread')),'Four flights. The landing or upper slab completes each tenth rise.')
item('Site','Compound panels','m',sum(o['size'][0] for o in select('Compound wall')),'Sum of axis lengths excluding gate gaps. Piers and returns require detailing.')
pv=select('PV module');spec=data['solar']
assert len(pv)==len(model.by_type('IfcSolarDevice'))==spec['count']
kwp=spec['count']*spec['ratedW']/1000
panel_area=sum(area(o) for o in pv)
item('Solar','PV modules','each',len(pv),f"{spec['ratedW']} W each at STC, reference size only. Excludes mounting, wiring and inverter.")
item('Solar','PV face area','m2',panel_area,'Module planes without gaps. Projected area differs.')
item('Solar','PV bare modules','kg',spec['massKg']*len(pv),'Reference module mass only. Excludes mounting, loads and ballast.')
for name in ['WC','Shower tray','Washbasin']:
    # A fixture can comprise several solids. Count its one base box per room.
    count=sum(o['kind']=='box' and o['size'][2]>.3 for o in select(name)) if name!='Shower tray' else len(select(name))
    expected=(3 if name=='Shower tray' and courtyard else 5)
    assert count==expected,(name,count)
    item('Bathrooms',name,'each',count,'Fixture count from the scene. No plumbing lengths, fittings or service routes.')

plot=Polygon(data['plot'])
footprints=[box(0,0,data['width'],data['depth']),rect(select('Carport roof')[0])]
if courtyard:
    footprints.extend(rect(o) for o in select('Court canopy'))
    footprints.extend(box(*coords) for coords in data['site']['balconies'])
    footprints.extend(rect(o) for o in select('Bay box'))
covered=union_all(footprints)
open_area=plot.difference(covered)
# Exclude a broad compound strip, tank, pond guard, run and even gravel from potential pervious ground.
hard=[plot.difference(plot.buffer(-.40))]+[box(*data['site'][k]) for k in ('tank','pondGuard','run')]
for label in ['Entry path','Side path','Garden path','Garden flag','Drive apron','Patio','Porch tread','Utility tread',
              'South sitting step','Garden tread','Stepping stone','Tank service pad','Garden bench']:
    hard.extend(rect(o) for o in select(label))
if courtyard:
    hard.extend(box(*coords) for coords in data['site']['courts'])
    hard.extend(rect(o) for o in select('Court foundation'))
potential=open_area.difference(union_all(hard)).area
print(len(items),'schedule lines.',len(walls),'walls',len(openings),'openings.')
print('IFC areas and volumes',sum(net.values()),sum(volume.values()),sum(wallvol),slab_rows)
print('Site',open_area.area,potential,'offset walls',check)
# Mark the off-axis portions of longer discontinuities, never inferred beams.
offsets=[]
for tag in check:
    w=data['walls'][int(tag[len(prefix):])-1]
    l=w['level']
    remaining=LineString((w['a'],w['b'])).difference(union_all(axes[l-1]))
    for seg in getattr(remaining,'geoms',[remaining]):
        if seg.length>.008:
            offsets.append(dict(wall=tag,level=l,a=list(seg.coords[0]),b=list(seg.coords[-1])))
if courtyard:
    # Wall alignment in the CSV must agree with the accepted X-ray overlay.
    accepted=json.loads((root/'vincy/accepted/offsets.json').read_text())
    def extent(rows):
        result=Counter()
        for row in rows:
            result[row['wall']]+=math.dist(row['a'],row['b'])
        return result
    actual,expected=extent(offsets),extent(accepted)
    assert actual.keys()==expected.keys(),(actual.keys(),expected.keys())
    for tag in actual:
        assert math.isclose(actual[tag],expected[tag],abs_tol=.00005), (tag,actual[tag],expected[tag])
else:
    (study/'offsets.json').write_text(json.dumps(offsets,indent=1)+'\n')
output('Walls',wall_header,wall_rows)
output('Openings',opening_header,opening_rows)
output('Takeoff',['ID','Scope','Measured item','Unit','Quantity','Measurement basis and exclusions'],items)
