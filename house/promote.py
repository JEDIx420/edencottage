"""Freeze an agreed Vincy proposal. A normal viewer build never calls this command."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'vincy'
ACCEPTED = WORK / 'accepted'
SCENE = ROOT / 'output/house/scene.json'

def promote(revision):
    if not re.fullmatch('V[0-9]{2,}', revision):
        raise SystemExit('Use the model revision, such as V04.')
    parts = ('scene.json','offsets.json','changes.json')
    source = {part: (WORK/part).read_bytes() for part in parts}
    scene, offsets, changes = (json.loads(source[k]) for k in parts)
    if scene['revision'] != revision:
        raise SystemExit('The revision argument must match the working scene.')
    if not isinstance(offsets, list) or not isinstance(changes, list):
        raise SystemExit('Check the offset and change lists.')
    if (ACCEPTED/'scene.json').exists():
        previous = json.loads((ACCEPTED/'scene.json').read_bytes())['revision']
        if int(previous[1:]) >= int(revision[1:]) and any(
                source[k] != (ACCEPTED/k).read_bytes() for k in parts):
            raise SystemExit('A changed release needs a new revision in house/vincy.py.')
    subprocess.run(['node','web/check-vincy.mjs'], cwd=ROOT, check=True)
    ACCEPTED.mkdir(exist_ok=True)
    SCENE.parent.mkdir(parents=True,exist_ok=True)
    for part in parts:
        (ACCEPTED/part).write_bytes(source[part])
    shutil.copyfile(ACCEPTED/'scene.json',SCENE)
    print(f'Pinned {revision}. Regenerate the matching drawings, model exports, review and viewer before publishing.')

if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--accept', required=True, help='Exact working revision already agreed by the owner')
    promote(args.parse_args().accept)
