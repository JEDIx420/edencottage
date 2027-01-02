"""Assemble the accepted issue and its web downloads after CAD, IFC and rendering."""
import csv
import io
import json
import shutil
import subprocess
import zipfile
import sys
from html import escape
from pathlib import Path

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from reportlab.lib.utils import ImageReader
from plans import INK, SEA, HAIR, MUTED, PAPER, CLAY, Canvas, mm, text, path, rectangle

ROOT=Path(__file__).resolve().parents[1]
ACCEPTED=ROOT/'vincy/accepted'
OUT=ROOT/'output/house'
WEB=ROOT/'docs/current'
TMP=ROOT/'tmp/publish'
TMP.mkdir(parents=True,exist_ok=True)
data=json.loads((ACCEPTED/'scene.json').read_text())
assert data==json.loads((OUT/'scene.json').read_text())
release=data['revision']
photos={'Exterior':'East approach','Entrance':'Porch and gate','North-courtyard':'Bamboo walk',
        'Living':'Living room','Music':'Music nook','Kitchen':'Kitchen and storage',
        'Dining':'Dining room','South-courtyard':'The covered court','Master':'Master bedroom',
        'Bedroom':'Southwest bedroom','Office':'Office and cinema','Roof':'Solar canopy',
        'Lounge':'Roof lounge','Garden':'Site and orchard','Pond-and-coop':'Garden court'}
drawings={'S-01':'Site and approach','A-101':'Ground floor','A-102':'First floor','A-103':'Roof terrace',
          'A-201':'North and east elevations','A-202':'South and west elevations','A-301':'Stair and roof section'}
summaries=['Takeoff','Walls','Openings']
csv_files=[f'{n}-{release}.csv' for n in summaries]
review_file=f'Design-review-{release}.pdf'
sf=lambda key: f"{data['areas'][key]/.3048**2:,.1f}"

def csv_data(name):
    with (WEB/f'{name}-{release}.csv').open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))[1:]

def media():
    for name in photos:
        with Image.open(OUT/(name+'.png')) as im:
            im.thumbnail((1440,1000),Image.Resampling.LANCZOS)
            im.convert('RGB').save(WEB/(name+'.webp'),quality=87)
    for name in ['Review.mp4','Eden-Cottage.ifc','Eden-Cottage.glb','Eden-Cottage.usdz']:
        shutil.copyfile(OUT/name, WEB/name)

def review():
    wall=csv_data('Walls')
    openings=csv_data('Openings')
    items=csv_data('Takeoff')
    values={(r[1],r[2]):float(r[4]) for r in items}
    rows=''
    totals=[0.]*4
    for level in ['Ground','First','Roof']:
        nums=[values[level,'Wall face'],sum(float(w[13]) for w in wall if w[2]==level),
              values[level,'Wall envelope'],values[level,'Floor slab plan']]
        totals=[a+b for a,b in zip(totals,nums)]
        rows+=f'<tr><td>{level}</td>'+''.join(f'<td>{v:.3f}</td>' for v in nums)+'</tr>'
    rows+='<tr><th>Total</th>'+''.join(f'<th>{v:.3f}</th>' for v in totals)+'</tr>'
    offsets=sorted(set(o['wall'] for o in json.loads((ACCEPTED/'offsets.json').read_text())))
    pv=data['solar']
    gallery=''.join(f'<a class="photo" href="{file}.webp" target="_blank" rel="noopener"><img src="{file}.webp" loading="lazy" alt="{label}"><span>{label} ↗</span></a>' for file,label in photos.items())
    content=dict(revision=release,ground=sf('ground'),first=sf('first'),total=sf('main'),roof=sf('roofStair'),
                 bays=sf('bays'),count=len(items),walls=len(wall),openings=len(openings),rows=rows,
                 offsets=', '.join(offsets),gallery=gallery,ref=escape(pv['reference']),panels=pv['count'],
                 watts=pv['ratedW'],tilt=pv['tilt'],mass=pv['count']*pv['massKg'],
                 panelarea=f"{values['Solar','PV face area']:.2f}",power=f"{pv['ratedW']*pv['count']/1000:.1f}")
    html=(ROOT/'house/current_review.html').read_text()
    for name,value in content.items():
        html=html.replace('@@'+name+'@@',str(value))
    assert '@@' not in html
    (WEB/'index.html').write_text(html)
    subprocess.run(['node','web/studies.mjs'],cwd=ROOT,check=True)

