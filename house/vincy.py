"""Courtyard option for Eden Cottage. Run python3 house/vincy.py to regenerate.
Metres from the original NW corner, x east and y south. R03 stays immutable.
"""
import json
from math import sin, cos, pi, hypot, atan2
from random import Random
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
S.update(revision='V05',depth=12.50,site=original['site'],solar=original['solar'],
         materials={key:'#'+value for key,value in palette.items()})
site=S['site']
ft=.3048
court_west,court_east=4.04,10.66
court_end=12.5+160*ft**2/(court_east-court_west)
yard_north,yard_south=4.55,9.34
site.update(rainReserveLitres=6500,landing=[10.55,5.95,11.93,8.50],entrySteps=[[11.93,0],[12.28,-.15],[12.63,-.30]],
            utilitySteps=[[-.44,0],[-.79,-.15],[-1.14,-.30]],
            courts=[[6.5,-3.16,11.89,0],[court_west,12.5,court_east,court_end],[-1.14,yard_north,0,yard_south]])
# Enclosed floor plates, measured to outer faces. Include stair and utility once per floor.
# The entry is recessed 1.25 m. The balconies, two courts, external drying strip,
# detached canopy and stair head at roof level are separate from the two-storey total.
S['areas']={'ground':11.8*12.5-1.25*2.55,'first':11.8*12.5,'roofStair':5.36*2.9}
# Include the two projecting bay boxes in a conservative gross estimate.
S['areas']['bays']=(3.04+2.90)*.55
S['areas']['ground']+=3.04*.55
S['areas']['first']+=2.90*.55
S['areas']['main']=S['areas']['ground']+S['areas']['first']
assert 3000 < S['areas']['main']/.3048**2 < 3200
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
bed3_east=.2+two+standard/(12.3-south)
kitchen_north=12.30-12*ft
kitchen_east=.20+14*ft
wc_x,wc_y=11.60-4*ft,12.30-6*ft
st=S['stair']=dict(x=3,y=sy,width=2.5,run=2.52,landing=1.2,treads=9,alongX=True,returnNorth=True)
site['balconies']=[[.20,-1.53,4.38,0],[7.91,12.50,10.42,14.26]]

floor(0,0,0,10.55,12.50)
for a,b in [(0,5.95),(8.50,12.5)]:floor(0,10.55,a,11.8,b)
for x,y,u,v in [(.04,.04,10.53,12.46),(10.53,.04,11.76,5.94),(10.53,8.51,11.76,12.46)]:
    B('Raised plinth','basalt',0,'slab',x,y,-.48,u,v,-.2)
for l in (1,2):
    floor(l,0,0,11.8,sy)
    floor(l,0,ey,11.8,12.5)
    floor(l,0,sy,3,ey)
    floor(l,6.72,sy,11.8,ey)
floor(1,.11,-1.60,4.46,0)
outside=dict(t=.2,mat='plaster')
# North-facing bench window below the master's own open loggia.
H(0,.1,0,11.8,W(.78,3.04,.57),W(4.99,1.03,1.66,2.46),T(7.28,3.78),**outside)
H(1,.1,0,11.8,T(1.08,2.81),W(5.41,.91,.86),W(7.26,3.87,.44),**outside)
def west_air(i):
    vent=WEST[i]
    return dict(W(vent['start']-.2,vent['end']-vent['start'],vent['sill'],vent['head']),air=True)
J(0,.1,.2,12.30,west_air(0),D(6.32,1,1),W(7.48,.73,1.52,2.52),W(10.22,.94,1.13),**outside)
J(1,.1,.2,12.30,west_air(1),west_air(2),W(5.98,1.06,1.62,2.49),**outside)
H(0,12.4,0,11.8,W(1.05,1.26,1.14),T(5.43,3.62),W(10.57,.86,1.65,2.46),**outside)
H(1,12.4,0,11.8,W(1.28,2.90,.57),W(6.34,.93,1.62,2.46),T(8.24,1.84),W(10.57,.86,1.65,2.46),**outside)
# East-facing porch is tucked under the upper floor. Door and gate stay on axis.
J(0,11.70,.2,5.75,W(.79,3.62,.4),**outside)
H(0,5.85,10.35,11.8,W(.41,.78,.9),**outside)
J(0,10.45,5.95,8.5,D(.57,1.4,-1),**outside)
H(0,8.60,10.35,11.8,**outside)
J(0,11.70,8.7,12.3,W(.21,1.12,.66),**outside)
J(1,11.70,.2,12.30,T(.87,3.71),T(6.22,1.45),W(8.58,1.3,.72),**outside)

