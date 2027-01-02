"""Vincy joinery and hardware. Executed in vincy.py's design context."""

def bay(l,x,w):
    # Recess the glazing into a timber box beyond the previous wall line.
    # Retain the opening and jambs in the wall schedule for route planning.
    edge=14.10 if l else .10
    sign=1 if l else -1
    glass=edge+sign*.61
    for o in objects:
        if o['level']!=l or not o.get('center'):continue
        u,v,z=o['center']
        if abs(v-edge)>.001 or not x<u<x+w:continue
        if o['name'] in ['Reveal','Transom','Glazing','Mullion','Track']:
            o['center'][1]=glass
        if o['name']=='Sill wall':
            o['size'][2]=.31
            o['center'][2]=l*3.3+.155
    y=min(edge-sign*.11,edge+sign*.65)
    for u in (x,x+w-.085):
        F('Bay cheek','oak',l,u,y,.085,.76,2.60,.12)
    for z,h in ((.04,.25),(2.60,.12)):
        F('Bay box','teak',l,x,y,w,.76,h,z)
    F('Window backing','oak',l,x,glass-.03,w,.06,.276,.29)
    F('Bay light','glow',l,x+.09,edge-.012,w-.18,.024,.014,2.584)
    if l:F('Fixed pane rail','metal',l,x,glass-.025,w,.049,.036,1.09)
    inch=ft/12
    depth=21*inch
    height=18.5*inch
    y=13.85 if l else .35-depth
    F('Window seat','walnut',l,x+.079,y,w-.158,depth,height-.114)
    F('Seat pad','sage',l,x+.085,y,w-.17,depth,.114,height-.114)
    for i in range(4):
        u=x+.085+i*(w-.17)/4
        v=y-.02 if l else y+depth
        F('Linen drawer','oak',l,u,v,(w-.17)/4-.008,.02,.283,.046)
        F('Flush pull','brass',l,u+.207,v-.004 if l else v+.018,.20,.006,.012,.283)
    for i,m in enumerate(['linen','sage','fabric']):
        u=x+(.32 if not i else w-.35-(i-1)*.37)
        roundel('Cushion',m,l,u,y+(.425 if l else .09),.435,.23,.38,height,'ball')
    for j in range(3):
        F('Recess lining','oak',l,x+.09,min(y,glass),w-.18,abs(y-glass)+.01,.013,.332-j*.015)

def study(l,x,y,east=False):
    # Work surface 45 x 22 inches, open underneath a floating 3-drawer pedestal.
    w=3.75*ft
    d=22*ft/12
    def put(name,m,u,v,a,b,h,z):
        if east:F(name,m,l,x+d-v-b,y+u,b,a,h,z)
        else:F(name,m,l,x+u,y+d-v-b,a,b,h,z)
    put('Study desk','oak',0,0,w,d,.055,.724)
    put('Drawer body','walnut',.008,.015,.328,d-.025,.576,.148)
    for i in range(3):
        put('Study drawer','cashmere',.011,d-.013,.324,.023,.18,.155+i*.188)
        put('Pull bar','brass',.103,d+.011,.129,.015,.014,.298+i*.188)
    for z in (1.40,1.86):
        put('Study shelf','oak',.01,0,w-.02,.235,.042,z)
        for i in range(5):
            put('Book',('shale','linen','olive','sand','walnut')[i],.107+i*.062,.023,.054,.174,.16+.038*(i%3),z+.042)
    put('Reading light','glow',.105,.15,.88,.021,.013,1.387)
    put('Desk pad','olive',.425,.12,.60,.374,.012,.783)
    put('Notebook','cream',.562,.162,.31,.214,.023,.796)
    put('Desk socket','metal',.87,.003,.18,.016,.088,.914)
    if east:chair(l,x-.331,y+.72,'W')
    else:chair(l,x+.72,y-.331,'N')

