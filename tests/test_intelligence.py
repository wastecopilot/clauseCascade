import unittest,json,tempfile,os
from pathlib import Path
from unittest.mock import patch
from engine import Portfolio,MemoryGraph,RelateGraph
from intelligence import retrieve,investigate,extract_documents,draft,rank
from evaluation import evaluate
from fastapi.testclient import TestClient
from app import create_app,ROOT
class IntelligenceTests(unittest.TestCase):
    def setUp(self): self.p=Portfolio.model_validate_json((ROOT/'data/enterprise.json').read_text())
    def test_retrieval(self):
        g=MemoryGraph(self.p); r=retrieve(g,'production delivery');self.assertIn('payment',[x['clause']['id'] for x in r['results']]);self.assertEqual(evaluate(g)['case_count'],9)
    def test_agent_tools(self):
        g=MemoryGraph(self.p)
        with patch('intelligence.configured',return_value=True),patch('intelligence.chat',side_effect=[{'role':'assistant','content':None,'tool_calls':[{'id':'1','type':'function','function':{'name':'simulate_delay','arguments':'{"id":"delivery","days":15}'}}]},{'role':'assistant','content':'See [penalty].'}]):
            r=investigate(g,'delay delivery by 15 days');self.assertEqual(r['mode'],'LLM tool-calling agent');self.assertIn('simulate_delay',[x['tool'] for x in r['trace']]);self.assertIn('penalty',[x['clause']['id'] for x in r['evidence']])
    def test_pdf(self):
        import io
        from reportlab.pdfgen import canvas
        b=io.BytesIO();c=canvas.Canvas(b);c.drawString(30,700,'Production delivery on 2027-01-15.');c.save();self.assertIn('Production delivery',extract_documents([('sample.pdf',b.getvalue())])[0]['pages'][0])
    def test_draft_evidence(self):
        p=self.p.model_copy(deep=True);docs=[]
        for n in p.clauses:n.contract='sample.txt'
        docs=[{'filename':'sample.txt','pages':[n.evidence for n in p.clauses]}]
        with patch('intelligence.chat',return_value={'content':p.model_dump_json()}):self.assertEqual(len(draft(docs)['clauses']),31)
        with patch('intelligence.chat',return_value={'content':p.model_dump_json()}):
            with self.assertRaises(ValueError):draft([{'filename':'sample.txt','pages':['Unrelated text']}])
    def test_native_index(self):
        try:import relate
        except ImportError:self.skipTest('Relate package unavailable')
        with tempfile.TemporaryDirectory() as d:
            g=RelateGraph(self.p,Path(d)/'test.rl')
            try:
                ids,label=rank(g,'production delivery');self.assertEqual(label,'Relate native full-text + vector indexes');self.assertTrue(ids)
            finally:g.close()
    def test_upload_consent(self):
        with tempfile.TemporaryDirectory() as d,TestClient(create_app(True,d)) as c:
            r=c.post('/api/documents',files={'files':('test.txt',b'text')},data={'consent':'false'});self.assertEqual(r.status_code,400)

