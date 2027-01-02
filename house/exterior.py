# Landscape and compound, measured from the north-west corner of the dwelling.
# Grade is a concept datum only. Survey levels, structure and services are pending.
def tree(x,y,h,k='tropical',z=-.43):
    plants.append(dict(x=x,y=y,z=z,h=h,kind=k))

def line(n,m,l,cat,a,b,z,t,h):
    x,y=a; X,Y=b
    u=(x+X)/2; v=(y+Y)/2; w=hypot(x-X,y-Y)
    B(n,m,l,cat,u-w/2,v-t/2,z,u+w/2,v+t/2,z+h,atan2(Y-y,X-x)*180/pi)

def site_box(n,m,x,y,z,X,Y,Z,**options):
    B(n,m,-1,'site',x,y,z,X,Y,Z,**options)

def site_disk(n,m,x,y,z,r,h):
    site_box(n,m,x-r,y-r,z,x+r,y+r,z+h,kind='cyl')

S['site']=dict(
    tank=[0,15.5,3.5,20.5],hatches=[[.87,16.42],[2.63,19.58]],
    pond=[7.2,25,10.2,27.4],pondGuard=[7.01,24.81,10.39,27.59],
    run=[1.35,25.48,5.35,30.48],coop=[1.62,28.78,3.30,30.21],rainReserveLitres=5000,
    pedestrianGate=[14.63,6.22,rx,8.22],vehicleGate=[14.63,14.90,rx,21.55],
    landing=[11.8,6.01,13.02,8.43],sidePath=[13.61,-.9,14.60,15.1],
    entryAxis=7.22,entrySteps=[[13.02,0],[13.36,-.15],[13.70,-.30]],
    compoundInset=rx-14.80,gateRetraction=.62,grade=-.45)
poly('Lawn','grass',-1,'site',plot,-.72,.27)
poly('East lane','road',-1,'site',road,-.68,.23)
for x in (rx,rx+3.51):
    site_box('Lane edge','gravel',x,-11,-.48,x+.085,26.19,-.437)

def compound():
    # Offset adjoining edges before joining them, preserving the irregular site.
    normal=[]
    for (x,y),(u,v) in zip(plot,plot[1:]+plot[:1]):
        w=hypot(u-x,v-y)
        normal.append(((y-v)/w,(u-x)/w))
    ring=[]
    for i,(x,y) in enumerate(plot):
        a,b=normal[i-1]; c,d=normal[i]
        k=S['site']['compoundInset']/(1+a*c+b*d)
        ring.append((x+k*(a+c),y+k*(b+d)))
    S['site']['compoundAxis']=ring
    def panels(a,b,east=False):
        x,y=a; u,v=b
        length=hypot(u-x,v-y)
        n=max(1,round(length/(3.1 if east else 3.85)))
        points=[(x+(u-x)*i/n,y+(v-y)*i/n) for i in range(n+1)]
        def band(n,m,z,t,h,p=a,q=b):
            line(n,m,-1,'site',p,q,z,t,h)
        band('Compound plinth','stone',-.48,.19,.30)
        top=.48 if east else .84
        band('Compound wall','white',-.18,.155,top+.18)
        band('Compound sill','ash',top,.20,.055)
        # The high-level horizontal slots admit light while screening the garden.
        for j in range(3):
            band('Compound slat','teak' if j==1 else 'walnut',top+.103+j*.127,.092,.068)
        band('Compound cap','stone',top+.46,.196,.069)
        angle=atan2(v-y,u-x)*180/pi
        for X,Y in points[1:-1]:
            site_box('Compound pier','stone',X-.115,Y-.116,-.46,X+.115,Y+.116,top+.558,angle=angle)
            site_box('Pier cap','ash',X-.13,Y-.13,top+.558,X+.13,Y+.13,top+.618,angle=angle)
            if east:
                site_box('Wall light','glow',X+.113,Y-.038,top+.04,X+.122,Y+.038,top+.39)
    for i in (0,2,3): panels(ring[i],ring[(i+1)%4])
    for x,y in ring:
        site_disk('Compound pier','stone',x,y,-.46,.153,1.9)
        site_disk('Pier cap','ash',x,y,1.44,.169,.062)
    for a,b in [(ring[1][1],5.84),(8.6,14.52),(21.93,ring[2][1])]:
        panels((14.8,a),(14.8,b),True)
    for i,y in enumerate([5.84,8.22,14.52,21.55]):
        h=1.63 if i<2 else 1.30
        site_box('Gate pier','stone',14.653,y,-.46,14.969,y+.38,h)
        site_box('Gate cap','ivory',14.641,y-.006,h,14.982,y+.386,h+.078)
        site_box('Gate lamp','glow',14.968,y+.156,.31,14.988,y+.224,h-.13)
        site_box('Gate trim','bronze',14.966,y+.114,.28,14.976,y+.147,h-.1)
    def leaf(n,a,b,x,height,slats):
        def gate(m,t,y,Y,lo,hi,offset=0):
            B(n,m,-1,'gate',x-t/2+offset,y,lo,x+t/2+offset,Y,hi)
        gate('metal',.071,a,b,-.378,-.309)
        gate('metal',.071,a,b,height-.066,height)
        for y in (a,b-.052):
            gate('metal',.071,y,y+.052,-.309,height-.066)
        w=(b-a-.104)/slats
        for i in range(slats):
            p=a+.052+(i+.5)*w
            gate('teak' if i%5 else 'walnut',.044,p-.268*w,p+.268*w,-.309,height-.066)
        if n=='Pedestrian gate':
            y=b-.134 if b<7.22 else a+.134
            gate('copper',.048,y-.022,y+.022,.28,1.015,.053)
    # Two sliding leaves shown parted by 1.24 m. Walk mode removes movable pieces.
    leaf('Pedestrian gate',5.60,6.60,14.571,1.36,9)
    leaf('Pedestrian gate',7.84,8.84,14.571,1.36,9)
    for i in range(2):
        a=14.91+i*3.32
        leaf('Vehicle gate',a,a+3.314,14.57-.094*i,1.08,29)
    site_box('Gate track','metal',14.45,11.45,-.447,14.61,21.52,-.399)
    site_box('Entry call panel','metal',14.965,5.906,.37,14.997,6.014,.701)
    site_box('Entry call button','copper',14.997,5.94,.41,15.003,5.978,.448)
