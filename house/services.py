"""V04 service corridors. Coordinates in metres, X east, Y south, Z up from GF.

This is an independent overlay on the accepted house. Crossings represent service
zones, not penetrations or installation details. No dimensions are conduit/pipe
sizes, invert levels, circuit schedules, hydraulic design or tank specifications.
Run with .venv/bin/python house/services.py from the repository root.
"""

import json
from itertools import pairwise
from math import dist
from pathlib import Path

from shapely.geometry import Point, Polygon, box

if __package__:
    from .site_options import LIDS, SEPTIC
else:
    from site_options import LIDS, SEPTIC

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "vincy/accepted/scene.json").read_text())
OUT = ROOT / "output/house/services.json"
SITE = MODEL["site"]
assert (MODEL["revision"], MODEL["width"], MODEL["depth"], MODEL["heights"]) == (
    "V04",
    11.8,
    12.5,
    [0, 3.3, 6.6],
), "Coordinate revised house before issuing services"
assert MODEL == json.loads((OUT.parent / "scene.json").read_text())
assert SITE["rainReserveLitres"] == 6500

# Keep construction-dependent assumptions in the data even when exported alone.
REFERENCES = [
    {
        "title": "KMBR 2019, original Rules 75 and 76, read with amendments",
        "url": "https://noc.fire.kerala.gov.in/assets/uploads/KMBR-2019.pdf#page=93",
    },
    {
        "title": "CPHEEO sewerage manual, Part B, chapter 10, on-site systems",
        "url": "https://cpheeo.gov.in/upload/uploadfiles/files/operation_chapter10.pdf",
    },
    {
        "title": "Central Electricity Authority, safety and electric supply regulations",
        "url": "https://www.cea.nic.in/regulations-subcategory/51acc191-a790-434e-aad2-43e631c1b3ed?lang=en",
    },
]
NOTES = [
    (
        "Only the architectural objects referenced by anchor are from the accepted model. "
        "All routes, connection points, equipment positions and levels are provisional."
    ),
    (
        "Routes show space to coordinate. Verify surveyed levels, foundations, access, "
        "sleeves, waterproofing, service separation and opening clearances before design."
    ),
    (
        "Electrical lines group circuits by corridor. A licensed team must design loads, "
        "earthing, protection, wet zones, isolation, PV interface, wiring and clearances."
    ),
    (
        "Confirm public water availability, storage, pressure, backflow protection, treatment "
        "and local heater locations. Rainwater stays separate from the domestic inlet."
    ),
    (
        "Only selected roof catchments feed an assumed isolated rain compartment. Verify "
        "falls, outlets, filter, first flush, recharge, bypass, overflow and site runoff."
    ),
    (
        "Combined sanitary treatment is conditional. Verify sewer availability first, fixture "
        "loads, kitchen grease control, traps, inspection access, vents, levels and safe disposal. "
        "The site slope is unmeasured. The drawn drops cannot prove gravity flow."
    ),
    (
        "Vent lines stop at roof coordination points. Terminations above occupied terraces, "
        "windows and air intakes need professional design. No effluent outlet is implied."
    ),
    (
        "Three bedroom ACs are assumed. Confirm head locations, plant, refrigerant routes, "
        "traps and condensate disposal. Collection points do not indicate permission to drain."
    ),
]


def objects(name, level=None, room=None):
    """Use scene object positions rather than room centres as points of service."""
    for obj in MODEL["objects"]:
        if obj["name"] != name or level is not None and obj["level"] != level:
            continue
        x, y, _z = obj["center"]
        if room:
            a, b, c, d = next(r["rect"] for r in MODEL["rooms"] if r["name"] == room)
            if not (a < x < c and b < y < d):
                continue
        yield obj


def get(name, level=None, room=None, pred=lambda o: True):
    hits = [o for o in objects(name, level, room) if pred(o)]
    assert len(hits) == 1, (name, level, room, hits)
    return hits[0]


def pt(p):
    return tuple(round(v, 5) for v in p)


