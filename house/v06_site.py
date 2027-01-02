"""V06 rear garden and lane access. All distances are in metres on the V04 datum."""

from copy import deepcopy

PARKING_SHIFT = 1.70
TANK_SHIFT = 1.10


def _bounds(objects, name):
    pieces = [o for o in objects if o['name'] == name]
    return [fn(o['center'][i] + half * o['size'][i] for o in pieces)
            for fn, half in ((min, -.5), (max, .5)) for i in (0, 1)]


def _span(o, start, end):
    """Set the Y extent of an axis-aligned part, including rotated wall courses."""
    o['center'][1] = (start + end) / 2
    o['size'][0 if o['angle'] == 90 else 1] = end - start


def _street(objects, site):
    site['laneEndsSouth'] = True
    # A split gate here would run past the southern corner on opening.
    # Couple both timber panels on one frame and retract north behind the wall.
    dy = PARKING_SHIFT
    vehicle = site['vehicleGate']
    vehicle[1] += dy
    vehicle[3] += dy
    a, b = vehicle[1], vehicle[3]
    travel = b - a + .09
    site['motorGate'] = [14.50, a, b, travel]
    assert a - travel - .12 > site['pedestrianGate'][3] + .5
    assert b + .38 < site['compoundAxis'][2][1]
    extra = []
    for o in objects:
        if o['level'] != -1 or 'center' not in o:
            continue
        name = o['name']
        x, y, _ = o['center']
        if name == 'Gate track':
            _span(o, a - travel - .12, b + .12)
        elif name == 'Vehicle gate':
            if o['mat'] == 'metal':
                if o['motor'] > 0:
                    continue
                _span(o, a + .007, b - .007)
            else:
                o['motor'] = -1
                o['center'][1] += dy
        elif name in ('Gate pier', 'Gate cap', 'Sconce', 'Wall light',
                      'Gate sensor', 'Gate motor') and x > 14 and y > 12:
            o['center'][1] += dy
            if name == 'Gate motor' and o['center'][1] > b:
                o['name'] = o['group'] = 'Gate receiver'
                o['center'] = [14.50, b + .09, -.23]
                o['size'] = [.15, .16, .414]
        elif o['angle'] == 90 and x > 14 and y > 8.5:
            # Extend the middle section by one masonry bay. Keep jali
            # module sizes and the southern corner fixed.
            if name in ('Compound wall', 'Compound plinth', 'Compound sill', 'Compound cap'):
                if y < 16:
                    _span(o, 8.60, a - .38)
                else:
                    _span(o, b + .38, site['compoundAxis'][2][1])
            elif name == 'Privacy panel':
                if y < 16:
                    panel = deepcopy(o)
                    _span(panel, 11.66, 11.46 + dy)
                    extra.append(panel)
                else:
                    _span(o, b + .48, site['compoundAxis'][2][1] - .10)
            elif name == 'Compound pier' and 10 < y < 25:
                if abs(y - 11.56) < .001:
                    extra.append(deepcopy(o))
                o['center'][1] += dy
            elif name == 'Compound jali':
                o['center'][1] += dy
    objects[:] = [o for o in objects if not (o['name'] == 'Vehicle gate' and o['motor'] > 0)]
    objects.extend(extra)
    site['gateMotor'] = _bounds(objects, 'Gate motor')
    site['gateReceiver'] = _bounds(objects, 'Gate receiver')


