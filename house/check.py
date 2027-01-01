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
from shapely.geometry import Polygon,box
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
assert len(model.by_type('IfcWall'))==len(data['walls'])
assert len(model.by_type('IfcBuildingStorey'))==3
assert len(model.by_type('IfcOpeningElement'))==sum(len(w['openings']) for w in data['walls'])
assert len(model.by_type('IfcStairFlight'))==4
assert (root/'docs/index.html').read_bytes()==(out/'index.html').read_bytes()
assert (out/'Eden-Cottage.glb').read_bytes()[:4]==b'glTF'
with ZipFile(out/'Eden-Cottage.usdz') as q:assert q.testzip() is None
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/'Flyby.mp4'),'-f','null','-'],check=True)
for f in out.rglob('*'):
    if f.is_file():assert b'/Users/' not in f.read_bytes(), f
print('Model, drawing, film and HTML checks passed.')
def pack(name,items):
    dest=out.parent/('Eden-Cottage-'+name+'-R01.zip')
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        for item in items:z.write(out/item,item)
    with ZipFile(dest) as z:assert z.testzip() is None
    print(dest.name,len(items),'files')
# The local and website handoffs should contain identical drawings and scale notes.
engineering=root/'docs/files/Engineering-R01.zip'
with ZipFile(engineering) as z:
    assert z.testzip() is None and 'README.txt' in z.namelist()
    for name in ['Eden-Cottage.pdf','Plans.pdf','Plans.dxf','Site-and-elevations.dxf','Eden-Cottage.ifc']:
        assert z.read(name)==(out/name).read_bytes(), f'Rebuild website drawings via house/downloads.py for {name}'
copyfile(engineering,out.parent/'Eden-Cottage-Engineering-R01.zip')
print('Engineering pack matched the local issue.')
pack('Family',['Eden-Cottage.pdf','index.html','Exterior.png','Garden.png','Flyby.mp4','Eden-Cottage.usdz','Eden-Cottage.glb']+
     ['Elevations/'+n+'.png' for n in ['North','East','South','West']])
