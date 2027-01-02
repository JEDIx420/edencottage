"""Issue the three A3 plan sheets and the corresponding editable CAD views."""
import json
from collections import Counter, defaultdict
from re import sub
from math import atan2, cos, degrees, pi, radians, sin
from pathlib import Path

import ezdxf
from ezdxf import bbox, units, zoom
from ezdxf.enums import TextEntityAlignment
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from shapely import affinity
from shapely.geometry import MultiPoint, Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/house'
for family, file, index in [('Sans','PTSans',0), ('Bold','PTSans',7), ('Title','PTSerif',0)]:
    pdfmetrics.registerFont(TTFont(family, f'/System/Library/Fonts/Supplemental/{file}.ttc', subfontIndex=index))

INK, BODY, SEA, CLAY = '#123D36', '#1F3633', '#15675C', '#9A452C'
PAPER, HAIR, MUTED, WHITE = '#FCFBF6', '#B7CAC2', '#4C6661', '#FFFFFF'
TIMBER, TILE, MIST = '#E8D9C6', '#E6EFEE', '#EBF0E9'
SOLAR = '#235677'
LAYERS = {'WALL':(7,50), 'WINDOW':(141,30), 'DOOR':(32,25), 'DIMS':(154,18),
          'NOTES':(7,25), 'FURN':(8,15), 'TAGS':(33,18), 'STAIR':(7,25),
          'RAIL':(74,25), 'SLAB':(9,18), 'OVER':(8,13), 'ROOF':(7,25),
          'FIXT':(152,18), 'LAND':(94,13), 'ROUTE':(32,18), 'GATE':(7,25),
          'OPENINGS':(154,18), 'PV':(153,25)}
TITLES = ['Ground floor','First floor','Roof terrace']
PREFIX = ['G','F','R']

def text(pdf, x, y, msg, pt=9, face='Sans', color=BODY, align='left', rot=0):
    """Paper positions in millimetres, referenced to the top edge."""
    pdf.saveState()
    pdf.translate(mm*x, mm*(297-y))
    pdf.rotate(rot)
    pdf.setFillColor(HexColor(color))
    pdf.setFont(face, pt)
    {'left':pdf.drawString, 'right':pdf.drawRightString, 'mid':pdf.drawCentredString}[align](0, -pt*.325, msg)
    pdf.restoreState()


def path(pdf, points, stroke=INK, line=.18, fill=None, close=False, dash=None):
    pdf.saveState()
    if stroke:
        pdf.setStrokeColor(HexColor(stroke))
        pdf.setLineWidth(mm*line)
    if fill:
        pdf.setFillColor(HexColor(fill))
    if dash:
        pdf.setDash([mm*v for v in dash])
    p=pdf.beginPath()
    for j,(x,y) in enumerate(points):
        (p.lineTo if j else p.moveTo)(x*mm,(297-y)*mm)
    if close:
        p.close()
    pdf.drawPath(p, stroke=bool(stroke), fill=bool(fill))
    pdf.restoreState()


def rectangle(x1, y1, x2, y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]


def footprint(o):
    if o['kind']=='poly':
        return o['pts']
    x,y,z=o['center']
    w,h,depth=o['size']
    if o.get('tilt'):
        tilt=radians(o['tilt'])
        h=h*cos(tilt)+depth*abs(sin(tilt))
    if o['kind']=='box':
        shape=box(x-w/2,y-h/2,x+w/2,y+h/2)
    else:
        shape=affinity.scale(Point(x,y).buffer(1, quad_segs=12), w/2,h/2)
    if o.get('angle'):
        shape=affinity.rotate(shape, o['angle'])
    return list(shape.exterior.coords)[:-1]


def acad():
    d=ezdxf.new('R2010', units=units.MM)
    d.linetypes.add('EC-DASH',pattern=[120,80,-40])
    for pre in PREFIX:
        for name,(color,weight) in LAYERS.items():
            d.layers.add(f'{pre}-{name}',color=color,lineweight=weight,
                         linetype='EC-DASH' if name in ('OVER','ROUTE') else 'Continuous')
    d.dimstyles.new('EC-MM', dxfattribs=dict(
        dimlfac=1,dimdec=0,dimtxt=104,dimasz=68,dimgap=35,dimtad=1,dimtsz=55,
        dimexo=60,dimexe=58,dimscale=1,dimtxsty='Standard'))
    return d


