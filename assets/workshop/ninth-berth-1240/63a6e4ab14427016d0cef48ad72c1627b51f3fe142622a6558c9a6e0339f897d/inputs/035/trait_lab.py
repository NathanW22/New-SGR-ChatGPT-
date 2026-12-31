"""1.21 development seam. Pure replay over a disposable actor, never a campaign writer."""
import argparse
import hashlib
import json
import re
from pathlib import Path

BANK = Path(__file__).resolve().parents[1] / 'test/fixtures/trait_bank.v1.json'
ACTIONS = ('verify', 'protect', 'withdraw', 'pursue', 'repair', 'negotiate')
UNITS = ('minutes','effort','materials')
CONTEXT = {'danger', 'uncertain', 'crowd', 'confined', 'wounded', 'fault', 'deadline',
           'partner', 'isolated', 'afraid', 'night', 'retreat', 'familiar', 'watched'}
EVENTS = {'protected', 'abandoned', 'corrected', 'misidentified', 'escaped',
          'repaired', 'debriefed', 'trained', 'betrayed', 'recovered', 'composure_drill', 'field_treatment'}
TRACKS = ('flight', 'triage', 'intel', 'engineering', 'protection', 'practice')
MEASURES = {'pc': {'engineering', 'social', 'duel', 'force', 'interventions'},
            'npc': set(TRACKS) | {'contracts'}}
SOURCES = {'aptitude', 'burden', 'background', 'learned', 'milestone'}
MAX_EFFECT = 2
MAX_REFUND = 2


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def exact(row, keys):
    ensure(type(row) is dict and set(row) == set(keys.split()), f'Expected fields {keys}')


