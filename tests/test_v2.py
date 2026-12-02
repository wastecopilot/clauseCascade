import tempfile, unittest, importlib.util
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app
from engine import Portfolio, MemoryGraph, RelateGraph, simulate
ROOT=Path(__file__).resolve().parents[1]
class V2Tests(unittest.TestCase):
    def test_buffer(self):
        p=Portfolio.model_validate_json((ROOT/'data/buffered.json').read_text(encoding='utf-8'))
        g=MemoryGraph(p); r=simulate(g,'delivery',15)
        self.assertEqual(next(n for n in r['affected'] if n['id']=='payment')['delay_days'],12)
        self.assertEqual(r['penalty_usd'],'5000')
        self.assertNotIn('payment',[n['id'] for n in simulate(g,'delivery',3)['affected']])
    def test_preview_api_and_restart(self): self.check_restart(True)
    @unittest.skipUnless(importlib.util.find_spec('relate'),'Relate package unavailable')
    def test_native_api_and_restart(self): self.check_restart(False)
    def check_restart(self,preview):
        with tempfile.TemporaryDirectory() as d:
            with TestClient(create_app(preview,d)) as c:
                self.assertEqual(c.get('/').status_code,200)
                self.assertIn('charset=utf-8',c.get('/').headers['content-type'])
                p=Portfolio.model_validate_json((ROOT/'data/buffered.json').read_text(encoding='utf-8')).model_dump(mode='json')
                self.assertEqual(c.post('/api/portfolio',json=p).status_code,200)
                r=c.post('/api/simulate',json={'source':'delivery','days':15}).json()
                self.assertEqual(r['penalty_usd'],'5000'); self.assertEqual(len(c.post('/api/compare',json={'source':'delivery','days':[0,5,15]}).json()),3)
                self.assertTrue(c.post('/api/search',json={'query':'payment'}).json()['results']); self.assertTrue(c.get('/api/risks').json())
                self.assertEqual(c.post('/api/simulate',json={'source':'bad','days':15}).status_code,400)
                old=c.get('/api/portfolio').json()
            with TestClient(create_app(preview,d)) as c:
                self.assertEqual(c.get('/api/portfolio').json(),old); self.assertEqual(len(c.get('/api/history').json()),1)
                self.assertEqual(c.post('/api/simulate',json={'source':'delivery','days':15}).json()['penalty_usd'],'5000')
