"""Lightweight props for the Blender/mobile views only, never measured by the IFC or takeoff."""
from math import cos, sin, pi, copysign, radians

from mathutils import Vector
from render_plants import Patch, radial, Z


def soften_pillow(mesh):
    """Retain the source dimensions while giving sphere placeholders a stuffed profile."""
    for v in mesh.verts:
        p = [copysign(abs(2*c)**.55,c) for c in v.co]
        x,y,z = p
        v.co=(x*.5,y*(.50-.13*x*x*z*z),z*(.50-.027*x*x))


def turned(patch, profile, shade, n=36):
    rows = [[radial(i*2*pi/n)*radius+Z*z for i in range(n)] for radius,z in profile]
    patch.strips(rows,shade,True)


def vessel(size, mat):
    radius = min(size[:2])*.5
    profile = [(.01,-.5),(.48,-.5),(.55,-.49),(.78,-.39),(.97,-.25),(1,-.12),
               (.98,.01),(.89,.13),(.6,.23),(.33,.31),(.3,.48),(.32,.50),
               (.22,.50),(.21,.47),(.2,.21),(.01,.15)]
    p=Patch()
    turned(p, [(r*radius,h*size[2]) for r,h in profile], 0)
    return p.build('Thrown ceramic',[mat])


def sprigs(materials):
    p=Patch()
    for i in range(5):
        axis=radial(i*2.4)
        tangent=Z.cross(axis)
        length=.52-.053*i
        def stem(t):
            return Z*(t*length-.02)+axis*(.02+.048*i)*t*t
        p.tube([stem(k/8) for k in range(9)],[.004-.00027*k for k in range(9)],0)
        for j in range(6):
            start=stem(.18+.13*j)
            blade=tangent*(1 if j%2 else -1)
            rows=[]
            for k in range(7):
                t=k/6
                width=(.028-.002*j)*sin(t*pi)
                mid=start+axis*(.034*t)+blade*((.148-.009*j)*t)+Z*(.115*t-.072*t*t)
                rows.append((mid-axis*width, mid+Z*width*.27, mid+axis*width))
            p.strips(rows,j%2)
        for j in range(5):
            direction=radial(j*pi*.4)
            tangent=Z.cross(direction)
            rows=[]
            for k in range(5):
                t=k/4
                mid=stem(1)+direction*t*.047+Z*(.036*t-.031*t*t)
                w=tangent*(.018*sin(t*pi))
                rows.append((mid-w,mid+Z*.004,mid+w))
            p.strips(rows,2)
        p.tube([stem(1),stem(1)+Z*.008,stem(1)+Z*.012],[.01,.007,.0001],3)
    return p.build('Cut flowers', [materials[m] for m in ('green','sage','pearl','copper')])


def guitar_stand(materials):
    """A padded cradle and string details, anchored to the lower guitar body."""
    p=Patch()
    for side in (-1,1):
        for front in (-1,1):
            p.tube([Vector((side*.175,.114*front,.016)),Vector((0,-.038,.12))],[.016,.016],0)
        p.tube([Vector((side*.108,-.072,.45)),Vector((side*.108,-.072,.12)),
                Vector((side*.108,.043,.12)),Vector((side*.108,.043,.17))],[.013]*4,0)
    p.tube([Vector((-.074,.075,.238)),Vector((.074,.075,.238))],[.014,.014],1,10)
    for k in range(6):
        x=(k-2.5)*.008
        p.tube([Vector((x,.078,.24)),Vector((x,.078,1.142))],[.0009,.0009],2,4)
    for k in range(13):
        z=1.094-.94*(1-2**(-k/12))
        p.tube([Vector((-.034,.073,z)),Vector((.034,.073,z))],[.002,.002],2,5)
    for k in range(3):
        z=1.135+.035*k
        p.tube([Vector((-.066,.043,z)),Vector((.066,.043,z))],[.006,.006],2,8)
    return p.build('Guitar cradle and strings',[materials[m] for m in ('black','walnut','ash')])


def dress_rooms(objects, place, layers, materials):
    mounted=any(o['name']=='Guitar mount' for o in objects)
    flowers=sprigs(materials)
    dining=Patch()
    turned(dining,[(.001,0),(.072,0),(.125,.019),(.126,.023),(.123,.025),
                   (.092,.011),(.072,.007),(.001,.007)],0)
    turned(dining,[(.069,.008),(.095,.026),(.096,.029),(.093,.031),(.065,.013),(.001,.013)],1)
    for sign in (-1,1):
        dining.tube([Vector((sign*.158,y,.005)) for y in (-.098,-.093,.047,.087,.094)],
                    [.003,.007,.004,.009,.002],2)
    plate=dining.build('Table setting',[materials[m] for m in ('pearl','sage','bronze')])
    for o in objects:
        if o['category']!='furniture': continue
        x,y,z=o['center']
        w,d,h=o['size']
        level=layers[o['level']]
        name=o['name']
        if not mounted and name=='Guitar' and w>.35 and o['kind']=='ball':
            place('Guitar cradle and strings',guitar_stand(materials),level,(x,-y,z-.28))
        elif name in ('Vase','Centrepiece'):
            branch=place('Cut flowers',flowers,level,(x,-y,z+h*.5))
            branch.scale=(1,1,1) if w>.2 else (.62,.62,.62)
        elif name=='Dining table' and h<.18 and min(w,d)>.6:
            # Keep the centre free for the vase. Place the dishes relative to the table edge.
            count=max(2,round(max(w,d)/.8))
            for i in range(count):
                u=((i+.5)/count-.5)*max(w,d)
                for sign in (1,-1):
                    v=sign*(min(w,d)*.5-.21)
                    dx,dy=(u,v) if w>d else (v,u)
                    setting=place('Place setting',plate,level,(x+dx,-y+dy,z+h*.5+.001))
                    if d>w: setting.rotation_euler.z=pi*.5
        elif name in ('Rug','Media rug','Bed') and h<.035 and min(w,d)>1:
            p=Patch()
            for start,thick in ((.042,.012),(.069,.004)):
                rows=[]
                for f in (start,start+thick):
                    a,b=w/2-f,d/2-f
                    rows.append([(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)])
                p.strips(rows,0,True)
            border=p.build('Woven border',[materials['greige' if o['mat']=='sand' else 'linen']])
            place('Woven border',border,level,(x,-y,z+h/2+.0007)).rotation_euler.z=-radians(o.get('angle',0))
        elif name=='Book' and min(w,d)>.1 and h<.08:
            p=Patch()
            a,b=w*.503,d*.503
            p.strips([[(-a,-b,H),(a,-b,H),(a,b,H),(-a,b,H)] for H in (-h*.38,h*.38)],0)
            pages=p.build('Page edges',[materials['ivory']],False)
            place('Page edges',pages,level,(x,-y,z)).rotation_euler.z=-radians(o.get('angle',0))
