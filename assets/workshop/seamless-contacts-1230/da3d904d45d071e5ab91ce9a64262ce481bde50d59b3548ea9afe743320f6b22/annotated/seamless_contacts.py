"""Offline Contacts. Mirror contactBook in Dart and check parity in test_seamless_contacts."""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path

from campaign_save import load, require
from portrait_brief import KEYS
from portrait_view import details as appearance_details
from social import contact_rows
from social_life import limits, scores
from world_sim import active
from ui_edit import run

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'tools/preview'
INDEX = json.loads((PREVIEW / 'contact-index.json').read_text())


def text(v):
    return (v.strip() or None) if isinstance(v, str) else None


def visible(row):
    return (isinstance(row, dict) and row.get('hidden') is not True
            and row.get('private') is not True and row.get('known') is not False
            and row.get('visibility') in (None, 'public', 'player', 'observed'))


def linked(row, who):
    return (who in (row.get('agent'), row.get('contact_id'))
            or any(isinstance(row.get(k), list) and who in row[k]
                   for k in ('contact_ids', 'participants')))


def deadline(order, clock):
    m = re.search(r'within (\d+) hours of Day (\d+) (\d\d):(\d\d)', order, re.I)
    t = re.fullmatch(r'(\d\d):(\d\d)', clock.get('local_time') or '')
    if not m or not t:
        return
    hours, day, h, minute = map(int, m.groups())
    if h > 23 or minute > 59:
        return
    end = day * 1440 + (h + hours) * 60 + minute
    left = end - clock['day'] * 1440 - int(t[1]) * 60 - int(t[2])
    delta = f'{left//60}h {left%60:02}m left' if left > 0 else 'Deadline reached'
    return f'Day {end//1440} · {end%1440//60:02}:{end%60:02} · {delta}'


def portrait(save, fp, tile):
    if not re.fullmatch('[a-f0-9]{64}', fp):
        return
    folder = save / 'appearance/assets'
    img, meta = (folder / (fp + ext) for ext in ('.png', '.json'))
    try:
        if not any(p.is_symlink() for p in (folder.parent, folder, img, meta)) and img.is_file() and meta.is_file():
            info = json.loads(meta.read_text())
            data = img.read_bytes()
            if (info.get('fingerprint') == fp and info.get('sha256') == hashlib.sha256(data).hexdigest()
                    and data.startswith(b'\x89PNG\r\n\x1a\n')):
                return base64.b64encode(data).decode()
    except (OSError, ValueError, AttributeError):
        pass
    if tile is not None:
        return base64.b64encode((ROOT / f'assets/contacts/{tile}.png').read_bytes()).decode()


