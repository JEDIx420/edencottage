"""Build the browser planning review and vector A3 service studies from one 3D network."""
import json
from html import escape
from itertools import pairwise
from pathlib import Path
import markdown
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from shapely.geometry import box, LineString
from plans import Canvas, mm, text, rectangle, path, footprint, INK, SEA, PAPER, WHITE, HAIR, MIST, MUTED, CLAY
from site_options import SEPTIC, LIDS

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'docs/current'
def load(name):
    return json.loads((ROOT/'output/house'/name).read_text())
study=load('kmbr-v03.json')
net=load('services.json')
model=load('scene.json')
assert study['revision']==net['revision']==model['revision']=='V03'
assert tuple(net['septic']['bounds'][0:2]+net['septic']['bounds'][3:5])==SEPTIC
systems={s['id']:s for s in net['systems']}
colors=dict(power='#AD6504',cold='#1459C4',hot='#CF244C',waste='#753CB1',rain='#007865',ac='#027C9D')
site=model['site']
def setback_figure():
    from shapely.ops import unary_union
    from kmbr_v03 import footprint as bounds
    east=model['plot'][1][0]
    west=LineString([model['plot'][0],model['plot'][3]])
    limit=west.offset_curve(-1.5)
    def pts(p):
        return ' '.join(f'{a:.4f},{b:.4f}' for a,b in p)
    def shape(g,c):
        return ''.join(f'<polygon points="{pts(o.exterior.coords)}" fill="{c}" stroke="{c}" stroke-width=".045" />'
                       for o in getattr(g,'geoms',[g]) if o.geom_type=='Polygon')
    def drawing(s):
        fixed=['Floor slab','Loggia return','Loggia sill','Office sill','Office return','Teak brise soleil',
               'Edge curb','Window reveal','Stone facing','Head trim','Drying screen','Drying slab','Court foundation']
        exterior=unary_union([box(*s['site']['landing']),box(0,0,s['width'],s['depth'])]+[
            bounds(o) for o in s['objects'] if o['name'] in fixed and 'center' in o])
        return shape(exterior,'#a0beb0')+shape(exterior.intersection(box(east-3,-6,16,15)),'#b2482e')+shape(exterior.intersection(west.buffer(1.5)),'#b2482e')
    updated=json.loads((ROOT/'vincy/scene.json').read_text())
    before,after=study['site'],study['proposal']['site']
    assert updated['revision']==study['proposal']['revision']
    return f'''<section class="test">
    <div class="plate"><svg viewBox="-3 -6.4 22 21.5" role="img" aria-label="Northern part of the site facing the east lane. Switch between V03 and the setback proposal.">
    <path d="M{pts(model['plot'])}Z" fill="#eef3eb" stroke="#597a70" stroke-width=".06"/>
    <rect x="{east}" y="-5.81" width="3.6" height="23" fill="#deddd6"/>
    <g id="before" visibility="hidden">{drawing(model)}</g><g id="after">{drawing(updated)}</g>
    <path d="M{pts(limit.coords)}" stroke="#b2482e" stroke-dasharray=".3 .14" fill="none" stroke-width=".06"/>
    <path d="M{east-3},-5.4V15" stroke="#b2482e" stroke-dasharray=".3 .14" stroke-width=".09"/>
    <rect x="0" y="0" width="11.8" height="12.5" fill="#fdfcf8" stroke="#244c41" stroke-width=".08"/>
    <rect x="3.4" y="-3.1" width="2.8" height="1.5" fill="#e6be92" stroke="#8b532f" stroke-width=".06"/>
    <g fill="#193a33" text-anchor="middle" font-size=".70" font-weight="650">
    <text x="4.8" y="-2.1" font-size=".53">ST-01</text>
    <text x="5.9" y="5.8">Main walls</text><text x="5.9" y="7">11.8 × 12.5 m</text>
    <text transform="translate(17 5.8) rotate(-90)">3.6 m lane</text><text x="0" y="-5">N ↑</text>
    <text x="{east-1.5}" y="-3.5" fill="#873421">3 m</text></g>
    <path d="M{east-3},-3h3" stroke="#a04125" stroke-width=".06"/>
    </svg></div>
    <div class="compare"><b>Fixed work at the house</b>
    <div class="options"><button aria-pressed="false" id="show3">V03</button><button aria-pressed="true" id="show4">V04 proposal</button></div>
    <output id="reading" aria-live="polite" data-before="{before['fixedEastMin']:.3f} m east · {before['standingWest']:.3f} m west">{after['fixedEastMin']:.3f} m east · {after['standingWest']:.3f} m west</output>
    <p>Compare the east frame and west drying strip at the same scale. Dashed lines mark 3 m from the lane and 1.5 m from the rear edge. Red shows fixed work inside these screening strips.</p>
    <small>North end only. Shades, uncovered steps, the boundary wall and detached structures need separate checks.</small></div>
    </section>'''

