"""Verify the exported concept, then create separate drawings and family archives."""
import json
import math
import subprocess
from shutil import copyfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import ezdxf
import ifcopenshell
from pypdf import PdfReader
from shapely.geometry import Polygon,box,LineString
from shapely.affinity import rotate

root = Path(__file__).resolve().parents[1]
out = root/'output/house'
data = json.loads((out/'scene.json').read_text())
plot = Polygon(data['plot'])
assert plot.is_valid and abs(plot.area-607)<.001
ring=list(plot.exterior.coords)
for p,q,length in zip(ring,ring[1:],[17.7,32.,18.7,41.2]):
    assert abs(math.dist(p,q)-length)<.001
assert plot.contains(box(0,0,data['width'],data['depth']))
assert plot.contains(box(5.14,15.08,11.58,21.36))
assert sum('Bath ' in r['name'] for r in data['rooms'])==4
assert sum('Common bath' in r['name'] for r in data['rooms'])==1
assert sum('Bedroom ' in r['name'] for r in data['rooms'])==3
# Check the R03 entry against the actual modeled geometry, including open gate leaves,
# passage furniture, the fixed door jambs and stair rails. The door leaf opens inward.
site=data['site']
entry=next(w for w in data['walls'] if w['level']==0 and w['a']==[11.7,.2])
door=next(o for o in entry['openings'] if o['kind']=='door')
axis=entry['a'][1]+door['start']+door['w']/2
assert abs(axis-site['entryAxis'])<1e-5 and abs(axis-sum(site['pedestrianGate'][1::2])/2)<1e-5
assert not any(o['name'] in ('Island','Stool','Buffet') for o in data['objects'])
for key in ['tank','pondGuard','run']:
    assert plot.contains(box(*site[key]))
assert not box(*site['tank']).intersects(box(5.14,15,15.01,21.45))
run=box(*site['run'])
assert run.distance(box(*site['pondGuard']))>=1.5 and plot.boundary.distance(run)>=1.5
assert data['revision']=='R03'
rooms={r['name']:r for r in data['rooms']}
assert rooms['Bedroom 3']['rect'][1]>7 and rooms['Office / theatre']['rect'][3]<4.25
assert len([o for o in data['objects'] if o['name']=='PV module' and o['tilt']==6])==10
route=LineString([(16.4,axis),(3.93,axis),(3.93,4.20),(3.60,3.31),(3.60,2.05)])
clearance=10
for o in data['objects']:
    if o['level']>0 or 'center' not in o:continue
    if o['name'] in ('Door leaf','Pull','Timber joint'):continue
    cx,cy,cz=o['center']
    dx,dy,dz=o['size']
    # Ignore the floor finishes, steps and overhead canopy.
    if cz-dz/2>=2.10 or cz+dz/2<=.026:continue
    footprint=rotate(box(cx-dx/2,cy-dy/2,cx+dx/2,cy+dy/2),o['angle'])
    d=route.distance(footprint)
    clearance=min(clearance,d)
    assert d>=.60,(o['name'],cx,cy,d)
print(f'Gate to living room test passed with a 1.20 m strip. Closest fixed geometry {clearance:.3f} m from centreline.')
# Door clearance check on rigid above-floor parts. It does not model body clearance.
for wall in data['walls']:
    x,y=wall['a']
    horizontal=y==wall['b'][1]
    level=wall['level']
    for door in wall['openings']:
        if door['kind']!='door':continue
        width=door['w']
        end=door['hinge']=='end'
        sign=-1 if end else 1
        hinge=door['start']+(width if end else 0)
        u,v=(x+hinge,y) if horizontal else (x,y+hinge)
        points=[(u,v)]
        for degree in range(91):
            a=sign*width*math.cos(math.radians(degree))
            b=door['swing']*width*math.sin(math.radians(degree))
            points.append((u+a,v+b) if horizontal else (u+b,v+a))
        sweep=Polygon(points)
        for o in data['objects']:
            if o['level']!=level or o['category'] not in ('furniture','stair','rail','detail'):continue
            cx,cy,cz=o['center']
            dx,dy,dz=o['size']
            if cz-dz/2>=level*3.3+door['h'] or cz+dz/2<=level*3.3+.025:continue
            footprint=rotate(box(cx-dx/2,cy-dy/2,cx+dx/2,cy+dy/2),o['angle'])
            assert sweep.intersection(footprint).area<.0001, (wall['a'],o['name'])