def workstations():
    study(0,4.40-22*ft/12,1.69,True)
    study(1,2.72,5.72-22*ft/12)
    study(1,bath3_east-22*ft/12,9.87,True)
    start=len(objects)
    # North storage substitutes for the old AV plinth. A retractable
    # projector screen drops in front of the closed doors during cinema use.
    d=1.5*ft
    F('Office storage','walnut',1,8.05,sy,3.55,d,3.10)
    for i in range(6):
        x=8.056+i*(3.55/6)
        for z,h in ((.01,2.32),(2.342,.75)):
            F('Cabinet leaf','cashmere',1,x,sy+d-.002,.578,.008,h,z)
        F('Pull bar','walnut',1,x+.51,sy+d+.006,.015,.012,.53,.98)
    F('Roller case','cream',1,8.48,6.36,2.73,.133,.139,2.897)
    F('Projector screen','night',1,8.57,6.408,2.54,.035,2.19,.72)
    F('Projector screen','screen',1,8.61,6.445,2.46,.01,1.384,.802)
    F('Projector','pearl',1,9.55,9.31,.296,.284,.16,2.84)
    # Reorient the cinema and 3.55 m of full-height cabinetry onto the
    # west wall, clear of both air paths. The high window lights the desks.
    for o in objects[start:]:
        c,d=o['center'],o['size']
        c[0],c[1]=office_west+c[1]-sy,13.25-(c[0]-8.05)
        d[0],d[1]=d[1],d[0]
        if o['name']=='Projector':c[0]=9.39
    start=len(objects)
    # Two 5 ft bays and a shared low divider. Maintain 40 in behind each
    # worktop to the clear circulation aisle on its east side.
    S['workBays']=[]
    for i in range(2):
        y=7.76+1.56*i
        cy=y+.762
        S['workBays'].append([8.75,y,8.75+40*ft/12,y+5*ft])
        F('Work desk','oak',1,8.05,y,.70,5*ft,.055,.73)
        F('Cable tray','metal',1,8.167,y+.03,.136,1.46,.081,.61)
        F('Cable chase','metal',1,8.079,y+.10,.047,.054,.645,.032)
        F('Grommet','bronze',1,8.19,cy-.05,.072,.10,.01,.785)
        F('Desk socket','metal',1,8.054,y+.14,.026,.26,.11,.91)
        for j in range(3):F('Outlet','ivory',1,8.08,y+.157+.08*j,.005,.052,.06,.93)
        for yy in [y+.015,y+1.46]:F('Desk support','walnut',1,8.10,yy,.59,.04,.73)
        F('Monitor','metal',1,8.28,cy-.048,.082,.096,.25,.785)
        F('Monitor','metal',1,8.27,cy-.446,.048,.892,.502,.954)
        F('Monitor','screen',1,8.318,cy-.42,.012,.84,.45,.978)
        F('Keyboard','night',1,8.54,cy-.214,.142,.428,.02,.792)
        roundel('Mouse','ash',1,8.62,cy+.34,.118,.074,.046,.794,'ball')
        roundel('Desk chair','metal',1,8.99,cy,.084,.084,.42)
        for a in range(0,360,72):
            t=a*pi/180
            F('Castor leg','metal',1,8.99+.13*cos(t)-.14,cy+.13*sin(t)-.018,.28,.036,.042,.066,a=a)
            roundel('Castor','night',1,8.99+.26*cos(t),cy+.26*sin(t),.062,.065,.066)
        F('Desk chair','shale',1,8.74,cy-.265,.507,.53,.105,.416)
        F('Desk chair','olive',1,9.205,cy-.244,.084,.488,.695,.5)
        for k in [-.26,.26]:F('Arm rest','walnut',1,8.888,cy+k-.018,.34,.036,.064,.678)
    F('Desk divider','sage',1,8.05,9.288,.69,.031,.53,.786)
    F('Desk divider','teak',1,8.05,9.288,.69,.031,.034,1.316)

    for o in objects[start:]:
        c=o['center']
        c[0],c[1]=9.9-(c[0]-8.05),c[1]+.88
        o['angle']=-o['angle']
    S['workBays']=[[9.90-(u-8.05),y+.88,9.90-(x-8.05),v+.88] for x,y,u,v in S['workBays']]

