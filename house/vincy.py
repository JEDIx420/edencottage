"""Courtyard option for Eden Cottage. Run python3 house/vincy.py to regenerate.
Metres from the original NW corner, x east and y south. R03 stays immutable.
"""
import json
from math import sin, cos, pi, hypot, atan2
from random import Random
from design import base, S, palette, objects, rooms, walls, plants, B, J, H, D, T, W, O, V, floor

dest = base/'vincy'
original = json.loads((dest/'r03/scene.json').read_text())
exec((base/'house/furnishings.py').read_text())
rng = Random(53)
palette.update(wood='BE8353', bamboo='C7A574', bambooDark='95845A', plaster='F5EDE1',
               basalt='585651', cream='FFF5DC', ochre='C8844B', olive='65755C', brass='AD874E',
               linen='E8DAC2', walnut='754934', teak='B47647', ash='AEABA0', paving='D2C5B3')
S.update(revision='V01',depth=12.50,site=original['site'],solar=original['solar'],
         materials={key:'#'+value for key,value in palette.items()})
site=S['site']
site.update(landing=[10.55,5.95,12.55,8.50],entrySteps=[[12.55,0],[12.9,-.15],[13.25,-.30]],
            courts=[[6.5,-3.16,12.25,0],[4.55,12.5,10.55,15.0],[-1.42,5.86,0,8.38]])
# Enclosed floor plates, measured to outer faces. Include stair and utility once per floor.
# The entry is recessed 1.25 m. The balcony, two courts, external drying strip,
# detached canopy and stair head at roof level are separate from the two-storey total.
S['areas']={'ground':11.8*12.5-1.25*2.55,'first':11.8*12.5,'roofStair':5.36*2.9}
S['areas']['main']=S['areas']['ground']+S['areas']['first']
assert 3000 < S['areas']['main']/.3048**2 < 3200
# Reuse the surveyed outline, compound, carport, buried tank, pond, garden and PV rack.
for part in original['objects']:
    n,l=part['name'],part['level']
    if ((l==-1 and n not in ('Patio','Entry path')) or part['category'] in ('canopy','solar')
        or (l==2 and n in ('Pergola post','Planter','Garden bed','Pot','Cafe table','Chair',
                           'Sofa','Coffee table','Deck','Deck joint','Book','Vase','Lookout bench'))):
        objects.append(part)
for plant in original['plants']:
    x,y,z=plant['x'],plant['y'],plant['z']
    if (z>6 or (z<0 and (y>15 or y<-3.4 or (x<-.4 and not 5.3<y<8.9)
                         or (x>12.4 and (y<5.25 or y>9.3)) or (y<0 and x<5.65)))):
        if plant['kind']=='palm' and x<0:
            # Keep the canopy above the first-floor windows.
            plant['h']=11.6
            if y>0 and y<5:
                plant.update(x=-1.46,y=1.32,h=1.68,kind='shrub')
            elif y<0:
                plant.update(x=-1.75,y=-3.36,h=8.8)
            else:plant['y']=10.71
        if plant['kind']=='palm' and x>12 and y>12:
            plant['y']=14.08
        plants.append(plant)

def plant(x,y,z,h,k='tropical'):
    plants.append(dict(x=x,y=y,z=z,h=h,kind=k))

def pot(x,y,z,l,h=.48,r=.24):
    B('Pot','clay',l,'detail',x-r,y-r,z,x+r,y+r,z+h,kind='cyl')
    plant(x,y,z+h-.03,h*1.8)

def rail(l,x,y,u,v):
    z=l*3.3
    for name,mat,w,a,b in [('Edge curb','plaster',.12,0,.12),('Safety glazing','glass',.026,.12,1.12),('Handrail','metal',.05,1.12,1.16)]:
        B(name,mat,l,'rail',x-w/2,y-w/2,z+a,u+w/2,v+w/2,z+b)
    count=int(hypot(u-x,v-y)/1.45)+1
    for j in range(count+1):
        X=x+(u-x)*j/count; Y=y+(v-y)*j/count
        B('Rail post','bronze',l,'rail',X-.016,Y-.016,z+.1,X+.016,Y+.016,z+1.12)

def opening(s,w):
    return O('gap',s,w,0,2.68)

# The master is 4.20 x 5.52 m clear, about 250 sq ft. The other bedrooms have
# identical clear areas, with the bath and ground wardrobe recess measured separately.
north=5.72
sy=north+.15
ey=sy+2.50
south=ey+.15
standard=(12.30-south)*5.4
ward=.2+standard/4.2
st=S['stair']=dict(x=3,y=sy,width=2.5,run=2.52,landing=1.2,treads=9,alongX=True)
floor(0,0,0,10.55,12.50)
for a,b in [(0,5.95),(8.50,12.5)]:floor(0,10.55,a,11.8,b)
for x,y,u,v in [(.04,.04,10.53,12.46),(10.53,.04,11.76,5.94),(10.53,8.51,11.76,12.46)]:
    B('Raised plinth','basalt',0,'slab',x,y,-.48,u,v,-.2)
for l in (1,2):
    floor(l,0,0,11.8,sy)
    floor(l,0,ey,11.8,12.5)
    floor(l,0,sy,3,ey)
    floor(l,6.72,sy,11.8,ey)
