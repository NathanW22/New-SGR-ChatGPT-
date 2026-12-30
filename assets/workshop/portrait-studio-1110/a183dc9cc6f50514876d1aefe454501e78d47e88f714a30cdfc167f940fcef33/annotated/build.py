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
# portrait-studio-1110@a183dc9cc6f50514876d1aefe454501e78d47e88f714a30cdfc167f940fcef33
# Output SHA-256 d48cb4ad31c9aae16475f01eccf0ae0adb918ed583ff546c7fe973c60880384a
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build.py against the tracked source and referenced master art.
# Use portrait-studio-1100@9d3e32e437cf6e7aebfadade4ce5f855e2822ffead965b817a7f756e1b91d85a [workflow] Reuse the compiler workflow and its original art references.
# Provides [workflow] Offline browser build.
# See stamp.json for settings, input order and exact source hashes.
