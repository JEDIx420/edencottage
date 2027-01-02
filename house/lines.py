"""Publish the line viewer using the accepted A3 drawing commands.

Reuse the same paths, text, hidden-line projection and scales as the issued
drawings. Record primitives in paper mm with the top left of A3 as origin.
Keep sheet coordinates intact for review links and scale measurements.
"""
import base64
import html
import json
from contextlib import contextmanager
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics

from current_drawings import CourtyardPlan, SCENE, acad
import current_drawings_profiles as profiles

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
OUT = ROOT / 'docs/lines'
assert SCENE == json.loads((ROOT / 'vincy/accepted/scene.json').read_text())
assert SCENE['revision'] == 'V04', 'Review sheet scales and crops for the new release.'


def num(value):
    return str(round(value, 5)).removesuffix('.0')


class Trace:
    """Orthographic sheets use straight segments with optional interior rings."""
    def __init__(self):
        self.points, self.commands = [], []

    def moveTo(self, x, y):
        self.add('M', x, y)

    def lineTo(self, x, y):
        self.add('L', x, y)

    def add(self, verb, x, y):
        x, y = x / mm, 297 - y / mm
        self.commands.append(f'{verb}{num(x)} {num(y)}')
        self.points.append((x, y))

    def close(self):
        self.commands.append('Z')


class VectorCanvas:
    """Small adapter for the ReportLab methods used by the V04 sheets."""
    def __init__(self, profile_ground=None):
        self.objects = []
        self.profile_ground = profile_ground
        self.layer = 'structure'
        self.state = {'angle': 0, 'dash': '', 'line': .16}
        self.stack = []

    @contextmanager
    def group(self, name):
        previous = self.layer
        self.layer = name
        try:
            yield
        finally:
            self.layer = previous

    def saveState(self):
        self.stack.append(self.state.copy())

    def restoreState(self):
        self.state = self.stack.pop()

    def translate(self, x, y):
        self.state['origin'] = x / mm, 297 - y / mm

    def rotate(self, degrees):
        self.state['angle'] = -degrees

    def setFont(self, face, size):
        self.state['font'] = face, size

    def setStrokeColor(self, color):
        self.state['stroke'] = color.hexval()[2:].lower()

    def setFillColor(self, color):
        self.state['fill'] = color.hexval()[2:].lower()

    def setLineWidth(self, points):
        self.state['line'] = points / mm

    def setDash(self, dash):
        self.state['dash'] = ' '.join(num(d / mm) for d in dash)

    def beginPath(self):
        return Trace()

    def drawPath(self, path, stroke, fill, fillMode=0):
        s = self.state
        layer = self.layer
        line = s['line']
        # In profiles, levels and width strings have their own visibility.
        if self.profile_ground and (
            s['dash'] == '1.5 1.35' or
            (stroke and s['stroke'] == '15675c' and not s['dash']) or
            (fill and s['fill'] == '15675c') or
            self.profile_ground < min(y for x,y in path.points) < self.profile_ground + 18
        ):
            layer = 'dimensions'
        if not stroke and not fill:
            return
        # Keep cut walls solid. White faces mask occluded geometry in elevation.
        color = s.get('fill')
        ink = 'none'
        if fill:
            ink = '#182322' if color in ('123d36', '15675c') else 'white'
        if stroke:
            pen = '#182322' if s['stroke'] in ('123d36','475751') else '#45504f'
            if layer == 'furniture':
                pen = '#727976'
            if line <= .12 and s['stroke'] != '475751':
                pen = '#7b8382'
            attrs = f' stroke="{pen}" stroke-width="{num(line)}"'
            if s['dash']:
                attrs += f' stroke-dasharray="{s["dash"]}"'
        else:
            attrs = ' stroke="none"'
        commands = ''.join(path.commands)
        self.add(path.points, f'<path d="{commands}" fill="{ink}"{attrs}/>', layer)

    def circle(self, x, y, r, stroke=0, fill=1):
        assert not stroke and fill
        x, y = x / mm, 297 - y / mm
        self.add([(x, y)], f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r/mm)}"/>', self.layer)

    def add(self, points, svg, layer):
        xs, ys = zip(*points)
        self.objects.append(((min(xs), min(ys), max(xs), max(ys)), svg, layer))

    def drawString(self, x, y, msg):
        self.write(x, y, msg, 'start')

    def drawRightString(self, x, y, msg):
        self.write(x, y, msg, 'end')

    def drawCentredString(self, x, y, msg):
        self.write(x, y, msg, 'middle')

    def write(self, x, y, msg, anchor):
        assert not x
        face, size = self.state['font']
        X, Y = self.state['origin']
        angle = self.state['angle']
        length = pdfmetrics.stringWidth(msg, face, size) / mm
        weight = ' font-weight="bold"' if face == 'Bold' else ''
        transform = f'translate({num(X)} {num(Y)})'
        if angle:
            transform += f' rotate({num(angle)})'
        # Match the original text advances even on phones without PT Sans.
        text = (f'<text transform="{transform}" y="{num(-y/mm)}" text-anchor="{anchor}"'
                f' font-size="{num(size/mm)}" textLength="{num(length)}"'
                f' lengthAdjust="spacingAndGlyphs"{weight}>{html.escape(msg)}</text>')
        layer = self.layer if self.layer == 'dimensions' else 'labels'
        if self.profile_ground and (msg.startswith(('+','±')) or (msg.endswith(' m') and Y < 245)):
            layer = 'dimensions'
        self.add([(X, Y)], text, layer)

    def showPage(self):
        assert not self.stack

    def crop(self, limits):
        """Keep full vector elements within one drawing, excluding the title block."""
        l, t, r, b = limits
        parts, layers, current = [], set(), None
        for (x, y, X, Y), svg, layer in self.objects:
            if not (l <= x and X <= r and t <= y and Y <= b):
                continue
            if layer != current:
                if current is not None:
                    parts.append('</g>')
                parts.append(f'<g class="{layer}">')
                current = layer
            parts.append(svg)
            layers.add(layer)
        assert len(parts) > 10 and 'structure' in layers and len(layers) > 1
        return ''.join(parts) + '</g>', sorted(layers)


