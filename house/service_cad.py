"""Editable model-space coordination overlay in mm at the Plans.dxf ground-floor origin."""

import json
from math import dist

import ezdxf
from check_services import check
from ezdxf import units
from services import MODEL, OUT, ROOT, SITE, build

TARGET = ROOT / "docs/current/Services-V04.dxf"
APP = "EDEN_V04"
# ACI colours stay distinguishable in light and dark CAD backgrounds.
SYSTEMS = {
    "power": ("E-POWER", 30),
    "cold": ("P-COLD", 150),
    "hot": ("P-HOT", 10),
    "waste": ("P-SANITARY", 200),
    "rain": ("P-RAIN", 100),
    "ac": ("M-CONDENSATE", 130),
}
SEPTIC = "P-SEPTIC"
NOTE = "G-KEY"
TAGS = ("ID", "SYSTEM", "KIND", "DESCRIPTION", "ANCHOR")


def mm(p):
    x, y, z = p
    return tuple(round(1000 * v, 4) for v in (x, -y, z))


def tag(entity, kind, label, code=""):
    entity.set_xdata(APP, [(1000, s) for s in [kind, label, code, "V04 coordination study"]])
    return entity


def wire(m, layer, label, bounds):
    """3D edges preserve wall breaks, levels and opening heads."""
    a, b, c, d, e, f = bounds
    rings = []
    for z in (c, f):
        ring = [mm((x, y, z)) for x, y in [(a, b), (d, b), (d, e), (a, e)]]
        rings.append(ring)
        tag(m.add_polyline3d(ring, close=True, dxfattribs={"layer": layer}), "REFERENCE", label)
    for low, high in zip(*rings):
        tag(m.add_line(low, high, dxfattribs={"layer": layer}), "REFERENCE", label)


def context(doc, data):
    m = doc.modelspace()
    for name in ["A-SITE", "A-GROUND", "A-FIRST", "A-ROOF", "A-SLAB", "A-HEAD", "A-STAIRS", "A-FITTINGS", "A-TANK"]:
        layer = doc.layers.add(name, color=8 if name != "A-TANK" else 151, lineweight=13)
        if name in ("A-FIRST", "A-ROOF", "A-SLAB", "A-HEAD", "A-STAIRS", "A-FITTINGS"):
            layer.off()
    doc.layers.add(SEPTIC, color=24, lineweight=35)

    def loop(points, label):
        coords = [mm((*p, SITE["grade"])) for p in points]
        tag(m.add_polyline3d(coords, close=True, dxfattribs={"layer": "A-SITE"}), "SITE", label)

    loop(MODEL["plot"], "Concept boundary pending survey")
    loop(MODEL["road"], "East lane")
    for key in ["run", "pondGuard", "coop", "vehicleGate"]:
        a, b, c, d = SITE[key]
        loop([(a, b), (c, b), (c, d), (a, d)], key)
    a, _, c, _ = SITE["pedestrianGate"]
    b, d = SITE["walkGate"]
    loop([(a, b), (c, b), (c, d), (a, d)], "Pedestrian opening excluding parcel panel")
    for o in MODEL["objects"]:
        if o["name"] == "Wall":
            layer = ("A-GROUND", "A-FIRST", "A-ROOF")[o["level"]]
        elif o["name"] in ("Sill wall", "Header", "Window reveal", "Head trim"):
            layer = "A-HEAD"
        elif o["name"] in ("Floor slab", "Stair pavilion roof", "Carport roof"):
            layer = "A-SLAB"
        elif o["name"] in ("Half landing", "Stair tread"):
            layer = "A-STAIRS"
        elif o["name"] in ("Utility tread", "Porch tread"):
            layer = "A-GROUND"
        elif o["name"] in ("Rack arm", "Rack drop", "Clothes line", "Handrail", "Safety glazing", "Rail post",
                           "Gate cap", "Gate canopy", "Gate lining", "Gate motor", "Gate sensor", "Sconce"):
            layer = "A-FITTINGS"
        elif o["name"] in ("Gate pier", "Carport post", "Parcel panel", "Pedestrian gate", "Vehicle gate"):
            layer = "A-SITE"
        elif o["name"] in ("Buried tank", "Tank cover", "Tank hatch"):
            layer = "A-TANK"
        else:
            continue
        if o["name"] == "Tank hatch":
            tag(
                m.add_circle(mm(o["center"]), 500 * o["size"][0], dxfattribs={"layer": layer}),
                "COVER",
                "Water storage hatch",
            )
            continue
        assert o["kind"] == "box" and not o.get("angle") and not o.get("tilt")
        bounds = [c + side * s / 2 for side in (-1, 1) for c, s in zip(o["center"], o["size"])]
        wire(m, layer, o["name"], bounds)
    reserve = data["septic"]
    wire(m, SEPTIC, "ST-01 | North reserve only | depth illustrative", reserve["bounds"])
    for i, point in enumerate(reserve["covers"], 1):
        tag(m.add_circle(mm(point), 310, dxfattribs={"layer": SEPTIC}), "COVER", f"ST-01 access {i}")
    a, b = reserve["bounds"][:2]
    m.add_text("ST-01   RESERVE", height=138, dxfattribs={"layer": SEPTIC}).set_placement(
        mm((a + 0.25, b + 0.35, -0.4))
    )
    m.add_text("WATER   RESERVE", height=161, dxfattribs={"layer": "A-TANK"}).set_placement(
        mm((0.50, 18, -0.32))
    )


