"""Courtyard option for Eden Cottage. Run python3 house/vincy.py to regenerate.
Metres from the original NW corner, x east and y south. R03 stays immutable.
"""
import json
from math import sin, cos, pi, hypot, atan2
from random import Random
from v06_site import resite
from vincy_air import WEST, add_louvres
from vincy_site import boundary, screen
from design import base, S, palette, objects, rooms, walls, plants, B, J, H, D, T, W, O, V, floor

dest = base/'vincy'
original = json.loads((dest/'r03/scene.json').read_text())
exec((base/'house/furnishings.py').read_text())
rng = Random(53)
palette.update(wall='F6EEDC', ivory='F1E9DA', ceiling='FFF9F0', limestone='C9BBA7',
               shale='8A7A66', clayTile='A95B38', cashmere='C9B9A3', mirror='C4CCC6', wood='BE8353', bamboo='C7A574', bambooDark='95845A', plaster='F5EDE1',
               basalt='585651', cream='FFF5DC', ochre='C8844B', olive='65755C', brass='AD874E',
               drape='AB9076', linen='E8DAC2', walnut='754934', teak='B47647', ash='AEABA0', paving='D2C5B3')
S.update(revision='V06',width=10.10,depth=14.20,site=original['site'],solar=original['solar'],
         materials={key:'#'+value for key,value in palette.items()})
site=S['site']
ft=.3048
# Same datum and parcel as V04. The two northern returns make space for the
# living and family rooms while the south side moves 1.70 m into the garden.
court_west,court_east=3.34,9.96
court_end=14.20+160*ft**2/(court_east-court_west)
yard_north,yard_south=4.55,9.34
extensions=[[4.35,-1.25,10.10,0],[6.33,-2.15,10.10,-1.25]]
site.update(rainReserveLitres=6500,landing=[8.16,5.95,9.40,8.50],entrySteps=[[9.40,0],[9.70,-.15],[10.0,-.30]],
            utilitySteps=[[-.44,0],[-.79,-.15],[-1.14,-.30]],extensions=extensions,
            gardenStair=[3.72,4.90],entryAxis=7.52,
            courts=[[6.50,-3.84,10.10,-2.15],[court_west,14.2,court_east,court_end],[-1.14,yard_north,0,yard_south]])
plate=S['width']*S['depth']+sum((u-x)*(v-y) for x,y,u,v in extensions)
S['areas']={'ground':plate-(10.1-8.16)*2.55,'first':plate,'roofStair':5.36*2.9}
S['areas']['bays']=(3.04+2.90)*.55
S['areas']['ground']+=3.04*.55
S['areas']['first']+=2.90*.55
S['areas']['main']=S['areas']['ground']+S['areas']['first']
assert 3000 < S['areas']['main']/.3048**2 < 3300
# Reuse the surveyed outline, compound, carport, buried tank, pond, garden and PV rack.
for part in original['objects']:
    n,l=part['name'],part['level']
    if ((l==-1 and n not in ('Patio','Entry path')) or part['category'] in ('canopy','solar')
        or (l==2 and n in ('Pergola post','Planter','Garden bed','Pot',
                           'Sofa','Coffee table','Deck','Deck joint','Book','Vase','Lookout bench'))):
        objects.append(part)