# The bedroom wardrobe fills the whole south wall. Its new backing wall
# gives the laundry a deeper north end for separate large-appliance bays.
J(0,4.475,.2,sy-.15,D(.22,.86,1),D(3.29,1,-1,True))
J(0,4.625+6*ft,.2,.2+8*ft+.075)
H(0,.2+8*ft+.075,4.55,4.70+6*ft)
H(0,laundry-.075,.2,4.40)
J(0,2.925,laundry,kitchen_north-.15)
H(0,sy-.075,3,4.4)
# Full-width glazed slider. Only the top track and side jambs are solid.
H(0,kitchen_north-.075,.2,kitchen_east,D(1.02,1.02,-1))
track=kitchen_east+.045
site['diningSlider']=[track,kitchen_north,12.30]
start=len(objects)
J(0,track,kitchen_north,12.30,T(0,12*ft),t=.09)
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
# Southeast service corner. Both WCs have a private basin and an outward door.
for l in (0,1):
    J(l,wc_x-.075,wc_y-.15,12.3)
    H(l,wc_y-.075,wc_x,11.60,D(.17,.88,-1,True))
# The former dressing room rejoins the family lounge. The master's west wall
# contains the entire wardrobe and the north slider leads straight to a balcony.
H(1,sy-.075,.2,6.72,D(1.12,1,1,True))
J(1,master_east+.075,.2,north,D(3.61,1,-1,True))
J(1,.2+8*ft+.075,sy,sy+6*ft)
H(1,sy+6*ft+.075,.2,.2+8*ft+.15)
J(1,2.925,sy,ey)
H(1,ey+.075,.20,6.72)
J(1,bed3_east+.075,south,12.30,D(.11,.99,-1),D(1.56,.88,1))
J(1,bed3_east+.225+6*ft,12.3-8*ft,12.3)
H(1,12.30-8*ft-.075,bed3_east+.15,7.975)
H(1,sy-.075,7.90,11.60)
J(1,7.975,sy,12.30,D(.71,1.02,1))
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
# V04. Recess the roof over the entire run of the entry steps.
for y,Y in [(-1.04,5.85),(8.60,13.35)]:
    eave(2,11.78,y,12.45,Y,6.70)
    eave(1,11.78,y,12.45,Y,3.09)
eave(2,11.78,5.85,11.93,8.60,6.70)
eave(2,-.48,-1.04,11.78,.01,6.70)
eave(2,-.48,12.49,11.78,13.35,6.70)
for a,b in [(.01,6.25),(7.76,12.49)]:eave(2,-.48,a,.01,b,6.70)
eave(1,4.46,-.78,11.8,.01,3.28)
eave(1,.11,-1.60,4.46,.01,3.06)
eave(2,.08,-1.80,4.48,-1.04,6.70)
rail(1,.20,-1.53,4.38,-1.53)
rail(1,.20,-1.53,.20,0)
rail(1,4.38,-1.53,4.38,0)
pot(.56,-1.16,3.30,1,.40)
pot(4.03,-.88,3.30,1,.36)
# The office steps onto the existing canopy above the garden path.
rail(1,7.91,14.26,10.42,14.26)
rail(1,7.91,12.50,7.91,14.26)
rail(1,10.42,12.50,10.42,14.26)
pot(8.23,13.97,3.30,1,.39)
pot(10.13,13.97,3.30,1,.32)
for x,y,u,v in site['balconies']:
    trim('Balcony finish','paving',1,x+.05,y+.02,3.30,u-.05,v-.02,3.319)
