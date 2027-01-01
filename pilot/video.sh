#!/bin/sh
# Keep completed frames if rendering was interrupted. Start with an empty tmp/frames after edits.
set -eu
cd "$(dirname "$0")/.."
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --python-exit-code 1 -P pilot/scene.py -- --video
ffmpeg -hide_banner -loglevel error -framerate 24 -i tmp/frames/%04d.png \
    -pix_fmt yuv420p -c:v libx264 -crf 17 -movflags +faststart -an \
    -metadata title='Garden room | File exchange test only' -y output/pilot/Room-test.mp4
