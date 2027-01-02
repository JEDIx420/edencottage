"""Model-space quality checks for the V04 service overlay, independent of the browser."""

import json
from collections import defaultdict
from itertools import pairwise
from math import dist

import numpy as np
from apertures import host_cut
from services import MODEL, OUT, build


def intersects(a, b, bounds):
    # Slab test against the interior of an axis-aligned box.
    t0, t1 = 0.0, 1.0
    for l, u, first, last in zip(bounds[:3], bounds[3:], a, b):
        lo, hi = l + 1e-6, u - 1e-6
        delta = last - first
        if delta == 0:
            if not lo < first < hi:
                return False
        else:
            e0, e1 = sorted(((lo - first) / delta, (hi - first) / delta))
            t0, t1 = max(t0, e0), min(t1, e1)
            if t0 >= t1:
                return False
    return True


def openings():
    for wall in MODEL["walls"]:
        x, y = wall["a"]
        z = MODEL["heights"][wall["level"]]
        t = wall["t"] / 2
        along_x = x != wall["b"][0]
        for hole in wall["openings"]:
            a, b = hole["start"], hole["start"] + hole["w"]
            height, sill = host_cut(MODEL, wall, hole)
            low = z + sill
            high = low + height
            yield (
                hole["kind"],
                (
                    (x + a, y - t, low, x + b, y + t, high)
                    if along_x
                    else (x - t, y + a, low, x + t, y + b, high)
                ),
            )


def check_route_clearances(data):
    """Compare display cylinders of different systems, including below grade.
    The radii come from web/utilities.js. This does not check construction clearances.
    """
    segments = [
        (sys["id"], r["label"], a, b)
        for sys in data["systems"]
        for r in sys["routes"]
        for a, b in pairwise(r["points"])
    ]
    keys = np.array([k for k, _, _, _ in segments])
    radii = np.where(keys == "waste", 0.048, 0.033)
    start = np.array([a for _, _, a, _ in segments])
    delta = np.array([b for _, _, _, b in segments]) - start
    lengths_sq = (delta * delta).sum(1)
    count = 0
    for i, (key, name, a, b) in enumerate(segments):
        # Closest points along two finite segments. Clamp projections to endpoints
        # when the unconstrained line-line solution falls outside either segment.
        rel = start[i] - start
        cross = delta @ delta[i]
        left = rel @ delta[i]
        right = (delta * rel).sum(1)
        det = lengths_sq[i] * lengths_sq - cross * cross
        va = np.divide(cross * right - lengths_sq * left, det, out=np.zeros_like(det), where=det > 1e-12)
        vb = np.clip((cross * np.clip(va, 0, 1) + right) / lengths_sq, 0, 1)
        va = np.clip((cross * vb - left) / lengths_sq[i], 0, 1)
        gap = np.linalg.norm(rel + va[:, None] * delta[i] - vb[:, None] * delta, axis=1)
        compare = (keys != key) & (np.arange(len(keys)) > i)
        count += int(compare.sum())
        collisions = np.where(compare & (gap < radii[i] + radii))[0]
        for j in collisions:
            raise AssertionError((key, name, segments[j], gap[j]))
    print(f"{count} cross-system display segment pairs clear")


def check(data):
    failures = []

    def test(valid, *what):
        if not valid:
            failures.append(what)

    def protected_regions():
        yield from openings()
        yield "Stair void", (3, 5.87, 0, 6.72, 8.37, 9.1)
        yield "Septic", data["septic"]["bounds"]
        for name in [
            "Rack arm", "Rack drop", "Clothes line", "Head trim", "Window reveal",
            "Utility tread", "Safety glazing", "Handrail", "Rail post",
        ]:
            objects = [o for o in MODEL["objects"] if o["name"] == name]
            assert objects, name
            for obj in objects:
                assert obj["kind"] == "box" and not obj.get("angle") and not obj.get("tilt")
                yield name, tuple(
                    c + sign * s / 2 for sign in (-1, 1) for c, s in zip(obj["center"], obj["size"])
                )
        for name in ["Buried tank", "Tank cover", "Pond base"]:
            obj = next(o for o in MODEL["objects"] if o["name"] == name)
            lower = [c - s / 2 for c, s in zip(obj["center"], obj["size"])]
            upper = [c + s / 2 for c, s in zip(obj["center"], obj["size"])]
            yield name, (*lower, *upper)

    components = {"power": 1, "cold": 1, "hot": 4, "waste": 1, "rain": 1, "ac": 2}
    assert set(components) == {s["id"] for s in data["systems"]}
    anchors = {(o["name"], o["level"], tuple(o["center"])) for o in MODEL["objects"] if "center" in o}
    zones = list(protected_regions())
    for net in data["systems"]:
        key = net["id"]
        for node in net["nodes"]:
            if anchor := node.get("anchor"):
                ref = (anchor["name"], anchor["level"], tuple(anchor["center"]))
                test(ref in anchors, key, "unknown scene anchor", ref)
        graph = defaultdict(set)
        for r in net["routes"]:
            points = r["points"]
            for a, b in pairwise(points):
                test(dist(a, b) > 0.001, key, r["label"], "tiny", a, b)
                test(a not in graph[b], key, r["label"], "repeated edge", a, b)
                graph[a].add(b)
                graph[b].add(a)
                for name, region in zones:
                    test(not intersects(a, b, region), key, r["label"], name, a, b)
                if key in ("rain", "waste", "ac") and "vent" not in r["label"].lower():
                    test(a[2] > b[2], key, r["label"], "uphill", a, b)
        nodes = {n["at"] for n in net["nodes"]}
        test(not nodes - graph.keys(), key, "isolated marker", nodes - graph.keys())
        for p, neighbours in graph.items():
            test(p in nodes or len(neighbours) != 1, key, "unmarked open end", p)
        remaining = set(graph)
        result = []
        while remaining:
            comp = set()
            active = [remaining.pop()]
            while active:
                here = active.pop()
                comp.add(here)
                for neighbour in graph[here] & remaining:
                    active.append(neighbour)
                    remaining.remove(neighbour)
            result.append(comp)
        test(len(result) == components[key], key, "components", [(len(c), min(c)) for c in result])
        print(key, len(net["routes"]), "routes", len(nodes), "points", len(result), "components")
    check_route_clearances(data)
    for failure in failures:
        print(*failure)
    assert not failures, f"{len(failures)} failed checks"


if __name__ == "__main__":
    data = build()
    check(data)
    assert json.loads(OUT.read_text()) == json.loads(json.dumps(data)), "Rebuild services.py"
