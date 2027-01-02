"""Verify the coordinated accepted release independently of the working proposal."""
import csv
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile
import ezdxf
import ifcopenshell
from pypdf import PdfReader
from shapely.geometry import Polygon,box

root=Path(__file__).resolve().parents[1]
out=root/'output/house'
web=root/'docs/current'
accepted=root/'vincy/accepted'
data=json.loads((out/'scene.json').read_text())
assert data==json.loads((accepted/'scene.json').read_text())
version=data['revision']
plot=Polygon(data['plot'])
assert plot.is_valid and abs(plot.area-607)<.001
assert plot.contains(box(0,0,data['width'],data['depth']))
for key in ['tank','pondGuard','run']:
    assert plot.contains(box(*data['site'][key])),key
assert box(*data['site']['run']).distance(box(*data['site']['pondGuard']))>=1.5
assert (out/'index.html').read_bytes()==(root/'docs/index.html').read_bytes()
for fn in ['Plans.pdf','Eden-Cottage.pdf','Plans.dxf','Site-and-elevations.dxf','Eden-Cottage.ifc',
           'Eden-Cottage.glb','Eden-Cottage.usdz','Review.mp4']:
    assert (web/fn).read_bytes()==(out/fn).read_bytes(),fn
for name,num in [('Plans',3),('Eden-Cottage',9),('Design-review-'+version,4)]:
    reader=PdfReader(web/(name+'.pdf'))
    assert len(reader.pages)==num
    for p in reader.pages:
        assert version in p.extract_text(),(name,p.page_number)
        assert abs(float(p.mediabox.width)-(595 if num==4 else 1190.55))<1
    if num==9:assert len(reader.outline)==9
for name in ['Plans','Site-and-elevations']:
    cad=ezdxf.readfile(web/(name+'.dxf'))
    audit=cad.audit()
    assert not audit.has_errors and not audit.has_fixes and cad.units==4
    dims=[round(e.get_measurement()) for e in cad.modelspace().query('DIMENSION')]
    if name=='Plans':assert round(data['width']*1000) in dims and round(data['depth']*1000) in dims
    print(name,len(dims),'native dimensions')
model=ifcopenshell.open(str(out/'Eden-Cottage.ifc'))
assert version in model.by_type('IfcProject')[0].Name
assert len(model.by_type('IfcBuildingStorey'))==3
assert len(model.by_type('IfcSolarDevice'))==data['solar']['count']
assert len(model.by_type('IfcStairFlight'))==4
for name,n,cls in [('Walls',len(data['walls']),'IfcWall'),('Openings',sum(len(w['openings']) for w in data['walls']),'IfcOpeningElement')]:
    with (web/f'{name}-{version}.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert len(rows)==n
    assert all(model.by_guid(r['GlobalId']) for r in rows)
    print(name,n,'rows matched IFC')
for name in ['Flyby.mp4','Review.mp4']:
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out/name),'-f','null','-'],check=True)
assert (out/'Eden-Cottage.glb').read_bytes()[:4]==b'glTF'
for f in [out/'Eden-Cottage.usdz',web/f'Engineering-{version}.zip',web/f'Plans-JPEG-{version}.zip',out.parent/f'Eden-Cottage-Family-{version}.zip']:
    with ZipFile(f) as z:
        assert z.testzip() is None
        if f.parent==web:
            for n in z.namelist():
                if n!='README.txt':
                    base=out if n.endswith('.json') else root/'house' if n.endswith('.md') else web
                    assert z.read(n)==(base/n).read_bytes(),n
assert len(PdfReader(web/'Coordination-V04.pdf').pages)==5
with ZipFile(web/'Engineering-V04.zip') as z:
    assert {'Services-V04.dxf','Coordination-V04.pdf','kmbr-v04.md','services.json','kmbr-v04.json'}<=set(z.namelist())
for directory in (out,web):
    for f in directory.rglob('*'):
        if f.is_file() and not f.name.endswith('.blend1'):
            assert b'/Users/' not in f.read_bytes(),f
print(version,'release checks passed')