def image(pdf,name,x,y,w,h):
    with Image.open(OUT/(name+'.png')) as original:
        im=ImageOps.fit(original.convert('RGB'),(int(w*6),int(h*6)),method=Image.Resampling.LANCZOS)
        jpg=io.BytesIO()
        im.save(jpg,format='JPEG',quality=93)
        jpg.seek(0)
        pdf.drawImage(ImageReader(jpg),x*mm,(297-y-h)*mm,w*mm,h*mm)

def bookend(name):
    pdf=Canvas(str(TMP/(name+'.pdf')),pagesize=(420*mm,297*mm),invariant=1)
    path(pdf,rectangle(0,0,420,297),None,fill=PAPER,close=True)
    text(pdf,15,12,'E D E N    C O T T A G E      /      T H I R U M A L A',10,'Bold',SEA)
    text(pdf,405,12,'COURTYARD HOUSE     /     '+release,11,'Bold',CLAY,'right')
    for y in [20,276]:path(pdf,[(15,y),(405,y)],HAIR,.24)
    text(pdf,15,285,'CONCEPT ONLY    /    NOT FOR CONSTRUCTION',10,'Bold',CLAY)
    text(pdf,405,285,'THIRUVANANTHAPURAM    ·    KERALA',10,'Bold',INK,'right')
    if name=='Cover':
        image(pdf,'Exterior',15,29,253,165)
        image(pdf,'North-courtyard',273,29,132,80)
        image(pdf,'South-courtyard',273,114,132,80)
        text(pdf,15,215,'Eden Cottage',41,'Title',INK)
        text(pdf,15,234,'Vincy’s courtyard design',20,'Title',SEA)
        text(pdf,15,251,'Two living floors   /   Three bedrooms   /   Office and cinema   /   Roof garden',12,'Sans')
        text(pdf,15,262,'Print at 100% on A3. Check each scale bar before taking measurements.',11,'Sans',MUTED)
        for i,(key,title) in enumerate([('ground','Ground floor'),('first','First floor'),('main','Two floors combined'),('roofStair','Roof stair enclosure · separate')]):
            y=211+i*13
            text(pdf,255,y,title,12,'Bold' if i==2 else 'Sans',INK)
            text(pdf,405,y,f"{data['areas'][key]:,.2f} m²    /    {sf(key)} sq ft",12,'Bold' if i==2 else 'Sans',INK,'right')
        text(pdf,255,264,'Courts, balconies, porch, drying yard and carport are separate.',10,'Sans',MUTED)
    else:
        text(pdf,15,35,'Inside the house',26,'Title',INK)
        text(pdf,405,36,'Illustrative finishes and furnishings   /   No drawing scale',11,'Sans',MUTED,'right')
        for i,key in enumerate(['Living','Kitchen','Dining','Master','Office','Lounge']):
            x=15+132*(i%3); y=50+104*(i//3)
            image(pdf,key,x,y,126,80)
            text(pdf,x,y+88,photos[key],13,'Bold')
        text(pdf,15,264,'Verify the boundary, levels, site access, projections, structure and services before detailed design. Use drawing dimensions for coordination.',11,'Sans',MUTED)
    pdf.showPage();pdf.save()
    return TMP/(name+'.pdf')

def book():
    writer=PdfWriter()
    writer.add_metadata({'/Title':'Eden Cottage · '+release,'/Author':'Eden Cottage'})
    pages=[('Cover',bookend('Cover'))]+[(k+'   '+title,WEB/(k+'.pdf')) for k,title in drawings.items()]+[('Interior views',bookend('Views'))]
    for i,(label,pdf) in enumerate(pages):
        doc=PdfReader(pdf)
        assert len(doc.pages)==1 and abs(float(doc.pages[0].mediabox.width)-420*mm)<.1
        assert release in doc.pages[0].extract_text(),pdf
        writer.add_page(doc.pages[0])
        writer.add_outline_item(title=label,page_number=i)
    writer.write(WEB/'Eden-Cottage.pdf')
    for name in ['Plans.pdf','Plans.dxf','Site-and-elevations.dxf','Eden-Cottage.pdf']:
        shutil.copyfile(WEB/name,OUT/name)
    subprocess.run(['pdftoppm','-singlefile','-scale-to','520','-jpeg',str(TMP/'Cover.pdf'),str(WEB/'cover')],check=True)

def package():
    handoff=f"""Eden Cottage / {release} / Vincy courtyard concept
For coordination only. No approval, structural calculations or construction details are included.
Keep this issue intact. Return marked revisions under a separate name showing revision and discipline.

Print the A3 sheets at 100%. The three floor plans are 1:75. Confirm dimensions on site.
The DXFs are full size in mm. Main wall envelope 11800 x 12500, excluding projections.
In Plans.dxf the three origins are offset 20000 mm along X. Use written dimensions and check the scale bars.
The site boundary and levels are assumed. Confirm actual bearings, levels, yards and street lines.
For coordination, the IFC4 model and CSV schedules share wall and opening references.
Wall envelope volumes are not orders for masonry or concrete. The joined values deduct overlaps.
The V04 east yard has only 68 mm spare against a 3 m screen. Verify surveyed boundaries before filing.
The V04 services DXF has XYZ in millimetres, X east, Y north and Z up from the ground-floor NW origin.
Use the discipline layers to inspect each network in 3D. Do not flatten the network to infer inverts.
ST-01 reserves a possible tank position only. Confirm sewer, wells, levels, access and disposal.
See the site and building rules review, coordination diagrams and design review for outstanding checks.
https://jedix420.github.io/edencottage/current/checks.html
"""
    def pack(file,names,readme=False):
        with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as z:
            if readme:z.writestr('README.txt',handoff)
            for d,n in names:z.write(d/n,n)
        with zipfile.ZipFile(file) as z:assert z.testzip() is None
    eng=f'Engineering-{release}.zip'
    pack(WEB/eng,[(WEB,n) for n in ['Eden-Cottage.pdf','Plans.pdf','Plans.dxf','Site-and-elevations.dxf','Eden-Cottage.ifc','Services-V04.dxf','Coordination-V04.pdf',review_file,*csv_files]]+
         [(ROOT/'house','kmbr-v04.md'),(OUT,'services.json'),(OUT,'kmbr-v04.json')],True)
    shutil.copyfile(WEB/eng,OUT.parent/('Eden-Cottage-'+eng))
    pack(WEB/f'Plans-JPEG-{release}.zip',[(WEB,n+'.jpg') for n in ['A-101','A-102','A-103']])
    subprocess.run(['npm','--prefix','web','run','build'],cwd=ROOT,check=True)
    family=[(OUT,n) for n in ['Eden-Cottage.pdf','Plans.pdf','index.html','Review.mp4','Flyby.mp4','Eden-Cottage.glb','Eden-Cottage.usdz']]
    family.extend((OUT,n+'.png') for n in photos)
    family.extend((OUT,'Elevations/'+n+'.png') for n in ['North','South','East','West'])
    pack(OUT.parent/f'Eden-Cottage-Family-{release}.zip',family+[(WEB,review_file),(WEB,'Coordination-V04.pdf')])
    print('Published local files for',release)
if __name__=='__main__':
    for tool in ['kmbr_v04','services','check_services','service_cad','coordination','lines']:
        subprocess.run([sys.executable,str(ROOT/'house'/(tool+'.py'))],cwd=ROOT,check=True)
    media()
    review()
    book()
    package()
