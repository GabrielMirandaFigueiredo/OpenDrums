#!/bin/bash
cd ~/workspace/opendrums/blender
B=$HOME/workspace/tools-blender/blender-4.0.2-linux-x64/blender
run(){ echo "=== $* $(date +%H:%M:%S)"; flock /tmp/opendrums-render.lock "$B" -b --python "$@" 2>&1 | grep -E 'RENDER_OK|Saved:|Error|Traceback'; }
run cena_percussao.py -- --engine eevee --samples 8 --res 960x540 --out ~/workspace/opendrums/blender/preview-percussao-logo.png
for kit in arena rusty unruly jazz brushes metal extreme naked vintage garage; do
  run cena_kits.py -- --kit $kit --engine eevee --samples 8 --fog 0.001 --res 640x360 --out ~/workspace/opendrums/blender/kits/preview-kit-$kit-logo.png --blend /tmp/logo-$kit.blend
done
echo LOGO_BATCH_DONE
