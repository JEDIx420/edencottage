# Vincy Design

This branch collects revisions to Eden Cottage in Thirumala. The comparison starts with the house exactly as issued in [Concept R03](https://github.com/JEDIx420/edencottage/commit/f5cf37bd8d8ed35103bcf7614776f8dbf99d4624). The first requested change was the review interface itself. No changes to the house were specified at setup.

## Review a proposal

[Download the Vincy Design tour](https://github.com/JEDIx420/edencottage/raw/refs/heads/vincy-design/output/house/index.html) and open it in a browser with WebGL 2. Choose **Changes** beside **Downloads**. On a phone it sits directly below Downloads. The [published site](https://jedix420.github.io/edencottage/) serves the main branch separately.

- **Current · R03** fills the screen with the original model. **Vincy Design** shows the working model.
- **Split** places R03 on the left and Vincy Design on the right. Drag the handle or focus it and use the arrow keys. Press Split again to centre it.
- Orbit, walk, choose a level or jump through Rooms. Both sides use the same camera. X-ray uses the same layer switches on both sides. Close with × or Escape to keep the current viewpoint.
- After revisions are added, open the change count and pick an entry to see it in context. A comparison link such as `#changes/walk/kitchen` opens the matching preset in a branch build. The link records the destination. Custom camera drags stay in the current tab.

## R03 starting points

R01 introduced the model, tour, drawing set and location-based review. R02 aligned the east gate and entrance, opened the route to the living room and added private feedback. R03 relocated Bedroom 3 and the office, added the solar lounge and connected the architectural X-ray to measured schedules.

| Area | Issued design | Useful views in the branch build |
| --- | --- | --- |
| Site and approach | House toward the northwest. East pedestrian gate, porch steps, front opening and foyer align. Separate vehicle access leads to the two-car canopy. | `#changes/site`, `#changes/walk/east-gate`, `#changes/walk/front-door` |
| Ground · A-101 | Living and music nook, Bedroom 1 with bath, common bath, stair, dining, open L-shaped kitchen, utility and garden seat. | `#changes/ground`, `#changes/walk/living`, `#changes/walk/kitchen` |
| First · A-102 | Bedrooms 2 and 3 with baths, family lounge, two balconies and northeast office/theatre with bath. Bedroom 3 looks south and east toward the orchard. | `#changes/first`, `#changes/walk/bedroom-3`, `#changes/walk/orchard-view`, `#changes/walk/office-theatre` |
| Roof · A-103 | Stair pavilion, terrace, garden and lounge shaded by ten reference solar modules. | `#changes/roof`, `#changes/walk/sky-lounge` |
| Garden · S-01 | Tank reservation west of the carport, chicken run and separate guarded pond. | `#changes/walk/tank-access`, `#changes/walk/chicken-run`, `#changes/walk/pond-court` |
| Elevations and section · A-201, A-202, A-301 | Check openings, stair continuity and the relationship between storeys. Pink offsets flag locations for coordination. | `#changes/exterior`, `#changes/xray`, `#changes/offsets` |

The issued house measures 11.80 × 11.50 m. Floor datums are 0, 3.30 and 6.60 m. The approximate enclosed area is 2,964 sq ft including the roof stair. Bearings, levels, landscaping and solar assumptions remain provisional. See [geometry notes](../house/schema.md) and [project assumptions](../README.md#assumptions-and-limits). These are concept views for review.

## Turn feedback into a revision

1. Identify the room, level, viewing direction and requested change. Separate explicit dimensions from estimates or visual references. Keep the parts of R03 that the request leaves unchanged. For a UI request, identify the screen and phone or desktop behaviour.
2. This repository is public. Keep original property photos, private messages, personal details, returned drawings and inbox records out of Git. Use the reference privately and describe the resulting design decision in your own words. A note saved on the tour stays in that browser until explicitly submitted. The Changes list does not read the Netlify inbox or import chat messages.
3. For layout and finishes, edit the authoritative Python model and regenerate the working export. For interface changes, edit the viewer sources. Never write a proposal into the [pinned R03 files](r03/). Keep unissued work distinct from the R03 drawings in Downloads.
4. Add a short public description to [changes.json](changes.json) when the corresponding change is visible. Each item has a `title` for the area, a `detail` explaining what changed from R03 and a `view` to open. Use `ground`, `first`, `roof`, `site`, `exterior`, `xray`, `offsets` or a destination such as `walk/office-theatre`. Enter the part after `#changes/`. The build validates destinations. Keep this list accurate for the latest proposal.
5. Review both sides at the affected destination, from adjacent rooms and in plan. Check paths, door swings, sightlines, labels, quantities and drawings as applicable. Rebuild the hosted and offline HTML together. Keep future work on `vincy-design` until a release is requested.

## Where to edit

| Concern | Source |
| --- | --- |
| Walls, openings, rooms, levels and preset cameras | [design.py](../house/design.py) |
| Site, entries, furniture and detailing | [exterior.py](../house/exterior.py), [interior.py](../house/interior.py), [refine.py](../house/refine.py) |
| Walk constraints, camera overrides and room map | [navigation.js](../web/navigation.js) |
| Finishes, scene assembly and X-ray | [architecture.js](../web/architecture.js), [assembly.js](../web/assembly.js) |
| Comparison and tour controls | [comparison.js](../web/comparison.js), [comparison.css](../web/comparison.css), [app.js](../web/app.js), [viewer template](../web/index.template.html) |
| Drawings, review and private feedback | [viewer notes](../web/README.md), [submission flow](../feedback/README.md) |

The reference scene and offsets are copies of the R03 exports. The builder verifies their checksums. The proposal comes from `output/house/scene.json` and `docs/studies/offsets.json`. Matching exports share one render. A changed export adds the reference to the standalone tour and creates the second 3D scene on demand.

Both sides share the viewer, camera, rendering code and working navigation mesh. The slider compares design data. To review an interface change against the original interface, open the [original R03 tour](https://github.com/JEDIx420/edencottage/raw/f5cf37bd8d8ed35103bcf7614776f8dbf99d4624/output/house/index.html) separately. For moved walls, choose viewpoints clear in both designs and test walking routes on the working model.

Follow the [rebuild instructions](../README.md#rebuild) for affected exports. The [viewer tests](../web/README.md#rebuild-and-test) include a disposable two-design fixture that checks the left and right images independently.
