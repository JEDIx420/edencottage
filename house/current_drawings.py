"""Regenerate the approved V04 courtyard release. Keep proposal and R03 exports independent."""
from math import cos, sin, radians
import json
import subprocess
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from plans import (TITLES, TextEntityAlignment, Plan, acad, footprint, text, path, mm, PAPER, WHITE, BODY, INK, SOLAR, HAIR,
                   TILE, TIMBER, SEA, MIST, CLAY, MUTED, rectangle, Canvas, bbox, zoom, ezdxf, units)
from shapely.geometry import Polygon

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/current'
TMP=ROOT/'tmp/pdfs/current'
TMP.mkdir(parents=True,exist_ok=True)
OUT.mkdir(parents=True,exist_ok=True)
SCENE=json.loads((ROOT/'output/house/scene.json').read_text())
assert SCENE['revision']=='V04', 'Use the promoted scene in output/house'
assert SCENE==json.loads((ROOT/'vincy/accepted/scene.json').read_text())
ISSUE=SCENE['revision']

class CourtyardPlan(Plan):
    """Use the common drawing primitives and layer scheme with the west-going stair."""
    def __init__(self,doc,pdf,scene,level):
        super().__init__(doc,pdf,scene,level)
        self.scale=75
        self.k=1000/self.scale
        self.origin=[(55,68),(56,64),(56,65)][level]
        self.doors={id(op):f'D{i:02}' for i,op in enumerate(
            [o for w in scene['walls'] for o in w['openings'] if o['kind']=='door'],1)}

    def surfaces(self):
        # Trace the true slab pieces and their actual voids in the CAD.
        for o in self.objects:
            if o['name']=='Floor slab':
                self.line(footprint(o),'SLAB',None,fill=WHITE,close=True)
        for room in self.rooms:
            name=room['name'].lower()
            if 'balcony' in name or 'bath' in name or 'wc' in name:
                self.rect(*room['rect'],fill=MIST if 'balcony' in name else TILE)
        if self.level==2:
            for i in range(1,20):
                self.line([(.6*i,0),(.6*i,self.d)],stroke='#EAE8E0',weight=.1)
            for j in range(1,21):
                self.line([(0,.6*j),(self.w,.6*j)],stroke='#EAE8E0',weight=.1)
            for o in self.scene['objects']:
                if o['name']=='Stair pavilion roof':
                    self.line(footprint(o),'OVER',MUTED,.15,WHITE,True,[1.5,1])

    def features(self):
        palette={
            'Utility tread':'#ECE5D8','Court foundation':MIST,
            'Herb trough':'#A5BD90','Bamboo bed':'#A6C18C','Deck board':'#F2E4D4',
            'Deck':'#F0E2CE','Deck joint':TIMBER,'Limestone step':'#FAF7F0',
            'Court slab':MIST,'Court plinth':CLAY,'Courtyard post':INK,'Garden stone':'#F8F2E8',
            'Garden tread':'#E4E2D9','Porch tread':'#ECE5D8','Entry path':'#DDE1DB',
            'Approach stone':'#F1EEE6','Foyer inlay':'#F7EADA','Stone facing':'#A2B2A4',
            'Nook back':TIMBER,'Nook end':TIMBER,'North screen':CLAY,'Frame':INK,
            'Window reveal':CLAY,'Teak brise soleil':CLAY,
            'Edge curb':MUTED,'Handrail':SEA,'Rail post':INK,'Pergola post':SOLAR,
            'Pot':'#CD9B7B','Planter':WHITE,'Garden bed':'#95AA80'}
        if self.level<=1:
            hood=next(o for o in self.scene['objects'] if o['name']=='Court canopy')
            if self.level==1:
                self.line(footprint(hood),'SLAB',HAIR,.15,'#F2EFE5',True)
            else:
                self.line(footprint(hood),'OVER',MUTED,.19,None,True,[1.55,.95])
        for o in sorted([o for o in self.objects if o['name'] in palette],key=lambda o:o['center'][2]+o['size'][2]/2):
            n=o['name']
            layer='RAIL' if o['category']=='rail' else 'LAND' if n in ('Bamboo bed','Herb trough','Pot','Garden bed','Planter') else 'SLAB'
            self.line(footprint(o),layer,'#A8AF9D' if n in ('Garden stone','Deck board') else MUTED,.105,palette[n],True)
        if self.level==0:
            for o in self.scene['objects']:
                if o['name'] in ('Gate pier','Parcel panel','Parcel box') and o['center'][1]<10:
                    self.line(footprint(o),'GATE',INK,.15,INK if o['name']=='Gate pier' else TIMBER,True)
            x,y=self.scene['portals'][0]['pivot']
            length=y-self.scene['portals'][0]['span'][1]
            self.line([(x-length*cos(radians(i)),y-length*sin(radians(i))) for i in range(0,91,5)],'GATE',CLAY,.17)
            self.rect(x-length,y-.04,x,y+.04,'GATE',CLAY,.18,TIMBER)
        for j,o in enumerate(self.scene['plants']):
            x,y=o['x'],o['y']
            if not 0<=o['z']-self.scene['heights'][self.level]<1:continue
            if o['kind']=='bamboo':continue
            r=min(.31,o['h']*.35)
            for n in range(8):
                u=n*.7854+j*.53
                pts=[(x+r*(a*cos(u)-b*sin(u)),y+r*(b*cos(u)+a*sin(u)))
                     for a,b in [(0,0),(.4,.18),(.76,.18),(1,0),(.68,-.13),(.35,-.15)]]
                self.line(pts,'LAND','#527456',.09,['#A5BD90','#739C7F','#C2CEA9'][n%3],True)

    def opening(self,w,opening,start,end,fn,vertical):
        # The two bay units project glazing 610 mm away from the main wall centre.
        isbay=opening['kind']=='window' and w['a']==([0,.1] if self.level==0 else [0,12.4]) and start<1.35
        if isbay:
            delta=-.61 if self.level==0 else .61
            pos=lambda u,v:fn(u,v+delta)
        else:pos=fn
        super().opening(w,opening,start,end,pos,vertical)
        if opening['kind'] in ('window','slider'):
            x,y=pos((start+end)/2,0)
            if vertical:
                dx=-.32 if x<5 else .36
                if self.level==1 and x>10:dx=-.38
                if self.level==0 and x<.5:dx=-.54
                x+=dx
            else:
                y+=-.34 if y<self.d/2 else .36
            self.tags[-1]=(x,y,self.tags[-1][2])
        if opening['kind']=='door':
            x,y=fn((start+end)/2,opening['swing']*.59)
            # Keep the IFC door tag as CAD text, with clear opening width on paper.
            self.m.add_text(self.doors[id(opening)],height=100,dxfattribs=self.att('TAGS')).set_placement(self.cad((x-.14,y+.06)))

    def stair(self):
        st=self.scene['stair']
        x,y=st['x'],st['y']; y1=y+st['width']
        top=x+st['landing'];end=top+st['run']
        self.rect(x,y,end,y1,'STAIR',MUTED,.2,'#EFEEE6')
        for j in range(st['treads']+1):
            u=top+j*st['run']/st['treads']
            self.line([(u,y),(u,y1)],'STAIR',MUTED,.16)
        middle=(y+y1)/2
        if self.level==2:self.rect(top,middle-.06,end,middle+.06,'RAIL',INK,.15,INK)
        low=middle+.64;high=middle-.64
        def route(points,tag):
            self.line(points,'STAIR',CLAY,.24)
            u,v=points[-1]; back=.2 if u<points[-2][0] else -.2
            self.line([(u+back,v-.10),(u,v),(u+back,v+.10)],'STAIR',CLAY,.26)
            self.note(*points[0],tag,7.5,color=CLAY,back='#EFEEE6')
        self.note(x+.29,middle,'LANDING',7.4,color=CLAY,rot=90)
        if self.level==1:
            route([(end-.33,low),(top-.32,low)],'UP')
            route([(end-.39,high),(top-.32,high)],'DN')
        else:
            pts=[(end-.32,low),(x+.81,low),(x+.81,high),(end-.29,high)]
            if self.level==2:pts.reverse()
            route(pts,'DN' if self.level==2 else 'UP')

    def overhead(self):
        if not self.level:
            super().overhead()
            for o in self.objects:
                if o['name']=='Clothes line':
                    x,y,_=o['center']
                    half=o['size'][0]*.5
                    self.line([(x-half,y),(x+half,y)],'OVER',SEA,.12,dash=[.85,.65])
                if o['name']=='Rack arm':
                    self.line(footprint(o),'OVER',SEA,.13,None,True)
        if self.level==2:
            a,b,c,d=self.array
            for i,o in enumerate(self.modules,1):
                coords=footprint(o)
                self.line(coords,None,SOLAR,.14,None,True,[1.3,.9])
                self.symbol(f'PV-{i:02}','PV',[coords])
            self.note(1.48,d+.38,'PV OVERHEAD',7.4,color=SOLAR,back=WHITE)
            self.line([(c-.42,b+.32),(c-.42,b+1.7)],'TAGS',SOLAR,.34)
            self.line([(c-.56,b+1.42),(c-.42,b+1.7),(c-.28,b+1.42)],'TAGS',SOLAR,.34)

    def names(self):
        labels={
            'Bedroom 1':(2.44,1.12),'Living':(8.56,4.97),'Foyer':(8.96,6.74),'Porch':(11.24,6.89),
            'Utility':(1.73,7.08),'Dining':(8.94,11.34),'Kitchen':(2.09,10.43),
            'Music nook':(5.77,4.61),'Bath 1':(5.46,1.65),'Common WC':(10.99,11.32),
            'Drying yard':(-.8,5.27),'Master bath':(1.41,6.81),'Bath 3':(6.69,11.16),'Master bedroom':(2.94,4.42),'Family lounge':(7.55,3.93),'Bedroom 3':(3.12,11.21),
            'Office / theatre':(10.39,8.35),'Office WC':(10.99,11.32),'Stair pavilion':(7.34,7.09),
            'Roof garden':(9.75,4.33),'Sky lounge':(2.54,5.08),'Open terrace':(5.51,10.64)}
        if self.level==0:
            self.line([(14.56,7.48),(12.78,7.48),(10.45,7.47),(7.61,7.47),(7.61,5.3)],'ROUTE',CLAY,.28,dash=[1.8,.9])
            self.line([(7.5,5.52),(7.61,5.30),(7.72,5.52)],'TAGS',CLAY,.22)
            self.note(5.47,5.57,'SEAT UNDER STAIR',7.2,color=MUTED)
            self.note(14.37,8.98,'1400 WALK GATE',7.8,color=CLAY)
            self.note(14.37,5.49,'PARCEL BOX',7.7,color=MUTED)
        elif self.level==1:
            self.note(5.99,13.75,'CANOPY BELOW',7.8,color=MUTED)
            for y in (2.93,7.15):
                self.note(12.27,y,'FIXED GUARD',7.4,color=SEA,rot=90)
        elif self.level==2:
            self.note(9.31,9.64,'ORCHARD VIEW',7.4,color=MUTED,back=WHITE)
        for i,r in enumerate(self.rooms,1):
            nm=r['name'];x,y=labels.get(nm,r['label'])
            rot=90 if nm in ('Drying yard','Stair pavilion') else 0
            small=nm in ('Bath 1','Bath 3','Master bath','Common WC','Office WC','Drying yard','Stair pavilion')
            self.note(x,y,f'{i:02}  {nm}',6.75 if 'WC' in nm else 7.5 if small else 9,'Bold',INK,rot,back=WHITE)

    def outside(self):
        w,d=self.w,self.d
        if self.level==0:
            self.dimensions([(0,0),(w,0)],-4.42)
            self.dimensions([(0,0),(4.475,0),(6.454,0),(w,0)],-3.86)
            a,b,c,e=self.scene['site']['courts'][0]
            self.dimensions([(a,b),(c,b)],-3.43)
            self.dimensions([(0,y) for y in (0,5.30855,8.5674,d)],-2.18,True)
            self.dimensions([(0,0),(0,d)],-2.82,True)
            self.dimensions([(w,y) for y in (0,5.95)],13.06,True)
            self.dimensions([(w,y) for y in (8.5,d)],13.47,True)
            self.dimensions([(w,3.37),(self.scene['road'][0][0],5.84)],1.58)
            self.dimensions([(u,d) for u in (0,4.5122,10.3058,w)],16.38)
            self.dimensions([(c,b),(c,e)],13.47,True)
            self.dimensions([(10.66,d),(10.66,14.74539)],13.47,True)
        elif self.level==1:
            self.dimensions([(0,0),(w,0)],-3.09)
            self.dimensions([(0,0),(5.0846,0),(w,0)],-2.48)
            self.dimensions([(.11,-1.60),(4.46,-1.60)],-1.94)
            self.dimensions([(0,y) for y in (0,5.795,7.7738,8.445,d)],-1.14,True)
            self.dimensions([(0,0),(0,d)],-1.8,True)
            self.dimensions([(w,y) for y in (0,5.795,10.3962,d)],14.04,True)
            self.dimensions([(u,d) for u in (0,5.8001,7.975,w)],15.57)
            self.dimensions([(7.91,14.26),(10.42,14.26)],15.17)
        else:
            a,b,c,e=self.array
            self.dimensions([(a,b),(c,b)],-1.47)
            self.dimensions([(a,b),(a,e)],-1.41,True)
            self.dimensions([(0,0),(2.8,5.67),(8.16,5.67),(w,0)],-2.26)
            self.dimensions([(w,0),(8.16,5.67),(8.16,8.57),(w,d)],w+1.15,True)
            self.dimensions([(0,d),(w,d)],d+1.48)
            self.dimensions([(0,0),(0,d)],-2.08,True)

    def opening_dimensions(self):
        # CAD opening chains use each actual external wall segment, including recessed porch returns.
        for wall in self.walls:
            if not wall['openings'] or wall['t']!=.2:continue
            x,y=wall['a'];X,Y=wall['b'];v=x==X
            a,b,axis,mid=(y,Y,x,self.w/2) if v else (x,X,y,self.d/2)
            sign=-1 if axis<mid else 1
            face=axis+sign*wall['t']/2
            at=(-3.84 if sign<0 else 16.34) if v else (-5.18 if sign<0 else 17.02)
            if not v and abs(y-5.85)<.01:at=4.92
            chain=[a]+[a+u for o in wall['openings'] for u in (o['start'],o['start']+o['w'])]+[b]
            for u,t in zip(chain,chain[1:]):
                if t-u<.001:continue
                base,p,q=((at,u),(face,t),(face,u)) if v else ((u,at),(u,face),(t,face))
                self.m.add_linear_dim(self.cad(base),self.cad(p),self.cad(q),
                    angle=90 if v else 0,dimstyle='EC-MM',dxfattribs=self.att('OPENINGS')).render()

    def direction(self):
        self.note(14.83,15.46,'A-301    /    CUT AT Y 7560',7.4,color=MUTED,layer=None)
        for x in [-1.68,15.56]:
            self.line([(x,7.96),(x,7.56)],'TAGS',SEA,.33)
            self.line([(x-.092,7.73),(x,7.56),(x+.092,7.73)],'TAGS',SEA,.27)
            self.note(x,8.18,'A',8.8,'Bold',SEA,back=WHITE)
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
                "V04   /   1:1 mm   /   NORTH UP   /   CONCEPT ONLY   /   NOT FOR CONSTRUCTION"]):
            self.m.add_text(msg, height=[190,125][j],dxfattribs=self.att('NOTES')).set_placement(
                self.cad((0,self.d+5.24+j*.42)),align=TextEntityAlignment.MIDDLE_LEFT)
        def field(x,j,s):
            self.m.add_text(s,height=123,dxfattribs=self.att('NOTES')).set_placement(
                self.cad((x,self.d+6.24+j*.36)),align=TextEntityAlignment.MIDDLE_LEFT)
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
        right(408,15,f'A-10{self.level+1}    /    V04',11,'Bold',CLAY)
        label(292,23,'Thirumala, Thiruvananthapuram',10,'Sans',MUTED)
        hline(30,.24,INK)
        label(292,43,TITLES[self.level],29,'Title',INK)
        label(292,55,f"LEVEL   {self.scene['heights'][self.level]:+.2f} m",10,'Bold',SEA)
        right(408,55,f'1:{self.scale}   AT A3     /     mm',10,'Bold',SEA)
        hline(62)
        y=70
        label(292,y,'SPACE',8.5,'Bold',CLAY)
        right(383,y,'APPROX. SPAN   /   mm',8.5,'Bold',CLAY)
        right(408,y,'sq ft',9,'Bold',CLAY)
        for j,r in enumerate(self.rooms):
            y+=5.28 if self.level==0 else 6.0
            x1,y1,x2,y2=r['rect']
            name=r['name']
            label(292,y,f'{j+1:02d}',8,'Bold',MUTED)
            label(300,y,name,9.8,'Sans',INK)
            right(383,y,f'{round((x2-x1)*1000)} × {round((y2-y1)*1000)}',9.4,'Sans',BODY)
            right(408,y,f"{r['area']/.3048**2:.1f}",9.6,'Bold',INK)
        y+=6
        hline(y)
        y+=6
        label(292,y,['Usable bedroom area excludes wardrobes and bay.',
                     'Bedroom areas exclude wardrobes, baths and bay.',
                     'The garden and lounge are outdoor zones. Areas are approximate.'][self.level],8.7,'Sans',MUTED)
        if self.types:
            y+=11
            label(292,y,'GLAZING',8.5,'Bold',CLAY)
            right(358,y,'WIDTH × HEIGHT',8.5,'Bold',CLAY)
            right(387,y,'SILL',8.5,'Bold',CLAY)
            right(408,y,'QTY',8.5,'Bold',CLAY)
            for key,tag in self.types.items():
                kind,span,height,sill=key
                y+=5.26
                label(292,y,tag,9,'Bold',INK)
                label(301,y,'Sliding' if kind=='slider' else 'Window',9,'Sans',MUTED)
                right(358,y,f'{span} × {height}',9.1,'Sans',BODY)
                right(387,y,str(sill),9,'Sans',BODY)
                right(408,y,str(self.counts[key]),9,'Bold',INK)
        assert y<=233, ('Schedule overflow',self.level,y)
        if self.level==2:
            assert y<151, ('Roof schedule overflow',y)
            a,b,c,d=self.array
            hline(151)
            label(292,160,'ROOF ELEMENTS',8.5,'Bold',CLAY)
            for j,(feature,measure) in enumerate([
                    ('Overall terrace slab','11 800 × 12 500'),
                    ('Pavilion, outside faces','5360 × 2900'),
                    ('Stair opening','3720 × 2500'),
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
            ['The west steps lead to open ground. Dashed lines above',
             'the laundry counter show the overhead drying rack.'],
            ['The south bay seat projects 550 mm beyond the wall.',
             'Both east sliders have fixed guards. No east decks.'],
            ['Check the 1330 mm guard height above the slab against',
             'finished levels. Blue dashes show the overhead array.'],
        ][self.level]
        for k,msg in enumerate(notes):
            label(292,249+k*5.3,msg,9.5,'Sans',BODY)
        label(292,264,'Stair per storey   /   20 rises at 165 mm   /   280 mm going',9,'Bold',SEA)
        hline(273,.24,INK)
        label(292,282,'CONCEPT    /    NOT FOR CONSTRUCTION',10,'Bold',CLAY)
        right(408,282,f'A-10{self.level+1}',10,'Bold',INK)


def single(src,i,code):
    writer=PdfWriter()
    writer.add_page(src.pages[i])
    writer.add_metadata({'/Author':'Eden Cottage','/Title':f'Eden Cottage | {ISSUE} | {code}'})
    file=OUT/(code+'.pdf')
    writer.write(file)
    subprocess.run(['pdftoppm','-singlefile','-scale-to','1280','-png',file,TMP/code],check=True)
    subprocess.run(['pdftoppm','-singlefile','-r','240','-jpeg','-jpegopt','quality=91,optimize=y',file,OUT/code],check=True)

def plans():
    doc=acad()
    pdf=Canvas(str(OUT/'Plans.pdf'),pagesize=(420*mm,297*mm),pageCompression=1)
    pdf.setTitle('Eden Cottage | Plans | '+ISSUE)
    pdf.setAuthor('Eden Cottage')
    for i in range(3):
        CourtyardPlan(doc,pdf,SCENE,i).build()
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
    src=PdfReader(OUT/'Plans.pdf')
    for i in range(3):single(src,i,'A-10'+str(i+1))

if __name__=='__main__':
    plans()
    from current_drawings_profiles import profiles
    src=profiles()
    for i,name in enumerate(['S-01','A-201','A-202','A-301']):
        single(src,i,name)