floor(1,11.8,.18,13.10,5.6)
outside=dict(t=.2,mat='plaster')
# North openings, living slider, west service access and south outlooks.
H(0,.1,0,11.8,W(.76,3.15,.72),W(5.06,1.17,1.65,2.48),T(7.28,3.78),**outside)
H(1,.1,0,11.8,W(.82,3.10,.52),W(5.04,1.07,1.68,2.46),W(7.26,3.87,.44),**outside)
J(0,.1,.2,12.30,W(2.9,1.26,.8),D(5.96,.96,-1),W(7.17,.73,1.58,2.52),W(9.20,1.82,1.14),**outside)
J(1,.1,.2,12.30,W(3.16,1.75,.7),W(6.02,1.50,1.62,2.49),W(8.62,.77,.72),**outside)
H(0,12.4,0,11.8,W(1.07,1.48,1.13),T(5.43,3.62),W(9.65,1.56,.53),**outside)
H(1,12.4,0,11.8,W(.71,2.83,.52),W(6.28,1,1.63,2.46),W(8.58,2.73,.91),**outside)
# East-facing porch is tucked under the upper floor. Door and gate stay on axis.
J(0,11.70,.2,5.75,W(.79,3.62,.4),**outside)
H(0,5.85,10.35,11.8,W(.41,.78,.9),**outside)
J(0,10.45,5.95,8.5,D(.57,1.4,-1),**outside)
H(0,8.60,10.35,11.8,**outside)
J(0,11.70,8.7,12.3,W(.44,.97,1.65,2.46),W(2.33,1.1,.65),**outside)
J(1,11.7,.2,12.3,T(.87,3.71),W(6.09,1.53,.75),W(8.94,.97,1.65,2.46),W(10.66,1.12,.78),**outside)

# NW bedroom and shower room, with a timber wardrobe alcove beside the stair.
J(0,4.475,.2,sy-.15,D(.45,.9,1),D(3.53,1,-1,True))
J(0,6.67,.2,2.45)
H(0,2.45,4.55,6.745)
H(0,sy-.075,.2,6.72,t=.15)
# Laundry, enclosed walk-in pantry and kitchen. Sliding panels to dining.
J(0,2.925,sy,ey)
H(0,ey+.075,.20,4.55,D(.83,.96,-1))
J(0,4.55,south,12.30,T(1.77,1.87))
J(0,2.96,south,10.14,D(.63,.88,1,True),t=.10)
H(0,10.14,2.91,4.475,t=.1)
# Stacked WC pair. Hall entry west below, private north entry from office above.
for l in (0,1):
    if l==1:H(l,8.6,9.85,11.6,D(.22,.9,1))
    J(l,9.925,8.525,10.54,*([D(.39,.91,1)] if l==0 else []))
    H(l,10.54,9.85,11.60)
# Upper floor. The NE lounge opens to the landing. Its east balcony is shaded.
H(1,sy-.075,.2,6.72,D(1.27,.92,1))
J(1,4.475,.2,north,D(.60,.93,1),D(3.53,1,-1,True))
J(1,6.67,.2,2.45)
H(1,2.45,4.55,6.745)
J(1,2.925,sy,ey)
H(1,ey+.075,.20,6.72)
J(1,5.675,south,12.30,D(.21,1.01,-1),D(2.14,.9,-1,True))
H(1,10.29,5.75,7.975)
H(1,sy-.075,7.90,11.60)
J(1,7.975,sy,12.30,D(.55,1.02,1))
# West turn, ten rises each way. Under the high end of the returning
# flight a recessed upholstered seat faces the dining space.
for l in (0,1):
    z=3.3*l
    H(l,sy+1.25,4.2,6.72,t=.12,mat='teak')
    B('Spine infill','teak',l+1,'detail',4.2,sy+1.19,z+3.1,6.72,sy+1.31,z+3.30)
    for i in range(9):
        for ret in (0,1):
            x=4.2+.28*(i if ret else 8-i)
            y=sy+1.31*ret
            h=z+.165*(i+1+10*ret)
            B('Stair tread','teak',l,'stair',x,y,h-.165,x+.28,y+1.19,h)
            B('Nosing','oak',l,'stair',x,y,h-.025,x+.28,y+1.19,h+.002)
            Y=y+1.155*ret
            B('Stair balustrade','glass',l,'rail',x,Y,h-.04,x+.28,Y+.023,h+.975)
            B('Stair grip','walnut',l,'rail',x,Y-.012,h+.97,x+.28,Y+.036,h+1.02)
    B('Half landing','oak',l,'stair',3,sy,z+1.45,4.2,ey,z+1.65)

# The nook stays entirely under the return, behind the stair exit line.
B('Stair lining','teak',0,'detail',4.62,sy+1.31,0,4.71,ey,1.94)
B('Nook back','wood',0,'detail',4.7,ey-1,.02,6.70,ey-.92,1.85)
B('Nook end','wood',0,'detail',6.61,ey-1,.02,6.71,ey,2.74)
F('Reading bench','walnut',0,4.72,ey-.91,1.89,.91,.32)
F('Reading bench','linen',0,4.72,ey-.88,1.89,.9,.138,.32)
F('Reading bench','fabric',0,4.72,ey-.91,1.89,.2,.44,.455)
for i,m in enumerate(['sage','linen','ochre']):
    roundel('Cushion',m,0,5.04+i*.54,ey-.55,.49,.21,.41,.465,'ball')
