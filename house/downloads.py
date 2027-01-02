"""Publish an allowlisted copy of the local R03 issue to docs/files/.

Run with the project's Python environment after house/issue.py. Poppler
(pdftoppm) renders the sheets. libjpeg-turbo (cjpeg) encodes RGB rasters
with no chroma subsampling, preserving fine coloured drawing lines.
"""

import json
import math
from pathlib import Path
import re
from shutil import copyfile, which
from struct import pack
from subprocess import run
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

import ezdxf
import ifcopenshell
from PIL import Image, JpegImagePlugin
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "output/house"
DEST = ROOT / "docs/files"
DPI = 240
ISSUE = "Eden-Cottage.pdf"
PLANS = "Plans.pdf"
MODEL = "Eden-Cottage.ifc"
DXFS = ("Plans.dxf", "Site-and-elevations.dxf")
ORIGINALS = (ISSUE, PLANS, *DXFS, MODEL)
SHEETS = {
    "S-01": "Site and approach",
    "A-101": "Ground floor",
    "A-102": "First floor",
    "A-103": "Roof terrace",
    "A-201": "North and east elevations",
    "A-202": "South and west elevations",
    "A-301": "Stair and roof section",
}
PLAN_JPEGS = ("A-101.jpg", "A-102.jpg", "A-103.jpg")

HANDOFF = """Eden Cottage | R03 | Thirumala, Thiruvananthapuram
Architectural concept for coordination only
No professional sign-off or permit approval. Do not use for construction.

Files
Eden-Cottage.pdf contains the full nine-page A3 concept set.
Plans.pdf contains the three A3 plans at 1:60. Print at 100%.
Plans.dxf contains the ground floor, first floor and roof terrace.
Site-and-elevations.dxf includes the site, four house elevations, east
boundary elevation and stair section. Dimensions in CAD are in mm.
Eden-Cottage.ifc contains the IFC4 house, carport, site walls, two gates,
buried tank reservation, run, coop, guarded pond and ten solar modules.
Services, loose furniture and planting are outside this coordination model.

Key changes in R03
The kitchen and stair now adjoin the six-seat table. Test the route from
the entrance with people seated at both the table and the foyer sofa.
The northeast office / theatre uses Bath 3. Bedroom 3 faces the orchard
to the southeast and uses Bath 4. Check access to plumbing over the foyer.
The west roof lounge has a PV canopy. Check service access, electrical
design, wind, supports, waterproofing and loading, including wet planters.
The 5.0 kWp DC figure describes module ratings only. Verify site output.

East entrance and garden
Check the gate and door centreline 7220 mm south of the north wall.
The pedestrian opening between piers is 2000 mm. The sliding vehicle
gate has a separate 6650 mm opening serving two covered parking bays.
Verify turning paths, thresholds, access and the gate tracks on site.
The tank envelope west of parking and 5,000 L rainwater allocation are
provisional. Confirm capacity, separate uses, soil, support and overflow.
Check the dry service strip between the poultry run and pond guard.

Before editing
Open each DXF in model space at 1:1 in millimetres. Check that the main
outside wall width measures 11800 mm and depth measures 11500 mm.
Compare text, layers, door swings and dimensions with the matching PDF.
The ground plan uses the northwest wall corner as (0,0) with north up.
First and roof plan origins are (20000,0) and (40000,0) respectively.
Use G-, F- and R- layer prefixes for ground, first and roof. OPENINGS
layers contain extra native dimension chains for the exterior openings.
G-ROUTE shows the entry path. R-PV groups each overhead module as a block
at its projected size. Refer to A-103 for the module size before tilt.
The site DXF shares the ground origin. Elevation baselines at finish
level start at X 24000, 47000, 70000 and 93000 for north, east, south
and west. The east-looking section starts at 116000. The boundary view
starts at 140000. Turn off SITE-GROUND to isolate site coordination work.
The IFC uses the ground plan origin with positive Y north. Coordinates
are local. The site outline and levels are provisional. Obtain field
measurements and verify boundaries, levels, access and local requirements.
The review PDF covers energy, rule checks and quantities. The Takeoff,
Walls and Openings CSV schedules use metres and reference the IFC. All model
quantities need professional verification. No structural calculations,
reinforcement schedules or tender prices are included.

Returning revisions
Keep the R03 files intact. Return a marked PDF and the revised DXF or IFC
with a short change list. Name each return after the source, base revision,
discipline and return number, for example Plans-R03-Civil-01.dxf and
Plans-R03-Civil-01.pdf. Increment the last number on subsequent returns.
Accepted changes must be reconciled with the design before a new issue.
"""


