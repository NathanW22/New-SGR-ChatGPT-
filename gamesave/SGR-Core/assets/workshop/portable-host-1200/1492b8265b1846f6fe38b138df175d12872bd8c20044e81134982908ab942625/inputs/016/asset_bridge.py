"""Connect campaign artwork and the portable skill archive without advancing play."""
from pathlib import Path
import json

from asset_skills import audit, catalog, check, dump, pair, preserve, record, verify, path_for
from campaign_save import read

BASE=Path(__file__).resolve().parents[1]/'assets/workshop'


def plan_source(gen):
    """Supply a usable call for a file-enabled image host. Never run it here."""
    return ('// @exec: {"yield_time_ms": 120000}\n'
            'const args = '+json.dumps(gen['args'],indent=2,ensure_ascii=False)+';\n'
            'const result = await tools.image_gen__imagegen(args);\n'
            'generatedImage(result);\n')


def archive_portrait(root,result,data,source=None,composition=None):
    gen=result['generation']
    fp=result['appearance']['fingerprint']
    vault=root/'asset-skills'
    check(not vault.is_symlink(),'Linked vault')
    master=list((BASE/'portrait-study').iterdir())
    check(len(master)==1,'Select the current portrait study')
    pin='portrait-study@'+master[0].name
    master_info=verify(BASE,pin)
    check(master_info['output']['sha256']==gen['style_sha256'],'Portrait reference changed')
    uses=[dict(skill=pin,role='style',how='Apply the oil finish, facial focus and rim light. Keep the current observed identity.')]
    refs=[Path(v) for v in gen['args']['referenced_image_paths']]
    files=[pair(p) for p in refs]
    if len(refs)>1 and refs[1].parent==BASE.parent/'contacts':
        pins=read(BASE.parents[1]/'tools/preview/contacts-pins.json')['tiles']
        prev=pins[int(refs[1].stem)]
        import hashlib
        check(verify(BASE,prev)['output']['sha256']==hashlib.sha256(files[1][1]).hexdigest(),
              'Tile reference mismatch')
        uses.append(dict(skill=prev,role='identity',how='Use the verified portrait for the prior observed appearance.'))
    elif len(refs)>1:
        previous=read(refs[1].with_suffix('.json'))
        if previous.get('asset_skill'):
            prev=previous['asset_skill']
            check(verify(vault,prev)['output']['sha256']==previous['sha256'],'Prior portrait mismatch')
            uses.append(dict(skill=prev,role='identity',how='Preserve this subject’s visible features across revisions.'))
    if composition:
        plan=json.loads(pair(composition)[1])
        index=audit(BASE,vault)
        for use in plan['uses']:
            if use['role']=='style' and use['skill']==pin:
                uses[0]=use
                continue
            check(use['role']!='identity','Identity must come from the archived subject')
            check(use['skill'] in index and use['role'] in index[use['skill']]['spec']['roles'],'Unknown contribution')
            uses.append(use)
        files.append(pair(composition))
    settings=dict(appearance=fp,requested_prompt=gen['args']['prompt'],palette=gen['palette'],
                  transparent_background=False,style=gen['style'],seed=None,model_version=None)
    spec=dict(name='portrait-'+fp[:24],kind='portrait',tool=gen['tool'],
              method='Match the visible ledger to the master study. Apply only observed appearance changes.',
              roles={'identity':'Use the verified appearance of this subject only, with current changes.',
                     'lighting':'Use the '+gen['palette']+' portrait lighting palette.'},
              settings=settings,uses=uses,provenance='source' if source else 'plan-only')
    code=pair(source) if source else ('requested.js',plan_source(gen).encode())
    preserve(vault,[BASE],uses)
    return record(vault,spec,('portrait.png',data),code,files)


def campaign_assets(root):
    """Only export audited files. Reject broken links between artwork and skills."""
    vault=root/'asset-skills'
    index=audit(vault)
    for path in (root/'appearance/assets').glob('*.json'):
        info=read(path)
        if 'asset_skill' in info:
            item=index.get(info['asset_skill'])
            check(item and item['output']['sha256']==info['sha256']
                  and item['spec']['settings'].get('appearance')==path.stem and
                  path.with_suffix('.png').is_file(),'Missing or mismatched portrait skill')
    for pin in index:
        directory=path_for(vault,pin)
        for f in directory.rglob('*'):
            if f.is_file():
                yield f.relative_to(root).as_posix(),pair(f)[1]
