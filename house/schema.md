# Eden Cottage scene data

The model lives in [design.py](design.py), [exterior.py](exterior.py) and [interior.py](interior.py). The generated [scene.json](../output/house/scene.json) supplies the drawings, IFC, Blender and web viewer.

## Coordinates

Use metres relative to the northwest outside corner of the house at the ground-floor finish. X increases east, Y increases south and Z increases up. Three.js uses `(x, z, y)`, Blender uses `(x, -y, z)` and CAD uses millimetres with positive Y north. Floor datums are 0, 3.30 and 6.60 m. The 11.80 × 11.50 m house sits next to an assumed north-south lane. The footprint, site levels and road alignment are for concept review.

## Geometry and interaction

- `objects` contains visible parts grouped by name, category, material and level. Level −1 contains the site, 0 and 1 include the stairs above each floor, 2 holds the roof terrace and 3 holds the stair roof and pergola slats.
- For boxes, ellipsoids and upright cylinders, `center` and `size` give the centre point and full dimensions. Angles are clockwise degrees in the plan. Polygonal prisms have `pts`, a base `z` and an extrusion height `h`.
- `walls` specifies axes from A to B in increasing X or Y and centred thickness `t`. Each opening starts a measured distance from A. The hinge is at the lower or upper end of that interval. A positive swing opens toward increasing Y for horizontal walls and increasing X for vertical walls.
- `rooms` provides schedule data, usable extents and label locations. L-shaped rooms have a separate area. Circulation, common walls and the stairs are accounted for in gross floor areas, so adding the room list will give a different figure.
- `plants` contains plant placement, height and type. The two renderers create their own vegetation. `views` supplies eye and target positions for the guided tour.
- The stair opening is X 4.65–7.15 and Y 2.28–6.00 m. Each west flight climbs north, turns on a 1.20 m landing and returns south on the east flight. Each flight has ten rises and nine 280 mm treads.

## Site in R02

The `site` object carries the perimeter wall axis, gate extents, porch step levels, landing and east entry centreline. The tank, pond, guard, coop and run use rectangles in the same east/south coordinate frame. Tank geometry reserves space only. The driveway is separate from the pedestrian opening. `house/check.py` verifies the entrance axis and the 1.20 m passage using modeled geometry with the door open. `web/check.mjs` traverses the route with the viewer collision system. Neither test establishes site levels, regulatory clearances or accessibility.
