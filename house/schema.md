# Eden Cottage scene data

The model lives in [design.py](design.py), [exterior.py](exterior.py) [interior.py](interior.py) and [refine.py](refine.py). The generated [scene.json](../output/house/scene.json) supplies the drawings, IFC, Blender and web viewer.

## Coordinates

Use metres relative to the northwest outside corner of the house at the ground-floor finish. X increases east, Y increases south and Z increases up. Three.js uses `(x, z, y)`, Blender uses `(x, -y, z)` and CAD uses millimetres with positive Y north. Floor datums are 0, 3.30 and 6.60 m. The 11.80 × 11.50 m house sits next to an assumed north-south lane. The footprint, site levels and road alignment are for concept review.

## Geometry and interaction

- `objects` contains visible parts grouped by name, category, material and level. Level −1 contains the site, 0 and 1 include the stairs above each floor, 2 holds the roof terrace and 3 holds the stair roof and solar array.
- For boxes, ellipsoids and upright cylinders, `center` and `size` give the centre point and full dimensions. Angles are clockwise degrees in the plan. Polygonal prisms have `pts`, a base `z` and an extrusion height `h`.
- `walls` specifies axes from A to B in increasing X or Y and centred thickness `t`. Each opening starts a measured distance from A. The hinge is at the lower or upper end of that interval. A positive swing opens toward increasing Y for horizontal walls and increasing X for vertical walls.
- `rooms` provides schedule data, usable extents and label locations. L-shaped rooms have a separate area. Circulation, common walls and the stairs are accounted for in gross floor areas, so adding the room list will give a different figure.
- `plants` contains plant placement, height and type. The two renderers create their own vegetation. `views` supplies eye and target positions for the guided tour.
- The stair opening is X 4.65–7.15 and Y 2.28–6.00 m. Each west flight climbs north, turns on a 1.20 m landing and returns south on the east flight. Each flight has ten rises and nine 280 mm treads.

## Site in R03

The `site` object carries the perimeter wall axis, gate extents, porch step levels, landing and east entry centreline. The tank, pond, guard, coop and run use rectangles in the same east/south coordinate frame. Tank geometry reserves space only. The driveway is separate from the pedestrian opening. `house/check.py` verifies the entrance axis and the 1.20 m passage using modeled geometry with the door open. `web/check.mjs` traverses the route with the viewer collision system. Neither test establishes site levels, regulatory clearances or accessibility.

## Solar, measurement and coordination

Each photovoltaic module has true dimensions in its local plane. A positive `tilt` of 6° lowers the south edge. The projected north–south span of the module face is its depth times the cosine of that angle. The same slope applies to the grid lines and rails. The module count, geometry and reference rating live in the exported solar metadata and objects.

[The quantity generator](takeoff.py) reopens the IFC. It verifies wall area and volume after openings and the nine main slab parts. Wall intersection deductions use horizontal unions of the wall boxes between consecutive height changes. The comparison file `docs/studies/offsets.json` lists portions of axes outside the combined plan of walls one storey below, on walls where their total exceeds one metre. It does not model loads or supports.

[The design study](studies.py) combines the schedules, rendered views and [local planning review](regulatory-review.md). Run it before packaging the engineering set. The opening study uses gross rough openings. Operable areas depend on the final window design. The energy calculator uses editable load and yield scenarios.
