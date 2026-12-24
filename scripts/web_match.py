"""Bridge host web searches to the same deterministic scorer as match.py."""
import argparse
import json
import sys
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from pipeline import run
from outreach import enrich
from language import normalize_role, normalize_tags
from report_language import localize, use_english
from signals import normalize_stage

ROLES = ('领投','联合领投','跟投','参投','追投','独投','战略投资')


def role_priority(role):
    if role in ('领投','联合领投'):
        return 2
    return 0 if role=='参投' else 1


def round_key(value):
    """Compare bilingual names without collapsing different tranches."""
    token = unicodedata.normalize("NFKC", value or "").upper().strip()
    token = re.sub(r"[‐‑–—]", "-", token).removesuffix("融资")
    token = token.replace("天使","ANGEL").replace("种子前","PRESEED").replace("种子","SEED")
    token = token.replace("战略融资","STRATEGIC").replace("战略","STRATEGIC")
    return re.sub(r"SERIES|ROUND|轮|[ _—-]", "", token)


def plan(project):
    # Only explicit public search terms may leave the host.
    terms = project.get('terms', [])
    if not isinstance(terms,list) or not terms or not all(isinstance(t, str) and t.strip() for t in terms):
        raise ValueError('Supply public, redacted search terms in terms')
    market = (project.get('market') or '').strip()
    en = use_english(project.get('search_language'), ' '.join(terms))
    stage = project.get('stage') or ''
    normalized = normalize_stage(stage)
    if en:
        stage = {'种子前':'pre-seed','种子':'seed','天使':'angel','战略':'strategic'}.get(normalized,stage)
        if normalized in list('ABCDEFGH'):
            stage = 'Series ' + normalized
        elif normalized.startswith('PRE'):
            stage = 'Pre-' + normalized[3:]
        funding,portfolio,focus,local = 'funding investors','venture capital portfolio','thesis','VC investments'
    else:
        stage = {'种子前':'种子前轮','种子':'种子轮','天使':'天使轮','战略':'战略轮'}.get(normalized,stage)
        if normalized in list('ABCDEFGH'):
            stage = normalized+'轮'
        elif normalized.startswith('PRE'):
            stage = 'Pre-'+normalized[3:]+'轮'
        funding,portfolio,focus,local = '融资 投资方','投资机构 投资组合','投资方向','创投 基金 投资案例'
    queries = [f'{market} {t} {funding} {stage}' for t in terms]
    queries += [f'{market} {terms[0]} {portfolio} {stage or focus}',
                f"{market or project.get('city','')} {terms[0]} {local}"]
    previous = 'previous round first investors' if en else '上一轮融资 早期投资人'
    later = {'种子前':('seed','种子轮'), '种子':('angel','天使轮'), '天使':('Pre-A','Pre-A轮')}
    for current, following in zip('ABCDEFG','BCDEFGH'):
        later[current] = ('Series '+following,following+'轮')
    for current in 'ABCDEFGH':
        later['PRE'+current] = ('Series '+current,current+'轮')
    next_stage = later.get(normalized, ('',''))[0 if en else 1]
    for t in terms[:3]:
        angle = 'competitors alternatives venture backed' if en else '同类产品 竞品 获投'
        queries.append(f'{market} {t} {angle}')
    for key, angle in [('public_peers','funding round led by' if en else '融资 历轮 领投 跟投'),
                       ('public_firms','portfolio investments' if en else '官网 已投案例')]:
        names = project.get(key, [])
        if not isinstance(names,list) or not all(isinstance(n,str) and n.strip() for n in names):
            raise ValueError(key+' requires public names')
        for name in names[:30]:
            topic = terms[0] if key=='public_firms' else ''
            queries.append(' '.join(filter(None,(market,name.strip(),topic,angle))))
    queries.append(f'{market} {terms[0]} {next_stage} {previous}')
    return list(dict.fromkeys(q.strip() for q in queries))


def usable(url):
    p = urlsplit(url or '')
    return (p.scheme in ('https','http') and p.hostname and '.' in p.hostname
            and not p.hostname.endswith(('.invalid','.example','.test'))
            and p.hostname not in ('example.com','example.org','example.net')
            and not p.username and not p.password)


