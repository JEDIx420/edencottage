# Dawn garden, working site plane (actual levels subject to topographic survey)
def tree(x,y,h,k='tropical',z=-.43):
    plants.append(dict(x=x,y=y,z=z,h=h,kind=k))
poly('Lawn','grass',-1,'site',plot,-.72,.27)
poly('East lane','road',-1,'site',road,-.68,.23)
for x in (rx,rx+3.51):B('Lane edge','gravel',-1,'site',x,-11,-.48,x+.085,26.19,-.437)
def line(n,m,l,cat,a,b,z,t,h):
    x,y=a;X,Y=b
    u=(x+X)/2;v=(y+Y)/2;w=hypot(x-X,y-Y)
    B(n,m,l,cat,u-w/2,v-t/2,z,u+w/2,v+t/2,z+h,atan2(Y-y,X-x)*180/pi)
for i in (0,2,3):
    line('Garden kerb','stone',-1,'site',plot[i],plot[(i+1)%4],-.48,.12,.38)
for a,b in [(-5.8,-2.55),(-.73,14.9),(21.55,26.19)]:
    B('East garden wall','white',-1,'site',rx-.19,a,-.5,rx-.04,b,.05)
    B('Coping','stone',-1,'site',rx-.2,a,.05,rx-.03,b,.11)
    for y in [a,b-.2]:B('Gate pier','stone',-1,'site',rx-.32,y,-.45,rx,b if y==b-.2 else y+.2,.91)
B('Entry path','paving',-1,'site',5.05,-2.5,-.46,rx,-.78,-.413)
B('Entry forecourt','paving',-1,'site',4.18,-3.06,-.46,7.72,-1.42,-.41)
for i in range(3):
    B('Porch tread','paving',0,'detail',4.32+i*.09,-2.49+i*.34,-.45,7.41-i*.09,.01,-.30+.145*i)
    B('Light strip','glow',0,'detail',4.56,-2.5+i*.34,-.36+.145*i,7.17,-2.48+i*.34,-.342+.145*i)
B('Side path','gravel',-1,'site',12.13,-.84,-.46,13.55,15.1,-.432)
for i in range(22):
    B('Stepping stone','paving',-1,'site',12.26,-.78+i*.725,-.435,13.42,-.13+i*.725,-.408)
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
for x,y,h,k in [(-1.07,1.59,7.95,'palm'),(-1.39,9.52,6.8,'palm'),(-.32,15.84,6.22,'tree'),(1.98,23,8.1,'palm'),(4.2,29,7.1,'tree'),(1.1,32.7,6.9,'palm'),(10.3,24.35,6.4,'tree'),(13.89,12.3,7.4,'palm'),(13.99,9.78,5.3,'palm'),(-1.65,-2.99,5.8,'palm'),(1.78,17.3,4.8,'tree')]:
    tree(x,y,h,k)
random.seed(34)
for x,y,dx,dy,count in [(-2.04,-3.34,.49,-.052,34),(-.44,-.62,.48,0,10),(7.35,-.35,.43,0,11),(-.68,1,.01,.5,22),(14.38,.41,0,.54,26),(12.04,.97,0,.53,19),(1.4,12,.51,0,6),(1.6,25,.49,.07,20)]:
    for i in range(count):
        tree(x+i*dx,y+i*dy,random.uniform(.43,1.11),random.choice(['tropical','grass','shrub']))
# The entrance portal rises past the first floor, with timber fins shading the foyer.
for x in (4.43,7.14):
    B('Portal pier','stone',0,'detail',x,-.57,-.02,x+.25,.04,3.29)
    B('Portal pier','stone',1,'detail',x,-.57,3.29,x+.25,.04,6.76)
B('Entrance hood','metal',1,'detail',4.21,-1.86,2.82,7.54,.02,3.01)
B('Canopy soffit','teak',1,'detail',4.34,-1.73,2.78,7.4,-.015,2.82)
B('Portal head','stone',2,'detail',4.41,-.6,6.48,7.41,.02,6.88)
for i in range(13):
    x=4.72+.181*i
    B('Entry fin','teak',1,'detail',x,-.45,3.01,x+.072,-.235,6.53,-17)
for x in (4.56,7.265):
    B('Entry lamp','glow',0,'detail',x-.021,-.595,.91,x+.021,-.572,2.16)
# Railings with base upstands and handrail
def guard(l,x,y,X,Y,z):
    line('Edge curb','white',l,'rail',(x,y),(X,Y),z,.14,.245)
    line('Safety glazing','glass',l,'rail',(x,y),(X,Y),z+.24,.028,.84)
    line('Handrail','metal',l,'rail',(x,y),(X,Y),z+1.078,.06,.052)
    n=max(1,round(hypot(X-x,Y-y)/1.28))
    for i in range(n+1):
        a=x+(X-x)*i/n;b=y+(Y-y)*i/n
        B('Railing upright','metal',l,'rail',a-.022,b-.022,z+.235,a+.022,b+.022,z+1.085)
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
    for y in (4.11,6.14,8.17):
        B('East fin','white',L-1,'detail',11.8,y,z-3.3,12.26,y+.1,z-.32)
    for i in range(11):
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
# Rooftop pergola and planting strip above office
for x in [.54,3.98]:
    for y in [1.5,5.92]:
        B('Pergola post','metal',2,'detail',x-.057,y-.057,6.6,x+.057,y+.057,9)
    B('Pergola girder','metal',3,'roof',x-.067,1.27,8.95,x+.067,6.16,9.12)
for i in range(18):
    y=1.35+i*.277
    B('Pergola louvre','teak',3,'roof',.3,y,9.1,4.23,y+.107,9.235)
B('Deck','teak',2,'detail',.37,1.33,6.601,4.15,6.07,6.652)
for i in range(18):
    x=.45+i*.21
    B('Deck joint','walnut',2,'detail',x,1.36,6.651,x+.009,6.04,6.653)
for y in [2,6.06]:
    B('Planter','white',2,'detail',8.25,y,6.6,11.05,y+.58,7.04)
    B('Garden bed','stone',2,'detail',8.32,y+.06,7.04,10.98,y+.52,7.065)
    for i in range(6):tree(8.51+.458*i,y+.28,random.uniform(.51,1.06),'tropical',7.06)
