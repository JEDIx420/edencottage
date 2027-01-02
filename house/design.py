"""Eden Cottage R03. Local grid metres. East is +X, south +Y. Heights are relative to the ground-floor datum."""
from pathlib import Path
from math import sin,cos,atan2,acos,hypot,pi
import json,random
base=Path(__file__).resolve().parents[1]
out=base/'output/house'
out.mkdir(parents=True,exist_ok=True)
def survey():
    # One feasible quadrilateral. Choose near-vertical west edge branch and orient the east side along the lane.
    def coords(a):
        q=41.2*sin(a); p=41.2*cos(a)
        l=hypot(q-17.7,p)
        t=atan2(p,q-17.7)-acos((l*l+32**2-18.7**2)/(2*l*32))
        u=17.7+32*cos(t);v=32*sin(t)
        area=(17.7*v+u*p-q*v)/2
        return area,pi/2-t,[(0,0),(17.7,0),(u,v),(q,p)]
    a,b=-.06,-.02
    for _ in range(45):
        m=(a+b)/2
        if coords(m)[0]>607:b=m
        else:a=m
    A,t,pts=coords(m)
    return [[x*cos(t)-y*sin(t)-2.6,x*sin(t)+y*cos(t)-4] for x,y in pts]
plot=survey()
rx=plot[1][0];road=[[rx,-11],[rx+3.6,-11],[rx+3.6,plot[2][1]],[rx,plot[2][1]]]
palette={'white':'F5F3EA','ivory':'EDE9DE','ash':'B2AA99','teak':'B37342','walnut':'76422C','stone':'60625D','concrete':'B7B7AB','black':'252924','bronze':'594433','metal':'323C3D','glass':'94BBBD','glow':'FFD49B','grass':'80975D','paving':'D5CDBB','road':'727674','gravel':'8D897F','linen':'E7DED0','sage':'769080','clay':'B45936','sand':'DCC4A3','green':'455F44','pool':'5C989A','oak':'CA9D69','screen':'192C32','book':'9A6138','copper':'BF8457','pearl':'FFFCF4','rust':'AA5940','tile':'D8DAD2','blue':'365465','fabric':'E4D1B6','marble':'F5F1E4','night':'252B2D','greige':'A49A8A','wall':'EFEDE4','frost':'B4CAC7','amber':'AD6643'}
objects=[]; walls=[]; rooms=[];plants=[]; views=[]
stair={'x':4.65,'y':2.28,'width':2.5,'run':2.52,'landing':1.2,'treads':9}
S=dict(revision='R03',width=11.8,depth=11.5,heights=[0,3.3,6.6],plot=plot,road=road,materials={k:'#'+v for k,v in palette.items()},objects=objects,walls=walls,rooms=rooms,plants=plants,views=views,stair=stair)
def obj(name,mat,level,cat,**kw):
    assert mat in palette,mat
    objects.append(dict(name=name,mat=mat,level=level,category=cat,**kw))
def B(name,mat,L,c,x,y,z,X,Y,Z,angle=0,kind='box',group=None):
    if min(X-x,Y-y,Z-z)<.0001:return
    obj(name,mat,L,c,kind=kind,center=[(x+X)/2,(y+Y)/2,(z+Z)/2],size=[X-x,Y-y,Z-z],angle=angle,group=group or name)
def poly(name,mat,L,c,pts,z,h):
    obj(name,mat,L,c,kind='poly',pts=pts,z=z,h=h)
def R(l,name,x,y,X,Y,lx=None,ly=None,area=None):
    rooms.append(dict(level=l,name=name,rect=[x,y,X,Y],label=[lx if lx!=None else (x+X)/2,ly if ly!=None else (y+Y)/2],area=round(area or (X-x)*(Y-y),2)))
def V(l,name,x,y,u,v,eye=1.58,aim=1.3):
    views.append(dict(level=l,name=name,eye=[x,y,3.3*l+eye],target=[u,v,3.3*l+aim]))
def O(k,s,w,sill,h,swing=1,hinge='start'):
    return dict(kind=k,start=s,w=w,sill=sill,h=h,swing=swing,hinge=hinge)