compound()

# The street axis runs directly through the pedestrian gateway and entrance.
site_box('Entry path','paving',13.70,6.22,-.462,rx,8.22,-.436)
for i in range(3):
    x=(11.80,13.02,13.36)[i]
    X=(13.02,13.36,13.70)[i]
    z=-i*.15
    B('Porch tread','paving',0,'detail',x,6.01,-.45,X,8.43,z)
    B('Light strip','glow',0,'detail',X-.002,6.174,z-.064,X+.004,8.266,z-.042)
# Wall-mounted lights and open steps with a short shade over the threshold.
for y in [6.28,8.13]:
    B('Wall light','metal',0,'detail',11.8,y-.05,.82,11.88,y+.05,2.17)
    B('Entry lamp','glow',0,'detail',11.88,y-.022,.87,11.89,y+.022,2.12)
B('Entrance hood','metal',1,'detail',11.79,5.78,2.82,12.55,8.66,2.97)
B('Canopy soffit','teak',1,'detail',11.81,5.84,2.77,12.51,8.60,2.82)
for y in [6.23,7.22,8.21]:
    B('Canopy downlight','glow',1,'detail',12.11,y-.054,2.754,12.218,y+.054,2.773,kind='cyl')
site_box('Side path','gravel',13.61,-.90,-.46,14.60,15.1,-.438)
for a,b,n in [(-.89,6.005,10),(8.435,15.06,10)]:
    for j in range(n):
        step=(b-a)/n
        site_box('Stepping stone','paving',13.654,a+j*step,-.44,14.556,a+(j+1)*step-.041,-.414)
B('South sitting step','paving',0,'detail',4.48,11.49,-.45,11.65,13.03,-.018)
for j in range(2):
    B('Garden tread','ash',0,'detail',4.48,13.03+j*.35,-.45,11.65,13.38+j*.35,-.166-j*.145)
B('Patio','paving',-1,'site',4.48,13.52,-.48,11.7,15.21,-.42)
B('Drive apron','paving',-1,'site',5.25,15,-.46,rx,21.45,-.407)
for y in [15.07,18.18,21.32]:
    B('Stone joint','gravel',-1,'site',5.4,y,-.41,rx,y+.06,-.399)
