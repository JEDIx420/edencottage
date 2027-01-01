"""Generate a 1:1 millimetre AutoCAD exchange test from room.json."""
import json
from pathlib import Path

import ezdxf
from ezdxf import bbox, units, zoom
from ezdxf.enums import TextEntityAlignment

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output" / "pilot" / "Room-test.dxf"


def draw(room):
    if room["units"] != "mm":
        raise ValueError("This drawing expects millimetres")
    w, d, t, h = (room[k] for k in ("width", "depth", "wall", "height"))
    over, top = room["roof"]["overhang"], h + room["roof"]["thickness"]
    door, front, side = (room[k] for k in ("front_door", "front_window", "right_window"))
    a, b = door["x"], door["x"] + door["width"]
    c, e = front["x"], front["x"] + front["width"]
    p, q = side["y"], side["y"] + side["width"]
    x = w + 2600  # elevation origin, at the left edge of the finished floor

    doc = ezdxf.new("R2010", units=units.MM)
    m = doc.modelspace()
    for view in ("PLAN", "ELEV"):
        for name, color, weight in (("WALL", 7, 50), ("WIN", 7, 30), ("DOOR", 32, 30),
                                    ("DIMS", 154, 18), ("TEXT", 7, 25)):
            doc.layers.add(f"{view}-{name}", color=color, lineweight=weight)
    doc.layers.add("ELEV-ROOF", color=7, lineweight=40)
    doc.layers.add("ELEV-SLAB", color=8, lineweight=30)
    doc.dimstyles.new("ROOM-MM", dxfattribs=dict(
        dimlfac=1, dimdec=0, dimtxt=92, dimasz=65, dimgap=32, dimtad=1,
        dimexo=45, dimexe=50, dimscale=1, dimtxsty="Standard"))

    def poly(layer, *points, close=True):
        m.add_lwpolyline(points, close=close, dxfattribs={"layer": layer})

    def rect(layer, l, bottom, r, high):
        poly(layer, (l, bottom), (r, bottom), (r, high), (l, high))

    def dim(view, start, end, offset):
        vertical = start[1] != end[1]
        base = (offset, start[1]) if vertical else (start[0], offset)
        m.add_linear_dim(base, start, end, angle=90 if vertical else 0,
                         dimstyle="ROOM-MM", dxfattribs={"layer": view + "-DIMS"}).render()

    # Plan. Interrupt the wall profiles at the three openings.
    poly("PLAN-WALL", (0, 0), (a, 0), (a, t), (t, t), (t, d-t), (w-t, d-t),
         (w-t, q), (w, q), (w, d), (0, d))
    rect("PLAN-WALL", b, 0, c, t)
    poly("PLAN-WALL", (e, 0), (w, 0), (w, p), (w-t, p), (w-t, t), (e, t))
    for name, span, origin, angle in (("FRONT", e-c, (c, t/2), 0),
                                      ("RIGHT", q-p, (w-t/2, p), 90)):
        block = doc.blocks.new("FIXED-" + name)
        block.units = units.MM
        for left, right in ((0, 60), (span/2-25, span/2+25), (span-60, span)):
            block.add_lwpolyline([(left,-30), (right,-30), (right,30), (left,30)], close=True)
        for left, right in ((60, span/2-25), (span/2+25, span-60)):
            block.add_line((left, 0), (right, 0))
        m.add_blockref(block.name, origin, dxfattribs={"rotation": angle, "layer": "PLAN-WIN"})
    hinge, radius = t/2+25, b-a-80
    for jamb in (a, b-40):
        rect("PLAN-DOOR", jamb, hinge-50, jamb+40, hinge)
    rect("PLAN-DOOR", a+40, hinge, a+80, hinge+radius)
    m.add_arc((a+40, hinge), radius, 0, 90, dxfattribs={"layer": "PLAN-DOOR"})
    dim("PLAN", (0, d), (w, d), d+400)
    dim("PLAN", (0, 0), (0, d), -400)
    dim("PLAN", (a, 0), (b, 0), -400)
    dim("PLAN", (c, 0), (e, 0), -400)
    dim("PLAN", (w, p), (w, q), w+400)

    # Front elevation. The slab and roof outlines supply the two horizontal edges.
    rect("ELEV-SLAB", x, -room["slab"], x+w, 0)
    rect("ELEV-ROOF", x-over, h, x+w+over, top)
    for edge in (x, x+w):
        m.add_line((edge, 0), (edge, h), dxfattribs={"layer": "ELEV-WALL"})
    for inset in (0, 40):
        l, r, head = x+a+inset, x+b-inset, door["height"]-inset
        poly("ELEV-DOOR", (l, 0), (l, head), (r, head), (r, 0), close=False)
    rect("ELEV-DOOR", x+b-165, 880, x+b-140, 1420)
    sill, head = front["sill"], front["sill"] + front["height"]
    mid = x + (c+e)/2
    rect("ELEV-WIN", x+c, sill, x+e, head)
    rect("ELEV-WIN", x+c+60, sill+60, mid-25, head-60)
    rect("ELEV-WIN", mid+25, sill+60, x+e-60, head-60)
    dim("ELEV", (x-over, top), (x+w+over, top), top+400)
    dim("ELEV", (x, 0), (x-over, h), x-over-350)
    dim("ELEV", (x+w, 0), (x+w+over, top), x+w+over+350)

    for view, label, center in (("PLAN", "FLOOR PLAN", w/2),
                                ("ELEV", "FRONT ELEVATION", x+w/2)):
        for text, size, y in ((label, 148, -870), ("TEST ONLY / NOT FOR CONSTRUCTION / mm", 74, -1110)):
            m.add_text(text, height=size, dxfattribs={"layer": view+"-TEXT"}).set_placement(
                (center, y), align=TextEntityAlignment.MIDDLE_CENTER)
    box = bbox.extents(m)
    m.dxf.extmin, m.dxf.extmax = box.extmin, box.extmax
    zoom.center(m, box.center, box.size*1.15)
    return doc


if __name__ == "__main__":
    drawing = draw(json.loads((HERE / "room.json").read_text()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    drawing.saveas(OUT, fmt="asc")
    check = ezdxf.readfile(OUT)
    audit = check.audit()
    if audit.has_errors or audit.has_fixes:
        raise ValueError(audit.errors + audit.fixes)
    print(OUT, "mm", [round(dim.get_measurement()) for dim in check.modelspace().query("DIMENSION")])