def D(s,w=.95,sw=1,end=False):return O('door',s,w,0,2.35,sw,'end' if end else 'start')
def W(s,w,a=.55,b=2.65):return O('window',s,w,a,b-a)
def T(s,w):return O('slider',s,w,0,2.65)
def wall(l,x,y,X,Y,ops=(),t=.15,mat='wall',ht=3.1):
    h=y==Y; length=X-x+Y-y;z=l*3.3
    assert x==X or y==Y
    ops=sorted(ops,key=lambda o:o['start'])
    walls.append(dict(level=l,a=[x,y],b=[X,Y],t=t,openings=ops,mat=mat,height=ht))
    def part(n,m,c,a,b,lo,hi,dep=t,shift=0):
        r=dep/2
        if h:B(n,m,l,c,x+a,y+shift-r,z+lo,x+b,y+shift+r,z+hi)
        else:B(n,m,l,c,x+shift-r,y+a,z+lo,x+shift+r,y+b,z+hi)
    prev=0
    for o in ops:
        a=o['start'];b=a+o['w'];lo=o['sill'];hi=lo+o['h'];k=o['kind']
        assert prev<=a and b<=length+.00001,(x,y,X,Y,o,b,length)
        part('Wall',mat,'wall',prev,a,0,ht)
        part('Sill wall',mat,'wall',a,b,0,lo)
        part('Header',mat,'wall',a,b,hi,ht)
        prev=b
        if k=='gap':continue
        door=k=='door';cat='door' if door else 'window'
        for p in (a,b-.055):part('Reveal','metal',cat,p,p+.055,lo,hi,.115)
        part('Transom','metal',cat,a,b,hi-.06,hi,.115)
        if door:
            part('Door leaf','teak',cat,a+.05,b-.05,.008,hi-.05,.055)
            u=b-.16 if o['hinge']=='start' else a+.16
            part('Pull','bronze',cat,u-.018,u+.018,.9,1.25,.14)
            for n in range(1,6):
                p=a+.045+(b-a-.09)*n/6
                part('Timber joint','walnut',cat,p,p+.007,.015,hi-.06,.058)
        else:
            part('Glazing','glass' if lo<1.4 else 'frost',cat,a+.055,b-.055,lo+.045,hi-.055,.019)
            part('Track','metal',cat,a,b,lo,lo+.045,.108)
            count=max(1,round((b-a)/1.1))
            for i in range(1,count):
                u=a+(b-a)*i/count
                part('Mullion','metal',cat,u-.026,u+.026,lo,hi,.095)
    part('Wall',mat,'wall',prev,length,0,ht)
def H(l,y,x,X,*ops,**kw):wall(l,x,y,X,y,ops,**kw)
def J(l,x,y,Y,*ops,**kw):wall(l,x,y,x,Y,ops,**kw)
def floor(l,x,y,X,Y,mat='ivory'):
    B('Floor slab',mat,l,'slab',x,y,l*3.3-.2,X,Y,l*3.3)
