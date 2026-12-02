import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import create_app, ROOT
from engine import Portfolio, MemoryGraph, simulate
from intelligence import draft
from rules import explicit_float

class RuleSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((ROOT/'tests/fixtures/offset_confusion.json').read_text(encoding='utf-8'))
        self.docs=[{'filename':n,'pages':[(ROOT/'data/sample_agreements'/n).read_text(encoding='utf-8')]} for n in sorted({c['contract'] for c in self.raw['clauses']})]
    def test_observed_import_bug(self):
        p=Portfolio.model_validate(self.raw)
        self.assertEqual(simulate(MemoryGraph(p),'SOW-4-2',20)['penalty_usd'],'6500')
        with patch('intelligence.chat',return_value={'content':json.dumps(self.raw)}):
            fixed=draft(self.docs)
        self.assertEqual([e['buffer'] for e in fixed['edges']],[0,0,0,0])
        r=simulate(MemoryGraph(Portfolio.model_validate(fixed)),'SOW-4-2',20)
        self.assertEqual(r['penalty_usd'],'7500')
        self.assertEqual(r['payment_at_risk_usd'],'0')
        self.assertEqual(len(r['affected']),5)
        self.assertEqual(next(n['new_date'] for n in r['affected'] if n['id']=='VA-2-3'),'2027-02-14')
    def test_explicit_float_supported(self):
        self.assertTrue(explicit_float('Three days of approved schedule float absorb delay.',3))
        self.assertFalse(explicit_float('Three days after delivery.',3))
        self.assertFalse(explicit_float('No three days of approved schedule float absorb delay.',3))
        self.assertFalse(explicit_float('Three days of approved schedule float absorb delay.',2))
        p=self.raw; e=p['edges'][0]; e['buffer']=3; e['reason']='Three days of approved schedule float absorb delay.'
        # A model-authored reason with no matching source cannot establish float.
        with patch('intelligence.chat',return_value={'content':json.dumps(p)}):
            self.assertEqual(draft(self.docs)['edges'][0]['buffer'],0)
        clause=p['clauses'][1]; clause['evidence']+='\n'+e['reason']
        next(d for d in self.docs if d['filename']==clause['contract'])['pages'][0]=clause['evidence']+'\n'+p['clauses'][2]['evidence']
        with patch('intelligence.chat',return_value={'content':json.dumps(p)}):
            self.assertEqual(draft(self.docs)['edges'][0]['buffer'],3)
    def test_api_import_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            with TestClient(create_app(True,d)) as c:
                before=c.get('/api/portfolio').json()
                self.assertEqual(c.post('/api/portfolio',json=self.raw).status_code,400)
                self.assertEqual(c.get('/api/portfolio').json(),before)
                fixed=json.loads((ROOT/'data/corrected_import.json').read_text(encoding='utf-8'))
                self.assertEqual(c.post('/api/portfolio',json=fixed).status_code,200)
                r=c.post('/api/simulate',json={'source':'SOW-4-2','days':20}).json()
                self.assertEqual(r['penalty_usd'],'7500')
            with TestClient(create_app(True,d)) as c:
                self.assertEqual(c.get('/api/history').json()[0]['days'],20)
                self.assertEqual(c.post('/api/compare',json={'source':'SOW-4-2','days':[20]}).json()[0]['penalty_usd'],'7500')
    def test_unspecified_delay_not_executed(self):
        from intelligence import investigate
        graph=MemoryGraph(Portfolio.model_validate(json.loads((ROOT/'data/corrected_import.json').read_text(encoding='utf-8'))))
        call={'role':'assistant','content':None,'tool_calls':[{'id':'1','type':'function','function':{'name':'simulate_delay','arguments':'{"id":"SOW-4-2","days":3}'}}]}
        with patch('intelligence.configured',return_value=True),patch('intelligence.chat',side_effect=[call,{'role':'assistant','content':'Please specify a duration.'}]):
            r=investigate(graph,'Can I delay delivery?')
        self.assertEqual(r['scenarios'],[])
        self.assertEqual(r['trace'][-1]['result'],'Tool could not complete')
    def test_followup_duration(self):
        from intelligence import investigate
        graph=MemoryGraph(Portfolio.model_validate(json.loads((ROOT/'data/corrected_import.json').read_text(encoding='utf-8'))))
        call={'role':'assistant','content':None,'tool_calls':[{'id':'1','type':'function','function':{'name':'simulate_delay','arguments':'{"id":"SOW-4-2","days":20}'}}]}
        with patch('intelligence.configured',return_value=True),patch('intelligence.chat',side_effect=[call,{'role':'assistant','content':'See [SLA-6-1].'}]):
            r=investigate(graph,'What penalties apply?',history=[{'question':'Delay delivery by 20 days','answer':'previous answer'}])
        self.assertEqual(r['scenarios'][0]['penalty_usd'],'7500')
