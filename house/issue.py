"""Issue A3 concept drawings. Generate coordinated hidden-line elevations, section and site CAD."""
from pathlib import Path
from collections import defaultdict
from math import hypot, atan2, degrees, cos, sin, radians, pi
import json
from shapely.geometry import box, Polygon
from shapely.ops import unary_union
from shapely import set_precision
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader, PdfWriter
from plans import (INK, BODY, SEA, CLAY, HAIR, WHITE, MUTED, PAPER, TIMBER, TILE, MIST, mm,
                   acad, text, path, rectangle, footprint, bbox, zoom, TextEntityAlignment, ezdxf)
root=Path(__file__).resolve().parents[1]
out=root/'output/house'
tmp=root/'tmp/house'
tmp.mkdir(parents=True,exist_ok=True)
s=json.loads((out/'scene.json').read_text())
plot=s['plot']
w,d=s['width'],s['depth']
def landscape():
    return Canvas(str(tmp/'Sheets.pdf'),pagesize=(420*mm,297*mm),pageCompression=1)
pdf=landscape()
pdf.setTitle('Eden Cottage   /   R02')
def label(x,y,msg,pt=11,face='Sans',c=BODY,align='left',ang=0):
    text(pdf,x,y,msg,pt,face,c,align,ang)
def rule(x,y,X,Y,c=HAIR,th=.23,dash=None):
    path(pdf,[(x,y),(X,Y)],c,th,dash=dash)
def rect(x,y,W,H,c):
    path(pdf,rectangle(x,y,x+W,y+H),None,fill=c,close=True)
def prose(x,y,string,width,pt=12,l=6,face='Sans',color=BODY):
    lines=simpleSplit(string,face,pt,width*mm)
    for line in lines:
        label(x,y,line,pt,face,color)
        y+=l
    return y
def picture(file,x,y,wx):
    h=wx*1350/2160
    pdf.drawImage(str(out/file),x*mm,(297-y-h)*mm,wx*mm,h*mm)
def sheet(code,title,scale):
    rect(0,0,420,297,PAPER)
    label(15,13,'EDEN COTTAGE',14,'Bold',INK)
    label(405,13,code+'     /     R02',11,'Bold',CLAY,'right')
    rule(15,21,405,21)
    label(15,34,title,24,'Title',INK)
    label(405,35,scale,10,'Bold',MUTED,'right')
    rule(15,276,405,276)
    label(15,284,'THIRUMALA    /    THIRUVANANTHAPURAM',10,'Bold',INK)
    label(405,284,'CONCEPT    /    NOT FOR CONSTRUCTION',10,'Bold',CLAY,'right')
def intro():
    rect(0,0,420,297,PAPER)
    label(15,14,'THIRUMALA      /      THIRUVANANTHAPURAM      /      KERALA',10.6,'Bold',INK)
    label(405,14,'HOUSE STUDY     /     R02',10.5,'Bold',CLAY,'right')
    rule(15,22,405,22)
    picture('Exterior.png',15,34,258)
    label(15,201,'01     /     East entrance from the lane',10.5,'Bold',MUTED)
    label(15,225,'A direct approach from the east',24,'Title',INK)
    prose(15,240,'The pedestrian gate, porch steps and east-facing door share one line. Walk west past the stair, then turn right into the living room. The north window seat looks out to the garden beneath a double-height opening. A separate sliding gate serves the two covered parking bays farther south.',251,13.6,6.8)
    label(288,48,'Eden Cottage',34,'Title',INK)
    label(289,66,'THREE BEDROOMS    /    OFFICE + CINEMA',10.3,'Bold',CLAY)
    label(289,78,'Two floors and a usable roof terrace',13.5,'Sans',BODY)
    rule(289,90,405,90)
    label(289,103,'ENCLOSED HOUSE',10,'Bold',MUTED)
    label(405,103,'m²             sq ft',10,'Bold',MUTED,'right')
    for i,(a,b,c) in enumerate([('Ground floor','135.70','1,461'),('First floor','124.15','1,336'),('Living floors','259.85','2,797'),('Roof stair enclosure','15.49','167'),('Including roof stair','275.34','2,964')]):
        y=116+i*11
        face='Bold' if i in (2,4) else 'Sans'
        for x,msg,align in [(289,a,'left'),(378,b,'right'),(405,c,'right')]:
            label(x,y,msg,12.4,face,INK,align)
    rule(289,169,405,169)
    prose(289,179,'Measured to the external wall faces. Stairs count on each level. The first floor excludes the void over the window nook and south balcony. These are design areas for comparison.',116,10.9,5)
    label(289,213,'OUTDOOR AREAS SHOWN SEPARATELY',10,'Bold',CLAY)
    for i,(a,b) in enumerate([('Open roof incl. pergola','120.21 m²'),('Two balconies','12.42 m²'),('Two-car canopy footprint','40.44 m²')]):
        label(289,225+i*9,a,11.3)
        label(405,225+i*9,b,11.3,'Bold',INK,'right')
    prose(289,256,'The carport alone adds about 435 sq ft of cover. Confirm what counts toward local floor area before costing.',116,10.3,4.7,'Sans',MUTED)
    rule(15,276,405,276)
    label(15,284,'FAMILY REVIEW     /     SITE, PLANS, ELEVATIONS AND SECTION',10,'Bold',INK)
    label(405,284,'CONCEPT    /    NOT FOR CONSTRUCTION',10,'Bold',CLAY,'right')
    pdf.showPage()

