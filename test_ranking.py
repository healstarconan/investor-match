"""Synthetic comparisons for public investor ranking. No network or database."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / 'scripts'))
from web_match import score


def profile(product):
    return dict(description='工业机器人' + product, stage='天使轮', tags=['机器人'],
                dims={'产品': [product], '场景': ['工业自动化'], '产业链': [], '客户': []})


PROJECT = dict(profile('仿真'), as_of='2026-05-01', company_id='示例目标')


def deal(index, investor='甲', product='仿真', role='参投'):
    return dict(profile(product), company=f'示例企业{index}', event=f'E{index}',
                published='2026-04-15', source=f'https://news.example.org/{index}',
                verified=True, investors={role: [investor]})


def scores(articles, **options):
    result = score(dict(PROJECT, **options), articles)
    return {row['name']: row['score'] for row in result['ranked']}


class RankingTests(unittest.TestCase):
    def test_specific_product(self):
        points = scores([deal(1), deal(2, '乙', '伺服电机')])
        self.assertGreater(points['甲'], points['乙'])

    def test_product_overlap_and_unknowns(self):
        cases = []
        for i, terms in enumerate([['仿真'],['仿真','规划'],['机器人','软件'],[],['执行器']]):
            a = deal(i, str(i))
            a['dims']['产品'] = terms
            cases.append(a)
        result = scores(cases)
        self.assertGreater(result['0'],result['1'])
        self.assertGreater(result['1'],result['2'])
        self.assertEqual(result['2'],result['3'])
        self.assertEqual(result['3'],result['4'])

    def test_role_uses_dated_proof(self):
        initial=deal(1)
        later=dict(deal(1,role='领投'), published='2026-04-16',source='https://press.example.org/lead')
        for records in ([initial,later],[later,initial]):
            o=score(PROJECT,records)
            self.assertEqual(o['events'][0]['date'],'2026-04-15')
            self.assertEqual(o['ranked'][0]['lead_example']['source'],later['source'])
            self.assertEqual(o['ranked'][0]['bonus_detail']['领投经历'],4)
        self.assertEqual(scores([initial]),scores([initial,dict(later,published='2026-05-02')]))
        with self.assertRaises(ValueError):
            scores([initial,later,deal(1,role='联合领投')])

    def test_lead_bonus_once(self):
        a=score(PROJECT,[deal(i,role='领投') for i in range(8)])['ranked'][0]
        self.assertEqual(a['bonus_detail']['领投经历'],4)
        self.assertLess(a['score']-a['bonus'],2*a['evidence'][0]['base'])
        self.assertAlmostEqual(a['score'],sum(a['points'].values()))
        unrelated=dict(deal(10,role='领投'),tags=['医疗'])
        self.assertEqual(score(PROJECT,[unrelated])['ranked'][0]['bonus_detail']['领投经历'],0)

    def test_diminishing_returns(self):
        cases = [deal(i) for i in range(3)]
        first, second, third = [scores(cases[:n])['甲'] for n in (1, 2, 3)]
        self.assertGreater(third, second)
        self.assertGreater(second - first, third - second)
        self.assertGreater(first, second - first)

    def test_reprints(self):
        first = deal(1, role='领投')
        repost = dict(first, published='2026-04-20', source='https://press.example.org/reprint')
        self.assertEqual(scores([first]), scores([repost, first]))

    def test_lead_preference(self):
        cases = [deal(i, role, role=role) for i, role in enumerate(('领投', '联合领投', '跟投', '参投'))]
        default = scores(cases)
        seeking = scores(cases, seeking_lead=True)
        for values in (default, seeking):
            self.assertGreater(values['领投'], values['联合领投'])
            self.assertGreater(values['联合领投'], values['跟投'])
            self.assertEqual(values['参投'], values['跟投'])
        self.assertGreater(seeking['领投'] - seeking['跟投'], default['领投'] - default['跟投'])

    def test_competitor_review(self):
        result = score(PROJECT, [deal(1), dict(deal(2), direct_competitor=True), deal(3, '乙')])
        self.assertEqual([x['name'] for x in result['review']], ['甲'])
        self.assertEqual([x['name'] for x in result['shortlist']], ['乙'])

    def test_input_order(self):
        cases = [deal(1, product='伺服电机'), deal(2, '乙'), deal(3, role='领投'), deal(4, '丙')]
        baseline = score(PROJECT, cases)['shortlist']
        for variant in (cases[::-1], cases[2:] + cases[:2]):
            self.assertEqual(score(PROJECT, variant)['shortlist'], baseline)


if __name__ == '__main__':
    unittest.main()
