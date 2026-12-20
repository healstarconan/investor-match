"""Local tests: no search access or enterprise files required."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'scripts'))
from web_match import plan, score

p = dict(as_of='2026-05-01',terms=['机器人 仿真'],company_id='未公开甲',
         stage='天使轮',city='杭州',description='未公开甲的机器人仿真软件',round_total=1000)
a = dict(event='A1',company='示例项目',published='2026-05-01',description='机器人仿真软件',
         source='https://press.example.org/a',stage='天使轮',verified=True,
         investors={'领投':['示例乙'],'参投':['示例丙'],'FA':['示例丁'],'LP':['示例戊']})
assert all('未公开甲' not in q and '1000' not in q for q in plan(p))
assert score(p,[])['shortlist']==[]
tie = dict(a,investors={'参投':['示例乙','示例丙'],'FA':['示例丁'],'LP':['示例戊']})
out=score(p,[tie])
assert len(out['ranked'])==2 and all(x['rank']==1 for x in out['shortlist'])
assert all(x['score']==sum(x['points'].values()) for x in out['ranked'])
assert len(score(dict(p,limit=1),[tie])['tied_at_limit'])==1
assert score(dict(p,seeking_lead=True),[a])['shortlist'][0]['name']=='示例乙'
b=dict(a,source='https://news.example.org/b',published='2026-04-15',investors={'参投':['别名']})
alias=dict(p,aliases={'别名':dict(brand='示例丙',source='https://news.example.org/identity')})
o=score(alias,[a,b,a])
assert len(o['events'])==1 and len(o['events'][0]['sources'])==2
assert len(o['ranked'])==2 and all(x['activity']==1 for x in o['ranked'])
assert o['events'][0]['investors']['示例丙']['source']==b['source']
assert score(dict(alias,blocked=['别名']),[a])['blocked'][0]['name']=='示例丙'
for change in [dict(published='2026-05-02'),dict(date='2023-01-01'),dict(verified=False),
               dict(company='未公开甲'),dict(source='https://example.invalid/0'),dict(investors={'FA':['示例甲']})]:
    assert score(p,[dict(a,**change)])['ranked']==[],change
assert len(score(p,[dict(a,direct_competitor=True)])['review'])==2
for conflict in [dict(company='冲突'),dict(event='A2'),dict(investors={'跟投':['示例乙']})]:
    try:
        score(p,[a,dict(a,**conflict)])
    except ValueError:
        pass
    else:
        raise AssertionError(conflict)
policy=dict(verified=True,mandate='示例策略',sectors=['机器人'],source=a['source'],published=a['published'])
o=score(p,[policy])
assert not o['shortlist'] and o['leads'][0]['name']=='示例策略'
q=dict(p,checks={'示例乙':dict(ticket_range=[100,300],currency='CNY')},currency='CNY')
assert len(score(q,[a])['ranked'])==2
assert len(score(dict(q,ticket=400),[a])['review'])==1
print('web_match OK')