eave(1,10.37,5.74,11.8,8.72,3.09)
eave(1,0,12.48,4.5,13.1,3.25)
# Keep the operable sliders, daylight and the teak rhythm. Full-width fixed
# guards replace projecting east slabs. No habitable ledge outside the rail.
for y,Y in [(.93,4.92),(6.30,8.01)]:
    rail(1,11.87,y,11.87,Y)
    for v in [y-.13,Y]:
        trim('Window reveal','teak',1,11.8,v,3.30,11.935,v+.13,6.08)
    trim('Head trim','wood',1,11.8,y,5.99,11.935,Y,6.08)
for i in range(24):
    y=8.26+.169*i
    trim('Teak brise soleil','wood' if i%4 else 'teak',1,11.805,y,3.31,11.928,y+.038,6.12,-12)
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
# A darker entrance base and fine battens against the north light.
for a,b in [(.05,.97),(4.61,5.82),(8.53,8.91),(10.03,12.49)]:
    trim('Stone facing','basalt',0,11.79,a,-.05,11.89,b,2.9)
for a,b,h,t in [(8.91,10.03,.66,2.65)]:
    trim('Stone facing','basalt',0,11.79,a,-.05,11.89,b,h)
    trim('Stone facing','basalt',0,11.79,a,t,11.89,b,2.9)
for i in range(12):
    x=4.55+i*.182
    for l in (0,1):trim('North screen','teak',l,x,-.34,3.3*l,x+.063,-.13,3.3*l+3.08,-16)
for l in (0,1):
    for a,b in [(.09,.48),(4.12,4.45),(6.81,7.1),(11.39,11.76)]:
        trim('Frame','plaster',l,a,-.34,l*3.3,b,.01,l*3.3+3.08)
for x in (7.18,11.25):
    trim('North lantern','brass',0,x-.045,-.102,.92,x+.045,-.01,1.79)
    trim('North lamp','glow',0,x-.023,-.113,1.02,x+.023,-.1,1.68)
for (x,y,L) in [(8.61,3.43,0),(8.68,3.65,1),(2.45,2.11,0),(2.45,2.11,1),(2.83,10.31,1),(9.79,7.08,1)]:
    roundel('Fan spindle','bronze',L,x,y,.05,.05,.27,2.825)
    roundel('Motor','walnut',L,x,y,.218,.218,.11,2.731)
    for a in range(0,360,120):
        t=pi*a/180
        F('Fan blade','teak',L,x+.37*cos(t)-.29,y+.37*sin(t)-.06,.58,.12,.019,2.78,a=a)
# Porch. Keep the gate axis free between the lit risers and entrance bench.
trim('Entry path','gravel',0,12.63,6.18,-.462,15,8.26,-.44)
for i in range(4):
    x=12.66+.57*i
    trim('Approach stone','paving',0,x,6.46,-.445,x+.522,7.98,-.412)
for i,(start,end,h) in enumerate([(10.55,11.93,0),(11.93,12.28,-.15),(12.28,12.63,-.30)]):
    trim('Porch tread','paving',0,start,5.95,-.45,end,8.5,h)
    trim('Step light','glow',0,end,6.03,h-.071,end+.006,8.42,h-.052)
sofa(0,10.77,5.99,1.11,.47,'N','linen')
for y in [6.28,8.15]:
    trim('Entry lamp','metal',0,10.55,y-.07,.96,10.67,y+.07,1.91)
    trim('Entry lamp','glow',0,10.67,y-.046,1.07,10.68,y+.046,1.8)
for y in [6.42,7.22,8.02]:roundel('Porch downlight','glow',0,11.76,y,.1,.1,.019,2.88)
pot(11.61,8.19,0,0,.5)
pot(10.91,8.27,0,0,.32,.16)
for i in range(5):plant(12.61+i*.16,5.74,-.43,.6+.3*rng.random())
# Bamboo walk with a continuous timber strip and pale slabs over river gravel.
trim('Court foundation','gravel',0,6.46,-3.22,-.458,11.94,0,-.056)
for i in range(9):
    y=-1.15+i*.128
    trim('Deck board','teak' if i%3 else 'oak',0,6.56,y,-.062,11.86,y+.121,-.015)
