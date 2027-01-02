"""Build the public, local-first study page, cross-checked CSV schedules and gallery."""
import json
from pathlib import Path
if json.loads((Path(__file__).resolve().parents[1]/'output/house/scene.json').read_text())['revision']!='R03':
    raise SystemExit('Use house/publish.py for the current review. This generator is for the R03 archive.')
from takeoff import (study, root, out, data, levels, net, volume, wallvol, slab_rows, check,
                     aperture, counts, covered, potential, open_area, spec, kwp, panel_area, items)
from pathlib import Path
from html import escape
import shutil, markdown
from PIL import Image
base=Path(__file__).parent
rules=markdown.markdown((base/'regulatory-review.md').read_text(),extensions=['tables','sane_lists'])
rules=rules.replace('<h1>','<h2>').replace('</h1>','</h2>')
public='https://jedix420.github.io/edencottage/'
gallery=''
photos={'Exterior':'East approach','Entrance':'The front door','Living':'TV lounge','Music':'Music nook',
    'Dining':'Kitchen and dining','Office':'Study and cinema','Bedroom':'Orchard bedroom',
    'Roof':'Solar canopy','Lounge':'Rooftop seating','Garden':'Orchard and parking','Pond-and-coop':'Garden court'}
for stem,name in photos.items():
    src=out/(stem+'.png')
    with Image.open(src) as im:
        im.thumbnail((1280,900),Image.Resampling.LANCZOS)
        im.convert('RGB').save(study/(stem+'.webp'),quality=87)
    gallery+=f'<a class="photo" href="{stem}.webp" target="_blank" rel="noopener"><img src="{stem}.webp" loading="lazy" alt="{name}"><span>{name} ↗</span></a>'
film=out/'Review.mp4'
if film.exists():
    shutil.copyfile(film,study/film.name)
rows=''
for l in range(3):
    rows+=f'<tr><td>{levels[l]}</td><td>{net[l]:.2f}</td><td>{volume[l]:.3f}</td><td>{wallvol[l]:.3f}</td><td>{slab_rows[l][2]:.2f}</td></tr>'
rows+=f'<tr><th>Total</th><th>{sum(net.values()):.2f}</th><th>{sum(volume.values()):.3f}</th><th>{sum(wallvol):.3f}</th><th>{sum(r[2] for r in slab_rows):.2f}</th></tr>'
# Select the opening by face and zone, independent of drafting tag order.
def glazing(l,face,lower,upper):
    total=0.
    for wall in data['walls']:
        if wall['level']!=l:continue
        x,y=wall['a'];X,Y=wall['b']
        side=('N' if y==.1 else 'S' if y in [11.4,10.1] else '-') if y==Y else ('E' if x==11.7 else 'W' if x==.1 else '-')
        if side!=face:continue
        for o in wall['openings']:
            c=(x if y==Y else y)+o['start']+.5*o['w']
            if lower<=c<=upper and o['kind'] in ('slider','window'):
                total+=o['w']*o['h']
    assert total>0,(l,face,lower,upper)
    return total
rooms=''
for label,l,directions,note in [
    ('Living',0,[('N',0,4),('W',0,4)],'Shade the low west sun. Keep the TV on the inner wall.'),
    ('Bedroom 1',0,[('N',7.4,12),('E',0,4)],'Retain the screened high vent above eye level.'),
    ('Kitchen',0,[('S',0,4),('W',9,11)],'Direct the hood outdoors. Keep the sill above the worktop.'),
    ('Bedroom 2',1,[('N',0,4),('W',0,4)],'Open to the shaded balcony and the west side.'),
    ('Office / theatre',1,[('N',7.4,12),('E',0,4)],'Daylight at the desk. Retract blinds after screenings.'),
    ('Bedroom 3',1,[('S',7.4,12),('E',9,11)],'A wide garden view plus a second air path on the east.')]:
    area=sum(glazing(l,*a) for a in directions)
    rooms+=f'<tr><td>{label}</td><td>{" + ".join(a[0] for a in directions)}</td><td>{area:.2f}</td><td>{note}</td></tr>'
vars={'gallery':gallery,'rules':rules,'rows':rows,'rooms':rooms,'offsets':', '.join(check),'count':len(items),
      'ground':f'{potential:.1f}','open':f'{open_area.area:.1f}','screen':f'{open_area.area/2:.1f}',
      'power':f'{kwp:.1f}','mass':spec['count']*spec['massKg'],'panelarea':f'{panel_area:.2f}',
      'panels':spec['count'],'watts':spec['ratedW'],'tilt':spec['tilt'],'ref':escape(spec['reference'])}
html=(base/'studies.html').read_text()
for name,value in vars.items():html=html.replace('@@'+name+'@@',str(value))
assert '@@' not in html
(study/'index.html').write_text(html)
print('Review and web gallery ready')
