"""Review the pilot handoff, including a reversible CAD edit and test form filling."""
import io
import json
import subprocess
from pathlib import Path

import ezdxf
import ifcopenshell
from pypdf import PdfReader, PdfWriter

base = Path(__file__).resolve().parents[1]
out = base / "output/pilot"
spec = json.loads((base / "pilot/room.json").read_text())
doc = ezdxf.readfile(out / "Room-test.dxf")
assert doc.units == 4 and doc.dxfversion == "AC1024"
plan = doc.modelspace()
dims = list(plan.query('DIMENSION'))
assert all(e.get_geometry_block() is not None for e in dims)
actual = [round(e.get_measurement()) for e in dims]
expected = [spec["width"], spec["depth"], spec["front_door"]["width"],
            spec["front_window"]["width"], spec["right_window"]["width"],
            spec["width"]+2*spec["roof"]["overhang"], spec["height"], spec["height"]+spec["roof"]["thickness"]]
assert expected == actual
insert = plan.query('INSERT[name=="FIXED-FRONT"]').first
start = insert.dxf.insert
insert.translate(100,0,0)
memory = io.StringIO()
doc.write(memory)
memory.seek(0)
edit = ezdxf.read(memory)
audit = edit.audit()
assert not audit.has_errors and not audit.has_fixes
assert (edit.modelspace().query('INSERT[name=="FIXED-FRONT"]').first.dxf.insert - start).x == 100
print('Verified eight CAD dimensions and reopened a trial edit in memory.')
building = ifcopenshell.open(str(out / "Room-test.ifc"))
door = building.by_type("IfcDoor")[0]
windows = {e.Name:e.OverallWidth for e in building.by_type("IfcWindow")}
assert [door.OverallWidth,windows['Front window'],windows['Right window']] == actual[2:5]
for path in (base / "output/pdf/Eden-Cottage.pdf", out / "Room-test.pdf"):
    reader = PdfReader(path)
    content = ''.join(page.extract_text() for page in reader.pages)
    assert all(str(n) in content for n in actual)
    if path.stem == "Room-test":
        assert len(reader.pages) == 1 and not reader.get_fields()
        continue
    assert len(reader.pages) == 6
    fields = reader.get_fields()
    assert len(fields) == 6 and all(f.get('/V','')=='' for f in fields.values())
    writer = PdfWriter(clone_from=reader)
    samples = {name:f'Test entry for {name}.' for name in fields}
    writer.update_page_form_field_values(writer.pages[-1],samples,auto_regenerate=False)
    stream=io.BytesIO()
    writer.write(stream)
    stream.seek(0)
    filled=PdfReader(stream)
    for ref in filled.pages[-1]['/Annots']:
        widget=ref.get_object()
        key=widget['/T']
        assert filled.get_fields()[key]['/V'] == widget['/V'] == samples[key]
        assert samples[key].encode() in widget['/AP']['/N'].get_data()
print('Saved IFC opening widths and both PDF dimension sets agree with CAD. Form fields work in a test copy.')
movie = out / "Room-test.mp4"
if movie.exists():
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))
    track=info['streams'][0]
    assert track['codec_name']=='h264' and int(track['nb_frames'])==168
    assert track['pix_fmt']=='yuv420p' and float(track['duration'])==7.0
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    print('Verified seven seconds of H.264 video, all 168 frames decode.')
