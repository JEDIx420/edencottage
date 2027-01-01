# Eden Cottage interactive tour

Open [the standalone tour](../output/house/index.html) in a WebGL 2 browser. The HTML contains the house, renderer and fonts. Use a browser to open it on the Mac. A phone’s attachment preview may disable scripts. For a phone on a trusted local network, serve only a copy of `index.html` from the Mac and visit that local address in the phone browser.

## Explore

- Drag to orbit, scroll or pinch to zoom, and use a right drag or two fingers to pan.
- Select Ground, First or Roof to lift the higher levels. Tap a label to enter. The tag icon hides the labels. Tap the compass to align the plan with north at the top.
- Walk with the joystick or W A S D and drag to look. Doors and sliding panels open in Walk mode. Use Rooms to jump directly to a space. Selecting a level while walking jumps straight to that floor.
- Approach the stairs from the south passage. Take the west flight up, turn on the landing, then take the east flight up. Reverse the path to go down.
- Start Guided tour for a sequence of room views. Drag or press Stop to explore on your own. The circular arrow resets the exterior.

## Rebuild and test

After regenerating `output/house/scene.json`, run these commands from the project root with Node.js and npm installed.

```sh
npm --prefix web ci
npm --prefix web run build
npm --prefix web test
```

The build reads `scene.json` and overwrites `output/house/index.html` and `docs/index.html`. Testing also requires a local Chrome browser. The test checks room reachability, stairs, the main controls and screenshots in `web/checks`. Keep `node_modules` and `checks` out of delivery packages.

The visualization keeps plan coordinates in metres. Site context, planting, textures, light and furniture are illustrative. Walk mode checks walls, openings, guards and selected tall objects. It allows walking through low furnishings. A professional should check clearances and accessibility separately. Three.js and font license texts are embedded in the HTML.