# Detached open carport. Entry directly west from lane, both bays clear.
for x in (5.55,11.13):
    for y in (15.37,21.08):
        B('Carport post','metal',0,'canopy',x-.092,y-.092,-.42,x+.092,y+.092,2.38)
for y in [15.37,21.08]:
    B('Carport beam','metal',0,'canopy',5.35,y-.12,2.25,11.48,y+.12,2.48)
B('Parking soffit','teak',0,'canopy',5.28,15.16,2.45,11.43,21.24,2.53)
B('Carport roof','metal',0,'canopy',5.14,15.08,2.53,11.58,21.36,2.7)
for i in range(26):
    y=15.55+i*.209
    B('Carport screen','teak',0,'canopy',5.46,y,-.405,5.6,y+.066,2.46)
for y in [16.62,19.84]:
    B('Parking light','glow',0,'canopy',6.16,y,2.4,10.66,y+.052,2.45)
# The tank is a spatial reservation. Its internal dimensions, levels and structure
# depend on the engineer. Only the hatch collars project above the service pad.
def utility_yard():
    site_box('Buried tank','concrete',0,15.5,-2.80,3.5,20.5,-.73)
    site_box('Tank cover','concrete',0,15.5,-.73,3.5,20.5,-.50)
    site_box('Tank service pad','gravel',0,15.5,-.454,3.5,20.5,-.438)
    for x,y in S['site']['hatches']:
        site_disk('Tank collar','ash',x,y,-.50,.45,.115)
        site_disk('Tank hatch','metal',x,y,-.385,.37,.042)
        site_disk('Access lid','stone',x,y,-.343,.302,.011)
        for s in [-1,1]:
            site_box('Hatch handle','metal',x-.078,y+.20*s-.02,-.332,x+.078,y+.20*s+.02,-.314)
    for x in (.21,3.29):
        site_disk('Tank vent','metal',x,15.74,-.52,.046,.48)
        site_disk('Vent cover','stone',x,15.74,-.04,.082,.04)
    # Keep the main path to the enclosure outside the tank and parking footprint.
    site_box('Garden path','gravel',3.84,13.65,-.467,4.97,25.48,-.433)
    site_box('Garden path','gravel',4.97,23.13,-.467,9.54,24.3,-.433)
    for i in range(18):
        y=13.7+i*.68
        site_box('Garden flag','paving',3.94,y,-.439,4.87,y+.604,-.415)
    for i in range(6):
        x=5.03+i*.75
        site_box('Garden flag','paving',x,23.24,-.439,x+.684,24.18,-.415)
    for x,y in ((3.65,15.18),(3.65,21.01),(5.17,24.86),(9.93,23.90)):
        site_box('Path bollard','metal',x-.071,y-.071,-.45,x+.071,y+.071,.146)
        site_box('Path light','glow',x-.068,y-.068,.146,x+.068,y+.068,.225)
        site_box('Path cap','metal',x-.075,y-.075,.225,x+.075,y+.075,.253)
utility_yard()

# A raised pool with a separate perimeter of transparent, framed guards.
def pond():
    site_box('Pond base','stone',7.156,24.956,-.464,10.244,27.444,-.218)
    site_box('Pond','pool',7.20,25,-.218,10.20,27.40,-.158)
    for y in [24.905,27.40]:
        site_box('Pond edge','ash',7.105,y,-.24,10.295,y+.095,-.115)
    for x in [7.105,10.20]:
        site_box('Pond edge','ash',x,25,-.24,x+.095,27.4,-.115)
    border=[(7.01,24.81),(10.39,24.81),(10.39,27.59),(7.01,27.59)]
    for (x,y),(u,v) in zip(border,border[1:]+border[:1]):
        for z in [-.418,.824]:
            line('Pond frame','metal',-1,'site',(x,y),(u,v),z,.046,.05)
        line('Pond guard','glass',-1,'site',(x,y),(u,v),-.37,.021,1.195)
        for i in range(3):
            a=x+(u-x)*i/3; b=y+(v-y)*i/3
            site_box('Pond post','metal',a-.026,b-.026,-.45,a+.026,b+.026,.875)
    # Lily leaves at varied sizes let the surface read as water from above.
    for j,(x,y,r) in enumerate([(7.58,25.39,.16),(7.91,25.52,.13),(7.62,25.8,.182),
          (7.99,25.19,.12),(9.76,26.84,.178),(9.98,27.13,.136),(9.43,27.11,.16),
          (9.13,26.9,.112),(8.67,25.2,.086),(7.49,26.54,.105)]):
        site_disk('Water lily','green' if j%3 else 'sage',x,y,-.154,r,.017)
        if j in (0,4,6):
            for i in range(5):
                a=i*2*pi/5
                u=x+.043*cos(a);v=y+.043*sin(a)
                site_box('Lily flower','pearl',u-.048,v-.024,-.134,u+.048,v+.024,-.09,angle=i*72,kind='ball')
            site_disk('Lily centre','amber',x,y,-.123,.036,.044)
