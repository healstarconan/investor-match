"""Bilingual regression tests. All company names, evidence and domains are synthetic."""
from pathlib import Path
import sys
import unittest
import json
sys.path.insert(0, str(Path(__file__).resolve().parent/'scripts'))
from web_match import plan, score
from signals import normalize_stage, annotate

EN = dict(description='Simulation and testing software for industrial robot manufacturers',
          tags=['Robotics','Industrial','Software & IT'],stage='Angel',city='Hangzhou',
          dims=dict(product=['simulation','testing tools'],value_chain=['software'],
                    application=['robot simulation','industrial automation'],
                    customer=['industrial robot manufacturers']))
ZH = dict(description='工业机器人厂商的仿真测试软件',tags=['机器人','工业','软件与信息'],
          stage='天使轮',city='杭州',
          dims={'产品':['仿真','测试工具'],'产业链':['软件'],'场景':['机器人仿真','工业自动化'],
                '客户':['工业机器人厂商']})
DATE='2026-01-10'


def article(profile,roles):
    return dict(profile,company='Example Robotics',event='A',verified=True,
                investors=roles,source='https://sample.example.org/round',published=DATE)


class LanguageTests(unittest.TestCase):
    def test_same_evidence(self):
        a=article(EN,{'lead':['A'],'co-lead':['B'],'participated':['C'],'FA':['D'],'LP':['E']})
        b=article(ZH,{'领投':['A'],'联合领投':['B'],'参投':['C'],'FA':['D'],'LP':['E']})
        results=[score(dict(p,as_of=DATE),[d]) for p in [EN,ZH] for d in [a,b]]
        short=[[(x['name'],x['score']) for x in o['shortlist']] for o in results]
        self.assertTrue(all(s==short[0] for s in short))
        self.assertEqual([n for n,_ in short[0]],['A','B','C'])
        self.assertTrue(all(len(o['ranked'][0]['evidence'][0]['overlap'])==4 for o in results))
        self.assertEqual(results[-1]['shortlist'][0]['basis'],'同类交易')
        self.assertNotRegex(json.dumps(results[0],ensure_ascii=False),r'[\u3400-\u9fff]')

    def test_cross_market(self):
        p=dict(ZH,terms=['robot simulation'],market='United States',language='zh-CN',search_language='en')
        self.assertTrue(all('United States' in s and '杭州' not in s for s in plan(p)))
        self.assertIn('angel',plan(p)[0].lower())
        self.assertIn('天使轮',plan(dict(EN,terms=['机器人'],search_language='zh-CN',market='中国'))[0])
        mixed=score(dict(p,as_of=DATE),[article(EN,{'lead':['A']})])
        self.assertEqual(mixed['ranked'][0]['evidence'][0]['role'],'领投')

    def test_names_and_duplicates(self):
        a=article(EN,{'participated':['客户']})
        b=article(ZH,{'领投':['客户']})
        o=score(dict(EN,as_of=DATE),[a,b])
        self.assertEqual(len(o['events']),1)
        self.assertEqual(o['shortlist'][0]['name'],'客户')
        self.assertIn('客户',o['events'][0]['investors'])
        self.assertEqual(o['ranked'][0]['activity'],1)
        with self.assertRaises(ValueError):
            score(dict(EN,as_of=DATE),[dict(a,stage='Series A'),dict(b,stage='A+轮')])

    def test_inference(self):
        for en,zh in [('Pre-seed','种子前轮'),('Seed','种子轮'),('Angel','天使轮'),
                      ('Series A+','A+轮'),('Pre-A','Pre-A轮'),('Series B','B轮')]:
            self.assertTrue(normalize_stage(en))
            self.assertEqual(normalize_stage(en),normalize_stage(zh))
        auto=annotate({'description': EN['description']})
        self.assertIn('机器人',auto['tags'])
        self.assertIn('仿真',auto['dims']['产品'])
        self.assertFalse(auto['dims']['客户'])

    def test_strategy_only(self):
        website=dict(verified=True,mandate='Strategy Only',sectors=['Robotics'],
                     published=DATE,source='https://sample.example.org/team')
        o=score(dict(ZH,as_of=DATE),[website])
        self.assertEqual(len(o['leads']),1)
        self.assertFalse(o['shortlist'])

if __name__ == '__main__':
    unittest.main()