def symbol(doc, kind):
    name = "EC-" + kind.upper()
    if name in doc.blocks:
        return name
    blk = doc.blocks.new(name)
    if kind in ("hub", "access", "vent"):
        blk.add_lwpolyline([(-101, -101), (101, -101), (101, 101), (-101, 101)], close=True)
    else:
        blk.add_circle((0, 0), 65)
    if kind in ("light", "drain", "hub", "vent"):
        blk.add_line((-46, -46), (46, 46))
        blk.add_line((-46, 46), (46, -46))
    elif kind == "switch":
        blk.add_line((0, 0), (95, 95))
    elif kind == "outlet":
        for x in (-20, 20):
            blk.add_line((x, -40), (x, 40))
    else:
        blk.add_circle((0, 0), 23)
    for i, field in enumerate(TAGS):
        # Hidden, editable INSERT properties. Show via block attribute editor.
        blk.add_attdef(field, insert=(125, -135 * i), height=88, dxfattribs={"flags": 1})
    return name


def attributes(net, node, index):
    anchor = node.get("anchor")
    values = [
        f"{net['id'].upper()}-{index:03d}",
        net["title"],
        node["kind"],
        node["label"],
        f"{anchor['name']} | level {anchor['level']}" if anchor else "Provisional location",
    ]
    return dict(zip(TAGS, values))


def systems(doc, data):
    m = doc.modelspace()
    for net in data["systems"]:
        layer, colour = SYSTEMS[net["id"]]
        doc.layers.add(layer, color=colour, lineweight=35)
        doc.layers.add(layer + "-ID", color=colour, lineweight=13).off()
        attr = {"layer": layer}
        for i, route in enumerate(net["routes"], 1):
            coords = [mm(p) for p in route["points"]]
            tag(m.add_polyline3d(coords, dxfattribs=attr), "ROUTE", route["label"], f"{layer}-R{i:03d}")
        for i, node in enumerate(net["nodes"], 1):
            xyz = mm(node["at"])
            values = attributes(net, node, i)
            marker = m.add_blockref(symbol(doc, node["kind"]), xyz, dxfattribs=attr)
            marker.add_auto_attribs(values)
            for a in marker.attribs:
                a.dxf.layer = layer
            tag(marker, "POINT", node["label"], values["ID"])
            m.add_text(values["ID"], height=78, dxfattribs={"layer": layer + "-ID"}).set_placement(
                (xyz[0] + 121, xyz[1] + 93, xyz[2])
            )