def _paths(objects, site):
    # Keep the path west of the parcel box, moving leaf and gate motor.
    # Both runs meet the repaved pedestrian approach on its shared axis.
    path = next(o for o in objects if o['name'] == 'Side path')
    path['center'][0] = 13.505
    _span(path, site['sidePath'][1], 6.69)
    site['sidePath'] = _bounds(objects, 'Side path')
    link = deepcopy(path)
    _span(link, 8.35, 16.70)
    objects.append(link)
    site['drivePath'] = [13.01, 8.35, 14.00, 16.70]

    # Keep the route to the pond and poultry pen. Start the flags just
    # beyond the bottom tread and end them before the enclosure threshold.
    start = site['courts'][1][3] + 1.08
    end = site['run'][1]
    spine = next(o for o in objects if o['name'] == 'Garden path' and o['size'][1] > o['size'][0])
    _span(spine, start, end)
    for name, test, x, lo, hi in [
            ('Stepping stone', lambda c: c[1] < 6, 13.505, -.89, 6.60),
            ('Stepping stone', lambda c: c[1] > 8, 13.505, 8.435, 16.70),
            ('Garden flag', lambda c: c[0] < 5, 4.405, start, end - .075)]:
        flags = [o for o in objects if o['name'] == name and test(o['center'])]
        objects[:] = [o for o in objects if not (o['name'] == name and test(o['center']))]
        count = round((hi - lo) / .68)
        stride = (hi - lo) / count
        for i in range(count):
            flag = deepcopy(flags[0])
            flag['center'][0] = x
            _span(flag, lo + i * stride + .026, lo + (i + 1) * stride - .026)
            objects.append(flag)


def resite(scene):
    """Coordinate V06 with the inherited V04/V05 garden and pedestrian gate."""
    site, objects = scene['site'], scene['objects']
    _street(objects, site)
    _paths(objects, site)
    for o in objects:
        name = o['name']
        if o['category'] == 'canopy' or name in ('Drive apron', 'Stone joint'):
            o['center'][1] += PARKING_SHIFT
        if o['level'] != -1 or 'center' not in o:
            continue
        x, y, _ = o['center']
        if name in ('Buried tank', 'Tank cover', 'Tank service pad', 'Tank collar',
                    'Tank hatch', 'Access lid', 'Hatch handle', 'Tank vent', 'Vent cover'):
            o['center'][1] += TANK_SHIFT
        if name == 'Garden bench':
            o['center'][0] -= 4.18
            o['center'][1] += .2
        if name in ('Path bollard', 'Path light', 'Path cap') and x < 4:
            o['center'][1] = 17.98 if y < 20 else 21.89
    # The old tank corner cuts into the new court. Keep the same footprint,
    # service cover and two hatch collars together beside the garden path.
    site['tank'] = _bounds(objects, 'Buried tank')
    for hatch in site['hatches']:
        hatch[1] += TANK_SHIFT
    for key, name in [('carport', 'Carport roof'), ('carportScreen', 'Carport screen'),
                      ('gardenBench', 'Garden bench'), ('driveApron', 'Drive apron')]:
        site[key] = _bounds(objects, name)

    for p in scene['plants']:
        x, y = p['x'], p['y']
        if p['z'] >= 0:
            continue
        if abs(y - 13.25) < .001 and x < 3.6:
            p['y'] += PARKING_SHIFT
        elif x < 3.2 and 21.3 < y < 21.7:
            p['y'] += .65
        elif abs(x - 1.25) < .01 and abs(y - 22.34) < .01:
            p.update(x=.74, y=23.28)
        elif abs(x - 11.08) < .01 and abs(y - 22.88) < .01:
            p.update(x=12.53, y=24.69)
        elif abs(x - 13.47) < .01 and abs(y - 14.11) < .01:
            p.update(x=12.25, y=15.15)
        elif 12.60 < x < 13.26 and abs(y - 5.74) < .01:
            p['x'] -= .75
        elif 12.7 < x < 12.9 and (.4 < y < 5 or 9.4 < y < 12.1):
            p['x'] -= .55

    for v in scene['views']:
        if v['name'] in ('Covered parking', 'Vehicle gate'):
            v['eye'][1] += PARKING_SHIFT
            v['target'][1] += PARKING_SHIFT
        elif v['name'] == 'Tank access':
            v.update(eye=[4.43, 18.05, 1.27], target=[1.56, 19.27, -.28])
        elif v['name'] == 'Pond court':
            v.update(eye=[5.96, 23.71, 1.14], target=[8.69, 26.21, -.24])
        elif v['name'] == 'Pond':
            v.update(eye=[9.82, 23.62, 1.15], target=[8.46, 26.39, -.23])
