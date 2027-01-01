"""Create the phone guide and a separate, non-personal engineer test sheet."""
import json
from pathlib import Path
import ezdxf
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

base=Path(__file__).resolve().parents[1]
out=base/'output/pilot'
dest=base/'output/pdf'
dest.mkdir(parents=True,exist_ok=True)
room=json.loads((base/'pilot/room.json').read_text())
cad=ezdxf.readfile(out/'Room-test.dxf')
w,d=room['width'],room['depth']
area=(w-2*room['wall'])*(d-2*room['wall'])/1e6
for style,file,index in (('Body','PTSans',0),('Bold','PTSans',7),('Title','PTSerif',0),('Book','PTSerif',1)):
    pdfmetrics.registerFont(TTFont(style,'/System/Library/Fonts/Supplemental/'+file+'.ttc',subfontIndex=index))
ink='#123D36'
coal='#1F3633'
sea='#15675C'
muted='#4C6661'
clay='#9A452C'
fog='#EAF2EE'
line='#B7CAC2'
paper='#FCFBF6'
def col(color):
    return colors.HexColor(color)
def text(x,y,msg,size=14,face='Body',color=coal,align='left'):
    pdf.setFillColor(col(color))
    pdf.setFont(face,size)
    {'left':pdf.drawString,'center':pdf.drawCentredString,'right':pdf.drawRightString}[align](x,H-y,msg)
def stroke(x1,y1,x2,y2,color=line,weight=.6):
    pdf.setStrokeColor(col(color))
    pdf.setLineWidth(weight)
    pdf.line(x1,H-y1,x2,H-y2)
def fill(x,y,width,height,color):
    pdf.setFillColor(col(color))
    pdf.rect(x,H-y-height,width,height,stroke=0,fill=1)
def paragraph(x,y,msg,size=14,width=None,leading=18,face='Body',color=coal):
    width=width or W-x-26
    acc=''
    for word in msg.split():
        if pdfmetrics.stringWidth((acc+' '+word).strip(),face,size)>width:
            text(x,y,acc,size,face,color)
            y+=leading
            acc=word
        else:
            acc=(acc+' '+word).strip()
    text(x,y,acc,size,face,color)
    return y
def logo(x,y):
    for a,b,c,e in [(0,2,10,-6),(10,-6,20,2),(2,1,2,10),(2,10,18,10),(18,10,18,1),(8,10,8,4),(8,4,12,4),(12,4,12,10)]:
        stroke(x+a,y+b,x+c,y+e,ink,1.4)
def start(label,page):
    fill(0,0,W,H,paper)
    logo(26,26)
    text(54,33,'EDEN COTTAGE',11,'Bold',ink)
    text(W-26,33,label.upper(),10,'Bold',clay,'right')
    stroke(26,49,W-26,49)
    stroke(26,H-40,W-26,H-40)
    text(26,H-20,'DESIGN STUDY   /   NOT FOR CONSTRUCTION',9.4,'Bold',muted)
    text(W-26,H-20,f'{page:02}   /   06',10,'Bold',ink,'right')
def entry(y,n,title,body):
    text(26,y,n,13,'Bold',clay)
    text(59,y,title,17,'Bold',ink)
    end=paragraph(59,y+20,body,14,leading=17.8)
    return end
def title(s):
    text(26,90,s,28,'Title',ink)
def end():
    pdf.showPage()
def picture(name,x,top,width):
    pdf.drawImage(str(out/name),x,H-top-width*2/3,width=width,height=width*2/3)
def link(x,y,label,url):
    a=pdfmetrics.stringWidth(label,'Bold',15.5)
    text(x,y,label,15.5,'Bold',sea)
    stroke(x,y+2,x+a,y+2,sea,.5)
    pdf.linkURL(url,(x,H-y-4,x+a,H-y+14),relative=0,thickness=0)