class LinePlan(CourtyardPlan):
    def note(self, *args, **kwargs):
        # Labels with masking rectangles must disappear together.
        layer = 'dimensions' if self.pdf.layer == 'dimensions' else 'labels'
        with self.pdf.group(layer):
            super().note(*args, **kwargs)

    def record(self):
        self.surfaces()
        self.features()
        with self.pdf.group('furniture'):
            self.furniture()
        self.overhead()
        self.stair()
        self.walls_cut()
        self.names()
        with self.pdf.group('dimensions'):
            self.outside()
            # Retain both A–A markers. The viewport already has its own
            # north indicator and a dynamic scale bar, unlike the print page.
            before = len(self.pdf.objects)
            self.direction()
            direction = self.pdf.objects[before:]
            self.pdf.objects[before:] = [obj for obj in direction if 100 < obj[0][1] < 210]


def build():
    records, templates = [], []

    def emit(name, title, code, scale, rect, canvas, limits=None):
        geometry, layers = canvas.crop(limits or rect)
        x, y, X, Y = rect
        records.append(dict(id=name, title=title, code=code, scale=scale, bounds=[x,y,X-x,Y-y], layers=layers))
        templates.append(f'<template id="drawing-{name}"><svg xmlns="http://www.w3.org/2000/svg"'
                         f' fill="#182322" font-family="Arial, sans-serif" stroke-linecap="round"'
                         f' stroke-linejoin="round" fill-rule="evenodd">{geometry}</svg></template>')

    # Rectangles use millimetres measured right/down from the sheet corner.
    profiles.pdf = page = VectorCanvas()
    profiles.site()
    emit('site', 'Site plan', 'S-01', 200, [39,39,166,271], page, [43,40,172,271])
    for level, (name, title, rect) in enumerate([
        ('ground', 'Ground floor', [9,2,277,293]),
        ('first', 'First floor', [21,14,276,280]),
        ('roof', 'Roof terrace', [19,25,270,267]),
    ]):
        plan = LinePlan(acad(), VectorCanvas(), SCENE, level)
        assert plan.scale == 75
        plan.record()
        emit(name, title, f'A-10{level+1}', plan.scale, rect, plan.pdf, [0,0,290,297])
    for left, right, code in [('north','east','A-201'), ('south','west','A-202')]:
        profiles.pdf = elev = VectorCanvas(profile_ground=173.5)
        profiles.elevation(code, [left.upper(), right.upper()])
        for i, name in enumerate([left, right]):
            x = 15 + i * 200
            emit(name, name.title()+' elevation', code, 100, [x,61,x+190,188], elev, [x-3,59,x+194,193])
        if left == 'north':
            gates = elev
    profiles.pdf = section = VectorCanvas(profile_ground=230.5)
    profiles.section()
    emit('section', 'Section A–A', 'A-301', 60, [10,54,289,250], section, [8,50,288,250])
    emit('entry', 'East entrance', 'S-01', 100, [183,57,298,116], page, [183,56,299,116])
    emit('gates', 'Boundary & gates', 'A-201', 100, [11,235.1,339,275], gates, [10,236,340,274])

    read = lambda name: (WEB / name).read_text()
    fonts = [('@fontsource-variable/manrope','manrope-latin-wght-normal'),
             ('@fontsource/cormorant-garamond','cormorant-garamond-latin-600-normal')]
    css = read('lines.css')
    notices = ''
    for package, font in fonts:
        folder = WEB / 'node_modules' / package
        data = base64.b64encode((folder / 'files' / (font+'.woff2')).read_bytes()).decode()
        css = css.replace('@@'+font+'@@', data)
        notices += '\n'.join(line.rstrip() for line in (folder / 'LICENSE').read_text().splitlines())+'\n'
    js = read('lines.js').replace('/* DRAWINGS */', json.dumps(records, ensure_ascii=False))
    body = (read('lines.html').replace('/* STYLE */', css)
            .replace('<!-- TEMPLATES -->', '\n'.join(templates))
            .replace('/* SCRIPT */', js))
    assert '@@' not in body
    OUT.mkdir(exist_ok=True)
    (OUT / 'index.html').write_text(body+'\n<!--\n'+notices.replace('--', '- -')+'\n-->\n')
    print(f'Wrote {len(records)} vector drawings in {len(body):,} characters.')


if __name__ == '__main__':
    build()
