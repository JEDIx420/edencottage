"""Shared R03 solar, landscape and joinery components. See studies for allowances."""
from math import radians
S['solar']=dict(reference='Waaree BiN-33-500',ratedW=500,count=10,massKg=28,tilt=6,
                gap=.025,azimuth=180,referenceYield=4)
# Landscape modules on a single south-falling plane. Local +y is downslope.
slope=radians(S['solar']['tilt'])
def solar_part(name,mat,x,u,z,w,d,h):
    obj(name,mat,3,'solar',size=[w,d,h],kind='box',angle=0,tilt=6,
        center=[x,1.25+u*cos(slope)+z*sin(slope),9.455-u*sin(slope)+z*cos(slope)],group=name)
for col in range(2):
    cx=.30+.9805+col*1.986
    for row in range(5):
        u=.567+row*1.159
        solar_part('PV module','blue',cx,u,0,1.961,1.134,.035)
        for side in [-1,1]:
            solar_part('PV edge','ash',cx+side*.975,u,.019,.011,1.134,.005)
            solar_part('PV edge','ash',cx,u+side*.561,.019,1.95,.012,.005)
        for i in range(-4,5):
            solar_part('PV cell line','stone',cx+i*.215,u,.018,.005,1.11,.001)
        for i in range(-2,3):
            solar_part('PV cell line','ash',cx,u+i*.185,.018,1.94,.004,.001)
    for x in [cx-.55,cx+.55]:
        solar_part('PV mounting rail','metal',x,2.88,-.045,.05,5.73,.055)
for u in [.27,2.92,5.21]:
    solar_part('PV cross rail','metal',2.2735,u,-.132,3.77,.095,.119)
    for x in [.54,3.98]:
        y=1.25+u*cos(slope)-.13*sin(slope)
        B('Pergola post','metal',2,'detail',x-.05,y-.05,6.6,x+.05,y+.05,9.455-u*sin(slope)-.172)
# South outlook. Leave a clear path from the stair exit to both terraces.
for i in range(6):
    F('Lookout bench','teak',2,8.10,8.81+i*.081,2.39,.072,.05,.436)
for x in (8.25,10.26):
    F('Lookout bench','stone',2,x,8.83,.15,.422,.437)
for x in (7.54,10.99):pot(x,9.04,6.6,2,.45,.44)
# Small social space faces both pond and run, across the shared garden path.
for x in (5.57,7.35):site_box('Garden bench','stone',x,22.35,-.45,x+.16,22.78,-.04)
for i in range(6):
    y=22.32+.082*i
    site_box('Garden bench','teak',5.43,y,-.04,7.63,y+.073,.02)
for x,y,h in [(2.02,24.12,3.38),(7.42,29.05,3.26),(11.08,22.88,3.85),(2,14.0,2.75)]:
    tree(x,y,h,'shrub')
for i in range(7):tree(6.59,25.16+i*.451,.51+.124*(i%3),'grass')
# A separate low, open shade on the west side of the mesh.
site_box('Run shade','sage',1.28,27.98,1.91,3.61,30.55,1.97)
for x in (1.35,3.56):
    site_box('Shade support','teak',x-.035,27.98,1.88,x+.035,30.545,1.91)
for x,y in [(1.73,25.89),(4.69,29.76)]:
    site_disk('Feeder','clay',x,y,-.42,.204,.083)
    site_disk('Feeder','sand',x,y,-.337,.162,.018)
# A low keyboard, a guitar and reading seat share the north window bay.
F('Piano','walnut',0,4.72,1.62,1.44,.48,.245,.606)
for x in (4.74,6.085):F('Piano','walnut',0,x,1.65,.05,.426,.61)
F('Piano','night',0,4.764,1.64,1.35,.215,.11,.824)
for i in range(36):
    x=4.78+i*.0365
    F('Piano keys','pearl',0,x,1.627,.034,.211,.019,.934)
    if i%7 in (0,1,3,4,5):F('Piano keys','black',0,x+.026,1.70,.018,.138,.029,.952)
F('Piano bench','teak',0,5.10,.986,.66,.35,.09,.396)
for x in (5.14,5.665):F('Piano bench','metal',0,x,1.02,.044,.28,.397)
for h,w,d in [(.28,.399,.38),(.52,.302,.275)]:
    roundel('Guitar','copper',0,6.407,1.965,w,.14,d,h-d/2,'ball')
roundel('Guitar','night',0,6.407,1.902,.112,.025,.114,.412,'ball')
F('Guitar','walnut',0,6.373,1.893,.068,.061,.56,.54)
F('Guitar','teak',0,6.359,1.894,.096,.064,.16,1.08)
for i in range(5):
    F('Guitar strings','ash',0,6.383+.011*i,1.877,.003,.005,.87,.28)
# Economical repeated shutter widths and a short, direct extractor route to the west wall.
for i in range(6):
    x=.83+i*.573
    F('Cupboard','oak',0,x,10.65,.561,.02,.75,.095)
    F('Pull bar','bronze',0,x+.178,10.625,.22,.026,.018,.768)
for i in range(3):
    y=8.61+i*.672
    F('Cupboard','oak',0,.82,y,.02,.66,.75,.095)
    F('Pull bar','bronze',0,.84,y+.2,.026,.25,.018,.768)
F('Extractor','metal',0,.205,8.669,.60,.93,.114,1.76)
F('Extractor duct','metal',0,.206,8.946,.31,.37,.79,1.872)
F('Extractor light','glow',0,.684,8.782,.06,.71,.025,1.74)
F('Faucet','metal',0,1.93,10.99,.046,.184,.047,1.16)
for l,x,y in [(0,2.2,2.31),(0,9.48,2.15),(1,2.31,2.1),(1,9.35,9.78),(1,3.08,8.54)]:
    roundel('Ceiling fan','metal',l,x,y,.038,.038,.283,2.817)
    roundel('Ceiling fan','walnut',l,x,y,.23,.23,.11,2.737)
    for a in (0,120,240):
        F('Fan blade','teak',l,x+.34*cos(radians(a))-.267,y+.34*sin(radians(a))-.055,.534,.11,.021,2.774,a=a)
# Guards across low upper-level window panels. Awning vents sit over the lower fixed panes.
for x,y,w,d in [(8.01,11.28,3,.03),(4.97,11.28,1.91,.03),(.216,7.4,.03,2.1),(7.93,.203,3.15,.03),(11.56,1.35,.03,2.02),(11.56,9.65,.03,1.47)]:
    B('Window guard','glass',1,'rail',x,y,3.62,x+w,y+d,4.48)
    B('Guard cap','metal',1,'rail',x,y,4.48,x+w,y+d,4.50)
for w in walls:
    x,y=w['a']
    for o in w['openings']:
        if o['kind']!='window' or o['h']<1.3:continue
        t=o['start'];b=t+o['w'];z=w['level']*3.3+o['sill']+o['h']-.43
        if w['b'][1]==y:
            B('Vent rail','metal',w['level'],'window',x+t,y-.037,z,x+b,y+.037,z+.032)
        else:
            B('Vent rail','metal',w['level'],'window',x-.037,y+t,z,x+.037,y+b,z+.032)