def project(save, with_art=True):
    snap = load(save)
    r = snap['records']
    clock, scene = r['clock_state'], r['context_pack']
    layout = run(save/'ui', 'status')['layout']
    details = layout['visuals']['dossiers']
    cards, positions, links = [], {}, []
    history = list(filter(visible, r['history']['events']))
    gear = any((text(v.get('name') if isinstance(v, dict) else v) or '').lower()
               in ('secure communicator', 'comlink', 'communicator') for v in r['inventory'].get('items', []))
    can_act = not r.get('progression',{}).get('combat') and r['character']['alive'] and not r['gate_run'].get('active') and scene.get('pending_action') is None

    for n in r['npcs'].get('records', []):
        if not visible(n) or not (who := text(n.get('id'))):
            continue
        c = n.get('public_contact') or {}
        old = INDEX['legacy'].get(who)
        if not visible(c) or not (old or c or n.get('known') is True or any(
                text(n.get(k)) for k in ('public_name', 'public_role', 'last_seen'))):
            continue
        masked = c.get('identified') is False or n.get('identity_known') is False
        name = text(c.get('name')) or text(n.get('public_name'))
        if masked or (old and name and name != old[0]):
            old = None
        tile = old[2] if old else None
        identified = not masked and bool(name or tile in (0, 1, 2))
        display = (name or old[0]) if identified else text(c.get('alias')) or (
            'Unidentified woman' if tile == 3 else 'Unidentified contact')
        role = text(c.get('role')) or text(n.get('public_role')) or (old[1] if old else None)
        suspect = c.get('role_confirmed') is False or bool(re.match(r'^(suspected|possible|alleged|rumored)\b', role or '', re.I))
        card = dict(name=display, identified=identified, suspected=suspect, scores={},
                    facts=[], operations=[], leads=[], history=[], appearance=[])

        def add(group, label, value, source=None):
            value = text(value)
            if not details or not value or any(x['label'] == label and x['value'] == value for x in card[group]):
                return
            item = {'label': label, 'value': value}
            if text(source):
                item['source'] = text(source)
            card[group].append(item)

        for key, val in [('role', role), ('circle', text(c.get('circle')))]:
            if val:
                card[key] = val
        if c.get('origin') == 'network-152':
            card['expanded'] = True
        age = c.get('age', n.get('age') if tile == 0 else None)
        months = c.get('relationship_months', n.get('relationship_months') if tile == 0 else None)
        if identified and type(age) is int and age > 0:
            card['age'] = age
        if identified and type(months) is int and months >= 0:
            card['duration'] = ('New contact' if not months else
                                f'Known for {months} month' + ('s' if months != 1 else ''))
        pc = r['character']['id']
        values = {}
        for key in ('trust', 'respect', 'loyalty', 'attraction','rivalry'):
            v = (c.get('metrics') or {}).get(key, n.get(key) if tile == 0 else None)
            if type(v) is int and 0 <= v <= 100:
                values[key] = v
        if identified:
            card['scores'] = {k.title():v for k,v in scores(r.get('social',{}),who,pc,values,True).items()}
        for key, label in [('affiliation', 'Affiliation'), ('relationship', 'Connection'),
                           ('location', 'Last known location'), ('last_seen', 'Last seen'),
                           ('status', 'Status'), ('equipment', 'Observed equipment'),
                           ('appearance', 'Appearance'), ('shared', 'Shared knowledge')]:
            add('facts', label, c.get(key))
        if not masked and c.get('last_seen') is None:
            add('facts', 'Last seen', n.get('last_seen'))
        if tile == 0:
            if c.get('location') is None:
                add('facts', 'Last known location', n.get('location'))
            payment = n.get('payment_received')
            if type(payment) is int and payment >= 0 and any(
                    'Veyra received initial bounty payment' in str(e.get('event')) for e in history):
                add('facts', 'Initial payment', f'{payment:,} credits received by Veyra', 'Payment record')
        if tile == 1 and 'trained by Mace Windu' in str(r['character'].get('backstory')):
            add('facts', 'Personal history', 'Trained you in the Jedi Order.', 'Your recollection')
        if not identified:
            add('leads', 'Identity', 'No confirmed name on record.')
        if suspect:
            add('leads', 'Possible role', role)
        intel = r['intelligence']
        if tile == 3 and visible(intel) and 'cylinders held by unknown woman' in str(intel.get('evidence_custody')):
            add('facts', 'Evidence custody', 'Last recorded with the intelligence cylinders.', 'Surveillance')
            for note in intel.get('observed', []):
                if isinstance(note, str) and note.startswith('Three cylinders:'):
                    add('facts', 'Recorded labels', note[16:], 'Surveillance')
        order = text(c.get('order', n.get('order') if tile == 1 else None))
        alert = text(c.get('alert'))
        if order:
            due = deadline(order, clock)
            add('operations', 'Order', order)
            if due:
                card['deadline'] = due
                add('operations', 'Deadline', due)
            alert = alert or ('Deadline reached' if 'reached' in (due or '') else
                              'Recall order active' if 'return to coruscant' in order.lower() else 'Order on file')
        if alert:
            card['alert'] = alert
        for m in r['missions'].get('records', []):
            if masked or not visible(m) or not linked(m, who):
                continue
            refinery = m.get('id') == 'refinery'
            label = text(m.get('public_title')) or text(m.get('title')) or (
                'Refinery reconnaissance' if refinery else 'Linked mission')
            add('operations', label, m.get('objective') or ('Active' if m.get('status') == 'active' else m.get('status')))
            if m.get('agent') == who and (refinery or m.get('reported') is True):
                for f in m.get('findings', []):
                    add('operations', 'Reported finding', f)
        for e in history:
            v = text(e.get('event'))
            if masked or not v:
                continue
            if (tile == 0 and v == 'Revealed Jedi identity; learned dossier contents'
                    and 'Rick is a Jedi' in n.get('knowledge', [])):
                add('history', text(e.get('time')) or 'Disclosure',
                    'You revealed your Jedi identity and learned what was in the dossier.')
            if (linked(e, who) or (tile == 0 and (re.search(r'\bVeyra\b', v) or 'received refinery report' in v))
                    or (tile == 1 and re.search(r'\bMace\b', v))):
                add('leads' if e.get('confirmed') is False else 'history',
                    text(e.get('time')) or 'Recorded encounter',
                    '. '.join(t[0].upper() + t[1:] for t in v.split('; ') if t), e.get('source'))
        for key in ('facts', 'leads', 'events', 'operations'):
            group = 'history' if key == 'events' else key
            for e in c.get(key) or []:
                if isinstance(e, str):
                    add(group, 'Unconfirmed' if key == 'leads' else 'Recorded', e)
                elif visible(e):
                    add('leads' if e.get('confirmed') is False else group,
                        text(e.get('label')) or text(e.get('time')) or 'Recorded', e.get('text'), e.get('source'))
        if identified:
            for row in contact_rows(r.get('social',{}),r['character']['id'],who):
                add(*row)
        card['history'].reverse()
        known = r.get('appearance', {}).get('characters', {}).get(who, {})
        fp = text(known.get('known'))
        rev = next((v for v in reversed(known.get('history', [])) if v.get('fingerprint') == fp
                    and known.get('known_turn') in (None, v.get('turn'))), None)
        species = text(c.get('species'))
        if fp and rev and not masked:
            visual = rev.get('visual', {})
            traits = {} if visual.get('disguise') else visual.get('physical_traits') or {}
            traits = traits if isinstance(traits,dict) else {}
            species = species or text(traits.get('species'))
            add('appearance', 'Last observed turn', str(known.get('observed_turn',rev['turn'])))
            add('appearance', 'Appearance revision', str(known.get('observed_count',1)))
            if identified or visual.get('disguise'):
                for label,value in appearance_details(visual):
                    add('appearance',label,value)
            if identified:
                for k in KEYS:
                    val = traits.get(k)
                    if type(val) in (str, int):
                        add('appearance', 'Height (cm)' if k == 'heightCm' else k.title(), str(val))
            if with_art and layout['imagery']['cinematic']:
                index = tile if old and old[3] == fp else INDEX['network'].get(fp) if card.get('expanded') else None
                if png := portrait(save, fp, index):
                    card['png'] = png
        if species:
            card['species'] = species
        route = None
        if tile == 0 and ('Contact Veyra' in (scene.get('choices') or []) or any(
                'received refinery report' in str(e.get('event')) for e in history)):
            route = 'Refinery report channel'
        if tile == 1 and any('acknowledged recall' in str(e.get('event')) for e in history):
            route = 'Recall return channel'
        channel = text(c.get('channel', route))
        relay = c.get('relay') or {}
        if channel and visible(relay):
            card['channel'] = channel
        reason = ('No known comm channel' if not channel else
                  'Contact paused' if identified and 'CONTACT' in limits(r.get('social',{}),who,pc,True) else
                  'Channel unavailable' if not active(n) or n.get('available') is False or not visible(relay) or relay.get('available') is False else
                  'No communicator in inventory' if not gear else
                  'Resolve the pending scene first' if not can_act else None)
        if reason:
            card['blocked'] = reason
        positions[who] = len(cards)
        links.append(c.get('connections') or [])
        cards.append(card)
    if details:
        for i, c in enumerate(cards):
            if c['identified']:
                known = [positions[k] for k in links[i] if isinstance(k, str) and k in positions
                         and positions[k] != i and cards[positions[k]]['identified']]
                if known:
                    c['connections'] = list(dict.fromkeys(known))
    return dict(contacts=cards, day=clock['day'], turn=clock['turn'], time=clock.get('local_time'),
                checkpoint=snap['sha256'], charts=layout['visuals']['charts'], details=details,
                portraitSize=layout['imagery']['portrait_size'])


