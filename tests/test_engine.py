import json, unittest, tempfile, importlib.util
from pathlib import Path
from engine import Portfolio, MemoryGraph, RelateGraph, simulate
ROOT=Path(__file__).resolve().parents[1]
class EngineTests(unittest.TestCase):
    def setUp(self): self.p=Portfolio.model_validate_json((ROOT/'data/demo.json').read_text()); self.g=MemoryGraph(self.p)
    def test_15_days(self):
        r=simulate(self.g,'delivery',15); self.assertEqual(r['penalty_usd'],'5000'); self.assertEqual(r['payment_at_risk_usd'],'80000'); self.assertEqual(len(r['affected']),6); self.assertNotIn('training',[c['id'] for c in r['affected']]); self.assertEqual(next(c for c in r['affected'] if c['id']=='payment')['new_date'],'2027-02-20')
    def test_grace(self): self.assertEqual(simulate(self.g,'delivery',5)['penalty_usd'],'0')
    def test_cap(self): self.assertEqual(simulate(self.g,'delivery',60)['penalty_usd'],'10000')
    def test_zero(self): self.assertEqual(simulate(self.g,'delivery',0)['affected'],[])
    def test_independent(self): self.assertEqual(len(simulate(self.g,'training',15)['affected']),1)
    def test_path(self): self.assertEqual(next(c for c in simulate(self.g,'delivery',15)['affected'] if c['id']=='payment')['path'],['delivery','acceptance','payment'])
    def test_invalid_cycle(self):
        d=self.p.model_dump(); d['edges'].append(dict(source='payment',target='delivery',reason='cycle'))
        with self.assertRaises(ValueError): Portfolio.model_validate(d)
    def test_convergence(self):
        d=self.p.model_dump(); d['edges'].append(dict(source='launch',target='payment',reason='another dependency'))
        self.assertEqual(simulate(MemoryGraph(Portfolio.model_validate(d)),'delivery',15)['payment_at_risk_usd'],'80000')
    def test_unknown_source(self):
        with self.assertRaises(ValueError): simulate(self.g,'missing',15)
    @unittest.skipUnless(importlib.util.find_spec('relate'),'Relate package unavailable')
    def test_real_relate(self):
        with tempfile.TemporaryDirectory() as d:
            g=RelateGraph(self.p,Path(d)/'test.rl')
            try:
                for delay in [0,5,6,15,60]:
                    a=simulate(g,'delivery',delay); b=simulate(self.g,'delivery',delay)
                    self.assertEqual(a['penalty_usd'],b['penalty_usd']); self.assertEqual({x['id'] for x in a['affected']},{x['id'] for x in b['affected']})
            finally: g.close()