for i in range(7):
    x=6.61+i*.740
    trim('Limestone step','ivory',0,x,-2.23,-.072,x+.658,-1.21,-.025)
for i in range(145):
    x=rng.uniform(6.6,11.82)
    y=rng.choice([-2.38,-2.46,-1.184])+rng.uniform(-.05,.05)
    roundel('River gravel',rng.choice(['ash','stone','ivory']),0,x,y,.08,.074,.045,-.055,'ball')
trim('Bamboo bed','limestone',0,6.48,-3.12,-.058,11.89,-2.52,.143)
for j in range(13):
    for k in range(3):
        x=6.6+.412*j+.102*k
        y=-2.99+rng.random()*.31
        h=rng.uniform(2.52,4.02)
        B('Green bamboo','olive',0,'site',x-.018,y-.018,.126,x+.018,y+.018,h,kind='cyl')
        for z in (h-.46,h-1.25,h-1.92):plant(x,y,z,.80,'bamboo')
for i in range(79):
    x=6.46+i*.069
    top=1.88+rng.uniform(-.07,.13)
    B('Bamboo fence','bambooDark' if i%4==0 else 'bamboo',0,'detail',x,-3.19,-.44,x+.07,-3.12,top,kind='cyl')
    if i%2==0:
        for j in range(3):
            z=.21+j*.61+.18*sin(i)
            B('Bamboo node','bambooDark',0,'detail',x-.002,-3.195,z,x+.073,-3.116,z+.016,kind='cyl')
for z in (.23,1.43):trim('Fence tie','walnut',0,6.43,-3.133,z,11.91,-3.097,z+.035)
for i in range(21):
    plant(6.57+.253*i,-2.87,-.055,rng.uniform(.36,1.47),'grass' if i%2 else 'tropical')
for i in range(60):
    x=rng.uniform(6.69,11.78); y=rng.uniform(-2.81,-2.55)
    roundel('Pebble','ash' if i%2 else 'ivory',0,x,y,.17,.13,.073,-.068,'ball')
# Keep a small ledge at the end of the walk, clear of the sliding doors.
F('Garden ledge','teak',0,11.31,-2.35,.47,1.48,.12,.31)
for y in (-2.23,-1.02):F('Ledge support','limestone',0,11.40,y,.33,.11,.36,-.034)
pot(6.94,-.43,-.022,0,.53)
for x in (7.24,9.48,11.71):
    roundel('Garden lamp','metal',0,x,-2.58,.084,.084,.40,.14)
    roundel('Lantern','glow',0,x,-2.58,.09,.09,.124,.54)

# A 160 sq ft outdoor room between dining and the carport, open at the west end.
trim('Court slab','gravel',0,court_west,12.50,-.46,court_east,court_end,-.055)
trim('Court canopy','plaster',1,3.95,12.48,3.04,10.79,court_end+.125,3.30)
trim('Canopy soffit','wood',1,4.02,12.49,2.986,10.72,court_end+.068,3.04)
for i in range(13):
    y=12.58+i*.17
    trim('Soffit joint','walnut',1,4.04,y,2.98,10.71,y+.011,2.986)
for x in (5.18,10.56):
    trim('Courtyard post','bronze',0,x-.051,court_end-.14,-.026,x+.051,court_end,3.04)
for x in (5.2,6.5,7.8,9.1,10.1):roundel('Canopy light','glow',1,x,14.01,.08,.08,.014,-.33)
for i in range(9):
    for j in range(3):
        x=court_west+.023+.731*i
        y=12.525+j*.735
        trim('Garden stone','paving' if (i+j)%4 else 'ivory',0,x,y,-.056,x+.712,y+.706,-.021)
