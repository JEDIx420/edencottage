"""Package only the sample files. Exclude the private, fillable family brief."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base=Path(__file__).resolve().parents[1] / 'output'
def package(name, files):
    with ZipFile(base / name, 'w', ZIP_DEFLATED) as archive:
        for f in files:
            archive.write(base / 'pilot' / f, f)
    with ZipFile(base / name) as archive:
        assert archive.testzip() is None
        print(name,archive.namelist())
package('Engineer-test.zip',['Room-test.pdf','Room-test.dxf','Room-test.ifc'])
package('Family-preview.zip',['Room-test.mp4','Room-test.png','Room-cutaway.png',
                            'Room-test.glb','Room-test.usdz','Room-test.pdf'])
