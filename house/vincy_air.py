"""V05 ventilation study. Dimensions in metres from the NW plan origin."""

WEST = [
    dict(name='Bedroom 1', level=0, start=3.70, end=4.43, sill=1.22, head=2.36),
    dict(name='Master bedroom', level=1, start=3.65, end=5.03, sill=2.36, head=2.86),
    dict(name='Bedroom 3', level=1, start=9.276, end=10.788, sill=2.36, head=2.86),
]


def add_louvres(scene, box):
    objects = scene['objects']
    # Leave the guarded lower panes intact. Window centres include the two
    # projecting seats, whose outer glass sits beyond the structural wall.
    lights = [(0, 2.3, -.51), (1, 2.73, 13.01), (0, 11.7, 2.8),
              (0, 11.7, 9.47), (1, 11.7, 9.43), (1, 9.195, .1), (0, .1, 10.89)]
    for level, x, y in lights + [(w['level'], .1, (w['start']+w['end'])/2) for w in WEST]:
        pane, = [o for o in objects if o['name']=='Glazing' and o['level']==level
                 and abs(o['center'][0]-x)<.001 and abs(o['center'][1]-y)<.001]
        horizontal = pane['size'][0] > pane['size'][1]
        width = max(pane['size'][:2])
        z = pane['center'][2]
        top = z + pane['size'][2]/2
        # Blade tilt drains to the exterior. Controls and net free area need
        # a supplier detail. No change to the curtains or the sliding doors.
        def part(name, material, a, b, lo, hi, depth, at=0):
            if horizontal:
                box(name,material,level,'window',x+a,y+at-depth/2,lo,x+b,y+at+depth/2,hi)
            else:
                box(name,material,level,'window',x+at-depth/2,y+a,lo,x+at+depth/2,y+b,hi)
        if (level,x,y) in lights:
            bottom = z-pane['size'][2]/2
            lo = level*3.3 + (1.86 if y in (-.51,13.01) else 2.05)
            pane['size'][2] = lo-bottom
            pane['center'][2] = (bottom+lo)/2
            part('Vent rail','bronze',-width/2,width/2,lo,lo+.042,.08)
            lo += .042
            finish = 'glass'
        else:
            lo = z-pane['size'][2]/2
            objects.remove(pane)
            finish = 'teak'
        count = round((top-lo)/.092)
        step = (top-lo)/count
        # Use separate blades between mullions to keep every pivot clear.
        bars = sorted(o['center'][int(not horizontal)]-(x if horizontal else y)
                      for o in objects if o['name']=='Mullion' and o['level']==level and
                      abs(o['center'][0 if not horizontal else 1]-(y if horizontal else x))<.001 and
                      abs(o['center'][int(not horizontal)]-(x if horizontal else y))<width/2)
        for a,b in zip([-width/2]+[v+.026 for v in bars], [v-.026 for v in bars]+[width/2]):
            for i in range(count):
                mid = lo+(i+.5)*step
                part('Pivot louvre',finish,a,b,mid-.007,mid+.007,.105)
                objects[-1]['tilt' if horizontal else 'roll'] = 27 if (y>6 if horizontal else x<6) else -27
                part('Blade edge','bronze',a,b,mid-.004,mid+.004,.012)
    wardrobes = [o for o in objects if o['name']=='Wardrobe']
    run = sum(max(o['size'][:2]) for o in wardrobes)
    depth = min(wardrobes[0]['size'][:2])
    scene['ventilation'] = dict(west=WEST,run=run,depth=depth,height=3.1)
    for w in WEST[1:]:
        # Room grille and continuous sleeve. Air never passes through the
        # actual clothes cupboard. Keep the exterior louvres inside the reveal.
        a,b = w['start'],w['end']
        lo,hi = 3.3+w['sill'],3.3+w['head']
        for z in (lo,hi-.023):
            box('Vent lining','ash',1,'window',.18,a,z,.2+depth,b,z+.023)
        for v in (a,b-.023):
            box('Vent lining','ash',1,'window',.18,v,lo+.023,.2+depth,v+.023,hi-.023)
        for z in (lo,hi-.03):
            box('Grille frame','walnut',1,'window',.2+depth,a,z,.226+depth,b,z+.03)
        for v in (a,b-.03):
            box('Grille frame','walnut',1,'window',.2+depth,v,lo+.03,.226+depth,v+.03,hi-.03)
        for i in range(1,7):
            z=lo+.03+i*(hi-lo-.06)/7
            box('Grille slat','teak',1,'window',.177+depth,a+.03,z-.009,.22+depth,b-.03,z+.009)
            objects[-1]['roll']=18