F('Cove','glow',0,4.8,ey-.025,1.72,.025,.03,.21)
F('Picture','olive',0,5.19,ey-.92,.99,.046,.6,1.03)
F('Print','sand',0,5.29,ey-.87,.43,.01,.4,1.13)
# Roof access clear of the original solar rack, which moves north only if needed.
H(2,sy-.10,2.8,8.16,W(1.14,1.05,1,2.4),t=.2,ht=2.7)
H(2,ey+.10,2.8,8.16,W(1.18,1.98,1,2.4),t=.2,ht=2.7)
J(2,2.9,sy,ey,t=.2,ht=2.7)
J(2,8.06,sy,ey,D(1.31,1.06,1,True),t=.2,ht=2.7)
B('Stair pavilion roof','plaster',3,'roof',2.58,sy-.38,9.30,8.36,ey+.4,9.51)
rail(2,6.72,sy,6.72,sy+1.21)
for edge in [(.1,.1,11.7,.1),(.1,12.4,11.7,12.4),(.1,.1,.1,12.4),(11.7,.1,11.7,12.4)]:rail(2,*edge)
# Slide the PV assembly north, preserving all ten modules and their six-degree tilt.
# Move the north transverse rail and its two posts in from the parapet.
for o in objects:
    name=o['name']
    if o['category']=='solar' or name=='Pergola post':
        c=o['center']
        if name in ('PV cross rail','Pergola post') and c[1]<2:
            c[1]+=.64
            fall=.64*sin(pi/30)/cos(pi/30)
            if name=='Pergola post':
                o['size'][2]-=fall
                c[2]-=fall/2
            else:c[2]-=fall
        c[1]-=1.56
    if o['level']==2 and name in ('Deck','Deck joint','Sofa','Coffee table','Book','Vase'):
        o['center'][1]-=.51
    if o['level']==2 and name=='Pot' and o['center'][1]>8:o['center'][1]+=.70
for p in plants:
    if p['z']>6 and p['y']>8:p['y']+=.7

# East elevation. Deep continuous timber-lined eaves over a pale framed loggia,
# an open middle bay and screened office. Keep the roof garden open to the sky.
def trim(n,m,l,x,y,z,X,Y,Z,a=0):
    B(n,m,l,'detail',x,y,z,X,Y,Z,a)
def eave(l,x,y,X,Y,z):
    trim('Roof edge','metal',l,x,y,z-.05,X,Y,z+.03)
    trim('Fascia','plaster',l,x+.026,y+.026,z-.145,X-.026,Y-.026,z-.05)
    trim('Timber soffit','wood',l,x+.05,y+.05,z-.197,X-.05,Y-.05,z-.145)
    if X-x<Y-y:
        for i in range(1,int((X-x)/.15)):
            u=x+.15*i
            trim('Soffit seam','walnut',l,u,y+.055,z-.201,u+.009,Y-.055,z-.197)
    else:
        for i in range(1,int((Y-y)/.15)):
            v=y+.15*i
            trim('Soffit seam','walnut',l,x+.055,v,z-.201,X-.055,v+.009,z-.197)
eave(2,11.78,-1.04,13.89,13.35,6.70)
eave(2,-.58,-1.04,11.78,.01,6.70)
eave(2,-.58,12.49,11.78,13.35,6.70)
eave(2,-.58,.01,.01,12.49,6.70)
eave(1,-.43,-.78,11.8,.01,3.28)
eave(1,11.78,-.78,13.18,12.96,3.09)
eave(1,10.37,5.74,11.8,8.72,3.09)
eave(1,0,12.48,4.5,13.1,3.25)
# Pale projecting frame with a small return at the north corner.
for a,b in [(.09,.30),(5.53,5.74)]:
    trim('Loggia return','plaster',1,11.76,a,3.12,13.19,b,6.32)
    trim('Timber lining','teak',1,11.8,b if a<1 else a-.042,3.32,13.06,b+.042 if a<1 else a,6.09)
trim('Loggia lintel','plaster',2,11.79,.10,6.08,13.19,5.73,6.32)
trim('Loggia lining','wood',2,11.81,.30,6.035,13.04,5.53,6.08)
trim('Loggia sill','plaster',1,11.77,.10,3.09,13.19,5.73,3.36)
rail(1,13.04,.29,13.04,5.55)
for a,b in [(5.68,8.22),(8.22,12.44)]:
    trim('Office sill','plaster',1,11.77,a,3.10,12.85,b,3.32)
    trim('Screen header','plaster',2,11.79,a,6.08,12.85,b,6.30)
trim('Office return','plaster',1,11.79,12.24,3.29,12.85,12.44,6.20)
for i in range(25):
    y=8.0+.17*i
    trim('Teak brise soleil','wood' if i%4 else 'teak',1,12.46,y,3.31,12.62,y+.048,6.12,-12)
for i in range(6):
    trim('Loggia shutter','wood',1,12.83,.38+i*.158,3.35,13.03,.432+i*.158,6.07,-17)
# Fixed lower glazing in front of the low-sill upper windows.
for wall in walls:
    if wall['level']!=1:continue
    x,y=wall['a']
    for slot in wall['openings']:
        if slot['kind']!='window' or slot['sill']>=1.10:continue
        a=slot['start']
        if wall['a'][1]==wall['b'][1]:
            trim('Fixed pane rail','metal',1,x+a,y-.038,4.39,x+a+slot['w'],y+.038,4.426)
        else:
            trim('Fixed pane rail','metal',1,x-.038,y+a,4.39,x+.038,y+a+slot['w'],4.426)
# A darker entrance base and fine battens against the north light.
for a,b in [(.05,.97),(4.61,5.82),(8.53,9.13),(10.14,11.02),(12.14,12.49)]:
    trim('Stone facing','basalt',0,11.79,a,-.05,11.89,b,2.9)
for a,b in [(9.13,10.14),(11.02,12.14)]:
    trim('Stone facing','basalt',0,11.79,a,-.05,11.89,b,.65 if a>10 else 1.65)
    trim('Stone facing','basalt',0,11.79,a,2.65 if a>10 else 2.46,11.89,b,2.9)
for i in range(12):
    x=4.55+i*.182
    for l in (0,1):trim('North screen','teak',l,x,-.34,3.3*l,x+.063,-.13,3.3*l+3.08,-16)
for l in (0,1):
    for a,b in [(.09,.48),(4.12,4.45),(6.81,7.1),(11.39,11.76)]:
        trim('Frame','plaster',l,a,-.34,l*3.3,b,.01,l*3.3+3.08)