def page():
    md=(ROOT/'house/kmbr-v03.md').read_text()
    body=markdown.markdown(md,extensions=['tables','sane_lists']).replace('<table>','<div class="table" tabindex="0"><table>').replace('</table>','</table></div>')
    body=body.replace('<h2>1 ·', '<div class="actions"><a href="../#changes/exterior">Compare V03 and V04</a><a href="../#septic">Find ST-01 in 3D</a><a href="Coordination-V03.pdf">Coordination PDF</a></div><h2>1 ·')
    body=body.replace('<h2>1 ·',setback_figure()+'<h2>1 ·')
    cards=''
    for s in systems.values():
        cards+=f'<a href="../#{s["id"]}" style="--ink:{colors[s["id"]]}"><b>{escape(s["title"])} ↗</b>{escape(s["note"])}</a>'
    refs=''.join(f'<li><a href="{escape(o["url"])}">{escape(o["title"])}</a></li>' for o in net['references'])
    notes=''.join(f'<li>{escape(n)}</li>' for n in net['assumptions'])
    html=(ROOT/'house/checks.html').read_text().replace('@@BODY@@',body).replace('@@CARDS@@',cards).replace('@@NOTES@@',notes).replace('@@REFS@@',refs)
    (WEB/'checks.html').write_text(html)

