# Vincy Design

Vincy Design collects revisions to Eden Cottage in Thirumala. The comparison starts with the house exactly as issued in [Concept R03](https://github.com/JEDIx420/edencottage/commit/f5cf37bd8d8ed35103bcf7614776f8dbf99d4624). The first requested change was the review interface itself. No changes to the house were specified at setup.

## Review a proposal

Open [Changes](https://jedix420.github.io/edencottage/#changes) on a phone or computer. The [regular tour](https://jedix420.github.io/edencottage/) starts with R03. Tap **Changes** below **Downloads** on a phone or beside it on a computer. Both versions run in the browser.

- **Current · R03** fills the screen with the original model. **Vincy Design** shows the working model.
- [Rooms](https://jedix420.github.io/edencottage/#changes/rooms) shows floor areas in square feet to one decimal place in both views. The source model and issued drawings retain their metric units.
- **Split** places R03 on the left and Vincy Design on the right. Drag the handle or focus it and use the arrow keys. Press Split again to centre it.
- Orbit, walk, choose a level or jump through Rooms. Both sides use the same camera. X-ray uses the same layer switches on both sides. Close with × or Escape to return to R03 at the same viewpoint.
- After revisions are added, open the change count and pick an entry to see it in context. A comparison link such as [Kitchen](https://jedix420.github.io/edencottage/#changes/walk/kitchen) opens the matching preset. The link records the destination. Custom camera drags stay in the current tab.

## R03 starting points

R01 introduced the model, tour, drawing set and location-based review. R02 aligned the east gate and entrance, opened the route to the living room and added private feedback. R03 relocated Bedroom 3 and the office, added the solar lounge and connected the architectural X-ray to measured schedules.

| Area | Issued design | Comparison links |
| --- | --- | --- |
| Site and approach | House toward the northwest. East pedestrian gate, porch steps, front opening and foyer align. Separate vehicle access leads to the two-car canopy. | [Site](https://jedix420.github.io/edencottage/#changes/site), [East gate](https://jedix420.github.io/edencottage/#changes/walk/east-gate), [Front door](https://jedix420.github.io/edencottage/#changes/walk/front-door) |
| Ground · A-101 | Living and music nook, Bedroom 1 with bath, common bath, stair, dining, open L-shaped kitchen, utility and garden seat. | [Ground](https://jedix420.github.io/edencottage/#changes/ground), [Living](https://jedix420.github.io/edencottage/#changes/walk/living), [Kitchen](https://jedix420.github.io/edencottage/#changes/walk/kitchen) |
| First · A-102 | Bedrooms 2 and 3 with baths, family lounge, two balconies and northeast office/theatre with bath. Bedroom 3 looks south and east toward the orchard. | [First](https://jedix420.github.io/edencottage/#changes/first), [Bedroom 3](https://jedix420.github.io/edencottage/#changes/walk/bedroom-3), [Orchard view](https://jedix420.github.io/edencottage/#changes/walk/orchard-view), [Office / theatre](https://jedix420.github.io/edencottage/#changes/walk/office-theatre) |
| Roof · A-103 | Stair pavilion, terrace, garden and lounge shaded by ten reference solar modules. | [Roof](https://jedix420.github.io/edencottage/#changes/roof), [Sky lounge](https://jedix420.github.io/edencottage/#changes/walk/sky-lounge) |
| Garden · S-01 | Tank reservation west of the carport, chicken run and separate guarded pond. | [Tank access](https://jedix420.github.io/edencottage/#changes/walk/tank-access), [Chicken run](https://jedix420.github.io/edencottage/#changes/walk/chicken-run), [Pond court](https://jedix420.github.io/edencottage/#changes/walk/pond-court) |
| Elevations and section · A-201, A-202, A-301 | Check openings, stair continuity and the relationship between storeys. Pink offsets flag locations for coordination. | [Exterior](https://jedix420.github.io/edencottage/#changes/exterior), [X-ray](https://jedix420.github.io/edencottage/#changes/xray), [Offsets](https://jedix420.github.io/edencottage/#changes/offsets) |

The issued house measures 11.80 × 11.50 m. Floor datums are 0, 3.30 and 6.60 m. The approximate enclosed area is 2,964 sq ft including the roof stair. Bearings, levels, landscaping and solar assumptions remain provisional. See [geometry notes](../house/schema.md) and [project assumptions](../README.md#assumptions-and-limits). These are concept views for review.

## Turn feedback into a revision

1. Build on the latest Vincy Design proposal on `vincy-design`. Identify the room, level, viewing direction and requested change. Preserve earlier revisions unless the new feedback supersedes them. Use photos as visual references and distinguish explicit dimensions from estimates. If a photo could imply several different changes, clarify the intent before changing that part of the design. For a UI request, identify the screen and phone or desktop behaviour.
2. This repository is public. Keep original property photos, private messages, personal details, returned drawings and inbox records out of Git. Use the reference privately and describe the resulting design decision in your own words. A note saved on the tour stays in that browser until explicitly submitted. The Changes list does not read the Netlify inbox or import chat messages.
3. For layout and finishes, edit the authoritative Python model and regenerate the working export. For interface changes, edit the viewer sources. Never write a proposal into the [pinned R03 files](r03/). Keep unissued work distinct from the R03 drawings in Downloads.
4. Add a short public description to [changes.json](changes.json) when the corresponding change is visible. Each item has a `title` for the area, a `detail` explaining what changed from R03 and a `view` to open. Use `rooms`, `ground`, `first`, `roof`, `site`, `exterior`, `xray`, `offsets` or a destination such as `walk/office-theatre`. Enter the part after `#changes/`. The build validates destinations. Keep this list accurate for the latest proposal.
5. Review both sides at the affected destination, from adjacent rooms and in plan. Check paths, door swings, sightlines, labels, quantities and drawings as applicable. Rebuild and test the hosted and offline HTML together. Commit the proposal on `vincy-design`.
6. Publish the tested comparison for each requested revision through GitHub Pages on `main`. Keep the normal tour, issued downloads and pinned reference on R03. Preserve unrelated work on both branches.
7. After deployment, open the live comparison at phone width. Check the affected view, the divider and both versions. Verify that the regular tour and closing Changes show R03. Share a direct link to the affected view and a short summary of the revision.

## Where to edit

| Concern | Source |
| --- | --- |
| Walls, openings, rooms, levels and preset cameras | [design.py](../house/design.py) |
| Site, entries, furniture and detailing | [exterior.py](../house/exterior.py), [interior.py](../house/interior.py), [refine.py](../house/refine.py) |
| Walk constraints, camera overrides and room map | [navigation.js](../web/navigation.js) |
| Finishes, scene assembly and X-ray | [architecture.js](../web/architecture.js), [assembly.js](../web/assembly.js) |
| Comparison and tour controls | [comparison.js](../web/comparison.js), [comparison.css](../web/comparison.css), [app.js](../web/app.js), [viewer template](../web/index.template.html) |
| Drawings, review and private feedback | [viewer notes](../web/README.md), [submission flow](../feedback/README.md) |

The reference scene and offsets are copies of the R03 exports. The builder verifies their checksums. The proposal comes from `output/house/scene.json` and `docs/studies/offsets.json`. Matching exports share one render. The default tour always loads the pinned reference. A changed export adds the proposal to the HTML and creates its 3D scene on demand when comparing.

Both sides share the viewer, camera, rendering code and R03 walking routes. The slider compares design data. To review an interface change against the original interface, open the [original R03 tour](https://github.com/JEDIx420/edencottage/raw/f5cf37bd8d8ed35103bcf7614776f8dbf99d4624/output/house/index.html) separately. For moved walls, choose viewpoints clear in both designs and test walking routes on the working model separately.

Follow the [rebuild instructions](../README.md#rebuild) for affected exports. The [viewer tests](../web/README.md#rebuild-and-test) include a disposable two-design fixture that checks the left and right images independently.