for x in (7.18,11.25):
    trim('North lantern','brass',0,x-.045,-.102,.92,x+.045,-.01,1.79)
    trim('North lamp','glow',0,x-.023,-.113,1.02,x+.023,-.1,1.68)
# A planted edge below the timber screen softens the stone base.
trim('Sill planter','basalt',1,12.19,8.12,3.19,12.85,12.18,3.47)
for j in range(13):
    plant(12.72,8.27+j*.31,3.44,.29+.21*rng.random())
for i in range(9):
    y=8.34+i*.44
    for j in range(4+i%4):
        roundel('Trailing leaf','green' if j%2 else 'olive',1,12.89,y+.031*sin(j),.085,.117,.128,.18-.074*j,'ball')
for y in (.72,5.1,7.6):
    pot(12.35,y,3.33,1,.40,.22)
for (x,y,L) in [(8.61,3.43,0),(8.68,3.65,1),(2.45,2.11,0),(2.45,2.11,1),(2.83,10.31,1),(9.79,7.08,1)]:
    roundel('Fan spindle','bronze',L,x,y,.05,.05,.27,2.825)
    roundel('Motor','walnut',L,x,y,.218,.218,.11,2.731)
    for a in range(0,360,120):
        t=pi*a/180
        F('Fan blade','teak',L,x+.37*cos(t)-.29,y+.37*sin(t)-.06,.58,.12,.019,2.78,a=a)
# Porch. Keep the gate axis free between the lit risers and entrance bench.
trim('Entry path','gravel',0,13.25,6.18,-.462,15,8.26,-.44)
for i in range(3):
    x=13.26+.57*i
    trim('Approach stone','paving',0,x,6.46,-.445,x+.522,7.98,-.412)
for i,(start,end,h) in enumerate([(10.55,12.55,0),(12.55,12.90,-.15),(12.9,13.25,-.30)]):
    trim('Porch tread','paving',0,start,5.95,-.45,end,8.5,h)
    trim('Step light','glow',0,end,6.03,h-.071,end+.006,8.42,h-.052)
sofa(0,10.77,5.99,1.54,.47,'N','linen')
for y in [6.28,8.15]:
    trim('Entry lamp','metal',0,10.55,y-.07,.96,10.67,y+.07,1.91)
    trim('Entry lamp','glow',0,10.67,y-.046,1.07,10.68,y+.046,1.8)
for y in [6.42,7.22,8.02]:roundel('Porch downlight','glow',0,11.76,y,.1,.1,.019,2.88)
pot(12.22,8.12,0,0,.5)
pot(10.91,8.27,0,0,.32,.16)
for i in range(5):plant(12.61+i*.16,5.74,-.43,.6+.3*rng.random())
# Level north pocket court, a gently curved stepping path and actual bamboo fence.
trim('Court foundation','gravel',0,6.46,-3.22,-.458,12.30,0,-.056)
trim('Timber threshold','wood',0,6.73,-.79,-.069,11.69,0,-.014)
for i in range(6):
    y=-.75+.13*i
    trim('Threshold seam','walnut',0,6.74,y,-.014,11.67,y+.009,-.012)
for i in range(11):
    x=6.91+i*.46
    y=-1.70+.34*sin(.81*i)
    B('River stone','paving',0,'detail',x-.205,y-.47,-.073,x+.205,y+.47,-.031,angle=6*sin(i),kind='cyl')
for i in range(79):
    x=6.46+i*.074
    top=1.88+rng.uniform(-.07,.13)
    B('Bamboo fence','bambooDark' if i%4==0 else 'bamboo',0,'detail',x,-3.19,-.44,x+.07,-3.12,top,kind='cyl')
    if i%2==0:
        for j in range(3):
            z=.21+j*.61+.18*sin(i)
            B('Bamboo node','bambooDark',0,'detail',x-.002,-3.195,z,x+.073,-3.116,z+.016,kind='cyl')
for z in (.23,1.43):trim('Fence tie','walnut',0,6.43,-3.133,z,12.32,-3.097,z+.035)
for i in range(21):
    plant(6.57+.27*i,-2.87,-.055,rng.uniform(.36,1.47),'grass' if i%2 else 'tropical')
for i in range(60):
    x=rng.uniform(6.69,12.05); y=rng.uniform(-2.81,-2.55)
    roundel('Pebble','ash' if i%2 else 'ivory',0,x,y,.17,.13,.073,-.068,'ball')
sofa(0,11.44,-2.32,.61,1.40,'E','fabric',-.042)
pot(6.94,-.43,-.022,0,.53)
for x,y in [(7.24,-2.76),(9.48,-2.76),(11.71,-2.76),(6.93,14.69),(9.79,14.69)]:
    roundel('Garden lamp','metal',0,x,y,.084,.084,.48,-.075)
    roundel('Lantern','glow',0,x,y,.09,.09,.124,.405)
# South court is outdoors beneath a continuation of the first-floor slab,
# with access to the garden alongside the west edge of the carport.
trim('Court slab','paving',0,4.55,12.5,-.46,10.55,14.98,-.023)
trim('Coffee canopy','plaster',1,4.54,12.48,3.04,10.55,14.37,3.30)
trim('Canopy soffit','wood',1,4.64,12.49,2.986,10.45,14.27,3.04)
for i in range(10):
    y=12.58+i*.166
    trim('Soffit joint','walnut',1,4.66,y,2.98,10.44,y+.011,2.986)
for x in (4.75,10.33):
    trim('Courtyard post','bronze',0,x-.051,14.06,-.026,x+.051,14.17,3.04)
for x in (5.2,6.5,7.8,9.1,10.1): roundel('Canopy light','glow',1,x,14.01,.08,.08,.014,-.33)
for i in range(4):
    trim('Garden stone','paving',0,5.25+i*.72,13.18,-.023,5.87+i*.72,14.07,-.012)
