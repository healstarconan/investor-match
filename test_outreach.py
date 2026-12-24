"""Fictional deals and contact claims only, with no network access."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent/'scripts'))
from web_match import score, round_key, plan

DAY = '2026-10-21'
PROJECT = dict(description='PrivateCo simulation for robotics', company_id='PrivateCo',
               as_of=DAY, dims=dict(product=['simulation']), tags=['Robotics'], stage='Angel', terms=['robot simulation'])
ROUND = dict(company='Harbor',event='a',stage='Seed',description='Robotics',dims=dict(product=['simulation']),
             investors={'lead':['Sea VC'],'FA':['Advisors']},tags=['Robotics'],
             verified=True,published='2026-01-07',source='https://news.example.org/1')
NEXT = dict(ROUND,event='b',stage='Angel',published='2026-07-08',
            investors={'lead':['Delta VC'],'participated':['Sea VC']})
REF = dict(verified=True,published=DAY,source='https://press.example.org/funding')
LINK = dict(REF,kind='round_link',earlier='a',later='b',consecutive=True)
PERSON = dict(REF,kind='person',firm='Sea VC',name='Rae',title='Principal',checked_on=DAY,
              current=True,position_source='https://sea.example.org/team',
              reason='Invests in robotics',tags=['Robotics'])
BP = dict(REF,kind='bp',firm='Sea VC',channel='email',value='pitch@sea.vc',official=True,
          checked_on=DAY,accepts_bp=True,label='Pitch us',source='https://sea.example.org/apply')


def contact(*extra):
    return score(PROJECT,[ROUND,*extra])['outreach'][0]


class Outreach(unittest.TestCase):
    def test_discovery(self):
        self.assertIn('Pre-A',plan(PROJECT)[-1])
        self.assertIn('Pre-A轮',plan(dict(PROJECT,search_language='zh'))[-1])
        out=score(PROJECT,[dict(ROUND,direct_competitor=True),NEXT,LINK])
        self.assertFalse(out['round_history'])
        self.assertNotIn('Harbor',str(out['followup_queries']))

    def test_reverse(self):
        out=score(PROJECT,[NEXT,LINK,ROUND,LINK])
        h,=out['round_history']
        self.assertEqual(h['status'],'previous')
        self.assertEqual(len(h['sources']),1)
        self.assertEqual([i['name'] for i in h['investors']],['Sea VC'])
        self.assertTrue(h['investors'][0]['also_in_later'])
        self.assertNotIn('PrivateCo',str(out['followup_queries']))
        self.assertNotIn('Advisors',str(out['outreach']))

    def test_no_inference(self):
        for extra in ([],[dict(LINK,verified=False)],[LINK,dict(LINK,consecutive=False)],
                      [dict(LINK,published='2026-11-01')],[dict(LINK,earlier='c')]):
            h,=score(PROJECT,[ROUND,NEXT,*extra])['round_history']
            self.assertEqual(h['status'],'earlier_only')
        for change in (dict(company='Other'),dict(published=ROUND['published']),
                       dict(stage='Pre-Seed'),dict(stage='Angel and Series A')):
            self.assertFalse(score(PROJECT,[ROUND,dict(NEXT,**change),LINK])['round_history'])
        self.assertEqual(round_key('Pre‑A轮融资'),round_key('Pre-A'))
        self.assertNotEqual(round_key('A+'),round_key('A'))

    def test_deal_claim(self):
        speaker=dict(PERSON,connection='commentary',event='a')
        named=dict(PERSON,connection='deal_team',event='a')
        self.assertFalse(contact(named)['people'])
        self.assertFalse(contact(dict(named,event='b',deal_role='led'))['people'])
        self.assertEqual(contact(speaker)['people'][0]['connection'],'commentary')
        r=contact(PERSON,PERSON,dict(named,name='T',deal_role='participated'))
        self.assertEqual([p['name'] for p in r['people']],['T','Rae'])
        self.assertFalse(contact(PERSON,dict(PERSON,current=False))['people'])

    def test_unverified_or_irrelevant(self):
        for change in (dict(current=False),dict(position_source=''),dict(tags=['Energy']),
                       dict(verified=False),dict(firm='Another'),dict(checked_on='2025-01-01')):
            self.assertFalse(contact(dict(PERSON,**change))['people'])
        for change in (dict(official=False),dict(accepts_bp=False),dict(value='bp@example.com'),
                       dict(value='info at sea'),dict(channel='form',value='javascript:void(0)'),
                       dict(published='2026-11-21'),dict(source=''),dict(label=''),dict(label='联系我们')):
            self.assertFalse(contact(dict(BP,**change))['bp'])
        self.assertFalse(contact(BP,dict(BP,accepts_bp=False,value='PITCH@SEA.VC'))['bp'])
        form=dict(BP,channel='form',value='https://submit.example.org/pitch')
        self.assertEqual(len(contact(BP,form,BP)['bp']),2)

    def test_no_extra_points(self):
        a=score(PROJECT,[ROUND,NEXT])
        b=score(PROJECT,[BP,PERSON,ROUND,NEXT,LINK])
        self.assertEqual(b['outreach_coverage'],dict(firms=2,with_people=1,with_deal_team=0,with_bp=1))
        self.assertEqual(a['ranked'],b['ranked'])
        self.assertEqual(a['shortlist'],b['shortlist'])
        self.assertFalse(score(PROJECT,[PERSON,BP])['outreach'])
        self.assertFalse(score(PROJECT,[dict(ROUND,direct_competitor=True),PERSON,BP])['outreach'])
        self.assertFalse(score(dict(PROJECT,blocked=['Sea VC']),[ROUND,PERSON,BP])['outreach'])

    def test_alias(self):
        p=dict(PROJECT,aliases={'Sea Venture':dict(brand='Sea VC',source=BP['source'])})
        out=score(p,[ROUND,dict(PERSON,firm='Sea Venture'),BP])
        self.assertEqual(out['outreach'][0]['people'][0]['sectors'],['Robotics'])
        self.assertNotIn('pitch@sea.vc',str(out['followup_queries']))


if __name__=='__main__':
    unittest.main()
