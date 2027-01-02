# Furniture coordinates use the top-left corner in plan and a local z datum.
def F(g,m,l,x,y,w,d,h,z=0,n=None,k='box',a=0):
    z+=3.3*l
    B(n or g,m,l,'furniture',x,y,z,x+w,y+d,z+h,a,k,g)
def roundel(g,m,l,x,y,w,d,h,z=0,k='cyl'):F(g,m,l,x-w/2,y-d/2,w,d,h,z,k=k)
def unit(g,l,x,y,w,d,h=2.32):
    F(g,'walnut',l,x,y,w,d,h)
    cells=max(1,round(max(w,d)/.55))
    for i in range(cells):
        if w>d:
            t=w/cells
            F(g,'oak',l,x+i*t+.01,y-.015,t-.02,.04,h-.06,.03)
            F(g,'metal',l,x+i*t+.074,y-.035,.015,.025,.55,.75)
        else:
            t=d/cells
            F(g,'oak',l,x-.015,y+i*t+.01,.035,t-.02,h-.06,.03)
def bed(l,x,y,flip=False):
    g='Bed';F(g,'sand',l,x-.02 if not flip else x-.22,y-.23,2.32,2.23,.022)
    F(g,'walnut',l,x,y,2.07,1.84,.26,.03)
    F(g,'pearl',l,x+.032,y+.02,2,1.8,.23,.29)
    F(g,'linen',l,x+.06 if flip else x+.58,y-.02,1.45,1.88,.105,.52)
    F(g,'sage' if l else 'clay',l,x+.27 if flip else x+1.44,y-.035,.39,1.91,.045,.622)
    F(g,'teak',l,x+2.02 if flip else x,y-.12,.10,2.08,1.08)
    for a in [.115,1.00]:
        F(g,'pearl',l,x+1.56 if flip else x+.13,y+a,.42,.735,.128,.518)
    u=x+1.78 if flip else x+.32
    F('Nightstand','teak',l,u-.22,y-.53,.44,.43,.48)
    roundel('Lamp','bronze',l,u,y-.32,.093,.093,.24,.48)
    roundel('Lamp','glow',l,u,y-.32,.245,.245,.22,.69)
def sofa(l,x,y,w,d,back,m='linen',z=0):
    g='Sofa';F(g,'walnut',l,x+.05,y+.05,w-.1,d-.1,.14,.03+z)
    F(g,m,l,x,y,w,d,.23,.15+z)
    along=back in ('N','S')
    if along:
        F(g,m,l,x,y if back=='N' else y+d-.19,w,.19,.57,.33+z)
        for u in [x,x+w-.14]:F(g,m,l,u,y,.14,d,.30,.34+z)
    else:
        F(g,m,l,x if back=='W' else x+w-.18,y,.18,d,.57,.33+z)
        for v in [y,y+d-.14]:F(g,m,l,x,v,w,.14,.30,.34+z)
    count=round((w if along else d)/.77)
    for i in range(max(1,count)):
        if along:F(g,m,l,x+.16+(w-.3)*i/count,y+.2 if back=='N' else y+.02,(w-.3)/count-.022,d-.22,.116,.38+z)
        else:F(g,m,l,x+.2 if back=='W' else x+.02,y+.16+(d-.3)*i/count,w-.22,(d-.3)/count-.022,.116,.38+z)
    for i in (0,1):
        xx=x+(.35+i*(w-.7) if along else (.32 if back=='W' else w-.32))
        yy=y+(.32 if back=='N' else d-.32) if along else y+.34+i*(d-.68)
        roundel(g,'rust' if i else 'sage',l,xx,yy,.43,.26,.40,z+.48,'ball')
def low(l,x,y,z=0):
    roundel('Coffee table','walnut',l,x,y,.38,.38,.34,z)
    roundel('Coffee table','oak',l,x,y,.94,.94,.067,z+.34)
    F('Book','blue',l,x-.21,y-.15,.25,.34,.04,.407+z,a=18)
    roundel('Vase','clay',l,x+.216,y+.05,.14,.14,.194,z+.408,'ball')
def chair(l,x,y,side):
    for u in (-.18,.18):
        for v in (-.18,.18):F('Chair','walnut',l,x+u-.018,y+v-.018,.036,.036,.45)
    F('Chair','sage',l,x-.226,y-.225,.452,.45,.08,.439)
    if side in ('E','W'):F('Chair','teak',l,x+(.182 if side=='E' else -.231),y-.23,.05,.46,.419,.464)
    else:F('Chair','teak',l,x-.23,y+(.18 if side=='S' else -.232),.46,.05,.419,.464)