for x in (4.38,4.08):
    trim('Garden tread','ash',0,x-.13,12.54,-.46,x+.17,14.02,-.16 if x>4.3 else -.31)
sofa(0,9.47,12.84,.79,1.57,'E','sage',-.02)
chair(0,8.18,14.21,'W')
low(0,8.75,13.90,-.02)
trim('Planter','stone',0,5.14,14.51,-.045,10.36,14.98,.24)
for i in range(16):plant(5.34+i*.31,14.76,.23,rng.uniform(.39,1.05))
plant(2.67,14.48,-.45,2.2,'shrub')
for i in range(6):plant(1.12+i*.37,13.26,-.43,.74+rng.random()*.56,'tropical')
for i in range(7):plant(3.54,12.39+i*.34,-.43,.79)
# West, open air and accessed only through the laundry.
trim('Drying slab','tile',0,-1.42,sy,-.465,0,ey,-.041)
for y in [sy,ey]:trim('Drying screen','ash',0,-1.42,y-.04,-.44,0,y+.04,1.16)
for i in range(20):
    trim('Drying louvre','teak',0,-1.42,sy+i*.128,-.46,-1.345,sy+.063+i*.128,1.72,-18)
for y in [sy+.18,ey-.18]:
    trim('Drying post','metal',0,-1.24,y,-.04,-1.2,y+.046,2.14)
    trim('Drying rail','metal',0,-1.28,y,2.13,-.31,y+.046,2.16)
for i in range(5):trim('Clothes line','ash',0,-1.22+i*.207,sy+.18,2.14,-1.212+i*.207,ey-.17,2.15)

# Furniture, fixtures and fitted storage.
def bedroom(l,x,y):
    bed(l,x,y)
    F('Bed art','walnut',l,x-.033,y+.14,.035,1.5,.88,1.30)
    F('Bed art','linen',l,x+.002,y+.176,.012,1.43,.80,1.34)
    for j in range(7):
        F('Print','olive' if j%2 else 'ochre',l,x+.014,y+.25+.19*j,.012,.135,.15+.47*sin(pi*j/6),1.40)
    F('Nightstand','teak',l,x+.10,y+1.98,.44,.42,.46)
    roundel('Lamp','glow',l,x+.31,y+2.18,.18,.18,.31,.46)
bedroom(0,.25,1.07)
unit('Wardrobe',0,.22,ward,3.92,north-ward)
bedroom(1,.25,1.07)
sofa(1,.38,3.81,.73,1.43,'W','sage')
unit('Wardrobe',1,6.064,.21,.51,2.15)
unit('Wardrobe',1,4.58,1.88,1.45,.47,1.04)
F('Dressing mirror','glass',1,4.77,2.348,1.12,.016,1.17,1.06)
bedroom(1,.25,9.54)
unit('Wardrobe',1,3.67,11.69,1.87,.55)
F('Writing shelf','teak',1,2.81,8.56,1.61,.47,.07,.75)
chair(1,3.52,9.4,'S')
# Three private showers. Both separate WCs are dry, with the same drain location.
for l,x,y,d in [(0,4.57,.23,2.10),(1,.23,5.89,2.44),(1,5.77,10.39,1.88)]:
    if l==0:
        # Shower on the east, clear of the bedroom door on the west wall.
        shower(l,5.745,y,d)
        # Reverse the screen to the approach side.
        for o in objects[-3:-1]:o['center'][0]-=.805
        toilet(l,5.43,2.34)
        basin(l,4.569,1.895)
    else:
        shower(l,x,y,d)
        toilet(l,x+1.22,y+d-.005)
        basin(l,x+1.48,y+d-.455)
for l in [0,1]:
    toilet(l,11.05,10.43)
    if l: basin(l,10.04,9.985)
    F('Towel bar','bronze',l,11.534,8.84,.055,.55,.045,1.04)
basin(0,9.06,9.93)
F('Vanity back','wood',0,8.95,10.38,.90,.074,2.29)
for i in range(7):F('Wash screen','teak',0,8.83,9.7+i*.132,.095,.044,2.55,a=17)
# Ventilated locker, bench with a shoe drawer, key shelf and umbrella pot.
trim('Foyer inlay','paving',0,8.02,5.95,.003,10.35,8.48,.012)
F('Locker back','wood',0,8.06,5.95,2.29,.044,2.47)
for x in (8.06,9.76):
    F('Entry storage','walnut',0,x,5.99,.56,.47,2.45)
    for i in range(12):
        F('Locker grille','wood',0,x+i*.047,6.46,.031,.042,2.38,.04)
    F('Pull bar','brass',0,x+.43,6.5,.016,.022,.50,.91)
F('Entry storage','wood',0,8.62,6,1.14,.49,.35)
F('Bench cushion','fabric',0,8.62,6.01,1.14,.49,.114,.35)
F('Locker back','teak',0,8.62,5.99,1.14,.05,2.46)
F('Key shelf','oak',0,8.62,6.02,.41,.18,.045,.995)
F('Cupboard','wood',0,8.62,6.03,1.14,.37,.44,2)
for x in [8.87,9.2,9.53]:roundel('Coat peg','brass',0,x,6.09,.052,.068,.08,1.68)
roundel('Umbrella stand','bronze',0,10.07,8.117,.32,.32,.54)
for x in [10.02,10.13]:roundel('Umbrella','olive',0,x,8.106,.06,.09,.71,.07)
# Preserve the music spot beside the living room, uncrowded route to north doors.
for o in original['objects']:
    if o['name'] in ('Guitar','Guitar strings','Piano','Piano keys','Piano bench'):
        o['center'][0]-=.09
        o['center'][1]+=3.44
        objects.append(o)
