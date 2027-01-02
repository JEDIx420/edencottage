"""Build the silent family reel after the Blender renders and Flyby.mp4 are ready.

Run `.venv/bin/python house/render_review.py` with ffmpeg and ffprobe on PATH.
The sources stay untouched. Only the caption strips are drawn here.
"""
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont
import reportlab

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/house'
FPS, WIDTH, HEIGHT, BAND=24,1280,800,80
FADE=.5
SHOTS=[
    ('Garden.png', 'House and garden'),
    ('Flyby.mp4', 'From the terrace to the east gate'),
    ('Entrance.png', 'Main entrance'),
    ('Living.png', 'Living room'),
    ('Music.png', 'Music alcove'),
    ('North-courtyard.png', 'Bamboo courtyard'),
    ('Dining.png', 'Dining room'),
    ('Kitchen.png', 'Kitchen and storage'),
    ('South-courtyard.png', 'Covered south courtyard'),
    ('Master.png', 'Master bedroom'),
    ('Office.png', 'Office and home cinema'),
    ('Bedroom.png', 'South-facing bedroom'),
    ('Roof.png', 'Rooftop garden and solar array'),
    ('Lounge.png', 'Lounge under the solar canopy'),
    ('Pond-and-coop.png', 'Pond and chicken run'),
    ('Exterior.png', 'East frontage'),
]
FONTS=Path(reportlab.__file__).parent/'fonts'
BOLD=ImageFont.truetype(str(FONTS/'VeraBd.ttf'),30)
LABEL=ImageFont.truetype(str(FONTS/'Vera.ttf'),24)
INK='#123D36'
PAPER='#FCFAF2'
ACCENT='#EAB587'


def strip(path, title, index, revision):
    band=Image.new('RGB',(WIDTH,BAND),INK)
    draw=ImageDraw.Draw(band)
    draw.rectangle((0,0,11,BAND),fill=ACCENT)
    draw.text((39,39),f'{index+1:02d}',font=BOLD,anchor='lm',fill=ACCENT)
    draw.text((112,39),title,font=BOLD,anchor='lm',fill=PAPER)
    draw.text((1240,39),f'Eden Cottage  /  {revision} concept',font=LABEL,anchor='rm',fill=PAPER)
    band.save(path)


def build(temp):
    revision=json.loads((OUT/'scene.json').read_text())['revision']
    cmd=['ffmpeg','-nostdin','-v','error','-y','-filter_complex_threads','2']
    graph=[]
    length=0.
    for i,(name,title) in enumerate(SHOTS):
        source=OUT/name
        card=temp/f'caption-{i}.png'
        strip(card,title,i,revision)
        still=source.suffix=='.png'
        duration=2.5 if still else 5.
        frames=round(duration*FPS)
        if still: cmd.extend(['-framerate',str(FPS)])
        cmd.extend(['-i',str(source),'-framerate',str(FPS),'-i',str(card)])
        # Only the architecture dissolves. Cut captions at the midpoint to
        # keep the lettering readable through every frame of the transition.
        overlap=FADE/2 if i in (0,len(SHOTS)-1) else FADE
        for k,part in enumerate(('shot','label')):
            n=frames-round(FPS*overlap) if k else frames
            repeat=f'loop=loop={n-1}:size=1:start=0,' if still or k else ''
            scale=f'scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},' if not k else ''
            graph.append(f'[{2*i+k}:v]{scale}setsar=1,format=yuv444p,{repeat}'
                         f'trim=end_frame={n},settb=1/{FPS},setpts=N,fps={FPS}[{part}{i}]')
        if i:
            offset=length-FADE
            graph.append(f'[{previous}][shot{i}]xfade=transition=fade:duration={FADE}:offset={offset}[mix{i}]')
            previous=f'mix{i}'
            length=offset+duration
        else:
            previous='shot0'
            length=duration
    labels=''.join(f'[label{i}]' for i in range(len(SHOTS)))
    graph.append(f'{labels}concat=n={len(SHOTS)}:v=1:a=0,fps={FPS}[band]')
    graph.append(f'[{previous}][band]vstack=inputs=2:shortest=1,format=yuv420p[result]')
    staged=temp/'Review.mp4'
    cmd.extend(['-filter_complex',';'.join(graph),'-map','[result]','-an',
                '-r',str(FPS),'-c:v','libx264','-threads','3','-crf','18','-movflags','+faststart',
                '-metadata',f'title=Eden Cottage {revision} | Family review',str(staged)])
    subprocess.run(cmd,check=True)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(staged),'-f','null','-'],check=True)
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(staged)]))['streams']
    stream,=streams
    assert stream['codec_name']=='h264' and stream['width']==WIDTH and stream['height']==HEIGHT+BAND
    assert abs(float(stream['duration'])-length)<=1/FPS, stream['duration']
    assert staged.stat().st_size<35_000_000
    print('Review reel',stream['nb_frames'],'frames,',stream['duration'],'seconds,',staged.stat().st_size,'bytes')
    staged.replace(OUT/staged.name)


if __name__=='__main__':
    work=ROOT/'tmp/house'
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        build(Path(tmp))