def legend(doc, data):
    # Keep all instructions east of the lane so CAD overlay and takeoffs remain clean.
    doc.layers.add(NOTE, color=7, lineweight=18)
    m = doc.modelspace()

    def label(y, s, h=218, x=20500, c=7):
        m.add_text(s, height=h, dxfattribs={"layer": NOTE, "color": c}).set_placement((x, y))

    def rule(y):
        m.add_line((20500, y), (36500, y), dxfattribs={"layer": NOTE, "color": 8})

    label(4230, "EDEN COTTAGE    /    V04", 530)
    label(3320, "BUILDING SERVICES    /    3D STUDY", 340)
    label(2350, "CONCEPT ONLY    /    PROFESSIONAL DESIGN REQUIRED", 235, c=10)
    rule(1730)
    label(980, "01    MODEL SPACE   /   1:1   /   MILLIMETRES", 245)
    label(340, "+X east    +Y north    +Z up    /    Origin at northwest ground-floor corner")
    label(-210, "Levels    0 ground    /    +3300 first    /    +6600 terrace")
    label(-760, "All floors stack. For Plans.dxf shift first and roof overlays +20000 and +40000 X.")
    rule(-1290)
    label(-2020, "02    LAYER KEY", 245)
    label(-2020, "3D ROUTES", 190, 30500)
    label(-2020, "POINTS", 190, 34000)
    for i, net in enumerate(data["systems"]):
        y = -2820 - 720 * i
        layer, c = SYSTEMS[net["id"]]
        m.add_line(
            (20500, y + 96), (21400, y + 96), dxfattribs={"layer": NOTE, "color": c, "lineweight": 50}
        )
        label(y, layer, 215, 21700, c)
        label(y, net["title"], 215, 26500)
        label(y, str(len(net["routes"])), 215, 30500)
        label(y, str(len(net["nodes"])), 215, 34000)
    label(-7450, "P-SEPTIC    ST-01   /   Proposed north lawn reserve with two access lids", 220, c=24)
    label(-8220, "A-*    Upper levels, slabs, heads, stairs and fittings initially off.")
    label(-8770, "*-ID    Optional point labels. Isolate one system and orbit to inspect.")
    label(-9320, "Select marker blocks for labels, object references and point IDs.")
    label(-9870, "3D polylines carry route names and IDs in EDEN_V04 extended data.")
    rule(-10400)
    label(-11120, "03    OPEN COORDINATION ITEMS", 245)
    for i, s in enumerate(
        [
            "Routes, depths and equipment locations are illustrative. Confirm levels and footing gaps.",
            "Verify circuits, protection, earthing, pipe sizes, vents, gradients and service clearances.",
            "Check public connections, pressure, filter, recharge, overflow and AC drainage.",
            "Confirm sewer availability, on-site and neighbouring wells, groundwater and truck access.",
            "No septic size or effluent route is approved. Obtain soil and sanitary design review.",
            "Architectural wireframes reference V04 only. Replace the parcel outline with a site survey.",
        ]
    ):
        label(-11890 - i * 550, s, 210)
    rule(-15100)
    label(-16100, "N", 300, 20750)
    m.add_lwpolyline(
        [(20900, -17900), (20900, -16370), (20720, -16850), (21080, -16850), (20900, -16370)],
        dxfattribs={"layer": NOTE},
    )
    for n in range(6):
        x = 23500 + n * 1000
        m.add_line((x, -17700), (x, -17450), dxfattribs={"layer": NOTE})
        label(-17200, str(n), 165, x)
    m.add_line((23500, -17700), (28500, -17700), dxfattribs={"layer": NOTE})
    label(-17700, "METRES", 185, 29000)


def verify(data):
    d = ezdxf.readfile(TARGET)
    audit = d.audit()
    assert not audit.errors and not audit.fixes, (audit.errors, audit.fixes)
    assert d.units == units.MM
    m = d.modelspace()
    routes = points = vertices = 0
    for net in data["systems"]:
        layer = SYSTEMS[net["id"]][0]
        lines = [e for e in m if e.dxf.layer == layer and e.dxftype() == "POLYLINE"]
        inserts = [e for e in m if e.dxf.layer == layer and e.dxftype() == "INSERT"]
        assert len(lines) == len(net["routes"]) and len(inserts) == len(net["nodes"])
        for entity, route in zip(lines, net["routes"]):
            assert entity.is_3d_polyline and not entity.is_closed
            assert entity.get_xdata(APP)[1].value == route["label"]
            coords = list(entity.points())
            assert len(coords) == len(route["points"])
            assert all(dist(a, mm(b)) < 1e-5 for a, b in zip(coords, route["points"]))
            vertices += len(coords)
        for i, (block, node) in enumerate(zip(inserts, net["nodes"]), 1):
            assert dist(block.dxf.insert, mm(node["at"])) < 1e-5
            assert attributes(net, node, i) == {a.dxf.tag: a.dxf.text for a in block.attribs}
        routes += len(lines)
        points += len(inserts)
    lids = [e for e in m if e.dxf.layer == SEPTIC and e.dxftype() == "CIRCLE"]
    assert len(lids) == 2 and all(
        dist(e.dxf.center, mm(p)) < 1e-5 for e, p in zip(lids, data["septic"]["covers"])
    )
    print(
        f"{TARGET.name} verified {routes} routes, {vertices} vertices, {points} attributed points and two lids"
    )


def main():
    data = build()
    check(data)
    assert json.loads(OUT.read_text()) == json.loads(json.dumps(data)), "Regenerate services.py first"
    d = ezdxf.new("R2010", units=units.MM)
    d.appids.add(APP)
    d.header["$MEASUREMENT"] = 1
    context(d, data)
    systems(d, data)
    legend(d, data)
    d.set_modelspace_vport(height=52200, center=(16900, -13300))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    d.saveas(TARGET)
    verify(data)


if __name__ == "__main__":
    main()