boundary()
for plant in original['plants']:
    x,y,z=plant['x'],plant['y'],plant['z']
    if (z>6 or (z<0 and (y>15 or y<-3.4 or (x<-.4 and not 4.48<y<9.48)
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
            plant['y']=14.11;plant['x']=13.47;plant['h']=5.83
        if abs(y+.91)<.01 and x>4.35:continue
        if abs(y-4.48)<.01 and x>12.6:continue
        plants.append(plant)

def plant(x,y,z,h,k='tropical'):
    plants.append(dict(x=x,y=y,z=z,h=h,kind=k))

def pot(x,y,z,l,h=.48,r=.24):
    B('Pot','clay',l,'detail',x-r,y-r,z,x+r,y+r,z+h,kind='cyl')
    plant(x,y,z+h-.03,h*1.8)

def rail(l,x,y,u,v):
    z=l*3.3
    for name,mat,w,a,b in [('Edge curb','plaster',.12,0,.12),('Safety glazing','glass',.026,.12,1.29),('Handrail','metal',.05,1.29,1.33)]:
        B(name,mat,l,'rail',x-w/2,y-w/2,z+a,u+w/2,v+w/2,z+b)
    count=int(hypot(u-x,v-y)/1.45)+1
    for j in range(count+1):
        X=x+(u-x)*j/count; Y=y+(v-y)*j/count
        B('Rail post','bronze',l,'rail',X-.016,Y-.016,z+.1,X+.016,Y+.016,z+1.29)

def opening(s,w):
    return O('gap',s,w,0,2.68)

# Set the clear dimensions before building partitions. Fitted bedroom storage
# is outside each scheduled floor area. Work in feet only at this input boundary.
two=2*ft
north=5.72
sy=north+.15
ey=sy+2.50
south=ey+.15
standard=200*ft**2
ward=.2+standard/4.2
laundry=ward+two+.15
master_east=4.4+two
bed3_east=.2+two+standard/(14.0-south)
bath3_east=bed3_east+.15+6*ft
office_west=bath3_east+.15
kitchen_north=14.00-12*ft
kitchen_east=.20+14*ft
wc_x,wc_y=9.90-4*ft,14.00-6*ft
st=S['stair']=dict(x=3,y=sy,width=2.5,run=2.52,landing=1.2,treads=9,alongX=True,returnNorth=True)
site['balconies']=[[.20,-1.53,4.26,0],[6.19,14.20,8.70,15.96]]

ground_parts=[(0,0,8.16,14.20),(8.16,0,10.1,5.95),(8.16,8.50,10.1,14.2),*extensions]
for x,y,u,v in ground_parts:
    floor(0,x,y,u,v)
    B('Raised plinth','basalt',0,'slab',x,y,-.48,u,v,-.2)
for l in (1,2):
    for b in [(0,0,10.1,sy),(0,ey,10.1,14.2),(0,sy,3,ey),(6.72,sy,10.1,ey),*extensions]:
        floor(l,*b)
floor(1,.11,-1.60,4.34,0)
outside=dict(t=.2,mat='plaster')
H(0,.1,0,4.55,W(.78,3.04,.57),**outside)
H(1,.1,0,master_east+.15,T(1.08,2.81),**outside)
for l in (0,1):
    J(l,4.45,-1.05,0,**outside)
    H(l,-1.15,4.35,6.53,*([W(.42,1.06,1.66,2.46)] if not l else []),**outside)
    J(l,6.43,-1.95,-1.25,**outside)
    H(l,-2.05,6.33,10.10,T(.53,2.80) if not l else W(.52,2.82,.44),**outside)
def west_air(i):
    vent=WEST[i]
    return dict(W(vent['start']-.2,vent['end']-vent['start'],vent['sill'],vent['head']),air=True)
J(0,.1,.2,14,west_air(0),D(6.32,1,1),W(7.48,.73,1.52,2.52),W(11.92,.94,1.13),**outside)
J(1,.1,.2,14,west_air(1),west_air(2),W(5.98,1.06,1.62,2.49),**outside)
H(0,14.10,0,10.10,W(1.05,1.26,1.14),T(4.86,2.98),W(8.87,.86,1.65,2.46),**outside)
H(1,14.10,0,10.10,W(.99,2.90,.57),W(4.83,.93,1.62,2.46),T(6.86,1.57),W(8.87,.86,1.65,2.46),**outside)
# Recess both steps within the main wall line. The gate and door centres
# coincide at y=7.52. The door folds back along the living side of the hall.
J(0,10,-1.95,5.75,W(1.50,4.17,.4),**outside)
H(0,5.85,7.96,10.1,W(.64,1.11,.9),**outside)
J(0,8.06,5.95,8.5,D(.95,1.24,-1),**outside)
H(0,8.60,7.96,10.1,**outside)
J(0,10,8.7,14,W(.92,1.64,.80),**outside)
J(1,10,-1.95,14,T(1.93,3.71),T(8.37,1.45),W(11.05,2.16,1.52),**outside)

# Ground bath served directly from Bedroom 1 with its shower at the north.
J(0,4.475,.2,sy-.15,D(.12,.86,1),D(3.29,1,-1,True))
J(0,4.625+6*ft,-1.05,-1.05+8*ft+.075)
H(0,-1.05+8*ft+.075,4.55,4.70+6*ft)
H(0,laundry-.075,.2,4.40)
J(0,2.925,laundry,kitchen_north-.15)
H(0,sy-.075,3,4.4)
# Full-width glazed slider. Only the top track and side jambs are solid.
H(0,kitchen_north-.075,.2,kitchen_east,D(1.02,1.02,-1))
track=kitchen_east+.045
site['diningSlider']=[track,kitchen_north,14]
start=len(objects)
J(0,track,kitchen_north,14,T(0,12*ft),t=.09)
# Keep the jambs, track and transom. Four individual panes can now
# telescope to the north end without a masonry pocket or fixed mullions.
objects[start:]=[o for o in objects[start:] if o['name'] not in ('Glazing','Mullion')]
for i in range(4):
    start=len(objects)
    x=track-.045+.03*i
    y=kitchen_north+i*3*ft
    B('Dining glass' if i else 'Fixed glass','glass',0,'window',x-.008,y+.018,.044,x+.008,y+3*ft-.018,2.59)
    for v in (y,y+3*ft-.024):
        B('Slider stile','bronze',0,'window',x-.014,v,.04,x+.014,v+.024,2.59)
    if i==3:B('Glass pull','brass',0,'window',x-.048,y+3*ft-.105,.81,x+.049,y+3*ft-.079,1.47)
    for o in objects[start:]:o['slide']=-i*3*ft
H(0,ey+.075,3,6.72)
# Stacked toilets. Enter upstairs from the west to keep the desks clear.
J(0,wc_x-.075,wc_y-.15,14)
H(0,wc_y-.075,wc_x,9.90,D(.17,.88,-1,True))
J(1,wc_x-.075,wc_y-.15,14,D(.19,.88,-1))
H(1,wc_y-.075,wc_x,9.90)
# The former dressing room rejoins the family lounge. The master's west wall
# contains the entire wardrobe and the north slider leads straight to a balcony.
H(1,sy-.075,.2,6.72,D(1.12,1,1,True))
J(1,master_east+.075,.2,north,D(3.61,1,-1,True))
J(1,.2+8*ft+.075,sy,sy+6*ft)
H(1,sy+6*ft+.075,.2,.2+8*ft+.15)
J(1,2.925,sy,ey)
H(1,ey+.075,.20,6.72)
# The clear passage across the top of the south suite joins the stair landing.
# Enclose the study alcove on the bedroom side. The first door serves
# the suite, while a second goes from the alcove directly into the bath.
J(1,bed3_east+.075,south,9.55)
J(1,bed3_east+.075,14-8*ft-.15,14)
J(1,bath3_east+.075,9.55,14)
H(1,14-8*ft-.075,bed3_east+.15,bath3_east,D(.10,.88,1))
H(1,9.625,bed3_east,7.94,D(.07,.96,1))
H(1,sy-.075,7.79,9.90)
J(1,7.865,sy,9.55,D(.71,1.02,1))
# West turn. Ascend on the south, return on the north to shelter the reader.

for l in (0,1):
    z=3.3*l
    H(l,sy+1.25,4.2,6.72,t=.12,mat='teak')
    B('Spine infill','teak',l+1,'detail',4.2,sy+1.19,z+3.1,6.72,sy+1.31,z+3.30)
    for i in range(9):
        for ret in (0,1):
            x=4.2+.28*(i if ret else 8-i)
            y=sy+1.31*(1-ret)
            h=z+.165*(i+1+10*ret)
            B('Stair tread','teak',l,'stair',x,y,h-.165,x+.28,y+1.19,h)
            B('Nosing','oak',l,'stair',x,y,h-.025,x+.28,y+1.19,h+.002)
            Y=y+1.155*(1-ret)
            B('Stair balustrade','glass',l,'rail',x,Y,h-.04,x+.28,Y+.023,h+.975)
            B('Stair grip','walnut',l,'rail',x,Y-.012,h+.97,x+.28,Y+.036,h+1.02)
    B('Half landing','oak',l,'stair',3,sy,z+1.45,4.2,ey,z+1.65)

# Open to the living and music area on the north, closed on the dining side.
B('Stair lining','teak',0,'detail',4.55,sy,0,4.71,sy+1.19,1.94)
B('Nook back','wood',0,'detail',4.7,sy+.92,.02,6.70,sy+1,1.85)
B('Nook end','wood',0,'detail',6.61,sy,0,6.71,sy+1,2.74)
F('Reading bench','walnut',0,4.72,sy,1.89,.91,.32)
F('Reading bench','linen',0,4.72,sy-.02,1.89,.90,.138,.32)
F('Reading bench','fabric',0,4.72,sy+.71,1.89,.20,.44,.455)
for i,m in enumerate(['sage','linen','ochre']):
    roundel('Cushion',m,0,5.04+i*.54,sy+.55,.49,.21,.41,.465,'ball')
F('Cove','glow',0,4.8,sy,1.72,.025,.03,.21)
F('Picture','olive',0,5.19,sy+.874,.99,.046,.6,1.03)
F('Print','sand',0,5.29,sy+.864,.43,.01,.4,1.13)

# Roof access clear of the original solar rack, which moves north only if needed.
H(2,sy-.10,2.8,8.16,W(1.14,1.05,1,2.4),t=.2,ht=2.7)
H(2,ey+.10,2.8,8.16,W(1.18,1.98,1,2.4),t=.2,ht=2.7)
J(2,2.9,sy,ey,t=.2,ht=2.7)
J(2,8.06,sy,ey,D(1.25,1.06,1,True),t=.2,ht=2.7)
B('Stair pavilion roof','plaster',3,'roof',2.58,sy-.38,9.30,8.36,ey+.4,9.51)
rail(2,6.72,ey-1.21,6.72,ey)
for edge in [(.1,.1,4.45,.1),(4.45,-1.15,4.45,.1),(4.45,-1.15,6.43,-1.15),
             (6.43,-2.05,6.43,-1.15),(6.43,-2.05,10,-2.05),
             (.1,14.1,10,14.1),(.1,.1,.1,14.1),(10,-2.05,10,14.1)]:rail(2,*edge)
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
# Stepped north elevation. Extend the shade over the recessed arrival.
for l,z in [(2,6.70),(1,3.09)]:
    for a,b in [(-2.78,5.85),(8.60,14.85)]:eave(l,10.08,a,10.75,b,z)
eave(2,10.08,5.85,10.28,8.60,6.70)
for x,y,X,Y in [(-.48,-1.04,4.35,.01),(-.48,14.19,10.08,14.85),
                (4.35,-1.85,6.33,-1.24),(6.33,-2.78,10.08,-2.14),
                (.08,-1.80,4.35,-1.04)]:eave(2,x,y,X,Y,6.70)
for a,b in [(.01,6.25),(7.76,14.19)]:eave(2,-.48,a,.01,b,6.70)
eave(1,6.33,-2.78,10.1,-2.14,3.27)
eave(1,.11,-1.60,4.34,.01,3.06)
rail(1,.20,-1.53,4.26,-1.53)
rail(1,.20,-1.53,.20,0)
rail(1,4.26,-1.53,4.26,0)
pot(.56,-1.16,3.30,1,.40)
pot(3.87,-.88,3.30,1,.36)
rail(1,6.19,15.96,8.70,15.96)
rail(1,6.19,14.20,6.19,15.96)
rail(1,8.70,14.20,8.70,15.96)
pot(6.54,15.61,3.30,1,.39)
pot(8.35,15.61,3.30,1,.32)
for x,y,u,v in site['balconies']:
    trim('Balcony finish','paving',1,x+.05,y+.02,3.30,u-.05,v-.02,3.319)
eave(1,8.00,5.74,10.28,8.72,3.09)
eave(1,0,14.18,3.6,14.80,3.25)
for y,Y in [(-.16,3.83),(6.30,8.01)]:
    rail(1,10.17,y,10.17,Y)
    for v in [y-.13,Y]:
        trim('Window reveal','teak',1,10.1,v,3.30,10.235,v+.13,6.08)
    trim('Head trim','wood',1,10.1,y,5.99,10.235,Y,6.08)
for i in range(34):
    y=8.26+.169*i
    trim('Teak brise soleil','wood' if i%4 else 'teak',1,10.105,y,3.31,10.228,y+.038,6.12,-12)
# Fixed lower glazing in front of the low-sill upper windows.
for wall in walls:
    if wall['level']!=1:continue
    x,y=wall['a']
    for slot in wall['openings']:
        if slot['kind']!='window' or slot['sill']>=1.10 or slot['sill']==.57:continue
        a=slot['start']
        if wall['a'][1]==wall['b'][1]:
            trim('Fixed pane rail','metal',1,x+a,y-.038,4.39,x+a+slot['w'],y+.038,4.426)
        else:
            trim('Fixed pane rail','metal',1,x-.038,y+a,4.39,x+.038,y+a+slot['w'],4.426)
# Deep stone sides to the garden and a timber screen on the north.
for a,b in [(-2.10,-.47),(3.74,5.82),(8.53,9.61),(11.28,14.19)]:
    trim('Stone facing','basalt',0,10.09,a,-.05,10.19,b,2.9)
for h,t in [(-.05,.80),(2.65,2.90)]:
    trim('Stone facing','basalt',0,10.09,9.61,h,10.19,11.28,t)
for i in range(10):
    x=4.56+i*.17
    for l in (0,1):trim('North screen','teak',l,x,-1.58,3.3*l,x+.063,-1.34,3.3*l+3.08,-16)
for l in (0,1):
    for a,b,y in [(.09,.48,0),(4.12,4.34,0),(6.36,6.69,-2.15),(9.79,10.06,-2.15)]:
        trim('Frame','plaster',l,a,y-.28,l*3.3,b,y+.01,l*3.3+3.08)
for x in (6.77,9.73):
    trim('North lantern','brass',0,x-.045,-2.25,.92,x+.045,-2.16,1.79)
    trim('North lamp','glow',0,x-.023,-2.26,1.02,x+.023,-2.25,1.68)
for x,y,L in [(8.10,2.40,0),(7.75,2.70,1),(2.45,2.11,0),(2.45,2.11,1),(2.51,10.58,1),(8.05,11.55,1)]:
    roundel('Fan spindle','bronze',L,x,y,.05,.05,.27,2.825)
    roundel('Motor','walnut',L,x,y,.218,.218,.11,2.731)
    for a in range(0,360,120):
        t=pi*a/180
        F('Fan blade','teak',L,x+.37*cos(t)-.29,y+.37*sin(t)-.06,.58,.12,.019,2.78,a=a)
# Timber porch, bench, level stone path, planted rain beds.
exec((base/'house/v06_garden.py').read_text())

def south_court(court_west,court_east,court_end):
    start,green=len(objects),len(plants)
    # A 160 sq ft outdoor room between dining and the carport, open at the west end.
    trim('Court slab','gravel',0,court_west,12.50,-.46,court_east,court_end,-.055)
    trim('Court canopy','plaster',1,3.95,12.48,3.04,10.79,court_end+.125,3.30)
    trim('Canopy soffit','wood',1,4.02,12.49,2.986,10.72,court_end+.068,3.04)
    for i in range(13):
        y=12.58+i*.17
        trim('Soffit joint','walnut',1,4.04,y,2.98,10.71,y+.011,2.986)
    for x in (5.68,10.56):
        trim('Courtyard post','bronze',0,x-.051,court_end-.14,-.026,x+.051,court_end,3.04)
    for x in (5.2,6.5,7.8,9.1,10.1):roundel('Canopy light','glow',1,x,14.01,.08,.08,.014,-.33)
    for i in range(9):
        for j in range(3):
            x=court_west+.023+.731*i
            y=12.525+j*.735
            trim('Garden stone','paving' if (i+j)%4 else 'ivory',0,x,y,-.056,x+.712,y+.706,-.021)
    # Masonry upstand, terracotta jali and a ventilating head screen.
    trim('Court plinth','limestone',0,5.62,court_end-.16,-.46,court_east,court_end,.66)
    screen(5.69,court_end-.085,0,4.88,.66,2.18,'Court jali','clayTile',0)
    for j in range(17):
        x=5.67+j*.305
        trim('Vent fin','bronze',0,x,court_end-.118,2.16,x+.025,court_end-.052,2.99)
    trim('Screen rail','metal',0,5.635,court_end-.145,2.175,10.62,court_end-.021,2.235)
    trim('Herb trough','limestone',0,5.79,court_end-.53,-.027,10.39,court_end-.18,.23)
    for i in range(18):plant(5.93+i*.257,court_end-.346,.22,rng.uniform(.36,.74))
    for i in range(3):
        y=court_end+i*.36
        trim('Garden tread','ash',0,3.92,y,-.455,5.10,y+.36,-.045-i*.143)
    for o in objects[start:]:
        o['center'][0]-=.20 if o['name']=='Garden tread' else .70
        o['center'][1]+=1.70
    for p in plants[green:]:
        p['x']-=.70
        p['y']+=1.70
south_court(court_west+.70,court_east+.70,court_end-1.70)
for i in range(11):plant(.2+.265*i,13.25,-.445,rng.uniform(.35,.86))

# Live bamboo follows the diagonal southern boundary. Keep pond and run clear.
p,q=site['compoundAxis'][2:4]
for i in range(16):
    t=.075+i*.0565
    x=p[0]*(1-t)+q[0]*t-.26
    y=p[1]*(1-t)+q[1]*t-.42
    if x<5.8 and y<31.15:continue
    for c in range(4):
        u=x+rng.uniform(-.20,.20);v=y+rng.uniform(-.16,.16)
        h=rng.uniform(2.55,4.22)
        B('Bamboo culm','olive',-1,'site',u-.025,v-.025,-.45,u+.025,v+.025,h,kind='cyl')
        for z in (.22,.79,1.36,1.93,2.50):
            B('Culm joint','bambooDark',-1,'site',u-.03,v-.03,z,u+.03,v+.03,z+.024,kind='cyl')
        for z in (h-.36,h-1.18,h-2.06):plant(u,v,z,.89,'bamboo')

# Open west yard. Keep only unroofed on-grade steps. Locate the pull-down
# clothes rack in the utility, above the folding counter, clear of the door.
for a,b,z in [(-.44,0,0),(-.79,-.44,-.15),(-1.14,-.79,-.30)]:
    trim('Utility tread','paving',0,a,6.33,-.45,b,7.68,z)
for x in (.40,1.90):
    trim('Rack arm','bronze',0,x,5.90,2.49,x+.04,6.36,2.54)
    for y in (5.93,6.30):trim('Rack drop','metal',0,x,y,2.51,x+.015,y+.015,3.10)
for i in range(5):
    y=5.94+.091*i
    trim('Clothes line','ash',0,.40,y,2.53,1.94,y+.014,2.545)

# Furniture, fixtures and fitted storage.
def bedroom(l,x,y):
    bed(l,x,y)
    F('Bed art','walnut',l,x-.033,y+.14,.035,1.5,.88,1.30)
    F('Bed art','linen',l,x+.002,y+.176,.012,1.43,.80,1.34)
    for j in range(7):
        F('Print','olive' if j%2 else 'ochre',l,x+.014,y+.25+.19*j,.012,.135,.15+.47*sin(pi*j/6),1.40)
    F('Nightstand','teak',l,x+.10,y+1.98,.44,.42,.46)
    roundel('Lamp','glow',l,x+.31,y+2.18,.18,.18,.31,.46)
# Continuous carcasses from finished floor to slab. The sliding fronts
# and overhead cupboards stay within the two-foot depth.
def built_in(l,x,y,length,west=False):
    def panel(name,mat,u,d,w,depth,z,h):
        if west:F(name,mat,l,x+two-d-depth,y+u,depth,w,h,z)
        else:F(name,mat,l,x+u,y+d,w,depth,h,z)
    if west:
        duct,=[w for w in WEST if w['level']==l and y<w['start']<w['end']<y+length]
        left,right=duct['start']-y,duct['end']-y
        low,high=duct['sill'],duct['head']
        panel('Wardrobe','walnut',0,0,length,two,0,low)
        for start,end,z in ((0,left,low),(left,right,high),(right,length,low)):
            panel('Loft carcass','walnut',start,0,end-start,two,z,3.1-z)
    else:
        panel('Wardrobe','walnut',0,0,length,two,0,3.1)
    count=round(length/.72)
    span=length/count
    for j in range(count):
        a=j*span
        loft=high if west and left<a+span/2<right else 2.36
        for z,h in ((0,2.35),(loft,3.1-loft)):
            panel('Joinery','oak' if j%2 else 'teak',a+.004,-.009,span-.008,.01,z,h)
        u=a+(span-.056 if j%2==0 else .036)
        panel('Recessed pull','walnut',u,-.014,.024,.006,.74,1.03)
        panel('Inlay','brass',u,-.016,.008,.004,.79,.93)
    # A flush mirrored sliding panel with a slim warm brass surround.
    a=(count//2-1)*span+.032
    panel('Mirror frame','brass',a,-.023,span*2-.064,.011,.055,2.23)
    panel('Wardrobe mirror','mirror',a+.022,-.028,span*2-.108,.006,.077,2.186)
    panel('Mirror divider','brass',a+span-.036,-.031,.009,.005,.066,2.205)

# Shared dimensions and furniture primitives are defined above.
exec((base/'house/vincy_fitout.py').read_text())
bedroom(0,.25,1.92)
built_in(0,.2,ward,4.20)
bay(0,.78,3.04)
built_in(1,.2,.2,north-.2,True)
bed(1,master_east-2.13,1.43,True)
F('Bed art','teak',1,master_east-.03,1.60,.03,1.46,.83,1.38)
for j in range(3):
    F('Print',['sage','cream','olive'][j],1,master_east-.04,1.64+.47*j,.012,.42,.73,1.425)
F('Nightstand','teak',1,master_east-.55,3.41,.44,.38,.46)
roundel('Lamp','glow',1,master_east-.33,3.57,.18,.18,.31,.46)
built_in(1,.2,south,14-south,True)
start=len(objects)
bedroom(1,.04,0)
for o in objects[start:]:
    c,d=o['center'],o['size']
    c[0],c[1]=3.50-c[1],south+c[0]
    d[0],d[1]=d[1],d[0]
bay(1,.99,2.90)

# Rotate standard fixtures to the east wall, keeping the usable aisle
# continuous between the bedroom threshold and shower.
def east_fixture(l,east,cy,fixture):
    start=len(objects)
    if fixture==toilet:toilet(l,0,0)
    else:basin(l,-.31,-.46)
    for o in objects[start:]:
        c,d=o['center'],o['size']
        c[0],c[1]=east+c[1],cy+c[0]
        d[0],d[1]=d[1],d[0]
def relocate(start,dx,dy):
    for o in objects[start:]:
        o['center'][0]+=dx
        o['center'][1]+=dy

def mirror_bath(start):
    # Reverse the wet end, leaving the access door at the dry end.
    for o in objects[start:]:
        o['center'][1]=.2+(-1.05+8*ft)-o['center'][1]

for l,x,y in [(0,4.55,.2),(1,bed3_east+.15,14-8*ft)]:
    start=len(objects)
    u,v=x+6*ft,y+8*ft
    F('Shower tray','tile',l,x+.01,v-.825,6*ft-.02,.815,.031)
    F('Shower screen','glass',l,x+.84,v-.824,6*ft-.85,.02,2.08,.031)
    F('Shower rail','metal',l,x+.84,v-.837,6*ft-.85,.04,.034,2.105)
    F('Shower','metal',l,u-.064,v-.437,.03,.03,1.48,.7)
    roundel('Shower','metal',l,u-.24,v-.42,.24,.24,.04,2.18)
    east_fixture(l,u-.012,y+.37,basin)
    east_fixture(l,u-.012,y+1.12,toilet)
    if not l:mirror_bath(start)
shower(1,.215,sy+.01,6*ft-.02)
toilet(1,1.48,sy+6*ft-.018)
basin(1,1.955,sy+6*ft-.46)
for l in (0,1):
    toilet(l,wc_x+2*ft,13.98)
    start=len(objects)
    F('Washbasin','oak',l,11.30,10.69,.29,.44,.57,.22)
    F('Washbasin','marble',l,11.276,10.67,.32,.48,.046,.79)
    roundel('Washbasin','pearl',l,11.432,10.91,.241,.363,.088,.836)
    F('Washbasin','bronze',l,11.554,10.88,.023,.031,.19,.839)
    F('Mirror','mirror',l,11.565,10.65,.026,.505,.85,1.10)
    relocate(start,-1.70,1.70)
    F('Towel bar','bronze',l,wc_x+.01,13.19,.05,.42,.042,1.12)
# Ventilated locker, bench with a shoe drawer, key shelf and umbrella pot.
trim('Foyer inlay','paving',0,6.72,5.95,.003,7.96,9.49,.012)
trim('Foyer inlay','paving',0,7.96,8.70,.003,9.90,9.49,.012)
start=len(objects)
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
relocate(start,-.56,2.75)
roundel('Umbrella stand','bronze',0,9.60,9.38,.26,.26,.54)
for x in [9.56,9.65]:roundel('Umbrella','olive',0,x,9.37,.06,.09,.71,.07)
living_and_music()
# 14 by 12 ft clear. Two 24-inch worktops flank a 54-inch clear aisle.
# The short return leaves a separate path to the utility and appliance bank.
start=len(objects)
work_north=12.30-8.5*ft
work_south=12.30-two
for x,y,w,d in [(.2,work_north,1.94,two),(.2,work_north+two,two,4.5*ft),
                 (.2,work_south,3.59,two)]:
    F('Kitchen counter','teak',0,x,y,w,d,.86)
    F('Kitchen counter','marble',0,x,y,w,d,.058,.86)
for i in range(5):
    x=.82+i*.6
    F('Shutter','oak',0,x,work_south-.003,.584,.018,.735,.085)
    F('Pull bar','bronze',0,x+.15,work_south-.007,.28,.012,.02,.79)
for i in range(3):
    F('Shutter','oak',0,.797,10.33+i*.448,.014,.436,.735,.085)
F('Shutter','oak',0,1.47,work_north+two-.016,.653,.016,.739,.085)
F('Pull bar','bronze',0,1.66,work_north+two-.012,.26,.012,.019,.79)
F('Dishwasher','metal',0,.84,work_north+two-.044,.60,.044,.792,.055)
F('Dishwasher','ash',0,.86,work_north+two-.048,.56,.052,.596,.079)
F('Sink','metal',0,.258,10.50,.49,.88,.025,.919)
F('Sink bowl','ash',0,.297,10.54,.41,.8,.013,.943)
F('Mixer','bronze',0,.27,10.89,.044,.04,.34,.926)
F('Mixer','bronze',0,.27,10.89,.234,.04,.045,1.24)
F('Hob','night',0,2.60,11.72,.82,.5,.026,.921)
for x in (2.78,3.22):
    for y in (11.84,12.09):roundel('Burner','stone',0,x,y,.18,.18,.02,.947)
F('Hood','metal',0,2.54,11.7,.94,.59,.11,1.77)
F('Hood','metal',0,2.81,11.93,.40,.36,1.23,1.88)
F('Fridge','metal',0,3.66,8.66,.78,.69,2.12)
for i in range(2):
    F('Fridge','ash',0,3.67+i*.384,9.35,.375,.04,1.45,.625)
    F('Pull bar','metal',0,4.0+i*.09,9.39,.026,.038,.77,.91)
F('Fridge','ash',0,3.67,9.35,.759,.04,.57,.023)
F('Bridge cupboard','oak',0,3.66,8.66,.78,.69,.43,2.15)
F('Oven tower','teak',0,3.79,11.69,.65,.61,2.58)
for name,z in [('Oven',.58),('OTG',1.25)]:
    F(name,'night',0,3.81,11.64,.61,.055,.583,z)
    F('Oven glass','screen',0,3.86,11.63,.51,.016,.364,z+.057)
    F('Pull bar','ash',0,3.854,11.59,.52,.055,.034,z+.474)
F('Pantry cabinet','walnut',0,2.99,8.66,.66,.64,2.58)
for i in range(2):
    for z,h in [(.02,1.97),(2,.56)]:
        F('Pantry front','oak',0,3+.324*i,9.30,.315,.036,h,z)
    F('Pull bar','bronze',0,3.272+.074*i,9.336,.022,.034,.83,.82)
for j in range(2):
    F('Spice shelf','teak',0,.64,8.68,.514,.295,.04,1.52+j*.43)
    for i in range(3):
        x=.729+i*.165
        roundel('Spice jar',['cream','olive','ochre'][i],0,x,8.83,.14,.14,.164,1.56+j*.43)
        roundel('Jar lid','oak',0,x,8.83,.143,.14,.03,1.724+j*.43)
for i in range(3):
    roundel('Canister','ivory',0,1.21+.18*i,12.12,.137,.134,.15+.048*i,.923)
    roundel('Canister lid','teak',0,1.21+.18*i,12.12,.139,.137,.029,1.073+.048*i)
F('Chopping board','oak',0,1.89,11.78,.49,.33,.042,.924)
F('Task light','glow',0,2.78,11.803,.62,.05,.013,1.75)
pot(.49,9.95,.93,0,.16,.116)
for x in (1.4,2.7,3.8):roundel('Downlight','glow',0,x,10.78,.094,.094,.017,3.08)

relocate(start,0,1.70)
work_north+=1.70
work_south+=1.70
for p in plants:
    if abs(p['x']-.49)<.001 and abs(p['y']-9.95)<.001:p['y']+=1.70
# Side-by-side deep front loaders below a shared folding surface.
for i,name in enumerate(['Washer','Dryer']):
    x=.29+i*.86
    F(name,'pearl',0,x,5.42,.82,.87,1.03)
    for w,m,y in [(.606,'metal',6.295),(.514,'night',6.321),(.426,'screen',6.35)]:
        roundel(name+' face',m,0,x+.41,y,w,.048,w,.47-w/2,'ball')
    F('Controls','night',0,x+.423,6.29,.35,.018,.126,.861)
    F('Controls','ash',0,x+.047,6.29,.27,.019,.11,.87)
F('Folding counter','oak',0,.24,5.40,1.78,.97,.071,1.058)
for i in range(3):
    F('Linen store','teak',0,.25+.59*i,5.4,.58,.36,.91,1.76)
    F('Pull bar','brass',0,.75+.59*i,5.76,.027,.036,.18,1.86)
F('Utility counter','teak',0,2.18,6.41,.66,1.04,.88)
F('Laundry sink','metal',0,2.22,6.46,.59,.92,.08,.88)
F('Laundry basin','ash',0,2.27,6.51,.49,.82,.015,.96)
F('Mixer','bronze',0,2.77,6.9,.042,.035,.42,.953)
F('Mixer','bronze',0,2.52,6.9,.29,.035,.043,1.33)
unit('Cleaning press',0,2.27,7.48,.56,.99,2.53)
# Six places and a generous garden-facing sliding opening.
start=len(objects)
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
# Turn the six-place setting parallel to the kitchen partition.
for o in objects[start:]:
    c,d=o['center'],o['size']
    c[0],c[1]=6.29-(c[1]-10.73),11.54+(c[0]-6.71)
    d[0],d[1]=d[1],d[0]
# South east office. The northern end doubles as a media room.
workstations()
storage()
bath_finishes()
door_hardware()

def R(level,name,x,y,u,v,lx=None,ly=None,area=None):
    rooms.append(dict(level=level,name=name,rect=[x,y,u,v],
                      label=[lx or (x+u)/2,ly or (y+v)/2],area=area or (u-x)*(v-y)))

# Usable bedroom dimensions stop at the fitted wardrobe faces.
R(0,'Bedroom 1',.2,.2,4.4,ward)
def zone(l,name,outline,label):
    # A room area is the shoelace area of its non-overlapping plan outline.
    x,y=zip(*outline)
    area=abs(sum(a*d-b*c for (a,b),(c,d) in zip(outline,outline[1:]+outline[:1])))/2
    R(l,name,min(x),min(y),max(x),max(y),*label,area)
    rooms[-1]['outline']=outline

R(0,'Bath 1',4.55,-1.05,4.55+6*ft,-1.05+8*ft)
music_y=-1.05+8*ft+.15
music_end=music_y+(north-(.35+8*ft))
zone(0,'Living',[(6.53,-1.95),(9.90,-1.95),(9.90,5.75),(6.745,5.75),
                (6.745,5.72),(4.55,5.72),(4.55,music_end),(6.745,music_end),
                (6.745,music_y),(6.53,music_y)],(8.36,1.95))
R(0,'Music nook',4.55,music_y,6.745,music_end)
zone(0,'Foyer',[(6.72,5.95),(7.96,5.95),(7.96,8.7),(9.9,8.7),(9.9,9.49),(6.72,9.49)],(7.32,7.52))
zone(0,'Dining',[(kitchen_east+.09,south),(6.72,south),(6.72,9.49),(9.9,9.49),(9.9,wc_y-.15),
                 (8.09,wc_y-.15),(8.09,14),(kitchen_east+.09,14)],(6.39,11.60))
R(0,'Kitchen',.2,kitchen_north,kitchen_east,14)
R(0,'Utility',.2,laundry,2.85,kitchen_north-.15)
R(0,'Common WC',wc_x,wc_y,9.90,14)
for name,extent in zip(['North courtyard','South courtyard','Drying yard'],site['courts']):R(0,name,*extent)
R(0,'Porch',*site['landing'])
R(1,'Master bedroom',.2+two,.2,master_east,north)
R(1,'Master bath',.2,sy,.2+8*ft,sy+6*ft)
zone(1,'Family lounge',[(4.55,-1.05),(6.53,-1.05),(6.53,-1.95),(9.9,-1.95),(9.9,north),
                        (master_east+.15,north),(master_east+.15,0),(4.55,0)],(7.84,2.15))
for name,extent in zip(['Master balcony','Office balcony'],site['balconies']):R(1,name,*extent)
R(1,'Bedroom 3',.2+two,south,bed3_east,14)
R(1,'Bath 3',bed3_east+.15,14-8*ft,bath3_east,14)
zone(1,'Office / theatre',[(7.94,sy),(9.90,sy),(9.90,wc_y-.15),(wc_x-.15,wc_y-.15),
                           (wc_x-.15,14),(office_west,14),(office_west,9.70),(7.94,9.70)],(8.15,10.84))
R(1,'Office WC',wc_x,wc_y,9.9,14)
R(2,'Stair pavilion',3,sy,7.96,ey)
R(2,'Sky lounge',.37,.82,4.15,5.56)
R(2,'Open terrace',.30,8.78,9.80,13.90)
R(2,'Roof garden',6.63,-1.80,9.72,5.40)
# Record which side is primary when a named space has moved between designs.
S['correspondence']={'Master bedroom':'Bedroom 2','Master bath':'Bath 2','Bath 3':'Bath 4',
    'Office WC':'Bath 3','Common WC':'Common bath','South courtyard':'Garden seat',
    'North courtyard':'Window nook','East balcony':'Front balcony','Porch':'Front door','Reading nook':'Window nook',
    'Kitchen appliances':'Kitchen','Pantry':'Kitchen','Drying yard':'Utility',
    'Cinema':'Office / theatre','Master balcony':'Front balcony','Office balcony':'Office / theatre',
    'Fitted wardrobe':'Bedroom 1','North window seat':'Bedroom 1','South window seat':'Bedroom 3',
    'Dining slider':'Dining','Bamboo garden':'Pond','Master storage':'Bedroom 2'}
for v in original['views']:
    if v['name']=='East gate':v['eye'][1]=7.52;v['target']=[8.06,7.52,1.44]
    if v['name'] in ('East gate','Covered parking','Tank access','Pond'):S['views'].append(v)
V(0,'Front door',13.17,7.52,8.11,7.52,1.16,1.22)
V(0,'Porch',9.11,7.94,8.39,6.16,1.47,1.03)
V(0,'Foyer',7.15,5.11,7.40,9.03,1.55,1.14)
V(0,'Living',7.18,5.1,8.38,0.16,1.54,1.11)
V(0,'North courtyard',7.07,-2.67,10,-2.83,1.48,1.19)
V(0,'Music nook',5.96,4.78,5.59,1.59,1.49,1.46)
V(0,'Bedroom 1',3.42,1.46,.18,3.57,1.57,1.55)
V(0,'Fitted wardrobe',2.7,.88,2.55,4.74,1.52,1.30)
V(0,'North window seat',2.94,2.61,2.16,.17,1.43,.93)
V(0,'Bath 1',4.31,0.64,5.98,-0.34,1.46,1.06)
V(0,'Dining',7.68,9.85,5.86,12.92,1.52,1.11)
V(0,'Reading nook',6.48,4.12,5.59,6.43,1.48,.83)
V(0,'Common WC',9.3,11.39,9.31,13.69,1.52,0.92)
V(0,'Kitchen',4.02,12.43,1.21,12.72,1.57,1.11)
V(0,'Kitchen appliances',2.39,10.88,3.45,13.56,1.57,1.16)
V(0,'Pantry',2.23,12.91,3.76,10.85,1.53,1.23)
V(0,'Dining slider',5.59,9.74,4.51,12.78,1.54,1.04)
V(0,'Utility',1.79,8.09,1.15,6.01,1.54,1.02)
V(0,'Drying yard',-.79,4.94,-.30,7.05,1.08,.93)
V(0,'South courtyard',4.22,14.73,8.81,15.72,1.47,1.08)
V(0,'Bamboo garden',11.70,24.88,10.84,28.42,1.13,1.53)
V(0,'Chicken run',3.26,24.57,3.38,27.56,1.13,-.15)
V(0,'Pond court',6.22,22,5.93,27.8,1.13,-.28)
V(1,'Family lounge',5.97,4.58,8.35,1.07,1.56,1.14)
V(1,'East window',9.55,-0.76,10.8,1.53,1.56,1.02)
V(1,'Master bedroom',1.41,5.11,3.86,2.00,1.58,1.03)
V(1,'Master storage',3.86,4.17,.82,4.18,1.58,2.02)
V(1,'Master balcony',.88,-.59,4.01,-1.24,1.56,1.04)
V(1,'Master bath',1.77,5.51,1.67,7.41,1.49,.88)
V(1,'Bedroom 3',3.75,13.12,0.82,10.46,1.59,1.95)
V(1,'South window seat',1.4,11.23,2.36,14.3,1.52,0.91)
V(1,'Bath 3',4.72,11.25,5.92,13.19,1.55,1.06)
V(1,'Office / theatre',7.41,13.49,8.47,10.19,1.56,1.15)
V(1,'Cinema',8.57,11.57,6.91,11.47,1.48,1.48)
V(1,'Office WC',7.92,12.75,9.58,13.03,1.49,0.91)
V(1,'Office balcony',7.14,14.87,8.38,18.49,1.54,0.57)
V(1,'Orchard view',2.43,13.26,3.12,22.49,1.55,-0.22)
V(2,'Terrace',3.54,12.73,8.74,8.23,1.56,1.1)
V(2,'Stair pavilion',7.50,7.94,4.23,6.23,1.54,-.2)
V(2,'Sky lounge',3.53,5.01,1.67,2.09,1.58,1.05)
V(2,'Roof garden',6.26,3.33,8.69,0.56,1.54,1.06)

S['correspondence'].update({
    'Office cabinets':'Office / theatre','Security door':'Utility','Parcel delivery':'East gate','Vehicle gate':'Covered parking','Courtyard screen':'Garden seat',
    'Crockery storage':'Dining','Utility doors':'Utility','Kitchen storage':'Kitchen',
    'Living console':'Living','Porch balcony':'Office / theatre','Home library':'Family lounge',
    'Ground study':'Bedroom 1','Main study':'Bedroom 2','South study':'Bedroom 3',
    'Work bays':'Office / theatre','Projector wall':'Family lounge','Private doors':'Bedroom 1'})
V(1,'Office cabinets',8.29,10.12,6.52,11.82,1.51,1.26)
V(0,'Security door',1.96,7.63,.17,6.95,1.53,1.23)
V(0,'Parcel delivery',16.77,6.94,14.71,6.64,1.07,.72)
V(0,'Vehicle gate',18.11,18.23,14.51,18.23,1.15,.69)
V(0,'Courtyard screen',6.74,14.58,6.75,16.19,1.54,1.18)
V(0,'Living console',8.26,.79,6.71,-0.11,1.46,1.19)
V(0,'Crockery storage',7.69,10.19,8.13,13.36,1.52,1.24)
V(0,'Utility doors',2.74,11.53,1.51,10.26,1.52,1.22)
V(0,'Kitchen storage',2.4,12.55,0.56,10.72,1.53,1.68)
V(0,'Private doors',2.52,1.01,4.44,.84,1.53,1.21)
V(0,'Ground study',2.62,3.35,4.36,2.16,1.42,1.12)
V(1,'Main study',2.21,3.63,3.13,5.61,1.46,1.10)
V(1,'South study',3.21,11.29,5.98,10.31,1.47,1.06)
V(1,'Office window',8.28,7.82,11.26,6.45,1.51,1.25)
V(1,'Home library',6.21,3.86,5.92,5.50,1.52,1.32)
V(1,'Projector wall',8.35,2.56,5.19,1.99,1.49,1.43)
V(1,'Work bays',7.47,12.73,9.84,9.96,1.44,1.12)

V(0,'Front garden',11.96,11.89,10.12,6.41,1.22,1.38)
S['correspondence']['Front garden']='Front door'
resite(S)
add_louvres(S,B)
# Blackout treatments clear the sealed, independently closable west vents.
# Fit short blinds at sinks and above seats so fabric clears work surfaces.
S['correspondence'].update({'East window':'East balcony','Office window':'Porch balcony'})
S['curtains']=[]
for wall in walls:
    l=wall['level']
    x,y=wall['a']
    horizontal=y==wall['b'][1]
    for op in wall['openings']:
        if op['kind'] not in ('slider','window') or op.get('air'):continue
        mid=op['start']+op['w']/2
        u=x+mid if horizontal else x
        v=y if horizontal else y+mid
        if any(r['level']==l and r['name'] in ('Bath 1','Bath 3','Master bath','Common WC','Office WC')
               and r['rect'][0]-.12<=u<=r['rect'][2]+.12 and r['rect'][1]-.12<=v<=r['rect'][3]+.12
               for r in rooms):continue
        short=op['sill']>=1 or (op['sill']==.57) or l==2
        # Protect the curtain pocket from the door tracks and cooker.
        shift=.142 if short else .196
        if op['sill']==.57:shift=-.55
        if horizontal:v+=shift if y<1 or (l==2 and y<sy) else -shift
        else:u+=shift if x<5 else -shift
        bottom=op['sill']-.018 if short else .035
        top=min(wall['height']-.09,op['sill']+op['h']+.20)
        S['curtains'].append(dict(level=l,x=u,y=v,horizontal=horizontal,
            width=op['w']+.044,bottom=bottom,top=top,blind=short))
        if horizontal:B('Blackout track','bronze',l,'detail',u-op['w']/2-.024,v-.027,3.3*l+top,u+op['w']/2+.024,v+.027,3.3*l+top+.031)
        else:B('Blackout track','bronze',l,'detail',u-.027,v-op['w']/2-.024,3.3*l+top,u+.027,v+op['w']/2+.024,3.3*l+top+.031)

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
    for name,sqft in [('Bedroom 1',200),('Bedroom 3',200),('Kitchen',168),('Bath 1',48),
                      ('Master bath',48),('Bath 3',48),('Office WC',24),('Common WC',24)]:
        assert abs(area[name]/ft**2-sqft)<.001, name
    assert abs((work_south-work_north-two)/ft-4.5)<.001
    assert sum(o['name']=='PV module' for o in objects)==S['solar']['count']==10
    assert sum(o['name']=='Shower tray' for o in objects)==3
    assert len({v['name'] for v in S['views']})==len(S['views'])
    assert set(area)-{'Open terrace'}<={v['name'] for v in S['views']}
    (dest/'scene.json').write_text(json.dumps(rounded(S),separators=(',',':')))
    (dest/'offsets.json').write_text(json.dumps(rounded(list(offsets())),indent=2)+'\n')
    print(len(objects),'parts,',len(walls),'walls,',len(rooms),'rooms')
    print({n:round(m/.3048**2,1) for n,m in {**S['areas'],**area}.items()})