def export(save, out):
    require(not out.resolve().is_relative_to(save.resolve()), 'Export outside save')
    book = project(save)
    template = (PREVIEW/'seamless_contacts.html').read_text()
    pins = json.loads((PREVIEW/'contacts-pins.json').read_text())
    pins.pop('layout', None)
    out.write_text(template.replace('/*PINS*/', json.dumps(pins))
                   .replace('/*BOOK*/', json.dumps(book).replace('<', r'\u003c')), encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--save', type=Path, required=True)
    p.add_argument('--html', type=Path, required=True)
    a = p.parse_args()
    export(a.save, a.html)

# SGR ASSET SKILL 1
# seamless-contacts-1230@da3d904d45d071e5ab91ce9a64262ce481bde50d59b3548ea9afe743320f6b22
# Output SHA-256 fefc3ee418ba7854e73acc4f47ac9de243bee8d6f299241e393a9403c046a5e2
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Render public records with tools/seamless_contacts.py. Embed only last observed artwork and the local relay draft.
# Use contact-screen-1230@c59ffdc0f9adaea86de31d7b7d00f6fc98e3d80efe4ffd52f865d8b432939741 [layout] Use the same public fields and relay contract.
# Provides [layout] Inline mobile overview, four tabs and reversible navigation.
# See stamp.json for settings, input order and exact source hashes.
