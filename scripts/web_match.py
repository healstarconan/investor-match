"""Bridge host web searches to the same deterministic scorer as match.py."""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from pipeline import run

ROLES = ('领投','联合领投','跟投','参投','追投','独投','战略投资')


def role_priority(role):
    if role in ('领投','联合领投'):
        return 2
    return 0 if role=='参投' else 1


def plan(project):
    # Only explicit public search terms may leave the host.
    terms = project.get('terms', [])
    if not isinstance(terms,list) or not terms or not all(isinstance(t, str) and t.strip() for t in terms):
        raise ValueError('请提取脱敏后的公开检索词 terms')
    queries = [t + ' 融资 投资方 ' + project.get('stage','') for t in terms]
    queries += [terms[0] + ' 投资机构 投资组合 ' + (project.get('stage') or '投资方向'),
                project.get('city','') + ' ' + terms[0] + ' 创投 基金 投资案例']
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
            raise ValueError('品牌归并需要唯一名称与公开依据 '+alias)

    def canonical(name):
        return aliases.get(name,{}).get('brand',name)

    checks = {canonical(k):v for k,v in project.get('checks', {}).items()}
    if len(checks) != len(project.get('checks', {})):
        raise ValueError('请先合并同一品牌的复核结论')

    def firm(name, article):
        if not name.strip() or name != name.strip():
            raise ValueError('请先统一机构名称并去掉首尾空格')
        if name not in firms:
            check = checks.get(name, {})
            firms[name] = dict(id=name, name=name, source=article['source'],
                               verified_on=str(cutoff), decision=check.get('decision','clear'))
            for key in ('ticket_range','currency','conflict','hard_mismatch'):
                if key in check:
                    firms[name][key] = check[key]
        return firms[name]

    for line, a in enumerate(articles, 1):
        def skip(reason):
            ignored.append(dict(record=line,reason=reason))
        if a.get('verified') is not True or not usable(a.get('source')):
            skip('缺少正文核验或有效原文')
            continue
        if not a.get('published') or date.fromisoformat(a['published']) > cutoff:
            skip('缺少披露日或晚于截止日')
            continue
        if 'mandate' in a:
            f = firm(canonical(a['mandate']), a)
            f.update(sectors=a['sectors'],source=a['source'])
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
            raise ValueError(f'第 {line} 条交易日晚于披露日')
        event = a['event'].strip()
        if not event or not a.get('description'):
            raise ValueError(f'第 {line} 条缺少轮次编号或业务描述')
        pairs = []
        for role, names in a['investors'].items():
            if not isinstance(names,list):
                raise ValueError('每个投资角色需要一个名称数组')
            if role not in ROLES:
                skip('未计入直接投资：'+role+' '+ '、'.join(names))
                continue
            pairs.extend((name,role) for name in names)
        if not pairs:
            skip('没有核实的直接投资方')
            continue
        if event not in events:
            for key, old in events.items():
                if (old['company_id'] == company and old.get('stage') == a.get('stage')
                        and not a.get('separate_round')):
                    raise ValueError(f'{key} 与 {event} 企业及轮次相同，请复核并共用 event 或标明 separate_round')
            row = {k:a[k] for k in ('description','stage','tags','dims','city') if k in a}
            row.update(company_id=company,name=company,event=event,investors=[],proofs={},
                       published=a['published'],source=a['source'])
            events[event] = row
            sources[event] = dict(articles=[],dates=set())
        r, s = events[event], sources[event]
        if company != r['company_id'] or a.get('stage') != r.get('stage'):
            raise ValueError('同一 event 的企业或轮次不一致，请拆分或复核 '+event)
        if a.get('date'):
            if a.get('date_source'):
                s['date_source'] = a['date_source']
            s['dates'].add(day)
            if len(s['dates']) > 1:
                raise ValueError('交易日期冲突，请复核 '+event)
        if a['published'] < r['published']:
            r.update(published=a['published'],source=a['source'])
        r['date'] = next(iter(s['dates']),r['published'])
        if r['date'] > r['published']:
            raise ValueError('交易日与最早披露日期矛盾 '+event)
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
                raise ValueError('领投与跟投记录冲突，请核对 '+event+' '+name)
            elif role_priority(role)==role_priority(proof['role'])==2 and proof['role']!=role:
                raise ValueError('领投与联合领投口径不一致，请复核 '+event+' '+name)
            # Store the earliest participation separately from later role evidence.
            first = min(a['published'], proof['first_published']) if proof else a['published']
            if (not proof or role_priority(role)>role_priority(proof['role']) or
                    (role_priority(role)==role_priority(proof['role']) and
                     (a['published'],a['source']) < (proof['published'],proof['source']))):
                r['proofs'][name] = dict(source=a['source'],published=a['published'],
                                         role=role,reported_as=original)
            r['proofs'][name]['first_published'] = first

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
    selected = [x for x in out['ranked'] if x['id'] not in leads]
    selected.sort(key=lambda x:(-x['score'],x['name']))
    if not isinstance(project.get('limit',5),int) or project.get('limit',5)<1:
        raise ValueError('limit 必须是正整数')
    rank = 0
    for i,item in enumerate(selected):
        if not i or item['score'] != selected[i-1]['score']:
            rank = i+1
        item['rank'] = rank
    out['shortlist'] = [dict(rank=x['rank'],name=x['name'],score=x['score'],basis=x['basis'])
                        for x in selected[:project.get('limit',5)]]
    out['tied_at_limit'] = []
    if out['shortlist']:
        last = out['shortlist'][-1]['rank']
        out['tied_at_limit'] = [x['name'] for x in selected[len(out['shortlist']):] if x['rank']==last]
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='从宿主联网检索结果生成投资机构排序')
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
        sys.exit('请检查公开输入文件：'+str(exc))