def score(project, articles):
    cutoff = date.fromisoformat(project.get('as_of') or date.today().isoformat())
    target = dict(project, company_id=project.get('company_id') or '__target__',
                  date=str(cutoff + timedelta(days=1)))
    firms, events, sources, ignored = {}, {}, {}, []
    aliases = project.get('aliases',{})
    for alias, entry in aliases.items():
        if not usable(entry.get('source')) or not entry.get('brand') or entry['brand'] in aliases:
            raise ValueError('Brand aliases require unique names and evidence: '+alias)

    def canonical(name):
        return aliases.get(name,{}).get('brand',name)

    checks = {canonical(k):v for k,v in project.get('checks', {}).items()}
    if len(checks) != len(project.get('checks', {})):
        raise ValueError('Consolidate checks for the same investor')

    def firm(name, article):
        if not name.strip() or name != name.strip():
            raise ValueError('Trim investor names and reject empty names')
        if name not in firms:
            check = checks.get(name, {})
            firms[name] = dict(id=name, name=name, source=article['source'],
                               verified_on=str(cutoff), decision=check.get('decision','clear'))
            for key in ('ticket_range','currency','conflict','hard_mismatch'):
                if key in check:
                    firms[name][key] = check[key]
        return firms[name]

    extra = []
    for line, a in enumerate(articles, 1):
        def skip(reason):
            ignored.append(dict(record=line,reason=reason))
        if a.get('verified') is not True or not usable(a.get('source')):
            skip('缺少正文核验或有效原文')
            continue
        if not a.get('published') or date.fromisoformat(a['published']) > cutoff:
            skip('缺少披露日或晚于截止日')
            continue
        if a.get('kind') in ('round_link','person','bp'):
            extra.append((line,a))
            continue
        if 'mandate' in a:
            f = firm(canonical(a['mandate']), a)
            f.update(sectors=normalize_tags(a['sectors']),source=a['source'])
            continue
        company = a['company']
        day = a.get('date') or a['published']
        age = (cutoff - date.fromisoformat(day)).days
        if not company.strip() or company == target['company_id']:
            skip('空主体或本企业')
            continue
        if not 0 <= age < 730:
            skip('窗口外交易')
            continue
        if date.fromisoformat(day) > date.fromisoformat(a['published']):
            raise ValueError(f'Record {line}: transaction after its disclosure')
        event = a['event'].strip()
        if not event or not a.get('description'):
            raise ValueError(f'Record {line}: missing event ID or description')
        pairs = []
        for role, names in a['investors'].items():
            if not isinstance(names,list):
                raise ValueError('Each role must map to a list of investor names')
            role = normalize_role(role)
            if role not in ROLES:
                skip('未计入直接投资：'+role+' '+ '、'.join(names))
                continue
            pairs.extend((name,role) for name in names)
        if not pairs:
            skip('没有核实的直接投资方')
            continue
        if event not in events:
            for key, old in events.items():
                if (old['company_id'] == company and round_key(old.get('stage')) == round_key(a.get('stage'))
                        and not a.get('separate_round')):
                    raise ValueError(f'{key} and {event} appear to be the same round. Merge their event IDs or confirm separate_round')
            row = {k:a[k] for k in ('description','stage','tags','dims','city') if k in a}
            row.update(company_id=company,name=company,event=event,investors=[],proofs={},
                       published=a['published'],source=a['source'])
            events[event] = row
            sources[event] = dict(articles=[],dates=set())
        r, s = events[event], sources[event]
        if company != r['company_id'] or round_key(a.get('stage')) != round_key(r.get('stage')):
            raise ValueError('Inconsistent company or funding round for event '+event)
        if a.get('date'):
            if a.get('date_source'):
                s['date_source'] = a['date_source']
            s['dates'].add(day)
            if len(s['dates']) > 1:
                raise ValueError('Conflicting transaction dates for '+event)
        if a['published'] < r['published']:
            r.update(published=a['published'],source=a['source'])
        r['date'] = next(iter(s['dates']),r['published'])
        if r['date'] > r['published']:
            raise ValueError('Transaction date after the earliest publication for '+event)
        if a.get('direct_competitor'):
            r['direct_competitor'] = True
        if a['source'] not in s['articles']:
            s['articles'].append(a['source'])
        for original,role in pairs:
            name = canonical(original)
            firm(name,a)
            proof = r['proofs'].get(name)
            if not proof:
                r['investors'].append(name)
            elif (role in ('跟投','追投') and proof['role'] in ('领投','联合领投')) or (
                    proof['role'] in ('跟投','追投') and role in ('领投','联合领投')):
                raise ValueError('Conflicting lead and follow roles: '+event+' '+name)
            elif role_priority(role)==role_priority(proof['role'])==2 and proof['role']!=role:
                raise ValueError('Conflicting lead and co-lead roles: '+event+' '+name)
            # Attach only sources that explicitly name this investor in this round.
            refs = proof['references'] if proof else []
            ref = dict(url=a['source'],published=a['published'],role=role,
                       source_type=a.get('source_type','unspecified'))
            if a.get('original_source'):
                if not usable(a['original_source']):
                    raise ValueError('Invalid original source for '+event)
                ref['original_source'] = a['original_source']
            if ref not in refs:
                refs.append(ref)
            # Store the earliest participation separately from later role evidence.
            first = min(a['published'], proof['first_published']) if proof else a['published']
            if (not proof or role_priority(role)>role_priority(proof['role']) or
                    (role_priority(role)==role_priority(proof['role']) and
                     (a['published'],a['source']) < (proof['published'],proof['source']))):
                r['proofs'][name] = dict(source=a['source'],published=a['published'],
                                         role=role,reported_as=original)
            r['proofs'][name].update(first_published=first, references=refs)

    data = dict(project=target,history=list(events.values()),institutions=list(firms.values()),
                blocked=[canonical(n) for n in project.get('blocked',[])])
    out = run(data)
    out['events'] = [dict(event=k,company=r['name'],stage=r.get('stage',''),date=r['date'],
                          date_basis='交易日' if sources[k]['dates'] else '披露日代替',
                          date_source=sources[k].get('date_source',r['source']),
                          sources=sources[k]['articles'],investors=r['proofs'])
                     for k,r in events.items()]
    out['ignored'] = ignored
    out['aliases'] = aliases
    for item in out['review']:
        reason = checks.get(item['id'],{}).get('reason')
        if reason:
            item['check'] = reason
    out['unmatched_checks'] = sorted((set(checks)|set(data['blocked'])) - firms.keys())
    leads = {x['id'] for x in out['leads']}
    for item in out['ranked']:
        comparable = next((c for c in item['evidence'] if c['sectors'] and
                           (c['overlap'].get('产品') or c['overlap'].get('场景'))), None)
        if comparable:
            item['match_proof'] = {k:comparable[k] for k in ('company','date','source','overlap','role','stage')}
        elif item['id'] not in leads:
            out['leads'].append(item)
            leads.add(item['id'])
    selected = [x for x in out['ranked'] if x['id'] not in leads]
    selected.sort(key=lambda x:(-x['score'],x['name']))
    if not isinstance(project.get('limit',5),int) or project.get('limit',5)<1:
        raise ValueError('limit must be a positive integer')
    rank = 0
    for i,item in enumerate(selected):
        if not i or item['score'] != selected[i-1]['score']:
            rank = i+1
        item['rank'] = rank
    out['shortlist'] = [dict(rank=x['rank'],name=x['name'],score=x['score'],basis=x['basis'],
                              evidence_quality=x['evidence_quality'],match_proof=x['match_proof'])
                        for x in selected[:project.get('limit',5)]]
    out['coverage_check'] = dict(eligible_firms=len(selected), verified_events=len(events),
                                 needs_more_research=len(selected)<min(5,project.get('limit',5)),
                                 sources=len({a for e in sources.values() for a in e['articles']}))
    out['tied_at_limit'] = []
    if out['shortlist']:
        last = out['shortlist'][-1]['rank']
        out['tied_at_limit'] = [x['name'] for x in selected[len(out['shortlist']):] if x['rank']==last]
    conflicts = {r['name'] for r in events.values() if r.get('direct_competitor')}
    out['coverage_check']['distinct_comparables'] = len({x['match_proof']['company'] for x in selected})
    out['coverage_check']['shortlist_comparables'] = len({x['match_proof']['company'] for x in out['shortlist']})
    if len(out['shortlist'])>1 and out['coverage_check']['shortlist_comparables']==1:
        out['coverage_check']['needs_more_research']=True
    stage=out['profile']['stage']
    if stage and stage not in ('多阶段','债权或混合'):
        matched=sum(x['match_proof']['stage']==stage for x in out['shortlist'])
        out['coverage_check']['same_stage_proofs']=matched
        if not matched:
            out['coverage_check']['needs_more_research']=True
    enrich(out, project, extra, canonical, cutoff, usable, conflicts)
    return localize(out, project)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Rank investors using host-verified public web evidence')
    p.add_argument('project',type=Path)
    p.add_argument('articles',nargs='?',type=Path)
    args = p.parse_args()
    try:
        project = json.loads(args.project.read_text(encoding='utf-8'))
        if args.articles:
            articles = [json.loads(line) for line in args.articles.read_text(encoding='utf-8').splitlines() if line.strip()]
            output = score(project, articles)
        else:
            output = dict(queries=plan(project))
        print(json.dumps(output,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Check your public inputs: '+str(exc))