# The PDF uses the saved DXF entities including their measured dimension values.
# The linework stays vector at all zoom levels. Inserted windows are transformed by ezdxf.
def view(mode,mid,bottom,s=mm/50):
    origin=0 if mode=='PLAN' else w+2600
    def xy(p):
        return mid+(p[0]-origin-w/2)*s,bottom-p[1]*s
    def graphic(obj,layer):
        kind=obj.dxftype()
        color=ink if 'DOOR' not in layer else clay
        if kind=='INSERT':
            for child in obj.virtual_entities():
                graphic(child,layer)
        if kind=='LINE':
            stroke(*xy(obj.dxf.start),*xy(obj.dxf.end),color,1.1)
        if kind=='ARC':
            x,y=xy(obj.dxf.center)
            r=obj.dxf.radius*s
            pdf.setStrokeColor(col(clay))
            pdf.setLineWidth(.85)
            pdf.arc(x-r,H-y-r,x+r,H-y+r,obj.dxf.start_angle,obj.dxf.end_angle-obj.dxf.start_angle)
        if kind=='LWPOLYLINE':
            points=[xy(p) for p in obj.get_points('xy')]
            path=pdf.beginPath()
            x,y=points[0]
            path.moveTo(x,H-y)
            for x,y in points[1:]:
                path.lineTo(x,H-y)
            if obj.closed:
                path.close()
            paint={'PLAN-WALL':ink,'PLAN-WIN':sea,'PLAN-DOOR':clay,'ELEV-SLAB':'#D2D0C4',
                   'ELEV-ROOF':ink,'ELEV-WIN':'#D5E6E4','ELEV-DOOR':'#DDAD81'}.get(layer)
            pdf.setFillColor(col(paint or paper))
            pdf.setStrokeColor(col(color))
            pdf.setLineWidth(.78)
            pdf.drawPath(path,stroke=1,fill=int(bool(paint)))
        if kind=='DIMENSION':
            v=obj.dxf
            val=str(round(obj.get_measurement()))
            x,y=xy(v.defpoint)
            a,b=xy(v.defpoint2)
            c,e=xy(v.defpoint3)
            if v.angle==90:
                for u,t in ((a,b),(c,e)):
                    sign=1 if u<x else -1
                    stroke(u+sign*2,t,x+sign*3,t,muted,.45)
                    stroke(x-2.3,t+2.3,x+2.3,t-2.3,sea,.9)
                stroke(x,b,x,e,muted,.54)
                pdf.saveState()
                pdf.translate(x-4,H-(b+e)/2)
                pdf.rotate(90)
                pdf.setFillColor(col(sea));pdf.setFont('Bold',11.5)
                pdf.drawCentredString(0,0,val)
                pdf.restoreState()
            else:
                for u,t in ((a,b),(c,e)):
                    sign=1 if t<y else -1
                    stroke(u,t+sign*2,u,y+sign*3,muted,.45)
                    stroke(u-2.3,y+2.3,u+2.3,y-2.3,sea,.9)
                stroke(a,y,c,y,muted,.54)
                text((a+c)/2,y+13 if b<y else y-4,val,11.5,'Bold',sea,'center')
    for obj in cad.modelspace():
        if obj.dxf.layer.startswith(mode+'-'):
            graphic(obj,obj.dxf.layer)
    if mode=='PLAN':
        text(mid,bottom-d*s/2-2,'Garden room',15,'Bold',ink,'center')
        text(mid,bottom-d*s/2+15,f'{area:.2f} m² inside',12,'Body',muted,'center')

W,H=396,680
pdf=canvas.Canvas(str(dest/'Eden-Cottage.pdf'),pagesize=(W,H),pageCompression=1)
pdf.setTitle('Eden Cottage | How we will design the house')
pdf.setAuthor('Eden Cottage')
start('Project guide',1)
text(26,98,'Designing our home',33,'Title',ink)
paragraph(26,126,'One model gives us editable drawings for engineers and views we can share on a phone.',15.3,leading=19)
picture('Room-test.png',0,181,W)
text(26,466,'FILE TEST ONLY',10.6,'Bold',clay)
text(W-26,466,'A fictional garden room',12,'Book',muted,'right')
text(26,503,'For the family',17,'Bold',ink)
paragraph(26,523,'Compare furnished plans, exterior views and a short walkthrough before choosing a layout.',14)
text(26,578,'For the engineering team',17,'Bold',ink)
paragraph(26,598,'Send editable CAD drawings, matching PDF sheets and the 3D building model for coordination.',14)
end()
start('Design process',2)
title('What we decide first')
steps=[
('Map the plot','Start with the survey, north, road, levels and utilities. Ask a local professional to confirm boundaries, setbacks and the buildable area.'),
('Compare two or three plans','ChatGPT can turn the brief into room lists and layouts. Compare usable area, privacy, daylight, parking and cost with the family.'),
('Develop one house model','Set floor levels, openings, stairs and roof. Derive the floor plans, four elevations, roof plan, sections and door and window schedules.'),
('Walk through the design','Place furniture. Follow the path from the car to the kitchen and bedrooms. Review the views, record changes and update the model.'),
('Coordinate before building','Local professionals review site conditions, structure, drainage, electrical and plumbing systems. They prepare the permit and construction documents.')]
for i,(head,body) in enumerate(steps):
    y=133+103*i
    last=entry(y,f'0{i+1}',head,body)
    if i<4: stroke(59,y+77,W-26,y+77)
    print('Process',i,'last baseline',last)