cad=acad()
m=cad.modelspace()
for pre in ('SITE','NORTH','EAST','SOUTH','WEST','CUT'):
    for k,color,lw in [('PROFILE',7,35),('GLAZING',141,18),('SCREEN',32,20),('NOTES',7,18),('LEVEL',154,18),('CUT',7,50),('GROUND',92,15)]:
        cad.layers.add(pre+'-'+k,color=color,lineweight=lw)
for name,c in [('BOUNDARY',7),('GATE',32),('ACCESS',32),('TANK',141),('POULTRY',34),('POND',151)]:
    cad.layers.add('SITE-'+name,color=c,lineweight=25)
def elept(p):return (round((offset+p[0])*1000,3),round(p[1]*1000,3))
def pol(points,pre,layer='PROFILE',closed=True,dashed=False):
    if len(points)<2:return
    pts=[elept(pt) for pt in points]
    att={'layer':pre+'-'+layer}
    if dashed: att.update(linetype='EC-DASH',ltscale=3)
    if len(pts)==2:m.add_line(*pts,dxfattribs=att)
    else:m.add_lwpolyline(pts,close=closed,dxfattribs=att)
def txt(pre,p,msg,h=185,rot=0):
    m.add_text(msg,height=h,rotation=rot,dxfattribs={'layer':pre+'-NOTES'}).set_placement(elept(p),align=TextEntityAlignment.MIDDLE_CENTER)
def entry_detail(lane):
    """A twice-scale crop of the approach, with the gate leaves partly open."""
    label(187,51,'East entrance',15.5,'Title',INK)
    label(294,51,'1:100',10,'Bold',MUTED,'right')
    axis=s['site']['entryAxis']
    def xy(x,y):return 187+(x-8)*10,84+(y-axis)*10
    def shape(points,fill,c=MUTED,lw=.15):
        path(pdf,[xy(x,y) for x,y in points],c,lw,fill,True)
    def line(points,c=CLAY,lw=.23,dash=None):
        path(pdf,[xy(x,y) for x,y in points],c,lw,dash=dash)
    def lbl(x,y,msg,pt=9,c=INK):
        label(*xy(x,y),msg,pt,'Bold',c,'mid')
    rect(187,62.8,38,43.5,WHITE)
    shape(rectangle(w,5.1,lane,9.45),'#E2EBD9',None)
    shape(rectangle(lane,5.1,lane+3.6,9.45),'#E1E1D9',None)
    shape(rectangle(13.61,5.1,14.60,9.45),'#EDE8DC',None)
    for y,Y in ((5.1,6.52),(7.92,9.45)):
        shape(rectangle(w-.2,y,w,Y),INK,INK)
    shape(rectangle(9.275,6.075,w-.2,6.225),INK,INK)
    for y,Y in ((5.1,5.84),(8.6,9.45)):
        shape(rectangle(14.72,y,14.88,Y),INK,INK)
    for o in s['objects']:
        if o['name'] in ('Entry path','Porch tread'):
            shape(footprint(o),'#F2EBDE')
    for o in s['objects']:
        if o['name'] in ('Portal pier','Gate pier') and o['center'][1]<10:
            shape(footprint(o),INK,INK)
        if o['name']=='Pedestrian gate' and o['size'][1]==1 and o['center'][2]<0:
            shape(footprint(o),CLAY,CLAY)
    line([(10.30,6.52),(11.7,6.52)],lw=.44)
    line([(11.7-1.4*cos(radians(a)),6.52+1.4*sin(radians(a))) for a in range(0,91,3)],lw=.16)
    line([(17.8,axis),(8.28,axis)],lw=.36,dash=[1.9,.78])
    for x in (8.25,12.03,15.57):
        shape([(x,axis),(x+.48,axis-.18),(x+.48,axis+.18)],CLAY,CLAY)
    lbl(9.3,6.68,'Foyer',9.6)
    lbl(9.25,7.86,'To living room',9,CLAY)
    lbl(12.56,5.53,'Porch',9.2)
    lbl(16.84,5.53,'Lane',9.2)
    lbl(16.82,7.95,'2.00 m gate',9.4)
    lbl(10.06,8.43,'1.40 m door',9.4)
    lbl(13.26,8.97,'3 rises',9.4)
    for x in (11.8,lane):
        line([(x,9.55),(x,10.22)],MUTED,.16)
        line([(x-.11,10.17),(x+.11,9.95)],INK,.23)
    line([(11.8,10.06),(lane,10.06)],MUTED,.16)
    lbl((11.8+lane)/2,9.76,'3.21 m',9.6)
    label(187,121,'Gate and door centres sit 7.22 m south of the north wall.',10.1,'Sans',MUTED)
