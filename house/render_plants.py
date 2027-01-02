"""Procedural coconut palms and tropical border planting for the Blender scene."""
import math
import random
from math import cos, sin, pi, sqrt
import bpy
from mathutils import Vector

r = random.Random(62017)
rnd, uni = r.random, r.uniform
TAU = pi*2
Z = Vector((0,0,1))


def radial(a):
    return Vector((cos(a), sin(a), 0))


class Patch:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def strips(self, rows, shade, closed=False):
        base, n = len(self.v), len(rows[0])
        for row in rows:
            self.v.extend(row)
        for j in range(len(rows)-1):
            for k in range(n-1+int(closed)):
                i = base + j*n
                a, b = i+k, i+(k+1)%n
                self.f.append((a,b,b+n,a+n))
                self.m.append(shade[j] if type(shade) == list else shade)

    def tube(self, path, radii, shade, n=7):
        basis = (path[-1]-path[0]).normalized().orthogonal().normalized()
        rows = []
        for j,p in enumerate(path):
            tangent=(path[min(j+1,len(path)-1)] - path[max(j-1,0)]).normalized()
            axis = tangent.cross(basis).normalized()
            basis = axis.cross(tangent).normalized()
            rows.append([p + radii[j]*(basis*cos(k*TAU/n)+axis*sin(k*TAU/n)) for k in range(n)])
        self.strips(rows, shade, True)

    def build(self, name, palette, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in palette:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        if smooth:
            me.polygons.foreach_set('use_smooth',[True]*len(self.m))
        me.update()
        return me


def coconut(scale=1, hd=True):
    p=Patch()
    # Curving trunk with raised rings from the collars of old leaves.
    lean=radial(uni(0, TAU))
    n=96 if hd else 36
    path, widths, bark = [], [], []
    for i in range(n+1):
        a=i/n
        core=(Z*9*a + lean*(1.35*sin(a*1.48)+.24*a*a))
        width=(.136+.06*(1-a)**3+.117*math.exp(-22*a)+.032*a**12)*uni(.967,1.034)
        path.extend((core,core+Z*.012))
        widths.extend((width,width+.006))
        bark.extend((9,r.choice([8,8,8,8,8,8,9,10])))
    p.tube(path, widths, bark, 13 if hd else 8)
    top=path[-1]
    # Frond length and angle vary from old drooping skirts to the crown's young spears.
    phase=rnd()*TAU
    for i in range(22):
        a=phase+2.39996*i+uni(-.18,.18)
        rank=(i+rnd())/22
        run=radial(a)*uni(2.9,4.2)*(1-.82*rank**4)
        tang=radial(a+pi/2)
        rise=.6+rank*4.8
        drop=(3.35-rank*1.25)*uni(.90,1.13)
        curl=uni(-.4,.4)
        origin=top+Z*(rank*.53-.16)
        spine=lambda t: origin+run*t+Z*(rise*t-drop*t*t)+tang*curl*t*t
        path=[spine(j/12) for j in range(13)]
        p.tube(path,[.041*(1-j/12)+.005 for j in range(13)],7,5)
        color=r.choice([0,0,1,1,2,3,4] if i<17 else [3,4,5])
        if i<3:
            color=r.choice([6,2,1])
        n=41 if hd else 23
        for side in [-1,1]:
            for j in range(n):
                t=.115+.875*(j+rnd()*.85)/n
                base=spine(t)
                L=(.62+.34*sin(3.3*t))*uni(.8,1.14)*(1-t)**.37
                W=uni(.028,.047) * (1 if hd else 1.52) * (1-t)**.18
                axis=(spine(t+.02)-spine(t)).normalized()
                across=tang*side*L*uni(.52,.92)
                forward=axis*L*uni(.13,.57)
                lift=uni(.0,.29)*L
                hang=uni(.33,.85)*L
                rows=[]
                for s in ((0,.3,.68,1) if hd else (0,.6,1)):
                    center=base+across*(1.52*s-.52*s*s)+forward*s+Z*(s*lift-hang*s*s)
                    edge=axis*(W*(1-s**2.8)+.001)
                    rows.append((center-edge,center+edge))
                p.strips(rows,color if rnd()<.74 else min(6,color+r.choice([0,1])))
    return p


def rosette(big=False):
    """Broad paddle-shaped leaves with folded midribs and staggered heights."""
    p=Patch()
    count=19 if big else 26
    for j in range(count):
        a=j*2.39996+uni(-.33,.33)
        fwd,lat=radial(a),radial(a+pi/2)
        t=(j+rnd())/count
        height=uni(.62,1.17)*(.48+.81*t)
        width=uni(.067,.130)*(.55 if not big else 1)
        length=uni(.42,.67)*(1-.72*t**3)
        curl=uni(.10,.45)*height
        base=fwd*uni(.0,.12)
        rows=[]
        twist=uni(-.7,.7)
        for i in range(10):
            s=i/9
            center=base+fwd*(s*s*.46+s*.54)*length+Z*(s*height-curl*s**3)
            edge=(lat+Z*twist*s)*width*(sin(pi*s**(1.45 if big else .85))**.74+.008)
            rows.append((center+edge-Z*edge.length*.36, center,center-edge-Z*edge.length*.36))
        p.strips(rows, r.choice([0,1,2,2,3,4,5]) if big else r.choice([1,3,4,4,5,5]))
    return p


def forest_tree():
    """Fine leaf clusters, restricted to the distant backdrop beyond the site."""
    p=Patch()
    for i in range(16):
        a=uni(0,TAU)
        root=Z*uni(3.6,6)+radial(a)*uni(.2,2.5)
        d=uni(1.05,1.9)
        shade=r.choice([0,0,1,1,2,3])
        p.tube([Vector(), Z*2.6, root],[.118,.075,.015],8,5)
        for k in range(383):
            v=Vector((uni(-1,1),uni(-1,1),uni(-1,1))).normalized()*d*rnd()**.333
            pos=root+v
            leaf=radial(uni(0,TAU))*uni(.09,.213)
            edge=leaf.cross(Z)*.58+Z*uni(-.16,.16)
            p.strips([(pos-edge,pos-leaf),(pos+leaf,pos+edge)],shade if rnd()<.7 else min(5,shade+1))
    return p


def bamboo():
    """Sprays at the height of each node on the modelled canes."""
    p=Patch()
    for i in range(4):
        angle=2.4*i
        axis=radial(angle)*uni(.34,.58)
        side=axis.cross(Z).normalized()
        rise=uni(.22,.41)
        def at(t):return axis*t+Z*(rise*t-.16*t*t)
        p.tube([at(t) for t in (0,.5,1)],[.009,.005,.002],4,5)
        for j in range(9):
            root=at(.18+j*.095)
            run=axis*uni(.28,.53)+side*((1 if j%2 else -1)*uni(.084,.18))
            cross=run.cross(Z).normalized()
            down=uni(.13,.32)
            rows=[]
            for t in (0,.29,.58,.80,1):
                mid=root+run*t+Z*(.088*t-down*t*t)
                width=.024*sin(t*pi)
                rows.append((mid-cross*width,mid+Z*(width*.25),mid+cross*width))
            p.strips(rows,r.randrange(1,6))
    return p


def scatter(collection, material_fn):
    palette=[material_fn("Leaf %02d"%i, val, .58, leaf=i<7)
             for i,val in enumerate(("18422c","30512c","48632c","60782c","778435","8f9d36","897344","b29952","856e59","594c3c","9e8b77"))]
    assets={}
    def place(kind, pos, size=1, angle=None, variants=3, name=None):
        index=r.randrange(variants)
        key=(kind,index)
        if key not in assets:
            model={"Palm":lambda:coconut(hd=True), "Grove":lambda:coconut(hd=False),
                   "Heliconia":lambda:rosette(True),"Fern":rosette,"Trees":forest_tree,"Bamboo":bamboo}[kind]()
            assets[key]=model.build(f"{kind} {index:02d}",palette)
        obj=bpy.data.objects.new(name or kind,assets[key])
        collection.objects.link(obj)
        obj.location=pos
        obj.scale=(size,size,size) if isinstance(size,(float,int)) else size
        obj.rotation_euler.z=angle if angle is not None else rnd()*TAU
        return obj
    return place
