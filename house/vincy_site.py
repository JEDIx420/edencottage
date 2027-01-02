"""Road edge and ventilated screens for the courtyard proposal, in metres."""
from math import cos, sin, radians
from design import S, B, objects

def screen(x,y,angle,width,base,top,name,mat,level=-1):
    # Individual courses and vertical webs leave real voids, including in shadow.
    # Stagger the webs and add small returns, like pierced masonry breeze blocks.
    dx,dy=cos(radians(angle)),sin(radians(angle))
    def bar(u,v,a,b,t=.126):
        X=x+dx*(u+v)/2
        Y=y+dy*(u+v)/2
        B(name,mat,level,'site',X-(v-u)/2,Y-t/2,a,X+(v-u)/2,Y+t/2,b,angle)
    rows=max(1,round((top-base)/.245))
    cols=max(1,round(width/.28))
    w,h=width/cols,(top-base)/rows
    for j in range(rows):
        z=base+h*j
        bar(0,width,z,z+.046)
        for i in range(cols):
            k=i*w
            bar(k,k+.045,z+.046,z+h)
            if level==0 or i%2==j%2:
                t=k+w*.52
                bar(t,t+.029,z+.046,z+h*.58,.112)
                bar(k+.045,t+.029,z+h*.52,z+h*.65,.112)
    bar(width-.036,width,base,top)
    bar(0,width,top-.041,top)

def boundary():
    site=S['site']
    ground=site['grade']
    top=ground+7.5*.3048
    site['compoundHeight']=top-ground
    # Keep the original survey axes, offsets and openings exactly.
    segments=[o for o in objects if o['name']=='Compound wall']
    objects[:]=[o for o in objects if not o['name'].startswith(
        ('Compound ','Pier cap','Gate ','Wall light','Vehicle gate','Pedestrian gate','Entry call'))]
    for segment in segments:
        x,y,_=segment['center']
        length=segment['size'][0]
        a=segment['angle']
        dx,dy=cos(radians(a)),sin(radians(a))
        road=abs(a-90)<.01
        south=a>120
        # High private bands at the road and the occupied south edge.
        sill=ground+(1.91 if south else 1.75 if road else 1.45)
        def course(n,m,u,w,t,z,Z):
            X=x+(u-length/2)*dx
            Y=y+(u-length/2)*dy
            B(n,m,-1,'site',X-w/2,Y-t/2,z,X+w/2,Y+t/2,Z,a)
        course('Compound plinth','basalt',length/2,length,.20,ground-.03,ground+.22)
        course('Compound wall','plaster',length/2,length,.156,ground+.22,sill)
        course('Compound sill','cream',length/2,length,.18,sill,sill+.037)
        course('Compound cap','cream',length/2,length,.203,top-.062,top)
        bays=max(1,round(length/3.2))
        step=length/bays
        for j in range(bays+1):
            u=j*step
            course('Compound pier','plaster',u,.215,.222,ground,top)
            if j==bays:continue
            w=step-.20
            if (south and j%3!=1) or (road and (j%2==0 or y>21)):
                course('Privacy panel','plaster',u+step/2,w,.16,sill,top-.05)
            else:
                screen(x+(u+.10-length/2)*dx,y+(u+.10-length/2)*dy,a,w,
                       sill+.037,top-.061,'Compound jali','ivory')
    # Four lit piers and a rain hood for the keypad and parcel box.
    def part(n,m,x,y,z,X,Y,Z):
        B(n,m,-1,'site',x,y,z,X,Y,Z)
    for y in [6.03,8.41,14.71,21.74]:
        part('Gate pier','basalt',14.65,y-.19,ground,14.90,y+.19,top)
        part('Gate cap','metal',14.645,y-.20,top-.046,14.92,y+.2,top)
        part('Sconce','night',14.899,y-.065,.70,14.942,y+.065,1.06)
        for z in (.67,1.06):part('Wall light','glow',14.91,y-.052,z,14.942,y+.052,z+.03)
    part('Gate canopy','metal',14.15,5.73,top-.08,14.94,8.70,top)
    part('Gate lining','teak',14.17,5.76,top-.117,14.92,8.67,top-.08)
    for y in [6.38,7.97]:part('Entry spot','glow',14.65,y-.05,top-.126,14.77,y+.05,top-.116)
    part('Parcel panel','teak',14.63,6.22,ground,14.73,6.82,top-.10)
    for j in range(7):
        y=6.23+.086*j
        part('Parcel rib','walnut',14.73,y,ground,14.76,y+.016,top-.12)
    # Through-wall parcel drop. A sloping delivery flap faces the road.
    # The locked retrieval door is only on the garden side.
    part('Parcel box','metal',14.26,6.265,-.10,14.848,6.775,1.045)
    part('Delivery hatch','basalt',14.849,6.28,.70,14.91,6.76,1.015)
    part('Delivery flap','night',14.91,6.30,.754,14.921,6.74,.987)
    part('Drop grip','brass',14.907,6.355,.893,14.95,6.69,.926)
    part('Letter slot','night',14.848,6.316,.504,14.874,6.725,.566)
    part('Collection door','basalt',14.225,6.289,-.079,14.26,6.752,.61)
    part('Collection lock','brass',14.204,6.34,.47,14.225,6.40,.537)
    part('Intercom','night',14.76,6.40,1.16,14.83,6.61,1.49)
    part('Call panel','screen',14.83,6.422,1.26,14.843,6.59,1.45)
    part('Call switch','brass',14.83,6.48,1.191,14.85,6.53,1.235)
    site['walkGate']=[6.82,8.22]
    k=len(objects)
    # Set the hinge by the street face so the inward swing clears the bottom porch tread.
    hinge_x,hinge_y=14.66,8.16
    part('Pedestrian gate','metal',hinge_x-.04,6.842,-.397,hinge_x+.044,hinge_y,top-.15)
    for j in (1,2,5,6):
        y=6.886
        z=-.385+j*.244
        part('Pedestrian gate','teak',hinge_x-.048,y,z,hinge_x+.064,hinge_y-.04,z+.225)
    part('Gate pull','black',hinge_x+.063,6.98,.023,hinge_x+.141,7.023,1.28)
    part('Gate lever','brass',hinge_x-.083,6.94,.57,hinge_x-.04,7.105,.606)
    for o in objects[k:]:o['hinge']=0
    S['portals']=[dict(level=0,pivot=[hinge_x,hinge_y],turn=1,
                       span=[hinge_x,6.842,hinge_x,hinge_y],name='Pedestrian gate')]
    # Two opposed leaves retract inside the long east wall, beyond the gate posts.
    _,a,_,b=site['vehicleGate']
    mid=(a+b)/2
    half=mid-a
    site['motorGate']=[14.50,a,b,half+.09]
    part('Gate track','metal',14.41,a-half-.12,-.436,14.56,b+half+.12,-.404)
    for side in (-1,1):
        y=a if side<0 else mid
        k=len(objects)
        part('Vehicle gate','metal',14.46,y+.007,-.389,14.54,y+half-.007,top-.17)
        for j in (1,2,5,6):
            z=-.385+j*.244
            part('Vehicle gate','teak',14.447,y+.058,z,14.552,y+half-.058,z+.225)
        for o in objects[k:]:o['motor']=side
        v=a-.28 if side<0 else b+.28
        part('Gate motor','metal',14.05,v-.17,-.437,14.383,v+.17,-.023)
        part('Gate sensor','black',14.622,v-.061,.023,14.65,v+.061,.18)