for l in (0,1):
    F('Rug','sand',l,8.23,1.14,2.89,3.56,.02)
    sofa(l,10.52,1.72,.86,2.62,'E','linen')
    sofa(l,8.71,4.15,1.80,.84,'S','sage')
    low(l,9.49,2.92,.02)
    F('Low console','wood',l,6.79,1.03,.35,2.10,.46)
    F('Media wall','walnut',l,6.75,.92,.072,2.38,2.47)
    F('Living display','night',l,6.82,1.20,.071,1.77,1.02,.85)
    F('Living display','screen',l,6.892,1.24,.01,1.69,.94,.89)
    pot(11.12,.71,l*3.30,l,.4)
sofa(1,4.69,2.59,1.75,.77,'N','linen')
F('Library','teak',1,5.01,5.30,1.42,.4,2.19)
for i in range(5):
    for j in range(12):
        F('Books',rng.choice(['cream','walnut','sage','blue','sand']),1,5.07+j*.105,5.235,.09,.18,rng.uniform(.19,.32),.18+i*.39)
F('Reading bench','linen',1,12.06,3.57,.48,1.23,.47)
# U-shaped kitchen. Cold storage, rinse with adjacent dishwasher, clear prep,
# then south-facing cooking and a tall oven / OTG pair at the end of the run.
for x,y,w,d in [(.21,8.54,.785,.64),(.21,9.18,.64,2.49),(.21,11.67,3.52,.62)]:
    F('Kitchen counter','wood',0,x,y,w,d,.864)
    F('Kitchen counter','marble',0,x-.01,y-.01,w+.02,d+.02,.055,.864)
for i in range(5):
    y=9.19+i*.492
    F('Shutter','oak',0,.85,y,.022,.477,.741,.091)
    F('Pull bar','bronze',0,.875,y+.125,.024,.23,.027,.767)
for i in range(5):
    x=.88+i*.57
    F('Shutter','oak',0,x,11.65,.55,.024,.741,.091)
    F('Pull bar','bronze',0,x+.15,11.62,.25,.028,.026,.762)
F('Fridge','metal',0,2.023,8.54,.808,.71,2.12)
for i in range(2):
    F('Fridge','ash',0,2.026+i*.403,9.246,.393,.04,1.45,.625)
    F('Pull bar','metal',0,2.36+i*.109,9.286,.026,.038,.77,.91)
F('Fridge','ash',0,2.026,9.246,.794,.04,.57,.023)
F('Sink','metal',0,.266,9.35,.49,.81,.025,.919)
F('Sink bowl','ash',0,.3,9.38,.41,.75,.013,.943)
F('Mixer','bronze',0,.23,9.76,.044,.04,.34,.926)
F('Mixer','bronze',0,.23,9.76,.234,.04,.045,1.24)
F('Dishwasher','metal',0,.878,10.25,.046,.608,.79,.073)
F('Dishwasher','ash',0,.921,10.26,.012,.582,.61,.086)
F('Hob','night',0,2.69,11.72,.82,.5,.026,.921)
for x in (2.87,3.31):
    for y in (11.84,12.09):roundel('Burner','stone',0,x,y,.18,.18,.02,.947)
F('Hood','metal',0,2.63,11.7,.94,.59,.11,1.77)
F('Hood','metal',0,2.90,11.93,.40,.36,1.23,1.88)
unit('Oven tower',0,3.73,11.65,.69,.64,2.52)
for name,z in [('Oven',.58),('OTG',1.25)]:
    F(name,'night',0,3.76,11.58,.615,.055,.583,z)
    F('Oven glass','screen',0,3.813,11.57,.51,.016,.364,z+.057)
    F('Pull bar','ash',0,3.81,11.53,.52,.055,.034,z+.474)
for i in range(5):
    F('Pantry shelf','teak',0,3.04,8.565,1.38,.282,.047,.29+.428*i)
    F('Pantry shelf','oak',0,4.129,8.86,.287,1.20,.047,.29+.428*i)
    for j in range(5):
        roundel('Pantry jar',['cream','ochre','olive'][(i+j)%3],0,3.207+j*.224,8.71,.16,.175,.174+.03*(j%3),.34+.428*i)
for i in range(3):
    F('Glass pocket','frost',0,4.55+.032*i,9.425,.027,.704,2.42,.056)
    F('Pocket trim','wood',0,4.55+.032*i,10.10,.036,.036,2.47)
# Display shelves, pots, recessed task lighting and cabinetry around the U.
for j in range(2):
    F('Spice shelf','teak',0,.23,11.13,.37,1.06,.048,1.56+j*.43)
    F('Counter light','glow',0,.54,11.14,.032,1.02,.018,1.542+j*.43)
    for k in range(4):
        roundel('Spice jar',['cream','olive','ochre','cream'][k],0,.431,11.25+.24*k,.141,.14,.164+.071*(k%2),1.61+j*.43)
        roundel('Jar lid','oak',0,.431,11.25+.24*k,.143,.14,.03,1.774+.071*(k%2)+j*.43)
F('Upper cupboard','oak',0,.61,11.97,.42,.31,1.04,1.60)
F('Upper cupboard','oak',0,.22,8.55,.75,.37,1.02,1.61)
F('Bridge cupboard','oak',0,2.04,8.56,.79,.63,.5,2.15)
for i in range(3):
    roundel('Canister','ivory',0,1.21+.18*i,12.12,.137,.134,.15+.048*i,.923)
    roundel('Canister lid','teak',0,1.21+.18*i,12.12,.139,.137,.029,1.073+.048*i)
