"""Public ranking regressions using synthetic deals, with no network access."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent / 'scripts'))
from web_match import score

PROJECT = dict(as_of='2026-12-21', description='Industrial robot simulation software',
               stage='Angel', tags=['Robotics'], round_total=1000000, currency='USD',
               dims=dict(product=['simulation'], value_chain=['software'],
                         application=['robot simulation'], customer=[]))
DEAL = dict(company='Sample Robotics', event='R1', verified=True, stage='Angel',
            tags=PROJECT['tags'], dims=PROJECT['dims'], description=PROJECT['description'],
            published='2025-11-01', source='https://news.example.org/robot',
            investors={'participated': ['Fund A']})
COFFEE = dict(company='Sample Coffee', event='C1', verified=True, stage='Angel',
              description='Coffee shops', tags=['Consumer'],
              dims=dict(product=['coffee'], value_chain=['retail'], application=['cafe']),
              published='2026-12-01', source='https://news.example.org/coffee',
              investors={'lead': ['Fund A', 'Fund B']})


def first(*articles):
    return score(PROJECT, articles)['ranked'][0]


def stage_score(target, prior):
    return score(dict(PROJECT, stage=target), [dict(DEAL, stage=prior)])['shortlist'][0]['score']


class PublicRankingTests(unittest.TestCase):
    def test_unrelated_recent_deal(self):
        original = first(DEAL)
        result = score(PROJECT, [COFFEE, DEAL])
        self.assertEqual([x['name'] for x in result['shortlist']], ['Fund A'])
        row = next(x for x in result['ranked'] if x['name'] == 'Fund A')
        self.assertEqual(row['score'], original['score'])
        self.assertEqual(row['latest'], DEAL['published'])
        self.assertFalse(score(PROJECT, [COFFEE])['shortlist'])

    def test_adjacent_stage_partial_credit(self):
        for target, adjacent in [('Angel', 'Seed'), ('Angel', 'Pre-A'),
                                 ('Series A', 'Series B'), ('Seed', 'Angel')]:
            with self.subTest(target=target, adjacent=adjacent):
                points = stage_score(target, adjacent)
                self.assertLess(points, stage_score(target, target))
                self.assertGreater(points, stage_score(target, 'Series D'))
        self.assertEqual(stage_score('Seed', 'Series B'), stage_score('Seed', 'Series D'))

    def test_nonordinal_stages(self):
        for stage in ('Seed and Angel', 'Strategic', 'Unknown', '', 'Debt'):
            with self.subTest(stage=stage):
                self.assertEqual(stage_score('Angel', stage), stage_score('Angel', 'Series D'))

    def test_corroboration_does_not_inflate_fit(self):
        other = dict(DEAL, source='https://press.example.net/round', published='2025-11-03')
        copy = dict(other, source='https://news.example.org/reprint')
        base = first(DEAL)
        quality = base['evidence_quality']
        self.assertTrue(quality['level'])
        for article in (copy, other):
            self.assertEqual(first(DEAL, article)['score'], base['score'])
        self.assertEqual(first(DEAL, copy)['evidence_quality']['score'], quality['score'])
        self.assertGreater(first(DEAL, other)['evidence_quality']['score'], quality['score'])
        self.assertEqual(first(DEAL, dict(other, verified=False))['evidence_quality']['score'],
                         quality['score'])

    def test_corroboration_must_name_the_investor(self):
        other = dict(DEAL, source='https://press.example.net/round',
                     investors={'participated': ['Fund B']})
        items = score(PROJECT, [DEAL, other])['ranked']
        self.assertEqual(len(items), 2)
        for row in items:
            self.assertEqual(row['evidence_quality']['score'], first(DEAL)['evidence_quality']['score'])

    def test_evidence_independent_of_fit(self):
        primary = dict(DEAL, source_type='issuer')
        reprint = dict(DEAL, source='https://elsewhere.example.net/copy',
                       original_source=DEAL['source'])
        future = dict(reprint, source_type='filing', published='2027-01-01')
        base = first(DEAL)
        self.assertEqual(first(primary)['score'],base['score'])
        self.assertGreater(first(primary)['evidence_quality']['score'],base['evidence_quality']['score'])
        self.assertEqual(first(DEAL,reprint,future)['evidence_quality'],base['evidence_quality'])
        same = dict(DEAL, event='R2', stage='Pre-A')
        self.assertEqual(first(DEAL,same)['evidence_quality']['companies'],1)
        self.assertEqual(first(DEAL,COFFEE)['evidence_quality'],base['evidence_quality'])

    def test_nonordinal_series(self):
        self.assertEqual(stage_score('Pre-A','A3及A4轮'),stage_score('Pre-A','D'))
        self.assertEqual(stage_score('Pre-A','Series A and A+'),stage_score('Pre-A','D'))

    def test_cross_language_neighbours(self):
        self.assertEqual(stage_score('天使轮','种子轮'),stage_score('Angel','Seed'))
        self.assertEqual(stage_score('Series A','Pre-A'),stage_score('A轮','Pre-A轮'))

    def test_existing_exclusions_and_check_size(self):
        a = dict(DEAL, investors={'lead': ['Fund A'], 'FA': ['Adviser'], 'LP': ['LP']})
        p = dict(PROJECT, checks={'Fund A': dict(ticket_range=[50000, 200000], currency='USD')})
        self.assertEqual([r['name'] for r in score(p, [a])['shortlist']], ['Fund A'])
        self.assertGreater(first(a)['score'], first(DEAL)['score'])
        for project, article in [(dict(p, ticket=300000), a), (p, dict(a, direct_competitor=True))]:
            result = score(project, [article])
            self.assertFalse(result['shortlist'])
            self.assertEqual([r['name'] for r in result['review']], ['Fund A'])


if __name__ == '__main__':
    unittest.main()

class DiscoveryTests(unittest.TestCase):
    def test_only_public_names_in_plan(self):
        from web_match import plan
        q=plan(dict(PROJECT,description='Secret-Startup',terms=['robotics'],public_peers=['Demo Robotics'],public_firms=['Demo Fund']))
        self.assertTrue(any('Demo Robotics' in s for s in q))
        self.assertTrue(any('Demo Fund' in s for s in q))
        self.assertFalse(any('Secret-Startup' in s for s in q))

    def test_no_sector_only_recommendation(self):
        other=dict(DEAL,description='Robotics',dims=dict(product=['gripper']))
        out=score(PROJECT,[other])
        self.assertEqual(out['shortlist'],[])
        self.assertEqual(out['leads'][0]['name'],'Fund A')
        self.assertTrue(out['coverage_check']['needs_more_research'])

    def test_one_deal_is_not_five_comparables(self):
        out=score(PROJECT,[dict(DEAL,investors={'participated':list('ABCDE')})])
        self.assertEqual(out['coverage_check']['distinct_comparables'],1)
        self.assertTrue(out['coverage_check']['needs_more_research'])
        self.assertEqual(out['shortlist'][0]['match_proof']['source'],DEAL['source'])

    def test_stage_gap_redirects_research(self):
        deals=[dict(DEAL,stage='Series B',company=f'Company {i}',event=str(i),investors={'lead':[f'Fund {i}']}) for i in range(5)]
        out=score(PROJECT,deals)
        self.assertEqual(out['coverage_check']['same_stage_proofs'],0)
        self.assertTrue(out['coverage_check']['needs_more_research'])
