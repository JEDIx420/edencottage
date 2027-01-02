"""Reproduce the dimensional screening in kmbr-v04.md from the two review scenes.

Distances are in plan. A finite plot segment is used for each named side, including
the oblique southern line. These are screening measurements, never permit figures.
"""
from itertools import pairwise
from pathlib import Path
import json
import math

from shapely import affinity
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

if __package__:
    from .site_options import SEPTIC, LIDS
else:
    from site_options import SEPTIC, LIDS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/house/kmbr-v04.json'
RULES = 'https://lsgd.kerala.gov.in/wp-content/uploads/lsgd_orders_pdf/gz20251029_39867.pdf'
BASE = 'https://noc.fire.kerala.gov.in/assets/uploads/KMBR-2019.pdf'
SOURCES = [
    ('KMBR 2019', BASE),
    ('2020 amendment', 'https://noc.fire.kerala.gov.in/assets/uploads/Kmbr%20Amnd%202020.pdf'),
    ('2021 amendment', 'https://noc.fire.kerala.gov.in/assets/uploads/Kmbr%20Amnd%202021.pdf'),
    ('2023 amendment', 'https://noc.fire.kerala.gov.in/assets/uploads/KMBR-AMNDMNT-2023.pdf'),
    ('29 October 2025 amendment', RULES),
    ('2026 amendment report – verify signed order', 'https://teamleaseregtech.com/updates/article/58604/kerala-municipality-building-amendment-rules-2026/'),
    ('Kerala Gazette search', 'https://compose.kerala.gov.in/'),
    ('Road notification circular', 'https://go.lsgkerala.gov.in/files/cr20261106_42079.pdf'),
    ('Corporation master plan', 'https://tmc.lsgkerala.gov.in/index.php/en/node/160'),
    ('LSGD planning maps', 'https://lsgd.kerala.gov.in/town-plans/tp-thiruvananthapuram-corporation/'),
    ('Kerala septage policy', 'https://document.kerala.gov.in/documents/governmentorders/govtorder2502202609%3A31%3A24.pdf'),
    ('Local septage service', 'https://tmc.lsgkerala.gov.in/index.php/en/page/septage-sytem'),
]


def footprint(o):
    x, y, _ = o['center']
    w, d, _ = o['size']
    # Bounding rectangle also encloses each cylinder. No tilted PV parts in yard tests.
    return affinity.rotate(box(x-w/2, y-d/2, x+w/2, y+d/2), o.get('angle', 0))


