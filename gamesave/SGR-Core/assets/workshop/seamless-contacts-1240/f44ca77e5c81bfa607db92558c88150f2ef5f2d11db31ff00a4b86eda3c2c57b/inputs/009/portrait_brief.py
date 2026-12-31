"""Translate known visual revisions into artist instructions without reference labels."""
import json
from portrait_view import visible

KEYS = ('species','physique','heightCm','face','eyes','hair','complexion',
        'distinguishing','movement','expression','presentation','form')


def profile(person):
    dossier = person.get('dossier') or {}
    identity = dossier.get('Identity') or {}
    appearance = dict(dossier.get('Appearance') or {})
    observed = person.get('appearance')
    if isinstance(observed,dict):
        appearance.update(observed)
    elif observed:
        appearance = {'form': observed}
    species = person.get('species',identity.get('species'))
    if species:
        appearance.setdefault('species',species)
    return (person.get('age',identity.get('age')),species,
            {k:appearance[k] for k in KEYS if k in appearance})


def visible_items(items):
    if isinstance(items,dict):
        items = list(items.values())
    if not isinstance(items,list):
        items = [items]
    return [x if isinstance(x,str) else x['name'] for x in items
            if isinstance(x,str) or isinstance(x,dict) and visible(x) and isinstance(x.get('name'),str)]


def brief(visual):
    age = visual.get('age')
    if visual.get('disguise'):
        mask = visual['disguise']
        outer = mask.get('visible_description','concealing attire') if isinstance(mask,dict) else mask
        return 'Fully clothed disguised figure. Preserve concealment. Show only the observed disguise. '+str(outer)
    details = visual.get('physical_traits',{})
    if not isinstance(details,dict):
        details = {'form':details}
    values = {k:details[k] for k in KEYS if isinstance(details.get(k),(str,int))}
    if type(age) is int:
        values['age'] = age
    if type(age) is int and age >= 21:
        style = ('Cinematic dark fantasy portrait. Three-quarter view, luminous edge light, '
                 'tailored opaque fabric. Express personality through eye contact and posture. ')
        if 'equipment' in visual:
            values.pop('presentation',None)
            values['equipped'] = visible_items(visual['equipment'])
    else:
        for k in ('physique','presentation','expression','movement','form'):
            values.pop(k,None)
        style = 'Neutral, age-appropriate face study in modest clothing. '
    for key in ('injuries','cybernetics'):
        parts = [{k:part[k] for k in ('location','visible_description','status') if k in part}
                 for part in visual.get(key,[])
                 if visible(part) and part.get('status') not in ('healed','removed')]
        if parts:
            values[key]=parts
    for key in ('condition','corruption'):
        if visual.get(key):
            values[key]=visual[key]
    return (style+'Match age, anatomy, face and visible equipment. Fully clothed. '
            'Preserve identity. No text, extra gear or invented injuries. '
            +json.dumps(values,ensure_ascii=False,sort_keys=True))


def recipe(visual, prior=None, palette='auto'):
    """Make a runnable image-tool request. No network access or save mutation."""
    import hashlib
    from pathlib import Path
    from campaign_save import require
    root=Path(__file__).resolve().parents[1]
    style=json.loads((root/'assets/concept/style.json').read_text(encoding='utf-8'))
    source=style['original']
    image=root/source['image']
    require(hashlib.sha256(image.read_bytes()).hexdigest()==source['sha256'],'Style image mismatch')
    text=brief(visual)
    single=style['single']
    eligible=type(visual.get('age')) is int and visual['age']>=21 and not visual.get('disguise')
    if palette=='auto':
        palette=next((v for k,v in [('hunting robes','hunt'),('Dathomiri','ritual'),
                                     ('velvet suit','city'),('evening gown','city')] if k in text),'neutral')
    require(palette in single['settings'],'Unknown light palette')
    parts=[single[k] for k in ('composition','finish','light','identity')]
    refs=[str(image)]
    if prior and eligible:
        parts.append(single['continuity'])
        refs.append(str(prior))
    parts.extend([single['adult' if eligible else 'neutral'],single['settings'][palette],text])
    return {'tool':source['tool'],'style':style['id'],'style_sha256':source['sha256'],
            'palette':palette,'args':{'prompt':'\n'.join(parts),'transparent_background':False,
                                    'referenced_image_paths':refs}}