end()
start('Sample  /  plan',3)
title('Measure the room')
text(26,115,'FICTIONAL TEST    /    ALL DIMENSIONS IN MILLIMETRES',10.6,'Bold',clay)
view('PLAN',W/2,368)
picture('Room-cutaway.png',51,416,294)
text(W/2,629,'The furniture is illustrative. The walls come from the IFC model.',11.4,'Body',muted,'center')
end()
start('Sample  /  elevation',4)
title('Check the handoff')
text(26,115,'FRONT VIEW    /    TEST ONLY    /    MILLIMETRES',10.6,'Bold',clay)
view('ELEV',W/2,330,mm/56)
text(26,376,'Before we send the full house',19,'Title',ink)
for i,(head,body) in enumerate([
('Open the DXF at full size',f'In AutoCAD, measure between the outer wall faces on the plan. Expect {w:,} mm. The wider dimension above is the roof, including overhangs.'),
('Try a real edit','In a copy, move a window and edit a label. Check the layers and dimensions. Save, reopen and compare with the PDF.'),
('Agree the return format','The engineer can save DWG locally. Ask for a revised DXF and marked PDF. Record accepted changes in the model before issuing new views.')]):
    entry(403+i*84,str(i+1).zfill(2),head,body)
end()
start('Open-source tools',5)
title('On this MacBook')
paragraph(26,119,'The M4 Mac has 16 GB of memory. Blender and FFmpeg are already installed. Tap a tool name for its documentation.',14)
stack=[
('IfcOpenShell','https://docs.ifcopenshell.org/ifcopenshell-python/geometry_creation.html','ChatGPT writes Python to create or update building elements in an IFC file. This open model holds the walls, doors, levels and dimensions.'),
('Bonsai Studio','https://bonsaibim.org/studio.html','Optional visual editing inside Blender. Test the Apple Silicon extension on a copy first. Save IFC changes separately from the Blender scene.'),
('ezdxf','https://ezdxf.readthedocs.io/en/stable/','Generate editable plans and elevations. Use layers for walls, openings, dimensions and text. Make the PDF from the saved DXF.'),
('Blender and FFmpeg','https://docs.blender.org/manual/en/latest/render/output/animation.html','Use quick previews for review, then render selected images and short clips. Encode the frames as an H.264 MP4 for phones.')]
for i,(name,url,body) in enumerate(stack):
    y=198+91*i
    link(26,y,name,url)
    paragraph(26,y+21,body,14,leading=17)
fill(0,546,W,85,fog)
text(26,569,'Keep space for revisions',15.5,'Bold',ink)
paragraph(26,589,'About 15 GB was free at setup. Free up space before long renders. Keep the source files and approved revisions, then clear temporary frames after checking the video.',13.2,leading=16.4)
end()
start('Fillable brief',6)
title('Tell us about the site')
paragraph(26,117,'Fill what you know and save a copy. Attach a survey or sketch with units and north marked. Leave unknowns blank.',14,leading=17.6)
fields=[
('plot','Town, local authority and plot dimensions'),
('site','Road side, north, slope and existing features'),
('budget','Budget, currency, target area and number of floors'),
('rooms','Who will live here, bedrooms, baths and parking'),
('priorities','Must-haves, access needs and style references'),
('exchange','Engineer’s preferred units, CAD version and format')]
for i,(key,label) in enumerate(fields):
    y=190+i*74
    text(26,y,label,13.3,'Bold',ink)
    pdf.acroForm.textfield(name=key,tooltip=label,x=26,y=H-y-53,width=W-52,height=45,
        fontName='Helvetica',fontSize=11,borderStyle='solid',borderWidth=.65,
        textColor=col(ink),fillColor=col('#FFFFFF'),borderColor=col('#9AB4AA'),
        fieldFlags='multiline doNotScroll',maxlen=145,forceBorder=True)
end()
pdf.save()

# A clean A4 comparison sheet for the engineer. No personal planning brief is attached.
W,H=landscape(A4)
pdf=canvas.Canvas(str(out/'Room-test.pdf'),pagesize=(W,H),pageCompression=1)
pdf.setTitle('Eden Cottage | 01 CAD exchange test')
pdf.setAuthor('Eden Cottage')
logo(36,34)
text(65,40,'EDEN COTTAGE     /     CAD EXCHANGE TEST',13,'Bold',ink)
text(W-36,40,'TEST ONLY    /    NOT FOR CONSTRUCTION',12,'Bold',clay,'right')
stroke(36,58,W-36,58)
text(36,102,'Garden room',28,'Title',ink)
text(W-36,100,'SHEET 01    /    1:50 ON A4 AT 100%    /    mm',12,'Bold',muted,'right')
view('PLAN',215,390)
view('ELEV',617,390)
for i,label in enumerate(('01    Floor plan','02    Front elevation')):
    text((215,617)[i],473,label,17,'Bold',ink,'center')
stroke(36,507,W-36,507)
text(36,536,f'Check that the outside wall width measures {w:,} mm in model space. Confirm layers, blocks and dimensions before saving a test edit.',12.3,'Body',coal)
text(36,560,'Fictional geometry     /     DXF R2010     /     Model space 1:1     /     Do not scale from a screen or a resized print.',11,'Bold',muted)
end()
pdf.save()