# Masonry upstand, terracotta jali and a ventilating head screen.
trim('Court plinth','limestone',0,5.12,court_end-.16,-.46,court_east,court_end,.66)
screen(5.19,court_end-.085,0,5.38,.66,2.18,'Court jali','clayTile',0)
for j in range(17):
    x=5.17+j*.335
    trim('Vent fin','bronze',0,x,court_end-.118,2.16,x+.025,court_end-.052,2.99)
trim('Screen rail','metal',0,5.135,court_end-.145,2.175,10.62,court_end-.021,2.235)
trim('Herb trough','limestone',0,5.29,court_end-.53,-.027,10.39,court_end-.18,.23)
for i in range(18):plant(5.43+i*.283,court_end-.346,.22,rng.uniform(.36,.74))
for i in range(3):
    y=court_end+i*.36
    trim('Garden tread','ash',0,3.92,y,-.455,5.10,y+.36,-.045-i*.143)
for i in range(11):plant(.2+.334*i,13.25,-.445,rng.uniform(.35,.86))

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
built_in(1,.2,south,12.30-south,True)
start=len(objects)
bedroom(1,.04,0)
for o in objects[start:]:
    c,d=o['center'],o['size']
    c[0],c[1]=3.97-c[1],south+c[0]
    d[0],d[1]=d[1],d[0]
bay(1,1.28,2.90)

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
for l,x,y in [(0,4.55,.2),(1,bed3_east+.15,12.30-8*ft)]:
    u,v=x+6*ft,y+8*ft
    F('Shower tray','tile',l,x+.01,v-.825,6*ft-.02,.815,.031)
    F('Shower screen','glass',l,x+.84,v-.824,6*ft-.85,.02,2.08,.031)
    F('Shower rail','metal',l,x+.84,v-.837,6*ft-.85,.04,.034,2.105)
    F('Shower','metal',l,u-.064,v-.437,.03,.03,1.48,.7)
    roundel('Shower','metal',l,u-.24,v-.42,.24,.24,.04,2.18)
    east_fixture(l,u-.012,y+.37,basin)
    east_fixture(l,u-.012,y+1.12,toilet)
shower(1,.215,sy+.01,6*ft-.02)
toilet(1,1.48,sy+6*ft-.018)
basin(1,1.955,sy+6*ft-.46)
for l in (0,1):
    toilet(l,wc_x+2*ft,12.28)
    F('Washbasin','oak',l,11.30,10.69,.29,.44,.57,.22)
    F('Washbasin','marble',l,11.276,10.67,.32,.48,.046,.79)
    roundel('Washbasin','pearl',l,11.432,10.91,.241,.363,.088,.836)
    F('Washbasin','bronze',l,11.554,10.88,.023,.031,.19,.839)
    F('Mirror','mirror',l,11.565,10.65,.026,.505,.85,1.10)
    F('Towel bar','bronze',l,wc_x+.01,10.78,.05,.42,.042,1.12)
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
living_and_music()
# 14 by 12 ft clear. Two 24-inch worktops flank a 54-inch clear aisle.
# The short return leaves a separate path to the utility and appliance bank.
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
workstations()
storage()
bath_finishes()
door_hardware()

def R(level,name,x,y,u,v,lx=None,ly=None,area=None):
    rooms.append(dict(level=level,name=name,rect=[x,y,u,v],
                      label=[lx or (x+u)/2,ly or (y+v)/2],area=area or (u-x)*(v-y)))

