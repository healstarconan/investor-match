"""Build a sourced follow-up from public records after scoring."""
import re
from datetime import date
from urllib.parse import urlsplit

from report_language import use_english
from signals import annotate, compare, normalize_stage


def phase(stage):
    tag = normalize_stage(stage)
    if tag in ('种子前','种子','天使'):
        return ('种子前','种子','天使').index(tag)
    if re.fullmatch(r'(?:PRE)?[A-H]', tag):
        return 3 + 2 * (ord(tag[-1]) - ord('A')) + int(len(tag)==1)


def round_history(events, links):
    """An ordered pair is not proof that no round occurred in between."""
    groups = {}
    for row in events:
        groups.setdefault(row['company'], []).append(row)
    history = []
    for company, rows in groups.items():
        rows.sort(key=lambda x: x['date'])
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            if (a['date'] == b['date'] or (i and rows[i-1]['date'] == a['date'])
                    or (i+2 < len(rows) and rows[i+2]['date'] == b['date'])):
                continue
            early, late = phase(a['stage']), phase(b['stage'])
            if early is None or late is None or early > late:
                continue
            refs = [l for l in links if l.get('earlier') == a['event'] and l.get('later') == b['event']
                    and l['published'] >= b['date']]
            confirmed = any(l.get('consecutive') is True for l in refs)
            if any(l.get('consecutive') is False for l in refs):
                confirmed = False
            investors = [dict(name=name, role=p['role'], source=p['source'],
                              also_in_later=name in b['investors'])
                         for name, p in a['investors'].items()]
            history.append(dict(company=company, earlier=a['event'], later=b['event'],
                                status='previous' if confirmed else 'earlier_only',
                                sources=sorted({l['source'] for l in refs}), investors=investors))
    return history


def person(row, profile, firm, events):
    if not (row.get('current') is True and row.get('name') and row.get('title') and row.get('reason')):
        return
    connection = row.get('connection', 'focus')
    if connection in ('deal_team', 'commentary'):
        event = events.get(row.get('event'))
        if not event or firm not in event['investors'] or row['published'] < event['date']:
            return
        if connection == 'deal_team' and row.get('deal_role') not in ('led', 'participated'):
            return
    elif connection != 'focus':
        return
    sectors, overlap, _ = compare(profile, annotate(row))
    if not (sectors or overlap):
        return
    return dict(name=row['name'], title=row['title'], connection=connection,
                deal_role=row.get('deal_role') if connection == 'deal_team' else None,
                event=row.get('event') if connection != 'focus' else None,
                sectors=sectors, overlap=overlap, reason=row['reason'], source=row['source'],
                published=row['published'], position_source=row['position_source'],
                checked_on=row['checked_on'])


def channel(row, usable):
    if row.get('official') is not True or row.get('accepts_bp') is not True:
        return
    value, mode = row.get('value', ''), row.get('channel')
    label = row.get('label') or ''
    if not label.strip() or not isinstance(value, str):
        return
    if re.fullmatch(r'contact( us)?|general (enquiries|inquiries)|media|press|联系我们|商务合作|媒体联系|联系邮箱|简历投递',
                    label.strip(), re.IGNORECASE):
        return
    if mode == 'email':
        if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value):
            return
        if not usable('https://' + value.split('@')[1].lower()):
            return
    elif mode == 'form':
        if not usable(value) or urlsplit(value).scheme != 'https' or re.search(r'\s', value):
            return
    else:
        return
    return dict(channel=mode, value=value, label=row['label'], source=row['source'],
                checked_on=row['checked_on'])


def enrich(out, project, extra, canonical, cutoff, usable, conflicts):
    events = {e['event']:e for e in out['events']}
    comparables = [e for e in events.values() if e['company'] not in conflicts]
    history = round_history(comparables, [r for _,r in extra if r['kind']=='round_link'])
    out['round_history'] = history
    profile = annotate(project)
    eligible = {x['name'] for x in out['ranked']} - {x['name'] for x in out['leads']}
    people, channels, disputed, former = {}, {}, set(), set()
    for line, row in extra:
        if row['kind']=='round_link':
            continue
        firm = canonical(row.get('firm',''))
        if firm not in eligible:
            continue
        checked = row.get('checked_on')
        entry = None
        if checked and row['published'] <= checked and date.fromisoformat(checked) == cutoff:
            if row['kind']=='person' and usable(row.get('position_source')):
                if row.get('current') is False:
                    former.add((firm,row.get('name')))
                entry = person(row, profile, firm, events)
                if entry:
                    people.setdefault(firm, []).append(entry)
            elif row['kind']=='bp':
                key = str(row.get('value','')).strip().casefold()
                if row.get('official') is True and row.get('accepts_bp') is False:
                    disputed.add((firm,key))
                entry = channel(row, usable)
                if entry:
                    channels.setdefault(firm, {})[key] = entry
        if not entry:
            out['ignored'].append(dict(record=line,reason='Unconfirmed or unrelated contact'))

    for firm,key in disputed:
        channels.get(firm,{}).pop(key, None)

    en = use_english(project.get('search_language'), ' '.join(project.get('terms',[]))
                     or project.get('description',''))
    resolved = {r['later'] for r in history if r['status']=='previous'}
    suffix = 'previous round early investors' if en else '上一轮融资 早期投资方'
    queries = [f"{e['company']} {e['stage']} {suffix}" for e in comparables
               if e['event'] not in resolved and normalize_stage(e['stage']) not in ('','种子前','多阶段')]
    names = [r['name'] for r in out['shortlist']] + out['tied_at_limit']
    shortlist_size = len(names)
    names += sorted((people.keys() | channels.keys()) - set(names))
    out['outreach'] = []
    priority = {'deal_team':0, 'focus':1, 'commentary':2}
    for name in names:
        options = sorted(people.get(name, []), key=lambda p: (
            priority[p['connection']], -len(p['overlap']), -len(p['sectors']), p['name'], p['source']))
        unique = {}
        for p in options:
            if (name,p['name']) not in former:
                unique.setdefault(p['name'], p)
        routes = channels.get(name,{})
        out['outreach'].append(dict(firm=name, people=list(unique.values()), bp=list(routes.values())))
        if not unique:
            terms = project.get('terms') or ['']
            subject = terms[0] if isinstance(terms,list) and isinstance(terms[0],str) else ''
            queries.append(name + (' investment team partner portfolio ' if en else ' 投资经理 主导投资 ') + subject)
        if not routes:
            queries.append(name + (' official submit pitch deck' if en else ' 官网 商业计划书 BP投递'))
    finalists = out['outreach'][:shortlist_size]
    out['outreach_coverage'] = dict(
        firms=shortlist_size, with_people=sum(bool(x['people']) for x in finalists),
        with_deal_team=sum(any(p['connection']=='deal_team' for p in x['people']) for x in finalists),
        with_bp=sum(bool(x['bp']) for x in finalists))
    out['followup_queries'] = list(dict.fromkeys(q.strip() for q in queries))
