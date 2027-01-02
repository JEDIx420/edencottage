"""Reconcile the concept schedule to IFC quantities and exact source geometry."""
import csv, json, math
from pathlib import Path
from collections import Counter, defaultdict
from shapely import box, Polygon, LineString, union_all
import ifcopenshell

root=Path(__file__).resolve().parents[1]
out=root/'output/house'
study=root/'docs/studies'
study.mkdir(exist_ok=True)
data=json.loads((out/'scene.json').read_text())
model=ifcopenshell.open(str(out/'Eden-Cottage.ifc'))
objects=data['objects']
levels=['Ground','First','Roof','Stair cap']
def select(name,level=None):
    return [o for o in objects if o['name']==name and (level is None or o['level']==level)]
def quantities(el):
    return {q.Name:q[3] for rel in el.IsDefinedBy if rel.is_a('IfcRelDefinesByProperties')
            and rel.RelatingPropertyDefinition.is_a('IfcElementQuantity') for q in rel.RelatingPropertyDefinition.Quantities}
def output(name,header,rows):
    with (study/(name+'-R03.csv')).open('w',encoding='utf-8-sig',newline='') as file:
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
walls={w.Tag:w for w in model.by_type('IfcWall') if (w.Tag or '').startswith('WALL-')}
openings={w.Name:w for w in model.by_type('IfcOpeningElement')}
gross=Counter();net=Counter();volume=Counter();counts=Counter();aperture=Counter()
axes=defaultdict(list);check=[]
for i,w in enumerate(data['walls'],1):
    tag=f'WALL-{i:02d}'
    ifc=walls[tag];qto=quantities(ifc)
    l=w['level'];a,b=w['a'],w['b'];h=w['height'];t=w['t']
    length=math.dist(a,b);wallarea=length*h;deduct=0
    axis=LineString((a,b))
    axes[l].append(axis.buffer(t/2,cap_style=2))
    shared=axis.intersection(union_all(axes[l-1])).length if l else None
    if l and length-shared>1:check.append(tag)
    for j,o in enumerate(w['openings'],1):
        apertureName=f'Opening {i:02d}.{j}'
        opening=openings[apertureName]
        assert opening.VoidsElements[0].RelatingBuildingElement==ifc
        fill=opening.HasFillings[0].RelatedBuildingElement
        kind=o['kind'];size=o['w']*o['h'];deduct+=size
        counts[l,kind]+=1;aperture[l,kind]+=size
        opening_rows.append([apertureName,fill.Tag,fill.GlobalId,levels[l],tag,kind,o['start'],o['w'],o['h'],o['sill'],size])
    n=wallarea-deduct
    near(n,qto['NetSideArea']);near(n*t,qto['NetVolume'])
    wall_rows.append([tag,ifc.GlobalId,levels[l],*a,*b,length,h,t,wallarea,deduct,n,n*t,shared])
    gross[l]+=wallarea;net[l]+=n;volume[l]+=n*t
assert len(wall_rows)==len(walls) and len(opening_rows)==len(openings)
output('Walls',['IFC tag','GlobalId','Level','Ax m','Ay m','Bx m','By m','Length m','Height m','Width m',
    'Gross one face m2','Opening deduction m2','Net one face m2','Net envelope m3','Axis over lower wall plan m'],wall_rows)
output('Openings',['Void','IFC fill tag','GlobalId','Level','Wall','Type','Offset m','Width m','Height m','Sill m','Area m2'],opening_rows)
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
    item(levels[l],'Wall face','m2',net[l],'One face only, opening deductions. No returns or junction deductions. See Walls CSV.')
    item(levels[l],'Wall envelope','m3',wallvol[l],'Union of wall boxes after openings and wall junctions. Excludes columns and finishes.')
    for kind in ('window','slider','door'):
        if counts[l,kind]:
            item(levels[l],{'door':'Hinged doors','window':'Window openings','slider':'Sliding door openings'}[kind],
                'each',counts[l,kind],f'Rough openings total {aperture[l,kind]:.3f} m2. See Openings CSV for sizes.')
slabs=[s for s in model.by_type('IfcSlab') if s.Name=='Floor slab']
shapes=[quantities(s) for s in slabs]
assert len(slabs)==len(select('Floor slab'))
for l in range(3):
    parts=select('Floor slab',l)
    a=sum(area(o) for o in parts)
    v=sum(math.prod(o['size']) for o in parts)
    slab_rows.append((levels[l],len(parts),a,v))
    item(levels[l],'Floor slab plan','m2',a,'Includes any modelled balcony slab. Subtracts voids. Excludes pavilion cap and half landings.')
    item(levels[l],'Floor slab envelope','m3',v,'Geometric 200 mm placeholder. Not an approved thickness or a concrete order.')
near(sum(r[2] for r in slab_rows),sum(q['NetArea'] for q in shapes))
near(sum(r[3] for r in slab_rows),sum(q['NetVolume'] for q in shapes))
for name,label in [('Half landing','Half landings'),('Stair pavilion roof','Pavilion top'),('Carport roof','Carport cover'),
                   ('Deck','Sky lounge deck'),('Garden bed','Roof planting surface'),('Pond','Pond surface'),
                   ('Chicken run','Wire run footprint'),('Buried tank','Tank reservation')]:
    item('Other',label,'m2',sum(area(o) for o in select(name)),'Horizontal face of '+name+' model geometry. No build-ups, waste or capacity implied.')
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
    assert count==5,(name,count)
    item('Bathrooms',name,'each',count,'One per bathroom. No plumbing lengths, fittings or service routes.')
output('Takeoff',['ID','Scope','Measured item','Unit','Quantity','Measurement basis and exclusions'],items)
plot=Polygon(data['plot'])
covered=union_all([box(0,0,data['width'],data['depth']),rect(select('Carport roof')[0])])
open_area=plot.difference(covered)
# Exclude a broad compound strip, tank, pond guard, run and even gravel from potential pervious ground.
hard=[plot.difference(plot.buffer(-.40))]+[box(*data['site'][k]) for k in ('tank','pondGuard','run')]
for label in ['Entry path','Side path','Garden path','Garden flag','Drive apron','Patio','Porch tread',
              'South sitting step','Garden tread','Stepping stone','Tank service pad','Garden bench']:
    hard.extend(rect(o) for o in select(label))
potential=open_area.difference(union_all(hard)).area
print(len(items),'schedule lines.',len(walls),'walls',len(openings),'openings.')
print('IFC areas and volumes',sum(net.values()),sum(volume.values()),sum(wallvol),slab_rows)
print('Site',open_area.area,potential,'offset walls',check)
# Mark the off-axis portions of longer discontinuities, never inferred beams.
offsets=[]
for tag in check:
    w=data['walls'][int(tag[5:])-1]
    l=w['level']
    remaining=LineString((w['a'],w['b'])).difference(union_all(axes[l-1]))
    for seg in getattr(remaining,'geoms',[remaining]):
        if seg.length>.008:
            offsets.append(dict(wall=tag,level=l,a=list(seg.coords[0]),b=list(seg.coords[-1])))
(study/'offsets.json').write_text(json.dumps(offsets,indent=1)+'\n')
