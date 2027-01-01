# Rebuilding the file test

This is a small, reproducible exchange test for a fictional room, with a plan and one elevation. The house needs a surveyed site and its own model. No structural assumptions in this sample should be used on site.

## Sources and generated files

- `room.json` holds the sample dimensions in millimetres. The origin is the front left outside corner at floor level. Positive Y points to the rear. Positive Z points up. There is no geographical orientation.
- `model.py` builds an IFC4 model with walls, slabs, openings, a door and two windows, reopens it, checks the objects and wall volume and extracts its geometry in metres to `tmp/mesh.json`.
- `drawing.py` reads the same room dimensions and writes an R2010 model-space DXF with layers, window blocks, text and native dimensions. It is specific to these views. `guide.py` reads the DXF back to draw the PDF linework and measured dimensions. The title and labels are typeset separately.
- `scene.py` takes the IFC mesh and adds presentation details. The .blend file is the still scene. The script animates the camera and lifts the roof at render time. The frames are encoded by `video.sh`. The furniture and finishes are for illustration. The GLB and USDZ use the exterior view with its roof in place.
- `mobile.py` exports USDZ and checks the bounds of both models after reimport. `check.py` compares the DXF, IFC and PDFs, tries a window edit, checks the fillable form and decodes the MP4 if present.

Regenerating the pilot replaces its exports, including the blank guide. Save any completed brief or edited files elsewhere first. Each rebuild creates new IFC identities. Never run this generator against a real house file. Keep the pilot separate from the project's authoritative IFC.

## Local commands

The environment was built using uv, CPython 3.12 and the pinned dependencies. Blender uses its bundled Python. The guide uses the PT Sans and PT Serif fonts available in this Mac's supplemental fonts folder. Run from the project root. The first two lines are only needed to recreate the environment.

```sh
uv venv --python 3.12 .venv
uv pip install -r pilot/requirements.txt
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
.venv/bin/python pilot/model.py
.venv/bin/python pilot/drawing.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P pilot/scene.py
"$BLENDER" -b --factory-startup output/pilot/Room-test.blend --python-exit-code 1 -P pilot/mobile.py
.venv/bin/python pilot/guide.py
sh pilot/video.sh
.venv/bin/python pilot/check.py
.venv/bin/python pilot/package.py
```

To resume an interrupted animation, run the video command again. After changing the scene or dimensions, move any prior `tmp/frames` folder aside first so the encoder only uses new frames. The generated files are under `output/pilot`. The family brief and guide go to `output/pdf`. The script does not change any system settings or need a Blender add-on.

The test validates local file structure, scale and selected values. It cannot confirm compatibility with an engineer's particular AutoCAD configuration, phone viewer or local building regulations.