def require(test, message):
    if not test:
        raise ValueError(message)


def check_public(data, name):
    # Check uncompressed text too. The exact originals must never be silently redacted.
    private = rb"/Users/|/home/|[a-z]:[\\/]Users[\\/]|file://|[\w.+-]+@[\w.-]+\.[a-z]{2,}"
    require(not re.search(private, data, re.I), f"Check private references in {name}")


def pdf_check(path, count):
    reader = PdfReader(path, strict=True)
    require(len(reader.pages) == count, f"Unexpected page count in {path.name}")
    require(not reader.attachments and not reader.xmp_metadata, f"Unexpected embedded data in {path.name}")
    check_public(str(reader.metadata).encode(), path.name)
    for page in reader.pages:
        size = [float(n) * 25.4 / 72 for n in (page.mediabox.width, page.mediabox.height)]
        require(page.rotation == 0 and abs(size[0]-420)<.1 and abs(size[1]-297)<.1,
                f"Expected landscape A3 in {path.name}")
        content=page.extract_text()
        require("R03" in content and "NOT FOR CONSTRUCTION" in content,
                f"Wrong issue or missing concept note in {path.name}")
        check_public(content.encode(), path.name)
    return reader


def render(sheet, dest):
    # pdftoppm is the only renderer. cjpeg encodes its PPM without resizing.
    ppm = run(["pdftoppm", "-singlefile", "-r", str(DPI), str(sheet)],
              check=True, capture_output=True).stdout
    jpg = bytearray(run(["cjpeg", "-quality", "95", "-sample", "1x1", "-optimize",
                         "-progressive", "-strict"], input=ppm, check=True,
                        capture_output=True).stdout)
    # The PPM stream has no DPI field. Restore physical sheet size in JFIF APP0.
    require(jpg.startswith(b"\xff\xd8\xff\xe0\x00\x10JFIF\0"), "Expected a JFIF header")
    jpg[13:18] = pack(">BHH", 1, DPI, DPI)
    dest.write_bytes(jpg)
    with Image.open(dest) as image:
        image.load()
        require(image.format=="JPEG" and image.mode=="RGB" and image.info["dpi"]==(DPI,DPI)
                and image.size==tuple(math.ceil(mm*DPI/25.4) for mm in (420,297))
                and JpegImagePlugin.get_sampling(image)==0 and not image.getexif()
                and not image.info.get("comment"), f"Invalid sheet raster {dest.name}")


def archive(path, members):
    # Only explicit flat names and content, no host file paths, permissions or extra files.
    with ZipFile(path, "w") as output:
        for name, content in members.items():
            entry = ZipInfo(name)
            entry.compress_type = ZIP_STORED if name.endswith(".jpg") else ZIP_DEFLATED
            output.writestr(entry, content)
    with ZipFile(path) as check:
        require(check.testzip() is None and check.namelist()==list(members)
                and all(check.read(n)==data for n,data in members.items()),
                f"Invalid archive {path.name}")