# Usable bedroom dimensions stop at the fitted wardrobe faces.
R(0,'Bedroom 1',.2,.2,4.4,ward)
R(0,'Bath 1',4.55,.2,4.55+6*ft,.2+8*ft)
R(0,'Living',6.745,.2,11.6,5.75)
R(0,'Music nook',4.55,.35+8*ft,6.745,north)
R(0,'Foyer',8.03,5.95,10.35,8.50)
R(0,'Dining',kitchen_east+.09,south,9.98,12.30,6.72,10.52,(9.98-kitchen_east-.09)*(12.3-south)-.18*1.92)
R(0,'Kitchen',.2,kitchen_north,kitchen_east,12.3)
R(0,'Utility',.2,laundry,2.85,kitchen_north-.15)
R(0,'Common WC',wc_x,wc_y,11.60,12.30)
for name,extent in zip(['North courtyard','South courtyard','Drying yard'],site['courts']):R(0,name,*extent)
R(0,'Porch',10.55,5.95,11.93,8.50)
R(1,'Master bedroom',.2+two,.2,master_east,north)
R(1,'Master bath',.2,sy,.2+8*ft,sy+6*ft)
R(1,'Family lounge',master_east+.15,.2,11.60,north,9.04,2.78)
for name,extent in zip(['Master balcony','Office balcony'],site['balconies']):R(1,name,*extent)
R(1,'Bedroom 3',.2+two,south,bed3_east,12.30)
R(1,'Bath 3',bed3_east+.15,12.30-8*ft,bed3_east+.15+6*ft,12.30)
R(1,'Office / theatre',8.05,sy,11.6,12.30,9.41,7.21,3.55*(12.3-sy)-(11.75-wc_x)*(12.45-wc_y))
R(1,'Office WC',wc_x,wc_y,11.60,12.30)
R(2,'Stair pavilion',3,sy,7.96,ey)
R(2,'Sky lounge',.37,.82,4.15,5.56)
R(2,'Open terrace',.30,8.78,11.50,12.20)
R(2,'Roof garden',8.45,.95,11.35,6.8)
# Record which side is primary when a named space has moved between designs.
S['correspondence']={'Master bedroom':'Bedroom 2','Master bath':'Bath 2','Bath 3':'Bath 4',
    'Office WC':'Bath 3','Common WC':'Common bath','South courtyard':'Garden seat',
    'North courtyard':'Window nook','East balcony':'Front balcony','Porch':'Front door','Reading nook':'Window nook',
    'Kitchen appliances':'Kitchen','Pantry':'Kitchen','Drying yard':'Utility',
    'Cinema':'Office / theatre','Master balcony':'Front balcony','Office balcony':'Office / theatre',
    'Fitted wardrobe':'Bedroom 1','North window seat':'Bedroom 1','South window seat':'Bedroom 3',
    'Dining slider':'Dining','Bamboo garden':'Pond','Master storage':'Bedroom 2'}
for v in original['views']:
    if v['name']=='Tank access':v['eye']=[4.47,14.46,1.47]
    if v['name'] in ('East gate','Covered parking','Tank access','Pond'):S['views'].append(v)