def instrument(x,small=False):
    # Shaped bodies, fretboards, individual tuners and padded wall yokes.
    s=.66 if small else 1
    z=1.45 if small else 1.22
    y=2.916
    m='teak' if small else 'walnut' if x<5.22 else 'ochre'
    F('Hanger','metal',0,x-.045,2.79,.09,.134,.052,z+.761*s)
    for h,w in ((.166,.352),(.35,.268)):
        roundel('Ukulele' if small else 'Guitar',m,0,x,y,w*s,.122*s,.333*s,z+(h-.157)*s,'ball')
    F('Fretboard','walnut',0,x-.027*s,y+.018*s,.054*s,.04*s,.51*s,z+.39*s)
    F('Headstock','teak',0,x-.042*s,y+.016*s,.084*s,.039*s,.159*s,z+.873*s)
    F('Bridge','black',0,x-.067*s,y+.055*s,.134*s,.018*s,.034*s,z+.139*s)
    roundel('Sound hole','night',0,x,y+.058*s,.096*s,.014*s,.096*s,z+.253*s,'ball')
    for j in range(3):
        F('Tuning pegs','brass',0,x-.059*s,y+.034*s,.118*s,.024*s,.015*s,z+(.892+.047*j)*s)
        F('Strings','cream',0,x+(.012*j-.012)*s,y+.068*s,.002,.003,.78*s,z+.158*s)
    F('Ukulele mount' if small else 'Guitar mount','metal',0,x-.05,2.797,.1,.037,.108,z+.72*s)