pond()

def poultry():
    first=len(objects)
    # Wire courses are diagrammatic. Fine mesh wraps all four faces and the top.
    site_box('Chicken run','sand',2,26,-.48,6,31,-.423)
    for x in [2,6]:
        for y in [26,28.5,31]:
            site_box('Run post','walnut',x-.044,y-.044,-.45,x+.044,y+.044,1.90)
    for x in [4.49,5.53]:
        site_box('Run post','walnut',x-.044,25.956,-.45,x+.044,26.044,1.9)
    site_box('Run post','walnut',3.956,30.956,-.45,4.044,31.044,1.9)
    for y in [26,31]:
        for z in [-.42,1.78]:
            site_box('Run rail','teak',2,y-.03,z,6,y+.03,z+.113)
    for x in [2,6]:
        for z in [-.42,1.78]:
            site_box('Run rail','teak',x-.03,26,z,x+.03,31,z+.113)
    for i in range(1,22):
        z=-.32+.095*i
        for y in [26,31]:
            site_box('Run mesh','metal',2,y-.004,z,6,y+.004,z+.008)
        for x in [2,6]:
            site_box('Run mesh','metal',x-.004,26,z,x+.004,31,z+.008)
    for i in range(1,40):
        x=2+i/10
        for y in [26,31]:
            site_box('Run mesh','metal',x-.004,y-.004,-.317,x+.004,y+.004,1.79)
        site_box('Overhead mesh','metal',x-.004,26,1.854,x+.004,31,1.862)
    for i in range(1,50):
        y=26+i/10
        for x in [2,6]:
            site_box('Run mesh','metal',x-.004,y-.004,-.317,x+.004,y+.004,1.79)
        site_box('Overhead mesh','metal',2,y-.004,1.854,6,y+.004,1.862)
    for x in [4.05,4.92]:
        site_box('Run door','teak',x,25.95,-.34,x+.069,26.015,1.77)
    for z in [-.32,1.68]:
        site_box('Run door','teak',4.11,25.95,z,4.92,26.014,z+.08)
    site_box('Run latch','metal',4.787,25.909,.51,5.07,25.949,.60)
    # Timber shelter, raised on legs with an open hatch, nested roof and step ramp.
    for x in (2.30,3.83):
        for y in (29.34,30.58):
            site_box('Coop post','walnut',x,y,-.43,x+.106,y+.106,.08)
    site_box('Coop','teak',2.27,29.30,.038,3.95,30.73,1.14)
    for i in range(9):
        z=.08+.115*i
        site_box('Coop trim','walnut',2.27,29.282,z,3.95,29.30,z+.012)
        site_box('Coop trim','walnut',3.95,29.30,z,3.968,30.73,z+.012)
    site_box('Coop opening','night',3.25,29.259,.117,3.75,29.284,.75)
    for x in [3.2,3.75]:
        site_box('Coop trim','oak',x,29.227,.106,x+.046,29.27,.81)
    site_box('Coop lintel','oak',3.2,29.22,.75,3.796,29.28,.81)
    site_box('Coop window','night',2.48,29.259,.55,2.98,29.281,.93)
    for x in [2.54,2.64,2.74,2.84,2.94]:
        site_box('Coop grille','ash',x,29.246,.55,x+.014,29.26,.93)
    site_box('Coop eaves','oak',2.14,29.14,1.14,4.09,30.865,1.214)
    site_box('Coop roof','metal',2.10,29.10,1.214,4.13,30.90,1.29)
    for i in range(9):
        x=2.21+i*.22
        site_box('Coop roof seam','metal',x,29.11,1.29,x+.029,30.89,1.326)
    for i in range(8):
        y=28.02+.15*i;z=-.37+i*.067
        site_box('Coop ramp','oak',3.26,y,z-.07,3.74,y+.157,z)
        site_box('Coop rung','walnut',3.26,y+.07,z,3.74,y+.102,z+.028)

    def hen(x,y,angle,scale,coat,tail):
        # Each bird has its own pose and distinct plumage.
        def part(material,u,v,w,a,b,c,lean=0,kind='ball'):
            r=angle*pi/180
            X=x+scale*(u*cos(r)-v*sin(r));Y=y+scale*(u*sin(r)+v*cos(r));Z=-.421+scale*w
            a*=scale;b*=scale;c*=scale
            site_box('Chicken',material,X-a,Y-b,Z-c,X+a,Y+b,Z+c,angle=angle+lean,kind=kind)
        for sign in [-1,1]:
            part('amber',0,.049*sign,.080,.012,.012,.08,kind='cyl')
            part('amber',.027,.049*sign,.011,.057,.016,.011,10*sign)
            part(tail,-.171,.049*sign,.291,.098,.035,.085,18*sign)
        part(coat,0,0,.215,.188,.128,.13)
        for sign in [-1,1]:
            part(tail,-.025,.097*sign,.223,.135,.042,.084,11*sign)
        part(coat,.123,0,.309,.093,.078,.115)
        part(coat,.154,0,.404,.077,.066,.074)
        for sign in [-1,1]:
            part('black',.183,.058*sign,.419,.009,.009,.009)
        part('amber',.235,0,.393,.054,.026,.021)
        part('rust',.196,0,.353,.020,.020,.04)
        for i in range(3):
            part('rust',.11+.035*i,0,.473,.025,.017,.029+.01*(i==1))
    hen(2.83,27.04,21,1,'ivory','ash')
    hen(4.35,27.54,-44,.91,'amber','walnut')
    hen(5.38,26.76,149,1.04,'pearl','ivory')
    hen(5.18,28.95,-93,1.12,'rust','green')
    hen(2.64,28.27,24,.81,'clay','copper')
    # Bring the shelter closer to the common garden court, preserving a service strip.
    for o in objects[first:]:
        o['center'][0]+=-.65+(.49 if o['name'] in ('Run door','Run latch') else 0)
        o['center'][1]-=.52
        if 'mesh' in o['name'].lower():
            o['size']=[min(a,.003) if a<.01 else a for a in o['size']]