F('Chopping board','oak',0,1.89,11.78,.49,.33,.042,.924)
F('Task light','glow',0,2.78,11.803,.62,.05,.013,1.75)
pot(.55,8.88,.93,0,.16,.116)
for x in (1.4,2.7,3.8):roundel('Downlight','glow',0,x,10.78,.094,.094,.017,3.08)
for i in range(4):
    for j in range(3):
        F('Lidded basket','bamboo',0,4.16,8.94+.36*j,.23,.32,.242,.338+.428*i)
        F('Rim','walnut',0,4.145,8.928+.36*j,.264,.344,.033,.58+.428*i)
# Laundry worktop, washer, cleaning press and tall broom storage.
F('Utility counter','oak',0,.23,7.73,.68,.61,.88)
F('Laundry sink','metal',0,.25,7.74,.62,.59,.08,.88)
F('Washer','pearl',0,2.161,6.03,.659,.678,.93)
F('Washer face','metal',0,2.14,6.068,.025,.58,.679,.09)
roundel('Washer glass','screen',0,2.121,6.36,.045,.44,.44,.204,'ball')
unit('Cleaning press',0,2.24,6.74,.57,1.53,2.53)
for i in range(3):F('Laundry shelf','teak',0,.226,8.07,.68,.27,.046,1.39+.37*i)
# Six places and a generous garden-facing sliding opening.
F('Dining table','walnut',0,5.61,10.265,2.20,.936,.067,.717)
for x in [5.73,7.60]:
    for y in [10.38,11.03]:F('Dining table','teak',0,x,y,.074,.074,.717)
for x in [6.01,6.71,7.41]:
    for y,s in [(9.95,'N'),(11.54,'S')]:
        chair(0,x,y,s)
        v=10.48 if s=='N' else 10.98
        F('Place mat','sand',0,x-.214,v-.15,.428,.30,.009,.784)
        roundel('Plate','pearl',0,x,v,.245,.245,.016,.793)
        roundel('Tumbler','glass',0,x+.153,v+.07,.069,.069,.136,.793)
    pendant(0,x,10.73)
# South east office. The northern end doubles as a media room.
F('Projector screen','night',1,8.51,5.88,2.42,.046,1.33,.75)
F('Projector screen','screen',1,8.59,5.93,2.26,.013,1.19,.82)
F('AV unit','teak',1,8.56,5.94,2.34,.299,.38)
sofa(1,8.67,7.43,1.51,.76,'S','blue')
F('Projector','pearl',1,9.55,7.91,.296,.284,.16,2.7)
F('Work desk','wood',1,8.39,11.58,2.88,.68,.066,.74)
for x in [8.44,11.10]:F('Work desk','walnut',1,x,11.61,.081,.602,.74)
F('Monitor','metal',1,9.53,12.012,.108,.082,.211,.8)
F('Monitor','metal',1,9.1,11.99,.99,.048,.578,.967)
F('Monitor','blue',1,9.13,11.98,.927,.011,.52,.992)
F('Keyboard','night',1,9.32,11.682,.496,.142,.02,.811)
chair(1,9.53,11.12,'N')

def R(level,name,x,y,u,v,lx=None,ly=None,area=None):
    rooms.append(dict(level=level,name=name,rect=[x,y,u,v],
                      label=[lx or (x+u)/2,ly or (y+v)/2],area=area or (u-x)*(v-y)))

# Room areas are inside wall faces. Exclude service recesses and private WCs.
R(0,'Bedroom 1',.2,.2,4.4,ward)
R(0,'Bath 1',4.55,.2,6.595,2.375)
R(0,'Living',6.745,.2,11.6,5.75)
R(0,'Music nook',4.55,2.525,6.745,north)
R(0,'Foyer',8.03,5.95,10.35,8.50)
R(0,'Dining',4.625,south,8.82,12.30)
R(0,'Kitchen',.2,south,4.475,12.3,1.95,10.44,(4.475-.2)*(12.3-south)-(4.475-2.91)*(10.19-south))
R(0,'Pantry',3.01,south,4.475,10.09)
R(0,'Utility',.2,sy,2.85,ey)
R(0,'Common WC',10,8.70,11.60,10.465)
R(0,'Handwash',8.88,8.70,9.85,10.38)
for name,extent in zip(['North courtyard','South courtyard','Drying yard'],site['courts']):R(0,name,*extent)
R(0,'Porch',10.55,5.95,12.55,8.50)
R(1,'Master bedroom',.2,.2,4.40,north)
R(1,'Dressing room',4.55,.2,6.595,2.375)
R(1,'Master bath',.2,sy,2.85,ey)
R(1,'Family lounge',4.55,.2,11.60,north,9.04,2.78,(11.60-4.55)*5.52-(6.745-4.55)*(2.525-.2))
R(1,'East balcony',11.80,.30,13.04,5.53)
R(1,'Bedroom 3',.2,south,5.6,12.30)
R(1,'Bath 3',5.75,10.365,7.9,12.30)
R(1,'Office / theatre',8.05,sy,11.6,12.30,9.41,7.21,3.55*(12.3-sy)-1.75*(10.615-8.5))
R(1,'Office WC',10,8.70,11.60,10.465)
R(2,'Stair pavilion',3,sy,7.96,ey)
R(2,'Sky lounge',.37,.82,4.15,5.56)
R(2,'Open terrace',.30,8.78,11.50,12.20)
R(2,'Roof garden',8.45,.95,11.35,6.8)
# Record which side is primary when a named space has moved between designs.
S['correspondence']={'Master bedroom':'Bedroom 2','Master bath':'Bath 2','Bath 3':'Bath 4',
    'Office WC':'Bath 3','Common WC':'Common bath','South courtyard':'Garden seat',
    'North courtyard':'Window nook','East balcony':'Front balcony','Porch':'Front door','Reading nook':'Window nook',
    'Kitchen appliances':'Kitchen','Pantry':'Kitchen','Drying yard':'Utility',
    'Dressing room':'Bedroom 2','Handwash':'Common bath','Cinema':'Office / theatre',
    'Coffee view':'Garden seat'}
