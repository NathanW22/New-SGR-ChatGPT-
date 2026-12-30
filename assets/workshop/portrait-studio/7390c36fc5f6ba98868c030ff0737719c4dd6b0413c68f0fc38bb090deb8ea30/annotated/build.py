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
# portrait-studio@7390c36fc5f6ba98868c030ff0737719c4dd6b0413c68f0fc38bb090deb8ea30
# Output SHA-256 99cac806c36ea4b58c58c97bb9f037be9db4b783a0b9a05865f841d6d8df66a9
# Tool Dart JS and Python
# Source status source
# How Run python3 tools/preview/build.py. Source art comes from the pinned recipe.
# Use portrait-studio@8c7abca29bbcc03d45032d398fcbdd6c19599847a0beaa787d62c4ebaa3d62c8 [workflow] Keep the original offline compiler and template workflow. Rebuild against the updated source.
# Use portrait-study@03f4cf6ff7e3c03f484a3d21d783c151d346df3d0ffdc6bc6fc553c5caa70364 [style] Embed the original image and style JSON as the fixed art study.
# Provides [workflow] Rebuild the offline interface from Dart and HTML.
# See stamp.json for settings, input order and exact source hashes.