def toilet(l,x,y):
    F('WC','pearl',l,x-.2,y-.135,.40,.14,.74)
    roundel('WC','pearl',l,x,y-.385,.374,.49,.395)
    roundel('WC','white',l,x,y-.38,.397,.52,.05,.393)
def basin(l,x,y):
    F('Washbasin','oak',l,x,y,.615,.43,.65,.14)
    F('Washbasin','marble',l,x-.015,y-.02,.65,.476,.04,.79)
    roundel('Washbasin','pearl',l,x+.31,y+.185,.438,.325,.109,.834)
    F('Washbasin','metal',l,x+.30,y+.375,.03,.03,.211,.828)
    F('Mirror','glass',l,x,y+.426,.615,.02,.88,1.082)
def shower(l,x,y,d):
    F('Shower tray','tile',l,x,y,.82,d,.031)
    F('Shower screen','glass',l,x+.804,y+d-.83,.02,.83,2.08,.035)
    F('Shower rail','metal',l,x+.785,y+d-.83,.04,.83,.038,2.1)
    F('Shower','metal',l,x+.39,y+d-.06,.028,.03,1.48,.70)
    roundel('Shower','metal',l,x+.39,y+d-.21,.24,.24,.04,2.18)
def pendant(l,x,y,z=2.14):
    roundel('Pendant','metal',l,x,y,.017,.017,3.1-z,z)
    roundel('Pendant','bronze',l,x,y,.41,.41,.19,z-.085,'ball')
    roundel('Pendant','glow',l,x,y,.27,.27,.085,z-.1)
for L in [0,1]:
    if L==0:
        bed(L,7.49,.94)
        unit('Wardrobe',L,8.83,3.55,1.48,.54)
    shower(L,9.436,4.298,1.76)
    toilet(L,10.657,6.06)
    basin(L,10.943,5.619)
    # West common / NW ensuite. WC and basin on south, shower along west or east.
    if L==0:
        shower(L,.215,4.299,1.74)
        toilet(L,1.39,6.056)
        basin(L,1.624,5.616)
    else:
        F('Shower tray','tile',L,1.44,4.3,.814,1.75,.03)
        F('Shower screen','glass',L,1.434,5.22,.02,.83,2.05,.03)
        roundel('Shower','metal',L,1.85,5.79,.24,.24,.044,2.18)
        toilet(L,1.053,6.06);basin(L,.24,5.62)
    if L==0:F('Bed art','sage',L,7.455,1.47,.032,1.15,.7,1.37)
    if L==0:F('Art accent','sand',L,7.487,1.65,.019,.3,.49,1.462)
# Ground
F('Rug','sand',0,.67,1.01,2.15,2.36,.025)
sofa(0,.48,.67,2.36,.87,'N')
sofa(0,.41,1.69,.88,1.72,'W','sage')
low(0,2.02,2.40,.025)
F('Low console','teak',0,.39,3.74,1.87,.36,.44)
F('Living display','night',0,.53,4.048,1.57,.055,.912,.90)
F('Living display','screen',0,.575,4.04,1.484,.011,.817,.952)
# A north reading seat, beyond the main circulation route.
F('Window seat','oak',0,6.67,.43,.608,1.53,.35)
F('Window seat','sage',0,6.66,.43,.62,1.53,.112,.35)
F('Window seat','sand',0,7.13,.43,.15,1.53,.39,.462)
roundel('Window cushion','rust',0,6.98,1.65,.29,.35,.29,.47,'ball')
# A flush stone inset defines the east foyer. No furniture intrudes into the hall.
B('Foyer stone','sand',0,'detail',9.43,6.235,.001,11.59,8.19,.005)
B('Foyer inlay','marble',0,'detail',9.50,6.305,.005,11.52,8.12,.007)
for x in [9.87,10.51,11.15]:
    roundel('Recessed light','glow',0,x,7.22,.102,.102,.018,3.079)
# Kitchen faces south. Counter below full garden window. Utility with separate washer and worktop.
for x,y,w,d in [(.21,8.58,.61,2.71),(.82,10.67,3.48,.62)]:
    F('Kitchen counter','teak',0,x,y,w,d,.87)
    F('Kitchen counter','marble',0,x-.015,y-.013,w+.03,d+.026,.063,.87)
F('Sink','metal',0,1.49,10.765,.89,.395,.018,.94)
F('Tap','black',0,1.93,11.16,.046,.041,.255,.93)
F('Hob','night',0,.25,8.71,.53,.85,.025,.94)
for x in (.4,.62):
    for y in (8.93,9.30):roundel('Burner','stone',0,x,y,.175,.175,.019,.958)