def living_and_music():
    start=len(objects)
    for o in original['objects']:
        if o['name'] in ('Piano','Piano keys','Piano bench'):
            o['center'][0]+=.07
            o['center'][1]=4.93-o['center'][1]
            objects.append(o)
    F('Music backing','oak',0,4.559,2.7884,2.181,.021,1.55,1.06)
    F('Display light','glow',0,4.60,2.828,2.08,.023,.018,2.617)
    for x in [4.773,5.176,5.579,5.982]:instrument(x)
    for x in [6.319,6.594]:instrument(x,True)
    F('Amplifier','night',0,6.246,2.855,.47,.334,.575,.035)
    F('Speaker grille','shale',0,6.262,3.19,.44,.013,.403,.063)
    for j in range(6):roundel('Amp dial','brass',0,6.291+.074*j,3.204,.036,.026,.037,.523,'ball')
    F('Amp socket','metal',0,6.344,2.79,.237,.044,.123,.737)
    for x in [6.373,6.481]:F('Outlet','cream',0,x,2.833,.071,.01,.08,.757)
    F('Cable chase','walnut',0,6.434,2.79,.045,.045,.633,.108)
    relocate(start,0,-1.25)
    for l in (0,1):
        F('Rug','sand',l,7.14 if l==0 else 6.1,.04,2.40 if l==0 else 3.02,3.56,.018)
        pot(9.43,-1.34,l*3.30,l,.38)
    start=len(objects)
    # Low timber-framed sectional with a woven arm at the end of the chaise.
    F('Sofa','walnut',0,10.37,1.27,1.00,3.53,.234,.067)
    F('Sofa','teak',0,9.49,3.88,.90,.92,.234,.067)
    F('Sofa','teak',0,11.28,1.27,.10,3.53,.62,.248)
    for j in range(4):
        y=1.35+j*.85
        x=9.5 if j==3 else 10.39
        F('Sofa','fabric',0,x,y,11.11-x,.83,.195,.298)
        F('Sofa','cashmere',0,11.048,y,.227,.824,.497,.465)
    for y in [1.258,4.757]:
        F('Sofa','walnut',0,10.36,y,.99,.06,.064,.715)
        for i in range(16):F('Rattan','oak',0,10.37+i*.063,y,.019,.043,.447,.284)
    for y,m in [(1.76,'sage'),(2.04,'linen'),(3.89,'olive'),(4.32,'linen')]:
        roundel('Cushion',m,0,10.961,y,.246,.492,.456,.478,'ball')
    # Small pedestal keeps a continuous route from the hall to the north slider.
    roundel('Coffee table','walnut',0,9.90,2.73,.24,.24,.34,.017)
    roundel('Coffee table','oak',0,9.90,2.73,.48,.48,.067,.357)
    roundel('Vase','clay',0,9.91,2.70,.14,.14,.194,.425,'ball')
    relocate(start,-1.70,-1.21)
    start=len(objects)
    F('Media wall','cashmere',0,6.75,.817,.102,2.86,3.1)
    F('Low console','walnut',0,6.852,.928,.362,2.64,.33,.235)
    for i in range(4):
        F('Floating drawer','teak',0,7.211,.939+i*.656,.022,.642,.302,.249)
    F('Backlight','glow',0,6.86,1.283,.017,1.925,1.136,.855)
    F('Console light','glow',0,6.994,1.01,.024,2.50,.01,.229)
    for i in range(3):
        roundel('Vessel',['olive','cream','shale'][i],0,7.019,1.066+.175*i,.111,.111,.191-.035*i,.566)
    F('Living display','night',0,6.878,1.313,.065,1.866,1.078,.885)
    F('Living display','screen',0,6.942,1.343,.012,1.806,1.018,.914)
    relocate(start,-.21,-2.18)
    # Clear, uninterrupted west projection surface, open to the north windows.
    F('Projection wall','ceiling',1,master_east+.15,.36,.016,3.214,2.65,.22)
    start=len(objects)
    F('Projector','cream',1,8.72,1.793,.352,.361,.172,2.852)
    sofa(1,9.76,1.09,.904,3.13,'E','linen')
    sofa(1,7.82,4.18,1.78,.78,'S','sage')
    low(1,8.14,2.65,.02)
    relocate(start,-1.04,-.82)
    # Flush full-height carcass with open shelves and closed upper cupboards.
    F('Library','walnut',1,5.22,5.665,1.43,.055,3.10)
    for x in [5.22,6.606]:F('Library','oak',1,x,5.328,.044,.392,3.1)
    for i in range(6):
        F('Library','oak',1,5.234,5.33,1.402,.372,.041,.109+i*.39)
        if i==5:break
        for j in range(12):
            F('Books',rng.choice(['cream','walnut','sage','blue','sand']),1,5.297+j*.105,5.36,.093,.252,rng.uniform(.22,.332),.15+i*.39)
    for j in range(2):F('Library doors','cashmere',1,5.269+j*.666,5.322,.66,.35,.999,2.101)

