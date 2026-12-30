from pathlib import Path
import subprocess, tempfile
p=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as folder:
    js=Path(folder)/'game.js'
    subprocess.run(['dart','compile','js','-O2','--no-source-maps',str(p/'web.dart'),'-o',str(js)],check=True)
    out=p.parents[1]/'SGR-Gate-Dispatch.html'
    out.write_text((p/'page.html').read_text(encoding='utf-8').replace('/*DART*/',js.read_text().replace('</script','<\\/script')),encoding='utf-8')

import json, base64
root=p.parents[1]
with tempfile.TemporaryDirectory() as folder:
    js=Path(folder)/'studio.js'
    subprocess.run(['dart','compile','js','-O2','--no-source-maps',str(p/'studio.dart'),'-o',str(js)],check=True)
    page=(p/'studio.html').read_text(encoding='utf-8')
    for key,data in {
        'STYLE':(root/'assets/concept/style.json').read_text(encoding='utf-8'),
        'ART':base64.b64encode((root/'assets/concept/portrait-direction.png').read_bytes()).decode(),
        'ORIGINAL':json.dumps((p/'original-triptych.js').read_text(encoding='utf-8')),
        'DART':js.read_text(encoding='utf-8')
    }.items():
        page=page.replace('/*'+key+'*/',data.replace('</script','<\\/script'))
    (root/'docs/SGR-Portrait-Studio.html').write_text(page,encoding='utf-8')

with tempfile.TemporaryDirectory() as folder:
    js=Path(folder)/'story.js'
    subprocess.run(['dart','compile','js','-O2','--no-source-maps',str(p/'story.dart'),'-o',str(js)],check=True)
    page=(p/'story.html').read_text(encoding='utf-8')
    art=base64.b64encode((root/'assets/concept/night-freight.png').read_bytes()).decode()
    page=page.replace('/*ART*/',art).replace('/*DART*/',js.read_text(encoding='utf-8').replace('</script','<\\/script'))
    (root/'docs/SGR-Story-Forge.html').write_text(page,encoding='utf-8')

# SGR ASSET SKILL 1
# gate-dispatch-1140@eac74598eaeb805397b2d60c5d20033682421a3d95ed8ee10313497d66a95fae
# Output SHA-256 f0da734fcd574872a28c98807dddf197706e849e2c736e57462e5b66c86f519b
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build.py against the tracked source and referenced master art.
# Use gate-dispatch-1130@2713334a2feafd4b11a670407d011be7a1f435f5393eb1168db2306b21e160ee [workflow] Reuse the compiler workflow and its original art references.
# Provides [workflow] Offline browser build.
# See stamp.json for settings, input order and exact source hashes.