poultry()

for x,y,h in [(-1.07,1.59,7.95),(-1.17,9.52,6.8),(1.25,22.34,7.1),(1,32.5,6.9),
              (12.83,12.78,6.4),(-1.65,-2.99,5.8)]:
    tree(x,y,h,'palm')
random.seed(34)
for x,y,dx,dy,count in [(-1.78,-3.20,.46,-.047,35),(-.44,-.62,.48,0,10),(7.35,-.35,.43,0,11),
                         (-.68,1,.01,.5,22),(12.77,.43,0,.45,12),(12.76,9,.01,.43,8),
                         (1.4,12,.51,0,5),(.46,21.36,.42,.05,7),(1.00,26,0,.44,10),
                         (6.13,24.52,.39,0,10),(10.84,25.2,0,.44,6),(7.32,28.13,.43,0,6),
                         (1.12,24.74,.39,.03,7),(4.65,-.91,.47,0,6)]:
    for i in range(count):
        tree(x+i*dx,y+i*dy,random.uniform(.43,1.02),random.choice(['tropical','grass','shrub']))

# North glazing is now a tall screened window, with no steps or exterior door.
for x in (4.43,7.14):
    B('Screen pier','stone',0,'detail',x,-.57,-.02,x+.25,.04,3.29)
    B('Screen pier','stone',1,'detail',x,-.57,3.29,x+.25,.04,6.76)
B('Screen head','stone',2,'detail',4.41,-.6,6.48,7.41,.02,6.88)
for i in range(13):
    x=4.72+.181*i
    for level,z,Z in [(0,.19,3.29),(1,3.29,6.53)]:
        B('Screen fin','teak',level,'detail',x,-.45,z,x+.072,-.235,Z,-17)
