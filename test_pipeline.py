import json
import sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'scripts'))
from pipeline import run
def fixture():
    return json.loads((base/'assets/verified.json').read_text())
d=fixture()
a=run(d)
assert [i['id'] for i in a['research_order']]==['F1','F2']
assert a['ranked'][0]['evidence'][0]['event']=='R1'
assert a['leads'][0]['id']=='F2'
assert [r["id"] for r in run(d,{"F1":{"decision":"block"}})["ranked"]]==["F2"]
assert run(d)==a
assert run(d,{'F1':{}})['review'][0]['id']=='F1'
d['project'].update(ticket=100,currency='CNY')
d['institutions'][0].update(ticket_range=[200,500],currency='CNY')
assert [r["id"] for r in run(d)["ranked"]]==["F2"]
for key,value in [('verified_on','2026-02-02'),('source',''),('conflict',True)]:
    d=fixture()
    d['institutions'][0][key]=value
    assert run(d)['review'][0]['id']=='F1'
for key,value in [('published','2026-02-01'),('company_id','X'),('source','http://')]:
    d=fixture()
    d['history'][0][key]=value
    assert [r["id"] for r in run(d)["ranked"]]==["F2"]
d=fixture()
d['project']['dims']={'场景':[],'产品':[]}
assert run(d)["ranked"][0]["basis"]=="行业相关"
d['history'].append(d['history'][0])
try:
    run(d)
except ValueError:
    pass
else:
    raise AssertionError('duplicate event accepted')
print('pipeline OK')
from signals import normalize_stage
assert [normalize_stage(x) for x in ["Pre-Seed","Seed Round","Series A","SAFE","Pre-IPO","A2轮"]]==["种子前","种子","A","","PREIPO","A"]
d=fixture()
d["project"]["seeking_lead"]=True
d["history"][0]["proofs"]={"F1":{"role":"联合领投","published":"2025-12-05"}}
assert run(d)["ranked"][0]["bonus_detail"]["领投经历"]==4
d["history"][0]["proofs"]["F1"]["role"]="追投"
assert run(d)["ranked"][0]["lead_count"]==0
d["history"][0]["proofs"]["F1"]["published"]="2026-02-01"
assert [i["id"] for i in run(d)["ranked"]]==["F2"]
d=fixture()
d['history'][0]['direct_competitor']=True
assert run(d)['review'][0]['id']=='F1'
d=fixture()
d['history']=[]
d["institutions"][0]["sectors"]=["机器人"]
assert run(d)["ranked"][0]["basis"]=="仅有公开偏好"
print("extra checks OK")