def number(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def token(value):
    return type(value) is str and bool(re.fullmatch(r'[a-z][a-z0-9_-]{0,47}', value))


def terms(value, allowed=None):
    ensure(type(value) is str, 'Expected pipe tags')
    parts = value.split('|') if value else []
    ensure(all(token(p) for p in parts) and len(set(parts)) == len(parts)
           and (allowed is None or set(parts) <= set(allowed)), f'Invalid tags {value}')
    return set(parts)


def unique(pairs):
    out = {}
    for k, value in pairs:
        ensure(k not in out, f'Duplicate JSON key {k}')
        out[k] = value
    return out


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def table(rows, prefix, shape):
    ensure(type(rows) is list and rows, f'Missing {prefix} table')
    result = {}
    for row in rows:
        exact(row, 'id label '+shape)
        k = row['id']
        ensure(type(k) is str and re.fullmatch(prefix+r'[0-9]{4}', k)
               and k not in result, f'Duplicate or bad key {k}')
        ensure(type(row['label']) is str and 0 < len(row['label'].strip()) <= 60,
               f'Invalid label {k}')
        result[k] = row
    return result


class Bank:
    def __init__(self, data):
        exact(data, 'schema revision traits backgrounds efficiencies incidents')
        ensure(data['schema'] == 'sgr.traits.v1' and token(data['revision']), 'Unknown trait revision')
        self.pin = digest(data)
        self.paths = {}
        self.traits = table(data['traits'], 'TR', 'source cost group tags effects learn retire milestone')
        self.jobs = table(data['backgrounds'], 'BG', 'grants')
        granted = set()
        for job in self.jobs.values():
            ids = job['grants']
            ensure(type(ids) is list and 1 <= len(ids) <= 3 and
                   all(type(i) is str and i in self.traits and self.traits[i]['source'] == 'background'
                       for i in ids) and len(ids) == len(set(ids)), 'Invalid background grants')
            self.compatible(ids)
            granted.update(ids)
        for k, t in self.traits.items():
            source = t['source']
            ensure(source in SOURCES and (token(t['group']) or t['group'] == '')
                   and terms(t['tags']), f'Bad classification {k}')
            lo, hi = {'aptitude': (1, 3), 'burden': (-2, -1)}.get(source, (0, 0))
            ensure(number(t['cost'], lo, hi) and (source != 'background' or k in granted),
                   f'Bad cost or unreferenced training {k}')
            ensure((source == 'learned') == (t['learn'] is not None), f'Invalid learning rule {k}')
            milestone = t['milestone']
            ensure((source=='milestone')==(milestone is not None), f'Unowned milestone {k}')
            if milestone is not None:
                exact(milestone,'path role stage needs')
                needs = milestone['needs']
                role = milestone['role']
                ensure(token(milestone['path']) and not t['group'] and role in MEASURES
                       and number(milestone['stage'],1,5) and type(needs) is dict
                       and 1 <= len(needs) <= 3 and set(needs) <= MEASURES[role]
                       and all(number(v,1,500) for v in needs.values()), f'Unknown milestone {k}')
                self.paths.setdefault(milestone['path'],[]).append(t)
            for rule in (t['learn'], t['retire']):
                if rule is not None:
                    exact(rule, 'event days')
                    ensure(rule['event'] in EVENTS and number(rule['days'], 2, 12), f'Bad evidence {k}')
            if t['retire'] is not None:
                ensure(source in ('burden','learned') and
                       (not t['learn'] or t['learn']['event'] != t['retire']['event']),
                       f'Invalid retirement rule {k}')
            effects = t['effects']
            ensure(type(effects) is list and 1 <= len(effects) <= 4, f'Empty or excessive effects {k}')
            seen = set()
            for e in effects:
                exact(e, 'action when unless step cue')
                tags = terms(e['when'], CONTEXT)
                avoid = terms(e['unless'], CONTEXT)
                ensure(tags and not tags & avoid and e['action'] in ACTIONS
                       and number(e['step'], -1, 1) and e['step'], f'Bad effect {k}')
                key = (e['action'], tuple(sorted(tags)), tuple(sorted(avoid)))
                ensure(key not in seen, f'Repeated condition {k}')
                seen.add(key)
                cue = e['cue']
                ensure(type(cue) is str and 4 <= len(cue.strip()) <= 112 and
                       not re.search(r'[\d\r\n{}"]|\b(?:vader|magic|player|concord)\b', cue, re.I),
                       f'Unsafe or unbounded cue {k}')
            if source == 'burden':
                ensure(all(e['step'] < 0 for e in effects), f'Unfunded upside {k}')

        for path, tiers in self.paths.items():
            tiers.sort(key=lambda card: card['milestone']['stage'])
            previous = {}
            for stage,card in enumerate(tiers,1):
                row = card['milestone']
                needs = row['needs']
                ensure(row['role']==tiers[0]['milestone']['role'] and stage==row['stage']
                       and needs!=previous and all(needs.get(k,0)>=v for k,v in previous.items()),
                       f'Broken milestone ladder {path}')
                previous = needs

        self.efficiencies = table(data['efficiencies'],'EF','requires action unit percent when unless')
        signatures = set()
        for key, rule in self.efficiencies.items():
            req = rule['requires']
            ensure(type(req) is list and 1 <= len(req) <= 2 and
                   all(type(i) is str and i in self.traits for i in req) and
                   len(set(req))==len(req), f'Invalid efficiency inputs {key}')
            self.compatible(req)
            required = [self.traits[i] for i in req]
            levels = [t['milestone'] for t in required if t['milestone']]
            ensure(len({x['role'] for x in levels})<=1 and len(set(x['path'] for x in levels))==len(levels)
                   and not any(t['source']=='burden' for t in required), f'Unreachable synergy {key}')
            jobs = {t['id'] for t in required if t['source']=='background'}
            ensure(not jobs or any(jobs<=set(j['grants']) for j in self.jobs.values()), f'Unreachable job {key}')
            needs = terms(rule['when'],CONTEXT)
            avoid = terms(rule['unless'],CONTEXT)
            signature = (tuple(sorted(req)),rule['action'],rule['unit'],tuple(sorted(needs)),tuple(sorted(avoid)))
            ensure(rule['unit'] in UNITS and rule['action'] in ACTIONS and needs and
                   not needs & avoid and number(rule['percent'],1,20 if len(req)==1 else 10)
                   and signature not in signatures, f'Invalid efficiency {key}')
            signatures.add(signature)
        self.incidents = {}
        for link in data['incidents']:
            exact(link,'id context action')
            ensure(re.fullmatch(r'PE[0-9]{3}',link['id']) and link['id'] not in self.incidents
                   and terms(link['context'],CONTEXT) and link['action'] in ACTIONS, 'Bad incident link')
            self.incidents[link['id']] = link
        ensure(self.incidents, 'Missing incident links')

    def compatible(self, ids):
        groups = [self.traits[k]['group'] for k in ids if self.traits[k]['group']]
        ensure(len(groups) == len(set(groups)), 'Conflicting trait family')

    def build(self, actor, role, background=None, chosen=(), mode='free'):
        ensure(token(actor) and role in ('pc','npc') and mode in ('free','balanced'), 'Invalid build')
        ensure(background is None or background in self.jobs, 'Unknown background')
        ensure(type(chosen) in (list, tuple) and len(chosen) <= 8 and
               all(type(i) is str and i in self.traits and self.traits[i]['source']
                   in ('burden','aptitude') for i in chosen)
               and len(chosen) == len(set(chosen)), 'Invalid selected trait')
        ids = list(self.jobs[background]['grants']) if background else []
        ids.extend(chosen)
        self.compatible(ids)
        costs = [self.traits[k]['cost'] for k in ids]
        debit = sum(max(0, x) for x in costs)
        credit = min(MAX_REFUND, -sum(min(0, x) for x in costs))
        ensure(mode == 'free' or debit <= 2 + credit, 'Trait allowance exceeded')
        return dict(actor=actor, role=role, background=background, chosen=sorted(chosen),
                    mode=mode, pin=self.pin)

    def suggest(self, actor, seed, background=None, locked=(), count=2):
        """Draft new NPCs only. Never reroll a locked choice or repopulate a legacy NPC."""
        ensure(token(seed) and number(count,0,8), 'Bad draft seed or count')
        self.build(actor, 'npc', background, locked)
        ensure(len(locked) <= count, 'Locked traits exceed requested count')
        chosen = list(locked)
        pool = [key for key,row in self.traits.items()
                if row['source'] in ('aptitude','burden') and key not in chosen]
        for key in sorted(pool, key=lambda k:digest([actor, seed, k])):
            if len(chosen) == count:
                break
            try:
                self.build(actor, 'npc', background, chosen+[key])
            except ValueError:
                continue
            chosen.append(key)
        ensure(len(chosen) == count, 'No compatible draft for these locks')
        return self.build(actor, 'npc', background, chosen)


    def milestones(self, role, counts):
        """Each path contributes its highest proven stage once, plus one next goal."""
        ensure(role in ('pc','npc') and all(k in MEASURES[role] and number(v,0,10**9)
                                            for k,v in counts.items()), 'Unknown milestone measure')
        earned, upcoming = [], []
        for path in sorted(self.paths):
            tiers = self.paths[path]
            if tiers[0]['milestone']['role'] != role:
                continue
            best = None
            for card in tiers:
                needs = card['milestone']['needs']
                missing = {k:v-counts.get(k,0) for k,v in needs.items() if counts.get(k,0)<v}
                if missing:
                    upcoming.append(dict(id=card['id'], label=card['label'], remaining=missing))
                    break
                best = card
            if best:
                earned.append(dict(id=best['id'], label=best['label'], path=path,
                                   stage=best['milestone']['stage']))
        return dict(earned=earned, next=upcoming, pin=self.pin)

    def progress(self, records, who=None):
        return self.milestones('npc' if who is not None else 'pc', self.evidence(records,who))

    def evidence(self, records, who=None):
        """Read only from already validated records. Unknown facts earn nothing."""
        if who is None:
            p = records.get('progression') or {}
            xp = {(v['action'],v['key']): v for v in p.get('xp_history', []) if v['xp']>0}
            counts, seen, actions = {}, set(), set()
            for check in p.get('checks', []):
                name = check.get('domain')
                if check.get('success') is not True or name not in MEASURES['pc']:
                    continue
                goal = check['objective']
                action = check['action']
                witness = xp.get((action,'check:'+goal))
                if not witness or witness.get('source') != name.title()+' victory':
                    continue
                normalized = ' '.join(goal.casefold().split())
                if normalized in seen or action in actions:
                    continue
                seen.add(normalized)
                actions.add(action)
                counts[name] = counts.get(name,0)+1
            world = records.get('world_sim',{})
            settled = {(e.get('id'),e.get('action')) for e in world.get('events',[])
                       if e.get('kind')=='incident' and e.get('result')=='result'}
            interventions = {row['helped'] for key,row in world.get('incidents',{}).items()
                             if row.get('helped') and (key,row['helped']) in settled}
            if interventions:
                counts['interventions'] = len(interventions)
            return counts
        ensure(any(n['id']==who for n in records['npcs']['records']), 'Unknown actor')
        state = records.get('world_sim') or {}
        career = state.get('journeys',{}).get(who)
        if not career:
            return {}
        # Track indices come from journeys.PROJECTS. Do not infer a career from prose.
        counts = {}
        track = career['origin']['track']
        ensure(number(track,0,len(TRACKS)-1), 'Unknown career track')
        ensure(career['completed_projects']==career['practice']//3, 'Unproven projects')
        counts[TRACKS[track]] = career['completed_projects']
        jobs = set()
        for key in career['jobs']:
            task = state.get('threads',{}).get(key,{})
            ensure(task.get('kind')=='job' and task.get('worker')==who
                   and task.get('status')=='completed', 'Unproven commission')
            jobs.add(key)
        counts['contracts'] = len(jobs)
        return counts


    def replay(self, build, events):
        """Recompute from a pinned selection and trusted, committed evidence only."""
        exact(build, 'actor role background chosen mode pin')
        ensure(build['pin'] == self.pin, 'Restore the original bank before replay')
        ensure(build == self.build(**{k:v for k,v in build.items() if k!='pin'}), 'Invalid build stamp')
        active = set(build['chosen'])
        if build['background']:
            active.update(self.jobs[build['background']]['grants'])
        ensure(type(events) is list, 'Evidence must be an array')
        receipts, progress, retired, changes = {}, {}, set(), []
        last = (0, 0)
        credited = set()
        for event in events:
            exact(event, 'id actor day turn event objective')
            key = event['id']
            ensure(token(key) and token(event['objective']) and event['actor'] == build['actor'] and event['event'] in EVENTS
                   and all(number(event[k],1,10**9) for k in ('day','turn')), 'Invalid evidence')
            if key in receipts:
                ensure(receipts[key] == event, 'Reused evidence ID')
                continue
            day, turn = event['day'], event['turn']
            ensure(day >= last[0] and turn >= last[1] and
                   (turn != last[1] or day == last[0]), 'Events out of order')
            receipts[key] = event
            last = day, turn
            proof = event['event'], event['objective']
            if proof in credited:
                continue
            credited.add(proof)
            # Never replace an existing trait silently. Retirement is one-way for this bank.
            for k, t in sorted(self.traits.items()):
                if k in retired:
                    continue
                rule = t['retire'] if k in active else t['learn']
                if not rule or rule['event'] != event['event']:
                    continue
                days = progress.setdefault(k, set())
                if day in days:
                    continue
                days.add(day)
                if len(days) < rule['days']:
                    continue
                if k in active:
                    active.remove(k)
                    retired.add(k)
                    op = 'retired'
                else:
                    if t['group'] and any(self.traits[i]['group']==t['group'] for i in active):
                        continue
                    active.add(k)
                    op = 'learned'
                progress.pop(k)
                changes.append(dict(op=op, trait=k, receipt=key, day=day, turn=turn))
        return dict(active=sorted(active), changes=changes, pin=self.pin, actor=build['actor'],
                    role=build['role'], receipts=len(receipts))

    def preview(self, build, events, context, eligible, *, measures=None):
        """Only rank supplied legal opportunities. Never make actions legal or apply them."""
        ledger = self.replay(build, events)
        if measures is not None:
            stage = self.milestones(build['role'], measures)
            ledger['active'] = sorted(ledger['active'] + [r['id'] for r in stage['earned']])
        tags = terms(context, CONTEXT)
        ensure(type(eligible) is list and all(a in ACTIONS for a in eligible)
               and len(set(eligible)) == len(eligible), 'Invalid option list')
        weights = {a:0 for a in eligible}
        reasons = {}
        for k in ledger['active']:
            for e in self.traits[k]['effects']:
                a = e['action']
                if a in weights and terms(e['when']) <= tags and not terms(e['unless']) & tags:
                    weights[a] += e['step']
                    reasons.setdefault((a,e['step']), []).append(e['cue'])
        weights = {a:max(-MAX_EFFECT,min(MAX_EFFECT,v)) for a,v in weights.items()}
        ranked = sorted(eligible, key=lambda a:-weights[a])
        hints = []
        if build['role']=='npc':
            for a in ranked:
                if weights[a]:
                    sign = 1 if weights[a]>0 else -1
                    hints.append(dict(option=a, band='favored' if sign>0 else 'reluctant',
                                      cue=reasons[a,sign][0]))
        return dict(audit=dict(ledger, adjustments=weights, ranked=ranked),
                    hostOnly=dict(cues=hints[:2], flags=[]), previewOnly=True)

    def quote(self, build, events, context, action, unit, base, floor=1, *, measures=None):
        """Base is the undiscounted quote from one owning system. Never spend here."""
        ensure(action in ACTIONS and unit in UNITS and number(base,1,10**6)
               and number(floor,1,base), 'Invalid original quote or protected floor')
        eligible = self.preview(build,events,context,[action],measures=measures)
        active = set(eligible['audit']['active'])
        current = active.copy()
        # A promotion retains prior methods without stacking multiple stages.
        # Keep the lower cards out of the actor's active list and prose.
        for k in tuple(active):
            m = self.traits[k]['milestone']
            if m:
                active.update(c['id'] for c in self.traits.values()
                              if c['milestone'] and c['milestone']['role']==m['role']
                              and c['milestone']['path']==m['path']
                              and c['milestone']['stage']<m['stage'])
        tags = terms(context, CONTEXT)
        winners = {}
        for key,rule in sorted(self.efficiencies.items()):
            if (rule['action'] != action or rule['unit'] != unit
                    or not terms(rule['when']) <= tags or terms(rule['unless']) & tags
                    or not set(rule['requires']) <= active):
                continue
            lane = 'pair' if len(rule['requires'])==2 else 'single'
            if (lane not in winners or rule['percent'] > winners[lane]['percent']
                    or (rule['percent'] == winners[lane]['percent']
                        and set(rule['requires']) <= current
                        and not set(winners[lane]['requires']) <= current)):
                winners[lane] = rule
        # One best method and one explicitly authored synergy. No chaining quotes.
        rate = min(25,sum(r['percent'] for r in winners.values()))
        saved = min(base-floor,base*rate//100)
        return dict(previewOnly=True, unit=unit, original=base, floor=floor, saved=saved,
                    proposed=base-saved, rate=rate, sources=[dict(id=r['id'],traits=r['requires'])
                                                           for r in winners.values()],
                    band='unchanged' if not saved else 'reduced', pin=self.pin)

    def incident_quotes(self, records):
        from public_events import view
        # Public view has already enforced local presence, kit ownership, clock and blockers.
        measures = self.evidence(records)
        results = []
        for offer in view(records):
            handle = offer.get('handle')
            if not handle:
                continue
            template = records['world_sim']['incidents'][handle]['template']['id']
            link = self.incidents.get(template)
            if link:
                quote = self.quote(self.build('pilot','pc'), [], link['context'], link['action'],
                                   'minutes', offer.get('baseMinutes',offer['minutes']), measures=measures)
                results.append(dict(option=offer['response'], **quote))
        return results

    def spotlight(self, records, who, belief):
        """One private scene hook. No destination, route, attack or disclosure is created."""
        from encounters import cast
        if who not in cast(records) or not belief:
            return None
        stance = belief['stance']
        tags = {'afraid':'danger|afraid', 'wary':'danger|uncertain',
                'verify identity':'uncertain'}.get(stance)
        if not tags:
            return None
        measures = self.evidence(records,who)
        if not measures:
            return None
        projected = self.preview(self.build('participant','npc'), [], tags,
                                 ['verify','withdraw','protect'], measures=measures)
        return next(iter(projected['hostOnly']['cues']),None)


    def reunion(self, build, events, impression, motive, route, scene, available):
        """Existing impression projection supplies recognition. The lab cannot send a pursuit."""
        ensure(build['role']=='npc' and type(motive) is bool and type(route) is bool, 'Invalid host context')
        stance = (impression or {}).get('stance')
        basis = ((impression or {}).get('evidence') or {}).get('basis')
        firm = basis in ('corroborated','witnessed') and stance == 'afraid'
        tags = sorted(terms(scene, CONTEXT - {'afraid', 'uncertain', 'danger'}))
        ensure(type(available) is list and all(a in ACTIONS for a in available)
               and len(set(available)) == len(available), 'Invalid legal actions')
        if stance in ('afraid','wary','verify identity'):
            tags.append('danger')
            tags.append('afraid' if firm else 'uncertain')
        options = [a for a in available if a != 'pursue' or (firm and motive and route)]
        return self.preview(build, events, '|'.join(tags), options)


def read():
    return Bank(json.loads(BANK.read_text(encoding='utf8'), object_pairs_hook=unique))


def demo(bank):
    from impressions import demo as history
    actors = [bank.build('porter','npc',key) for key in ('BG0001','BG0002','BG0003')]
    scenes = []
    for step in history()['steps']:
        if step['turn'] in (3997,4001,4002,4003):
            scenes.append(dict(turn=step['turn'], stance=step['impression']['stance'],
                outlooks=[dict(training=bank.jobs[b['background']]['label'],
                              **bank.reunion(b, [], step['impression'], True, True, 'crowd',
                                             ['withdraw','verify','protect','pursue'])['hostOnly'])
                          for b in actors]))
    return dict(previewOnly=True, assumption='Crowded lift, established motive and open route in this exercise only.',
                scenes=scenes)


def main(argv=None):
    parser=argparse.ArgumentParser(description='Read-only trait development lab')
    parser.add_argument('mode', choices=['check','demo','preview','draft','quote'], nargs='?', default='demo')
    mode=parser.parse_args(argv).mode
    bank=read()
    if mode=='check':
        data=dict(pin=bank.pin, traits=len(bank.traits), backgrounds=len(bank.jobs))
    elif mode=='demo':
        data=demo(bank)
    elif mode=='quote':
        import sys
        draft=json.load(sys.stdin,object_pairs_hook=unique)
        exact(draft,'build events context action unit base floor measures')
        args=draft.pop('build')
        exact(args,'actor role background chosen mode')
        data=bank.quote(bank.build(**args), **draft)
    elif mode=='draft':
        import sys
        spec=json.load(sys.stdin,object_pairs_hook=unique)
        exact(spec, 'actor seed background locked count')
        data=dict(previewOnly=True, build=bank.suggest(**spec))
    else:
        import sys
        draft=json.load(sys.stdin,object_pairs_hook=unique)
        measures=draft.pop('measures',None)
        exact(draft, 'build events context eligible')
        exact(draft['build'], 'actor role background chosen mode')
        data=bank.preview(bank.build(**draft['build']),draft['events'],draft['context'],draft['eligible'],measures=measures)
    print(json.dumps(data,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())