def prepare(dest):
    scene=json.loads((SOURCE/'scene.json').read_text())
    require(scene['revision']=='R03', 'Regenerate the R03 scene before exporting.')
    panels=[o for o in scene['objects'] if o['name']=='PV module']
    require(len(panels)==10 and scene['site']['rainReserveLitres']==5000,
            'Check the PV allowance and water reserve before issuing the handoff.')
    for name in ORIGINALS:
        src = SOURCE/name
        require(src.is_file() and not src.is_symlink(), f"Expected a regular file at {src}")
        copyfile(src, dest/name)
        data = (dest/name).read_bytes()
        require(data == src.read_bytes(), f"Source changed during copy of {name}")
        if name.endswith((".ifc", ".dxf")):
            check_public(data, name)
    for name in DXFS:
        drawing = ezdxf.readfile(dest/name)
        audit = drawing.audit()
        model = drawing.modelspace()
        dims = {round(entity.get_measurement()) for entity in model.query("DIMENSION")}
        required = {11800,11500,3208}
        if name=="Plans.dxf":
            required.update((1400,6520,3947))
            require(len(model.query('INSERT[layer=="R-PV"]'))==len(panels),
                    'Missing projected solar array')
            for prefix in 'GFR':
                require(len(model.query(f'DIMENSION[layer=="{prefix}-OPENINGS"]'))>0,
                        'Missing aperture dimensions on '+prefix)
        else:
            for key in ('tank','run','pond','coop'):
                a,b,c,d=scene['site'][key]
                required.update((round((c-a)*1000), round((d-b)*1000)))
            required.update((2000,6650))
        require(drawing.units==4 and not audit.has_errors and not audit.has_fixes
                and required <= dims and any("R03" in t.dxf.text for t in drawing.modelspace().query("TEXT")),
                f"Unexpected issue, units, dimensions or audit findings in {name}")
    ifc = ifcopenshell.open(str(dest/MODEL))
    require(ifc.schema=="IFC4" and len(ifc.by_type("IfcBuildingStorey"))==3
            and "R03" in ifc.by_type("IfcProject")[0].Name, "Unexpected IFC issue")
    walls=ifc.by_type("IfcWall")
    devices=ifc.by_type("IfcSolarDevice")
    require(len(devices)==len(panels) and all(d.PredefinedType=="SOLARPANEL" for d in devices),
            "IFC solar devices differ from the roof drawing")
    require(sum(w.Tag.startswith("WALL-") for w in walls)==len(scene['walls'])
            and sum(w.Tag.startswith("BOUNDARY-") for w in walls)==6
            and {d.OverallWidth for d in ifc.by_type("IfcDoor") if d.PredefinedType=="GATE"}=={2000,6650}
            and len(ifc.by_type("IfcTank"))==1, "Incomplete IFC site coordination model")

    full = pdf_check(dest/ISSUE, 9)
    plans = pdf_check(dest/PLANS, 3)
    run(["pdftoppm", "-f", "1", "-l", "1", "-singlefile", "-scale-to", "520",
         "-jpeg", "-jpegopt", "quality=92,optimize=y", str(dest/ISSUE), str(dest/"cover")],
        check=True)
    with Image.open(dest/"cover.jpg") as preview:
        preview.load()
        require(preview.format=="JPEG" and preview.width==520 and preview.height in (367,368)
                and not preview.getexif(), "Check cover preview")
    for page, (code,title) in zip(full.pages[1:8], SHEETS.items(), strict=True):
        text = page.extract_text()
        require(code in text and "R03" in text and "NOT FOR CONSTRUCTION" in text,
                f"Wrong sheet or missing revision note for {code}")
        if code+".jpg" in PLAN_JPEGS:
            plan = plans.pages[PLAN_JPEGS.index(code+".jpg")]
            require(plan.get_contents().get_data() == page.get_contents().get_data(),
                    f"The standalone plan differs from the issue at {code}")
        sheet = dest/(code+".pdf")
        writer = PdfWriter()
        writer.add_page(page)
        writer.add_metadata({"/Title":f"Eden Cottage | {code} | {title} | R03","/Author":"Eden Cottage"})
        with sheet.open("wb") as output:
            writer.write(output)
        extracted = pdf_check(sheet, 1).pages[0]
        require(extracted.get_contents().get_data()==page.get_contents().get_data()
                and extracted.extract_text()==text, f"Page mismatch for {code}")
        render(sheet, dest/(code+".jpg"))

    support={}
    for file in ('Design-review-R03.pdf','Takeoff-R03.csv','Walls-R03.csv','Openings-R03.csv'):
        content=(ROOT/'docs/studies'/file).read_bytes()
        check_public(content,file)
        support[file]=content
    archive(dest/"Engineering-R03.zip", {
        **support,
        "README.txt": HANDOFF.encode("utf-8"),
        **{name:(dest/name).read_bytes() for name in ORIGINALS},
    })
    archive(dest/"Plans-JPEG-R03.zip", {name:(dest/name).read_bytes() for name in PLAN_JPEGS})


def main():
    if json.loads((SOURCE/'scene.json').read_text())['revision']!='R03':
        raise SystemExit('Use house/publish.py for the current package. This generator is for the R03 archive.')
    for command in ("pdftoppm", "cjpeg"):
        require(which(command), f"Missing {command}. Install Poppler and libjpeg-turbo.")
    scratch = ROOT/"tmp/house"
    scratch.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix="downloads-",dir=scratch) as staging:
        stage = Path(staging)
        prepare(stage)
        files = sorted(stage.iterdir())
        size = sum(p.stat().st_size for p in files)
        require(size < 90_000_000, "Downloads exceed the 90 MB budget")
        DEST.mkdir(parents=True,exist_ok=True)
        for path in files:
            print(f"{path.name:30} {path.stat().st_size:>12,} bytes")
            path.replace(DEST/path.name)
        print(f"{len(files)} downloads, {size:,} bytes")


if __name__ == "__main__":
    main()