def view(path):
    model = json.loads((ROOT / path).read_text())
    width, depth = model['width'], model['depth']
    site = model['site']
    parcel = Polygon(model['plot'])
    edges = {name: LineString(p) for name, p in zip(
        ('north', 'east', 'south', 'west'), pairwise(parcel.exterior.coords), strict=True)}
    road = Polygon(model['road'])
    assert parcel.is_valid and abs(parcel.area - 607) < .005
    assert edges['east'].bounds[0] == edges['east'].bounds[2] == road.bounds[0]
    east, west = edges['east'], edges['west']
    main = box(0, 0, width, depth)
    parts = [(o,footprint(o)) for o in model['objects'] if 'center' in o and o['name']!='Lane edge']

    def group(*names):
        return unary_union([b for o,b in parts if o['name'] in names])

    def pick(name):
        return next(o for o,_ in parts if o['name']==name)

    def gap(shape):
        return {d: shape.distance(e) for d,e in edges.items()}

    def top(o):
        tilt = math.radians(o.get('tilt',0))
        return o['center'][2] + (o['size'][2]*math.cos(tilt)+o['size'][1]*abs(math.sin(tilt)))/2

    # Compare the actual outer extents of the front and rear fixtures. Exclude
    # weather protection and uncovered steps for independent classification.
    frame = ('Floor slab','Loggia return','Loggia sill','Office sill','Office return',
             'Teak brise soleil','Edge curb','Window reveal','Stone facing','Head trim',
             'Drying screen','Drying slab')
    landing = box(*site['landing'])
    permanent = unary_union([main,group(*frame),landing])
    street_x = east.bounds[0]
    # Mean width between parallel facade lines y=0 and y=depth. Remove deep
    # indentations behind the outermost face. Fins use rotated bounding boxes.
    intervals = [(b.bounds[1],b.bounds[3],b.bounds[2]) for o,b in parts if o['name'] in frame]
    intervals += [(0,depth,width),(landing.bounds[1],landing.bounds[3],landing.bounds[2])]
    stops = sorted({max(0,min(depth,y)) for a,b,_ in intervals for y in (a,b)})
    front_strip = sum((b-a)*(street_x-max(x for y,Y,x in intervals if y<(a+b)/2<Y))
                      for a,b in pairwise(stops))
    east_roof = group('Roof edge')
    west_screen = group('Drying screen','Drying slab')
    north_slab = unary_union([b for o,b in parts if o['name']=='Floor slab' and b.bounds[1]<-.1])
    court = group('Court foundation')
    reserve = box(*SEPTIC)
    assert parcel.contains(reserve)
    assert all(reserve.disjoint(g) for g in [main, court, group('Buried tank','Chicken run','Pond')])
    assert all(parcel.buffer(.0001).covers(b) for o,b in parts)
    septic = dict(bounds=list(SEPTIC), lids=list(LIDS), boundary=gap(reserve),
                  houseWall=reserve.distance(main), bay=reserve.distance(group('Bay box')),
                  northBalconySlab=reserve.distance(north_slab), northCourt=reserve.distance(court),
                  tank=reserve.distance(group('Buried tank')), pond=reserve.distance(group('Pond')),
                  run=reserve.distance(group('Chicken run')), domesticWells=None)
    # A candidate sum for assessing water storage sensitivity. Intersecting
    # outlines are counted once. The Corporation must decide the statutory basis.
    cover = unary_union([main,landing,group('Floor slab','Carport roof','Court canopy',
        'Bay box','Stone facing','Coop roof','Run shade','Loggia sill','Office sill')])
    accounted = unary_union([cover,reserve,group('Court foundation','Drying slab',
        'Side path','Drive apron','Tank service pad','Garden path','Pond base','Chicken run',
        'Compound plinth','Porch tread','Entry path','Utility tread','Garden tread','Gate canopy',
        'Court slab','Gate pier','Compound pier','Stepping stone')])
    carport = group('Carport roof')
    posts = [b for o,b in parts if o['name']=='Carport post']
    inside_posts = max(b.bounds[1] for b in posts)-min(b.bounds[3] for b in posts)
    birds = group('Chicken run','Run shade','Coop roof','Run post','Run rail')
    t = pick('Stair tread')
    stair = dict(tread=t['size'][0],width=t['size'][1],rise=t['size'][2],
                 countPerFlight=model['stair']['treads']+1, landing=model['stair']['landing'])
    guards = [top(o)-model['heights'][o['level']] for o,b in parts if o['name']=='Handrail']
    solar = [o for o,b in parts if o['name']=='PV module']
    # Both principal storeys use 200 mm exterior walls. This excludes the
    # internal kitchen slider and measures nominal frames, not free air area.
    windows = {kind:sum(v['w']*v['h'] for w in model['walls'] if w['level']<2 and w['t']==.2
                        for v in w['openings'] if v['kind']==kind)
               for kind in ('slider','window')}
    grade = site['grade']
    tank = pick('Buried tank')
    open_steps = group('Utility tread')
    grade_strip = group('Porch tread').difference(landing)
    assert all(o.get('angle',0)==0 for o,b in parts if o['name'] in frame and o['name'] != 'Teak brise soleil')
    footprint_limit = min(east.distance(permanent),east.distance(court))
    geometry = dict(
        plotArea=parcel.area, laneWidth=road.bounds[2]-road.bounds[0],
        fixedEastMin=footprint_limit, frontMeanStudy=front_strip/depth, frontStripArea=front_strip,
        standingEast=east.distance(permanent), standingWest=west.distance(permanent),
        eastRoof=east.distance(east_roof), eastShadeExtension=east_roof.bounds[2]-width,
        westRoof=west.distance(east_roof), eastCourt=east.distance(court),
        northCourt=edges['north'].distance(court), northBalcony=edges['north'].distance(north_slab),
        southCanopy=edges['south'].distance(group('Court canopy')),
        landing=east.distance(landing), steps=east.distance(grade_strip),
        entryStepOverlap=east_roof.intersection(grade_strip).area,
        dryingWest=None if west_screen.is_empty else west.distance(west_screen),
        utilityWest=None if open_steps.is_empty else west.distance(open_steps),
        utilityOverlap=east_roof.intersection(open_steps).area,
        gateMargin=parcel.boundary.distance(group('Gate canopy','Sconce','Gate pier','Wall light','Drop grip','Gate cap')),
        gateWidth=site['vehicleGate'][3]-site['vehicleGate'][1],
        parkingGaps=gap(carport), parkingCover=carport.area,
        parkingRowsClear=inside_posts, carportToCanopy=carport.distance(group('Court canopy')),
        poultryBoundary=birds.distance(parcel.boundary), poultryPond=birds.distance(box(*site['pondGuard'])),
        waterBoundary=group('Buried tank').distance(parcel.boundary),
        waterDepth=grade-(tank['center'][2]-tank['size'][2]/2),
        coverStudy=cover.area, coverageStudyPercent=cover.area/parcel.area*100,
        openAreaStudy=parcel.area-cover.area, unassignedSurfaceStudy=parcel.difference(accounted).area,
        rainLitresStudy=math.ceil(cover.area*25), rainAllowance=site['rainReserveLitres'],
        mainGross=model['areas']['main'], stairGross=model['areas']['roofStair'],
        houseRatioStudy=model['areas']['main']/parcel.area,
        roofDatumHeight=model['heights'][2]-grade,
        capHeight=top(pick('Stair pavilion roof'))-grade,
        pvHeight=max(map(top,solar))-grade, pvKW=len(solar)*model['solar']['ratedW']/1000,
        guardAboveSlab=min(guards), stair=stair, openingArea=windows)
    checks = []

    def check(label,rule,actual,action,status='Verify'):
        checks.append(dict(label=label,rule=rule,actual=actual,action=action,status=status))

    check('East frontage','23, 26 · Tables 3–4',f"{footprint_limit:.3f} m to fixed work",
          'Check the surveyed road line, average yard and classification of the porch and gate.',
          'Revise' if footprint_limit<3 or front_strip/depth<3 else 'Verify')
    check('East weather shade','23, 26 · Table 5',f"{geometry['eastShadeExtension']:.2f} m beyond wall",
          'Check all roof edges and keep the lower treads open to the sky.',
          'Revise' if geometry['eastShadeExtension']>.75 or geometry['entryStepOverlap']>.0001 else 'Verify')
    check('West rear','26 · Table 4',f"{west.distance(permanent):.3f} m to fixed work",
          'Protect the open rear yard at the laundry. Confirm uncovered step treatment.',
          'Revise' if west.distance(permanent)<1 else 'Verify')
    check('North reserve','75, 79',f"{septic['boundary']['north']:.3f} m to plot edge",
          'Confirm sewer availability, every domestic well, soil, groundwater and approved treatment.', 'Hold')
    check('Rain storage','76',f"{site['rainReserveLitres']:,} L reserved",
          'Measure net dedicated storage and recalculate 25 L/m² on the sanctioned covered area.',
          'Revise' if geometry['rainLitresStudy']>site['rainReserveLitres'] else 'Verify')
    check('Guarding','39A benchmark, 48',f"{min(guards):.2f} m above slab",
          'Verify from finished walking surfaces, with safe glazing, posts and non-climbable detailing.',
          'Review' if min(guards)<1.20 else 'Verify')
    return dict(revision=model['revision'],wallMin=gap(main),site=geometry,septic=septic,checks=checks)