def storage():
    start=len(objects)
    # The former empty corner connects the return to the utility wall.
    # The appliance garage opens to the east, clear of the utility passage.
    F('Appliance garage','teak',0,.21,kitchen_north,.832,work_north-kitchen_north,.861)
    F('Extra worktop','marble',0,.21,kitchen_north,.84,work_north-kitchen_north,.057,.861)
    for j in range(3):
        F('Kitchen drawer','cashmere',0,1.043,8.67,.018,.991,.237,.092+j*.25)
    F('Appliance back','limestone',0,.20,kitchen_north,.055,1.055,.70,.918)
    F('Coffee maker','metal',0,.436,9.066,.374,.33,.393,.927)
    F('Coffee panel','night',0,.804,9.084,.02,.294,.212,1.06)
    F('Cup ledge','teak',0,.812,9.088,.12,.285,.018,.94)
    roundel('Coffee cup','cream',0,.871,9.215,.077,.077,.087,.968)
    F('Counter light','glow',0,.571,8.705,.023,.936,.018,1.548)
    for i in range(4):
        y=kitchen_north+i*.427
        F('Kitchen upper','cashmere',0,.203,y,.428,.418,1.524,1.576)
    for j in range(2):
        x=.217+j*.472
        F('Kitchen upper','cashmere',0,x,11.917,.462,.383,1.52,1.58)
    # Bridge over the south and west glazing without losing the daylight.
    F('Window pelmet','oak',0,1.016,11.95,1.36,.34,.368,2.732)
    F('Window pelmet','oak',0,.214,10.345,.336,1.138,.37,2.73)
    for x in (2.351,3.596):F('Kitchen upper','cashmere',0,x,11.954,.19,.33,1.52,1.58)
    F('Hood surround','cashmere',0,2.545,11.924,1.043,.372,1.149,1.951)
    # Above the fridge, pantry, ovens and broom press. Every cabinet touches
    # the ceiling through either its own sides or the closed loft above.
    for x,y,w,d,z in [(2.99,8.66,.66,.662,2.58),(3.66,8.66,.78,.69,2.58),
                        (3.79,11.69,.65,.61,2.58),(2.27,7.48,.56,.99,2.53)]:
        F('Closed loft','cashmere',0,x,y,w,d,3.10-z,z)
    for j in range(3):
        F('Utility loft','cashmere',0,.25+j*.59,5.4,.58,.36,.43,2.67)
    F('Utility upper','cashmere',0,2.49,6.438,.35,1.031,1.464,1.636)
    F('Task light','glow',0,2.54,6.564,.031,.762,.015,1.615)
    for o in objects[start:]:
        if o['center'][1]>=8.6 and o['name'] not in ('Appliance garage','Extra worktop','Kitchen upper','Appliance back'):
            o['center'][1]+=1.70
        elif o['name']=='Kitchen upper' and o['size'][1]<.40:
            o['center'][1]+=1.70
    start=len(objects)
    # Fit into the back of the WC wall. Only the recessed tea ledge is open.
    F('Crockery storage','walnut',0,10.20,10.39,.03,1.91,3.1)
    for j in range(4):
        y=10.395+j*.475
        for z,h in ((.012,.869),(1.57,1.52)):
            F('Crockery front','cashmere',0,9.80,y,.412,.467,h,z)
        F('Crockery liner','oak',0,10.18,y,.022,.473,.69,.882)
    F('Tea ledge','marble',0,9.792,10.39,.417,1.909,.047,.881)
    F('Niche light','glow',0,9.879,10.453,.017,1.776,.013,1.557)
    for j in range(3):
        roundel('Ceramic jar',['shale','linen','sage'][j],0,10.012,11.50+j*.203,.158,.158,.17+j*.04,.931)
        roundel('Teak lid','oak',0,10.012,11.50+j*.203,.161,.161,.024,1.101+j*.04)
    pot(10.01,10.724,.93,0,.182,.122)

    relocate(start,-1.70,1.70)
    plants[-1]['x']-=1.70
    plants[-1]['y']+=1.70