V(0,'Front door',13.94,7.22,10.52,7.19,1.15,1.27)
V(0,'Porch',11.85,7.83,10.63,6.66,1.54,1.06)
V(0,'Foyer',10.04,7.94,8.99,6.10,1.55,1.14)
V(0,'Living',7.78,4.99,10.91,3.23,1.52,1.02)
V(0,'North courtyard',7.01,-.98,11.31,-1.85,1.45,1.03)
V(0,'Music nook',5.78,5.53,5.67,2.83,1.50,1.37)
V(0,'Bedroom 1',3.42,1.46,.18,3.57,1.57,1.55)
V(0,'Fitted wardrobe',2.7,.88,2.55,4.74,1.52,1.30)
V(0,'North window seat',2.94,2.61,2.16,.17,1.43,.93)
V(0,'Bath 1',4.31,.69,6.01,1.28,1.48,.90)
V(0,'Dining',8.89,9.03,6.36,11.26,1.58,1.03)
V(0,'Reading nook',6.48,4.12,5.59,6.43,1.48,.83)
V(0,'Common WC',10.74,10.03,11.28,11.35,1.48,.83)
V(0,'Kitchen',4.02,10.73,1.21,11.02,1.57,1.11)
V(0,'Kitchen appliances',2.39,9.18,3.45,11.86,1.57,1.16)
V(0,'Pantry',2.23,11.21,3.76,9.15,1.53,1.23)
V(0,'Dining slider',6.37,9.00,4.51,10.71,1.54,1.17)
V(0,'Utility',1.79,8.09,1.15,6.01,1.54,1.02)
V(0,'Drying yard',-.79,4.94,-.30,7.05,1.08,.93)
V(0,'South courtyard',4.58,12.96,8.32,14.34,1.47,1.08)
V(0,'Bamboo garden',11.70,24.88,10.84,28.42,1.13,1.53)
V(0,'Chicken run',3.26,24.57,3.38,27.56,1.13,-.15)
V(0,'Pond court',6.22,22,5.93,27.8,1.13,-.28)
V(1,'Family lounge',5.95,4.46,9.84,2.19,1.57,1.12)
V(1,'East window',11.33,1.52,12.32,4.13,1.56,1.02)
V(1,'Master bedroom',1.41,5.11,3.86,2.00,1.58,1.03)
V(1,'Master storage',3.86,4.17,.82,4.18,1.58,2.02)
V(1,'Master balcony',.88,-.59,4.01,-1.24,1.56,1.04)
V(1,'Master bath',1.77,5.51,1.67,7.41,1.49,.88)
V(1,'Bedroom 3',5.28,10.88,.82,10.35,1.58,1.99)
V(1,'South window seat',4.48,10.12,2.71,12.32,1.49,.97)
V(1,'Bath 3',5.64,10.35,7.26,10.98,1.48,.90)
V(1,'Office / theatre',10.97,7.45,8.26,9.48,1.55,1.11)
V(1,'Cinema',9.99,9.05,9.72,6.32,1.54,1.32)
V(1,'Office WC',10.74,10.03,11.28,11.35,1.48,.83)
V(1,'Office balcony',9.79,12.91,7.99,16.92,1.53,.30)
V(1,'Orchard view',2.66,11.57,3.19,22.29,1.55,-.28)
V(2,'Terrace',4.18,11.76,8.76,8.8,1.55,1.11)
V(2,'Stair pavilion',7.50,7.94,4.23,6.23,1.54,-.2)
V(2,'Sky lounge',3.53,5.01,1.67,2.09,1.58,1.05)
V(2,'Roof garden',8.78,5.50,10.46,2.99,1.58,1.12)

S['correspondence'].update({
    'Office cabinets':'Office / theatre','Security door':'Utility','Parcel delivery':'East gate','Vehicle gate':'Covered parking','Courtyard screen':'Garden seat',
    'Crockery storage':'Dining','Utility doors':'Utility','Kitchen storage':'Kitchen',
    'Living console':'Living','Porch balcony':'Office / theatre','Home library':'Family lounge',
    'Ground study':'Bedroom 1','Main study':'Bedroom 2','South study':'Bedroom 3',
    'Work bays':'Office / theatre','Projector wall':'Family lounge','Private doors':'Bedroom 1'})
V(1,'Office cabinets',10.16,9.89,9.72,6.27,1.51,1.42)
V(0,'Security door',1.96,7.63,.17,6.95,1.53,1.23)
V(0,'Parcel delivery',16.77,6.94,14.71,6.64,1.07,.72)
V(0,'Vehicle gate',18.11,18.23,14.51,18.23,1.15,.69)
V(0,'Courtyard screen',7.44,12.87,7.45,14.64,1.54,1.18)
V(0,'Living console',10.06,2.37,6.79,2.13,1.46,1.19)
V(0,'Crockery storage',8.31,9.49,10.1,11.40,1.52,1.33)
V(0,'Utility doors',2.74,9.83,1.51,8.56,1.52,1.22)
V(0,'Kitchen storage',2.40,10.85,.56,9.02,1.53,1.68)
V(0,'Private doors',2.52,1.01,4.44,.84,1.53,1.21)
V(0,'Ground study',2.62,3.35,4.36,2.16,1.42,1.12)
V(1,'Main study',2.21,3.63,3.13,5.61,1.46,1.10)
V(1,'South study',4.44,10.35,4.95,12.23,1.40,1.09)
V(1,'Office window',10.92,7.66,14.26,6.41,1.52,1.11)
V(1,'Home library',6.69,3.51,5.92,5.50,1.52,1.32)
V(1,'Projector wall',9.15,2.56,5.19,1.99,1.49,1.43)
V(1,'Work bays',9.89,11.43,8.29,9.12,1.48,1.12)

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
