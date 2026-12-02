import json, tempfile, unittest, re
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from engine import Portfolio
from intelligence import draft
from app import ROOT, create_app

class PartialDraftTests(unittest.TestCase):
    def setUp(self):
        self.name='enterprise_service_remedies.txt'
        self.text=(ROOT/'data/sample_agreements'/self.name).read_text(encoding='utf-8')
        self.docs=[{'filename':self.name,'pages':[self.text]}]
        clauses=[]
        for idx,section in enumerate(self.text.strip().split('\n\n')[1:]):
            heading,terms,baseline=section.splitlines()
            grace,rate,cap=map(int,re.findall(r'\d+',terms))
            clauses.append(dict(id=f'charge{idx}',contract=self.name,title=heading.split(' — ',1)[1],reference=heading.split(' — ',1)[0],evidence=section,kind='penalty',baseline=baseline.split(': ',1)[1].rstrip('.'),grace=grace,rate=rate,cap=cap))
        self.partial=dict(name='Remedies draft',clauses=clauses,edges=[])
    def test_remedies_only_review(self):
        with patch('intelligence.chat',return_value={'content':json.dumps(self.partial)}):
            result=draft(self.docs)
        self.assertEqual(len(result['clauses']),6)
        self.assertTrue(all(n['kind']=='penalty' for n in result['clauses']))
        with self.assertRaises(ValueError): Portfolio.model_validate(result)
    def test_api_partial_does_not_replace_workspace(self):
        with tempfile.TemporaryDirectory() as d,TestClient(create_app(True,d)) as c:
            before=c.get('/api/portfolio').json()
            with patch('intelligence.chat',return_value={'content':json.dumps(self.partial)}):
                r=c.post('/api/documents',files={'files':(self.name,self.text.encode())},data={'consent':'true'})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(len(r.json()['clauses']),6)
            self.assertEqual(c.post('/api/portfolio',json=r.json()).status_code,422)
            self.assertEqual(c.get('/api/portfolio').json(),before)
    def test_retry_and_original_whitespace(self):
        self.partial['clauses'][0]['evidence']=' '.join(self.partial['clauses'][0]['evidence'].split())
        with patch('intelligence.chat',side_effect=[{'content':'invalid'},{'content':json.dumps(self.partial)}]) as call:
            r=draft(self.docs)
        self.assertEqual(call.call_count,2)
        self.assertIn(r['clauses'][0]['evidence'],self.text)
    def test_invalid_evidence_rejected(self):
        self.partial['clauses'][0]['evidence']='Nonexistent clause'
        with patch('intelligence.chat',return_value={'content':json.dumps(self.partial)}):
            with self.assertRaisesRegex(ValueError,'quotation does not match'):draft(self.docs)
    def test_no_retry_on_provider_error(self):
        with patch('intelligence.chat',side_effect=ValueError('AI quota exhausted')) as call:
            with self.assertRaisesRegex(ValueError,'quota'):draft(self.docs)
        self.assertEqual(call.call_count,1)