def bath_finishes():
    for o in objects:
        if o['name']=='Floor slab':o['mat']='porcelain'
    S['materials']['porcelain']='#F4EBD9'
    for o in objects:
        if o['name']=='Mirror':o['mat']='mirror'
        if o['name']=='Washbasin' and o['mat']=='oak':
            o['mat']='teak'
            o['center'][2]+=.067
            o['size'][2]-=.134
        if o['name'] in ('Mixer','Shower','Shower rail'):o['mat']='bronze'
    # Warm stone, floating vanities, slim backlit mirrors and glass shower screens.
    for l,x,y,w,d in [(0,4.55,.20,6*ft,8*ft),(1,bed3_east+.15,14-8*ft,6*ft,8*ft),
                       (1,.20,sy,8*ft,6*ft),(0,wc_x,wc_y,4*ft,6*ft),(1,wc_x,wc_y,4*ft,6*ft)]:
        start=len(objects)
        F('Bath floor','limestone',l,x,y,w,d,.014)
        F('Light cove','glow',l,x+.032,y+.03,w-.064,.021,.023,3.044)
        F('Light cove','glow',l,x+w-.045,y+.051,.019,d-.082,.023,3.044)
        if w>2:
            F('Stone lining','limestone',l,x,y+d-.017,w,.016,3.077)
            F('Shower shelf','oak',l,.244,y+d-.147,.321,.13,.038,1.24)
            F('Niche light','glow',l,.25,y+d-.04,.31,.021,.015,1.571)
        elif w>1.5:
            F('Stone lining','limestone',l,x+w-.016,y,.016,d,3.077)
            F('Stone lining','limestone',l,x,y+d-.015,w,.015,3.077)
            F('Shower shelf','oak',l,x+.45,y+d-.141,.724,.121,.04,1.28)
            F('Niche light','glow',l,x+.45,y+d-.043,.72,.02,.013,1.602)
            for j in range(3):roundel('Soap','cream' if j else 'olive',l,x+.53+.11*j,y+d-.086,.069,.067,.167+.021*j,1.322)
        else:
            F('Stone lining','limestone',l,9.886,y,.014,d,3.077)
        if l==0 and w>1.50:mirror_bath(start)
    for o in [o for o in objects if o['name']=='Mirror']:
        x,y,z=o['center'];w,d,h=o['size'];l=o['level']
        for side in [-1,1]:
            u=x+side*(w/2+.012) if w>d else x-.015
            v=y+side*(d/2+.012) if w<d else y-.015
            B('Vanity light','glow',l,'detail',u-.007,v-.007,z-h/2,u+.007,v+.007,z+h/2)
        if w>d:F('Vanity shelf','oak',l,x-w/2,y-.373,w,.37,.034,.141)
        else:F('Vanity shelf','oak',l,x-.275,y-d/2,.269,d,.033,.141)

def door_hardware():
    # Hinge each leaf and all its hardware on one shared axis. Keep reveals
    # and transoms fixed in Walk, including when the leaf is open.
    for wall in walls:
        l=wall['level']
        x,y=wall['a'];horizontal=y==wall['b'][1]
        for op in wall['openings']:
            if op['kind']!='door':continue
            a=op['start'];b=a+op['w']
            end=op['hinge']=='end'
            hinge=b-.05 if end else a+.05
            turn=op['swing']*(-1 if horizontal else 1)*(-1 if end else 1)
            def point(t):
                return [x+t,y] if horizontal else [x,y+t]
            A,Bp=point(a),point(b)
            name=('Drying security door' if x==.1 else 'Utility door' if abs(y-(kitchen_north-.075))<.001
                  else 'Front door' if l==0 and x==8.06 else 'Internal door')
            index=len(S['portals'])
            S['portals'].append(dict(level=l,name=name,pivot=point(hinge),turn=turn,span=A+Bp))
            for o in objects:
                if o['level']!=l or o['category']!='door':continue
                u,v,z=o['center']
                if not A[0]-.001<=u<=Bp[0]+.001 or not A[1]-.001<=v<=Bp[1]+.001:continue
                if o['name'] in ('Transom','Reveal'):o['category']='detail'
                else:
                    o['hinge']=index
                    if o['name']=='Door leaf':o['mat']='teak'
            start=len(objects)
            if name=='Front door':
                # Project the hinge past the reveal. At full swing the leaf
                # lies along the inside wall, clear of the stair approach.
                px,py=point(hinge)
                S['portals'][-1].update(pivot=[px-.13,py],angle=180)
                for z in (.22,1.10,2.02):
                    B('Offset hinge','bronze',l,'door',px-.14,py-.01,z,px+.01,py+.01,z+.07)
            u,v=point(a+.16 if end else b-.16)
            B('Lockset','bronze',l,'door',u-.048,v-.048,l*3.3+.826,u+.048,v+.048,l*3.3+.94)
            if name=='Drying security door':
                for j in range(3):
                    z=.33+j*.766
                    B('Lock bolt','metal',0,'door',u-.038,v-.122,z,u+.038,v+.096,z+.053)
                B('Lock shield','night',0,'door',u-.056,v-.085,.652,u+.056,v+.079,.829)
            for o in objects[start:]:o['hinge']=index