for v in original['views']:
    if v['name'] in ('East gate','Covered parking','Tank access','Pond'):S['views'].append(v)
V(0,'Front door',13.94,7.22,10.52,7.19,1.15,1.27)
V(0,'Porch',12.04,8.09,10.63,6.66,1.54,1.06)
V(0,'Foyer',10.04,7.94,8.99,6.10,1.55,1.14)
V(0,'Living',7.75,5.13,9.47,1.28,1.52,1.02)
V(0,'North courtyard',7.01,-1.13,11.31,-1.92,1.46,.87)
V(0,'Music nook',6.18,3.16,5.68,5.42,1.5,.97)
V(0,'Bedroom 1',3.99,3.88,.67,1.83,1.57,.95)
V(0,'Bath 1',4.92,.58,5.56,2.12,1.5,.91)
V(0,'Dining',8.26,8.89,6.36,11.50,1.58,1.03)
V(0,'Reading nook',7.14,9.28,5.54,7.98,1.51,.82)
V(0,'Handwash',9.42,8.29,9.36,10.38,1.52,1.04)
V(0,'Common WC',10.43,9.04,10.95,10.15,1.55,.77)
V(0,'Kitchen',3.96,10.56,1.05,11.49,1.57,1.15)
V(0,'Kitchen appliances',1.21,9.78,3.16,11.94,1.57,1.23)
V(0,'Pantry',2.19,9.77,4.09,9.16,1.54,1.19)
V(0,'Utility',.50,7.24,2.60,6.55,1.48,.94)
V(0,'Drying yard',-.77,6.31,-.63,8.26,1.52,1.45)
V(0,'South courtyard',5.41,13.30,9.25,13.70,1.47,1.02)
V(0,'Coffee view',9.19,13.08,3.25,13.83,1.3,.98)
V(0,'Chicken run',3.26,24.57,3.38,27.56,1.13,-.15)
V(0,'Pond court',6.22,22,5.93,27.8,1.13,-.28)
V(1,'Family lounge',7.72,5.14,9.91,1.90,1.57,1.12)
V(1,'East balcony',12.45,1.52,12.32,4.13,1.56,1.02)
V(1,'Master bedroom',3.94,4.94,1.41,1.98,1.58,1.03)
V(1,'Master bath',1.78,6.28,1.61,8.12,1.51,.88)
V(1,'Dressing room',4.99,.78,6.28,1.65,1.51,1.14)
V(1,'Bedroom 3',5.14,10.72,1.46,10.37,1.58,1.03)
V(1,'Bath 3',6.91,10.72,6.75,12.10,1.5,.92)
V(1,'Office / theatre',8.43,9.38,9.93,11.96,1.55,1.16)
V(1,'Cinema',10.78,8.12,9.55,5.89,1.54,1.32)
V(1,'Office WC',10.50,9.09,10.74,10.24,1.51,.86)
V(1,'Orchard view',2.66,11.88,3.19,22.29,1.55,-.28)
V(2,'Terrace',4.18,11.76,8.76,8.8,1.55,1.11)
V(2,'Stair pavilion',7.50,7.94,4.23,7.66,1.54,-.2)
V(2,'Sky lounge',3.53,5.01,1.67,2.09,1.58,1.05)
V(2,'Roof garden',8.78,5.50,10.46,2.99,1.58,1.12)

# Flag centreline intervals longer than one metre in aggregate for structural review.
def offsets():
    for i,w in enumerate(walls,1):
        level=w['level']
        if not level:continue
        k=int(w['a'][0]==w['b'][0])
        a,b=w['a'][k],w['b'][k]
        fixed=w['a'][1-k]
        remaining=[(a,b)]
        for below in walls:
            if below['level']!=level-1:continue
            half=below['t']/2
            lo=[below['a'][j]-(half if below['a'][j]==below['b'][j] else 0) for j in [0,1]]
            hi=[below['b'][j]+(half if below['a'][j]==below['b'][j] else 0) for j in [0,1]]
            if lo[1-k] <= fixed <= hi[1-k]:
                remaining=[s for p,q in remaining for s in [(p,min(q,lo[k])),(max(p,hi[k]),q)] if s[1]-s[0]>.0001]
        if sum(q-p for p,q in remaining)>1:
            for p,q in remaining:
                x,y=w['a'].copy(),w['a'].copy()
                x[k],y[k]=p,q
                yield dict(wall=f'V-WALL-{i:02}',level=level,a=x,b=y)

def rounded(x):
    if isinstance(x,float):return round(x,5)
    if isinstance(x,(list,tuple)):return [rounded(v) for v in x]
    if isinstance(x,dict):return {k:rounded(v) for k,v in x.items()}
    return x

if __name__=='__main__':
    area={r['name']:r['area'] for r in rooms}
    assert 240<=area['Master bedroom']/.3048**2<=260
    assert abs(area['Bedroom 1']-area['Bedroom 3'])<.00001 and area['Bedroom 3']>16.31
    assert sum(o['name']=='PV module' for o in objects)==S['solar']['count']==10
    assert sum(o['name']=='Shower tray' for o in objects)==3
    assert len({v['name'] for v in S['views']})==len(S['views'])
    assert set(area)-{'Open terrace'}<={v['name'] for v in S['views']}
    (dest/'scene.json').write_text(json.dumps(rounded(S),separators=(',',':')))
    (dest/'offsets.json').write_text(json.dumps(rounded(list(offsets())),indent=2)+'\n')
    print(len(objects),'parts,',len(walls),'walls,',len(rooms),'rooms')
    print({n:round(m/.3048**2,1) for n,m in {**S['areas'],**area}.items()})