def grid():
    floor(0,0,0,11.8,11.5)
    B('Raised plinth','stone',0,'slab',.04,.04,-.49,11.76,11.46,-.199)
    for l in [1,2]:
        floor(l,0,0,4.65,11.5)
        floor(l,7.15,0,11.8,11.5)
        floor(l,4.65,6,7.15,11.5)
        if l==2:floor(l,4.65,0,7.15,2.28)
    floor(1,-.22,-1.35,4.65,0)
    for l in (0,1):
        H(l,.1,0,11.8,*([W(.63,3.22,.23),W(4.82,2.16,.13,3.0)] if l==0 else [T(.65,3.16),W(4.82,2.16,.04,3.0)]),W(7.93,3.15,.58),t=.2,mat='white')
        J(l,.1,.2,11.3,W(.98,2.05,.8),W(4.62,.94,1.68,2.49),*([W(6.87,1.05,1.28),W(9.47,1.1,1.15)] if l==0 else [W(7.2,2.1,.45)]),t=.2,mat='white')
        J(l,11.7,.2,11.3,W(1.15,2.02,.76),W(4.65,.85,1.68,2.49),*([D(6.32,1.40,-1),W(8.36,2.32,.33)] if l==0 else [W(6.63,.85,1.68,2.49),W(9.45,1.47,.95)]),t=.2,mat='white')
        if l==0:H(0,11.4,0,11.8,W(.85,2.82,1.05),D(4.88,1.02,-1),T(7.18,3.87),t=.2,mat='white')
        else:
            H(1,11.4,4.5,11.8,W(.47,1.91,.55),W(3.51,3,.6),t=.2,mat='white')
            J(1,4.6,10.18,11.4,t=.2,mat='white')
            H(1,10.1,0,4.7,T(.65,3.22),t=.2,mat='white')
        # NE suite with ensuite entered directly from the room.
        J(l,7.37,.2,4.2)
        H(l,4.2,7.3,11.6,D(.37,1,-1),D(3.12,.86,1,True))
        J(l,9.35,4.27,6.15)
        H(l,6.15,9.28,11.6)
        # West wet stack. Ground common opens onto side passage, upper ensuite opens from NW bedroom.
        H(l,4.2,.2,2.35 if l==0 else 4.47,*([D(.24,.86,1),D(2.85,1,-1,True)] if l else []))
        J(l,2.35,4.2,6.15,*([D(.2,.88,-1)] if not l else []))
        H(l,6.15,.2,2.425)
        if l==1:J(1,4.4,.2,4.2)
        # Open stair with guard. The solid central spine supports the returning stair.
        J(l,5.9,3.48,6,t=.12,mat='teak')
        H(l,2.205,4.5,7.3,t=.15,mat='stone')
        for i in range(9):
            for right in (0,1):
                x=4.65+right*1.31
                y=3.48+.28*(i if right else 8-i)
                z=l*3.3+(.165*(i+1+10*right))
                B('Stair tread','teak',l,'stair',x,y,z-.165,x+1.19,y+.28,z)
                B('Nosing','oak',l,'stair',x,y,z-.028,x+1.19,y+.28,z+.002)
                gx=x+1.17 if right else x
                B('Stair balustrade','glass',l,'rail',gx,y,z-.13,gx+.024,y+.28,z+.98)
                B('Stair grip','walnut',l,'rail',gx-.01,y,z+.975,gx+.034,y+.28,z+1.02)
        B('Half landing','oak',l,'stair',4.65,2.28,3.3*l+1.45,7.15,3.48,3.3*l+1.65)
        for x in (4.66,7.12):
            B('Landing rail','glass',l,'rail',x,2.28,3.3*l+1.63,x+.025,3.48,3.3*l+2.65)
        if l==1:
            for x in (4.62,7.16):
                B('Stairwell guard','glass',1,'rail',x,.2,3.3,x+.025,6,4.38)
                B('Guard cap','metal',1,'rail',x-.01,.2,4.38,x+.034,6,4.42)
            B('Return guard','glass',1,'rail',5.9,5.99,3.3,5.92,6.01,4.34)
    # The double height window nook and stair opening have no intervening floor slab.
    # Continue the front spandrel and internal spine across that 200 mm zone.
    B('Foyer infill','white',1,'detail',4.65,0,3.10,7.15,.2,3.3)
    B('Stair infill','stone',1,'detail',4.65,2.13,3.10,7.15,2.28,3.3)
    B('Spine infill','teak',1,'detail',5.84,3.48,3.10,5.96,6,3.3)
    # Enclosed laundry, open L-shaped kitchen and rear garden access
    H(0,8.48,.2,2.35)
    J(0,2.35,6.225,8.55,D(.73,.91,-1,False))
    # Orchard bedroom with attached bathroom
    J(1,7.35,7.25,11.3)
    H(1,7.25,7.275,9.35,D(.32,1.0,1))
    J(1,9.35,6.225,8.15)
    H(1,8.15,9.275,11.6,D(.31,.86,-1))
    # Rooftop enclosure and terrace
    H(2,2.18,4.45,7.35,W(.46,1.98,.95,2.38),t=.2,ht=2.7,mat='white')
    H(2,7.32,4.45,7.35,D(1.43,1.08,1,True),t=.2,ht=2.7,mat='white')
    for x in [4.55,7.25]:J(2,x,2.28,7.22,W(.55,.94,1.12,2.39),t=.2,ht=2.7,mat='white')
    B('Stair pavilion roof','white',3,'roof',4.18,1.81,9.3,7.62,7.97,9.51)
    B('Void guard','glass',2,'rail',4.65,5.99,6.6,5.91,6.03,7.7)
    B('Void guard cap','metal',2,'rail',4.65,5.98,7.7,5.91,6.04,7.74)

    for l in (0,1):
        R(l,'Bedroom 1' if l==0 else 'Office / theatre',7.445,.2,11.6,4.125)
        R(l,'Bath 1' if l==0 else 'Bath 3',9.425,4.275,11.6,6.075)
        R(l,'Common bath' if l==0 else 'Bath 2',.2,4.275,2.275,6.075)
        R(l,'Living' if l==0 else 'Bedroom 2',.2,.2,4.325,4.125)
    R(0,'Window nook',4.45,.2,7.295,2.13,5.73,1.07)
    R(0,'Foyer',9.425,6.225,11.6,8.22,10.48,7.22)
    R(0,'Utility',.2,6.225,2.275,8.405)
    R(0,'Kitchen',.2,6.225,4.68,11.3,3.42,8.68,17.6)
    R(0,'Dining',5.25,8.05,8.64,11.3,6.95,9.14)
    R(0,'Garden seat',8.64,8.22,11.6,11.3,10.07,9.36)
    R(1,'Bath 4',9.425,6.225,11.6,8.075)
    R(1,'Bedroom 3',7.425,7.325,11.6,11.3,9.32,9.55,14.64)
    R(1,'Family lounge',.2,7.25,7.275,10.0,3.22,8.8,22.8)
    R(1,'Garden balcony',.2,10.2,4.5,11.45)
    R(1,'Front balcony',.1,-1.26,4.48,-.04)
    R(2,'Stair pavilion',4.65,2.28,7.15,7.22,5.82,6.63)
    R(2,'Sky lounge',.3,1.3,4.1,6)
    R(2,'Open terrace',.3,8,11.5,11.15)
    R(2,'Roof garden',7.8,.95,11.35,6.8)
    # The lane, pedestrian gate, porch and entrance share one uninterrupted axis.
    V(0,'East gate',18.04,7.22,11.65,7.22,1.15,1.44)
    V(0,'Front door',13.89,7.22,6.28,7.22,1.15,1.51)
    V(0,'Foyer',10.86,7.22,4.91,7.23,1.58,1.37)
    V(0,'Living',4.02,3.81,1.16,1.45)
    V(0,'Music nook',3.57,.6,5.63,1.8,1.44,.82)
    V(0,'Dining',9.18,7.45,6.16,9.45,1.58,1.15)
    V(0,'Kitchen',4.98,7.42,1.9,10.34)
    V(0,'Bedroom 1',7.98,3.77,10.05,1.4)
    V(0,'Covered parking',13.98,17.53,7.14,18.89,1.17,1.04)
    V(0,'Tank access',3.72,14.16,1.56,17.79,1.21,-.34)
    V(0,'Chicken run',4.62,25.02,3.57,27.35,.78,-.1)
    V(0,'Pond court',6.02,23.15,5.87,26.99,1.28,.05)
    V(0,'Pond',9.82,22.39,8.46,26.39,1.15,-.23)
    V(1,'Family lounge',6.92,6.72,2.76,8.94); V(1,'Bedroom 2',3.78,3.6,1.45,1.49)
    V(1,'Bedroom 3',10.64,8.99,8.68,10.56,1.48,1.08);V(1,'Office / theatre',9.95,3.77,8.84,1.25)
    V(1,'Orchard view',9.97,10.63,6.72,23.4,1.55,-.34)
    V(2,'Terrace',6.25,10.46,2.5,4.03);V(2,'Sky lounge',3.88,6.73,1.29,2.18)
def save():
    def rnd(x):
        if isinstance(x,float):return round(x,5)
        if isinstance(x,list):return [rnd(i) for i in x]
        if isinstance(x,dict):return {k:rnd(v) for k,v in x.items()}
        return x
    (out/'scene.json').write_text(json.dumps(rnd(S),separators=(',',':')))
    print('objects',len(objects),'walls',len(walls),'plot',plot)
if __name__=='__main__':
    # Generate the reference independently. Never replace the current house with the archive.
    out=base/'tmp/house/reference-r03'
    out.mkdir(parents=True,exist_ok=True)
    grid()
    for module in ('exterior','interior','refine'):
        p=base/f'house/{module}.py'
        if p.exists():exec(p.read_text())
    save()