def issue():
    c=Canvas(str(WEB/'Coordination-V03.pdf'),pagesize=(420*mm,297*mm),pageCompression=1)
    c.setTitle('Eden Cottage | V03 services and V04 setback study')
    c.setAuthor('Eden Cottage')
    def label(x,y,s,pt=11,face='Sans',col=INK,align='left'):
        text(c,x,y,s,pt,face,col,align)
    def rule(x,y,X,Y,col=HAIR,weight=.22,dash=None):
        path(c,[(x,y),(X,Y)],col,weight,dash=dash)
    def fill(x,y,u,v,color):
        path(c,rectangle(x,y,u,v),None,fill=color,close=True)
    def dot(x,y,r,col,stroke=WHITE):
        c.saveState();c.setFillColor(HexColor(col));c.setStrokeColor(HexColor(stroke));c.setLineWidth(.22*mm)
        c.circle(x*mm,(297-y)*mm,r*mm,stroke=1,fill=1);c.restoreState()
    def note(x,y,txt,width,size=11):
        for line in simpleSplit(txt,'Sans',size,mm*width):
            label(x,y,line,size);y+=size*.465
        return y
    def sheet(code,title,subtitle,scale):
        c.bookmarkPage(code);c.addOutlineEntry(code+'   '+title,code)
        fill(0,0,420,297,PAPER)
        label(15,13,'EDEN COTTAGE     /     PROFESSIONAL REVIEW',11,'Bold')
        label(405,13,code+'      /      V03    +    V04 STUDY',11,'Bold',CLAY,'right')
        rule(15,21,405,21)
        label(15,33,title,23,'Title')
        label(405,33,scale,10,'Bold',MUTED,'right')
        label(15,44,subtitle,11,'Sans',MUTED)
        rule(15,273,405,273)
        label(15,283,'THIRUMALA     /     COORDINATION ONLY     /     DO NOT BUILD FROM THIS SET',10,'Bold',CLAY)
        label(405,283,'Open measured checks and sources   >',11,'Bold',SEA,'right')
        c.linkURL('https://jedix420.github.io/edencottage/current/checks.html',(322*mm,8*mm,406*mm,21*mm),relative=0)
    sheet('C-01','Site limits and wastewater','East access assumed. Outline reconstructed from plot lengths and area. Use the surveyed street line for the permit.','1:250 AT A3    /    NORTH UP')
    def world(x,y):return 68+4*x,110+4*y
    def area(pts,fillcol,line=INK,w=.23,dash=None):
        path(c,[world(*a) for a in pts],line,w,fillcol,True,dash)
    area(rectangle(15.00754,-5.807,18.60754,26.193),'#E3E3DE',HAIR)
    area(model['plot'],'#E3ECDC')
    area(rectangle(0,0,11.8,12.5),WHITE)
    area(rectangle(12.00754,.0,15.00754,12.5),'#F6DFCD',CLAY,.23,[1,.6])
    area(rectangle(*SEPTIC),'#B65630',CLAY)
    area(list(box(*SEPTIC).buffer(7.5).exterior.coords),None,CLAY,.34,[1.4,1.15])
    for x,y in LIDS:dot(*world(x,y),.82,WHITE)
    for key,col in [('tank','#A1C8CF'),('pond','#A1C8CF'),('run','#EACCA7')]:
        area(rectangle(*site[key]),col)
    area(footprint(next(o for o in model['objects'] if o['name']=='Carport roof')),MIST,MUTED)
    for x,y,title in [(5.9,6.6,'HOUSE'),(8.4,18,'PARKING'),(1.75,17.9,'TANK'),(3.35,28,'RUN'),(8.7,26.2,'POND'),(16.8,1.1,'LANE')]:
        label(*world(x,y),title,8.1,'Bold',INK,'mid')
    label(67,58,'7.5 m search beyond reserve edges',9.5,'Bold',CLAY,'mid')
    for x,y,u,v,title in [(3.4,-2.4,-4,-2.4,'ST-01'),(12.5,8.4,20.3,8.4,'3 m strip')]:
        a,b=world(x,y);m,n=world(u,v)
        rule(a,b,m,n,CLAY,.27)
        label(m+(1 if u>0 else -1),n,title,9.6,'Bold',CLAY,'left' if u>0 else 'right')
    rule(23,70,23,83,INK,.42);label(23,64,'N',12,'Bold',INK,'mid')
    fill(18,251,38,252.2,INK);fill(38,251,58,252.2,HAIR)
    label(18,257,'0',9);label(58,257,'10 m',9,'Sans',INK,'right')
    rule(180,57,180,262)
    label(190,58,'Which edges need to move?',16,'Title')
    for x,t in zip([190,278,345],['Check','V03 accepted','V04 proposal']):label(x,71,t,10,'Bold',MUTED)
    for i,(a,b) in enumerate(zip(study['checks'],study['proposal']['checks'])):
        y=82+i*10
        rule(190,y-5,405,y-5)
        label(190,y,a['label'],11,'Bold');label(278,y,a['actual'],11,'Sans',CLAY);label(345,y,b['actual'],11,'Bold',SEA)
    note(190,146,'Preliminary A1 screen under KMBR Rules 23 and 26. East mean depth improves from 1.973 to 3.090 m. The closest V04 fixed work clears a 3 m line by only 68 mm. Confirm road classification, widening, levels, shade and step treatment before freezing the layout.',211)
    label(190,175,'ST-01    /    North lawn option',16,'Title')
    y=186
    for msg in [
        'Check for public sewerage first. The 2.80 × 1.50 m rectangle is a space reservation with no assigned capacity. It leaves the parking area free and sits 17.10 m from water storage and 26.62 m from the pond.',
        'Survey domestic wells on this and neighbouring plots. The dashed zone shows the 7.5 m search from the outside of the reserve under Rule 75. Check every waste pit separately. Confirm Rules 75 and 79 with the Corporation.',
        'The reserve is 1.51 m from the north edge but only 1.05 m from the ground bay. Its edge aligns with the upper slab. Check support, shoring, roots and safe desludging access. Confirm the reported eastward fall with surveyed inverts, seasonal groundwater and a treatment study. No soak pit or outfall is assumed.']:
        y=note(190,y,msg,211)+5
    assert y<273,y
    c.showPage()
    def diagram(kinds,level,origin,k,bg='floor'):
        def xy(x,y,*z):return origin[0]+k*x,origin[1]+k*y
        def polygon(pts,fillcol,col=HAIR,w=.14):
            path(c,[xy(*p) for p in pts],col,w,fillcol,True)
        if bg=='site':
            ring=model['plot']
            for (u,v),(a,b) in pairwise(ring+ring[:1]):
                if min(v,b)>27.5:continue
                if v>b:u,v,a,b=a,b,u,v
                if b>27.5:a,b=u+(a-u)*(27.5-v)/(b-v),27.5
                rule(*xy(u,v),*xy(a,b),MUTED,.27)
            for part in ('pond','tank'):
                polygon(rectangle(*site[part]),'#D9E5E5')
            polygon(footprint(next(o for o in model['objects'] if o['name']=='Carport roof')),MIST)
            for a,b,title in [(1.75,18,'TANK'),(8.5,18.4,'PARKING'),(8.7,26,'POND')]:
                label(*xy(a,b),title,8,'Bold',MUTED,'mid')
        if level in (None,0):
            if 'waste' in kinds:polygon(rectangle(*SEPTIC),'#F2D5C5',CLAY)
            if 'rain' in kinds:polygon(rectangle(*site['tank']),'#BFE5E0',SEA)
        for ob in model['objects']:
            if ob['level']!=(level or 0) or 'center' not in ob:continue
            if ob['name']=='Floor slab':polygon(footprint(ob),WHITE)
        for ob in model['objects']:
            if ob['name']=='PV module' and level==2:polygon(footprint(ob),None,MUTED)
            if ob['level']!=(level or 0) or 'center' not in ob:continue
            if ob['name']=='Wall':polygon(footprint(ob),'#ACBFBA','#78958D')
            if ob['name'] in ('WC','Shower tray','Washbasin','Laundry sink','Stair tread','Bed','Kitchen counter','Hob','Dining table','PV module','Work desk','Half landing','Wardrobe','Sofa'):
                polygon(footprint(ob),None,'#CDD5CF',.19)
        for wall in model['walls']:
            if wall['level']!=(level or 0):continue
            a,b=wall['a'];u,w=wall['b']
            for op in wall['openings']:
                t=op['start'];end=t+op['w']
                if a==u:rule(*xy(a,b+t),*xy(a,b+end),MUTED,.18,[1,.8])
                else:rule(*xy(a+t,b),*xy(a+end,b),MUTED,.18,[1,.8])
        lo,hi=((-9,18) if level is None else [(-9,3.10),(3.10,6.40),(6.40,18)][level])
        for key in kinds:
            for r in systems[key]['routes']:
                for a,b in pairwise(r['points']):
                    if a[2]>b[2]:a,b=b,a
                    if a[2]>=hi or b[2]<lo:continue
                    if a[:2]==b[:2]:
                        dot(*xy(*a),.97,WHITE,colors[key]);continue
                    assert lo<=a[2] and b[2]<hi, (key,r)
                    rule(*xy(*a),*xy(*b),colors[key],.51,[1,.6] if a[2]<-.45 else None)
            for marker in systems[key]['nodes']:
                if lo<=marker['at'][2]<hi:
                    x,y=xy(*marker['at']);ink=colors[key]
                    if marker['kind'] in ('hub','access','vent'):fill(x-1,y-1,x+1,y+1,ink)
                    else:dot(x,y,.88,ink)
        return xy
    pages=[
        ('E-01','Power and lighting',['power'],[0,1],'Electrical routes group likely service points. Keep feed, distribution, lighting, appliances and the PV interface under separate engineering review.'),
        ('P-01','Domestic water',['cold','hot'],[0,1],'Assumed lane inlet with local water heating. No rainwater connection to the drinking supply is shown.'),
        ('P-02','Waste and vent routes',['waste'],[0,1],'Check sanitary and greywater treatment with the engineer. The traced network stops at ST-01, pending a sewer decision and an approved effluent solution.'),
        ('M-01','Roof services and drainage',['power','rain','ac'],[2,None],'Left shows roof power, PV interface and vent review points. Right overlays selected roof catchments and air-conditioning drains across all floors.')]
    for code,title,kinds,levels,subtitle in pages:
        sheet(code,title,subtitle,'AT A3    /    NORTH UP')
        for j,l in enumerate(levels):
            x=15+j*202
            keys=kinds if l in (0,1) else (['power'] if l==2 else ['rain','ac'])
            outdoor=l==0 and code=='E-01'
            if l==2:keys=['power','waste']
            scale=200 if outdoor else (125 if l is None else 100)
            title='Ground and site' if outdoor else ('All levels' if l is None else ['Ground floor','First floor','Roof terrace'][l])
            label(x,57,title+'    /    1:'+str(scale),14,'Title')
            for i,key in enumerate(keys):
                u=x+101+45*i
                rule(u,57,u+8,57,colors[key],.9)
                label(u+10,57,systems[key]['title'],10,'Bold',colors[key])
            origin=(x+50,95) if outdoor else (x+23,100 if code=='P-02' else 69 if l is None else 91)
            diagram(keys,l,origin,1000/scale,'site' if outdoor else 'floor')
            if code=='P-02' and l==0:label(origin[0]+48,76.5,'ST-01',10,'Bold',CLAY,'mid')
            if l is None:label(origin[0]+14,213,'RAIN',9,'Bold',SEA,'mid')
        rule(210,56,210,239)
        rule(15,241,405,241)
        label(15,248,'LEGEND    /    SYMBOLS ARE DIAGRAMMATIC',10,'Bold',SEA)
        note(15,256,'Solid paths show service corridors. Dashes mark buried runs. Circles show points and risers. Squares mark access, vent or equipment locations. Trace named paths in the X-ray viewer.',180,10.5)
        label(217,248,'DESIGN CHECK',10,'Bold',CLAY)
        msg={'E-01':'Confirm incoming supply, load schedule, protection, isolation, earthing, wet areas, routing and PV interconnection with a licensed electrical designer.',
        'P-01':'Verify pressure, treatment, storage, backflow protection, isolation and heater safety. Confirm every fixture connection and sleeve with the plumbing team.',
        'P-02':'Verify pipe grades, traps, inspection chambers, vent heights, grease control and the separation of incompatible flows. Do not infer pipe diameters or inverts.',
        'M-01':'Check roof falls, first flush, filtration, overflow and recharge separately from condensate. Confirm discharge and collection for all three air conditioners.'}[code]
        note(217,256,msg,183,10.5)
        c.showPage()
    c.save()

if __name__=='__main__':
    page()
    issue()
