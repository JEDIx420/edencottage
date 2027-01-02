# Eden Cottage interactive tour

Open [the standalone tour](../output/house/index.html) in a WebGL 2 browser. The HTML contains the house, renderer and fonts. Use a browser to open it on the Mac. A phone’s attachment preview may disable scripts. For a phone, open the [published site](https://jedix420.github.io/edencottage/). The 3D tour works offline in the local HTML. Downloads and review need the published files or a local server hosting the entire `docs/` folder.

## Compare designs

The regular tour opens V04. The pending [V06 frontage study](https://jedix420.github.io/edencottage/frontage/) compares the plot, entrance and room areas. Its [airflow diagram](https://jedix420.github.io/edencottage/airflow/) carries the V05 opening pairs into the revised rooms. [Changes](https://jedix420.github.io/edencottage/#changes) compares that accepted design on the left with [Vincy’s working proposal](https://jedix420.github.io/edencottage/#changes/vincy/first) on the right. After promotion both sides match until more work is added. Use the change count to see accepted and pending items, or [compare R03 and V03](https://jedix420.github.io/edencottage/r03.html#changes) in the archive. Closing Changes restores the current design. See the [revision workflow](../vincy/README.md).

In Vincy Design, **Close curtains** previews blackout drapes and short blinds throughout the house except in bathrooms. **Open curtains** restores the view. Walk toward the [kitchen partition](https://jedix420.github.io/edencottage/#changes/vincy/walk/dining-slider) to see the glass slide toward the fridge. The [automatic vehicle gate](https://jedix420.github.io/edencottage/#changes/vincy/walk/vehicle-gate) has an Open gate preview in place of the curtain control. These controls affect the proposal only.

## Explore

- Drag to orbit, scroll or pinch to zoom, and use a right drag or two fingers to pan.
- Select Ground, First or Roof to lift the higher levels. Tap a label to enter. The tag icon hides the labels. Tap the compass to align the plan with north at the top.
- Walk with the joystick or W A S D and drag to look. Vincy doors swing as you approach and close behind you. Choose the [utility security door](https://jedix420.github.io/edencottage/#changes/vincy/walk/security-door) or [bedroom doors](https://jedix420.github.io/edencottage/#changes/vincy/walk/private-doors) to inspect them. Select Cinema for the lowered office screen. Use Rooms to jump directly to a space. Selecting a level while walking jumps straight to that floor.
- In the current house approach the stairs from the east, climb west on the south flight, then turn back on the north flight. In R03 approach the stairs from the south passage. Take the west flight up, turn on the landing, then take the east flight up. Reverse the path to go down.
- Walk from **East gate** through the pedestrian gate and foyer, continue west past the stair and turn north toward Living. Exterior destinations include the carport, tank access, chicken run and pond. Use the compass in the All view to see the entire property.
- Start Guided tour for a sequence of room views. Drag or press Stop to explore on your own. The circular arrow resets the exterior.

- Select **X-ray** to turn individual parts on and off. **Wall offsets** compares upper axes with the floor below. Choose **Services** for electrical, cold and hot water, sanitary, rain and AC routes. The layers panel folds for small screens. Select **Find septic** to inspect the north lawn option. The individual network links are #power, #cold, #hot, #waste, #rain and #ac. Service and septic overlays are available only for V04. The V06 proposal needs new routes and septic siting. A point or line can be picked to read the label. Use **Fit view** after panning to frame the enabled routes. In normal orbit a Fit shortcut appears after a pan or zoom. Select **Reset** to return to the finished building.
- From Downloads, open the energy calculator, planning review, quantities or family film. These are part of the same website. The solar calculation stays in the browser.
- Five chickens walk and peck in the rear garden. Reduced-motion settings keep the flock still. The static render exports retain a single pose.

## Line drawings

Open [Plans](https://jedix420.github.io/edencottage/lines/) to choose a plan, elevation, section or entry detail. Select the ruler and pick two points. Snap is on by default. Units include millimetres, metres and feet with inches. Measurements refer to the drawing geometry. Use the CAD dimensions for design work and verify with a survey. The review shortcut brings a marked point to the matching V04 sheet. Zoom and pan on the canvas stay separate from browser page gestures.

## Drawing review

Open [Downloads](https://jedix420.github.io/edencottage/#downloads) and tap the title of one of seven sheets. [Ground floor](https://jedix420.github.io/edencottage/#review/A-101) opens A-101 directly. Use the zoom buttons, wheel or pinch. Drag to pan, then tap to pin a location. For keyboard access, focus the drawing, zoom with + or −, use the arrow keys and press Enter to pin at the centre. A second tap moves a pin while the editor is open. Select a saved pin or its note to edit or delete it.

Choose **Send feedback** or open [Feedback](https://jedix420.github.io/edencottage/#feedback). To send a general suggestion, type in the box. To include existing pins, check the list and keep **Include saved notes** on. The optional reviewer name is shared between the two panels. Click **Submit feedback** to send to the private inbox. Keep the reference in case you need to follow up. Direct submission is available on the published site.

**Marked PDF** keeps the A3 sheets with numbered markers and adds a linked A4 log for each reviewed sheet. Send the downloaded PDF by email or messaging. Compatible phones also offer **Share marked PDF**. **Copy notes** includes links with the sheet ID and coordinates measured from its top-left corner. These fractions identify positions on the sheet, not dimensions on site. Copying a location URL alone does not transfer the note text.

Saved notes and the optional reviewer name use local browser storage for this revision. They can be lost if browser data is cleared. Save and send the PDF before using **Clear this review** on a shared device. Submission loads a separate form on demand and sends the fields selected in the Feedback pane to Netlify Forms. General comments are held in the open tab. See [the feedback guide](../feedback/README.md).

## Rebuild and test

Use Node.js and npm from the project root. The checked-in drawings are sufficient to build the viewer. After a design is accepted, rebuild the current package using `.venv/bin/python house/publish.py` as described in the [project README](../README.md).

```sh
npm --prefix web ci
python3 house/vincy.py
node web/check-vincy.mjs
npm --prefix web run build
npm --prefix web test
node web/check-changes.mjs
node web/check-feedback.mjs
node web/check-current.mjs
node web/check-r03.mjs
```

The comparison check uses the standalone viewer and builds a temporary design with a different finish to verify each side pixel by pixel. Use `node web/check-changes.mjs --webkit` for a second browser engine when Playwright WebKit is installed.

The build reads the accepted exports, working proposal, offsets and change list under `vincy/` and download sizes under `docs/current/`, overwrites `output/house/index.html` and `docs/index.html`, and bundles the on-demand `docs/current/review-pdf.js` module. Testing also requires a local Chrome browser. The test checks room reachability, stairs, the main controls and screenshots in `web/checks`. Keep `node_modules` and `checks` out of delivery packages.

To test downloads, serve the site locally in one terminal.

```sh
python3 -m http.server --bind 127.0.0.1 --directory docs 8341
```

In a second terminal, run `node web/check-frontage.mjs` and `node web/check-airflow.mjs` to check the two V06 studies. Then run `node web/check-library.mjs`. It compares the 25 drawing and model downloads and seven review resources with local files, checks deep links and pin persistence, and validates the marked PDF in Chrome and, if installed, Playwright WebKit. Pass the published URL as the first argument to repeat against GitHub Pages using a fresh browser profile.

The visualization keeps plan coordinates in metres. Site context, planting, textures, light and furniture are illustrative. Walk mode checks walls, openings, guards and major furniture, including sofas and dining chairs. Decorative items and vegetation remain illustrative. A professional should check clearances and accessibility separately. Three.js and font license texts are embedded in the HTML.
