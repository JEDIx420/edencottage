# Eden Cottage

**[Open the interactive walkthrough](https://jedix420.github.io/edencottage/)** · [Nine-sheet concept set](output/house/Eden-Cottage.pdf) · [Floor plans](output/house/Plans.pdf) · [Five-second flyby](output/house/Flyby.mp4)

![The entrance and east elevation](output/house/Exterior.png)

## Thirumala, Thiruvananthapuram · R01

A two-storey tropical house with three bedrooms, an office that doubles as a cinema, five bathrooms, a furnished rooftop and a separate two-car canopy. The house occupies the northwestern part of the plot. A path from the east lane leads to the north entrance. The carport farther south keeps traffic away from the living-room frontage.

| Floor | Arrangement | Approximate gross area |
| --- | --- | ---: |
| Ground | Northwest living room, northeast bedroom with attached bath, common bath off the hall, south-facing kitchen and utility, southeast dining | 1,461 sq ft |
| First | Two ensuite bedrooms, family lounge, two balconies and a southeast office/theatre with its own bath | 1,336 sq ft |
| Roof | Covered stair arrival, pergola, roof garden and open terrace | 167 sq ft enclosed |
| Total | Both main floors plus the enclosed rooftop stair | **2,964 sq ft** |

The two main floors are about 2,797 sq ft combined. The above total excludes balconies, outdoor terraces, roof projections and the freestanding carport. The canopy adds about 435 sq ft of cover. Confirm the local area definition and permitted coverage before budgeting.

## Review the design

Use **Guided tour** for an overview or choose **Ground**, **First** or **Roof** and tap a room label. Tap the compass for a north-up plan view that lines up with the printed drawings. In **Walk**, drag to look and move with the joystick or W A S D. Use the west flight to go upstairs, turn at the landing, then continue up the east flight. The tour opens doors and lets the camera pass through low furnishings. Check physical clearances on the measured plan. See [viewer notes](web/README.md).

| Files | Use |
| --- | --- |
| [Presentation and drawings](output/house/Eden-Cottage.pdf) | A3 sheets with site layout, areas, plans, four elevations, stair section and design decisions. The plans print at 1:60 on A3 at 100%. |
| [Plan DXF](output/house/Plans.dxf) · [Site, elevations and section DXF](output/house/Site-and-elevations.dxf) | Editable DXF R2010, drawn in millimetres at 1:1. Measure the main wall width as 11,800 mm and depth as 11,500 mm. The three plan origins are offset 20,000 mm along X. Site coordinates are local and cannot be used for setting out. |
| [IFC4](output/house/Eden-Cottage.ifc) | Building elements for coordination, with doors, windows, stairs, balconies, roof, railings, screens and carport. Services, decorative details, planting and loose furniture are excluded. |
| [Blender](output/house/Eden-Cottage.blend) · [GLB](output/house/Eden-Cottage.glb) · [USDZ](output/house/Eden-Cottage.usdz) | Edit the render scene in Blender or inspect the presentation model in a compatible viewer. USDZ is for Apple Quick Look. |
| [Garden and parking](output/house/Garden.png) · [Elevations](output/house/Elevations/) | Exterior images for family review. Orthographic views omit trees at grade, boundary walls and the detached carport for visibility. |

![The roof, garden and covered parking](output/house/Garden.png)

## Assumptions and limits

The schematic plot has sides of 17.7, 32.0, 18.7 and 41.2 m and an area of 607 m². A near-rectangular solution was chosen from the possible fits, with the eastern edge aligned to the lane. The reported gentle fall toward the east is marked on sheet S-01. The 3D ground plane is level because no spot heights, survey bearings or benchmarks were supplied. The plinth is provisional. The landscaping is illustrative. The original property photograph is excluded.

Have a local surveyor establish the boundaries, site levels and road. Ask the project architect and engineers to confirm access, vehicle turning movements, yards, projections, zoning, soil, structure, roof loads, monsoon drainage, safe guarding, services and required approvals. The concept does not authorize construction. Check the [Corporation planning documents](https://lsgd.kerala.gov.in/town-plans/tp-thiruvananthapuram-corporation/) and [Kerala municipal building rules amendment](https://lsgd.kerala.gov.in/wp-content/uploads/lsgd_orders_pdf/gz20251029_39867.pdf) with the local team.

The DXFs have been reopened and audited in ezdxf. Their appearance in the engineer’s AutoCAD setup still needs a check. [Autodesk documents saving an opened DXF as DWG](https://help.autodesk.com/view/ACDLT/2025/ENU/index.html?guid=GUID-11AEFE3C-D05A-45C3-8604-7B6A594440F3). Keep returned CAD files separately and reconcile accepted changes into the design scripts. Edits to exported files do not automatically flow back to the model.

## Rebuild

The design scripts are authoritative for R01. Read the [coordinate and geometry notes](house/schema.md) before editing. The [earlier pilot](pilot/README.md) contains a separate fictional test room. Its outputs do not belong to this house.

On the original Mac the toolchain uses Python 3.12 with uv, Node.js 24, Blender 5.2 LTS, FFmpeg, and the PT Sans and PT Serif collections in the macOS supplemental fonts directory. Rebuilding replaces generated files. Save edited copies separately.

```sh
uv venv --python 3.12 .venv
uv pip install -r house/requirements.txt
.venv/bin/python house/design.py
.venv/bin/python house/plans.py
.venv/bin/python house/bim.py
npm --prefix web ci
npm --prefix web run build
npm --prefix web test
```

For the renders and the complete PDF, run the following commands from the same project root. The video step renders 120 frames. The PDF uses the exterior and aerial images.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py -- --alternate
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py -- --video
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render_mobile.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render_elevations.py
.venv/bin/python house/issue.py
.venv/bin/python house/check.py
```

GitHub Pages serves `docs/` on `main`. The web build writes matching standalone HTML files in `docs/` and `output/house/`. Commit both files, the scene and the corresponding source when publishing a revision. There is no remote asset dependency or telemetry in the viewer.
