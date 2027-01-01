"""Build a synthetic coordination room, then mesh the saved IFC in world metres."""
import json
from pathlib import Path

import ifcopenshell.geom
import ifcopenshell.util.shape as shape
import ifcopenshell.validate
import numpy as np
from ifcopenshell.api import aggregate, context, feature, geometry, project, root, spatial, unit

base = Path(__file__).resolve().parent.parent
spec = json.loads((base / "pilot/room.json").read_text())
assert spec["units"] == "mm"
w, d, h, t, slab = (spec[k] for k in ("width", "depth", "height", "wall", "slab"))
e = spec["roof"]["overhang"]
out = base / "output/pilot/Room-test.ifc"
mesh = base / "tmp/mesh.json"
for path in (out, mesh):
    path.parent.mkdir(exist_ok=True, parents=True)

f = project.create_file(version="IFC4")
f.header.file_name.name = out.name
parent = root.create_entity(f, "IfcProject", name="Room test | Fictional geometry only")
unit.assign_unit(f)  # mm, square metres, cubic metres
model = context.add_context(f, context_type="Model")
body = context.add_context(f, context_type="Model", context_identifier="Body",
                           target_view="MODEL_VIEW", parent=model)
for cls, name in [("IfcSite", "Test site"), ("IfcBuilding", "Sample room"),
                  ("IfcBuildingStorey", "Ground")]:
    storey = root.create_entity(f, cls, name=name)
    aggregate.assign_object(f, products=[storey], relating_object=parent)
    geometry.edit_object_placement(f, product=storey)
    parent = storey
storey.Elevation = 0.


def box(cls, name, x, y, z, length, depth, height, kind=None, rotate=False):
    """Local +X is along the wall. On the right wall +X faces the back."""
    item = root.create_entity(f, cls, predefined_type=kind, name=name)
    if cls != "IfcOpeningElement":
        spatial.assign_container(f, products=[item], relating_structure=storey)
    matrix = np.eye(4)
    if rotate:
        matrix[:2, :2] = [[0, -1], [1, 0]]
    matrix[:3, 3] = (x, y, z)
    geometry.edit_object_placement(f, product=item, matrix=matrix, is_si=False)
    # The helper builds a rectangular extrusion, with dimensions supplied in metres.
    rep = geometry.add_wall_representation(f, context=body, length=length / 1000,
                                           thickness=depth / 1000, height=height / 1000)
    geometry.assign_representation(f, product=item, representation=rep)
    return item


box("IfcSlab", "Floor", 0, 0, -slab, w, d, slab, "FLOOR")
box("IfcSlab", "Roof", -e, -e, h, w + 2*e, d + 2*e, spec["roof"]["thickness"], "ROOF")
front = box("IfcWall", "Front wall", 0, 0, 0, w, t, h)
box("IfcWall", "Back wall", 0, d-t, 0, w, t, h)
box("IfcWall", "Left wall", t, t, 0, d-2*t, t, h, rotate=True)
right = box("IfcWall", "Right wall", w, t, 0, d-2*t, t, h, rotate=True)

void_area = 0
for key in ("front_door", "front_window", "right_window"):
    opening = spec[key]
    side = key == "right_window"
    door = key == "front_door"
    name = key.replace("_", " ").capitalize()
    a, b, z = opening["width"], opening["height"], opening.get("sill", 0)
    x, y = (w, opening["y"]) if side else (opening["x"], 0)
    cut = box("IfcOpeningElement", name + " void", x + (10 if side else 0),
              y - (0 if side else 10), z, a, t+20, b, "OPENING", rotate=side)
    feature.add_feature(f, feature=cut, element=right if side else front)
    thick = 50 if door else 40
    inset = (t - thick) / 2
    fill = box("IfcDoor" if door else "IfcWindow", name, x - (inset if side else 0),
               y + (0 if side else inset), z, a, thick, b, "DOOR" if door else "WINDOW", side)
    fill.OverallWidth, fill.OverallHeight = float(a), float(b)
    if door:
        fill.OperationType = "SINGLE_SWING_LEFT"
    else:
        fill.PartitioningType = "DOUBLE_PANEL_VERTICAL"
    feature.add_filling(f, opening=cut, element=fill)
    void_area += a*b

f.write(str(out))
saved = ifcopenshell.open(str(out))
log = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(saved, log)
assert not log.statements, log.statements
assert len(saved.by_type("IfcRelVoidsElement")) == len(saved.by_type("IfcRelFillsElement")) == 3

settings = ifcopenshell.geom.settings()
settings.set(settings.USE_WORLD_COORDS, True)
parts = []
wall_volume = 0
for part in saved.by_type("IfcBuildingElement"):
    solid = ifcopenshell.geom.create_shape(settings, part)
    if part.is_a("IfcWall"):
        wall_volume += shape.get_volume(solid.geometry)
    parts.append(dict(name=part.Name, type=part.is_a(),
                      verts=shape.get_vertices(solid.geometry).round(9).tolist(),
                      faces=shape.get_faces(solid.geometry).tolist()))
assert len(parts) == 9
expected = (2*(w+d-2*t)*h - void_area) * t / 1e9
assert np.isclose(wall_volume, expected), (wall_volume, expected)
mesh.write_text(json.dumps(parts))
print(f"IFC4 verified. {len(parts)} solids, 3 filled openings, {wall_volume:.4f} m3 net walls.")