# Railings with base upstands and handrail
def guard(l,x,y,X,Y,z):
    line('Edge curb','white',l,'rail',(x,y),(X,Y),z,.14,.245)
    line('Safety glazing','glass',l,'rail',(x,y),(X,Y),z+.24,.028,.91)
    line('Handrail','metal',l,'rail',(x,y),(X,Y),z+1.148,.06,.052)
    n=max(1,round(hypot(X-x,Y-y)/1.28))
    for i in range(n+1):
        a=x+(X-x)*i/n;b=y+(Y-y)*i/n
        B('Railing upright','metal',l,'rail',a-.022,b-.022,z+.235,a+.022,b+.022,z+1.155)
guard(1,-.16,-1.27,4.46,-1.27,3.3)
guard(1,-.16,-1.27,-.16,.02,3.3)
guard(1,4.46,-1.27,4.46,-.49,3.3)
guard(1,.14,11.41,4.53,11.41,3.3)
guard(1,.1,10.13,.1,11.4,3.3)
for a,b in [((.09,.09),(11.71,.09)),((11.71,.09),(11.71,11.41)),((11.71,11.41),(.09,11.41)),((.09,11.41),(.09,.09))]:
    guard(2,*a,*b,6.6)
# Asymmetric floating frame on the north elevation
for z,L in [(3.3,1),(6.6,2)]:
    B('Balcony fascia','white',L,'detail',-.5,-1.57,z-.36,4.46,-1.34,z+.06)
    B('West shade','white',L,'detail',-.5,-1.35,z-.36,.01,11.93,z+.06)
    B('East shade','white',L,'detail',11.79,-.79,z-.31,12.45,11.93,z+.03)
    B('Bedroom shade','white',L,'detail',7.35,-.79,z-.31,11.81,.01,z+.03)
    B('Teak soffit','teak',L,'detail',-.25,-1.345,z-.241,4.43,.005,z-.2)
    B('South shade','white',L,'detail',-.02,11.49,z-.32,12.01,12.38,z+.035)
    B('Glow line','glow',L,'detail',.2,-1.31,z-.257,4.02,-1.25,z-.238)
    B('East soffit','teak',L,'detail',7.55,-.68,z-.334,11.85,.01,z-.30)
    for i in range(8):
        x=10.12+i*.186
        B('Bedroom screen','teak',L-1,'detail',x,-.42,z-3.27,x+.074,-.132,z-.33,22)
    for y in ((4.11,) if L==1 else (4.11,6.14,8.17)):
        B('East fin','white',L-1,'detail',11.8,y,z-3.3,12.26,y+.1,z-.32)
    for i in range(5 if L==1 else 11):
        y=4.32+i*.334
        B('Bath screen','teak',L-1,'detail',11.91,y,z-3.29,12.11,y+.063,z-.33,21)
B('West frame','white',1,'detail',-.49,-1.55,3.3,-.23,.10,6.36)
B('Porte cochere roof','white',2,'detail',-.34,-1.37,6.39,4.48,.004,6.6)
for i in range(5):
    B('West shutter','teak',1,'detail',-.22+i*.18,-1.14,3.39,-.15+i*.18,-.86,6.355,-18)
# Balcony planters
def pot(x,y,z,L,h=.53,wd=.52):
    B('Pot','clay',L,'detail',x-wd/2,y-wd/2,z,x+wd/2,y+wd/2,z+h,kind='cyl')
    tree(x,y,1.6*h,'tropical',z+h-.05)
for x in (1.09,1.69,3.97):pot(x,-.91,3.3,1,.37,.4)
for x in [1.0,2.02,3.05,4.05,7.85,8.72,9.61,10.49,11.25]:
    pot(x,.57,6.6,2,.45,.5)
# PV shade and terrace garden over the orchard bedroom
B('Deck','teak',2,'detail',.37,1.33,6.601,4.15,6.07,6.652)
for i in range(18):
    x=.45+i*.21
    B('Deck joint','walnut',2,'detail',x,1.36,6.651,x+.009,6.04,6.653)
for y in [2,6.06]:
    B('Planter','white',2,'detail',8.25,y,6.6,11.05,y+.58,7.04)
    B('Garden bed','stone',2,'detail',8.32,y+.06,7.04,10.98,y+.52,7.065)
    for i in range(6):tree(8.51+.458*i,y+.28,random.uniform(.51,1.06),'tropical',7.06)
