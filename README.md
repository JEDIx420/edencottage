# Eden Cottage

[Tour the house](https://jedix420.github.io/edencottage/) · [Changes](https://jedix420.github.io/edencottage/#changes) · [Drawings](https://jedix420.github.io/edencottage/#downloads) · [Film and images](https://jedix420.github.io/edencottage/current/#gallery) · [Private feedback](https://jedix420.github.io/edencottage/#feedback)

![The east entrance](output/house/Exterior.png)

## Pending proposal · V06

[Compare the front yard and room sizes](https://jedix420.github.io/edencottage/frontage/) · [Walk to the door](https://jedix420.github.io/edencottage/#changes/vincy/walk/front-door) · [Review airflow and storage](https://jedix420.github.io/edencottage/airflow/)

V06 moves the east wall back 1.70 m. The front yard measures **16 ft 1 in** from the wall to the plot edge. The closed gate leaves **15 ft 2 in** to the bottom step. All 16 indoor spaces keep or gain floor area. Total gross area grows from 3,176.2 to 3,297.2 sq ft, while the north court falls from 183.3 to 65.5 sq ft. The porch and master balcony also shrink slightly.

V06 carries forward the V05 ventilation proposal. The standard tour, engineering package and drawings remain V04. Service overlays are unavailable on the proposal. The new footprint needs a fresh septic location and coordinated service routes.

## Setbacks and services

[KMBR review](https://jedix420.github.io/edencottage/current/checks.html) · [Measure line drawings](https://jedix420.github.io/edencottage/lines/) · [X-ray services](https://jedix420.github.io/edencottage/#services) · [Septic option](https://jedix420.github.io/edencottage/#septic)

**V04 is the accepted design.** The fixed east and west works now leave 3.068 m and 1.619 m. The remaining east margin against a 3 m screen is only 68 mm. Obtain a licensed survey and Corporation confirmation before fixing the footprint. See [sources and assumptions](house/kmbr-v04.md).

The [five A3 coordination sheets](docs/current/Coordination-V04.pdf) and [editable 3D services DXF](docs/current/Services-V04.dxf) show six networks on the V04 geometry. The engineering ZIP also includes JSON coordinates and the rule review. Confirm public sewer availability first. ST-01 is a possible north lawn site. Confirm domestic wells, excavation support, access, water table, drainage and treatment before selecting it. All routing and clearances require professional design and approval.

## Current design · V04

The V04 courtyard house has two guarded east sliders, a shorter north court and an open west utility yard.

Vincy’s courtyard house is the accepted concept. The [ground floor](https://jedix420.github.io/edencottage/#ground) includes a northwest bedroom, northeast living and music area, laundry, kitchen, dining and two courtyards. The [first floor](https://jedix420.github.io/edencottage/#first) has the master suite, a southwest bedroom with a projecting window seat, a family lounge and a two-person study with cinema screen. The [roof garden](https://jedix420.github.io/edencottage/#solar) retains the solar lounge.

| Gross area | Square feet |
| --- | ---: |
| Ground floor | 1,571.4 |
| First floor | 1,604.8 |
| Two floors, including the projecting bays | **3,176.2** |
| Separate rooftop stair enclosure | 167.3 |

The porch, balconies, two courtyards, drying strip and carport are separate. The new concept supersedes the earlier approximate 3,000 sq ft target. Compare the [previous R03 house with V03](https://jedix420.github.io/edencottage/r03.html#changes) or access [the original review pins](https://jedix420.github.io/edencottage/r03.html#downloads) in the browser where they were saved.

## Drawings and review

- [Nine A3 sheets](docs/current/Eden-Cottage.pdf) · [Floor plans](docs/current/Plans.pdf) · [Engineering package](docs/current/Engineering-V04.zip). Print at 100% on A3. The floor plans are 1:75.
- The [plan DXF](docs/current/Plans.dxf) and [site / elevations / section DXF](docs/current/Site-and-elevations.dxf) use millimetres. Plan origins are 20,000 mm apart. The main wall envelope is 11,800 × 12,500 mm before projections.
- [IFC4](docs/current/Eden-Cottage.ifc) · [Wall schedule](docs/current/Walls-V04.csv) · [Openings](docs/current/Openings-V04.csv) · [Unpriced quantities](docs/current/Takeoff-V04.csv) · [Design assumptions](docs/current/Design-review-V04.pdf).
- [Blender](output/house/Eden-Cottage.blend) · [GLB](docs/current/Eden-Cottage.glb) · [Apple USDZ](docs/current/Eden-Cottage.usdz) · [35-second review film](docs/current/Review.mp4).
- Select a sheet, pin a note and choose Feedback to send it to the private [Netlify Forms inbox](https://app.netlify.com/projects/eden-cottage-inbox/forms). Saved drafts and submissions carry the revision. See [privacy and maintenance](feedback/README.md). Preserve the original when returning CAD changes. Reconcile accepted edits in the model.

These concept drawings require professional verification of the boundary, site levels, rights of access, local planning rules, projections, structural support, solar installation, water and drainage before construction. The X-ray shows modeled architectural elements and wall offsets. No structure, permit or procurement rates have been certified.

## Rebuild a proposal

The Mac toolchain uses Python 3.12, Node, Chrome, Blender, FFmpeg, macOS PT Sans and PT Serif, and Poppler. Install dependencies with `uv venv --python 3.12 .venv`, `uv pip install -r house/requirements.txt` and `npm --prefix web ci`. See [the Vincy brief](vincy/README.md), [viewer test guide](web/README.md) and [model coordinates](house/schema.md).

On `vincy-design`, edit the working sources and append a linked change description. Use the next version in `house/vincy.py` for the next proposal. The accepted files do not change in this workflow.

```sh
.venv/bin/python house/vincy.py
node web/check-vincy.mjs
npm --prefix web run build
node web/check-changes.mjs
npm --prefix web test
```

Commit and publish the comparison on `main` after checking both branches. The build embeds the working model only when it differs. The Changes menu separates pending descriptions from accepted ones. Publishing a preview keeps the accepted tour and the previous drawing set available. Keep the public repository free of reference photos, personal data and submissions.

## Accept a design

After the owner agrees, use the exact working revision when running the promotion command. The example here uses the completed V04 release. This copies the model, offsets and change list together into `vincy/accepted/` and updates `output/house/scene.json`. The release process is separate from publishing a preview.

```sh
.venv/bin/python house/promote.py --accept V04
.venv/bin/python house/current_drawings.py
.venv/bin/python house/bim.py
.venv/bin/python house/takeoff.py
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py -- --alternate
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render.py -- --video
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render_mobile.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render_elevations.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P house/render_details.py
.venv/bin/python house/render_review.py
.venv/bin/python house/publish.py
.venv/bin/python house/check.py
node web/check-current.mjs
node web/check-feedback.mjs
```

New geometry can require corresponding changes to dimensions, captions, section cuts, camera locations and checks. The courtyard drawing scripts pin their geometric annotations to V04. The publication step regenerates the V03 and V04 site study, six service networks, 3D route DXF, five coordination sheets and 11 line drawings. Update their revision checks and reconcile the measured report before promoting a new house. Review them when preparing the next accepted issue. The earlier R03 layout, reporting and packaging scripts are retained for the archive.

Publish the coordinated files, including `docs/current/`, `docs/index.html` and `output/house/`, to GitHub Pages via `main`. Keep `vincy-design` in sync for the next round. Verify the deployed version, mobile controls, gallery and files. The private survey stays outside the public project.