print('Verified boundary fit, room counts, footprint and door sweeps.')
for file,n in [('Plans',3),('Eden-Cottage',9)]:
    doc=PdfReader(out/(file+'.pdf'))
    assert len(doc.pages)==n
    assert all(abs(float(p.mediabox.width)-1190.55)<.1 for p in doc.pages)
    if n==9:
        assert len(doc.outline)==9
        assert all('CONSTRUCTION' in p.extract_text() for p in doc.pages)
for file in ('Plans','Site-and-elevations'):
    cad=ezdxf.readfile(out/(file+'.dxf'))
    audit=cad.audit()
    assert not audit.has_errors and not audit.has_fixes and cad.units==4
    dims=[round(e.get_measurement()) for e in cad.modelspace().query('DIMENSION')]
    assert 11800 in dims and 11500 in dims
    print(file,len(dims),'native dimensions')
model=ifcopenshell.open(str(out/'Eden-Cottage.ifc'))
assert sum((w.Tag or '').startswith('WALL-') for w in model.by_type('IfcWall'))==len(data['walls'])
assert len(model.by_type('IfcBuildingStorey'))==3
assert len(model.by_type('IfcOpeningElement'))==sum(len(w['openings']) for w in data['walls'])
assert len(model.by_type('IfcStairFlight'))==4
assert (root/'docs/index.html').read_bytes()==(out/'index.html').read_bytes()
assert (out/'Eden-Cottage.glb').read_bytes()[:4]==b'glTF'
with ZipFile(out/'Eden-Cottage.usdz') as q:assert q.testzip() is None
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'Flyby.mp4'),'-f','null','-'],check=True)
assert len(model.by_type('IfcSolarDevice'))==10
study=root/'docs/studies'
assert (study/'Review.mp4').read_bytes()==(out/'Review.mp4').read_bytes()
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'Review.mp4'),'-f','null','-'],check=True)
assert len(PdfReader(study/'Design-review-R03.pdf').pages)==6
for f in out.rglob('*'):
    if f.is_file():assert b'/Users/' not in f.read_bytes(), f
print('Model, drawing, film and HTML checks passed.')
def pack(name,items):
    dest=out.parent/('Eden-Cottage-'+name+'-R03.zip')
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        for item in items:z.write(out/item,item)
        z.write(study/'Design-review-R03.pdf','Design-review-R03.pdf')
    with ZipFile(dest) as z:assert z.testzip() is None
    print(dest.name,len(items)+1,'files')
# The local and website handoffs should contain identical drawings and scale notes.
engineering=root/'docs/files/Engineering-R03.zip'
with ZipFile(engineering) as z:
    assert z.testzip() is None and 'README.txt' in z.namelist()
    for name in ('Design-review-R03.pdf','Takeoff-R03.csv','Walls-R03.csv','Openings-R03.csv'):
        assert z.read(name)==(study/name).read_bytes()
    for name in ['Eden-Cottage.pdf','Plans.pdf','Plans.dxf','Site-and-elevations.dxf','Eden-Cottage.ifc']:
        assert z.read(name)==(out/name).read_bytes(), f'Rebuild website drawings via house/downloads.py for {name}'
copyfile(engineering,out.parent/'Eden-Cottage-Engineering-R03.zip')
print('Engineering pack matched the local issue.')
pack('Family',['Eden-Cottage.pdf','index.html','Exterior.png','Garden.png','Entrance.png','Pond-and-coop.png','Living.png','Lounge.png','Bedroom.png','Office.png','Music.png','Roof.png','Dining.png','Review.mp4','Flyby.mp4','Eden-Cottage.usdz','Eden-Cottage.glb']+
     ['Elevations/'+n+'.png' for n in ['North','East','South','West']])
