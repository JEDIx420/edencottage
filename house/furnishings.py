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
