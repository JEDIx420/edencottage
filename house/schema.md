# Eden Cottage scene data

[The courtyard generator](vincy.py), [joinery](vincy_fitout.py) and [site](vincy_site.py) generate the proposal. [Promotion](promote.py) copies an agreed proposal to [the accepted snapshot](../vincy/accepted/) and [the engineering scene](../output/house/scene.json). The R03 source modules still provide drawing primitives and shared helpers.

## Coordinates

Use metres relative to the northwest outside corner of the V04 house at the ground-floor finish. X increases east, Y increases south and Z increases up. Three.js uses `(x, z, y)`, Blender uses `(x, -y, z)` and CAD uses millimetres with positive Y north. Floor datums are 0, 3.30 and 6.60 m. V04 measures 11.80 × 12.50 m beside the assumed north-south lane. The pending V06 base is 10.10 × 14.20 m. Two rectangles in `site.extensions` project north to Y = −2.15 m. The [frontage comparison](https://jedix420.github.io/edencottage/frontage/) uses the model footprints and the same parcel coordinates. The footprint, site levels and road alignment are for concept review.

## Geometry and interaction

- `objects` contains visible parts grouped by name, category, material and level. Level −1 contains the site, 0 and 1 include the stairs above each floor, 2 holds the roof terrace and 3 holds the stair roof and solar array.
- For boxes, ellipsoids and upright cylinders, `center` and `size` give the centre point and full dimensions. Angles are clockwise degrees in the plan. Polygonal prisms have `pts`, a base `z` and an extrusion height `h`.
- `walls` specifies axes from A to B in increasing X or Y and centred thickness `t`. Each opening starts a measured distance from A. The hinge is at the lower or upper end of that interval. A positive swing opens toward increasing Y for horizontal walls and increasing X for vertical walls.
- `rooms` provides schedule data, usable extents and label locations. Stepped V06 rooms include an `outline` polygon. Use the scheduled area for these rooms because the bounding rectangle includes adjacent space. Circulation, common walls and the stairs are accounted for in gross floor areas, so adding the room list will give a different figure.
- `plants` contains plant placement, height and type. The two renderers create their own vegetation. `views` supplies eye and target positions for the guided tour.
- The courtyard stair runs west on the south flight and returns east on the north flight. The stair block starts at X 3.00 and Y 5.87. Each flight has ten rises and nine 280 mm treads.
- The bay frame sill and wall cut sill are different. [Opening helpers](apertures.py) keep the CAD, IFC and measurement schedules consistent.

## Working ventilation study

V06 retains the [V05 ventilation geometry](vincy_air.py) with revised dimensions. The [airflow study](https://jedix420.github.io/edencottage/airflow/) shows eight pairs of openings. The model includes three west openings, each with an `air` flag to keep the blackout tracks off the vents. The `ventilation.west` records use absolute plan Y coordinates and sill and head heights above the local floor. The upper wardrobes are split into a lower block and three loft blocks around each air passage. The blades use `tilt` about X and `roll` about the viewer’s Z axis in degrees. The [airflow study](../web/airflow.mjs) takes its storage reference from the accepted V04 cabinets. Its curves show candidate pairs of openings. They do not predict wind pressure or air changes per hour.

## Site

The `site` object carries the perimeter, gates, porch, courts, work areas and tank reservation. The fixed parcel panel takes 0.60 m of the 2.00 m pedestrian bay. In V04 the gate centre lies 0.30 m south of the door centre. In V06 both align at Y = 7.52 m. The proposal omits service overlays because the V04 routes and septic reservation need revision. Walk tests check passage through the gate and door. Verify surveyed levels, clearances and accessibility independently.

## Solar, measurement and coordination

Each photovoltaic module has true dimensions in its local plane. A positive `tilt` of 6° lowers the south edge. The projected north–south span of the module face is its depth times the cosine of that angle. The same slope applies to the grid lines and rails. The module count, geometry and reference rating live in the exported solar metadata and objects.

[The quantity generator](takeoff.py) reopens the IFC. It verifies wall area and volume after openings and the fourteen main slab parts. Wall intersection deductions use horizontal unions of the wall boxes between consecutive height changes. The comparison file `vincy/accepted/offsets.json` lists portions of axes outside the combined plan of walls one storey below, on walls where their total exceeds one metre. It does not model loads or supports.

[The publication script](publish.py) assembles the accepted review, sources the measurements from the CSV schedules, and publishes the images, family film and engineering package under `docs/current/`. The interactive calculator uses editable load and yield scenarios. The earlier R03 review remains in `docs/studies/`.
