"""Offline checks for the Markdown export, using fictional records."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from shortlist import render
from web_match import score


PROJECT = dict(description='Industrial robot simulation software', stage='Angel',
               as_of='2026-06-01', tags=['Robotics'], language='en',
               dims=dict(product=['simulation'], application=['robot simulation']))
DEAL = dict(event='round-a', company='Sample Robotics', verified=True,
            description=PROJECT['description'], tags=PROJECT['tags'], dims=PROJECT['dims'],
            stage='Angel', date='2026-05-01', published='2026-05-03',
            investors={'lead':['Fund A']}, source='https://news.example.org/financing')


class ShortlistTests(unittest.TestCase):
    def test_disclosure_belongs_to_the_named_investor(self):
        second = dict(DEAL, investors={'participated':['Fund B']},
                      published='2026-05-06', source='https://news.example.org/b')
        result = score(PROJECT, [DEAL, second])
        result['outreach'] = ['private detail']
        before = json.dumps(result)
        md = render(result)
        self.assertIn('## Fund A', md)
        self.assertIn('[Sample Robotics](https://news.example.org/financing) · Angel · Lead · Reported 2026-05-03', md)
        self.assertIn('https://news.example.org/b) · Angel · Participant · Reported 2026-05-06', md)
        self.assertEqual(json.dumps(result), before)
        for term in ('score','weight','points','private detail',PROJECT['description']):
            self.assertNotIn(term, md)
        result['shortlist'][0]['match_proof']['source'] = 'https://news.example.org/fake'
        with self.assertRaises(ValueError):
            render(result)

    def test_chinese_and_tie(self):
        result = score(dict(PROJECT, language='zh-CN', limit=1),
                       [dict(DEAL, stage='天使轮', investors={'参投':['示例乙','示例甲']})])
        md = render(result)
        self.assertTrue(md.startswith('# 推荐投资机构'))
        self.assertIn('曾投资机器人仿真相关项目', md)
        self.assertIn('天使轮 · 参投 · 披露于 2026-05-03', md)
        self.assertIn(result['tied_at_limit'][0], md)
        self.assertNotIn('评分', md)

    def test_no_unsupported_names(self):
        for record in [dict(DEAL, verified=False), dict(DEAL, direct_competitor=True)]:
            md = render(score(PROJECT, [record]))
            self.assertIn('No suitable investor', md)
            self.assertNotIn('Fund A', md)
        self.assertNotIn('Fund A', render(score(dict(PROJECT, blocked=['Fund A']), [DEAL])))

    def test_labels_and_urls(self):
        deal = dict(DEAL, company='[link](xyz) <b>', source='https://news.example.org/r(1)')
        md = render(score(PROJECT, [deal]))
        self.assertNotIn('<b>', md)
        self.assertIn('r%281%29', md)
        self.assertNotIn('[link](xyz)', md)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            saved = Path(folder) / 'result.json'
            saved.write_text(json.dumps(score(PROJECT, [DEAL])), encoding='utf-8')
            tool = [sys.executable, '-B', str(ROOT / 'scripts' / 'shortlist.py'), str(saved)]
            self.assertIn('## Fund A', subprocess.check_output(tool, encoding='utf-8'))
            saved.write_text('{}', encoding='utf-8')
            self.assertNotEqual(subprocess.run(tool, capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