def rounded(v):
    if isinstance(v, dict):
        return {k: rounded(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [rounded(x) for x in v]
    return round(v,5) if isinstance(v,float) else v


def main():
    previous = view('vincy/v03/scene.json')
    accepted = view('vincy/accepted/scene.json')
    if (previous['revision'],accepted['revision'])!=('V03','V04'):
        raise ValueError('Review the dimension assumptions and report for the new design issue.')
    assert previous['wallMin'] == accepted['wallMin']
    s = accepted['site']
    assert s['fixedEastMin']>=3 and s['frontMeanStudy']>=3 and s['standingWest']>=1.5
    assert s['entryStepOverlap']<.0001 and s['utilityOverlap']<.0001 and s['utilityWest']>.5
    assert s['eastShadeExtension']<=.75 and s['guardAboveSlab']>=1.2
    assert s['rainAllowance']>=s['rainLitresStudy']
    assert min(accepted['septic']['boundary'].values())>1.2
    report = dict(basis='Preliminary A1 screening · 2 January 2027 · survey, local rules and approval pending',
                  units='m, m², L',**accepted,previous=previous,
                  sources=[dict(title=k,url=v) for k,v in SOURCES])
    OUT.write_text(json.dumps(rounded(report),indent=2,ensure_ascii=False)+'\n')
    print('Verified V03 and V04 model dimensions and wrote',OUT.relative_to(ROOT))


if __name__=='__main__':
    main()
