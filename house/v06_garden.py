"""Arrival garden and north court. Executed in the Vincy design context."""
# Both risers are recessed. Keep 4.612 m to the closed gate slats.
trim('Entry path','gravel',0,10,6.69,-.462,15,8.35,-.44)
for i in range(8):
    x=10.02+i*.591
    trim('Approach stone','paving',0,x,6.76,-.445,x+.571,8.28,-.412)
for a,b,h in [(8.16,9.40,0),(9.40,9.70,-.15),(9.70,10,-.30)]:
    trim('Porch tread','paving',0,a,5.95,-.45,b,8.5,h)
    trim('Step light','glow',0,b,6.03,h-.071,b+.006,8.42,h-.052)
sofa(0,8.23,5.99,1.11,.47,'N','linen')
for y in [6.64,8.32]:
    trim('Entry lamp','metal',0,8.16,y-.07,.96,8.28,y+.07,1.91)
    trim('Entry lamp','glow',0,8.28,y-.046,1.07,8.29,y+.046,1.8)
for y in [6.42,7.22,8.02]:roundel('Porch downlight','glow',0,9.23,y,.1,.1,.019,2.88)
pot(9.08,8.23,0,0,.45,.17)

# A long low seat beside one planted island, opposite a small specimen palm.
# Leave a continuous open lawn to the east windows and a clear path to the gate.
for i in range(5):
    y=4.27+i*.092
    trim('Arrival bench','teak',0,10.71,y,-.056,12.51,y+.081,.012)
for x in (10.82,12.21):
    trim('Arrival bench','basalt',0,x,4.30,-.45,x+.18,4.69,-.056)
for k,(a,b,u,v) in enumerate([(10.58,3.62,12.61,4.24),(10.64,8.71,12.52,9.43)]):
    trim('Arrival planter','limestone',0,a,b,-.45,u,v,-.094)
    trim('Planting soil','walnut',0,a+.055,b+.055,-.096,u-.055,v-.055,-.078)
    for i in range(7):
        plant(a+.17+i*(u-a-.32)/6,(b+v)/2+.05*cos(i),-.078,.42+.26*sin(i)**2,'grass' if i%2 else 'tropical')
for x,y in [(10.71,6.39),(12.51,6.39),(10.71,8.54),(12.51,8.54)]:
    roundel('Path marker','bronze',0,x,y,.084,.084,.41,-.45)
    roundel('Path lens','glow',0,x,y,.085,.085,.078,-.04)
plant(11.59,1.56,-.45,5.63,'palm')
for i in range(11):
    a=i*2*pi/11
    plant(11.59+.51*cos(a),1.56+.52*sin(a),-.444,.41+.18*rng.random(),'grass')
for i in range(6):
    y=-2.64+i*.78
    trim('Garden flags','limestone',0,10.33,y,-.46,11.03,y+.70,-.425)
for i in range(6):
    trim('Garden flags','limestone',0,11.16,9.66+.76*i,-.46,11.89,10.36+.76*i,-.425)
for i in range(3):
    trim('Court link','paving',0,10.10+.35*i,-3.07,-.45,10.45+.35*i,-2.25,-.04-i*.135)
trim('Court foundation','gravel',0,6.48,-3.86,-.458,10.10,-2.15,-.056)
for i in range(9):
    y=-3.30+i*.128
    trim('Deck board','teak' if i%3 else 'oak',0,6.52,y,-.062,10.09,y+.121,-.015)
trim('Bamboo bed','limestone',0,6.5,-3.78,-.058,10.08,-3.31,.143)
for j in range(9):
    for k in range(3):
        x=6.60+.393*j+.102*k
        y=-3.69+rng.random()*.26
        h=rng.uniform(2.38,3.47)
        B('Green bamboo','olive',0,'site',x-.018,y-.018,.126,x+.018,y+.018,h,kind='cyl')
        for z in (h-.46,h-1.25,h-1.92):plant(x,y,z,.68,'bamboo')
for i in range(52):
    x=6.5+i*.069
    top=1.68+rng.uniform(-.07,.13)
    B('Bamboo fence','bambooDark' if i%4==0 else 'bamboo',0,'detail',x,-3.84,-.44,x+.07,-3.77,top,kind='cyl')
for z in (.23,1.43):trim('Fence tie','walnut',0,6.50,-3.777,z,10.08,-3.741,z+.035)
for i in range(15):plant(6.57+.24*i,-3.52,.139,rng.uniform(.36,.74),'tropical')
for i in range(60):
    x=rng.uniform(6.59,9.98);y=rng.uniform(-3.7,-3.38)
    roundel('Pebble','ash' if i%2 else 'ivory',0,x,y,.11,.084,.043,.137,'ball')
for x in (6.66,8.30,9.95):
    roundel('Garden lamp','metal',0,x,-3.41,.084,.084,.40,.14)
    roundel('Lantern','glow',0,x,-3.41,.09,.09,.124,.54)

# Relocate only the eastern roof furniture. All ten PV modules, rack and
# lounge remain at their V05 positions. Keep the pavilion exit unobstructed.
for o in objects:
    if o['level']!=2 or 'center' not in o:continue
    x,y,z=o['center']
    if o['name'] in ('Planter','Garden bed'):
        o['center'][0]-=1.64
        o['center'][1]-=1.40 if y<3 else 1.58
    if o['name']=='Lookout bench':o['center'][0]-=1.67
    if o['name']=='Pot' and x>6:
        o['center'][0]-=1.65
        if y<2:o['center'][1]-=1.40
for p in plants:
    if p['z']<6.5 or p['x']<6:continue
    p['x']-=1.65
    if p['y']<3:p['y']-=1.40
    elif p['y']<8:p['y']-=1.58
