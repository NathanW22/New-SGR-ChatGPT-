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
# story-forge-1180@7d56d9aa70ca70b3b4aa2ee81dea1cb0220001c1afafb13db0e7bba0242fec9f
# Output SHA-256 c9031c4d664f2cf385e3dfb02ab59d85644208debfae98fc7cdd709257be8061
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/preview/build.py against the tracked source and referenced master art.
# Use story-forge-1170@38cdcda87fc57a8c9489744e0ce2ea41c8d8e6bba9c9c7cd23d5bc0a0487fd12 [workflow] Reuse the compiler workflow and its original art references.
# Provides [workflow] Offline browser build.
# See stamp.json for settings, input order and exact source hashes.
