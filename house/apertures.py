"""Relate nominal glazing sizes to host openings in the coordination model.

The two window-seat bays in the courtyard design have low masonry sills.
Their timber backing continues to the bottom of the projected window frame.
Both dimensions matter when coordinating the masonry and window schedules.
"""
from math import isclose


def close(a, b):
    return isclose(a, b, abs_tol=0.00002)


def host_cut(scene, wall, op):
    """Return the clear height of the wall cut and its height above the floor."""
    sill = op['sill']
    if not sill:
        return op['h'], 0
    x, y = wall['a']
    vertical = x == wall['b'][0]
    midpoint = op['start'] + op['w'] / 2
    cx, cy = (x, y + midpoint) if vertical else (x + midpoint, y)
    blocks = [part for part in scene['objects']
              if part['name'] == 'Sill wall' and part['level'] == wall['level']
              and close(part['center'][0], cx) and close(part['center'][1], cy)]
    assert len(blocks) == 1, (cx, cy, blocks)
    block = blocks[0]
    assert close(block['size'][int(vertical)], op['w'])
    assert close(block['center'][2] - block['size'][2] / 2, scene['heights'][wall['level']])
    base = block['size'][2]
    assert 0 < base <= sill + 0.00002, (base, sill)
    return op['h'] + sill - base, base