class Network:
    def __init__(self, key, title, note):
        self.id, self.title, self.note = key, title, note
        self.nodes, self.routes = [], []

    def node(self, label, kind, at, obj=None):
        at = pt(at)
        item = {"label": label, "kind": kind, "at": at}
        if obj:
            item["anchor"] = {"name": obj["name"], "level": obj["level"], "center": obj["center"]}
        self.nodes.append(item)
        return at

    def route(self, label, *points):
        coords = []
        for p in points:
            p = pt(p)
            if not coords or p != coords[-1]:
                coords.append(p)
        assert len(coords) > 1, (label, coords)
        self.routes.append({"label": label, "points": coords})

    def split_taps(self):
        """Make all branches meet at explicit vertices, including tees along headers."""
        taps = {p for r in self.routes for p in r["points"]} | {n["at"] for n in self.nodes}
        for r in self.routes:
            points = []
            for a, b in pairwise(r["points"]):
                length = dist(a, b)
                inner = [
                    p for p in taps if p != a and p != b and abs(dist(a, p) + dist(p, b) - length) < 1e-10
                ]
                points.extend([a] + sorted(inner, key=lambda p: dist(a, p)))
            r["points"] = points + [b]


def septic_site():
    # Reserve on the north lawn, kept clear of the driveway, water store and run.
    # Top and bottom are visual envelopes only. No capacity has been assigned.
    bounds = (*SEPTIC[:2], -2.75, *SEPTIC[2:], -0.53)
    covers = [(*p, -0.42) for p in LIDS]
    reserve = box(*bounds[:2], *bounds[3:5])
    plot = Polygon(MODEL["plot"])
    assert plot.contains(reserve)
    for region in [*SITE["courts"], SITE["run"], SITE["pondGuard"], SITE["tank"]]:
        assert reserve.disjoint(box(*region))
    for p in MODEL["plants"]:
        assert reserve.distance(Point(p["x"], p["y"])) > 0.3
    for cover in covers:
        assert reserve.contains(Point(*cover[:2]).buffer(0.32))
    # Rail and slab edges differ. Use the physical slab in the setback review.
    north_slab = get("Floor slab", 1, pred=lambda o: o["center"][1] < 0)
    x, y, _ = north_slab["center"]
    w, d, _ = north_slab["size"]
    slab = box(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
    for cover in covers:
        lid = Point(*cover[:2]).buffer(0.32)
        assert lid.disjoint(slab)
        for obj in MODEL["objects"]:
            if obj.get("kind") != "box" or "center" not in obj:
                continue
            ox, oy, oz = obj["center"]
            a, b, h = obj["size"]
            if oz + h / 2 < -0.45 or obj.get("angle", 0):
                continue
            assert lid.disjoint(box(ox - a / 2, oy - b / 2, ox + a / 2, oy + b / 2)), obj["name"]
    gaps = {
        "boundary": reserve.distance(plot.boundary),
        "houseWall": reserve.distance(box(0, 0, 11.8, 12.5)),
        "tank": reserve.distance(box(*SITE["tank"])),
        "pond": reserve.distance(box(*SITE["pond"])),
        "run": reserve.distance(box(*SITE["run"])),
        "northBalconyPlan": reserve.distance(slab),
    }
    assert gaps["boundary"] >= 1.2
    return {
        "bounds": bounds,
        "covers": covers,
        "clearances": {k: round(v, 4) for k, v in gaps.items()},
        "note": "North lawn reserve only. The north slab aligns with the reserve in plan. Check supports. Survey all nearby domestic wells, including neighbouring "
        "ones. Check the 7.5 m exclusion, excavation, structure, groundwater, safe "
        "desludging access and approved effluent treatment before selecting the site.",
    }


# Each heater coordinate is a space reservation, not a mounting recommendation.
# Coordinates for wiring, inlet and hot outlet are offset within that reservation.
HEATERS = {
    "Bath 1": (6.46, 0.76, 2.25),
    "Master bath": (2.39, 7.811, 5.50),
    "Bath 3": (7.79, 10.36, 5.50),
    "Kitchen": (0.18, 10.16, 0.76),
}
UNITS = {
    "Bedroom 1": (0.25, 2.98, 2.48),
    "Master bedroom": (2.98, 5.66, 5.85),
    "Bedroom 3": (5.03, 12.23, 5.78),
}


def electric():
    e = Network(
        "power",
        "Electrical",
        "Proposed board, lighting, outlet, gate and solar routes. Circuit design is pending.",
    )
    meter = e.node("Lane meter position", "hub", (14.7, 5.34, 1.15))
    main = e.node("Main board", "hub", (11.64, 5.34, 1.42))
    upper = e.node("First floor board", "hub", (11.64, 5.34, 4.72))
    e.route("Incoming service", meter, (14.7, 5.34, -0.93), (11.64, 5.34, -0.93), main)
    e.route("Dry riser", (11.64, 5.34, 3.024), upper)
    # Route along the east side of the stair void. No ceiling services cross its flights.
    for level, board in enumerate((main, upper)):
        z = 3.024 + level * 3.3
        name = ("Ground floor", "First floor")[level]
        e.route(name + " north distribution", board, (11.64, 5.34, z), (1.4192 if level else 0.23, 5.34, z))
        e.route(name + " east link", (8.57, 5.34, z), (8.57, 9.02, z))
        e.route(name + " south distribution", (2.08 if level else 0.17, 9.02, z), (10.9904, 9.02, z))

    def branch(level, label, kind, at, obj=None, path=()):
        end = e.node(label, kind, at, obj)
        x, y, _ = path[0] if path else end
        z = 3.024 + level * 3.3
        spine = 5.34 if y <= 7.1 else 9.02
        if 3 <= x <= 6.72 and 5.87 < y < 8.37:
            raise ValueError(f"Stair opening: {label}")
        e.route(label, (x, spine, z), (x, y, z), *path, end)

    for name, label, kind in [
        ("Desk socket", "Desk outlet", "outlet"),
        ("Fan spindle", "Ceiling fan", "fixture"),
        ("Projector", "Projector", "outlet"),
        ("Downlight", "Kitchen downlight", "light"),
        ("Amp socket", "Amplifier", "outlet"),
        ("Display light", "Music light", "light"),
        ("Reading light", "Desk light", "light"),
        ("Porch downlight", "Porch light", "light"),
    ]:
        for i, obj in enumerate(objects(name), 1):
            x, y, z = obj["center"]
            # Extend the porch canopy from the entry wall, not an imaginary fourth bay.
            path = [(10.48 + (i - 2) * 0.065, y, 3.024)] if name == "Porch downlight" else []
            if path:
                path.append((x, y, 3.024))
            branch(obj["level"], f"{label} {i}", kind, (x, y, z), obj, path)
    for i, obj in enumerate((o for o in objects("Pendant") if o["mat"] == "glow"), 1):
        x, y, _ = obj["center"]
        # The eastern lamp sits beneath Bath 3. Approach from the dining side.
        path = [(7.09, y, 3.024), (x, y, 3.024)] if i == 3 else ()
        branch(0, f"Dining pendant {i}", "light", obj["center"], obj, path)
    for i, obj in enumerate(objects("Light cove")):
        if not i % 2:
            branch(obj["level"], f"Washroom lighting {i // 2 + 1}", "light", obj["center"], obj)
    for obj in objects("Entry lamp"):
        if obj["mat"] == "glow":
            x, y, z = obj["center"]
            branch(0, "Door sconce", "light", (x, y, z), obj, [(10.45, y, z)])
    for name in ("Washer", "Dryer", "Fridge", "Oven", "Dishwasher", "Hood", "Living display"):
        obj = next(objects(name))
        x, y, z = obj["center"]
        wall = {
            "Washer": (x, 5.31),
            "Dryer": (x, 5.31),
            "Fridge": (x, 8.57),
            "Oven": (x, 12.38),
            "Dishwasher": (0.14, y),
            "Hood": (x, 12.38),
            "Living display": (6.73, y),
        }[name]
        if name == "Washer":
            branch(0, "Washer supply", "outlet", (x + 0.24, 5.395, 0.91), obj)
        elif name == "Dishwasher":
            branch(0, "Dishwasher supply", "outlet", (0.22, 9.84, 0.64), obj)
        else:
            branch(0, name + " supply", "outlet", (x, y, z), obj, [(*wall, z)])
    for name, (x, y, z) in HEATERS.items():
        sx, sy = {"Master bath": (2.08, y), "Kitchen": (0.17, 9.96), "Bath 3": (7.9, 10.04)}.get(
            name, (x, y - 0.22)
        )
        branch(int(z > 3.3), name + " heater feed", "outlet", (sx, sy, z + 0.13))
    for name, (x, y, z) in UNITS.items():
        branch(int(z > 3.3), name + " AC feed", "outlet", (x, y, z + 0.13))
    for level, name, x, y in [
        (0, "Bedroom 1", 4.37, 3.23),
        (0, "Foyer", 10.32, 8.14),
        (0, "Dining", 6.35, 8.53),
        (0, "Kitchen", 2.47, 8.67),
        (0, "Utility", 0.25, 6.4),
        (0, "Living", 11.56, 5.02),
        (1, "Master bedroom", 5.0, 3.62),
        (1, "Bedroom 3", 5.70, 9.82),
        (1, "Office", 8.07, 7.82),
        (1, "Lounge", 7.98, 5.67),
    ]:
        branch(level, name + " switch group", "switch", (x, y, 1.17 + 3.3 * level))
    for level, name, x, y in [
        (0, "Bedroom 1", 0.23, 1.55),
        (0, "Living", 11.45, 0.6),
        (0, "Dining", 10.21, 11.56),
        (0, "Kitchen worktop", 2.54, 12.27),
        (1, "Master bedroom", 4.97, 1.25),
        (1, "Bedroom 3", 4.21, 8.56),
        (1, "Lounge", 11.52, 0.71),
    ]:
        branch(
            level,
            name + " outlet",
            "outlet",
            (x, y, (1.21 if name == "Kitchen worktop" else 0.68) + 3.3 * level),
        )

    # One collection path per bank, with the geometry of the actual inclined array.
    # No string layout is assumed. The inverter is at the pavilion, outside the stair.
    inv = e.node("PV interface review", "hub", (3.41, 5.58, 7.79))
    e.route(
        "Roof distribution",
        (7.86, 5.34, 6.324),
        (7.86, 5.765, 6.324),
        (7.86, 5.765, 9.16),
        (3.41, 5.765, 9.16),
        (3.41, 5.765, 7.79),
        inv,
    )
    for x in sorted({o["center"][0] for o in objects("PV module")}):
        bank = sorted(
            (o for o in objects("PV module") if o["center"][0] == x), key=lambda o: o["center"][1]
        )
        assert len(bank) == 5
        under = [pt((x, y, z - 0.075)) for x, y, z in (o["center"] for o in bank)]
        e.route("PV bank cable zone", *under, (x, 5.58, 8.76))
        for obj, pos in zip(bank, under):
            e.node("PV module", "fixture", pos, obj)
    e.route("PV to interface", (1.2805, 5.58, 8.76), (3.41, 5.58, 8.76), inv)
    e.route(
        "Stair and terrace",
        (7.86, 5.765, 9.16),
        (7.86, 5.765, 9.20),
        (7.86, 7.1, 9.20),
        e.node("Stair light", "light", (5.48, 7.1, 9.20)),
    )
    e.route(
        "Terrace controls",
        (7.86, 5.765, 7.79),
        (8.06, 5.765, 7.79),
        e.node("Terrace switch", "switch", (8.06, 6.88, 7.79)),
    )

    # Independent exterior branch to the gate equipment, parking canopy and path.
    e.route(
        "Grounds feed",
        main,
        (11.64, 5.27, 1.42),
        (11.64, 5.27, -1.09),
        (13.96, 5.27, -1.09),
        (13.96, 21.83, -1.09),
    )
    for i, obj in enumerate(objects("Gate motor"), 1):
        x, y, z = obj["center"]
        e.route(
            "Sliding gate",
            (13.96, y, -1.09),
            (x, y, -1.09),
            e.node(f"Gate motor {i}", "fixture", (x, y, z), obj),
        )
    for i, obj in enumerate(objects("Sconce"), 1):
        x, y, z = obj["center"]
        e.route(
            "Pier lights",
            (13.96, y, -1.09),
            (14.80, y, -1.09),
            (14.80, y, z),
            e.node(f"Pier light {i}", "light", (x, y, z), obj),
        )
    e.route(
        "Parking post",
        (13.96, 15.37, -1.09),
        (11.13, 15.37, -1.09),
        (11.13, 15.37, 2.425),
        (11.13, 19.866, 2.425),
    )
    for i, obj in enumerate(objects("Parking light"), 1):
        x, y, z = obj["center"]
        e.route("Parking light", (11.13, y, z), e.node(f"Parking light {i}", "light", (x, y, z), obj))
    e.route(
        "Garden lighting",
        (13.96, 21.83, -1.09),
        (13.96, 21.83, -0.78),
        (3.82, 21.83, -0.78),
        (3.82, 15.18, -0.78),
    )
    for i, obj in enumerate(objects("Path light"), 1):
        x, y, z = obj["center"]
        tap = (x, 21.83, -0.78) if y > 21.83 else (3.82, y, -0.78)
        e.route("Path light", tap, (x, y, -0.78), e.node(f"Path light {i}", "light", (x, y, z), obj))
    e.route("Gate light and call supply", (14.8, 6.03, 0.88), (14.8, 6.03, 1.76), (14.8, 7.97, 1.76))
    for obj in [*objects("Entry spot"), get("Call switch")]:
        x, y, z = obj["center"]
        kind = "switch" if obj["name"] == "Call switch" else "light"
        e.route(obj["name"], (14.8, y, 1.76), (x, y, 1.76), e.node(obj["name"], kind, (x, y, z), obj))
    # The V04 landing moves west by 620 mm. The service trunk must reach the
    # innermost light, including the 3 mm offset from each tread edge.
    lights = sorted(objects("Step light"), key=lambda obj: obj["center"][0])
    first_x, mid_y, _ = lights[0]["center"]
    for obj, (edge, level) in zip(lights, SITE["entrySteps"], strict=True):
        x, y, z = obj["center"]
        assert abs(x-edge-obj["size"][0]/2)<1e-5 and z<level and y==mid_y
    e.route("Entry stair lighting", (13.96, mid_y, -1.09), (13.96, mid_y, -0.78), (first_x, mid_y, -0.78))
    for i, obj in enumerate(lights, 1):
        x, y, z = obj["center"]
        e.route("Step light", (x, y, -0.78), e.node(f"Step light {i}", "light", (x, y, z), obj))
    for i, obj in enumerate(objects("North lamp"), 1):
        branch(0, f"Courtyard light {i}", "light", obj["center"], obj)
    e.route(
        "North court branch",
        (11.25, -0.1065, 1.35),
        (11.25, -0.1065, -0.69),
        (11.25, -2.58, -0.69),
        (7.24, -2.58, -0.69),
    )
    e.route("North court east", (11.25, -2.58, -0.69), (11.71, -2.58, -0.69))
    for i, obj in enumerate(objects("Garden lamp"), 1):
        x, y, z = obj["center"]
        e.route("Garden light", (x, y, -0.69), e.node(f"Garden light {i}", "light", (x, y, z), obj))
    e.route("South court branch", (10.1, 9.02, 3.024), (10.1, 14.01, 3.024), (5.2, 14.01, 3.024))
    for i, obj in enumerate(objects("Canopy light"), 1):
        x, y, z = obj["center"]
        e.route("South court light", (x, y, 3.024), e.node(f"Canopy light {i}", "light", (x, y, z), obj))
    return e


def washrooms():
    for level, room in [
        (0, "Bath 1"),
        (1, "Master bath"),
        (1, "Bath 3"),
        (0, "Common WC"),
        (1, "Office WC"),
    ]:
        wc = get("WC", level, room, lambda o: o["size"][2] == 0.74)
        tap = get("Washbasin", level, room, lambda o: o["size"][0] < 0.05)
        shower = get("Shower", level, room, lambda o: o["size"][2] > 1) if room in HEATERS else None
        yield level, room, wc, tap, shower


def water():
    cold = Network(
        "cold",
        "Cold water",
        "Assumed lane supply to five washrooms, kitchen and laundry. Confirm pressure.",
    )
    hot = Network(
        "hot",
        "Hot water",
        "Local heater options serve three baths and the kitchen. Verify equipment locations.",
    )
    inlet = cold.node("Lane water connection to verify", "hub", (14.64, 10.33, 0.24))
    cold.route(
        "Incoming water",
        inlet,
        (14.64, 10.33, -0.74),
        (11.72, 10.33, -0.74),
        (11.72, 11.25, -0.74),
        (11.72, 11.25, 6.04),
    )
    for level in (0, 1):
        z = 2.74 + level * 3.3
        cold.node(("Ground" if not level else "First") + " floor isolation", "hub", (11.72, 11.25, z))
        cold.route("Cold header", (11.72, 11.25, z), (11.72, 9.41, z), (2.39 if level else 0.1, 9.41, z))
    for level, room, wc, tap, shower in washrooms():
        b = level * 3.3
        # Headers follow the solid service wall behind each row of fittings.
        horizontal = room == "Master bath"
        base = {"Master bath": 7.74, "Bath 1": 6.412, "Bath 3": 7.74}.get(room, 11.72)

        def wall(obj, z, offset=0, *, tap=tap, base=base, b=b, horizontal=horizontal):
            x, y, _ = obj["center"]
            shift = -0.105 if offset and obj is tap else 0
            return pt(
                (x + shift, base + offset, b + z) if horizontal else (base + offset, y + shift, b + z)
            )

        if shower:
            x, y, z = HEATERS[room]
            start = cold.node(room + " heater inlet", "fixture", (x, y, z + 0.055))
            heater = hot.node(room + " local heater", "hub", (x, y, z - 0.055))
            if room == "Bath 1":
                cold.route(
                    "North bath branch",
                    (7.36, 9.41, 2.74),
                    (7.36, 2.48, 2.74),
                    (base, 2.48, 2.74),
                    (base, y, 2.74),
                    start,
                )
            elif horizontal:
                cold.route("Master branch", (x, 9.41, 6.04), (x, y, 6.04), start)
            else:
                cold.route("South bath branch", (x, 9.41, 6.04), (x, y, 6.04), start)
            for net, source, h, t in [(cold, start, 0.69, 0), (hot, heater, 0.96, 0.069)]:
                first = wall(tap, h, t)
                turn = (x, base + t, source[2]) if horizontal else (base + t, y, source[2])
                net.route(
                    room + " distribution", source, turn, (*first[:2], source[2]), first, wall(shower, h, t)
                )
                for obj, description in [(tap, "basin"), (shower, "shower")]:
                    x, y, _ = obj["center"]
                    if obj is tap and net is hot:
                        if horizontal:
                            x -= 0.105
                        else:
                            y -= 0.105
                    end = net.node(room + " " + description, "fixture", (x, y, b + h), obj)
                    net.route(room + " " + description, wall(obj, h, t), end)
            start_wc = wall(wc, 0.69)
        else:
            first = wall(tap, 0.69)
            cold.route(
                room + " basin",
                (11.72, 11.25, b + 0.69),
                first,
                cold.node(room + " basin", "fixture", (*tap["center"][:2], b + 0.69), tap),
            )
            start_wc = (11.72, 12.215, b + 0.69)
            cold.route(room + " cistern branch", (11.72, 11.25, b + 0.69), start_wc)
        cold.route(
            room + " WC",
            start_wc,
            (*start_wc[:2], b + 0.42),
            cold.node(room + " WC", "fixture", (*wc["center"][:2], b + 0.42), wc),
        )
    for name, x, y, z in [("Washer", 0.10, 5.855, 0.59), ("Laundry sink", 2.91, 6.92, 0.64)]:
        obj = get(name)
        tx, ty, _ = obj["center"]
        if name == "Laundry sink":
            tx += 0.18
        if name == "Washer":
            ty -= 0.25
        cold.route(
            name, (x, 9.41, 2.74), (x, ty, 2.74), (x, ty, z), cold.node(name, "fixture", (tx, ty, z), obj)
        )
    x, y, z = HEATERS["Kitchen"]
    sink = get("Sink")
    sx, sy, _ = sink["center"]
    sx -= 0.16
    cold.route(
        "Kitchen drop",
        (0.1, 9.41, 2.74),
        (0.1, y, 2.74),
        (0.1, y, 0.58),
        (0.1, sy, 0.58),
        cold.node("Kitchen sink", "fixture", (sx, sy, 0.58), sink),
    )
    cold.route(
        "Kitchen heater feed", (0.1, y, 0.815), cold.node("Kitchen heater inlet", "fixture", (x, y, 0.815))
    )
    hot.route(
        "Kitchen hot water",
        hot.node("Kitchen local heater", "hub", (x, y, 0.705)),
        (x, sy, 0.705),
        hot.node("Kitchen sink", "fixture", (sx, sy, 0.705), sink),
    )
    obj = next(objects("Dishwasher"))
    cold.route(
        "Dishwasher",
        (0.1, 10.2968, 0.58),
        cold.node("Dishwasher", "fixture", (*obj["center"][:2], 0.58), obj),
    )
    return cold, hot


def waste():
    w = Network(
        "waste",
        "Sanitary",
        "Five WCs and greywater to a possible north tank. Falls and disposal remain open.",
    )
    # These differential Z values show flow direction only. Establish actual
    # surveyed inverts, access chambers, vent design and sewer availability first.
    inlet = w.node("Septic inlet review", "hub", (LIDS[1][0], SEPTIC[3], -1.58))
    merge = w.node("North inspection", "access", (5.5, -1.03, -1.54))
    w.route("Provisional combined inlet", merge, inlet)
    ne = w.node("Northeast inspection", "access", (12.65, -1.03, -1.40))
    se = w.node("Southeast inspection", "access", (12.65, 13.17, -1.05))
    sw = w.node("South stack access", "access", (5.12, 13.17, -0.93))
    east = w.node("East stack access", "access", (12.65, 11.80, -1.11))
    north = w.node("North bath access", "access", (6.39, -1.03, -1.52))
    west = w.node("West stack access", "access", (-0.64, 5.98, -1.18))
    kitchen = w.node("Kitchen grease control review", "access", (-0.52, 10.33, -0.98))
    nw = w.node("Northwest inspection", "access", (-0.64, -1.03, -1.38))
    w.route(
        "East collector outside porch",
        sw,
        se,
        east,
        (12.65, 9.60, -1.15),
        (13.64, 8.61, -1.18),
        (13.64, 5.79, -1.24),
        (12.65, 4.80, -1.27),
        ne,
        north,
        merge,
    )
    w.route("West collector", kitchen, (-0.64, 8.14, -1.06), west, nw, merge)
    # Empty each raised bath under its own floor to an exterior service line.
    # The south stack sits west of the dining slider, not through the glass.
    stacks = {
        "Bath 1": (6.39, -0.17),
        "Master bath": (-0.18, 5.98),
        "Bath 3": (5.12, 12.68),
        "Common WC": (12.01, 11.8),
        "Office WC": (12.01, 11.8),
    }
    for level, room, wc, tap, shower in washrooms():
        x, y = stacks[room]
        z = 2.84 if level else -0.74
        join = (x, y, z)
        if level:
            end = w.node(room + " vent study", "vent", (x, y, 6.51))
            w.route(room + " vent zone", join, end)
        if room == "Bath 1":
            w.route(
                "North vent zone",
                join,
                (x, y, 2.72),
                (6.84, y, 2.72),
                w.node("Bath 1 vent study", "vent", (6.84, y, 6.51)),
            )
        if room != "Office WC":
            to = {"Bath 1": north, "Master bath": west, "Bath 3": sw, "Common WC": east}[room]
            w.route(room + " stack", join, (x, y, to[2] + 0.04), to)
        else:
            w.route("Shared WC stack", join, (x, y, -0.74))
        bowl = get("WC", level, room, lambda o: o["size"][2] == 0.395)
        basin = get("Washbasin", level, room, lambda o: 0.05 < o["size"][2] < 0.15)
        fixtures = [("WC", bowl), ("basin", basin)]
        if shower:
            fixtures.append(("shower", get("Shower tray", level, room)))
        # Use a common sloping horizontal collector under each service wall.
        # Bath 3 joins the south stack above the header, clear of the slider.
        taps = []
        for desc, obj in fixtures:
            a, b, c = obj["center"]
            start = w.node(room + " " + desc, "drain", (a, b, c), obj)
            if room == "Master bath":
                tap = (a, 7.56, 2.92 + 0.021 * a)
            elif room == "Bath 3":
                tap = (7.78, b, 2.92 + 0.024 * (12.68 - b))
            elif room == "Bath 1":
                tap = (x, b, -0.68 + 0.026 * b)
            else:
                tap = (x, b, z + 0.06)
            w.route(room + " " + desc, start, (a, b, z + 0.18), tap)
            taps.append(tap)
        if room == "Master bath":
            w.route(room + " collector", *sorted(taps, reverse=True), (x, 7.56, 2.91), join)
        elif room == "Bath 3":
            w.route(room + " collector", *sorted(taps), (7.78, y, 2.92), join)
        elif room == "Bath 1":
            w.route(room + " collector", *sorted(taps, reverse=True), join)
        else:
            for tap in taps:
                w.route(room + " branch", tap, join)
    for name, to in [
        ("Washer", west),
        ("Laundry basin", west),
        ("Sink bowl", kitchen),
        ("Dishwasher", kitchen),
    ]:
        obj = next(objects(name))
        x, y, z = obj["center"]
        w.route(
            name + " waste", w.node(name, "drain", (x, y, z), obj), (x, y, -0.62), (to[0], y, -0.86), to
        )
    return w


def rain():
    r = Network(
        "rain",
        "Rainwater",
        "Filtered roof capture to an isolated 6,500 L reserve. Verify net capacity and recharge.",
    )
    filter_point = r.node("Filter and first flush review", "hub", (0.79, 13.95, -0.86))
    tank = get("Buried tank")
    store = r.node("Rain reserve only | 6,500 L allowance", "hub", (0.79, 15.5, -1.08), tank)
    r.route("Filtered capture", filter_point, store)
    for name, head, drop, foot, join in [
        ("West roof", (0.33, 2.35, 6.62), (-0.31, 2.35, 6.57), (-0.31, 2.35, -0.49), (-0.31, 13.95, -0.66)),
        (
            "Southwest roof",
            (3.86, 12.15, 6.62),
            (3.86, 12.72, 6.57),
            (3.86, 12.72, -0.64),
            (3.86, 13.95, -0.79),
        ),
        (
            "Southeast roof",
            (10.39, 12.15, 6.62),
            (10.39, 12.72, 6.57),
            (10.39, 12.72, -0.60),
            (10.39, 13.95, -0.66),
        ),
    ]:
        r.route(name + " downpipe", r.node(name, "drain", head), drop, foot, join)
    r.route("West filter branch", (-0.31, 13.95, -0.66), filter_point)
    r.route("South collector", (10.39, 13.95, -0.66), (3.86, 13.95, -0.79), filter_point)
    r.route(
        "High roof gutter",
        r.node("Stair pavilion roof", "drain", (3.15, 8.57, 9.5)),
        (3.15, 8.68, 9.45),
        (3.15, 8.68, 6.71),
        (3.86, 8.68, 6.68),
        (3.86, 12.15, 6.62),
    )
    return r


def condensate():
    a = Network(
        "ac",
        "AC drains",
        "Three bedroom condensate routes. Confirm outfalls separately from sewage and rain.",
    )
    west = a.node("West collection review", "drain", (-0.13, 3.17, -0.60))
    south = a.node("South collection review", "drain", (5.03, 12.96, -0.60))
    for name, coords in [
        ("Bedroom 1", [(-0.13, 2.98, 2.46), (-0.13, 2.98, -0.51), west]),
        ("Master bedroom", [(2.98, 5.79, 5.84), (-0.13, 5.79, 5.76), (-0.13, 5.79, -0.51), west]),
        ("Bedroom 3", [(5.03, 12.61, 5.76), (5.03, 12.61, -0.51), south]),
    ]:
        a.route(name + " condensate", a.node(name + " AC head", "fixture", UNITS[name]), *coords)
    return a


def build():
    systems = [electric(), *water(), waste(), rain(), condensate()]
    for net in systems:
        net.split_taps()
    return {
        "revision": MODEL["revision"],
        "units": "m",
        "status": "Coordination study only",
        "systems": [vars(net) for net in systems],
        "septic": septic_site(),
        "assumptions": NOTES,
        "references": REFERENCES,
    }


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    for sys in data["systems"]:
        print(sys["id"], len(sys["routes"]), "routes", len(sys["nodes"]), "nodes")