F('Fridge','metal',0,2.47,6.26,.79,.71,2.06)
F('Fridge','ash',0,2.47,6.96,.79,.042,1.4,.66)
F('Utility counter','ash',0,.216,6.27,.61,2.1,.81)
F('Utility counter','marble',0,.206,6.27,.63,2.1,.08,.81)
F('Washer','pearl',0,.85,7.73,.66,.63,.9)
# Six seats, with both table ends kept clear for the kitchen and foyer routes.
F('Dining table','teak',0,5.96,8.68,1.98,.92,.065,.716)
for x in [6.08,7.76]:
    for y in [8.81,9.43]:F('Dining table','walnut',0,x,y,.065,.065,.716)
for x in [6.31,6.95,7.59]:
    for y,s in [(8.40,'N'),(9.88,'S')]:chair(0,x,y,s)
    pendant(0,x,9.14,2.19)
roundel('Centrepiece','clay',0,6.95,9.14,.24,.24,.25,.782,'ball')
F('Garden rug','sand',0,9.35,8.39,1.85,1.75,.018)
sofa(0,10.50,8.35,.83,1.84,'E','sage')
roundel('Tea table','walnut',0,9.72,9.26,.22,.22,.43)
roundel('Tea table','marble',0,9.72,9.26,.58,.58,.046,.43)
F('Book','rust',0,9.62,9.14,.19,.25,.025,.482,a=13)
# First
bed(1,2.13,.94,True)
unit('Wardrobe',1,1.41,3.56,1.53,.53)
F('Rug','sage',1,1.08,6.98,2.89,2.38,.018)
sofa(1,.76,6.51,2.91,.86,'N','linen')
sofa(1,.48,7.47,.86,1.72,'W')
low(1,2.56,8.23,.026)
unit('Library',1,6.91,8.54,.339,2.45,2.18)
F('Reading bench','sage',1,4.99,10.54,1.68,.648,.43)
# Bedroom 3 opens to the orchard. Keep the south glass and bath approach clear.
bed(1,7.48,8.95)
unit('Wardrobe',1,11.03,8.27,.54,1.30)
F('Bed art','teak',1,7.43,9.12,.04,1.41,.84,1.26)
F('Bed art','sage',1,7.47,9.15,.012,1.35,.78,1.29)
for i in range(7):
    F('Art accent','sand' if i%2 else 'clay',1,7.482,9.22+i*.18,.006,.142,.15+.47*sin(pi*i/6),1.35)
# Dual-use study with blind pockets to both sides and a clear route behind the seats.
F('Projector screen','black',1,7.448,.70,.05,2.24,1.37,.80)
F('Projector screen','screen',1,7.499,.75,.015,2.14,1.27,.85)
F('AV unit','walnut',1,7.46,.66,.37,2.35,.35)
F('Media rug','greige',1,8.16,1.54,2.4,1.56,.018)
sofa(1,10.46,1.33,.84,1.89,'E','blue')
F('Work desk','oak',1,8.20,.28,1.76,.58,.062,.74)
for x in [8.26,9.84]:F('Work desk','walnut',1,x,.32,.066,.49,.74)
F('Monitor','metal',1,9.02,.41,.10,.09,.16,.802)
F('Monitor','night',1,8.69,.4,.76,.06,.45,.95)
F('Monitor','blue',1,8.712,.46,.716,.01,.41,.97)
F('Keyboard','stone',1,8.86,.64,.42,.13,.023,.802)
chair(1,9.07,1.14,'S')
F('Blackout blind','linen',1,7.89,.21,3.26,.14,.17,2.65)
F('Blackout blind','linen',1,11.44,1.29,.15,2.12,.17,2.65)
F('Projector','pearl',1,10.58,1.65,.29,.37,.14,2.66)
roundel('Ceiling mount','metal',1,10.72,1.84,.07,.07,.30,2.8)
F('Shower tray','tile',1,10.754,6.24,.83,1.805,.031)
F('Shower screen','glass',1,10.75,6.235,.018,.97,2.12,.03)
roundel('Shower','metal',1,11.12,6.54,.245,.24,.03,2.2)
F('Washbasin','marble',1,9.464,6.245,.58,.43,.9)
roundel('Washbasin','pearl',1,9.74,6.44,.485,.355,.118,.9)
F('WC','pearl',1,10.19,6.235,.4,.15,.79)
roundel('WC','pearl',1,10.39,6.65,.40,.53,.423)
# Roof
sofa(2,.87,1.89,2.66,.92,'N','linen',.055)
sofa(2,.81,3,.83,1.86,'W','sage',.055)
low(2,2.54,3.87,.055)
roundel('Cafe table','teak',2,9.55,4.24,1.05,1.05,.065,.726)
roundel('Cafe table','metal',2,9.55,4.24,.16,.16,.73)
for x,s in [(8.8,'W'),(10.3,'E')]:chair(2,x,4.24,s)