class Plan:
    def __init__(self, doc, pdf, scene, level):
        self.m, self.pdf, self.scene, self.level = doc.modelspace(), pdf, scene, level
        self.pre=PREFIX[level]
        self.w, self.d = scene['width'],scene['depth']
        self.rooms, self.walls, self.objects = (
            [o for o in scene[key] if o['level']==level] for key in ('rooms','walls','objects'))
        self.scale=60
        self.k=1000/self.scale
        self.origin=(28.2,43.5) if level==0 else (142-self.k*self.w/2, [0,49.3,47][level])
        self.catalog={}
        for w in scene['walls']:
            for op in w['openings']:
                if op['kind'] in ('window','slider'):
                    key=(op['kind'],round(op['w']*1000),round(op['h']*1000),round(op['sill']*1000))
                    if key not in self.catalog:
                        prefix='S' if op['kind']=='slider' else 'W'
                        self.catalog[key]=prefix+str(1+sum(k[0]==key[0] for k in self.catalog))
        self.inserts=0
        self.types={}
        self.counts=Counter()
        self.tags=[]
        self.modules=[o for o in scene['objects'] if o['name']=='PV module']
        if level==2:
            assert len(self.modules)==scene['solar']['count']==10
            assert scene['solar']['ratedW']==500 and scene['solar']['azimuth']==180
            assert all([round(t*1000) for t in o['size']]==[1961,1134,35] and o.get('tilt')==6 and
                       not o.get('angle') for o in self.modules)
            self.array=MultiPoint([p for o in self.modules for p in footprint(o)]).bounds

    def p(self, xy):
        return self.origin[0]+xy[0]*self.k, self.origin[1]+xy[1]*self.k

    def cad(self, xy):
        return (round(20000*self.level + 1000*xy[0],4), round(-1000*xy[1],4))

    def att(self, layer):
        return {'layer':f'{self.pre}-{layer}'}

    def line(self, coords, layer=None, stroke=INK, weight=.18, fill=None, close=False, dash=None):
        path(self.pdf, [self.p(pt) for pt in coords], stroke, weight, fill, close, dash)
        if layer:
            points=[self.cad(pt) for pt in coords]
            if len(points)==2:
                self.m.add_line(*points, dxfattribs=self.att(layer))
            else:
                self.m.add_lwpolyline(points, close=close, dxfattribs=self.att(layer))

    def rect(self, x1, y1, x2, y2, layer=None, stroke=None, weight=.15, fill=None, dash=None):
        self.line(rectangle(x1,y1,x2,y2), layer, stroke, weight, fill, True, dash)

    def note(self, x, y, msg, pt=9, face='Bold', color=BODY, rot=0,
             layer='NOTES', back=None, align='mid'):
        px,py=self.p((x,y))
        if back:
            w,h=pdfmetrics.stringWidth(msg,face,pt)/mm/2+.85, pt/mm*.54
            if rot: w,h=h,w
            path(self.pdf,rectangle(px-w,py-h,px+w,py+h),None,fill=back,close=True)
        text(self.pdf,px,py,msg,pt,face,color,align,rot)
        if layer:
            al={'left':TextEntityAlignment.MIDDLE_LEFT, 'right':TextEntityAlignment.MIDDLE_RIGHT,
                'mid':TextEntityAlignment.MIDDLE_CENTER}[align]
            self.m.add_text(msg.replace('×','x').replace('²','2').replace('·','/'),
                height=pt/mm*self.scale*.68, rotation=rot, dxfattribs=self.att(layer)
                ).set_placement(self.cad((x,y)),align=al)

    def dimensions(self, points, at, vertical=False):
        """Aligned tick-mark dimension chain. Points include actual witness locations."""
        for pt in points:
            a,b=pt if not vertical else pt[::-1]
            sign=1 if at>b else -1
            p,q=(a,b+sign*.06),(a,at+sign*.065)
            line=[p,q] if not vertical else [p[::-1],q[::-1]]
            self.line(line,stroke='#799188',weight=.115)
            x,y=(at,a) if vertical else (a,at)
            self.line([(x-.055,y+.055),(x+.055,y-.055)],stroke=INK,weight=.26)
        for p,q in zip(points,points[1:]):
            i,j=(p[1],q[1]) if vertical else (p[0],q[0])
            a,b=((at,i),(at,j)) if vertical else ((i,at),(j,at))
            self.line([a,b],stroke=MUTED,weight=.145)
            x,y=(at-.103,(i+j)/2) if vertical else ((i+j)/2,at-.103)
            self.note(x,y,str(round(abs(j-i)*1000)),7.8,'Sans',BODY,90 if vertical else 0,layer=None)
            self.m.add_linear_dim(self.cad(a), self.cad(q if vertical else p),
                self.cad(p if vertical else q), angle=90 if vertical else 0,
                dimstyle='EC-MM', dxfattribs=self.att('DIMS')).render()

    def opening(self, w, opening, start, end, fn, vertical):
        kind=opening['kind']
        if kind=='gap':
            return
        span=end-start
        mid=(start+end)/2
        glaz=[]
        def bar(a,b,u,v,layer,fill,stroke=INK):
            pts=[fn(a,u),fn(a,v),fn(b,v),fn(b,u)]
            if layer=='WINDOW':
                glaz.append(pts)
                layer=None
            self.line(pts,layer,stroke,.16,fill,True)
        if kind=='door':
            left=opening.get('hinge','start')=='start'
            swing=opening.get('swing',1)
            hinge=start if left else end
            stop=end if left else start
            a,b=fn(hinge,0),fn(stop,0)
            endpt=fn(hinge,span*swing)
            bar(hinge,hinge+(.04 if left else -.04),0,span*swing,'DOOR','#E0C0A2',CLAY)
            angles=[degrees(atan2(a[1]-pt[1],pt[0]-a[0])) for pt in (b,endpt)]
            if (angles[1]-angles[0])%360>180: angles.reverse()
            self.m.add_arc(self.cad(a),span*1000,*angles,dxfattribs=self.att('DOOR'))
            arc=[(a[0]+span*cos(radians(angles[0]+3*i)),
                  a[1]-span*sin(radians(angles[0]+3*i))) for i in range(31)]
            self.line(arc,stroke=CLAY,weight=.16)
            door_tag=fn(mid, .32*swing)
            if self.level==0 and vertical and w['a'][0]>11:
                door_tag=fn(mid-.27,.35*swing)
            self.note(*door_tag,str(round(span*1000)),7.2,'Sans',CLAY,layer='TAGS')
        else:
            bar(start,end,-.043,.043,'WINDOW','#D2E6E5',SEA)
            panes=max(1,round(span/1.1))
            if kind=='slider': panes=max(2,panes)
            for i in range(panes+1):
                at=start+(span-.044)*i/panes
                bar(at,at+.044,-.055,.055,'WINDOW',INK)
            if kind=='slider':
                self.line([fn(start+.1,.09),fn(mid,.09)],'TAGS',SEA,.2)
                self.line([fn(mid-.1,.04),fn(mid,.09),fn(mid-.1,.14)],'TAGS',SEA,.2)
        if kind in ('window','slider'):
            key=(kind,round(span*1000),round(opening['h']*1000),round(opening['sill']*1000))
            if key not in self.types:
                self.types[key]=self.catalog[key]
            self.counts[key]+=1
            self.symbol(f'{kind}-{self.types[key]}','WINDOW',glaz)
            x,y=fn(mid,0)
            out=-1 if (x < self.w/2 if vertical else y < self.d/2) else 1
            offset=.32
            if self.level<2 and vertical and (x<1 or x>11):
                offset=.95 if x>6 else (.84 if self.level==1 else .32)
            if self.level==1 and not vertical and y>11:
                offset=1.10
            if self.level<2 and not vertical and y<.2 and x>4.7:
                offset=.72
            self.tags.append((*fn(mid,out*offset), self.types[key]))

    def walls_cut(self):
        for w in self.walls:
            x,y=w['a']
            xx,yy=w['b']
            v=abs(xx-x)<1e-4
            length=(yy-y) if v else (xx-x)
            thick=w['t']/2
            def fn(a,b):
                return (x+b,y+a) if v else (x+a,y+b)
            last=0
            for op in sorted(w['openings'],key=lambda o:o['start'])+[None]:
                a=op['start'] if op else length
                if a>last+.001:
                    self.line([fn(last,-thick),fn(a,-thick),fn(a,thick),fn(last,thick)],
                              'WALL',INK,.22,INK,True)
                if op:
                    last=a+op['w']
                    self.opening(w,op,a,last,fn,v)
        for x,y,s in self.tags:
            self.note(x,y,s,7.3,color=CLAY,layer='TAGS',back=PAPER)

    def stair(self):
        stair=self.scene['stair']
        x,y,w,r,l,n=(stair[k] for k in ('x','y','width','run','landing','treads'))
        y0,y1=y+l,y+l+r
        mid=x+w/2
        a,b=x+w*.25,x+w*.75
        self.rect(x,y,x+w,y1,'STAIR',MUTED,.22,'#F0EFE8')
        for j in range(n+1):
            yy=y0+r*j/n
            self.line([(x,yy),(x+w,yy)],'STAIR',MUTED,.16)
        if self.level==2:
            self.rect(mid-.06,y0,mid+.06,y1,'RAIL',INK,.18,INK)
        def route(points,caption):
            self.line(points,'STAIR',CLAY,.31)
            u,v=points[-1]
            back=-.2 if v>points[-2][1] else .2
            self.line([(u-.09,v+back),(u,v),(u+.09,v+back)],'STAIR',CLAY,.31)
            self.note(points[0][0],y1-.16,caption,7.25,color=CLAY,back=WHITE)
        self.note(mid,y+l*.30,'HALF LANDING',7.5,color=CLAY,back='#F0EFE8')
        if self.level==1:
            # These are two distinct routes from this landing, one to each storey.
            route([(a,y1-.15),(a,y0-.19)],'UP')
            route([(b,y1-.15),(b,y0-.19)],'DOWN')
            self.note(a,y1+.18,'TO ROOF',7.1,color=CLAY)
            self.note(b,y1+.18,'TO GROUND',7.1,color=CLAY)
        else:
            pts=[(a,y1-.15),(a,y+l*.62),(b,y+l*.62),(b,y1-.09)]
            if self.level==2: pts.reverse()
            route(pts,'DOWN' if self.level==2 else 'UP')

    def title(self):
        pdf=self.pdf
        def hline(y,weight=.18,color=HAIR):
            path(pdf,[(292,y),(408,y)],color,weight)
        def label(x,y,msg,pt=9,face='Sans',color=BODY,align='left'):
            text(pdf,x,y,msg,pt,face,color,align)
        def right(x,y,msg,*args):
            text(pdf,x,y,msg,*args,align='right')
        path(pdf,[(282,10),(282,287)],HAIR,.23)
        label(292,15,'EDEN COTTAGE',13,'Bold',INK)
        right(408,15,f'A-10{self.level+1}    /    R03',11,'Bold',CLAY)
        label(292,23,'Thirumala, Thiruvananthapuram',10,'Sans',MUTED)
        hline(30,.24,INK)
        label(292,43,TITLES[self.level],29,'Title',INK)
        label(292,55,f"LEVEL   {self.scene['heights'][self.level]:+.2f} m",10,'Bold',SEA)
        right(408,55,f'1:{self.scale}   AT A3     /     mm',10,'Bold',SEA)
        hline(62)
        y=70
        label(292,y,'SPACE',8.5,'Bold',CLAY)
        right(383,y,'APPROX. SPAN   /   mm',8.5,'Bold',CLAY)
        right(408,y,'m²',9,'Bold',CLAY)
        for j,r in enumerate(self.rooms):
            y+=6.4 if self.level==0 else 7
            x1,y1,x2,y2=r['rect']
            name=r['name']
            label(292,y,f'{j+1:02d}',8,'Bold',MUTED)
            label(300,y,name,9.8,'Sans',INK)
            right(383,y,f'{round((x2-x1)*1000)} × {round((y2-y1)*1000)}',9.4,'Sans',BODY)
            right(408,y,f"{r['area']:.1f}",9.6,'Bold',INK)
        y+=6
        hline(y)
        y+=6
        label(292,y,['The kitchen wraps around the utility. Areas are approximate.',
                     'Bedroom 3 and the lounge are irregular. Areas are approximate.',
                     'The garden and lounge are outdoor zones. Areas are approximate.'][self.level],8.7,'Sans',MUTED)
        if self.types:
            y+=11
            label(292,y,'GLAZING',8.5,'Bold',CLAY)
            right(358,y,'WIDTH × HEIGHT',8.5,'Bold',CLAY)
            right(387,y,'SILL',8.5,'Bold',CLAY)
            right(408,y,'QTY',8.5,'Bold',CLAY)
            for key,tag in self.types.items():
                kind,span,height,sill=key
                y+=6
                label(292,y,tag,9,'Bold',INK)
                label(301,y,'Sliding' if kind=='slider' else 'Window',9,'Sans',MUTED)
                right(358,y,f'{span} × {height}',9.1,'Sans',BODY)
                right(387,y,str(sill),9,'Sans',BODY)
                right(408,y,str(self.counts[key]),9,'Bold',INK)
        assert y<=230, ('Schedule overflow',self.level,y)
        if self.level==2:
            assert y<151, ('Roof schedule overflow',y)
            a,b,c,d=self.array
            hline(151)
            label(292,160,'ROOF ELEMENTS',8.5,'Bold',CLAY)
            for j,(feature,measure) in enumerate([
                    ('Overall terrace slab','11 800 × 11 500'),
                    ('Pavilion, outside faces','2900 × 5340'),
                    ('Stair opening','2500 × 3720'),
                    ('PV canopy, plan projection',f'{round(1000*(c-a))} × {round(1000*(d-b))}')]):
                label(292,169+7*j,feature,9.5,'Sans',INK)
                right(408,169+7*j,measure,9.5,'Bold',INK)
            # Small key in the same north-up orientation as the main drawing.
            for i,o in enumerate(self.modules,1):
                u,v,U,V=Polygon(footprint(o)).bounds
                x,y=292+5*(u-a),198+5*(v-b)
                X,Y=292+5*(U-a),198+5*(V-b)
                path(pdf,rectangle(x,y,X,Y),WHITE,.22,SOLAR,True)
                label((x+X)/2,(y+Y)/2,f'{i:02}',7,'Bold',WHITE,'mid')
            label(318,200,'SOLAR SHADE    /    5.0 kWp DC    /    6° SOUTH',9,'Bold',SOLAR)
            for j,msg in enumerate([
                '10 × 500 W modules over the west lounge.',
                'Each 1961 × 1134 × 35 mm before tilt.',
                'Check frame, wind uplift, access and drainage.',
                'Confirm output against bills and site shading.']):
                label(318,207+j*5.35,msg,9.3,'Sans',BODY)
        label(292,236,'Door arcs show opening widths in mm. Door height is 2350 mm.',9,'Sans',MUTED)
        hline(242)
        notes=[
            ['Keep the dashed route to the living room clear, including',
             'when the dining chairs are pulled out.'],
            ['Bedroom 3 looks south over the garden. Use retractable',
             'blinds in the northeast office for film screenings.'],
            ['Blue dashes show the overhead array. Keep the south exit,',
             'planter drains and panel maintenance routes clear.'],
        ][self.level]
        for k,msg in enumerate(notes):
            label(292,249+k*5.3,msg,9.5,'Sans',BODY)
        label(292,264,'Stair per storey   /   20 rises at 165 mm   /   280 mm going',9,'Bold',SEA)
        hline(273,.24,INK)
        label(292,282,'CONCEPT    /    NOT FOR CONSTRUCTION',10,'Bold',CLAY)
        right(408,282,f'A-10{self.level+1}',10,'Bold',INK)

    def direction(self):
        pdf=self.pdf
        cx=18
        text(pdf,cx,13,'N',10,'Bold',INK,'mid')
        path(pdf,[(cx,17),(cx-3.3,32),(cx,29.4),(cx+3.3,32)],INK,.23,None,True)
        path(pdf,[(cx,17),(cx-3.3,32),(cx,29.4)],None,fill=INK,close=True)
        y=283
        for i in range(3):
            x=13+i*self.k
            path(pdf,rectangle(x,y,x+self.k,y+1.5),INK,.13,INK if i%2==0 else WHITE,True)
        for i in range(4):
            text(pdf,13+i*self.k,y-3,str(i)+(' m' if i==3 else ''),7.5,'Sans',INK,'mid')
        text(pdf,13,y-8,'PRINT AT 100%    /    CHECK SCALE BAR',8,'Bold',MUTED)
        for j,msg in enumerate([f"EDEN COTTAGE    /    A-10{self.level+1}    /    {TITLES[self.level].upper()}",
                "R03   /   1:1 mm   /   NORTH UP   /   CONCEPT ONLY   /   NOT FOR CONSTRUCTION"]):
            self.m.add_text(msg, height=[190,125][j],dxfattribs=self.att('NOTES')).set_placement(
                self.cad((0,self.d+2.87+j*.42)),align=TextEntityAlignment.MIDDLE_LEFT)
        def field(x,j,s):
            self.m.add_text(s,height=123,dxfattribs=self.att('NOTES')).set_placement(
                self.cad((x,self.d+3.87+j*.36)),align=TextEntityAlignment.MIDDLE_LEFT)
        for x,s in [(0,'SPACE'),(2.85,'SPAN mm'),(4.83,'m2'),(6.4,'TYPE'),(7.45,'GLAZING mm'),
                    (9.79,'SILL'),(11,'COUNT')]:
            field(x,0,s)
        for j,r in enumerate(self.rooms,1):
            a,b,c,d=r['rect']
            field(0,j,f"{j:02}  {r['name']}")
            field(2.85,j,f"{round((c-a)*1000)} x {round((d-b)*1000)}")
            field(4.83,j,f"{r['area']:.1f}")
        for j,(key,tag) in enumerate(self.types.items(),1):
            kind,width,height,sill=key
            field(6.4,j,tag)
            field(7.45,j,f"{width} x {height}")
            field(9.79,j,str(sill))
            field(11,j,str(self.counts[key]))
        field(0,1+max(len(self.types),len(self.rooms)),
              'Spans and areas are approximate.  W = window    S = sliding door    Door arcs show opening widths.')
        if self.level==2:
            field(0,2+max(len(self.types),len(self.rooms)),
                  'R-PV   /   10 x 500 W   /   6 degrees south   /   Plan projection only. Check supports and access.')


    def surfaces(self):
        self.rect(0,0,self.w,self.d,'SLAB' if self.level==2 else None,MUTED,.15,WHITE)
        if self.level==1:
            self.rect(4.65,.2,7.15,2.13,'SLAB',HAIR,.16,PAPER)
            for x1,x2 in [(4.65,7.15),(7.15,4.65)]:
                self.line([(x1,.2),(x2,2.13)],'OVER',HAIR,.15,dash=[1.5,1])
            self.note(5.9,1.1,'OPEN TO NOOK',8.4,color=MUTED,back=PAPER)
            self.rect(-.22,-1.35,4.65,0,'SLAB',MUTED,.15,MIST)
            self.rect(0,10.2,4.5,11.5,'SLAB',MUTED,.15,MIST)
        if self.level==2:
            for i in range(1,20):
                self.line([(.6*i,0),(.6*i,self.d)],stroke='#EAE8E0',weight=.105)
            for j in range(1,20):
                self.line([(0,.6*j),(self.w,.6*j)],stroke='#EAE8E0',weight=.105)
            for o in self.scene['objects']:
                if o['name']=='Stair pavilion roof':
                    self.line(footprint(o),'OVER',MUTED,.15,WHITE,True,[1.5,1])
        for o in self.objects:
            if o['category']=='rail' and o['name'] in ('Stairwell guard','Void guard'):
                self.line(footprint(o),'RAIL',MUTED,.21,TILE,True)
        for r in self.rooms:
            x,y,u,v=r['rect']
            if any(term in r['name'].lower() for term in ('bath','wc','toilet')):
                self.rect(x,y,u,v,fill=TILE)
                for i in range(1,int((u-x)/.4)+1):
                    self.line([(x+i*.4,y),(x+i*.4,v)],stroke='#CBDDDA',weight=.085)
                for i in range(1,int((v-y)/.4)+1):
                    self.line([(x,y+i*.4),(u,y+i*.4)],stroke='#CBDDDA',weight=.085)

    def features(self):
        """Project only architectural features that meet or adjoin this floor."""
        details={
            'Screen pier':('WALL',INK), 'Screen fin':('WALL','#AF7648'),
            'Porch tread':('SLAB','#E9E6DB'), 'Garden tread':('SLAB','#E9E6DB'),
            'South sitting step':('SLAB','#F1EFE5'), 'Portal pier':('WALL',INK),
            'Portal head':('SLAB','#F0EBDD'), 'Entry fin':('WALL','#AF7648'),
            'Bedroom screen':('WALL','#AD805F'),'East fin':('WALL',INK),
            'Bath screen':('WALL','#B28460'),'West shutter':('WALL','#B28460'),
            'West frame':('WALL',INK),'Pergola post':('WALL',SOLAR),
            'Deck':('SLAB','#F0E2CE'), 'Planter':('LAND',WHITE),
            'Garden bed':('LAND','#A2AF90'), 'Pot':('LAND','#D8AB8D'),
            'Porte cochere roof':('ROOF','#F0EBDD'), 'South shade':('ROOF','#F0EBDD'),
            'Balcony fascia':('ROOF','#F0EBDD'), 'West shade':('ROOF','#F0EBDD'),
            'East shade':('ROOF','#F0EBDD'), 'Bedroom shade':('ROOF','#F0EBDD')}
        if self.level==0:
            self.rect(14.7225,5.38,14.8775,5.84,'GATE',INK,.15,INK)
            self.rect(14.7225,8.6,14.8775,9.06,'GATE',INK,.15,INK)
            for o in self.scene['objects']:
                if o['name']=='Entry path':
                    self.line(footprint(o),'SLAB',MUTED,.15,'#E0E3D9',True)
            for o in self.scene['objects']:
                if o['name']=='Gate pier' and o['center'][1]<10:
                    self.line(footprint(o),'GATE',INK,.15,INK,True)
                if o['name']=='Pedestrian gate' and o['size'][1]==1 and o['center'][2]<0:
                    self.line(footprint(o),'GATE',CLAY,.18,CLAY,True)
        objs=sorted([o for o in self.objects if o['name'] in details],
                    key=lambda o:o['center'][2]+o['size'][2]*.5)
        for o in objs:
            layer,color=details[o['name']]
            self.line(footprint(o),layer,MUTED,.14,color,True)
        for o in self.scene['objects']:
            if o['name']=='Entrance hood' and self.level==0:
                self.line(footprint(o),'OVER',MUTED,.17,None,True,[1.6,.9])
            if o['name']=='Deck joint' and self.level==2:
                x,y,z=o['center']
                self.line([(x,y-o['size'][1]/2),(x,y+o['size'][1]/2)],'SLAB','#D9BE9C',.105)
        for o in self.objects:
            if o['category']=='rail' and o['name'] in ('Handrail','Railing upright','Edge curb'):
                self.line(footprint(o),'RAIL',MUTED,.16,MIST if o['name']=='Edge curb' else SEA,True)
        for j,o in enumerate(self.scene['plants']):
            if self.level==0 or not 0<=o['z']-self.scene['heights'][self.level]<1: continue
            x,y=o['x'],o['y']
            r=min(.32,o['h']*.35)
            for n in range(9):
                u=(n*2*pi/9)+j*.53
                v=r*(.85+.17*sin(25*j+n*2.3))
                pts=[(x+v*(a*cos(u)-b*sin(u)),y+v*(b*cos(u)+a*sin(u)))
                     for a,b in [(0,0),(.4,.2),(.76,.18),(1,0),(.68,-.13),(.35,-.15)]]
                self.line(pts,'LAND','#527456',.10,['#A5BD90','#739C7F','#C2CEA9'][n%3],True)

    def symbol(self, title, layer, footprints):
        """Movable INSERT, with a local base point and block units in mm."""
        self.inserts+=1
        name=sub('[^a-zA-Z0-9]+','-',title).strip('-').upper()
        block=self.m.doc.blocks.new(f'{self.pre}-{self.inserts:03d}-{name}')
        block.units=units.MM
        x,y=footprints[0][0]
        for shape in footprints:
            points=[(round(1000*(u-x),3),round(-1000*(v-y),3)) for u,v in shape]
            block.add_lwpolyline(points,close=True)
        self.m.add_blockref(block.name,self.cad((x,y)),dxfattribs=self.att(layer))

    def furniture(self):
        groups=defaultdict(list)
        palette={'oak':TIMBER,'teak':'#DDBE9C','walnut':'#D2AD8E','sand':'#F2E8D7',
                 'sage':'#CCDACA','pearl':WHITE,'glass':TILE,'fabric':'#EAE1D2',
                 'linen':'#F6F0E9','stone':'#C2C4B9','screen':'#535F5B','rust':'#D3A48E',
                 'green':'#A1B294','ivory':'#F2F0E8','metal':'#9B9F96','tile':'#D4E4E2'}
        objs=[o for o in self.objects if o['category']=='furniture']
        for o in sorted(objs, key=lambda o:o['center'][2]+o['size'][2]*.5):
            if o['name'] in ('Pendant','Blackout blind','Shower rail','Bed art','Art accent',
                             'Extractor','Extractor duct','Extractor light'): continue
            if o['center'][2]>self.scene['heights'][self.level]+2.3: continue
            coords=footprint(o)
            color=palette.get(o['mat'],'#F1E8DB')
            if o['mat'] in ('night','blue'): color='#87999E'
            if o['mat']=='clay':color='#D8A38B'
            self.line(coords,None,'#777E71',.145,color,True)
            x,y,z=o['center']
            w,d,h=o['size']
            if o['name']=='Shower tray':
                for corner in rectangle(x-w/2,y-d/2,x+w/2,y+d/2):
                    self.line([corner,(x,y)],'FIXT','#80A5A1',.14)
                self.rect(x-.045,y-.045,x+.045,y+.045,'FIXT',SEA,.12,WHITE)
            if o['name']=='WC' and o['kind']=='cyl' and w>.39:
                pts=[(x+.13*cos(i*pi/18),y+.178*sin(i*pi/18)) for i in range(36)]
                self.line(pts,None,'#929A97',.135,'#F5F7F6',True)
                groups['WC'].append(pts)
            if o['name']=='Sink' or o['name']=='Washbasin' and o['kind']=='cyl':
                pts=[(x+.023*cos(i*pi/9),y+.023*sin(i*pi/9)) for i in range(18)]
                self.line(pts,None,MUTED,.1,WHITE,True)
                groups[o['name']].append(pts)
            groups[o.get('group',o['name'])].append(coords)
        for group,items in groups.items():
            # Break repeated pieces into separate inserts, for example each dining chair.
            clusters=[]
            for coords in items:
                shape=Polygon(coords)
                merged=[coords]
                for j in reversed(range(len(clusters))):
                    geom,pts=clusters[j]
                    if shape.distance(geom)<.004:
                        del clusters[j]
                        shape=shape.union(geom)
                        merged.extend(pts)
                clusters.append((shape,merged))
            for _,parts in clusters:
                layer='FIXT' if group in ('Washbasin','WC','Shower screen','Shower tray','Shower','Mirror') else 'FURN'
                self.symbol(group,layer,parts)

    def overhead(self):
        if self.level==0:
            for o in self.objects:
                if o['name']=='Extractor':
                    self.line(footprint(o),'OVER',MUTED,.16,None,True,[1.15,.9])
        if self.level==2:
            a,b,c,d=self.array
            for i,o in enumerate(self.modules,1):
                coords=footprint(o)
                self.line(coords,None,SOLAR,.13,None,True,[1.3,.9])
                self.symbol(f'PV-{i:02}','PV',[coords])
            self.note((a+c)/2,d+.3,'SOLAR CANOPY ABOVE',8,color=SOLAR,back=WHITE)
            self.line([(c-.42,b+.32),(c-.42,b+1.7)],'TAGS',SOLAR,.34)
            self.line([(c-.56,b+1.42),(c-.42,b+1.7),(c-.28,b+1.42)],'TAGS',SOLAR,.34)

    def names(self):
        if self.level in (1,2):
            self.note(7.55 if self.level==2 else 6.1,11.93,'SHADE BELOW',7.6,color=MUTED)
        if self.level==0:
            # Muted circulation overlay on its own switchable CAD layer.
            self.line([(14.99,7.22),(3.93,7.22),(3.93,3.31)],'ROUTE',CLAY,.32,dash=[2,.85])
            for x in (13.98,8.65,5.05):
                self.line([(x+.17,7.13),(x,7.22),(x+.17,7.31)],'TAGS',CLAY,.28)
            self.line([(3.83,3.5),(3.93,3.31),(4.03,3.5)],'TAGS',CLAY,.28)
            self.note(12.36,6.68,'PORCH',7.9,color=INK,back='#E9E6DB')
            self.note(14.24,7.67,'GATE',7.6,color=INK)
            self.note(14.24,7.95,'2000',7.6,color=INK)
            self.note(6.1,6.94,'TO LIVING ROOM',7.5,color=CLAY)
            self.note(7.95,11.98,'GARDEN STEP',8,color=MUTED)
            self.note(1.46,3.57,'TV',7.35,color=MUTED)
            self.note(5.48,1.48,'PIANO',7.35,color=MUTED)
        elif self.level==2:
            self.note(9.29,9.59,'ORCHARD VIEW',7.5,color=MUTED,back=WHITE)
        for j,r in enumerate(self.rooms):
            x,y={
                'Living':(3.8,2.86),'Foyer':(9.65,6.73),'East foyer':(9.65,6.73),
                'Entry foyer':(9.65,6.73),'Window nook':(5.51,.57),'Utility':(1.55,6.61),
                'Common bath':(1.44,5.365),'Bath 1':(10.90,5.23),'Bath 2':(.88,5.25),
                'Bath 3':(10.90,5.23),'Bath 4':(10.06,7.09),
                'Bedroom 1':(10.72,2.08),'Bedroom 2':(1.05,2.08),'Bedroom 3':(9.37,8.46),
                'Kitchen':(3.28,9.6),'Dining':(6.95,10.44),'Garden seat':(10.07,10.44),
                'Family lounge':(5.18,8.38),
                'Office / theatre':(9.37,3.34),'Front balcony':(2.73,-.63),'North balcony':(2.73,-.63),
                'Roof garden':(9.575,3.17),'Sky lounge':(2.46,5.46)
            }.get(r['name'],r['label'])
            s=f"{j+1:02}  {r['name']}"
            self.note(x,y,s,8.0 if 'bath' in r['name'].lower() else 9.8,back=WHITE)

    def opening_dimensions(self):
        """CAD-only opening chains. Witness points follow the outside wall faces."""
        for wall in self.walls:
            if not wall['openings'] or abs(wall['t']-.2)>.001:
                continue
            x,y=wall['a']
            X,Y=wall['b']
            vertical=x==X
            a,b,axis,mid=(y,Y,x,self.w/2) if vertical else (x,X,y,self.d/2)
            sign=-1 if axis<mid else 1
            face=axis+sign*wall['t']/2
            if vertical:
                at=-2.22 if sign<0 else self.w+(4.46 if not self.level else 2.1)
                if self.level<2:
                    a,b=0,self.d
            elif sign<0:
                at=-3.14
            else:
                at=self.d+2.26
            origin=y if vertical else x
            chain=[a]+[origin+t for o in wall['openings']
                       for t in (o['start'],o['start']+o['w'])]+[b]
            for u,v in zip(chain,chain[1:]):
                if v-u<.001:
                    continue
                base,p,q=((at,u),(face,v),(face,u)) if vertical else ((u,at),(u,face),(v,face))
                self.m.add_linear_dim(self.cad(base),self.cad(p),self.cad(q),
                    angle=90 if vertical else 0,dimstyle='EC-MM',dxfattribs=self.att('OPENINGS')).render()

    def outside(self):
        w,d=self.w,self.d
        if self.level<2:
            k=self.level
            if k:
                self.dimensions([(0,-1.35),(4.65,-1.35),(7.15,0),(w,0)],-2.06)
            else:
                self.dimensions([(0,0),(w,0)],-1.9)
                north=next(wall for wall in self.walls if wall['a']==[0,.1])
                chain=[0]+[point for op in north['openings'] for point in
                           (op['start'],op['start']+op['w'])]+[w]
                self.dimensions([(x,0) for x in chain],-1.33)
                self.dimensions([(w,d),(11.65,13.73)],w+1.33,True)
                lane=self.scene['road'][0][0]
                self.dimensions([(w,4.2),(lane,5.38)],3.7)
                # Additional setting-out string outside the plotted page in CAD.
                for a,b in zip([0,6.52,7.92],[6.52,7.92,d]):
                    self.m.add_linear_dim(self.cad((lane+.55,a)),self.cad((w,b)),self.cad((w,a)),
                        angle=90,dimstyle='EC-MM',dxfattribs=self.att('DIMS')).render()
            west=[0,4.2,6.15,8.48,d] if not k else [0,4.2,6.15,10.1,d]
            east=[0,4.2,6.15,d] if not k else [0,4.2,6.15,8.15,d]
            south=[0,.85,3.67,4.88,5.9,7.18,11.05,w] if not k else [0,4.5,7.35,w]
            self.dimensions([(0,y) for y in west],-1.05 if k else -.74,True)
            if k:
                self.dimensions([(w,y) for y in east],w+1.33,True)
            else:
                self.dimensions([(w,0),(w,4.2)],w+1.33,True)
                self.dimensions([(w,8.45),(w,d)],w+1.33,True)
            self.dimensions([(x,d) for x in south],d+(.83 if not k else 1.37))
            if k:
                self.dimensions([(-.22,-1.35),(-.22,0)],-1.05,True)
                self.dimensions([(-.22,-1.35),(4.65,-1.35)],-2.50)
        else:
            a,b,c,e=self.array
            self.dimensions([(a,b),(c,b)],-1.73)
            self.dimensions([(a,b),(a,e)],-1.03,True)
            self.dimensions([(0,0),(4.45,2.08),(7.35,2.08),(w,0)],-2.1)
            self.dimensions([(w,0),(7.35,2.08),(7.35,7.42),(w,d)],w+1.15,True)
        if self.level:
            self.dimensions([(0,d),(w,d)],d+1.82)
        self.dimensions([(0,0),(0,d)],-1.55 if self.level else -1.18,True)

    def build(self):
        self.pdf.setLineCap(1)
        self.pdf.setLineJoin(1)
        path(self.pdf,rectangle(0,0,420,297),None,fill=PAPER,close=True)
        self.surfaces()
        self.features()
        self.furniture()
        self.overhead()
        self.stair()
        self.walls_cut()
        self.names()
        self.outside()
        self.opening_dimensions()
        self.direction()
        self.title()
        self.pdf.showPage()


def generate():
    scene=json.loads((OUT/'scene.json').read_text())
    if scene['revision']!='R03':
        raise SystemExit('Use house/current_drawings.py for the accepted courtyard design.')
    assert scene['revision']=='R03'
    doc=acad()
    pdf=Canvas(str(OUT/'Plans.pdf'),pagesize=(420*mm,297*mm),pageCompression=1)
    pdf.setTitle('Eden Cottage | Plans | R03')
    pdf.setAuthor('Eden Cottage')
    for i in range(3):
        Plan(doc,pdf,scene,i).build()
    pdf.save()
    model=doc.modelspace()
    ext=bbox.extents(model)
    model.dxf.extmin,model.dxf.extmax=ext.extmin,ext.extmax
    zoom.center(model,ext.center,ext.size*1.1)
    doc.saveas(OUT/'Plans.dxf',fmt='asc')
    check=ezdxf.readfile(OUT/'Plans.dxf')
    audit=check.audit()
    assert not audit.has_errors and not audit.has_fixes,(audit.errors,audit.fixes)
    assert check.units==units.MM
    print('Verified',len(check.modelspace()),'CAD entities, including',
          len(check.modelspace().query('DIMENSION')),'native dimensions')


if __name__=='__main__':
    generate()