def site():
    global offset
    offset=0
    sheet('S-01','Site and approach','1:200 AT A3    /    METRES    /    NORTH UP')
    k=5
    def xy(x,y):return (64+x*k,76+y*k)
    def shape(points,color,c=INK,lw=.18,layer='PROFILE',closed=True,dash=None):
        path(pdf,[xy(x,y) for x,y in points],c,lw,color,closed,dash)
        if layer:pol([(x,-y) for x,y in points],'SITE',layer,closed,bool(dash))
    def lbl(x,y,name,pt=9,face='Bold',co=INK,rot=0,cadlabel=True):
        label(*xy(x,y),name,pt,face,co,'mid',rot)
        if cadlabel:txt('SITE',(x,-y),name.replace('·','/').replace('×','x').replace('²','2'),pt*45,rot)
    road=s['road']
    lane=road[0][0]
    shape(rectangle(lane,-6.12,lane+3.6,road[2][1]),'#E1E1D9',MUTED)
    shape(plot,'#E2EBD9',MUTED,.17)
    # Footprint references use the local site grid. S-01 is a concept fit.
    ring=s['site']['compoundAxis']
    shape([ring[1],ring[0],ring[3],ring[2]],None,INK,.66,'BOUNDARY',False)
    for y1,y2 in ((ring[1][1],5.84),(8.60,14.52),(21.93,ring[2][1])):
        shape([(14.8,y1),(14.8,y2)],None,INK,.66,'BOUNDARY',False)
    for p in s['plants']:
        if p['z']>=0 or p['h']<4: continue
        x,y=p['x'],p['y']
        rad=min(p['h']*.185,1.27)
        pts=[(x+rad*cos(radians(i)),y+rad*sin(radians(i))) for i in range(0,360,15)]
        shape(pts,'#C3D4B7','#81A07A',.12,'GROUND')
        for i in range(0,360,60):
            shape([(x,y),(x+.83*rad*cos(radians(i)),y+.83*rad*sin(radians(i)))],None,'#81A07A',.12,'GROUND',False)
    for ob in s['objects']:
        if ob['name'] in ('Entry path','Side path','Garden path','Patio','Drive apron','South sitting step','Garden tread','Porch tread'):
            shape(footprint(ob),'#E7E0D1','#A8A293',.118,'GROUND')
    for a,b in zip(plot,plot[1:]+plot[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        L=hypot(dx,dy)
        angle=-degrees(atan2(dy,dx))
        if angle>90:angle-=180
        if angle<-90:angle+=180
        u=(a[0]+b[0])/2+dy/L*.92;v=(a[1]+b[1])/2-dx/L*.92
        lbl(u,v,f'{L:.1f} m',10.2,'Bold',INK,angle)
        pdf.setFillColor(HexColor(INK));pdf.circle(*[val*mm for val in [xy(*a)[0],297-xy(*a)[1]]],.72*mm,stroke=0,fill=1)
    lbl(lane+2.57,2.24,'3.6 m access lane',9.5,'Bold',MUTED,90)
    lbl(lane+1.8,-6.73,'To road',8,'Bold',MUTED)
    shape([(lane+1.8,-5.64),(lane+1.35,-4.49),(lane+2.25,-4.49)],MUTED,MUTED,.12)
    shape(rectangle(0,0,w,d),WHITE,INK,.58)
    shape(rectangle(4.65,2.28,7.15,6),MIST,MUTED,.2)
    shape(rectangle(.2,.2,4.325,4.125),'#F9EEDC',MUTED,.12)
    shape(rectangle(7.445,.2,11.6,4.125),MIST,MUTED,.12)
    shape(rectangle(-.22,-1.35,4.65,0),TIMBER,INK,.2)
    for ob in s['objects']:
        if ob['name'] in ('Gate pier','Portal pier'):
            shape(footprint(ob),INK,INK,.1,'GATE')
        if ob['category']=='gate' and ob['center'][2]<0 and ob['size'][1]>.95:
            shape(footprint(ob),CLAY,CLAY,.27,'GATE')
    for a,b in [(6.22,8.22),(14.90,21.55)]:
        m.add_linear_dim(elept((lane+1.01,-a)),elept((14.8,-b)),elept((14.8,-a)),
                         angle=90,dimstyle='EC-MM',dxfattribs={'layer':'SITE-LEVEL'}).render()
    for x1,x2 in ((0,3.5),(2,6),(7.2,10.2)):
        y1,y2={0:(15.5,20.5),2:(26,31),7.2:(25,27.4)}[x1]
        m.add_linear_dim(elept((x1,-y2-.55)),elept((x1,-y2)),elept((x2,-y2)),
                         dimstyle='EC-MM',dxfattribs={'layer':'SITE-LEVEL'}).render()
        m.add_linear_dim(elept((x1-.55,-y2)),elept((x1,-y2)),elept((x1,-y1)),
                         angle=90,dimstyle='EC-MM',dxfattribs={'layer':'SITE-LEVEL'}).render()
    m.add_linear_dim(elept((11.8,-3.39)),elept((11.8,-4.2)),elept((lane,-5.38)),
                     dimstyle='EC-MM',dxfattribs={'layer':'SITE-LEVEL'}).render()
    shape([(3.93,3.15),(3.93,7.22),(16.32,7.22)],None,CLAY,.35,'ACCESS',False,[1.8,.8])
    shape([(3.93,2.86),(3.64,3.6),(4.22,3.6)],CLAY,CLAY,.12,'ACCESS')
    for x in (8.2,12.2):
        shape([(x-.25,7.22),(x+.52,6.88),(x+.52,7.56)],CLAY,CLAY,.12,'ACCESS')
    lbl(10.39,6.52,'Entry',8.4,'Bold',CLAY)
    lbl(2.1,2.2,'Living',8.1,'Bold',CLAY)
    lbl(10.06,2.2,'Bed 1',8.1,'Bold',MUTED)
    lbl(lane+1.69,8.47,'2.0 m',8.5,'Bold',CLAY)
    lbl(5.9,4.15,'Stair',8.1,'Bold',SEA,90)
    lbl(5.9,8.65,'HOUSE',11,'Bold')
    lbl(5.9,9.78,'11.80 × 11.50',8.8,'Sans')
    shape(rectangle(5.14,15.08,11.58,21.36),'#F5EADB',CLAY,.35,'PROFILE',True,[2,1])
    for y in [16.73,19.71]:
        shape(rectangle(6.17,y-.89,10.77,y+.89),WHITE,CLAY,.22)
        shape(rectangle(7.22,y-.74,9.73,y+.74),TIMBER,CLAY,.16)
        for x in [6.74,9.98]:
            for v in [y-.96,y+.78]:
                shape(rectangle(x,v,x+.48,v+.18),CLAY,CLAY,.1)
    lbl(8.31,22.49,'TWO COVERED BAYS',8.7)
    shape(rectangle(*s['site']['tank']),'#E6F0F0',SEA,.31,'TANK',True,[1.3,.63])
    for x,y in s['site']['hatches']:
        shape([(x+.37*cos(i*pi/18),y+.37*sin(i*pi/18)) for i in range(36)],WHITE,SEA,.18,'TANK')
    lbl(1.75,17.42,'BURIED',7.2,'Bold',SEA)
    lbl(1.75,18.1,'TANK',8.2,'Bold',SEA)
    lbl(1.75,18.78,'3.5 × 5.0',7.7,'Sans',SEA)
    shape(rectangle(*s['site']['run']),'#F2E3CE',CLAY,.31,'POULTRY',True,[1,.43])
    shape([(4,26),(5.04,26)],None,CLAY,.59,'POULTRY',False)
    shape(rectangle(*s['site']['coop']),'#B57D53',CLAY,.22,'POULTRY')
    lbl(4,27.12,'CHICKEN',7.8,'Bold',CLAY)
    lbl(4,27.85,'RUN',7.8,'Bold',CLAY)
    lbl(4,28.63,'4.0 × 5.0',7.7,'Sans',CLAY)
    lbl(4.95,30,'Coop',7.1,'Bold',CLAY)
    shape(rectangle(*s['site']['pondGuard']),None,INK,.2,'POND',True,[.68,.33])
    shape(rectangle(*s['site']['pond']),'#A8D4D6',SEA,.21,'POND')
    lbl(8.7,25.83,'POND',7.8,'Bold',INK)
    lbl(8.7,26.5,'3.0 × 2.4',7.5,'Sans',INK)
    lbl(7.32,23.75,'SOUTH GARDEN',8.2,'Bold',SEA)
    lbl(lane+1.64,18.21,'6.65 m gate',8.3,'Bold',CLAY,90)
    txt('SITE',(5.9,-39.2),'EDEN COTTAGE   /   S-01   /   R02   /   CONCEPT ONLY   /   NOT FOR CONSTRUCTION',318)
    lbl(5.9,-3.36,'Reported fall',8.2,'Sans',CLAY)
    shape([(2.84,-2.91),(9.44,-2.91)],None,CLAY,.31,'LEVEL',False)
    shape([(9.52,-2.91),(8.93,-3.2),(8.93,-2.62)],CLAY,CLAY,.22,'LEVEL')
    shape([(12.1,18.23),(13.1,17.82),(13.1,18.64)],CLAY,CLAY,.13,'ACCESS')
    shape([(13.1,18.23),(15.9,18.23)],None,CLAY,.39,'ACCESS',False)
    # Inward references are to the main external wall faces, not canopies.
    shape([(11.8,3.39),(lane,3.39)],None,CLAY,.24,'LEVEL',False)
    lbl(13.39,2.82,'3.21',8.3,'Bold',CLAY)
    lbl(-.89,6.65,'WEST',7.6,'Bold',MUTED,90,False)
    label(24,58,'N',13,'Bold',INK,'mid')
    path(pdf,[(24,63),(20.8,77),(24,74),(27.2,77)],INK,.2,INK,True)
    for i in range(2):rect(16+i*12.5,261,12.5,1.2,INK if not i else HAIR)
    label(16,266,'0',8.5);label(41,266,'5 m',8.5,'Sans',INK,'right')
    rule(177,46,177,265)
    entry_detail(lane)
    label(305,53,'607 m²',22,'Title',INK)
    prose(305,66,'The assumed boundary fits the reported four lengths and 6.07 ares. The lane follows its east side. Confirm bearings, legal access and spot levels on site.',98,11.6,5.3)
    prose(305,98,'The wall face is 3.21 m from the east boundary. The porch projects into this gap. Verify all clearances and projections locally.',98,11.6,5.3)
    rule(187,130,405,130)
    for i,(title,body) in enumerate([
        ('A straight approach','The 2.00 m pedestrian gate aligns with the 1.40 m east door. Cross the porch, continue west past the stairs and turn north into the living room. The second gate slides aside for two covered parking bays. Test turning paths before fixing the posts.'),
        ('Water storage','Reserve 3.50 × 5.00 m west of the carport for a buried tank, outside both vehicle paths. Keep both hatches accessible. The engineer must confirm tank capacity, depth, soil conditions, support, overflow and drainage.'),
        ('A separate garden enclosure','A 4.00 × 5.00 m mesh run surrounds the chicken coop. A separate guard encloses the 3.00 × 2.40 m pond. Review the barriers, access gates, cleaning routes and separation of runoff with the local design team.'),
        ('Boundary and drainage','A perimeter wall links the two gates. Check the wall, foundations and lane visibility with the local team. The site reportedly falls east. The slope, retaining needs and outlet levels remain unverified.')]):
        x=187+115*(i%2);y=140+66*(i//2)
        label(x,y,title,15.2,'Title',INK)
        prose(x,y+10,body,102,11.55,5.5)
    pdf.showPage()

# Orthographic projections using an opaque hidden-line pass. All levels in metres.
colors={'white':'#F7F6F1','ivory':'#E5E3D6','ash':'#BEB7AB','wall':'#EBE9DF',
    'teak':'#C28B60','walnut':'#825435','oak':'#D5AE7A','stone':'#626961',
    'metal':'#364541','bronze':'#684E33','glass':'#BED9DC','frost':'#D1E1DF',
    'glow':'#FEE49B','paving':'#C8C5B8','clay':'#BC755A','black':'#222B29'}
def shapes(geom):
    if geom.is_empty: return
    if geom.geom_type=='Polygon':
        if geom.area>.000008:yield geom
    elif hasattr(geom,'geoms'):
        for g in geom.geoms:yield from shapes(g)
def projection(name):
    section=(name=='CUT')
    pieces=[]
    for o in s['objects']:
        if o['level']==-1 or o['category'] in ('canopy','site','gate') or o['kind']=='poly':continue
        if o['category']=='furniture' and (not section or o['center'][0]>7.3 or o['center'][1]<1.9):continue
        p=footprint(o)
        x,y,X,Y=min(t[0] for t in p),min(t[1] for t in p),max(t[0] for t in p),max(t[1] for t in p)
        z=o['center'][2];r=o['size'][2]/2
        za=max(-.45,z-r);zb=z+r
        if zb<=za:continue
        cut=False
        if section:
            if X<5.24:continue
            cut=x<=5.24
        a,b,depth={'NORTH':(w-X,w-x,y),'SOUTH':(x,X,-Y),'WEST':(y,Y,x),
                   'EAST':(d-Y,d-y,-X),'CUT':(y,Y,max(x,5.24))}[name]
        mat=o['mat']
        if section and not cut and o['name'] in ('Stair balustrade','Stair grip','Landing rail','Guard cap','Stairwell guard'):continue
        if section and not cut and o['category']=='rail' and mat=='glass':continue
        color=colors.get(mat,'#EDE9DB')
        key='PROFILE'
        if mat in ('teak','walnut','oak'):key='SCREEN'
        if mat in ('glass','frost'):key='GLAZING'
        if cut and o['category'] in ('wall','slab','stair','roof'):color=INK;key='CUT'
        if section and not cut and key=='PROFILE':color='#E5E8DF'
        if section and not cut and mat=='stone':color='#B4BAAE'
        if section and not cut and mat=='teak':color='#DABDA2'
        if o['category']=='rail' and mat=='glass':color='#D1E4E2'
        pieces.append((float(depth),key,color,set_precision(box(a,za,b,zb),.001)))
    covered=Polygon()
    groups=defaultdict(list)
    for dep,key,color,g in sorted(pieces,key=lambda p:p[0]):
        seen=g.difference(covered)
        if seen.area>.000001:groups[(key,color)].append(seen)
        covered=covered.union(g)
    for (key,color),parts in groups.items():
        for g in shapes(unary_union(parts)):
            yield key,color,g.simplify(.0006)
def draw(name,origin,scale,baseY,extent):
    global offset
    offset=24000/1000+('NORTH','EAST','SOUTH','WEST','CUT').index(name)*23
    k=1000/scale;left=origin
    def pt(x,z):return (origin+x*k,baseY-z*k)
    def loop(points,mode):
        pol(points,name,mode)
        return [pt(x,z) for x,z in points]
    # Fine level datums on the far side.
    for z,desc in [(0,'±0.00'),(3.30,'+3.30'),(6.60,'+6.60'),(9.51,'+9.51')]:
        u=extent+1.69
        X,Y=pt(u,z)
        rule(*pt(-1.3,z),X,Y,'#B9C2B9',.105,[1.5,1.35])
        label(X+2.1,Y-1.76,desc,8.6,'Bold',SEA)
        rule(X-.7,Y,X+10.84,Y,SEA,.15)
        path(pdf,[(X-.68,Y),(X+1.65,Y-1.45),(X+1.65,Y)],None,fill=SEA,close=True)
        pol([(u,z),(u+1.0,z)],name,'LEVEL',False)
        txt(name,(u+.57,z+.17),desc.replace('±','+'),149)
    for mode,c,geo in projection(name):
        points=loop(list(geo.exterior.coords)[:-1],mode)
        curves=[points]+[loop(list(i.coords)[:-1],mode) for i in geo.interiors]
        p=pdf.beginPath()
        for cur in curves:
            for j,(x,y) in enumerate(cur):(p.lineTo if j else p.moveTo)(x*mm,(297-y)*mm)
            p.close()
        pdf.setStrokeColor(HexColor(INK if mode=='CUT' else '#475751'))
        pdf.setLineWidth(mm*(.22 if mode=='CUT' else .125))
        pdf.setFillColor(HexColor(c))
        pdf.drawPath(p,stroke=1,fill=1,fillMode=0)
    for line in [[(-1.52,-.45),(extent+1.33,-.45)]]:
        path(pdf,[pt(x,z) for x,z in line],INK,.39)
        pol(line,name,'GROUND',False)
    # DXF includes true native dimensions for the building profile.
    for z,Z in [(0,3.3),(3.3,6.6),(6.6,9.51)]:
        m.add_linear_dim(elept((-2.32,z)),elept((0,z)),elept((0,Z)),angle=90,dimstyle='EC-MM',dxfattribs={'layer':name+'-LEVEL'}).render()
    m.add_linear_dim(elept((0,-1.4)),elept((0,0)),elept((extent,0)),dimstyle='EC-MM',dxfattribs={'layer':name+'-LEVEL'}).render()
    txt(name,(extent/2,-2.09),('SECTION A-A' if name=='CUT' else name+' ELEVATION')+'  /  R02  /  NOT FOR CONSTRUCTION',236)
    for x in [0,extent]:
        rule(*pt(x,-.68),*pt(x,-1.29),MUTED,.14)
        X,Y=pt(x,-1.16)
        rule(X-1.1,Y+1.1,X+1.1,Y-1.1,INK,.21)
    rule(*pt(0,-1.16),*pt(extent,-1.16),MUTED,.16)
    label(*pt(extent/2,-.90),f'{extent:.2f} m',10.7,'Bold',INK,'mid')
def frontage():
    """East orthographic view of the compound, clipped to the lane-side walls."""
    global offset
    offset=140
    length=plot[2][1]-plot[1][1]
    def u(y):return plot[2][1]-y
    def pos(x,z):return 15+10*x,264-10*(z+.45)
    parts=[]
    for o in s['objects']:
        if o['level']!=-1 or o['kind']=='poly':continue
        x,y,z=o['center']
        if x<14.4 or not o['name'].startswith(('Compound','Pier','Wall light','Pedestrian gate','Vehicle gate','Gate','Entry call')):continue
        h=o['size'][2]
        f=footprint(o)
        pts=rectangle(u(max(v for _,v in f)),max(-.45,z-h/2),u(min(v for _,v in f)),z+h/2)
        parts.append((max(p for p,_ in f),pts,o))
    for _,pts,o in sorted(parts,key=lambda p:p[0]):
        c=colors.get(o['mat'],'#B96A41')
        path(pdf,[pos(x,z) for x,z in pts],'#475751',.10,c,True)
        pol(pts,'SITE','GATE' if o['name'].startswith(('Gate','Entry','Pedestrian','Vehicle')) else 'BOUNDARY')
    label(15,241,'EAST BOUNDARY    /    VIEW FROM THE LANE',9.6,'Bold',CLAY)
    rule(*pos(0,-.45),*pos(length,-.45),INK,.32)
    pol([(0,-.45),(length,-.45)],'SITE','GROUND',False)
    for key,heading in [('pedestrianGate','Pedestrian gate'),('vehicleGate','Sliding vehicle gate')]:
        _,a,_,b=s['site'][key]
        x=u((a+b)/2)
        label(*pos(x,-1.06),f'{heading}    /    {b-a:.2f} m',10.2,'Bold',INK,'mid')
        m.add_linear_dim(elept((x,-1.08)),elept((u(b),-.45)),elept((u(a),-.45)),
                         dimstyle='EC-MM',dxfattribs={'layer':'SITE-LEVEL'}).render()
        txt('SITE',(x,-1.57),heading.upper(),175)
    txt('SITE',(length/2,-2.3),'EAST BOUNDARY   /   R02   /   NOT FOR CONSTRUCTION',232)
    prose(344,243,'Widths are between piers. The pedestrian gate is partly open. Check sliding tracks and vehicle turns on site.',61,10.8,5.4,'Sans',MUTED)
def elevation(sheetid,names):
    east='EAST' in names
    sheet(sheetid,('North and east elevations' if east else 'Garden and west side'),'1:100 AT A3    /    LEVELS IN METRES    /    '+('HOUSE AND GATES' if east else 'HOUSE ONLY'))
    narr={
      'NORTH':('North    /    Window nook','Tall timber fins filter light into the double-height window nook. The balcony shades the living room to the right. The central glazing has no exterior door or steps.'),
      'EAST':('East    /    Main entrance','Three rises lead from the pedestrian gate to the covered porch. The 1.40 m door opens into the foyer between the bathroom screen and the dining window.'),
      'SOUTH':('South    /    Garden','The kitchen sink overlooks the garden. A separate service door links the kitchen to the carport. Dining sliders lead to the terrace, with the family balcony above.'),
      'WEST':('West    /    High side','The upper slab and roof project over the west-facing openings. Review late-afternoon heat and glare on site before choosing operable screens and glazing.')}
    for i,n in enumerate(names):
        x=15+i*200
        label(x,55,narr[n][0],15.5,'Title',INK)
        draw(n,x+(35 if n in ('WEST','EAST') else 30),100,169,w if n in ('NORTH','SOUTH') else d)
        rule(x,197,x+190,197)
        prose(x,207,narr[n][1],185,12.6,6)
    rule(15,235,405,235)
    if east:
        frontage()
        pdf.showPage()
        return
    label(15,248,'MATERIAL STUDY',10.6,'Bold',CLAY)
    for i,(tag,c) in enumerate([('Light render','#EBE9DF'),('Stone','#626961'),('Timber fins','#C28B60'),('Metalwork','#364541'),('Glazing','#BED9DC')]):
        x=15+i*51
        rect(x,256,9,7,c);label(x+12,259.5,tag,10.5)
    prose(280,247,'The dotted lines mark floor and roof levels relative to the ground-floor finish. The ground line is illustrative. Glass is tinted here to show its extent.',125,11.2,5.45,'Sans',MUTED)
    pdf.showPage()
def section():
    sheet('A-301','Stair and roof section','1:60 AT A3    /    METRES    /    SECTION AT 5.24 m EAST OF WEST FACE')
    draw('CUT',52,60,223,d)
    label(19,63,'NORTH',10,'Bold',CLAY);label(258,63,'SOUTH',10,'Bold',CLAY)
    # Indicate the hidden return flights with dashed edges above the cut treads.
    for l in (0,1):
        steps=[(3.48,1.65+l*3.3)]
        for i in range(1,11):
            xx=3.48+(i-1)*.28
            steps.append((xx,l*3.3+1.65+.165*i))
            if i<10:steps.append((xx+.28,l*3.3+1.65+.165*i))
        path(pdf,[(52+1000*x/60,223-1000*z/60) for x,z in steps],SEA,.28,dash=[1.2,.61])
        m.add_lwpolyline([elept(p) for p in steps],dxfattribs={'layer':'CUT-LEVEL','linetype':'EC-DASH'})
    label(71,202,'Window nook',10.5,'Bold',SEA,'mid')
    label(172,178,'Entry hall',10.5,'Bold',SEA,'mid')
    label(169,149,'Lounge',10.5,'Bold',SEA,'mid')
    label(213,86,'Roof terrace',10.5,'Bold',SEA,'mid')
    label(52,256,'Looking east through the west stair flight. Dashes trace the return flights behind the central spine.',11.1,'Sans',MUTED)
    rule(290,51,290,262)
    for i,(head,body) in enumerate([
        ('A continuous stair','The west flight climbs north from the entry hall. Turn at the half landing and return south to the next level. Repeat the same route to the roof.'),
        ('Indicative dimensions','Each 3.30 m rise has 20 risers at 165 mm. Each flight has nine 280 mm treads. The flight width is about 1.19 m before rail detailing. The turning landing is 1.20 m deep.'),
        ('Before construction','The model assumes a 450 mm plinth above a flat reference plane. A measured site section must set the actual plinth, access steps and drainage. Check beam depths, stair headroom, handrails and guarding with the design team.')]):
        y=[61,120,188][i]
        label(300,y,head,15.5,'Title',INK)
        prose(300,y+11,body,103,12,5.9)
    pdf.showPage()
def notes():
    sheet('R-02','Decisions for the next design review','CONCEPT R02     /     COORDINATION NOTES')
    picture('Garden.png',15,51,202)
    label(15,184,'View over the carport and south garden',10.7,'Bold',MUTED)
    label(15,203,'A path through the south garden',19,'Title',INK)
    prose(15,216,'The path passes between the buried water tank and covered parking. It leads to the chicken run and branches toward the guarded pond. Locate the hatches, plan cleaning access and confirm how each area drains before fixing the garden layout.',196,12.8,6.12)
    label(15,255,'Explore the house online',12,'Bold',SEA)
    label(15,264,'jedix420.github.io/edencottage/',11.5,'Sans',SEA)
    pdf.linkURL('https://jedix420.github.io/edencottage/',(15*mm,30*mm,90*mm,46*mm),relative=0,thickness=0)
    rule(228,48,228,266)
    for i,(head,body) in enumerate([
        ('Test daily routes','Walk the straight approach from the east gate through the foyer. Turn north into the living room. Test the separate route from parking to the kitchen in rain. Discuss step-free access and overhead cover.'),
        ('Plan for monsoon rain','Allow for roof falls, waterproofing upstands, overflow routes, accessible outlets and separate drainage for planted areas. Keep the terrace maintenance route clear. Size rainwater handling after checking local data.'),
        ('Coordinate five bathrooms','The two northern wet areas align between floors. The office bathroom sits over the east foyer. Check the service shaft, pipe routes and ceiling clearances above the entrance. Keep the plumbing accessible.'),
        ('Confirm buildability','Ask the local architect and engineers to check the applicable master plan and building rules, soil and structure, services, fire and egress, boundary offsets and terrace loading. The study includes no structural design or permit approval.')]):
        y=[53,104,157,208][i]
        label(239,y,'0'+str(i+1),11,'Bold',CLAY)
        label(251,y,head,15.3,'Title',INK)
        prose(251,y+9,body,151,11.6,5.46)
    for x,name,url in [(239,'Corporation planning documents','https://lsgd.kerala.gov.in/town-plans/tp-thiruvananthapuram-corporation/'),(332,'Kerala rules amendment','https://lsgd.kerala.gov.in/wp-content/uploads/lsgd_orders_pdf/gz20251029_39867.pdf')]:
        label(x,264,name,10.5,'Bold',SEA)
        pdf.linkURL(url,(x*mm,29*mm,(x+68)*mm,38*mm),relative=0,thickness=0)
    pdf.showPage()
if __name__=='__main__':
    intro();site();elevation('A-201',['NORTH','EAST']);elevation('A-202',['SOUTH','WEST']);section();notes()
    pdf.save()
    extent=bbox.extents(m)
    m.dxf.extmin,m.dxf.extmax=extent.extmin,extent.extmax
    zoom.center(m,extent.center,extent.size*1.14)
    extra=out/'Site-and-elevations.dxf'
    cad.saveas(extra,fmt='asc')
    review=ezdxf.readfile(extra).audit()
    assert not review.has_errors and not review.has_fixes
    writer=PdfWriter()
    writer.append(str(tmp/'Sheets.pdf'),pages=(0,2))
    writer.append(str(out/'Plans.pdf'))
    writer.append(str(tmp/'Sheets.pdf'),pages=(2,6))
    for i,n in enumerate(['Eden Cottage','Site and approach','Ground floor','First floor','Roof terrace','North and east','South and west','Section','Design review']):
        writer.add_outline_item(title=n,page_number=i)
    writer.compress_identical_objects()
    writer.add_metadata({'/Title':'Eden Cottage | Thirumala – Concept R02','/Author':'Eden Cottage'})
    with (out/'Eden-Cottage.pdf').open('wb') as f:writer.write(f)
    print('Created',len(writer.pages),'sheets. Verified',len(m),'CAD entities.')
